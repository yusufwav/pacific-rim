import puppeteer from 'puppeteer-core';
/* Diagnose live squat orientation: spine/head pitch (deg from vertical,
 * + = tilting forward) closed vs armed, front-camera shots. */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000));

const angles = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const byName = (want) => {
    let hit = null;
    m.root.traverse((o) => {
      if (hit) return;
      if ((o.name || '').replace(/\./g, '') === want) hit = o;
    });
    return hit;
  };
  const tilt = (want) => {
    const o = byName(want);
    if (!o) return null;
    const q = o.getWorldQuaternion(new THREE.Quaternion());
    const up = new THREE.Vector3(0, 1, 0).applyQuaternion(q);
    return {
      up: up.toArray().map((v) => +v.toFixed(3)),
      pitchFwdDeg: +((Math.atan2(up.z, up.y) * 180) / Math.PI).toFixed(1),
      rollDeg: +((Math.atan2(up.x, up.y) * 180) / Math.PI).toFixed(1),
    };
  };
  return {
    spine003: tilt('DEF-spine003'),
    chest: tilt('chest'),
    neck: tilt('neck'),
    head: tilt('head'),
    gun01: tilt('Bay_Gun01'),
  };
});
console.log('closed', JSON.stringify(await angles()));
await page.evaluate(() => {
  window.__app.setCamera([0, 50, 165], [0, 47, 0]);
});
await new Promise((r) => setTimeout(r, 1200));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/v4-live-front-closed.png' });
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3500));
console.log('armed ', JSON.stringify(await angles()));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/v4-live-front-armed.png' });
await browser.close();
