"""Alignment check on build/items.json (written by the Blender build). Plain Python.

python tools/qa.py
Reports, per level:
  FLOAT   something standing on the floor that does not touch it (or sinks into it)
  RESTS   a decor piece that is not resting on anything (floor, furniture top, shelf)
  CLASH   two pieces of furniture / fixtures / plant pots overlapping
  WALL    furniture, fixture or plant pot pushed into a wall
  SWING   something in the way of a door as it opens or shuts
  DOOR    furniture standing in a doorway's clearance
Exit code 1 when anything is found.
"""
import json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
items = json.load(open(ROOT / 'build' / 'items.json'))
layout = json.load(open(ROOT / 'build' / 'layout.json'))
LZ = layout['levelsZ']
TOL = .02


def lv_of(z): return min(range(len(LZ)), key=lambda i: abs(LZ[i] - z))


def ov(a0, a1, b0, b1): return min(a1, b1) - max(a0, b0)


def foot(it):
    """Footprint used for clashes: a plant counts by its pot, not its leaves."""
    if it.get('pot'): return it['pot']
    return [it['lo'][0], it['lo'][1], it['hi'][0], it['hi'][1]]


issues = []
for it in items:
    if it['lv'] is None: it['lv'] = lv_of(it['lo'][2])
solid = [i for i in items if i['kind'] in ('furn', 'under', 'table', 'fixture', 'plant', 'door')]
walls = [i for i in items if i['kind'] == 'wall']
supports = [i for i in items if i['kind'] in ('furn', 'table', 'fixture', 'decor', 'hang', 'rug')]

for it in solid:
    if it['kind'] in ('fixture', 'door') or it.get('wallmount'): continue
    fz = LZ[it['lv']]; gap = it['lo'][2] - fz
    if abs(gap) > TOL and not it['name'].startswith('rug'): issues.append(('FLOAT', it['lv'], f"{it['name']} bottom {gap:+.3f} m from the floor"))

for it in items:
    if it['kind'] != 'decor': continue
    z = it['lo'][2]; fz = LZ[lv_of(z)]
    if abs(z - fz) <= TOL: continue
    cx, cy = (it['lo'][0] + it['hi'][0]) / 2, (it['lo'][1] + it['hi'][1]) / 2
    ok = any(s is not it and abs(s['hi'][2] - z) <= .025 and s['lo'][0] - .02 <= cx <= s['hi'][0] + .02 and s['lo'][1] - .02 <= cy <= s['hi'][1] + .02
             for s in supports) or it.get('shelf')
    if not ok: issues.append(('RESTS', lv_of(z), f"{it['name']} at z {z:.2f} rests on nothing"))

for i, a in enumerate(solid):
    fa = foot(a)
    for b in solid[i + 1:]:
        if a['lv'] != b['lv'] or b['name'] in a['allow'] or a['name'] in b['allow']: continue
        if a.get('spot') and a.get('spot') == b.get('spot') and a.get('opt') != b.get('opt'): continue      # choices share their spot
        if {a['kind'], b['kind']} == {'under', 'table'} or a['kind'] == b['kind'] == 'door': continue
        fb = foot(b)
        dx, dy = ov(fa[0], fa[2], fb[0], fb[2]), ov(fa[1], fa[3], fb[1], fb[3])
        dz = ov(a['lo'][2], a['hi'][2], b['lo'][2], b['hi'][2])
        if dx > .02 and dy > .02 and dz > .02: issues.append(('CLASH', a['lv'], f"{a['name']} x {b['name']} ({dx:.2f} x {dy:.2f} m)"))

for a in solid:
    fa = foot(a)
    for w in walls:
        if w['lv'] != a['lv'] and not (w['lo'][2] <= a['lo'][2] + .1 <= w['hi'][2]): continue
        dx, dy = ov(fa[0], fa[2], w['lo'][0], w['hi'][0]), ov(fa[1], fa[3], w['lo'][1], w['hi'][1])
        dz = ov(a['lo'][2], a['hi'][2], w['lo'][2], w['hi'][2])
        if a['kind'] == 'door': continue
        if dx > .03 and dy > .03 and dz > .05 and a['name'] not in w['allow']:
            issues.append(('WALL', a['lv'], f"{a['name']} into {w['name']} ({min(dx, dy):.2f} m)"))

for k in layout.get('keep', []):
    lv, x0, y0, x1, y1 = k
    for a in solid:
        if a['lv'] != lv or a['kind'] in ('plant', 'door'): continue
        fa = foot(a)
        if ov(fa[0], fa[2], x0 + .25, x1 - .25) > .02 and ov(fa[1], fa[3], y0 + .25, y1 - .25) > .02:
            issues.append(('DOOR', lv, f"{a['name']} in a doorway at ({(x0 + x1) / 2:.1f}, {(y0 + y1) / 2:.1f})"))

for d in layout.get('doors', []):                                  # SWING: the leaf must be able to move through its whole arc
    for a in solid + walls:
        if a['kind'] == 'door' or a['hi'][2] < d['z'] + .03 or a['lo'][2] > d['z'] + d['h'] - .05 or (a['kind'] != 'wall' and a['lv'] != d['lv']): continue
        fa = foot(a); hit = False; c = math.radians(d['a']); e = .06
        if a['kind'] == 'wall' and all(fa[0] - e < d['x'] + math.cos(c) * d['w'] * q < fa[2] + e and fa[1] - e < d['y'] + math.sin(c) * d['w'] * q < fa[3] + e for q in (0, 1)): continue      # its own wall
        for k in range(0, 21):
            t = k / 20; c = math.radians(d['a']); b = math.radians(d['a'] + d['swing'] * t); x, y = d['x'] + math.cos(c) * d['slide'] * t, d['y'] + math.sin(c) * d['slide'] * t
            for q in range(4, 21):
                r = d['w'] * q / 20; px, py = x + math.cos(b) * r, y + math.sin(b) * r
                if fa[0] + .01 < px < fa[2] - .01 and fa[1] + .01 < py < fa[3] - .01: hit = True
        if hit and not (a['kind'] == 'wall' and d['slide']): issues.append(('SWING', d['lv'], f"{d['name']} hits {a['name']}"))

for kind, lv, msg in sorted(set(issues), key=lambda t: (t[1], t[0], t[2])): print(f'{kind:6s} L{lv}  {msg}')
print(f'{len(set(issues))} issues, {len(items)} items checked')
sys.exit(1 if issues else 0)
