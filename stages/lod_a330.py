# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Lower levels of detail of the finished A330, from the painted final blend. One run per level.
  blender -b DIR/a330_final.blend -P stages/lod_a330.py -- --level 1|2 --out DIR/a330_lod1.blend [--report FILE.json]
Each level is a COMPLETE model: same connectors, collision shells, fake lights, same moving nodes with the same keys, same materials and pictures; only the visible meshes are
thinner. finish_a330.py exports each to its own .edm; v224_a330mrtt.lods names them with their distances (LEVELS below is the one place for both; `--write-lods DIR` writes it).
How a mesh gets thinner: edge collapse (Blender's Decimate, which weighs UV seams through the loop data), then sharp edges again from the angle. Hose, basket, lamps are rebuilt low.
Paint and normals: collapse moves texture cuts, so `compare_paint` puts every triangle that shows paint of another place back on the right chart and stops above SMEAR m2;
`copy_normals` carries the top level's custom normals (exact skin of the body) over."""
import sys, os, math, json, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
# level -> (file suffix, drawn up to this many meters)
LEVELS = {0: ('', 300), 1: ('_lod1', 1000), 2: ('_lod2', 1000000)}
import layout as L


def write_lods(folder, shape=L.SHAPE_NAME):
    t = 'model={\n\tlods={\n'+''.join('\t\t{"%s%s.edm",%f};\n' % (shape, s, d) for s, d in LEVELS.values())+'\t};\n}\n'
    open(os.path.join(folder, shape+'.lods'), 'w', newline='\n').write(t); return t


import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DROP = {1: r'a330_(tail_wicks|gear_legbay|gear_seal[XN]|gear_sealH|lights_)', 2: r'a330_(tail_wicks|lights_|fuselage_antennas|gear_seal|gear_link|gear_stay|gear_legbay|podlamp_off|pod[LR]_lamps|hosethroat_)'}
#        name pattern -> share of the triangles kept (first match)
KEEP = {1: ((r'boomlamp|fuselage_pdl', 1), (r'gear_sealB', 1), (r'gear_tire', .22), (r'gear_leg[LRN]$|gear_bogie|gear_strut', .22), (r'gear_', .45), (r'engine._cowl', .34), (r'_rotor$', 1), (r'engine._core', .85), (r'engine._pylon', .30), (r'pod._body', .16), (r'pod._tunnel', .16), (r'pod._', .28),
            (r'fuselage_body', .40), (r'fuselage_boom', .28), (r'fuselage_fairings', .20), (r'fuselage_antennas', .30), (r'fuselage_', .30), (r'wing_fairings', .20), (r'wing_panel', .42), (r'wing_', .40), (r'tail_', .42)),
        2: ((r'boomlamp|fuselage_pdl', 1), (r'gear_tire', .10), (r'gear_bogie', .11), (r'gear_legdoor', .24), (r'gear_leg[LRN]$|gear_strut', .08), (r'gear_doorM', .20), (r'gear_', .12), (r'engine._cowl', .10), (r'engine._rotor$', .60), (r'pod._rotor$', .30), (r'engine._core', .22), (r'engine._pylon', .10), (r'pod._body', .055), (r'pod._tunnel', .09), (r'pod._', .06),
            (r'fuselage_body', .10), (r'fuselage_boom', .10), (r'fuselage_fairings', .18), (r'fuselage_glass', .10), (r'fuselage_exhaust', .40), (r'fuselage_', .15), (r'wing_fairings', .045), (r'wing_panel', .15), (r'wing_', .14), (r'tail_', .16))}
WHOLE = (1,)                                                   # lower levels whose turning rotors (fans, pod propellers) stay untouched, mark included: drawn to 1,000 m, a fan that lost its blades at 300 m would show
SIDES = {1: 6, 2: 3}; RIM = {1: 20, 2: 6}
BODY_X, WING_Y = (tuple(map(float, re.findall(r'[\d.]+', re.search(k+r'\s*=\s*\(([^)]*)\)', open(os.path.join(HERE, 'uv_a330.py')).read())[1]))) for k in ('BODY_X', 'WING_Y'))      # where the UV stage cuts body and wing into charts


def die(t): print('LOD ERROR', t); sys.stdout.flush(); os._exit(3)
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)
def pts(o): v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def shade(me, deg=38):
    b = bmesh.new(); b.from_mesh(me)
    bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(deg))
    b.to_mesh(me); b.free()


def seam_vertices(me):
    """vertices where the texture is cut: two corners at one vertex with different UVs"""
    U = np.empty(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv', U); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); U = U.reshape(-1, 2)
    lo, hi = np.full((len(me.vertices), 2), 9.), np.full((len(me.vertices), 2), -9.); np.minimum.at(lo, vi, U); np.maximum.at(hi, vi, U); return np.where((hi-lo).max(1) > 1e-5)[0]


def unfold(me):
    """a triangle folded flat onto its neighbor: the reducer leaves two faces on the same three points, the mesh keeps one of them, standing on an edge that already has its two faces. It covers no hole: away"""
    b = bmesh.new(); b.from_mesh(me); n = 0
    while True:
        bad = [f for f in b.faces if sum(len(e.link_faces) == 1 for e in f.edges) == len(f.edges)-1 and any(len(e.link_faces) == 3 for e in f.edges)]
        if not bad: break
        n += len(bad); bmesh.ops.delete(b, geom=bad, context='FACES')
    if n: b.to_mesh(me); print(f'LOD {me.name}: {n} folded triangles taken out')
    b.free()


def split(nm, me):
    """new edges where the paint stage cuts body and wing into charts (uv_a330.py BODY_X, WING_Y), so that no thin triangle reaches across; the solid stays closed. Body also at y 0: the belly's texture cut runs under the keel line"""
    cut = [((L.NOSE_X-x, 0, 0), (1, 0, 0)) for x in BODY_X]+[((0, 0, 0), (0, 1, 0))] if nm == 'a330_fuselage_body' else [((0, s*y, 0), (0, 1, 0)) for y in WING_Y for s in (1, -1)] if 'wing_panel' in nm else []
    if not cut: return
    b = bmesh.new(); b.from_mesh(me)
    for c, n in cut: bmesh.ops.bisect_plane(b, geom=b.verts[:]+b.edges[:]+b.faces[:], dist=1e-3, plane_co=c, plane_no=n)
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3]); b.to_mesh(me); b.free()


def copy_normals(old, me, deg=45):
    """custom normals of the top level (exact skin normals of body, doors, wings: rlib.normals_from) onto the thin mesh: at every corner the normal of the nearest top triangle that
    faces the same way as the thin face; a corner that finds none keeps its own"""
    n = len(old.loop_triangles) if old.calc_loop_triangles() is None else 0; V = np.empty(len(old.vertices)*3); old.vertices.foreach_get('co', V); V = V.reshape(-1, 3); T = np.empty(n*3, int); old.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    TL = np.empty(n*3, int); old.loop_triangles.foreach_get('loops', TL); TL = TL.reshape(-1, 3); N = np.empty(len(old.loops)*3); old.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3); g = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); g /= np.maximum(np.linalg.norm(g, axis=1), 1e-20)[:, None]
    t = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(map(int, f)) for f in T]); out = [tuple(c.vector) for c in me.corner_normals]; hit = 0; c0 = math.cos(math.radians(deg))
    for f in me.polygons:
        fn = np.array(f.normal); mid = np.array(f.center)
        for l in f.loop_indices:
            p = np.array(me.vertices[me.loops[l].vertex_index].co); q = p+(mid-p)*.02; d = t.find_nearest(tuple(q))[3]; best = None
            for x, _, i, r in t.find_nearest_range(tuple(q), d+.03):
                if g[i] @ fn > c0 and (best is None or r < best[0]): best = (r, i, np.array(x))
            if best is None: continue
            A, B, C = V[T[best[1]]]; e, h, w = B-A, C-A, best[2]-A; a, b, c, u, v = e @ e, e @ h, h @ h, w @ e, w @ h; D = a*c-b*b
            if D < 1e-18: continue
            y, z = (c*u-b*v)/D, (a*v-b*u)/D; m = np.array([1-y-z, y, z]) @ N[TL[best[1]]]; k = np.linalg.norm(m)
            if k > .5 and m @ fn > .3*k: out[l] = tuple(m/k); hit += 1
    me.normals_split_custom_set(out); me.update(); print(f'LOD {me.name}: custom normals copied to {hit} of {len(out)} corners')


WELL = lambda v: 26.4 < L.NOSE_X-v.x < 31.2 and abs(v.y) > .9 and v.z < -.9          # level 2 holds only the rim of the main gear wells: their doors must still fit


def blades(o):
    """fan blades out (loose pieces of 20 triangles; the spinner with its disc has 336): the black plate with the spinner stands right behind them. What is left are closed rings, thinned like any other part"""
    b = bmesh.new(); b.from_mesh(o.data); left = set(b.faces); gone = []
    while left:
        s = [left.pop()]; isl = [s[0]]
        while s:
            for e in s.pop().edges:
                for f in e.link_faces:
                    if f in left: left.remove(f); s.append(f); isl.append(f)
        if sum(len(f.verts)-2 for f in isl) <= 20: gone += isl
    if len(gone) >= len(b.faces) or not gone: die(f'{o.name}: {len(gone)} faces of fan blades found')
    bmesh.ops.delete(b, geom=gone, context='FACES'); me = o.data.copy(); nm = o.data.name; o.data.name += '_blades'; b.to_mesh(me); b.free(); o.data = me; me.name = nm


def thin(o, share, lock=None):
    """lock: texture cuts are the last to move (else a panel line along a cut wobbles and windows beside it smear)"""
    n = tris(o); m = o.modifiers.new('d', 'DECIMATE')
    if lock and o.data.uv_layers:
        k = {i for i in seam_vertices(o.data).tolist() if lock(o.data.vertices[i].co)}; g = o.vertex_groups.new(name='free'); g.add([i for i in range(len(o.data.vertices)) if i not in k], 1.0, 'REPLACE'); m.vertex_group = 'free'; m.vertex_group_factor = 50
        print(f'LOD {o.name}: {len(k)} of {len(o.data.vertices)} vertices on texture cuts held')
    m.decimate_type = 'COLLAPSE'; m.ratio = max(share, min(1, 8/n)); m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); o.vertex_groups.clear(); old = o.data; nm = old.name; o.data = me; old.name += '_top'; me.name = nm; unfold(me); turned(me, drop=True); split(nm, me); shade(me); unfold(me); cu = old.has_custom_normals
    for a in [a.name for a in me.attributes if a.name.startswith('custom_normal')]: me.attributes.remove(me.attributes[a])
    if cu: copy_normals(old, me)


def islands(me):
    """vertex numbers of every connected piece"""
    n = len(me.vertices); r = list(range(n))
    def f(a):
        while r[a] != a: r[a] = r[r[a]]; a = r[a]
        return a
    for e in me.edges: r[f(e.vertices[0])] = f(e.vertices[1])
    d = {}
    for i in range(n): d.setdefault(f(i), []).append(i)
    return [np.array(v) for v in d.values()]


def wheels(o, P0, I0):
    """a thinned tire is a polygon that has lost its lowest point: stretch every wheel back to the box it had (gear down), so it stands on the ground line and keeps its center in every level"""
    sc = bpy.context.scene; sc.frame_set(200); bpy.context.view_layer.update(); M = np.array(o.matrix_world); sc.frame_set(100); bpy.context.view_layer.update(); Mi = np.linalg.inv(M)
    w = lambda p: p @ M[:3, :3].T+M[:3, 3]; box = [(q.min(0), q.max(0)) for q in (w(P0[i]) for i in I0)]; big = [b for b in box if (b[1]-b[0])[2] > .8]; P = w(pts(o)); done = set()
    def near(c): return min(range(len(big)), key=lambda k: np.linalg.norm((big[k][0]+big[k][1])/2-c))
    G = {}
    for i in islands(o.data): G.setdefault(near((P[i].min(0)+P[i].max(0))/2), []).append(i)
    for k, L_ in G.items(): i = np.concatenate(L_); a, b = P[i].min(0), P[i].max(0); A, B = big[k]; P[i] = A+(P[i]-a)*(B-A)/np.maximum(b-a, 1e-9); done.add(k)
    if len(done) != len(big): die(f'{o.name}: {len(done)} of {len(big)} wheels left')
    o.data.vertices.foreach_set('co', (P @ Mi[:3, :3].T+Mi[:3, 3]).ravel()); o.data.update()


def lathe(o, prof, seg, back=False, ribs=False):
    """replace a round part (axis = local X) by rings [(x, r, v)]; u and v from the old mesh's swatch: see uv()"""
    old = o.data; b = bmesh.new(); ul = b.loops.layers.uv.new('UVMap'); R = [[b.verts.new((x, r*math.cos(math.tau*k/seg), r*math.sin(math.tau*k/seg))) for k in range(seg)] for x, r, _ in prof]
    u0, u1 = lathe.u
    for (p, q), (P, Q) in zip(zip(R, R[1:]), zip(prof, prof[1:])):
        if P[:2] == Q[:2]: continue                                 # same ring twice = jump to another swatch
        for k in range(seg):
            if ribs and k % 2 and Q is not prof[-1]: continue            # every other strip open: about the light the 32 real ribs let through (47 % of the rim is rib)
            j = (k+1) % seg; f = b.faces.new((p[k], p[j], q[j], q[k])); f.smooth = True
            for l, uv in zip(f.loops, ((u0+(u1-u0)*k/seg, P[2]), (u0+(u1-u0)*(k+1)/seg, P[2]), (u0+(u1-u0)*(k+1)/seg, Q[2]), (u0+(u1-u0)*k/seg, Q[2]))): l[ul].uv = uv
    f = next(iter(b.faces)); f.normal_update(); c = f.calc_center_median(); out = f.normal.y*c.y+f.normal.z*c.z
    if out < 0: bmesh.ops.reverse_faces(b, faces=list(b.faces))
    if back:                                                       # thin shell seen from both sides
        g = bmesh.ops.duplicate(b, geom=list(b.verts)+list(b.edges)+list(b.faces)); bmesh.ops.reverse_faces(b, faces=[x for x in g['geom'] if isinstance(x, bmesh.types.BMFace)])
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); me = bpy.data.meshes.new(old.name+'_l'); b.to_mesh(me); b.free(); me.materials.append(old.materials[0]); nm = old.name; o.data = me; old.name += '_top'; me.name = nm


def uvs(o): v = np.empty(len(o.data.loops)*2); o.data.uv_layers[0].data.foreach_get('uv', v); return v.reshape(-1, 2)


def hose_piece(o, seg):
    """tube over the straight part of the piece (its round start is dropped), same place on the banded texture"""
    P = pts(o); x = np.unique(np.round(P[:, 0], 4)); r = np.hypot(P[:, 1], P[:, 2]).max(); a, b = x[x >= -1e-4].min(), x.max(); U = uvs(o); vi = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', vi)
    at = lambda X: float(np.median(U[np.abs(P[vi, 0]-X) < 1e-3, 1])); lathe.u = (float(U[:, 0].min()), float(U[:, 0].max()))
    k = math.sqrt((math.tau/seg)/math.sin(math.tau/seg)); lathe(o, [(a-.01, r*k, at(a)), (b+.01, r*k, at(b))], seg)      # same cross-section area as the round hose; 10 mm overlap at the joints


def basket(o, seg, level):
    """32 ribs -> half as many or fewer wide ones in the ribs' swatch, seen from both sides, with the light rim band"""
    P = pts(o); LB = -P[:, 0].min(); RB = np.hypot(P[:, 1], P[:, 2]).max(); lathe.u = (.80, .95)
    lathe(o, [(-.005, .108, .58), (-.45*LB, .56*RB, .70), (-.80*LB, .92*RB, .90), (-.80*LB, .92*RB, .05), (-LB, RB, .28)] if level == 1 else [(-.005, .108, .58), (-.80*LB, .92*RB, .90), (-.80*LB, .92*RB, .05), (-LB, RB, .28)], seg, back=True, ribs=True)


def lamp(o):
    """each dome -> one small square on the skin"""
    P = pts(o); b = bmesh.new(); b.from_mesh(o.data); ul = b.loops.layers.uv.active; todo = set(b.verts); N = bmesh.new(); nu = N.loops.layers.uv.new('UVMap')
    while todo:
        s = [todo.pop()]; isl = [s[0]]
        while s:
            for e in s.pop().link_edges:
                for v in e.verts:
                    if v in todo: todo.remove(v); s.append(v); isl.append(v)
        top = max((f for v in isl for f in v.link_faces), key=lambda f: (len(f.verts), f.normal.dot(f.calc_center_median()-sum((v.co for v in isl), Vector())/len(isl)))); n = top.normal.copy(); c = top.calc_center_median(); r = max((v.co-c-n*n.dot(v.co-c)).length for v in isl)*.9; u = n.orthogonal().normalized(); w = n.cross(u)
        f = N.faces.new([N.verts.new(c+(u*i+w*j)*r) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))]); f.smooth = True
        for l in f.loops: l[nu].uv = top.loops[0][ul].uv
    b.free(); me = bpy.data.meshes.new(o.data.name+'_l'); N.to_mesh(me); N.free(); me.materials.append(o.data.materials[0]); nm = o.data.name; o.data.name += '_top'; o.data = me; me.name = nm


def turned(me, drop=False):
    """[(triangles, 'open' or 'inside out')] of the shells that are not closed outward solids, welded by place; an open or turned shell shows a hole in DCS, which culls back faces"""
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); left = set(b.faces); out = []; gone = []
    while left:
        s = [left.pop()]; isl = [s[0]]
        while s:
            for e in s.pop().edges:
                for f in e.link_faces:
                    if f in left: left.remove(f); s.append(f); isl.append(f)
        op = sum(len(e.link_faces) != 2 or not e.is_contiguous for e in {e for f in isl for e in f.edges}); c = isl[0].verts[0].co.copy(); vol = 0.0
        for f in isl:
            v = [q.co-c for q in f.verts]
            for i in range(1, len(v)-1): vol += v[0].dot(v[i].cross(v[i+1]))/6
        if drop and len(isl) <= 2: gone += isl; continue
        if op or vol <= 0: out.append((len(isl), f'{op} open edges' if op else 'inside out'))
    if drop and gone and len(gone) < len(b.faces): bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(me)      # small bits that collapsed to one flat pair of triangles
    b.free(); return out


def facing(P, T, P2, T2):
    """share of the thin surface that looks against the top level's surface at the same place (farther than 100 deg): would be a hole in DCS"""
    n = lambda V, F: np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); N = n(P, T); M = n(P2, T2); A = np.linalg.norm(M, axis=1); t = BVHTree.FromPolygons([tuple(v) for v in P], [tuple(f) for f in T]); bad = 0.0
    for c, m, a in zip(P2[T2].mean(1), M, A):
        if a < 1e-12: continue
        near = [N[i]/max(np.linalg.norm(N[i]), 1e-20) for _, _, i, _ in t.find_nearest_range(tuple(c), t.find_nearest(tuple(c))[3]+.06)]        # thin parts have both skins near: any one that agrees will do
        if max(float(q @ m)/a for q in near) < -.17: bad += a
    return bad/max(A.sum(), 1e-12)


def deviation(P, T, P2, T2):
    """largest and 99 % distance between two surfaces, both ways, over vertices and face centers"""
    out = []
    for A, FA, B, FB in ((P, T, P2, T2), (P2, T2, P, T)):
        t = BVHTree.FromPolygons([tuple(v) for v in B], [tuple(f) for f in FB]); S = np.concatenate([A, A[FA].mean(1)]); out.append(np.array([t.find_nearest(tuple(p))[3] for p in S]))
    return max(d.max() for d in out), max(np.percentile(d, 99) for d in out)


class Paint:
    """the picture as it lies on the top level: triangles in space and in the picture, and the UV charts they belong to"""
    def __init__(s, m):
        m.calc_loop_triangles(); n = len(m.loop_triangles); V = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', V); T = np.empty(n*3, int); m.loop_triangles.foreach_get('vertices', T); L_ = np.empty(n*3, int); m.loop_triangles.foreach_get('loops', L_); U = np.empty(len(m.loops)*2); m.uv_layers[0].data.foreach_get('uv', U)
        s.V, s.T, s.lo = V.reshape(-1, 3), T.reshape(-1, 3), L_.reshape(-1, 3); s.P = s.V[s.T]; s.U = U.reshape(-1, 2)[s.lo]; g = np.cross(s.P[:, 1]-s.P[:, 0], s.P[:, 2]-s.P[:, 0]); d = np.linalg.norm(g, axis=1); s.g = g/np.maximum(d, 1e-20)[:, None]; s.a = d/2
        e, f = s.U[:, 1]-s.U[:, 0], s.U[:, 2]-s.U[:, 0]; s.sc = np.sqrt(s.a/np.maximum(np.abs(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0])/2, 1e-16))                      # meters of skin per UV unit
    def charts(s):
        r = list(range(len(s.T))); key = {}
        def f(i):
            while r[i] != i: r[i] = r[r[i]]; i = r[i]
            return i
        for k in range(len(s.T)):
            for i in range(3): q = (int(s.T[k, i]), *np.round(s.U[k, i], 6)); r[f(k)] = f(key.setdefault(q, k))
        s.c = np.array([f(i) for i in range(len(r))]); s.tree = {}; return s
    def bvh(s, c=None):
        i = np.arange(len(s.T)) if c is None else np.where(s.c == c)[0]; return BVHTree.FromPolygons([tuple(v) for v in s.V], [tuple(map(int, f)) for f in s.T[i]]), i
    def at(s, i, x, clamp=False):
        """UV of place x on triangle i, carried on in its plane beyond its edges"""
        P = s.P[i]; b0, b1, b2 = P[1]-P[0], P[2]-P[0], x-P[0]; c, h, j, y, z = b0 @ b0, b0 @ b1, b1 @ b1, b2 @ b0, b2 @ b1; D = c*j-h*h
        if D < 1e-14: return None
        m, n = (j*y-h*z)/D, (c*z-h*y)/D; return np.array([1-m-n, m, n]) @ s.U[i]


SMEAR = .5                                                                     # m2 of foreign paint one part may show (gear left out)
SHEET = {}                                                                     # material -> (tree over the UVs of ALL top parts on that picture, owner of every triangle)


def sheets(vis):
    d = {}
    for o in vis:
        if o.data.uv_layers and o.data.materials: d.setdefault(o.data.materials[0].name, []).append((o.name, Paint(o.data).U.reshape(-1, 2)))
    for m, q in d.items():
        U = np.concatenate([u for _, u in q]); SHEET[m] = BVHTree.FromPolygons([(float(a), float(b), 0.) for a, b in U], [(3*i, 3*i+1, 3*i+2) for i in range(len(U)//3)]), [n for n, u in q for _ in range(len(u)//3)]


SPOTS = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4), (5, 5, 1), (5, 1, 5), (1, 5, 5)], float); SPOTS /= SPOTS.sum(1)[:, None]


def compare_paint(nm, old, me, fix, lim=.35):
    """(m2 that show paint of another chart, m2 in all, m2 more than `lim` off in any way): at 7 points of every triangle the UV against the UV of the top level at the same place, more than `lim` meters of paint apart. Edge collapse moves
    texture cuts: letters and emblems then vanish or smear, and no test of the shape sees it. Foreign = the paint of ANOTHER part on the same picture, or bare background more than 6 of 4096 texels off this part's charts; another chart of the same part is avoided too, but not counted.   fix: first gives every triangle that is off the UVs of ONE chart, the one that suits it best, carried on beyond its rim"""
    O, N = Paint(old).charts(), Paint(me); t, _ = O.bvh(); bad = alien = 0.0; new = {}; uv3 = [(float(a), float(b), 0.) for a, b in O.U.reshape(-1, 2)]; ut = BVHTree.FromPolygons(uv3, [(3*i, 3*i+1, 3*i+2) for i in range(len(O.T))])
    st, owner = SHEET[old.materials[0].name]
    for k in range(len(N.T)):
        S = []
        for w in SPOTS:
            q = w @ N.P[k]; d = t.find_nearest(tuple(q))[3]; S.append((w, [(i, u) for x, _, i, r in t.find_nearest_range(tuple(q), d+.03) if O.g[i] @ N.g[k] > .5 for u in (O.at(i, np.array(x)),) if u is not None]))
        def cost(U): e = [min((math.hypot(u[0]-y, u[1]-z)*O.sc[i] for i, u in L_), default=0) for (w, L_), (y, z) in zip(S, (W7 @ U).tolist())]; return sum(x > lim for x in e), sum(min(x, 1) for x in e)
        W7 = np.array([w for w, _ in S]); U = N.U[k]; c0 = cost(U)
        def rank(c, U):
            m = hard = 0
            for (w, L_), (y, z) in zip(S, (W7 @ U).tolist()):      # points whose paint is that of another place, seen or not: foreign chart, or a chart of ours far from where it should be
                x, _, i, d = ut.find_nearest((y, z, 0.)); h = st.find_nearest((y, z, 0.)); hard += bool(d > 6/4096 or d >= 1e-6 and h[3] < 1e-6 and owner[h[2]] != nm); m += bool(d < 1e-6 and L_ and min(math.hypot(u[0]-y, u[1]-z)*O.sc[j] for j, u in L_) > lim and int(O.c[i]) not in {int(O.c[j]) for j, _ in L_})
            return (hard, m, c[1])
        r0 = rank(c0, U)
        if fix and (c0[1] > .05 or r0[0] or r0[1]):
            for c in {int(O.c[i]) for _, L_ in S for i, _ in L_}:
                if c not in O.tree: O.tree[c] = O.bvh(c)
                tr, ix = O.tree[c]; H = [tr.find_nearest(tuple(p)) for p in N.P[k]]
                for far in (True, False):                            # carried on beyond the rim of the chart, or kept inside it (stretched, but never into the neighbor)
                    q = [O.at(ix[h[2]], p if far else np.array(h[0])) for h, p in zip(H, N.P[k])]
                    if any(x is None for x in q): continue
                    q = np.array(q); e = cost(q); r = rank(e, q)
                    if r < r0: c0, U, r0 = e, q, r
                if r0[0]:                                            # still pokes out of the chart between its corners: drawn together toward a place inside it. The skin there gets a coarser, but its own, paint
                    h = tr.find_nearest(tuple(N.P[k].mean(0))); g = O.at(ix[h[2]], np.array(h[0]))
                    z = [O.at(ix[j[2]], np.array(j[0])) for j in H]
                    if g is None or any(x is None for x in z): continue
                    for s in (.85, .6, .35, .15, .02):
                        q = g+(np.array(z)-g)*s; e = cost(q); r = rank(e, q)
                        if r < r0: c0, U, r0 = e, q, r
                        if not r[0]: break
            if U is not N.U[k]: new[k] = U
        bad += N.a[k]*c0[0]/len(SPOTS); alien += N.a[k]*r0[0]/len(SPOTS)
    if new:
        ul = me.uv_layers[0].data
        for k, U in new.items():
            for l, u in zip(N.lo[k], U): ul[int(l)].uv = u
        me.update()
    return alien, float(N.a.sum()), bad


def main():
    A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d; lv = int(opt('--level')); out = os.path.abspath(opt('--out')); sc = bpy.context.scene; sc.frame_set(100)
    if lv not in KEEP: die(f'level {lv}?')
    vis = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('a330_') and o.data.polygons and o.name not in L.COLLISION_SHELLS]
    sheets(vis); before = sum(tris(o) for o in vis); rows = {}; col = {}; holes = []
    acts = {o.name for o in bpy.data.objects if o.animation_data and o.animation_data.action}
    for o in vis:
        n = tris(o); nm = o.name
        if re.match(DROP[lv], nm): col.setdefault('dropped', []).append(n); bpy.data.objects.remove(o, do_unlink=True); acts.discard(nm); continue
        geo = lambda: (pts(o), np.array([t.vertices for t in o.data.loop_triangles])) if tris(o) else None
        if re.search('engine._rotor$', nm) and lv not in WHOLE: blades(o)      # beyond 1,000 m: disc and spinner alone, still on their turning nodes
        P, T = geo(); was = len(turned(o.data)); top = o.data
        if re.match(r'a330_hose_\d+', nm): hose_piece(o, SIDES[lv])
        elif '_basket_' in nm and 'a330_boom_lower' in bpy.data.objects: thin(o, {1: .35, 2: .12}[lv])      # boom type: static, in aircraft axes, folded in the pod
        elif '_basket_' in nm: basket(o, RIM[lv], lv)
        elif '_podlamp_' in nm: lamp(o)
        elif nm.endswith('_rotor') and lv in WHOLE: pass
        elif re.search('coupling|guard|hosethroat', nm): thin(o, {1: .22, 2: .07}[lv])
        else:
            s = next((s for p, s in KEEP[lv] if re.search(p, nm)), None)
            if s is None: die(f'{nm}: no share for it in KEEP')
            I0 = islands(o.data) if 'gear_tire' in nm else None
            for turn in range(6):                                    # a part that tears or turns inside out at this share is thinned again from the top level with a third more
                thin(o, min(1, s*1.33**turn), lock=(lambda v: True) if lv == 1 and re.search('fuselage_body|wing_panel|tail_(fin$|stab)|engine._cowl', nm) else (lambda v: WELL(v) or abs(v.y) < .02 and v.z < 0) if nm == 'a330_fuselage_body' else None)
                if 'gear_tire' in nm: wheels(o, P, I0)
                P2, T2 = geo()
                if len(turned(o.data)) <= was and facing(P, T, P2, T2) <= .04: break
                if turn < 5: print(f'LOD {nm}: torn or turned at share {s*1.33**turn:.3f}, tried again with more'); low = o.data; o.data = top; bpy.data.meshes.remove(low); top.name = nm
        P2, T2 = geo(); now = turned(o.data); solid = not re.search('hose|basket|podlamp', nm)
        fl = facing(P, T, P2, T2) if solid else 0
        if solid and (len(now) > was or fl > .04): holes.append((nm, len(T2), now[:3], f'{fl:.1%} of the area turned'))
        sm = compare_paint(nm, top, o.data, True) if solid and not re.search('_core|_rotor|antennas|boomlamp|_pdl|lights_', nm) else (0, 1, 0)
        d, d99 = deviation(P, T, P2, T2) if not re.match(r'a330_(hose_\d+|podlamp)', nm) else (0, 0)
        rows[nm] = dict(top=n, low=len(T2), worst_mm=round(float(d)*1000, 1), p99_mm=round(float(d99)*1000, 1), smear_m2=round(float(sm[0]), 3), smear_pct=round(100*float(sm[0]/sm[1]), 1), stretched_m2=round(float(sm[2]), 2)); k = nm.split('_')[1] if not re.search('hose|basket|coupling|guard|podlamp', nm) else 'hoses'; k = re.sub('[LR]$', '', k); c = col.setdefault(k, [0, 0, 0]); c[0] += n; c[1] += len(T2); c[2] = max(c[2], d)
    gone = []                                                       # empties that carry nothing any more (gear links, stays): the exporter may leave such nodes out
    def conn(o): p = getattr(o, 'EDMProps', None) or o.get('EDMProps') or {}; return (p.SPECIAL_TYPE == 'CONNECTOR') if hasattr(p, 'SPECIAL_TYPE') else p.get('SPECIAL_TYPE') == 5
    while True:
        e = [o for o in bpy.data.objects if o.type == 'EMPTY' and not o.children and not conn(o) and not o.name.startswith('Light_Dir')]
        if not e: break
        for o in e: gone.append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    left = {o.name for o in bpy.data.objects if o.animation_data and o.animation_data.action}
    if left != acts-set(gone): die(f'moving nodes lost: {sorted(acts-set(gone)-left)[:5]}')
    if gone: print(f'LOD empty nodes left out: {sorted(gone)}')
    print('LOD foreign paint total %.2f m2, off by more than 0.35 m %.1f m2;' % (sum(r['smear_m2'] for r in rows.values()), sum(r['stretched_m2'] for r in rows.values())), ' (m2, % of the part)', ', '.join(f'{n[5:]} {r["smear_m2"]} {r["smear_pct"]}%' for n, r in sorted(rows.items(), key=lambda r: -r[1]['smear_m2'])[:9]))
    after = sum(r['low'] for r in rows.values()); drop = col.pop('dropped', [])
    for k, (a, b, d) in sorted(col.items()): print(f'LOD{lv} {k:10} {a:7} -> {b:6}   worst {d*1000:6.0f} mm')
    bad = sorted(rows.items(), key=lambda r: -r[1]['worst_mm'])[:8]; print('LOD worst parts (mm: largest, 99 %)', ', '.join('%s %.0f %.0f' % (n[5:], r['worst_mm'], r['p99_mm']) for n, r in bad))
    print(f'LOD {lv}: {before} -> {after} triangles; {len(drop)} parts left out ({sum(drop)} triangles); drawn from {LEVELS[lv-1][1]} m to {LEVELS[lv][1]} m')
    for h in holes: print('LOD HOLES', *h)
    if holes and '--force' not in A: die(f'{len(holes)} parts lost their closed outward skin: raise their share in KEEP')
    foul = [(n, r['smear_m2']) for n, r in rows.items() if r['smear_m2'] > SMEAR and 'gear' not in n]
    if foul and '--force' not in A: die(f'foreign paint on {foul}')
    if opt('--report'): json.dump(rows, open(opt('--report'), 'w'), indent=0)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True); sc.frame_set(200); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)


if __name__ == '__main__':
    if '--write-lods' in sys.argv: print(write_lods(sys.argv[sys.argv.index('--write-lods')+1]))
    else:
        try: main()
        except Exception as e: import traceback; traceback.print_exc(); die(repr(e))
    sys.stdout.flush()
