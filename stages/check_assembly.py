# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Contract check of the whole A330: size, connectors, collision shells, wheels, keyed values, triangles, against layout.py and entry.lua.
  blender -b --python-exit-code 1 F.blend -P stages/check_assembly.py      (first stage, after the hoses or the final one)
What is not in the file yet is found out from the file: no `a330_swing43_L` = no hoses yet (their checks are skipped, loudly).
Exit code 1 when a check fails. Hoses in detail: check_hoses.py. Works in Blender 4.5 and 5.x."""
import sys, os, re, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT, HERE]
import numpy as np, layout as L, motion_a330 as MO
def entry(t): return re.sub(r'--[^\n]*', '', open(os.path.join(ROOT, 'mod', t, 'entry.lua')).read())      # comments out
LUA = entry(L.TYPE_NAME)      # both types
RIG = L.BOOM_RIG; BOOM_ARGS = {RIG[k]['value'] for k in ('lower', 'telescope', 'pitch', 'side', 'ruddervators')} | {RIG['director']['left'], RIG['director']['right']}
def lua(n): return [float(v) for v in re.search(r'local %s\s*=\s*\{?([-\d., ]+)' % n, LUA).group(1).strip(' ,').split(',')]
ENTRY_CONN = sorted(set(re.findall(r'connector\s*=\s*"(\w+)"', LUA))|set(L.SPARE_CONNECTORS)); ENTRY_CELLS = sorted(set(re.findall(r'\["(\w+)"\]\s*=\s*\{critical_damage', LUA)))
HOSE_ARGS = {v for s in ('left', 'right') for v in (L.HOSE[s]['reel'], *L.HOSE[s]['swing'], L.HOSE[s]['lamp'], *L.HOSE[s]['wave'])}
bad = []
def ok(c, t): print(('ok    ' if c else 'FAIL  ')+t, flush=True); bad.append(t) if not c else None


class Blend:
    """everything in DCS axes"""
    def __init__(s):
        import bpy
        sys.path.insert(0, os.path.join(ROOT, 'tools')); import frame, rlib
        s.b = bpy; s.f = frame; s.vis = rlib.is_visual; act = [(o, o.animation_data.action.name) for o in bpy.data.objects if o.animation_data and o.animation_data.action]
        s.args = {}
        for o, n in act: s.args.setdefault(int(n.split('_')[0]) if n.split('_')[0].isdigit() else n, set()).add(o.name)
        kind = lambda o: (lambda p: p.SPECIAL_TYPE if hasattr(p, 'SPECIAL_TYPE') else {4: 'COLLISION_SHELL', 5: 'CONNECTOR'}.get(p.get('SPECIAL_TYPE') if hasattr(p, 'get') else None))(getattr(o, 'EDMProps', None) or o.get('EDMProps') or {})
        s.conn = [o.name for o in bpy.data.objects if kind(o) == 'CONNECTOR']; s.shell = [o.name for o in bpy.data.objects if kind(o) == 'COLLISION_SHELL']
        s.p = frame.Poser(); s.names = {o.name for o in bpy.data.objects}
    def pose(s, a):
        s.p.pose(a); D = s.b.data.objects; q = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
        def pts(o): v = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world); return q(v.reshape(-1, 3) @ M[:3, :3].T+M[:3, 3])
        c = {n: q(np.array([D[n].matrix_world.translation]))[0] for n in s.conn}
        return {o.name: pts(o) for o in D if o.type == 'MESH' and s.vis(o) and o.name not in s.shell}, c, {n: pts(D[n]) for n in s.shell}
    def tris(s):
        r = {}
        for o in s.b.data.objects:
            if o.type == 'MESH' and len(o.data.polygons): o.data.calc_loop_triangles(); r[o.name] = len(o.data.loop_triangles)
        return r


M = Blend(); hoses = any(n.startswith('a330_swing43') for n in M.names); boom = any(n == 'a330_boom_lower' for n in M.names); motion = any(re.search(r'_rotor(_spin|_run)?$', n) for n in M.names)
if not motion: print('NOTE: no turning rotors in this file (add_motion.py did not run): their values not expected')
if boom: print('NOTE: BOOM type: boom in detail = check_boom.py')
elif not hoses: print('NOTE: no hoses in this file: basket, hose value and hose connector checks SKIPPED')
V, C, S = M.pose({0: 1, 3: 1, 5: 1} if boom else {0: 1, 3: 1, 5: 1, 42: 1, 71: 1}); near = lambda p, q: float(np.abs(np.array(p)-np.array(q)).max())
print('== 1. size (gear value 1; hoses, lenses and static wicks left out)')
A = np.concatenate([v for n, v in V.items() if not re.search(r'hose|basket|coupling|guard|podlamp|lights|wicks|_fl_', n)]); lo, hi = A.min(0), A.max(0)
ok(abs(hi[0]-lo[0]-L.LENGTH) < .05, f'length {hi[0]-lo[0]:.3f} m, layout {L.LENGTH}; nose x {hi[0]:.3f}, tail x {lo[0]:.3f}')
ok(abs(hi[2]-lo[2]-2*L.HALF_SPAN) < .06, f'span {hi[2]-lo[2]:.3f} m, layout {2*L.HALF_SPAN:.2f}')
H = L.R('overall.fin_tip_z'); ok(abs(hi[1]-H) < .05, f'fin tip y {hi[1]:.3f}, drawing {H}'); ok(abs(hi[1]-lo[1]-lua('LENGTH, SPAN, HEIGHT')[2]) < .06, f'height on the wheels {hi[1]-lo[1]:.3f} m, entry {lua("LENGTH, SPAN, HEIGHT")[2]}')
print('== 2. wheels on the ground lines')
for t, key, g, x, z in (('nose', 'tireN', L.GROUND_Z_NOSE, L.X(L.GEAR['nose_x']), 0), ('left main', 'tireL', L.GROUND_Z_MAIN, L.X(L.GEAR['main_x']), -L.GEAR['main_y']), ('right main', 'tireR', L.GROUND_Z_MAIN, L.X(L.GEAR['main_x']), L.GEAR['main_y'])):
    q = [v for n, v in V.items() if key in n]
    if not q: ok(False, f'{t}: no mesh named *{key}*'); continue
    q = np.concatenate(q); c = (q.min(0)+q.max(0))/2; ok(abs(q[:, 1].min()-g) < .005 and abs(c[0]-x) < .02 and abs(c[2]-z) < .02, f'{t}: wheel bottom {q[:, 1].min():.3f} (ground line {g}), center x {c[0]:.3f} z {c[2]:.3f}')
e = max(abs(lua('NOSE_DEPTH')[0]+L.GROUND_Z_NOSE), abs(lua('MAIN_DEPTH')[0]+L.GROUND_Z_MAIN), abs(lua('NOSE_GEAR_X')[0]-L.X(L.GEAR['nose_x'])), abs(lua('MAIN_GEAR_X')[0]-L.X(L.GEAR['main_x'])), abs(lua('MAIN_GEAR_Z')[0]-L.GEAR['main_y'])); ok(e < .005, f'gear points in the entry = layout within {e*1000:.0f} mm')
print('== 3. connectors')
want = ENTRY_CONN+(['Drogue1', 'Drogue2'] if hoses else sorted(RIG['connectors'].values()) if boom else []); ok(sorted(C) == sorted(want) and len(M.conn) == len(want), f'{len(M.conn)} connectors, entry wants {len(want)}: missing {sorted(set(want)-set(C)) or "none"}, extra {sorted(set(C)-set(want)) or "none"}')
allv = np.concatenate([v for n, v in V.items() if not re.search(r'hose|lights|_fl_', n)])
side = dict(BANO_1=-1, BANO_2=1, MAIN_SPOT_PTR=-1, RESERV_SPOT_PTR=1)
for n in ENTRY_CONN:
    if n in C: d = np.linalg.norm(allv-C[n], axis=1).min(); s = side.get(n, 0); ok(np.sign(round(C[n][2], 3)) == s, f'{n:16} {np.round(C[n], 3)}  {("LEFT", "middle", "RIGHT")[s+1]}; nearest airframe vertex {d:.2f} m')
for a, b in (('BANO_1', 'BANO_2'), ('MAIN_SPOT_PTR', 'RESERV_SPOT_PTR')):
    if a in C and b in C: ok(near(C[a]*[1, 1, -1], C[b]) < .001, f'{a} / {b} mirror each other')
if hoses:
    for n, k, s in (('Drogue1', 'BASKET_1', 'left'), ('Drogue2', 'BASKET_2', 'right')):
        if n in C: ok(near(C[n], lua(k)) < .002 and near(C[n], L.dcs(*L.basket_point(s))) < .002, f'{n} at reel 1 {np.round(C[n], 3)} = entry {k} {lua(k)} = layout')
print('== 4. collision shells')
ok(sorted(M.shell) == sorted(L.COLLISION_SHELLS) == ENTRY_CELLS, f'{len(M.shell)} shells = layout ({len(L.COLLISION_SHELLS)}) = damage cells in the entry ({len(ENTRY_CELLS)}); missing {sorted(set(ENTRY_CELLS)-set(M.shell)) or "none"}, extra {sorted(set(M.shell)-set(ENTRY_CELLS)) or "none"}')
for n, v in S.items():
    s = -1 if re.search(r'_L_(IN|OUT|VNUTR)|^LEFT', n) else 1 if re.search(r'_R_|^RIGHT', n) else 0; z = v[:, 2].mean()
    ok(np.sign(round(z, 1)) == s and (v.min(0) > lo-.05).all() and (v.max(0) < hi+.05).all(), f'{n:18} x {v[:, 0].min():7.2f} .. {v[:, 0].max():6.2f}  y {v[:, 1].min():6.2f} .. {v[:, 1].max():6.2f}  z {v[:, 2].min():7.2f} .. {v[:, 2].max():6.2f}')
_, _, S0 = M.pose({}); mv = {n for n in S if np.abs(S[n]-S0[n]).max() > .01} if S0 else set(); ok(mv == {n for n in L.COLLISION_SHELLS if 'GEAR' in n}, f'shells that move with the gear values: {sorted(mv)}')
print('== 5. keyed values'); want = {0, 3, 5} | (HOSE_ARGS if hoses else BOOM_ARGS if boom else set()) | (MO.ARGS if motion else set())
ok(set(M.args) == want, f'{sorted(M.args, key=str)}; missing {sorted(want-set(M.args)) or "none"}, extra {sorted(set(M.args)-want, key=str) or "none"}')
for a in (0, 3, 5): n = M.args.get(a, ()); g = [q for q in n if not q.startswith('a330_gear')]; ok(bool(n) and not g, f'value {a}: {len(n)} gear nodes{", NOT gear: "+str(g) if g else ""}')
print('== 6. triangles'); T = M.tris(); fam = {}
for n, t in T.items():
    if n.split('#')[0] in L.COLLISION_SHELLS: continue
    f = (n.split('_')+['', ''])[1]; f = 'hoses' if re.search(r'hose|basket|coupling|guard|podlamp', n) or n.startswith('Drogue') else 'engines' if f.startswith(('engine', 'pod')) else f
    fam[f] = fam.get(f, 0)+t
for f, t in fam.items(): print(f'      {f:10}{t:8}  {"budget "+str(L.BUDGET[f])+("  OVER" if t > L.BUDGET[f] else "") if f in L.BUDGET else ""}')
base = sum(fam.get(f, 0) for f in L.BUDGET); ok(base <= sum(L.BUDGET.values()), f'airframe {base} of {sum(L.BUDGET.values())}'); n = sum(T[c] for c in M.shell); ok(n < 400, f'collision shells {n} (limit 400)')
print(f'      whole file without shells {sum(fam.values())}')
print('RESULT', f'FAIL {len(bad)}' if bad else 'PASS'); sys.stdout.flush()
if bad: raise SystemExit(1)
