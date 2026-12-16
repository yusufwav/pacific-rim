import puppeteer from 'puppeteer-core';
import fs from 'node:fs';

/* Verifies the live look-around idle: freezes the mixer on each look beat,
 * reports head yaw and foot positions, and captures the hero, front, 3/4 and
 * head-close angles. Writes to tools/shots/idle. */

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/idle';
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--disable-dev-shm-usage', '--window-size=900,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 900, height: 900, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', (e) => errors.push(e.message.slice(0, 200)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
// intro scan fades the idle to bind; wait it out so weight is 1
await new Promise((r) => setTimeout(r, 9000));
await page.addStyleTag({
  content: '.hud,.vignette,.grid-overlay,.grain,.statusbar,.reticle{display:none!important}body{background:#000}',
});
await page.evaluate(() => window.__app.setRain(false));

const info = await page.evaluate(async () => {
  const app = window.__app;
  const m = app.mech;
  const clip = m.idleAction?.getClip();
  const trackNames = clip ? [...new Set(clip.tracks.map((t) => t.name))] : [];
  m.mixer.timeScale = 0;
  m.idleAction.weight = 1;

  const bone = (name) => {
    let hit = null;
    m.root.traverse((o) => { if (!hit && o.name === name) hit = o; });
    return hit;
  };
  const headBone = bone('head');
  const headMesh = m.root.getObjectByName('Head 1') || m.root.getObjectByName('Head_1');
  const feet = [];
  m.root.traverse((o) => { if (o.isBone && /foot_ik/i.test(o.name)) feet.push(o.name); });

  const sample = (t) => {
    m.mixer.timeScale = 1;
    m.mixer.setTime(t);
    m.mixer.timeScale = 0;
    m.root.updateMatrixWorld(true);
    const h = headBone ? headBone.getWorldQuaternion(new app.THREE.Quaternion()) : null;
    const hp = headBone ? headBone.getWorldPosition(new app.THREE.Vector3()) : null;
    const hmp = headMesh ? headMesh.getWorldPosition(new app.THREE.Vector3()) : null;
    const fp = {};
    for (const f of feet) {
      const o = m.root.getObjectByName(f);
      o.updateWorldMatrix(true, false);
      fp[f] = o.getWorldPosition(new app.THREE.Vector3()).toArray().map((v) => +v.toFixed(4));
    }
    return { t, q: h ? h.toArray().map((v) => +v.toFixed(5)) : null,
      pos: hp ? hp.toArray().map((v) => +v.toFixed(3)) : null,
      meshPos: hmp ? hmp.toArray().map((v) => +v.toFixed(3)) : null, feet: fp };
  };

  const beats = [0, 2.7, 5.3, 8.8, 11.7, 14.95, 20];
  const samples = beats.map(sample);

  // count nodes that actually move between neutral and the first look
  m.mixer.timeScale = 1; m.mixer.setTime(0); m.mixer.timeScale = 0;
  m.root.updateMatrixWorld(true);
  const before = new Map();
  m.root.traverse((o) => before.set(o, o.matrixWorld.elements.slice()));
  m.mixer.timeScale = 1; m.mixer.setTime(2.7); m.mixer.timeScale = 0;
  m.root.updateMatrixWorld(true);
  let moving = 0;
  const movingNames = [];
  m.root.traverse((o) => {
    const a = before.get(o);
    if (!a) return;
    const b = o.matrixWorld.elements;
    let d = 0;
    for (let i = 0; i < 16; i++) d = Math.max(d, Math.abs(a[i] - b[i]));
    if (d > 1e-4) { moving++; if (movingNames.length < 40) movingNames.push(o.name); }
  });

  let yawA = null, yawB = null;
  if (samples[0].q && samples[1].q) {
    const q0 = new app.THREE.Quaternion().fromArray(samples[0].q);
    const q1 = new app.THREE.Quaternion().fromArray(samples[1].q);
    const r = q1.clone().multiply(q0.clone().invert());
    const ax = new app.THREE.Vector3();
    const ang = 2 * Math.acos(Math.min(1, Math.abs(r.w)));
    ax.set(r.x, r.y, r.z);
    yawA = { deg: +(ang * 180 / Math.PI).toFixed(2), axis: ax.toArray().map((v) => +v.toFixed(3)) };
  }
  if (samples[0].q && samples[3].q) {
    const q0 = new app.THREE.Quaternion().fromArray(samples[0].q);
    const q1 = new app.THREE.Quaternion().fromArray(samples[3].q);
    const r = q1.clone().multiply(q0.clone().invert());
    const ang = 2 * Math.acos(Math.min(1, Math.abs(r.w)));
    yawB = { deg: +(ang * 180 / Math.PI).toFixed(2) };
  }

  return { clip: clip && { name: clip.name, duration: +clip.duration.toFixed(3), tracks: trackNames.length },
    trackNames, feetBones: feet, samples, moving, movingNames, yawA, yawB, weight: m.idleAction.getEffectiveWeight() };
});
console.log('info', JSON.stringify(info, null, 1));

async function setTime(t) {
  await page.evaluate((tt) => {
    const m = window.__app.mech;
    m.mixer.timeScale = 1;
    m.mixer.setTime(tt);
    m.mixer.timeScale = 0;
    m.idleAction.weight = 1;
  }, t);
  await new Promise((r) => setTimeout(r, 450));
}

async function shot(name, pos, target) {
  await page.evaluate((p, t) => window.__app.setCamera(p, t), pos, target);
  await new Promise((r) => setTimeout(r, 450));
  await page.screenshot({ path: `${OUT}/${name}.png` });
  console.log('shot', name);
}

const front = [-31, 64, 90];
const q34 = [16, 66, 93];
const headCam = [10, 70, 40];

for (const [t, tag] of [[0, '00'], [2.7, '27'], [8.8, '88'], [14.95, '1495']]) {
  await setTime(t);
  await shot(`front-${tag}`, front, [-2, 62, 0]);
}
for (const [t, tag] of [[2.7, '27'], [8.8, '88'], [14.95, '1495']]) {
  await setTime(t);
  await shot(`q34-${tag}`, q34, [-2, 63, 0]);
}
for (const [t, tag] of [[0, '00'], [2.7, '27'], [8.8, '88'], [14.95, '1495']]) {
  await setTime(t);
  await shot(`head-${tag}`, headCam, [0, 66, 0]);
}
for (const [t, tag] of [[0, '00'], [2.7, '27']]) {
  await setTime(t);
  await shot(`hero-${tag}`, [7.7, 48, 81.6], [-13.3, 62, 4.35]);
}

console.log('errors', errors.slice(0, 6));
await browser.close();
