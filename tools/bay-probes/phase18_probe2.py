"""Phase 18 probe v2: constraint targets, head lift test on head bone, gun rise.
Read-only; does not save the blend.
"""
import bpy, math
from mathutils import Quaternion, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
arm = bpy.data.objects["Striker_Eureka"]

print("=== CONSTRAINTS ===")
for nm in ("MCH-ROT-neck", "neck", "MCH-ROT-head", "head"):
    pb = arm.pose.bones[nm]
    for c in pb.constraints:
        print(f"{nm}: {c.name} type={c.type} target={getattr(c, 'target', None)} "
              f"subtarget={getattr(c, 'subtarget', '')} chain={getattr(c, 'chain_count', '')} "
              f"influence={c.influence} owner_space={getattr(c, 'owner_space', '')} "
              f"target_space={getattr(c, 'target_space', '')} mix={getattr(c, 'mix_mode', '')}")

print("=== HEAD CHILDREN / SKIN ===")
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.parent == arm and ob.parent_type == 'BONE':
        if ob.parent_bone in ("head", "MCH-ROT-head", "neck"):
            print(f"MESH {ob.name} parent_bone={ob.parent_bone}")
    if ob.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == arm for m in ob.modifiers):
        for vg in ob.vertex_groups:
            if vg.name in ("head", "neck", "MCH-ROT-head", "MCH-ROT-neck"):
                n = sum(1 for v in ob.data.vertices if any(g.group == vg.index and g.weight > 0.01 for g in v.groups))
                print(f"SKIN {ob.name} group={vg.name} verts={n}")

def axis_x(name):
    rest = arm.data.bones[name].matrix_local.to_quaternion()
    return (rest.inverted() @ Vector((1.0, 0.0, 0.0))).normalized()

def world_head():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    pb = ev.pose.bones["head"]
    m = arm.matrix_world @ pb.matrix
    q = m.to_quaternion()
    return m.to_translation(), q @ Vector((0, -1, 0))

arm.animation_data.action = bpy.data.actions["BayOpen"]
sc.frame_set(75)
bpy.context.view_layer.update()

TEST = ("MCH-ROT-head", "head", "neck")
base_q = {nm: arm.pose.bones[nm].rotation_quaternion.copy() for nm in TEST}
p0, f0 = world_head()
def pitch(f): return math.degrees(math.asin(max(-1, min(1, f.z))))
print(f"END base headpos=({p0.x:+.2f},{p0.y:+.2f},{p0.z:+.2f}) fwd=({f0.x:+.2f},{f0.y:+.2f},{f0.z:+.2f}) pitch_up={pitch(f0):+.1f}")

for ctrl in TEST:
    for nm in TEST:
        arm.pose.bones[nm].rotation_quaternion = base_q[nm].copy()
    extra = Quaternion(axis_x(ctrl), math.radians(-10.0))
    arm.pose.bones[ctrl].rotation_quaternion = extra @ base_q[ctrl]
    p1, f1 = world_head()
    print(f"{ctrl:14s} +10up -> headpos d=({p1.x-p0.x:+.2f},{p1.y-p0.y:+.2f},{p1.z-p0.z:+.2f}) "
          f"pitch_up={pitch(f1):+.1f} (delta {pitch(f1)-pitch(f0):+.1f})")

for nm in TEST:
    arm.pose.bones[nm].rotation_quaternion = base_q[nm].copy()
bpy.context.view_layer.update()

# gun muzzle points
gun_pts = {}
for idx in range(6):
    bn = f"Bay_Gun{idx:02d}"
    verts = []
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.parent != arm or ob.parent_type != 'BONE' or ob.parent_bone != bn:
            continue
        mw = ob.matrix_world
        for v in ob.data.vertices:
            verts.append((mw @ v.co, ob, v.co.copy()))
    if not verts:
        print(f"GUN{idx:02d} no mesh children")
        continue
    gun_pts[idx] = (min(verts, key=lambda t: t[0].y), max(verts, key=lambda t: t[0].y))

base_pts = {i: (f[1].matrix_world @ f[2], r[1].matrix_world @ r[2]) for i, (f, r) in gun_pts.items()}
base_gq = {f"Bay_Gun{i:02d}": arm.pose.bones[f"Bay_Gun{i:02d}"].rotation_quaternion.copy() for i in range(6)}
for idx in range(6):
    nm = f"Bay_Gun{idx:02d}"
    arm.pose.bones[nm].rotation_quaternion = Quaternion(axis_x(nm), math.radians(-30.0)) @ base_gq[nm]
bpy.context.view_layer.update()
print("=== GUN EXTRA -30 (world X, up) ===")
for idx, (front, rear) in gun_pts.items():
    fb = front[1].matrix_world @ front[2]
    rb = rear[1].matrix_world @ rear[2]
    b0, r0 = base_pts[idx]
    print(f"gun{idx:02d} muzzle=({fb.x:.2f},{fb.y:.2f},{fb.z:.2f}) "
          f"d=({fb.x-b0.x:+.2f},{fb.y-b0.y:+.2f},{fb.z-b0.z:+.2f}) | "
          f"rear d=({rb.x-r0.x:+.2f},{rb.y-r0.y:+.2f},{rb.z-r0.z:+.2f})")

for nm, q in base_gq.items():
    arm.pose.bones[nm].rotation_quaternion = q
print("PROBE DONE")
