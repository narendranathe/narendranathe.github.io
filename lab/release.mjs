// One synthetic order ledger. Amounts are whole USD in this exercise.
// Store every seen version so an old conflicting replay cannot pass unnoticed.
export const orders = [
  {id:81, version:1, amount:320}, {id:82, version:1, amount:320},
  {id:83, version:1, amount:240}, {id:84, version:1, amount:80}
].map(Object.freeze);
Object.freeze(orders);
export const correction = Object.freeze({id:84,version:2,amount:110});
export const dollars = n => '$' + n.toLocaleString('en-US');
export function revenue(rows) {
  return rows.reduce((total, row) => total + row.amount, 0);
}
export function joinedOrders(lines) {
  return orders.flatMap(row => Array(row.id === 81 ? lines : 1).fill(row));
}
export function applyBatch(history, events) {
  const staged = new Map(history);
  const latest = new Map();
  for(const row of history.values()) {
    if((latest.get(row.id)?.version || 0) < row.version) latest.set(row.id,row);
  }
  const stable = [...latest.values()];
  const changed = new Set();
  let repeats=0, stale=0;
  const stop = (reason,id) => ({
    history, rows:stable, writes:0, repeats, stale, reason, id, total:revenue(stable)
  });
  for (const row of events) {
    if (!row || ![row.id,row.version,row.amount].every(Number.isSafeInteger)
        || row.id<1 || row.version<1 || row.amount<0) return stop('invalid',row?.id);
    const key = row.id+'/'+row.version;
    const previous = staged.get(key);
    if (previous) {
      if(previous.amount !== row.amount) return stop('conflict',row.id);
      repeats++;
      continue;
    }
    const copy = Object.freeze({id:row.id,version:row.version,amount:row.amount});
    staged.set(key,copy);
    if((latest.get(copy.id)?.version || 0) > copy.version) {stale++; continue}
    latest.set(copy.id,copy);
    changed.add(copy.id);
  }
  const rows = [...latest.values()];
  const total = revenue(rows);
  if(!Number.isSafeInteger(total)) return stop('overflow');
  return {history:staged, rows, writes:changed.size, repeats, stale, total, reason:null};
}
export function startReplay() {
  return applyBatch(new Map(),orders);
}
export function replayStep(run,action) {
  const batch = [orders[0],orders[1],orders[2],correction];
  if(action==='conflict') batch.push({...correction,amount:150});
  if(!['correct','retry','conflict'].includes(action)) throw new RangeError('Unknown step');
  return applyBatch(run.history,batch);
}
