import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';
fs.mkdirSync(outDir, { recursive: true });

const only = process.argv[2] || 'desktop';

const targets = {
  desktop: { width: 1440, height: 900, scroll: 0 },
  scroll: { width: 1440, height: 900, scroll: 0.46 },
  scan: { width: 1440, height: 900, scroll: 0, scan: true },
  mobile: { width: 390, height: 844, scroll: 0 },
  front: {
    width: 900, height: 1100, scroll: 0,
    camera: { pos: [0, 38, 165], target: [0, 38, 0] },
    rain: false, wire: false,
  },
  head: {
    width: 900, height: 900, scroll: 0,
    camera: { pos: [0, 69, 30], target: [0, 68, 0] },
    rain: false,
  },
};

const target = targets[only];
if (!target) throw new Error('unknown target ' + only);

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: [
    '--enable-gpu',
    '--use-angle=d3d11',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--disable-dev-shm-usage',
    `--window-size=${target.width},${target.height}`,
  ],
});

const page = await browser.newPage();
await page.setViewport({ width: target.width, height: target.height, deviceScaleFactor: 1 });

const errors = [];
page.on('console', (m) => {
  if (m.type() === 'error' || m.type() === 'warning') errors.push(m.type() + ': ' + m.text());
});
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
page.on('requestfailed', (r) => errors.push('reqfail: ' + r.url()));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });

try {
  await page.waitForFunction('window.__ready === true', { timeout: 240000 });
} catch {
  console.log('TIMEOUT waiting for ready');
}

if (target.camera) await page.evaluate((c) => window.__app.setCamera(c.pos, c.target), target.camera);
if (target.rain === false) await page.evaluate(() => window.__app.setRain(false));
if (target.scan) await page.evaluate(() => window.__app.startScan());

await page.evaluate((s) => window.__app?.setScroll(s), target.scroll);
await new Promise((r) => setTimeout(r, target.scan ? 1000 : 1400));

const info = await page.evaluate(() => {
  const canvas = document.querySelector('#scene');
  const gl = canvas.getContext('webgl2');
  const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
  return {
    ...(window.__app.stats ? window.__app.stats() : {}),
    size: [canvas.width, canvas.height],
    renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'n/a',
    bodyHeight: document.body.scrollHeight,
  };
});

const file = `${outDir}/${only}.png`;
await page.screenshot({ path: file });
console.log(JSON.stringify(info, null, 1));
console.log('errors', errors.slice(0, 15));
console.log('shot', file);

await browser.close();
