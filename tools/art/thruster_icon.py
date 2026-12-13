# v5r16: the Thrusters upgrade icon (art/icons/up-engine.webp): a bell nozzle on a short engine block, pointing down, with a
# white-hot to orange flame plume, 3/4 view, transparent. The old icon (a cone on a tube) read as a pencil.
# /tmp/bpyenv/bin/python tools/art/thruster_icon.py out.png
import bpy, sys, math
out = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 96
sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
def mat(name, col, metal=0., rough=.4, em=None, es=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if em: b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = es
    return m
steel = mat('steel', (.72, .76, .82), .9, .3); dark = mat('dark', (.08, .09, .12), .7, .35); orange = mat('orange', (1, .45, .1), .2, .35)
hot = mat('hot', (1, .5, .15), 0, .5, (1, .4, .08), 3.5)
def lathe(name, prof, m, seg=64):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for (r, z) in prof: rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in [i * 2 * math.pi / seg for i in range(seg)]])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.to_mesh(me); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    mo = o.modifiers.new('s', 'SOLIDIFY'); mo.thickness = .04
    return o
g = bpy.data.objects.new('g', None); bpy.context.collection.objects.link(g)
parts = [lathe('block', [(.0, 1.25), (.42, 1.25), (.46, 1.2), (.46, .62), (.42, .58), (.0, .58)], steel),
         lathe('ring1', [(.48, 1.05), (.5, 1.02), (.5, .96), (.48, .93)], orange),
         lathe('ring2', [(.48, .8), (.5, .77), (.5, .71), (.48, .68)], orange),
         lathe('throat', [(.3, .6), (.24, .48), (.22, .4)], dark),
         lathe('bell', [(.22, .42), (.3, .2), (.42, 0), (.56, -.24), (.66, -.42)], steel),
         lathe('lip', [(.64, -.4), (.69, -.43), (.69, -.47), (.64, -.45)], orange),
         lathe('glow', [(.0, .3), (.2, .38), (.4, .02), (.6, -.38), (.0, -.38)], hot)]
for p in parts: p.parent = g
# the plume: emission that fades from white-hot at the nozzle to orange and then nothing
fm = bpy.data.materials.new('flame'); fm.use_nodes = True; nt = fm.node_tree; nt.nodes.clear()
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp2 = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs[0]); nt.links.new(sep.outputs['Z'], ramp2.inputs[0])
e = ramp.color_ramp.elements; e[0].position = 0; e[0].color = (.9, .12, .01, 1); e[1].position = 1; e[1].color = (1, .8, .4, 1); x = e.new(.55); x.color = (1, .42, .05, 1)
e2 = ramp2.color_ramp.elements; e2[0].position = 0; e2[0].color = (1, 1, 1, 1); e2[1].position = .7; e2[1].color = (.05, .05, .05, 1)
nt.links.new(ramp.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 3.2
nt.links.new(ramp2.outputs['Color'], mix.inputs[0]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(tr.outputs[0], mix.inputs[1])
nt.links.new(mix.outputs[0], o_.inputs['Surface']); fm.blend_method = 'BLEND' if hasattr(fm, 'blend_method') else None
fl = lathe('flame', [(.0, -.3), (.5, -.45), (.52, -.8), (.36, -1.2), (.16, -1.5), (.0, -1.62)], fm); fl.modifiers.clear(); fl.parent = g
g.rotation_euler = (math.radians(-28), math.radians(0), math.radians(-24))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.5; cam.location = (0, -8, -.15); cam.rotation_euler = (math.radians(90), 0, 0)
for loc, en, col in [((-4, -5, 5), 900, (1, .9, .8)), ((5, -2, 2), 500, (.5, .8, 1)), ((0, 4, 3), 400, (1, .7, .4))]:
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = en; l.data.size = 4; l.data.color = col; l.location = loc; bpy.context.collection.objects.link(l)
    l.rotation_euler = (0, 0, 0); d = l.constraints.new('TRACK_TO'); d.target = g; d.track_axis = 'TRACK_NEGATIVE_Z'; d.up_axis = 'UP_Y'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.05, .06, .1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
