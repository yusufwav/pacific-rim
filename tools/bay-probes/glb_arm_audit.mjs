import fs from 'node:fs';
/* Audit the shipped GLB: which arm bones exist, which are skin joints,
 * and what the bay clips actually animate. */
const buf = fs.readFileSync('public/assets/striker-anim.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const names = json.nodes.map((n) => n.name || '(unnamed)');
const nodeIndex = new Map(names.map((n, i) => [n, i]));
const parentOf = new Map();
json.nodes.forEach((n, i) => (n.children || []).forEach((c) => parentOf.set(c, i)));

const armRe = /arm|hand|finger|thumb|index|middle|ring|pinky/i;
const armNodes = names.filter((n) => armRe.test(n));
console.log('--- arm-ish nodes ---');
for (const n of armNodes) {
  const i = nodeIndex.get(n);
  console.log(`${i}\t${n}\tchildren=${(json.nodes[i].children || []).length}\tskin=${json.nodes[i].skin ?? '-'}`);
}
console.log('--- skins ---');
(json.skins || []).forEach((s, si) => {
  const joints = s.joints.map((j) => names[j]);
  console.log(`skin ${si}: ${joints.length} joints, skeleton=${s.skeleton != null ? names[s.skeleton] : '-'}`);
  console.log('  arm joints:', joints.filter((n) => armRe.test(n)).join(', ') || '(none)');
});
console.log('--- animations ---');
for (const a of json.animations || []) {
  const targets = a.channels.map((c) => ({
    node: names[c.target.node],
    path: c.target.path,
  }));
  const arm = targets.filter((t) => armRe.test(t.node));
  console.log(`${a.name}: ${a.channels.length} channels, ${arm.length} arm channels`);
  console.log('  arm targets:', [...new Set(arm.map((t) => t.node))].join(', ') || '(none)');
  const paths = [...new Set(arm.map((t) => t.path))];
  console.log('  paths:', paths.join(', ') || '-');
}
