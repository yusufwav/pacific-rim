"""Phase 5 Cycles review stills (temp camera/lights, pose-bone driven, not saved).
Shots: closed 3/4, open45 front, open90 front, open96 3/4.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase5_stills.py
"""
import bpy, math, os
from mathutils import Vector, Quaternion
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1); bpy.context.view_layer.update()
cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
def set_cam(label):
    if label == 'front':
        cam.location = (0,-70,58.5); cam.rotation_euler = (math.radians(90),0,0)
        cam_data.type='ORTHO'; cam_data.ortho_scale=42
    elif label == 'threequarter':
        cam.location = (-30,-44,70); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (0,-4,57.5))
    bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
pbR = arm.pose.bones["Bay_Door.R"]; pbL = arm.pose.bones["Bay_Door.L"]
def set_bay(deg):
    pbR.rotation_mode = 'QUATERNION'; pbL.rotation_mode = 'QUATERNION'
    pbR.rotation_quaternion = Quaternion((0,1,0), math.radians(deg))
    pbL.rotation_quaternion = Quaternion((0,1,0), math.radians(-deg))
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
set_bay(0);  shot("review-closed-threequarter.png", 'threequarter', 1200, 900)
set_bay(45); shot("review-open45-front.png", 'front', 1100, 1100)
set_bay(90); shot("review-open90-front.png", 'front', 1100, 1100)
set_bay(96); shot("review-open96-threequarter.png", 'threequarter', 1200, 900)
set_bay(0)
print("RENDERS DONE (blend not saved)")
