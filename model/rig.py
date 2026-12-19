"""Helper bones, computed from the library animation and written into every clip.

The library puts the whole forearm twist (up to 130 degrees) on the elbow. These bones spread it out:
  shoulder_0..4   share the swing of the upper arm between the shoulder plates (and the cloth)
  armtwist_1/2    half and all of the turn that points the elbow hinge the way it really bends
  elbow_a, elbow, elbow_b   a quarter, half and three quarters of the bend, on the true hinge
  forearm_0/1/2   forearm without twist at the elbow, half of it, all of it at the wrist
  cuff_0/1/2      shares of the wrist bend
  thightwist_1/2  half and all of the turn the library hides in the knee
  hip             most of the thigh swing, for plates hanging over the thigh
  knee_a, knee, knee_b   a quarter, half and three quarters of the knee bend
  ankle, toe      half of the foot and toe bend
  chest, waist    between the spine bones, for the breastplate and the waist plate
  weapon_r/l      the middle of the closed fist, pointing along the weapon; shield_l on the left hand (no keys, they just ride along)
Plain keyframes, so every engine plays them without any scripts."""
import bpy, numpy as np
from math import atan2, pi, exp, degrees, acos
from mathutils import Vector, Matrix, Quaternion
from bpy_extras import anim_utils

Y = Vector((0, 1, 0)); SHOULDER = 5; HIP = .82; FOLLOW = {"chest": ((0, .01, 1.25), "spine_02", {"spine_02": .35, "spine_03": .65}), "waist": ((0, .01, 1.13), "spine_01", {"spine_01": .5, "spine_02": .5})}; CUFF = (.04, .38, .72)


def names(s): return [f"shoulder_{i}_{s}" for i in range(SHOULDER)] + [f"{n}_{s}" for n in ("armtwist_1", "armtwist_2", "elbow_a", "elbow", "elbow_b", "forearm_0", "forearm_1", "forearm_2", "cuff_0", "cuff_1", "cuff_2", "thightwist_1", "thightwist_2", "hip", "knee_a", "knee", "knee_b", "ankle", "toe")]


def add_bones(arm):
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
    for s in "lr":
        def new(n, like, at, parent):
            b = eb.new(f"{n}_{s}"); m = eb[f"{like}_{s}"].matrix.copy(); m.translation = eb[f"{at}_{s}"].head; b.length = .05; b.matrix = m; b.length = .05; b.parent = eb[f"{parent}_{s}"]; b.use_connect = False
        for i in range(SHOULDER): new(f"shoulder_{i}", "upperarm", "upperarm", "clavicle")
        for i in (1, 2): new(f"armtwist_{i}", "upperarm", "upperarm", "upperarm")
        for n in ("elbow_a", "elbow", "elbow_b"): new(n, "upperarm", "lowerarm", "upperarm")
        for i in (0, 1, 2): new(f"forearm_{i}", "lowerarm", "lowerarm", "upperarm")
        for i in (0, 1, 2): new(f"cuff_{i}", "hand", "hand", "forearm_2")
        for i in (1, 2): new(f"thightwist_{i}", "thigh", "thigh", "thigh")
        for n in ("knee_a", "knee", "knee_b"): new(n, "thigh", "calf", "thigh")
        new("ankle", "foot", "foot", "calf"); new("toe", "ball", "ball", "foot"); b = eb.new(f"hip_{s}"); b.length = .05; b.matrix = eb[f"thigh_{s}"].matrix; b.length = .05; b.parent = eb["pelvis"]
        # grip: measured in the closed fist of the library. Y along the weapon (thumb side), Z where the knuckles point
        h = eb[f"hand_{s}"].matrix.copy(); k = 1 if s == "l" else -1; d = Vector((.05 * k, .152, .987)).normalized(); z = Vector((0, 1, 0)); z = (z - d * z.dot(d)).normalized(); m = Matrix((d.cross(z), d, z)).transposed().to_4x4(); m.translation = (.031 * k, .1035, -.004)
        b = eb.new(f"weapon_{s}"); b.length = .05; b.matrix = h @ m; b.length = .05; b.parent = eb[f"hand_{s}"]
        if s == "l":                             # the shield is held in the fist, turned 16 degrees so that it lies along the arm and clears the cuff
            H = eb["hand_l"].matrix.to_3x3(); X = -H.col[0]; Z = H.col[2]; E = Z.cross(X); c, t = .9613, .2756; n = X * c - E * t; W = Matrix((n, E * c + X * t, Z)).transposed().to_4x4(); W.translation = eb["hand_l"].head + X * .0675 - E * .025 - n * .020; b = eb.new("shield_l"); b.length = .05; b.matrix = W; b.length = .05; b.parent = eb["hand_l"]
    for n, (at, par, _) in FOLLOW.items(): b = eb.new(n); b.head = at; b.tail = Vector(at) + Vector((0, 0, .05)); b.parent = eb[par]
    bpy.ops.object.mode_set(mode="OBJECT")


def twist(q): return (2 * atan2(q.y, q.w) + pi) % (2 * pi) - pi
def ry(a): return Quaternion(Y, a)
def share(q, f): q = q if q.w >= 0 else -q; return Quaternion().slerp(q, f)


def use(arm, a):
    arm.animation_data_create(); arm.animation_data.action = a
    if a.slots: arm.animation_data.action_slot = a.slots[0]


def bake(arm, a, loop):
    """Read the pose of every frame, work out the helper bones, write their keys into the same clip."""
    sc = bpy.context.scene; pb = arm.pose.bones; rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}; use(arm, a)
    f0, f1 = int(np.ceil(a.frame_range[0])), int(np.floor(a.frame_range[1])); fr = list(range(f0, f1 + 1)); pose = []
    for f in fr: sc.frame_set(f); pose.append({n: pb[n].matrix.copy() for s in "lr" for n in (f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}", "pelvis", "spine_01", "spine_02", "spine_03")})
    n = len(fr); out = {}; info = {}
    for s in "lr":
        ru, rl, rh, rc = (rest[f"{b}_{s}"] for b in ("upperarm", "lowerarm", "hand", "clavicle")); qu = ru.to_quaternion(); front = qu.inverted() @ Vector((0, -1, 0)); side = Y.cross(front); raw = []
        for p in pose:
            u = p[f"upperarm_{s}"].to_quaternion(); l = p[f"lowerarm_{s}"].to_quaternion(); d = u.inverted() @ (l @ Y); raw.append(complex(d.dot(front), d.dot(side)))
        g = [exp(-(k / 2.6) ** 2) for k in range(-7, 8)]; hinge = []
        for i in range(n):                       # which way the elbow bends, steady even when the arm is nearly straight
            z = sum(w * raw[(i + k) % max(n - 1, 1) if loop else min(max(i + k, 0), n - 1)] for k, w in zip(range(-7, 8), g)) / sum(g) + .10; hinge.append(atan2(z.imag, z.real))
        hinge = np.unwrap(hinge); turn = []; frames = []
        for p, t in zip(pose, hinge):
            U, L, H = (p[f"{b}_{s}"] for b in ("upperarm", "lowerarm", "hand")); u = U.to_quaternion(); l = L.to_quaternion(); h = H.to_quaternion(); hu = u @ ry(t); bend = (hu @ Y).rotation_difference(l @ Y)
            hf = bend @ hu @ (ru.to_quaternion().inverted() @ rl.to_quaternion()); loc = (rl.to_quaternion().inverted() @ rh.to_quaternion()); hb = loc.inverted() @ l.inverted() @ h; tw = twist(hf.inverted() @ l) + twist(hb)
            turn.append(tw); frames.append((U, L, H, hu, bend, hf, hb, loc))
        turn = np.unwrap(turn); turn -= 2 * pi * round(float(np.median(turn)) / (2 * pi)); info[s] = (np.degrees(hinge).round(), np.degrees(turn).round())
        for i, (p, (U, L, H, hu, bend, hf, hb, loc)) in enumerate(zip(pose, frames)):
            M = {}; C = p[f"clavicle_{s}"]; base = C @ rc.inverted() @ ru; b = base.to_quaternion().inverted() @ U.to_quaternion(); b = b @ ry(-twist(b)); up = max(0, (qu @ (b @ Y)).z); J = U.translation; E = L.translation; W = H.translation
            ahead = max(0, -(qu @ (b @ Y)).y); first = .36 - .28 * up + .14 * ahead
            for k in range(SHOULDER): M[f"shoulder_{k}"] = (base.to_quaternion() @ share(b, first + (1 - first) * k / (SHOULDER - 1)), J)
            for k in (1, 2): M[f"armtwist_{k}"] = (U.to_quaternion() @ ry(hinge[i] * k / 2), J)
            for k, q in (("elbow_a", .25), ("elbow", .5), ("elbow_b", .75)): M[k] = (share(bend, q) @ hu, E)
            for k in (0, 1, 2): M[f"forearm_{k}"] = (hf @ ry(turn[i] * k / 2), E)
            full = hf @ ry(turn[i]) @ loc; rel = full.inverted() @ H.to_quaternion()
            for k in (0, 1, 2): M[f"cuff_{k}"] = (full @ share(rel, CUFF[k]), W)
            for k, (q, at) in M.items():
                k = f"{k}_{s}"; par = arm.data.bones[k].parent.name; P = M2[par] if par in (M2 := {f"{a}_{s}": Matrix.LocRotScale(x[1], x[0], None) for a, x in M.items()}) else p[par]
                basis = (P @ rest[par].inverted() @ rest[k]).inverted() @ Matrix.LocRotScale(at, q, None); out.setdefault(k, []).append((basis.to_translation(), basis.to_quaternion()))
    def keep(k, par, at, q): basis = (par[0] @ par[1].inverted() @ rest[k]).inverted() @ Matrix.LocRotScale(at, q, None); out.setdefault(k, []).append((basis.to_translation(), basis.to_quaternion()))
    for p in pose:
        for s in "lr":
            P, U, L, F, B = (p[b] for b in ("pelvis", f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}")); rp, ru, rl, rf, rb = (rest[b] for b in ("pelvis", f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}")); Q = lambda m: m.to_quaternion(); u = Q(U)
            q = u.inverted() @ Q(L) @ Q(rl).inverted() @ Q(ru); t = twist(q); bend = ry(-t) @ q; base = Q(P) @ Q(rp).inverted() @ Q(ru); sw = base.inverted() @ u; sw = sw @ ry(-twist(sw)); th = (U, ru)
            keep(f"hip_{s}", (P, rp), U.translation, base @ share(sw, HIP))
            for k in (1, 2): keep(f"thightwist_{k}_{s}", th, U.translation, u @ ry(t * k / 2))
            for k, f in (("knee_a", .25), ("knee", .5), ("knee_b", .75)): keep(f"{k}_{s}", th, L.translation, u @ ry(t) @ share(bend, f))
            for k, A, ra, C, rc in (("ankle", L, rl, F, rf), ("toe", F, rf, B, rb)): b = Q(A) @ Q(ra).inverted() @ Q(rc); keep(f"{k}_{s}", (A, ra), C.translation, b @ share(b.inverted() @ Q(C), .5))
        for k, (at, par, w) in FOLLOW.items():
            d = [(f, p[b] @ rest[b].inverted()) for b, f in w.items()]; keep(k, (p[par], rest[par]), sum((f * (m @ Vector(at)) for f, m in d), Vector()), d[0][1].to_quaternion().slerp(d[1][1].to_quaternion(), d[1][0]) @ rest[k].to_quaternion())
    bag = anim_utils.action_ensure_channelbag_for_slot(a, a.slots[0])
    for k, v in out.items():
        pb[k].rotation_mode = "QUATERNION"; q = np.array([tuple(x[1]) for x in v]); t = np.array([tuple(x[0]) for x in v])
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        for path, data in (("rotation_quaternion", q), ("location", t)):
            for c in range(data.shape[1]):
                dp = f'pose.bones["{k}"].{path}'; old = bag.fcurves.find(dp, index=c)
                if old: bag.fcurves.remove(old)
                fc = bag.fcurves.new(dp, index=c, group_name=k); fc.keyframe_points.add(n); fc.keyframe_points.foreach_set("co", np.column_stack([fr, data[:, c]]).ravel().astype(np.float32)); fc.keyframe_points.foreach_set("interpolation", [1] * n); fc.update()
    return info
