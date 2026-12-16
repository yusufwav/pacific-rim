import puppeteer from 'puppeteer-core';
/* Live squat check: world deltas closed -> armed for pelvis/hip/knee/foot/toe,
 * head pitch, gun travel; plus track-ownership counts. */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('pageerror', e.message.slice(0, 200)));
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000));

const setup = await page.evaluate(() => {
  const m = window.__app.mech;
  const BODY = /(upper_arm|forearm|hand|shoulder|thumb|f_index|f_middle|f_ring|f_pinky|hips|root|torso|chest|spine|pelvis|neck|ROT-head|thigh|shin|foot|toe|heel)/;
  const nodeOf = (t) => t.name.slice(0, t.name.lastIndexOf('.'));
  const idle = m.idleAction?.getClip();
  const open = m.bayOpenAction?.getClip();
  return {
    idleTracks: idle?.tracks.length,
    idleBodyTracks: idle ? idle.tracks.filter((t) => BODY.test(nodeOf(t))).length : null,
    idleHasHead: idle ? idle.tracks.some((t) => nodeOf(t) === 'head') : null,
    openTracks: open?.tracks.length,
  };
});
console.log('setup', JSON.stringify(setup));

const sample = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const byName = (want) => {
    let hit = null;
    m.root.traverse((o) => {
      if (hit) return;
      if ((o.name || '').replace(/\./g, '') === want) hit = o;
    });
    return hit;
  };
  const pos = (want) => {
    const o = byName(want);
    return o ? o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)) : null;
  };
  const head = byName('head');
  const hq = head ? head.getWorldQuaternion(new THREE.Quaternion()) : null;
  const fwd = hq ? new THREE.Vector3(0, 0, -1).applyQuaternion(hq) : null;
  return {
    pelvis: pos('DEF-pelvisL'), hip: pos('DEF-thighL'), knee: pos('DEF-shinL'),
    foot: pos('DEF-footL'), toe: pos('DEF-toeL'), headPos: pos('head'),
    headFwd: fwd ? fwd.toArray().map((v) => +v.toFixed(3)) : null,
    hand: pos('DEF-handL'), gun: pos('Bay_Gun01'),
    bayT: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
  };
});
const before = await sample();
console.log('before', JSON.stringify(before));
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3500));
const after = await sample();
console.log('after ', JSON.stringify(after));
const d3 = (a, b) => (a && b ? a.map((v, i) => +(v - b[i]).toFixed(2)) : null);
const dist = (a, b) => (a && b ? +Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]).toFixed(2) : null);
console.log('deltas', JSON.stringify({
  pelvis: d3(after.pelvis, before.pelvis), hip: d3(after.hip, before.hip),
  knee: d3(after.knee, before.knee), foot: d3(after.foot, before.foot),
  toe: d3(after.toe, before.toe), headPos: d3(after.headPos, before.headPos),
  headFwdBefore: before.headFwd, headFwdAfter: after.headFwd,
  dists: {
    foot: dist(after.foot, before.foot), toe: dist(after.toe, before.toe),
    pelvis: dist(after.pelvis, before.pelvis), knee: dist(after.knee, before.knee),
    hand: dist(after.hand, before.hand), gun: dist(after.gun, before.gun),
  },
}));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/v4-live-armed.png' });
await browser.close();
