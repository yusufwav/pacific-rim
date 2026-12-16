# ▶ START HERE — STRIKER EUREKA FINAL

Everything in this folder is finished art for the Striker Eureka project.
Same mech, two renderers: **Blender** (offline, clean studio light) and the
**site** (live in the browser, rain and fog). Both are shown closed and armed,
plus animations of the chest bay opening and closing.

| Blender | Site |
| --- | --- |
| ![Blender render](blender-stills/armed-hero.png) | ![Site render in the rain](site-stills/armed-hero-rain.png) |

| Blender: bay in action |
| --- |
| ![Bay opening and closing in Blender](blender-gifs/bay-threequarter-bay-open-close.gif) |

```
STRIKER EUREKA FINAL/
├─ site-stills/     32 PNG  1200×1200  live site, HUD hidden, all lights+filters
├─ site-gifs/       12 GIF  640×640    bay close-up + full-body open/close loops
├─ blender-stills/  32 PNG  1200×1200  Cycles renders from tools/striker-bay.blend
└─ blender-gifs/     9 GIF  640×640    same three cameras, Cycles
```

## Suggested picks

A smaller set that tells the whole story, if you want a shortlist:

| Slot | Site | Blender |
| --- | --- | --- |
| Hero / thumbnail | `site-stills/closed-hero.png` | `blender-stills/closed-hero.png` |
| Closed full body | `site-stills/closed-threequarter.png` | `blender-stills/closed-threequarter.png` |
| Armed full body | `site-stills/armed-front.png` | `blender-stills/armed-front.png` |
| Bay closed detail | `site-stills/closed-chest.png` | `blender-stills/closed-chest.png` |
| Bay open detail | `site-stills/armed-missiles.png` | `blender-stills/armed-missiles.png` |
| Animation | `site-gifs/bay-threequarter-bay-open-close.gif` | `blender-gifs/bay-front-bay-open-close.gif` |

## What each frame is

- **closed** — Idle clip, chest doors latched, launchers stowed.
- **armed** — `BayOpen` end state: doors at 96°, six launchers popped
  forward/up, arms in the braced firing guard, planted-foot crouch, +20° of
  extra launcher pitch and a 10° head lift on both head chains.
- **`-hero` / `-chest` / `-missiles` / `-head` / `-shoulders`** — tighter
  crops of the same two states.
- **`-rain`** — the site's rain pass re-enabled (everything else identical).
- GIFs: `-bay-open` = closed → armed, `-bay-close` = armed → closed,
  `-bay-open-close` = one full cycle, loopable.

## Site cameras

front, three-quarter, three-quarter-left, side, back, back-three-quarter,
low, high, far. Blender adds `threequarter-tall` and `side-left`.

## Regenerating

The media is produced by `tools/final-media/`:

```
node tools/final-media/site_stills.mjs      # needs `npm run preview` on :5173
node tools/final-media/site_gif_frames.mjs  # 30 fps PNG frames -> _frames/
node tools/final-media/make_gifs.mjs site    # ffmpeg two-pass palette encode
blender --background --factory-startup --python tools/final-media/blender_stills.py
blender --background --factory-startup --python tools/final-media/blender_gif_frames.py
node tools/final-media/make_gifs.mjs blender
```

The site passes hide the HUD but keep the vignette, grain, beams, bloom and
colour grade. The two scripts also neutralise the automatic deep-scan sweep
(it repaints an orange wire overlay), so every shot is a clean plate.
