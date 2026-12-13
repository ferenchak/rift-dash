# v5r16: give the hero skiff (models/ships/skiff.glb, a palette-coloured toy model) a real PBR surface, baked in Blender:
# panel seams (dark lines in the colour, a groove in the normal map, rougher in the seams), grime and wear in the roughness,
# orange trim decals along the wings and nose, ambient occlusion, and emissive engine rings (orange) at each pod's rear.
# One material, 1024 maps (base, ORM, normal, emissive). Export GLB, then meshopt + webp with tools/art/glb_pack.mjs.
# /tmp/bpyenv/bin/python tools/art/skiff_pbr.py <decompressed skiff.glb> <out.glb>
import bpy, sys, math, numpy as np
src, dst = sys.argv[-2], sys.argv[-1]
RES = 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 64
ob = [o for o in sc.objects if o.type == 'MESH'][0]; me = ob.data
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
# a second UV set for the bake (the first one points into the 64x4 palette)
bake_uv = me.uv_layers.new(name='bake'); me.uv_layers.active = bake_uv
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003, area_weight=0, correct_aspect=False, scale_to_bounds=False)
pass   # (pack_islands would squeeze the islands to the 64x4 palette's aspect; smart_project already packs them)
bpy.ops.object.mode_set(mode='OBJECT')
def add(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def math_(nt, op, a, b=None, v=None):
    n = add(nt, 'ShaderNodeMath', operation=op)
    for i, x in enumerate([a, b]):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]
def src_of(nt, sock):   # the output feeding an input, or None
    for l in nt.links:
        if l.to_socket == sock: return l.from_socket
    return None
def band(nt, x, lo, hi, soft=.006):   # 1 inside [lo,hi], smooth edges
    a = math_(nt, 'SMOOTH_MIN', x, x, None)
    s1 = add(nt, 'ShaderNodeMapRange'); s1.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, s1.inputs[0]); s1.inputs[1].default_value = lo - soft; s1.inputs[2].default_value = lo + soft
    s2 = add(nt, 'ShaderNodeMapRange'); s2.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, s2.inputs[0]); s2.inputs[1].default_value = hi + soft; s2.inputs[2].default_value = hi - soft
    return math_(nt, 'MULTIPLY', s1.outputs[0], s2.outputs[0])
EMIT_ORANGE = (1, .46, .12, 1)
for mi, m in enumerate(me.materials):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; name = m.name
    tc = add(nt, 'ShaderNodeTexCoord'); sep = add(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    geo = add(nt, 'ShaderNodeNewGeometry'); vt = add(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); nt.links.new(geo.outputs['Normal'], vt.inputs[0])
    nsep = add(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(vt.outputs[0], nsep.inputs[0])
    X, Y, Z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    # panel seams: a 3D grid (one line family per axis, faded where the surface faces along that axis)
    lines = None   # two families: big panels with deep seams, and a faint fine grid of plates inside them
    for KS, W, A in [((3.6, 2.8, 5.0), (.03, .012), 1.0), ((10, 8.5, 13), (.03, .015), .3)]:
        for ax, K, nax in [(X, KS[0], nsep.outputs['X']), (Y, KS[1], nsep.outputs['Y']), (Z, KS[2], nsep.outputs['Z'])]:
            f = math_(nt, 'FRACT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', ax, K), .37))
            d = math_(nt, 'MINIMUM', f, math_(nt, 'SUBTRACT', 1, f))
            ln = add(nt, 'ShaderNodeMapRange'); ln.interpolation_type = 'SMOOTHSTEP'; nt.links.new(d, ln.inputs[0]); ln.inputs[1].default_value = W[0]; ln.inputs[2].default_value = W[1]
            face = math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', nax), math_(nt, 'ABSOLUTE', nax)))
            l = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', ln.outputs[0], face), A)
            lines = l if lines is None else math_(nt, 'MAXIMUM', lines, l)
    noi = add(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 7; noi.inputs['Detail'].default_value = 8; nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    scr = add(nt, 'ShaderNodeTexNoise'); scr.inputs['Scale'].default_value = 60; scr.inputs['Detail'].default_value = 2; nt.links.new(tc.outputs['Object'], scr.inputs['Vector'])
    emissive = b.inputs['Emission Strength'].default_value > 1.01 or (src_of(nt, b.inputs['Emission Color']) is not None and name in ('PaletteMaterial002', 'PaletteMaterial006', 'PaletteMaterial007', 'PaletteMaterial008', 'PaletteMaterial009'))
    glow = name in ('PaletteMaterial002', 'PaletteMaterial003', 'PaletteMaterial006', 'PaletteMaterial007', 'PaletteMaterial008', 'PaletteMaterial009')
    bc = src_of(nt, b.inputs['Base Color'])
    if not glow:
        # colour: seams dark, a little grime
        g = add(nt, 'ShaderNodeMapRange'); nt.links.new(noi.outputs['Fac'], g.inputs[0]); g.inputs[1].default_value = .35; g.inputs[2].default_value = .7; g.inputs[3].default_value = .8; g.inputs[4].default_value = 1.04
        k = math_(nt, 'MULTIPLY', g.outputs[0], math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', lines, .62)))
        kc = add(nt, 'ShaderNodeCombineColor'); [nt.links.new(k, kc.inputs[i]) for i in range(3)]
        mul = add(nt, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); mul.inputs['Fac'].default_value = 1
        if bc: nt.links.new(bc, mul.inputs[1])
        else: mul.inputs[1].default_value = b.inputs['Base Color'].default_value
        nt.links.new(kc.outputs[0], mul.inputs[2]); col = mul.outputs[0]
        # orange trim decals on the hull: a stripe down each wing, a chevron band across the nose
        if name in ('PaletteMaterial001',):
            ay = math_(nt, 'ABSOLUTE', Y)
            s1 = math_(nt, 'MULTIPLY', band(nt, ay, .5, .57), band(nt, X, -.28, .45, .02))
            chev = math_(nt, 'ADD', X, math_(nt, 'MULTIPLY', ay, .55))
            s2 = math_(nt, 'MULTIPLY', band(nt, chev, .33, .37), band(nt, ay, 0, .42, .02))
            s = math_(nt, 'MINIMUM', math_(nt, 'MAXIMUM', s1, s2), 1)
            s = math_(nt, 'MULTIPLY', s, math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', lines, .7)))
            mx = add(nt, 'ShaderNodeMixRGB'); nt.links.new(s, mx.inputs['Fac']); nt.links.new(col, mx.inputs[1]); mx.inputs[2].default_value = (.98, .4, .08, 1); col = mx.outputs[0]
        nt.links.new(col, b.inputs['Base Color'])
        # roughness: base, grime, seams rougher, fine scratches
        rsrc = src_of(nt, b.inputs['Roughness']); rv = b.inputs['Roughness'].default_value
        r = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noi.outputs['Fac'], .22), math_(nt, 'ADD', math_(nt, 'MULTIPLY', lines, .25), math_(nt, 'MULTIPLY', scr.outputs['Fac'], .12)))
        base_r = rsrc if rsrc else rv
        r = math_(nt, 'MINIMUM', math_(nt, 'ADD', math_(nt, 'MULTIPLY', base_r, .7), math_(nt, 'SUBTRACT', r, .12)), 1)
        nt.links.new(r, b.inputs['Roughness'])
    # bump: seams as grooves, scratches as fine relief
    h = math_(nt, 'SUBTRACT', math_(nt, 'SUBTRACT', 1, lines), math_(nt, 'MULTIPLY', scr.outputs['Fac'], .06))
    bm = add(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 0 if glow else .7; bm.inputs['Distance'].default_value = .006; nt.links.new(h, bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
    # emissive engine rings: the nozzle ring turns orange-hot, and a second ring glows on each pod's rear section
    if name == 'PaletteMaterial006':
        b.inputs['Emission Color'].default_value = EMIT_ORANGE; b.inputs['Base Color'].default_value = (1, .55, .2, 1); b.inputs['Emission Strength'].default_value = 5
        for l in list(nt.links):
            if l.to_socket in (b.inputs['Emission Color'], b.inputs['Base Color']): nt.links.remove(l)
    if name == 'PaletteMaterial005':
        ring = band(nt, X, -.17, -.125, .004); b.inputs['Emission Color'].default_value = EMIT_ORANGE; nt.links.new(math_(nt, 'MULTIPLY', ring, 5), b.inputs['Emission Strength'])
    if name == 'PaletteMaterial007':   # the flame cones: dimmer, so they never blow out
        s = b.inputs['Emission Strength'].default_value; b.inputs['Emission Strength'].default_value = min(s, 1.0)
# ---- bake: colour, roughness, metallic, AO, normal, emission into the bake UVs
def img(name, float_=False, col=True):
    im = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=float_); im.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; return im
def target(im):
    for m in me.materials:
        nt = m.node_tree; n = nt.nodes.get('__bake') or add(nt, 'ShaderNodeTexImage', name='__bake')
        n.image = im; uvn = nt.nodes.get('__bakeuv') or add(nt, 'ShaderNodeUVMap', name='__bakeuv'); uvn.uv_map = 'bake'; nt.links.new(uvn.outputs[0], n.inputs[0])
        nt.nodes.active = n
def bake(t, im, **kw):
    target(im); bpy.ops.object.bake(type=t, margin=8, uv_layer='bake', **kw)
IM = {k: img(k, k == 'emit', k in ('base', 'emit')) for k in ('base', 'rough', 'metal', 'ao', 'normal', 'emit')}
bake('DIFFUSE', IM['base'], pass_filter={'COLOR'})
bake('ROUGHNESS', IM['rough'])
bake('NORMAL', IM['normal'], normal_space='TANGENT')
bake('EMIT', IM['emit'])
sc.cycles.samples = 128; bake('AO', IM['ao']); sc.cycles.samples = 64
# metallic: route Metallic into an emission shader and bake that
for m in me.materials:
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    e = add(nt, 'ShaderNodeEmission', name='__metal'); s = src_of(nt, b.inputs['Metallic'])
    if s: nt.links.new(s, e.inputs['Color'])
    else: v = b.inputs['Metallic'].default_value; e.inputs['Color'].default_value = (v, v, v, 1)
    nt.links.new(e.outputs[0], out.inputs['Surface'])
bake('EMIT', IM['metal'])
px = lambda im: np.array(im.pixels[:], np.float32).reshape(RES, RES, 4)
emit = px(IM['emit']); es = float(max(1.0, emit[..., :3].max())); print('emission max', es)
emit[..., :3] /= es; IM['emit'].pixels = emit.ravel(); IM['emit'].update()
orm = np.ones((RES, RES, 4), np.float32); orm[..., 0] = .35 + .65 * px(IM['ao'])[..., 0]; orm[..., 1] = px(IM['rough'])[..., 0]; orm[..., 2] = px(IM['metal'])[..., 0]
IMorm = img('orm', False, False); IMorm.pixels = orm.ravel(); IMorm.update()
# ---- one clean material on the bake UVs
M = bpy.data.materials.new('skiff'); M.use_nodes = True; nt = M.node_tree; b = nt.nodes['Principled BSDF']
def tex(im, col):
    n = add(nt, 'ShaderNodeTexImage'); n.image = im; return n   # (setting the colour space again would reload the generated image blank)
tb = tex(IM['base'], True); nt.links.new(tb.outputs['Color'], b.inputs['Base Color'])
to = tex(IMorm, False); so = add(nt, 'ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs[0]); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
# glTF exporter picks up occlusion from a glTF Material Output group named "glTF Material Output"
try:
    gm = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); gm.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gn = add(nt, 'ShaderNodeGroup'); gn.node_tree = gm; nt.links.new(so.outputs['Red'], gn.inputs['Occlusion'])
except Exception as e: print('no occlusion socket', e)
tn = tex(IM['normal'], False); nm = add(nt, 'ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
te = tex(IM['emit'], True); nt.links.new(te.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es
me.materials.clear(); me.materials.append(M)
for p in me.polygons: p.material_index = 0
me.uv_layers.remove(me.uv_layers[0]); me.uv_layers['bake'].name = 'UVMap'
for k, im in list(IM.items()) + [('orm', IMorm)]:
    im.filepath_raw = '/tmp/r16/skiff_' + k + '.png'; im.file_format = 'PNG'; im.save()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='WEBP', export_materials='EXPORT', use_selection=False, export_yup=True)
print('done', es)
