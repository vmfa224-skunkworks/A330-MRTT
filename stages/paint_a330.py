# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, surface stage 2: base color of the livery rcaf_gray_330003 for the three texture sets.
blender -b DIR/a330mrtt.blend -P stages/paint_a330.py -- --out DIR [--scale 1] [--fin-picture PNG --fin-picture-flip PNG]
        [--livery rcaf_330003 | raaf_a39_002] [--all-windows]
-> DIR/base/<image>.png (clean, input of detail_a330.py), DIR/<image>.png (same, detail_a330.py overwrites it), DIR/base/mark_<set>.npy, the blend.
No bake: every color is computed per texel from its world position (meters, stations aft of the nose), so left and right are drawn, never mirrored.
--fin-picture, --fin-picture-flip = optional color pictures of your own for the left and right side of the fin (left edge = nose on the left side)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import surf_a330 as S
L = S.L
ART = os.path.join(S.HERE, 'paint_art'); D = L.DIMS

# ---- colors, sRGB, estimated from photos
C = {S.SKIN: (133, 138, 143), S.WELL: (176, 180, 176), S.DARK: (26, 27, 29), S.METAL: (202, 204, 205), S.LIGHT: (176, 179, 179), S.WHITE: (224, 225, 220), S.STEEL: (118, 112, 104), S.GLASS: (20, 24, 28), S.DUCT: (166, 170, 170), S.TIRE: (32, 32, 33)}
GAP_COL = (66, 69, 72)                                             # closed door gaps
MARK = (60, 65, 71)                                                # low-visibility markings
LINE_DOOR = (62, 67, 72); RING = (216, 218, 215); PANE = (42, 50, 63); BLACK = (44, 47, 50); PALE = (172, 175, 172); LE_LIGHT = (206, 208, 208)
# ---- cabin windows: stations from the drawing, which ones are plugs (ring only) from rcaf_330003_side_left.jpg
WIN = [7.21+.531*i for i in range(12)]+[15.75]+[16.82+.531*i for i in range(6)]+[20.51+.5317*i for i in range(20)]+[31.6]+[36.46+.531*i for i in range(16)]
WIN_AFT3 = [33.805, 34.336, 34.867, 35.398, 35.929]                  # five windows behind door 3, hidden by the wing in every 330003 photo and by the winglet in the drawing; clear in the RAAF photos.
# Not on the Canadian livery unless --all-windows is given (to paint AND detail)
PLUG = (7.21, 13.05, 15.75, 24.74, 30.08, 30.61, 31.6)
WIN_Z = ((0, .88), (35, .88), (36.4, .90), (41.8, .90), (42.85, .945), (44.43, 1.05), (60, 1.05)); WIN_HALF, WIN_RING = (.112, .158), .062
# ---- doors: outline corners x front bottom, x front top, x rear bottom, x rear top, z bottom, z top (drawing; door 3 from the photo), side 0 both, -1 right only
DOORS = [(5.21, 5.29, 6.40, 6.50, -.20, 1.76, 0), (13.86, 13.86, 15.12, 15.12, -.18, 1.74, 0), (32.28, 32.28, 33.08, 33.08, -.06, 1.82, 0), (44.99, 44.99, 46.25, 46.25, .05, 2.00, 0),
         (8.18, 8.18, 10.88, 10.88, -2.36, -.55, -1), (37.62, 37.62, 40.34, 40.34, -2.28, -.42, -1), (41.53, 41.53, 42.49, 42.49, -2.11, -1.29, -1)]
SPOTS = [(6.06, .78, .11, 0), (14.82, .88, .11, 0), (45.90, 1.08, .11, 0), (7.31, -.68, .13, 0), (6.63, -1.77, .12, 0)]      # door portholes, two white-ringed ports: x, z, outer radius, side
# ---- pods and stripes
STRIPE_Y = (18.62, 20.36); STRIPE = (.060, .130)                   # wing stripes each side of the pod: half width of the pale core, of the whole
POD_STRIPE = (.055, .165); POD_BAND = (1.32, 2.17, 3.07); BAND_W = .05
KEEL = (.05, .11, 17.0, 41.5)                                      # keel line: half width of the core, of the whole, from, to


DOOR_W = .034                                                      # width of the door outlines, m
KEEL_COL, DOOR_NO = PALE, 'no003'                                   # core of the keel line, number on the nose gear doors


class Stencil:
    """flat stencil laid on the skin: uv(P) = meters right / up as the viewer sees them. c = center, n = outward normal, r = reading direction"""
    def __init__(s, c, n, r): n = np.array(n, float); n /= np.linalg.norm(n); r = np.array(r, float); r -= n*(r@n); r /= np.linalg.norm(r); s.c, s.n, s.r, s.u = np.array(c, float), n, r, np.cross(n, r)

    @classmethod
    def side(cls, tree, xr, z, side, w, h):
        """on the side of the body or fin, side +1 left / -1 right; normal = mean skin normal under the art; reads nose to tail on the left, tail to nose on the right"""
        d = Vector((0, -side, 0)); N = Vector(); c = tree.ray_cast(Vector((L.X(xr), 9*side, z)), d)[0]
        if c is None: S.die(f'marking off the skin at x {xr} z {z}')
        for a in (-.4, 0, .4):
            for b in (-.4, 0, .4): q = tree.ray_cast(Vector((L.X(xr)+a*w, 9*side, z+b*h*.8)), d); N += (q[1] if q[1].dot(d) < 0 else -q[1]) if q[0] is not None else Vector()
        return cls(c, N, (-side, 0, 0))

    def uv(s, P): q = P-s.c; return q@s.r, q@s.u
    def near(s, P, fn, w, h): return np.nonzero((np.abs((P-s.c)@s.n) < .6) & (fn@s.n > .3) & (np.abs((P-s.c)@s.r) < w/2) & (np.abs((P-s.c)@s.u) < h/2))[0]


# name, object, station, height (apparent, side view), width, height on the skin, sides
MARKS = [('no003', 'a330_fuselage_body', 2.65, -.59, 1.10, .39, 0), ('rcaf', 'a330_fuselage_body', 8.65, -.945, 1.80, .50, 0), ('roundel', 'a330_fuselage_body', 10.25, -.93, 1.18, 1.18, 0), ('arc', 'a330_fuselage_body', 11.66, -.945, 1.40, .50, 0),
         ('canada', 'a330_fuselage_body', 23.86, 1.72, 4.87, 1.10, 0), ('crest', 'a330_fuselage_body', 7.32, 1.32, .29, .42, 0), ('flag', 'a330_tail_fin', 53.25, 6.90, 1.70, .82, 0), ('serial', 'a330_tail_fin', 53.20, 6.30, 1.21, .23, 0)]

FIN_PICTURE = dict(xr=51.69, z=4.24, h=2.08)                          # center and height of the fin picture, m: the largest that fits the fixed fin, 0.12 m inside its visible outline, hinge line and light leading edge


def masks():
    out = {}
    for f in os.listdir(ART):
        if f.endswith('.png'): out[f[:-4]] = S.load_png(os.path.join(ART, f))[..., 0]
    return out


def sample(a, u, v, w, h, px):
    """mask a laid on w x h meters, box-filtered to the texel size px, bilinear, 0 outside"""
    k = max(1, int(a.shape[1]/w*px/1.1)); H, W = a.shape[0]//k*k, a.shape[1]//k*k; a = a[:H, :W].reshape(H//k, k, W//k, k).mean((1, 3)); H, W = a.shape; a = np.pad(a, 1)
    x, y = np.clip((u/w+.5)*W+.5, 0, W+.999), np.clip((v/h+.5)*H+.5, 0, H+.999); i, j = x.astype(int), y.astype(int); fx, fy = x-i, y-j
    return (a[j, i]*(1-fx)+a[j, i+1]*fx)*(1-fy)+(a[j+1, i]*(1-fx)+a[j+1, i+1]*fx)*fy


def fin_picture(c, P, fn, px, mark, art, tree):
    """the fin picture in full color on both sides of the fin: upright, not stretched, each side with its own file"""
    for s, a in art.items():
        h = FIN_PICTURE['h']; w = h*a.shape[1]/a.shape[0]; q = Stencil.side(tree, FIN_PICTURE['xr'], FIN_PICTURE['z'], s, w, h); i = q.near(P, fn, w, h); u, v = q.uv(P[i]); t = np.median(px[i]); al = sample(a[..., 3], u, v, w, h, t)
        for j in range(3): c[i, j] = c[i, j]*(1-al)+sample(a[..., j]*a[..., 3], u, v, w, h, t)
        mark[i] |= al > .3
        S.say('fin picture', 'left' if s > 0 else 'right', 'x %.2f z %.2f to %.2f, %.2f x %.2f m, texels/m %.0f, %.1f %% of the picture is on the fin' % (FIN_PICTURE['xr'], q.c[2]-h/2, q.c[2]+h/2, w, h, 1/t, 100*(al*px[i]**2*(fn[i]@q.n)).sum()/(a[..., 3].mean()*w*h)))


def box(dx, dz, hx, hz, r): a, b = np.abs(dx)-hx+r, np.abs(dz)-hz+r; return np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)-r
def soft(d, px): return np.clip(d/px+.5, 0, 1)
def stroke(d, w, px): return np.clip((np.maximum(w, px)/2-np.abs(d))/px+.5, 0, 1)*np.minimum(1, w/px)
def mix(c, col, a): a = np.broadcast_to(a, len(c))[:, None]; return c*(1-a)+np.array(col, float)/255*a


def win_near(xr):
    """index of and distance to the nearest cabin window station"""
    W = np.array(WIN); j = np.clip(np.searchsorted((W[1:]+W[:-1])/2, xr), 0, len(W)-1); return j, np.abs(xr-W[j])


def windows(M):
    if '--all-windows' in S.args(): M.WIN = sorted(set(M.WIN+M.WIN_AFT3))


def door_sdf(d, xr, z):
    xb0, xt0, xb1, xt1, z0, z1, _ = d; t = np.clip((z-z0)/(z1-z0), 0, 1); m0, m1 = xb0+(xt0-xb0)*t, xb1+(xt1-xb1)*t; return box(xr-(m0+m1)/2, z-(z0+z1)/2, (xb1-xb0)/2, (z1-z0)/2, .11)


def paint_body(c, P, fn, k, px, mark):
    x, y, z = P.T; xr = L.NOSE_X-x; side = np.sign(y); on = (k == S.SKIN) & (np.abs(fn[:, 1]) > .25)
    for d in DOORS:
        i = np.nonzero(on & (xr > d[0]-.3) & (xr < d[3]+.3) & (z > d[4]-.3) & (z < d[5]+.3) & ((d[6] == 0) | (side == d[6])))[0]; e = door_sdf(d, xr[i], z[i]); a = stroke(e, DOOR_W, px[i]); c[i] = mix(c[i], LINE_DOOR, a*.95); mark[i] |= e < .06
    i = np.nonzero(on & (np.abs(z-.95) < .4) & (xr > 6.9) & (xr < 44.9))[0]; W = np.array(WIN); j = win_near(xr[i])[0]; zc = np.interp(xr[i], *zip(*WIN_Z)); e = box(xr[i]-W[j], z[i]-zc, *WIN_HALF, .10)
    plug = np.isin(j, [int(np.abs(W-q).argmin()) for q in PLUG]); c[i] = mix(c[i], RING, soft(WIN_RING-e, px[i])); a = soft(-e, px[i]); c[i] = np.where(plug[:, None], mix(c[i], C[S.SKIN], a), mix(c[i], PANE, a)); mark[i] |= e < WIN_RING+.02
    for xc, zc, r, _ in SPOTS: i = np.nonzero(on & (np.hypot(xr-xc, z-zc) < .4))[0]; e = np.hypot(xr[i]-xc, z[i]-zc); c[i] = mix(mix(c[i], RING, soft(r-e, px[i])), PANE, soft(r*.52-e, px[i]))
    return keel(c, P, fn, k, px, mark)


def keel(c, P, fn, k, px, mark):
    xr = L.NOSE_X-P[:, 0]; ay = np.abs(P[:, 1]); a, b, x0, x1 = KEEL; on = (k == S.SKIN) & (fn[:, 2] < -.6) & (xr > x0) & (xr < x1); e = on*soft(b-ay, px); c = mix(c, BLACK, e*.75); c = mix(c, KEEL_COL, on*soft(a-ay, px)); mark |= (e > .3); return c


ORANGE, YELLOW, GREEN, TUBE_WHITE = (224, 78, 36), (236, 214, 34), (18, 150, 62), (212, 214, 212)      # inner boom tube (boom_lowered_rear_primer.jpg)


def paint_tube(c, P, k, px):
    """range bands on the two sides of the inner tube at part_fuselage.TUBE_BANDS: white strips stay along the black guide rails; chevron points face the nozzle, those of the forward green band the boom"""
    import part_fuselage as F
    d = S.tube_d(P); y = P[:, 1]; q = S.boom_st(P)[1]-F.TUBE_T; h = np.abs(np.arctan2(q, np.abs(y)))*.105; paint = k == S.WHITE; c = np.where(paint[:, None], np.array(TUBE_WHITE)/255, c); side = paint*soft(.088-h, px)      # h = height round the tube, m
    B = dict(orange=(ORANGE, None), yellow=(YELLOW, None), yellow_fwd=(YELLOW, None), green=(GREEN, None), orange_chevrons=(YELLOW, ORANGE), green_chevrons_aft=(GREEN, YELLOW), green_chevrons_fwd=(GREEN, YELLOW))
    for n, a, b in F.TUBE_BANDS:
        if n not in B: continue
        lo, hi = B[n]; on = side*soft(np.minimum(d-a, b-d), px); c = mix(c, lo, on)
        if hi: pt = (b-a)/3.0; u = ((b-d) if n.endswith('fwd') else (d-a))-.75*h; v = u/pt; f = np.abs(v-np.floor(v)-.25)*pt; f = np.minimum(f, pt-f); c = mix(c, hi, on*(u > -px)*soft(pt*.25-f, px))
    c = np.where((k == S.METAL)[:, None], np.array((158, 155, 149))/255, c)
    return mix(c, (24, 25, 26), (np.abs(y) < .037)*(np.abs(q) > .1005)*(d > 1.45))      # guide rails


def paint_fin(c, name, P, fn, k, px):
    xr = L.NOSE_X-P[:, 0]; y, z = P[:, 1], P[:, 2]
    if name == 'a330_tail_fin':
        F = D['fin']; x0, x1 = F['root_le_x']['v'], F['tip_le_x']['v']; le = x0+(x1-x0)*(z-2.82)/8.8; c = mix(c, LE_LIGHT, soft(.17-(xr-le), px)*(z > 4.75))
    elif 'stab' in name: (y0, x0), (y1, x1) = L.R('tailplane.le_line'); le = x0+(x1-x0)*(np.abs(y)-y0)/(y1-y0); c = mix(c, LE_LIGHT, soft(.13-(xr-le), px)*(np.abs(y) < 9.0)*(np.abs(y) > 1.6))
    elif 'sealplate' in name: c = seal_paint(c, xr)
    return c


def seal_paint(c, xr): return mix(c, (150, 148, 140), .75)*(1-.15*np.clip(np.cos(xr*2*np.pi/.13)*1.6-.6, 0, 1)[:, None])      # ribbed light plate round the tailplane root


def wing_f(P):
    """chord fraction and chord of each point, from the wing's own edge table"""
    import part_wing as W
    ys = np.linspace(2.3, 28.8, 120); e = np.array([W.chord_at(v) for v in ys]); ay = np.abs(P[:, 1]); le, te = np.interp(ay, ys, e[:, 0]), np.interp(ay, ys, e[:, 1]); return (le-P[:, 0])/(le-te), le-te


def slat_metal(P, fn, f, ch, px):
    """bare metal leading edge of the slats (not at the engine pylon and the root)"""
    ay = np.abs(P[:, 1]); J = L.R('wing.control_spans')['slat_joints']; on = ((ay > J[0]+.35) & (ay < J[1]) | (ay > J[2]) & (ay < J[-1])); w = np.where(fn[:, 2] > 0, .062, .026)*np.interp(ay, (3, 10, 28), (1., 1., 1.5)); return on*soft((w-f)*ch, px)


def paint_wing(c, name, P, fn, k, px, mark):
    ay = np.abs(P[:, 1]); f, ch = wing_f(P); low = fn[:, 2] < -.15
    if 'panel' in name: c = mix(c, C[S.METAL], slat_metal(P, fn, f, ch, px))
    on = low & (f > .125) & (ay > 17.92)
    for y0 in STRIPE_Y: e = on*soft(STRIPE[1]-np.abs(ay-y0), px); c = mix(c, BLACK, .85*e); c = mix(c, PALE, on*soft(STRIPE[0]-np.abs(ay-y0), px)); mark |= e > .3
    return c


def cowl_coords(P):
    """aft of the scarfed lip, radius from the axis"""
    E = L.ENGINE; z = P[:, 2]-E['axis_z']; return L.NOSE_X-P[:, 0]-E['lip_x']-.20*np.clip((1.55-z)/3.2, 0, 1), np.hypot(np.abs(P[:, 1])-E['y'], z)


# spinner spiral of the Trent 700, as in engine_trent700_intake.jpg (yellow-white, one turn, blunt outer end low, seen from the front the line runs clockwise inward). Left engine as the photo; the right one is its mirror image like its blades.
# from radius, to radius (m), turns, width at the inner and outer end (m). Wide and light, so that one sees the fan turn
SPIRAL, SPIRAL_COL = (.030, .335, 1.0, .050, .090), (236, 230, 204)
def spiral(y, z, r, px):
    """share of paint, 0..1; y outboard, z up from the engine axis"""
    r0, r1, n, w0, w1 = SPIRAL; t = np.clip((r-r0)/(r1-r0), 0, 1); q = (np.arctan2(z, y)/(2*np.pi)+.25-n*t) % 1; q = np.minimum(q, 1-q)*2*np.pi*r; g = 2*np.pi*r*n/(r1-r0)
    return soft((w0+(w1-w0)*t)/2-q/np.hypot(1, g), px)*soft(r-r0, px)*soft(r1-r, px)      # q = distance along the circle; / hypot = square to the slanted line


def paint_engine(c, name, P, fn, k, px):
    a, r = cowl_coords(P); y = np.abs(P[:, 1])-L.ENGINE['y']; z = P[:, 2]-L.ENGINE['axis_z']; sg = np.sign(P[:, 1]); xr = L.NOSE_X-P[:, 0]
    if '_cowl' in name:
        inn = (fn[:, 1]*sg*y+fn[:, 2]*z) < 0; sk = k == S.SKIN
        c = np.where((sk & inn & (xr < 21))[:, None], np.array(C[S.DUCT])/255, c); c = mix(c, C[S.METAL], sk*soft(np.where(inn, .30, .34)-a, px)); c = mix(c, (168, 169, 168), sk*soft(xr-24.86, px)*(xr > 24.5))
    elif 'core' in name:
        front = xr < 20.6
        if front.any():
            c = np.where((front & (r > .40))[:, None], np.array((62, 64, 67))/255, c); sp = front & (r < .37) & (fn[:, 0] > .1)
            c = mix(c, SPIRAL_COL, sp*spiral(y, z, r, px))
    elif 'pylon' in name:                                          # aft end over the nozzle: bare heat-stained metal
        c = mix(c, (138, 132, 123), .9*np.clip((np.minimum(1.35+.25*(xr-21.8), 1.85)-z)/.03, 0, 1)*np.clip((xr-21.8)/.05, 0, 1)*np.clip((25.98-xr)/.05, 0, 1))
    return c


_ax = np.array(L.POD['tail'])-np.array(L.POD['nose']); _ax /= np.linalg.norm(_ax)
def pod_s(P): Q = np.column_stack((P[:, 0], np.abs(P[:, 1]), P[:, 2]))-np.array(L.POD['nose']); s = Q@_ax; R = Q-s[:, None]*_ax; return s, R


# propeller tips: the real unit has a narrow orange-yellow end on BOTH blades (voyager_nose_gear_pod.jpg). OURS, not real: on one blade (the upper one as built) the band is 105 mm long, so that one sees it turn.
TIP, TIP_COL = (.195, .275), (240, 188, 52)                        # from this radius out: marked blade, plain blade


def paint_pod(c, name, P, fn, k, px, mark):
    s, R = pod_s(P); r = np.linalg.norm(R, axis=1); low = R[:, 2] < 0; ay = np.abs(R[:, 1])
    if name.endswith('_body'):
        for q in POD_BAND: c = mix(c, (92, 96, 99), stroke(s-q, BAND_W, px)*np.clip((.10-R[:, 2])/.03, 0, 1)*.8)
        on = low & (s > .70) & (s < 4.60) & (r > .2); e = on*soft(POD_STRIPE[1]*np.clip(r/.40, .45, 1)-ay, px); c = mix(c, BLACK, .88*e); c = mix(c, PALE, on*soft(POD_STRIPE[0]*np.clip(r/.40, .45, 1)-ay, px)); mark |= e > .3
        c = mix(c, C[S.WHITE], soft(s-5.985, px))
    elif 'turbine' in name:
        c = np.where((r > .11)[:, None], np.array((58, 60, 62))/255, c); c = mix(c, TIP_COL, soft(r-np.where(R[:, 2] > 0, *TIP), px))
    return c


def door_text(c, name, P, fn, outer, A, px):
    """003 and NO TOW on the two small nose doors that hang open: up = the hinge side"""
    s = 1 if name.endswith('L') else -1; y = np.abs(P[outer][:, 1]); st = Stencil((L.X(6.78), s*(y.max()+y.min())/2, P[outer][:, 2].mean()), (0, 0, -1), (-s, 0, 0))
    for n, dv, w, h in ((DOOR_NO, .10, .62, .25), ('notow', -.18, .52, .11)):
        q = Stencil(st.c+st.u*dv, st.n, st.r); i = q.near(P, fn, w, h); i = i[outer[i]]; u, v = q.uv(P[i]); c[i] = mix(c[i], MARK, .95*sample(A[n], u, v, w, h, np.median(px[i])))
    return c


DIR_LETTER = dict(w=.34, l=.70, gap=.15)                            # pilot director letters: width, length along the body, clear of the housing's end, m

def director_letters(c, P, fn, k, px, mk, A):
    """U .. D at the ends of the left director strip, A .. F of the right, on the belly skin just beyond each housing (no lens near). Front = U and A, rear = D and F:
    the ends the boom type's lamps mean. Tops point aft: upright for a receiver behind and below.
    Letters on a real A330 MRTT are NOT confirmed by any photograph here."""
    import part_fuselage as F
    (x0, x1), y0 = F.STRIPS['x'], F.STRIPS['y']; w, l, gap = DIR_LETTER['w'], DIR_LETTER['l'], DIR_LETTER['gap']; z = -math.sqrt(F.R0**2-y0**2); low = fn*((k == S.SKIN) & (fn[:, 2] < -.6))[:, None]
    for s, ends in ((1, 'UD'), (-1, 'AF')):
        for x, ch in ((x0-gap-l/2, ends[0]), (x1+gap+l/2, ends[1])):
            q = Stencil((L.X(x), s*y0, z), (0, s*y0, z), (0, -1, 0)); i = q.near(P, low, w, l)
            if not len(i): continue
            u, v = q.uv(P[i]); e = sample(A['pdl'+ch], u, v, w, l, np.median(px[i])); c[i] = mix(c[i], BLACK, e*.95); mk[i] |= e > .05
    return c


def main():
    lv = S.livery(); X = None
    windows(sys.modules[__name__])
    if lv == 'raaf': import paint_raaf as X; X.setup(sys.modules[__name__])
    COL = getattr(X, 'COLOR', {})
    tag = '' if lv == 'rcaf' else lv+'_'
    out = S.opt('--out'); os.makedirs(os.path.join(out, 'base'), exist_ok=True); S.frame(100); parts = [S.Part(o) for o in S.visual()]; S.materials(parts); cls = S.classify(parts); A = masks(); S.say('classified')
    ta = {s: S.opt(k) for s, k in ((1, '--fin-picture'), (-1, '--fin-picture-flip'))}
    if any(ta.values()):
        for f in ta.values():
            if not f or not os.path.exists(f): S.die(f'fin picture: give both --fin-picture and --fin-picture-flip, existing files (got {f})')
        ta = {s: S.load_png(os.path.abspath(f)) for s, f in ta.items()}
    else: ta = None
    st = {}; by = {p.name: p for p in parts}; trees = {n: by[n].bvh() for n in {m[1] for m in MARKS}|{'a330_tail_fin'}}
    for n, ob, xr, z, w, h, sd in MARKS:
        for s in (1, -1):
            if sd and s != sd: continue
            x = xr
            if s < 0 and n in ('rcaf', 'roundel', 'arc'): x = 7.75+12.36-xr      # right side reads tail to nose: RCAF aft, ARC ahead, over the same stations
            st.setdefault(ob, []).append((n, w, h, Stencil.side(trees[ob], x, z, s, w, h), s))
    for key, cfg in S.SETS.items():
        size = round(cfg['size']*S.scale()); mine = [p for p in parts if S.set_of(p.name) == key]; R = S.Raster(mine, size); col = np.zeros((len(R.pix), 3), np.float32); marks = np.zeros(len(R.pix), bool); S.say(key, 'raster', len(R.pix))
        for p, m, t, w in R.slices():
            P = R.pos(p, t, w); f = p.tf[t]; k = cls[p.name]['kind'][f]; fn = p.tn[t]; a, b, *_ = p.singular(p.uv()); px = 1/(np.sqrt(a*b)*size)[t]; c = np.array([C[i] for i in range(10)], float)[k]/255; mk = np.zeros(len(P), bool); n = p.name; c[S.in_gap(cls[n], p, t, w, k)] = np.array(GAP_COL)/255
            if n == 'a330_fuselage_body': c = director_letters(paint_body(c, P, fn, k, px, mk), P, fn, k, px, mk, A)
            elif n == 'a330_fuselage_boomtube': c = paint_tube(c, P, k, px)
            elif n.startswith('a330_tail'): c = paint_fin(c, n, P, fn, k, px)
            elif n.startswith('a330_wing'): c = paint_wing(c, n, P, fn, k, px, mk)
            elif n.startswith('a330_engine'): c = paint_engine(c, n, P, fn, k, px)
            elif n.startswith('a330_pod'): c = paint_pod(c, n, P, fn, k, px, mk)
            elif S.is_door(n) and 'M' in n: c = keel(c, P, fn, np.where(cls[n]['outer'][f], S.SKIN, S.WELL), px, mk)
            elif 'doorNA' in n: c = door_text(c, n, P, fn, cls[n]['outer'][f], A, px)
            if X: c = X.extra(c, n, P, fn, k, px, mk, A)
            for art, wd, ht, q, s in st.get(n, ()):
                if s < 0 and art+'_r' in A: art += '_r'
                i = q.near(P, fn, wd, ht); u, v = q.uv(P[i]); s0 = sample(A[art], u, v, wd, ht, np.median(px[i])); c[i] = mix(c[i], COL.get(art, MARK), s0*dict(canada=.66, crest=.75, flag=.82, serial=.75, **(X.ALPHA if X else {})).get(art, .95)); mk[i] = True
                S.say('mark', art, 'left' if s > 0 else 'right', 'x %.2f y %.2f z %.2f' % (L.NOSE_X-q.c[0], q.c[1], q.c[2]), 'texels/m %.0f' % (1/np.median(px[i])), 'covers %.0f %% of its plane' % (100*(px[i]**2*(fn[i]@q.n)).sum()/(wd*ht)))
            if ta and n == 'a330_tail_fin': fin_picture(c, P, fn, px, mk, ta, trees[n])
            col[m] = c; marks[m] = mk
        np.save(os.path.join(out, 'base', f'mark_{tag}{key}.npy'), marks); src = S.grow(R.own, size, 16); inv = np.zeros(size*size, np.int32); inv[R.pix] = np.arange(len(R.pix)); bg = np.array(C[S.SKIN], np.float32)/255
        img = np.where((src >= 0)[:, None], col[inv[src]], bg); im = S.save_png(os.path.join(out, 'base', cfg['img']+'.png'), cfg['img'], img, size); im.filepath_raw = os.path.join(out, cfg['img']+'.png'); im.save(); S.base_node(key).image = im; S.say(key, 'painted')
    if not X: S.save_blend(out)
    S.say('PAINT done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('paint_a330 failed')
