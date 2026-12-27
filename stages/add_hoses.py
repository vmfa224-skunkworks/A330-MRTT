# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Both trailing hoses of the A330: hose, spring guard, coupling, basket, Drogue1 / Drogue2, pod lamps, reel, swing, baked waves.
blender -b IN.blend -P stages/add_hoses.py -- --out OUT.blend [--bake FILE] [--drogue-png a330_drogue.png] [--no-wave]
All numbers from layout.py through hose_geom.py. Works on any blend; Blender 4.5 and 5.x.

Node tree of one side (every node has ONE animation on ONE argument about / along ONE axis):
  a330_swing43_L  a330_swing44_L   swing at the hose exit (right: 47, 48), 10 deg per unit
    a330_line_L                    static, local -X = straight line exit -> basket
      a330_reel_L, a330_lift_L     basket point along / across that line (reel value)
        a330_level_L               static, back to aircraft axes
          Drogue1                  connector
          a330_tilt_L              coupling and hose direction (reel value)
            a330_coupling_L  a330_basket_L (folds)  a330_guard_L
            a330_hose_j1r_L ..     45 joints from the guard into the pod: r = reel curve, slinky, droop, whip; two hose pieces each
    a330_hosethroat_L                fixed hose from the exit through the tunnel's end wall; the sliding hose ends inside it"""
import sys, os, math, json, bpy, bmesh
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hose_geom as G
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
OUT = os.path.abspath(opt('--out')); BAKEF = opt('--bake', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hose_bake_a330.json'))
lay = G.layout; POD, HOSE = lay.POD, lay.HOSE

# ---- THE ONE SWITCH for the side swing of the right hose. +1 = a positive value moves the basket toward the RIGHT wing on both
# sides (44: inboard for the left hose, 48: outboard for the right hose), +43 and +47 both up. -1 would make 48 the mirror picture of 44.
SWING_RIGHT_SIGN = +1
SWING = math.radians(10); UNIT = math.radians(30); ROLL = math.radians(-90)      # connector roll

if not hasattr(bpy.types.Object, 'VISIBLE'): bpy.types.Object.VISIBLE = bpy.props.BoolProperty(default=True)     # machine without ED's add-on
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200
old = [o for o in bpy.data.objects if o.name.startswith(('a330_swing4', 'a330_hose_', 'a330_podlamp')) or o.name in ('Drogue1', 'Drogue2')]
if old: raise SystemExit('this blend already has the hoses: ' + old[0].name)
bpy.context.view_layer.update()
HARD = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in lay.COLLISION_SHELLS and not o.name.endswith('_collision') and o.data.polygons]

# ---- material: atlas of paint_drogue_texture.py; spring guard in the free block u .52-.73, v .30-.90
mat = bpy.data.materials.get('Drogue') or bpy.data.materials.new('Drogue'); mat.use_nodes = True
nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tex = nt.nodes.new('ShaderNodeTexImage')
if opt('--drogue-png'): im = bpy.data.images.load(os.path.abspath(opt('--drogue-png'))); im.name = 'a330_drogue'; tex.image = im
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.6

def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []
def action(ob, arg, kind):
    for c in fcurves(ob.animation_data):
        for k in c.keyframe_points: k.interpolation = kind
    ob.animation_data.action.name = f'{arg}_{ob.name}'
def anim(ob, arg, path, axis, keys):
    """one channel: keys [(argument, radians or meters)]"""
    ob.animation_data_create(); ob.rotation_mode = 'XYZ'
    for a, v in keys:
        q = [0.0, 0.0, 0.0]; q[axis] = v; setattr(ob, path, q); ob.keyframe_insert(data_path=path, frame=100 + 100 * a)
    action(ob, arg, 'LINEAR')
def vis(ob, arg, keys):
    """keys [(frame, drawn)]"""
    ob.animation_data_create()
    for f, v in keys: ob.VISIBLE = v; ob.keyframe_insert(data_path='VISIBLE', frame=f)
    action(ob, arg, 'CONSTANT')
def link(ob, parent):
    sc.collection.objects.link(ob)
    if parent: ob.parent = parent; ob.matrix_parent_inverse.identity()
    return ob
def empty(name, parent=None, loc=(0, 0, 0), size=0.08):
    e = link(bpy.data.objects.new(name, None), parent); e.location = loc; e.empty_display_size = size; return e
class Mesh:
    """bmesh collector; mirror = right side: y -> -y and the winding turned, so the right parts are true mirror images"""
    def __init__(s, mirror): s.b = bmesh.new(); s.uv = s.b.loops.layers.uv.new('UVMap'); s.m = -1 if mirror else 1
    def v(s, x, y, z): return s.b.verts.new((x, y * s.m, z))
    def f(s, vs, uvs):
        p = list(zip(vs, uvs)); p = p[::-1] if s.m < 0 else p; f = s.b.faces.new([q[0] for q in p]); f.smooth = True
        for lp, q in zip(f.loops, p): lp[s.uv].uv = q[1]
    def revolve(s, prof, seg, u0, uw, vs, cap0=None, cap1=None, closed=False):
        """prof [(x, r)] from front to back, outside first; faces look away from the axis on the way back"""
        R = [[s.v(x, r * math.cos(math.tau * k / seg), r * math.sin(math.tau * k / seg)) for k in range(seg)] for x, r in prof]
        n = len(R)
        for a in range(n if closed else n - 1):
            b = (a + 1) % n; va = vs[a]; vb = vs[b] if b else 2 * vs[-1] - vs[-2]
            for k in range(seg):
                j = (k + 1) % seg; ua, ub = u0 + uw * k / seg, u0 + uw * (k + 1) / seg
                s.f((R[a][j], R[a][k], R[b][k], R[b][j]), ((ub, va), (ua, va), (ua, vb), (ub, vb)))
        if cap0: s.f(R[0], [cap0] * seg)
        if cap1: s.f(R[-1][::-1], [cap1] * seg)
        return R
    def make(s, name, parent, sharp=35):
        me = bpy.data.meshes.new(name); s.b.normal_update()
        for e in s.b.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp): e.smooth = False
        s.b.to_mesh(me); s.b.free(); me.materials.append(mat); return link(bpy.data.objects.new(name, me), parent)

T = G.reel_table(); BAKE = [] if '--no-wave' in args else json.load(open(BAKEF))['tables']
if BAKE:
    J = json.load(open(BAKEF)); assert (J['segments'], J['segment_m'], J['rooted'], J['unit_deg']) == (G.NJ, G.SL, 'basket', 30), 'bake file is for another hose'
    assert all(len(t['joints']) == G.NJ and t['keys'][0] == 0 and all(c[0] == 0 for c in t['joints']) for t in BAKE), 'every table must be zero at key 0'
STOT = G.RIG + G.NJ * G.SL
TH = G.throat(); DROOP_Z = []; DR = next((t for t in BAKE if t['name'] == 'droop'), None)
for i in range(len(DR['keys']) if DR else 0):                   # height of the drooped hose over the throat, half way in to where its drawn end is
    ph, f = [], 0.0; r = G.rest(1.0)[0]
    for j in range(G.NJ + 1): f += UNIT * DR['joints'][j - 1][i] if j else 0.0; ph.append(r[j] + f)
    p = G.chain(ph, 1.0); at = lambda q, x: next(a[1] + (x - a[0]) / (b[0] - a[0]) * (b[1] - a[1]) for a, b in zip(q, q[1:]) if a[0] <= x <= b[0])
    DROOP_Z.append(round(at(p, .4) - at(TH, .4), 5) if i else 0.0)
ON = {}
def drawn_from(s_aft, hide):
    """first frame (reel value) at which the hose piece starting s_aft m from the basket is less than `hide` inside the exit"""
    if (s_aft, hide) not in ON:
        t = s_aft - hide; a = next((b[0] + (c[0] - b[0]) * (t - b[1]) / (c[1] - b[1]) for b, c in zip(T['arc'], T['arc'][1:]) if c[1] > t >= b[1]), 2)
        ON[s_aft, hide] = max(101, math.floor(100 + 100 * a))
    return ON[s_aft, hide]
FA = round(100 + 100 * G.A1)                         # from here on the throat is drawn
def piece_keys(s_aft):
    lo, hi = drawn_from(s_aft, G.HIDE_LOW), max(FA, drawn_from(s_aft, G.HIDE)); k = [(0, False)]
    if lo < FA: k += [(lo - 1, False), (lo, True)] + ([(FA - 1, True), (FA, False)] if hi > FA else [])
    if (hi > FA or lo >= FA) and hi <= 200: k += [(hi - 1, False), (hi, True)] if hi - 1 > k[-1][0] else [(hi, True)]
    return k + ([(200, k[-1][1])] if k[-1][0] < 200 else [])
count = {}
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)

for side, sfx in (('left', 'L'), ('right', 'R')):
    H = HOSE[side]; REEL, (UD, LR), LAMP, WAVE = H['reel'], H['swing'], H['lamp'], H['wave']
    right = side == 'right'; sy = -1 if right else 1; ex = V((POD['exit'][0], sy * POD['exit'][1], POD['exit'][2])); made = []
    # ---- swing, reel
    p1 = empty(f'a330_swing{UD}_{sfx}', None, ex, .3); p2 = empty(f'a330_swing{LR}_{sfx}', p1)
    anim(p1, UD, 'rotation_euler', 1, [(-1, -SWING), (0, 0), (1, SWING)])
    q = SWING * (SWING_RIGHT_SIGN if right else 1); anim(p2, LR, 'rotation_euler', 2, [(-1, -q), (0, 0), (1, q)])
    ln = empty(f'a330_line_{sfx}', p2); ln.rotation_euler = (0, -G.LINE, 0)              # local +X = up the line, toward the pod
    rl = empty(f'a330_reel_{sfx}', ln); anim(rl, REEL, 'location', 0, [(a, -v) for a, v in T['along']])
    lf = empty(f'a330_lift_{sfx}', rl); anim(lf, REEL, 'location', 2, T['across'])
    lv = empty(f'a330_level_{sfx}', lf); lv.rotation_euler = (0, G.LINE, 0)
    d = empty(H['connector'], lv, (0, 0, 0), .2); d.rotation_euler = (ROLL, 0, 0)
    try: d.EDMProps.SPECIAL_TYPE = 'CONNECTOR'
    except Exception: d['EDMProps'] = {'SPECIAL_TYPE': 5}
    tl = empty(f'a330_tilt_{sfx}', lv); anim(tl, REEL, 'rotation_euler', 1, [(a, -v) for a, v in T['tilt']])
    # ---- coupling (x forward of the basket point; contact photo: 0.22 m body, small swivel in front)
    m = Mesh(right); rc = HOSE['coupling_diameter'] / 2; C = G.COUP
    m.revolve([(C, .045), (C - .02, .056), (C - .07, .060), (C - .085, .078), (C - .11, .100), (C - .135, rc), (.05, rc), (.02, rc + .008), (0, rc + .008), (0, .088), (.02, .076), (.14, .060)],
              24, .27, .21, [0, .05, .13, .17, .25, .38, .52, .62, .70, .78, .86, 1], (.30, .02), (.62, .02))
    cp = m.make(f'a330_coupling_{sfx}', tl); made.append(cp)
    vis(cp, REEL, [(0, False), (100, False), (101, True), (200, True)])                      # stowed it would stick through the tunnel floor: not drawn, as it cannot be seen
    # ---- basket: 32 flat ribs and the rim band (own object: folds to FOLD in the tunnel)
    m = Mesh(right); RB, LB, NS = HOSE['basket_diameter'] / 2, HOSE['basket_length'], 32
    path = [(-.005, .108, .010), (-.45 * LB, .56 * RB, .013), (-.85 * LB, .945 * RB, .017)]             # x, r, half width
    for k in range(NS):
        t = math.tau * (k + .5) / NS; ct, st = math.cos(t), math.sin(t); rings = []
        for i, (x, r, w) in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(2, i + 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]); nx, nr = (b[1] - a[1]) / l * .003, -(b[0] - a[0]) / l * .003
            rings.append([m.v(x + e * nx, (r + e * nr) * ct - g * w * st, (r + e * nr) * st + g * w * ct) for e, g in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        for i in range(2):
            for j in range(4):
                n = (j + 1) % 4; v0, v1 = .55 + .2 * i, .75 + .2 * i
                m.f((rings[i][n], rings[i][j], rings[i + 1][j], rings[i + 1][n]), ((.95, v0), (.80, v0), (.80, v1), (.95, v1)))
        m.f(rings[0], [(.85, .6)] * 4); m.f(rings[2][::-1], [(.85, .6)] * 4)
    m.revolve([(-.80 * LB, .955 * RB), (-LB, RB), (-LB, .93 * RB), (-.80 * LB, .90 * RB)], NS, .77, .21, [0, .2, .3, .45], closed=True)
    bmesh.ops.recalc_face_normals(m.b, faces=m.b.faces)
    bk = m.make(f'a330_basket_{sfx}', tl, 30); made.append(bk)
    FOLD = .92 * G.TUN_R / RB; bk.animation_data_create()                                    # stowed: 0.6 of its width (fills the mouth, photo), pushed flat;
    for a, l, s in ((0, .30, FOLD), (.02, 1, .32), (.045, 1, .32), (.075, 1, 1), (1, 1, 1)):  # closed while it passes under the pod's tail cone, then opens
        bk.scale = (l, s, s); bk.keyframe_insert(data_path='scale', frame=100 + 100 * a)
    action(bk, REEL, 'LINEAR')
    # ---- spring guard (rigid, 1.05 m); behind the tunnel's end wall while the basket is stowed: not drawn then
    m = Mesh(right); g0, g1 = C - .02, G.RIG; e = G.HR
    gx = [g1, g1 - .01, g1 - .06, g1 - .07, g0 + .07, g0 + .06, g0]; gr = [e + .002, e + .020, e + .020, e + .013, e + .013, e + .022, e + .022]
    m.revolve(list(zip(gx, gr)), 12, .52, .21, [.90 - .60 * (g1 - x) / (g1 - g0) for x in gx], (.62, .89), (.62, .31))
    gd = m.make(f'a330_guard_{sfx}', tl); made.append(gd); vis(gd, REEL, [(0, False), (100, False), (101, True), (200, True)])
    # ---- hose: joints from the guard into the pod
    par, x0 = tl, G.RIG; vt = lambda s: 1 - s / STOT
    for j in range(G.NJ):
        n = empty(f'a330_hose_j{j + 1}r_{sfx}', par, (G.RIG if j == 0 else G.SL, 0, 0)); par = n
        if any(abs(v) > 1e-9 for _, v in T['joints'][j]): anim(n, REEL, 'rotation_euler', 1, [(a, -v) for a, v in T['joints'][j]])
        for t in BAKE:
            c = t['joints'][j]
            if any(c):
                n = empty(f"a330_hose_j{j + 1}{t['name']}_{sfx}", par, size=.04); par = n
                anim(n, t['args'][1 if right else 0], 'rotation_euler', 1, [(k, -UNIT * v) for k, v in zip(t['keys'], c)])
        for i in range(G.NPIECE):
            a, b = G.SL * i / G.NPIECE, G.SL * (i + 1) / G.NPIECE; s = G.RIG + j * G.SL
            pr = [(b, G.HR), (a, G.HR)] + ([] if i else [(-G.HR * math.sin(q), G.HR * math.cos(q)) for q in map(math.radians, (10, 21))])     # round start: closes the wedge of a bent joint
            m = Mesh(right); m.revolve(pr, 12, .02, .21, [vt(s + x) for x, _ in pr])
            o = m.make(f'a330_hose_{j + 1}{"ab"[i]}_{sfx}', par); made.append(o)
            vis(o, REEL, piece_keys(s + a))
    # ---- throat: the hose from the exit through the tunnel's end wall. It swings with the rest and does not slide
    tp = p2
    if DR:                                               # a drooping hose is pulled aft and lies lower at the exit: follow it
        t = DR; tp = empty(f'a330_hosethroatsag_{sfx}', p2); anim(tp, t['args'][1 if right else 0], 'location', 2, list(zip(t['keys'], DROOP_Z)))
    m = Mesh(right); C2 = TH; R_ = []
    for i, (x, z) in enumerate(C2):
        (xa, za), (xb, zb) = C2[max(0, i - 1)], C2[min(len(C2) - 1, i + 1)]; f = math.atan2(zb - za, xb - xa)
        R_.append([m.v(x - G.THROAT_R * math.sin(k * math.tau / 12) * math.sin(f), G.THROAT_R * math.cos(k * math.tau / 12), z + G.THROAT_R * math.sin(k * math.tau / 12) * math.cos(f)) for k in range(12)])
    for i in range(len(R_) - 1):
        va, vb = .02 + .06 * i / len(R_), .02 + .06 * (i + 1) / len(R_)                       # plain black part of the hose block
        for k in range(12): j = (k + 1) % 12; ua, ub = .02 + .21 * k / 12, .02 + .21 * (k + 1) / 12; m.f((R_[i][k], R_[i][j], R_[i + 1][j], R_[i + 1][k]), ((ua, va), (ub, va), (ub, vb), (ua, vb)))
    m.f(R_[0][::-1], [(.03, .05)] * 12); m.f(R_[-1], [(.03, .05)] * 12)
    bmesh.ops.recalc_face_normals(m.b, faces=m.b.faces)
    th = m.make(f'a330_hosethroat_{sfx}', tp); made.append(th); vis(th, REEL, [(0, False), (FA - 1, False), (FA, True), (200, True)])
    # ---- three signal lamps on each flank of the aft pod: on the real skin when the pod is in the blend
    ax = V(POD['axis']); ax.y = 0; st0 = sum(POD['lamps']['stations']) / 2; nose, tail = V(POD['nose']), V(POD['tail'])
    c0 = nose + (tail - nose) * (st0 / POD['length']); c0.y *= sy; hits = []
    for w in (1, -1):
        for i in range(3):
            o_ = c0 + V((0, 0, .10 - .085 * i)); hit = None
            for ob in HARD:
                M = ob.matrix_world.inverted(); r0, dr = M @ (o_ + V((0, w * 1.0, 0))), (M.to_3x3() @ V((0, -w, 0))).normalized()
                ok, p, nn, _ = ob.ray_cast(r0, dr)
                if ok:
                    p = ob.matrix_world @ p; nn = (ob.matrix_world.to_3x3().inverted().transposed() @ nn).normalized()
                    if abs(p.y - c0.y) < .5 and (p.y - c0.y) * w > .05 and (hit is None or (p.y - hit[0].y) * w > 0): hit = (p, nn)
            if hit is None:                              # no pod here: straight taper from full diameter at 4.2 m to the tail cap
                r = .5 * (POD['diameter'] + (.27 - POD['diameter']) * (st0 - 4.2) / 1.8); dz = .10 - .085 * i
                hit = (V((o_.x, c0.y + w * math.sqrt(r * r - dz * dz), o_.z)), V((-.28, w * math.sqrt(1 - (dz / r) ** 2), dz / r)).normalized()); hits.append('layout')
            else: hits.append('skin')
            hits[-1] = (hits[-1], i, *hit)
    # the game drives ONE lamp value, 72, for the whole tanker : both pods read it; the reel in a rule is the pod's own
    def lamp(name, pick, r, uv, parent=None):
        b = bmesh.new(); ul = b.loops.layers.uv.new('UVMap')
        for _, i, p, nn in hits:
            if i not in pick: continue
            Q = nn.to_track_quat('Z', 'X').to_matrix(); ring = [[b.verts.new(p + Q @ V((r * c_ * math.cos(k * math.tau / 10), r * c_ * math.sin(k * math.tau / 10), h))) for k in range(10)] for c_, h in ((1, -.012), (1, r * .15), (.65, r * .45))]
            for u, v_ in zip(ring, ring[1:]):
                for k in range(10): b.faces.new((u[k], u[(k + 1) % 10], v_[(k + 1) % 10], v_[k]))
            b.faces.new(ring[-1]); b.faces.new(ring[0][::-1])
            for f in b.faces:
                f.smooth = True
                for lp in f.loops:
                    if lp[ul].uv.length == 0: lp[ul].uv = (.76, uv[i] if isinstance(uv, dict) else uv)
        me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(mat); o = link(bpy.data.objects.new(name, me), parent); made.append(o); return o
    lamp(f'a330_podlamp_off_{sfx}', (0, 1, 2), .026, {0: .545, 1: .175, 2: .375})             # red, amber, green glass from top to bottom
    vis(lamp(f'a330_podlamp_amber_on_{sfx}', (1,), .030, .075), LAMP, [(0, False), (189, False), (190, True), (200, True)])
    gate = empty(f'a330_podlamp_gate_{sfx}'); vis(gate, LAMP, [(0, False), (99, False), (100, True), (110, True), (111, False)])      # 72 off
    vis(lamp(f'a330_podlamp_green_on_{sfx}', (2,), .030, .275, gate), REEL, [(0, False), (159, False), (160, True), (197, True), (198, False)])
    vis(lamp(f'a330_podlamp_red_on_{sfx}', (0,), .030, .475, gate), REEL, [(0, False), (102, False), (103, True), (159, True), (160, False)])    # hose moving, not ready
    print(f'HOSE {side}: {H["connector"]} at', tuple(round(v, 3) for v in lay.basket_point(side)), 'lamps on', {h[0] for h in hits})
    for o in made:
        k = o.name.rsplit('_', 1)[0]; k = 'hose' if 'hose_' in k else 'throat' if 'throat' in k else 'lamps' if 'podlamp' in k else k[5:]
        count.setdefault(side, {}).setdefault(k, 0); count[side][k] += tris(o)

# ---- does the trailed hose touch the airframe? (needs the real pod in the blend; a warning for the assembly, not a stop)
trees = [(ob.name, BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])) for ob in HARD]
C_ = [V((POD['exit'][0] + x, POD['exit'][1], POD['exit'][2] + z)) for x, z in G.chain(G.rest(1.0)[0], 1.0) if x < .6]; near, cross = [], []
for p, q in zip(C_, C_[1:]):
    for n, tr in trees:
        h = tr.ray_cast(p, (q - p).normalized(), (q - p).length)
        if h[0] is not None: cross.append(f'{n} at {POD["exit"][0] - h[0].x:.2f} m aft of the exit')
        for t in range(24):
            c = p.lerp(q, t / 24); h = tr.find_nearest(c, .5)
            if h[0] is not None and c.x < POD['exit'][0] and n: near.append((h[3] - G.HR, n, round(POD['exit'][0] - c.x, 2)))
if near: k = min(near); print(f'CLEARANCE left hose behind the exit, reel 1, no swing: {k[0] * 1000:.0f} mm to {k[1]} at {k[2]} m aft of the exit;', 'WARNING: THE HOSE GOES THROUGH ' + ', '.join(cross) if cross else 'its center line goes through nothing')
for s, c in count.items(): print('TRIANGLES', s, c, 'total', sum(c.values()))
sc.frame_set(200); os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True); print('HOSES ADDED', OUT)
