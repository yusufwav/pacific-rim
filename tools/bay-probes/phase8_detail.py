"""Phase 8 detail v3: per-gun mounts, slimmer barrels, door underside redesign.

- Delete the rigid Bay_Rack assembly (frame/cables) that clipped the chest;
  Bay_RackBack becomes a static back panel. Bay_Rack bone removed.
- Six Bay_Gun00..05 bones at each breech; barrels rebuilt slimmer
  (radii ~13% down) and parented per-gun, each with its own short cable loom.
- Door undersides rebuilt: contoured liner + recessed centre panel,
  perimeter rim tube, tapered ribs + diagonal braces, segmented hinge
  knuckles interleaved door/frame with a static axle pin, triangular gussets,
  angled ram, perimeter conduit, latch claw.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase8_detail.py
Saves tools/striker-bay.blend. Animation re-authored in phase8_animate.py.
"""
import bpy, bmesh, math
from collections import defaultdict
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
CANT = math.radians(4.0)
AXIS_FWD = Vector((0, -math.cos(CANT), math.sin(CANT)))
RADIAL_U = Vector((0, math.sin(CANT), math.cos(CANT)))
HINGE = {'R': Vector((9.95, -6.7, 59.0)), 'L': Vector((-9.95, -6.7, 59.0))}
GUNS = []  # (idx, ri, ci, xc, zc, muzzle_y)
for ri, (zc, my) in enumerate(((56.7, -7.0), (59.6, -5.0))):
    for ci, xc in enumerate((-4.8, 0.0, 4.8)):
        GUNS.append((ri*3+ci, ri, ci, xc, zc, my))

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
assert arm.data.bones.get("Bay_Gun00") is None, "Phase 8 already applied - aborting"

# ---------------- helpers ----------------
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

def parent_spine(obj): parent_preserve_to(obj, arm, 'BONE', 'DEF-spine.003')
def parent_gun(obj, idx): parent_preserve_to(obj, arm, 'BONE', f'Bay_Gun{idx:02d}')

def get_mat(name):
    return bpy.data.materials[name]
MAT_TEXD = get_mat("SE_BayTexDark"); MAT_TEXL = get_mat("SE_BayTexLight")
MAT_GUN = get_mat("SE_BayGunmetal"); MAT_BRASS = get_mat("SE_BayBrass")
MAT_BORE = get_mat("SE_BayBore"); MAT_TIP = get_mat("SE_BayTip"); MAT_CABLE = get_mat("SE_BayCable")

def assign(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.material_index = 0
    return obj

def scale_uvs(obj, f):
    me = obj.data
    if not me.uv_layers: return
    for loop in me.uv_layers.active.data:
        loop.uv.x *= f; loop.uv.y *= f

def add_box(name, loc, dims, mat=None, rot=None, basis=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object; o.name = name
    if basis is not None:
        X, Y, Z = [Vector(v).normalized()*d for v, d in zip(basis, dims)]
        L = Vector(loc)
        o.matrix_world = Matrix(((X.x, Y.x, Z.x, L.x), (X.y, Y.y, Z.y, L.y), (X.z, Y.z, Z.z, L.z), (0,0,0,1)))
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

def cyl_between(name, p1, p2, r, mat, verts=14):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    o = add_cyl(name, (0,0,0), r, d.length, mat, rot=(0,0,0), verts=verts)
    o.location = (p1 + p2) / 2
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0,0,1)).rotation_difference(d.normalized())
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

def door_plane_y(x, z):
    return 0.66*z - 47.3 + 0.19*abs(x)

def cable_mesh(name, pts, radius, mat, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co; bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object; o.name = name
    assign(o, mat)
    bpy.context.view_layer.update()
    return o

# ---------------- 1. per-gun bones; retire Bay_Rack ----------------
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
for idx, ri, ci, xc, zc, _my in GUNS:
    eb = arm.data.edit_bones.new(f"Bay_Gun{idx:02d}")
    eb.head = (xc-1.0, 0.4, zc); eb.tail = (xc+1.0, 0.4, zc)
    eb.parent = arm.data.edit_bones["DEF-spine.003"]
    eb.use_connect = False; eb.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
rackback = bpy.data.objects["Bay_RackBack"]
parent_spine(rackback)   # static back panel now
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones.get("Bay_Rack")
if eb: arm.data.edit_bones.remove(eb)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
print("PHASE8 bones:", len(arm.data.bones), [b.name for b in arm.data.bones if 'Bay' in b.name])

# ---------------- 2. remove v2 rack dressing + old door undersides ----------------
remove_prefixes = ("Bay_Barrel_", "Bay_Cables", "Bay_RackFrame", "Bay_DoorInner.",
                   "Bay_DoorRim.", "Bay_Rib", "Bay_HingeArm", "Bay_HingeKnuckle",
                   "Bay_Ram.", "Bay_Latch.")
removed = [o.name for o in bpy.data.objects if o.name.startswith(remove_prefixes)]
for o in [o for o in bpy.data.objects if o.name.startswith(remove_prefixes)]:
    bpy.data.objects.remove(o, do_unlink=True)
print("PHASE8 removed:", len(removed), "objects")

# ---------------- 3. barrels v3 (slimmer) + per-gun cable ----------------
def build_barrel_v3(idx, ri, ci, xc, zc, muzzle_y):
    L = 0.6 - muzzle_y
    centre = Vector((xc, (muzzle_y+0.6)/2, zc))
    Pm = centre + AXIS_FWD*(L/2)
    def at(s): return Pm - AXIS_FWD*s
    def radial(th):
        return Vector((1,0,0))*math.cos(th) + RADIAL_U*math.sin(th)
    parts = []
    def seg(name, s0, s1, r, mat, fill='NGON', verts=48):
        o = add_cyl(name, at((s0+s1)/2), r, s1-s0, mat, verts=verts, fill=fill)
        parts.append(o); return o
    seg("collar", 0.0, 1.05, 1.24, MAT_TEXD, fill='NOTHING')
    seg("neck", 0.95, 1.4, 1.05, MAT_TEXD)
    seg("tube", 1.3, L-2.3, 1.12, MAT_TEXD)
    seg("chamber", L-2.35, L-0.65, 1.32, MAT_TEXD)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.20,
        location=at(L-0.62), rotation=(math.radians(86),0,0))
    dome = bpy.context.active_object; dome.name = "dome"; dome.scale = (1,1,0.55)
    bpy.context.view_layer.update(); assign(dome, MAT_TEXD); parts.append(dome)
    for nm, s, maj, mino, mat in (("rim",0.10,1.18,0.12,MAT_GUN),
                                  ("ring1",L*0.32,1.14,0.06,MAT_GUN),
                                  ("ring2",L*0.52,1.14,0.06,MAT_GUN),
                                  ("ring3",L*0.72,1.14,0.06,MAT_GUN),
                                  ("groove1",L-2.0,1.33,0.05,MAT_BORE),
                                  ("groove2",L-1.35,1.33,0.05,MAT_BORE)):
        bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=mino,
            major_segments=48, minor_segments=10, location=at(s),
            rotation=(math.radians(86),0,0))
        t = bpy.context.active_object; t.name = nm; assign(t, mat)
        bpy.context.view_layer.update(); parts.append(t)
    for bi, (sb, rb) in enumerate(((0.52,1.24),(1.18,1.05),(L*0.45,1.12),(L-1.5,1.32))):
        seg(f"band{bi}", sb-0.12, sb+0.12, rb+0.06, MAT_BRASS, fill='NOTHING')
    for bi in range(8):
        rd = radial(bi*math.pi/4 + 0.2)
        o = add_cyl(f"cbolt{bi}", (0,0,0), 0.08, 0.18, MAT_TIP, verts=10)
        o.location = at(0.45) + rd*1.26
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector((0,0,1)).rotation_difference(rd)
        bpy.context.view_layer.update(); parts.append(o)
    for bi in range(8):
        o = add_cyl(f"ebolt{bi}", at(L-0.28) + radial(bi*math.pi/4)*0.82, 0.09, 0.16, MAT_TIP, verts=10)
        parts.append(o)
    seg("boretube", 0.30, 1.25, 0.74, MAT_BORE, fill='NOTHING', verts=32)
    seg("boredisc", 1.22, 1.34, 0.74, MAT_BORE, verts=32)
    for nm, r1, r2, dep, s in (("tip1",0.54,0.35,0.45,0.95),("tip2",0.35,0.16,0.40,0.55),("tip3",0.16,0.03,0.35,0.20)):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2, depth=dep,
            location=at(s), rotation=(math.radians(86),0,0))
        c = bpy.context.active_object; c.name = nm; assign(c, MAT_TIP)
        bpy.context.view_layer.update(); parts.append(c)
    seg("tipband", 0.92, 1.08, 0.56, MAT_BRASS, fill='NOTHING', verts=24)
    seg("tipbase", 1.15, 1.38, 0.54, MAT_TIP, verts=24)
    for ai, thdeg in enumerate((30, 90, 150, 210, 270, 330)):
        o = add_cyl(f"rail{ai}", at((1.5+L-1.3)/2) + radial(math.radians(thdeg))*1.16, 0.07, (L-1.3)-1.5, MAT_TEXL, verts=10)
        parts.append(o)
    o = add_cyl("hydline", at((1.2+L-0.8)/2) + radial(math.radians(90))*1.23, 0.06, (L-0.8)-1.2, MAT_BRASS, verts=10)
    parts.append(o)
    bb = add_box("breech", at(L+0.35), (2.05, 2.05, 0.9), MAT_TEXD,
                basis=((1,0,0), tuple(RADIAL_U), tuple(AXIS_FWD)))
    parts.append(bb)
    for ps in (-1, 1):
        o = add_cyl(f"piston{ps}", at(L-0.2) + Vector((ps*1.30,0,0)), 0.14, 2.0, MAT_TEXL, verts=14)
        parts.append(o)
        o = add_cyl(f"prod{ps}", at(L-0.2) + Vector((ps*1.30,0,0)) - AXIS_FWD*1.35, 0.09, 0.8, MAT_TIP, verts=12)
        parts.append(o)
    side = -1 if xc < -0.1 else 1
    if abs(xc) < 0.1 and ri == 0: side = -1
    G = at(L-0.5) + Vector((side*1.72, 0, 0))
    gd = add_cyl("gear", G, 1.00, 0.34, MAT_TEXD, rot=(0, math.radians(90), 0), verts=24)
    parts.append(gd)
    hub = add_cyl("hub", G + Vector((side*0.22, 0, 0)), 0.40, 0.55, MAT_BRASS,
                  rot=(0, math.radians(90), 0), verts=16)
    parts.append(hub)
    axle = add_cyl("axle", G - Vector((side*0.5, 0, 0)), 0.20, 0.85, MAT_TIP,
                   rot=(0, math.radians(90), 0), verts=12)
    parts.append(axle)
    for ti in range(16):
        ph = ti * math.pi/8
        rd = Vector((0, math.cos(ph), math.sin(ph)))
        tg = Vector((0, -math.sin(ph), math.cos(ph)))
        tooth = add_box(f"tooth{ti}", G + rd*1.06, (0.34, 0.30, 0.30), MAT_TEXD,
                        basis=((1,0,0), tuple(rd), tuple(tg)))
        parts.append(tooth)
    for o in parts:
        if o.data.materials and o.data.materials[0] in (MAT_TEXD, MAT_TEXL):
            scale_uvs(o, 3.0)
    b = join_objs(parts, f"Bay_Barrel_{ri}_{ci}")
    parent_gun(b, idx)
    # per-gun short loom along the chamber top, parented to the same gun bone
    loom = cable_mesh(f"Bay_GunCable{idx:02d}",
        [(xc, 0.45, zc+1.05), (xc+0.35, -1.4, zc+1.22), (xc+0.25, -3.2, zc+1.12)], 0.11, MAT_CABLE)
    parent_gun(loom, idx)
    return b

for idx, ri, ci, xc, zc, my in GUNS:
    build_barrel_v3(idx, ri, ci, xc, zc, my)
    print(f"PHASE8 gun {idx:02d} built")

# static guide strips on the back panel (guns slide away from these)
guides = []
for xi in (-7.3, -2.4, 2.4, 7.3):
    guides.append(add_box(f"guide{xi}", (xi, 0.45, 58.15), (0.5, 0.45, 6.6), MAT_TEXL))
for o in guides: scale_uvs(o, 2.0)
gobj = join_objs(guides, "Bay_Guides")
parent_spine(gobj)

# ---------------- 4. door underside redesign ----------------
SLOPE_DIR = Vector((0, 0.551, 0.835)).normalized()
RIB_Y = SLOPE_DIR.cross(Vector((1,0,0))).normalized()
RIB_X = RIB_Y.cross(SLOPE_DIR).normalized()

def tapered_rib(name, centre, along, length, w_base, w_tip, h, mat):
    A = Vector(along).normalized()
    N = (RIB_Y - A*RIB_Y.dot(A)).normalized()
    X = N.cross(A)
    C = Vector(centre)
    lb, lt = length/2, length/2
    local = [(-w_base/2,0,-lb),(w_base/2,0,-lb),(w_base/2,0,lb),(-w_base/2,0,lb),
             (-w_tip/2,h,-lt),(w_tip/2,h,-lt),(w_tip/2,h,lt),(-w_tip/2,h,lt)]
    verts = [tuple(C + X*x + N*y + A*z) for x, y, z in local]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    bpy.context.view_layer.update()
    return o

def gusset(name, sgn, zc, mat):
    # triangular prism: knuckle points A/B on the hinge axis, C on the liner
    cy = door_plane_y(sgn*7.6, zc+0.45) + 0.80
    A = Vector((sgn*9.7, -6.55, zc)); B = Vector((sgn*9.7, -6.55, zc+0.95))
    C = Vector((sgn*7.6, cy, zc+0.45))
    verts = []
    for dy in (-0.10, 0.10):
        for P in (A, B, C):
            verts.append(tuple(P + Vector((0, dy, 0))))
    faces = [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    bpy.context.view_layer.update()
    return o

for side in ('R', 'L'):
    sgn = 1 if side == 'R' else -1
    door = bpy.data.objects[f"Bay_Door.{side}"]
    hinge = HINGE[side]
    coll = door.users_collection[0] if door.users_collection else bpy.context.collection

    # liner plate (offset copy of the door shell)
    liner = door.copy(); liner.data = door.data.copy()
    liner.name = f"Bay_DoorLiner.{side}"
    coll.objects.link(liner)
    liner.parent = None
    liner.matrix_world = Matrix.Translation(hinge)
    liner.data.transform(Matrix.Translation((0, 0.52, 0)))
    assign(liner, MAT_TEXD); scale_uvs(liner, 2.0)
    bpy.context.view_layer.update()
    parent_preserve_to(liner, door, 'OBJECT')

    # recessed centre panel (scaled copy about the door centroid, proud of liner)
    verts_local = [v.co.copy() for v in door.data.vertices]
    cen = Vector((sum(v.x for v in verts_local)/len(verts_local),
                  sum(v.y for v in verts_local)/len(verts_local),
                  sum(v.z for v in verts_local)/len(verts_local)))
    panel = door.copy(); panel.data = door.data.copy()
    panel.name = f"Bay_DoorPanel.{side}"
    coll.objects.link(panel)
    panel.parent = None
    panel.matrix_world = Matrix.Translation(hinge)
    M = Matrix.Translation(cen + Vector((0, 0.34, 0))) @ Matrix.Diagonal((0.80, 1.0, 0.80, 1.0)) @ Matrix.Translation(-cen)
    panel.data.transform(M)
    assign(panel, MAT_TEXL); scale_uvs(panel, 2.0)
    bpy.context.view_layer.update()
    parent_preserve_to(panel, door, 'OBJECT')

    # perimeter rim tube along the boundary loop (door-local coords)
    bm = bmesh.new(); bm.from_mesh(door.data)
    bnd = [e for e in bm.edges if len(e.link_faces) == 1]
    adj = defaultdict(list)
    for e in bnd:
        a, b = e.verts[0].index, e.verts[1].index
        adj[a].append(b); adj[b].append(a)
    start = bnd[0].verts[0].index
    loop = [start]; prev = -1; cur = start
    while True:
        nxt = adj[cur][0] if adj[cur][0] != prev else adj[cur][1]
        if nxt == start: break
        loop.append(nxt); prev, cur = cur, nxt
    bm.free()
    assert len(loop) == len(bnd), (len(loop), len(bnd))
    loop_pts = [door.data.vertices[i].co.copy() + Vector((0, 0.52, 0)) for i in loop]
    rimtube = cable_mesh(f"Bay_DoorRimTube.{side}", [tuple(p) for p in loop_pts], 0.15, MAT_TEXD, cyclic=True)
    rimtube.matrix_world = Matrix.Translation(hinge)
    bpy.context.view_layer.update()
    parent_preserve_to(rimtube, door, 'OBJECT')

    # perimeter conduit (inset loop, proud of the panel)
    inset_pts = []
    for p in loop_pts:
        q = Vector((cen.x + (p.x-cen.x)*0.82, p.y + 0.28, cen.z + (p.z-cen.z)*0.82))
        inset_pts.append(tuple(q))
    conduit = cable_mesh(f"Bay_DoorConduit.{side}", inset_pts, 0.09, MAT_CABLE, cyclic=True)
    conduit.matrix_world = Matrix.Translation(hinge)
    bpy.context.view_layer.update()
    parent_preserve_to(conduit, door, 'OBJECT')

    # tapered ribs + diagonal braces (bases embedded in the panel surface)
    def rib(name, cx, cz, along, length, w0, w1, h=0.38):
        cy = door_plane_y(cx, cz) + 0.80
        o = tapered_rib(name, (cx, cy, cz), along, length, w0, w1, h, MAT_TEXL)
        parent_preserve_to(o, door, 'OBJECT')
        return o
    rib(f"Bay_RibLong1.{side}", sgn*2.4, 58.4, SLOPE_DIR, 3.4, 0.72, 0.42)
    rib(f"Bay_RibLong2.{side}", sgn*6.6, 58.6, SLOPE_DIR, 2.8, 0.66, 0.40)
    rib(f"Bay_RibCross.{side}", sgn*4.0, 58.55, Vector((1,0,0)), 5.6, 0.62, 0.38)
    rib(f"Bay_RibDiag1.{side}", sgn*4.1, 58.3, Vector((sgn*0.72, 0.42, 0.62)), 4.2, 0.5, 0.3)
    rib(f"Bay_RibDiag2.{side}", sgn*4.1, 58.7, Vector((sgn*0.72, -0.42, 0.62)), 4.2, 0.5, 0.3)

    # hinge stack: door knuckles (door) interleaved with fixed knuckles (spine)
    for zi, zc in enumerate((57.9, 58.9, 59.9)):
        kn = add_cyl(f"Bay_Knuckle{zi}.{side}", (sgn*9.95, -6.7, zc), 0.32, 0.62, MAT_TEXL, rot=(0,0,0), verts=20)
        scale_uvs(kn, 2.0)
        parent_preserve_to(kn, door, 'OBJECT')
    for zi, zc in enumerate((58.4, 59.4, 60.4)):
        kn = add_cyl(f"Bay_KnuckleFix{zi}.{side}", (sgn*9.95, -6.7, zc), 0.32, 0.5, MAT_GUN, rot=(0,0,0), verts=20)
        parent_spine(kn)
    pin_parts = [add_cyl(f"pin{side}", (sgn*9.95, -6.7, 59.15), 0.13, 3.6, MAT_TIP, rot=(0,0,0), verts=12)]
    for zc in (57.25, 61.05):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.22, location=(sgn*9.95, -6.7, zc))
        cap = bpy.context.active_object; cap.name = "pincap"; assign(cap, MAT_BRASS)
        bpy.context.view_layer.update(); pin_parts.append(cap)
    pin = join_objs(pin_parts, f"Bay_HingePin.{side}")
    parent_spine(pin)
    # triangular gussets liner -> knuckles
    for zi, zc in enumerate((57.9, 59.9)):
        g = gusset(f"Bay_Gusset{zi}.{side}", sgn, zc, MAT_TEXL)
        parent_preserve_to(g, door, 'OBJECT')

    # angled hydraulic ram on the inner face
    p1 = Vector((sgn*9.0, -5.95, 60.55))
    p2 = Vector((sgn*5.2, door_plane_y(5.2, 58.9)+0.98, 58.9))
    pm = p1.lerp(p2, 0.45)
    ram_parts = [cyl_between(f"ramBarrel{side}", p1, pm, 0.24, MAT_TEXL),
                 cyl_between(f"ramRod{side}", pm, p2, 0.15, MAT_TIP)]
    for nm, P in (("ramEnd1", p1), ("ramEnd2", p2)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.21, location=tuple(P))
        s = bpy.context.active_object; s.name = nm; assign(s, MAT_GUN)
        bpy.context.view_layer.update(); ram_parts.append(s)
    ram = join_objs(ram_parts, f"Bay_Ram.{side}")
    parent_preserve_to(ram, door, 'OBJECT')

    # latch claw at the centre edge
    claw_parts = [add_box(f"clawBase{side}", (sgn*0.85, door_plane_y(0.85, 58.4)+0.95, 58.4),
                          (0.8, 0.65, 1.4), MAT_BRASS, basis=(RIB_X, RIB_Y, SLOPE_DIR)),
                  add_box(f"clawHook{side}", (sgn*0.42, door_plane_y(0.42, 58.4)+0.72, 58.4),
                          (0.45, 0.5, 0.95), MAT_BRASS, basis=(RIB_X, RIB_Y, SLOPE_DIR))]
    claw = join_objs(claw_parts, f"Bay_Latch.{side}")
    parent_preserve_to(claw, door, 'OBJECT')
    print(f"PHASE8 door {side} underside rebuilt")

bpy.context.view_layer.update()
print("PHASE8 bones:", len(arm.data.bones))
print("PHASE8 bay objects:", len([o for o in bpy.data.objects if o.name.startswith("Bay")]))
print("PHASE8 bay polys:", sum(len(o.data.polygons) for o in bpy.data.objects if o.name.startswith("Bay") and o.type=='MESH'))
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
