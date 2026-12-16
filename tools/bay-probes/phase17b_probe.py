"""Phase 17b probe: squat v2 via torso drop (not hips) — waist chord must
stay ~11.6 (v1 stretched it to 15.85). Feet must stay planted."""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]

BODY = ["root", "torso", "hips", "chest", "spine_fk.001", "spine_fk.002", "spine_fk.003", "neck"]
BODY_ROT = ["spine_fk.001", "spine_fk.002", "spine_fk.003", "neck"]

def reset():
    for nm in BODY:
        pb = arm.pose.bones[nm]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()

AXISX = {}
for nm in BODY_ROT:
    rest = arm.data.bones[nm].matrix_local.to_quaternion()
    AXISX[nm] = (rest.inverted() @ Vector((1.0, 0, 0))).normalized()
RINV = {}
for nm in ("torso", "hips"):
    R = arm.pose.bones[nm].matrix.to_3x3().normalized()
    RINV[nm] = R.inverted()

def snap():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    out = {}
    for nm in ("DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L",
               "DEF-spine.003", "chest", "neck", "head"):
        out[nm] = arm.matrix_world @ ev.pose.bones[nm].head
    hm = ev.pose.bones["head"].matrix
    out["_fwd"] = hm.to_3x3().normalized() @ Vector((0, -1, 0))
    out["_waist"] = (out["DEF-pelvis.L"] - out["DEF-spine.003"]).length
    return out

arm.animation_data.action = bpy.data.actions["Idle"]
sc.frame_set(1); reset()
BIND = snap()
print(f"BIND waist={BIND['_waist']:.2f}")

def apply(torso_drop, back, spine, neck_deg):
    reset()
    arm.pose.bones["torso"].location = RINV["torso"] @ Vector((0.0, back, torso_drop))
    for nm, deg in zip(("spine_fk.001", "spine_fk.002", "spine_fk.003"), spine):
        arm.pose.bones[nm].rotation_quaternion = Quaternion(AXISX[nm], math.radians(deg))
    arm.pose.bones["neck"].rotation_quaternion = Quaternion(AXISX["neck"], math.radians(neck_deg))
    return snap()

def report(tag, s):
    d = lambda a, b: (a - b)
    print(f"\n{tag}: waist={s['_waist']:.2f}")
    for nm in ("DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L",
               "DEF-spine.003", "chest", "neck", "head"):
        v = d(s[nm], BIND[nm])
        print(f"  {nm:16s} d=({v.x:+.2f},{v.y:+.2f},{v.z:+.2f})")
    f0, f1 = BIND["_fwd"], s["_fwd"]
    print(f"  head fwd {tuple(round(v,2) for v in f1)} ang={math.degrees(f0.angle(f1)):.1f}°")

# v1 reference (hips drop) for comparison
reset()
arm.pose.bones["hips"].location = RINV["hips"] @ Vector((0.0, 1.2, -4.2))
arm.pose.bones["torso"].location = RINV["torso"] @ Vector((0.0, 0.0, -1.2))
for nm, deg in zip(("spine_fk.001", "spine_fk.002", "spine_fk.003"), (9, 9, 8)):
    arm.pose.bones[nm].rotation_quaternion = Quaternion(AXISX[nm], math.radians(deg))
arm.pose.bones["neck"].rotation_quaternion = Quaternion(AXISX["neck"], math.radians(-6))
report("V1 hips drop", snap())

# v2 candidates
for drop, back, spine, neck in ((-4.4, 1.4, (6, 6, 5), -5), (-4.4, 1.4, (8, 8, 7), -6), (-5.0, 1.6, (7, 7, 6), -6)):
    report(f"V2 torso {drop} back {back} spine {spine}", apply(drop, back, spine, neck))

reset()
print("\nPROBE DONE")
