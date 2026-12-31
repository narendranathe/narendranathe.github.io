'use strict';
// Bookmarks to earlier home pages go through previous.html, which knows where each part moved.
function followBookmark() {
  const key = location.hash.slice(1);
  if (!key) return;
  const target = document.getElementById(key);
  if (!target) {
    location.replace('/previous.html#' + key);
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
  const endpoint = 'https://api.github.com/repos/narendranathe/narendranathe.github.io/actions/workflows/project-examples.yml/runs?branch=main&per_page=1';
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
    link.textContent = 'Project tests · ' + status + ' · ' + date + age + ' ↗';
    link.href = 'https://github.com/narendranathe/narendranathe.github.io/actions/runs/' + run.id;
  } catch { /* The static link still opens the public run history. */ }
}
if (location.hostname === 'narendranathe.github.io') showSiteChecks();
