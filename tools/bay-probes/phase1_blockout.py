"""Phase 1 blockout for the missile bay.

Extracts the two 58-face pectoral door islands from Chest (outer surfaces
preserved exactly, incl. UVs), cuts the aperture, adds a sloped shadow-box
housing + rim + rack back + six barrel proxies, bone-parents everything to
DEF-spine.003 preserving world transforms at frame 1. Doors rest closed.

Run:
  blender --background --factory-startup --python tools/bay-probes/phase1_blockout.py
Saves tools/striker-bay.blend. Does NOT animate (Phase 4) or rig bones yet
(Phase 3) -- door objects carry a hinge origin ready for either.
"""
import bpy, bmesh
from collections import defaultdict
from mathutils import Matrix, Vector
import math

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
HINGE = {'R': Vector((9.95, -6.7, 59.0)), 'L': Vector((-9.95, -6.7, 59.0))}

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
chest = bpy.data.objects["Chest"]
assert not any("Bay" in o.name for o in bpy.data.objects), "Phase 1 already applied - aborting"

# ---------- component analysis on Chest ----------
me, mw = chest.data, chest.matrix_world
n = len(me.vertices)
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[rb] = ra
for e in me.edges: union(e.vertices[0], e.vertices[1])
comp_faces = defaultdict(list)
comp_verts = defaultdict(list)
for p in me.polygons: comp_faces[find(p.vertices[0])].append(p.index)
for i in range(n): comp_verts[find(i)].append(i)

door_roots = {}
door_bbox = {}
for root, fis in comp_faces.items():
    if len(fis) == 58 and len(comp_verts[root]) == 43:
        pts = [mw @ me.vertices[i].co for i in comp_verts[root]]
        cx = sum(p.x for p in pts) / len(pts)
        cy = sum(p.y for p in pts) / len(pts)
        cz = sum(p.z for p in pts) / len(pts)
        if cy < -6 and 54 < cz < 63 and 3 < abs(cx) < 8:
            side = 'R' if cx > 0 else 'L'
            door_roots[side] = root
            door_bbox[side] = (min(p.x for p in pts), max(p.x for p in pts),
                               min(p.y for p in pts), max(p.y for p in pts),
                               min(p.z for p in pts), max(p.z for p in pts))
assert set(door_roots) == {'L', 'R'}, door_roots
print("PHASE1 door roots", door_roots)

# ---------- helpers ----------
def parent_preserve(obj, bone='DEF-spine.003'):
    # Empirical two-step: bone-parent effective transform isn't simply
    # armature_world @ pose.matrix, so measure it with identity inverse,
    # then solve mpi = W1^-1 @ Wdesired (world = Pp_eff * mpi * basis).
    bpy.context.view_layer.update()
    Wd = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    W1 = obj.matrix_world.copy()
    B1 = obj.matrix_basis.copy()
    obj.matrix_parent_inverse = B1 @ W1.inverted() @ Wd @ B1.inverted()
    bpy.context.view_layer.update()
    err = max(abs(a-b) for r1, r2 in zip(obj.matrix_world, Wd) for a, b in zip(r1, r2))
    print(f"PHASE1 parented {obj.name} world-err {err:.6f}")
    assert err < 1e-4

def world_bbox(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return (min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts))

def make_mat(name, rgb, rough=0.7, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*rgb, 1.0)   # workbench viewport colour
    return m

mat_housing = make_mat("SE_BayHousing", (0.10, 0.11, 0.14), 0.9, 0.1)
mat_steel   = make_mat("SE_BayProxySteel", (0.38, 0.41, 0.46), 0.5, 0.6)
mat_barrel  = make_mat("SE_BayProxyBarrel", (0.55, 0.28, 0.10), 0.55, 0.3)

# ---------- extract doors (copies first, keep only door faces) ----------
door_objs = {}
for side, root in door_roots.items():
    keep_face_idx = set(comp_faces[root])
    dup = chest.copy()
    dup.data = chest.data.copy()
    dup.name = f"Bay_Door.{side}"
    chest.users_collection[0].objects.link(dup)
    dup.parent = None
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    bm.faces.ensure_lookup_table()
    delete = [f for f in bm.faces if f.index not in keep_face_idx]
    bmesh.ops.delete(bm, geom=delete, context='FACES_ONLY')
    bm.verts.ensure_lookup_table()
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(dup.data)
    bm.free()
    assert len(dup.data.polygons) == 58, (side, len(dup.data.polygons))
    # move origin to hinge: verts' = T(hinge)^-1 * ChestWorld * v ; obj world = T(hinge)
    hinge = HINGE[side]
    offset = Matrix.Translation(-hinge) @ mw
    dup.data.transform(offset)
    dup.matrix_world = Matrix.Translation(hinge)
    bpy.context.view_layer.update()
    bb = world_bbox(dup)
    sig = door_bbox[side]
    derr = max(abs(a-b) for a, b in zip(bb, sig))
    print(f"PHASE1 door {side} faces 58 bbox-err {derr:.6f} hinge {tuple(hinge)}")
    assert derr < 1e-3
    parent_preserve(dup)
    door_objs[side] = dup

# ---------- cut aperture in Chest (door faces only, loose verts stay for now) ----------
bm = bmesh.new()
bm.from_mesh(chest.data)
bm.faces.ensure_lookup_table()
cut = []
roots = set(door_roots.values())
for f in bm.faces:
    if find(f.verts[0].index) in roots:
        cut.append(f)
print("PHASE1 cutting faces from Chest:", len(cut))
assert len(cut) == 116
bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
bm.to_mesh(chest.data)
bm.free()
print("PHASE1 Chest polys now", len(chest.data.polygons))

# ---------- housing: open-front sloped shadow box ----------
def add_mesh_obj(name, verts, faces, mat):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o

# front corners (sloped aperture plane) then back corners at y=1.2
F = [Vector((-9.7,-10.9,54.4)), Vector((9.7,-10.9,54.4)), Vector((9.7,-6.1,61.9)), Vector((-9.7,-6.1,61.9))]
B = [Vector((v.x, 1.2, v.z)) for v in F]
verts = [tuple(v) for v in F+B]
faces = [(4,5,6,7), (0,1,5,4), (3,7,6,2), (0,4,7,3), (1,2,6,5)]  # inward normals
housing = add_mesh_obj("Bay_Housing", verts, faces, mat_housing)
parent_preserve(housing)

# ---------- rim bars ----------
def add_box(name, loc, dims, mat, rot_x_deg=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object
    o.name = name
    o.dimensions = dims
    if rot_x_deg:
        o.rotation_euler.x = math.radians(rot_x_deg)
    bpy.context.view_layer.update()
    o.data.materials.append(mat)
    parent_preserve(o)
    return o

slope_deg = -math.degrees(math.atan2(4.8, 7.5))  # side bars follow aperture slope
add_box("Bay_RimBottom", (0, -10.9, 54.4), (19.4, 0.8, 0.8), mat_steel)
add_box("Bay_RimTop",    (0,  -6.1, 61.9), (19.4, 0.8, 0.8), mat_steel)
add_box("Bay_RimL", (-9.7, -8.5, 58.15), (0.8, 0.8, 8.9), mat_steel, slope_deg)
add_box("Bay_RimR", ( 9.7, -8.5, 58.15), (0.8, 0.8, 8.9), mat_steel, slope_deg)
add_box("Bay_RackBack", (0, 0.4, 58.2), (17.5, 0.9, 7.6), mat_steel)

# ---------- six barrel proxies (3 cols x 2 rows, 4 deg up-cant) ----------
rows = [  # (centre_z, muzzle_y)
    (56.9, -8.7),
    (60.0, -6.1),
]
breech_y = 0.0
for ri, (zc, muzzle_y) in enumerate(rows):
    depth = breech_y - muzzle_y
    cy = (muzzle_y + breech_y) / 2
    for ci, xc in enumerate((-5.3, 0.0, 5.3)):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=1.45, depth=depth,
            location=(xc, cy, zc),
            rotation=(math.radians(86), 0, 0))
        o = bpy.context.active_object
        o.name = f"Bay_Barrel_{ri}_{ci}_Proxy"
        bpy.context.view_layer.update()
        o.data.materials.append(mat_barrel)
        parent_preserve(o)

bpy.context.view_layer.update()
print("PHASE1 bay objects:", sorted(o.name for o in bpy.data.objects if o.name.startswith("Bay")))
print("PHASE1 doors closed at rest, hinge R", tuple(HINGE['R']), "L", tuple(HINGE['L']))
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
