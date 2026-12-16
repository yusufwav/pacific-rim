import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* Like flicker.mjs, but samples a grid over the whole canvas every frame and
 * captures a composited screenshot when any patch drops far below its own
 * median. Use: node tools/gridprobe.mjs [seconds] */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const seconds = Number(process.argv[2] || 30);
const outDir = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots';

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: [
    '--enable-gpu',
    '--use-angle=d3d11',
    '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist',
    '--disable-dev-shm-usage',
    '--window-size=1440,900',
  ],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });

const messages = [];
page.on('console', (m) => messages.push(m.type() + ': ' + m.text().slice(0, 160)));
page.on('pageerror', (e) => messages.push('pageerror: ' + e.message));

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });

const setup = process.argv[3];
if (setup) await page.evaluate((code) => eval(code), setup);

await page.evaluate(() => {
  const src = document.querySelector('#scene');
  const gl = src.getContext('webgl2');
  const w = gl.drawingBufferWidth;
  const h = gl.drawingBufferHeight;
  const COLS = 8, ROWS = 5, S = 24;
  const buf = new Uint8Array(S * S * 4);
  const probe = {
    cols: COLS, rows: ROWS, w, h,
    frames: [],          // per-frame patch means (Float32-ish arrays rounded)
    events: [],          // frames with a suspicious patch (filled in report phase)
    lost: 0,
  };
  src.addEventListener('webglcontextlost', () => probe.lost++);
  window.__grid = probe;

  window.__sampleFrame = (time) => {
    const means = new Array(COLS * ROWS);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const x = Math.round((c + 0.5) * (w / COLS)) - (S >> 1);
        const y = Math.round((r + 0.5) * (h / ROWS)) - (S >> 1);
        gl.readPixels(x, y, S, S, gl.RGBA, gl.UNSIGNED_BYTE, buf);
        let sum = 0;
        for (let i = 0; i < buf.length; i += 4) sum += buf[i] + buf[i + 1] + buf[i + 2];
        means[r * COLS + c] = +(sum / (S * S * 3)).toFixed(1);
      }
    }
    probe.frames.push({ t: +time.toFixed(2), m: means, calls: window.__app.stats().calls });
    // after the settle window, capture the canvas synchronously on a drop
    if (!probe._base && time >= 12) {
      const win = probe.frames.filter((f) => f.t >= 8 && f.t < 12);
      if (win.length > 60) {
        probe._base = means.map((_, i) => {
          const vals = win.map((f) => f.m[i]).sort((a, b) => a - b);
          return vals[(vals.length / 2) | 0];
        });
      }
    }
    if (probe._base && time >= 12 && !probe.capture) {
      for (let i = 0; i < means.length; i++) {
        if (probe._base[i] > 8 && means[i] < probe._base[i] * 0.25) {
          try {
            probe.capture = {
              t: +time.toFixed(2), idx: i, col: i % COLS, row: (i / COLS) | 0,
              val: means[i], base: probe._base[i],
              png: src.toDataURL('image/png'),
            };
          } catch {}
          break;
        }
      }
    }
    if (probe.frames.length > 9000) probe.frames.splice(0, probe.frames.length - 9000);
  };
});

// stationary camera: no mouse moves (parallax shifts legitimately change
// patch brightness and caused false positives in the first version)
await new Promise((r) => setTimeout(r, seconds * 1000));

const report = await page.evaluate(() => {
  const p = window.__grid;
  window.__sampleFrame = null;
  const f = p.frames.filter((x) => x.t >= 8); // skip intro dolly + first auto-scan
  const n = p.cols * p.rows;
  const med = new Array(n).fill(0);
  for (let i = 0; i < n; i++) {
    const vals = f.map((x) => x.m[i]).sort((a, b) => a - b);
    med[i] = vals[(vals.length / 2) | 0];
  }
  const drops = [];
  for (const fr of f) {
    for (let i = 0; i < n; i++) {
      if (med[i] > 8 && fr.m[i] < med[i] * 0.3) {
        drops.push({ t: fr.t, idx: i, col: i % p.cols, row: (i / p.cols) | 0, val: fr.m[i], med: med[i], calls: fr.calls });
        break;
      }
    }
  }
  // per-patch drop counts
  const perPatch = {};
  for (const d of drops) perPatch[d.idx] = (perPatch[d.idx] || 0) + 1;
  return {
    frames: f.length, cols: p.cols, rows: p.rows, size: [p.w, p.h], lost: p.lost,
    medians: med, dropFrames: drops.length,
    firstDrops: drops.slice(0, 15),
    perPatch,
    capture: p.capture || null,
  };
});

if (report.capture) {
  const file = `${outDir}/blackbox-canvas.png`;
  fs.writeFileSync(file, Buffer.from(report.capture.png.split(',')[1], 'base64'));
  console.log('canvas capture:', file, JSON.stringify({ ...report.capture, png: undefined }));
  delete report.capture;
}
console.log(JSON.stringify(report, null, 1));
console.log('messages', [...new Set(messages)].slice(0, 12));
await browser.close();
