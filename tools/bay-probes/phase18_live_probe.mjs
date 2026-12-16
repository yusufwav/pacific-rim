import puppeteer from 'puppeteer-core';
/* Phase 18 live check:
 * - beams/glows parented to the animated bones
 * - all six point lights move between closed and armed
 * - head servo offset is 10 deg up (visor light rises relative to the head)
 * - Bay_Gun00 local rotation changes by 31 deg
 * - screenshots front/side/back/3-4/low/head
 */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay';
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
await new Promise((r) => setTimeout(r, 6000)); // let the initial scan finish

const snap = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const pos = (o) => o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2));
  const gun = m.root.getObjectByName('Bay_Gun00');
  return {
    bayT: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    lightsParent: app.beams.lights.map((l) => l.parent?.name ?? null),
    glowsParent: app.beams.glows.map((l) => l.parent?.name ?? null),
    lightPos: app.beams.lights.map(pos),
    glowPos: app.beams.glows.map(pos),
    gunQuat: gun ? gun.quaternion.toArray().map((v) => +v.toFixed(4)) : null,
    headWorld: m.headBone ? pos(m.headBone) : null,
  };
});

const closed = await snap();
console.log('closed', JSON.stringify(closed));
await page.evaluate(() => window.__app.setCamera([0, 50, 165], [0, 46, 0]));
await new Promise((r) => setTimeout(r, 500));
await page.screenshot({ path: `${OUT}/v7-live-closed-front.png` });

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3400));
const armed = await snap();
console.log('armed ', JSON.stringify(armed));

const check = await page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const head = m.headBone;
  const qOff = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), THREE.MathUtils.degToRad(-10));
  const qLocal = head.quaternion.clone();
  const qLiftWorld = head.getWorldQuaternion(new THREE.Quaternion());
  const visor = app.beams.glows[2];
  const hp = head.getWorldPosition(new THREE.Vector3());
  const vLift = visor.getWorldPosition(new THREE.Vector3());
  // undo the servo offset synchronously
  head.quaternion.copy(qLocal).premultiply(qOff.clone().invert());
  head.updateWorldMatrix(true, false);
  const qBaseWorld = head.getWorldQuaternion(new THREE.Quaternion());
  const vBase = visor.getWorldPosition(new THREE.Vector3());
  const headAngle = qBaseWorld.angleTo(qLiftWorld) * 180 / Math.PI;
  const visorRise = vLift.y - vBase.y;
  // restore the offset
  head.quaternion.copy(qLocal);
  head.updateWorldMatrix(true, false);

  const gun = m.root.getObjectByName('Bay_Gun00');
  const closedQ = gun ? gun.quaternion.clone() : null;
  return {
    headLiftDeg: +headAngle.toFixed(2),
    visorRise: +visorRise.toFixed(3),
    headPos: hp.toArray().map((v) => +v.toFixed(2)),
    visorLift: vLift.toArray().map((v) => +v.toFixed(2)),
    visorBase: vBase.toArray().map((v) => +v.toFixed(2)),
    headLocal: head.quaternion.toArray().map((v) => +v.toFixed(4)),
    gunLocal: gun ? gun.quaternion.toArray().map((v) => +v.toFixed(4)) : null,
    gunNodeAngle: gun && closedQ ? null : null,
  };
});
console.log('check ', JSON.stringify(check));
// gun rotation delta between closed snapshot and armed (local quats)
if (closed.gunQuat && armed.gunQuat) {
  const dot = Math.abs(closed.gunQuat.reduce((s, v, i) => s + v * armed.gunQuat[i], 0));
  console.log('gunLocalAngleDeg', (2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2));
}

const cam = async (pos, target) => {
  await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, target);
  await new Promise((r) => setTimeout(r, 700));
};
const shot = async (name) => { await page.screenshot({ path: `${OUT}/${name}` }); console.log('shot', name); };
await cam([0, 50, 165], [0, 46, 0]); await shot('v7-live-front-armed.png');
await cam([150, 50, 0], [0, 46, 0]); await shot('v7-live-side-armed.png');
await cam([0, 50, -165], [0, 46, 0]); await shot('v7-live-back-armed.png');
await cam([110, 60, 120], [0, 46, 0]); await shot('v7-live-34-armed.png');
await cam([0, 12, 150], [0, 50, 0]); await shot('v7-live-low-armed.png');
await cam([35, 62, 60], [0, 60, 0]); await shot('v7-live-head-armed.png');
console.log('errors', errors.slice(0, 5));
await browser.close();
