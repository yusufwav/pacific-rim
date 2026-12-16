import fs from 'node:fs';
/* Compare FK-control vs DEF-skin bone values across clips in the GLB.
 * If BayOpen animates the FK controls but NOT the DEF bones, the browser
 * can never see the brace (glTF has no constraints). */
const buf = fs.readFileSync('public/assets/striker-anim.glb');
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
  const s = anim.samplers[ch.sampler];
  return { times: readAccessor(s.input).map((r) => +r[0].toFixed(3)), values: readAccessor(s.output) };
}
function range(values) {
  // max component-wise deviation from the first key
  const first = values[0];
  let max = 0;
  for (const v of values) for (let c = 0; c < v.length; c++) max = Math.max(max, Math.abs(v[c] - first[c]));
  return +max.toFixed(4);
}
function fmt(v) { return v.map((x) => +x.toFixed(3)); }

const anims = Object.fromEntries(json.animations.map((a) => [a.name, a]));
const probes = [
  ['upper_arm_fk.L', 'rotation'],
  ['forearm_fk.L', 'rotation'],
  ['hand_fk.L', 'rotation'],
  ['DEF-upper_arm.L', 'rotation'],
  ['DEF-forearm.L', 'rotation'],
  ['DEF-hand.L', 'rotation'],
  ['f_index.01.L', 'rotation'],
  ['DEF-f_index.01.L', 'rotation'],
  ['Bay_Gun01', 'translation'],
];
for (const [node, path] of probes) {
  console.log(`\n=== ${node} . ${path} ===`);
  for (const [clip, anim] of Object.entries(anims)) {
    const t = track(anim, node, path);
    if (!t) { console.log(`${clip}: MISSING`); continue; }
    console.log(
      `${clip.padEnd(8)} keys=${String(t.times.length).padStart(3)} t=${t.times[0]}..${t.times.at(-1)}` +
      ` first=${JSON.stringify(fmt(t.values[0]))} last=${JSON.stringify(fmt(t.values.at(-1)))} dev=${range(t.values)}`
    );
  }
}
/* Does BayOpen hold a static value for the whole clip on these bones? */
const open = anims.BayOpen;
for (const node of ['DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-hand.L']) {
  const t = track(open, node, 'rotation');
  console.log(`BayOpen ${node} unique keys:`, new Set(t.values.map((v) => v.map((x) => x.toFixed(4)).join(','))).size);
}
