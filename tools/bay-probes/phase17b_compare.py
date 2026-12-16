"""Compare renders from the pre-squat backup (arm brace only, v4) at the
same back/low cameras as phase17b_stills. Read-only."""
import bpy, math, os
from mathutils import Vector
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay-pre17.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]
cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
def set_cam(label):
    if label == 'back':
        cam.location = (32, 52, 72); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (0, 0, 52))
    elif label == 'low':
        cam.location = (0,-58,16); cam_data.type='PERSP'; cam_data.lens=45
        look_at(cam, (0,-2,50))
    bpy.context.view_layer.update()
sc.render.engine = 'CYCLES'
sc.cycles.samples = 40
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium Contrast'
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (0.05,0.055,0.07,1.0)
    if 'Strength' in bg.inputs: bg.inputs['Strength'].default_value = 0.35
def add_sun(name, rot, energy):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy
    o = bpy.data.objects.new(name, ld); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
add_sun("TmpSunKey", (math.radians(55), math.radians(8), math.radians(-32)), 3.2)
add_sun("TmpSunFill", (math.radians(70), math.radians(-6), math.radians(145)), 0.9)
def shot(name, view, w, h):
    set_cam(view)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)
arm.animation_data.action = bpy.data.actions["BayOpen"]
sc.frame_set(75)
bpy.context.view_layer.update()
shot("v4-armed-back.png", 'back', 1100, 1100)
shot("v4-armed-low.png", 'low', 1100, 1100)
print("COMPARE DONE")
