// Record the same SVG component the visitor sees, one change per frame.
// Export only the agent viewport. No desktop or account information.
import {mkdirSync,writeFileSync} from 'node:fs';
import {runAgent} from './engine.mjs';
import {screen} from './view.mjs';
const dir=process.argv[2]||'capture';
mkdirSync(dir,{recursive:true});
const events=[['mismatch',0],['mismatch',1],['mismatch',2],['mismatch',3],['mismatch',4],['clean'],['stale'],['write']];
events.forEach(([scenario,n],i)=>{
  const state=runAgent({scenario});
  writeFileSync(dir+'/frame-'+i+'.svg',screen(state,n));
});
