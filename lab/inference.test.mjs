import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {cacheRun,forward,kvBytes,forecast,compare} from './inference.mjs';
const file=name=>readFileSync(new URL(name,import.meta.url));
for (const [mode,count] of [[0,8],[1,5],[2,0]]){
  for (let n=1;n<=4;n++){
    const {warm,cold,maxError}=cacheRun(mode,n);
    assert.equal(warm.reused,count);
    assert.equal(cold.projections,(8+n)*4);
    assert.equal(warm.projections,(8+n-count)*4);
    assert(maxError<1e-12);
    assert.deepEqual(warm.state,cold.state);
    assert.deepEqual(warm.maps,cold.maps);
    for(const row of warm.maps)assert(Math.abs(row.reduce((a,b)=>a+b,0)-1)<1e-12);
    const short=forward(warm.words.slice(0,4),warm);
    assert.equal(short.projections,0);
    assert.deepEqual(short.outputs,cold.outputs.slice(0,4));
  }
}
assert.equal(kvBytes(8192),2**30);
assert.equal(kvBytes(131072),16*2**30);
const model=JSON.parse(file('lstm.json'));
for(const sample of model.demos){
  for(const reset of [true,false]){
    const trace=forecast(model,sample.seq,reset);
    assert(Math.abs(trace.at(-1).value-sample[reset?'reset':'forecast'])<1e-6);
    for (const t of trace)for(const v of [...t.f,...t.o,...t.i])assert(v>=0&&v<=1);
  }
}
assert(model.demos[0].forecast>15 && model.demos[1].forecast<15);
assert.equal(new Set(model.demos.map(s=>s.reset)).size,1);
assert.equal(model.test,512);
const ref=JSON.parse(file('reference.json'));
const mod=await WebAssembly.compile(file('policy.wasm'));
assert.deepEqual(WebAssembly.Module.imports(mod),[]);
const wasm=(await WebAssembly.instantiate(mod)).exports;
assert.equal(ref.length,372);
assert.equal(new Set(ref.map(r=>r.slice(0,3).join(','))).size,372);
for(const [k,d,c] of [[0,12,1],[1,186,16],[2,0,0]]){
  const run=compare(ref,wasm,k);
  assert.equal(run.divergent,d);assert.equal(run.changed,c);
  for(const row of run.rows){
    const {age,scores,approved,expected}=row;
    assert.deepEqual(expected,[Number(age<=15),Number(scores===5),approved,Number(age<=15&&scores===5&&approved===1)]);
  }
}
console.log('PASS: 12 cache comparisons, 6 Python/JS forecasts, 1,116 Python/Rust comparisons');
