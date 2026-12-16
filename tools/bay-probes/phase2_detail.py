"""Phase 2 detail for the missile bay.

- Cut the fixed centre-strip components (2x16-face islands at x~0) from Chest
  that occluded the centre barrels.
- Doors: inner shell plate offset +0.55 (into chest), perimeter rim ribbon,
  longitudinal + cross ribs, hinge arms/knuckles, latch blocks -- all
  parented to the door objects so they follow the swing.
- Footprint-fitted rim frame (outer loop just inside the door footprint,
  recessed 0.55 behind door skin) + skirt, covering the housing gap.
- Detailed rack: six stepped barrels (collar/neck/tube/chamber/endcap joined
  per barrel) with brass bands, longitudinal rails, dark bore + loaded
  K-Stunner tip, breech block + gear disc per barrel; rack frame rails;
  cable looms merged to one object; two emissive service lamps; latch post.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase2_detail.py
Saves tools/striker-bay.blend. No bones/animation yet (Phases 3-4).
"""
import bpy, bmesh, math
from collections import defaultdict
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
HINGE = {'R': Vector((9.95, -6.7, 59.0)), 'L': Vector((-9.95, -6.7, 59.0))}
CANT = math.radians(4.0)
AXIS_FWD = Vector((0, -math.cos(CANT), math.sin(CANT)))           # breech -> muzzle
RADIAL_U = Vector((0, math.sin(CANT), math.cos(CANT)))            # in-plane radial

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
chest = bpy.data.objects["Chest"]
# idempotent rebuild: remove any previous Phase 2 dressing first
_prev = [o for o in bpy.data.objects if o.name.startswith((
    "Bay_DoorInner.", "Bay_DoorRim.", "Bay_Rib", "Bay_Hinge", "Bay_Ram.", "Bay_Latch",
    "Bay_RimFrame", "Bay_Barrel_", "Bay_RackFrame", "Bay_Cables", "Bay_Lamps"))]
for o in _prev: bpy.data.objects.remove(o, do_unlink=True)
if _prev: print("PHASE2 removing previous detail objects:", len(_prev))

# ---------------- helpers ----------------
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

def parent_spine(obj):
    parent_preserve_to(obj, arm, 'BONE', 'DEF-spine.003')

def make_mat(name, rgb, rough=0.6, metal=0.0, emission=None, estr=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emission is not None:
        for key in ('Emission Color', 'Emission'):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (*emission, 1.0); break
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = estr
    m.diffuse_color = (*rgb, 1.0)
    return m

MAT_GUN   = make_mat("SE_BayGunmetal", (0.16,0.17,0.19), 0.48, 0.85)
MAT_BRASS = make_mat("SE_BayBrass",    (0.55,0.36,0.12), 0.38, 0.90)
MAT_BORE  = make_mat("SE_BayBore",     (0.015,0.015,0.018), 0.90, 0.20)
MAT_TIP   = make_mat("SE_BayTip",      (0.45,0.47,0.50), 0.35, 0.90)
MAT_CABLE = make_mat("SE_BayCable",    (0.05,0.05,0.055), 0.85, 0.05)
MAT_LAMP  = make_mat("SE_BayLamp",     (0.10,0.12,0.14), 0.4, 0.0, emission=(0.65,0.80,1.0), estr=2.5)
MAT_INNER = make_mat("SE_BayInnerDoor",(0.30,0.32,0.30), 0.62, 0.60)

def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj

def add_box(name, loc, dims, mat=None, rot=None, basis=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name
    if basis is not None:
        X, Y, Z = [Vector(v).normalized()*d for v, d in zip(basis, dims)]
        L = Vector(loc)
        m = Matrix(((X.x, Y.x, Z.x, L.x), (X.y, Y.y, Z.y, L.y), (X.z, Y.z, Z.z, L.z), (0,0,0,1)))
        o.matrix_world = m
    else:
        if rot: o.rotation_euler = rot
        o.scale = dims
    bpy.context.view_layer.update()
    if mat: assign(o, mat)
    return o

def add_cyl(name, loc, radius, depth, mat=None, rot=(math.radians(86),0,0), verts=24, fill='NGON'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc, rotation=rot, end_fill_type=fill)
    o = bpy.context.active_object; o.name = name
    bpy.context.view_layer.update()
    if mat: assign(o, mat)
    return o

def join_objs(objs, new_name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = new_name
    bpy.context.view_layer.update()
    return o

def door_plane_y(x, z):
    return 0.66*z - 47.3 + 0.19*abs(x)

# ---------------- 1. cut centre strips from Chest ----------------
me, mw = chest.data, chest.matrix_world
n = len(me.vertices)
par = list(range(n))
def find(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: par[rb] = ra
for e in me.edges: union(e.vertices[0], e.vertices[1])
comp_faces = defaultdict(list); comp_verts = defaultdict(list)
for p in me.polygons: comp_faces[find(p.vertices[0])].append(p.index)
for i in range(n): comp_verts[find(i)].append(i)
strip_roots = []
for root, fis in comp_faces.items():
    if len(fis) != 16: continue
    pts = [mw @ me.vertices[i].co for i in comp_verts[root]]
    if max(abs(p.x) for p in pts) < 0.2 and 55 < min(p.z for p in pts) and max(p.z for p in pts) < 61:
        strip_roots.append(root)
print("PHASE2 centre strip roots", strip_roots)
if len(strip_roots) == 2:
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    cut = [f for f in bm.faces if find(f.verts[0].index) in set(strip_roots)]
    print("PHASE2 cutting centre strip faces:", len(cut))
    assert len(cut) == 32
    bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
    bm.to_mesh(me); bm.free()
    print("PHASE2 Chest polys now", len(me.polygons))
else:
    assert len(strip_roots) == 0, "unexpected strip roots - already cut?"
    print("PHASE2 centre strips already cut, skipping")

# ---------------- 2. door inner detail (parented to doors) ----------------
SLOPE_DIR = Vector((0, 0.551, 0.835)).normalized()
RIB_Y = SLOPE_DIR.cross(Vector((1,0,0))).normalized()   # ~ (0,0.835,-0.551)
RIB_X = RIB_Y.cross(SLOPE_DIR).normalized()
RIB_BASIS = (RIB_X, RIB_Y, SLOPE_DIR)

for side in ('R', 'L'):
    sgn = 1 if side == 'R' else -1
    door = bpy.data.objects[f"Bay_Door.{side}"]
    hinge = HINGE[side]

    # inner shell plate: duplicate shell offset +0.55 into the chest (local +Y at rest)
    inner = door.copy(); inner.data = door.data.copy()
    inner.name = f"Bay_DoorInner.{side}"
    door.users_collection[0].objects.link(inner) if door.users_collection else bpy.context.collection.objects.link(inner)
    inner.parent = None
    inner.matrix_world = Matrix.Translation(hinge)
    inner.data.transform(Matrix.Translation((0, 0.55, 0)))
    assign(inner, MAT_INNER)
    for p in inner.data.polygons: p.material_index = 0
    bpy.context.view_layer.update()
    parent_preserve_to(inner, door, 'OBJECT')

    # perimeter rim ribbon: boundary loop -> offset loop quads (door-local frame)
    bm = bmesh.new(); bm.from_mesh(door.data)
    bnd_edges = [e for e in bm.edges if len(e.link_faces) == 1]
    adj = defaultdict(list)
    for e in bnd_edges:
        a, b = e.verts[0].index, e.verts[1].index
        adj[a].append(b); adj[b].append(a)
    start = bnd_edges[0].verts[0].index
    bm.free()
    loop = [start]; prev = -1; cur = start
    while True:
        nxt = adj[cur][0] if adj[cur][0] != prev else adj[cur][1]
        if nxt == start: break
        loop.append(nxt); prev, cur = cur, nxt
    assert len(loop) == len(bnd_edges), (len(loop), len(bnd_edges))
    lp = [door.data.vertices[i].co.copy() for i in loop]
    verts = [tuple(v) for v in lp] + [tuple(v + Vector((0, 0.55, 0))) for v in lp]
    m = len(loop)
    faces = [(i, (i+1) % m, (i+1) % m + m, i + m) for i in range(m)]
    rmesh = bpy.data.meshes.new(f"Bay_DoorRim.{side}")
    rmesh.from_pydata(verts, [], faces); rmesh.update()
    rim = bpy.data.objects.new(f"Bay_DoorRim.{side}", rmesh)
    bpy.context.collection.objects.link(rim)
    rmesh.materials.append(MAT_INNER)
    rim.matrix_world = Matrix.Translation(hinge)
    bpy.context.view_layer.update()
    parent_preserve_to(rim, door, 'OBJECT')

    # ribs on the inner plate (back surface at door_plane+0.55; ribs proud +0.36)
    def rib(name, cx, cz, dims):
        cy = door_plane_y(cx, cz) + 0.55 + 0.18
        o = add_box(name, (cx, cy, cz), dims, MAT_INNER, basis=RIB_BASIS)
        parent_preserve_to(o, door, 'OBJECT')
        return o
    rib(f"Bay_RibLong1.{side}", sgn*2.4, 58.4, (0.55, 0.36, 3.2))
    rib(f"Bay_RibLong2.{side}", sgn*6.8, 58.6, (0.55, 0.36, 2.8))
    rib(f"Bay_RibCross.{side}", sgn*4.0, 58.55, (5.6, 0.36, 0.55))

    # hinge arms + knuckles (arms parented to door; knuckle on axis invariant)
    for zi, (zc, yc) in enumerate(((60.3, -6.15), (57.4, -6.60))):
        arm_o = add_box(f"Bay_HingeArm{zi}.{side}", (sgn*8.75, yc, zc), (2.4, 0.55, 0.65), MAT_GUN)
        parent_preserve_to(arm_o, door, 'OBJECT')
        kn = add_cyl(f"Bay_HingeKnuckle{zi}.{side}", (sgn*9.95, -6.7, zc), 0.34, 0.85, MAT_GUN,
                     rot=(0,0,0), verts=16)
        parent_preserve_to(kn, door, 'OBJECT')
    # hydraulic ram housing on inner face near hinge
    ram = add_cyl(f"Bay_Ram.{side}", (sgn*8.3, door_plane_y(8.3, 59.2)+0.85, 59.2), 0.27, 2.4, MAT_GUN,
                  rot=(0, math.radians(90), 0), verts=14)
    parent_preserve_to(ram, door, 'OBJECT')
    # latch block near centre edge
    lb = add_box(f"Bay_Latch.{side}", (sgn*0.85, door_plane_y(0.85, 58.4)+0.85, 58.4),
                 (0.85, 0.7, 1.5), MAT_BRASS, basis=RIB_BASIS)
    parent_preserve_to(lb, door, 'OBJECT')
    print(f"PHASE2 door {side} inner detail done")

# fixed hinge knuckles between arms (parented to spine)
for side, sgn in (('R', 1), ('L', -1)):
    kn = add_cyl(f"Bay_HingeKnuckleFix.{side}", (sgn*9.95, -6.7, 58.85), 0.34, 0.9, MAT_GUN, rot=(0,0,0), verts=16)
    parent_spine(kn)

# ---------------- 3. fitted rim frame + skirt ----------------
LOOP_XZ = [(0.0,54.9),(4.7,55.8),(9.2,59.0),(4.9,61.1),(0.0,61.2),
           (-4.9,61.1),(-9.2,59.0),(-4.7,55.8)]
OUTER_XZ = [(0.0,54.45),(5.0,55.5),(9.6,59.0),(5.2,61.55),(0.0,61.65),
            (-5.2,61.55),(-9.6,59.0),(-5.0,55.5)]
def loop_pts(xz_list, recess):
    return [Vector((x, door_plane_y(x, z)+recess, z)) for x, z in xz_list]
outer = loop_pts(OUTER_XZ, 0.55)
inner_l = loop_pts(LOOP_XZ, 0.55)
outer_back = [Vector((v.x, v.y+1.3, v.z)) for v in outer]
verts = [tuple(v) for v in outer+inner_l+outer_back]
nn = len(outer)
faces = []
for i in range(nn):
    j = (i+1) % nn
    faces.append((i, j, nn+j, nn+i))                       # rim face
    faces.append((j, 2*nn+j, 2*nn+i, i))                   # outer skirt strip (approx winding)
    # skirt proper: outer -> outer_back
    faces[-1] = (i, j, 2*nn+j, 2*nn+i)
rmesh = bpy.data.meshes.new("Bay_RimFrame")
rmesh.from_pydata(verts, [], faces); rmesh.update()
rimf = bpy.data.objects.new("Bay_RimFrame", rmesh)
bpy.context.collection.objects.link(rimf)
rmesh.materials.append(MAT_GUN)
parent_spine(rimf)
print("PHASE2 rim frame built")

# ---------------- 4. detailed barrels ----------------
for o in [o for o in bpy.data.objects if "_Proxy" in o.name]:
    bpy.data.objects.remove(o, do_unlink=True)

def build_barrel(ri, ci, xc, zc, muzzle_y):
    L = 0.6 - muzzle_y
    centre = Vector((xc, (muzzle_y+0.6)/2, zc))
    Pm = centre + AXIS_FWD*(L/2)
    def at(s): return Pm - AXIS_FWD*s
    parts = []
    def seg(name, s0, s1, r, mat, fill='NGON', verts=28):
        o = add_cyl(name, at((s0+s1)/2), r, s1-s0, mat, verts=verts, fill=fill)
        parts.append(o); return o
    seg("collar", 0.0, 1.0, 1.42, MAT_GUN, fill='NOTHING')
    seg("neck", 0.95, 1.4, 1.20, MAT_GUN)
    seg("tube", 1.3, L-2.3, 1.27, MAT_GUN)
    seg("chamber", L-2.35, L-0.65, 1.47, MAT_GUN)
    seg("endcap", L-0.7, L, 1.36, MAT_GUN)
    for bi, (sb, rb) in enumerate(((0.5,1.42),(1.18,1.20),(L*0.45,1.27),(L-1.5,1.47))):
        seg(f"band{bi}", sb-0.12, sb+0.12, rb+0.07, MAT_BRASS, verts=28, fill='NOTHING')
    # muzzle rim torus
    bpy.ops.mesh.primitive_torus_add(major_radius=1.34, minor_radius=0.13,
        major_segments=28, minor_segments=10, location=at(0.06),
        rotation=(math.radians(86),0,0))
    tor = bpy.context.active_object; tor.name = "rim"; assign(tor, MAT_GUN)
    bpy.context.view_layer.update(); parts.append(tor)
    # dark bore + loaded tip
    seg("bore", 0.45, 1.3, 0.84, MAT_BORE, verts=20)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.60, radius2=0.04, depth=1.0,
        location=at(0.72), rotation=(math.radians(86),0,0))
    cone = bpy.context.active_object; cone.name = "tip"; assign(cone, MAT_TIP)
    bpy.context.view_layer.update(); parts.append(cone)
    seg("tipband", 0.97, 1.13, 0.63, MAT_BRASS, verts=20, fill='NOTHING')
    # longitudinal rails
    rail_len = (L-1.3) - 1.5
    for ai, th in enumerate((45, 135, 225, 315)):
        thr = math.radians(th)
        off = (Vector((1,0,0))*math.cos(thr) + RADIAL_U*math.sin(thr)) * 1.30
        o = add_cyl(f"rail{ai}", at((1.5+L-1.3)/2) + off, 0.085, rail_len, MAT_GUN, verts=10)
        parts.append(o)
    # breech block
    bb = add_box("breech", at(L+0.35), (2.3, 2.3, 0.9), MAT_GUN,
                basis=((1,0,0), tuple(RADIAL_U), tuple(AXIS_FWD)))
    parts.append(bb)
    # gear disc on outer side (+ alternating for centre column)
    side = -1 if xc < -0.1 else 1
    if abs(xc) < 0.1 and ri == 0: side = -1
    G = at(L-0.4) + Vector((side*1.85, 0, 0))
    gd = add_cyl("gear", G, 1.02, 0.34, MAT_GUN, rot=(0, math.radians(90), 0), verts=18)
    parts.append(gd)
    hub = add_cyl("hub", G + Vector((side*0.22, 0, 0)), 0.42, 0.55, MAT_BRASS,
                  rot=(0, math.radians(90), 0), verts=14)
    parts.append(hub)
    for ti in range(12):
        ph = ti * math.pi/6
        radial = Vector((0, math.cos(ph), math.sin(ph)))
        tang = Vector((0, -math.sin(ph), math.cos(ph)))
        tooth = add_box(f"tooth{ti}", G + radial*1.08, (0.36, 0.30, 0.30), MAT_GUN,
                        basis=((1,0,0), tuple(radial), tuple(tang)))
        parts.append(tooth)
    b = join_objs(parts, f"Bay_Barrel_{ri}_{ci}")
    parent_spine(b)
    return b

BARREL_ROWS = [(56.7, -7.0), (59.6, -5.0)]   # (centre_z, muzzle_y)
for ri, (zc, muzzle_y) in enumerate(BARREL_ROWS):
    for ci, xc in enumerate((-4.8, 0.0, 4.8)):
        build_barrel(ri, ci, xc, zc, muzzle_y)
        print(f"PHASE2 barrel {ri}{ci} built")

# ---------------- 5. rack frame, cables, lamps, latch post ----------------
rack_parts = []
def rack_box(name, loc, dims):
    o = add_box(name, loc, dims, MAT_GUN); rack_parts.append(o); return o
rack_box("railT", (0, 0.15, 61.05), (16.8, 0.7, 0.55))
rack_box("railB", (0, 0.15, 55.15), (16.8, 0.7, 0.55))
rack_box("saddle0", (0, -0.35, 56.7), (16.8, 0.5, 0.85))
rack_box("saddle1", (0, -0.35, 59.6), (16.8, 0.5, 0.85))
for xi in (-8.1, -2.4, 2.4, 8.1):
    rack_box(f"railV{xi}", (xi, 0.15, 58.15), (0.55, 0.65, 6.6))
frame = join_objs(rack_parts, "Bay_RackFrame")
parent_spine(frame)

# existing RackBack -> gunmetal
rb = bpy.data.objects.get("Bay_RackBack")
if rb and rb.data.materials: rb.data.materials[0] = MAT_GUN

def cable(name, pts, radius=0.13):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object; o.name = name
    assign(o, MAT_CABLE)
    bpy.context.view_layer.update()
    return o

cables = [
    cable("loomR", [(7.6,-0.6,58.2),(8.9,-2.6,57.4),(9.0,-5.2,58.6)]),
    cable("loomL", [(-7.6,-0.6,58.2),(-8.9,-2.6,57.4),(-9.0,-5.2,58.6)]),
    cable("loomTop", [(0.0,0.8,60.9),(2.2,0.1,60.2),(4.6,-0.6,59.8)]),
    cable("loomBot", [(-6.0,0.5,55.2),(0.0,0.2,54.95),(6.0,0.5,55.2)]),
]
for ri, (zc, _my) in enumerate(BARREL_ROWS):
    for xc in (-4.8, 0.0, 4.8):
        cables.append(cable(f"stub{ri}{xc}", [(xc-0.7,0.5,zc+1.2),(xc-0.7,1.05,zc+1.85),(xc-1.5,1.25,zc+2.0)], 0.10))
cable_obj = join_objs(cables, "Bay_Cables")
parent_spine(cable_obj)

lamps = []
for sgn in (1, -1):
    lamps.append(add_box(f"lamp{sgn}", (sgn*8.9, -4.0, 59.3), (0.5, 1.4, 0.8), MAT_LAMP))
lamp_obj = join_objs(lamps, "Bay_Lamps")
parent_spine(lamp_obj)

# (fixed latch post removed in Phase 2 fix: it occluded the centre barrels)

bpy.context.view_layer.update()
print("PHASE2 bay objects:", sorted(o.name for o in bpy.data.objects if o.name.startswith("Bay")))
tot = sum(len(o.data.polygons) for o in bpy.data.objects if o.name.startswith("Bay") and o.type == 'MESH')
print("PHASE2 bay polys total:", tot)
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
