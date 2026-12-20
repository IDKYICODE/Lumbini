"""Look at film furniture on its own:  blender -b -P blender/studio.py -- out.jpg 'sofa_module(2.6,3)' 'bed_master()' ...
Each argument is an expression evaluated in its own spot of a grid; '@az,el,dist' after it sets the camera."""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from lib import *          # noqa: F401,F403
import lib
sc = reset()
from kit import *          # noqa: F401,F403
lib.SWAP.update({'weave.jpg': 'rough_linen_g.jpg', 'velvet.jpg': 'velour_velvet_g.jpg', 'boucle.jpg': 'knitted_fleece_g.jpg', 'marble.jpg': 'marble_01_g.jpg'})
for m_ in list(lib._mats.values()):
    if m_.get('tex') in lib.SWAP: retex(m_, lib.SWAP[m_['tex']])
from film import *         # noqa: F401,F403
import numpy as np


def machines():
    import rooms
    box(-.45, -.45, .0, .6, .02, .4, rooms.KWAL)
    with pose(0, 0, .4):
        with piece('m1', 'decor') as it: rooms.espresso()
    with pose(.38, 0, .4):
        with piece('m2', 'decor') as it: rooms.water_station()


def table_top():
    marble_coffee_table()
    with frame(.35, -.48, .4, 0): ring_figure()
    with frame(-.05, .1, .4, 0): rose_bouquet()
    with frame(-.4, -.1, .4, 20): open_book()


def dining():
    dining_table()
    for s in (-1, 1):
        for x in (-.68, 0, .68):
            with frame(x, s * .64, 0, 0 if s > 0 else 180): round_back_chair()
            with frame(x, s * .3, .755, 180 if s > 0 else 0): place_setting()
    with frame(-.3, 0, .755, 0): cotton_vase()
    with frame(.4, 0, .755, 0): plant_box()
    loop_pendant(2.6, 1.6)


def guest_side():
    nightstand_guest()
    with frame(0, -.2, .545, 0): mushroom_lamp()
    with frame(1., -.3, 0, 0): nightstand_taupe()
    rod_pendant(0, -1.4, .8, 1.4); cone_pendant(.5, -1.4, .7, 1.4); squiggle_sconce(1, 0, 1.2); marble_disc(0, 0, 1.4)


def desk():
    with piece('desk'): box(-.65, -.6, -.15, .65, 0, 0, OAKL, bevel=.006)
    desk_items()


a = sys.argv[sys.argv.index('--') + 1:]; out, ex = a[0], a[1:]; n = math.ceil(math.sqrt(len(ex)))
W, H = 1800 // n, 1200 // n; sheet_ = np.zeros((H * math.ceil(len(ex) / n), W * n, 4), np.float32); sheet_[..., 3] = 1
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, .97, .93, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(35))); bpy.context.object.data.energy = 3; bpy.context.object.data.angle = .05
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
jobs = []
with zone('gf'):
    for i, e in enumerate(ex):
        e, _, v = e.partition('@')
        with frame(i * 40, 0, 0, 0):
            with item('all') as rec: exec(e)
            box(-6, -6, -.02 if e != 'desk()' else -.8, 6, 6, 0 if e != 'desk()' else -.75, mat('floorS', '#B9AFA3', .7)); jobs.append((rec, [float(q) for q in v.split(',')] if v else [-35, 22, 1.]))
for o in lib.MODELS: print('PIECE', o.name, len(o.data.polygons))
for name, zo in lib.ZONES.items():
    me = bpy.data.meshes.new(name); me.from_pydata(zo.V, [], zo.F); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for q in zo.UV for c in q])
    for m_ in zo.mats: me.materials.append(m_)
    me.polygons.foreach_set('material_index', zo.FM); sc.collection.objects.link(bpy.data.objects.new(name, me))
sc.render.resolution_x, sc.render.resolution_y = W, H; sc.cycles.samples = 64; sc.cycles.use_denoising = True
for i, (rec, (az, el, k)) in enumerate(jobs):
    lo, hi = Vector(rec['lo']), Vector(rec['hi']); c = (lo + hi) / 2; R = (hi - lo).length * 1.12 * k; q = math.radians
    cam.location = c + Vector((math.sin(q(az)) * math.cos(q(el)), -math.cos(q(az)) * math.cos(q(el)), math.sin(q(el)))) * R; cam.data.clip_start = .01
    cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = str(lib.OUT / '_st.png'); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H, W, 4); bpy.data.images.remove(im)
    r_, c_ = divmod(i, n); y0 = sheet_.shape[0] - H * (r_ + 1); sheet_[y0:y0 + H, c_ * W:(c_ + 1) * W] = px
im = bpy.data.images.new('s', sheet_.shape[1], sheet_.shape[0]); im.pixels.foreach_set(sheet_.ravel()); im.filepath_raw = out; im.file_format = 'JPEG'; im.save(); print('STUDIO', out)
