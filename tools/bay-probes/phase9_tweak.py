"""Phase 9 tweaks (Blender, pre-ship):
- Delete Bay_RimFrame bottom-centre faces (centre z<56.2: strip+skirt fin).
- Replace brass latch blocks with rotary latch mechanisms (textured disc,
  ring, hub, curved hook arm, roller) parented to each door.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase9_tweak.py
Saves tools/striker-bay.blend.
"""
import bpy, bmesh, math
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
SLOPE_DIR = Vector((0, 0.551, 0.835)).normalized()
RIB_Y = SLOPE_DIR.cross(Vector((1,0,0))).normalized()
RIB_X = RIB_Y.cross(SLOPE_DIR).normalized()

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
MAT_TEXD = bpy.data.materials["SE_BayTexDark"]
MAT_TEXL = bpy.data.materials["SE_BayTexLight"]
MAT_BRASS = bpy.data.materials["SE_BayBrass"]

def parent_preserve_to(obj, parent, parent_type='OBJECT', parent_bone=''):
    bpy.context.view_layer.update()
    Wd = obj.matrix_world.copy()
    obj.parent = parent; obj.parent_type = parent_type; obj.parent_bone = parent_bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    W1 = obj.matrix_world.copy(); B1 = obj.matrix_basis.copy()
    obj.matrix_parent_inverse = B1 @ W1.inverted() @ Wd @ B1.inverted()
    bpy.context.view_layer.update()
    err = max(abs(a-b) for r1, r2 in zip(obj.matrix_world, Wd) for a, b in zip(r1, r2))
    assert err < 1e-4, (obj.name, err)

def assign(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.material_index = 0
    return obj

def scale_uvs(obj, f):
    me = obj.data
    if not me.uv_layers: return
    for loop in me.uv_layers.active.data:
        loop.uv.x *= f; loop.uv.y *= f

def door_plane_y(x, z):
    return 0.66*z - 47.3 + 0.19*abs(x)

# ---- delete rim bottom-centre fin faces ----
rim = bpy.data.objects["Bay_RimFrame"]
bm = bmesh.new(); bm.from_mesh(rim.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
mw = rim.matrix_world
cut = []
for f in bm.faces:
    pts = [mw @ v.co for v in f.verts]
    cz = sum(p.z for p in pts)/len(pts)
    if cz < 56.2: cut.append(f)
print("TWEAK rim bottom faces deleting:", len(cut), "of", len(bm.faces))
bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
bm.to_mesh(rim.data); bm.free()
print("TWEAK rim polys now", len(rim.data.polygons))

# ---- rotary latch per door ----
def add_box(name, loc, dims, mat, basis):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name
    X, Y, Z = [Vector(v).normalized()*d for v, d in zip(basis, dims)]
    L = Vector(loc)
    o.matrix_world = Matrix(((X.x, Y.x, Z.x, L.x), (X.y, Y.y, Z.y, L.y), (X.z, Y.z, Z.z, L.z), (0,0,0,1)))
    bpy.context.view_layer.update()
    assign(o, mat)
    return o

def add_cyl_axis(name, loc, radius, depth, axis_dir, mat, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object; o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0,0,1)).rotation_difference(Vector(axis_dir).normalized())
    bpy.context.view_layer.update()
    assign(o, mat)
    return o

def cable_mesh(name, pts, radius, mat):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object; o.name = name
    assign(o, mat)
    bpy.context.view_layer.update()
    return o

def join_objs(objs, new_name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = new_name
    bpy.context.view_layer.update()
    return o

for side in ('R', 'L'):
    sgn = 1 if side == 'R' else -1
    door = bpy.data.objects[f"Bay_Door.{side}"]
    old = bpy.data.objects.get(f"Bay_Latch.{side}")
    if old: bpy.data.objects.remove(old, do_unlink=True)
    C = Vector((sgn*0.85, door_plane_y(0.85, 58.4) + 1.02, 58.4))
    parts = []
    plate = add_box(f"latchPlate.{side}", C - RIB_Y*0.22, (1.5, 0.16, 1.9), MAT_TEXL, (RIB_X, RIB_Y, SLOPE_DIR))
    scale_uvs(plate, 2.0); parts.append(plate)
    disc = add_cyl_axis(f"latchDisc.{side}", C, 0.55, 0.30, RIB_Y, MAT_TEXD, verts=32)
    scale_uvs(disc, 2.0); parts.append(disc)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.09,
        major_segments=32, minor_segments=10, location=tuple(C + RIB_Y*0.16))
    ring = bpy.context.active_object; ring.name = f"latchRing.{side}"
    ring.rotation_mode = 'QUATERNION'
    ring.rotation_quaternion = Vector((0,0,1)).rotation_difference(RIB_Y)
    bpy.context.view_layer.update(); assign(ring, MAT_TEXL); parts.append(ring)
    hub = add_cyl_axis(f"latchHub.{side}", C + RIB_Y*0.20, 0.18, 0.42, RIB_Y, MAT_BRASS, verts=16)
    parts.append(hub)
    # curved hook arm sweeping from the hub toward the centre edge
    arc_pts = []
    for adeg in (-30, 20, 70, 120, 165):
        a = math.radians(adeg)
        off = RIB_X*(math.cos(a)*0.80) + SLOPE_DIR*(math.sin(a)*0.80)
        arc_pts.append(tuple(C + RIB_Y*0.26 + off))
    hook = cable_mesh(f"latchHook.{side}", arc_pts, 0.12, MAT_BRASS)
    parts.append(hook)
    endP = Vector(arc_pts[-1])
    roller = add_cyl_axis(f"latchRoller.{side}", endP, 0.16, 0.30, RIB_Y, MAT_TEXD, verts=16)
    parts.append(roller)
    latch = join_objs(parts, f"Bay_Latch.{side}")
    parent_preserve_to(latch, door, 'OBJECT')
    print(f"TWEAK latch {side} rebuilt")

bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
