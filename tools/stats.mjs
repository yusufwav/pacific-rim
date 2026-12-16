import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--window-size=1200,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1200, height: 900, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 2500));

const out = await page.evaluate(() => {
  const app = window.__app;
  const mech = app.mech;
  const byMat = {};
  let multi = 0;
  let tris = 0;
  const names = {};
  for (const m of mech.meshes) {
    const g = m.geometry;
    tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
    const slots = Array.isArray(m.material) ? m.material : [m.material];
    if (slots.length > 1) multi++;
    for (const s of slots) byMat[s.name] = (byMat[s.name] || 0) + 1;
    names[m.name] = 1;
  }
  const count = (o) => {
    let n = 0;
    o.traverse(() => n++);
    return n;
  };
  return {
    meshCount: mech.meshes.length,
    multiMaterialMeshes: multi,
    tris: Math.round(tris),
    byMat,
    sceneChildren: app.scene.children.map((c) => c.name + ':' + c.type),
    stats: app.stats(),
    programs: app.rendererPrograms ? 0 : undefined,
    uniqueNames: Object.keys(names).length,
    rainChildren: app.rain ? count(app.rain.group) : 0,
    beamChildren: app.beams ? count(app.beams.meshes?.[0]?.beam?.parent || {}) : 0,
  };
});
console.log(JSON.stringify(out, null, 1));
await browser.close();
