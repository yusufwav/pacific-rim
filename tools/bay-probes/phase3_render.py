"""Phase 3 rig test renders (temp camera, in-memory pose only, never saved).
- rig-open96-front / -threequarter: pose bones rotated about local Y (+96 R / -96 L)
- rig-frame300-closed-front: Idle frame 300, doors closed (flush follow check)
Run:
  blender --background --factory-startup --python tools/bay-probes/phase3_render.py
"""
import bpy, math, os
from mathutils import Vector
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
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
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (0.05,0.05,0.06,1.0)
def shot(name, view, w, h):
    set_cam(view)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)
arm = bpy.data.objects["Striker_Eureka"]
pbR = arm.pose.bones["Bay_Door.R"]; pbL = arm.pose.bones["Bay_Door.L"]
for pb in (pbR, pbL): pb.rotation_mode = 'XYZ'
sc.frame_set(1)
pbR.rotation_euler = (0, math.radians(96), 0)
pbL.rotation_euler = (0, math.radians(-96), 0)
bpy.context.view_layer.update()
shot("rig-open96-front.png", 'front', 1100, 1100)
shot("rig-open96-threequarter.png", 'threequarter', 1200, 900)
pbR.rotation_euler = (0,0,0); pbL.rotation_euler = (0,0,0)
sc.frame_set(300); bpy.context.view_layer.update()
shot("rig-frame300-closed-front.png", 'front', 1100, 1100)
print("RENDERS DONE (blend not saved)")
