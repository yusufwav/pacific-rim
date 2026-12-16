"""Phase 1 blockout renders. Opens striker-bay.blend, adds a TEMP camera
(in memory only -- the blend is NOT saved), rotates Bay_Door.L/R about their
hinge origins (basis Z), and renders workbench stills for review.

Run:
  blender --background --factory-startup --python tools/bay-probes/phase1_render.py
"""
import bpy, math, os
from mathutils import Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()

# temp camera (never saved)
cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def set_cam(label):
    if label == 'front':
        cam.location = (0, -70, 58.5); cam.rotation_euler = (math.radians(90), 0, 0)
        cam_data.type = 'ORTHO'; cam_data.ortho_scale = 42
    elif label == 'closeup':
        cam.location = (0, -36, 58.3); cam.rotation_euler = (math.radians(90), 0, 0)
        cam_data.type = 'ORTHO'; cam_data.ortho_scale = 27
    elif label == 'threequarter':
        cam.location = (-30, -44, 70)
        cam_data.type = 'PERSP'; cam_data.lens = 55
        look_at(cam, (0, -4, 57.5))
    elif label == 'side':
        cam.location = (48, -4, 58.5)
        cam_data.type = 'ORTHO'; cam_data.ortho_scale = 30
        look_at(cam, (0, -4, 58.5))
    bpy.context.view_layer.update()

# workbench flat lighting (clear shape/material reads for blockout)
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.display.shading.show_cavity = True
sc.display.shading.cavity_type = 'BOTH'
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1.0)

doorR = bpy.data.objects["Bay_Door.R"]
doorL = bpy.data.objects["Bay_Door.L"]

def set_swing(deg):
    doorR.rotation_euler.z = math.radians(deg)
    doorL.rotation_euler.z = math.radians(-deg)
    bpy.context.view_layer.update()

def shot(name, view, w, h):
    set_cam(view)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)

for deg in (0, 45, 90, 96):
    set_swing(deg)
    tag = f"blockout-open{deg}-front" if deg else "blockout-closed-front"
    shot(tag + ".png", 'front', 1100, 1100)

set_swing(96)
shot("blockout-open96-threequarter.png", 'threequarter', 1200, 900)
shot("blockout-open96-side.png", 'side', 1100, 1100)
shot("blockout-open96-closeup.png", 'closeup', 1100, 1100)
set_swing(0)
print("RENDERS DONE (blend not saved)")
