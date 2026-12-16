import * as THREE from 'three';

/* ------------------------------------------------------------------ *
 *  Rain system
 *  - 180k tiny streak billboards (80k mobile), animated entirely in the vertex shader
 *  - splash bursts parented to the mech, oriented to surface normals
 *  - expanding impact rings on the wet floor
 *  - the mech's practical lights tint nearby rain
 * ------------------------------------------------------------------ */

const lightUniformSize = 3;

export class RainSystem {
  constructor({ scene, mechGroup, points, lights, beamData = [], count = 15000, radius = 50, height = 105}) {
    this.scene = scene;
    this.time = 50;
    this.lights = (lights || []).slice(0, lightUniformSize);
    this.beamData = beamData;
    this.radius = radius;
    this.height = height;
    this.mechGroup = mechGroup;
    this.density = Math.min(1, count / 18000);

    this.group = new THREE.Group();
    this.group.name = 'rain';
    scene.add(this.group);

    this.#buildRain(count, radius, height);
    if (points && points.length) this.#buildSurfaceSplashes(points);
    this.#buildGroundRings(60);
  }

  #lightUniforms() {
    const pos = [], col = [], power = [];
    for (let i = 0; i < lightUniformSize; i++) {
      const l = this.lights[i];
      pos.push(l ? l.position.clone() : new THREE.Vector3(0, -999, 0));
      col.push(l ? l.color.clone() : new THREE.Color(0, 0, 0));
      power.push(l ? l.userData.rainPower ?? 1.4 : 0);
    }
    return {
      uLightPos: { value: pos },
      uLightColor: { value: col },
      uLightPower: { value: power },
      uLightCount: { value: Math.min(this.lights.length, lightUniformSize) },
      uBeamDir: {
        value: [0, 1, 2].map((i) =>
          this.beamData[i]?.dir ? this.beamData[i].dir.clone() : new THREE.Vector3(0, -1, 0)),
      },
      uBeamCos: { value: [0, 1, 2].map((i) => this.beamData[i]?.cosOuter ?? 0.9) },
      uBeamLen: { value: [0, 1, 2].map((i) => this.beamData[i]?.length ?? 30) },
    };
  }

  #buildRain(count, radius, height) {
    const base = new THREE.PlaneGeometry(1, 1);
    const geo = new THREE.InstancedBufferGeometry();
    geo.index = base.index;
    geo.attributes.position = base.attributes.position;
    geo.attributes.uv = base.attributes.uv;
    geo.instanceCount = count;

    const offsets = new Float32Array(count * 3);
    const scales = new Float32Array(count * 10);
    const speeds = new Float32Array(count);
    const seeds = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.sqrt(Math.random()) * radius;
      offsets[i * 3] = Math.cos(a) * r;
      offsets[i * 3 + 1] = Math.random() * height;
      offsets[i * 3 + 2] = Math.sin(a) * r;
      scales[i * 2] = 0.002 + Math.random() * 0.0052;
      scales[i * 2 + 1] = 0.14 + Math.random() * 0.46;
      speeds[i] = 26 + Math.random() * 30;
      seeds[i] = Math.random();
    }

    geo.setAttribute('aOffset', new THREE.InstancedBufferAttribute(offsets, 3));
    geo.setAttribute('aScale', new THREE.InstancedBufferAttribute(scales, 2));
    geo.setAttribute('aSpeed', new THREE.InstancedBufferAttribute(speeds, 1));
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 1));

    const uniforms = {
      uTime: { value: 0 },
      uHeight: { value: height },
      uWind: { value: new THREE.Vector2(1, -5) },
      uColor: { value: new THREE.Color(0xd6e4ec) },
      // base opacity; the fragment shader cuts streaks outside every beam
      // cone to 75% of this and boosts streaks inside a cone well above it
      uOpacity: { value: 0.05 },
      ...this.#lightUniforms(),
    };

    const mat = new THREE.ShaderMaterial({
      uniforms,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      vertexShader: /* glsl */ `
        attribute vec3 aOffset;
        attribute vec2 aScale;
        attribute float aSpeed;
        attribute float aSeed;

        uniform float uTime;
        uniform float uHeight;
        uniform vec2 uWind;
        uniform vec3 uColor;
        uniform vec3 uLightPos[${lightUniformSize}];
        uniform vec3 uLightColor[${lightUniformSize}];
        uniform float uLightPower[${lightUniformSize}];
        uniform int uLightCount;
        uniform vec3 uBeamDir[${lightUniformSize}];
        uniform float uBeamCos[${lightUniformSize}];
        uniform float uBeamLen[${lightUniformSize}];

        varying vec2 vUv;
        varying vec3 vColor;
        varying float vAlpha;
        varying float vBeam;

        void main() {
          vUv = uv;

          float y = mod(aOffset.y - uTime * aSpeed, uHeight);
          float drift = (uHeight - y) * 0.09;
          vec3 p = vec3(
            aOffset.x + drift * uWind.x,
            y,
            aOffset.z + drift * uWind.y
          );

          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          mv.x += position.x * aScale.x * (0.6 + aSeed * 0.9);
          mv.y += position.y * aScale.y;

          float depth = -mv.z;
          vAlpha = smoothstep(12.0, 38.0, depth) * (1.0 - smoothstep(80.0, 150.0, depth));
          vAlpha *= 0.5 + aSeed * 0.5;

          vec3 c = uColor;
          float beam = 0.0;
          for (int i = 0; i < ${lightUniformSize}; i++) {
            if (i >= uLightCount) break;
            vec3 d = p - uLightPos[i];
            float dist2 = dot(d, d);
            float dist = sqrt(dist2);
            // soft halo around the lamp itself
            c += uLightColor[i] * (uLightPower[i] / (1.0 + dist2 * 0.03));
            // streaks inside a beam cone flare as they scatter the beam;
            // outside every cone only the faint base colour above remains
            vec3 dir = d / max(dist, 0.001);
            float cone = clamp((dot(dir, uBeamDir[i]) - uBeamCos[i]) * 9.0 + 0.5, 0.0, 1.0);
            float axial = clamp(1.0 - dist / uBeamLen[i], 0.0, 1.0);
            axial *= axial;
            c += uLightColor[i] * (cone * axial * uLightPower[i] * 2.6);
            beam = max(beam, cone * axial);
          }
          vColor = c;
          vBeam = beam;

          gl_Position = projectionMatrix * mv;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uOpacity;
        varying vec2 vUv;
        varying vec3 vColor;
        varying float vAlpha;
        varying float vBeam;

        void main() {
          float a = smoothstep(0.5, 0.15, abs(vUv.x - 0.5));
          a *= smoothstep(0.0, 0.25, vUv.y) * smoothstep(1.0, 0.75, vUv.y);
          // outside every cone: 75% opacity (still visible); inside a cone
          // up to ~2.2x, on top of the brighter beam colour from the vertex
          a *= mix(0.75, 2.2, clamp(vBeam, 0.0, 1.0));
          gl_FragColor = vec4(vColor, a * vAlpha * uOpacity);
        }
      `,
    });

    this.rainMat = mat;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = 4;
    mesh.name = 'rain-streaks';
    mesh.layers.set(1);
    this.group.add(mesh);
    this.rain = mesh;
  }

  #buildSurfaceSplashes(points) {
    const count = Math.max(700, Math.round(2200 * this.density));
    const base = new THREE.PlaneGeometry(1, 1);
    const geo = new THREE.InstancedBufferGeometry();
    geo.index = base.index;
    geo.attributes.position = base.attributes.position;
    geo.attributes.uv = base.attributes.uv;
    geo.instanceCount = count;

    const p = new Float32Array(count * 3);
    const n = new Float32Array(count * 3);
    const phase = new Float32Array(count);
    const scale = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      const s = points[(Math.random() * points.length) | 0];
      p[i * 3] = s.p.x;
      p[i * 3 + 1] = s.p.y;
      p[i * 3 + 2] = s.p.z;
      n[i * 3] = s.n.x;
      n[i * 3 + 1] = s.n.y;
      n[i * 3 + 2] = s.n.z;
      phase[i] = Math.random();
      scale[i] = 0.1 + Math.random() * 0.32;
    }

    geo.setAttribute('aPos', new THREE.InstancedBufferAttribute(p, 3));
    geo.setAttribute('aNormal', new THREE.InstancedBufferAttribute(n, 3));
    geo.setAttribute('aPhase', new THREE.InstancedBufferAttribute(phase, 1));
    geo.setAttribute('aScale', new THREE.InstancedBufferAttribute(scale, 1));

    const mat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uOpacity: { value: 0.14 },
        uColor: { value: new THREE.Color(0xd3e2ea) },
      },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
        attribute vec3 aPos;
        attribute vec3 aNormal;
        attribute float aPhase;
        attribute float aScale;

        uniform float uTime;
        varying vec2 vUv;
        varying float vAge;

        void main() {
          vUv = uv;
          float age = fract(uTime * 1.35 + aPhase * 7.31);
          vAge = age;

          vec3 n = normalize(aNormal);
          vec3 helper = abs(n.y) > 0.85 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
          vec3 t = normalize(cross(n, helper));
          vec3 b = cross(n, t);

          float grow = 0.25 + age * 1.6;
          vec3 p = aPos + n * (0.06 + age * 0.35) + (t * position.x + b * position.y) * aScale * grow;

          gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uOpacity;
        uniform vec3 uColor;
        varying vec2 vUv;
        varying float vAge;

        void main() {
          float d = length(vUv - 0.5) * 2.0;
          float a = smoothstep(1.0, 0.0, d);
          a *= smoothstep(0.9, 0.0, vAge);
          gl_FragColor = vec4(uColor, a * a * uOpacity);
        }
      `,
    });

    this.splashMat = mat;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = 5;
    mesh.name = 'surface-splash';
    mesh.layers.set(1);
    (this.mechGroup || this.group).add(mesh);
  }

  #buildGroundRings(spread) {
    const count = Math.max(90, Math.round(340 * this.density));
    const base = new THREE.PlaneGeometry(1, 1);
    base.rotateX(-Math.PI / 2);
    const geo = new THREE.InstancedBufferGeometry();
    geo.index = base.index;
    geo.attributes.position = base.attributes.position;
    geo.attributes.uv = base.attributes.uv;
    geo.instanceCount = count;

    const p = new Float32Array(count * 3);
    const phase = new Float32Array(count);
    const size = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const r = Math.sqrt(Math.random()) * spread;
      p[i * 3] = Math.cos(a) * r;
      p[i * 3 + 2] = Math.sin(a) * r - 4;
      phase[i] = Math.random();
      size[i] = 0.5 + Math.random() * 1.4;
    }

    geo.setAttribute('aPos', new THREE.InstancedBufferAttribute(p, 3));
    geo.setAttribute('aPhase', new THREE.InstancedBufferAttribute(phase, 1));
    geo.setAttribute('aSize', new THREE.InstancedBufferAttribute(size, 1));

    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: { value: 0 }, uOpacity: { value: 0.2 } },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      vertexShader: /* glsl */ `
        attribute vec3 aPos;
        attribute float aPhase;
        attribute float aSize;
        uniform float uTime;
        varying vec2 vUv;
        varying float vAge;
        void main() {
          vUv = uv;
          float age = fract(uTime * 1.1 + aPhase * 11.7);
          vAge = age;
          float s = aSize * (0.35 + age * 1.9);
          vec3 p = aPos + vec3(position.x * s, 0.015, position.z * s);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uOpacity;
        varying vec2 vUv;
        varying float vAge;
        void main() {
          float d = length(vUv - 0.5) * 2.0;
          float ring = smoothstep(0.62, 0.86, d) * smoothstep(1.0, 0.9, d);
          float core = smoothstep(0.28, 0.0, d) * 0.25;
          float a = (ring + core) * (1.0 - vAge) * (1.0 - vAge) * uOpacity;
          gl_FragColor = vec4(vec3(0.62, 0.8, 0.95), a);
        }
      `,
    });

    this.groundMat = mat;
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.position.y = 0.02;
    mesh.renderOrder = 2;
    mesh.name = 'ground-rings';
    mesh.layers.set(1);
    this.group.add(mesh);
  }

  update(dt, time) {
    if (this.rainMat) this.rainMat.uniforms.uTime.value = time;
    if (this.splashMat) this.splashMat.uniforms.uTime.value = time;
    if (this.groundMat) this.groundMat.uniforms.uTime.value = time;
    // keep beam-cone rain lighting aligned as the mech group turns/bobs
    if (this.beamData?.length && this.rainMat && this.mechGroup) {
      const u = this.rainMat.uniforms;
      const wp = this._wp || (this._wp = new THREE.Vector3());
      const wd = this._wd || (this._wd = new THREE.Vector3());
      const wq = this._wq || (this._wq = new THREE.Quaternion());
      const n = Math.min(this.beamData.length, lightUniformSize);
      for (let i = 0; i < n; i++) {
        const b = this.beamData[i];
        b.light.getWorldPosition(wp);
        u.uLightPos.value[i].copy(wp);
        if (b.beam) {
          // cone is parented to the same animated bone as its light
          b.beam.getWorldQuaternion(wq);
          wd.set(0, -1, 0).applyQuaternion(wq);
        } else {
          wd.copy(b.dir).transformDirection(this.mechGroup.matrixWorld);
        }
        u.uBeamDir.value[i].copy(wd);
      }
    }
  }
}
