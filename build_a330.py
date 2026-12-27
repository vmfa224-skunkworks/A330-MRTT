# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""A330 MRTT, FIRST STAGE of the build chain: five part families + material + connectors + 16 collision shells.
blender -b -P build_a330.py -- --out DIR [--force]          (no input file; Blender 4.5 and 5.x)
Writes DIR/a330mrtt.blend and DIR/a330mrtt_rcaf_gray.png (plain gray placeholder; the paint stage replaces it).
SAVED STATE: frame 200 = every value at +1 = gear DOWN; frame 100 = gear up. No hoses, no lenses, no UV layer on the visible parts.
--force: save even when check_scene fails. Exit 3 on an error (nothing saved). Chain: NOTES.md."""
import sys, os, math, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(HERE, d) for d in ('parts', 'tools', 'stages')]+[HERE]
import bpy, bmesh
from mathutils import Vector
import rlib as R, layout as L, lights_a330 as LT
import part_fuselage, part_wing, part_tail, part_engines, part_gear
GEAR_CELLS = ('FRONT_GEAR_BOX', 'LEFT_GEAR_BOX', 'RIGHT_GEAR_BOX'); WARN = []


def warn(t): WARN.append(t); print('WARNING', t)
def die(t): print('BUILD ERROR', t); sys.stdout.flush(); os._exit(3)     # a plain exception leaves blender -b with exit code 0
def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)


def mark(obj, kind):                                                # EDM exporter: special object types
    if hasattr(obj, 'EDMProps'): obj.EDMProps.SPECIAL_TYPE = kind
    else: obj['EDMProps'] = {'SPECIAL_TYPE': {'COLLISION_SHELL': 4, 'CONNECTOR': 5}[kind]}


def material(out):
    """Principled + Image Texture (image layout.TEXTURE_IMAGE) into Base Color + UV Map node `UVMap`"""
    n = L.TEXTURE_IMAGE; img = bpy.data.images.new(n, 64, 64, alpha=False); img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set([140/255, 143/255, 143/255, 1.0]*(64*64)); img.file_format = 'PNG'; img.filepath_raw = os.path.join(out, n+'.png'); img.save()
    m = R.material(L.MATERIAL, (.26, .275, .275), .5); t = m.node_tree; p = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED')
    i = t.nodes.new('ShaderNodeTexImage'); i.image = img; i.location = (-420, 260)
    u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; u.location = (-650, 260)
    t.links.new(u.outputs['UV'], i.inputs['Vector']); t.links.new(i.outputs['Color'], p.inputs['Base Color']); return m


def connector(name, pos, rot):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = pos; o.rotation_mode = 'XYZ'; o.rotation_euler = rot; o.empty_display_size = .2; mark(o, 'CONNECTOR')


# ------------------------------------------------------------------ collision shells
def shell(name, rings, mat):
    """low closed hull through equal rings of points"""
    b = R.new(); R.loft(b, [[Vector(p) for p in r] for r in rings], cap0='flat', cap1='flat'); bmesh.ops.triangulate(b, faces=list(b.faces)); R.fix_outward(b)
    if any(len(e.link_faces) != 2 for e in b.edges) or b.calc_volume(signed=True) <= 0: die(f'collision shell {name} is not a closed outward solid')
    b.loops.layers.uv.verify(); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.uv_layers[0].name = 'UVMap'
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    if o.name != name or me.name != name: die(f'{name} exists already')
    o.display_type = 'WIRE'; o.hide_render = True; mark(o, 'COLLISION_SHELL')


def shells(mat):
    X = L.X; k = .97                                                # a little inside the skin
    def full(x):                                                    # six-sided tube
        t, b, w = L.fuselage(x); z = (t+b)/2; return [(X(x), y*w*k, z+h*(t-b)/2*k) for y, h in ((-.5, -.92), (.5, -.92), (1, 0), (.5, .92), (-.5, .92), (-1, 0))]
    def half(x, s, floor=None):                                     # upper (s 1) or lower (s -1) half; floor = keel of the belly fairing
        t, b, w = L.fuselage(x); e = (t if s > 0 else floor or b); w = w if floor is None else 3.05
        return [(X(x), y*w*k, h*e*k) for y, h in ((-1, 0), (1, 0), (.95 if floor else .88, .5), (.68 if floor else .5, .97), (-.68 if floor else -.5, .97), (-.95 if floor else -.88, .5))]
    x0, x1 = 6.5, 42.0; keel = L.BELLY['z_bottom']['v'] if isinstance(L.BELLY['z_bottom'], dict) else L.BELLY['z_bottom']; keel = keel if keel < 0 else -keel
    shell('COCKPIT', [full(x) for x in (.25, 2.2, x0)], mat)
    shell('FUSELAGE_TOP', [half(x, 1) for x in (x0, x1)], mat)
    shell('FUSELAGE_BOTTOM', [half(x0, -1), half(16.6, -1), half(20.5, -1, keel), half(30.5, -1, keel), half(35.4, -1), half(x1, -1)], mat)
    shell('TAIL_BOTTOM', [full(x) for x in (x1, 50.0, 57.3)], mat)
    def rib(y):
        a, b = part_wing.chord_at(y); xs = (a-.03*(a-b), a-.35*(a-b), a-.90*(a-b)); z = lambda x, u: part_wing.wing_surface_z(x, y, upper=u)
        return [(xs[0], y, z(xs[0], False)), (xs[1], y, z(xs[1], False)), (xs[2], y, z(xs[2], False)), (xs[2], y, z(xs[2], True)), (xs[1], y, z(xs[1], True)), (xs[0], y, z(xs[0], True))]
    m = lambda r: [(x, -y, z) for x, y, z in r]; yi, yo = (2.4, 9.4, 15.0), (15.0, 28.6); E = L.ENGINE
    for s, g in (('L', lambda r: r), ('R', m)):
        shell(f'WING_{s}_IN', [g(rib(y)) for y in yi], mat); shell(f'WING_{s}_OUT', [g(rib(y)) for y in yo], mat)
        nac = lambda x, r: [(X(E['lip_x']+x), E['y']+r*math.cos(math.tau*(i+.5)/6), E['axis_z']-.12*(r > 1.2)+r*math.sin(math.tau*(i+.5)/6)) for i in range(6)]
        shell(f'ENGINE_{s}_VNUTR', [g(nac(x, r)) for x, r in ((.1, 1.45), (3.4, 1.55), (7.2, .95))], mat)
        def st(y):
            a, b = part_tail.stab_edges(y); z = .0; P = part_tail.stab_planform(); c = P.chord(y, .3).z; t = .055*(b-a); return [(X(a+.02*(b-a)), y, c-t*.6), (X(a+.02*(b-a)), y, c+t*.6), (X(b-.1*(b-a)), y, c+t*.6), (X(b-.1*(b-a)), y, c-t*.6)]
        shell(f'STABILIZER_{s}_IN', [g(st(y)) for y in (.6, 9.2)], mat)
    fin = lambda z, t: [(X(part_tail.fin_le(z)+.1), y, z) for y in (-t, t)]+[(X(part_tail.fin_te(z)-.1), y, z) for y in (t, -t)]
    shell('FIN_L_BOTTOM', [fin(2.5, .32), fin(11.4, .12)], mat)
    for n in GEAR_CELLS:
        o = bpy.data.objects[n]
        if not o.data.materials: o.data.materials.append(mat)       # part_gear leaves them without a material slot
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')


def table():
    fam = {}
    for o in bpy.data.objects:
        if R.is_visual(o) and o.name not in L.COLLISION_SHELLS:
            f = o.name.split('_')[1]; f = 'engines' if f.startswith(('engine', 'pod')) else f; fam.setdefault(f if f in L.BUDGET else 'OTHER', []).append(tris(o))
    print(f'\n{"family":12}{"objects":>8}{"triangles":>11}{"budget":>9}')
    for f in [*L.BUDGET, *(['OTHER'] if 'OTHER' in fam else [])]:
        t = fam.get(f, []); b = L.BUDGET.get(f, 0); print(f'{f:12}{len(t):8}{sum(t):11}{b:9}  {"" if sum(t) <= b else "OVER BUDGET"}')
        if sum(t) > b: warn(f'{f}: {sum(t)} triangles, budget {b}')
    print(f'{"total":12}{sum(map(len, fam.values())):8}{sum(map(sum, fam.values())):11}{sum(L.BUDGET.values()):9}')
    sh = {n: tris(bpy.data.objects[n]) for n in L.COLLISION_SHELLS if n in bpy.data.objects}; miss = set(L.COLLISION_SHELLS)-set(sh)
    if miss: die(f'collision shells missing: {sorted(miss)}')
    print('collision shells', len(sh), sh, 'together', sum(sh.values()))
    if sum(sh.values()) >= 400: die('collision shells: 400 triangles or more')


def main():
    A = sys.argv[sys.argv.index('--')+1:]; out = os.path.abspath(A[A.index('--out')+1]); os.makedirs(out, exist_ok=True)
    R.clear_scene(); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 0, 200; sc.frame_set(200)
    mat = material(out); src = part_fuselage.skin(); ctx = {'body_cutters': [part_gear.cut_wells], 'body_skin': src}
    for m in (part_fuselage, part_wing, part_tail, part_engines, part_gear): print('----', m.__name__); m.build(mat, ctx)
    if src.is_valid: src.free()
    sc.frame_set(200); bpy.context.view_layer.update()
    part_engines.tunnel_check(raises=False)
    P = LT.points()
    for n, (p, r) in LT.connectors(P).items(): connector(n, p, r); print(f'connector {n:16} model {tuple(round(c, 3) for c in p)}  DCS {tuple(round(c, 3) for c in L.dcs(*p))}')
    shells(mat)
    for o in bpy.data.objects:
        if o.type == 'MESH' and [m.name for m in o.data.materials if m] != [L.MATERIAL]: die(f'{o.name}: materials {[m and m.name for m in o.data.materials]}, want {L.MATERIAL} alone')
        if any(abs(o.matrix_parent_inverse[i][j]-(i == j)) > 1e-6 for i in range(4) for j in range(4)): die(f'{o.name}: parent-inverse is not the identity, the exporter ignores it')
        if o.matrix_world.determinant() < 0: die(f'{o.name}: negative scale')
    table()
    try: R.check_scene()
    except R.RlibError as e:
        if '--force' not in A: die(str(e))
        warn('SAVED WITH ERRORS (--force): '+str(e))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'a330mrtt.blend'), relative_remap=True)
    print(f'\nBUILD {"with "+str(len(WARN))+" WARNING(S):" if WARN else "clean"}', *WARN, sep='\n  '); sys.stdout.flush()


if __name__ == '__main__':
    try: main()
    except Exception as e: traceback.print_exc(); die(repr(e))
