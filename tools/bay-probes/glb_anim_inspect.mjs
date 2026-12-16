import fs from 'node:fs';

const file = process.argv[2];
const buf = fs.readFileSync(file);
if (buf.toString('utf8', 0, 4) !== 'glTF') throw new Error('not glb');
const jsonLen = buf.readUInt32LE(12);
const jsonType = buf.readUInt32LE(16);
if (jsonType !== 0x4e4f534a) throw new Error('no json chunk');
const gltf = JSON.parse(buf.toString('utf8', 20, 20 + jsonLen));

const nodes = gltf.nodes || [];
const anims = gltf.animations || [];
console.log('file', file, 'bytes', buf.length);
console.log('nodes', nodes.length, 'meshes', (gltf.meshes || []).length, 'skins', (gltf.skins || []).length);
console.log('animations', anims.length);
for (const a of anims) {
  const targets = new Map();
  const paths = new Map();
  for (const ch of a.channels || []) {
    const n = nodes[ch.target.node]?.name ?? `#${ch.target.node}`;
    targets.set(n, (targets.get(n) || 0) + 1);
    paths.set(ch.target.path, (paths.get(ch.target.path) || 0) + 1);
  }
  const names = [...targets.keys()].sort();
  console.log('\n--', a.name, 'channels', a.channels.length, 'samplers', a.samplers.length);
  console.log('paths', Object.fromEntries(paths));
  console.log('unique nodes', names.length);
  console.log('node names', names.slice(0, 60).join(' | '), names.length > 60 ? '...' : '');
  // peak key count
  let maxKeys = 0, minKeys = Infinity;
  for (const s of a.samplers || []) {
    const acc = gltf.accessors[s.input];
    if (!acc) continue;
    maxKeys = Math.max(maxKeys, acc.count);
    minKeys = Math.min(minKeys, acc.count);
  }
  console.log('keys min/max', minKeys, maxKeys);
}
