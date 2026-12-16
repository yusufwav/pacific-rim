import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--window-size=900,900'],
});

const page = await browser.newPage();
await page.setViewport({ width: 900, height: 900, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });

await page.addStyleTag({
  content: '.hud,.vignette,.grid-overlay,.grain,.statusbar,.reticle{display:none!important}body{background:#000}',
});
await page.evaluate(() => window.__app.setRain(false));

const headInfo = await page.evaluate(() => {
  const mech = window.__app.mech;
  const names = [];
  mech.root.traverse((o) => {
    if (/head/i.test(o.name)) names.push(o.name + ' [' + o.type + ']');
  });
  const head = mech.root.getObjectByName('Head 1') || mech.root.getObjectByName('Head_1');
  if (!head) return { names };
  const p = new (head.position.constructor)();
  head.getWorldPosition(p);
  const s = new (head.scale.constructor)();
  head.getWorldScale(s);
  const q = head.quaternion.toArray();
  let meshes = 0;
  let min = [Infinity, Infinity, Infinity];
  let max = [-Infinity, -Infinity, -Infinity];
  head.updateWorldMatrix(true, true);
  head.traverse((o) => {
    if (!o.isMesh) return;
    meshes++;
    const pos = o.geometry.attributes.position;
    const v = new (head.position.constructor)();
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      for (let k = 0; k < 3; k++) {
        if (v.getComponent(k) < min[k]) min[k] = v.getComponent(k);
        if (v.getComponent(k) > max[k]) max[k] = v.getComponent(k);
      }
    }
  });
  return {
    names, pos: p.toArray(), scale: s.toArray(), quat: q, meshes, children: head.children.length,
    min, max, size: [max[0] - min[0], max[1] - min[1], max[2] - min[2]],
    lights: mech.lights.map((l) => ({ p: l.position.toArray(), i: l.intensity })),
  };
});
console.log('head', JSON.stringify(headInfo));

const probe = await page.evaluate(() => {
  const THREE = window.__app.THREE;
  const mech = window.__app.mech;
  const head = mech.root.getObjectByName('Head_1');
  head.updateWorldMatrix(true, true);
  const meshes = [];
  head.traverse((o) => { if (o.isMesh && o.geometry?.attributes?.position) meshes.push(o); });
  const out = [];
  for (const y of [-1.2, -0.6, 0, 0.4, 0.8, 1.2]) {
    const origin = new THREE.Vector3(0, y, 16).applyMatrix4(head.matrixWorld);
    const dir = new THREE.Vector3(0, 0, -1).transformDirection(head.matrixWorld);
    const rc = new THREE.Raycaster(origin, dir, 0, 20);
    const hits = rc.intersectObjects(meshes, false);
    out.push({
      y,
      hits: hits.slice(0, 2).map((h) => ({
        d: +h.distance.toFixed(2),
        p: h.point.toArray().map((v) => +v.toFixed(2)),
        n: h.face ? h.face.normal.toArray().map((v) => +v.toFixed(2)) : null,
      })),
    });
  }
  return out;
});
console.log('probe', JSON.stringify(probe));

async function shot(name, pos, target) {
  await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, target);
  await new Promise((r) => setTimeout(r, 700));
  await page.screenshot({ path: `${outDir}/${name}.png` });
  console.log('shot', name);
}

const hy = headInfo.pos?.[1] ?? 65.5;
await shot('h-right', [24, hy + 3, 34], [headInfo.pos[0], hy, 0]);
await shot('h-right-close', [15, hy + 1.5, 22], [headInfo.pos[0], hy + 0.3, 0]);

await browser.close();
