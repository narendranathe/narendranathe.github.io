// Runs the settlement check on five saved sample batches. Nothing leaves the browser.
import {reconcile} from './replay.mjs'

const CASES = {
  offset: ['Wrong shop', 'Harbor is $140 short and Birch has the same $140 extra. It’s one mistake, so I count it once.'],
  retry: ['Sent twice', 'One payment record arrived twice. The copy is ignored, and both shops match.'],
  conflict: ['Two amounts', 'Payout P-01 appears with two amounts. The check stops and asks for the original record.'],
  currency: ['Wrong currency', 'A payout in euros can’t settle a debt in dollars. The batch waits until someone confirms the currency.'],
  clear: ['Corrected', 'The $140 is back with Harbor. Both shops match.']
}
const STATE = {review: 'Needs review', quarantine: 'Stopped', clear: 'Matches'}

export const money = (cents, currency = 'USD') => (cents / 100).toLocaleString('en-US', {
  style: 'currency', currency, maximumFractionDigits: 0
})
const signed = (cents, currency) => (cents > 0 ? '+' : cents < 0 ? '-' : '') + money(Math.abs(cents), currency)

function row(cells, heading) {
  const tr = document.createElement('tr')
  cells.forEach((text, i) => {
    const cell = document.createElement(heading || !i ? 'th' : 'td')
    if (heading || !i) cell.scope = heading ? 'col' : 'row'
    cell.textContent = text
    tr.append(cell)
  })
  return tr
}
function table(headings, rows) {
  const el = document.createElement('table')
  el.createTHead().append(row(headings, true))
  el.createTBody().append(...rows.map(r => row(r)))
  return el
}

export function start(root, cases) {
  const result = root.querySelector('#audit-result')
  const records = root.querySelector('#audit-records')
  const choices = root.querySelector('.tool-choices')
  function show(name) {
    const {events} = cases[name]
    const outcome = reconcile(events)
    const state = document.createElement('p')
    state.className = 'state'
    state.dataset.state = outcome.status
    state.textContent = STATE[outcome.status]
    const note = document.createElement('p')
    note.className = 'note'
    note.textContent = CASES[name][1]
    const body = outcome.status === 'quarantine'
      ? table(['Payout', 'Shop', 'Amount'], events.filter(e => outcome.conflicts.includes(e.id)).map(e => [e.id, e.merchant, money(e.cents, e.currency)]))
      : table(['Shop', 'Due', 'Paid', 'Difference'], outcome.rows.map(r => {
          const mixed = outcome.rows.some(other => other.currency !== r.currency)
          return [r.merchant + (mixed ? ' · ' + r.currency : ''), money(r.expected, r.currency), money(r.paid, r.currency), signed(r.paid - r.expected, r.currency)]
        }))
    result.replaceChildren(state, body, note)
    records.querySelector('.scroll').replaceChildren(table(['Record', 'Shop', 'Type', 'Amount'],
      events.map(e => [e.id, e.merchant, e.kind, money(e.cents, e.currency)])))
    for (const button of choices.children) button.setAttribute('aria-pressed', String(button.dataset.batch === name))
  }
  for (const name of Object.keys(CASES)) {
    const button = document.createElement('button')
    button.type = 'button'
    button.dataset.batch = name
    button.textContent = CASES[name][0]
    button.addEventListener('click', () => show(name))
    choices.append(button)
  }
  show('offset')
  choices.hidden = records.hidden = false
}

if (typeof document !== 'undefined') {
  const root = document.querySelector('#audit')
  fetch(new URL('./cases.json', import.meta.url)).then(r => r.ok ? r.json() : Promise.reject(r.status))
    .then(cases => start(root, cases))
    .catch(() => { root.dataset.error = 'cases' }) // The first batch is already in the page.
}
