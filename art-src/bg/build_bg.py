"""Rift Breaker v3 space backgrounds: five stages of the voyage, three parallax layers each.

Headless:
  Blender -b -P art-src/bg/build_bg.py -- <rocks_dir> <out_dir> <blend_dir> [stage ...]

stages: stream (Earth orbit, Perseids, debris), belt (main asteroid belt, Mars, Jupiter),
ice (Kuiper belt, Neptune), dark (Oort cloud / interstellar, Alpha Centauri ahead),
centauri (Alpha Centauri A+B, Proxima, Proxima b).
layers: far (opaque: sky, stars, nebula, bright stars), mid (transparent: planets, comets),
near (transparent: rocks, dust, meteors, debris).
Writes <stage>-<layer>.webp at 2880x1620 and <stage>-<layer>-phone.webp at 2048x2048, and
saves <blend_dir>/<stage>.blend (desktop layout). Everything is procedural, apart from two
CC0 Poly Haven rock meshes (moon_rock_01, boulder_01) used as rock shapes.

Frame units: the frame is 2 units tall (z from -1 to 1) and 2*A wide (A = aspect).
"""
import bpy, sys, os, math, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ROCKS, OUT, BLEND = argv[0], argv[1], argv[2]
STAGES = argv[3:] or ["stream", "belt", "ice", "dark", "centauri"]
# (suffix, width, height, layers). Phones (any portrait screen) get portrait layers: the game cover-fits the far
# layer, so 9:16 keeps the sky's set pieces on screen on phones and tablets alike, and tiles mid and near at the
# screen width, so a 1:2 tile shows a planet about once per screen instead of two or three times.
SIZES = [("", 2880, 1620, ("far", "mid", "near")), ("-phone", 1152, 2048, ("far",)), ("-phone", 1024, 2048, ("mid", "near"))]
SQUARE_MID = {"gate"}   # the game places the gate ring from a square phone mid layer
if os.environ.get("BG_PREVIEW"):  # quick look: quarter size, into the same names with -preview
    SIZES = [(sfx + "-preview", w // 4, h // 4, ls) for sfx, w, h, ls in SIZES]
WEBP_Q = 80


# ---------------------------------------------------------------- node helpers
class NB:
    """Tiny node-building helper around one material or world node tree."""

    def __init__(self, tree):
        self.t, self.N, self.L = tree, tree.nodes, tree.links

    def n(self, kind, **kw):
        node = self.N.new(kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def link(self, a, b):
        self.L.new(a, b)

    def _in(self, node, i, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.link(v, node.inputs[i])
        elif isinstance(v, (tuple, list)) and len(v) in (3, 4) and node.inputs[i].type == "RGBA":
            node.inputs[i].default_value = (*v[:3], 1)
        elif isinstance(v, (tuple, list)):
            node.inputs[i].default_value = v
        else:
            node.inputs[i].default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        m = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._in(m, 0, a)
        self._in(m, 1, b)
        return m.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0)):
        m = self.n("ShaderNodeVectorMath", operation=op)
        self._in(m, 0, a)
        self._in(m, 1, b)
        return m.outputs[1] if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else m.outputs[0]

    def maprange(self, v, a, b, c=0.0, d=1.0, interp="LINEAR"):
        m = self.n("ShaderNodeMapRange", interpolation_type=interp, clamp=True)
        self._in(m, 0, v)
        m.inputs[1].default_value, m.inputs[2].default_value = a, b
        m.inputs[3].default_value, m.inputs[4].default_value = c, d
        return m.outputs[0]

    def ramp(self, fac, stops):
        r = self.n("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        while len(els) > len(stops):
            els.remove(els[-1])
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        self._in(r, 0, fac)
        return r.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        m = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend, clamp_result=False)
        self._in(m, 0, fac)
        self._in(m, 6, a)
        self._in(m, 7, b)
        return m.outputs[2]

    def noise(self, vec, scale, detail=6.0, rough=0.55, dist=0.0, w=None):
        nz = self.n("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
        self._in(nz, "Vector", vec)
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = rough
        nz.inputs["Distortion"].default_value = dist
        if w is not None:
            nz.inputs["W"].default_value = w
        return nz

    def voronoi(self, vec, scale, rnd=1.0):
        v = self.n("ShaderNodeTexVoronoi", feature="F1")
        self._in(v, "Vector", vec)
        v.inputs["Scale"].default_value = scale
        v.inputs["Randomness"].default_value = rnd
        return v


def new_mat(name, blended=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    if blended:
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    nb = NB(m.node_tree)
    out = nb.n("ShaderNodeOutputMaterial")
    return m, nb, out


# ---------------------------------------------------------------- scene
def reset(w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            s.render.engine = eng
            break
        except TypeError:
            pass
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    try:
        s.eevee.taa_render_samples = 48
    except AttributeError:
        pass
    for vt in ("AgX", "Filmic"):
        try:
            s.view_settings.view_transform = vt
            break
        except TypeError:
            pass
    world = bpy.data.worlds.new("w")
    s.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.02, 0.025, 0.04, 1)
    bg.inputs[1].default_value = 0.25
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type = "ORTHO"
    A = w / h
    cam_d.ortho_scale = 2 * max(A, 1.0)
    cam_d.clip_start, cam_d.clip_end = 0.1, 100
    cam = bpy.data.objects.new("cam", cam_d)
    s.collection.objects.link(cam)
    cam.location = (0, -20, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    s.camera = cam
    cols = {}
    for layer in ("far", "mid", "near"):
        c = bpy.data.collections.new(layer)
        s.collection.children.link(c)
        cols[layer] = c
    return s, A, cols


def link(obj, col):
    col.objects.link(obj)
    return obj


def sun(col, direction, color, energy):
    d = bpy.data.lights.new("sun", "SUN")
    d.color, d.energy = color, energy
    d.angle = math.radians(0.6)
    o = bpy.data.objects.new("sun", d)
    link(o, col)
    o.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return o


def sphere(col, name, loc, r, mat, seg=128):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    o.name = name
    o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- far layer
def far_layer(col, A, cfg, seed):
    """One emissive plane that fills the frame: gradient, nebula, Milky Way, stars, bright stars."""
    m, nb, out = new_mat("sky")
    geo = nb.n("ShaderNodeNewGeometry")
    pos = nb.vmath("MULTIPLY", geo.outputs["Position"], (1.0, 0.0, 1.0))  # frame plane x/z
    sep = nb.n("ShaderNodeSeparateXYZ")
    nb.link(pos, sep.inputs[0])
    x, z = sep.outputs[0], sep.outputs[2]
    off = nb.vmath("ADD", pos, (seed * 13.1, seed * 7.7, seed * 3.3))

    # vertical gradient
    col_sky = nb.mix(nb.maprange(z, -1.0, 1.0), cfg["sky"][0], cfg["sky"][1])

    # Milky Way band: distance from a tilted line
    ang = math.radians(cfg.get("band_angle", 25))
    band_d = nb.math("ABSOLUTE", nb.math("ADD", nb.math("SUBTRACT", nb.math("MULTIPLY", x, math.sin(ang)),
                                                         nb.math("MULTIPLY", z, math.cos(ang))), cfg.get("band_off", 0.0)))
    band = nb.math("POWER", nb.maprange(band_d, 0.0, cfg.get("band_w", 0.55), 1.0, 0.0), 1.8)
    band_n = nb.noise(off, 3.0, 8, 0.62, 0.4).outputs[0]
    band_mask = nb.math("MULTIPLY", band, nb.math("POWER", nb.maprange(band_n, 0.4, 0.8, 0.05, 1.0), 2.0))
    col_sky = nb.mix(nb.math("MULTIPLY", band_mask, cfg.get("band_k", 0.0)), col_sky, cfg.get("band_col", (0.5, 0.45, 0.4)), "ADD")
    # dark dust lane inside the band
    lane = nb.maprange(nb.noise(off, 6.0, 8, 0.65, 0.8).outputs[0], 0.45, 0.62, 1.0, 0.0)
    col_sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", band, lane), cfg.get("band_k", 0.0) * 0.8),
                     col_sky, (0.0, 0.0, 0.0))

    # nebula: two noises, coloured and masked
    n1 = nb.noise(off, cfg.get("neb_scale", 1.3), 10, 0.62, 0.6).outputs[0]
    n2 = nb.noise(nb.vmath("ADD", off, (5.2, 1.3, 8.8)), cfg.get("neb_scale", 1.3) * 2.2, 10, 0.6, 0.3).outputs[0]
    neb_mask = nb.math("POWER", nb.maprange(n1, cfg.get("neb_lo", 0.5), 0.8, 0.0, 1.0), 1.6)
    neb_col = nb.mix(nb.maprange(n2, 0.35, 0.65), cfg["neb"][0], cfg["neb"][1])
    col_sky = nb.mix(nb.math("MULTIPLY", neb_mask, cfg.get("neb_k", 0.5)), col_sky, neb_col, "ADD")

    dens = 0.0   # extra star density from galaxies and star clouds
    for g in cfg.get("glows", []):
        col_sky, fall = glow_cloud(nb, pos, off, A, col_sky, g)
        dens = nb.math("ADD", dens, nb.math("MULTIPLY", fall, g[8] if len(g) > 8 else 0.0))
    if cfg.get("spiral"):
        col_sky, disc = spiral_galaxy(nb, pos, off, A, col_sky, cfg["spiral"])
        dens = nb.math("ADD", dens, nb.math("MULTIPLY", disc, 0.35))

    # stars: two Voronoi layers, plus extra density in the band
    for scale, keep, rad, gain in ((70.0, cfg.get("stars_small", 0.55), 0.09, 1.2),
                                   (22.0, cfg.get("stars_big", 0.85), 0.045, 4.0)):
        vo = nb.voronoi(nb.vmath("ADD", off, (scale * 0.37, 0, 0)), scale)
        d, c = vo.outputs["Distance"], vo.outputs["Color"]
        cs = nb.n("ShaderNodeSeparateColor")
        nb.link(c, cs.inputs[0])
        r_rand, g_rand, b_rand = cs.outputs[0], cs.outputs[1], cs.outputs[2]
        thresh = nb.math("SUBTRACT", keep, nb.math("MULTIPLY", band, 0.3 * min(1.0, cfg.get("band_k", 0.0) * 4)))
        thresh = nb.math("SUBTRACT", thresh, dens)
        on = nb.math("GREATER_THAN", g_rand, thresh)
        radius = nb.math("MULTIPLY", rad, nb.math("ADD", 0.5, r_rand))
        core = nb.math("POWER", nb.math("SUBTRACT", 1.0, nb.math("DIVIDE", d, radius), True), 2.0)
        bright = nb.math("MULTIPLY", nb.math("MULTIPLY", core, on), nb.math("MULTIPLY", gain, nb.math("POWER", b_rand, 2.0)))
        tint = nb.mix(r_rand, cfg.get("star_cool", (0.75, 0.85, 1.0)), cfg.get("star_warm", (1.0, 0.85, 0.65)))
        col_sky = nb.mix(bright, col_sky, tint, "ADD")

    # bright stars (sun, Alpha Centauri ...): core + halo + optional diffraction spikes
    for (sx, sz, r, scol, k, spikes) in cfg.get("bright", []):
        p = (sx * A, 0, sz)
        d = nb.vmath("DISTANCE", pos, p)
        core = nb.math("POWER", nb.maprange(d, 0.0, r * 0.45, 1.0, 0.0), 2.0)
        halo = nb.math("POWER", nb.math("DIVIDE", r * 1.2, nb.math("ADD", d, r * 1.2)), 2.4)
        val = nb.math("ADD", nb.math("MULTIPLY", core, k * 4), nb.math("MULTIPLY", halo, k * 0.9))
        if spikes:
            dx = nb.math("ABSOLUTE", nb.math("SUBTRACT", x, p[0]))
            dz = nb.math("ABSOLUTE", nb.math("SUBTRACT", z, p[2]))
            fall = nb.math("POWER", nb.math("DIVIDE", r * 3, nb.math("ADD", d, r * 3)), 4.0)
            sp = nb.math("ADD", nb.maprange(dx, 0, r * 0.06, 1, 0), nb.maprange(dz, 0, r * 0.06, 1, 0))
            val = nb.math("ADD", val, nb.math("MULTIPLY", nb.math("MULTIPLY", sp, fall), k * spikes))
        col_sky = nb.mix(val, col_sky, scol, "ADD")

    em = nb.n("ShaderNodeEmission")
    nb.link(col_sky, em.inputs[0])
    nb.link(em.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 10, 0), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    for c in o.users_collection:
        c.objects.unlink(o)
    col.objects.link(o)
    o.scale = (A * 1.02, 1.02, 1)
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def glow_cloud(nb, pos, off, A, col_sky, g):
    """Soft elliptical glow (star cloud, nebula, galactic core), broken up by noise.
    g = (u, v, rx, rz, color, k, noise_scale, contrast[, star_density])"""
    u, v, rx, rz, color, k, ns, contrast = g[:8]
    d = nb.vmath("MULTIPLY", nb.vmath("SUBTRACT", pos, (u * A, 0, v)), (1.0 / rx, 0.0, 1.0 / rz))
    fall = nb.math("POWER", nb.maprange(nb.vmath("LENGTH", d), 0.0, 1.0, 1.0, 0.0), 2.0)
    n = nb.noise(nb.vmath("ADD", off, (u * 7, v * 5, 0)), ns, 12, 0.66, 0.8).outputs[0]
    lo, hi = 0.5 - 0.22 * contrast - 0.01, 0.5 + 0.12 * contrast + 0.01
    m = nb.math("POWER", nb.maprange(n, lo, hi, 1.0 - contrast, 1.0), 1.0 + 2.0 * contrast)
    return nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", fall, m), k), col_sky, color, "ADD"), fall


def spiral_galaxy(nb, pos, off, A, col_sky, sp):
    """A tilted two-armed spiral seen at an angle: arms, dust lanes, pink HII knots, bright core."""
    d = nb.vmath("SUBTRACT", pos, (sp["u"] * A, 0, sp["v"]))
    sep = nb.n("ShaderNodeSeparateXYZ")
    nb.link(d, sep.inputs[0])
    ca, sa = math.cos(sp["angle"]), math.sin(sp["angle"])
    x1 = nb.math("ADD", nb.math("MULTIPLY", sep.outputs[0], ca), nb.math("MULTIPLY", sep.outputs[2], sa))
    z1 = nb.math("DIVIDE", nb.math("SUBTRACT", nb.math("MULTIPLY", sep.outputs[2], ca), nb.math("MULTIPLY", sep.outputs[0], sa)), sp["tilt"])
    r = nb.math("DIVIDE", nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", x1, x1), nb.math("MULTIPLY", z1, z1))), sp["R"])
    th = nb.math("ARCTAN2", z1, x1)
    warp = nb.math("MULTIPLY", nb.math("SUBTRACT", nb.noise(off, 4.0, 6, 0.6).outputs[0], 0.5), 1.2)
    phase = nb.math("ADD", nb.math("SUBTRACT", th, nb.math("MULTIPLY", nb.math("LOGARITHM", nb.math("ADD", r, 0.03), math.e), sp.get("wind", 2.6))), warp)
    arm = nb.math("POWER", nb.math("ADD", 0.5, nb.math("MULTIPLY", nb.math("COSINE", nb.math("MULTIPLY", phase, 2.0)), 0.5)), 3.0)
    lane = nb.math("POWER", nb.math("ADD", 0.5, nb.math("MULTIPLY", nb.math("COSINE", nb.math("ADD", nb.math("MULTIPLY", phase, 2.0), 1.1)), 0.5)), 8.0)
    disc = nb.math("POWER", nb.maprange(r, 0.0, 1.0, 1.0, 0.0), 1.6)
    core = nb.math("POWER", nb.math("DIVIDE", 0.07, nb.math("ADD", r, 0.07)), 2.2)
    clump = nb.maprange(nb.noise(off, 18.0, 8, 0.6).outputs[0], 0.35, 0.7, 0.4, 1.0)
    k = sp.get("k", 1.0)
    col_sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", disc, 0.35), k), col_sky, sp["disc_col"], "ADD")
    col_sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("MULTIPLY", arm, disc), clump), k), col_sky, sp["arm_col"], "ADD")
    inner = nb.maprange(r, 0.08, 0.8, 1.0, 0.0)
    col_sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", lane, inner), 0.75, True), col_sky, (0.0, 0.0, 0.0))
    hii = nb.voronoi(nb.vmath("ADD", off, (3.3, 0, 1.1)), 45.0)
    spot = nb.math("MULTIPLY", nb.math("LESS_THAN", hii.outputs["Distance"], 0.12),
                   nb.math("MULTIPLY", nb.math("GREATER_THAN", arm, 0.6), disc))
    col_sky = nb.mix(nb.math("MULTIPLY", spot, 1.2 * k), col_sky, (1.0, 0.35, 0.55), "ADD")
    col_sky = nb.mix(nb.math("MULTIPLY", core, 2.5 * k), col_sky, sp["core_col"], "ADD")
    return col_sky, disc


# ---------------------------------------------------------------- planets (mid layer)
def planet_mat(kind, seed=0):
    m, nb, out = new_mat("pl_" + kind)
    tc = nb.n("ShaderNodeTexCoord")
    unit = nb.vmath("NORMALIZE", tc.outputs["Object"])   # unit sphere, whatever the radius
    o = nb.vmath("ADD", unit, (seed, seed * 2, seed * 3))
    bsdf = nb.n("ShaderNodeBsdfPrincipled")
    nb.link(bsdf.outputs[0], out.inputs[0])
    rough = 0.85
    if kind == "earth":
        land = nb.noise(o, 1.6, 12, 0.6, 0.25).outputs[0]
        is_land = nb.maprange(land, 0.52, 0.535)
        land_col = nb.ramp(nb.noise(o, 5.0, 8, 0.6).outputs[0],
                           [(0.3, (0.08, 0.12, 0.04)), (0.55, (0.22, 0.2, 0.09)), (0.8, (0.45, 0.36, 0.22))])
        sep = nb.n("ShaderNodeSeparateXYZ")
        nb.link(unit, sep.inputs[0])
        ice = nb.maprange(nb.math("ABSOLUTE", sep.outputs[2]), 0.93, 0.96)
        surf = nb.mix(is_land, (0.008, 0.03, 0.09), land_col)
        surf = nb.mix(ice, surf, (0.85, 0.88, 0.92))
        cl = nb.noise(nb.vmath("MULTIPLY", o, (1, 1, 1.6)), 3.2, 12, 0.65, 0.7).outputs[0]
        cloud = nb.maprange(cl, 0.56, 0.72)
        col = nb.mix(cloud, surf, (0.95, 0.96, 1.0))
        nb.link(col, bsdf.inputs["Base Color"])
        r = nb.mix(is_land, (0.25, 0.25, 0.25), (0.9, 0.9, 0.9))
        nb.link(nb.mix(cloud, r, (1, 1, 1)), bsdf.inputs["Roughness"])
        return m
    if kind == "moon":
        n = nb.noise(o, 6, 10, 0.6).outputs[0]
        cr = nb.voronoi(o, 9).outputs["Distance"]
        col = nb.ramp(nb.math("ADD", n, nb.math("MULTIPLY", cr, 0.4)),
                      [(0.3, (0.08, 0.08, 0.075)), (0.7, (0.3, 0.29, 0.27))])
    elif kind == "mars":
        n = nb.noise(o, 3, 10, 0.62, 0.3).outputs[0]
        col = nb.ramp(n, [(0.35, (0.22, 0.07, 0.03)), (0.55, (0.62, 0.25, 0.1)), (0.75, (0.8, 0.45, 0.25))])
    elif kind == "jupiter":
        sep = nb.n("ShaderNodeSeparateXYZ")
        nb.link(nb.vmath("ADD", unit, nb.vmath("MULTIPLY", nb.noise(o, 5, 6, 0.6).outputs[0], (0.0, 0.0, 0.08))), sep.inputs[0])
        bands = nb.math("SINE", nb.math("MULTIPLY", sep.outputs[2], 26.0))
        bands2 = nb.math("SINE", nb.math("MULTIPLY", sep.outputs[2], 61.0))
        f = nb.math("ADD", nb.math("MULTIPLY", bands, 0.35), nb.math("MULTIPLY", bands2, 0.15))
        col = nb.ramp(nb.math("ADD", f, 0.5), [(0.2, (0.42, 0.25, 0.14)), (0.5, (0.78, 0.62, 0.45)),
                                               (0.8, (0.93, 0.88, 0.78))])
    elif kind == "neptune":
        sep = nb.n("ShaderNodeSeparateXYZ")
        nb.link(nb.vmath("ADD", unit, nb.vmath("MULTIPLY", nb.noise(o, 4, 6, 0.6).outputs[0], (0, 0, 0.05))), sep.inputs[0])
        f = nb.math("ADD", nb.math("MULTIPLY", nb.math("SINE", nb.math("MULTIPLY", sep.outputs[2], 18.0)), 0.2), 0.5)
        col = nb.ramp(f, [(0.3, (0.04, 0.12, 0.45)), (0.7, (0.15, 0.35, 0.8))])
        rough = 0.6
    elif kind == "proxb":
        land = nb.noise(o, 2.2, 12, 0.62, 0.4).outputs[0]
        col = nb.mix(nb.maprange(land, 0.5, 0.52), (0.03, 0.05, 0.08),
                     nb.ramp(nb.noise(o, 6, 8, 0.6).outputs[0], [(0.3, (0.25, 0.12, 0.08)), (0.7, (0.55, 0.38, 0.25))]))
        cl = nb.maprange(nb.noise(o, 3.5, 10, 0.65, 0.6).outputs[0], 0.55, 0.72)
        col = nb.mix(cl, col, (0.85, 0.82, 0.8))
    elif kind == "comet":
        n = nb.noise(o, 8, 10, 0.6).outputs[0]
        col = nb.ramp(n, [(0.3, (0.03, 0.03, 0.03)), (0.7, (0.12, 0.11, 0.1))])
        b = nb.n("ShaderNodeBump")
        b.inputs["Strength"].default_value = 0.6
        nb.link(nb.noise(o, 14, 8, 0.6).outputs[0], b.inputs["Height"])
        nb.link(b.outputs[0], bsdf.inputs["Normal"])
    nb.link(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    return m


def atmo_mat(color, k=2.5, power=3.0, alpha_k=1.0):
    """Thin glowing shell: transparent in the middle, glowing at the limb."""
    m, nb, out = new_mat("atmo", blended=True)
    lw = nb.n("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.5
    fac = nb.math("POWER", lw.outputs["Facing"], power)
    em = nb.n("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = k
    tr = nb.n("ShaderNodeBsdfTransparent")
    mx = nb.n("ShaderNodeMixShader")
    nb.link(nb.math("MULTIPLY", fac, alpha_k, True), mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(em.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    return m


def planet(col, kind, u, v, r, A, atmo=None, seed=0, tilt=(0.3, 0.0, 0.4)):
    if v - r < -1:          # a huge planet below the frame: keep its horizon where it was
        v = v + r - r * PK
    r *= PK
    p = sphere(col, kind, (u * A, 0, v), r, planet_mat(kind, seed))
    p.rotation_euler = tilt
    if atmo:
        a = sphere(col, kind + "_atmo", (u * A, -0.01, v), r * atmo[0], atmo_mat(*atmo[1:]))
        a.visible_shadow = False
    return p


def emit_mat(name, color, k, alpha_fn=None):
    """Blended emission whose alpha (and brightness) come from alpha_fn(nb, tc) -> socket."""
    m, nb, out = new_mat(name, blended=True)
    tc = nb.n("ShaderNodeTexCoord")
    a, c = alpha_fn(nb, tc)
    em = nb.n("ShaderNodeEmission")
    if c is None:
        em.inputs[0].default_value = (*color, 1)
    else:
        nb.link(c, em.inputs[0])
    em.inputs[1].default_value = k
    tr = nb.n("ShaderNodeBsdfTransparent")
    mx = nb.n("ShaderNodeMixShader")
    nb.link(nb.math("MINIMUM", a, 1.0), mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(em.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    return m


def _radius_xy(nb, tc):
    sep = nb.n("ShaderNodeSeparateXYZ")
    nb.link(tc.outputs["Object"], sep.inputs[0])
    r = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", sep.outputs[0], sep.outputs[0]), nb.math("MULTIPLY", sep.outputs[1], sep.outputs[1])))
    th = nb.math("ARCTAN2", sep.outputs[1], sep.outputs[0])
    return r, th, sep


def disc_plane(col, name, loc, size, rot, mat):
    bpy.ops.mesh.primitive_plane_add(size=2 * size, location=loc, rotation=rot)
    o = bpy.context.active_object
    for c in o.users_collection:
        c.objects.unlink(o)
    link(o, col)
    o.name = name
    o.scale = (1 / size, 1 / size, 1)        # object coords run -1..1 whatever the size
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    o.data.transform(__import__("mathutils").Matrix.Scale(1 / size, 4))
    o.scale = (size, size, size)
    o.data.materials.append(mat)
    o.visible_shadow = False
    return o


def relay_gate(col, u, v, R, A, tilt=1.05, spin=0.35):
    """An alien relay ring: dark segmented hull with glowing nodes, and a faint energy membrane."""
    x, z = u * A, v
    R *= PK
    rot = (tilt, spin, 0.2)
    hull, nb, out = new_mat("gate_hull")
    b = nb.n("ShaderNodeBsdfPrincipled")
    nb.link(b.outputs[0], out.inputs[0])
    tc = nb.n("ShaderNodeTexCoord")
    r, th, _ = _radius_xy(nb, tc)
    seg = nb.math("GREATER_THAN", nb.math("SINE", nb.math("MULTIPLY", th, 12.0)), 0.92)
    b.inputs["Base Color"].default_value = (0.05, 0.055, 0.07, 1)
    b.inputs["Metallic"].default_value = 0.8
    b.inputs["Roughness"].default_value = 0.35
    nb.link(nb.mix(seg, (0, 0, 0), (0.3, 0.9, 1.0)), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.0
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=R * 0.07, major_segments=96, minor_segments=16,
                                     location=(x, 0, z), rotation=rot)
    t = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    for c in t.users_collection:
        c.objects.unlink(t)
    link(t, col)
    t.data.materials.append(hull)
    # three pylons pointing inward
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=R * 0.07, depth=R * 0.28, location=(math.cos(a) * R * 0.9, math.sin(a) * R * 0.9, 0),
                                        rotation=(0, math.radians(90), a + math.pi))
        pyl = bpy.context.active_object
        pyl.data.transform(pyl.matrix_world)
        pyl.matrix_world = __import__("mathutils").Matrix.Identity(4)
        pyl.data.materials.append(hull)
        for c in pyl.users_collection:
            c.objects.unlink(pyl)
        link(pyl, col)
        pyl.location, pyl.rotation_euler = (x, 0, z), rot

    def membrane(nb, tc):
        r, th, sep = _radius_xy(nb, tc)
        n = nb.noise(tc.outputs["Object"], 2.5, 6, 0.6, 2.0).outputs[0]
        fil = nb.maprange(nb.math("ABSOLUTE", nb.math("SUBTRACT", n, 0.5)), 0.0, 0.022, 1.0, 0.0)   # thin swirling filaments
        inside = nb.maprange(r, 0.86, 0.93, 1.0, 0.0)
        a = nb.math("MULTIPLY", inside, nb.math("ADD", nb.math("MULTIPLY", fil, 0.9),
                                                 nb.math("MULTIPLY", nb.math("POWER", r, 8.0), 0.8)))
        return a, None
    disc_plane(col, "gate_membrane", (x, 0, z), R, rot, emit_mat("membrane", (0.0, 0.5, 1.0), 4.0, membrane))


def black_hole(col, u, v, r, A, tilt=0.3, roll=-0.18):
    """Sagittarius A*: black shadow, a hot accretion disc seen almost edge-on, and its lensed image arcing over the top."""
    x, z = u * A, v
    r *= PK
    shadow, nb, out = new_mat("shadow")
    em = nb.n("ShaderNodeEmission")
    em.inputs[0].default_value = (0, 0, 0, 1)
    nb.link(em.outputs[0], out.inputs[0])
    sphere(col, "shadow", (x, 0, z), r, shadow, 64).visible_shadow = False

    def disc(nb, tc):
        rr, th, sep = _radius_xy(nb, tc)
        ring = nb.math("MULTIPLY", nb.maprange(rr, 0.22, 0.3, 0.0, 1.0), nb.math("POWER", nb.maprange(rr, 0.3, 1.0, 1.0, 0.0), 1.5))
        streak = nb.maprange(nb.noise(nb.vmath("MULTIPLY", tc.outputs["Object"], (1, 1, 0)), 9.0, 6, 0.6, 2.5).outputs[0], 0.35, 0.7, 0.45, 1.0)
        beam = nb.math("ADD", 1.0, nb.math("MULTIPLY", sep.outputs[0], 0.9))      # Doppler: the approaching side is brighter
        a = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.math("MULTIPLY", ring, streak), beam), 1.6)
        c = nb.ramp(nb.maprange(rr, 0.25, 1.0), [(0.0, (1.0, 0.95, 0.85)), (0.35, (1.0, 0.62, 0.22)), (1.0, (0.55, 0.12, 0.03))])
        return a, c
    disc_plane(col, "accretion", (x, 0, z), r * 4.0, (tilt, roll, 0), emit_mat("disc", None, 1.8, disc))

    def lensed(nb, tc):
        rr, th, sep = _radius_xy(nb, tc)
        photon = nb.math("POWER", nb.maprange(nb.math("ABSOLUTE", nb.math("SUBTRACT", rr, 0.47)), 0.0, 0.035, 1.0, 0.0), 1.5)
        top = nb.maprange(sep.outputs[1], -0.2, 0.6, 0.15, 1.0)   # the far side of the disc, bent up over the shadow
        halo = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.maprange(rr, 0.44, 0.5, 0.0, 1.0), nb.maprange(rr, 0.5, 0.9, 1.0, 0.0)), top)
        a = nb.math("ADD", nb.math("MULTIPLY", photon, 2.0), nb.math("MULTIPLY", halo, 1.2))
        c = nb.ramp(nb.maprange(rr, 0.4, 0.85), [(0.0, (1.0, 0.9, 0.7)), (1.0, (1.0, 0.45, 0.12))])
        return a, c
    disc_plane(col, "lensed", (x, 0.6, z), r / 0.42 * 1.0, (math.radians(90), roll, 0), emit_mat("lensed", None, 1.4, lensed))


# ---------------------------------------------------------------- rocks (near layer)
def rock_mat(kind, seed=0):
    m, nb, out = new_mat("rock_" + kind)
    tc = nb.n("ShaderNodeTexCoord")
    o = nb.vmath("ADD", tc.outputs["Object"], (seed, 0, 0))
    bsdf = nb.n("ShaderNodeBsdfPrincipled")
    nb.link(bsdf.outputs[0], out.inputs[0])
    n = nb.noise(o, 9, 10, 0.62).outputs[0]
    pal = {
        "stone": [(0.3, (0.07, 0.065, 0.06)), (0.75, (0.32, 0.29, 0.26))],
        "crust": [(0.4, (0.02, 0.02, 0.02)), (0.8, (0.14, 0.12, 0.1))],
        "brown": [(0.3, (0.1, 0.07, 0.05)), (0.75, (0.42, 0.33, 0.24))],
        "metal": [(0.3, (0.25, 0.24, 0.23)), (0.75, (0.55, 0.53, 0.5))],
        "ice": [(0.3, (0.55, 0.68, 0.8)), (0.75, (0.92, 0.96, 1.0))],
        "dark": [(0.3, (0.015, 0.015, 0.018)), (0.75, (0.07, 0.065, 0.07))],
        "warm": [(0.3, (0.12, 0.09, 0.07)), (0.75, (0.45, 0.38, 0.3))],
        "scorch": [(0.35, (0.03, 0.02, 0.015)), (0.8, (0.3, 0.16, 0.06))],
        "pink": [(0.3, (0.12, 0.06, 0.08)), (0.75, (0.5, 0.3, 0.36))],
        "blue": [(0.3, (0.05, 0.08, 0.16)), (0.75, (0.35, 0.48, 0.75))],
    }[kind]
    nb.link(nb.ramp(n, pal), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = {"metal": 0.35, "ice": 0.2, "blue": 0.3}.get(kind, 0.9)
    bsdf.inputs["Metallic"].default_value = 0.9 if kind == "metal" else 0.0
    if kind == "ice":
        bsdf.inputs["Coat Weight"].default_value = 0.6
    b = nb.n("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.5
    nb.link(nb.math("ADD", nb.noise(o, 20, 8, 0.6).outputs[0], nb.math("MULTIPLY", nb.voronoi(o, 6).outputs["Distance"], 0.6)), b.inputs["Height"])
    nb.link(b.outputs[0], bsdf.inputs["Normal"])
    return m


_ROCK_MESHES = []


def rock_meshes():
    """Rock shapes: two CC0 Poly Haven meshes plus displaced icospheres."""
    global _ROCK_MESHES
    meshes = []
    for name in ("moon_rock_01", "boulder_01"):
        f = os.path.join(ROCKS, name, name + "_1k.gltf")
        if os.path.exists(f):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=f)
            for ob in set(bpy.data.objects) - before:
                if ob.type == "MESH":
                    if len(ob.data.polygons) > 12000:  # keep the .blend sources small
                        dm = ob.modifiers.new("dec", "DECIMATE")
                        dm.ratio = 12000 / len(ob.data.polygons)
                        bpy.context.view_layer.objects.active = ob
                        bpy.ops.object.modifier_apply(modifier="dec")
                    me = ob.data.copy()
                    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
                    me.materials.clear()  # drop the Poly Haven textures; rocks get procedural materials
                    # normalise: centre and unit radius
                    vs = [v.co.copy() for v in me.vertices]
                    c = sum(vs, Vector()) / len(vs)
                    rmax = max((v - c).length for v in vs)
                    for v in me.vertices:
                        v.co = (v.co - c) / rmax
                    meshes.append(me)
                bpy.data.objects.remove(ob)
    rnd = random.Random(7)
    for i in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1)
        ob = bpy.context.active_object
        tex = bpy.data.textures.new("disp%d" % i, "VORONOI" if i % 2 else "CLOUDS")
        if i % 2 == 0:
            tex.noise_scale = 0.7
        dm = ob.modifiers.new("d", "DISPLACE")
        dm.texture, dm.strength = tex, 0.18 if i % 2 else 0.35
        ob.scale = (1, 0.7 + rnd.random() * 0.3, 0.6 + rnd.random() * 0.4)
        bpy.ops.object.modifier_apply(modifier="d")
        bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.shade_smooth()
        meshes.append(ob.data)
        bpy.data.objects.remove(ob)
    _ROCK_MESHES = meshes
    return meshes


AVOID = []  # (u, v, radius): spots kept free of rocks, e.g. a bright star
PK = 1.0    # size scale for mid/near objects: 1 on landscape and square frames, the aspect on portrait ones


def edge_points(rnd, n, A, clear=(0.55, 0.55)):
    """Positions that keep the middle of the frame clear for play."""
    pts = []
    while len(pts) < n:
        u, v = rnd.uniform(-1.05, 1.05), rnd.uniform(-1.05, 1.05)
        if abs(u) < clear[0] and abs(v) < clear[1]:
            continue
        if any(math.hypot((u - au) * A, v - av) < ar for au, av, ar in AVOID):
            continue
        pts.append((u * A, v))
    return pts


def scatter_rocks(col, A, rnd, n, kinds, rmin, rmax, clear=(0.55, 0.55), big=0):
    meshes = _ROCK_MESHES or rock_meshes()
    mats = {k: rock_mat(k, i * 3.1) for i, k in enumerate(set(kinds))}
    pts = edge_points(rnd, n, A, clear)
    # a few big foreground rocks in the corners, partly out of frame
    while big > 0:
        cu, cv_ = rnd.choice([-1, 1]), rnd.choice([-1, 1])
        u, v = cu * rnd.uniform(0.85, 1.05), cv_ * rnd.uniform(0.8, 1.0)
        if any(math.hypot((u - au) * A, v - av) < ar + 0.3 for au, av, ar in AVOID):
            continue
        pts.append((u * A, v))
        big -= 1
    for i, (x, z) in enumerate(pts):
        me = rnd.choice(meshes)
        ob = bpy.data.objects.new("rock%d" % i, me)
        link(ob, col)
        is_big = i >= n
        r = (rnd.uniform(0.18, 0.32) if is_big else rmin * (rmax / rmin) ** (rnd.random() ** 1.7)) * PK
        ob.location = (x, rnd.uniform(-4, -1), z)
        ob.scale = (r, r, r)
        ob.rotation_euler = (rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
        mat = mats[rnd.choice(kinds)]
        if not ob.data.materials:
            ob.data.materials.append(mat)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat


def dust(col, A, rnd, n, color, rmin=0.0015, rmax=0.004, glow=0.0):
    m, nb, out = new_mat("dust")
    if glow:
        em = nb.n("ShaderNodeEmission")
        em.inputs[0].default_value = (*color, 1)
        em.inputs[1].default_value = glow
        nb.link(em.outputs[0], out.inputs[0])
    else:
        b = nb.n("ShaderNodeBsdfDiffuse")
        b.inputs[0].default_value = (*color, 1)
        nb.link(b.outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
    proto = bpy.context.active_object
    me = proto.data
    me.materials.append(m)
    bpy.data.objects.remove(proto)
    for i in range(n):
        ob = bpy.data.objects.new("dust%d" % i, me)
        link(ob, col)
        r = rnd.uniform(rmin, rmax) * PK
        ob.scale = (r, r, r)
        ob.location = (rnd.uniform(-1.02, 1.02) * A, rnd.uniform(-6, -0.5), rnd.uniform(-1.02, 1.02))


def streak_mat(color, k):
    m, nb, out = new_mat("streak", blended=True)
    tc = nb.n("ShaderNodeTexCoord")
    sep = nb.n("ShaderNodeSeparateXYZ")
    nb.link(tc.outputs["Generated"], sep.inputs[0])
    head = nb.math("POWER", sep.outputs[0], 3.0)                       # bright at x=1
    across = nb.maprange(nb.math("ABSOLUTE", nb.math("SUBTRACT", sep.outputs[1], 0.5)), 0, 0.5, 1, 0)
    a = nb.math("MULTIPLY", head, nb.math("POWER", across, 1.5), True)
    em = nb.n("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = k
    tr = nb.n("ShaderNodeBsdfTransparent")
    mx = nb.n("ShaderNodeMixShader")
    nb.link(a, mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(em.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    return m


def meteors(col, A, rnd, n, radiant, color=(1.0, 0.85, 0.6)):
    """Perseid-style streaks pointing away from the radiant."""
    mat = streak_mat(color, 6.0)
    rx, rz = radiant[0] * A, radiant[1]
    for i, (x, z) in enumerate(edge_points(rnd, n, A, (0.5, 0.45))):
        dx, dz = x - rx, z - rz
        ang = math.atan2(dz, dx)
        L = rnd.uniform(0.18, 0.45) * PK
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.active_object
        for c in o.users_collection:
            c.objects.unlink(o)
        link(o, col)
        o.data.materials.append(mat)
        o.scale = (L, rnd.uniform(0.004, 0.008), 1)
        o.rotation_euler = (math.radians(90), -ang, 0)
        o.location = (x, -5, z)
        o.visible_shadow = False


def satellites(col, A, rnd, n):
    foil, nb, out = new_mat("foil")
    b = nb.n("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.85, 0.62, 0.2, 1)
    b.inputs["Metallic"].default_value = 0.35
    b.inputs["Roughness"].default_value = 0.45
    nb.link(b.outputs[0], out.inputs[0])
    panel, nb2, out2 = new_mat("panel")
    b2 = nb2.n("ShaderNodeBsdfPrincipled")
    b2.inputs["Base Color"].default_value = (0.06, 0.16, 0.45, 1)  # solar-cell blue
    b2.inputs["Metallic"].default_value = 0.2
    b2.inputs["Roughness"].default_value = 0.4
    nb2.link(b2.outputs[0], out2.inputs[0])
    for i, (x, z) in enumerate(edge_points(rnd, n, A, (0.6, 0.5))):
        s = rnd.uniform(0.03, 0.06) * PK
        root = bpy.data.objects.new("sat%d" % i, None)   # unscaled parent, so parts keep their size
        link(root, col)
        bpy.ops.mesh.primitive_cube_add(size=1)
        body = bpy.context.active_object
        body.scale = (s, s * 1.3, s)
        body.data.materials.append(foil)
        parts = [body]
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1)
            p = bpy.context.active_object
            p.scale = (s * 2.6, s * 0.06, s * 0.9)
            p.location = (side * s * 1.9, 0, 0)
            p.data.materials.append(panel)
            parts.append(p)
        for p in parts:
            for c in p.users_collection:
                c.objects.unlink(p)
            link(p, col)
            p.parent = root
        root.location = (x, -4, z)
        # spin freely in the frame plane, but keep the panels turned towards the camera
        root.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.28), rnd.uniform(-0.5, 0.5))


def coma(col, u, v, r, A, color=(0.6, 0.85, 1.0), k=0.5):
    m, nb, out = new_mat("coma", blended=True)
    lw = nb.n("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.2
    fac = nb.math("POWER", nb.math("SUBTRACT", 1.0, lw.outputs["Facing"]), 6.0)
    em = nb.n("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = k
    tr = nb.n("ShaderNodeBsdfTransparent")
    mx = nb.n("ShaderNodeMixShader")
    nb.link(nb.math("MULTIPLY", fac, 0.25, True), mx.inputs[0])
    nb.link(tr.outputs[0], mx.inputs[1])
    nb.link(em.outputs[0], mx.inputs[2])
    nb.link(mx.outputs[0], out.inputs[0])
    s = sphere(col, "coma", (u * A, -0.5, v), r * PK, m, 48)
    s.visible_shadow = False


# ---------------------------------------------------------------- stages
STAGE_CFG = {
    "stream": dict(sky=((0.004, 0.008, 0.02), (0.0, 0.002, 0.008)), neb=((0.05, 0.1, 0.3), (0.1, 0.05, 0.2)),
                   neb_k=0.16, band_k=0.08, stars_small=0.6, stars_big=0.88, bright=[]),
    "belt": dict(sky=((0.01, 0.006, 0.004), (0.002, 0.002, 0.004)), neb=((0.25, 0.12, 0.05), (0.08, 0.05, 0.12)),
                 neb_k=0.24, band_k=0.08, band_angle=-30, stars_small=0.55, stars_big=0.85,
                 bright=[(-1.15, 0.85, 0.05, (1.0, 0.85, 0.6), 1.2, 0.0)]),
    "ice": dict(sky=((0.0, 0.004, 0.012), (0.0, 0.001, 0.004)), neb=((0.05, 0.15, 0.3), (0.1, 0.2, 0.35)),
                neb_k=0.26, band_k=0.12, band_angle=20, stars_small=0.5, stars_big=0.82,
                bright=[(-0.3, 0.68, 0.03, (1.0, 0.95, 0.85), 1.8, 1.4)]),
    "dark": dict(sky=((0.0, 0.0, 0.002), (0.0, 0.0, 0.0)), neb=((0.25, 0.18, 0.4), (0.08, 0.12, 0.3)),
                 neb_k=0.18, band_k=0.22, band_angle=35, band_w=0.6, stars_small=0.45, stars_big=0.8,
                 bright=[(0.35, 0.3, 0.012, (1.0, 0.9, 0.7), 1.6, 1.6)]),
    "centauri": dict(sky=((0.012, 0.006, 0.002), (0.0, 0.0, 0.002)), neb=((0.35, 0.18, 0.05), (0.3, 0.08, 0.06)),
                     neb_k=0.26, band_k=0.16, band_angle=-15, stars_small=0.5, stars_big=0.82,
                     bright=[(0.42, 0.55, 0.07, (1.0, 0.85, 0.5), 2.2, 0.8),
                             (0.62, 0.48, 0.045, (1.0, 0.65, 0.3), 1.6, 0.6),
                             (-0.75, 0.75, 0.012, (1.0, 0.25, 0.1), 1.0, 0.0)]),
    "gate": dict(sky=((0.01, 0.005, 0.004), (0.0, 0.002, 0.006)), neb=((0.3, 0.12, 0.08), (0.05, 0.2, 0.3)),
                 neb_k=0.22, band_k=0.14, band_angle=-20, stars_small=0.5, stars_big=0.82,
                 bright=[(-0.85, 0.78, 0.035, (1.0, 0.8, 0.5), 1.6, 0.6), (-0.95, 0.66, 0.022, (1.0, 0.65, 0.35), 1.2, 0.0)]),
    "sgra": dict(sky=((0.03, 0.018, 0.006), (0.008, 0.004, 0.002)), neb=((0.45, 0.25, 0.06), (0.3, 0.1, 0.04)),
                 neb_k=0.3, band_k=0.5, band_angle=15, band_w=0.9, band_col=(0.9, 0.65, 0.3), stars_small=0.32, stars_big=0.7,
                 star_cool=(1.0, 0.9, 0.75), star_warm=(1.0, 0.7, 0.4),
                 glows=[(0.55, 0.5, 1.1, 0.7, (1.0, 0.7, 0.3), 0.35, 2.0, 0.5, 0.25)]),
    "lmc": dict(sky=((0.006, 0.003, 0.006), (0.001, 0.0, 0.003)), neb=((0.5, 0.08, 0.15), (0.2, 0.05, 0.25)),
                neb_k=0.2, band_k=0.0, stars_small=0.5, stars_big=0.82,
                glows=[(-0.25, 0.25, 1.25, 0.55, (0.75, 0.72, 0.85), 0.32, 2.5, 0.4, 0.35),   # the LMC's bar of stars
                       (0.62, 0.5, 0.45, 0.42, (1.0, 0.2, 0.35), 1.1, 3.5, 0.9, 0.15),       # Tarantula nebula
                       (0.62, 0.5, 0.18, 0.16, (1.0, 0.55, 0.7), 1.2, 6.0, 0.6, 0.0)],
                bright=[(0.62, 0.52, 0.02, (0.7, 0.85, 1.0), 1.6, 1.0)]),                 # R136 cluster
    "andromeda": dict(sky=((0.002, 0.004, 0.012), (0.0, 0.001, 0.004)), neb=((0.05, 0.1, 0.3), (0.1, 0.05, 0.2)),
                      neb_k=0.08, band_k=0.0, stars_small=0.55, stars_big=0.85,
                      spiral=dict(u=-0.1, v=0.15, R=1.9, angle=math.radians(32), tilt=0.38, wind=2.4, k=0.9,
                                  arm_col=(0.35, 0.55, 1.0), disc_col=(0.4, 0.45, 0.7), core_col=(1.0, 0.85, 0.6))),
}


def build(stage, w, h):
    global PK
    s, A, cols = reset(w, h)
    PK = min(1.0, A)
    rnd = random.Random(sum(map(ord, stage)))  # stable across runs
    AVOID[:] = [(b[0], b[1], 0.18) for b in STAGE_CFG[stage].get("bright", [])]
    cfg = STAGE_CFG[stage]
    far_layer(cols["far"], A, cfg, seed={"stream": 1, "belt": 2, "ice": 3, "dark": 4, "centauri": 5, "gate": 6, "sgra": 7, "lmc": 8, "andromeda": 9}[stage])
    mid, near = cols["mid"], cols["near"]
    rock_meshes()
    if stage == "stream":
        sun(mid, (-0.6, 0.4, -0.5), (1.0, 0.97, 0.92), 4.0)
        planet(mid, "earth", 0.15, -2.35, 1.9, A, atmo=(1.015, (0.25, 0.55, 1.0), 3.0, 6.0), tilt=(1.35, 0.0, 0.5))
        planet(mid, "moon", -0.62, 0.62, 0.07, A)
        sun(near, (-0.6, 0.4, -0.5), (1.0, 0.97, 0.92), 4.0)
        scatter_rocks(near, A, rnd, 22, ["stone", "crust"], 0.015, 0.06, big=1)
        satellites(near, A, rnd, 3)
        meteors(near, A, rnd, 9, (-1.4, 1.4))
        dust(near, A, rnd, 160, (0.6, 0.6, 0.65))
    elif stage == "belt":
        sun(mid, (-0.8, 0.3, -0.4), (1.0, 0.92, 0.8), 3.0)
        planet(mid, "mars", -0.55, 0.55, 0.1, A, atmo=(1.04, (1.0, 0.55, 0.4), 1.5, 4.0))
        planet(mid, "jupiter", 1.02, 0.6, 0.42, A, atmo=(1.02, (1.0, 0.85, 0.6), 0.6, 5.0), tilt=(0.0, 0.05, 0.0))
        sun(near, (-0.8, 0.3, -0.4), (1.0, 0.92, 0.8), 3.0)
        scatter_rocks(near, A, rnd, 46, ["brown", "stone", "metal", "brown"], 0.015, 0.09, big=2)
        dust(near, A, rnd, 260, (0.45, 0.35, 0.25))
    elif stage == "ice":
        sun(mid, (-0.5, 0.5, -0.4), (0.95, 0.95, 1.0), 1.6)
        planet(mid, "neptune", 0.55, 0.55, 0.08, A, atmo=(1.05, (0.4, 0.6, 1.0), 1.5, 3.5))
        sun(near, (-0.5, 0.5, -0.4), (0.9, 0.95, 1.0), 1.8)
        scatter_rocks(near, A, rnd, 34, ["ice", "ice", "stone"], 0.015, 0.08, big=2)
        dust(near, A, rnd, 220, (0.7, 0.85, 1.0), glow=0.6)
    elif stage == "dark":
        sun(mid, (0.3, 0.6, -0.3), (1.0, 0.92, 0.8), 0.6)
        for i, (u, v, r) in enumerate([(-0.6, 0.45, 0.035), (0.75, -0.55, 0.05), (-0.35, -0.7, 0.025)]):
            planet(mid, "comet", u, v, r, A, seed=i * 4.0)
            coma(mid, u, v, r * 3, A, k=0.35)
        sun(near, (0.3, 0.6, -0.3), (1.0, 0.92, 0.8), 0.7)
        scatter_rocks(near, A, rnd, 12, ["dark"], 0.012, 0.05, big=1)
        dust(near, A, rnd, 120, (0.4, 0.42, 0.5), glow=0.25)
    elif stage == "centauri":
        sun(mid, (0.55, 0.5, -0.35), (1.0, 0.45, 0.25), 2.2)   # Proxima's red light
        sun(mid, (0.5, 0.6, -0.2), (1.0, 0.85, 0.55), 0.8)     # far golden A+B
        planet(mid, "proxb", -0.55, -0.45, 0.28, A, atmo=(1.03, (1.0, 0.5, 0.35), 1.6, 4.0), tilt=(0.3, 0.1, 0.8))
        sun(near, (0.5, 0.6, -0.2), (1.0, 0.8, 0.5), 2.0)
        scatter_rocks(near, A, rnd, 18, ["warm", "stone"], 0.012, 0.06, big=1)
        dust(near, A, rnd, 180, (1.0, 0.75, 0.45), glow=0.35)
    elif stage == "gate":
        sun(mid, (0.55, 0.5, -0.35), (1.0, 0.5, 0.3), 2.0)
        planet(mid, "proxb", 0.95, -0.75, 0.2, A, atmo=(1.03, (1.0, 0.5, 0.35), 1.6, 4.0), tilt=(0.3, 0.1, 0.8))
        relay_gate(mid, 0.5, 0.42, 0.42, A)
        sun(near, (0.55, 0.5, -0.35), (1.0, 0.6, 0.4), 2.0)
        scatter_rocks(near, A, rnd, 16, ["warm", "metal"], 0.012, 0.06, big=1)
        dust(near, A, rnd, 160, (0.4, 0.85, 1.0), glow=0.45)
    elif stage == "sgra":
        black_hole(mid, 0.55, 0.48, 0.15, A)
        sun(near, (0.4, 0.5, -0.4), (1.0, 0.75, 0.45), 3.0)
        scatter_rocks(near, A, rnd, 22, ["scorch", "metal"], 0.012, 0.06, big=1)
        dust(near, A, rnd, 240, (1.0, 0.7, 0.35), glow=0.6)
    elif stage == "lmc":
        sun(mid, (0.6, 0.5, -0.3), (1.0, 0.55, 0.65), 1.6)
        planet(mid, "moon", -0.78, -0.62, 0.06, A)
        sun(near, (0.6, 0.5, -0.3), (1.0, 0.6, 0.7), 2.0)
        scatter_rocks(near, A, rnd, 20, ["pink", "stone"], 0.012, 0.06, big=1)
        dust(near, A, rnd, 200, (1.0, 0.5, 0.65), glow=0.45)
    elif stage == "andromeda":
        sun(near, (-0.4, 0.5, -0.4), (0.75, 0.85, 1.0), 2.4)
        scatter_rocks(near, A, rnd, 20, ["blue", "ice", "dark"], 0.012, 0.06, big=1)
        dust(near, A, rnd, 200, (0.55, 0.7, 1.0), glow=0.45)
    return s, A, cols


def render_layers(s, cols, stage, suffix, layers=("far", "mid", "near")):
    for layer in layers:
        for name, c in cols.items():
            c.hide_render = name != layer
        s.render.film_transparent = layer != "far"
        st = s.render.image_settings
        st.file_format = "WEBP"
        st.color_mode = "RGB" if layer == "far" else "RGBA"
        st.quality = WEBP_Q
        s.render.filepath = os.path.join(OUT, "%s-%s%s.webp" % (stage, layer, suffix))
        bpy.ops.render.render(write_still=True)
        print("RENDERED", s.render.filepath)


os.makedirs(OUT, exist_ok=True)
os.makedirs(BLEND, exist_ok=True)
for stage in STAGES:
    for suffix, w, h, layers in SIZES:
        if "mid" in layers and stage in SQUARE_MID and suffix.startswith("-phone"):
            s, A, cols = build(stage, h, h)
            render_layers(s, cols, stage, suffix, ("mid",))
            layers = tuple(l for l in layers if l != "mid")
        s, A, cols = build(stage, w, h)
        render_layers(s, cols, stage, suffix, layers)
        if suffix == "":
            for c in cols.values():
                c.hide_render = False
            bpy.ops.outliner.orphans_purge(do_recursive=True)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, stage + ".blend"), compress=True)
