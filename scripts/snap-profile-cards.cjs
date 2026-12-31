// Render the archive's two profile cards from their actual link captions.
// Run with Node, playwright-core and Chrome, as for print-resume.cjs.
const {chromium} = require('playwright-core');
const {createHash} = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '..');
const archive = path.join(root, 'previous.html');
const profiles = [
  ['GitHub', '#0d1117', '&lt; &gt;', 'Browse repositories'],
  ['Substack', '#ff6719', 'S', 'Read on Substack'],
];

async function render() {
  let html = fs.readFileSync(archive, 'utf8');
  const browser = await chromium.launch(process.env.CHROME
    ? {executablePath: process.env.CHROME}
    : {channel: 'chrome'});
  try {
    const page = await browser.newPage({viewport: {width: 240, height: 320}});
    for (const [name, color, mark, heading] of profiles) {
      const file = 'preview-' + name.toLowerCase() + '.png';
      const url = '/static/' + file;
      const matches = [...html.matchAll(/data-hover-preview="([^"]+)"[^>]*data-hover-caption="([^"]+)"/g)]
        .filter(m => m[1].split('?')[0] === url);
      if (!matches.length || !matches.every(m => m[2] === matches[0][2])) {
        throw new Error('Missing or inconsistent captions for ' + file);
      }
      await page.setContent(`<!doctype html><meta charset="utf-8"><style>
        body{margin:0;border:1px solid #e5e5e5;box-sizing:border-box;height:100vh;
          text-align:center;font:14px Arial,sans-serif;color:#181818}
        header,b{background:${color};color:white}
        header{height:110px;font:bold 18px/22px Arial;padding-top:29px;box-sizing:border-box}
        strong{display:block;font-size:30px;line-height:38px;margin-top:11px}
        h1{font-size:15px;margin:48px auto 6px}
        p{font:12px/16px Arial;color:#555;margin:0 auto;width:192px;text-wrap:balance;height:32px}
        b{display:inline-block;margin-top:19px;border-radius:24px;padding:10px 18px;font-size:12px}
      </style><header>${name}<strong>${mark}</strong></header><h1>${heading}</h1><p></p><b>View profile</b>`);
      await page.locator('p').evaluate((el, text) => { el.textContent = text; }, matches[0][2]);
      const png = await page.screenshot();
      const version = createHash('sha256').update(png).digest('hex').slice(0, 8);
      fs.writeFileSync(path.join(root, 'static', file), png);
      for (const [original, src] of matches) {
        html = html.replace(original, original.replace(src, url + '?v=' + version));
      }
      console.log(file, version, png.length, 'bytes');
    }
    fs.writeFileSync(archive, html);
  } finally {
    await browser.close();
  }
}
render().catch(error => { console.error(error); process.exitCode = 1; });
