# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Finish stage of the A330: checks -> material swap to ED's nodes -> .edm.
  blender -b F.blend --python-exit-code 1 -P stages/finish_a330.py -- --out DIR --name v224_a330mrtt [--no-maps] [--require-ed]
One run per level of detail (F.blend = the finished aircraft, then the two files from lod_a330.py).
  PART 1, plain Blender (runs anywhere): contract of the scene
  PART 2, needs ED's add-on (io_scene_edm): Principled -> EDM_Default_Material: base color, NM, ROUGHMET; *Glow* = emissive from the same picture, 6.7
  PART 3, needs ED's add-on: saves DIR/NAME_edm.blend, writes DIR/NAME.edm
Without the add-on it stops after part 1 with exit 0 and says so; --require-ed turns that into an error. --no-maps lets unpainted builds through.
Map nodes: node names NM and ROUGHMET, images Non-Color, no dot in an image name (exporter cuts there). Never leaves with exit 0 after an error."""
import sys, os, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy
import layout as L, motion_a330 as MO
A = sys.argv[sys.argv.index('--')+1:]; opt = lambda k, d=None: A[A.index(k)+1] if k in A else d
OUT, NAME = os.path.abspath(opt('--out')), opt('--name', L.SHAPE_NAME); NOMAPS = '--no-maps' in A
AIR = ('Airframe', 'Airframe_wing', 'Airframe_eng'); MAPS = (('NM', '_nm', 'Normal (Non-Color)'), ('ROUGHMET', '_roughmet', 'RoughMet (Non-Color)'))
HOSE_ARGS = {v for s in ('left', 'right') for v in (L.HOSE[s]['reel'], *L.HOSE[s]['swing'], L.HOSE[s]['lamp'], *L.HOSE[s]['wave'])}
sc = bpy.context.scene; BOOM = 'a330_boom_lower' in bpy.data.objects; RIG = L.BOOM_RIG      # boom type: rigged by add_boom.py, own entry, own values
ARGS = {0, 3, 5} | MO.ARGS | ({RIG[k]['value'] for k in ('lower', 'telescope', 'pitch', 'side', 'ruddervators')} | {RIG['director']['left'], RIG['director']['right']} if BOOM else HOSE_ARGS); PLUG = set(RIG['connectors'].values()) if BOOM else {'Drogue1', 'Drogue2'}


def die(t): print('FINISH ERROR', t); sys.stdout.flush(); os._exit(3)      # a plain exception leaves blender -b with exit code 0
def kind(o):
    """SPECIAL_TYPE as text, with the add-on (enum) or without (number in a plain custom property)"""
    p = getattr(o, 'EDMProps', None)
    if p is not None and hasattr(p, 'SPECIAL_TYPE'): return p.SPECIAL_TYPE
    p = o.get('EDMProps') or {}; return {4: 'COLLISION_SHELL', 5: 'CONNECTOR', 6: 'FAKE_LIGHT'}.get(p.get('SPECIAL_TYPE'), 'UNKNOWN_TYPE')
def fcurves(ad):
    if hasattr(ad.action, 'fcurves'): return list(ad.action.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); return list(cb.fcurves) if cb else []
def arg_of(o):
    ad = o.animation_data; m = re.match(r'(\d+)_', ad.action.name) if ad and ad.action else None; return int(m[1]) if m else None
def stem(img): return img.name[:-4] if img.name.lower().endswith(('.png', '.dds', '.tga')) else img.name


# ================================================================== PART 1: plain Blender
def check_scene():
    sc.frame_set(100); bpy.context.view_layer.update(); O = list(bpy.data.objects); bad = []
    shells = {o.name for o in O if kind(o) == 'COLLISION_SHELL'}; conn = {o.name for o in O if kind(o) == 'CONNECTOR'}
    if shells != set(L.COLLISION_SHELLS): bad.append(f'collision shells: missing {sorted(set(L.COLLISION_SHELLS)-shells)}, extra {sorted(shells-set(L.COLLISION_SHELLS))}')
    lua = re.sub(r'--[^\n]*', '', open(os.path.join(os.path.dirname(HERE), 'mod', L.TYPE_NAME, 'entry.lua')).read())
    want = set(re.findall(r'connector\s*=\s*"(\w+)"', lua)) | PLUG | set(L.SPARE_CONNECTORS)
    if conn != want: bad.append(f'connectors: missing {sorted(want-conn)}, extra {sorted(conn-want)}')
    for o in O:
        if o.name not in sc.objects: bad.append(f'{o.name}: not in the scene, the exporter would not see it')
        if o.modifiers or o.constraints: bad.append(f'{o.name}: modifiers or constraints left')
        if re.search(r'\.\d{3}$', o.name): bad.append(f'{o.name}: numbered copy')
        if any(abs(o.matrix_parent_inverse[i][j]-(i == j)) > 1e-6 for i in range(4) for j in range(4)): bad.append(f'{o.name}: parent inverse is not the identity')
        if o.matrix_basis.determinant() <= 0: bad.append(f'{o.name}: negative or zero scale at value 0')
        if o.animation_data and o.animation_data.action and arg_of(o) is None: bad.append(f'{o.name}: action {o.animation_data.action.name} has no value number')
        if o.type != 'MESH' or kind(o) == 'FAKE_LIGHT': continue
        me = o.data
        if not me.polygons: bad.append(f'{o.name}: no faces'); continue
        if len(o.material_slots) != 1 or not o.material_slots[0].material: bad.append(f'{o.name}: {len(o.material_slots)} material slots, want one'); continue
        if any(p.material_index for p in me.polygons): bad.append(f'{o.name}: material index beyond its slot')
        if not NOMAPS and [u.name for u in me.uv_layers] != ['UVMap']: bad.append(f'{o.name}: UV layers {[u.name for u in me.uv_layers]}')
        if o.name not in shells and not all(p.use_smooth for p in me.polygons): bad.append(f'{o.name}: flat faces (rule: all smooth, hard edges marked sharp)')
        m = o.material_slots[0].material.name
        if o.name not in shells and m not in AIR+('Drogue', 'DrogueGlow'): bad.append(f'{o.name}: material {m}')
        if 'Glow' in m and '_on' not in o.name: bad.append(f'{o.name}: glows but is not an _on part')
    args = {arg_of(o) for o in O}-{None}
    if args != ARGS: bad.append(f'values {sorted(args)}, want {sorted(ARGS)}')
    if BOOM and not NAME.startswith(L.SHAPE_NAME_BOOM): bad.append(f'boom rig, but the file would be called {NAME}')
    if bad: die(f'{len(bad)} faults:\n  '+'\n  '.join(bad[:40]))
    print(f'FINISH scene ok: {len(shells)} shells, {len(conn)} connectors, {sum(kind(o) == "FAKE_LIGHT" for o in O)} fake lights, values {sorted(args)}'); return shells


GONE = set()
def never_drawn():
    """parts whose VISIBLE is off at every key (the last hose link of each side) and joints that then carry nothing: left out of the file"""
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.animation_data and o.animation_data.action]:
        c = [c for c in fcurves(o.animation_data) if c.data_path == 'VISIBLE']
        if c and all(k.co[1] < .5 for k in c[0].keyframe_points): GONE.add(o.name); bpy.data.objects.remove(o, do_unlink=True)
    n = len(GONE)
    while n:
        e = [o for o in bpy.data.objects if o.type == 'EMPTY' and not o.children and kind(o) != 'CONNECTOR' and not o.name.startswith('Light_Dir') and arg_of(o) is not None]
        for o in e: GONE.add(o.name); bpy.data.objects.remove(o, do_unlink=True)
        if not e: break
    if GONE: print('FINISH never drawn, left out:', sorted(GONE))


def map_nodes(shells):
    """material -> [(node, ED socket)]; every fault stops the build before anything is changed"""
    F = {}
    for mn in AIR:
        mat = bpy.data.materials.get(mn)
        if mat is None:
            if NOMAPS and mn != AIR[0]: continue
            die(f'no material {mn}: the surface stages did not run')
        T = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]; F[mn] = []
        for nn, suf, sock in MAPS:
            n = next((n for n in T if n.name == nn), None) or next((n for n in T if stem(n.image).endswith(suf)), None)
            if n is None:
                if NOMAPS: continue
                die(f'{mn}: no Image Texture node "{nn}"')
            if n.image.colorspace_settings.name != 'Non-Color': die(f'{n.image.name}: color space {n.image.colorspace_settings.name}, must be Non-Color')
            F[mn].append((n, sock))
    for i in bpy.data.images:
        if i.users and i.type == 'IMAGE' and '.' in stem(i): die(f'image {i.name}: the exporter cuts names at a dot')
    return F


# ================================================================== PART 2 and 3: ED's add-on
def swap(F):
    from materials.materials import build_material_descriptions
    from materials.material_default import DefaultMaterial
    from edm_materials import strap_shader_group
    for mat in sorted({s.material for o in bpy.data.objects if o.type == 'MESH' for s in o.material_slots if s.material}, key=lambda m: (m.name not in AIR, m.name)):
        nt = mat.node_tree; pb = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if pb is None: continue                                       # fake lights already carry ED's nodes
        maps = [n for n, _ in F.get(mat.name, ())]; src = next((l.from_node for l in nt.links if l.to_node == pb and l.to_socket.name == 'Base Color'), None)
        while src is not None and src.type != 'TEX_IMAGE' and any(i.is_linked for i in src.inputs): src = next(i.links[0].from_node for i in src.inputs if i.is_linked)
        tex = src if src is not None and src.type == 'TEX_IMAGE' else next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n not in maps), None)
        if tex is None or tex.image is None or tex in maps: die(f'{mat.name}: no base color picture')
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        for n in [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']: nt.nodes.remove(n)
        edm = nt.nodes.new(type=DefaultMaterial.node_group_name); strap_shader_group(edm, build_material_descriptions()[DefaultMaterial.name])
        def link(s, name):
            if name not in edm.inputs: die(f'ED node has no input "{name}"; it has {[i.name for i in edm.inputs]}')
            nt.links.new(s, edm.inputs[name])
        link(tex.outputs['Color'], 'Base Color')
        if 'Glow' in mat.name: link(tex.outputs['Color'], 'Emissive'); edm.inputs['Emissive Value'].default_value = 6.7
        for n, sock in F.get(mat.name, ()):
            if not n.inputs['Vector'].is_linked and tex.inputs['Vector'].is_linked: nt.links.new(tex.inputs['Vector'].links[0].from_socket, n.inputs['Vector'])
            link(n.outputs['Color'], sock)
        nt.links.new(edm.outputs[0], out.inputs['Surface'])
        print('EDM material', mat.name, 'base', tex.image.name, 'maps', [n.image.name for n in maps], 'emissive 6.7' if 'Glow' in mat.name else '')


def own_collection():
    """every object into one ordinary collection: the exporter writes only objects in a visible collection, and without a window the root 'Scene Collection' does not count as visible"""
    c = bpy.data.collections.new('A330'); sc.collection.children.link(c)
    for o in list(sc.objects):
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o)
    bpy.context.view_layer.update(); lc = bpy.context.view_layer.layer_collection.children['A330']
    if not lc.visible_get(): die('the collection of the export is not visible')
    if len(c.objects) != len(bpy.data.objects): die(f'{len(c.objects)} of {len(bpy.data.objects)} objects in the export')


def export():
    own_collection()
    bpy.context.preferences.addons['io_scene_edm'].preferences.run_viewer_flag = False      # never ModelViewer from a headless run
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME+'_edm.blend')); f = os.path.join(OUT, NAME+'.edm')
    if os.path.exists(f): os.remove(f)
    try: r = bpy.ops.edm.export(filepath=f)
    except Exception as e: die('export: '+repr(e)[:1500])
    print('EDMEXPORT', NAME, r)
    if 'FINISHED' not in r or not os.path.exists(f): die('no EDM written')
    n = os.path.getsize(f)
    if n < 300000: die(f'{f} has only {n} bytes: objects are missing')


def main():
    os.makedirs(OUT, exist_ok=True); shells = check_scene(); never_drawn(); F = map_nodes(shells)
    for n in shells: o = bpy.data.objects[n]; o.hide_render = True; o.data.materials.clear(); o.data.materials.append(bpy.data.materials[AIR[0]])
    if NOMAPS:
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.data.polygons and not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')      # unpainted test build: the exporter refuses a mesh without UVs
    if 'io_scene_edm' not in bpy.context.preferences.addons:
        if '--require-ed' in A: die('ED\'s add-on io_scene_edm is not enabled')
        print('FINISH part 1 done. Parts 2 and 3 (material swap, export) SKIPPED: no ED add-on in this Blender'); return
    swap(F); export()


try: main()
except Exception as e: import traceback; traceback.print_exc(); die(repr(e))
sys.stdout.flush()
