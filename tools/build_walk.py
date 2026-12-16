"""Archived: build the looping, machine-paced walk-in-place cycle.

Run: blender --background tools/striker+visor2.blend --python tools/build_walk.py

This is kept so the walk can be reused. It writes striker-walk.* only; the
live site idle is authored by tools/build_idle.py (a look-around cycle).

Design: a 20 s two-step cycle. Each half is 10 s: one foot lifts slowly, hangs
for a beat, drops heavily; then the body shifts onto it in two clunky stages.
All curves are LINEAR with deliberate holds (no smooth sine breathing), so the
result reads as servo-driven mass rather than an organic idle. Foot IK targets
are root-level, so the feet stay planted while the hips move.

The glTF exporter samples the *evaluated* pose (constraints, IK, stretch) into
plain per-bone TRS. Do not hand-bake matrices onto constrained deform bones —
that path produced an idle where only the shoulder chain moved.

Outputs:
  public/assets/striker-walk.glb   archived walk clip (still named Idle)
  tools/striker-walk.blend         copy of the rig with the walk action
Swap it onto the site by copying the GLB to striker-anim.glb.
"""
import bpy, math, os
from mathutils import Euler

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_GLB = os.path.join(HERE, "..", "public", "assets", "striker-walk.glb")
OUT_BLEND = os.path.join(HERE, "striker-walk.blend")
FPS = 30
HALF = 10.0           # seconds per step
LOOP = HALF * 2       # 20 s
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

# ---------- author sparse mechanical keys ----------
bpy.context.scene.render.fps = FPS
if not arm.animation_data:
    arm.animation_data_create()
old = bpy.data.actions.get("Idle")
if old:
    bpy.data.actions.remove(old)
action = bpy.data.actions.new("Idle")
arm.animation_data.action = action

# (bone, 'rot'|'loc') -> {frame: (x, y, z)}
tracks = {}

def frame_at(t):
    return 1 + int(round(t * FPS))

def rot(bone, t, xyz):
    tracks.setdefault((bone, 'rot'), {})[frame_at(t)] = tuple(xyz)

def loc(bone, t, xyz):
    tracks.setdefault((bone, 'loc'), {})[frame_at(t)] = tuple(xyz)

def half(t0, sign, foot):
    """One step. sign +1 = start weight-left, step onto right foot."""
    def T(x):
        return t0 + x

    # pelvis: small lateral shift, two-stage transfer, heavy drop on plant
    for t, x, y, z in [
        (0.0,  0.055 * sign, 0.0, -0.020),
        (0.8,  0.055 * sign, 0.0, -0.020),
        (1.4,  0.055 * sign, -0.012, -0.020),  # slight forward lean over the lift
        (2.2,  0.055 * sign, -0.012, -0.020),
        (3.0,  0.055 * sign, 0.0, -0.020),
        (3.1,  0.055 * sign, 0.0, -0.045),   # impact: 3 cm drop in 0.1 s
        (3.4,  0.055 * sign, 0.0, -0.028),   # rebound
        (3.7,  0.055 * sign, 0.0, -0.034),   # settle
        (3.8,  0.020 * sign, 0.0, -0.030),   # weight transfer, stage 1
        (4.4,  0.020 * sign, 0.0, -0.030),   # hold
        (4.8, -0.055 * sign, 0.0, -0.026),   # stage 2
        (6.0, -0.055 * sign, 0.0, -0.020),   # settle onto the new leg
        (HALF, -0.055 * sign, 0.0, -0.020),
    ]:
        loc('hips', T(t), (x, y, z))

    # pelvis yaw: swing-side hip leads, 0.3 deg
    for t, z in [(0.0, 0.005 * sign), (3.0, 0.005 * sign),
                 (6.0, -0.005 * sign), (HALF, -0.005 * sign)]:
        rot('hips', T(t), (0, 0, z))

    # torso: counter-lean and slow counter-twist, lagging the pelvis
    for t, y in [(0.0, -0.004 * sign), (3.6, -0.004 * sign),
                 (6.3, 0.004 * sign), (HALF, 0.004 * sign)]:
        rot('torso', T(t), (0, y, 0.002 * sign if t < 5 else -0.002 * sign))
    # full chest Euler at every event (pitch/roll/yaw keyed together so the
    # components do not overwrite each other at shared frames)
    for t, x, y, z in [
        (0.0, 0.0, -0.003 * sign, -0.008 * sign),
        (3.0, 0.0, -0.003 * sign, -0.008 * sign),
        (3.1, 0.010, -0.003 * sign, -0.008 * sign),
        (3.4, 0.004, -0.003 * sign, -0.008 * sign),
        (3.7, 0.006, -0.003 * sign, -0.008 * sign),
        (6.3, 0.002, 0.003 * sign, 0.008 * sign),
        (HALF, 0.0, 0.003 * sign, 0.008 * sign),
    ]:
        rot('chest', T(t), (x, y, z))

    # spine chain: distribute the plant nod
    for bone, amt in (('spine_fk.001', 0.003), ('spine_fk.002', 0.004),
                      ('spine_fk.003', 0.005)):
        for t, v in [(0.0, 0.0), (3.0, 0.0), (3.1, amt), (3.4, amt * 0.35),
                     (3.7, amt * 0.55), (6.0, 0.0), (HALF, 0.0)]:
            rot(bone, T(t), (v, 0, 0))

    # head: stabilise against the chest twist/pitch (full Euler at each event)
    for t, x, yaw in [
        (0.0, 0.0, 0.005 * sign),
        (3.0, 0.0, 0.005 * sign),
        (3.1, -0.003, 0.005 * sign),
        (3.7, -0.002, 0.005 * sign),
        (6.3, 0.0, -0.005 * sign),
        (HALF, 0.0, -0.005 * sign),
    ]:
        rot('neck', T(t), (x * 0.35, yaw * 0.35, 0))
        rot('head', T(t), (x, yaw, 0))

    # arms: counter-swing with the step, lagging, then a small back-swing
    for side, sgn in (('L', 1.0), ('R', -1.0)):
        s = sign * sgn
        for t, x in [(0.0, 0.0), (1.4, 0.012 * s), (2.2, 0.012 * s),
                     (4.4, 0.0), (6.0, -0.006 * s), (8.0, 0.0), (HALF, 0.0)]:
            rot(f'upper_arm_fk.{side}', T(t), (x, 0, 0))
        for t, x in [(0.0, 0.0), (1.7, 0.008 * s), (2.5, 0.008 * s),
                     (4.7, 0.0), (6.3, -0.004 * s), (8.3, 0.0), (HALF, 0.0)]:
            rot(f'forearm_fk.{side}', T(t), (x, 0, 0))

    # stepping foot: slow lift, mechanical hang, fast drop
    loc(f'foot_ik.{foot}', T(0.0), (0, 0, 0))
    loc(f'foot_ik.{foot}', T(0.8), (0, 0, 0))
    loc(f'foot_ik.{foot}', T(1.4), (0, 0, 1.15))
    loc(f'foot_ik.{foot}', T(2.2), (0, 0, 1.15))
    loc(f'foot_ik.{foot}', T(3.0), (0, 0, 0))
    loc(f'foot_ik.{foot}', T(HALF), (0, 0, 0))

# first half steps onto the right foot, second half onto the left
half(0.0, +1, 'R')
half(HALF, -1, 'L')

# ---------- insert keys (LINEAR interpolation = machine timing) ----------
for (bone, kind), keys in tracks.items():
    pb = arm.pose.bones[bone]
    if kind == 'rot':
        pb.rotation_mode = 'QUATERNION'
    for f in sorted(keys):
        v = keys[f]
        if kind == 'rot':
            pb.rotation_quaternion = Euler(v, 'XYZ').to_quaternion()
            pb.keyframe_insert('rotation_quaternion', frame=f)
        else:
            pb.location = v
            pb.keyframe_insert('location', frame=f)

for fc in action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = LAST

# ---------- sanity checks ----------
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

def at(t):
    bpy.context.scene.frame_set(frame_at(t))
    bpy.context.view_layer.update()

at(0.0)
base = {n: bounds(n) for n in ('R_Foot', 'L_Foot', 'Chest', 'Head 1')}
at(1.8)
lift = bounds('R_Foot')
at(5.5)
shift = {n: bounds(n) for n in ('Chest', 'Head 1')}
at(11.8)
liftL = bounds('L_Foot')

print("sanity:")
if base.get('R_Foot') and lift:
    d = center(lift)[2] - center(base['R_Foot'])[2]
    print(f"  right foot lift at 1.8s: dz={d:.3f} (expect ~1.15)")
if base.get('L_Foot') and liftL:
    d = center(liftL)[2] - center(base['L_Foot'])[2]
    print(f"  left foot lift at 11.8s: dz={d:.3f} (expect ~1.15)")
for n in ('Chest', 'Head 1'):
    if base.get(n) and shift.get(n):
        d = [round(center(shift[n])[i] - center(base[n])[i], 3) for i in range(3)]
        print(f"  {n} shift at 5.5s: {d}")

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
