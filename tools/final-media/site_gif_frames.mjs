import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* STRIKER EUREKA FINAL — site bay open/close frame sequences (HUD-free).
 * Every frame is deterministic: the mixer clock is frozen and both the Idle
 * phase and the bay action time are set explicitly, matching how main.js
 * drives the head servo (HEAD_OPEN_ENV / HEAD_CLOSE_ENV).
 *
 * Frames: _frames/site-<cam>/<open|close>/0001.png
 * Run:  node tools/final-media/site_gif_frames.mjs
 */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const ROOT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/STRIKER EUREKA FINAL';
const FRAMES = `${ROOT}/_frames`;
const W = 1000;
const H = 1000;

const OPEN_ENV = [[0, 0], [0.35, 0], [1.0, 0.55], [1.55, 1.02], [1.85, 0.96], [2.35, 1.0]];
const CLOSE_ENV = [[0, 1], [0.5, 1], [1.3, 0.25], [1.8, 0], [2.7, 0]];

const CAMERAS = {
  'bay-front': { pos: [0, 57, 52], target: [0, 55, 4], clip: { x: 130, y: 130, width: 740, height: 740 } },
  'bay-threequarter': { pos: [24, 59, 48], target: [0, 55, 5], clip: { x: 130, y: 130, width: 740, height: 740 } },
  'full-front': { pos: [0, 48, 150], target: [0, 45, 0], clip: { x: 150, y: 60, width: 700, height: 880 } },
  'full-threequarter': { pos: [88, 54, 120], target: [0, 45, 0], clip: { x: 150, y: 60, width: 700, height: 880 } },
};

const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 1800000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', `--window-size=${W},${H}`],
});
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => { errors.push(e.message.slice(0, 200)); console.log('pageerror', e.message.slice(0, 200)); });

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000));
await page.addStyleTag({ content: '.hud{display:none!important}body{overflow:hidden!important}' });
await page.evaluate(() => window.__app.setRain(false));

/* The site re-arms a deep scan every ~17 s (updateScan): that paints the orange
 * wire overlay and scan band over the model. Resetting the uniforms per frame
 * is not enough - the render tick re-applies them. Make the scan dead by
 * replacing the uniform values with read-only accessors, so every write the
 * loop makes becomes a no-op. */
await page.evaluate(() => {
  const m = window.__app.mech;
  for (const mat of m.materials) {
    const s = mat.userData && mat.userData.shader;
    if (!s) continue;
    if (s.uniforms.uScanY) {
      Object.defineProperty(s.uniforms.uScanY, 'value',
        { get: () => -1000, set: () => {}, configurable: true });
    }
    if (s.uniforms.uScanStrength) {
      Object.defineProperty(s.uniforms.uScanStrength, 'value',
        { get: () => 0, set: () => {}, configurable: true });
    }
  }
  const wm = m.group?.userData.wireMats;
  if (wm) {
    for (const w of wm) {
      Object.defineProperty(w, 'opacity', { get: () => 0, set: () => {}, configurable: true });
    }
  }
});
// wait out the intro scan sweep before shooting
await new Promise((r) => setTimeout(r, 4000));
await page.evaluate(() => { window.__killScan = () => {}; });

// Freeze the mixer and expose a deterministic frame setter.
await page.evaluate(() => {
  const m = window.__app.mech;
  const realLift = m.setHeadLift.bind(m);
  m.mixer.timeScale = 0;
  window.__lift = (v) => { m.setHeadLift = () => realLift(v); realLift(v); };
  window.__pose = (which, t, lift) => {
    for (const a of [m.bayOpenAction, m.bayCloseAction]) { if (a) { a.stop(); a.enabled = false; } }
    m.idleAction.enabled = true;
    m.idleAction.weight = 1;
    m.idleAction.time = 8.8; // look beat, same as the stills
    if (which) {
      const a = m.bayOpenAction;
      a.reset(); a.enabled = true; a.weight = 1; a.play();
      a.time = t;
    }
    m.mixer.update(0);
    m.setHeadLift = () => realLift(lift);
    realLift(lift);
  };
});

const durations = await page.evaluate(() => ({
  open: window.__app.mech.bayOpenAction.getClip().duration,
  close: window.__app.mech.bayCloseAction.getClip().duration,
}));
console.log('durations', durations);

function envAt(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1] = keys[i];
      return v0 + (v1 - v0) * ((t - t0) / (t1 - t0 || 1));
    }
  }
  return keys[keys.length - 1][1];
}

const FPS = 30;
const HOLD = 8; // frames held at each end so the loop reads

for (const [camName, cam] of Object.entries(CAMERAS)) {
  await page.evaluate((p, t) => window.__app.setCamera(p, t), cam.pos, cam.target);
  await new Promise((r) => setTimeout(r, 600));
  for (const which of ['open', 'close']) {
    const dur = durations[which];
    const n = Math.round(dur * FPS) + 1;
    const dir = `${FRAMES}/site-${camName}/${which}`;
    fs.mkdirSync(dir, { recursive: true });
    let idx = 0;
    // hold closed before opening / hold open before closing
    const preLift = which === 'open' ? 0 : 1;
    for (let h = 0; h < HOLD; h++) {
      await page.evaluate((w, t, l) => { window.__pose(w, t, l); window.__killScan(); }, which === 'open' ? null : 'bay', which === 'open' ? 0 : dur, preLift);
      idx += 1;
      await page.screenshot({ path: `${dir}/${String(idx).padStart(4, '0')}.png`, clip: cam.clip });
    }
    for (let f = 0; f < n; f++) {
      const t = (f / n) * dur;
      const lift = envAt(which === 'open' ? OPEN_ENV : CLOSE_ENV, t);
      await page.evaluate((w, tt, l) => { window.__pose(w, tt, l); window.__killScan(); }, 'bay', t, lift);
      idx += 1;
      await page.screenshot({ path: `${dir}/${String(idx).padStart(4, '0')}.png`, clip: cam.clip });
    }
    const endLift = which === 'open' ? 1 : 0;
    for (let h = 0; h < HOLD; h++) {
      await page.evaluate((w, t, l) => { window.__pose(w, t, l); window.__killScan(); }, which === 'open' ? 'bay' : null, which === 'open' ? dur : 0, endLift);
      idx += 1;
      await page.screenshot({ path: `${dir}/${String(idx).padStart(4, '0')}.png`, clip: cam.clip });
    }
    console.log('frames', camName, which, idx);
  }
}

console.log('errors', errors.slice(0, 5));
await browser.close();
