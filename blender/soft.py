"""Soft furnishings and free-form shapes: upholstery with crowned faces and channel tufting, pleated curtains, bent
chair shells, and cloth that is really simulated (throws, cushions, pillows). Use inside lib.piece(...).
Simulated cloth is cached in build/cloth, so only the first build pays for it."""
import math, random, hashlib
from contextlib import contextmanager
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise as mnoise
from lib import *          # noqa: F401,F403
import lib

CACHE = OUT / 'cloth'; CACHE.mkdir(exist_ok=True)


def surf(V, F, m, uv=None, uvs=None):
    """Emit a mesh given in local coords. uv: per-vertex (metres, divided by the material's tile) or None = box-mapped."""
    tu, tv = m.get('tile', [1, 1]); V = [Vector(v) for v in V]; UV = []
    if uvs is not None: UV = uvs
    elif uv is not None: UV = [(uv[i][0] / tu, uv[i][1] / tv) for f in F for i in f]
    else:
        for f in F:
            n = (V[f[1]] - V[f[0]]).cross(V[f[-1]] - V[f[0]]); ax = max(range(3), key=lambda i: abs(n[i])); a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
            UV += [(V[i][a] / tu, V[i][b] / tv) for i in f]
    M = lib._frame[-1]; W = [tuple(M @ v) for v in V]
    if lib._item: lib._grow(W)
    kind = m.get('k', 'std')
    if kind in ('std', 'cut'):
        if lib._piece and lib._piece[-1]: return lib._into_piece(W, F, UV, m)
        raise RuntimeError('surf() outside a piece()')
    zo = lib.Z(lib._zone[-1] + lib._suffix(kind)); b = len(zo.V); mi = zo.mat_index(m)       # glass and glowing parts: the zone's fx mesh
    zo.V += W; zo.F += [tuple(b + i for i in f) for f in F]; zo.FM += [mi] * len(F); zo.UV += UV


def fbm(p, f=3., seed=0): return mnoise.fractal(Vector(p) * f + Vector((seed * 7.3, seed * 3.1, seed)), 1., 2., 3)


def soft(x0, y0, z0, x1, y1, z1, m, r=.06, puff=(0, 0, 0), div=(3, 3, 2), chan=None, wrinkle=0., wf=3., seed=0, band=3, warp=None):
    """Upholstered block: rounded edges of radius r, faces crowned outward by puff (x, y, z), optional channel tufting
    chan = (axis, count, depth) with the seams across `axis`, and fabric wrinkles. warp(Vector) -> Vector bends it."""
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); h = Vector((abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2))
    r = min(r, *(v * .98 for v in h)); L = []
    if not isinstance(puff, (tuple, list)): puff = (puff,) * 3
    for a in range(3):
        e = [-h[a] + r * (1 - math.cos(math.pi / 2 * k / band)) for k in range(band)]; i0 = h[a] - r
        if chan and chan[0] == a:
            n = chan[1]; mid = [-h[a] + 2 * h[a] * (k + f) / n for k in range(n) for f in (0, .07, .22, .5, .78, .93)]
            mid = [v for v in mid if -i0 + .004 < v < i0 - .004]
        else: mid = [-i0 + 2 * i0 * k / (div[a] + 1) for k in range(1, div[a] + 1)] if i0 > 1e-3 else []
        L.append(e + [-i0] + mid + ([i0] if i0 > 1e-3 else []) + [-v for v in reversed(e)])
    N = [len(l) - 1 for l in L]; idx = {}; V = []
    def vert(t):
        if t in idx: return idx[t]
        p = Vector([L[a][t[a]] for a in range(3)]); q = Vector([max(-(h[a] - r), min(h[a] - r, p[a])) for a in range(3)]); d = p - q
        n = d.normalized() if d.length > 1e-7 else Vector((0, 0, 1)); o = q + n * r
        for a in range(3):
            if puff[a]:
                b, cc = [k for k in range(3) if k != a]; w = max(0, 1 - (p[b] / h[b]) ** 2) * max(0, 1 - (p[cc] / h[cc]) ** 2); o[a] += puff[a] * n[a] * w ** .7
        if chan:
            a = chan[0]; f = ((p[a] + h[a]) / (2 * h[a]) * chan[1]) % 1; k = 1 - abs(n[a])
            o -= n * chan[2] * k * (1 - math.sqrt(max(0, 1 - (2 * f - 1) ** 2)))
        if wrinkle: o += n * wrinkle * (fbm(o + c, wf, seed) + .6 * abs(fbm(o + c, wf * 2.3, seed + 5)))
        o += c
        if warp: o = Vector(warp(o))
        idx[t] = len(V); V.append(o); return idx[t]
    F = []
    for a in range(3):
        b, cc = (a + 1) % 3, (a + 2) % 3
        for s in (0, N[a]):
            for i in range(N[b]):
                for j in range(N[cc]):
                    q = []
                    for (di, dj) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        t = [0, 0, 0]; t[a] = s; t[b] = i + di; t[cc] = j + dj; q.append(vert(tuple(t)))
                    if s == 0: q.reverse()
                    F.append(q)
    surf(V, F, m)


def spline(pts, n=8, closed=False):
    P = [Vector(p) for p in pts]; out = []; N = len(P)
    for i in range(N if closed else N - 1):
        g = (lambda k: P[k % N]) if closed else (lambda k: P[max(0, min(N - 1, k))]); p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n):
            t = k / n; out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(P[-1])
    return out


def loft(rings, m, cap=True, closed=False, smooth_uv=True):
    """Skin a list of rings (equal point counts)."""
    n = len(rings[0]); V = [Vector(p) for R in rings for p in R]; F = []; K = len(rings)
    for i in range(K if closed else K - 1):
        a, b = i * n, ((i + 1) % K) * n
        for j in range(n): k = (j + 1) % n; F.append([a + j, a + k, b + k, b + j])
    if cap and not closed: F.append(list(reversed(range(n)))); F.append([(K - 1) * n + j for j in range(n)])
    c = sum((V[i] for i in range(n)), Vector()) / n; f = F[0]; fn = (V[f[1]] - V[f[0]]).cross(V[f[3]] - V[f[0]])
    if fn.dot((V[f[0]] + V[f[2]]) / 2 - c) < 0: F = [list(reversed(q)) for q in F]
    surf(V, F, m)


def sweep(path, size, m, up=(0, 0, 1), segs=12, n=6, closed=False, power=2., cap=True):
    """Sweep an ellipse (power 2) or a soft rectangle (power 4+) along a smooth path. size: (a, b) half-sizes sideways /
    along `up`, or a function of t (0..1) returning them."""
    P = spline(path, n, closed); K = len(P); U0 = Vector(up); R = []
    for i, p in enumerate(P):
        a, b = (P[(i - 1) % K], P[(i + 1) % K]) if closed else (P[max(0, i - 1)], P[min(K - 1, i + 1)])
        t = (b - a).normalized(); s = t.cross(U0); s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0)); u = s.cross(t)
        A, B = size(i / (K - 1)) if callable(size) else size; ring = []
        for k in range(segs):
            q = 2 * math.pi * (k + .5) / segs; c, d = math.cos(q), math.sin(q)
            ring.append(p + s * A * math.copysign(abs(c) ** (2 / power), c) + u * B * math.copysign(abs(d) ** (2 / power), d))
        R.append(ring)
    loft(R, m, cap, closed)


def curtain(a, b, at, z0, z1, m, axis='x', pleat=.085, depth=.045, seed=0, seg=8, gather=0.):
    """Pleated full-height curtain along `axis` from a to b, hanging in the plane `at`."""
    r = random.Random(seed); n = max(2, round((b - a) / pleat)); K = n * seg; amp = [r.uniform(.7, 1.15) for _ in range(n + 1)]; sk = [r.uniform(-.18, .18) for _ in range(n + 1)]
    rows = [0, .03, .3, .65, .93, 1.]; V = []; UV = []; lay = 2
    for s in range(lay):
        for t in rows:
            P = []
            for i in range(K + 1):
                f = i / seg; k = int(min(f, n)); ph = 2 * math.pi * f; top = .75 + .25 * (1 - t) ** 2
                off = depth * amp[min(k, n)] * top * (math.sin(ph) + .22 * math.sin(2 * ph + 1.1)) * (1 if t < .97 else .82) + sk[min(k, n)] * .03 * (1 - t)
                u = a + (b - a) * i / K + .012 * math.sin(ph * 2) * (1 - t * .5); v = at + off
                P.append((u, v)); UV.append((i / K * (b - a) * 1.9, (z1 - z0) * t))
            for i, (u, v) in enumerate(P):                         # the back sheet stands 6 mm off along the fold's own normal, so the two never cross
                du, dv = (P[min(i + 1, K)][q] - P[max(i - 1, 0)][q] for q in (0, 1)); L_ = math.hypot(du, dv) or 1.
                if s: u, v = u - dv / L_ * .006, v + du / L_ * .006
                V.append((u, v, z0 + (z1 - z0) * t) if axis == 'x' else (v, u, z0 + (z1 - z0) * t))
    W = K + 1; nr = len(rows); F = []
    for s in range(lay):
        for j in range(nr - 1):
            for i in range(K):
                q = [s * nr * W + j * W + i, s * nr * W + j * W + i + 1, s * nr * W + (j + 1) * W + i + 1, s * nr * W + (j + 1) * W + i]
                F.append(q if (s == 0) == (axis == 'x') else q[::-1])
    surf(V, F, m, uv=UV)


# ---------------------------------------------------------------- cloth simulation
def _sim(key, V, F, pins=(), colliders=(), frames=50, pressure=0., mass=.35, bend=.6, tension=20., shrink=0., gravity=1., dist=.006, selfc=False, friction=12., q=7):
    """Run Blender's cloth on (V, F) with static colliders [(V, F)], return the settled vertices (cached)."""
    sig = hashlib.md5(repr((key, len(V), [tuple(round(c, 4) for c in v) for v in V[::17]], [[tuple(round(c, 3) for c in v) for v in c_[0][::7]] for c_ in colliders], frames, pressure, mass, bend, tension, shrink, gravity, dist, selfc, friction, q)).encode()).hexdigest()[:12]
    fn = CACHE / f'{key}_{sig}.npy'
    if fn.exists(): return [Vector(v) for v in np.load(fn)]
    sc = bpy.context.scene; hide = [o for o in sc.objects if not o.hide_viewport]
    for o in hide: o.hide_viewport = True
    made = []
    def mk(n, v, f):
        me = bpy.data.meshes.new(n); me.from_pydata([tuple(x) for x in v], [], f); me.update(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); made.append(o); return o
    for k, (cv, cf) in enumerate(colliders):
        o = mk(f'_col{k}', cv, cf); c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .004; o.collision.cloth_friction = friction
    o = mk('_cloth', V, F)
    if pins:
        g = o.vertex_groups.new(name='pin'); g.add(list(pins), 1., 'REPLACE')
    c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings
    s.quality = q; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension * .4; s.bending_stiffness = bend; s.air_damping = 2.; s.shrink_min = shrink
    s.effector_weights.gravity = gravity
    if pins: s.vertex_group_mass = 'pin'
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    c.collision_settings.distance_min = dist; c.collision_settings.use_self_collision = selfc; c.collision_settings.self_distance_min = dist; c.collision_settings.collision_quality = 3
    c.point_cache.frame_start = 1; c.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); out = [v.co.copy() for v in me.vertices]; ev.to_mesh_clear()
    sc.frame_set(1)
    for x in made: bpy.data.objects.remove(x)
    for x in hide: x.hide_viewport = False
    np.save(fn, np.array([tuple(v) for v in out], np.float32)); print('CLOTH', key, len(V), 'verts')
    return out


def boxcol(x0, y0, z0, x1, y1, z1, r=.04):
    """A rounded box collider for drape()."""
    bm = lib._bm_box(x1 - x0, y1 - y0, z1 - z0); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=3, profile=.5, affect='EDGES')
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts); bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.index_update()
    out = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]); bm.free(); return out


def drape(key, cx, cy, z, w, l, m, colliders, rot=0., cell=.04, thick=.008, frames=60, crumple=0., seed=0, uvrot=False, floor=None, **kw):
    """Drop a w x l cloth, centred at (cx, cy, z) and turned by rot, onto the colliders (local coords) and emit it."""
    nx, ny = max(4, round(w / cell)), max(4, round(l / cell)); R = Matrix.Rotation(math.radians(rot), 3, 'Z'); V = []; UV = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            p = Vector(((i / nx - .5) * w, (j / ny - .5) * l, 0)); UV.append((p.y, p.x) if uvrot else (p.x, p.y))
            if crumple: p = Vector((p.x, p.y * (1 - crumple * .16), crumple * (.022 * math.sin(p.y * 38 + 3 * fbm((p.x * .6, p.y * .6, 0), 1.2, seed)) + .03 * fbm(p, 1.6, seed))))
            V.append(R @ p + Vector((cx, cy, z)))
    F = [[j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i] for j in range(ny) for i in range(nx)]
    cols = list(colliders)
    if floor is not None: cols.append(boxcol(cx - 3, cy - 3, floor - .3, cx + 3, cy + 3, floor, .01))
    S_ = _sim(key, V, F, colliders=cols, frames=frames, **kw)
    return sheet(S_, F, UV, m, thick)


def sheet(V, F, UV, m, thick):
    """A cloth with a little thickness: two faces and a rim."""
    nv = len(V); N = [Vector() for _ in V]; cnt = {}
    for f in F:
        n = (V[f[2]] - V[f[0]]).cross(V[f[3]] - V[f[1]])
        for i in f: N[i] += n
        for i in range(4): e = (f[i], f[(i + 1) % 4]); cnt[e] = 1
    top = [v + n.normalized() * thick for v, n in zip(V, N)]
    G = [list(f) for f in F] + [[i + nv for i in reversed(f)] for f in F]
    for (a, b) in cnt:
        if (b, a) not in cnt: G.append([b, a, a + nv, b + nv])
    surf(top + list(V), G, m, uv=UV + UV)
    return top, [q for f in F for q in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))]           # its upper face: a collider for the next layer


_pil = {}
def pillow(w, h, t, m, n=16, seed=0, fill=1., flange=0.):
    """A stuffed cushion standing in the local xz plane, centred on the origin in x, bottom at z = 0, t thick (y).
    Two squares of fabric sewn at the edge and blown up by the cloth solver."""
    key = (round(w / h, 2), seed % 3, n)
    if key not in _pil:
        W, H = w / h, 1.; nx = max(6, round(n * W)); ny = n; V = []; id_ = {}; r = random.Random(seed); F = []
        for s in (0, 1):
            for j in range(ny + 1):
                for i in range(nx + 1):
                    edge = i in (0, nx) or j in (0, ny)
                    if edge and s: id_[(1, i, j)] = id_[(0, i, j)]; continue
                    id_[(s, i, j)] = len(V); V.append(Vector(((i / nx - .5) * W, (.02 if s else -.02) * (not edge) + r.uniform(-.004, .004), j / ny - .5)))
        for s in (0, 1):
            for j in range(ny):
                for i in range(nx):
                    q = [id_[(s, i, j)], id_[(s, i + 1, j)], id_[(s, i + 1, j + 1)], id_[(s, i, j + 1)]]; F.append(q[::-1] if s else q)
        _pil[key] = (_sim(f'pillow{key[0]}_{key[1]}_{n}', V, F, frames=45, pressure=5.5, mass=.3, bend=.25, tension=12., gravity=0., selfc=False), F)
    V, F = _pil[key]; lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]
    k = [w / (hi[0] - lo[0]), t / (hi[1] - lo[1]), h / (hi[2] - lo[2])]
    surf([((v.x - (lo[0] + hi[0]) / 2) * k[0], (v.y - (lo[1] + hi[1]) / 2) * k[1], (v.z - lo[2]) * k[2]) for v in V], F, m)


@contextmanager
def pose(x=0., y=0., z=0., rx=0., ry=0., rz=0.):
    """frame() with tilts: turned about z, then tipped about its own x and y (degrees)."""
    q = math.radians
    lib._frame.append(lib._frame[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(q(rz), 4, 'Z') @ Matrix.Rotation(q(rx), 4, 'X') @ Matrix.Rotation(q(ry), 4, 'Y'))
    try: yield
    finally: lib._frame.pop()
