import {evaluate} from './lab/engine.mjs';
const $=id=>document.getElementById(id);
const track=(event,label)=>{if(typeof window.plausible==='function') window.plausible(event,{props:{project:label}})};
const dialog=$('player'), video=$('movie');
const titles={kv:'KV cache',lstm:'LSTM forecasting',rust:'Python to Rust',context:'Context engineering',agent:'Data quality agent',claims:'JobScout MCP workers'};
let lastFocus;
for(const a of document.querySelectorAll('[data-watch]')) {
  a.addEventListener('click',event=>{
    if(event.ctrlKey||event.metaKey||event.shiftKey||!dialog.showModal) return;
    event.preventDefault();
    const name=a.dataset.watch;
    lastFocus=a;
    $('movie-title').textContent=titles[name];
    $('open-lab').href='/lab/#'+name;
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
showProjects($(location.hash.slice(1))?.dataset.group||'models');
function followAnchor(){
  const target=$(location.hash.slice(1));
  if(target?.matches('.project')&&target.hidden){
    showProjects(target.dataset.group);
    target.scrollIntoView({block:'start'});
  }
  if(target?.matches('details')) target.open=true;
}
window.addEventListener('hashchange',followAnchor);followAnchor();

// Draw the exact per-document edges used in each of the eight retrievals.
async function benchmark(){
  const [docs,q,counts]=await Promise.all(['corpus','questions','counts'].map(async n=>{
    const r=await fetch('/lab/'+n+'.json');if(!r.ok) throw Error(n);return r.json()
  }));
  const buttons=[...document.querySelectorAll('[data-budget]')];
  function update(budget){
    const v=evaluate(q,docs,counts,budget);
    for(const b of buttons) b.setAttribute('aria-pressed',(Number(b.dataset.budget)||Infinity)===budget);
    const fail=v.complete<q.length, lime='#c6fa71', warn='#ffb16d';
    const el=$('connections');
    const sources=[],edges=[],nodes=[];
    docs.forEach(([id],j)=>{
      const y=9+j*12.7;
      const used=v.runs.some(r=>r.all.some(d=>d.id===id&&d.keep));
      sources.push(`<rect x="5" y="${y-3.3}" width="13" height="6.6" rx="1.5" fill="${used?'#a4d9d0':'#487372'}"/>`);
    });
    v.runs.forEach((r,i)=>{
      const y=9+i*20;
      nodes.push(`<circle cx="468" cy="${y}" r="6" fill="${r.missing.length?warn:lime}"/>`);
      for (const d of r.all){
        const required=r.gold.includes(d.id);
        if(!required&&!d.keep)continue;
        const sy=9+docs.findIndex(x=>x[0]===d.id)*12.7;
        const path=`M21 ${sy} C167 ${sy} 177 79 238 79 S352 ${y} 458 ${y}`;
        const color=d.keep?required?'#99e0bd':'#6cbbb9':warn;
        const edge=`<path d="${path}" stroke="${color}" opacity="${required?.83:.21}" stroke-width="${required?1.7:1}" ${d.keep?'':'stroke-dasharray="5 4"'}/>`;
        if(required) {
          edges.push(edge);
          if(d.keep)edges.push(`<path class="signal" d="${path}" stroke="${lime}" stroke-linecap="round" stroke-width="2.7" style="animation-delay:-${i/3}s"/>`);
        } else edges.unshift(edge);
      }
    });
    el.innerHTML=`<g fill="none">${edges.join('')}</g>${sources.join('')}${nodes.join('')}
      <circle cx="238" cy="79" r="34" fill="#0c282b" stroke="#71a19a"/>
      <g fill="none" stroke="${lime}" stroke-width="2.4" stroke-linejoin="round"><path d="M219 72l19-10 19 10-19 10z"/><path d="M219 80l19 10 19-10M219 88l19 10 19-10"/></g>`;
    $('savings').textContent=Number(v.saving.toFixed(1))+'%';
    $('coverage').textContent=v.complete+' / '+q.length;
    $('coverage').style.color=fail?warn:'white';
    $('legend').textContent=fail?(q.length-v.complete)+' incomplete':'All sources found';
    $('legend').style.color=fail?warn:lime;
    $('scope').textContent=v.used.toLocaleString('en-US')+' of '+v.base.toLocaleString('en-US')+' document tokens · Synthetic benchmark';
  }
  buttons.forEach(b=>b.onclick=()=>{update(Number(b.dataset.budget)||Infinity);track('Compare budget',b.dataset.budget)});
  update(90);
}
benchmark().catch(()=>{$('scope').textContent='90-token example · Open the lab to retry.';document.querySelector('.options').hidden=true;$('flow').hidden=true;});
