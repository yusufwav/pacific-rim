"""Make the Striker Eureka faceplate the emissive visor.

Finds the gold-painted faceplate polys via the body base-colour texture,
expands the selection across the mask, assigns a new emissive SE_Visor
material, saves a new blend and renders previews.

Run:
  blender -b "C:/Users/Yusuf/Downloads/Striker+Eureka+Rigged.blend" \
    --python tools/build_visor2.py -- "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"
head = bpy.data.objects.get("Head 1")
if not head:
    raise SystemExit("Head 1 not found")

me = head.data
uvdata = me.uv_layers.active.data

# ---- body base colour texture ----
img = bpy.data.images.get("Striker 01_Body_BaseColor.png")
if not img:
    raise SystemExit("body base colour texture not found")
W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)


def sample(cu, cv):
    u = int(min(max(cu, 0.0), 0.99999) * W)
    v = int(min(max(cv, 0.0), 0.99999) * H)
    return px[v, u, :3]


def is_gold(col):
    r, g, b = col
    mx = max(r, g, b)
    mn = min(r, g, b)
    if mx < 0.055:
        return False
    sat = (mx - mn) / mx
    return sat > 0.42 and r >= g and g > b and r > b * 1.5


# ---- find gold faceplate polys ----
core = set()
for p in me.polygons:
    if p.material_index != 0:
        continue
    c = head.matrix_world @ p.center
    if not (61.9 <= c.z <= 66.1 and c.y < -3.2 and abs(c.x) < 3.0):
        continue
    uvs = [tuple(uvdata[li].uv) for li in p.loop_indices]
    u = sum(a for a, _ in uvs) / len(uvs)
    v = sum(b for _, b in uvs) / len(uvs)
    samples = [sample(u, v)] + [sample((a + u) * 0.5, (b + v) * 0.5) for a, b in uvs] + [sample(a, b) for a, b in uvs]
    hits = sum(1 for s in samples if is_gold(s))
    if hits >= max(2, len(samples) // 3):
        core.add(p.index)
print("gold core polys", len(core))

# ---- expand across the mask into neighbouring armour faces ----
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
mw = head.matrix_world


def in_region(f):
    c = mw @ f.calc_center_median()
    return 61.85 <= c.z <= 65.95 and c.y < -3.1 and abs(c.x) < 2.95


sel = set(core)
for _ in range(3):
    frontier = set()
    for fi in sel:
        f = bm.faces[fi]
        for e in f.edges:
            for nf in e.link_faces:
                if nf.index in sel or nf.index in frontier:
                    continue
                if nf.material_index != 0 or not in_region(nf):
                    continue
                frontier.add(nf.index)
    if not frontier:
        break
    sel |= frontier
print("expanded visor polys", len(sel))

# ---- visor material ----
src = bpy.data.materials.get("SE_Body")
vis = bpy.data.materials.get("SE_Visor")
if vis:
    bpy.data.materials.remove(vis)
vis = src.copy()
vis.name = "SE_Visor"
vis.use_backface_culling = False
bsdf = vis.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.33, 0.035, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 4.0
    if not bsdf.inputs["Metallic"].is_linked:
        bsdf.inputs["Metallic"].default_value = 0.55
    if not bsdf.inputs["Roughness"].is_linked:
        bsdf.inputs["Roughness"].default_value = 0.42

head.data.materials.append(vis)
slot = len(head.data.materials) - 1
for fi in sel:
    me.polygons[fi].material_index = slot
bm.free()

# drop the old brow strips if this file ever has them
for name in ("SE_VisorGlow", "SE_VisorCore"):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)

save_path = os.path.join(os.path.dirname(OUT), "striker+visor2.blend")
bpy.ops.wm.save_as_mainfile(filepath=save_path)
print("SAVED", save_path)

# ---- preview renders ----
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.eevee.taa_render_samples = 32
scene.render.image_settings.file_format = 'PNG'
w = scene.world
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.008, 0.01, 0.012, 1)
    bg.inputs[1].default_value = 1.0

for n, loc, energy, size in (("vkey", (-25, -45, 78), 120000, 25), ("vrim", (30, 15, 78), 80000, 20)):
    ld = bpy.data.lights.new(n, 'AREA')
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(n, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    dd = Vector((-1.0, -3.5, 65.5)) - Vector(loc)
    lo.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()


def shot(name, loc, target, lens=85):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    dd = Vector(target) - cam.location
    cam.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)


shot("visor2-front", (0, -50, 67), (-1, -3.4, 65.4))
shot("visor2-fr", (12, -45, 72), (-1, -3.4, 65.4))
shot("visor2-right", (40, -28, 70), (-1, -3.4, 65.4))
