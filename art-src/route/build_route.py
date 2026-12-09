"""Rift Breaker: what the bridge window shows on the way from Earth to the colony. Ten stops, two shapes of screen.

  Blender -b -P art-src/route/build_route.py -- <out_dir> [ids] [phone|wide] [preview]

Writes, per stop:
  route-<id>.webp         1080x2340  phones and other tall screens
  route-<id>-c.webp        540x1170  the half-size cut that sits dimmed behind the field
  route-<id>-wide.webp    1920x1080  landscape screens (cover-fitting the tall one there shows only its middle)

Framing (round 5): the planet sits low, its lit limb crossing the window a little above the middle, and the top third is
dark space with a faint nebula in a colour that contrasts with the world. Positions are in screen fractions (see STOPS).
"""
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
SHAPES = [s for s in a[1:] if s in ("phone", "wide")] or ["phone", "wide"]
PREV = "preview" in a[1:]
ONLY = set(s for s in a[1:] if s not in ("phone", "wide", "preview"))
os.makedirs(OUT, exist_ok=True)
SIZES = {"phone": (1080, 2340), "wide": (1920, 1080)}
LENS = 70                         # long lens: round planets, no stretching towards the corners
W = H = 0
SHAPE = "phone"
DEPTH = 150.0


def at(x, y, depth=DEPTH):
    """Screen fraction (0..1 from the top left) to a point at a depth."""
    f = LENS / 36 * H
    return Vector(((x - .5) * W / f * depth, depth, (.5 - y) * H / f * depth))


def size(px_frac, depth=DEPTH):
    """A radius given as a fraction of the screen's short side."""
    return px_frac * min(W, H) / (LENS / 36 * H) * depth


class G:
    """Small node-graph helper: every call returns an output socket."""
    def __init__(s, tree):
        s.N, s.L = tree.nodes, tree.links

    def _in(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(s, op, a_, b_=None, c_=None, clamp=False):
        n = s.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        s._in(n.inputs[0], a_); s._in(n.inputs[1], b_)
        if c_ is not None: s._in(n.inputs[2], c_)
        return n.outputs[0]

    def vec(s, op, a_, b_=None, scale=None, out=0):
        n = s.N.new("ShaderNodeVectorMath"); n.operation = op
        s._in(n.inputs[0], a_)
        if b_ is not None: s._in(n.inputs[1], b_)
        if scale is not None: s._in(n.inputs["Scale"], scale)
        return n.outputs[out]

    def dot(s, a_, b_): return s.vec("DOT_PRODUCT", a_, b_, out=1)
    def length(s, a_): return s.vec("LENGTH", a_, out=1)

    def noise(s, v, scale, detail=6, rough=.55, dist=0.0, color=False):
        n = s.N.new("ShaderNodeTexNoise"); s._in(n.inputs["Vector"], v)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, dist
        return n.outputs["Color" if color else 0]

    def voronoi(s, v, scale, feature="F1", out="Distance", rnd=1.0):
        n = s.N.new("ShaderNodeTexVoronoi"); n.feature = feature; s._in(n.inputs["Vector"], v)
        n.inputs["Scale"].default_value = scale; n.inputs["Randomness"].default_value = rnd
        return n.outputs[out]

    def rng(s, v, a0, a1, b0=0.0, b1=1.0, smooth=False):
        n = s.N.new("ShaderNodeMapRange"); s._in(n.inputs[0], v)
        if smooth: n.interpolation_type = "SMOOTHSTEP"
        for i, x in enumerate((a0, a1, b0, b1)): n.inputs[i + 1].default_value = x
        return n.outputs[0]

    def ramp(s, v, stops, mode="LINEAR"):
        r = s.N.new("ShaderNodeValToRGB"); s._in(r.inputs[0], v); r.color_ramp.interpolation = mode
        el = r.color_ramp.elements
        while len(el) < len(stops): el.new(0.5)
        for e, (p, c) in zip(el, stops): e.position, e.color = p, (*lin(c), 1)
        return r.outputs[0]

    def mix(s, f, a_, b_, mode="MIX"):
        n = s.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        s._in(n.inputs[0], f)
        for i, v in ((6, a_), (7, b_)):
            s._in(n.inputs[i], (*lin(v), 1) if isinstance(v, str) else v)
        return n.outputs[2]

    def bump(s, h, strength, dist=1.0, normal=None):
        n = s.N.new("ShaderNodeBump"); s._in(n.inputs["Height"], h)
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, dist
        if normal is not None: s.L.new(normal, n.inputs["Normal"])
        return n.outputs[0]


def sky(base, neb, neb2, seed=0.0):
    """Near-black space, stars in three sizes, and a faint two-colour nebula that lives in the top third."""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    g = G(w.node_tree); N = g.N
    d = N.new("ShaderNodeTexCoord").outputs["Generated"]          # the view direction
    stars = None
    for sc, th, br in ((900, .07, 1.2), (330, .045, 4.0), (110, .022, 14.0)):
        s_ = g.rng(g.voronoi(d, sc), th, 0.0, 0.0, br)
        # thin the field out with a slow noise, so stars cluster instead of tiling evenly
        s_ = g.math("MULTIPLY", s_, g.rng(g.noise(d, sc * .04, 2), .42, .62))
        stars = s_ if stars is None else g.math("ADD", stars, s_)
    tint = g.mix(g.noise(d, 60, 0), "#ffe6c8", "#c8dcff")
    z = g.N.new("ShaderNodeSeparateXYZ"); g.L.new(d, z.inputs[0])
    half = H / 2 / (LENS / 36 * H)                                # tan of the half height
    up = g.math("DIVIDE", z.outputs[2], g.math("MULTIPLY", z.outputs[1], half))   # -1 bottom .. 1 top of the frame
    off = g.vec("ADD", d, (seed, seed * .7, 0))
    warp = g.vec("ADD", off, g.vec("SCALE", g.noise(off, 5, 3, color=True), scale=.12))
    n1, n2 = g.noise(warp, 7, 9, .6), g.noise(warp, 11, 9, .62, .4)
    mask = g.rng(up, -.15, .75, 0, 1, True)
    c1 = g.math("MULTIPLY", g.rng(n1, .44, .68, 0, 1, True), mask)
    c2 = g.math("MULTIPLY", g.rng(n2, .52, .74, 0, 1, True), mask)
    dust = g.rng(g.noise(warp, 16, 8, .65), .4, .62, .35, 1)      # dark lanes through it
    col = g.mix(g.math("MULTIPLY", c1, dust), base, neb)
    col = g.mix(g.math("MULTIPLY", c2, dust), col, neb2)
    col = g.mix(1.0, col, g.vec("SCALE", tint, scale=stars), "ADD")
    g.L.new(col, N["Background"].inputs[0])


SUN = Vector((-.75, -.45, .5)).normalized()                       # towards the light


def key(direction, e=4.5, col=(1, .96, .9)):
    ld = bpy.data.lights.new("k", "SUN"); ld.energy, ld.color, ld.angle = e, col, .01
    o = bpy.data.objects.new("k", ld); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat("Z", "Y").to_euler()


def sphere(r, loc, m, rot=(0, 0, 0), seg=192):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object; o.rotation_euler = rot; o.data.materials.append(m); o.data.shade_smooth()
    return o


def new_mat(name, blended=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    if blended: m.surface_render_method = "BLENDED"
    return m, G(m.node_tree)


def air(r, loc, col, strength=1.6, k=1.03):
    """A thin atmosphere on one shell. b is how far the view ray passes from the planet's centre (1 = the limb), exact for a
    sphere: a tight brightening just inside the limb and a fast fall-off outside it, only where the sun reaches."""
    m, g = new_mat("air", True)
    g.N.remove(g.N["Principled BSDF"])
    geo = g.N.new("ShaderNodeNewGeometry")
    c = g.math("ABSOLUTE", g.dot(geo.outputs["Normal"], geo.outputs["Incoming"]))
    b = g.math("MULTIPLY", g.math("SQRT", g.math("SUBTRACT", 1, g.math("MULTIPLY", c, c))), k)
    inner = g.math("POWER", g.rng(b, .90, 1.0), 3.0)
    h = g.rng(b, 1.0, k)
    outer = g.math("MULTIPLY", g.math("POWER", 2.718, g.math("MULTIPLY", h, -3.5)), g.math("SUBTRACT", 1, h))
    prof = g.mix(g.math("GREATER_THAN", b, 1.0), g.math("MULTIPLY", inner, .75), outer)
    lit = g.rng(g.dot(geo.outputs["Normal"], tuple(SUN)), -.25, .55, 0, 1, True)
    f = g.math("MULTIPLY", prof, lit, clamp=True)
    em = g.N.new("ShaderNodeEmission"); em.inputs[1].default_value = strength
    g.L.new(g.mix(g.math("POWER", f, 2.0), col, "#ffffff"), em.inputs[0])
    tr, ms = g.N.new("ShaderNodeBsdfTransparent"), g.N.new("ShaderNodeMixShader")
    g.L.new(f, ms.inputs[0]); g.L.new(tr.outputs[0], ms.inputs[1]); g.L.new(em.outputs[0], ms.inputs[2])
    g.L.new(ms.outputs[0], g.N["Material Output"].inputs[0])
    m.use_backface_culling = True
    o = sphere(r * k, loc, m); o.visible_shadow = False


def craters(g, p, scales):
    """Crater height: bowls with raised rims at several sizes."""
    tot = None
    for sc, amp in scales:
        d = g.voronoi(p, sc)
        bowl = g.rng(d, 0.0, .34, -1.0, 0.0, True)
        rim = g.math("MULTIPLY", g.rng(d, .26, .36, 0, 1, True), g.rng(d, .36, .52, 1, 0, True))
        hgt = g.math("MULTIPLY", g.math("ADD", bowl, g.math("MULTIPLY", rim, .55)), amp)
        # only some cells hold a crater
        keep = g.rng(g.noise(p, sc * .45, 1), .42, .55)
        hgt = g.math("MULTIPLY", hgt, keep)
        tot = hgt if tot is None else g.math("ADD", tot, hgt)
    return tot


def planet(x, y, r, kind, rot=(0.3, 0.2, 0.5), atmo=None, depth=DEPTH, strength=1.6):
    """x, y: the centre in screen fractions; r: fraction of the short side."""
    loc, R = at(x, y, depth), size(r, depth)
    m, g = new_mat(kind)
    b = g.N["Principled BSDF"]
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .05
    p = g.vec("SCALE", g.N.new("ShaderNodeTexCoord").outputs["Object"], scale=1 / R)
    norm = None
    if kind in ("earth", "colony"):
        land = g.math("ADD", g.math("MULTIPLY", g.noise(p, 1.7, 12, .58, .3), .8), g.math("MULTIPLY", g.noise(p, 5, 8, .6), .2))
        if kind == "earth":
            c = g.ramp(land, [(0, "#04122e"), (.47, "#0c3470"), (.505, "#2a78a8"), (.515, "#4a6a3a"), (.57, "#6a7a44"), (.63, "#a08858"), (.72, "#d8c8a8")])
        else:
            c = g.ramp(land, [(0, "#062830"), (.46, "#0e5862"), (.50, "#2aa098"), (.51, "#7a4a5a"), (.58, "#a86a58"), (.66, "#d8a078"), (.74, "#f0d8b8")])
        water = g.rng(land, .505, .515)
        g.L.new(g.rng(water, 0, 1, .32, .95), b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = .4
        cloudp = g.vec("ADD", g.vec("MULTIPLY", p, (1, 1, 1.9)), g.vec("SCALE", g.noise(p, 2.2, 3, color=True), scale=.55))
        cl = g.math("ADD", g.math("MULTIPLY", g.noise(cloudp, 2.4, 12, .6), .72), g.math("MULTIPLY", g.noise(cloudp, 9, 8, .65), .28))
        cov = g.rng(cl, .5, .66, 0, .96, True)
        c = g.mix(cov, c, "#f4f8ff")
        norm = g.bump(g.math("ADD", g.math("MULTIPLY", land, water), g.math("MULTIPLY", cov, .5)), .25, R * .02)
    elif kind == "moon":
        mar = g.noise(p, 1.5, 8, .55, .4)
        c = g.mix(g.rng(mar, .42, .6, 0, 1, True), "#4a4a50", "#a8a6a2")
        c = g.mix(g.rng(g.noise(p, 14, 8, .7), .3, .75), c, "#c8c6c0", "SOFT_LIGHT")
        ht = g.math("ADD", craters(g, p, ((3.2, 1.0), (7, .55), (16, .28), (36, .14))), g.math("MULTIPLY", g.noise(p, 22, 10, .7), .25))
        norm = g.bump(ht, .9, R * .035)
    elif kind == "mars":
        n_ = g.noise(g.vec("ADD", p, g.vec("SCALE", g.noise(p, 2, 4, color=True), scale=.35)), 2.0, 12, .62)
        c = g.ramp(n_, [(.3, "#3a1a12"), (.45, "#8a3c1e"), (.56, "#c8683a"), (.7, "#eab084")])
        z = g.N.new("ShaderNodeSeparateXYZ"); g.L.new(p, z.inputs[0])
        cap = g.rng(g.math("ADD", z.outputs[2], g.math("MULTIPLY", g.noise(p, 6, 6), .12)), .965, 1.0, 0, 1, True)
        c = g.mix(cap, c, "#fff4ec")
        norm = g.bump(g.math("ADD", craters(g, p, ((5, .5), (13, .3))), g.noise(p, 7, 12, .65)), .55, R * .03)
    elif kind == "ice":
        n_ = g.noise(p, 2.1, 10, .6, .8)
        c = g.ramp(n_, [(.34, "#6a3a34"), (.46, "#c8a898"), (.54, "#e8dcd4"), (.7, "#ffffff")])
        norm = g.bump(g.math("ADD", craters(g, p, ((5, .5), (12, .3))), g.noise(p, 12, 10, .65)), .6, R * .03)
    else:
        # the storm is placed by where it should show on the disc, then turned into the planet's own frame
        from mathutils import Euler
        c = gas(g, p, kind, Euler(rot).to_matrix().inverted() @ Vector(C((-.34, -.80, .50), (-.30, -.62, .72))).normalized())
    g.L.new(c, b.inputs["Base Color"])
    if norm is not None: g.L.new(norm, b.inputs["Normal"])
    o = sphere(R, loc, m, rot)
    if atmo: air(R, loc, atmo, strength)
    return o


def gas(g, p, kind, storm=None):
    """Latitude belts stirred by turbulence that shears along them, with festoons at the belt edges and a storm."""
    z = g.N.new("ShaderNodeSeparateXYZ"); g.L.new(p, z.inputs[0])
    sh = g.vec("MULTIPLY", p, (1, 1, 5.0))                        # stretched along the latitudes
    w1 = g.math("SUBTRACT", g.noise(sh, 1.6, 8, .55, 1.2), .5)
    w2 = g.math("SUBTRACT", g.noise(sh, 6.5, 8, .6, 1.6), .5)
    amp = {"jupiter": (.10, .06), "saturn": (.025, .015), "neptune": (.10, .03)}[kind]
    lat = g.math("ADD", z.outputs[2], g.math("ADD", g.math("MULTIPLY", w1, amp[0]), g.math("MULTIPLY", w2, amp[1])))
    pal = {"jupiter": [(0, "#6a5a58"), (.14, "#b09880"), (.2, "#7a4a34"), (.26, "#d8b890"), (.33, "#f2e4cc"), (.38, "#a0522e"), (.45, "#c87a48"),
                       (.485, "#f6ead4"), (.55, "#fff4e0"), (.585, "#b05a30"), (.64, "#8a4028"), (.68, "#eccfa4"), (.74, "#b8805a"), (.8, "#dcc8ac"), (.88, "#8a7468"), (1, "#5a5460")],
           "saturn": [(0, "#8a7458"), (.2, "#c8a874"), (.34, "#e8d09c"), (.44, "#c8a468"), (.5, "#f4e6c0"), (.58, "#dcc088"), (.68, "#eedcac"), (.8, "#b89a68"), (.92, "#8a8070"), (1, "#6a6a6c")],
           "neptune": [(0, "#10246a"), (.25, "#1c44ac"), (.4, "#2a62d4"), (.5, "#3a7ce8"), (.6, "#2856c8"), (.72, "#4a90f0"), (.85, "#1e44a8"), (1, "#142c78")]}[kind]
    c = g.ramp(g.rng(lat, -1, 1), pal, "B_SPLINE" if kind != "jupiter" else "LINEAR")
    fine = g.noise(g.vec("MULTIPLY", p, (1, 1, 14)), 3.2, 8, .6, .8)
    c = g.mix(.45 if kind == "jupiter" else .2, c, g.ramp(fine, [(.3, "#3a2a20"), (.7, "#ffffff")]), "SOFT_LIGHT")
    if kind in ("jupiter", "neptune"):
        cen = storm; STORM_R = C(.25, .17)
        q = g.vec("MULTIPLY", g.vec("SUBTRACT", p, tuple(cen)), (1 / STORM_R, 1 / STORM_R, 1 / (STORM_R * .46)))
        d = g.math("ADD", g.length(q), g.math("MULTIPLY", w2, .35))
        if kind == "jupiter":
            spot = g.ramp(d, [(0, "#a83418"), (.45, "#d4562c"), (.74, "#e08a5c"), (.88, "#f4d4b4"), (1, "#ecd0ac")])
            c = g.mix(g.rng(d, 1.0, .86, 0, 1, True), c, spot)
        else:
            c = g.mix(g.rng(d, 1.0, .5, 0, .8, True), c, "#0c1c58")
        wisps = g.rng(g.noise(g.vec("MULTIPLY", p, (1, 1, 9)), 2.4, 8, .6, 1.0), .6, .74, 0, .55, True)
        if kind == "neptune": c = g.mix(wisps, c, "#e8f4ff")
    return c



def ring(r0, r1, loc, rot):
    """Saturn's rings: fine banding and real gaps, lit by the sun and shadowed by the planet."""
    m, g = new_mat("ring", True)
    b = g.N["Principled BSDF"]; b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0
    p = g.N.new("ShaderNodeTexCoord").outputs["Object"]
    u = g.rng(g.length(p), r0, r1)
    cmb = g.N.new("ShaderNodeCombineXYZ"); g.L.new(u, cmb.inputs[0])
    fine = g.noise(cmb.outputs[0], 42, 6, .7)
    dens = g.ramp(u, [(0, "#000000"), (.04, "#404040"), (.22, "#909090"), (.28, "#f0f0f0"), (.62, "#ffffff"), (.645, "#101010"), (.685, "#101010"), (.70, "#c8c8c8"), (.9, "#b0b0b0"), (.915, "#202020"), (.925, "#a0a0a0"), (.97, "#808080"), (1, "#000000")])
    al = g.math("MULTIPLY", dens, g.rng(fine, .25, .7, .45, 1.0), clamp=True)
    c = g.mix(g.rng(fine, .3, .7), "#a88c64", "#f6e8c8")
    g.L.new(c, b.inputs["Base Color"]); g.L.new(al, b.inputs["Alpha"])
    g.L.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .10
    bpy.ops.mesh.primitive_circle_add(vertices=256, radius=r1 * 1.01, fill_type="NGON", location=loc, rotation=rot)
    bpy.context.active_object.data.materials.append(m)


def sun(x, y, r, col, e=30, depth=400):
    m, g = new_mat("sun", True); g.N.remove(g.N["Principled BSDF"])
    p = g.N.new("ShaderNodeTexCoord").outputs["Object"]
    R = size(r, depth)
    d = g.math("DIVIDE", g.length(p), R)
    core = g.rng(d, 1.0, .85, 0, 1, True)
    gl = g.math("MULTIPLY", g.math("DIVIDE", .22, g.math("ADD", g.math("MULTIPLY", d, d), .2)), g.rng(d, 9, 2, 0, 1, True))
    f = g.math("ADD", core, gl, clamp=True)
    em = g.N.new("ShaderNodeEmission"); g.L.new(g.mix(core, col, "#ffffff"), em.inputs[0]); em.inputs[1].default_value = 1.4
    tr, ms = g.N.new("ShaderNodeBsdfTransparent"), g.N.new("ShaderNodeMixShader")
    g.L.new(f, ms.inputs[0]); g.L.new(tr.outputs[0], ms.inputs[1]); g.L.new(em.outputs[0], ms.inputs[2])
    g.L.new(ms.outputs[0], g.N["Material Output"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=R * 20, location=at(x, y, depth), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.visible_shadow = False
    bpy.context.active_object.data.materials.append(m)


def rocks(n, seed, smin, smax, col, ymin=.3):
    """A drift of lumpy asteroids: small and far near the top, larger towards the bottom, so the top stays open."""
    rnd = random.Random(seed)
    m, g = new_mat("rock"); b = g.N["Principled BSDF"]; b.inputs["Roughness"].default_value = .95
    p = g.N.new("ShaderNodeTexCoord").outputs["Object"]
    g.L.new(g.mix(g.rng(g.noise(p, 1.6, 8), .35, .65), "#2a2420", col), b.inputs["Base Color"])
    g.L.new(g.bump(g.math("ADD", craters(g, p, ((1.6, .7), (3.6, .35))), g.noise(p, 4, 10, .65)), .8, .12), b.inputs["Normal"])
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
        o = bpy.context.active_object
        lob = [(Vector([rnd.uniform(-1, 1) for _ in range(3)]).normalized(), rnd.uniform(-.35, .45)) for _ in range(9)]
        for v in o.data.vertices:
            d = v.co.normalized(); v.co = d * (1 + sum(w * max(0, d.dot(l)) ** 3 for l, w in lob))
        y = ymin + (1.02 - ymin) * rnd.random() ** .75
        t = (y - ymin) / (1 - ymin)
        s = size(smin + (smax - smin) * t * rnd.random() ** 2.5 + smin * rnd.random())
        o.location = at(rnd.uniform(-.02, 1.02), y, DEPTH + rnd.uniform(-20, 60))
        o.scale = (s * rnd.uniform(.8, 1.3), s, s * rnd.uniform(.65, 1)); o.rotation_euler = [rnd.uniform(0, 6) for _ in range(3)]
        o.data.materials.append(m); o.data.shade_smooth()


def P(phone, wide):
    """x, limb y, radius per shape -> x, centre y, radius. The limb is where the top of the disc crosses the screen."""
    x, top, r = phone if SHAPE == "phone" else wide
    return x, top + r * min(W, H) / H, r


def C(phone, wide):
    return phone if SHAPE == "phone" else wide


def saturn():
    x, y, r = C((.47, .43, .235), (.61, .47, .225))
    tilt = (math.radians(17), math.radians(-16), 0)
    planet(x, y, r, "saturn", rot=tilt)
    R = size(r); ring(R * 1.28, R * 2.3, at(x, y), tilt)


STOPS = {
    "earth":   lambda: (sky("#02040c", "#3a1a58", "#14406a", 1), planet(*P((.42, .45, .78), (.58, .46, .95)), "earth", rot=(.5, .2, 2.1), atmo="#58a8ff", strength=2.2), planet(*C((.8, .27, .03), (.83, .3, .028)), "moon")),
    "moon":    lambda: (sky("#03040a", "#14304e", "#3c2046", 2), planet(*P((.62, .47, .62), (.6, .47, .8)), "moon"), planet(*C((.24, .29, .062), (.2, .33, .055)), "earth", atmo="#58a8ff")),
    "mars":    lambda: (sky("#04050c", "#0e3c4e", "#2c2058", 3), planet(*P((.38, .46, .62), (.58, .47, .78)), "mars", rot=(-.35, .25, .6), atmo="#ffb088", strength=1.3), planet(*C((.82, .3, .014), (.8, .32, .014)), "moon")),
    "belt":    lambda: (sky("#04050b", "#16305c", "#48243a", 4), sun(*C((.24, .22, .022), (.2, .27, .02)), "#ffe0a8"), rocks(*C((46,), (58,)), 3, .006, *C((.13,), (.1,)), "#8a7460", ymin=.36)),
    "jupiter": lambda: (sky("#03040c", "#1c2a68", "#4a1c54", 5), planet(*P((.56, .46, .66), (.6, .46, .82)), "jupiter", rot=(-.62, -.22, 0), atmo="#ffd8a8", strength=1.1), planet(*C((.2, .34, .022), (.2, .34, .02)), "ice")),
    "saturn":  lambda: (sky("#03040b", "#123a5c", "#3a1e58", 6), saturn(), planet(*C((.82, .25, .012), (.84, .26, .012)), "moon")),
    "neptune": lambda: (sky("#03040e", "#4a1c50", "#1c2a6a", 7), planet(*P((.44, .46, .6), (.6, .47, .76)), "neptune", rot=(-.5, .25, 0), atmo="#8ac4ff", strength=1.4), planet(*C((.8, .3, .02), (.22, .33, .02)), "ice")),
    "kuiper":  lambda: (sky("#03040a", "#1e2c58", "#4a2c34", 8), sun(*C((.74, .2, .008), (.8, .24, .008)), "#fff0d0"), planet(*C((.36, .5, .17), (.62, .55, .2)), "ice", rot=(.4, .3, .6)), planet(*C((.73, .43, .05), (.82, .42, .05)), "ice", rot=(1, 2, 0)), rocks(*C((22,), (26,)), 9, .004, *C((.06,), (.05,)), "#b8aca4", ymin=.42)),
    "blackhole": lambda: (sky("#030309", "#2a1a58", "#123c58", 9),),
    "colony":  lambda: (sky("#03040c", "#3c1a50", "#123a5c", 10), sun(*C((.76, .23, .035), (.8, .27, .032)), "#ff9a5a"), planet(*P((.42, .46, .7), (.56, .47, .88)), "colony", rot=(.3, .5, 1.2), atmo="#7af0d8", strength=1.8), planet(*C((.22, .33, .03), (.18, .34, .028)), "moon")),
}
LIGHT = {"mars": (.7, -.5, .5), "neptune": (.7, -.5, .5), "colony": (.62, -.45, .62), "kuiper": (.7, -.4, .45)}


def blackhole(img, w, h):
    """The dead star, ray-traced through Schwarzschild geometry: light bends round the hole, so the far side of the thin
    disc shows as an arch over it and a thin arc under it. Composited over the sky render."""
    cx_, cy_, rs_px = C((.5, .45, .046), (.58, .5, .046))          # centre and Schwarzschild radius (short side fractions)
    s = min(w, h); ss = 2 if not PREV else 1
    half = int(s * rs_px * 13.5)
    n = half * 2 * ss // 2
    xs = (np.arange(n) + .5) / n * 2 - 1
    X, Y = np.meshgrid(xs * 13.5, -xs * 13.5)                      # impact plane, in Schwarzschild radii
    inc, roll = math.radians(81), math.radians(-12)
    X, Y = X * math.cos(roll) - Y * math.sin(roll), X * math.sin(roll) + Y * math.cos(roll)
    D = 60.0
    cam = np.array([0, -D * math.sin(inc), D * math.cos(inc)])
    fw = -cam / np.linalg.norm(cam); rt = np.array([1.0, 0, 0]); upv = np.cross(rt, fw)
    pos = (cam[None, None] + X[..., None] * rt + Y[..., None] * upv).astype(np.float64)
    vel = np.broadcast_to(fw, pos.shape).copy()
    h2 = np.sum(np.cross(pos, vel) ** 2, -1)
    acc_col = np.zeros((n, n, 3)); trans = np.ones((n, n)); alive = np.ones((n, n), bool); hole = np.zeros((n, n), bool)
    rng_ = np.random.default_rng(4); table = rng_.random((64, 512))
    for k in range(3): table = (table + np.roll(table, 1, 1) + np.roll(table, 2, 1) + np.roll(table, 3, 1)) / 4
    table = (table - table.min()) / (table.max() - table.min())
    r_in, r_out = 2.6, 11.0
    hits = np.zeros((n, n), int)
    for step in range(900):
        r = np.linalg.norm(pos, axis=-1)
        dt = np.where(r > 16, (r - 14) * .5, np.clip(r * .045, .02, .4)) * alive
        ac = -1.5 * h2[..., None] * pos / (r ** 5)[..., None]
        v2 = vel + ac * dt[..., None]; p2 = pos + v2 * dt[..., None]
        cross = alive & (pos[..., 2] * p2[..., 2] < 0) & (hits < 2)     # the third image is thinner than a pixel
        hits += cross
        if cross.any():
            t = pos[cross][:, 2] / (pos[cross][:, 2] - p2[cross][:, 2])
            q = pos[cross] + (p2[cross] - pos[cross]) * t[:, None]
            rr = np.hypot(q[:, 0], q[:, 1]); phi = np.arctan2(q[:, 1], q[:, 0])
            u = (rr - r_in) / (r_out - r_in); ok = (u > 0) & (u < 1)
            ui = np.clip(u, 0, .999)
            swirl = ((phi / (2 * math.pi) + .9 / np.sqrt(rr)) % 1) * 512
            tex = table[(ui * 63).astype(int), swirl.astype(int) % 512] * .6 + table[(ui * 200).astype(int) % 64, (swirl * 3).astype(int) % 512] * .4
            beta = .62 / np.sqrt(rr)                                # orbital speed -> one side brighter
            dop = 1 / (1 + beta * np.cos(phi) * 1.35)
            inten = (1 - ui) ** 1.7 * np.clip(ui * 14, 0, 1) * (.45 + 1.1 * tex) * dop ** 3 * 1.15
            hot = np.clip(inten, 0, 2.2)
            colr = np.stack([np.clip(hot * 1.25, 0, 1.4), np.clip(hot ** 1.45 * .62, 0, 1.2), np.clip(hot ** 2.2 * .34, 0, 1.1)], -1) * ok[:, None]
            al = np.clip(inten * 1.5, 0, .95) * ok
            tr_ = trans[cross]; acc_col[cross] += colr * tr_[:, None]; trans[cross] = tr_ * (1 - al)
        vel, pos = v2, p2
        r2 = np.linalg.norm(pos, axis=-1)
        fell = alive & (r2 < 1.02); hole |= fell; alive &= ~fell
        alive &= ~((r2 > 40) & (step > 60) & (np.sum(pos * vel, -1) > 0))
        if not alive.any(): break
    trans = np.where(hole, 0, trans)
    # soft bloom around the disc
    def blur(im, k):
        ker = np.exp(-np.linspace(-2.2, 2.2, 2 * k + 1) ** 2); ker /= ker.sum()
        for ax in (0, 1): im = np.apply_along_axis(lambda v: np.convolve(v, ker, "same"), ax, im)
        return im
    k = max(2, n // 34)
    bloom = np.stack([blur(acc_col[..., c], k) for c in range(3)], -1) * np.array([.5, .38, .3])
    rim = np.clip((1 - np.hypot(*np.meshgrid(xs, xs))) * 6, 0, 1)[..., None]
    col = (acc_col + bloom * rim)
    x0, y0 = int(cx_ * w - n / 2), int(cy_ * h - n / 2)
    xa, xb, ya, yb = max(0, x0), min(w, x0 + n), max(0, y0), min(h, y0 + n)
    sl = (slice(ya - y0, yb - y0), slice(xa - x0, xb - x0))
    bg = img[ya:yb, xa:xb, :3]; bgl = bg ** 2.2
    out = bgl * trans[sl][..., None] + col[sl]
    out = np.clip(out, 0, 1)
    img[ya:yb, xa:xb, :3] = out ** (1 / 2.2)
    return img


def save_webp(arr, path, q):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("o", w, h, alpha=False); im.colorspace_settings.name = "sRGB"
    px = np.ones((h, w, 4), np.float32); px[..., :3] = arr[::-1, :, :3]
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = path; im.file_format = "WEBP"
    im.save(filepath=path, quality=q); bpy.data.images.remove(im)


for SHAPE in SHAPES:
    W, H = SIZES[SHAPE]
    for k, fn in STOPS.items():
        if ONLY and k not in ONLY: continue
        reset()
        SUN = Vector(LIGHT.get(k, (-.7, -.5, .5))).normalized()
        fn(); key(SUN)
        cam = camera(LENS)
        cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 36
        cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.clip_end = 5000
        for o in bpy.context.scene.objects:                       # small moons must not drop black dots on the planet
            if o.type == "MESH" and o.dimensions.x < size(.14): o.visible_shadow = False
        eevee((W // 2, H // 2) if PREV else (W, H), samples=16 if PREV else 64, transparent=False, fmt="PNG")
        sc = bpy.context.scene; sc.render.image_settings.color_mode = "RGB"
        tmp = os.path.join(OUT, "_tmp.png"); sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp); w, h = im.size
        px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
        arr = px.reshape(h, w, 4)[::-1].copy(); os.remove(tmp)
        if k == "blackhole": arr = blackhole(arr, w, h)
        name = "route-" + k + ("-wide" if SHAPE == "wide" else "")
        save_webp(arr, os.path.join(OUT, name + ".webp"), 82)
        if SHAPE == "phone" and not PREV:
            half = arr[: h // 2 * 2, : w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
            save_webp(half, os.path.join(OUT, name + "-c.webp"), 78)
        print("ROUTE", name, flush=True)
