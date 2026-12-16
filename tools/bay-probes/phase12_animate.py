"""Phase 12: BayOpen/BayClose re-authored with arm brace.

Existing door (Bay_Door.*) and per-gun (Bay_GunNN) keys from phase8_animate
(POP z=+0.55, pitch -1) are preserved verbatim. Arms: FK controls
(upper_arm_fk / forearm_fk / hand_fk) + clavicles (shoulder.*) rotate about
WORLD axes (converted via each bone's rest matrix, as in build_idle.py) into
a recoil-brace guard: upper arms abducted/forward, elbows bent fists-up.
Timing: arms move during door swing (t 0.35 -> 1.55 s, settle by 2.35 s) on
open; lower during retract on close. Amount scales linearly with key p.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase12_animate.py
Saves tools/striker-bay.blend. Idle untouched.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
POP = Vector((0.0, -5.0, 0.55))
PITCH_DEG = -1.0
GUN_DELAY = {0:0.06, 1:0.0, 2:0.06, 3:0.12, 4:0.0, 5:0.12}

# arm brace pose: world-axis degrees (X fwd/back, Y abduct, Z inward), scaled by p.
# Applied per bone with side sign from head.x; -X side (screen-left, .L) braces higher.
def arm_angles(bone_name, head_x):
    s = 1.0 if head_x > 0 else -1.0
    hi = 1.18 if head_x < 0 else 0.85
    if 'upper_arm_fk' in bone_name:
        return {'Y': -s*22.0*hi, 'X': -10.0, 'Z': 0.0}
    if 'forearm_fk' in bone_name:
        return {'Y': 0.0, 'X': -48.0*hi, 'Z': s*6.0}
    if 'hand_fk' in bone_name:
        return {'Y': 0.0, 'X': -12.0, 'Z': 0.0}
    if bone_name.startswith('shoulder'):
        return {'Y': -s*7.0, 'X': 0.0, 'Z': s*4.0}
    return {'Y': 0.0, 'X': 0.0, 'Z': 0.0}

ARM_BONES = []  # filled below from FK control names
FINGER_BONES = []
for _side in ('L', 'R'):
    for _fn in ('f_index', 'f_middle', 'f_ring', 'f_pinky'):
        for _j in ('01', '02', '03'):
            FINGER_BONES.append(f"{_fn}.{_j}.{_side}")
    for _j in ('01', '02', '03'):
        FINGER_BONES.append(f"thumb.{_j}.{_side}")

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
for nm in ("BayOpen", "BayClose"):
    a = bpy.data.actions.get(nm)
    if a: bpy.data.actions.remove(a)

for side in ('L', 'R'):
    for kind in ('upper_arm_fk', 'forearm_fk', 'hand_fk', 'shoulder'):
        ARM_BONES.append(f"{kind}.{side}")

# world-axis -> bone-local axis conversion (build_idle pattern)
AXIS = {}
for name in ARM_BONES + FINGER_BONES:
    rest = arm.data.bones[name].matrix_local.to_quaternion()
    AXIS[name] = {
        'X': (rest.inverted() @ Vector((1.0,0,0))).normalized(),
        'Y': (rest.inverted() @ Vector((0,1,0))).normalized(),
        'Z': (rest.inverted() @ Vector((0,0,1))).normalized(),
    }
    print(f"ARMAXIS {name} headx={arm.data.bones[name].head_local.x:.2f}")

def arm_quat(name, p):
    hx = arm.data.bones[name].head_local.x
    ang = arm_angles(name, hx)
    q = Quaternion(AXIS[name]['Y'], math.radians(ang['Y'] * p))
    q = q @ Quaternion(AXIS[name]['X'], math.radians(ang['X'] * p))
    q = q @ Quaternion(AXIS[name]['Z'], math.radians(ang['Z'] * p))
    return q

# gun conversion (as phase8)
conv = {}
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    R = pb.matrix.to_3x3().normalized()
    conv[idx] = (R.inverted(), R @ Vector((0,1,0)))

def frame_at(t): return 1 + int(round(t * FPS))
def qy(deg): return Quaternion((0.0, 1.0, 0.0), math.radians(deg))

def make_action(name, door_keys, gun_profile, arm_keys):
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
    for bone_name in ARM_BONES:
        pb = arm.pose.bones[bone_name]
        pb.rotation_mode = 'QUATERNION'
        for t, p in arm_keys:
            pb.rotation_quaternion = arm_quat(bone_name, p)
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    for bone_name in FINGER_BONES:
        pb = arm.pose.bones[bone_name]
        pb.rotation_mode = 'QUATERNION'
        joint = bone_name.split('.')[1]
        base = 50.0 if joint == '01' else 65.0 if joint == '02' else 45.0
        if bone_name.startswith('thumb'):
            base = {'01': 25.0, '02': 35.0, '03': 30.0}[joint]
        for t, p in arm_keys:
            pb.rotation_quaternion = Quaternion(AXIS[bone_name]['X'], math.radians(base * p))
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    act.use_fake_user = True
    print(f"PHASE12 {name}: frames {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f} fcurves {len(act.fcurves)}")
    return act

DOORS_OPEN = [(0.00,0.0),(0.18,0.0),(0.55,38.0),(1.05,78.0),(1.45,94.0),(1.62,97.5),(1.85,95.2),(2.35,96.0)]
GUNS_OPEN  = [(0.00,0.0),(0.55,0.0),(0.95,0.35),(1.35,0.80),(1.70,1.05),(2.00,0.97),(2.35,1.00)]
DOORS_CLOSE = [(0.00,96.0),(1.05,96.0),(1.50,70.0),(2.00,30.0),(2.30,2.5),(2.45,0.0),(2.57,1.4),(2.70,0.0)]
GUNS_CLOSE  = [(0.00,1.0),(0.30,1.0),(0.85,0.12),(1.05,0.0),(2.70,0.0)]
ARMS_OPEN   = [(0.00,0.0),(0.35,0.0),(1.00,0.55),(1.55,1.02),(1.85,0.96),(2.35,1.00)]
ARMS_CLOSE  = [(0.00,1.00),(0.50,1.00),(1.30,0.25),(1.80,0.0),(2.70,0.0)]

make_action("BayOpen", DOORS_OPEN, GUNS_OPEN, ARMS_OPEN)
make_action("BayClose", DOORS_CLOSE, GUNS_CLOSE, ARMS_CLOSE)

arm.animation_data.action = bpy.data.actions["Idle"]
for nm in ("Bay_Door.R", "Bay_Door.L"):
    arm.pose.bones[nm].rotation_quaternion = (1,0,0,0)
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    pb.location = (0,0,0); pb.rotation_quaternion = (1,0,0,0)
for bone_name in ARM_BONES + FINGER_BONES:
    arm.pose.bones[bone_name].rotation_quaternion = (1,0,0,0)
sc.frame_set(1)
bpy.context.view_layer.update()
print("PHASE12 actions now:", [a.name for a in bpy.data.actions])
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
