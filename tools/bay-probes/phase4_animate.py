"""Phase 4 animation: BayOpen (~2.2 s) and BayClose (~2.0 s).

Keys ONLY Bay_Door.L/R pose bones (rotation_quaternion about bone-local Y:
R +angle, L -angle, verified in Phase 3). LINEAR interpolation with holds
and a small overshoot/settle, matching build_idle.py's machine timing.
Idle action is left untouched and restored as active on save.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase4_animate.py
Saves tools/striker-bay.blend.
"""
import bpy, math
from mathutils import Quaternion

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
FPS = 30
BONES = {'R': 1.0, 'L': -1.0}   # sign about bone-local Y

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
assert arm.animation_data and arm.animation_data.action and arm.animation_data.action.name == 'Idle'
assert arm.data.bones.get("Bay_Door.R") and arm.data.bones.get("Bay_Door.L")
assert bpy.data.actions.get("BayOpen") is None and bpy.data.actions.get("BayClose") is None

def frame_at(t):
    return 1 + int(round(t * FPS))

def make_action(name, keys):
    """keys: list of (t_seconds, magnitude_degrees)"""
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    for side, sign in BONES.items():
        pb = arm.pose.bones[f"Bay_Door.{side}"]
        pb.rotation_mode = 'QUATERNION'
        for t, deg in keys:
            pb.rotation_quaternion = Quaternion((0.0, 1.0, 0.0), sign * math.radians(deg))
            pb.keyframe_insert('rotation_quaternion', frame=frame_at(t))
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    act.use_fake_user = True   # else Blender drops unreferenced actions on save
    print(f"PHASE4 {name}: frames {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f} "
          f"fcurves {len(act.fcurves)}")
    return act

BAY_OPEN = [
    (0.00, 0.0),     # closed dwell (latch release beat)
    (0.18, 0.0),
    (0.55, 38.0),    # breakaway
    (1.05, 78.0),
    (1.45, 94.0),
    (1.62, 97.5),    # overshoot past 96
    (1.85, 95.2),    # settle undershoot
    (2.20, 96.0),    # final hold
]
BAY_CLOSE = [
    (0.00, 96.0),    # open hold
    (0.25, 96.0),
    (0.85, 55.0),
    (1.35, 18.0),
    (1.65, 2.5),     # approach
    (1.78, 0.0),     # latch impact
    (1.88, 1.4),     # rebound
    (2.00, 0.0),     # final latch
]
make_action("BayOpen", BAY_OPEN)
make_action("BayClose", BAY_CLOSE)

# restore Idle as active, zero Bay pose at frame 1, save
arm.animation_data.action = bpy.data.actions["Idle"]
for side in BONES:
    pb = arm.pose.bones[f"Bay_Door.{side}"]
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
sc.frame_set(1)
bpy.context.view_layer.update()
print("PHASE4 actions now:", [a.name for a in bpy.data.actions])
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
