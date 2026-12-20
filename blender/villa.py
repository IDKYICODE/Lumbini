"""Lumbini Vana — 350 sq yd East-facing villa (G+2, 4478 sq ft), built procedurally from the brochure plan.

Run:  blender -b -P blender/villa.py [-- --preview [Spot name ...]]
Writes build/villa.blend and build/layout.json (walk areas, stairs, collision, teleport spots, probes).

The plan is entered in PLAN PIXELS: coordinates read off refs/brochure/e350_{gf,ff,sf}.jpg (the brochure plan,
enlarged 4x). X(px), Y(py) convert to metres. To use a corrected plan, change the pixel numbers below.
Image orientation: bottom = East (road, front), right = North, top = West (rear), left = South.
World: x to the image right, y to the image top (so the road is at -y), z up.
"""
import re, sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Vector
from lib import *          # noqa: F401,F403
import lib
sc = reset()
from kit import *          # noqa: F401,F403  (materials need the fresh scene)
import kit

# ---------------------------------------------------------------- realism pass: every generated surface onto a photoscan
lib.SWAP.update({'weave.jpg': 'rough_linen_g.jpg', 'velvet.jpg': 'velour_velvet_g.jpg', 'boucle.jpg': 'knitted_fleece_g.jpg',
                 'marble.jpg': 'marble_01_g.jpg', 'oak_planks.jpg': 'f_oak_floor.jpg', 'carpet_dark.jpg': 'poly_wool_herringbone_g.jpg',
                 'lawn.jpg': 'leafy_grass'})
for _m in list(lib._mats.values()):                  # kit materials already made
    if _m.get('tex') in lib.SWAP: retex(_m, lib.SWAP[_m['tex']])
retex(EXT_W, 'f_render.jpg', 3., '#FFFFFF', rough=.75)          # fine warm-white render; inside paint stays plain
retex(STONE, 'f_travertine.jpg', 2.4, '#FFFFFF', gloss=.1, rough=.45); retex(DECK, 'wood_floor_deck', 2., '#A8BDB6', rough=.5)
retex(MARBLE, 'f_marble_floor.jpg', 2.4, gloss=1.4, rough=.1)
retex(LEATHER, 'fabric_leather_02'); retex(LEATHER_D, 'fabric_leather_02', tint='#5A5450')
retex(LAWN, 'leafy_grass', 2.5, '#B9CDA2')
_RUG_TINT = {'rugCloud': '#DCD9D3', 'rugLiving': '#77706A', 'rugLounge': '#CFBEA4'}
_RUG_BIND = mat('rugBinding', '#5E554C', 1., tex='rough_linen_g.jpg', tile=.3)


def rug(x0, y0, x1, y1, m, z, b=.08):
    """Wool herringbone rug at true scale with a linen binding (replaces the kit's printed rugs)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
    field = mat('rugWool_' + m.name, _RUG_TINT.get(m.name, '#D8D2C8'), 1., tex='poly_wool_herringbone_g.jpg', tile=.6)
    box(x0 + b, y0 + b, z, x1 - b, y1 - b, z + .012, field, bevel=.003)
    for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + b), (x0, y1 - b, x1, y1), (x0, y0 + b, x0 + b, y1 - b), (x1 - b, y0 + b, x1, y1 - b)):
        box(a0, b0, z, a1, b1, z + .014, _RUG_BIND, bevel=.003)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
from decor import *          # noqa: F401,F403  (fixtures, dressing: shared with the penthouse kit)
from mathutils import Matrix
import bmesh


def point(x, y, z, power=25, col=(1, .8, .58)): LIGHTS.append(('POINT', (x, y, z), power, .08, col, 0))


# every kit furniture piece is registered for the alignment check (tools/qa.py)
_REG_N = {}
def _reg(fn, kind='furn'):
    def w(*a, **k):
        n = _REG_N[fn.__name__] = _REG_N.get(fn.__name__, 0) + 1
        with item(f'{fn.__name__} {n}', kind): return fn(*a, **k)
    return w
sofa, armchair, coffee_table, side_table, nightstand, wardrobe, bed, balcony_set = map(_reg, (sofa, armchair, coffee_table, side_table, nightstand, wardrobe, bed, balcony_set))
tv_unit = _reg(tv_unit, 'hang')
dining_chair = _reg(dining_chair, 'under'); swing = _reg(swing, 'hang')
def sofa_pillows(w, mats, arms=.2, seat=.42, s_=.44):
    """Scatter cushions inside a kit sofa's frame: one by each arm, resting on the seat, leaning back against the
    back cushion by 8 degrees, each turned a little. Call inside the same frame() as sofa(w)."""
    for k, sx in enumerate((-1, 1)[:len(mats)] if len(mats) > 1 else (1,)):
        x = sx * (w / 2 - arms - s_ / 2 - .04)
        with item('cushion', 'decor') as rec:
            rec['shelf'] = True
            lib._frame.append(lib._frame[-1] @ Matrix.Translation((x, .0, seat - .015)) @ Matrix.Rotation(math.radians(-6 * sx), 4, 'Z')
                              @ Matrix.Rotation(math.radians(8), 4, 'X'))
            box(-s_ / 2, -.075, 0, s_ / 2, .075, s_, mats[k % len(mats)], bevel=.07, seg=3)
            lib._frame.pop()


def prop(name, x, y, z, h=None, w=None, rot=0., kind='decor', lv=None, label=None, shelf=False, allow=(), max_faces=None, variant=0):
    """A real scanned object (Poly Haven), registered for the alignment check. Front of most scans faces -y."""
    with item(label or name, kind, lv, allow) as rec:
        model(name, x, y, z, height=h, width=w, rot=rot, max_faces=max_faces, variant=variant)
        if shelf: rec['shelf'] = True


def lamp_table(x, y, z, h=.55, shade=.36):
    """Ceramic table lamp with a linen drum shade, lit in the evening bake."""
    with item('table lamp', 'decor'):
        lathe(x, y, z, [(.09, 0), (.11, .06), (.1, .22), (.04, .32), (.02, h - .2)], CERAMIC_M, 28)
        tube([(x, y, z + h - .22), (x, y, z + h - .12)], .006, BRASS_B, 6)
        lathe(x, y, z + h - .2, [(shade / 2, 0), (shade / 2 - .02, .22)], LAMP, 36)
    point(x, y, z + h - .08, 16)


def floor_lamp(x, y, z):
    with item('floor lamp', 'furn'):
        cyl(x, y, z, z + .03, .18, BRONZE, 24); cyl(x, y, z + .03, z + 1.45, .012, BRONZE, 8)
        lathe(x, y, z + 1.4, [(.22, 0), (.18, .3)], LAMP, 32)
    point(x, y, z + 1.5, 22)


def counter_with_cutouts(x0, x1, y0, y1, z, holes, m=QUARTZ, t=.04):
    """A worktop with rectangular cut-outs (sink, hob): built as strips around them."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[2] for h in holes})
    for a, b in zip(xs, xs[1:]):
        hs = sorted([h for h in holes if h[0] <= a + 1e-6 and h[2] >= b - 1e-6], key=lambda h: h[1])
        cur = y0
        for h in hs:
            if h[1] > cur: box(a, cur, z, b, h[1], z + t, m)
            cur = h[3]
        if cur < y1: box(a, cur, z, b, y1, z + t, m)


def undermount_sink(x, y, z_top, w=.72, d=.42, depth=.22):
    """Stainless basin hung under the worktop cut-out: walls, floor, drain."""
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2; zb = z_top - depth
    for (a0, b0, a1, b1) in ((x0, y0, x1, y0 + .008), (x0, y1 - .008, x1, y1), (x0, y0, x0 + .008, y1), (x1 - .008, y0, x1, y1)):
        box(a0, b0, zb, a1, b1, z_top, STEEL)
    box(x0, y0, zb - .008, x1, y1, zb, STEEL); cyl(x, y, zb, zb + .003, .045, HAIRLINE, 20)


def induction_hob(x, y, z_top, w=.78, d=.5):
    box(x - w / 2, y - d / 2, z_top - .006, x + w / 2, y + d / 2, z_top + .004, HOB)
    for (dx, dy, r) in ((-.2, -.1, .1), (.2, -.1, .1), (-.2, .12, .08), (.2, .12, .12)):
        segs = 28; pts = [(x + dx + r * math.cos(2 * math.pi * k / segs), y + dy + r * math.sin(2 * math.pi * k / segs), z_top + .0045) for k in range(segs + 1)]
        tube(pts, .0018, RING, 4)
    box(x - .1, y - d / 2 + .02, z_top + .004, x + .1, y - d / 2 + .05, z_top + .005, RING)


def coffee_machine(x, y, z):
    """Prosumer espresso machine in local space (back at +y, front toward -y): steel body on feet, cup rail with
    cups on top, two pressure gauges, chrome group head with a portafilter, steam wand, slotted drip tray, a cup."""
    with item('espresso machine', 'decor'):
        for sx in (-.15, .15):
            for sy in (-.17, .17): cyl(x + sx, y + sy, z, z + .02, .015, BLACK, 10)
        rbox(x - .17, y - .2, z + .02, x + .17, y + .2, z + .38, STEEL, .015)                     # body
        box(x - .171, y - .12, z + .06, x - .169, y + .18, z + .34, GUNMETAL)                     # side panels
        box(x + .169, y - .12, z + .06, x + .171, y + .18, z + .34, GUNMETAL)
        for sx in (-.15, .15): tube([(x + sx, y - .18, z + .4), (x + sx, y + .18, z + .4)], .005, STEEL, 6)     # cup rail
        for sy in (-.18, .18): tube([(x - .15, y + sy, z + .4), (x + .15, y + sy, z + .4)], .005, STEEL, 6)
        for k, dx in enumerate((-.08, 0., .08)):                                                   # cups warming on top
            lathe(x + dx, y + .05, z + .38, [(.022, 0), (.03, .02), (.034, .06), (.03, .06), (.0, .015)], CERAMIC, 16)
        box(x - .15, y - .205, z + .27, x + .15, y - .2, z + .35, GUNMETAL)                          # control panel
        for dx in (-.07, .07):
            lib._frame.append(lib._frame[-1] @ Matrix.Translation((x + dx, y - .205, z + .31)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
            cyl(0, 0, 0, .008, .03, STEEL, 24); cyl(0, 0, .008, .01, .025, PAPER, 24)              # gauges
            lib._frame.pop()
        cyl(x, y - .22, z + .2, z + .25, .04, STEEL, 24)                                             # group head
        tube([(x, y - .23, z + .19), (x, y - .25, z + .19)], .036, BLACK, 16)                        # basket
        tube([(x, y - .25, z + .19), (x, y - .4, z + .175)], .011, BLACK, 10)                        # portafilter handle
        tube([(x + .13, y - .19, z + .3), (x + .15, y - .25, z + .27), (x + .15, y - .26, z + .12)], .005, STEEL, 6)   # steam wand
        box(x - .15, y - .3, z + .02, x + .15, y - .2, z + .045, STEEL)                              # drip tray
        for k in range(9): box(x - .13 + k * .032, y - .29, z + .045, x - .12 + k * .032, y - .21, z + .047, HAIRLINE)
        lathe(x, y - .245, z + .047, [(.0, 0), (.026, 0), (.03, .02), (.034, .065), (.031, .065), (.028, .012), (.0, .012)], CERAMIC, 18)


def jar_row(x0, y, z, n=3):
    for k in range(n):
        x = x0 + k * .13; h = .14 + .04 * (k % 2)
        with item('storage jar', 'decor'):
            lathe(x, y, z, [(.05, 0), (.055, .005), (.055, h), (.0, h)], GLASSW, 20)
            lathe(x, y, z + .005, [(.05, 0), (.05, h * .6), (.0, h * .6)], [PAPER, SOAP, CLOTH[2]][k % 3], 18)
            cyl(x, y, z + h, z + h + .025, .056, WALNUT, 20)



# ---------------------------------------------------------------- plan pixels -> metres
from planmap import SX, SY, X, Y, MX, MY, PY          # noqa: E402  (the enlarged plan)
def P(px, py): return X(px), Y(py)
def R(px0, py0, px1, py1): return X(min(px0, px1)), Y(max(py0, py1)), X(max(px0, px1)), Y(min(py0, py1))

GF, FF, SF, ROOF = .45, 3.75, 7.05, 10.35
SLAB, WT, IT = .2, .23, .12
LV_G, LV_GF, LV_FF, LV_SF = level('Garden', 0.), level('Ground floor', GF), level('First floor', FF), level('Second floor', SF)
LVZ = [0., GF, FF, SF]

# plan lines (pixels)
L, RT, TOP, FR = 95, 862, 188, 1158            # building: left (south), right (north), top (rear/west), front (east)
SW0, SW1, SB0, SB1, SB2 = 105, 432, 545, 630, 722    # stair well x, bands y (upper band = arrival flight)
STX = X(SW1) - .06 - 3.15                       # the landing ends here (flights keep a 31 cm going in the wider stair hall)


MYH = Y(TOP) - WT / 2 - 1.0                    # master bedroom: face of the headboard wall (a walk-in closet lies behind it)


def walk_px(lv, *r): walk(lv, *R(*r))
def blk_px(lv, *r): blockrect(lv, *R(*r))


# ---------------------------------------------------------------- wall helpers in plan pixels
def Wh(py, px0, px1, z0, z1, t=IT, m=PAINT, m2=None, ops=(), side=-1, ext=False):
    """Image-horizontal wall (constant py) = world wall along x at Y(py). side: which world side (-y/+y) is 'outer' (m2)."""
    wall.side = side; wall.skirt = [-side] if ext else [-1, 1]
    wall('x', Y(py), X(px0), X(px1), z0, z1, t, m, m2, openings=[dict(d, a=X(d['a']), b=X(d['b'])) for d in ops])


def Wv(px, py0, py1, z0, z1, t=IT, m=PAINT, m2=None, ops=(), side=-1, ext=False):
    """Image-vertical wall (constant px) = world wall along y at X(px)."""
    wall.side = side; wall.skirt = [-side] if ext else [-1, 1]
    wall('y', X(px), Y(max(py0, py1)), Y(min(py0, py1)), z0, z1, t, m, m2,
         openings=[dict(d, a=Y(max(d['a'], d['b'])), b=Y(min(d['a'], d['b']))) for d in ops])


def ext_walls(z0, z1, segs):
    """segs: ('h'|'v', line, a, b, outer side, openings) — external walls, render outside, paint inside."""
    for kind, line, a, b, side, ops in segs:
        (Wh if kind == 'h' else Wv)(line, a, b, z0, z1, WT, PAINT, EXT_W, ops, side, ext=True)
    wall.skirt = None


LIFT_H = 2.15                                     # clear height of the lift door opening


def lift_door(z, wall_px=SW1):
    """Lift on one floor: steel frame round the opening and a lintel band (baked), the car behind the wall (baked, lit
    by its own ceiling panel). The two door leaves are not baked: the viewer slides them (web/js/nav.js)."""
    x = X(wall_px) + IT / 2; y0, y1 = Y(845), Y(742)
    FR_ = mat('liftFrame', '#2A2B2D', .4, metal=.8)
    box(x, y0 - .06, z + 2.25, x + .03, y1 + .06, z + 2.45, FR_)                                 # lintel band
    box(x, y0 - .06, z, x + .03, y0 - .004, z + 2.25, FR_); box(x, y1 + .004, z, x + .03, y1 + .06, z + 2.25, FR_)   # jambs
    box(x, y0 - .06, z + LIFT_H + .004, x + .03, y1 + .06, z + 2.25, FR_)                        # head
    box(x - IT, y0, z - .004, x + .03, y1, z + .006, STEEL)                                      # sill
    # the car: behind the wall, a little wider than the opening
    cx1 = x - IT - .002; cx0 = cx1 - 1.45; cy0, cy1 = y0 - .2, y1 + .2
    with item(f'lift car {z:.2f}', 'fixture'):
        box(cx0, cy0, z - .004, cx1, cy1, z + .004, mat('liftFloor', '#FFFFFF', .3, tex='granite_tile', tile=.6, gloss=.15))
        box(cx0, cy0, z, cx0 + .02, cy1, z + 2.32, STEEL)                                        # back wall
        box(cx0, cy0, z, cx1, cy0 + .02, z + 2.32, STEEL); box(cx0, cy1 - .02, z, cx1, cy1, z + 2.32, STEEL)   # side walls
        box(cx0, cy0, z + 2.3, cx1, cy1, z + 2.32, mat('liftCeil', '#3A3B3D', .4, metal=.6))
        box(cx0 + .25, cy0 + .25, z + 2.285, cx1 - .25, cy1 - .25, z + 2.3, LED_C)              # light panel
        box(cx0 + .02, cy0 + .35, z + .95, cx0 + .026, cy1 - .35, z + 2.1, MIRROR)               # mirror on the back wall
        tube([(cx0 + .07, cy0 + .3, z + .92), (cx0 + .07, cy1 - .3, z + .92)], .016, BRASS_B, 10)    # handrail
        for yy in (cy0 + .3, cy1 - .3): tube([(cx0 + .02, yy, z + .92), (cx0 + .07, yy, z + .92)], .012, BRASS_B, 8)
        box(cx1 - .25, cy1 - .021, z + 1.0, cx1 - .1, cy1 - .02, z + 1.45, GUNMETAL)               # car panel
    LIGHTS.append(('POINT', ((cx0 + cx1) / 2, (cy0 + cy1) / 2, z + 2.1), 22, .3, (1, .92, .82), 0))


# ---------------------------------------------------------------- stair (U, flights along x)
def stair(z0, lv_from, lv_to, top=False):
    xa, xb = STX, X(SW1) - IT / 2                 # flights run between these x
    yl0, yl1, yu0, yu1 = Y(SB2), Y(SB1), Y(SB1), Y(SB0)    # lower band (start), upper band (arrival)
    n = 10; run = (xb - xa) / n; rh = (FF - GF) / 22; zl = z0 + rh * 11
    for k in range(1, n + 1):                         # flight 1: lower band, climbs toward -x
        x1 = xb - run * (k - 1); x0_ = x1 - run; zt = z0 + rh * k
        box(x0_ - .02, yl0 + .03, zt - .03, x1 + .02, yl1 - .03, zt, rooms.WHTM, bevel=.004); box(x1 - .02, yl0 + .03, zt - rh, x1, yl1 - .03, zt - .03, rooms.VEIN)
        box(x1, yl0 + .08, zt - .042, x1 + .012, yl1 - .08, zt - .032, LED)          # step light under the nosing
    box(X(SW0), yl0, zl - .2, xa, yu1, zl - .02, CEIL); box(X(SW0), yl0, zl - .02, xa, yu1, zl, rooms.WHTM)     # landing
    for k in range(1, n + 1):                         # flight 2: upper band, climbs toward +x
        x0_ = xa + run * (k - 1); zt = zl + rh * k
        box(x0_ - .02, yu0 + .03, zt - .03, x0_ + run + .02, yu1 - .03, zt, rooms.WHTM, bevel=.004); box(x0_, yu0 + .03, zt - rh, x0_ + .02, yu1 - .03, zt - .03, rooms.VEIN)
        box(x0_ - .012, yu0 + .08, zt - .042, x0_, yu1 - .08, zt - .032, LED)
    # charcoal stringers + glass balustrade with a brass rail along the middle
    for (ya, za, zb, xs, xe) in ((yl0 + .6, z0, zl, xb, xa), (yu0 + .55, zl, z0 + rh * 22, xa, xb)):
        Lg = math.hypot(xe - xs, zb - za); ang = math.atan2(zb - za, xe - xs)
        with frame((xs + xe) / 2, ya, (za + zb) / 2 - .36, 0):
            import bmesh as _bm
            from mathutils import Matrix as _M
            bm = _bm.new(); _bm.ops.create_cube(bm, size=1); _bm.ops.scale(bm, vec=(Lg, .24, .18), verts=bm.verts)
            _bm.ops.rotate(bm, cent=(0, 0, 0), matrix=_M.Rotation(-ang, 3, 'Y'), verts=bm.verts); lib._emit(bm, EXT_D)
    LIGHTS.append(('AREA', (X(SW0) + .6, (Y(SB2) + Y(SB0)) / 2, zl + 2.3), 70, (1.0, 2.0), (1, .85, .68), 'DOWN'))
    ym = Y(SB1)
    for (xs, xe, za, zb) in ((xb, xa, z0, zl), (xa, xb, zl, z0 + rh * 22)):
        for dy in (-.006, .006):                                                       # 12 mm glass: two faces
            quad([(xs, ym + dy, za + .18), (xe, ym + dy, zb + .18), (xe, ym + dy, zb + .97), (xs, ym + dy, za + .97)], GLASS, uv='fit')
        tube([(xs, ym, za + .18), (xe, ym, zb + .18)], .012, BLACKM, segs=6)            # base shoe along the stringer line
        tube([(xs, ym, za + 1.0), (xe, ym, zb + 1.0)], .024, rooms.WALN, segs=10)
    ramp(xa, yl0, xb + .25, yl1, '-x', z0, zl, lv_from, None)
    ramp(X(SW0), yl0, xa, yu1, 'x', zl, zl, None, None)
    ramp(xa, yu0, xb + .25, yu1, 'x', zl, z0 + rh * 22, None, lv_to)


import rooms
rooms.bind(dict(globals(), BATH_FLOOR=None, BATH_WALL=None, _vanity=None))


# ---------------------------------------------------------------- slabs + facade
def slab_rects(z, rects, holes=(), top=None):
    for r in rects:
        pieces = [r]
        for h in holes:
            nr = []
            for (a0, b0, a1, b1) in pieces:
                hx0, hy0, hx1, hy1 = h
                if hx1 <= a0 or hx0 >= a1 or hy1 <= b0 or hy0 >= b1: nr.append((a0, b0, a1, b1)); continue
                if hy0 > b0: nr.append((a0, b0, a1, hy0))
                if hy1 < b1: nr.append((a0, hy1, a1, b1))
                if hx0 > a0: nr.append((a0, max(b0, hy0), hx0, min(b1, hy1)))
                if hx1 < a1: nr.append((hx1, max(b0, hy0), a1, min(b1, hy1)))
            pieces = nr
        for (a0, b0, a1, b1) in pieces:
            box(a0, b0, z - SLAB, a1, b1, z - .02, CEIL)
            if top: box(a0, b0, z - .02, a1, b1, z, top)


WELL = (X(SW0) - .03, R(SW0 - 8, SB0, SW1, SB2)[1], X(SW1) - IT / 2, R(SW0 - 8, SB0, SW1, SB2)[3])   # ends where the first tread starts (no gap)


def structure():
    with zone('gf'):
        box(*R(L, TOP, RT, 862)[:2], -.3, *R(L, TOP, RT, 862)[2:], GF - .02, mat('plinth', '#6F6B66', .9))
        box(*R(L, 862, RT, FR)[:2], -.3, *R(L, 862, RT, FR)[2:], GF - .02, mat('plinth', '#6F6B66', .9))
        box(*R(L, TOP, RT, 862)[:2], GF - .02, *R(L, TOP, RT, 862)[2:], GF, MARBLE)
        box(*R(L, 862, RT, FR)[:2], GF - .02, *R(L, 862, RT, FR)[2:], GF, MARBLE)
        stair(GF, LV_GF, LV_FF)
    with zone('ff'):
        slab_rects(FF, [R(L, TOP, 870, FR)], holes=[WELL])
        box(*R(282, TOP, 727, 543)[:2], FF - .02, *R(282, TOP, 727, 543)[2:], FF, OAKF)       # master
        box(*R(232, 865, 727, FR)[:2], FF - .02, *R(232, 865, 727, FR)[2:], FF, OAKF)         # bedroom 2
        box(*R(440, 543, RT, 865)[:2], FF - .02, *R(440, 543, RT, 865)[2:], FF, MARBLE)       # lounge
        for r in (R(L, TOP, 282, 543), R(L, 722, 440, 865), R(L, 865, 232, FR)):
            box(r[0], r[1], FF - .02, r[2], r[3], FF, MARBLE)
        BALC = mat('balconyTeak', '#B3A28E', .6, tex='oak_planks.jpg', tile=2.)
        for r in (R(727, TOP, 870, 543), R(727, 865, 870, FR)):                                # balconies
            box(r[0], r[1], FF - .02, r[2], r[3], FF, BALC)
        stair(FF, LV_FF, LV_SF)
    with zone('sf'):
        slab_rects(SF, [R(L, TOP, 875, FR)], holes=[WELL])
        box(*R(195, TOP, 607, 543)[:2], SF - .02, *R(195, TOP, 607, 543)[2:], SF, OAKF)        # bedroom 3
        box(*R(440, 543, 607, 865)[:2], SF - .02, *R(440, 543, 607, 865)[2:], SF, MARBLE)      # lobby
        box(*R(L, 865, 607, FR)[:2], SF - .02, *R(L, 865, 607, FR)[2:], SF, CARPET_D)          # theatre
        for r in (R(L, TOP, 195, 543), R(L, 722, 440, 865)):
            box(r[0], r[1], SF - .02, r[2], r[3], SF, MARBLE)
        box(*R(607, TOP, 875, FR)[:2], SF - .02, *R(607, TOP, 875, FR)[2:], SF, mat('terraceTile', '#FFFFFF', .7, tex='terrazzo_tiles', tile=1.6))
    with zone('ext'):
        slab_rects(ROOF, [R(L - 15, TOP - 15, 620, FR + 20)])
        box(*R(L - 15, TOP - 15, 620, FR + 20)[:2], ROOF, *R(L - 15, TOP - 15, 620, FR + 20)[2:], ROOF + .3, EXT_W)
        # teak soffit under the roof overhangs + the front canopy over the terrace (like the brochure render)
        x0, y0, x1, y1 = R(L - 15, TOP - 15, 620, FR + 20)
        for (a0, b0, a1, b1) in ((x0, y0, x1, Y(FR)), (x0, Y(TOP), x1, y1), (x0, y0, X(L), y1)):
            box(a0, b0, ROOF - SLAB - .03, a1, b1, ROOF - SLAB, TEAK)
        cx0, cy0, cx1, cy1 = R(607, 930, 885, FR + 20)
        box(cx0, cy0, ROOF - .05, cx1, cy1, ROOF + .3, EXT_W); box(cx0, cy0, ROOF - .08, cx1, cy1, ROOF - .05, TEAK)
        box(cx1 - .25, cy0, SF, cx1, cy0 + .25, ROOF - .05, EXT_W)                               # one slim white column
        for xx in np.arange(cx0 + .6, cx1 - .3, 1.0):
            downlight(xx, (cy0 + cy1) / 2, ROOF - .08 - CH + (ROOF - SF - CH) * 0 if False else ROOF - .08 - kit.CH + 0, 25) if False else None
        for xx in np.arange(cx0 + .6, cx1 - .3, 1.0):
            cyl(xx, (cy0 + cy1) / 2, ROOF - .086, ROOF - .08, .04, DOWN, 16)


def facade():
    g0, g1 = GF - .02, FF - SLAB
    with zone('gf'):
        ext_walls(g0, g1, [
            ('h', FR, L, RT, -1, [dict(a=235, b=290, s=1.05, h=2.3, kind='window', mull=1.0),
                                    dict(a=522, b=600, s=0, h=2.6, kind='open', mat=TEAK, face=1, lv=LV_GF, name='Front door'),
                                    dict(a=735, b=850, s=.45, h=2.6, kind='window', mull=1.1)]),
            ('h', TOP, L, RT, 1, []),
            ('v', L, TOP, FR, -1, [dict(a=235, b=330, s=.75, h=2.6, kind='window', mull=.8), dict(a=470, b=520, s=1.6, h=2.3, kind='window', mull=.8), dict(a=760, b=830, s=1.2, h=2.3, kind='window', mull=.8),
                                   dict(a=PY(6.45), b=PY(5.85), s=1.6, h=2.3, kind='window', mull=.8), dict(a=PY(4.0), b=PY(3.4), s=1.6, h=2.3, kind='window', mull=.8)]),        # one window each for the store and the utility room
            ('v', RT, TOP, FR, 1, [dict(a=230, b=470, s=.45, h=2.6, kind='window', mull=1.1),
                                    dict(a=600, b=830, s=0, h=2.6, kind='slide', lv=LV_GF, name='Deck door'),
                                    dict(a=915, b=1100, s=.45, h=2.6, kind='window', mull=1.1)])])
        Wv(712, 862, FR, GF, g1, WT, ops=[dict(a=1136, b=884, h=2.7, kind='gap', lv=LV_GF)])              # entrance | drawing hall
        Wh(862, 712, RT, GF, g1, WT)                                                                     # drawing hall | dining
    f0, f1 = FF - .02, SF - SLAB
    with zone('ff'):
        ext_walls(f0, f1, [
            ('h', FR, L, 727, -1, []),
            ('h', TOP, L, 727, 1, []),
            ('v', L, TOP, FR, -1, [dict(a=430, b=490, s=1.6, h=2.3, kind='window', mull=.8), dict(a=1050, b=1110, s=1.6, h=2.3, kind='window', mull=.8)]),
            ('v', 727, TOP, 543, 1, [dict(a=PY(MYH - 2.55), b=PY(MYH - 4.75), s=0, h=2.39, kind='slide', lv=LV_FF, flip=True, name='Master balcony door')]),
            ('v', 727, 865, FR, 1, [dict(a=1000, b=PY(3.25), s=0, h=2.6, kind='slide', lv=LV_FF, name='Bedroom 2 balcony door'), dict(a=880, b=980, s=.6, h=2.6, kind='window', mull=1.0)]),
            ('v', RT, 543, 865, 1, [dict(a=590, b=820, s=.45, h=2.6, kind='window', mull=1.1)]),
            ('h', 543, 727, RT, 1, []), ('h', 865, 727, RT, -1, [])])
    s0, s1 = SF - .02, ROOF - SLAB
    with zone('sf'):
        ext_walls(s0, s1, [
            ('h', FR, L, 607, -1, []),
            ('h', TOP, L, 607, 1, [dict(a=545, b=588, s=.3, h=2.6, kind='window', mull=1.)]),
            ('v', L, TOP, FR, -1, [dict(a=430, b=490, s=1.6, h=2.3, kind='window', mull=.8)]),
            ('v', 607, TOP, FR, 1, [dict(a=PY(15.62), b=480, s=0, h=2.6, kind='slide', lv=LV_SF, name='Bedroom 3 terrace door'), dict(a=560, b=760, s=0, h=2.6, kind='slide', lv=LV_SF, name='Terrace door')])])
    with zone('ext'):
        # slab bands (charcoal) around the floor edges
        for z, (x0, y0, x1, y1) in ((FF, R(L, TOP, 870, FR)), (SF, R(L, TOP, 875, FR))):
            for (a0, b0, a1, b1) in ((x0 - .05, y0 - .05, x1 + .05, y0), (x0 - .05, y1, x1 + .05, y1 + .05), (x0 - .05, y0, x0, y1), (x1, y0, x1 + .05, y1)):
                box(a0, b0, z - .28, a1, b1, z + .02, EXT_D)
        # plinth in stone
        for r in (R(L, TOP, RT, FR),):
            box(r[0] - .04, r[1] - .04, -.05, r[2] + .04, r[3] + .04, GF - .03, GRANITE)
        # FRONT: the jaali box (charcoal frame, grey screen) wrapping bedroom 2 + its balcony on the first floor
        jx0, jy0, jx1, _ = R(232, FR, 875, FR)
        fy = Y(FR) - .45
        box(jx0, fy, FF - .3, jx0 + .25, Y(FR) + .02, SF + .1, EXT_D); box(jx1 - .25, fy, FF - .3, jx1, Y(FR) + .25, SF + .1, EXT_D); box(jx1 - .25, Y(865) - .25, FF - .3, jx1, Y(865), SF + .1, EXT_D); box(jx1 - .25, Y(FR) + .25, SF - .15, jx1, Y(865) - .25, SF + .1, EXT_D); box(jx1 - .25, Y(FR) + .25, FF - .3, jx1, Y(865) - .25, FF - .02, EXT_D)   # side: open above the glass rail, for daylight
        box(jx0, fy, SF - .15, jx1, Y(FR) + .02, SF + .1, EXT_D); box(jx0, fy, FF - .3, jx1, Y(FR) + .02, FF - .02, EXT_D)
        for k in range(5): box(jx0 + .25, fy + .02 + k * .022, FF, jx1 - .25, fy + .022 + k * .022, SF - .15, JAALI)        # the screen is 9 cm deep: light and shade inside every opening
        box(jx0 + .12, fy + .05, FF - .312, jx1 - .12, fy + .07, FF - .3, LED); box(jx0 + .3, Y(FR) - .2, SF - .165, jx1 - .3, Y(FR) - .18, SF - .15, LED)        # warm lines under the box and behind the screen
        box(jx0 + .25, fy + .06, FF - .02, jx1 - .25, Y(FR), FF, mat('balconyTeak', '#B3A28E', .6, tex='oak_planks.jpg', tile=2.))
        # balcony glass rails (north side)
        for (py0, py1) in ((TOP, 543), (865, FR)):
            xx = X(870) - .05; a, b = Y(py1), Y(py0)
            box(xx - .006, a, FF, xx + .006, b, FF + 1.05, GLASS); tube([(xx, a, FF + 1.06), (xx, b, FF + 1.06)], .02, BLACKM)
        ny = Y(TOP) - .05                                                    # master balcony's open north end
        box(X(727), ny - .006, FF, X(870) - .05, ny + .006, FF + 1.05, GLASS)
        tube([(X(727), ny, FF + 1.06), (X(870) - .05, ny, FF + 1.06)], .02, BLACKM)
        box(X(870) - .07, ny - .02, FF, X(870) - .03, ny + .02, FF + 1.06, BLACKM)
        # terrace parapet + glass rail
        tx0, ty0, tx1, ty1 = R(607, TOP, 875, FR)
        for (a0, b0, a1, b1) in ((tx1 - .2, ty0, tx1, ty1), (X(607), ty1 - .2, tx1, ty1), (X(607), ty0, tx1, ty0 + .2)):
            box(a0, b0, SF - .02, a1, b1, SF + .3, EXT_W)
        for (a0, b0, a1, b1) in ((tx1 - .11, ty0 + .2, tx1 - .09, ty1 - .2), (X(607), ty1 - .11, tx1 - .2, ty1 - .09), (X(607), ty0 + .09, tx1 - .2, ty0 + .11)):
            box(a0, b0, SF + .3, a1, b1, SF + 1.1, GLASS)
        tube([(X(607), ty0 + .1, SF + 1.12), (tx1 - .1, ty0 + .1, SF + 1.12), (tx1 - .1, ty1 - .1, SF + 1.12), (X(607), ty1 - .1, SF + 1.12)], .02, BLACKM)
        # ground-floor front: grey vertical fluting beside the door, stone cladding at the door, teak door surround
        fx = Y(FR) - WT / 2 - .02
        box(X(L) + .02, fx - .006, GF, X(232), fx + .002, FF - .3, EXT_D)
        for xx in np.arange(X(L) + .04, X(232) - .05, .085): box(xx, fx - .06, GF, xx + .045, fx - .006, FF - .3, TEAK, bevel=.003)        # teak battens
        top = FF - .3                                                        # travertine over the ground-floor front, cut round the openings
        for a, b, s0, s1 in ((X(236), X(292), GF, GF + 1.0), (X(292), X(452), GF, GF + 1.0), (X(236), X(452), GF + 2.36, top), (X(452), X(522) - .11, GF, top), (X(600) + .11, X(732), GF, top),
                             (X(732), X(853), GF, GF + .42), (X(732), X(853), GF + 2.66, top), (X(853), X(RT) + WT / 2 + .03, GF, top), (X(522) - .11, X(600) + .11, GF + 2.72, top)): box(a, fx - .03, s0, b, fx + .01, s1, STONE)
        da, db = X(522) - .06, X(600) + .06                                  # one front door: a slim dark frame set into the stone
        box(da - .05, fx - .05, GF, da, fx + .01, GF + 2.66, EXT_D); box(db, fx - .05, GF, db + .05, fx + .01, GF + 2.66, EXT_D); box(da - .05, fx - .05, GF + 2.66, db + .05, fx + .01, GF + 2.72, EXT_D)
        # windows closed off inside keep the rhythm of the facade
        with frame(0, Y(FR) - WT / 2, GF, 0): rooms.blind_window(X(290) + .02, X(450), 1.05, 2.3)
        with frame(0, Y(TOP) + WT / 2, GF, 180): rooms.blind_window(-X(440), -X(290), .75, 2.6, 1.1); rooms.blind_window(-X(800), -X(575), .3, 2.75, 1.1)
        with frame(0, Y(TOP) + WT / 2, FF, 180): rooms.blind_window(-X(600), -X(380), .6, 2.6, 1.1)
        with frame(0, Y(TOP) + WT / 2, SF, 180): rooms.blind_window(-X(500), -X(340), .75, 2.6, 1.1)
        with frame(0, Y(FR) - WT / 2, SF, 0): rooms.blind_window(X(180), X(290), .9, 2.4); rooms.blind_window(X(400), X(510), .9, 2.4)
        with frame(X(727) + WT / 2, 0, FF, 90): rooms.blind_window(Y(345), Y(240), .6, 2.6)
        # shadow joints divide the plain render into panels (kept clear of every window)
        JT = mat('shadowJoint', '#A79F92', .9); xl, yf, yr = X(L) - WT / 2, Y(FR) - WT / 2, Y(TOP) + WT / 2
        for py, zs in ((360, (GF, FF, SF)), (640, (GF, FF, SF)), (900, (GF, FF, SF))):
            for z0 in zs: box(xl - .0015, Y(py) - .005, z0 + .03, xl + .001, Y(py) + .005, z0 + 3., JT)
        box(X(345) - .005, yf - .0015, SF + .03, X(345) + .005, yf + .001, ROOF - .23, JT); box(X(555) - .005, yf - .0015, SF + .03, X(555) + .005, yf + .001, ROOF - .23, JT)
        for px, z0 in ((510, GF), (240, GF), (320, FF), (660, FF), (250, SF), (522, SF)): box(X(px) - .005, yr - .001, z0 + .03, X(px) + .005, yr + .0015, z0 + 3., JT)
        # entrance steps (3 risers) + landing in granite, a planter either side
        sx0, sy0, sx1, sy1 = R(490, 1165, 665, 1290)
        box(sx0, sy1 - .3, -.05, sx1, Y(FR), GF, GRANITE, bevel=.005)
        box(sx0, sy1 - .6, -.05, sx1, sy1 - .3, .3, GRANITE, bevel=.005); box(sx0, sy1 - .9, -.05, sx1, sy1 - .6, .15, GRANITE, bevel=.005)
        for yy, zz in ((sy1 - .3, GF), (sy1 - .6, .3), (sy1 - .9, .15)): box(sx0 + .06, yy - .004, zz - .05, sx1 - .06, yy + .004, zz - .038, LED)        # light line under each nosing
        ramp(sx0 + .1, sy1 - .95, sx1 - .1, sy1 - .3, 'y', 0., GF, LV_G, LV_GF)
        walk(LV_GF, sx0 + .1, sy1 - .3, sx1 - .1, Y(FR) + .1)
        # carport: flat roof with a teak soffit on slim black columns, at the north-east corner
        cx0, cy0, cx1, cy1 = R(757, 875, 1140, 1240)
        box(X(870), cy0, FF - .3, cx1, cy1, FF - .02, EXT_W); box(X(870), cy0, FF - .33, cx1, cy1, FF - .3, TEAK)
        for (xx, yy) in ((cx1 - .15, cy0 + .15), (cx1 - .15, cy1 - .15)):
            box(xx - .05, yy - .05, 0, xx + .05, yy + .05, FF - .33, BLACKM)
            blockrect(LV_G, xx - .1, yy - .1, xx + .1, yy + .1)
        for xx in np.arange(X(890), cx1 - .3, .9):
            cyl(xx, (cy0 + cy1) / 2, FF - .336, FF - .33, .04, DOWN, 16)


# ---------------------------------------------------------------- bathrooms (door on the +y wall, exterior wall at x0)
BATH_FLOOR = mat('bathFloor', '#D8D3CB', .35, tex='granite_tile', tile=.6, gloss=.12)
BATH_WALL = mat('bathMarble', '#FFFFFF', .15, tex='marble_01', tile=1.6, gloss=.25)
VANITY_W = mat('vanityWalnut', '#FFFFFF', .4, tex='walnut_veneer', tile=1.2)


def _vanity(name, lv, z, length):
    """Wall-hung walnut vanity in local space (wall at y = 0, room toward -y): stone top, vessel basin, wall spout,
    backlit mirror, soap set and towels."""
    L2 = length / 2
    with item(f'{name} vanity', 'fixture', lv) as rec:
        rec['wallmount'] = True
        box(-L2, -.5, z + .32, L2, 0, z + .84, VANITY_W, bevel=.004)
        box(-L2 - .01, -.52, z + .84, L2 + .01, 0, z + .88, QUARTZ, bevel=.003)
        box(-L2 + .04, -.48, z + .3, L2 - .04, -.02, z + .32, LED)
    bx_ = -L2 + .25                                                                  # basin to one side ...
    with item(f'{name} basin', 'decor'): vessel_basin(bx_, -.27, z + .88, w=.42, d=.33)
    with item(f'{name} spout', 'hang', lv): wall_spout(bx_, 0, z + 1.15)
    with item(f'{name} mirror', 'hang', lv): backlit_mirror(None, -L2 + .04, L2 - .04, z + 1.3, z + 2.15, 0)
    sx_ = L2 - .08                                                                   # ... a slim pump bottle and a tumbler on the other, clear of the basin
    with item(f'{name} soap', 'decor'):
        lathe(sx_, -.14, z + .88, [(.028, 0), (.03, .01), (.03, .13), (.015, .145), (.011, .16)], AMBER, 20)
        tube([(sx_, -.14, z + 1.04), (sx_, -.14, z + 1.07), (sx_, -.18, z + 1.07)], .005, BRASS_B, 6)
        lathe(sx_, -.32, z + .88, [(.03, 0), (.033, .1), (.0, .1)], GLASSW, 20)
        for dx in (-.008, .01): tube([(sx_ + dx, -.32, z + .9), (sx_ + dx * 2, -.31, z + 1.06)], .004, CERAMIC_M, 6)


def bathroom(name, rx0, ry0, rx1, ry1, z, lv, door=0.):
    """A real bathroom in the rectangle: tiled floor, marble shower walls, walk-in shower (glass screen, rain head,
    linear drain), wall-hung WC with flush plate and paper holder, wall-hung vanity, towel rail, lights."""
    zc = z + CH; W_, D_ = rx1 - rx0, ry1 - ry0
    box(rx0, ry0, z - .004, rx1, ry1, z + .004, BATH_FLOOR)
    flat_ceiling(rx0, ry0, rx1, ry1, z, downs=[((rx0 + rx1) / 2, (ry0 + ry1) / 2)])
    walk(lv, rx0 + .1, ry0 + .1, rx1 - .1, ry1 - .1)
    if D_ >= 2.3:          # deep: shower across the far end, WC on the outer wall, vanity on the partition
        sy = ry0 + 1.0
        for (a0, b0, a1, b1) in ((rx0, ry0, rx1, ry0 + .012), (rx0, ry0, rx0 + .012, sy), (rx1 - .012, ry0, rx1, sy)):
            box(a0, b0, z, a1, b1, zc, BATH_WALL)
        with item(f'{name} shower screen', 'fixture', lv):
            box(rx0, sy - .01, z, rx0 + W_ * .58, sy + .01, z + 2.05, GLASS)
            box(rx0, sy - .015, z + 2.04, rx0 + W_ * .58, sy + .015, z + 2.07, BRASS_B)
            tube([(rx0 + W_ * .58, sy, z + 2.05), (rx0 + W_ * .58, sy, zc)], .008, BRASS_B, 6)
        with item(f'{name} shower', 'hang', lv): rain_shower((rx0 + rx1) / 2 + .1, ry0 + .5, zc, wall_x=rx0 + .012)
        linear_drain(rx0 + .15, rx1 - .15, ry0 + .15, z + .004)
        wc_y = sy + .5
        vlen = max(.7, min(.95, (ry1 - .62) - (sy + .08)))
        vy = sy + .08 + vlen / 2
        with frame(rx1, vy, 0, -90): _vanity(name, lv, z, vlen)
        blockrect(lv, rx1 - .55, vy - vlen / 2, rx1, vy + vlen / 2)
        ladder_y = ry1 - .45
    else:                  # shallow and wide: shower at the far x end, WC on the outer wall, vanity on the near wall
        sx = rx1 - 1.0
        for (a0, b0, a1, b1) in ((rx1 - .012, ry0, rx1, ry1), (sx, ry0, rx1, ry0 + .012), (max(sx, door), ry1 - .012, rx1, ry1)):
            box(a0, b0, z, a1, b1, zc, BATH_WALL)
        with item(f'{name} shower screen', 'fixture', lv):
            box(sx - .01, ry0, z, sx + .01, ry0 + D_ * .6, z + 2.05, GLASS)
            box(sx - .015, ry0, z + 2.04, sx + .015, ry0 + D_ * .6, z + 2.07, BRASS_B)
        with item(f'{name} shower', 'hang', lv): rain_shower(rx1 - .5, (ry0 + ry1) / 2, zc)
        linear_drain(sx + .15, rx1 - .15, ry1 - .2, z + .004)
        wc_y = (ry0 + ry1) / 2 - .1
        vx0, vx1 = rx0 + .72, sx - .06
        vlen = max(.7, min(.95, vx1 - vx0))
        with frame((vx0 + vx1) / 2, ry0, 0, 180): _vanity(name, lv, z, vlen)
        blockrect(lv, (vx0 + vx1) / 2 - vlen / 2, ry0, (vx0 + vx1) / 2 + vlen / 2, ry0 + .55)
        ladder_y = None
    with frame(rx0, wc_y, z + .07, 90):                                              # rim at 0.48 m (comfort height)
        with item(f'{name} wc', 'fixture', lv) as rec:
            rec['wallmount'] = True; wc_wallhung(0, 0, 0)
    blockrect(lv, rx0, wc_y - .22, rx0 + .62, wc_y + .22)
    with frame(rx0, wc_y - .4, z, 90):
        with item(f'{name} paper holder', 'hang', lv):
            tube([(0, 0, .7), (0, -.08, .7), (.14, -.08, .7)], .006, BRASS_B, 6)
            lathe(.07, -.08, .645, [(.055, 0), (.055, .11), (.0, .11)], PAPER, 18)
    if ladder_y is not None:
        with frame(rx0, ladder_y, z, 90):
            with item(f'{name} towel rail', 'hang', lv): towel_ladder(0, 0, 0, w=.45, h=1.4)
    with item(f'{name} bath mat', 'rug', lv):
        mx = (rx0 + rx1) / 2 if D_ >= 2.3 else rx1 - .5
        my = ry0 + 1.3 if D_ >= 2.3 else ry1 - .35
        rbox(mx - .35, my - .2, z + .004, mx + .35, my + .2, z + .014, TERRY_S, .006)
    point((rx0 + rx1) / 2, (ry0 + ry1) / 2, zc - .3, 14)
    probe(name.replace(' ', '_'), lv, rx0, ry0, z, rx1, ry1, zc)


def headboard_wall(hx, hy, wx0, wx1, z, sill, half, h=2.7, m=None):
    """Fluted panels on the wall y = hy (room toward -y) around a window from wx0 to wx1: full height beside the
    window, a low panel under the sill behind the bed, brass reveals at every edge. Nothing covers the glass."""
    m = m or FLUTED
    for (a, b) in ((hx - half, wx0 - .02), (wx1 + .02, hx + half)):
        box(a, hy - .05, z, b, hy, z + h, m)
        for e in (a, b): box(e - .006, hy - .058, z, e + .006, hy - .05, z + h, BRASS)
    box(wx0 - .02, hy - .05, z, wx1 + .02, hy, z + sill - .03, m)
    box(wx0 - .02, hy - .058, z + sill - .04, wx1 + .02, hy - .05, z + sill - .03, BRASS)


# ---------------------------------------------------------------- GROUND FLOOR
import rooms_up
import alts          # noqa: F401  (furniture choices: fills lib.ALTS before the rooms are built)
rooms_up.bind(globals())
ground_floor = rooms.ground_floor


# ---------------------------------------------------------------- FIRST FLOOR
def first_floor():
    z = FF; H = SF - SLAB; zc = z + CH
    with zone('ff'):
        Wh(543, L, 727, z, H, ops=[dict(a=528, b=605, h=2.2, kind='open', face=-1, lv=LV_FF, name='Master bedroom door')])           # master | lounge/stair
        Wv(282, TOP, 543, z, H, ops=[dict(a=310, b=382, h=2.2, kind='open', face=-1, hinge='b', mat=rooms.OAKL, lv=LV_FF, name='Dressing room door')])                    # WIC/toilet | master
        Wh(397, L, 282, z, H, ops=[dict(a=142, b=212, h=2.2, kind='open', face=1, hinge='a', lv=LV_FF, name='Master bathroom door')])                      # WIC | toilet
        Wh(SB2, L, SW1 + 8, z, H)                                                                        # stair | WIC2/lift
        Wv(300, SB2, 865, z, H)                                                                          # WIC2 | lift
        Wv(SW1 + 8, SB2, 865, z, H, m=LACQ_G, ops=[dict(a=742, b=845, h=LIFT_H, kind='gap')])             # lift front, door opening
        Wh(865, L, 727, z, H, ops=[dict(a=524, b=600, h=2.2, kind='open', face=-1, hinge='b', lv=LV_FF, name='Bedroom 2 door'), dict(a=634, b=708, h=2.2, kind='open', leaves=2, face=1, lv=LV_FF, name='Pooja room door')])   # lounge | bed 2 / pooja
        Wv(232, 865, FR, z, H, ops=[dict(a=871, b=942, h=2.2, kind='open', face=1, hinge='b', lv=LV_FF, name='Bedroom 2 dressing door')])                             # bed 2 | WIC passage/toilet
        Wh(947, L, 232, z, H, ops=[dict(a=142, b=212, h=2.2, kind='open', face=-1, hinge='a', lv=LV_FF, name='Bedroom 2 bathroom door')])
        Wv(607, 865, 997, z, H, m=PAINT_W)                                                               # pooja | bed 2
        Wh(997, 607, 727, z, H, m=PAINT_W)
        lift_door(z, SW1 + 8); rooms.lift_panels(z, SW1 + 8); rooms.stair_walls(z)
        # ---- family lounge: L sofa, mural on the west partition (stair side), arc lamp, TV unit
        x0, y0, x1, y1 = R(440, 543, RT, 865)
        false_ceiling(x0, y0 + IT / 2, x1 - WT / 2, y1 - IT / 2, z, downs=[(X(480), Y(580)), (X(700), Y(580)), (X(830), Y(580)), (X(480), Y(830)), (X(700), Y(830)), (X(830), Y(830))])
        XL = lambda px: X(RT) - (RT - px) * SX; YL = lambda py: Y(865) + (865 - py) * SY
        def _lounge_sofas(b):                            # 2.4 m sofa on the east wall + 1.9 m sofa along the south side
            with frame(XL(830) - .17, YL(650), z, 90): b(2.4, (BOUCLE2, PILLOW_B), LV_FF)
            with frame(XL(745) - .68, YL(578) - .15, z, 180): b(1.9, (PILLOW_C,), LV_FF)
        def _camel(w, pil, lv): sofa(w, m=mat('sofaCamel', '#B88B5A', .9, tex='velvet.jpg', tile=.6)); sofa_pillows(w, pil)
        lib.choices('lounge_sofa', 'Family lounge', _lounge_sofas, _camel)
        with frame(XL(830) - .17, YL(650), z, 90): seat('Family lounge', LV_FF, 0, .1, .48)
        blk_px(LV_FF, 790, 548, RT, 740); blk_px(LV_FF, 645, 548, RT, 612)
        with frame(XL(732), YL(665) - .26, z, 0): coffee_table(r=.48)
        prop('ceramic_vase_03', XL(722), YL(655) - .26, z + .38, h=.25, label='lounge vase')
        with item('lounge books', 'decor'): book_stack(XL(745), YL(675) - .26, z + .38, n=3, seed=41)
        prop('chess_set', XL(732), YL(690) + .02, z + .38, w=.28, label='lounge chess') if False else None
        blk_px(LV_FF, 690, 654, 775, 715)
        prop('modern_arm_chair_01', XL(622), YL(660), z, h=.82, rot=90, kind='furn', lv=LV_FF, label='lounge armchair', max_faces=9000)
        blk_px(LV_FF, 585, 615, 660, 705)
        rug(XL(600), YL(760), XL(800), YL(600), RUG_LOUNGE, z)
        mx = XL(612) 
        picture('y', Y(865) + IT / 2 + .004, X(610), XL(725), z + .1, z + 2.85, MURAL, facing=1) if False else None
        # mural: the long lounge wall that the sofa faces is the stair side (x = 440); paint it as a silk mural panel
        picture('x', X(440) + .004, Y(722), Y(548), z + .5, z + 2.7, MURAL, facing=1) if False else None
        with item('lounge console', 'furn', LV_FF):
            box(XL(725), Y(865) + WT / 2 + .01, z, X(RT) - WT / 2, Y(815), z + .55, WALNUT, bevel=.006)
        prop('ceramic_vase_04', XL(745), (Y(862) + Y(815)) / 2 - .03, z + .55, h=.3, label='console vase')
        with item('console books', 'decor'): book_stack(XL(845), (Y(862) + Y(815)) / 2 - .03, z + .55, n=3, seed=43)
        prop('bronze_whale_statue', XL(820), (Y(862) + Y(815)) / 2 + .05, z + .55, w=.25, label='console sculpture')
        with frame(XL(793), Y(815) + .05, z, 0):
            pass
        twy = Y(865) + WT / 2 + .01                                     # wall face behind the console
        with item('lounge tv', 'hang', LV_FF):
            box(XL(800) - .2, twy, z + 1.35, XL(800) + .2, twy + .04, z + 1.7, BLACKM)            # wall mount
            box(XL(800) - .85, twy + .04, z + 1.05, XL(800) + .85, twy + .085, z + 2.0, TV_BLACK, bevel=.006)
        # arc floor lamp
        with frame(XL(800), YL(770), z, 0):
            cyl(0, 0, 0, .04, .2, MARBLE_V, 28)
            tube([(0, 0, .04), (0, 0, 1.4), (-.3, .2, 2.0), (-.65, .55, 2.08), (-.85, .8, 1.9)], .014, BRASS, segs=8)
            lathe(-.85, .8, 1.62, [(.25, 0), (.24, .02), (.15, .2), (.03, .28)], BRASS, 32)
            cyl(-.85, .8, 1.62, 1.625, .23, LAMP, 32)
        LIGHTS.append(('POINT', (XL(800) - .85, YL(770) + .8, z + 1.55), 30, .15, (1, .8, .58), 0))
        blk_px(LV_FF, 785, 760, 815, 790)
        blk_px(LV_FF, 600, 550, 650, 600); blk_px(LV_FF, 445, 815, 495, 862)
        walk(LV_FF, X(440), Y(865) + IT / 2, X(RT) - WT / 2, Y(543) - IT / 2) 
        walk_px(LV_FF, SW1 - 5, SB0 + 3, 445, SB1)
        walk_px(LV_FF, SW1 - 5, SB1, 445, SB2 - 3)
        probe('lounge', LV_FF, x0, y0, z, x1, y1, z + CH)
        # mural on the lift/WIC wall facing the lounge? -> use the solid wall west of the pooja (lounge's south wall run)
        picture('y', Y(865) + IT / 2 + .004, X(440), 8.8, z + .3, z + 2.8, MURAL, facing=1)
        def _reading(b):                                 # reading corner: two chairs angled toward the side table
            with frame(X(440) + 3.9, y1 - .75, z, -20): b(LV_FF)
            with frame(X(440) + 5.3, y1 - .75, z, 20): b(LV_FF)
        lib.choices('lounge_chairs', 'Family lounge', _reading, rooms.black_frame_chair)
        with frame(X(440) + 4.6, y1 - .6, z): rooms.round_side_table(LV_FF)
        with frame(0, y1 - IT / 2, z, 0): rooms.photo(X(440) + 4.1, X(440) + 5.1, 1.1, 2.3, 'f_art_birds', rooms.INK, 'lounge birds print')
        # ---- master bedroom: headboard on the rear wall, sofa by the balcony, vanity, wardrobe/TV wall
        x0, y0, x1, y1 = R(282, TOP, 727, 543)
        rooms_up.master(z)
        with frame((X(282) + .1 + X(524)) / 2, Y(543) + IT / 2 + .62, z, 0): wardrobe(X(524) - X(282) - .12, h=2.7, m=rooms.OAKL)
        blk_px(LV_FF, 290, 490, 528, 540)
        VF = Y(543) + IT / 2 + .015; VX = X(690)
        with frame(VX - .42, VF, z, 180):                   # vanity against the wall: walnut top on brass legs, round mirror, stool
            with item('vanity', 'table', LV_FF):
                box(-.5, -.45, .72, .5, 0, .76, WALNUT, bevel=.004); box(-.48, -.45, .62, .48, -.43, .72, WALNUT)
                for sx in (-.46, .46):
                    for sy in (-.42, -.04): cyl(sx, sy, 0, .72, .012, BRASS_B, 8)
            with item('vanity mirror', 'hang'):
                lib._frame.append(lib._frame[-1] @ Matrix.Translation((0, .012, 1.42)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
                cyl(0, 0, 0, .012, .38, BRASS_B, 48); cyl(0, 0, .012, .016, .36, MIRROR, 48)
                lib._frame.pop()
            prop('Ottoman_01', 0, -.62, 0, h=.45, kind='under', label='vanity stool', max_faces=6000)
            with item('vanity tray', 'decor'):
                rbox(-.3, -.32, .76, .02, -.12, .768, BRASS_B, .004, 1); candle(-.22, -.22, .768, h=.08)
                bottle(-.1, -.22, .768, 'cognac', BOTTLE['smoke'], LABEL[4], BRASS_B)
        blockrect(LV_FF, VX - .95, VF, VX + .1, VF + 1.0)
        prop('potted_plant_04', VX - .42 + .3, VF + .25, z + .76, h=.2, label='vanity plant')
        walk(LV_FF, x0 + IT / 2, y0 + WT / 2, x1 - WT / 2, y1 - IT / 2)
        walk_px(LV_FF, 105, 195, 282, 395)
        with frame(X(L) + WT / 2 + .62, Y(290), z, -90): wardrobe(1.8, h=2.7)
        flat_ceiling(X(L) + WT / 2, Y(397), X(282), Y(TOP) - WT / 2, z, downs=[(X(190), Y(290))])
        bathroom('master bath', X(L) + WT / 2, Y(543) + IT / 2, X(282) - IT / 2, Y(397) - IT / 2, z, LV_FF, door=X(212) + .07)
        probe('master', LV_FF, x0, y0, z, x1, y1, z + CH)
        # master balcony (north)
        bx0, by0, bx1, by1 = R(727, TOP, 870, 543)
        walk(LV_FF, bx0 + .1, by0 + .05, bx1 - .1, by1 - .05)
        with frame(X(800), Y(300), z, 0): balcony_set(tea=True); seat('Master balcony', LV_FF, 0, .55, .48, face=(1, 0))
        blk_px(LV_FF, 760, 250, 845, 355)
        plant('shrub_sorrel_01', X(800), Y(500), z, .75, pot=POT_D, pr=.24)
        blk_px(LV_FF, 770, 470, 835, 530)
        # ---- bedroom 2 (front): bed on the lounge wall, chairs by the window, wardrobe
        x0, y0, x1, y1 = R(232, 865, 607, FR)
        false_ceiling(x0 + IT / 2, y0 + WT / 2, X(727) - WT / 2, y1 - IT / 2, z, downs=[(X(300), Y(1100)), (X(680), Y(1100)), (X(300), Y(920))])
        hx = X(400); hy = Y(865) - IT / 2
        box(hx - 1.6, hy - .05, z, hx + 1.6, hy, z + 1.25, WALNUT_V); box(hx - 1.6, hy - .052, z + 1.25, hx + 1.6, hy, z + 1.27, BRASS)
        picture('y', hy - .055, hx - .55, hx + .55, z + 1.5, z + 2.3, ARTS[0], facing=-1)
        with frame(hx, hy - .05, z, 180):
            def _bed2(lv): bed(w=1.8, L=2.1, quilt=mat('quiltGrey', '#D8D4CE', 1., tex='weave.jpg', tile=.4), throw=SAGE)
            lib.choices('bed2_bed', 'Bedroom 2', lambda b: b(LV_FF), _bed2)
            def _ns2(b):
                for s in (-1, 1):
                    with frame(s * 1.31, .32, 0, 0): b(LV_FF)
            def _walnut_ns(lv): nightstand(lamp=False)
            lib.choices('bed2_ns', 'Bedroom 2', _ns2, _walnut_ns)
        for dx in (-1.31, 1.31):
            lathe(hx + dx, hy - .3, z + 1.35, [(.0, 0), (.07, .02), (.05, .28), (.01, .3)], BLACK, 20)
            tube([(hx + dx, hy - .3, z + 1.65), (hx + dx, hy - .3, zc)], .003, BLACKM, segs=4)
            sphere(hx + dx, hy - .3, z + 1.36, .035, LAMP)
            LIGHTS.append(('POINT', (hx + dx, hy - .3, z + 1.3), 8, .04, (1, .8, .6), 0))
        rug(hx - 1.3, hy - 2.8, hx + 1.3, hy - .9, RUG_CLOUD, z)
        blk(LV_FF, hx - 1.1, hy - 2.3, hx + 1.1, hy); blk(LV_FF, hx - 1.6, hy - .6, hx + 1.6, hy)
        with frame(X(232) + 2.21, Y(FR) + WT / 2 + .62, z, 0): wardrobe(4.1, h=2.7)
        blk(LV_FF, X(232), Y(FR), X(232) + 4.3, Y(FR) + .74)
        for cx_, r_ in ((MX(8.47), 200),):
            prop('modern_arm_chair_01', cx_, Y(1125) + .17, z, h=.8, rot=r_, kind='furn', lv=LV_FF, label=f'bed2 chair {cx_}', max_faces=9000)
        prop('side_table_01', MX(8.47) + .85, Y(1125) + .1, z, h=.5, kind='furn', lv=LV_FF, label='bed2 side table')
        with item('bed2 table books', 'decor'): book_stack(MX(8.47) + .85, Y(1125) + .1, z + .5, n=2, seed=61)
        with frame(MX(8.47), Y(1125) + .17, z, 0): seat('Bedroom 2', LV_FF, 0, .05, .44)
        blk_px(LV_FF, 600, 1095, 720, FR)
        walk(LV_FF, x0 + IT / 2, Y(FR) + WT / 2, X(727) - WT / 2, Y(997) - IT / 2)
        walk(LV_FF, x0 + IT / 2, Y(FR) + WT / 2, X(607), Y(865) - IT / 2)
        walk_px(LV_FF, 105, 870, 232, 945)
        with frame(X(L) + WT / 2 + .62, Y(905) - .02, z, -90): wardrobe(.96, h=2.6, m=LACQ)
        bathroom('bed2 bath', X(L) + WT / 2, Y(FR) + WT / 2, X(232) - IT / 2, Y(947) - IT / 2, z, LV_FF)
        probe('bed2', LV_FF, x0, y0, z, X(727), y1, z + CH)
        bx0, by0, bx1, by1 = R(727, 865, 870, FR)
        walk(LV_FF, bx0 + .1, by0 + .1, bx1 - .1, by1 - .1)
        # swing on the far wall, facing two chairs at the screen end; the middle and the door side stay open
        sx, sy, cy_ = 15.2, by1 - IT / 2 - .85, by0 + .55
        with frame(sx, sy, z, 0): alts.porch_swing(CH, LV_FF)
        blockrect(LV_FF, sx - .85, sy - .38, sx + .85, by1)
        for k, (dx, rz) in enumerate(((-.68, 170), (.68, 190))):
            with frame(sx + dx, cy_, z, rz): rooms.film.black_frame_chair(LV_FF)
            blockrect(LV_FF, sx + dx - .4, cy_ - .05, sx + dx + .4, cy_ + .72)
        with frame(sx, cy_ + .3, z, 0):
            with piece('balcony side table', 'table', LV_FF): lathe(0, 0, 0, [(0, 0), (.15, 0), (.15, .012), (.02, .022), (.016, .43), (.06, .445)], BLACKM, 28); cyl(0, 0, .445, .47, .22, TEAK, 40)
        blockrect(LV_FF, sx - .22, cy_ + .08, sx + .22, cy_ + .52)
        with frame(sx - .68, cy_, z, 170): seat('Bedroom 2 balcony', LV_FF, 0, -.36, .44, face=(0, -1))
        # ---- pooja room: marble back wall, arched brass niche, diyas, bells
        px0, py0, px1, py1 = R(607, 865, 727, 997)
        flat_ceiling(px0 + IT / 2, py0 + IT / 2, px1 - WT / 2, py1 - IT / 2, z, downs=[((px0 + px1) / 2, (py0 + py1) / 2)])
        bx = py0 + IT / 2                                         # the back wall (front-facing side) is y = Y(997)
        box(px0 + .06, bx, z, px1 - WT / 2, bx + .02, zc, MARBLE_V)
        box(px0 + .15, bx + .02, z, px1 - WT / 2 - .1, bx + .3, z + .75, WALNUT, bevel=.006)
        box(px0 + .13, bx + .02, z + .75, px1 - WT / 2 - .08, bx + .32, z + .8, MARBLE_V)
        cxp = (px0 + px1 - WT / 2 + .06) / 2
        for k in range(14):
            a0, a1 = math.pi * k / 14, math.pi * (k + 1) / 14
            tube([(cxp + .5 * math.cos(a), bx + .03, z + 1.5 + .5 * math.sin(a)) for a in (a0, a1)], .012, BRASS, segs=6)
        for sx in (-.5, .5): tube([(cxp + sx, bx + .03, z + .8), (cxp + sx, bx + .03, z + 1.5)], .012, BRASS, segs=6)
        box(cxp - .45, bx + .02, z + .82, cxp + .45, bx + .03, z + 1.45, mat('pujaGlow', '#FFFFFF', .5, emit='#FFC27A', es=2.2, kind='emit'))
        model('brass_diya_lantern', cxp - .3, bx + .18, z + .8, height=.3)
        model('brass_diya_lantern', cxp + .3, bx + .18, z + .8, height=.3)
        model('brass_pot_01', cxp, bx + .16, z + .8, height=.2)
        for k in range(3):
            bxx = px0 + .3 + k * .3
            tube([(bxx, py1 - .4, zc), (bxx, py1 - .4, zc - .45 - (k % 2) * .12)], .003, BRASS, segs=4)
            lathe(bxx, py1 - .4, zc - .6 - (k % 2) * .12, [(.045, 0), (.04, .04), (.025, .1), (.005, .12)], BRASS, 16)
        LIGHTS.append(('POINT', (cxp, bx + .5, z + 1.3), 20, .1, (1, .7, .4), 0))
        blockrect(LV_FF, px0, py0, px1, py1)


# ---------------------------------------------------------------- SECOND FLOOR
def second_floor():
    z = SF; H = ROOF - SLAB; zc = z + CH
    with zone('sf'):
        Wh(543, L, 607, z, H, ops=[dict(a=440, b=508, h=2.2, kind='open', mat=rooms.OAKL, face=1, lv=LV_SF, name='Bedroom 3 door')])
        Wv(195, TOP, 543, z, H, ops=[dict(a=414, b=478, h=2.2, kind='open', mat=rooms.OAKL, face=1, hinge='a', lv=LV_SF, name='Bedroom 3 bathroom door')])
        Wh(SB2, L, SW1 + 8, z, H)
        Wv(203, SB2, 865, z, H); Wv(300, SB2, 865, z, H)
        Wv(SW1 + 8, SB2, 865, z, H, m=LACQ_G, ops=[dict(a=742, b=845, h=LIFT_H, kind='gap')])
        Wh(865, L, 607, z, H, m=PAINT_W, m2=FLUTED_D, ops=[dict(a=520, b=595, h=2.2, kind='open', face=1, lv=LV_SF, name='Theatre door')])
        Wh(722, 140, 190, z, H) if False else None
        lift_door(z, SW1 + 8)
        # glass guard where the stair well is open below
        gx = X(SW1); box(gx - .006, Y(SB2), z, gx + .006, Y(SB1), z + 1.05, GLASS); tube([(gx, Y(SB2), z + 1.06), (gx, Y(SB1), z + 1.06)], .02, BRASS)
        # ---- lobby
        x0, y0, x1, y1 = R(440, 543, 607, 865)
        flat_ceiling(x0, y0 + IT / 2, x1 - WT / 2, y1 - IT / 2, z, downs=[((x0 + x1) / 2, Y(600)), ((x0 + x1) / 2, Y(800))])
        flat_ceiling(X(SW0), Y(SB2), X(SW1), Y(SB0), ROOF - SLAB - CH - .02)                         # over the stair
        picture('x', X(607) - WT / 2 - .004, Y(858), Y(775), z + 1.2, z + 2.3, ARTS[2], facing=-1)        # art facing the lift
        box(X(607) - WT / 2 - .04, Y(861), z + 1.15, X(607) - WT / 2, Y(772), z + 2.35, BLACKM)
        walk(LV_SF, x0, y0 + IT / 2, x1 - WT / 2, y1 - IT / 2)
        walk_px(LV_SF, SW1 - 5, SB0 + 3, 445, SB1)
        probe('lobby', LV_SF, x0, y0, z, x1, y1, z + CH)
        rooms_up.bedroom3(z); rooms_up.theatre(z)
    with zone('sf'):    # ---- terrace (open, north side): pergola lounge, plunge pool, loungers, planters
        tx0, ty0, tx1, ty1 = R(607, TOP, 875, FR)
        walk(LV_SF, tx0 + .1, ty0 + .25, tx1 - .25, ty1 - .25)
        # pergola over the rear half with teak battens
        pg = (ty1 - 4.5, ty1 - .3)                     # starts north of the lobby's sliding door
        for xx in (tx0 + .35, tx1 - .45):
            for yy in pg: box(xx - .06, yy - .06, z, xx + .06, yy + .06, z + 2.8, BLACKM); blockrect(LV_SF, xx - .1, yy - .1, xx + .1, yy + .1)
            box(xx - .06, pg[0], z + 2.8, xx + .06, pg[1], z + 2.95, BLACKM)
        for yy in np.arange(pg[0], pg[1], .18): box(tx0 + .2, yy - .03, z + 2.95, tx1 - .3, yy + .03, z + 3.07, TEAK)
        with frame(tx1 - .75, ty1 - 2.6, z, 90): sofa(2.6, m=mat('outdoorFab', '#D8D2C6', 1., tex='weave.jpg', tile=.4), base=TEAK); sofa_pillows(2.6, (PILLOW_C, PILLOW_B)); seat('Terrace', LV_SF, 0, .1, .48)
        with frame(tx1 - 2.0, ty1 - 2.6, z, 0):
            box(-.45, -.6, .32, .45, .6, .36, TEAK, bevel=.006); box(-.4, -.55, 0, .4, .55, .32, BLACKM)
            prop('wooden_bowl_01', 0, 0, .36, w=.3, label='terrace bowl', shelf=True)
        blockrect(LV_SF, tx1 - 1.25, ty1 - 3.95, tx1, ty1 - 1.25); blockrect(LV_SF, tx1 - 2.5, ty1 - 3.25, tx1 - 1.5, ty1 - 1.95)
        rug(tx1 - 2.7, ty1 - 3.9, tx1 - 1.3, ty1 - 1.3, RUG_LOUNGE, z)
        with frame(tx0 + .8, ty1 - 1.2, z, 225):      # egg swing chair
            lathe(0, 0, 0, [(.3, 0), (.28, .03), (.05, .05)], BLACKM, 24)
            tube([(0, 0, .03), (0, 0, 1.9), (0, .25, 2.05)], .025, BLACKM)
            tube([(0, .25, 2.05), (0, .25, 1.35)], .006, BLACKM, segs=4)
            lathe(0, .25, .55, [(.05, 0), (.4, .12), (.48, .4), (.44, .7), (.25, .85), (.05, .9)], mat('rattan', '#B48A58', .8, tex='weave.jpg', tile=.15), 28)
            box(-.3, .05, .7, .3, .45, .82, LINEN_W, bevel=.05)
        blockrect(LV_SF, tx0 + .2, ty1 - 1.8, tx0 + 1.4, ty1 - .6)
        # plunge pool along the north parapet, front half
        PX0, PY0, PX1, PY1 = tx1 - 3.2, ty0 + 1.6, tx1 - .35, ty0 + 7.4
        ring = lambda o, i_: ((PX0 - o, PY0 - o, PX1 + o, PY0 + i_), (PX0 - o, PY1 - i_, PX1 + o, PY1 + o), (PX0 - o, PY0 + i_, PX0 + i_, PY1 - i_), (PX1 - i_, PY0 + i_, PX1 + o, PY1 - i_))
        for r in ring(.19, 0): box(r[0], r[1], z, r[2], r[3], z + .47, STONE)                               # stone-clad sides like the front wall
        for r in ring(.215, .02): box(r[0], r[1], z + .47, r[2], r[3], z + .51, mat('poolCoping', '#E4DFD6', .5, gloss=.25))      # one thin pale coping, a little proud of the wall
        for r in ring(0, .012): box(r[0], r[1], z + .38, r[2], r[3], z + .47, mat('poolTile', '#A9BDBD', .2, gloss=.5))      # mosaic at the waterline
        # the water: a fine sheet that carries the baked sun and shade; web/js/pool.js draws the tiles, depth and ripples below it
        with piece('pool water', 'decor', seg=.14) as it:
            it['shelf'] = True; m_ = mat('poolWater', '#4FA3AE', .1)
            for a in range(4):
                for b in range(8):
                    u = lambda k, n, p, q: p + (q - p) * k / n; xa, xb, ya, yb = u(a, 4, PX0, PX1), u(a + 1, 4, PX0, PX1), u(b, 8, PY0, PY1), u(b + 1, 8, PY0, PY1)
                    quad([(xa, ya, z + .425), (xb, ya, z + .425), (xb, yb, z + .425), (xa, yb, z + .425)], m_)
        blockrect(LV_SF, PX0 - .25, PY0 - .25, PX1 + .25, PY1 + .25)
        for k in range(2):                                # two loungers side by side, heads to the theatre wall, feet to the pool
            yl = Y(865) - 1.35 - 1.6 * k
            with frame(tx0 + .3, yl, z, 0): alts.sun_lounger(k, TERRY if k else TERRY_S, LV_SF)
            blockrect(LV_SF, tx0 + .3, yl - .36, tx0 + 2.27, yl + .36)
        for (xx, yy, name, h) in ((tx1 - .55, ty0 + .55, 'shrub_03', 1.0), (tx1 - .55, ty1 - 5.1, 'shrub_03', 1.0), (tx0 + .5, ty0 + .55, 'shrub_03', .9)):
            box(xx - .3, yy - .3, z, xx + .3, yy + .3, z + .5, mat('planter', '#4C4844', .7), bevel=.01)
            cyl(xx, yy, z + .45, z + .48, .27, SOIL, 20)
            tree('searsia_lucida', xx, yy, z + .47, h + .1, rot=(xx * 40) % 360, keep=1., grow=1., dec=.55, wood=.35, variant=(4, 6)[int(yy) % 2])
            blockrect(LV_SF, xx - .35, yy - .35, xx + .35, yy + .35)
        for k, (lx, ly) in enumerate(((tx1 - .55, ty1 - 4.15), (tx1 - .55, ty1 - .9))):
            prop('wooden_lantern_01', lx, ly, z, h=.45, kind='furn', lv=LV_SF, label=f'terrace lantern {k}')
            point(lx, ly, z + .25, 10, (1, .7, .4))
        pts = [(tx0 + .3 + i * (tx1 - tx0 - .8) / 20, pg[0] - .1, z + 2.6 - .25 * math.sin(math.pi * i / 20)) for i in range(21)]
        tube(pts, .004, BLACKM, segs=4)
        for p in pts[1:-1:2]: sphere(p[0], p[1], p[2] - .05, .03, LED_C, segs=10, rings=6)
        probe('terrace', LV_SF, tx0, ty0, z, tx1, ty1, z + 4)


# ---------------------------------------------------------------- garden, compound, neighbours
def garden():
    PW, PD = X(1148), Y(15)                     # plot size (about 16.1 x 17.7 m)
    with zone('site'):     # surroundings: their own small lightmap so the house keeps the resolution
        box(-30, -30, -.3, 45, 50, -.05, mat('field', '#9DB585', 1., tex='leafy_grass', tile=3.))
        box(-30, -12, -.05, 45, -2.5, -.02, mat('asphalt', '#8E8E90', .9, tex='f_asphalt.jpg', tile=4.))   # street
        KERB = mat('kerb', '#BDBBB6', .85, tex='f_render.jpg', tile=1.5); ROADW = mat('roadWhite', '#E9E7E0', .8)
        for k in range(75): box(-30 + k + .006, -2.62, -.05, -29 + k - .006, -2.48, .13, KERB, bevel=.012)                  # kerb stones
        box(-30, -2.98, -.02, 45, -2.88, -.017, ROADW); box(-30, -11.8, -.02, 45, -11.7, -.017, ROADW)
        box(-30, -2.5, -.05, 45, -.2, .1, PAVER)                                                          # footpath
    with zone('ext'):
        box(0, 0, -.05, PW, PD, 0, LAWN)
        box(*R(470, 1158, 685, 1330)[:2], 0, *R(470, 1158, 685, 1330)[2:], .01, PAVER)                  # walkway
        box(X(757), 0, 0, PW, Y(FR) - .05, .01, PAVER); box(X(RT) + .05, Y(FR) - .05, 0, PW, Y(862), .01, PAVER)                                                          # driveway / carport
        dx0, dy0, dx1, dy1 = R(870, 490, 1020, 835)
        box(X(RT), dy0, 0, dx1, dy1, .36, DECK)                                                            # deck
        LAYOUT['walk'].append([None, dx0, dy0, dx1, dy1, .36])
        ramp(X(RT), Y(830), dx0 + .05, Y(600), 'x', GF, .36, LV_GF, None)
        box(dx1, dy0 + .2, 0, dx1 + .3, dy1 - .2, .18, DECK); ramp(dx1, dy0 + .2, dx1 + .35, dy1 - .2, '-x', 0., .36, LV_G, None)
        WH, GX = 1.3, X(757)                                                                          # front wall, gate and posts share one clean line
        for (a0, b0, a1, b1) in ((-.15, -.15, X(470), .1), (X(685), -.15, GX, .1)):
            box(a0, b0, 0, a1, b1, WH, STONE); box(a0 - .03, b0 - .03, WH, a1 + .03, b1 + .03, WH + .06, EXT_D)
        for (a0, b0, a1, b1) in ((-.15, .1, .1, PD), (PW - .1, -.15, PW + .15, PD), (-.15, PD - .1, PW + .15, PD + .15)):
            box(a0, b0, 0, a1, b1, 1.5, STONE); box(a0 - .03, b0 - .03, 1.5, a1 + .03, b1 + .03, 1.56, EXT_D)
        for a0, a1 in ((-.15, X(470) - .2), (X(685) + .2, GX - .2)): box(a0 + .03, -.168, WH - .014, a1 - .03, -.152, WH, LED)        # light line under the coping
        box(GX + .2, -.07, WH, PW - .1, .07, WH + .06, BLACKM); box(GX + .2, -.07, .02, PW - .1, .07, .07, BLACKM)        # gate rails
        for xx in np.arange(GX + .24, PW - .12, .1): box(xx, -.05, .07, xx + .05, .05, WH, BLACKM)              # vehicle gate
        for xx in (X(470), X(685), GX):                                                                   # posts: open pedestrian gateway, vehicle gate
            box(xx - .2, -.2, 0, xx + .2, .2, WH + .06, STONE); box(xx - .23, -.23, WH + .06, xx + .23, .23, WH + .12, EXT_D)
            if xx < GX: cyl(xx, 0, WH + .12, WH + .16, .08, BLACKM, 16); sphere(xx, 0, WH + .24, .08, LAMP)
        house = [R(L, TOP, RT + 10, FR), R(757, 865, 1140, 1240)]
        house = [(a0 - .25, b0 - .25, a1 + .25, b1 + .25) for a0, b0, a1, b1 in house]
        YARD = (.14, .24, PW - .14, PD - .14)        # inside faces of the compound walls, 4 cm of air
        # tree at the entrance: a real scanned garden tree in the front yard (2 m deep), its narrow side to the house
        FRONT = (.2, .2, X(470) - .15, Y(1158) - .15)
        tree('tree_small_02', 3.4, 1.25, 0, 4.5, rot=90, keep=.17, grow=1.45, dec=.3, wood=.02, avoid=house, inside=FRONT, fit=.78, shift=1.)
        blockrect(LV_G, 3.0, .9, 3.8, 1.6)
        PLANTER = mat('planterStone', '#8E8A82', .8, tex='rough_concrete', tile=1.5)
        for (x, y, ax, n) in ((.45, 3.0, 'y', 2.4), (3.2, .45, 'x', 1.8), (.45, 9.0, 'y', 2.4), (.45, 14.0, 'y', 2.4),
                              (6.5, PD - .45, 'x', 2.4), (11.5, PD - .45, 'x', 2.4), (16.5, PD - .45, 'x', 2.4), (PW - .45, 12.8, 'y', 2.4), (PW - .45, 17.2, 'y', 2.4)):
            hx, hy = (n / 2, .3) if ax == 'x' else (.3, n / 2)
            box(x - hx, y - hy, 0, x + hx, y + hy, .45, PLANTER, bevel=.01)                        # stone planter
            box(x - hx + .04, y - hy + .04, .38, x + hx - .04, y + hy - .04, .42, SOIL)                     # soil
            n_ = max(2, round(n / .7))
            for k in range(n_):                                                                      # a row of real shrubs
                t_ = (k + .5) / n_ - .5
                px, py = (x + t_ * (n - .2), y) if ax == 'x' else (x, y + t_ * (n - .2))
                tree('searsia_lucida', px, py, .4, .7 + .2 * ((k * 7 + int(x * 3)) % 3) / 2, rot=(k * 67 + int(y * 40)) % 360, keep=1., grow=1., dec=.55, wood=.35, variant=(4, 6)[(k + int(x + y)) % 2], inside=YARD, shift=.5)
            for s in (-1, 1):                                                                       # a clipped bush at each end
                bx, by = (x + s * (hx + .35), y) if ax == 'x' else (x, y + s * (hy + .35))
                tree('searsia_lucida', bx, by, 0, .8 + .15 * (s > 0), rot=s * 70 + int(x * 31), keep=1., grow=1., dec=.55, wood=.35, variant=(4, 6)[(s > 0) ^ (int(x + y) % 2)], inside=YARD, shift=.5)
    with zone('site'):
        # neighbouring villas (same language, simple massing) and a tree line so every window has a view
        for (nx, ny, w, d) in ((-14.0, 2.3, 11.0, 13.1), (PW + 2.2, 2.3, 11.0, 13.1), (3.5, PD + 3.6, 12.0, 13.0), (-12.0, PD + 3.6, 11.0, 13.0), (PW + 2.2, PD + 3.6, 11.0, 13.0)):
            box(nx, ny, 0, nx + w, ny + d, 9.8, EXT_W)
            box(nx - .3, ny - .5, 9.8, nx + w * .6, ny + d + .3, 10.15, EXT_W); box(nx - .3, ny - .5, 9.75, nx + w * .6, ny + d + .3, 9.8, TEAK)
            a, b = nx + 1, nx + w * .7
            box(a, ny - .3, 3.5, b, ny, 3.62, EXT_D); box(a, ny - .3, 6.68, b, ny, 6.8, EXT_D); box(a, ny - .3, 3.62, a + .12, ny, 6.68, EXT_D); box(b - .12, ny - .3, 3.62, b, ny, 6.68, EXT_D)
            for k in range(3): box(a + .12, ny - .28 + k * .03, 3.62, b - .12, ny - .278 + k * .03, 6.68, JAALI)
            box(nx - .02, ny - .03, 0, nx + w + .02, ny, .9, STONE); box(nx + 7.9, ny - .03, .9, nx + w + .02, ny, 3.46, STONE)
            for zz, n_, s_ in ((7.95, 4, 1.4), (4.6, 0, 0)):
                for k in range(n_): xx = nx + 1.2 + k * 2.35; box(xx, ny - .012, zz, xx + s_, ny, zz + 1.35, mat('winDark', '#2B3238', .2, gloss=.5)); [box(xx + q, ny - .03, zz, xx + q + .05, ny, zz + 1.35, ALU) for q in (0, s_ / 2 - .025, s_ - .05)]; box(xx, ny - .03, zz, xx + s_, ny, zz + .05, ALU); box(xx, ny - .03, zz + 1.3, xx + s_, ny, zz + 1.35, ALU)
            for zz in (3.75, 7.05): box(nx - .05, ny - .05, zz - .28, nx + w + .05, ny + d + .05, zz, EXT_D)
            for k in range(2): xx = nx + 1.4 + k * 3; box(xx, ny - .012, 1.0, xx + 1.8, ny, 2.6, mat('winDark', '#2B3238', .2, gloss=.5)); [box(xx + q, ny - .035, 1.0, xx + q + .05, ny, 2.6, ALU) for q in (0, .875, 1.75)]; box(xx, ny - .035, 1., xx + 1.8, ny, 1.05, ALU); box(xx, ny - .035, 2.55, xx + 1.8, ny, 2.6, ALU)
    with zone('ext'):
        walk(LV_G, .2, -4.8, PW - .2, PD - .2); walk(LV_G, X(470), -4.8, X(685), .3)
        blockrect(LV_G, *R(L - 5, TOP - 5, RT + 5, 862)); blockrect(LV_G, *R(L - 5, 862, RT + 5, FR + 5))
        blockrect(LV_G, -1, -.25, X(470), .15); blockrect(LV_G, X(685), -.25, PW + 1, .15)
        for (x, y) in ((15.3, 17.0), (1.4, 16.6), (14.6, 9.5)): blockrect(LV_G, x - .3, y - .3, x + .3, y + .3)
        probe('outside', LV_G, -4, -3, 0, PW + 4, PD + 3.5, 12, at=[X(575), -1.0, 1.6])


# ---------------------------------------------------------------- exterior lights (they matter at dusk)
def outdoor_lights():
    with zone('ext'):
        fy = Y(FR) - .35
        PW, PD = X(1148), Y(15)
        for xx in (X(130), X(470), X(640), X(700)):                      # facade uplights at the plinth
            cyl(xx, fy, 0, .03, .07, BLACKM, 16); cyl(xx, fy, .03, .032, .05, DOWN, 16)
            LIGHTS.append(('UP', (xx, fy + .05, .1), 60, .05, (1, .8, .58), 38))
        for xx in np.arange(X(890), X(1140) - .3, .9):                   # carport downlights
            spot_light(xx, (Y(875) + Y(1240)) / 2, FF - .34, 45, angle=80)
        cx0, cy0, cx1, cy1 = R(607, 930, 885, FR + 20)
        for xx in np.arange(cx0 + .6, cx1 - .3, 1.0): spot_light(xx, (cy0 + cy1) / 2, ROOF - .09, 40, angle=75)
        for (x, y) in ((.5, 5.5), (.5, 11.8), (PW - .5, 8.5), (PW - .5, 15.0), (4.5, PD - .5), (14.0, PD - .5), (X(1020) + .3, Y(660))):   # bollards
            cyl(x, y, 0, .012, .07, BLACKM, 20); cyl(x, y, .012, .016, .05, DOWN, 20)          # flush ground light
            LIGHTS.append(('UP', (x, y, .05), 18, .04, (1, .78, .52), 60))
        for xx in (X(470), X(685)): LIGHTS.append(('POINT', (xx, 0, 1.56), 18, .08, (1, .8, .55), 0))     # gate lamps
        LIGHTS.append(('POINT', (X(800), Y(450), SF + .25), 30, .5, (.55, .85, 1.), 0))                   # pool glow


# ---------------------------------------------------------------- build
if '--notrees' in sys.argv: tree = lambda *a, **k: None
structure(); facade(); ground_floor(); first_floor(); second_floor(); garden(); outdoor_lights()
place_plants(LVZ)
lighting(sc, SUN_AZ=30., SUN_EL=35.)
spot('Arrival', LV_G, X(578), -4.2, X(578), Y(1000), 3.5, start=True)
spot('Entrance', LV_GF, X(560), 4.3, X(640), 12.0, 1.4)
spot('Drawing hall', LV_GF, X(712) + .75, Y(FR) + 1.2, X(RT) - 1.8, Y(862) - .2, 1.1)
spot('Dining', LV_GF, X(RT) - 6.3, Y(545) - .6, X(RT) - 3.2, Y(862) + 1.6, 1.0)
spot('Living', LV_GF, X(460) + 1.6, Y(TOP) - 1.1, X(RT) - 3.0, Y(545), 1.1)
spot('Kitchen', LV_GF, X(497) - .4, Y(865) - 1.0, X(222) + .2, Y(FR) + 2.4, 1.25)
spot('Guest bedroom', LV_GF, X(460) - .7, Y(540) + 1.0, 5.2, Y(TOP), 1.0)
spot('Deck', LV_G, X(945), Y(660), X(700), Y(400), 1.6)
spot('Staircase', LV_GF, X(480), Y(680), X(200), Y(600), 2.4)
spot('Family lounge', LV_FF, X(480), Y(780), X(820), Y(620), 1.2)
spot('Master bedroom', LV_FF, X(727) - 6.2, MYH - 3.55, X(727) - 4.0, MYH, 1.0)
spot('Master balcony', LV_FF, X(800), Y(420), X(800), Y(150), 1.6)
spot('Bedroom 2', LV_FF, X(570), Y(900), X(410), Y(1100), 1.2)
spot('Pooja room', LV_FF, X(672), Y(830), X(667), Y(997), 1.3)
spot('Upper lobby', LV_SF, X(520), Y(820), X(520), Y(560), 1.4)
spot('Bedroom 3', LV_SF, X(195) + 1.3, Y(543) + .95, X(195) + 4.0, Y(TOP), 1.2)
spot('Home theatre', LV_SF, X(607) - .5, Y(865) - .6, X(L), (Y(865) + Y(FR)) / 2, 1.5)
spot('Terrace', LV_SF, X(700), Y(1100), X(760), Y(300), 1.3)
spot('Plunge pool', LV_SF, X(660), Y(760), X(820), Y(1000), .6)
trees_done()
print('PHONE BUDGET: props+plants', sum(len(o.data.polygons) for o in lib.MODELS if not o.get('opt')), 'faces; architecture', sum(len(z.F) for z in lib.ZONES.values()), 'faces')
LAMPS = [[round(L[1][0], 3), round(L[1][1], 3), round(L[1][2], 3), L[0], *[round(c, 3) for c in L[4]]] for L in LIGHTS if L[0] in ('SPOT', 'POINT') and L[1]]
finish(sc, {'lamps': LAMPS, 'levelsZ': LVZ, 'sun': [30., 35.], 'plan': 'E350',
            'lift': {'x': X(SW1) + IT / 2 + .05, 'y': (Y(845) + Y(742)) / 2, 'out': .85, 'badgeDy': Y(742) + .06 + .22 - (Y(845) + Y(742)) / 2,
                     'faces': [X(SW1) + IT / 2, X(SW1 + 8) + IT / 2, X(SW1 + 8) + IT / 2],     # lift wall face per floor (upper floors step out)
                     'door': [Y(845), Y(742), LIFT_H], 'wallT': IT, 'wallY': [Y(865), Y(722)], 'doorStyle': 2,     # door design drawn by the viewer: 2 = hotel stainless, diamond etch (user's pick)     # the lift wall's ends: the leaves never show past them
                     'levels': [LV_GF, LV_FF, LV_SF], 'labels': ['G', '1', '2']}})
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'villa.blend'))
print('SAVED', OUT / 'villa.blend', 'lights', len(LIGHTS))

if '--preview' in argv:
    KD = rooms.KDOOR()
    if '--night' in argv:                                             # as the evening bake: no sun, dusk sky, every lamp on
        sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .045
        for o_ in sc.objects:
            if o_.name.startswith(('Sun', 'dayfill')): o_.hide_render = True
    for m_ in bpy.data.materials:                                     # surface relief (the viewer adds its own from normal maps)
        n_ = m_.node_tree.nodes if m_.use_nodes else []; t_ = next((n for n in n_ if n.type == 'TEX_IMAGE'), None); p_ = next((n for n in n_ if n.type == 'BSDF_PRINCIPLED'), None); w_ = str(m_.get('tex', ''))
        if not t_ or not p_ or m_.get('emit') or p_.inputs['Normal'].is_linked or re.search('marble|marquina|emperador|art|mural|leaves|jaali', w_): continue
        b_ = n_.new('ShaderNodeBump'); k_ = 1. if 'rug' in w_ else .45 if re.search('linen|velour|fleece|hound|plaid|stripe|knit|herring', w_) else .22
        b_.inputs['Strength'].default_value = k_; b_.inputs['Distance'].default_value = .012 if 'rug' in w_ else .003
        m_.node_tree.links.new(t_.outputs['Color'], b_.inputs['Height']); m_.node_tree.links.new(b_.outputs['Normal'], p_.inputs['Normal'])
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 14; cam.data.sensor_width = 36
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.cycles.samples = 48; sc.cycles.use_denoising = True
    shots = {s['name']: ((s['x'], s['y'], LVZ[s['lv']] + 1.6), (s['lx'], s['ly'], LVZ[s['lv']] + (s['lz'] or 1.4))) for s in LAYOUT['spots']}
    hx, G_, F_, S_ = X(727) - WT / 2 - 4.559, GF, FF, SF; m = lambda x, y, z: (MX(x), MY(y), z)
    shots.update({'Beauty': ((15.5, -10.6, 1.75), (9.0, 5., 4.3)), 'Beauty 2': ((1.5, -9.5, 1.7), (10., 5., 4.)), 'Front': ((8.6, -11.5, 2.2), (8.6, 6, 4.6)), 'Corner': ((23.5, -10.5, 6.), (9, 8, 4.)), 'Rear': ((X(1148) + 1.2, Y(15) + 2.6, 6.), (8, 12, 3.8)), 'Left': ((-9., -8., 5.5), (6, 8, 4.5)), 'Stairs': (m(7.4, 8.4, 2.05), m(3., 9., 1.9)), 'Lounge 2': ((X(440) + 1., Y(865) + .8, F_ + 1.6), (X(RT) - 2., Y(543) - .5, F_ + .8)),
                  'Hall 1': ((X(712) - 1.6, Y(FR) + .8, G_ + 1.55), (X(RT) - 1.2, Y(862) - .6, G_ + 1.)), 'Hall 2': ((X(RT) - .5, Y(862) - .5, G_ + 1.65), (X(712) + .4, Y(FR) + .6, G_ + .8)), 'Hall 3': (((X(712) + X(RT)) / 2, Y(FR) + .35, G_ + 1.5), ((X(712) + X(RT)) / 2 + .1, Y(862), G_ + 1.3)), 'Hall 4': ((X(712) + .4, Y(862) - .5, G_ + 1.6), (X(RT) - 1., Y(FR) + .8, G_ + .8)),
                  'Entrance 1': ((X(600), Y(865) + .4, G_ + 1.6), (X(640), Y(FR), G_ + 1.2)), 'Entrance 2': ((X(530), Y(FR) + .5, G_ + 1.6), (X(760), Y(862) - .4, G_ + 1.1)), 'Utility': ((X(222) - .3, KD + .3, G_ + 1.55), (X(95), KD + 1.7, G_ + .8)), 'Store': ((X(222) - .3, KD - .3, G_ + 1.55), (X(95), KD - 1.6, G_ + .9)),
                  'Living 1': ((X(460) + .5, Y(TOP) - 1.2, G_ + 1.55), (X(RT) - 2., Y(545) + .8, G_ + .6)), 'Living 2': ((X(RT) - 4.2, Y(545) + 1.5, G_ + 1.6), (X(RT) - 3.2, Y(TOP), G_ + 1.25)), 'Living 3': ((X(RT) - .5, Y(TOP) - .7, G_ + 1.6), (X(460), Y(545), G_ + .8)),
                  'Dining 1': ((X(RT) - 6.4, Y(545) - .4, G_ + 1.5), (X(RT) - 2., Y(862) + .7, G_ + .9)), 'Dining 2': ((X(RT) - .6, Y(545) - .3, G_ + 1.6), (X(500), Y(862) + .5, G_ + .9)),
                  'Kitchen 1': ((X(497) - .1, MY(4.9), G_ + 1.5), (X(222), MY(4.2), G_ + 1.1)), 'Kitchen 2': ((X(222) + .4, MY(4.4), G_ + 1.55), (X(497), MY(4.2), G_ + 1.05)),
                  'Guest 1': ((X(460) - .5, Y(540) + 1., G_ + 1.55), (5., Y(TOP), G_ + .8)), 'Guest 2': ((X(223) + .6, Y(TOP) - 1.1, G_ + 1.6), (X(460), Y(540), G_ + 1.)),
                  'Film master': ((hx - 1.5395, MYH - 3.5535, F_ + .6641), None), 'Master 2': ((hx + 3.4, MYH - 4.4, F_ + 1.5), (hx - 1., MYH, F_ + .8)), 'Master 3': ((hx + 2.7, MYH - 1., F_ + 1.6), (hx - 3., MYH - 5., F_ + 1.)), 'Master closet': ((hx + 3.45, MYH - 1.5, F_ + 1.6), (hx + 4.3, MYH + .6, F_ + 1.1)),
                  'Oak 1': ((X(430) + .5, Y(543) + .9, S_ + 1.5), (X(195) + 2.4, Y(TOP), S_ + .8)), 'Oak 3': ((X(607) - 1.6, Y(TOP) - 3.4, S_ + 1.5), (X(195) + 4.0, Y(TOP), S_ + .6)), 'Sofa green': ((X(607) - 2.6, Y(TOP) - 2.2, S_ + 1.3), (X(607) - .3, Y(TOP) - 2.4, S_ + .5)), 'Oak 2': ((X(195) + 1., Y(TOP) - .5, S_ + 1.6), (X(195) + 4.4, Y(543), S_ + 1.)),
                  'Theatre 1': ((X(607) - .3, (Y(865) + Y(FR)) / 2, S_ + 1.9), (1.2, (Y(865) + Y(FR)) / 2, S_ + 1.2)), 'Theatre 2': ((X(L) + .7, Y(865) - .9, S_ + 1.5), (X(607) - 2., Y(FR) + 1.6, S_ + .7))})
    shots['Aerial'] = ((X(1250), -11.0, 19.0), (X(450), Y(700), 3.0))
    if '--half' in argv: sc.render.resolution_percentage = 70
    want = [a for a in argv if a in shots] or ['Aerial', 'Arrival', 'Living', 'Master bedroom']
    (OUT / 'preview').mkdir(exist_ok=True)
    ks = [int(k) for k in argv[argv.index('--choices') + 1].split(',')] if '--choices' in argv else [None]      # --choices 0,1,2: each shot once per choice
    for k_, n in [(k_, n) for k_ in ks for n in want]:
        if k_ is not None:
            for o_ in sc.objects:
                if o_.name.startswith('opt_'): o_.hide_render = o_['opt'] != min(k_, len(lib.CHOICES[o_['spot']]['objects']) - 1)
        eye, tgt = shots[n]; cam.location = eye; film = tgt is None
        cam.data.lens = 36 * 748.667 / 1342 if film else 14; cam.data.shift_y = (414.03 - 397.5) / 1342 if film else 0.
        sc.render.resolution_x, sc.render.resolution_y = (1342, 795) if film else (1280, 720); sc.cycles.samples = 160 if film else 48
        if film:                                                      # the film's camera, solved from the still (tools: room corners, panel lines, prints)
            yw, pt, rl = .7150, -.0130, .0030; r = Vector((math.cos(yw), -math.sin(yw), 0)); fw = Vector((math.sin(yw), math.cos(yw), 0)); up = Vector((0, 0, 1))
            f2 = fw * math.cos(pt) + up * math.sin(pt); u2 = -fw * math.sin(pt) + up * math.cos(pt); r2 = r * math.cos(rl) + u2 * math.sin(rl); u3 = -r * math.sin(rl) + u2 * math.cos(rl)
            cam.rotation_euler = Matrix((r2, u3, -f2)).transposed().to_euler()
        if n == 'Beauty': cam.data.lens = 20; sc.cycles.samples = 128; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
        if not film: cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(OUT / 'preview' / f'{n.replace(" ", "_")}{"" if k_ is None else f"_c{k_}"}.png'); bpy.ops.render.render(write_still=True)
        print('PREVIEW', n)
