"""Two-handed halberd moves, made here: the weapon follows a path, both hands are locked to its shaft, feet stay planted.
make(name, base clip, seconds, path) writes a normal clip with plain keys, like the library ones."""
import bpy, numpy as np
from math import *
from mathutils import Vector, Matrix, Quaternion
from bpy_extras import anim_utils
import rig, solid
FPS = 30; ease = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, x)))


def keys(track, t):                             # track: [(time, values)], smooth between keys
    if t <= track[0][0]: return np.array(track[0][1], float)
    for (a, p), (b, q) in zip(track, track[1:]):
        if t <= b: k = ease((t - a) / (b - a)); return np.array(p, float) * (1 - k) + np.array(q, float) * k
    return np.array(track[-1][1], float)


def two_bone(S, T, a, b, pole):
    d = T - S; n = min(d.length, (a + b) * .998); d.normalize(); p = (pole - d * pole.dot(d)).normalized(); c = (a * a + n * n - b * b) / (2 * a * n); return S + d * a * c + p * a * sqrt(max(0, 1 - c * c))


def make(arm, solid_body, name, base, secs, path, body, off=.42, yaw=0, loop=True, follow=False, **grip):
    """path(t) -> right hand place, direction of the shaft, direction of the edge. body(t) -> turn, lean (degrees), shift of the hips. yaw turns the whole stance."""
    sc = bpy.context.scene; pb = arm.pose.bones; R = {b.name: b.matrix_local.copy() for b in arm.data.bones}; Q = lambda m: m.to_quaternion(); Y = Vector((0, 1, 0)); src = bpy.data.actions[base]
    fing = [b.name for b in arm.data.bones if b.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb")]; rig.use(arm, bpy.data.actions["Idle"]); sc.frame_set(0); fist = {f: pb[f].matrix_basis.copy() for f in fing}
    a = src.copy(); a.name = name; a.use_fake_user = True; f0, f1 = src.frame_range; walk = base != "Guard"; secs = secs or (f1 - f0) / FPS; n = round(secs * FPS); loop = loop and name.startswith(("Halberd", "Katana guard")); rig.use(arm, src); poses = []; Z = Matrix.Rotation(radians(yaw), 4, "Z")
    for i in range(n + 1): f = f0 + (i * (f1 - f0) / n if walk else 0); sc.frame_set(int(f), subframe=f % 1); poses.append({b.name: (Z @ b.matrix if b.name not in ("root", "Root") else b.matrix.copy()) for b in pb})
    out = {}; P0 = R["spine_03"].translation; chain = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "Head"] + [f"{b}_{s}" for s in "rl" for b in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot", "ball")] + fing; Ms = []; at = []; dr = []; ed = []
    for i, p in enumerate(poses):
        t = i / n; turn, lean, sx, sy, sz = body(t); M = {}; shift = Matrix.Translation((sx, sy, sz)); M["pelvis"] = shift @ p["pelvis"]; M["spine_01"] = shift @ p["spine_01"]; side = Z.to_3x3() @ Vector((1, 0, 0))
        for k, w, par in (("spine_02", .5, "spine_01"), ("spine_03", 1, "spine_02"), ("neck_01", .6, "spine_03"), ("Head", .25, "neck_01")): loc = M[par] @ (p[par].inverted() @ p[k]).translation; M[k] = Matrix.LocRotScale(loc, Quaternion((0, 0, 1), radians(turn * w)) @ Quaternion(side, radians(lean * w)) @ Q(p[k]), None)
        hd = Q(M["Head"]) @ Q(R["Head"]).inverted(); f = hd @ Vector((0, -1, 0)); look = Vector((f.x, f.y, 0)).rotation_difference(Vector((0, -1, 0))); M["Head"] = Matrix.LocRotScale(M["Head"].translation, Quaternion().slerp(look, .75) @ Q(M["Head"]), None); M["neck_01"] = Matrix.LocRotScale(M["neck_01"].translation, Quaternion().slerp(look, .35) @ Q(M["neck_01"]), None)      # the eyes stay on the enemy
        for s in "rl":
            M[f"clavicle_{s}"] = M["spine_03"] @ p["spine_03"].inverted() @ p[f"clavicle_{s}"]; hip = shift @ p[f"thigh_{s}"].translation; an = p[f"foot_{s}"].translation; la = (R[f"calf_{s}"].translation - R[f"thigh_{s}"].translation).length; lb = (R[f"foot_{s}"].translation - R[f"calf_{s}"].translation).length; kn = p[f"calf_{s}"].translation; K = two_bone(hip, an, la, lb, (kn - (p[f"thigh_{s}"].translation + an) / 2).normalized())
            q = Q(p[f"thigh_{s}"]); q = (q @ Y).rotation_difference(K - hip) @ q; M[f"thigh_{s}"] = Matrix.LocRotScale(hip, q, None); q = Q(p[f"calf_{s}"]); q = (q @ Y).rotation_difference(an - K) @ q; M[f"calf_{s}"] = Matrix.LocRotScale(K, q, None); M[f"foot_{s}"] = p[f"foot_{s}"]; M[f"ball_{s}"] = p[f"ball_{s}"]; M[f"upperarm_{s}"] = M[f"clavicle_{s}"] @ (p[f"clavicle_{s}"].inverted() @ p[f"upperarm_{s}"])
        v, d, e = (Vector(v) for v in path(t)); v = v + (p["pelvis"].translation - R["pelvis"].translation if follow else Vector()); d.normalize(); e = (e - d * e.dot(d)).normalized(); at.append(v + Vector((0, 0, sz))); dr.append(d); ed.append(e); Ms.append(M)
    arr = {k: np.array([np.array(m[k]) for m in Ms]) for k in Ms[0]}; caps = solid_body.solids(arr, [f"{k}_{s}" for k in ("shoulder", "upperarm", "forearm", "hand") for s in "rl"]); S = {s: arr[f"upperarm_{s}"][:, :3, 3] for s in "rl"}
    W, pp, o, res = solid.two_hands(solid_body.R, name, S, np.array(at), np.array(dr), np.array(ed), off, caps, loop, **grip)
    for i, M in enumerate(Ms):
        for s in "rl":
            H, h, e, _, _ = (x[i] for x in res[s]); sh = M[f"upperarm_{s}"].translation; E = Vector(e); h = Vector(h); Hq = Matrix(H).to_quaternion(); c = Q(M[f"clavicle_{s}"]) @ Q(R[f"clavicle_{s}"]).inverted() @ Q(R[f"upperarm_{s}"]); u = (c @ Y).rotation_difference(E - sh) @ c
            l = Hq @ Q(R[f"hand_{s}"]).inverted() @ Q(R[f"lowerarm_{s}"]); l = (l @ Y).rotation_difference(h - E) @ l       # the lower arm carries the twist, the wrist only bends
            M[f"upperarm_{s}"] = Matrix.LocRotScale(sh, u, None); M[f"lowerarm_{s}"] = Matrix.LocRotScale(E, l, None); M[f"hand_{s}"] = Matrix.LocRotScale(h, Hq, None)
        for f in fing: par = arm.data.bones[f].parent.name; M[f] = M[par] @ R[par].inverted() @ R[f] @ fist[f]
        for k in chain: par = arm.data.bones[k].parent.name; A = M.get(par, poses[i][par]); out.setdefault(k, []).append((A @ R[par].inverted() @ R[k]).inverted() @ M[k])
    bag = anim_utils.action_ensure_channelbag_for_slot(a, a.slots[0])
    for fc in list(bag.fcurves): bag.fcurves.remove(fc)
    solid.put(arm, a, 0, out); return a


def halberd(arm, B, loops=()):
    """Side-on stance: left shoulder to the enemy, the shaft across the body, the rear (right) hand drives it, the front one guides."""
    G = ((-.16, .16, 1.04), (.10, -.93, .34), (.1, -.35, -.93)); breathe = lambda t: .006 * sin(2 * pi * t); g = (*G[0], *G[1], *G[2], -6, 2, 0, 0, -.02)
    make(arm, B, "Halberd guard", "Guard", 2.4, lambda t: (np.array(G[0]) + (0, 0, breathe(t)), G[1], G[2]), lambda t: (-6, 2, 0, 0, -.02 + breathe(t) * .7), yaw=-30)
    make(arm, B, "Halberd walk", "Walk", 32 / 30, lambda t: ((-.20, -.28, 1.02), (.50, -.10, .86), (.2, -.95, -.2)), lambda t: (0, 0, 0, 0, 0), .36)
    for n, b in (("Halberd run", "Run"), ("Halberd jump", "Jump"), ("Halberd fall", "Fall"), ("Halberd land", "Land")):      # the same carry over the library legs, following the hips
        make(arm, B, n, b, 0, lambda t: ((-.20, -.28, 1.02), (.50, -.10, .86), (.2, -.95, -.2)), lambda t: (0, 0, 0, 0, 0), .36, loop=n in loops, follow=True)
    run = lambda T: (lambda t: (lambda k: (k[:3], k[3:6], k[6:9]))(keys(T, t)), lambda t: keys(T, t)[9:])
    back = (-.16, .34, 1.10, .06, -.99, .10, .1, -.1, -1, -12, -2, 0, .08, -.04); out = (-.10, -.20, 1.20, .03, -1, .03, .05, -.05, -1, 8, 12, 0, -.16, -.09)
    make(arm, B, "Thrust", "Guard", 1.6, *run([(0, g), (.30, back), (.37, back), (.50, out), (.60, out), (1, g)]), yaw=-30)
    up = (-.20, .02, 1.34, -.05, .30, .95, 0, -.95, .30, -10, -6, 0, .06, 0); down = (-.14, -.12, .98, .05, -.97, -.22, 0, .22, -.97, 10, 18, 0, -.12, -.11)
    make(arm, B, "Cleave", "Guard", 1.8, *run([(0, g), (.18, (-.24, .02, 1.18, .02, -.45, .90, 0, -.9, -.45, -10, 0, 0, .02, -.01)), (.36, up), (.43, up), (.50, (-.18, -.10, 1.22, 0, -.75, .66, 0, -.66, -.75, 2, 6, 0, -.04, -.05)), (.57, down), (.68, down), (1, g)]), yaw=-30)


def katana(arm, B):
    """Two hands on the long grip: the right under the guard, the left at the end. Square to the enemy, the point at the throat."""
    K = dict(off=-.125, long=(-.24, .76), apart=(-.16, -.10)); run = lambda T: (lambda t: (lambda k: (k[:3], k[3:6], k[6:9]))(keys(T, t)), lambda t: keys(T, t)[9:]); breathe = lambda t: .005 * sin(2 * pi * t)
    g = (-.03, -.30, 1.02, 0, -.93, .37, 0, -.37, -.93, 0, 2, 0, 0, -.02)                       # hand, blade, edge, then turn, lean and shift of the body
    make(arm, B, "Katana guard", "Guard", 2.4, lambda t: ((g[0], g[1], g[2] + breathe(t)), g[3:6], g[6:9]), lambda t: (0, 2, 0, 0, -.02 + breathe(t) * .7), **K)
    up = (-.02, .02, 1.74, 0, .50, .87, 0, -.87, .50, 0, -5, 0, .05, .01); mid = (-.02, -.36, 1.42, 0, -.80, .60, 0, -.60, -.80, 0, 6, 0, -.08, -.04); low = (-.02, -.40, .98, 0, -.97, -.24, 0, .24, -.97, 0, 14, 0, -.14, -.10)
    make(arm, B, "Katana overhead cut", "Guard", 1.7, *run([(0, g), (.30, up), (.40, up), (.47, mid), (.54, low), (.68, low), (1, g)]), **K)
    hi = (-.24, -.04, 1.50, -.12, .30, .95, .35, -.88, .32, -14, -3, 0, .04, 0); cut = (-.02, -.38, 1.25, .30, -.85, .43, .55, -.20, -.81, 2, 8, 0, -.08, -.04); end = (.20, -.28, .92, .62, -.72, -.32, .50, .05, -.86, 16, 14, 0, -.12, -.09)
    make(arm, B, "Katana diagonal cut", "Guard", 1.8, *run([(0, g), (.28, hi), (.40, hi), (.47, cut), (.54, end), (.68, end), (1, g)]), **K)
    back = (-.10, -.10, 1.08, 0, -1, .06, 0, -.06, -1, -6, -2, 0, .07, -.03); out = (-.02, -.52, 1.26, 0, -1, .07, 0, -.07, -1, 4, 12, 0, -.17, -.08)
    make(arm, B, "Katana thrust", "Guard", 1.5, *run([(0, g), (.30, back), (.38, back), (.50, out), (.62, out), (1, g)]), **K)


def solids(arm, B, loops):
    """Every one-handed clip gets its weapon kept out of the body and floor. Then a second version of each is made for the shield arm."""
    for n in ("Crouch", "Roll"): solid.grip(B, bpy.data.actions[n], "r")
    for n in HANDS: solid.weapon_arm(B, bpy.data.actions[n], n in loops)
    for n in ("Shield guard", "Bash", "Charge"): solid.grip(B, bpy.data.actions[n], "l"); solid.shield_arm(B, bpy.data.actions[n], n in loops, None)
    for n in HANDS:
        if n in ("Shield guard", "Bash", "Charge"): continue
        a = bpy.data.actions[n].copy(); a.name = f"{n} shield"; a.use_fake_user = True; solid.grip(B, a, "l"); solid.shield_arm(B, a, n in loops, "LOW" if n in ("Idle", "Walk", "Run", "Dance", "Sprint", "Jump", "Fall", "Land") else "ROLL" if n == "Roll" else "HIGH")


HANDS = ("Idle", "Walk", "Run", "Crouch", "Roll", "Punch", "Dance", "Guard", "Strike", "Combo", "Heavy", "Lunge", "Block", "Chop", "Shield guard", "Bash", "Charge", "Jump", "Fall", "Land", "Sprint", "Crouch idle")
