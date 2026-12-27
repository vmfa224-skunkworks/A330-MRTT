# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, family `fuselage`: body with belly fairing, flight-deck glazing, APU exhaust, stowed boom, MRTT fairings, antennas.
blender -b -P parts/part_fuselage.py -- --out DIR [--with wing,gear] [--selftest] [--preview]   -> DIR/fuselage.blend + check_scene
API: skin() -> bmesh (closed outer body with belly fairing, no windows, no exhaust pocket); build(mat, ctx) with
ctx['body_cutters'] = [f(bm)]; section(x_ref) -> (half width, z top, z bottom, z of the widest point) without the fairing;
body_y(x_ref, z) -> skin half width there (fairing included).
How: one loft of 64 columns. Ring index 0 = keel, J = joint line of the belly fairing (left), HALF = crown. The fairing's outline
is the Airbus side-view line itself: ring F lies on its front edge, ring B on its rear edge, column J on its upper edge, so the
whole outline is mesh edges. All x here = x_ref, meters aft of the nose tip."""
import sys, os, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'),
                os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import bpy, bmesh
from mathutils import Vector
import rlib as R
import layout as L
from math import pi, sin, cos, atan2, radians, sqrt

HALF, J = 32, 14; N = 2*HALF; R0 = L.FUSE_R
SHARP_DEG = 32

# ---- numbers not in layout.py: from the published Airbus drawings (side, front, top), (x, z) on the skin
FAIR_FRONT = [(16.67, -2.82), (16.417, -2.738), (16.33, -2.561), (16.398, -2.319), (16.615, -2.027), (16.971, -1.699), (17.461, -1.35)]
FAIR_TOP = [(17.461, -1.35), (18.038, -1.022), (18.692, -.718), (19.345, -.47), (19.918, -.311), (20.7, -.216), (21.9, -.166), (23.31, -.241),
            (26.0, -.37), (29.0, -.56), (32.173, -.86), (32.97, -.954), (33.668, -1.067), (34.264, -1.195), (34.756, -1.338)]    # 23.3-32.2 hidden by the wing: guess
FAIR_REAR = [(34.171, -2.82), (34.58, -2.716), (35.027, -2.542), (35.348, -2.363), (35.544, -2.183), (35.619, -2.004), (35.574, -1.828), (35.414, -1.657), (35.14, -1.493), (34.756, -1.338)]
FAIR_W, FAIR_ZB, FAIR_RC = 3.146, L.BELLY['z_bottom'], L.BELLY['corner_radius']                                            # front-view section
RISE_F = [(0, 4.3), (25, 5.0), (45, 6.0), (65, 8.0), (90, 10.0)]     # polar angle from the keel -> length over which the fairing grows to full depth
RISE_R = [(0, 4.2), (25, 5.0), (45, 6.0), (65, 5.8), (90, 5.5)]
Z_WIDE = [(0, -.32), (1.2, -.36), (3, -.38), (4.5, -.28), (6.5, -.12), (9.4, 0), (36.5, 0)]                               # fits the window corners in 3 views
M_TOP = [(0, 2), (.9, 2), (1.2, 1.7), (1.45, 1.55), (1.85, 1.75), (2.4, 1.95), (3.2, 2), (60, 2)]                          # flatter windshield panes
APU = dict(x=57.50, z_top=2.45, z_bot=1.84, half_width=.40)


# ------------------------------------------------------------------ fair curves through the drawing's tables
class Fair:
    """Penalized least squares (third difference) on a uniform grid of g(x); breaks = x where the slope may jump."""
    def __init__(s, pts, lam, g=lambda x: x, n=300, breaks=(), pins=()):
        s.g = g; a, b = g(pts[0][0]), g(pts[-1][0]); s.a, s.h = a, (b-a)/n; s.n = n; A = np.zeros((n+1, n+1)); y = np.zeros(n+1)
        for k, (x, v) in enumerate(pts):
            t = (g(x)-a)/s.h; i = min(int(t), n-1); u = t-i; r = np.zeros(n+1); r[i] = 1-u; r[i+1] = u
            w = 1e5 if k in (0, len(pts)-1) or x in pins else 1.; A += w*np.outer(r, r); y += w*v*r
        D = np.diff(np.eye(n+1), 3, axis=0)/s.h**3; W = np.ones(len(D))
        for q in breaks:
            i = (g(q)-a)/s.h; W[max(int(i)-3, 0):int(i)+2] = 1e-4
        s.v = np.linalg.solve(A+lam*s.h*(D.T*W)@D, y)

    def __call__(s, x): return float(np.interp((s.g(x)-s.a)/s.h, np.arange(s.n+1), s.v))


_C = {}


def curves():
    """z_top, z_bot, half width over x; nose over sqrt(x) (round tip), tail over x"""
    if _C: return _C
    nose, tail = L.R('fuselage.nose_profile'), L.R('fuselage.tail_profile'); flat = [(x, 1) for x in (9.8, 10.5, 11.5, 12.5)]
    for k, s in (('z_top', 1), ('z_bot', -1), ('half_width', 1)):
        q = [(p['x'], p[k]) for p in nose]+[(x, s*R0) for x, _ in flat]
        _C['n', k] = Fair(q, 1e-5 if k != 'z_top' else 3e-6, sqrt, 300, breaks=(1.2,) if k == 'z_top' else (), pins=(12.5, 11.5, 10.5))
        q = [(x, s*R0) for x in (30, 32, 34, 35.5)]+[(p['x'], p[k]) for p in tail]+[(APU['x'], APU[k])]
        _C['t', k] = Fair(q, .02, n=340, pins=(32, 34))
    return _C


ZW = R.spline(*zip(*Z_WIDE), kind='pchip'); MT = R.spline(*zip(*M_TOP), kind='pchip')


def section(x):
    """(half width, z_top, z_bot, z_wide) of the body without the belly fairing"""
    c = curves(); e = 'n' if x < 12 else 't'
    if 12 <= x <= 33: return R0, R0, -R0, 0.
    w, t, b = (c[e, k](x) for k in ('half_width', 'z_top', 'z_bot')); u = min(max((x-36.5)/4, 0), 1)
    return w, t, b, ZW(x) if x < 36.5 else (t+b)/2*u*u*(3-2*u)


def body_pt(x, a):
    """skin point (y, z) at station x; a = angle from the keel, 0..pi, about the widest point"""
    w, t, b, zw = section(x); s, c = max(sin(a), 0), cos(a)
    if c >= 0: return w*s, zw-(zw-b)*c
    return w*s**(2/MT(x)), zw+(t-zw)*-c


# ------------------------------------------------------------------ belly fairing: polar about the FDL
_pol = lambda z: math.acos(min(max(-z/R0, -1), 1))                   # angle from the keel of a point at height z on the 2.82 circle
TOPA = R.spline([p[0] for p in FAIR_TOP], [_pol(p[1]) for p in FAIR_TOP], 'pchip')      # x -> angle of the upper edge
XF = R.spline([_pol(p[1]) for p in FAIR_FRONT], [p[0] for p in FAIR_FRONT], 'pchip')    # angle -> x of the front edge
XB = R.spline([_pol(p[1]) for p in FAIR_REAR], [p[0] for p in FAIR_REAR], 'pchip')      # angle -> x of the rear edge
_top = [p for p in FAIR_TOP if p[0] <= 21.9]; XF2 = R.spline([_pol(p[1]) for p in _top], [p[0] for p in _top], 'pchip')
_top2 = [p for p in FAIR_TOP if p[0] >= 21.9][::-1]; XB2 = R.spline([_pol(p[1]) for p in _top2], [p[0] for p in _top2], 'pchip')
LF = R.spline([radians(a) for a, _ in RISE_F], [v for _, v in RISE_F], 'pchip'); LR = R.spline([radians(a) for a, _ in RISE_R], [v for _, v in RISE_R], 'pchip')
A0 = _pol(-1.35)
_FULL = {}


def full_section(x):
    """fairing section at full depth, keel -> joint line, as (angle, radius) and the angles of J+1 well spread points"""
    aj = TOPA(x); k = round(aj, 5)
    if k not in _FULL:
        P = [(FAIR_W-FAIR_RC+FAIR_RC*sin(t), FAIR_ZB+FAIR_RC-FAIR_RC*cos(t)) for t in [pi/2*i/24 for i in range(25)]]
        Pj = (R0*sin(aj), -R0*cos(aj)); a, b = P[-1], Pj; c = (FAIR_W, a[1]+(b[1]-a[1])*.55)              # side: a soft curve up to the joint
        P = [(P[0][0]*i/12, FAIR_ZB) for i in range(12)]+P+[tuple(a[m]*(1-t)**2+2*c[m]*t*(1-t)+b[m]*t*t for m in (0, 1)) for t in [i/12 for i in range(1, 13)]]
        Q = R.resample(P, J+1, curv=.35)
        _FULL[k] = ([atan2(y, -z) for y, z in P], [math.hypot(y, z) for y, z in P], [atan2(q.x, -q.y) for q in Q])
    return _FULL[k]


def fair_r(x, a):
    """radius of the skin at angle a from the keel (left half), fairing included; valid for 12 < x < 36.4"""
    if a >= TOPA(x)-1e-9: return R0
    A, r, _ = full_section(x); d = float(np.interp(a, A, r))-R0
    x0 = XF(a) if a <= A0 else XF2(a); x1 = XB(a) if a <= _pol(-1.338) else XB2(a)
    k = lambda s, l: sin(pi/2*min(max(s/l, 0), 1)); return R0+max(d, 0)*k(x-x0, LF(a))*k(x1-x, LR(a))


def body_y(x, z):
    """half width of the skin at station x, height z (belly fairing included)"""
    if 16.3 < x < 35.7:
        lo, hi = 0., pi
        for _ in range(50):
            m = (lo+hi)/2; r = fair_r(x, m); lo, hi = (m, hi) if -r*cos(m) < z else (lo, m)
        return fair_r(x, lo)*sin(lo)
    w, t, b, zw = section(x); h = (z-zw)/((t-zw) if z > zw else (zw-b))
    return w*max(1-h*h, 0)**(1/(MT(x) if z > zw else 2))


def spread_angles(aj):
    """column angles for a joint-line column at aj"""
    return [aj*i/J for i in range(J)]+[aj+(pi-aj)*i/(HALF-J) for i in range(HALF-J+1)]


def ring_plain(x, aj):
    H = [body_pt(x, a) for a in spread_angles(aj)]; H[0] = (0, H[0][1]); H[-1] = (0, H[-1][1])
    return [(x, y, z) for y, z in H]


def ring_fair(t):
    """t = 0 the front edge ring, 1 the rear edge ring of the fairing"""
    aF, aB = spread_angles(A0), spread_angles(_pol(-1.338)); xf = [XF(a) for a in aF[:J+1]]; xb = [XB(a) for a in aB[:J+1]]; out = []
    xj = xf[J]+(xb[J]-xf[J])*t; aj = TOPA(xj); up = spread_angles(aj); fs = full_section(xj)[2]; m = min(t, 1-t)*18; b = min(m/3.5, 1); b = b*b*(3-2*b)
    for i in range(HALF+1):
        x = xf[i]+(xb[i]-xf[i])*t if i < J else xj; a = up[i] if i >= J else (1-b)*up[i]+b*fs[i]*aj/fs[J]
        r = R0 if i >= J or t in (0, 1) else fair_r(x, a); out.append((x, r*sin(a) if 0 < i < HALF else 0, -r*cos(a)))
    return out


NOSE_X = [.012, .05, .12, .24, .42, .65, .92, 1.12, 1.2, 1.30, 1.48, 1.72, 2.0, 2.40, 2.8, 3.4, 4.2, 5.2, 6.4, 7.8, 9.3]
FAIR_T = [0, .012, .035, .07, .115, .165, .22, .28, .35, .44, .54, .64, .715, .77, .82, .865, .905, .94, .968, .988, 1]
TAIL_X = [36.4, 37.4, 38.6, 40.0, 41.5, 43.0, 44.6, 46.2, 47.8, 49.4, 51.0, 52.6, 54.1, 55.4, 56.4, 57.05, 57.38, 57.50]


def half_rings():
    dj = J/HALF*pi; b = lambda x, x0, x1, p, q: p+(q-p)*(lambda u: u*u*(3-2*u))(min(max((x-x0)/(x1-x0), 0), 1))
    H = [ring_plain(x, dj) for x in NOSE_X]+[ring_plain(x, b(x, 9.3, 16.2, dj, A0)) for x in (12.6, 15.0)]
    H += [ring_fair(t) for t in FAIR_T]
    return H+[ring_plain(x, b(x, 35.5, 43, _pol(-1.338), dj)) for x in TAIL_X]


def full(H): return [Vector((L.X(x), y, z)) for x, y, z in H]+[Vector((L.X(x), -y, z)) for x, y, z in H[-2:0:-1]]


def _mark_joint(b, lf):
    i0 = len(NOSE_X)+2; i1 = i0+len(FAIR_T)-1; V = lf.rings
    for s in (1, -1):
        for i in range(i0, i1): R._flag(b, V[i][s*J % N], V[i+1][s*J % N], sharp=True)
        for r in (i0, i1):
            for j in range(J): R._flag(b, V[r][s*j % N], V[r][s*(j+1) % N], sharp=True)


def _loft(pocket):
    b = R.new(); rings = [full(h) for h in half_rings()]
    if pocket: rings += pocket_rings(rings[-1])
    lf = R.loft(b, rings, seam=(0,), cap0='point', cap_depth=.012, cap1='flat'); _mark_joint(b, lf)
    if pocket:
        for r in (-len(PK)-1, -len(PK)):
            for i in range(N): R._flag(b, lf.rings[r][i], lf.rings[r][(i+1) % N], True, True)
    # triangles where wells and windows are cut: a bent quad's center can lie off its own triangles, and rlib.cut_well then skips it
    q = [f for f in b.faces if len(f.verts) == 4 for c in [f.calc_center_median()] if L.X(36.4) < c.x < L.X(3.4) or c.x < L.X(1) and L.X(3.6) < c.x and .0 < c.z < 1.6]
    bmesh.ops.triangulate(b, faces=q, quad_method='SHORT_EDGE'); b.normal_update(); return b


def skin():
    """Closed outer body with the belly fairing, flat cap at the exhaust: for wells, doors, feet and shading."""
    return _loft(False)


PK = [(.0, .78, .90), (.10, .73, .85), (.75, .66, .78)]              # exhaust pocket: forward of the rim, scale in y, z


def pocket_rings(last, g=1.0, d=0.0):
    c = sum(last, Vector())/len(last); return [[Vector((p.x+f+d, c.y+(p.y-c.y)*k*g, c.z+.01+(p.z-c.z)*m*g)) for p in last] for f, k, m in PK]


# ------------------------------------------------------------------ flight-deck windows
# (y, z) for the windshield (front view p64), (x, z) for the side panes (side view p64); the skin gives the third coordinate
PANES = dict(front=('yz', [(.075, .765), (.86, .765), (.775, 1.165), (.075, 1.185)]),
             side1=('xz', [(1.955, .80), (1.99, .675), (2.18, .635), (2.535, .635), (2.535, 1.17), (2.20, 1.17)]),
             side2=('xz', [(2.645, .635), (3.225, .635), (3.225, .92), (3.035, 1.185), (2.645, 1.185)]))
GROOVE = .040; SET_BACK = .016; FRAME_GAP = .014


def pane_outline(tree, mode, pts):
    out = []
    for a, z in pts:
        o, d = (Vector((L.X(-3), a, z)), Vector((-1, 0, 0))) if mode == 'yz' else (Vector((L.X(a), 9, z)), Vector((0, -1, 0)))
        out.append(tree.ray_cast(o, d)[0])
    n = Vector()
    for i in range(len(out)): n += (out[i]-out[0]).cross(out[(i+1) % len(out)]-out[0])
    n.normalize(); n = -n if n.y < 0 else n; c = sum(out, Vector())/len(out); u = Vector((0, 0, 1)); u = (u-n*u.dot(n)).normalized(); w = u.cross(n)
    q = [((p-c).dot(w), (p-c).dot(u)) for p in out]
    if sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(len(q))) < 0: q.reverse()
    q = [Vector(p) for p in q]; m = len(q); wide = [(q[i-1]-q[i]).angle(q[(i+1) % m]-q[i]) > radians(115) for i in range(m)]      # blunt corners stay: short edges confuse the cutter
    return [c+w*p.x+u*p.y for p in R.rounded_poly(q, [0 if k else .04 for k in wide], 1)], n


def cut_windows(b, src, mat):
    """six recesses in the skin, one dark pane solid in each with an open groove around it"""
    tree = R.bvh(src); g = R.new(); old = R._snap.__defaults__
    R._snap.__defaults__ = (1e-5,)                                   # rlib's 1 mm snap can push a corner off its neighbor plane: that skin face is then skipped
    try:
        for mode, pts in PANES.values():
            o, n = pane_outline(tree, mode, pts); m = Vector((n.x, -n.y, n.z))
            a = sum((o[i]-o[0]).cross(o[(i+1) % len(o)]-o[0]).dot(n)/2 for i in range(len(o))); per = sum((o[i-1]-o[i]).length for i in range(len(o)))
            for out, d in ((o, n), ([Vector((p.x, -p.y, p.z)) for p in o][::-1], m)):
                fl = R.cut_well(b, out, d, GROOVE, floor='offset'); k = sum(abs(f.normal.dot(d))*f.calc_area() for f in fl)
                if k < .985*abs(a): raise R.RlibError('window %s: recess %.3f of %.3f m2 (a skin face was skipped)' % (pts[0], k, abs(a)))
            p, _ = R.cut_door(src, o, n, .014, FRAME_GAP); k = sum(f.calc_area()*f.normal.dot(n) for f in p.faces if f.normal.dot(n) > .3)
            if k < .985*(abs(a)-FRAME_GAP*per): raise R.RlibError('window %s: pane %.3f of %.3f m2' % (pts[0], k, abs(a)-FRAME_GAP*per))
            for v in p.verts: v.co -= n*SET_BACK
            R.join(g, R.mirrored(p)); R.join(g, p)
    finally: R._snap.__defaults__ = old
    return R.make_object('a330_fuselage_glass_dark', g, mat, sharp_deg=30)


# ------------------------------------------------------------------ boom, stowed (six fitted photos: ref/REFERENCE.md section 7, layout.BOOM)
def boom_frame():
    """pivot, unit vectors along the boom (aft) and up from it"""
    B = L.BOOM; H = Vector(L.P(B['hinge']['v']['x'], 0, B['hinge']['v']['z'])); a = radians(B['stowed_angle_deg']['v'])
    return H, Vector((-cos(a), 0, sin(a))), Vector((sin(a), 0, cos(a)))


def _box(w, top, bot, n=20, m_top=2.7, m_bot=3.2):
    """rounded box section: (y, t) points, keel first"""
    return R.hull_section(w, ((top-bot)/2, m_top, 2.5), ((top-bot)/2, m_bot, 2.5), n, (top+bot)/2, curv=.3)


# Inner tube, meters forward of the nozzle's end (camera fit of boom_lowered_rear_primer.jpg): paint bands start and end on rings
TUBE_BANDS = [('white', 1.39, 1.95), ('orange', 1.95, 2.73), ('orange_chevrons', 2.73, 3.10), ('yellow', 3.10, 3.51), ('green_chevrons_aft', 3.51, 3.88), ('green', 3.88, 4.62), ('green_chevrons_fwd', 4.62, 5.07), ('yellow_fwd', 5.07, 5.60), ('plain', 5.60, 6.90)]
TUBE_T, KNUCKLE = .10, .37                                           # tube center above the shell axis; radius of the hinge knuckle about the pivot


def boom(mat):
    """the boom as separate parts in the STOWED pose, names and origins of layout.BOOM_RIG: stages/add_boom.py moves them, the hose type leaves them"""
    B, G = L.BOOM, L.BOOM_RIG; N = G['objects']; H, ax, up = boom_frame(); zb = lambda x: section(x)[2]; at = lambda s, y, t: H+ax*s+up*t+Vector((0, y, 0)); mk = lambda n, b, o=None, deg=38: R.make_object(n, b, mat, pivot=o, sharp_deg=deg)
    if (H-Vector(G['pivot'])).length > .002: raise R.RlibError('layout.BOOM hinge and BOOM_RIG pivot differ')
    # hinge housing, fixed: shovel nose on the keel, level belly, aft edge leaning; open at the back, a socket round the knuckle
    q = B['housing']['v']; x0, x1 = B['fairing_start']['v']['x'], q['seam_top_x']; W, Z = q['half_width'], q['z_bottom']; lean = q['seam_top_x']-q['seam_bottom_x']; b = R.new()
    f = R.table([(x0-.15, .10, zb(x0-.15)+.03), (x0+.12, .22, Z+.06), (x0+.6, .34, Z+.015), (x0+1.4, .43, Z), (x0+2.3, W, Z), (x1, W, Z+.02)], 'pchip'); rg = []
    for x in (x0-.15, x0+.02, x0+.25, x0+.6, x0+1.2, x0+2.0, x0+2.7, x1):
        w, z = f(x); t = zb(x)+.22; k = min(max((x-x0-1.2)/1.4, 0), 1)*lean
        rg.append([Vector((L.X(x-k*(1-(p.y-z)/(t-z))), p.x, p.y)) for p in R.hull_section(w, ((t-z)/2, 2.2, 2.2), ((t-z)/2, 2.5, 2.2), 20, (t+z)/2)])
    cc = sum(rg[-1], Vector())/20; fl = .040; wall = lambda d, e: [q+Vector((e, 0, -.30*e*(p.z-z)/(t-z)+fl*max(0, 1-(p.z-z)/.25))) for p in rg[-1] for q in [cc+(p-cc)*(1-d/(p-cc).length)]]      # the socket's roof falls forward with the tail cone; its floor is thicker, close under the knuckle
    lf = R.loft(b, rg+[wall(.022, 0), wall(.03, .30), wall(.12, .48)])
    for i in range(20): [R._flag(b, lf.rings[r][i], lf.rings[r][(i+1) % 20], True, True) for r in (-4, -3)]
    out = [mk(N['housing'], b)]
    # shell: knuckle round the pivot, yoke, neck, slim deep box, swelling at the ruddervators, chin cut up to the open mouth
    st = [(p['s'], p['top'], p['bot'], p['half_width']) for p in B['shell_stations']['v'] if p['s'] >= 0]; g = R.table(st, 'pchip'); end = st[-1][0]; b = R.new()
    rake = lambda s, t: .10*max(0, (s-11)/(end-11))*(.33-t)/.47                                        # mouth: lower lip a little further aft
    dome = []
    for a in (78, 58, 36, 16):                                       # front half: circles about the pivot in the pitch plane, so a pitching boom keeps its outline in the socket
        k = cos(radians(a)); t, bt, w = g(0); dome.append([at(-KNUCKLE*sin(radians(a)), p.x, p.y) for p in _box(w*(.45+.55*k**.7), t*k, bt*k)])
    rg = dome+[[at(s+rake(s, p.y), p.x, p.y) for p in _box(w, t, bt, 20, 2.7, 3.2-.9*min(max((s-9)/1.2, 0), 1))] for s in (0, .4, .75, 1.05, 1.35, 1.7, 3.2, 5.0, 7.0, 8.7, 9.3, 9.8, 10.25, 10.65, 10.95, 11.25, 11.55, end) for t, bt, w in [g(s)]]
    rim = rg[-1]; c = sum(rim, Vector())/20; inner = lambda f, d: [c+(p-c)*f-ax*d for p in rim]
    lf = R.loft(b, rg+[inner(.88, 0), inner(.84, .50)], cap0='round', cap_depth=.06, cap_seg=2)
    for i in range(20): [R._flag(b, lf.rings[r][i], lf.rings[r][(i+1) % 20], True, True) for r in (-3, -2)]
    s0, s1 = 3.3, 9.4; R.loft(b, [[at(s, y*w, g(s)[1]+.03-d) for y, d in ((-1, 0), (1, 0), (.8, e), (-.8, e))] for s, w, e in ((s0, .09, .032), (s0+.35, .12, .045), (6.5, .12, .045), (s1-.5, .12, .045), (s1, .11, .032))])      # keel plate
    for x, wy, wx in LATCH:                                          # latch pegs: from the crown to their seats on the tail cone (seats: small_parts)
        s = (x-B['hinge']['v']['x'])/-ax.x; R.sweep(b, [at(s, 0, g(s)[0]-.05), Vector(L.P(x-.04, 0, zb(x)-SEAT))], R.rect(wy, wx), up=(1, 0, 0))
    out.append(mk(N['shell'], b, H))
    b = R.new(); R.loft(b, [inner(.82, .49), inner(.865, .012), inner(.845, .012), inner(.80, .475)]); out.append(mk(N['mouth'], b, H, 50))      # thin dark cup, the tube comes through its bottom
    out.append(mk(N['tube'], inner_tube(at, ax, G['shell_length']), H, 35))
    v = B['ruddervators']['v']; an, sw = radians(v['half_angle_from_vertical_deg']), radians(v['sweep_deg']); ch, r0, r1 = v['chord'], v['r_in'], v['r_out']; o = at(v['s_root'], 0, v['t_root'])
    for sd, n in ((1, N['rudL']), (-1, N['rudR'])):
        d = (up*cos(an)+Vector((0, sd*sin(an), 0)))*cos(sw)+ax*sin(sw); b = R.new()                # stalk, collar plate clear of the shell at any angle to 60 deg, blade
        R.loft(b, [vane(o+d*r, d, ax, c, t) for r, c, t in ((r0-.14, .30, .13), (r0+.19, .32, .13), (r0+.205, ch*1.06, .19), (r0+.245, ch*1.02, .13), (r0+.31, ch, .10), (r1-.03, ch, .085), (r1, ch*.97, .05))]); out.append(mk(n, b, o))
    return out


def inner_tube(at, ax, end):
    """telescoping tube, retracted: round tube with a guide rail above and below, tail fairing, ball joint, nozzle; the nozzle's end stands `end` m from the pivot"""
    b = R.new(); T = TUBE_T; P = lambda d, y, t: at(end-d, y, T+t); xs = [6.9]+sorted({a for _, a, _ in TUBE_BANDS}, reverse=True); r = .105
    R.loft(b, [[P(d, r*sin(a), -r*cos(a)) for a in [2*pi*i/14 for i in range(14)]] for d in xs])
    for sg in (1, -1): R.loft(b, [[P(d, y, sg*t) for y, t in ((-.035, .09), (.035, .09), (.030, .135), (-.030, .135))] for d in (6.9, 1.36)])
    hexa = lambda w, u, l: [(0, -l), (w*.62, -l*.93), (w, -l*.35), (w, u*.40), (w*.60, u*.95), (0, u), (-w*.60, u*.95), (-w, u*.40), (-w, -l*.35), (-w*.62, -l*.93)]
    R.loft(b, [[P(d, y, t) for y, t in hexa(w, u, l)] for d, w, u, l in ((1.50, .108, .108, .108), (1.40, .125, .140, .150), (1.22, .130, .142, .178), (1.02, .125, .135, .150), (.82, .110, .115, .105))])
    prof = [(.86, .070), (.70, .070), (.685, .088), (.63, .098), (.575, .088), (.56, .076), (.52, .076), (.515, .086), (.37, .086), (.365, .100), (.32, .102), (.24, .080), (.13, .060), (0, .058), (0, .043), (.10, .040), (.10, 0)]
    R.revolve(b, [(end-d, q) for d, q in prof], 14, at(0, 0, T), ax); return b


def vane(o, d, ax, chord, t):
    """symmetric foil ring, chord along ax (aft), thickness square to d"""
    n = ax.cross(d).normalized(); f = [(0, 0), (.04, .45), (.14, .85), (.35, 1), (.68, .62), (1, .10)]
    P = [(u, v) for u, v in f]+[(u, -v) for u, v in f[:0:-1]]
    return [o+ax*(chord*(u-.5))+n*(v*t/2) for u, v in P]


# ------------------------------------------------------------------ MRTT fairings, antennas
def on_skin(tree, x, y=None, z=None, up=-1):
    """skin point and normal: at (x, y) seen from below / above, or at (x, z) on the left side"""
    if z is None: h = tree.ray_cast(Vector((L.X(x), y, 9*up)), Vector((0, 0, -up)))
    else: h = tree.ray_cast(Vector((L.X(x), 9, z)), Vector((0, -1, 0)))
    return h[0], h[1]


def blister(b, tree, x0, x1, z, hw, h):
    """teardrop on the body side (left): blunt front, pointed tail"""
    p, q = on_skin(tree, x0, z=z), on_skin(tree, x1, z=z); n = (p[1]+q[1]).normalized(); ln = (q[0]-p[0]).length; sag = on_skin(tree, (x0+x1)/2, z=z)[0]-(p[0]+q[0])/2; s = max(sag.dot(n), 0)
    R.fairing(b, p[0]-n*.02, q[0]-n*.02, [(0, hw*.8, h*.8+s, .06), (ln*.33, hw, h+s, .06), (ln*.6, hw*.78, h*.75+s, .06), (ln, hw*.30, h*.12, .06)], close=(ln*.33, ln*.35), count=16 if x0 < 9 else 12, n=2, close_seg=3, up=n)
    c, m = on_skin(tree, x0+.36*(x1-x0), z=z); return c, m


def blade(b, p, n, h, chord, tip, rake, t=.022):
    """swept antenna blade standing on the skin at p, along n"""
    foil = [(0, 0), (.12, .7), (.35, 1), (.7, .75), (1, .1)]; f = foil+[(u, -v) for u, v in foil[:0:-1]]; w = Vector((1, 0, 0)).cross(n).normalized()
    rg = lambda z, xo, c, k: [p+n*z+Vector((-(xo+u*c-chord/2), 0, 0))+w*(v*t*k/2) for u, v in f]
    R.loft(b, [rg(-.05, 0, chord, 1), rg(h*.95, rake*.95, tip, .8), rg(h, rake+tip*.06, tip*.86, .4)], sharp=(0,))


CROWN_BLADES = [(9.3, .38), (36.4, .32), (41.2, .32)]                 # x, height (rcaf_330003_side_left.jpg, +-0.6 m)
BELLY_BLADES = [(10.9, .36), (16.1, .30), (32.6, .30), (35.0, .38), (41.0, .38)]
BLISTERS = [(3.75, 5.05, .20, .20, .26), (43.10, 44.10, -1.48, .15, .20), (46.50, 47.70, -.45, .16, .22)]     # x0, x1, z, half height, depth
STRIPS = dict(x=(8.6, 15.3), y=.9, w=.30, h=.085, lens=(.22, 1.21))      # raised housings (raaf_a39_002_nose_right.jpg); lens = width, pitch of the five panes
LATCH, SEAT = [(50.7, .06, .06), (51.7, .06, .06), (52.4, .16, .24), (54.3, .06, .06)], .014      # x, size across, size along; how far a peg's end stands below the skin


def director_strips(mat, tree, p):
    """pilot director lights: a raised boat-shaped housing per side (into p) and five panes each, 1 = front; thin frames stay between them and along the middle"""
    (x0, x1), y0, w, h = STRIPS['x'], STRIPS['y'], STRIPS['w'], STRIPS['h']; lw, pitch = STRIPS['lens']; xm = (x0+x1)/2; out = []
    def ring(x, s, pts): return [c+n*e for dy, e in pts for c, n in [on_skin(tree, x, s*(y0+dy))]]
    for s, side in ((1, 'lampsL'), (-1, 'lampsR')):
        R.loft(p, [ring(x, s, ((-w/2*k, -.03), (w/2*k, -.03), (w/2*k*.86, h*u), (-w/2*k*.86, h*u))) for x, k, u in ((x0, .22, .05), (x0+.06, .55, .55), (x0+.18, .86, 1), (x0+.34, 1, 1), (9.6, 1, 1), (x1-.34, 1, 1), (x1-.18, .86, 1), (x1-.06, .55, .55), (x1, .22, .05))])
        a, e = xm-2.5*pitch+.015, xm+2.5*pitch-.015; R.loft(p, [ring(x, s, ((-.008, h-.01), (.008, h-.01), (.006, h+.012), (-.006, h+.012))) for x in (a, 9.5, e)])
        for i in range(5):
            b = R.new(); u, v = xm+(i-2.5)*pitch+.015, xm+(i-1.5)*pitch-.015
            R.loft(b, [ring(x, s, ((-lw/2, h-.015), (lw/2, h-.015), (lw/2-.006, h+.005), (-lw/2+.006, h+.005))) for x in (u, (u+v)/2, v)]); out.append(R.make_object(L.BOOM_RIG['objects'][side] % (i+1), b, mat, sharp_deg=38))
    return out


def small_parts(mat, src):
    tree = R.bvh(src); p = R.new(); k = R.new()
    for x0, x1, z, hw, h in BLISTERS:
        one = R.new(); c, m = blister(one, tree, x0, x1, z, hw, h); eye = R.new()
        R.revolve(eye, [(h*.5, 0), (h*.5, .055), (h+.006, .055), (h+.006, 0)], 10, c, (m+Vector((0 if x0 > 9 else .25, 0, 0))).normalized())
        for t, q in ((p, one), (k, eye)): R.join(t, R.mirrored(q)); R.join(t, q)
    R.fairing(p, L.P(12.0, 0, R0-.02), L.P(14.0, 0, R0-.02), [(0, .40, .22, .05, 2.6, 2), (1, .44, .24, .05, 2.6, 2), (2, .36, .17, .05, 2.6, 2)], close=(.55, .8), count=20, n=2, close_seg=4)      # satcom dome
    # camera housing on the keel behind the belly fairing: a box with sloped ends and a dark aft-looking window
    zk = -R0; rg = []
    for x, w, z in ((36.30, .30, .02), (36.52, .36, .20), (36.68, .37, .30), (37.18, .37, .31), (37.36, .35, .22), (37.46, .33, .05)):
        rg.append([Vector((L.X(x), a, zz)) for a, zz in R.rect(2*w, .12+z, .06 if z > .06 else .03, 2, (0, zk+(.12-z)/2))])
    R.loft(p, rg)
    R.loft(k, [[Vector((L.X(x), a, c)) for a, c in ((-.24, zk-.10), (.24, zk-.10), (.24, zk-.24), (-.24, zk-.24))] for x in (37.20, 37.415)])
    for s in (1, -1): R.box(k, (L.X(36.93), s*.355, zk-.15), (.24, .045, .14))
    for x in (33.4, 34.0): R.revolve(p, [(-.05, 0), (-.05, .15), (.04, .15), (.10, .12), (.135, .06), (.145, 0)], 10, on_skin(tree, x, .75*(1 if x < 33.7 else -1))[0], (0, 0, -1))     # two domes under the fairing tail
    for x, wy, wx in LATCH:                                          # seats of the latch pegs on the tail cone, 10 mm proud: what stays when the boom is down
        q = [[on_skin(tree, x-.04+dx*(wx+.10+e), dy*(wy+.10+e))[0]+Vector((0, 0, h)) for dx, dy in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))] for e, h in ((.02, .03), (0, -.010))]; R.loft(p, q)
    lamps = director_strips(mat, tree, p)
    out = [R.make_object('a330_fuselage_fairings', p, mat, sharp_deg=40)]+lamps
    for x, h in CROWN_BLADES: blade(k, *on_skin(tree, x, 0, up=1), h, .34, .20, .20)
    for x, h in BELLY_BLADES: blade(k, *on_skin(tree, x, 0), h, .34, .20, .20)
    for s in (1, -1):
        for x, z in ((2.05, -.95), (2.45, -1.22), (2.75, -.86)):     # air data probes
            c, n = on_skin(tree, x, z=z); c, n = Vector((c.x, s*c.y, c.z)), Vector((n.x, s*n.y, n.z)); R.tube(k, [c-n*.03, c+n*.10, c+n*.115+Vector((.20, 0, 0))], [.022, .018, .010], 4)
    out.append(R.make_object('a330_fuselage_antennas_dark', k, mat, sharp_deg=40)); return out


def build(mat, ctx=None):
    ctx = ctx or {}; src = skin(); b = _loft(True); glass = cut_windows(b, src, mat)
    for c in ctx.get('body_cutters', ()): c(b)
    o = R.make_object('a330_fuselage_body', b, mat, sharp_deg=SHARP_DEG); R.normals_from(o, src)
    last = full(half_rings()[-1])[::2]; k = R.new()                       # dark exhaust liner: closed double-walled cup just inside the pocket
    R.loft(k, pocket_rings(last, .985, .008)[::-2]+pocket_rings(last, .93, .012)[:1]+[[p-Vector((.03, 0, 0)) for p in pocket_rings(last, .93, .012)[-1]]])
    out = [o, glass, R.make_object('a330_fuselage_exhaust_dark', k, mat, sharp_deg=50)]+boom(mat)+small_parts(mat, src); src.free(); return out


# ------------------------------------------------------------------ self test cutter + main
def test_cutter(bm):
    R.cut_well(bm, [L.P(x, y, 0) for x, y in ((27.0, 1.1), (30.6, 1.1), (30.6, 2.9), (27.0, 2.9))], (0, 0, -1), 1.2)
    R.cut_well(bm, [L.P(x, y, 0) for x, y in ((3.9, -.5), (7.0, -.5), (7.0, .5), (3.9, .5))], (0, 0, -1), 1.2)


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
    out = os.path.abspath(opt('--out')); os.makedirs(out, exist_ok=True); R.clear_scene(); mat = R.material('Airframe'); ctx = {}
    fam = [f for f in opt('--with', '').split(',') if f]; mods = [__import__('part_'+f) for f in fam]
    if '--selftest' in A: ctx['body_cutters'] = [test_cutter]
    for m in mods:
        if hasattr(m, 'cut_wells'): ctx['body_cutters'] = [*ctx.get('body_cutters', ()), m.cut_wells]      # part_gear
    build(mat, ctx)
    for m in mods: m.build(mat, ctx)
    if '--preview' in A:
        dk = R.material('preview_dark', (.012, .012, .014), .5); mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.27, .28, .28, 1)
        for o in bpy.data.objects:
            if o.name.endswith('_dark'): o.data.materials.clear(); o.data.materials.append(dk)
    R.check_scene(budget=L.BUDGET['fuselage'] if not fam else None, raises='--force' not in A)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, ('selftest' if '--selftest' in A else 'fuselage')+'.blend'))


if __name__ == '__main__': main()
