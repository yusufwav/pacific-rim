"""Diagnose why the 30 deg gun key only produced ~14 deg of barrel pitch.
Read-only.
"""
import bpy, math
from mathutils import Vector

def probe(path, tag):
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    arm = bpy.data.objects["Striker_Eureka"]
    arm.animation_data.action = bpy.data.actions["BayOpen"]
    sc.frame_set(75)
    bpy.context.view_layer.update()
    print(f"--- {tag} ---")
    for idx in (0, 3):
        pb = arm.pose.bones[f"Bay_Gun{idx:02d}"]
        q = pb.rotation_quaternion
        ang = math.degrees(2 * math.acos(max(-1, min(1, abs(q.w)))))
        R = pb.matrix.to_3x3().normalized()
        yworld = R @ Vector((0, 1, 0))
        zworld = R @ Vector((0, 0, 1))
        xworld = R @ Vector((1, 0, 0))
        print(f"gun{idx:02d} quat=({q.w:+.4f},{q.x:+.4f},{q.y:+.4f},{q.z:+.4f}) angle={ang:.2f}")
        print(f"  world axes X=({xworld.x:+.3f},{xworld.y:+.3f},{xworld.z:+.3f}) "
              f"Y=({yworld.x:+.3f},{yworld.y:+.3f},{yworld.z:+.3f}) "
              f"Z=({zworld.x:+.3f},{zworld.y:+.3f},{zworld.z:+.3f})")
        print(f"  constraints={[(c.type, c.name, c.influence) for c in pb.constraints]}")
        # parent world rotation
        pp = pb.parent
        if pp:
            pq = pp.matrix.to_quaternion()
            print(f"  parent={pp.name} quat=({pq.w:+.4f},{pq.x:+.4f},{pq.y:+.4f},{pq.z:+.4f})")

probe("C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay-pre18.blend", "PRE18")
probe("C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend", "POST18")
print("DONE")
