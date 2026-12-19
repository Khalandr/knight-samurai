"""Shape, material and texture helpers. Metres, front is -Y, Z up."""
import bpy, bmesh, numpy as np
from math import sin, cos, pi, radians, sqrt, atan2, exp
from mathutils import Vector, Matrix


def srgb(r, g, b):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (f(r / 255), f(g / 255), f(b / 255), 1)


# ---------------------------------------------------------------- tileable textures, drawn as height maps
N = 512
yy, xx = np.mgrid[0:N, 0:N] / N


def image(name, rgb, data):
    im = bpy.data.images.new(name, N, N, alpha=False); im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    px = np.ones((N, N, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(px.ravel()); im.pack(); return im


def normal_map(name, h, size):                  # h in metres, size = width of the tile in metres
    d = size / N; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * d)
    n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return image(name, n * .5 + .5, True)


def noise(cells, seed=0):                       # smooth tileable noise, -1..1
    r = np.random.default_rng(seed); f = np.fft.fftfreq(N) * N; k = np.hypot(*np.meshgrid(f, f)); a = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * np.exp(-((k - cells) / (cells * .45)) ** 2)).real
    return a / np.abs(a).max()


def tex_quilt(size=.06):                        # two padded channels, stitched, over a woven linen
    u = (xx * 2) % 1; puff = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)); weave = np.sin(xx * 2 * pi * 64) * np.sin(yy * 2 * pi * 64)
    stitch = np.exp(-(np.minimum(u, 1 - u) / .035) ** 2) * (np.sin(yy * 2 * pi * 10) > -.2); crease = noise(7, 3) * (1 - puff) ** .5
    h = puff * .0042 + weave * .00010 + stitch * .0007 + crease * .0007
    ao = np.clip(.42 + .58 * puff ** .6, 0, 1) * (.96 + .04 * weave); return normal_map("quilt_normal", h, size), ao, np.full((N, N), .86) + .05 * weave


def tex_mail(size=.044):                        # rows of linked rings, every other row tilts the other way
    nx, ny = 4, 8; h = np.full((N, N), -1.); X, Y = xx * nx, yy * ny; R, T = .56, .125
    for j in range(-2, ny + 3):
        for i in range(-2, nx + 3):
            dx = X - i - (.5 if j % 2 else 0); dy = (Y - j) * .5; d = np.abs(np.hypot(dx, dy) - R); on = d < T
            z = np.where(on, np.sqrt(np.clip(T * T - d * d, 0, 1)) + dy * (.22 if j % 2 else -.22), -1); h = np.maximum(h, z)
    h = np.maximum(h, -.16); m = size / nx; lo = np.clip((h + .16) / .34, 0, 1)
    return normal_map("mail_normal", h * m * .85, size), .10 + .90 * lo ** .8, np.where(h > -.159, .30, .8)


def tex_steel(size=.25):                        # polished by hand: faint waves, faint scratches
    w = noise(5, 1) * .00013 + noise(11, 2) * .00004; s = noise(3, 4); fine = np.fft.ifft2(np.fft.fft2(np.random.default_rng(5).standard_normal((N, N))) * np.exp(-(np.fft.fftfreq(N)[None, :] * N / 130) ** 2 - (np.fft.fftfreq(N)[:, None] * N / 3) ** 2)).real
    fine /= np.abs(fine).max(); return normal_map("steel_normal", w, size), np.clip(.95 + .05 * s, 0, 1), np.clip(.235 + .05 * s + .07 * fine, .1, .6)


def tex_leather(size=.08):
    a = np.abs(noise(26, 7)) ** .5; return normal_map("leather_normal", a * .00035, size), .72 + .28 * a, .62 - .12 * a


def tex_wood(size=.10):                         # fine grain along the shaft
    g = np.fft.ifft2(np.fft.fft2(np.random.default_rng(12).standard_normal((N, N))) * np.exp(-(np.fft.fftfreq(N)[None, :] * N / 34) ** 2 - (np.fft.fftfreq(N)[:, None] * N / 2.2) ** 2)).real; g /= np.abs(g).max()
    return normal_map("wood_normal", g * .00025, size), np.clip(.78 + .34 * g, 0, 1), np.clip(.55 - .12 * g, 0, 1)


def tex_wool(size=.03):                         # a soft twill
    d = (xx * 12 + yy * 12) % 1; t = np.abs(np.sin(d * pi)); f = noise(60, 9); return normal_map("wool_normal", t * .00022 + f * .0001, size), .70 + .30 * t, np.full((N, N), .92)


def mat(name, col, rough=.5, metal=0., coat=0., tex=None, size=1., strength=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    for k, v in (("Base Color", col), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat), ("Coat Roughness", .12)): p.inputs[k].default_value = v
    if tex:
        nrm, ao, ro = tex; c = np.repeat(ao[..., None], 3, 2); s = np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
        imgs = (image(name + "_color", s, False), image(name + "_orm", np.dstack([ao, ro, np.full((N, N), metal)]), True), nrm); node = []
        uv = t.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"; m["tile"] = size
        for im in imgs: n = t.nodes.new("ShaderNodeTexImage"); n.image = im; t.links.new(uv.outputs[0], n.inputs[0]); node.append(n)
        sep = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(node[1].outputs[0], sep.inputs[0]); nm = t.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = strength; t.links.new(node[2].outputs[0], nm.inputs[1])
        mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = col; t.links.new(node[0].outputs[0], mx.inputs[6]); t.links.new(mx.outputs[2], p.inputs["Base Color"]);       # colour = grey texture x one value, easy to recolour
        t.links.new(sep.outputs[1], p.inputs["Roughness"]); t.links.new(sep.outputs[2], p.inputs["Metallic"]); t.links.new(nm.outputs[0], p.inputs["Normal"])
    return m


# ---------------------------------------------------------------- shapes
def mesh(name, verts, faces, material, uv=None, angle=40):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); l = me.uv_layers.new(name="UVMap")
    if uv: l.data.foreach_set("uv", [c for f in uv for q in f for c in q])
    me.update(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=radians(angle)); me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def shell(name, fn, nu, nv, material, thick=.0016, closed=False, scale=(.1, .1), mid=None):
    """A curved plate: fn(u, v) gives its outside, u and v run 0..1. Returns object and the outside grid."""
    nu1 = nu if closed else nu + 1; P = [[Vector(fn(i / nu, j / nv)) for i in range(nu1)] for j in range(nv + 1)]; n = {}
    at = lambda i, j: P[j][i % nu1 if closed else min(max(i, 0), nu)]
    for j in range(nv + 1):
        for i in range(nu1):
            a = at(i + 1, j) - at(i - 1, j); b = P[min(j + 1, nv)][i] - P[max(j - 1, 0)][i]; c = a.cross(b); n[i, j] = c.normalized() if c.length > 1e-12 else Vector((0, 0, 1))
    s = 1 if sum(n[i, j].dot(P[j][i] - (mid(P[j][i]) if callable(mid) else Vector(mid))) for i, j in n) > 0 else -1     # which side is out
    V = [p for r in P for p in r]; k = len(V); V += [P[j][i] - n[i, j] * thick * s for j in range(nv + 1) for i in range(nu1)]; F = []; U = []
    q = lambda i, j: j * nu1 + (i % nu1); w = lambda i, j: (i / nu * scale[0], j / nv * scale[1])
    for j in range(nv):
        for i in range(nu):
            for off in (0, k): F.append((q(i, j) + off, q(i + 1, j) + off, q(i + 1, j + 1) + off, q(i, j + 1) + off)); U.append((w(i, j), w(i + 1, j), w(i + 1, j + 1), w(i, j + 1)))
    rim = [(q(i, j), q(i + 1, j)) for j in (0, nv) for i in range(nu)] + ([] if closed else [(q(i, j), q(i, j + 1)) for i in (0, nu) for j in range(nv)])
    for a, b in rim: F.append((a, b, b + k, a + k)); U.append(((0, 0), (.01, 0), (.01, .002), (0, .002)))
    return mesh(name, V, F, material, U), P, {(i, j): n[i, j] * s for i, j in n}


def fit(ray, nu, nv, trees, gap, closed=False, add=None, clamp=None, su=3., sv=1.6):
    """A smooth surface lying outside everything in trees. ray(u, v) -> inner point and direction out. Returns fn for shell()."""
    n = nu if closed else nu + 1; R = np.zeros((nv + 1, n)); rays = [[(Vector(a), Vector(b).normalized()) for a, b in (ray(i / nu, j / nv) for i in range(n))] for j in range(nv + 1)]
    for j in range(nv + 1):
        for i in range(n): o, d = rays[j][i]; h = [t.ray_cast(o, d, .4) for t in trees]; R[j, i] = max([x[3] for x in h if x[0]], default=0)
    R[R == 0] = np.median(R[R > 0])
    def blur(A, s, ax, wrap):
        m = int(3 * s) + 1; k = np.exp(-(np.arange(-m, m + 1) / s) ** 2); k /= k.sum(); return np.apply_along_axis(lambda c: np.convolve(np.pad(c, m, "wrap" if wrap else "edge"), k, "valid"), ax, A)
    raw = R.copy()
    for _ in range(6): R = np.maximum(blur(blur(R, su, 1, closed), sv, 0, False), raw)
    R = blur(blur(R, su, 1, closed), sv, 0, False) + gap
    def fn(u, v):
        i, j = round(u * nu) % n if closed else round(u * nu), round(v * nv); r = R[j, i] + (add(u, v) if add else 0); r = clamp(u, v, r) if clamp else r; o, d = rays[j][i]; return o + d * r
    return fn


def tube(name, pts, r, material, closed=False, sub=1, seg=8):
    """Round wire along points."""
    P = [Vector(p) for p in pts]; n = len(P); V = []; F = []; U = []; up = None
    for i, p in enumerate(P):
        d = (P[(i + 1) % n] - P[i - 1]) if closed else (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]); d.normalize()
        up = (Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))) if up is None else up; up = (up - d * up.dot(d)).normalized(); s = d.cross(up)
        rr = r(i / max(n - 1, 1)) if callable(r) else r
        for k in range(seg):
            t = 2 * pi * k / seg; V.append(p + (up * cos(t) + s * sin(t)) * rr)
    for i in range(n if closed else n - 1):
        for k in range(seg): F.append((i * seg + k, i * seg + (k + 1) % seg, ((i + 1) % n) * seg + (k + 1) % seg, ((i + 1) % n) * seg + k)); U.append(((i * .004, k * .003), (i * .004, k * .003 + .003), (i * .004 + .004, k * .003 + .003), (i * .004 + .004, k * .003)))
    if not closed: F += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]; U += [tuple((0, 0) for _ in range(seg))] * 2
    return mesh(name, V, F, material, U, 80)


def rivet(p, n, material, r=.0034):
    n = Vector(n).normalized(); x = n.orthogonal().normalized(); y = n.cross(x); V = [Vector(p) + n * r * .75]; F = []; seg = 10
    for q, h in ((.55, .62), (.9, .28), (1, -.2)): V += [Vector(p) + (x * cos(2 * pi * k / seg) + y * sin(2 * pi * k / seg)) * r * q + n * r * h for k in range(seg)]
    F = [(0, 1 + k, 1 + (k + 1) % seg) for k in range(seg)] + [(1 + a * seg + k, 1 + (a + 1) * seg + k, 1 + (a + 1) * seg + (k + 1) % seg, 1 + a * seg + (k + 1) % seg) for a in (0, 1) for k in range(seg)]
    return mesh("rivet", V, F, material, [tuple((0, 0) for _ in f) for f in F], 80)


def join(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o


def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
