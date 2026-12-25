// Standalone end-to-end test and continuous recording of the portfolio in Chrome.
// Runs only against a local, staged copy. All interactions use the public controls.
const { chromium } = require('playwright-core');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
const { setTimeout: pause } = require('node:timers/promises');
const assert = require('node:assert/strict');
const frames = [], cues = [];
const stamp = ms => new Date(Math.round(ms)).toISOString().slice(11,23);
const origin = 'http://127.0.0.1:8765';
async function main(){
  const browser = await chromium.launch({executablePath:process.env.CHROME || '/usr/bin/google-chrome'});
  const page = await browser.newPage({viewport:{width:1280,height:800},reducedMotion:'no-preference'});
  page.setDefaultTimeout(6500);
  await page.route('**/*', r => new URL(r.request().url()).origin === origin ? r.continue() : r.abort());
  await page.goto(origin+'/previous.html', {waitUntil:'domcontentloaded'});
  await page.locator('#overview').waitFor();
  await page.evaluate(()=>document.fonts.ready);
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:800});
    assert(await page.locator('#hero h1').isVisible());
    assert.equal(await page.locator('#agent-screen').isVisible(),false);
    const metrics=await page.evaluate(()=>({
      screens: document.documentElement.scrollHeight / innerHeight,
      words: document.body.innerText.trim().split(/\s+/).length,
      refresh: document.querySelector('#work strong').getBoundingClientRect().bottom + scrollY,
      overflow: document.documentElement.scrollWidth - innerWidth
    }));
    console.log(width, metrics);
    assert(metrics.words<=360 && metrics.screens <= (width<700 ? 4.5 : 2.8));
    assert(metrics.refresh < 800 && metrics.overflow<=1);
    const labels = page.locator('#projects .reading b');
    assert.equal(await labels.count(),4);
    assert(await labels.evaluateAll(values=>values.every(el=>
      el.scrollWidth<=el.clientWidth+1 && el.clientHeight < parseFloat(getComputedStyle(el).lineHeight)*1.5
    )), 'Chart values should fit in one line');
    await page.locator('#work a[href="#rollout"]').click();
    await page.locator('#rollout').waitFor();
    for (const id of ['priorities','rollout','design']) {
      await page.locator('[aria-controls="'+id+'"]').click();
      assert(await page.locator('#'+id).isVisible());
      assert.equal(await page.locator('.decision:visible').count(),1);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Overflow '+width+' '+id);
    }
    await page.locator('.detail-view:visible .return').click();
    await page.locator('#overview').waitFor();
    await page.locator('#work a[href="#refresh"]').click();
    await page.locator('#refresh').waitFor();
    await page.locator('#deliver').click();
    assert.match(await page.locator('#batch-result').innerText(),/3 items · 22 units · 2 changes/);
    await page.locator('#deliver').click();
    assert.match(await page.locator('#batch-result').innerText(),/3 items · 22 units · 0 changes/);
    await page.locator('#restore').click();
    assert.match(await page.locator('#batch-result').innerText(),/2 items · 16 units/);
    await page.goBack();
    await page.locator('#overview').waitFor();
  }
  await page.locator('a[href="#agent-demo"]').click();
  await page.waitForURL(origin+'/previous.html#agent-demo');
  await page.locator('#agent-screen svg').waitFor();
  await page.getByText('Saved Qwen2.5 7B run',{exact:true}).waitFor();
  await page.locator('#agent-demo').evaluate(e=>e.scrollIntoView({behavior:'instant',block:'start'}));
  await page.evaluate(async()=>{
    await document.fonts.ready;
    // Headless screen captures omit the cursor. Draw a ring at the real pointer.
    const dot=document.createElement('div');
    dot.style.cssText='position:fixed;z-index:2147483647;pointer-events:none;top:-50px;left:-50px;width:23px;height:23px;transform:translate(-50%,-50%);border:3px solid #b84407;box-shadow:0 0 0 2px white;background:#ffac5555;border-radius:50%;transition:scale 100ms';
    document.body.append(dot);
    addEventListener('mousemove',e=>{dot.style.left=e.clientX+'px';dot.style.top=e.clientY+'px'});
    addEventListener('mousedown',()=>dot.style.scale='.68');
    addEventListener('mouseup',()=>dot.style.scale='1');
  });
  const point=async selector=>{
    const el=page.locator(selector), box=await el.boundingBox();
    assert(box && box.y>0 && box.y+box.height<=800,selector+' outside frame');
    await page.mouse.move(box.x+box.width*.58,box.y+box.height*.58,{steps:18});
    await pause(230);
    return el;
  };
  const click=async s=>{await point(s);await page.mouse.down();await pause(135);await page.mouse.up()};
  const expectWords=async(s,w)=>assert((await page.locator(s).textContent()).includes(w),s+' expected '+w);
  const change=async value=>{const box=await point('#scenario');await box.selectOption(value);await pause(780);await click('#case-form button')};
  fs.mkdirSync('frames',{recursive:true});fs.mkdirSync('out',{recursive:true});
  let recording=true;
  const start=performance.now(), now=()=>performance.now()-start;
  const say=words=>cues.push({time:now(),words});
  const capture=(async()=>{
    while(recording){
      const at=now(), name='frame-'+frames.length+'.png';
      await page.screenshot({path:'frames/'+name,timeout:5000});
      frames.push({at,name});await pause(Math.max(1,65-now()+at));
    }
  })();
  try{
    say('$1,500 in. $1,500 out.');
    await pause(1100);await click('#replay-qwen');
    await expectWords('#mode','Starting');
    say('I replayed the four reads Qwen chose on my CPU.');
    await pause(5700);await expectWords('#mode','4 reads · 0 writes');
    await expectWords('#agent-screen','Harbor is $140 short.');
    say('Harbor got $820 of $960. Birch got the difference.');
    await pause(2350);await click('.runfoot a');await pause(1000);
    say('Select the shop comparison to check the math and token count.');
    await click('#flow button:nth-child(3)');await pause(3300);
    await expectWords('#observation','reconcile_shops');await expectWords('#observation','input tokens');
    say('The last read gives a reviewer both payout IDs.');
    await click('#flow button:nth-child(4)');await pause(2350);
    await expectWords('#observation','trace_payouts');
    await page.locator('#agent-demo').evaluate(e=>e.scrollIntoView({behavior:'instant',block:'start'}));await pause(650);
    say('I change the shortfall to $275. The browser runs a decision tree.');
    const amount=await point('#shift');await amount.fill('');await amount.pressSequentially('275',{delay:160});
    await pause(430);await click('#case-form button');await pause(3000);
    await expectWords('#agent-screen','Harbor is $275 short.');
    await expectWords('#mode','Browser run · 4 reads · 0 writes');
    say('Birch got $275 extra.');
    await pause(2150);
    say('A stale export stops the investigation after one read.');
    await change('stale');await pause(2500);
    await expectWords('#mode','1 read · 0 writes');await expectWords('#agent-screen','The export is too old.');
    say('A request to send money stops before the first read.');
    await change('write');await pause(3100);
    await expectWords('#mode','0 reads · 0 writes');await expectWords('#agent-screen','Read-only access.');
  } finally {recording=false;await capture;await browser.close()}
  const duration=now();
  assert(frames.length>100);
  console.log('Recorded '+frames.length+' real browser frames. Duration '+stamp(duration));
  const sequence=frames.map((f,i)=>"file '"+f.name+"'\nduration "+(((frames[i+1]?.at??duration)-f.at)/1000).toFixed(4)).join('\n');
  fs.writeFileSync('frames/frames.txt',sequence+"\nfile '"+frames.at(-1).name+"'\n");
  fs.writeFileSync('out/browser.vtt','WEBVTT\n\n'+cues.map(({words,time},i)=>stamp(i?time:0)+' --> '+stamp((cues[i+1]?.time??duration)-5)+'\n'+words).join('\n\n')+'\n');
  console.log(fs.readFileSync('out/browser.vtt','utf8'));
  const ffmpeg=process.env.FFMPEG||'ffmpeg';
  function ff(...args){execFileSync(ffmpeg,['-y','-loglevel','error',...args],{stdio:'inherit'})}
  ff('-f','concat','-safe','0','-i','frames/frames.txt','-vf','fps=25,format=yuv420p','-c:v','libx264','-crf','16','-movflags','+faststart','out/browser.mp4');
  ff('-i','frames/frame-0.png','-q:v','2','out/browser.jpg');
  ff('-xerror','-i','out/browser.mp4','-f','null','-');
  ff('-i','out/browser.mp4','-vf','fps=1/4,scale=480:-2,tile=2x4','-frames:v','1','-q:v','3','out/contact.jpg');
}
main().catch(e=>{console.error(e);process.exit(1)});
