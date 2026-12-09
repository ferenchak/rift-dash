"""Rift Breaker v3: the base screen. A floating platform with seven build pads, and every module at levels 1-3,
all from one isometric camera so the game can lay the sprites on the platform.

Headless:
  Blender -b -P art-src/base/build_base.py -- <out_dir> [platform|icons|<module>]

Writes:
  base-platform.webp      1080x1620, transparent: the rock and deck with empty pads
  <module>-<lv>.webp      512x512, transparent, same scale as the platform
  base-layout.json        for each pad its pixel centre on the platform, and each sprite's anchor
                          (the pixel where the pad centre falls in the sprite). Place a sprite so its anchor
                          lands on the pad centre. Scale both by the same factor.
  icon-<name>.webp        256 px: energy, fuel, chest-common, chest-rare, chest-epic
"""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
ONLY = set(a[1:])
os.makedirs(OUT, exist_ok=True)
MODULES = ["hangar", "storage", "uplink", "foundry", "defence", "missions", "raids"]
# pad centres on the deck (x, y); hangar in the middle, the rest around it
PADS = {"hangar": (0, 0), "storage": (-2.75, 1.45), "uplink": (2.75, 1.45), "foundry": (-2.75, -1.6),
        "defence": (2.75, -1.6), "missions": (0, 3.0), "raids": (0, -3.15)}
VIEW = Vector((1.0, -1.0, 0.95)).normalized()
PW, PH = 1080, 1620
ORTHO = 13.4                 # platform camera width in world units
PPU = PW / ORTHO             # pixels per unit
SP = 512                     # sprite size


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
    s.render.film_transparent = True
    s.render.image_settings.file_format = "WEBP"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.quality = 88
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.06, 0.07, 0.1, 1)
    for nm, loc, col, e in (("key", (-6, -8, 10), (1.0, 0.9, 0.78), 2500), ("rim", (8, 6, 5), (0.45, 0.75, 1.0), 2200),
                            ("fill", (6, -8, 2), (0.7, 0.75, 1.0), 500)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e, col, 6
        lo = bpy.data.objects.new(nm, ld)
        s.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return s


MATS = {}


def M(col, metal=0.3, rough=0.45, emit=None, es=0.0):
    k = (col, metal, rough, emit, es)
    if k in MATS:
        return MATS[k]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    MATS[k] = m
    return m


HULL, DARK, ORANGE, GLASS, LIGHT, GOLD = "#dfe3ea", "#4a5262", "#ff8a30", "#1a2a44", "#7ad8ff", "#e3b95c"


def put(o, m, smooth=False):
    o.data.materials.clear()
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def box(sx, sy, sz, x=0, y=0, z=0, m=None, rz=0, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + sz / 2), rotation=(0, 0, rz))
    o = bpy.context.active_object
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = bevel, 2
    return put(o, m or M(HULL))


def cyl(r, h, x=0, y=0, z=0, m=None, v=32, rot=(0, 0, 0), smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=(x, y, z + (h / 2 if rot == (0, 0, 0) else 0)), rotation=rot)
    return put(bpy.context.active_object, m or M(HULL), smooth)


def sph(r, x=0, y=0, z=0, m=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=32, ring_count=16)
    return put(bpy.context.active_object, m or M(HULL), True)


def cone(r1, r2, h, x=0, y=0, z=0, m=None, rot=(0, 0, 0), v=32):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=h, location=(x, y, z + h / 2), rotation=rot)
    return put(bpy.context.active_object, m or M(HULL), True)


def light(x, y, z, col=LIGHT, r=0.05):
    return sph(r, x, y, z, M(col, emit=col, es=4))


def windows(x, y, z, n, dx, face_y, col=LIGHT):
    for k in range(n):
        box(0.16, 0.03, 0.1, x + (k - (n - 1) / 2) * dx, face_y, z, M(GLASS, emit=col, es=3), bevel=0)


def pad(x=0, y=0):
    cyl(1.25, 0.08, x, y, 0, M(DARK, 0.6, 0.5), v=6, smooth=False)
    for k in range(6):
        a = k * math.pi / 3
        light(x + math.cos(a) * 1.12, y + math.sin(a) * 1.12, 0.1, ORANGE, 0.045)


# ---------------------------------------------------------------- the modules (built on a pad at the origin)
def hangar(lv):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.8, depth=1.7, location=(0, 0, 0.08), rotation=(math.radians(90), 0, 0))
    o = put(bpy.context.active_object, M(HULL), True)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.01], context="VERTS")   # half-cylinder: y is up before rotation
    bm.to_mesh(o.data)
    bm.free()
    box(1.0, 0.04, 0.62, 0, -0.86, 0.08, M(DARK, 0.6, 0.4))                 # door
    for k in range(5):
        box(0.95, 0.045, 0.02, 0, -0.88, 0.16 + k * 0.11, M("#3a4252"), bevel=0)
    box(1.62, 0.05, 0.06, 0, -0.86, 0.72, M(ORANGE, emit=ORANGE, es=0.6), bevel=0)
    if lv >= 2:
        box(0.7, 1.1, 0.55, -1.0, 0.15, 0.08, M(HULL))
        windows(-1.0, 0, 0.38, 3, 0.2, -0.41)
    if lv >= 3:
        cyl(0.04, 1.0, 0.55, 0.5, 0.75, M(DARK))
        light(0.55, 0.5, 1.78, "#ff4040", 0.07)
        cyl(0.5, 0.06, 1.05, -0.65, 0.08, M(DARK, 0.6), v=6, smooth=False)
        cyl(0.07, 0.05, 1.05, -0.65, 0.14, M("#ffffff", emit=ORANGE, es=3), v=16)


def storage(lv):
    cols = ["#c8642a", "#3a7ac8", "#d8d8d8", "#5a9a5a", "#c8a02a", "#8a5ac8"]
    slots = [(-0.4, -0.25, 0), (0.4, -0.25, 0), (-0.4, 0.45, 0), (0.0, 0.1, 0.5)] + ([(0.4, 0.45, 0), (-0.4, -0.25, 0.5)] if lv >= 2 else [])
    for k, (x, y, z) in enumerate(slots):
        box(0.72, 0.58, 0.48, x, y, 0.08 + z, M(cols[k % len(cols)], 0.4, 0.5))
        box(0.74, 0.02, 0.3, x, y - 0.3, 0.17 + z, M(DARK), bevel=0)
    if lv >= 3:
        for x in (-0.55, 0.0, 0.55):
            cyl(0.26, 1.2, x + 0.1, 0.95, 0.08, M(HULL, 0.5))
            sph(0.26, x + 0.1, 0.95, 1.28, M(HULL, 0.5))
            box(0.53, 0.02, 0.06, x + 0.1, 0.68, 0.8, M(ORANGE, emit=ORANGE, es=0.5), bevel=0)


def uplink(lv):
    h = 0.9 + 0.3 * lv
    for dx, dy in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.04, depth=h, location=(dx / 2, dy / 2, 0.08 + h / 2), rotation=(-dy * 0.35, dx * 0.35, 0))
        put(bpy.context.active_object, M(DARK, 0.7))
    box(0.5, 0.5, 0.25, 0, 0, 0.08, M(HULL))
    r = 0.55 + 0.2 * lv
    d = sph(r, 0.1, -0.1, h + 0.25, M("#eef0f4", 0.4, 0.3))
    d.scale = (1, 1, 0.35)
    d.rotation_euler = (math.radians(50), math.radians(-30), 0)
    cyl(0.03, 0.6, 0.1, -0.1, h + 0.25, M(DARK), rot=(math.radians(50), math.radians(-30), 0))
    light(0.1 - 0.2, -0.1 - 0.3, h + 0.6, "#ff5040", 0.06)
    if lv >= 3:
        d2 = sph(0.4, -0.9, 0.5, 0.7, M("#eef0f4", 0.4, 0.3))
        d2.scale = (1, 1, 0.35)
        d2.rotation_euler = (math.radians(55), math.radians(30), 0)
        cyl(0.05, 0.7, -0.9, 0.5, 0.08, M(DARK))


def foundry(lv):
    box(1.4, 1.1, 0.8, 0, 0, 0.08, M("#8a8f98", 0.5, 0.5))
    box(0.6, 0.05, 0.4, -0.2, -0.56, 0.12, M("#2a1a10", emit="#ff6a10", es=4), bevel=0)   # furnace mouth
    cyl(0.16, 1.2, 0.45, 0.25, 0.85, M(DARK, 0.6))
    if lv >= 2:
        cone(0.35, 0.22, 0.45, -0.7, -0.6, 0.08, M(DARK, 0.7))
        cyl(0.22, 0.03, -0.7, -0.6, 0.53, M("#ffb040", emit="#ff7a10", es=6), smooth=True)
    if lv >= 3:
        cyl(0.16, 1.5, -0.1, 0.3, 0.85, M(DARK, 0.6))
        box(0.8, 0.6, 0.5, 0.8, 0.2, 0.08, M("#8a8f98", 0.5, 0.5))
        windows(0.8, 0, 0.32, 2, 0.25, -0.11, "#ff8a30")
    for x in (0.45,) + ((-0.1,) if lv >= 3 else ()):
        sph(0.12, x, 0.25 if x > 0 else 0.3, 2.15 if x > 0 else 2.45, M("#9aa0a8", 0, 0.9, emit="#5a5a60", es=0.2))


def defence(lv):
    cyl(0.6, 0.35, 0, 0, 0.08, M(DARK, 0.6), v=8, smooth=False)
    cyl(0.42, 0.3, 0, 0, 0.43, M(HULL))
    head = box(0.8, 0.6, 0.38, 0, 0.05, 0.73, M(HULL))
    n = 1 if lv == 1 else 2
    for k in range(n):
        x = 0 if n == 1 else (k - 0.5) * 0.3
        cyl(0.06, 1.1, x, -0.75, 0.92, M(DARK, 0.7), rot=(math.radians(90), 0, 0))
        cyl(0.08, 0.06, x, -1.3, 0.92, M("#ffffff", emit=ORANGE, es=4), rot=(math.radians(90), 0, 0))
    box(0.5, 0.03, 0.08, 0, -0.26, 0.95, M(GLASS, emit=LIGHT, es=3), bevel=0)
    if lv >= 3:
        for k in range(6):
            a = k * math.pi / 3 + 0.3
            cyl(0.05, 0.55, math.cos(a) * 1.0, math.sin(a) * 1.0, 0.08, M(DARK, 0.7))
            light(math.cos(a) * 1.0, math.sin(a) * 1.0, 0.68, "#5ae8ff", 0.08)


def missions(lv):
    floors = lv + 1
    for f in range(floors):
        r = 0.55 - f * 0.06
        cyl(r, 0.42, 0, 0, 0.08 + f * 0.44, M(HULL), v=8, smooth=False)
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            if math.sin(a) < 0.2:
                box(0.18, 0.03, 0.18, math.cos(a) * (r - 0.02), math.sin(a) * (r - 0.02), 0.2 + f * 0.44, M(GLASS, emit=LIGHT, es=2.5), rz=a + math.pi / 2, bevel=0)
    top = 0.08 + floors * 0.44
    cyl(0.62, 0.08, 0, 0, top, M(ORANGE, 0.3, 0.4, emit=ORANGE, es=0.4), v=8, smooth=False)
    cyl(0.03, 0.7, 0, 0, top + 0.08, M(DARK))
    light(0, 0, top + 0.8, "#ff4040", 0.06)


def raids(lv):
    box(1.6, 0.5, 0.3, 0, 0.3, 0.08, M(HULL))
    for k in range(lv):
        x = (k - (lv - 1) / 2) * 0.75
        box(0.14, 0.9, 0.1, x, -0.35, 0.3, M(DARK, 0.6), bevel=0.02)
        # a small docked skiff: wedge
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.32, radius2=0, depth=0.12, location=(x, -0.85, 0.42), rotation=(0, 0, math.radians(-90)))
        o = put(bpy.context.active_object, M(HULL, 0.4, 0.4))
        o.scale = (1.0, 1.6, 1)
        light(x, -0.6, 0.5, ORANGE, 0.05)
    windows(0, 0.04, 0.22, 4, 0.3, 0.04)


BUILD = {"hangar": hangar, "storage": storage, "uplink": uplink, "foundry": foundry, "defence": defence, "missions": missions, "raids": raids}


def platform():
    rnd = random.Random(2)
    # the rock underneath
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=4.9, location=(0, 0, -2.4))
    r = bpy.context.active_object
    r.scale = (1.15, 1.05, 0.62)
    bm = bmesh.new()
    bm.from_mesh(r.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.0], context="VERTS")   # cut flat at the deck
    bm.to_mesh(r.data)
    bm.free()
    t = bpy.data.textures.new("d", "CLOUDS")
    t.noise_scale, t.noise_depth = 0.9, 3
    md = r.modifiers.new("d", "DISPLACE")
    md.texture, md.strength = t, 0.7
    put(r, M("#6a5a4c", 0.0, 0.9), True)
    # deck: a big octagon with a rim, and the pads
    cyl(4.6, 0.25, 0, 0, -0.25, M("#3a4250", 0.6, 0.5), v=8, smooth=False)
    cyl(4.5, 0.04, 0, 0, 0.0, M("#58606e", 0.5, 0.5), v=8, smooth=False)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        light(math.cos(a) * 4.5, math.sin(a) * 4.5, 0.05, ORANGE, 0.09)
    for name, (x, y) in PADS.items():
        pad(x, y)
    # walkways from the hangar to each pad
    for name, (x, y) in PADS.items():
        if name == "hangar":
            continue
        L = math.hypot(x, y)
        box(L - 2.4, 0.35, 0.03, x / 2, y / 2, 0.02, M("#4a5260", 0.5, 0.5), rz=math.atan2(y, x), bevel=0)
    # loose rocks floating around
    for k in range(10):
        a = rnd.uniform(0, 6.283)
        rr = rnd.uniform(5.0, 6.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rnd.uniform(0.15, 0.45), location=(math.cos(a) * rr, math.sin(a) * rr, rnd.uniform(-2.5, 1.0)))
        put(bpy.context.active_object, M("#6a5a4c", 0, 0.9))


def camera(s, target, ortho, w, h):
    cd = bpy.data.cameras.new("c")
    cd.type, cd.ortho_scale = "ORTHO", ortho
    cam = bpy.data.objects.new("c", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    cam.location = Vector(target) + VIEW * 40
    cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = w, h
    cd.clip_end = 200
    bpy.context.view_layer.update()   # so matrix_world is current for world_to_camera_view
    return cam


def px(s, cam, p):
    v = world_to_camera_view(s, cam, Vector(p))
    return [round(v.x * s.render.resolution_x, 1), round((1 - v.y) * s.render.resolution_y, 1)]


layout_path = os.path.join(OUT, "base-layout.json")
layout = json.load(open(layout_path)) if os.path.exists(layout_path) else {}
layout.update({"platform": {"file": "base-platform.webp", "size": [PW, PH]}, "pixels_per_unit": PPU})

if not ONLY or "platform" in ONLY:
    s = reset()
    platform()
    cam = camera(s, (0, 0, -1.4), ORTHO, PW, PH)
    layout["pads"] = {k: px(s, cam, (x, y, 0)) for k, (x, y) in PADS.items()}
    s.render.filepath = os.path.join(OUT, "base-platform.webp")
    bpy.ops.render.render(write_still=True)
    print("BASE platform")

layout.setdefault("sprites", {})
for name in MODULES:
    if ONLY and name not in ONLY:
        continue
    for lv in (1, 2, 3):
        s = reset()
        MATS.clear()
        BUILD[name](lv)
        cam = camera(s, (0, 0, 0.9), SP / PPU, SP, SP)   # same pixels per unit as the platform
        layout["sprites"]["%s-%d" % (name, lv)] = {"file": "%s-%d.webp" % (name, lv), "size": [SP, SP], "anchor": px(s, cam, (0, 0, 0))}
        s.render.filepath = os.path.join(OUT, "%s-%d.webp" % (name, lv))
        bpy.ops.render.render(write_still=True)
        print("BASE", name, lv)

json.dump(layout, open(layout_path, "w"), indent=1)


# ---------------------------------------------------------------- icons
def icon(name, build):
    s = reset()
    MATS.clear()
    build()
    s.render.resolution_x = s.render.resolution_y = 256
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in s.objects if o.type == "MESH" for c in o.bound_box]
    ctr = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    rad = max((p - ctr).length for p in pts)
    camera(s, ctr, rad * 2.1, 256, 256)
    s.camera.location = ctr + Vector((0.5, -1.0, 0.55)).normalized() * 40
    s.camera.rotation_euler = (-Vector((0.5, -1.0, 0.55))).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = os.path.join(OUT, "icon-%s.webp" % name)
    bpy.ops.render.render(write_still=True)
    print("ICON", name)


def i_energy():   # a battery cell with a lightning bolt
    cyl(0.55, 1.5, 0, 0, 0, M("#2a3040", 0.6, 0.3), v=48)
    cyl(0.5, 1.2, 0, 0, 0.15, M("#5aff9a", 0, 0.3, emit="#30e070", es=2.5), v=48)
    cyl(0.22, 0.18, 0, 0, 1.5, M("#c8ced6", 0.9, 0.3))
    me = bpy.data.meshes.new("bolt")
    pts = [(0.12, 0.62), (-0.28, 0.0), (-0.02, 0.0), (-0.14, -0.62), (0.28, 0.08), (0.02, 0.08)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, y)) for x, y in pts]
    bm.faces.new(vs)
    bm.to_mesh(me)
    o = bpy.data.objects.new("bolt", me)
    bpy.context.scene.collection.objects.link(o)
    o.location = (0, -0.56, 0.75)
    so = o.modifiers.new("s", "SOLIDIFY")
    so.thickness = 0.08
    put(o, M("#ffffff", emit="#fff6c0", es=4))


def i_fuel():
    cyl(0.4, 1.1, 0, 0, 0, M("#3a7ac8", 0.5, 0.35), v=32)
    sph(0.4, 0, 0, 1.1, M("#3a7ac8", 0.5, 0.35))
    sph(0.4, 0, 0, 0.0, M("#3a7ac8", 0.5, 0.35))
    for z in (0.25, 0.85):
        cyl(0.42, 0.08, 0, 0, z, M(DARK, 0.7))
    box(0.3, 0.03, 0.4, 0, -0.41, 0.35, M(GLASS, emit=LIGHT, es=3), bevel=0)


def chest(col, trim, glow):
    def f():
        box(1.6, 1.0, 0.75, 0, 0, 0, M(col, 0.3, 0.5), bevel=0.06)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.6, location=(0, 0, 0.75), rotation=(0, math.radians(90), 0))
        o = put(bpy.context.active_object, M(col, 0.3, 0.5), True)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.01], context="VERTS")   # half-cylinder lid
        bm.to_mesh(o.data)
        bm.free()
        for x in (-0.6, 0.6):
            box(0.14, 1.04, 0.78, x, 0, 0, M(trim, 0.9, 0.3), bevel=0.02)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.51, minor_radius=0.05, location=(x, 0, 0.75), rotation=(0, math.radians(90), 0))
            put(bpy.context.active_object, M(trim, 0.9, 0.3), True)
        box(0.3, 0.08, 0.3, 0, -0.52, 0.55, M(trim, 0.9, 0.3))
        box(1.4, 0.02, 0.04, 0, -0.51, 0.74, M("#ffffff", emit=glow, es=6), bevel=0)
    return f


if not ONLY or "icons" in ONLY:
    icon("energy", i_energy)
    icon("fuel", i_fuel)
    icon("chest-common", chest("#7a6a58", "#9aa4b0", "#7ad8ff"))
    icon("chest-rare", chest("#2a4a9a", "#e3b95c", "#7ab0ff"))
    icon("chest-epic", chest("#5a2a8a", "#ffc84a", "#d080ff"))
