"""Which furniture and ornaments really cut into each other (true mesh test) and how far apart neighbours stand.
blender -b build/villa.blend -P tools/contact.py"""
import bpy, json
from mathutils.bvhtree import BVHTree
from pathlib import Path
ok = lambda a, b: any(p in a and q in b or p in b and q in a for p, q in (('throw', 'bed'), ('cushion', 'bed'), ('cushion', 'sofa'), ('cushion', 'return'), ('bedding', 'bed'), ('throw', 'loveseat'), ('throw', 'ottoman'), ('cushion', 'cushion'),
     ('duvet', 'bed'), ('throws', 'throws'), ('corner sofa', 'corner return'), ('bedding', 'throws'), ('slats', 'slats'), ('pad', 'bench')))
obs = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith(('mdl_', 'plt_', 'opt_')): continue
    M = o.matrix_world; V = [M @ v.co for v in o.data.vertices]
    if V: obs.append((o.name.split('|')[-1] if '|' in o.name else o.name[4:], V, [tuple(p.vertices) for p in o.data.polygons], [min(v[i] for v in V) for i in range(3)], [max(v[i] for v in V) for i in range(3)], (o.get('spot'), o.get('opt'))))
T = {}
def tree(k):
    if k not in T: T[k] = BVHTree.FromPolygons(obs[k][1], obs[k][2])
    return T[k]
n = 0
for i, a in enumerate(obs):
    for j in range(i + 1, len(obs)):
        b = obs[j]; d = [min(a[4][k], b[4][k]) - max(a[3][k], b[3][k]) for k in range(3)]
        if min(d) < .004 or ok(a[0], b[0]) or (a[5][0] and a[5][0] == b[5][0] and a[5][1] != b[5][1]): continue
        h = tree(i).overlap(tree(j))
        if len(h) > 6: n += 1; print('CONTACT', a[0], 'x', b[0], len(h), 'faces, at', [round((max(a[3][k], b[3][k]) + min(a[4][k], b[4][k])) / 2, 2) for k in range(3)], 'depth', [round(v, 3) for v in d])
print('CONTACTS', n, 'of', len(obs), 'pieces')
for i, a in enumerate(obs):                                         # SINK: how far a loose cushion is pushed into its sofa or a neighbour
    if 'cushion' not in a[0]: continue
    for j, b in enumerate(obs):
        if i == j or (a[5][0] and a[5][0] == b[5][0] and a[5][1] != b[5][1]) or min(min(a[4][k], b[4][k]) - max(a[3][k], b[3][k]) for k in range(3)) < .004: continue
        deep = 0.; t = tree(j)
        for v in a[1]:
            p, n_, _, d = t.find_nearest(v, .2)
            if p is not None and (v - p).dot(n_) < 0: deep = max(deep, d)
        if deep > .02: print('SINK %.3f m' % deep, a[0], 'into', b[0])
it = [x for x in json.load(open(Path(bpy.data.filepath).parent / 'items.json')) if x['kind'] in ('furn', 'table', 'plant', 'fixture') and 'wall ' not in x['name']]
for i, a in enumerate(it):
    for b in it[i + 1:]:
        if a['lv'] != b['lv'] or a['name'] == b['name']: continue
        g = [max(a['lo'][k] - b['hi'][k], b['lo'][k] - a['hi'][k]) for k in range(3)]
        if g[2] < 0 and max(g[0], g[1]) < .45 and max(g[0], g[1]) > -.02 and not ok(a['name'], b['name']): print('GAP L%s %.2f m' % (a['lv'], max(g[0], g[1])), a['name'], '|', b['name'])
for i, a in enumerate(obs):                                         # FLOAT: every loose cushion must rest on something and lean against something
    if 'cushion' not in a[0] or a[4][2] - a[3][2] > .6: continue
    g = a[5][0] and a[5]; z0, h = a[3][2], a[4][2] - a[3][2]; lo, hi = [v for v in a[1] if v.z < z0 + .3 * h], [v for v in a[1] if v.z > z0 + .45 * h]; gaps = [9., 9.]
    for j, b in enumerate(obs):
        if i == j or (g and b[5][0] == a[5][0] and b[5][1] != a[5][1]) or any(b[3][k] > a[4][k] + .3 or b[4][k] < a[3][k] - .3 for k in range(3)): continue
        t = tree(j)
        for q, vs in enumerate((lo, hi)):
            for v in vs[::3]:
                p, n_, _, d = t.find_nearest(v, .4)
                if p is not None: gaps[q] = min(gaps[q], 0. if (v - p).dot(n_) < 0 else d)
    if gaps[0] > .012 or gaps[1] > .015: print('FLOAT', a[0], [round(v, 2) for v in a[3]], 'choice', a[5], 'under %.3f behind %.3f' % tuple(gaps))
