# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Check of the two hoses. Exit code 1 when a check fails.
  blender -b --python-exit-code 1 F.blend -P stages/check_hoses.py -- [--bake FILE]
Everything is measured on the file (posed at argument values the way DCS does); expected values come from layout.py / hose_geom.py."""
import sys, os, math, json, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import hose_geom as G
lay = G.layout; POD, HOSE = lay.POD, lay.HOSE
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
BAKE = json.load(open(argv[argv.index('--bake') + 1] if '--bake' in argv else os.path.join(HERE, 'hose_bake_a330.json')))['tables']
OURS = re.compile(r'(a330_(swing|line|reel|lift|level|tilt|coupling|basket|guard|hose|podlamp)|Drogue[12]$)')


class Blend:
    def __init__(s):
        import bpy
        from mathutils import Euler
        s.E = Euler; s.o = {o.name: o for o in bpy.data.objects if OURS.match(o.name)}; s.order = []; s.anim = {}; s.base = {}
        def fc(ad):
            if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
            from bpy_extras import anim_utils
            cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []
        def add(n):
            o = s.o[n]
            if o.parent and o.parent.name not in s.order: add(o.parent.name)
            if n not in s.order: s.order.append(n)
        for n in s.o: add(n)
        for n, o in s.o.items():
            s.base[n] = (list(o.location), list(o.rotation_euler), list(o.scale)); ad = o.animation_data
            if ad and ad.action: s.anim[n] = (int(ad.action.name.split('_')[0]), [(c.data_path, c.array_index, [(k.co[0] / 100 - 1, k.co[1]) for k in c.keyframe_points]) for c in fc(ad)])
        s.mesh = {}; s.tri = {}
        for n, o in s.o.items():
            if o.type == 'MESH':
                s.mesh[n] = np.array([v.co for v in o.data.vertices]); o.data.calc_loop_triangles(); s.tri[n] = np.array([t.vertices for t in o.data.loop_triangles])
        s.args = {}
        for n, (a, c) in s.anim.items(): s.args.setdefault(a, []).append(n)
    def world(s, args):
        W, vis = {}, {}
        for n in s.order:
            l, r, k = (list(v) for v in s.base[n]); on = True
            if n in s.anim:
                a, cs = s.anim[n]; v = args.get(a, 0.0)
                for p, i, ks in cs:
                    if p == 'VISIBLE': on = [y for x, y in ks if x <= v + 1e-6][-1] > .5; continue
                    dict(location=l, rotation_euler=r, scale=k)[p][i] = np.interp(v, [q[0] for q in ks], [q[1] for q in ks])
            M = np.eye(4); M[:3, :3] = np.array(s.E(r).to_matrix()) * np.array(k); M[:3, 3] = l; p = s.o[n].parent
            if p: M = W[p.name] @ M; on = on and vis[p.name]
            W[n], vis[n] = M, on
        return W, vis


M = Blend()
bad = []
def ok(c, t): print(('ok    ' if c else 'FAIL  ') + t, flush=True); bad.append(t) if not c else None
SIDE = {'left': ('L', 1), 'right': ('R', -1)}
ex = {s: np.array([POD['exit'][0], q * POD['exit'][1], POD['exit'][2]]) for s, (_, q) in SIDE.items()}
axis = np.array(POD['axis'])
pos = lambda W, n: W[n][:3, 3]
def pieces(W, vis, sfx, all_=False):
    """[(aft end, forward end)] of the drawn hose pieces from the basket to the pod"""
    out = []
    for j in range(1, G.NJ + 1):
        for i, c in enumerate('ab'):
            n = f'a330_hose_{j}{c}_{sfx}'
            if all_ or vis[n]: out.append(tuple(W[n][:3, :3] @ np.array([G.SL / 2 * k, 0, 0]) + W[n][:3, 3] for k in (i, i + 1)))
    return out
def front(W, vis, sfx, e):
    """how far inside the exit the forward end of the drawn hose (or guard) is"""
    return max(cyl(M.mesh[n] @ W[n][:3, :3].T + W[n][:3, 3], e)[0].max() for n in M.mesh if vis[n] and re.match(rf'a330_(hose_\d+[ab]|guard|hosethroat)_{sfx}', n))
def step(W, vis, sfx):
    """distance of the sliding hose's drawn end from the throat's center line; 0 when the throat is not drawn"""
    n = f'a330_hosethroat_{sfx}'
    if not vis[n]: return 0.0
    q = pieces(W, vis, sfx)[-1][1]; v = M.mesh[n] @ W[n][:3, :3].T + W[n][:3, 3]
    c = np.array([v[k * 12:k * 12 + 12].mean(0) for k in range(len(v) // 12)])
    return float(min(np.linalg.norm(q - (a + np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (b - a))) for a, b in zip(c, c[1:])))
def at_exit(ps, e):
    """(sideways, up) miss of the hose center line where it passes the exit plane; None = no drawn hose there"""
    for a, b in ps:
        if a[0] <= e[0] <= b[0]: t = (e[0] - a[0]) / (b[0] - a[0]); return (a + t * (b - a) - e)[1:]
def joint_max(W, sfx):
    d = [W[f'a330_hose_{j}a_{sfx}'][:3, 0] for j in range(1, G.NJ + 1)]; d = [W[f'a330_guard_{sfx}'][:3, 0]] + [v / np.linalg.norm(v) for v in d]
    a = [math.degrees(math.atan2(np.linalg.norm(np.cross(p, q)), p @ q)) for p, q in zip(d, d[1:])]; return max(a), int(np.argmax(a)) + 1
def cyl(P, e):
    """(depth inside the exit, radius) of points about the tunnel axis"""
    r = P - e; d = -(r @ axis); return d, np.linalg.norm(r + np.outer(d, axis), axis=1)
def verts(W, vis, sfx):
    return {n: v @ W[n][:3, :3].T + W[n][:3, 3] for n, v in M.mesh.items() if vis[n] and n.split('#')[0].endswith('_' + sfx) and 'podlamp' not in n}
A = {s: dict(r=HOSE[s]['reel'], ud=HOSE[s]['swing'][0], lr=HOSE[s]['swing'][1], lamp=HOSE[s]['lamp'], w=HOSE[s]['wave']) for s in SIDE}
warg = lambda t, side: A[side]['w'][['slinky', 'droop', 'whip'].index(t['name'])]

print('== 1. connectors against layout.basket_point')
for side, (sfx, q) in SIDE.items():
    B = np.array(lay.basket_point(side)); c = HOSE[side]['connector']; st = ex[side] - axis * G.STOW
    for a, want in ((0, st), (.5, ex[side] + (B - ex[side]) * .5), (1, B)):
        W, _ = M.world({A[side]['r']: a}); e = np.linalg.norm(pos(W, c) - want) * 1000
        ok(e < 1, f'{c} at {A[side]["r"]} = {a}: {np.round(pos(W, c), 3)}  off by {e:.3f} mm')

print('== 2. swing: 10 degrees per unit; + = which way')
for side in SIDE:
    for arg in (A[side]['ud'], A[side]['lr']):
        u = {}
        for v in (-1, -.5, 0, .5, 1):
            for r in (1, .7):
                W, _ = M.world({A[side]['r']: r, arg: v}); u[v, r] = pos(W, HOSE[side]['connector']) - ex[side]
        ax = 1 if arg == A[side]['ud'] else 2                                      # the swing plane is square to this axis (0.98 of the line for the side swing)
        ang = {k: math.degrees(math.atan2(np.cross(*(np.insert(np.delete(g, ax), 2, 0) for g in (u[0, k[1]], d)))[2], np.delete(u[0, k[1]], ax) @ np.delete(d, ax))) for k, d in u.items()}
        e = max(abs(abs(x) - 10 * abs(k[0])) for k, x in ang.items()); d = u[1, 1] - u[0, 1]
        ok(e < 1e-3, f'{arg}: 10 deg per unit within {e:.1e} deg; +1 moves the basket {"up" if d[2] > 1 else "DOWN" if d[2] < -1 else ""}{"to the RIGHT wing" if d[1] < -1 else "to the LEFT wing" if d[1] > 1 else ""} {np.linalg.norm(d):.2f} m')

print('== 3. waves (reel 1): basket and hose tip pinned; hose still leaves through the exit')
for t in BAKE:
    ks = sorted(set(t['keys']) | {(a + b) / 2 for a, b in zip(t['keys'], t['keys'][1:])}) 
    for side, (sfx, q) in SIDE.items():
        r = A[side]['r']; W0, _ = M.world({r: 1}); tip = lambda W: np.r_[pos(W, HOSE[side]['connector']), pieces(W, None, sfx, True)[0][0]]; e = x = mv = st_ = 0; f = 9; jm = (0, 0)
        for k in ks:
            W, vis = M.world({r: 1, warg(t, side): k}); e = max(e, np.abs(tip(W) - tip(W0)).max()); p = pieces(W, vis, sfx); m = at_exit(p, ex[side]); x = max(x, 9 if m is None else np.abs(m).max())
            f = min(f, front(W, vis, sfx, ex[side])); st_ = max(st_, step(W, vis, sfx)); jm = max(jm, joint_max(W, sfx)); mv = max(mv, max(np.linalg.norm(a[0] - b[0]) for a, b in zip(pieces(W, vis, sfx), pieces(W0, vis, sfx))))
        ok(e < .005, f'{warg(t, side)} {t["name"]} {side}: {len(ks)} values, tip moves {e * 1000:.4f} mm')
        ok(x < .10 and f > G.WALL and st_ < G.HR + G.THROAT_R, f'      center line passes the exit within {x * 1000:.1f} mm (it has {(G.TUN_R - G.HR) * 1000:.0f}); hose runs on to at least {f:.2f} m inside (end wall {G.WALL:.2f}), sliding end within {st_ * 1000:.0f} mm of the throat; largest move {mv:.2f} m')
        ok(jm[0] < G.LIMIT, f'      largest joint {jm[0]:.2f} deg (joint {jm[1]}), limit {G.LIMIT}')

print('== 4. all together: reel 0.80 to 1, waves combined')
T = {t['name']: t for t in BAKE}
for side, (sfx, q) in SIDE.items():
    r, (w1, w2, w3) = A[side]['r'], A[side]['w']; J = X = Z = 0; F = 9
    for a in np.arange(.80, 1.0001, .02):
        for k in ({}, {w2: 1}, *({w1: i / 16} for i in range(1, 16)), *({w1: i / 16, w2: .3} for i in range(1, 16)), *({w3: i / 10} for i in range(1, 10)), *({w3: i / 10, w2: .3} for i in range(1, 10))):
            W, vis = M.world({r: a, **k}); p = pieces(W, vis, sfx); m = at_exit(p, ex[side]); J = max(J, joint_max(W, sfx)[0]); X = max(X, 9 if m is None else np.abs(m).max()); F = min(F, front(W, vis, sfx, ex[side])); Z = max(Z, step(W, vis, sfx))
    ok(J < G.LIMIT and X < .12 and F > G.WALL and Z < G.HR + G.THROAT_R, f'{side}: largest joint {J:.2f} deg, exit miss {X * 1000:.0f} mm (tunnel has {(G.TUN_R - G.HR) * 1000:.0f} to spare), hose front never less than {F:.2f} m inside (end wall {G.WALL:.2f}), sliding end within {Z * 1000:.0f} mm of the throat')

print('== 5. reeling (every 0.0025)')
for side, (sfx, q) in SIDE.items():
    X = J = Y = Z = 0; dm, gm, Rm = 0, 9, 0
    for a in np.arange(.04, 1.0001, .0025):
        W, vis = M.world({A[side]['r']: a}); p = pieces(W, vis, sfx); g = W[f'a330_guard_{sfx}']; gp = [tuple(g[:3, :3] @ np.array([k, 0, 0]) + g[:3, 3] for k in (0, G.RIG))]
        m = at_exit(gp + p, ex[side]); miss = 9 if m is None else np.abs(m).max(); J = max(J, joint_max(W, sfx)[0])
        if a > G.DIP_AT[-2][0]: X = max(X, miss)
        else: Y = max(Y, miss)
        V = np.concatenate([v for n, v in verts(W, vis, sfx).items() if 'hose' in n] or [np.zeros((1, 3)) + ex[side]]); d, rr = cyl(V, ex[side]); i = (d > 0) & (d < G.TUN_D)
        dm = max(dm, d.max()); Rm = max(Rm, rr[i].max() if i.any() else 0)
        gm = min(gm, front(W, vis, sfx, ex[side])); Z = max(Z, step(W, vis, sfx))
    ok(X < .02 and Y < G.DIP + .02 and J < G.LIMIT, f'{side}: center line passes the exit within {X * 1000:.1f} mm ({Y * 1000:.0f} below reel {G.DIP_AT[-2][0]}, where it is lowered {G.DIP * 1000:.0f} on purpose), largest joint {J:.2f} deg')
    ok(gm > G.WALL and Rm < G.TUN_R and Z < .02, f'      drawn hose: front end {gm:.2f} to {dm:.2f} m inside, always behind the end wall ({G.WALL:.2f}); radius in the tunnel {Rm:.3f} m (tunnel {G.TUN_R}); sliding end within {Z * 1000:.0f} mm of the throat')
    w = 0
    for u in (-1, 0, 1):
        for v in (-1, 0, 1):
            W, vis = M.world({A[side]['r']: 1, A[side]['ud']: u, A[side]['lr']: v}); d, rr = cyl(np.concatenate([x for n, x in verts(W, vis, sfx).items() if 'hose' in n]), ex[side]); w = max(w, rr[(d > 0) & (d < G.TUN_D)].max())
    print(f'info        full swing in both directions at once: radius in the tunnel {w:.3f} m')

print('== 6. stowed (reel 0): everything drawn is inside the tunnel cylinder')
for side, (sfx, q) in SIDE.items():
    W, vis = M.world({}); V = verts(W, vis, sfx); d, rr = cyl(np.concatenate(list(V.values())), ex[side])
    ok(d.min() > 0 and d.max() < G.TUN_D and rr.max() < G.TUN_R, f'{side}: drawn {sorted(V)}; depth {d.min():.3f} .. {d.max():.3f} m of {G.TUN_D}, radius {rr.max():.3f} of {G.TUN_R}')
    mx = 0
    for a in np.arange(0, .0301, .001):
        W, vis = M.world({A[side]['r']: a}); d, rr = cyl(np.concatenate(list(verts(W, vis, sfx).values())), ex[side]); i = (d > 0) & (d < G.TUN_D); mx = max(mx, rr[i].max() if i.any() else 0)
    ok(mx < G.TUN_R + .001, f'      on the way out (0 .. 0.03) largest radius in the tunnel {mx:.3f} m')

print('== 7. left and right are mirror images')
sgn = {}
for side in SIDE:
    W0, _ = M.world({A[side]['r']: 1}); W1, _ = M.world({A[side]['r']: 1, A[side]['lr']: 1}); sgn[side] = np.sign((pos(W1, HOSE[side]['connector']) - pos(W0, HOSE[side]['connector']))[1])
mir = -1 if sgn['left'] == sgn['right'] else 1
w = 0; F = np.array([1, -1, 1])
for pose in (dict(r=0), dict(r=.05), dict(r=.5), dict(r=.93, ud=.4, lr=.7), dict(r=1, ud=-.6, lr=-.3), dict(r=1, s=.3), dict(r=1, d=.6, s=.5), dict(r=.9, p=.4)):
    P = {}
    for side, (sfx, q) in SIDE.items():
        a = A[side]; W, vis = M.world({a['r']: pose['r'], a['ud']: pose.get('ud', 0), a['lr']: pose.get('lr', 0) * (1 if side == 'left' else mir), a['w'][0]: pose.get('s', 0), a['w'][1]: pose.get('d', 0), a['w'][2]: pose.get('p', 0)})
        P[side] = np.concatenate([v for _, v in sorted(verts(W, vis, sfx).items())]) * (F if side == 'right' else 1)
    if P['left'].shape != P['right'].shape: w = 9; print('      vertex counts differ', P['left'].shape, P['right'].shape); break
    w = max(w, np.abs(P['left'] - P['right']).max())
ok(w < .001, f'8 poses, worst vertex difference {w * 1000:.4f} mm')
print(f'info  same picture on both sides needs {A["left"]["lr"]} = {"-" if mir < 0 else "+"}{A["right"]["lr"]}: a positive value is toward the '
      + ('RIGHT wing on both sides' if mir < 0 else 'mirror direction'))

print('== 8. faces point outward (closed parts: positive volume; hose: away from the axis)')
inv = []
for n, v in M.mesh.items():
    t = v[M.tri[n]]; nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); c = t.mean(1)
    if '_hose_' in n: s = (nn[:, 1] * c[:, 1] + nn[:, 2] * c[:, 2]).min()
    else: s = (c * nn).sum()
    if s <= 0: inv.append(n)
ok(not inv, f'{len(M.mesh)} meshes, inside out: {inv or "none"}')

print('== 9. values this stage keys')
want = {v for s in SIDE for v in (HOSE[s]['reel'], *HOSE[s]['swing'], HOSE[s]['lamp'], *HOSE[s]['wave'])}
for a in sorted(M.args): print(f'      {a}: {len(M.args[a])} nodes, e.g. {sorted(set(M.args[a]))[0]}')
ok(set(M.args) == want == {42, 43, 44, 47, 48, 71, 72, *range(950, 956)}, f'exactly {sorted(want)}')
def lit(args, sfx): _, v = M.world(args); return tuple(c for c in ('red', 'amber', 'green') if v[f'a330_podlamp_{c}_on_{sfx}'])
for side, (sfx, q) in SIDE.items():
    r = A[side]['r']; o = A['right' if side == 'left' else 'left']['r']; w = 0
    for l, a, c in ((1, .3, ('amber',)), (1, 1, ('amber',)), (0, .3, ('red',)), (0, .8, ('green',)), (0, 1, ()), (0, 0, ())):
        for b in (0, .3, .8, 1): w += lit({72: l, r: a, o: b}, sfx) != c
    ok(not w, f'{side} lamps: 72 on = amber; 72 off = red at reel {r} 0.3, green at 0.8, dark at 0 and 1; the other reel {o} makes no difference')
for t in BAKE:
    for side in SIDE:
        n = sum(t['name'] in x for x in M.args.get(warg(t, side), [])); ok(n == sum(any(c) for c in t['joints']), f'{warg(t, side)}: {n} joint nodes = joints that move in the bake file')

print('== 10. triangles')
tot = 0
for side, (sfx, q) in SIDE.items():
    c = {}
    for n, t in M.tri.items():
        if n.split('#')[0].endswith('_' + sfx): k = 'hose' if '_hose_' in n else 'lamps' if 'podlamp' in n else n.split('_')[1]; c[k] = c.get(k, 0) + len(t)
    tot += sum(c.values()); print('     ', side, c, sum(c.values()))
print('      both', tot)
print('RESULT', 'FAIL ' + str(len(bad)) if bad else 'PASS'); sys.stdout.flush()
if bad: raise SystemExit(1)
