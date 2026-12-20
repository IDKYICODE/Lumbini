"""Bake lighting per zone and export the web assets.

Run:  blender -b build/villa.blend -P blender/bake.py -- [--quick] [--zones gf,ff] [--spp 256]
For each zone (ext, gf, ff, sf):
  1. join the zone mesh with the props placed in it,
  2. add a second UV map 'Light' (smart project + pack),
  3. bake Cycles DIFFUSE light (direct + indirect, no colour) into a float image; glass and water are hidden
     so daylight passes through windows, lamps and LED strips stay on,
  4. denoise (OIDN through the compositor) -> build/light_<zone>.npy (float16),
  5. export web/assets/zones/<zone>.glb (geometry, both UV maps, material extras; no images) and the zone's
     fx/glass objects (no lightmap) alongside.
Then run tools/post.py (plain Python) to encode the lightmaps, copy textures and make the sky.
"""
import bmesh
import sys, json, time, shutil, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from lib import gpu, ROOT, OUT

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
QUICK = '--quick' in argv
ZONES = [] if '--choices-only' in argv or '--doors-only' in argv else [z for z in opt('--zones', 'ext,site,gf,ff,sf').split(',') if z != 'none']
SPP = int(opt('--spp', 24 if QUICK else 384))
RES = {'ext': 1024, 'site': 512, 'gf': 1024, 'ff': 1024, 'sf': 1024} if QUICK else {'ext': 4096, 'site': 1024, 'gf': 4096, 'ff': 4096, 'sf': 4096}
MODEL_SCALE = .35        # props get (0.35)^2 of the texel density of architecture
TRIM_SCALE = 2.5         # thin trims (frames, skirting, handles, metal) get 2.5^2 the density: no blotches
TRIM_MATS = {'walnutTrim', 'brass', 'chrome', 'bronze', 'blackMetal', 'alu', 'liftFrame'}
WEB = Path(opt('--web', ROOT / 'web' / 'assets'))      # --web DIR --zones none: try the doors alone in a copy
for d in ('zones', 'light', 'tex'): (WEB / d).mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene; gpu()
NPY = WEB / '_npy' if '--web' in argv else OUT; NPY.mkdir(parents=True, exist_ok=True)      # a trial bake never touches the real light maps
t0 = time.time()
log = lambda *a: print(f'[{time.time() - t0:7.1f}s]', *a, flush=True)
layout = json.load(open(OUT / 'layout.json'))


def objs_of(zone, suffix=''):
    name = f'zone_{zone}{suffix}'
    out = [o for o in sc.objects if o.name == name]
    return out


def join(objs, name):
    for ob in objs:                                   # remember which faces are props (smaller lightmap islands)
        a = ob.data.attributes.get('mdl') or ob.data.attributes.new('mdl', 'INT', 'FACE')
        a.data.foreach_set('value', [1 if ob.name.startswith('mdl_') else 0] * len(ob.data.polygons))
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.data.name = name
    # keep only UVMap (first) so glTF TEXCOORD_0 = tiling UVs, TEXCOORD_1 = lightmap
    for uv in list(o.data.uv_layers)[1:]:
        if uv.name != 'UVMap': o.data.uv_layers.remove(uv)
    if o.data.uv_layers and o.data.uv_layers[0].name != 'UVMap': o.data.uv_layers[0].name = 'UVMap'
    return o


PAINTS = {'paint', 'paintWarm', 'ceiling', 'render', 'taupePlaster', 'cinemaCeil'}


def weld_paint(o):
    """Painted walls and ceilings are boxes that butt into or overlap each other. Fuse them into one skin: the hidden faces
    go, and a wall that runs on past a door is one light-map island, so no dark line is baked along the joints."""
    me = o.data; idx = {i for i, m in enumerate(me.materials) if m and m.name.split('.')[0] in PAINTS}
    sel = [p.material_index in idx for p in me.polygons]
    if not any(sel) or all(sel): return o
    name = o.name; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    me.polygons.foreach_set('select', sel); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    w = next(x for x in bpy.context.selected_objects if x is not o); ext = lambda: np.array([f(v.co[i] for v in w.data.vertices) for i in range(3) for f in (min, max)]); n0, box0 = len(w.data.polygons), ext()
    bpy.ops.mesh.primitive_cube_add(size=.01, location=(0, 0, -50)); far = bpy.context.object              # the modifier needs a second solid; removed below
    bm = w.modifiers.new('weld', 'BOOLEAN'); bm.operation = 'UNION'; bm.solver = 'EXACT'; bm.use_self = True; bm.object = far
    bpy.ops.object.select_all(action='DESELECT'); w.select_set(True); bpy.context.view_layer.objects.active = w
    bpy.ops.object.modifier_apply(modifier='weld'); bpy.data.objects.remove(far)
    b = bmesh.new(); b.from_mesh(w.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < -40], context='VERTS')
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5); b.to_mesh(w.data); b.free()
    assert abs(ext() - box0).max() < 1e-3, f'weld changed the size of the walls: {box0} {ext()}'
    log('  welded', n0, '->', len(w.data.polygons), 'painted faces')
    bpy.ops.object.select_all(action='DESELECT'); w.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); o.name = name
    return o


def split_sharp(o):
    """One vertex per side of a hard edge, before light is baked per vertex: a shared corner would take the light of one side
    only. The exporter splits these edges anyway, so the file does not grow."""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.split_edges(b, edges=[e for e in b.edges if not e.smooth and len(e.link_faces) > 1]); b.to_mesh(o.data); b.free()


def light_uv(o):
    me = o.data
    uv = me.uv_layers.new(name='Light'); me.uv_layers.active = uv
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003, area_weight=0., correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    mdl = np.zeros(len(me.polygons), np.int32); me.attributes['mdl'].data.foreach_get('value', mdl)
    uv = me.uv_layers['Light']                       # re-fetch: the handle goes stale across edit-mode switches
    n = len(uv.data); co = np.empty(n * 2, np.float32); uv.data.foreach_get('uv', co); co = co.reshape(-1, 2)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    trim_idx = {i for i, m in enumerate(me.materials) if m and m.name.split('.')[0] in TRIM_MATS}
    scale = np.ones(n, np.float32)                    # per-loop island scale (scaling about the origin; packing moves islands)
    for s0, t, f, m in zip(ls, lt, mdl, mi):
        if f: scale[s0:s0 + t] = MODEL_SCALE
        elif m in trim_idx: scale[s0:s0 + t] = TRIM_SCALE
    co *= scale[:, None]; uv.data.foreach_set('uv', co.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=.002, rotate=True, shape_method='AABB', scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers['UVMap']; uv.active_render = False


def bake_light(o, size, kind='DIFFUSE', light=True, spp=None, tag='L'):
    """kind DIFFUSE + light: irradiance (direct + indirect). DIFFUSE + not light: albedo. NORMAL: world normals."""
    im = bpy.data.images.new(f'{tag}_{o.name}', size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    added = []
    for m in o.data.materials:
        if m is None: continue
        nt = m.node_tree
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'Light'
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = im; nt.links.new(uvn.outputs['UV'], n.inputs['Vector'])
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n; added.append((nt, n, uvn))
    sc.cycles.samples = spp or SPP; sc.cycles.use_denoising = False
    b = sc.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = light, light, not light
    b.normal_space = 'OBJECT'
    b.margin = 8 if QUICK else 16; b.use_clear = True; b.target = 'IMAGE_TEXTURES'
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    uvs = o.data.uv_layers; uvs.active = uvs['Light']        # bake writes pixels through the ACTIVE uv map
    bpy.ops.object.bake(type=kind)
    uvs.active = uvs['UVMap']
    for nt, n, uvn in added: nt.nodes.remove(n); nt.nodes.remove(uvn)
    return im


def guides(o, size):
    """Albedo and normal guide images (in lightmap space) so OIDN keeps edges and texture boundaries crisp."""
    alb = bake_light(o, size, 'DIFFUSE', light=False, spp=4, tag='A')
    nor = bake_light(o, size, 'NORMAL', spp=4, tag='N')
    px = np.empty(size * size * 4, np.float32); nor.pixels.foreach_get(px); px = px.reshape(-1, 4)
    px[:, :3] = px[:, :3] * 2 - 1; nor.pixels.foreach_set(px.ravel())        # 0..1 encoding -> -1..1 for OIDN
    return alb, nor


def denoise(im, alb=None, nor=None):
    """OIDN via the compositor (with albedo + normal guides when given); the Composite result is written to an EXR
    and read back (the Viewer node stays empty in background mode). Falls back to the raw bake."""
    try:
        sc.use_nodes = True; tree = sc.node_tree; tree.nodes.clear()
        a = tree.nodes.new('CompositorNodeImage'); a.image = im
        d = tree.nodes.new('CompositorNodeDenoise'); d.use_hdr = True
        if hasattr(d, 'prefilter'): d.prefilter = 'ACCURATE'
        c = tree.nodes.new('CompositorNodeComposite')
        tree.links.new(a.outputs[0], d.inputs['Image']); tree.links.new(d.outputs[0], c.inputs[0])
        for img, sock in ((alb, 'Albedo'), (nor, 'Normal')):
            if img is not None:
                g = tree.nodes.new('CompositorNodeImage'); g.image = img; tree.links.new(g.outputs[0], d.inputs[sock])
        eng = sc.render.engine; sc.render.engine = 'BLENDER_WORKBENCH'
        sc.render.resolution_x, sc.render.resolution_y = im.size; sc.render.resolution_percentage = 100
        st = sc.render.image_settings; st.file_format = 'OPEN_EXR'; st.color_depth = '32'
        exr = OUT / f'_dn_{im.name}.exr'; sc.render.filepath = str(exr)
        hidden = [ob for ob in sc.objects if not ob.hide_render]
        for ob in hidden: ob.hide_render = True
        bpy.ops.render.render(write_still=True)
        for ob in hidden: ob.hide_render = False
        sc.render.engine = eng; sc.use_nodes = False
        vi = bpy.data.images.load(str(exr))
        px = np.empty(vi.size[0] * vi.size[1] * 4, np.float32); vi.pixels.foreach_get(px)
        out = px.reshape(vi.size[1], vi.size[0], 4)[..., :3]
        bpy.data.images.remove(vi); exr.unlink()
        if out.shape[:2] == (im.size[1], im.size[0]) and np.isfinite(out).all() and out.max() > 0:
            log('  denoised'); return out
        log('  denoise output unusable, using raw')
    except Exception as e:
        log('  denoise failed:', e)
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px)
    return px.reshape(im.size[1], im.size[0], 4)[..., :3]


def export(objs, path, draco=True, attributes=False):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    extra = {'export_attributes': True, 'export_vertex_color': 'NONE'} if attributes else {}
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='NONE', **extra,
                              export_extras=True, export_apply=True, export_lights=False, export_cameras=False,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT', export_yup=True,
                              export_draco_mesh_compression_enable=draco and not QUICK, export_draco_mesh_compression_level=6,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10,
                              export_draco_texcoord_quantization=14, export_draco_generic_quantization=12)


MOODS = opt('--moods', 'day,night').split(',')
SUN = next((o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), None)
BG = sc.world.node_tree.nodes['Background']; BG_DAY = BG.inputs['Strength'].default_value


def set_mood(mood):
    """day: sun + sky + lamps. night (dusk): no sun, a faint blue sky, every lamp, cove and facade light on."""
    night = mood == 'night'
    if SUN: SUN.hide_render = night
    for o in sc.objects:
        if o.name.startswith('dayfill'): o.hide_render = night
    BG.inputs['Strength'].default_value = .045 if night else BG_DAY


def fill_buried(col, ev, co=None, rounds=40):
    """Vertices inside or behind something else (a batten on its board, a print on a slatted wall) see no light at all and
    would fade the visible surface next to them to black. They take the light of their lit neighbours;
    a part with every vertex buried (a spindle let into its rails, a cane panel in its frame) takes the nearest lit light, given co."""
    lum = col[:, :3].mean(1); ok = lum > 1e-3
    for _ in range(rounds):
        if ok.all(): break
        acc = np.zeros((len(col), 3), np.float32); cnt = np.zeros(len(col), np.float32)
        for a, b in ((0, 1), (1, 0)):
            e = ev[ok[ev[:, b]] & ~ok[ev[:, a]]]; np.add.at(acc, e[:, a], col[e[:, b], :3]); np.add.at(cnt, e[:, a], 1)
        new = cnt > 0
        if not new.any(): break
        col[new, :3] = acc[new] / cnt[new, None]; ok |= new
    if co is not None and ok.any() and not ok.all():
        from mathutils.kdtree import KDTree
        lit = np.flatnonzero(ok); t = KDTree(len(lit))
        for k, i in enumerate(lit): t.insert(co[i], k)
        t.balance()
        for i in np.flatnonzero(~ok): col[i, :3] = np.mean([col[lit[k], :3] for _, k, _ in t.find_n(co[i], 12)], axis=0)
    return col


_c = fill_buried(np.array([[1, 1, 1, 1], [0, 0, 0, 1], [0, 0, 0, 1]], np.float32), np.array([[1, 2]]), np.eye(3)); assert _c[1, 0] == 1 and _c[2, 0] == 1
_c = fill_buried(np.array([[1, 1, 1, 1], [0, 0, 0, 1], [0, 0, 0, 1], [.5, .5, .5, 1]], np.float32), np.array([[0, 1], [1, 2], [2, 3]])); assert _c[1, 0] == 1 and _c[2, 0] == .5 and _c[3, 0] == .5


def bake_plants(zone):
    """Plants: light baked into per-vertex colours (one float attribute per mood, _LDAY / _LNIGHT). Thin leaves
    bake badly into a lightmap; per-vertex light keeps soft shading and occlusion on every leaf."""
    plants = [o for o in sc.objects if o.name.startswith(('plt_', 'mdl_')) and o.get('zone') == zone]     # plants + props
    if not plants: return None
    for p in plants:
        if p.name.startswith('mdl_') and p.data.users == 1: split_sharp(p)
    bpy.ops.object.select_all(action='DESELECT')
    for p in plants: p.select_set(True)
    bpy.context.view_layer.objects.active = plants[0]
    if len(plants) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = f'plants_{zone}'; me = o.data
    for uv in list(me.uv_layers)[1:]: me.uv_layers.remove(uv)
    if me.uv_layers: me.uv_layers[0].name = 'UVMap'
    for mood in MOODS:
        set_mood(mood)
        name = '_L' + mood.upper()
        a = me.color_attributes.get(name) or me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
        me.color_attributes.active_color = a
        sc.cycles.samples = 32 if QUICK else 160 if len(me.vertices) > 250000 else max(256, SPP * 2)     # big tree meshes: vertices are dense, fewer samples suffice
        b = sc.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = True, True, False; b.target = 'VERTEX_COLORS'
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='DIFFUSE')
        b.target = 'IMAGE_TEXTURES'
        # one smoothing pass over neighbours softens per-vertex sampling noise
        n = len(me.vertices); col = np.empty(n * 4, np.float32); a.data.foreach_get('color', col); col = col.reshape(n, 4)
        ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2); col = fill_buried(col, ev, np.array([v.co[:] for v in me.vertices]))
        acc = col.copy(); cnt = np.ones(n, np.float32)
        np.add.at(acc, ev[:, 0], col[ev[:, 1]]); np.add.at(acc, ev[:, 1], col[ev[:, 0]])
        np.add.at(cnt, ev[:, 0], 1); np.add.at(cnt, ev[:, 1], 1)
        col = .5 * col + .5 * acc / cnt[:, None]; col[:, 3] = 1
        a.data.foreach_set('color', col.ravel())
        log('  plants baked', mood, n, 'vertices')
    set_mood('day')
    export([o], WEB / 'zones' / f'{zone}_plants.glb', draco=False, attributes=True)
    return f'zones/{zone}_plants.glb'


def door_tones(o):
    """Light on each face of a door leaf: median over a dense grid on its broad faces. (Its own vertices sit in the panel
    grooves and the frame gap, which read nearly black.)"""
    me = o.data.copy(); t = o.copy(); t.data = me; sc.collection.objects.link(t); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.y) < .9 or f.calc_area() < .01], context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(7):
        e = [e for e in bm.edges if e.calc_length() > .09]
        if not e: break
        bmesh.ops.subdivide_edges(bm, edges=e, cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); out = {}; n = len(me.vertices)
    if n:
        o.hide_render = True; t.hide_render = False; co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); y = co.reshape(n, 3)[:, 1]
        for mood in MOODS:
            set_mood(mood); a = me.color_attributes.new('T' + mood, 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a
            sc.cycles.samples = 64; b = sc.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = True, True, False; b.target = 'VERTEX_COLORS'
            bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t; bpy.ops.object.bake(type='DIFFUSE'); b.target = 'IMAGE_TEXTURES'
            col = np.empty(n * 4, np.float32); a.data.foreach_get('color', col); col = col.reshape(n, 4)[:, :3]
            lum = col.mean(1); out[mood] = {}
            for s_ in (-1, 1):                                    # lit faces only: the leaf's inner layers are buried and read zero
                k_ = (y * s_) >= 0; k_ &= lum > .08 * np.percentile(lum[k_], 95) if k_.any() else k_
                if k_.any(): out[mood][s_] = np.median(col[k_], axis=0)
        o.hide_render = False
    bpy.data.objects.remove(t); bpy.data.meshes.remove(me); return out


def bake_doors():
    """Moving door leaves: light per vertex like the plants, each leaf lit alone in its starting position, exported shut-pose-free
    (geometry in hinge space; the viewer places and turns them from layout.json)."""
    doors = sorted((o for o in sc.objects if o.name.startswith('dor_')), key=lambda o: o.name)
    for o in doors:
        me = o.data; o.hide_render = False; tones = door_tones(o)
        for mood in MOODS:
            set_mood(mood); name = '_L' + mood.upper(); a = me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a
            sc.cycles.samples = 32 if QUICK else 256; b = sc.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = True, True, False; b.target = 'VERTEX_COLORS'
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE'); b.target = 'IMAGE_TEXTURES'
            n = len(me.vertices); col = np.empty(n * 4, np.float32); a.data.foreach_get('color', col); col = col.reshape(n, 4)
            for s in (-1, 1):                                     # one even tone per side: no baked shadow travels with the leaf
                co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); m = (co.reshape(n, 3)[:, 1] * s) >= 0; tone = tones.get(mood, {}).get(s, np.median(col[m, :3], axis=0)); col[m, :3] = tone * (.88 + .12 * np.clip(col[m, :3] / np.maximum(tone, 1e-5), 0, 2))
            col[:, 3] = 1; a.data.foreach_set('color', col.ravel())
        o.hide_render = True
    set_mood('day')
    for o in doors: o.matrix_world = Matrix.Identity(4)
    if doors: export(doors, WEB / 'zones' / 'doors.glb', draco=False, attributes=True); log('doors', len(doors))
    return 'zones/doors.glb' if doors else None


def vbake(o, smooth=True):
    """Per-vertex light for one mesh, one float attribute per mood (_LDAY / _LNIGHT), as the plants and props get."""
    split_sharp(o); me = o.data
    for mood in MOODS:
        set_mood(mood); name = '_L' + mood.upper()
        a = me.color_attributes.get(name) or me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a
        sc.cycles.samples = int(opt('--vspp', 256 if QUICK else 2048)); b = sc.render.bake; b.use_pass_direct, b.use_pass_indirect, b.use_pass_color = True, True, False; b.target = 'VERTEX_COLORS'
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE')
        b.target = 'IMAGE_TEXTURES'
        n = len(me.vertices); col = np.empty(n * 4, np.float32); a.data.foreach_get('color', col); col = col.reshape(n, 4)
        if smooth:
            ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2); col = fill_buried(col, ev, np.array([v.co[:] for v in me.vertices]))
            acc = col.copy(); cnt = np.ones(n, np.float32); np.add.at(acc, ev[:, 0], col[ev[:, 1]]); np.add.at(acc, ev[:, 1], col[ev[:, 0]])
            np.add.at(cnt, ev[:, 0], 1); np.add.at(cnt, ev[:, 1], 1); col = .5 * col + .5 * acc / cnt[:, None]
        col[:, 3] = 1; a.data.foreach_set('color', col.ravel())
    set_mood('day')


def _render_exr(path):
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path)); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    return px.reshape(h, w, 4)[..., :3].mean(axis=2)


def _save_grey(arr, path):
    h, w = arr.shape; im = bpy.data.images.new(path.stem, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = arr; im.pixels.foreach_set(px.ravel())
    im.filepath_raw = str(path); im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def _blur(a, sig):
    r = max(1, int(sig * 3)); g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sig * sig)); g /= g.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), g, 'valid'), ax, a)
    return a


SHADOW_GAMMA = .6     # the viewer multiplies after tone mapping, which compresses bright floors: the full linear ratio looks too dark there


def _shadow_ratio(shad, bare, fade):
    """Shadowed / bare floor, clean enough to lie on a smooth floor: no value where the floor sees no light (inside walls:
    those pixels take their neighbours', never black), light blur, and faded to 1 (no shadow) over the outer `fade` pixels."""
    ok = (bare > .02 * np.median(bare[bare > 1e-4]) if (bare > 1e-4).any() else bare > 1).astype(np.float32)
    ratio = np.where(ok > 0, np.clip(shad / np.maximum(bare, 1e-6), 0, 1), 0)
    w = _blur(ok, 1.2); ratio = np.where(w > .05, _blur(ratio, 1.2) / np.maximum(w, .05), 1.)
    h, wd = ratio.shape; j, i = np.mgrid[0:h, 0:wd]
    t = np.clip(np.minimum.reduce([i, j, wd - 1 - i, h - 1 - j]) / fade, 0, 1); t = t * t * (3 - 2 * t)
    return np.clip(1 - (1 - ratio) * t, 0, 1) ** SHADOW_GAMMA


def _floor_top(x0, y0, x1, y1, z0):
    """Top of the floor finish (rug included) under a spot, so its shadow lies on the rug and not beneath it."""
    lz = min(layout['levelsZ'], key=lambda v: abs(v - z0)); dg = bpy.context.evaluated_depsgraph_get(); best = lz
    for x in np.linspace(x0, x1, 24):
        for y in np.linspace(y0, y1, 24):
            z = lz + .06
            for _ in range(30):
                hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)), distance=z - lz + .01)
                if not hit: break
                if not ob.name.startswith(('opt_', 'dor_', 'mdl_', 'plt_')): best = max(best, loc.z); break
                z = loc.z - 1e-4
    return best


def bake_choices():
    """Furniture choices (lib.choices): each choice lit alone over the empty floor, exported on its own
    (choices/<spot>_<k>.glb, world position, per-vertex light), with a top-down shadow image per mood (shadowed floor
    / bare floor, 1 = no shadow; the viewer multiplies it onto the floor) and a thumbnail. Writes furniture.json."""
    CH = json.load(open(OUT / 'choices.json')); D = WEB / 'choices'; D.mkdir(exist_ok=True); tmp = OUT / 'choice_tmp'; tmp.mkdir(exist_ok=True)
    allopt = [o for o in sc.objects if o.name.startswith('opt_')]
    spots_xy = {s['name']: s for s in layout['spots']}
    cam = bpy.data.objects.new('choice_cam', bpy.data.cameras.new('choice_cam')); sc.collection.objects.link(cam); sc.camera = cam
    keep = (sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples)
    out = []
    SHADOWS = '--shadows-only' in argv                                            # redo the floor shadows, keep pieces and thumbnails
    THUMBS = '--thumbs-only' in argv                                              # redo thumbnails, keep everything else
    if THUMBS or SHADOWS: assert (WEB / 'furniture.json').exists()
    only = opt('--spots', '').split(',') if '--spots' in argv else None          # --spots a,b: redo just these
    old = {s['key']: s for s in json.load(open(WEB / 'furniture.json'))['spots']} if (only or THUMBS or SHADOWS) and (WEB / 'furniture.json').exists() else {}
    for spot, e in CH.items():
        if only and spot not in only:
            if spot in old: out.append(old[spot])
            continue
        objs = [[sc.objects[n] for n in names] for names in e['objects']]
        pts = [o.matrix_world @ v.co for ch_ in objs for o in ch_ for v in o.data.vertices]
        x0, y0, z0 = (min(p[i] for p in pts) for i in range(3)); x1, y1 = (max(p[i] for p in pts) for i in range(2))
        x0, y0, x1, y1 = x0 - .4, y0 - .4, x1 + .4, y1 + .4; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ent = {'key': spot, 'room': e['room'], 'labels': e['labels'], 'z': round(z0, 3), 'shadow': [round(v, 3) for v in (x0, y0, x1, y1)], 'choices': []}
        M, px = .8, .03; sx0, sy0, sx1, sy1 = x0 + .4 - M, y0 + .4 - M, x1 - .4 + M, y1 - .4 + M          # room for the shadow to die out
        ent['shadow'] = [round(v, 3) for v in (sx0, sy0, sx1, sy1)]; ent['z'] = round(_floor_top(sx0, sy0, sx1, sy1, z0), 3); bares = {}
        for k, ch_ in enumerate(objs):
            for o in allopt: o.hide_render = True
            if THUMBS: rec = None; set_mood('day')
            else:
                # shadow: camera straight down, the piece casts but is not seen
                cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(sx1 - sx0, sy1 - sy0); cam.data.clip_start = .01; cam.data.clip_end = 3.
                cam.location = (cx, cy, z0 + 2.4); cam.rotation_euler = (0, 0, 0)
                sc.render.resolution_x = max(8, round((sx1 - sx0) / px)); sc.render.resolution_y = max(8, round((sy1 - sy0) / px)); sc.render.resolution_percentage = 100
                sc.cycles.samples = 64 if QUICK else 512; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
                rec = {'glb': f'choices/{spot}_{k}.glb', 'thumb': f'choices/{spot}_{k}.jpg', 'items': sorted({n.split('|')[-1] for n in e['objects'][k]})}
                for mood in MOODS:
                    set_mood(mood)
                    if mood not in bares: bares[mood] = _render_exr(tmp / 'bare.exr')
                    for o in ch_: o.hide_render = False; o.visible_camera = False
                    shad = _render_exr(tmp / 'shad.exr')
                    for o in ch_: o.hide_render = True; o.visible_camera = True
                    _save_grey(_shadow_ratio(shad, bares[mood], .6 / px), D / f'{spot}_{k}_{mood}.png'); rec[mood] = f'choices/{spot}_{k}_{mood}.png'
                set_mood('day'); sc.cycles.use_denoising = False
                if SHADOWS: ent['choices'].append({**old[spot]['choices'][k], **rec}); log('  shadow', spot, k); continue
            # thumbnail: from the room's standing spot toward the piece
            for o in ch_: o.hide_render = False
            st = spots_xy.get(e['room']); d = Vector(((st['x'] - cx), (st['y'] - cy), 0)) if st else Vector((0, -1, 0))
            d = d.normalized() if d.length > .1 else Vector((0, -1, 0)); span = max(x1 - x0, y1 - y0)
            cam.data.type = 'PERSP'; cam.data.lens = 30; cam.data.clip_end = 100.
            cam.location = Vector((cx, cy, z0 + .9 + .3 * span)) + d * (1.0 + .9 * span)
            tgt = Vector((cx, cy, z0 + .35)); ray = cam.location - tgt; L = ray.length; ray.normalize(); dg = bpy.context.evaluated_depsgraph_get(); t = .05
            while t < L:                                   # stop in front of the first wall/ceiling between piece and camera (pieces and props near it don't count)
                hit, loc, _, _, ob, _ = sc.ray_cast(dg, tgt + ray * t, ray, distance=L - t)
                if not hit: break
                t2 = (loc - tgt).length
                if ob.hide_render or ob.name.startswith('opt_') or t2 < 1.2: t = t2 + .02; continue
                L = max(1.2, t2 - .15); break
            cam.location = tgt + ray * L
            cam.rotation_euler = (Vector((cx, cy, z0 + .35)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.resolution_x = sc.render.resolution_y = 256; sc.cycles.samples = 64 if QUICK else 384; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
            sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 82; sc.render.filepath = str(D / f'{spot}_{k}.jpg'); bpy.ops.render.render(write_still=True)
            if THUMBS:
                for o in ch_: o.hide_render = True
                continue
            # the piece itself: joined copy, lit alone over the empty floor
            bpy.ops.object.select_all(action='DESELECT'); cps = []
            for o in ch_:
                c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); c.hide_render = False; cps.append(c)
            for o in ch_: o.hide_render = True
            for c in cps: c.select_set(True)
            bpy.context.view_layer.objects.active = cps[0]
            if len(cps) > 1: bpy.ops.object.join()
            j = bpy.context.view_layer.objects.active; j.name = f'choice_{spot}_{k}'
            for uv in list(j.data.uv_layers)[1:]: j.data.uv_layers.remove(uv)
            vbake(j); export([j], D / f'{spot}_{k}.glb', draco=False, attributes=True)
            bpy.data.objects.remove(j)
            ent['choices'].append(rec); log('  choice', spot, k)
        out.append(old[spot] if THUMBS else ent)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples = keep
    sc.render.image_settings.file_format = 'PNG'; bpy.data.objects.remove(cam); shutil.rmtree(tmp, ignore_errors=True)
    json.dump({'spots': out}, open(WEB / 'furniture.json', 'w'), indent=1); log('choices', len(out), 'spots')
    return 'furniture.json'


# ---------------------------------------------------------------- run
manifest = {'zones': {}, 'layout': 'layout.json'}
if (WEB / 'scene.json').exists():
    manifest = json.load(open(WEB / 'scene.json')); manifest.setdefault('zones', {})
for m in bpy.data.materials:                             # metals have no diffuse response: bake their light as if matte
    p = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes and m.node_tree else None
    if p: p.inputs['Metallic'].default_value = 0.
glass = [o for o in sc.objects if o.name.endswith('_glass')]
for o in sc.objects:
    if o.name.startswith('dor_'): o.hide_render = True        # doors leave no shadow on the rooms: they move
for o in glass: o.hide_render = True                     # daylight through windows and over water
for o in sc.objects:
    if o.name.startswith('opt_'): o.hide_render = True        # furniture choices: the rooms are baked with those spots empty
for zone in ZONES:
    objs = objs_of(zone)
    if not objs: continue
    log('zone', zone, len(objs), 'objects')
    o = join(objs, f'bake_{zone}')
    o = weld_paint(o); light_uv(o); log('  uv ready,', len(o.data.polygons), 'faces')
    alb, nor = guides(o, RES[zone]); log('  guides baked')
    for mood in MOODS:
        set_mood(mood)
        im = bake_light(o, RES[zone]); log('  baked', mood, RES[zone], SPP, 'spp')
        arr = denoise(im, alb, nor)
        np.save(NPY / f'light_{zone}{"" if mood == "day" else "_" + mood}.npy', arr.astype(np.float16)); log('  lightmap saved (npy)')
        bpy.data.images.remove(im)
    set_mood('day'); bpy.data.images.remove(alb); bpy.data.images.remove(nor)
    export([o], WEB / 'zones' / f'{zone}.glb')
    fx = objs_of(zone, '_fx') + objs_of(zone, '_glass')
    if fx: export(fx, WEB / 'zones' / f'{zone}_fx.glb')
    pl = bake_plants(zone)
    manifest['zones'][zone] = {'glb': f'zones/{zone}.glb', 'fx': f'zones/{zone}_fx.glb' if fx else None, 'light': f'light/{zone}.jpg',
                               'moods': MOODS, 'plants': pl}
    log('  exported')

if '--nodoors' not in argv and '--choices-only' not in argv: manifest['doors'] = bake_doors()
if '--nochoices' not in argv and '--doors-only' not in argv: manifest['furniture'] = bake_choices()
manifest['sun'] = layout.get('sun'); manifest['quick'] = QUICK
json.dump(manifest, open(WEB / 'scene.json', 'w'), indent=1)
log('done', ZONES)
