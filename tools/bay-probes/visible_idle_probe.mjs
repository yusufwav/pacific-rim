import puppeteer from 'puppeteer-core';
/* Does the visible head actually move with Idle, at rest and while armed?
 * Samples the Head 1 mesh / DEF-spine.006 world transform, not just the
 * invisible `head` control, plus both lift servos. */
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
await new Promise((r) => setTimeout(r, 9000));

const snap = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const find = (n) => m.root.getObjectByName(n);
  const headMesh = find('Head 1') || find('Head_1');
  const headDeform = find('DEF-spine006') || find('DEF-spine.006');
  const worldQ = (o) => o.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4));
  const worldP = (o) => o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(3));
  const servo = find('HeadLiftServo');
  const deformServo = find('HeadDeformLiftServo');
  const servoAngle = (s) => (s ? +(2 * Math.acos(Math.min(1, Math.abs(s.quaternion.w))) * 180 / Math.PI).toFixed(2) : null);
  return {
    idleTime: m.idleAction ? +m.idleAction.time.toFixed(2) : null,
    idleRunning: m.idleAction ? m.idleAction.isRunning() : null,
    idleWeight: m.idleAction ? +m.idleAction.getEffectiveWeight().toFixed(2) : null,
    bayTime: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    bayWeight: m.bayOpenAction ? +m.bayOpenAction.getEffectiveWeight().toFixed(2) : null,
    headControlQ: worldQ(find('head')),
    headControlP: worldP(find('head')),
    headDeformQ: worldQ(headDeform),
    headDeformP: worldP(headDeform),
    headMeshQ: worldQ(headMesh),
    headMeshP: worldP(headMesh),
    servoAngle: servoAngle(servo),
    deformServoAngle: servoAngle(deformServo),
  };
});
const angle = (a, b) => {
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};
const sample = async (label) => {
  const s = await snap();
  console.log(label, JSON.stringify(s));
  return s;
};

const c0 = await sample('closed-0');
await new Promise((r) => setTimeout(r, 2500));
const c1 = await sample('closed-2.5');
console.log('visible idle move deg', angle(c0.headMeshQ, c1.headMeshQ), 'control', angle(c0.headControlQ, c1.headControlQ), 'servos', c0.servoAngle, c1.servoAngle);

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3300));
const armed = [];
for (let i = 0; i < 11; i++) {
  armed.push(await sample(`armed-${i}s`));
  if (i < 10) await new Promise((r) => setTimeout(r, 1000));
}
console.log('armed servos', armed.map((s) => `${s.servoAngle}/${s.deformServoAngle}`).join(','));
console.log('armed visible head moves vs 0s', armed.slice(1).map((s) => angle(armed[0].headMeshQ, s.headMeshQ)).join(','));
console.log('armed visible head steps', armed.slice(1).map((s, i) => angle(armed[i].headMeshQ, s.headMeshQ)).join(','));
console.log('armed control-vs-mesh angle', armed.map((s) => angle(s.headControlQ, s.headMeshQ)).join(','));
console.log('armed lift vs closed (mesh)', angle(c1.headMeshQ, armed[0].headMeshQ), 'control', angle(c1.headControlQ, armed[0].headControlQ));
console.log('idle still running', armed.every((s) => s.idleRunning), 'bay held', armed.every((s) => s.bayTime === armed[0].bayTime));

await page.evaluate(() => window.__app.setCamera([34, 66, 62], [0, 63, 0]));
await new Promise((r) => setTimeout(r, 600));
await page.screenshot({ path: `${OUT}/visible-idle-armed-a.png` });
await new Promise((r) => setTimeout(r, 3000));
await page.screenshot({ path: `${OUT}/visible-idle-armed-b.png` });

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3600));
const closed2 = await sample('closed-again');
console.log('closed servos', closed2.servoAngle, closed2.deformServoAngle, 'visible head vs first', angle(closed2.headMeshQ, c1.headMeshQ));
console.log('errors', errors.slice(0, 5));
await browser.close();
