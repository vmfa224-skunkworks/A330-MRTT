# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, surface stage 4 (optional): wear on top of the finished textures. Grime, soot, streaks, more panel and rivet lines, touched-up patches. NO fading or bleaching.
blender -b a330_final.blend --python-exit-code 1 -P stages/weather_a330.py -- --src DIR --out DIR --strength 0,0.3,0.6,1.0 [--sub soot=1,streaks=1,grime=1,lines=1,patches=1,dirt=1] [--base-rough 0.42] [--colors-only | --rough-only] [--base-tone 1 --gray DIR]
--src  = folder with the twelve finished pictures of ONE build (two liveries x three sets, plus the six shared maps). Read only.
--out  = folder for the weathered pictures. --strength takes a comma list: then OUT/s000, OUT/s030, ... from one run.
The blend must carry the UV layout of the pictures (the export's own a330_final.blend). Nothing is saved but pictures; layout, model and blend are not changed.
--colors-only = only the base colors (the maps of an earlier run stay).
--base-rough  = roughness of the plain paint; higher is more matte. Default 0.42, what detail_a330.py baked: then nothing is shifted. Another value shifts all painted skin,
markings too, by (value - 0.42), with the wear differences kept on top. Glass, painted windows, bare metal, tires, wells, dark insides, fans and propellers stay.
Only the G (roughness) channel of the three *_roughmet pictures changes (R = AO, B = metallic).
--base-tone   = factor on the sRGB value of the plain gray skin paint, under the wear (0.85 = darker). Default 1: nothing changes. Markings, white, black, stripes, flags,
roundels, fin picture, bare metal, glass, lenses, insides and lettering keep their colors. A comma list writes OUT/t100, OUT/t085, ... from one run (with one strength).
--gray        = needed for a tone other than 1: DIR/{full,black} with the clean base colors of stages/gray_a330.py, both liveries.
--rough-only  = only the three *_roughmet pictures, the same as a full run writes them; copy the other nine from a set of the same strength.
Strength 0 copies the input files byte for byte; 1 is heavy. Every effect is placed per texel in model space (x = nose to tail), so streaks follow the airflow
whatever the UV islands do, and left and right are drawn from their own random numbers. No line runs across a marking or a window (clear_marks.py): added hatches that
would touch one are left out, long seams (those of detail_a330.py too) fade out beside it."""
import sys, os, shutil, types
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import surf_a330 as S, paint_a330 as P_, detail_a330 as D, paint_raaf, clear_marks as K
from paint_a330 import stroke, soft, box
from detail_a330 import noise, dots
L = S.L

SUB = dict(soot=1., streaks=1., grime=1., lines=1., patches=1., dirt=1.)
SOOT_C = np.array((30, 28, 27), np.float32)/255
OIL_C = np.array((58, 44, 31), np.float32)/255
DIRT_C = np.array((64, 56, 45), np.float32)/255
# how much dirt each kind of surface takes
TAKE = {S.SKIN: 1., S.WELL: 1.15, S.METAL: .35, S.LIGHT: .8, S.WHITE: .7, S.STEEL: .5, S.DUCT: .6, S.DARK: 0., S.GLASS: 0., S.TIRE: 0.}
RNG_SEED = 3303
BASE_ROUGH = D.SURF[S.SKIN][0]                   # what the input RoughMet maps carry on plain paint
LIV = ('rcaf', 'raaf')


def ramp(v, a, b): return np.clip((v-a)/(b-a), 0, 1)


def hinge(ay):
    """station of the flap / aileron hinge line at this |y|"""
    c = L.R('wing.control_chords'); q = np.array(c['flap_hinge_line']+c['aileron_hinge_line']); return np.interp(ay, q[:, 0], q[:, 1])


# ------------------------------------------------------------------ streak sources
def streak_list():
    """[(group, x0, lateral, length, half width, strength, kind)] x0 = station where it starts, lateral = y (flat surfaces) or z (sides), kind 'soot' | 'oil' | 'dirt'.
    Left and right are drawn separately: same places of origin on the aircraft, other random lengths, widths and offsets."""
    r = np.random.default_rng(RNG_SEED); out = []
    def add(g, x0, lat, ln, w, a, kind='dirt'): out.append((g, float(x0), float(lat), float(ln), float(w), float(a), kind))
    def bunch(g, n, x, lat, ln, w, a, kind='dirt'):
        for _ in range(n): add(g, r.uniform(*x), r.uniform(min(lat), max(lat)), r.uniform(*ln)*r.uniform(.6, 1.3), r.uniform(*w), r.uniform(*a), kind)
    for s in (1, -1):
        side = 'L' if s > 0 else 'R'
        # flap tracks: from the forward part of the four canoe fairings, back over them
        for f in L.R('wing.flap_fairings'):
            y, x0 = f['y'], f['x'][0]+1.2
            bunch('wing_low', 7, (x0, x0+2.2), (s*y-.34, s*y+.34), (.8, 2.8), (.020, .080), (.40, .85), 'oil')
        # hinge and actuator weeps along the movable surfaces
        for _ in range(38):
            y = r.uniform(3.3, 27.5); add('wing_low', float(hinge(y))+r.uniform(-.75, .15), s*y, r.uniform(.25, 1.7), r.uniform(.010, .038), r.uniform(.25, .7), 'oil' if r.random() < .6 else 'dirt')
        # drains and fasteners between the spars, underside and top
        for _ in range(50):
            y = r.uniform(3.3, 27.5); add('wing_low', float(hinge(y))-r.uniform(1.0, 4.6)*(1-y/45), s*y, r.uniform(.15, 1.2), r.uniform(.008, .024), r.uniform(.2, .55))
        for _ in range(45):
            y = r.uniform(3.2, 26.); add('wing_up', float(hinge(y))-r.uniform(.1, 1.4), s*y, r.uniform(.3, 1.6), r.uniform(.010, .040), r.uniform(.15, .40))
        # main gear: aft of the body doors (st 26.8 to 30.7) and of the leg bay in the wing root
        bunch('fus_low', 13, (30.5, 31.1), (s*1.0, s*2.9), (1.2, 6.5), (.025, .11), (.35, .8), 'oil')
        bunch('wing_low', 8, (28.8, 29.6), (s*3.0, s*5.4), (.5, 1.8), (.02, .07), (.35, .7), 'oil')
        # nose gear bay (doors st 4.0 to 7.3)
        bunch('fus_low', 7, (7.0, 7.7), (s*.05, s*.65), (.9, 5.5), (.018, .065), (.3, .65), 'oil')
        # belly drains and panel weeps
        bunch('fus_low', 32, (8., 52.), (s*.1, s*2.5), (.25, 2.2), (.010, .038), (.25, .6))
        # sides: weeps from fasteners, windows and ports; lower ones longer and darker
        bunch('fus'+side, 46, (4., 52.), (-2.2, -.6), (.3, 2.4), (.008, .030), (.22, .55))
        bunch('fus'+side, 26, (4., 50.), (-.5, 1.9), (.15, 1.0), (.006, .018), (.18, .42))
        # aft lower corners of doors and hatches
        for x0, x1, z0, z1, _, _, sd in P_.DOORS:
            if sd in (0, s): bunch('fus'+side, 3, (x1-.12, x1+.02), (z0-.02, z0+.16), (.35, 1.4), (.012, .038), (.3, .7))
        # nacelle: drain mast and seams at the bottom of the cowl
        y = s*L.ENGINE['y']
        bunch('nac_low', 9, (20.6, 23.4), (y-.55, y+.55), (.5, 1.8), (.012, .048), (.35, .75), 'oil')
        bunch('nac_side', 14, (19.4, 23.8), (-3.9, -2.6), (.4, 1.6), (.010, .032), (.2, .5))
        # pods: seams and vents
        bunch('pod_side'+side, 16, (30.2, 33.4), (-.65, .0), (.3, 1.6), (.008, .028), (.3, .7), 'oil')
        bunch('pod_low'+side, 10, (30.0, 33.4), (s*19.3, s*19.9), (.4, 1.7), (.012, .042), (.3, .7), 'oil')
        # tailplane underside, elevator hinge
        (a, b), (c, d) = L.R('tailplane.elevator_hinge')
        for _ in range(22):
            y = r.uniform(1.4, 8.4); add('stab_low', float(b+(d-b)*(y-a)/(c-a))-r.uniform(0, 1.3), s*y, r.uniform(.2, 1.0), r.uniform(.008, .03), r.uniform(.25, .55))
        # fin sides
        bunch('fin'+side, 24, (49.0, 55.5), (2.8, 10.5), (.2, 1.4), (.006, .022), (.18, .45))
        # tail cone: fluid below the tailplane root, and soot from the APU outlet at the very end
        bunch('fus'+side, 16, (49.0, 54.5), (-.4, 1.3), (.6, 3.0), (.015, .075), (.3, .7), 'oil')
        bunch('fus'+side, 8, (56.2, 56.9), (1.6, 2.3), (.7, 2.2), (.05, .15), (.45, .85), 'soot')
        # boom fairing under the tail
        bunch('fus_low', 9, (45.6, 47.2), (s*.05, s*.55), (.8, 3.5), (.02, .07), (.35, .75), 'oil')
    return out


def group_mask(g, name, P, fn):
    """texels of this object that a streak group may touch; returns (mask, lateral coordinate) or None"""
    x, y, z = P.T; low = fn[:, 2] < -.35; up = fn[:, 2] > .35; sidef = np.abs(fn[:, 1]) > .45
    body = name.startswith(('a330_fuselage_body', 'a330_fuselage_fairings', 'a330_fuselage_boomhousing', 'a330_gear_doorM', 'a330_gear_doorN'))
    wing = name.startswith('a330_wing') and not name.endswith('_dark')
    if g == 'fus_low': return (low, y) if body else None
    if g in ('fusL', 'fusR'): return (sidef & (y*(1 if g[-1] == 'L' else -1) > 0), z) if body else None
    if g == 'wing_low': return (low, y) if wing or name.startswith('a330_gear_legdoor') else None
    if g == 'wing_up': return (up, y) if wing else None
    if g == 'nac_low': return (low, y) if '_cowl' in name or ('_core' in name) else None
    if g == 'nac_side': return (sidef, z) if '_cowl' in name else None
    if g.startswith('pod_'):
        if name != f'a330_pod{g[-1]}_body': return None
        return (low, y) if 'low' in g else (sidef, z)
    if g == 'stab_low': return (low, y) if name.startswith(('a330_tail_stab', 'a330_tail_elevator')) else None
    if g in ('finL', 'finR'): return (sidef & (y*(1 if g[-1] == 'L' else -1) > 0), z) if name in ('a330_tail_fin', 'a330_tail_rudder') else None
    raise ValueError(g)


# ------------------------------------------------------------------ markings: kept readable
def mark_boxes():
    """{livery: [(side or 0, station, z, half width, half height)]} of the lettering, roundels, flags, lights and the fin picture, from the paint code's own tables"""
    N = types.SimpleNamespace(C={}, SPOTS=[], WIN=[], WIN_AFT3=[]); old = dict(paint_raaf.__dict__); paint_raaf.setup(N)
    out = {}
    for lv, marks in (('rcaf', P_.MARKS), ('raaf', N.MARKS)):
        b = []
        for n, ob, xr, z, w, h, sd in marks:
            for s in (1, -1):
                if sd and s != sd: continue
                x = 7.75+12.36-xr if (s < 0 and n in ('rcaf', 'roundel', 'arc')) else xr
                b.append((s, x, z, w/2+.08, h/2+.08))
        b.append((0, P_.FIN_PICTURE['xr'], P_.FIN_PICTURE['z'], 2.55, 1.15))
        out[lv] = b
    return out, {'rcaf': np.array(P_.C[S.SKIN], np.float32)/255, 'raaf': np.array(N.C[S.SKIN], np.float32)/255}


def in_marks(boxes, name, P, fn):
    xr = L.NOSE_X-P[:, 0]; y, z = P[:, 1], P[:, 2]; m = np.zeros(len(P), bool)
    if not name.startswith(('a330_fuselage_body', 'a330_tail_fin', 'a330_tail_rudder')): return m
    for s, x, zz, hw, hh in boxes: m |= (np.abs(xr-x) < hw) & (np.abs(z-zz) < hh) & (np.abs(fn[:, 1]) > .25) & ((s == 0) | (y*s > 0))
    return m


# ------------------------------------------------------------------ patches and extra access panels
def samples(parts, cls, n, seed, pick=lambda name: True):
    """n random points on the painted skin, by area: (point, tangent along the airflow, second tangent, normal, random 0..1 x 4)"""
    r = np.random.default_rng(seed); tri, nrm, area = [], [], []
    for p in parts:
        if not pick(p.name): continue
        m = cls[p.name]['kind'][p.tf] == S.SKIN
        if S.is_door(p.name): m &= cls[p.name]['outer'][p.tf]
        tri.append(p.V[p.tv[m]]); nrm.append(p.tn[m]); area.append(p.ta[m])
    tri, nrm, area = np.concatenate(tri), np.concatenate(nrm), np.concatenate(area); i = r.choice(len(area), n, p=area/area.sum())
    a, b = r.random(n), r.random(n); f = a+b > 1; a[f], b[f] = 1-a[f], 1-b[f]; C = tri[i, 0]+(tri[i, 1]-tri[i, 0])*a[:, None]+(tri[i, 2]-tri[i, 0])*b[:, None]; N = nrm[i]
    U = np.array((-1., 0, 0))-N*(N @ np.array((-1., 0, 0)))[:, None]; U /= np.maximum(np.linalg.norm(U, axis=1), 1e-6)[:, None]; V = np.cross(N, U)
    return [(C[k], U[k], V[k], N[k], r.random(4)) for k in range(n)]


def local(P, fn, c, u, v, n, reach):
    """indices near a patch and their (u, v) on it"""
    i = np.nonzero(np.abs(P[:, 0]-c[0]) < reach)[0]
    if len(i): i = i[(np.abs(P[i, 1]-c[1]) < reach) & (np.abs(P[i, 2]-c[2]) < reach)]
    if len(i): q = P[i]-c; i = i[(np.abs(q @ n) < .12) & (fn[i] @ n > .5)]
    q = P[i]-c; return i, q @ u, q @ v


def hatch_size(rr): return .18+.75*rr[0]**1.6, .14+.45*rr[1]**1.4


# ------------------------------------------------------------------ base roughness
def painted(name, k, o):
    """texels that are exterior paint: skin and white paint. Not the turning fans and propellers"""
    if name.endswith('_rotor'): return np.zeros(len(k), bool)
    m = (k == S.SKIN) | (k == S.WHITE)
    return m & o if S.is_door(name) else m


def paint_share(paint, rm):
    """0..1 per texel of the whole map: how much of the base roughness shift it takes. paint = painted() spread over the atlas, rm = the input RoughMet"""
    share = paint*np.clip(1-rm[:, 2]/D.SURF[S.METAL][1], 0, 1)          # skin that fades into bare metal (slat, inlet lip, cowl end)
    share[(rm[:, 2] == 0) & (rm[:, 1] < .32)] = 0                        # windows painted on the body (detail_a330 gives them 0.12)
    return share


# ------------------------------------------------------------------ the amounts, per texel
def amounts(name, P, fn, k, px, o, cl, ctx):
    n = len(P); x, y, z = P.T; xr = L.NOSE_X-x; ay = np.abs(y); low = ramp(-fn[:, 2], .2, .75); skin = k == S.SKIN
    if S.is_door(name): skin = skin & o
    soot, oil, dirt, rust, chip = (np.zeros(n, np.float32) for _ in range(5))
    def put(a, v): np.maximum(a, v.astype(np.float32) if np.ndim(v) else v, out=a)
    body = name.startswith(('a330_fuselage', 'a330_gear_doorM', 'a330_gear_doorN')); wing = name.startswith('a330_wing') and not name.endswith('_dark')
    # shared noise: broad clouds (stretched along the airflow), mid mottle, fine grain
    big = noise(P, (2.6, .9, .9), 31); mid = noise(P, (.55, .24, .24), 32); fine = noise(P, (.09, .055, .055), 33); run = noise(P, (1.7, .065, .085), 34)
    br = noise(P, (.45, .028, .028), 35)

    # ---- streaks
    box_lo, box_hi = P.min(0), P.max(0)
    for g, x0, lat, ln, w, a, kind in ctx['streaks']:
        if L.NOSE_X-x0 < box_lo[0]-.1 or L.NOSE_X-(x0+3.2*ln) > box_hi[0]+.1: continue
        gm = group_mask(g, name, P, fn)
        if gm is None: continue
        m, q = gm; i = np.nonzero(m & (xr > x0-.05) & (xr < x0+3.*ln) & (np.abs(q-lat) < 4*w+.06))[0]
        if not len(i): continue
        al = xr[i]-x0; d = q[i]-lat-(br[i]-.5)*w*.7; ww = w*(.8+.9*ramp(al, 0, ln*1.6))
        v = a*np.exp(-(d/ww)**2)*ramp(al, -.03, .07)*np.exp(-np.maximum(al, 0)/ln*1.4)*(.45+1.1*br[i])*np.minimum(1, 2*w/np.maximum(px[i], 1e-6))**.5
        v += .5*a*np.exp(-(al/.07)**2-(d/(w*1.6))**2)                       # the source itself: a small dark spot
        t = {'soot': soot, 'oil': oil, 'dirt': dirt}[kind]; t[i] = 1-(1-t[i])*(1-np.clip(v, 0, 1))

    # ---- soot: engines (and thrust reversers), APU
    cloud = .35+.45*big+.45*run
    if wing:
        for s in (1, -1):
            d = y-s*L.ENGINE['y']-(big-.5)*.5
            put(soot, .78*np.exp(-(d/.95)**2)*low*ramp(xr, 25.2, 27.2)*cloud*(1-.45*ramp(xr, 31.5, 34.5)))
            put(soot, .30*np.exp(-(d/2.1)**2)*low*ramp(xr, 26.0, 29.0)*(.3+run))
        put(soot, .14*ramp(-fn[:, 2], -1, -.5)*np.exp(-((ay-9.4)/1.6)**2)*ramp(xr, 30.0, 32.0)*(.4+run))      # a little comes round onto the flaps' upper side
    if '_cowl' in name:
        a, _ = P_.cowl_coords(P); yy = (ay-L.ENGINE['y'])*np.sign(y); zz = z-L.ENGINE['axis_z']; out = (fn[:, 1]*yy+fn[:, 2]*zz) > 0; under = ramp(-zz, -.2, 1.3)
        put(soot, out*.60*ramp(a, 4.7, 6.9)*(.35+.65*under)*(.4+.9*mid))                                       # aft end of the nacelle
        put(soot, out*.38*np.exp(-((a-3.3)/.28)**2)*(a > 3.05)*(.2+1.3*br))                                     # thrust reverser joint, blown back
        put(dirt, out*.42*under*ramp(a, 1.3, 4.5)*(.2+1.1*run))                                               # belly of the nacelle
        put(oil, out*.55*under*np.exp(-((yy-.18)/.12)**2)*ramp(a, 3.6, 3.9)*(.4+br))                            # drain mast run
    if '_core' in name and name.startswith('a330_engine'): put(soot, .40*ramp(xr, 24.2, 25.1)*(.4+.8*mid)); put(soot, .30*ramp(L.ENGINE['axis_z']-z, 0, .8)*run)
    if name.startswith('a330_engine') and 'pylon' in name: put(soot, .65*ramp(xr, 24.4, 26.0)*(.35+.9*run))
    if name.startswith(('a330_tail_stab', 'a330_tail_elevator')): put(soot, .14*low*np.exp(-((ay-4.0)/2.6)**2)*(.3+run))
    if body:
        put(soot, .80*np.exp(-((z-2.15)/.55)**2-(y/.8)**2)*ramp(xr, 56.0, 57.0)*(.45+.8*mid))                   # round the APU outlet
        put(soot, .24*ramp(xr, 49.0, 57.0)*(.25+run)*(.4+.6*low+.3*np.exp(-((z-1.5)/.7)**2)))                   # tail cone

    # ---- grime around openings, doors, panels
    if name == 'a330_fuselage_body' or S.is_door(name):
        for j, (x0, x1, z0, z1, _, _, sd) in enumerate(P_.DOORS):
            i = np.nonzero((np.abs(fn[:, 1]) > .3) & ((sd == 0) | (np.sign(y) == sd)) & (xr > x0-.5) & (xr < x1+.6) & (z > z0-.9) & (z < z1+.4))[0]
            if not len(i): continue
            xm, zm = (x0+x1)/2, (z0+z1)/2
            d = box(xr[i]-xm, z[i]-zm, (x1-x0)/2, (z1-z0)/2, .1); v = np.where(d > 0, np.exp(-d/.10), np.exp(d/.035))
            v *= (.55+.75*ramp(z0+.5-z[i], 0, .7))*(.25+1.2*mid[i]*fine[i]+.3*fine[i]); dirt[i] = np.maximum(dirt[i], .55*v)
            h = np.exp(-((xr[i]-x1+.22)/.20)**2-((z[i]-zm)/.22)**2); dirt[i] = np.maximum(dirt[i], .45*h*ramp(fine[i]+mid[i], .7, 1.3))      # hand marks at the handle
            sill = np.exp(-((z[i]-z0+.07)/.045)**2)*(np.abs(xr[i]-xm) < (x1-x0)/2+.08)
            rust[i] = np.maximum(rust[i], (.85 if sd == -1 else .45)*sill*ramp(mid[i]+fine[i], .75, 1.35))                                 # brown sill, strongest at the cargo doors
            rust[i] = np.maximum(rust[i], .45*(sd == -1)*(np.abs(xr[i]-xm) < (x1-x0)/2)*(z[i] < z0-.07)*np.exp((z[i]-z0+.07)/.22)*ramp(noise(P[i], (.05, .5, .9), 41), .62, .85))      # brown runs below it
            chip[i] = np.maximum(chip[i], sill*ramp(noise(P[i], (.045, .04, .02), 43), .66, .80))                                        # sill paint worn to primer
    if body:
        put(dirt, .62*low*ramp(xr, 42.0, 45.0)*(1-ramp(xr, 49.0, 53.0))*np.exp(-(ay/1.6)**2)*(.2+run*.8+.4*mid))   # round the boom fairing
        put(oil, .45*(np.abs(xr-46.3) < 1.4)*(ay < 1.6)*low*np.exp(-((xr-46.3)/.55)**2-(ay/.6)**2)*(.3+1.2*mid))    # boom pivot
        put(dirt, .60*low*np.exp(-((xr-31.4)/2.6)**2)*ramp(ay, .4, 1.2)*(.25+.75*run+.4*mid))                       # aft of the main wheel bays
        put(dirt, .40*low*np.exp(-((xr-7.8)/1.8)**2)*np.exp(-(ay/1.0)**2)*(.25+.75*run+.4*mid))                     # aft of the nose wheel bay
        put(dirt, .35*low*ramp(xr, 17.0, 19.0)*(1-ramp(xr, 33.0, 35.0))*ramp(run+mid*.6, .55, 1.2))                 # belly fairing
    if wing:
        put(dirt, .50*low*np.exp(-((ay-4.2)/1.3)**2-((xr-28.3)/1.3)**2)*(.3+.9*mid))                                # main leg bay in the wing root
        put(dirt, .60*low*np.exp(-((ay-12.0)/.30)**2-((xr-28.2)/.40)**2)*(y < 0)*(.4+fine))                         # fuel coupling panel, under the right wing
        walk = (fn[:, 2] > .4)*ramp(ay, 3.0, 3.8)*(1-ramp(ay, 5.5, 7.0))*ramp(xr, 22.5, 23.5)*(1-ramp(xr, 27.5, 29.0))
        put(dirt, .40*walk*ramp(fine*.6+mid*.6+big*.2, .62, 1.0)); put(dirt, .16*walk)                               # boot scuffs at the wing root
        put(dirt, .38*low*np.exp(-((xr-hinge(ay)+.05)/.16)**2)*(ay > 3.2)*(.3+1.1*mid))                             # along the flap and aileron gaps
    if name.startswith('a330_pod') and name.endswith('_body'):
        s, R = P_.pod_s(P)
        put(soot, .60*ramp(s, 4.6, 5.6)*(.35+.9*mid))                                                                # round the hose mouth
        put(dirt, .50*ramp(s, 1.8, 4.6)*ramp(-fn[:, 2], -.5, .6)*(.15+1.2*run))
        for q in D.POD_RING: put(dirt, .38*np.exp(-((s-q-.04)/.06)**2)*(.3+fine))                                    # behind the ring joints
        put(oil, .45*np.exp(-((s-3.95)/.5)**2)*ramp(R[:, 2], -.25, 0)*(.2+1.3*br))                                    # behind the scoop
    if name.startswith('a330_pod') and 'pylon' in name: put(dirt, .35*(.3+run+.3*mid))
    if name.startswith('a330_gear') and not S.is_door(name) and 'legdoor' not in name: put(dirt, .30+.45*mid*fine*2); put(oil, .50*ramp(noise(P, (.13, .13, .4), 37), .58, .8))
    if name.startswith('a330_fuselage_boom') and 'housing' not in name: put(dirt, .30*(.2+run)*(.5+low)); put(oil, .28*ramp(run+mid, 1.1, 1.5))
    if name in ('a330_tail_fin', 'a330_tail_rudder', 'a330_tail_finroot'):
        put(dirt, .35*np.clip((4.0-z)/1.6, 0, 1)*(.3+.6*mid+.4*run))
        h = L.R('fin.rudder_hinge'); hx = h[0][0]+(h[1][0]-h[0][0])*(z-h[0][1])/(h[1][1]-h[0][1]); put(dirt, .35*np.exp(-((xr-hx-.05)/.12)**2)*(.3+mid))

    # ---- general fine dirt: everywhere a little, more on the underside and low on the sides
    h = .16+.62*low+.30*ramp(-z, .5, 2.2)*(body*1.)
    if name.startswith(('a330_engine', 'a330_gear')): h = .24+.45*low
    if wing or 'legdoor' in name: h = .14+.42*low                  # the big flat underside went mottled with more
    long_ = noise(P, (4.5, .28, .30), 39)
    mot = ramp(big*.35+long_*.65, .30, .80)                     # long along the airflow: round blobs read as marble from below
    gen = np.clip(h*(.20+.34*mot+.24*ramp(run, .42, .80))+.11*h*ramp(fine, .55, .85)+.05*ramp(noise(P, (.045, .03, .03), 38), .62, .9), 0, 1)
    take = ctx['take'][k]
    if S.is_door(name): take = take*np.where(o, 1., .4)
    if name.endswith('_rotor'): take = take*0                    # the turning fans and propellers stay as they are
    soot *= take; oil *= take; dirt *= take; rust *= take; gen = gen*take; chip *= skin

    # ---- panel and rivet lines: the existing ones (to ink and groove them deeper) and new access panels, fastener rows, seams
    ln, fa, _ = D.lines(name, P, fn, k, px, o); ln, fa = ln.copy(), fa.copy(); xl, xf = np.zeros(n), np.zeros(n)
    reach_lo, reach_hi = box_lo-1.2, box_hi+1.2
    for c, u, v, nn, rr in ctx['panels']:
        if (c < reach_lo).any() or (c > reach_hi).any(): continue
        lx, ly = hatch_size(rr); reach = max(lx, ly)
        i, a, b = local(P, fn, c, u, v, nn, reach)
        if not len(i): continue
        d = box(a, b, lx/2, ly/2, .03+.05*rr[2]); e = stroke(d, .010, px[i]); xl[i] = np.maximum(xl[i], e*(.6+.4*rr[3]))
        al = np.where(np.abs(np.abs(a)-lx/2) < np.abs(np.abs(b)-ly/2), b, a); xf[i] = np.maximum(xf[i], dots(al, d+.028, .075, .0065, px[i]))
        if rr[2] > .45: dirt[i] = np.maximum(dirt[i], (.28*rr[3]*np.exp(-np.abs(d)/.028)*(.4+fine[i])+.16*(d < 0)*(rr[1] > .7))*take[i])      # dirt held in the joint, some lids stained
    if name == 'a330_fuselage_body':                        # frame rivet rows (pitch 21 in) and stringer lap rows
        arc = np.arctan2(z, y)*2.82; j = np.round((xr-4.0)/.533); d = xr-4.0-j*.533; on = (xr > 4.5)*(xr < 52)
        xf = np.maximum(xf, dots(arc, d, .11, .0060, px)*.55*on)
        for zz in (2.35, 1.35, .45, -.85, -1.55): xf = np.maximum(xf, dots(xr, z-zz, .085, .0060, px)*.65*(np.abs(fn[:, 1]) > .3)*on); xl = np.maximum(xl, stroke(z-zz-.035, .007, px)*.45*(np.abs(fn[:, 1]) > .3)*on)
    if wing:
        for q in np.arange(4.2, 27.5, 1.27): xf = np.maximum(xf, dots(xr, ay-q, .085, .0060, px)*.6*(np.abs(fn[:, 2]) > .4))
    ln *= skin; fa *= skin; xl *= skin; xf *= skin
    dirt = np.clip(dirt, 0, 1); sd = .30*np.maximum(ln, xl)*(.3+mid*1.2)*take*(.5+low)                              # dirt sits in the seams: added per livery, not beside its markings
    gen = np.clip(gen, 0, 1)

    # ---- touched-up patches: slightly other gray, crisp edges
    tone = np.ones((n, 3), np.float32); dr = np.zeros(n, np.float32)
    for c, u, v, nn, rr in ctx['patches']:
        if (c < reach_lo).any() or (c > reach_hi).any(): continue
        lx = .10+.85*rr[0]**2; ly = .07+.38*rr[1]**2; reach = max(lx, ly)
        i, a, b = local(P, fn, c, u, v, nn, reach)
        if not len(i): continue
        d = box(a, b, lx/2, ly/2, .015+min(lx, ly)*.35*rr[3])+(fine[i]-.5)*.035; e = soft(-d, px[i])*(.75+.5*mid[i]*(rr[3] > .5))
        g = rr[2]; t = np.array((.855, .860, .870) if g < .45 else (1.105, 1.10, 1.09) if g < .72 else (.93, .925, .915) if g < .88 else (1.06, 1.075, 1.095), np.float32)
        tone[i] = tone[i]*(1-np.clip(e, 0, 1)[:, None])+t*np.clip(e, 0, 1)[:, None]; dr[i] = np.where(e > .5, (rr[1]-.5)*.14, dr[i])
    return dict(sd=sd, soot=soot, oil=oil, dirt=dirt, rust=rust, chip=chip, gen=gen, ln=ln, fa=fa, xl=xl, xf=xf, tone=tone, dr=dr, skin=skin)


# ------------------------------------------------------------------ main
def rd(path, res):
    a = S.load_png(path)
    if a.shape[0] != res: S.die(f'{path}: {a.shape[0]} px, expected {res}')
    return a.reshape(-1, 4)[:, :3].copy()


def toned(base, gray, name, res, tone):
    """the finished picture with its gray paint at `tone` times the value. full - black = the gray's share of the clean texel; the finished texel carries
    the clean one times the baked shading (lines, occlusion), the same for all three channels"""
    full, black = (rd(os.path.join(gray, d, name+'.png'), res) for d in ('full', 'black'))
    f = full.sum(1); shade = np.clip(base.sum(1)/np.maximum(f, 1e-3), 0, 1.25)
    return np.clip(base-(1-tone)*(full-black)*shade[:, None], 0, 1).astype(np.float32)


CH = ('sd', 'soot', 'oil', 'dirt', 'rust', 'chip', 'gen', 'ln', 'fa', 'xl', 'xf', 'dr')
RUST_C = np.array((92, 58, 34), np.float32)/255
CHIP_C = np.array((198, 196, 180), np.float32)/255


def main():
    src = os.path.abspath(S.opt('--src')); out = os.path.abspath(S.opt('--out')); levels = [float(v) for v in S.opt('--strength', '0.6').split(',')]
    sub = dict(SUB)
    for q in (S.opt('--sub') or '').split(','):
        if q:
            k, v = q.split('=')
            if k not in sub: S.die('unknown effect '+k)
            sub[k] = float(v)
    if out == src: S.die('--out must not be --src')
    base_rough = float(S.opt('--base-rough', BASE_ROUGH)); shift = base_rough-BASE_ROUGH
    rough_only = '--rough-only' in S.args(); colors_only = '--colors-only' in S.args()
    tones = [float(v) for v in S.opt('--base-tone', '1').split(',')]; gray_dir = S.opt('--gray')
    if tones != [1.] and not gray_dir: S.die('--base-tone needs --gray DIR (stages/gray_a330.py)')
    if len(tones) > 1 and (len(levels) > 1 or rough_only): S.die('a list of tones takes one strength and writes colors')
    if not all(0 < t <= 1.2 for t in tones): S.die('--base-tone must be above 0, at most 1.2')
    if not .08 <= base_rough <= 1: S.die('--base-rough must be 0.08 to 1')
    if rough_only and colors_only: S.die('--rough-only and --colors-only exclude each other')
    dirs = {s: out if len(levels) == 1 else os.path.join(out, 's%03d' % round(s*100)) for s in levels}
    tdirs = {t: {s: d if len(tones) == 1 else os.path.join(out, 't%03d' % round(t*100)) for s, d in dirs.items()} for t in tones}
    for d in [d for v in tdirs.values() for d in v.values()]: os.makedirs(d, exist_ok=True)
    cimg = lambda cfg, lv: cfg['img'].replace('a330mrtt_rcaf_gray', f'a330mrtt_{lv}_gray')
    names = [cimg(c, lv) for c in S.SETS.values() for lv in LIV]+[c['maps']+t for c in S.SETS.values() for t in ('_nm', '_roughmet')]
    for n in names:
        if not os.path.exists(os.path.join(src, n+'.png')): S.die('missing input '+n)
    if 0 in levels:                                   # clean: the input files themselves (with --base-rough the RoughMet maps are then rewritten below)
        for n in names:
            if not rough_only or n.endswith('_roughmet'):
                for d in tdirs.values(): shutil.copyfile(os.path.join(src, n+'.png'), os.path.join(d[0], n+'.png'))
    worn = [s for s in levels if s > 0]; maps_at = levels if shift else worn
    recolor = levels if any(t != 1 for t in tones) and not rough_only else worn     # strength 0 with another tone still needs new colors
    if not (maps_at and not colors_only) and not recolor: S.say('WEATHER done (clean copy only)'); return
    S.frame(100); parts = [S.Part(o) for o in S.visual()]; cls = S.classify(parts); S.say('classified', len(parts), 'parts')
    ctx = dict(streaks=streak_list(), panels=samples(parts, cls, 620, RNG_SEED+1), take=np.array([TAKE[i] for i in range(10)]))
    clears = {lv: K.Clear(lv, parts) for lv in LIV}; n0 = len(ctx['panels']); ctx['panels'] = K.keep_hatches(ctx['panels'], hatch_size, clears.values()); S.say('hatches left out beside markings', n0-len(ctx['panels']))
    # patches: anywhere, plus extra ones where hands and tools go (nacelles, pods, belly)
    ctx['patches'] = samples(parts, cls, 420, RNG_SEED+2)+samples(parts, cls, 70, RNG_SEED+3, lambda n: '_cowl' in n or '_pod' in n)+samples(parts, cls, 50, RNG_SEED+4, lambda n: n == 'a330_fuselage_body')
    S.say('streaks', len(ctx['streaks']), 'panels', len(ctx['panels']), 'patches', len(ctx['patches']))
    boxes, skin_rgb = mark_boxes()
    for key, cfg in S.SETS.items():
        mine = [p for p in parts if S.set_of(p.name) == key]
        for res, what in ((cfg['size'], 'c'), (cfg['msize'], 'm')):
            if what == 'm' and colors_only: continue
            if what == 'c' and (rough_only or not recolor): continue
            R = S.Raster(mine, res); n = len(R.pix); ch = {e: np.zeros(n, np.float32) for e in CH+('dens',)}; tone = np.ones((n, 3), np.float32); skin = np.zeros(n, bool); art = {lv: np.zeros(n, bool) for lv in LIV}; clr = {lv: np.zeros(n, np.float32) for lv in LIV}; mkd = {lv: np.zeros(n, bool) for lv in LIV}; paint = np.zeros(n, bool)
            for p, m, t, w in R.slices():
                P = R.pos(p, t, w); f = p.tf[t]; fn = p.tn[t]; k = cls[p.name]['kind'][f]; o = cls[p.name]['outer'][f]; a, b, *_ = p.singular(p.uv()); px = 1/(np.sqrt(a*b)*res)[t]
                q = amounts(p.name, P, fn, k, px, o, cls[p.name], ctx)
                for e in CH: ch[e][m] = q[e]
                tone[m] = q['tone']; skin[m] = q['skin']; ch['dens'][m] = px; paint[m] = painted(p.name, k, o)
                for lv in LIV: art[lv][m] = in_marks(boxes[lv], p.name, P, fn); clr[lv][m], mkd[lv][m] = clears[lv].clear(P, fn)
                S.say(key, what, p.name)
            src_full = S.grow(R.own, res, 16 if res > 2048 else 10); have = src_full >= 0; inv = np.zeros(res*res, np.int32); inv[R.pix] = np.arange(n); full = inv[src_full]
            if what == 'c':
                for lv in LIV:
                    name = cimg(cfg, lv); base = rd(os.path.join(src, name+'.png'), res); col = base[R.pix]; g0 = skin_rgb[lv]
                    # plain gray paint only gets patches and new seams: markings (dark, white, colored) stay whole and take little dirt
                    lum = col.mean(1); plain = (lum > g0.mean()*.70) & (lum < g0.mean()*1.22) & (col.max(1)-col.min(1) < .11)
                    sat = col.max(1)-col.min(1)
                    ink_ = art[lv] & ((np.abs(lum-g0.mean()) > .055) | (sat > .09))      # the marking's own texels, not its whole box: a box showed as a clean rectangle
                    mk = ink_ | (sat > .16); gray = skin & plain & ~ink_
                    keep = np.where(mk, .30, 1.); co = 1-clr[lv]; q = np.where(mkd[lv], K.MARK_Q, 1.)
                    undo = ((1-D.INK*ch['ln']*q*co)*(1-D.INK_FAST*ch['fa']*q*co)/((1-D.INK*ch['ln']*q)*(1-D.INK_FAST*ch['fa']*q)))[:, None]      # the lines detail_a330.py baked in, taken out again
                    for t in tones:                  # masks above come from the input's own colors; the wear then lies on the toned paint
                        dark = base if t == 1 else toned(base, gray_dir, name, res, t); under = dark[R.pix]
                        for s in recolor:
                            w = {e: s*sub[e] for e in SUB}; wl = min(1, w['lines']*2.2)        # light already has the full line density
                            c = np.where(gray[:, None], under*(1+(tone-1)*min(1.25, w['patches']*1.2)), under)*undo
                            ink = (1-.17*wl*ch['ln']*keep*co)*(1-.12*wl*ch['fa']*keep*co)*(1-.30*wl*ch['xl']*gray*co)*(1-.17*wl*ch['xf']*gray*co)
                            c = c*ink[:, None]
                            chipk = (ch['chip']*min(1, w['grime']*1.3)*~mk)[:, None]; c = c*(1-chipk)+CHIP_C*chipk
                            grime = 1-(1-np.clip(np.clip(ch['dirt']+ch['sd']*co, 0, 1)*w['grime'], 0, 1))*(1-np.clip(ch['gen']*w['dirt'], 0, 1))
                            for amt, color, gain in ((grime, DIRT_C, .80), (ch['rust']*w['grime'], RUST_C, .85), (ch['oil']*w['streaks'], OIL_C, .82), (ch['soot']*w['soot'], SOOT_C, .84)):
                                a = np.clip(amt*gain*keep, 0, .9)[:, None]; c = c*(1-a)+color*a
                            img = dark.copy(); delta = (c-under)[full[have]]; img[have] = np.clip(dark[have]+delta, 0, 1)
                            S.save_png(os.path.join(tdirs[t][s], name+'.png'), name+'_w', img, res); S.say(name, s, 'tone', t, 'written')
            else:
                nm = None if rough_only else rd(os.path.join(src, cfg['maps']+'_nm.png'), res); rm = rd(os.path.join(src, cfg['maps']+'_roughmet.png'), res)
                # unused background texels follow the paint too: mipmaps and the far levels touch them
                base_shift = (shift*np.where(have, paint_share(paint[full].astype(np.float32), rm), ((rm[:, 1] > .32) & (rm[:, 2] == 0)))).astype(np.float32) if shift else None
                cl = np.maximum(clr['rcaf'], clr['raaf'])        # shared maps: clear of both liveries' markings
                for s in maps_at:
                    wl = min(1, s*sub['lines']*2.); H = -wl*(.0026*ch['ln']+.0013*ch['fa']+.0042*ch['xl']+.0018*ch['xf'])*(1-cl)+cl*(.0016*ch['ln']+.0008*ch['fa'])      # last term: fills detail_a330.py's groove
                    if not rough_only:
                        I = np.where(have, H[full], 0).reshape(res, res); gx, gy = np.zeros_like(I), np.zeros_like(I); gx[:, 1:-1] = (I[:, 2:]-I[:, :-2])/2; gy[1:-1] = (I[2:]-I[:-2])/2; dn = np.where(have, ch['dens'][full], 1).reshape(res, res)
                        gx, gy = (-gx/dn).ravel(), (gy/dn).ravel(); edit = np.zeros(res*res, bool); edit[R.pix] = True; edit &= (np.abs(gx)+np.abs(gy) > 1e-4)
                        N = nm[edit]*2-1; N /= np.linalg.norm(N, axis=1)[:, None]; N[:, 0] += gx[edit]*N[:, 2]; N[:, 1] += gy[edit]*N[:, 2]; N /= np.linalg.norm(N, axis=1)[:, None]
                        img = nm.copy(); img[edit] = N*.5+.5
                        for d in tdirs.values(): S.save_png(os.path.join(d[s], cfg['maps']+'_nm.png'), cfg['maps']+'_nm_w', img, res, True)
                    dr = (.26*np.clip(ch['soot']*s*sub['soot'], 0, 1)+.12*np.clip(np.clip(ch['dirt']+ch['sd']*(1-cl), 0, 1)*s*sub['grime']+ch['gen']*s*sub['dirt'], 0, 1)+.15*np.clip(ch['rust']*s, 0, 1)-.24*np.clip(ch['oil']*s*sub['streaks'], 0, 1)+ch['dr']*min(1, s*sub['patches'])+.06*ch['xl']*wl*(1-cl)-.08*ch['ln']*cl)
                    img = rm.copy()
                    if shift: img[:, 1] += base_shift
                    img[have, 1] = np.clip(img[have, 1]+dr[full[have]], .08, 1); 
                    for d in tdirs.values(): S.save_png(os.path.join(d[s], cfg['maps']+'_roughmet.png'), cfg['maps']+'_roughmet_w', img, res, True)
                    S.say(key, 'maps', s, 'written')
    S.say('WEATHER done', levels, 'base roughness', base_rough, 'base tone', tones)


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('weather_a330 failed')
