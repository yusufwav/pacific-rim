import bpy, json, os, sys

info = {}
info["file"] = bpy.data.filepath
info["unit_scale"] = bpy.context.scene.unit_settings.scale_length

objs = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        me = o.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        mats = [ms.material.name if ms.material else None for ms in o.material_slots]
        mods = [(m.name, m.type) for m in o.modifiers]
        d = {
            "name": o.name,
            "type": o.type,
            "tris": tris,
            "verts": len(me.vertices),
            "mats": mats,
            "loc": [round(v, 3) for v in o.location],
            "dims": [round(v, 3) for v in o.dimensions],
            "world_loc": [round(v, 3) for v in o.matrix_world.translation],
            "parent": o.parent.name if o.parent else None,
            "mods": mods,
            "uv": [l.name for l in me.uv_layers],
            "hide": o.hide_viewport,
        }
        objs.append(d)
info["meshes"] = objs

arm = [o for o in bpy.data.objects if o.type == 'ARMATURE']
info["armatures"] = [{"name": a.name, "bones": len(a.data.bones)} for a in arm]

acts = []
for a in bpy.data.actions:
    fr = a.frame_range
    acts.append({"name": a.name, "range": [fr[0], fr[1]], "fcurves": len(a.fcurves)})
info["actions"] = acts

mats = []
for m in bpy.data.materials:
    entry = {"name": m.name, "users": m.users, "nodes": []}
    if m.use_nodes:
        for n in m.node_tree.nodes:
            nd = {"type": n.type, "name": n.name}
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
                nd["image"] = img.name
                nd["size"] = list(img.size)
                nd["packed"] = bool(img.packed_file)
                nd["colorspace"] = img.colorspace_settings.name
            if n.type == 'BSDF_PRINCIPLED':
                vals = {}
                for k in ("Base Color", "Metallic", "Roughness", "Emission Color", "Emission Strength", "Alpha"):
                    if k in n.inputs:
                        inp = n.inputs[k]
                        try:
                            vals[k] = list(inp.default_value) if hasattr(inp.default_value, '__len__') else round(inp.default_value, 3)
                        except Exception:
                            pass
                nd["principled"] = vals
            entry["nodes"].append(nd)
    mats.append(entry)
info["materials"] = mats

info["images"] = [{"name": i.name, "size": list(i.size), "packed": bool(i.packed_file),
                   "colorspace": i.colorspace_settings.name, "filepath": i.filepath}
                  for i in bpy.data.images if i.size[0] > 0]

lights = []
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        lights.append({"name": o.name, "type": o.data.type, "energy": o.data.energy,
                       "color": list(o.data.color), "loc": [round(v, 2) for v in o.matrix_world.translation]})
info["lights"] = lights

info["world"] = None
w = bpy.context.scene.world
if w and w.use_nodes:
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND':
            info["world"] = {"color": list(n.inputs[0].default_value), "strength": n.inputs[1].default_value}

# bounding box of all meshes in world space
from mathutils import Vector
mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        mn = Vector((min(mn[i], p[i]) for i in range(3)))
        mx = Vector((max(mx[i], p[i]) for i in range(3)))
info["bbox"] = {"min": [round(v, 2) for v in mn], "max": [round(v, 2) for v in mx]}

# object hierarchy roots
info["collections"] = [c.name for c in bpy.data.collections]

out = sys.argv[-1]
with open(out, "w", encoding="utf-8") as f:
    json.dump(info, f, indent=1)
print("WROTE", out)
