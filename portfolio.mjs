const $=id=>document.getElementById(id);
const track=(event,label)=>{if(typeof window.plausible==='function') window.plausible(event,{props:{project:label}})};
const dialog=$('player'), video=$('movie');
const titles={browser:'Settlement agent · Browser test',planner:'Qwen tool selection',trace:"Settlement agent",kv:'KV caching',filings:'Filing Lens',lstm:'Forecasting exercise',rust:'Release-rule comparison',context:'Context engineering',agent:'Data quality agent',settlement:'Settlement Control'};
let lastFocus;
for(const a of document.querySelectorAll('[data-watch]')) {
  a.addEventListener('click',event=>{
    if(event.ctrlKey||event.metaKey||event.shiftKey||!dialog.showModal) return;
    event.preventDefault();
    const name=a.dataset.watch;
    lastFocus=a;
    $('movie-title').textContent=titles[name];
    $('open-lab').href=({browser:'/#investigate',planner:'/#model',trace:'/#investigate',filings:'https://financial-data-lab.narendranath9.chatgpt.site/',settlement:'https://financial-data-lab.narendranath9.chatgpt.site/?view=settlement'})[name] || '/lab/#'+name;
    $('open-mp4').href=a.href;
    const source=document.querySelector('[data-source="'+(name==='browser'?'trace':name)+'"]') ??
      $(name)?.querySelector('.story .actions a[href^="https://github.com/"]');
    const sourceLink=$('open-source');
    sourceLink.hidden=!source;
    if(source)sourceLink.href=source.href;
    const file={lstm:'train_lstm.py',rust:'policy.rs'}[name];
    if(file)sourceLink.href='https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/'+file;
    video.poster='/static/demos/'+name+(['trace','planner','browser'].includes(name)?'.jpg':'.webp');
    video.src=a.href;
    const captions=document.createElement('track');
    captions.kind='captions';captions.label='English';captions.srclang='en';
    captions.src='/static/demos/'+name+'.vtt';
    video.replaceChildren(captions);
    captions.default=true;
    dialog.showModal();
    video.play().catch(()=>{ /* Native controls remain available. */ });
    track('Play demo',name);
  });
}
dialog.addEventListener('close',()=>{
  video.pause();video.removeAttribute('src');video.load();
  lastFocus?.focus({preventScroll:true});
});
$('close-video').onclick=()=>dialog.close();
$('open-lab').addEventListener('click',()=>dialog.close());
dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
for(const a of document.querySelectorAll('a[href^="/lab/"],a[href^="/static/resume.pdf"],a[href^="mailto:"]')) {
  a.addEventListener('click',()=>track(a.href.includes('resume.pdf')?'Resume Download':a.protocol==='mailto:'?'Email':'Open demo',a.hash.slice(1)||'portfolio'));
}
const chooser=document.querySelector('.project-tabs');
const filters=[...chooser.querySelectorAll('button')];
const projects=[...document.querySelectorAll('.project[data-group]')];
function showProjects(group){
  for(const b of filters)b.setAttribute('aria-pressed',String(b.dataset.show===group));
  for(const card of projects)card.hidden=group!=='all'&&card.dataset.group!==group;
  const visible=projects.filter(card=>!card.hidden);
  for(const card of projects)card.classList.toggle('wide-feature',visible.length%2===1 && card===visible.at(-1));
}
for(const b of filters)b.onclick=()=>{
  if($(location.hash.slice(1))?.matches('.project'))history.replaceState(null,'','#videos');
  showProjects(b.dataset.show);
  track('Filter demos',b.dataset.show);
};
chooser.hidden=false;
showProjects($(location.hash.slice(1))?.dataset.group||'all');
function followAnchor(){
  const target=$(location.hash.slice(1));
  if(target?.matches('.project')&&target.hidden){
    showProjects(target.dataset.group);
    target.scrollIntoView({block:'start'});
  }
  if(target?.matches('details')) {
    const card=target.closest('.project');
    if(card?.hidden)showProjects(card.dataset.group);
    target.open=true;
    if(card)target.scrollIntoView({block:'start'});
  }
}
window.addEventListener('hashchange',followAnchor);followAnchor();

// Same cents and balances as the versioned settlement replay.
const scenarioButtons=[...document.querySelectorAll('[data-payout]')];
function payout(caseName){
  const wrong=caseName==='offset';
  for(const b of scenarioButtons)b.setAttribute('aria-pressed',String(b.dataset.payout===caseName));
  const harbor=wrong?820:960, birch=1500-harbor;
  $('harbor').textContent='$'+harbor;
  $('birch').textContent='$'+birch;
  $('allocation').style.setProperty('--paid',100*harbor/1500+'%');
  $('allocation').classList.toggle('balanced',!wrong);
  $('delta').textContent=wrong?'$140 short':'$0 short';
  $('allocation-decision').textContent=wrong?'Review Harbor’s payout. Birch received the difference.':'Both merchants match. The allocation check passes.';
}
for(const button of scenarioButtons)button.onclick=()=>payout(button.dataset.payout);
// The links also work with scripts disabled. Scrolling never moves keyboard focus.
const roleLinks=[...document.querySelectorAll('.stops a')];
const careers=roleLinks.map(a=>$(a.hash.slice(1)));
let activeRole,framePending=false;
function followRole(){
  framePending=false;
  const threshold=Math.max(116,innerHeight*.35);
  let next=0;
  for(let i=1;i<careers.length;i++)if(careers[i].getBoundingClientRect().top<=threshold)next=i;
  if(next===activeRole)return;
  activeRole=next;
  roleLinks.forEach((a,i)=>{
    if(i===next)a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
    careers[i].classList.toggle('in-view',i===next);
  });
}
function requestRole(){
  if(!framePending){framePending=true;requestAnimationFrame(followRole)}
}
if(careers.length && careers.every(Boolean)){
  addEventListener('scroll',requestRole,{passive:true});
  addEventListener('resize',requestRole);
  addEventListener('pageshow',requestRole);
  addEventListener('hashchange',requestRole);
  requestRole();
}

// Local replay of projects/score-coverage/integration.py. No financial data or service calls.
const choices=document.querySelector('.coverage-choices');
if(choices){
  const buttons=[...choices.querySelectorAll('button')];
  const expected=Array.from({length:50},(_,i)=>i+1);
  const attempts=[...expected.slice(0,-1),1];
  const cases={
    duplicate:['Transaction 1 appears twice. Transaction 50 has no score. Counting receipts hides the gap.','Revision 1 · Redis cache hit'],
    late:['Score 50 arrives. The new revision gets a different cache key, so the old count can’t hide the update.','Revision 2 · PostgreSQL read'],
    outage:['Redis is unavailable. The reviewer still sees the last completed check directly from PostgreSQL.','Revision 2 · PostgreSQL fallback']
  };
  function showCase(key){
    const scored=new Set(key==='duplicate'?attempts:[...attempts,50]);
    const covered=expected.filter(x=>scored.has(x));
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.case===key)));
    $('score-grid').replaceChildren(...expected.map(id=>{
      const cell=document.createElement('span');
      cell.textContent=String(id).padStart(2,'0');
      cell.classList.toggle('missing',!scored.has(id));
      return cell;
    }));
    $('score-count').textContent=covered.length+' of '+expected.length+' scored';
    $('score-note').textContent=cases[key][0];
    $('score-source').textContent=cases[key][1];
  }
  buttons.forEach(b=>b.addEventListener('click',()=>showCase(b.dataset.case)));
  showCase('duplicate');
  choices.hidden=false;
}
