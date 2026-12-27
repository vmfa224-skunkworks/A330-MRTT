#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Runs the whole build chain, one Blender run per stage.

  python3 build.py --blender BLENDER --out DIR [--scale 0.25] [--fin-picture LEFT.png --fin-picture-flip RIGHT.png] [--export] [--from STAGE] [--to STAGE] [--list]

BLENDER = the Blender program (4.5 or 5.x). DIR = an empty folder. --scale = size of the pictures, 1 as in the release;
any other size leaves out the wear stage, which needs full-size pictures.
--fin-picture, --fin-picture-flip = pictures of your own for the left and right side of the fin. --export = also write the .edm files; it needs Eagle Dynamics' add-on
io_scene_edm, enabled in that Blender. Without it the light sprites are left out and the finish stages only check each file.
--from / --to = run only a part of the chain (names: --list). Python needs NumPy and Pillow. A failed stage stops the build."""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description='Builds the A330 MRTT model, hose type and boom type.')
ap.add_argument('--blender', default='blender'); ap.add_argument('--out', default='out'); ap.add_argument('--scale', default='1')
ap.add_argument('--fin-picture'); ap.add_argument('--fin-picture-flip'); ap.add_argument('--export', action='store_true')
ap.add_argument('--from', dest='first'); ap.add_argument('--to', dest='last'); ap.add_argument('--list', action='store_true')
ap.add_argument('--threads', default='0', help='Blender threads, 0 = all'); a = ap.parse_args()
if bool(a.fin_picture) != bool(a.fin_picture_flip): sys.exit('--fin-picture and --fin-picture-flip belong together')
D = Path(a.out).resolve(); S = ROOT/'stages'; M = 'a330mrtt.blend'; F = 'a330_final.blend'; B = 'a330_boom.blend'
chain = []


def blender(name, blend, script, *args):
    chain.append((name, [a.blender, '-b', '-t', a.threads, *([str(D/blend)] if blend else []), '--python-exit-code', '1', '-P', str(script), '--', *map(str, args)]))


def python(name, script, *args): chain.append((name, [sys.executable, '-B', str(S/script), *map(str, args)]))


# model and pictures
python('drogue-texture', 'paint_drogue_texture.py', D/'a330_drogue.png')
python('sprite-texture', 'fakelight_texture.py', D/'v224_fakelight.png')
blender('build', None, ROOT/'build_a330.py', '--out', D)
blender('uv', M, S/'uv_a330.py', '--out', D)
art = ['--fin-picture', Path(a.fin_picture).resolve(), '--fin-picture-flip', Path(a.fin_picture_flip).resolve()] if a.fin_picture else []
for tag, livery, more in (('rcaf', [], []), ('raaf', ['--livery', 'raaf_a39_002'], ['--reuse-ao'])):      # the RCAF run bakes the shading that the RAAF run uses again
    blender(f'paint-{tag}', M, S/'paint_a330.py', '--out', D, '--scale', a.scale, *livery, '--all-windows', *art)
    blender(f'detail-{tag}', M, S/'detail_a330.py', '--out', D, '--scale', a.scale, *livery, '--all-windows', *more)
# the hose type
blender('hoses', M, S/'add_hoses.py', '--out', D/'a330_hoses.blend', '--drogue-png', D/'a330_drogue.png')
blender('lights', 'a330_hoses.blend', S/'lights_a330.py', '--out', D/F)
if a.export: blender('sprites', F, S/'add_fake_lights.py', '--lights', D/'a330_final_lights.json', '--tex', D/'v224_fakelight.png', '--save', D/F)
blender('motion', F, S/'add_motion.py', '--spec', S/'motion_a330.py', '--out', D/F)
if float(a.scale) == 1: blender('weather', F, S/'weather_a330.py', '--src', D, '--out', D/'weathered', '--strength', '0.3', '--base-rough', '0.70')
blender('check-assembly', F, S/'check_assembly.py')
blender('check-hoses', F, S/'check_hoses.py')
# the boom type, made from the finished hose type
blender('boom', F, S/'add_boom.py', '--out', D/B)
blender('check-boom-assembly', B, S/'check_assembly.py')
blender('check-boom', B, S/'check_boom.py')
# levels of detail and export, both types
ed = ['--require-ed'] if a.export else []
for kind, blend, shape in (('hose', F, 'v224_a330mrtt'), ('boom', B, 'v224_a330mrtt_boom')):
    blender(f'finish-{kind}', blend, S/'finish_a330.py', '--out', D/'finish', '--name', shape, *ed)
    for n in (1, 2):
        low = blend.replace('.blend', f'_lod{n}.blend')
        blender(f'lod-{kind}-{n}', blend, S/'lod_a330.py', '--level', n, '--out', D/low)
        blender(f'finish-{kind}-{n}', low, S/'finish_a330.py', '--out', D/'finish', '--name', f'{shape}_lod{n}', *ed)

names = [n for n, _ in chain]
if a.list: print('\n'.join(names)); sys.exit()
for n in (a.first, a.last):
    if n and n not in names: sys.exit(f'no stage called {n}; see --list')
todo = chain[names.index(a.first) if a.first else 0:names.index(a.last)+1 if a.last else None]
(D/'log').mkdir(parents=True, exist_ok=True)
for name, cmd in todo:
    t = time.time(); log = D/'log'/f'{name}.log'
    with open(log, 'w') as f: code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    print(f'{"ok" if code == 0 else "FAILED"}  {name}  {time.time()-t:.0f} s', flush=True)
    if code: sys.exit(''.join(open(log, errors='replace').readlines()[-15:])+f'\nstage {name} failed, see {log}')
print('done:', D)
