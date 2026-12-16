import puppeteer from 'puppeteer-core';
/* Preview-build check: real button clicks on the built site (dist). */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => { errors.push(e.message.slice(0, 200)); console.log('pageerror', e.message.slice(0, 200)); });
page.on('console', (m) => { if (m.type() === 'error') { errors.push(m.text().slice(0, 200)); console.log('console-error', m.text().slice(0, 200)); } });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000)); // intro scan done, bay button enabled
const state = () => page.evaluate(() => {
  const m = window.__app.mech;
  const btn = document.querySelector('#bay-btn');
  const gun = m.root.getObjectByName('Bay_Gun01');
  return {
    btnDisabled: btn?.disabled, label: document.querySelector('#bay-label')?.textContent,
    hasBay: !!(m.bayOpenAction && m.bayCloseAction),
    bayTracks: m.bayOpenAction?.getClip()?.tracks.length,
    openTime: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    running: m.bayOpenAction?.isRunning(),
    gunPos: gun ? gun.getWorldPosition(new window.__app.THREE.Vector3()).toArray().map((v) => +v.toFixed(2)) : null,
  };
});
console.log('initial', JSON.stringify(await state()));
await page.screenshot({ path: `${OUT}/site-preview-closed.png` });
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3400));
console.log('after-open-click', JSON.stringify(await state()));
await page.screenshot({ path: `${OUT}/site-preview-armed.png` });
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3600));
console.log('after-close-click', JSON.stringify(await state()));
await page.screenshot({ path: `${OUT}/site-preview-closed2.png` });
console.log('errors', errors.slice(0, 6));
await browser.close();
