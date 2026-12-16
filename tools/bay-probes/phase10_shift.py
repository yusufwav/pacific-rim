"""Phase 10: shift outer gun columns inboard (+-4.8 -> +-3.4) so the popped
right/left launchers clear the chest top/yoke. Moves the Bay_Gun bone rest
positions (head+tail); barrel meshes and per-gun cables are parented to
those bones and follow. Animation location conversions are rotation-only,
so existing BayOpen/BayClose keys remain valid.
Run:
  blender --background --factory-startup --python tools/bay-probes/phase10_shift.py
Saves tools/striker-bay.blend.
"""
import bpy
BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
SHIFT = {0: +1.4, 2: -1.4, 3: +1.4, 5: -1.4}   # gun idx -> x delta (centre guns unchanged)

bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
sc.frame_set(1)
bpy.context.view_layer.update()
arm = bpy.data.objects["Striker_Eureka"]
arm.animation_data.action = bpy.data.actions["Idle"]
bpy.context.view_layer.update()

def bbox_centre_x(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return (min(p.x for p in pts) + max(p.x for p in pts)) / 2

before = {}
for idx in SHIFT:
    ri, ci = divmod(idx, 3)
    before[idx] = bbox_centre_x(bpy.data.objects[f"Bay_Barrel_{ri}_{ci}"])
    print(f"SHIFT gun{idx:02d} barrel centre x before {before[idx]:.2f}")

bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
for idx, dx in SHIFT.items():
    eb = arm.data.edit_bones[f"Bay_Gun{idx:02d}"]
    eb.head.x += dx; eb.tail.x += dx
    print(f"SHIFT bone Bay_Gun{idx:02d} head x now {eb.head.x:.2f}")
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

for idx, dx in SHIFT.items():
    ri, ci = divmod(idx, 3)
    cx = bbox_centre_x(bpy.data.objects[f"Bay_Barrel_{ri}_{ci}"])
    got = cx - before[idx]
    print(f"SHIFT gun{idx:02d} barrel centre x after {cx:.2f} (moved {got:+.2f}, expected {dx:+.2f})")
    assert abs(got - dx) < 0.05, "barrel did not follow bone shift as expected"

bpy.ops.wm.save_as_mainfile(filepath=BAY)
print("SAVED", BAY)
