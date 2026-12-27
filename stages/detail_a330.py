# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, surface stage 3: panel lines, fasteners, faint stains, ambient occlusion into the base color; normal maps; RoughMet maps.
blender -b DIR/a330mrtt.blend -P stages/detail_a330.py -- --out DIR [--scale 1] [--gpu] [--ao-samples 96] [--reuse-ao]
        [--livery raaf_a39_002] [--save-as OTHER.blend] [--all-windows]   (another livery: base colors only, the maps are shared, DIR's blend is not touched)
Reads DIR/base/ (paint_a330.py, same --scale), writes DIR/<image>.png, DIR/a330mrtt[_wing|_eng]_nm.png (tangent space, DirectX: green DOWN),
DIR/..._roughmet.png (R = AO, G = roughness, B = metallic), adds the nodes NM and ROUGHMET to each material, saves the blend. May be repeated."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import bpy
import surf_a330 as S, paint_a330 as P_
from paint_a330 import stroke, soft, box
L = S.L

LINE = .012; INK, INK_FAST = .26, .16                              # panel line width, m; how much a line / a fastener darkens the paint
AO_REACH, AO_INK, AO_RES = 1.0, .28, 1024                          # m; darkening of the base color at full occlusion
# ---- fuselage: frame joints and lap joints (thin), stations aft of the nose
FRAMES = ((.97, 1.), (7.05, .5), (17.6, .5), (36.9, .6), (47.05, .7), (55.35, .8)); LAPS = ((-.36, 1.0, 7.0, .8), (-.36, 7.0, 45, .35), (1.98, 6.9, 45, .35), (-1.95, 9, 16.5, .4), (-1.55, 36, 45, .4))      # z, from, to, strength
BELLY = [(18.6, 0, .9, 1.1), (20.4, 1.25, .8, .9), (22.6, 0, 1.0, 1.4), (24.8, 1.3, 1.1, .9), (33.0, 0, .7, .9), (37.9, 0, .6, .8), (39.6, .75, .5, .6), (41.4, 0, .5, .7), (9.9, 0, .5, .8), (13.9, .0, .5, .7), (15.6, .8, .4, .5)]      # x, |y|, length, width
FAIR_X = (19.4, 23.4, 26.6, 31.0)                                  # belly fairing panel joints
SPAR = (.135, .585); RIBS = (4.6, 9.4, 12.8, 16.15, 19.0, 22.6, 25.8); TANK_Y = np.arange(4.4, 27.5, .86)
BOOM_JOINTS = ((1.75, .5), (3.10, .8), (5.20, .6), (8.20, .8), (10.05, .5))     # meters aft of the pivot (boom_stowed_rear_below.jpg, by eye)
COWL = (1.25, 3.07, 5.60); POD_RING = (1.25, 2.10, 3.00, 4.42, 5.02)


def dots(along, across, pitch, r, px): a = (along/pitch-np.floor(along/pitch)-.5)*pitch; return np.clip((r-np.hypot(a, across))/px+.5, 0, 1)*np.minimum(1, (2*r/px)**2)


def noise(P, scale, seed=0):
    """value noise 0..1, in chunks on a few threads (10 million texels)"""
    if len(P) > 300000:
        with ThreadPoolExecutor(6) as ex: return np.concatenate(list(ex.map(lambda c: noise(c, scale, seed), np.array_split(P, len(P)//150000))))
    q = P/np.array(scale)+seed*17.3; i = np.floor(q).astype(np.int64); f = q-i; f = f*f*(3-2*f); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0]+dx)*73856093) ^ ((i[:, 1]+dy)*19349663) ^ ((i[:, 2]+dz)*83492791); h = (h ^ (h >> 13))*1274126177; h = ((h ^ (h >> 16)) & 0xFFFF)/65535.
                out = out+h*np.where(dx, f[:, 0], 1-f[:, 0])*np.where(dy, f[:, 1], 1-f[:, 1])*np.where(dz, f[:, 2], 1-f[:, 2])
    return out


def lines(name, P, fn, k, px, outer):
    """-> panel line, fastener, stain (0..1) per texel"""
    n = len(P); ln, fa, st = np.zeros(n), np.zeros(n), np.zeros(n); x, y, z = P.T; xr = L.NOSE_X-x; ay = np.abs(y); skin = k == S.SKIN
    def add(d, a=1., w=LINE): np.maximum(ln, stroke(d, w, px)*a, out=ln)
    def row(al, ac, a=1., pitch=.10): np.maximum(fa, dots(al, ac, pitch, .007, px)*a, out=fa)
    if name == 'a330_fuselage_body' or S.is_door(name):
        if S.is_door(name): skin = outer
        slope = np.sqrt(np.maximum(1-fn[:, 0]**2, .2)); body = name == 'a330_fuselage_body'; fair = (xr > 17.3) & (xr < 34.8) & (z < -.9)
        if body:
            for f, a in FRAMES: d = (xr-f)/slope; add(d, a*(~fair)); (a > .6) and row(np.arctan2(z, y)*2.8, d-.05, .6*(~fair))
            for zz, a, b, s in LAPS: add(z-zz, s*(xr > a)*(xr < b)*(~fair)*(np.abs(fn[:, 1]) > .3))
            for f in FAIR_X: add(xr-f, .7*fair*(ay < 3.2)); row(np.where(np.abs(fn[:, 2]) > .6, y, z), xr-f-.05, .5*fair)
            add(z+1.75, .5*fair*(np.abs(fn[:, 1]) > .5))
        low = fn[:, 2] < -.7
        for bx, by, l, w in BELLY: e = np.where(low & (np.abs(xr-bx) < l) & (ay < by+w), box(xr-bx, ay-by if by else y, l/2, w/2, .06), 9.); add(e, .9); row(np.where(np.abs(np.abs(xr-bx)-l/2) < .06, y, xr), e+.035, .8, .08)
        s = noise(P, (3.5, .10, .30), 4)*.6+noise(P, (1.2, .05, .2), 5)*.4; fade = lambda a, b: np.clip((xr-a)/.4, 0, 1)*np.clip((b-xr)/(b-a), 0, 1)
        well = ((ay > .9)*(ay < 3.1)*fade(30.7, 36.5)*(z < -1.2)); st = np.maximum(st, .16*well*s); st = np.maximum(st, .10*(ay < .7)*fade(7.3, 14)*(z < -1.8)*s); st = np.maximum(st, .10*np.clip((-fn[:, 2]-.5)*2, 0, 1)*(xr > 32)*(xr < 50)*s)
        st = np.maximum(st, .35*np.clip((xr-56.2)/1.3, 0, 1)**2)
        for d in P_.DOORS[:4]: st = np.maximum(st, .08*body*np.clip((.85-np.abs(xr-(d[0]+d[2])/2))/.45, 0, 1)*np.clip((d[4]-z)/.05, 0, 1)*np.clip(1-(d[4]-z)/.9, 0, 1)*noise(P, (.07, .5, .8), 7))
    elif name == 'a330_tail_fin':
        F = L.DIMS['fin']; h = L.R('fin.rudder_hinge'); hx = h[0][0]+(h[1][0]-h[0][0])*(z-h[0][1])/(h[1][1]-h[0][1]); add((xr-hx+.42)*.88, .8*(z > 3.3)); row(z, (xr-hx+.42)*.88-.05, .6*(z > 3.3)); le = 47.09+8.63*(z-2.82)/8.8
        add((xr-le-.95)*.71, .45*(z > 4.6)); [add(z-q, .35*(xr > le+.95)*(xr < hx-.42)) for q in (5.2, 8.4)]
    elif name.startswith('a330_tail_stab'):
        (y0, x0), (y1, x1) = L.R('tailplane.le_line'); le = x0+(x1-x0)*(ay-y0)/(y1-y0); (a, b), (c, d) = L.R('tailplane.elevator_hinge'); hx = b+(d-b)*(ay-a)/(c-a); add((xr-le-.55)*.83, .6*(ay < 8.8)); add((xr-hx+.45)*.95, .7*(ay < 8.6)); row(y, (xr-hx+.45)*.95-.05, .5*(ay < 8.6)); [add(ay-q, .4*(xr > le+.55)*(xr < hx-.45)) for q in (2.6, 5.3, 8.0)]
    elif name.startswith('a330_wing') and 'fairings' not in name:
        f, ch = P_.wing_f(P); low = fn[:, 2] < -.3; up = fn[:, 2] > .3; cs, cc = L.R('wing.control_spans'), L.R('wing.control_chords'); J = cs['slat_joints']
        if 'panel' in name:
            for s in SPAR: add((f-s)*ch, .7*low*(ay > 3.2)*(ay < 28.4)); row(y, (f-s)*ch-.05, .6*low*(ay > 3.2)*(ay < 28.4))
            for r in RIBS: add(ay-r, .5*low*(f > SPAR[0])*(f < SPAR[1]))
            T = TANK_Y; j = np.clip(np.round((ay-T[0])/(T[1]-T[0])).astype(int), 0, len(T)-1); e = np.hypot((ay-T[j])/.15, (f-.36)*ch/.28); add((e-1)*.17, .85*low*(ay < 27.6)*(np.abs(ay-9.37) > .7)*(np.abs(ay-19.6) > .4)); row(np.arctan2((f-.36)*ch, ay-T[j])*.22, (e-.86)*.17, .7*low*(ay < 27.6), .06)
            for q in J: add(ay-q, .9*(f < np.where(up, .17, .085)))      # slat joints
            sl = np.array(cc['slat_rear_line']); srl = np.interp(ay, *sl.T); add(xr-srl, .9*up*(ay > 4.0)*(ay < 28.5)); add((f-.085)*ch, .8*low*(ay > 3.7)*(ay < 28.6))
        if 'panel' in name or 'flap' in name:                      # spoilers
            fl = np.array(cc['spoiler_front_line']); sx = np.interp(ay, *fl.T); wd = np.interp(ay, (9.2, 19.6), (.95, .62)); on = up*(ay > 9.22)*(ay < 19.45); add(xr-sx, .9*on); add(xr-sx-wd, 1.*on, .02); [add(ay-q, .9*on*(xr > sx)*(xr < sx+wd)) for q in cs['spoilers_outer_joints']]
            a, b = cs['spoiler_inner']; on = up*(ay > a)*(ay < b); add(xr-28.15-(ay-5.3)*.12, .9*on); add(xr-29.1-(ay-5.3)*.12, 1.*on, .02); [add(ay-q, .9*up*(xr > 28.15)*(xr < 29.4)) for q in (a, b)]
        eng = np.exp(-((ay-9.37)/1.0)**2)*low; st = np.maximum(st, .17*eng*np.clip((f-.30)/.3, 0, 1)*(noise(P, (2.5, .07, .5), 6)*.7+.3)); st = np.maximum(st, .07*low*np.clip((f-.55)/.4, 0, 1)*noise(P, (1.5, .06, .4), 8))
    elif 'fairings' in name:
        for fr in L.R('wing.flap_fairings'): on = np.abs(ay-fr['y']) < .4; add(xr-fr['x'][1]+1.25, on*.9); add(xr-fr['x'][0]-1.5, on*.5); row(z, xr-fr['x'][1]+1.20, on*.5, .08)
        st = np.maximum(st, .10*np.exp(-((ay-9.9)/1.3)**2)*noise(P, (1.2, .08, .1), 6))
    elif '_cowl' in name:
        a, r = P_.cowl_coords(P); yy = (ay-L.ENGINE['y'])*np.sign(y); zz = z-L.ENGINE['axis_z']; out = (fn[:, 1]*yy+fn[:, 2]*zz) > 0; th = np.arctan2(yy, zz)*1.55
        for q in COWL: add(a-q, 1.*out); row(th, a-q-.05, .7*out)
        add(yy, .8*out*(zz < 0)*(a > COWL[0])*(a < COWL[2])); at = np.abs(th); e = box(a-3.72, at-1.55, .62, .62, .22); add(e, .8*out); row(at, a-3.72, .3*out*(np.abs(e) < .5)); add(box(a-2.1, at-3.1, .22, .18, .05), .7*out); add(box(a-4.6, at-3.6, .3, .3, .05), .6*out)
        st = np.maximum(st, .10*out*(zz < -.9)*np.clip((a-1.2)/4, 0, 1)*noise(P, (1.5, .06, .3), 9)); st = np.maximum(st, .12*out*np.clip((a-6.0)/.6, 0, 1)*noise(P, (.6, .1, .1), 3))
    elif name.startswith('a330_engine') and 'pylon' in name: add(xr-20.9, .6); add(xr-22.4, .6); row(z, xr-22.45, .6); st = np.maximum(st, .22*np.clip((xr-23.2)/2, 0, 1)*noise(P, (.9, .1, .12), 3))
    elif name.startswith('a330_pod') and name.endswith('_body'):
        s, R = P_.pod_s(P); th = np.arctan2(R[:, 1], R[:, 2])*.40
        for q in POD_RING: add(s-q, .9, .010); row(th, s-q-.03, .8, .05); row(th, s-q+.03, .5, .05)
        add(R[:, 1], .4*(R[:, 2] < 0)*(s < .9), .010); add(np.abs(th)-.62, .5*(s > 1.25)*(s < 3.0), .010); add(box(s-1.68, np.abs(th)-.80, .30, .10, .03), .8, .010); add(box(s-3.75, np.abs(th)-.45, .35, .13, .03), .7, .010)
        st = np.maximum(st, .20*np.clip((s-3.9)/.5, 0, 1)*np.clip((5.95-s)/.2, 0, 1)*np.clip((.12-R[:, 2])/.2, 0, 1)*(noise(P, (.5, .05, .06), 2)*.7+.3))
    elif name.startswith('a330_pod') and 'pylon' in name: add(xr-30.75, .7, .010); add(xr-31.9, .7, .010); row(z, xr-30.80, .7, .06); row(z, xr-31.95, .7, .06); add(z-(L.POD['nose'][2]+.95), .6*(xr > 30.3)*(xr < 33.0), .010)
    elif name == 'a330_fuselage_boom':                             # joints square to the shell, in its own frame; none near the mouth
        s, t = S.boom_st(P); shell = (s > .5) & (np.abs(fn[:, 0]) < .75)
        for q, a in BOOM_JOINTS: add(s-q, a*shell); row(np.where(np.abs(fn[:, 1]) > .6, t, y), s-q-.04, .5*shell, .07)
        row(s, t+.20, .9*shell*(s > 10.35)*(s < 11.25)*(np.abs(fn[:, 1]) > .5), .16)      # fasteners low on the swelling
    elif name == 'a330_fuselage_boomhousing': add(xr-45.0, .6)
    return ln*skin, fa*skin, st*skin


SURF = {S.SKIN: (.42, 0), S.WELL: (.55, 0), S.DARK: (.75, 0), S.METAL: (.33, .6), S.LIGHT: (.45, 0), S.WHITE: (.40, 0), S.STEEL: (.45, .7), S.GLASS: (.08, 0), S.DUCT: (.50, 0), S.TIRE: (.90, 0)}
def finish(name, P, fn, k, px, col):
    """roughness and metallic per texel; col = clean paint"""
    T = np.array([SURF[i] for i in range(10)]); r, m = T[k, 0].copy(), T[k, 1].copy(); xr = L.NOSE_X-P[:, 0]; skin = k == S.SKIN
    r += skin*(.06*(noise(P, (1.8, .4, .4), 2)-.5))
    if name == 'a330_fuselage_body': i = skin & (np.abs(P[:, 2]-.95) < .25) & (np.abs(fn[:, 1]) > .5) & (col.max(1) < .30) & (P_.win_near(xr)[1] < .13); r[i] = .12
    if name == 'a330_fuselage_body' and '--all-windows' in S.args(): j, _ = P_.win_near(xr); i = skin & (np.abs(fn[:, 1]) > .25) & (P_.box(xr-np.array(P_.WIN)[j], P[:, 2]-np.interp(xr, *zip(*P_.WIN_Z)), *P_.WIN_HALF, .10) < 0); r[i] = .12      # every window glossy: the map fits all liveries
    elif 'wing_panel' in name: f, ch = P_.wing_f(P); q = P_.slat_metal(P, fn, f, ch, px); r += (.33-r)*q; m += (.6-m)*q
    elif '_cowl' in name: a, _ = P_.cowl_coords(P); q = skin*np.maximum(soft(.32-a, px), soft(xr-24.86, px)); r += (.33-r)*q; m += (.6-m)*q
    elif 'core' in name: q = (xr < 20.6) & (col.max(1) < .4) & (col.max(1) > .2); r[q] = .38; m[q] = .7
    elif 'turbine' in name: r[:] = .4
    elif 'ruddervator' in name: r[:] = .5
    elif 'sealplate' in name: m[:] = .5; r[:] = .40
    elif 'antennas' in name: r[:] = .4
    return r, m


def bake_ao(parts, res, samples):
    """AO per set. Passes into the same images: aircraft without gear and moving boom parts; gear doors closed, legs away;
    legs and wheels down, no doors; boom shell alone; tube and ruddervators alone (the boom type uncovers the tail cone and the tube: no shadow of the stowed boom may be baked in)."""
    sc = bpy.context.scene; device(sc); sc.cycles.samples = samples; w = bpy.data.worlds.new('_ao'); old = sc.world; sc.world = w; w.light_settings.distance = AO_REACH; vis = [p.o for p in parts]; im = {}
    for key in S.SETS:
        nt = bpy.data.materials[key].node_tree; i = bpy.data.images.new('_ao_'+key, res, res, alpha=False, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; im[key] = (i, n, nt)
        for q in nt.nodes: q.select = False
        n.select = True; nt.nodes.active = n
    hide = {o: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in vis: o.hide_render = True
    gear = [o for o in vis if o.name.startswith('a330_gear')]; doors = [o for o in gear if S.is_door(o.name) or 'legdoor' in o.name]; legs = [o for o in gear if o not in doors]; boom = [o for o in vis if S.swings(o.name)]; blades = [o for o in boom if 'ruddervator' in o.name]; tube = [o for o in boom if 'boomtube' in o.name]; shell = [o for o in boom if o not in blades+tube]; air = [o for o in vis if o not in gear+boom]
    for step, (fr, now, off) in enumerate(((100, air, gear+boom), (100, doors, legs+boom), (200, legs, doors), (100, shell, air+gear+blades+tube), (100, blades+tube, air+gear+shell))):
        S.frame(fr)
        for o in vis: o.hide_render = o in off
        for o in bpy.data.objects: o.select_set(False)
        for o in now: o.select_set(True)
        bpy.context.view_layer.objects.active = now[0]; bpy.ops.object.bake(type='AO', use_clear=step == 0, margin=2); S.say('AO pass', step)
    for o, h in hide.items(): o.hide_render = h
    out = {}
    for key, (i, n, nt) in im.items(): a = np.empty(res*res*4, np.float32); i.pixels.foreach_get(a); out[key] = np.clip(a.reshape(res, res, 4)[..., 0], 0, 1); nt.nodes.remove(n); bpy.data.images.remove(i)
    sc.world = old; bpy.data.worlds.remove(w); S.frame(100); return out


def device(sc):
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    if '--gpu' in S.args():
        try:
            pr = bpy.context.preferences.addons['cycles'].preferences
            for kind in ('OPTIX', 'CUDA'):
                try: pr.compute_device_type = kind
                except TypeError: continue
                pr.refresh_devices() if hasattr(pr, 'refresh_devices') else pr.get_devices(); hit = [d for d in pr.devices if d.type == kind]
                if hit:
                    for d in pr.devices: d.use = d.type == kind
                    sc.cycles.device = 'GPU'; S.say('Cycles device', kind); return
        except Exception as e: S.say('GPU setup failed', repr(e))
    S.say('Cycles device CPU')


def look(a, pix, size):
    """bilinear AO at the texels `pix` of an atlas `size` wide"""
    n = a.shape[0]; row, col = np.divmod(pix, size); fy, fx = (row+.5)*n/size-.5, (col+.5)*n/size-.5; j, i = np.clip(np.floor(fy).astype(int), 0, n-2), np.clip(np.floor(fx).astype(int), 0, n-2); u, v = np.clip(fx-i, 0, 1), np.clip(fy-j, 0, 1)
    return ((a[j, i]*(1-u)+a[j, i+1]*u)*(1-v)+(a[j+1, i]*(1-u)+a[j+1, i+1]*u)*v).astype(np.float32)


def nodes(key, nm, rm):
    """image nodes NM and ROUGHMET (made after the base color node), linked for renders; the export stage reads the node names"""
    nt = bpy.data.materials[key].node_tree; N, K = nt.nodes, nt.links; pb = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    for n in [n for n in N if n.name in ('NM', 'ROUGHMET') or n.name.startswith('R_')]: N.remove(n)
    uv = next((n for n in N if n.type == 'UVMAP'), None) or N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def new(kind, name, x, y): n = N.new(kind); n.name = n.label = name; n.location = (x, y); return n
    a, b = new('ShaderNodeTexImage', 'NM', -900, -350), new('ShaderNodeTexImage', 'ROUGHMET', -900, -50); a.image, b.image = nm, rm
    for n in (a, b): K.new(uv.outputs['UV'], n.inputs['Vector'])
    s = new('ShaderNodeSeparateColor', 'R_split_rm', -600, -50); K.new(b.outputs['Color'], s.inputs[0]); K.new(s.outputs[1], pb.inputs['Roughness']); K.new(s.outputs[2], pb.inputs['Metallic'])
    s = new('ShaderNodeSeparateColor', 'R_split_nm', -600, -350); i = new('ShaderNodeMath', 'R_green_up', -430, -350); i.operation = 'SUBTRACT'; i.inputs[0].default_value = 1; c = new('ShaderNodeCombineColor', 'R_join_nm', -260, -350); m = new('ShaderNodeNormalMap', 'R_normal', -90, -350); m.uv_map = 'UVMap'
    K.new(a.outputs['Color'], s.inputs[0]); K.new(s.outputs[1], i.inputs[1]); K.new(s.outputs[0], c.inputs[0]); K.new(i.outputs[0], c.inputs[1]); K.new(s.outputs[2], c.inputs[2]); K.new(c.outputs[0], m.inputs['Color']); K.new(m.outputs[0], pb.inputs['Normal'])


def main():
    lv = S.livery(); more = lv != 'rcaf'; tag = lv+'_' if more else ''
    P_.windows(P_)
    if lv == 'raaf': import paint_raaf; paint_raaf.setup(P_)
    out = S.opt('--out'); sc = S.scale(); S.frame(100); parts = [S.Part(o) for o in S.visual()]; cls = S.classify(parts); aof = os.path.join(out, 'base', 'ao.npz')
    if '--reuse-ao' in S.args() and os.path.exists(aof): AO = dict(np.load(aof))
    else: AO = bake_ao(parts, AO_RES, int(S.opt('--ao-samples', 96))); np.savez(aof, **AO)
    for key, cfg in S.SETS.items():
        mine = [p for p in parts if S.set_of(p.name) == key]; size, ms = round(cfg['size']*sc), round(cfg['msize']*sc); base = S.load_png(os.path.join(out, 'base', cfg['img']+'.png')).reshape(-1, 4)[:, :3]
        if len(base) != size*size: S.die('base color has another size: run paint_a330.py with the same --scale')
        for res, what in {size: 'c', ms: 'm'}.items() if size != ms else ((size, 'cm'),):
            if more:
                if 'c' not in what: continue
                what = 'c'
            R = S.Raster(mine, res); n = len(R.pix); ao = look(AO[key], R.pix, res); mult = np.ones(n, np.float32); H, rough, metal = (np.zeros(n, np.float32) for _ in range(3)); dens = np.ones(n, np.float32)
            clean = base[R.pix] if res == size else base.reshape(size, size, 3)[(R.pix//res)*(size//res)+size//res//2, (R.pix % res)*(size//res)+size//res//2]
            mark = np.load(os.path.join(out, 'base', f'mark_{tag}{key}.npy')) if res == size else None
            if mark is not None and len(mark) != n: S.die('mark file does not fit this atlas: run paint_a330.py again')
            for p, m, t, w in R.slices():
                P = R.pos(p, t, w); f = p.tf[t]; fn = p.tn[t]; k = cls[p.name]['kind'][f]; a, b, *_ = p.singular(p.uv()); px = 1/(np.sqrt(a*b)*res)[t]; o = cls[p.name]['outer'][f]
                if S.is_door(p.name): ao[m] = np.where(o, ao[m], np.maximum(ao[m], .75))      # insides are seen open
                ln, fa, st = lines(p.name, P, fn, k, px, o); H[m] = -.0016*ln-.0008*fa; dens[m] = px
                if mark is not None: q = np.where(mark[m], .35, 1.); mult[m] = (1-INK*ln*q)*(1-INK_FAST*fa*q)*(1-st)*(1+(k == S.SKIN)*(.018*(noise(P, (2.6, .5, .5))-.5)+.010*(noise(P, (.6, .09, .09), 1)-.5)))
                if 'm' in what: rough[m], metal[m] = finish(p.name, P, fn, k, px, clean[m]); rough[m] += .10*st+.08*ln
            src = S.grow(R.own, res, 16 if res > 2048 else 10); have = src >= 0; inv = np.zeros(res*res, np.int32); inv[R.pix] = np.arange(n); full = inv[src]
            if 'c' in what:
                mult *= 1-AO_INK*(1-ao)**1.2; print('DETAIL', key, 'mean AO %.3f, multiplier mean %.3f min %.3f' % (ao.mean(), mult.mean(), mult.min()))
                im = S.save_png(os.path.join(out, cfg['img']+'.png'), cfg['img'], np.where(have[:, None], base*mult[full][:, None], base), res); S.base_node(key).image = im
            if 'm' in what:
                I = np.where(have, H[full], 0).reshape(res, res); gx, gy = np.zeros_like(I), np.zeros_like(I); gx[:, 1:-1] = (I[:, 2:]-I[:, :-2])/2; gy[1:-1] = (I[2:]-I[:-2])/2; d = np.where(have, dens[full], 1).reshape(res, res); own = (R.own >= 0).reshape(res, res)
                N = np.stack([-gx/d, gy/d, np.ones_like(I)], -1); N[~own] = (0, 0, 1); N /= np.linalg.norm(N, axis=-1, keepdims=True)      # image rows run up (+V): DirectX green = -(-dH/dV)
                if more:
                    f = cfg['maps'].replace('a330mrtt', 'a330mrtt_'+lv)+'_roughmet'; im = S.save_png(os.path.join(out, f+'.png'), f, np.where(have[:, None], np.column_stack((ao, rough, metal))[full], np.array([1, .45, 0], np.float32)), res, True); bpy.data.materials[key].node_tree.nodes['ROUGHMET'].image = im; S.say(key, res, 'own RoughMet'); continue
                nm = S.save_png(os.path.join(out, cfg['maps']+'_nm.png'), cfg['maps']+'_nm', N.reshape(-1, 3)*.5+.5, res, True)
                rm = S.save_png(os.path.join(out, cfg['maps']+'_roughmet.png'), cfg['maps']+'_roughmet', np.where(have[:, None], np.column_stack((ao, rough, metal))[full], np.array([1, .45, 0], np.float32)), res, True); nodes(key, nm, rm)
            S.say(key, res, what)
    if not more: S.save_blend(out)
    if S.opt('--save-as'): S.frame(200); os.makedirs(os.path.dirname(os.path.abspath(S.opt('--save-as'))), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(S.opt('--save-as')), relative_remap=True)
    S.say('DETAIL done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('detail_a330 failed')
