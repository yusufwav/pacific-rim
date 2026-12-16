"""Phase 17 inspect: rig hierarchy, IK/FK switches, constraints, evaluated
world positions for hips/spine/legs under Idle and BayOpen. Read-only."""
import bpy

BAY = "C:/Users/Yusuf/orca/projects/Pacific Rim/tools/striker-bay.blend"
bpy.ops.wm.open_mainfile(filepath=BAY)
sc = bpy.context.scene
print("FPS", sc.render.fps, sc.render.fps_base, "frame_current", sc.frame_current)
arm = bpy.data.objects["Striker_Eureka"]
print("ARMATURE scale", tuple(arm.scale), "objects:", [o.name for o in bpy.data.objects])
for a in bpy.data.actions:
    print(f"ACTION {a.name} range={a.frame_range[0]:.0f}..{a.frame_range[1]:.0f} fcurves={len(a.fcurves)}")
print("active:", arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None)

INTEREST = ["root", "hips", "torso", "chest", "spine_fk", "spine_fk.001", "spine_fk.002",
            "spine_fk.003", "spine_fk.004", "spine_fk.005", "spine_fk.006",
            "neck", "head", "DEF-pelvis.L", "DEF-pelvis.R", "DEF-spine", "DEF-spine003",
            "thigh_fk.L", "shin_fk.L", "foot_fk.L", "toe.L",
            "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L",
            "ORG-thigh.L", "ORG-shin.L", "ORG-foot.L",
            "upper_arm_fk.L", "hand_fk.L"]
print("\n--- hierarchy / props ---")
for nm in INTEREST:
    if nm not in arm.data.bones:
        print(nm, "MISSING"); continue
    b = arm.data.bones[nm]
    pb = arm.pose.bones[nm]
    props = {k: pb[k] for k in pb.keys() if k != '_RNA_UI'}
    print(f"{nm:18s} parent={b.parent.name if b.parent else '-':18s} head={tuple(round(v,2) for v in b.head_local)} props={props}")

print("\n--- constraints ---")
for nm in ("DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "ORG-thigh.L", "ORG-shin.L",
           "ORG-foot.L", "DEF-upper_arm.L", "DEF-hand.L", "DEF-spine003", "thigh_fk.L"):
    if nm not in arm.pose.bones:
        print(nm, "MISSING"); continue
    pb = arm.pose.bones[nm]
    cs = []
    for c in pb.constraints:
        tgt = getattr(c, 'target', None)
        sub = getattr(c, 'subtarget', '') or ''
        cs.append(f"{c.type}({tgt.name if tgt else ''}{'.'+sub if sub else ''})")
    print(f"{nm:18s} {'; '.join(cs) or '(none)'}")

def world_pos(pb):
    return arm.matrix_world @ pb.head

def dump(tag):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)
    out = []
    for nm in ("hips", "DEF-pelvis.L", "DEF-thigh.L", "DEF-shin.L", "DEF-foot.L",
               "DEF-toe.L", "chest", "DEF-spine003", "head"):
        if nm in ev.pose.bones:
            p = world_pos(ev.pose.bones[nm])
            out.append(f"{nm}=({p.x:.2f},{p.y:.2f},{p.z:.2f})")
    print(tag, " ".join(out))

print("\n--- evaluated positions (Blender world: Z up) ---")
sc.frame_set(1)
dump("idle f1   :")
for act_name, fr in (("BayOpen", 75), ("BayClose", 86), ("Idle", 300)):
    act = bpy.data.actions.get(act_name)
    if not act:
        continue
    arm.animation_data.action = act
    sc.frame_set(fr)
    dump(f"{act_name} f{fr}:")
arm.animation_data.action = bpy.data.actions.get("Idle")
sc.frame_set(1)

# leg segment lengths (rest)
def hl(nm):
    return arm.data.bones[nm].head_local
for a, b in (("DEF-thigh.L", "DEF-shin.L"), ("DEF-shin.L", "DEF-foot.L"), ("DEF-foot.L", "DEF-toe.L")):
    print(f"LEN {a}->{b} = {(hl(a)-hl(b)).length:.3f}")
print("rest spine003->head:", (hl("DEF-spine003") - hl("head")).length)
# existing BayOpen fcurves on body bones?
print("\n--- BayOpen/BayClose fcurves on body bones ---")
for act_name in ("BayOpen", "BayClose"):
    act = bpy.data.actions.get(act_name)
    if not act:
        continue
    names = sorted({fc.data_path.split('"')[1] for fc in act.fcurves if '"' in fc.data_path})
    body = [n for n in names if any(k in n for k in ("thigh", "shin", "foot", "hips", "root", "spine", "neck", "torso", "chest", "pelvis", "toe"))]
    print(act_name, "body bones keyed:", body or "(none)")
print("INSPECT DONE")
