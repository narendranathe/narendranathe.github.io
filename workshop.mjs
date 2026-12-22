import {investigate} from './lab/agent.mjs';
import {evaluate} from './lab/engine.mjs';
import {startReplay,replayStep,dollars,joinedOrders,revenue} from './lab/release.mjs';
const byId = id => document.getElementById(id);
const all = selector => [...document.querySelectorAll(selector)];
const tasks = all('[data-task]');
const done = new Set();
function guide(name) {
  const next=tasks.find(tab=>!done.has(tab.dataset.task));
  const button=byId('next-demo');
  button.hidden=!done.has(name) || !next;
  byId('finish-demo').hidden=!!next;
  if(next) {
    button.textContent='Next · '+next.textContent;
    button.onclick=()=>{next.focus({preventScroll:true});next.click()};
  }
}
function select(name) {
  guide(name);
  for(const tab of tasks) {
    const active=tab.dataset.task===name;
    tab.setAttribute('aria-pressed',String(active));
    byId(tab.dataset.task).hidden=!active;
  }
}
function complete(name) {
  if(done.has(name)) return;
  done.add(name);
  guide(name);
  tasks.find(el=>el.dataset.task===name).classList.add('solved');
  byId('progress').textContent=done.size===3?'3 of 3 solved ✓':done.size+' of 3 solved';
  if(typeof window.plausible==='function') window.plausible('Challenge solved',{props:{project:name}});
}
function follow() {
  const name=location.hash.slice(1);
  if(tasks.some(t=>t.dataset.task===name)) {
    select(name);
    byId('try').scrollIntoView({block:'start'});
  }
}
for(const el of tasks) el.onclick=()=>{
  select(el.dataset.task);
  history.replaceState(null,'','#'+el.dataset.task);
  byId('try').scrollIntoView({block:'start'});
};
window.addEventListener('hashchange',follow);
follow();
const limit=byId('limit');
const send=byId('send');
let run, corrected=false, inputs, minimum, router;
function row(...values) {
  const div=document.createElement('div');
  for (const v of values) {
    const span=document.createElement('span');
    span.textContent=v;
    div.append(span);
  }
  return div;
}
function drawLedger(status) {
  byId('commit-state').textContent=status;
  byId('balances').replaceChildren(...run.rows.map(o=>row('Order '+o.id,'v'+o.version,dollars(o.amount))));
  byId('writes').textContent=run.writes;
  byId('duplicates').textContent=run.repeats;
  byId('balance').textContent=dollars(run.total);
  byId('ledger').classList.toggle('dispute',Boolean(run.reason));
  send.textContent=corrected?'Replay batch':'Apply correction';
}
function step(key) {
  run=replayStep(run,key);
  if(run.reason) {
    drawLedger('Blocked');
    byId('replay-answer').textContent='Order 84 has two amounts for v2, $110 and $150. I rejected the whole batch. Sales stay at '+dollars(run.total)+'. Try the clean batch.';
  } else if(!corrected) {
    corrected=true;
    drawLedger('Updated');
    byId('replay-answer').textContent='One order changed. Three matched what we had. Replay the batch to test idempotency.';
  } else {
    drawLedger('No change');
    byId('replay-answer').textContent='All four versions match. Zero order writes, still $990. That’s idempotency. Try sending a conflicting amount.';
    complete('retry');
  }
}
send.onclick=()=>step(corrected?'retry':'correct');
byId('clash').onclick=()=>step('conflict');
function audit(choice) {
  if(!router) return;
  const report=investigate('Why is revenue inflated?',router,{lines:2});
  const hold=report.state==='hold';
  if(!hold || report.trace.at(-1)?.tool!=='group_by_id') {
    byId('audit-answer').textContent='The order check needs review. Inspect the tool trace before publishing.';
    return;
  }
  if(choice==='hold') complete('audit');
  byId('audit-answer').textContent=(choice==='hold'?'Right. ':'I’d hold this report. ')+
    'The strap repeats order 81’s $320. Order 82 is a separate sale at the same price. Sales total '+report.trace.at(-1).value+'.';
  byId('order-lines').classList.add('reviewed');
  byId('total-label').textContent='Counted once per ID';
  byId('order-sum').textContent=report.trace.at(-1).value;
  for (const b of all('[data-answer]')) b.setAttribute('aria-pressed',String(choice===b.dataset.answer));
}
for(const b of all('[data-answer]')) b.onclick=()=>audit(b.dataset.answer);
function score(){
  if(!inputs) return;
  const cap=Number(limit.value);
  const {complete:count,runs,used}=evaluate(...inputs,cap);
  const names=['Revenue','Approvals','Trades','Kafka','Freshness','Reviews','Refunds','Releases'];
  byId('cap').textContent=cap;
  byId('minus').disabled=cap===Number(limit.min);
  byId('plus').disabled=cap===Number(limit.max);
  byId('coverage-count').textContent=count+' / '+runs.length+' complete';
  byId('token-use').textContent=used.toLocaleString('en-US');
  byId('evidence-list').replaceChildren(...runs.map((r,i)=>{
    const line=row(names[i],r.missing.length?'Missing':'Kept');
    line.classList.toggle('missing-doc',!!r.missing.length);
    line.title=r.query;
    return line;
  }));
  const missing=runs.find(r=>r.missing.length);
  const message=byId('budget-answer');
  if(missing) {
    const title=inputs[1].find(d=>d[0]===missing.missing[0])[1];
    message.textContent=count+' of 8 complete. Missing “'+title+'”. '+(count===7?'The two revenue passages need 45 and 44 tokens.':'Raise the budget to keep more sources.');
  } else if(cap===minimum) {
    message.textContent='You found it. All eight keep their sources at '+cap+' tokens. One fewer drops the revenue definition. That’s 84.4% less document text than sending every passage.';
    complete('budget');
  } else message.textContent='All eight have their sources. You can still lower the limit.';
}
limit.oninput=score;
byId('minus').onclick=()=>{limit.stepDown();score()};
byId('plus').onclick=()=>{limit.stepUp();score()};
function reset(){
  done.clear();
  guide('audit');
  for(const t of tasks) t.classList.remove('solved');
  byId('progress').textContent='0 of 3 solved';
  for(const b of all('[data-answer]')) b.removeAttribute('aria-pressed');
  byId('order-lines').classList.remove('reviewed');
  byId('total-label').textContent='Dashboard';
  byId('order-sum').textContent=dollars(revenue(joinedOrders(2)));
  byId('audit-answer').textContent='The shop charges once per order.';
  run=startReplay();corrected=false;
  drawLedger('Original');
  byId('replay-answer').textContent='I compare the order ID, version and amount before changing the ledger.';
  limit.value='88';score();
}
reset();
byId('reset-demo').onclick=()=>{reset();select('audit');history.replaceState(null,'','#try');tasks[0].focus()};
const controls=[...all('[data-answer]'),limit,byId('minus'),byId('plus')];
for(const c of controls)c.disabled=true;
async function fixture(name) {
  const response=await fetch(new URL('./lab/'+name+'.json',import.meta.url));
  if(!response.ok)throw Error(name);
  return response.json();
}
try {
  const [examples,...data]=await Promise.all(['router','questions','corpus','counts'].map(fixture));
  router=examples;
  inputs=data;
  minimum=Array.from({length:51},(_,n)=>n+60).find(cap=>evaluate(...inputs,cap).complete===inputs[0].length);
  for(const c of controls)c.disabled=false;
  score();
} catch {
  for (const id of ['audit-answer','budget-answer']) byId(id).textContent='The examples could not load. Reload the page or watch the walkthrough below.';
}
