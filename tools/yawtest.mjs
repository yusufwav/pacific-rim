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
    '--window-size=1440,900',
  ],
});

const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 1600));

const BASE = -0.33;
for (const deg of [40, 55, 70, 90, -70]) {
  await page.evaluate((y) => window.__app.setYaw(y), BASE + (deg * Math.PI) / 180);
  await new Promise((r) => setTimeout(r, 650));
  const name = `yaw-${deg < 0 ? 'm' : ''}${Math.abs(deg)}`;
  await page.screenshot({ path: `${outDir}/${name}.png` });
  console.log('shot', name);
}

await browser.close();
