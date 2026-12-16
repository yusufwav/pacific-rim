"""Phase 3 rig: Bay_Door.L/R bones under DEF-spine.003 at the hinge lines,
doors reparented from DEF-spine.003 to the new bones (world preserved).
Door-attached detail objects stay parented to the door objects and follow.
No animation yet (Phase 4). Run:
  blender --background --factory-startup --python tools/bay-probes/phase3_rig.py
Saves tools/striker-bay.blend.
"""
import bpy
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
HINGE = {'R': Vector((9.95, -6.7, 59.0)), 'L': Vector((-9.95, -6.7, 59.0))}
DOOR_BBOX = {
    'R': (0.05, 9.81, -11.26, -5.97, 54.31, 61.79),
    'L': (-9.80, -0.04, -11.26, -5.97, 54.31, 61.79),
}

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
assert arm.data.bones.get("Bay_Door.R") is None, "Phase 3 already applied - aborting"

def parent_preserve_to(obj, parent, parent_type='OBJECT', parent_bone=''):
    bpy.context.view_layer.update()
    Wd = obj.matrix_world.copy()
    obj.parent = parent
    obj.parent_type = parent_type
    obj.parent_bone = parent_bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    W1 = obj.matrix_world.copy(); B1 = obj.matrix_basis.copy()
    obj.matrix_parent_inverse = B1 @ W1.inverted() @ Wd @ B1.inverted()
    bpy.context.view_layer.update()
    err = max(abs(a-b) for r1, r2 in zip(obj.matrix_world, Wd) for a, b in zip(r1, r2))
    assert err < 1e-4, (obj.name, err)

def world_bbox(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

# ---- create bones in edit mode ----
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb_parent = arm.data.edit_bones["DEF-spine.003"]
for side in ('R', 'L'):
    h = HINGE[side]
    eb = arm.data.edit_bones.new(f"Bay_Door.{side}")
    eb.head = (h.x, h.y, h.z - 1.0)
    eb.tail = (h.x, h.y, h.z + 1.0)
    eb.parent = eb_parent
    eb.use_connect = False
    eb.use_deform = True
    print("PHASE3 bone created", eb.name, "head", tuple(round(v,2) for v in eb.head),
          "tail", tuple(round(v,2) for v in eb.tail), "parent", eb.parent.name)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
print("PHASE3 bone count", len(arm.data.bones))

# ---- reparent doors to new bones, world preserved ----
for side in ('R', 'L'):
    door = bpy.data.objects[f"Bay_Door.{side}"]
    before = world_bbox(door)
    parent_preserve_to(door, arm, 'BONE', f"Bay_Door.{side}")
    after = world_bbox(door)
    derr = max(abs(a-b) for a, b in zip(after, DOOR_BBOX[side]))
    print(f"PHASE3 door {side} reparented bbox-err-vs-original {derr:.6f} "
          f"parent {door.parent_type}/{door.parent_bone}")
    assert derr < 0.01  # signature values are rounded to 2dp from Phase 1

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
