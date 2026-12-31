// Records the five demo videos from the public pages and checks each result on the way.
// Usage: serve dist on port 8765, then node scripts/record-settlement.cjs [name ...]
// Every click goes through the visible controls. The only addition is a ring that shows the pointer.
const { chromium } = require('playwright-core');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { setTimeout: pause } = require('node:timers/promises');
const assert = require('node:assert/strict');

const ORIGIN = process.env.ORIGIN || 'http://127.0.0.1:8765';
const OUT = path.resolve(process.env.OUT || 'out');
const FFMPEG = process.env.FFMPEG || 'ffmpeg';
const FRAME = {width: 960, height: 540, scale: 4 / 3};
const stamp = ms => new Date(Math.round(ms)).toISOString().slice(11, 23);

// Each step is [caption, seconds, action, words the page must show afterwards].
const DEMOS = {
  refunds: {
    page: '/replays.html', card: '#refunds .experiment', width: 620, tall: 450, poster: 2, alt: 'webp',
    steps: [
      ['Two buyers each request an $84 refund.', 4, ui => ui.point('.sequence:nth-child(1)'), 'A17'],
      ['B42 passed inspection before it arrived.', 4, ui => ui.point('.sequence:nth-child(2) span:nth-of-type(3)'), 'Passed'],
      ['A17 gets $84. B42 stays on hold.', 4.5, ui => ui.click('[data-pick=A17]'), 'A17 received $84'],
      ['Retrying A17 pays $0 more.', 4, ui => ui.click('#retry'), 'This retry adds $0. Total refunded is $84.'],
      ['B42 passes a new inspection. Each buyer gets $84 once.', 4.5, ui => ui.click('#inspect'), 'The two refunds now total $168.']
    ]
  },
  renewals: {
    page: '/replays.html', card: '#renewals .experiment', width: 620, tall: 390, poster: 2, alt: 'webp',
    steps: [
      ['I set aside $12 of $250, leaving $238.', 4, ui => ui.point('#available'), '$238'],
      ['The renewal costs $19. I set aside $7 more.', 4, ui => ui.click('#advance'), 'The price has changed.'],
      ['The $19 payment clears the reserve. I have $231 left.', 4.4, ui => ui.click('#advance'), 'The bill is paid.'],
      ['The same debit arrives again. I still have $231.', 3.8, ui => ui.click('#advance'), 'Duplicate skipped.'],
      ['The same ID now says $190. I block it for review.', 4.8, ui => ui.click('#advance'), 'Conflicting debit rejected.']
    ]
  },
  trace: {
    page: '/trace/', card: '#investigate', width: 640, poster: 0, alt: 'jpg',
    steps: [
      ['The totals match at $1,500, but Harbor is $140 short.', 4, ui => ui.point('.display'), 'Harbor is $140 short.'],
      ['I change the amount to $275. A small decision tree picks each read.', 6, async ui => {
        await ui.point('#shift'); await ui.type('#shift', '275'); await ui.click('#case-form button');
      }, 'Harbor is $275 short.'],
      ['With both payouts corrected, the checks pass.', 5.4, ui => ui.choose('clean'), '3 reads · 0 writes'],
      ['A stale export stops the run after one read.', 4, ui => ui.choose('stale'), '1 read · 0 writes'],
      ['Ask it to send money and it blocks the request.', 4.6, ui => ui.choose('write'), '0 reads · 0 writes']
    ]
  },
  settlement: {
    page: '/case-studies/payments/', card: '#audit', width: 760, tall: 625, poster: 0, alt: 'webp',
    steps: [
      ['The batch balances, but Harbor is $140 short.', 4.5, ui => ui.point('#audit-result tbody tr:nth-child(2) th'), 'Harbor is $140 short'],
      ['The same payout record arrives twice. It counts once.', 4.4, ui => ui.click('.tool-choices button:nth-child(2)'), 'The copy is ignored'],
      ['One payout ID has two amounts, so the check stops.', 4.4, ui => ui.click('.tool-choices button:nth-child(3)'), 'Payout P-01 appears with two amounts'],
      ['A payout in euros can’t settle a debt in dollars.', 4.4, ui => ui.click('.tool-choices button:nth-child(4)'), 'The batch waits'],
      ['With the $140 back at Harbor, both shops match.', 4.4, ui => ui.click('.tool-choices button:nth-child(5)'), 'Both shops match.']
    ]
  },
  filings: {
    page: '/case-studies/filing-lens/', card: '#lookup .workbench', width: 900, tall: 545, poster: 0, alt: 'webp',
    steps: [
      ['NVIDIA reported $11.93 per share for fiscal 2024.', 4.5, ui => ui.point('#lookup-result strong'), '$11.93'],
      ['One day earlier, the filing wasn’t public. The tool gives no answer.', 4.5, ui => ui.click('.tool-choices button:nth-child(1)'), 'No answer'],
      ['On February 21, 2024, it was.', 3.8, ui => ui.click('.tool-choices button:nth-child(2)'), 'Feb 21, 2024'],
      ['After a stock split, a later filing shows the same year as $1.19.', 4.7, ui => ui.click('.tool-choices button:nth-child(3)'), '$1.19'],
      ['Free cash flow shows both numbers behind it.', 4.7, ui => ui.click('.tool-choices button:nth-child(4)'), 'Operating cash']
    ]
  }
};

async function record(browser, name) {
  const demo = DEMOS[name];
  const context = await browser.newContext({
    viewport: {width: FRAME.width, height: FRAME.height}, deviceScaleFactor: FRAME.scale, reducedMotion: 'no-preference'
  });
  const page = await context.newPage();
  page.setDefaultTimeout(6500);
  await page.route('**/*', r => new URL(r.request().url()).origin === ORIGIN ? r.continue() : r.abort());
  await page.goto(ORIGIN + demo.page);
  await page.waitForTimeout(400);
  // Center the live demo and make it as large as the frame allows. Leave room below for captions.
  await page.evaluate(async ({selector, width, tall, frame}) => {
    await document.fonts.ready;
    const card = document.querySelector(selector);
    const back = document.createElement('div');
    back.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:#edf0e9';
    card.before(back);
    card.style.cssText += ';position:fixed;z-index:2147483001;margin:0;width:' + width + 'px;max-width:none;left:50%;top:20px;transform-origin:top center;box-shadow:0 8px 30px #14312618';
    const fit = Math.min((frame.width - 40) / card.offsetWidth, (frame.height - 84) / (tall || card.offsetHeight));
    card.style.transform = 'translateX(-50%) scale(' + fit + ')';
    card.dataset.stage = '1';
    const dot = document.createElement('div');
    dot.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;top:-50px;left:-50px;width:22px;height:22px;transform:translate(-50%,-50%);border:3px solid #b84407;box-shadow:0 0 0 2px white;background:#ffac5555;border-radius:50%;transition:scale .12s';
    document.body.append(dot);
    addEventListener('mousemove', e => { dot.style.left = e.clientX + 'px'; dot.style.top = e.clientY + 'px'; });
    addEventListener('mousedown', () => dot.style.scale = '.68');
    addEventListener('mouseup', () => dot.style.scale = '1');
  }, {selector: demo.card, width: demo.width, tall: demo.tall, frame: FRAME});

  const card = page.locator('[data-stage]');
  const ui = {
    async point(selector) {
      const box = await card.locator(selector).first().boundingBox();
      assert(box && box.y >= 0 && box.y + box.height <= FRAME.height, selector + ' is outside the frame');
      await page.mouse.move(box.x + box.width * .58, box.y + box.height * .62, {steps: 14});
      await pause(160);
    },
    async click(selector) { await ui.point(selector); await page.mouse.down(); await pause(120); await page.mouse.up(); },
    async type(selector, text) {
      const field = card.locator(selector); await field.fill(''); await field.pressSequentially(text, {delay: 150}); await pause(250);
    },
    async choose(value) { await ui.point('#scenario'); await card.locator('#scenario').selectOption(value); await pause(500); await ui.click('#case-form button'); }
  };

  const work = path.join(OUT, name + '-frames');
  fs.mkdirSync(work, {recursive: true});
  const frames = [], cues = [];
  let recording = true;
  const started = performance.now(), now = () => performance.now() - started;
  const capture = (async () => {
    while (recording) {
      const at = now(), file = frames.length + '.jpg';
      await page.screenshot({path: path.join(work, file), type: 'jpeg', quality: 96, timeout: 5000}).catch(e => { if (recording) throw e; });
      frames.push({at, file});
      await pause(Math.max(1, 80 - now() + at));
    }
  })();
  let poster = 0;
  try {
    for (const [i, [caption, seconds, act, words]] of demo.steps.entries()) {
      const begin = now();
      cues.push({at: begin, caption});
      await act(ui);
      await pause(Math.max(0, seconds * 1000 - (now() - begin)));
      const text = await card.evaluate(e => e.textContent.replace(/\s+/g, ' '));
      assert(text.includes(words), name + ' step ' + (i + 1) + ' expected: ' + words + '\nFound: ' + text.slice(0, 600));
      const box = await card.boundingBox();
      assert(box.y + box.height <= FRAME.height - 44, name + ' step ' + (i + 1) + ' leaves no room for captions: ' + Math.round(box.y + box.height));
      if (i === demo.poster) poster = frames.length - 1;
    }
  } finally { recording = false; await capture; }
  const length = now();
  await context.close();
  assert(frames.length > length / 250, name + ' has too few frames: ' + frames.length);

  const list = frames.map((f, i) => "file '" + f.file + "'\nduration " + (((frames[i + 1]?.at ?? length) - f.at) / 1000).toFixed(4)).join('\n');
  fs.writeFileSync(path.join(work, 'list.txt'), list + "\nfile '" + frames.at(-1).file + "'\n");
  const ff = (...args) => execFileSync(FFMPEG, ['-y', '-loglevel', 'error', ...args], {stdio: 'inherit'});
  const video = path.join(OUT, name + '.mp4');
  ff('-f', 'concat', '-safe', '0', '-i', path.join(work, 'list.txt'), '-vf', 'fps=20,scale=1280:720:flags=lanczos,format=yuv420p',
    '-t', (length / 1000).toFixed(3), '-c:v', 'libx264', '-preset', 'slow', '-tune', 'animation', '-crf', '21', '-movflags', '+faststart', video);
  ff('-xerror', '-i', video, '-f', 'null', '-');
  const end = Math.floor(length / 50) * 50;
  fs.writeFileSync(path.join(OUT, name + '.vtt'), 'WEBVTT\n\n' + cues.map(({at, caption}, i) =>
    stamp(i ? at : 0) + ' --> ' + stamp(cues[i + 1]?.at ?? end) + '\n' + caption).join('\n\n') + '\n');
  ff('-i', path.join(work, poster + '.jpg'), '-vf', 'scale=1280:720', '-frames:v', '1', ...(demo.alt === 'jpg' ? ['-q:v', '3'] : ['-quality', '86']), path.join(OUT, name + '.' + demo.alt));
  ff('-i', video, '-vf', 'fps=1/4,scale=480:-2,tile=2x3', '-frames:v', '1', '-q:v', '3', path.join(OUT, name + '-contact.jpg'));
  fs.rmSync(work, {recursive: true});
  console.log(name + ': ' + frames.length + ' frames, ' + (length / 1000).toFixed(1) + ' s, ' + Math.round(fs.statSync(video).size / 1024) + ' KB');
}

(async () => {
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(DEMOS);
  fs.mkdirSync(OUT, {recursive: true});
  const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome'});
  try {
    const queue = [...names];
    const failed = [];
    await Promise.all([1, 2, 3].map(async () => {
      for (let n; (n = queue.shift());) await record(browser, n).catch(e => failed.push(n + ': ' + e.message));
    }));
    if (failed.length) throw new Error(failed.join('\n'));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
