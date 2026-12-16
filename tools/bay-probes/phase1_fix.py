"""Phase 1 fix after first blockout renders:
- cut aperture through ChestFoillerMesh (it filled the bay cavity)
- replace rectangular housing/rim with a footprint-shaped prism housing
  (front loop inset from the door footprint, recessed behind the door skin)
- rebuild barrel proxies recessed so caps cannot poke through closed doors
Run:
  blender --background --factory-startup --python tools/bay-probes/phase1_fix.py
Saves tools/striker-bay.blend.
"""
import bpy, bmesh, math
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]

def parent_preserve(obj, bone='DEF-spine.003'):
    bpy.context.view_layer.update()
    Wd = obj.matrix_world.copy()
    obj.parent = arm; obj.parent_type = 'BONE'; obj.parent_bone = bone
    obj.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    W1 = obj.matrix_world.copy(); B1 = obj.matrix_basis.copy()
    obj.matrix_parent_inverse = B1 @ W1.inverted() @ Wd @ B1.inverted()
    bpy.context.view_layer.update()
    err = max(abs(a-b) for r1, r2 in zip(obj.matrix_world, Wd) for a, b in zip(r1, r2))
    assert err < 1e-4, (obj.name, err)

def make_mat(name, rgb, rough=0.7, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*rgb, 1.0)
    return m

# ---- remove v1 blockout dressing ----
remove = [o for o in bpy.data.objects if o.name == "Bay_Housing" or o.name.startswith("Bay_Rim")
          or o.name.startswith("Bay_Barrel") or o.name == "Bay_RackBack"]
print("FIX removing:", [o.name for o in remove])
for o in remove:
    bpy.data.objects.remove(o, do_unlink=True)

# ---- footprint loop (x,z), ordered bottom-centre -> right -> top -> left ----
LOOP_XZ = [(0.0,54.9),(4.7,55.8),(9.2,59.0),(4.9,61.1),(0.0,61.2),
           (-4.9,61.1),(-9.2,59.0),(-4.7,55.8)]
def in_poly(x, z, poly):
    inside = False
    j = len(poly)-1
    for i in range(len(poly)):
        xi, zi = poly[i]; xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj-xi)*(z-zi)/(zj-zi)+xi):
            inside = not inside
        j = i
    return inside

# ---- cut ChestFoillerMesh via a rendered copy ----
# Edit-mode face hiding does NOT exclude faces from evaluated renders, and
# deleting faces from the original breaks Spine1/Spine2 SurfaceDeform binds
# (they check target poly count 240). So: original foil stays intact as the
# deform target but render-hidden; Bay_FoilCut copy gets aperture faces deleted.
foil = bpy.data.objects.get("ChestFoillerMesh")
assert foil is not None
if bpy.data.objects.get("Bay_FoilCut"):
    bpy.data.objects.remove(bpy.data.objects["Bay_FoilCut"], do_unlink=True)
# restore any previously hidden faces on the original
bf = bmesh.new(); bf.from_mesh(foil.data)
for f in bf.faces: f.hide_set(False)
bf.to_mesh(foil.data); bf.free()
foil.hide_render = True
cp = foil.copy()
cp.data = foil.data.copy()
cp.name = "Bay_FoilCut"
bpy.context.collection.objects.link(cp)
print("FIX foil copy vg", len(cp.vertex_groups), "mods", [(m.name, m.type) for m in cp.modifiers])
bm = bmesh.new(); bm.from_mesh(cp.data)
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
mw = cp.matrix_world
cut = []
for f in bm.faces:
    pts = [mw @ v.co for v in f.verts]
    cx = sum(p.x for p in pts)/len(pts); cz = sum(p.z for p in pts)/len(pts)
    if in_poly(cx, cz, LOOP_XZ):
        cut.append(f)
print(f"FIX foilcut faces {len(bm.faces)} deleting {len(cut)} (original intact, render-hidden)")
bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
bm.to_mesh(cp.data); bm.free()
print("FIX foilcut polys now", len(cp.data.polygons), "original polys", len(foil.data.polygons))

# ---- housing prism: front loop recessed 1.0 behind door plane y=0.66z-47.3+0.19|x| ----
def door_plane_y(x, z):
    return 0.66*z - 47.3 + 0.19*abs(x)
front = [Vector((x, door_plane_y(x, z)+1.0, z)) for x, z in LOOP_XZ]
back  = [Vector((x, 1.4, z)) for x, z in LOOP_XZ]
verts = [tuple(v) for v in front+back]
n = len(LOOP_XZ)
faces = [tuple(range(n, 2*n))]
for i in range(n):
    j = (i+1) % n
    faces.append((i, j, n+j, n+i))
mat_housing = make_mat("SE_BayHousing", (0.10, 0.11, 0.14), 0.9, 0.1)
mesh = bpy.data.meshes.new("Bay_Housing")
mesh.from_pydata(verts, [], faces); mesh.update()
housing = bpy.data.objects.new("Bay_Housing", mesh)
bpy.context.collection.objects.link(housing)
mesh.materials.append(mat_housing)
parent_preserve(housing)
print("FIX housing built, front loop y:", [round(v.y,2) for v in front])

mat_steel  = make_mat("SE_BayProxySteel", (0.38, 0.41, 0.46), 0.5, 0.6)
mat_barrel = make_mat("SE_BayProxyBarrel", (0.55, 0.28, 0.10), 0.55, 0.3)

bpy.ops.mesh.primitive_cube_add(location=(0, 1.1, 58.45))
rack = bpy.context.active_object; rack.name = "Bay_RackBack"; rack.dimensions = (17.0, 0.8, 7.9)
bpy.context.view_layer.update(); rack.data.materials.append(mat_steel)
parent_preserve(rack)

rows = [(56.9, -7.0), (60.0, -5.0)]  # (centre_z, muzzle_y) recessed clear of door skin
breech_y = 0.6
for ri, (zc, muzzle_y) in enumerate(rows):
    depth = breech_y - muzzle_y
    cy = (muzzle_y + breech_y)/2
    for ci, xc in enumerate((-4.8, 0.0, 4.8)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.4, depth=depth,
            location=(xc, cy, zc), rotation=(math.radians(86), 0, 0))
        o = bpy.context.active_object
        o.name = f"Bay_Barrel_{ri}_{ci}_Proxy"
        bpy.context.view_layer.update(); o.data.materials.append(mat_barrel)
        parent_preserve(o)

bpy.context.view_layer.update()
print("FIX bay objects:", sorted(o.name for o in bpy.data.objects if o.name.startswith("Bay")))
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
