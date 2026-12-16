import puppeteer from 'puppeteer-core';
/* Phase 18 close/scan reset check:
 * open -> close -> open -> RUN DEEP SCAN; gun local rotation and light
 * positions must return to the closed baseline, no errors.
 */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => { errors.push(e.message.slice(0, 160)); console.log('pageerror', e.message.slice(0, 160)); });
page.on('console', (m) => { if (m.type() === 'error') { errors.push(m.text().slice(0, 160)); console.log('console-error', m.text().slice(0, 160)); } });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 6000));

const snap = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const gun = m.root.getObjectByName('Bay_Gun00');
  const gun3 = m.root.getObjectByName('Bay_Gun03');
  const head = m.headBone;
  const visor = app.beams.glows[2];
  const hp = head.getWorldPosition(new THREE.Vector3());
  const vp = visor.getWorldPosition(new THREE.Vector3());
  return {
    gun: gun ? gun.quaternion.toArray().map((v) => +v.toFixed(4)) : null,
    gun3: gun3 ? gun3.quaternion.toArray().map((v) => +v.toFixed(4)) : null,
    headQuat: head ? head.quaternion.toArray().map((v) => +v.toFixed(4)) : null,
    visorOffsetY: +(vp.y - hp.y).toFixed(3),
    lightPos: app.beams.lights.map((l) => l.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2))),
    glowPos: app.beams.glows.map((l) => l.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2))),
  };
});
const angle = (a, b) => {
  if (!a || !b) return null;
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};
const dist = (a, b) => Math.sqrt(a.reduce((s, v, i) => s + (v - b[i]) ** 2, 0));

const closed = await snap();
console.log('closed', JSON.stringify(closed));
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3200));
const armed = await snap();
console.log('armed ', JSON.stringify(armed));
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3300));
const closed2 = await snap();
console.log('closed2', JSON.stringify(closed2));
console.log('gun closed->armed deg', angle(closed.gun, armed.gun));
console.log('gun closed->closed2 deg', angle(closed.gun, closed2.gun));
console.log('gun3 closed->armed deg', angle(closed.gun3, armed.gun3));
console.log('gun3 closed->closed2 deg', angle(closed.gun3, closed2.gun3));
console.log('light drift closed->closed2', closed.lightPos.map((p, i) => +dist(p, closed2.lightPos[i]).toFixed(2)));
console.log('glow drift closed->closed2', closed.glowPos.map((p, i) => +dist(p, closed2.glowPos[i]).toFixed(2)));

// scan force-close
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3200));
await page.click('#scan-btn');
await new Promise((r) => setTimeout(r, 7000));
const scanned = await snap();
console.log('scanned', JSON.stringify(scanned));
console.log('gun closed->scanned deg', angle(closed.gun, scanned.gun));
console.log('light drift closed->scanned', closed.lightPos.map((p, i) => +dist(p, scanned.lightPos[i]).toFixed(2)));
console.log('errors', errors.slice(0, 5));
await browser.close();
