import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=900,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 900, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
// let the automatic intro scan finish and the idle weight return to 1
await new Promise((r) => setTimeout(r, 8000));

const out = await page.evaluate(async () => {
  const app = window.__app;
  const m = app.mech;
  m.mixer.timeScale = 0;
  const names = [];
  m.root.traverse((o) => {
    if (o.isBone && /(DEF-foot|DEF-spine|head|DEF-upper_arm|DEF-forearm)/i.test(o.name)) names.push(o.name);
  });
  const footMesh = [];
  m.root.traverse((o) => {
    if (o.isMesh && /Foot/i.test(o.name)) footMesh.push(o.name);
  });
  const sample = (t) => {
    // this three.js build's setTime() advances via update(time), which is
    // multiplied by timeScale — so set the time at scale 1, then freeze
    m.mixer.timeScale = 1;
    m.mixer.setTime(t);
    m.mixer.timeScale = 0;
    const res = {};
    for (const n of names) {
      const o = m.root.getObjectByName(n);
      if (!o) continue;
      o.updateWorldMatrix(true, false);
      const v = new app.THREE.Vector3().setFromMatrixPosition(o.matrixWorld);
      res[n] = v.toArray().map((x) => +x.toFixed(3));
    }
    const meshes = {};
    for (const n of footMesh) {
      const o = m.root.getObjectByName(n);
      if (!o) continue;
      o.updateWorldMatrix(true, false);
      const v = new app.THREE.Vector3().setFromMatrixPosition(o.matrixWorld);
      meshes[n] = v.toArray().map((x) => +x.toFixed(3));
    }
    return {
      t,
      actionTime: +m.idleAction.time.toFixed(3),
      mixerTime: +m.mixer.time.toFixed(3),
      weight: +m.idleAction.getEffectiveWeight().toFixed(3),
      running: m.idleAction.isRunning(),
      bones: res,
      meshes,
    };
  };
  const samples = [0, 1.8, 5.5, 11.8].map(sample);
  return { names, footMesh, samples, stats: app.stats() };
});
console.log(JSON.stringify(out, null, 1));
await browser.close();
