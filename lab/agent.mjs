// A local intent classifier selects a read-only tool family. Only the policy
// below decides which numbers can be released. Text never becomes executable.
const tokens = s => new Set((s.toLowerCase().match(/[a-z]+/g)||[])
  .filter(w=>!['how','the','i','can','is','why','are','after','a','our','my','from','in','which','check','what','has','of','a','to'].includes(w))
  .map(w=>w.replace(/s$/,'')));
export function classify(question,examples) {
  const q = tokens(question);
  const scores = Object.entries(examples).map(([name,lines])=>{
    const matches=lines.map(line=>{
      const d=tokens(line);
      const hits=[...q].filter(w=>d.has(w)).length;
      return hits / Math.sqrt(Math.max(1,d.size*q.size));
    }).sort((a,b)=>b-a);
    return {name,score:matches[0]+matches[1]*.35};
  }).sort((a,b)=>b.score-a.score);
  if (scores[0].score<.28 || scores[0].score-scores[1].score<.09) return null;
  return scores[0].name;
}
const money = n=>'$'+n.toLocaleString('en-US');
export function investigate(question,examples,config){
  const trace=[];
  function log(tool,label,value,detail) {trace.push({tool,label,value,detail})}
  function end(state,headline,detail) {return {state,headline,detail,trace}}
  const intent=classify(question,examples);
  log('route', 'Choose a tool', intent||'clarify', 'Nearest example by word overlap. Unclear requests stop here.');
  if(!intent) return end('review','I need a narrower question.','Try order revenue, dashboard freshness or missing predictions.');
  if(intent==='revenue'){
    const orders=[{id:81,amount:320},{id:82,amount:320},{id:83,amount:240},{id:84,amount:80}];
    const items=[...Array(config.lines).fill(81),82,83,84];
    const joined=items.map(id=>orders.find(o=>o.id===id));
    const sum=rows=>rows.reduce((n,o)=>n+o.amount,0);
    const reported=sum(joined), expected=sum(orders);
    log('sum_join','Dashboard total',money(reported),joined.length+' rows after the line item join.');
    const keys=new Set(joined.map(o=>o.id));
    log('check_grain','Count order IDs',keys.size+' orders','Order 81 has '+config.lines+' line item'+(config.lines===1?'':'s')+'. Its value is $320.');
    if (keys.size===joined.length && keys.size===orders.length) return end('pass','The total checks out.', 'Each order appears once. The dashboard and the order ledger both show '+money(expected)+'.');
    const repaired = sum(orders.filter(o=>keys.has(o.id)));
    log('group_by_id','Recalculate by order',money(repaired),'Keep one row per ID. Two different orders are each worth $320.');
    if (repaired!==expected) return end('review','Reconciliation failed.','Review missing keys before release.');
    return end('hold','Hold the '+money(reported)+' report.', 'The join adds '+money(reported-expected)+' in repeated revenue. The verified total is '+money(repaired)+'.');
  }
  if (intent==='freshness'){
    const age = config.lag;
    log('read_watermark','Read source lag',age+' min','Elapsed time since the last complete source batch.');
    log('check_sla','Compare with target','15 min','A snapshot older than 15 minutes needs review.');
    if(age<=15) return end('pass','Publish this snapshot.','The latest batch is within the freshness target.');
    log('last_good','Find fallback','09:00 UTC','The last reconciled snapshot remains available.');
    return end('hold','Keep the last good snapshot.','The feed is '+(age-15)+' minutes past its target. Display the previous timestamp while the source catches up.');
  }
  const events = [101,102,103,104,105];
  const receipts = new Set(events.slice(0,config.receipts));
  log('read_offsets','Committed events',events.length+' IDs','The consumer advanced through event 105.');
  const missing=events.filter(id=>!receipts.has(id));
  log('anti_join','Check stored scores',receipts.size+' receipts','Match each event ID against the sink.');
  if(!missing.length) return end('pass','Every score is accounted for.','All committed events have stored predictions.');
  log('plan_retry','Isolate missing IDs',missing.join(', '),'Only missing events belong in the recovery plan.');
  return end('hold','Pause the next commit.','Recover '+missing.length+' missing score'+(missing.length>1?'s':'')+' before advancing the offset. The demo executes no writes.');
}
