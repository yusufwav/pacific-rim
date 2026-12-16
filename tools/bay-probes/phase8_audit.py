"""Audit current BayOpen/BayClose: 10 equally spaced frames each, front view.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_audit.py
"""
import bpy, math, os
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bay/audit-v2"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]
cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
cam.location = (0,-70,58.5); cam.rotation_euler = (math.radians(90),0,0)
cam_data.type='ORTHO'; cam_data.ortho_scale=42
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
for act_name, f1, f2, tag in (("BayOpen",1,71,"open"),("BayClose",1,79,"close")):
    arm.animation_data.action = bpy.data.actions[act_name]
    for i in range(10):
        f = round(f1 + (f2-f1)*i/9)
        sc.frame_set(f); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, f"{tag}_{i:02d}_f{f}.png")
        bpy.ops.render.render(write_still=True)
        print("AUDIT", tag, i, "frame", f, flush=True)
arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1)
print("AUDIT DONE (not saved)")
