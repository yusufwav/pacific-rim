import fs from 'node:fs';
/* How much does Idle move hips/spine/legs/neck/head/root? (deviation from
 * first key, quaternion chord) — decides what track-stripping costs at rest. */
const buf = fs.readFileSync(process.argv[2] || 'public/assets/striker-anim.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const binStart = 20 + jsonLen + 8;
const bin = buf.subarray(binStart);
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
function track(anim, nodeName, path) {
  const ni = names.indexOf(nodeName);
  if (ni < 0) return null;
  const ch = anim.channels.find((c) => c.target.node === ni && c.target.path === path);
  if (!ch) return null;
  return readAccessor(anim.samplers[ch.sampler].output);
}
function dev(values) {
  const first = values[0];
  let max = 0;
  for (const v of values) for (let c = 0; c < v.length; c++) max = Math.max(max, Math.abs(v[c] - first[c]));
  return +max.toFixed(4);
}
const anims = Object.fromEntries(json.animations.map((a) => [a.name, a]));
const probes = [
  ['root', 'translation'], ['hips', 'translation'], ['torso', 'translation'],
  ['chest', 'translation'], ['hips', 'rotation'],
  ['torso', 'rotation'], ['chest', 'rotation'],
  ['DEF-spine003', 'rotation'], ['DEF-pelvis.L', 'rotation'],
  ['DEF-thigh.L', 'rotation'], ['DEF-shin.L', 'rotation'], ['DEF-foot.L', 'rotation'],
  ['thigh_fk.L', 'rotation'], ['neck', 'rotation'], ['head', 'rotation'],
  ['ORG-spine', 'rotation'], ['spine_fk.001', 'rotation'],
  ['Bay_Gun00', 'rotation'], ['Bay_Gun03', 'rotation'], ['Bay_Gun05', 'rotation'],
];
for (const [node, path] of probes) {
  const row = [];
  for (const clip of ['Idle', 'BayOpen']) {
    const v = track(anims[clip], node, path);
    row.push(v ? `${clip}: keys=${v.length} dev=${dev(v)}` : `${clip}: MISSING`);
  }
  console.log(`${node}.${path.padEnd(12)} ${row.join('  ')}`);
}
