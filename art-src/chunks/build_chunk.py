"""Rift Dash — Emberlight street chunk builder.
Run: blender -b --python build_chunk.py
Blender coords: X right, Y = down the track (glTF -Z), Z up. Chunk spans Y 0..32.
"""
import functools, builtins
print = functools.partial(builtins.print, flush=True)
import bpy, bmesh, os, math, time, random
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(ROOT, 'rift-dash', 'public', 'models', 'props')
OUT = os.path.join(ROOT, 'out')
TEX = os.path.join(OUT, 'tex')
os.makedirs(TEX, exist_ok=True)
LEN, HALF_W = 32.0, 13.0
PLAT_H = 0.6
TEX_RES = 512
LM_RES = 1024
LM_SAMPLES = int(os.environ.get('LM_SAMPLES', 128))
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
if os.environ.get('USE_GPU'):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
    print('CYCLES devices:', [d.name for d in prefs.devices if d.use])
else:
    scene.cycles.device = 'CPU'  # Metal hangs in -b mode on this Mac


def link(nt, a, b):
    nt.links.new(a, b)


# ---------------------------------------------------------------- procedural materials
def torus_coords(nt, scale):
    """Seamless 4D coords from UV: (cos u, sin u, cos v) + W=sin v, times radius."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); link(nt, tc.outputs['UV'], sep.inputs[0])
    def trig(src, fn):
        m = nt.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = 2 * math.pi
        link(nt, src, m.inputs[0])
        t = nt.nodes.new('ShaderNodeMath'); t.operation = fn; link(nt, m.outputs[0], t.inputs[0])
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; s.inputs[1].default_value = scale
        link(nt, t.outputs[0], s.inputs[0])
        return s.outputs[0]
    cu, su = trig(sep.outputs['X'], 'COSINE'), trig(sep.outputs['X'], 'SINE')
    cv, sv = trig(sep.outputs['Y'], 'COSINE'), trig(sep.outputs['Y'], 'SINE')
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    link(nt, cu, comb.inputs[0]); link(nt, su, comb.inputs[1]); link(nt, cv, comb.inputs[2])
    return comb.outputs[0], sv, tc.outputs['UV']


def noise4(nt, vec, w, scale, detail=6, rough=0.55):
    n = nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'
    link(nt, vec, n.inputs['Vector']); link(nt, w, n.inputs['W'])
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    return n


def ramp(nt, src, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    link(nt, src, r.inputs['Fac'])
    return r


def mix_rgb(nt, fac, a, b, mode='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: link(nt, fac, m.inputs['Factor'])
    for sock, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, tuple): sock.default_value = (*v, 1)
        else: link(nt, v, sock)
    return m.outputs[2]


def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    link(nt, bsdf.outputs[0], out.inputs['Surface'])
    return m, nt, bsdf


def proc_stone_flags():
    m, nt, b = new_mat('proc_stone_flags')
    vec, w, uv = torus_coords(nt, 1.6)
    brick = nt.nodes.new('ShaderNodeTexBrick')  # 4 x 8 flags per tile -> tiles
    link(nt, uv, brick.inputs['Vector'])
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Brick Width'].default_value = 0.25
    brick.inputs['Row Height'].default_value = 0.125
    brick.inputs['Mortar Size'].default_value = 0.008
    brick.inputs['Mortar Smooth'].default_value = 0.3
    brick.inputs['Color1'].default_value = (0.30, 0.28, 0.26, 1)
    brick.inputs['Color2'].default_value = (0.20, 0.19, 0.19, 1)
    brick.inputs['Mortar'].default_value = (0.05, 0.045, 0.04, 1)
    brick.offset_frequency = 2; brick.squash_frequency = 2
    n1 = noise4(nt, vec, w, 3.0)
    n2 = noise4(nt, vec, w, 14.0, 8, 0.7)
    grime = ramp(nt, n1.outputs['Fac'], [(0.35, (1, 1, 1)), (0.7, (0.55, 0.5, 0.45))])
    col = mix_rgb(nt, 1.0, brick.outputs['Color'], grime.outputs['Color'], 'MULTIPLY')
    speck = ramp(nt, n2.outputs['Fac'], [(0.4, (0.85, 0.85, 0.85)), (0.65, (1.1, 1.08, 1.05))])
    col = mix_rgb(nt, 1.0, col, speck.outputs['Color'], 'MULTIPLY')
    link(nt, col, b.inputs['Base Color'])
    rr = ramp(nt, n2.outputs['Fac'], [(0.3, (0.7, 0.7, 0.7)), (0.7, (0.95, 0.95, 0.95))])
    link(nt, rr.outputs['Color'], b.inputs['Roughness'])
    h = nt.nodes.new('ShaderNodeMath'); h.operation = 'ADD'
    link(nt, brick.outputs['Fac'], h.inputs[0])  # mortar fac (1 in mortar)
    hn = nt.nodes.new('ShaderNodeMath'); hn.operation = 'MULTIPLY'; hn.inputs[1].default_value = 0.25
    link(nt, n2.outputs['Fac'], hn.inputs[0]); link(nt, hn.outputs[0], h.inputs[1])
    bump = nt.nodes.new('ShaderNodeBump'); bump.invert = True
    bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.02
    link(nt, h.outputs[0], bump.inputs['Height']); link(nt, bump.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = 0.0
    return m


def proc_stone_blocks():
    m, nt, b = new_mat('proc_stone_blocks')
    vec, w, uv = torus_coords(nt, 1.6)
    brick = nt.nodes.new('ShaderNodeTexBrick')
    link(nt, uv, brick.inputs['Vector'])
    brick.inputs['Brick Width'].default_value = 0.5
    brick.inputs['Row Height'].default_value = 0.25
    brick.inputs['Mortar Size'].default_value = 0.012
    brick.inputs['Color1'].default_value = (0.36, 0.31, 0.27, 1)
    brick.inputs['Color2'].default_value = (0.24, 0.22, 0.21, 1)
    brick.inputs['Mortar'].default_value = (0.06, 0.05, 0.045, 1)
    brick.inputs['Bias'].default_value = 0.2
    brick.offset_frequency = 2
    n1 = noise4(nt, vec, w, 4.0)
    n2 = noise4(nt, vec, w, 20.0, 10, 0.75)
    soot = ramp(nt, n1.outputs['Fac'], [(0.3, (1, 0.97, 0.94)), (0.75, (0.45, 0.42, 0.4))])
    col = mix_rgb(nt, 1.0, brick.outputs['Color'], soot.outputs['Color'], 'MULTIPLY')
    sp = ramp(nt, n2.outputs['Fac'], [(0.35, (0.8, 0.8, 0.8)), (0.65, (1.1, 1.1, 1.1))])
    col = mix_rgb(nt, 1.0, col, sp.outputs['Color'], 'MULTIPLY')
    link(nt, col, b.inputs['Base Color'])
    rr = ramp(nt, n2.outputs['Fac'], [(0.3, (0.75, 0.75, 0.75)), (0.7, (0.95, 0.95, 0.95))])
    link(nt, rr.outputs['Color'], b.inputs['Roughness'])
    h = nt.nodes.new('ShaderNodeMath'); h.operation = 'ADD'
    link(nt, brick.outputs['Fac'], h.inputs[0])
    hn = nt.nodes.new('ShaderNodeMath'); hn.operation = 'MULTIPLY'; hn.inputs[1].default_value = 0.3
    link(nt, n2.outputs['Fac'], hn.inputs[0]); link(nt, hn.outputs[0], h.inputs[1])
    bump = nt.nodes.new('ShaderNodeBump'); bump.invert = True
    bump.inputs['Strength'].default_value = 0.7
    link(nt, h.outputs[0], bump.inputs['Height']); link(nt, bump.outputs[0], b.inputs['Normal'])
    return m


def proc_ballast():
    m, nt, b = new_mat('proc_ballast')
    vec, w, uv = torus_coords(nt, 1.6)
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.voronoi_dimensions = '4D'
    link(nt, vec, vor.inputs['Vector']); link(nt, w, vor.inputs['W'])
    vor.inputs['Scale'].default_value = 14.0
    vor2 = nt.nodes.new('ShaderNodeTexVoronoi'); vor2.voronoi_dimensions = '4D'; vor2.feature = 'DISTANCE_TO_EDGE'
    link(nt, vec, vor2.inputs['Vector']); link(nt, w, vor2.inputs['W'])
    vor2.inputs['Scale'].default_value = 14.0
    n = noise4(nt, vec, w, 6.0)
    stone = ramp(nt, vor.outputs['Color'], [(0.0, (0.13, 0.12, 0.12)), (0.5, (0.26, 0.24, 0.22)), (1.0, (0.18, 0.18, 0.2))])
    gaps = ramp(nt, vor2.outputs['Distance'], [(0.0, (0.25, 0.25, 0.25)), (0.08, (1, 1, 1))])
    col = mix_rgb(nt, 1.0, stone.outputs['Color'], gaps.outputs['Color'], 'MULTIPLY')
    dirt = ramp(nt, n.outputs['Fac'], [(0.35, (1, 1, 1)), (0.7, (0.6, 0.5, 0.42))])
    col = mix_rgb(nt, 1.0, col, dirt.outputs['Color'], 'MULTIPLY')
    link(nt, col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.92
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0
    link(nt, vor2.outputs['Distance'], bump.inputs['Height']); link(nt, bump.outputs[0], b.inputs['Normal'])
    return m


def proc_steel():
    m, nt, b = new_mat('proc_steel')
    vec, w, uv = torus_coords(nt, 1.0)
    # brushed streaks along U: stretch noise
    n1 = noise4(nt, vec, w, 2.5, 4)
    n2 = noise4(nt, vec, w, 30.0, 10, 0.8)
    col = ramp(nt, n1.outputs['Fac'], [(0.3, (0.42, 0.43, 0.45)), (0.7, (0.62, 0.62, 0.63))])
    rust = ramp(nt, n2.outputs['Fac'], [(0.6, (1, 1, 1)), (0.75, (0.55, 0.35, 0.22))])
    link(nt, mix_rgb(nt, 1.0, col.outputs['Color'], rust.outputs['Color'], 'MULTIPLY'), b.inputs['Base Color'])
    rr = ramp(nt, n2.outputs['Fac'], [(0.3, (0.22, 0.22, 0.22)), (0.75, (0.5, 0.5, 0.5))])
    link(nt, rr.outputs['Color'], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 1.0
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    link(nt, n2.outputs['Fac'], bump.inputs['Height']); link(nt, bump.outputs[0], b.inputs['Normal'])
    return m


def proc_iron():
    m, nt, b = new_mat('proc_iron')
    vec, w, uv = torus_coords(nt, 1.0)
    n1 = noise4(nt, vec, w, 5.0, 8, 0.6)
    n2 = noise4(nt, vec, w, 22.0, 12, 0.75)
    base = ramp(nt, n1.outputs['Fac'], [(0.3, (0.07, 0.065, 0.06)), (0.55, (0.14, 0.12, 0.1)), (0.75, (0.32, 0.15, 0.06))])
    pits = ramp(nt, n2.outputs['Fac'], [(0.45, (1, 1, 1)), (0.7, (0.55, 0.5, 0.45))])
    link(nt, mix_rgb(nt, 1.0, base.outputs['Color'], pits.outputs['Color'], 'MULTIPLY'), b.inputs['Base Color'])
    rr = ramp(nt, n1.outputs['Fac'], [(0.4, (0.5, 0.5, 0.5)), (0.75, (0.9, 0.9, 0.9))])
    link(nt, rr.outputs['Color'], b.inputs['Roughness'])
    mm = ramp(nt, n1.outputs['Fac'], [(0.5, (0.85, 0.85, 0.85)), (0.75, (0.1, 0.1, 0.1))])
    link(nt, mm.outputs['Color'], b.inputs['Metallic'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5
    link(nt, n2.outputs['Fac'], bump.inputs['Height']); link(nt, bump.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- bake procedurals to tileable images
def bake_material_to_images(mat):
    t0 = time.time()
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -50))
    p = bpy.context.active_object
    p.data.materials.append(mat)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    out = {}
    scene.cycles.samples = 8
    scene.render.bake.margin = 0
    for kind, btype, cs in (('albedo', 'DIFFUSE', 'sRGB'), ('rough', 'ROUGHNESS', 'Non-Color'),
                            ('metal', 'EMIT', 'Non-Color'), ('normal', 'NORMAL', 'Non-Color')):
        img = bpy.data.images.new(f'{mat.name}_{kind}', TEX_RES, TEX_RES, float_buffer=False)
        img.colorspace_settings.name = cs
        node = nt.nodes.new('ShaderNodeTexImage'); node.image = img
        nt.nodes.active = node
        tmp = []
        if kind == 'metal':  # route metallic into emission for baking
            ms = bsdf.inputs['Metallic']
            em = nt.nodes.new('ShaderNodeEmission'); tmp.append(em)
            outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            old = outn.inputs['Surface'].links[0].from_socket
            if ms.is_linked: link(nt, ms.links[0].from_socket, em.inputs['Color'])
            else: em.inputs['Color'].default_value = (ms.default_value,) * 3 + (1,)
            link(nt, em.outputs[0], outn.inputs['Surface'])
        kw = dict(type=btype, margin=0)
        if btype == 'DIFFUSE': kw['pass_filter'] = {'COLOR'}
        if btype == 'NORMAL': kw.update(normal_space='TANGENT')
        bpy.ops.object.select_all(action='DESELECT'); p.select_set(True)
        bpy.context.view_layer.objects.active = p
        bpy.ops.object.bake(**kw)
        if kind == 'metal':
            link(nt, old, outn.inputs['Surface'])
        for n in tmp: nt.nodes.remove(n)
        nt.nodes.remove(node)
        img.filepath_raw = os.path.join(TEX, f'{img.name}.png'); img.file_format = 'PNG'; img.save()
        out[kind] = img
    bpy.data.objects.remove(p, do_unlink=True)
    print(f'TEXBAKE {mat.name} {time.time()-t0:.1f}s')
    return out


def image_material(name, imgs, metallic_const=None):
    """Export-friendly PBR material: textures on UV0 ('UVMap')."""
    m, nt, b = new_mat(name)
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    def tex(img):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        link(nt, uvn.outputs[0], t.inputs['Vector']); return t
    link(nt, tex(imgs['albedo']).outputs['Color'], b.inputs['Base Color'])
    rough = tex(imgs['rough']); metal = tex(imgs['metal'])
    # glTF wants roughness(G)/metal(B) packed; exporter packs from Separate Color
    sr = nt.nodes.new('ShaderNodeSeparateColor'); link(nt, rough.outputs['Color'], sr.inputs[0])
    sm = nt.nodes.new('ShaderNodeSeparateColor'); link(nt, metal.outputs['Color'], sm.inputs[0])
    link(nt, sr.outputs['Green'], b.inputs['Roughness'])
    if metallic_const is None: link(nt, sm.outputs['Blue'], b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value = metallic_const
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'
    link(nt, tex(imgs['normal']).outputs['Color'], nm.inputs['Color'])
    link(nt, nm.outputs[0], b.inputs['Normal'])
    return m


T = time.time()
procs = {'flags': proc_stone_flags(), 'blocks': proc_stone_blocks(), 'ballast': proc_ballast(),
         'steel': proc_steel(), 'iron': proc_iron()}
mats = {}
for k, pm in procs.items():
    imgs = bake_material_to_images(pm)
    if k in ('flags', 'blocks', 'ballast'):
        mats[k] = image_material(f'emberlight_{k}', {**imgs}, metallic_const=0.0)
    else:
        mats[k] = image_material(f'emberlight_{k}', imgs)
    bpy.data.materials.remove(pm)


# ---------------------------------------------------------------- geometry helpers
def box_uv(obj, tile):
    """World-space box projection into UV0, tile = metres per texture repeat."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    mw = obj.matrix_world
    for f in bm.faces:
        n = (mw.to_3x3() @ f.normal); ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = mw @ l.vert.co
            if ax == 2: u, v = co.x, co.y
            elif ax == 0: u, v = co.y, co.z
            else: u, v = co.x, co.z
            l[uvl].uv = (u / tile, v / tile)
    bm.to_mesh(me); bm.free()
    me.uv_layers[0].name = 'UVMap'


def make_box(name, cx, cy, cz, sx, sy, sz, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    o = bpy.context.active_object; o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('bv', 'BEVEL'); mod.width = bevel; mod.segments = 2
        bpy.ops.object.modifier_apply(modifier='bv')
    o.data.materials.append(mat)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o


street = []
cy = LEN / 2
# railway bed: 13 m wide, top at z=0, ballast
bed = make_box('rail_bed', 0, cy, -0.25, 13.0, LEN, 0.5, mats['ballast'])
box_uv(bed, 3.0); street.append(bed)
# bed curbs (stone blocks) along platform walls
for s in (-1, 1):
    wall = make_box(f'platform_{"L" if s < 0 else "R"}', s * 9.75, cy, PLAT_H / 2 - 0.25, 6.5, LEN, PLAT_H + 0.5, mats['flags'])
    box_uv(wall, 4.0); street.append(wall)
    face = make_box(f'platform_face_{s}', s * 6.55, cy, PLAT_H / 2 - 0.2, 0.1, LEN, PLAT_H + 0.4, mats['blocks'])
    box_uv(face, 2.0); street.append(face)
    par = make_box(f'parapet_{s}', s * 7.0, cy, PLAT_H + 0.45, 0.3, LEN, 0.9, mats['blocks'], bevel=0.03)
    box_uv(par, 2.0); street.append(par)
    cap = make_box(f'parapet_cap_{s}', s * 7.0, cy, PLAT_H + 0.94, 0.42, LEN, 0.08, mats['iron'], bevel=0.01)
    box_uv(cap, 2.0); street.append(cap)
    # parapet posts every 4 m
    posts = [make_box(f'post_{s}_{i}', s * 7.0, i * 4.0 + 2.0, PLAT_H + 0.5, 0.48, 0.48, 1.05, mats['blocks'], bevel=0.02) for i in range(8)]
    p = join(posts, f'parapet_posts_{s}'); box_uv(p, 2.0); street.append(p)

# sleepers (iron) + rails (steel)
sleepers = []
for lane in (-2.5, 0.0, 2.5):
    for i in range(40):
        sleepers.append(make_box('sl', lane, i * 0.8 + 0.4, 0.04, 1.9, 0.24, 0.12, mats['iron']))
sl = join(sleepers, 'sleepers'); box_uv(sl, 1.5); street.append(sl)
rails = []
for lane in (-2.5, 0.0, 2.5):
    for side in (-0.62, 0.62):
        x = lane + side
        rails.append(make_box('rb', x, cy, 0.115, 0.15, LEN, 0.03, mats['steel']))
        rails.append(make_box('rw', x, cy, 0.18, 0.04, LEN, 0.1, mats['steel']))
        rails.append(make_box('rh', x, cy, 0.245, 0.075, LEN, 0.04, mats['steel'], bevel=0.008))
rl = join(rails, 'rails'); box_uv(rl, 2.0); street.append(rl)


# ---------------------------------------------------------------- props
def import_prop(name, decimate):
    bpy.ops.import_scene.gltf(filepath=os.path.join(PROPS, name + '.glb'))
    objs = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    o = objs[0]
    for x in bpy.context.selected_objects:
        if x is not o and x.type != 'MESH': bpy.data.objects.remove(x, do_unlink=True)
    o.parent = None
    o.name = f'src_{name}'
    for i, m in enumerate(o.data.materials):
        m.name = f'{name}_mat'
    for im in {n.image for m in o.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}:
        im.name = f'{name}_{im.name}'
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # base on z=0
    zmin = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= zmin
    if decimate < 1.0:
        mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = decimate
        bpy.ops.object.modifier_apply(modifier='dec')
    o.data.uv_layers[0].name = 'UVMap'
    o.hide_render = True; o.hide_set(True)
    return o


src = {'tower_a': import_prop('tower_a', 0.45), 'tower_b': import_prop('tower_b', 0.4), 'lamp': import_prop('lamp', 0.6)}


def place(key, name, x, y, z, height, rot_z):
    s = src[key]
    o = s.copy(); o.data = s.data.copy(); o.name = name
    bpy.context.collection.objects.link(o)
    o.hide_render = False; o.hide_set(False)
    h = max(v.co.z for v in s.data.vertices)
    k = height / h
    o.scale = (k, k, k); o.rotation_euler = (0, 0, rot_z); o.location = (x, y, z)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def depth_after_rot(key, height):
    s = src[key]; h = max(v.co.z for v in s.data.vertices); k = height / h
    ys = [v.co.y for v in s.data.vertices]
    return (max(ys) - min(ys)) * k


props = []
# Left side (x<0) faces +X: rot +90deg; right side faces -X: rot -90deg
layout = {
    -1: [('tower_a', 5.5, 12.0), ('tower_b', 16.0, 11.0), ('tower_a', 26.5, 14.0)],
    +1: [('tower_b', 5.5, 10.5), ('tower_a', 16.0, 13.5), ('tower_b', 26.5, 12.0)],
}
for s, items in layout.items():
    for i, (key, y, hgt) in enumerate(items):
        d = depth_after_rot(key, hgt)
        x = s * (8.2 + d / 2)
        props.append(place(key, f'bld_{"L" if s < 0 else "R"}{i}_{key}', x, y, PLAT_H, hgt, math.radians(90 if s < 0 else -90)))
LAMP_H = 4.6
lamp_pos = []
for s in (-1, 1):
    for y in (8.0, 24.0):
        props.append(place('lamp', f'lamp_{"L" if s < 0 else "R"}_{int(y)}', s * 6.8, y, PLAT_H, LAMP_H, math.radians(90 if s < 0 else -90)))
        lamp_pos.append((s * 6.8, y))
for s in src.values(): bpy.data.objects.remove(s, do_unlink=True)

# ---------------------------------------------------------------- lights (night, forge on +X)
def area(name, loc, rot, size, power, col, shape='RECTANGLE', size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = col; l.shape = shape
    l.size = size; l.size_y = size_y or size
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot
    bpy.context.collection.objects.link(o); return o

def sun(name, rot, strength, col, ang=2.0):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = strength; l.color = col; l.angle = math.radians(ang)
    o = bpy.data.objects.new(name, l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o); return o

def point(name, loc, power, col, r=0.15):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = r
    o = bpy.data.objects.new(name, l); o.location = loc
    bpy.context.collection.objects.link(o); return o

# key: warm forge glow from +X, low and grazing
sun('key_forge', (math.radians(58), 0, math.radians(95)), 1.4, (1.0, 0.42, 0.12))
area('forge_glow', (12.0, 16.0, 2.5), (0, math.radians(-90), 0), 4.0, 2500, (1.0, 0.38, 0.08), 'RECTANGLE', 30)
# cool turquoise fill from -X / above
sun('fill_rift', (math.radians(40), 0, math.radians(-80)), 0.35, (0.25, 0.85, 0.9), 8.0)
area('fill_sky', (0, 16, 22), (0, 0, 0), 26, 900, (0.3, 0.8, 0.95), 'RECTANGLE', 40)
for (x, y) in lamp_pos:
    point(f'lamp_light_{x}_{y}', (x - math.copysign(0.3, x), y, PLAT_H + LAMP_H * 0.84), 220, (1.0, 0.58, 0.28))

world = bpy.data.worlds.new('night'); scene.world = world
try: world.use_nodes = True
except Exception: pass
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.012, 0.02, 0.04, 1); bg.inputs['Strength'].default_value = 1.0

# ---------------------------------------------------------------- lightmap UVs (UV1) — one atlas for the chunk
# drop never-visible faces (box bottoms) so they don't waste lightmap space
for o in street:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES')
    bm.to_mesh(o.data); bm.free()
lm_objs = street + props
t_uv = time.time()
for o in lm_objs:
    uv = o.data.uv_layers.new(name='LightmapUV')
    o.data.uv_layers.active = uv
# street: smart project together, then pack into left half u 0..0.5
bpy.ops.object.select_all(action='DESELECT')
for o in street: o.select_set(True)
bpy.context.view_layer.objects.active = street[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.uv.pack_islands(rotate=True, margin=0.003, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
# stretch packed street islands to fill u 0..0.5, v 0..1 exactly
allu = [l.uv for o in street for l in o.data.uv_layers['LightmapUV'].data]
umin = min(u.x for u in allu); umax = max(u.x for u in allu)
vmin = min(u.y for u in allu); vmax = max(u.y for u in allu)
ins = 2.0 / LM_RES
for o in street:
    for l in o.data.uv_layers['LightmapUV'].data:
        l.uv = (ins + (l.uv.x - umin) / (umax - umin) * (0.5 - 2 * ins), ins + (l.uv.y - vmin) / (vmax - vmin) * (1 - 2 * ins))
# props: reuse their own (non-overlapping) UV0 atlas, placed into tiles on the right half
inset = 4.0 / LM_RES
bld = [o for o in props if o.name.startswith('bld_')]
lmp = [o for o in props if o.name.startswith('lamp_')]
tiles = [(0.5 + (i % 2) * 0.25, (i // 2) * 0.25, 0.25) for i in range(len(bld))]
tiles += [(0.5 + (i % 2) * 0.125, 0.75 + (i // 2) * 0.125, 0.125) for i in range(len(lmp))]
for o, (u0, v0, sz) in zip(bld + lmp, tiles):
    src_uv = o.data.uv_layers['UVMap'].data; dst = o.data.uv_layers['LightmapUV'].data
    k = sz - 2 * inset
    for a_, b_ in zip(src_uv, dst):
        u, v = a_.uv.x % 1.0, a_.uv.y % 1.0
        b_.uv = (u0 + inset + u * k, v0 + inset + v * k)
for o in lm_objs:
    o.data.uv_layers.active = o.data.uv_layers['LightmapUV']
print(f'LMUV {time.time()-t_uv:.1f}s')

lm = bpy.data.images.new('emberlight_lightmap', LM_RES, LM_RES, float_buffer=True)
all_mats = {m for o in lm_objs for m in o.data.materials}
for m in all_mats:
    nt = m.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = lm; n.name = 'LM_BAKE'
    u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'LightmapUV'; link(nt, u.outputs[0], n.inputs['Vector'])
    nt.nodes.active = n

# ---------------------------------------------------------------- bake lighting
scene.cycles.samples = LM_SAMPLES
scene.render.bake.margin = 6
scene.render.bake.use_clear = True
bpy.ops.object.select_all(action='DESELECT')
for o in lm_objs: o.select_set(True)
bpy.context.view_layer.objects.active = lm_objs[0]
t_bake = time.time()
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6)
BAKE_S = time.time() - t_bake
print(f'LMBAKE {BAKE_S:.1f}s samples={LM_SAMPLES}')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'chunk_emberlight.blend'))

# encode HDR lightmap into 8-bit: scale so 99th pct -> 1.0
px = np.array(lm.pixels[:], dtype=np.float32).reshape(-1, 4)
lum = px[:, :3].max(axis=1)
p99 = float(np.percentile(lum[lum > 1e-4], 99)) if (lum > 1e-4).any() else 1.0
scale = 1.0 / max(p99, 1e-4)
enc = np.clip(px[:, :3] * scale, 0, 1) ** (1 / 2.2)  # sRGB-ish gamma for 8-bit precision
lm8 = bpy.data.images.new('chunk_emberlight_lightmap', LM_RES, LM_RES, alpha=False)
lm8.colorspace_settings.name = 'sRGB'
lm8.pixels[:] = np.concatenate([enc, np.ones((enc.shape[0], 1), np.float32)], axis=1).ravel()
lm8.filepath_raw = os.path.join(OUT, 'chunk_emberlight_lightmap.png'); lm8.file_format = 'PNG'; lm8.save()
print(f'LMSCALE intensity_to_restore={1/scale:.4f} (lightmap stored sRGB, multiply linear by this)')

# ---------------------------------------------------------------- preview render (real lights, Cycles)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 24
cam = bpy.data.objects.new('preview_cam', cam_d); bpy.context.collection.objects.link(cam)
cam.location = (0, -8, 4)  # glTF (0,4,8)
look = Vector((0, 24, 1.0)) - cam.location
cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in scene.view_settings.bl_rna.properties['look'].enum_items] else 'None'
scene.view_settings.exposure = 0.6
for m in all_mats:
    n = m.node_tree.nodes.get('LM_BAKE')
    if n: m.node_tree.nodes.active = n
scene.render.filepath = os.path.join(OUT, 'chunk_emberlight.png')
scene.render.image_settings.file_format = 'PNG'
t_r = time.time()
bpy.ops.render.render(write_still=True)
print(f'RENDER {time.time()-t_r:.1f}s')

# ---------------------------------------------------------------- export prep: lightmap ships as sidecar webp, UV1 = LightmapUV
for m in all_mats:
    n = m.node_tree.nodes.get('LM_BAKE')
    if n: m.node_tree.nodes.remove(n)
lmw = bpy.data.images.load(os.path.join(OUT, 'chunk_emberlight_lightmap.png'))
lmw.file_format = 'WEBP'
scene.render.image_settings.file_format = 'WEBP'; scene.render.image_settings.quality = 90
lmw.save_render(os.path.join(OUT, 'chunk_emberlight_lightmap.webp'), scene=scene)
for o in lm_objs:
    o.data.uv_layers.active = o.data.uv_layers['UVMap']
    o.data.uv_layers['UVMap'].active_render = True
scene['lightmap'] = 'chunk_emberlight_lightmap.webp'
scene['lightmapUV'] = 1
scene['lightmapIntensity'] = round(1 / scale, 4)
scene['lightmapEncoding'] = 'sRGB'
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.name = o.name.replace('.', '_')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'chunk_emberlight.blend'))

bpy.ops.object.select_all(action='DESELECT')
for o in lm_objs: o.select_set(True)
glb = os.path.join(OUT, 'chunk_emberlight.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                          export_apply=True, export_texcoords=True, export_normals=True,
                          export_tangents=False, export_materials='EXPORT', export_image_format='WEBP',
                          export_image_quality=80, export_lights=False, export_cameras=False,
                          export_extras=True, export_meshopt_compression_enable=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in lm_objs)
print(f'RESULT glb={os.path.getsize(glb)} tris={tris} bake_s={BAKE_S:.1f} total_s={time.time()-T:.1f}')
