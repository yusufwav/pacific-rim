import fs from 'node:fs';

const p = 'C:/Users/Yusuf/orca/projects/Pacific Rim/src/mech.js';
let s = fs.readFileSync(p, 'utf8');
let ok = true;

const styleOld = `  if (mat.name === 'SE_Visor') {
    if (mat.map) mat.emissiveMap = visorGlowTexture(mat.map);
    mat.emissive.setHex(0xff7a12);
    mat.emissiveIntensity = 3.0;
    mat.toneMapped = true;
    mat.envMapIntensity = 0.15;
    mat.metalness = 0.45;
    mat.roughness = 0.38;
  }`;

const styleNew = `  if (mat.name === 'SE_Visor') {
    if (mat.map) mat.emissiveMap = visorGlowTexture(mat.map);
    mat.emissive.setHex(0xff6718);
    mat.emissiveIntensity = 2.6;
    mat.toneMapped = true;
    mat.envMapIntensity = 0.6;
    mat.color.setHex(0x8f8a80);
    mat.metalness = 1;
    mat.roughness = 0.6;
  }`;

const fadeOld = `        // dissolve the visor glow into the faceplate instead of ending on a face boundary
        float visorEdge = 1.0;
        visorEdge *= 1.0 - smoothstep(1.55, 2.55, abs(vVisorPos.x));
        visorEdge *= 1.0 - smoothstep(0.45, 1.45, vVisorPos.y);
        visorEdge *= smoothstep(-3.35, -2.45, vVisorPos.y);
        totalEmissiveRadiance *= mix(1.0, visorEdge, uVisorFade);`;

const fadeNew = `        // feather the visor glow out into the faceplate
        float visorEdge = 1.0;
        visorEdge *= 1.0 - smoothstep(1.5, 2.45, abs(vVisorPos.x));
        visorEdge *= 1.0 - smoothstep(0.35, 1.25, vVisorPos.y);
        visorEdge *= smoothstep(-3.35, -2.5, vVisorPos.y);
        totalEmissiveRadiance *= mix(1.0, visorEdge, uVisorFade);`;

if (!s.includes(styleOld)) { console.error('style block not found'); ok = false; }
else s = s.replace(styleOld, styleNew);

if (!s.includes(fadeOld)) { console.error('fade block not found'); ok = false; }
else s = s.replace(fadeOld, fadeNew);

if (!s.includes('function visorGlowTexture')) {
  const anchor = 'const desatCache = new Map();';
  const fn = `${anchor}
const visorCache = new Map();

/* Soft emissive mask derived from the body albedo. Drawing it at low
 * resolution and double-blurring it keeps the visor from reading as a
 * hard-edged decal. */
function visorGlowTexture(tex) {
  if (!tex || !tex.image || !tex.image.width) return null;
  if (visorCache.has(tex.uuid)) return visorCache.get(tex.uuid);

  const S = 512;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const ctx = c.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(tex.image, 0, 0, S, S);

  const data = ctx.getImageData(0, 0, S, S);
  const px = data.data;
  const mask = new Float32Array(S * S);
  for (let i = 0; i < S * S; i++) {
    const o = i * 4;
    const l = (px[o] * 0.299 + px[o + 1] * 0.587 + px[o + 2] * 0.114) / 255;
    mask[i] = 0.16 + Math.pow(l, 0.72) * 0.9;
  }

  const blur = new Float32Array(S * S);
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      let sum = 0;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const sx = Math.min(S - 1, Math.max(0, x + dx));
          const sy = Math.min(S - 1, Math.max(0, y + dy));
          sum += mask[sy * S + sx];
        }
      }
      blur[y * S + x] = sum / 9;
    }
  }

  for (let i = 0; i < S * S; i++) {
    const v = Math.min(1, blur[i]) * 255;
    const o = i * 4;
    px[o] = v;
    px[o + 1] = v;
    px[o + 2] = v;
    px[o + 3] = 255;
  }
  ctx.putImageData(data, 0, 0);

  const out = new THREE.CanvasTexture(c);
  out.colorSpace = THREE.SRGBColorSpace;
  out.wrapS = tex.wrapS;
  out.wrapT = tex.wrapT;
  out.flipY = tex.flipY;
  out.anisotropy = tex.anisotropy;
  visorCache.set(tex.uuid, out);
  return out;
}`;
  if (!s.includes(anchor)) { console.error('anchor not found'); ok = false; }
  else s = s.replace(anchor, fn);
}

if (!ok) process.exit(1);
fs.writeFileSync(p, s);
console.log('patched', p, s.length, 'bytes');
