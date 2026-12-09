"""Rift Breaker v3: chapter dioramas. One floating 3D scene per world for the campaign screen.

Headless:
  Blender -b -P art-src/chapters/build_chapters.py -- <meteor_glb_dir> <cosmic_glb_dir> <out_dir> [ids]

Each is a rock slab cut flat on top, with the world's pieces on it and a sky object behind, rendered at 768 px
on a transparent background from one 3/4 camera, so the campaign screen can stack them like islands.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
METEORS, COSMIC, OUT = a[:3]
ONLY = set(a[3:])
os.makedirs(OUT, exist_ok=True)
VIEW = Vector((0.55, -1.0, 0.75)).normalized()


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def M(col, metal=0.0, rough=0.7, emit=None, es=0.0, noise=0.0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    if noise:
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 3.0, 6
        mr = N.new("ShaderNodeMapRange")
        L.new(nz.outputs[0], mr.inputs[0])
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.35, 0.65
        mr.inputs[3].default_value, mr.inputs[4].default_value = 1 - noise, 1 + noise
        mx = N.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs[0].default_value = 1
        mx.inputs[6].default_value = (*lin(col), 1)
        L.new(mr.outputs[0], mx.inputs[7])
        L.new(mx.outputs[2], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*lin(col), 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    return m


def put(o, m, smooth=True):
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    return o


def glb(path, loc, fit, rot=None, es=None):
    rnd = random.Random(hash(path) & 0xfff)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = list(set(bpy.data.objects) - before)
    root = bpy.data.objects.new("g", None)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
    ctr = sum(pts, Vector()) / len(pts)
    for o in new:
        if o.parent is None:
            o.parent = root
            o.location -= ctr
    root.location = loc
    root.rotation_euler = rot if rot is not None else (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))
    root.scale = (fit / size,) * 3
    if es is not None:   # glowing cosmic objects: emissive = their colour map, as in the game
        for o in meshes:
            for m in o.data.materials:
                b = m.node_tree.nodes.get("Principled BSDF")
                t = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
                if b and t:
                    m.node_tree.links.new(t[0].outputs[0], b.inputs["Emission Color"])
                    b.inputs["Emission Strength"].default_value = es
    return root


def rock(kid, loc, fit, rot=None):
    fit *= 1.7   # chunky, like toy pieces on the island; sunk a little into the ground
    return glb(os.path.join(METEORS, kid + ".glb"), (loc[0], loc[1], 0.08 + fit * 0.32), fit, rot)


def pebbles(col, n=16, seed=2):
    rnd = random.Random(seed)
    for k in range(n):
        a, r = rnd.uniform(0, 6.283), rnd.uniform(0.3, 1.9)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.05, 0.14), location=(math.cos(a) * r, math.sin(a) * r * 0.9, 0.08))
        o = bpy.context.active_object
        o.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), 0)
        put(o, M(col, rough=0.9), False)


def cosmic(cid, loc, fit, es=1.0, rot=(0, 0, 0)):
    return glb(os.path.join(COSMIC, cid + ".glb"), loc, fit, rot, es)


def slab(top, side, rim=None, seed=1, R=2.2):
    """The island: a rock cut flat on top, with a thin coloured top layer."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=R, location=(0, 0, 0))
    o = bpy.context.active_object
    o.scale = (1.0, 0.92, 0.75)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.0], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    t = bpy.data.textures.new("d", "CLOUDS")
    t.noise_scale, t.noise_depth = 0.6, 3
    md = o.modifiers.new("d", "DISPLACE")
    md.texture, md.strength = t, 0.45
    md.texture_coords = "LOCAL"
    put(o, M(side, noise=0.35))
    # the top: a slightly bevelled disc
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=R * 0.985, depth=0.16, location=(0, 0, 0.0))
    tp = bpy.context.active_object
    tp.scale = (1.0, 0.92, 1.0)
    bv = tp.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = 0.06, 3
    put(tp, M(top, noise=0.25, rough=0.8))
    if rim:
        bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.99, minor_radius=0.025, location=(0, 0, 0.08))
        r = bpy.context.active_object
        r.scale = (1.0, 0.92, 1.0)
        put(r, M(rim, emit=rim, es=2.5))


def sphere(r, loc, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    return put(bpy.context.active_object, m)


def crystals(x, y, col, n=5, h=0.9, seed=3, es=0.8):
    rnd = random.Random(seed)
    for k in range(n):
        hh = h * rnd.uniform(0.5, 1.0) if k else h
        r = 0.09 if k else 0.13
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r, depth=hh)
        c = put(bpy.context.active_object, M(col, 0.1, 0.15, emit=col, es=es), False)
        d = Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 1)).normalized() if k else Vector((0, 0, 1))
        c.matrix_world = Matrix.Translation((x + d.x * 0.15, y + d.y * 0.15, 0.08 + hh / 2 * d.z)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0, depth=0.16)
        tp = put(bpy.context.active_object, M(col, 0.1, 0.1, emit=col, es=es * 1.4), False)
        tp.matrix_world = c.matrix_world @ Matrix.Translation((0, 0, hh / 2 + 0.08))


def satellite(x, y, z, k=1.5):
    """Gold-foil bus, two blue solar wings with cell grid, and a dish."""
    bpy.ops.mesh.primitive_cube_add(size=0.3 * k, location=(x, y, z))
    bus = bpy.context.active_object
    bv = bus.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.02, 2
    put(bus, M("#e0b048", 0.9, 0.35, noise=0.25), False)
    pm = bpy.data.materials.new("cells"); pm.use_nodes = True
    PN, PL = pm.node_tree.nodes, pm.node_tree.links
    pb = PN["Principled BSDF"]; pb.inputs["Metallic"].default_value, pb.inputs["Roughness"].default_value = 0.6, 0.25
    br = PN.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 6
    br.inputs["Color1"].default_value = br.inputs["Color2"].default_value = (*lin("#1a3a9a"), 1)
    br.inputs["Mortar"].default_value = (*lin("#c0c8d8"), 1); br.inputs["Mortar Size"].default_value = 0.03
    PL.new(br.outputs["Color"], pb.inputs["Base Color"])
    pb.inputs["Emission Color"].default_value, pb.inputs["Emission Strength"].default_value = (*lin("#2a4aff"), 1), 0.25
    for sgn in (1, -1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.015 * k, depth=0.18 * k, location=(x + sgn * 0.24 * k, y, z), rotation=(0, math.radians(90), 0))
        put(bpy.context.active_object, M("#c0c8d0", 0.9, 0.3))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + sgn * 0.62 * k, y, z))
        p = bpy.context.active_object
        p.scale = (0.6 * k, 0.24 * k, 0.012)
        put(p, pm, False)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14 * k, location=(x, y - 0.2 * k, z + 0.12 * k), segments=24, ring_count=12)
    d = bpy.context.active_object
    d.scale = (1, 1, 0.35); d.rotation_euler = (math.radians(-60), 0, 0)
    put(d, M("#f0f0f0", 0.2, 0.4))



def _ramp(N, L, src, stops):
    r = N.new("ShaderNodeValToRGB")
    L.new(src, r.inputs[0])
    el = r.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (pos, col) in zip(el, stops):
        e.position, e.color = pos, (*lin(col), 1)
    return r


def planet(kind, r, loc):
    """A readable planet: Earth with continents, clouds and air glow; Mars with dark plains and a polar cap;
    an ice giant with soft bands."""
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.1
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    if kind == "earth":
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 1.1, 10, 0.6
        land = _ramp(N, L, nz.outputs["Fac"], [(0.0, "#0a2a6a"), (0.5, "#1a5ab0"), (0.53, "#3a8a3a"), (0.6, "#6a8a3a"), (0.68, "#a8885a")])
        pole = N.new("ShaderNodeMath"); pole.operation = "ABSOLUTE"; L.new(sep.outputs["Z"], pole.inputs[0])
        ice = N.new("ShaderNodeMapRange"); L.new(pole.outputs[0], ice.inputs[0])
        ice.inputs[1].default_value, ice.inputs[2].default_value = 0.93 * r, 0.97 * r
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(ice.outputs[0], mx.inputs[0]); L.new(land.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.95, 0.97, 1, 1)
        L.new(mx.outputs[2], b.inputs["Base Color"])
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*lin("#0a2050"), 1), 0.4
    elif kind == "mars":
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 8
        c = _ramp(N, L, nz.outputs["Fac"], [(0.35, "#5a2a18"), (0.5, "#b8582e"), (0.65, "#e09060")])
        pole = N.new("ShaderNodeMapRange"); L.new(sep.outputs["Z"], pole.inputs[0])
        pole.inputs[1].default_value, pole.inputs[2].default_value = 0.94 * r, 0.97 * r
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(pole.outputs[0], mx.inputs[0]); L.new(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.95, 0.92, 0.9, 1)
        L.new(mx.outputs[2], b.inputs["Base Color"])
    else:   # ice giant: bands along z, warped
        wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Z"
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 0.6 / r, 2, 1
        c = _ramp(N, L, wv.outputs["Fac"], [(0.1, "#3a62c8"), (0.5, "#5a8ae4"), (0.9, "#7aa8ec")])
        L.new(c.outputs[0], b.inputs["Base Color"])
    o = sphere(r, loc, m, 96)
    o.rotation_euler = (-0.35, 0.2, 0.8)
    if kind == "earth":   # clouds
        cm = bpy.data.materials.new("cl"); cm.use_nodes = True
        try: cm.surface_render_method = "BLENDED"
        except AttributeError: pass
        CN, CL = cm.node_tree.nodes, cm.node_tree.links
        cb = CN["Principled BSDF"]; cb.inputs["Base Color"].default_value = (1, 1, 1, 1)
        cn = CN.new("ShaderNodeTexNoise"); cn.inputs["Scale"].default_value, cn.inputs["Detail"].default_value = 1.7, 4
        cn.inputs["Roughness"].default_value, cn.inputs["Distortion"].default_value = 0.45, 0.6
        ct = CN.new("ShaderNodeTexCoord")
        st = CN.new("ShaderNodeVectorMath"); st.operation = "MULTIPLY"; st.inputs[1].default_value = (1.0, 1.0, 2.6)
        CL.new(ct.outputs["Object"], st.inputs[0]); CL.new(st.outputs[0], cn.inputs["Vector"])
        ca = CN.new("ShaderNodeMapRange"); CL.new(cn.outputs["Fac"], ca.inputs[0])
        ca.inputs[1].default_value, ca.inputs[2].default_value = 0.47, 0.72
        CL.new(ca.outputs[0], cb.inputs["Alpha"])
        sphere(r * 1.015, loc, cm, 96)
    # thin air glow on the rim
    am = bpy.data.materials.new("air"); am.use_nodes = True
    try: am.surface_render_method = "BLENDED"
    except AttributeError: pass
    AN, AL = am.node_tree.nodes, am.node_tree.links
    AN.remove(AN["Principled BSDF"])
    lw = AN.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.12
    pw = AN.new("ShaderNodeMath"); pw.operation = "POWER"; AL.new(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = 5
    em, tr, ms = AN.new("ShaderNodeEmission"), AN.new("ShaderNodeBsdfTransparent"), AN.new("ShaderNodeMixShader")
    em.inputs[0].default_value = (*lin({"earth": "#7ab8ff", "mars": "#ffb088"}.get(kind, "#9ad0ff")), 1)
    em.inputs[1].default_value = 2
    AL.new(pw.outputs[0], ms.inputs[0]); AL.new(tr.outputs[0], ms.inputs[1]); AL.new(em.outputs[0], ms.inputs[2])
    AL.new(ms.outputs[0], AN["Material Output"].inputs[0])
    sphere(r * 1.03, loc, am, 96)
    halo(r, loc, {"earth": "#7ab8ff", "mars": "#ffb088"}.get(kind, "#9ad0ff"), k=1.08, strength=0.7)
    return o


def halo(r, loc, col, k=1.14, strength=1.1):
    """A soft glow just outside the limb: an emissive shell bright where it grazes the planet's edge."""
    hm = bpy.data.materials.new("halo"); hm.use_nodes = True; HN, HL = hm.node_tree.nodes, hm.node_tree.links
    try: hm.surface_render_method = "BLENDED"
    except AttributeError: pass
    HN.remove(HN["Principled BSDF"])
    lw = HN.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5   # facing is linear in the view angle at blend 0.5
    flimb = 1 - math.sqrt(1 - 1 / (k * k))              # facing (0 = towards the camera) where the shell meets the limb
    mr = HN.new("ShaderNodeMapRange"); HL.new(lw.outputs["Facing"], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value = flimb, 1.0
    mr.inputs[3].default_value, mr.inputs[4].default_value = 1.0, 0.0
    gt = HN.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; HL.new(lw.outputs["Facing"], gt.inputs[0]); gt.inputs[1].default_value = flimb
    pw = HN.new("ShaderNodeMath"); pw.operation = "POWER"; HL.new(mr.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 3.0
    pg = HN.new("ShaderNodeMath"); pg.operation = "MULTIPLY"; HL.new(pw.outputs[0], pg.inputs[0]); HL.new(gt.outputs[0], pg.inputs[1])
    em, tr, ms = HN.new("ShaderNodeEmission"), HN.new("ShaderNodeBsdfTransparent"), HN.new("ShaderNodeMixShader")
    em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = strength
    mul = HN.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.85; HL.new(pg.outputs[0], mul.inputs[0])
    HL.new(mul.outputs[0], ms.inputs[0]); HL.new(tr.outputs[0], ms.inputs[1]); HL.new(em.outputs[0], ms.inputs[2])
    HL.new(ms.outputs[0], HN["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * k, location=loc, segments=96, ring_count=48)
    h = bpy.context.active_object; h.data.materials.append(hm); h.data.shade_smooth()




def beacon(x, y, col="#ff8a30"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.04, depth=0.8, location=(x, y, 0.48))
    put(bpy.context.active_object, M("#9aa4b0", 0.8, 0.3))
    sphere(0.08, (x, y, 0.92), M(col, emit=col, es=8))


def ring_gate(loc, R, col):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=R * 0.09, major_segments=64, minor_segments=16, location=loc, rotation=(math.radians(90), 0, math.radians(25)))
    put(bpy.context.active_object, M("#8a90a0", 0.8, 0.3))
    for k in range(8):
        a = k * math.pi / 4
        p = Vector((math.cos(a) * R, 0, math.sin(a) * R))
        p.rotate(Matrix.Rotation(math.radians(25), 3, "Z"))
        sphere(R * 0.07, Vector(loc) + p, M(col, emit=col, es=6), 16)
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=R * 0.92, fill_type="NGON", location=loc, rotation=(math.radians(90), 0, math.radians(25)))
    mem = bpy.context.active_object
    m = M(col, emit=col, es=1.6)
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        pass
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value = 0.22
    put(mem, m)


def disc_galaxy(loc, R, col, core):
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=R, fill_type="NGON", location=loc, rotation=(math.radians(70), 0, math.radians(-20)))
    g = bpy.context.active_object
    m = bpy.data.materials.new("gal")
    m.use_nodes = True
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        pass
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    vl = N.new("ShaderNodeVectorMath")
    vl.operation = "LENGTH"
    L.new(tc.outputs["Object"], vl.inputs[0])
    wv = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value = 1.6, 8
    fall = N.new("ShaderNodeMapRange")
    L.new(vl.outputs["Value"], fall.inputs[0])
    fall.inputs[1].default_value, fall.inputs[2].default_value, fall.inputs[3].default_value, fall.inputs[4].default_value = 0, R, 1, 0
    a1 = N.new("ShaderNodeMath")
    a1.operation = "MULTIPLY"
    L.new(fall.outputs[0], a1.inputs[0])
    L.new(wv.outputs["Fac"], a1.inputs[1])
    a2 = N.new("ShaderNodeMath")
    a2.operation = "POWER"
    L.new(fall.outputs[0], a2.inputs[0])
    a2.inputs[1].default_value = 4
    tot = N.new("ShaderNodeMath")
    tot.operation = "ADD"
    tot.use_clamp = True
    L.new(a1.outputs[0], tot.inputs[0])
    L.new(a2.outputs[0], tot.inputs[1])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(a2.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value, mx.inputs[7].default_value = (*lin(col), 1), (*lin(core), 1)
    em, tr, ms = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
    L.new(mx.outputs[2], em.inputs[0])
    em.inputs[1].default_value = 2
    L.new(tot.outputs[0], ms.inputs[0])
    L.new(tr.outputs[0], ms.inputs[1])
    L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], N["Material Output"].inputs[0])
    put(g, m)


# ---------------------------------------------------------------- the nine worlds
def stream():
    slab("#8a8478", "#5a5048", rim="#7fc8ff")
    planet("earth", 1.3, (-1.4, 2.6, 1.0))
    pebbles("#6a6258")
    satellite(0.7, 0.3, 1.05)
    rock("m-chondrite", (-0.7, -0.4, 0.45), 0.75)
    rock("m-pebble", (0.2, -1.0, 0.25), 0.4)
    rock("m-fusion", (1.2, -0.6, 0.35), 0.55)
    rock("m-glass", (-0.2, 0.8, 0.3), 0.45)
    beacon(-1.4, 0.2, "#7fc8ff")


def belt():
    slab("#9a7458", "#5a4030", rim="#ffa060")
    planet("mars", 0.8, (1.2, 2.5, 0.95))
    pebbles("#7a5a40")
    rock("m-m-type", (-0.6, -0.2, 0.5), 1.0)
    rock("m-platinum", (0.8, 0.3, 0.45), 0.8)
    rock("m-s-type", (0.4, -1.0, 0.3), 0.55)
    rock("m-pallasite", (-1.2, 0.7, 0.35), 0.6)
    beacon(1.3, -0.5)


def ice():
    slab("#a8cce4", "#4a6a8a", rim="#9fe0ff")
    planet("ice", 0.95, (-1.5, 2.5, 0.9))
    pebbles("#e8f4ff")
    crystals(-0.5, 0.1, "#9fd6ff", 7, 1.6, es=0.5)
    crystals(0.9, -0.6, "#ff9ac8", 5, 1.1, seed=5, es=0.5)
    rock("m-water-ice", (0.8, 0.7, 0.4), 0.7)
    rock("m-tholin", (-1.0, -0.9, 0.3), 0.5)


def dark():
    slab("#3a3448", "#1e1a26", rim="#9a7aff")
    sphere(0.12, (1.4, 2.6, 1.6), M("#fff2c8", emit="#fff2c8", es=12))
    pebbles("#3a3448")
    rock("m-dark-comet", (-0.3, 0.1, 0.55), 1.1)
    rock("m-key-dark", (0.9, -0.7, 0.35), 0.5)
    rock("m-interstellar", (-1.2, -0.6, 0.3), 0.6)
    crystals(1.1, 0.6, "#9a7aff", 5, 1.0, seed=8, es=1.5)


def centauri():
    slab("#a8805a", "#5a4030", rim="#ffc060")
    cosmic("star-sun", (-1.2, 2.6, 0.9), 2.0, es=0.7)
    cosmic("star-sun", (1.2, 3.0, 1.5), 1.2, es=0.7)
    cosmic("star-red", (2.1, 2.0, 0.6), 0.45, es=0.7)
    pebbles("#7a5a40")
    rock("m-rogue-iron", (-0.6, -0.3, 0.45), 0.8)
    rock("m-presolar", (0.7, 0.1, 0.4), 0.6)
    rock("m-diamond", (0.2, -1.0, 0.3), 0.5)
    beacon(-1.3, 0.6, "#ffc060")


def gate():
    slab("#6a7080", "#3a3e48", rim="#5ae8ff")
    ring_gate((0.0, 0.5, 1.45), 1.3, "#5ae8ff")
    pebbles("#4a4e58")
    rock("m-key-belt", (-1.3, -0.6, 0.3), 0.5)
    rock("m-m-type", (1.3, -0.7, 0.3), 0.5)


def sgra():
    slab("#5a4030", "#2a1a14", rim="#ffa030")
    cosmic("blackhole", (0.0, 2.6, 1.1), 3.4, es=0.45, rot=(math.radians(15), 0.2, 0))
    pebbles("#3a2a20")
    rock("g-sgra-1", (-0.8, -0.4, 0.35), 0.6)
    rock("g-sgra-3", (0.6, -0.2, 0.5), 0.9)
    rock("g-sgra-4", (0.2, -1.1, 0.3), 0.5)


def lmc():
    slab("#8a5a70", "#4a2a3a", rim="#ff8ab8")
    cosmic("star-blue", (-1.3, 2.5, 0.9), 1.4, es=0.35)
    pebbles("#6a3a50")
    crystals(0.9, 0.4, "#ff9ad0", 6, 1.4, seed=11, es=0.8)
    rock("g-lmc-2", (-0.6, -0.4, 0.4), 0.7)
    rock("g-lmc-3", (0.3, -1.0, 0.3), 0.55)
    rock("g-lmc-4", (-1.3, 0.5, 0.35), 0.55)


def andromeda():
    slab("#5a6a90", "#2a3048", rim="#7ad0ff")
    disc_galaxy((0.2, 2.4, 1.2), 2.0, "#7a9aff", "#fff0d0")
    pebbles("#3a4060")
    rock("g-and-4", (-0.4, 0.0, 0.55), 1.0)
    rock("g-and-1", (0.9, -0.6, 0.3), 0.5)
    rock("g-and-3", (-1.2, -0.7, 0.3), 0.55)


WORLDS = {"stream": stream, "belt": belt, "ice": ice, "dark": dark, "centauri": centauri, "gate": gate,
          "sgra": sgra, "lmc": lmc, "andromeda": andromeda}

for k, fn in WORLDS.items():
    if ONLY and k not in ONLY:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 48
    s.view_settings.view_transform = "Standard"
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 768
    s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.quality = "WEBP", "RGBA", 88
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.13, 0.18, 1)
    fn()
    for nm, loc, col, e in (("key", (-5, -6, 8), (1.0, 0.92, 0.82), 2200), ("rim", (6, 5, 4), (0.5, 0.75, 1.0), 2000), ("fill", (5, -7, 0), (0.7, 0.75, 1.0), 500)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e, col, 6
        lo = bpy.data.objects.new(nm, ld)
        s.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c")
    cd.type, cd.ortho_scale = "ORTHO", 5.6
    cam = bpy.data.objects.new("c", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    cam.location = Vector((0, 0.5, 0.45)) + VIEW * 40
    cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
    cd.clip_end = 200
    s.render.filepath = os.path.join(OUT, "chapter-%s.webp" % k)
    bpy.ops.render.render(write_still=True)
    print("CHAPTER", k)
