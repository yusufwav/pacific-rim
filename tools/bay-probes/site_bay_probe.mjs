import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* Phase 6 site verification for the missile bay:
 * - bay actions present + filtered tracks (Bay_Door.* only)
 * - button state/label through open -> close -> open -> scan-force-close
 * - screenshots: mid-open, open, closed, during-scan, after-scan
 * Writes to tools/shots/bay/site-*.png. Dev server must be on :5173. */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay';
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=1000,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1000, height: 900, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 200)));
page.on('console', (m) => {
  if (m.type() === 'error' || m.type() === 'warning') {
    errors.push(m.type() + ': ' + m.text().slice(0, 240));
    console.log('console>', m.type(), m.text().slice(0, 240));
  }
});
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000)); // intro scan finishes, idle weight back to 1

const state = () => page.evaluate(() => {
  const m = window.__app.mech;
  const btn = document.querySelector('#bay-btn');
  const label = document.querySelector('#bay-label');
  const clipInfo = (a) => a ? {
    name: a.getClip().name, duration: +a.getClip().duration.toFixed(2),
    tracks: a.getClip().tracks.map((t) => t.name),
    time: +a.time.toFixed(2), running: a.isRunning(), weight: +a.weight.toFixed(2),
  } : null;
  return {
    btnDisabled: btn?.disabled, label: label?.textContent,
    open: clipInfo(m.bayOpenAction), close: clipInfo(m.bayCloseAction),
    idleTracks: m.idleAction?.getClip()?.tracks.length,
  };
});
console.log('initial', JSON.stringify(await state(), null, 1));

await page.evaluate(() => window.__app.setRain(false));
await page.evaluate(() => window.__app.setCamera([-31, 64, 90], [-2, 62, 0]));
await new Promise((r) => setTimeout(r, 600));

// scan force-close FIRST (before the site's ~17 s auto-scan can interfere):
// open the bay, then start a scan and watch it drive the bay shut.
await page.evaluate(() => window.__app.toggleBay());
await new Promise((r) => setTimeout(r, 3400));
console.log('pre-scan-open', JSON.stringify(await state()));
await page.evaluate(() => window.__app.startScan());
await new Promise((r) => setTimeout(r, 1200));
await page.screenshot({ path: `${OUT}/site-bay-scan.png` });
console.log('during-scan', JSON.stringify(await state()));
await new Promise((r) => setTimeout(r, 2400));
await page.screenshot({ path: `${OUT}/site-bay-after-scan.png` });
console.log('after-scan', JSON.stringify(await state()));

// open/close cycle (real-time)
await page.evaluate(() => window.__app.toggleBay());
await new Promise((r) => setTimeout(r, 900));
await page.screenshot({ path: `${OUT}/site-bay-mid.png` });
console.log('mid-open', JSON.stringify(await state()));
await new Promise((r) => setTimeout(r, 2200));
await page.screenshot({ path: `${OUT}/site-bay-open.png` });
console.log('open-done', JSON.stringify(await state()));

// close
await page.evaluate(() => window.__app.toggleBay());
await new Promise((r) => setTimeout(r, 3600));
await page.screenshot({ path: `${OUT}/site-bay-closed.png` });
console.log('close-done', JSON.stringify(await state()));

console.log('errors', errors.slice(0, 6));
await browser.close();
