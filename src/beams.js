import * as THREE from 'three';

/* ------------------------------------------------------------------ *
 *  Directed foglights — the only practical lights in the scene
 *  Two shoulder lamps + one chest floodlight, each with an additive cone
 *  that reads as a beam in the mist.
 * ------------------------------------------------------------------ */

const BEAMS = [
  {
    // upper-outboard shoulder lamp, raking up and out to the right
    pos: [7.3, 72.5, -7],
    dir: [0, -18, 30],
    length: 30,
    radius: 8,
    opacity: 0.13,
    lamp: 5,
    power: 380,
  },
  {
    // left shoulder lamp, behind the head
    pos: [-6.9, 72.5, -7],
    dir: [4, -18, 30],
    length: 30,
    radius: 6.5,
    opacity: 0.26,
    lamp: 8,
    power: 420,
  },
  {
    // chest floodlight, washing down-left across the frame
    pos: [-0.1, 55, 12.4],
    dir: [0, -80, 100],
    length: 9,
    radius: 10,
    opacity: 0.08,
    lamp: 10,
    power: 520,
  },
];

/* Orange point lights spilling from emissive fixtures onto nearby wet
 * armour. Bare lights only — no cones or sprites. Entries with `angle`
 * become spotlights aimed at `target` (angle = cone radius in radians).
 * Chest rows: point lights in front of the SE_ChestLights rectangles.
 * Head: point light at the visor, so the orange light reads as emitted
 * through the visor and spilling onto the surrounding plates. */
const CHEST_GLOWS = [
  { pos: [-5.3, 53.3, 12.3], color: 0xff4400, power: 100, distance: 20 },
  { pos: [5.3, 53.3, 12.3], color: 0xff4400, power: 100, distance: 20 },
  { pos: [1.5, 64.2, 6], color: -37376, power: 100, distance: 4 },
];

function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(0.2, 'rgba(255,255,255,0.5)');
  g.addColorStop(0.5, 'rgba(255,255,255,0.1)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createBeams(group, root) {
  const glow = glowTexture();
  const time = { value: 0 };

  // The animated rig owns the skeleton; parenting each practical light to the
  // bone it is physically mounted on makes the whole beam assembly follow the
  // squat/arm brace instead of hanging in bind-pose space. `attach` preserves
  // the craft's world position/orientation at load, so the look is unchanged
  // until the clips move. Static fallback: no bones -> leave the lights in the
  // mech group exactly as before.
  const findBone = (...names) => {
    if (!root) return null;
    for (const n of names) {
      const b = root.getObjectByName(n);
      if (b && b.isBone) return b;
    }
    return null;
  };
  const chestBone = findBone('DEF-spine.003', 'DEF-spine003', 'chest');
  const shoulderBones = [
    findBone('shoulder.L', 'shoulderL'),
    findBone('shoulder.R', 'shoulderR'),
  ];
  const headBone = findBone('head');
  const beamBones = [shoulderBones[0], shoulderBones[1], chestBone];
  const glowBones = [chestBone, chestBone, headBone];
  const attached = [];

  const coneMaterial = (opacity) =>
    new THREE.ShaderMaterial({
      uniforms: {
        uTime: time,
        uColor: { value: new THREE.Color(0xdfe9ee) },
        uOpacity: { value: opacity },
      },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        varying float vT;
        varying vec3 vN;
        varying vec3 vV;
        void main() {
          vUv = uv;
          vT = clamp(-position.y, 0.0, 1.0);
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vN = normalize(normalMatrix * normal);
          vV = -mv.xyz;
          gl_Position = projectionMatrix * mv;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uTime;
        uniform vec3 uColor;
        uniform float uOpacity;
        varying vec2 vUv;
        varying float vT;
        varying vec3 vN;
        varying vec3 vV;
        void main() {
          float fade = pow(1.0 - vT, 1.7) * smoothstep(0.0, 0.22, vT);
          float n = 0.82 + 0.18 * sin(vUv.x * 42.0 + uTime * 1.7) * sin(vT * 14.0 - uTime * 1.1);
          float facing = abs(dot(normalize(vN), normalize(vV)));
          fade *= smoothstep(0.0, 0.42, facing);
          gl_FragColor = vec4(uColor * (0.8 + 0.3 * (1.0 - vT)), fade * n * uOpacity);
        }
      `,
    });

  const meshes = [];
  const lights = [];
  const glows = [];
  const beamData = [];
  const cone = new THREE.ConeGeometry(1, 1, 32, 1, true);
  // apex at the origin, base one unit along -Y
  cone.translate(0, -0.5, 0);

  let beamIndex = 0;
  for (const def of BEAMS) {
    const bone = beamBones[beamIndex++];
    const mat = coneMaterial(def.opacity);
    const beam = new THREE.Mesh(cone, mat);
    beam.position.set(...def.pos);
    beam.scale.set(def.radius, def.length, def.radius);
    const dir = new THREE.Vector3(...def.dir).normalize();
    beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);
    beam.renderOrder = 3;
    beam.frustumCulled = false;
    group.add(beam);

    // wider, fainter halo cone so the beam volume reads in the murk
    const halo = new THREE.Mesh(cone, coneMaterial(def.opacity * 0.35));
    halo.position.copy(beam.position);
    halo.scale.set(def.radius * 2.0, def.length * 1.12, def.radius * 2.0);
    halo.quaternion.copy(beam.quaternion);
    halo.renderOrder = 3;
    halo.frustumCulled = false;
    group.add(halo);

    // lamp body / flare
    const lamp = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glow,
        color: 0xeaf3f8,
        transparent: true,
        opacity: 0.1,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    lamp.position.set(...def.pos);
    lamp.scale.setScalar(def.lamp);
    group.add(lamp);

    const light = new THREE.PointLight(0xdce9f2, def.power, 90, 2);
    light.position.set(...def.pos);
    light.userData.rainPower = 3.2;
    group.add(light);
    attached.push([beam, bone], [halo, bone], [lamp, bone], [light, bone]);
    lights.push(light);
    beamData.push({
      light,
      beam,
      dir: dir.clone(),
      cosOuter: Math.cos(Math.atan2(def.radius, def.length)),
      length: def.length,
    });

    meshes.push({ beam, mat, lamp });
  }

  let glowIndex = 0;
  for (const def of CHEST_GLOWS) {
    const bone = glowBones[glowIndex++];
    let glow;
    if (def.angle !== undefined) {
      glow = new THREE.SpotLight(def.color, def.power, def.distance, def.angle, def.penumbra ?? 0.5, 2);
      glow.position.set(...def.pos);
      glow.target.position.set(...(def.target ?? def.pos));
      group.add(glow.target);
      attached.push([glow.target, bone]);
    } else {
      glow = new THREE.PointLight(def.color, def.power, def.distance, 2);
      glow.position.set(...def.pos);
    }
    group.add(glow);
    attached.push([glow, bone]);
    glows.push(glow);
  }

  // One matrix update so attach() preserves the exact bind-pose placement,
  // then hand each practical to the bone that carries its armour.
  group.updateWorldMatrix(true, true);
  for (const [obj, bone] of attached) {
    if (bone) bone.attach(obj);
  }

  return {
    meshes,
    lights,
    glows,
    beamData,
    update(t) {
      time.value = t;
    },
  };
}
