"""Upper-floor rooms of the film: master bedroom, oak and green bedroom, home theatre. Same conventions as rooms.py."""
import rooms
from rooms import *          # noqa: F401,F403
from mathutils import Matrix

CREAM = mat('panelCream', '#D6CBBB', .5, gloss=.04)
TAUPEP = mat('panelTaupe', '#B3A392', .6)
DKWOOD = mat('cinemaWood', '#3E2A1C', .5, tex='walnut_veneer', look=True, tile=1.3, gloss=.05)
UPHOL = mat('cinemaPad', '#4A3B30', .7, tex='leather_soft_g.jpg', look=True, tile=.8)
CINEMA = mat('cinemaPicture', '#FFFFFF', .2, tex='f_cinema.jpg', emit='#FFFFFF', es=1.3, kind='emit')
CARPETB = mat('cinemaCarpet', '#3A2E26', 1., tex='rough_linen_g.jpg', look=True, tile=.6)
BLACKW = mat('cinemaCeil', '#1E1814', .95)
SLOT = mat('ledSlot', '#FFFFFF', .5, emit='#FFD9A0', es=9, kind='emit')
GREYC = mat('curtainGreige', '#A0907C', .95, tex='linen_soft_g.jpg', look=True, tile=.6)


def bind(g):
    rooms.bind(g); globals().update({k: g[k] for k in ('X', 'Y', 'R', 'Wh', 'Wv', 'walk_px', 'blk', 'WT', 'IT', 'CH', 'SLAB', 'GF', 'FF', 'SF', 'ROOF', 'LV_FF', 'LV_SF', 'L', 'RT', 'TOP', 'FR', 'LIFT_H', 'point', 'PY', 'MX', 'MY')})


def books_and_clock(x, y, z, seed=0):
    with item('bedside books', 'decor') as rec: rec['shelf'] = True; book_stack(x, y, z, n=2, seed=seed)


# ================================================================ master bedroom
def slot_ceiling(poly, z, zc, gap=.07):
    """Flat ceiling floating off the walls: a warm line of light runs along the top of every wall (poly: counter-clockwise)."""
    n = len(poly); box(min(p[0] for p in poly), min(p[1] for p in poly), zc + .12, max(p[0] for p in poly), max(p[1] for p in poly), zc + .14, kit.CEIL)
    xs = sorted({p[0] for p in poly}); ys = sorted({p[1] for p in poly})
    def inside(x, y):
        c = False
        for i in range(n):
            (a, b), (d, e) = poly[i], poly[(i + 1) % n]
            if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
        return c
    for a, b in zip(xs, xs[1:]):
        for c, e in zip(ys, ys[1:]):
            if not inside((a + b) / 2, (c + e) / 2): continue
            x0 = a + (0 if inside(a - .01, (c + e) / 2) else gap); x1 = b - (0 if inside(b + .01, (c + e) / 2) else gap); y0 = c + (0 if inside((a + b) / 2, c - .01) else gap); y1 = e - (0 if inside((a + b) / 2, e + .01) else gap)
            box(x0, y0, zc, x1, y1, zc + .03, kit.CEIL)
    for i in range(n):
        (a, b), (c, d) = poly[i], poly[(i + 1) % n]; L_ = math.hypot(c - a, d - b); ux, uy = (c - a) / L_, (d - b) / L_; nx, ny = -uy, ux      # inward normal
        with frame(a, b, 0, math.degrees(math.atan2(uy, ux))): box(.0, gap * .25, zc + .05, L_, gap * .8, zc + .062, SLOT)
        for k in range(max(1, round(L_ / 2.2))):
            m_ = max(1, round(L_ / 2.2)); t = (k + .5) / m_ * L_; LIGHTS.append(('AREA', (a + ux * t + nx * .05, b + uy * t + ny * .05, zc + .045), 3.6 * L_ / m_, (L_ / m_ if abs(ux) > .5 else .05, .05 if abs(ux) > .5 else L_ / m_), (1, .9, .76), 'DOWN'))


def master(z):
    """Measured off the film: every position below is metres from the bed's centre line on the headboard wall (y = 0)."""
    x0, x1 = X(282) + IT / 2, X(727) - WT / 2; y0, yr = Y(543) + IT / 2, Y(TOP) - WT / 2; yh = yr - 1.; hx = x1 - 4.559; zc = z + CH; xb, yb = 3.103, -1.717; HP = 2.387; HJ = .825
    slot_ceiling([(x0, y0), (x1, y0), (x1, yh + yb), (hx + xb, yh + yb), (hx + xb, yh), (x0, yh)], z, zc)
    for dx, dy in ((2.26, -.57), (-.6, -.75), (-2.9, -.8), (-2.9, -3.2), (-.2, -3.9), (2.4, -3.6), (3.6, -2.5)): kit.downlight(hx + dx, yh + dy, zc, 30)
    H_ = SF - SLAB
    # the headboard wall stands forward of the rear wall, the closet block steps into the room on the right
    box(x0, yh, z, hx + 2.162, yh + .1, H_, PAINT); box(hx + 2.162, yh, z + HP, hx + xb + .1, yh + .1, H_, PAINT)
    box(hx + xb, yh + yb, z, hx + xb + .1, yh, H_, PAINT); box(hx + xb + .1, yh + yb, z, x1, yh + yb + .1, H_, PAINT)
    for a, b, c, d in ((hx + xb - .014, yh + yb - .014, hx + xb, yh), (hx + xb - .014, yh + yb - .014, x1, yh + yb)): box(a, b, z, c, d, z + .1, OAKO, bevel=.002)
    # walk-in closet behind
    cx0 = hx + 1.2; box(cx0 - .1, yh + .1, z, cx0, yr, H_, PAINT); flat_ceiling(cx0, yh + .1, x1, yr, z, downs=[(hx + 2.5, yh + .55), (hx + 3.9, yh + .5)]); flat_ceiling(hx + xb + .1, yh + yb + .1, x1, yh + .1, z, downs=[(hx + 3.7, yh - .9)])
    with frame(x1, 0, z, -90):
        a, b = -yr + .03, -(yh + yb + .1) - .03
        with item('closet wardrobe', 'furn', LV_FF):
            box(a, -.5, 0, b, -.01, .06, INK); box(a, -.03, .06, b, -.01, 2.5, OAKO); box(a, -.5, 2.46, b, -.01, 2.5, OAKO); box(a, -.5, .06, b, -.01, .09, OAKO); n = 4
            for k in range(n + 1): c = a + (b - a - .025) * k / n; box(c, -.5, .06, c + .025, -.01, 2.5, OAKO)
            for k in (0, 3):
                for q in (.45, .85, 1.25, 1.65, 2.05): c = a + (b - a - .025) * k / n; box(c + .025, -.48, q, c + (b - a) / n, -.03, q + .02, OAKO)
            for k in (1, 2): c = a + (b - a - .025) * k / n; box(c + .025, -.28, 2.1, c + (b - a) / n, -.26, 2.12, BRONZS); box(c + .025, -.5, .09, c + (b - a) / n, -.03, .5, OAKL)
            led(a + .05, b - .05, 2.445, 2.458, y=-.05, d=.02)
        with piece('hanging clothes', 'decor') as it:
            it['shelf'] = True
            for k in (1, 2):
                c = a + (b - a - .025) * k / n + .06; w_ = (b - a) / n - .12
                for i in range(9): t = c + w_ * i / 8; soft(t - .018, -.46, .95 + .12 * ((i * 5) % 3) * .6, t + .018, -.08, 2.07, (CLOTH[i % len(CLOTH)], COTB, VELB, PAPER)[(i + k) % 4], r=.016, div=(1, 2, 3))
        with item('folded clothes', 'decor') as it:
            it['shelf'] = True
            for k in (0, 3):
                for j, q in enumerate((.47, .87, 1.27, 1.67)): c = a + (b - a - .025) * k / n + (b - a) / n / 2; [rbox(c - .14, -.4, q + i * .045, c + .14, -.1, q + i * .045 + .042, CLOTH[(i + j + k) % len(CLOTH)], .012) for i in range(3)]
    with frame(0, yh, z, 0):
        def pan(a, b, m=CREAM): a, b = sorted((a, b)); box(a + .002, -.035, .0, b - .002, -.0, HJ - .003, m); box(a + .002, -.035, HJ + .003, b - .002, -.0, HP, m)
        box(hx - 1.731, -.02, 0, hx + 1.731, 0, HP - .004, INK)
        for s in (-1, 1):
            P = lambda v: hx + s * v
            def strip(a, b): u, v = sorted((P(a), P(b))); box(u, -.04, 0, v, 0, HP, MIRB)
            pan(P(.688), P(.968)); u, v = sorted((P(.975), P(.998))); box(u, -.03, 0, v, -.02, HP, LEDW); pan(P(1.005), P(1.17)); strip(1.17, 1.227); pan(P(1.227), P(1.568)); strip(1.568, 1.63); pan(P(1.63), P(1.731))
            squiggle_sconce(P(1.4), -.035, 1.48, h=.67, flip=-s); LIGHTS.append(('POINT', (P(1.4), yh - .22, z + 1.55), 4, .08, (1, .84, .62), 0))
            LIGHTS.append(('AREA', (P(1.4), yh - .17, z + 1.15), 3.5, (.3, .06), (1, .7, .42), 'DOWN')); LIGHTS.append(('AREA', (P(.99), yh - .07, z + 1.25), 6, (.03, 2.2), (1, .82, .6), 'DOWN'))
        slats(hx - .688, hx + .688, .0, HP, SLATW, pitch=.0475, w=.039, back=SLATG, d=.014, name='master slats')
        boards([hx + 1.731, hx + 2.162], .0, HP, OAKO, d=.036, gap=.002); boards([hx - 2.67, hx - 2.2, hx - 1.731], .0, HP, OAKO, d=.036, gap=.003)
        photo(hx - .456, hx + .456, .963, 2.186, 'f_art_ginkgo', WALN, 'ginkgo print', y=-.035)
        with frame(hx, -.03):
            lib.choices('master_bed', 'Master bedroom', lambda b: b(LV_FF), lambda lv: lib.scaled((.86, 1., .8), bed_master, lv))
            def _mns(b):
                for s in (-1, 1):
                    with frame(s * 1.345, 0): b(LV_FF)
            lib.choices('master_ns', 'Master bedroom', _mns, lambda lv: lib.scaled((.95, 1., .745), nightstand_taupe, lv))
        zt = .4065
        with piece('bedside books', 'decor') as it:
            it['shelf'] = True; box(hx - 1.5, -.37, zt, hx - 1.14, -.13, zt + .028, PAPER, bevel=.003); box(hx - 1.48, -.36, zt + .029, hx - 1.16, -.14, zt + .055, COTTONW, bevel=.003); box(hx - 1.49, -.372, zt + .008, hx - 1.3, -.369, zt + .02, INK)
        with piece('bedside radio', 'decor') as it: it['shelf'] = True; rbox(hx - 1.45, -.33, zt + .056, hx - 1.22, -.2, zt + .155, INK, .006, 2); [cyl_y(hx - 1.36 + k * .02, -.33, zt + .13, -.332, .005, CERAMIC, 10) for k in range(5)]
        with frame(hx + 1.46, -.17, zt): twig_plant(.3, 6, leafl=.045)
        with piece('bedside sculpture', 'decor') as it: it['shelf'] = True; box(hx + 1.2, -.36, zt, hx + 1.42, -.2, zt + .022, PAPER, bevel=.002); blob(hx + 1.29, -.28, zt + .05, .028, .028, .03, INK); blob(hx + 1.3, -.28, zt + .1, .02, .02, .03, INK); blob(hx + 1.3, -.28, zt + .155, .03, .03, .03, CERAMIC)
    with frame(hx + xb, 0, z, 0):                                                   # closet door: hinged on the block side, lever toward the bed
        with lib.door_piece('Walk-in closet door', LV_FF, .935, HP - .012, -.004, yh - .016, .006, 180, swing=88, start=False): kit.door_leaf(.935, HP - .012, OAKO)
    with frame(hx + xb, 0, z, -90): photo(-(yh - .459), -(yh - 1.413), 1.113, 2.333, 'f_art_pods', WALN, 'pods print')
    with frame(x1, 0, z, -90):
        drapes(-(yh - 1.735), -(yh - 2.28), .02, HP, GREYC, y=-.09, seed=11, name='master curtain'); drapes(-(yh - 2.27), -(yh - 2.62), .02, HP + .02, SHEER, y=-.06, seed=13, name='master sheer'); drapes(-(y0 + .6), -(y0 + .04), .02, HP, GREYC, y=-.09, seed=12, name='master curtain')
    with frame(hx + 4.0, yh - 3.28, z, 218):
        lib._frame.append(lib._frame[-1] @ Matrix.Diagonal((1., .95, .85, 1.))); black_frame_chair(LV_FF); lib._frame.pop(); seat('Master bedroom', LV_FF, 0, -.4, .38, face=(0, -1))
    with frame(hx + 2.63, yh - 2.42, z, 6): lib._frame.append(lib._frame[-1] @ Matrix.Diagonal((.82, .95, .72, 1.))); tufted_ottoman(lv=LV_FF); lib._frame.pop()
    LIGHTS.append(('BEAM', (x1 + 1.5, yh - 4.05, z + 1.5), 95, (2.7, 1.8), (1, .86, .66), (165, 16)))
    LIGHTS.append(('DAY', (x1 - .14, yh - 3.65, z + 1.3), 330, (2.1, 2.2), (1, .97, .92), 180)); LIGHTS.append(('DAY', (hx + .2, y0 + .25, z + 1.9), 60, (4., 1.2), (1, .95, .88), 90))
    carpet(hx - .94, yh - 2.62, hx + 1.28, yh - .86, z, RUGS, 'master rug', LV_FF, h=.022)
    with frame(x0 + .55, yh - .6, z): big_leaf_plant(1.7, 9, 14, lv=LV_FF, spread=.6, name='master plant')
    blk(LV_FF, hx - 1., yh - 2.25, hx + 1., yh); blk(LV_FF, hx - 1.65, yh - .5, hx + 1.65, yh)


# ================================================================ oak and green bedroom
def desk_niche(x0, x1):
    """Oak-framed slatted niche: floating desk, glass-front lit cabinet above."""
    for a, b, c, e in ((x0, x0 + .12, .012, 2.5), (x1 - .06, x1, .012, 2.5), (x0, x1, 2.4, 2.5), (x0, x1, .012, .2)): box(a, -.05, c, b, 0, e, OAKL, bevel=.002)
    slats(x0 + .12, x1 - .06, .2, 2.4, SLATW, pitch=.05, w=.032, back=SLATG, name='desk slats')
    with piece('floating desk', 'table', LV_SF) as it: it['wallmount'] = True; slab(rr(x0 + .02, -.58, x1 - .01, -.035, (.005, .005, .005, .1)), .7, .84, OAKL, .004)
    with item('desk cabinet', 'hang'):
        a, b = x0 + .1, x1 - .01; box(a, -.34, 1.95, b, -.035, 1.97, OAKL); box(a, -.34, 2.33, b, -.035, 2.36, OAKL); box(a, -.34, 1.95, a + .03, -.035, 2.36, OAKL); box(b - .03, -.34, 1.95, b, -.035, 2.36, OAKL); box(a, -.05, 1.97, b, -.035, 2.33, OAKO)
        for c in (a, (a + b) / 2 - .01, b - .02): box(c, -.352, 1.95, c + .02, -.34, 2.36, INK)
        for c in (1.95, 2.34): box(a, -.352, c, b, -.34, c + .02, INK)
        box(a + .02, -.348, 1.97, b - .02, -.344, 2.34, SMOKEG); led(a + .05, b - .05, 2.318, 2.329, y=-.08, d=.03)
    with piece('desk cabinet objects', 'decor') as it: it['shelf'] = True; vase_set(a + .22, -.18, 1.972, 1); lathe(b - .25, -.18, 1.972, [(0, 0), (.05, 0), (.08, .04), (.07, .07), (0, .05)], INK, 22)
    LIGHTS.append(('AREA', tuple(lib._frame[-1] @ Vector(((a + b) / 2, -.2, 1.94))), 8, (.8, .1), (1, .8, .55), 'DOWN'))
    with frame((x0 + x1) / 2 + .02, -.04, .84): desk_items()


def oak_tv_wall(x0, x1):
    H = CH - .01; f = .16; cx = (x0 + x1) / 2
    for a, b, c, e in ((x0, x0 + f, .012, H), (x1 - f, x1, .012, H), (x0 + f, x1 - f, H - .2, H), (x0 + f, x1 - f, .012, .2)): box(a, -.05, c, b, 0, e, OAKL, bevel=.002)
    slats(x0 + f, x1 - f, .2, H - .2, SLATW, pitch=.05, w=.032, back=SLATG, name='tv slats')
    with item('oak tv console', 'furn', LV_SF) as it:
        it['wallmount'] = True; a, b = x0 + .08, x1 - .02; box(a, -.46, .36, b, -.035, .6, OAKL, bevel=.004); box(a - .01, -.47, .6, b + .01, -.035, .625, OAKL, bevel=.003)
        for k in range(1, 4): c = a + (b - a) * k / 4; box(c - .002, -.4615, .37, c + .002, -.45, .6, INK)
    with item('oak tv', 'hang'): box(cx - .93, -.09, .84, cx + .93, -.045, 1.885, TV_BLACK, bevel=.006)
    with item('oak shelf', 'hang'): box(x0 + .3, -.26, 1.98, x1 - .3, -.035, 2.025, OAKL, bevel=.003)
    with piece('shelf objects', 'decor') as it:
        it['shelf'] = True; z = 2.025; a, b = x0 + .42, x1 - .42
        for i in range(5): w = .035; box(a + i * .04, -.23, z, a + i * .04 + w, -.07, z + .26 + .03 * (i % 2), (PAPER, INK, PAPER, PAPER, INK)[i], bevel=.002)
        for i in range(4): box(b - .16 + i * .038, -.22, z, b - .128 + i * .038, -.08, z + .2 + .02 * (i % 3), (INK, PAPER, INK, PAPER)[i], bevel=.002)
        x = a + .52; blob(x, -.14, z + .3, .065, .06, .068, CERAMIC, segs=18, rings=12); blob(x, -.14, z + .16, .045, .04, .07, CERAMIC, segs=14); sweep([(x - .03, -.15, z + .1), (x - .07, -.2, z + .12), (x - .075, -.22, z + .02)], (.018, .018), CERAMIC, segs=8); sweep([(x + .03, -.15, z + .1), (x + .07, -.2, z + .12), (x + .075, -.22, z + .02)], (.018, .018), CERAMIC, segs=8); sweep([(x + .04, -.14, z + .2), (x + .085, -.18, z + .17), (x + .05, -.19, z + .26)], (.012, .012), CERAMIC, segs=8)
        x = cx + .12; cyl_y(x, -.12, z + .11, -.15, .11, WALN, 32); cyl_y(x + .12, -.16, z + .09, -.19, .09, CERAMIC, 32); cyl_y(x + .12, -.19, z + .09, -.192, .025, INK, 18)
        lathe(b - .4, -.14, z, [(0, 0), (.025, 0), (.006, .02), (.006, .07), (.035, .1), (.04, .16), (.03, .19), (0, .17)], WALK, 20)
    with frame(x1 - .28, -.25, .625): twig_plant(.36, 8)
    with piece('console books', 'decor') as it: it['shelf'] = True; [box(x0 + .25, -.36, .626 + k * .03, x0 + .55, -.14, .654 + k * .03, PAPER if k % 2 == 0 else CLOTH[2], bevel=.002) for k in range(2)]; blob(x0 + .4, -.25, .715, .06, .035, .03, CERAMIC, segs=14)


def bedroom3(z):
    zc = z + CH; x0, x1 = X(195) + IT / 2, X(607) - WT / 2; y0, y1 = Y(543) + IT / 2, Y(TOP) - WT / 2; hx = x0 + 3.35; H = CH - .01
    false_ceiling(x0, y0, x1, y1, z, downs=[(x0 + .22, y0 + 1.5), (x1 - .22, y0 + 1.5), (x0 + 1.6, y0 + .22), (x1 - 1.6, y1 - .22), (x1 - .22, y1 - .5)])
    with frame(0, y1, z, 0):
        a, b = hx - 2.02, hx + 2.02; xs = [a, a + .2, hx - .99, hx + .99, b - .16, b]
        boards(xs, .012, 1.16, OAKO, d=.045, gap=.012); box(a, -.05, 1.16, b, 0, 1.175, OAKO); led(a, hx - 1., 1.13, 1.138, y=-.046, d=.01); led(hx + 1., b, 1.13, 1.138, y=-.046, d=.01)
        boards([a, a + .55, hx - 1.02], 1.175, H, TAUPEP, d=.03); slats(hx - 1.02, hx - .55, 1.175, H, SLATG, pitch=.05, w=.028, d=.03, name='headboard slats'); boards([hx - .55, hx + .7], 1.175, H, TAUPEP, d=.03); slats(hx + .7, hx + 1.35, 1.175, H, SLATG, pitch=.05, w=.028, d=.03, name='headboard slats'); boards([hx + 1.35, b], 1.175, H, TAUPEP, d=.03)
        photo(hx - .34, hx + .42, 1.5, 2.5, 'f_art_storks', INK, 'storks print', y=-.03)
        def _oak_ns(s, lv):                               # frame: headboard wall at bed centre
            with piece('oak floating nightstand', 'furn', lv) as it:
                it['wallmount'] = True; p, q = sorted((s * 1.02, s * 1.78)); box(p, -.46, .32, q, -.045, .5, OAKO, bevel=.005); box(p + .004, -.462, .5, q - .004, -.045, .515, OAKO, bevel=.003)
        def _oak_ns_at(b):
            with frame(hx, 0): b(-1, LV_SF); b(1, LV_SF)
        lib.choices('bed3_ns', 'Bedroom 3', _oak_ns_at, _oak_ns)
        for s in (-1, 1):
            sockets(hx + s * 1.36, .82, -.045); cone_pendant(hx + s * 1.36, -.3, 1.28, CH); LIGHTS.append(('AREA', (hx + s * 1.45, y1 - .09, z + 1.12), 9, (.8, .03), (1, .66, .34), 'DOWN'))
        with piece('bedside tray', 'decor') as it:
            it['shelf'] = True; x = hx - 1.22; cyl(x, -.27, .516, .524, .12, INK, 28); box(x - .0, -.32, .524, x + .1, -.22, .64, INK, bevel=.01); cyl(x + .05, -.27, .64, .67, .02, INK, 14); [rod((x + .05, -.27, .66), (x + .05 + .07 * math.cos(k * 1.3), -.27 + .05 * math.sin(k * 1.3), .82 + .03 * (k % 3)), .0018, INK, segs=4) for k in range(6)]
            lathe(x - .06, -.28, .524, [(0, 0), (.025, 0), (.028, .05), (0, .05)], GOLD, 16); box(hx - 1.7, -.36, .516, hx - 1.48, -.2, .54, PAPER, bevel=.002); cyl(hx - 1.6, -.28, .54, .63, .05, LAMP, 24)
        books_and_clock(hx + 1.4, -.27, .516, 71)
        with frame(hx, -.05): lib.choices('bed3_bed', 'Bedroom 3', lambda b: b(LV_SF), bed_oak)
        drapes(x0 + .02, x0 + .45, .02, H, seed=21, name='bed3 curtain'); drapes(b + .03, b + .33, .02, H, seed=22, name='bed3 curtain'); drapes(b + .34, x1 - .33, .02, H, SHEER, y=-.07, seed=23, name='bed3 sheer'); drapes(x1 - .32, x1 - .02, .02, H, seed=24, name='bed3 curtain')
    carpet(hx - 1.5, y1 - 3.3, hx + 1.75, y1 - 1.0, z, RUGA, 'bed3 rug', LV_SF)
    with frame(x1, 0, z, -90):
        with frame(-(y1 - 1.22), -.05): green_sofa(lv=LV_SF); seat('Bedroom 3', LV_SF, 0, -.45, .46, face=(0, -1))
        photo(-(y1 - .75), -(y1 - 1.7), 1.12, 2.4, 'f_art_women', OAKL, 'women print')
    with frame(0, y0, z, 180):
        desk_niche(-x1 + .005, -x1 + 1.5); oak_tv_wall(-X(432), -(x0 + .95))
        with frame(-x1 + .72, -.71, 0, 180):
            with piece('green desk chair', 'under', LV_SF):
                soft(-.25, -.25, .4, .25, .22, .48, VELG, r=.04, puff=(0, 0, .018), div=(4, 4, 1)); sweep([(-.26, -.14, .64), (-.28, .06, .7), (-.18, .25, .78), (0, .3, .8), (.18, .25, .78), (.28, .06, .7), (.26, -.14, .64)], lambda t: (.022, .03 + .07 * math.sin(math.pi * t)), VELG, segs=12, n=6)
                for s in (-1, 1): rod((s * .23, -.2, .64), (s * .25, -.25, 0), .017, OAKL, .01); rod((s * .2, .2, .7), (s * .24, .28, 0), .017, OAKL, .01)
    with frame(x0 + .72, y1 - .85, z, 0): green_lounger(LV_SF)
    with frame(x0 + .36, y0 + .36, z, 0): big_leaf_plant(1.55, 9, 7, lv=LV_SF, spread=.42, name='bed3 plant')
    blk(LV_SF, hx - 1.0, y1 - 2.25, hx + 1.0, y1); blk(LV_SF, hx - 1.8, y1 - .5, hx + 1.8, y1); blk(LV_SF, x1 - .93, y1 - 2.2, x1, y1 - .24); blk(LV_SF, x0 + .3, y1 - 2.2, x0 + 1.1, y1 - .8)
    blk(LV_SF, x0 + .95, y0, X(432), y0 + .48); blk(LV_SF, x1 - 1.5, y0, x1, y0 + .6); blk(LV_SF, x0, y0, x0 + .65, y0 + .65)
    walk(LV_SF, x0, y0, x1, y1); probe('bed3', LV_SF, x0, y0, z, x1, y1, zc)
    bx0, bx1 = X(L) + WT / 2, X(195) - IT / 2; strip_bath('bed3 bath', bx0, y0, bx1, y1, z, LV_SF, 1.2)
    with frame(bx0 + .012, y0 + .72, z, 90):                                          # dressing cupboard inside the bathroom lobby
        with item('bed3 dressing', 'furn', LV_SF):
            for k in range(2): a = -.68 + k * .68; box(a + .002, -.5, .0, a + .678, 0, 2.5, OAKL, bevel=.003); box(a + (.62 if k == 0 else .05), -.512, .9, a + (.632 if k == 0 else .062), -.5, 1.4, INK)
    blk(LV_SF, bx0, y0, bx0 + .53, y0 + 1.42)


# ================================================================ home theatre
def padded_panel(w, h, seed=0):
    """Leather wall panel: eight upright rolls, broken at staggered heights, seam across the middle (wall y = 0)."""
    r = random.Random(seed)
    with piece('padded wall panel', 'hang', seg=.6):
        box(-w / 2 - .03, -.025, 0, w / 2 + .03, 0, h, DKWOOD); n = 8; c = w / n
        for k in range(n):
            for z0 in (.03, h / 2):
                cut = z0 + (h / 2 - .03) * (.36, 1., .62, 1., .3, 1., .7, .42)[(k + seed * 3 + (3 if z0 > 1 else 0)) % 8]
                for a, b in ((z0, cut), (cut, z0 + h / 2 - .03)):
                    if b - a > .05: soft(-w / 2 + c * k + .001, -.075, a + .001, -w / 2 + c * (k + 1) - .001, -.02, b - .001, UPHOL, r=.026, puff=(0, .006, 0), div=(1, 1, 4), band=2)


def theatre(z):
    zc = z + CH; x0, x1 = X(L) + WT / 2, X(607) - WT / 2; y0, y1 = Y(FR) + WT / 2, Y(865) - IT / 2; H = CH - .01; W = y1 - y0; ym = (y0 + y1) / 2
    box(x0, y0, zc, x1, y1, zc + .02, BLACKW)
    for a, b, c, e in ((x0, y0, x1, y0 + .3), (x0, y1 - .3, x1, y1), (x1 - .3, y0 + .3, x1, y1 - .3)): box(a, b, zc - .14, c, e, zc, BLACKW)
    for a, b, c, e in ((x0, y0 + .3, x1 - .3, y0 + .315), (x0, y1 - .315, x1 - .3, y1 - .3), (x1 - .315, y0 + .315, x1 - .3, y1 - .315)): box(a, b, zc - .1, c, e, zc - .085, LEDW)
    box(x0, y0, z, x1, y1, z + .006, CARPETB)
    # screen wall
    with frame(x0, 0, z, 90):
        box(y0, -.02, .012, y1, 0, H, DKWOOD); a, b = ym - 1.82, ym + 1.82; box(a - .03, -.05, .56, b + .03, -.02, .59 + 2.1, BRONZS, bevel=.004)
        picture('y', -.052, a, b, .59, .59 + 2.05, CINEMA, facing=-1)
        with item('theatre cabinet', 'furn', LV_SF) as it:
            it['wallmount'] = True; box(y0 + .02, -.4, .14, y1 - .02, -.02, .46, DKWOOD, bevel=.004)
            for k in range(1, 5): c = y0 + W * k / 5; box(c - .002, -.4015, .15, c + .002, -.39, .455, INK)
            led(y0 + .1, y1 - .1, .126, .138, y=-.1, d=.02)
    LIGHTS.append(('AREA', (x0 + .5, ym, z + 1.7), 55, (3., 1.6), (.86, .93, 1.), 'DOWN')) if False else LIGHTS.append(('POINT', (x0 + .9, ym, z + 1.7), 55, .5, (.86, .93, 1.), 0))
    LIGHTS.append(('AREA', ((x0 + x1) / 2 + .6, ym, zc - .16), 110, (x1 - x0 - 1.8, W - 1.2), (1, .82, .62), 'DOWN'))       # dimmed house lights: enough to see the seats
    # side walls: dark wood, padded panels between glowing strips
    def side(u0, u1, cs, strips, pw=.95):
        box(u0, -.02, .012, u1, 0, H, DKWOOD)
        for k, c in enumerate(cs):
            with frame(c, -.02, .32): padded_panel(pw, 2.3, k + int(abs(u0)))
        for s in strips:
            box(s - .02, -.03, .012, s + .02, -.02, H, LEDW)
            LIGHTS.append(('POINT', tuple(lib._frame[-1] @ Vector((s, -.16, 1.5))), 14, .05, (1, .74, .44), 0))
    PC = [x0 + 2.15 + k * 1.8 for k in range(4)]; SC = [x0 + 1.25 + k * 1.8 for k in range(5) if x0 + 1.25 + k * 1.8 < x1 - .1]
    with frame(0, y0, z, 180): side(-x1, -x0, [-c for c in PC], [-c for c in SC], 1.15)
    with frame(0, y1, z, 0): side(x0, X(524) - .07, PC[:3], SC[:4], 1.15); box(X(600) + .07, -.02, .012, x1, 0, H, DKWOOD); box(X(524) - .07, -.02, 2.27, X(600) + .07, 0, H, DKWOOD)
    with frame(x1, 0, z, -90): side(-y1, -y0, (-(ym + 1.25), -(ym - 1.25)), (-ym + .0,), 1.15)
    # three rows of two recliner pairs with an aisle in the middle; carpet tiers with lit edges
    xs = tuple(x1 - 1.6 - 1.75 * k for k in (2, 1, 0)); hs = (0, .18, .36); k_ = .92
    for i, (xb, dz) in enumerate(zip(xs, hs)):
        if dz:
            a = xs[i - 1] + .08; b = xb + .08
            box(a, y0 + .02, z, b, y1 - .02, z + dz, CARPETB); box(a - .012, y0 + .1, z + dz - .05, a, y1 - .1, z + dz - .035, LEDW); LIGHTS.append(('AREA', (a - .05, ym, z + dz - .03), 5, (.03, W - .4), (1, .72, .4), 'DOWN'))
        for s in (-1, 1):
            with frame(xb, ym + s * (W / 2 - .32 - .85 * k_), z + dz, -90):
                if i == 1 and s > 0: seat('Home theatre', LV_SF, .35, -.5, .5, face=(0, -1))
            blk(LV_SF, xb - 1.15, ym + s * (W / 2 - .32 - .85 * k_) - .8, xb, ym + s * (W / 2 - .32 - .85 * k_) + .8)
    def _recliners(bld):                                  # six pairs on the tiers; the outer seat of each pair opens toward the wall
        for i, (xb, dz) in enumerate(zip(xs, hs)):
            for s in (-1, 1):
                with frame(xb, ym + s * (W / 2 - .32 - .85 * k_), z + dz, -90):
                    n = len(lib.ITEMS); bld(s if i != 1 else -s, LV_SF)
                    for it in lib.ITEMS[n:]: it['wallmount'] = True
    lib.choices('theatre', 'Home theatre', _recliners, lambda o, lv: lib.scaled((k_, k_, k_), recliner_pair, o, lv))
    b = xs[2] + .08; box(b, y0 + .02, z, b + .32, y1 - .02, z + .18, CARPETB); box(b + .32, y0 + .1, z + .13, b + .332, y1 - .1, z + .145, LEDW)                  # step down to the door
    walk(LV_SF, x0 + .4, y0 + .05, x1 - .03, y1 - .03); probe('theatre', LV_SF, x0, y0, z, x1, y1, zc)
