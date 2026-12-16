import puppeteer from 'puppeteer-core';
/* Orbit check for the squat: waist chord must stay ~11.6 through the
 * transition, feet planted, and screenshots from 6 angles. */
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

const metrics = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const byName = (want) => {
    let hit = null;
    m.root.traverse((o) => { if (hit) return; if ((o.name || '').replace(/\./g, '') === want) hit = o; });
    return hit;
  };
  const pos = (want) => {
    const o = byName(want);
    return o ? o.getWorldPosition(new THREE.Vector3()) : null;
  };
  const pel = pos('DEF-pelvisL'), sp3 = pos('DEF-spine003');
  const head = byName('head');
  const fwd = head ? new THREE.Vector3(0, 0, -1).applyQuaternion(head.getWorldQuaternion(new THREE.Quaternion())) : null;
  return {
    waistChord: pel && sp3 ? +pel.distanceTo(sp3).toFixed(2) : null,
    foot: pos('DEF-footL')?.toArray().map((v) => +v.toFixed(2)),
    toe: pos('DEF-toeL')?.toArray().map((v) => +v.toFixed(2)),
    pelvis: pel?.toArray().map((v) => +v.toFixed(2)),
    headFwd: fwd?.toArray().map((v) => +v.toFixed(3)),
    bayT: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
  };
});
const cam = async (pos, target) => {
  await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, target);
  await new Promise((r) => setTimeout(r, 700));
};
const shot = async (name) => { await page.screenshot({ path: `${OUT}/${name}` }); console.log('shot', name); };

console.log('closed', JSON.stringify(await metrics()));
await cam([0, 50, 165], [0, 46, 0]);
await shot('v5-live-front-closed.png');
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 1300));
console.log('mid   ', JSON.stringify(await metrics()));
await shot('v5-live-front-mid.png');
await cam([150, 50, 0], [0, 46, 0]); await shot('v5-live-side-mid.png');
await new Promise((r) => setTimeout(r, 2500));
console.log('armed ', JSON.stringify(await metrics()));
await cam([0, 50, 165], [0, 46, 0]); await shot('v5-live-front-armed.png');
await cam([150, 50, 0], [0, 46, 0]); await shot('v5-live-side-armed.png');
await cam([0, 50, -165], [0, 46, 0]); await shot('v5-live-back-armed.png');
await cam([110, 60, 120], [0, 46, 0]); await shot('v5-live-34-armed.png');
await cam([0, 12, 150], [0, 50, 0]); await shot('v5-live-low-armed.png');
console.log('errors', errors.slice(0, 5));
await browser.close();
