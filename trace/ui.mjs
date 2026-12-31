import {runAgent} from './engine.mjs';
import {scorecard} from './eval.mjs';
import {screen} from './view.mjs?v=718fb99b8';
const by=id=>document.getElementById(id);
const text=(tag,value,cls='')=>{const el=document.createElement(tag); el.textContent=value; if(cls)el.className=cls; return el};
const load=async name=>{const r=await fetch(new URL(name+'.json',import.meta.url));if(!r.ok)throw new Error(name);return r.json()};
const form=by('case-form'), scenario=by('scenario'), shift=by('shift'), host=by('flow');
let timer, replay, interaction=false, generation=0, lastFrame;
const dollar=n=>'$'+n.toLocaleString('en-US');
function display(out,model,animate) {
  clearInterval(timer);
  const saved=!!model;
  const source=saved?'Saved Qwen run':'Browser run';
  const tools=out.trace;
  const policy=saved?'Qwen2.5 7B · Replay':'Local policy';
  lastFrame=screen(out,out.calls,policy);
  const panel=by('observation');
  const show=i=>{
    const row=tools[i],step=model?.steps[i];
    [...host.children].forEach((b,j)=>b.setAttribute('aria-pressed',String(j===i)));
    panel.replaceChildren();
    if(row) {
      const meta=text('div','');
      meta.append(text('strong',row.tool+'()'),text('span',row.source));
      const info=text('div','');
      info.append(text('p',row.detail));
      if(step)info.append(text('small',step.inputTokens+' input tokens · '+step.outputTokens+' output token · '+(step.plannerMs/1000).toFixed(1)+'s on CPU'));
      if(row.lines) {
        for(const l of row.lines)info.append(text('small',l.merchant+' · '+dollar(l.grossCents/100)+' gross − '+dollar(l.refundCents/100)+' refunded − '+dollar(l.feeCents/100)+' fees = '+dollar(l.netCents/100)+' due'));
      }
      panel.append(meta,info);
    } else panel.append(text('strong',out.headline),text('p',out.detail));
  };
  const finish=()=>{
    by('mode').textContent=source+' · '+out.calls+(out.calls===1?' read':' reads')+' · 0 writes';
    by('trace-mode').textContent=saved?'Saved Qwen2.5 7B run':'Browser · ID3 decision tree';
    by('counter').textContent=out.calls+(out.calls===1?' tool call':' tool calls')+' · '+out.writes+' writes';
    by('trace').querySelector('h2').textContent=out.discrepancy?'Tracing the missing '+dollar(out.discrepancy):out.headline;
    host.replaceChildren();
    tools.forEach((row,i)=>{
      const button=text('button','');
      button.append(text('small','0'+(i+1)+' / '+row.label),text('strong',row.value));
      button.onclick=()=>show(i); host.append(button);
    });
    host.hidden=tools.length===0;
    show(tools.length-1);
  };
  const playing=animate&&out.calls>0&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i=playing?0:out.calls;
  const render=()=>{
    by('agent-screen').innerHTML=screen(out,i,policy);
    if(i>=out.calls){
      clearInterval(timer);
      by('mode').textContent=source+' · '+out.calls+(out.calls===1?' read':' reads')+' · 0 writes';
      return;
    }
    by('mode').textContent=i?tools[i-1].label+' · '+i+' / '+out.calls:source+' · Starting';
    i++;
  };
  finish();render();
  if(playing)timer=setInterval(render,saved?1350:640);
}
function toggle(){
  generation++;
  interaction=true;
  clearInterval(timer);
  if(lastFrame)by('agent-screen').innerHTML=lastFrame;
  shift.disabled=scenario.value!=='mismatch';
  by('amount-field').hidden=shift.disabled;
  by('mode').textContent='Press Run agent to test this case.';
}
scenario.onchange=toggle;shift.oninput=toggle;
form.onsubmit=e=>{
  e.preventDefault();interaction=true;generation++;
  display(runAgent({scenario:scenario.value,amount:shift.disabled?140:shift.valueAsNumber}),null,true);
};
const saved=async animate=>{
  const ticket=++generation;
  try{
    replay??=await load('qwen');
    if(ticket!==generation||interaction&&!animate)return;
    const m=replay.compact;
    const out={calls:m.toolCalls,trace:m.steps.map(s=>s.observation),rows:m.evidence.rows,discrepancy:m.evidence.discrepancy,status:m.decision,headline:m.reason.split('. ')[0]+'.',writes:m.writes};
    if(animate){interaction=true;form.reset();toggle()}
    display(out,m,animate);
  }catch{if(ticket===generation&&(!interaction||animate)){display(runAgent(),null,false);by('mode').textContent='Saved run unavailable · Showing browser result'}}
};
by('replay-qwen').onclick=()=>saved(true);
saved(false);
function evaluate(rerun=false){
  const r=scorecard();
  const chart=by('eval-chart');
  chart.replaceChildren();
  for(const [name,key] of [['Totals only','baseline'],['Browser agent','actual']]){
    const cases=r.rows.filter(row=>row.baseline&&row.expected!=='clear');
    const count=cases.filter(row=>row[key]==='clear').length;
    const row=text('div','','dots');
    row.append(text('strong',name),text('span',count+' of '+cases.length+' missed'));
    const swatches=text('div','');
    for(const test of cases){
      const pass=test[key]!=='clear';
      const mark=text('i',pass?'✓':'×',pass?'good':'bad');
      mark.title=test.id+' · '+test.label; mark.setAttribute('aria-hidden','true');
      swatches.append(mark);
    }
    row.append(swatches);chart.append(row);
  }
  by('eval-status').textContent=(rerun?'New run · ':'')+r.passed+' of '+r.total+' browser checks passed on synthetic data, including three blocked requests.';
  const cases=by('case-results');cases.replaceChildren();
  for(const row of r.rows){
    const line=text('div','');
    line.append(text('span',row.id+' · '+row.label),text('b',row.actual+(row.passed?' ✓':' ×')));
    cases.append(line);
  }
}
by('rerun').onclick=()=>evaluate(true);evaluate();
async function inspect(){
  const root=by('prompt-list');
  try{
    const runs=await Promise.all(['first','qwen','reverse'].map(load));
    root.replaceChildren(text('p','Each step scores a single letter from a list of permitted actions. The model can stop. The verifier can withhold a result. Select a run to see each prompt.'));
    for(const [i,data] of runs.entries())for(const mode of ['full','compact']){
      const m=data[mode], item=text('details','');
      item.append(text('summary',['First attempt','Revised','Reversed options'][i]+' · '+mode+' · '+m.usage.inputTokens+' in · '+m.decision));
      item.append(text('p',m.reason));
      for(const [j,s] of m.inputs.entries()){
        item.append(text('b',(j+1)+'. '+s.action+' · '+s.promptTokens+' in · 1 out'));
        item.append(text('pre',s.prompt+'\nSelected '+s.choice));
      }
      root.append(item);
    }
  }catch{root.replaceChildren(text('p','Unable to load the traces here. The recorded prompts and results are on GitHub.'))}
}
by('prompts').addEventListener('toggle',function(){if(this.open)inspect()},{once:true});
