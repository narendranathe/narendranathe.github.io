// A small, deterministic causal attention stack. No trained language model or
// external service. Token identity and absolute position affect every layer.
const dim = 8;
const layers = 2;
const vector = fn => Array.from({length:dim}, (_,j)=>fn(j));
const dot = (a,b) => a.reduce((s,x,i)=>s+x*b[i],0);
const symbols = ['use','read','order','data','check','last','week','month','total','for','TX','only','now','please'];
const base = ['use','order','data','check','last','week','total','for'];
const project = (value,seed) => vector(j=>dot(value,vector(i=>Math.sin((i+1)*(j+2)+seed*.71)/Math.sqrt(dim))));
function attend(query,keys,values){
  const logits=keys.map(k=>dot(k,query)/Math.sqrt(dim));
  const weights=logits.map(x=>Math.exp(x-Math.max(...logits)));
  const sum=weights.reduce((s,w)=>s+w,0);
  const attention=weights.map(w=>w/sum);
  return {attention, out:vector(j=>dot(attention,values.map(v=>v[j])))};
}
function originalEmbedding(word,pos){
  const id=symbols.indexOf(word);
  if(id<0)throw Error('Unknown vocabulary item');
  return vector(j=>Math.sin((id+1)*(j+1)*.37)+Math.cos((pos+1)/(1+j)));
}
// A prefix is reusable only under identical weights, positions and token IDs.
// This fixed model uses exact token boundaries rather than a paged allocator.
export function forward(words,prior) {
  let reused=0, projections=0;
  if(prior) while(reused<words.length && words[reused]===prior.words[reused])reused++;
  const state=Array.from({length:layers},(_,l)=>({
    k:prior?.state[l].k.slice(0,reused)||[],v:prior?.state[l].v.slice(0,reused)||[]
  }));
  const outputs=prior?.outputs.slice(0,reused)||[],maps=prior?.maps.slice(0,reused)||[];
  for(let i=reused;i<words.length;i++){
    let x=originalEmbedding(words[i],i);
    for(let l=0;l<layers;l++){
      const {k,v}=state[l];
      const q=project(x,3*l);
      k.push(project(x,3*l+1)); v.push(project(x,3*l+2)); projections+=2;
      const {out,attention}=attend(q,k,v);
      x=vector(j=>Math.tanh(x[j]+out[j]));
      if(l===layers-1)maps.push(attention);
    }
    outputs.push(x);
  }
  return {words,state,outputs,maps,reused,projections};
}
export function cacheRun(change=0,added=2) {
  const prompt=base.slice();
  if(change===1)prompt[5]='month';
  if(change===2)prompt[0]='read';
  const tokens=prompt.concat(['TX','only','now','please'].slice(0,added));
  const warm=forward(tokens,forward(base)), cold=forward(tokens);
  const maxError=Math.max(...warm.outputs.flatMap((row,i)=>row.map((value,j)=>Math.abs(value-cold.outputs[i][j]))));
  return {warm,cold,base,maxError};
}
// Separate example configuration, single sequence, no allocator overhead.
export const kvBytes = (tokens,kvHeads=8) => 2 * 32 * tokens * kvHeads * 128 * 2;
const sigmoid = v=>1/(1+Math.exp(-v));
export function forecast(model,seq,reset=false) {
  const n=model.width,zero=()=>Array(n).fill(0);
  let h=zero(),c=zero();
  const trace=[];
  for(const x of seq){
    if(reset){h=zero();c=zero()}
    const z=[(x-12)/12,...h];
    const a=model.b.map((b,j)=>z.reduce((sum,v,i)=>sum+v*model.w[i][j],b));
    const gate=(index,fn=sigmoid)=>a.slice(index*n,(index+1)*n).map(fn);
    const f=gate(0),i=gate(1),g=gate(2,Math.tanh),o=gate(3);
    const prior=c.slice();
    c=c.map((v,j)=>f[j]*v+i[j]*g[j]);
    h=c.map((v,j)=>o[j]*Math.tanh(v));
    const value=Math.min(32,Math.max(0,12+12*(dot(h,model.v)+model.bias)));
    trace.push({f,i,g,o,prior,c,h,value});
  }
  return trace;
}

export const policies=['strict_boundary','skipped_approval','policy'];
export function compare(reference,wasm,mode){
  const candidate=wasm[policies[mode]];
  const rows=reference.map(([age,scores,approved,...expected])=>{
    const mask=candidate(age,scores,approved);
    const actual=[0,1,2,3].map(j=>(mask>>j)&1);
    const diff=actual.findIndex((v,j)=>v!==expected[j]);
    return {age,scores,approved,expected,actual,diff,changed:expected[3]!==actual[3]};
  });
  const mismatches=rows.filter(r=>r.diff!==-1);
  return {rows,divergent:mismatches.length,changed:rows.filter(r=>r.changed).length,
          first:rows.find(r=>r.changed)||mismatches[0]||rows.find(r=>r.age===15&&r.expected[3]===1)};
}
