"""Solid objects. The body is a set of capsules sized to the armour, the shield a curved board, weapons lines with thickness, the floor a plane.
fit() moves an arm through a whole clip at once so that nothing overlaps, while staying close to the wanted pose and moving smoothly.
The result is written as plain keys, so a game engine needs no physics for it."""
import bpy, numpy as np
from math import *
from mathutils import Vector, Matrix, Quaternion
from bpy_extras import anim_utils
import rig
norm = lambda v: np.linalg.norm(v, axis=-1); unit = lambda v: v / np.maximum(norm(v), 1e-9)[..., None]; pos = lambda v: np.maximum(v, 0); dot = lambda a, b: (a * b).sum(-1)


def rot(w):                                      # rotation vectors (n,3) to matrices
    t = norm(w); k = unit(w); K = np.zeros((len(w), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -k[:, 2], k[:, 1], k[:, 2], -k[:, 0], -k[:, 1], k[:, 0]; t = t[:, None, None]; return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def route(fun, F, P, keep, loop, n=700, reach=.85, pace=5.):
    """A first guess that cannot get stuck behind something: try n poses in every frame, then take the cheapest smooth way through them."""
    g = np.random.default_rng(3); C = np.clip(g.standard_normal((n, P)) * reach, -2.2, 2.2); C[0] = 0; C[1:n // 3] *= .45; cost = np.zeros((F, n)); own = ((C * keep) ** 2).sum(1)
    for f in range(F): cost[f] = (fun(C, np.full(n, f)) ** 2).sum(1) + own
    step = ((C[:, None] - C[None]) ** 2).sum(-1) * pace ** 2
    def way(first=None):
        c = cost[0].copy(); back = []
        if first is not None: c[:] = 1e9; c[first] = cost[0][first]
        for f in range(1, F): t = c[:, None] + step; k = t.argmin(0); back.append(k); c = t[k, np.arange(n)] + cost[f]
        j = c.argmin() if first is None else first; p = [j]
        for k in back[::-1]: p.append(k[p[-1]])
        return np.array(p[::-1])
    p = way(); p = way(p[F // 2]) if loop else p; x = C[p]
    for _ in range(3): y = np.pad(x, ((1, 1), (0, 0)), "edge"); x = (y[:-2] + 2 * y[1:-1] + y[2:]) / 4
    return x


def fit(x0, fun, keep, smooth, loop, rounds=60, start=None):
    """Smallest |fun|² + |keep (x - x0)|² + |smooth x''|² over all frames together (Levenberg-Marquardt)."""
    F, P = x0.shape; x = (x0 if start is None else start).copy(); D = np.zeros((F, F))
    for i in range(F):
        a, b = (i - 1, i + 1) if not loop else ((i - 1) % (F - 1), (i + 1) % (F - 1))
        if 0 <= a and b < F: D[i, i] -= 2; D[i, a] += 1; D[i, b] += 1
    DD = D.T @ D; same = np.zeros((F, F))
    if loop: v = np.zeros(F); v[0], v[-1] = 1, -1; same = np.outer(v, v) * 400
    S = np.kron(DD, np.diag(np.square(smooth))) + np.kron(same, np.eye(P)) + np.kron(np.eye(F), np.diag(np.square(keep))); Sk = np.kron(np.eye(F), np.diag(np.square(keep))); ids = np.arange(F); lam = .01; h = 1e-4
    def cost(x): r = fun(x, ids); y = x.ravel(); d = (x - x0).ravel(); return (r * r).sum() + y @ ((S - Sk) @ y) + d @ (Sk @ d)
    c = cost(x)
    for _ in range(rounds):
        X = np.repeat(x, P + 1, 0); X[np.arange(F * (P + 1)), np.tile(np.r_[0, np.arange(P)], F)] += np.tile(np.r_[0, np.full(P, h)], F); R = fun(X, np.repeat(ids, P + 1)).reshape(F, P + 1, -1); r = R[:, 0]; J = (R[:, 1:] - r[:, None]) / h
        H = S.copy(); g = (S - Sk) @ x.ravel() + Sk @ (x - x0).ravel(); JJ = np.einsum("fpr,fqr->fpq", J, J); gg = np.einsum("fpr,fr->fp", J, r)
        for f in range(F): H[f * P:(f + 1) * P, f * P:(f + 1) * P] += JJ[f]
        g = g + gg.ravel(); ok = False
        for _ in range(7):
            n = x - np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-3), g).reshape(F, P); cn = cost(n)
            if cn < c: ok = True; lam = max(lam / 4, 1e-6); break
            lam *= 5
        if not ok: break
        done = (c - cn) < 1e-5 * c; x, c = n, cn
        if done: break
    return x


CORE = ("head", "chest", "collar", "ribs", "belly", "pelvis")


# ---------------------------------------------------------------- the solid body
def two_sides(n, bone, a, b, piece): return [(f"{n}_{s}", f"{bone}_{s}", a, b, f"{piece}_{s}") for s in "rl"]


class Body:
    def __init__(self, arm):
        self.arm = arm; self.R = {b.name: np.array(b.matrix_local) for b in arm.data.bones}; J = lambda n: self.R[n][:3, 3]; C = [("head", "Head", (0, -.012, 1.60), (0, 0, 1.72), .142), ("chest", "spine_03", (-.032, 0, 1.31), (.032, 0, 1.31), .162), ("collar", "spine_03", (-.05, .035, 1.42), (.05, .035, 1.42), .125), ("ribs", "spine_02", (-.025, -.005, 1.21), (.025, -.005, 1.21), .152), ("belly", "spine_01", (-.018, -.01, 1.09), (.018, -.01, 1.09), .140), ("pelvis", "pelvis", (-.04, .01, .97), (.04, .01, .97), .152)]
        for s in "rl":
            C += [(f"shoulder_{s}", f"shoulder_2_{s}", J(f"upperarm_{s}"), J(f"upperarm_{s}") * .65 + J(f"lowerarm_{s}") * .35, f"plate_shoulder_{s}"), (f"upperarm_{s}", f"upperarm_{s}", J(f"upperarm_{s}"), J(f"lowerarm_{s}"), f"plate_upperarm_{s}"), (f"forearm_{s}", f"lowerarm_{s}", J(f"lowerarm_{s}"), J(f"hand_{s}"), f"plate_forearm_{s}"), (f"hand_{s}", f"hand_{s}", J(f"hand_{s}"), J(f"middle_02_{s}"), None),
                  (f"thigh_{s}", f"thigh_{s}", J(f"thigh_{s}"), J(f"calf_{s}"), f"plate_thigh_{s}"), (f"calf_{s}", f"calf_{s}", J(f"calf_{s}"), J(f"foot_{s}"), f"plate_greave_{s}"), (f"knee_{s}", f"calf_{s}", J(f"calf_{s}"), J(f"calf_{s}") + (0, 0, .001), f"plate_knee_{s}"), (f"foot_{s}", f"foot_{s}", J(f"foot_{s}"), J(f"ball_{s}"), None)]
        self.caps = []
        for n, bone, a, b, piece in C:
            bone = bone.replace("shoulder_2", "upperarm"); a, b = np.array(a, float), np.array(b, float); r = piece if isinstance(piece, float) else .055
            if isinstance(piece, str): V = np.array([v.co[:] for v in bpy.data.objects[piece].data.vertices]); t = np.clip((V - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1); r = float(np.percentile(norm(V - a - t[:, None] * (b - a)), 98 if n.startswith("knee") else 88))
            self.caps.append((n, bone, a, b, r))
        self.r = {c[0]: c[4] for c in self.caps}; print("NOTE solids", {k: round(v, 3) for k, v in self.r.items()})
    def poses(self, a):                          # every bone, every frame
        sc = bpy.context.scene; rig.use(self.arm, a); f0, f1 = int(ceil(a.frame_range[0])), int(floor(a.frame_range[1])); out = {b.name: [] for b in self.arm.pose.bones if b.name in self.R}
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            for b in out: out[b].append(np.array(self.arm.pose.bones[b].matrix))
        return {k: np.array(v) for k, v in out.items()}, f0
    def solids(self, M, skip=()):                # capsule ends in the world: (frames, capsules, 3), radii, names
        A = []; B = []; r = []; N = []
        for n, bone, a, b, q in self.caps:
            if n in skip: continue
            T = M[bone] @ np.linalg.inv(self.R[bone]); A.append(T[:, :3, :3] @ a + T[:, :3, 3]); B.append(T[:, :3, :3] @ b + T[:, :3, 3]); r.append(q); N.append(n)
        return np.array(A).transpose(1, 0, 2), np.array(B).transpose(1, 0, 2), np.array(r), N


def depth(p, A, B, r):                          # how deep points (n,q,3) sit in capsules (n,c,3): worst one per point
    d = B - A; t = np.clip(((p[:, :, None] - A[:, None]) * d[:, None]).sum(-1) / np.maximum((d * d).sum(-1), 1e-9)[:, None], 0, 1); return pos(r - norm(p[:, :, None] - A[:, None] - t[..., None] * d[:, None])).max(-1)


def put(arm, a, f0, out):                       # out: bone -> world matrices per frame; parents must be given or untouched
    bag = anim_utils.action_ensure_channelbag_for_slot(a, a.slots[0])
    for k, basis in out.items():
        n = len(basis); fr = np.arange(f0, f0 + n); ms = [Matrix(b) for b in basis]; q = np.array([tuple(m.to_quaternion()) for m in ms]); v = np.array([tuple(m.to_translation()) for m in ms]); arm.pose.bones[k].rotation_mode = "QUATERNION"
        for i in range(1, n):
            if q[i] @ q[i - 1] < 0: q[i] *= -1
        for path, data in (("rotation_quaternion", q), ("location", v)):
            for c in range(data.shape[1]):
                dp = f'pose.bones["{k}"].{path}'; old = bag.fcurves.find(dp, index=c)
                if old: bag.fcurves.remove(old)
                fc = bag.fcurves.new(dp, index=c, group_name=k); fc.keyframe_points.add(n); fc.keyframe_points.foreach_set("co", np.column_stack([fr, data[:, c]]).ravel().astype(np.float32)); fc.keyframe_points.foreach_set("interpolation", [1] * n); fc.update()


def grip(body, a, side):                         # a closed fist for the whole clip
    sc = bpy.context.scene; pb = body.arm.pose.bones; f = [b.name for b in body.arm.data.bones if b.name.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb") and b.name.endswith("_" + side)]; rig.use(body.arm, bpy.data.actions["Idle"]); sc.frame_set(0); fist = {k: np.array(pb[k].matrix_basis) for k in f}
    f0, f1 = int(ceil(a.frame_range[0])), int(floor(a.frame_range[1])); put(body.arm, a, f0, {k: np.tile(m, (f1 - f0 + 1, 1, 1)) for k, m in fist.items()})


def local(body, M, k): par = body.arm.data.bones[k].parent.name; return np.linalg.inv(M[par] @ np.linalg.inv(body.R[par]) @ body.R[k]) @ M[k]


def mat(R3, t): m = np.tile(np.eye(4), (len(t), 1, 1)); m[:, :3, :3] = R3; m[:, :3, 3] = t; return m


# ---------------------------------------------------------------- one-handed weapon: turn the arm and wrist a little
def weapon_arm(body, a, loop):
    M, f0 = body.poses(a); S = M["upperarm_r"][:, :3, 3]; E = M["lowerarm_r"][:, :3, 3]; W = M["hand_r"][:, :3, 3]; HR = M["hand_r"][:, :3, :3]; K = np.linalg.inv(body.R["hand_r"]) @ body.R["weapon_r"]; F = len(S)
    pts = [(0, t, 0) for t in np.linspace(-.22, .86, 20)] + [(0, .34, .11), (0, .46, .11), (0, .405, -.08), (0, .47, 0)]; rad = np.array([.024] * 20 + [.02, .02, .02, .03]); pts = np.array([K[:3, :3] @ p + K[:3, 3] for p in pts]); A, B, r, N = body.solids(M, ("forearm_r", "hand_r", "shoulder_r"))
    def world(x, i): Ru = rot(x[:, :3]); Rh = rot(x[:, 3:]) @ Ru @ HR[i]; w = S[i] + np.einsum("nij,nj->ni", Ru, W[i] - S[i]); return Ru, Rh, w, w[:, None] + np.einsum("nij,qj->nqi", Rh, pts)
    def fun(x, i): _, _, w, p = world(x, i); d = depth(p - 0, A[i], B[i], r + .030); fl = pos(rad + .004 - p[..., 2]); fore = unit(np.einsum("nij,nj->ni", rot(x[:, :3]), W[i] - E[i])); bend = np.arccos(np.clip(dot(np.einsum("nij,j->ni", rot(x[:, 3:]) @ rot(x[:, :3]) @ HR[i], fy), fore), -.9999, .9999)); return np.concatenate([d * 60, fl * 60, (pos(bend - np.maximum(b0[i], .9)) * 8)[:, None]], 1)
    x0 = np.zeros((F, 6)); fy = np.array([0, 1., 0]); b0 = np.arccos(np.clip(dot(np.einsum("nij,j->ni", HR, fy), unit(W - E)), -1, 1)); KEEP = np.array([1.6] * 3 + [.8] * 3); before = fun(x0, np.arange(F)).max() / 60; tries = [fit(x0, fun, KEEP, [9] * 3 + [7] * 3, loop, 60, q) for q in ([None] if before < .15 else [None, route(fun, F, 6, KEEP, loop), route(fun, F, 6, KEEP, loop, 900, 1.1, 2.5)])]; x = min(tries, key=lambda q: (fun(q, np.arange(F)) ** 2).sum() + ((q * KEEP) ** 2).sum()); Ru, Rh, w, _ = world(x, np.arange(F)); after = fun(x, np.arange(F))[:, :-1].max() / 60
    print("SOLID", a.name, "weapon deepest %.0f -> %.0f mm" % (before * 1000, after * 1000), "arm turned up to %.0f, wrist %.0f degrees" % (degrees(norm(x[:, :3]).max()), degrees(norm(x[:, 3:]).max())))
    if norm(x).max() < .004: return
    M["upperarm_r"] = mat(Ru @ M["upperarm_r"][:, :3, :3], S); M["lowerarm_r"] = mat(Ru @ M["lowerarm_r"][:, :3, :3], S + np.einsum("nij,nj->ni", Ru, E - S)); M["hand_r"] = mat(Rh, w); put(body.arm, a, f0, {k: local(body, M, k) for k in ("upperarm_r", "lowerarm_r", "hand_r")})


# ---------------------------------------------------------------- shield arm: straight wrist, free shoulder and elbow
SW, SH = .255, .335
inner = lambda y, z: .020 - .35 * y * y - .16 * pos(abs(z) - .05) ** 2
def inside(y, z): v = (SH - z) / (2 * SH * .99); w = SW * np.sqrt(np.clip(1 - (pos(v - .34) / .665) ** 2.15, 0, 1)); return np.minimum(w - abs(y), np.minimum(SH + .02 - z, z + SH))      # distance to the edge, positive inside
LOW = ((.30, .06, -.95), (-.30, -.95, .02)); HIGH = ((.10, -.50, -.86), (-.72, -.66, .18))


def shield_arm(body, a, loop, carry):
    M, f0 = body.poses(a); R = body.R; F = len(M["pelvis"]); S = M["upperarm_l"][:, :3, 3]; la = norm(R["lowerarm_l"][:3, 3] - R["upperarm_l"][:3, 3]); lb = norm(R["hand_l"][:3, 3] - R["lowerarm_l"][:3, 3]); Rh = R["hand_l"][:3, :3]; K = np.linalg.inv(R["hand_l"]) @ R["shield_l"]; fa = Rh.T @ unit(R["hand_l"][:3, 3] - R["lowerarm_l"][:3, 3]); grip = (np.linalg.inv(R["hand_l"]) @ R["weapon_l"])[:3, 1]
    if carry:                                    # a carrying pose that follows the chest, half of its lean
        U0 = []; H0 = []
        for m in M["spine_03"] @ np.linalg.inv(R["spine_03"]):
            q = Matrix(m).to_quaternion(); f = q @ Vector((0, -1, 0)); fl = Vector((f.x, f.y, 0)); yaw = Vector((0, -1, 0)).rotation_difference(fl) if fl.length > .35 else q; q = yaw.slerp(q, .5 if carry != "ROLL" else 1.); u, w = (LOW if carry == "LOW" else HIGH); u = q @ Vector(u).normalized(); w = q @ Vector(w).normalized(); z = q @ Vector((0, 0, 1)); z = (z - w * z.dot(w)).normalized()
            src = np.column_stack([fa, unit(grip - fa * (grip @ fa)), np.cross(fa, unit(grip - fa * (grip @ fa)))]); dst = np.column_stack([w, z, w.cross(z)]); U0.append(u); H0.append(dst @ src.T)
        U0, H0 = np.array(U0), np.array(H0)
    else:                                        # the library already moves this arm for a shield: straighten the wrist only
        f = unit(M["hand_l"][:, :3, 3] - M["lowerarm_l"][:, :3, 3]); U0 = unit(M["lowerarm_l"][:, :3, 3] - S); H0 = []
        for h, d in zip(M["hand_l"][:, :3, :3], f): H0.append(np.array(Vector(h @ fa).rotation_difference(Vector(d)).to_matrix()) @ h)
        H0 = np.array(H0)
    A, B, r, N = body.solids(M, ("upperarm_l", "forearm_l", "hand_l", "shoulder_l")); core = [i for i, n in enumerate(N) if n in CORE]; limb = [i for i, n in enumerate(N) if i not in core]; G = M["weapon_r"]; tip = G[:, :3, 3] + G[:, :3, 1] * .88; but = G[:, :3, 3] - G[:, :3, 1] * .13; hd = G[:, :3, 3] + G[:, :3, 1] * .40; hA, hB = hd - G[:, :3, 2] * .07, hd + G[:, :3, 2] * .11       # axe or mace head
    SA = np.concatenate([A[:, limb], but[:, None], hA[:, None]], 1); SB = np.concatenate([B[:, limb], tip[:, None], hB[:, None]], 1); SR = np.r_[r[limb] + .012, .022, .035]; blade = np.linspace(0, 1, 14); T = np.linspace(0, 1, 7); rim = []
    for v in np.linspace(0, 1, 9): z = SH - 2 * SH * .99 * v; w = SW * sqrt(max(0, 1 - (max(0, v - .34) / .665) ** 2.15)); rim += [(inner(y, z) + .01, y, z) for y in (-w, 0, w)]
    rim = np.array(rim); K3, Kt = K[:3, :3], K[:3, 3]; cs = np.linspace(0, 1, 4); own = np.linspace(0, 1, 5); r_up = max(body.r["upperarm_l"], .07); r_sh = body.r["shoulder_l"]
    def arm(x, i): u = np.einsum("nij,nj->ni", rot(x[:, :3]), U0[i]); H = rot(x[:, 3:]) @ H0[i]; e = S[i] + u * la; w = e + (H @ fa) * lb; return u, H, e, w
    def fun(x, i):
        u, H, e, w = arm(x, i); Q = H @ K3; o = w + H @ Kt; to = lambda p: np.einsum("nji,nqj->nqi", Q, p - o[:, None]); m = .012; out = []
        def behind(p, rr): q = to(p); d = q[..., 0] - inner(q[..., 1], q[..., 2]); return pos(np.minimum(d + rr + m, inside(q[..., 1], q[..., 2]) + rr + m))
        c = (A[i][:, core][:, :, None] * (1 - cs)[None, None, :, None] + B[i][:, core][:, :, None] * cs[None, None, :, None]); n = len(x); out.append(behind(c.reshape(n, -1, 3), np.repeat(r[core], 4)[None]) * 50)
        out.append(behind(S[i][:, None] + (e - S[i])[:, None] * own[None, :, None], np.array([r_sh, r_sh, r_up, r_up, r_up])[None]) * 50)
        p = to((SA[i][:, :, None] * (1 - T)[None, None, :, None] + SB[i][:, :, None] * T[None, None, :, None]).reshape(n, -1, 3)).reshape(n, -1, 7, 3); d = p[..., 0] - inner(p[..., 1], p[..., 2]); e_ = inside(p[..., 1], p[..., 2]); rr = SR[None, :, None]
        slab = pos(np.minimum(rr + m - abs(d), e_ + rr)).max(-1); k = d[..., :-1] / np.where(abs(d[..., :-1] - d[..., 1:]) < 1e-9, 1e-9, d[..., :-1] - d[..., 1:]); cross = np.where((d[..., :-1] * d[..., 1:]) < 0, pos(e_[..., :-1] * (1 - k) + e_[..., 1:] * k + rr + m), 0).max(-1); out.append(np.maximum(slab, cross) * 50)
        ln = np.concatenate([but[i][:, None] * (1 - blade)[None, :, None] + tip[i][:, None] * blade[None, :, None], hA[i][:, None], hB[i][:, None]], 1); out.append(depth(ln, np.stack([S[i], e], 1), np.stack([e, w], 1), np.array([body.r["upperarm_l"], body.r["forearm_l"] + .02]) + .03) * 50)
        world = o[:, None] + np.einsum("nij,qj->nqi", Q, rim); out.append(pos(.012 - world[..., 2]) * 50)
        out.append(depth(np.stack([e, (e + w) / 2, w, w + (H @ fa) * .09], 1), A[i][:, core], B[i][:, core], r[core] + .045) * 30); bend = dot(-u, H @ fa); out.append((pos(bend - .72) * 12)[:, None]); hs = dot(u, unit(S[i] - M["spine_03"][i][:, :3, 3])); out.append((pos(-hs - .35) * 12)[:, None]); return np.concatenate(out, 1)
    KEEP = np.array([.9] * 3 + [.7] * 3); x0 = np.zeros((F, 6)); idx = np.arange(F); n0 = fun(x0, idx)[:, :-6].max() / 50; tries = [fit(x0, fun, KEEP, [9] * 6, loop, 90, q) for q in ([None] if n0 < .03 else [None, route(fun, F, 6, KEEP, loop), route(fun, F, 6, KEEP, loop, 900, 1.1, 2.5)])]; x = min(tries, key=lambda q: (fun(q, idx) ** 2).sum() + ((q * KEEP) ** 2).sum() + 81 * (np.diff(q, 2, axis=0) ** 2).sum()); n1 = fun(x, idx)[:, :-6]; u, H, e, w = arm(x, idx)
    print("SOLID", a.name, "shield deepest %.0f -> %.0f mm" % (n0 * 1000, n1.max() / 50 * 1000), "frame", int(n1.max(1).argmax()), "| frames over 10 mm:", int((n1.max(1) > .5).sum()), "of", F, "| fastest turn %.0f degrees a frame" % degrees(norm(np.diff(x[:, 3:], axis=0)).max()))
    M["upperarm_l"] = mat(aim(M["clavicle_l"], R, "clavicle_l", "upperarm_l", u), S); low = []
    for k in range(F): h = H[k] @ Rh.T @ R["lowerarm_l"][:3, :3]; low.append(h)
    M["lowerarm_l"] = mat(np.array(low), e); M["hand_l"] = mat(H, w); out = {k: local(body, M, k) for k in ("upperarm_l", "lowerarm_l", "hand_l")}; put(body.arm, a, f0, out)


def aim(P, R, par, k, d):                       # rest direction of bone k under its parent, swung to point along d
    out = []
    for p, v in zip(P, d): c = Matrix(p).to_quaternion() @ Matrix(R[par]).to_quaternion().inverted() @ Matrix(R[k]).to_quaternion(); out.append(np.array(((c @ Vector((0, 1, 0))).rotation_difference(Vector(v)) @ c).to_matrix()))
    return np.array(out)


# ---------------------------------------------------------------- two hands on one shaft
def ik(S, T, la, lb, pole, sw):
    d = T - S; L = norm(d); n = np.minimum(L, (la + lb) * .995); d = unit(d); p = unit(pole - d * dot(pole, d)[:, None]); q = np.cross(d, p); p = p * np.cos(sw)[:, None] + q * np.sin(sw)[:, None]; c = (la * la + n * n - lb * lb) / (2 * la * n); return S + d * (la * c)[:, None] + p * (la * np.sqrt(np.clip(1 - c * c, 1e-6, 1)))[:, None], L


def two_hands(R, name, S, at, dr, ed, off, caps, loop, long=(-.52, 1.58), apart=(.24, .62)):
    """S: shoulders per side (frames,3). Returns weapon place and axes, how far up the left hand sits, its roll, and both elbow swivels."""
    F = len(at); g = {s: np.linalg.inv(np.linalg.inv(R[f"hand_{s}"]) @ R[f"weapon_{s}"]) for s in "rl"}; la = {s: norm(R[f"lowerarm_{s}"][:3, 3] - R[f"upperarm_{s}"][:3, 3]) for s in "rl"}; lb = {s: norm(R[f"hand_{s}"][:3, 3] - R[f"lowerarm_{s}"][:3, 3]) for s in "rl"}; B0 = np.stack([np.cross(dr, ed), dr, ed], -1); A, B, r, N = caps; line = np.linspace(*long, 26); torso = [i for i, n in enumerate(N) if n in CORE]
    def parts(x, i):
        W = rot(x[:, 3:6]) @ B0[i]; p = at[i] + x[:, :3]; o = off + x[:, 6]; c, s_ = np.cos(x[:, 7]), np.sin(x[:, 7]); Z = np.zeros((len(x), 3, 3)); Z[:, 1, 1] = 1; Z[:, 0, 0] = Z[:, 2, 2] = c; Z[:, 0, 2] = s_; Z[:, 2, 0] = -s_; WL = W @ Z; res = {}
        for s, w, pp, sw in (("r", W, p, x[:, 8]), ("l", WL, p + W[:, :, 1] * o[:, None], x[:, 9])):
            H = w @ g[s][:3, :3]; h = pp + w @ g[s][:3, 3]; e, L = ik(S[s][i], h, la[s], lb[s], np.tile((-.75 if s == "r" else .75, .25, -.75), (len(x), 1)), sw); res[s] = (H, h, e, L, w)
        return W, p, o, res
    def fun(x, i):
        W, p, o, res = parts(x, i); out = []
        for s, (H, h, e, L, w) in res.items():
            f = unit(h - e); up = unit(S[s][i] - e); bend = np.arccos(np.clip(dot(H[:, :, 1], f), -.9999, .9999)); th = w[:, :, 1]; a = unit(th - f * dot(th, f)[:, None]); b = unit(up - f * dot(up, f)[:, None]); turn = np.arccos(np.clip(dot(a, b), -.9999, .9999))
            out += [pos(bend - .45) * 5, bend * .5, pos(turn - 1.25) * 4, pos(L - .95 * (la[s] + lb[s])) * 60, pos(.30 - L) * 30]; out += list((depth(np.stack([e, (e + h) / 2, h], 1), A[i][:, torso], B[i][:, torso], r[torso] + .045) * 30).T)
        out += [pos(apart[0] - o) * 60, pos(o - apart[1]) * 60]; out += list((depth(p[:, None] + W[:, :, 1][:, None] * line[None, :, None], A[i], B[i], r + .028) * 50).T); out += list((pos(.03 - (p[:, None] + W[:, :, 1][:, None] * np.array(long)[None, :, None])[..., 2]) * 50).T); return np.stack(out, 1)
    best = None
    for roll in (0, pi / 2, pi, -pi / 2):        # the front hand may take the shaft from any side: try four, keep the easiest
        x0 = np.zeros((F, 10)); x0[:, 7] = roll; x = fit(x0, fun, [4, 4, 4, 2.2, 2.2, 2.2, 2, .02, .25, .25], [14, 14, 14, 8, 8, 8, 12, 5, 5, 5], loop, 70); R_ = fun(x, np.arange(F)); c = (R_ ** 2).sum()
        if best is None or c < best[0]: best = (c, x, roll)
    c, x, roll = best; W, p, o, res = parts(x, np.arange(F)); bends = {s: np.degrees(np.arccos(np.clip(dot(v[0][:, :, 1], unit(v[1] - v[2])), -1, 1))) for s, v in res.items()}
    print("SOLID", name, "left hand taken at", round(degrees(roll)), "cost %.1f" % c, "wrists r %.0f..%.0f l %.0f..%.0f" % (bends["r"].min(), bends["r"].max(), bends["l"].min(), bends["l"].max()), "hands apart %.2f..%.2f" % (o.min(), o.max()), "moved %.0f mm" % (norm(x[:, :3]).max() * 1000)); return W, p, o, res
