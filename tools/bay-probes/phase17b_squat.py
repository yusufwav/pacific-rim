"""Phase 17b: squat v2 — drop the whole upper body via `torso`, keep the
waist rigid (v1 dropped only `hips`, stretching pelvis->chest 11.59 -> 15.85,
which morphed the abdomen). Legs are IK so feet stay planted.
Removes v1 body fcurves from both bay actions, then keys:
  torso location (0, back, down) in world space
  spine_fk.001/002/003 pitch (world X, + = forward hunch)
  neck counter-pitch
Door/gun/arm keys untouched. Run:
  blender --background --factory-startup --python tools/bay-probes/phase17b_squat.py
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
TORSO_DROP = Vector((0.0, 1.6, -5.0))   # world: back(+Y), down(-Z)
SPINE_PITCH = {"spine_fk.001": 7.0, "spine_fk.002": 7.0, "spine_fk.003": 6.0}
NECK_PITCH = -6.0
OPEN_ENV = [(0.00, 0.0), (0.35, 0.0), (1.00, 0.55), (1.55, 1.02), (1.85, 0.96), (2.35, 1.00)]
CLOSE_ENV = [(0.00, 1.00), (0.50, 1.00), (1.30, 0.25), (1.80, 0.0), (2.70, 0.0)]

OLD_BODY = ["hips", "torso", "spine_fk.001", "spine_fk.002", "spine_fk.003", "neck"]
BODY_ROT = list(SPINE_PITCH.keys()) + ["neck"]
BODY_LOC = ["torso"]

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]

def reset_body():
    for nm in OLD_BODY:
        pb = arm.pose.bones[nm]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)

# bind reference
arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1)
reset_body()
bpy.context.view_layer.update()

AXISX = {}
for nm in BODY_ROT:
    rest = arm.data.bones[nm].matrix_local.to_quaternion()
    AXISX[nm] = (rest.inverted() @ Vector((1.0, 0, 0))).normalized()
RINV = {}
for nm in BODY_LOC:
    R = arm.pose.bones[nm].matrix.to_3x3().normalized()
    RINV[nm] = R.inverted()

def snapshot(tag):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    out = {}
    for nm in ("DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L",
               "DEF-spine.003", "chest", "head"):
        out[nm] = arm.matrix_world @ ev.pose.bones[nm].head
    out["_waist"] = (out["DEF-pelvis.L"] - out["DEF-spine.003"]).length
    print(tag, {k: (round(v, 2) if isinstance(v, float) else tuple(round(x, 2) for x in v)) for k, v in out.items()})
    return out

BIND = snapshot("BIND")

def apply_body(p):
    arm.pose.bones["torso"].location = RINV["torso"] @ (TORSO_DROP * p)
    for nm, deg in SPINE_PITCH.items():
        arm.pose.bones[nm].rotation_quaternion = Quaternion(AXISX[nm], math.radians(deg * p))
    arm.pose.bones["neck"].rotation_quaternion = Quaternion(AXISX["neck"], math.radians(NECK_PITCH * p))

def frame_at(t):
    return 1 + int(round(t * FPS))

for act_name, env in (("BayOpen", OPEN_ENV), ("BayClose", CLOSE_ENV)):
    act = bpy.data.actions[act_name]
    # strip all v1 body fcurves
    removed = 0
    for fc in list(act.fcurves):
        if any(f'"{nm}"' in fc.data_path for nm in OLD_BODY):
            act.fcurves.remove(fc)
            removed += 1
    print(f"PHASE17B {act_name}: removed {removed} v1 body fcurves")
    arm.animation_data.action = act
    for t, p in env:
        apply_body(p)
        f = frame_at(t)
        for nm in BODY_ROT:
            arm.pose.bones[nm].keyframe_insert('rotation_quaternion', frame=f)
        for nm in BODY_LOC:
            arm.pose.bones[nm].keyframe_insert('location', frame=f)
    for fc in act.fcurves:
        if any(f'"{nm}"' in fc.data_path for nm in BODY_ROT + BODY_LOC):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    print(f"PHASE17B {act_name}: fcurves now {len(act.fcurves)}")

# verify end pose
arm.animation_data.action = bpy.data.actions["BayOpen"]
sc.frame_set(75)
end = snapshot("BAYOPEN75")
for nm in ("DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L", "DEF-spine.003", "chest", "head"):
    d = end[nm] - BIND[nm]
    print(f"DELTA {nm}: ({d.x:+.2f},{d.y:+.2f},{d.z:+.2f}) |d|={d.length:.2f}")
print(f"WAIST bind={BIND['_waist']:.2f} armed={end['_waist']:.2f}")

arm.animation_data.action = bpy.data.actions["Idle"]
reset_body()
sc.frame_set(1)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
