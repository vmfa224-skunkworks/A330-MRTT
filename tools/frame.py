# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""For render_r.py: the aircraft's frame (from ../layout.py when it exists) and posing by DCS value.
layout.py names read here, each optional (else the placeholder below, printed as such):
  NOSE_X  LENGTH  HALF_SPAN  FDL_Z (0 = model Z 0 is the fuselage datum line)  GROUND_Z_MAIN  COLLISION_SHELLS
  POD['nose'], POD['tail'], ENGINE (lip_x, y, axis_z), GEAR (nose_x, main_x, main_y)      aim the cameras
  flex_z(y)   the flight bend of the wing
  VIEW = dict(pod=, engine=, nose_gear=, main_gear=, boom=, wing_root=, nose=)   (x, y, z), LEFT side: overrides any aim point
VIEW only aims the cameras: approximate is fine. Keep it fixed once pictures are compared between rounds."""
import os, sys, importlib.util
from types import SimpleNamespace
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path=None):
    path = path or os.path.join(ROOT, 'layout.py'); L = None
    if os.path.exists(path):
        s = importlib.util.spec_from_file_location('_layout', path); L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
    f = SimpleNamespace(NOSE_X=28.0, HALF_SPAN=30.15, LENGTH=58.82, FDL_Z=0.0, GROUND_Z_MAIN=-5.21, flex_z=None); got = []
    for k in vars(f):
        if hasattr(L, k): v = getattr(L, k); setattr(f, k, v if callable(v) else float(v)); got.append(k)
    x = lambda aft: f.NOSE_X-aft; z = f.FDL_Z; g = f.GROUND_Z_MAIN     # placeholders: stations of ref/dims.json
    f.VIEW = dict(pod=(x(31.75), 19.6, z-.3), engine=(x(18.08), 9.37, z-2.55), nose_gear=(x(6.67), 0, g+1.2), main_gear=(x(28.85), 5.34, g+1.2),
                  boom=(x(52), 0, z-.9), wing_root=(x(26), 3.5, z-1.5), nose=(x(3), 0, z-.2))
    try: a, b = L.POD['nose'], L.POD['tail']; f.VIEW['pod'] = tuple((p+q)/2 for p, q in zip(a, b)); got.append('POD')
    except (AttributeError, KeyError, TypeError): pass
    try: e = L.ENGINE; f.VIEW['engine'] = (x(e['lip_x']), e['y'], e['axis_z']); got.append('ENGINE')
    except (AttributeError, KeyError, TypeError): pass
    try: e = L.GEAR; f.VIEW.update(nose_gear=(x(e['nose_x']), 0, g+1.2), main_gear=(x(e['main_x']), e['main_y'], g+1.2)); got.append('GEAR')
    except (AttributeError, KeyError, TypeError): pass
    v = getattr(L, 'VIEW', {}); f.VIEW.update(v); got += ['VIEW.'+k for k in v]; CELLS.update(getattr(L, 'COLLISION_SHELLS', ()))
    print('FRAME', path if L else 'no layout.py', '| from layout:', ', '.join(got) or 'nothing', '| the rest = placeholders in tools/frame.py', flush=True)
    return f


CELLS = {'FUSELAGE_TOP', 'CREW_1', 'ENGINE', 'WING_L', 'WING_R', 'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX', 'HOOK', 'WHEEL_F', 'WHEEL_L', 'WHEEL_R', 'LAUNCH_BAR'}
UP = {0: 0.0, 3: 0.0, 5: 0.0}; DOWN = {0: 1.0, 3: 1.0, 5: 1.0}


def parse_args(A):
    """every --args "0=1,3=1" on the command line -> dict"""
    e = {}
    for i, a in enumerate(A):
        if a == '--args': e.update({int(k): float(v) for k, v in (p.split('=') for p in A[i+1].split(',') if p)})
    return e


def _fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []


class Poser:
    """Hides collision cells and everything but `only` / `hide` prefixes; pose({value: x}) as DCS would
    (action '<number>_name', frame 100 + 100 * x)."""
    def __init__(s, only='', hide=''):
        import bpy
        s.bpy = bpy; only = tuple(filter(None, only.split(','))); hide = tuple(filter(None, hide.split(','))); s.act = {}; s.obj = list(bpy.data.objects); s.wires = []
        for o in s.obj:
            ad = o.animation_data
            if ad and ad.action:
                n = ad.action.name.split('_')[0]
                if n.isdigit(): s.act[o.name] = (int(n), [(f.data_path, f.array_index, f) for f in _fcurves(ad)]); ad.action = None
        s.base = {o.name: o.type == 'MESH' and (o.name.split('.')[0] in CELLS or o.name.endswith('_collision') or not o.data.polygons
                  or bool(only) and not o.name.startswith(only) or bool(hide) and o.name.startswith(hide)) for o in s.obj}
        s.shown = [o for o in s.obj if o.type == 'MESH' and not s.base[o.name]]
        if not s.shown: raise SystemExit(f'nothing to show (only={only} hide={hide}); meshes: {sorted(o.name for o in s.obj if o.type == "MESH")[:40]}')

    def pose(s, args):
        for o in s.obj: o.hide_render = s.base[o.name]
        off = []
        for name, (arg, fcs) in s.act.items():
            o = s.bpy.data.objects[name]; f = 100+100*args.get(arg, 0.0)
            for p, i, fc in fcs:
                v = fc.evaluate(f)
                if p == 'VISIBLE':
                    if v < .5: off.append(o)
                    continue
                q = getattr(o, p)
                if hasattr(q, '__setitem__'): q[i] = v
                else: setattr(o, p, v)
        for o in off:
            for c in [o]+list(o.children_recursive): c.hide_render = True
        for w, o in s.wires: w.hide_render = o.hide_render
        s.bpy.context.view_layer.update()
