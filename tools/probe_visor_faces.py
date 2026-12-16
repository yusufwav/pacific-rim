"""Probe Head 1's faceplate: find gold-painted polygons via the body texture.

Renders a debug view with candidate visor polys in bright green.
"""
import bpy, sys, os
import numpy as np
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"
head = bpy.data.objects.get("Head 1")
if not head:
    raise SystemExit("Head 1 not found")

# ---- find the base colour image feeding SE_Body ----
mat = None
for s in head.material_slots:
    if s.material and s.material.name == "SE_Body":
        mat = s.material
        break
print("SE_Body material:", mat.name if mat else None)
imgs = []
if mat and mat.use_nodes:
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            imgs.append((n.name, n.image.name, n.image.size[:]))
print("images in SE_Body:", imgs)

# pick the base color image by following the Principled Base Color link
img = None
if mat and mat.use_nodes:
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        inp = bsdf.inputs["Base Color"]
        if inp.is_linked:
            src = inp.links[0].from_node
            print("base color from node", src.name, src.type)
            if src.type == 'TEX_IMAGE':
                img = src.image
            else:
                # walk up to an image node
                seen = set()
                stack = [src]
                while stack and img is None:
                    n = stack.pop()
                    if n.name in seen:
                        continue
                    seen.add(n.name)
                    if n.type == 'TEX_IMAGE':
                        img = n.image
                        break
                    for i in n.inputs:
                        for l in i.links:
                            stack.append(l.from_node)
if img is None and imgs:
    img = bpy.data.images.get(imgs[0][1])
# the Base Color input is mixed in the shader; use the dedicated base colour map
base = bpy.data.images.get("Striker 01_Body_BaseColor.png")
if base:
    img = base
print("using image", img.name if img else None, img.size[:] if img else None)

W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)

# ---- UV helper (active uv layer 'map1') ----
uvl = head.data.uv_layers.active
uvdata = uvl.data
me = head.data

def sample(cu, cv):
    # nearest pixel; image rows are bottom-up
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

# ---- scan polygons ----
warm = []
allfront = []
for p in me.polygons:
    if p.material_index != 0:
        continue
    c = head.matrix_world @ p.center
    # front / lower face region (blender z-up, model faces -Y)
    if not (61.3 <= c.z <= 66.3 and c.y < -3.0 and abs(c.x) < 3.2):
        continue
    uvs = []
    for li in p.loop_indices:
        uvs.append(tuple(uvdata[li].uv))
    u = sum(a for a, _ in uvs) / len(uvs)
    v = sum(b for _, b in uvs) / len(uvs)
    samples = [sample(u, v)]
    for a, b in uvs:
        samples.append(sample((a + u) * 0.5, (b + v) * 0.5))
    samples.extend(sample(a, b) for a, b in uvs)
    hits = sum(1 for s in samples if is_gold(s))
    allfront.append((c, samples[0], p.index))
    if hits >= max(2, len(samples) // 3):
        warm.append((c, samples[0], p.index))

print("front polys", len(allfront), "warm polys", len(warm))
if warm:
    zs = [c.z for c, _, _ in warm]
    xs = [c.x for c, _, _ in warm]
    ys = [c.y for c, _, _ in warm]
    print("warm bbox x", round(min(xs), 2), round(max(xs), 2),
          "y", round(min(ys), 2), round(max(ys), 2),
          "z", round(min(zs), 2), round(max(zs), 2))
# sample colours across the faceplate for calibration
for c, col, idx in allfront[::max(1, len(allfront) // 25)]:
    print("poly", idx, "xyz", [round(v, 2) for v in c], "lin", [round(v, 3) for v in col])

# ---- debug material on warm polys ----
dbg = bpy.data.materials.get("SE_VisorDebug")
if dbg:
    bpy.data.materials.remove(dbg)
dbg = bpy.data.materials.new("SE_VisorDebug")
dbg.use_nodes = True
bsdf = dbg.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.0, 0.9, 0.15, 1.0)
bsdf.inputs["Emission Color"].default_value = (0.0, 1.0, 0.2, 1.0)
bsdf.inputs["Emission Strength"].default_value = 6.0
head.data.materials.append(dbg)
dbg_slot = len(head.data.materials) - 1
warm_idx = {i for _, _, i in warm}
for p in me.polygons:
    if p.index in warm_idx:
        p.material_index = dbg_slot
print("assigned", len(warm_idx), "polys to slot", dbg_slot)

# ---- render ----
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.eevee.taa_render_samples = 24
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

shot("probe-visor-fr", (12, -45, 72), (-1, -3.4, 65.4))
shot("probe-visor-right", (40, -28, 70), (-1, -3.4, 65.4))
shot("probe-visor-front", (0, -50, 67), (-1, -3.4, 65.4))
