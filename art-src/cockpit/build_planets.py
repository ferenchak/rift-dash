"""Rift Breaker v5: the hero planet seen through the bridge glass, one per stage.
  /tmp/bpyenv/bin/python art-src/cockpit/build_planets.py <out_dir> [stage ...]
Writes planet-<stage>.png (1024x1024, transparent): a lit sphere with an atmosphere rim, sun from the upper left.
Everything is procedural (noise textures), so the set looks like one family."""
import bpy, sys, os, math

args = [a for a in sys.argv[1:] if not a.endswith('.py')]
OUT = args[0] if args else '/tmp/ck/planets'
# stage: (ocean/base colour, land/band colour, detail colour, kind, atmosphere colour, atmosphere strength)
P = {
    'stream': ((.02, .09, .3), (.16, .3, .1), (.62, .55, .38), 'earth', (.35, .6, 1), 1.0),
    'belt': ((.42, .14, .05), (.6, .28, .12), (.25, .08, .04), 'rock', (1, .55, .35), .35),
    'ice': ((.04, .14, .55), (.12, .32, .8), (.5, .75, 1), 'bands', (.4, .65, 1), .8),
    'dark': ((.3, .14, .1), (.5, .3, .22), (.75, .7, .66), 'rock', (.7, .7, .9), .15),
    'centauri': ((.24, .08, .05), (.5, .2, .08), (.12, .1, .12), 'earth', (1, .45, .3), .7),
    'sgra': ((.0, .0, .0), (.0, .0, .0), (0, 0, 0), 'hole', (1, .6, .25), 1.0),
    'lmc': ((.55, .2, .4), (.8, .45, .65), (.3, .1, .3), 'bands', (1, .5, .8), .8),
    'andromeda': ((.2, .16, .5), (.42, .36, .8), (.8, .8, 1), 'bands', (.6, .55, 1), .8),
    'jupiter': ((.55, .36, .2), (.85, .75, .6), (.4, .2, .1), 'bands', (1, .85, .7), .4),
}
DEFAULT = [k for k in P if k != 'jupiter']  # jupiter is for the event pictures only
STAGES = args[1:] or DEFAULT


def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith('i_'):
            n.inputs[k[2:].replace('_', ' ')].default_value = v
        else:
            setattr(n, k, v)
    return n


def planet_mat(c0, c1, c2, kind):
    m = bpy.data.materials.new('pl'); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .75
    tc = node(nt, 'ShaderNodeTexCoord')
    if kind == 'bands':
        sep = node(nt, 'ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
        nz = node(nt, 'ShaderNodeTexNoise', i_Scale=3.0, i_Detail=6.0)
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        add = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L.new(nz.outputs['Fac'], add.inputs[0]); add.inputs[1].default_value = .25; L.new(sep.outputs['Z'], add.inputs[2])
        wave = node(nt, 'ShaderNodeMath', operation='SINE'); m2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); m2.inputs[1].default_value = 14
        L.new(add.outputs[0], m2.inputs[0]); L.new(m2.outputs[0], wave.inputs[0])
        fac = wave.outputs[0]
    else:
        nz = node(nt, 'ShaderNodeTexNoise', i_Scale=2.2 if kind == 'earth' else 4.0, i_Detail=12.0, i_Roughness=.62)
        L.new(tc.outputs['Object'], nz.inputs['Vector']); fac = nz.outputs['Fac']
    ramp = node(nt, 'ShaderNodeValToRGB'); L.new(fac, ramp.inputs['Fac'])
    E = ramp.color_ramp.elements
    if kind == 'earth':
        E[0].position, E[1].position = .5, .53; E[0].color = (*c0, 1); E[1].color = (*c1, 1)
        e = E.new(.62); e.color = (*c2, 1)
    elif kind == 'bands':
        E[0].position, E[1].position = 0.0, 1.0; E[0].color = (*c0, 1); E[1].color = (*c1, 1); e = E.new(.55); e.color = (*c2, 1)
    else:
        E[0].position, E[1].position = .35, .7; E[0].color = (*c0, 1); E[1].color = (*c1, 1); e = E.new(.52); e.color = (*c2, 1)
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if kind in ('earth', 'rock'):
        vor = node(nt, 'ShaderNodeTexVoronoi', i_Scale=7.0); L.new(tc.outputs['Object'], vor.inputs['Vector'])
        bump = node(nt, 'ShaderNodeBump', i_Strength=.25 if kind == 'rock' else .08); L.new(vor.outputs['Distance'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    if kind == 'earth':  # oceans glossier
        rr = node(nt, 'ShaderNodeMapRange'); L.new(fac, rr.inputs['Value']); rr.inputs['From Min'].default_value = .5; rr.inputs['From Max'].default_value = .53
        rr.inputs['To Min'].default_value = .3; rr.inputs['To Max'].default_value = .85; L.new(rr.outputs['Result'], b.inputs['Roughness'])
    return m


def build(st):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    c0, c1, c2, kind, atm, ak = P[st]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.5; cam.location = (0, -10, 0); cam.rotation_euler = (math.radians(90), 0, 0)
    if kind == 'hole':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.55, segments=64, ring_count=32)
        h = bpy.context.object; mh = bpy.data.materials.new('h'); mh.use_nodes = True
        mh.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1); mh.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1; h.data.materials.append(mh)
        bpy.ops.mesh.primitive_torus_add(major_radius=.9, minor_radius=.28, major_segments=96, minor_segments=24)
        d = bpy.context.object; d.scale = (1, 1, .08); d.rotation_euler = (math.radians(14), math.radians(-10), 0)
        md = bpy.data.materials.new('d'); md.use_nodes = True; nt = md.node_tree
        b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, .4, .1, 1); b.inputs['Emission Color'].default_value = (1, .42, .1, 1); b.inputs['Emission Strength'].default_value = .45
        d.data.materials.append(md)
        bpy.ops.mesh.primitive_torus_add(major_radius=.6, minor_radius=.05, major_segments=96, minor_segments=12)
        r = bpy.context.object; r.rotation_euler = (0, 0, 0); r.rotation_euler = (math.radians(90), 0, 0)
        mr = md.copy(); mr.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 4; r.data.materials.append(mr)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=128, ring_count=64); pl = bpy.context.object; bpy.ops.object.shade_smooth()
        pl.data.materials.append(planet_mat(c0, c1, c2, kind)); pl.rotation_euler = (math.radians(20), math.radians(-15), 0)
        if kind == 'earth':  # clouds
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.012, segments=128, ring_count=64); cl = bpy.context.object; bpy.ops.object.shade_smooth()
            m = bpy.data.materials.new('cl'); m.use_nodes = True; nt = m.node_tree; L = nt.links
            b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, 1, 1, 1)
            nz = node(nt, 'ShaderNodeTexNoise', i_Scale=4.5, i_Detail=10.0); rp = node(nt, 'ShaderNodeValToRGB'); L.new(nz.outputs['Fac'], rp.inputs['Fac'])
            rp.color_ramp.elements[0].position = .55; rp.color_ramp.elements[1].position = .72; L.new(rp.outputs['Color'], b.inputs['Alpha'])
            cl.data.materials.append(m)
        # atmosphere: a thin shell that glows at the rim (fresnel), on the lit side
        if ak > 0:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.06, segments=96, ring_count=48); at = bpy.context.object; bpy.ops.object.shade_smooth()
            m = bpy.data.materials.new('at'); m.use_nodes = True; nt = m.node_tree; L = nt.links
            for n in list(nt.nodes):
                if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
            out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
            lw = node(nt, 'ShaderNodeLayerWeight', i_Blend=.25); em = node(nt, 'ShaderNodeEmission', i_Color=(*atm, 1))
            mul = node(nt, 'ShaderNodeMath', operation='POWER'); L.new(lw.outputs['Facing'], mul.inputs[0]); mul.inputs[1].default_value = 3
            sk = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(mul.outputs[0], sk.inputs[0]); sk.inputs[1].default_value = 2.5 * ak
            L.new(sk.outputs[0], em.inputs['Strength'])
            tr = node(nt, 'ShaderNodeBsdfTransparent'); add = node(nt, 'ShaderNodeAddShader')
            L.new(em.outputs[0], add.inputs[0]); L.new(tr.outputs[0], add.inputs[1]); L.new(add.outputs[0], out.inputs['Surface'])
            at.data.materials.append(m)
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.5; sun.angle = math.radians(2)
    if st in ('centauri',): sun.color = (1, .7, .55)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    from mathutils import Vector
    so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (-Vector((.75, .55, -.55))).to_track_quat('Z', 'Y')  # light travels right, away and down: lit from the upper left front
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[1].default_value = .02
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = 1024; r.film_transparent = True
    sc.cycles.device = 'CPU'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    os.makedirs(OUT, exist_ok=True); r.filepath = os.path.join(OUT, 'planet-' + st + '.png')
    bpy.ops.render.render(write_still=True); print('wrote', r.filepath)


for st in STAGES:
    build(st)
