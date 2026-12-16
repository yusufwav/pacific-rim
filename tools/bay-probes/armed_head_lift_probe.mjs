import puppeteer from 'puppeteer-core';
/* Armed head audit at a pinned Idle phase:
 * - lift servo deltas on the visible mesh and the control
 * - Idle look-around still present while the bay is open
 * - both head chains stay aligned */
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

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3500));

const result = await page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  const find = (n) => m.root.getObjectByName(n);
  const mesh = find('Head 1') || find('Head_1');
  const deform = find('DEF-spine006') || find('DEF-spine.006');
  const control = find('head');
  const q = (o) => o.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(5));
  const p = (o) => o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(3));
  const pin = (t) => {
    m.idleAction.time = t;
    m.idleAction.weight = 1;
    m.mixer.update(0);
    m.root.updateMatrixWorld(true);
  };
  pin(9);
  m.setHeadLift(0);
  m.root.updateMatrixWorld(true);
  const off = { mesh: q(mesh), control: q(control), meshP: p(mesh) };
  m.setHeadLift(1);
  m.root.updateMatrixWorld(true);
  const on = { mesh: q(mesh), control: q(control), meshP: p(mesh) };
  const look = [];
  for (const t of [0, 3, 9, 15, 19]) {
    pin(t);
    m.setHeadLift(1);
    m.root.updateMatrixWorld(true);
    look.push({ t, mesh: q(mesh), control: q(control), deform: q(deform) });
  }
  return { off, on, look };
});
const angle = (a, b) => {
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};
console.log('servo off->on: mesh', angle(result.off.mesh, result.on.mesh), 'control', angle(result.off.control, result.on.control));
console.log('mesh pos off', result.off.meshP, 'on', result.on.meshP);
const base = result.look[0];
console.log('armed Idle look-around (mesh):', result.look.map((r) => `${r.t}s=${angle(base.mesh, r.mesh)}`).join(', '));
console.log('armed control-vs-mesh:', result.look.map((r) => `${r.t}s=${angle(r.control, r.mesh)}`).join(', '));
console.log('errors', errors.slice(0, 5));

await page.evaluate(() => window.__app.setCamera([30, 68, 46], [0, 64, 0]));
await new Promise((r) => setTimeout(r, 400));
await page.screenshot({ path: `${OUT}/head-lift-visible.png` });
await browser.close();
