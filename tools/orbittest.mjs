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

// restore the original mech pose for these tests
await page.evaluate(() => window.__app.setYaw(-0.33));

// orbit the hero camera + target around the mech centre (0, 62, 0)
const M = [0, 62, 0];
const T = [-14, 62, 0];
const C = [-18, 48, 80];

function rot(p, a) {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return [
    M[0] + (p[0] - M[0]) * c + (p[2] - M[2]) * s,
    p[1],
    M[2] - (p[0] - M[0]) * s + (p[2] - M[2]) * c,
  ];
}

for (const deg of [25, 33, 40, 48]) {
  const a = (deg * Math.PI) / 180;
  await page.evaluate(
    (pos, target) => window.__app.setCamera(pos, target),
    rot(C, a),
    rot(T, a)
  );
  await new Promise((r) => setTimeout(r, 650));
  const name = `orbit-${deg}`;
  await page.screenshot({ path: `${outDir}/${name}.png` });
  console.log('shot', name);
}

await browser.close();
