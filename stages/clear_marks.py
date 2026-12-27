# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Where no panel line may run: the lettering, roundels, flags, strip lights, windows and director letters of each livery (used by weather_a330.py).
Clear(lv, parts).dist(P, fn) -> distance in m to the nearest of them (<= 0 on it) and True where detail_a330.py drew its lines at MARK_Q because the paint stage had marked the texel.
hatch=True adds what a small hatch must not straddle, but a long seam may cross: door outlines, wing and keel stripes, the place of the fin picture."""
import types
import numpy as np
import surf_a330 as S, paint_a330 as P_, detail_a330 as D, paint_raaf
L = S.L
MARK_Q, FADE = .35, .12                          # detail_a330.py's line strength on marked texels; m over which a seam fades out beside a marking
WIN_Q = .02


def raaf_table():
    N = types.SimpleNamespace(C={}, SPOTS=list(P_.SPOTS), WIN=list(P_.WIN), WIN_AFT3=P_.WIN_AFT3); paint_raaf.setup(N); return N


class Clear:
    def __init__(s, lv, parts):
        import part_fuselage as F
        N = raaf_table() if lv == 'raaf' else P_; s.lv = lv; by = {p.name: p for p in parts}; trees = {n: by[n].bvh() for n in ('a330_fuselage_body', 'a330_tail_fin')}; s.flat = []       # (stencil, half width, half height, was marked)
        for n, ob, xr, z, w, h, sd in N.MARKS:
            for q in (1, -1):
                if not sd or q == sd: s.flat.append((P_.Stencil.side(trees[ob], 7.75+12.36-xr if q < 0 and n in ('rcaf', 'roundel', 'arc') else xr, z, q, w, h), w/2, h/2, True))
        (x0, x1), y0 = F.STRIPS['x'], F.STRIPS['y']; q = P_.DIR_LETTER; z = -np.sqrt(F.R0**2-y0**2); s.lids = []
        for y in (y0, -y0):
            for x in (x0-q['gap']-q['l']/2, x1+q['gap']+q['l']/2):
                s.flat.append((P_.Stencil((L.X(x), y, z), (0, y, z), (0, -1, 0)), q['w']/2, q['l']/2, False))
                for bx, by_, l, w in D.BELLY:                       # a belly hatch under a letter goes as a whole
                    if abs(bx-x) < (l+q['l'])/2 and abs(by_-abs(y)) < (w+q['w'])/2: s.lids.append((bx, by_, l/2+.05, w/2+.05))
        a = P_.FIN_PICTURE; s.art = [(P_.Stencil.side(trees['a330_tail_fin'], a['xr'], a['z'], q, 4.85, a['h']), 1.8, a['h']/2) for q in (1, -1)]      # kept free for a fin picture, 3.6 m wide
        s.win = np.array(sorted(set(P_.WIN+P_.WIN_AFT3))); s.spots = [(x, z, r, 0) for x, z, r, _ in N.SPOTS]; s.keel = (.21, 11.3, 42.9) if lv == 'raaf' else P_.KEEL[1:]
        if lv == 'raaf': s.spots += [(x, z, .13, q) for x, z, q in paint_raaf.PORTS]

    def dist(s, P, fn, hatch=False):
        d = np.full(len(P), 9.); marked = np.zeros(len(P), bool); xr = L.NOSE_X-P[:, 0]; y, z = P[:, 1], P[:, 2]; ay = np.abs(y); side = np.abs(fn[:, 1]) > .25; low = fn[:, 2] < -.5
        def put(i, e, was=False):
            d[i] = np.minimum(d[i], e)
            if was: marked[i[e <= 0]] = True
        for q, hw, hh, was in s.flat: i = q.near(P, fn, 2*hw+.6, 2*hh+.6); u, v = q.uv(P[i]); put(i, np.maximum(np.abs(u)-hw, np.abs(v)-hh), was)
        body = side & (ay > 1.2) & (ay < 3.2)
        i = np.nonzero(body & (np.abs(z-.95) < .6))[0]; j = np.clip(np.searchsorted((s.win[1:]+s.win[:-1])/2, xr[i]), 0, len(s.win)-1); put(i, P_.box(xr[i]-s.win[j], z[i]-np.interp(xr[i], *zip(*P_.WIN_Z)), *P_.WIN_HALF, .10)-P_.WIN_RING-WIN_Q, True)
        for x, zz, r, q in s.spots: i = np.nonzero(body & ((q == 0) | (y*q > 0)) & (np.hypot(xr-x, z-zz) < r+.4))[0]; put(i, np.hypot(xr[i]-x, z[i]-zz)-r-.01)
        for x, yy, hx, hy in s.lids: i = np.nonzero(low & (ay < 3) & (np.abs(xr-x) < hx+.4) & (np.abs(ay-yy) < hy+.4))[0]; put(i, np.maximum(np.abs(xr[i]-x)-hx, np.abs(ay[i]-yy)-hy))
        if s.lv == 'raaf':
            for x0, x1, a, b, r in paint_raaf.STRIPS: i = np.nonzero(body & (xr > x0-.4) & (xr < x1+.4) & (np.abs(z-(a+b)/2) < .6))[0]; put(i, np.maximum(np.abs(xr[i]-(x0+x1)/2)-(x1-x0)/2, np.abs(z[i]-(a+b)/2)-.14), True)
            F = paint_raaf.FINBAR; (cx, cz), (dx, dz) = F['c'], F['d']; i = np.nonzero(side & (ay < 1) & (np.hypot(xr-cx, z-cz) < 1.6))[0]; u = (xr[i]-cx)*dx+(z[i]-cz)*dz; v = (xr[i]-cx)*dz-(z[i]-cz)*dx; put(i, np.maximum(np.abs(u)-F['half'], np.abs(v)-.13), True)
            W = paint_raaf.WING_ROUNDEL
            for m, x, yy in ((low, W['low_x'], W['y']), (fn[:, 2] > .5, W['up_x'], W['up_y'])): i = np.nonzero(m & (np.hypot(xr-x, ay-yy) < 1.2))[0]; put(i, np.hypot(xr[i]-x, ay[i]-yy)-W['d']/2, True)
            for a, b in paint_raaf.BELLY_BARS: i = np.nonzero(low & (np.abs(xr-(a+b)/2) < 1.4) & (ay < 1))[0]; put(i, np.maximum(np.abs(xr[i]-(a+b)/2)-(b-a)/2, np.abs(ay[i]-.26)-.05))
        if hatch:
            for c in P_.DOORS: i = np.nonzero(body & ((c[6] == 0) | (y*c[6] > 0)) & (xr > c[0]-.5) & (xr < c[3]+.5))[0]; put(i, np.abs(P_.door_sdf(c, xr[i], z[i]))-.03)
            i = np.nonzero(low & (ay > 17.5) & (ay < 21.5))[0]; put(i, np.abs(np.abs(ay[i]-sum(P_.STRIPE_Y)/2)-(P_.STRIPE_Y[1]-P_.STRIPE_Y[0])/2)-P_.STRIPE[1])
            i = np.nonzero(low & (ay < 1) & (xr > s.keel[1]) & (xr < s.keel[2]))[0]; put(i, ay[i]-s.keel[0])
            for q, hw, hh in s.art: i = q.near(P, fn, 2*hw+.6, 2*hh+.6); u, v = q.uv(P[i]); put(i, np.maximum(np.abs(u)-hw, np.abs(v)-hh))
        return d, marked

    def clear(s, P, fn): d, m = s.dist(P, fn); return np.clip(1-d/FADE, 0, 1).astype(np.float32), m


def keep_hatches(panels, sizes, clears):
    """the hatches of samples() that touch no marking of any livery; sizes(rr) -> length, width"""
    g = np.linspace(-.5, .5, 13); a, b = (q.ravel() for q in np.meshgrid(g, g)); good = []
    for c, u, v, n, rr in panels:
        lx, ly = sizes(rr); P = c+np.outer(a*(lx+.04), u)+np.outer(b*(ly+.04), v); fn = np.tile(n, (len(P), 1))
        if all((k.dist(P, fn, True)[0] > .02).all() for k in clears): good.append((c, u, v, n, rr))
    return good
