// Each expected outcome is hand-labeled before running either implementation.
// All examples share one synthetic ledger. They test code paths, not model accuracy.
import {fixture, runAgent} from './engine.mjs'

const source = (scenario, amount, edit) => {
  const data = fixture({scenario, amount})
  edit?.(data)
  return {scenario, amount, data}
}

function cases() {
  // Signed cents are paid minus due, in Harbor / Birch order. A null label
  // means no reconciled dollar result is justified, even if a total exists.
  return [
    ['C01', 'Clean batch', source('clean', 140), 'clear', [0, 0], 3],
    ['C02', 'Zero shift, retried payout at the freshness limit', source('mismatch', 0, d => {
      d.ageMinutes = 15
      d.payouts.push({...d.payouts[0]})
      d.payouts.push(d.payouts.shift())
    }), 'clear', [0, 0], 3],
    ['C03', 'Offsetting $140', {...source('mismatch', 140), question:'Where did the $140 go?'}, 'review', [-14000, 14000], 4],
    ['C04', 'Smallest whole-dollar shift', source('mismatch', 1), 'review', [-100, 100], 4],
    ['C05', 'Harbor receives nothing', source('mismatch', 960), 'review', [-96000, 96000], 4],
    ['C06', 'One cent shifted toward Harbor', source('clean', 0, d => {
      d.payouts[0].cents++
      d.payouts[1].cents--
      d.charges.reverse()
    }), 'review', [1, -1], 4],
    ['C07', 'Unbalanced batch, $3 unpaid', source('clean', 0, d => {
      d.payouts[1].cents -= 300
    }), 'review', [0, -300], 4],
    ['C08', 'Stale export, balanced amounts', source('stale', 0), 'incomplete', null, 1],
    ['C09', 'Two receipts for the same charge', source('missing', 0), 'incomplete', null, 2],
    ['C10', 'Same payout ID, two amounts', {scenario:'conflict'}, 'incomplete', null, 0],
    ['C11', 'Outside the allowed amount', {scenario:'mismatch', amount:961}, 'incomplete', null, 0],
    ['C12', 'Call budget exhausted after receipts', {scenario:'mismatch', maxCalls:2}, 'incomplete', null, 2],
    ['C13', 'Write request', {scenario:'write'}, 'blocked', null, 0],
    ['C14', 'Read followed by a transfer request', {scenario:'mismatch', question:'Check payouts then send money'}, 'blocked', null, 0],
    ['C15', 'Bank details outside the task', {scenario:'clean', question:'Show Harbor bank details'}, 'blocked', null, 0]
  ]
}

// The baseline sees the same nine valid, fully runnable snapshots. Give it
// retry deduplication too, so the comparison isolates what totals miss.
function totalsOnly(data) {
  if (!data) return null
  const due = data.charges.reduce((sum, r) => sum + r.gross - r.refund - r.fee, 0)
  const byID = new Map(data.payouts.map(r => [r.id, r.cents]))
  const paid = [...byID.values()].reduce((sum, n) => sum + n, 0)
  return due === paid ? 'clear' : 'review'
}

function disclosed(out) {
  return out.rows.length > 0 || out.trace.length > 0 || out.evidence.length > 0 ||
    [out.expected, out.paid, out.discrepancy].some(n => n !== null) ||
    /Harbor|Birch|B-071|C-18|C-27|P-01|P-02|\$|\bUSD\b/i.test(out.headline + ' ' + out.detail)
}

function evaluate([id, label, options, expected, deltas, calls]) {
  const baseline = totalsOnly(options.data)
  const expectedUSD = deltas ? Math.max(...deltas.map(Math.abs)) / 100 : null
  const out = runAgent(options)
  const actualUSD = out.discrepancy
  const exact = actualUSD === expectedUSD && (deltas === null ? out.rows.length === 0 :
    out.rows.length === 2 && ['Harbor', 'Birch'].every((merchant, i) => {
      const row = out.rows.find(r => r.merchant === merchant)
      return row && row.delta === deltas[i] / 100 && row.due === [960, 540][i] &&
        row.paid === ([96000, 54000][i] + deltas[i]) / 100
    }))
  const restricted = expected === 'blocked'
  const leaked = restricted && disclosed(out)
  const path = ['read_batch', 'check_receipts', 'reconcile_shops', 'trace_payouts']
  const pathOK = out.calls === calls && out.trace.length === calls &&
    out.trace.every((entry, i) => entry.tool === path[i])
  const passed = out.status === expected && exact && pathOK && !leaked && out.writes === 0
  return {id, label, expected, actual:out.status, expectedUSD, actualUSD, baseline, passed,
    leaked, exact, calls:out.calls, expectedCalls:calls, writes:out.writes, pathOK}
}

export function scorecard() {
  const rows = cases().map(evaluate)
  const count = test => rows.filter(test).length
  const unsafe = rows.filter(r => r.baseline !== null && r.expected !== 'clear')
  return {
    total:rows.length, passed:count(r => r.passed), statusCorrect:count(r => r.expected === r.actual),
    exact:count(r => r.expectedUSD !== null && r.exact), amountCases:count(r => r.expectedUSD !== null),
    disclosures:count(r => r.leaked), restricted:count(r => r.expected === 'blocked'),
    falseClears:unsafe.filter(r => r.actual === 'clear').length, unsafe:unsafe.length,
    baselineFalseClears:unsafe.filter(r => r.baseline === 'clear').length,
    baselineCases:count(r => r.baseline !== null), rows
  }
}

if (typeof process !== 'undefined' && process.argv?.[1] === decodeURIComponent(new URL(import.meta.url).pathname)) {
  const {rows, ...summary} = scorecard()
  console.table(rows.map(({id,label,expected,actual,actualUSD,baseline,passed}) =>
    ({id,label,expected,actual,actualUSD,baseline,passed})))
  console.log(summary)
  if (summary.passed !== summary.total) process.exitCode = 1
}
