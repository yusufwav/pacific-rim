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
await new Promise((r) => setTimeout(r, 1500));

const out = await page.evaluate(() => {
  const mech = window.__app.mech;
  const attrs = {};
  const maps = {};
  const scaling = new Set();
  const parentTypes = {};
  for (const m of mech.meshes) {
    const key = Object.keys(m.geometry.attributes).sort().join(',');
    attrs[key] = (attrs[key] || 0) + 1;
    const mat = m.material;
    maps[mat.name] = Object.keys(mat)
      .filter((k) => /Map$/.test(k) && mat[k])
      .sort()
      .join(',');
    parentTypes[m.parent.type + ':' + (m.parent.name || '')] = 1;
    const e = m.matrixWorld.elements;
    scaling.add([e[0], e[1], e[2]].map((v) => +v.toFixed(3)).join(','));
  }
  return {
    attrs,
    maps,
    indexed: mech.meshes.every((m) => !!m.geometry.index),
    groups: mech.meshes.filter((m) => m.geometry.groups.length > 1).length,
    parents: Object.keys(parentTypes).slice(0, 20),
    parentCount: Object.keys(parentTypes).length,
    scaleSample: [...scaling].slice(0, 10),
    sampleNames: mech.meshes.slice(0, 8).map((m) => m.name),
    rootChildren: mech.root.children.map((c) => c.name + ':' + c.type),
  };
});
console.log(JSON.stringify(out, null, 1));
await browser.close();
