"""Find z-fighting (flicker): faces of the architecture/furniture meshes that lie in the same plane, face the same
way, overlap, and carry different materials. Run inside Blender on the built scene:

  blender -b build/villa.blend -P tools/zfight.py [-- --fix]

Reports material pairs with the overlap area and a sample location. With --fix the face whose material is the
"applied" layer (the smaller of the two faces) is pushed 3 mm (12 mm on the far site) along its normal, and the blend is saved.
"""
import sys, bpy, bmesh
from collections import defaultdict
from mathutils import Vector

FIX = '--fix' in sys.argv
Q = 1000          # plane bucketing: 1 mm


def plane_key(n, d):
    return (round(n.x, 3), round(n.y, 3), round(n.z, 3), round(d * Q))


def rect2d(f, n):
    ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
    us = [v.co[a] for v in f.verts]; vs = [v.co[b] for v in f.verts]
    return min(us), min(vs), max(us), max(vs)


report = defaultdict(lambda: [0., None, 0])
moved = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.endswith(('_glass', '_night', '_fx')) or o.name.startswith(('plt_', 'mdl_')) or o.get('zone') == '_template':
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bm.transform(o.matrix_world)
    buckets = defaultdict(list)
    for f in bm.faces:
        if f.calc_area() < 1e-5: continue
        n = f.normal.normalized(); d = n.dot(f.verts[0].co)
        buckets[plane_key(n, d)].append(f)
    push = {}
    for key, fs in buckets.items():
        if len(fs) < 2: continue
        n = fs[0].normal.normalized()
        R = [(f, rect2d(f, n)) for f in fs]
        R.sort(key=lambda t: t[1][0])
        for i, (fa, ra) in enumerate(R):
            for fb, rb in R[i + 1:]:
                if rb[0] >= ra[2] - 1e-4: break
                if fa.material_index == fb.material_index: continue
                ox = min(ra[2], rb[2]) - max(ra[0], rb[0]); oy = min(ra[3], rb[3]) - max(ra[1], rb[1])
                if ox <= .002 or oy <= .002: continue
                ma, mb = sorted((o.data.materials[fa.material_index].name, o.data.materials[fb.material_index].name))
                r = report[(o.name, ma, mb)]; r[0] += ox * oy; r[2] += 1
                if r[1] is None: r[1] = tuple(round(c, 2) for c in fa.calc_center_median())
                small = fa if fa.calc_area() < fb.calc_area() else fb
                push[small.index] = small
    if FIX and push:
        step = .012 if o.name.endswith('site') else .003          # far-off neighbours need a bigger gap than rooms
        for f in push.values():
            off = f.normal.normalized() * step
            for v in f.verts: v.co += off          # the small layer moves off its partner
        bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); moved += len(push)
    bm.free()

tot = sorted(report.items(), key=lambda kv: -kv[1][0])
print(f'ZFIGHT {len(tot)} material pairs, {sum(v[2] for _, v in tot)} face pairs')
for (on, ma, mb), (area, at, cnt) in tot[:60]:
    print(f'ZF {on:8s} {ma:22s} x {mb:22s} {cnt:4d} pairs {area:7.2f} m2  e.g. {at}')
if FIX:
    print('ZFIX moved', moved, 'faces'); bpy.ops.wm.save_mainfile()
