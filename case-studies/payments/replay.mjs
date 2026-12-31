// Bounded read-only replay. Only reviewed fixtures are accepted by the HTTP layer.
export function reconcile(events) {
  const ids=new Map(), buckets=new Map(), groups={}, conflicts=new Set();
  for (const e of events) {
    if (ids.has(e.id)) {
      const original=ids.get(e.id);
      if(['cents','batch','merchant','kind','currency'].some(k=>original[k]!==e[k])) conflicts.add(e.id);
      continue;
    }
    ids.set(e.id,e);
    const {batch,currency,merchant,kind,cents}=e;
    const key=JSON.stringify([batch,currency,merchant]);
    if (!buckets.has(key)) buckets.set(key,{batch,currency,merchant,expected:0,paid:0});
    const row=buckets.get(key);
    if (kind==='payout') row.paid+=cents;
    else row.expected+=kind==='charge'?cents:-cents;
  }
  if (conflicts.size) return {status:'quarantine',conflicts:[...conflicts].sort(),rows:[]};
  const rows=Array.from(buckets.entries()).sort(([a],[b])=>a.localeCompare(b)).map(([,r])=>{
    const key=r.batch+'/'+r.currency, diff=r.expected-r.paid;
    r.short=Math.max(0,diff);
    r.excess=Math.max(0,-diff);
    const g=groups[key]??={expected:0,paid:0,short:0,excess:0};
    for(const k of Object.keys(g)) g[k]+=r[k];
    return r;
  });
  return {status:rows.some(r=>r.short||r.excess)?'review':'clear',retries:events.length-ids.size,groups,rows};
}
