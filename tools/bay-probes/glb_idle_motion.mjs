import fs from 'node:fs';
/* What does the shipped Idle clip actually animate? Sorted by max deviation
 * from the first key (degrees for quats, world-ish units for translations). */
const buf = fs.readFileSync(process.argv[2] || 'public/assets/striker-anim.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const bin = buf.subarray(20 + jsonLen + 8);
const names = json.nodes.map((n) => n.name || '(unnamed)');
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
const anim = json.animations.find((a) => a.name === 'Idle');
if (!anim) throw new Error('no Idle');
const rows = [];
for (const ch of anim.channels) {
  const node = names[ch.target.node];
  const nodeIndex = ch.target.node;
  const sm = anim.samplers[ch.sampler];
  const v = readAccessor(sm.output);
  const first = v[0];
  let max = 0;
  let angle = 0;
  for (const q of v) {
    for (let c = 0; c < q.length; c++) max = Math.max(max, Math.abs(q[c] - first[c]));
    if (ch.target.path === 'rotation') {
      const dot = Math.abs(q[0] * first[0] + q[1] * first[1] + q[2] * first[2] + q[3] * first[3]);
      angle = Math.max(angle, 2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI);
    }
  }
  rows.push({ node, nodeIndex, path: ch.target.path, keys: v.length, max: +max.toFixed(4), angle: +angle.toFixed(2) });
}
rows.sort((a, b) => (b.path === 'rotation' ? b.angle : b.max) - (a.path === 'rotation' ? a.angle : a.max));
console.log('Idle channels', rows.length);
for (const r of rows.slice(0, 30)) {
  console.log(`${r.node.padEnd(26)} ${r.path.padEnd(11)} keys=${String(r.keys).padEnd(4)} max=${String(r.max).padEnd(7)} angle=${r.angle}`);
}
const moving = rows.filter((r) => (r.path === 'rotation' ? r.angle > 0.5 : r.max > 0.01));
console.log('channels moving >0.5deg / >0.01u:', moving.length);
