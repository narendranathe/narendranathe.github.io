// Native disclosure sections remain usable without JavaScript. Preserve direct links to
// the project tools, the timeline, and the established public case-study anchors.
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
  if(opened||related)requestAnimationFrame(()=>(related?controls:dest).scrollIntoView({block:'start',behavior:'instant'}));
}
for(const b of switches)b.addEventListener('click',()=>choose(b));
controls.hidden=false;
choose(switches[0]);
const reveal=()=>expandLink(location.hash.slice(1));
reveal();
window.addEventListener('hashchange',reveal);
document.addEventListener('click',e=>{
  const a=e.target.closest('a[href^="#"]');
  if(a&&a.hash===location.hash&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey)reveal();
});
