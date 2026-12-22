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
  if(page && (opened || related || dest.matches('.chapter, .chapter>section, #about, #research, #decisions, #definitions, #refresh'))) {
    const top=opened || (dest.matches('#definitions,#refresh') && innerWidth<760) ? dest : page;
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
