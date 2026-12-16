import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { loadMech, setScan, setWireOpacity } from './mech.js';
import { createBeams } from './beams.js';
import { RainSystem } from './rain.js';
import { createComposer } from './post.js';

/* ------------------------------------------------------------------ *
 *  STRIKER EUREKA — real-time hero scene
 * ------------------------------------------------------------------ */

const canvas = document.querySelector('#scene');
const el = {
  loader: document.querySelector('#loader'),
  bar: document.querySelector('#bar-fill'),
  pct: document.querySelector('#loader-pct'),
  status: document.querySelector('#loader-status'),
  fps: document.querySelector('#fps'),
  calls: document.querySelector('#drawcalls'),
  prox: document.querySelector('#ro-prox'),
  temp: document.querySelector('#ro-temp'),
  drift: document.querySelector('#ro-drift'),
  scanBtn: document.querySelector('#scan-btn'),
  bayBtn: document.querySelector('#bay-btn'),
  bayLabel: document.querySelector('#bay-label'),
  rescan: document.querySelector('#rescan'),
};

const isMobile = matchMedia('(max-width: 900px)').matches;
let DPR = Math.min(window.devicePixelRatio || 1, isMobile ? 1.35 : 1.6);

const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: false,
  powerPreference: 'high-performance',
  stencil: false,
});
renderer.setPixelRatio(DPR);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.24;
renderer.info.autoReset = false;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x050607);
scene.fog = new THREE.FogExp2(0x06080a, 0.0052);

const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.5, 900);
// layer 1 = effects that the wet-floor mirror does not need to re-render
camera.layers.enable(1);

/* ------------------------------- env map -------------------------- */

function buildEnvironment() {
  const env = new THREE.Scene();
  const geo = new THREE.PlaneGeometry(1, 1);
  const addPanel = (hex, power, pos, size, rot) => {
    const mat = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    mat.color.setHex(hex).multiplyScalar(power);
    const m = new THREE.Mesh(geo, mat);
    m.position.set(...pos);
    m.scale.set(size[0], size[1], 1);
    m.rotation.set(rot[0], rot[1], rot[2]);
    env.add(m);
  };

  addPanel(0xcfe0ea, 1.5, [0, 22, -14], [40, 14, 1], [Math.PI / 2.4, 0, 0]);
  addPanel(0xdfeaf0, 1.1, [-22, 14, 10], [10, 26, 1], [0, -1.1, 0]);
  addPanel(0xb9c6cc, 0.7, [24, 8, 6], [12, 16, 1], [0, 1.15, 0]);
  addPanel(0x1e2a30, 0.5, [0, -6, 20], [50, 12, 1], [0, 0, 0]);

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const rt = pmrem.fromScene(env, 0.04);
  scene.environment = rt.texture;
  scene.environmentIntensity = 1.0;
  pmrem.dispose();
  env.traverse((o) => o.material?.dispose?.());
}

buildEnvironment();

/* -------------------------------- floor --------------------------- */

function radialTexture(stops) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  for (const [p, a] of stops) g.addColorStop(p, `rgba(255,255,255,${a})`);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const glowTex = radialTexture([[0, 1], [0.22, 0.55], [0.55, 0.12], [1, 0]]);

const WetFloorShader = {
  name: 'WetFloorShader',
  uniforms: {
    color: { value: null },
    tDiffuse: { value: null },
    textureMatrix: { value: null },
    uTime: { value: 0 },
    uFogColor: { value: new THREE.Color(0x05090d) },
    uFogDensity: { value: 0.0038 },
  },
  vertexShader: /* glsl */ `
    uniform mat4 textureMatrix;
    varying vec4 vUv;
    varying vec3 vWorld;
    void main() {
      vUv = textureMatrix * vec4(position, 1.0);
      vec4 wp = modelMatrix * vec4(position, 1.0);
      vWorld = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform vec3 color;
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform vec3 uFogColor;
    uniform float uFogDensity;
    varying vec4 vUv;
    varying vec3 vWorld;

    void main() {
      vec2 uv = vUv.xy / vUv.w;
      float r1 = sin(vWorld.x * 0.55 + uTime * 2.1) * cos(vWorld.z * 0.47 - uTime * 1.6);
      float r2 = sin(vWorld.x * 0.16 - uTime * 0.9) * 0.5;
      float ripple = (r1 + r2) * 0.0013;
      uv += vec2(ripple, ripple * 0.7);

      vec3 refl = texture2D(tDiffuse, uv).rgb * 0.5;
      refl += texture2D(tDiffuse, uv + vec2(0.003, 0.0)).rgb * 0.25;
      refl += texture2D(tDiffuse, uv - vec2(0.0, 0.003)).rgb * 0.25;

      vec3 col = mix(refl, color, 0.45);
      col *= 0.85;

      float d = length(vWorld - cameraPosition);
      float f = 1.0 - exp(-uFogDensity * uFogDensity * d * d);
      col = mix(col, uFogColor, clamp(f, 0.0, 1.0) * 0.9);

      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

const floor = new Reflector(new THREE.PlaneGeometry(700, 700), {
  clipBias: 0.002,
  textureWidth: isMobile ? 512 : 1024,
  textureHeight: isMobile ? 512 : 1024,
  color: 0x0a1015,
  multisample: 0,
  shader: WetFloorShader,
});
floor.rotation.x = -Math.PI / 2;
floor.position.y = 0;
floor.name = 'floor';
scene.add(floor);

// sheen layer so the floor picks up specular streaks from the lights
const sheen = new THREE.Mesh(
  new THREE.PlaneGeometry(700, 700),
  new THREE.MeshStandardMaterial({
    color: 0x060a0d,
    roughness: 0.62,
    metalness: 0.22,
    transparent: true,
    opacity: 0.18,
  })
);
sheen.rotation.x = -Math.PI / 2;
sheen.position.y = 0.02;
sheen.name = 'sheen';
scene.add(sheen);

// soft bounce pool under the Jaeger
const pool = new THREE.Mesh(
  new THREE.PlaneGeometry(170, 170),
  new THREE.MeshBasicMaterial({
    map: glowTex,
    color: 0x0a1c26,
    transparent: true,
    opacity: 0.4,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  })
);
pool.rotation.x = -Math.PI / 2;
pool.position.set(0, 0.04, 2);
pool.name = 'pool';
scene.add(pool);

// soft contact shadow so the feet read as planted
const contact = new THREE.Mesh(
  new THREE.PlaneGeometry(74, 48),
  new THREE.MeshBasicMaterial({
    map: glowTex,
    color: 0x000000,
    transparent: true,
    opacity: 0.92,
    depthWrite: false,
  })
);
contact.rotation.x = -Math.PI / 2;
contact.position.set(0, 0.06, 0);
contact.renderOrder = 3;
contact.name = 'contact';
scene.add(contact);

/* ------------------------------- lights --------------------------- *
 * Deliberately empty: the only practicals in the scene are the three
 * fixture lights created alongside the shoulder beams and chest light in
 * beams.js. Everything else is lit by the PMREM environment + emissives.
 */

/* ------------------------------ atmosphere ------------------------ */

function fogTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 90; i++) {
    const x = Math.random() * 256;
    const y = Math.random() * 256;
    const r = 18 + Math.random() * 62;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, `rgba(255,255,255,${0.03 + Math.random() * 0.05})`);
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const cloudTex = fogTexture();

const fogCards = [];
for (let i = 0; i < 12; i++) {
  const w = 200 + Math.random() * 220;
  const h = 70 + Math.random() * 90;
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({
      map: cloudTex,
      color: i % 4 === 0 ? 0x55646c : 0x3a464c,
      transparent: true,
      opacity: 0.11 + Math.random() * 0.09,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
  );
  mesh.position.set(
    -110 + Math.random() * 220,
    8 + Math.random() * 52,
    i < 4 ? 24 + i * 14 : -30 - (i - 4) * 24
  );
  mesh.renderOrder = 1;
  mesh.name = 'fogcard' + i;
  mesh.userData.seed = Math.random() * 10;
  mesh.layers.set(1);
  scene.add(mesh);
  fogCards.push(mesh);
}

// dense backlight haze directly behind the shoulders
const backHaze = new THREE.Mesh(
  new THREE.PlaneGeometry(210, 120),
  new THREE.MeshBasicMaterial({
    map: cloudTex,
    color: 0x66777f,
    transparent: true,
    opacity: 0.16,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  })
);
backHaze.position.set(16, 62, -44);
backHaze.renderOrder = 1;
backHaze.userData.seed = 2.3;
backHaze.layers.set(1);
scene.add(backHaze);
fogCards.push(backHaze);

// low mist banks around the feet, layered between camera and hull
for (let i = 0; i < 7; i++) {
  const w = 130 + Math.random() * 110;
  const h = 20 + Math.random() * 22;
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({
      map: cloudTex,
      color: 0x46545c,
      transparent: true,
      opacity: 0.05 + Math.random() * 0.05,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
  );
  mesh.position.set(-70 + Math.random() * 140, 2 + Math.random() * 9, -25 + Math.random() * 55);
  mesh.renderOrder = 1;
  mesh.name = 'lowmist' + i;
  mesh.userData.seed = Math.random() * 10;
  mesh.layers.set(1);
  scene.add(mesh);
  fogCards.push(mesh);
}

/* ------------------------------ model load ------------------------ */

const group = new THREE.Group();
scene.add(group);

let mech = null;
let rain = null;
let beams = null;
let post = null;
const clock = new THREE.Clock();
let time = 0;
let intro = 0;
let ready = false;

// camera orbits to the Jaeger's right so the hero reads like the reference profile
const BASE_YAW = -0.33;
const HERO_ORBIT = Math.PI * (37 / 180);

const cameraState = {
  target: new THREE.Vector3(-14, 62, 0),
  dist: 80,
  portrait: false,
  parallax: new THREE.Vector2(),
  parallaxTarget: new THREE.Vector2(),
  scroll: 0,
  yaw: BASE_YAW,
  override: null,
};

function layout() {
  const aspect = window.innerWidth / window.innerHeight;
  const portrait = aspect < 1.05;
  cameraState.portrait = portrait;
  cameraState.dist = portrait ? 126 : 80;
  cameraState.target.set(portrait ? 0 : -14, portrait ? 55 : 62, 0);
  camera.fov = portrait ? 32 : 34;
  camera.aspect = aspect;
  camera.updateProjectionMatrix();
}

function placeCamera() {
  if (cameraState.override) {
    const o = cameraState.override;
    camera.position.set(o.pos[0], o.pos[1], o.pos[2]);
    camera.lookAt(o.target[0], o.target[1], o.target[2]);
    return;
  }
  const introScale = 1 + (1 - easeOutCubic(Math.min(intro / 2.6, 1))) * 0.14;
  const d = cameraState.dist * introScale;
  const p = cameraState.parallax;
  const dx = cameraState.portrait ? 0 : -4;

  // swing camera + look point around the Jaeger's vertical axis
  const cos = Math.cos(HERO_ORBIT);
  const sin = Math.sin(HERO_ORBIT);
  const camX = cameraState.target.x + dx;
  const tgtX = cameraState.target.x;
  const rx = camX * cos + d * sin;
  const rz = -camX * sin + d * cos;
  const tx = tgtX * cos;
  const tz = -tgtX * sin;

  // parallax lives in screen space after the orbit
  const px = p.x * 4;
  camera.position.set(
    rx + px * cos,
    cameraState.target.y - 14 + p.y * 2.2,
    rz - px * sin
  );
  camera.lookAt(
    tx + p.x * 1.6 * cos,
    cameraState.target.y + p.y * 0.8,
    tz - p.x * 1.6 * sin
  );
}

function easeOutCubic(x) {
  return 1 - Math.pow(1 - x, 3);
}

/* -------------------------------- scan ---------------------------- */

const scan = { t: -1, cooldown: 3 };

/* ------------------------------ missile bay ---------------------------- */

const bayState = { open: false, animating: false, closing: false, scanClosing: false };
let bayWeight = 1;
// Head servo offset layered on the Idle-owned head track. Same envelopes as
// the arm brace, so the visor lifts with the guard and settles at +10 deg.
const HEAD_OPEN_ENV = [[0, 0], [0.35, 0], [1.0, 0.55], [1.55, 1.02], [1.85, 0.96], [2.35, 1.0]];
const HEAD_CLOSE_ENV = [[0, 1], [0.5, 1], [1.3, 0.25], [1.8, 0], [2.7, 0]];

function envAt(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1];
      const [t1, v1] = keys[i];
      const k = (t - t0) / (t1 - t0 || 1);
      return v0 + (v1 - v0) * k;
    }
  }
  return keys[keys.length - 1][1];
}

function updateBayBtn() {
  if (!el.bayBtn) return;
  const hasBay = !!(mech?.bayOpenAction && mech.bayCloseAction);
  el.bayBtn.disabled = !hasBay || scan.t >= 0 || bayState.animating;
  if (el.bayLabel) el.bayLabel.textContent = bayState.open ? 'CLOSE BAY' : 'OPEN BAY';
}

function playBay(action, closing) {
  action.reset();
  action.enabled = true;
  action.weight = 1;
  action.setEffectiveTimeScale(1);
  action.play();
  bayState.animating = true;
  bayState.closing = closing;
  updateBayBtn();
}

function toggleBay() {
  if (!mech?.mixer || !mech.bayOpenAction || !mech.bayCloseAction) return;
  if (scan.t >= 0 || bayState.animating) return;
  bayWeight = 1;
  if (bayState.open) {
    mech.bayOpenAction.stop();
    playBay(mech.bayCloseAction, true);
  } else {
    mech.bayCloseAction.stop();
    playBay(mech.bayOpenAction, false);
  }
}

function forceCloseBay() {
  if (!mech?.bayCloseAction) return;
  mech.bayOpenAction?.stop();
  playBay(mech.bayCloseAction, true);
  bayState.open = false;
  bayState.scanClosing = true;
  updateBayBtn();
}

function startScan() {
  if (scan.t >= 0) return;
  scan.t = 0;
  if (el.scanBtn) el.scanBtn.classList.add('busy');
  // scan needs the mech at bind pose (wire overlay alignment): drive the bay
  // shut and fade its weight out with the idle (handled in tick)
  if (bayState.open || bayState.animating) forceCloseBay();
  updateBayBtn();
}

function updateScan(dt) {
  if (!mech) return;
  scan.cooldown -= dt;

  if (scan.t < 0) {
    setScan(mech.materials, -100, 0);
    setWireOpacity(mech, 0);
    if (scan.cooldown < -14) {
      if (bayState.open || bayState.animating) {
        // bay is open: hold the auto sweep loop paused (resumes on close)
        scan.cooldown = -14;
      } else {
        scan.cooldown = 0;
        scan.t = 0;
      }
    }
    return;
  }

  scan.t += dt / 2.4;
  if (scan.t >= 1) {
    scan.t = -1;
    setScan(mech.materials, -100, 0);
    setWireOpacity(mech, 0);
    el.scanBtn?.classList.remove('busy');
    updateBayBtn();
    return;
  }

  const y = -10 + scan.t * 100;
  const strength = Math.sin(scan.t * Math.PI) * 2.4;
  setScan(mech.materials, y, strength);
  setWireOpacity(mech, Math.sin(scan.t * Math.PI) * 0.4);
}

function scrambleReadouts(active) {
  if (!active) return;
  if (Math.random() < 0.28) {
    el.prox.textContent = (1.2 + Math.random() * 0.9).toFixed(2) + ' KM';
    el.temp.textContent = (2140 + Math.random() * 90).toFixed(0) + ' K';
    el.drift.textContent = (Math.random() * 0.9).toFixed(2) + '°';
  }
}

/* ------------------------------ loading --------------------------- */

layout();

const loadPromise = (async () => {
  try {
    mech = await loadMech({
      onProgress: (p) => {
        const pct = 8 + Math.min(p, 1) * 68;
        setProgress(pct, 'STREAMING COMPOSITE MESH');
      },
    });

    group.add(mech.group);
    group.rotation.y = BASE_YAW;
    updateBayBtn();

    setProgress(82, 'SEEDING ATMOSPHERE');
    beams = createBeams(mech.group, mech.root);
    rain = new RainSystem({
      scene,
      mechGroup: mech.group,
      points: mech.splashPoints,
      lights: beams.lights,
      beamData: beams.beamData,
      count: isMobile ? 80000 : 180000,
    });

    setProgress(94, 'SPOOLING RAIN FIELD');
    await new Promise((r) => setTimeout(r, 380));

    setProgress(100, 'HANDSHAKE COMPLETE');
    el.loader.classList.add('done');
    el.status.textContent = 'NEURAL HANDSHAKE SECURE';
    ready = true;
    window.__ready = true;

    setTimeout(startScan, 2400);
  } catch (err) {
    console.error(err);
    setProgress(100, 'LOAD FAILED — CHECK CONSOLE');
    el.status.textContent = 'ASSET STREAM FAILED';
  }
})();

function setProgress(pct, label) {
  el.bar.style.width = pct.toFixed(0) + '%';
  el.pct.textContent = Math.round(pct) + '%';
  if (label) el.status.textContent = label;
}

post = createComposer(renderer, scene, camera);
post.setSize(window.innerWidth, window.innerHeight, DPR);

/* --------------------------------- loop --------------------------- */

let fpsAccum = 0;
let fpsFrames = 0;
let fpsShown = 0;
let readoutClock = 0;

function tick() {
  const dt = Math.min(clock.getDelta(), 0.05);
  time += dt;
  intro += dt;
  fpsAccum += dt;
  fpsFrames++;

  if (fpsAccum > 0.5) {
    fpsShown = Math.round(fpsFrames / fpsAccum);
    el.fps.textContent = fpsShown + ' FPS';
    el.fps.style.color = fpsShown >= 55 ? '#8fe3ff' : fpsShown >= 40 ? '#ffd08a' : '#ff8f8f';
    el.calls.textContent = renderer.info.render.calls + ' CALLS';
    fpsAccum = 0;
    fpsFrames = 0;

    if (ready && fpsShown < 46 && DPR > 1.01) {
      DPR = 1.0;
      renderer.setPixelRatio(DPR);
      post.setSize(window.innerWidth, window.innerHeight, DPR);
    }
  }

  // pointer parallax
  cameraState.parallax.lerp(cameraState.parallaxTarget, 1 - Math.pow(0.001, dt));
  placeCamera();

  if (mech) {
    group.rotation.y = cameraState.yaw + cameraState.scroll * 0.22;
    group.position.y = Math.sin(time * 0.55) * 0.12;
    const wire = group.userData.wire || mech.group.userData.wire;
    if (wire) wire.rotation.y = Math.sin(time * 0.18) * 0.004;

    updateScan(dt);
    if (mech.mixer) {
      // fade the idle to the bind pose while scanning so the static wire
      // overlay lines up exactly with the mesh at scan peak
      const targetW = scan.t >= 0 ? 0 : 1;
      mech.idleWeight = (mech.idleWeight ?? 1) + (targetW - (mech.idleWeight ?? 1)) * Math.min(1, dt * 2);
      if (mech.idleAction) mech.idleAction.weight = mech.idleWeight;
      // bay actions fade with the idle during scan so doors return to bind
      bayWeight += (targetW - bayWeight) * Math.min(1, dt * 2);
      if (mech.bayOpenAction) mech.bayOpenAction.weight = bayWeight;
      if (mech.bayCloseAction) mech.bayCloseAction.weight = bayWeight;
      if (bayState.animating && scan.t < 0) {
        const act = bayState.closing ? mech.bayCloseAction : mech.bayOpenAction;
        if (act && !act.isRunning()) {
          bayState.animating = false;
          bayState.open = !bayState.closing;
          bayState.closing = false;
          updateBayBtn();
        }
      }
      if (bayState.scanClosing && scan.t < 0) {
        mech.bayOpenAction?.stop();
        mech.bayCloseAction?.stop();
        bayState.scanClosing = false;
        bayState.animating = false;
        bayState.open = false;
        bayWeight = 1;
        updateBayBtn();
      }
      mech.mixer.update(dt);
      if (mech.setHeadLift) {
        let lift = bayState.open ? 1 : 0;
        if (bayState.animating) {
          const act = bayState.closing ? mech.bayCloseAction : mech.bayOpenAction;
          if (act) {
            lift = envAt(bayState.closing ? HEAD_CLOSE_ENV : HEAD_OPEN_ENV, act.time);
          }
        }
        mech.setHeadLift(lift);
      }
    }
    readoutClock += dt;
    if (readoutClock > 0.24) {
      readoutClock = 0;
      scrambleReadouts(scan.t >= 0);
    }

    if (!ready && intro > 20) {
      // safety: never keep the loader forever if a texture stalls
    }
  }

  if (rain) rain.update(dt, time);
  if (beams) beams.update(time);

  for (const card of fogCards) {
    card.lookAt(camera.position.x, card.position.y, camera.position.z);
    card.position.x += Math.sin(time * 0.05 + card.userData.seed) * 0.006;
    card.position.y += Math.sin(time * 0.07 + card.userData.seed * 2) * 0.004;
  }

  floor.material.uniforms.uTime.value = time;
  post.update(time);
  renderer.info.reset();
  post.composer.render();

  // dev hook: lets tools/flicker.mjs sample the finished frame before compositing
  if (window.__sampleFrame) window.__sampleFrame(time);

  requestAnimationFrame(tick);
}

requestAnimationFrame(tick);

/* ------------------------------- events --------------------------- */

window.addEventListener('resize', () => {
  layout();
  renderer.setSize(window.innerWidth, window.innerHeight);
  post.setSize(window.innerWidth, window.innerHeight, DPR);
});

window.addEventListener('pointermove', (e) => {
  const nx = (e.clientX / window.innerWidth) * 2 - 1;
  const ny = (e.clientY / window.innerHeight) * 2 - 1;
  cameraState.parallaxTarget.set(nx, -ny);
});

window.addEventListener('scroll', () => {
  const max = document.body.scrollHeight - window.innerHeight;
  cameraState.scroll = max > 0 ? Math.min(window.scrollY / max, 1) : 0;
}, { passive: true });

el.scanBtn?.addEventListener('click', startScan);
el.bayBtn?.addEventListener('click', toggleBay);
el.rescan?.addEventListener('click', startScan);

document.querySelector('#detector')?.addEventListener('pointerenter', () => {
  if (scan.t < 0 && scan.cooldown < 0 && !bayState.open && !bayState.animating) startScan();
});

window.addEventListener('keydown', (e) => {
  if (e.key.toLowerCase() === 's') startScan();
  if (e.key.toLowerCase() === 'b') toggleBay();
});

// expose for the screenshot harness
window.__app = {
  get ready() { return ready; },
  scene,
  get mech() { return mech; },
  get post() { return post; },
  get beams() { return beams; },
  get rain() { return rain; },
  THREE,
  startScan,
  toggleBay,
  setScroll(v) {
    cameraState.scroll = v;
    window.scrollTo(0, (document.body.scrollHeight - window.innerHeight) * v);
  },
  setCamera(pos, target) {
    cameraState.override = pos ? { pos, target } : null;
  },
  setYaw(v) {
    cameraState.yaw = v;
  },
  setRain(visible) {
    if (rain) rain.group.visible = visible;
  },
  hide(name, visible = false) {
    const o = scene.getObjectByName(name);
    if (o) o.visible = visible;
  },
  stats() {
    return {
      fps: fpsShown,
      calls: renderer.info.render.calls,
      tris: renderer.info.render.triangles,
    };
  },
};
