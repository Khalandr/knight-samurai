"""The plate arm (right arm), run inside build.py. Every plate is rigid: it follows exactly one bone.

Shoulder and elbow plates are parts of balls around the joint, each a little smaller than the one above it,
so they can slide over each other at any angle without touching. Angle f goes round the arm:
0 = up in T-pose (the outside of a hanging arm), 90 = front, 180 = armpit side, 270 = back."""
D = radians; ST, BR, LE = M["steel"], M["brass"], M["leather"]; AY, AZ = .067, 1.441; plates = {}; bag = []
grid = lambda s, f, r, dy=0, dz=0: Vector((J.x - s, AY + dy - r * sin(f), AZ + dz + r * cos(f)))


def put(o, bone): rigid(o, bone); bag.append(o); return o


def plate(bone, fn, nu, nv, size, mid, edges="", trim=ST, r=.0021, material=ST, closed=False, rivets=(), thick=.0016):
    """One plate. edges: which borders get a rolled edge (a, b = start and end of v; c, d = start and end of u)."""
    o, P, N_ = shell("p", fn, nu, nv, material, thick, closed, size, mid); put(o, bone); n = len(P[0])
    sides = {"a": ([(i, 0) for i in range(n)], closed), "b": ([(i, nv) for i in range(n)], closed), "c": ([(0, j) for j in range(nv + 1)], False), "d": ([(n - 1, j) for j in range(nv + 1)], False)}
    if edges == "all": l = sides["a"][0] + sides["d"][0][1:] + sides["b"][0][::-1][1:] + sides["c"][0][::-1][1:-1]; put(tube("edge", [P[j][i] - N_[i, j] * .0004 for i, j in l], r, trim, True, seg=8), bone)
    else:
        for e in edges: l, c = sides[e]; put(tube("edge", [P[j][i] - N_[i, j] * .0004 for i, j in l], r, trim, c, seg=8), bone)
    for u, v in rivets: i, j = round(u * nu), round(v * nv); put(rivet(P[j][i], N_[i, j], BR), bone)
    return P


def done(name):
    global bag
    plates[name] = join("plate_" + name, bag); attach(plates[name]); bag = []


# how thick the clothed arm is: a smooth oval around jacket (and mail) at each place, never smaller than the cloth
cloth = []
for o in (jacket, mail): cloth.append(BVHTree.FromPolygons([Vector(p) for p in coords(o)], [p.vertices[:] for p in o.data.polygons]))


def oval(s):
    f = np.arange(0, 2 * pi, pi / 18); rad = []
    for a in f:
        d = Vector((0, -sin(a), cos(a))); b = .03
        for k, t in enumerate(cloth):
            if k and s > .10: continue
            h = t.ray_cast(grid(s, 0, 0) + d * .13, -d, .13)
            if h[0]: b = max(b, .13 - h[3])
        rad.append(b)
    rad = np.array(rad); A = np.column_stack([np.ones_like(f), np.cos(f), np.sin(f), np.cos(2 * f), np.sin(2 * f)]); c = np.linalg.lstsq(A, rad, rcond=None)[0]; c[0] += max(0, (rad - A @ c).max()); return c


SS = np.linspace(.05, .50, 46); OV = np.array([oval(s) for s in SS]); k = np.array([1, 3, 5, 3, 1]) / 13
for i in range(5): OV[:, i] = np.convolve(np.pad(OV[:, i], 2, "edge"), k, "valid")


def wrap(s, f, gap):
    c = [np.interp(s, SS, OV[:, i]) for i in range(5)]; return c[0] + c[1] * cos(f) + c[2] * sin(f) + c[3] * cos(2 * f) + c[4] * sin(2 * f) + gap


wrapd = lambda f: (f + pi) % (2 * pi) - pi
ridge = lambda f, w: exp(-(wrapd(f) / w) ** 2)

# ---------------------------------------------------------------- shoulder: five shells around the shoulder joint
def ball(R, a0, a1, f1, cusp=0., bulge=None):
    def fn(u, v):
        f = D(-f1 + 2 * f1 * u); lo = a0 - cusp * exp(-(f / .22) ** 2); a = D(lo + (a1 - lo) * v); r = R + (bulge(f, v) if bulge else 0)
        return (J.x - r * cos(a), AY - r * sin(a) * sin(f), AZ + r * sin(a) * cos(f))
    return fn


for i, (R, a0, a1, f1) in enumerate([(.1195, 52, 78, 104), (.1230, 58, 85, 106), (.1265, 64, 92, 108), (.1300, 71, 99, 109)]):
    plate(f"shoulder_{4 - i}_r", ball(R, a0, a1, f1, 5), 44, 8, (.38, .045), J, "acd", ST, .0017, rivets=[(.03, .45), (.97, .45), (.5, .62)])
flute = lambda f, v: .0035 * sin(pi * min(1, v * 1.15)) * (.5 + .5 * cos(f * 7)) ** 2 * (1 if abs(f) < 1.5 else 0) + .008 * sin(pi * v) ** 1.5 * exp(-(f / .9) ** 2)
plate("shoulder_0_r", ball(.1345, 78, 119, 104, 6, flute), 88, 22, (.45, .10), J, "all", BR, .0030, rivets=[(.09 + .82 * k / 8, .12) for k in range(9)])
done("shoulder")

# ---------------------------------------------------------------- upper arm: a tube that turns with the elbow
RING = np.array([max(wrap(s, a, 0) for a in np.arange(0, 2 * pi, pi / 18)) for s in SS])
EL, WR = J.x - E.x, J.x - W.x
TUBE, LAME, COUTER = .1160, .0880, .0925        # balls the arm tubes must stay inside (shoulder), outside and inside (elbow)


def raw_r(s, f, gap=.0042):
    r = wrap(s, f, gap); n = max(1 - smooth((s - .085) / .06), smooth((s - EL - .075) / .075)); r = r * (1 - n) + (np.interp(s, SS, RING) + gap) * n
    if s < .15: r = min(r, sqrt(TUBE ** 2 - min(s, .084) ** 2) + .25 * max(0, s - .084))
    d = abs(s - EL)
    if d < LAME: r = max(r, sqrt(LAME ** 2 - d * d))
    return min(r, sqrt(COUTER ** 2 - min(d, .058) ** 2) + .35 * max(0, d - .058))


TS = np.linspace(.04, .54, 126); TF = np.linspace(0, 2 * pi, 73); TR = np.array([[raw_r(s, f) for f in TF] for s in TS]); k = np.exp(-(np.arange(-9, 10) * .004 / .010) ** 2)
TR = np.array([np.convolve(np.pad(c, 9, "edge"), k / k.sum(), "valid") for c in TR.T]).T         # no dents


def tube_r(s, f, gap=0, ridge_=0):
    i = min(max((s - .04) / .004, 0), 124.999); j = (f % (2 * pi)) / (2 * pi) * 72; a, b = int(i), min(int(j), 71); p, q = i - a, j - b
    return (TR[a, b] * (1 - q) + TR[a, b + 1] * q) * (1 - p) + (TR[a + 1, b] * (1 - q) + TR[a + 1, b + 1] * q) * p + ridge_ * smooth((s - .08) / .04) * smooth((WR - .10 - s) / .06)


def sleeve(s0, s1, gap, cut0=0, cut1=0, spine=.0035, pit=0):
    def fn(u, v):
        f = 2 * pi * u; front = exp(-((wrapd(f - pi / 2)) / .85) ** 2); a, b = s0 + cut0 * front, s1 - cut1 * front; a += .055 * exp(-((wrapd(f - pi)) / .8) ** 2) * pit; s = a + (b - a) * v
        return grid(s, f, tube_r(s, f, gap, sin(pi * v) ** .5 * (spine * ridge(f, .10) + spine * .5 * (ridge(f - .42, .09) + ridge(f + .42, .09)))))
    return fn


axis = lambda p: Vector((p.x, AY, AZ))


def straps(bone, at, gap, tubefn=None):
    for s in at:
        band = lambda u, v, s=s: grid(s - .0075 + .015 * v, D(112 + 136 * u), tube_r(s, D(112 + 136 * u), gap) + .0030)
        plate(bone, band, 20, 2, (.17, .015), axis, material=LE, thick=.0022)
        c = D(150); n = Vector((0, -sin(c), cos(c))); o = grid(s, c, tube_r(s, c, gap) + .0052); x = Vector((1, 0, 0)); y = n.cross(x); R = [o + x * a + y * b for a, b in ((-.0105, -.008), (.0105, -.008), (.0105, .008), (-.0105, .008))]
        put(tube("buckle", [R[i].lerp(R[(i + 1) % 4], t) for i in range(4) for t in (.12, .5, .88)], .0016, BR, True, seg=8), bone); put(tube("pin", [o + y * -.009, o + y * .010], .0012, BR), bone)
        for a in (112, 248): a = D(a); put(rivet(grid(s, a, tube_r(s, a, gap) + .003), (0, -sin(a), cos(a)), BR), bone)


plate("armtwist_2_r", sleeve(.052, EL - .042, .0045, 0, .065, pit=1), 72, 20, (.42, .18), axis, "ab", BR, .0024, closed=True)
straps("armtwist_2_r", (.115, .180), .0045); done("upperarm")

# ---------------------------------------------------------------- elbow: slices of a ball that meet at the hinge, like an orange
def slice_(R, p0, p1, e, bulge=None):
    def fn(u, v):
        q = D(-e + 2 * e * u); p = D(p0 + (p1 - p0) * v); r = R + (bulge(q, v) if bulge else 0); return (E.x - r * cos(q) * sin(p), E.y + r * cos(q) * cos(p), AZ + r * sin(q))
    return fn


EC = Vector((E.x, E.y, AZ))
plate("elbow_a_r", slice_(.0790, -67, 8, 84), 40, 8, (.24, .07), EC, "cd", ST, .0015); plate("elbow_b_r", slice_(.0816, -8, 67, 84), 40, 8, (.24, .07), EC, "cd", ST, .0015)
tip = lambda q, v: .017 * exp(-((v - .5) / .20) ** 2 - (q / .42) ** 2) + .0025 * exp(-((v - .5) / .07) ** 2) * cos(q) ** 2
plate("elbow_r", slice_(.0970, -37, 37, 86, tip), 60, 28, (.27, .14), EC, "ab", BR, .0027, rivets=[(x, y) for x in (.2, .35, .65, .8) for y in (.13, .87)])


def fan(u, v):
    t = 2 * pi * u; front = .5 - .5 * sin(t); R = (.044 + .016 * front) * (1 + .035 * cos(12 * t)); q = .006 + (R - .006) * v
    return (E.x + q * cos(t), E.y + q * sin(t), AZ + sqrt(.1000 ** 2 - q * q * .92) + .0016 * v * cos(12 * t) + .004 * front * v ** 3)


plate("elbow_r", fan, 96, 10, (.4, .07), lambda p: p - Vector((0, 0, 1)), "b", BR, .0024, closed=True)
put(rivet((E.x, E.y, AZ + .0990), (0, 0, 1), BR, .011), "elbow_r")
put(rivet((E.x, E.y, AZ - .0960), (0, 0, -1), BR, .010), "elbow_r"); done("elbow")

# ---------------------------------------------------------------- forearm
plate("forearm_0_r", sleeve(EL + .042, WR - .084, .0040, .065, 0), 72, 18, (.40, .16), axis, "ab", BR, .0024, closed=True)
straps("forearm_0_r", (EL + .105,), .0040); done("forearm")

# ---------------------------------------------------------------- gauntlet
HY, HZ = -.011, -.008


def cuff(u, v):
    f = 2 * pi * u; s = WR - .112 + .108 * v; w = smooth((v - .28) / .72); a = tube_r(min(s, WR - .086), f, .004) + .0110 + .004 * (1 - v) ** 3; ry_, rz = .0600, .0440; b = 1 / sqrt((sin(f) / ry_) ** 2 + (cos(f) / rz) ** 2)
    return grid(s, f, a * (1 - w) + b * w + .0022 * sin(pi * v) * max(0, cos(f * 9)) ** 2, HY * w, HZ * w)


plate("cuff_0_r", cuff, 108, 16, (.40, .11), axis, "a", BR, .0028, closed=True, rivets=[(k / 12, .13) for k in range(12)])
put(tube("edge", [cuff(k / 72, 1) for k in range(72)], .0019, ST, True), "cuff_0_r")
WC = Vector((W.x, AY + HY, AZ + HZ))


body_bvh = BVHTree.FromPolygons([Vector(p) for p in raw_pos], tri)


def over(fn, gap):                              # lift a plate wherever the hand would come through
    def g(u, v):
        p = Vector(fn(u, v)); a = HC(p); d = p - a; n = d.normalized(); h = body_bvh.ray_cast(a + n * .12, -n, .12); return a + n * max(d.length, (.12 - h[3] + gap) if h[0] else 0)
    return g


HC = lambda p: Vector((p.x, .066, AZ - .02))


def band(Ry, Rz, a0, a1, f1): return lambda u, v: (lambda a, f: (WC.x - Rz * cos(a), WC.y - Ry * sin(a) * sin(f), WC.z + Rz * sin(a) * cos(f)))(D(a0 + (a1 - a0) * v), D(-f1 + 2 * f1 * u))


plate("cuff_1_r", over(band(.0570, .0410, 56, 104, 92), .0085), 32, 6, (.14, .03), WC, "a", ST, .0015); plate("cuff_2_r", over(band(.0545, .0385, 34, 84, 90), .0062), 32, 6, (.14, .03), WC, "a", ST, .0015)


def back(u, v):
    f = D(-78 + 156 * u); x = W.x - .020 - .094 * v; cy = .057 + .014 * smooth(v); hw = .0475 + .0025 * smooth(v); hz = .0330 - .0055 * v
    return (x, cy - hw * sin(f), AZ - .008 + hz * cos(f) + .0020 * smooth(v * 1.4) * cos((f + .12) * 5.2) * cos(f))


plate("hand_r", over(back, .0042), 48, 14, (.13, .10), HC, "bcd", ST, .0016, rivets=[(.1, .12), (.9, .12), (.5, .12)])


def knuckle(u, v):
    f = D(-72 + 144 * u); k = sin(pi * v); cy = .071; return (W.x - .106 - .030 * v, cy - .0485 * sin(f), AZ - .008 + (.0290 + .0070 * k + .0030 * k * cos(f * 7.2 + .6)) * cos(f))


plate("hand_r", over(knuckle, .0050), 48, 10, (.12, .03), HC, "ab", BR, .0016)
for fi, r0 in (("index", .0132), ("middle", .0136), ("ring", .0132), ("pinky", .0120), ("thumb", .0150)):
    for k in (1, 2, 3):
        b = f"{fi}_0{k}_r"; a, z = HEAD[b], HEAD[f"{fi}_0{k + 1}_r"] if k < 3 else HEAD[f"{fi}_04_leaf_r"]; d = (z - a).normalized(); L = (z - a).length; up = Vector((0, 0, 1)) if fi != "thumb" else Vector((-.35, -.1, 1)); up = (up - d * up.dot(d)).normalized(); sd = d.cross(up); r = r0 - .0011 * (k - 1)
        def scale(u, v, a=a, d=d, L=L, up=up, sd=sd, r=r, k=k):
            f = D(-98 + 196 * u); t = -.005 + (L + (.004 if k < 3 else .005)) * v; q = r * (1 + .10 * exp(-((v - .12) / .12) ** 2)) * (1 if k < 3 else sqrt(max(.02, 1 - max(0, (v - .55) / .47) ** 2))); return a + d * t + up * (q * cos(f) + .0010 * ridge(f, .25)) + sd * q * sin(f)
        if fi == "thumb" and k == 1: continue
        plate(b, scale, 18, 9, (.03, .03), lambda p, a=a, d=d: a + d * (p - a).dot(d), "a", ST, .0011, thick=.0010)
from mathutils.kdtree import KDTree
raw_bvh_v = KDTree(len(raw_pos)); [raw_bvh_v.insert(Vector(p), i) for i, p in enumerate(raw_pos)]; raw_bvh_v.balance()
# leather glove under the plates: the hand itself, a little thicker, bent like skin
g = bpy.data.objects.new("glove", src.copy()); scene.collection.objects.link(g); bm = bmesh.new(); bm.from_mesh(g.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().x > -.700], context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.normal_update()
for v in bm.verts: v.co += v.normal * .0012
bm.to_mesh(g.data); bm.free(); g.data.materials.clear(); g.data.materials.append(LE)
for p in g.data.polygons: p.material_index = 0
while len(g.data.uv_layers): g.data.uv_layers.remove(g.data.uv_layers[0])
l = g.data.uv_layers.new(name="UVMap")
for p in g.data.polygons:
    for i in p.loop_indices: c = g.data.vertices[g.data.loops[i].vertex_index].co; l.data[i].uv = (c.x, c.y)
g.data.polygons.foreach_set("use_smooth", [True] * len(g.data.polygons)); pos = coords(g); w = np.array([raw_w[raw_bvh_v.find(Vector(p))[1]] for p in pos]); bind(g, *refine(raw_names, w, pos)); bag.append(g); done("gauntlet")
