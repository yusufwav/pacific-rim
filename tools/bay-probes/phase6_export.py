"""Phase 6 export: bay blend -> staging GLB (never saves the blend).

Export-session prep (in memory only):
- Bake Spine1/Spine2 evaluated meshes (SurfaceDeform applied at frame 1)
  and remove their modifiers, so the foil deform target can be deleted
  without changing the exported static Spine geometry.
- Delete Chest_PRECUT_BACKUP and the original ChestFoillerMesh (the visible
  Bay_FoilCut copy remains). Backup is hide_viewport but the exporter still
  includes it, so it must go.
- In-memory 2K texture downscale, identical to build_idle.py.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase6_export.py
Output: tools/striker-bay-test.glb (staging; ship copy happens after verify)
"""
import bpy, os, sys
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay-test.glb"
if '--' in sys.argv:
    OUT = sys.argv[sys.argv.index('--')+1]

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()

# ---- bake Spine1/Spine2 (SurfaceDeform evaluated at frame 1) ----
dg = bpy.context.evaluated_depsgraph_get()
for nm in ("Spine1", "Spine2"):
    o = bpy.data.objects[nm]
    ev = o.evaluated_get(dg)
    baked = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    mats = [m for m in o.data.materials]
    o.data = baked
    o.data.materials.clear()
    for m in mats: o.data.materials.append(m)
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    print(f"EXPORT spine baked {nm}: verts={len(baked.vertices)} polys={len(baked.polygons)} mods cleared")

# ---- delete backup + original foil ----
for nm in ("Chest_PRECUT_BACKUP", "ChestFoillerMesh"):
    o = bpy.data.objects.get(nm)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)
        print("EXPORT removed", nm)
assert bpy.data.objects.get("Bay_FoilCut") is not None
bpy.context.view_layer.update()

# ---- texture budget (same as build_idle.py) ----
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

bpy.ops.export_scene.gltf(
    filepath=OUT,
    export_format='GLB',
    export_apply=True,
    export_yup=True,
    export_materials='EXPORT',
    export_image_format='WEBP',
    export_image_quality=88,
    export_texture_dir='',
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_force_sampling=True,
    export_frame_range=True,
    export_anim_single_armature=True,
    export_anim_slide_to_zero=True,
    export_rest_position_armature=True,
    export_optimize_animation_size=True,
    export_skins=True,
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
print("WROTE", OUT, os.path.getsize(OUT))
print("EXPORT actions:", [a.name for a in bpy.data.actions])
