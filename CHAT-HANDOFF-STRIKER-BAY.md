# CHAT HANDOFF — Striker Eureka missile bay (saved 2026-12-15)

> **Purpose of this file.** The user switched models (DeepSeek → Muse) mid-task and
> asked for the chat saved "in this state" so either model can continue without
> redoing the research/probing. **Muse continues first; if it struggles with
> Blender, DeepSeek resumes from this file.** v3 bay (per-gun pop-out,
> textured interior, rebuilt undersides, halved rise, rotary latches,
> inboard outer guns) shipped and verified live; Phase 11 fixed the
> mixer half-travel bug (Idle Bay tracks stripped). No pending phases.
>
> **Resume instruction for the next model:** read this whole file, then start at
> "Next move" (Phase 0). Do not redo reference gathering or chest probing. Do not
> touch any live site file until the user approves the Blender renders.

---

## 1. Objective (user's words, paraphrased only where noted)

- Build a high-quality **six-tube missile launcher with opening hatches** for
  Striker Eureka in **Blender first**, have the user review it, and only then port
  to three.js ("where I can't change things").
- The user has **approved the plan** (last substantive message: *"go ahead with
  your plan, just build it in blender first so i can see it before you commit to
  threejs"*). The current message just asks to save the chat for the model switch.
- Quality must match or exceed the rest of the model. No rush.
- Use the seven supplied reference images **and find as many additional references
  as possible** (done — see §7).
- Before starting, the assistant had to answer: situation / plan / feasibility /
  opinion (done — summarised in §4–§5; the user then said "go ahead").

## 2. Hard constraints (do not violate)

1. **Live site stays exactly as-is until Blender approval:** look-around idle
   live, walk archived, no regressions.
2. **Blender review gate:** no changing live GLBs, `src/mech.js`, `index.html`,
   or the site in any way until the user approves the bay renders/playblast.
3. **Downloads source is pristine:** `C:\Users\Yusuf\Downloads\Striker+Eureka+Rigged.blend`
   must never be modified. Work only on copies inside the project.
4. **Preserve the deep red/orange chest fixtures and the visor.** Do not modify
   `src/beams.js` (only practical lights; unrelated to this task).
5. **Idle motion stays subtle and mechanical:** no smooth sine "breathing",
   no excess amplitude. The bay is a separate on-demand action, NOT part of the
   ambient idle.
6. **Exporter rule (learned the hard way earlier):** the glTF exporter samples
   the evaluated constrained rig (`export_force_sampling`). Do NOT hand-bake
   matrices onto constrained deform bones — constraints override them.
7. Files are direct — **no git repo**. Changes are immediately live in the
   working directory. Be careful with paths.

## 3. Current verified state (2026-12-15, checked at save time)

Live assets in `public/assets/` — **unchanged by bay work**:

| File | Bytes | Notes |
|---|---|---|
| `striker-anim.glb` | 8,604,964 | LIVE look-around idle. SHA256 `8B1F528D1BF05A6CFF653CA879D2E7392824A588F8B920F4FDBD8D013D9620D1` |
| `striker-walk.glb` | 8,938,356 | Archived walk (clip still named `Idle`) |
| `striker.glb` | 7,223,352 | Static fallback model |
| `striker-wire.glb` | 386,632 | Decimated wire LOD for scan sweep |
| `striker-meta.json` | 18,920 | Static part names (teardown project data) |

- `tools/striker-bay.blend` (215,415,760 bytes, 2026-12-15 22:58) — **Phase 0
  done.** Copy of `striker-idle.blend` plus hidden full-copy snapshot
  `Chest_PRECUT_BACKUP` (own mesh data, `hide_viewport`+`hide_render`, same
  bone parent/dims as `Chest`). Source `striker-idle.blend` verified untouched
  (SHA256 `8550D601…A69` before and after). No bay geometry/bones/actions yet;
  67 objects, 410 bones, actions `['Idle']` (see `tools/bay-probes/phase0_setup.py`).
- `tools/striker-idle.blend` (211,612,918 bytes) — rig copy with the live
  `Idle` action; this is the **approved base** for the bay copy (see §4).
- `tools/striker-walk.blend`, `tools/striker+visor2.blend` — untouched archives.
- `npm run build` passes; `dist` GLB hash matches `public`.
- `tools/flicker.mjs 30`: **0 drops in 3,426 frames.**
- `gridprobe.mjs` "patched" 21 frames on patch 22 — **proven false positive:**
  frozen-pose probe (`tools/patchprobe.mjs`) showed a specular highlight sliding
  with the ~1° chest follow, not a black frame.

### Live idle (already built earlier, do not rebuild)

- 20 s, 30 fps, clip named **`Idle`**, built by `tools/build_idle.py`, rig in
  `tools/striker-idle.blend`.
- Beats verified: head **+13.04° at 2.70 s**, **−15.30° at 8.80 s**,
  **+4.83° yaw at the 14.95 s sky-check**, **0° at 20 s** (loop seam clean).
- Feet planted: max drift **0.000011 units**; seam matrix delta **0.0**.
- Sparse LINEAR keys with holds + small servo overshoots (machine-paced).
- Site screenshots reviewed at hero/front/¾/head angles — turns read, neck
  stays covered, no clipping. Shots in `tools/shots/idle/`.

### Walk archive (already done, leave intact)

- `public/assets/striker-walk.glb` + `tools/build_walk.py` +
  `tools/striker-walk.blend`. Clip still named `Idle`; copying that GLB over
  `striker-anim.glb` restores the walk. `build_walk.py` writes only walk paths.

## 4. Decisions already made

- **Full proper bay**, not the cheap "service-panel vent" compromise the
  assistant first floated. User chose the real thing.
- **Bay = dedicated showpiece action** triggered on demand, not part of idle.
- **Base file:** copy `tools/striker-idle.blend` → `tools/striker-bay.blend`.
  Rationale (accepted by user via "go ahead with your plan"): it already
  contains the approved visor/chest materials and the live `Idle` action, so
  the bay copy starts from the exact live rig; the Downloads original stays
  pristine. (`striker-idle.blend` derives from `striker+visor2.blend`, which
  derives from the Downloads source.)
- **Design target:** six tubes in a **3×2 grid**, long stepped barrels, two
  large pectoral hatches hinged at their outer edges opening outward; inner
  door faces carry structural ribs/hydraulics; dark gunmetal barrels with
  brass/ochre bands, worn edges, white stencils.
- **Approved defaults** (assistant proposed, user approved by going ahead):
  - Door swing **96°** (cap unless blockout proves more is safe).
  - **Loaded K-Stunner tips** visible in the muzzles.
  - **Fixed barrels with slight 4° up-cant**, no rack extension animation.
  - Three.js trigger (Phase 6, after approval) = third control in the hero
    action row next to `RUN DEEP SCAN` / `DETECTOR ARRAY` (`index.html:56-59`).
- **Track-filtering requirement (Phase 6):** the exporter bakes all 410 bones
  into every clip (verified: current GLB has 1,230 channels = 410 bones ×
  translation/rotation/scale). If `BayOpen` is exported the same way it would
  reset the head mid-idle, because its baked head tracks hold bind pose. Fix at
  load: filter bay clips to `Bay_*` tracks only, play them on top of `Idle`
  (disjoint bones). Known, contained.

## 5. Assessment already delivered to the user (for continuity)

The assistant's pre-build answer covered: situation (site live/untouched, bay
doesn't exist in the model, doors are already separate islands — see §6),
phased plan (§9), feasibility (high; risks = hinge clearance near shoulder
pauldron/vent trim, baked-track filtering, scan wire overlay lacking bay
geometry, budget +25–35k tris / +0.3–0.8 MB → stay under 10 MB GLB), and
opinion (strong yes; highest-value visual addition; keep on-demand).

## 6. Chest / door probe results (all verified in Blender 4.5 headless)

Blender: `C:\Program Files\Blender Foundation\Blender 4.5\blender.exe`
(run with `--background --factory-startup --python <script>`; the scripts open
the blend themselves).

### Scene / rig facts (`inspect_bay_scene.py` output)

- Scene `Scene`, frames **1–601**, **30 fps**, engine **CYCLES**, **no camera,
  no lights** in the file (add temp camera/lights only inside the bay copy).
- Armature `Striker_Eureka`, matrix_world = identity, actions exactly
  `['Idle']` (the 4 original blade actions were removed before idle export).
- `Chest` object: parent = armature, `parent_type = BONE`,
  `parent_bone = 'DEF-spine.003'`, **no modifiers**, 4 material slots
  `SE_Body, SE_Internals, SE_Limbs, SE_Lights`.
- Chest 24.24 × 26.54 × 33.86 units, **128,242 verts / 97,137 faces**,
  **19,353 loose components** (mostly tiny debris islands — ignore them).
- Chest matrix_world ≈ translation `(0.008, -2.86, 50.318)`, identity rotation.
- `DEF-spine.003` pose matrix at frame 1 ≈ same translation, axes permuted
  (bone Y↔Z) — normal.
- World bounds: min `(-12.12, -11.28, 42.33)`, max `(12.12, 15.26, 76.20)`.
  **Chest front is y ≈ −11.28** (Blender -Y is forward here). Shoulders at
  x ±10.53, z 61.49; head bone z 65.58–68.37.
- Materials (Blender nodes): `SE_Body/SE_Internals/SE_Limbs` are texture-driven
  Principled (base 0.588 grey, metallic 1.0, roughness 0.86 defaults under
  TEX_IMAGE maps + normal maps); `SE_Lights` simpler (base 0.8, metallic 0,
  roughness 0.5). Three.js re-styles them anyway (see §8).
- Chest is **rigid**: bone-parented, no vertex groups. Most of the model is the
  same (61 rigid bone-parented meshes; only `ChestFoillerMesh` and `Neck` are
  skinned). ⇒ **Adding bay bones as children of `DEF-spine.003` and rigid
  bone-parenting new meshes is viable** — the chest doesn't deform.

### The two door islands (the key discovery)

Connected-component analysis of `Chest` found the pectoral plates are already
separate islands, **43 verts / 58 faces each**, mirrored pair:

- Right (+X): component root vertex **142**, centre ≈ `(4.04, -8.38, 58.59)`
- Left (−X): component root vertex **9037**, centre ≈ `(-4.02, -8.38, 58.59)`
- Combined bbox per door ≈ `x 0.05..9.81, y -11.26..-5.97, z 54.31..61.79`
  (mirrored on −X). So the pair spans **x ±9.8, z 54.3–61.8** — exactly where
  the launcher belongs, split by the existing centre seam.
- Door boundary edges: **52 total** (26 per door) — clean cut lines.
- **Selection filter (robust, don't rely on root IDs after edits):**
  58 faces AND 43 verts AND centroid `y < -6`, `54 < z < 63`, `3 < |x| < 8`.
- **There are NO door bones and NO door vertex groups.** The two existing
  low front plates sometimes called "Door_L/R" in old notes are lower-chest
  service panels, not these. (No objects/bones named `Door*` exist at all —
  grep of `blend_info.json`/`rig_dump.txt` was empty.)
- Behind the plates: generic green service machinery (`SE_Internals`). The bay
  must be a self-contained module that visually replaces/hides that area.

### Palette render (visual proof)

`tools/shots/bayprobe/palette.png` — workbench ortho front view with components
coloured by face count. Mapping:

- **Red (58-face pair) = the two doors** — the big upper pectoral plates. ✔
- Blue (52-face pair) = vent band directly below doors (contains the red
  lens fixtures — **must stay fixed**, see §8).
- Green (98-face pair) = upper shoulder yoke straps.
- Yellow (123-face pair) = lower side plates.
- Magenta (44-face, centre `x -2.63..2.64, y -11.28..-8.96, z 52.31..55.32`)
  = centre buckle below the door seam — **stays fixed**; doors must clear it.

Reproduce with `tools/bay-probes/palette_chest.py` (copied into project; also
originally in `%TEMP%\opencode\`).

### Other components near the aperture (from `probe_chest.py`)

For collision awareness when cutting: several 52/44/42/36/33/32/30/29/28-face
`SE_Body` islands form the armour around/under the doors (lower chest, vent
band surrounds, side skirts), plus small `SE_Internals` clusters around
`z ≈ 60.3–61.1, y ≈ -5.4..-6.6` near the top centre behind the doors. The
aperture cut should take **only** the two 58-face islands; everything else
stays with `Chest`.

## 7. References (gathering complete — do not redo)

### Canon facts (Pacific Rim wiki, fetched via MediaWiki API)

The `websearch` tool is broken (HTTP 402; DuckDuckGo = bot challenge; Bing
irrelevant). Use direct URLs. Wiki API works:
`https://pacificrim.fandom.com/api.php?action=parse&page=<Title>&format=json&prop=wikitext`
and `action=query&prop=imageinfo` for file URLs. Static image CDN returns 403
to `Invoke-WebRequest`; use `curl.exe -L -A "<UA>" -e "https://pacificrim.fandom.com/"`.

- Weapon: **WMB2x90 Anti-Kaiju Missile Launcher** — six-barreled, chest-housed,
  **3 rounds per barrel = 18 K-Stunner warheads** (burrow then explode).
  Power move nickname **"Six Shooter"**. When disabled by EMP the launcher
  **stays open and exposed** (nice detail if we ever animate that).
- Striker Eureka: Mark-5, 76.2 m / 250 ft, 1,850 tons, Sydney Shatterdome,
  pilots Herc + Chuck Hansen. 90ER11 amber visor.

### Image sets

Temp dir `C:\Users\Yusuf\AppData\Local\Temp\opencode\bayrefs\` (15 files,
~650 KB–1 MB each): `film-bay.png`, `toy-bay.png`, `statue-bay.png`,
`cannons.png`, `film.png`, `toy.png`, `statue.png`, `custom.png`,
`custom-bay.png`, `dark.png`, `render.png`, `render-bay.png` (cropped
chest/bay refs from the user's 7 + web finds), plus wiki downloads
`akm-closeup.png` (137,774), `missiles.jpg` (458,396), `reload.jpg` (202,532).

Also in `C:\Users\Yusuf\Downloads\` (user-supplied, viewed):
`AKM-Close-Up.webp` (best film ref: open bay, barrel depth, hatch inner
faces — same shot as wiki `akm-closeup.png`),
`alacardtextures-canones.jpg` (= `cannons.png`: six stepped barrels, brass
bands, rear gear discs — best barrel-detail ref),
`1300x-Striker4.jpg` (NECA figure, clearest 3×2 + door-swing front view),
`im3ages.jpg` (LingJiHun statue promo, open bay front),
`1440wpacific_rim_heavy_mecha_striker_eureka.jpg.webp` (2026 Legendary statue
close-up), `image1s.jpg` (rain film still, = wiki `missiles.jpg`),
`im4ages.jpg` (ACC custom figure, open bay).

Sketchfab API also works for model counts if ever needed:
`https://api.sketchfab.com/v3/search?type=models&q=striker%20eureka&count=24`
(first hit `f6977e3f…` is the source model family). Not needed further.

### Design read from references

- **Layout:** 3 columns × 2 rows, barrels long and stepped (muzzle collar →
  barrel → wider breech), dark gunmetal, ochre/brass band rings + longitudinal
  straps, worn edges, white stencil markings, black bores.
- **Doors:** two large pectoral plates, outer-edge hinges, swing forward/out.
  Inner faces: ribbed structure, hinge arms, hydraulic rams, panel lines.
- **Rack surroundings:** gear discs at barrel breeches (right side in
  `cannons.png`), cable looms, frame rails, cold service lighting.
- Film stills show barrels protruding well forward of the door plane when
  open; doors open to roughly perpendicular.

## 8. Three.js side facts (for Phase 6 — not now, but recorded)

- `src/mech.js` (~21.5 KB): `USE_IDLE_ANIM = true` (line 90). Loads
  `/assets/striker-anim.glb` (Draco), `AnimationMixer`, finds clip by name
  **`Idle`**, `LoopRepeat` Infinity. **If the clip is missing, `mixer = null`
  silently** and it falls back to static `striker.glb` — respect this.
- Skinned path **skips `mergeMeshes`** (must keep skeleton intact); static
  path merges 122 meshes → 5 materials, 1 draw call each.
- Materials restyled in `styleMaterial()` (line 316): desaturation via canvas
  textures, wetness `onBeforeCompile` patch (`uWet`: Body/Limbs 1.0,
  Internals 0.7, Lights/Visor 0), rim light. `SE_Lights` chest rect fixtures
  are split out by `isChestRectCenter()` (mech-local `y 52.5–57.5`,
  `z 6.5–10.5`, `|x| 3.5–8.5` — note: three.js mech-local axes differ from
  Blender world; don't confuse them) and forced deep red emissive
  `0xff3300` × 2.2. **These red fixtures must survive the bay work.**
  `SE_Visor`: emissive `0xff6a00` × 2.6 with luminance-mask emissiveMap
  (`visorGlowTexture`). New bay materials with unknown names pass through
  unstyled — if Phase 2 adds `SE_Bay*` materials, Phase 6 should add
  `styleMaterial` cases (wetness etc.) for consistency.
- `src/main.js`: scan state machine (lines ~399–435, 540–551). During scan,
  `idleAction.weight` fades to **0** so the static wire overlay aligns with
  bind pose. ⇒ Phase 6: scan must also force bay closed / fade bay weight 0.
  Buttons wired at lines 600–604 (`#scan-btn`, `#rescan`).
- `src/beams.js` — **do not modify** (user constraint).
- Verification harnesses in `tools/`: `idleprobe.mjs` (idle beats/feet),
  `flicker.mjs`, `gridprobe.mjs`, `patchprobe.mjs`, `probe_orange2.mjs`
  (visor/red-fixture colour probe — reuse as regression check), `shot.mjs`.
  Dev server `http://localhost:5173/`; headless Edge via puppeteer-core.

### GLB animation inspection (verified)

`tools/bay-probes/glb_anim_inspect.mjs` (run: `node <script> <file.glb>`):
live `striker-anim.glb` = 476 nodes, 65 meshes, 1 skin, **1 animation `Idle`
with 1,230 channels/samplers = all 410 bones × T/R/S**, key counts 2–601.
This is why Phase 6 must filter bay-clip tracks to `Bay_*` only.

## 9. The plan (approved — execute in order)

**Phase 0 — setup.** Copy `tools/striker-idle.blend` → `tools/striker-bay.blend`.
Work only there. (Downloads source and `striker-idle.blend` stay pristine.)

**Phase 1 — blockout (the make-or-break step).**
- Extract the two 58-face door islands (filter in §6) out of `Chest` into two
  new objects `Bay_Door.L` / `Bay_Door.R`, preserving outer surfaces **exactly**
  (no re-topology of the visible skin). Remove those faces from `Chest` so the
  aperture is real; closed pose must be visually identical to today.
- Build aperture frame + inner shadow-box housing that hides the generic
  `SE_Internals` behind it.
- Place six barrel proxies (3×2) inside the housing.
- Hinge axes at the doors' outer edges, nudged slightly forward/outboard.
  Test swing **0° / 45° / 90° / 96°** against: shoulder pauldrons, neck/head,
  blue vent band + red fixtures, magenta centre buckle. Cap at 96° unless
  clearance proves more.
- Render blockout stills at those angles. **This is the first user checkpoint.**

**Phase 2 — detail.**
- Doors: add hidden inner shell (thickness behind outer skin, offset +Y),
  rim, hinge arms, centre latch block, inner structural ribs.
- Rack: six stepped barrels — lathe/cylinder profile: muzzle collar, barrel
  tube, wider breech; dark bore (inner cylinder); brass/ochre band rings +
  longitudinal straps; loaded K-Stunner tip visible in each muzzle; breech
  blocks + gear discs; cable looms; frame rails; two cold service lamps
  (small emissive boxes, subtle).
- Colours: match existing weathered grey/brass language; reuse
  `SE_Body/SE_Internals/SE_Limbs` where sensible, add dedicated bay materials
  if needed (record names for Phase 6 styling).

**Phase 3 — rig.**
- Add bones `Bay_Door.L`, `Bay_Door.R` (children of `DEF-spine.003`) at the
  hinge lines. Rigid bone-parent the door objects exactly like `Chest`
  (parent_type BONE; `Chest` has no armature modifier — follow that pattern,
  then **verify with a test export** that bone-parented rigid meshes appear
  correctly parented/animated in the GLB node hierarchy).
- Closed/bind pose = original pose. No rack bone (barrels fixed, 4° up-cant
  baked into geometry).
- **Checkpoint:** confirm joint count 410 → 412, doors move with bones,
  nothing else shifts.

**Phase 4 — animate.**
- `BayOpen` ≈ 2.2 s: latch pulse → outward swing to 96° with ~1.5° overshoot
  and settle. `BayClose` ≈ 2.0 s: firm swing → latch. LINEAR-ish mechanical
  keys with holds (match `build_idle.py` style), no sine easing.
- Keep `Idle` action intact and free of bay-bone keys (rest values only).

**Phase 5 — review gate (user approval required).**
- Renders: closed front/¾/side; open at 45°/90°/96°; inner-door close-up;
  barrel close-up; turntable; short open/close playblast (low-res mp4/gif).
- Save under `tools/shots/bay/` (pattern follows `tools/shots/idle/`).
- **Stop. User reviews. Iterate in Blender until approved.**

**Phase 6 — three.js port (ONLY after approval).**
- Export ONE glb with `Idle` + `BayOpen` + `BayClose` (extend the
  `export_scene.gltf` settings from `build_idle.py:259-286`: force sampling,
  ACTIONS mode, Draco, slide-to-zero, rest-position armature…) to a **new**
  staging path first (e.g. `tools/striker-bay-test.glb`); inspect with
  `glb_anim_inspect.mjs`; only then replace `public/assets/striker-anim.glb`.
- `src/mech.js`: load bay clips, **filter channels to `Bay_*` node names**,
  `LoopOnce` + `clampWhenFinished`; add `styleMaterial` cases for any `SE_Bay*`
  materials. Preserve the `Idle`-missing fallback behaviour.
- `index.html` + `src/main.js`: third hero button (e.g. `OPEN BAY`/`LAUNCHER`),
  toggle open/close, disable during scan; scan forces bay closed + weight 0.
- Verify: `npm run build`, `idleprobe.mjs` (idle beats unchanged), bay
  open/close screenshots at hero/front/¾, `flicker.mjs`, red-fixture/visor
  regression via `probe_orange2.mjs`, walk archive untouched.
- Update `README.md` "Chest bay" bullet (currently lines 76–80) to describe
  the real launcher + trigger.

**Budget guardrails:** +25–35k triangles, +0.3–0.8 MB compressed
(stay < 10 MB total GLB), 2–3 new bones, ~10 extra draw calls.

## 10. Risks / unknowns to watch in Blender

1. **Hinge clearance** (main risk): outer hinge near pauldron; bottom edge
   sweeps near vent band/buckle. Blockout first; 96° cap.
2. **Rigid bone-parent export mechanics:** confirm how exporter treats
   bone-parented non-skinned meshes (test export in Phase 3 before animating).
3. **Track baking:** any exported clip carries all bones — Phase 6 filtering
   is mandatory (already decided, §4).
4. **Scan overlay:** wire GLB has no bay — Phase 6 forces closed during scan.
5. **Door thickness:** outer skin alone will show hollow backside when open —
   inner shell + rim in Phase 2 is not optional.
6. Aperture edges: cutting islands out of a 19k-component mesh — work on a
   duplicated mesh / use bmesh island selection; keep a pre-cut copy of
   `Chest` in the bay blend (hide, don't delete) until Phase 5 approval.

## 11. Relevant files

| Path | Role |
|---|---|
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\striker-idle.blend` | **Bay base** (live Idle + approved materials). Copy → `striker-bay.blend` |
| `C:\Users\Yusuf\Downloads\Striker+Eureka+Rigged.blend` | Pristine source. **Never modify** |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\striker+visor2.blend` | Visor/chest-colour working source (idle's parent) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\public\assets\striker-anim.glb` | Live idle GLB — untouched until Phase 6 approval |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\public\assets\striker-walk.glb` | Archived walk — leave intact |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\build_idle.py` | Idle authoring + export settings to reuse (lines 259–286) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\build_walk.py` | Walk builder (writes only walk paths) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\src\mech.js` | Loader/materials; `Idle`-only clip lookup (line 108) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\src\main.js` | Scan machine (fades idle weight), button wiring |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\src\beams.js` | **Do not modify** |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\index.html` | Hero actions lines 56–59 (future bay button) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\README.md` | Docs; chest-bay bullet lines 76–80 to update in Phase 6 |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\bay-probes\` | Copied probe scripts (this handoff's evidence) |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\shots\bayprobe\palette.png` | Component colour map render |
| `C:\Users\Yusuf\orca\projects\Pacific Rim\tools\shots\idle\` | Verified live-idle screenshots |
| `C:\Users\Yusuf\AppData\Local\Temp\opencode\bayrefs\` | 15 reference images (temp — may not persist; key ones also in Downloads) |
| `C:\Users\Yusuf\Downloads\AKM-Close-Up.webp`, `alacardtextures-canones.jpg` | Best film/barrel refs (persistent) |

## 12. Probe / temp scripts (copied into `tools/bay-probes/`)

- `probe_chest.py` — component bounds/faces/materials for `Chest`; produced §6.
- `palette_chest.py` — colours components by face count + workbench ortho
  render → `tools/shots/bayprobe/palette.png`. Colour key: red 58 = doors,
  blue 52 = vent band, green 98 = shoulder yoke, yellow 123 = lower sides,
  magenta 44 = centre buckle.
- `inspect_bay_scene.py` — scene/rig/chest/door/material dump (§6).
- `glb_anim_inspect.mjs` — parse GLB JSON chunk, list animation channels
  per clip/node (§8). Usage: `node glb_anim_inspect.mjs <file.glb>`.

Run Blender probes headless:
`& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background --factory-startup --python <script>`
Scripts open `tools/striker-idle.blend` themselves and only print / render to
`tools/shots/bayprobe/` — they do not save blends. Keep it that way for probes.

## 13. Next move (resume here)

1. ~~**Phase 0**~~ **DONE 2026-12-15:** `striker-bay.blend` created from
   `striker-idle.blend`; hidden `Chest_PRECUT_BACKUP` snapshot inside it
   (`tools/bay-probes/phase0_setup.py`). **Stopped before Phase 1 at the
   user's request.** Note for Phase 6: delete/exclude the backup before any
   export so it never ships as a second chest.
2. ~~**Phase 1 blockout**~~ **DONE 2026-12-15** (`tools/bay-probes/phase1_blockout.py`
   + `phase1_fix.py` + `phase1_render.py`; renders `tools/shots/bay/blockout-*.png`):
   doors `Bay_Door.L/R` extracted intact (58 faces, hinge origins
   `(±9.95,-6.7,59.0)`, bone-parented to `DEF-spine.003`), aperture cut in
   `Chest` (97,021 polys), footprint-prism `Bay_Housing` + `Bay_RackBack` +
   6 barrel proxies (cols x ±4.8/0, rows z 56.9/60.0, muzzles y −7.0/−5.0,
   r1.4, 4° cant). Swing 0–96° clears shoulders/neck/vents/buckle in renders.
   **Foil handling:** original `ChestFoillerMesh` intact (240 polys) but
   `hide_render=True` (it's the Spine1/Spine2 SurfaceDeform target — deleting
   faces breaks them); visible copy `Bay_FoilCut` (206 polys, aperture faces
   deleted) renders instead. **Export caution (Phase 6):** original foil must
   not ship — delete it in the export copy after Spine sampling is verified.
   **Known Phase-2 fix list:** (a) fixed centre strip of `Chest` mesh at x≈0
   (front y≈−9.1, z56–61) occludes centre barrels — cut faces with
   centre `|x|<1, z>54.5, y<−6`; (b) existing `SE_Internals` bits visible in
   gaps around housing — fitted rim/housing widening must cover; (c) upper
   row caps peek above door top notch at throat when closed — lower rows or
   top filler rim; (d) rectangular rim bars were removed (poked through
   sloped doors) — Phase 2 builds footprint-fitted rim.
3. ~~Present blockout renders~~ **User approved → Phase 2 DONE 2026-12-15**
   (`tools/bay-probes/phase2_detail.py` + `phase2_fix.py` + `phase2_render.py`;
   renders `tools/shots/bay/detail-*.png` incl. Cycles closed/open/closeups):
   centre strips cut (32f); **bay volume cleared inside Chest** (22,440 faces
   inside footprint prism deleted → Chest 74,549 polys; closed exterior
   verified flush in Cycles); doors gained inner shell (+0.55 offset),
   perimeter rim ribbon, 3 ribs/door, hinge arms+knuckles, ram housing,
   brass latch blocks (all parented to door objects, follow swing — verified
   3.53u travel); footprint rim frame+skirt; housing/rackback retained.
   Six detailed barrels replace proxies: stepped profile
   (open collar/neck/tube/chamber/endcap), open brass band tubes, muzzle rim
   torus, dark bore disc + recessed K-Stunner cone tip + brass tip band,
   4 longitudinal rails, breech block, side gear disc+hub+12 teeth — joined
   per barrel `Bay_Barrel_0_0..1_2`. Rows lowered to z 56.7/59.6 (muzzles
   y −7.0/−5.0). Plus `Bay_RackFrame`, merged `Bay_Cables` (4 looms + 6 stubs),
   `Bay_Lamps` (2 emissive). Latch post deleted (occluded centre barrels).
   New materials: `SE_BayGunmetal/SE_BayBrass/SE_BayBore/SE_BayTip/SE_BayCable/
   SE_BayLamp/SE_BayInnerDoor` (+ existing `SE_BayHousing`). Bay total 7,309
   polys / 39 objects. Cycles renders: closed flush w/ textures+red fixtures
   intact; open 96° shows 6 muzzles/tips, door-inner ribs on right door.
   Notes for later phases: hinge knuckles protrude ~0.5u at door outer edges
   when closed (reads as hinge hardware, kept); door-attached detail is
   11 objects/door — consider joining into the door mesh at Phase 3/6 export
   prep to save draw calls; tips read mainly as recessed cone+dot from front.
4. ~~**Phase 3 rig**~~ **DONE 2026-12-15** (`tools/bay-probes/phase3_rig.py` +
   `phase3_export.py` + `phase3_render.py`): bones `Bay_Door.L/R` created
   (edit head/tail `z 58→60` at `(±9.95,-6.7)`, parent `DEF-spine.003`,
   deform=True, QUATERNION pose mode default); doors reparented to them
   (world preserved, bbox err <0.005 vs Phase-1 signature). **Rotation sign
   for Phase 4: pose-bone local-Y: R +96°, L −96°** (verified: +90 moves R
   door centre +6.93x/−3.10y forward-out). Door detail follows via object
   hierarchy. Frame-300 closed render flush (idle follow OK).
   **Test export** `tools/striker-bay-test.glb` (9,401,092 B): skin joints
   **412**, Idle 1,236 channels; hierarchy verified: `Bay_Door.R` bone node →
   door mesh node → 11 detail children; barrels under `DEF-spine.003`.
   **Export MUST include build_idle's in-memory 2K image downscale**
   (now in phase3_export.py) or GLB balloons to 34 MB (4K textures).
   **Phase-6 export-copy exclusions:** test GLB still contains
   `Chest_PRECUT_BACKUP` (node 45, hide_viewport NOT excluded by exporter)
   and original `ChestFoillerMesh` (node 513) — delete both in the export
   copy (foil after verifying Spine1/2 sampling without it); clean size
   then ~8.9 MB. Renders: `tools/shots/bay/rig-*.png`.
5. ~~**Phase 4 animate**~~ **DONE 2026-12-15** (`tools/bay-probes/phase4_animate.py`):
   `BayOpen` f1–67 (2.2 s): 0° dwell→38°→78°→94°→**97.5° overshoot**→95.2°→96°
   settle. `BayClose` f1–61 (2.0 s): 96° hold→55°→18°→2.5°→0° latch→1.4°
   rebound→0°. QUATERNION about bone-local Y (R+, L−), LINEAR keys, 8 fcurves
   each (Bay bones only), `use_fake_user=True` (required or actions vanish on
   save). Verified on reopen: Idle untouched (20 fcurves, 5 orig bones),
   beat centres exact (latch/end = rest centre delta 0,0,0), mid-swing
   diagnostic renders `tools/shots/bay/anim-*.png` clear of vents/buckle.
   Saved state: active action `Idle`, Bay pose identity at frame 1.
6. ~~**Phase 5 review package**~~ **DONE 2026-12-15** (`phase5_stills.py` +
   `phase5_sequences.py`, ffmpeg GIFs; blend untouched — renders in-memory):
   Cycles: `review-closed-threequarter`, `review-open45-front`,
   `review-open90-front`, `review-open96-threequarter` (+ Phase 2
   `detail-closed-front/open96-front/open96-closeup/doorinner-right/
   barrel-closeup` — identical geometry, reused). `turntable.gif` (36 orbit
   frames @ open-96), `playblast.gif` (BayOpen+BayClose action renders @15fps
   loop). All under `tools/shots/bay/`.
7. ~~**Phase 6 three.js port**~~ **DONE 2026-12-16 (user approved Phase 5)**:
   `tools/bay-probes/phase6_export.py` (in-memory: Spine1/2 evaluated-bake +
   modifier clear, delete backup+original foil, 2K downscale) →
   `tools/striker-bay-test.glb` 8,886,964 B (Spine POSITION min/max/count
   identical to pre-cleanup export; joints 412; clips BayClose/BayOpen/Idle).
   Shipped to `public/assets/striker-anim.glb` (SHA256 `A3327686…D11DE`;
   pre-bay rollback at `tools/striker-anim-prebay.glb`).
   `src/mech.js`: Bay clips filtered to Bay_Door tracks — **three.js
   sanitizes node names in track names (`Bay_DoorR.quaternion`)**, matcher
   accepts both forms; LoopOnce+clamp; `SE_Bay*` wet-uniform map + lamp
   emissive boost. `src/main.js`: OPEN/CLOSE BAY button + `B` key state
   machine (poll-free completion via isRunning, weight-fade with scan,
   scan force-close + reset, button re-enabled at scan end).
   `index.html`/`style.css`: bay button + disabled style. README updated.
   Verified live: bay probe open→close→scan-force-close cycle all states
   correct (`tools/shots/bay/site-*.png`); idleprobe beats unchanged
   (+13.04°/15.30°, errors []); flicker 0 drops/3,589 frames; visor sat 60.5;
   `npm run build` passes, dist GLB hash == public. **Project complete.**

8. ~~**Phase 7 v2 detail + pop-out (Blender)**~~ **DONE 2026-12-16, awaiting
   user approval before re-ship:** user found v1 interior too plain/low-poly
   and missing the rack pop-out. Rebuilt in Blender (`phase7_detail.py` +
   `phase7_animate.py` + `phase7_stills.py`/`phase7_sequences.py`):
   textured copies of the model's own 4K sets (`SE_BayTexDark` from
   SE_Internals, `SE_BayTexLight` from SE_Body) on housing (planar UVs
   generated — it had none), rim, inner doors, ribs, rack; barrels rebuilt
   48-seg with collar bolts, tube rings, domed breech + bolt circle, ogive
   tips, bore tubes, 6 rails, hydraulic line, toothed gears (16), pistons —
   bay total **30,453 polys** (v1: 7,309). New `Bay_Rack` bone (413 total);
   barrels/frame/rackback/cables parented to it. Animation re-authored:
   BayOpen 2.35 s (doors open, then rack pops **(0,−5.0,+1.5)** + −3° pitch
   with overshoot), BayClose 2.6 s (rack retracts first, doors latch after).
   Conversion verified exact in-script. Review: `tools/shots/bay/v2-*.png`,
   `turntable-v2.gif`, `playblast-v2.gif`. **Live site still runs v1**
   (`A3327686…`) until user approves v2.
9. ~~**Phase 7 v2**~~ superseded by Phase 8 below (rack version clipped).
10. ~~**Phase 8 v3 fixes (Blender)**~~ **DONE 2026-12-16, awaiting approval:**
    user flagged rack clipping + plain interior. Audited v2 on 10-split
    sheets (`audit-v2-*-sheet.png`). Rebuilt (`phase8_detail.py` +
    `phase8_trim.py` + `phase8_animate.py`): **per-gun bones `Bay_Gun00..05`**
    (Bay_Rack bone + rectangular RackFrame deleted; RackBack now static),
    barrels rebuilt slimmer (collar R1.24/tube1.12/chamber1.32) parented
    per-gun with own cable looms, housing top wall + rim top strip trimmed
    open so tubes exit over the aperture edge. Door undersides rebuilt:
    contoured liner + recessed panel, perimeter rim tube + conduit, tapered
    ribs + X-braces, interleaved hinge knuckles + static axle pin/caps,
    triangular gussets, angled ram, latch claw. Bay total **43,361 polys**,
    62 objects, 418 bones. Animation: doors as Phase 7; guns pop
    **(0,−5,+1.1)** + −2° pitch, staggered centre-out ≤0.12 s (BayOpen
    1..75, BayClose 1..86 with doors retimed to shut after retract).
    Conversion verified exact per gun00. Audited v3 on 10-split sheets
    open+close (`audit-v3-*-sheet.png`) + ¾ depth checks — no clipping
    visible in any split. Review: `v3-*.png` Cycles stills,
    `turntable-v3.gif`, `playblast-v3.gif`. **Live still v1** (`A3327686…`).
11. ~~**Phase 9 ship v3**~~ **DONE 2026-12-16 (user approved v3 with tweaks):**
    tweaks first (`phase9_tweak.py`): pop rise halved (POP z +0.55, pitch
    −1°) for chin clearance; rim bottom-centre fin faces deleted (the "3
    triangles"); brass latch blocks replaced with rotary latches (textured
    disc/ring/hub + curved brass hook + roller). Re-exported via
    `phase6_export.py` → 9,484,860 B, joints 418, Spine identical. Shipped
    to `public/assets/striker-anim.glb` SHA256 `82720960…4A77B57` (v1 backup
    at `tools/striker-anim-v1.glb`). `mech.js` filter += `Bay_Gun*` tracks
    (`Bay_Gun00.position`…), wet map += TexLight 1.0/TexDark 0.7.
    Verified live: bay probe cycle + scan force-close correct (clean armed
    shot `site-v3-armed.png`), idleprobe beats exact (13.04/15.30, errors
    []), flicker 0 drops/3,295 frames, build passes dist==public hash.
    README bay bullet updated. **v3 shipped; project complete.**
12. ~~**Phase 10 outer-gun shift**~~ **DONE 2026-12-16:** user spotted outer
    (left/right) guns clipping the chest top/yoke in `v3-doorinner-right.png`.
    Moved outer columns inboard ±4.8→±3.4 (`phase10_shift.py`: gun-bone rest
    shift, barrels+cables follow exactly ±1.40; existing location keys stay
    valid). Verified in Blender (doorinner angle: tubes now emerge clear
    below yoke edge) and live (armed shot `site-v3-armed.png`). Re-exported
    (9,485,144 B, joints 418) and shipped: live SHA256 `FB9073CA…C1F5890`;
    previous v3 backed up at `tools/striker-anim-v3.glb`. **Final state.**
13. ~~**Phase 11 full-travel fix**~~ **DONE 2026-12-16:** user spotted chest
    plates not opening fully live (vs playblast-v2). Root cause in
    `src/mech.js`: force-sampled Idle clip contains constant Bay bind tracks;
    mixer averaged them 50/50 with Bay clips → doors ~48°, guns half pop.
    Fix: strip `Bay_*` tracks from Idle at load (bay clips then own those
    bones; weight fades blend to bind via mixer originalState). Verified:
    gun01 world delta doubled (z +2.37→+4.73), armed screenshot doors fully
    edge-on like playblast-v2, bay probe cycle + scan force-close correct,
    build passes (GLB unchanged `FB9073CA…`, JS-only fix). **Final state.**
14. ~~**Phase 12 hinge-stack removal**~~ **DONE 2026-12-16:** user flagged the
    visible pin/knuckle stacks with brass caps protruding on the closed door
    outer edges. Deleted Bay_HingePin.*/Bay_Knuckle*/Bay_Gusset* (18 objects,
    `phase11_hinge_remove.py`); doors pivot on bones unchanged, underside
    liner/ribs/ram/conduit/latch remain. Re-exported (9,445,496 B) and shipped
    (live SHA256 `6B41C676…383A450F0`; previous build backed up at
    `tools/striker-anim-v3shift.glb`). Verified live closed-front (clean
    flush plates, seam only) + armed (full pop, CLOSE BAY). **Final state.**
15. ~~**Phase 12 ram removal**~~ **DONE 2026-12-16:** user flagged the diagonal
    hydraulic rams (`Bay_Ram.L/R`) protruding on the door undersides. Deleted
    both (`phase12_ram_remove.py`), re-exported (9,425,832 B, Bay_Ram nodes
    absent verified) and shipped (live SHA256 `5B8DCFD0…58D90405FFBB5`;
    previous build backed up at `tools/striker-anim-v3clean.glb`). Verified
    live armed state. **Final state.**
17. ~~**Phase 14 scan-loop pause + preview verification**~~ **DONE 2026-12-16:**
    auto detector sweep (cooldown restart + detector pointerenter) now holds
    paused while bay open/animating (cooldown clamped at −14, resumes on
    close); manual RUN DEEP SCAN still force-closes as before. User reported
    "no animation on site" — diagnosed as stale tab/server: verified the
    built site (`vite preview` + real `#bay-btn` clicks): button enabled,
    open completes (gun world travel full), close returns home, errors [].
    dist rebuilt with the pause change. **Final state.**
18. ~~**Phase 15 GLB cache-bust**~~ **DONE 2026-12-16:** user still saw no bay
    animation in their browser while fresh-profile probes worked — stale
    cached GLB under the unversioned URL. `mech.js` now loads
    `/assets/striker-anim.glb?v=fb9073` (bump on each GLB replace). Verified
    on the running dev server with real `#bay-btn` clicks: open completes
    (gun travel full), close returns home, errors []. **Final state.**
19. ~~**Phase 16 arm-bone ownership fix (why the brace was invisible)**~~ **DONE
    2026-12-16:** user reported still no brace in Chromium *and* Firefox
    while doors/guns worked. GLB audit proved BayOpen contains real DEF-arm
    motion (~16° shoulder / 39° elbow / finger curl), so the bug was in the
    runtime filter: `isArmNode` matched only `upper_arm_fk|forearm_fk|hand_fk|
    shoulder|f_|thumb`, i.e. FK controls and finger controls. The exporter
    force-samples **every** bone into **every** clip, so Idle still owned 558
    arm tracks (`DEF-upper_arm/forearm/hand`, `ORG-*`, `MCH-*`, tweaks, IK)
    while the bay clips **dropped their own DEF tracks**. Result: FK controls
    animated (invisible, non-deforming) and the skinned DEF bones stayed in
    the idle hang — measured hand travel 0.4 units vs 16.05 on the FK.
    Fixed `isArmNode` to a case-sensitive arm-family match
    (`upper_arm|forearm|hand|shoulder|thumb|f_index|f_middle|f_ring|f_pinky`,
    avoiding mesh names like `L_Forearms001`/`L_FootFinger003`). Idle now has
    0 arm tracks (498 total), BayOpen keeps 756 (732 arm), and DEF hand
    travel matches FK at **16.15 units**, fingertip **20.59**. Verified on
    dev + built site: braced guard visible, open/close full travel, scan
    force-close clean, idle beats unchanged (+13.04°/+15.30°), flicker 0
    drops, errors []. JS-only fix; GLB unchanged (`A96EF37B…9F0BAE2B`,
    9,900,076 B), public/dist hashes match. **Final state.**
20. ~~**Phase 17 squat brace**~~ **DONE 2026-12-16:** refs (statue/film/toy)
    show Striker dropping into a crouch with the bay open. v1 (`phase17_squat.py`)
    keyed a `hips` drop only, which lowered the pelvis/legs but not the chest —
    the pelvis→chest chord stretched 11.59 → 15.85 and the abdomen visibly
    morphed (user caught it). **v2 (`phase17b_squat.py`, source of truth)**
    drops the whole upper body via the `torso` control instead: torso
    world translation (back 1.6, down 5.0), spine_fk.001/002/003 pitch
    +7/+7/+6 (world X), neck −6 counter; hips stay unkeyed. IK legs bend as
    the pelvis drops and feet stay planted (0.00 delta in Blender, ~0.2 in
    three.js quantization). Waist chord constant **11.59** closed/mid/armed.
    Envelope matches the arms (peaks 2.35 s open, lowered by 1.8 s close).
    Exported 10,149,568 B, 418 joints, live SHA256
    `A303A53A…2AFC008E`; pre-squat rollback `tools/striker-anim-v4brace.glb`
    (`A96EF37B…`), pre-squat blend `tools/striker-bay-pre17.blend`. `mech.js`
    filter broadened to own hips/root/torso/chest/spine/pelvis/neck/
    ROT-head/thigh/shin/foot/toe/heel + arms in the bay clips; Idle keeps only
    `head` look-around (90 tracks). *(Superseded by Phase 19: Idle now keeps
    the full non-`Bay_` track set and the bay clips are additive.)* Verified live from front/side/back/3-4/low,
    closed+mid+armed: waist chord constant, feet planted, no morphs, idle
    beats 12.8°/15.0°, flicker 0 drops, errors []; public/dist hashes match.
    **Final state.**
21. ~~**Phase 18 end pose: higher launchers, head lift, moving lights**~~ **DONE
    2026-12-16:** user asked for the armed launchers ~30° higher, the head
    ~10° up, and every point light to follow the animation, then had the
    launchers dropped 10° — final **+20°**. `phase18_guns.py` rebuilds only
    the 24 gun `rotation_quaternion` fcurves in BayOpen/BayClose
    (`PITCH_DEG=-1`, `EXTRA_UP_DEG=20`; end pose −21° about world X = +20°
    over the old settle); pop translations and all door/arm/body (squat)
    keys are untouched. Closed and BayOpen t=0 remain bind; GLB gun track
    ends at **21.00°**. Head: the rig has two parallel head chains — the
    `head` control (visor light) and the deform chain whose last bone
    `DEF-spine006` carries the visible `Head 1` mesh; the visible part of
    Idle's look-around is baked into both. `mech.js` inserts
    `HeadLiftServo` above `head` and `HeadDeformLiftServo` above
    `DEF-spine006`; `setHeadLift` rotates both −10° about parent X (0 at
    closed/scan), ramped by `HEAD_OPEN_ENV`/`HEAD_CLOSE_ENV` in `main.js`.
    The Idle tracks stay untouched and keep looking around while armed.
    Pinned-phase probe: servo off→on adds exactly **10.0°** to both chains;
    armed Idle look-around reaches **14.1°** on the visible mesh, both
    chains stay aligned.
    Lights: `beams.js` now `bone.attach()`es the 3 white beam assemblies
    (cone+halo+sprite+point light) to `shoulder.L/R`/`DEF-spine.003` and the
    3 orange glows to `DEF-spine.003`/`head`; `rain.js` derives each beam
    direction from the attached cone's world quaternion instead of a static
    vector. Live probe: correct parents, all six lights travel with the
    squat, no errors. Exported **10,149,692 B**, 418 joints, live SHA256
    `C7EF6497…90EAF6` (`ANIM_URL ?v=ph18gun20`); rollback blend
    `tools/striker-bay-pre18.blend`. Verified Blender stills and live
    front/side/back/3-4/low/head; armed hold proves Idle + bay layer
    (gun 21°, both servos 10°, visible Idle 14.1°); close/scan reset gun to
    0°, servos to 0°, lights within 0.15/0.26 (Idle phase), errors [].
22. ~~**Phase 19 idle visibility fix**~~ **DONE 2026-12-16:** user reported
    the open bay worked but the idle was invisible. Root cause: `Head 1`
    and the skin's head/neck weights ride the `DEF-spine` deform chain, but
    `mech.js` was stripping those tracks out of Idle to avoid 50/50 mixing
    with the bay clips, leaving only the non-deforming `head` control
    animated. Fix: convert BayOpen/BayClose tracks to additive deltas
    (`bind^-1 * clip` for quats, `clip - bind` for position/scale) and play
    them over the **full** Idle clip, excluding only `Bay_*` bones; the bay
    squat/doors/guns/arms now compose on top of the visible idle instead of
    cancelling it. The visible head lift is on the deform chain too
    (`HeadDeformLiftServo`), so the mesh and visor light move together.
    Verified: rest Idle visible head **14.06°** max (GLB predicts 14.1°),
    armed look-around **14.14°**, lift exactly **10°**, gun open **21°**,
    close/scan **0°**, waist chord 11.59 constant, feet planted, flicker
    3370 frames / 0 drops, built-site open/close errors []. **Final state.**
16. ~~**Phase 13 arm brace**~~ **DONE 2026-12-16:** arms swing into a braced
    firing guard as the bay opens (refs: film/statue/toy). Rigify FK controls
    keyed (`upper_arm_fk/forearm_fk/hand_fk` + `shoulder.*` clavicles, world-
    axis quaternions via rest-matrix conversion) + finger FK curl to fists;
    timing t0.35→1.55 s on open, lowered by 1.8 s on close. First iteration
    overshot elbows (hands-up) — reduced to abduct ∓22°/elbow −48° and
    verified in Blender stills. `mech.js`: arm/finger nodes stripped from
    Idle + kept in bay clips (same half-travel trap as Phase 11). Re-exported
    (9,900,076 B, joints 418) and shipped (live SHA256 `A96EF37B…9F0BAE2B`;
    previous build at `tools/striker-anim-v3noram.glb`). ~~Verified live:
    armed screenshot braced fists + full pop, scan force-close resets arms
    to bind with wire alignment, errors [].~~ **Correction (Phase 16):** this
    verified FK-control motion only; the DEF skin bones never moved in the
    browser because the track filter matched FK names but not the exported
    DEF/ORG/MCH arm bones. See Phase 16. **Final state.**

*End of handoff. Live site on final bay + arm brace + squat + elevated
launchers / lifted head / bone-attached lights (`C7EF6497…90EAF6`,
10,149,692 B); rollbacks in `tools/`: `striker-anim-v4brace.glb` (arm brace,
pre-squat, `A96EF37B…`), `striker-anim-v3noram.glb` (pre-arm),
`striker-anim-v3clean.glb` (pre-ram-removal), `striker-anim-v3shift.glb`,
`striker-anim-v3.glb`, `striker-anim-v1.glb` (`A3327686…D11DE`),
`striker-anim-prebay.glb` (`8B1F528D…620D1`); pre-squat blend
`tools/striker-bay-pre17.blend`; pre-gun-elevation blend
`tools/striker-bay-pre18.blend`; `striker-idle.blend` SHA256
`8550D601…4A69` (unchanged); Downloads source never touched. Walk archive
intact.*
