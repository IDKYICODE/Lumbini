"""Room building blocks and the ground floor of the film. Local convention (see film.py): wall at y = 0, room toward -y.
villa.py calls bind(globals()) first: X, Y, R, Wh, Wv, walk_px ... are its plan helpers."""
from film import *          # noqa: F401,F403
import film, kit

TANL = mat('lacqTan', '#83694C', .4, gloss=.06)
TANF = mat('lacqTanFrame', '#5E4630', .4, gloss=.06)
TGREY = mat('lacqGreyTaupe', '#6C6661', .35, gloss=.08)
TGREYD = mat('lacqGreyDark', '#46423F', .35, gloss=.1)
QUARTZB = mat('quartzBeige', '#FFFFFF', .2, tex='f_quartz.jpg', tile=.9, gloss=.22)
KWAL = mat('kitchenWalnut', '#8E7A64', .42, tex='walnut_veneer', look=True, tile=1.1, gloss=.05)
LEDA = mat('ledAmber', '#FFFFFF', .5, emit='#FFB650', es=6, kind='emit')
BACKSP = mat('splashBeige', '#A98E6C', .15, gloss=.3)
VEIN = mat('veinTile', '#FFFFFF', .35, tex='f_woodvein.jpg', tile=1.6, gloss=.08)
PLAST = mat('taupePlaster', '#FFFFFF', .9, tex='f_taupe_plaster.jpg', tile=2.4)
SLATG = mat('slatGrey', '#9A8D80', .6)
SLATW = mat('slatCream', '#D9CFC0', .6)
MIRB = mat('bronzeMirror', '#6F5540', .08, metal=1., gloss=.75)
RUGD = mat('rugDarkF', '#FFFFFF', 1., tex='f_rug_dark.jpg')
RUGA = mat('rugAbstractF', '#FFFFFF', 1., tex='f_rug_abstract.jpg')
RUGS = mat('rugShagF', '#FFFFFF', 1., tex='f_rug_shag.jpg')
WINB = mat('blindGlass', '#20262B', .08, gloss=.6)
FLAME = mat('gasFlame', '#FFFFFF', .5, emit='#3F7BFF', es=5, kind='emit')
LEMON = mat('lemonSkin', '#EBA82B', .5, gloss=.05)


def bind(g):
    """Take the plan helpers from villa.py."""
    for k in ('X', 'Y', 'R', 'Wh', 'Wv', 'walk_px', 'blk_px', 'blk', 'WT', 'IT', 'CH', 'SLAB', 'GF', 'FF', 'SF', 'ROOF', 'LV_G', 'LV_GF', 'LV_FF', 'LV_SF',
              'MX', 'MY', 'PY', 'STX', 'L', 'RT', 'TOP', 'FR', 'SW0', 'SW1', 'SB0', 'SB1', 'SB2', 'LIFT_H', 'lift_door', '_vanity', 'BATH_FLOOR', 'BATH_WALL', 'point'): globals()[k] = g[k]


# ---------------------------------------------------------------- building blocks
def slats(x0, x1, z0, z1, m, pitch=.042, w=.026, d=.024, back=None, name='slatted panel', seg=.5):
    """Vertical battens on a backing board."""
    with piece(name, 'hang', seg=seg):
        box(x0, -.01, z0, x1, 0, z1, back or m); n = max(1, round((x1 - x0) / pitch)); p = (x1 - x0) / n
        for i in range(n): c = x0 + p * (i + .5); box(c - w / 2, -.01 - d, z0, c + w / 2, -.0095, z1, m)


def led(x0, x1, z0, z1, y=-.004, d=.006, m=LEDW): box(x0, y - d, z0, x1, y, z1, m)


def boards(xs, z0, z1, m, d=.02, gap=.006, joint=INK):
    """Flat wall panels between the x positions in xs, with dark shadow gaps."""
    box(xs[0], -.006, z0, xs[-1], 0, z1, joint)
    for a, b in zip(xs, xs[1:]): box(a + gap / 2, -d, z0, b - gap / 2, -.005, z1, m)


def carpet(x0, y0, x1, y1, z, m, name, lv=None, h=.014, e=.0):
    with item(name, 'rug', lv): box(x0, y0, z, x1, y1, z + h, m, uv='fit')


def drapes(x0, x1, z0, z1, m=CURT, y=-.1, seed=0, name='curtain'):
    with piece(name, 'hang'): curtain(x0, x1, y, z0, z1, m, seed=seed)


def blind_window(x0, x1, z0, z1, mull=1.):
    """Outside face of a window that is closed off inside: frame and dark glass (wall face at y = 0, street at -y)."""
    box(x0, -.012, z0, x1, -.002, z1, WINB); n = max(1, round((x1 - x0) / mull)); f = .05
    for a, b, c, e in ((x0, x1, z0, z0 + f), (x0, x1, z1 - f, z1), *((x0 + (x1 - x0 - f) * i / n, x0 + (x1 - x0 - f) * i / n + f, z0 + f, z1 - f) for i in range(n + 1))): box(a, -.03, c, b, -.001, e, ALU)
    box(x0, -.05, z0 - .03, x1, 0, z0, QUARTZ)


def tan_door(w=.72, h=2.25, flip=1):
    """Closed panelled door of the kitchen: tan lacquer, dark frame, brass line, black lever."""
    with piece('panelled door', 'hang'):
        for a, b, c, e in ((-w / 2 - .07, -w / 2, 0, h + .07), (w / 2, w / 2 + .07, 0, h + .07), (-w / 2, w / 2, h, h + .07)): box(a, -.05, c, b, 0, e, TANF, bevel=.003)
        s = -flip * (w / 2 - .2); lo, hi = sorted((-w / 2 + .003, s)); lo2, hi2 = sorted((s, w / 2 - .003)); box(-w / 2, -.018, 0, w / 2, 0, h, INK)
        for a, b, c, e in ((lo, hi, .005, .78), (lo2, hi2, .005, .78), (-w / 2 + .003, w / 2 - .003, .785, 1.0), (lo, hi, 1.005, h - .004), (lo2, hi2, 1.005, h - .004)): box(a + .002, -.03, c, b - .002, -.01, e, TANL, bevel=.001)
        a, b = sorted((s, flip * w / 2)); box(a, -.034, 1.0, b, -.01, 1.022, GOLD)
        x = -flip * (w / 2 - .07)
        for z in (.94, .86): cyl_y(x, -.03, z, -.04, .022, INK, 18)
        rod((x, -.055, .94), (x + flip * .11, -.055, .94), .008, INK); rod((x, -.03, .94), (x, -.06, .94), .008, INK)


def jar(x, y, z, h=.16, r=.045, fill=COTB):
    cyl(x, y, z + .004, z + h * .6, r - .005, fill, 16); cyl(x, y, z, z + h, r, GLASSW, 18, cap=False); cyl(x, y, z + h, z + h + .016, r + .003, OAKL, 18)


def vase_set(x, y, z, seed=0):
    """A few ornaments for a shelf bay."""
    r = random.Random(seed); k = seed % 4
    if k == 0: lathe(x, y, z, [(0, 0), (.04, 0), (.07, .07), (.045, .16), (.022, .2), (.03, .23), (0, .2)], CERAMIC, 24)
    elif k == 1:
        for i, (w, t) in enumerate(((.2, .03), (.18, .026), (.16, .034))): box(x - w / 2, y - .07, z + i * .032, x + w / 2, y + .07, z + i * .032 + t - .002, CLOTH[(i + seed) % len(CLOTH)], bevel=.003)
        blob(x, y, z + .135, .04, .04, .04, GOLD, segs=16, rings=10)
    elif k == 2: lathe(x, y, z, [(0, 0), (.05, 0), (.085, .05), (.08, .1), (.05, .13), (.045, .12), (0, .1)], INK, 24)
    else:
        for i in range(6): h = .19 + .03 * r.random(); box(x - .1 + i * .032, y - .06, z, x - .1 + i * .032 + .028, y + .06, z + h, CLOTH[(i * 3 + seed) % len(CLOTH)], bevel=.002)


# ---------------------------------------------------------------- stair and lift wall
def stair_walls(z0, top=False):
    """Grey wood-vein marble on the stair walls, with fine horizontal joints."""
    h = (FF - GF) - (SLAB if z0 > 5 else 0) if not top else CH - .02; wy = Y(SB2) + IT / 2; wx = X(SW0) - .03
    box(X(L) + WT / 2, wy, z0 - (SLAB if z0 > 1 else 0), wx, Y(SB0) - IT / 2, z0 + h, PAINT)
    box(X(SW0) - .02, wy, z0, X(SW1) + .0, wy + .02, z0 + h, VEIN); box(wx, Y(SB2) + IT / 2 + .02, z0, wx + .02, Y(SB0), z0 + h, VEIN)
    for k in range(1, 5): zz = z0 + k * .6; box(X(SW0), wy + .018, zz - .002, X(SW1), wy + .0215, zz + .002, INK); box(wx + .018, wy + .02, zz - .002, wx + .0215, Y(SB0), zz + .002, INK)


def lift_panels(z, wall_px):
    """Fluted taupe panels either side of the lift, dark panel over the door, bronze strip with the call panel."""
    x = X(wall_px) + IT / 2; y0, y1 = Y(845) - .06, Y(742) + .06; a, b = Y(865) + IT / 2, Y(722) - (0 if wall_px == SW1 else IT / 2)
    with frame(x, 0, z, 90):
        slats(a, y0 - .002, .012, CH - .01, SLATG, name='lift slats'); slats(y1 + .002, b - .0, .012, CH - .01, SLATG, name='lift slats')
        box(y0, -.03, LIFT_H + .31, y1, 0, CH - .01, LACTD); box(b - .075, -.045, .012, b - .03, -.01, CH - .01, BRONZS)


# ================================================================ living + dining
def tv_wall(x0, x1, z):
    """Walnut feature wall on y = 0: lit display niches at both ends, TV, floating console."""
    H = CH - .01; n0, n1 = x0 + .95, x1 - .95; W_ = kit.WALNUT_V; cx = (n0 + n1) / 2
    xs = [n0 + (n1 - n0) * k / 4 for k in range(5)]; boards(xs, .012, H, W_, d=.04)
    for a, b, s0 in ((x0, n0, 3), (n1, x1, 8)):
        box(a, -.34, .012, b, 0, .5, W_, bevel=.003); box(a, -.34, 2.55, b, 0, H, W_); box(a, -.012, .5, b, 0, 2.55, WALK)
        for c in (a, b - .03): box(c, -.34, .5, c + .03, -.01, 2.55, W_)
        for k in range(4):
            zz = .5 + k * .51
            if k: box(a + .03, -.32, zz, b - .03, -.012, zz + .022, WALNUT)
            led(a + .05, b - .05, zz + .49, zz + .5, y=-.014, d=.012)
            with piece('display shelf objects', 'decor') as it:
                it['shelf'] = True; vase_set(a + .28, -.17, zz + .024, s0 + k); vase_set(b - .28, -.17, zz + .024, s0 + k + 2)
        LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector(((a + b) / 2, -.2, 2.5))), 9, (.7, .1), (1, .74, .45), 'DOWN'))
    with item('tv console', 'furn', LV_GF) as it:
        it['wallmount'] = True; box(n0 + .12, -.44, .24, n1 - .12, -.04, .52, WALNUT, bevel=.005); box(n0 + .1, -.46, .52, n1 - .1, -.04, .545, MARQ, bevel=.003); led(n0 + .2, n1 - .2, .225, .238, y=-.08, d=.2)
        for k in range(1, 4): c = n0 + .12 + (n1 - n0 - .24) * k / 4; box(c - .002, -.4415, .25, c + .002, -.43, .515, INK)
    with item('living tv', 'hang'): box(cx - 1.23, -.09, .82, cx + 1.23, -.045, 2.2, TV_BLACK, bevel=.006)
    with frame(n0 + .42, -.25, .545): twig_plant(.34, 3)
    with piece('console ornament', 'decor') as it: it['shelf'] = True; vase_set(n1 - .42, -.25, .546, 0)


def ground_living(z):
    zc = z + CH; xw0, xw1 = X(460) + IT / 2, X(RT) - WT / 2; yt = Y(TOP) - WT / 2; yb = Y(545)
    false_ceiling(xw0, yb, xw1, yt, z, downs=[(xw0 + .25, yb + 1), (xw1 - .25, yb + 1), (xw0 + .25, yt - 1), (xw1 - .25, yt - 1), ((xw0 + xw1) / 2, yt - .25), ((xw0 + xw1) / 2, yb + .25)])
    ax, ay = (xw0 + xw1) / 2 + .3, (yb + yt) / 2                                     # black magnetic-track rectangle with small spots
    with piece('track light', 'hang'):
        for a, b, c, e in ((ax - 1.4, ay - .9, ax + 1.4, ay - .87), (ax - 1.4, ay + .87, ax + 1.4, ay + .9), (ax - 1.4, ay - .9, ax - 1.37, ay + .9), (ax + 1.37, ay - .9, ax + 1.4, ay + .9)): box(a, b, zc + .165, c, e, zc + .198, INK)
        for s in (-1, 1):
            for k in range(5): box(ax + s * .75 - .1 + k * .045, ay - s * .895, zc + .16, ax + s * .75 - .075 + k * .045, ay - s * .875, zc + .166, DOWN)
    with frame(0, yt, z, 0):
        tv_wall(xw1 - 6.6, xw1 - .01, z)
        photo(xw0 + .95, xw0 + 1.85, 1.0, 2.2, 'f_art_pods', WALN, 'living print')
    def _chairs(b):
        for yy in (1.85, 3.35):
            with frame(xw0 + .62, yt - yy, z, 90): b(LV_GF)
    lib.choices('living_chairs', 'Living', _chairs, black_frame_chair)
    with frame(xw0 + .5, yt - 2.6, z): round_side_table(LV_GF)
    # seating: 2-seat sofa, small gap, then the corner sofa with its return along the window
    sy = Y(545) + .35; fx = xw1 - .2; sx = fx - 5.2                             # the group hangs off the window wall
    mw = 2.9
    def _corner(lv):                                     # 3-seat run facing the TV (frame: its centre, back edge) + the return + the 2-seater
        with frame(2.7, 0):
            sofa_module(2.1, 2, lv=lv, name='living loveseat'); folded_throw(lib.MODELS[-1], .4, .46, HOUND, 'houndstooth throw', hang=.2, back=.2, seed=5)
        sofa_module(mw, 3, left=False, right=True, lv=lv, name='living corner sofa')
        with frame(-mw / 2, -(1.04 + .62), 0, 90):
            with piece('living corner return', lv=lv, allow=('living corner sofa',)):
                box(-.57, -.97, 0, .57, -.05, .08, INK); soft(-.62, -1.02, .075, .62, 0, .25, VELT, r=.035, div=(5, 4, 1)); soft(-.6, -1.0, .235, .6, -.24, .445, VELT, r=.055, puff=(.0, .012, .035), div=(6, 6, 2), wrinkle=.004)
                soft(-.62, -.26, .2, .62, 0, .64, VELT, r=.06, puff=(0, .015, .012), div=(6, 2, 3))
                with pose(0, -.235, .43, rx=-11): soft(-.5, -.19, 0, .5, 0, .42, VELT, r=.075, puff=(0, .03, .02), div=(6, 2, 5), wrinkle=.006, wf=5, seed=4)
        for x, y, m, rz, s, k in ((2.34 - mw / 2, -.537, HOUND, 0, .44, 1), (1.5 - mw / 2, -.537, VELE, -1, .44, 2), (1.02 - mw / 2, -.537, HOUND, 2, .42, 3), (.537 - mw / 2, -1.95, HOUND, 90, .44, 5)):
            with frame(x, y, 0, rz): cushion_at(0, 0, .47, s, m, lean=13, t=.15, seed=k)
    def _corner_at(b):
        with frame(fx - mw / 2, sy, z, 180): b(LV_GF)
    lib.choices('living_sofa', 'Living', _corner_at, _corner)
    with frame(fx - mw / 2, sy, z, 180): seat('Living', LV_GF, .3, -.55, .46, face=(0, -1))
    with frame(fx, sy + 2.3 + .17, z, -90):
        with piece('sofa side slab', lv=LV_GF): box(-.16, -1.0, 0, .16, -.02, .4, WALK, bevel=.006)
    with frame(fx, sy + 2.66 + .42, z, -90): chaise_block(.8, 1.0, lv=LV_GF)
    tx, ty = fx - 2.75, sy + 2.3
    carpet(sx + .1, sy + .75, fx - 1.12, sy + 3.75, z, RUGD, 'living rug', LV_GF)
    with frame(tx, ty, z, 0):
        marble_coffee_table(LV_GF, 1.7, 1.1)
        with frame(-.1, .12, .4, 20): open_book()
        with frame(.3, .12, .4, 0): rose_bouquet()
        with frame(-.5, -.485, .4, 0): ring_figure()
    with frame(xw0 + .38, yt - .72, z, 0): big_leaf_plant(1.75, lv=LV_GF, seed=2, spread=.7)
    with frame(xw1, 0, z, -90):                                                      # curtains either side of the garden window
        drapes(-(Y(196) + .02), -(Y(196) + .02) + .6, .02, CH - .03, seed=3, name='living curtain'); drapes(-Y(468), -(Y(468) - .55), .02, CH - .03, seed=4, name='living curtain')
    blk(LV_GF, xw0, yt - .5, xw1, yt); blk(LV_GF, sx, sy, sx + 2.1, sy + 1.04); blk(LV_GF, fx - 2.9, sy, xw1, sy + 1.06); blk(LV_GF, fx - 1.05, sy, xw1, sy + 3.5)
    blk(LV_GF, tx - .78, ty - .53, tx + .78, ty + .53); blk(LV_GF, xw0, yt - 1., xw0 + .6, yt)
    walk(LV_GF, xw0, Y(862) + .12, xw1, yt); walk(LV_GF, X(SW1), Y(862), xw0 + .1, Y(545)); walk_px(LV_GF, SW1, SB1, 470, SB2)
    probe('living', LV_GF, xw0, Y(862), z, xw1, yt, zc)


def crockery(x0, x1, h=2.6):
    """Tall walnut unit with amber-lit glass shelves over cupboards."""
    with item('crockery unit', 'furn', LV_GF):
        box(x0, -.42, 0, x1, 0, .86, WALK, bevel=.003); box(x0, -.42, .86, x0 + .18, 0, h, WALK); box(x1 - .05, -.42, .86, x1, 0, h, WALK); box(x0, -.42, h - .1, x1, 0, h, WALK)
        a, b = x0 + .18, x1 - .05; box(a, -.03, .86, b, 0, h - .1, AMBERG); box(a, -.42, .86, b, -.01, .88, INK); box((a + b) / 2 - .008, -.42, .88, (a + b) / 2 + .008, -.4, h - .1, INK)
        for k in range(3): box(a, -.4, 1.28 + k * .4, b, -.04, 1.295 + k * .4, WALK)
        for k in range(1, 3): c = x0 + (x1 - x0) * k / 3; box(c - .002, -.4215, .06, c + .002, -.41, .85, INK); box(c - .03, -.432, .66, c - .02, -.42, .78, INK)
        box(a + .004, -.414, .884, b - .004, -.408, h - .104, SMOKEG)
    with piece('crockery', 'decor') as it:
        it['shelf'] = True
        for k in range(4):
            zz = (.882, 1.296, 1.696, 2.096)[k]
            for i in range(5):
                x = a + .08 + i * (b - a - .16) / 4
                if k % 2: jar(x, -.2, zz, .14, .036, (AMBER, COTB, TEAK)[i % 3])
                else: lathe(x, -.2, zz, [(0, 0), (.03, 0), (.004, .01), (.004, .09), (.035, .12), (.038, .18), (.032, .21)] if i < 3 else [(0, 0), (.03, 0), (.06, .07), (.055, .07), (0, .01)], GLASSW if i < 3 else CERAMIC, 16)
    LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector(((a + b) / 2, -.22, h - .14))), 14, (.6, .2), (1, .62, .28), 'DOWN'))


def espresso():
    """Bean-to-cup espresso machine, 0.30 wide: back at y = 0, works toward -y. Steel body, hopper, group head, portafilter, steam wand."""
    ST = mat('brushedSteel', '#B9BBBD', .28, metal=1., gloss=.35); DK = mat('machineBlack', '#17181A', .35, gloss=.2); BEAN = mat('coffeeBean', '#2E1A10', .5)
    for x in (-.12, .12):
        for y in (-.27, -.04): cyl(x, y, 0, .014, .014, INK, 14)
    slab(rr(-.15, -.31, .15, -.005, .02), .012, .05, ST, .004)                                        # base
    box(-.135, -.3, .05, .135, -.13, .056, DK)
    for k in range(13): rod((-.126 + k * .021, -.296, .058), (-.126 + k * .021, -.136, .058), .0035, ST, segs=6)     # drip grille
    slab(rr(-.15, -.13, .15, -.005, .02), .05, .25, ST, .004); box(-.125, -.133, .075, .125, -.129, .235, DK)   # splash back
    slab(rr(-.15, -.27, .15, -.005, .024), .24, .345, ST, .008)                                      # head
    box(-.135, -.2735, .262, .135, -.268, .328, DK, bevel=.002)                                      # control fascia
    cyl_y(0, -.273, .295, -.279, .0255, ST, 36); cyl_y(0, -.279, .295, -.2795, .022, CERAMIC, 36); rod((0, -.2805, .295), (.012, -.2805, .309), .0012, INK, segs=5)    # pressure gauge
    for x in (-.105, -.072, -.04): cyl_y(x, -.273, .295, -.281, .0105, ST, 24); cyl_y(x, -.281, .295, -.2815, .0035, LEDW, 12)
    cyl_y(.085, -.273, .295, -.298, .021, ST, 32); box(.0835, -.2995, .3, .0865, -.297, .315, INK)    # dial
    cyl(0, -.205, .205, .242, .036, ST, 32); cyl(0, -.205, .188, .207, .04, DK, 32)                  # group head
    lathe(0, -.205, .158, [(0, 0), (.022, .0), (.034, .012), (.036, .03), (0, .03)], ST, 32)         # portafilter basket and spouts
    rod((0, -.235, .176), (0, -.268, .172), .008, ST); sweep([(0, -.262, .173), (0, -.3, .167), (0, -.355, .156)], lambda t: (.012 + .004 * t, .012 + .004 * t), WALK, up=(1, 0, 0), segs=12, n=5)
    for x in (-.012, .012): rod((x * .5, -.205, .16), (x, -.205, .142), .005, ST, .004)
    sweep([(.122, -.2, .25), (.128, -.235, .225), (.13, -.25, .16), (.135, -.275, .1)], (.0048, .0048), ST, up=(1, 0, 0), segs=10, n=6); blob(.1355, -.277, .096, .007, .007, .009, ST, segs=10, rings=6)     # steam wand
    cyl(-.075, -.12, .345, .36, .058, DK, 32); lathe(-.075, -.12, .36, [(.052, 0), (.068, .07), (.068, .085), (.065, .085), (.049, .0)], SMOKEG, 32); cyl(-.075, -.12, .362, .405, .052, BEAN, 28, r2=.06); cyl(-.075, -.12, .444, .452, .07, DK, 32)     # hopper with beans
    for k in range(26): a = k * 2.4; q = .052 * math.sqrt((k + .5) / 26); blob(-.075 + q * math.cos(a), -.12 + q * math.sin(a), .407, .006, .0042, .004, BEAN, segs=7, rings=4)
    for y in (-.23, -.03): rod((.02, y, .366), (.135, y, .366), .003, ST)                             # cup rail with two cups
    for x in (.02, .135): rod((x, -.23, .366), (x, -.03, .366), .003, ST); [rod((x, y, .343), (x, y, .366), .003, ST) for y in (-.23, -.03)]
    for y in (-.18, -.085): lathe(.078, y, .346, [(.026, .05), (.03, .05), (.034, .02), (.03, .0), (.026, .004), (.03, .02), (.026, .05)], CERAMIC, 24)
    with pose(0, -.205, .06):
        lathe(0, 0, .0, [(0, 0), (.018, 0), (.028, .02), (.031, .046), (.0285, .046), (.025, .02), (0, .006)], CERAMIC, 28); cyl(0, 0, .036, .0365, .0275, mat('coffee', '#2A160C', .2, gloss=.2), 24)
        sweep([(.029, 0, .04), (.045, 0, .037), (.044, 0, .022), (.026, 0, .016)], (.0026, .0026), CERAMIC, up=(0, 1, 0), segs=6, n=4)


def water_station():
    """Instant hot-water station: gloss black body, glass touch panel, steel spout, tray and tank window."""
    DK = mat('machineBlack', '#17181A', .35, gloss=.2)
    slab(rr(-.105, -.34, .105, -.005, .022), 0, .028, DK, .005); slab(rr(-.085, -.33, .085, -.15, .014), .028, .032, STEEL, .001)
    for k in range(9): box(-.072 + k * .017, -.318, .032, -.066 + k * .017, -.162, .0335, INK)
    slab(rr(-.105, -.145, .105, -.005, .022), .02, .3, DK, .005); slab(rr(-.105, -.32, .105, -.005, .026), .25, .43, DK, .01); box(-.107, -.11, .06, -.1045, -.04, .235, SMOKEG); box(-.106, -.146, .26, .106, -.1435, .263, GOLD)
    box(-.094, -.3225, .3, .094, -.319, .412, TV_BLACK, bevel=.002); picture('y', -.3235, -.088, .088, .33, .405, mat('waterPanel', '#FFFFFF', .3, tex='f_panel.jpg', emit='#FFFFFF', es=1., kind='emit'), facing=-1)
    for x in (-.032, .032): cyl(x, -.24, .222, .252, .016, STEEL, 24); cyl(x, -.24, .208, .222, .009, STEEL, 18)
    with pose(-.0, -.24, .033): lathe(0, 0, 0, [(0, 0), (.028, 0), (.034, .1), (.0315, .1), (.026, .006), (0, .006)], GLASSW, 24)


def ground_dining(z):
    zc = z + CH; x0, x1 = X(SW1) + IT / 2, X(RT) - WT / 2; y0, y1 = Y(862) + WT / 2, Y(545); yw = Y(862) + WT / 2
    false_ceiling(x0 + .04, y0, x1, y1, z, downs=[(x0 + .3, y0 + .6), (x1 - .22, y1 - .5), (x0 + .3, y1 - .4), (x1 - .22, y0 + 1.4)])
    tx, ty = x1 - 3.6, (y0 + y1) / 2 + .1
    box(tx - 1.45, ty - .68, zc + .17, tx + 1.45, ty + .68, zc + .199, WALN); box(tx - 1.37, ty - .6, zc + .163, tx + 1.37, ty + .6, zc + .172, MIRB)       # bronze ceiling panel
    with piece('hexagon joints', 'hang', seg=1.):
        s = .34
        for i in range(-3, 4):
            for j in range(-2, 3):
                cx, cy = tx + i * s * 1.5, ty + (j + (i % 2) * .5) * s * math.sqrt(3)
                for k in range(3):
                    a, b = math.radians(60 * k), math.radians(60 * k + 60); p = (cx + s * math.cos(a), cy + s * math.sin(a)); q = (cx + s * math.cos(b), cy + s * math.sin(b))
                    if all(abs(v[0] - tx) < 1.36 and abs(v[1] - ty) < .59 for v in (p, q)): rod((*p, zc + .162), (*q, zc + .162), .0022, GOLD, segs=4)
    with frame(tx, ty, z, 0):
        loop_pendant(CH + .163, CH - 1.02, lv=LV_GF)
        def _dining(lv):                                  # table, six chairs and the laid table (frame: table centre)
            dining_table(lv=lv)
            for s, r_ in ((-1, 180), (1, 0)):
                for k, dx in enumerate((-.68, 0, .68)):
                    with frame(dx, s * .62, 0, r_): round_back_chair(lv=lv)
                    with frame(dx, s * .33, .756, 0 if s < 0 else 180): place_setting()
            with frame(-.3, 0, .756): cotton_vase()
            with frame(.35, 0, .756): plant_box()
        lib.choices('dining', 'Dining', lambda b: b(LV_GF), _dining)
        seat('Dining', LV_GF, 0, -.66, .5, face=(0, 1))
    LIGHTS.append(('AREA', (tx, ty, zc - 1.06), 38, (1.5, .3), (1, .85, .68), 'DOWN')); blk(LV_GF, tx - 1.12, ty - .98, tx + 1.12, ty + .98)
    # front wall of the dining side: credenza under the window, crockery unit in the corner (local x runs toward -x)
    with frame(x1, yw, z, 180):
        crockery(.0, .98); w1 = 2.75
        with item('dining credenza', 'furn', LV_GF):
            box(.985, -.42, 0, w1, 0, .82, WALK, bevel=.003); box(.985, -.44, .82, w1 + .01, 0, .86, TGREYD, bevel=.003)
            for k in range(1, 3): c = .985 + (w1 - .985) * k / 3; box(c - .002, -.4215, .06, c + .002, -.41, .81, INK); box(c - .03, -.432, .62, c - .02, -.42, .74, INK)
        with frame(1.29, -.05, .86):
            with piece('espresso machine', 'decor') as it: it['shelf'] = True; espresso()
        with frame(1.665, -.27, .86, -8):
            with piece('tan handbag', 'decor') as it:
                it['shelf'] = True; soft(-.17, -.07, 0, .17, .07, .2, LEA_B, r=.05, puff=(0, .012, 0), div=(4, 2, 3))
                for y in (-.05, .05): sweep([(-.09, y, .18), (-.07, y, .29), (.07, y, .29), (.09, y, .18)], (.006, .006), WALN, segs=6, n=4, up=(0, 1, 0))
        boards([.985, .985 + (w1 - .985) / 3, .985 + (w1 - .985) * 2 / 3, w1], .87, 2.6, MIRB, d=.016, gap=.008, joint=GOLD)               # bronze mirror behind the credenza
        slats(w1 + .25, w1 + 2.15, .02, CH - .01, SLATG, pitch=.06, w=.036, back=WALK, name='dining slats', seg=.25); photo(w1 + .72, w1 + 1.68, 1.0, 2.25, 'f_art_hills', WALN, 'dining print', y=-.035)
    blk(LV_GF, x1 - 2.8, yw, x1, yw + .46)
    with frame(0, Y(865) + IT / 2, z, 180): photo(-MX(6.72), -MX(6.1), 1.0, 1.86, 'f_art_birds', INK, 'birds print')
    with frame(x1, 0, z, -90): drapes(-(Y(545) - .06), -(Y(545) - .7), .02, CH - .03, seed=8, name='dining curtain')


# ================================================================ kitchen
def kitchen(z):
    zc = z + CH; xa, xb = X(222) + IT / 2, X(497); fy = Y(FR) + WT / 2; ky = Y(865) - IT / 2; ox = X(455)
    false_ceiling(xa, fy, xb, ky, z, cove=.32, downs=[(xa + .16, fy + 1.2), (xa + .16, ky - 1.2), ((xa + xb) / 2, fy + .8), ((xa + xb) / 2, ky - .8)])
    service_rooms(z, X(L) + WT / 2, fy, X(222) - IT / 2, ky)
    # front run: local x = distance from the peninsula toward the end wall
    with frame(ox, fy, z, 180):
        Lr = ox - xa; us, uh, uw = Lr - .62, 1.45, .42                                          # sink, hob, water machine
        with item('kitchen base units', 'fixture', LV_GF, allow=('kitchen peninsula',)):
            box(0, -.54, 0, Lr, 0, .1, INK); n = 5; w = Lr / n
            for k in range(n):
                rows = ((.1, .345), (.35, .6), (.605, .86)) if k != 4 else ((.1, .345), (.35, .6))
                for a, b in rows: box(w * k + .002, -.6, a, w * (k + 1) - .002, 0 if k != 4 else -.0, b, KWAL, bevel=.002); box(w * k + w / 2 - .13, -.615, b - .022, w * k + w / 2 + .13, -.598, b - .002, INK, bevel=.002)
            box(w * 4 + .002, -.6, .605, Lr - .002, -.58, .86, KWAL, bevel=.002)
        with item('kitchen worktop', 'decor', LV_GF) as it:
            it['shelf'] = True; s0, s1 = us - .3, us + .3
            for a, b, c, e in ((0, s0, -.63, 0), (s1, Lr, -.63, 0), (s0, s1, -.63, -.52), (s0, s1, -.13, 0)): box(a, c, .86, b, e, .9, QUARTZB)
            box(s0 - .0, -.52, .66, s1, -.13, .67, INK);
            for a, b, c, e in ((s0, s0 + .008, -.52, -.13), (s1 - .008, s1, -.52, -.13), (s0, s1, -.52, -.512), (s0, s1, -.138, -.13)): box(a, c, .66, b, e, .899, INK)
        with piece('black kitchen tap', 'fixture', seg=1.): sweep([(us, -.07, .9), (us, -.07, 1.18), (us, -.1, 1.27), (us, -.18, 1.29), (us, -.25, 1.25), (us, -.26, 1.17)], (.012, .012), INK, up=(1, 0, 0), segs=10, n=5); cyl(us, -.07, .9, .92, .025, INK, 18); rod((us + .012, -.07, .97), (us + .07, -.07, 1.0), .006, INK)
        boards([0, .74, 1.48, 2.22, (2.22 + us - .42) / 2, us - .42], .9, 1.5, BACKSP, d=.014)
        box(us - .42, -.014, .9, Lr, 0, 1.04, BACKSP)
        with piece('gas hob', 'decor') as it:
            it['shelf'] = True; box(uh - .38, -.56, .9, uh + .38, -.1, .912, TV_BLACK, bevel=.003)
            for s in (-1, 1):
                x = uh + s * .19; cyl(x, -.3, .912, .925, .05, INK, 20); cyl(x, -.3, .925, .932, .032, STEEL, 18)
                for k in range(4): a = math.radians(45 + 90 * k); rod((x + .05 * math.cos(a), -.3 + .05 * math.sin(a), .945), (x + .13 * math.cos(a), -.3 + .13 * math.sin(a), .945), .006, INK); rod((x + .13 * math.cos(a), -.3 + .13 * math.sin(a), .912), (x + .13 * math.cos(a), -.3 + .13 * math.sin(a), .948), .006, INK)
                cyl(x - .05, -.52, .912, .93, .014, STEEL, 14)
            for k in range(14): a = 2 * math.pi * k / 14; rod((uh + .19 + .035 * math.cos(a), -.3 + .035 * math.sin(a), .93), (uh + .19 + .055 * math.cos(a), -.3 + .055 * math.sin(a), .945), .005, FLAME, .001, 5)
        with piece('steel casserole', 'decor', seg=1.) as it:
            it['shelf'] = True; x = uh - .19
            lathe(x, -.3, .951, [(0, 0), (.105, 0), (.112, .01), (.112, .125), (.118, .13), (.11, .135), (.06, .16), (0, .168)], STEEL, 36); cyl(x, -.3, 1.118, 1.13, .008, STEEL, 10)
            sweep([(x - .035, -.3, 1.12), (x - .03, -.3, 1.15), (x + .03, -.3, 1.15), (x + .035, -.3, 1.12)], (.005, .005), STEEL, up=(0, 1, 0), segs=6, n=4)
            for s in (-1, 1): sweep([(x + s * .11, -.33, 1.05), (x + s * .15, -.32, 1.06), (x + s * .15, -.28, 1.06), (x + s * .11, -.27, 1.05)], (.006, .006), STEEL, segs=6, n=4)
        with piece('water station', 'decor') as it:
            it['shelf'] = True
            with pose(uw, -.1, .9): water_station()
        # wall cabinets: lacquered doors, a smoked-glass display, the hood in the middle
        with item('kitchen wall units', 'hang'):
            ce = us - .46; box(0, -.36, 1.5, 1.02, 0, 1.53, TGREYD); box(0, -.36, 2.02, 1.02, 0, 2.04, TGREYD); box(0, -.03, 1.53, 1.02, 0, 2.02, KWAL); box(0, -.36, 1.53, .02, 0, 2.02, TGREYD); box(1.0, -.36, 1.53, 1.02, 0, 2.02, TGREYD)
            for a in (0, .5, 1.0): box(a, -.372, 1.5, a + .02, -.36, 2.04, INK)
            for zz in (1.5, 2.02): box(0, -.372, zz, 1.02, -.36, zz + .02, INK)
            box(.02, -.368, 1.52, 1.0, -.364, 2.02, SMOKEG); led(.04, .98, 2.005, 2.018, y=-.05, d=.02, m=LEDA); led(.04, ce - .04, 1.492, 1.5, y=-.04, d=.02, m=LEDA)
            box(1.02, -.36, 1.62, ce, 0, 2.04, TGREY); box(1.04, -.42, 1.55, ce - .02, 0, 1.62, TV_BLACK, bevel=.003); led(1.12, ce - .1, 1.546, 1.55, y=-.22, d=.04, m=LEDA)
            xs = [0, .5, 1.02, 1.02 + (ce - 1.02) / 2, ce]
            for a, b in zip(xs, xs[1:]): box(a + .0015, -.36, 2.043, b - .0015, 0, 2.7, TGREY, bevel=.0015)
            led(0, ce, 2.705, 2.715, y=-.06, d=.02, m=LEDA)
        LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector((.5, -.18, 1.995))), 10, (.85, .2), (1, .66, .34), 'DOWN'))
        with piece('kitchen jars', 'decor') as it:
            it['shelf'] = True
            for i in range(6): jar(.1 + i * .16, -.18, 1.531, .18 + .05 * ((i * 2) % 3), .055, (COTB, TEAK, PETALP)[i % 3])
        LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector((uh, -.22, 1.54))), 16, (.6, .1), (1, .52, .18), 'DOWN')); LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector((.5, -.1, 1.48))), 9, (.9, .04), (1, .56, .22), 'DOWN'))
    # right run on the lift wall: base units, worktop things, smoked wall cabinets, oven tower at the near end
    rw = X(437) - xa
    with frame(xa, ky, z, 0):
        with item('kitchen right units', 'fixture', LV_GF):
            box(0, -.5, 0, rw, 0, .08, INK); n = 5; w = rw / n
            for k in range(n): box(w * k + .0015, -.56, .08, w * (k + 1) - .0015, 0, .86, KWAL, bevel=.002); x = w * (k + (.92 if k % 2 == 0 else .08)); box(x - .007, -.574, .62, x + .007, -.558, .78, INK)
            box(0, -.59, .86, rw, 0, .9, QUARTZB, bevel=.003)
        with item('kitchen smoked units', 'hang'):
            box(0, -.34, 1.5, rw, 0, 1.53, TGREYD); box(0, -.34, 2.0, rw, 0, 2.03, TGREYD); box(0, -.012, 1.53, rw, 0, 2.0, KWAL); n = 4; LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector((rw / 2, -.17, 1.975))), 22, (rw - .2, .2), (1, .68, .36), 'DOWN'))
            for k in range(n + 1): x = (rw - .02) * k / n; box(x, -.352, 1.5, x + .02, -.338, 2.03, INK); box(x + .004, -.34, 1.53, x + .016, 0, 2.0, TGREYD)
            for zz in (1.5, 2.01): box(0, -.352, zz, rw, -.338, zz + .02, INK)
            box(.02, -.347, 1.52, rw - .02, -.343, 2.01, SMOKEG); led(.03, rw - .03, 1.985, 1.998, y=-.04, d=.02, m=LEDA); led(.03, rw - .03, 1.491, 1.5, y=-.04, d=.02, m=LEDA)
        with piece('kitchen jars', 'decor') as it:
            it['shelf'] = True
            for i in range(8): jar(.25 + i * .33, -.16, 1.531, .13 + .05 * ((i * 2) % 3), .05, (COTB, TEAK, AMBER)[i % 3])
        LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector((rw / 2, -.1, 1.48))), 18, (rw - .3, .04), (1, .6, .28), 'DOWN'))
        with piece('blender', 'decor') as it:
            it['shelf'] = True; cyl(.4, -.25, .9, 1.03, .075, INK, 24, r2=.06); lathe(.4, -.25, 1.03, [(.05, 0), (.07, .2)], GLASSW, 20); cyl(.4, -.25, 1.23, 1.26, .068, INK, 20)
        with frame(.95, -.1, .9):
            with piece('kitchen espresso machine', 'decor') as it: it['shelf'] = True; espresso()
        with piece('wine glasses', 'decor') as it:
            it['shelf'] = True
            for i in range(3): lathe(1.4 + i * .1, -.2 - .04 * (i % 2), .9, [(0, 0), (.032, .001), (.004, .008), (.004, .08), (.034, .12), (.036, .16), (.03, .2)], GLASSW, 18)
        with frame(1.95, -.25, .9): rose_bouquet(8, PETALP, .2, .1, 5, 'peach roses')
        with item('oven tower', 'fixture', LV_GF):
            a, b = rw + .004, xb - xa - .005; box(a, -.58, 0, b, 0, .08, INK); box(a, -.6, .08, b, 0, .72, TGREY, bevel=.002); box(a, -.58, .72, b, 0, 1.98, TGREYD); box(a, -.6, 1.984, b, 0, CH - .01, TGREY, bevel=.002)
            for zz in (.74, 1.36):
                box(a + .02, -.602, zz, b - .02, -.57, zz + .6, TV_BLACK, bevel=.003); box(a + .02, -.604, zz, b - .02, -.6, zz + .07, STEEL); box(a + .12, -.604, zz + .13, b - .12, -.601, zz + .4, WINB)
                tube([(a + .1, -.645, zz + .46), (b - .1, -.645, zz + .46)], .009, STEEL, 8)
                for c in (a + .12, b - .12): box(c - .006, -.645, zz + .453, c + .006, -.6, zz + .467, STEEL)
    # peninsula with lemons and a cup; slim stools on the entry side
    py0, py1 = fy, Y(985)
    with item('kitchen peninsula', 'table', LV_GF):
        box(ox + .004, py0, 0 + z, xb - .22, py1 - .03, z + .88, KWAL, bevel=.003); box(ox + .002, py0, z + .88, xb + .06, py1, z + .92, QUARTZB, bevel=.004)
    with frame((ox + xb) / 2, 0, z + .92):
        with frame(0, py1 - .4):
            with piece('lemon bowl', 'decor') as it:
                it['shelf'] = True; lathe(0, 0, 0, [(0, 0), (.06, 0), (.14, .05), (.17, .1), (.163, .1), (.13, .055), (.05, .012), (0, .012)], INK, 36)
                for k, (a, b, c) in enumerate(((-.06, 0, .07), (.05, .05, .07), (.04, -.06, .07), (0, .0, .115))): blob(a, b, c, .04, .034, .034, LEMON, seed=k, segs=14, rings=9)
            with piece('loose lemon', 'decor') as it: it['shelf'] = True; blob(-.08, .24, .034, .042, .034, .034, LEMON, segs=14, rings=9)
        with frame(.08, py1 - 1.0):
            with piece('peninsula cup', 'decor') as it: it['shelf'] = True; coffee_cup()
        for k in (0, 1):
            yy = py1 - .45 - k * .75; zz = CH - .92 - .75
            with piece('slim pendant', 'hang', seg=1.): rod((.08, yy, zz + .05), (.08, yy, CH - .92), .003, INK); cyl(.08, yy, zz, zz + .035, .11, INK, 28, r2=.03); cyl(.08, yy, zz - .004, zz, .09, LAMP, 24); cyl(.08, yy, CH - .94, CH - .92, .045, INK, 18)
            LIGHTS.append(('SPOT', tuple(lib._frame[-1] @ Vector((.08, yy, zz - .02))), 22, .04, (1, .82, .6), 100))
    blk(LV_GF, xa, fy, ox + .1, fy + .66); blk(LV_GF, xa, ky - .64, xb, ky); blk(LV_GF, ox - .02, py0, xb + .08, py1 + .02)
    walk(LV_GF, xa, fy + .6, xb + .1, ky - .55)
    probe('kitchen', LV_GF, xa, fy, z, xb, ky, zc)


def entry_hall(z):
    zc = z + CH; x0, x1 = X(497), X(712) - WT / 2; y0, y1 = Y(FR) + WT / 2, Y(865) - IT / 2
    false_ceiling(x0, y0, x1, y1, z, cove=.32, downs=[((x0 + x1) / 2, y0 + .16), ((x0 + x1) / 2, y1 - .16)])
    box(x0, Y(865) - IT / 2, z + 2.72, X(712) - WT / 2, Y(862) + WT / 2, zc + .25, PAINT)                                # beam over the opening to the dining side
    ya, yb = HALL_OPEN()                                                                                  # walnut lining round the wide opening to the drawing hall
    for x, r_ in ((x1, -90), (X(712) + WT / 2, 90)):
        with frame(x, 0, z, r_):
            for a, b in ((y0, ya - .1), (yb + .1, y1)): u, v = sorted((-a, -b) if r_ < 0 else (a, b)); slats(u + .004, v - .004, .012, CH - .01, WALN, pitch=.06, w=.036, back=WALK, name='entry slats')
    box(x1 - .02, ya - .1, z + .012, X(712) + WT / 2 + .02, ya + .012, z + 2.8, WALN, bevel=.003); box(x1 - .02, yb - .012, z + .012, X(712) + WT / 2 + .02, yb + .1, z + 2.8, WALN, bevel=.003); box(x1 - .02, ya - .1, z + 2.688, X(712) + WT / 2 + .02, yb + .1, z + 2.8, WALN, bevel=.003)
    with frame((X(622) + X(703)) / 2, y0, z, 180):
        w = (X(703) - X(622)) / 2 - .07
        with item('entry bench', 'furn', LV_GF): box(-w, -.4, 0, w, -.02, .06, INK); box(-w, -.42, .06, w, -.02, .36, WALK, bevel=.004)
        with piece('entry bench pad', 'decor') as it: it['shelf'] = True; soft(-w + .01, -.41, .36, w - .01, -.03, .43, VELT, r=.03, puff=(0, 0, .012), chan=(0, 8, .012), div=(8, 3, 1))
        seat('Entrance', LV_GF, 0, -.25, .43, face=(0, -1))
    carpet(X(525), y0 + .12, X(600), y0 + .7, z, RUGS, 'door mat', LV_GF, h=.01)
    walk(LV_GF, x0, y0, x1, Y(862) + WT / 2 + .1); probe('entry', LV_GF, x0, y0, z, x1, y1, zc)


def HALL_OPEN(): return Y(1136), Y(884)


def round_side_table(lv=None, h=.46):
    with piece('round side table', 'table', lv): cyl(0, 0, 0, .02, .16, BRONZS, 32); cyl(0, 0, .02, h - .03, .022, BRONZS, 16); cyl(0, 0, h - .03, h, .22, MARQ, 40)
    with frame(0, 0, h): twig_plant(.22, 4)


def service_rooms(z, x0, y0, x1, y1):
    """Behind the two kitchen doors: two plain rooms, left empty."""
    ym = (y0 + y1) / 2 + .02; zc = z + CH; Wh(PY(ym), L, 222, z, FF - SLAB)
    for a, b in ((y0, ym - IT / 2), (ym + IT / 2, y1)): flat_ceiling(x0, a, x1, b, z, downs=[((x0 + x1) / 2, (a + b) / 2)]); walk(LV_GF, x0, a, x1, b); LIGHTS.append(('POINT', ((x0 + x1) / 2, (a + b) / 2, z + CH - .35), 55, .15, (1, .9, .78), 0))


def drawing_hall(z):
    """The big drawing hall at the front: walnut and bronze feature wall, sofas round a black marble table, garden windows."""
    zc = z + CH; x0, x1 = X(712) + WT / 2, X(RT) - WT / 2; y0, y1 = Y(FR) + WT / 2, Y(862) - WT / 2; H = CH - .01; W = x1 - x0; cx = (x0 + x1) / 2 + .1; cy = y0 + (y1 - y0) * .5
    false_ceiling(x0, y0, x1, y1, z, downs=[(cx - 1.2, y0 + .22), (cx + 1.2, y0 + .22), (cx - 1.2, y1 - .22), (cx + 1.2, y1 - .22), (x1 - .22, cy), (x0 + .22, cy - .9), (x0 + .22, cy + .9)])
    box(cx - 1.25, cy - .85, zc + .17, cx + 1.25, cy + .85, zc + .199, WALN); box(cx - 1.17, cy - .77, zc + .163, cx + 1.17, cy + .77, zc + .172, MIRB)
    with frame(cx, cy, z): loop_pendant(CH + .163, CH - .85, L=1.6, lv=LV_GF)
    LIGHTS.append(('AREA', (cx, cy, zc - .9), 34, (1.4, .4), (1, .85, .68), 'DOWN'))
    with frame(0, y1, z, 0):                                                         # feature wall (shared with the dining side)
        a, b = cx - 1.25, cx + 1.25
        slats(x0 + .004, a - .09, .012, H, WALN, pitch=.06, w=.036, back=WALK, name='hall slats', seg=.25); slats(b + .09, x1 - .004, .012, H, WALN, pitch=.06, w=.036, back=WALK, name='hall slats', seg=.25)
        boards([a, a + 2.5 / 3, a + 5 / 3, b], .012, H, VEIN, d=.035, gap=.006, joint=GOLD)
        for s in (a - .05, b + .05): box(s - .022, -.045, .012, s + .022, 0, H, MIRB); led(s - .011, s + .011, .012, H, y=-.045, d=.006)
        photo(cx - .62, cx + .62, 1.02, 2.5, 'f_art_hall', WALN, 'hall print', y=-.037)
        for s in (-1, 1): squiggle_sconce(cx + s * 1.72, -.035, 1.75, flip=s); LIGHTS.append(('POINT', (cx + s * 1.72, y1 - .24, z + 1.75), 9, .08, (1, .84, .62), 0))
    def _hall_sofas(b):                                   # long sofa on the feature wall + the 2-seater by the window
        with frame(cx, y1 - .12, z, 0): b(2.9, 3, LV_GF, 'hall sofa', ((-.93, HOUND, 1), (-.45, VELB, 2), (.93, HOUND, 3)))
        with frame(x1 - .24, cy - .1, z, -90): b(2.1, 2, LV_GF, 'hall window sofa', ((-.5, VELB, 5),))
    def _hall_sofa(w, n, lv, name, cush):
        sofa_module(w, n, lv=lv, name=name)
        for dx, m, k in cush:
            with frame(dx, -.525, 0, (k - 2) * 2 if k < 4 else 0): cushion_at(0, 0, .47, .44, m, lean=13, t=.15, seed=k + 20)
    lib.choices('hall_sofa', 'Drawing hall', _hall_sofas, _hall_sofa)
    with frame(cx, y1 - .12, z, 0): seat('Drawing hall', LV_GF, 0, -.6, .46, face=(0, -1))
    def _hall_chairs(b):                                  # two lounge chairs with their backs to the front window
        for s in (-.52, .52):
            with frame(cx - .15 + s, y0 + .62, z, 180 + (9 if s < 0 else -9)): b(LV_GF)
    lib.choices('hall_chairs', 'Drawing hall', _hall_chairs, black_frame_chair)
    carpet(cx - 1.65, cy - 1.35, cx + 1.2, cy + 1.2, z, RUGD, 'hall rug', LV_GF)
    with frame(cx - .15, cy - .05, z, 0):
        marble_coffee_table(LV_GF, 1.5, 1.0)
        with frame(-.25, .05, .4, 15): open_book()
        with frame(.3, .08, .4, 0): rose_bouquet()
    with frame(x1 - .5, y1 - .55, z): round_side_table(LV_GF)
    with frame(x1 - .52, y0 + .52, z): big_leaf_plant(1.7, 9, 5, lv=LV_GF, spread=.6, name='hall plant')
    with frame(0, y0, z, 180): drapes(-X(850) - .5, -X(850) + .02, .02, H - .02, seed=31, name='hall curtain'); drapes(-X(735) - .02, -X(735) + .42, .02, H - .02, seed=32, name='hall curtain')
    with frame(x1, 0, z, -90): drapes(-Y(915) - .4, -Y(915) + .02, .02, H - .02, seed=33, name='hall curtain'); drapes(-Y(1100) - .02, -Y(1100) + .4, .02, H - .02, seed=34, name='hall curtain')
    walk(LV_GF, X(712) - .3, y0, x1, y1); probe('hall', LV_GF, x0, y0, z, x1, y1, zc)


# ================================================================ bedrooms
def strip_bath(name, x0, y0, x1, y1, z, lv, vanity_len=.8, shower=.95, door=0.):
    """Long narrow bathroom: shower at the far (+y) end, then WC and vanity in line on the outer wall (x0), aisle along x1."""
    zc = z + CH; sy = y1 - shower; box(x0, y0, z - .004, x1, y1, z + .004, BATH_FLOOR)
    flat_ceiling(x0, y0, x1, y1, z, downs=[((x0 + x1) / 2, (y0 + sy) / 2), ((x0 + x1) / 2, y1 - .5)]); walk(lv, x0 + .05, y0 + .05, x1 - .05, y1 - .05)
    for a in ((x0, y1 - .012, x1, y1), (x0, y0, x0 + .012, y1), (x1 - .012, max(sy, door), x1, y1)): box(a[0], a[1], z, a[2], a[3], zc, BATH_WALL)
    with item(f'{name} shower screen', 'fixture', lv): box(x0, sy - .006, z, x0 + .62, sy + .006, z + 2.05, GLASS); box(x0, sy - .012, z + 2.04, x0 + .62, sy + .012, z + 2.065, BRASS_B)
    with item(f'{name} shower', 'hang', lv): rain_shower((x0 + x1) / 2, y1 - .45, zc, wall_x=x0 + .012)
    linear_drain(x0 + .15, x1 - .15, y1 - .12, z + .004); wc = sy - .4; blockrect(lv, x0, wc - .22, x0 + .6, wc + .22)
    with frame(x0 + .012, wc, z + .07, 90):
        with item(f'{name} wc', 'fixture', lv) as rec: rec['wallmount'] = True; wc_wallhung(0, 0, 0)
    vy = wc - .3 - vanity_len / 2; blockrect(lv, x0, vy - vanity_len / 2, x0 + .53, vy + vanity_len / 2)
    with frame(x0 + .012, vy, 0, 90): _vanity(name, lv, z, vanity_len)
    with item(f'{name} bath mat', 'rug', lv): rbox(x1 - .62, sy - .5, z + .004, x1 - .12, sy - .08, z + .014, TERRY_S, .006)
    point((x0 + x1) / 2, (y0 + y1) / 2, zc - .3, 14); probe(name.replace(' ', '_'), lv, x0, y0, z, x1, y1, zc)


def guest_bedroom(z):
    zc = z + CH; x0, x1 = X(L) + WT / 2, X(460) - IT / 2; xp = X(223) + IT / 2; y0, y1 = Y(540) + IT / 2, Y(TOP) - WT / 2; ym = Y(360) + IT / 2
    false_ceiling(xp, y0, x1, y1, z, downs=[(xp + .25, y0 + 1.2), (x1 - .22, y0 + 1.2), (xp + .25, y1 - .22), (x1 - .22, y1 - .22)]); flat_ceiling(x0, ym, xp, y1, z, downs=[((x0 + xp) / 2, (ym + y1) / 2)])
    hx = 5.45
    with frame(0, y1, z, 0):
        box(x0, -.02, 1.18, x1, 0, CH, PLAST); slats(x0, x1, .0, 1.12, WALN, pitch=.05, w=.032, name='headboard slats', back=WALK); box(x0, -.075, 1.12, x1, 0, 1.145, WALN, bevel=.002); led(x0, x1, 1.146, 1.154, y=-.03, d=.02, m=LEDW)
        for x in (hx - 1.0, hx + 1.12, hx + 1.35): box(x - .006, -.026, 1.2, x + .006, -.018, CH, GOLD)
        LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector(((x0 + x1) / 2, -.05, 1.17))), 26, (x1 - x0, .03), (1, .7, .4), 'UP'))
        marble_disc(hx + .02, -.02, 2.02, .4)
        for dx, zz in ((-1.5, 1.22), (-1.3, 1.6), (1.3, 1.22), (1.5, 1.55)): rod_pendant(hx + dx, -.28, zz, CH)
        for s in (-1, 1): sockets(hx + s * 1.38, .82, -.036)
        with frame(hx, -.065):
            lib.choices('guest_bed', 'Guest bedroom', lambda b: b(LV_GF), bed_guest)
            def _gns(b):
                for s in (-1, 1):
                    with frame(s * 1.41, 0): b(-s, LV_GF)
            lib.choices('guest_ns', 'Guest bedroom', _gns, nightstand_guest)
        with frame(hx + 1.41, -.26, .545): mushroom_lamp()
        with frame(hx - 1.43, -.2, .545): twig_plant(.24, 2)
        with item('guest bedside books', 'decor') as rec: rec['shelf'] = True; book_stack(hx - 1.28, -.26, .545, n=2, seed=31)
        drapes(x0 + .02, x0 + .42, .02, CH - .03, COTTON, y=-.16, seed=9, name='guest curtain')
    with frame(1.95, y1 - .8, z): areca(1.5, lv=LV_GF)
    carpet(hx - 1.5, y1 - 3.15, hx + 1.5, y1 - .85, z, RUGA, 'guest rug', LV_GF)
    with frame(x1, 0, z, -90): photo(-(y1 - .95), -(y1 - 1.85), 1.0, 2.2, 'f_art_women', OAKL, 'women print')
    with frame(xp + 1.36, y0, z, 180):                                                    # wardrobe facing the bed: flat walnut doors
        with item('guest wardrobe', 'furn', LV_GF):
            for k in range(5): a = -1.25 + k * .5; box(a + .002, -.6, .06, a + .498, 0, 2.6, (WALN, PAINT_W)[0], bevel=.003); box(a + (.44 if k % 2 == 0 else .05), -.612, .9, a + (.452 if k % 2 == 0 else .062), -.6, 1.5, BRONZS)
            box(-1.25, -.56, 0, 1.25, 0, .06, INK)
    blk(LV_GF, xp + .1, y0, xp + 2.62, y0 + .62); blk(LV_GF, hx - 1.03, y1 - 2.22, hx + 1.03, y1); blk(LV_GF, hx - 1.75, y1 - .52, x1, y1); blk(LV_GF, 1.7, y1 - 1.1, 2.3, y1 - .5)
    walk(LV_GF, xp, y0, x1, y1); walk(LV_GF, x0 + .05, ym, xp + .1, y1); probe('guest', LV_GF, xp, y0, z, x1, y1, zc)
    with frame(5.4, y1 - 1.9, z, 0): pass
    strip_bath('guest bath', x0, y0, X(223) - IT / 2, Y(360) - IT / 2, z, LV_GF, .7, .85, door=Y(418) + .07)          # the stone stops at the door casing


def KDOOR(): return (Y(FR) + WT / 2 + Y(865) - IT / 2) / 2 + .02


def ground_floor():
    z = GF; H = FF - SLAB
    with zone('gf'):
        Wh(540, L, 460, z, H)                                                                            # guest suite | stair
        Wv(460, TOP, 540, z, H, ops=[dict(a=455, b=532, h=2.2, kind='open', face=-1, lv=LV_GF, name='Guest bedroom door')])          # guest | living
        Wv(223, 360, 540, z, H, ops=[dict(a=418, b=482, h=2.2, kind='open', face=1, hinge='a', lv=LV_GF, name='Guest bathroom door')]); Wh(360, L, 223, z, H)   # guest bath
        ux0, uy0, ux1, uy1 = X(SW0) + .02, Y(SB1) + .02, X(SW1) - .3, Y(SB0) - .02                       # lit pebble garden under the upper flight
        box(ux0, uy0, z, ux1, uy1, z + .06, PEBBLE); box(ux0, uy0, z, ux1, uy0 + .04, z + .1, WALNUT); box(ux1 - .04, uy0, z, ux1, uy1, z + .1, WALNUT)
        plant('calathea_orbifolia_01', (ux0 + ux1) / 2 + .3, (uy0 + uy1) / 2, z + .06, .75, pot=POT_D, pr=.2, ph=.35, fixed=True)
        LIGHTS.append(('UP', (ux1 - .7, (uy0 + uy1) / 2, z + .1), 25, .05, (1, .8, .55), 50))
        Wh(722, L, SW1, z, H); Wv(298, 722, 865, z, H); Wv(SW1, 722, 865, z, H, ops=[dict(a=742, b=845, h=LIFT_H, kind='gap')]); Wh(865, L, 497, z, H); Wv(222, 865, FR, z, H, ops=[dict(a=PY(c + .4), b=PY(c - .4), h=2.25, kind='open', mat=TANL, face=1, hinge=h_, lv=LV_GF, start=False, name=n_) for c, h_, n_ in ((KDOOR() - .56, 'a', 'Store door'), (KDOOR() + .56, 'b', 'Utility door'))])
        lift_door(z); lift_panels(z, SW1); stair_walls(z)
        for q in (R(L, TOP, 460, 360), R(223, 360, 460, 540)): box(q[0] + (.06 if q[0] > 3 else 0), q[1], z, q[2], q[3], z + .008, OAKF)          # oak boards in the guest room
        ground_living(z); ground_dining(z); kitchen(z); entry_hall(z); drawing_hall(z); guest_bedroom(z)
