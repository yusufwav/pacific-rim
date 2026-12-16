import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--window-size=900,1100'],
});

const page = await browser.newPage();
await page.setViewport({ width: 900, height: 1100, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });

await page.evaluate(() => {
  window.__app.setCamera([0, 38, 165], [0, 38, 0]);
  window.__app.setRain(false);
});

async function shot(name, fn) {
  if (fn) await page.evaluate(fn);
  await new Promise((r) => setTimeout(r, 700));
  await page.screenshot({ path: `${outDir}/${name}.png` });
  console.log('shot', name);
}

await shot('d-all');
await shot('d-nomech', () => window.__app.hide('striker'));
await shot('d-nomech-nopool', () => {
  window.__app.hide('pool');
  window.__app.hide('sheen');
  window.__app.hide('floor');
});
await shot('d-mech-nopool', () => {
  window.__app.hide('striker', true);
  window.__app.hide('pool');
  window.__app.hide('sheen');
});

await browser.close();
