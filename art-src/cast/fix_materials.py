"""Free material fixes for Meshy GLBs (no regeneration).

  Blender -b -P art-src/cast/fix_materials.py -- <in.glb> <out.glb> <id>

ids: boss-heart (violet-grey crystal + violet glow), core (white-hot to orange
emissive plasma, dark cage), boss-overclock (red-hot fins), hush (near-black
matte). Procedural colours are baked to 1024 textures so the GLB carries them.
"""
import bpy, sys, math

a = sys.argv[sys.argv.index("--") + 1:]
SRC, DST, MID = a[0], a[1], a[2]
RES = 1024

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
mat = obj.data.materials[0]
nt = mat.node_tree
N, L = nt.nodes, nt.links
bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
base_link = bsdf.inputs["Base Color"].links[0]
base_tex = base_link.from_node  # Image_0


def node(t, **kw):
    n = N.new(t)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def lum(sock):
    rgb2bw = node("ShaderNodeRGBToBW")
    L.new(sock, rgb2bw.inputs[0])
    return rgb2bw.outputs[0]


def ramp(fac, stops):
    r = node("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) > len(stops):
        els.remove(els[-1])
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, c) in zip(els, stops):
        e.position, e.color = p, (*c, 1)
    L.new(fac, r.inputs[0])
    return r.outputs[0]


def mix(fac, c1, c2, blend="MIX"):
    m = node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    else:
        L.new(fac, m.inputs[0])
    for i, c in ((6, c1), (7, c2)):
        if isinstance(c, tuple):
            m.inputs[i].default_value = (*c, 1)
        else:
            L.new(c, m.inputs[i])
    return m.outputs[2]


def math_op(op, x, y):
    m = node("ShaderNodeMath", operation=op)
    for i, v in ((0, x), (1, y)):
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            L.new(v, m.inputs[i])
    return m.outputs[0]


def bake(color_sock, name, srgb=True):
    """Bake a colour socket to a new image through an Emission shader."""
    img = bpy.data.images.new(name, RES, RES, alpha=False)
    if not srgb:
        img.colorspace_settings.name = "Non-Color"
    tex = node("ShaderNodeTexImage", image=img)
    em = node("ShaderNodeEmission")
    L.new(color_sock, em.inputs[0])
    old = out.inputs["Surface"].links[0].from_socket
    L.new(em.outputs[0], out.inputs["Surface"])
    for n in N:
        n.select = False
    tex.select = True
    N.active = tex
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 1
    s.cycles.device = "CPU"
    s.render.bake.margin = 8
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type="EMIT")
    L.new(old, out.inputs["Surface"])
    N.remove(em)
    img.pack()
    return tex


base = base_tex.outputs["Color"]

if MID == "hush":
    L.remove(base_link)
    bsdf.inputs["Base Color"].default_value = (0.0033, 0.0033, 0.0052, 1)  # #0b0b10
    for k in ("Metallic", "Roughness"):
        for l in list(bsdf.inputs[k].links):
            L.remove(l)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
else:
    if MID == "boss-heart":
        # grey -> violet-grey tint; bright crystal faces glow violet
        new_base = mix(0.85, base, (0.62, 0.45, 0.95), "MULTIPLY")
        mask = ramp(lum(base), [(0.25, (0, 0, 0)), (0.7, (1, 1, 1))])
        emit = mix(mask, (0, 0, 0), (0.45, 0.08, 1.0))
        strength = 2.0
    elif MID == "core":
        # bright plasma glows white-hot, dimmer patches orange, dark cage stays dark
        new_base = base
        emit = ramp(lum(base), [(0.25, (0, 0, 0)), (0.4, (0.9, 0.12, 0.0)),
                                (0.7, (1.0, 0.38, 0.02)), (0.97, (1.0, 0.85, 0.5))])
        # dark base under the plasma so the emission carries the colour
        new_base = mix(ramp(lum(base), [(0.25, (0, 0, 0)), (0.4, (1, 1, 1))]), base, (0.06, 0.03, 0.02))
        strength = 1.1
    elif MID == "boss-overclock":
        # fins = geometry far from the vertical axis
        rs = sorted(math.hypot(v.co.x, v.co.y) for v in obj.data.vertices)
        r_lo, r_hi = rs[int(len(rs) * 0.55)], rs[int(len(rs) * 0.97)]
        tc = node("ShaderNodeTexCoord")
        sep = node("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        r = math_op("SQRT", math_op("ADD", math_op("MULTIPLY", sep.outputs[0], sep.outputs[0]),
                                    math_op("MULTIPLY", sep.outputs[1], sep.outputs[1])), 0)
        fac = node("ShaderNodeMapRange", clamp=True)
        L.new(r, fac.inputs[0])
        fac.inputs[1].default_value, fac.inputs[2].default_value = r_lo, r_hi
        heat = ramp(fac.outputs[0], [(0.0, (0, 0, 0)), (0.35, (0.5, 0.01, 0.0)),
                                     (0.75, (1.0, 0.08, 0.0)), (1.0, (1.0, 0.35, 0.02))])
        new_base = mix(fac.outputs[0], base, (0.04, 0.01, 0.01))
        emit = heat
        strength = 1.2
    base_img = bake(new_base, MID + "_base") if new_base is not base else base_tex
    emit_img = bake(emit, MID + "_emit")
    L.new(base_img.outputs["Color"], bsdf.inputs["Base Color"])
    L.new(emit_img.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = strength

bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB")
print("FIXED", MID)
