import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* Reads the 24x24 gridprobe patches while the idle is frozen on each look
 * beat, to tell a pose-driven highlight move apart from a black frame. */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/idle';
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=1440,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 6500));
await page.addStyleTag({
  content: '.hud,.vignette,.grid-overlay,.grain,.statusbar,.reticle{display:none!important}body{background:#000}',
});

// default hero camera, rain on; freeze animation at chosen beats
const samples = [];
for (const t of [0, 2.7, 8.8, 9.55, 10.51, 14.95, 20, 29.24, 30.52]) {
  const res = await page.evaluate(async (tt) => {
    const app = window.__app;
    const m = app.mech;
    m.mixer.timeScale = 1;
    m.mixer.setTime(tt % 20);
    m.mixer.timeScale = 0;
    m.idleAction.weight = 1;
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    const src = document.querySelector('#scene');
    const gl = src.getContext('webgl2');
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
    const patch = (col, row) => {
      const COLS = 8, ROWS = 5, S = 24;
      const x = Math.round((col + 0.5) * (w / COLS)) - (S >> 1);
      const yb = Math.round((row + 0.5) * (h / ROWS)) - (S >> 1);
      const buf = new Uint8Array(S * S * 4);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.readPixels(x, yb, S, S, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i += 4) sum += buf[i] + buf[i + 1] + buf[i + 2];
      return +(sum / (S * S * 3)).toFixed(1);
    };
    return {
      t: tt,
      p22: patch(6, 2),
      row2: [0, 1, 2, 3, 4, 5, 6, 7].map((c) => patch(c, 2)),
      headYaw: (() => {
        const b = m.root.getObjectByName('head');
        if (!b) return null;
        const v = new app.THREE.Vector3(1, 0, 0).applyQuaternion(b.getWorldQuaternion(new app.THREE.Quaternion()));
        return +(Math.atan2(v.y, v.x) * 180 / Math.PI).toFixed(2);
      })(),
    };
  }, t);
  samples.push(res);
  await new Promise((r) => setTimeout(r, 350));
  if (t === 0 || t === 9.55) {
    await page.screenshot({ path: `${OUT}/hero-patch-${String(t).replace('.', '')}.png` });
  }
}
console.log(JSON.stringify(samples, null, 1));
await browser.close();
