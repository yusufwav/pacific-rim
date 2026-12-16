import puppeteer from 'puppeteer-core';
/* Idle + bay layering check: Idle must keep running (head look-around) while
 * BayOpen is armed, and the additive 10 deg lift must not replace it. */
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
  const head = m.headBone;
  const q = head.getWorldQuaternion(new THREE.Quaternion());
  return {
    time: +performance.now().toFixed(0),
    idleTime: m.idleAction ? +m.idleAction.time.toFixed(2) : null,
    idleRunning: m.idleAction ? m.idleAction.isRunning() : null,
    idleWeight: m.idleAction ? +m.idleAction.getEffectiveWeight().toFixed(2) : null,
    bayTime: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    bayRunning: m.bayOpenAction ? m.bayOpenAction.isRunning() : null,
    bayWeight: m.bayOpenAction ? +m.bayOpenAction.getEffectiveWeight().toFixed(2) : null,
    headLocal: head.quaternion.toArray().map((v) => +v.toFixed(4)),
    headWorld: q.toArray().map((v) => +v.toFixed(4)),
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
await new Promise((r) => setTimeout(r, 2500));
const c2 = await sample('closed-5');
console.log('idle closed head move deg', angle(c0.headWorld, c1.headWorld), angle(c0.headWorld, c2.headWorld));

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3300));
const a0 = await sample('armed-0');
await new Promise((r) => setTimeout(r, 2500));
const a1 = await sample('armed-2.5');
await new Promise((r) => setTimeout(r, 2500));
const a2 = await sample('armed-5');
await new Promise((r) => setTimeout(r, 2500));
const a3 = await sample('armed-7.5');
console.log('idle armed head move deg', angle(a0.headWorld, a1.headWorld), angle(a0.headWorld, a2.headWorld), angle(a0.headWorld, a3.headWorld));
console.log('bay stays armed', a3.bayTime, a3.bayRunning, a3.bayWeight);

await page.evaluate(() => window.__app.setCamera([34, 66, 62], [0, 63, 0]));
await new Promise((r) => setTimeout(r, 600));
await page.screenshot({ path: `${OUT}/idle-layered-head-a.png` });
await new Promise((r) => setTimeout(r, 3000));
await page.screenshot({ path: `${OUT}/idle-layered-head-b.png` });
console.log('errors', errors.slice(0, 5));
await browser.close();
