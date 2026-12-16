import puppeteer from 'puppeteer-core';
/* Sweep the Idle clip directly (mixer.setTime) and measure the visible head
 * mesh vs the head control. Proves the visible DEF chain is animated. */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 160)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 3000));

const result = await page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  const find = (n) => m.root.getObjectByName(n);
  const mesh = find('Head 1') || find('Head_1');
  const deform = find('DEF-spine006') || find('DEF-spine.006');
  const control = find('head');
  const q = (o) => o.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4));
  const rows = [];
  for (let t = 0; t <= 20; t += 1) {
    m.idleAction.weight = 1;
    m.mixer.setTime(t);
    m.idleAction.weight = 1;
    m.root.updateMatrixWorld(true);
    rows.push({ t, mesh: q(mesh), deform: q(deform), control: q(control) });
  }
  return { idleDuration: m.idleAction.getClip().duration, rows };
});
const angle = (a, b) => {
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};
const b = result.rows[0];
for (const r of result.rows) {
  console.log(`t=${String(r.t).padStart(2)} mesh=${angle(b.mesh, r.mesh).toString().padStart(5)} deform=${angle(b.deform, r.deform).toString().padStart(5)} control=${angle(b.control, r.control).toString().padStart(5)}`);
}
console.log('max mesh', Math.max(...result.rows.map((r) => angle(b.mesh, r.mesh))), 'max control', Math.max(...result.rows.map((r) => angle(b.control, r.control))), 'duration', result.idleDuration);
console.log('errors', errors.slice(0, 3));
await browser.close();
