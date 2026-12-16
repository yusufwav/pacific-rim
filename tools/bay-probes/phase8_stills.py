"""Phase 8 Cycles review stills v3 (temp camera/lights, action-driven, not saved).
Shots: closed front, mid-pop front, armed front + 3/4, barrel closeup, door inner.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_stills.py
"""
import bpy, math, os
from mathutils import Vector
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
        cam.location = (0,-70,58.5); cam.rotation_euler = (math.radians(90),0,0)
        cam_data.type='ORTHO'; cam_data.ortho_scale=42
    elif label == 'threequarter':
        cam.location = (-30,-44,70); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (0,-4,57.5))
    elif label == 'barrel':
        cam.location = (7,-28,63); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (1.5,-5,58.2))
    elif label == 'doorinner':
        cam.location = (-10,-38,66); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (11,-11,58.5))
    bpy.context.view_layer.update()
def set_action(name, frame):
    arm.animation_data.action = bpy.data.actions[name]
    sc.frame_set(frame)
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
set_action("Idle", 1)
shot("v3-closed-front.png", 'front', 1100, 1100)
set_action("BayOpen", 41)   # doors ~94deg, guns ~80% popped (staggered)
shot("v3-midpop-front.png", 'front', 1100, 1100)
set_action("BayOpen", 75)   # armed end pose
shot("v3-armed-front.png", 'front', 1100, 1100)
shot("v3-armed-threequarter.png", 'threequarter', 1200, 900)
shot("v3-barrel-closeup.png", 'barrel', 1200, 900)
shot("v3-doorinner-right.png", 'doorinner', 1200, 900)
set_action("Idle", 1)
print("RENDERS DONE (blend not saved)")
