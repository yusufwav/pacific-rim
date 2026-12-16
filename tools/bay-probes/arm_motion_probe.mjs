import puppeteer from 'puppeteer-core';
/* Measure real arm motion live + which arm tracks Idle still owns. */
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
  const app = window.__app, m = app.mech;
  const ARM = /(upper_arm|forearm|hand|shoulder|thumb|f_index|f_middle|f_ring|f_pinky)/;
  const nodeOf = (t) => t.name.slice(0, t.name.lastIndexOf('.'));
  const idle = m.idleAction?.getClip();
  const open = m.bayOpenAction?.getClip();
  const idleArm = idle ? idle.tracks.filter((t) => ARM.test(nodeOf(t))) : [];
  const idleArmGroups = {};
  for (const t of idleArm) {
    const n = nodeOf(t);
    const key = n.replace(/[LR]$/, '').replace(/[LR](?=\d|$)/, '');
    idleArmGroups[key] = (idleArmGroups[key] || 0) + 1;
  }
  return {
    idleTracks: idle?.tracks.length,
    idleArmTracks: idleArm.length,
    idleArmSample: [...new Set(idleArm.map((t) => nodeOf(t)))].slice(0, 12),
    openTracks: open?.tracks.length,
    openArmTracks: open ? open.tracks.filter((t) => ARM.test(nodeOf(t))).length : 0,
  };
});
console.log('setup', JSON.stringify(setup, null, 1));

const sample = () => page.evaluate(() => {
  const app = window.__app, m = app.mech, THREE = app.THREE;
  m.root.updateMatrixWorld(true);
  const byName = (want) => {
    let hit = null;
    m.root.traverse((o) => {
      if (hit) return;
      const n = (o.name || '').replace(/\./g, '');
      if (n === want) hit = o;
    });
    return hit;
  };
  const pos = (want) => {
    const o = byName(want);
    return o ? o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(2)) : null;
  };
  return {
    idleT: +m.idleAction.time.toFixed(2),
    bayT: m.bayOpenAction ? +m.bayOpenAction.time.toFixed(2) : null,
    bayW: m.bayOpenAction ? +m.bayOpenAction.getEffectiveWeight().toFixed(2) : null,
    idleW: +m.idleAction.getEffectiveWeight().toFixed(2),
    handDEF: pos('DEF-handL'),
    handFK: pos('hand_fkL'),
    forearmDEF: pos('DEF-forearmL'),
    upperDEF: pos('DEF-upper_armL'),
    indexTip: pos('DEF-f_index03L'),
    gun: pos('Bay_Gun01'),
  };
});
const before = await sample();
console.log('before', JSON.stringify(before));
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3500));
const after = await sample();
console.log('after ', JSON.stringify(after));
const dist = (a, b) => (a && b ? +Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]).toFixed(2) : null);
console.log('deltas', JSON.stringify({
  handDEF: dist(before.handDEF, after.handDEF),
  handFK: dist(before.handFK, after.handFK),
  forearmDEF: dist(before.forearmDEF, after.forearmDEF),
  upperDEF: dist(before.upperDEF, after.upperDEF),
  indexTip: dist(before.indexTip, after.indexTip),
  gun: dist(before.gun, after.gun),
}));
await page.screenshot({ path: 'C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/arm-brace-diagnostic.png' });
await browser.close();
