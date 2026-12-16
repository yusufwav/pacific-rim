import fs from 'node:fs';
/* Head-chain track audit: what do Idle / BayOpen / BayClose do to the bones
 * that actually carry the visible Head 1 mesh? */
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
const chain = ['DEF-spine.003', 'DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006', 'neck', 'MCH-ROT-head', 'head', 'chest', 'torso', 'MCH-spine.004', 'MCH-spine.005', 'ORG-spine.004', 'ORG-spine.005', 'ORG-spine.006'];
for (const node of chain) {
  const ni = names.indexOf(node);
  if (ni < 0) { console.log(node, 'MISSING NODE'); continue; }
  const parts = [];
  for (const clip of ['Idle', 'BayOpen', 'BayClose']) {
    const anim = json.animations.find((a) => a.name === clip);
    const ch = anim?.channels.find((c) => c.target.node === ni && c.target.path === 'rotation');
    if (!ch) { parts.push(`${clip}: no rot`); continue; }
    const v = readAccessor(anim.samplers[ch.sampler].output);
    const first = v[0];
    const last = v[v.length - 1];
    const qa = (a, b) => {
      const dot = Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]);
      return 2 * Math.acos(Math.min(1, dot)) * 180 / Math.PI;
    };
    let max = 0;
    for (const q of v) max = Math.max(max, qa(first, q));
    parts.push(`${clip}: keys=${v.length} max=${max.toFixed(1)} endDelta=${qa(first, last).toFixed(1)}`);
  }
  console.log(node.padEnd(16), parts.join(' | '));
}
