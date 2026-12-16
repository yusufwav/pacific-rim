"""Prepare the Striker Eureka .blend for the web.

Outputs:
  public/assets/striker.glb        solid, textured, draco-compressed
  public/assets/striker-wire.glb   decimated, material-less wireframe LOD
  public/assets/striker-meta.json  component grouping / pivots / lights
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_DIR = argv[0]

# ---------- clean scene ----------
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')

keep = []
for o in list(bpy.data.objects):
    if o.type == 'MESH' and not o.name.startswith('WGT-') and len(o.data.polygons) > 0:
        keep.append(o)
    else:
        bpy.data.objects.remove(o, do_unlink=True)

# apply pose + modifiers
for o in keep:
    o.hide_set(False)
    o.hide_viewport = False
bpy.ops.object.select_all(action='DESELECT')
for o in keep:
    o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
bpy.ops.object.convert(target='MESH')
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')

# pivot at geometry center, rotation/scale baked
bpy.ops.object.select_all(action='DESELECT')
for o in keep:
    o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# make sure nothing is left but the meshes
bpy.ops.object.select_all(action='DESELECT')
for o in keep:
    o.select_set(True)

# ---------- gather metadata in blender space (z-up) ----------
meta = {"parts": [], "units": "metres", "height": None}
for o in keep:
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p[i] for p in bb) for i in range(3)))
    mx = Vector((max(p[i] for p in bb) for i in range(3)))
    center = (mn + mx) * 0.5
    meta["parts"].append({
        "name": o.name,
        "center": [round(v, 3) for v in center],
        "size": [round(v, 3) for v in (mx - mn)],
        "loc": [round(v, 3) for v in o.location],
        "mats": [s.material.name if s.material else None for s in o.material_slots],
        "tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
    })
allmn = Vector((min(p["center"][i] - p["size"][i] / 2 for p in meta["parts"]) for i in range(3)))
allmx = Vector((max(p["center"][i] + p["size"][i] / 2 for p in meta["parts"]) for i in range(3)))
meta["bounds"] = {"min": [round(v, 3) for v in allmn], "max": [round(v, 3) for v in allmx]}
meta["height"] = round(allmx[2] - allmn[2], 2)

# ---------- texture budget ----------
TARGET = {
    "Striker 01_Body_BaseColor.png": (2048, 2048),
    "Striker 01_Body_Normal.png": (2048, 2048),
    "Striker 01_Body_OcclusionRoughnessMetallic.png": (1024, 1024),
    "Striker 01_Internals_BaseColor.png": (2048, 2048),
    "Striker 01_Internals_Normal.png": (2048, 2048),
    "Striker 01_Internals_OcclusionRoughnessMetallic.png": (1024, 1024),
    "Striker 01_Limbs_BaseColor.png": (2048, 2048),
    "Striker 01_Limbs_Normal.png": (2048, 2048),
    "Striker 01_Limbs_OcclusionRoughnessMetallic.png": (1024, 1024),
}
for img in bpy.data.images:
    if img.size[0] == 0:
        continue
    tw, th = TARGET.get(img.name, (2048, 2048))
    if img.size[0] != tw or img.size[1] != th:
        img.scale(tw, th)
        print("scaled", img.name, "->", tw)

# ---------- export solid ----------
solid = os.path.join(OUT_DIR, "striker.glb")
bpy.ops.export_scene.gltf(
    filepath=solid,
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_materials='EXPORT',
    export_image_format='WEBP',
    export_image_quality=88,
    export_texture_dir='',
    export_animations=False,
    export_skins=False,
    export_morph=False,
    export_lights=False,
    export_cameras=False,
    export_extras=True,
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14,
    export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,
)
print("wrote", solid, os.path.getsize(solid))

# ---------- wire LOD ----------
for o in keep:
    o.select_set(False)
    m = o.modifiers.new("dec", 'DECIMATE')
    m.ratio = 0.07
    m.use_collapse_triangulate = True
wire_objs = list(keep)
bpy.ops.object.select_all(action='DESELECT')
for o in wire_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = wire_objs[0]
bpy.ops.object.convert(target='MESH')

# strip materials
for o in wire_objs:
    o.data.materials.clear()

wire = os.path.join(OUT_DIR, "striker-wire.glb")
bpy.ops.export_scene.gltf(
    filepath=wire,
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_materials='NONE',
    export_animations=False,
    export_skins=False,
    export_morph=False,
    export_lights=False,
    export_cameras=False,
    export_texture_dir='',
    export_draco_mesh_compression_enable=True,
    export_draco_mesh_compression_level=6,
    export_draco_position_quantization=14,
    export_draco_normal_quantization=10,
    export_draco_texcoord_quantization=12,
)
print("wrote", wire, os.path.getsize(wire))

with open(os.path.join(OUT_DIR, "striker-meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=1)
print("height", meta["height"], "bounds", meta["bounds"])
