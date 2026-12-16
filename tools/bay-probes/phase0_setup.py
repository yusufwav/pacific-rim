"""Phase 0 setup for the missile bay build.

Opens tools/striker-bay.blend (a copy of striker-idle.blend), snapshots the
Chest mesh as a hidden full copy (pre-cut insurance for Phase 1), and saves.
Does NOT extract doors, cut the aperture, or add bones (Phase 1).

Run:
  blender --background --factory-startup --python tools/bay-probes/phase0_setup.py
"""
import bpy

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
BACKUP_NAME = "Chest_PRECUT_BACKUP"

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)

chest = bpy.data.objects.get("Chest")
assert chest is not None, "Chest object missing"
assert chest.type == 'MESH'
print("BEFORE chest verts", len(chest.data.vertices), "polys", len(chest.data.polygons))
print("BEFORE parent", chest.parent.name if chest.parent else None,
      chest.parent_type, repr(chest.parent_bone))
print("BEFORE actions", [a.name for a in bpy.data.actions])
assert bpy.data.objects.get(BACKUP_NAME) is None, "backup already exists - refusing to duplicate twice"

# Full snapshot: new object AND new mesh data (shared data would follow later cuts).
backup = chest.copy()
backup.data = chest.data.copy()
backup.name = BACKUP_NAME
for coll in chest.users_collection:
    coll.objects.link(backup)
    break
backup.hide_viewport = True
backup.hide_render = True
# Keep it selected-state clean; restore Chest as the active object.
bpy.ops.object.select_all(action='DESELECT')
chest.select_set(True)
bpy.context.view_layer.objects.active = chest

bpy.context.view_layer.update()
print("BACKUP verts", len(backup.data.vertices), "polys", len(backup.data.polygons),
      "hide_viewport", backup.hide_viewport, "hide_render", backup.hide_render)
print("BACKUP matrix_world tx", tuple(round(v, 4) for v in backup.matrix_world.translation))
print("CHEST  matrix_world tx", tuple(round(v, 4) for v in chest.matrix_world.translation))

bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
print("AFTER actions", [a.name for a in bpy.data.actions])
