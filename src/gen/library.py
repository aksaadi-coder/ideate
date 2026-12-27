"""The Library's people and trees, drawn once here and kept in library.json, which build.py puts into the app.
Run it again (needs shapely) only to change a drawing: python3 src/gen/library.py
People are one outline each, in a box 200 high with the feet at y = 100. Trees are clumps and limbs, so that the
side view, the view from above and the solid tree in 3D all come from the same description."""
import json, math, os, random
from shapely.geometry import Point, Polygon, MultiPoint, LineString
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
def limb(*q):   # joints as (x, y, radius), joined by tapering pieces
    c = [Point(x, y).buffer(r, 24) for x, y, r in q]
    return unary_union([unary_union([a, b]).convex_hull for a, b in zip(c, c[1:])])
def oval(x, y, a, b, turn=0): return affinity.rotate(affinity.scale(Point(x, y).buffer(1, 32), a, b), turn)
def soft(g, r=1.5): return g.buffer(r).buffer(-2 * r).buffer(r)
def close(g, r): return g.buffer(r).buffer(-r)
def head(x, y, k=1.0): return unary_union([oval(x, y, 7.6 * k, 9.8 * k), oval(x, y + 2.5 * k, 8.4 * k, 8.6 * k)])
def ring(x, y, r, w): return Point(x, y).buffer(r, 32).difference(Point(x, y).buffer(r - w, 32))

# Centimetres, feet at 0, y up.
def man():
    torso = Polygon([(-21, 144), (-8, 151), (8, 151), (21, 144), (18, 118), (16, 96), (-16, 96), (-18, 118)])
    return [head(0, 166), limb((0, 158, 5.5), (0, 148, 6.5)), soft(torso, 3),
            limb((-9, 96, 9), (-10, 52, 6.6), (-11, 9, 4.6)), limb((8, 96, 9), (13, 52, 6.6), (15, 9, 4.6)),
            limb((-12, 4, 4), (-17, 3, 3)), limb((16, 4, 4), (23, 3, 3)),
            limb((-20, 141, 6), (-26, 115, 4.8), (-25, 90, 3.8), (-24, 82, 4)), limb((20, 141, 6), (29, 118, 4.8), (18, 99, 4.2))]
def woman():
    coat = Polygon([(-17, 134), (-7, 141), (7, 141), (17, 134), (12, 110), (17, 88), (21, 56), (-20, 56), (-16, 88), (-12, 110)])
    hair = unary_union([oval(0, 158, 9.8, 11), oval(-3, 149, 10, 9)])
    return [head(1, 155, .95), hair, limb((0, 149, 4.6), (0, 138, 5.2)), soft(coat, 3),
            limb((-7, 60, 6.6), (-7, 36, 5.2), (-6, 8, 3.2)), limb((7, 60, 6.6), (10, 36, 5.2), (11, 8, 3.2)),
            limb((-6, 4, 3), (-10, 2.6, 2.4)), limb((11, 4, 3), (17, 2.6, 2.4)),
            limb((-16, 131, 5), (-22, 108, 4), (-22, 84, 3.2)), limb((16, 131, 5), (26, 110, 4), (16, 104, 3.4)),
            soft(Polygon([(18, 104), (32, 104), (34, 82), (17, 82)]), 2), LineString([(19, 103), (17, 136)]).buffer(1.1)]
def stride(k=1, bag=False, skirt=False):   # walking to the right, seen from the side
    p = [oval(4, 165, 8.6, 10.4, -6), limb((1, 156, 5), (-1, 146, 6)), soft(Polygon([(-11, 147), (6, 150), (12, 138), (12, 112), (11, 92), (-11, 92), (-12, 118)]), 3),
         limb((1, 94, 9.5), (15, 54, 6.6), (24, 13, 4.4)), limb((25, 8, 4), (35, 6.5, 2.8)),
         limb((-1, 94, 9.5), (-7, 52, 6.4), (-27, 18, 4.2)), limb((-29, 13, 4), (-25, 4, 2.8), (-21, 2.8, 2.6)),
         limb((-1, 142, 5.6), (-13, 116, 4.6), (-20, 95, 3.6)), limb((2, 142, 5.6), (15, 119, 4.6), (27, 104, 3.6))]
    if skirt: p += [oval(1, 163, 10, 10.5), oval(-5, 152, 7.5, 12, 14), soft(Polygon([(-11, 112), (12, 112), (23, 56), (-20, 54)]), 3)]
    if bag: p += [soft(Polygon([(-29, 92), (-10, 92), (-8, 74), (-31, 74)]), 2)]
    return p
def child(x, k):
    t = [oval(0, 104, 8.6, 9.6), limb((0, 96, 3.8), (0, 89, 4.4)), soft(Polygon([(-11, 88), (11, 88), (12, 58), (-12, 58)]), 3),
         limb((-5, 60, 6), (-6, 32, 4.4), (-7, 6, 3)), limb((5, 60, 6), (7, 32, 4.4), (8, 6, 3)), limb((-7, 3, 2.8), (-11, 2.4, 2.2)), limb((8, 3, 2.8), (13, 2.4, 2.2)),
         limb((11, 85, 3.8), (15, 68, 3.2), (15, 54, 2.8)), limb((-11, 85, 3.8), (-17, 96, 3.2), (-22, 100, 2.8))]
    return [affinity.translate(affinity.scale(g, k, k, origin=(0, 0)), x) for g in t]
def family(): return [affinity.translate(unary_union(man()), -18)] + child(29, 1.02)
def kandura():
    robe = Polygon([(-20, 143), (-8, 150), (8, 150), (20, 143), (18, 112), (20, 60), (23, 9), (-22, 9), (-20, 60), (-18, 112)])
    cloth = Polygon([(-9, 174), (0, 177), (9, 174), (12, 160), (17, 134), (6, 130), (0, 146), (-7, 128), (-17, 134), (-12, 160)])
    return [head(0, 166), soft(cloth, 2.5), soft(robe, 3), limb((-19, 140, 6.4), (-26, 114, 6), (-25, 90, 5.4)), limb((-25, 86, 3.4), (-24, 80, 3.4)),
            limb((19, 140, 6.4), (27, 114, 6), (22, 94, 5.4)), limb((20, 90, 3.4), (17, 88, 3.4)), limb((-10, 6, 3.6), (-13, 3, 3)), limb((10, 6, 3.6), (15, 3, 3))]
def abaya():
    robe = Polygon([(-16, 134), (-6, 142), (6, 142), (16, 134), (17, 108), (22, 60), (29, 3), (-27, 3), (-20, 60), (-15, 108)])
    veil = Polygon([(-8, 165), (0, 168), (8, 165), (11, 152), (14, 132), (0, 126), (-14, 132), (-11, 152)])
    return [head(0, 156, .95), soft(veil, 3), soft(robe, 3), limb((-15, 131, 5.6), (-22, 106, 6), (-10, 92, 6.4)), limb((15, 131, 5.6), (23, 108, 6), (24, 84, 6.6)), limb((24, 78, 3), (24, 73, 3)),
            soft(Polygon([(17, 74), (31, 74), (33, 52), (15, 52)]), 2)]
def cyclist():
    w = [ring(-50, 33, 33, 3.2), ring(53, 33, 33, 3.2)]
    f = [LineString(l).buffer(1.9) for l in [[(-50, 33), (-18, 84)], [(-50, 33), (-4, 30)], [(-4, 30), (-20, 92)], [(-4, 30), (40, 82)], [(-18, 80), (40, 82)], [(53, 33), (38, 94)], [(38, 94), (46, 100)]]] + [limb((-30, 94, 2.6), (-12, 94, 2.2)), Point(-4, 30).buffer(8)]
    r = [oval(21, 165, 8.8, 10.6, -12), limb((16, 156, 5), (12, 147, 6)), limb((9, 144, 10), (-4, 122, 10), (-18, 102, 10.5)), limb((12, 143, 5.4), (24, 118, 4.4), (43, 103, 3.4)),
         limb((-17, 100, 10), (18, 77, 7), (6, 26, 4.4)), limb((6, 20, 3.8), (17, 18, 2.8)), limb((-17, 100, 9), (4, 62, 6.6), (-13, 42, 4.4)), limb((-14, 38, 3.6), (-3, 36, 2.8))]
    return w + f + r

def path(g, tol):
    g = g.simplify(tol); out = []
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.area < 2: continue
        for r in [p.exterior] + list(p.interiors):
            c = list(r.coords)[:-1]; out.append('M' + 'L'.join(f'{round(x, 1):g} {round(y, 1):g}' for x, y in c) + 'Z')
    return ''.join(out)
def person(parts, rnd=1.2):
    g = unary_union(parts); g = close(g, rnd) if rnd else g; x0, y0, x1, y1 = g.bounds; k = 200 / (y1 - y0)
    # The foot of the figure, not the middle of its outline, stands on the point.
    return affinity.translate(affinity.scale(g, k, -k, origin=(0, 0)), 0, 100 + y0 * k)

# --- Trees: heights and widths as parts of the tree's height. clumps [x, y up, z, radius]; limbs [from, to, r0, r1].
R = random.Random(7)
def crown(n, y, rx, ry, r0, r1, flat=0):
    # Clumps over an egg-shaped crown, evenly spread (sunflower order), a little untidy; bigger low down and inside.
    out = [[0, y, 0, min(rx, ry) * .8]]
    for i in range(n):
        t = 1 - 2 * (i + .5) / n; s = math.sqrt(1 - t * t); a = i * 2.39996; j = lambda v: v * (1 + R.uniform(-.1, .1)); r = R.uniform(r0, r1)
        out.append([j(s * math.cos(a) * (rx - r * .75)), y + t * (ry - r * .75) * (.55 if t < 0 and flat else 1), j(s * math.sin(a) * (rx - r * .75)), r])
    return out
def fork(top, hub, n, rx, r0, r1):
    return [[[0, 0, 0], [0, hub, 0], r0, r1 * 1.35]] + [[[0, hub * .94, 0], [math.cos(i * 6.283 / n + .4) * rx, top, math.sin(i * 6.283 / n + .4) * rx], r1, r1 * .45] for i in range(n)]
TREES = {
    'shade': dict(name='Shade tree', h=8, foot=.92, clumps=crown(46, .64, .46, .35, .1, .14), limbs=fork(.6, .28, 5, .24, .028, .02)),
    'street': dict(name='Street tree', h=6, foot=.56, clumps=crown(32, .66, .28, .335, .08, .11), limbs=fork(.62, .34, 3, .1, .018, .013)),
    'acacia': dict(name='Acacia', h=6, foot=1.0, clumps=[[math.cos(i * 2.39996) * .4 * math.sqrt((i + .5) / 40), .82 + R.uniform(-.03, .06) - .12 * (i / 40), math.sin(i * 2.39996) * .4 * math.sqrt((i + .5) / 40), R.uniform(.07, .1)] for i in range(40)], limbs=fork(.76, .3, 6, .3, .026, .018)),
    'palm': dict(name='Palm', h=9, foot=.56, fronds=17, limbs=[[[0, 0, 0], [.012, .4, .006], .026, .019], [[.012, .4, .006], [0, .8, 0], .019, .017]]),
    'cypress': dict(name='Cypress', h=9, foot=.2, spire=1, limbs=[[[0, 0, 0], [0, .1, 0], .016, .016]]),
    'shrub': dict(name='Shrub', h=1.2, foot=1.0, clumps=[[math.cos(i * 2.39996) * .27 * math.sqrt((i + .3) / 24), .2 + .52 * (1 - i / 24) + R.uniform(-.05, .05), math.sin(i * 2.39996) * .27 * math.sqrt((i + .3) / 24), R.uniform(.14, .19)] for i in range(24)], limbs=[]),
}
def frond(i, n):   # the spine of one palm leaf: out and up, then hanging
    a = i * 2.39996; lift = .95 - 1.25 * i / n; q = []
    x, y, d = 0, .8, lift
    for k in range(8):
        q.append([math.cos(a) * x, y, math.sin(a) * x]); x += math.cos(d) * .043; y += math.sin(d) * .043; d -= .27
    return q
def leafy(g, seed, k):   # an edge like leaves instead of a smooth line
    r = random.Random(seed); L = g.exterior.length; n = int(L / k); bits = [g]
    for i in range(n):
        p = g.exterior.interpolate(i * L / n + r.uniform(-.3, .3) * k); bits.append(p.buffer(r.uniform(.22, .5) * k, 6))
    return unary_union(bits)
def big(g): return max(g.geoms, key=lambda p: p.area) if hasattr(g, 'geoms') else g
def side(t):
    S = 200; at = lambda x, y: (x * S, 100 - y * S); bits = []
    leaf = None
    if 'clumps' in t:
        g = big(unary_union([Point(at(x, y)).buffer(r * S, 24) for x, y, z, r in t['clumps']])); leaf = leafy(g, 3, 7)
        if len(t['limbs']) > 1:   # sky between the leaves
            r = random.Random(11); x0, y0, x1, y1 = g.bounds
            for _ in range(60):
                p = Point(r.uniform(x0, x1), r.uniform(y0, y1)); e = g.exterior.distance(p)
                if g.contains(p) and 6 < e < 26: leaf = leaf.difference(unary_union([p.buffer(r.uniform(1, 2.6), 4), Point(p.x + r.uniform(-3, 3), p.y + r.uniform(-3, 3)).buffer(r.uniform(.8, 2), 4)]))
    if 'spire' in t:
        q = [(w * (1 if s else -1), y) for s in (0, 1) for w, y in ([(.03, .05), (.075, .14), (.095, .3), (.09, .5), (.068, .7), (.036, .88), (.004, 1)] if s else [(.004, 1), (.036, .88), (.068, .7), (.09, .5), (.095, .3), (.075, .14), (.03, .05)])]
        leaf = leafy(Polygon([at(*p) for p in q]).buffer(3).buffer(-3), 5, 5)
    if 'fronds' in t:
        fr = []
        for i in range(t['fronds']):
            s = [at(x, y) for x, y, z in frond(i, t['fronds'])]; m = len(s) - 1
            for k in range(m):
                w = 5.5 * math.sin(math.pi * min(1, (k + 1.1) / (m + 1))) + .8; fr.append(limb((*s[k], w * .5), (*s[k + 1], w * .42)))
                for u in (0, .33, .66):   # leaflets hang from the spine
                    x = s[k][0] + (s[k + 1][0] - s[k][0]) * u; y = s[k][1] + (s[k + 1][1] - s[k][1]) * u; o = 1 if x > 0 else -1
                    fr.append(LineString([(x, y), (x + o * w * .7, y + w * 1.7)]).buffer(.75))
        leaf = unary_union(fr + [Point(at(0, .8)).buffer(6)])
    wood = [limb((*at(a[0], a[1]), max(.9, r0 * S)), (*at(b[0], b[1]), max(.7, r1 * S))) for a, b, r0, r1 in t['limbs']]
    g = unary_union(wood + ([leaf] if leaf is not None else []))
    x0, y0, x1, y1 = g.bounds; k = 200 / (100 - y0) if y0 < 100 else 1   # exactly as tall as its box
    return affinity.scale(g, k, k, origin=(0, 100)).intersection(Polygon([(-300, -200), (300, -200), (300, 100), (-300, 100)]))
def above(key, t):   # drawn in a box 200 wide, as wide as the crown
    if 'fronds' in t:
        d = ''
        for i in range(11):
            a = i * 2 * math.pi / 11 + (.12 if i % 2 else 0); L = 96 if i % 2 else 84; b = a + .16; q = lambda r, w: f'{math.cos(w) * r:.1f} {math.sin(w) * r:.1f}'
            d += f'M0 0Q{q(L * .55, a - .2)} {q(L, a)}Q{q(L * .5, b + .12)} 0 0Z'
        return [[d, 0, .4], [d, 3, 1]]
    r = random.Random(len(key)); n = {'cypress': 9, 'shrub': 9, 'street': 13}.get(key, 17); pts = []
    # A cloud outline: one arc per clump of leaves.
    q = [(math.cos(i * 6.28318 / n + r.uniform(-.07, .07)) * R1, math.sin(i * 6.28318 / n) * R1) for i in range(n) for R1 in [r.uniform(78, 88)]]
    d = f'M{q[0][0]:.1f} {q[0][1]:.1f}'
    for i in range(n):
        x, y = q[(i + 1) % n]; c = math.hypot(x - q[i][0], y - q[i][1]); d += f'A{c * .56:.1f} {c * .56:.1f} 0 0 1 {x:.1f} {y:.1f}'
    d += 'Z'; ribs = ''.join(f'M{math.cos(a) * 12:.1f} {math.sin(a) * 12:.1f}L{math.cos(a) * L:.1f} {math.sin(a) * L:.1f}' for i in range(7) for a, L in [(i * 6.28318 / 7 + r.uniform(-.2, .2), r.uniform(38, 62))])
    return [[d, 0, .3], [d, 3, 1], ['M-5 0a5 5 0 1010 0a5 5 0 10-10 0z', 0, 1]] + ([[ribs, 1.8, .7]] if key not in ('shrub',) else [])

# From above: shoulders and head, facing up the page. Widths as parts of the height.
SH = 'M-92 4C-92 -22 -60 -30 0 -30S92 -22 92 4S60 34 0 34S-92 30 -92 4Z'; HD = 'M-34 -4a34 36 0 1068 0a34 36 0 10-68 0z'
one = [[SH, 0, .35], [SH, 5, 1], [HD, 0, 1]]
def oval_d(x, y, a, b): return f'M{x - a:g} {y}a{a:g} {b:g} 0 1 0 {2 * a:g} 0a{a:g} {b:g} 0 1 0 {-2 * a:g} 0z'
pair = [[oval_d(-34, 0, 60, 20), 0, .35], [oval_d(-34, 0, 60, 20), 3, 1], [oval_d(-34, -3, 21, 23), 0, 1], [oval_d(62, 4, 34, 13), 0, .35], [oval_d(62, 4, 34, 13), 3, 1], [oval_d(62, 2, 16, 17), 0, 1]]
bike = [['M0 -98L0 98', 5, 1], ['M-26 -46L26 -46', 4, 1], [oval_d(0, 0, 27, 13), 0, .35], [oval_d(0, 0, 27, 13), 3, 1], [oval_d(0, -10, 10, 11), 0, 1]]
PEOPLE = {
    'man': ('Man standing', 1.8, .3, man(), one, 1.2), 'woman': ('Woman standing', 1.68, .3, woman(), one, 1.2),
    'walkman': ('Man walking', 1.8, .3, stride(), one, 1.2), 'walkwoman': ('Woman walking', 1.7, .3, stride(bag=True, skirt=True), one, 1.2),
    'family': ('Parent and child', 1.8, .56, family(), pair, 1.0), 'kandura': ('Man in a kandura', 1.8, .3, kandura(), one, 1.2),
    'abaya': ('Woman in an abaya', 1.68, .32, abaya(), one, 1.2), 'cyclist': ('Cyclist', 1.75, 1.0, cyclist(), bike, 0),
}
r3 = lambda v: [r3(x) for x in v] if isinstance(v, list) else round(v, 3) if isinstance(v, float) else v
out = {}
for k, (name, h, foot, parts, top, rnd) in PEOPLE.items(): out[k] = dict(cat='person', name=name, h=h, foot=foot, d=path(person(parts, rnd), .35), top=top)
for k, t in TREES.items():
    e = dict(cat='tree', name=t['name'], h=t['h'], foot=t['foot'], d=path(side(t), .35), top=above(k, t), limbs=r3(t['limbs']))
    if 'clumps' in t: e['clumps'] = r3(t['clumps'])
    if 'spire' in t: e['spire'] = 1
    if 'fronds' in t: e['fronds'] = r3([frond(i, t['fronds']) for i in range(t['fronds'])])
    out[k] = e
if __name__ == '__main__':
    s = json.dumps(out, separators=(',', ':')); open(os.path.join(HERE, 'library.json'), 'w').write(s); print(len(s), {k: len(v['d']) for k, v in out.items()})
