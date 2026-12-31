// The payment audit and Filing Lens run on copies of code from two project repositories.
// These tests hold the copies to the answers saved in those repositories.
import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {reconcile} from '../case-studies/payments/replay.mjs'
import {research} from '../case-studies/filing-lens/engine.mjs'
import {amount, day} from '../case-studies/filing-lens/lookup.mjs'

const load = path => JSON.parse(readFileSync(new URL('../case-studies/' + path, import.meta.url), 'utf8'))
const cases = load('payments/cases.json')
for (const [name, {events, result}] of Object.entries(cases)) {
  test('payment audit agrees with the saved result: ' + name, () => {
    assert.deepEqual(JSON.parse(JSON.stringify(reconcile(events))), result)
  })
}
test('the page offers every saved batch', () => {
  const page = readFileSync(new URL('../case-studies/payments/audit.mjs', import.meta.url), 'utf8')
  for (const name of Object.keys(cases)) assert.match(page, new RegExp('^  ' + name + ': ', 'm'))
})

const files = ['facts', 'model', 'ontology'].map(f => load('filing-lens/' + f + '.json'))
const ask = (ticker, year, asOf, query) => research({ticker, year, asOf, query}, ...files)
test('a filing that was not public yet gives no answer', () => {
  assert.equal(ask('NVDA', '2024', '2024-02-20', 'Diluted EPS').status, 'hold')
})
test('the same year has two answers, before and after a share split', () => {
  assert.equal(ask('NVDA', '2024', '2024-02-21', 'Diluted EPS').value, 11.93)
  assert.equal(ask('NVDA', '2024', '2025-02-26', 'Diluted EPS').value, 1.19)
})
test('free cash flow shows both numbers behind it', () => {
  const answer = ask('AAPL', '2025', '2025-11-01', 'Free cash flow')
  assert.equal(answer.status, 'answer')
  assert.equal(answer.evidence.length, 2)
  const [cash, spend] = ['cash', 'capex'].map(m => answer.evidence.find(e => e.metric === m)?.val)
  if (spend !== undefined) assert.equal(answer.value, cash - spend)
})
test('a question outside the data gives no answer', () => {
  assert.equal(ask('NVDA', '2024', '2025-02-26', 'favorite color').status, 'hold')
})
test('amounts and dates read the same in every time zone', () => {
  assert.equal(amount(11.93), '$11.93')
  assert.equal(day('2024-02-21'), 'Feb 21, 2024')
})
