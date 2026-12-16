"""Phase 8 trim: open the housing/rim top so armed barrels exit over the
aperture top edge instead of through a plate. Deletes Bay_Housing faces
with centre z>60.5 (its top wall) and Bay_RimFrame faces with centre
z>60.9 (top strip + skirt). One-time; reruns delete 0.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_trim.py
Saves tools/striker-bay.blend.
"""
import bpy, bmesh
from mathutils import Vector
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
for name, zlim in (("Bay_Housing", 60.5), ("Bay_RimFrame", 60.9)):
    o = bpy.data.objects[name]
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    mw = o.matrix_world
    cut = []
    for f in bm.faces:
        pts = [mw @ v.co for v in f.verts]
        cz = sum(p.z for p in pts)/len(pts)
        if cz > zlim: cut.append(f)
    print(f"TRIM {name}: deleting {len(cut)} faces (centre z>{zlim}) of {len(bm.faces)}")
    bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
    bm.to_mesh(o.data); bm.free()
    print(f"TRIM {name} polys now {len(o.data.polygons)}")
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
