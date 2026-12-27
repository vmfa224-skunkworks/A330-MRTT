# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 hose: the one description of the hose line, shared by add_hoses.py and check_hoses.py (pure Python, no bpy).

Plane of one hose: origin = POD['exit'], +x forward, +z up (meters). The chain is rooted at the BASKET and runs forward into the
pod: link 0 = coupling + spring guard (rigid, RIG long), then NJ links of SL. phi = angle of a link, looking forward, above
level. a = reel value (0 stowed .. 1 trailed). The basket point sits on the straight line exit -> basket_point at a * L (a >= A1).
Rest shape = steady towed line (hose weight against cross-flow drag, tension from the basket), solved so it ends in the exit,
plus the bend from the pod axis onto that line, from BEND_IN inside the exit to BEND_OUT behind it (inside, because a hose that only
starts to bend at the exit runs through the pod's tail cone). The bend stays at the pod while the hose slides through it, so every joint has a curve on the reel value."""
import math, os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
import layout

EXIT = layout.POD['exit']; AFT, DOWN = layout.HOSE['basket_aft'], layout.HOSE['basket_down']
L = math.hypot(AFT, DOWN); LINE = math.atan2(DOWN, AFT)          # straight line 25.894 m, 10.01 deg
AX = layout.POD['axis']; PHI_POD = -math.atan2(AX[2], -AX[0])    # looking forward the pod axis goes 2.8 deg down
TUN_R, TUN_D = layout.POD['tunnel_radius'], layout.POD['tunnel_depth']
HR = layout.HOSE['hose_diameter'] / 2
NJ, SL = 45, 0.577
COUP = 0.30                          # coupling length forward of the basket point
GUARD = layout.R('hose.spring_guard_length')                     # 1.05 m
RIG = COUP + GUARD                   # first joint, from the basket point
BEND_IN, BEND_OUT = 1.1, 0.2         # m: the hose turns from the pod axis onto its line between these two places around the exit
A0, A1 = 0.03, 0.15                  # reel: basket point at the exit; basket on the straight line from here on
STOW = 1.25                          # stowed basket point, m inside the exit on the tunnel axis: rim at the front of the mouth (photo)
DIP = 0.12                           # m the string hangs lower while basket, coupling and guard pass under the pod's tail cone (the mouth is open downward)
DIP_AT = [(0, 0), (.008, 0), (.020, 1), (.055, 1), (.10, 0), (1, 0)]       # share of it over the reel value
WALL = TUN_D + 0.03                  # end wall of the tunnel (part_engines: 1.330)
HIDE = 0.60                          # a hose piece is drawn while its aft end is less than this far inside the exit; the THROAT takes over there
HIDE_LOW = 1.80                      # the same below reel A1: through the end wall (the throat is not there yet)
THROAT = WALL + 0.09                 # throat = fixed hose from the exit through the end wall on the rest curve; it only swings, so the hidden end stays in the pod
THROAT_R = 0.86 * HR                 # a little thinner: lies inside the sliding hose where both are
NPIECE = 2                           # drawn pieces per link
LIMIT = 14.5                         # deg: largest joint angle
# steady towed line at 275 KIAS (guesses: hose with fuel, basket drag; the hose weight is SOLVED to meet basket_point)
Q = 0.5 * 1.225 * (275 * 0.51444) ** 2
CDN, CF, T_BASKET, W_BASKET = 1.1, 0.02, 3500.0, 340.0


def sm(e): e = max(0.0, min(1.0, e)); return e * e * (3 - 2 * e)
def nodes_s(): return [0.0] + [RIG + SL * i for i in range(NJ + 1)]
def links(): return [RIG] + [SL] * NJ


def free_line(w, n=400, smax=RIG + SL * NJ):
    """phi(s) of the towed line, s from the basket"""
    d, h = 2 * HR, smax / n; phi, T = math.atan2(W_BASKET, T_BASKET), math.hypot(T_BASKET, W_BASKET); out = [phi]
    for _ in range(n):
        phi += h * (w * math.cos(phi) - Q * d * CDN * math.sin(phi) ** 2) / T
        T += h * (Q * d * math.pi * CF * math.cos(phi) ** 2 + w * math.sin(phi)); out.append(phi)
    return lambda s: out[min(n - 1, int(s / h))] + (out[min(n, int(s / h) + 1)] - out[min(n - 1, int(s / h))]) * (s / h - int(s / h)) if s < smax else out[-1]


def basket(a):
    """basket point, plane coordinates. a >= A1: on the straight line; a <= A0: on the tunnel axis; between: rest() finds the height"""
    if a >= A1: return (-a * L * math.cos(LINE), -a * L * math.sin(LINE))
    if a >= A0:
        d = A1 * L * (a - A0) / (A1 - A0); return (-d * math.cos(LINE), rest(a)[2])
    d = STOW * (1 - a / A0); return (d * math.cos(PHI_POD), d * math.sin(PHI_POD))


def chain(phis, a, start=None):
    """node points from link angles"""
    p = [start or basket(a)]
    for l, f in zip(links(), phis): p.append((p[-1][0] + l * math.cos(f), p[-1][1] + l * math.sin(f)))
    return p


def crossing(p):
    """(z at x = 0, arc length to it); a chain that is too short is lengthened straight on"""
    s = 0.0
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        l = math.hypot(x1 - x0, z1 - z0)
        if x1 >= 0 or (x1, z1) == p[-1]: t = -x0 / (x1 - x0); return z0 + t * (z1 - z0), s + t * l
        s += l


def rest(a, free=None):
    """(link angles, c, basket height) at reel a: phi = (1-B)(free(s) + c) + B * pod axis, B = 1 inside the pod. a >= A1: c such that
    the chain passes the exit; below: c fades out and the basket height follows"""
    free = free or model()[1]
    if a <= A0: return [PHI_POD] * (NJ + 1), 0.0, (0.0 if a == A0 else basket(a)[1])
    mid = [RIG / 2] + [RIG + SL * (i + .5) for i in range(NJ)]
    x = -a * L * math.cos(LINE) if a >= A1 else -A1 * L * (a - A0) / (A1 - A0) * math.cos(LINE)
    p0 = (x, -a * L * math.sin(LINE) if a >= A1 else 0.0)
    bi = BEND_IN * min(1.0, (a - A0) / (A1 - A0))               # grows while the basket leaves: starts along the tunnel axis
    def shape(c, S):
        B = [1 - sm((S - m + bi) / (bi + BEND_OUT)) for m in mid]
        return [(1 - b) * (free(m) + c) + b * PHI_POD for b, m in zip(B, mid)]
    def cross(c):
        S = math.hypot(*p0)
        for _ in range(12): z, S1 = crossing(chain(shape(c, S), a, p0)); S = .5 * S + .5 * S1
        return z, S
    if a < A1:
        c = rest(A1, free)[1] * (a - A0) / (A1 - A0); z, S = cross(c); return shape(c, S), c, -z
    lo, hi = -0.6, 0.6
    for _ in range(45):
        c = (lo + hi) / 2
        if cross(c)[0] < 0: lo = c
        else: hi = c
    return shape(c, cross(c)[1]), c, p0[1]


def solve_weight():
    lo, hi = 10.0, 90.0
    for _ in range(40):
        w = (lo + hi) / 2
        if rest(1.0, free_line(w))[1] > 0: lo = w      # needs a steeper line than this weight gives
        else: hi = w
    return w


_C = {}
def model():
    if not _C: _C['w'] = solve_weight(); _C['free'] = free_line(_C['w'])
    return _C['w'], _C['free']


def bends(phis):
    """tilt of link 0 and the NJ joint angles, all as 'forward end up', radians"""
    return [phis[0]] + [b - a for a, b in zip(phis, phis[1:])]


def thin(pts, tol):
    """Douglas-Peucker on [(t, v)]: fewest straight pieces within tol"""
    if len(pts) < 3: return pts
    (t0, v0), (t1, v1) = pts[0], pts[-1]
    k = max(range(1, len(pts) - 1), key=lambda i: abs(pts[i][1] - v0 - (v1 - v0) * (pts[i][0] - t0) / (t1 - t0)))
    if abs(pts[k][1] - v0 - (v1 - v0) * (pts[k][0] - t0) / (t1 - t0)) <= tol: return [pts[0], pts[-1]]
    return thin(pts[:k + 1], tol)[:-1] + thin(pts[k:], tol)


def throat(n=14):
    """[(x, z)] from the exit forward: the line every link follows inside the pod (rest shape at reel 1)"""
    f0 = model()[1](crossing(chain(rest(1.0)[0], 1.0))[1]); p = [(0.0, 0.0)]; h = THROAT / 200
    for i in range(200):
        d = (i + .5) * h; b = 1 - sm((BEND_IN - d) / (BEND_IN + BEND_OUT)); f = (1 - b) * f0 + b * PHI_POD
        p.append((p[-1][0] + h * math.cos(f), p[-1][1] + h * math.sin(f)))
    return [p[round(i * 200 / n)] for i in range(n + 1)]


def dip(a): return next(u + (v - u) * (a - p) / (q - p) for (p, u), (q, v) in zip(DIP_AT, DIP_AT[1:]) if a <= q)


def reel_table(step=0.005, tol=0.008):
    """curves on the reel value: tilt [(a, rad)], joints [[(a, rad)]] * NJ, x and height across the line [(a, m)], arc [(a, m)]"""
    n = round(1 / step); A = sorted({round(i * step, 6) for i in range(n + 1)} | {A0, A1}); R = [rest(a) for a in A]; B = [bends(r[0]) for r in R]
    P = [basket(a) if a <= A0 or a >= A1 else (-A1 * L * (a - A0) / (A1 - A0) * math.cos(LINE), r[2]) for a, r in zip(A, R)]
    c, s = math.cos(LINE), math.sin(LINE)              # line frame: along = aft and down the line, across = up from it
    al = [(a, -p[0] * c - p[1] * s) for a, p in zip(A, P)]; ac = [(a, -p[0] * s + p[1] * c - DIP * dip(a)) for a, p in zip(A, P)]
    arc = [(a, crossing(chain(r[0], a, p))[1] if p[0] < 0 else -math.hypot(*p)) for a, r, p in zip(A, R, P)]
    T = math.radians(tol)
    return dict(tilt=thin([(a, b[0]) for a, b in zip(A, B)], T), joints=[thin([(a, b[j + 1]) for a, b in zip(A, B)], T) for j in range(NJ)],
                along=thin(al, 1e-4), across=thin(ac, 1e-4), arc=arc)


if __name__ == '__main__':
    w, free = model(); print('hose weight %.1f N/m = %.2f kg/m, q %.0f Pa' % (w, w / 9.81, Q))
    for a in (1, .95, .9, .8, .5, .3, .2, .15, .149, .1, .07, .05, .031):
        ph, c, _ = rest(a, free); p = chain(ph, a); b = bends(ph)
        print('a %.3f c %+.2f deg tilt %.2f  max joint %.2f  S %.3f  at exit %.5f  end x %.2f  basket %.2f %.2f' % (a, math.degrees(c), math.degrees(b[0]), max(abs(math.degrees(v)) for v in b[1:]), crossing(p)[1], crossing(p)[0], p[-1][0], *p[0]))
    ph, _, _ = rest(1, free); p = chain(ph, 1); chord = [p[i][1] - (p[i][0] * math.tan(LINE)) for i in range(len(p))]
    print('phi', [round(math.degrees(v), 1) for v in ph]); print('offset from straight line', [round(v, 2) for v in chord])
