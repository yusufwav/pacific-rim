"""Phase 17 probe: empirical control tests for the squat.
From reset pose (BayOpen action, body bones unkeyed), apply one transform,
measure evaluated world-position deltas of key joints."""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]
arm.animation_data.action = bpy.data.actions["BayOpen"]
sc.frame_set(1)

BODY = ["root", "torso", "hips", "chest", "spine_fk", "spine_fk.001", "spine_fk.002",
        "spine_fk.003", "neck", "head", "thigh_fk.L", "shin_fk.L", "foot_fk.L",
        "thigh_fk.R", "shin_fk.R", "foot_fk.R", "toe.L", "toe.R"]

# hunt IK/FK switches anywhere
print("--- ik-ish custom props ---")
for pb in arm.pose.bones:
    for k in pb.keys():
        if k == '_RNA_UI':
            continue
        v = pb[k]
        if isinstance(v, (int, float)) and ('ik' in k.lower() or 'fk' in k.lower()):
            print(f"PROP {pb.name}.{k} = {v}")

def reset():
    for nm in BODY:
        if nm in arm.pose.bones:
            pb = arm.pose.bones[nm]
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
    bpy.context.view_layer.update()

# phase12 world-axis conversion helpers
AXISX = {}
for nm in BODY + ["MCH-ROT-head"]:
    if nm in arm.data.bones:
        rest = arm.data.bones[nm].matrix_local.to_quaternion()
        AXISX[nm] = (rest.inverted() @ Vector((1.0, 0, 0))).normalized()

def pitch(nm, deg):
    pb = arm.pose.bones[nm]
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = Quaternion(AXISX[nm], math.radians(deg))

MEASURE = ["DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L",
           "chest", "DEF-spine.003", "neck", "head"]

def snapshot():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    snap = {}
    for nm in MEASURE:
        if nm in ev.pose.bones:
            snap[nm] = arm.matrix_world @ ev.pose.bones[nm].head
    hm = ev.pose.bones["head"].matrix
    fwd = (hm.to_3x3().normalized() @ Vector((0, -1, 0)))
    snap["_headFwd"] = fwd
    return snap

reset()
BASE = snapshot()
print("BASE", {k: tuple(round(v,1) for v in val) if hasattr(val, 'x') else val for k, val in BASE.items()})

def report(tag):
    s = snapshot()
    parts = []
    for nm in MEASURE:
        if nm in s and nm in BASE:
            d = s[nm] - BASE[nm]
            parts.append(f"{nm} d=({d.x:+.2f},{d.y:+.2f},{d.z:+.2f})")
    f0, f1 = BASE["_headFwd"], s["_headFwd"]
    ang = math.degrees(f0.angle(f1)) if f0.length and f1.length else 0
    parts.append(f"headΔang={ang:.1f}° headFwd=({f1.x:+.2f},{f1.y:+.2f},{f1.z:+.2f})")
    print(f"\n{tag}:\n  " + "\n  ".join(parts))

# T1: hips drop+back via phase8-style location conversion
reset()
bpy.context.view_layer.update()
pb = arm.pose.bones["hips"]
R = pb.matrix.to_3x3().normalized()
pb.location = R.inverted() @ Vector((0.0, 0.8, -3.0))
report("T1 hips loc world (0,+0.8 back,-3 down)")

# T2: thigh_fk pitch (FK or IK?)
reset(); pitch("thigh_fk.L", 20.0)
report("T2 thigh_fk.L pitch +20 worldX")

# T3: spine chain pitch
reset()
pitch("spine_fk.001", 7.0); pitch("spine_fk.002", 7.0); pitch("spine_fk.003", 6.0)
report("T3 spine_fk .001/.002/.003 = +7/+7/+6")

# T4: torso pitch
reset(); pitch("torso", 12.0)
report("T4 torso pitch +12")

# T5: chest pitch
reset(); pitch("chest", 12.0)
report("T5 chest pitch +12")

# T6: root location down
reset()
bpy.context.view_layer.update()
pb = arm.pose.bones["root"]
R = pb.matrix.to_3x3().normalized()
pb.location = R.inverted() @ Vector((0.0, 0.0, -3.0))
report("T6 root loc (0,0,-3)")

# T7: combined candidate v1
reset()
bpy.context.view_layer.update()
pb = arm.pose.bones["hips"]
R = pb.matrix.to_3x3().normalized()
pb.location = R.inverted() @ Vector((0.0, 0.8, -3.0))
pitch("spine_fk.001", 7.0); pitch("spine_fk.002", 7.0); pitch("spine_fk.003", 6.0)
pitch("neck", -12.0)
report("T7 hips drop3/back0.8 + spine 7/7/6 + neck -12")

reset()
print("\nPROBE DONE")
