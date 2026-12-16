import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';
fs.mkdirSync(outDir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--window-size=1200,1000'],
});

const page = await browser.newPage();
await page.setViewport({ width: 1200, height: 1000, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.log('console', m.text()); });
page.on('requestfailed', (r) => console.log('reqfail', r.url(), r.failure()?.errorText));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__app && window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 1200));

const info = await page.evaluate(() => {
  const THREE = window.__app.THREE;
  const mech = window.__app.mech;
  const out = { materials: [], meshes: [] };
  mech.meshes.forEach((m) => {
    const slots = Array.isArray(m.material) ? m.material : [m.material];
    slots.forEach((mat) => {
      if (!/Visor/i.test(mat.name)) return;
      out.materials.push({
        name: mat.name,
        emissive: '#' + mat.emissive.getHexString(),
        emissiveIntensity: mat.emissiveIntensity,
        color: '#' + mat.color.getHexString(),
        toneMapped: mat.toneMapped,
        visible: m.visible,
        transparent: mat.transparent,
        side: mat.side,
      });
      m.geometry.computeBoundingBox();
      const bb = m.geometry.boundingBox;
      out.meshes.push({
        mesh: m.name,
        mat: mat.name,
        center: bb.getCenter(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)),
        size: bb.getSize(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)),
        tris: (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3,
      });
    });
  });
  return out;
});
console.log('VISOR', JSON.stringify(info, null, 1));

await page.addStyleTag({
  content: '.hud,.vignette,.grid-overlay,.grain,.statusbar,.reticle{display:none!important}body{background:#000}',
});
await page.evaluate(() => window.__app.setRain(false));

async function shot(name, pos, target) {
  if (pos) await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, target);
  await new Promise((r) => setTimeout(r, 800));
  await page.screenshot({ path: `${outDir}/${name}.png` });
  console.log('shot', name);
}

// hero framing, head close from the right, and straight-on close
await shot('v-hero');
const head = await page.evaluate(() => {
  const h = window.__app.mech.root.getObjectByName('Head_1');
  const p = new window.__app.THREE.Vector3();
  h.getWorldPosition(p);
  return p.toArray();
});
console.log('head world', head);
await shot('v-right', [head[0] + 26, head[1] + 3, head[2] + 34], [head[0], head[1], head[2]]);
await shot('v-right-close', [head[0] + 15, head[1] + 1.5, head[2] + 22], [head[0], head[1] + 0.3, head[2]]);
await shot('v-front', [head[0], head[1] + 1, head[2] + 32], [head[0], head[1], head[2]]);

await browser.close();
