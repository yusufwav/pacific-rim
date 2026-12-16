"""Phase 18 probe: head lift + gun elevation.

- Dump head/neck/gun hierarchy and constraints.
- Check which control actually rotates the visible head (DEF-head), applied
  on top of the real BayOpen end pose (+10 deg up test).
- Measure muzzle/rear points of each launcher at the end pose, then add an
  extra 30 deg world-X pitch and report rise (z) / setback (y) for clearance.
Read-only; does not save the blend.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]

print("=== HEAD/NECK BONES ===")
for b in arm.data.bones:
    if any(k in b.name.lower() for k in ("head", "neck")):
        print(f"BONE {b.name:18s} parent={b.parent.name if b.parent else '-':18s} "
              f"deform={b.use_deform} head={tuple(round(v,2) for v in b.head_local)} "
              f"tail={tuple(round(v,2) for v in b.tail_local)}")
for pb in arm.pose.bones:
    if any(k in pb.name.lower() for k in ("head", "neck")):
        cons = [(c.type, c.name) for c in pb.constraints]
        print(f"POSE {pb.name:18s} constraints={cons}")

print("=== GUN BONES ===")
for idx in range(6):
    pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
    b = arm.data.bones[pb.name]
    R = b.matrix_local.to_3x3().normalized()
    ax = lambda v: tuple(round(c, 2) for c in (R @ Vector(v)))
    print(f"GUN{idx:02d} parent={b.parent.name} head={tuple(round(v,2) for v in b.head_local)} "
          f"axesX->{ax((1,0,0))} Y->{ax((0,1,0))} Z->{ax((0,0,1))}")

def axis_x(name):
    rest = arm.data.bones[name].matrix_local.to_quaternion()
    return (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized()

def head_quat():
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    return (arm.matrix_world @ ev.pose.bones["DEF-head"].matrix).to_quaternion()

def head_report(tag):
    q = head_quat()
    fwd = q @ Vector((0, -1, 0))
    pit = math.degrees(math.asin(max(-1.0, min(1.0, fwd.z))))
    print(f"{tag:26s} DEF-head fwd=({fwd.x:+.2f},{fwd.y:+.2f},{fwd.z:+.2f}) pitch_up={pit:+.1f}")
    return fwd

arm.animation_data.action = bpy.data.actions["BayOpen"]
sc.frame_set(75)
bpy.context.view_layer.update()

TEST = ["MCH-ROT-head", "head", "neck"]
base_quat = {nm: arm.pose.bones[nm].rotation_quaternion.copy() for nm in TEST}
base = head_report("END base")

for ctrl in TEST:
    for nm in TEST:
        arm.pose.bones[nm].rotation_quaternion = base_quat[nm].copy()
    extra = Quaternion(axis_x(ctrl), math.radians(-10.0))
    arm.pose.bones[ctrl].rotation_quaternion = extra @ base_quat[ctrl]
    bpy.context.view_layer.update()
    f = head_report(f"END {ctrl} +10up")
    print(f"  -> heading change {math.degrees(base.angle(f)):.2f} deg")
for nm in TEST:
    arm.pose.bones[nm].rotation_quaternion = base_quat[nm].copy()
bpy.context.view_layer.update()

# gun mesh points (rigid bone-parented children)
gun_pts = {}
for idx in range(6):
    bn = f"Bay_Gun{idx:02d}"
    verts = []
    obs = set()
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.parent != arm or ob.parent_type != 'BONE' or ob.parent_bone != bn:
            continue
        obs.add(ob.name)
        mw = ob.matrix_world
        for v in ob.data.vertices:
            verts.append((mw @ v.co, ob, v.co.copy()))
    if not verts:
        print(f"GUN{idx:02d} no mesh children")
        continue
    front = min(verts, key=lambda t: t[0].y)
    rear = max(verts, key=lambda t: t[0].y)
    gun_pts[idx] = (front, rear)
    print(f"GUN{idx:02d} meshes={len(obs)} front_y={front[0].y:.2f} rear_y={rear[0].y:.2f}")

base_pts = {}
for idx, (front, rear) in gun_pts.items():
    fb = front[1].matrix_world @ front[2]
    rb = rear[1].matrix_world @ rear[2]
    base_pts[idx] = (fb, rb)
    print(f"BASE gun{idx:02d} muzzle=({fb.x:.2f},{fb.y:.2f},{fb.z:.2f}) rear=({rb.x:.2f},{rb.y:.2f},{rb.z:.2f})")

# extra 30 deg world-X pitch upward (negative X pitches a -Y barrel up)
gun_base_quat = {f"Bay_Gun{i:02d}": arm.pose.bones[f"Bay_Gun{i:02d}"].rotation_quaternion.copy() for i in range(6)}
for idx in range(6):
    nm = f"Bay_Gun{idx:02d}"
    extra = Quaternion(axis_x(nm), math.radians(-30.0))
    arm.pose.bones[nm].rotation_quaternion = extra @ gun_base_quat[nm]
bpy.context.view_layer.update()
print("=== GUN EXTRA -30 (world X, up) ===")
for idx, (front, rear) in gun_pts.items():
    fb = front[1].matrix_world @ front[2]
    rb = rear[1].matrix_world @ rear[2]
    b0, r0 = base_pts[idx]
    print(f"gun{idx:02d} muzzle d=({fb.x-b0.x:+.2f},{fb.y-b0.y:+.2f},{fb.z-b0.z:+.2f}) "
          f"rear d=({rb.x-r0.x:+.2f},{rb.y-r0.y:+.2f},{rb.z-r0.z:+.2f})")

for nm, q in gun_base_quat.items():
    arm.pose.bones[nm].rotation_quaternion = q
bpy.context.view_layer.update()
print("PROBE DONE")
