"""Phase 2 renders (temp camera/lights in memory, blend never saved).
Usage: blender --background --factory-startup --python tools/bay-probes/phase2_render.py -- workbench|cycles
"""
import bpy, math, os, sys
from mathutils import Vector

MODE = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'workbench'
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
    elif label == 'closeup':
        cam.location = (0,-36,58.3); cam.rotation_euler = (math.radians(90),0,0)
        cam_data.type='ORTHO'; cam_data.ortho_scale=27
    elif label == 'threequarter':
        cam.location = (-30,-44,70); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (0,-4,57.5))
    elif label == 'side':
        cam.location = (48,-4,58.5); cam_data.type='ORTHO'; cam_data.ortho_scale=30
        look_at(cam, (0,-4,58.5))
    elif label == 'doorinner':
        cam.location = (-10,-38,66); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (11,-11,58.5))
    elif label == 'barrel':
        cam.location = (7,-28,63); cam_data.type='PERSP'; cam_data.lens=55
        look_at(cam, (1.5,-5,58.2))
    bpy.context.view_layer.update()

doorR = bpy.data.objects["Bay_Door.R"]; doorL = bpy.data.objects["Bay_Door.L"]
def set_swing(deg):
    doorR.rotation_euler.z = math.radians(deg)
    doorL.rotation_euler.z = math.radians(-deg)
    bpy.context.view_layer.update()

def shot(name, view, w, h):
    set_cam(view)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)

if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value = (0.05,0.055,0.07,1.0)
    if 'Strength' in bg.inputs: bg.inputs['Strength'].default_value = 0.35

if MODE == 'workbench':
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = 'BOTH'
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    set_swing(45);  shot("detail-open45-front.png", 'front', 1100, 1100)
    set_swing(96);  shot("detail-open96-side.png", 'side', 1100, 1100)
    set_swing(96);  shot("detail-open96-threequarter.png", 'threequarter', 1200, 900)
else:
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium Contrast'
    def add_sun(name, rot, energy):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy
        o = bpy.data.objects.new(name, ld); o.rotation_euler = rot
        bpy.context.collection.objects.link(o); return o
    add_sun("TmpSunKey", (math.radians(55), math.radians(8), math.radians(-32)), 3.2)
    add_sun("TmpSunFill", (math.radians(70), math.radians(-6), math.radians(145)), 0.9)
    set_swing(0);   shot("detail-closed-front.png", 'front', 1100, 1100)
    set_swing(96);  shot("detail-open96-front.png", 'front', 1100, 1100)
    set_swing(96);  shot("detail-open96-closeup.png", 'closeup', 1100, 1100)
    set_swing(96);  shot("detail-doorinner-right.png", 'doorinner', 1200, 900)
    set_swing(96);  shot("detail-barrel-closeup.png", 'barrel', 1200, 900)

set_swing(0)
print("RENDERS DONE", MODE, "(blend not saved)")
