import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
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

const out = await page.evaluate(() => {
  const THREE = window.__app.THREE;
  const mech = window.__app.mech;
  const head = mech.root.getObjectByName('Head_1');
  head.updateWorldMatrix(true, true);
  const meshes = [];
  head.traverse((o) => { if (o.isMesh) meshes.push(o); });

  const list = meshes.map((m) => {
    const box = new THREE.Box3().setFromObject(m);
    const size = new THREE.Vector3();
    box.getSize(size);
    return {
      name: m.name,
      mat: m.material?.name,
      matType: m.material?.type,
      color: m.material?.color?.getHexString?.(),
      emissive: m.material?.emissive?.getHexString?.(),
      visible: m.visible,
      verts: m.geometry?.attributes?.position?.count,
      size: size.toArray().map((v) => +v.toFixed(2)),
      center: box.getCenter(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)),
    };
  });

  // raycast the front of the head at several heights
  const probes = [];
  for (const y of [-1.4, -0.8, -0.2, 0.3, 0.8, 1.3, 1.8]) {
    const origin = new THREE.Vector3(0, y, 16).applyMatrix4(head.matrixWorld);
    const dir = new THREE.Vector3(0, 0, -1).transformDirection(head.matrixWorld);
    const rc = new THREE.Raycaster(origin, dir, 0, 20);
    const hits = rc.intersectObjects(meshes, false);
    probes.push({
      y,
      hits: hits.slice(0, 2).map((h) => ({
        d: +h.distance.toFixed(2),
        mesh: h.object.name,
        p: h.point.toArray().map((v) => +v.toFixed(2)),
        n: h.face ? h.face.normal.toArray().map((v) => +v.toFixed(2)) : null,
      })),
    });
  }

  return { list, probes };
});

console.log(JSON.stringify(out, null, 1));
await browser.close();
