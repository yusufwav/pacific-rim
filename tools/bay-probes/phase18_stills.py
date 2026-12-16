"""Phase 18 review stills: new launcher elevation + head lift (emulated),
squat v2. Temp camera/lights only; does not save the blend.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase18_stills.py
"""
import bpy, math, os
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
os.makedirs(OUT, exist_ok=True)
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
    if label == 'front':
        cam.location = (0, -95, 38); cam.rotation_euler = (math.radians(90), 0, 0)
        cam_data.type = 'ORTHO'; cam_data.ortho_scale = 84
    elif label == 'side':
        cam.location = (95, -2, 38); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 84
        look_at(cam, (0, -2, 38))
    elif label == 'threequarter':
        cam.location = (-30, -44, 70); cam_data.type = 'PERSP'; cam_data.lens = 55
        look_at(cam, (0, -4, 57.5))
    elif label == 'low':
        cam.location = (0, -58, 16); cam_data.type = 'PERSP'; cam_data.lens = 45
        look_at(cam, (0, -2, 50))
    elif label == 'chest':
        cam.location = (-26, -40, 62); cam_data.type = 'PERSP'; cam_data.lens = 80
        look_at(cam, (0, -2, 53))
    elif label == 'head':
        cam.location = (26, -38, 72); cam_data.type = 'PERSP'; cam_data.lens = 85
        look_at(cam, (0, -2, 63))
    bpy.context.view_layer.update()

sc.render.engine = 'CYCLES'
sc.cycles.samples = 32
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium Contrast'
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.05, 0.055, 0.07, 1.0)
    if 'Strength' in bg.inputs: bg.inputs['Strength'].default_value = 0.35

def add_sun(name, rot, energy):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy
    o = bpy.data.objects.new(name, ld); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)

add_sun("TmpSunKey", (math.radians(55), math.radians(8), math.radians(-32)), 3.2)
add_sun("TmpSunFill", (math.radians(70), math.radians(-6), math.radians(145)), 0.9)

def set_action(name, frame):
    arm.animation_data.action = bpy.data.actions[name]
    sc.frame_set(frame)
    bpy.context.view_layer.update()

def head_lift(deg):
    rest = arm.data.bones['head'].matrix_local.to_quaternion()
    axis = (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized()
    pb = arm.pose.bones['head']
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion(axis, math.radians(deg)) @ pb.rotation_quaternion
    bpy.context.view_layer.update()

def clear_head():
    arm.animation_data.action = bpy.data.actions["Idle"]
    sc.frame_set(1)
    arm.pose.bones['head'].rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()

def shot(name, view, w, h):
    set_cam(view)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)

clear_head()
shot("v6-closed-front.png", 'front', 1100, 1100)

set_action("BayOpen", 75)
head_lift(-10.0)   # emulate the runtime servo offset
shot("v6-armed-front.png", 'front', 1100, 1100)
shot("v6-armed-side.png", 'side', 1100, 1100)
shot("v6-armed-threequarter.png", 'threequarter', 1200, 900)
shot("v6-armed-low.png", 'low', 1100, 1100)
shot("v6-armed-chest.png", 'chest', 1100, 1100)
shot("v6-armed-head.png", 'head', 1100, 1100)

clear_head()
print("RENDERS DONE (blend not saved)")
