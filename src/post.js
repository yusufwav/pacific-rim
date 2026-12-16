import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { SMAAPass } from 'three/addons/postprocessing/SMAAPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

/* GTAO normally writes every visible mesh into its depth/normal buffer.
 * Fog cards and beam billboards are transparent in the beauty pass but would
 * write solid depth there, stamping black rectangles into the AO result. */
class SceneGTAOPass extends GTAOPass {
  _renderOverride(renderer, overrideMaterial, renderTarget, clearColor, clearAlpha) {
    const hidden = this._hidden || (this._hidden = []);
    hidden.length = 0;
    this.scene.traverse((o) => {
      if (!o.visible) return;
      const mats = Array.isArray(o.material) ? o.material : o.material ? [o.material] : [];
      const transparent = o.isSprite || mats.some((m) => m && (m.transparent || m.blending !== THREE.NormalBlending));
      if (transparent) {
        o.visible = false;
        hidden.push(o);
      }
    });
    super._renderOverride(renderer, overrideMaterial, renderTarget, clearColor, clearAlpha);
    for (let i = 0; i < hidden.length; i++) hidden[i].visible = true;
  }
}

/* Minimal single-scale bloom with a sanitizing bright pass.
 *
 * Why not UnrealBloomPass: on Edge/ANGLE D3D11 (RX 7600) its multi-mip
 * chain intermittently turned occasional NaN pixels in the HDR scene into
 * large black regions — the separable blur spreads a NaN texel over its
 * whole kernel footprint (a sharp rectangle), and the additive composite
 * then poisons every pixel it touches (base + NaN = NaN = black). At 5 mips
 * that footprint covered the whole frame; at 3 mips it showed as an
 * intermittent ~317px black square. The scene produces isolated NaN pixels
 * sporadically (degenerate/silhouette normals in downstream shading), so
 * the fix is to sanitize at the bright pass: non-finite or negative HDR
 * values become 0 and huge values are clamped, before any blur can spread
 * them. Single quarter-res blur with growing steps replaces the mip chain. */
class BloomPass extends Pass {
  constructor(resolution, strength = 1, radius = 0.62, threshold = 0.74) {
    super();
    this.strength = strength;
    this.radius = radius;
    this.threshold = threshold;
    this.needsSwap = false;
    const w = Math.max(1, Math.round(resolution.x / 4));
    const h = Math.max(1, Math.round(resolution.y / 4));
    const rtOpts = { type: THREE.HalfFloatType, depthBuffer: false, stencilBuffer: false };
    this.rtBright = new THREE.WebGLRenderTarget(w, h, rtOpts);
    this.rtA = new THREE.WebGLRenderTarget(w, h, rtOpts);
    this.rtB = new THREE.WebGLRenderTarget(w, h, rtOpts);
    this._texel = new THREE.Vector2(1 / w, 1 / h);

    const vert = /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`;
    const fsOpts = { depthTest: false, depthWrite: false };
    this.brightMat = new THREE.ShaderMaterial({
      ...fsOpts,
      uniforms: { tDiffuse: { value: null }, uThreshold: { value: threshold } },
      vertexShader: vert,
      fragmentShader: /* glsl */ `
        uniform sampler2D tDiffuse;
        uniform float uThreshold;
        varying vec2 vUv;
        void main() {
          vec3 c = texture2D(tDiffuse, vUv).rgb;
          // sanitize: NaN -> 0, Inf/huge HDR -> clamped (per channel)
          c.r = (c.r == c.r) ? clamp(c.r, 0.0, 16.0) : 0.0;
          c.g = (c.g == c.g) ? clamp(c.g, 0.0, 16.0) : 0.0;
          c.b = (c.b == c.b) ? clamp(c.b, 0.0, 16.0) : 0.0;
          float luma = dot(c, vec3(0.299, 0.587, 0.114));
          float a = smoothstep(uThreshold, uThreshold + 0.04, luma);
          gl_FragColor = vec4(c * a, 1.0);
        }`,
    });
    this.blurMat = new THREE.ShaderMaterial({
      ...fsOpts,
      uniforms: { tDiffuse: { value: null }, uDir: { value: new THREE.Vector2(1, 0) } },
      vertexShader: vert,
      fragmentShader: /* glsl */ `
        uniform sampler2D tDiffuse;
        uniform vec2 uDir;
        varying vec2 vUv;
        void main() {
          vec3 sum = texture2D(tDiffuse, vUv).rgb * 0.227027;
          sum += texture2D(tDiffuse, vUv + uDir).rgb * 0.194594;
          sum += texture2D(tDiffuse, vUv - uDir).rgb * 0.194594;
          sum += texture2D(tDiffuse, vUv + uDir * 2.0).rgb * 0.121621;
          sum += texture2D(tDiffuse, vUv - uDir * 2.0).rgb * 0.121621;
          sum += texture2D(tDiffuse, vUv + uDir * 3.0).rgb * 0.054054;
          sum += texture2D(tDiffuse, vUv - uDir * 3.0).rgb * 0.054054;
          sum += texture2D(tDiffuse, vUv + uDir * 4.0).rgb * 0.016216;
          sum += texture2D(tDiffuse, vUv - uDir * 4.0).rgb * 0.016216;
          gl_FragColor = vec4(sum, 1.0);
        }`,
    });
    this.addMat = new THREE.ShaderMaterial({
      ...fsOpts,
      blending: THREE.AdditiveBlending,
      transparent: true,
      uniforms: { tDiffuse: { value: null }, uStrength: { value: strength } },
      vertexShader: vert,
      fragmentShader: /* glsl */ `
        uniform sampler2D tDiffuse;
        uniform float uStrength;
        varying vec2 vUv;
        void main() {
          gl_FragColor = vec4(texture2D(tDiffuse, vUv).rgb * uStrength, 1.0);
        }`,
    });
    this._fsQuad = new FullScreenQuad(null);
  }

  setSize(width, height) {
    const w = Math.max(1, Math.round(width / 4));
    const h = Math.max(1, Math.round(height / 4));
    this.rtBright.setSize(w, h);
    this.rtA.setSize(w, h);
    this.rtB.setSize(w, h);
    this._texel.set(1 / w, 1 / h);
  }

  render(renderer, writeBuffer, readBuffer) {
    // quads cover their targets fully, but autoClear must stay off or the
    // final additive quad would clear the base image out of readBuffer first
    const oldAutoClear = renderer.autoClear;
    renderer.autoClear = false;
    this._fsQuad.material = this.brightMat;
    this.brightMat.uniforms.tDiffuse.value = readBuffer.texture;
    renderer.setRenderTarget(this.rtBright);
    this._fsQuad.render(renderer);

    let read = this.rtBright;
    for (let i = 0; i < 5; i++) {
      const step = this.radius * Math.pow(1.7, i);
      this._fsQuad.material = this.blurMat;
      this.blurMat.uniforms.uDir.value.set(this._texel.x * step, 0);
      this.blurMat.uniforms.tDiffuse.value = read.texture;
      renderer.setRenderTarget(this.rtA);
      this._fsQuad.render(renderer);
      this.blurMat.uniforms.uDir.value.set(0, this._texel.y * step);
      this.blurMat.uniforms.tDiffuse.value = this.rtA.texture;
      renderer.setRenderTarget(this.rtB);
      this._fsQuad.render(renderer);
      read = this.rtB;
    }

    this._fsQuad.material = this.addMat;
    this.addMat.uniforms.tDiffuse.value = read.texture;
    this.addMat.uniforms.uStrength.value = this.strength;
    renderer.setRenderTarget(this.renderToScreen ? null : readBuffer);
    this._fsQuad.render(renderer);
    renderer.autoClear = oldAutoClear;
  }

  dispose() {
    this.rtBright.dispose();
    this.rtA.dispose();
    this.rtB.dispose();
    this.brightMat.dispose();
    this.blurMat.dispose();
    this.addMat.dispose();
    this._fsQuad.dispose();
  }
}

const GradeShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uVignette: { value: 0.9 },
    uGrain: { value: 0.04 },
    uAberration: { value: 0.0014 },
    uDesat: { value: 0.55 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uVignette;
    uniform float uGrain;
    uniform float uAberration;
    uniform float uDesat;
    varying vec2 vUv;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
    }

    void main() {
      vec2 c = vUv - 0.5;
      float r2 = dot(c, c);
      vec2 off = c * uAberration * (0.4 + r2 * 2.4);

      vec3 col;
      col.r = texture2D(tDiffuse, vUv + off).r;
      col.g = texture2D(tDiffuse, vUv).g;
      col.b = texture2D(tDiffuse, vUv - off).b;

      // cool the shadows, keep the highlights warm
      float lum = dot(col, vec3(0.299, 0.587, 0.114));
      col = mix(col, col * vec3(0.92, 0.99, 1.08), (1.0 - smoothstep(0.0, 0.45, lum)) * 0.55);

      // near-monochrome steel grade, but keep the amber visor alive
      float lum2 = dot(col, vec3(0.299, 0.587, 0.114));
      float warmth = clamp((col.r - col.b) * 6.0, 0.0, 1.0) * smoothstep(0.02, 0.35, lum2);
      col = mix(vec3(lum2), col, 1.0 - uDesat * (1.0 - warmth));
      // push surviving warm pixels (the visor) further orange instead of
      // merely protecting them from the steel grade
      col *= mix(vec3(1.0), vec3(1.22, 0.92, 0.48), warmth * 0.9);

      // HDR colour boost: bright saturated colours (lamp emissives) get
      // extra saturation and headroom so they stay vivid through the
      // OutputPass tonemap instead of washing toward white
      float hdrLum = dot(col, vec3(0.299, 0.587, 0.114));
      float hdrAmt = smoothstep(0.8, 3.0, hdrLum);
      col = mix(vec3(hdrLum), col, 1.0 + hdrAmt * 0.55);
      col *= 1.0 + hdrAmt * 0.35;

      // vignette
      float vig = smoothstep(0.95, 0.25, r2 * uVignette * 2.2);
      col *= mix(1.0, vig, 0.85);

      // very fine static grain, locked to the page
      float g = hash(vUv * vec2(1920.0, 1080.0)) - 0.5;
      col += g * uGrain * (0.4 + lum);

      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

export function createComposer(renderer, scene, camera) {
  const size = renderer.getSize(new THREE.Vector2());
  const dpr = renderer.getPixelRatio();

  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(dpr);
  composer.setSize(size.x, size.y);

  composer.addPass(new RenderPass(scene, camera));

  // ground-truth AO: cleans up the machine joints and kills reflections that
  // leak into areas the environment map should not reach
  const gtao = new SceneGTAOPass(scene, camera, size.x, size.y);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = 1.0;
  gtao.updateGtaoMaterial({
    radius: 6.5,
    distanceExponent: 1.0,
    thickness: 2.6,
    distanceFallOff: 1.0,
    scale: 1.2,
    samples: 16,
    screenSpaceRadius: false,
  });
  gtao.updatePdMaterial({
    lumaPhi: 10,
    depthPhi: 2,
    normalPhi: 3,
    radius: 8,
    radiusExponent: 1,
    rings: 2,
    samples: 16,
  });
  composer.addPass(gtao);

  const bloom = new BloomPass(new THREE.Vector2(size.x, size.y), 0.72, 0.62, 0.74);
  composer.addPass(bloom);

  const grade = new ShaderPass(GradeShader);
  composer.addPass(grade);

  const smaa = new SMAAPass();
  composer.addPass(smaa);

  composer.addPass(new OutputPass());

  return {
    composer,
    bloom,
    gtao,
    grade,
    setSize(w, h, pixelRatio) {
      composer.setPixelRatio(pixelRatio);
      composer.setSize(w, h);
      grade.uniforms.uTime.value = performance.now() / 1000;
    },
    update(time) {
      grade.uniforms.uTime.value = time;
    },
  };
}
