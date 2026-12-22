// Read the actual recorded actions, counts and verifier outputs. One view per event.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const dir=process.argv[2]||'capture';
mkdirSync(dir,{recursive:true});
const [first,v2,reverse]=['first','qwen','reverse'].map(n=>JSON.parse(readFileSync(new URL(n+'.json',import.meta.url))));
const navy='#101f36',white='#f8fafc',mint='#86f1c6',peach='#ffb379',dim='#bdccdd';
const label=(x,y,s,size=28,color=white,bold=false,anchor='start')=>`<text x="${x}" y="${y}" font-family="Helvetica Neue,Arial,sans-serif" font-weight="${bold?700:400}" font-size="${size}" fill="${color}" text-anchor="${anchor}">${s}</text>`;
const box=(x,y,w,h,c)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="${c}"/>`;
const steps=[
  [first.full,1,'The totals match.','Qwen has seen the batch and both scores.'],
  [first.full,2,'It stopped too soon.','My verifier cannot clear a batch without checking each shop.'],
  [v2.full,1,'I changed the instructions.','I described each read and asked for the exact payout IDs.'],
  [v2.full,2,'Now it checks both shops.','Harbor got $820 of $960. Birch got $680 of $540.'],
  [v2.full,3,'The missing $140 is accounted for.','The payout IDs go to a reviewer. The agent cannot pay anyone.'],
  [v2.compact,3,'What belongs in the prompt?','I kept amounts and IDs in the verifier. Qwen only saw status.'],
  [reverse.compact,3,'I reversed the choices.','The model still made the same four calls in the same order.']
];
for(let i=0;i<=steps.length;i++){
 const [run,index,heading,detail]=steps[i]||[null,null,'139 fewer input tokens.','Same review decision on one synthetic batch. Four output tokens each.'];
 const body=[box(0,0,960,544,navy),label(42,56,'Qwen2.5 7B   /   Tool selection',26,mint,true),label(914,56,'B-071   ·   0'+(i+1)+' / 08',23,dim,false,'end'),box(40,85,880,2,'#405168'),label(40,154,heading,46,white,true),label(42,202,detail,25,dim)];
 if(run){
   run.steps.slice(0,index+1).forEach((s,n)=>{
     const y=254+n*51,active=n===index,c=s.action==='stop'?peach:mint;
     if(active)body.push(box(40,y-30,880,45,'#253e59'));
     body.push(label(56,y,'0'+(n+1),22,dim),label(120,y,s.action,25,active?c:white,true),label(523,y,'Option '+run.inputs[n].choice,23,dim),label(902,y,s.inputTokens+' tokens in',23,dim,false,'end'));
   });
 }else{
   [v2.full,v2.compact].forEach((m,j)=>{
     const y=255+j*90;
     body.push(label(42,y,j?'Names and status only':'JSON summaries',25,white,true),label(913,y,m.usage.inputTokens+' tokens',25,white,true,'end'),box(42,y+18,871,22,'#304662'),box(42,y+18,871*m.usage.inputTokens/v2.full.usage.inputTokens,22,j?mint:'#95b6ec'));
   })
   body.push(label(42,438,'4 reads    /    $'+v2.compact.evidence.discrepancy+' disputed    /    '+v2.compact.writes+' writes',28,mint,true));
 }
 writeFileSync(dir+'/model-'+i+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="960" height="544" viewBox="0 0 960 544">'+body.join('')+'</svg>');
}
