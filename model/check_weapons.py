"""Weapons in motion: blender -b model/knight.blend --python model/check_weapons.py
For each weapon and the moves it is meant for: share of the weapon inside the body, armour or floor, worst frame; and how well the edge leads in the fast part of a swing (1 = perfectly)."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, bpy.path.abspath("//")); import rig
s = bpy.context.scene; arm = bpy.data.objects["skeleton"]; P = arm.pose.bones; OWN = ["Shield guard", "Bash", "Charge"]; BASE = ["Idle", "Walk", "Run", "Crouch", "Roll", "Punch", "Dance", "Guard", "Strike", "Combo", "Heavy", "Lunge", "Block", "Chop"]; COVER = OWN + [f"{n} shield" for n in BASE]; ONE = BASE + COVER; TWO = ["Halberd guard", "Halberd walk", "Thrust", "Cleave"]
SETS = {"weapon_sword": ONE, "weapon_axe": ONE, "weapon_mace": ONE, "shield": COVER, "weapon_halberd": TWO}; SOLID = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and o.name.split("_")[0] not in ("weapon", "shield", "belt")]
want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ONE + TWO
for clip in want:
    a = bpy.data.actions[clip]; rig.use(arm, a); f0, f1 = map(int, a.frame_range); res = {}; tips = {}
    for f in range(f0, f1 + 1):
        s.frame_set(f); m = P["weapon_r"].matrix.copy(); tips[f] = (m @ Vector((0, .42, 0)), m.col[2].to_3d())
        if (f - f0) % 2: continue
        dg = bpy.context.evaluated_depsgraph_get(); T = []
        for o in SOLID:
            e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", v); 
            if o.name == "body": BV = v.reshape(-1, 3); BP = [p.vertices[:] for p in o.data.polygons]
            if o.name == "boots": continue
            T.append((o.name, BVHTree.FromPolygons(v.reshape(-1, 3), [p.vertices[:] for p in o.data.polygons])))
        for w, clips in SETS.items():
            if clip not in clips: continue
            o = bpy.data.objects[w].evaluated_get(dg); tris = [p.vertices[:] for p in o.data.polygons]; b = BVHTree.FromPolygons([v.co for v in o.data.vertices], tris); hit = {}; low = min(v.co.z for v in o.data.vertices)
            for n, t in T:
                if "gauntlet" in n and (w != "shield" or n.endswith("_l")): continue
                ov = b.overlap(t)
                if n == "body": ov = [q for q in ov if min((Vector(BV[BP[q[1]][0]]) - P[f"weapon_{k}"].matrix.translation).length for k in "rl") > .13]
                if ov: hit[n] = len(ov)
            if w == "shield":
                for k in ("weapon_sword", "weapon_axe", "weapon_mace"): e = bpy.data.objects[k].evaluated_get(dg); ov = b.overlap(BVHTree.FromPolygons([v.co for v in e.data.vertices], [p.vertices[:] for p in e.data.polygons])); hit.update({k: len(ov)} if ov else {})
            r = res.setdefault(w, {"low": (9, 0)}); r["low"] = min(r["low"], (round(low, 2), f))
            for n, c in hit.items(): k = r.get(n, (0, 0, 0)); r[n] = (k[0] + 1, *max(k[1:], (c, f)))
    sp = sorted(((tips[f + 1][0] - tips[f][0]).length, f) for f in range(f0, f1))[::-1][:4]; lead = [round((tips[f + 1][0] - tips[f][0]).normalized().dot(tips[f][1]), 2) for _, f in sp]
    print("W", clip, "speed m/s", round(sp[0][0] * 30, 1), "edge leads", lead, "at", [f for _, f in sp])
    print("W     edge while fast:", [(f, round((tips[f + 1][0] - tips[f][0]).length * 30), round((tips[f + 1][0] - tips[f][0]).normalized().dot(tips[f][1]), 1)) for f in range(f0, f1) if (tips[f + 1][0] - tips[f][0]).length * 30 > 9])
    for w, r in res.items(): print("W    ", w, "lowest", r.pop("low"), {k: v for k, v in sorted(r.items(), key=lambda x: -x[1][1])[:5]})
