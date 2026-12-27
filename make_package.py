#!/usr/bin/env python3
# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Packs a finished build (build.py --export) as an Open Mod Manager package.

  python3 make_package.py --build DIR --texconv TEXCONV [--version NAME]
  python3 make_package.py --build DIR --dds FOLDER [--version NAME]

Converts the pictures in DIR to .dds (BC7), then writes DIR/V224_A330_MRTT_NAME.ozp from them, the .edm files in DIR/finish, the text files in mod/, LICENSE and NOTICE.md.
--dds = a folder with finished .dds files; then no texconv is needed."""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent; TOP = 'V224_A330MRTT'; MOD = f'{TOP}/Mods/aircraft/{TOP}'
WORN = [f'a330mrtt_{l}_gray{s}' for l in ('rcaf', 'raaf') for s in ('', '_wing', '_eng')] + [f'a330mrtt{s}_{m}' for s in ('', '_wing', '_eng') for m in ('nm', 'roughmet')]
PICTURES = {n: 'weathered' for n in WORN} | {'a330_drogue': '.', 'v224_fakelight': '.'}
SHAPES = [f'v224_a330mrtt{t}{l}' for t in ('', '_boom') for l in ('', '_lod1', '_lod2')]
ap = argparse.ArgumentParser(); ap.add_argument('--build', required=True); ap.add_argument('--texconv'); ap.add_argument('--dds'); ap.add_argument('--version', default='own'); a = ap.parse_args()
D = Path(a.build).resolve(); T = Path(a.dds).resolve() if a.dds else D/'dds'
missing = [f'{n}.edm' for n in SHAPES if not (D/'finish'/f'{n}.edm').exists()]
if missing: sys.exit(f'not in {D/"finish"}: {", ".join(missing)}. Run build.py with --export first')
if not a.dds:
    if not a.texconv: sys.exit('give --texconv PROGRAM or --dds FOLDER')
    T.mkdir(parents=True, exist_ok=True)
    for n, sub in PICTURES.items(): subprocess.run([a.texconv, '-nologo', '-f', 'BC7_UNORM', '-m', '0', '-y', '--ignore-srgb', '-o', str(T), str(D/sub/f'{n}.png')], check=True)
missing = [f'{n}.dds' for n in PICTURES if not (T/f'{n}.dds').exists()]
if missing: sys.exit(f'not in {T}: {", ".join(missing)}')
out = D/f'V224_A330_MRTT_{a.version}.ozp'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('modpack.xml', f'<Open_Mod_Manager_Package>\n\t<install>{TOP}</install>\n\t<category>Generic</category>\n\t<description>A330 MRTT, AI tanker, own build "{a.version}".</description>\n</Open_Mod_Manager_Package>\n')
    for p in sorted((ROOT/'mod'/TOP).rglob('*')):
        if p.is_file(): z.write(p, f'{MOD}/{p.relative_to(ROOT/"mod"/TOP).as_posix()}')
    z.write(ROOT/'LICENSE', f'{MOD}/LICENSE.txt'); z.write(ROOT/'NOTICE.md', f'{MOD}/NOTICE.md')
    for n in SHAPES: z.write(D/'finish'/f'{n}.edm', f'{MOD}/Shapes/{n}.edm')
    for n in PICTURES: z.write(T/f'{n}.dds', f'{MOD}/Textures/{n}.dds', zipfile.ZIP_STORED)
print('wrote', out)
