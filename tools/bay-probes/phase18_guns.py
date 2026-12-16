"""Phase 18: elevate all six chest launchers by 20 deg by the end of the bay
sequence (10 deg lower than the first pass). Starting closed pose is untouched
(0 extra at p=0).

Only the per-gun rotation_quaternion fcurves are rebuilt; the pop translation
and all doors/arms/body (squat) keys are preserved. The existing -1 deg
settle pitch is folded in, so the final pitch is -21 deg about world X
(= +20 deg above the previous end pose). The pop envelope supplies p, so the
lift overshoots/settles with the launchers.

Run:
  blender --background --factory-startup --python tools/bay-probes/phase18_guns.py
Saves tools/striker-bay.blend.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
PITCH_DEG = -1.0       # existing settle pitch (up)
EXTRA_UP_DEG = 20.0    # new elevation by the end
GUN_DELAY = {0: 0.06, 1: 0.0, 2: 0.06, 3: 0.12, 4: 0.0, 5: 0.12}

GUNS_OPEN = [(0.00, 0.0), (0.55, 0.0), (0.95, 0.35), (1.35, 0.80),
             (1.70, 1.05), (2.00, 0.97), (2.35, 1.00)]
GUNS_CLOSE = [(0.00, 1.0), (0.30, 1.0), (0.85, 0.12), (1.05, 0.0), (2.70, 0.0)]

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]

# bone-local Y is the pitch axis (maps to world X for all six guns)
conv = {}
for idx in range(6):
    nm = f"Bay_Gun{idx:02d}"
    R = arm.data.bones[nm].matrix_local.to_3x3().normalized()
    axisY = R @ Vector((0.0, 1.0, 0.0))
    conv[idx] = (1.0 if axisY.x > 0 else -1.0, axisY)

def frame_at(t):
    return 1 + int(round(t * FPS))

def pitch_quat(idx, p):
    sign = conv[idx][0]
    deg = (PITCH_DEG - EXTRA_UP_DEG) * p
    return Quaternion((0.0, 1.0, 0.0), math.radians(sign * deg))

# ---- muzzle tracking (rigid bone-parented meshes) ----
def muzzle_local(idx):
    bn = f"Bay_Gun{idx:02d}"
    best = None
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.parent != arm or ob.parent_type != 'BONE' or ob.parent_bone != bn:
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            w = mw @ v.co
            if best is None or w.y < best[0].y:
                best = (w, ob, v.co.copy())
    return best

muzzles = {i: muzzle_local(i) for i in range(6)}

def report(tag, frame):
    sc.frame_set(frame)
    bpy.context.view_layer.update()
    for idx in range(6):
        pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
        muzzle = muzzles[idx]
        wp = muzzle[1].matrix_world @ muzzle[2]
        head = arm.matrix_world @ pb.head
        d = wp - head
        pitch = math.degrees(math.atan2(d.z, -d.y))
        print(f"{tag} gun{idx:02d} muzzle_z={wp.z:.2f} barrel_pitch_up={pitch:+.1f}")

# ---- rebuild gun rotation curves in both actions ----
for act_name, profile in (("BayOpen", GUNS_OPEN), ("BayClose", GUNS_CLOSE)):
    act = bpy.data.actions[act_name]
    removed = 0
    for fc in list(act.fcurves):
        if "Bay_Gun" in fc.data_path and fc.data_path.endswith("rotation_quaternion"):
            act.fcurves.remove(fc)
            removed += 1
    print(f"PHASE18 {act_name}: removed {removed} gun rotation fcurves")
    arm.animation_data.action = act
    for idx in range(6):
        pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
        pb.rotation_mode = 'QUATERNION'
        d = GUN_DELAY[idx]
        for t0, p in profile:
            f = frame_at(t0 + d)
            pb.rotation_quaternion = pitch_quat(idx, p)
            pb.keyframe_insert('rotation_quaternion', frame=f)
    # linear keys like the rest of the bay clips
    for fc in act.fcurves:
        if "Bay_Gun" in fc.data_path and fc.data_path.endswith("rotation_quaternion"):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    print(f"PHASE18 {act_name}: fcurves now {len(act.fcurves)} "
          f"range {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f}")

# ---- verify closed + open end ----
arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1)
bpy.context.view_layer.update()
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
bpy.context.view_layer.update()
report("CLOSED", 1)

arm.animation_data.action = bpy.data.actions["BayOpen"]
report("OPENEND", 75)

# ---- reset to Idle bind and save ----
arm.animation_data.action = bpy.data.actions["Idle"]
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
sc.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
