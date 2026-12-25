// The initial frame is in the HTML, so no video or poster has to load to see the result.
import {readFileSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {screen} from './view.mjs';
export function openingFrame(){
  const m=JSON.parse(readFileSync(new URL('qwen.json',import.meta.url),'utf8')).compact;
  return screen({calls:m.toolCalls, trace:m.steps.map(s=>s.observation), rows:m.evidence.rows,
    discrepancy:m.evidence.discrepancy, status:m.decision, headline:m.reason.split('. ')[0]+'.'},
    m.toolCalls,'Qwen2.5 7B · Replay');
}
if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url){
  const target=new URL('../previous.html',import.meta.url);
  const html=readFileSync(target,'utf8');
  const region=/(<div class="display" id="agent-screen"[^>]*>).*?(<\/div>)/s;
  if(!region.test(html)) throw new Error('Missing the agent screen');
  writeFileSync(target,html.replace(region,(_,a,b)=>a+openingFrame()+b));
}
