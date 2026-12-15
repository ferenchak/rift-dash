# v5r16: the dead probe for the choice card (art/events/probe.webp, 960x540): rebuilt in Blender with real materials instead of
# a flat grey render: a white high-gain dish with radial panel seams, grime and pitting; a crinkled gold-foil bus; a dark
# machined frame with panel lines; an RTG boom with fins and an orange hazard band; a magnetometer boom. Lit by a warm key
# from the upper right and a cool rim from the left, over the card's navy. Cycles CPU.
# /tmp/bpyenv/bin/python tools/art/probe_pbr.py out.png   (v5r34: TOON=1 for the toon render the game uses; see toon_probe.py)
import bpy, sys, math, bmesh
out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(__import__('os').environ.get('SAMP', 128)); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = (960, 540) if __import__('os').environ.get('LO') else (1920, 1080); sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
C = bpy.context.collection
def link(o): C.objects.link(o); return o
def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']
def add(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
L = lambda nt, a, b: nt.links.new(a, b)
# white dish paint: grime (noise) darkens the base and raises roughness; panel seams: radial spokes + rings as bump
def dish_mat():
    m, nt, b = node_mat('dish'); tc = add(nt, 'ShaderNodeTexCoord')
    noi = add(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 6; noi.inputs['Detail'].default_value = 8; L(nt, tc.outputs['Object'], noi.inputs['Vector'])
    ramp = add(nt, 'ShaderNodeValToRGB'); e = ramp.color_ramp.elements; e[0].position = .38; e[0].color = (.42, .4, .37, 1); e[1].position = .66; e[1].color = (.86, .87, .88, 1)
    L(nt, noi.outputs['Fac'], ramp.inputs[0]); L(nt, ramp.outputs['Color'], b.inputs['Base Color'])
    rr = add(nt, 'ShaderNodeMapRange'); rr.inputs[3].default_value = .75; rr.inputs[4].default_value = .38; L(nt, noi.outputs['Fac'], rr.inputs[0]); L(nt, rr.outputs[0], b.inputs['Roughness'])
    # seams: spokes from atan2 of object xy, rings from radius
    sep = add(nt, 'ShaderNodeSeparateXYZ'); L(nt, tc.outputs['Object'], sep.inputs[0])
    at = add(nt, 'ShaderNodeMath', operation='ARCTAN2'); L(nt, sep.outputs['Y'], at.inputs[0]); L(nt, sep.outputs['X'], at.inputs[1])
    mu = add(nt, 'ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = 12 / (2 * math.pi); L(nt, at.outputs[0], mu.inputs[0])
    fr = add(nt, 'ShaderNodeMath', operation='FRACT'); L(nt, mu.outputs[0], fr.inputs[0])
    sp = add(nt, 'ShaderNodeMath', operation='PINGPONG'); sp.inputs[1].default_value = .5; L(nt, fr.outputs[0], sp.inputs[0])
    sk = add(nt, 'ShaderNodeMath', operation='LESS_THAN'); sk.inputs[1].default_value = .025; L(nt, sp.outputs[0], sk.inputs[0])
    vl = add(nt, 'ShaderNodeVectorMath', operation='LENGTH'); xy = add(nt, 'ShaderNodeCombineXYZ'); L(nt, sep.outputs['X'], xy.inputs[0]); L(nt, sep.outputs['Y'], xy.inputs[1]); L(nt, xy.outputs[0], vl.inputs[0])
    rm = add(nt, 'ShaderNodeMath', operation='MULTIPLY'); rm.inputs[1].default_value = 3.2; L(nt, vl.outputs['Value'], rm.inputs[0])
    rf = add(nt, 'ShaderNodeMath', operation='FRACT'); L(nt, rm.outputs[0], rf.inputs[0]); rp = add(nt, 'ShaderNodeMath', operation='PINGPONG'); rp.inputs[1].default_value = .5; L(nt, rf.outputs[0], rp.inputs[0])
    rk = add(nt, 'ShaderNodeMath', operation='LESS_THAN'); rk.inputs[1].default_value = .03; L(nt, rp.outputs[0], rk.inputs[0])
    mx = add(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(nt, sk.outputs[0], mx.inputs[0]); L(nt, rk.outputs[0], mx.inputs[1])
    pit = add(nt, 'ShaderNodeTexVoronoi'); pit.inputs['Scale'].default_value = 40; L(nt, tc.outputs['Object'], pit.inputs['Vector'])
    pk = add(nt, 'ShaderNodeMath', operation='LESS_THAN'); pk.inputs[1].default_value = .05; L(nt, pit.outputs['Distance'], pk.inputs[0])
    tot = add(nt, 'ShaderNodeMath', operation='ADD'); L(nt, mx.outputs[0], tot.inputs[0]); L(nt, pk.outputs[0], tot.inputs[1])
    inv = add(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1; L(nt, tot.outputs[0], inv.inputs[1])
    bump = add(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .6; bump.inputs['Distance'].default_value = .02; L(nt, inv.outputs[0], bump.inputs['Height']); L(nt, bump.outputs[0], b.inputs['Normal'])
    # the seams also read as dark lines in the paint
    dk = add(nt, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); dk.inputs['Fac'].default_value = 1; L(nt, ramp.outputs['Color'], dk.inputs[1])
    dc = add(nt, 'ShaderNodeMapRange'); dc.inputs[3].default_value = 1; dc.inputs[4].default_value = .35; L(nt, mx.outputs[0], dc.inputs[0])
    cc = add(nt, 'ShaderNodeCombineColor'); [L(nt, dc.outputs[0], cc.inputs[i]) for i in range(3)]; L(nt, cc.outputs[0], dk.inputs[2]); L(nt, dk.outputs[0], b.inputs['Base Color'])
    return m
def foil_mat():
    m, nt, b = node_mat('foil'); tc = add(nt, 'ShaderNodeTexCoord')
    b.inputs['Base Color'].default_value = (1, .66, .22, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = .22
    v = add(nt, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 9; L(nt, tc.outputs['Object'], v.inputs['Vector'])
    n = add(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 18; n.inputs['Detail'].default_value = 6; L(nt, tc.outputs['Object'], n.inputs['Vector'])
    ad = add(nt, 'ShaderNodeMath', operation='ADD'); L(nt, v.outputs['Distance'], ad.inputs[0]); L(nt, n.outputs['Fac'], ad.inputs[1])
    bump = add(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .9; L(nt, ad.outputs[0], bump.inputs['Height']); L(nt, bump.outputs[0], b.inputs['Normal'])
    rr = add(nt, 'ShaderNodeMapRange'); rr.inputs[3].default_value = .12; rr.inputs[4].default_value = .45; L(nt, n.outputs['Fac'], rr.inputs[0]); L(nt, rr.outputs[0], b.inputs['Roughness'])
    return m
def panel_mat(name, col, metal=.85, rough=.42, scale=6):
    m, nt, b = node_mat(name); tc = add(nt, 'ShaderNodeTexCoord')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    br = add(nt, 'ShaderNodeTexBrick'); br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = .012; br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (.9, .9, .9, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    L(nt, tc.outputs['Object'], br.inputs['Vector'])
    bump = add(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .5; L(nt, br.outputs['Fac'], bump.inputs['Height']); L(nt, bump.outputs[0], b.inputs['Normal'])
    mul = add(nt, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); mul.inputs['Fac'].default_value = .7; mul.inputs[1].default_value = (*col, 1); L(nt, br.outputs['Color'], mul.inputs[2]); L(nt, mul.outputs[0], b.inputs['Base Color'])
    return m
def plain(name, col, metal=0., rough=.5, em=None, es=0):
    m, nt, b = node_mat(name); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if em: b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = es
    return m
DISH, FOIL = dish_mat(), foil_mat(); FRAME = panel_mat('frame', (.16, .17, .2)); BOOM = plain('boom', (.55, .57, .6), .9, .3)
ORANGE = plain('orange', (1, .38, .06), .1, .4); DARK = plain('dark', (.05, .05, .06), .6, .5); LAMP = plain('lamp', (.1, .1, .1), 0, .3, (1, .55, .1), 6)
def lathe(name, prof, m, seg=96, solid=0):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for (r, z) in prof: rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in [i * 2 * math.pi / seg for i in range(seg)]])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.to_mesh(me); o = link(bpy.data.objects.new(name, me)); o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    if solid: s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = solid
    return o
def prim(kind, m, **kw):
    getattr(bpy.ops.mesh, 'primitive_' + kind + '_add')(**kw); o = bpy.context.active_object; o.data.materials.append(m); return o
root = link(bpy.data.objects.new('root', None))
parts = []
# dish: a shallow paraboloid, rim ring, feed struts and the feed horn
prof = [(r, .5 * (r / 1.7) ** 2) for r in [0.001, .2, .45, .7, .95, 1.2, 1.45, 1.7]]
parts.append(lathe('dish', prof, DISH, solid=.04))
parts.append(lathe('rim', [(1.68, .5), (1.76, .5), (1.76, .55), (1.68, .58)], BOOM))
def rod(p, q, r, m):
    from mathutils import Vector
    p, q = Vector(p), Vector(q); d = q - p; o = prim('cylinder', m, radius=r, depth=d.length, location=(p + q) / 2)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); return o
for i in range(3):
    a = i * 2 * math.pi / 3 + .5; parts.append(rod((1.62 * math.cos(a), 1.62 * math.sin(a), .46), (0, 0, 1.42), .022, BOOM))
parts.append(prim('cylinder', FRAME, radius=.13, depth=.4, location=(0, 0, 1.6)))
parts.append(prim('cylinder', ORANGE, radius=.135, depth=.06, location=(0, 0, 1.47)))
# bus: a ten-sided box under the dish, gold foil with a dark frame band
parts.append(prim('cylinder', FOIL, vertices=10, radius=.75, depth=.55, location=(0, 0, -.32)))
parts.append(prim('cylinder', FRAME, vertices=10, radius=.78, depth=.12, location=(0, 0, -.02)))
parts.append(prim('cylinder', FRAME, vertices=10, radius=.78, depth=.1, location=(0, 0, -.62)))
# RTG boom (down-left) with a finned generator and an orange hazard band
b1 = prim('cylinder', BOOM, radius=.035, depth=2.0, location=(-1.4, 0, -.6)); b1.rotation_euler = (0, math.radians(70), 0); parts.append(b1)
for k in range(2):
    x = -2.15 - k * .5; r = prim('cylinder', DARK, radius=.2, depth=.42, location=(x, 0, -.88 - k * .18)); r.rotation_euler = (0, math.radians(70), 0); parts.append(r)
    for f in range(6):
        a = f * math.pi / 3; fin = prim('cube', FRAME, size=1, location=(x + .0, .26 * math.cos(a), -.88 - k * .18 + .26 * math.sin(a)))
        fin.scale = (.4, .03 if abs(math.cos(a)) < .5 else .12, .12 if abs(math.cos(a)) < .5 else .03); fin.rotation_euler = (a, math.radians(70), 0); parts.append(fin)
    band = prim('cylinder', ORANGE, radius=.205, depth=.06, location=(x, 0, -.88 - k * .18)); band.rotation_euler = (0, math.radians(70), 0); parts.append(band)
# magnetometer boom (long, up-right) with its tip sensor, and one dead status lamp still glowing faintly
m1 = prim('cylinder', BOOM, radius=.02, depth=3.6, location=(1.9, .3, -.1)); m1.rotation_euler = (0, math.radians(-80), math.radians(8)); parts.append(m1)
parts.append(prim('uv_sphere', FRAME, radius=.08, location=(3.66, .55, .2)))
parts.append(prim('uv_sphere', LAMP, radius=.045, location=(.62, -.5, -.28)))
# the stamp plate on the bus (worn smooth), brushed metal
pl = prim('cube', BOOM, size=1, location=(0, -.74, -.33)); pl.scale = (.42, .02, .26); parts.append(pl)
for p in parts:
    p.parent = root
import os; RX, RY, RZ = [float(v) for v in os.environ.get('ROT', '100,22,-58').split(',')]; root.rotation_euler = (math.radians(RX), math.radians(RY), math.radians(RZ)); root.location = (-.35, 0, .2)
cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam; cam.data.lens = 54
cam.location = (0, -12.5, 0); cam.rotation_euler = (math.radians(90), 0, 0)
for loc, en, col, sz in [((6, -6, 5), 2600, (1, .86, .7), 3), ((-7, -2, 2), 1500, (.45, .75, 1), 4), ((-2, 6, -3), 900, (.4, .95, .9), 3), ((0, -8, -4), 250, (.6, .65, 1), 6)]:
    l = link(bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA'))); l.data.energy = en; l.data.size = sz; l.data.color = col; l.location = loc
    t = l.constraints.new('TRACK_TO'); t.target = root; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.06, .08, .16, 1); bg.inputs[1].default_value = .5
if os.environ.get('TOON'):   # v5r34: the toon re-render (flat cel tones, ink outline): tools/art/toon_kit.py
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import toon_kit
    bpy.context.view_layer.update(); toon_kit.toonify(px=float(os.environ.get('INK', 3.0)), key_from=(1.0, -1.4, 1.0), rim_from=(-1.3, 0.6, 0.2))
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
