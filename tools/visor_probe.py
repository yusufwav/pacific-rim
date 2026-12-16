import bpy, sys, json
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots"

head = bpy.data.objects.get("Head 1")
if head is None:
    raise SystemExit("no Head 1")

dg = bpy.context.evaluated_depsgraph_get()
bb = [head.matrix_world @ Vector(c) for c in head.bound_box]
mn = Vector((min(p[i] for p in bb) for i in range(3)))
mx = Vector((max(p[i] for p in bb) for i in range(3)))
print("HEAD bbox", [round(v, 3) for v in mn], [round(v, 3) for v in mx])
print("HEAD matrix", [[round(v, 3) for v in row] for row in head.matrix_world])

# face counts per material
me = head.data
counts = {}
for p in me.polygons:
    counts[p.material_index] = counts.get(p.material_index, 0) + 1
print("MATS", [(i, s.material.name if s.material else None, counts.get(i, 0)) for i, s in enumerate(head.material_slots)])

# front surface depth grid (rays down +Y)
xs = [round(-4.5 + i * 0.5, 2) for i in range(15)]
zs = [round(63.0 + i * 0.5, 2) for i in range(11)]
rows = []
for z in zs:
    row = []
    for x in xs:
        hit, loc, normal, idx, obj, mat = bpy.context.scene.ray_cast(
            dg, Vector((x, -60, z)), Vector((0, 1, 0)), distance=60
        )
        if not hit:
            row.append("..")
        elif obj.name == "Head 1":
            row.append(str(round(loc.y, 1)))
        else:
            row.append(obj.name[:3])
    rows.append((z, row))
print("X", xs)
for z, row in rows:
    print("Z", z, " ".join(f"{c:>5}" for c in row))

# render a couple of head views
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'
w = scene.world
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.008, 0.01, 0.012, 1)
    bg.inputs[1].default_value = 1.0

ld = bpy.data.lights.new("vkey", 'AREA')
ld.energy = 120000
ld.size = 25
lo = bpy.data.objects.new("vkey", ld)
scene.collection.objects.link(lo)
lo.location = (-25, -45, 78)
d = Vector((-1, -3.5, 65.5)) - lo.location
lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

ld2 = bpy.data.lights.new("vrim", 'AREA')
ld2.energy = 80000
ld2.size = 20
lo2 = bpy.data.objects.new("vrim", ld2)
scene.collection.objects.link(lo2)
lo2.location = (30, 15, 78)
d2 = Vector((-1, -3.5, 65.5)) - lo2.location
lo2.rotation_euler = d2.to_track_quat('-Z', 'Y').to_euler()


def shot(name, loc, target, lens=85):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    dd = Vector(target) - cam.location
    cam.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)


head_c = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2)
print("HEAD center", [round(v, 3) for v in head_c])
shot("blender-head-fr", (12, -45, 72), (-1, -3.4, 65.4))
shot("blender-head-right", (40, -28, 70), (-1, -3.4, 65.4))
shot("blender-head-front", (0, -50, 67), (-1, -3.4, 65.4))
