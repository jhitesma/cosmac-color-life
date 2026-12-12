#!/usr/bin/env node
// Screenshot the built site (dist/) with headless Chromium: the landing page and each
// unit, desktop and phone width, after the emulator has run for a few seconds.
// Reports page errors and sideways overflow; exits 1 if there are any.
// Usage: node scripts/screenshot.js [outdir]      (make shots)
// Playwright is installed globally by the dev container (see .devcontainer/post-create.sh).
const fs = require('fs'), path = require('path'), http = require('http');
const { execSync } = require('child_process');
const { createRequire } = require('module');
let chromium;
try { ({ chromium } = require('playwright')); }
catch (_) {
  const root = execSync('npm root -g').toString().trim();
  ({ chromium } = createRequire(path.join(root, 'noop.js'))('playwright'));
}

const DIST = path.join(__dirname, '..', 'dist');
const OUT = path.resolve(process.argv[2] || path.join(__dirname, '..', 'build', 'shots'));
const PAGES = [['index', '/'], ['cdp1861', '/cdp1861/'], ['cdp1864', '/cdp1864/'], ['cdp1869-vis', '/cdp1869-vis/'], ['tms9918', '/tms9918/'], ['cosmac-vdp', '/cosmac-vdp/'], ['cosmac-vdp-q', '/cosmac-vdp-q/']];
const SIZES = [['desktop', 1280, 900], ['phone', 390, 844]];
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml' };

const server = http.createServer((req, res) => {
  let f = path.join(DIST, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(DIST)) { res.writeHead(403); return res.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const base = `http://localhost:${server.address().port}`;
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  let problems = 0;
  for (const [name, url] of PAGES) for (const [size, w, h] of SIZES) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errs = [];
    page.on('pageerror', e => errs.push(String(e)));
    page.on('console', m => { if (m.type() === 'error' && !/fonts\.(googleapis|gstatic)/.test(m.text())) errs.push(m.text()); });
    await page.goto(base + url);
    await page.waitForTimeout(name === 'index' ? 500 : 4000);     // let the unit power on and draw
    const file = path.join(OUT, `${name}-${size}.png`);
    await page.screenshot({ path: file });
    const over = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    if (errs.length || over) problems++;
    console.log(`${errs.length || over ? 'FAIL' : 'ok  '} ${path.relative(process.cwd(), file)}`
      + (over ? '  (page scrolls sideways)' : '') + errs.map(e => '\n     ' + e).join(''));
    await page.close();
  }
  await browser.close(); server.close();
  process.exit(problems ? 1 : 0);
})().catch(e => { console.error(e); server.close(); process.exit(1); });
