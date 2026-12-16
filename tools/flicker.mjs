import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* Samples the finished WebGL frame from inside the render loop (before the
 * compositor clears it) so a one-frame black flash cannot be missed. */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const seconds = Number(process.argv[2] || 30);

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

const info = await page.evaluate(() => {
  const probe = {
    frames: [],
    dark: [],
    lost: 0,
    size: null,
  };
  window.__probe = probe;
  const src = document.querySelector('#scene');
  src.addEventListener('webglcontextlost', () => probe.lost++);

  const gl = src.getContext('webgl2');
  const w = gl.drawingBufferWidth;
  const h = gl.drawingBufferHeight;
  probe.size = [w, h];
  const S = 48;
  const regions = {
    mech: [Math.round(w * 0.68), Math.round(h * 0.58)],
    sky: [Math.round(w * 0.12), Math.round(h * 0.72)],
  };
  const buf = new Uint8Array(S * S * 4);

  const mean = (key) => {
    const [x, y] = regions[key];
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.readPixels(x, y, S, S, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i += 4) sum += buf[i] + buf[i + 1] + buf[i + 2];
    return +(sum / (S * S * 3)).toFixed(2);
  };

  window.__sampleFrame = (time) => {
    const out = { time, mech: 0, sky: 0, calls: window.__app.stats().calls, err: 0 };
    out.mech = mean('mech');
    out.sky = mean('sky');
    if (out.mech === 0) out.err = gl.getError();
    probe.frames.push(out);

    if (out.mech < 14) {
      try {
        out.png = src.toDataURL('image/png');
      } catch {}
      probe.dark.push(out);
    }
    if (probe.frames.length > 4000) probe.frames.length = 0;
  };
  return probe.size;
});

const moves = setInterval(() => {
  page.mouse.move(400 + Math.random() * 700, 200 + Math.random() * 500).catch(() => {});
}, 2100);

await new Promise((r) => setTimeout(r, seconds * 1000));
clearInterval(moves);

const report = await page.evaluate(() => {
  const p = window.__probe;
  window.__sampleFrame = null;
  const f = p.frames;
  const stat = (key) => {
    const a = f.map((x) => x[key]).sort((x, y) => x - y);
    return { min: a[0], p05: a[(a.length * 0.05) | 0], med: a[(a.length / 2) | 0], max: a[a.length - 1] };
  };
  // frames where the mech region falls far below its median while the sky holds
  const med = stat('mech').med;
  const drops = f.filter((x) => x.mech < med * 0.5);
  return {
    frames: f.length,
    mech: stat('mech'),
    sky: stat('sky'),
    lost: p.lost,
    dropCount: drops.length,
    drops: drops.slice(0, 10).map((d) => ({ t: +d.time.toFixed(2), mech: d.mech, sky: d.sky, calls: d.calls })),
    darkCaptures: p.dark.length,
    png: p.dark.length ? p.dark[0].png : null,
    darkMeta: p.dark.length ? { time: p.dark[0].time, mech: p.dark[0].mech, sky: p.dark[0].sky } : null,
  };
});

if (report.png) {
  fs.writeFileSync('C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/flicker.png', Buffer.from(report.png.split(',')[1], 'base64'));
}
delete report.png;

console.log('canvas', info);
console.log(JSON.stringify(report, null, 1));
console.log('messages', [...new Set(messages)].slice(0, 12));
await browser.close();
