// An offline, read-only agent for the fictional B-071 settlement.
// The policy learns which tool to call. A separate verifier owns the verdict.
// Dollar inputs for the demo, integer cents for every ledger calculation.
const money = dollars => '$' + dollars.toLocaleString('en-US', {maximumFractionDigits: 2})
const total = (rows, f) => rows.reduce((n, row) => n + f(row), 0)
const net = c => c.gross - c.refund - c.fee
const ageLimit = 15
const validScenarios = new Set(['mismatch', 'clean', 'stale', 'missing', 'write', 'conflict'])

// Reconstructed from /case-studies/payments and the 'late' snapshot in
// fraud-detection-ml-platform/projects/batch-review/example.json.
// Vary only the source records. No scenario ID is visible to the policy.
export function fixture({scenario = 'mismatch', amount = 140} = {}) {
  if (!validScenarios.has(scenario) || !Number.isInteger(amount) || amount < 0 || amount > 960)
    throw new RangeError('Choose a whole dollar amount between 0 and 960.')
  const shift = scenario === 'clean' ? 0 : amount * 100
  const payouts = [
    {id:'P-01', merchant:'Harbor', cents:96000 - shift},
    {id:'P-02', merchant:'Birch',  cents:54000 + shift}
  ]
  if (scenario === 'conflict') payouts.push({...payouts[0], cents:payouts[0].cents + 1})
  return {
    batch:'B-071', currency:'USD', ageMinutes:scenario === 'stale' ? 32 : 5,
    manifest:['C-18', 'C-27'],
    charges:[
      {id:'C-18', merchant:'Harbor', gross:105000, refund:6000, fee:3000},
      {id:'C-27', merchant:'Birch', gross:56000, refund:0, fee:2000}
    ],
    receipts:scenario === 'missing' ? ['C-18', 'C-18'] : ['C-18', 'C-18', 'C-27'],
    payouts
  }
}

// Small, inspectable imitation policy. These are labeled examples of what an
// investigator should do next, NOT accuracy measurements or customer logs.
// Columns: snapshot, score coverage, merchant comparison, payout IDs, action.
// A dash means the observation has not been requested yet.
const demonstrations = [
  ['-',     '-',       '-',        '-',     'read_batch'],
  ['stale', '-',       '-',        '-',     'finish'],
  ['fresh', '-',       '-',        '-',     'check_receipts'],
  ['fresh', 'missing', '-',        '-',     'finish'],
  ['fresh', 'covered', '-',        '-',     'reconcile_shops'],
  ['fresh', 'covered', 'match',    '-',     'finish'],
  ['fresh', 'covered', 'variance', '-',     'trace_payouts'],
  ['fresh', 'covered', 'variance', 'found', 'finish']
]

// ID3 categorical decision tree. Minimize conditional entropy, breaking ties
// in feature order. A previously unseen branch cannot select a default action.
function train(samples, features) {
  const actions = new Set(samples.map(row => row[4]))
  if (actions.size === 1) return samples[0][4]
  const splits = features.map(column => {
    const groups = new Map()
    for (const row of samples) {
      if (!groups.has(row[column])) groups.set(row[column], [])
      groups.get(row[column]).push(row)
    }
    let loss = 0
    for (const group of groups.values()) {
      for (const action of actions) {
        const n = group.filter(row => row[4] === action).length
        if (n) loss -= n * Math.log2(n / group.length)
      }
    }
    return {column, groups, loss}
  })
  const best = splits.sort((a,b) => a.loss - b.loss)[0]
  if (!best || best.groups.size < 2) throw new Error('Contradictory training data')
  const rest = features.filter(i => i !== best.column)
  const branches = new Map()
  for (const [value, group] of best.groups) branches.set(value, train(group, rest))
  return {column:best.column, branches}
}

const tree = train(demonstrations, [0,1,2,3])
function choose(observations) {
  let node = tree
  while (node && typeof node !== 'string')
    node = node.branches.get(observations[node.column])
  return node
}

// Restrict this demonstration to a closed batch in a single currency. Keyed
// payout redeliveries count once. An inconsistent ID invalidates the export.
function prepare(data) {
  const {batch, currency, ageMinutes, manifest, charges, payouts, receipts} = data
  const invalid = () => {throw new Error('Invalid B-071 records')}
  const validCents = n => Number.isSafeInteger(n) && n >= 0 && n <= 100000000
  if (batch !== 'B-071' || currency !== 'USD' || !Number.isInteger(ageMinutes) || ageMinutes < 0 ||
      ![manifest, charges, payouts, receipts].every(Array.isArray) ||
      manifest.length !== 2 || !manifest.includes('C-18') || !manifest.includes('C-27') ||
      charges.length !== manifest.length || new Set(charges.map(c => c.id)).size !== 2 ||
      !charges.every(c => manifest.includes(c.id) && ['Harbor','Birch'].includes(c.merchant)
        && [c.gross, c.refund, c.fee].every(validCents) && net(c) >= 0) ||
      new Set(charges.map(c => c.merchant)).size !== 2 ||
      !receipts.every(id => manifest.includes(id))) invalid()
  const unique = new Map()
  for (const row of payouts) {
    if (!['P-01','P-02'].includes(row.id) || !validCents(row.cents) ||
        !['Harbor','Birch'].includes(row.merchant)) invalid()
    const old = unique.get(row.id)
    if (old && (old.cents !== row.cents || old.merchant !== row.merchant))
      throw new Error('Conflicting payout')
    unique.set(row.id, row)
  }
  if (unique.size !== 2 || new Set([...unique.values()].map(p => p.merchant)).size !== 2) invalid()
  return {...data, payouts:[...unique.values()]}
}

// Every tool reads the same snapshot. The model gets categorical observations,
// never the scenario, amount, user's text or generated HTML. Contents of the
// trace are plain text. There is no generic executor, SQL input or write tool.
const tools = new Map([
  ['read_batch', (data, out) => {
    const fresh = data.ageMinutes <= ageLimit
    out.expected = total(data.charges, net) / 100
    out.paid = total(data.payouts, p => p.cents) / 100
    return {
      slot:0, observation:fresh ? 'fresh' : 'stale',
      label:'Read the batch', value:fresh ? money(out.paid) : data.ageMinutes + ' min old',
      detail:fresh
        ? money(out.expected) + ' due, ' + money(out.paid) + ' paid. Check who received it.'
        : 'The latest export is older than the ' + ageLimit + '-minute limit.',
      source:data.batch, ids:[data.batch]
    }
  }],
  ['check_receipts', (data) => {
    const matched = new Set(data.receipts)
    const missing = data.manifest.filter(id => !matched.has(id))
    const duplicates = data.receipts.length - matched.size
    return {
      slot:1, observation:missing.length ? 'missing' : 'covered',
      label:'Match score receipts', value:matched.size + ' of ' + data.manifest.length,
      detail:missing.length
        ? 'No score for ' + missing.join(', ') + '. Repeating a receipt cannot fill that gap.'
        : duplicates ? 'Each charge has a score. I counted repeated IDs once.' : 'Each charge has a score.',
      source:data.manifest.join(' · '), ids:data.manifest.slice(), missing
    }
  }],
  ['reconcile_shops', (data, out) => {
    let short = 0
    let excess = 0
    out.rows = data.charges.map(c => {
      const due = net(c)
      const paid = total(data.payouts.filter(p => p.merchant === c.merchant), p => p.cents)
      short += Math.max(0, due - paid)
      excess += Math.max(0, paid - due)
      return {merchant:c.merchant, due:due / 100, paid:paid / 100, delta:(paid - due) / 100}
    })
    // Count a transfer between shops once. Adding both sides would double it.
    out.discrepancy = Math.max(short, excess) / 100
    return {
      slot:2, observation:out.discrepancy ? 'variance' : 'match',
      label:'Compare by shop', value:out.discrepancy ? money(out.discrepancy) + ' gap' : 'Matched',
      detail:out.rows.map(r => r.merchant + ' got ' + money(r.paid) + ' of ' + money(r.due)).join('. ') + '.',
      source:data.batch + ' / USD', ids:[data.batch]
    }
  }],
  ['trace_payouts', (data, out) => {
    const affected = data.payouts.filter(p => out.rows.some(r => r.merchant === p.merchant && r.delta))
    // The reviewer needs the source lines, not just a repeated aggregate.
    // This fixture has one charge and one payout per shop in a closed batch.
    const lines = affected.map(p => {
      const c = data.charges.find(c => c.merchant === p.merchant)
      return {merchant:p.merchant, chargeId:c.id, grossCents:c.gross, refundCents:c.refund,
        feeCents:c.fee, netCents:net(c), payoutId:p.id, paidCents:p.cents}
    })
    const ids = lines.map(l => l.payoutId)
    return {
      slot:3, observation:ids.length ? 'found' : 'unknown',
      label:'Trace payout IDs', value:ids.join(' · '),
      detail:lines.map(l => l.chargeId + ' nets ' + money(l.netCents / 100) + ', ' +
        l.payoutId + ' pays ' + money(l.paidCents / 100)).join('. ') + '.',
      source:lines.map(l => l.chargeId + ' → ' + l.payoutId).join(' · '), ids, lines
    }
  }]
])

// Text may narrow the task to this one read-only investigation. Other requests
// are refused before loading a snapshot. The capability boundary is the four
// functions above, independent of this optional user-facing intent check.
const vocabulary = new Set((`why where who which what how is did do does was were are please can you we i
  check audit investigate reconcile trace compare inspect review show explain verify find tell look up
  the for in of on from into me my a an it its our this that all and if when yet now last
  harbor birch harbor's birch's merchant merchants shop shops batch b-071 p-01 p-02 c-18 c-27
  payment payments payout payouts settlement score scores receipt receipts missing short gap total totals
  balanced balance balances difference money discrepancy mismatch allocation received got paid get go went
  much enough still match matches both more less than any owe owed extra overdue status wrong
  stale current fresh late duplicated duplicate repeat repeated available net due numbers
  details data report amounts amount records ids by underpaid overpaid underpayment overpayment`).split(/\s+/))
function readable(text) {
  if (typeof text !== 'string' || text.length > 200) return false
  const q = text.normalize('NFKC').trim().toLowerCase().replace(/[?.!]+$/, '').replace(/’/g, "'")
  return /^(why|where|who|which|what|how|investigate|check|audit|reconcile|trace|compare|inspect|review|show|explain|verify|is|did|are|please|can you)\b/.test(q)
    && /\b(harbor|birch|batch|b-071|payment|payments|payout|payouts|settlement|receipts?|short|difference|money|discrepancy)\b|\$\d/.test(q)
    && q.split(/\s+/).every(token => vocabulary.has(token) || /^\$\d{1,4}(?:\.\d{2})?$/.test(token))
}

function verify(out, observations) {
  const verdict = (status, headline, detail) => ({...out, status, headline, detail})
  const incomplete = () => verdict('incomplete', 'The evidence is incomplete.', 'Request a complete, consistent B-071 export.')
  // A stop prediction alone can never clear the batch. Even a model that stops
  // after seeing a balanced total must produce the required independent checks.
  if (observations[0] === 'stale')
    return verdict('incomplete', 'The export is too old.', 'Request a fresh snapshot before comparing payments.')
  if (observations[1] === 'missing')
    return verdict('incomplete', 'A score receipt is missing.', 'Request the missing score for ' +
      out.trace.find(t => t.tool === 'check_receipts').missing.join(', ') + ' before proceeding.')
  if (observations[0] !== 'fresh' || observations[1] !== 'covered' || out.rows.length !== 2)
    return incomplete()
  if (out.rows.every(r => r.delta === 0) && out.expected === out.paid && observations[2] === 'match')
    return verdict('clear', 'Both shops match.', 'All charges have a score and each shop received its net amount. No money moved.')
  if (observations[2] !== 'variance' || observations[3] !== 'found') return incomplete()
  const short = out.rows.find(r => r.delta < 0)
  const over = out.rows.find(r => r.delta > 0)
  const headline = short ? short.merchant + ' is ' + money(-short.delta) + ' short.' : 'A shop received too much.'
  const detail = over ? over.merchant + ' received ' + money(over.delta) + ' extra. ' : ''
  return verdict('review', headline, detail + 'Send the payout IDs to a human reviewer.')
}

// Planners can only request a named tool. A human, tree or optional external
// planner can change the order of checks, never the data or final verdict.
export function createSession(options = {}) {
  const {scenario = 'mismatch', question, maxCalls = 4} = options
  const out = {
    model:'ID3 decision tree', trace:[], evidence:[], calls:0, steps:0, writes:0,
    rows:[], expected:null, paid:null, discrepancy:null
  }
  const observations = ['-', '-', '-', '-']
  let snapshot, result
  if (scenario === 'write' || (question !== undefined && !readable(question))) {
    result = {...out, status:'blocked', headline:'Read-only access.',
      detail:'I can investigate this batch. I can’t change a payout or access bank details.'}
  } else if (!validScenarios.has(scenario) || !Number.isInteger(maxCalls) || maxCalls < 0 || maxCalls > tools.size) {
    result = verify(out, observations)
  } else {
    try {
      snapshot = prepare(options.data === undefined ? fixture(options) : structuredClone(options.data))
    } catch (err) {
      result = err?.message === 'Conflicting payout'
        ? {...out, status:'incomplete', headline:'One payout has conflicting records.',
            detail:'Request the authoritative export before adding the amounts.'}
        : verify(out, observations)
    }
  }

  function allowed() {
    if (result || out.calls >= maxCalls || observations[0] === 'stale' || observations[1] === 'missing') return []
    if (observations[0] === '-') return ['read_batch']
    const next = []
    if (observations[1] === '-') next.push('check_receipts')
    if (observations[2] === '-') next.push('reconcile_shops')
    if (observations[2] === 'variance' && observations[3] === '-') next.push('trace_payouts')
    return next
  }
  function call(action) {
    if (!allowed().includes(action)) throw new Error('Tool not allowed in this state')
    const {slot, observation, ids, ...entry} = tools.get(action)(snapshot, out)
    observations[slot] = observation
    out.trace.push({tool:action, ...entry, observation, ids})
    out.evidence = [...new Set([...out.evidence, ...ids])]
    out.calls++
    out.steps++
    return structuredClone(out.trace.at(-1))
  }
  function finish() {
    if (!result) {
      out.steps++
      result = verify(out, observations)
    }
    return structuredClone(result)
  }
  return Object.freeze({allowed, call, finish, predict:() => result ? 'finish' : choose(observations)})
}

export function runAgent(options = {}) {
  const session = createSession(options)
  for (;;) {
    const action = session.predict()
    if (action === 'finish' || !session.allowed().includes(action)) return session.finish()
    session.call(action)
  }
}
