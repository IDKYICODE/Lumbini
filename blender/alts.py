"""Alternative furniture for the swappable spots (lib.choices): each spot offers today's piece and two pieces of a
clearly different kind. Every builder works in the call site's frame and keeps choice 0's footprint
(tools/furncheck.py). Beds: call frame at the headboard wall, bed toward -y, centred on x = 0; they stand BACK m off it."""
import lib
from rooms import *          # noqa: F401,F403  (film, kit and lib helpers + materials)
from mathutils.bvhtree import BVHTree
from soft import _sim, soft, loft, sweep, spline, surf, fbm, pose, pillow, drape, boxcol

BACK = .1                    # the film beds stand this far off their wall (slats, prints)
GREIGE = film.mat('boucleGreige', '#CFC4B4', 1., tex='knitted_fleece_g.jpg', look=True, tile=.35)
SAGEV = film.mat('velSage', '#8C977C', .85, tex=film.V_, look=True, tile=.6)
RUST = film.mat('linenRust', '#A5654A', 1., tex=film.L_, look=True, tile=.4)
LINENS = film.mat('linenSand', '#CDBEA6', 1., tex=film.L_, look=True, tile=.45)
CHESTER = film.mat('leatherChester', '#5E3A24', .4, tex=film.K_, look=True, tile=.7, gloss=.12)
CHESTERC = film.mat('leatherPillow', '#6E4327', .45, tex=film.K_, look=True, tile=.6, gloss=.1)
COGNAC = film.mat('leatherCognac', '#7C4A2D', .45, tex=film.K_, look=True, tile=.8, gloss=.08)
CANE = film.mat('caneWeave', '#CFAE7C', .7, tex='f_cane.jpg', look=True, tile=.14)
PASTEL = film.mat('lacqPowderBlue', '#A9C1D6', .35, gloss=.08)
MINT = film.mat('cottonMint', '#BFDCCB', 1., tex=film.L_, look=True, tile=.5)
SUN = film.mat('velSunflower', '#E2B54A', .8, tex=film.V_, look=True, tile=.4)
CHROMEF = film.mat('chromeTube', '#D4D7DB', .12, metal=1., gloss=.7)


def _bedding(W, L, top, quilt, sheet, pil, key, throw=None, accent=None, seed=3, pw=.74, out=0., rail=None, hang=.42):
    """Made up like the film's own beds: mattress, a duvet with tucked folds, a turned-down sheet and a throw that are
    really draped (cloth solver), two rows of pillows. top = mattress base, out = how far the bed frame stands past the duvet,
    rail = height of the side rails. Called outside a piece: it makes its own."""
    y0 = -L + .03; h = top + .29; name, key = key.split('|')[0], key.replace('|', '_').replace(' ', '_')
    with piece(f'{name} bedding', 'decor') as it:
        it['shelf'] = True
        soft(-W / 2 + .03, -L + .05, top, W / 2 - .03, -.1, top + .2, COTTONW, r=.05, div=(6, 6, 1))
        edge = W / 2 - .04
        def tuck(p):
            side = abs(p.x) > edge; foot = p.y < y0 + .06
            return p + Vector((math.copysign(.012 * film._fold(p.y, p.z), p.x) if side else 0, -.012 * film._fold(p.x + 5, p.z) if foot else 0, .009 * film._fold(p.x * .6 + p.y * .8, .6) if p.z > h - .04 else 0))
        soft(-W / 2, y0, top + .03, W / 2, -.56, h, quilt, r=.06, puff=(.012, .01, .024), div=(30 if W > 1.3 else 18, 28, 4), wrinkle=.008, wf=3.2, seed=seed, warp=tuck)
        soft(-W / 2 + .03, -.66, top + .12, W / 2 - .03, -.12, top + .25, sheet, r=.06, puff=(0, 0, .012), div=(8, 4, 1), wrinkle=.006, seed=seed + 1)
        if pw * 2 + .1 < W:
            pillows(W, -.34, top + .25, pil, pw, .5, .2, 36, 2, seed)
        else:
            with pose(0, -.3, top + .25, rx=-34): pillow(min(pw, W - .2), .46, .2, pil, seed=seed)
    col = [boxcol(-W / 2 - .02, y0 - .01, top, W / 2 + .02, -.1, h + .035, .09)]
    if rail: col.append(boxcol(-W / 2 - out, -L - .02, 0, W / 2 + out, -.05, rail, .03))
    with piece(f'{name} throw', 'decor') as it:
        it['shelf'] = True
        a = drape(f'{key}_fold', 0, -.8, h + .13, W + 2 * hang, .5, sheet, col, cell=.045, thick=.014, floor=.0)
        if throw: drape(f'{key}_throw', -.04, -L + .72, h + .15, W + 2 * hang + .1, .7, throw, col + [a], cell=.04, thick=.01, floor=.0, seed=seed, crumple=.8)
        if accent:
            with pose(.08, -.82, h + .045, rx=-46, rz=5): pillow(min(.62, W * .5), .42, .16, accent, seed=seed + 2)


def _turn(fn, *a):
    """kit.bed() call sites face the room along +y: turn an alternative (built toward -y) to match."""
    with frame(0, 0, 0, 180): fn(*a)


def _back(fn):
    def b(W, L, lv=None, name='bed', hb=None):
        with frame(0, -BACK): fn(W, L - BACK, lv, name, hb)
    return b


# ---------------------------------------------------------------- beds
@_back
def bed_sleigh(W, L, lv, name, hb):
    """Cognac leather sleigh bed: a channelled headboard that curls back at the top, a low curled footboard, padded rails."""
    hb = hb or 1.05
    def scroll(h, s):                                    # leans outward toward the top, the way a sleigh does
        return lambda p: Vector((p.x, p.y + s * .085 * max(0., (p.z - .25) / (h - .25)) ** 2, p.z))
    with piece(name, 'furn', lv):
        box(-W / 2 + .12, -L + .16, 0, W / 2 - .12, -.16, .1, WALK)
        for s in (-1, 1):
            a, b = sorted((s * W / 2, s * (W / 2 - .07))); soft(a, -L + .1, .08, b, -.1, .37, COGNAC, r=.032, puff=(.006, 0, .004), div=(1, 14, 2), wrinkle=.002)
        soft(-W / 2, -.2, .06, W / 2, -.09, hb - .05, COGNAC, r=.05, puff=(0, .012, 0), div=(10, 1, 8), chan=(0, 11, .02), warp=scroll(hb, 1))
        sweep([(x, -.07 + .006, hb - .045) for x in (-W / 2, -W / 4, 0, W / 4, W / 2)], (.07, .07), COGNAC, segs=20, n=5)
        soft(-W / 2, -L + .05, .06, W / 2, -L + .15, .53, COGNAC, r=.045, puff=(0, .01, 0), div=(10, 1, 5), chan=(0, 11, .014), warp=scroll(.53, -.55))
        sweep([(x, -L + .045, .535) for x in (-W / 2, -W / 4, 0, W / 4, W / 2)], (.05, .05), COGNAC, segs=18, n=5)
        box(-W / 2 + .06, -L + .14, .28, W / 2 - .06, -.14, .33, WALK)
        for y, z, r_ in ((-.064, hb - .045, .05), (-L + .045, .535, .034)):                                    # turned walnut rosettes close the rolls
            for s in (-1, 1): rod((s * (W / 2 - .002), y, z), (s * (W / 2 + .012), y, z), r_, WALK, segs=20)
    with frame(0, -.1): _bedding(W - .16, L - .28, .34, COTTONW, COTTON, COTTONW, f'{name}|sleigh', PLAID, CHESTERC, 3, hang=.1)


@_back
def bed_fourposter(W, L, lv, name, hb):
    """Slim dark-walnut four-poster: tapered posts with brass feet and caps, a light canopy frame, a channelled cream headboard."""
    h = 2.05; e = .032
    with piece(name, 'furn', lv):
        posts = [(sx * (W / 2 - .04), y) for sx in (-1, 1) for y in (-.05, -L + .05)]
        for x, y in posts:
            loft([[(x + a * q, y + b * q, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, q in ((.05, .022), (.3, e), (.45, e), (h - .06, .022))], WALK)
            cyl(x, y, 0, .05, .02, GOLD, 16); box(x - .027, y - .027, h - .06, x + .027, y + .027, h - .015, GOLD, bevel=.003)
        for (x0, y0), (x1, y1) in ((posts[0], posts[2]), (posts[1], posts[3]), (posts[0], posts[1]), (posts[2], posts[3])):
            q = .017; box(min(x0, x1) - q, min(y0, y1) - q, h - .055, max(x0, x1) + q, max(y0, y1) + q, h - .02, WALK, bevel=.003)
        for s in (-1, 1): a, b = sorted((s * (W / 2 - .015), s * (W / 2 - .065))); box(a, -L + .07, .2, b, -.07, .36, WALK, bevel=.008)
        box(-W / 2 + .06, -L + .025, .2, W / 2 - .06, -L + .075, .36, WALK, bevel=.008); box(-W / 2 + .06, -.075, .2, W / 2 - .06, -.025, .36, WALK, bevel=.008)
        box(-W / 2 + .06, -L + .07, .29, W / 2 - .06, -.07, .33, WALK)
        soft(-W / 2 + .075, -.115, .3, W / 2 - .075, -.03, max(hb or .9, .9), BOUCLE, r=.035, puff=(0, .012, 0), div=(10, 1, 6), chan=(0, 9, .018))
    with frame(0, -.07): _bedding(W - .16, L - .16, .34, COTTON, COTTONW, COTTONW, f'{name}|poster', BROWNC, HOUND, 5, hang=.1)


def _teddy(x, y, z, s=1.):
    with frame(x, y, z):
        k = lambda a, b, c, r1, r2, r3, m=BROWNC, seed=0: blob(a * s, b * s, c * s, r1 * s, r2 * s, r3 * s, m, seed=seed, rough=.03, segs=16, rings=10)
        k(0, 0, .1, .085, .07, .1); k(0, -.01, .235, .068, .062, .062); k(0, -.066, .22, .032, .026, .024, LINENS); k(0, -.062, .1, .05, .02, .06, LINENS)
        for q in (-1, 1): k(q * .052, 0, .295, .024, .014, .024); k(q * .088, -.03, .135, .03, .034, .062); k(q * .062, -.085, .03, .036, .062, .034); sphere(q * .024 * s, -.068 * s, .25 * s, .0065 * s, INK, segs=8, rings=6)
        sphere(0, -.092 * s, .228 * s, .008 * s, INK, segs=8, rings=6)


def _arch(x0, x1, z0, z1, sag, n=20):
    """Outline (x, z) of a panel with a softly arched top whose shoulders sit sag below the crown."""
    c, h = (x0 + x1) / 2, (x1 - x0) / 2
    return [(x0, z0), (x1, z0)] + [(c + h * math.cos(a), z1 - sag + sag * math.sin(a) ** .9) for a in [math.pi * k / n for k in range(n + 1)]]


@_back
def bed_kids(W, L, lv, name, hb):
    """Kids' bed: oak arches at head and foot, a padded powder-blue headboard, two toy drawers, a short guard rail, mint quilt, teddy."""
    w = 1.06; ya, yb = -.05, -L + .06
    def arch(y0, y1, *a, m=OAKL, r=.012):
        P = _arch(*a); c = Vector((sum(p[0] for p in P) / len(P), 0, sum(p[1] for p in P) / len(P)))
        ring = lambda y, i: [(c.x + (x - c.x) * (1 - i / .5), y, c.z + (z - c.z) * (1 - i / .4)) for x, z in P]
        loft([ring(y0, r), ring(y0 + r * .3, r * .3), ring(y0 + r, 0), ring(y1 - r, 0), ring(y1 - r * .3, r * .3), ring(y1, r)], m)
    with piece(name, 'furn', lv):
        box(-w / 2 + .05, yb + .03, .05, w / 2 - .05, ya - .03, .31, PASTEL, bevel=.012)
        for k in range(2):                                                                                   # drawers on both long sides
            for s in (-1, 1):
                y0 = yb + .1 + k * (ya - yb - .2) / 2; y1 = y0 + (ya - yb - .2) / 2 - .02; a, b = sorted((s * (w / 2 - .052), s * (w / 2 - .036)))
                box(a, y0, .08, b, y1, .285, PASTEL, bevel=.005); cm = (y0 + y1) / 2; rod((s * (w / 2 - .038), cm, .185), (s * (w / 2 - .012), cm, .185), .016, OAKL, .02, 16)
        arch(ya - .03, ya + .015, -w / 2, w / 2, 0, 1.02, .3)
        arch(ya - .075, ya - .032, -w / 2 + .07, w / 2 - .07, .33, .95, .26, m=PASTEL, r=.018)                  # padded inset
        arch(yb - .015, yb + .03, -w / 2, w / 2, 0, .6, .16)
        for s in (-1, 1):                                                                                    # guard rails: a rounded oak bar on two posts
            x = s * (w / 2 - .03); sweep([(x, ya - .02, .6), (x, -.5, .6), (x, -.84, .6), (x, -.92, .56), (x, -.94, .46), (x, -.94, .3)], (.014, .02), OAKL, up=(1, 0, 0), segs=12, n=4)
            rod((x, -.5, .3), (x, -.5, .595), .012, OAKL, segs=12)
    with frame(0, -.08): _bedding(w - .17, L - .2, .31, MINT, COTTONW, COTTONW, f'{name}|kids', None, None, 6, pw=.62, hang=.1)
    with piece(f'{name} toys', 'decor') as it:
        it['shelf'] = True
        with pose(.2, -.76, .63, rx=-40, rz=8): pillow(.36, .36, .14, SUN, seed=2)
        _teddy(-.2, -.8, .62, .95)


@_back
def bed_iron(W, L, lv, name, hb):
    """Black iron and brass: a bowed headboard with brass rings between the spindles, a lower footboard to match."""
    h = hb or 1.25
    def end(y, z0, z1, bow):
        X = W / 2 - .03; f = lambda x: z1 - .1 + bow * math.cos(math.pi * x / (2 * X))
        for s in (-1, 1):
            rod((s * X, y, .03), (s * X, y, z1), .021, INK, segs=16); rod((s * X, y, 0), (s * X, y, .05), .026, GOLD, segs=16); rod((s * X, y, z1), (s * X, y, z1 + .02), .027, GOLD, segs=16); sphere(s * X, y, z1 + .05, .036, GOLD, segs=20, rings=14)
        sweep([(-X + 2 * X * k / 8, y, f(-X + 2 * X * k / 8)) for k in range(9)], (.014, .014), INK, segs=10, n=4)
        zr = f(0) - bow - .13; rod((-X, y, zr), (X, y, zr), .011, INK, segs=10); rod((-X, y, z0), (X, y, z0), .014, INK, segs=10); n = 12
        for k in range(1, n):
            x = -X + 2 * X * k / n; rod((x, y, z0), (x, y, f(x)), .0085, INK, segs=7); sphere(x, y, (z0 + zr) / 2, .016, GOLD, segs=8, rings=5)
        for k in range(n):
            x = -X + 2 * X * (k + .5) / n; c = (zr + f(x)) / 2; r_ = min(.045, (f(x) - zr) / 2 - .012, X / n - .012)
            if r_ > .02: sweep([(x + r_ * math.cos(a), y, c + r_ * math.sin(a)) for a in [2 * math.pi * i / 14 for i in range(14)]], (.006, .006), GOLD, up=(0, 1, 0), segs=5, n=1, closed=True)
    with piece(name, 'furn', lv):
        end(-.05, .34, h - .08, .14); end(-L + .05, .3, .66, .08)
        for s in (-1, 1): a, b = sorted((s * (W / 2 - .015), s * (W / 2 - .045))); box(a, -L + .05, .27, b, -.05, .33, INK, bevel=.004)
        box(-W / 2 + .05, -L + .08, .29, W / 2 - .05, -.08, .32, INK)
    with frame(0, -.09): _bedding(W - .12, L - .2, .32, COTTONW, COTTONB, COTTONW, f'{name}|iron', KNIT, COTTONB, 11, hang=.34, out=.04, rail=.32)


@_back
def bed_cane(W, L, lv, name, hb):
    """Oak bed: two woven cane panels in a rounded oak headboard frame, a rounded platform on tapered legs, washed linen."""
    h = hb or 1.12
    with piece(name, 'furn', lv):
        t = .05; y0, y1 = -.075, -.03; m = OAKT
        for x0, x1, z0, z1 in ((-W / 2, -W / 2 + t, 0, h), (W / 2 - t, W / 2, 0, h), (-.02, .02, .42, h - t), (-W / 2 + t, W / 2 - t, h - t, h), (-W / 2 + t, W / 2 - t, .36, .42)):
            box(x0, y0, z0, x1, y1, z1, m, bevel=.011, seg=3)
        for a, b in ((-W / 2 + t, -.02), (.02, W / 2 - t)): soft(a, y0 + .016, .42, b, y1 - .016, h - t, CANE, r=.002, div=(5, 0, 4), band=1)
        film.slab(film.rr(-W / 2, -L, W / 2, -.08, (.09, .02, .02, .09), 8), .17, .33, m, .012)
        for x in (-W / 2 + .1, W / 2 - .1): rod((x, -L + .12, 0), (x - math.copysign(.02, x), -L + .14, .18), .017, m, .03, 16)
    with frame(0, -.07): _bedding(W - .08, L - .12, .33, LINENS, COTTONW, COTTONW, f'{name}|cane', RUST, RUST, 14, hang=.36, out=.04, rail=.33)


# ---------------------------------------------------------------- sofas (sofa_module frame: back at y = 0, seat toward -y)
def _tufted(x0, x1, z0, z1, y, m, px=.17, pz=.15, D=.034, bow=.0):
    """Deep-buttoned leather facing -y: diamond pads between diagonal pleats, a button at every crossing."""
    nx = max(2, round((x1 - x0) / px)); nz = max(1, round((z1 - z0) / pz)); px = (x1 - x0) / nx; pz = (z1 - z0) / nz; q = 6; V = []; F = []
    I, J = nx * q, nz * q
    for j in range(J + 1):
        for i in range(I + 1):
            a, b = i / q, j / q; u, v = (a + b) / 2, (a - b) / 2; k = (abs(math.sin(math.pi * u)) * abs(math.sin(math.pi * v))) ** .42
            e = min(1, min(i, I - i) / 3, min(j, J - j) / 3); V.append((x0 + a * px, y - D * k * (.35 + .65 * e) - bow * math.sin(math.pi * j / J), z0 + b * pz))
    F = [[j * (I + 1) + i, j * (I + 1) + i + 1, (j + 1) * (I + 1) + i + 1, (j + 1) * (I + 1) + i] for j in range(J) for i in range(I)]
    surf(V, F, m)
    for j in range(1, nz):
        for i in range(1, nx):
            if (i + j) % 2 == 0: sphere(x0 + i * px, y - .008 - bow * math.sin(math.pi * j / nz), z0 + j * pz, .011, m, segs=6, rings=3)


def sofa_chesterfield(w, seats, left=True, right=True, d=1.02, lv=None, name='sofa', allow=()):
    """Chesterfield: diamond-buttoned back and arms in brown leather, rolls level all round, loose seat cushions, turned feet."""
    A, m, R, H = .23, CHESTER, .088, .66
    with piece(name, lv=lv, allow=allow):
        for x in (-w / 2 + .12, w / 2 - .12):
            for y in (-d + .12, -.12): lathe(x, y, 0, [(0, 0), (.022, 0), (.034, .03), (.028, .06), (.04, .085), (0, .085)], WALK, 16)
        soft(-w / 2 + (.03 if left else 0), -d + .05, .08, w / 2 - (.03 if right else 0), -.04, .33, m, r=.03, puff=(0, .006, 0), div=(10, 4, 2), wrinkle=.002)
        xl, xr = -w / 2 + (A if left else 0), w / 2 - (A if right else 0); xa, xb = -w / 2 + (.03 if left else 0), w / 2 - (.03 if right else 0)
        soft(xa, -.17, .2, xb, -.03, H, m, r=.03, div=(6, 1, 3)); _tufted(xl - .02, xr + .02, .34, H - .01, -.165, m)
        sweep([(x, -.1, H) for x in (xa, (xa + xb) / 2, xb)], (R, R), m, segs=20, n=5)
        for s_, on in ((-1, left), (1, right)):
            if not on: continue
            xo = s_ * (w / 2 - .03); xi = s_ * (w / 2 - .15); a_, b_ = sorted((xo, xi)); cx = s_ * (w / 2 - .09)
            soft(a_, -d + .03, .08, b_, -.05, H, m, r=.025, div=(1, 5, 3), wrinkle=.002)
            with pose(xi - s_ * .0, 0, 0, rz=-90 if s_ < 0 else 90):                                         # buttoned inside of the arm
                ya, yb = (.2, d - .05) if s_ < 0 else (-d + .05, -.2); _tufted(ya, yb, .42, H - .01, 0, m)
            sweep([(cx, y, H) for y in (-d + .015, -d / 2, -.06)], (R, R), m, segs=20, n=5)
            cyl_y(cx, -d + .002, H, -d + .02, R * .8, m, 24); cyl_y(cx, -d - .006, H, -d + .01, .014, m, 12)     # rolled front with its button
            for k in range(13): a = math.pi * (-.15 + 1.3 * k / 12); sphere(cx + R * .93 * math.cos(a), -d + .012, H + R * .93 * math.sin(a), .0065, GOLD, segs=5, rings=3)
            for z in [.14 + .045 * k for k in range(10)]:
                for x in (a_ + .012, b_ - .012): sphere(x, -d + .03, z, .0065, GOLD, segs=5, rings=3)
        cw = (xr - xl) / seats
        for i in range(seats): a_ = xl + cw * i; soft(a_ + .005, -d + .03, .32, a_ + cw - .005, -.2, .48, m, r=.05, puff=(.004, .012, .035), div=(7, 6, 2), wrinkle=.005, wf=4.5, seed=i + 3)
sofa_chesterfield.seat, sofa_chesterfield.rest = .495, -.297


def sofa_rattan(w, seats, left=True, right=True, d=1.02, lv=None, name='sofa', allow=()):
    """Oak and cane: rounded oak frame, woven cane arm and back panels, deep linen seat and back cushions."""
    A = .1; m = OAKT; t = .024
    with piece(name, lv=lv, allow=allow):
        xl, xr = -w / 2 + (A if left else 0), w / 2 - (A if right else 0)
        for x in (-w / 2 + .04, w / 2 - .04):
            for y in (-d + .05, -.05): rod((x, y, 0), (x, y, .24), .016, m, .024, 16)
        box(-w / 2 + .005, -d + .012, .2, w / 2 - .005, -.012, .265, m, bevel=.012, seg=3)
        soft(xl, -.052, .265, xr, -.04, .74, CANE, r=.002, div=(8, 0, 3), band=1)                                                              # cane back, seen from behind and between the cushions
        n = max(2, round((xr - xl) / .75))
        for k in range(n + 1): x = xl + (xr - xl) * k / n; rod((x, -.046, .25), (x, -.046, .75), .017, m, segs=12)
        sweep([(x, -.046, .755) for x in (xl - (.04 if left else 0), 0, xr + (.04 if right else 0))], (.024, .02), m, segs=14, n=4)
        for s_, on in ((-1, left), (1, right)):
            if not on: continue
            x = s_ * (w / 2 - .05); soft(x - .006, -d + .07, .265, x + .006, -.06, .6, CANE, r=.002, div=(0, 5, 2), band=1)
            sweep([(x, y, z) for y, z in ((-d + .045, .22), (-d + .045, .5), (-d + .06, .59), (-d + .14, .62), (-d / 2, .625), (-.14, .625), (-.05, .62))], (.034, .02), m, up=(1, 0, 0), segs=14, n=5)
            rod((x, -.05, .24), (x, -.05, .76), .02, m, segs=14); rod((x, -d / 2, .25), (x, -d / 2, .61), .012, m, segs=10)
        cw = (xr - xl) / seats
        for i in range(seats):
            a_ = xl + cw * i
            soft(a_ + .006, -d + .02, .26, a_ + cw - .006, -.09, .455, LINENS, r=.06, puff=(.004, .014, .035), div=(7, 7, 2), wrinkle=.006, wf=4, seed=i)
            with pose(a_ + cw / 2, -.1, .44, rx=-11): soft(-cw / 2 + .02, -.19, 0, cw / 2 - .02, 0, .42, LINENS, r=.08, puff=(0, .035, .025), div=(7, 2, 5), wrinkle=.008, wf=5, seed=i + 5)
sofa_rattan.seat, sofa_rattan.rest = .475, -.395


def _seat(style): return getattr(style, 'seat', .47)
def _rest(style): return getattr(style, 'rest', -.54)          # where a loose cushion stands so that it leans on the sofa's back


def _corner_alt(style, cush):
    """The living room's L: 3-seat run (2.9 m, arm on the right) + the return + the 2-seater, as rooms.py places them."""
    def b(lv):
        with frame(2.7, 0):
            style(2.1, 2, lv=lv, name='living loveseat')
            with frame(.5, _rest(style), 0, 0): cushion_at(0, 0, _seat(style), .44, cush[1 % len(cush)], lean=13, t=.15, seed=36)
        style(2.9, 3, left=False, right=True, lv=lv, name='living corner sofa')
        with frame(-1.45, -1.66, 0, 90): style(1.24, 1, left=False, right=False, lv=lv, name='living corner return', allow=('living corner sofa',))
        for k, (x, y, rz) in enumerate(((.89, _rest(style), 0), (.05, _rest(style), -1), (-.43, _rest(style), 2), (-1.45 - _rest(style), -1.95, 90))):
            with frame(x, y, 0, rz): cushion_at(0, 0, _seat(style), .44, cush[k % len(cush)], lean=13, t=.15, seed=k + 30)
    return b


def _hall_alt(style, cush):
    def b(w, n, lv, name, positions):
        style(w, n, lv=lv, name=name)
        for k, (dx, _, _) in enumerate(positions):
            with frame(dx, _rest(style), 0, 0): cushion_at(0, 0, _seat(style), .44, cush[k % len(cush)], lean=13, t=.15, seed=k + 40)
    return b


def _lounge_alt(style, cush):
    """kit.sofa() frame: centred, back at -d/2, seat toward +y."""
    def b(w, pil, lv):
        with frame(0, -.475, 0, 180):
            style(w, 2 if w < 2.2 else 3, d=.95, lv=lv, name='lounge sofa')
            for k, x in enumerate((-w / 2 + .45, w / 2 - .45)[:max(1, len(pil))]):
                with frame(x, _rest(style), 0, 0): cushion_at(0, 0, _seat(style), .44, cush[k % len(cush)], lean=13, t=.15, seed=k + 50)
    return b


# ---------------------------------------------------------------- lounge chairs (black_frame_chair frame: back at y = 0, seat toward -y, 0.7 m square)
def chair_egg(lv=None):
    """Egg pod chair: one smooth closed shell with an oval opening, loose rust cushions inside, a polished swivel base."""
    with piece('lounge chair', 'furn', lv):
        lathe(0, -.36, 0, [(0, 0), (.27, 0), (.278, .012), (.274, .024), (.2, .032), (.05, .04), (.026, .06), (.022, .24), (.07, .275), (0, .275)], CHROMEF, 40)
        zb, zt, zo, bo, ao = .25, 1.17, .77, .335, .262                                                       # shell bottom / top, opening centre, half height, half width
        prof = lambda z: .338 * max(0., 1 - abs((z - .62) / ((.62 - zb) if z < .62 else (zt - .62))) ** 2.25) ** .5
        zs = [zb + .004, zb + .02, zb + .055, zb + .105] + [zo - bo * math.cos(math.pi * k / 16) * 1.0005 for k in range(17)] + [zo + bo + .03, zt - .012, zt]; rings = []
        for z in zs:
            R = max(.012, prof(z)); u = 1 - ((z - zo) / bo) ** 2; al = math.asin(min(.97, ao * math.sqrt(u) / R)) if u > 0 else .004; al = max(al, .004)
            th = min(.04, R * .45); n = 30; lean = .05 * max(0, z - .45); ang = [-(math.pi - al) + 2 * (math.pi - al) * k / n for k in range(n + 1)]
            ring = lambda q: [(q * math.sin(a), -.36 + q * math.cos(a) + lean, z) for a in ang]; o, i_ = ring(R), ring(R - th)
            lip = lambda A, B, a: tuple((Vector(A) + Vector(B)) / 2 + Vector((math.sin(a), math.cos(a), 0)).cross(Vector((0, 0, 1))) * (-math.copysign(1, a)) * min(.012, al * R * .5) * -1)
            rings.append(o + [lip(o[-1], i_[-1], ang[-1])] + i_[::-1] + [lip(o[0], i_[0], ang[0])])
        loft(rings, GREIGE)
        disc = [[(r_ * math.cos(a), -.355 + r_ * .96 * math.sin(a), z) for a in [2 * math.pi * k / 36 for k in range(36)]] for r_, z in ((.02, .34), (.2, .34), (.245, .36), (.265, .395), (.262, .43), (.235, .462), (.17, .478), (.08, .482), (.01, .482))]
        loft(disc, RUST)
        with pose(0, -.2, .475, rx=-9): pillow(.31, .34, .12, RUST, seed=4)


def chair_rocking(lv=None):
    """Scandinavian rocking chair: bent oak runners, a curved comb back of slim spindles, bowed arms, a boucle seat pad."""
    with piece('lounge chair', 'furn', lv):
        m = OAKT
        for s in (-1, 1):
            x = s * .27
            sweep([(x, -.7, .075), (x, -.58, .03), (x, -.42, .012), (x, -.25, .014), (x, -.1, .035), (x, .0, .08)], (.013, .02), m, up=(0, 0, 1), segs=12, n=6)
            rod((x, -.58, .03), (s * .235, -.55, .42), .014, m, .019, 14); rod((x, -.13, .03), (s * .215, -.17, .42), .014, m, .019, 14)
            rod((s * .24, -.5, .42), (s * .285, -.52, .635), .012, m, .015, 12)
            sweep([(s * .285, -.58, .64), (s * .3, -.45, .65), (s * .285, -.28, .655), (s * .235, -.11, .66)], (.03, .012), m, up=(0, 0, 1), segs=12, n=6)
        film.slab(film.rr(-.27, -.6, .27, -.13, (.1, .05, .05, .1), 8), .41, .445, m, .008)
        n = 9; top = lambda k: (-.235 + .47 * k / (n - 1), .0 - .05 * math.cos(math.pi * (k / (n - 1) - .5)) + .01, 1.02 + .03 * math.sin(math.pi * k / (n - 1)))
        for k in range(n): rod((-.2 + .4 * k / (n - 1), -.165 + .02 * math.sin(math.pi * k / (n - 1)), .44), top(k), .0075, m, .0065, 10)
        a, b = Vector(top(0)), Vector(top(n - 1)); sweep([tuple(a + Vector((-.03, .004, -.005)))] + [top(k) for k in range(n)] + [tuple(b + Vector((.03, .004, -.005)))], (.013, .04), m, up=(0, 0, 1), segs=12, n=3)
        soft(-.24, -.585, .44, .24, -.18, .505, BOUCLE, r=.03, puff=(0, .006, .018), div=(6, 6, 1), wrinkle=.003)
        with pose(0, -.155, .66, rx=-9): soft(-.19, -.065, 0, .19, -.005, .26, BOUCLE, r=.028, puff=(0, .014, 0), div=(6, 1, 4), wrinkle=.003, seed=2)


# ---------------------------------------------------------------- dining (frame: table centre; tops stay at 0.756 for the laid table)
MARQB = MARQ


def _laid(lv):
    for s in (-1, 1):
        for dx in (-.68, 0, .68):
            with frame(dx, s * .33, .756, 0 if s < 0 else 180): place_setting()
    with frame(-.3, 0, .756): cotton_vase()
    with frame(.35, 0, .756): plant_box()


def dining_trestle(lv=None):
    """Farmhouse: a plank oak table on two trestles and a long bench down each side."""
    with piece('dining table', 'table', lv):
        for k in range(5): box(-1.05, -.475 + k * .19 + .003, .716, 1.05, -.475 + (k + 1) * .19 - .003, .756, OAKT, bevel=.004)
        for x in (-.75, .75):
            box(x - .05, -.06, .08, x + .05, .06, .716, OAKT); box(x - .06, -.4, 0, x + .06, .4, .08, OAKT, bevel=.01); box(x - .06, -.38, .66, x + .06, .38, .716, OAKT)
        box(-.75, -.03, .3, .75, .03, .38, OAKT)
    for s in (-1, 1):
        with piece('dining bench', 'under', lv):
            y = s * .65; box(-.95, y - .17, .42, .95, y + .17, .46, OAKT, bevel=.006)
            for x in (-.8, .8): box(x - .04, y - .14, 0, x + .04, y + .14, .42, OAKT)
    _laid(lv)


def dining_marble(lv=None):
    """Black marble slab on a chrome sled base, six chrome cantilever chairs in black leather."""
    with piece('dining table', 'table', lv):
        box(-1.04, -.47, .72, 1.04, .47, .756, MARQB, bevel=.006)
        for x in (-.7, .7):
            rod((x, -.38, .01), (x, .38, .01), .02, CHROMEF); rod((x, -.38, .01), (x, -.38, .72), .02, CHROMEF); rod((x, .38, .01), (x, .38, .72), .02, CHROMEF); rod((x, -.38, .71), (x, .38, .71), .02, CHROMEF)
    for s, r_ in ((-1, 180), (1, 0)):
        for dx in (-.68, 0, .68):
            with frame(dx, s * .62, 0, r_):
                with piece('dining chair', 'under', lv):
                    for x in (-.2, .2):
                        sweep([(x, -.2, .44), (x, -.25, .3), (x, -.22, .02), (x, .2, .01)], (.011, .011), CHROMEF, segs=8, n=4)
                        sweep([(x, -.2, .44), (x, .18, .44), (x, .22, .86)], (.011, .011), CHROMEF, segs=8, n=4)
                    soft(-.22, -.22, .44, .22, .2, .5, LEA_K, r=.03, div=(4, 4, 1)); soft(-.21, .17, .5, .21, .24, .84, LEA_K, r=.03, div=(4, 1, 3))
    _laid(lv)


# ---------------------------------------------------------------- nightstands (decor on top stays: tops keep their height)
LACC = film.mat('lacqCream', '#E6DED1', .3, gloss=.12)


def _reeded(out, z0, z1, m, n, depth=.006):
    """A solid with fine vertical reeds: out(t, inset) walks the outline, t in 0..1."""
    P = []
    for i in range(n):
        for f, d in ((0, 0.), (.22, .75), (.5, 1.), (.78, .75)): P.append(out((i + f) / n, depth * (1 - d)))
    loft([[(x, y, z) for x, y in P] for z in (z0, z1)], m)


def ns_drum(cx, cy, r, top, lv, name):
    """Reeded oak drum on a recessed plinth, a brass ring under a thin round top."""
    with piece(name, 'furn', lv):
        c = lambda t, i: (cx + (r - i) * math.cos(2 * math.pi * t), cy + (r - i) * math.sin(2 * math.pi * t))
        cyl(cx, cy, 0, .035, r - .03, INK, 40); _reeded(c, .035, top - .028, OAKO, 44)
        cyl(cx, cy, top - .028, top - .02, r - .004, GOLD, 56); cyl(cx, cy, top - .02, top, r + .006, OAKO, 56)


def ns_pill(x0, x1, y0, y1, top, lv, name):
    """The drum stretched into a stadium (for a wide bedside run)."""
    R = (y1 - y0) / 2; cy = (y0 + y1) / 2; S_ = (x1 - x0) - 2 * R; P = 2 * S_ + 2 * math.pi * R
    def c(t, i):
        d = (t % 1) * P; r = R - i
        if d < S_: return x0 + R + d, cy - r
        d -= S_
        if d < math.pi * R: a = -math.pi / 2 + d / R; return x1 - R + r * math.cos(a), cy + r * math.sin(a)
        d -= math.pi * R
        if d < S_: return x1 - R - d, cy + r
        a = math.pi / 2 + (d - S_) / R; return x0 + R + r * math.cos(a), cy + r * math.sin(a)
    ring = lambda i: [c(k / 72, i) for k in range(72)]
    with piece(name, 'furn', lv):
        prism(ring(.03), 0, .035, INK); _reeded(c, .035, top - .028, OAKO, 60); prism(ring(.004), top - .028, top - .02, GOLD); prism(ring(-.004), top - .02, top, OAKO)


def ns_float(x0, x1, y0, y1, top, lv, name):
    """Wall-hung cream lacquer drawer box with a walnut top and a finger-pull line (y1 = wall side)."""
    with piece(name, 'furn', lv) as it:
        it['wallmount'] = True
        box(x0, y0, top - .2, x1, y1, top - .02, LACC, bevel=.006); box(x0 - .005, y0 - .005, top - .02, x1 + .005, y1, top, WALK, bevel=.004)
        box(x0 + .03, y0 - .002, top - .09, x1 - .03, y0 + .004, top - .085, INK)


# ---------------------------------------------------------------- theatre (recliner_pair frame: pair centred, backs toward +y, 1.66 m wide)
SLATE = film.mat('woolSlate', '#7691AB', 1., tex='f_slatewool.jpg', look=True, tile=.16)


def _beanbag(cx, cy, seed, m, turn=0.):
    """A bean-bag lounger: one slouchy sack with a deep seat and a high soft back, slumped under its own weight by the cloth
    solver with slightly too much cloth (that is where the folds come from), piped where its panels are sewn."""
    n = 28; id_, V, F = {}, [], []; sm = lambda t: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., t)))
    def vert(c):
        if c in id_: return id_[c]
        u = Vector([math.tan((k / n - .5) * math.pi / 2) for k in c]); d = Vector([math.copysign(abs(k) ** .72, k) for k in u.normalized()]); d /= max(1e-6, (abs(d.x) ** 3 + abs(d.y) ** 3 + abs(d.z) ** 3) ** (1 / 3))
        y = d.y * .46; t = (d.z + 1) / 2; b = sm((y + .03) / .42); top = .41 + .39 * b; z = top * t
        x = d.x * .365 * (1 - .20 * b * t * t); y += .10 * b * t * t - .02 * t; z -= .14 * t * (1 - b) * (1 - d.x * d.x) * sm((y + .5) / .25)
        id_[c] = len(V); V.append(Vector((x, y, z + .01))); return id_[c]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (0, n):
            for i in range(n):
                for j in range(n):
                    q = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)): k = [0, 0, 0]; k[a] = s; k[b] = i + di; k[c] = j + dj; q.append(vert(tuple(k)))
                    F.append(q if s else q[::-1])
    P = _sim(f'beanbag{seed}', [v + Vector((.004 * fbm(v, 6., seed), 0, 0)) for v in V], F, colliders=[boxcol(-1.5, -1.5, -.3, 1.5, 1.5, 0., .01)], frames=BEAN[0], pressure=BEAN[1], mass=BEAN[2], bend=BEAN[3], tension=15., shrink=BEAN[4], friction=40., gravity=BEAN[5])
    N = [Vector() for _ in P]
    for f in F:
        k = (P[f[2]] - P[f[0]]).cross(P[f[3]] - P[f[1]])
        for i in f: N[i] += k
    for i, p in enumerate(list(P)):                                                                          # soft lumps of the filling, and gathers where the cloth is pulled into the seam
        d = min(1., abs(abs(Vector(V[i]).x) - .27) / .10); P[i] = p + N[i].normalized() * min(1, max(0, p.z / .06)) * (.012 * fbm(p, 1.6, seed + 7) - .011 * (1 - d) * abs(fbm(Vector((p.x * .4, p.y, p.z)), 5., seed)))
    z0 = min(p.z for p in P)
    with pose(cx, cy, -z0, rz=turn):
        surf(P, F, m); tree = BVHTree.FromPolygons(P, F)
        for s in (0, n):                                                                                     # piping round the two side panels
            L_ = [(s, j, 0) for j in range(n)] + [(s, n, j) for j in range(n)] + [(s, n - j, n) for j in range(n)] + [(s, 0, n - j) for j in range(n)]
            R = [P[id_[c]].copy() for c in L_]; k = len(R)
            for _ in range(14): R = [(R[i - 1] + R[i] * 2 + R[(i + 1) % k]) / 4 for i in range(k)]
            sweep([tree.find_nearest(p)[0] for p in R[::2]], (.0065, .0065), m, segs=5, n=2, closed=True)
BEAN = (50, 5., .3, .3, -.1, .2)


def beanbags(open_=1, lv=None):
    """Two boucle bean-bag loungers side by side."""
    with piece('theatre recliner', 'furn', lv):
        for s in (-1, 1): _beanbag(s * .43, -.5, s + 3, SLATE, s * -3)


def velvet_loveseat(open_=1, lv=None):
    """Two-seat theatre loveseat in dark green velvet: channelled shell back, round channelled arms, two loose cushions, brass plinth."""
    with piece('theatre recliner', 'furn', lv):
        m = VELE; box(-.72, -.78, 0, .72, -.1, .07, GOLD, bevel=.004)
        soft(-.79, -.84, .065, .79, -.05, .31, m, r=.05, puff=(0, .008, 0), div=(10, 5, 2))
        for s in (-1, 1):
            a, b = sorted((s * .8, s * .6)); soft(a, -.86, .065, b, -.04, .63, m, r=.085, puff=(.012, .012, .015), div=(2, 5, 4), chan=(1, 6, .014))
        soft(-.64, -.2, .28, .64, -.02, 1.0, m, r=.075, puff=(0, .02, 0), div=(12, 1, 7), chan=(0, 8, .02), warp=lambda p: Vector((p.x, p.y + .05 * max(0, p.z - .5) - .05 * (abs(p.x) / .64) ** 3, p.z - .03 * (abs(p.x) / .64) ** 4)))
        for s in (-1, 1):
            a, b = sorted((s * .004, s * .598)); soft(a, -.85, .29, b, -.2, .47, m, r=.065, puff=(.004, .015, .035), div=(8, 8, 2), wrinkle=.005, wf=4.5, seed=s + 6)
    for s, c in ((-1, SAGEV), (1, GREIGE)): cushion_at(s * .4, -.345, .49, .36, c, rz=s * -8, lean=16, t=.13, seed=s + 2)


lib.ALTS.update({
    'master_bed': [('Leather sleigh', lambda lv: bed_sleigh(2.0, 2.15, lv, 'master bed', .8)), ('Four-poster', lambda lv: bed_fourposter(2.0, 2.15, lv, 'master bed', .7))],
    'guest_bed': [('Iron & brass', lambda lv: bed_iron(2.0, 2.12, lv, 'guest bed')), ('Cane headboard', lambda lv: bed_cane(2.0, 2.12, lv, 'guest bed'))],
    'bed2_bed': [("Kids' bed", lambda lv: _turn(bed_kids, 1.92, 2.1, lv, 'bed 1')), ('Cane headboard', lambda lv: _turn(bed_cane, 1.92, 2.1, lv, 'bed 1'))],
    'bed3_bed': [("Kids' bed", lambda lv: bed_kids(1.94, 2.14, lv, 'oak bed')), ('Four-poster', lambda lv: bed_fourposter(1.94, 2.14, lv, 'oak bed'))],
    'living_sofa': [('Leather Chesterfield', _corner_alt(sofa_chesterfield, (COTTON, RUST))), ('Rattan & cane', _corner_alt(sofa_rattan, (RUST, SAGEV)))],
    'hall_sofa': [('Leather Chesterfield', _hall_alt(sofa_chesterfield, (COTTON, RUST))), ('Rattan & cane', _hall_alt(sofa_rattan, (RUST, SAGEV)))],
    'lounge_sofa': [('Leather Chesterfield', _lounge_alt(sofa_chesterfield, (COTTON, RUST))), ('Rattan & cane', _lounge_alt(sofa_rattan, (RUST, SAGEV)))],
    'living_chairs': [('Egg chair', chair_egg), ('Rocking chair', chair_rocking)],
    'hall_chairs': [('Egg chair', chair_egg), ('Rocking chair', chair_rocking)],
    'lounge_chairs': [('Egg chair', chair_egg), ('Rocking chair', chair_rocking)],
    'dining': [('Farmhouse trestle', dining_trestle), ('Marble & chrome', dining_marble)],
    'master_ns': [('Oak drum', lambda lv: ns_drum(0, -.25, .21, .4065, lv, 'master nightstand')), ('Floating lacquer', lambda lv: ns_float(-.28, .28, -.45, -.04, .4065, lv, 'master nightstand'))],
    'guest_ns': [('Oak drum', lambda o, lv: ns_drum(0, -.24, .24, .545, lv, 'guest nightstand')), ('Floating lacquer', lambda o, lv: ns_float(-.32, .32, -.46, -.01, .545, lv, 'guest nightstand'))],
    'bed2_ns': [('Oak drum', lambda lv: ns_drum(0, 0, .22, .55, lv, 'nightstand')), ('Floating lacquer', lambda lv: _turn(ns_float, -.28, .28, -.2, .22, .55, lv, 'nightstand'))],
    'bed3_ns': [('Oak drum', lambda s, lv: ns_pill(*sorted((s * 1.02, s * 1.78)), -.46, -.045, .515, lv, 'oak floating nightstand')), ('Floating lacquer', lambda s, lv: ns_float(*sorted((s * 1.02, s * 1.78)), -.46, -.045, .515, lv, 'oak floating nightstand'))],
    'theatre': [('Bean bags', lambda o, lv: lib.scaled((.92, .92, .92), beanbags, o, lv)), ('Velvet loveseat', lambda o, lv: lib.scaled((.92, .92, .92), velvet_loveseat, o, lv))],
})


def sun_lounger(k, towel, lv=None, L=1.95, W=.66):
    """Slatted teak pool lounger: head at x = 0, foot toward +x, back raised 32 degrees on a strut, two-part cushion, a folded towel at the foot."""
    T, C, hy, xb = TEAK, film.mat('loungerFab', '#D8CDBB', 1., tex=film.L_, look=True, tile=.5), W / 2, .74
    with piece(f'sun lounger {k}', lv=lv):
        for s in (-1, 1):
            box(.06, s * hy - .022, .235, L, s * hy + .022, .3, T, bevel=.01)
            for x in (.2, L - .16): box(x - .024, s * (hy - .002) - .02, 0, x + .024, s * (hy - .002) + .02, .24, T, bevel=.007)
        for x in (.085, L - .025): box(x - .022, -hy + .02, .24, x + .022, hy - .02, .292, T, bevel=.007)
        n = 15; a, b = xb + .03, L - .06
        for i in range(n): x = a + (b - a) * (i + .5) / n; box(x - .031, -hy + .02, .284, x + .031, hy - .02, .302, T)
        with pose(xb, 0, .302, ry=32):                                                                  # the raised back
            for s in (-1, 1): box(-.74, s * (hy - .05) - .016, -.03, 0, s * (hy - .05) + .016, .002, T, bevel=.006)
            for i in range(9): x = -.735 + .72 * (i + .5) / 9; box(x - .031, -hy + .03, 0, x + .031, hy - .03, .016, T)
            soft(-.75, -hy + .03, .017, -.005, hy - .03, .087, C, r=.032, puff=(.004, .004, .012), div=(6, 5, 1), wrinkle=.003, wf=5, seed=k)
        for s in (-1, 1): rod((.3, s * (hy - .07), .25), (.3, s * (hy - .07), .302 + (xb - .3) * math.tan(math.radians(32)) - .03), .011, T, segs=10)
        soft(xb + .035, -hy + .03, .303, L - .05, hy - .03, .373, C, r=.032, puff=(.004, .004, .012), div=(8, 5, 1), wrinkle=.003, wf=5, seed=k + 4)
    with piece(f'lounger towel {k}', 'decor') as it:
        it['shelf'] = True; x = L - .36
        for i in range(3): soft(x - .13 + .004 * i, -.2 + .003 * i, .381 + .026 * i, x + .13 - .004 * i, .2 - .003 * i, .409 + .026 * i, towel, r=.013, puff=(0, 0, .002), div=(3, 4, 1), wrinkle=.002, wf=7, seed=k + i)


def porch_swing(hang, lv=None, w=1.5, d=.6):
    """Slatted teak swing seat (back at +y, you sit facing -y): raked slat back, arms, one long cushion, each side on two ropes that meet at a ring under a single rope."""
    T, C, R = TEAK, film.mat('loungerFab', '#D8CDBB', 1., tex=film.L_, look=True, tile=.5), film.mat('swingRope', '#CDB994', .9)
    h, r = w / 2, 14
    with piece('porch swing', 'hang', lv):
        for y in (-d / 2, d / 2): box(-h, y - .022, .37, h, y + .022, .425, T, bevel=.009)
        for x in (-h + .03, 0, h - .03): box(x - .022, -d / 2 + .02, .375, x + .022, d / 2 - .02, .415, T, bevel=.006)
        for i in range(7): y = -d / 2 + .06 + (d - .12) * i / 6; box(-h + .01, y - .034, .413, h - .01, y + .034, .43, T)
        with pose(0, d / 2 - .01, .425, rx=-r):
            for x in (-h + .03, h - .03): box(x - .022, -.02, 0, x + .022, .02, .5, T, bevel=.007)
            for z in (.06, .47): box(-h + .03, -.016, z - .028, h - .03, .016, z + .028, T, bevel=.007)
            n = 15
            for i in range(n): x = -h + .1 + (w - .2) * i / (n - 1); box(x - .022, -.008, .08, x + .022, .008, .45, T)
        for s in (-1, 1):
            x = s * (h - .03)
            box(x - .02, -d / 2 + .0, .42, x + .02, -d / 2 + .04, .64, T, bevel=.007)
            box(x - .032, -d / 2 - .03, .635, x + .032, d / 2 + .04, .66, T, bevel=.009)
            xr, top = s * (h + .035), 1.75
            for y in (-d / 2, d / 2): rod((xr, y, .395), (xr, 0, top), .0075, R, segs=8); rod((xr - s * .06, y, .395), (xr + s * .012, y, .395), .009, BRASS, segs=10)
            rod((xr, 0, top - .01), (xr, 0, hang), .0085, R, segs=8); cyl(xr, 0, hang - .012, hang, .04, BRASS, 20)
            lathe(xr, 0, top - .03, [(0, 0), (.016, .006), (.022, .03), (.016, .054), (0, .06)], BRASS, 14)
        soft(-h + .06, -d / 2 + .01, .431, h - .06, d / 2 - .03, .515, C, r=.035, puff=(.004, .006, .014), div=(8, 4, 1), wrinkle=.004, wf=5, seed=3)
    for k, (x, m) in enumerate(((-h + .33, RUST), (h - .33, SAGEV))):
        cushion_at(x, d / 2 - .062, .52, .38, m, rz=(4, -5)[k], lean=r, t=.13, seed=k + 60)
