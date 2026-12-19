"""Japanese clothes, run inside build.py after wear.py: kosode (wrapped shirt), hakama (wide trousers tied at the shin), tabi (socks), obi (sash). jwear = [objects]"""
SILK = mat("silk", srgb(30, 40, 72), .82, 0, 0, tex_wool(), .03); HEMP = mat("hemp", srgb(74, 70, 64), .9, 0, 0, tex_wool(), .03); COTTON = mat("cotton", srgb(228, 224, 212), .9)
VDIP = lambda x, y: .085 * max(0, 1 - abs(x) / .075) * smooth((.03 - y) / .05)          # the collar crosses low on the chest
kosode = garment("kosode", -.0105, [((0, 0, .935), (0, 0, -1)), ((2, 1), lambda c: NECK(c.x, c.y) - VDIP(c.x, c.y)), ((.712, 0, 0), (1, 0, 0)), ((-.712, 0, 0), (-1, 0, 0))], .165, SILK, (.03 * 10, .03 * 34), "linen", .0048, COTTON)
legs = closed_body(.0075)
bag_ = lambda c: .004 + .036 * smooth((c.z - .33) / .20) * (1 - .72 * smooth((c.z - .86) / .14)) * (smooth((abs(c.x) - .035) / .075) if c.z < .86 else 1)      # wide above the knee, tied at the shin
hakama = legwear("hakama", bag_, [((0, 0, 1.01), (0, 0, 1)), ((0, 0, .135), (0, 0, -1))], HEMP, .36, HEMP, .0030)
tabi = legwear("tabi", lambda c: .0030, [((2, 1), lambda c: .165 + .10 * max(0, -c.y))], COTTON, .32, COTTON, .0024, flat, .012)
T_kosode, T_hakama, T_tabi = tree(kosode), tree(hakama), tree(tabi)
sash = fit(around(1.030, 1.092), 96, 6, [T_kosode, T_hakama], .0030, True, su=4); parts = [shell("obi", sash, 96, 6, COTTON, .0040, True, (.9, .06), outward)[0]]
ky = sash(.02, .5); kn = Vector((-sin(.02 * 2 * pi), -cos(.02 * 2 * pi), 0)); ks = kn.cross(Vector((0, 0, 1)))                # a flat knot in front with two short ends
parts.append(shell("knot", lambda u, v: ky + ks * (.05 * u - .025) + Vector((0, 0, .044 * v - .022)) + kn * (.006 + .006 * sin(pi * u) * sin(pi * v)), 6, 6, COTTON, .004, False, (.05, .04), lambda p: p - kn)[0])
for s in (-1, 1): parts.append(shell("end", lambda u, v, s=s: ky + ks * (s * (.012 + .030 * v) + .022 * (u - .5)) + Vector((0, 0, -.018 - .085 * v)) + kn * (.006 + .004 * v), 3, 8, COTTON, .003, False, (.03, .09), lambda p: p - kn)[0])
obi = join("obi", parts); w, pos = cloth_weights(obi); w[pos[:, 2] < 1.028] = w[np.argmin(np.abs(pos[:, 2] - 1.06) + np.linalg.norm(pos[:, :2] - np.array(ky)[:2], axis=1))]; zones(obi, lambda c: covers(c, "obi")); bind(obi, *refine(raw_names, w, pos))
bpy.data.objects.remove(legs); jwear = [kosode, hakama, tabi, obi]
