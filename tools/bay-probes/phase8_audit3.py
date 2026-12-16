"""Phase 8 audit v3: 10-split contact sheets (open/close front) + 3/4 checks.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_audit3.py
"""
import bpy, math, os
from mathutils import Vector
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/audit-v3"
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
    bpy.context.view_layer.update()
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'MATERIAL'
sc.display.shading.show_cavity = True
sc.display.shading.cavity_type = 'BOTH'
sc.render.resolution_x = 700; sc.render.resolution_y = 700
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (0.05,0.05,0.06,1.0)
for act_name, f1, f2, tag in (("BayOpen",1,75,"open"),("BayClose",1,86,"close")):
    arm.animation_data.action = bpy.data.actions[act_name]
    for i in range(10):
        f = round(f1 + (f2-f1)*i/9)
        sc.frame_set(f); bpy.context.view_layer.update()
        set_cam('front')
        sc.render.filepath = os.path.join(OUT, f"{tag}{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        print("AUDIT", tag, i, "frame", f, flush=True)
# 3/4 depth checks on open splits 6,8,9 (indices 5,7,9)
arm.animation_data.action = bpy.data.actions["BayOpen"]
for i in (5,7,9):
    f = round(1 + 74*i/9)
    sc.frame_set(f); bpy.context.view_layer.update()
    set_cam('threequarter')
    sc.render.resolution_x = 1000; sc.render.resolution_y = 750
    sc.render.filepath = os.path.join(OUT, f"open34_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print("AUDIT34", i, "frame", f, flush=True)
arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1)
print("AUDIT DONE (not saved)")
