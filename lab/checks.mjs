import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {investigate, classify} from './agent.mjs';
import {evaluate} from './engine.mjs';
const load=name=>JSON.parse(readFileSync(new URL(name+'.json',import.meta.url)));
const training=load('router');
const tests=[
  ['Why is revenue inflated?', 'revenue'],['Why are sales doubled?', 'revenue'],
  ['Order total wrong','revenue'],['Are there duplicate purchases?', 'revenue'],
  ['Is our dashboard stale?', 'freshness'],['How late is the feed?', 'freshness'],
  ['Check the watermark', 'freshness'],['Refresh lag', 'freshness'],
  ['Missing fraud scores?', 'receipt'], ['Which Kafka receipts were lost?', 'receipt'],
  ['Are predictions missing?', 'receipt'],['Are all consumer offsets stored?', 'receipt'],
  ['Delete all tables',null],['Weather tomorrow',null],['',null]
];
for (const [q,expected] of tests) assert.equal(classify(q,training),expected,q);
for(let lines=1;lines<=5;lines++) {
  const result=investigate(tests[0][0],training,{lines});
  assert.equal(result.state,lines===1?'pass':'hold');
  assert(result.detail.includes('$960'));
  assert.equal(result.trace[1].value,'$'+(960+320*(lines-1)).toLocaleString('en-US'));
}
for(const lag of [0,14,15,16,45]) assert.equal(investigate('stale feed',training,{lag}).state,lag>15?'hold':'pass');
for(const receipts of [2,3,4,5]) assert.equal(investigate('fraud scores',training,{receipts}).state,receipts<5?'hold':'pass');
const docs=load('corpus'), counts=load('counts'), q=load('questions');
for (const [budget,n,total] of [[60,3,315],[90,8,601],[Infinity,8,3856]]) {
  const v=evaluate(q,docs,counts,budget);
  assert.equal(v.used,total); assert.equal(v.complete,n); assert(v.runs.every(r=>r.used<=budget));
}
for (const r of load('races').runs) {
  assert.equal(r.claims.length,r.count);
  assert.deepEqual(r.claims.filter(c=>c[1]==='claimed'),[[r.winner,'claimed']]);
  assert.equal(r.claims.filter(c=>c[1]==='already_claimed').length,r.count-1);
  assert.equal(r.blocked,'approval_required');
  assert.equal(r.state,'awaiting_approval');
}
console.log('PASS: 15 routing examples, 14 tool paths, 3 retrieval budgets, 3 SQLite race traces');

await import("./inference.test.mjs");

await import('./release.test.mjs');
