"""Soft layers besides jacket and mail, run inside build.py: trousers, boots, mail hood, belt. wear = [objects]"""
LEG = lambda z: HEAD["thigh_r"].lerp(HEAD["calf_r"], (HEAD["thigh_r"].z - z) / (HEAD["thigh_r"].z - HEAD["calf_r"].z)) if z > HEAD["calf_r"].z else HEAD["calf_r"].lerp(HEAD["foot_r"], (HEAD["calf_r"].z - z) / (HEAD["calf_r"].z - HEAD["foot_r"].z))
legs = closed_body(.0075)


def legwear(name, grow, cuts, material, tile, hem, rim, shape=None, sole=None):
    o = legs.copy(); o.data = legs.data.copy(); scene.collection.objects.link(o); inflate(o, grow); apply(o, "SMOOTH", factor=.5, iterations=3); bm = bmesh.new(); bm.from_mesh(o.data)
    for p, n in cuts: cut(bm, p, n)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(1, 0, 0)); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0012)
    if shape:
        for v in bm.verts: v.co = shape(v.co)
    loops = hems(bm); uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        c = f.calc_center_median(); s = 1 if c.x > 0 else -1; foot = c.z < .085 and c.y < 0
        ang = lambda p: atan2(p.x - s * .089, p.y - LEG(p.z).y); a0 = ang(c)
        for l in f.loops:
            q = l.vert.co
            if foot: l[uv].uv = (q.x, q.y)
            else: a = ang(q); a += 2 * pi * round((a0 - a) / (2 * pi)); l[uv].uv = (a / (2 * pi) * tile, q.z)
    bm.to_mesh(o.data); bm.free(); me = o.data; me.materials.append(material); me.uv_layers[0].name = "UVMap"; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    if sole:
        me.materials.append(M["sole"])
        for p in me.polygons: p.material_index = int(p.center.z < sole)
    o = join(name, [o] + rims(loops, rim, hem)); w, pos = cloth_weights(o); zones(o, lambda c: covers(c, name)); bind(o, *refine(raw_names, w, pos)); return o


trousers = legwear("trousers", lambda c: -.0025 if c.z > .85 else .0005, [((0, 0, 1.01), (0, 0, 1)), ((0, 0, .135), (0, 0, -1))], M["wool"], .36, M["wool"], .0024)


def flat(p):                                    # a boot stands flat and has a welt around the sole
    z = p.z; q = p.copy()
    if z < .020: q.z = 0 if z < .002 else z; c = Vector((.093 if p.x > 0 else -.093, min(max(p.y, -.15), .06), z)); d = q - c; d.z = 0; q += d.normalized() * .004 if d.length > .02 and z > -.004 else Vector()
    return q


boots = legwear("boots", lambda c: .0040, [((2, 1), lambda c: .335 + .25 * max(0, -c.y) - .12 * max(0, c.y - .04))], M["leather"], .32, M["bind"], .0034, flat, .015)
mailhood = lambda c: -.0085 + .0115 * smooth((1.575 - c.z) / .07)
hood = garment("hood", mailhood, [((2, -1), lambda c: HOOD(c.x, c.y)), ((1, -1), lambda c: -.055 - .5 * max(0, FACE(c.x, c.z) - 1))], .6, M["mail"], (.044 * 13, .044 * 24), "mail", .0034)

# belt: a strap around the mail with a brass buckle and a hanging end
tree = lambda o: BVHTree.FromPolygons([Vector(p) for p in coords(o)], [p.vertices[:] for p in o.data.polygons])
T_mail, T_hood, T_trousers, T_boots = tree(mail), tree(hood), tree(trousers), tree(boots)
around = lambda z0, z1: lambda u, v: ((0, .02, z0 + (z1 - z0) * v), (-sin(2 * pi * u), -cos(2 * pi * u), 0)); outward = lambda p: Vector((p.x, p.y - .02, 0)); parts = []
strap = fit(around(1.072, 1.112), 96, 4, [T_mail], .0022, True, su=4); parts.append(shell("belt", strap, 96, 4, M["leather"], .0030, True, (.9, .04), outward)[0])
by = strap(.04, .5); bn = Vector((-sin(.04 * 2 * pi), -cos(.04 * 2 * pi), 0)); bs = bn.cross(Vector((0, 0, 1))); at = lambda a, b, h=.004: by + bs * a + Vector((0, 0, b)) + bn * h
ring = [(-.021, -.027), (.021, -.027), (.021, .027), (-.021, .027)]; R_ = [Vector(ring[i]).lerp(Vector(ring[(i + 1) % 4]), t) for i in range(4) for t in (.06, .5, .94)]
parts += [tube("buckle", [at(*q) for q in R_], .0032, M["brass"], True), tube("pin", [at(.021, 0), at(0, 0, .0075), at(-.022, 0, .0055)], .0024, M["brass"])]
end = lambda u, v: at(-.034 - .030 * u + .012 * v * v, .012 - .165 * v, .0035 + .010 * v); parts.append(shell("end", end, 4, 16, M["leather"], .0026, False, (.03, .17), lambda p: bn)[0])
parts += [rivet(at(-.049 + .012 * v * v, .012 - .165 * v, .0035 + .010 * v), bn, M["brass"], .0036) for v in (.55, .75, .93)] + [rivet(strap(u, .5), outward(strap(u, .5)), M["brass"], .0040) for u in (k / 16 + .03 for k in range(2, 15))]
belt = join("belt", parts); w, pos = cloth_weights(belt); hang = pos[:, 2] < 1.068; w[hang] = w[np.argmin(np.abs(pos[:, 2] - 1.09) + np.linalg.norm(pos[:, :2] - np.array(by)[:2], axis=1))]; zones(belt, lambda c: covers(c, "belt")); bind(belt, *refine(raw_names, w, pos))
bpy.data.objects.remove(legs); wear = [trousers, boots, hood, belt]
