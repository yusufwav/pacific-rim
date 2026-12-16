"""STRIKER EUREKA FINAL — Blender bay open/close frame sequences for GIFs.
Renders BayOpen f1-75 then BayClose f1-86 from three cameras (bay close-up
front, bay close-up 3/4, full body). Frames go to _frames/blender-<cam>/.
Run:
  blender --background --factory-startup --python tools/final-media/blender_gif_frames.py
"""
import bpy, math, os
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
ROOT = "C:/Users/Yusuf/orca/projects/Pacific Rim/STRIKER EUREKA FINAL/_frames"
os.makedirs(ROOT, exist_ok=True)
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


CAMS = {
    # name: (location, lens, target, resolution)
    "bay-front": ((0, -52, 57), 78, (0, -6, 55), 640),
    "bay-threequarter": ((26, -46, 60), 78, (0, -5, 55), 640),
    "full-front": ((0, -128, 40), 52, (0, -2, 38), 640),
}

sc.render.engine = 'CYCLES'
sc.cycles.samples = 16
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.compression = 30
if sc.world and sc.world.use_nodes:
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.05, 0.055, 0.07, 1.0)
    if 'Strength' in bg.inputs:
        bg.inputs['Strength'].default_value = 0.35

for name, rot, energy in (
    ("TmpSunKey", (math.radians(55), math.radians(8), math.radians(-32)), 3.2),
    ("TmpSunFill", (math.radians(70), math.radians(-6), math.radians(145)), 0.9),
    ("TmpSunRim", (math.radians(115), 0, math.radians(160)), 1.2),
):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    o = bpy.data.objects.new(name, ld)
    o.rotation_euler = rot
    bpy.context.collection.objects.link(o)


def head_lift(deg):
    for bone in ("head", "DEF-spine.006", "DEF-spine006"):
        if bone not in arm.pose.bones:
            continue
        pb = arm.pose.bones[bone]
        rest = arm.data.bones[bone].matrix_local.to_quaternion()
        axis = (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion(axis, math.radians(deg)) @ pb.rotation_quaternion
    bpy.context.view_layer.update()


def build_sequence(action_name, f_start, f_end, cam_name, out_dir, lift_at):
    """Render frames f_start..f_end, writing gapless 0001..NNNN into out_dir.
    Skips the whole sequence when every frame is already on disk and non-empty,
    so an interrupted run can be resumed."""
    os.makedirs(out_dir, exist_ok=True)
    total = f_end - f_start + 1
    have = [f for f in os.listdir(out_dir)
            if f.endswith('.png') and os.path.getsize(os.path.join(out_dir, f)) > 1024]
    if len(have) >= total:
        print("SKIP (complete)", cam_name, action_name, len(have), flush=True)
        return
    loc, lens, target, size = CAMS[cam_name]
    cam.location = loc
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    look_at(cam, target)
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    arm.animation_data.action = bpy.data.actions[action_name]
    idx = 0
    for f in range(f_start, f_end + 1):
        idx += 1
        target = os.path.join(out_dir, f"{idx:04d}.png")
        if os.path.exists(target) and os.path.getsize(target) > 1024:
            if idx % 10 == 0:
                print("FRAMES", cam_name, action_name, idx, flush=True)
            continue
        sc.frame_set(f)
        bpy.context.view_layer.update()
        d = lift_at(f)
        if d:
            head_lift(d)
        sc.render.filepath = target
        bpy.ops.render.render(write_still=True)
        if idx % 10 == 0:
            print("FRAMES", cam_name, action_name, idx, flush=True)
        if d:
            # restore the head chain so the servo rotation cannot accumulate
            arm.pose.bones['head'].rotation_quaternion = (1, 0, 0, 0)


# head servo envelope from src/main.js (open), scaled to Blender frames @30fps
OPEN_ENV = [(0, 0), (0.35, 0), (1.0, 0.55), (1.55, 1.02), (1.85, 0.96), (2.35, 1.0)]
CLOSE_ENV = [(0, 1), (0.5, 1), (1.3, 0.25), (1.8, 0), (2.7, 0)]


def env(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            (t0, v0), (t1, v1) = keys[i - 1], keys[i]
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0 or 1)
    return keys[-1][1]


for cam_name in ("bay-front", "bay-threequarter", "full-front"):
    build_sequence("BayOpen", 1, 75, cam_name,
                   os.path.join(ROOT, f"blender-{cam_name}", "open"),
                   lambda f: -10.0 * env(OPEN_ENV, f / 30.0))
    build_sequence("BayClose", 1, 86, cam_name,
                   os.path.join(ROOT, f"blender-{cam_name}", "close"),
                   lambda f: -10.0 * env(CLOSE_ENV, f / 30.0))
    print("CAM DONE", cam_name, flush=True)

arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1)
print("GIF FRAMES DONE (blend not saved)", flush=True)
