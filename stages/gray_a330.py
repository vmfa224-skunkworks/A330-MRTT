# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""The clean paint once more, for weather_a330.py --base-tone: how much of every texel is the plain gray skin paint.
blender -b a330_final.blend --python-exit-code 1 -P stages/gray_a330.py -- --out DIR --livery rcaf_330003 | raaf_a39_002 [--black] --all-windows [--fin-picture PNG --fin-picture-flip PNG]
This is paint_a330.py itself (same options, same pictures in DIR); --black paints the skin gray as black. Normal minus black = the gray paint's own share of each texel,
with the soft edges of markings, stripes and any fin picture exactly as painted. Give the options of the build; run it twice per livery, into two folders."""
import sys, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surf_a330 as S, paint_a330, paint_raaf

S.save_blend = lambda out: None                      # pictures only
if '--black' in S.args(): paint_a330.C[S.SKIN] = paint_raaf.GRAY = (0, 0, 0)
try: paint_a330.main()
except Exception: import traceback; traceback.print_exc(); S.die('gray_a330 failed')
