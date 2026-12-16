"""STRIKER EUREKA FINAL — Blender stills (Cycles, temp camera/lights, blend not saved).
Closed (Idle frame 1) and armed (BayOpen frame 75) full body at several angles,
plus bay/missile and head close-ups.

Run:
  blender --background --factory-startup --python tools/final-media/blender_stills.py
"""
import bpy, math, os
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/STRIKER EUREKA FINAL/blender-stills"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]
print("FPS", sc.render.fps, "actions", [a.name for a in bpy.data.actions], flush=True)

cam_data = bpy.data.cameras.new("TmpCam")
cam = bpy.data.objects.new("TmpCam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


CAMERAS = {
    # name: (kind, location, lens/scale, target, aspect)
    "front": ("ORTHO", (0, -95, 38), 84, None, 1.0),
    "front-wide": ("ORTHO", (0, -95, 38), 96, None, 1.0),
    "back": ("ORTHO", (0, 95, 38), 84, None, 1.0),
    "side": ("ORTHO", (95, -2, 38), 84, (0, -2, 38), 1.0),
    "side-left": ("ORTHO", (-95, -2, 38), 84, (0, -2, 38), 1.0),
    "threequarter": ("PERSP", (-62, -86, 64), 50, (0, -2, 40), 1.0),
    "threequarter-right": ("PERSP", (62, -86, 64), 50, (0, -2, 40), 1.0),
    "threequarter-tall": ("PERSP", (-70, -96, 72), 50, (0, -2, 40), 0.75),
    "back-threequarter": ("PERSP", (58, 82, 68), 50, (0, 0, 40), 1.0),
    "low": ("PERSP", (0, -100, 9), 32, (0, -2, 46), 1.0),
    "high": ("PERSP", (-44, -70, 100), 50, (0, -2, 40), 1.0),
    "far": ("PERSP", (0, -175, 52), 85, (0, -2, 40), 1.0),
    "hero": ("PERSP", (-34, -70, 56), 60, (0, -4, 52), 0.75),
    "chest": ("PERSP", (-20, -54, 58), 85, (0, -4, 54), 1.0),
    "missiles": ("PERSP", (0, -46, 56), 85, (0, -6, 55), 1.0),
    "missiles-threequarter": ("PERSP", (24, -42, 58), 85, (0, -5, 55), 1.0),
    "head": ("PERSP", (22, -40, 70), 85, (0, -2, 64), 1.0),
}


def set_cam(label):
    kind, loc, val, target, aspect = CAMERAS[label]
    cam.location = loc
    cam_data.type = kind
    if kind == "ORTHO":
        cam_data.ortho_scale = val
        if target is None:
            cam.rotation_euler = (math.radians(90), 0, 0)
        else:
            look_at(cam, target)
    else:
        cam_data.lens = val
        look_at(cam, target)
    sc.render.resolution_x = 1200
    sc.render.resolution_y = int(round(1200 / aspect)) if aspect >= 1 else int(round(1200 * 1.4))
    if aspect < 1:
        sc.render.resolution_x = 1200
        sc.render.resolution_y = 1200
    bpy.context.view_layer.update()


sc.render.engine = 'CYCLES'
sc.cycles.samples = 40
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium Contrast'
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.05, 0.055, 0.07, 1.0)
    if 'Strength' in bg.inputs:
        bg.inputs['Strength'].default_value = 0.35

for name, rot, energy in (
    ("TmpSunKey", (math.radians(55), math.radians(8), math.radians(-32)), 3.2),
    ("TmpSunFill", (math.radians(70), math.radians(-6), math.radians(145)), 0.9),
    ("TmpSunRim", (math.radians(115), 0, math.radians(160)), 1.6),
):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    o = bpy.data.objects.new(name, ld)
    o.rotation_euler = rot
    bpy.context.collection.objects.link(o)


def set_action(name, frame):
    arm.animation_data.action = bpy.data.actions[name]
    sc.frame_set(frame)
    bpy.context.view_layer.update()


def head_lift(deg):
    """Runtime servo emulation: pitch the head chain by deg about its parent X."""
    for bone in ("head", "DEF-spine.006", "DEF-spine006"):
        if bone not in arm.pose.bones:
            continue
        pb = arm.pose.bones[bone]
        rest = arm.data.bones[bone].matrix_local.to_quaternion()
        axis = (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion(axis, math.radians(deg)) @ pb.rotation_quaternion
    bpy.context.view_layer.update()


def shot(name, view):
    set_cam(view)
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, flush=True)


# ---- closed ----
set_action("Idle", 1)
for view in ("front", "front-wide", "threequarter", "threequarter-right",
             "threequarter-tall", "side", "side-left", "back", "back-threequarter",
             "low", "high", "far", "hero", "chest", "head"):
    shot(f"closed-{view}.png", view)

# ---- armed ----
set_action("BayOpen", 75)
head_lift(-10.0)   # rotate both head chains so the emulation matches the runtime servo
for view in ("front", "front-wide", "threequarter", "threequarter-right",
             "threequarter-tall", "side", "side-left", "back", "back-threequarter",
             "low", "high", "far", "hero", "chest", "missiles",
             "missiles-threequarter", "head"):
    shot(f"armed-{view}.png", view)

set_action("Idle", 1)
print("RENDERS DONE (blend not saved)", flush=True)
