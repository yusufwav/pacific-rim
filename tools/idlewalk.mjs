import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/walk';
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: [
    '--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=1440,900',
  ],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message.slice(0, 200)));
page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 200)); });

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
// the intro auto-start scan (2.4 s after ready) would fade the idle to bind
// and paint the wireframe; let it finish before freezing the clip
await new Promise((r) => setTimeout(r, 8000));
await page.evaluate(() => {
  window.__app.setRain(false);
  document.querySelector('.hud')?.style.setProperty('display', 'none');
  window.__app.mech.mixer.timeScale = 0;
});

const info = await page.evaluate(() => {
  const m = window.__app.mech;
  return {
    hasMixer: !!m.mixer,
    clip: m.idleAction?.getClip()?.name,
    duration: m.idleAction?.getClip()?.duration,
    tracks: m.idleAction?.getClip()?.tracks?.length,
  };
});
console.log('info', JSON.stringify(info));

const views = [
  { name: 'front', pos: [0, 38, 165], target: [0, 38, 0] },
  { name: 'threeq', pos: [95, 42, 95], target: [0, 34, 0] },
  { name: 'feet', pos: [26, 14, 48], target: [0, 10, 0] },
  { name: 'head', pos: [0, 69, 30], target: [0, 68, 0] },
  { name: 'side', pos: [175, 38, 0], target: [0, 38, 0] },
  { name: 'sidelit', pos: [-175, 38, 0], target: [0, 38, 0] },
];
const times = {
  front: [0, 1.8, 5.5, 11.8],
  threeq: [0, 1.8, 5.5, 11.8],
  feet: [0, 1.8, 11.8],
  head: [0, 5.5],
  side: [0, 1.8, 3.1, 5.5, 13.1],
  sidelit: [0, 1.8, 3.1, 5.5, 13.1],
};

for (const v of views) {
  await page.evaluate((c) => window.__app.setCamera(c.pos, c.target), v);
  await new Promise((r) => setTimeout(r, 1500));
  for (const t of times[v.name]) {
    await page.evaluate((tt) => {
      const m = window.__app.mech;
      // setTime() advances through update(), which timeScale scales
      m.mixer.timeScale = 1;
      m.mixer.setTime(tt);
      m.mixer.timeScale = 0;
      return m.idleAction.time;
    }, t);
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))));
    const file = `${outDir}/${v.name}-${String(t).replace('.', '_')}.png`;
    await page.screenshot({ path: file });
    console.log('shot', file);
  }
}

console.log('errors', errors.slice(0, 10));
await browser.close();
