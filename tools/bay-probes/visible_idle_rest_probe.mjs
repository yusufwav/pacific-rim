import puppeteer from 'puppeteer-core';
/* Rest-state Idle visibility: sample the visible head mesh for a full Idle
 * loop, then isolate the bay servo contribution while armed. */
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
  const find = (n) => m.root.getObjectByName(n);
  const q = (o) => o.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4));
  const mesh = find('Head 1') || find('Head_1');
  const deform = find('DEF-spine006') || find('DEF-spine.006');
  const control = find('head');
  return {
    t: m.idleAction ? +m.idleAction.time.toFixed(2) : null,
    t0: +performance.now().toFixed(0),
    mesh: q(mesh), deform: q(deform), control: q(control),
    servo: +(2 * Math.acos(Math.min(1, Math.abs((find('HeadLiftServo')?.quaternion.w ?? 1)))) * 180 / Math.PI).toFixed(2),
    deformServo: +(2 * Math.acos(Math.min(1, Math.abs((find('HeadDeformLiftServo')?.quaternion.w ?? 1)))) * 180 / Math.PI).toFixed(2),
  };
});
const angle = (a, b) => {
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};

const base = await snap();
const rows = [];
for (let i = 0; i < 21; i++) {
  const s = await snap();
  rows.push(s);
  console.log(`t=${s.t.toString().padStart(5)} meshMove=${angle(base.mesh, s.mesh).toString().padStart(5)} controlMove=${angle(base.control, s.control).toString().padStart(5)} servo=${s.servo}/${s.deformServo}`);
  await new Promise((r) => setTimeout(r, 1000));
}
const last = rows.at(-1);
const maxMesh = Math.max(...rows.map((r) => angle(base.mesh, r.mesh)));
const maxControl = Math.max(...rows.map((r) => angle(base.control, r.control)));
console.log('REST max mesh move', maxMesh, 'control', maxControl);

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3500));
const withLift = await snap();
const noLift = await page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.setHeadLift(0);
  m.root.updateMatrixWorld(true);
  const find = (n) => m.root.getObjectByName(n);
  const mesh = find('Head 1') || find('Head_1');
  const control = find('head');
  return {
    mesh: mesh.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4)),
    control: control.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4)),
    meshPos: mesh.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(3)),
  };
});
const withLiftNoServo = await page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.setHeadLift(1);
  m.root.updateMatrixWorld(true);
  const find = (n) => m.root.getObjectByName(n);
  const mesh = find('Head 1') || find('Head_1');
  const control = find('head');
  return {
    mesh: mesh.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4)),
    control: control.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4)),
    meshPos: mesh.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(3)),
  };
});
console.log('ISOLATED servo mesh delta', angle(noLift.mesh, withLiftNoServo.mesh), 'control delta', angle(noLift.control, withLiftNoServo.control));
console.log('withLift stored', withLift.servo, withLift.deformServo, 'errors', errors.slice(0, 5));
await browser.close();
