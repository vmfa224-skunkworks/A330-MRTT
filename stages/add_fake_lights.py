# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Light sprites ("fake lights" of the EDM exporter) at the light positions. Needs Blender with the Eagle Dynamics add-on.
blender -b X.blend -P add_fake_lights.py -- --lights LIGHTS.json --tex v224_fakelight.png --save OUT.blend
LIGHTS.json (written by lights_a330.py) = [{"name":..., "pos":[x,y,z] (Blender axes), "color":"red|green|white|amber", "size":0.6, "luminance":50,
"yaw":deg and "cone":[inner, outer] for a directional light, "minpx" and "maxdist" for the smallest size on screen and the range,
"arg":number for a light that follows a draw value}, ...]. Without "arg" the light is steady."""
import os, sys, json, math, bpy, bmesh
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
LIGHTS = json.load(open(a[a.index('--lights') + 1])); TEX = a[a.index('--tex') + 1]; SAVE = a[a.index('--save') + 1]
from materials.materials import build_material_descriptions
from materials.material_fake_omni import OmniFakeLightsMaterial
from materials.material_fake_spot import SpotFakeLightsMaterial
from edm_materials import strap_shader_group
U = {'red': 0, 'green': 1, 'white': 2, 'amber': 3}
STEM = TEX.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0]
for m in [m for m in bpy.data.materials if m.name.startswith('v224_fake')]: bpy.data.materials.remove(m)      # a second run replaces the lights
if STEM in bpy.data.images: bpy.data.images.remove(bpy.data.images[STEM])
img = bpy.data.images.load(TEX); img.name = STEM
mats = {}


def material(lum, spot, minpx, maxdist):
    """spot = (inner, outer) cone in degrees for a directional light (its Light_Dir child sets the direction), else None"""
    key = (lum, spot, minpx, maxdist)
    if key in mats: return mats[key]
    cls = SpotFakeLightsMaterial if spot else OmniFakeLightsMaterial
    m = bpy.data.materials.new(f'v224_fake{"spot" if spot else "light"}_{lum}_{spot[1] if spot else 0}'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    g = nt.nodes.new(type=cls.node_group_name); strap_shader_group(g, build_material_descriptions()[cls.name])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], g.inputs['Emissive'])
    g.inputs['Luminance'].default_value = lum; g.inputs['MinSizePixels'].default_value = minpx
    g.inputs['MaxDistance'].default_value = maxdist; g.inputs['ShiftToCamera'].default_value = 0.0
    if spot: g.inputs['Inner Angle'].default_value = spot[0]; g.inputs['Outer Angle'].default_value = spot[1]
    nt.links.new(g.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    mats[key] = m; return m


for L in LIGHTS:
    for n in ('Light_Dir_' + L['name'], L['name']):
        if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    me = bpy.data.meshes.new(L['name']); bm = bmesh.new(); bm.verts.new(Vector(L['pos'])); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(L['name'], me); bpy.context.scene.collection.objects.link(ob)
    spot = tuple(L['cone']) if 'yaw' in L else None
    me.materials.append(material(float(L.get('luminance', 50)), spot, L.get('minpx', 4.6 if spot else 5.0), L.get('maxdist', 10000.0)))
    if spot:                                                       # direction = child empty: its local +X, turned (deg, + = to the left) about Z
        d = bpy.data.objects.new('Light_Dir_' + L['name'], None); bpy.context.scene.collection.objects.link(d)
        d.parent = ob; d.location = Vector(L['pos']); d.rotation_euler = (0, 0, math.radians(L['yaw']))
    p = ob.EDMProps; p.SPECIAL_TYPE = 'FAKE_LIGHT'; p.SURFACE_MODE = False; p.TWO_SIDED = False
    u0 = U[L['color']] * 0.25; p.UV_LB = (u0 + .005, 0.0); p.UV_RT = (u0 + .245, 1.0); p.SIZE = float(L.get('size', 0.6))
    if L.get('arg') is not None:
        ob.animation_data_create()
        for f, v in ((100, 0.0), (105, 1.0), (200, 1.0)):          # draw value = frame / 100 - 1
            p.ANIMATED_BRIGHTNESS = v; ob.keyframe_insert(data_path='EDMProps.ANIMATED_BRIGHTNESS', frame=f)
        ob.animation_data.action.name = f"{L['arg']}_{L['name']}"
    print('FAKELIGHT', L['name'], L['color'], L.get('arg'), tuple(round(c, 2) for c in L['pos']))
os.makedirs(os.path.dirname(os.path.abspath(SAVE)), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=SAVE)
