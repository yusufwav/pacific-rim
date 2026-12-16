import puppeteer from 'puppeteer-core';
/* Closed-front + armed screenshots inside the pre-auto-scan safe window. */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=1000,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1000, height: 900, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000));
const info = await page.evaluate(() => {
  window.__app.setRain(false);
  window.__app.setCamera([-31, 64, 90], [-2, 62, 0]);
  return { label: document.querySelector('#bay-label')?.textContent };
});
console.log('closed-state', JSON.stringify(info));
await new Promise((r) => setTimeout(r, 600));
await page.screenshot({ path: `${OUT}/site-closed-front.png` });
await page.evaluate(() => window.__app.toggleBay());
await new Promise((r) => setTimeout(r, 3400));
const after = await page.evaluate(() => ({
  label: document.querySelector('#bay-label')?.textContent,
  running: window.__app.mech.bayOpenAction.isRunning(),
}));
console.log('armed-state', JSON.stringify(after));
await page.screenshot({ path: `${OUT}/site-armed2.png` });
console.log('shots done');
await browser.close();
