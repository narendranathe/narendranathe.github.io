import {cacheRun,kvBytes,forecast,compare} from './inference.mjs';

const $=id=>document.getElementById(id);
const code='https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/';
const resource=async path=>{
  const r=await fetch(new URL(path,import.meta.url));
  if(!r.ok)throw Error('Could not read '+path);
  return path.endsWith('.wasm')?(await WebAssembly.instantiate(await r.arrayBuffer())).instance.exports:r.json();
};
const controls=(id,items,active=0)=>`<div class="choices" id="${id}">${items.map((x,i)=>`<button aria-pressed="${i===active}">${x}</button>`).join('')}</div>`;
function bind(id,fn){
  const buttons=[...$(id).querySelectorAll('button')];
  buttons.forEach((b,k)=>b.onclick=()=>{
    buttons.forEach((btn,j)=>btn.setAttribute('aria-pressed',k===j));
    fn(k);
  });
}
const projects={
  "kv": "https://github.com/narendranathe/narendranathe.github.io/blob/main/lab/inference.mjs",
  "lstm": "https://github.com/narendranathe/portfolio-risk-analytics/tree/main/projects/feed-watch",
  "rust": "https://github.com/narendranathe/fraud-detection-ml-platform/tree/main/projects/score-reconciliation"
};
function scaffold(key,title,tag,intro,left,story,links) {
  document.title=title+' | Narendranath Edara';
  $('view').innerHTML=`<section class="deep ${key}"><div class="flex"><h1>${title}</h1><span class="flag">${tag}</span></div>
  <p class="lead">${intro}</p>
  <div class="grid"><div class="settings">${left}</div><div class="display" id="display" aria-live="polite" aria-atomic="true"></div></div>
  <nav class="lab-project" aria-label="Applied project"><a href="${projects[key]}">GitHub project</a><a href="${key==='kv'?'/lab/#context':'/case-studies/#'+key}">${key==='kv'?'Try retrieval':'Business case &amp; results'}</a><a href="/static/demos/${key}.mp4">Watch MP4</a></nav>
  <div class="investigate">${story}</div>
  <div class="resources">${links.map(([label,url])=>`<a href="${url}">${label}</a>`).join('')}</div></section>`;
}
const stats=(a,x,b,y)=>`<div class="twins"><div><strong>${a}</strong><span>${x}</span></div><div><strong>${b}</strong><span>${y}</span></div></div>`;
const alertBox=(title,detail,warning=false)=>`<div class="takeaway${warning?' warning':''}"><strong>${title}</strong><p>${detail}</p></div>`;
export function kv(){
  scaffold('kv','Reusing a model’s work between requests','KV caching','Start a second request with the same eight tokens. Now edit one of them. The KV cache shows how much of the earlier work the model can reuse.',
    `<p class="eyebrow">Second request</p>${controls('edit',['Append','Edit #6','Edit #1'])}
    <p class="quick" aria-hidden="true" id="quick"></p>
    <p class="hint" id="editText"></p>
    <label>New tokens <output id="count" for="extra">2</output><input class="range" id="extra" type="range" min="1" max="4" value="2"></label>
    <div class="subcase"><p class="eyebrow">Memory at scale · estimate</p>
    ${controls('length',['8K','32K','128K'])}
    <p class="capacity"><b id="capacity"></b> per sequence</p>
    <small>32 layers, 8 KV heads, 128 values per head, 16-bit precision. K means 1,024 tokens.</small></div>`,
    `<article><p class="eyebrow">01 / The mechanism</p><h2>Store the past once</h2>
    <p>Each token produces a query, a key and a value. The new query compares itself with the earlier keys, then uses those scores to mix the values. A causal model can save those earlier key and value vectors because future tokens cannot affect them.</p>
    <p>This example runs two small attention layers twice. The first pass starts from scratch. The second reuses a saved prefix. Both use the same fixed weights and token positions. The output check compares every coordinate at every position.</p></article>
    <article><p class="eyebrow">02 / The tradeoff</p><h2>Computation becomes memory</h2>
    <p>One sequence needs two tensors × layers × tokens × KV heads × head width × bytes per value. The calculator uses a separate example configuration. It excludes model weights, batching and allocator overhead.</p>
    <p>Decoding can reuse previous tokens within a request. Sharing work across requests also needs a matching prefix and compatible model state. This lab matches individual tokens. Some serving engines reuse whole blocks.</p></article>
    <aside><h3>Why this matters for agents</h3><p>Keep stable tool definitions ahead of changing request details when the serving system supports prefix reuse. Check permissions and isolate caches between users. <a href="#context">Retrieval</a> changes how much text enters the model. Caching changes how much of that text the model processes again.</p><p>One word represents one toy token. The display counts key and value projections. API cost and latency would require separate measurements. This small attention stack does not generate text.</p></aside>`,
    [['Attention code',code+'inference.mjs'],['Checks',code+'inference.test.mjs'],['Hugging Face · KV cache','https://huggingface.co/docs/transformers/main/cache_explanation'],['vLLM · prefix reuse','https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/']]);
  let change=0;
  function update(){
    const added=+$('extra').value;
    const {warm,cold,base,maxError}=cacheRun(change,added),n=warm.words.length;
    $('quick').textContent=`${warm.reused} tokens reused · ${warm.projections} of ${cold.projections} K/V projections`;
    $('count').textContent=added;
    $('editText').textContent=['Keep the original eight tokens and add a short follow-up.','Change “week” to “month”. Every token from position six needs fresh context.','Change “use” to “read”. Even words that look unchanged now have a different history.'][change];
    const wordrow=(words,old)=>`<div class="wordrow" style="--n:${n}">${warm.words.map((w,i)=>`<span class="${old?'original':i<warm.reused?'reused':i>=8?'added':'changed'}">${words[i]||'·'}</span>`).join('')}</div>`;
    const weights=warm.maps.at(-1);
    $('display').innerHTML=`<div class="flex"><p class="eyebrow">Cached prefix</p><span class="key">${warm.reused} of ${n} reused</span></div>
    ${wordrow(base,true)}${wordrow(warm.words,false)}
    <div class="legend"><i>Reused</i><i>Recomputed</i><i>New</i></div>
    ${stats(cold.projections,'K/V projections · cold',warm.projections,'K/V projections · warm')}
    <div class="flex"><span class="cap">Last token’s attention</span><span class="key">Layer 2</span></div>
    <div class="weights" style="--n:${n}">${weights.map((a,i)=>`<div title="${warm.words[i]} · ${(a*100).toFixed(1)}%"><span style="height:${a/Math.max(...weights)*100}%"></span></div>`).join('')}</div>
    ${alertBox(maxError<1e-10?'Outputs match':'Output mismatch',`Maximum absolute difference · ${maxError.toPrecision(2)}. The final query still attends to all ${n} positions.`,maxError>=1e-10)}`;
  }
  const memory=i=>$('capacity').textContent=(kvBytes([8192,32768,131072][i])/2**30)+' GiB';
  bind('length',memory);bind('edit',k=>{change=k;update()});$('extra').oninput=update;memory(0);update();
}

function spark(seq,pred){
  const x=i=>35+i*62, y=v=>157-v*5.2, coords=seq.map((v,i)=>[x(i),y(v)]);
  return `<svg class="series" viewBox="0 0 575 190" role="img" aria-label="Lag in minutes ${seq.join(', ')}, forecast ${pred.toFixed(1)}">
    ${[0,15,25].map(v=>`<path d="M35 ${y(v)}H557" stroke="${v===15?'#e8a977':'#385555'}" stroke-dasharray="${v===15?'5 5':'0'}"/><text x="4" y="${y(v)+4}">${v}</text>`).join('')}
    <text x="366" y="${y(15)-9}" style="fill:#ffb87e">15 min target</text>
    <polyline points="${coords.join(' ')}" fill="none" stroke="#97d8ff" stroke-width="3.5" stroke-linejoin="round"/>
    ${coords.map(([a,b])=>`<circle cx="${a}" cy="${b}" r="4.7" fill="#97d8ff"/>`).join('')}
    <path d="M${coords.at(-1)}L${x(8)} ${y(pred)}" fill="none" stroke="#c6fa71" stroke-dasharray="5 4" stroke-width="3"/>
    <circle cx="${x(8)}" cy="${y(pred)}" r="7" fill="#c6fa71" stroke="#10292b" stroke-width="2"/>
    <text x="35" y="181">Earlier</text><text x="${x(7)-15}" y="181">Now</text><text x="${x(8)-16}" y="181" style="fill:#c6fa71">Next</text></svg>`;
}
export async function lstm(){
  const model=await resource('lstm.json');
  if(location.hash!=='#lstm')return;
  const errors=model.mae;
  scaffold('lstm','Forecasting how late a feed will be','LSTM forecasting','All three feeds are 14 minutes behind. One is catching up. Switch between their histories to see how a long short-term memory network (LSTM) predicts the next delay.',
    `<p class="eyebrow">Feed history</p>${controls('trend',['Rising','Falling','Spike'])}
    <div class="sequence" id="seriesValues"></div>
    <div class="subcase"><p class="eyebrow">Recurrent state</p>${controls('memory',['Keep history','Reset each step'])}
    <p class="quick" aria-hidden="true" id="quick"></p>
    <p class="hint" id="why"></p></div>
    <p class="note">8 observations · 1 forecast<br>Trained on 4,096 synthetic sequences</p>`,
    `<article><p class="eyebrow">01 / Inside the cell</p><h2>What the cell keeps at each update</h2>
    <p>An LSTM is a recurrent neural network. It carries a cell state and a hidden state between readings. The forget gate scales old memory. The input gate scales a proposed update. The output gate controls what becomes visible to the next step.</p>
    <label>Inspect reading <output id="which"></output><input class="range" type="range" id="tick" min="1" max="8" value="8"></label>
    <div id="cell"></div></article>
    <article><p class="eyebrow">02 / Test results</p><h2>Four forecasts on the same test data</h2>
    <p>Mean absolute error in minutes on 512 held-out synthetic sequences. Lower is better. Each method receives the same test sequences.</p>
    <div class="evaltable">${[['Use last reading','last'],['Linear regression','linear'],['LSTM','lstm'],['LSTM with state reset','reset']].map(([title,k])=>`<div><span>${title}</span><strong>${errors[k].toFixed(3)}</strong></div>`).join('')}</div>
    <p>Linear regression came within a quarter of a second of the LSTM’s average error. I would start with regression and test both models on real incidents before deploying the LSTM.</p></article>
    <aside><h3>Where I would use the forecast</h3><p>An early warning could tell an on-call engineer to check backlog before a report goes stale. The <a href="#agent">data quality agent</a> still checks the observed timestamp. A forecast alone cannot approve a release.</p>
    <p>The model has eight hidden units. I trained it in NumPy with backpropagation through time. The chart runs those learned weights in JavaScript. Resetting state is a diagnostic intervention on the same network. The three hand-picked examples are separate from the test set.</p></aside>`,
    [['Training code',code+'train_lstm.py'],['Weights and metrics',code+'lstm.json'],['Inference code',code+'inference.mjs'],['PyTorch · LSTM equations','https://docs.pytorch.org/docs/stable/generated/torch.nn.LSTM.html']]);
  let scenario=0,reset=false,trace;
  function gates(){
    const s=+$('tick').value,p=trace[s-1],j=0;
    $('which').textContent=s+' of 8';
    $('cell').innerHTML=`<div class="calculation">Unit 1 · cell state<br>${p.f[j].toFixed(3)} × ${p.prior[j].toFixed(3)} + ${p.i[j].toFixed(3)} × ${p.g[j].toFixed(3)} ≈ ${p.c[j].toFixed(3)}<br>Hidden state ≈ ${p.o[j].toFixed(3)} × tanh(${p.c[j].toFixed(3)})</div>`;
  }
  function update(){
    const {seq}=model.demos[scenario];
    trace=forecast(model,seq,reset);const pred=trace.at(-1).value;
    $('seriesValues').innerHTML=seq.map(n=>`<span>${n}</span>`).join('');
    $('why').textContent=reset?'Both states reset to zero before every reading. Switch histories and the prediction stays fixed.':'The cell carries information across all eight readings. Compare rising and falling delays.';
    const pass=pred<=15;
    $('quick').textContent=`Forecast ${pred.toFixed(1)} min · ${pass?'Below':'Above'} target`;
    $('display').innerHTML=`<div class="flex"><span class="eyebrow">Feed lag · minutes</span><span class="key">${reset?'History cleared':'History retained'}</span></div>
    ${spark(seq,pred)}${stats('14 min','Latest observation',pred.toFixed(1)+' min','Predicted next lag')}
    ${alertBox(pass?'Below the 15-minute target':'Above the 15-minute target',reset?'Only the final 14-minute reading can influence this forecast.':scenario===2?'A sudden spike can reverse quickly. Confirm the next reading before acting.':pass?'The model sees a recovering feed. The last reading alone hides that change.':'The trend suggests a delay. Check the queue before the next refresh.',!pass)}`;
    gates();
  }
  bind('trend',k=>{scenario=k;update()});bind('memory',k=>{reset=!!k;update()});$('tick').oninput=gates;update();
}

export async function rust(){
  const [reference,wasm]=await Promise.all([resource('reference.json'),resource('policy.wasm')]);
  if(location.hash!=='#rust')return;
  scaffold('rust','Checking a Rust port against the Python original','Rust · WebAssembly','A rewrite has to make the same decision as the original. Try 372 sample requests and see which one makes the Rust and Python versions disagree.',
    `<p class="eyebrow">Rust candidate</p>${controls('version',['Boundary bug','Approval bug','Fixed'])}
    <div id="patch" class="calculation"></div>
    <p class="quick" aria-hidden="true" id="quick"></p>
    <p class="hint" id="bug"></p><div class="subcase"><p class="eyebrow">Python reference</p>
    <p>Publish only if lag is at most 15 minutes, all five scores arrived and a reviewer approved.</p></div>
    <p class="note">Python outputs recorded offline.<br>Rust executes here in WebAssembly.</p>`,
    `<article><p class="eyebrow">01 / Design reference</p><h2>Compare the work in stages</h2>
    <p>Anthropic described checking its Messages API migration by comparing the Python and Rust paths at intermediate checkpoints. A response can look correct because two mistakes cancel each other, or because a later check masks an earlier one.</p>
    <p>I used the same idea for a smaller problem. The inputs combine 31 lag values, six possible score counts and two approval states. The browser calls a compiled Rust function on every tuple. No external action runs twice.</p></article>
    <article><p class="eyebrow">02 / Release decision</p><h2>Why one result is enough to stop</h2>
    <p>A strict comparison rejects exactly 15 minutes. Twelve cases disagree on freshness. Only one changes the final action because the other eleven already fail a different condition. Skipping approval has a different footprint.</p>
    <p>The fixed candidate must agree on every checkpoint. Passing this finite input grid establishes agreement for this rule and range. Performance, load and production safety still require separate tests.</p></article>
    <aside><h3>Where Claude fits</h3><p>The Bun team used Claude Fable 5 during its Zig-to-Rust rewrite. Anthropic’s API migration started in Python. Both illustrate the value of a way to check generated code. This independent experiment ports a synthetic reporting rule. The two faulty candidates are deliberate test cases.</p><p><a href="#claims">See how an MCP worker handles an approval failure</a>.</p></aside>`,
    [['Python reference',code+'replay.py'],['Rust source',code+'policy.rs'],['Test suite',code+'inference.test.mjs'],['Anthropic · Messages API','https://www.anthropic.com/research/migrating-api-to-rust'],['Bun · Fable 5','https://bun.com/blog/bun-in-rust']]);
  function update(mode){
    const {rows,changed,divergent,first}=compare(reference,wasm,mode);
    $('quick').textContent=changed?`${divergent} paths differ · ${changed} changed decision${changed===1?'':'s'}`:'All 372 cases match';
    $('patch').textContent=['age < 15','approved = true','age <= 15 && complete && approved'][mode];
    $('bug').textContent=['The port rejects a feed exactly at the limit. Look at the orange column.','The candidate ignores the approval flag. Every unapproved input now differs.','All four checkpoints match the Python reference across the full test grid.'][mode];
    const matrix=Array.from({length:12},(_,j)=>rows.filter((_,i)=>i%12===j)).flat();
    $('display').innerHTML=`<div class="flex"><span class="eyebrow">372 replayed inputs</span><span class="key">${rows.length-divergent} match</span></div>
    <div class="matrix" role="img" aria-label="${divergent} differing paths, ${changed} changed release decision${changed===1?'':'s'}. Columns show feed lag from 0 to 30 minutes.">${matrix.map(row=>`<i class="${row.changed?'flip':row.diff>=0?'diff':''}" title="${row.age} min · ${row.scores} scores · ${row.approved?'approved':'unapproved'}"></i>`).join('')}</div>
    <div class="axis"><span>0 min</span><span>15</span><span>30 min</span></div>
    ${stats(divergent,'Paths with a difference',changed,'Decisions changed')}
    <div class="example"><div class="flex"><span class="cap">${changed?'First changed decision':'Boundary check'}</span><span class="key">${first.age} min · ${first.scores}/5 · ${first.approved?'approved':'unapproved'}</span></div>
    <div class="compare"><div></div>${['Fresh','Scores','Approval','Release'].map(v=>`<b>${v}</b>`).join('')}
    ${[first.expected,first.actual].map((vals,i)=>`<b>${i?'Rust':'Python'}</b>${vals.map((v,j)=>`<span class="${i&&v!==first.expected[j]?'mark':''}">${j===3?(v?'Send':'Hold'):(v?'Yes':'No')}</span>`).join('')}`).join('')}</div></div>
    <p class="verdict${changed?' stop':''}">${changed?'Stop the rollout · '+(mode===0?'freshness differs':'approval differs'):'All 372 cases match · ready for further testing'}</p>`;
  }
  bind('version',update);update(0);
}
