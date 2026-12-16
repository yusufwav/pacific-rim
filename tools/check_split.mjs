import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=900,700'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 700, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });

const out = await page.evaluate(() => {
  const res = [];
  window.__app.scene.traverse((o) => {
    if (o.isMesh && /merged-SE_(Lights|ChestLights)/.test(o.name || '')) {
      const g = o.geometry;
      res.push({
        name: o.name,
        matName: o.material.name,
        indexed: !!g.index,
        tris: g.index ? g.index.count / 3 : g.attributes.position.count / 3,
        emissive: o.material.emissive ? '#' + o.material.emissive.getHexString() : null,
        emissiveIntensity: o.material.emissiveIntensity,
        color: o.material.color ? '#' + o.material.color.getHexString() : null,
        metalness: o.material.metalness,
      });
    }
  });
  return res;
});
console.log(JSON.stringify(out, null, 1));
await browser.close();
