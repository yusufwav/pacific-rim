import bpy, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]

for o in list(bpy.data.objects):
    if o.name.startswith('WGT-') or o.type == 'LIGHT':
        bpy.data.objects.remove(o, do_unlink=True)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900
scene.render.resolution_y = 1100
scene.render.film_transparent = False
scene.eevee.taa_render_samples = 32
scene.render.image_settings.file_format = 'PNG'

w = scene.world
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.01, 0.012, 0.015, 1)
    bg.inputs[1].default_value = 1.0

target = Vector((0, 0, 38))

def shot(name, loc, lens=70):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    # key light to see the model
    ld = bpy.data.lights.new("key", 'AREA')
    ld.energy = 250000
    ld.size = 40
    lo = bpy.data.objects.new("key", ld)
    scene.collection.objects.link(lo)
    lo.location = (-40, -70, 80)
    dd = target - lo.location
    lo.rotation_euler = dd.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = f"{out}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)

shot("front", (0, -150, 45))
shot("q34", (-95, -105, 55))
