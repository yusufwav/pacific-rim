import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* STRIKER EUREKA FINAL — site stills (HUD-free, live lights/filters).
 * Pins the Idle phase and the bay action time so every shot is reproducible,
 * then walks a list of cameras for closed + armed full-body and detail views.
 *
 * Run (with `npm run preview` / vite on :5173):
 *   node tools/final-media/site_stills.mjs
 */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const ROOT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/STRIKER EUREKA FINAL';
const OUT = `${ROOT}/site-stills`;
fs.mkdirSync(OUT, { recursive: true });

const W = 1200;
const H = 1200;

const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 900000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', `--window-size=${W},${H}`],
});
const page = await browser.newPage();
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => { errors.push(e.message.slice(0, 200)); console.log('pageerror', e.message.slice(0, 200)); });
page.on('console', (m) => { if (m.type() === 'error') { errors.push(m.text().slice(0, 200)); console.log('console-error', m.text().slice(0, 200)); } });

await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000)); // let the intro scan finish

// strip the HUD only: keep vignette, grain, colour grade and bloom
await page.addStyleTag({
  content: '.hud{display:none!important}body{overflow:hidden!important}',
});
await page.evaluate(() => window.__app.setRain(false));

/* Freeze helpers: mixer.timeScale = 0 stops every action advancing, so the
 * bay pose can be scrubbed to an exact time. setHeadLift is replaced with a
 * constant lift because main.js re-applies 0 while bayState says closed.
 * The site also re-arms a deep scan every ~17 s which paints the orange wire
 * overlay; per-frame resets lose the race to the render tick, so the scan
 * uniforms are redefined as read-only stubs to disable the effect outright. */
await page.evaluate(() => {
  const m = window.__app.mech;
  const realLift = m.setHeadLift.bind(m);
  window.__killScan = () => {};
  for (const mat of m.materials) {
    const sh = mat.userData && mat.userData.shader;
    if (!sh) continue;
    if (sh.uniforms.uScanY) {
      Object.defineProperty(sh.uniforms.uScanY, 'value',
        { get: () => -1000, set: () => {}, configurable: true });
    }
    if (sh.uniforms.uScanStrength) {
      Object.defineProperty(sh.uniforms.uScanStrength, 'value',
        { get: () => 0, set: () => {}, configurable: true });
    }
  }
  const wm = m.group?.userData.wireMats;
  if (wm) {
    for (const w of wm) {
      Object.defineProperty(w, 'opacity', { get: () => 0, set: () => {}, configurable: true });
    }
  }
  window.__pin = (bayT, idleT, lift) => {
    m.mixer.timeScale = 0;
    for (const a of [m.bayOpenAction, m.bayCloseAction]) { if (a) { a.stop(); a.enabled = false; } }
    m.idleAction.enabled = true;
    m.idleAction.weight = 1;
    m.idleAction.time = idleT;
    if (bayT != null) {
      const a = m.bayOpenAction;
      a.reset(); a.enabled = true; a.weight = 1; a.play(); a.time = bayT;
      window.__bayT = a.time;
    } else {
      window.__bayT = null;
    }
    m.setHeadLift = () => realLift(lift);
    m.mixer.update(0);
    realLift(lift);
  };
  window.__cam = (pos, target) => window.__app.setCamera(pos, target);
});

const IDLE_T = 8.8; // look beat with the head turned

async function pin(bayT, lift) {
  await page.evaluate((bt, it, lf) => { window.__pin(bt, it, lf); window.__killScan(); }, bayT, IDLE_T, lift);
  await new Promise((r) => setTimeout(r, 300));
}

async function shot(name, pos, target) {
  await page.evaluate((p, t) => { window.__cam(p, t); window.__killScan(); }, pos, target);
  await new Promise((r) => setTimeout(r, 700));
  await page.screenshot({ path: `${OUT}/${name}.png` });
  console.log('shot', name);
}

const CAMS = {
  front: [[0, 48, 150], [0, 44, 0]],
  front34: [[88, 52, 120], [0, 44, 0]],
  front34L: [[-88, 52, 120], [0, 44, 0]],
  side: [[150, 48, 0], [0, 44, 0]],
  back: [[0, 48, -150], [0, 44, 0]],
  back34: [[92, 54, -118], [0, 44, 0]],
  low: [[0, 13, 128], [0, 50, 0]],
  high: [[72, 112, 92], [0, 44, 0]],
  far: [[0, 58, 212], [0, 44, 0]],
  hero: [[7.7, 48, 81.6], [-13.3, 62, 4.35]],
  chest: [[10, 58, 62], [0, 55, 0]],
  chestFront: [[0, 56, 64], [0, 55, 0]],
  missiles: [[0, 58, 44], [0, 56, 8]],
  missiles34: [[26, 60, 40], [0, 56, 6]],
  head: [[20, 70, 44], [-1, 66, 0]],
  shoulders: [[34, 66, 84], [0, 58, 2]],
};

async function orbit() {
  await page.evaluate(() => window.__cam(null, null));
}

// ---------- closed ----------
await pin(null, 0);
for (const [key, tag] of [
  ['front', 'front'], ['front34', 'threequarter'], ['front34L', 'threequarter-left'],
  ['side', 'side'], ['back', 'back'], ['back34', 'back-threequarter'],
  ['low', 'low'], ['high', 'high'], ['far', 'far'],
]) {
  await shot(`closed-${tag}`, ...CAMS[key]);
}
await shot('closed-hero', ...CAMS.hero);
await shot('closed-chest', ...CAMS.chest);
await shot('closed-head', ...CAMS.head);

// rain-on mood variant of the hero and 3/4 frames
await page.evaluate(() => window.__app.setRain(true));
await new Promise((r) => setTimeout(r, 700));
await shot('closed-threequarter-rain', ...CAMS.front34);
await shot('closed-hero-rain', ...CAMS.hero);
await page.evaluate(() => window.__app.setRain(false));

// ---------- armed ----------
const OPEN_T = 2.46; // BayOpen end (clip 2.467 s)
await pin(OPEN_T, 1);
for (const [key, tag] of [
  ['front', 'front'], ['front34', 'threequarter'], ['front34L', 'threequarter-left'],
  ['side', 'side'], ['back', 'back'], ['back34', 'back-threequarter'],
  ['low', 'low'], ['high', 'high'], ['far', 'far'],
]) {
  await shot(`armed-${tag}`, ...CAMS[key]);
}
await shot('armed-chest', ...CAMS.chest);
await shot('armed-chest-front', ...CAMS.chestFront);
await shot('armed-missiles', ...CAMS.missiles);
await shot('armed-missiles-threequarter', ...CAMS.missiles34);
await shot('armed-head', ...CAMS.head);
await shot('armed-shoulders', ...CAMS.shoulders);
await shot('armed-hero', ...CAMS.hero);

await page.evaluate(() => window.__app.setRain(true));
await new Promise((r) => setTimeout(r, 700));
await shot('armed-front-rain', ...CAMS.front);
await shot('armed-hero-rain', ...CAMS.hero);
await page.evaluate(() => window.__app.setRain(false));
await orbit();

console.log('errors', errors.slice(0, 5));
await browser.close();
