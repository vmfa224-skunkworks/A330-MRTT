# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, surface stage 1: UV layouts, layer `UVMap`, one 0..1 atlas per texture set (surf_a330.SETS), one material per set.
blender -b DIR/a330mrtt.blend -P stages/uv_a330.py -- --out DIR        -> DIR/a330mrtt.blend, DIR/uv_report.json
Marked seams + seams where the density class or the chart zone changes + seams by angle where an island stretches; density = class weight."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import surf_a330 as S
L = S.L
BAD = dict(aniso=1.30, area=1.45)                                  # 95th percentile stretch an island may have before it is cut again
SEE, LOW, HID = 1.5, .7, .35
TUBE = 2.2                                                         # inner boom tube: 6 cm chevron stripes
SIDE, AFT = 1.2, 1.35                                              # fuselage set: sides carry the lettering, aft and belly face the receiver
POD = 2.6                                                          # pods sit in the 2048 set: this puts them at the density of the wing underside above them
# long bodies are cut into charts, else a 58 m strip would set the scale of the whole atlas: stations clear of every marking
BODY_X = (16.6, 36.6); WING_Y = (14.6,); BOOM_X = (52.2,)


def weights(parts, cls):
    """per face density class"""
    trees = {p.name: p.bvh() for p in parts}; box = {p.name: (p.V.min(0), p.V.max(0)) for p in parts}; out = {}; d = Vector((.31, .17, .935)).normalized()
    def inside(tree, q):
        o = Vector(q); n = 0
        for _ in range(60):
            h, nr, _, _ = tree.ray_cast(o, d)
            if h is None: break
            n += 1 if nr.dot(d) > 0 else -1; o = h+d*1e-5
        return n > 0
    for p in parts:
        n = p.name; w = np.ones(p.nf); nz = p.fn[:, 2]; z = p.fc[:, 2]; kind = cls[n]['kind']; hid = np.zeros(p.nf, bool)
        if n == 'a330_fuselage_body': w[:] = SIDE; w[(p.xr > BODY_X[1]) & (z < 1.6)] = AFT; w[(nz < -.75)] = AFT; w[(nz > .8)] = LOW
        elif n.startswith('a330_wing'): w[:] = np.where(nz > .15, LOW, SEE)
        elif 'stab' in n or 'elevator' in n: w[:] = np.where(nz > .15, LOW, AFT)
        elif 'boomtube' in n: w[:] = TUBE
        elif 'boom' in n or 'ruddervator' in n: w[:] = AFT
        elif 'legdoor' in n or S.is_door(n): w[:] = SEE
        elif '_cowl' in n or '_engine' in n: w[:] = 1.2
        elif n.startswith('a330_gear'): w[:] = .75
        elif n.startswith('a330_pod'): w[:] = POD
        if 'tunnel' in n or 'lamps' in n: w[:] = 1
        if '_core_dark' in n: w[:] = .6
        if n.startswith('a330_fuselage') and '_dark' in n and 'ruddervator' not in n: w[:] = .8
        if 'seal' in n and n.startswith('a330_gear') or 'legbay' in n: w[:] = HID
        hid = kind == S.WELL
        if '_cowl' in n: r = np.hypot(p.fc[:, 1]-np.sign(p.fc[0, 1])*L.ENGINE['y'], z-L.ENGINE['axis_z']); hid |= (p.fn[:, 1]*(p.fc[:, 1]-np.sign(p.fc[0, 1])*L.ENGINE['y'])+nz*(z-L.ENGINE['axis_z']) < 0) & (p.xr > 18.6)
        me = p.o.data; near = [q for q in parts if q is not p and (box[q.name][0] < box[n][1]).all() and (box[q.name][1] > box[n][0]).all()]
        for i, f in enumerate(me.polygons):
            if hid[i] or 'boomtube' in n: continue                  # the tube hides in the shell only while the boom is stowed
            fc, fn = p.fc[i], p.fn[i]
            for q in near:                                          # wholly inside another solid
                lo, hi = box[q.name]
                if (fc < lo).any() or (fc > hi).any(): continue
                if inside(trees[q.name], fc+fn*.002) and all(inside(trees[q.name], p.V[v]*.98+fc*.02) for v in f.vertices): hid[i] = True; break
        w[hid] = np.minimum(w[hid], HID); out[n] = w
    return out


def zones(p):
    """chart zones: a seam wherever the label changes"""
    n = p.name; x = p.xr; ay = np.abs(p.fc[:, 1])
    if n == 'a330_fuselage_body': return np.searchsorted(BODY_X, x)
    if n.startswith('a330_wing_panel'): return np.searchsorted(WING_Y, ay)
    if n == 'a330_fuselage_boom':                                   # left / right halves, knuckle, inside of the mouth: a closed skin unwrapped in one piece would lie on itself
        s, t = S.boom_st(p.fc); T = L.R('boom.shell_stations'); m = np.interp(s, [q['s'] for q in T], [(q['top']+q['bot'])/2 for q in T]); _, nt = S.boom_st(p.fn+np.array(L.P(L.R('boom.hinge')['x'], 0, L.R('boom.hinge')['z'])))
        return np.searchsorted(BOOM_X, x)+4*(p.fc[:, 1] > 0)+8*((s > T[-1]['s']-.60) & (p.fn[:, 1]*p.fc[:, 1]+nt*(t-m) < 0))+16*(s < 0)
    return np.zeros(p.nf, int)


def border(p, lab, s):
    for e, fs in p.edges().items():
        if len(fs) == 2 and lab[fs[0]] != lab[fs[1]]: s[e] = True
    return s


def put(p, s): p.o.data.edges.foreach_set('use_seam', s)


def tidy(p, w):
    """no confetti: inside an island, patches of one class smaller than 0.3 m2 or 6 % take the island's main class; the rest get a seam"""
    z = zones(p); cut = border(p, z, p.seams()); isl = p.comps(cut); w = w.copy(); ia = np.bincount(isl, p.fa)
    for _ in range(3):
        g = p.comps(border(p, w, cut.copy())); ga = np.bincount(g, p.fa); main = np.zeros(len(ia))
        for k in range(len(ia)): m = isl == k; u = np.unique(w[m]); main[k] = u[np.argmax([p.fa[m & (w == q)].sum() for q in u])]
        small = (ga[g] < .3) | (ga[g] < .06*ia[isl]); w = np.where(small, main[isl], w)
    put(p, border(p, w, cut)); return w


def select(parts):
    for o in bpy.data.objects: o.select_set(False)
    for p in parts: p.o.hide_set(False); p.o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0].o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')


def unwrap(parts):
    select(parts); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, correct_aspect=False, margin=0); bpy.ops.object.mode_set(mode='OBJECT')


def pct(v, w, q): o = np.argsort(v); c = np.cumsum(w[o]); return v[o][min(np.searchsorted(c, q*c[-1]), len(o)-1)]


def stretch(p, isl, uv):
    """per island (95th percentile anisotropy, 95 / 5 percentile length scale, flipped share)"""
    a, b, _, _, det = p.singular(uv); it = isl[p.tf]; out = {}
    for k in np.unique(it):
        m = (it == k) & (p.ta > 1e-9)
        if not m.any(): out[k] = (1, 1, 0); continue
        an, ar, w = a[m]/np.maximum(b[m], 1e-12), a[m]*b[m], p.ta[m]; s = np.sign(np.sum(det[m])); out[k] = (pct(an, w, .95), math.sqrt(pct(ar, w, .95)/max(pct(ar, w, .05), 1e-12)), float(w[det[m]*s < 0].sum()/w.sum()))
    return out


def recut(p, isl, bad, ang):
    """seams by rule inside the islands `bad`: edges that fold more than `ang` degrees"""
    s = p.seams()
    for e, fs in p.edges().items():
        if len(fs) == 2 and isl[fs[0]] in bad and np.dot(p.fn[fs[0]], p.fn[fs[1]]) < math.cos(math.radians(ang)): s[e] = True
    put(p, s)


def charts(p, isl, bad):
    """last resort for what is still stretched: faces grouped by the nearest of 6 axis directions of the island's own frame"""
    lab = np.full(p.nf, -1)
    for k in bad:
        m = isl == k; C = (p.fn[m]*p.fa[m][:, None]).T@p.fn[m]; _, E = np.linalg.eigh(C); d = p.fn[m]@E; j = np.argmax(np.abs(d), 1); lab[m] = 2*j+(d[np.arange(len(j)), j] > 0)
    s = p.seams()
    for e, fs in p.edges().items():
        if len(fs) == 2 and min(lab[fs[0]], lab[fs[1]]) >= 0 and lab[fs[0]] != lab[fs[1]]: s[e] = True
    put(p, s)


def lay(p, isl, w, uv):
    """scale islands to world size x weight and turn them so that aircraft X runs along U or V (else the tightest box)"""
    it = isl[p.tf]; _, _, Pu, Pv, det = p.singular(uv); lf = np.empty(len(p.o.data.loops), int); lf[p.tl.ravel()] = np.repeat(it, 3)
    for k in np.unique(it):
        m = it == k; A = p.ta[m].sum(); a = np.abs(det[m]).sum()/2; li = lf == k; q = uv[li]
        if a < 1e-14: S.die(f'{p.name}: island without UV area')
        s = math.sqrt(A/a)*w[isl == k][0]; gx = np.array([(Pu[m, 0]*np.abs(det[m])).sum(), (Pv[m, 0]*np.abs(det[m])).sum()]); g = np.linalg.norm(gx)/np.abs(det[m]).sum()*math.sqrt(a/A)
        if g > .5 and not p.name.startswith('a330_wing_panel'): th = -math.atan2(gx[1], gx[0])
        else:
            best = None
            for d in range(0, 90, 2):
                r = math.radians(d); R = np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]]); e = np.ptp(q@R.T, axis=0); best = min(best or (9e9, 0), (e[0]*e[1], r))
            th = best[1]
        R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]); uv[li] = (q-q.mean(0))@R.T*s*.02
    return uv


def atlas(k, parts, W, rep):
    cfg = S.SETS[k]; size = cfg['size']; pad = S.PAD[size]
    for step, ang in enumerate((55, 35, 22, None, 0)):
        unwrap(parts); left = 0; worst = []
        for p in parts:
            isl = p.comps(p.seams()); st = stretch(p, isl, p.uv()); ar = np.bincount(isl, p.fa); bad = [q for q, (an, a, fl) in st.items() if an > BAD['aniso'] or a > BAD['area'] or fl > .001]; left += len(bad)
            worst += [(*(round(float(v), 2) for v in st[q]), round(float(ar[q]), 2), p.name) for q in bad]
            if bad and ang: recut(p, isl, bad, ang)
            elif bad and ang is None: charts(p, isl, bad)
        worst.sort(key=lambda w: -w[3]); S.say(k, 'unwrap pass', step, 'stretched islands', left, worst[:5])
        if not left: break
    n_isl = 0
    for p in parts: isl = p.comps(p.seams()); n_isl += int(isl.max()+1); p.set_uv(lay(p, isl, W[p.name], p.uv()))
    select(parts); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=(pad+1.5)/size, shape_method='CONCAVE', merge_overlap=False)
    bpy.ops.object.mode_set(mode='OBJECT'); S.say(k, 'packed', n_isl, 'islands')
    R = S.Raster(parts, size); ids = np.full(size*size, -1, np.int32); base = 0; tot = {}; An, Ar, Wt = [], [], []; lo, hi = 9, -9; per = {}
    for p, m, t, w in R.slices(): isl = p.comps(p.seams()); ids[R.pix[m]] = base+isl[p.tf[t]]; base += isl.max()+1
    for p in parts:
        uv = p.uv(); lo, hi = min(lo, uv.min()), max(hi, uv.max()); a, b, *_ = p.singular(uv); ok = p.ta > 1e-9; g = np.sqrt(a*b)*size; f = W[p.name][p.tf]; An.append((a/b)[ok]); Ar.append((g/f)[ok]); Wt.append(p.ta[ok])
        for q in np.unique(f): j = ok & (f == q); x = tot.setdefault(float(q), [0, 0]); x[0] += p.ta[j].sum(); x[1] += (g*p.ta)[j].sum()
        per[p.name] = round(float((g*p.ta)[ok].sum()/p.ta[ok].sum()), 1)
    An, Ar, Wt = map(np.concatenate, (An, Ar, Wt)); I = ids.reshape(size, size); touch = 0
    for dy in range(0, pad+1):
        for dx in range(-pad, pad+1):
            if (dy, dx) <= (0, 0) or dx*dx+dy*dy >= pad*pad: continue
            A = I[:size-dy, max(0, -dx):size-max(0, dx)]; B = I[dy:, max(0, dx):size+min(0, dx)]; touch += int(((A >= 0) & (B >= 0) & (A != B)).sum())
    rep[k] = dict(size=size, pad=pad, objects=len(parts), triangles=int(R.off[-1]), islands=n_isl, fill=round(len(R.pix)/size**2, 3), texels_per_meter={str(q): round(v[1]/v[0], 1) for q, v in sorted(tot.items())}, area_m2={str(q): round(v[0], 1) for q, v in sorted(tot.items())},
                  stretch_aniso={q: round(float(pct(An, Wt, v)), 3) for q, v in (('p50', .5), ('p95', .95), ('p99', .99))}, density_p5_p95=[round(float(pct(Ar, Wt, v)), 1) for v in (.05, .95)], overlap_texels=R.twice, overlap_objects={f'{a} / {b}': v for (a, b), v in R.pairs.items()},
                  texel_pairs_closer_than_pad=touch, texels_per_meter_by_object=per)
    print('UV REPORT', k, json.dumps({q: v for q, v in rep[k].items() if q != 'texels_per_meter_by_object'}))
    if R.twice > 3000: print('UV WARNING', k, R.twice, 'texels lie on each other', rep[k]['overlap_objects'])
    if lo < 0 or hi > 1: S.die('UVs outside 0..1')


def main():
    out = S.opt('--out'); os.makedirs(out, exist_ok=True); S.frame(100); vis = S.visual()
    for o in vis:
        if o.data.users > 1: S.die(f'{o.name}: shared mesh data')
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.data.uv_layers.active = o.data.uv_layers['UVMap']
    parts = [S.Part(o) for o in vis]; S.materials(parts); cls = S.classify(parts); S.say('objects', len(parts)); W = weights(parts, cls); S.say('weights'); rep = {}
    for p in parts: W[p.name] = tidy(p, W[p.name])
    for k in S.SETS: atlas(k, [p for p in parts if S.set_of(p.name) == k], W, rep)
    json.dump(rep, open(os.path.join(out, 'uv_report.json'), 'w'), indent=1, default=float); S.save_blend(out); S.say('UV done')


if __name__ == '__main__':
    try: main()
    except Exception: import traceback; traceback.print_exc(); S.die('uv_a330 failed')
