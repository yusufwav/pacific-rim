"""Phase 8 animation v3: per-gun pop-out.

Doors: BayOpen as before (final hold extended to 2.35 s); BayClose retimed
(doors dwell while guns retract, then shut, latch at 2.45 s, rebound, end 2.7 s).
Guns: each Bay_GunNN bone translates its barrel along POP (0,-5,+1.1) with
-2 deg pitch about its own breech, staggered centre-out by ~0.06-0.12 s.
Location keys converted world->bone-local via each bone's bind matrix
(verified in-script for gun 00).
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_animate.py
Saves tools/striker-bay.blend. Idle untouched.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
POP = Vector((0.0, -5.0, 0.55))   # halved rise per user feedback (chin clearance)
PITCH_DEG = -1.0
GUN_DELAY = {0:0.06, 1:0.0, 2:0.06, 3:0.12, 4:0.0, 5:0.12}  # centre guns lead

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
for nm in ("BayOpen", "BayClose"):
    a = bpy.data.actions.get(nm)
    if a: bpy.data.actions.remove(a)

# per-gun bind conversion (test gun 00)
conv = {}
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    R = pb.matrix.to_3x3().normalized()
    conv[idx] = (R.inverted(), R @ Vector((0,1,0)))
pb0 = arm.pose.bones["Bay_Gun00"]
head_rest = pb0.head.copy()
pb0.rotation_quaternion = (1,0,0,0)
pb0.location = conv[0][0] @ POP
bpy.context.view_layer.update()
delta = pb0.head - head_rest
print(f"PHASE8 gun00 conversion: delta {tuple(round(v,3) for v in delta)} target {tuple(POP)} axisY {tuple(round(v,2) for v in conv[0][1])}")
assert (delta - POP).length < 0.6
pb0.location = (0,0,0)
bpy.context.view_layer.update()

def frame_at(t): return 1 + int(round(t * FPS))
def qy(deg): return Quaternion((0.0, 1.0, 0.0), math.radians(deg))

def make_action(name, door_keys, gun_profile):
    """gun_profile: list of (t_offset, p) applied per gun with its delay."""
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for side, sign in (('R', 1.0), ('L', -1.0)):
        pb = arm.pose.bones[f"Bay_Door.{side}"]
        pb.rotation_mode = 'QUATERNION'
        for t, deg in door_keys:
            pb.rotation_quaternion = qy(sign * deg)
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    for idx in range(6):
        pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
        pb.rotation_mode = 'QUATERNION'
        Rinv, axisY = conv[idx]
        pitch_sign = 1.0 if axisY.x > 0 else -1.0
        d = GUN_DELAY[idx]
        for t0, p in gun_profile:
            pb.location = Rinv @ (POP * p)
            pb.rotation_quaternion = qy(pitch_sign * PITCH_DEG * p)
            pb.keyframe_insert('location', frame=frame_at(t0 + d))
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t0 + d))
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    act.use_fake_user = True
    print(f"PHASE8 {name}: frames {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f} fcurves {len(act.fcurves)}")
    return act

DOORS_OPEN = [(0.00,0.0),(0.18,0.0),(0.55,38.0),(1.05,78.0),(1.45,94.0),(1.62,97.5),(1.85,95.2),(2.35,96.0)]
GUNS_OPEN  = [(0.00,0.0),(0.55,0.0),(0.95,0.35),(1.35,0.80),(1.70,1.05),(2.00,0.97),(2.35,1.00)]
DOORS_CLOSE = [(0.00,96.0),(1.05,96.0),(1.50,70.0),(2.00,30.0),(2.30,2.5),(2.45,0.0),(2.57,1.4),(2.70,0.0)]
GUNS_CLOSE  = [(0.00,1.0),(0.30,1.0),(0.85,0.12),(1.05,0.0),(2.70,0.0)]

make_action("BayOpen", DOORS_OPEN, GUNS_OPEN)
make_action("BayClose", DOORS_CLOSE, GUNS_CLOSE)

arm.animation_data.action = bpy.data.actions["Idle"]
for nm in ("Bay_Door.R", "Bay_Door.L"):
    arm.pose.bones[nm].rotation_quaternion = (1,0,0,0)
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    pb.location = (0,0,0); pb.rotation_quaternion = (1,0,0,0)
sc.frame_set(1)
bpy.context.view_layer.update()
print("PHASE8 actions now:", [a.name for a in bpy.data.actions])
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
