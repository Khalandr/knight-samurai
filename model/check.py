"""Does anything stick out? Every frame of every clip: blender -b model/knight.blend --python model/check.py -- [clip...]
1. cloth over plate: from each outer plate point look outward up to 25 mm; cloth there, with no plate in between, is poke-through.
2. plate through plate: how many triangles of two different plate pieces cut each other, worst frame."""
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, bpy.path.abspath("//")); import rig
s = bpy.context.scene; arm = bpy.data.objects["skeleton"]; want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
plates = [o for o in bpy.data.objects if o.name.startswith("plate_") or o.name == "helmet"]; cloth = [bpy.data.objects[n] for n in ("jacket", "mail", "body", "trousers", "boots", "hood")]


def islands(o):                                 # the separate plates inside one piece, only the steel ones
    me = o.data; par = list(range(len(me.vertices)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for e in me.edges: a, b = find(e.vertices[0]), find(e.vertices[1]); par[a] = b
    out = {}
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith("steel"): out.setdefault(find(p.vertices[0]), []).append(p)
    big = [f for f in out.values() if len(f) > 150]; r = []
    for f in big:
        c = {}
        for p in f:
            for v in p.vertices:
                for g in me.vertices[v].groups: c[g.group] = c.get(g.group, 0) + 1
        r.append((o.vertex_groups[max(c, key=c.get)].name, [p.vertices[:] for p in f]))
    return r


ISL = {o.name: islands(o) for o in plates}; print("NOTE plates", sum(len(v) for v in ISL.values()), [(k, [n for n, _ in v]) for k, v in ISL.items() if "gaunt" not in k])
vis = {}; WORN = {c.name for c in cloth} | {o.name for o in plates}
for o in cloth:                                  # only what is visible with everything worn
    ms = [m.name for m in o.data.materials]; vis[o.name] = [p.vertices[:] for p in o.data.polygons if not set(ms[p.material_index].split("__")[1:]) & WORN]
tot = {}
for a in bpy.data.actions:
    if want and a.name not in want: continue
    rig.use(arm, a); f0, f1 = map(int, a.frame_range); poke = {}; cut = {}; frames = 0
    for f in range(f0, f1 + 1, 1 if f1 - f0 < 60 else 2):
        s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); frames += 1; co = {}
        for o in plates + cloth:
            e = o.evaluated_get(dg); v = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get("co", v); co[o.name] = v.reshape(-1, 3)
        P = []; tri = []; base = 0; trees = []
        for o in plates:
            for n, fs in ISL[o.name]: trees.append((o.name, n, BVHTree.FromPolygons(co[o.name], fs), fs))
        allp = [t[2] for t in trees]; bb = [(lambda q: (q.min(0), q.max(0)))(co[t[0]][np.unique(np.concatenate([np.array(x) for x in t[3][::7]]))]) for t in trees]; near = lambda i, j: (bb[i][0] < bb[j][1] + .005).all() and (bb[j][0] < bb[i][1] + .005).all()
        for c in cloth:
            b = BVHTree.FromPolygons(co[c.name], vis[c.name])
            if not vis[c.name]: continue
            for on, n, t, fs in trees:
                if ("gaunt" in on and c.name == "body") or ("shoe" in on and c.name != "boots"): continue
                V = co[on]; step = max(1, len(fs) // 220); bad = 0; cnt = 0
                for q in fs[::step]:
                    p = [Vector(V[i]) for i in q]; nn = (p[1] - p[0]).cross(p[2] - p[0])
                    if nn.length < 1e-12: continue
                    nn.normalize(); m = sum(p, Vector()) / len(p); cnt += 1
                    h = b.ray_cast(m + nn * .0004, nn, .025)
                    if h[0] is None or h[1].dot(nn) < .0: continue           # cloth facing out, above this plate
                    if any(x.ray_cast(m + nn * .0025, nn, .06)[0] for x in allp): continue   # covered, or this is the inside face
                    bad += 1
                if bad: k = (on[6:], n, c.name); w = poke.get(k, (0, 0, 0)); poke[k] = (w[0] + 1, *(max((w[1], w[2]), (round(100 * bad / cnt, 1), f))))
        for i in range(len(trees)):
            for j in range(i + 1, len(trees)):
                if trees[i][1] == trees[j][1] or (trees[i][0] == trees[j][0] and "gauntlet" in trees[i][0]): continue
                if not near(i, j): continue
                h = len(trees[i][2].overlap(trees[j][2]))
                if h: k = (trees[i][1], trees[j][1]); w = cut.get(k, (0, 0, 0)); cut[k] = (w[0] + 1, *(max((w[1], w[2]), (h, f))))
    print("POKE", a.name, frames, "frames")
    for k, v in sorted(poke.items(), key=lambda x: -x[1][1])[:9]: print("   cloth", k, "frames", v[0], "worst %", v[1], "at", v[2])
    for k, v in sorted(cut.items(), key=lambda x: -x[1][1])[:16]: print("   plates", k, "frames", v[0], "worst", v[1], "at", v[2])
