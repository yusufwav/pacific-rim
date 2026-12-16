"""Phase 7 animation v2: BayOpen/BayClose with rack pop-out.

Sequence: doors swing open first; the rack (6 barrels + frame + cables)
then translates diagonally forward/up out of the chest (armed position)
with a small overshoot/settle and -3 deg pitch. On close the rack retracts
first, then the doors shut. Doors: rotation_quaternion about bone-local Y.
Rack: location keys converted from the desired world offset via the bone's
bind matrix (verified in-script against the measured head displacement).
Run:
  blender --background --factory-startup --python tools/bay-probes/phase7_animate.py
Saves tools/striker-bay.blend. Idle untouched.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
POP = Vector((0.0, -5.0, 1.5))     # world-space armed offset at p=1
PITCH_DEG = -3.0                   # about world +X at p=1 (muzzles rise)

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
assert arm.data.bones.get("Bay_Rack") is not None
for nm in ("BayOpen", "BayClose"):
    a = bpy.data.actions.get(nm)
    if a: bpy.data.actions.remove(a)

pb_rack = arm.pose.bones["Bay_Rack"]
R_full = pb_rack.matrix.to_3x3().normalized()
Rinv = R_full.inverted()
axis_world = R_full @ Vector((0,1,0))
print(f"PHASE7 rack bone Y axis in armature space: {tuple(round(v,3) for v in axis_world)}")
assert abs(axis_world.x) > 0.9, "Bay_Rack local Y is not world X - pitch sign logic invalid"
pitch_sign = 1.0 if axis_world.x > 0 else -1.0
head_rest = pb_rack.head.copy()
pb_rack.location = Rinv @ POP
pb_rack.rotation_quaternion = (1,0,0,0)
bpy.context.view_layer.update()
delta = pb_rack.head - head_rest
print(f"PHASE7 pop conversion test: world delta {tuple(round(v,3) for v in delta)} target {tuple(POP)}")
assert (delta - POP).length < 0.6, "rack location conversion way off"
pb_rack.location = (0,0,0)
bpy.context.view_layer.update()

def frame_at(t): return 1 + int(round(t * FPS))
def qy(deg): return Quaternion((0.0, 1.0, 0.0), math.radians(deg))

def make_action(name, door_keys, rack_keys):
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for side, sign in (('R', 1.0), ('L', -1.0)):
        pb = arm.pose.bones[f"Bay_Door.{side}"]
        pb.rotation_mode = 'QUATERNION'
        for t, deg in door_keys:
            pb.rotation_quaternion = qy(sign * deg)
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    pb_rack.rotation_mode = 'QUATERNION'
    for t, p in rack_keys:
        pb_rack.location = Rinv @ (POP * p)
        pb_rack.rotation_quaternion = qy(pitch_sign * PITCH_DEG * p)
        pb_rack.keyframe_insert('location', frame=frame_at(t))
        pb_rack.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    act.use_fake_user = True
    print(f"PHASE7 {name}: frames {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f} fcurves {len(act.fcurves)}")
    return act

DOORS_OPEN = [(0.00,0.0),(0.18,0.0),(0.55,38.0),(1.05,78.0),(1.45,94.0),(1.62,97.5),(1.85,95.2),(2.35,96.0)]
RACK_OPEN  = [(0.00,0.0),(0.55,0.0),(0.95,0.35),(1.35,0.80),(1.70,1.05),(2.00,0.97),(2.35,1.00)]
DOORS_CLOSE = [(0.00,96.0),(0.90,96.0),(1.35,70.0),(1.85,30.0),(2.15,2.5),(2.30,0.0),(2.42,1.4),(2.60,0.0)]
RACK_CLOSE  = [(0.00,1.0),(0.30,1.0),(0.85,0.12),(1.05,0.0),(2.60,0.0)]

make_action("BayOpen", DOORS_OPEN, RACK_OPEN)
make_action("BayClose", DOORS_CLOSE, RACK_CLOSE)

arm.animation_data.action = bpy.data.actions["Idle"]
for nm in ("Bay_Door.R", "Bay_Door.L"):
    arm.pose.bones[nm].rotation_quaternion = (1,0,0,0)
pb_rack.location = (0,0,0); pb_rack.rotation_quaternion = (1,0,0,0)
sc.frame_set(1)
bpy.context.view_layer.update()
print("PHASE7 actions now:", [a.name for a in bpy.data.actions])
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
