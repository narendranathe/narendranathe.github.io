// A fragment selects a detail view in CSS. Reveal the right decision or
// nested disclosure for readers who open a deep link or use browser history.
const controls=document.querySelector('.choices');
const switches=[...controls.querySelectorAll('button')];
function choose(button){
  for(const b of switches){
    b.setAttribute('aria-pressed',String(b===button));
    document.getElementById(b.getAttribute('aria-controls')).hidden=b!==button;
  }
}
function expandLink(id){
  const dest=document.getElementById(id);
  if(!dest)return;
  const related=switches.find(b=>b.getAttribute('aria-controls')===id);
  if(related)choose(related);
  let opened=false;
  for(let p=dest;p;p=p.parentElement)if(p.tagName==='DETAILS'&&!p.open){
    p.open=true;opened=true;
  }
  const page=dest.closest('.detail-view');
  if(page && (opened || related || dest.matches('.chapter, .chapter>section:first-child, #about, #research, #decisions, #definitions, #refresh'))) {
    const top=opened || (dest.matches('#definitions') && innerWidth<760) ? dest : page;
    requestAnimationFrame(()=>top.scrollIntoView({block:'start',behavior:'instant'}));
  }
}
for(const b of switches)b.addEventListener('click',()=>{
  choose(b);
  history.replaceState(null,'','#'+b.getAttribute('aria-controls'));
});
controls.hidden=false;
choose(switches[0]);
const reveal=()=>expandLink(location.hash.slice(1));
reveal();
window.addEventListener('hashchange',reveal);
document.addEventListener('click',e=>{
  const a=e.target.closest('a[href^="#"]');
  if(a&&a.hash===location.hash&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey)reveal();
});

// Illustrate an idempotent upsert with absolute inventory counts, never customer data.
const initial = [['A',10],['B',6]];
const delivery = new Map([['A',12],['C',4]]);
let stock = new Map(initial);
const applyButton = document.getElementById('deliver');
function renderBatch(reset = false) {
  let changes = 0;
  if (reset) stock = new Map(initial);
  for (const row of document.querySelectorAll('.retry-sample tbody tr')) {
    const key = row.cells[0].textContent;
    const before = stock.get(key);
    if (!reset && delivery.has(key)) stock.set(key,delivery.get(key));
    const current = stock.get(key);
    if (before !== current) changes++;
    row.cells[2].textContent = current ?? '-';
    row.cells[3].textContent = reset ? '-' : before === current ? 'Unchanged' : before === undefined ? 'Inserted' : 'Updated';
  }
  const total = [...stock.values()].reduce((a,b)=>a+b,0);
  const result = reset ? ' before delivery' : ' · '+changes+' changes';
  document.getElementById('batch-result').textContent = stock.size+' items · '+total+' units'+result;
  applyButton.textContent = reset ? 'Apply batch' : 'Replay same batch';
}
applyButton.addEventListener('click',()=>renderBatch());
document.getElementById('restore').addEventListener('click',()=>renderBatch(true));
document.getElementById('retry-actions').hidden = false;
