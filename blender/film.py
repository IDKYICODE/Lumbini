"""The furniture of the Lumbini Vana film, piece by piece, modelled from the stills. Every piece stands in its own
local frame: back (or wall) at y = 0, front facing -y, floor at z = 0."""
import math, random
import numpy as np
from soft import *          # noqa: F401,F403
from kit import *           # noqa: F401,F403
from decor import *         # noqa: F401,F403
import lib

V_ = 'velvet_soft_g.jpg'; K_ = 'leather_soft_g.jpg'; L_ = 'linen_soft_g.jpg'
_mat = mat


def mean_srgb(tex):
    im = bpy.data.images.load(str(lib.tex_path(tex)), check_existing=True); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return a.reshape(-1, 4)[::97, :3].mean(0)


def mat(name, color='#FFFFFF', rough=.6, metal=0., tex=None, look=False, **k):
    """look=True: `color` is the average colour wanted on screen; the tint is worked out from the texture's own average."""
    if look and tex and name not in lib._mats:
        m = [max(1e-3, (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)) for c in mean_srgb(tex)]; t = [min(1., c / b) for c, b in zip(lin(color), m)]
        color = '#' + ''.join('%02X' % round(255 * (c * 12.92 if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)) for c in t)
    return _mat(name, color, rough, metal, tex, **k)

VELT = mat('velTaupe', '#A99582', .85, tex=V_, look=True, tile=.7)
VELB = mat('velBlue', '#2C4A8C', .8, tex=V_, look=True, tile=.5)
VELG = mat('velGreen', '#566A48', .85, tex=V_, look=True, tile=.5)
VELGD = mat('velGreenDark', '#3A4A3C', .9, tex='knitted_fleece_g.jpg', look=True, tile=.35)
VELE = mat('velEmerald', '#0F4A42', .8, tex=V_, look=True, tile=.4)
VELGT = mat('velGreyTaupe', '#A79888', .85, tex=V_, look=True, tile=.7)
HOUNDL = mat('houndstoothBig', '#FFFFFF', 1., tex='f_houndstooth.jpg', tile=.27)
HOUND = mat('houndstooth', '#FFFFFF', 1., tex='f_houndstooth.jpg', tile=.17)
PLAID = mat('plaidCloth', '#FFFFFF', 1., tex='f_plaid.jpg', tile=.45)
STRIPE = mat('stripeThrow', '#FFFFFF', 1., tex='f_stripe_throw.jpg', tile=.6)
KNIT = mat('knitThrow', '#FFFFFF', 1., tex='f_knit.jpg', tile=.3)
COTTON = mat('cottonCream', '#E9DECC', 1., tex=L_, look=True, tile=.6)
COTTONW = mat('cottonWhite', '#F1ECE3', 1., tex=L_, look=True, tile=.6)
COTTONB = mat('cottonBlueGrey', '#B9BFCB', 1., tex=L_, look=True, tile=.6)
BROWNC = mat('brownCloth', '#86684F', 1., tex=L_, look=True, tile=.4)
TAUPEC = mat('taupeCloth', '#8D7B68', 1., tex=L_, look=True, tile=.4)
DARKC = mat('darkCushion', '#33281F', .9, tex=V_, look=True, tile=.35)
CURT = mat('curtainTaupe', '#A8957E', 1., tex=L_, look=True, tile=.35)
CURTG = mat('curtainGrey', '#8C8177', 1., tex=L_, look=True, tile=.35)
SHEER = mat('sheer', '#FBF9F4', 1., tex=L_, look=True, tile=.4)
LEA_B = mat('leatherMocha', '#6C594C', .5, tex=K_, look=True, tile=.8, gloss=.06)
LEA_K = mat('leatherBlack', '#2B2623', .4, tex=K_, look=True, tile=.8, gloss=.14)
OAKL = mat('oakLight', '#C99A66', .45, tex='oak_veneer_01', look=True, tile=1.1, gloss=.04)
OAKO = mat('oakOrange', '#A78263', .4, tex='oak_veneer_01', look=True, tile=1.1, gloss=.06)
OAKT = mat('tableOak', '#C08548', .35, tex='oak_veneer_01', look=True, tile=1.1, gloss=.1)
WALK = mat('walnutDark', '#5B4234', .4, tex='walnut_veneer', look=True, tile=1.1, gloss=.06)
WALN = mat('walnutWarm', '#A97C58', .42, tex='walnut_veneer', look=True, tile=1.1, gloss=.05)
MARQ = mat('marquina', '#FFFFFF', .08, tex='f_marquina.jpg', tile=.9, gloss=.5)
EMPE = mat('emperador', '#FFFFFF', .1, tex='f_emperador.jpg', tile=.55, gloss=.35)
WHTM = mat('whiteMarbleS', '#FFFFFF', .12, tex='f_marble_floor.jpg', tile=1.2, gloss=.25)
GOLD = mat('goldPolish', '#D9A04E', .18, metal=1., gloss=.55)
BRONZS = mat('bronzeSatin', '#8A6544', .3, metal=1., gloss=.35)
LACT = mat('lacqTaupe', '#A79783', .35, gloss=.08)
LACTD = mat('lacqTaupeDark', '#6F665D', .35, gloss=.08)
INK = mat('inkBlack', '#1A1A1B', .45, gloss=.1)
CHAR = mat('chargerGrey', '#75797C', .6)
LEAFD = mat('leafDeep', '#3F6B34', .5, gloss=.1)
LEAFL = mat('leafLight', '#7C9A45', .6)
PETAL = mat('petalPink', '#F0B7AE', .8)
PETALP = mat('petalPeach', '#F2C79E', .8)
COTB = mat('cottonBoll', '#E9E3DA', 1.)
PAMPAS = mat('pampas', '#D9C4A6', 1.)
STEM = mat('stemBrown', '#6B5238', .9)
GREYP = mat('potGrey', '#A9A4A0', .85)
WHITEP = mat('whitePlastic', '#F1F0EE', .35, gloss=.1)
LEDW = mat('ledWarm', '#FFFFFF', .5, emit='#FFE3BC', es=7, kind='emit')
AMBERG = mat('amberGlow', '#FFFFFF', .6, emit='#E8913A', es=1.6, kind='emit')
SMOKEG = mat('smokedGlass', '#E2DAD0', .05, kind='glass', gloss=.8, double=True)


def rr(x0, y0, x1, y1, r, n=8):
    """Rounded rectangle polygon, counter-clockwise. r: one radius or four (x1y0, x1y1, x0y1, x0y0)."""
    r = (r,) * 4 if not isinstance(r, (tuple, list)) else r; out = []
    for k, (cx, cy, a) in enumerate(((x1, y0, -90), (x1, y1, 0), (x0, y1, 90), (x0, y0, 180))):
        q = max(r[k], 1e-4); cx += -q if k < 2 else q; cy += -q if k in (1, 2) else q; m = n if r[k] > 1e-3 else 0
        for i in range(m + 1): t = math.radians(a + 90 * i / max(m, 1)); out.append((cx + q * math.cos(t), cy + q * math.sin(t)))
    return out


def slab(poly, z0, z1, m, e=.006):
    """Extruded outline with a small eased edge top and bottom (keeps the highlight line real tops have)."""
    c = Vector((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))); R = []
    e = min(e, (z1 - z0) / 2.2)
    for z, k in ((z0, e), (z0 + e, 0), (z1 - e, 0), (z1, e)):
        R.append([(p[0] + (c.x - p[0]) * k / max(.05, (Vector(p) - c).length), p[1] + (c.y - p[1]) * k / max(.05, (Vector(p) - c).length), z) for p in poly])
    loft(R, m)


def rod(a, b, r0, m, r1=None, segs=10):
    a, b = Vector(a), Vector(b); r1 = r0 if r1 is None else r1; t = (b - a).normalized(); s = t.orthogonal().normalized(); u = t.cross(s)
    loft([[p + (s * math.cos(2 * math.pi * k / segs) + u * math.sin(2 * math.pi * k / segs)) * r for k in range(segs)] for p, r in ((a, r0), (b, r1))], m)


def blob(x, y, z, rx, ry, rz, m, seed=0, rough=.0, segs=10, rings=7):
    R = []
    for j in range(rings + 1):
        t = math.pi * (j + .12) / (rings + .24)
        R.append([(x + rx * math.sin(t) * math.cos(2 * math.pi * k / segs) * (1 + rough * fbm((k, j, seed), .8)),
                   y + ry * math.sin(t) * math.sin(2 * math.pi * k / segs) * (1 + rough * fbm((k, j, seed + 4), .8)), z - rz * math.cos(t)) for k in range(segs)])
    loft(R, m)


def cyl_y(x, y0, z, y1, r, m, segs=24):
    a, b = sorted((y0, y1))
    loft([[(x + r * math.cos(2 * math.pi * k / segs), y, z + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)] for y in (a, b)], m)


# ================================================================ living room
def sofa_module(w, seats, left=True, right=True, d=1.02, m=VELT, name='living sofa', cush=True, lv=None):
    """Low modular sofa: channel-tufted block arms, loose seat and back cushions, recessed dark plinth."""
    A = .27
    with piece(name, lv=lv):
        box(-w / 2 + .05, -d + .06, 0, w / 2 - .05, -.05, .08, INK)
        soft(-w / 2 + (.02 if left else 0), -d + .02, .075, w / 2 - (.02 if right else 0), -.005, .25, m, r=.035, div=(6, 4, 1))
        xl, xr = -w / 2 + (A if left else 0), w / 2 - (A if right else 0)
        soft(xl - .02, -.26, .2, xr + .02, 0, .64, m, r=.06, puff=(0, .015, .012), div=(6, 2, 3))
        if left: soft(-w / 2, -d, .09, -w / 2 + A, 0, .645, m, r=.07, puff=(.012, 0, .012), chan=(1, 5, .028), div=(2, 4, 4))
        if right: soft(w / 2 - A, -d, .09, w / 2, 0, .645, m, r=.07, puff=(.012, 0, .012), chan=(1, 5, .028), div=(2, 4, 4))
        cw = (xr - xl) / seats
        for i in range(seats):
            a = xl + cw * i
            soft(a + .006, -d + .015, .235, a + cw - .006, -.24, .445, m, r=.055, puff=(.004, .012, .035), div=(6, 6, 2), wrinkle=.004, wf=4, seed=i)
            if cush:
                with pose(a + cw / 2, -.235, .43, rx=-11):
                    soft(-cw / 2 + .03, -.19, 0, cw / 2 - .03, 0, .42, m, r=.075, puff=(0, .03, .02), div=(6, 2, 5), wrinkle=.006, wf=5, seed=i + 9)


def laid_throw(x0, x1, prof, m, name='throw', seed=0, flare=.0, t=.008):
    """A folded throw that follows the profile `prof` (points (y, z) on the surface it lies on), with soft lengthwise folds."""
    P = spline([(0, y, z) for y, z in prof], 8); r = random.Random(seed); nx = 22; V = []; UV = []; s = 0.
    for i, p in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = (b - a).normalized(); n = Vector((0, -d.z, d.y)); n = -n if n.z < -.2 or (abs(n.z) <= .2 and n.y > 0) else n; s += (p - P[i - 1]).length if i else 0
        for k in range(nx + 1):
            u = k / nx; lift = .012 + .013 * (1 + math.sin(u * 19 + 1.3 * math.sin(s * 3 + seed))) * (.35 + .65 * math.sin(math.pi * u)) + .006 * fbm((u * 2, s * 2, seed), 1.5)
            q = p + n * lift; V.append((x0 + (x1 - x0) * u + .02 * math.sin(s * 4 + seed) + flare * s * (u - .5), q.y, q.z)); UV.append(((x1 - x0) * u * 1.25, s))
    W = nx + 1; G = [[j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i] for j in range(len(P) - 1) for i in range(nx)]
    with piece(name, 'decor', seg=1.) as it: it['shelf'] = True; sheet([Vector(v) for v in V], G, UV, m, t)


def folded_throw(obj, xc, w, m, name='throw', hang=.3, back=.2, seed=0, t=.012):
    """A neatly folded throw laid straight over the back and seat of a finished sofa `obj` (local frame: back at y = 0,
    seat toward -y): level hems, the weave runs square, shallow folds only where it hangs free."""
    from mathutils.bvhtree import BVHTree
    M = lib._frame[-1]; I = M.inverted(); tree = BVHTree.FromPolygons([I @ (obj.matrix_world @ v.co) for v in obj.data.vertices], [tuple(p.vertices) for p in obj.data.polygons])
    nx, ny = 20, 110; xs = np.linspace(xc - w / 2, xc + w / 2, nx)
    def face(d):                                                     # outermost front (d = 1) / back (d = -1) of the sofa behind the cloth
        ys_ = [h.y for x in xs for z in np.linspace(.15, .7, 24) for h in [tree.ray_cast(Vector((x, -3. * d, z)), Vector((0, d, 0)))[0]] if h]
        return min(ys_) if d > 0 else max(ys_)
    yf, yb = face(1), face(-1); ys = np.linspace(yb - .004, yf + .004, ny); H = np.full((ny, nx), -1.)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            h = tree.ray_cast(Vector((x, y, 2.)), Vector((0, 0, -1)))[0]
            if h: H[j, i] = h.z
    blur = lambda a: (lambda p: (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * p[1:-1, 1:-1]) / 6)(np.pad(a, 1, mode='edge'))
    C = H.copy()
    for _ in range(60): C = np.maximum(blur(C), H)                    # bridge seams and the seat/back crease, never below the sofa
    C += .006; top = float(C.max()); seat = float(C[int(ny * .8)].mean()); ph = random.Random(seed).uniform(0, 6); paths = []
    for i in range(nx):
        u = i / (nx - 1); f = .5 + .5 * math.sin(u * 12.5 + ph); P = []
        P += [(yb + .008 + .012 * f * (1 - k / 8), top - .07 - back * (1 - k / 8)) for k in range(8)]          # down the back
        P += [(ys[j], C[j, i]) for j in range(ny) if C[j, i] > (top - .07 if j < ny // 4 else seat - .05)]
        P += [(yf - .008 - .014 * f * k / 8, seat - .05 - hang * k / 8) for k in range(1, 9)]                   # down the front
        P = np.array(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, d[-1], 91); P = np.c_[np.interp(q, d, P[:, 0]), np.interp(q, d, P[:, 1])]
        for _ in range(2): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        paths.append(P)
    A = np.array(paths); arc = np.r_[0, np.cumsum(np.hypot(*np.diff(A.mean(0), axis=0).T))]; n = A.shape[1]           # one arc length for all: the pattern stays square
    V = [Vector((xs[i], *A[i, k])) for i in range(nx) for k in range(n)]; UV = [(xs[i] - xs[0], arc[k]) for i in range(nx) for k in range(n)]
    G = [[i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k] for i in range(nx - 1) for k in range(n - 1)]
    with piece(name, 'decor', seg=1.) as it: it['shelf'] = True; sheet(V, G, UV, m, t)


def chaise_block(w, d, m=VELT, n=6, name='living ottoman', lv=None, h=.42):
    """Channel-tufted ottoman with the seams running front to back."""
    with piece(name, lv=lv):
        box(-w / 2 + .05, -d + .05, 0, w / 2 - .05, -.05, .08, INK)
        soft(-w / 2, -d, .075, w / 2, 0, .24, m, r=.035, div=(6, 6, 1))
        soft(-w / 2, -d, .225, w / 2, 0, h, m, r=.06, puff=(0, 0, .02), chan=(1, n, .03), div=(5, 4, 2))


def cushion_at(x, y, z, s, m, rz=0., lean=14., t=.17, seed=0, name='cushion', w=None):
    with piece(name, 'decor') as it:
        it['shelf'] = True
        with pose(x, y, z, rx=-lean, rz=rz): pillow(w or s, s, t, m, seed=seed)


def marble_coffee_table(lv=None, L=1.5, W=1.0, h=.4):
    """Black gold-veined marble top with chamfered corners, bronze edge band, faceted bronze pedestal."""
    def oct_(l, w, c):
        return [(-l / 2 + c, -w / 2), (l / 2 - c, -w / 2), (l / 2, -w / 2 + c), (l / 2, w / 2 - c), (l / 2 - c, w / 2), (-l / 2 + c, w / 2), (-l / 2, w / 2 - c), (-l / 2, -w / 2 + c)]
    with piece('living coffee table', 'table', lv):
        prism(oct_(L, W, .22), h - .05, h - .012, BRONZS); prism(oct_(L - .012, W - .012, .216), h - .012, h, MARQ)
        loft([[(*p, z) for p in oct_(L * k, W * k * 1.05, .1)] for z, k in ((0, .46), (.02, .46), (h - .05, .4))], BRONZS)


def ring_figure():
    """Polished gold figure sitting on the table edge, holding up a ring. Sits at the origin, legs hanging toward -y."""
    with piece('gold ring figure', 'decor') as it:
        it['shelf'] = True; g = GOLD
        sweep([(0, .03, .03), (0, .035, .09), (0, .02, .16), (0, .015, .205)], lambda t: (.034 - .012 * abs(t - .5) * 2 + .012 * (t > .7), .02 + .006 * (t < .4)), g, up=(0, 1, 0), segs=12)
        blob(0, .005, .262, .02, .023, .028, g); rod((0, .012, .2), (0, .007, .245), .009, g)
        for s in (-1, 1):
            sweep([(s * .018, .03, .032), (s * .025, -.06, .05), (s * .027, -.115, .035), (s * .024, -.118, -.12), (s * .022, -.11, -.29)], lambda t: (.019 - .011 * t,) * 2, g, up=(1, 0, 0), segs=10)
            sweep([(s * .022, -.105, -.29), (s * .022, -.13, -.305), (s * .022, -.16, -.31)], (.009, .006), g, segs=8)
        sweep([(.034, .015, .19), (.06, .0, .14), (.045, -.035, .09), (.03, -.07, .07)], lambda t: (.011 - .004 * t,) * 2, g, up=(0, 1, 0), segs=8)
        sweep([(-.034, .015, .19), (-.06, -.01, .22), (-.075, -.03, .27)], lambda t: (.011 - .004 * t,) * 2, g, up=(0, 1, 0), segs=8)
        sweep([(-.09, -.035 + .105 * math.cos(a), .375 + .105 * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]], (.0065, .0065), g, up=(1, 0, 0), segs=8, n=3, closed=True)


def rose(x, y, z, r, m, seed=0):
    rnd = random.Random(seed)
    for k, (q, n, o) in enumerate(((1., 5, .0), (.74, 5, .006), (.46, 4, .012))):
        for i in range(n):
            a = 2 * math.pi * (i + .5 * k) / n + rnd.uniform(-.15, .15); V = []
            for v in range(4):
                for u in range(5):
                    t = v / 3; w = (u / 4 - .5) * 1.5; R = r * q * (.25 + .85 * math.sin(t * 1.9)); hh = r * (t * 1.25 - .15 - .22 * abs(w) * t) + o
                    V.append((x + R * math.cos(a + w * .75), y + R * math.sin(a + w * .75), z + hh))
            surf(V, [[v * 5 + u, v * 5 + u + 1, v * 5 + u + 6, v * 5 + u + 5] for v in range(3) for u in range(4)], m)


def leaf(base, d, L, W, m, bend=.5, fold=.25, n=6, wave=0.):
    """One leaf: grows from base along d, bending down, folded at the midrib."""
    b = Vector(base); d = Vector(d).normalized(); s = d.cross(Vector((0, 0, 1))); s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0)); u = s.cross(d); V = []
    for i in range(n + 1):
        t = i / n; w = W / 2 * (math.sin(math.pi * min(1, t * .97 + .03) ** .75) ** .8 if 0 < t < 1 else .03)
        c = b + d * L * t * (1 - .25 * bend * t) - Vector((0, 0, 1)) * bend * L * t * t * .55
        for k in (-1, -.5, 0, .5, 1): V.append(c + s * w * k + u * (abs(k) * w * fold - (0 if k else w * .06)) + u * wave * w * math.sin(t * 14) * abs(k))
    surf(V, [[i * 5 + k, i * 5 + k + 1, i * 5 + k + 6, i * 5 + k + 5] for i in range(n) for k in range(4)], m)


def glass_vase(x, y, z, h, r, m=GLASSW, neck=.72):
    lathe(x, y, z, [(0., .004), (r * .95, .004), (r, .02), (r * neck, h * .8), (r * neck * 1.06, h), (r * neck, h), (r * neck * .93, h * .8), (r * .9, .03), (0., .016)], m, 24)


def rose_bouquet(n=9, m=PETAL, h=.2, sp=.11, seed=1, name='roses in a glass vase'):
    rnd = random.Random(seed)
    with piece(name, 'decor') as it:
        it['shelf'] = True; glass_vase(0, 0, 0, h, .055, neck=.8)
        for k in range(n):
            a = k * 2.4; q = sp * math.sqrt((k + .5) / n); x, y = q * math.cos(a), q * math.sin(a); z = h + .13 - .5 * q + rnd.uniform(-.015, .015)
            rod((x * .15, y * .15, .02), (x, y, z), .0022, LEAFL, segs=5); rose(x, y, z, .032, m, k)
            for j in range(3): b = a + j * 2.1; leaf((x * .8, y * .8, z - .05 - .02 * j), (math.cos(b), math.sin(b), .35), .075, .04, LEAFD, .4, n=4)


def open_book(m=PAPER):
    with piece('open book', 'decor') as it:
        it['shelf'] = True; n = 8
        for s in (-1, 1):
            V = [(s * .15 * i / n, (j - .5) * .22, .006 + .022 * math.sin(math.pi * min(1, i / n * .88 + .12)) ** .8 * (1 - .4 * i / n)) for j in (0, 1) for i in range(n + 1)]
            F = [[i, i + 1, n + 2 + i, n + 1 + i] for i in range(n)]; surf(V, F if s > 0 else [f[::-1] for f in F], m)
            box(s * .002, -.113, 0, s * .153, .113, .005, CLOTH[1])


def big_leaf_plant(h=1.9, n=9, seed=0, pot=GREYP, pr=.22, ph=.42, name='bird of paradise', lv=None, spread=1.):
    """Strelitzia / banana-leaf plant as in the film: long stalks, broad paddles."""
    rnd = random.Random(seed)
    with piece(name, 'plant', lv):
        lathe(0, 0, 0, [(0, 0), (pr * .72, 0), (pr * .8, .03), (pr, ph), (pr - .025, ph), (pr - .04, ph * .9), (0, ph * .9)], pot, 28); cyl(0, 0, ph * .86, ph * .905, pr - .035, SOIL, 20)
        for k in range(n):
            a = k * 2.4 + rnd.uniform(-.3, .3); t = (k + 1) / n; H = h * (.45 + .4 * t); out = spread * (.34 - .2 * t) * h * .62
            top = Vector((out * math.cos(a), out * math.sin(a), H)); b = Vector((.03 * math.cos(a), .03 * math.sin(a), ph * .88)); mid = b.lerp(top, .5) + Vector((0, 0, .08 * h))
            sweep([b, mid, top], lambda q: (.011 - .005 * q,) * 2, LEAFD, up=(math.sin(a), -math.cos(a), 0), segs=6, n=4)
            leaf(top, (top - mid).normalized() + Vector((0, 0, .25)), .5 * h * rnd.uniform(.57, .75), .2 * h * rnd.uniform(.6, .75), LEAFD, bend=.75 - .35 * t, fold=.22, n=10, wave=.03)


def areca(h=1.6, n=11, seed=0, pot=GREYP, pr=.23, ph=.62, name='areca palm', lv=None):
    with piece(name, 'plant', lv):
        lathe(0, 0, 0, [(0, 0), (pr * .78, 0), (pr * .82, .02), (pr, ph), (pr - .02, ph), (pr - .035, ph * .92), (0, ph * .92)], pot, 32); cyl(0, 0, ph * .88, ph * .925, pr - .03, SOIL, 20)
        for k in range(n):
            a = k * 2.4; t = (k + .5) / n; R = h * .42 * (1.05 - .55 * t); H = h * (.35 + .5 * t); b = Vector((.04 * math.cos(a), .04 * math.sin(a), ph * .9)); e = Vector((R * math.cos(a), R * math.sin(a), ph + H * .78))
            Q = [b, b.lerp(e, .45) + Vector((0, 0, H * .34)), e]; P = spline(Q, 8); sweep(Q, lambda q: (.008 - .006 * q,) * 2, LEAFL, up=(math.sin(a), -math.cos(a), 0), segs=5, n=5)
            for i in range(5, len(P) - 1):
                tt = (P[i + 1] - P[i - 1]).normalized(); sd = tt.cross(Vector((0, 0, 1))).normalized(); q = (i - 5) / (len(P) - 6)
                for s in (-1, 1): leaf(P[i], sd * s + tt * .9 + Vector((0, 0, .1)), h * (.2 - .09 * q), .02 * h / 1.6, LEAFD, bend=.5, fold=.3, n=3)


def twig_plant(h=.3, seed=0, m=LEAFL, n=5, vase=GLASSW, vh=.16, vr=.04, name='branch in a vase', leafl=.05):
    rnd = random.Random(seed)
    with piece(name, 'decor') as it:
        it['shelf'] = True; lathe(0, 0, 0, [(0, .003), (vr * .7, .003), (vr, vh * .35), (vr * .45, vh * .85), (vr * .6, vh), (vr * .5, vh), (vr * .35, vh * .84), (0, .02)], vase, 20)
        for k in range(n):
            a = k * 2.4; e = Vector((.3 * h * math.cos(a) * rnd.uniform(.5, 1), .3 * h * math.sin(a) * rnd.uniform(.5, 1), vh + h * rnd.uniform(.65, 1))); Q = [(0, 0, .02), (0, 0, vh), e]; P = spline(Q, 6)
            sweep(Q, (.0018, .0018), STEM, up=(0, 1, 0), segs=4, n=4)
            for i in range(7, len(P)): b = rnd.uniform(0, 6.3); leaf(P[i], (math.cos(b), math.sin(b), .5), leafl, leafl * .5, m, .3, n=3)


# ================================================================ dining
def dining_table(L=2.1, W=1.0, lv=None):
    with piece('dining table', 'table', lv):
        soft(-L / 2, -W / 2, .71, L / 2, W / 2, .755, OAKT, r=.008, div=(8, 5, 0), band=1)
        box(-.55, -.2, .03, .55, .2, .71, WALK, bevel=.006); box(-.75, -.28, 0, .75, .28, .035, WALK, bevel=.006)


def round_back_chair(m=VELB, leg=OAKT, name='dining chair', kind='under', lv=None):
    """Upholstered chair with the wrap-round tube back of the film. Faces -y (seat front), back toward +y."""
    with piece(name, kind, lv):
        soft(-.245, -.25, .4, .245, .235, .485, m, r=.04, puff=(0, 0, .018), div=(4, 4, 1), warp=lambda p: (p.x * (1 - .16 * max(0, p.y / .24) ** 2), p.y, p.z))
        P = [(-.262, -.12, .655), (-.285, .05, .69), (-.2, .235, .755), (0, .3, .785), (.2, .235, .755), (.285, .05, .69), (.262, -.12, .655)]
        sweep(P, lambda t: tuple(v * min(1, (12 * min(t, 1 - t) + .12)) ** .5 for v in (.026 + .008 * math.sin(math.pi * t), .024 + .056 * max(0, math.sin(math.pi * t)) ** 1.6)), m, segs=14, n=7, power=2.6)
        for s in (-1, 1):
            rod((s * .225, -.21, .42), (s * .262, -.1, .64), .014, leg, .011); rod((s * .225, -.215, .43), (s * .25, -.25, 0), .019, leg, .011)
            rod((s * .2, .2, .42), (s * .22, .215, .74), .014, leg, .012); rod((s * .2, .2, .43), (s * .235, .27, 0), .019, leg, .011)
        rod((-.2, .2, .4), (.2, .2, .4), .012, leg); rod((-.22, -.21, .4), (.22, -.21, .4), .012, leg)


def place_setting():
    """Grey charger, two plates and a bowl; black spoon and fork with the glass to the left, napkin with cutlery to the right. Diner at -y."""
    with piece('place setting', 'decor', seg=1.) as it:
        it['shelf'] = True
        for r, z, h, m in ((.165, 0, .006, CHAR), (.135, .006, .012, CERAMIC), (.105, .016, .012, CERAMIC)):
            lathe(0, 0, z, [(0, 0), (r * .7, .0), (r, h), (r - .004, h + .002), (r * .68, .003), (0, .003)], m, 30)
        lathe(0, 0, .024, [(0, 0), (.035, 0), (.066, .042), (.062, .043), (.032, .006), (0, .005)], CERAMIC, 26)
        rbox(.2, -.1, 0, .265, .12, .01, CLOTH[0], .003, 1)
        for x in (.222, .243): rod((x, -.07, .013), (x, .03, .013), .0028, STEEL, segs=5); box(x - .008, .03, .011, x + .008, .085, .014, STEEL)
        for x in (-.2, -.222): rod((x, -.08, .003), (x, .035, .003), .0028, INK, segs=5); blob(x, .055, .004, .012, .022, .004, INK, segs=8, rings=4)
        lathe(-.215, .125, 0, [(0, .0), (.033, .001), (.033, .003), (.0035, .009), (.0035, .085), (.02, .1), (.034, .135), (.036, .17), (.031, .205), (.029, .205), (.034, .168), (.031, .135), (.0, .1)], GLASSW, 20)


def cotton_vase():
    with piece('cotton stems', 'decor') as it:
        it['shelf'] = True; lathe(0, 0, 0, [(0, 0), (.04, 0), (.052, .05), (.028, .13), (.022, .17), (.028, .18), (.0, .17)], INK, 24); rnd = random.Random(4)
        for k in range(8):
            a = k * 2.4; e = Vector((.1 * math.cos(a) * rnd.uniform(.4, 1.), .1 * math.sin(a) * rnd.uniform(.4, 1.), rnd.uniform(.27, .4))); rod((0, 0, .15), e, .0022, STEM, segs=5)
            for j in range(3): blob(e.x + rnd.uniform(-.018, .018), e.y + rnd.uniform(-.018, .018), e.z - j * .03, .015, .015, .014, COTB, seed=k * 3 + j, rough=.3, segs=8, rings=5)


def plant_box():
    with piece('plant on a box', 'decor') as it:
        it['shelf'] = True; box(-.12, -.085, 0, .12, .085, .035, LACTD, bevel=.003); cyl(.02, 0, .035, .1, .035, CERAMIC, 20, r2=.045)
        rnd = random.Random(8)
        for k in range(14): a = k * 2.4; leaf((.02, 0, .095), (math.cos(a), math.sin(a), .9 + .5 * (k % 3)), rnd.uniform(.05, .09), .03, LEAFL, .5, n=4)


def loop_pendant(zc, zp, L=1.75, lv=None):
    """Overlapping rounded-trapezoid loops in black and brushed gold, LED on the inner edge, hung on fine wires."""
    def loop(l, w, sk, rx, ry, rz, dz, m, dx=0.):
        q = [Vector(p) for p in ((-l / 2 + sk, -w / 2), (l / 2, -w / 2), (l / 2 - sk, w / 2), (-l / 2, w / 2))]; P = []
        for i in range(4):
            a, b, c = q[i - 1], q[i], q[(i + 1) % 4]; u, v = (a - b).normalized(), (c - b).normalized()
            P += [b + u * .16, b + (u + v) * .045, b + v * .16, b.lerp(c, .5)]
        with pose(dx, 0, zp + dz, rx=rx, ry=ry, rz=rz):
            sweep([(p.x, p.y, 0) for p in P], (.011, .016), m, segs=8, n=4, closed=True, power=5)
            sweep([(p.x * .985, p.y * .97, -.014) for p in P], (.0055, .003), LEDW, segs=6, n=4, closed=True, power=4)
            for p in (P[3], P[11]): rod((p.x, p.y, .01), lib._frame[-1].inverted() @ (lib._frame[-2] @ Vector((dx, 0, zc))), .0012, INK, segs=4)
    with piece('dining pendant', 'hang', lv, seg=1.):
        cyl(0, 0, zc - .03, zc, .06, BRONZS, 24)
        loop(L, .62, .28, 9, 7, 0, 0, BLACKM); loop(L * .8, .5, -.22, -11, -8, 14, .16, GOLD, .08); loop(L * .62, .4, .2, 13, 4, -12, .3, BLACKM, -.1)


# ================================================================ beds and bedroom pieces (headboard against y = 0)
def duvet(w, y0, y1, z0, z1, m, seed=0, r=.09, puff=.03, wr=.012):
    soft(-w / 2, y0, z0, w / 2, y1, z1, m, r=r, puff=(.015, .01, puff), div=(14, 16, 3), wrinkle=wr, wf=2.6, seed=seed)


def pillows(w, y, z, m, pw=.72, ph=.48, t=.2, lean=32, rows=1, seed=0, gap=.02):
    for r in range(rows):
        for s in (-1, 1):
            with pose(s * (pw / 2 + gap), y - .2 * r, z + .02 * (rows - 1 - r), rx=-lean - 9 * r, rz=s * -3 + 2 * r): pillow(pw, ph, t, m, seed=seed + r + (s > 0))


def _fold(u, z):
    """Uneven tension creases of a tucked sheet (-1..1): sharp on one side, soft on the other, stronger near the tuck."""
    v = fbm((u * 2.1, z * .8, 3.), 1., 5) * 5 + u * 9; s = abs(math.sin(v)) ** .6; return (s - .62) * (1.25 - .7 * max(0, min(1, (z - .31) / .3)))


def bed_master(lv=None):
    W, L = 1.9, 2.12
    with piece('master bed', 'furn', lv):
        box(-.6, -L + .55, 0, .6, -.35, .225, INK)
        soft(-W / 2 - .06, -L - .05, .22, W / 2 + .06, -.06, .325, LEA_B, r=.016, div=(8, 8, 1), wrinkle=.0015)
        P = spline([(x, y, 0) for x, y in ((-W / 2 - .2, -.4), (-W / 2 - .17, -.2), (-W / 2 - .06, -.07), (-W / 2 + .2, -.045), (0, -.04), (W / 2 - .2, -.045), (W / 2 + .06, -.07), (W / 2 + .17, -.2), (W / 2 + .2, -.4))], 6)
        R = []
        for i, p in enumerate(P):                           # one bent leather shell, swept round into wings that taper forward
            a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; t = (b - a).normalized(); n = Vector((-t.y, t.x, 0)); k = abs(p.x) / (W / 2 + .2); edge = max(0, min(1, (-.04 - p.y) / .36))
            top = 1.06; bot = .2 + .02 * edge; th = .032 * (1 - .45 * edge); fl = lambda q: Vector((math.copysign(1, p.x) * (.02 - .16 * (1 - (lambda t: t * t * (3 - 2 * t))(max(0, min(1, (q - .3) / .6))))) * max(0, min(1, (k - .72) / .28)), .0, 0))      # wings lean outward toward the top
            R.append([p + n * th * o + Vector((0, 0, bot + (top - bot) * z)) + fl(z) for o, z in ((-1, 0), (-1, .25), (-1, .4), (-1, .52), (-1, .64), (-1, .76), (-1, .88), (-1, .96), (-.75, .99), (0, 1), (.75, .99), (1, .96), (1, .88), (1, .76), (1, .64), (1, .52), (1, .4), (1, .25), (1, 0))])
        loft(R, LEA_B)
        soft(-W / 2 + .02, -L + .03, .3, W / 2 - .02, -.08, .46, COTTONW, r=.05, div=(6, 6, 1))
        soft(-W / 2 - .025, -L, .31, W / 2 + .025, -.5, .61, COTTON, r=.055, puff=(.012, .01, .022), div=(46, 40, 5), wrinkle=.006, wf=3.5, seed=3,
             warp=lambda p: p + Vector((0 if abs(p.x) < W / 2 - .04 else math.copysign(1, p.x) * .011 * _fold(p.y, p.z), -.012 * _fold(p.x + 5, p.z) if p.y < -L + .06 else 0, .008 * _fold(p.x * .6 + p.y * .8, .6) if p.z > .57 else 0)))
        soft(-W / 2 + .04, -.62, .44, W / 2 - .04, -.1, .585, COTTON, r=.06, puff=(0, 0, .015), div=(6, 4, 1), wrinkle=.006)
        sweep([(-W / 2 + .06, -.17, .67), (0, -.165, .67), (W / 2 - .06, -.17, .67)], lambda t: (.085 * min(1, 8 * min(t, 1 - t) + .55),) * 2, COTTON, segs=14, n=8)
        pillows(W, -.36, .585, COTTON, .86, .56, .22, 38, 2, 1)
    with piece('master bed cushion', 'decor') as it:
        it['shelf'] = True
        with pose(.1, -.74, .61, rx=-46, rz=8): pillow(.6, .58, .17, DARKC, seed=2)
    col = [boxcol(-W / 2 - .05, -L, .3, W / 2 + .05, -.5, .657, .09), boxcol(-W / 2 - .08, -L - .06, .16, W / 2 + .08, -.06, .33)]
    with piece('master throws', 'decor') as it:
        it['shelf'] = True
        a = drape('runner_hound', -.05, -1.2, .74, 2.8, .62, HOUNDL, col, cell=.035, thick=.008, floor=.0, crumple=.9)
        drape('runner_brown', -.08, -1.6, .8, 3., .52, BROWNC, col + [a], cell=.035, thick=.009, floor=.0, seed=3, crumple=1.)


def nightstand_taupe(lv=None, name='master nightstand'):
    """Curved taupe lacquer drawer box, brown marble top in a brass tray edge, pairs of slim chrome legs, shelf below."""
    with piece(name, 'furn', lv):
        out = lambda g=0: rr(-.3 + g, -.44 + g, .3 - g, -.02 - g, .1 - g)
        slab(out(), .32, .52, LACT); slab(out(.004), .52, .532, GOLD, .002); slab(out(.012), .53, .545, EMPE, .002); slab(out(.02), .14, .165, LACT)
        box(-.2, -.446, .335, .2, -.44, .505, LACT, bevel=.002); box(-.2, -.45, .5, .2, -.44, .506, GOLD)
        for x in (-.285, .285):
            for y in (-.39, -.07):
                for d in (-.011, .011): rod((x, y + d, 0), (x, y + d, .46), .0075, CHROME, segs=8)


def squiggle_sconce(x, y, z, h=.62, flip=1):
    """LED tube looping round a slim bronze rod."""
    with piece('squiggle sconce', 'hang', seg=1.):
        with pose(x, y, z):
            rod((0, -.05, -h / 2), (0, -.05, h / 2), .008, BRONZS); cyl_y(0, 0, -.06, -.03, .035, BRONZS); rod((0, 0, -.06), (0, -.05, -.06), .008, BRONZS)
            P = [(0, -.065, h * .44), (flip * .035, -.075, h * .56), (flip * .1, -.08, h * .52), (flip * .125, -.08, h * .34), (flip * .09, -.075, h * .12), (0, -.07, -.06), (-flip * .022, -.068, -h * .2), (0, -.065, -h * .42)]
            sweep(P, (.0085, .0085), LEDW, up=(0, 1, 0), segs=8, n=7)


def bed_guest(lv=None):
    W, L = 1.9, 2.1
    with piece('guest bed', 'furn', lv):
        box(-W / 2 + .12, -L + .14, 0, W / 2 - .12, -.1, .12, WALK, bevel=.004)
        for s in (-1, 1):
            a, b = sorted((s * .004, s * (W / 2 + .08)))
            soft(a, -L - .04, .12, b, -.1, .37, VELGT, r=.04, puff=(0, .004, 0), div=(5, 8, 2)); soft(a, -.13, .1, b, 0, 1.04, VELGT, r=.06, puff=(0, .02, .0), div=(5, 1, 6))
        soft(-W / 2 + .02, -L + .03, .34, W / 2 - .02, -.12, .56, COTTONW, r=.07, puff=(0, 0, .01), div=(6, 6, 1))
        duvet(W + .02, -L - .01, -.62, .36, .62, COTTONB, 5, wr=.014)
        pillows(W, -.34, .57, COTTONW, .76, .48, .2, 40, 1, 4)
        with pose(.12, -.56, .59, rx=-58, rz=-4): pillow(.74, .46, .18, COTTONB, seed=1)
    col = [boxcol(-W / 2 - .02, -L, .35, W / 2 + .02, -.1, .645, .09), boxcol(-W / 2 - .1, -L - .05, .1, W / 2 + .1, -.1, .375)]
    with piece('guest bedding', 'decor') as it:
        it['shelf'] = True
        a = drape('duvet_fold', 0, -.86, .72, 2.5, .5, COTTONW, col, cell=.045, thick=.012, floor=.0)
    with piece('guest throws', 'decor') as it:
        it['shelf'] = True
        k = drape('guest_knit', 0, -1.42, .72, 2.5, .6, KNIT, col + [a], cell=.045, thick=.012, floor=.0, crumple=.45)
        drape('guest_brown', 0, -1.34, .78, 2.46, .3, BROWNC, col + [a, k], cell=.035, thick=.008, floor=.0, crumple=.5, seed=3)


def nightstand_guest(open_side=1, lv=None, name='guest nightstand'):
    """Oak body with wrapped boucle ends, a door and an open black niche with a shelf."""
    with piece(name, 'furn', lv):
        box(-.26, -.39, 0, .26, -.03, .03, INK); box(-.3, -.42, .03, .3, -.01, .52, OAKL, bevel=.006); rbox(-.315, -.43, .52, .315, 0, .545, OAKL, .012, 2)
        for s in (-1, 1):
            for k in range(3): soft(s * .3 - .045, -.435, .05 + k * .155, s * .3 + .045, -.005, .2 + k * .155, TAUPEC, r=.035, div=(1, 3, 1), band=2)
        a, b = sorted((open_side * .03, open_side * .25)); box(a, -.428, .05, b, -.42, .5, INK); box(a, -.5, .27, b, -.42, .282, INK)
        for x in (a, b): box(x - .006, -.5, .05, x + .006, -.42, .5, INK)
        for z in (.05, .494): box(a, -.5, z, b, -.42, z + .006, INK)
        for k in range(4): box(a + .03 + k * .026, -.495, .062, a + .052 + k * .026, -.43, .2 + .015 * (k % 3), (PAPER, INK, PAPER, CLOTH[6])[k])
        blob((a + b) / 2, -.46, .322, .038, .032, .038, CERAMIC, segs=14, rings=9)


def mushroom_lamp():
    with piece('gold mushroom lamp', 'decor') as it:
        it['shelf'] = True; cyl(0, 0, 0, .02, .085, WHTM, 28); cyl(0, 0, .015, .34, .07, WHTM, 28, r2=.066); cyl(0, 0, .42, .46, .06, WHTM, 24)
        lathe(0, 0, .31, [(.19, 0), (.196, .02), (.196, .05), (.175, .09), (.1, .115), (0, .12)], GOLD, 40); lathe(0, 0, .31, [(.0, .02), (.185, .002)], LAMP, 32)
    LIGHTS.append(('POINT', tuple(lib._frame[-1] @ Vector((0, 0, .26))), 9, .06, (1, .8, .55), 0))


def rod_pendant(x, y, z, zc, h=.27):
    with piece('rod pendant', 'hang', seg=1.):
        rod((x, y, z + h), (x, y, zc), .0022, INK, segs=4); cyl(x, y, zc - .02, zc, .035, INK, 16); cyl(x, y, z + h * .72, z + h, .032, INK, 20); cyl(x, y, z, z + .012, .032, INK, 20)
        cyl(x, y, z + .02, z + h * .72, .018, LEDW, 14); cyl(x, y, z + .012, z + h * .72, .03, GLASSW, 20, cap=False)
        for a in (0, 2.09, 4.19): c, s = .031 * math.cos(a), .031 * math.sin(a); rod((x + c, y + s, z), (x + c, y + s, z + h * .75), .0016, INK, segs=4)
    LIGHTS.append(('POINT', tuple(lib._frame[-1] @ Vector((x, y, z + .1))), 5, .03, (1, .8, .58), 0))


def cone_pendant(x, y, z, zc, h=.42):
    with piece('marble cone pendant', 'hang', seg=1.):
        rod((x, y, z + h), (x, y, zc), .0022, INK, segs=4); cyl(x, y, zc - .025, zc, .04, INK, 20)
        lathe(x, y, z, [(.085, 0), (.088, .006), (.062, h * .5)], INK, 28); lathe(x, y, z + h * .5, [(.062, 0), (.03, h * .46), (.012, h * .5), (0, h * .5)], WHTM, 28); lathe(x, y, z + .02, [(0, .01), (.078, 0)], LAMP, 20)
    LIGHTS.append(('SPOT', tuple(lib._frame[-1] @ Vector((x, y, z))), 18, .04, (1, .78, .52), 110))


def marble_disc(x, y, z, r=.42):
    """Off-centre discs: black-gold marble, white marble, gold button."""
    with piece('marble disc art', 'hang'):
        cyl_y(x, y, z, y - .03, r + .008, GOLD, 64); cyl_y(x, y - .03, z, y - .034, r, MARQ, 64)
        cyl_y(x + .06, y - .034, z - .08, y - .05, r * .64 + .006, GOLD, 56); cyl_y(x + .06, y - .05, z - .08, y - .054, r * .64, WHTM, 56); cyl_y(x + .07, y - .054, z - .09, y - .07, r * .26, GOLD, 40)


def bed_oak(lv=None):
    W, L = 1.86, 2.12
    with piece('oak bed', 'furn', lv):
        slab(rr(-W / 2 - .06, -L - .06, W / 2 + .06, -.06, (.2, .0, .0, .2), 10), .2, .42, OAKO, .012)
        for s in (-1, 1):                                  # sled runners: a bent oak loop under each side
            x = s * (W / 2 - .28)
            sweep([(x, y, z) for y, z in ((-L + .12, .2), (-L + .16, .07), (-L + .34, .022), (-1., .022), (-.4, .022), (-.24, .07), (-.2, .2))], (.07, .021), OAKO, up=(0, 0, 1), segs=8, n=5, power=6)
        soft(-W / 2 + .02, -L + .03, .38, W / 2 - .02, -.08, .6, COTTON, r=.07, puff=(0, 0, .01), div=(6, 6, 1))
        duvet(W, -L, -.62, .4, .66, COTTON, 8, wr=.014)
        pillows(W, -.3, .61, COTTON, .76, .48, .2, 36, 1, 2)
    with piece('oak bed cushions', 'decor') as it:
        it['shelf'] = True
        with pose(-.6, -.5, .6, rx=-37, rz=3): pillow(.46, .46, .15, PLAID, seed=1)
        with pose(.12, -.51, .6, rx=-38, rz=-2): pillow(.7, .4, .16, PLAID, seed=2)
    col = [boxcol(-W / 2 - .02, -L, .39, W / 2 + .02, -.1, .685, .09), boxcol(-W / 2 - .07, -L - .07, .19, W / 2 + .07, -.06, .425, .03)]
    with piece('oak bed throws', 'decor') as it:
        it['shelf'] = True
        a = drape('oak_brown', 0, -1.62, .78, 2.5, .62, TAUPEC, col, cell=.045, thick=.01, floor=.0, crumple=.5)
        drape('oak_plaid', 0, -1.44, .78, 2.52, .62, STRIPE, col + [a], cell=.045, thick=.01, floor=.0, seed=4, uvrot=True, crumple=.45)
        drape('oak_duvet', 0, -.84, .78, 2.4, .5, COTTON, col, cell=.05, thick=.02, floor=.0)


# ================================================================ chairs
def green_sofa(w=1.95, d=.86, lv=None):
    with piece('green sofa', 'furn', lv):
        for s in (-1, 1):
            for y in (-d + .1, -.1): rod((s * (w / 2 - .12), y, .16), (s * (w / 2 - .09), y, 0), .02, INK, .012)
        soft(-w / 2 + .04, -d + .02, .14, w / 2 - .04, -.02, .25, VELG, r=.03, div=(6, 3, 1))
        soft(-w / 2 + .14, -.2, .2, w / 2 - .14, 0, .74, VELG, r=.06, div=(6, 1, 4))
        cw = (w - .42) / 2
        for s in (-1, 1):
            a, b = sorted((s * w / 2, s * (w / 2 - .2))); soft(a, -d, .15, b, -.01, .58, VELG, r=.07, puff=(.015, .01, .015), div=(1, 5, 3))
            a, b = sorted((s * .004, s * cw)); soft(a, -d + .03, .24, b, -.18, .45, VELG, r=.06, puff=(0, .015, .03), div=(5, 5, 1), wrinkle=.005, seed=s + 2)
            with pose((a + b) / 2, -.18, .43, rx=-12): soft(-cw / 2 + .01, -.17, 0, cw / 2 - .01, 0, .42, VELG, r=.07, puff=(0, .035, .02), div=(5, 1, 4), wrinkle=.008, wf=4, seed=s + 5)
    for s in (-1, 1): cushion_at(s * (w / 2 - .46), -.45, .475, .36, COTTONW, rz=s * -5, lean=14, t=.12, seed=s + 1, w=.42)


def green_lounger(lv=None):
    """Low wing lounge chair on a black wire base, with its footstool in front."""
    with piece('green lounge chair', 'furn', lv):
        soft(-.34, -.72, .3, .34, -.1, .42, VELGD, r=.055, puff=(0, 0, .02), div=(6, 6, 1), warp=lambda p: (p.x * (1 + .12 * max(0, (-.1 - p.y) / .6)), p.y, p.z + .45 * p.x * p.x + .05 * max(0, (-p.y - .3))))
        with pose(0, -.12, .34, rx=-20):
            soft(-.33, -.06, 0, .33, .06, .74, VELGD, r=.055, puff=(0, .02, .01), div=(6, 1, 7), wrinkle=.003, warp=lambda p: (p.x * (1 + .16 * math.sin(math.pi * min(1, max(0, p.z / .74)))), p.y - .55 * p.x * p.x, p.z))
        for s in (-1, 1):
            for a, b in (((s * .24, -.6, .33), (s * .34, -.72, .01)), ((s * .34, -.72, .01), (s * .3, -.05, .01)), ((s * .3, -.05, .01), (s * .22, -.2, .33)), ((s * .24, -.6, .33), (s * .3, -.05, .01))): rod(a, b, .009, INK)
    with frame(0, -1.18, 0, 0):
        with piece('green footstool', 'furn', lv):
            soft(-.28, -.21, .3, .28, .21, .43, VELGD, r=.055, puff=(0, 0, .02), div=(5, 4, 1))
            for s in (-1, 1):
                for t in (-1, 1): rod((s * .18, t * .12, .32), (s * .26, t * .19, 0), .009, INK)
                rod((s * .26, -.19, .01), (s * .18, .12, .32), .007, INK)


def black_frame_chair(lv=None):
    """Lounge chair of the master bedroom: cream pads in a black tube frame."""
    with piece('black frame lounge chair', 'furn', lv):
        for s in (-1, 1):
            sweep([(s * .33, y, z) for y, z in ((-.02, 0), (-.03, .25), (-.04, .5), (-.08, .57), (-.35, .58), (-.62, .58), (-.67, .52), (-.68, .25), (-.69, 0))], (.012, .012), INK, up=(1, 0, 0), segs=8, n=4)
        rod((-.33, -.6, .3), (.33, -.6, .3), .011, INK); rod((-.33, -.08, .3), (.33, -.08, .3), .011, INK)
        soft(-.3, -.7, .31, .3, -.12, .43, BOUCLE, r=.055, puff=(0, .01, .02), div=(5, 5, 1))
        with pose(0, -.14, .38, rx=-16): soft(-.3, -.065, 0, .3, .065, .46, BOUCLE, r=.06, puff=(0, .02, .02), div=(5, 1, 4))


def tufted_ottoman(w=.62, d=.46, h=.42, m=LEA_B, lv=None):
    with piece('channel ottoman', 'furn', lv):
        box(-w / 2 + .04, -d / 2 + .04, 0, w / 2 - .04, d / 2 - .04, .04, INK); soft(-w / 2, -d / 2, .035, w / 2, d / 2, h, m, r=.05, chan=(0, 5, .022), puff=(0, 0, .01), div=(3, 4, 4))
    laid_throw(-.02, w / 2 - .04, [(d / 2 + .012, .12), (d / 2 + .01, h - .04), (d / 2 - .05, h + .012), (0, h + .016), (-d / 2 + .05, h + .012), (-d / 2 - .01, h - .04), (-d / 2 - .012, .16)], HOUND, 'ottoman throw', 7)


def recliner_pair(open_=1, lv=None):
    """Two-seat black leather recliner: pillow-top arms, three-roll backs, one footrest raised."""
    with piece('theatre recliner', 'furn', lv):
        W = 1.62
        for s in (-1, 1):
            a, b = sorted((s * W / 2, s * (W / 2 - .2)))
            soft(a, -.84, .04, b, -.06, .52, LEA_K, r=.06, puff=(.02, .015, 0), div=(1, 4, 3)); soft(a - .012, -.88, .48, b + .012, -.14, .62, LEA_K, r=.06, puff=(0, 0, .02), div=(2, 8, 1), wrinkle=.01, wf=7, seed=s + 3)
            x = s * (W / 2 + .018); box(x - .006, -.5, .36, x + .006, -.36, .4, INK)
            x0, x1 = sorted((s * .004, s * (W / 2 - .2))); h = (x1 - x0) / 2
            soft(x0, -.8, .1, x1, -.15, .47, LEA_K, r=.07, puff=(0, .02, .03), div=(5, 5, 2), wrinkle=.006, wf=4, seed=s + 8)
            with pose((x0 + x1) / 2, -.16, .4, rx=-17):
                for k, (z0, z1, p) in enumerate(((0, .22, .05), (.2, .43, .06), (.41, .68, .05))): soft(-h + .004, -.17 - .02 * (k == 1), z0, h - .004, .05, z1, LEA_K, r=.07, puff=(0, p, .0), div=(6, 1, 2), wrinkle=.011, wf=6, seed=k + s * 4)
                soft(-h - (.02 if s < 0 else -.01), -.02, -.28, h + (.02 if s > 0 else -.01), .09, .66, LEA_K, r=.04, div=(3, 1, 5))
            if s == open_:
                with pose((x0 + x1) / 2, -.78, .42, rx=24):
                    soft(-h + .01, -.34, -.1, h - .01, .02, .02, LEA_K, r=.045, puff=(0, 0, .02), div=(5, 3, 1), wrinkle=.004); soft(-h + .01, -.56, -.1, h - .01, -.33, .02, LEA_K, r=.045, puff=(0, 0, .015), div=(5, 2, 1), wrinkle=.004)
            else: soft(x0 + .005, -.86, .08, x1 - .005, -.76, .4, LEA_K, r=.045, puff=(0, .02, 0), div=(5, 1, 3), wrinkle=.004)
        box(-W / 2 + .06, -.74, 0, W / 2 - .06, -.1, .1, INK)


# ================================================================ the desk
def coffee_cup(m=CERAMIC):
    lathe(0, 0, 0, [(0, .002), (.04, .002), (.075, .014), (.074, .017), (.04, .006), (0, .006)], m, 32)
    lathe(0, 0, .006, [(0, .0), (.022, 0), (.036, .03), (.04, .055), (.0375, .055), (.033, .03), (.018, .005), (0, .005)], m, 28); cyl(0, 0, .048, .0485, .0365, mat('coffee', '#2A160C', .2, gloss=.2), 24)
    sweep([(.037, 0, .05), (.056, 0, .046), (.056, 0, .028), (.033, 0, .02)], (.003, .003), m, up=(0, 1, 0), segs=6, n=4)


def pampas(h=.5):
    lathe(0, 0, 0, [(0, .003), (.05, .003), (.056, .03), (.048, .14), (.032, .2), (.034, .215), (.031, .215), (.029, .2), (.044, .14), (.05, .03), (0, .012)], GLASSW, 24); r = random.Random(2)
    for k in range(5):
        a = k * 2.5; e = Vector((.07 * math.cos(a), .05 * math.sin(a), h + r.uniform(-.05, .06))); rod((0, 0, .02), e * .55, .0018, PAMPAS, segs=4)
        for q in range(34):
            t = .45 + .55 * q / 33; w = .05 * math.sin(math.pi * min(1, (t - .42) / .6)) + .008; b = q * 2.4; leaf(e * t, (math.cos(b) * .6, math.sin(b) * .6, 1.), w * 1.7, .012, PAMPAS, .6, n=2)


def _on_top(name, seg=1.):
    c = piece(name, 'decor', seg=seg)
    return c


def desk_items():
    """Everything on the oak desk, desk top at z = 0, wall at y = 0, user at -y. The desk is 1.25 wide."""
    al = mat('spaceGrey', '#8F9296', .3, metal=.9, gloss=.25); sil = mat('silverBody', '#D6D7D8', .3, metal=.6, gloss=.2)
    red = mat('phoneRed', '#B3151B', .25, gloss=.25); cor = mat('coralPlastic', '#C6533F', .45, gloss=.08); yel = mat('pencilY', '#E3A32A', .6)
    with piece('monitor', 'decor') as it:
        it['shelf'] = True; box(-.36, -.2, .12, .36, -.178, .53, INK, bevel=.006, seg=2)
        picture('y', -.2005, -.35, .35, .13, .52, mat('desktopScreen', '#FFFFFF', .2, tex='f_desktop.jpg', emit='#FFFFFF', es=1.1, kind='emit'), facing=-1)
        with pose(0, -.17, .0, rx=-8): box(-.1, 0, 0, .1, .012, .3, al)
        box(-.1, -.27, 0, .1, -.1, .01, al, bevel=.003)
    with piece('desk mat', 'decor', seg=1.) as it:
        it['shelf'] = True; box(-.42, -.5, 0, .3, -.24, .004, INK)
        for a in (-.42, .262): box(a, -.5, .003, a + .04, -.24, .009, OAKL, bevel=.002)
    with piece('keyboard and mouse', 'decor', seg=1.) as it:
        it['shelf'] = True; box(-.35, -.45, .004, .05, -.34, .013, al, bevel=.003)
        for r in range(5):
            for c in range(17): box(-.343 + c * .0231, -.444 + r * .0205, .013, -.3225 + c * .0231, -.426 + r * .0205, .0165, INK)
        with pose(.15, -.4, .004, rz=-8): blob(0, 0, .01, .029, .056, .019, WHITEP, segs=18, rings=10)
    with piece('desktop computer', 'decor') as it:
        it['shelf'] = True; slab(rr(.34, -.26, .5, -.1, .035), .003, .078, sil, .006); box(.39, -.262, .022, .43, -.2595, .026, INK); cyl(.42, -.18, .0781, .0786, .018, INK, 20)
    with piece('red phone', 'decor') as it:
        it['shelf'] = True
        with pose(.42, -.41, 0, rz=-12):
            slab(rr(-.036, -.074, .036, .074, .013), 0, .009, red, .002); slab(rr(-.032, .03, .004, .068, .008), .009, .011, red, .001)
            for x, y in ((-.02, .056), (-.02, .04), (-.006, .048)): cyl(x, y, .011, .0125, .007, INK, 12)
    with piece('red headphones', 'decor') as it:
        it['shelf'] = True
        with pose(-.5, -.3, 0, rz=28):
            for s in (-1, 1): blob(s * .055, -.02, .045, .024, .04, .045, cor, segs=16, rings=10)
            sweep([(-.06, -.01, .05), (-.07, .06, .045), (-.045, .12, .03), (0, .14, .025), (.045, .12, .03), (.07, .06, .045), (.06, -.01, .05)], (.006, .011), cor, segs=8, n=5)
    with piece('pen cup', 'decor', seg=1.) as it:
        it['shelf'] = True; lathe(.57, -.16, 0, [(0, 0), (.034, 0), (.038, .1), (.036, .1), (.032, .004), (0, .004)], GUNMETAL, 18)
        for k in range(7): a = k * .9; c, s = math.cos(a), math.sin(a); rod((.57 + .01 * c, -.16 + .01 * s, .006), (.57 + .045 * c, -.16 + .045 * s, .15 + .02 * (k % 3)), .0036, (yel, INK, red)[(0, 0, 1, 0, 2, 0, 0)[k]], segs=6)
    with piece('pen stand', 'decor', seg=1.) as it:
        it['shelf'] = True
        with pose(.545, -.36, 0, rz=-14):
            box(-.028, -.075, 0, .028, .075, .012, INK); box(-.025, -.072, .012, .025, .072, .018, WHTM)
            for y in (-.035, .035): rod((0, y, .018), (.012, y + .02, .045), .004, GOLD, .007, 8)
            rod((.005, .045, .03), (.035, .1, .14), .0035, INK)
    with piece('coffee cup', 'decor') as it:
        it['shelf'] = True
        with pose(.5, -.5, 0): coffee_cup()
    with piece('pampas vase', 'decor') as it:
        it['shelf'] = True
        with pose(-.52, -.1, 0): pampas()


def photo(x0, x1, z0, z1, tex, frame_m, name, y=0., d=.03, f=.02):
    """Framed print on the wall y (facing -y)."""
    with piece(name, 'hang', seg=.2):
        for a, b, c, e in ((x0, x1, z0, z0 + f), (x0, x1, z1 - f, z1), (x0, x0 + f, z0, z1), (x1 - f, x1, z0, z1)): box(a, y - d, c, b, y - .002, e, frame_m, bevel=.002)
        picture('y', y - d + .008, x0 + f, x1 - f, z0 + f, z1 - f, mat('print_' + tex, '#FFFFFF', .7, tex=tex + '.jpg'), facing=-1)


def sockets(x, z, y=0., n=2):
    with piece('sockets', 'hang', seg=1.):
        box(x - .042 * n - .01, y - .01, z - .042, x + .042 * n + .01, y, z + .042, WHITEP, bevel=.003)
        for k in range(n):
            cx = x + (k - (n - 1) / 2) * .078; cyl_y(cx, y - .0105, z, y - .012, .024, GREYP, 20)
            for s in (-1, 1): cyl_y(cx + s * .009, y - .012, z, y - .0125, .003, INK, 8)
