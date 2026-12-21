const $=id=>document.getElementById(id);
const track=(event,label)=>{if(typeof window.plausible==='function') window.plausible(event,{props:{project:label}})};
const dialog=$('player'), video=$('movie');
const titles={filings:'Filing Lens',lstm:'LSTM forecasting',rust:'Python to Rust',context:'Context engineering',agent:'Data quality agent',settlement:'Settlement Control'};
let lastFocus;
for(const a of document.querySelectorAll('[data-watch]')) {
  a.addEventListener('click',event=>{
    if(event.ctrlKey||event.metaKey||event.shiftKey||!dialog.showModal) return;
    event.preventDefault();
    const name=a.dataset.watch;
    lastFocus=a;
    $('movie-title').textContent=titles[name];
    $('open-lab').href=({filings:'https://financial-data-lab.narendranath9.chatgpt.site/',settlement:'https://financial-data-lab.narendranath9.chatgpt.site/?view=settlement'})[name] || '/lab/#'+name;
    $('open-mp4').href=a.href;
    const source=document.querySelector('[data-source="'+name+'"]') ??
      $(name)?.querySelector('.story .actions a[href^="https://github.com/"]');
    const sourceLink=$('open-source');
    sourceLink.hidden=!source;
    if(source)sourceLink.href=source.href;
    video.poster='/static/demos/'+name+'.webp';
    video.src=a.href;
    const captions=document.createElement('track');
    captions.kind='captions';captions.label='English';captions.srclang='en';
    captions.src='/static/demos/'+name+'.vtt';
    video.replaceChildren(captions);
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
}
for(const b of filters)b.onclick=()=>{
  if($(location.hash.slice(1))?.matches('.project'))history.replaceState(null,'','#projects');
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
