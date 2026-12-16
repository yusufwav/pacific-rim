import fs from 'node:fs';
/* World-space head pose in the bay clips: how far do the visible deform
 * chain and the control chain pitch at the end of BayOpen/BayClose? */
const file = process.argv[2] || 'public/assets/striker-anim.glb';
const buf = fs.readFileSync(file);
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const bin = buf.subarray(20 + jsonLen + 8);
const nodes = json.nodes;
const parent = new Array(nodes.length).fill(-1);
nodes.forEach((n, i) => (n.children || []).forEach((c) => { parent[c] = i; }));
const name = (i) => nodes[i]?.name || `#${i}`;
const CTYPE = { 5126: ['getFloat32', 4], 5123: ['getUint16', 2], 5125: ['getUint32', 4] };
function readAccessor(i) {
  const a = json.accessors[i];
  const bv = json.bufferViews[a.bufferView];
  const [fn, size] = CTYPE[a.componentType];
  const comps = { SCALAR: 1, VEC3: 3, VEC4: 4 }[a.type];
  const stride = bv.byteStride || comps * size;
  const base = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const dv = new DataView(bin.buffer, bin.byteOffset + base, a.count * stride);
  const out = [];
  for (let k = 0; k < a.count; k++) {
    const row = [];
    for (let c = 0; c < comps; c++) row.push(dv[fn](k * stride + c * size, true));
    out.push(row);
  }
  return out;
}
const qMul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
const qAngle = (a, b) => {
  let dot = 0;
  for (let i = 0; i < 4; i++) dot += a[i] * b[i];
  return 2 * Math.acos(Math.min(1, Math.abs(dot))) * 180 / Math.PI;
};
const qRot = (q, v) => {
  const [x, y, z, w] = q;
  const [vx, vy, vz] = v;
  const ix = w * vx + y * vz - z * vy;
  const iy = w * vy + z * vx - x * vz;
  const iz = w * vz + x * vy - y * vx;
  const iw = -x * vx - y * vy - z * vz;
  return [
    ix * w + iw * -x + iy * -z - iz * -y,
    iy * w + iw * -y + iz * -x - ix * -z,
    iz * w + iw * -z + ix * -y - iy * -x,
  ];
};
const clip = (n) => json.animations.find((a) => a.name === n);
const overhead = (i) => {
  const chain = [];
  let k = i;
  while (k >= 0) { chain.push(k); k = parent[k]; }
  return chain;
};
function poseAt(anim, t) {
  const local = new Map();
  const byNode = new Map();
  for (const ch of anim.channels) byNode.set(`${ch.target.node}.${ch.target.path}`, anim.samplers[ch.sampler]);
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    let tr = n.translation ? [...n.translation] : [0, 0, 0];
    let ro = n.rotation ? [...n.rotation] : [0, 0, 0, 1];
    const sc = n.scale ? [...n.scale] : [1, 1, 1];
    const samp = (path) => {
      const s = byNode.get(`${i}.${path}`);
      if (!s) return null;
      const times = readAccessor(s.input).map((v) => v[0]);
      const vals = readAccessor(s.output);
      // clamp at sample time
      let k = 0;
      while (k < times.length - 1 && times[k + 1] <= t) k++;
      return { times, vals, k };
    };
    const r = samp('rotation');
    if (r) ro = r.vals[r.k];
    const p = samp('translation');
    if (p) tr = p.vals[p.k];
    local.set(i, { t: tr, r: ro, s: sc });
  }
  const world = new Map();
  const build = (i) => {
    if (world.has(i)) return world.get(i);
    const l = local.get(i);
    let q = l.r, s = l.s, t = l.t;
    if (parent[i] >= 0) {
      const pw = build(parent[i]);
      q = qMul(pw.r, q);
      const st = qRot(pw.r, [l.t[0] * pw.s[0], l.t[1] * pw.s[1], l.t[2] * pw.s[2]]);
      t = [pw.t[0] + st[0], pw.t[1] + st[1], pw.t[2] + st[2]];
      s = [pw.s[0] * l.s[0], pw.s[1] * l.s[1], pw.s[2] * l.s[2]];
    }
    world.set(i, { t, r: q, s });
    return world.get(i);
  };
  for (let i = 0; i < nodes.length; i++) build(i);
  return world;
}
for (const clipName of ['BayOpen', 'BayClose']) {
  const anim = clip(clipName);
  const maxT = Math.max(...anim.samplers.map((s) => readAccessor(s.input).at(-1)[0]));
  const start = poseAt(anim, 0);
  const end = poseAt(anim, maxT);
  console.log(`\n${clipName} (${maxT.toFixed(2)}s)`);
  for (const target of ['DEF-spine.003', 'DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006', 'Head 1', 'neck', 'MCH-ROT-head', 'head']) {
    const i = nodes.findIndex((n) => n.name === target);
    if (i < 0) { console.log(target, 'missing'); continue; }
    const w0 = start.get(i), w1 = end.get(i);
    // pitch of the local Y axis in world: rotY = R * (0,1,0)
    const rotY = (q) => [
      2 * (q[1] * q[0] + q[3] * q[2]),
      q[3] * q[3] - q[0] * q[0] + q[1] * q[1] - q[2] * q[2],
      2 * (q[2] * q[1] - q[3] * q[0]),
    ];
    const y0 = rotY(w0.r), y1 = rotY(w1.r);
    const pitch0 = Math.atan2(y0[2], Math.hypot(y0[0], y0[1])) * 180 / Math.PI;
    const pitch1 = Math.atan2(y1[2], Math.hypot(y1[0], y1[1])) * 180 / Math.PI;
    console.log(
      target.padEnd(14),
      'world dq', qAngle(w0.r, w1.r).toFixed(2),
      'Ypitch', pitch0.toFixed(2), '->', pitch1.toFixed(2),
      'posY', w0.t[1].toFixed(2), '->', w1.t[1].toFixed(2),
    );
  }
}
console.log('\nIdle world sweep');
{
  const anim = clip('Idle');
  const start = poseAt(anim, 0);
  const targets = ['DEF-spine.003', 'DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006', 'Head 1', 'neck', 'MCH-ROT-head', 'head'];
  const idx = targets.map((t) => nodes.findIndex((n) => n.name === t));
  for (let t = 0; t <= 20; t += 1) {
    const w = poseAt(anim, t);
    const parts = targets.map((target, k) => {
      const i = idx[k];
      if (i < 0) return `${target}=?`;
      return `${target.replace('DEF-spine.', 'D').replace('Head 1', 'Mesh')}=${qAngle(start.get(i).r, w.get(i).r).toFixed(1)}`;
    });
    console.log(`t=${String(t).padStart(2)} ${parts.join(' ')}`);
  }
}
