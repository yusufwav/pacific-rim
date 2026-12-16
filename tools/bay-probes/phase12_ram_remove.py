"""Phase 12: remove the door hydraulic rams (Bay_Ram.L/R) - flagged by user
as stray protruding parts on the door underside. Everything else stays.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase12_ram_remove.py
Saves tools/striker-bay.blend.
"""
import bpy
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
victims = [o for o in bpy.data.objects if o.name.startswith("Bay_Ram.")]
print("REMOVE rams:", [o.name for o in victims])
for o in victims:
    bpy.data.objects.remove(o, do_unlink=True)
assert not [o for o in bpy.data.objects if o.name.startswith("Bay_Ram.")]
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
