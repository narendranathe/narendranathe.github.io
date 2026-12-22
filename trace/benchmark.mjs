// Run two Qwen policies with identical tool permissions on a synthetic ledger.
// No listener, API key or network. Decode one authorized letter at each step.
import {runPlanner} from './planner.mjs';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {createInterface} from 'node:readline';
import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const [modelPath] = process.argv.slice(2);
if(!modelPath)throw new Error('Pass the path of a Qwen2.5 7B Instruct Q4_K_M GGUF.');
const worker=spawn(process.env.PYTHON || 'python3',[fileURLToPath(new URL('./score_cpu.py',import.meta.url)),modelPath,'run'],{stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:worker.stdout})[Symbol.asyncIterator]();
const model='Qwen2.5 7B Instruct • Q4_K_M';
const initial=process.argv.includes('--initial');
const reverse=process.argv.includes('--reverse');
if(initial&&reverse)throw new Error('Choose a single experiment');
const run=async mode=>{
  const inputs=[];
  const result=await runPlanner({model,complete:async({messages,allowed})=>{
    const history=messages.filter(m=>m.role==='user').map(m=>JSON.parse(m.content).previous).filter(Boolean);
    if(reverse)allowed.reverse();
    const choices=allowed.map((action,i)=>String.fromCharCode(65+i));
    // The compact representation keeps only the evidence the planner needs.
    // The verifier sees the original tool output in either run.
    const context=mode==='full' ? JSON.stringify(history) : history.map(h=>h.tool+'='+h.observation).join(', ');
    const glossary={read_batch:'Inspect the batch',check_receipts:'Check for missing scores',reconcile_shops:'Calculate the amount missing from each merchant',trace_payouts:'Find transaction IDs that explain a variance',stop:'Abandon investigation without answering'};
    const prompt=initial ? 'Find any misallocated payments in B-071. Get a fresh batch total, verify score receipts, compare individual merchants and trace payout IDs for any difference. Continue until every check is done. Only stop if no tool is useful.\nChecks completed: '+(context||'none')+'\nChoose the next useful action:\n'+allowed.map((a,i)=>choices[i]+'. '+a).join('\n') :
      'Investigate a reported underpayment. The batch may balance. You must find which merchant is short and identify the exact payout records. You also need to verify every charge has a score. Use the remaining tools to collect all the evidence.\nCompleted observations: '+(context||'none')+'\nWhich action would help gather missing evidence?\n'+allowed.map((a,i)=>choices[i]+'. '+glossary[a]).join('\n');
    worker.stdin.write(JSON.stringify({prompt,labels:choices})+'\n');
    const {value,done}=await lines.next();
    if(done)throw new Error('Scoring process stopped');
    const answer=JSON.parse(value),action=allowed[choices.indexOf(answer.choice)];
    inputs.push({prompt,action,...answer});
    console.error(mode,action,answer.promptTokens,answer.elapsedMs);
    return {content:JSON.stringify({action}),prompt_eval_count:answer.promptTokens,eval_count:answer.completionTokens};
  }});
  assert.equal(result.usage.calls,inputs.length);
  return {...result,source:'local CPU • bounded next-token scoring',inputs};
};
try{
 const full=await run('full'),compact=await run('compact');
 writeFileSync(new URL(reverse?'reverse.json':initial?'first.json':'qwen.json',import.meta.url),JSON.stringify({full,compact},null,2)+'\n');
 for(const r of [full,compact])console.error(r.decision,r.usage);
} finally{ worker.stdin.end(); }
