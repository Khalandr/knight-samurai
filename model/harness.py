"""The rest of the armour, run inside build.py after plate.py. Right leg first; left arm and leg are mirrored at the end."""
DK = M["joint"]; T_body = BVHTree.FromPolygons([Vector(p) for p in raw_pos], tri); skin = [T_body, T_hood]

# ---------------------------------------------------------------- helmet: skull, brow and face plate with an eye slit between them
HC_ = Vector((0, -.004, 1.690)); ball3 = lambda q, e: Vector((-sin(q) * cos(e), -cos(q) * cos(e), sin(e))); hout = lambda p: p - HC_
brow = lambda q: smooth((abs(q) - D(65)) / D(10))               # 0 over the face, 1 over the ears and neck


def skull_ray(u, v): q = D(360 * u - 180); e0 = D(17) - D(17 + 47) * brow(q); return HC_, ball3(q, e0 + (D(89.3) - e0) * v)


comb = lambda u, v: .0055 * exp(-(sin(D(360 * u - 180)) / .13) ** 2) * (1 - .5 * v) + .016 * smooth((v - .55) / .45) ** 2
skull_fn = fit(skull_ray, 144, 30, skin, .0065, True, comb, su=7, sv=3); plate("Head", skull_fn, 144, 30, (.7, .25), hout, "a", ST, .0016, closed=True); put(rivet(skull_fn(0, 1), (0, 0, 1), BR, .010), "Head")


def face_ray(e0, e1, w): return lambda u, v: (HC_, ball3(D(-w + 2 * w * u), D(e0 + (e1 - e0) * v)))


def snout(e0, e1, w):
    def add(u, v): q = D(-w + 2 * w * u); e = e0 + (e1 - e0) * v; return .030 * exp(-(q / .55) ** 2) * exp(-((e + 14) / 22) ** 2) + .007 * exp(-(q / .10) ** 2) * smooth((e + 48) / 25)
    return add


low = fit(face_ray(-47, -1.5, 80), 72, 22, skin, .0125, False, snout(-47, -1.5, 80), su=6, sv=3); P = plate("Head", low, 72, 22, (.35, .14), hout, "all", BR, .0024)
top = fit(face_ray(5.5, 25, 80), 72, 10, skin, .0155, False, snout(5.5, 25, 80), su=6, sv=3); plate("Head", top, 72, 10, (.35, .05), hout, "ab", BR, .0024, rivets=[(k / 8, .62) for k in range(1, 8) if k != 4])
for s in (-1, 1):                                # breathing holes on both cheeks, hinge bosses
    for i in range(4):
        for j in range(5 - (i + 1) // 2):
            u, v = .5 + s * (.075 + .042 * i), .26 + .10 * j + .05 * (i % 2); p = low(round(u * 72) / 72, round(v * 22) / 22); n = (low(round(u * 72) / 72 + 1 / 72, round(v * 22) / 22) - low(round(u * 72) / 72 - 1 / 72, round(v * 22) / 22)).cross(low(round(u * 72) / 72, round(v * 22) / 22 + 1 / 22) - low(round(u * 72) / 72, round(v * 22) / 22 - 1 / 22)); n *= 1 if n.dot(hout(p)) > 0 else -1
            o = rivet(p, n, DK, .0040); put(o, "Head")
            for vtx in o.data.vertices: h = (vtx.co - p).dot(n.normalized()); vtx.co -= n.normalized() * (h * .8 - .0022)
    put(rivet(HC_ + ball3(D(s * 76), D(2)) * ((top(0 if s < 0 else 1, 0) - HC_).length + .002), ball3(D(s * 76), 0), BR, .017), "Head")
inner = fit(lambda u, v: (HC_, ball3(D(360 * u - 180), D(-30 + 80 * v))), 48, 12, skin, -.010, True, su=3); put(shell("liner", inner, 48, 12, DK, .0008, True, mid=hout)[0], "Head"); done("helmet"); plates["helmet"].name = plates["helmet"].data.name = "helmet"

# ---------------------------------------------------------------- breastplate and backplate, one piece that follows the chest
CZ = lambda z: Vector((0, .02, z)); spread = BREAST


def torso_ray(side, z0, z1, top): return lambda u, v: (CZ(z0 + (z1 - z0) * v), ((lambda q: (-sin(q), -side * cos(q), 0))((2 * u - 1) * spread(z0 + (z1 - z0) * v, top))))


def scoop(ray, deep):                            # the neckline dips in the middle
    return lambda u, v: (lambda o, d: (o - Vector((0, 0, deep * smooth((v - .5) / .5) * (1 - smooth(abs(2 * u - 1) / .85)))), d))(*ray(u, v))


def chest_add(u, v): q = (2 * u - 1) * 1.65; return .020 * sin(pi * min(1, v * 1.05)) ** .8 * max(0, cos(q)) ** 1.5 + .008 * exp(-(q / .09) ** 2) * sin(pi * v) ** .6 + .0025 * sin(pi * v) * (.5 + .5 * cos(q * 11)) ** 3 * exp(-(q / .9) ** 2) + .015 * (1 - v) ** 5 + .006 * v ** 10


def back_add(u, v): q = (2 * u - 1) * 1.65; return -.006 * exp(-(q / .16) ** 2) * sin(pi * v) + .013 * (1 - v) ** 5 + .004 * v ** 10


TM = [T_mail, T_hood]
front_fn = fit(scoop(torso_ray(1, 1.168, 1.470, 46), .040), 88, 34, TM, .0085, False, chest_add, su=7, sv=4); plate("chest", front_fn, 88, 34, (.55, .28), outward, "all", BR, .0034, rivets=[(x, .93) for x in (.12, .3, .7, .88)])
back_fn = fit(scoop(torso_ray(-1, 1.168, 1.478, 46), .018), 80, 30, TM, .0055, False, back_add, su=7, sv=4); plate("chest", back_fn, 80, 30, (.5, .28), outward, "all", BR, .0028)
for s in (-1, 1):                                # shoulder straps
    over_ = lambda u, v, s=s: ((s * (.072 + .026 * v), .015, 1.36), (0, -sin(D(64 - 130 * u)), cos(D(64 - 130 * u)))); f_ = fit(over_, 22, 3, TM, .0050, False, lambda u, v: .0185 * abs(2 * u - 1) ** 1.5, su=3)
    plate("chest", f_, 22, 3, (.22, .026), lambda p: Vector((0, 0, 1)), material=LE, thick=.0026)
    for u in (0, 1): put(rivet(f_(u, 1 / 3) , (0, -1 + 2 * u, .5), BR, .0055), "chest")
    for z in (1.205, 1.245):                     # buckled sides
        a = [CZ(z) + Vector((s * sin(q), -cos(q), 0)) * (front_fn(0 if s < 0 else 1, (z - 1.168) / .302) - CZ(z)).length * 1.012 for q in (D(80), D(88), D(96), D(104))]; put(tube("strap", a, .0040, LE), "chest"); put(rivet(a[1], (s, 0, 0), BR, .0055), "chest")
done("chest")

# ---------------------------------------------------------------- waist: a ring that bends with the body, two hip plates, a thigh plate on each leg
ring_fn = fit(around(1.176, 1.090), 96, 8, TM[:1], .0005, True, lambda u, v: -.0045 * (1 - v) ** 2, su=6, sv=3); plate("waist", ring_fn, 96, 8, (.8, .09), outward, "b", ST, .0018, closed=True)


def hem_z(q): l = exp(-((abs(q) - D(38)) / .42) ** 2); return .990 + .030 * l - .035 * smooth((abs(q) - 1.1) / .9)


def skirt(z0, low_):
    def ray(u, v): q = (2 * pi * u + pi) % (2 * pi) - pi; z = z0 + (low_(q) - z0) * v; return CZ(z), (-sin(q), -cos(q), 0)
    return ray


plate("pelvis", fit(skirt(1.106, lambda q: 1.040), 96, 8, TM[:1], .0085, True, lambda u, v: .004 * v ** 2, su=6, sv=3), 96, 8, (.8, .07), outward, "ab", ST, .0019, closed=True, rivets=[(k / 16, .2) for k in range(16)])
plate("pelvis", fit(skirt(1.056, hem_z), 96, 10, TM[:1], .0165, True, lambda u, v: .008 * v ** 2, su=6, sv=3), 96, 10, (.8, .10), outward, "b", BR, .0030, closed=True, rivets=[(k / 16, .15) for k in range(16)])

LX = HEAD["thigh_r"].x; K = HEAD["calf_r"]; lout = lambda p: Vector((p.x - LX, p.y - LEG(p.z).y, 0)); leg_dir = lambda f: (-sin(f), -cos(f), 0); SQ = .72
hang_ = lambda u, v: (lambda z, f: (Vector((LX, LEG(z).y, z)), leg_dir(f)))(1.000 - (.185 - .02 * cos(2 * pi * u)) * v, D(-38 + 138 * u) * (1 - .18 * v ** 3) + D(5) * v ** 3)
TL = [T_mail, T_trousers]; tas = []
for s, b in ((1, "hip_r"), (-1, "hip_l")):
    f_ = fit(hang_, 40, 20, TL, .0040, False, lambda u, v: .0115 * smooth(v * 1.3) + .0035 * sin(pi * v) * (.5 + .5 * cos((u - .5) * 22)) ** 2 + .003 * v ** 4, su=4, sv=3); g_ = (lambda u, v, f_=f_: f_(u, v)) if s > 0 else (lambda u, v, f_=f_: Vector((-f_(u, v).x, *f_(u, v)[1:]))); m_ = lout if s > 0 else (lambda p: Vector((p.x + LX, p.y, 0)))
    plate(b, g_, 40, 20, (.25, .19), m_, "bcd", BR, .0026, rivets=[(.15, .22), (.5, .22), (.85, .22)])
done("waist")

# ---------------------------------------------------------------- leg. f: 0 front, 90 outside, 180 back, 270 inside
KLAME, KCAP = .0965, .1015


def knee_gap(z, f, r):                          # near the knee the tubes stay between two egg shapes the knee plates run on
    d = abs(z - K.z); q = cos(f) ** 2 + (sin(f) / SQ) ** 2
    if d < KLAME: r = max(r, sqrt((KLAME ** 2 - d * d) / q))
    return min(r, sqrt((KCAP ** 2 - min(d, .060) ** 2) / q) + .45 * max(0, d - .060))


def leg_ray(z0, z1, f0, f1):
    def g(u, v): f = D(f0 + (f1 - f0) * u); a, b = z0(f), z1(f); z = a + (b - a) * v; return z, f
    ray = lambda u, v: (lambda z, f: (Vector((LX, LEG(z).y, z)), leg_dir(f)))(*g(u, v)); return ray, lambda u, v, r: knee_gap(*g(u, v), r)


TT = [T_trousers, T_boots]
ray, cl = leg_ray(lambda f: .828 + .018 * sin(f), lambda f: K.z + .041, -62, 132); ridge_f = lambda c, w: lambda u, v: .0045 * exp(-((u - c) / w) ** 2) * sin(pi * v) ** .6
plate("thightwist_2_r", fit(ray, 56, 26, [T_trousers], .0035, False, ridge_f(.36, .05), cl, su=5, sv=3), 56, 26, (.33, .27), lout, "all", BR, .0026, rivets=[(x, .10) for x in (.12, .5, .88)])
for z in (.765, .665):                           # straps behind the thigh
    b_ = lambda u, v, z=z: (Vector((LX, LEG(z).y, z - .010 + .020 * v)), leg_dir(D(122 + 188 * u))); plate("thightwist_2_r", fit(b_, 26, 2, [T_trousers], .0022, su=4), 26, 2, (.25, .02), lout, material=LE, thick=.0022)
done("thigh")


def egg(R, p0, p1, e, bulge=None):
    def fn(u, v): q = D(-e + 2 * e * u); p = D(p0 + (p1 - p0) * v); r = R + (bulge(q, v) if bulge else 0); return (K.x - SQ * R * sin(q), K.y - r * cos(q) * cos(p), K.z - r * cos(q) * sin(p))
    return fn


plate("knee_a_r", egg(.0880, -70, 12, 84), 40, 8, (.24, .10), K, "cd", ST, .0015); plate("knee_b_r", egg(.0908, -12, 70, 84), 40, 8, (.24, .10), K, "cd", ST, .0015)
plate("knee_r", egg(.1060, -38, 38, 86, lambda q, v: .013 * exp(-((v - .5) / .24) ** 2 - (q / .5) ** 2) + .003 * exp(-((v - .5) / .07) ** 2) * cos(q) ** 2), 60, 28, (.30, .15), K, "ab", BR, .0028, rivets=[(x, y) for x in (.2, .35, .65, .8) for y in (.12, .88)])


def kfan(u, v): t = 2 * pi * u; w = .5 + .5 * sin(t); R = (.044 + .014 * w) * (1 + .035 * cos(12 * t)); q = .006 + (R - .006) * v; return (K.x - SQ * sqrt(.1095 ** 2 - q * q * .9) - .0016 * v * cos(12 * t) - .003, K.y + q * sin(t), K.z + q * cos(t))


plate("knee_r", kfan, 96, 10, (.4, .07), lambda p: Vector((-1, 0, 0)), "b", BR, .0024, closed=True); put(rivet((K.x - SQ * .1095 - .003, K.y, K.z), (-1, 0, 0), BR, .011), "knee_r"); put(rivet((K.x + SQ * .106, K.y, K.z), (1, 0, 0), BR, .009), "knee_r"); done("knee")

backed = lambda f: exp(-((wrapd(f - pi)) / .95) ** 2)
ray, cl = leg_ray(lambda f: K.z - .042 - .062 * backed(f), lambda f: .116 + .042 * max(0, cos(f)), 0, 360)
plate("calf_r", fit(ray, 72, 34, TT, .0040, True, lambda u, v: .0050 * exp(-(wrapd(2 * pi * u) / .11) ** 2) * sin(pi * v) ** .5 + .011 * v ** 8, cl, su=4, sv=3), 72, 34, (.36, .37), lout, "ab", BR, .0025, closed=True)
for z in (.36, .20):
    for f in (D(80), D(100)): pass
done("greave")

# ---------------------------------------------------------------- shoe: lames over the boot, a heel plate
FX = -.0935; dome = lambda y0, y1, tilt0, tilt1, w=84: lambda u, v: ((FX, y0 + (y1 - y0) * v, .022), (-sin(D(-w + 2 * w * u)), (tilt0 + (tilt1 - tilt0) * v) * cos(D(-w + 2 * w * u)), cos(D(-w + 2 * w * u)))); fout = lambda p: Vector((p.x - FX, 0, p.z - .02))
for i, (b, y0, y1, t0, t1, g) in enumerate([("foot_r", -.016, -.064, .25, 0, .0125), ("foot_r", -.052, -.092, .05, 0, .0100), ("foot_r", -.081, -.119, 0, 0, .0078), ("toe_r", -.108, -.146, 0, -.1, .0056)]):
    plate(b, fit(dome(y0, y1, t0, t1), 32, 6, [T_boots], g, su=3), 32, 6, (.18, .05), fout, "b", ST, .0016)
toe = lambda u, v: ((FX - .002, -.140, .012), Vector((-sin(D(-88 + 176 * u)) * cos(D(88 * v)), -sin(D(88 * v)), max(.0, cos(D(-88 + 176 * u))) * cos(D(88 * v)) + .03)))
plate("ball_r", fit(toe, 32, 12, [T_boots], .0018, su=2.5, sv=1.5), 32, 12, (.18, .08), lambda p: p - Vector((FX, -.14, .01)), "a", BR, .0020)
heel = lambda u, v: ((LX - .002, .020, .016 + .076 * v), (-sin(D(52 + 256 * u)), -cos(D(52 + 256 * u)), 0)); plate("foot_r", fit(heel, 30, 8, [T_boots], .0034, su=3), 30, 8, (.16, .06), lambda p: p - Vector((LX, .020, p.z)), "abcd", ST, .0016); done("shoe")

# ---------------------------------------------------------------- the other side
for n in ("shoulder", "upperarm", "elbow", "forearm", "gauntlet", "thigh", "knee", "greave", "shoe"):
    o = plates.pop(n); o.name = o.data.name = f"plate_{n}_r"; plates[n + "_r"] = o; m = o.copy(); m.data = o.data.copy(); m.name = m.data.name = f"plate_{n}_l"; scene.collection.objects.link(m); m.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); m.data.flip_normals()
    for g in m.vertex_groups:
        if g.name.endswith("_r"): g.name = g.name[:-2] + "_l"
    attach(m); plates[n + "_l"] = m
