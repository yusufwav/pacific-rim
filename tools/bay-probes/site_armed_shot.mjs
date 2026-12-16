import puppeteer from 'puppeteer-core';
/* Clean armed-state screenshot: acts inside the window before the site's
 * ~17 s auto-scan timer fires (intro scan ends ~5 s after ready). */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/site-v3-armed.png';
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
const ang = await page.evaluate(() => {
  const m = window.__app.mech;
  const gun = m.root.getObjectByName('Bay_Gun01');
  const before = gun ? gun.getWorldPosition(new window.__app.THREE.Vector3()).toArray() : null;
  window.__app.setRain(false);
  window.__app.setCamera([-31, 64, 90], [-2, 62, 0]);
  window.__app.toggleBay();
  return { before, label: document.querySelector('#bay-label')?.textContent };
});
await new Promise((r) => setTimeout(r, 3400));
const after = await page.evaluate(() => {
  const m = window.__app.mech;
  const gun = m.root.getObjectByName('Bay_Gun01');
  gun.updateWorldMatrix(true, false);
  return {
    gunPos: gun.getWorldPosition(new window.__app.THREE.Vector3()).toArray().map((v) => +v.toFixed(2)),
    label: document.querySelector('#bay-label')?.textContent,
    openTime: +m.bayOpenAction.time.toFixed(2), running: m.bayOpenAction.isRunning(),
  };
});
console.log('before', JSON.stringify(ang), 'after', JSON.stringify(after));
await page.screenshot({ path: OUT });
console.log('shot', OUT);
await browser.close();
