"""Furniture choices fit their spot: 3 choices per spot, each footprint at most 5 cm past choice 0 on any side, at most
max(1.2x choice 0's faces, 19000) (kit originals are a few boxes). With --assets DIR also checks the exported files (sizes, every file furniture.json lists).
python tools/furncheck.py [--assets web/assets]"""
import json, sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent / 'build'
bad = []
if not (B / 'choices.json').exists(): sys.exit('furncheck: no build/choices.json (build the villa first)')
ch = json.load(open(B / 'choices.json')); items = json.load(open(B / 'items.json'))


def foot(spot, k):
    its = [i for i in items if i.get('spot') == spot and i.get('opt') == k and i['kind'] not in ('decor', 'hang')]
    return [min(i['lo'][0] for i in its), min(i['lo'][1] for i in its), max(i['hi'][0] for i in its), max(i['hi'][1] for i in its)] if its else None


for spot, e in ch.items():
    if len(e['objects']) != 3: bad.append(f'COUNT {spot} {len(e["objects"])}')
    f0 = foot(spot, 0)
    for k in range(1, len(e['objects'])):
        f = foot(spot, k)
        if not f or not f0: bad.append(f'FIT {spot} {k} missing'); continue
        for side, d in (('west', f0[0] - f[0]), ('south', f0[1] - f[1]), ('east', f[2] - f0[2]), ('north', f[3] - f0[3])):
            if d > .05: bad.append(f'FIT {spot} {k} {side} {d:.3f}')
        r = e['faces'][k] / max(e['faces'][0], 1)
        if e['faces'][k] > max(1.2 * e['faces'][0], 19000): bad.append(f'FACES {spot} {k} {e["faces"][k]} ({r:.2f}x)')

if '--assets' in sys.argv:
    A = Path(sys.argv[sys.argv.index('--assets') + 1]); fj = json.load(open(A / 'furniture.json'))
    for s in fj['spots']:
        for c in s['choices']:
            for key, cap in (('glb', 400e3), ('day', 64e3), ('night', 64e3), ('thumb', 64e3)):
                p = A / c[key]
                if key == 'glb': cap = max(400e3, 1.3 * (A / s['choices'][0]['glb']).stat().st_size)
                if not p.exists(): bad.append(f'FILE {c[key]} missing')
                elif p.stat().st_size > cap: bad.append(f'SIZE {c[key]} {p.stat().st_size // 1000} KB')

for b in bad: print(b)
print('worst-case extra faces if every spot shows its heaviest choice:', sum(max(e['faces']) - e['faces'][0] for e in ch.values()))
print('furncheck', 'FAIL' if bad else 'ok', len(ch), 'spots')
sys.exit(1 if bad else 0)
