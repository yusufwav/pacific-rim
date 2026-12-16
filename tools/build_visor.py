"""Build an emissive visor ribbon on the Striker Eureka helmet and join it into Head 1.

Run:
  blender -b "C:/Users/Yusuf/Downloads/Striker+Eureka+Rigged.blend" \
    --python tools/build_visor.py -- "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"
"""
import bpy, sys, os
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"
head = bpy.data.objects.get("Head 1")
if not head:
    raise SystemExit("Head 1 not found")

dg = bpy.context.evaluated_depsgraph_get()
SCENE = bpy.context.scene

BASE_Z = 66.0
SLOPE = 0.15
HALF_W = 1.85
GLOW_EDGE = 0.23
CORE_EDGE = 0.065
OFFSET_GLOW = 0.045
OFFSET_CORE = 0.065
N = 49


def surface_point(x, z, offset):
    hit, loc, normal, idx, obj, mat = SCENE.ray_cast(
        dg, Vector((x, -60.0, z)), Vector((0.0, 1.0, 0.0)), distance=60.0
    )
    if not hit or obj.name != "Head 1":
        return None
    if normal.y > -0.05:
        return None
    return loc + normal * offset


def build_strip(edge, offset, name):
    verts = []
    faces = []
    valid = []
    for i in range(N):
        x = -HALF_W + (2.0 * HALF_W) * i / (N - 1)
        zc = BASE_Z + SLOPE * abs(x)
        lo = surface_point(x, zc - edge, offset)
        hi = surface_point(x, zc + edge, offset)
        valid.append(bool(lo and hi))
        if not lo or not hi:
            verts.extend([(x, 0.0, zc - edge), (x, 0.0, zc + edge)])
        else:
            verts.extend([tuple(lo), tuple(hi)])

    for i in range(N - 1):
        if not (valid[i] and valid[i + 1]):
            continue
        a = i * 2
        b = (i + 1) * 2
        faces.append((a, b, b + 1, a + 1))

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    SCENE.collection.objects.link(ob)
    print(name, "faces", len(faces), "valid samples", sum(valid), "/", N)
    return ob


def emissive_mat(name, color, strength):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.02, 0.012, 0.006, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


glow = build_strip(GLOW_EDGE, OFFSET_GLOW, "SE_VisorGlow")
core = build_strip(CORE_EDGE, OFFSET_CORE, "SE_VisorCore")

for ob in (glow, core):
    for p in ob.data.polygons:
        p.use_smooth = True

glow.data.materials.append(emissive_mat("SE_Visor", (1.0, 0.24, 0.012), 5.0))
core.data.materials.append(emissive_mat("SE_VisorCore", (1.0, 0.76, 0.34), 12.0))

# join the two strips into Head 1 so it inherits the head transform
bpy.ops.object.select_all(action='DESELECT')
glow.select_set(True)
core.select_set(True)
head.select_set(True)
bpy.context.view_layer.objects.active = head
bpy.ops.object.join()
print("JOINED into", head.name, "slots", [s.material.name if s.material else None for s in head.material_slots])

# save the modified scene (do not overwrite the original)
save_path = os.path.join(os.path.dirname(OUT), "striker+visor.blend")
if os.path.dirname(save_path) == "":
    save_path = os.path.abspath("striker+visor.blend")
bpy.ops.wm.save_as_mainfile(filepath=save_path)
print("SAVED", save_path)

# close-up renders for inspection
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


shot("visor-front", (0, -52, 67.5), (0, -3.6, 65.4))
shot("visor-right", (38, -30, 69.5), (0, -3.6, 65.4))
shot("visor-34", (20, -46, 70), (0, -3.6, 65.4))
