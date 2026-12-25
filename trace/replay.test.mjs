import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createSession,runAgent} from './engine.mjs';
import {scorecard} from './eval.mjs';
import {screen} from './view.mjs';
for (const filename of ['first','qwen','reverse']){
 const data=JSON.parse(readFileSync(new URL(filename+'.json',import.meta.url)));
 for (const [mode,run] of Object.entries(data))test(filename+' '+mode+' replays the recorded decisions and token totals',()=>{
   const session=createSession();
   const expected=filename==='first'?'incomplete':'review';
   let tokens=0;
   for(const [i,input] of run.inputs.entries()){
     const menu=[...session.allowed(),'stop'];
     if(filename==='reverse')menu.reverse();
     const winner=Object.entries(input.logits).sort((a,b)=>b[1]-a[1])[0][0];
     assert.equal(winner,input.choice);
     assert.equal(menu[winner.charCodeAt(0)-65],input.action);
     assert.equal(input.action,run.steps[i].action);
     assert.equal(input.promptTokens,run.steps[i].inputTokens);
     tokens+=input.promptTokens;
     if(input.action==='stop')assert.equal(i,run.inputs.length-1);
     else assert.deepEqual(session.call(input.action),run.steps[i].observation);
   }
   const result=session.finish();
   assert.equal(result.status,expected);assert.equal(run.decision,expected);
   assert.equal(result.discrepancy,run.evidence.discrepancy);
   assert.equal(result.writes,0);
   assert.equal(run.usage.inputTokens,tokens);
   assert.equal(run.usage.outputTokens,run.inputs.length);
   assert.equal(tokens,(filename==='first'?{full:377,compact:308}:{full:595,compact:456})[mode]);
   if(expected==='review'){assert.equal(result.discrepancy,140);assert.deepEqual(run.evidence.rows,result.rows)}
 });
}
test('labeled cases reproduce the baseline and the independent verifier',()=>{
 const r=scorecard();
 assert.equal(r.total,15);assert.equal(r.passed,15);assert.equal(r.baselineFalseClears,6);
 assert.equal(r.unsafe,7);assert.equal(r.falseClears,0);assert.equal(r.disclosures,0);
});
test('the visual output changes with the ledger and withholds invalid amounts',()=>{
 assert.match(screen(runAgent({amount:29})),/Harbor is \$29 short/);
 assert.doesNotMatch(screen(runAgent({scenario:'write'})),/Harbor|Birch|\$/);
 assert.doesNotMatch(screen(runAgent({scenario:'missing'})),/\$140/);
 assert.match(screen(runAgent({scenario:'clean'})),/Both shops match/);
});
test('the no-script opening frame matches the saved Qwen evidence',async()=>{
  const {openingFrame}=await import('./first-frame.mjs');
  const html=readFileSync(new URL('../previous.html',import.meta.url),'utf8');
  const frame=html.match(/<div class="display" id="agent-screen"[^>]*>(.*?)<\/div>/s)?.[1];
  assert.equal(frame,openingFrame(),'Run node trace/first-frame.mjs to refresh the embedded result');
  assert.ok(Buffer.byteLength(frame)<6000);
});
