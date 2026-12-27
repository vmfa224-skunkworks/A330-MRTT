# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Livery raaf_a39_002 for paint_a330.py / detail_a330.py: RAAF KC-30A A39-002, light gray, low-visibility markings. setup() replaces the Canadian constants,
extra() adds what the Canadian aircraft does not have. Numbers: ref/dims.json `markings_raaf_a39_002` (from kc30_side_boom_deployed.jpg)."""
import numpy as np
import surf_a330 as S
L = S.L; Q = None
ALPHA = dict(raaf_title=.66, raaf_emblem=.80, raaf_serial=.70, raaf_flag=.62); ALPHA['raaf_emblem_r'] = ALPHA['raaf_emblem']
GRAY = (154, 158, 157); MARK = (103, 111, 114); BAND = (112, 119, 121); DARK_BAR, YELLOW, FRAME = (62, 65, 66), (204, 164, 88), (34, 35, 36); SILL = (146, 142, 132); AMBER = (226, 146, 28); CREAM = (198, 193, 177)
PLUG_L, PLUG_R = (7.21, 31.6, 43.894, 44.425), (7.21, 7.741, 8.272, 31.6, 43.894, 44.425)       # window plugs, left / right side
# formation strips on the body: from, to, height of the dark row, height of the yellow row, rise per meter
STRIPS = [(7.55, 8.48, .30, .16, 0), (8.64, 9.57, .30, .16, 0), (9.71, 10.65, .28, .14, 0), (41.25, 42.13, .33, .19, .022), (42.19, 43.08, .35, .21, .022), (43.12, 44.02, .37, .23, .022)]
FINBAR = dict(c=(54.78, 7.17), d=(.527, .850), half=.945, rows=((-.060, DARK_BAR), (.060, YELLOW)), w=.085)     # c = center (station, z), d = direction up the fin; rows: distance aft
WINGLET_BAR = ((2.76, YELLOW), (2.60, DARK_BAR)); WINGLET_X = (37.62, 38.07)
WING_ROUNDEL = dict(y=25.3, low_x=35.0, up_y=25.0, up_x=35.1, d=1.0); LINE = (26.2, .13, .50)      # short dark line outboard of the lower roundel: y, chord fraction from, to
KEEL_GAP = ((14.5, 15.0), (36.35, 37.35)); BELLY_BARS = ((7.70, 8.65), (8.80, 10.25)); PORTS = ((7.24, -.65, 1), (7.40, -.64, -1), (7.40, -.99, -1))


def setup(P):
    """P = the module paint_a330"""
    global Q
    Q = P; P.C[S.SKIN] = GRAY; P.C[S.WHITE] = (218, 219, 214); P.MARK = MARK; P.LINE_DOOR = BAND; P.RING = (174, 177, 174); P.WIN_RING = .040; P.PANE = (34, 40, 50); P.PLUG = PLUG_L; P.WIN = sorted(set(P.WIN+P.WIN_AFT3)); P.BLACK = (34, 35, 36); P.PALE = CREAM; P.LE_LIGHT = (164, 168, 167)
    P.KEEL = (.10, .21, 11.3, 42.9); P.KEEL_COL = AMBER; P.DOOR_NO = 'raaf_no002'; P.SPOTS = P.SPOTS[:3]; P.STRIPE = (.055, .125)
    # name, object, station, height, width, height on the skin, side (0 both, 1 left only)
    P.MARKS = [('raaf_roundel', 'a330_fuselage_body', 9.88, -1.30, 1.45, 1.45, 0), ('raaf_title', 'a330_fuselage_body', 23.82, 1.62, 8.84, .45, 0), ('raaf_flag', 'a330_fuselage_body', 7.03, 1.54, .64, .34, 1),
               ('raaf_emblem', 'a330_tail_fin', 53.59, 7.65, 1.81, 1.94, 0), ('raaf_serial', 'a330_tail_fin', 49.19, 3.58, 1.04, .19, 0)]      # serial: at its real height, 2.0 m ahead of the photo's place (51.21), which leaves room for a fin picture


def bar(c, u, v, hu, hv, col, px, split=True):
    """one strip light: colored field in a dark frame, u along it; split = two halves"""
    c = Q.mix(c, FRAME, Q.soft(-Q.box(u, v, hu, hv, .008), px)); f = Q.soft(-Q.box(np.abs(u)-hu/2 if split else u, v, hu/2-.012 if split else hu-.012, hv-.014, .004), px); return Q.mix(c, col, f)


def extra(c, n, P, fn, k, px, mk, A):
    xr = L.NOSE_X-P[:, 0]; y, z = P[:, 1], P[:, 2]; ay = np.abs(y); s = np.sign(y); skin = k == S.SKIN
    if n == 'a330_fuselage_body':
        sd = skin & (np.abs(fn[:, 1]) > .25)
        for x0 in set(PLUG_R)-set(PLUG_L): i = np.nonzero(sd & (s < 0) & (np.abs(xr-x0) < .25) & (np.abs(z-.88) < .4))[0]; e = Q.box(xr[i]-x0, z[i]-.88, *Q.WIN_HALF, .10); c[i] = Q.mix(c[i], GRAY, Q.soft(-e, px[i]))
        for x0, x1, a, b, r in STRIPS:
            i = np.nonzero(sd & (xr > x0-.1) & (xr < x1+.1) & (np.abs(z-.2) < .4))[0]
            for zz, col in ((a, DARK_BAR), (b, YELLOW)): c[i] = bar(c[i], xr[i]-(x0+x1)/2, z[i]-zz-r*(xr[i]-(x0+x1)/2), (x1-x0)/2, .042, col, px[i])
            mk[i] |= (np.abs(z[i]-(a+b)/2) < .14)
        for d in Q.DOORS[:2]+Q.DOORS[3:4]: i = np.nonzero(sd & (np.abs(xr-(d[0]+d[2])/2) < .9) & (np.abs(z-d[4]+.05) < .2))[0]; c[i] = Q.mix(c[i], SILL, Q.soft(-Q.box(xr[i]-(d[0]+d[2])/2, z[i]-d[4]+.065, (d[2]-d[0])/2+.07, .038, .02), px[i])); mk[i] |= z[i] < d[4]
        for a, b, hx, hz in ((45.93, -.27, .24, .022), (46.15, -.45, .022, .20)): c = Q.mix(c, BAND, sd*Q.soft(-Q.box(xr-a, z-b, hx, hz, .004), px))      # corner mark below door 4
        for a, b, q in PORTS: i = np.nonzero(sd & (s == q) & (np.hypot(xr-a, z-b) < .3))[0]; e = np.hypot(xr[i]-a, z[i]-b); c[i] = Q.mix(Q.mix(Q.mix(c[i], MARK, Q.soft(.13-e, px[i])), GRAY, Q.soft(.085-e, px[i])), FRAME, Q.soft(.035-e, px[i]))
        low = skin & (fn[:, 2] < -.6)
        for a, b in KEEL_GAP: c = Q.mix(c, GRAY, low*(ay < .3)*Q.soft(np.minimum(xr-a, b-xr), px))
        for a, b in BELLY_BARS: c = Q.mix(c, FRAME, low*Q.soft(-Q.box(xr-(a+b)/2, ay-.26, (b-a)/2, .045, .01), px))
    elif n == 'a330_tail_fin':
        (cx, cz), (dx, dz), H = FINBAR['c'], FINBAR['d'], FINBAR['half']; u = (xr-cx)*dx+(z-cz)*dz; v = (xr-cx)*dz-(z-cz)*dx
        for q, col in FINBAR['rows']:
            for h in (-1, 1): c = bar(c, u-h*H/2, v-q-.012*h, H/2-.008, FINBAR['w']/2, col, px)
        mk |= (np.abs(u) < H) & (np.abs(v) < .13)
    elif 'antennas' in n: w = (k == S.WHITE) & ((xr < 34) | (z < 0)); c[w] = np.array((112, 118, 121))/255      # only the two aft crown blades are white
    elif n.startswith('a330_wing_panel'):
        f, ch = Q.wing_f(P); out = (fn[:, 1]*s > .25) & (ay > 28.88) & (fn[:, 2] < .5)
        for zz, col in WINGLET_BAR: i = np.nonzero(out & (np.abs(z-zz) < .15))[0]; c[i] = bar(c[i], xr[i]-sum(WINGLET_X)/2, z[i]-zz, (WINGLET_X[1]-WINGLET_X[0])/2, .040, col, px[i], False)
        yl, a, b = LINE; c = Q.mix(c, MARK, .85*(fn[:, 2] < -.3)*Q.soft(.02-np.abs(ay-yl), px)*(f > a)*(f < b)); W = WING_ROUNDEL; r = W['d']
        for low, x, yy in ((True, W['low_x'], W['y']), (False, W['up_x'], W['up_y'])):                                     # kangaroo upright toward the tip, facing forward
            i = np.nonzero(((fn[:, 2] < -.5) if low else (fn[:, 2] > .5)) & (np.abs(xr-x) < r) & (np.abs(ay-yy) < r))[0]
            if len(i): u, v = xr[i]-x, ay[i]-yy; left = (n[-1] == 'L') == low; a = A['raaf_roundel' if left else 'raaf_roundel_r']; al = Q.sample(a, u if left else -u, v, r, r, np.median(px[i])); c[i] = Q.mix(c[i], MARK, .92*al); mk[i] |= np.hypot(u, v) < r/2
    elif n.startswith('a330_engine') and '_cowl' in n:                    # the three cowl sections differ a little in tone
        a, _ = Q.cowl_coords(P); q = skin & (a > .34) & (xr < 24.8); c = np.where((q & (a > 1.25) & (a < 3.07))[:, None], c*.955, np.where((q & (a > 3.07))[:, None], c*1.02, c))
    return c
