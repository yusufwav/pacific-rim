import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=900,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 900, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 200)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await page.evaluate(() => {
  window.__app.setCamera([0, 69, 30], [0, 68, 0]);
  window.__app.setRain(false);
});
const info = await page.evaluate(() => ({
  hasMixer: !!window.__app.mech?.mixer,
  hasIdle: !!window.__app.mech?.idleAction,
  clip: window.__app.mech?.idleAction?.getClip()?.name || null,
  stats: window.__app.stats(),
}));
console.log('info', JSON.stringify(info));
await new Promise((r) => setTimeout(r, 1500));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/idle-a.png' });
await new Promise((r) => setTimeout(r, 4000));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/idle-b.png' });
console.log('errors', errors.slice(0, 5));
await browser.close();
