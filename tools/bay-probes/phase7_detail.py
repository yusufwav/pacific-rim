"""Phase 7 detail upgrade (v2 bay interior quality).

- Textured material copies from the model's own sets (SE_Internals ->
  SE_BayTexDark, SE_Body -> SE_BayTexLight) on housing/rim/inner doors/ribs/
  rack; planar UVs generated for the UV-less housing/rim meshes; UV scale-up
  on primitives so texture grain matches the armour.
- Barrels rebuilt high-detail (48-seg stepped profile, collar bolts, tube
  rings, ogive K-Stunner tips, bore tube, 6 rails, hydraulic line, domed
  breech cap with bolt circle, toothed gear discs, side pistons).
- New Bay_Rack bone under DEF-spine.003; barrels/rack frame/rackback/cables
  parented to it (pop-out animation in phase7_animate.py).
- Housing dressing: guide rails, wall pipes, rim rivets, junction boxes.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase7_detail.py
Saves tools/striker-bay.blend. Live GLB untouched (export is a later phase).
"""
import bpy, math
from collections import defaultdict
from mathutils import Matrix, Vector

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
CANT = math.radians(4.0)
AXIS_FWD = Vector((0, -math.cos(CANT), math.sin(CANT)))
RADIAL_U = Vector((0, math.sin(CANT), math.cos(CANT)))

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
assert arm.data.bones.get("Bay_Rack") is None, "Phase 7 detail already applied - aborting"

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
def parent_rack(obj): parent_preserve_to(obj, arm, 'BONE', 'Bay_Rack')

def make_mat(name, rgb, rough=0.6, metal=0.0, emission=None, estr=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emission is not None:
        for key in ('Emission Color', 'Emission'):
            if key in bsdf.inputs: bsdf.inputs[key].default_value = (*emission, 1.0); break
        if 'Emission Strength' in bsdf.inputs: bsdf.inputs['Emission Strength'].default_value = estr
    m.diffuse_color = (*rgb, 1.0)
    return m

def tex_copy(src_name, new_name, diffuse):
    m = bpy.data.materials.get(new_name)
    if m: return m
    m = bpy.data.materials[src_name].copy()
    m.name = new_name
    m.diffuse_color = (*diffuse, 1.0)
    return m

MAT_GUN   = make_mat("SE_BayGunmetal", (0.16,0.17,0.19), 0.48, 0.85)
MAT_BRASS = make_mat("SE_BayBrass",    (0.55,0.36,0.12), 0.38, 0.90)
MAT_BORE  = make_mat("SE_BayBore",     (0.015,0.015,0.018), 0.90, 0.20)
MAT_BORE.use_backface_culling = False
MAT_TIP   = make_mat("SE_BayTip",      (0.50,0.52,0.55), 0.32, 0.90)
MAT_CABLE = make_mat("SE_BayCable",    (0.05,0.05,0.055), 0.85, 0.05)
MAT_TEXD  = tex_copy("SE_Internals", "SE_BayTexDark",  (0.25,0.27,0.25))
MAT_TEXL  = tex_copy("SE_Body",      "SE_BayTexLight", (0.55,0.56,0.55))

def assign(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.material_index = 0
    return obj

def scale_uvs(obj, f):
    me = obj.data
    if not me.uv_layers: return
    for loop in me.uv_layers.active.data:
        loop.uv.x *= f; loop.uv.y *= f

def planar_uvs(obj, scale=0.25):
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1,2),(0,2),(0,1)][ax]
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co[a]*scale, co[b]*scale)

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

# ---------------- Bay_Rack bone ----------------
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones.new("Bay_Rack")
eb.head = (-1.5, -0.5, 58.3); eb.tail = (1.5, -0.5, 58.3)
eb.parent = arm.data.edit_bones["DEF-spine.003"]
eb.use_connect = False; eb.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
print("PHASE7 Bay_Rack bone created, total bones", len(arm.data.bones))

# ---------------- remove v1 rack dressing ----------------
for o in [o for o in bpy.data.objects if o.name.startswith(("Bay_Barrel_", "Bay_Cables", "Bay_RackFrame"))]:
    bpy.data.objects.remove(o, do_unlink=True)
print("PHASE7 removed v1 barrels/cables/frame")

# ---------------- textured materials on existing dressing ----------------
housing = bpy.data.objects["Bay_Housing"]
assign(housing, MAT_TEXD); planar_uvs(housing, 0.25)
rimf = bpy.data.objects["Bay_RimFrame"]
assign(rimf, MAT_TEXL); planar_uvs(rimf, 0.25)
rackback = bpy.data.objects["Bay_RackBack"]
assign(rackback, MAT_TEXL); scale_uvs(rackback, 2.0)
parent_rack(rackback)
for nm in ("Bay_DoorInner.L", "Bay_DoorInner.R"):
    o = bpy.data.objects[nm]; assign(o, MAT_TEXD); scale_uvs(o, 2.0)
for nm in ("Bay_DoorRim.L", "Bay_DoorRim.R"):
    o = bpy.data.objects[nm]; assign(o, MAT_TEXD); planar_uvs(o, 0.3)
for o in bpy.data.objects:
    if o.name.startswith("Bay_Rib"):
        assign(o, MAT_TEXD); scale_uvs(o, 2.0)
    elif o.name.startswith("Bay_HingeArm") or o.name.startswith("Bay_Ram"):
        assign(o, MAT_TEXL); scale_uvs(o, 2.0)
print("PHASE7 textured materials assigned")

# ---------------- barrels v2 ----------------
def build_barrel_v2(ri, ci, xc, zc, muzzle_y):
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
    seg("collar", 0.0, 1.05, 1.42, MAT_TEXD, fill='NOTHING')
    seg("neck", 0.95, 1.4, 1.20, MAT_TEXD)
    seg("tube", 1.3, L-2.3, 1.27, MAT_TEXD)
    seg("chamber", L-2.35, L-0.65, 1.50, MAT_TEXD)
    # domed end cap
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.38,
        location=at(L-0.62), rotation=(math.radians(86),0,0))
    dome = bpy.context.active_object; dome.name = "dome"; dome.scale = (1,1,0.55)
    bpy.context.view_layer.update(); assign(dome, MAT_TEXD); parts.append(dome)
    # muzzle rim torus + tube rings + chamber grooves
    for nm, s, maj, mino, mat in (("rim",0.10,1.36,0.14,MAT_GUN),
                                  ("ring1",L*0.32,1.29,0.07,MAT_GUN),
                                  ("ring2",L*0.52,1.29,0.07,MAT_GUN),
                                  ("ring3",L*0.72,1.29,0.07,MAT_GUN),
                                  ("groove1",L-2.0,1.51,0.06,MAT_BORE),
                                  ("groove2",L-1.35,1.51,0.06,MAT_BORE)):
        bpy.ops.mesh.primitive_torus_add(major_radius=maj, minor_radius=mino,
            major_segments=48, minor_segments=10, location=at(s),
            rotation=(math.radians(86),0,0))
        t = bpy.context.active_object; t.name = nm; assign(t, mat)
        bpy.context.view_layer.update(); parts.append(t)
    # brass bands (open)
    for bi, (sb, rb) in enumerate(((0.52,1.42),(1.18,1.20),(L*0.45,1.27),(L-1.5,1.50))):
        seg(f"band{bi}", sb-0.13, sb+0.13, rb+0.07, MAT_BRASS, fill='NOTHING')
    # collar bolts (8 radial)
    for bi in range(8):
        th = bi*math.pi/4 + 0.2
        rd = radial(th)
        o = add_cyl(f"cbolt{bi}", (0,0,0), 0.09, 0.20, MAT_TIP, verts=10)
        o.location = at(0.45) + rd*1.44
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector((0,0,1)).rotation_difference(rd)
        bpy.context.view_layer.update(); parts.append(o)
    # endcap bolt circle (8, axis = barrel axis)
    for bi in range(8):
        th = bi*math.pi/4
        o = add_cyl(f"ebolt{bi}", at(L-0.28) + radial(th)*0.95, 0.10, 0.18, MAT_TIP, verts=10)
        parts.append(o)
    # bore: inner tube + back disc
    seg("boretube", 0.30, 1.25, 0.86, MAT_BORE, fill='NOTHING', verts=32)
    seg("boredisc", 1.22, 1.34, 0.86, MAT_BORE, verts=32)
    # ogive tip: 3 stacked cones + band + base
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.62, radius2=0.40, depth=0.45,
        location=at(0.95), rotation=(math.radians(86),0,0))
    c1 = bpy.context.active_object; c1.name = "tip1"; assign(c1, MAT_TIP); bpy.context.view_layer.update(); parts.append(c1)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.40, radius2=0.18, depth=0.40,
        location=at(0.55), rotation=(math.radians(86),0,0))
    c2 = bpy.context.active_object; c2.name = "tip2"; assign(c2, MAT_TIP); bpy.context.view_layer.update(); parts.append(c2)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.18, radius2=0.03, depth=0.35,
        location=at(0.20), rotation=(math.radians(86),0,0))
    c3 = bpy.context.active_object; c3.name = "tip3"; assign(c3, MAT_TIP); bpy.context.view_layer.update(); parts.append(c3)
    seg("tipband", 0.92, 1.08, 0.64, MAT_BRASS, fill='NOTHING', verts=24)
    seg("tipbase", 1.15, 1.38, 0.62, MAT_TIP, verts=24)
    # 6 longitudinal rails + top hydraulic line
    for ai, thdeg in enumerate((30, 90, 150, 210, 270, 330)):
        th = math.radians(thdeg)
        o = add_cyl(f"rail{ai}", at((1.5+L-1.3)/2) + radial(th)*1.31, 0.08, (L-1.3)-1.5, MAT_TEXL, verts=10)
        parts.append(o)
    o = add_cyl("hydline", at((1.2+L-0.8)/2) + radial(math.radians(90))*1.40, 0.07, (L-0.8)-1.2, MAT_BRASS, verts=10)
    parts.append(o)
    # breech block + side pistons
    bb = add_box("breech", at(L+0.35), (2.4, 2.4, 1.0), MAT_TEXD,
                basis=((1,0,0), tuple(RADIAL_U), tuple(AXIS_FWD)))
    parts.append(bb)
    for ps in (-1, 1):
        o = add_cyl(f"piston{ps}", at(L-0.2) + Vector((ps*1.48,0,0)), 0.16, 2.0, MAT_TEXL, verts=14)
        parts.append(o)
        o = add_cyl(f"prod{ps}", at(L-0.2) + Vector((ps*1.48,0,0)) - AXIS_FWD*1.35, 0.10, 0.8, MAT_TIP, verts=12)
        parts.append(o)
    # gear disc + teeth + hub + axle
    side = -1 if xc < -0.1 else 1
    if abs(xc) < 0.1 and ri == 0: side = -1
    G = at(L-0.5) + Vector((side*1.95, 0, 0))
    gd = add_cyl("gear", G, 1.15, 0.36, MAT_TEXD, rot=(0, math.radians(90), 0), verts=24)
    parts.append(gd)
    hub = add_cyl("hub", G + Vector((side*0.24, 0, 0)), 0.45, 0.6, MAT_BRASS,
                  rot=(0, math.radians(90), 0), verts=16)
    parts.append(hub)
    axle = add_cyl("axle", G - Vector((side*0.55, 0, 0)), 0.22, 0.9, MAT_TIP,
                   rot=(0, math.radians(90), 0), verts=12)
    parts.append(axle)
    for ti in range(16):
        ph = ti * math.pi/8
        rd = Vector((0, math.cos(ph), math.sin(ph)))
        tg = Vector((0, -math.sin(ph), math.cos(ph)))
        tooth = add_box(f"tooth{ti}", G + rd*1.22, (0.38, 0.34, 0.34), MAT_TEXD,
                        basis=((1,0,0), tuple(rd), tuple(tg)))
        parts.append(tooth)
    # UV grain scale on textured parts (before join, per component mesh)
    for o in parts:
        if o.data.materials and o.data.materials[0] in (MAT_TEXD, MAT_TEXL):
            scale_uvs(o, 3.0)
    b = join_objs(parts, f"Bay_Barrel_{ri}_{ci}")
    parent_rack(b)
    return b

BARREL_ROWS = [(56.7, -7.0), (59.6, -5.0)]
for ri, (zc, muzzle_y) in enumerate(BARREL_ROWS):
    for ci, xc in enumerate((-4.8, 0.0, 4.8)):
        build_barrel_v2(ri, ci, xc, zc, muzzle_y)
        print(f"PHASE7 barrel {ri}{ci} built")

# ---------------- rack frame v2 (parented to Bay_Rack) ----------------
rparts = []
def rack_box(name, loc, dims, mat):
    o = add_box(name, loc, dims, mat); rparts.append(o); return o
rack_box("railT", (0, 0.15, 61.05), (16.8, 0.7, 0.55), MAT_TEXL)
rack_box("railB", (0, 0.15, 55.15), (16.8, 0.7, 0.55), MAT_TEXL)
rack_box("saddle0", (0, -0.35, 56.7), (16.8, 0.5, 0.85), MAT_TEXD)
rack_box("saddle1", (0, -0.35, 59.6), (16.8, 0.5, 0.85), MAT_TEXD)
for xi in (-8.1, -2.4, 2.4, 8.1):
    rack_box(f"railV{xi}", (xi, 0.15, 58.15), (0.55, 0.65, 6.6), MAT_TEXL)
for sgn in (-1, 1):
    rack_box(f"cheek{sgn}", (sgn*8.35, -0.6, 58.3), (0.45, 3.2, 6.8), MAT_TEXD)
    for zi, zc in enumerate((56.2, 60.4)):
        o = add_cyl(f"roller{sgn}_{zi}", (sgn*8.35, -1.8, zc), 0.38, 0.55, MAT_TIP,
                    rot=(0, math.radians(90), 0), verts=20)
        rparts.append(o)
for o in rparts: scale_uvs(o, 2.0)
frame = join_objs(rparts, "Bay_RackFrame")
parent_rack(frame)

# ---------------- cables v2 (rack-internal, parented to Bay_Rack) ----------------
def cable(name, pts, radius=0.14):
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
    assign(o, MAT_CABLE)
    bpy.context.view_layer.update()
    return o

cables = [
    cable("harnessTop", [(-7.2,0.35,61.15),(0,0.15,61.35),(7.2,0.35,61.15)], 0.17),
    cable("harnessBot", [(-7.0,0.35,55.3),(0,0.15,55.1),(7.0,0.35,55.3)], 0.16),
    cable("loomR", [(7.6,0.3,60.8),(8.4,-0.8,59.8),(7.4,-0.4,58.7)], 0.15),
    cable("loomL", [(-7.6,0.3,60.8),(-8.4,-0.8,59.8),(-7.4,-0.4,58.7)], 0.15),
]
for ri, (zc, _my) in enumerate(BARREL_ROWS):
    for xc in (-4.8, 0.0, 4.8):
        cables.append(cable(f"stub{ri}{xc}", [(xc-0.7,0.55,zc+1.25),(xc-0.9,1.05,zc+1.8),(xc-1.7,1.3,zc+1.95)], 0.12))
cable_obj = join_objs(cables, "Bay_Cables")
parent_rack(cable_obj)

# ---------------- housing dressing (static, parented to spine) ----------------
dress = []
for sgn in (-1, 1):
    dress.append(add_box(f"guiderail{sgn}", (sgn*8.85, -2.0, 58.4), (0.35, 6.5, 0.8), MAT_TEXL))
    dress.append(add_box(f"jbox{sgn}", (sgn*5.9, 1.0, 60.55), (1.1, 0.7, 0.95), MAT_TEXL))
    dress.append(add_cyl(f"wallpipe{sgn}", (sgn*8.85, -1.6, 58.75), 0.16, 5.2, MAT_TEXL, verts=14))
dress.append(add_cyl("pipeTop", (0, -2.0, 60.85), 0.16, 6.0, MAT_TEXL, verts=14))
dress.append(add_cyl("pipeBot", (0, -2.0, 55.15), 0.16, 6.0, MAT_TEXL, verts=14))
for o in dress: scale_uvs(o, 2.0)
djoint = join_objs(dress, "Bay_HousingDetail")
parent_spine(djoint)

# rim rivets along bottom/top rim segments
rivets = []
def rivet(x, z):
    n = Vector((-0.19*(1 if x >= 0 else -1), 1.0, -0.66)).normalized()
    loc = Vector((x, door_plane_y(x, z)+0.60, z)) + n*0.04
    o = add_cyl("riv", loc, 0.09, 0.16, MAT_TEXL, rot=(0,0,0), verts=10)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0,0,1)).rotation_difference(n)
    bpy.context.view_layer.update()
    rivets.append(o)
for t in (0.12, 0.3, 0.48, 0.66, 0.84):
    rivet(5.0*t, 54.45 + 1.05*t); rivet(-5.0*t, 54.45 + 1.05*t)
    rivet(5.2*t, 61.55 + 0.10*t); rivet(-5.2*t, 61.55 + 0.10*t)
riv = join_objs(rivets, "Bay_Rivets")
parent_spine(riv)

bpy.context.view_layer.update()
print("PHASE7 bay objects:", len([o for o in bpy.data.objects if o.name.startswith("Bay")]))
print("PHASE7 bay polys:", sum(len(o.data.polygons) for o in bpy.data.objects if o.name.startswith("Bay") and o.type=='MESH'))
print("PHASE7 bones:", len(arm.data.bones))
bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
