"""Phase 2 fix: clear the bay volume inside Chest.
Deletes Chest faces whose centre lies inside the housing footprint loop
(x,z) and in front of the housing back (y<1.4) -- liner/internals machinery
that filled the cavity (incl. the face occluding the upper-centre barrel).
Also removes the latch post objects if present (detail script no longer
creates them). One-time operation; reruns delete 0.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase2_fix.py
Saves tools/striker-bay.blend.
"""
import bpy, bmesh
from mathutils import Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1); bpy.context.view_layer.update()

for nm in ("Bay_LatchPost", "Bay_LatchPostArm"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True); print("FIX removed", nm)

LOOP = [(0.0,54.9),(4.7,55.8),(9.2,59.0),(4.9,61.1),(0.0,61.2),
        (-4.9,61.1),(-9.2,59.0),(-4.7,55.8)]
def in_poly(x, z, poly):
    inside = False; j = len(poly)-1
    for i in range(len(poly)):
        xi, zi = poly[i]; xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj-xi)*(z-zi)/(zj-zi)+xi):
            inside = not inside
        j = i
    return inside

chest = bpy.data.objects["Chest"]
me, mw = chest.data, chest.matrix_world
print("FIX Chest polys before", len(me.polygons))
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
cut = []
for f in bm.faces:
    pts = [mw @ v.co for v in f.verts]
    c = Vector((sum(q.x for q in pts)/len(pts), sum(q.y for q in pts)/len(pts), sum(q.z for q in pts)/len(pts)))
    if in_poly(c.x, c.z, LOOP) and c.y < 1.4:
        cut.append(f)
print("FIX deleting bay-volume faces:", len(cut))
bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
bm.to_mesh(me); bm.free()
print("FIX Chest polys now", len(me.polygons))
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
