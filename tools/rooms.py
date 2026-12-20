"""Write web/assets/rooms.json: each room's floor outline (plan metres, inside the walls) and its size label.

python tools/rooms.py        (run once; afterwards edit rooms.json by hand when the exact dimensions arrive)
Sizes come from the brochure where its printed label is readable ("source": "brochure"), otherwise from the plan the
model was built with ("source": "model", to be confirmed). The outline is only used to know which room you stand in
and where to draw the dimension lines; the label text is what the visitor sees.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'blender'))
from planmap import X, Y, PY                        # the enlarged plan, same as blender/villa.py

L, RT, TOP, FR = 95, 862, 188, 1158                 # outer walls (anything else is an internal wall)
WT, IT = .23, .12
LV = {'gf': 1, 'ff': 2, 'sf': 3, 'garden': 0}

def inside(px0, py0, px1, py1, open_=()):
    """Room box between wall centre lines -> inner faces (outer walls are thicker; open sides have no wall)."""
    t = lambda p, side: 0 if side in open_ else (WT / 2 if p in (L, RT, TOP, FR) else IT / 2)
    x0, x1 = X(px0) + t(px0, 'x0'), X(px1) - t(px1, 'x1')
    y0, y1 = Y(py1) + t(py1, 'y0'), Y(py0) - t(py0, 'y1')            # plan y grows north = image up
    return [round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)]

def ft(m):
    i = round(m / .0254); return f"{i // 12}'-{i % 12}\""

# name, tour spot, floor, wall-line box in plan pixels, open sides, brochure label when readable
ROOMS = [
    ('Living', 'Living', 'gf', (460, TOP, RT, 545), ('y0',), None),
    ('Dining', 'Dining', 'gf', (432, 545, RT, 862), ('y1',), None),
    ('Entrance', 'Entrance', 'gf', (497, 865, 712, FR), ('x0', 'y1'), None),
    ('Drawing hall', 'Drawing hall', 'gf', (712, 862, RT, FR), (), None),
    ('Guest bedroom', 'Guest bedroom', 'gf', (223, TOP, 460, 540), (), None),
    ('Kitchen', 'Kitchen', 'gf', (222, 865, 497, FR), (), None),
    ('Family lounge', 'Family lounge', 'ff', (440, 543, RT, 865), (), None),
    ('Master bedroom', 'Master bedroom', 'ff', (282, PY(Y(TOP) - 1.175), 727, 543), (), None),
    ('Master balcony', 'Master balcony', 'ff', (727, TOP, 870, 543), (), None),
    ('Bedroom 2', 'Bedroom 2', 'ff', (232, 865, 607, FR), (), None),
    ('Bedroom 2 balcony', None, 'ff', (727, 865, 870, FR), (), None),
    ('Pooja room', 'Pooja room', 'ff', (607, 865, 727, 997), (), None),
    ('Upper lobby', 'Upper lobby', 'sf', (440, 543, 607, 865), (), None),
    ('Bedroom 3', 'Bedroom 3', 'sf', (195, TOP, 607, 543), (), None),
    ('Home theatre', 'Home theatre', 'sf', (L, 865, 607, FR), (), None),
    ('Terrace', 'Terrace', 'sf', (607, TOP, 875, FR), (), None),
    ('Deck', 'Deck', 'garden', (870, 490, 1020, 835), ('x0', 'x1', 'y0', 'y1'), None),
]

out = []
for name, spot, fl, (a, b, c, d), op, label in ROOMS:
    r = inside(a, b, c, d, op)
    w, h = r[2] - r[0], r[3] - r[1]                     # x (north-south in the image) and y extents, metres
    if label:                                           # pair each printed number with the closer model side
        l0, l1 = (float(s.split("'")[0]) * .3048 + float(s.split('-')[1].rstrip('"')) * .0254 for s in label)
        sx, sy = (label[0], label[1]) if abs(l0 - w) + abs(l1 - h) <= abs(l0 - h) + abs(l1 - w) else (label[1], label[0])
        src = 'brochure'
    else:
        sx, sy, src = ft(w), ft(h), 'model'
    out.append({'name': name, 'spot': spot, 'lv': LV[fl], 'rect': r, 'x': sx, 'y': sy, 'source': src})

p = Path(__file__).resolve().parents[1] / 'web' / 'assets' / 'rooms.json'
p.write_text(json.dumps({'_note': 'x = size along the plan x axis, y = along the plan y axis. source "model" = '
                         'from the plan the 3D model was built with, replace with the exact dimension when known.',
                         'rooms': out}, indent=1), encoding='utf8')
for o in out: print(f"{o['name']:18} {o['x']:>8} x {o['y']:<8} {o['source']}")
