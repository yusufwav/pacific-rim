"""Phase 5 sequences (workbench, temp camera, never saved):
- turntable: 36 orbit stills at open-96 pose -> tools/shots/bay/turntable/
- playblast: BayOpen (f1-67) + BayClose (f1-61) animation renders -> tools/shots/bay/playblast/
Assemble GIFs afterwards with ffmpeg (see handoff).
Run:
  blender --background --factory-startup --python tools/bay-probes/phase5_sequences.py
"""
import bpy, math, os
from mathutils import Vector, Quaternion
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay"
TT_DIR = os.path.join(OUT, "turntable"); PB_DIR = os.path.join(OUT, "playblast")
os.makedirs(TT_DIR, exist_ok=True); os.makedirs(PB_DIR, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1); bpy.context.view_layer.update()
cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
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
arm = bpy.data.objects["Striker_Eureka"]
pbR = arm.pose.bones["Bay_Door.R"]; pbL = arm.pose.bones["Bay_Door.L"]
pbR.rotation_mode = 'QUATERNION'; pbL.rotation_mode = 'QUATERNION'
pbR.rotation_quaternion = Quaternion((0,1,0), math.radians(96))
pbL.rotation_quaternion = Quaternion((0,1,0), math.radians(-96))
bpy.context.view_layer.update()

# ---- turntable ----
cam_data.type = 'PERSP'; cam_data.lens = 50
sc.render.resolution_x = 800; sc.render.resolution_y = 800
centre = Vector((0, 0, 56))
for i in range(36):
    a = math.radians(i * 10)
    cam.location = centre + Vector((math.sin(a)*72, -math.cos(a)*72, 10))
    d = centre - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(TT_DIR, f"frame_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print("TT", i, flush=True)
print("TURNTABLE DONE")

# ---- playblast (action-driven) ----
pbR.rotation_quaternion = (1,0,0,0); pbL.rotation_quaternion = (1,0,0,0)
cam.location = (0,-70,58.5); cam.rotation_euler = (math.radians(90),0,0)
cam_data.type = 'ORTHO'; cam_data.ortho_scale = 42
sc.render.resolution_x = 854; sc.render.resolution_y = 854
for act_name, f1, f2, prefix in (("BayOpen", 1, 67, "pb_open_"), ("BayClose", 1, 61, "pb_close_")):
    arm.animation_data.action = bpy.data.actions[act_name]
    sc.frame_start, sc.frame_end = f1, f2
    sc.render.filepath = os.path.join(PB_DIR, prefix)
    bpy.ops.render.render(animation=True)
    print("PB DONE", act_name, flush=True)
arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_start, sc.frame_end = 1, 601
print("SEQUENCES DONE (blend not saved)")
