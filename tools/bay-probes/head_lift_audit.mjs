import puppeteer from 'puppeteer-core';
/* Per-frame head lift audit: is the mixer rewriting the head quaternion before
 * each setHeadLift(), or is the offset accumulating? */
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await puppeteer.launch({
  executablePath: EDGE, headless: true, protocolTimeout: 600000,
  args: ['--enable-gpu', '--use-angle=d3d11', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', '--window-size=1280,800'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
await page.goto('http://localhost:5173/', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.waitForFunction('window.__ready === true', { timeout: 240000 });
await new Promise((r) => setTimeout(r, 9000));
await page.click('#bay-btn');
await new Promise((r) => setTimeout(r, 3300));

console.log('meta', JSON.stringify(await page.evaluate(() => {
  const m = window.__app.mech;
  const chain = [];
  let o = m.headBone;
  while (o && chain.length < 8) { chain.push(o.name); o = o.parent; }
  const same = [];
  m.root.traverse((n) => { if (n.name === 'head') same.push({ type: n.type, isBone: !!n.isBone, parent: n.parent?.name }); });
  return {
    headName: m.headBone.name,
    chain,
    same,
    idleTracks: m.idleAction.getClip().tracks.filter((t) => t.name.startsWith('head')).map((t) => t.name),
    idleRunning: m.idleAction.isRunning(),
    idleWeight: m.idleAction.getEffectiveWeight(),
    bayWeight: m.bayOpenAction.getEffectiveWeight(),
    bayRunning: m.bayOpenAction.isRunning(),
    bayTime: m.bayOpenAction.time,
  };
})));

await page.evaluate(() => {
  const m = window.__app.mech;
  const orig = m.setHeadLift.bind(m);
  window.__origLift = orig;
  window.__log = [];
  m.setHeadLift = (a) => {
    const before = m.headBone.quaternion.clone();
    const beforeWorld = m.headBone.getWorldQuaternion(new window.__app.THREE.Quaternion());
    orig(a);
    const after = m.headBone.quaternion.clone();
    window.__log.push({
      t: performance.now(),
      a: +a.toFixed(3),
      idle: +m.idleAction.time.toFixed(3),
      before: before.toArray().map((v) => +v.toFixed(4)),
      after: after.toArray().map((v) => +v.toFixed(4)),
      beforeWorld: beforeWorld.toArray().map((v) => +v.toFixed(4)),
    });
    if (window.__log.length > 120) window.__log.shift();
  };
});
await new Promise((r) => setTimeout(r, 1200));
const audit = await page.evaluate(() => {
  const log = window.__log.slice(-90);
  const qa = (a, b) => {
    const dot = Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]);
    return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
  };
  const rows = [];
  for (let i = 1; i < log.length; i++) {
    rows.push({
      dIdle: +(log[i].idle - log[i - 1].idle).toFixed(3),
      beforeMove: qa(log[i - 1].before, log[i].before),
      afterMove: qa(log[i - 1].after, log[i].after),
      liftStep: qa(log[i].before, log[i].after),
      a: log[i].a,
    });
  }
  const first = rows.slice(0, 12);
  const last = rows.slice(-12);
  return {
    n: log.length,
    first,
    last,
    maxBeforeMove: Math.max(...rows.map((r) => r.beforeMove)),
    maxAfterMove: Math.max(...rows.map((r) => r.afterMove)),
    avgLiftStep: +(rows.reduce((s, r) => s + r.liftStep, 0) / rows.length).toFixed(2),
  };
});
console.log('audit', JSON.stringify(audit, null, 1));

// disable the lift entirely: head should follow the Idle track smoothly
await page.evaluate(() => { window.__app.mech.setHeadLift = () => {}; });
const idleSamples = [];
for (let i = 0; i < 5; i++) {
  await new Promise((r) => setTimeout(r, 400));
  idleSamples.push(await page.evaluate(() => {
    const m = window.__app.mech;
    return { idle: +m.idleAction.time.toFixed(3), q: m.headBone.quaternion.toArray().map((v) => +v.toFixed(4)) };
  }));
}
console.log('idle-only', JSON.stringify(idleSamples));
const qa = (a, b) => {
  const dot = Math.abs(a.reduce((s, v, i) => s + v * b[i], 0));
  return +(2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI).toFixed(2);
};
console.log('idle-only moves', idleSamples.slice(1).map((s, i) => qa(idleSamples[i].q, s.q)));

await page.evaluate(() => { window.__app.mech.setHeadLift = window.__origLift; });
await new Promise((r) => setTimeout(r, 400));
console.log('restored', JSON.stringify(await page.evaluate(() => {
  const m = window.__app.mech;
  return { idle: +m.idleAction.time.toFixed(2), q: m.headBone.quaternion.toArray().map((v) => +v.toFixed(4)), a: 1 };
})));
await browser.close();
