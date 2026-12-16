import puppeteer from 'puppeteer-core';
/* Idle + bay layering, servo build: the Idle head track must keep moving while
 * the bay is armed, the lift servo must stay fixed at 10 deg, and nothing may
 * drift over a long armed hold. */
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
  const servo = m.headBone.parent;
  const servoAngle = 2 * Math.acos(Math.min(1, Math.abs(servo.quaternion.w))) * 180 / Math.PI;
  return {
    idleTime: m.idleAction ? +m.idleAction.time.toFixed(2) : null,
    idleRunning: m.idleAction ? m.idleAction.isRunning() : null,
    idleWeight: m.idleAction ? +m.idleAction.getEffectiveWeight().toFixed(2) : null,
    bayTime: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    bayRunning: m.bayOpenAction ? m.bayOpenAction.isRunning() : null,
    servoName: servo.name,
    servoAngle: +servoAngle.toFixed(2),
    headLocal: m.headBone.quaternion.toArray().map((v) => +v.toFixed(4)),
    headWorld: m.headBone.getWorldQuaternion(new THREE.Quaternion()).toArray().map((v) => +v.toFixed(4)),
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
console.log('closed head move deg', angle(c0.headWorld, c1.headWorld), 'servo', c0.servoAngle, c1.servoAngle);

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3300));
const armed = [];
for (let i = 0; i < 11; i++) {
  armed.push(await sample(`armed-${(i * 1).toFixed(0)}s`));
  if (i < 10) await new Promise((r) => setTimeout(r, 1000));
}
console.log('armed servo angles', armed.map((s) => s.servoAngle).join(','));
const headBase = armed[0];
console.log('armed head moves vs 0s', armed.slice(1).map((s) => angle(headBase.headWorld, s.headWorld)).join(','));
console.log('armed local steps', armed.slice(1).map((s, i) => angle(armed[i].headLocal, s.headLocal)).join(','));
console.log('idle still running', armed.every((s) => s.idleRunning), 'bay held', armed.every((s) => s.bayTime === armed[0].bayTime));

await page.evaluate(() => window.__app.setCamera([34, 66, 62], [0, 63, 0]));
await new Promise((r) => setTimeout(r, 600));
await page.screenshot({ path: `${OUT}/idle-layered-servo-head-a.png` });
await new Promise((r) => setTimeout(r, 3000));
await page.screenshot({ path: `${OUT}/idle-layered-servo-head-b.png` });

await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3600));
const closed2 = await sample('closed-again');
console.log('closed servo', closed2.servoAngle, 'gun back', closed2.bayTime);
console.log('errors', errors.slice(0, 5));
await browser.close();
