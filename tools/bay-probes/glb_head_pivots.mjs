import fs from 'node:fs';
import * as THREE from 'three';
/* Bind-pose world positions of the control head vs the deform head chain. */
const buf = fs.readFileSync(process.argv[2] || 'public/assets/striker-anim.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const nodes = json.nodes;
const parent = new Array(nodes.length).fill(-1);
nodes.forEach((n, i) => (n.children || []).forEach((c) => { parent[c] = i; }));
const name = (i) => nodes[i]?.name || `#${i}`;
const world = new THREE.Matrix4();
const local = new THREE.Matrix4();
const pos = new THREE.Vector3();
const q = new THREE.Quaternion();
const s = new THREE.Vector3();
function makeLocal(n) {
  pos.set(...(n.translation || [0, 0, 0]));
  q.set(...(n.rotation || [0, 0, 0, 1]));
  s.set(...(n.scale || [1, 1, 1]));
  return new THREE.Matrix4().compose(pos, q, s);
}
for (const target of ['Head 1', 'DEF-spine.003', 'DEF-spine.004', 'DEF-spine.005', 'DEF-spine.006', 'neck', 'MCH-ROT-head', 'head', 'chest']) {
  const idx = nodes.findIndex((n) => n.name === target);
  if (idx < 0) { console.log(target, 'missing'); continue; }
  world.identity();
  let k = idx;
  const chain = [];
  while (k >= 0) { chain.push(k); k = parent[k]; }
  for (let i = chain.length - 1; i >= 0; i--) world.multiply(makeLocal(nodes[chain[i]]));
  const p = new THREE.Vector3().setFromMatrixPosition(world);
  const qq = new THREE.Quaternion().setFromRotationMatrix(world);
  console.log(target.padEnd(14), 'world', p.toArray().map((v) => +v.toFixed(2)), 'quat', qq.toArray().map((v) => +v.toFixed(3)));
}
