# STRIKER EUREKA - Mark V Archive

It started as a Blender model. Now it stands in the rain in your browser.

| In Blender |
| --- |
| ![Striker Eureka chest armour in Blender](STRIKER%20EUREKA%20FINAL/blender-stills/armed-hero.png) |
| Armour, decals, chest bay â€” all built and painted here. |

| On the site |
| --- |
| ![Striker Eureka on the site, chest lit](STRIKER%20EUREKA%20FINAL/site-stills/closed-hero.png) |
| Same mech, now lit by foglights with rain, reflections and film grain. Same scene, live in the browser. |

| | |
| --- | --- |
| ![Chest doors closed](STRIKER%20EUREKA%20FINAL/site-stills/closed-chest.png) | ![Chest doors open, missiles out](STRIKER%20EUREKA%20FINAL/site-stills/armed-hero-rain.png) |
| Doors shut. | Six missiles out. |

<table>
  <tr>
    <td width="1000">
      <img src="STRIKER%20EUREKA%20FINAL/blender-gifs/bay-threequarter-bay-open-close.gif" width="100%" alt="Blender close-up of the chest and shoulder" />
    </td>
  </tr>
  <tr>
    <td>
      Armour, decals, chest bay — all built and painted here.
    </td>
  </tr>
</table>

**Not a video.** It's a live 3D scene & real lights, real rain, and a chest missile bay that actually opens. Press the button and it arms it's iconic weapons.

Want the full set of pictures and animations? They're all in
[`STRIKER EUREKA FINAL/`](STRIKER%20EUREKA%20FINAL/), with a short guide in
[its README](STRIKER%20EUREKA%20FINAL/README.md).

## The build

A real-time Three.js scene of the Striker Eureka Jaeger (fan project),
rendered live from a Draco-compressed GLB in a rain/fog scene with wet-floor
reflections, directed foglight beams, a deep-scan sweep, GTAO, bloom and a
steel-monochrome grade. No pre-rendered footage.

### Run

```powershell
npm install
npm run dev      # http://localhost:5173
npm run build    # production build into dist/
npm run preview
```

Runs at 120 fps / ~62 draw calls on an RX 7600 at 1440Ã—900; it auto-drops
pixel ratio if sustained fps falls below 46.

### Layout

- `index.html` - HUD, hero copy, detector section, loader
- `src/main.js` - renderer, wet reflective floor, fog cards, scroll/parallax camera, scan + missile-bay state machines
- `src/mech.js` - GLB loading (Draco), Idle + additive BayOpen/BayClose clips, material look-dev (desaturated armour, rim light shader patch, feathered amber visor), draw-call merge, wireframe LOD overlay, rain splash-point sampling
- `src/beams.js` - the only practical lights: two shoulder foglights + chest floodlight (point lights with additive cones and lamp sprites) plus three orange glows, all parented to the animated bones they sit on
- `src/rain.js` - instanced rain streaks, surface splash bursts, ground rings; tinted by the beam lights
- `src/post.js` - EffectComposer chain: Render -> GTAO -> Bloom -> Grade -> SMAA -> Output
- `public/assets/striker.glb` - solid model (Draco, ~7 MB); `striker-wire.glb` - decimated wire LOD used for the scan sweep
- `public/draco/` - Draco decoder modules
- `tools/` - headless Edge/Puppeteer harnesses (not shipped): `shot.mjs` screenshots, `flicker.mjs` per-frame black-drop detector, Blender export/inspection scripts

### Assets

Model source: `Striker+Eureka+Rigged.blend` (not in this repo), from Sketchfab:
https://sketchfab.com/3d-models/striker-eurekastriker-berserkerrigged-bb0d95c2ba5b4bf0baa0748d052beb6f

### Rig / animation status

- **The source .blend is rigged, but has no body animation.** It contains one
  armature (`Striker_Eureka`, 410 bones) with `ARMATURE` modifiers on the
  meshes, and exactly four actions : `L_Blade1Action`, `L_Blade2Action`,
  `R_Blade1Action`, `R_Blade2Action`, 25 frames each (blade deploy only).
  Body animation is authored by the build scripts below.
- **The static website GLB is not rigged.** `tools/export_blend.py` applies
  the pose, converts everything to static mesh, clears parenting, and exports
  with `export_skins=False, export_animations=False` (`striker.glb` /
  `striker-wire.glb`: 65 static meshes, 0 skins, 0 animations).
  `src/mech.js` then bakes transforms and merges meshes by material, which
  would destroy skinning anyway.
- **Animated variant (revertable):** `public/assets/striker-anim.glb` is the
  same model exported skinned (418-joint skin with the bay build) with a looping **Idle**
  action authored by `tools/build_idle.py`: a 20 s look-around. The head
  turns about the world vertical (a held glance one way, a longer glance the
  other, then a short upward check), while the neck carries part of the turn
  and the chest/hips follow by about a degree. Keys are sparse and LINEAR
  with deliberate holds and small servo overshoots, so the motion reads
  machine-paced rather than organic; the feet are not animated and stay
  planted. The exporter samples the constrained FK/IK rig directly
  (`export_force_sampling`); do **not** bake matrices onto constrained deform
  bones, the constraints override them. Most of the model is 61 rigid meshes
  bone-parented to deform bones (only `ChestFoillerMesh` and `Neck` are
  skinned). The four blade actions are removed before export; the bay build
  ships Idle + BayOpen + BayClose (see Chest bay below). Rig copy with the
  action: `tools/striker-idle.blend` (bay rig: `tools/striker-bay.blend`). The loader
  uses the GLB when `USE_IDLE_ANIM` is true in `src/mech.js` and **falls
  back to the static GLB if it fails to load**; set the flag false (or
  delete the file) to revert instantly. Idle fades to the bind pose while a
  scan runs so the static wire overlay still aligns; rain splash points are
  recomputed from the live skeleton and bone hierarchy every frame, so the
  impacts stay on the armour through the head turn and the bay squat (the
  static fallback path keeps bind-pose points).
- **Walk archive:** the earlier 20 s two-step walk-in-place idle is kept
  intact at `public/assets/striker-walk.glb`, with its authoring script
  `tools/build_walk.py` and rig copy `tools/striker-walk.blend`. The archived
  clip is still named `Idle`; copy that GLB over `striker-anim.glb` to put
  the walk back on the site. `build_walk.py` writes only the walk paths, so
  it cannot overwrite the live idle.
- **Chest bay (shipped):** the WMB2x90 six-tube launcher is built in
  `tools/striker-bay.blend` - the two pectoral plates were extracted intact
  from `Chest` as hinged doors (`Bay_Door.L/R` bones under `DEF-spine.003`,
  outer surfaces unchanged), with contoured inner liners, tapered ribs
  and rotary latches, a fitted rim frame, and six stepped
  barrels in textured gunmetal (copies of the model's own 4K sets: brass
  bands, dark bores, loaded K-Stunner tips, gear-disc breeches) inside a
  textured housing that replaces the generic internals behind the plates.
  Each launcher rides its own `Bay_GunNN` bone and **pops diagonally
  forward/up out of the chest** into the armed position, while the arms
  swing into a braced firing guard (FK controls, fists curled) and the
  Jaeger settles into a planted-foot crouch - torso drops as one piece,
  spine hunches, IK knees bend, feet stay planted - and everything returns
  on close/scan. At full extension the six launchers pitch another 20 degrees above
  their original armed angle and the head servos lift both the visor control
  and the visible head 10 degrees; the
  shoulder lamps, chest flood and orange glows are parented to their bones,
  so the whole light rig rides the squat. **OPEN BAY** (hero
  button or `B` key) plays `BayOpen` (doors to 96 degrees, then the launchers pop
  centre-out with overshoot/settle) layered over the idle; **CLOSE BAY**
  retracts the launchers first, then latches the doors. Because the exporter
  bakes every bone into every clip, `src/mech.js` converts the bay clips to
  **additive deltas** and plays them over the full Idle clip (only `Bay_*`
  bones are exclusive to the bay), so the squat, doors, guns and arms layer
  on top of the visible Idle look-around instead of averaging with it. Two
  servo parents add the 10 degrees lift to both head chains: `HeadLiftServo` above
  the `head` control (visor light) and `HeadDeformLiftServo` above
  `DEF-spine006` (the bone that carries the visible `Head 1` mesh). A scan forces the bay
  shut and fades it to bind pose with the idle so the wire overlay aligns.
  Export notes (`tools/bay-probes/phase6_export.py`, in-memory only): Spine1/2
  SurfaceDeform meshes are baked at frame 1, then the pre-cut backup chest
  and the original `ChestFoillerMesh` (rendered as the aperture-cut
  `Bay_FoilCut` copy) are excluded; textures are downscaled to 2K in memory
  exactly as `build_idle.py` does. Because the Spine bake ships static (no
  skin, no bone parent), `mech.js` rigid-attaches Spine1/Spine2 to
  `DEF-spine.001` / `DEF-spine.002` at load (bind world transform
  preserved), so the waist plates follow the squat and settle back at
  bind when standing. Rollback: `tools/striker-anim-v1.glb` is
  the previous shipped bay (fixed barrels, no pop-out) and
  `tools/striker-anim-prebay.glb` predates the bay entirely; copy either
  over `striker-anim.glb` to revert.
- Component-level posing without the skeleton is still possible via the 65
  named static parts (`public/assets/striker-meta.json`) - that is the
  separate teardown project.

The GLBs in `public/assets/` were exported headlessly with textures
downscaled to 2K, rig/armature/widgets stripped, and the emissive visor
faceplate as real geometry (`SE_Visor`). See `tools/export_blend.py`.

## Scene direction: atmosphere and wetness

Reference used: `pacific-rim-gipsy-danger.avif`. Note that is **Gipsy
Avenger, a different Jaeger** - borrow only the atmosphere, lighting and
wetness principles, not its design (chest turbine reactor, decals, head).
The ship in that image is not part of the target look. The current scene is
deliberately a studio void (hero mech on an infinite reflective floor).

### Rain lit by the beams

In the reference, rain is only really visible where light hits it: streaks
flare inside the searchlight cones and against the lamps, because the
droplets scatter the beam toward camera (volumetric scattering). Implemented
in `src/rain.js`: besides the isotropic lamp halo, each streak now tests
whether it is *inside a beam cone* (per-light direction/cone-angle/length
uniforms, refreshed in world space every frame as the mech group turns) and
flares accordingly, while a low base opacity keeps unlit rain faintly visible
everywhere. `src/beams.js` cones were strengthened and given wider halo cones,
and low mist banks were added around the feet in `src/main.js`.

### Wet metal is more than reflection

The model already reflects (PMREM environment, low-ish roughness, mirror
floor), yet reads dry next to the reference. The missing pieces were:

- **Droplet normals.** Thousands of tiny beads on the surface, each
  perturbing the normal at high frequency. Highlights from the point lights
  break into sparkles instead of one smooth sheen - this is the main signal
  that a surface is rain-wet rather than polished.
- **Rivulets.** Vertical streaks running down the armour: in the streaks the
  surface is darker (water darkens the paint beneath it) and smoother
  (lower roughness), so they catch long highlights from the beams.
- **A separate water film.** A clearcoat layer (switch the body materials to
  `MeshPhysicalMaterial` with `clearcoat`, or fake it in the existing
  `onBeforeCompile` patch in `src/mech.js`) gives a second, sharp specular
  layer on top of the paint's own reflection.
- **Pooling.** Water collects in panel lines and crevices, darkening them
  and smoothing their roughness - wet darkening beyond what the ORM/AO maps
  already do.

Implemented procedurally in the `onBeforeCompile` patch in `src/mech.js`
(`uWet` per material: body/limbs 1.0, internals 0.7, lights/visor 0): hash
noise in **object space, in metres**, so detail is at true scale for a 76 m
hull. Visibility follows signed slope (by world-normal Y, linear):
50% on upward horizontals, rising to full on vertical
faces and on negative-slope undersides (e.g. the taper under the chest).
Droplet tiling is millimetre-scale, so it breaks
up highlights instead of reading as surface bumps; vertically stretched
grain makes sparse rivulet trails that are darker and smoother, plus a
fresnel water-film sheen (faked clearcoat; materials stay
`MeshStandardMaterial`). Rain streaks keep their earlier size; only their
opacity is cone-modulated in the shader (75% outside every beam cone,
brighter inside).

## Notes

- **Black-frame flicker / black square (fixed):** occasional NaN pixels in
  the HDR scene were spread by the bloom blur's separable kernel footprint
  into large black regions (whole frames at 5 mips; a ~317px square at 3
  mips), because additive NaN poisons every pixel it spreads over.
  `src/post.js` now uses a minimal bloom whose bright pass sanitizes
  non-finite/huge HDR values before any blur. Verified with
  `tools/flicker.mjs` (60 s, 0 drops) and `tools/gridprobe.mjs` (full-frame
  grid, 60 s, 0 drops).
- The "teardown module" (separate clickable components) is intentionally not
  part of this site - it is a separate project.
- `vite.config.js` excludes `tools/` and `dist/` from the dev watcher;
  screenshot writes there otherwise crash Vite's Windows watcher (EBUSY).

## Controls

- Mouse move: camera parallax
- Scroll: mech rotates / sinks as the detector section engages
- `S` key or **RUN DEEP SCAN**: wireframe scan sweep up the armour

