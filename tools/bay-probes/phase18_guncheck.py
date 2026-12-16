"""Compare launcher barrel angle at BayOpen end, pre18 vs post18.
Uses a point on the barrel front/rear (excluding cables) and reports the
delta so we can confirm the authored +30 deg. Read-only.
"""
import bpy, math
from mathutils import Vector

def measure(path, tag):
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    arm = bpy.data.objects["Striker_Eureka"]
    arm.animation_data.action = bpy.data.actions["BayOpen"]
    sc.frame_set(75)
    bpy.context.view_layer.update()
    print(f"--- {tag} ---")
    for idx in range(6):
        bn = f"Bay_Gun{idx:02d}"
        pts = []
        names = []
        for ob in bpy.data.objects:
            if ob.type != 'MESH' or ob.parent != arm or ob.parent_type != 'BONE' or ob.parent_bone != bn:
                continue
            if 'Cable' in ob.name or 'Loom' in ob.name:
                continue
            names.append(ob.name)
            mw = ob.matrix_world
            for v in ob.data.vertices:
                pts.append(mw @ v.co)
        if not pts:
            print(f"gun{idx:02d} no barrel verts")
            continue
        front = min(pts, key=lambda w: w.y)
        rear = max(pts, key=lambda w: w.y)
        d = front - rear
        pitch = math.degrees(math.atan2(d.z, -d.y))
        pb = arm.pose.bones[bn]
        head = arm.matrix_world @ pb.head
        print(f"gun{idx:02d} meshes={len(names)} front=({front.x:.2f},{front.y:.2f},{front.z:.2f}) "
              f"rear=({rear.x:.2f},{rear.y:.2f},{rear.z:.2f}) barrel_pitch={pitch:+.2f} "
              f"head=({head.x:.2f},{head.y:.2f},{head.z:.2f})")

measure("C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay-pre18.blend", "PRE18 (old end)")
measure("C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend", "POST18 (new end)")
print("DONE")
