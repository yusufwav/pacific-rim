import bpy, bmesh, math
from collections import defaultdict

bpy.ops.wm.open_mainfile(filepath="C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-idle.blend")
src = bpy.data.objects["Chest"]
me = src.data
mw = src.matrix_world

# connected components
n = len(me.vertices)
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
for e in me.edges:
    union(e.vertices[0], e.vertices[1])

# component sizes
nf = defaultdict(int)
for p in me.polygons:
    nf[find(p.vertices[0])] += 1

# candidate roots: 58, 52, 98, 123, 44 face pairs / center
by_size = defaultdict(list)
for root, c in nf.items():
    by_size[c].append(root)

groups = {}  # color -> list of roots
def add(color, size, pick=None):
    roots = by_size.get(size, [])
    if pick == 'pos':
        roots = [r for r in roots if (mw @ me.vertices[find_root_vertex(r)].co).x > 0]
    if pick == 'neg':
        roots = [r for r in roots if (mw @ me.vertices[find_root_vertex(r)].co).x < 0]
    groups[color] = roots

def find_root_vertex(root):
    # any vertex in component
    for i in range(n):
        if find(i) == root:
            return i
    return 0

# pick components by size and centroid filters, more robust than vertex scan
def comp_center(root):
    xs = []
    for p in me.polygons:
        if find(p.vertices[0]) == root:
            for vi in p.vertices:
                xs.append((mw @ me.vertices[vi].co))
            break
    # scan all vertices of root properly
    pts = [mw @ me.vertices[i].co for i in range(n) if find(i) == root]
    if not pts: return (0,0,0)
    return (sum(p.x for p in pts)/len(pts), sum(p.y for p in pts)/len(pts), sum(p.z for p in pts)/len(pts))

# Direct selection by bbox to avoid costly scans: root of first poly at known bbox
def roots_by_size(size):
    return by_size.get(size, [])

# color table (linear-ish vivid)
COL = {
    'red': (0.8, 0.02, 0.02, 1),       # 58-face pair
    'blue': (0.02, 0.1, 0.8, 1),       # 52-face pair
    'green': (0.02, 0.6, 0.05, 1),     # 98-face pair
    'yellow': (0.9, 0.7, 0.02, 1),     # 123-face pair
    'magenta': (0.8, 0.02, 0.6, 1),    # 44-face centre buckle
    'grey': (0.22, 0.22, 0.23, 1),
}

assign = {}
# classify by face count, using centroid x for pairs is unnecessary: same colour both sides
for size, color in ((58,'red'), (52,'blue'), (98,'green'), (123,'yellow'), (44,'magenta')):
    for r in roots_by_size(size):
        assign[r] = color

# duplicate mesh with per-loop vertex colours
dup = src.copy()
dup.data = src.data.copy()
dup.name = "ChestPalette"
bpy.context.collection.objects.link(dup)
dup.matrix_world = src.matrix_world.copy()
src.hide_render = True
src.hide_viewport = True

mesh = dup.data
# remove all existing color attributes
for a in list(mesh.color_attributes):
    mesh.color_attributes.remove(a)
attr = mesh.color_attributes.new(name="Col", type='BYTE_COLOR', domain='CORNER')
cols = attr.data
for p in mesh.polygons:
    root = find(p.vertices[0])
    color = COL[assign.get(root, 'grey')]
    for li in p.loop_indices:
        cols[li].color = color

# viewport display material not needed for VERTEX workbench
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = (0, -70, 58.8)
cam.rotation_euler = (math.radians(90), 0, 0)
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 42
cam_data.clip_start = 1
cam_data.clip_end = 200
bpy.context.scene.camera = cam

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'VERTEX'
sc.display.shading.show_cavity = True
sc.display.shading.cavity_type = 'BOTH'
sc.display.shading.curvature_ridge_factor = 1.2
sc.display.shading.curvature_valley_factor = 1.2
sc.display.render_aa = '8'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = 1200
sc.render.resolution_y = 1200
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.world.color = (0.03, 0.03, 0.035)

import os
out = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/shots/bayprobe"
os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "palette.png")
bpy.ops.render.render(write_still=True)
print("WROTE", sc.render.filepath)
print("group counts", {k: len(v) for k, v in groups.items()})
