// Use only saved data from the two checkouts. Never import their application code.
import assert from 'node:assert/strict'
import {readFileSync, statSync} from 'node:fs'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {estimate} from '../case-studies/guide.mjs'
import {evaluate} from '../lab/engine.mjs'
import {investigate} from '../lab/agent.mjs'

const [, , fraud, risk] = process.argv
assert.ok(fraud && risk, 'Usage: node scripts/verify-evidence.mjs <payment repo> <market repo>')
const site = fileURLToPath(new URL('..', import.meta.url))
const read = (...path) => readFileSync(join(...path), 'utf8')
const json = (...path) => JSON.parse(read(...path))
const fmt = x => x.toLocaleString('en-US')
const usd = cents => '$' + fmt(cents / 100)
const ratio = (part, total) => part + ' of ' + total

// Read exactly the values presented to the user in each saved scenario.
function study(name, expectedCount) {
  const html = read(site, 'case-studies', name, 'index.html')
  const views = [...html.matchAll(/<div data-view id="view(\d+)">([\s\S]*?)<\/p><\/div>/g)].map(([,id,body],i) => {
    assert.equal(+id, i)
    const value = body.match(/<strong>([^<]+)<\/strong>/)[1]
    const fields = Object.fromEntries([...body.matchAll(/<dt>([^<]*)<\/dt><dd>([^<]*)<\/dd>/g)].map(m => m.slice(1)))
    return {value, fields}
  })
  assert.equal(views.length,expectedCount)
  function contains(...values) {
    for (const value of values) assert.ok(html.includes(String(value)),name + ' is missing ' + value)
  }
  return {views,contains}
}

const report = study('payments',5)
const snapshots = json(fraud,'projects/batch-review/example.json')
const {duplicate,late,corrected,unapproved,conflict} = snapshots
assert.equal(report.views[0].value,ratio(duplicate.coverage.matched,duplicate.coverage.expected))
assert.equal(+report.views[0].fields['Receipts received'],duplicate.audit.received)
assert.equal(duplicate.audit.missing_sample[0],'C-27')
for (const [i,s] of [duplicate,late,corrected].entries()) {
  const {fields,value} = report.views[i]
  const total = s.allocation.groups[s.batch+'/USD']
  assert.equal(total.expected,total.paid)
  report.contains(usd(total.paid))
  for (const merchant of s.allocation.rows) {
    assert.equal(fields[merchant.merchant+' due / paid'],usd(merchant.expected)+' / '+usd(merchant.paid))
  }
  if (i) {
    assert.equal(fields['Matched charges'],ratio(s.coverage.matched,s.coverage.expected))
    assert.equal(value,usd(total.short))
  }
}
assert.deepEqual(unapproved.exceptions,['approval_required'])
assert.equal(report.views[3].value,'Hold')
assert.equal(conflict.allocation.status,'quarantine')
assert.equal(report.views[4].fields['Payout ID'],conflict.allocation.conflicts[0])
const samples = json(fraud,'projects/batch-review/benchmark.json').samples
for (const sample of samples) report.contains(fmt(sample.orders), sample.median_wall_ms + ' ms')
const cpu = samples.find(s=>s.orders===10000).median_cpu_ms
report.contains(cpu + ' ms')
assert.ok(Math.abs(estimate('payments',10000,1)[0]-cpu/360) < 1e-10)
console.log('Verified five payment snapshots, merchant amounts and benchmark inputs.')

const filings = study('filing-lens',3)
const {facts} = json(risk,'projects/filing-lens/facts.json')
const dates = ['2024-02-20','2024-02-21','2025-02-26']
for (const [i,date] of dates.entries()) {
  const eligible = facts.filter(r=>r.ticker==='NVDA' && r.metric==='eps' && r.end==='2024-01-28'
    && r.unit==='USD/shares' && r.filed<=date && r.form==='10-K')
  const latest = eligible.sort((a,b)=>b.filed.localeCompare(a.filed))[0]
  assert.equal(filings.views[i].value,latest ? '$'+latest.val.toFixed(2) : 'Hold')
  assert.equal(filings.views[i].fields['As of'],new Date(date).toLocaleDateString('en-US',
    {month:'short',day:'numeric',year:'numeric',timeZone:'UTC'}))
  if (latest) filings.contains(latest.accn.replaceAll('-',''))
}
const probe = json(risk,'projects/filing-lens/probe.json')
filings.contains(facts.length+' facts',probe.reduce((sum,r)=>sum+r.validated,0)+' responses',
  fmt(probe.reduce((sum,r)=>sum+r.bytes,0))+' decoded',...[1,6].map(n=>Math.round(probe.find(r=>r.concurrency===n).p95_ms)+' ms'))
console.log('Verified three filing cutoffs, accession links, counts, bytes and p95.')

const market = study('market-data',3)
const results = json(risk,'projects/feed-watch/example.json')
const watch = json(risk,'projects/feed-watch/watch.json')
for (const [i,key] of ['linear','lstm'].entries()) {
  const scores = results.test[key]
  const {value,fields} = market.views[i]
  assert.equal(value,ratio(scores.early_warnings,results.test_breaches))
  assert.equal(fields['Mean absolute error'],scores.mae_ms.toFixed(3)+' ms')
  assert.equal(+fields['False alarms'],scores.false_alarms)
}
assert.equal(market.views[2].value,ratio(watch.investigate.length,results.symbols.length))
assert.equal(market.views[2].fields.Symbols,watch.investigate.join(', '))
const bytes = statSync(join(risk,'data/processed/kinesis_data_20251226_151429.csv')).size
market.contains(fmt(bytes),fmt(results.records),results.peak_ms+' ms',results.observed_late_ticks+' of')
assert.ok(Math.abs(estimate('market-data',1,1)[0]-bytes/results.records/1000*0.02)<1e-12)
console.log('Verified the forecasts, timer, capture size and storage inputs.')

const assistant = study('agent',3)
const load = name => json(site,'lab',name+'.json')
const order = investigate('Why is revenue inflated?',load('router'),{lines:2})
assert.equal(order.state,'hold')
assistant.contains(order.trace[1].value,order.trace.at(-1).value)
const input = ['questions','corpus','counts'].map(load)
for (const [i,limit] of [Infinity,90,60].entries()) {
  const metrics = evaluate(...input,limit)
  assert.equal(assistant.views[i].value,fmt(metrics.used))
  assert.equal(assistant.views[i].fields['Complete source sets'],ratio(metrics.complete,metrics.runs.length))
}
console.log('Verified the order tool trace and three budgets against a fresh retrieval run.')
