# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, family `gear`: nose leg, two main legs with four-wheel bogies, folding stays, doors, wells, animation (values 0 / 3 / 5), gear cells.
blender -b -P parts/part_gear.py -- --out DIR [--with fuselage,wing] [--standin] [--check] [--force]   -> DIR/gear.blend + check_scene
API: cut_wells(body_bm) = the ctx['body_cutters'] callable; build(mat, ctx): ctx['body_skin'] (uncut bmesh, optional) else part_fuselage.skin(),
else the stand-in body of this file (standin_skin). The leg doors follow part_wing.wing_surface_z, else a table taken from it.
Modeled gear DOWN at the static ground pose, big doors CLOSED (as the real aircraft parks). Every moving part hangs on an empty that turns about (or
slides along) its own local Y. Skew hinge lines get a static parent empty `*_frame`. Keys: frame 100 + 100 * value, value(-1) = value(0)."""
import sys, os, math
_H = os.path.dirname(os.path.abspath(__file__))
for _p in (_H, os.path.dirname(_H), os.path.join(os.path.dirname(_H), 'tools')):
    if _p not in sys.path: sys.path.insert(0, _p)
import bpy, bmesh
from mathutils import Vector, Matrix
import rlib as R
import layout as L

V = Vector; DN = V((0, 0, -1)); UPZ = V((0, 0, 1)); YY = V((0, 1, 0)); XX = V((1, 0, 0)); X = L.X; G = L.GEAR
# ------------------------------------------------------------------ numbers not in layout.py (x = drawing station, m aft of the nose)
NTR, NTW = G['nose_tire'][0]/2, G['nose_tire'][1]; MTR, MTW = G['main_tire'][0]/2, G['main_tire'][1]
NA = V((X(G['nose_x']), 0, L.GROUND_Z_NOSE+NTR)); NH = V((X(6.92), 0, -2.25)); N_UP = 98.0       # nose axle, hinge (AC p138: leg leans 7 deg, top aft), fold angle
MB = V((X(G['main_x']), G['main_y'], L.GROUND_Z_MAIN+MTR)); MH = V((MB.x, MB.y, -.95)); M_UP = 80.0   # bogie pivot, hinge (inside the wing), fold angle
M_SHRINK = .20                                       # the real leg has a shortening mechanism (AC p156): wheels clear the keel at y 1.10
M_TILT = 32.0                                        # bogie, aft wheels low, in mid travel only (real: 53 deg hanging)
NWELL = dict(x0=X(4.02), xm=X(6.25), x1=X(7.30), y=.64, ceil=-1.02)
MWELL = dict(x0=X(26.79), x1=X(30.75), y0=1.10, y1=3.03, ceil=[(1.10, -.36), (2.58, -.36), (3.03, -1.75)])     # AC p136: 26.79, 3.96 long, y 1.10 .. 3.03
DOOR_T, GAP, LAP, HINGE_DROP = .030, .006, .0, .005
DOORS = {  # name: (value, outline (x, y) hinge edge first, opening deg, transit only)
    'NL': (0, [(NWELL['x0'], NWELL['y']), (NWELL['xm']+LAP, NWELL['y']), (NWELL['xm']+LAP, -LAP), (NWELL['x0'], -LAP)], 88, True),
    'NAL': (0, [(NWELL['xm']-LAP, NWELL['y']), (NWELL['x1'], NWELL['y']), (NWELL['x1'], -LAP), (NWELL['xm']-LAP, -LAP)], 78, False),
    'ML': (5, [(MWELL['x0'], MWELL['y0']), (MWELL['x1'], MWELL['y0']), (MWELL['x1'], MWELL['y1']), (MWELL['x0'], MWELL['y1'])], 81, True)}
SL0, SL1 = 114, 130                                  # frames: the leg shortens while the wheels are inside the fairing opening, not before
OPEN, SHUT, MOVE0, MOVE1 = 12, 88, 12, 86             # value * 100: doors open by / start closing at; leg starts / ends
LD = dict(y0=3.13, y1=5.52, fwd=[(3.13, .95), (4.1, 1.05), (4.5, 1.35), (5.52, 1.35)], aft=.33, off=.010, t=.013)   # leg door, stowed, on the wing skin (AC p64 side view)
WING_LOW = [(3.0, (-1.86, -1.75, -1.65, -1.57, -1.54)), (3.3, (-1.83, -1.72, -1.61, -1.53, -1.50)), (3.8, (-1.75, -1.64, -1.54, -1.45, -1.41)), (4.3, (-1.65, -1.55, -1.45, -1.36, -1.32)),
            (4.8, (-1.53, -1.44, -1.34, -1.25, -1.22)), (5.342, (-1.39, -1.31, -1.22, -1.14, -1.10)), (5.8, (-1.30, -1.22, -1.13, -1.05, -1.02))]; WING_X = (26.8, 27.5, 28.2, 28.85, 29.2)


def rot(axis, deg): return Matrix.Rotation(math.radians(deg), 4, axis)
def mir(v): return V((v[0], -v[1], v[2]))
def mir_axis(a): return V((-a[0], a[1], -a[2]))       # same angle, mirrored motion


def wing_low(x, y):
    try: import part_wing; return part_wing.wing_surface_z(x, y)
    except (ImportError, SyntaxError): pass
    r = L.NOSE_X-x; ys = [q[0] for q in WING_LOW]; return L._interp(ys, [L._interp(WING_X, q[1], r) for q in WING_LOW], y)


# ------------------------------------------------------------------ stand-in body (--standin, or when part_fuselage is missing)
def standin_skin():
    b = R.new(); B = L.BELLY; rg = []; n = 96
    for x in [3.0, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 9, 9.4, 12, 15, 16.4, 17.5, 19, 21, 23, 25, 26.5, 28, 29.5, 30, 31, 32, 34, 36, 37.7, 40, 44]:
        zt, zb, w = L.fuselage(x); k = 0 if x <= 16.4 or x >= 37.7 else min(1, (x-16.4)/4.6)*min(1, (37.7-x)/7.7); k = math.sin(k*math.pi/2); g = []
        for i in range(n):
            a = math.tau*i/n; s, c = math.sin(a), -math.cos(a); zc = (zt+zb)/2; h = (zt-zb)/2; r = 1/math.hypot(s/w, c/h); y, z = r*s, zc+r*c
            if k and c < .35:                          # rounded box to z -3.24, half width 3.15
                e = 5.0; hw, hd = w+(B['half_width_max']-w)*k, h+(-B['z_bottom']-h)*k; q = 1/((abs(s)/hw)**e+(max(-c, 0)/hd)**e)**(1/e)
                q = min(q, 3.9); y, z = (q*s, q*c) if q > r else (y, z)
            g.append(V((X(x), y, z)))
        rg.append(g)
    R.loft(b, rg, seam=(n//2,)); return b


def get_skin(ctx=None):
    """(uncut skin bmesh, True = ours to free)"""
    s = (ctx or {}).get('body_skin')
    if s: return s, False
    if '--standin' not in sys.argv:
        try:
            import part_fuselage; return part_fuselage.skin(), True
        except (ImportError, AttributeError, SyntaxError) as e: print('GEAR: no usable part_fuselage.skin() (%s): STAND-IN body' % e)
    return standin_skin(), True


# ------------------------------------------------------------------ wells
def _low(f): return f.normal.z < -.05 and f.calc_center_median().z < -1.2


def _facets(bm, outline):
    """Split the skin quads under an outline along the diagonal Blender shades them with, BEFORE cutting: body edge and door are then
    pieces of the same flat triangles (no step across the gap)."""
    pl = R._prism(outline, DN); f = [f for f in bm.faces if len(f.verts) > 3 and _low(f) and R._clip_area(f, pl) > 1e-9]
    if f: bmesh.ops.triangulate(bm, faces=f, quad_method='FIXED', ngon_method='BEAUTY'); bm.normal_update()


def _pocket(bm, outline, ceil):
    """gear well with a ceiling z(|y|) given as a polyline; only the lower skin is cut"""
    _facets(bm, outline); got = R._imprint(bm, R._prism(outline, DN), _low); sg = 1 if sum(p[1] for p in outline) >= 0 else -1
    for y, _ in ceil[1:-1]:
        g = list({e for f in got for e in f.edges})+list({v for f in got for v in f.verts})+got
        r = bmesh.ops.bisect_plane(bm, geom=g, dist=1e-6, plane_co=(0, sg*y, 0), plane_no=(0, 1, 0)); got = [f for f in r['geom'] if isinstance(f, bmesh.types.BMFace) and f.is_valid]
    lp = R._loops(R._rim(got))
    if len(lp) != 1: raise R.RlibError('gear well: outline leaves the skin')
    rim = lp[0]; z = lambda y: L._interp([c[0] for c in ceil], [c[1] for c in ceil], abs(y)); nv = {v: bm.verts.new((v.co.x, v.co.y, z(v.co.y))) for v in rim}; F = []
    bmesh.ops.delete(bm, geom=got, context='FACES'); ys = [c[0] for c in ceil]; ys = [-9]+ys[1:-1]+[9] if len(ys) > 1 else [-9, 9]
    for a, b in zip(ys, ys[1:]):
        k = (lambda v: a-1e-5 <= abs(v.co.y) <= b+1e-5) if len(ys) > 2 else (lambda v: True); R._face(bm, [nv[v] for v in rim if k(v)], F)
    for i in range(len(rim)):
        a, b = rim[i], rim[(i+1) % len(rim)]; R._face(bm, (a, b, nv[b], nv[a]), F); R._flag(bm, a, b, True, True); R._flag(bm, nv[a], nv[b], True, True)
    for v in rim:
        if any(((v.co-V(p)).xy).length < 1e-3 for p in outline): R._flag(bm, v, nv[v], True, True)
    R.fix_outward(bm)


def well_outlines():
    n, m = NWELL, MWELL; r = lambda x0, x1, a, b: [V((x0, a, 0)), V((x0, b, 0)), V((x1, b, 0)), V((x1, a, 0))]
    return [(r(n['x0'], n['x1'], -n['y'], n['y']), [(0, n['ceil'])]), (r(m['x0'], m['x1'], m['y0'], m['y1']), m['ceil']), (r(m['x0'], m['x1'], -m['y0'], -m['y1']), m['ceil'])]


def cut_wells(bm):
    for o, c in well_outlines(): _pocket(bm, o, c)


def body_cutters(): return [cut_wells]                # what part_fuselage.main() asks every module for


# ------------------------------------------------------------------ small shapes (all closed)
def bar(b, p, q, w, t, up, w1=None, t1=None):
    """tapered flat link p -> q: w across, t along `up`"""
    R.sweep(b, [V(p), V(q)], R.rounded_poly([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .16, 1), up=up, scale=[(w, t), (w1 or w, t1 or t)])


def pin(b, c, ax, h, r, seg=8):
    R.revolve(b, [(-h, 0), (-h, r), (h, r), (h, 0)], seg, c, V(ax).normalized())


def turned(b, o, d, prof, seg=16): R.revolve(b, [(prof[0][0], 0)]+prof+[(prof[-1][0], 0)], seg, o, V(d).normalized())


def tire(b, c, r, w, rim, seg):
    """six points per side: crown, shoulder, two on the sidewall, bead; the crown is exactly on the radius"""
    h = w/2; H = r-rim; s = [(-h*.74, rim), (-h*.95, rim+.24*H), (-h, rim+.50*H), (-h*.93, rim+.76*H), (-h*.70, rim+.945*H), (-h*.33, r)]
    R.revolve(b, s+[(-a, q) for a, q in s[::-1]], seg, c, YY, closed=True, sharp_deg=60, seam_deg=200)


def wheel_hub(b, c, rim, w, out, seg=16):
    """dished wheel; out = +-1 outboard face"""
    h = w/2; p = [(-h*.70, 0), (-h*.70, rim*.98), (-h*.80, rim*1.03), (h*.80, rim*1.03), (h*.70, rim*.88), (h*.28, rim*.66), (h*.60, rim*.30), (h*.60, 0)]
    R.revolve(b, p, seg, c, YY*out)


def grow(b, f):
    """run f(tmp) on a new bmesh and join it"""
    t = R.new(); f(t); R.join(b, t)


# ------------------------------------------------------------------ linkages
class Brace:
    """Folding stay: B0 = lug on the leg (gear down), A = body anchor; pins parallel to the hinge axis. Straight when down, folded flat when up."""
    def __init__(s, H, axis, up, B0, A, side, flat=.998, long_low=True):
        a = V(axis).normalized(); A = V(A); A += a*((V(B0)-A).dot(a)); s.H, s.a, s.up, s.B0, s.A = V(H), a, up, V(B0), A
        D = (s.B(1)-A).length*1.0004; d = (s.B(0)-A).length*flat; k = 1 if long_low else -1; s.l1, s.l2 = (D-k*d)/2, (D+k*d)/2; s.side = side
        s.K0 = s.K(1); s.keys = []; pa = pb = 0
        for i in range(20, -1, -1):
            t = i/20; al = s._ang(s.K0-A, s.K(t)-A, pa); be = s._ang(s.K0-s.B0, s.K(t)-s.B(t), pb); pa, pb = al, be; s.keys.append((t, al, be-s.th(t)))
        s.keys.reverse()

    def th(s, t): return s.up*(1-t)
    def B(s, t): return s.H+rot(s.a, s.th(t)) @ (s.B0-s.H)

    def K(s, t):
        B = s.B(t); v = B-s.A; d = v.length; e = v/d; x = (s.l1**2-s.l2**2+d*d)/(2*d); return s.A+e*x+s.a.cross(e)*(s.side*math.sqrt(max(s.l1**2-x*x, 0)))

    def _ang(s, u, v, near):
        g = math.degrees(math.atan2(s.a.dot(u.cross(v)), u.dot(v))); return g+360*round((near-g)/360)


def brace_links(br, w, t):
    """(upper, lower) link bmeshes, gear down"""
    A, K, B, a = br.A, br.K0, br.B0, br.a; n = (K-A).cross(a).normalized(); u, l = R.new(), R.new()
    bar(u, A, K, w, t, n, w*.86, t*1.1); pin(u, A, a, w*.70, t*.72); pin(u, K, a, w*.62, t*.70)
    m = K.lerp(B, .5); bar(l, K, m, w*.62, t*.8, n, w*.5, t*.95); bar(l, m-(m-K)*.02, B, w*.5, t*.95, n, w*.62, t*.8); pin(l, B, a, w*.60, t*.66); return u, l


class Scissor:
    """Torque links U - K - l0 of equal length; U fixed, l0 slides along `up`. ang(s) = turn (deg) of the upper / lower link about n against slide 0"""
    def __init__(s, U, l0, up, side, l):
        s.U, s.L0, s.up, s.l = V(U), V(l0), V(up).normalized(), l; s.n = s.up.cross(V(side)).normalized(); s.side = V(side); s.K0 = s.K(0)

    def K(s, t):
        v = s.L0+s.up*t-s.U; d = v.length
        if d >= 2*s.l: raise R.RlibError(f'torque links too short: {d:.3f} m apart, links 2 x {s.l}')
        h = v.cross(s.n).normalized(); h = h if h.dot(s.side) > 0 else -h; return s.U+v/2+h*math.sqrt(s.l**2-d*d/4)

    def ang(s, t):
        g = lambda u, v: math.degrees(math.atan2(s.n.dot(u.cross(v)), u.dot(v))); k = s.K(t); return g(s.K0-s.U, k-s.U), g(s.K0-s.L0, k-s.L0-s.up*t)

    def link(s, b, low, w, t):
        """fork-shaped link, tapered to the knee"""
        p, q = (s.L0 if low else s.U), s.K0; d = (q-p).normalized(); f = d.cross(s.n)
        for k in (1, -1): bar(b, p+s.n*k*w*.38, q+s.n*k*w*.13, w*.20, t, f, w*.20, t*.75)
        bar(b, p.lerp(q, .42)-s.n*w*.34, p.lerp(q, .42)+s.n*w*.34, t*.7, t*.6, f); pin(b, p, s.n, w*.56, t*.62); pin(b, q, s.n, w*(.25 if low else .30), t*.52)


# ------------------------------------------------------------------ nose leg (world, gear down)
_nd = (NA-NH).normalized(); N_LEN = (NA-NH).length; _nf = YY.cross(_nd).normalized(); _nf = _nf if _nf.x > 0 else -_nf
def NP(s, f=0, y=0): return NH+_nd*s+_nf*f+YY*y         # s down the leg, f forward
N_BRACE = Brace(NH, YY, -N_UP, NP(.66, .15), V((X(5.22), 0, -1.72)), 1)


def nose_leg():
    """(leg, tires)"""
    b, t = R.new(), R.new(); d, l = _nd, N_LEN
    turned(b, NP(0), d, [(-.17, .11), (-.13, .15), (.62, .15), (.66, .185), (.80, .185), (.84, .150), (1.16, .150), (1.18, .21), (1.44, .215), (1.50, .165)], 16)      # main fitting, steering collar
    turned(b, NP(1.46), d, [(0, .098), (l-1.46-.30, .098), (l-1.46-.29, .125), (l-1.46+.10, .125), (l-1.46+.14, .085)], 14)      # piston, axle block
    R.revolve(b, [(-.60, 0), (-.60, .055), (-.47, .055), (-.45, .085), (.45, .085), (.47, .055), (.60, .055), (.60, 0)], 12, NH, YY)       # trunnion
    for s in (1, -1):
        bar(b, NP(.03, .0, s*.43), NP(.74, .0, s*.13), .085, .10, YY, .075, .09)              # side braces of the fitting
        turned(b, NP(1.30, .10, s*.235), _nf, [(-.24, .055), (.16, .055), (.17, .030), (.30, .030)], 8)          # steering cylinders
        bar(b, NP(1.34, .0, s*.15), NP(1.34, .0, s*.27), .11, .12, _nd)
    R.revolve(b, [(-.52, 0), (-.52, .062), (.52, .062), (.52, 0)], 12, NA, YY)               # axle
    R.box(b, NP(.62, .17), (.09, .20, .16), 0); R.box(b, NP(1.02, .165), (.10, .26, .16), 0)          # stay lug, valve block
    tw = G['nose_wheel_spacing']/2
    for s in (1, -1): c = NA+YY*(s*tw); tire(t, c, NTR, NTW, .215, 24); wheel_hub(b, c, .215, NTW, s, 13)
    q = Scissor(NP(1.36, -.20), NP(l-.16, -.11), -d, -_nf, .44); q.link(b, 0, .20, .055); q.link(b, 1, .20, .050)            # torque links aft (static: the nose strut does not slide)
    for s in (1, -1):                                  # taxi and take-off lights on the fitting
        turned(b, NP(.50, .10, s*.27), XX, [(-.09, .045), (-.02, .088), (.02, .092), (.015, .06)], 10); bar(b, NP(.50, .06, s*.10), NP(.50, .06, s*.24), .05, .04, _nd)
    turned(b, NP(1.08, .17, .0), XX, [(.02, .045), (.07, .075), (.066, .05)], 8)
    R.tube(b, [NP(.25, -.17, .06), NP(1.10, -.19, .07), NP(1.32, -.24, .10), NP(1.62, -.17, .10), NP(l-.12, -.12, .08)], .014, 5)
    # fixed fairing plate behind the leg, lies over the closed aft doors
    bar(b, NP(.33, -.12), NP(.33, -.335), .10, .06, _nd); bar(b, NP(.22, -.345), NP(.62, -.345), .56, .022, _nf); return b, t


# ------------------------------------------------------------------ left main leg (world, gear down)
def MP(s, f=0, o=0): return MH+V((f, o, -s))           # s down, f forward, o outboard
M_LEN = MH.z-MB.z; AX = G['main_axle_spacing']/2; TW = G['main_wheel_spacing']/2
M_BRACE = Brace(MH, XX, -M_UP, MP(2.24, .34, -.04), V((0, 3.52, -1.25)), 1)
M_LINK = Scissor(MP(2.58, -.21), MP(M_LEN-.24, -.17), UPZ, -XX, .43)


def main_leg():
    """(leg, strut, bogie, tires); strut slides, bogie turns"""
    b, st, bo, t = (R.new() for _ in range(4)); l = M_LEN
    turned(b, MP(0), DN, [(-.12, .12), (-.08, .165), (2.00, .165), (2.05, .19), (2.32, .19), (2.35, .175), (2.53, .175), (2.55, .20), (2.63, .20), (2.65, .155)], 20)
    R.revolve(b, [(-.30, 0), (-.30, .09), (.24, .09), (.26, .075), (.94, .075), (.96, .10), (1.12, .10), (1.12, 0)], 12, MH, XX)          # hinge barrel fore and aft
    bar(b, MP(.05, 1.03), MP(2.16, .20), .13, .17, YY.cross(V((.36, 0, 1))), .12, .15)           # forward arm of the fitting
    bar(b, MP(.78, .70), MP(.98, .12), .09, .11, XX); bar(b, MP(1.42, .46), MP(1.60, .12), .09, .11, XX)
    bar(b, MP(2.20, .10), MP(2.24, .40), .14, .20, UPZ); pin(b, M_BRACE.B0, XX, .10, .075)              # side stay lug
    bar(b, MP(2.58, -.10), MP(2.58, -.24), .22, .10, UPZ)
    bar(b, MP(2.45, .16), MP(2.86, .42), .20, .07, XX, .13, .06); pin(b, MP(2.86, .42), YY, .10, .05)          # upper articulating link
    for k, o in ((-.13, .13), (-.09, .16)): R.tube(b, [MP(.2, k, o), MP(1.98, k, o), MP(2.10, k*1.6, o+.03), MP(2.62, k*1.6, o+.03)], .016, 5)
    # sliding part
    turned(st, MP(2.40), DN, [(0, .135), (l-2.40-.42, .135), (l-2.40-.40, .175), (l-2.40-.20, .175), (l-2.40-.12, .15)], 18)
    for s in (1, -1): bar(st, MP(l-.30, 0, s*.10), MP(l+.06, 0, s*.155), .09, .34, YY.cross(DN), .055, .26)
    pin(st, MP(l), YY, .19, .085, 12); bar(st, MP(l-.24, -.10), MP(l-.24, -.19), .20, .09, UPZ)
    # bogie
    B = MB; R.sweep(bo, [B+XX*x for x in (AX+.10, AX-.16, .24, -.24, -AX+.16, -AX-.10)], R.rounded_poly([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], .22, 2), up=UPZ,
                         scale=[(.19, .20), (.21, .24), (.23, .30), (.23, .30), (.21, .24), (.19, .20)])
    for x in (AX, -AX):
        c = B+XX*x; R.revolve(bo, [(-TW-.16, 0), (-TW-.16, .06), (-.16, .10), (.16, .10), (TW+.16, .06), (TW+.16, 0)], 12, c, YY)
        for s in (1, -1):
            w = c+YY*(s*TW); tire(t, w, MTR, MTW, .310, 22); wheel_hub(bo, w, .310, MTW, s, 13)
            turned(bo, c, YY*s, [(.30, .15), (.33, .24), (.60, .24)], 11); bar(bo, c+V((-.0, s*.27, -.17)), B+V((.0 if x > 0 else -.12, s*.20, -.24)), .05, .045, UPZ)       # brake pack, brake rod
    R.tube(bo, [B+V((AX-.1, .15, .13)), B+V((.5, .17, .18)), B+V((.12, .19, .17))], .016, 5); R.tube(bo, [B+V((-AX+.1, .15, .13)), B+V((-.5, .17, .18)), B+V((-.12, .19, .17))], .016, 5)
    return b, st, bo, t


def leg_door(off, t, shrink=0.0, nx=4):
    """left leg door in the STOWED pose: panel that follows the lower wing skin, off .. off + t m under it"""
    b = R.new(); ys = [LD['y0'], 3.6, 4.1, 4.5, LD['y1']]; rows = []
    ys[0] += shrink; ys[-1] -= shrink; fw = lambda y: L._interp([q[0] for q in LD['fwd']], [q[1] for q in LD['fwd']], y)-shrink
    for y in ys:
        a, f = -LD['aft']+shrink, fw(y); g = []
        for lo in (0, 1): c = [V((MB.x+a+(f-a)*i/nx, y, 0)) for i in range(nx+1)]; g += [V((p.x, y, wing_low(p.x, y)-off-(t if lo else 0))) for p in (c if lo else c[::-1])]
        rows.append(g)
    n = nx+1; R.loft(b, rows, sharp=(0, n-1, n, 2*n-1), seam=(0, n)); return b


def stow(p): return MH+rot(XX, -M_UP) @ (V(p)-MH)


def leg_door_down():
    """leg door with its brackets, turned into the gear-down pose"""
    b = leg_door(LD['off'], LD['t']); R.transform(b, Matrix.Translation(MH) @ rot(XX, M_UP) @ Matrix.Translation(-MH)); o = LD['off']
    back = lambda s, f: MP(s, f)+YY*((MH+rot(XX, M_UP) @ (V((MB.x+f, stow(MP(s)).y, wing_low(MB.x+f, stow(MP(s)).y)-o-.004))-MH)).y-MH.y)
    for s, f in ((.55, 0), (1.75, 0), (.60, .80), (1.50, .42)): q = back(s, f); bar(b, V((q.x, MH.y+.06, q.z)), q, .10, .06, UPZ)
    return b


# ------------------------------------------------------------------ rig
PENDING = []


def frame(o, axis):
    y = V(axis).normalized(); x = V((1, 0, 0)); x = (x-y*x.dot(y)); x = x if x.length > .1 else V((0, 0, 1))-y*y.z; x.normalize()
    M = Matrix((x, y, x.cross(y))).transposed().to_4x4(); M.translation = o; return M


def _empty(name, parent, basis):
    if name in bpy.data.objects: raise R.RlibError(f'{name} exists already')
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.empty_display_size = .3; o.rotation_mode = 'XYZ'
    o.parent = parent; o.matrix_basis = basis; return o


def _fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


def pivot(tag, arg, act, M, keys, parent=None, ch='rot'):
    """animated empty a330_<tag> turning about (ch 'loc': sliding along) its local Y; M = world frame in the modeled pose; keys = [(frame, deg or m)]"""
    bpy.context.view_layer.update(); B = parent.matrix_world.inverted() @ M if parent else M.copy(); nm = 'a330_'+tag
    if max(abs(B[i][j]-(i == j)) for i in range(3) for j in range(3)) > 1e-7: parent = _empty(nm+'_frame', parent, B); B = Matrix()
    if ch == 'loc' and B.translation.length > 1e-9: parent = _empty(nm+'_frame', parent, B); B = Matrix()
    o = _empty(nm, parent, Matrix.Translation(B.translation)); PENDING.append((o, arg, act, keys, ch)); bpy.context.view_layer.update(); return o


def key_all():
    """Keys go in only when every mesh hangs on its pivot: an update with keys present would pose the pivots at the scene's frame."""
    while PENDING:
        o, arg, act, keys, ch = PENDING.pop(0); o.animation_data_create(); base = o.location.copy()
        for f, a in keys:
            if ch == 'rot': o.rotation_euler = (0, math.radians(a), 0); o.keyframe_insert(data_path='rotation_euler', frame=f)
            else: o.location = (base.x, base.y+a, base.z); o.keyframe_insert(data_path='location', frame=f)
        n = f'{arg}_{act}'; o.animation_data.action.name = n
        if o.animation_data.action.name != n: raise R.RlibError(f'action name {n} taken')
        for c in _fcurves(o.animation_data):
            for k in c.keyframe_points: k.interpolation = 'LINEAR'
    bpy.context.scene.frame_set(200)


def _obj(name, b, mat, piv, deg=40): return R.make_object('a330_gear_'+name, b, mat, parent=piv, pivot=piv.matrix_world.copy() if piv else None, sharp_deg=deg)


def cell(name, piv, lo, hi):
    """collision box, world corners lo / hi, vertices in the pivot's space"""
    I = piv.matrix_world.inverted(); b = R.new(); vs = [b.verts.new(I @ V((x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): b.faces.new([vs[i] for i in f])
    bmesh.ops.triangulate(b, faces=list(b.faces)); R.fix_outward(b); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = piv; o.display_type = 'WIRE'; o.hide_render = True
    if hasattr(o, 'EDMProps'): o.EDMProps.SPECIAL_TYPE = 'COLLISION_SHELL'
    else: o['EDMProps'] = {'SPECIAL_TYPE': 4}
    if o.name != name or me.name != name: raise R.RlibError(f'{name} exists already')
    return o


# ------------------------------------------------------------------ doors and seals
def door(skin, name, outline, deg):
    """(bmesh, frame matrix, signed opening angle): solid door + stiffeners on the inner skin"""
    O = [V((x, y, 0)) for x, y in outline]; src = skin.copy(); _facets(src, O); b, h = R.cut_door(src, O, DN, DOOR_T, GAP, hinge_edge=0, bevel=.004); src.free(); t = R.bvh(skin)
    iv = {v for v in b.verts if t.find_nearest(v.co)[3] > .010}      # inner skin and rim walls do not need the outer face's cuts
    for v in iv:
        if all(e.other_vert(v) in iv for e in v.link_edges):
            for o, pn in R._prism(O, DN, GAP):
                k = (v.co-o).dot(pn)+.012
                if k > 0: v.co -= pn*k
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(1.0), use_dissolve_boundaries=False, verts=list(iv), edges=[e for e in b.edges if e.verts[0] in iv or e.verts[1] in iv], delimit={'SHARP'}); b.normal_update()
    c = sum(O, V())/4; hit = lambda p: t.ray_cast(V((p.x, p.y, -9)), UPZ); inn = lambda p, up: hit(p)[0]-hit(p)[1]*up          # `up` inward, square to the skin
    def rib(p, q, w, n, h=.05):
        pts = [inn(p.lerp(q, i/n), DOOR_T+h*.35) for i in range(n+1)]; nr = -hit(p.lerp(q, .5))[1]
        R.sweep(b, pts, [(-.5, -.65), (.5, -.65), (.36, .55), (-.36, .55)], up=nr, scale=[(w, h)]*(n+1))
    big = name[0] == 'M'; e = [(O[(i+1) % 4]-O[i]).normalized() for i in range(4)]; m = .10 if big else .07; J = [O[i]+e[i]*m-e[i-1]*m for i in range(4)]
    for f in ((.04, .35, .65, .96) if big else (.08, .5, .92) if name != 'NAL' else (.15, .85)): rib(J[0].lerp(J[1], f), J[3].lerp(J[2], f), 0.09 if big else .05, 8 if big else 2, .06 if big else .04)
    if big:
        for f in (.33, .66): rib(J[0].lerp(J[3], f), J[1].lerp(J[2], f), .07, 2, .045)
    y = [hit(p)[0] for p in (O[0].lerp(c, .004), O[1].lerp(c, .004))]; a = (y[1]-y[0]).normalized()      # hinge line: straight, just outside the lowest skin along the hinge edge
    n = hit(O[0].lerp(O[1], .5).lerp(c, .02))[1]; n = (n-a*n.dot(a)).normalized(); sag = max((hit(O[0].lerp(O[1], k/24).lerp(c, .004))[0]-y[0]).dot(n) for k in range(25))
    M = frame(y[0]+n*(max(sag, 0)+HINGE_DROP), a); g = M.inverted() @ hit(c)[0]; sg = min((1, -1), key=lambda s: (M @ (rot('Y', s*20) @ g)).z); return b, M, sg*deg


def seal(skin, p, q, side, n):
    """dark strip behind a door-to-door seam p -> q: its foot sunk in the inner face of the door it hangs on (away from `side`)"""
    t = R.bvh(skin); b = R.new(); rg = []
    for i in range(n+1):
        c = V(p).lerp(V(q), i/n); g = []
        for u, v in ((-.030, -.004), (.026, .008), (0, .026)): h, nr, _, _ = t.ray_cast(V((c.x+side[0]*u, c.y+side[1]*u, -9)), UPZ); g.append(h+V((0, 0, DOOR_T/abs(nr.z)+v)))
        rg.append(g)
    R.loft(b, rg, sharp=(0, 1, 2)); return b


def hinge_seal(skin, M, l, inb):
    """dark strip that turns with a door which stays open: closed it lies flat just inside the skin, 32 mm to both sides of the hinge line; open it stands upright
    behind the slot between door and body. inb = sign of y toward the door"""
    o = M.translation; a = M.to_3x3().col[1].normalized(); n = R.bvh(skin).ray_cast(V((o+a*l*.5+YY*inb*.02)[:2]+(-9,)), UPZ)[1]; u = -(n-a*n.dot(a)).normalized(); t = a.cross(u); t = t if t.y*inb > 0 else -t
    b = R.new(); R.loft(b, [[o+a*s+t*i+u*j for i, j in ((-.032, .011), (.032, .011), (.032, .022), (-.032, .022))] for s in (.004, l-.004)], sharp=range(4)); return b


def ledge(skin, pts, reach=.045, h=.010):
    """fixed dark ledge all round a well behind the door-to-body gap: closed ring, three-sided, sunk 8 mm into the well wall; pts = corners in order, convex"""
    t = R.bvh(skin); P = [V(p) for p in pts]; c = sum(P, V())/len(P); n = len(P); b = R.new(); rg = []; F = []
    for i in range(n):
        d = [(P[k]-P[k-1]).normalized() for k in (i, (i+1) % n)]; a, e = (V((-q.y, q.x, 0)) for q in d); a, e = (q if q.dot(c-P[i]) > 0 else -q for q in (a, e)); m = (a+e)/(1+a.dot(e)); g = []
        for u, v in ((-.008, h-.004), (reach, h), (-.008, h+.022)):
            p = P[i]+m*u; q, nr, _, _ = t.ray_cast(V((p.x, p.y, -9)), UPZ); g.append(b.verts.new(q+V((0, 0, (DOOR_T+v)/abs(nr.z)))))
        rg.append(g)
    for i in range(n):
        for k in range(3): R._face(b, (rg[i][k], rg[i][(k+1) % 3], rg[(i+1) % n][(k+1) % 3], rg[(i+1) % n][k]), F); R._flag(b, rg[i][k], rg[(i+1) % n][k], True, True)
    R._flag(b, rg[0][0], rg[0][1], False, True); R.fix_outward(b); return b


def door_keys(a, transit): return [(0, 0), (100, 0), (100+OPEN, a), (100+SHUT, a), (200, 0)] if transit else [(0, 0), (100, 0), (100+OPEN, a), (200, a)]
def leg_keys(a): return [(0, a), (100, a), (100+MOVE0, a), (100+MOVE1, 0), (200, 0)]


def leg_at(v): return min(1, max(0, (v*100-MOVE0)/(MOVE1-MOVE0)))      # share of the leg's travel at a value


# ------------------------------------------------------------------ build
def build(mat, ctx=None):
    ctx = ctx or {}; skin, own = get_skin(ctx); out = []; add = lambda *a, **k: out.append(_obj(*a, **k)) or out[-1]
    fr = lambda ks, j: [(0, ks[0][j])]+[(100, ks[0][j])]+[(100+MOVE0+(MOVE1-MOVE0)*k[0], k[j]) for k in ks]+[(200, ks[-1][j])]
    def braces(tag, arg, br, piv, w, t, mirror=False):
        u, l = brace_links(br, w, t); a, A, B = br.a, br.A, br.B0
        if mirror: um, lm = R.mirrored(u), R.mirrored(l); u.free(); l.free(); u, l, a, A, B = um, lm, mir_axis(a), mir(A), mir(B)
        add(f'stay{tag}_up', u, mat, pivot(f'gearstayA_{tag}', arg, f'gear_stayA{tag}', frame(A, a), fr(br.keys, 1)))
        add(f'stay{tag}_low', l, mat, pivot(f'gearstayB_{tag}', arg, f'gear_stayB{tag}', frame(B, a), fr(br.keys, 2), piv))
    # nose
    pN = pivot('gearpivot_N', 0, 'gear_N', Matrix.Translation(NH), leg_keys(-N_UP)); b, t = nose_leg(); add('legN', b, mat, pN); add('tireN_dark', t, mat, pN, 60); braces('N', 0, N_BRACE, pN, .20, .10)
    cell('FRONT_GEAR_BOX', pN, (NA.x-.45, -.54, L.GROUND_Z_NOSE+.10), (NH.x+.15, .54, NH.z-.35))
    # mains
    f0, f1 = 100+MOVE0, 100+MOVE1
    for s, arg in (('L', 5), ('R', 3)):
        m = V if s == 'L' else mir; ax = (lambda a: V(a)) if s == 'L' else mir_axis; P = list(main_leg()); K = [R.new(), R.new()]; M_LINK.link(K[0], 0, .24, .075); M_LINK.link(K[1], 1, .24, .070); P += K+[leg_door_down()]
        if s == 'R':
            for i, q in enumerate(P): P[i] = R.mirrored(q); q.free()
        p = pivot(f'gearpivot_{s}', arg, f'gear_{s}', frame(m(MH), ax(XX)), leg_keys(-M_UP)); add('leg'+s, P[0], mat, p); add('legdoor'+s, P[6], mat, p)
        slide = [(0, M_SHRINK), (100, M_SHRINK), (SL0, M_SHRINK), (SL1, 0), (200, 0)]; q = pivot(f'gearshrink_{s}', arg, f'gear_shrink{s}', frame(m(MB), UPZ), slide, p, 'loc'); add('strut'+s, P[1], mat, q)
        w = pivot(f'gearbogie_{s}', arg, f'gear_bogie{s}', Matrix.Translation(m(MB)), [(0, 0), (100, 0), (f0+48, 0), (f0+62, -M_TILT), (f1-12, -M_TILT), (f1+6, 0), (200, 0)], q)
        add('bogie'+s, P[2], mat, w); add(f'tire{s}_dark', P[3], mat, w, 60)
        for j, (o, par, nm) in enumerate(((M_LINK.U, p, 'up'), (M_LINK.L0, q, 'low'))):       # torque links follow the shortening
            g = lambda u: M_LINK.ang(u)[j]; ks = [(0, g(M_SHRINK)), (100, g(M_SHRINK))]+[(SL0+(SL1-SL0)*k/6, g(M_SHRINK*(1-k/6))) for k in range(7)]+[(200, 0)]
            add(f'link{s}_{nm}', P[4+j], mat, pivot(f'gearlink{"AB"[j]}_{s}', arg, f'gear_link{"AB"[j]}{s}', frame(m(o), ax(M_LINK.n)), ks, par))
        braces(s, arg, M_BRACE, p, .17, .13, s == 'R')
        y0, y1 = sorted((m(MB-YY*.95).y, m(MB+YY*.95).y)); cell({'L': 'LEFT_GEAR_BOX', 'R': 'RIGHT_GEAR_BOX'}[s], p, (MB.x-1.6, y0, L.GROUND_Z_MAIN+.10), (MB.x+1.6, y1, MH.z-1.3))
        d = leg_door(-.05, .053, .035)                 # (its top is sunk 50 mm into the wing: a thin plate showed its back in far views) dark recess on the wing skin under the leg door: with the gear down it reads as the open leg bay
        if s == 'R': e = R.mirrored(d); d.free(); d = e
        add(f'legbay{s}_dark', d, mat, None)
    # doors
    dp = {}
    for nm, (arg, o, deg, tr) in DOORS.items():
        for k in (0, 1):
            tag = nm[:-1]+'LR'[k]; ar = 3 if arg == 5 and k else arg; b, M, a = door(skin, nm, [(x, -y) for x, y in o] if k else o, deg)      # each cut from its own side of the skin
            dp[tag] = pivot('geardoor_'+tag, ar, 'door_'+tag, M, door_keys(a, tr)); ob = add('door'+tag, b, mat, dp[tag]); R.normals_from(ob, skin)
            if nm == 'NAL': add('sealH'+'LR'[k]+'_dark', hinge_seal(skin, M, abs(o[1][0]-o[0][0]), -1 if k == 0 else 1), mat, dp[tag])
    n, m = NWELL, MWELL; add('sealN_dark', seal(skin, (n['x0']-.05, 0, 0), (n['xm']+.02, 0, 0), (0, -1), 4), mat, dp['NL']); add('sealNA_dark', seal(skin, (n['xm']-.02, 0, 0), (n['x1']+.05, 0, 0), (0, -1), 2), mat, dp['NAL'])
    for q, y in (('L', 1), ('R', -1)): add(f'sealX{q}_dark', seal(skin, (n['xm'], y*.012, 0), (n['xm'], y*(n['y']-.012), 0), (-1, 0), 2), mat, dp['N'+q])      # cross seam, rides on the forward doors
    xs = [n['x0'], X(4.7), X(5.5), n['xm'], n['x1']]; b = ledge(skin, [(x, -n['y'], 0) for x in xs]+[(x, n['y'], 0) for x in xs[::-1]])
    for s in (1, -1):
        k = [m['y0'], 2.0, 2.3, 2.55, 2.75, 2.9, m['y1']]; R.join(b, ledge(skin, [(m['x0'], s*v, 0) for v in k]+[(m['x1'], s*v, 0) for v in k[::-1]]))
    add('sealB_dark', b, mat, None)
    if own: skin.free()
    key_all(); return out


# ------------------------------------------------------------------ checks
POSER = []


def posed(v):
    if not POSER:
        for o in bpy.data.objects:
            ad = o.animation_data
            if ad and ad.action and o.name.startswith('a330_gear'): POSER.append((o, [(c.data_path, c.array_index, c) for c in _fcurves(ad)])); ad.action = None
    for o, fc in POSER:
        for path, i, c in fc: getattr(o, path)[i] = c.evaluate(100+100*v)
    bpy.context.view_layer.update()


def world_bm(o): b = R.new(); b.from_mesh(o.data); b.transform(o.matrix_world); b.normal_update(); return b


def tree(o): b = world_bm(o); t = R.bvh(b); b.free(); return t


def check():
    """wheel contact, stowed clearance, flush doors, swing collisions; prints, returns the number of failures"""
    bad = 0; sk, _ = get_skin(); ts = R.bvh(sk); bo = sk.copy(); cut_wells(bo); tb = R.bvh(bo); D = bpy.data.objects; low = lambda p: ts.ray_cast(V((p.x, p.y, -9)), UPZ)[0]
    def say(ok, s): nonlocal bad; bad += not ok; print(('PASS ' if ok else 'FAIL ')+s)
    mesh = [o for o in D if o.type == 'MESH' and o.name.startswith('a330_gear_')]; sh = lambda o: o.name.replace('a330_gear_', '')
    fixed = ('seal', 'legbay'); legs = [o for o in mesh if not sh(o).startswith(('door',)+fixed)]; doors = [o for o in mesh if sh(o).startswith('door')]
    posed(1)
    for nm, g in (('N', L.GROUND_Z_NOSE), ('L', L.GROUND_Z_MAIN), ('R', L.GROUND_Z_MAIN)):
        v = [D[f'a330_gear_tire{nm}_dark'].matrix_world @ p.co for p in D[f'a330_gear_tire{nm}_dark'].data.vertices]; z = min(p.z for p in v); q = [p for p in v if p.z < z+.002]
        say(abs(z-g) < 5e-4, f'tire {nm} bottom Z {z:.4f} (ground {g}), contact x_ref {L.NOSE_X-max(p.x for p in q):.3f} .. {L.NOSE_X-min(p.x for p in q):.3f}, y {min(p.y for p in q):.3f} .. {max(p.y for p in q):.3f}')
    posed(0)
    for o in [o for o in legs if sh(o)[:4] in ('legN', 'tire', 'bogi') or sh(o).startswith('stayN')]:
        w = world_bm(o); P = [v.co.copy() for v in w.verts]+[f.calc_center_median() for f in w.faces]; ov = [sh(d) for d in doors if tree(d).overlap(R.bvh(w))]; ob = R.bvh(w).overlap(tb); w.free()
        m, wh = min(((-1 if low(p) is None or low(p).z > p.z else ts.find_nearest(p)[3]), i) for i, p in enumerate(P)); p = P[wh]
        say(m > .05 and not ov and not ob, f'stowed {sh(o):12} {m*1000:.0f} mm inside the outer skin at x_ref {L.NOSE_X-p.x:.2f} y {p.y:.2f} z {p.z:.2f}; doors touched {ov or "none"}; well walls {"TOUCHED" if ob else "clear"}')
    for o in doors:
        W = o.matrix_world; g = [x for x in (ts.find_nearest(W @ p.co)[3] for p in o.data.vertices) if x < .002]; say(len(g) > 8 and max(g) < 5e-4, f'closed {sh(o)}: {len(g)} outer vertices on the skin, max off {max(g)*1000:.2f} mm')
    try:                                               # stowed leg inside the wing
        import part_wing as W
        for nm in ('legL', 'strutL', 'stayL_up', 'stayL_low', 'linkL_up'):
            P = [D['a330_gear_'+nm].matrix_world @ p.co for p in D['a330_gear_'+nm].data.vertices]; P = [p for p in P if p.y > 3.10]
            if P: a = min((p.z-W.wing_surface_z(p.x, p.y), p.y) for p in P); c = min((W.wing_surface_z(p.x, p.y, True)-p.z, p.y) for p in P); print(f'NOTE  stowed {nm}: {a[0]*1000:.0f} mm over the lower wing skin (y {a[1]:.2f}), {c[0]*1000:.0f} mm under the upper (y {c[1]:.2f})')
    except ImportError: print('NOTE  no part_wing')
    hits = {}
    for i in list(range(0, 13, 2))+list(range(14, 101, 4)):
        posed(i/100); T = [(sh(o), tree(o)) for o in mesh]
        for k, (a, t) in enumerate(T):
            if not a.startswith(('sealB', 'legbay')) and t.overlap(tb): hits.setdefault((a, 'BODY'), []).append(i)
            for b, u in T[k+1:]:
                if ('door' in a or 'door' in b or 'tire' in a or 'tire' in b) and not a.startswith('legbay') and not b.startswith('legbay') and t.overlap(u): hits.setdefault((a, b), []).append(i)
    ok = lambda a, b: {a, b} <= {'legdoorL', 'legL', 'stayL_low'} or {a, b} <= {'legdoorR', 'legR', 'stayR_low'} or a[:4]+b[:4] in ('bogitire', 'tirebogi', 'legNtire', 'tirelegN') or a.startswith('doorN') and b.startswith('sealN')
    for (a, b), v in sorted(hits.items()):
        if not ok(a, b): print(f'NOTE  contact in travel: {a} x {b} at value {v[0]/100} .. {v[-1]/100} ({len(v)} poses)')
    for i in (20, 40, 60, 80, 90, 95, 100): posed(i/100); print(f'NOTE  value {i/100}: lowest door point {min((o.matrix_world @ p.co).z for o in doors for p in o.data.vertices):.2f}, lowest tire {min((D["a330_gear_tireL_dark"].matrix_world @ p.co).z for p in D["a330_gear_tireL_dark"].data.vertices):.2f}')
    posed(1); sk.free(); bo.free(); return bad


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
    out = os.path.abspath(opt('--out')); os.makedirs(out, exist_ok=True); R.clear_scene(); mat = R.material('Airframe'); fams = [f for f in opt('--with', '').split(',') if f]
    build(mat)
    if '--standin' in A or '--bodydemo' in A: s, _ = get_skin(); cut_wells(s); R.make_object('a330_standin_body', s, mat, sharp_deg=40)
    for f in fams: __import__('part_'+f).build(mat, {'body_cutters': [cut_wells]} if f == 'fuselage' else {})
    rows = R.check_scene(raises='--force' not in A); t = sum(r['tris'] for r in rows if r['name'].startswith('a330_gear_')); print('GEAR triangles', t, 'budget', L.BUDGET['gear'])
    print('stays: nose links %.3f / %.3f, main %.3f / %.3f' % (N_BRACE.l1, N_BRACE.l2, M_BRACE.l1, M_BRACE.l2))
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; sc.frame_set(200); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'gear.blend'))
    n = check() if '--check' in A else 0; print('CHECK failures', n)
    if (n or t > L.BUDGET['gear']) and '--force' not in A: raise R.RlibError(f'{n} gear checks failed, {t} triangles')


if __name__ == '__main__': main()
