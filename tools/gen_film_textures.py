"""Textures for the film-matched rooms (blender/rooms.py): marbles, rugs, fabrics, wall art. Plain Python.

python tools/gen_film_textures.py      -> assets_src/gen/f_*.jpg
Art pieces are drawn here from scratch (same subject, colours and composition as the film's frames).
"""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

G = Path(__file__).resolve().parents[1] / 'assets_src' / 'gen'
rng = np.random.default_rng(7)


def noise(n, beta=2., seed=0, sx=1., sy=1.):
    """Tileable 1/f^beta noise in 0..1; sx, sy stretch it."""
    r = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[None, :] * n * sx; fy = np.fft.fftfreq(n)[:, None] * n * sy
    f = np.sqrt(fx ** 2 + fy ** 2); f[0, 0] = 1
    z = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * f ** (-beta / 2)).real
    z = (z - z.mean()) / z.std()
    return np.clip(z * .18 + .5, 0, 1)


def col(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def mix(a, b, t): return a + (b - a) * np.clip(t, 0, 1)[..., None]
def save(name, a, q=88):
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.convert('RGB').save(G / name, quality=q, optimize=True); print(name, im.size, (G / name).stat().st_size // 1024, 'KB')


def crack_lines(n, seed, count, length, width, jitter=.5, branch=.35, ang=None):
    """Marble veins as wandering, branching cracks (wraps at the edges). Returns a 0..1 mask."""
    r = random.Random(seed); im = Image.new('L', (n * 2, n * 2)); d = ImageDraw.Draw(im); q = n * 2
    def walk(x, y, a, L, w, depth):
        a0 = a; pts = [(x, y)]; step = q / 90
        for i in range(int(L * 90)):
            a += r.gauss(0, jitter * .55) + (a0 - a) * .18
            if r.random() < .05: a += r.choice((-1, 1)) * .8
            x += math.cos(a) * step; y += math.sin(a) * step; pts.append((x, y))
            if depth < 3 and r.random() < branch * .12: walk(x, y, a + r.choice((-1, 1)) * r.uniform(.5, 1.2), L * r.uniform(.2, .5), w * .6, depth + 1)
        m = len(pts)
        for i in range(m - 1):
            t = i / m; v = int(255 * min(1, 4 * t, 4 * (1 - t)) * r.uniform(.45, 1)); ww = max(1, round(w * q / 1024 * (.5 + abs(math.sin(i * .37 + seed))) * (1 - .5 * t)))
            for ox in (-q, 0, q):
                for oy in (-q, 0, q):
                    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                    if -20 < x0 + ox < q + 20 and -20 < y0 + oy < q + 20: d.line([(x0 + ox, y0 + oy), (x1 + ox, y1 + oy)], fill=v, width=ww)
    for _ in range(count): walk(r.random() * q, r.random() * q, r.uniform(0, 6.28) if ang is None else ang + r.gauss(0, .35), length * r.uniform(.5, 1.2), width, 0)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)).resize((n, n), Image.LANCZOS), float) / 255


def cells(n, seed, k):
    """Distance to the nearest edge of warped Voronoi cells (tileable): the broken-glass web of emperador marble."""
    r = np.random.default_rng(seed); P = r.random((k, 2)) * n; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    xx = xx + (noise(n, 6., seed + 1) - .5) * n * .25; yy = yy + (noise(n, 6., seed + 2) - .5) * n * .25
    d1 = np.full((n, n), 1e9, np.float32); d2 = d1.copy()
    for px, py in P:
        dx = np.abs(xx - px) % n; dx = np.minimum(dx, n - dx); dy = np.abs(yy - py) % n; dy = np.minimum(dy, n - dy); e = np.hypot(dx, dy)
        d2 = np.where(e < d1, d1, np.minimum(d2, e)); d1 = np.minimum(d1, e)
    return d2 - d1


# ---------------------------------------------------------------- marbles
def floor_marble():
    """Polished cream-white slabs with sparse broken brown-gold veins, 2 x 2 slabs, hairline dark joints."""
    n = 2048; h = n // 2; out = np.zeros((n, n, 3))
    for k in range(4):
        v = crack_lines(h, 11 + k * 7, 5, .75, 2.2, .75, .7); v2 = crack_lines(h, 12 + k * 7, 8, .5, 1., .8, .5)
        fade = np.clip((noise(h, 2.6, 90 + k) - .38) * 5, .12, 1); v, v2 = v * fade, v2 * fade
        halo = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), float) / 255
        a = mix(np.ones((h, h, 1)) * col('#F0EAE3'), col('#E5DDD4'), (noise(h, 2.8, 60 + k) - .35) * 1.2)
        a = mix(a, col('#CDB08E'), halo * 3.4); a = mix(a, col('#6E4A30'), np.clip(v * 1.7, 0, 1)); a = mix(a, col('#93785F'), np.clip(v2 * 1.2, 0, 1))
        y, x = divmod(k, 2); out[y * h:(y + 1) * h, x * h:(x + 1) * h] = a
    for p in (0, h): out[p:p + 3] = col('#8C8378'); out[:, p:p + 3] = col('#8C8378')
    save('f_marble_floor.jpg', out, 86)


def dark_marbles():
    n = 1024
    a = mix(np.ones((n, n, 1)) * col('#2F2018'), col('#5A3E2C'), noise(n, 2.4, 3) * 1.2 - .2)        # emperador dark
    a = mix(a, col('#8A664B'), np.clip(noise(n, 4., 4) - .52, 0, 1) * 1.6)
    for sd, k, w, c, t in ((5, 60, 5., '#DCC3A6', .9), (6, 210, 2.4, '#B08D6E', .75), (7, 26, 3., '#EBDCC8', .7)):
        a = mix(a, col(c), np.exp(-(cells(n, sd, k) / w) ** 1.1) * t * np.clip((noise(n, 5., sd + 20) - .35) * 3, 0, 1))
    save('f_emperador.jpg', a)
    a = mix(np.ones((n, n, 1)) * col('#0D0D0E'), col('#1C1B1B'), noise(n, 2.4, 13))                      # black, gold-white veins
    a = mix(a, col('#D9C3A2'), crack_lines(n, 14, 5, 1.1, 2.6, .5, .6)); a = mix(a, col('#8C7A66'), crack_lines(n, 16, 10, .6, 1.2, .6, .6) * .7)
    save('f_marquina.jpg', a)
    z = noise(n, 2.6, 21, sx=.35, sy=3.2); fine = noise(n, 1.4, 22, sx=.2, sy=6.)                             # grey wood-vein marble tile
    a = mix(np.ones((n, n, 1)) * col('#837A72'), col('#A79D93'), z * 1.5 - .25); a = mix(a, col('#675F58'), (fine - .55) * 2.2)
    for p in (0, n // 2): a[p:p + 3] = col('#5A534D')
    a[:n // 2, 0:3] = col('#5A534D'); a[n // 2:, n // 2:n // 2 + 3] = col('#5A534D')
    save('f_woodvein.jpg', a)
    base = np.ones((n, n, 1)) * col('#CDBFAC'); sp = rng.random((n, n))                                # speckled quartz worktop
    sp = np.asarray(Image.fromarray((sp * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), float) / 255; sp = (sp - sp.mean()) / sp.std()
    a = mix(base, col('#A68F74'), (sp - 1.3) * .9); a = mix(a, col('#EFE7DA'), (-sp - 1.3) * .9); a = mix(a, col('#C2B19B'), noise(n, 2., 33) - .3)
    save('f_quartz.jpg', a)
    a = mix(np.ones((n, n, 1)) * col('#A2907F'), col('#86766A'), noise(n, 2.1, 41) * 1.4 - .2); a = mix(a, col('#B7A594'), (noise(n, 1.7, 42) - .55) * 1.6)
    save('f_taupe_plaster.jpg', a)


# ---------------------------------------------------------------- fabrics + rugs
def fabrics():
    hb = np.array([list(r) for r in ('11110000', '11110000', '11110000', '11110000', '11110001', '11110010', '11110100', '11111000')]).astype(int)
    # houndstooth: 4 dark / 4 light threads in a 2/2 twill
    N = 8; pat = np.zeros((N, N), int)
    for i in range(N):
        for j in range(N):
            warp = (j % 8) < 4; weft = (i % 8) < 4; pat[i, j] = warp if ((i - j) % 4) < 2 else weft
    reps, px = 8, 8
    a = np.kron(np.tile(pat, (reps, reps)), np.ones((px, px)))[..., None]
    a = a * col('#23211F') + (1 - a) * col('#E9E2D7'); n = a.shape[0]
    a *= (1 + .16 * (rng.random((n, n)) - .5) + .06 * np.sin(np.arange(n) * math.pi / 2)[None, :])[..., None]
    save('f_houndstooth.jpg', a)
    n = 512                                                                                            # window-pane plaid + stripes
    th = (1 + .05 * np.sin(np.arange(n) * 1.57)[None, :] + .05 * np.sin(np.arange(n) * 1.57)[:, None])[..., None]
    a = np.ones((n, n, 1)) * col('#E4DACB'); g = n // 4
    for p in range(0, n, g): a[p:p + 5] = col('#9A8C78'); a[:, p:p + 5] = a[:, p:p + 5] * .72
    save('f_plaid.jpg', a * th)
    a = np.ones((n, n, 1)) * col('#E6DCCC')
    for p in (40, 62, 84, 300, 322, 344): a[p:p + 7] = col('#A39683')
    save('f_stripe_throw.jpg', a * th)
    y, x = np.mgrid[0:n, 0:n]; k = np.abs(np.sin(x * math.pi / 32)) * np.abs(np.sin(y * math.pi / 32 + (x // 32 % 2) * 1.57))      # chunky knit, dark blue-grey
    save('f_knit.jpg', mix(np.ones((n, n, 1)) * col('#2E333B'), col('#6D7580'), k))
    n = 1024                                                                                           # rugs (one image per rug)
    str_ = noise(n, 1.5, 70, sx=.25, sy=5.); pat = noise(n, 2.4, 71); pile = rng.random((n, n))
    a = mix(np.ones((n, n, 1)) * col('#453C3A'), col('#8B7E79'), str_ * 1.5 - .4); a = mix(a, col('#332C2B'), (pat - .5) * 2.4)
    save('f_rug_dark.jpg', a * (.9 + .2 * pile)[..., None])
    wx = (noise(n, 4.5, 72) - .5) * 260; wy = (noise(n, 4.5, 74) - .5) * 260; yy, xx = np.mgrid[0:n, 0:n]
    base_ = noise(n, 4.2, 76, sx=1.5, sy=.7); m = base_[(yy + wy).astype(int) % n, (xx + wx).astype(int) % n]; m = m * .93 + noise(n, 2.2, 73) * .07; m = (m - np.median(m)) / (m.std() * 8) + .5
    a = np.ones((n, n, 1)) * col('#CFC8BE'); a = mix(a, col('#A59C93'), (m - .5) * 14); a = mix(a, col('#5B514A'), (m - .56) * 22); a = mix(a, col('#B9B0A5'), (m - .61) * 20)
    a = mix(a, col('#E2DCD3'), (.42 - m) * 12)
    save('f_rug_abstract.jpg', a * (.91 + .18 * pile)[..., None])
    a = np.ones((n, n, 1)) * col('#A9A199') * (.62 + .62 * np.asarray(Image.fromarray((pile * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), float) / 255)[..., None]
    save('f_rug_shag.jpg', np.clip(a * 1.45, 0, 244) * (.9 + .2 * noise(n, 1.8, 75))[..., None])


# ---------------------------------------------------------------- wall art
S = 2
def canvas(w, h, bg):
    im = Image.new('RGB', (w * S, h * S), bg); return im, ImageDraw.Draw(im)


def grain(im, amt=14, seed=0):
    a = np.asarray(im, float); r = np.random.default_rng(seed)
    return Image.fromarray(np.clip(a + r.normal(size=a.shape[:2])[..., None] * amt, 0, 255).astype(np.uint8))


def fan(d, cx, cy, R, ang, spread, base, dark, light, n=46, seed=0):
    """A ginkgo-like fan flower: many narrow petals from one point, scalloped rim, fine ribs."""
    r = random.Random(seed); cx, cy, R = cx * S, cy * S, R * S
    for i in range(n):
        t = (i + .5) / n; a = math.radians(ang + spread * (t - .5)); da = math.radians(spread / n * .75)
        ln = R * (1 - .16 * abs(2 * t - 1) ** 2) * (1 - .09 * abs(math.sin(t * math.pi * 5.5))) * r.uniform(.96, 1.03)
        u = r.random(); c = tuple(int(base[k] + (light[k] - base[k]) * u * .8) for k in range(3)) if i % 2 else tuple(int(base[k] + (dark[k] - base[k]) * u * .7) for k in range(3))
        p = [(cx, cy)] + [(cx + ln * f * math.cos(a + s * da), cy - ln * f * math.sin(a + s * da)) for f, s in ((.6, -.8), (.94, -1), (1, 0), (.94, 1), (.6, .8))]
        d.polygon(p, fill=c); d.line([(cx, cy), (cx + ln * .97 * math.cos(a - da), cy - ln * .97 * math.sin(a - da))], fill=dark, width=S)


def stem(d, pts, c, w=3):
    P = [np.array(p, float) * S for p in pts]; out = []
    for t in np.linspace(0, 1, 40): out.append(tuple((1 - t) ** 2 * P[0] + 2 * t * (1 - t) * P[1] + t * t * P[2]))
    d.line(out, fill=c, width=w * S // 2, joint='curve')


def art_ginkgo():
    W, H = 760, 1120; a = mix(np.ones((H * S, W * S, 1)) * col('#BFA47A'), col('#D2BC94'), np.asarray(Image.fromarray((noise(1024, 1.7, 81) * 255).astype(np.uint8)).resize((W * S, H * S)), float) / 255 * 1.5 - .2)
    im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); r = random.Random(4)
    for _ in range(900): x, y = r.random() * W * S, r.random() * H * S; d.ellipse([x, y, x + 3, y + 3], fill=(226, 206, 158))
    br, cr, wh = ((166, 102, 42), (96, 52, 18), (206, 146, 74)), ((214, 176, 112), (150, 104, 50), (242, 218, 170)), ((232, 222, 204), (176, 156, 126), (252, 248, 240))
    F = [(446, 295, 195, 78, 150, cr), (565, 432, 172, 65, 130, wh), (335, 607, 258, 118, 132, br), (530, 700, 222, 84, 150, cr), (500, 873, 220, 90, 132, br), (296, 937, 232, 100, 155, wh), (565, 1073, 188, 88, 155, wh)]          # tips and sizes measured off the film
    for x, y, R, an, sp, c in F: stem(d, [(x, y), (x + (430 - x) * .2, y + 200), (430 + (x - 430) * .35, H + 20)], (74, 48, 26), 5)
    for k, (x, y, R, an, sp, (b, dk, lt)) in enumerate(F): fan(d, x, y, R, an, sp, b, dk, lt, seed=k)
    save('f_art_ginkgo.jpg', grain(im.resize((W, H), Image.LANCZOS), 5))


def f_oak_floor():
    """Oak boards 15 cm wide, random lengths, each cut from a different part of the veneer scan, fine dark seams (2.4 m tile)."""
    n = 2048; src = np.asarray(Image.open(Path(__file__).resolve().parents[1] / 'assets_src/tex/oak_veneer_01/diffuse.jpg').convert('RGB').resize((2048, 2048)), float); src = src.transpose(1, 0, 2) if np.abs(np.diff(src.mean(2), axis=1)).mean() > np.abs(np.diff(src.mean(2), axis=0)).mean() else src
    g = src.mean(2); g = (g - g.mean()) / max(1., g.std()); r = random.Random(12); out = np.zeros((n, n, 3)); rows = 16; h = n // rows; base = np.array((192, 154, 114.))
    for k in range(rows):
        x = -r.randint(0, 900)
        while x < n:
            L_ = r.randint(850, 1500); yy = r.randint(0, 2047 - h); xx = r.randint(0, 2047); t = 1 + r.uniform(-.1, .09); w = base * t * np.array((1, 1 + r.uniform(-.015, .015), 1 + r.uniform(-.04, .04)))
            a, b = max(0, x), min(n, x + L_)
            if b > a:
                ix = (np.arange(a, b) - x + xx) % 2048; out[k * h:(k + 1) * h, a:b] = w[None, None] * (1 + .075 * np.clip(g[yy:yy + h][:, ix], -2.6, 2.6))[..., None]
                if x >= 0: out[k * h:(k + 1) * h, a:a + 3] *= .62
            x += L_
        out[k * h:k * h + 3] *= .62; out[k * h + 3:k * h + 5] *= 1.05
    save('f_oak_floor.jpg', out)


def f_travertine():
    """Vein-cut travertine, 1.2 x 0.6 m slabs with fine joints, each slab from another part of the block (2.4 m tile)."""
    n = 2048; big = noise(n, 1.9, 301, sx=.12, sy=3.2); fine = noise(n, 1.2, 302, sx=.2, sy=5.); pit = noise(n, 1., 303, sx=.5, sy=1.4); r = random.Random(7); out = np.zeros((n, n, 3))
    nz = lambda a: (a - a.mean()) / (a.std() + 1e-6); big, fine, pit = nz(big), nz(fine), nz(pit)
    for j in range(4):
        for i in range(-1, 2):
            x0 = i * 1024 + (512 if j % 2 else 0); y0 = j * 512; xs = np.arange(max(0, x0), min(n, x0 + 1024)); ys = np.arange(y0, y0 + 512)
            if not len(xs): continue
            dx, dy = r.randint(0, n), r.randint(0, n); ix = np.ix_((ys + dy) % n, (xs + dx) % n); v = .55 * big[ix] + .35 * fine[ix]; c = np.array((212, 198, 178.)) * (1 + r.uniform(-.035, .035)) * (1 + .055 * v)[..., None]
            c -= np.array((4, 9, 16.)) * np.clip(v, 0, 2)[..., None]; c *= (1 - .16 * np.clip((pit[ix] - 1.7) * 2, 0, 1))[..., None]
            c[:3] *= .6; c[:, :3] = c[:, :3] * (.6 if x0 >= 0 else 1); out[np.ix_(ys, xs)] = c
    save('f_travertine.jpg', out)


def f_render():
    """Fine-grained warm-white facade render: almost even, with the slight unevenness of a trowelled wall (3 m tile)."""
    n = 1024; rng_ = np.random.default_rng(8); g = np.asarray(Image.fromarray((rng_.random((n, n)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), float) / 255; g = (g - g.mean()) / g.std(); w = noise(n, 2.4, 61) - .5
    save('f_render.jpg', np.clip(np.array((240, 235, 226.)) * (1 + .012 * g + .035 * w)[..., None], 0, 255))


def f_asphalt():
    """Worn tarmac: pale stone chips in dark binder, faint tyre-polished bands and stains (4 m tile)."""
    n = 1024; rng_ = np.random.default_rng(5); chip = rng_.random((n, n)); chip = np.asarray(Image.fromarray((chip * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)), float) / 255; chip = (chip - chip.mean()) / chip.std(); st = noise(n, 2.2, 41)
    save('f_asphalt.jpg', np.clip(np.array((92, 91, 89.)) * (1 + .17 * chip + .3 * (st - .5))[..., None], 0, 255))


def wash(im, poly, c, alpha, blur=2., edge=0, seed=0):
    """A watercolour patch: soft edge, uneven pigment, darker rim."""
    m = Image.new('L', im.size); ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in poly], fill=255)
    k = np.asarray(m.filter(ImageFilter.GaussianBlur(blur * S)), float) / 255; inner = np.asarray(m.filter(ImageFilter.GaussianBlur(9 * S)), float) / 255
    h, w = k.shape; g = np.asarray(Image.fromarray((noise(512, 3., seed) * 255).astype(np.uint8)).resize((w, h)), float) / 255
    t = k * alpha * (.72 + .56 * g) * (1 + edge * np.clip(1 - inner, 0, 1) * 1.5)
    a = np.asarray(im, float); return Image.fromarray((a + (np.array(c, float) - a) * np.clip(t, 0, 1)[..., None]).astype(np.uint8))


def oval(x, y, rx, ry, rot=0, wob=.05, seed=0):
    r = random.Random(seed); p1, p2 = r.random() * 6, r.random() * 6; out = []
    for k in range(72):
        t = 2 * math.pi * k / 72; q = 1 + wob * math.sin(2 * t + p1) + wob * .6 * math.sin(3 * t + p2); a, b = rx * q * math.cos(t), ry * q * math.sin(t)
        out.append((x + a * math.cos(rot) - b * math.sin(rot), y + a * math.sin(rot) + b * math.cos(rot)))
    return out


def art_pods():
    W, H = 720, 1000; im, d = canvas(W, H, (203, 181, 156))
    for k, (x, y, rx, ry, c, al) in enumerate(((215, 755, 112, 118, (243, 236, 224), .85), (405, 775, 128, 112, (216, 166, 92), .62), (330, 640, 112, 100, (184, 106, 34), .85), (505, 530, 112, 118, (244, 239, 230), .85), (480, 380, 88, 82, (242, 228, 206), .75), (340, 425, 84, 74, (224, 184, 124), .65), (430, 640, 100, 92, (222, 176, 110), .45))):
        im = wash(im, oval(x, y, rx, ry, 0, .035, k), c, al, 2.2, .12, 60 + k)
    d = ImageDraw.Draw(im); ink = (66, 48, 40)
    stem(d, [(385, 935), (325, 800), (350, 640)], ink, 11); stem(d, [(350, 640), (400, 480), (345, 250)], ink, 7)
    pods = ((345, 225, 1.05), (285, 330, .85), (345, 325, .8), (405, 325, .95), (440, 345, .8), (355, 450, .85), (215, 540, 1.1), (165, 535, .8), (330, 545, .9), (430, 520, .95), (485, 515, 1.), (490, 730, .85), (275, 745, .9))
    for x, y, q in pods: j = (350 + (x - 350) * .12, min(800, y + 130)); stem(d, [j, (x * .7 + j[0] * .3, y + 70), (x, y + 20)], ink, 4)
    for k, (x, y, q) in enumerate(pods):                 # seed pods: layered see-through petals with fine veins
        for i, (dx, dy, rx, ry, ro) in enumerate(((-14, 4, 24, 32, .5), (14, 4, 24, 32, -.5), (0, -2, 22, 34, 0))): im = wash(im, oval(x + dx * q, y + dy * q, rx * q, ry * q, ro, .06, k * 3 + i), (92, 80, 80), .46, 1.1, .5, 80 + i)
        d = ImageDraw.Draw(im)
        for i in (-2, -1, 0, 1, 2): stem(d, [(x, y + 28 * q), (x + i * 10 * q, y), (x + i * 7 * q, y - 26 * q)], (74, 62, 62), 1)
    save('f_art_pods.jpg', grain(im.resize((W, H), Image.LANCZOS), 4))


def art_hall():
    """Large abstract for the drawing hall: overlapping stone shapes, ink arcs and a gold sun."""
    W, H = 760, 1000; im, d = canvas(W, H, (214, 203, 187))
    for k, (x, y, rx, ry, ro, c, al) in enumerate(((250, 640, 230, 300, .2, (122, 104, 88), .8), (520, 720, 200, 250, -.25, (72, 60, 52), .85), (430, 430, 190, 170, .5, (176, 150, 122), .8), (210, 330, 120, 150, -.3, (58, 84, 122), .75), (560, 250, 92, 92, 0, (196, 150, 74), .95))): im = wash(im, oval(x, y, rx, ry, ro, .07, k + 3), c, al, 2.4, .2, 90 + k)
    d = ImageDraw.Draw(im)
    for k in range(7): d.arc([(120 + k * 16) * S, (420 + k * 18) * S, (660 - k * 16) * S, (1180 - k * 18) * S], 188, 352, fill=(40, 34, 30) if k % 3 else (196, 150, 74), width=(5 if k % 3 else 7) * S // 2)
    stem(d, [(80, 900), (380, 780), (700, 890)], (196, 150, 74), 8); save('f_art_hall.jpg', grain(im.resize((W, H), Image.LANCZOS), 5))


def art_hills():
    """Layered hills at dusk for the dining wall."""
    W, H = 760, 1000; im, d = canvas(W, H, (226, 212, 192)); im = wash(im, oval(500, 300, 105, 105, 0, .01, 1), (206, 138, 66), .92, 1.5, .1, 31)
    for k, (y, c) in enumerate(((470, (196, 176, 152)), (560, (164, 138, 112)), (660, (122, 102, 88)), (760, (74, 88, 108)), (860, (48, 46, 50)))):
        p = [(x, y + 60 * math.sin(x / (150 + 23 * k) + k * 1.9) + 24 * math.sin(x / 57. + k)) for x in range(-20, W + 40, 12)]; im = wash(im, p + [(W + 40, H + 40), (-20, H + 40)], c, .95, 1.2, .25, 40 + k)
    save('f_art_hills.jpg', grain(im.resize((W, H), Image.LANCZOS), 5))


def bird(d, x, y, s, flip, c, beak=(176, 156, 138)):
    """Perched thrush silhouette about 1.0 x 1.0 units, feet at (0, 0), facing +x."""
    f = -1 if flip else 1; T = lambda p: [((x + f * a * s) * S, (y - b * s) * S) for a, b in p]
    body = [(-.95, .12), (-.52, .30), (-.40, .55), (-.14, .78), (.10, .88), (.16, 1.06), (.32, 1.14), (.46, 1.07), (.50, .95), (.47, .80), (.50, .60), (.42, .36), (.22, .20), (-.05, .14), (-.36, .13), (-.62, .04), (-.98, -.02)]
    P = [np.array(p) for p in body]; sm = []
    for i in range(len(P)):                                            # Chaikin smoothing, twice
        a, b = P[i], P[(i + 1) % len(P)]; sm += [a * .75 + b * .25, a * .25 + b * .75]
    d.polygon(T(sm), fill=c); d.polygon(T([(.48, 1.02), (.72, .98), (.49, .92)]), fill=beak)
    cx, cy = (x + f * .36 * s) * S, (y - 1.02 * s) * S; e = .022 * s * S; d.ellipse([cx - e, cy - e, cx + e, cy + e], fill=(240, 232, 222))
    for a in (.08, .2): d.line(T([(a, .18), (a + .03, -.02)]), fill=c, width=max(2, int(.03 * s * S)))
    for k in range(3): d.line(T([(-.34 + k * .12, .42 - k * .03), (-.02 + k * .1, .3 - k * .02)]), fill=(118, 94, 82), width=2)


def art_birds():
    W, H = 760, 1000; im, d = canvas(W, H, (240, 232, 223)); c = (72, 48, 37); n = 10; w = 21
    tops = [590, 590, 590, 590, 350, 350, 350, 350, 800, 800]
    for i in range(n):                                                 # stripes fall straight, then sweep out along the floor like a train
        x = 168 + i * 44; side = (i - 4.6) / 5.4; R = 60 + 210 * abs(side) ** .8; y0 = 975 - R * .62 - 60 * abs(side); pts = [(x, tops[i]), (x, y0)]
        for t in np.linspace(0, 1, 40): a = t * math.pi / 2; pts.append((x + math.copysign(1, side) * (1 - math.cos(a)) * R * 1.5 * abs(side) ** .5, y0 + math.sin(a) * (985 - y0)))
        if abs(side) > .35: pts.append((pts[-1][0] + math.copysign(400, side), 990))
        d.line([(a * S, b * S) for a, b in pts], fill=c, width=w * S, joint='curve')
    d.rectangle([0, 966 * S, W * S, H * S], fill=(240, 232, 223))
    bird(d, 425, 350, 185, True, c); bird(d, 250, 590, 200, False, c); bird(d, 565, 800, 175, False, c)
    save('f_art_birds.jpg', grain(im.resize((W, H), Image.LANCZOS), 3))


def art_women():
    """Three women in straw hats and white trousers leaning on a low white wall, seen from behind; wide white mat."""
    W, H = 800, 1080; im, d = canvas(W, H, (245, 241, 235)); m = 84; B = H - m - 16
    def G(y0, y1, c0, c1):
        for y in range(int(y0 * S), int(y1 * S)): t = (y / S - y0) / (y1 - y0); d.line([(m * S, y), ((W - m) * S, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)))
    G(m, 470, (186, 190, 192), (206, 204, 199)); G(470, 700, (184, 175, 164), (168, 158, 146)); G(700, 890, (192, 183, 171), (158, 147, 135)); G(890, B, (176, 112, 74), (146, 86, 54))
    d.polygon([(q[0] * S, q[1] * S) for q in ((m, 430), (W - m, 490), (W - m, 516), (m, 456))], fill=(210, 203, 192)); d.polygon([(q[0] * S, q[1] * S) for q in ((m, 690), (W - m, 655), (W - m, 680), (m, 714))], fill=(216, 209, 198))
    sk, sk2, wh, sh = (92, 54, 36), (58, 33, 23), (247, 242, 233), (205, 194, 180)
    def fig(x, y, k, pose):
        nonlocal im
        F = lambda P: [(x + a * k, y + b * k) for a, b in P]
        def smooth(P):
            P = [np.array(q, float) for q in P]
            P = [P[i] + (P[(i + 1) % len(P)] - P[i]) * t for i in range(len(P)) for t in (0, .3, .7)]           # keep corners: shoulders, hems
            for _ in range(3): P = [v for i in range(len(P)) for v in (P[i] * .75 + P[(i + 1) % len(P)] * .25, P[i] * .25 + P[(i + 1) % len(P)] * .75)]
            return [tuple(q) for q in P]
        def paint(P, c, dark, sd, al=1.):
            q = smooth(F(P)); im = wash(globals_['im'], q, c, al * .99, .7, 0, sd); lo = min(p[0] for p in q); hi = max(p[0] for p in q); w_ = hi - lo
            mk = Image.new('L', im.size); ImageDraw.Draw(mk).polygon([(a * S, b * S) for a, b in q], fill=255); mk = np.asarray(mk.filter(ImageFilter.GaussianBlur(S)), float) / 255
            xx = (np.arange(im.size[0]) / S - lo) / w_; t = np.clip((xx - .45) * 1.5, 0, 1)[None, :] * mk * .75; a = np.asarray(im, float); globals_['im'] = Image.fromarray((a + (np.array(dark, float) - a) * t[..., None]).astype(np.uint8))
        globals_ = {'im': im}
        for i, (P, c, dk) in enumerate(pose): paint(P, c, dk, 200 + i)
        im = globals_['im']
    hat = lambda dx=0, dy=0: [([(dx - 62, dy + 4), (dx - 20, dy - 10), (dx + 20, dy - 10), (dx + 62, dy + 4), (dx + 24, dy + 16), (dx - 24, dy + 16)], (222, 180, 112), (168, 122, 64)), ([(dx - 30, dy + 2), (dx - 26, dy - 30), (dx, dy - 38), (dx + 26, dy - 30), (dx + 30, dy + 2)], (230, 192, 126), (178, 132, 72))]
    neck = [([(-16, 10), (16, 10), (14, 66), (-14, 66)], sk2, sk2)]
    stand = neck + [([(-26, 168), (-46, 72), (-18, 54), (18, 54), (46, 72), (26, 168)], sk, sk2), ([(-46, 66), (-62, 120), (-70, 182), (-58, 186), (-40, 126), (-14, 70)], sk, sk2), ([(46, 66), (60, 120), (84, 178), (74, 188), (42, 130), (14, 70)], sk2, sk2),
                    ([(-40, 520), (-18, 520), (-16, 552), (-42, 552)], sk2, sk2), ([(14, 520), (36, 520), (40, 552), (14, 552)], sk2, sk2),
                    ([(-34, 160), (34, 160), (48, 250), (62, 400), (66, 526), (6, 530), (0, 330), (-8, 530), (-66, 526), (-58, 400), (-46, 250)], wh, sh)]
    lean = neck + [([(-30, 176), (-52, 78), (-16, 56), (20, 56), (52, 76), (36, 176)], sk, sk2), ([(-48, 72), (-84, 110), (-92, 160), (-76, 164), (-60, 124), (-12, 84)], sk, sk2), ([(48, 70), (84, 104), (92, 152), (78, 158), (58, 120), (14, 84)], sk2, sk2)]
    prop_ = lean + [([(30, 560), (52, 560), (58, 640), (30, 640)], sk2, sk2), ([(-36, 166), (40, 166), (58, 270), (66, 420), (74, 566), (14, 572), (6, 400), (-22, 300), (-62, 390), (-92, 470), (-128, 440), (-92, 330), (-52, 240)], wh, sh)]
    low = lean + [([(-34, 166), (36, 166), (48, 270), (54, 420), (58, 520), (4, 524), (0, 330), (-8, 524), (-60, 518), (-54, 400), (-44, 260)], wh, sh)]
    fig(560, 190, .98, stand + hat()); fig(225, 330, .86, low + hat(0, 4)); fig(385, 392, .88, prop_ + hat(-6, 4))
    d = ImageDraw.Draw(im); save('f_art_women.jpg', grain(im.resize((W, H), Image.LANCZOS), 4))


def art_storks():
    """Four wading birds huddled into one rounded shape: white bellies, a black saddle, crossing grey necks, fine rust legs."""
    W, H = 720, 960; im, d = canvas(W, H, (74, 70, 64)); w, b, g, o = (238, 233, 224), (20, 18, 17), (104, 98, 92), (178, 100, 56)
    def crv(P, wd, c, n=40):
        P = [np.array(q, float) for q in P]; out = []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for t in np.linspace(0, 1, n): out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        for i, q in enumerate(out): r = (wd[0] + (wd[1] - wd[0]) * i / len(out)) / 2 if isinstance(wd, tuple) else wd / 2; d.ellipse([(q[0] - r) * S, (q[1] - r) * S, (q[0] + r) * S, (q[1] + r) * S], fill=c)
    def poly(P, c, it=3):
        P = [np.array(q, float) for q in P]
        for _ in range(it): P = [v for i in range(len(P)) for v in (P[i] * .75 + P[(i + 1) % len(P)] * .25, P[i] * .25 + P[(i + 1) % len(P)] * .75)]
        d.polygon([tuple(q * S) for q in P], fill=c)
    for x, y0 in ((235, 560), (300, 570), (395, 560), (500, 560), (545, 550)):                    # legs with bent knees
        crv([(x, y0), (x + 4, y0 + 70), (x, y0 + 150)], 4, o); crv([(x - 44, y0 + 104), (x - 12, y0 + 72), (x + 4, y0 + 70)], 4, o)
    poly([(150, 250), (300, 190), (420, 220), (560, 300), (590, 430), (540, 540), (440, 575), (330, 560), (220, 575), (150, 500), (138, 380)], w)       # the huddle
    poly([(146, 262), (300, 170), (430, 210), (520, 290), (470, 400), (330, 380), (240, 420), (142, 440)], b, 2)                                       # black saddle
    poly([(150, 380), (262, 360), (330, 470), (330, 548), (222, 574), (150, 500)], w); poly([(390, 420), (560, 330), (592, 440), (540, 540), (440, 572)], w)
    for q in (((196, 440), (236, 520), (330, 540)), ((566, 350), (560, 460), (470, 552)), ((330, 390), (380, 470), (470, 500))): crv(q, 4, g)
    poly([(440, 260), (460, 120), (486, 170), (500, 110), (524, 170), (540, 150), (540, 290)], w, 1)                                                     # raised wing tips
    for N, wd in ((((168, 212), (172, 260), (200, 330), (260, 380)), (24, 30)), (((300, 120), (330, 230), (410, 330), (470, 480), (440, 560)), (30, 46)), (((380, 190), (400, 290), (480, 400), (500, 470)), (26, 40)), (((560, 290), (520, 400), (450, 480), (400, 570)), (26, 42))): crv(N, wd, g)
    for hx, hy, tx, ty in ((300, 104, 470, 128), (380, 180, 270, 240), (168, 205, 300, 168), (565, 278, 480, 200)):
        d.ellipse([(hx - 25) * S, (hy - 24) * S, (hx + 25) * S, (hy + 24) * S], fill=b); d.polygon([(hx * S, (hy - 9) * S), (tx * S, ty * S), (hx * S, (hy + 9) * S)], fill=b); d.ellipse([(hx - 4) * S, (hy - 9) * S, (hx + 4) * S, (hy - 1) * S], fill=o)
    r = random.Random(2)
    for l in range(9):                                                  # a block of fine lettering-like marks
        x = 170
        while x < 560: k = r.randint(3, 9); hh = r.randint(6, 12); d.line([(x * S, (742 + l * 17) * S), ((x + k) * S, (742 + l * 17 - hh) * S), ((x + k + 2) * S, (742 + l * 17) * S)], fill=(30, 27, 25), width=S); x += k + r.randint(4, 8)
    save('f_art_storks.jpg', grain(im.resize((W, H), Image.LANCZOS), 4))


def screens():
    W, H = 1024, 600; im, d = canvas(W, H, (34, 28, 92)); r = random.Random(11)                                # ribbon wallpaper
    cs = [(242, 108, 62), (64, 160, 226), (196, 112, 214), (250, 158, 84), (30, 64, 168), (122, 206, 226), (232, 152, 200), (20, 26, 74)]
    for q in range(58):
        x, y, R = (q % 10) * 115 + r.randint(-30, 30) - 10, (q // 10) * 110 + r.randint(-30, 30), r.randint(75, 130); a = r.choice((0, 90, 180, 270)); c1, c2 = r.sample(cs, 2); w = R * .62
        for k in range(60):
            t = k / 59; a0 = a + 200 * t; d.arc([(x - R) * S, (y - R) * S, (x + R) * S, (y + R) * S], a0, a0 + 5, fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)), width=int(w * S))
    save('f_desktop.jpg', im.resize((W, H), Image.LANCZOS))
    W, H = 1024, 576; a = np.ones((H, W, 3)) * col('#E4ECF5'); x0, x1, y0, y1 = 96, 896, 110, 450; w, h = x1 - x0, y1 - y0
    X = np.arange(w) / w; Y = np.linspace(0, 1, h)[:, None]; b = mix(np.ones((h, w, 1)) * col('#F3F6F8'), col('#DCE6EC'), np.repeat(Y, w, 1))
    rough_ = lambda sd, amp, be=4.: (noise(1024, be, sd)[0][:w] - .5) * amp + (noise(1024, 1.6, sd + 1)[0][:w] - .5) * amp * .25
    for ridge, c, t in ((.86 - .06 * X + rough_(5, .08), '#B9CCD6', 8), (.52 + .95 * np.clip(X, 0, .35) + rough_(7, .12), '#7E9CB0', 12), (.78 + .5 * np.clip(X - .02, 0, .3) + rough_(9, .1), '#4A4526', 30), (1.08 - 1.5 * np.clip(X - .22, 0, .62) - .12 * (X > .84) * (X - .84) + rough_(13, .16), '#2E2514', 34)):
        k = Y > ridge[None, :]; b[k] = (col(c) + ((noise(1024, 1.7, int(t))[:h, :w] - .5) * t * 1.6)[..., None])[k]
    a[y0:y1, x0:x1] = b
    save('f_cinema.jpg', a)
    d = None; n = 512; im, d = canvas(n, 160, (12, 13, 15))                                                       # water station panel
    for i in range(3):
        for j in range(2): d.ellipse([(40 + i * 60) * S, (40 + j * 54) * S, (66 + i * 60) * S, (66 + j * 54) * S], outline=(235, 235, 235), width=3)
    def seg(x, s, on):
        P = {'a': (0, 0, 40, 8), 'b': (34, 0, 42, 38), 'c': (34, 38, 42, 78), 'd': (0, 70, 40, 78), 'e': (0, 38, 8, 78), 'f': (0, 0, 8, 38), 'g': (0, 34, 40, 42)}
        for k in on: q = P[k]; d.rectangle([(x + q[0]) * S, (40 + q[1]) * S, (x + q[2]) * S, (40 + q[3]) * S], fill=(245, 248, 250))
    seg(300, 1, 'afgedc'); seg(362, 1, 'abcdef'); d.ellipse([420 * S, 40 * S, 436 * S, 56 * S], outline=(245, 248, 250), width=5)
    save('f_panel.jpg', im.resize((n, 160), Image.LANCZOS))


if __name__ == '__main__':
    floor_marble(); dark_marbles(); fabrics(); art_ginkgo(); art_pods(); art_birds(); art_women(); art_storks(); screens()
