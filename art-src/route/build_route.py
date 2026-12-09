"""Rift Breaker v4: what the bridge window shows on the way from Earth to the colony. Ten stops, one backdrop each.

  Blender -b -P art-src/route/build_route.py -- <out_dir> [ids]   ->  route-<id>.webp, 1080x2340

The backdrop is drawn full-screen behind the bridge; its window spans about y 234..1778 at this size, so each
world is framed inside that area. Stars and nebula come from the world shader; planets are procedural.
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
ONLY = set(a[1:])
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 2340


def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links


def ramp(N, L, src, stops):
    r = N.new("ShaderNodeValToRGB")
    L.new(src, r.inputs[0])
    el = r.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (pos, col) in zip(el, stops):
        e.position, e.color = pos, (*lin(col), 1)
    return r


def sky(neb, neb2, density=0.6):
    """Stars (two Voronoi layers) over a faint two-colour nebula."""
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    N, L = nodes(w)
    bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    acc = None
    for sc, th, br in ((520, 0.05, 5.0), (180, 0.04, 12.0)):
        v = N.new("ShaderNodeTexVoronoi")
        v.feature = "F1"
        v.inputs["Scale"].default_value = sc
        L.new(tc.outputs["Generated"], v.inputs["Vector"])
        st = N.new("ShaderNodeMapRange")
        L.new(v.outputs["Distance"], st.inputs[0])
        st.inputs[1].default_value, st.inputs[2].default_value = th * density, 0.0
        st.inputs[3].default_value, st.inputs[4].default_value = 0, br
        if acc is None:
            acc = st.outputs[0]
        else:
            ad = N.new("ShaderNodeMath"); ad.operation = "ADD"
            L.new(acc, ad.inputs[0]); L.new(st.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 1.4, 10, 0.62
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    nr = ramp(N, L, nz.outputs["Fac"], [(0.35, "#000000"), (0.55, neb), (0.75, neb2)])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "ADD"; mul.inputs[0].default_value = 1
    L.new(nr.outputs[0], mul.inputs[6])
    sc_ = N.new("ShaderNodeCombineColor")
    L.new(acc, sc_.inputs[0]); L.new(acc, sc_.inputs[1]); L.new(acc, sc_.inputs[2])
    L.new(sc_.outputs[0], mul.inputs[7])
    L.new(mul.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = 1.0


def planet(r, loc, kind, rot=(0.3, 0.2, 0.5), atmo=None):
    m = bpy.data.materials.new(kind)
    N, L = nodes(m)
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.15
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 10, 0.6
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])

    def bands(stops, scale, dist):
        wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Z"
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = scale / r, dist
        wv.inputs["Detail"].default_value = 3
        return ramp(N, L, wv.outputs["Fac"], stops)

    if kind == "earth":
        nz.inputs["Scale"].default_value = 1.2 / r * 3
        c = ramp(N, L, nz.outputs["Fac"], [(0.0, "#08214f"), (0.5, "#1a56a8"), (0.53, "#3a7a3a"), (0.62, "#7a8a4a"), (0.7, "#b8986a")])
    elif kind == "moon":
        nz.inputs["Scale"].default_value = 2.5 / r * 3
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 6 / r * 3
        L.new(tc.outputs["Object"], vo.inputs["Vector"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"
        L.new(nz.outputs["Fac"], mx.inputs[0]); L.new(vo.outputs["Distance"], mx.inputs[1])
        c = ramp(N, L, mx.outputs[0], [(0.0, "#3a3a3e"), (0.25, "#8a8a8e"), (0.45, "#c8c8c8")])
        bm = N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.4
        L.new(vo.outputs["Distance"], bm.inputs["Height"]); L.new(bm.outputs[0], b.inputs["Normal"])
    elif kind == "mars":
        nz.inputs["Scale"].default_value = 1.6 / r * 3
        c = ramp(N, L, nz.outputs["Fac"], [(0.3, "#4a2214"), (0.5, "#b0542a"), (0.7, "#e8a070")])
    elif kind == "jupiter":
        c = bands([(0.0, "#8a5a3a"), (0.3, "#e8d0a8"), (0.5, "#c08050"), (0.7, "#f0e0c0"), (1.0, "#a06a40")], 1.6, 6)
    elif kind == "saturn":
        c = bands([(0.0, "#c8a870"), (0.5, "#ecdcb0"), (1.0, "#b89860")], 1.3, 0.8)
    elif kind == "neptune":
        c = bands([(0.0, "#1a3a9a"), (0.5, "#3a6ae0"), (1.0, "#6a9af0")], 1.0, 2.0)
    elif kind == "ice":
        nz.inputs["Scale"].default_value = 2.0 / r * 3
        c = ramp(N, L, nz.outputs["Fac"], [(0.35, "#8a5a50"), (0.5, "#e0d6d0"), (0.65, "#f8f4f0")])
    elif kind == "colony":
        nz.inputs["Scale"].default_value = 1.0 / r * 3
        c = ramp(N, L, nz.outputs["Fac"], [(0.0, "#0a3a4a"), (0.5, "#1a7a8a"), (0.53, "#3a9a5a"), (0.62, "#9ab84a"), (0.72, "#d8c890")])
    L.new(c.outputs[0], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=128, ring_count=64)
    o = bpy.context.active_object
    o.rotation_euler = rot
    o.data.materials.append(m)
    o.data.shade_smooth()
    if kind in ("earth", "colony"):
        cm = bpy.data.materials.new("cl"); CN, CL = nodes(cm)
        try: cm.surface_render_method = "BLENDED"
        except AttributeError: pass
        cb = CN["Principled BSDF"]; cb.inputs["Base Color"].default_value = (1, 1, 1, 1); cb.inputs["Roughness"].default_value = 1
        cn = CN.new("ShaderNodeTexNoise"); cn.inputs["Scale"].default_value, cn.inputs["Detail"].default_value = 2.4 / r * 3, 10
        ct = CN.new("ShaderNodeTexCoord"); CL.new(ct.outputs["Object"], cn.inputs["Vector"])
        ca = CN.new("ShaderNodeMapRange"); CL.new(cn.outputs["Fac"], ca.inputs[0]); ca.inputs[1].default_value, ca.inputs[2].default_value = 0.52, 0.68
        CL.new(ca.outputs[0], cb.inputs["Alpha"])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.01, location=loc, segments=128, ring_count=64)
        cl = bpy.context.active_object; cl.rotation_euler = rot; cl.data.materials.append(cm); cl.data.shade_smooth()
    if atmo:
        am = bpy.data.materials.new("air"); AN, AL = nodes(am)
        try: am.surface_render_method = "BLENDED"
        except AttributeError: pass
        AN.remove(AN["Principled BSDF"])
        lw = AN.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.1
        pw = AN.new("ShaderNodeMath"); pw.operation = "POWER"; AL.new(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = 4
        em, tr, ms = AN.new("ShaderNodeEmission"), AN.new("ShaderNodeBsdfTransparent"), AN.new("ShaderNodeMixShader")
        em.inputs[0].default_value = (*lin(atmo), 1); em.inputs[1].default_value = 4
        AL.new(pw.outputs[0], ms.inputs[0]); AL.new(tr.outputs[0], ms.inputs[1]); AL.new(em.outputs[0], ms.inputs[2])
        AL.new(ms.outputs[0], AN["Material Output"].inputs[0])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.035, location=loc, segments=128, ring_count=64)
        at = bpy.context.active_object; at.data.materials.append(am); at.data.shade_smooth()
    return o


def ring(r0, r1, loc, rot, col="#d8c8a0"):
    """Saturn's rings: a flattened torus with banded, self-lit colour and gaps that let the stars through."""
    m = bpy.data.materials.new("ring"); N, L = nodes(m)
    try: m.surface_render_method = "BLENDED"
    except AttributeError: pass
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    vl = N.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"; L.new(tc.outputs["Object"], vl.inputs[0])
    fr = N.new("ShaderNodeMapRange"); L.new(vl.outputs["Value"], fr.inputs[0])
    fr.inputs[1].default_value, fr.inputs[2].default_value = r0, r1
    c = ramp(N, L, fr.outputs[0], [(0.0, "#6a5a40"), (0.2, col), (0.45, "#f0e4c4"), (0.55, "#3a3020"), (0.62, "#e0d0a8"), (0.9, "#a89070"), (1.0, "#403020")])
    a_ = ramp(N, L, fr.outputs[0], [(0.0, "#202020"), (0.2, "#d0d0d0"), (0.5, "#f0f0f0"), (0.55, "#101010"), (0.6, "#c0c0c0"), (0.95, "#808080"), (1.0, "#000000")])
    em, tr, ms = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
    L.new(c.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.4
    L.new(a_.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], N["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_torus_add(major_radius=(r0 + r1) / 2, minor_radius=(r1 - r0) / 2, major_segments=256, minor_segments=8, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = (1, 1, 0.01)
    o.data.materials.append(m)
    return o


def sun(loc, r, col, e=30):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    o = bpy.context.active_object
    m = bpy.data.materials.new("sun"); N, L = nodes(m)
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Emission Color"].default_value = (*lin(col), 1); b.inputs["Emission Strength"].default_value = e
    o.data.materials.append(m)
    return o


def key(direction, e=6, col=(1, 0.96, 0.9)):
    ld = bpy.data.lights.new("sun", "SUN"); ld.energy, ld.color = e, col
    lo = bpy.data.objects.new("sun", ld); bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = (-Vector(direction)).to_track_quat("-Z", "Y").to_euler()


def rocks(n, seed, box_, size, col="#6a625a"):
    rnd = random.Random(seed)
    m = bpy.data.materials.new("rk"); N, L = nodes(m)
    N["Principled BSDF"].inputs["Base Color"].default_value = (*lin(col), 1)
    N["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    for _ in range(n):
        p = [rnd.uniform(*box_[i]) for i in range(3)]
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size * rnd.uniform(0.3, 1.0), location=p)
        o = bpy.context.active_object
        o.scale = (1, rnd.uniform(0.6, 1), rnd.uniform(0.5, 0.9)); o.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), 0)
        d = o.modifiers.new("d", "DISPLACE"); t = bpy.data.textures.new("t", "CLOUDS"); t.noise_scale = 0.5; d.texture = t; d.strength = size * 0.3
        o.data.materials.append(m)


# camera looks +y from the origin; the window area is the middle ~66% of the frame height
STOPS = {
    "earth":   lambda: (sky("#0a1a3a", "#1a2a5a"), planet(60, (-10, 140, -72), "earth", atmo="#6ab0ff"), planet(4, (22, 160, 40), "moon"), key((-1, -0.6, 0.6))),
    "moon":    lambda: (sky("#0a1020", "#1a2030"), planet(34, (14, 110, -30), "moon"), planet(7, (-24, 190, 48), "earth", atmo="#6ab0ff"), key((-1, -0.4, 0.4), 7)),
    "mars":    lambda: (sky("#2a0e0a", "#401a10"), planet(46, (-16, 130, 20), "mars", atmo="#ffa070"), planet(2.5, (26, 120, -40), "moon"), key((1, -0.5, 0.3), 6)),
    "belt":    lambda: (sky("#1a1008", "#2a1a10"), sun((-60, 400, 70), 6, "#fff4d8", 40), rocks(70, 3, ((-60, 60), (60, 220), (-90, 90)), 5, "#7a6a5a"), key((-1, -0.3, 0.4), 6)),
    "jupiter": lambda: (sky("#1a1008", "#3a2010"), planet(70, (18, 170, -10), "jupiter", rot=(0.15, 0, 0)), planet(3, (-28, 120, 46), "moon"), key((-1, -0.4, 0.3), 6)),
    "saturn":  lambda: (sky("#1a140a", "#2a2010"), planet(38, (0, 170, 6), "saturn", rot=(math.radians(16), math.radians(-14), 0)), ring(46, 84, (0, 170, 6), (math.radians(16), math.radians(-14), 0)), key((-1, -0.5, 0.5), 6)),
    "neptune": lambda: (sky("#06102a", "#0a1a40"), planet(44, (-14, 150, 30), "neptune", atmo="#7ab0ff"), key((1, -0.4, 0.3), 5)),
    "kuiper":  lambda: (sky("#080a14", "#141828"), planet(14, (10, 110, 26), "ice"), planet(6, (-16, 130, -30), "ice", rot=(1, 2, 0)), sun((-40, 600, 100), 2, "#fff8e8", 60), rocks(40, 9, ((-60, 60), (50, 200), (-90, 90)), 3, "#c8bcb0"), key((-1, -0.2, 0.3), 4)),
    "blackhole": lambda: (sky("#140818", "#2a0c20", 0.8), blackhole((0, 160, 10), 26), key((0, -1, 0.2), 2)),
    "colony":  lambda: (sky("#0a1a1a", "#102a30"), sun((40, 500, 140), 16, "#ff8a50", 25), planet(58, (-12, 140, -48), "colony", atmo="#8af0d8"), planet(5, (26, 170, 30), "moon"), key((0.8, -0.6, 0.6), 5, (1, 0.8, 0.65))),
}


def blackhole(loc, r):
    """An event horizon with a hot accretion disc and the lensed arc over the top."""
    m = bpy.data.materials.new("hz"); N, L = nodes(m)
    N["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)
    N["Principled BSDF"].inputs["Roughness"].default_value = 1
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=64, ring_count=32)
    bpy.context.active_object.data.materials.append(m)
    for rot, r0, r1 in (((math.radians(68), 0, math.radians(-8)), r * 1.3, r * 3.4), ((0, 0, 0), r * 1.05, r * 1.6)):
        dm = bpy.data.materials.new("disc"); N, L = nodes(dm)
        try: dm.surface_render_method = "BLENDED"
        except AttributeError: pass
        N.remove(N["Principled BSDF"])
        tc = N.new("ShaderNodeTexCoord")
        vl = N.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"; L.new(tc.outputs["Object"], vl.inputs[0])
        fr = N.new("ShaderNodeMapRange"); L.new(vl.outputs["Value"], fr.inputs[0])
        fr.inputs[1].default_value, fr.inputs[2].default_value = r0, r1
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6 / r; nz.inputs["Detail"].default_value = 8
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        c = ramp(N, L, fr.outputs[0], [(0.0, "#fff4e0"), (0.15, "#ffb060"), (0.5, "#c8401a"), (1.0, "#000000")])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; L.new(nz.outputs["Fac"], mx.inputs[0]); mx.inputs[1].default_value = 2.0
        em = N.new("ShaderNodeEmission"); L.new(c.outputs[0], em.inputs[0]); L.new(mx.outputs[0], em.inputs[1])
        inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(fr.outputs[0], inv.inputs[1])
        tr, ms = N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
        L.new(inv.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], N["Material Output"].inputs[0])
        bpy.ops.mesh.primitive_circle_add(vertices=128, radius=r1, fill_type="NGON", location=loc, rotation=(math.radians(90), 0, 0) if rot == (0, 0, 0) else rot)
        bpy.context.active_object.data.materials.append(dm)


for k, fn in STOPS.items():
    if ONLY and k not in ONLY:
        continue
    reset()
    fn()
    cam = camera(24)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.rotation_euler = (math.pi / 2, 0, 0)
    eevee((W, H), samples=48, transparent=False)
    bpy.context.scene.render.image_settings.color_mode = "RGB"
    bpy.context.scene.render.image_settings.quality = 82
    bpy.context.scene.render.filepath = os.path.join(OUT, "route-%s.webp" % k)
    bpy.ops.render.render(write_still=True)
    print("ROUTE", k)
