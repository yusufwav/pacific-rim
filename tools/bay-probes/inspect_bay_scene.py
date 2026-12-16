import bpy
from collections import defaultdict

bpy.ops.wm.open_mainfile(filepath="C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-idle.blend")
sc = bpy.context.scene
print("SCENE", sc.name, "frames", sc.frame_start, sc.frame_end, "fps", sc.render.fps, "engine", sc.render.engine)
print("camera", sc.camera.name if sc.camera else None, sc.camera.location[:] if sc.camera else None)
print("lights", [(o.name, o.type, tuple(round(v,2) for v in o.location)) for o in bpy.data.objects if o.type == 'LIGHT'])
print("world", sc.world.name if sc.world else None, "use_nodes", sc.world.use_nodes if sc.world else None)

arm = bpy.data.objects.get("Striker_Eureka")
print("armature", arm, "frame", sc.frame_current, "actions", [a.name for a in bpy.data.actions])
if arm:
    print("armature matrix_world", [list(r) for r in arm.matrix_world])
    pb = arm.pose.bones.get("DEF-spine.003")
    print("chest bone", pb, "matrix", [list(r) for r in pb.matrix] if pb else None)

chest = bpy.data.objects.get("Chest")
print("chest parent", chest.parent, chest.parent_type, repr(chest.parent_bone))
print("chest matrix_world", [list(r) for r in chest.matrix_world])
print("chest dims", tuple(round(v,3) for v in chest.dimensions))
print("chest modifiers", [(m.name, m.type) for m in chest.modifiers])

me = chest.data
n = len(me.vertices)
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a,b):
    ra, rb = find(a), find(b)
    if ra != rb: parent[rb] = ra
for e in me.edges:
    union(e.vertices[0], e.vertices[1])

faces_by_root = defaultdict(list)
verts_by_root = defaultdict(list)
for p in me.polygons:
    faces_by_root[find(p.vertices[0])].append(p.index)
for i in range(n):
    verts_by_root[find(i)].append(i)

mw = chest.matrix_world
doors = []
for root, faces in faces_by_root.items():
    if len(faces) == 58 and len(verts_by_root[root]) == 43:
        pts = [mw @ me.vertices[i].co for i in verts_by_root[root]]
        cx = sum(p.x for p in pts)/len(pts)
        cy = sum(p.y for p in pts)/len(pts)
        cz = sum(p.z for p in pts)/len(pts)
        if cy < -6 and 54 < cz < 63 and 3 < abs(cx) < 8:
            doors.append((root, faces, verts_by_root[root], (cx,cy,cz)))
            print("DOOR root", root, "faces", len(faces), "verts", len(verts_by_root[root]), "center", tuple(round(v,2) for v in (cx,cy,cz)))
print("door count", len(doors))

# boundary edges of the two door islands
door_faces = set()
for d in doors:
    door_faces.update(d[1])
bnd = defaultdict(int)
for e in me.edges:
    if len(e.link_faces) if False else False: pass
face_edges = defaultdict(list)
for p in me.polygons:
    for ek in p.edge_keys:
        face_edges[ek].append(p.index)
bnd_edges = [ek for ek, fs in face_edges.items() if len(fs) == 1 and any(f in door_faces for f in fs)]
print("door boundary edges", len(bnd_edges))
door_verts = set()
for d in doors: door_verts.update(d[2])
bverts = [v for ek in bnd_edges for v in ek if v in door_verts]
print("boundary verts", len(set(bverts)))

# materials node rough dump
for matname in ("SE_Body","SE_Internals","SE_Limbs","SE_Lights"):
    m = bpy.data.materials.get(matname)
    if not m: continue
    print("MAT", matname, "nodes", [n.type for n in m.node_tree.nodes] if m.use_nodes else None)
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                print("  base", tuple(round(v,3) for v in n.inputs['Base Color'].default_value), "metal", round(n.inputs['Metallic'].default_value,2), "rough", round(n.inputs['Roughness'].default_value,2))
