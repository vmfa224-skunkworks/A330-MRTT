# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""BOOM TYPE of the A330: rigs the boom and the pilot director lights, and turns the hose pods into static stowed pods. All numbers from layout.BOOM_RIG.
blender -b IN.blend --python-exit-code 1 -P stages/add_boom.py -- --out OUT.blend [--set key=value ...]
IN = the finished hose aircraft (after add_hoses.py and lights_a330.py: it needs the materials Drogue and DrogueGlow) with the split boom parts of the fuselage family.
--set   any number of BOOM_RIG for a trial, by path: --set pitch.deg_per_unit=15 --set telescope.v0=0.7 ; also side.axis_tilt_deg (0 = square to the boom)
What it used is written into the scene (custom property a330_boom_rig): check_boom.py measures against that.

Node tree (every node has ONE animation on ONE value about / along ONE axis; all values 0 = the pose the parts were built in, to the micron):
  a330_boom_lower      42, about Y through the pivot          a330_boom_pitch   43, the same axis, + = up
    a330_boom_axis     static: local X along the boom toward the pivot, Z = the boom's own up
      a330_boom_side   44, about that Z, + = toward the right wing        AIR_REFUELING_BOOM_JOINT, shell, mouth lining
        a330_boom_hingeL / R   static, Z along the blade; below it, only when their numbers are not 0, a330_boom_rudlowL / R (42) and a330_boom_rudtrimL / R (43):
                               the game does not fly the ruddervators, so the model does
          a330_boom_rudL / R   71, + = trailing edge down on both
        a330_boom_slide        42, inner tube, AIR_REFUELING_BOOM at the nozzle's end
  a330_boomlamp_L1_on .. R5_on     lit copies of the ten lenses, drawn on 73 (left) / 74 (right) only in their band"""
import sys, os, json, math, copy, re, bpy, bmesh
from math import radians, degrees, cos, sin
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import layout as L
from mathutils import Vector as V, Matrix
A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
OUT = os.path.abspath(opt('--out')); B = copy.deepcopy(L.BOOM_RIG); N = B['objects']
def die(t): print('BOOM ERROR', t); sys.stdout.flush(); os._exit(3)
B['side'].setdefault('axis_tilt_deg', 0.0); B['ruddervators'].setdefault('trim_lower_deg', 0.0); B['ruddervators'].setdefault('trim_pitch_deg', 0.0)
for i, a in enumerate(A):
    if a != '--set': continue
    for q in A[i+1:]:
        if q.startswith('--'): break
        k, v = q.split('=', 1); d = B; *p, last = k.split('.')
        for s in p: d = d.get(s) if isinstance(d, dict) else None
        if not isinstance(d, dict) or not isinstance(d.get(last), (int, float)): die(f'--set {k}: no such number in BOOM_RIG')
        d[last] = float(v)
T = B['telescope']
if not T['v0'] < T['v1'] <= 1: die(f'telescope ends at {T["v1"]}')

if not hasattr(bpy.types.Object, 'VISIBLE'): bpy.types.Object.VISIBLE = bpy.props.BoolProperty(default=True)      # machine without ED's add-on
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; D = bpy.data.objects
if 'a330_boom_lower' in D: die('this blend already has the boom rig')
names = [v % i if '%d' in v else v for k, v in N.items() for i in (range(1, 6) if '%d' in v else (0,))]
if miss := [n for n in names if n not in D]: die(f'parts missing: {miss}')
if miss := [m for m in ('Drogue', 'DrogueGlow') if m not in bpy.data.materials]: die(f'materials missing: {miss}: run add_hoses.py and lights_a330.py first')
if 'a330_fuselage_ruddervators_dark' in D: die('one-piece ruddervators: the boom parts are not split')


def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []
def arg_of(o): m = re.match(r'(\d+)_', o.animation_data.action.name) if o.animation_data and o.animation_data.action else None; return int(m[1]) if m else None
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)


# ================================================================== 1. pods: stowed baskets static, everything on a hose value gone
def stow_static():
    H = {v for s in ('left', 'right') for v in (L.HOSE[s]['reel'], *L.HOSE[s]['swing'], L.HOSE[s]['lamp'], *L.HOSE[s]['wave'])}; HN = re.compile(r'a330_(swing4|line_|reel_|lift_|level_|tilt_|coupling_|basket_|guard_|hose|podlamp_)|Drogue[12]$')
    sc.frame_set(100); bpy.context.view_layer.update()                                      # frame 100 = every value 0
    def drawn(o):
        while o:
            for c in (fcurves(o.animation_data) if o.animation_data and o.animation_data.action else ()):
                if c.data_path == 'VISIBLE' and c.evaluate(100) < .5: return False
            o = o.parent
        return True
    S = [o for o in D if HN.match(o.name)]; keep = [(o, o.matrix_world.copy()) for o in S if o.type == 'MESH' and drawn(o)]
    for o in D:
        if arg_of(o) in H and o not in S: die(f'{o.name} is keyed on hose value {arg_of(o)} but is no hose part')
    for o, M in keep:
        o.animation_data_clear(); o.parent = None; o.matrix_parent_inverse.identity(); o.data = o.data.copy(); o.data.transform(M); o.matrix_basis = Matrix(); o.data.update()
        if 'VISIBLE' in o: del o['VISIBLE']
        if M.determinant() <= 0: die(f'{o.name}: mirrored')
    k = {o for o, _ in keep}; gone = [o for o in S if o not in k]; n = len(gone)
    for o in gone: D.remove(o, do_unlink=True)
    return sorted(o.name for o in k), n
kept, gone = stow_static(); print(f'PODS static: kept {kept}, {gone} hose objects removed')


# ================================================================== 2. rig
import numpy as np
def places():
    sc.frame_set(100); bpy.context.view_layer.update(); r = {}
    for n in names: v = D[n].data.vertices; q = np.empty(len(v)*3); v.foreach_get('co', q); M = np.array(D[n].matrix_world); r[n] = q.reshape(-1, 3) @ M[:3, :3].T+M[:3, 3]
    return r
BEFORE = places()
def action(ob, arg, kind):
    for c in fcurves(ob.animation_data):
        for k in c.keyframe_points: k.interpolation = kind
    ob.animation_data.action.name = f'{arg}_{ob.name}'
def anim(ob, arg, path, axis, keys):
    """one channel: keys [(value, radians or meters)]"""
    ob.animation_data_create(); ob.rotation_mode = 'XYZ'
    for a, v in keys:
        q = [0.0, 0.0, 0.0]; q[axis] = v; setattr(ob, path, q); ob.keyframe_insert(data_path=path, frame=100+100*a)
    action(ob, arg, 'LINEAR')
def empty(name, parent=None, M=Matrix(), size=.3):
    e = D.new(name, None); sc.collection.objects.link(e); e.rotation_mode = 'XYZ'
    if parent: e.parent = parent; e.matrix_parent_inverse.identity()
    e.matrix_basis = M; e.empty_display_size = size; return e
def hang(o, parent):
    """under the node, geometry in the node's own axes, own transform = identity: nothing for the exporter to get wrong"""
    if o.parent or o.animation_data and o.animation_data.action: die(f'{o.name}: has a parent or keys already')
    M = PW[parent.name].inverted() @ o.matrix_world
    if o.data.users > 1: o.data = o.data.copy()
    o.data.transform(M); o.parent = parent; o.matrix_parent_inverse.identity(); o.matrix_basis = Matrix(); o.data.update()
def conn(name, parent, p):
    """x from the nozzle to the pivot, y down, z left"""
    c = empty(name, parent, Matrix.Translation(p) @ Matrix.Rotation(math.pi, 4, 'X'), .4)
    try: c.EDMProps.SPECIAL_TYPE = 'CONNECTOR'
    except Exception: c['EDMProps'] = {'SPECIAL_TYPE': 5}
    return c
ry, rz = (lambda a: Matrix.Rotation(radians(a), 4, 'Y')), (lambda a: Matrix.Rotation(radians(a), 4, 'Z'))
P0 = V(B['pivot']); up0 = B['stowed_up_deg']; bpy.context.view_layer.update()
for k in ('shell', 'tube', 'mouth'):
    if (d := (D[N[k]].matrix_world.translation-P0).length) > .002: print(f'NOTE {N[k]}: its origin is {d*1000:.0f} mm from the pivot of layout.py; the rig turns about layout.py')
lo = B['lower']; swing = up0+lo['down_deg']; tilt = B['side']['axis_tilt_deg']
n1 = empty('a330_boom_lower', None, Matrix.Translation(P0)); n2 = empty('a330_boom_pitch', n1); n3 = empty('a330_boom_axis', n2, ry(up0-tilt)); n4 = empty('a330_boom_side', n3)
n5 = empty('a330_boom_along', n4, ry(tilt)) if tilt else n4                                # only when the sideways axis is not square to the boom
n6 = empty('a330_boom_slide', n5)
F = Matrix.Translation(P0) @ ry(up0); PW = {n4.name: Matrix.Translation(P0) @ ry(up0-tilt), n5.name: F, n6.name: F}; PW[n4.name] = F if not tilt else PW[n4.name]     # world places at all values 0
anim(n1, lo['value'], 'rotation_euler', 1, [(lo['v0'], 0), (lo['v1'], -radians(swing)), (1, -radians(swing))])
r = radians(B['pitch']['deg_per_unit']); anim(n2, B['pitch']['value'], 'rotation_euler', 1, [(-1, -r), (0, 0), (1, r)])
r = radians(B['side']['deg_per_unit']); anim(n4, B['side']['value'], 'rotation_euler', 2, [(-1, -r), (0, 0), (1, r)])
anim(n6, T['value'], 'location', 0, [(0, 0), (T['v0'], 0), (T['v1'], -T['travel'])]+([(1, -T['travel'])] if T['v1'] < 1 else []))
rv = L.BOOM['ruddervators']['v']; an, sw = radians(rv['half_angle_from_vertical_deg']), radians(rv['sweep_deg']); r = radians(B['ruddervators']['deg_per_unit'])
for q, s in (('L', 1), ('R', -1)):
    o = D[N['rud'+q]]; z = V((-sin(sw), s*sin(an)*cos(sw), cos(an)*cos(sw))).normalized(); x = V((1, 0, 0)); x = (x-z*x.dot(z)).normalized()      # in the boom's axes: Z out along the blade, X toward its leading edge
    M = Matrix((x, z.cross(x), z)).transposed().to_4x4(); M.translation = F.inverted() @ o.matrix_world.translation
    h = empty(f'a330_boom_hinge{q}', n5, M); rv_ = B['ruddervators']; tl, tp = radians(rv_['trim_lower_deg']), radians(rv_['trim_pitch_deg'])
    if tl: h = empty(f'a330_boom_rudlow{q}', h); anim(h, lo['value'], 'rotation_euler', 2, [(lo['v0'], 0), (.1, 0), (lo['v1'], -s*tl), (1, -s*tl)])      # still for the first tenth, near the elevators
    if tp: h = empty(f'a330_boom_rudtrim{q}', h); anim(h, B['pitch']['value'], 'rotation_euler', 2, [(-1, s*tp), (0, 0), (1, -s*tp)])
    m = empty(f'a330_boom_rud{q}', h); PW[m.name] = F @ M
    anim(m, B['ruddervators']['value'], 'rotation_euler', 2, [(-1, s*r), (0, 0), (1, -s*r)]); hang(o, m)
for k, n in (('shell', n5), ('mouth', n5), ('tube', n6)): hang(D[N[k]], n)
t = D[N['tube']].data.vertices; e = min(v.co.x for v in t); tip = [v.co for v in t if v.co.x < e+.002]; tip = sum(tip, V())/len(tip); front = max(v.co.x for v in t)
conn(B['connectors']['nozzle'], n6, V((e, 0 if abs(tip.y) < 1e-3 else tip.y, tip.z))); conn(B['connectors']['joint'], n4, (0, 0, 0))
print(f'TUBE {front-e:.2f} m long, nozzle {-e:.3f} m from the pivot, {tip.z:+.3f} m off the shell axis; travel {T["travel"]} m on 42 = {T["v0"]} .. {T["v1"]} ({T["travel"]/(T["v1"]-T["v0"]):.1f} m per unit)')
if front-e < B['tube_min_length']: die('the tube is shorter than layout.tube_min_length')
if abs(-e-B['shell_length']) > .25: die(f'nozzle {-e:.2f} m from the pivot when stowed, the Lua point was laid out for {B["shell_length"]}')
if -front+T['travel'] > B['shell_length']-.45: print(f'NOTE: fully out the front end of the tube stands only {B["shell_length"]+front-T["travel"]:.2f} m inside the mouth')


# ================================================================== 3. pilot director lights
# swatches of the drogue atlas at u 0.76 (add_hoses.py, pod lamps): glass off / lit. Ends red, then amber, middle green: OUR choice, no source for the real A330 colors
SW = dict(red=(.425, .475), amber=(.125, .075), green=(.325, .275));   # unlit = the smoked-glass swatches of a330_drogue.png
COL = ('red', 'amber', 'green', 'amber', 'red'); bands = B['director']['bands']; count = 0
def one_uv(me, v):
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    u = me.uv_layers.new(name='UVMap')
    for q in u.data: q.uv = (.76, v)
def visible(o, arg, a, b):
    f = [round(100+100*x) for x in (a, b)]; o.animation_data_create()
    for t_, on in [(0, False), (f[0]-1, False), (f[0], True)]+([(f[1]-1, True), (f[1], False), (200, False)] if f[1] <= 200 else [(200, True)]): o.VISIBLE = on; o.keyframe_insert(data_path='VISIBLE', frame=t_)
    action(o, arg, 'CONSTANT')
for q, arg in (('L', B['director']['left']), ('R', B['director']['right'])):
    for i in range(1, 6):
        o = D[N['lamps'+q] % i]; col = COL[i-1]; o.data.transform(o.matrix_world); o.matrix_basis = Matrix(); o.data.materials.clear(); o.data.materials.append(bpy.data.materials['Drogue']); one_uv(o.data, SW[col][0])
        for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
        g = D.new(f'a330_boomlamp_{q}{i}_on', o.data.copy()); sc.collection.objects.link(g); me = g.data; me.materials.clear(); me.materials.append(bpy.data.materials['DrogueGlow']); one_uv(me, SW[col][1])
        nn = [v.normal.copy() for v in me.vertices]
        for v, n in zip(me.vertices, nn): v.co += n*.004                                     # stands 4 mm proud of the dark glass on every side
        me.update(); b = i-1 if q == 'L' else 5-i                                            # 73 lights the FRONT lamp first, 74 the REAR lamp first
        visible(g, arg, bands[b], bands[b+1]); count += tris(g)

sc['a330_boom_rig'] = json.dumps(B)
sc.frame_set(100); bpy.context.view_layer.update()
AFTER = places(); w = max(float(np.abs(AFTER[n]-BEFORE[n]).max()) for n in names); print(f'STOWED all values 0: largest move of any boom or lamp vertex against the delivered parts {w*1000:.4f} mm')
if w > 1e-4: die('the stowed pose is not the delivered pose')
print(f'LAMPS 10 lenses, 10 lit copies ({count} triangles)'); os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True); print('BOOM ADDED', OUT)
