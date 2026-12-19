"""Mannequin with separate layers: padded jacket, mail shirt, one plate arm.
Run: model/run.sh   Writes assets/*.glb and model/knight.blend
Body, skeleton and clips: Quaternius Universal Animation Library (CC0). Metres, front is -Y, Z up, T-pose.
Material names carry the hiding rule: body__jacket__mail is skin that is hidden while the jacket or the mail is worn."""
import bpy, bmesh, sys, os, numpy as np
from math import sin, cos, pi, radians, sqrt, atan2, exp
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from shapes import *
import rig, moves, solid
OUT = os.path.dirname(HERE)
CLIPS = {"Idle_Loop": "Idle", "Walk_Loop": "Walk", "Jog_Fwd_Loop": "Run", "Crouch_Fwd_Loop": "Crouch", "Roll": "Roll", "Sword_Attack": "Strike", "Sword_Regular_Combo": "Combo", "Sword_Block": "Block", "Punch_Cross": "Punch", "Dance_Loop": "Dance",
         "Sword_Idle": "Guard", "Sword_Heavy_Combo": "Heavy", "Sword_Dash": "Lunge", "TreeChopping_Loop": "Chop", "Idle_Shield_Loop": "Shield guard", "Shield_OneShot": "Bash", "Shield_Dash": "Charge",
         "Jump_Start": "Jump", "Jump_Loop": "Fall", "Jump_Land": "Land", "Sprint_Loop": "Sprint", "Crouch_Idle_Loop": "Crouch idle", "ClimbUp_1m": "Climb", "Push_Loop": "Push", "Hit_Chest": "Hit", "Hit_Head": "Hit head", "Hit_Knockback": "Knockback", "Death01": "Death"}
LOOPS = ("Idle", "Walk", "Run", "Crouch", "Dance", "Guard", "Chop", "Shield guard", "Halberd guard", "Katana guard", "Halberd walk", "Fall", "Sprint", "Crouch idle", "Push", "Halberd run", "Halberd fall")

# ---------------------------------------------------------------- body, skeleton, clips
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene; scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=f"{HERE}/library/UAL1_Standard.glb")
arm = next(o for o in scene.objects if o.type == "ARMATURE"); body = scene.objects["Mannequin"]; first = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=f"{HERE}/library/UAL2_Standard.glb")
for o in list(bpy.data.objects):
    if o not in first or o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
for a in list(bpy.data.actions):
    if a.name in CLIPS: a.name = CLIPS[a.name]; a.use_fake_user = True
    else: bpy.data.actions.remove(a)
arm.animation_data_clear(); arm.name = "skeleton"
for t in list(arm.animation_data.nla_tracks) if arm.animation_data else []: arm.animation_data.nla_tracks.remove(t)
for b in arm.pose.bones: b.matrix_basis.identity(); b.custom_shape = None
rig.add_bones(arm)
HEAD = {b.name: b.head_local.copy() for b in arm.data.bones}; TAIL = {b.name: b.tail_local.copy() for b in arm.data.bones}
J, E, W = (HEAD[b] for b in ("upperarm_r", "lowerarm_r", "hand_r"))

NECK = lambda x, y, low=0: 1.498 - low + .5 * min(0, y) + 1.5 * max(0, sqrt(x * x + (y - .02) ** 2) - .088)      # height of the collar line

# ---------------------------------------------------------------- materials
CREAM, ORANGE = srgb(232, 232, 203), srgb(206, 70, 14)
M = dict(
    body=mat("body", CREAM, .45, 0, .2), joint=mat("joint", srgb(52, 50, 50), .5),
    linen=mat("linen", ORANGE, .85, 0, 0, tex_quilt(), .06), bind=mat("binding", srgb(120, 34, 8), .8),
    wool=mat("wool", srgb(58, 64, 76), .92, 0, 0, tex_wool(), .03), sole=mat("sole", srgb(34, 28, 25), .7),
    mail=mat("mail", srgb(186, 190, 198), .3, 1, 0, tex_mail(), .044), steel=mat("steel", srgb(212, 215, 221), .2, 1, 0, tex_steel(), .25),
    brass=mat("brass", srgb(226, 170, 84), .24, 1), leather=mat("leather", srgb(96, 52, 28), .6, 0, 0, tex_leather(), .08))


def zones(o, rule):
    """Split the materials of a layer by what covers each place: rule(point) -> names of the covering pieces."""
    me = o.data; base = [m for m in me.materials]; slot = {}; idx = []
    for p in me.polygons:
        k = (p.material_index, "".join("__" + c for c in rule(p.center)))
        if k not in slot: slot[k] = len(slot)
        idx.append(slot[k])
    me.materials.clear()
    for (i, tail) in slot:
        n = base[i].name + tail; m = bpy.data.materials.get(n)
        if not m: m = base[i].copy(); m.name = n
        me.materials.append(m)
    me.polygons.foreach_set("material_index", idx); me.update()


HOOD = lambda x, y: 1.395 + 1.2 * max(0, sqrt(x * x + (y - .03) ** 2) - .10)          # height of the hood's hem
FACE = lambda x, z: sqrt((x / .060) ** 2 + ((z - 1.672) / .082) ** 2)                   # below 1: inside the opening for the face


BREAST = lambda z, top: radians(97 - (97 - top) * smooth((z - 1.240) / .165))             # how far the chest plates reach round the body


VDIP_ = lambda x, y: .085 * max(0, 1 - abs(x) / .075) * smooth((.03 - y) / .05)          # the kosode collar, see japan_wear.py


def covers(c, mine):
    """Which layers lie safely over this place of the layer called mine."""
    x, y, z, s = abs(c.x), c.y, c.z, "_r" if c.x < 0 else "_l"; out = []; skin = mine == "body"
    if x > .16 and z > 1.2:                      # arm
        front = exp(-(((atan2(.067 - y, z - 1.441) - pi / 2 + pi) % (2 * pi) - pi) / .85) ** 2)      # the arm plates are cut away in the elbow bend
        if skin and x < .70: out += ["jacket", "kosode"]
        if mine in ("body", "jacket") and x < .335: out.append("mail")
        pit = .045 * exp(-((abs(atan2(.067 - y, z - 1.441)) - pi) / .8) ** 2)
        if .268 + pit < x < (.43 if mine == "mail" else .405 - .065 * front): out.append("plate_upperarm" + s)
        if .530 + .065 * front < x < .640: out.append("plate_forearm" + s)
        if x > (.700 if skin else .655): out.append("plate_gauntlet" + s)
        return out
    under = z < NECK(c.x, y) - .035; inner = mine in ("body", "jacket", "mail")
    if under and z > .965 and mine in ("body", "trousers"): out.append("jacket")
    if skin and z > .965 and z < NECK(c.x, y) - .040 - VDIP_(c.x, y): out.append("kosode")
    if mine == "kosode" and z < .995: out.append("hakama")
    if skin and z < .145: out.append("tabi")
    if skin and z > 1.745: out.append("kabuto")
    if mine == "kosode" and 1.215 < z < 1.40 and atan2(x, abs(y - .02)) < BREAST(z, 46) - .28: out.append("do")
    if under and z > .915 and mine in ("body", "jacket", "trousers"): out.append("mail")
    if skin and .15 < z < .985: out += ["trousers", "hakama"]
    if mine in ("body", "trousers") and z < .30: out.append("boots")
    if inner and z > HOOD(c.x, y) + .03 and (z < 1.55 or FACE(c.x, z) > 1.25 or y > -.03): out.append("hood")
    if mine in ("body", "hood") and z > (1.60 if skin else 1.63): out.append("helmet")
    if (inner or mine == "hood") and (1.265 if mine == "mail" else 1.205) < z < (1.455 if y > .05 else 1.415) and atan2(x, abs(y - .02)) < BREAST(z, 46) - (.2 if mine != "mail" else 0 if y > .05 else .1): out.append("plate_chest")
    if inner and 1.02 < z < 1.172: out.append("plate_waist")
    if mine == "boots" and .022 < z < .080: out.append("plate_shoe" + s)
    if mine == "belt": out.append("plate_waist")
    if mine == "obi": out.append("do")                  # the armour brings its own sash, tied over the cuirass
    if mine == "hakama" and .21 < z < .385 and abs(atan2(x - .089, -(y - .001))) < 1.5: out.append("suneate" + s)
    if mine in ("body", "trousers", "boots"):
        f = atan2(x - .089, -(y - .001))
        if .478 < z < .588 and abs(f) < 1.1: out.append("plate_knee" + s)
        if .17 < z < .41: out.append("plate_greave" + s)
        if .588 < z < .79 and -.68 < f < 1.75: out.append("plate_thigh" + s)
    return out


# ---------------------------------------------------------------- weights
kd_src = None


def grab(o):                                    # weights of the body as a table
    names = [g.name for g in o.vertex_groups]; w = np.zeros((len(o.data.vertices), len(names)))
    for v in o.data.vertices:
        for g in v.groups: w[v.index, g.group] = g.weight
    return names, w


def refine(names, w, pos):
    """Move weight from the library bones to the helper bones, by place along the arm."""
    names = list(names); idx = {n: i for i, n in enumerate(names)}; extra = [n for s in "lr" for n in rig.names(s) if n not in idx]
    for n in extra: idx[n] = len(names); names.append(n)
    w = np.hstack([w, np.zeros((len(w), len(extra)))]); x = np.abs(pos[:, 0]); side = {"l": pos[:, 0] > 0, "r": pos[:, 0] < 0}; jx, ex, wx = abs(J.x), abs(E.x), abs(W.x)
    sm = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    for s in "lr":
        on = side[s]; c = lambda n: idx[f"{n}_{s}"]; a = w[:, c("upperarm")] + w[:, c("lowerarm")]; a = np.where(on, a, 0); w[on, c("upperarm")] = 0; w[on, c("lowerarm")] = 0
        fore = sm(ex - .05, ex + .05); up = a * (1 - fore); lo = a * fore; mid = 2 * np.minimum(up, lo) * .8; up -= mid / 2; lo -= mid / 2
        t = np.clip((x - jx - .03) / (ex - jx - .08), 0, 1) * 2; w[:, c("upperarm")] += up * np.clip(1 - t, 0, 1); w[:, c("armtwist_1")] += up * np.clip(1 - np.abs(t - 1), 0, 1); w[:, c("armtwist_2")] += up * np.clip(t - 1, 0, 1)
        w[:, c("elbow")] += mid; t = np.clip((x - ex - .04) / (wx - ex - .05), 0, 1) * 2; w[:, c("forearm_0")] += lo * np.clip(1 - t, 0, 1); w[:, c("forearm_1")] += lo * np.clip(1 - np.abs(t - 1), 0, 1); w[:, c("forearm_2")] += lo * np.clip(t - 1, 0, 1)
        u, k = w[:, c("upperarm")].copy(), w[:, c("clavicle")].copy(); half = np.where(on, 2 * np.minimum(u, k) * .8, 0); w[:, c("upperarm")] -= half / 2; w[:, c("clavicle")] -= half / 2; w[:, c("shoulder_2")] += half
    z = pos[:, 2]; hz, kz = HEAD["thigh_r"].z, HEAD["calf_r"].z; sz = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((z - a) / (b - a), 0, 1))
    for s in "lr":
        c = lambda n: idx[f"{n}_{s}"]; a = w[:, c("thigh")] + w[:, c("calf")]; w[:, c("thigh")] = 0; low = sz(kz + .05, kz - .05); up = a * (1 - low); lo = a * low; mid = 2 * np.minimum(up, lo) * .8
        up -= mid / 2; w[:, c("calf")] = lo - mid / 2; w[:, c("knee")] += mid; t = np.clip((hz - .06 - z) / (hz - kz - .14), 0, 1) * 2
        w[:, c("thigh")] += up * np.clip(1 - t, 0, 1); w[:, c("thightwist_1")] += up * np.clip(1 - np.abs(t - 1), 0, 1); w[:, c("thightwist_2")] += up * np.clip(t - 1, 0, 1)
    return names, w


def bind(o, names, w):                          # four strongest bones per vertex, then attach
    o.vertex_groups.clear(); keep = np.argsort(-w, 1)[:, :4]; v = np.take_along_axis(w, keep, 1); v[v < .004] = 0; v /= v.sum(1, keepdims=True); groups = {}
    for i in range(len(w)):
        for k, q in zip(keep[i], v[i]):
            if q > 0: groups.setdefault(int(k), []).append((i, float(q)))
    for k, l in groups.items():
        g = o.vertex_groups.new(name=names[k])
        for i, q in l: g.add([i], q, "REPLACE")
    attach(o)


def attach(o):
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.parent = arm; o.matrix_parent_inverse = Matrix(); m = o.modifiers.new("skeleton", "ARMATURE"); m.object = arm


def rigid(o, bone): o.vertex_groups.clear(); o.vertex_groups.new(name=bone).add(range(len(o.data.vertices)), 1, "REPLACE"); return o


def coords(o): a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)


body.modifiers.clear(); body.parent = None; raw_names, raw_w = grab(body); raw_pos = coords(body)
src = body.data.copy()                          # untouched body, the source for cloth shapes and weights
raw_bvh = BVHTree.FromPolygons([Vector(p) for p in raw_pos], [p.vertices[:] for p in src.polygons]); tri = [p.vertices[:] for p in src.polygons]
body.data = body.data.copy(); sub = body.modifiers.new("s", "SUBSURF"); sub.levels = 1; bpy.context.view_layer.objects.active = body; body.select_set(True); bpy.ops.object.modifier_apply(modifier="s")
me = body.data; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=radians(50))
is_joint = [me.materials[p.material_index].name.startswith("M_Joints") for p in me.polygons]; me.materials.clear()
me.materials.append(M["body"]); me.materials.append(M["joint"]); me.polygons.foreach_set("material_index", [int(j) for j in is_joint]); zones(body, lambda c: covers(c, "body"))
n, w = grab(body); bind(body, *refine(n, w, coords(body))); body.name = body.data.name = "body"


# ---------------------------------------------------------------- cloth: the body shape, closed, inflated and cut to size
def apply(o, kind, **kw):
    m = o.modifiers.new("m", kind)
    for k, v in kw.items(): setattr(m, k, v)
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier="m")


def biggest(o):
    bm = bmesh.new(); bm.from_mesh(o.data); left = set(bm.verts); best = []
    while left:
        st = [left.pop()]; isl = list(st)
        while st:
            for e in st.pop().link_edges:
                for v in e.verts:
                    if v in left: left.discard(v); st.append(v); isl.append(v)
        if len(isl) > len(best): best = isl
    best = set(best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in best], context="VERTS"); bm.to_mesh(o.data); bm.free()


def closed_body(grow=.020):
    o = bpy.data.objects.new("base", src.copy()); scene.collection.objects.link(o); o.data.materials.clear()
    apply(o, "REMESH", mode="VOXEL", voxel_size=.007); biggest(o); apply(o, "DISPLACE", strength=grow, mid_level=0); apply(o, "REMESH", mode="VOXEL", voxel_size=.0085); biggest(o); apply(o, "SMOOTH", factor=.5, iterations=14); return o


def flatten(o, seam):
    """Torso cloth laid flat like a tailor does: a front and a back piece, sewn along the sides and shoulders."""
    me = o.data; keep = [tuple(d.uv) for d in me.uv_layers[0].data]
    side = [0 if abs(p.center.x) - seam + .6 * (p.center.z - 1.44) > 0 and p.center.z > 1.25 else (1 if p.center.y < .03 else 2) for p in me.polygons]
    seen = {}
    for p, s in zip(me.polygons, side):
        p.select = s > 0
        for k in p.edge_keys: seen.setdefault(k, set()).add(s)
    for e in me.edges: e.use_seam = len(seen.get(e.key, ())) > 1
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE"); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0, iterations=40); bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.array([d.uv[:] for d in me.uv_layers[0].data]); co = coords(o)
    for s in (1, 2):
        L = [i for p, q in zip(me.polygons, side) if q == s for i in p.loop_indices]; V = [me.loops[i].vertex_index for i in L]; a = uv[L]; a3 = a2 = 0
        for p, q in zip(me.polygons, side):
            if q == s: a3 += p.area; t = uv[list(p.loop_indices)]; a2 += abs(sum(t[i - 1][0] * t[i][1] - t[i][0] * t[i - 1][1] for i in range(len(t)))) / 2
        a = (a - a.mean(0)) * sqrt(a3 / a2); P = co[V] - co[V].mean(0); z = (a * P[:, 2:3]).sum(0); t = atan2(z[0], z[1]); R = np.array([[cos(t), sin(t)], [-sin(t), cos(t)]]); a = a @ R
        if (a[:, 0] * P[:, 0]).sum() * (1 if s == 1 else -1) < 0: a[:, 0] *= -1
        for i, q in zip(L, a): keep[i] = tuple(q)
        print("NOTE", o.name, "panel", s, "size", np.ptp(a, 0).round(3))
    me.uv_layers[0].data.foreach_set("uv", np.array(keep, np.float32).ravel())


def cloth_weights(o):
    pos = coords(o); w = np.zeros((len(pos), len(raw_names)))          # weights: nearest place on the body, then smoothed over the cloth
    for i, p in enumerate(pos):
        h = raw_bvh.find_nearest(Vector(p)); t = tri[h[2]]; d = [1 / max((h[0] - Vector(raw_pos[k])).length, 1e-5) for k in t]
        for k, q in zip(t, d): w[i] += raw_w[k] * q / sum(d)
    for k, nme in enumerate(raw_names):                               # fingers, head and feet never pull on cloth
        if nme.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"): w[:, raw_names.index("hand_" + nme[-1])] += w[:, k]; w[:, k] = 0
    ed = np.array([e.vertices[:] for e in o.data.edges]); deg = np.bincount(ed.ravel(), minlength=len(pos))[:, None].clip(1)
    for _ in range(14): acc = np.zeros_like(w); np.add.at(acc, ed[:, 0], w[ed[:, 1]]); np.add.at(acc, ed[:, 1], w[ed[:, 0]]); w = w * .4 + acc / deg * .6
    w /= w.sum(1, keepdims=True); hand = [raw_names.index("hand_l"), raw_names.index("hand_r")]
    for q, s in zip(hand, "lr"): w[:, raw_names.index("lowerarm_" + s)] += w[:, q]; w[:, q] = 0          # cuffs stay on the forearm
    return w, pos


def inflate(o, grow):
    if not callable(grow): apply(o, "DISPLACE", strength=grow, mid_level=0); return
    me = o.data; p = [v.co + v.normal * grow(v.co) for v in me.vertices]
    for v, q in zip(me.vertices, p): v.co = q


def cut(bm, p, nrm):
    """Cut the cloth. Either a flat plane, or p = axis number and nrm = function giving the height of a curved cut along that axis."""
    bent = isinstance(p, tuple) and len(p) == 2; k, side = p if bent else (0, 0)
    if bent:
        for v in bm.verts: v.co[k] -= nrm(v.co)          # bend the cloth so the cut is flat, cut, bend it back
        n = [0, 0, 0]; n[k] = side
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0) if bent else p, plane_no=n if bent else nrm, clear_outer=True)
    if bent:
        for v in bm.verts: v.co[k] += nrm(v.co)


def hems(bm):
    loops = []; left = {e for e in bm.edges if e.is_boundary}
    while left:
        e = left.pop(); a, v = e.verts; loop = [a]
        while v is not a:
            loop.append(v); nx = next((q for q in v.link_edges if q in left), None)
            if not nx: break
            left.discard(nx); v = nx.other_vert(v)
        if len(loop) > 12: loops.append([q.co.copy() for q in loop])
    return loops


def rims(loops, r, material):
    out = []
    for l in loops:
        for _ in range(6): l = [(l[i - 1] + l[i] * 2 + l[(i + 1) % len(l)]) / 4 for i in range(len(l))]
        out.append(tube("rim", l[::2], r, material, closed=True, seg=8))
    return out


def garment(name, grow, cuts, seam, material, hem, piece, rim=.0042, rimmat=None):
    """grow: distance from the closed, already 20 mm inflated body. cuts: (point, normal) keeps the side against the normal."""
    o = base.copy(); o.data = base.data.copy(); scene.collection.objects.link(o); inflate(o, grow); apply(o, "SMOOTH", factor=.5, iterations=4)
    bm = bmesh.new(); bm.from_mesh(o.data)
    for p, nrm in cuts: cut(bm, p, nrm)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, .03, 0), plane_no=(0, 1, 0))
    for s in (1, -1): g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(s * seam, 0, 1.44), plane_no=(s, 0, .6))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.normal_update()
    loops = hems(bm)
    uv = bm.loops.layers.uv.verify(); rs = .06 * 4; rt = .06 * 14
    for f in bm.faces:
        c = f.calc_center_median(); s = 1 if c.x > 0 else -1; sleeve = abs(c.x) - seam + .6 * (c.z - 1.44) > 0 and c.z > 1.25
        if sleeve: ang = lambda p: atan2(p.y - .067, p.z - 1.441); wide, v_of = hem[0], lambda p: abs(p.x)
        else: ang = lambda p: atan2(p.x, -(p.y - .02)); wide, v_of = hem[1], lambda p: p.z
        a0 = ang(c)
        for l in f.loops: a = ang(l.vert.co); a += 2 * pi * round((a0 - a) / (2 * pi)); l[uv].uv = (a / (2 * pi) * wide, v_of(l.vert.co))
    bm.to_mesh(o.data); bm.free(); me = o.data; me.materials.append(material); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.uv_layers[0].name = "UVMap"
    me.polygons.foreach_set("material_index", [0] * len(me.polygons)); flatten(o, seam)
    o = join(name, [o] + rims(loops, rim, rimmat or (M["bind"] if piece == "linen" else M["leather"])))
    w, pos = cloth_weights(o); zones(o, lambda c: covers(c, name)); bind(o, *refine(raw_names, w, pos)); return o


base = closed_body()
jacket = garment("jacket", -.011, [((0, 0, .935), (0, 0, -1)), ((2, 1), lambda c: NECK(c.x, c.y)), ((.712, 0, 0), (1, 0, 0)), ((-.712, 0, 0), (-1, 0, 0))], .165, M["linen"], (.06 * 5, .06 * 17), "linen")
mail = garment("mail", -.0045, [((0, 0, .885), (0, 0, -1)), ((2, 1), lambda c: NECK(c.x, c.y, .012)), ((.385, 0, 0), (1, 0, 0)), ((-.385, 0, 0), (-1, 0, 0))], .165, M["mail"], (.044 * 13, .044 * 24), "mail", .0036)
exec(open(f"{HERE}/wear.py").read())            # trousers, boots, hood, belt
exec(open(f"{HERE}/japan_wear.py").read())      # kosode, hakama, tabi, obi
bpy.data.objects.remove(base)
exec(open(f"{HERE}/plate.py").read())           # the armour of the right arm: plates = {name: object}
exec(open(f"{HERE}/harness.py").read())         # helmet, chest, waist, right leg; then both sides

exec(open(f"{HERE}/weapons.py").read())         # sword, axe, mace, halberd, shield
exec(open(f"{HERE}/japan.py").read())           # samurai armour, katana, swords at the hip

# ---------------------------------------------------------------- clips, save, export
B = solid.Body(arm); moves.solids(arm, B, LOOPS); moves.halberd(arm, B, LOOPS); moves.katana(arm, B)
for n in [a.name for a in bpy.data.actions]:
    info = rig.bake(arm, bpy.data.actions[n], n.removesuffix(" shield") in LOOPS); print("CLIP", n, "hinge", info["r"][0].min(), info["r"][0].max(), "forearm twist", info["r"][1].min(), info["r"][1].max())
arm.animation_data_clear()
for b in arm.pose.bones: b.matrix_basis.identity()
pieces = [body, jacket, mail, *wear, *jwear, *plates.values(), *weapons]
for o in pieces:                                # texture size goes into the UVs, so engines need no tiling settings
    uv = o.data.uv_layers[0].data
    for p in o.data.polygons:
        k = o.data.materials[p.material_index].get("tile", 1)
        for i in p.loop_indices: uv[i].uv = uv[i].uv / k
for o in pieces: print("TRIS", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), [m.name for m in o.data.materials])
rig.use(arm, bpy.data.actions["Idle"]); scene.frame_start, scene.frame_end = map(int, bpy.data.actions["Idle"].frame_range); scene.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=f"{HERE}/knight.blend", compress=True)


def export(name, objs, clips):
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, *objs): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/assets/{name}.glb", export_format="GLB", use_selection=True, export_animations=clips, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False, export_image_format="AUTO", export_yup=True)


if "noexport" not in sys.argv:
    export("knight", pieces, True)
    for o in pieces: export(o.name, [o], False)
print("DONE")
