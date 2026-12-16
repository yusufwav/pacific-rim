"""Phase 11: remove the visible hinge stack (pin, caps, knuckles, gussets)
that protruded on the closed chest plates. Doors pivot on their bones
unchanged; liner/ribs/ram/conduit/latch underside detail stays.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase11_hinge_remove.py
Saves tools/striker-bay.blend.
"""
import bpy
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
prefixes = ("Bay_HingePin.", "Bay_Knuckle", "Bay_Gusset")
victims = [o for o in bpy.data.objects if o.name.startswith(prefixes)]
print("REMOVE hinge stack objects:", [o.name for o in victims])
for o in victims:
    bpy.data.objects.remove(o, do_unlink=True)
assert not [o for o in bpy.data.objects if o.name.startswith(prefixes)]
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
