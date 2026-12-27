# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT: the one file of shared numbers. Pure Python + json, no bpy: importable anywhere.

Every measured number lives in ref/dims.json (each with source and confidence) and is read
here with R('section.key'). This file adds only the DECISIONS: the model frame, the flight shape of the wing, the pod / hose
contract, names and budgets. A part builder imports this file and never re-types one of these numbers.

Reference frame (ref/REFERENCE.md, dims.json): x = meters AFT of the nose tip, y = meters LEFT of the centerline,
z = meters above the fuselage datum line (FDL = center of the 5.64 m circle), fuselage level.
Model frame (Blender): +X forward, +Y LEFT, +Z up, meters.      X = NOSE_X - x      Y = y      Z = z
DCS frame: x forward, y up, z right:  DCS (x, y, z) = model (X, Z, -Y).
"""
import json
import os
from bisect import bisect_right

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, 'ref', 'dims.json')) as _f:
    DIMS = json.load(_f)


def R(path):
    """measured value from ref/dims.json, e.g. R('engine.y') -> 9.37 ; R('wing.planform') -> list of dicts"""
    o = DIMS
    for p in path.split('.'):
        o = o[p]
    return o['v'] if isinstance(o, dict) and 'v' in o else o


# ------------------------------------------------------------------ frame (DECISION)
NOSE_X = 28.0                         # model origin = on the FDL, 28.0 m aft of the nose tip (close to the main gear, 28.85)
LENGTH = R('overall.length')          # 58.82 (fin trailing tip overhangs the tail cone; cone ends at x 57.51)
TAIL_X = NOSE_X - LENGTH
HALF_SPAN = R('overall.span') / 2     # 30.15 at the winglet tips
FUSE_R = R('overall.fuselage_diameter') / 2   # 2.82


def X(x_ref):
    """reference x (aft of the nose tip) -> model X"""
    return NOSE_X - x_ref


def P(x_ref, y, z):
    """reference point -> model point"""
    return (NOSE_X - x_ref, y, z)


def dcs(X_, Y_, Z_):
    """model point -> DCS (x fwd, y up, z right)"""
    return (X_, Z_, -Y_)


def _interp(xs, vs, x):
    if x <= xs[0]: return vs[0]
    if x >= xs[-1]: return vs[-1]
    i = bisect_right(xs, x)
    return vs[i - 1] + (vs[i] - vs[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])


# ------------------------------------------------------------------ ground (REAL, static on wheels)
# The real aircraft parks 0.45 deg nose down. Wheel bottoms: nose gear on Z = GROUND_Z_NOSE, main gear on Z = GROUND_Z_MAIN.
GROUND_Z_NOSE = R('overall.ground_z_at_nose_gear')     # -5.04 at x_ref 6.67
GROUND_Z_MAIN = R('overall.ground_z_at_main_gear')     # -5.21 at x_ref 28.85
GEAR = dict(nose_x=R('nose_gear.x'), main_x=R('main_gear.x'), main_y=R('main_gear.y'),
            nose_wheel_spacing=R('nose_gear.wheel_spacing'), nose_tire=(1.05, 0.395),
            main_axle_spacing=R('main_gear.axle_spacing'), main_wheel_spacing=R('main_gear.wheel_spacing'),
            main_tire=(1.40, 0.53))                    # printed stations win over the side view


# ------------------------------------------------------------------ fuselage (REAL): control values, fit fair curves through them
def fuselage(x_ref):
    """(z_top, z_bot, half_width) of the body WITHOUT the belly fairing at a reference station"""
    nose, tail = R('fuselage.nose_profile'), R('fuselage.tail_profile')
    if x_ref <= nose[-1]['x']: t = nose
    elif x_ref >= tail[0]['x']: t = tail
    else: return (FUSE_R, -FUSE_R, FUSE_R)
    xs = [p['x'] for p in t]
    return tuple(_interp(xs, [p[k] for p in t], x_ref) for k in ('z_top', 'z_bot', 'half_width'))


BELLY = R('fuselage.belly_fairing')   # x_start, x_end, z_bottom, half_width_max, bottom_flat_half_width, corner_radius, x_deepest

# ------------------------------------------------------------------ wing (REAL planform + DECISION: flight shape)
WING_PLANFORM = R('wing.planform')    # list of dict: y, x_le, x_te, chord, z_upper_front_sil, z_lower_front_sil, t_over_c_est
# DECISION: the wing is built in its FLIGHT shape, because the aircraft is looked at for minutes from a
# receiver's seat and for seconds on the ground. The drawings show the ground shape; photos (two camera fits) show the tip
# 1.07 to 1.44 m higher in flight. Every z on the wing and everything hanging from it (engines stay: see below, flap
# fairings, pods, winglets) gets flex_z(y) added to its drawn z.
FLEX_TIP = R('wing.flight_tip_rise_vs_drawing')        # 1.2 m at y = HALF_SPAN
FLEX_Y0 = FUSE_R                                       # no bending inside the fuselage


def flex_z(y):
    """added Z of the flight-shape wing at span station y (either sign): 0 at the fuselage side, FLEX_TIP at the tip"""
    a = abs(y)
    if a <= FLEX_Y0: return 0.0
    t = (a - FLEX_Y0) / (HALF_SPAN - FLEX_Y0)
    return FLEX_TIP * t * t


WINGLET = R('wing.winglet')
FLAP_FAIRINGS = R('wing.flap_fairings')                # four per wing; z_bottom is DRAWN z: add flex_z(y)
CONTROL_SPANS = R('wing.control_spans')
CONTROL_CHORDS = R('wing.control_chords')

# ------------------------------------------------------------------ tail (REAL). Short fin: 8.80 m, tip z +11.62.
FIN = DIMS['fin']
TAILPLANE = DIMS['tailplane']

# ------------------------------------------------------------------ engines (REAL): Trent 772B, NOT round (lower lobe, AC p210)
ENGINE = dict(y=R('engine.y'), lip_x=R('engine.intake_top_lip_x'), exit_x=R('engine.exit_x'), length=R('engine.length'),
              axis_z=R('engine.axis_z') + flex_z(R('engine.y')),      # +0.07: the engine rides the bending wing
              side_profile=R('engine.side_profile'), section_AA=R('engine.section_AA'), section_BB=R('engine.section_BB'),
              throat_d=R('engine.intake_throat_diameter'), exit_d=R('engine.exit_diameter'), fan_d=2.47,
              scarf_deg=R('engine.lip_scarf_deg'), pylon=R('engine.pylon_plan'))

# ------------------------------------------------------------------ pods and hoses (REAL station + CONTRACT for the hose stage)
_PY = R('pod.y')                                       # 19.6 m (65.0 % of semi-span), +-0.15: two camera fits + A340 hard point
_PF = flex_z(_PY)                                      # 0.45: matches the wing bend the camera fits saw at the pod (0.46 / 0.61)
POD = dict(
    y=_PY, length=R('pod.length'), diameter=R('pod.diameter'), pitch_deg_nose_down=R('pod.pitch_deg_nose_down'),
    nose=P(R('pod.x_nose_spinner'), _PY, R('pod.axis_z_nose') + _PF),      # LEFT pod, model frame; right pod = mirror in Y
    tail=P(R('pod.x_tail'), _PY, R('pod.axis_z_tail') + _PF),
    stations=R('pod.stations_from_nose'), rat=R('pod.rat'), pylon=R('pod.pylon'),
    # CONTRACT (shared by the engines family and the hose stage):
    # the hose tunnel is a straight cup in the lower aft pod. `exit` = center of its aft opening, `axis` = unit vector the
    # hose leaves along (aft and slightly up, parallel to the pod axis), `tunnel_radius` = clear inner radius, `tunnel_depth`
    # = clear length forward of `exit` along -axis. Nothing may cross that cylinder. The tunnel is open downward over pod
    # stations 4.6 to 5.8 m from the nose like the real pod (the stowed basket shows from below).
    exit=P(34.4, _PY, -0.71 + _PF),                    # lower edge measured at z -0.95 (drawn) -> center 0.24 above it
    axis=(-0.99881, 0.0, 0.04885),                     # aft, 2.8 deg up
    tunnel_radius=0.24, tunnel_depth=1.30,
    lamps=dict(count=3, stations=(5.1, 5.5)),          # three signal lamps per side of the aft pod; colors assumed red/amber/green
)
HOSE = dict(
    trail_max=R('hose.trail_max'),                     # 27.4 m published (90 ft)
    basket_aft=25.5, basket_down=4.5,                  # DECISION: free-trailing basket relative to POD['exit'] (photos: 25.5 aft,
                                                       # 3.5 down in a fly-past, about 6 down in contact); straight line 25.9 m
    basket_diameter=R('hose.drogue_diameter'), basket_length=R('hose.drogue_length'),
    coupling_diameter=R('hose.coupling_diameter'), hose_diameter=R('hose.hose_diameter'),
    # DCS draw arguments: basket 1 = LEFT pod, basket 2 = RIGHT pod
    left=dict(connector='Drogue1', reel=42, swing=(43, 44), lamp=72, wave=(950, 951, 952)),
    right=dict(connector='Drogue2', reel=71, swing=(47, 48), lamp=72, wave=(953, 954, 955)),   # both pods show 72: the game does not drive 73 on a hose tanker
)


def basket_point(side='left'):
    """model-frame point of the trailed basket coupling (= Lua refueling point, = connector Drogue1 / Drogue2 at reel = 1)"""
    ex = POD['exit']
    s = 1 if side == 'left' else -1
    return (ex[0] - HOSE['basket_aft'], s * ex[1], ex[2] - HOSE['basket_down'])


# ------------------------------------------------------------------ boom (REAL, photo fits +-0.4 m), stowed and static
BOOM = DIMS['boom']

# ------------------------------------------------------------------ BOOM TYPE (second aircraft type)
# In DCS a tanker type is boom OR hose. The boom type is a second type with its OWN .edm: the boom and the hoses use the
# values 42 to 44 and 71 for different movements, so the boom .edm carries the
# pods with the baskets stowed as STATIC parts and no hose nodes; the hose .edm keeps the boom static.
# All boom values at 0 = stowed = the pose the part module builds.
# Seen in the game: the receiver puts its receptacle where the nozzle of this model sits at 42 = 0.9, 43 = 0, and the game then
# moves 42 / 43 / 44 so that the nozzle follows the receptacle. The tube has 5.84 m of travel (42 from 0.741 to 1.0).
TYPE_NAME_BOOM, SHAPE_NAME_BOOM = 'V224_A330MRTT_BOOM', 'v224_a330mrtt_boom'
BOOM_RIG = dict(
    pivot=(-18.43, 0.0, -1.94),                 # model frame (X fwd, Y left, Z up) = DCS (-18.43, -1.94, 0); from the photo fits
    stowed_up_deg=15.4,                         # boom axis above level when stowed (value 42 = 0)
    lower=dict(value=42, v0=0.0, v1=0.7, down_deg=30.2),         # 42: 0 -> 0.7 swings from 15.4 up to 30.2 DOWN
    telescope=dict(value=42, v0=0.741, v1=1.0, travel=5.84),     # 42: 0.741 -> 1.0 slides the inner tube out by `travel` m: 
    pitch=dict(value=43, deg_per_unit=12.5),                     # + = up, about the pivot's lateral axis
    side=dict(value=44, deg_per_unit=12.5, axis_tilt_deg=10.0),  # + = toward the RIGHT wing, about the tilted boom's own up axis
    ruddervators=dict(value=71, deg_per_unit=60.0, trim_lower_deg=-30.0, trim_pitch_deg=11.0),   # the game does not fly them: the model trims them itself, trailing edge 30 deg up when lowered, 11 back at 43 = +1
    director=dict(left=73, right=74, bands=(0.01, 0.2, 0.4, 0.6, 0.8, 1.01)),   # five lamps per belly strip, 0 = all off. 73 lights lamp 1 (FRONT) in the first band .. lamp 5 in the last; 74 runs the OTHER way (lamp 5 = rear first .. lamp 1)
    shell_length=11.76, tube_min_length=6.5,                     # pivot to the open mouth; the inner tube must be longer than its travel
    refuel_point_dcs=(-29.61, -7.58, 0.0),                       # the Lua refueling point = the nozzle at 42 = 0.9, 43 = 0
    connectors=dict(nozzle='AIR_REFUELING_BOOM', joint='AIR_REFUELING_BOOM_JOINT'),
    # object names the fuselage family delivers (static in the hose type, rigged by stages/add_boom.py in the boom type):
    objects=dict(housing='a330_fuselage_boomhousing',            # fixed to the body: hinge housing / yoke fairing
                 shell='a330_fuselage_boom',                     # the moving shell, origin AT the pivot, with the latch pegs
                 tube='a330_fuselage_boomtube',                  # telescoping inner tube with the nozzle end, origin AT the pivot, slides along the shell axis
                 mouth='a330_fuselage_boommouth_dark',           # dark lining of the open aft mouth, moves with the shell
                 rudL='a330_fuselage_ruddervatorL_dark', rudR='a330_fuselage_ruddervatorR_dark',   # each its own object, origin on its hinge line
                 lampsL='a330_fuselage_pdlL%d', lampsR='a330_fuselage_pdlR%d'),                    # five lamp lenses per belly strip, %d = 1 (front) .. 5
)

# ------------------------------------------------------------------ names, budgets
SHAPE_NAME = 'v224_a330mrtt'          # .edm file name (DCS keys aircraft data on it: must be unique)
TYPE_NAME = 'V224_A330MRTT'
MATERIAL = 'Airframe'
TEXTURE_IMAGE = 'a330mrtt_rcaf_gray'
BUDGET = dict(fuselage=16800, wing=24000, tail=6000, engines=20000, gear=16000)   # triangles, top level of detail
SPARE_CONNECTORS = ['BANO_0', 'BANO_3']      # in the model, but no game light hangs on them: a light beside the open exhaust tube would light its inside
COLLISION_SHELLS = ['COCKPIT', 'FUSELAGE_TOP', 'FUSELAGE_BOTTOM', 'TAIL_BOTTOM', 'WING_L_IN', 'WING_R_IN', 'WING_L_OUT',
                    'WING_R_OUT', 'ENGINE_L_VNUTR', 'ENGINE_R_VNUTR', 'FIN_L_BOTTOM', 'STABILIZER_L_IN', 'STABILIZER_R_IN',
                    'FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX']       # exactly the cells in mod/V224_A330MRTT/entry.lua

if __name__ == '__main__':
    print('nose X %.2f  tail X %.2f  half span %.2f' % (NOSE_X, TAIL_X, HALF_SPAN))
    for x in (0.5, 3, 9.4, 30, 40, 50, 57):
        print('fuselage(%5.1f) = %s' % (x, tuple(round(v, 2) for v in fuselage(x))))
    for y in (2.82, 9.37, 19.6, 30.15):
        print('flex_z(%5.2f) = %.2f' % (y, flex_z(y)))
    print('engine axis z %.2f' % ENGINE['axis_z'])
    for k in ('nose', 'tail', 'exit'):
        print('pod', k, tuple(round(v, 2) for v in POD[k]))
    print('basket L', tuple(round(v, 2) for v in basket_point('left')), ' DCS', tuple(round(v, 2) for v in dcs(*basket_point('left'))))
    print('basket R', tuple(round(v, 2) for v in basket_point('right')), ' DCS', tuple(round(v, 2) for v in dcs(*basket_point('right'))))
