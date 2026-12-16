import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

/* STRIKER EUREKA FINAL — GIF encode for one family (site | blender).
 * Two-pass palette encode (palettegen -> paletteuse).
 * Usage: node tools/final-media/make_gifs.mjs site
 *        node tools/final-media/make_gifs.mjs blender bay-front
 */

const FFMPEG = 'C:/Program Files/ShareX/ffmpeg.exe';
const ROOT = 'C:/Users/Yusuf/orca/projects/Pacific Rim/STRIKER EUREKA FINAL';
const FRAMES = `${ROOT}/_frames`;
// the site frames carry film grain, which inflates palettes to tens of MB at
// 20 fps; denoise + 12 fps + ordered-free dithering keeps them web-shareable
const PREP = 'hqdn3d=10:7:12:12';

const family = process.argv[2] || 'site';
const onlyArg = process.argv[3] || 'all';
const only = onlyArg === 'all' ? null : onlyArg;
const WIDTH = Number(process.argv[4] || (family === 'site' ? 640 : 640));
const COLORS = Number(process.argv[5] || 96);
// source frames are 30 fps; keep every other one so the 15 fps GIF plays at
// real speed instead of drifting into slow motion
const STEP = 2;
const FPS = 15;

function framesIn(dir) {
  if (!fs.existsSync(dir)) return [];
  const all = fs.readdirSync(dir).filter((f) => f.endsWith('.png')).sort();
  return all.filter((_, i) => i % STEP === 0);
}

function encode(framesDir, outFile, frames) {
  if (!frames.length) return;
  const listFile = path.join(FRAMES, '_list.txt');
  fs.writeFileSync(listFile,
    frames.map((f) => `file '${path.resolve(framesDir, f).replace(/\\/g, '/')}'`).join('\n'));
  const palette = `${listFile}.png`;
  const pre = family === 'site' ? `${PREP},` : '';
  // -r on the concat input pins every image to 1/FPS so nothing is dropped
  // when the GIF muxer runs at the same rate
  const input = ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
    '-r', String(FPS), '-i', listFile];
  execFileSync(FFMPEG, [...input,
    '-vf', `${pre}scale=${WIDTH}:-1:flags=lanczos,palettegen=max_colors=${COLORS}:stats_mode=diff`, palette]);
  execFileSync(FFMPEG, [...input, '-i', palette,
    '-lavfi', `${pre}scale=${WIDTH}:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`,
    '-fps_mode', 'cfr', '-r', String(FPS), '-loop', '0', outFile]);
  fs.rmSync(listFile, { force: true });
  fs.rmSync(palette, { force: true });
  console.log('gif', path.basename(outFile),
    `${(fs.statSync(outFile).size / 1024).toFixed(0)} kB`, `${frames.length}f`);
}

/** Concatenate (frame copy) several sequences into one temp dir. */
function stitch(dir, parts) {
  fs.mkdirSync(dir, { recursive: true });
  for (const f of fs.readdirSync(dir)) fs.rmSync(path.join(dir, f), { force: true });
  let i = 0;
  for (const { src, frames } of parts) {
    for (const f of frames) {
      i += 1;
      fs.copyFileSync(path.join(src, f), path.join(dir, `${String(i).padStart(4, '0')}.png`));
    }
  }
  // already reduced to the target cadence in framesIn(), so list raw here
  return fs.readdirSync(dir).filter((f) => f.endsWith('.png')).sort();
}

let count = 0;
const outDir = `${ROOT}/${family}-gifs`;
fs.mkdirSync(outDir, { recursive: true });

for (const entry of fs.readdirSync(FRAMES)) {
  if (!entry.startsWith(`${family}-`) || entry.startsWith('_')) continue;
  const cam = entry.slice(family.length + 1);
  if (only && cam !== only) continue;

  const openDir = `${FRAMES}/${entry}/open`;
  const closeDir = `${FRAMES}/${entry}/close`;
  const openF = framesIn(openDir);
  const closeF = framesIn(closeDir);

  for (const [label, dir, frames] of [['open', openDir, openF], ['close', closeDir, closeF]]) {
    if (!frames.length) continue;
    encode(dir, `${outDir}/${cam}-bay-${label}.gif`, frames);
    count += 1;
  }

  if (openF.length && closeF.length) {
    const comboDir = `${FRAMES}/${entry}/combo`;
    const parts = [
      { src: openDir, frames: openF },
      { src: closeDir, frames: closeF },
    ];
    encode(comboDir, `${outDir}/${cam}-bay-open-close.gif`, stitch(comboDir, parts));
    count += 1;
  }
}

console.log('DONE', count, 'gifs in', outDir);
