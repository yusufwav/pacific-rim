import fs from 'node:fs';
/* Inspect the Idle head rotation track: per-second quats and angle vs frame 0.
 * Usage: node tools/bay-probes/glb_head_track.mjs [file.glb] */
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
const headIndex = names.indexOf('head');
console.log('head node index', headIndex, 'name', names[headIndex]);
for (const anim of json.animations) {
  const ch = anim.channels.find((c) => c.target.node === headIndex && c.target.path === 'rotation');
  if (!ch) { console.log(anim.name, 'no head rotation'); continue; }
  const sm = anim.samplers[ch.sampler];
  const q = readAccessor(sm.output);
  const t = readAccessor(sm.input);
  const dot = (a, b) => Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]);
  let maxAngle = 0, maxAt = 0;
  for (let k = 0; k < q.length; k++) {
    const a = 2 * Math.acos(Math.min(1, dot(q[0], q[k]))) * 180 / Math.PI;
    if (a > maxAngle) { maxAngle = a; maxAt = t[k][0]; }
  }
  console.log(anim.name, 'keys', q.length, 'dur', t[t.length - 1][0].toFixed(2), 'maxAngle', maxAngle.toFixed(1), 'at', maxAt.toFixed(2));
  for (let s = 0; s < Math.ceil(t[t.length - 1][0]); s++) {
    let k = 0;
    while (k + 1 < t.length && t[k + 1][0] < s) k++;
    const a = 2 * Math.acos(Math.min(1, dot(q[0], q[k]))) * 180 / Math.PI;
    console.log(`  t=${String(s).padStart(2)}s q=${q[k].map((v) => v.toFixed(3)).join(',')} angle=${a.toFixed(1)}`);
  }
}
