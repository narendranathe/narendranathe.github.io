'use strict';
const byId=id=>document.getElementById(id);
const money=c=>'$'+(c/100).toLocaleString('en-US');
const toggle=document.querySelector('.menu');
function menu(open){
  toggle.setAttribute('aria-expanded',String(open));
  byId('links').classList.toggle('show',open);
  toggle.textContent=open?'Close':'Menu';
}
toggle.onclick=()=>menu(toggle.getAttribute('aria-expanded')!=='true');
byId('links').onclick=()=>menu(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape' && toggle.getAttribute('aria-expanded')==='true'){menu(false);toggle.focus()}});
// Old case study and agent links still open the original full exercise.
function follow(){
  const key=location.hash.slice(1);
  if(!key)return;
  const el=byId(key);
  if(el?.tagName==='DETAILS'){el.open=true;el.scrollIntoView();}
  if((!el || ['systems','reconciliation','data-platforms','maintenance-recovery','releases'].includes(key)) && legacy.has(key))location.replace('previous.html#'+key);
}
const legacy=new Set(["site-header", "menu", "home", "overview", "hero", "work", "production-title", "projects", "agent-work", "projects-title", "contact", "refresh", "refresh-title", "retry-actions", "deliver", "restore", "batch-result", "decisions", "work-title", "design", "priorities", "rollout", "incidents", "systems", "experience", "diagram-az-title", "diagram-az-desc", "pipeline", "provisioning", "releases", "maintenance-recovery", "engineering", "skills", "skills-title", "definitions", "incremental", "data-platforms", "score-grid", "score-count", "score-note", "score-source", "agent-lab", "agent-demo", "replay-qwen", "investigate", "agent-screen", "case-form", "scenario", "amount-field", "shift", "mode", "trace", "trace-mode", "counter", "flow", "observation", "model", "prompts", "prompt-list", "evaluation", "eval-chart", "eval-status", "cases", "case-results", "rerun", "gallery", "videos", "filings", "context", "kv", "lstm", "settlement", "payouts", "allocation", "harbor", "birch", "delta", "allocation-decision", "rust", "agent", "streaming", "fraud", "hooks", "challenges", "try", "try-title", "progress", "audit", "order-lines", "total-label", "order-sum", "audit-answer", "retry", "send", "clash", "replay-answer", "ledger", "commit-state", "balances", "writes", "duplicates", "balance", "budget", "cap", "minus", "limit", "plus", "budget-answer", "evidence", "coverage-count", "evidence-list", "token-use", "next-demo", "finish-demo", "reset-demo", "about", "career-title", "role-exponent", "role-missouri", "role-c2fo", "role-udaan", "role-zomato", "research", "reconciliation", "settlement-demo", "scenario-label", "feed-case", "ref-a", "raw-a", "ref-b", "raw-b", "ref-sum", "raw-sum", "decision", "why", "modeling", "inflated", "explain", "footer-year", "player", "movie-title", "close-video", "movie", "open-lab", "open-source", "open-mp4"]);
addEventListener('hashchange',follow);
follow();

let stock=new Map([['A',10],['B',6]]), round=0;
function apply(){
  let changes=0;
  for(const [id,qty] of [['A',12],['C',4]]){
    if(stock.get(id)!==qty)changes++;
    stock.set(id,qty);
  }
  const total=Array.from(stock.values()).reduce((a,b)=>a+b,0);
  byId('units').textContent=total+' units';
  byId('changed').textContent=changes+' changes';
  byId('flowstatus').textContent=round++===0?'First run · '+total+' units in stock':'Run '+round+' · Still '+total+' units';
  byId('restore').hidden=round<2;
  const svg=document.querySelector('.pipe');
  svg.classList.remove('moving');
  void svg.getBoundingClientRect();
  svg.classList.add('moving');
}
apply();
byId('deliver').onclick=apply;
byId('restore').onclick=()=>{
  stock=new Map([['A',10],['B',6]]);round=0;apply();byId('deliver').focus();
};

const f=runs.returns;
const names={shipped:'Shipped',return_requested:'Requested',received:'Received',inspection_passed:'Passed'};
function historyLines(selected=false,cleared=false){
  byId('fresh').hidden=!cleared;
  byId('events').replaceChildren();
  for(const [order,events] of Object.entries(f.events_by_order)){
    const row=document.createElement('div');
    row.className='sequence'+(selected?(order==='B42'?' held':' ok'):'');
    const id=document.createElement('strong');id.textContent=order;row.append(id);
    for(const type of events){
      const step=document.createElement('span');step.textContent=names[type];row.append(step);
    }
    byId('events').append(row);
  }
}
historyLines();
const decision=byId('decision');
function say(text){decision.textContent=text;}
byId('choices').onclick=e=>{
  const pick=e.target.dataset.pick;if(!pick)return;
  const allowed=f.first_attempts.find(d=>d.issued_cents>0);
  const match=pick===allowed.order_id;
  byId('question').textContent=match?'Right. A17 qualifies.':'Only A17 qualifies.';
  say('A17 received '+money(allowed.issued_cents)+'. B42 passed inspection before it arrived, so I held that refund.');
  historyLines(true);byId('choices').hidden=true;byId('next').hidden=false;
  byId('retry').focus({preventScroll:true});
};
byId('retry').onclick=()=>say('A17 already has a refund. This retry adds '+money(f.A17_retry_cents)+'. Total refunded is '+money(byId('inspect').disabled?f.reviewer_cohort.refunded_cents:f.after_retry.refunded_cents)+'.');
byId('inspect').onclick=()=>{
  historyLines(true,true);
  byId('question').textContent='B42 passed a new inspection.';
  say('The new check came after receipt. B42 gets '+money(f.B42_after_new_inspection.issued_cents)+'. The two refunds now total '+money(f.reviewer_cohort.refunded_cents)+'.');
  byId('inspect').disabled=true;byId('again').focus({preventScroll:true});
};
byId('again').onclick=()=>{
  historyLines();byId('question').textContent='Which order can you refund now?';say('');
  byId('inspect').disabled=false;byId('choices').hidden=false;byId('next').hidden=true;
  byId('choices').firstElementChild.focus({preventScroll:true});
};
const bill=runs.budget;
const notice=runs.notice.events[1].body.slice(...bill.history[1].evidence.span);
const steps=[
 ['The budget lists a $12 bill.','I set aside $12 from the opening $250.','Read renewal email'],
 ['The price has changed.','“Your Streambox subscription renews on 2026-12-28 for '+notice+'.” The extra $7 goes into the reserve.','Post $19 debit'],
 ['The bill is paid.','The bank balance falls by $19. I release the $19 reserve at the same time.','Send debit again'],
 ['Duplicate skipped.','Same ID, same charge. Counting it twice would show $212. The ledger still shows $231.','Try a $190 conflict'],
 ['Conflicting debit rejected.','The same ID now says $190. I keep the last accepted snapshot and flag the conflict for review.','Roll back'],
 ['Back to the renewal notice.','The debit is gone. The $19 reserve is back. Available money is unchanged.','Replay debit'],
 ['Rebuild matched.','The replay cleared the reserve again. All three figures agree with a full rebuild.','Start again']
];
let pos=0;
function renderBudget(){
  const row=[...bill.history,bill.drill.rolled_back,bill.drill.replayed][pos];
  byId('available').textContent=money(row.available_cents);
  byId('balance').textContent=money(row.balance_cents)+' balance';
  byId('reserved').textContent=money(row.reserved_cents)+' set aside';
  byId('step').textContent=pos<5?'Event '+(pos+1)+' of 5':'Recovery '+(pos-4)+' of 2';
  byId('held').style.width=(row.reserved_cents/runs.notice.opening_cents*100)+'%';
  byId('paid').style.width=((1-row.balance_cents/runs.notice.opening_cents)*100)+'%';
  const title=document.createElement('strong');title.textContent=steps[pos][0];
  byId('ledger').replaceChildren(title,document.createTextNode(steps[pos][1]));
  byId('advance').textContent=steps[pos][2];byId('back').disabled=pos===0;
}
byId('advance').onclick=()=>{pos=(pos+1)%steps.length;renderBudget()};
byId('back').onclick=()=>{pos=Math.max(0,pos-1);renderBudget()};
byId('restart').onclick=()=>{pos=0;renderBudget();byId('advance').focus({preventScroll:true})};
renderBudget();
const player=byId('player'),movie=byId('movie');
for(const a of document.querySelectorAll('[data-video]'))a.onclick=e=>{
  if(!player.showModal||e.metaKey||e.ctrlKey||e.shiftKey)return;
  e.preventDefault();byId('movie-title').textContent=a.closest('article').querySelector('h3').textContent;
  byId('savefilm').href=movie.src=a.href;
  player.showModal();movie.play().catch(()=>{});
};
byId('close').onclick=()=>player.close();
player.onclose=()=>{movie.pause();movie.removeAttribute('src');movie.load()};
player.onclick=e=>{if(e.target===player){
 const r=player.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)player.close();
}};

// The join lesson is independent of the internal tools described alongside it.
const orderTable=byId('join-example').querySelector('tbody');
const joined=[...orderTable.rows].map(row=>({
  id:row.cells[0].textContent, cents:Number(row.cells[2].textContent.slice(1))*100
}));
const reasons={
  rows:'S17 appears twice. Counting both rows adds $120 to the actual sales total.',
  distinct:'Both orders cost $120. DISTINCT keeps one $120 value and loses a whole order.',
  orders:'Group by order ID first. S17 and S42 each contribute $120, so sales total $240.'
};
function summarizeOrders(method, rows){
  const counted=new Set();
  return rows.map((row,i)=>{
    const key=method==='rows'?i:method==='orders'?row.id:row.cents;
    if(counted.has(key))return 0;
    counted.add(key);
    return row.cents;
  });
}
function showTotal(method){
  const amounts=summarizeOrders(method,joined);
  document.querySelectorAll('[data-total]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.total===method)));
  [...orderTable.rows].forEach((tr,i)=>{
    tr.classList.toggle('ignore',!amounts[i]);
    tr.classList.toggle('twice',method==='rows'&&i===1);
  });
  byId('sum').textContent=money(amounts.reduce((a,b)=>a+b,0));
  byId('form').textContent=amounts.filter(n=>n).map(money).join(' + ');
  byId('why').textContent=reasons[method];
  byId('math').classList.toggle('resolved',method==='orders');
}
for(const b of document.querySelectorAll('[data-total]'))b.addEventListener('click',()=>showTotal(b.dataset.total));
showTotal('rows');

// Without JS every job remains a readable, linkable article.
const jobs=[...document.querySelectorAll('.jobs>a')];
const narrow=matchMedia('(max-width:740px)');
function showJob(id){
  if(!jobs.some(a=>a.hash==='#'+id))return;
  for(const link of jobs){
    const panel=byId(link.hash.slice(1)),selected=panel.id===id;
    panel.hidden=!selected;
    link.setAttribute('aria-expanded',String(selected));
    link.classList.toggle('current',selected);
  }
}
function placeJobs(){
  const current=jobs.find(a=>a.classList.contains('current'))||jobs[0];
  for(const link of jobs){
    const id=link.hash.slice(1),panel=byId(id);
    link.setAttribute('aria-controls',id);
    if(narrow.matches)link.after(panel);
    else document.querySelector('.panels').append(panel);
  }
  showJob(current.hash.slice(1));
}
function revealJob(){
  const id=location.hash.slice(1);
  if(!jobs.some(a=>a.hash===location.hash))return;
  showJob(id);
  const target=narrow.matches?jobs.find(a=>a.hash===location.hash):byId('about');
  target.scrollIntoView({block:'start',behavior:'instant'});
}
placeJobs();
revealJob();
narrow.addEventListener('change',placeJobs);
window.addEventListener('hashchange',revealJob);
for(const job of jobs)job.addEventListener('click',e=>{
  if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
  e.preventDefault();
  const top=job.getBoundingClientRect().top;
  history.replaceState(null,'',job.hash);
  showJob(job.hash.slice(1));
  if(narrow.matches||top<0||document.querySelector('.panels').getBoundingClientRect().top<0)revealJob();
});
