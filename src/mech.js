import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/* Vite injects BASE_URL ('/' in dev, '/striker-eureka/' on GitHub Pages).
 * Merging it into the URLs keeps runtime asset fetches correct under a subpath. */
const BASE = import.meta.env.BASE_URL;
const RIM_COLOR = 0xb9d0dc;const SCAN_COLOR = new THREE.Color(0.225, 0.05, 0);
const HEAD_LIFT_AXIS = new THREE.Vector3(1, 0, 0); // servo parent space (= mech X at bind)
const HEAD_LIFT_RAD = THREE.MathUtils.degToRad(-10); // negative = visor up
const desatCache = new Map();
const visorCache = new Map();

/* Luminance mask from the body albedo: lets the faceplate keep its panel
 * detail instead of reading as a flat orange sticker. */
function visorGlowTexture(tex) {
  if (!tex || !tex.image || !tex.image.width) return null;
  if (visorCache.has(tex.uuid)) return visorCache.get(tex.uuid);

  const img = tex.image;
  const S = 256;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const ctx = c.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, S, S);
  const data = ctx.getImageData(0, 0, S, S);
  const px = data.data;
  for (let i = 0; i < px.length; i += 4) {
    const l = (px[i] * 0.299 + px[i + 1] * 0.587 + px[i + 2] * 0.114) / 255;
    const v = Math.min(1, 0.34 + Math.pow(l, 0.6) * 0.66) * 255;
    px[i] = v;
    px[i + 1] = v;
    px[i + 2] = v;
  }
  ctx.putImageData(data, 0, 0);

  const out = new THREE.CanvasTexture(c);
  out.colorSpace = THREE.SRGBColorSpace;
  out.minFilter = THREE.LinearFilter;
  out.magFilter = THREE.LinearFilter;
  out.wrapS = tex.wrapS;
  out.wrapT = tex.wrapT;
  out.flipY = tex.flipY;
  out.anisotropy = tex.anisotropy;
  visorCache.set(tex.uuid, out);
  return out;
}

function desaturateTexture(tex, amount) {
  if (!tex || !tex.image || !tex.image.width) return tex;
  const key = tex.uuid + ':' + amount;
  if (desatCache.has(key)) return desatCache.get(key);

  const img = tex.image;
  const MAX = 1024;
  const scale = Math.min(1, MAX / Math.max(img.width, img.height));
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(img.width * scale));
  c.height = Math.max(1, Math.round(img.height * scale));
  const ctx = c.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, 0, 0, c.width, c.height);
  const data = ctx.getImageData(0, 0, c.width, c.height);
  const px = data.data;
  for (let i = 0; i < px.length; i += 4) {
    const l = px[i] * 0.299 + px[i + 1] * 0.587 + px[i + 2] * 0.114;
    px[i] += (l - px[i]) * amount;
    px[i + 1] += (l - px[i + 1]) * amount;
    px[i + 2] += (l - px[i + 2]) * amount;
  }
  ctx.putImageData(data, 0, 0);

  const out = new THREE.CanvasTexture(c);
  out.colorSpace = tex.colorSpace;
  out.wrapS = tex.wrapS;
  out.wrapT = tex.wrapT;
  out.flipY = tex.flipY;
  out.anisotropy = tex.anisotropy;
  desatCache.set(key, out);
  return out;
}

/* ------------------------------------------------------------------ *
 *  Striker Eureka loader + look-dev
 * ------------------------------------------------------------------ */

/* Animated variant (skinned, Idle loop; built by tools/build_idle.py).
 * Set false to revert instantly to the static model — the flag is the only
 * switch, and a failed animated load also falls back to the static path. */
const USE_IDLE_ANIM = true;
/* Versioned so browsers fetch the new bay GLB instead of a cached earlier
 * build under the same URL. Bump the query whenever striker-anim.glb changes. */
const ANIM_URL = `${BASE}assets/striker-anim.glb?v=ph18gun20`;

export async function loadMech({ onProgress }) {
  const draco = new DRACOLoader().setDecoderPath(`${BASE}draco/`);
  const loader = new GLTFLoader().setDRACOLoader(draco);

  // fetch the wire overlay while the hero mesh downloads; it only depends on
  // its own GLB, so there is no reason to wait for the first file to finish
  const wirePromise = loader.loadAsync(`${BASE}assets/striker-wire.glb`);
  let gltf = null;
  let mixer = null;
  let idleAction = null;
  let bayOpenAction = null;
  let bayCloseAction = null;
  if (USE_IDLE_ANIM) {
    try {
      gltf = await loader.loadAsync(ANIM_URL, (e) => {
        if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total);
      });
      mixer = new THREE.AnimationMixer(gltf.scene);

      // Capture the bind pose before any action plays. The bay clips are
      // exported as absolute local transforms; convert them into additive
      // deltas so they can layer over the full Idle action (see below).
      const bind = new Map();
      gltf.scene.traverse((o) => {
        // first wins: the Bay door bone and its mesh child share a name
        // ("Bay_Door.R" x2); the bone is visited first and is the node the
        // tracks bind to. Taking the child's bind instead would leave the
        // door ~0.9° off at both ends of its travel.
        if (!o.name || bind.has(o.name)) return;
        bind.set(o.name, {
          position: o.position.clone(),
          quaternion: o.quaternion.clone(),
          scale: o.scale.clone(),
        });
      });
      const additiveTrack = (track) => {
        const dot = track.name.lastIndexOf('.');
        const node = track.name.slice(0, dot);
        const prop = track.name.slice(dot + 1);
        const base = bind.get(node);
        if (!base) return null;
        const src = track.values;
        const out = new Float32Array(src.length);
        if (prop === 'quaternion') {
          // additive quaternion = bind^-1 * clip (three multiplies base * add)
          const inv = base.quaternion.clone().invert();
          const q = new THREE.Quaternion();
          for (let i = 0; i < src.length; i += 4) {
            q.fromArray(src, i).premultiply(inv);
            q.toArray(out, i);
          }
        } else if (prop === 'position' || prop === 'scale') {
          const ref = prop === 'position' ? base.position : base.scale;
          for (let i = 0; i < src.length; i += 3) {
            out[i] = src[i] - ref.x;
            out[i + 1] = src[i + 1] - ref.y;
            out[i + 2] = src[i + 2] - ref.z;
          }
        } else {
          return null;
        }
        return new track.constructor(track.name, track.times, out);
      };
      // The visible head/neck chain lives on DEF-spine.* (Head 1 is a rigid
      // child of DEF-spine.006), not on the `head` control. Keep the full Idle
      // so the look-around and subtle breathing actually reach the skin; only
      // the Bay_* bones stay exclusive to the bay actions.
      const isBayBodyNode = (node) =>
        /(upper_arm|forearm|hand|shoulder|thumb|f_index|f_middle|f_ring|f_pinky|hips|root|torso|chest|spine|pelvis|neck|ROT-head|thigh|shin|foot|toe|heel)/.test(node);
      const clip = THREE.AnimationClip.findByName(gltf.animations, 'Idle');
      if (clip) {
        const idleTracks = clip.tracks.filter((t) => {
          const node = t.name.slice(0, t.name.lastIndexOf('.'));
          return !node.startsWith('Bay_');
        });
        idleAction = mixer.clipAction(new THREE.AnimationClip('Idle', clip.duration, idleTracks));
        idleAction.setLoop(THREE.LoopRepeat, Infinity);
        idleAction.play();
        // Bay clips are absolute exports of every bone. Rebuild them as
        // additive deltas against the bind pose so the bay brace/squat is
        // welded on top of Idle instead of averaging with it. Idle keeps
        // driving the whole body (including the visible DEF-spine head chain),
        // and the bay still owns doors/guns/arms/body.
        const bayAction = (name) => {
          const c = THREE.AnimationClip.findByName(gltf.animations, name);
          if (!c) return null;
          const tracks = c.tracks
            .filter((t) => {
              const node = t.name.slice(0, t.name.lastIndexOf('.'));
              // GLTFLoader strips '.' from some node names in track names
              // ("Bay_Door.R" -> "Bay_DoorR.quaternion"); accept both forms.
              // Bay_GunNN bones (per-launcher pop-out) have no dot to strip.
              return node === 'Bay_Door.R' || node === 'Bay_Door.L'
                || node === 'Bay_DoorR' || node === 'Bay_DoorL'
                || node.startsWith('Bay_Gun') || isBayBodyNode(node);
            })
            .map(additiveTrack)
            .filter(Boolean);
          if (!tracks.length) {
            console.warn('no Bay tracks matched in', name, c.tracks.slice(0, 3).map((t) => t.name));
            return null;
          }
          const a = mixer.clipAction(new THREE.AnimationClip(name, c.duration, tracks));
          a.blendMode = THREE.AdditiveAnimationBlendMode;
          a.setLoop(THREE.LoopOnce, 1);
          a.clampWhenFinished = true;
          return a;
        };
        bayOpenAction = bayAction('BayOpen');
        bayCloseAction = bayAction('BayClose');
      } else {
        mixer = null;
      }
    } catch (err) {
      console.warn('striker-anim.glb failed, falling back to static model', err);
      gltf = null;
      mixer = null;
      idleAction = null;
      bayOpenAction = null;
      bayCloseAction = null;
    }
  }
  if (!gltf) {
    gltf = await loader.loadAsync(`${BASE}assets/striker.glb`, (e) => {
      if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total);
    });
  }

  const group = new THREE.Group();
  group.name = 'striker';

  const root = gltf.scene;
  group.add(root);

  const mats = new Map();
  const meshes = [];

  root.traverse((o) => {
    if (!o.isMesh) return;
    meshes.push(o);
    const m = o.material;
    if (!mats.has(m.uuid)) {
      mats.set(m.uuid, m);
      styleMaterial(m);
    }
  });

  // a little life: the head looks out to frame-right (static path only;
  // the animated rig drives the head bone itself)
  const head = root.getObjectByName('Head 1') || root.getObjectByName('Head_1');
  if (head && !mixer) {
    head.rotation.y += 0.16;
    head.rotation.x -= 0.03;
  }
  // The bay's end pose keeps the visible head level while the body squats, and
  // the rig has two parallel head chains: the `head` control (which carries the
  // visor light) and the deform chain whose last bone `DEF-spine.006` carries
  // the visible Head 1 mesh / head skin. The Idle look-around is baked into
  // both. Insert a servo above each chain so the bay lift layers on top of Idle
  // without rewriting either chain's tracks; the two pivots coincide at the
  // head base. A post-mixer premultiply would be re-added on any frame where
  // the mixer does not rewrite the bone, slowly accumulating.
  const headBone = (() => {
    const o = root.getObjectByName('head');
    return o && o.isBone ? o : null;
  })();
  const deformHeadBone = (() => {
    const o = root.getObjectByName('DEF-spine006') || root.getObjectByName('DEF-spine.006');
    return o && o.isBone ? o : null;
  })();
  const makeServo = (bone, name) => {
    if (!bone || !bone.parent) return null;
    const servo = new THREE.Group();
    servo.name = name;
    bone.parent.add(servo);
    servo.add(bone);
    return servo;
  };
  const headLiftNode = makeServo(headBone, 'HeadLiftServo');
  const headDeformLiftNode = makeServo(deformHeadBone, 'HeadDeformLiftServo');

  /* Spine1/Spine2 are the segmented waist/torso plates. In Blender they
   * follow the torso via a SurfaceDeform onto the skinned foil, but the
   * export prep baked that deform at frame 1 and cleared the modifier, so
   * in the GLB they are static meshes under the armature root — no skin,
   * no bone parent. They therefore never follow the torso: when the bay
   * squat drops/pitches the chest and pelvis, the plates stay upright at
   * standing height around them. Rigid-attach each plate to the DEF-spine
   * bone at its height; attach() preserves the bind world transform, so
   * the standing pose is unchanged and the plates pitch/drop with the
   * squat (and settle back to bind when standing). The skinned foil above
   * them still bends smoothly underneath. */
  group.updateMatrixWorld(true);
  const attachSpinePlate = (meshName, boneNames) => {
    const mesh = root.getObjectByName(meshName);
    const bone = boneNames.map((n) => root.getObjectByName(n)).find((o) => o && o.isBone);
    if (mesh && bone) bone.attach(mesh);
  };
  attachSpinePlate('Spine1', ['DEF-spine001', 'DEF-spine.001']);
  attachSpinePlate('Spine2', ['DEF-spine002', 'DEF-spine.002']);

  // points on the armour for rain impacts (sampled before the merge)
  group.updateMatrixWorld(true);
  const splashPoints = sampleSurfacePoints(group, meshes, 3200, !!mixer);

  // Static path: 122 separate meshes share 5 materials; bake their node
  // transforms and merge them so each material costs one draw call instead
  // of dozens. The skinned path must keep meshes/skeleton intact, so it
  // skips the merge (more draw calls, still real-time).
  const drawMeshes = mixer ? meshes : mergeMeshes(group, meshes);

  addWireOverlay(group, await wirePromise);

  return {
    group,
    root,
    meshes: drawMeshes,
    materials: [...mats.values()],
    splashPoints,
    mixer,
    idleAction,
    bayOpenAction,
    bayCloseAction,
    headBone,
    // Called after mixer.update(): pitches both head chains (control/visor and
    // deform/mesh) via their servo nodes, leaving the Idle-owned tracks intact.
    setHeadLift(amount) {
      const a = Math.min(1.1, Math.max(0, amount));
      const q = new THREE.Quaternion().setFromAxisAngle(HEAD_LIFT_AXIS, HEAD_LIFT_RAD * a);
      if (headLiftNode) headLiftNode.quaternion.copy(q);
      if (headDeformLiftNode) headDeformLiftNode.quaternion.copy(q);
    },
    headWorld: head ? new THREE.Vector3().setFromMatrixPosition(head.matrixWorld) : null,
  };
}

/* Chest lamp fixtures (the small rectangles in the chest grille panel) are
 * islands inside the Chest mesh's SE_Lights primitive, around
 * (|x| 4.3-7.6, y 53.6-56.1, z 7-9.6) in mech-local coords. */
function isChestRectCenter(c) {
  return (
    c.y >= 52.5 && c.y <= 57.5 && c.z >= 6.5 && c.z <= 10.5 &&
    Math.abs(c.x) >= 3.5 && Math.abs(c.x) <= 8.5
  );
}

/* Split a baked geometry into connected islands; those matching the chest
 * rect fixtures go to `rects`, everything else stays in `rest`. */
function splitChestRects(geo) {
  if (!geo.index) {
    geo.computeBoundingBox();
    const c = geo.boundingBox.getCenter(new THREE.Vector3());
    return isChestRectCenter(c) ? { rects: geo, rest: null } : { rects: null, rest: geo };
  }
  const idx = geo.index.array;
  const pos = geo.attributes.position;
  const triCount = (idx.length / 3) | 0;
  const vTris = new Map();
  for (let t = 0; t < triCount; t++) {
    for (let k = 0; k < 3; k++) {
      const v = idx[t * 3 + k];
      if (!vTris.has(v)) vTris.set(v, []);
      vTris.get(v).push(t);
    }
  }
  const seen = new Uint8Array(triCount);
  const rectIdx = [];
  const restIdx = [];
  for (let t = 0; t < triCount; t++) {
    if (seen[t]) continue;
    const stack = [t];
    seen[t] = 1;
    const tris = [];
    const verts = new Set();
    while (stack.length) {
      const ct = stack.pop();
      tris.push(ct);
      for (let k = 0; k < 3; k++) {
        const v = idx[ct * 3 + k];
        verts.add(v);
        for (const nt of vTris.get(v)) {
          if (!seen[nt]) {
            seen[nt] = 1;
            stack.push(nt);
          }
        }
      }
    }
    const c = { x: 0, y: 0, z: 0 };
    for (const v of verts) {
      c.x += pos.getX(v);
      c.y += pos.getY(v);
      c.z += pos.getZ(v);
    }
    c.x /= verts.size;
    c.y /= verts.size;
    c.z /= verts.size;
    const target = isChestRectCenter(c) ? rectIdx : restIdx;
    for (const ct of tris) target.push(idx[ct * 3], idx[ct * 3 + 1], idx[ct * 3 + 2]);
  }
  const make = (arr) => {
    if (!arr.length) return null;
    const g = geo.clone();
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(arr), 1));
    g.clearGroups();
    return g;
  };
  return { rects: make(rectIdx), rest: make(restIdx) };
}

/* Bake each mesh's transform into its geometry and merge by material. The
 * visor is kept separate because its shader reads local vertex space. */
function mergeMeshes(group, meshes) {
  const buckets = new Map();
  const kept = [];
  let chestRectMat = null;

  const pushGeo = (mat, geo) => {
    if (!buckets.has(mat)) buckets.set(mat, []);
    buckets.get(mat).push(geo);
  };

  for (const mesh of meshes) {
    if (mesh.material.name === 'SE_Visor') {
      kept.push(mesh);
      continue;
    }
    const geo = mesh.geometry.clone();
    geo.applyMatrix4(mesh.matrixWorld);
    if (mesh.material.name === 'SE_Lights') {
      const { rects, rest } = splitChestRects(geo);
      if (rest) pushGeo(mesh.material, rest);
      if (rects) {
        if (!chestRectMat) {
          chestRectMat = mesh.material.clone();
          chestRectMat.name = 'SE_ChestLights';
          styleMaterial(chestRectMat);
        }
        pushGeo(chestRectMat, rects);
      }
      continue;
    }
    pushGeo(mesh.material, geo);
  }

  const merged = [];
  for (const [mat, geos] of buckets) {
    const geo = geos.length === 1 ? geos[0] : mergeGeometries(geos, false);
    if (!geo) continue;
    geo.computeBoundingBox();
    geo.computeBoundingSphere();

    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'merged-' + mat.name;
    mesh.matrixAutoUpdate = false;
    group.add(mesh);
    merged.push(mesh);

    if (geos.length > 1) for (const g of geos) g.dispose();
  }

  for (const mesh of meshes) {
    if (mesh.material.name === 'SE_Visor') continue;
    mesh.removeFromParent();
    mesh.geometry.dispose();
  }

  return merged.concat(kept);
}

/* ------------------------------ materials ------------------------- */

function styleMaterial(mat) {
  mat.envMapIntensity = 0.85;
  if (mat.map) mat.map = desaturateTexture(mat.map, 0.88);
  if (mat.emissiveMap) mat.emissiveMap = desaturateTexture(mat.emissiveMap, 1.0);

  if (mat.name === 'SE_Body') {
    mat.color.setHex(0x878c90);
    mat.metalness = 1;
    mat.roughness = 0.6;
  } else if (mat.name === 'SE_Limbs') {
    mat.color.setHex(0x7d8286);
    mat.metalness = 1;
    mat.roughness = 0.6;
  } else if (mat.name === 'SE_Internals') {
    mat.color.setHex(0x3d4348);
    mat.metalness = 1;
    mat.roughness = 0.4;
  }
  if (mat.name === 'SE_Lights') {
    mat.emissive.setHex(0xdcebf4);
    mat.emissiveIntensity = Math.max(mat.emissiveIntensity ?? 1, 3.0);
    mat.toneMapped = true;
  }
  if (mat.name === 'SE_ChestLights') {
    // flat orange emissive across the whole fixture. No luminance mask:
    // the fixtures' texture regions are dark, which dimmed the masked glow
    // to a mottled brown instead of solid orange bars.
    mat.emissiveMap = null;
    mat.emissive.setHex(0xff3300);
    mat.emissiveIntensity = 2.2;
    mat.toneMapped = true;
    mat.envMapIntensity = 0.35;
    // black base + full metalness: no diffuse/specular term left for the
    // white floodlight to wash the emissive out with (diffuse was ~3x the
    // emissive radiance on the fixture faces nearest the floodlight)
    mat.color.setHex(0x000000);
    mat.metalness = 1.0;
  }
  if (mat.name === 'SE_Visor') {
    if (mat.map) mat.emissiveMap = visorGlowTexture(mat.map);
    // same orange family as the wireframe overlay. The wireframe adds
    // 0.4 x 0xff6a00 over the armour at scan peak; the visor's emissiveMap
    // luminance mask and feathered shader edge only pass a fraction of that
    // on average faceplate pixels, so the solid emissive intensity is raised
    // to land average visor pixels on a comparable displayed orange
    mat.emissive.setHex(0xff6a00);
    mat.emissiveIntensity = 2.6;
    mat.toneMapped = true;
    mat.envMapIntensity = 0.35;
    // dark base: cuts the diffuse/specular wash (white lights, env) that
    // was diluting the emissive orange toward grey
    mat.color.setHex(0x33241a);
    mat.metalness = 0.8;
    mat.roughness = 0.5;
  }
  if (mat.name === 'SE_BayLamp') {
    // cold service lamps inside the missile bay (emissive authored in Blender)
    mat.emissiveIntensity = Math.max(mat.emissiveIntensity ?? 1, 1.8);
    mat.envMapIntensity = 0.2;
  }

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = { value: new THREE.Color(RIM_COLOR) };
    shader.uniforms.uRimStrength = { value: mat.name === 'SE_Lights' ? 0.1 : 0.2 };
    shader.uniforms.uScanY = { value: -100 };
    shader.uniforms.uScanStrength = { value: 0 };
    shader.uniforms.uScanColor = { value: SCAN_COLOR };
    shader.uniforms.uVisorFade = { value: mat.name === 'SE_Visor' ? 1 : 0 };
    // wet-surface detail on the armour only (body/limbs fully, internals less;
    // bay hardware sits between: rain-wet metal, lamps nearly dry)
    const WET = {
      SE_Body: 1.0, SE_Limbs: 1.0, SE_Internals: 0.7,
      SE_BayGunmetal: 0.85, SE_BayBrass: 0.7, SE_BayTip: 0.8,
      SE_BayInnerDoor: 0.8, SE_BayHousing: 0.5, SE_BayBore: 0.3,
      SE_BayCable: 0.4, SE_BayLamp: 0.15,
      SE_BayTexDark: 0.7, SE_BayTexLight: 1.0,
    };
    shader.uniforms.uWet = { value: WET[mat.name] ?? 0.0 };
    mat.userData.shader = shader;

    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vWPos;
        varying vec3 vVisorPos;`
      )
      .replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
        vVisorPos = position;`
      );

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vWPos;
        varying vec3 vVisorPos;
        uniform vec3 uRimColor;
        uniform float uRimStrength;
        uniform vec3 uScanColor;
        uniform float uScanY;
        uniform float uScanStrength;
        uniform float uVisorFade;
        uniform float uWet;

        float whash(vec3 p) {
          p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }
        float wnoise(vec3 p) {
          vec3 i = floor(p);
          vec3 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(
            mix(mix(whash(i), whash(i + vec3(1.0, 0.0, 0.0)), f.x),
                mix(whash(i + vec3(0.0, 1.0, 0.0)), whash(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
            mix(mix(whash(i + vec3(0.0, 0.0, 1.0)), whash(i + vec3(1.0, 0.0, 1.0)), f.x),
                mix(whash(i + vec3(0.0, 1.0, 1.0)), whash(i + vec3(1.0, 1.0, 1.0)), f.x), f.y),
            f.z);
        }`
      )
      .replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        // Wet surface, in object space (metres, so detail is at true scale
        // for a 76 m hull and stays glued to the surface as the group turns).
        // Visibility follows signed slope (normal Y): 50% on upward-facing
        // horizontals, rising linearly to full at vertical, and staying
        // full on downward/negative slopes (e.g. the taper under the chest).
        // Droplet tiling is at millimetre scale (real bead size), so at
        // viewing distance it breaks up highlights instead of reading as
        // surface bumps.
        vec3 wetUpView = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
        float wetNy = dot(vNormal / max(length(vNormal), 1e-4), wetUpView);
        float wetX = clamp(1.0 - wetNy, 0.0, 1.0);
        float wetVert = (0.5 + 0.5 * wetX) * uWet;
        float wetDrop = wnoise(vVisorPos * 180.0);
        float wetDropFine = wnoise(vVisorPos * 480.0 + 7.3);
        float wetRivRaw = wnoise(vec3((vVisorPos.x + vVisorPos.z) * 4.0, vVisorPos.y * 0.07, 0.0));
        float wetTrail = smoothstep(0.72, 0.88, wetRivRaw) * wetVert;
        // water darkens the paint beneath it, most strongly in the trails
        diffuseColor.rgb *= 1.0 - 0.04 * uWet - 0.14 * wetVert - 0.25 * wetTrail;`
      )
      .replace(
        '#include <roughnessmap_fragment>',
        `#include <roughnessmap_fragment>
        // trails are smoother than the surrounding paint so they catch long
        // highlights (the only channel that reads on dark undersides, where
        // the fully-metallic surface has no diffuse response)
        roughnessFactor = clamp(
          roughnessFactor * (1.0 - 0.04 * uWet - 0.14 * wetVert - 0.35 * wetTrail) + (wetDropFine - 0.5) * 0.12 * wetVert,
          0.05, 1.0);`
      )
      .replace(
        '#include <normal_fragment_maps>',
        `#include <normal_fragment_maps>
        {
          vec3 gp = vVisorPos * 140.0;
          float ge = 0.4;
          vec3 grad = vec3(
            wnoise(gp + vec3(ge, 0.0, 0.0)) - wnoise(gp - vec3(ge, 0.0, 0.0)),
            wnoise(gp + vec3(0.0, ge, 0.0)) - wnoise(gp - vec3(0.0, ge, 0.0)),
            wnoise(gp + vec3(0.0, 0.0, ge)) - wnoise(gp - vec3(0.0, 0.0, ge)));
          vec3 viewGrad = (viewMatrix * vec4(grad, 0.0)).xyz;
          normal = normalize(normal + viewGrad * 0.18 * wetVert * (0.5 + 0.5 * wetDrop));
        }`
      )
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
        float rimFres = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 3.0);
        totalEmissiveRadiance += uRimColor * rimFres * uRimStrength;

        // thin water film sheen at grazing angles, strongest in the trails
        float wetFres = pow(1.0 - clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0), 5.0);
        totalEmissiveRadiance += uRimColor * wetFres * 0.22 * uWet * (0.35 + 0.65 * wetTrail);

        // feather the visor glow out into the faceplate
        float visorEdge = 1.0;
        visorEdge *= 1.0 - smoothstep(1.15, 2.6, abs(vVisorPos.x));
        visorEdge *= 1.0 - smoothstep(-0.15, 1.45, vVisorPos.y);
        visorEdge *= smoothstep(-3.4, -2.15, vVisorPos.y);
        totalEmissiveRadiance *= mix(1.0, visorEdge, uVisorFade);

        float scanD = vWPos.y - uScanY;
        totalEmissiveRadiance += uScanColor * exp(-scanD * scanD * 0.16) * uScanStrength;`
      );
  };
  // per-material key: a shared key would let three reuse a program compiled
  // for a different map/emissive configuration
  mat.customProgramCacheKey = () => 'striker-rim-' + mat.uuid;
  mat.needsUpdate = true;
}

function eachShader(materials, fn) {
  for (const m of materials) if (m.userData.shader) fn(m.userData.shader);
}

export function setScan(materials, y, strength) {
  eachShader(materials, (s) => {
    s.uniforms.uScanY.value = y;
    s.uniforms.uScanStrength.value = strength;
  });
}

export function setWireOpacity(mech, v) {
  const mats = mech.group?.userData.wireMats;
  if (!mats) return;
  for (const m of mats) m.opacity = v;
}

/* ------------------------------ wire LOD -------------------------- */

function addWireOverlay(group, gltf) {
  gltf.scene.updateMatrixWorld(true);
  const geos = [];

  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const geo = o.geometry.clone();
    geo.applyMatrix4(o.matrixWorld);
    // wireframes only need positions; dropping the rest makes one merge safe
    for (const name of Object.keys(geo.attributes)) {
      if (name !== 'position') geo.deleteAttribute(name);
    }
    geo.morphAttributes = {};
    if (!geo.index) {
      const n = geo.attributes.position.count;
      const idx = new Uint32Array(n);
      for (let i = 0; i < n; i++) idx[i] = i;
      geo.setIndex(new THREE.BufferAttribute(idx, 1));
    }
    geos.push(geo);
  });

  const merged = geos.length ? mergeGeometries(geos, false) : null;
  for (const geo of geos) geo.dispose();
  if (!merged) return;

  const material = new THREE.MeshBasicMaterial({
    // no HDR pre-scale: additive blending multiplies the colour by opacity,
    // so a 3x colour made the 40% scan peak add 1.2x display red — above the
    // bloom threshold (0.74), which is why it read as full-strength neon
    color: new THREE.Color(0xff6a00),
    wireframe: true,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    toneMapped: false,
  });

  const wire = new THREE.Group();
  wire.name = 'wire';
  wire.scale.setScalar(1.0016);

  const mesh = new THREE.Mesh(merged, material);
  mesh.frustumCulled = false;
  mesh.raycast = () => {};
  mesh.layers.set(1);
  wire.add(mesh);

  group.add(wire);
  group.userData.wire = wire;
  group.userData.wireMats = [material];
}

/* --------------------------- splash points ------------------------ */

/* Sampled on the bind pose, but each point keeps enough provenance to be
 * recomputed live (rain.js does this every frame on the animated path):
 * the source mesh + vertex index and, for skinned meshes, the vertex's
 * skin indices/weights and bind matrices. Rigid meshes (most of this
 * model — bone-parented plates and limbs) just need their live
 * matrixWorld; skinned ones (foil, neck) go through the skeleton's
 * boneMatrices exactly like the skinning shader. On the static fallback
 * path the points are frozen at bind, which is correct there. */
function sampleSurfacePoints(group, meshes, target, dynamic = false) {
  group.updateMatrixWorld(true);

  const pool = [];
  let totalVerts = 0;
  for (const m of meshes) {
    if (!m.geometry.attributes.normal) continue;
    const count = m.geometry.attributes.position.count;
    totalVerts += count;
    pool.push({ mesh: m, weight: count });
  }

  const points = [];
  let guard = 0;
  while (points.length < target && guard < target * 30) {
    guard++;
    const roll = Math.random() * totalVerts;
    let acc = 0;
    let entry = pool[0];
    for (const p of pool) {
      acc += p.weight;
      if (roll <= acc) { entry = p; break; }
    }
    const mesh = entry.mesh;
    const i = (Math.random() * mesh.geometry.attributes.position.count) | 0;
    const localPos = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.position, i);
    const localNor = new THREE.Vector3().fromBufferAttribute(mesh.geometry.attributes.normal, i).normalize();
    const pos = localPos.clone().applyMatrix4(mesh.matrixWorld);
    const nor = localNor.clone().transformDirection(mesh.matrixWorld);

    if (pos.y < 1.2) continue;
    // rain hits top surfaces; allow some side spray
    const upBias = nor.y > 0.12;
    if (!upBias && Math.random() > 0.22) continue;
    const point = { p: pos, n: nor, mesh, dyn: dynamic, localPos, localNor };
    if (mesh.isSkinnedMesh && mesh.skeleton) {
      point.skeleton = mesh.skeleton;
      point.bindMatrix = mesh.bindMatrix.clone();
      point.bindMatrixInverse = mesh.bindMatrixInverse.clone();
      point.bindPos = localPos.clone().applyMatrix4(point.bindMatrix);
      point.bindNor = localNor.clone().transformDirection(point.bindMatrix);
      const si = mesh.geometry.attributes.skinIndex;
      const sw = mesh.geometry.attributes.skinWeight;
      point.skinIndex = [0, 1, 2, 3].map((k) => si.getComponent(i, k));
      point.skinWeight = [0, 1, 2, 3].map((k) => sw.getComponent(i, k));
    }
    points.push(point);
  }

  return points;
}
