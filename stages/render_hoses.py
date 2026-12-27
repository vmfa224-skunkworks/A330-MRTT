# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Review pictures of the hose stage: blender -b F.blend -P stages/render_hoses.py -- --out DIR [--only name,name] [--drogue-png FILE]
Back faces culled like DCS, dark sky, lamps glow is not simulated. Poses = DCS argument values through tools/frame.py's Poser."""
import sys, os, math, bpy
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'tools')]
import frame, hose_geom as G
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]; g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
out = g('--out'); os.makedirs(out, exist_ok=True); only = g('--only', '').split(','); sc = bpy.context.scene
if g('--drogue-png') and bpy.data.images.get('a330_drogue'): im = bpy.data.images['a330_drogue']; im.filepath = os.path.abspath(g('--drogue-png')); im.reload()
P = frame.Poser()
for m in bpy.data.materials: m.use_backface_culling = True
sc.render.engine = 'BLENDER_EEVEE_NEXT' if bpy.app.version < (5, 0, 0) else 'BLENDER_EEVEE'
w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.17, .25, .36, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = .8
for r, e in (((40, -25, 30), 3.5), ((70, 20, -140), 1.2), ((180, 0, 0), .8)):
    s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = e; s.rotation_euler = [math.radians(v) for v in r]; sc.collection.objects.link(s)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .02; cam.data.clip_end = 3000
E = V(G.EXIT); B = V(G.layout.basket_point('left')); mid = (E + B) / 2; mr = lambda v: V((v.x, -v.y, v.z))
seat = B + V((-14, 1.5, 1.2)); seatr = mr(seat)                    # eyes of a receiver about 14 m behind the basket
both = lambda r, l=1, **k: {42: r, 71: r, 72: l, **{int(x[1:]): v for x, v in k.items()}}
side = (mid + V((0, 34, 0)), mid, 40); close = (B + V((-1.6, 1.9, .7)), B + V((.55, 0, .05)), 40)
tail = (E + V((-2.6, 1.9, -2.2)), E + V((.45, 0, 0)), 42); wide = (V((-85, 0, 1)), V((-15, 0, -2)), 40)
S = {
    'stowed_tail': (tail, both(0, 0)), 'out_tail': (tail, both(1)), 'half_tail': (tail, both(.5, 0)),
    'stowed_seat': ((seat, E, 60), both(0, 0)), 'half_seat': ((seat, mid, 45), both(.5, 0)), 'trailed_seat': ((seat, mid, 45), both(1)),
    'trailed_wide': (wide, both(1)), 'half_wide': (wide, both(.5, 0)), 'stowed_wide': (wide, both(0, 0)),
    'trailed_side': (side, both(1)), 'half_side': (side, both(.5, 0)),
    'low010_side': ((E + V((-1, 7, 0)), E + V((-1, 0, 0)), 40), both(.10, 0)), 'low006_side': ((E + V((-1, 7, 0)), E + V((-1, 0, 0)), 40), both(.06, 0)), 'low003_side': ((E + V((-1, 7, 0)), E + V((-1, 0, 0)), 40), both(.03, 0)),
    'slinky_side': (side, both(.95, 0, _950=.30, _953=.30)), 'droop_side': (side, both(.95, 0, _951=1, _954=1)), 'whip_side': (side, both(1, 1, _952=.45, _955=.45)),
    'slinky_seat': ((seat, mid, 45), both(.95, 0, _950=.30)), 'droop_seat': ((seat, mid, 45), both(.95, 0, _951=1)), 'whip_seat': ((seat, mid, 45), both(1, 1, _952=.45)),
    'basket_close': (close, both(1)), 'slinky_basket': ((B + V((1.5, 6, .5)), B + V((2.2, 0, .3)), 40), both(.99, 0, _950=.16)),
    'exit_side': ((E + V((-1, 4.2, -.4)), E + V((-1, 0, -.1)), 40), both(1)), 'exit_far20': ((E + V((-20, 2, -5)), E + V((-4, 0, -.6)), 90), both(1)),
    'mirror_swing_wide': (wide, {**both(1), 44: .8, 48: -.8}),
}
P.pose(both(1)); sc.render.resolution_x, sc.render.resolution_y = 1280, 720
for n, ((c, t, lens), args) in S.items():
    if only != [''] and n not in only: continue
    P.pose(args); cam.location = c; cam.data.lens = lens; cam.rotation_euler = (V(t) - V(c)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f'hoses_{n}.png'); bpy.ops.render.render(write_still=True); print('RENDER', n, args)
