"""Fixtures and dressing: bathroom and kitchen fittings modelled from real proportions (Poly Haven has no sanitaryware),
plus small lived-in details. Everything places itself in the current frame, standing on z, front facing +y,
and registers itself with lib.item for the alignment check.
"""
import math, random
import bmesh
from mathutils import Vector
from lib import *          # noqa: F401,F403
import lib
from kit import *          # noqa: F401,F403

CERAMIC = mat('ceramicGloss', '#F4F2EE', .08, gloss=.35)
CERAMIC_M = mat('ceramicMatte', '#EDEAE4', .4, gloss=.12)
STEEL = mat('brushedSteel', '#B9BDC1', .3, metal=1., gloss=.45)
BRASS_B = mat('brushedBrass', '#B48A52', .28, metal=1., gloss=.4)
GUNMETAL = mat('gunmetal', '#3A3B3D', .3, metal=1., gloss=.35)
HOB = mat('hobGlass', '#0D0E10', .05, gloss=.7)
RING = mat('hobRing', '#5B5E62', .2)
TERRY = mat('terryWhite', '#FBF8F3', 1., tex='terry_cloth_g.jpg', tile=.25)
TERRY_S = mat('terrySand', '#DCCBB2', 1., tex='terry_cloth_g.jpg', tile=.25)
TERRY_G = mat('terrySage', '#AEB89E', 1., tex='terry_cloth_g.jpg', tile=.25)
GLASSW = mat('drinkGlass', '#E8F0F2', 0., kind='glass', gloss=.9, double=True)
WATERB = mat('bathWater', '#9CC9CF', .02, kind='water', gloss=1., double=True)
PAPER = mat('paper', '#F2EEE6', .9)
WAX = mat('candleWax', '#F3EDE0', .6)
SOAP = mat('soapAmber', '#9C6B3A', .2, gloss=.3)
AMBER = mat('amberGlass', '#7A4A22', .1, gloss=.5)
CLOTH = [mat(f'cloth{i}', c, 1., tex='rough_linen_g.jpg', tile=.5) for i, c in
         enumerate(('#E9E3D9', '#2E3540', '#B08E6E', '#6E7B6A', '#F3F1EC', '#8A5A48', '#C9C3BA', '#3D3A37'))]
MIRROR = mat('mirror', '#B9C0C4', .05, metal=1., gloss=.9)
HAIRLINE = mat('steelDark', '#2A2C2E', .35, metal=.9, gloss=.3)


# ---------------------------------------------------------------- shape helpers
def olathe(x, y, z, profile, sx, sy, m, segs=40, cap_bottom=False, cap_top=False):
    """Lathe a (radius, height) profile about z, stretched to an oval (sx, sy are the radii for r = 1)."""
    bm = bmesh.new(); rings = []
    for (r, h) in profile:
        rings.append([bm.verts.new((x + r * sx * math.cos(2 * math.pi * i / segs), y + r * sy * math.sin(2 * math.pi * i / segs), z + h))
                      for i in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs; bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_bottom: bm.faces.new(list(reversed(rings[0])))
    if cap_top: bm.faces.new(rings[-1])
    lib._emit(bm, m)


def arc_tube(points, r, m, segs=10, n=12):
    """Smooth tube through control points (Catmull-Rom), for taps, spouts and rails."""
    P = [Vector(p) for p in points]; out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    tube([tuple(p) for p in out], r, m, segs)


def rbox(x0, y0, z0, x1, y1, z1, m, r=.02, seg=3):
    box(x0, y0, z0, x1, y1, z1, m, bevel=r, seg=seg)


# ---------------------------------------------------------------- bathroom
def vessel_basin(x, y, z, w=.5, d=.38, m=CERAMIC):
    """Oval vessel basin standing on a counter at z: thin wall, rolled rim, drain."""
    prof = [(.0, .01), (.62, .0), (.86, .04), (.98, .1), (1., .135), (.97, .145), (.93, .135), (.88, .09), (.66, .035), (0., .025)]
    olathe(x, y, z, prof, w / 2, d / 2, m, 48)
    cyl(x, y, z + .026, z + .03, .025, STEEL, 20)


def wall_spout(x, y, z, reach=.17, m=BRASS_B):
    """Wall-mounted basin mixer coming out of the wall behind (wall at y + 0, spout toward -y), lever on top."""
    cyl(x, y - .005, z - .035, z + .035, .03, m, 24) if False else None
    rbox(x - .035, y - .012, z - .035, x + .035, y, z + .035, m, .006)          # rose plate
    arc_tube([(x, y - .01, z), (x, y - reach * .6, z), (x, y - reach, z - .02)], .011, m, 12)
    tube([(x + .06, y - .012, z + .02), (x + .06, y - .07, z + .025)], .008, m, 8)    # lever


def deck_mixer(x, y, z, m=STEEL, h=.32, reach=.2):
    """Gooseneck kitchen mixer on the counter at z: spout curves over toward -y."""
    cyl(x, y, z, z + .02, .03, m, 24)
    arc_tube([(x, y, z + .02), (x, y, z + h * .7), (x, y - .02, z + h), (x, y - reach * .6, z + h * 1.02), (x, y - reach, z + h * .82)], .014, m, 14, 10)
    tube([(x + .03, y, z + .1), (x + .1, y + .01, z + .14)], .008, m, 8)


def freestanding_tub(x, y, z, L=1.7, W=.8, m=CERAMIC):
    """Oval stone-resin bathtub: flared outer shell, thick rolled rim, hollow inside, water surface, drain."""
    outer = [(.86, 0.), (.9, .03), (.96, .2), (.995, .45), (1., .58)]
    rim = [(1., .58), (.985, .6), (.95, .6), (.93, .58)]
    inner = [(.93, .58), (.9, .45), (.84, .2), (.72, .1), (.4, .08), (0., .075)]
    olathe(x, y, z, outer + rim[1:] + inner[1:], L / 2, W / 2, m, 64)
    olathe(x, y, z, [(.86, 0.), (0., 0.)], L / 2, W / 2, m, 64)          # base
    olathe(x, y, z + .42, [(0., 0.), (.905, 0.)], L / 2, W / 2, WATERB, 64)
    cyl(x + L * .32, y, z + .076, z + .08, .03, STEEL, 20)


def tub_filler(x, y, z, m=BRASS_B):
    """Floor-standing bath mixer: column, gooseneck spout over the rim, handset on its cradle."""
    cyl(x, y, z, z + .015, .07, m, 28); cyl(x, y, z, z + .86, .022, m, 16)
    arc_tube([(x, y, z + .84), (x, y, z + 1.0), (x - .06, y, z + 1.04), (x - .2, y, z + .96)], .016, m, 12, 10)
    box(x + .018, y - .03, z + .7, x + .05, y + .03, z + .76, m, bevel=.008)
    cyl(x + .06, y, z + .55, z + .78, .016, m, 12)


def wc_wallhung(x, y, z, m=CERAMIC):
    """Wall-hung WC on the wall behind (y + 0), bowl toward -y: rimless bowl, slim seat and lid, flush plate."""
    bx, by = x, y - .3
    prof = [(0., .22), (.55, .22), (.9, .26), (1., .32), (1., .4), (.97, .41)]
    olathe(bx, by, z, prof, .18, .27, m, 40)
    box(x - .17, y - .2, z + .22, x + .17, y, z + .41, m, bevel=.03, seg=2)          # back, into the wall
    olathe(bx, by, z + .41, [(.96, 0.), (1., .006), (1., .03), (.96, .035), (0., .035)], .185, .275, CERAMIC_M, 40)    # lid closed
    rbox(x - .12, y - .012, z + 1.0, x + .12, y, z + 1.16, GUNMETAL, .006)          # flush plate
    for sx in (-.05, .05): rbox(x + sx - .04, y - .018, z + 1.03, x + sx + .04, y - .012, z + 1.13, STEEL, .004)


def rain_shower(x, y, z_ceiling, wall_y=None, wall_x=None, m=GUNMETAL):
    """Square rain head on a ceiling arm, a thermostatic plate and a handset on a slide rail on the wall."""
    tube([(x, y, z_ceiling), (x, y, z_ceiling - .25)], .012, m, 10)
    rbox(x - .15, y - .15, z_ceiling - .27, x + .15, y + .15, z_ceiling - .25, m, .006)
    for i in range(-3, 4):
        for j in range(-3, 4): cyl(x + i * .035, y + j * .035, z_ceiling - .2705, z_ceiling - .27, .004, HAIRLINE, 6)
    if wall_x is not None:          # controls on a wall x = wall_x, facing +x
        rbox(wall_x, y - .1, 1.0 + z_ceiling - CH, wall_x + .012, y + .1, 1.18 + z_ceiling - CH, m, .005)
        for k, dz in enumerate((1.06, 1.12)): cyl(wall_x + .012, y - .05 + k * .1, dz + z_ceiling - CH, dz + z_ceiling - CH, .025, m, 16) if False else \
            box(wall_x + .012, y - .07 + k * .1, dz - .02 + z_ceiling - CH, wall_x + .04, y - .03 + k * .1, dz + .02 + z_ceiling - CH, m, bevel=.008)
        tube([(wall_x + .02, y + .3, .9 + z_ceiling - CH), (wall_x + .02, y + .3, 1.9 + z_ceiling - CH)], .01, m, 8)
        arc_tube([(wall_x + .03, y + .3, 1.5 + z_ceiling - CH), (wall_x + .09, y + .3, 1.6 + z_ceiling - CH), (wall_x + .12, y + .3, 1.72 + z_ceiling - CH)], .016, m, 10, 6)


def linear_drain(x0, x1, y, z, m=GUNMETAL):
    box(x0, y - .04, z, x1, y + .04, z + .002, m)
    for xx in [x0 + .02 + k * .03 for k in range(int((x1 - x0 - .04) / .03) + 1)]: box(xx, y - .03, z + .002, xx + .012, y + .03, z + .003, HAIRLINE)


def towel_ladder(x, y, z, w=.5, h=1.6, m=BRASS_B):
    """Heated towel rail on the wall behind (y + 0), rails toward -y, with a folded towel hung over two rungs."""
    for sx in (-w / 2, w / 2):
        tube([(x + sx, y - .07, z + .15), (x + sx, y - .07, z + h)], .014, m, 10)
        for zz in (.3, h - .1): tube([(x + sx, y, z + zz), (x + sx, y - .07, z + zz)], .01, m, 8)
    for k in range(7): tube([(x - w / 2, y - .07, z + .3 + k * (h - .4) / 6), (x + w / 2, y - .07, z + .3 + k * (h - .4) / 6)], .009, m, 8)
    rbox(x - w / 2 + .05, y - .1, z + .75, x + w / 2 - .05, y - .04, z + 1.32, TERRY_S, .02)


def towel_stack(x, y, z, n=3, w=.32, d=.24, mats=(TERRY, TERRY_S, TERRY)):
    for i in range(n):
        rbox(x - w / 2 + i * .004, y - d / 2, z + i * .055, x + w / 2 - i * .004, y + d / 2, z + (i + 1) * .055 - .003, mats[i % len(mats)], .022)


def soap_set(x, y, z):
    """Amber pump bottle, a tumbler with two brushes, on a small brass tray."""
    rbox(x - .14, y - .07, z, x + .14, y + .07, z + .012, BRASS_B, .004)
    lathe(x - .07, y, z + .012, [(.03, 0), (.032, .01), (.032, .13), (.016, .145), (.012, .16)], AMBER, 20)
    tube([(x - .07, y, z + .17), (x - .07, y, z + .2), (x - .07, y - .04, z + .2)], .005, BRASS_B, 6)
    lathe(x + .06, y, z + .012, [(.03, 0), (.034, .1), (.0, .1)], GLASSW, 20)
    for dx in (-.008, .01): tube([(x + .06 + dx, y, z + .03), (x + .06 + dx * 2, y + .01, z + .19)], .004, CERAMIC_M, 6)


def backlit_mirror(axis_y, x0, x1, z0, z1, wall_y):
    """Mirror on the wall y = wall_y (facing -y), floating 3 cm off it with a warm LED halo behind."""
    box(x0, wall_y - .03, z0, x1, wall_y - .022, z1, MIRROR)
    box(x0 + .03, wall_y - .022, z0 + .03, x1 - .03, wall_y - .005, z1 - .03, GUNMETAL)
    box(x0 + .02, wall_y - .006, z0 + .02, x1 - .02, wall_y - .002, z1 - .02, LED)


def candle(x, y, z, h=.12, r=.035):
    cyl(x, y, z, z + h, r, WAX, 20); tube([(x, y, z + h), (x, y, z + h + .012)], .0015, BLACK, 4)


def plate_set(x, y, z, rot=0.):
    """A place setting: charger, plate, linen napkin, knife and fork, a wine glass."""
    with frame(x, y, z, rot):
        lathe(0, 0, 0, [(.0, 0), (.15, .002), (.16, .012), (.152, .014)], BRASS_B, 40)
        lathe(0, 0, .013, [(.0, 0), (.1, .002), (.13, .016), (.126, .018)], CERAMIC, 40)
        rbox(-.06, -.04, .03, .06, .04, .036, CLOTH[0], .004)
        for sx in (-.19, .19): box(sx - .008, -.09, 0, sx + .008, .09, .003, STEEL, bevel=.002)
        lathe(.16, .15, 0, [(.035, 0), (.035, .003), (.004, .01), (.004, .1), (.03, .12), (.042, .17), (.038, .22)], GLASSW, 24)


def book_row(x0, x1, y, z, depth=.24, seed=0, lean=True):
    """Hardback books standing on a shelf at z, spines facing -y, occasional gap and a lying stack."""
    r = random.Random(seed); x = x0
    while x < x1 - .03:
        if r.random() < .08 and x < x1 - .3:      # a short horizontal stack
            for k in range(r.randint(2, 4)):
                w = r.uniform(.17, .24); box(x, y - depth / 2, z + k * .035, x + w, y + depth / 2 - .02, z + (k + 1) * .035 - .002, CLOTH[r.randrange(8)])
            x += .27; continue
        w = r.uniform(.022, .048); h = r.uniform(.2, .3)
        if w + x > x1: break
        box(x, y - depth / 2 + r.uniform(0, .02), z, x + w, y + depth / 2 - .02, z + h, CLOTH[r.randrange(8)])
        x += w + .002


def hanging_clothes(x0, x1, y, z_rod, seed=0):
    """Clothes on hangers along a rod (rod along x at y, height z_rod)."""
    tube([(x0, y, z_rod), (x1, y, z_rod)], .012, BRASS_B, 10)
    r = random.Random(seed); x = x0 + .06
    while x < x1 - .06:
        L = r.choice((.95, .95, 1.1, .7)); c = CLOTH[r.randrange(8)]
        arc_tube([(x, y - .2, z_rod - .06), (x, y, z_rod - .02), (x, y + .2, z_rod - .06)], .004, GUNMETAL, 6, 4)
        box(x - .012, y - .23, z_rod - .06 - L, x + .012, y + .23, z_rod - .05, c, bevel=.008)
        x += r.uniform(.05, .08)


def folded_stack(x, y, z, n=4, w=.3, d=.28, seed=0):
    r = random.Random(seed)
    for k in range(n): rbox(x - w / 2, y - d / 2, z + k * .045, x + w / 2, y + d / 2, z + (k + 1) * .045 - .004, CLOTH[r.randrange(8)], .015)


def shoe_pair(x, y, z, c=None):
    c = c or CLOTH[7]
    for sx in (-.055, .055):
        box(x + sx - .04, y - .13, z, x + sx + .04, y + .13, z + .03, BLACK, bevel=.012)
        box(x + sx - .038, y - .02, z + .03, x + sx + .038, y + .12, z + .09, c, bevel=.025, seg=2)


def throw_blanket(x0, y0, x1, y1, z, m=None):
    """Knitted throw draped over a sofa arm or the end of a bed (a soft slab with a fold)."""
    m = m or CLOTH[2]
    rbox(x0, y0, z, x1, y1, z + .03, m, .014)
    rbox(x0, y0 - .02, z - .25, x1, y0 + .02, z + .02, m, .014)


# ---------------------------------------------------------------- bar: bottles, decanter, glasses, ice bucket
BOTTLE = {k: mat(f'bottle_{k}', c, r, gloss=g) for k, c, r, g in (
    ('amber', '#5A2E0E', .08, .55), ('cognac', '#4A2108', .08, .55), ('green', '#173023', .08, .6), ('clear', '#C6D1D1', .05, .7),
    ('blue', '#1D3550', .06, .6), ('rum', '#2B160A', .08, .55), ('smoke', '#3A3A36', .08, .55))}
LABEL = [mat('labelCream', '#EDE5D3', .7), mat('labelBlack', '#17181B', .5), mat('labelWine', '#5B1A1E', .6), mat('labelWhite', '#F6F5F1', .6), mat('labelGold', '#B59358', .4, metal=.6)]
CORK = mat('cork', '#8A6A48', .8)
BOTTLE_H = {'wine': .315, 'square': .28, 'gin': .295, 'vodka': .34, 'cognac': .235, 'rum': .285}


def bottle(x, y, z, kind, body, label, cap, segs=12):
    """A full liquor or wine bottle standing at (x, y, z). Heights in BOTTLE_H; label faces every way (a wrapped band)."""
    if kind == 'square':
        rbox(x - .043, y - .043, z, x + .043, y + .043, z + .19, body, .01, 1)
        olathe(x, y, z, [(.03, .19), (.02, .215), (.016, .25)], 1, 1, body, segs)
        box(x - .044, y - .044, z + .06, x + .044, y + .044, z + .14, label)
        cyl(x, y, z + .25, z + .28, .019, cap, segs); return
    P = {'wine':   [(0, 0), (.036, .002), (.037, .2), (.03, .232), (.016, .255), (.014, .3)],
         'gin':    [(0, 0), (.042, .003), (.042, .19), (.035, .215), (.017, .236), (.015, .27)],
         'vodka':  [(0, 0), (.035, .003), (.036, .25), (.021, .28), (.013, .3), (.013, .315)],
         'rum':    [(0, 0), (.04, .003), (.041, .17), (.026, .2), (.017, .222), (.016, .26)],
         'cognac': [(0, 0), (.058, .004), (.068, .06), (.063, .13), (.03, .17), (.016, .19), (.016, .205)]}[kind]
    sy = .55 if kind == 'cognac' else 1
    olathe(x, y, z, P, 1, sy, body, segs)
    top = P[-1][1]
    if kind == 'cognac':
        box(x - .045, y - .068 * sy - .002, z + .05, x + .045, y - .068 * sy + .002, z + .11, label)
        olathe(x, y, z + top, [(.019, 0), (.019, .012), (.012, .02), (.0, .03)], 1, 1, cap, segs); return
    rb = P[2][0] + .0015; lo, hi = {'wine': (.06, .15), 'gin': (.07, .16), 'vodka': (.08, .18), 'rum': (.06, .14)}[kind]
    cyl(x, y, z + lo, z + hi, rb, label, segs, cap=False)
    cyl(x, y, z + top - .002, z + top + (.015 if kind != 'wine' else .03), P[-1][0] + .002, cap, segs)


def bottle_row(x0, x1, y, z, kinds, bodies, labels, caps, n=None, pitch=.155):
    """Bottles spaced evenly and centred between x0 and x1, cycling through kinds/bodies/labels/caps."""
    n = n or int((x1 - x0) / pitch); step = (x1 - x0) / n
    for i in range(n):
        bottle(x0 + step * (i + .5), y, z, kinds[i % len(kinds)], bodies[i % len(bodies)], labels[i % len(labels)], caps[i % len(caps)])


def tumbler(x, y, z, fill=None):
    olathe(x, y, z, [(.0, .0), (.037, .0), (.037, .095), (.034, .095), (.033, .012), (.0, .012)], 1, 1, GLASSW, 16)
    if fill: cyl(x, y, z + .012, z + .04, .032, fill, 16)


def decanter(x, y, z, fill):
    olathe(x, y, z, [(0, 0), (.06, 0), (.07, .05), (.068, .14), (.05, .18), (.025, .2), (.022, .23), (.03, .235)], 1, 1, GLASSW, 20, cap_bottom=True)
    olathe(x, y, z + .004, [(0, 0), (.064, 0), (.066, .05), (.065, .11), (0, .11)], 1, 1, fill, 20)
    olathe(x, y, z + .232, [(.02, 0), (.04, .03), (.035, .07), (0, .09)], 1, 1, GLASSW, 16)


def ice_bucket(x, y, z):
    olathe(x, y, z, [(0, 0), (.08, 0), (.09, .005), (.1, .2), (.105, .205), (.095, .205), (.086, .01), (0, .01)], 1, 1, STEEL, 24)
    for s in (-1, 1): arc_tube([(x + s * .1, y, z + .16), (x + s * .125, y, z + .14), (x + s * .1, y, z + .12)], .005, STEEL, 6, 4)


def shaker(x, y, z):
    olathe(x, y, z, [(0, 0), (.04, 0), (.045, .13), (.04, .15), (.03, .19), (.015, .21), (.017, .23), (0, .235)], 1, 1, STEEL, 20)


def book_stack(x, y, z, n=3, seed=0, rot=0.):
    """A few hardbacks lying on a table or shelf, each a little turned and offset, the largest at the bottom."""
    r = random.Random(seed)
    with frame(x, y, z, rot + r.uniform(-8, 8)):
        zz = 0.
        for k in range(n):
            w, d, t = .26 - k * .025 + r.uniform(-.01, .01), .19 - k * .015, r.uniform(.022, .035)
            with frame(r.uniform(-.015, .015), r.uniform(-.015, .015), zz, r.uniform(-6, 6)):
                box(-w / 2, -d / 2, 0, w / 2, d / 2, t, CLOTH[r.randrange(8)])
                box(-w / 2 + .004, -d / 2 + .003, .003, w / 2 - .002, d / 2 - .003, t - .003, PAPER)
            zz += t
