export const format = ([,title,body]) => title+'\n'+body+'\n\n';
const stop = new Set('a an at with the i do and of in on is was for after how can should from to why that when if no what by each before'.split(' '));
function words(text) {
  return (text.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>!stop.has(w)).map(w=>w.replace(/s$/,''));
}
export function rank(query,docs) {
  const rows = docs.map(d=>words(format(d)));
  const mean = rows.reduce((a,b)=>a+b.length,0)/rows.length;
  const terms = [...new Set(words(query))];
  return docs.map(([id,title,body],i)=>{
    let score = 0;
    for (const t of terms) {
      const df = rows.filter(r=>r.includes(t)).length;
      const tf = rows[i].filter(w=>w===t).length;
      const idf = Math.log(1+(rows.length-df+0.5)/(df+0.5));
      score += idf * tf*2.2/(tf+1.2*(.25+.75*rows[i].length/mean));
    }
    return {id,title,body,score};
  }).sort((a,b)=>b.score-a.score);
}
export function retrieve(query,docs,counts,budget) {
  let used = 0;
  const all = rank(query,docs).map(row=>{
    const tokens = counts[row.id];
    const keep = used+tokens<=budget && (row.score>0 || budget===Infinity);
    if (keep) used+=tokens;
    return {...row,tokens,keep};
  });
  return {all,used};
}
// Evaluation labels never participate in ranking or packing.
export function evaluate(questions,docs,counts,budget) {
  const runs = questions.map(([query,gold])=>{
    const result = retrieve(query,docs,counts,budget);
    const kept = new Set(result.all.filter(row=>row.keep).map(row=>row.id));
    return {...result,query,gold,missing:gold.filter(id=>!kept.has(id))};
  });
  const base = Object.values(counts).reduce((x,y)=>x+y,0)*questions.length;
  const used = runs.reduce((s,r)=>s+r.used,0);
  const complete = runs.filter(r=>!r.missing.length).length;
  return {runs,base,used,complete,saving:100*(1-used/base)};
}
