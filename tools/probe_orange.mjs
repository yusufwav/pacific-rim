import puppeteer from 'puppeteer-core';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const label = process.argv[2] || 'baseline';
const setup = process.argv[3] || '';

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--window-size=900,700'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 700, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await page.evaluate(() => {
  window.__app.setCamera([0, 56, 62], [0, 55, 5]);
  window.__app.setRain(false);
});
if (setup) await page.evaluate((code) => eval(code), setup);

const out = await page.evaluate(async () => {
  // wait a few frames for the camera override to settle, then sample inside
  // the render loop (drawing buffer is cleared after compositing)
  return await new Promise((resolve) => {
    const src = document.querySelector('#scene');
    const gl = src.getContext('webgl2');
    const cam = window.__app.post.composer.passes[0].camera;
    const THREE = window.__app.THREE;
    const pts = {
      rectL: [-5.3, 55.4, 9.2],
      rectR: [5.3, 55.4, 9.2],
      between: [-5.1, 55.2, 9.3],
      visor: [0, 64.2, 8.5],
      browStrip: [0, 66.9, 6.5],
    };
    let frames = 0;
    window.__sampleFrame = () => {
      try { sample(); } catch (e) { window.__sampleFrame = null; resolve({ error: String(e), pts: {} }); }
    };
    const sample = () => {
      if (++frames < 20) return;
      window.__sampleFrame = null;
      const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
      const buf = new Uint8Array(25 * 4);
      const res = {};
      for (const [name, arr] of Object.entries(pts)) {
        const v = new THREE.Vector3(...arr).project(cam);
        const x = Math.round((v.x * 0.5 + 0.5) * w);
        const y = Math.round((v.y * 0.5 + 0.5) * h);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.readPixels(Math.max(0, x - 2), Math.max(0, y - 2), 5, 5, gl.RGBA, gl.UNSIGNED_BYTE, buf);
        let r = 0, g = 0, b = 0;
        for (let i = 0; i < buf.length; i += 4) { r += buf[i]; g += buf[i + 1]; b += buf[i + 2]; }
        r = Math.round(r / 25); g = Math.round(g / 25); b = Math.round(b / 25);
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
        res[name] = { px: [x, y], rgb: [r, g, b], sat: mx ? +(((mx - mn) / mx) * 100).toFixed(1) : 0 };
      }
      const mats = {};
      window.__app.scene.traverse((o) => {
        if (!o.isMesh || !o.material) return;
        const list = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of list) {
          if (!m || mats[m.name]) continue;
          try {
            mats[m.name] = {
              color: m.color ? '#' + m.color.getHexString() : null, metalness: m.metalness, roughness: m.roughness,
              emissive: m.emissive ? '#' + m.emissive.getHexString() : null, emissiveIntensity: m.emissiveIntensity,
              hasMap: !!m.map, hasEmissiveMap: !!m.emissiveMap,
            };
          } catch {}
        }
      });
      resolve({ pts: res, mats, size: [w, h] });
    };
  });
});

console.log(label, JSON.stringify(out, null, 1));
await browser.close();
