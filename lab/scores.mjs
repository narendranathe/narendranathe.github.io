// Replays the three saved cases of projects/score-coverage in the browser. No service calls.
export const EXPECTED = Array.from({length: 50}, (_, i) => i + 1)
const receipts = [...EXPECTED.slice(0, -1), 1]
export const CASES = {
  duplicate: ['Repeated score', 'Transaction 1 was scored twice and transaction 50 wasn’t scored at all. There are still 50 receipts, so a count looks right.', 'Version 1 · read from Redis'],
  late: ['Late score', 'Score 50 arrives and the next check saves version 2. Readers look up the newest version, so they skip the old count in Redis.', 'Version 2 · read from PostgreSQL'],
  outage: ['Redis offline', 'Redis is down. The reviewer still sees the last finished check, read straight from PostgreSQL.', 'Version 2 · read from PostgreSQL']
}
export function scored(name) {
  const ids = new Set(name === 'duplicate' ? receipts : [...receipts, 50])
  return EXPECTED.filter(id => ids.has(id))
}
const repo = 'https://github.com/narendranathe/fraud-detection-ml-platform/'
export function showScores(view) {
  document.title = 'Finding one missing fraud score among 50 receipts · Narendranath Edara'
  view.innerHTML = `<section class="deep"><div class="flex"><h1>Finding one missing fraud score among 50 receipts</h1><span class="flag">Sample data</span></div>
  <p class="lead">Fifty transactions went to the model and 50 receipts came back. One transaction was scored twice, so another was never scored. Matching IDs finds it.</p>
  <div class="grid"><div class="settings"><p class="eyebrow">Choose a case</p><div class="choices">${Object.entries(CASES).map(([key, [label]]) => `<button type="button" data-case="${key}" aria-pressed="false">${label}</button>`).join('')}</div>
  <p class="hint">PostgreSQL stores every version of the check. Redis keeps the counts for 60 seconds so a report opens faster.</p>
  <p class="note">The three results come from a test that ran with both services.</p></div>
  <div class="display" id="display" aria-live="polite" aria-atomic="true"></div></div>
  <nav class="lab-project" aria-label="Project links"><a href="${repo}tree/main/projects/score-coverage">Source</a><a href="${repo}actions/runs/50949722247">Test run</a><a href="/case-studies/payments/">Design and results</a></nav>
  <div class="investigate"><article><h2>Each check gets its own version</h2><p>When a late score arrives, the check runs again and saves a new version number. The version is part of the Redis key. An old count can stay in Redis without anyone reading it.</p></article>
  <article><h2>The report works without Redis</h2><p>If Redis can’t be reached, the report reads PostgreSQL. It’s slower and still correct. I also wrote the same lookup as a <a href="${repo}blob/main/projects/score-coverage/snowflake.sql">Snowflake SQL view</a> and tested its logic in DuckDB.</p></article></div></section>`
  const buttons = [...view.querySelectorAll('[data-case]')]
  const show = name => {
    const covered = new Set(scored(name))
    const [, note, source] = CASES[name]
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.case === name)))
    view.querySelector('#display').innerHTML = `<div class="flex"><p class="eyebrow">50 transactions</p><span class="key">${source}</span></div>
      <div class="scoregrid" aria-hidden="true">${EXPECTED.map(id => `<span${covered.has(id) ? '' : ' class="missing"'}>${id}</span>`).join('')}</div>
      <p class="large">${covered.size} of 50 scored</p><p>${note}</p>`
  }
  buttons.forEach(b => b.addEventListener('click', () => show(b.dataset.case)))
  show('duplicate')
}
