import bpy, bmesh
from collections import defaultdict
import math

path = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-idle.blend"
bpy.ops.wm.open_mainfile(filepath=path)
obj = bpy.data.objects.get("Chest")
print("CHEST", obj, "verts", len(obj.data.vertices), "polys", len(obj.data.polygons))
mw = obj.matrix_world
print("matrix_world", [list(r) for r in mw])

me = obj.data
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
    a, b = e.vertices
    union(a, b)

comps = defaultdict(list)
for i in range(n):
    comps[find(i)].append(i)

mat_names = [m.name if m else "None" for m in me.materials]
print("materials", mat_names)

# face counts and material distribution per component
face_count = defaultdict(int)
face_mats = defaultdict(set)
poly_comp = {}
for p in me.polygons:
    r = find(p.vertices[0])
    poly_comp[p.index] = r
    face_count[r] += 1
    face_mats[r].add(p.material_index)

rows = []
for root, verts in comps.items():
    if face_count[root] == 0:
        continue
    xs = []; ys = []; zs = []
    for vi in verts:
        co = mw @ me.vertices[vi].co
        xs.append(co.x); ys.append(co.y); zs.append(co.z)
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    # surface area from world-space polys
    area = 0.0
    for pi in range(len(me.polygons)):
        pass
    rows.append({
        "root": root, "nv": len(verts), "nf": face_count[root],
        "min": (minx, miny, minz), "max": (maxx, maxy, maxz),
        "c": ((minx+maxx)/2, (miny+maxy)/2, (minz+maxz)/2),
        "mats": sorted(face_mats[root]),
    })

print("components", len(rows))
# overall bounds
allv = [mw @ v.co for v in me.vertices]
print("bounds min", min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv))
print("bounds max", max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv))

# candidates: front-facing upper chest region
cand = [r for r in rows if r["min"][1] < -6.0 and r["max"][2] > 50.0 and r["nf"] >= 20]
cand.sort(key=lambda r: -r["nf"])
print("\n-- front upper components (nf>=20, miny<-6, maxz>50):", len(cand))
for r in cand[:45]:
    print("nf=%5d nv=%5d mats=%s bbox=(%.2f..%.2f, %.2f..%.2f, %.2f..%.2f) c=(%.2f, %.2f, %.2f)" % (
        r["nf"], r["nv"], ",".join(mat_names[m] for m in r["mats"]),
        r["min"][0], r["max"][0], r["min"][1], r["max"][1], r["min"][2], r["max"][2],
        r["c"][0], r["c"][1], r["c"][2]))

# quadrants: which big components sit in the aperture footprint
print("\n-- components overlapping aperture box x[-9,9], y[-12,-5], z[55,65] (nf>=10)")
box = [r for r in rows if r["nf"] >= 10 and r["max"][0] > -9 and r["min"][0] < 9 and r["min"][1] < -5 and r["max"][1] > -12 and r["max"][2] > 55 and r["min"][2] < 65]
box.sort(key=lambda r: -r["nf"])
for r in box[:40]:
    print("nf=%5d bbox=(%.2f..%.2f, %.2f..%.2f, %.2f..%.2f) c=(%.2f, %.2f, %.2f)" % (
        r["nf"], r["min"][0], r["max"][0], r["min"][1], r["max"][1], r["min"][2], r["max"][2],
        r["c"][0], r["c"][1], r["c"][2]))
