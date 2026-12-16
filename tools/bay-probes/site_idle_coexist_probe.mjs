import puppeteer from 'puppeteer-core';
/* Prove bay motion happens WHILE Idle keeps playing (disjoint tracks):
 * sample door-mesh centroid, gun bone, hand bone, idle time + head yaw. */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=900,700'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 700, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000)); // intro scan done; act before auto-scan (~19 s)

const sample = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  let doorMesh = null;
  m.root.traverse((o) => { if (!doorMesh && o.isMesh && o.name === 'Bay_Door.R') doorMesh = o; });
  const doorC = doorMesh ? new THREE.Box3().setFromObject(doorMesh).getCenter(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)) : null;
  const bonePos = (name) => {
    const b = m.root.getObjectByName(name);
    return b ? b.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)) : null;
  };
  const head = m.root.getObjectByName('head');
  const hq = head ? head.getWorldQuaternion(new THREE.Quaternion()) : null;
  const fwd = hq ? new THREE.Vector3(0, 0, -1).applyQuaternion(hq) : null;
  return {
    idleTime: +m.idleAction.time.toFixed(2),
    headFwd: fwd ? fwd.toArray().map((v) => +v.toFixed(3)) : null,
    doorCentre: doorC,
    gun01: bonePos('Bay_Gun01'),
    handFkR: bonePos('hand_fk.R'),
    bayTime: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    bayRunning: m.bayOpenAction?.isRunning(),
  };
});
console.log('t0 closed ', JSON.stringify(await sample()));
await page.click('#bay-btn');
for (const wait of [800, 800, 800, 1000]) {
  await new Promise((r) => setTimeout(r, wait));
  console.log('t+sample', JSON.stringify(await sample()));
}
await browser.close();
