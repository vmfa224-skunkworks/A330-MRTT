# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""What turns on the A330, for stages/add_motion.py (--spec) and for every check that wants the values. All places come from the numbers the parts were built with (parts/part_engines.py, layout.py).
Two engine fans (Trent 700, 20 blades as modeled) and the two-blade ram-air propellers on the nose of both wing pods. Both aircraft types carry both (the boom type is rigged from the finished hose aircraft).
TURNS: the game runs value 41 from 0 to 1 in exactly 5 s, airborne with the gear up, and holds it still on the ground and with the gear down.
  fan: blades 18 degrees apart, 5 turns = 6 degrees per picture at 60 a second (0.33 of a spacing), forward at every rate from 60 up; 1 turn a second.
  pod propeller: 2 blades, 24 turns = 28.8 degrees at 60 (0.16 of 180), 4.8 turns a second.
SENSE: the right-hand parts are built as mirror images, so their leading edges ask for the other way round: left 1, right -1 (the stage tests it).
SECOND NODE, fans only: 370 (left engine) / 371 (right), one turn, inside the 41 node. The game leaves these two values at 0 on this aircraft."""
import os, sys, re
_R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [p for p in (_R,) if p not in sys.path]
ARG, ARG2, TURNS, POD_TURNS = 41, (370, 371), 5, 24
ARGS = {ARG, *ARG2}; NAME, POD_NAME = 'a330_engine%s_rotor', 'a330_pod%s_rotor'


def spec():
    import layout as L
    # read from the part file as text: importing it pulls in the whole modeling library
    t = open(os.path.join(_R, 'parts', 'part_engines.py')).read(); fs = float(re.search(r'^FAN = \(([\d.]+), E\[.fan_d.\]/2\)', t, re.M)[1]); hs = float(re.search(r'^HUB_S = ([\d.]+)', t, re.M)[1]); nb = int(re.search(r'for k in range\((\d+)\):\n\s+g = tau\*k/\1;', t)[1])
    E, P = L.ENGINE, L.POD; n = sum(c*c for c in P['axis'])**.5; ax = [c/n for c in P['axis']]; hub = [p+a*hs for p, a in zip(P['nose'], ax)]; rf = E['fan_d']/2; out = []
    for s, k, a2 in ((1, 'L', ARG2[0]), (-1, 'R', ARG2[1])):
        out.append(dict(name=NAME % k, source=f'a330_engine{k}_core_dark', mode='split', hub=(L.X(E['lip_x'])-fs, s*E['y'], E['axis_z']), axis=(1, 0, 0),
                        window=(-.7, .9, 1.6), pieces=nb+1, tris=736, blades=nb, sense=s,                  # the blades and the spinner with its backing disc; bulkhead and plug in the nozzle stay
                        turns=TURNS, arg=ARG, turns2=1, arg2=a2, casing=[f'a330_engine{k}_cowl'], gap=.001, bury=.05, rim=(-.11, rf+.02, 24)))
        out.append(dict(name=POD_NAME % k, source=f'a330_pod{k}_turbine', mode='whole', hub=(hub[0], s*hub[1], hub[2]), axis=(-ax[0], -s*ax[1], -ax[2]), blades=2, sense=s,
                        turns=POD_TURNS, arg=ARG, casing=[f'a330_pod{k}_body'], gap=.002))
    return out
