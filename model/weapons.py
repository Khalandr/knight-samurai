"""Weapons, run inside build.py. Each one is modelled around its grip and follows the bone weapon_r (the shield: shield_l).
Weapon space: z along the weapon, y the way the edge faces, x across the flat. The grip is at zero."""
WOOD = mat("wood", srgb(120, 78, 44), .55, 0, .15, tex_wood(), .10); PAINT = mat("paint", ORANGE, .42, 0, .35); CREAMP = mat("paint_light", CREAM, .42, 0, .35); BLADE = M["steel"]
weapons = []; bag2 = []


def rev(name, pts, material, seg=24, oval=1., at=(0, 0), wave=None):
    """Turned part: pts = (radius, z). oval flattens it across the flat."""
    V = []; F = []; U = []; n = len(pts); run = 0
    for j, (r, z) in enumerate(pts):
        for k in range(seg): t = 2 * pi * k / seg; q = r + (wave(t, z) if wave else 0); V.append((at[0] + q * cos(t) * oval, at[1] + q * sin(t), z))
    for j in range(n - 1):
        step = sqrt((pts[j + 1][0] - pts[j][0]) ** 2 + (pts[j + 1][1] - pts[j][1]) ** 2)
        for k in range(seg): F.append((j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k)); w = .10 / seg; U.append(((k * w, run), (k * w + w, run), (k * w + w, run + step), (k * w, run + step)))
        run += step
    F += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]; U += [tuple((0, 0) for _ in range(seg))] * 2; bag2.append(mesh(name, V, F, material, U, 42)); return bag2[-1]


def flat2(name, fn, thick, nu, nv, material=None, angle=24):
    """Flat forged part: fn(u, v) -> (y, z) is its outline grid, thick(u, v) its half thickness."""
    V = []; F = []; U = []; w = nu + 1; k = w * (nv + 1); P = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(w)]
    for s in (1, -1): V += [(s * thick(i / nu, j / nv), *P[j * w + i]) for j in range(nv + 1) for i in range(w)]
    uv = lambda *q: tuple((V[a][1], V[a][2]) for a in q)
    for j in range(nv):
        for i in range(nu): a = j * w + i; q = (a, a + 1, a + w + 1, a + w); F += [q, tuple(x + k for x in q)]; U += [uv(*q)] * 2
    for a, b in [(i, i + 1) for i in range(nu)] + [(nv * w + i, nv * w + i + 1) for i in range(nu)] + [(j * w, (j + 1) * w) for j in range(nv)] + [(j * w + nu, (j + 1) * w + nu) for j in range(nv)]: F.append((a, b, b + k, a + k)); U.append(uv(a, b, b, a))
    o = mesh(name, V, F, material or BLADE, U, angle); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.00005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=radians(angle)); bag2.append(o); return o


def grip_matrix(bone): m = arm.data.bones[bone].matrix_local; X, Y_, Z_ = (m.to_3x3().col[i] for i in range(3)); q = Matrix((-X, Z_, Y_)).transposed().to_4x4(); q.translation = m.translation; return q


def weapon(name, bone="weapon_r"):
    global bag2
    o = join(name, bag2); o.data.transform(grip_matrix(bone)); rigid(o, bone); attach(o); weapons.append(o); bag2 = []


def wrapped(z0, z1, r, turns=None, material=None):       # leather cord wound around a grip
    n = int((z1 - z0) / .0011); t_ = turns or (z1 - z0) / .0055; rev("grip", [(r * (1 + .05 * sin(pi * j / n)), z0 + (z1 - z0) * j / n) for j in range(n + 1)], material or LE, 20, .82, wave=lambda t, z: .0010 * abs(sin(t / 2 + pi * (z - z0) / (z1 - z0) * t_)) - .0005)


# ---------------------------------------------------------------- longsword
L0, L1 = .071, .885


def blade(u, v): z = L0 + (L1 - L0) * v; w = (.0265 - .0085 * v) * (1 if v < .90 else sqrt(max(0, 1 - ((v - .90) / .10) ** 1.7))); return (2 * u - 1) * w, z


def blade_t(u, v): a = abs(2 * u - 1); t = .0034 * (1 - .45 * v) * (1 - a) ** .85 + .0004; f = smooth((.62 - v) / .06) * exp(-(a / .24) ** 4); return (t - .0016 * f) * (1 if v < .96 else max(.12, (1 - v) / .04))


flat2("blade", blade, blade_t, 24, 70)
guard = [(0, y, .060 + 1.2 * y * y * 3.2) for y in np.linspace(-.102, .102, 25)]; bag2.append(tube("guard", guard, lambda q: .0062 + .0030 * abs(2 * q - 1) ** 3, BR, seg=14)); rev("collar", [(.0105, .050), (.0125, .054), (.0125, .070), (.0100, .074)], BR, 20, .75)
for s in (-1, 1): bag2.append(rivet((0, s * .104, .060 + 3.84 * .0104), (0, s, .5), BR, .0105))
wrapped(-.112, .052, .0132); rev("ring", [(.0135, -.006), (.0150, -.003), (.0150, .001), (.0135, .004)], BR, 20, .82); rev("ring", [(.0135, -.116), (.0152, -.113), (.0152, -.109), (.0135, -.106)], BR, 20, .82)
pm = [(0.0001, -.0130), (.0150, -.0130), (.0205, -.0095), (.0235, -.0040), (.0235, .0040), (.0205, .0095), (.0150, .0130), (.0001, .0130)]; o = rev("pommel", pm, BLADE, 36); o.data.transform(Matrix.Translation((0, 0, -.138)) @ Matrix.Rotation(pi / 2, 4, "Y"))
for s in (-1, 1): o = rev("boss", [(.0001, .0125), (.0088, .0128), (.0088, .0142), (.0001, .0150)], BR, 24); o.data.transform(Matrix.Translation((0, 0, -.138)) @ Matrix.Rotation(s * pi / 2, 4, "Y"))
weapon("weapon_sword")

# ---------------------------------------------------------------- battle axe
haft = lambda z0, z1, r, o=.82: rev("haft", [(r * .80, z0), (r, z0 + .004)] + [(r * (1 + .10 * exp(-((z - z0) / .03) ** 2)), z) for z in np.linspace(z0 + .02, z1 - .004, 24)] + [(r * .82, z1)], WOOD, 24, o)
haft(-.235, .455, .0138); wrapped(-.085, .075, .0146)


def axe_head(reach, up, down, z, neck, flip=1):
    def fn(u, v): a = smooth(u) ** 1.35; y = flip * (.008 + (reach + .020 * (1 - (2 * v - 1) ** 2)) * u); top = neck + (up - neck) * a; bot = neck + (down - neck) * a; return y - flip * .010 * a * abs(2 * v - 1) ** 3, z - bot + (top + bot) * v
    return fn


def wedge(t0): return lambda u, v: max(.0004, t0 * (1 - u) ** .75 * (1 - .25 * abs(2 * v - 1))) if u < .86 else max(.0004, (t0 * .14 ** .75) * (1 - u) / .14)


flat2("axe", axe_head(.125, .072, .128, .405, .026), wedge(.0125), 30, 26)
flat2("spike", lambda u, v: (-.008 - .078 * u, .405 - .012 * u * u + (.018 * (1 - u) ** .9 + .0004) * (2 * v - 1)), lambda u, v: max(.0005, .0110 * (1 - u) * (1 - .6 * abs(2 * v - 1))), 12, 6)
rev("socket", [(.0150, .372), (.0178, .376), (.0178, .434), (.0150, .438)], BLADE, 24, .92)
for z in (.366, .444): rev("band", [(.0150, z - .004), (.0172, z - .002), (.0172, z + .002), (.0150, z + .004)], BR, 24, .88)
rev("cap", [(.0120, .452), (.0140, .456), (.0105, .468), (.0001, .472)], BR, 20, .85); rev("butt", [(.0130, -.222), (.0168, -.226), (.0168, -.238), (.0105, -.248), (.0001, -.250)], BR, 24, .88); weapon("weapon_axe")

# ---------------------------------------------------------------- flanged mace
rev("shaft", [(.0098, -.130), (.0098, .330)], BLADE, 20); wrapped(-.105, .070, .0132)
for z in (-.108, .073, .150, .245): rev("ring", [(.0095, z - .006), (.0145, z - .0025), (.0145, z + .0025), (.0095, z + .006)], BR, 24)
rev("core", [(.0098, .310), (.0165, .322), (.0150, .345), (.0150, .425), (.0170, .440), (.0110, .455), (.0075, .472), (.0001, .496)], BLADE, 28)
for k in range(7):
    f = flat2("flange", lambda u, v: (.010 + u * (.014 + .026 * sin(pi * min(1, v * 1.02)) ** .55 + .012 * exp(-((v - .55) / .10) ** 2)), .325 + .118 * v), lambda u, v: .0042 * (1 - u) ** .7 + .0009, 8, 22); f.data.transform(Matrix.Rotation(2 * pi * k / 7, 4, "Z"))
rev("pommel", [(.0098, -.128), (.0180, -.134), (.0205, -.146), (.0165, -.158), (.0070, -.164), (.0001, -.166)], BR, 28); weapon("weapon_mace")

# ---------------------------------------------------------------- halberd: the right hand holds it at zero, the left about 35 cm further up
haft(-.480, 1.235, .0150, .86)
for z in (1.02, 1.245): rev("band", [(.0150, z - .006), (.0182, z - .003), (.0182, z + .003), (.0150, z + .006)], BR, 24, .92)
rev("socket", [(.0160, 1.09), (.0188, 1.095), (.0190, 1.250), (.0150, 1.275), (.0105, 1.300)], BLADE, 24, .92)
flat2("axe", axe_head(.165, .120, .105, 1.175, .045), wedge(.0130), 32, 28)
flat2("hook", lambda u, v: (-.008 - .120 * u, 1.180 - .055 * u ** 2 + (.030 * (1 - u) ** .8 + .0004) * (2 * v - 1)), lambda u, v: max(.0005, .0115 * (1 - u) * (1 - .6 * abs(2 * v - 1))), 16, 8)
flat2("spike", lambda u, v: ((2 * u - 1) * (.0165 * (1 - v) ** .8 + .0003) * (1 + .5 * exp(-((v - .12) / .08) ** 2)), 1.285 + .300 * v), lambda u, v: .0088 * (1 - v) ** .8 * (1 - abs(2 * u - 1)) + .0004, 12, 30)
for s in (-1, 1):                                # steel strips that guard the shaft
    bag2.append(mesh("langet", [(s * x, y, z) for x in (.0118, .0146) for y, z in ((-.006, .78), (.006, .78), (.006, 1.10), (-.006, 1.10))], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], BLADE, [((0, 0), (.01, 0), (.01, .3), (0, .3))] * 6)); bag2 += [rivet((s * .0146, 0, z), (s, 0, 0), BR, .0042) for z in (.80, .88, .96, 1.06)]
rev("butt", [(.0140, -.455), (.0180, -.460), (.0172, -.485), (.0070, -.520), (.0001, -.545)], BLADE, 24, .92); weapon("weapon_halberd")

# ---------------------------------------------------------------- heater shield. shield space: x out, y toward the elbow, z up
SW, SH = .255, .335


def shield_at(u, v, lift=0):
    z = SH - 2 * SH * .99 * v; w = SW * (1 if v < .34 else sqrt(max(0, 1 - ((v - .34) / .665) ** 2.15))); y = (2 * u - 1) * w; return Vector((.030 - 0.35 * y * y - .16 * max(0, abs(z) - .05) ** 2 + lift, y, z + .018 * (1 - v) * (2 * u - 1) ** 2))


def cross_grid(i, j, nu, nv):                    # grid lines follow the edges of the painted cross, so they stay straight
    z = lambda q: (SH - q) / (2 * SH * .99); a, b = z(.141), z(.069); v = a * j / 10 if j <= 10 else a + (b - a) * (j - 10) / 6 if j <= 16 else b + (1 - b) * (j - 16) / (nv - 16)
    w = SW * (1 if v < .34 else sqrt(max(0, 1 - ((v - .34) / .665) ** 2.15))); q = min(.036, w * .55) / max(w, .0001) / 2; u = (.5 - q) * i / 20 if i <= 20 else .5 - q + 2 * q * (i - 20) / 8 if i <= 28 else .5 + q + (.5 - q) * (i - 28) / 20; return u, v


def shield_body(x0, x1, outside):
    nu, nv = 48, 52; V = [shield_at(*cross_grid(i, j, nu, nv), x0) for j in range(nv + 1) for i in range(nu + 1)]; F = []; mi = []; w = nu + 1
    for j in range(nv):
        for i in range(nu): a = j * w + i; F.append((a, a + 1, a + w + 1, a + w)); mi.append(int(20 <= i < 28 or 10 <= j < 16))
    return V, F, mi


V, F, mi = shield_body(0, 0, True); k = len(V); V2 = [p - Vector((.010, 0, 0)) for p in V]; nu, nv = 48, 52; w_ = nu + 1
rim_ = [(i, i + 1) for i in range(nu)] + [(j * w_ + nu, (j + 1) * w_ + nu) for j in range(nv)] + [(nv * w_ + i + 1, nv * w_ + i) for i in reversed(range(nu))] + [((j + 1) * w_, j * w_) for j in reversed(range(nv))]
FF = F + [tuple(a + k for a in f) for f in F] + [(a, b, b + k, a + k) for a, b in rim_]; VV = V + V2; UU = [tuple((VV[a].y, VV[a].z) for a in f) for f in FF]
o = mesh("board", VV, FF, PAINT, UU, 50); o.data.materials.append(CREAMP); o.data.materials.append(WOOD); o.data.polygons.foreach_set("material_index", mi + [2] * (len(F) + len(rim_))); bag2.append(o)
loop = [V[a] - Vector((.005, 0, 0)) for a, _ in rim_]; loop = [p for i, p in enumerate(loop) if (p - loop[i - 1]).length > .002]; bag2.append(tube("rim", loop, .0078, BLADE, True, seg=10))
bag2 += [rivet(shield_at(u, v), (1, 0, 0), BR, .0062) for u, v in [(.06, .05), (.5, .035), (.94, .05), (.05, .28), (.95, .28), (.07, .52), (.93, .52), (.12, .72), (.88, .72)]]
o = rev("boss", [(.046, .000), (.044, .006), (.034, .009), (.032, .020), (.022, .032), (.010, .038), (.0001, .040)], BLADE, 36); o.data.transform(Matrix.Translation(shield_at(.5, (SH - .105) / (2 * SH * .99))) @ Matrix.Rotation(pi / 2, 4, "Y")); bag2.append(bag2.pop(bag2.index(o)))
bag2 += [rivet(shield_at(.5, (SH - .105) / (2 * SH * .99)) + Vector((.006, .039 * sin(a), .039 * cos(a))), (1, 0, 0), BR, .0040) for a in np.arange(0, 2 * pi, pi / 4)]
# one handle, right where the fist is: a bar between two posts
gm = arm.data.bones["shield_l"].matrix_local.inverted() @ arm.data.bones["weapon_l"].matrix_local; gc = gm.translation; ga = gm.col[1].to_3d(); ga = ga / ga.z; HI, LO = .112, -.078; wall = lambda z: .020 - .35 * (gc.y + ga.y * z) ** 2
path = []
for z, k in [(HI + .012, 0), (HI + .011, .35), (HI + .006, .72), (HI - .004, .94), (HI - .018, 1), (.04, 1), (0, 1), (-.04, 1), (LO + .018, 1), (LO + .004, .94), (LO - .006, .72), (LO - .011, .35), (LO - .012, 0)]: b_ = wall(z) - .002; p = gc + ga * z; path.append((b_ + (p.x - b_) * k, p.y, z))
bag2.append(tube("handle", path, .0105, LE, seg=14))
for z in (HI + .012, LO - .012): y = gc.y + ga.y * z; o = rev("foot", [(.0001, .0055), (.017, .0055), (.020, .003), (.020, -.001)][::-1], BLADE, 24); o.data.transform(Matrix.Translation((wall(z), y, z)) @ Matrix.Rotation(-pi / 2, 4, "Y"))
sb = arm.data.bones["shield_l"].matrix_local; o = join("shield", bag2); o.data.transform(sb); rigid(o, "shield_l"); attach(o); weapons.append(o); bag2 = []
