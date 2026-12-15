# v5r34: a toon pass for a finished Blender scene (Cycles CPU), so a glossy PBR render sits with the toon cast:
# every material becomes a flat colour on a Toon BSDF (hard light/shadow step) over a soft ambient, so a part reads in two or
# three tones; emissive parts keep their glow; the scene is lit by one warm key sun and one cool rim sun (each adds one step);
# Freestyle draws an ink outline (silhouette, borders, creases, contours) in the cast's ink colour.
# use: sys.path.insert(0, <repo>/tools/art); import toon_kit; toon_kit.toonify(target=<object to aim the suns at>, px=2.4)
import bpy, math


def _lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def _flat_colour(m):
    """One representative colour for a material: the Principled base colour, or the middle of the ramp/texture feeding it."""
    nt = m.node_tree
    P = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if P is None:
        return (0.6, 0.6, 0.6, 1), None, 0.0, 0.0
    bc = P.inputs['Base Color']
    col = tuple(bc.default_value)
    if bc.is_linked:
        src = bc.links[0].from_node
        seen = 0
        while src is not None and seen < 6:
            seen += 1
            if src.type == 'VALTORGB':
                e = src.color_ramp.elements
                a, b = e[0].color, e[-1].color
                col = tuple(a[i] * 0.35 + b[i] * 0.65 for i in range(4))
                break
            if src.type == 'RGB':
                col = tuple(src.outputs[0].default_value)
                break
            if src.type in ('MIX', 'MIX_RGB'):
                ins = [i for i in src.inputs if i.type == 'RGBA' and not i.is_linked]
                if ins:
                    col = tuple(ins[0].default_value)
                    break
            nxt = [i for i in src.inputs if i.is_linked and i.type == 'RGBA']
            src = nxt[0].links[0].from_node if nxt else None
    em = P.inputs['Emission Color'].default_value
    es = P.inputs['Emission Strength'].default_value
    metal = P.inputs['Metallic'].default_value
    return col, tuple(em), es, metal


def toon_material(m, shadow=0.42):
    col, em, es, metal = _flat_colour(m)
    # metal has no reflections to show in a toon render: a step darker and a little cooler than its base colour
    if metal > 0.5:
        col = (col[0] * 0.72, col[1] * 0.74, col[2] * 0.8, 1)
    alpha = 1.0
    P = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if P is not None:
        alpha = P.inputs['Alpha'].default_value
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    toon = nt.nodes.new('ShaderNodeBsdfToon'); toon.component = 'DIFFUSE'
    toon.inputs['Color'].default_value = col; toon.inputs['Size'].default_value = 0.62; toon.inputs['Smooth'].default_value = 0.03
    # ambient: the colour itself, dimmed, so the shadow side is a flat darker tone of the same colour (never black)
    amb = nt.nodes.new('ShaderNodeEmission'); amb.inputs['Color'].default_value = col; amb.inputs['Strength'].default_value = shadow
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(toon.outputs[0], add.inputs[0]); nt.links.new(amb.outputs[0], add.inputs[1])
    last = add
    if es and es > 0.05 and max(em[:3]) > 0.01:
        e2 = nt.nodes.new('ShaderNodeEmission'); e2.inputs['Color'].default_value = em; e2.inputs['Strength'].default_value = min(es, 4.0)
        a2 = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(last.outputs[0], a2.inputs[0]); nt.links.new(e2.outputs[0], a2.inputs[1]); last = a2
    if alpha < 0.99:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(last.outputs[0], mx.inputs[2]); last = mx
    nt.links.new(last.outputs[0], out.inputs['Surface'])


def toonify(target=None, px=2.4, ink='#0b0f1c', key=(1.0, 0.9, 0.78), key_e=3.2, rim=(0.55, 0.8, 1.0), rim_e=1.1,
            key_from=(1.0, -1.2, 1.1), rim_from=(-1.2, 1.0, 0.4), crease=134, shadow=0.42):
    sc = bpy.context.scene
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree:
            toon_material(m, shadow)
    for o in [o for o in sc.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(o)
    from mathutils import Vector
    for name, col, en, fr in (('key', key, key_e, key_from), ('rim', rim, rim_e, rim_from)):   # a sun's light runs along its -Z: point its +Z at where the light comes from
        L = bpy.data.lights.new(name, 'SUN'); L.color = col; L.energy = en; L.angle = math.radians(1.0)
        ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob); ob.rotation_euler = Vector(fr).to_track_quat('Z', 'Y').to_euler()
    if sc.world and sc.world.use_nodes:
        bg = sc.world.node_tree.nodes.get('Background')
        if bg:
            bg.inputs[1].default_value = 0.0   # the ambient is in the materials, so the steps stay flat
    sc.view_settings.view_transform = 'Standard'
    try:
        sc.view_settings.look = 'None'
    except TypeError:
        pass
    # Freestyle ink outline
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = px
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(crease)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
    ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_contour = True; ls.select_external_contour = True
    st = ls.linestyle
    if st is None:   # factory-empty scenes have a lineset without a line style
        st = ls.linestyle = bpy.data.linestyles.new('ink')
    st.color = _lin(ink); st.thickness = px; st.alpha = 1.0
    st.caps = 'ROUND'
    return sc
