# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, family wing: both wings in FLIGHT shape, winglets, flaps and ailerons in real slots, flap track fairings, aileron
actuator blisters.   blender -b -P part_wing.py -- --out DIR [--with fuselage,engines,...]   -> DIR/wing.blend + check_scene

Other families: `import part_wing as W; z = W.wing_surface_z(X, y, upper=False)` (model frame, flight shape, builds nothing)."""
import sys, os
_H = os.path.dirname(os.path.abspath(__file__))
for _p in (_H, os.path.dirname(_H), os.path.join(os.path.dirname(_H), 'tools')):
    if _p not in sys.path: sys.path.insert(0, _p)
from math import sin, cos, tan, pi, radians
from mathutils import Vector
import rlib as R, layout as L
X = L.X

# ---------------------------------------------------------------- numbers not in layout.py (x = drawing stations aft of the nose)
# front view of the published Airbus drawing, drawn z of the two silhouette edges
FRONT_UPPER = [(3.65, -.43), (28.805, 1.523)]
FRONT_LOWER = [(2.35, -2.35), (3.163, -2.125), (5.487, -1.471), (8.917, -.75), (9.658, -.663), (12.018, -.391), (17.555, .196), (23.099, .735), (28.81, 1.236)]
LE_GLOVE = [(2.35, 17.00), (2.45, 17.35), (2.52, 17.62), (2.565, 17.85), (2.62, 18.07), (2.69, 18.26), (2.79, 18.45), (2.83, 18.522), (2.988, 18.838), (3.138, 19.157), (3.28, 19.481), (3.369, 19.65), (3.472, 19.813), (3.583, 19.971),
            (3.706, 20.123), (3.836, 20.264), (3.975, 20.398), (4.125, 20.522), (4.28, 20.64)]          # top-view outline of the root fillet; inboard of 2.83 (hidden in the drawing) it runs out along the body
# twist (deg, + nose up): from the LE and TE lines of the SIDE view (TE z .332 at y 17.35, 1.394 at 28.85; tail of fairing 1 gives about -.60 at 7.46)
TWIST = [(2.35, 1.0), (3.3, 1.5), (4.28, 1.7), (6.5, 1.2), (8.445, .9), (9.37, .85), (13.94, .5), (19.6, .35), (28.81, 0.)]
CAMBER, TE_T, N_FOIL = .012, .014, 22        # aft camber, trailing-edge thickness (m), points per side
ROOT_Y = 2.35                                # flat root end, buried in the belly fairing (its wall is at y 2.84 there)
# control surfaces: cut line = front edge as seen from BELOW; on the outer wing that is the spoiler front line of the top view
FLAP_LINE = [(2.90, 28.63), (9.22, 29.24), (19.30, 33.13)]     # (y, x), kink = joint of the two flaps; ends just inboard of the pod pylon (photo)
AIL_X = lambda y: 33.75+(y-20.19)*(37.44-33.75)/(27.91-20.19)
AIL_Y = (20.19, 23.99, 27.91)                # hinge-line ends of the two ailerons
AIL_CUT_DEG = 20.0                           # their side cuts are square to the trailing edge, not streamwise
GAP, SIDE = .016, .005                       # front slot; side slot (a joint of two surfaces shows twice this)
WEB_IN, WEB_BURY = .007, .008                # dark webs that close the side slots: depth under the skin, how far they reach into both walls
# flap track fairings: drawn bottom line (x, z), top corner of the blunt tail, from the side view
FAIR = [
    dict(y=7.46, bottom=[(26.3, None), (27.3, -1.30), (28.55, -1.453), (29.37, -1.494), (30.29, -1.476), (31.2, -1.404), (31.95, -1.29)], top=-.915),
    dict(y=10.88, bottom=[(27.07, None), (27.96, -.813), (28.96, -.938), (30.03, -.987), (31.1, -.958), (32.12, -.853), (33.00, -.68)], top=-.35),
    dict(y=14.21, bottom=[(28.37, None), (29.16, -.408), (30.33, -.637), (31.37, -.731), (32.07, -.737), (33.1, -.665), (33.95, -.53)], top=-.21, rod=True),
    dict(y=17.65, bottom=[(29.69, None), (30.92, -.144), (31.88, -.282), (32.88, -.361), (33.87, -.378), (34.8, -.328), (35.28, -.270)], top=.027),
]
FAIR_W, TAIL_W = .265, .055                  # half width, half width of the cut tail
BLISTERS = (20.78, 21.24, 24.42, 24.90)      # actuator blisters on the aileron hinge line (pairs, photos)


def _lin(T, y):
    return L._interp([p[0] for p in T], [p[1] for p in T], y)


def _edges(y):
    """(x_le, x_te) as drawn, root glove included"""
    T = L.WING_PLANFORM; ys = [p['y'] for p in T]
    le = _lin(LE_GLOVE, y) if y < 4.28 else L._interp(ys, [p['x_le'] for p in T], y)
    return le, L._interp(ys, [p['x_te'] for p in T], y)


_P = None


def planform():
    """The one Planform of the left wing. z and thickness are SOLVED per row so that top and bottom of the section lie on
    the two edges of the front-view silhouette (drawn), then the flight bend is added."""
    global _P
    if _P: return _P
    rows = []; tw = R.table(TWIST, 'pchip')
    a, b = FRONT_UPPER; up = lambda y: a[1]+(b[1]-a[1])*(max(y, 3.0)-a[0])/(b[0]-a[0])
    for y in (2.35, 2.45, 2.52, 2.565, 2.62, 2.69, 2.79, 2.83, 2.988, 3.138, 3.28, 3.472, 3.706, 3.975, 4.28, 5.4, 6.5, 7.5, 8.445, 9.37, 10.5, 11.8, 13.94, 17.0, 19.6, 23.705, 26.5, 28.81):
        xl, xt = _edges(y); c = xt-xl; t = tw(y)[0]; k = max(2.83-y, 0)/.48                        # inside the body the glove thins to a point
        zu, zl = up(y)-.42*k, _lin(FRONT_LOWER, max(y, 2.83))+.55*k; z, tc = 0., .12
        for _ in range(30):
            q = R.Planform([(y-1, X(xl), X(xt), z, t, tc), (y, X(xl), X(xt), z, t, tc)], te=TE_T, camber=CAMBER, n=60, z_at=0, tip='flat').ring(y)
            hi, lo = max(p.z for p in q), min(p.z for p in q); z += ((zu+zl)-(hi+lo))/2; tc += ((zu-zl)-(hi-lo))/c
        rows.append((y, X(xl), X(xt), z+L.flex_z(y), t, tc))
    W = L.WINGLET; tx = W['tip_x']
    _P = R.Planform(rows, te=TE_T, camber=CAMBER, n=N_FOIL, z_at=0, winglet=dict(tip=(X(tx[0]), W['tip_y'], W['tip_z']+L.flex_z(W['tip_y'])),
                    chord=tx[1]-tx[0], tc=.085, blend=.18, base=(X(W['base_x'][0]), W['base_chord'])))
    return _P


_rings = {}


def wing_surface_z(x, y, upper=False):
    """Height of the wing skin at model X = x (+ forward), span y (either side), flight shape, model frame. Lower skin by
    default. Clamped to the leading / trailing edge outside the chord and to the last full rib at y 28.63."""
    P = planform(); y = min(max(abs(y), ROOT_Y), P.y_end); k = round(y, 4)
    if k not in _rings:
        if len(_rings) > 400: _rings.clear()
        q = P.ring(y); n = len(q)//2; _rings[k] = (q[:n+1], q[n:][::-1])            # both run aft -> forward
    ch = _rings[k][0 if upper else 1]
    if x <= ch[0].x: return ch[0].z
    for a, b in zip(ch, ch[1:]):
        if a.x <= x <= b.x and b.x > a.x: return a.z+(b.z-a.z)*(x-a.x)/(b.x-a.x)
    return ch[-1].z


def chord_at(y):
    """(X of the leading edge, X of the trailing edge) in the model frame"""
    a, b = _edges(abs(y)); return X(a), X(b)


def hinge_pt(x_ref, y):
    return Vector((X(x_ref), y, (wing_surface_z(X(x_ref), y)+wing_surface_z(X(x_ref), y, True))/2))


# ---------------------------------------------------------------- pieces (left side)
RINGS = (2.35, 2.45, 2.52, 2.565, 2.62, 2.69, 2.79, 2.90, 3.02, 3.15, 3.28, 3.472, 3.706, 3.975, 4.28, 4.8, 5.4, 6.0, 6.5, 7.2, 7.8, 8.445, 9.22, 10.2, 11.2, 12.2, 13.2, 14.2, 15.2,
         16.2, 17.2, 18.3, 19.30, 19.95, 20.9, 21.9, 22.9, 23.705, 24.7, 25.8, 26.9, 27.7)
_t = radians(AIL_CUT_DEG); AIL_S = Vector((-sin(_t), cos(_t), 0))


def webs():
    """Thin dark plates in the side slots of the flaps and ailerons, a little under both skins: no daylight through the joints."""
    b = R.new(); F = FLAP_LINE; t = tan(_t); h = SIDE+WEB_BURY
    # center line (y at the hinge line, slant of the cut, center offset): joints in the middle, free ends half a slot out
    for yh, xh, k, off in [(F[1][0], F[1][1], 0, 0), (F[2][0], F[2][1], 0, SIDE/2)]+[(y, AIL_X(y), t, e) for y, e in zip(AIL_Y, (-SIDE/2, 0, SIDE/2))]:
        off /= cos(_t) if k else 1; te = lambda y: _edges(y)[1]; x1 = te(yh)
        for _ in range(9): x1 = te(yh+off-k*(x1-xh))
        x1 -= .012; up, lo = [], []
        for u in (0, .22, .45, .68, .86, 1):
            x = xh-.02+(x1-xh+.02)*u; y = yh+off-k*(x-xh); a, c = wing_surface_z(X(x), y, True), wing_surface_z(X(x), y); e = min(WEB_IN, .3*(a-c))
            up.append(Vector((X(x), y, a-e))); lo.append(Vector((X(x), y, c+e)))
        q = up+lo[::-1]; g = Vector((0, h/(cos(_t) if k else 1), 0)); R.loft(b, [[p-g for p in q], [p+g for p in q]], cap0='flat', cap1='flat', seam=(0,))
    return b


def shell():
    """The uncut wing with its winglet, one closed solid."""
    P = planform(); b = R.new(); R.loft(b, [P.ring(y) for y in RINGS+(P.y_end,)]+P.winglet_rings(6, 4), sharp=(0, -1), seam=(0, N_FOIL), cap0='flat', cap1='tip', cap_seg=3, cap_depth=P.TIP)
    return b


def surfaces(w):
    """Cut the slots into w. Returns [(name, bmesh, Hinge), ...]."""
    out = []; src = w.copy()
    # flaps: ONE slot over both (open joint, real wing: daylight at the kink). The kinked front line is made straight by sliding
    # every rib along X (exact, the kink is a rib), cut, and slid back.
    F = FLAP_LINE; y0, y1, y2 = (q[0] for q in F); off = lambda y: _lin(F, y)-_lin([F[0], F[2]], y)
    def slide(b, k):
        for v in b.verts: v.co.x += k*off(v.co.y)
        b.normal_update()
    pt = lambda y: hinge_pt(_lin(F, y), y)+Vector((off(y), 0, 0)); H = [pt(y0), pt(y1), pt(y2)]; slide(w, 1)
    for nm, i in (('flapIn', 0), ('flapOut', 1)):
        c = src.copy(); slide(c, 1); b, _ = R.cut_control(c, F[i][0], F[i+1][0], H[i], H[i+1], gap=0, side_gap=SIDE, nose=.8, nose_seg=5); c.free()
        slide(b, -1); out.append((nm, b, R.Hinge(*(hinge_pt(x, y) for y, x in F[i:i+2]))))
    b, _ = R.cut_flap(w, y0, y2, H[0], H[2], gap=GAP, side_gap=SIDE); b.free(); slide(w, -1)
    # ailerons: ONE slot over both, so the joint between them is an open gap as on the real wing
    H = [hinge_pt(AIL_X(y), y) for y in AIL_Y]; q = [AIL_S.dot(p) for p in H]; N = dict(gap=0, side_gap=SIDE, nose=.8, nose_seg=5, normal=AIL_S)
    tree = R.bvh(src)
    def slant(b, shift):
        # rlib pushes the round nose straight forward; with slanted side cuts it must slide along the cut or it leaves the side wall
        for v in b.verts:
            d = v.co.x-(X(AIL_X(v.co.y))+shift)
            if 1e-3 < d < .25 and AIL_Y[0]-.1 < v.co.y < AIL_Y[2]+.1 and tree.find_nearest(v.co)[3] > .002: v.co.y += d*tan(_t)
        b.normal_update()
    for nm, i in (('aileronIn', 0), ('aileronOut', 1)):
        c = src.copy(); b, h = R.cut_control(c, q[i], q[i+1], H[i], H[i+1], **N); c.free(); slant(b, 0); out.append((nm, b, h))
    b, _ = R.cut_flap(w, q[0], q[2], H[0], H[2], gap=GAP, side_gap=SIDE, normal=AIL_S); b.free(); slant(w, GAP); src.free()
    return out


def _u_ring(x, y, w, zt, zb, ht, hb, slope, n=8, m=2):
    """U section across the span: round bottom (hb high), upright sides, lid (ht high: 0 = flat). slope = dz/dy of the lid
    (the wing's dihedral). Index 0 = bottom center, then toward +y."""
    r = [(w*sin(pi/2*i/n), zb+hb*(1-cos(pi/2*i/n))) for i in range(n+1)]; e = zt-ht
    r += [(w*cos(pi/2*i/m), e+ht*sin(pi/2*i/m)) for i in range(m+1)]
    r = r[:-1]+[(0, zt)]; r += [(-a, z) for a, z in r[-2:0:-1]]; lo = zb+hb; X_ = X(x)
    return [Vector((X_, y+a, z+slope*a*min(max((z-lo)/max(zt-lo, 1e-6), 0), 1))) for a, z in r]


def track_fairing(b, F):
    """Boat-shaped flap track fairing: pointed front growing out of the lower skin, full width at the trailing edge, then the
    free tail tapering in plan to a narrow upright cut."""
    y = F['y']; fx = L.flex_z(y); B = F['bottom']; x0, x1 = B[0][0], B[-1][0]; xte = _edges(y)[1]
    lo = lambda x, q=0: wing_surface_z(X(x), y+q); up = lambda x: wing_surface_z(X(x), y, True)
    zb = R.table([(x0, lo(x0)+.03)]+[(x, z+fx) for x, z in B[1:]], 'pchip'); slope = (lo(xte-.4, .25)-lo(xte-.4, -.25))/.5
    zte = lo(xte)+.004; ztail = F['top']+fx; xw = xte-.35                          # station of the greatest width
    width = lambda x: .012+(FAIR_W-.012)*(1-(1-min((x-x0)/(xw-x0), 1))**2.1) if x <= xw else FAIR_W-(FAIR_W-TAIL_W)*((x-xw)/(x1-xw))**1.75
    st = [x0+d for d in (0, .12, .3, .55, .9, 1.35, 1.9, 2.5)]+R.spread(x0+3.1, xte-.45, 4)+[xte-.2, xte-.004]
    st += [xte+(x1-xte)*k for k in (.12, .3, .52, .75, 1)]; rings = []
    for x in st:
        w, z = width(x), zb(x)[0]; k = max(x-xte, 0)/(x1-xte)
        if x <= xte: h = up(x)-lo(x); zt = lo(x)+min(.10, .42*h); ht = .001
        else: zt = zte+(ztail-zte)*k; ht = .001+.35*w*min(k/.55, 1)
        d = zt-z; rings.append(_u_ring(x, y, w, zt, z, ht, min(w*1.05, .52*d), slope*(1-k)))
    c = sum(rings[-1], Vector())/len(rings[-1]); rings.append([Vector((p.x-.018, c.y+(p.y-c.y)*.62, c.z+(p.z-c.z)*.90)) for p in rings[-1]])
    R.loft(b, rings, cap0='flat', cap1='flat', sharp_rings=(), seam=(0,))
    if F.get('rod'):
        z = zb(x1)[0]+.07; R.tube(b, [(X(x1-.12), y, z), (X(x1+.30), y, z-.02)], .028, sides=8)


def blister(b, y):
    """Actuator blister: a half drop on the lower skin across the aileron hinge line, blunt in front, pointed aft."""
    xh = AIL_X(y); x0, x1 = xh-.26, xh+.62; t = (x1-x0)
    sk = lambda x, q=0: wing_surface_z(X(x), y+q); g = (sk(xh, .15)-sk(xh, -.15))/.3; rings = []
    for s in (.0, .06, .16, .30, .46, .64, .82, 1.):
        x = x0+t*s; f = max((min(s/.30, 1)*(2-min(s/.30, 1)))**.5 if s < .3 else 1-((s-.3)/.7)**1.8, .03); w = .145*f; z = sk(x)
        th = wing_surface_z(X(x), y, True)-z; zt = z+min(.05, .4*th); zb = z-.115*f+.012
        rings.append(_u_ring(x, y, w, zt, zb, .001, (z-zb)*.98 if z-zb > .01 else .01, g, n=5, m=1))
    R.loft(b, rings, cap0='flat', cap1='flat', seam=(0,))


def fairings():
    b = R.new()
    for F in FAIR: track_fairing(b, F)
    for y in BLISTERS: blister(b, y)
    return b


def build(mat, ctx=None):
    w = shell(); skin = w.copy(); parts = surfaces(w); out = []
    parts = [('panel', w, None)]+parts+[('fairings', fairings(), None), ('webs', webs(), None)]
    for side in 'LR':
        sk = skin if side == 'L' else R.mirrored(skin)
        for nm, b, h in parts:
            q = R.mirrored(b) if side == 'R' else None
            m = None if h is None else h.matrix() if side == 'L' else R.Hinge(Vector((h.p0.x, -h.p0.y, h.p0.z)), Vector((h.p1.x, -h.p1.y, h.p1.z))).matrix()
            o = R.make_object(f'a330_wing_{nm}{side}'+('_dark' if nm == 'webs' else ''), q or b, mat, pivot=m, sharp_deg=40, free=side == 'R')
            if q and b.is_valid: b.free()
            if nm not in ('fairings', 'webs'): R.normals_from(o, sk)
            out.append(o)
    skin.free(); sk.free()
    return out


def main():
    import bpy
    if '--numbers' in sys.argv:
        for r in planform().rows: print('y %6.3f  LE %.2f TE %.2f  zLE %.3f zTE %.3f (drawn)  twist %.2f  t/c %.3f' % (r[0], L.NOSE_X-r[1], L.NOSE_X-r[2],
            r[3]-L.flex_z(r[0]), planform()._edges(r[0])[1].z-L.flex_z(r[0]), r[4], r[5]))
        for y in (L.ENGINE['y'], L.POD['y']):
            a, c = chord_at(y); print('y %.2f  X LE %.3f  X TE %.3f' % (y, a, c)); print('  lower', [(round(a+f*(c-a), 2), round(wing_surface_z(a+f*(c-a), y), 3)) for f in (0, .1, .2, .3, .5, .7, .9, 1)])
        return
    A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]; os.makedirs(out, exist_ok=True)
    R.clear_scene(); mat = R.material(L.MATERIAL); obs = build(mat)
    for f in (A[A.index('--with')+1].split(',') if '--with' in A else ()):
        try: __import__('part_'+f).build(mat, {})
        except Exception as e: print('CONTEXT', f, 'not built:', repr(e)[:200])
    n = 0
    for o in obs: t = sum(len(p.vertices)-2 for p in o.data.polygons); n += t; print(f'{o.name:28s} {t:6d}')
    print('WING TRIANGLES', n, 'budget', L.BUDGET['wing'])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'wing.blend')); R.check_scene(prefix='a330_wing' if '--with' in A else 'a330_', budget=L.BUDGET['wing'])


if __name__ == '__main__': main()
