import fs from 'node:fs';
/* Which nodes/meshes hang off the animated `head` bone, and what do the
 * head/visor meshes actually inherit? */
const buf = fs.readFileSync(process.argv[2] || 'public/assets/striker-anim.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const nodes = json.nodes;
const parent = new Array(nodes.length).fill(-1);
nodes.forEach((n, i) => (n.children || []).forEach((c) => { parent[c] = i; }));
const name = (i) => nodes[i]?.name || `#${i}`;
const chain = (i) => {
  const out = [];
  let k = i;
  while (k >= 0 && out.length < 14) { out.push(name(k)); k = parent[k]; }
  return out.join(' < ');
};
console.log('head index', nodes.findIndex((n) => n.name === 'head'));
for (let i = 0; i < nodes.length; i++) {
  const n = nodes[i];
  const nm = n.name || '';
  if (/head|visor|face|helmet/i.test(nm) && (n.mesh !== undefined || n.skin !== undefined)) {
    console.log(`${nm.padEnd(28)} mesh=${n.mesh} skin=${n.skin} parent=${parent[i] >= 0 ? name(parent[i]) : '-'}`);
    console.log('   chain:', chain(i));
  }
}
const headIdx = nodes.findIndex((n) => n.name === 'head');
console.log('--- children of head ---');
for (const c of nodes[headIdx].children || []) {
  console.log(name(c), 'mesh=', nodes[c].mesh, 'skin=', nodes[c].skin);
}
console.log('--- children of MCH-ROT-head ---');
const rot = nodes.findIndex((n) => n.name === 'MCH-ROT-head');
for (const c of nodes[rot].children || []) {
  console.log(name(c), 'mesh=', nodes[c].mesh, 'skin=', nodes[c].skin);
}
console.log('--- children of neck ---');
const neck = nodes.findIndex((n) => n.name === 'neck');
for (const c of nodes[neck].children || []) {
  console.log(name(c), 'mesh=', nodes[c].mesh, 'skin=', nodes[c].skin);
}
