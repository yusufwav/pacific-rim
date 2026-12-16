import bpy, os

out = []
out.append(f"file: {bpy.data.filepath}")
out.append(f"fps: {bpy.context.scene.render.fps}")
out.append(f"frame: {bpy.context.scene.frame_current} range {bpy.context.scene.frame_start}-{bpy.context.scene.frame_end}")
out.append(f"actions: {[(a.name, tuple(a.frame_range)) for a in bpy.data.actions]}")
out.append(f"objects: {[(o.name, o.type) for o in bpy.data.objects if o.type in ('ARMATURE','MESH')][:80]}")

for ob in bpy.data.objects:
    if ob.type != 'ARMATURE':
        continue
    out.append(f"ARMATURE {ob.name} bones={len(ob.data.bones)}")
    keywords = ('spine', 'chest', 'neck', 'head', 'pelvis', 'hip', 'root', 'shoulder',
                'arm', 'elbow', 'wrist', 'thigh', 'shin', 'knee', 'upper', 'lower', 'torso')
    skip = ('finger', 'thumb', 'toe')
    for b in ob.data.bones:
        lb = b.name.lower()
        if any(k in lb for k in skip):
            continue
        if any(k in lb for k in keywords):
            pb = ob.pose.bones.get(b.name)
            rot = None
            if pb:
                q = pb.rotation_quaternion
                rot = [round(v, 3) for v in q]
            m = b.matrix_local
            axes = [[round(m[r][c], 2) for r in range(3)] for c in range(3)]
            out.append(
                f"BONE {b.name!r} parent={b.parent.name if b.parent else None!r} "
                f"head_local={[round(v,2) for v in b.head_local]} axesXYZ={axes} "
                f"mode={pb.rotation_mode if pb else None} pose_quat={rot} "
                f"pose_loc={[round(v,3) for v in pb.location] if pb else None}"
            )
    # constraints on key bones?
    out.append("CONSTRAINTS:")
    for pb in ob.pose.bones:
        if pb.constraints:
            out.append(f"  {pb.name}: {[(c.type, c.name) for c in pb.constraints]}")

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rig_dump.txt')
with open(path, 'w') as f:
    f.write("\n".join(out))
print("\n".join(out))
print("WROTE", path)
