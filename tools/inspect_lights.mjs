import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=1440,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });

const out = await page.evaluate(() => {
  const meshes = [];
  window.__app.scene.traverse((o) => {
    if (o.isMesh && /merged-SE_Lights/.test(o.name || '')) meshes.push(o);
  });
  const mesh = meshes[0];
  if (!mesh) return { error: 'no merged-SE_Lights mesh', names: [] };
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const idx = geo.index ? geo.index.array : null;
  const triCount = idx ? idx.length / 3 : pos.count / 3;

  // vertex -> triangles adjacency for island BFS over the index
  const vTris = new Map();
  const triVerts = [];
  for (let t = 0; t < triCount; t++) {
    const vs = idx ? [idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]] : [t * 3, t * 3 + 1, t * 3 + 2];
    triVerts.push(vs);
    for (const v of vs) {
      if (!vTris.has(v)) vTris.set(v, []);
      vTris.get(v).push(t);
    }
  }
  const seen = new Uint8Array(triCount);
  const islands = [];
  for (let t = 0; t < triCount; t++) {
    if (seen[t]) continue;
    const stack = [t];
    seen[t] = 1;
    const tris = [];
    const verts = new Set();
    while (stack.length) {
      const ct = stack.pop();
      tris.push(ct);
      for (const v of triVerts[ct]) {
        verts.add(v);
        for (const nt of vTris.get(v)) {
          if (!seen[nt]) { seen[nt] = 1; stack.push(nt); }
        }
      }
    }
    const min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9];
    for (const v of verts) {
      for (let a = 0; a < 3; a++) {
        const val = pos.getComponent(v, a);
        if (val < min[a]) min[a] = val;
        if (val > max[a]) max[a] = val;
      }
    }
    islands.push({
      tris: tris.length,
      center: min.map((v, a) => +((v + max[a]) / 2).toFixed(2)),
      size: min.map((v, a) => +(max[a] - v).toFixed(2)),
    });
  }
  islands.sort((a, b) => b.tris - a.tris);
  return { indexed: !!idx, triCount, vertCount: pos.count, islands };
});

console.log(JSON.stringify(out, null, 1));
await browser.close();
