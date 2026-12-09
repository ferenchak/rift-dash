"""Rift Breaker v3: mobile-game UI art. 3D menu icons, currency icons and the App Store icon.

Headless:
  Blender -b -P art-src/ui/build_ui_icons.py -- <skiff.glb> <meteor_glb_dir> <cosmic_glb_dir> <out_dir> [ids]

Menu and currency icons: 256 px webp, transparent, lit like the rest of the game (warm key, cool rim).
app-icon-1024.png: square, opaque, no rounded corners (iOS rounds them itself).
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
SKIFF, METEORS, COSMIC, OUT = a[:4]
ONLY = set(a[4:])
os.makedirs(OUT, exist_ok=True)


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 32
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.09, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    return s


def pbr(col, metal=0.0, rough=0.45, emit=None, es=0.0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    return m


def put(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def prim(kind, **kw):
    getattr(bpy.ops.mesh, "primitive_" + kind + "_add")(**kw)
    o = bpy.context.active_object
    return o


def smooth(o):
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def glb(path, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, fit=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in set(bpy.data.objects) - before]
    root = bpy.data.objects.new("g", None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    if fit:   # scale so the biggest dimension is fit
        meshes = [o for o in new if o.type == "MESH"]
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        ctr = sum(pts, Vector()) / len(pts)
        for o in new:
            if o.parent is root:
                o.location -= ctr
        scale = fit / size
    root.location, root.rotation_euler, root.scale = loc, rot, (scale, scale, scale)
    return root


def skiff(loc=(0, 0, 0), rot=(0, 0, 0), fit=2.0, core=True):
    r = glb(SKIFF, loc, rot, fit=fit)
    r.rotation_euler = (rot[0], rot[1], rot[2] - math.pi / 2)   # nose along +Y
    if core:
        c = put(smooth(prim("uv_sphere", radius=0.16 * fit / 2, location=(0, 0, 0))), pbr("#ff8a30", emit="#ff7a20", es=6))
        c.parent = r
        c.matrix_parent_inverse = Matrix()
        c.scale = (1 / r.scale[0],) * 3
        c.location = (0, 0, 0.5)
    return r


def meteor(kid, loc, fit, rot=None):
    rnd = random.Random(hash(kid) & 0xffff)
    return glb(os.path.join(METEORS, kid + ".glb"), loc, rot or (rnd.uniform(0, 6), rnd.uniform(0, 6), 0), fit=fit)


def cosmic(cid, loc, fit, rot=(0, 0, 0), es=0.5):
    r = glb(os.path.join(COSMIC, cid + ".glb"), loc, rot, fit=fit)
    for o in r.children:
        for m in getattr(o.data, "materials", []):
            b = m.node_tree.nodes.get("Principled BSDF")
            t = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
            if b and t:
                m.node_tree.links.new(t[0].outputs[0], b.inputs["Emission Color"])
                b.inputs["Emission Strength"].default_value = es
    return r


def flame(col, es=2.2):
    """Emission that fades from the cone's base (bright) to its tip (gone)."""
    m = bpy.data.materials.new("flame")
    m.use_nodes = True
    try:
        m.surface_render_method = "BLENDED"
    except AttributeError:
        m.blend_method = "BLEND"
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    tc, sep = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    inv = N.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(sep.outputs[2], inv.inputs[1])
    L.new(inv.outputs[0], pw.inputs[0])
    pw.inputs[1].default_value = 1.8
    em, tr, mx = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMixShader")
    em.inputs[0].default_value, em.inputs[1].default_value = (*lin(col), 1), es
    L.new(pw.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs[0])
    return m


def trail(p, d, length, col, r=0.08):
    d = Vector(d).normalized()
    c = put(prim("cone", vertices=24, radius1=r, radius2=r * 0.15, depth=length), flame(col))
    c.matrix_world = Matrix.Translation(Vector(p) - d * length / 2) @ (-d).to_track_quat("Z", "Y").to_matrix().to_4x4()
    return c


def gear(loc, R, col, teeth=10, depth=0.3, rot=(0, 0, 0)):
    parts = [put(prim("cylinder", vertices=48, radius=R, depth=depth), pbr(col, 0.9, 0.3))]
    for k in range(teeth):
        a = k * 2 * math.pi / teeth
        t = put(prim("cube", size=1, location=(math.cos(a) * R, math.sin(a) * R, 0), rotation=(0, 0, a)), pbr(col, 0.9, 0.3))
        t.scale = (R * 0.45, R * 0.32, depth * 0.98)
        parts.append(t)
    hole = put(prim("cylinder", vertices=32, radius=R * 0.38, depth=depth * 1.2), pbr("#20242c", 0.5, 0.5))
    parts.append(hole)
    root = bpy.data.objects.new("gear", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        p.parent = root
    root.location, root.rotation_euler = loc, rot
    return root


def lights(s, key=900, rim=1300, fill=200):
    for nm, loc, col, e in (("key", (-4, -5, 6), (1.0, 0.88, 0.74), key), ("rim", (5, 4, 3), (0.45, 0.78, 1.0), rim),
                            ("fill", (3, -6, -1), (0.7, 0.75, 1.0), fill)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e, col, 4
        lo = bpy.data.objects.new(nm, ld)
        s.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def frame(s, size, d=(0.45, -1.0, 0.62), pad=1.12, lens=50, transparent=True):
    cd = bpy.data.cameras.new("c")
    cam = bpy.data.objects.new("c", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    cd.lens = lens
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in s.objects if o.type == "MESH" for c in o.bound_box]
    ctr = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    rad = max((p - ctr).length for p in pts)
    dv = Vector(d).normalized()
    dist = rad * pad / math.tan(cd.angle / 2)
    cam.location = ctr + dv * dist
    cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x = s.render.resolution_y = size
    s.render.film_transparent = transparent
    return cam


def render(s, name, fmt="WEBP"):
    s.render.image_settings.file_format = fmt
    s.render.image_settings.color_mode = "RGBA" if s.render.film_transparent else "RGB"
    if fmt == "WEBP":
        s.render.image_settings.quality = 88
    s.render.filepath = os.path.join(OUT, name + (".webp" if fmt == "WEBP" else ".png"))
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- icons
def i_story(s):
    skiff((0, 0, 0), (0.5, -0.1, 0.35), fit=2.4)
    meteor("m-chondrite", (0.9, 1.2, 1.0), 0.9)


def i_daily(s):
    for kid, p, f in (("m-fusion", (0.3, 0, 0.0), 1.3), ("m-pebble", (-1.0, 0.4, 0.9), 0.6), ("m-glass", (1.1, 0.3, 1.2), 0.5)):
        meteor(kid, p, f)
        trail(Vector(p) - Vector((0.55, -0.3, -1)).normalized() * 0.3 * f, (0.55, -0.3, -1), 1.3 * f, "#ff7a28", r=0.22 * f)


def i_map(s):
    put(smooth(prim("uv_sphere", radius=0.55, segments=48, ring_count=24)), pbr("#3a78c8", rough=0.6))
    r = put(prim("torus", major_radius=1.0, minor_radius=0.03, major_segments=96), pbr("#ffd070", emit="#ffc040", es=3))
    r.rotation_euler = (math.radians(68), 0.2, 0)
    for k in range(7):
        a = k * 0.55 - 1.4
        p = Vector((math.cos(a) * 1.35, math.sin(a) * 1.35, 0.5 + 0.25 * math.sin(k)))
        put(prim("ico_sphere", subdivisions=2, radius=0.06 + 0.04 * (k % 3 == 0), location=p), pbr("#ffffff", emit="#ffe8b0", es=6))
    put(prim("cone", vertices=4, radius1=0.16, radius2=0, depth=0.3, location=(1.1, -0.9, 0.9)), pbr("#ff7a30", emit="#ff6a20", es=3))


def i_workshop(s):
    gear((0.15, 0.2, 0), 0.75, "#9aa4b0", rot=(math.radians(70), 0, 0.3))
    gear((-0.85, 0.5, 0.75), 0.42, "#e3b95c", teeth=8, rot=(math.radians(70), 0, 0.8))
    gear((0.9, -0.3, 0.9), 0.3, "#ff8a30", teeth=7, rot=(math.radians(70), 0, 0.2))


def i_duo(s):
    skiff((-0.75, 0.2, 0.1), (0.2, -0.2, 0.25), fit=1.7)
    skiff((0.85, -0.3, -0.15), (0.2, 0.2, 0.05), fit=1.7)


def i_relics(s):
    base = put(prim("cylinder", vertices=6, radius=0.85, depth=0.35, location=(0, 0, -0.5)), pbr("#4a4038", 0.1, 0.8))
    put(prim("cylinder", vertices=6, radius=0.65, depth=0.2, location=(0, 0, -0.25)), pbr("#6a5a4a", 0.1, 0.8))
    rnd = random.Random(4)
    for k in range(5):
        h = rnd.uniform(0.7, 1.3) if k else 1.6
        c = put(prim("cylinder", vertices=6, radius=0.18 if k else 0.26, depth=h), pbr("#b080ff", 0.0, 0.15, emit="#a060ff", es=2.5))
        d = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 1)).normalized() if k else Vector((0, 0, 1))
        c.matrix_world = Matrix.Translation((d.x * 0.3, d.y * 0.3, -0.15 + h / 2 * d.z)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        tip = put(prim("cone", vertices=6, radius1=0.18 if k else 0.26, radius2=0, depth=0.3), pbr("#d8b8ff", 0, 0.1, emit="#c090ff", es=3))
        tip.matrix_world = c.matrix_world @ Matrix.Translation((0, 0, h / 2 + 0.15))


def i_base(s):
    put(smooth(prim("torus", major_radius=1.0, minor_radius=0.12, major_segments=64)), pbr("#d8dce4", 0.6, 0.35))
    put(prim("cylinder", vertices=24, radius=0.22, depth=1.2), pbr("#c8ccd4", 0.6, 0.35))
    for k in range(4):
        a = k * math.pi / 2
        sp = put(prim("cylinder", vertices=8, radius=0.04, depth=1.0, location=(math.cos(a) * 0.5, math.sin(a) * 0.5, 0), rotation=(0, math.radians(90), a)), pbr("#9aa4b0", 0.8, 0.4))
    for z in (0.75, -0.75):
        p = put(prim("cube", size=1, location=(0, 0, z)), pbr("#2a3a8a", 0.3, 0.3, emit="#3a5aff", es=0.4))
        p.scale = (1.4, 0.35, 0.03)
    for k in range(8):
        a = k * math.pi / 4
        put(prim("ico_sphere", subdivisions=1, radius=0.04, location=(math.cos(a) * 1.0, math.sin(a) * 1.0, 0.12)), pbr("#ffffff", emit="#ffd070", es=8))
    bpy.context.scene.objects  # noqa


def i_settings(s):
    gear((0, 0, 0), 0.85, "#c8ced6", teeth=8, depth=0.35, rot=(math.radians(75), 0, 0))


def i_shop(s):
    cosmic("neutron", (-0.6, 0, 0.2), 1.0)
    cosmic("flare", (0.6, 0.2, 0.5), 0.9)
    cosmic("magneto", (0.1, -0.5, -0.4), 0.9)


def c_credits(s):
    put(prim("cylinder", vertices=6, radius=0.9, depth=0.22, rotation=(math.radians(70), 0, 0)), pbr("#3ad0c0", 0.6, 0.3, emit="#20a8a0", es=0.6))
    put(prim("cylinder", vertices=6, radius=0.55, depth=0.26, rotation=(math.radians(70), 0, 0)), pbr("#bff6ef", 0.3, 0.2, emit="#80f0e0", es=1.2))


def c_blueprint(s):
    r = put(smooth(prim("cylinder", vertices=32, radius=0.32, depth=1.8, rotation=(0, math.radians(90), 0.3))), pbr("#2a6ad8", 0.0, 0.6))
    sh = put(prim("cube", size=1, location=(0.1, -0.55, -0.25), rotation=(math.radians(-20), 0, 0.3)), pbr("#3a7ae8", 0.0, 0.6, emit="#a8d0ff", es=0.25))
    sh.scale = (1.6, 0.9, 0.02)
    for k in range(4):
        l = put(prim("cube", size=1, location=(0.1 + (k - 1.5) * 0.3, -0.56, -0.2), rotation=(math.radians(-20), 0, 0.3)), pbr("#ffffff", emit="#ffffff", es=2))
        l.scale = (0.02, 0.6, 0.03)


def c_stars(s):
    import bmesh
    me = bpy.data.meshes.new("star")
    bm = bmesh.new()
    pts = []
    for k in range(10):
        r = 1.0 if k % 2 == 0 else 0.45
        a = math.pi / 2 + k * math.pi / 5
        pts.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0)))
    f = bm.faces.new(pts)
    bmesh.ops.extrude_face_region(bm, geom=[f])
    bm.to_mesh(me)
    o = bpy.data.objects.new("star", me)
    bpy.context.scene.collection.objects.link(o)
    for v in o.data.vertices:
        if v.co.z == 0 and False:
            pass
    sol = o.modifiers.new("s", "SOLIDIFY")
    sol.thickness = 0.25
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = 0.06, 3
    o.rotation_euler = (math.radians(70), 0, 0)
    put(o, pbr("#ffc840", 0.7, 0.3, emit="#ffa020", es=0.5))


def app_icon(s):
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.006, 0.018, 1)
    rnd = random.Random(9)
    for k in range(220):
        put(prim("ico_sphere", subdivisions=1, radius=rnd.uniform(0.01, 0.035), location=(rnd.uniform(-7, 7), rnd.uniform(6, 10), rnd.uniform(-6, 7))), pbr("#ffffff", emit="#dde8ff", es=rnd.uniform(3, 12)))
    # planet limb, lower right, with a glowing atmosphere shell behind it
    put(smooth(prim("uv_sphere", radius=5.2, segments=96, ring_count=48, location=(3.2, 5.5, -6.3))), pbr("#1d5aa8", rough=0.7, emit="#103a80", es=0.3))
    skiff((-0.35, -0.4, -0.55), (0.55, 0.05, -0.35), fit=2.3, core=False)
    rock = cosmic("slag", (0.75, 1.1, 1.05), 1.6, rot=(0.3, 0.6, 0.2), es=1.6)
    core = put(smooth(prim("uv_sphere", radius=0.2, location=(0.05, 0.1, 0.25))), pbr("#ffd080", emit="#ff9a30", es=18))
    trail((0.05, 0.1, 0.25), (0.6, 0.9, 0.8), 1.6, "#ff9a40", r=0.19)
    for k in range(12):   # shards flying off the rock
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.8, 0.4), rnd.uniform(-0.6, 1))).normalized()
        p = Vector((0.6, 0.9, 0.9)) + d * rnd.uniform(0.9, 1.4)
        put(prim("ico_sphere", subdivisions=0, radius=rnd.uniform(0.05, 0.13), location=p, rotation=(rnd.uniform(0, 6), rnd.uniform(0, 6), 0)), pbr("#3a2c26", 0.1, 0.8, emit="#ff6a20", es=rnd.uniform(0.5, 4)))
    lt = bpy.data.objects.new("cl", bpy.data.lights.new("cl", "POINT"))
    s.collection.objects.link(lt)
    lt.location, lt.data.energy, lt.data.color = (0.1, 0.2, 0.5), 160, (1, 0.55, 0.2)


ICONS = {"ui-story": i_story, "ui-daily": i_daily, "ui-map": i_map, "ui-workshop": i_workshop, "ui-duo": i_duo,
         "ui-relics": i_relics, "ui-base": i_base, "ui-settings": i_settings, "ui-shop": i_shop,
         "cur-credits": c_credits, "cur-blueprint": c_blueprint, "cur-star": c_stars}

for name, fn in ICONS.items():
    if ONLY and name not in ONLY:
        continue
    s = reset()
    fn(s)
    lights(s)
    frame(s, 256)
    render(s, name)
    print("ICON", name)

if not ONLY or "app-icon" in ONLY:
    s = reset()
    app_icon(s)
    lights(s, key=700, rim=1600, fill=120)
    cam = frame(s, 1024, d=(0.12, -1.0, 0.32), pad=0.62, lens=35, transparent=False)
    cam.location = (0.1, -4.6, 1.1)
    cam.rotation_euler = (Vector((0.15, 0.4, 0.15)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.use_nodes = True
    try:
        tree = s.node_tree
        rl, comp = tree.nodes["Render Layers"], tree.nodes["Composite"]
        g = tree.nodes.new("CompositorNodeGlare")
        g.glare_type, g.quality, g.threshold, g.size = "FOG_GLOW", "HIGH", 0.9, 8
        tree.links.new(rl.outputs[0], g.inputs[0])
        tree.links.new(g.outputs[0], comp.inputs[0])
    except Exception as e:
        print("no glare:", e)
    render(s, "app-icon-1024", fmt="PNG")
    print("ICON app-icon-1024")
