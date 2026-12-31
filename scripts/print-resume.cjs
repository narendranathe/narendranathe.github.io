// Offline renderer for snap-resume.py --from-html. Only the local page and fonts are used.
const { chromium } = require('playwright-core');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const origin = 'https://resume.invalid';

async function printResume() {
  const browser = await chromium.launch(process.env.CHROME
    ? { executablePath: process.env.CHROME }
    : { channel: 'chrome' });
  try {
    const page = await browser.newPage({ javaScriptEnabled: false, serviceWorkers: 'block' });
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.origin !== origin) return route.abort();
      const file = url.pathname === '/resume/' ? '/resume/index.html' : url.pathname;
      if (!/^\/(resume\/index\.html|reader-nav\.css|static\/type\/[\w-]+\.(?:css|woff))$/.test(file))
        return route.abort();
      return route.fulfill({ path: path.join(root, file) });
    });
    await page.emulateMedia({ media: 'print' });
    await page.goto(origin + '/resume/');
    const cv = await page.locator('article.cv').evaluate(async el => {
      await document.fonts.ready;
      if (!document.fonts.check('bold 10pt DM') || !document.fonts.check('10pt DM'))
        throw new Error('The Resume fonts failed to load.');
      return { text: el.innerText, links: [...el.querySelectorAll('a')].map(a => a.href) };
    });
    const pdf = await page.pdf({ preferCSSPageSize: true, printBackground: true, tagged: true });
    process.stdout.write(JSON.stringify({ ...cv, pdf: pdf.toString('base64') }));
  } finally {
    await browser.close();
  }
}

printResume().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
