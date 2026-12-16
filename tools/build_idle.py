"""Build a calm, machine-paced look-around Idle for Striker Eureka.

Run: blender --background tools/striker+visor2.blend --python tools/build_idle.py

Design: a 20 s loop with three held look beats — right, left, then a short
upward check. The head turns about the world vertical axis (not its tilted
local Y), so it stays level like a servo-driven turret. The neck carries part
of the turn and the chest/hips follow by roughly a degree, then settle. Feet
are untouched and stay planted; there is no breathing, no foot lift, and no
smooth sine motion. Every curve is LINEAR with deliberate holds and small
overshoots, so the result reads as heavy machinery rather than an organic idle.

The glTF exporter samples the *evaluated* pose (constraints, IK, stretch) into
plain per-bone TRS. Do not hand-bake matrices onto constrained deform bones —
constraints override them.

Outputs:
  public/assets/striker-anim.glb   Idle animation + mesh
  tools/striker-idle.blend         copy of the rig with the Idle action
Revert on the site with USE_IDLE_ANIM = false in src/mech.js.
The walk-in-place cycle is archived separately in tools/build_walk.py.
"""
import bpy, math, os
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_GLB = os.path.join(HERE, "..", "public", "assets", "striker-anim.glb")
OUT_BLEND = os.path.join(HERE, "striker-idle.blend")
FPS = 30
LOOP = 20.0
LAST = 1 + int(round(LOOP * FPS))

arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
print("armature:", arm.name, "bones:", len(arm.data.bones))

# ---------- remove widgets / lights / cameras ----------
for o in list(bpy.data.objects):
    if o.name.startswith('WGT-') or o.type in ('LIGHT', 'CAMERA'):
        bpy.data.objects.remove(o, do_unlink=True)

# ---------- texture budget (same as export_blend.py) ----------
TARGET = {
    "Striker 01_Body_BaseColor.png": (2048, 2048),
    "Striker 01_Body_Normal.png": (2048, 2048),
    "Striker 01_Body_OcclusionRoughnessMetallic.png": (1024, 1024),
    "Striker 01_Internals_BaseColor.png": (2048, 2048),
    "Striker 01_Internals_Normal.png": (2048, 2048),
    "Striker 01_Internals_OcclusionRoughnessMetallic.png": (1024, 1024),
    "Striker 01_Limbs_BaseColor.png": (2048, 2048),
    "Striker 01_Limbs_Normal.png": (2048, 2048),
    "Striker 01_Limbs_OcclusionRoughnessMetallic.png": (1024, 1024),
}
for img in bpy.data.images:
    if img.size[0] == 0:
        continue
    tw, th = TARGET.get(img.name, (2048, 2048))
    if img.size[0] != tw or img.size[1] != th:
        img.scale(tw, th)
        print("scaled", img.name, "->", tw)

# ---------- zero the pose (bind) ----------
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
    pb.scale = (1, 1, 1)

# ---------- author the Idle action ----------
bpy.context.scene.render.fps = FPS
if not arm.animation_data:
    arm.animation_data_create()
for old in list(bpy.data.actions):
    bpy.data.actions.remove(old)
action = bpy.data.actions.new("Idle")
arm.animation_data.action = action

# Axis in each bone's local space that corresponds to a world-space axis.
# Yaw about world Z keeps the head level; pitch about world X tilts it.
BONES = ('head', 'neck', 'chest', 'torso', 'hips')
AXIS = {}
for name in BONES:
    rest = arm.data.bones[name].matrix_local.to_quaternion()
    AXIS[name] = {
        'yaw': (rest.inverted() @ Vector((0.0, 0.0, 1.0))).normalized(),
        'pitch': (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized(),
    }

# (bone, 'rot') -> {frame: quaternion}
tracks = {}

def frame_at(t):
    return 1 + int(round(t * FPS))

def rotq(bone, t, yaw_deg, pitch_deg=0.0):
    """Key yaw (world vertical) and pitch (world X) for a bone at time t."""
    qy = Quaternion(AXIS[bone]['yaw'], math.radians(yaw_deg))
    qp = Quaternion(AXIS[bone]['pitch'], math.radians(pitch_deg))
    tracks.setdefault((bone, 'rot'), {})[frame_at(t)] = qy @ qp

# Head beats: neutral hold, look one way, settle; look the other way, settle;
# short upward check; then a long still hold back to the seam.
HEAD = [
    (0.00,   0.0,  0.0),
    (1.60,   0.0,  0.0),
    (2.55,  11.9,  0.0),
    (2.70,  12.8,  0.0),   # tiny servo overshoot
    (2.95,  11.4,  0.0),
    (5.30,  11.4,  0.0),   # hold the look
    (6.10,  -0.6,  0.0),   # return with a touch of undershoot
    (6.25,   0.0,  0.0),
    (7.70,   0.0,  0.0),
    (8.65, -13.9,  0.65),
    (8.80, -15.0,  0.74),
    (9.05, -13.4,  0.57),
    (11.70, -13.4, 0.57),  # hold the other look
    (12.50,  0.6,  0.0),
    (12.65,  0.0,  0.0),
    (13.90,  0.0,  0.0),
    (14.80,  4.10, -6.5),  # upward check
    (14.95,  4.75, -7.3),
    (15.20,  3.80, -5.9),
    (17.10,  3.80, -5.9),  # hold the sky check
    (17.90,  0.0,  0.0),
    (18.05,  0.0,  0.0),
    (LOOP,   0.0,  0.0),
]
for t, yaw, pitch in HEAD:
    rotq('head', t, yaw, pitch)

# Neck carries ~32% of the head turn, a beat behind at the start of each move.
NECK_LAG = 0.06
for t, yaw, pitch in HEAD:
    rotq('neck', min(t + NECK_LAG, LOOP), yaw * 0.32, pitch * 0.30)

# Chest follows with a small lag and its own settle; pitch only on the sky beat.
CHEST = [
    (0.00,  0.0,  0.0),
    (1.70,  0.0,  0.0),
    (2.66,  1.10, 0.0),
    (2.90,  1.00, 0.0),
    (5.40,  1.00, 0.0),
    (6.20, -0.10, 0.0),
    (6.40,  0.0,  0.0),
    (7.85,  0.0,  0.0),
    (8.76, -1.30, 0.0),
    (9.20, -1.15, 0.0),
    (11.80, -1.15, 0.0),
    (12.60, 0.10, 0.0),
    (12.80, 0.0,  0.0),
    (14.00, 0.0,  0.0),
    (14.92, 0.35, -0.55),
    (15.32, 0.28, -0.45),
    (17.20, 0.28, -0.45),
    (18.00, 0.0,  0.0),
    (LOOP,  0.0,  0.0),
]
for t, yaw, pitch in CHEST:
    rotq('chest', t, yaw, pitch)

# A whisper of torso and hip counter-follow; enough to read as weight, not twist.
for t, yaw, pitch in CHEST:
    rotq('torso', t, yaw * 0.22, pitch * 0.35)
    rotq('hips', t, yaw * 0.16, 0.0)

# ---------- insert keys (LINEAR interpolation = machine timing) ----------
for (bone, kind), keys in tracks.items():
    pb = arm.pose.bones[bone]
    pb.rotation_mode = 'QUATERNION'
    for f in sorted(keys):
        pb.rotation_quaternion = keys[f]
        pb.keyframe_insert('rotation_quaternion', frame=f)

for fc in action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = LAST

# ---------- sanity checks ----------
def at(t):
    bpy.context.scene.frame_set(frame_at(t))
    bpy.context.view_layer.update()

def bounds(name):
    o = bpy.data.objects.get(name)
    if not o:
        return None
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    if not me.vertices:
        ev.to_mesh_clear()
        return None
    mw = ev.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ev.to_mesh_clear()
    return mn, mx

def center(b):
    return [(a + c) / 2 for a, c in zip(*b)]

def head_yaw(t):
    """Yaw of the head's side axis in world XY; pitch about world X cannot
    contaminate this, unlike a full axis-angle read of the relative rotation."""
    at(t)
    pb = arm.pose.bones['head']
    x_axis = (pb.matrix.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    return math.degrees(math.atan2(x_axis.y, x_axis.x))

at(0.0)
base = {n: bounds(n) for n in ('R_Foot', 'L_Foot001', 'Chest', 'Head 1')}
at(2.70)
look_a = bounds('Head 1')
at(8.80)
look_b = bounds('Head 1')
at(14.95)
look_c = bounds('Head 1')
at(0.0)
peak = {}
for t in (2.70, 8.80, 14.95, 20.0):
    peak[t] = head_yaw(t)

at(0.0)
poses_first = {pb.name: pb.matrix.copy() for pb in arm.pose.bones}
at(LOOP)
seam = 0.0
for pb in arm.pose.bones:
    a = poses_first[pb.name]
    b = pb.matrix
    for r in range(4):
        for c in range(4):
            seam = max(seam, abs(a[r][c] - b[r][c]))

print("sanity:")
if base.get('R_Foot') and base.get('L_Foot001'):
    for t in (0.0, 2.70, 5.30, 8.80, 11.70, 14.95, 20.0):
        at(t)
        fr = bounds('R_Foot')
        fl = bounds('L_Foot001')
        dr = max(abs(center(fr)[i] - center(base['R_Foot'])[i]) for i in range(3))
        dl = max(abs(center(fl)[i] - center(base['L_Foot001'])[i]) for i in range(3))
        print(f"  feet t={t:5.2f}: dR={dr:.6f} dL={dl:.6f}")
for label, b in (('right look', look_a), ('left look', look_b), ('sky check', look_c)):
    d = [round(center(b)[i] - center(base['Head 1'])[i], 3) for i in range(3)]
    print(f"  head shift at {label}: {d}")
for t, y in peak.items():
    print(f"  head yaw at {t:5.2f}s: {y:+.2f} deg")
print(f"  seam max matrix delta (frame 1 vs {LAST}): {seam:.8f}")
print("  actions:", [a.name for a in bpy.data.actions])

at(0.0)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("saved", OUT_BLEND)

# ---------- export skinned GLB (exporter samples the constrained rig) ----------
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB,
    export_format='GLB',
    export_apply=True,
    export_yup=True,
    export_materials='EXPORT',
    export_image_format='WEBP',
    export_image_quality=88,
    export_texture_dir='',
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_force_sampling=True,
    export_frame_range=True,
    export_anim_single_armature=True,
    export_anim_slide_to_zero=True,
    export_rest_position_armature=True,
    export_optimize_animation_size=True,
    export_skins=True,
    export_morph=False,
    export_lights=False,
    export_cameras=False,
    export_extras=True,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14,
    export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,
)
print("wrote", OUT_GLB, os.path.getsize(OUT_GLB))
print("actions now:", [a.name for a in bpy.data.actions])
