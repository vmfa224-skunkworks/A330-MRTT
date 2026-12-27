# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT external lights on the finished skin: lens geometry, and the one place that says where every light sits.
Stage:   blender -b IN.blend -P stages/lights_a330.py -- --out OUT.blend [--drogue-png a330_drogue.png]
         after add_hoses.py (it makes the material `Drogue`), before the fake-light stage. Also writes OUT_lights.json for add_fake_lights.py.
Import:  points() / connectors() / fake_lights() (build_a330.py uses them, so connectors, lenses and sprites always agree).
Luminance 50 everywhere; smallest size on screen 4.6 px for the spots, 5 px for strobe and beacons. All lights are steady.
Blender axes: +X forward, +Y left, +Z up. Basis of the places: NOTES.md."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, 'tools')):
    if p not in sys.path: sys.path.insert(0, p)
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import rlib as R, layout as L

BODY, WING, RUDDER = 'a330_fuselage_body', 'a330_wing_panelL', 'a330_tail_rudder'
PROUD, FAKE_PROUD = 0.020, 0.050                    # connectors / fake lights stand this far off the skin (sprites clear of the lens)
NAV_Y, STROBE_Y, LAND_Y = 28.45, 28.10, 3.55        # span stations on the leading edge: just inboard of the winglet; wing root
TAIL_NAV_X, TAIL_STROBE_X = 57.36, 57.10            # x_ref on the tail cone: lower rim of the APU exhaust (photo voyager_rear_below); crown
TOP_X, BELLY_X = 24.0, 25.0                         # x_ref of the beacons: crown over the wing box; belly fairing ahead of the main wells
SPOT_DOWN = 6.0                                     # landing light axis, deg below forward
mir = lambda v: Vector((v.x, -v.y, v.z))


class Skin:
    def __init__(s, name):
        o = bpy.data.objects[name]; s.name = name; s.V = [o.matrix_world @ v.co for v in o.data.vertices]
        s.t = BVHTree.FromPolygons(s.V, [tuple(p.vertices) for p in o.data.polygons])

    def hit(s, o, d):
        d = Vector(d); p, n, _, _ = s.t.ray_cast(Vector(o), d)
        if p is None: raise RuntimeError(f'lights: ray from {tuple(o)} along {tuple(d)} misses {s.name}')
        return p, n if n.dot(d) < 0 else -n

    def leading_edge(s, y):
        """foremost skin point at span station y"""
        z = [v.z for v in s.V if abs(v.y-y) < 1.0]; best = None; lo, hi = min(z)-.05, max(z)+.05
        for _ in range(3):
            for i in range(81):
                h = s.t.ray_cast(Vector((40, y, lo+(hi-lo)*i/80)), Vector((-1, 0, 0)))[0]
                if h is not None and (best is None or h.x > best.x): best = h
            w = (hi-lo)/40; lo, hi = best.z-w, best.z+w
        return best

    def edge_frame(s, y, d=.12):
        a, b = s.leading_edge(y-d), s.leading_edge(y+d); t = (b-a).normalized(); n = Vector((1, 0, 0)); n = (n-t*n.dot(t)).normalized()
        return s.leading_edge(y), n, t


def points():
    """name -> (skin point, outward normal, long direction)"""
    b, w = Skin(BODY), Skin(WING); P = {}; F = Vector((1, 0, 0))
    for n, y in (('nav_red', NAV_Y), ('strobe_tipL', STROBE_Y), ('landingL', LAND_Y)): P[n] = w.edge_frame(y)
    p, _, t = P['landingL']; q, n = w.hit(p+Vector((1, 0, .02)), (-1, 0, 0)); P['landingL'] = (q, (n-t*n.dot(t)).normalized(), t)       # fat root leading edge: lens square to the skin, a little above its foremost line
    for a, c in (('nav_red', 'nav_green'), ('strobe_tipL', 'strobe_tipR'), ('landingL', 'landingR')): P[c] = tuple(mir(v) for v in P[a])
    for n, x, d in (('nav_white', TAIL_NAV_X, 1), ('strobe_tail', TAIL_STROBE_X, -1), ('beacon_top', TOP_X, -1), ('beacon_belly', BELLY_X, 1)):
        p, q = b.hit((L.X(x), .003, -9*d if n != 'nav_white' else .9*d+.6), (0, 0, d)); P[n] = (Vector((p.x, 0, p.z)), Vector((q.x, 0, q.z)).normalized(), F)
    te = min((v for v in w.V if NAV_Y-.3 < v.y < NAV_Y+.3), key=lambda v: v.x)
    P['tip_rear'] = (te, Vector((-1, 0, 0)), Vector((0, 1, 0))); return P             # white rear light of the tip: sprite only, no lens
    

BANO = dict(BANO_0='nav_white', BANO_1='nav_red', BANO_2='nav_green', BANO_3='strobe_tail', BANO_4='beacon_belly', BANO_5='beacon_top', MAIN_SPOT_PTR='landingL', RESERV_SPOT_PTR='landingR')
def connectors(P=None):
    """connector name -> (position, rotation_euler)"""
    P = P or points(); return {c: (P[n][0]+P[n][1]*PROUD, (0, math.radians(SPOT_DOWN), 0) if 'SPOT' in c else (0, 0, 0)) for c, n in BANO.items()}


LUM = 50; _spot = dict(luminance=LUM, minpx=4.6, maxdist=10000); _omni = dict(luminance=LUM, minpx=5.0, maxdist=10000)
_nav = dict(size=.55, cone=[45, 62], **_spot); _rear = dict(color='white', size=.68, yaw=180, cone=[55, 72], **_spot)
def fake_lights(P=None):
    P = P or points(); at = lambda n, d=FAKE_PROUD: P[n][0]+P[n][1]*d; r4 = lambda v: [round(c, 4) for c in v]; rear = at('tip_rear')
    S = [('red', at('nav_red'), dict(color='red', yaw=55, **_nav)), ('green', at('nav_green'), dict(color='green', yaw=-55, **_nav)),
         ('rear_l', rear, _rear), ('rear_r', mir(rear), _rear), ('white', at('nav_white'), _rear),
         ('strobe_tail', at('strobe_tail'), dict(color='white', size=1.26, **_omni)),
         ('beacon_belly', at('beacon_belly'), dict(color='red', size=1.12, **_omni)), ('beacon_top', at('beacon_top'), dict(color='red', size=1.12, **_omni))]
    return [dict(name='a330_fl_'+n, pos=r4(p), **k) for n, p, k in S]


# ------------------------------------------------------------------ lens geometry
V_ = dict(red=.475, white=.615, green=.895, clear=.685, rim=.02)               # swatch rows of the drogue atlas at u 0.76
LIP = .0015
# half length, half width, height of the glass; bezel (width, depth below the skin point); sides; glass rings; swatch; glowing
_edge = (-.0005, .050); _flat = (.011, .012)     # leading edges fall away fast: deep foot
LENS = dict(nav_red=((.070, .024, .032), _edge, 22, (32, 62), 'red', 1), nav_green=((.070, .024, .032), _edge, 22, (32, 62), 'green', 1),
            strobe_tipL=((.045, .022, .028), _edge, 18, (32, 62), 'white', 1), strobe_tipR=((.045, .022, .028), _edge, 18, (32, 62), 'white', 1),
            nav_white=((.042, .035, .0245), _flat, 16, (32, 62), 'white', 1), strobe_tail=((.036, .030, .018), _flat, 16, (32, 62), 'white', 1),
            beacon_belly=((.065, .065, .0225), _flat, 20, (24, 47, 69), 'red', 1), beacon_top=((.065, .065, .0225), _flat, 20, (24, 47, 69), 'red', 1),
            landingL=((.150, .055, .035), (-.0005, .100), 24, (32, 62), 'clear', 0), landingR=((.150, .055, .035), (-.0005, .100), 24, (32, 62), 'clear', 0))


def lens(name, p, n, along, size, rim, seg, arcs, key, mat):
    """dome in a thin fitting"""
    b = R.new(); n = n.normalized(); u = (along-n*along.dot(n)).normalized(); v = n.cross(u); a, c, h = size; rings = []; e, d = rim
    for g, w, z in ((e, 1, -d), (0, 1, LIP), *((0, math.cos(math.radians(t)), LIP+(h-LIP)*math.sin(math.radians(t))) for t in arcs)):
        rings.append([b.verts.new(p+n*z+u*((a+g)*w*math.cos(math.tau*i/seg))+v*((c+g)*w*math.sin(math.tau*i/seg))) for i in range(seg)])
    top, foot, dark = b.verts.new(p+n*h), b.verts.new(p-n*d), set()
    for i in range(seg):
        j = (i+1) % seg; q = [b.faces.new((x[i], x[j], y[j], y[i])) for x, y in zip(rings, rings[1:])]; dark.update((q[0], b.faces.new((rings[0][j], rings[0][i], foot)))); b.faces.new((rings[-1][i], rings[-1][j], top))
        for r in rings[:2]: b.edges.get((r[i], r[j])).smooth = False
    R.fix_outward(b); uv = b.loops.layers.uv.new('UVMap')
    for f in b.faces:
        for l in f.loops: l[uv].uv = (.76, V_['rim' if f in dark else key])
    return R.make_object(name, b, mat)


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k: A[A.index(k)+1] if k in A else None; out = os.path.abspath(opt('--out')); src = bpy.data.materials.get('Drogue')
    if not src: raise RuntimeError('no material Drogue: run add_hoses.py first')
    if bpy.data.materials.get('DrogueGlow'): raise RuntimeError('this blend already has the lights')
    bpy.context.scene.frame_set(200); bpy.context.view_layer.update()
    if opt('--drogue-png'):
        im = bpy.data.images.load(os.path.abspath(opt('--drogue-png'))); im.name = 'a330_drogue'; next(n for n in src.node_tree.nodes if n.type == 'TEX_IMAGE').image = im
    glow = src.copy(); glow.name = 'DrogueGlow'; P = points(); made = []            # finish stage: *Glow* = emissive from the same texture, 6.7
    for n, (size, rim, seg, arcs, key, lit) in LENS.items(): made.append(lens(f'a330_lights_{n}'+('_on' if lit else ''), *P[n], size, rim, seg, arcs, key, glow if lit else src))
    lamps = [o for o in bpy.data.objects if o.name.startswith('a330_podlamp_') and '_on_' in o.name]
    for o in lamps: o.data.materials.clear(); o.data.materials.append(glow)         # lit pod lamps glow at night
    if len(lamps) != 6: raise RuntimeError(f'{len(lamps)} lit pod lamps, want 6')
    rows = [R.check_object(o) for o in made]
    for o, r in zip(made, rows): c = P[o.name[12:].removesuffix('_on')][0]; print(f'LIGHT {o.name:30} {r["tris"]:4} tris at ({c.x:.3f}, {c.y:.3f}, {c.z:.3f})')
    F = fake_lights(P); js = os.path.splitext(out)[0]+'_lights.json'
    os.makedirs(os.path.dirname(os.path.abspath(js)), exist_ok=True)
    for f in (js, os.path.join(HERE, 'lights_a330.json')): open(f, 'w').write(json.dumps(F, indent=1)+'\n')
    print('LIGHTS', len(made), 'lenses,', sum(r['tris'] for r in rows), 'triangles; 6 lit pod lamps on DrogueGlow;', len(F), 'fake lights ->', js)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)


if __name__ == '__main__':
    try: main()
    except Exception as e:
        import traceback; traceback.print_exc(); print('LIGHTS ERROR', e); sys.stdout.flush(); os._exit(3)
