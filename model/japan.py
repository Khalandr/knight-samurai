"""Sengoku samurai armour and swords, run inside build.py after weapons.py. Same method as the plate armour: every part is rigid on one bone.
kabuto (helmet), menpo (face mask), do (cuirass), kusazuri (skirt panels), sode (shoulder shields), kote (sleeves), haidate (thigh guards), suneate (shin guards);
weapon_katana in the hand, daisho = katana scabbard and short sword at the left hip."""
LQ = mat("lacquer", srgb(16, 16, 19), .26, 0, 1.); LC = mat("lace", srgb(156, 30, 26), .75); GD = M["brass"]; ITO = mat("ito", srgb(22, 26, 44), .8); TK = [T_kosode, T_hakama]


def steps(nv, n, d): per = nv // n; return lambda u, v: d * ((round(v * nv) % per) / per)          # each lame leans out and the next one starts under it


def lamellar(bone, fn, nu, nv, n, size, mid, edges="", closed=False, thick=.0022, every=4, trim=GD, r=.0019):
    """A plate made of n laced rows: black lacquer, with coloured lacing along the top of every row."""
    o, P, N_ = shell("p", fn, nu, nv, LQ, thick, closed, size, mid); put(o, bone); me = o.data; me.materials.append(LC); per = nv // n; w = len(P[0])
    for j in range(nv):
        for i in range(nu):
            if j % per < max(1, per // 3) and i % every < 2: me.polygons[2 * (j * nu + i)].material_index = 1
    sides = {"a": ([(i, 0) for i in range(w)], closed), "b": ([(i, nv) for i in range(w)], closed), "c": ([(0, j) for j in range(nv + 1)], False), "d": ([(w - 1, j) for j in range(nv + 1)], False)}
    for e in edges: l, c = sides[e]; put(tube("edge", [P[j][i] - N_[i, j] * .0004 for i, j in l], r, trim, c, seg=8), bone)
    return P


def named(name): done(name); o = plates[name]; o.name = o.data.name = name; return o


def soft(name):
    """Laced armour bends. It is not rigid on one bone: every point follows the body under it, like cloth does."""
    global bag
    o = join(name, bag); bag = []; o.vertex_groups.clear(); w, pos = cloth_weights(o); bind(o, *refine(raw_names, w, pos)); plates[name] = o; return o


arm_ray = lambda s0, s1, f0, f1: lambda u, v: (Vector((J.x - s0 - (s1 - s0) * v, AY, AZ)), (lambda f: (0, -sin(f), cos(f)))(D(f0 + (f1 - f0) * u)))


# ---------------------------------------------------------------- kabuto: ribbed bowl, peak, neck guard of four rows, crescent crest
SK = [T_body]; E0 = D(12)
bowl_ray = lambda u, v: (HC_, ball3(D(360 * u - 180), E0 + (D(89.3) - E0) * v))
ribs = lambda u, v: .0026 * max(0, cos(D(360 * u - 180) * 16)) ** 6 * (1 - v) ** .4 + .004 * smooth((v - .8) / .2)
bowl = fit(bowl_ray, 144, 30, SK, .0125, True, ribs, su=7, sv=3); plate("Head", bowl, 144, 30, (.7, .25), hout, "a", GD, .0026, material=LQ, closed=True, thick=.0022)
put(rivet(bowl(0, 1), (0, 0, 1), GD, .014), "Head"); rim_at = lambda q: bowl(((q / (2 * pi) + .5) % 1), 0)


def peak(u, v): q = D(-56 + 112 * u); b = rim_at(q); return b + Vector((-sin(q), -cos(q), 0)) * (.052 * v * cos(q) ** .6) + Vector((0, 0, -.016 * v * v - .002))


plate("Head", peak, 40, 6, (.2, .05), lambda p: p - Vector((0, 0, 1)), "b", GD, .0022, material=LQ, thick=.0022)


def neck_row(k):
    def fn(u, v):
        q = D(52 + 256 * u); b = rim_at(q); h = Vector((b.x - HC_.x, b.y - HC_.y, 0)); R = h.length; d = h / R; t = k + v * 1.12
        return Vector((HC_.x, HC_.y, b.z - .004 - .029 * t)) + d * (R + .007 + .021 * t)
    return fn


for k in range(4): lamellar("Head", neck_row(k), 80, 3, 1, (.5, .03), hout, "b" if k == 3 else "", every=3)
MC = Vector((0, rim_at(0).y - .010, rim_at(0).z + .012 + .125))                      # crest: a thin crescent standing on the brow
moon = lambda u, v: (lambda a, w: Vector((MC.x + (.125 - w * v) * cos(a), MC.y + .22 * (.125 + (.125 - w * v) * sin(a)), MC.z + (.125 - w * v) * sin(a))))(D(203 + 134 * u), .003 + .030 * sin(pi * u) ** .7)
plate("Head", moon, 48, 4, (.3, .03), lambda p: p + Vector((0, 1, 0)), material=GD, thick=.0020); put(rivet(MC + Vector((0, -.002, -.118)), (0, -1, .1), GD, .009), "Head")
inner = fit(lambda u, v: (HC_, ball3(D(360 * u - 180), D(14 + 60 * v))), 48, 8, SK, .004, True, su=3); put(shell("liner", inner, 48, 8, DK, .0008, True, mid=hout)[0], "Head"); named("kabuto")

# ---------------------------------------------------------------- menpo: half mask over nose, cheeks and chin, with a throat guard
nose = lambda u, v: (lambda q, e: .016 * exp(-(q / .26) ** 2) * exp(-((e + 9) / 9) ** 2) + .007 * exp(-(q / .5) ** 2) * exp(-((e + 37) / 9) ** 2) + .003 * exp(-((abs(q) - .55) / .2) ** 2))(D(-62 + 124 * u), -44 + 37 * v)
mask = fit(face_ray(-44, -7, 62), 60, 18, SK, .0085, False, nose, su=5, sv=3); plate("Head", mask, 60, 18, (.3, .12), hout, "all", GD, .0020, material=LQ, thick=.0022)
for k in range(2):
    lamellar("Head", lambda u, v, k=k: (lambda q, t: Vector((-sin(q) * (.090 + .030 * t), .004 - cos(q) * (.090 + .030 * t), 1.606 - .040 * t)))(D(-72 + 144 * u), k + v * 1.1), 36, 3, 1, (.25, .04), lambda p: Vector((0, .004, p.z)), "b" if k else "", every=3)
named("menpo")

# ---------------------------------------------------------------- do: a tub of seven rows front and back on the chest, two more on the waist
front = fit(scoop(torso_ray(1, 1.168, 1.455, 46), .032), 88, 35, [T_kosode], .0100, False, steps(35, 7, .0045), su=7, sv=4); lamellar("chest", front, 88, 35, 7, (.55, .28), outward, "abcd", every=4)
back = fit(scoop(torso_ray(-1, 1.168, 1.465, 46), .016), 80, 35, [T_kosode], .0080, False, steps(35, 7, .0040), su=7, sv=4); lamellar("chest", back, 80, 35, 7, (.5, .28), outward, "abcd", every=4)
for s in (-1, 1):                                # shoulder straps
    over_ = lambda u, v, s=s: ((s * (.070 + .030 * v), .015, 1.36), (0, -sin(D(64 - 130 * u)), cos(D(64 - 130 * u)))); f_ = fit(over_, 22, 3, [T_kosode], .0060, False, lambda u, v: .0185 * abs(2 * u - 1) ** 1.5, su=3)
    plate("chest", f_, 22, 3, (.22, .03), lambda p: Vector((0, 0, 1)), "cd", GD, .0016, material=LQ, thick=.0026)
    for u in (0, 1): put(rivet(f_(u, 1 / 3), (0, -1 + 2 * u, .5), GD, .0055), "chest")
ring = fit(around(1.180, 1.096), 96, 8, TK, .0075, True, steps(8, 2, .0045), su=6, sv=3); lamellar("waist", ring, 96, 8, 2, (.8, .09), outward, "b", closed=True)
WH = mat("sash", srgb(228, 224, 212), .9)       # uwa-obi: the sash goes over the armour, the swords are pushed through it
sash2 = fit(around(1.152, 1.106), 96, 4, TK, .0165, True, su=6); put(shell("sash", sash2, 96, 4, WH, .0045, True, (.9, .05), outward)[0], "waist")
ky = sash2(.02, .5); kn = Vector((-sin(.02 * 2 * pi), -cos(.02 * 2 * pi), 0)); ks = kn.cross(Vector((0, 0, 1)))
put(shell("knot", lambda u, v: ky + ks * (.05 * u - .025) + Vector((0, 0, .040 * v - .020)) + kn * (.005 + .007 * sin(pi * u) * sin(pi * v)), 6, 6, WH, .004, False, (.05, .04), lambda p: p - kn)[0], "waist")
for sd in (-1, 1): put(shell("end", lambda u, v, sd=sd: ky + ks * (sd * (.010 + .022 * v) + .020 * (u - .5)) + Vector((0, 0, -.016 - .050 * v)) + kn * (.008 + .010 * v), 3, 6, WH, .003, False, (.03, .06), lambda p: p - kn)[0], "waist")
named("do")

# ---------------------------------------------------------------- kusazuri: six hanging panels of five laced rows; they bend with the hips and thighs
for q0 in (28, 88, 150, -28, -88, -150):
    ray_ = lambda u, v, q0=q0: (lambda q, z: (CZ(z), (-sin(q), -cos(q), 0)))(D(q0 - 25 + 50 * u), 1.098 - .235 * v)
    lamellar("pelvis", fit(ray_, 20, 20, TK, .0090, False, lambda u, v: .012 * v + .004 * ((round(v * 20) % 4) / 4), su=3, sv=3), 20, 20, 5, (.14, .2), outward, "bcd", every=3)
soft("kusazuri")

# ---------------------------------------------------------------- sode: six laced rows, hung from the shoulder and lying on the upper arm; each row swings a little more than the one above
SF = fit(arm_ray(.012, .245, -66, 66), 28, 24, [T_kosode], .0075, False, lambda u, v: .016 * (1 - cos(D(-66 + 132 * u))), su=5, sv=4)
for k in range(6):
    row = lambda u, v, k=k: SF(u, min(1, (k + 1.18 * v) / 6)) + Vector((0, -sin(D(-66 + 132 * u)), cos(D(-66 + 132 * u)))) * (.0045 * v + .0015 * k)
    lamellar(f"shoulder_{(2, 3, 4, 4, 4, 4)[k]}_r", row, 28, 3, 1, (.2, .04), axis, "bcd" if k == 5 else "cd", every=3)
done("sode")

# ---------------------------------------------------------------- kote: splinted forearm and a plate on the outside of the upper arm, fitted to the sleeve
splint = lambda u, v: .0030 * (.5 + .5 * cos(2 * pi * u * 7)) ** 3 * sin(pi * v) ** .4
plate("forearm_0_r", fit(arm_ray(EL + .050, WR - .050, 0, 360), 72, 18, [T_kosode, T_body], .0050, True, splint, su=9, sv=3), 72, 18, (.40, .16), axis, "ab", GD, .0020, material=LQ, closed=True, thick=.0020)
plate("armtwist_2_r", fit(arm_ray(.255, EL - .050, -105, 105), 40, 8, [T_kosode], .0045, False, su=5, sv=3), 40, 8, (.2, .08), axis, "all", GD, .0018, material=LQ, thick=.0020); done("kote")

# ---------------------------------------------------------------- haidate: cloth apron with small plates, tied round the thigh, so it bends like the hakama; suneate: splinted shin guard
ray, cl = leg_ray(lambda f: .830 + .012 * sin(f), lambda f: K.z + .052, -50, 72)
lamellar("thightwist_2_r", fit(ray, 40, 24, [T_hakama], .0070, False, steps(24, 8, .0025), su=4, sv=3), 40, 24, 8, (.25, .2), lout, "abcd", every=2)
for z in (.64,): b_ = lambda u, v, z=z: (Vector((LX, LEG(z).y, z - .007 + .014 * v)), leg_dir(D(72 + 150 * u))); plate("thightwist_2_r", fit(b_, 24, 2, [T_hakama], .0030, su=4), 24, 2, (.2, .02), lout, material=LC, thick=.0020)
soft("haidate")
ray, cl = leg_ray(lambda f: K.z - .052, lambda f: .128 + .02 * max(0, cos(f)), -112, 112)
plate("calf_r", fit(ray, 56, 30, [T_hakama, T_tabi], .0050, False, lambda u, v: .0036 * (.5 + .5 * cos((u - .5) * 2 * pi * 5)) ** 3 * sin(pi * v) ** .4, cl, su=4, sv=3), 56, 30, (.3, .3), lout, "all", GD, .0020, material=LQ, thick=.0022)
for z in (.36, .20): b_ = lambda u, v, z=z: (Vector((LX, LEG(z).y, z - .008 + .016 * v)), leg_dir(D(108 + 144 * u))); plate("calf_r", fit(b_, 20, 2, [T_hakama, T_tabi], .0030, su=4), 20, 2, (.2, .02), lout, material=LC, thick=.0022)
done("suneate")
for n in ("sode", "kote", "haidate", "suneate"):
    o = plates.pop(n); o.name = o.data.name = f"{n}_r"; plates[n + "_r"] = o; m = o.copy(); m.data = o.data.copy(); m.name = m.data.name = f"{n}_l"; scene.collection.objects.link(m); m.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); m.data.flip_normals()
    for a, b in (("_l", "_X"), ("_r", "_l"), ("_X", "_r")):
        for g in m.vertex_groups:
            if g.name.endswith(a): g.name = g.name[:-2] + b
    attach(m); plates[n + "_l"] = m


# ---------------------------------------------------------------- katana. Weapon space: z along the blade, y the way the edge faces
def curved(z0, length, half, bend, thick, tip=.07):
    def fn(u, v): t = max(0, (v - (1 - tip)) / tip); return -bend * v * v - half + 2 * half * u * (1 - t ** 1.6), z0 + length * v
    return fn, lambda u, v: thick * (1 - u) ** .7 * (1 - .3 * v) + .0003


def sword(blade_len, grip_len, half, bend, cut=True):
    if cut: fn, th = curved(.044, blade_len, half, bend, .0034); flat2("blade", fn, th, 10, 60)
    rev("habaki", [(.0125, .040), (.0135, .042), (.0135, .062), (.0120, .064)], GD, 20, .5)
    rev("tsuba", [(.0001, .0340), (.036, .0340), (.038, .0360), (.038, .0385), (.036, .0405), (.0001, .0405)], LQ, 36, .92)
    wrapped(-grip_len, .034, .0125, material=ITO); rev("fuchi", [(.0135, .024), (.0142, .026), (.0142, .034)], GD, 20, .82); rev("kashira", [(.0001, -grip_len - .010), (.0120, -grip_len - .009), (.0142, -grip_len - .004), (.0142, -grip_len + .004)], GD, 20, .82)


def saya(length, bend):                          # scabbard: black lacquer, follows the curve of its blade
    pts = [(0, -bend * (k / 24) ** 2, .041 + (length + .012) * k / 24) for k in range(25)]; o = tube("saya", pts, lambda t: .0150 * (1 - .12 * t), LQ, seg=12); bag2.append(o)
    for v in o.data.vertices: v.co.x *= .62
    rev("mouth", [(.0158, .041), (.0165, .043), (.0165, .052), (.0155, .054)], GD, 16, .62); bag2.append(tube("cord", [(.0102, 0, .12), (.019, 0, .125), (.019, 0, .14), (.0102, 0, .145)], .0030, LC, seg=8))


sword(.705, .225, .0150, .020); weapon("weapon_katana")
# worn at the left hip, edge up, pushed through the sash: the empty scabbard of the katana and the short sword in its own
def hip(p, tip, up=(0, 0, 1)):
    z = Vector(tip).normalized(); y = (Vector(up) - z * z.dot(Vector(up))).normalized(); x = y.cross(z); m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Vector(p) - z * .041; return m


kat = hip((.172, -.105, 1.072), (.10, 1, -.34)); wak = hip((.150, -.135, 1.092), (.20, 1, -.26))
saya(.705, .020); a = join("a", bag2); a.data.transform(kat); bag2 = []
sword(.44, .145, .0135, .010, False); saya(.44, .010); b = join("b", bag2); b.data.transform(wak); bag2 = []
daisho = join("daisho", [a, b]); rigid(daisho, "pelvis"); attach(daisho); weapons.append(daisho)
