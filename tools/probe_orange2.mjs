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
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 160)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await page.evaluate(() => {
  window.__app.setCamera([0, 56, 62], [0, 55, 5]);
  window.__app.setRain(false);
});
if (setup) await page.evaluate((code) => eval(code), setup);

const out = await page.evaluate(async () => {
  return await new Promise((resolve) => {
    const src = document.querySelector('#scene');
    const gl = src.getContext('webgl2');
    const cam = window.__app.post.composer.passes[0].camera;
    const THREE = window.__app.THREE;
    const group = window.__app.scene.getObjectByName('striker');
    // mech-local points: 8 chest lens blocks + visor front centre
    const pts = {
      lensL1: [-4.3, 55.01, 9.6], lensL2: [-4.96, 55.39, 9.25],
      lensL3: [-5.6, 55.77, 8.87], lensL4: [-6.24, 56.12, 8.46],
      lensR1: [4.3, 55.01, 9.6], lensR2: [5.61, 55.77, 8.87],
      sepL: [-5.29, 55.58, 8.2],
      visor: [0, 64.2, 8.5],
    };
    const S = 9;
    const buf = new Uint8Array(S * S * 4);
    const samples = {};
    for (const k of Object.keys(pts)) samples[k] = [];
    let frames = 0;
    const sample = () => {
      if (++frames < 20) return;
      if (frames % 15 !== 0) return;
      group.updateMatrixWorld(true);
      const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      for (const [name, arr] of Object.entries(pts)) {
        const v = new THREE.Vector3(...arr).applyMatrix4(group.matrixWorld).project(cam);
        const x = Math.round((v.x * 0.5 + 0.5) * w);
        const y = Math.round((v.y * 0.5 + 0.5) * h);
        gl.readPixels(Math.max(0, Math.min(w - S, x - (S >> 1))), Math.max(0, Math.min(h - S, y - (S >> 1))), S, S, gl.RGBA, gl.UNSIGNED_BYTE, buf);
        let r = 0, g = 0, b = 0;
        for (let i = 0; i < buf.length; i += 4) { r += buf[i]; g += buf[i + 1]; b += buf[i + 2]; }
        samples[name].push([r / (S * S), g / (S * S), b / (S * S)]);
      }
      if (samples.visor.length >= 8) {
        window.__sampleFrame = null;
        const med = (a) => a.slice().sort((x, y) => x - y)[(a.length / 2) | 0];
        const res = {};
        for (const [name, arr] of Object.entries(samples)) {
          const rgb = [0, 1, 2].map((c) => Math.round(med(arr.map((s) => s[c]))));
          const mx = Math.max(...rgb), mn = Math.min(...rgb);
          res[name] = { rgb, sat: mx ? +(((mx - mn) / mx) * 100).toFixed(1) : 0 };
        }
        resolve({ pts: res, samplesTaken: samples.visor.length });
      }
    };
    window.__sampleFrame = () => { try { sample(); } catch (e) { window.__sampleFrame = null; resolve({ error: String(e) }); } };
  });
});

console.log(label, JSON.stringify(out, null, 1));
await browser.close();
