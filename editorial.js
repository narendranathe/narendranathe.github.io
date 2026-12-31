'use strict';
// Keep bookmarks to the two earlier layouts working without hijacking new anchors.
const archived = new Set(["site-header", "menu", "home", "overview", "hero", "work", "production-title", "projects", "agent-work", "projects-title", "contact", "refresh", "refresh-title", "retry-actions", "deliver", "restore", "batch-result", "decisions", "work-title", "design", "priorities", "rollout", "incidents", "systems", "experience", "diagram-az-title", "diagram-az-desc", "pipeline", "provisioning", "releases", "maintenance-recovery", "engineering", "skills", "skills-title", "definitions", "incremental", "data-platforms", "score-grid", "score-count", "score-note", "score-source", "agent-lab", "agent-demo", "replay-qwen", "investigate", "agent-screen", "case-form", "scenario", "amount-field", "shift", "mode", "trace", "trace-mode", "counter", "flow", "observation", "model", "prompts", "prompt-list", "evaluation", "eval-chart", "eval-status", "cases", "case-results", "rerun", "gallery", "videos", "filings", "context", "kv", "lstm", "settlement", "payouts", "allocation", "harbor", "birch", "delta", "allocation-decision", "rust", "agent", "streaming", "fraud", "hooks", "challenges", "try", "try-title", "progress", "audit", "order-lines", "total-label", "order-sum", "audit-answer", "retry", "send", "clash", "replay-answer", "ledger", "commit-state", "balances", "writes", "duplicates", "balance", "budget", "cap", "minus", "limit", "plus", "budget-answer", "evidence", "coverage-count", "evidence-list", "token-use", "next-demo", "finish-demo", "reset-demo", "about", "career-title", "role-exponent", "role-missouri", "role-c2fo", "role-udaan", "role-zomato", "research", "reconciliation", "settlement-demo", "scenario-label", "feed-case", "ref-a", "raw-a", "ref-b", "raw-b", "ref-sum", "raw-sum", "decision", "why", "modeling", "inflated", "explain", "footer-year", "player", "movie-title", "close-video", "movie", "open-lab", "open-source", "open-mp4"]);
const replayIds = new Set(['advance', 'again', 'anim-refunds', 'anim-renewals', 'available', 'back', 'balance', 'bar', 'bl-card', 'bl-desc', 'bl-face', 'bl-lattice', 'bl-paper', 'bl-title', 'changed', 'choices', 'close', 'contact', 'data-platforms', 'decision', 'definitions', 'deliver', 'download', 'events', 'fade', 'flowstatus', 'form', 'fresh', 'git', 'green', 'grid', 'held', 'hero', 'home', 'inspect', 'join-example', 'ledger', 'linkedin', 'links', 'mail', 'mask', 'math', 'movie', 'movie-title', 'next', 'paid', 'pd', 'play', 'player', 'portability', 'portable', 'projects', 'pt', 'question', 'reconciliation', 'refunds', 'renewals', 'repeat', 'reserved', 'restart', 'restore', 'retry', 'rt-desc', 'rt-lattice', 'rt-lid', 'rt-money', 'rt-package', 'rt-scan', 'rt-side', 'rt-title', 'savefilm', 'side', 'skills', 'step', 'stock', 'sum', 'tile', 'top', 'trail', 'units', 'why']);
function followBookmark() {
  const key = location.hash.slice(1);
  if (!key) return;
  const target = document.getElementById(key);
  if (!target) {
    const archiveFirst = ['systems','data-platforms','reconciliation','retry'].includes(key);
    const page = archiveFirst ? 'previous.html' : replayIds.has(key) ? 'replays.html' : archived.has(key) ? 'previous.html' : '';
    if (page) location.replace(page + '#' + key);
    return;
  }
  if (key === 'resume') target.querySelector('h2').scrollIntoView();
  const disclosure = target.closest('details');
  if (disclosure) {
    disclosure.open = true;
    target.scrollIntoView();
  }
}
addEventListener('hashchange', followBookmark);
followBookmark();

// The native disclosures are also the mobile and no-script versions of the map.
const map = document.querySelector('#tool-map');
const lines = document.querySelector('#connections');
const jobs = document.querySelector('#places');
const tools = document.querySelector('#instruments');
const edges = [];
const kinds = {paid:'Paid work', personal:'Personal project', open:'Open source'};
const byName = new Map();
function control(group, label) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.setAttribute('aria-controls', 'examples');
  button.addEventListener('click', () => choose(button));
  group.append(button);
  return button;
}
for (const place of document.querySelectorAll('#tool-list details')) {
  const summary = place.querySelector('summary');
  const kind = place.dataset.kind;
  summary.dataset.label = kinds[kind];
  const origin = control(jobs, summary.textContent);
  for (const evidence of place.querySelectorAll('a')) {
    const name = evidence.dataset.tool;
    if (!byName.has(name)) byName.set(name, control(tools, name));
    const destination = byName.get(name);
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.classList.add(kind);
    lines.append(path);
    edges.push({origin, destination, kind, evidence, path});
  }
}
function choose(selected) {
  const examples = document.querySelector('#examples');
  examples.replaceChildren();
  map.querySelectorAll('button').forEach(button => {
    button.classList.remove('match');
    button.setAttribute('aria-pressed', String(button === selected));
  });
  document.querySelector('#selection').textContent = selected.textContent;
  for (const {origin, destination, evidence, path, kind} of edges) {
    const matches = selected === origin || selected === destination;
    path.classList.toggle('active', matches);
    if (!matches) continue;
    const other = selected === origin ? destination : origin;
    other.classList.add('match');
    const link = evidence.cloneNode(true);
    link.textContent = other.textContent + ' · ' + evidence.textContent;
    link.setAttribute('aria-label', kinds[kind] + ' · ' + link.textContent);
    examples.append(link);
    lines.append(path);
  }
}
function drawLines() {
  const {top, width} = lines.getBoundingClientRect();
  if (!width) return;
  const mid = node => {
    const box = node.getBoundingClientRect();
    return box.top + box.height / 2 - top;
  };
  for (const {origin, destination, path} of edges) {
    const start = mid(origin), end = mid(destination);
    path.setAttribute('d', 'M0 '+start+' C'+width*.5+' '+start+' '+width*.5+' '+end+' '+width+' '+end);
  }
}
choose(jobs.firstElementChild);
map.hidden = false;
document.getElementById('skills').classList.add('enhanced');
drawLines();
if (window.ResizeObserver) new ResizeObserver(drawLines).observe(lines);
else addEventListener('resize',drawLines);

// Explicit playback only. Keep direct MP4 links usable without dialog support.
const viewer = document.querySelector('#screening');
const film = viewer.querySelector('video');
for (const link of document.querySelectorAll('[data-film]')) {
  link.addEventListener('click', event => {
    if (!viewer.showModal || event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    const name = link.dataset.film;
    document.getElementById('film-title').textContent = link.firstChild.textContent + ' · Sample data';
    film.poster = 'static/demos/' + name + (name === 'trace' ? '.jpg' : '.webp');
    const captions = document.createElement('track');
    captions.kind = 'captions';
    captions.label = 'English';
    captions.srclang = 'en';
    captions.default = true;
    captions.src = 'static/demos/' + name + '.vtt';
    film.replaceChildren(captions);
    film.src = link.href;
    captions.track.mode = 'showing';
    viewer.showModal();
  });
}
viewer.querySelector('button').onclick = () => viewer.close();
viewer.addEventListener('close', () => {
  // A queued close event can arrive after a second clip has opened.
  if (viewer.open) return;
  film.pause();
  film.removeAttribute('src');
  film.replaceChildren();
  film.load();
});

// Only the hosted site looks up a public run. Leave the workflow link in place
// when offline, throttled or when GitHub has no matching run.
async function showSiteChecks() {
  const endpoint = 'https://api.github.com/repos/narendranathe/narendranathe.github.io/actions/workflows/deploy.yml/runs?branch=main&per_page=1';
  try {
    const response = await fetch(endpoint, {credentials:'omit', referrerPolicy:'no-referrer'});
    if (!response.ok) return;
    const run = (await response.json()).workflow_runs?.[0];
    if (!run || !Number.isSafeInteger(run.id)) return;
    const when = Date.parse(run.updated_at);
    if (!Number.isFinite(when)) return;
    const date = new Date(when).toLocaleDateString('en-US', {year:'numeric', month:'short', day:'numeric', timeZone:'UTC'});
    const status = {failure:'failed',success:'passed',timed_out:'timed out',cancelled:'cancelled'}[run.conclusion]
      || (run.conclusion || run.status || 'unknown').replaceAll('_',' ');
    const age = Date.now() - when > 7 * 86400000 ? ' · Over a week old' : '';
    const link = document.getElementById('site-checks');
    link.textContent = 'Site checks and deploy · ' + status + ' · ' + date + age + ' ↗';
    link.href = 'https://github.com/narendranathe/narendranathe.github.io/actions/runs/' + run.id;
  } catch { /* The static link still opens the public run history. */ }
}
if (location.hostname === 'narendranathe.github.io') showSiteChecks();
