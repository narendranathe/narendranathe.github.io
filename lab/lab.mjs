import {kv,lstm,rust} from './deep.mjs?v=75e67feb9';
const additional={kv,lstm,rust};
import {evaluate} from './engine.mjs';
import {investigate, classify} from './agent.mjs';
const $ = id => document.getElementById(id);
const $$ = sel => Array.from(document.querySelectorAll(sel));
const read = async name => {
  const r=await fetch(new URL(name+'.json',import.meta.url));
  if(!r.ok) throw Error(name);
  return r.json();
};
const repo='https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/';
const code='https://github.com/narendranathe/job-scout/tree/f4c4051a5ed25a055d54aea00dcd8b0eaaf34aff/backend/direct/mcp_server';
const pages={
 agent: {
  title:'Can I trust this report?',lead:'Ask a question, change the data and follow the checks a local agent chooses.',
  source:'agent.mjs',tag:'Synthetic data',steps:[
   ['Request','A question about revenue, freshness or missing scores.'],
   ['Intent classifier','Compare words with 21 labeled examples. Stop on ambiguity.'],
   ['Read-only tools','Pick a check, inspect its result and call a follow-up if needed.'],
   ['Decision','Show the evidence and recommend whether to publish.']],
  limit:'The router uses nearest-neighbor text classification and a fixed policy. The checks run locally on sample rows. No LLM or external database is called. A “hold” is a recommendation.'
 },
 context:{
  title:'How much context is enough?',lead:'Give the same eight questions a smaller evidence budget. See which answers lose a source.',
  source:'engine.mjs',tag:'o200k_base',steps:[
    ['Question set','Eight labeled questions, each requiring one or two sources.'],
    ['Retrieval','BM25 ranks 12 short runbook entries for each question.'],
    ['Token budget','Pack whole entries in rank order, skipping any that do not fit.'],
    ['Evaluation','Check whether the selected set includes every required source.']],
  limit:'The baseline includes all 12 documents for every question. Input counts cover retrieved text only, including headings and separators. Labels are used only after selection. These eight synthetic cases measure evidence coverage. They do not measure generated answers, latency or a change in an API bill.'
 },
 claims:{
  title:'Who gets the task?',lead:'Replay a real SQLite race between independent workers calling the same JobScout MCP tool.',
  source:'record_claims.py',tag:'Recorded trace',steps:[
    ['Queue','Seed one synthetic task in a new SQLite database.'],
    ['Concurrent clients','Release worker threads together. Each opens its own connection.'],
    ['Lease','One worker claims the task. The rest see an active lease.'],
    ['Approval','The winner requests approval. An unapproved status change fails.']],
  limit:'These are captured outputs of the Python functions behind the MCP server. The test uses a temporary local database and bypasses network transport. It never contacts an employer or submits an application. Each button replays the corresponding trace.'
 }
};
function shell(key,settings){
  const p=pages[key];
  document.title=p.title+' | Naren Edara';
  $('view').innerHTML=`<div class="flex"><h1>${p.title}</h1><span class="flag">${p.tag}</span></div>
  <p class="lead">${p.lead}</p>
  <div class="grid"><div class="settings">${settings}</div><div id="display" class="display" aria-live="polite" aria-atomic="true"></div></div>
  <section class="copy"><h2>How it works</h2>
  <div class="legs">${p.steps.map(([title,detail])=>`<div><b>${title}</b><p>${detail}</p></div>`).join('')}</div>
  <p>${p.limit}</p><a href="${repo+p.source}">View source</a><a href="${repo}checks.mjs">Regression tests</a>${key==='claims'?`<a href="${code}">MCP server</a><a href="races.json">Recorded JSON</a>`:''}
  ${key==='context'?`<a href="${repo}tokenize.mjs">Tokenizer</a><a href="questions.json">Question set</a>`:''}
  <a href="/static/demos/${key}.mp4">Watch MP4</a>
  <a href="${{agent:'#lstm',claims:'#rust',context:'#kv'}[key]}">${{agent:'Forecast the next delay',claims:'Test the Rust release rule',context:'Inspect the KV cache'}[key]}</a>
  <div id="proof"></div></section>`;
}
function buttons(labels,sel=0){
  return `<div class="choices">${labels.map((label,i)=>`<button aria-pressed="${sel===i}" id="pick${i}">${label}</button>`).join('')}</div>`;
}
function select(i) {$$('.choices button').forEach((el,j)=>el.setAttribute('aria-pressed',i===j));}
function focusResult(){if(matchMedia('(max-width:760px)').matches)$('display').scrollIntoView({block:'start'});}
const nf = n=>n.toLocaleString('en-US');
const outcome = (warn,h,p)=>`<div class="result ${warn?'warn':''}"><h3>${h}</h3><p>${p}</p></div>`;
let loaded;
function showAgent(training){
  const samples=['Why is order revenue inflated?', 'Is this dashboard stale?', 'Are fraud scores missing?'];
  const params={revenue:['Line items on order 81','lines',1,5,''],freshness:['Time since last update','lag',0,45,' min'],receipt:['Stored predictions','receipts',2,5,' of 5']};
  const config={lines:2,lag:22,receipts:4};
  shell('agent',`<p class="eyebrow">Investigation</p>${buttons(['Revenue','Freshness','Scores'])}
    <form id="ask"><label>Question<input type="text" id="question" value="${samples[0]}" autocomplete="off" maxlength="150"></label></form>
    <div id="setting"></div>
    <button class="action" type="submit" form="ask">Run checks</button>
    <p class="note">Read-only · Local classifier · No API key</p>`);
  function update(){
    const q=$('question').value;
    const intent=classify(q,training);
    const i=Object.keys(params).indexOf(intent);
    select(i);
    if(i===-1) $('setting').innerHTML='<p class="note">Choose an example to see available checks.</p>';
    else if($('slider')?.dataset.intent!==intent){
      const [title,field,min,max,unit]=params[intent];
      $('setting').innerHTML=`<label for="slider" class="flex">${title}<output id="qty">${config[field]+unit}</output></label>
        <input id="slider" class="range" data-intent="${intent}" type="range" min="${min}" max="${max}" value="${config[field]}">`;
      $('slider').oninput=()=>{ config[field]=Number($('slider').value);$('qty').textContent=config[field]+unit;update();};
    }
    const result=investigate(q,training,config);
    $('display').innerHTML=`<div class="flex"><p class="eyebrow">Execution trace</p><span class="mono">${result.trace.length} steps</span></div>
      <div class="trace">${result.trace.map((x,i)=>`<article><span class="index">0${i+1}</span><div><div class="flex"><b>${x.label}</b><strong class="value">${x.value}</strong></div><p>${x.detail}</p></div></article>`).join('')}</div>
      ${outcome(result.state!=='pass',result.headline,result.detail)}`;
  }
  $$('button[id^=pick]').forEach((el,i)=>el.onclick=()=>{$('question').value=samples[i];update();});
  $('ask').onsubmit=e=>{e.preventDefault();update();focusResult()};
  $('question').oninput=()=>{$('display').innerHTML='<p class="eyebrow">Ready to investigate</p><p class="lead">Run checks to route this question.</p>'; select(-1);$('setting').replaceChildren();};
  update();
}
function showContext(q,docs,counts){
  const options=[Infinity,90,60];
  shell('context',`<p class="eyebrow">Tokens per question</p>${buttons(['Full library','90 tokens','60 tokens'],1)}
    <div><label for="slider" class="flex">Custom budget<output id="qty"></output></label>
    <input type="range" class="range" id="slider" min="35" max="200" value="90"></div>
    <div class="trace"><article><span class="index">A</span><div><b>Full library</b><p>Send all 12 documents for every question.</p></div></article>
    <article><span class="index">B</span><div><b>Rank and select</b><p>Choose the highest-ranked documents that fit the limit.</p></div></article></div>
    <p class="note">Only retrieved document tokens are counted.</p>`);
  let chosen=0;
  function update(budget){
    const v=evaluate(q,docs,counts,budget);
    select(options.indexOf(budget));
    $('qty').value=budget===Infinity?'All':budget;
    $('slider').value=budget===Infinity?200:budget;
    $('slider').setAttribute('aria-valuetext',budget===Infinity?'Full library':budget+' tokens');
    $('display').innerHTML=`<p class="eyebrow">Eight-question benchmark</p><div class="split">
    <div><div class="large">${Number(v.saving.toFixed(1))}%</div><p>fewer input tokens</p></div>
    <div><div class="large" style="color:var(--${v.complete===8?'ink':'orange'})">${v.complete} / 8</div><p>complete evidence sets</p></div></div>
    <div class="meter"><span>Baseline</span><div class="bar"><i style="width:100%"></i></div><strong>${nf(v.base)}</strong></div>
    <div class="meter"><span>Selected</span><div class="bar hot"><i style="width:${100*v.used/v.base}%"></i></div><strong>${nf(v.used)}</strong></div>
    <div class="inspect"><p class="cap">Inspect a question</p><div class="heat">${v.runs.map((r,i)=>`<button class="${r.missing.length?'missed':''}" aria-label="Question ${i+1}, ${r.missing.length?'incomplete':'complete'}">Q${i+1}</button>`).join('')}</div><div id="answer"></div></div>`;
    function inspect(i){
      chosen=i;
      const r=v.runs[i];
      $$('.heat button').forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
      $('answer').innerHTML=`<b>${r.query}</b><div class="chips">${r.gold.map(id=>`<span class="${r.missing.includes(id)?'missed':''}">${r.missing.includes(id)?'Missing':'Kept'} · ${docs.find(d=>d[0]===id)[1]}</span>`).join('')}</div>`;
      $('proof').innerHTML=`<details class="proof"><summary>Q${i+1} · Inspect ranked passages (${r.used} tokens selected)</summary>${r.all.map(p=>`<p><b>${p.keep?'Kept':'Omitted'} · ${p.title} · ${p.tokens} tokens</b><br>${p.body}</p>`).join('')}</details>`;
    }
    $$('.heat button').forEach((b,i)=>b.onclick=()=>inspect(i));inspect(chosen);
  }
  $$('.choices button').forEach((b,i)=>b.onclick=()=>update(options[i]));
  $('slider').oninput=()=>update(Number($('slider').value));
  update(90);
}
function showClaims(data){
  let active=2, stage=2;
  shell('claims',`<p class="eyebrow">Concurrent workers</p>${buttons(['2 workers','8 workers','20 workers'],2)}
    <div class="trace"><article><span class="index">01</span><div><b>claim_role</b><p>One queue item, one active lease.</p></div></article>
    <article><span class="index">02</span><div><b>request_approval</b><p>The winner asks for human review.</p></div></article>
    <article><span class="index">03</span><div><b>record_outcome</b><p>Try to change status without a code.</p></div></article></div>
    <button class="action" id="advance">Restart replay</button>`);
  function update(){
    const r=data.runs[active], done=stage>0;
    select(active);
    $('advance').textContent=['Replay race','Test approval gate','Restart replay'][stage];
    const x=(r.claims.findIndex(c=>c[0]===r.winner)%10+.5)*100/r.count*(r.count===20?2:1);
    $('display').innerHTML=`<div class="flex"><p class="eyebrow">SQLite · One task</p><span class="mono">${done?'Lease active':'Ready'}</span></div>
      <div class="lanes" style="--columns:${Math.min(r.count,10)}">${r.claims.map(([id,code])=>`<div class="worker ${done&&id===r.winner?'winner':''}" aria-label="${id} ${done?code:'waiting'}">${id}</div>`).join('')}</div>
      <svg class="bus" viewBox="0 0 500 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 0V22H500V0 M250 22V60" fill="none" stroke="#547977" stroke-width="1.5"/>${done?`<path d="M${(x-5)*500/90} 0V22H250V60" fill="none" stroke="var(--lime)" stroke-width="2.5"/>`:''}</svg>
      <div class="route">${done?r.winner+' owns the lease':'No worker owns the lease'}</div>
      <div class="split" style="margin:20px 0"><div><div class="large">${done?1:0}</div><p>claim accepted</p></div><div><div class="large" style="color:var(--ink)">${done?r.count-1:0}</div><p>duplicates blocked</p></div></div>
      ${stage===2?outcome(true,'Approval required','The write failed. The task stays in review until a human approves it.'):stage===1?outcome(false,'One winner','The lease lets '+r.winner+' prepare the task. Can it mark the work complete?'):outcome(false,'Same key, same start','Each worker opens its own database connection.') }`;
  }
  $$('.choices button').forEach((b,i)=>b.onclick=()=>{active=i;stage=0;update()});
  $('advance').onclick=()=>{stage=(stage+1)%3;update();focusResult()};
  update();
}
async function render(){
  const requested=location.hash.slice(1);
  const key=Object.hasOwn(pages,requested)||Object.hasOwn(additional,requested)?requested:'agent';
  $$('nav[aria-label="Experiments"] a').forEach(a=>{if(a.hash==='#'+key)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
  if(Object.hasOwn(additional,key)){
    $('view').innerHTML='<p>Loading the experiment…</p>';
    await additional[key]();
    if(location.hash==='#'+key)window.scrollTo(0,0);
    return;
  }
  loaded??=Promise.all(['router','questions','corpus','counts','races'].map(read));
  const [training,q,docs,counts,races]=await loaded;
  if(location.hash.slice(1)!==requested)return;
  if(key==='agent') showAgent(training);
  if(key==='context') showContext(q,docs,counts);
  if(key==='claims') showClaims(races);
  window.scrollTo(0,0);
}
function loadView(){return render().catch(()=>{$('view').innerHTML='<h1>Unable to load the data</h1><p><a href="/#projects">Watch the recordings</a> or reload to try again.</p>'});}
window.addEventListener('hashchange',loadView);
loadView();
