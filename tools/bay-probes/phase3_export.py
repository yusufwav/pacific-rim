"""Phase 3 test export: bay blend -> staging GLB (settings mirror build_idle.py).
Verifies exporter handling of Bay bones/door hierarchy. NOT shipped.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase3_export.py
"""
import bpy, os
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
OUT = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay-test.glb"
bpy.ops.wm.open_mainfile(filepath=BAY)
bpy.context.scene.frame_set(1)
# texture budget: same in-memory downscale as build_idle.py (blend stays 4K)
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
