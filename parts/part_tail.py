# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, family tail: fin with dorsal and root fairing, rudder, two tailplane halves with elevators, seal plates, static wicks.
blender -b -P parts/part_tail.py -- --out DIR [--with fuselage,wing] [--stub]   -> DIR/tail.blend + check_scene + bury table
--stub adds a plain tail cone from layout.fuselage() for looking at the joints without part_fuselage.py.
Every horizontal (fin) or streamwise (tailplane) station is one airfoil ring; surfaces are cut out with rlib.cut_flap."""
import sys, os, importlib
_H = os.path.dirname(os.path.abspath(__file__)); _ROOT = os.path.dirname(_H)
for _p in (_H, os.path.join(_ROOT, 'tools'), _ROOT):
    if _p not in sys.path: sys.path.insert(0, _p)
import bpy, bmesh
from math import sin, cos, pi, sqrt, asin, degrees, tau
from mathutils import Vector
import rlib as R, layout as L

X, F, T = L.X, {k: v['v'] for k, v in L.FIN.items()}, {k: v['v'] for k, v in L.TAILPLANE.items()}
# ---- numbers that are not in layout.py
TE = 0.012                                  # blunt trailing edge, m
N_FIN, N_STAB = 14, 14                      # points per airfoil side
GAP, SIDE = 0.015, 0.010                    # hinge slot at the skin, side slot
FIN_BASE, RUD_BASE = 2.20, 2.45             # buried ends: the crown is at z 2.82 .. 2.68 there, so no stub shows under the rudder
DORSAL = [(2.850, 45.36), (2.929, 45.524), (3.065, 45.90), (3.279, 46.482), (3.520, 47.032), (3.777, 47.544), (4.055, 48.018),
          (4.348, 48.446), (4.658, 48.829)]  # (z, x) leading edge of the dorsal fillet, from the side view
TIP_ROUND = (0.50, 0.40)                    # fin tip front corner: starts this far below the tip, ends this far aft (kc30_side photo)
TIP_ROLL = 0.045                            # height over which the flat fin tip rolls in
STAB_Z = dict(le=(1.519, 1.748, 0.0984), te=(0.74, 1.543, 0.1005), drop=0.045)   # (y, z, dz/dy) from the side drawing; drop: the root sits this much lower, fading to 0 at the tip
STAB_TE = [(0.765, 55.616), (9.713, 58.463)]   # (y, x) top view; layout te_line starts 0.17 m too far aft (it joins the body corner)
STAB_TIP = [(8.548, 55.688), (8.773, 55.862), (8.970, 56.063), (9.173, 56.337), (9.371, 56.749),
            (9.519, 57.313), (9.633, 57.885), (9.700, 58.360)]   # (y, x) raked tip, top view
STAB_BASE = 0.40                            # |y| of the buried root ring
ELEV_ROOT = ((54.560, 1.000), (55.630, 0.810))   # (x, y) slanted inboard edge of the elevator (drawing: 1.197 at the hinge; photos show no gap there)
FAIRING = dict(x=(47.60, 48.6, 49.6, 50.4, 50.95, 51.3, 51.6, 51.85, 52.05, 52.22, 52.38, 52.53, 52.70, 52.95), crest=(50.9, 3.30), z0=2.50,
               front=2.76, aft=2.68, flare=0.235)   # root fairing: ring stations, crest (x, z), both ends under the crown
PLATE = dict(x0=50.78, x1=54.30, up=0.70, down=1.02, rim=0.055, inner=0.034)     # oval seal plate round the tailplane root
WICK = (0.26, 0.007)                        # static discharger length, radius


def _lerp(a, b, t): return a+(b-a)*t


# ------------------------------------------------------------------ the body under the roots
def cone(x0=36.0, x1=57.45, n=40, count=64):
    """plain tail cone from layout.fuselage(): stand-in for part_fuselage.skin()"""
    b = R.new(); xs = [_lerp(x0, x1, i/n) for i in range(n+1)]
    f = R.table([(x, *L.fuselage(x)) for x in [36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 55, 56, 56.5, 57, 57.3, 57.5]], 'pchip')
    R.loft(b, [R.xring(X(x), f(x)[2], f(x)[0], f(x)[1], count=count) for x in xs]); return b


def body(ctx=None):
    """closed body bmesh: ctx['body_skin'], else part_fuselage.skin(), else the cone. Caller frees it."""
    if ctx and ctx.get('body_skin'): return ctx['body_skin'].copy(), 'ctx'
    if os.path.exists(os.path.join(_H, 'part_fuselage.py')):
        try: return importlib.import_module('part_fuselage').skin(), 'part_fuselage.skin()'
        except Exception as e: print('TAIL: part_fuselage.skin() not usable:', repr(e))
    return cone(), 'layout.fuselage() stand-in'


# ------------------------------------------------------------------ fin
def fin_te(z): return F['root_le_x']+F['root_chord']+(F['tip_le_x']+F['tip_chord']-F['root_le_x']-F['root_chord'])*(z-F['root_z'])/F['height']


def fin_le(z): return F['root_le_x']+(F['tip_le_x']-F['root_le_x'])*(z-F['root_z'])/F['height']


def fin_hinge(z):
    (a, za), (b, zb) = F['rudder_hinge']; return _lerp(a, b, (z-za)/(zb-za))


FIN_TIP = F['root_z']+F['height']


def fin_planform():
    zt = FIN_TIP; dz, dx = TIP_ROUND
    t = lambda z: 2*_lerp(F['half_thickness_root'], F['half_thickness_tip'], max(z-3.3, 0)/(zt-3.3))
    le = [(FIN_BASE, DORSAL[0][1])]+DORSAL+[(z, fin_le(z)) for z in (6.6, 8.9)]
    P0, C, P1 = (fin_le(zt-dz), zt-dz), (fin_le(zt), zt), (fin_le(zt)+dx, zt)
    for i in range(5):
        u = i/4; x, z = ((1-u)**2*a+2*u*(1-u)*b+u*u*c for a, b, c in zip(P0, C, P1))
        if z < zt-TIP_ROLL-.012: le.append((z, x))
    # the roll starts at zt-TIP_ROLL: the leading edge there, then the same edge carried on above the tip (cut off below)
    u = 1-sqrt(TIP_ROLL/dz); xr = (1-u)**2*P0[0]+2*u*(1-u)*C[0]+u*u*P1[0]
    le += [(zt-TIP_ROLL, xr), (zt+.30, xr+.05)]
    return R.Planform([(z, X(x), X(fin_te(z)), 0, 0, t(z)/(fin_te(z)-x)) for z, x in le], te=TE, camber=0, n=N_FIN, axis='z', tip='flat')


def _slice(bm, co, no):
    """cut a closed solid with a plane, keep the side the normal points AWAY from, close it with one face; returns that face"""
    co, no = Vector(co), Vector(no)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), dist=1e-6, plane_co=co, plane_no=no, clear_outer=True)
    ed = [e for e in bm.edges if e.is_boundary]; lp = R._loops(ed)
    if len(lp) != 1: raise R.RlibError(f'part_tail._slice: {len(lp)} loops')
    f = bm.faces.new(lp[0]); f.smooth = True
    for e in ed: e.smooth = False; e.seam = True
    bm.normal_update(); R.fix_outward(bm); bm.normal_update(); return f


def _roll_tip(bm, face, h, nose):
    """close a flat fin tip with a quarter-round roll of height h instead of a square edge; nose = how far the leading edge draws in"""
    v0 = list(face.verts); xs = [v.co.x for v in v0]; xh, xl = min(xs), max(xs)
    bmesh.ops.delete(bm, geom=[face], context='FACES_ONLY'); prev = v0
    for a in (35, 65):
        s, c = sin(a*pi/180), cos(a*pi/180); k = 1-(1-c)*.85
        row = [bm.verts.new((v.co.x-nose*(1-c)*((v.co.x-xh)/(xl-xh))**2, v.co.y*k, v.co.z+h*s)) for v in v0]
        for i in range(len(v0)):
            j = (i+1) % len(v0); f = bm.faces.new((prev[i], prev[j], row[j], row[i])); f.smooth = True
        prev = row
    top = [bm.verts.new((v.co.x, v.co.y*.35, FIN_TIP)) for v in prev]
    for i in range(len(v0)):
        j = (i+1) % len(v0); f = bm.faces.new((prev[i], prev[j], top[j], top[i])); f.smooth = True
    bm.faces.new(top).smooth = True
    for a, b in zip(v0, v0[1:]+v0[:1]):
        e = bm.edges.get((a, b)); e.smooth = True; e.seam = True
    bm.normal_update(); R.fix_outward(bm); bm.normal_update()


def fin():
    """(fin bmesh, rudder bmesh, Hinge, uncut skin, Planform)"""
    P = fin_planform(); w = R.new()
    P.build(w, len(P.rows)+2, keep=(RUD_BASE,)); skin = w.copy(); y1 = FIN_TIP+.15
    h = lambda z: (X(fin_hinge(z)), 0, z)
    r, hinge = R.cut_flap(w, RUD_BASE, y1, h(RUD_BASE), h(y1), GAP, SIDE, normal=(0, 0, 1), nose_seg=4)
    for b, q in ((w, .06), (r, 0)): _roll_tip(b, _slice(b, (0, 0, FIN_TIP-TIP_ROLL), (0, 0, 1)), TIP_ROLL, q)
    return w, r, R.Hinge(hinge.p0, h(FIN_TIP)), skin, P


def root_fairing(bm, fin_tree):
    """low swelling where the fin meets the crown; fairs down into the crown just ahead of the rudder hinge (both ends are buried)"""
    A = FAIRING; a, b = A['x'][0], A['x'][-1]; xc, zc = A['crest']; rings = []
    half_t = lambda x, z: fin_tree.ray_cast(Vector((X(x), 3, z)), Vector((0, -1, 0)))[0].y     # the real fin mesh, so the upper edge is a clean line
    for x in A['x']:
        t = (xc-x)/(xc-a) if x < xc else (x-xc)/(b-xc); zt = zc-(zc-A['front' if x < xc else 'aft'])*(t*t*(3-2*t)*.6+t*.4*t if x < xc else t*t*(3-2*t))
        u = (x-a)/(b-a); e = max(A['flare']*sin(pi*u**.85), .05); side = []
        for v, g in ((0, 1), (.35, .84), (.64, .54), (.85, .24), (1, 0)):       # v = height share, g = share of the flare
            z = _lerp(A['z0'], zt, v); side.append((half_t(x, z)+e*g, z))
        y, z = side[-1]; half = [(side[0][0], 2.30)]+side+[(max(y-.10, .01), z+.06)]
        rings.append([Vector((X(x), a, b)) for a, b in half]+[Vector((X(x), -a, b)) for a, b in half[::-1]])
    R.loft(bm, rings, sharp=(), seam=(0,), cap0='flat', cap1='flat')


# ------------------------------------------------------------------ tailplane
def stab_edges(y):
    (ya, xa), (yb, xb) = T['le_line']; (yc, xc), (yd, xd) = STAB_TE
    xt = _lerp(xc, xd, (y-yc)/(yd-yc)); xl = _lerp(xa, xb, (y-ya)/(yb-ya))
    if y > STAB_TIP[0][0]: xl = next(_lerp(p[1], q[1], (y-p[0])/(q[0]-p[0])) for p, q in zip(STAB_TIP, STAB_TIP[1:]) if y <= q[0]+1e-9)
    return xl, xt


def stab_hinge(y):
    (a, xa), (b, xb) = T['elevator_hinge']; return _lerp(xa, xb, (y-a)/(b-a))


def stab_planform(clean=False):
    """clean = without the shortened root rows: only for the shading normals"""
    rows = []; y8 = STAB_TIP[0][0]; ye = ELEV_ROOT[1][1]-.03
    for y in [STAB_BASE, ye-.03, ye, 1.2, 3.6, 6.1]+[p[0] for p in STAB_TIP]+[]:
        xl, xt = stab_edges(y); c = xt-xl; z = [s[1]+s[2]*(y-s[0]) for s in (STAB_Z['le'], STAB_Z['te'])]; d = z[0]-z[1]
        if y > y8: q = stab_edges(y8); d = ((STAB_Z['le'][1]+STAB_Z['le'][2]*(y8-STAB_Z['le'][0]))-(STAB_Z['te'][1]+STAB_Z['te'][2]*(y8-STAB_Z['te'][0])))*c/(q[1]-q[0])
        drop = STAB_Z['drop']*max(0, 1-y/8.5); tc = _lerp(.088, .105, min(max(y-2.2, 0)/6.3, 1))
        zc = z[1]+.75*d-drop; tw = degrees(asin(d/c))
        if y < ye-.001 and not clean: f = .80; xt = xl+c*f; zc = z[1]+.75*d-drop+(.25-.25*f)*d; tc = tc/f       # buried root: no fixed stub beside the elevator
        rows.append((y, X(xl), X(xt), zc, tw, tc))
    return R.Planform(rows, te=TE, camber=0, n=N_STAB, tip='flat')


def stab():
    """left half: (tailplane bmesh, elevator bmesh, Hinge, uncut skin, Planform)"""
    P = stab_planform(); w = R.new(); y0, y1 = ELEV_ROOT[1][1]-.005, T['elevator_hinge'][1][0]
    P.build(w, len(P.rows)+1); Q = stab_planform(True); skin = R.new(); Q.build(skin, len(Q.rows)+1)

    def h(y): x = stab_hinge(y); a, b = stab_edges(y); return P.chord(y, (x-a)/(b-a))
    e, hinge = R.cut_flap(w, y0, y1, h(y0), h(y1), GAP, SIDE, nose_seg=4)
    for v in w.verts:                       # squash the sliver of fixed trailing edge inboard of the slot into the body
        if v.co.y < y0 and v.co.x < X(54.72): v.co.x = X(54.72)+(v.co.x-X(54.72))*.02
    (xa, ya), (xb, yb) = ELEV_ROOT; d = Vector((X(xb)-X(xa), yb-ya, 0)); _slice(e, (X(xa), ya, 0), Vector((d.y, -d.x, 0)) if -d.x < 0 else Vector((-d.y, d.x, 0)))
    root_web(w, P); return w, e, hinge, skin, P


def root_web(bm, P):
    """thin fixed plate between body and elevator root, half as thick as the section: closes the view through the gap, keeps the line"""
    (xa, ya), (xb, yb) = ELEV_ROOT; rings = []; Q = stab_planform(True)
    for x in (54.38, 54.95, xb-.03):
        yo = _lerp(ya, yb, (x-xa)/(xb-xa))+.03; a, b = stab_edges(yo); f = (x-a)/(b-a); u, l = Q.skin(yo, f); m, h = (u.z+l.z)/2, (u.z-l.z)*.25; rings.append([Vector((X(x), y, z)) for y, z in ((.40, m-h), (yo, m-h), (yo, m+h), (.40, m+h))])
    R.loft(bm, rings, sharp=(0, 1, 2, 3), seam=(0,), cap0='flat', cap1='flat')


def seal_plate(bm, tree, P, count=28):
    """egg-shaped plate the tailplane root slides on: follows the body skin, raised rim, closed behind (left side)"""
    A = PLATE; ln = A['x1']-A['x0']; xc = A['x0']+ln*.36

    def line(x): y = 1.4; a, b = stab_edges(y); return P.chord(y, min(max((x-a)/(b-a), 0), 1)).z
    out = []
    for i in range(count):
        a = tau*i/count; s = (1-cos(a))/2; u = s**1.15 if a <= pi else s**1.15; h = 2.598*sqrt(max(u, 0))*(1-u); h = max(h, 0)**.9
        x = A['x0']+ln*u; out.append((x, line(x)+(A['up'] if a <= pi else -A['down'])*h))
    zc = line(xc)-.12

    def pt(p, r, off):
        x, z = _lerp(xc, p[0], r), _lerp(zc, p[1], r); loc, n, *_ = tree.ray_cast(Vector((X(x), 6, z)), Vector((0, -1, 0)))
        if loc is None: raise R.RlibError(f'seal_plate: no body at x {x:.2f} z {z:.2f}')
        return loc+n*off
    prof = [(1.0, -.06), (1.0, A['rim']*.45), (.975, A['rim']), (.93, A['rim']*.9), (.90, A['inner']), (.55, A['inner'])]
    V = [[bm.verts.new(pt(p, r, o)) for p in out] for r, o in prof]; fc = []
    for a, b in zip(V, V[1:]):
        for i in range(count): j = (i+1) % count; fc.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for ring, off in ((V[-1], A['inner']), (V[0], -.10)):
        c = bm.verts.new(pt((xc, zc), 0, off))
        for i in range(count): fc.append(bm.faces.new((ring[i], ring[(i+1) % count], c)))
    for f in fc: f.smooth = True
    for i in range(count):
        e = bm.edges.get((V[0][i], V[0][(i+1) % count])); e.smooth = False; e.seam = True
    bm.normal_update(); R.fix_outward(bm)


def wick(bm, p, d):
    ln, r = WICK; d = Vector(d).normalized(); p = Vector(p)-d*.03; a = d.orthogonal().normalized(); b = d.cross(a)
    q = [bm.verts.new(p+a*r*cos(tau*i/3)+b*r*sin(tau*i/3)) for i in range(3)]; t = [bm.verts.new(v.co+d*(ln+.03)-(v.co-p)*.5) for v in q]
    F_ = [bm.faces.new(q), bm.faces.new(t)]+[bm.faces.new((q[i], q[(i+1) % 3], t[(i+1) % 3], t[i])) for i in range(3)]
    bmesh.ops.recalc_face_normals(bm, faces=F_)


def wicks(Pf, Ps):
    b = R.new()
    for k in range(5): z = FIN_TIP-.08-.39*k; wick(b, (X(fin_te(z)), 0, z), (-1, 0, 0))
    for s in (1, -1):
        for y in (8.45, 9.15, 9.64): p = Ps.chord(y, 1); wick(b, (p.x, s*p.y, p.z), (-1, s*.05, .05))
    return b


# ------------------------------------------------------------------ assembly
def build(mat, ctx=None):
    dark = (ctx or {}).get('dark', mat); obs = []; bod, src = body(ctx); tree = R.bvh(bod)
    w, r, h, skin, Pf = fin()
    o = R.make_object('a330_tail_fin', w, mat, sharp_deg=40); R.normals_from(o, skin); obs.append(o)
    o = R.make_object('a330_tail_rudder', r, mat, pivot=h.matrix(), sharp_deg=40); R.normals_from(o, skin); obs.append(o)
    b = R.new(); root_fairing(b, R.bvh(skin)); skin.free(); obs.append(R.make_object('a330_tail_finroot', b, mat, sharp_deg=50))
    w, e, h, skin, Ps = stab(); m = [R.mirrored(q) for q in (w, e, skin)]; flip = lambda p: Vector((p.x, -p.y, p.z))
    for s, a, c, k, H in (('L', w, e, skin, h), ('R', *m, R.Hinge(flip(h.p1), flip(h.p0)))):
        o = R.make_object('a330_tail_stab'+s, a, mat, sharp_deg=40); R.normals_from(o, k); obs.append(o)
        o = R.make_object('a330_tail_elevator'+s, c, mat, pivot=H.matrix(), sharp_deg=40); R.normals_from(o, k); obs.append(o); k.free()
    b = R.new(); seal_plate(b, tree, Ps); m = R.mirrored(b)
    for s, q in (('L', b), ('R', m)): obs.append(R.make_object('a330_tail_sealplate'+s, q, mat, sharp_deg=50))
    obs.append(R.make_object('a330_tail_wicks_dark', wicks(Pf, Ps), dark))
    # bury test
    print('TAIL body:', src)
    for n, pts in (('fin base ring', Pf.ring(FIN_BASE)), ('fin ring at z 2.55', [p for p in Pf.ring(2.55)]), ('tailplane root ring', Ps.ring(STAB_BASE)),
                   ('rudder foot', [Vector((X(x), 0, RUD_BASE+.02)) for x in (53.0, 54.2, 55.5)])):
        d = R.depth_inside(pts, tree); print(f'TAIL bury {n:22} min {min(d):+.3f} m  {"ok" if min(d) >= .05 else "TOO SHALLOW"}')
    bod.free(); return obs


def main():
    A = sys.argv[sys.argv.index('--')+1:]; out = A[A.index('--out')+1]; os.makedirs(out, exist_ok=True); R.clear_scene()
    G = R.material(L.MATERIAL); D = R.material('dark', (.05, .05, .05)); ctx = dict(dark=D)
    for f in (A[A.index('--with')+1].split(',') if '--with' in A else []):
        if os.path.exists(os.path.join(_H, f'part_{f}.py')): importlib.import_module('part_'+f).build(G, {})
        else: print('no module part_'+f)
    if '--stub' in A: R.make_object('a330_fuselage_stub', cone(), G)
    build(G, ctx)
    R.check_scene(prefix='a330_tail_', budget=L.BUDGET['tail'])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'tail.blend'))


if __name__ == '__main__': main()
