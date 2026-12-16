import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';
fs.mkdirSync(outDir, { recursive: true });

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
    '--window-size=390,844',
  ],
});

const page = await browser.newPage();
await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 1600));

const cases = [
  { name: 'mob-a', orbit: 37, dist: 125, ty: 55 },
  { name: 'mob-b', orbit: 37, dist: 140, ty: 55 },
  { name: 'mob-c', orbit: 30, dist: 130, ty: 52 },
  { name: 'mob-d', orbit: 45, dist: 130, ty: 58 },
];

for (const c of cases) {
  const a = (c.orbit * Math.PI) / 180;
  const cos = Math.cos(a);
  const sin = Math.sin(a);
  const pos = [c.dist * sin, c.ty - 14, c.dist * cos];
  await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, [0, c.ty, 0]);
  await new Promise((r) => setTimeout(r, 600));
  await page.screenshot({ path: `${outDir}/${c.name}.png` });
  console.log('shot', c.name);
}

await browser.close();
