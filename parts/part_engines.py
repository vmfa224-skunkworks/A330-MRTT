# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, family engines: two Trent 700 nacelles with pylons, two Cobham 905E pods with pylons.
blender -b -P parts/part_engines.py -- --out DIR [--with wing,fuselage] [--show-dark]   -> DIR/engines.blend + check_scene + own checks
Pod frame: s = meters aft of the spinner tip along POD['axis'], u = left, v = up (square to the axis). The hose tunnel is the
layout.POD contract: liner_check() measures the clear cylinder. Left side is built, the right side is its mirror (only the
round side blister sits on the right-hand side of BOTH pods, as in the photos)."""
import sys, os
_H = os.path.dirname(os.path.abspath(__file__)); _ROOT = os.path.dirname(_H)
for _p in (_H, _ROOT, os.path.join(_ROOT, 'tools')):
    if _p not in sys.path: sys.path.insert(0, _p)
import bpy
from math import sin, cos, pi, tau, asin, acos, atan2, radians, degrees, hypot
from mathutils import Vector
import rlib as R, layout as L

# ------------------------------------------------------------------ wing underside
_wing = None
def wing_z(x, y, upper=False):
    """wing skin height at model X, Y: the wing family's own function when its module is there, else the bare planform table"""
    global _wing
    if _wing is None:
        try:
            from part_wing import wing_surface_z as f; f(L.X(32.5), 19.6); _wing = f; print('engines: wing skin from part_wing.wing_surface_z')
        except Exception as e:
            print('engines: NO part_wing.wing_surface_z (%s): stand-in planform' % type(e).__name__)
            rows = [(p['y'], L.X(p['x_le']), L.X(p['x_te']), (p['z_upper_front_sil']+p['z_lower_front_sil'])/2+L.flex_z(p['y']), 3.5-5*p['y']/28.8, p['t_over_c_est'])
                    for p in L.WING_PLANFORM if p['y'] in (2.82, 8.445, 13.94, 19.6, 28.81)]
            P = R.Planform(rows, te=.012)
            def f(x, y, upper=False):
                a, b = P.at(abs(y))[:2]; return P.skin(abs(y), min(max((a-x)/(a-b), 0), 1))[0 if upper else 1].z
            _wing = f
    return _wing(x, y, upper)


# ------------------------------------------------------------------ engine
E = L.ENGINE; EO = Vector((L.X(E['lip_x']), E['y'], E['axis_z']))
ESEG = 48
CIRC = [(1, 0), (.7071, .7071), (0, 1), (-.7071, .7071), (-1, 0)]
AXE = Vector((-1, 0, 0))
FAN = (1.60, E['fan_d']/2); NOZ = (5.9, 1.0)


def cowl(b):
    q = E['side_profile']; end = (E['length'], E['exit_d']/2)
    R.nacelle(b, EO, r_lip=1.15, throat=(.60, E['throat_d']/2), fan=FAN, nozzle=NOZ, scarf=E['scarf_deg'], seg=ESEG, lip_seg=6, n_out=13,
              outer=dict(top=[(p['x'], p['z_top']) for p in q[1:-1]]+[end], bottom=[(p['x'], -p['z_bot']) for p in q[4:-1]]+[end],
                         width=[(1.37, 1.525), (3.07, 1.54), (5.6, 1.245), end]),
              sections=[(1.37, E['section_AA']), (3.07, E['section_BB']), (5.6, CIRC)])


def mark_ducts(b):
    """face attribute paint_dark = 1 on the exhaust duct wall inside the cowl (one closed solid, so it cannot be its own _dark object)"""
    k = b.faces.layers.int.new('paint_dark')
    for f in b.faces:
        c = f.calc_center_median()-EO; rr = hypot(c.y, c.z); f[k] = int(-c.x > NOZ[0]-.05 and f.normal.y*c.y+f.normal.z*c.z < -.5*rr)


def core(b):
    """fan face with spinner and 20 plain blades, and the plug with its bulkhead deep in the nozzle: all dark"""
    s, r = FAN; h = .30*r
    R.revolve(b, [(s-.62, 0), (s-.58, .055), (s-.44, .165), (s-.26, .275), (s-.08, .352), (s+.02, h), (s+.02, r+.02), (s+.11, r+.02), (s+.11, 0)], 24, EO, (-1, 0, 0), sharp_deg=40)
    for k in range(20):
        g = tau*k/20; e = Vector((0, sin(g), cos(g))); w = Vector((0, cos(g), -sin(g))); Q = []
        for rr, c, a, th in ((h*.93, .20, 25, .030), (.62*r, .29, 46, .018), (r*.99, .33, 62, .010)):
            a = radians(a); d = AXE*cos(a)+w*sin(a); m = d.cross(e); mid = EO+AXE*(s-.02-c/2*cos(a))+e*rr
            Q.append([mid+d*(x*c/2)+m*(y*th) for x, y in ((-1, 0), (-.1, .5), (1, 0), (-.1, -.5))])
        R.loft(b, Q, sharp=(0, 2))
    s, r = NOZ
    R.revolve(b, [(s-.10, 0), (s-.10, r+.02), (s, r+.02), (s, .42), (s+.35, .36), (s+.75, .22), (s+1.05, .07), (s+1.10, 0)], 20, EO, (-1, 0, 0), sharp_deg=40)


def cowl_top(x):
    """crown of the cowl over the axis at x aft of the lip"""
    t = R.table([(p['x'], p['z_top']) for p in E['side_profile']], 'linear'); return t(min(max(x, .05), 7.3))[0]


# engine pylon: x_ref, half width, top and bottom height. Plan from the drawing, side view from the photos (PYLON_*: our estimate)
PYL_BOX_END, PYL_POINT = 25.95, 29.4        # aft end of the bare box, point of the fairing under the wing (photo, wing chord as ruler)
def engine_pylon(b):
    y = EO.y; le = L.X(23.8); hw = E['pylon']['half_width']; zl = wing_z(le-.12, y)       # leading edge height
    W = R.table([(19.45, .035), (19.9, .10), (20.6, .175), (21.6, hw), (23.8, hw), (PYL_BOX_END, hw+.02), (27.3, .175), (28.5, .10), (PYL_POINT, .03)], 'pchip')
    a = EO.z; T = R.table([(19.45, a+1.44), (19.9, a+1.52), (20.6, a+1.62), (21.6, a+1.79), (22.7, a+1.79+.52*(zl+.10-a-1.79)), (23.8, zl+.10)], 'pchip')
    # bottom: 50 mm in the cowl, clear over the nozzle lip, flat to the end of the box, then up into the wing skin
    B = R.table([(24.88, a+1.0), (25.40, a+.985), (PYL_BOX_END, a+1.03)], 'pchip')
    rings = []
    for x in [19.45, 19.9, 20.3, 20.9, 21.7, 22.6, 23.4, 23.8, 24.5, 24.88, 25.45, PYL_BOX_END, 26.5, 27.2, 27.9, 28.7, PYL_POINT]:
        X = L.X(x); w = W(x)[0]
        lo = wing_z(min(X, le-.12), y); hi = wing_z(min(X, le-.12), y, True)
        top = T(x)[0] if x <= 23.8 else min(lo+.16, (lo+hi)/2) if x > 24.4 else (lo+hi)/2
        if x < 24.88: bot = a+cowl_top(x-E['lip_x'])-.10
        elif x <= PYL_BOX_END: bot = B(x)[0]
        else:
            t = (x-PYL_BOX_END)/(PYL_POINT-PYL_BOX_END); z0 = B(PYL_BOX_END)[0]; bot = lo+.04+(z0-lo-.04)*(1-t)**1.25
        rings.append(R.xring(X, w, max(top, bot+.05), bot, count=16, m_top=2.6, m_bot=5, y=y))
    R.loft(b, rings, sharp_rings=(12,))


# ------------------------------------------------------------------ pod: frame and contract
P = L.POD; PN = Vector(P['nose']); AX = Vector(P['axis']).normalized(); UP = Vector((0, 1, 0)).cross(AX).normalized()
if UP.z < 0: UP = -UP
def pt(s, u, v): return PN+AX*s+Vector((0, u, 0))+UP*v
_e = Vector(P['exit'])-PN; SE, VE = _e.dot(AX), _e.dot(UP)      # the exit in the pod frame: 5.702, -0.099
RT = P['tunnel_radius']+.0062                                    # wall radius: facets stay outside the clear cylinder
SF = SE-P['tunnel_depth']-.03                                    # tunnel floor
RP = P['diameter']/2; ST = P['stations']; LEN = P['length']; SCAP = ST['tail_cap'][0]; RCAP = .118
TAIL_UP = .07                                                    # the tail cone's end sits this much over the pod axis (photo)

# Shape measured with cameras fitted to both close-up photos: full diameter and a straight lower line to the mouth's front
# lip at s 4.5, the crown straight to s 5.26, then a straight cone to the cap. The mouth is a slanted cut: its edge lies on cut(s) in side view.
_r = R.table([(.16, .080), (.25, .128), (.40, .190), (.60, .256), (.80, .312), (1.0, .357), (1.2, .389), (1.5, RP), (4.5, RP)], 'pchip')
rad = lambda s: _r(min(s, 4.5))[0]                               # round part, s <= 4.5
S0, S1 = 4.50, 5.89                                             # mouth: front lip, aft end
_t = R.table([(4.5, 0, RP, RP, RP), (4.9, 0, .388, RP, RP), (5.25, 0, .354, .392, RP), (5.5, .004, .303, .334, .390), (SE, .018, .277, .291, .365), (5.80, .034, .228, .260, .25),
              (5.90, .053, .176, .229, .17), (SCAP, TAIL_UP, .128, TAIL_UP+.128, .128)], 'pchip')          # s, height of the widest line, half width, crown height, depth
_k = R.table([(S0, -RP), (4.56, -.366), (4.70, -.325), (4.90, -.285), (5.20, -.236), (5.45, -.187), (SE, -.125), (S1, -.082)], 'pchip')
cut = lambda s: _k(s)[0]
LAMP_S = sum(P['lamps']['stations'])/2                           # the hose stage puts its three lamps at this station
WIN = (LAMP_S-.05, LAMP_S+.05, LAMP_S+.20)                       # recess: lamp panel slants in (faces aft and out), then the floor runs out to the skin
WIN_D = .050
OPEN = [S0, S0+.010, S0+.035, S0+.085, S0+.17, S0+.29, S0+.46, 5.12, *WIN, 5.60, SE, 5.755, 5.805, 5.840, 5.866, S1]
BASE = [60.5, 63.3, 64.5, 73, 83, 97, 110.8, 112, 126, 140, 153.5, 167, 180]; K0 = 4; THMAX = 57
W0, W1 = BASE.index(64.5), BASE.index(110.8)                     # floor of the recess


def recess(s, m):
    """depth of the lamp recess at s, column m of one half: shallower along its lower edge, where the tunnel wall is close"""
    f = (s-WIN[0])/(WIN[1]-WIN[0]) if s < WIN[1] else (WIN[2]-s)/(WIN[2]-WIN[1])
    return WIN_D*{0: .2, 1: .42, 2: .78}.get(m-K0-W0, 1)*max(0, f)
def shape(s):
    """height of the widest line, half width, height over it, depth under it"""
    if s <= S0: r = rad(s); return 0, r, r, r
    c, w, top, dn = _t(s); return c, w, top-c, dn
def theta_e(s):
    """azimuth of the mouth's edge: where the skin meets cut(s); behind the exit the mouth closes as an oval"""
    c, w, _, dn = shape(min(s, SE)); a = degrees(acos(max(-1, min(1, (c-cut(min(s, SE)))/dn))))
    if s <= SE: return a
    x = min(1, (s-SE)/(S1-SE)); return degrees(asin(min(.97, w*sin(radians(a))*(1-x**1.7)**.7/shape(s)[1])))
def columns(s):
    """azimuths (deg from straight down) of one half of the outer skin, first = edge of the opening"""
    e = theta_e(s) if S0 < s < S1 else 0.0; f = min(e, THMAX)
    a = [f+(BASE[0]-f)*k/K0 for k in range(K0)]+BASE
    return [e+(t-THMAX)*(180-e)/(180-THMAX) for t in a] if e > THMAX else a
def outer(s, th):
    c, w, up, dn = shape(s); t = radians(th)
    if SE < s <= S1+1e-9: dn = (c-cut(s))/cos(radians(theta_e(s)))     # keeps the edge on the cut
    return (w*sin(t), c-(dn if th < 90 else up)*cos(t))


def lip(s): return .030*(1-min(1, max(0, s-S0)/.45))              # the lip leans: its inner edge lies this much further aft


def inner_edge(s, grow=0.0):
    """edge of the opening on the tunnel side: thick lip in front, 22 mm at the sides; grow = toward the skin"""
    u, v = outer(s, theta_e(s)); c = shape(s)[0]; r = hypot(u, v-c); w = min(1, u/.30) if s < SE else 1
    d = .022-grow+(RP-(RT-VE)-.022)*(1-w); q = Vector((u, v-c))*((r-d)/r)+Vector((0, c)); o = Vector((0, VE)); k = (q-o).length
    m = RT+grow+(.008 if s < S0+.25 else 0)
    if s <= SE+1e-9 and k < m: q = o+(q-o)*(m/k)
    return q


def hug(s): return 1-.7*min(1, max(0, (s-5.1)/.35))              # hidden skins close in on the visible one where the wall gets thin


def arc(s, n, grow=0.0):
    """inner section at s: n+1 points from the left edge over the roof to the right edge, u from + to -; grow = into the wall"""
    q = inner_edge(min(s, S1-1e-6), grow*hug(s)); o = Vector((0, VE))
    if s <= SE+1e-9:
        d = q-o; k = d.length; a = atan2(d.x, -d.y); out = []
        for i in range(n+1):
            t = a+(tau-2*a)*i/n; x = abs(t-pi)/(pi-a) if a < pi else 0; r = RT+grow+(k-RT-grow)*max(0, x-.15)**2/.7225 if i % n else k
            out.append(Vector((r*sin(t), VE-r*cos(t))))
        return out
    ref = arc(SE, n, grow); q0 = inner_edge(SE, grow*hug(SE)); h0 = VE+RT+grow-q0.y; f = (s-SE)/(S1-SE)
    top = VE+RT+grow; end = inner_edge(S1-1e-6).y+grow; h = top+(end-top)*(1-(1-f)**1.6)-q.y
    return [Vector((p.x*q.x/q0.x, q.y+(p.y-q0.y)*h/h0+2.6*grow*min(1, 2.5*f)*max(0, sin(pi*i/n))**.6)) for i, p in enumerate(ref)]


def v3(b, s, p): return b.verts.new(pt(s, p[0], p[1]))
def quad(b, *v):
    v = [x for i, x in enumerate(v) if x is not v[i-1]]
    if len(v) > 2 and len(set(v)) == len(v): return b.faces.new(v)


def pod_body(b):
    """closed: spinner seat -> skin with the opening -> lip -> coarse inner wall behind the dark liner -> tail cap"""
    N = 2*(K0+len(BASE)-1)                                       # columns 0..N; 0 and N are one vertex outside the opening
    SS = [.16, .22, .37, .50, .66, .84, 1.03, 1.25, 1.55, 2.1, 3.0, 4.1]
    rows = []
    for s in SS+OPEN+[SCAP]:
        A = columns(s); hole = S0 < s < S1; ring = []
        for k in range(N+1):
            m = k if k <= N//2 else N-k; sg = 1 if k <= N//2 else -1; u, v = outer(s, A[m])
            if K0+W0 <= m <= K0+W1 and WIN[0]-1e-6 <= s <= WIN[2]+1e-6:
                u -= recess(s, m)                                  # straight in, seen from the side
            ring.append(None if k == N and not hole else v3(b, s, (sg*u, v)))
        if not hole: ring[N] = ring[0]
        rows.append(ring)
    for A, B in zip(rows, rows[1:]):
        for k in range(N): quad(b, A[k], A[k+1], B[k+1], B[k])
    b.faces.new(rows[0][:N])
    # white tail cap: small step, then a flat dome
    prev = rows[-1][:N]
    for s, r in ((SCAP+.004, RCAP), (SCAP+.045, RCAP), (SCAP+.075, RCAP*.93), (LEN-.008, RCAP*.62)):
        A = columns(SCAP); ring = []
        for k in range(N):
            m = k if k <= N//2 else N-k; t = radians(A[m])*(1 if k <= N//2 else -1); ring.append(v3(b, s, (r*sin(t), TAIL_UP-r*cos(t))))
        for k in range(N): quad(b, prev[k], prev[(k+1) % N], ring[(k+1) % N], ring[k])
        prev = ring
    b.faces.new(prev)
    # lip and the hidden inner wall
    i0 = len(SS); M = 12; g = .019; cup = []
    for j, s in enumerate(OPEN):
        if j in (0, len(OPEN)-1):
            p = v3(b, s+(lip(s) if j == 0 else -.004), (0, VE-RT-g) if j == 0 else (0, inner_edge(S1-1e-6, g*.3).y+.001)); cup.append([p]*(M+1)); continue
        cup.append([v3(b, s+lip(s), p) for p in arc(s, M, g)])
    for j in range(len(OPEN)-1):
        O, Q, A, B = rows[i0+j], rows[i0+j+1], cup[j], cup[j+1]
        quad(b, O[0], Q[0], B[0], A[0]); quad(b, Q[N], O[N], A[M], B[M])
        for k in range(M):
            if j: quad(b, A[k], A[k+1], B[k+1], B[k])
    # forward bore: from the first arc (its front half closes over the lip) to the floor
    bore = lambda s, r: [v3(b, s, (r*sin(tau*k/M), VE-r*cos(tau*k/M))) for k in range(M)]
    F = bore(SF-.03, RT+g); A = cup[1]; p = cup[0][0]; G = bore(S0-.02, RT+g)
    for k in range(M): quad(b, G[k], G[(k+1) % M], F[(k+1) % M], F[k])
    # ring G -> p + first arc: G[0] is straight under p
    C = [p]+A[1:M]                                               # same count as G
    for k in range(M): quad(b, C[k], C[(k+1) % M], G[(k+1) % M], G[k])
    quad(b, p, A[0], A[1]); quad(b, p, A[M-1], A[M])
    b.faces.new(F)
    R.fix_outward(b)


def tunnel(b):
    """dark liner, closed: the visible face IS the contract surface; its back is coarse and hidden in the wall"""
    n, m = 26, 13
    def skin(cnt, grow, sF, sB):
        rows = [[v3(b, s, ((RT+grow)*sin(tau*k/cnt), VE-(RT+grow)*cos(tau*k/cnt))) for k in range(cnt)] for s in (sF, sB)]
        rows = [r+[r[0]] for r in rows]
        for s in OPEN[2:-1]:
            a = arc(s, cnt, grow); rows.append([v3(b, s+lip(s), p) for p in a])
        for A, B in zip(rows, rows[1:]):
            for k in range(cnt): quad(b, A[k], A[k+1], B[k+1], B[k])
        b.faces.new(rows[0][:-1]); return rows
    I = skin(n, .0, SF, S0+.034); O = skin(m, .0165, SF-.012, S0+.034)
    return I, O


def tunnel_closed(b):
    I, O = tunnel(b)
    # join both skins along their open edge: floor point -> left edge -> aft end -> right edge
    def loop(Rw): n = len(Rw[0])-1; return [Rw[1][0]]+[r[0] for r in Rw[2:]], [r[n] for r in Rw[2:]], Rw[-1], n
    (l0, r0, e0, n), (l1, r1, e1, m) = loop(I), loop(O)
    for a, c in ((l0, l1), ([l0[0]]+r0, [l1[0]]+r1)):
        for i in range(len(a)-1): quad(b, a[i], a[i+1], c[i+1], c[i])
    # the aft ends (two arcs that share their end columns)
    i = k = 0
    while i < n or k < m:
        if k == m or (i < n and (i+1)/n <= (k+1)/m): b.faces.new((e0[i], e0[i+1], e1[k])); i += 1
        else: b.faces.new((e0[i], e1[k+1], e1[k])); k += 1
    R.fix_outward(b)


def lamp_panels(b):
    """dark plate on the slanted front wall of each recess, facing aft and out (the hose stage puts its three round lamps on it)"""
    ks = range(K0+W0, K0+W1+1)
    for sg in (1, -1):
        G = []
        for off in (.005, -.010):
            G.append([[v3(b, s, (sg*(outer(s, columns(s)[k])[0]-recess(s, k)+off), outer(s, columns(s)[k])[1])) for k in ks] for s in (WIN[0]+.006, WIN[1]-.004)])
        n = len(G[0][0]); m = len(G[0])
        for g in G:
            for i in range(m-1):
                for k in range(n-1): quad(b, g[i][k], g[i][k+1], g[i+1][k+1], g[i+1][k])
        rim = [(0, k) for k in range(n)]+[(i, n-1) for i in range(1, m)]+[(m-1, k) for k in range(n-2, -1, -1)]+[(i, 0) for i in range(m-2, 0, -1)]
        for (i, k), (p, q) in zip(rim, rim[1:]+rim[:1]): quad(b, G[0][i][k], G[0][p][q], G[1][p][q], G[1][i][k])
    R.fix_outward(b)


def dome(b, s, az, ls, lw, h, seg=12):
    """low blister on the skin: az = degrees from straight down toward +u; ls, lw = half length, half width"""
    t = radians(az); r = rad(s); n = Vector((0, sin(t), 0))-UP*cos(t); o = pt(s, r*sin(t), -r*cos(t)); w = AX.cross(n)
    prof = [(-.05, 0), (-.05, 1), (-.012, 1), (h*.45, .88), (h*.85, .50), (h, 0)]
    def warp(p, k):
        d = p-o; return o+n*d.dot(n)+AX*(d.dot(AX)*ls)+w*(d.dot(w)*lw)
    R.revolve(b, prof, seg, o, n, sharp_deg=60, warp=warp)


def rail(b, az, s0=2.32, s1=3.05):
    t = radians(az); n = Vector((0, sin(t), 0))-UP*cos(t); w = AX.cross(n); q = [pt(s, rad(s)*sin(t), -rad(s)*cos(t)) for s in (s0, s1)]
    R.loft(b, [[p+w*a+n*h for a, h in ((-.008, -.03), (.008, -.03), (.008, .022), (-.008, .022))] for p in q], sharp=range(4))


def vane(b):
    """flat plate on the outboard side, root s 3.02..3.64, 0.20 m span (left pod: +u)"""
    rings = []
    for u, a, c, h in ((.35, 3.02, 3.64, .011), (RP+.17, 3.115, 3.605, .007), (RP+.20, 3.145, 3.59, .004)):
        m = c-a; rings.append([pt(s, u, v+.01) for s, v in ((a, 0), (a+.09*m, h), (c-.12*m, h), (c, .002), (c, -.002), (c-.12*m, -h), (a+.09*m, -h))])
    R.loft(b, rings, sharp=(0, 1, 2, 3, 4, 5, 6))


HUB_S = .115
def spinner(b): R.revolve(b, [(0, 0), (.006, .022), (.022, .044), (.05, .061), (.085, .068), (.175, .068), (.178, 0)], 16, PN, AX, sharp_deg=40)
def blades(b):
    foil = [(-.5, 0), (-.2, .5), (.2, .42), (.5, 0), (.2, -.30), (-.2, -.30)]; c0 = pt(HUB_S, 0, 0)
    for sg in (1, -1):
        rings = []
        for r, c, th, tw in ((.05, .050, .022, 28), (.12, .062, .016, 40), (.21, .060, .011, 52), (.285, .050, .008, 60), (P['rat']['diameter']/2, .036, .005, 62)):
            w = radians(tw); t = Vector((0, 1, 0))*sg; d = AX*cos(w)+t*sin(w); n = t*cos(w)-AX*sin(w)
            rings.append([c0+UP*(sg*r)+d*(p*c)+n*(q*th) for p, q in foil])
        R.loft(b, rings, sharp=(0, 3))


# ------------------------------------------------------------------ pod pylon and the fairing behind it
PY = dict(le0=29.9, te0=32.80, le1=30.5, te1=33.20)              # x_ref at the pod crown and at the wing; trailing edges from the photo
PHW = P['pylon']['thickness']/2


def slab(le, te, h, n=4):
    """section from above: elliptic nose, flat sides, tapered tail with a 24 mm blunt edge; starts at the nose, left side first"""
    c = le-te; f, a = .30*c, .34*c; up = [(le-f*(1-cos(pi/2*k/n)), h*sin(pi/2*k/n)) for k in range(n+1)]
    up += [(te+a+(le-f-te-a)*.5, h)]+[(te+a*(1-k/4), h-(h-.012)*(k/4)**1.7) for k in range(5)]
    return up+[(x, -y) for x, y in up[:0:-1]]


def pod_pylon(b):
    y0 = P['y']; rings = []; crown = lambda x: pt((x-P['nose'][0])/AX.x, 0, RP).z
    top = slab(L.X(PY['le1']), L.X(PY['te1']), PHW)
    for t, dz in ((0, -.09), (0, .02), (.5, 0), (1, -.02), (1, .07)):
        o = slab(L.X(PY['le0']+(PY['le1']-PY['le0'])*t), L.X(PY['te0']+(PY['te1']-PY['te0'])*t), PHW)
        ring = []
        for (x, y), (X, Y) in zip(o, top):
            z0, z1 = crown(x), wing_z(X, y0+Y); ring.append(Vector((x, y0+y, z0+(z1-z0)*t+dz)))
        rings.append(ring)
    n = len(top); R.loft(b, rings, sharp=(n//2, n//2+1), seam=(0, n//2))


FAIR = [(30.95, .05, -.04), (31.4, .10, .03), (32.0, .122, .10), (32.7, .126, .19), (33.3, .122, .27), (34.0, .108, .33), (34.45, .094, .335), (34.80, .076, .315), (35.10, .056, .265)]
def pod_fairing(b):
    """x_ref, half width, depth under the wing skin. Its top stays INSIDE the wing (checked per vertex, at the vertex' own span station) up to
    the trailing edge; only the part behind it shows a top, at trailing edge height and falling slightly. Ends blunt 0.35 m behind the edge"""
    y0 = P['y']; W = R.table(FAIR, 'pchip'); rows = sorted((p['y'], p['x_te']) for p in L.WING_PLANFORM); TE = R.table(rows, 'linear')
    te = lambda y: L.X(TE(y)[0])                                 # trailing edge X at span station y
    q = te(y0)+.10; sl = (wing_z(q, y0)-wing_z(q+.8, y0))/.8; rings = []
    for x in [30.95, 31.4, 32.1, 32.7, 33.3, 33.9, 34.35, 34.60, 34.71, 34.79, 34.95, 35.10]:
        X = L.X(x); w, d = W(x); lo = wing_z(X, y0) if X > q else wing_z(q, y0)+sl*(q-X)*.55
        hi = wing_z(max(X, te(y0)), y0, True); ring = R.xring(X, w, max(hi, lo-d+.05), lo-d, count=16, m_top=6, m_bot=6, y=y0)
        for p in ring:
            e = te(p.y)
            if X > e: a, c = wing_z(X, p.y), wing_z(X, p.y, True); cap = a+.45*(c-a)
            else: cap = wing_z(e+.001, p.y)-.002-.10*(e-X)
            p.z = min(p.z, cap)
        rings.append(ring)
    R.loft(b, rings, sharp_rings=(-1,))


# ------------------------------------------------------------------ build
def build(mat, ctx=None):
    out = []
    def both(stem, make, right=None, **kw):
        b = R.new(); make(b); r = R.mirrored(b)
        if right: R.join(r, right)
        for sd, m in (('L', b), ('R', r)):
            pv = kw.get('pivot'); k = dict(kw)
            if pv is not None and sd == 'R': k['pivot'] = Vector((pv.x, -pv.y, pv.z))
            out.append(R.make_object(stem.replace('#', sd), m, mat, **k))
    both('a330_engine#_cowl', lambda b: (cowl(b), mark_ducts(b)))
    both('a330_engine#_core_dark', lambda b: core(b))
    both('a330_engine#_pylon', engine_pylon, sharp_deg=50)
    # pods: the round blister is on the right-hand side of both, everything else is mirrored
    def body(b, side):
        pod_body(b); R.sharp_by_angle(b, 32)
        for az in (28, -28): dome(b, 2.75, az, .125, .062, .034)
        for az in (43, -43): rail(b, az)
        dome(b, 2.45, -82*side, .165, .140, .060); vane(b); return b
    r = R.new(); body(r, -1); rm = R.mirrored(r); r.free(); l = body(R.new(), 1)
    out.append(R.make_object('a330_podL_body', l, mat)); out.append(R.make_object('a330_podR_body', rm, mat))
    both('a330_pod#_tunnel_dark', tunnel_closed, sharp_deg=50); both('a330_pod#_lamps_dark', lamp_panels, sharp_deg=50)
    both('a330_pod#_turbine', lambda b: (spinner(b), blades(b)), pivot=pt(HUB_S, 0, 0))
    both('a330_pod#_pylon', lambda b: (pod_pylon(b), pod_fairing(b)), sharp_deg=42)
    return out


# ------------------------------------------------------------------ checks
def tree(o):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])


def tunnel_check(raises=True):
    """rays from the contract axis outward, all pod / pylon / wing objects: smallest hit = radius of the clear cylinder"""
    bad = []
    for sd, sg in (('L', 1), ('R', -1)):
        T = [(o.name, tree(o)) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('a330_pod', 'a330_wing'))]
        e = Vector(P['exit']); e.y *= sg; low = (9, None); D = P['tunnel_depth']
        for i in range(0, 66):
            o = e-AX*(D*i/65)
            for k in range(96):
                d = Vector((0, sin(tau*k/96), 0))+UP*cos(tau*k/96)
                for n, t in T:
                    h = t.ray_cast(o, d)
                    if h[0] is not None and h[3] < low[0]: low = (h[3], (n, round(D*i/65, 2), round(360*k/96)))
        dep = min(h[3] for n, t in T for h in [t.ray_cast(e+AX*.0, -AX)] if h[0] is not None)
        aft = min([9]+[h[3] for n, t in T for h in [t.ray_cast(e, AX)] if h[0] is not None])
        # the trailed hose behind the exit, 0.0375 m radius
        near = 9
        for ang in (-11,):                                           # the trailed hose leaves about 11 deg down
            d = (AX*cos(radians(ang))+UP*sin(radians(ang))).normalized()
            for i in range(1, 60):
                q = e+d*(i*.01)
                for n, t in T: near = min(near, (t.find_nearest(q)[0]-q).length)
        ok = low[0] >= P['tunnel_radius'] and dep >= D
        print(f'TUNNEL {sd}: clear radius {low[0]:.4f} (nearest {low[1]}), clear depth {dep:.3f} m from exit {tuple(round(c, 3) for c in e)}, nothing behind the exit on the axis: {aft == 9}, hose center to nearest skin aft of the exit {near:.3f}  {"ok" if ok else "FAIL"}')
        if not ok: bad.append(sd)
    if bad and raises: raise R.RlibError('tunnel contract broken: '+str(bad))


if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); os.makedirs(out, exist_ok=True); R.clear_scene()
    M = R.material('Airframe'); obs = build(M); R.check_scene(budget=L.BUDGET['engines'], raises='--force' not in A)
    for fam in (A[A.index('--with')+1].split(',') if '--with' in A else []):
        try: __import__('part_'+fam).build(M, {})
        except Exception as e: print('CONTEXT', fam, 'did not build:', type(e).__name__, e)
    tunnel_check('--force' not in A)
    if '--show-dark' in A:                                       # pictures only
        D = R.material('dark', (.03, .03, .033))
        for o in obs:
            k = o.data.attributes.get('paint_dark')
            if k:
                o.data.materials.append(D); print(o.name, 'exhaust duct faces', sum(v.value for v in k.data))
                for p, v in zip(o.data.polygons, k.data): p.material_index = v.value
        for o in bpy.data.objects:
            if o.type == 'MESH' and '_dark' in o.name: o.data.materials.clear(); o.data.materials.append(D)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'engines.blend'))
