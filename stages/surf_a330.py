# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Shared tools of the three surface stages (uv_a330, paint_a330, detail_a330). Numpy + Blender only, Blender 4.5 and 5.x, CPU.
Everything works from object names, face attributes, world positions, islands
and seams, never from vertex or face numbers. Every UV triangle is rasterized once (Raster); colors are computed per texel from the world position,
so markings and lines do not care about islands or about which set they fall on.
Paint pose = "flight": frame 100 (gear values 0: doors closed) for everything that is not gear; gear parts take their own shape, no position."""
import sys, os, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for _p in (HERE, ROOT, ROOT+'/tools', ROOT+'/parts'):
    if _p not in sys.path: sys.path.insert(0, _p)
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import layout as L

# ---- texture sets: material -> image stem, base color size, size of normal map and RoughMet, object name prefixes
SETS = {
    'Airframe':      dict(img='a330mrtt_rcaf_gray',      maps='a330mrtt',      size=4096, msize=2048, pre=('a330_fuselage', 'a330_tail')),
    'Airframe_wing': dict(img='a330mrtt_rcaf_gray_wing', maps='a330mrtt_wing', size=4096, msize=2048, pre=('a330_wing',)),
    'Airframe_eng':  dict(img='a330mrtt_rcaf_gray_eng',  maps='a330mrtt_eng',  size=2048, msize=2048, pre=('a330_engine', 'a330_pod', 'a330_gear')),
}
PAD = {4096: 8, 2048: 6}                                           # texels between islands at the full size
SKIN, WELL, DARK, METAL, LIGHT, WHITE, STEEL, GLASS, DUCT, TIRE = range(10)
T0 = time.time()


def say(*a): print('SURF %6.1f s ' % (time.time()-T0), *a, flush=True)
def die(t): print('SURF ERROR', t); sys.stdout.flush(); os._exit(3)     # an exception leaves blender -b with exit code 0
def args(): return sys.argv[sys.argv.index('--')+1:]
def opt(k, d=None): A = args(); return A[A.index(k)+1] if k in A else d
LIVERIES = {'rcaf_330003': 'rcaf', 'raaf_a39_002': 'raaf'}           # first = default = the one whose pictures sit on the materials


def livery():
    """short name of --livery; the image names of SETS follow it. Another livery than the default writes picture files only and leaves the blend alone"""
    k = opt('--livery', 'rcaf_330003')
    if k not in LIVERIES: die(f'no livery {k}: have {list(LIVERIES)}')
    n = LIVERIES[k]
    for s in SETS.values(): s['img'] = s['img'].replace('a330mrtt_rcaf_gray', f'a330mrtt_{n}_gray')
    return n


def scale(): return float(opt('--scale', 1))                       # 0.5 = half-size textures for quick looks; the same value in all three stages


def set_of(name):
    for k, s in SETS.items():
        if name.startswith(s['pre']): return k
    die(f'{name}: belongs to no texture set (surf_a330.SETS)')


def visual():
    """painted meshes in name order: a330_* with one of our materials. Collision shells, hoses, lights have other names or materials."""
    ok = set(SETS); v = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('a330_') and o.data.polygons and any(s.material and s.material.name in ok for s in o.material_slots)]
    if not v: die('no mesh with material '+L.MATERIAL)
    for o in v: set_of(o.name)
    return sorted(v, key=lambda o: o.name)


def frame(f): bpy.context.scene.frame_set(f); bpy.context.view_layer.update()


def materials(parts):
    """one material per set (copies of `Airframe`), given to the objects by name"""
    m0 = bpy.data.materials.get(L.MATERIAL) or die('no material '+L.MATERIAL)
    for k in SETS:
        if k not in bpy.data.materials: m = m0.copy(); m.name = k
        base_node(k)
    for p in parts:
        me = p.o.data; m = bpy.data.materials[set_of(p.name)]
        if len(me.materials) != 1: me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), np.int32))
        else: me.materials[0] = m


def base_node(k):
    """the image node that feeds Base Color; made when the material has none (first image node of the tree)"""
    nt = bpy.data.materials[k].node_tree; pb = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); lk = pb.inputs['Base Color'].links
    if lk and lk[0].from_node.type == 'TEX_IMAGE': return lk[0].from_node
    n = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.name not in ('NM', 'ROUGHMET')), None) or nt.nodes.new('ShaderNodeTexImage'); n.name = n.label = 'BASE'; n.location = (-900, 300)
    uv = next((q for q in nt.nodes if q.type == 'UVMAP'), None) or nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; uv.location = (-1200, 0)
    nt.links.new(uv.outputs['UV'], n.inputs['Vector']); nt.links.new(n.outputs['Color'], pb.inputs['Base Color']); return n


class Part:
    """one object as arrays in world space (at the current frame)"""
    def __init__(s, o):
        s.o, s.name, me = o, o.name, o.data; M = np.array(o.matrix_world); n = len(me.vertices); c = np.empty(n*3); me.vertices.foreach_get('co', c)
        s.V = c.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; me.calc_loop_triangles(); k = len(me.loop_triangles)
        a = np.empty(k*3, np.int32); me.loop_triangles.foreach_get('vertices', a); s.tv = a.reshape(-1, 3)
        a = np.empty(k*3, np.int32); me.loop_triangles.foreach_get('loops', a); s.tl = a.reshape(-1, 3)
        s.tf = np.empty(k, np.int32); me.loop_triangles.foreach_get('polygon_index', s.tf); s.nf = len(me.polygons)
        a = np.empty(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', a); s.N = a.reshape(-1, 3)@np.linalg.inv(M[:3, :3])
        p = s.V[s.tv]; cr = np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]); s.ta = np.linalg.norm(cr, axis=1)/2; s.tn = cr/np.maximum(s.ta*2, 1e-15)[:, None]
        w = np.bincount(s.tf, s.ta, s.nf); s.fa = w; q = np.maximum(w, 1e-15)[:, None]
        s.fn = np.stack([np.bincount(s.tf, s.tn[:, i]*s.ta, s.nf) for i in range(3)], 1)/q; s.fc = np.stack([np.bincount(s.tf, p[:, :, i].mean(1)*s.ta, s.nf) for i in range(3)], 1)/q
        s.fn /= np.maximum(np.linalg.norm(s.fn, axis=1), 1e-9)[:, None]
        s.xr = L.NOSE_X-s.fc[:, 0]                                 # station of each face, meters aft of the nose

    def uv(s):
        u = s.o.data.uv_layers.get('UVMap') or die(s.name+': no UVMap, run uv_a330.py first'); a = np.empty(len(s.o.data.loops)*2, np.float32); u.data.foreach_get('uv', a); return a.reshape(-1, 2).astype(np.float64)

    def set_uv(s, a): s.o.data.uv_layers['UVMap'].data.foreach_set('uv', a.astype(np.float32).ravel()); s.o.data.update()
    def bvh(s): return BVHTree.FromPolygons([Vector(v) for v in s.V], [tuple(int(i) for i in t) for t in s.tv])

    def edges(s):
        """[(edge, face a, face b)] of edges between two faces"""
        me = s.o.data; ef = {}
        for f in me.polygons:
            for e in f.loop_indices: ef.setdefault(me.loops[e].edge_index, []).append(f.index)
        return ef

    def comps(s, cut):
        """face -> component; edges for which cut[edge] is set separate faces"""
        ef = s.edges(); up = list(range(s.nf))
        def find(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for e, fs in ef.items():
            if not cut[e]:
                for g in fs[1:]: up[find(fs[0])] = find(g)
        _, out = np.unique([find(i) for i in range(s.nf)], return_inverse=True); return out

    def seams(s): a = np.zeros(len(s.o.data.edges), bool); s.o.data.edges.foreach_get('use_seam', a); return a
    def shells(s): return s.comps(np.zeros(len(s.o.data.edges), bool))

    def singular(s, uv):
        """per triangle: (largest, smallest) UV scale, UV units per meter, and d(world)/dU, d(world)/dV"""
        p = s.V[s.tv]; q = uv[s.tl]; e1, e2 = p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]; f1, f2 = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]
        det = f1[:, 0]*f2[:, 1]-f1[:, 1]*f2[:, 0]; d = np.where(np.abs(det) < 1e-18, 1e-18, det)[:, None]
        Pu = (e1*f2[:, 1:2]-e2*f1[:, 1:2])/d; Pv = (e2*f1[:, 0:1]-e1*f2[:, 0:1])/d
        a, b, c = (Pu*Pu).sum(1), (Pu*Pv).sum(1), (Pv*Pv).sum(1); r = np.sqrt(((a-c)/2)**2+b*b); hi, lo = np.sqrt((a+c)/2+r), np.sqrt(np.maximum((a+c)/2-r, 1e-30))
        return 1/lo, 1/hi, Pu, Pv, det


def attr(o, name):
    a = o.data.attributes.get(name)
    if not a or a.domain != 'FACE': return np.zeros(len(o.data.polygons), bool)
    v = np.zeros(len(o.data.polygons), np.int32); a.data.foreach_get('value', v); return v > 0


_skin = None
def hull():
    """BVH of the uncut fuselage skin (part_fuselage.skin): tells door outsides and well walls from the skin"""
    global _skin
    if _skin is None:
        import part_fuselage as F, rlib as R
        b = F.skin(); _skin = R.bvh(b); b.free()
    return _skin


def depth(P):
    """meters inside the uncut skin (negative = outside), per point"""
    t = hull(); d = np.empty(len(P))
    for i, c in enumerate(P): q, n, _, _ = t.find_nearest(Vector(c)); d[i] = -(Vector(c)-q).dot(n)
    return d


def boom_st(P):
    """(s, t) of points in the boom's own frame: meters aft of the pivot along the stowed boom, meters above its axis (layout.BOOM)"""
    h, a = L.R('boom.hinge'), math.radians(L.R('boom.stowed_angle_deg')); q = P-np.array(L.P(h['x'], 0, h['z'])); return q@np.array((-math.cos(a), 0, math.sin(a))), q@np.array((math.sin(a), 0, math.cos(a)))


def tube_d(P): return L.BOOM_RIG['shell_length']-boom_st(P)[0]      # inner tube: meters forward of the nozzle's end, the measure of part_fuselage.TUBE_BANDS (stowed pose)
def is_pane(n): return n.startswith('a330_fuselage_pdl')          # panes of the pilot director lights
def swings(n): return n.startswith(('a330_fuselage_ruddervator', 'a330_fuselage_boom')) and 'housing' not in n      # parts that leave their stowed place in the boom type


def is_door(n): return n.startswith('a330_gear_door')


GAP = .026
def in_gap(c, p, t, w, kind):
    """per texel: well or door-rim surface less than GAP below the skin"""
    return np.zeros(len(t), bool) if c['gap'] is None else (kind == WELL) & ((c['gap'][p.tv[t]]*w).sum(1) < GAP)


def classify(parts):
    """name -> dict(kind per face, outer = faces of gear doors that ARE the skin when closed). Call it at frame 100 (doors closed)."""
    out = {}
    for p in parts:
        n = p.name; k = np.zeros(p.nf, int); x, y, z = p.fc.T; ay = np.abs(y); xr = p.xr; outer = np.zeros(p.nf, bool)
        if n == 'a330_fuselage_body':
            near = (ay < 3.3) & (z < .6) & ((xr > 3.9) & (xr < 7.45) | (xr > 26.6) & (xr < 30.9)); i = np.nonzero(near)[0]; d = depth(p.fc[i]); k[i[d > .02]] = WELL
            i = np.nonzero(xr > 57.0)[0]; k[i[depth(p.fc[i]) > .006]] = STEEL
        elif 'glass' in n or is_pane(n): k[:] = GLASS
        elif n == 'a330_fuselage_boomtube': d = tube_d(p.fc); k[:] = WHITE; k[(d < .368) | (d > .525) & (d < .84)] = METAL      # nozzle, ball joint and neck bare; the bands are paint_a330.paint_tube
        elif 'antennas' in n: k[:] = DARK; k[z > 2.5] = WHITE; k[(z < 0) & (xr > 32) & (xr < 33.5)] = WHITE       # crown blades and one belly blade are white on 330003
        elif n == 'a330_fuselage_fairings': k[(z > 2.75) & (ay < .9)] = WHITE                                   # satcom dome
        elif 'sealplate' in n: k[:] = LIGHT
        elif n == 'a330_fuselage_boom':                            # inside of the open mouth: dark like its lining, the lip stays gray
            s, t = boom_st(p.fc); T = L.R('boom.shell_stations'); m = np.interp(s, [q['s'] for q in T], [(q['top']+q['bot'])/2 for q in T]); _, nt = boom_st(p.fn+np.array(L.P(L.R('boom.hinge')['x'], 0, L.R('boom.hinge')['z'])))
            k[(s > T[-1]['s']-.60) & (p.fn[:, 1]*y+nt*(t-m) < -.35*np.hypot(y, t-m))] = DARK
        elif '_tire' in n: k[:] = TIRE
        elif '_dark' in n: k[:] = DARK
        elif is_door(n):
            i = np.arange(p.nf); d = depth(p.fc); t = hull(); f = np.array([t.find_nearest(Vector(c))[1].dot(Vector(m)) for c, m in zip(p.fc, p.fn)]); outer = (np.abs(d) < .004) & (f > .9); k[:] = WELL; k[outer] = SKIN
        elif 'legdoor' in n: outer = p.fn[:, 2] < -.5; k[:] = np.where(p.fn[:, 2] > .5, WELL, SKIN)
        elif n.startswith('a330_gear'): k[:] = LIGHT
        elif '_cowl' in n: k[attr(p.o, 'paint_dark')] = DARK
        gap = None                                                 # door rims and the first GAP meters of the well walls: dark, else every closed door gets a pale outline
        if n == 'a330_fuselage_body' or is_door(n):
            v = np.unique(p.tv[(k == WELL)[p.tf]]); gap = np.full(len(p.V), 9.); gap[v] = depth(p.V[v])
        out[n] = dict(kind=k, outer=outer, gap=gap)
    return out


# ------------------------------------------------------------------ texels
class Raster:
    """covered texels of one set's atlas: pix (flat index), tri (global triangle), bary; twice = texels hit by two triangles' interiors"""
    def __init__(s, parts, S):
        s.S = S; s.parts = parts; s.off = np.cumsum([0]+[len(p.tv) for p in parts]); own = np.full(S*S, -1, np.int32); s.twice = 0; s.pairs = {}; bw = np.zeros((S*S, 2), np.float32); base = 0
        for p in parts:
            T = p.uv()[p.tl]*S-.5; lo = np.maximum(np.ceil(T.min(1)-1e-6).astype(int), 0); hi = np.minimum(np.floor(T.max(1)+1e-6).astype(int), S-1)
            A = T[:, 0]; e1, e2 = T[:, 1]-A, T[:, 2]-A; D = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
            for t in np.nonzero((hi >= lo).all(1) & (np.abs(D) > 1e-12))[0]:
                x = np.arange(lo[t, 0], hi[t, 0]+1); y = np.arange(lo[t, 1], hi[t, 1]+1)[:, None]; dx, dy = x-A[t, 0], y-A[t, 1]
                b = (dx*e2[t, 1]-dy*e2[t, 0])/D[t]; c = (dy*e1[t, 0]-dx*e1[t, 1])/D[t]; m = (b >= -1e-7) & (c >= -1e-7) & (b+c <= 1+1e-7)
                if not m.any(): continue
                i = (y*S+x)[m]; bb, cc = b[m], c[m]; old = own[i] >= 0
                if old.any():
                    q = old & (bb > .02) & (cc > .02) & (bb+cc < .98); s.twice += int(q.sum())
                    for k in own[i[q]]: k = (parts[np.searchsorted(s.off, k, 'right')-1].name, p.name); s.pairs[k] = s.pairs.get(k, 0)+1
                own[i] = base+t; bw[i, 0] = bb; bw[i, 1] = cc
            base += len(p.tv)
        s.own = own; s.pix = np.nonzero(own >= 0)[0]; s.tri = own[s.pix]; s.b = bw[s.pix]; s.part = np.searchsorted(s.off, s.tri, 'right')-1

    def slices(s):
        """(part, selection of covered texels, local triangle, weights of the three corners)"""
        for k, p in enumerate(s.parts):
            m = np.nonzero(s.part == k)[0]
            if len(m): b = s.b[m]; yield p, m, s.tri[m]-s.off[k], np.column_stack((1-b[:, 0]-b[:, 1], b))

    def pos(s, p, t, w): return np.einsum('ij,ijk->ik', w, p.V[p.tv[t]])
    def nrm(s, p, t, w): n = np.einsum('ij,ijk->ik', w, p.N[p.tl[t]]); return n/np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


def grow(own, S, steps):
    """nearest covered texel for the empty ones, `steps` texels far (4-neighbors): returns the source index image"""
    src = np.where(own >= 0, np.arange(S*S), -1).reshape(S, S)
    for k in range(steps):
        new = src.copy()
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(src, d, ax); e = [slice(None)]*2; e[ax] = 0 if d == 1 else -1; r[tuple(e)] = -1; new = np.where((new < 0) & (r >= 0), r, new)
        src = new
    return src.ravel()


def save_png(path, name, rgb, S, noncolor=False):
    """rgb: S*S x 3, 0..1 as stored in the file. Replaces the image datablock `name` in place."""
    old = bpy.data.images.get(name); im = bpy.data.images.new('_new', S, S, alpha=False)
    if old: old.user_remap(im); bpy.data.images.remove(old)
    im.name = name; im.colorspace_settings.name = 'Non-Color' if noncolor else 'sRGB'
    a = np.ones((S*S, 4), np.float32); a[:, :3] = np.clip(rgb, 0, 1); im.pixels.foreach_set(a.ravel()); im.update()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return im


def load_png(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)


def save_blend(out):
    frame(200); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(out), 'a330mrtt.blend'), relative_remap=True)
