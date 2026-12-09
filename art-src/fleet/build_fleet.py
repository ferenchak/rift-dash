"""Rift Breaker v5 fleet art (Blender only): five ships with their own silhouettes and colours, the four chests,
and the derelict probe from the story.

  Blender -b -P art-src/fleet/build_fleet.py -- <repo public dir> [ids]

ids: interceptor hauler miner cutter long  chest-common chest-rare chest-epic chest-legendary  probe

Ships: nose +X, width along Y, about 2 units long (same frame as the v3 ships the game loads from models/ships/<id>.glb).
  interceptor  slim white dart, swept red wings, twin tail fins, one engine
  hauler       wide boxy truck: yellow cab, grey and yellow containers on a chassis, four engines
  miner        heavy orange hull, big drill on the nose, two drill arms, hazard stripes
  cutter       icy blue knife hull, forward-swept blades with glowing edges, radiator fins, cyan jets
  long         long-range: thin teal spine, command pod, white tanks, dish and a long antenna
  -> models/ships/<id>.glb, art/ships/ship-<id>.webp (512, 3/4), art/ships/ship-<id>-top.webp (512, top)
Chests: gold trim, glowing lock, tier colours (common steel blue, rare teal, epic violet, legendary gold)
  -> models/chests/chest-<tier>.glb, art/chests/chest-<tier>.webp (256), art/base/icon-chest-<tier>.webp,
     art/icons/chest-legendary.webp
Probe: hexagonal gold-foil bus, white high-gain dish, RTG boom, magnetometer boom, the stamped plate, frost, a
  cyan status light. -> models/meteors/m-key-ice.glb and models/meteors/play/m-key-ice.glb (about 2 units),
  art/meteors/m-key-ice.webp (256), art/story/probe.webp (1024, for the story scene)
Run `gltf-transform optimize <glb> <glb> --compress meshopt` on the GLBs afterwards.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
PUB = a[0]
ONLY = set(a[1:])
for d in ("models/ships", "models/chests", "models/meteors/play", "art/ships", "art/chests", "art/base", "art/icons", "art/meteors", "art/story"):
    os.makedirs(os.path.join(PUB, d), exist_ok=True)


# ---------------------------------------------------------------- helpers
def side(pts, w, m, bevel=0.3, y=0.0):
    """Side profile (x, z) extruded across the width (-w..w)."""
    o = prism(pts, -w, w, m, bevel=bevel)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location.y = y
    return o


def top(pts, z0, z1, m, bevel=0.1, mirror=True):
    out = [prism(pts, z0, z1, m, bevel=bevel)]
    if mirror:
        out.append(prism([(x, -y) for x, y in pts], z0, z1, m, bevel=bevel))
    return out


def ball(r, loc, m, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.scale = scale
    track(o, m, smooth=True)
    return o


def ring(R, r, loc, m, rot=(0, 0, 0), seg=48, half=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=12, location=loc, rotation=rot)
    o = bpy.context.active_object
    if half:   # keep only the half where local axis half[0] has sign half[1]
        bm = bmesh.new(); bm.from_mesh(o.data)
        ax, sg = half
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co[ax] * sg < -0.001], context="VERTS")
        bm.to_mesh(o.data); bm.free()
    track(o, m, smooth=True)
    return o




def light(x, y, z, m, r=0.18):
    ball(r, (x, y, z), m, seg=16)


def paint(name, col, metal=0.25, rough=0.35):
    return M(name, col, metal, rough, coat=0.6)


def export(obj, path, scale):
    obj.scale = (scale,) * 3
    for x in bpy.context.view_layer.objects:
        x.select_set(x is obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True)


def rig(rad, ctr, key=1.0, bg=(0.02, 0.025, 0.04)):
    """Warm key from front-left, strong cool rim from behind-right, dim cool fill from below."""
    s = bpy.context.scene
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    for nm, d, col, e, size in (("key", (-0.7, -1.0, 1.0), (1.0, 0.82, 0.62), 600, 3), ("rim", (1.0, 1.1, 0.7), (0.42, 0.7, 1.0), 1500, 2),
                                ("fill", (0.6, -0.8, -0.6), (0.55, 0.65, 1.0), 110, 4), ("top", (0, 0, 1), (0.9, 0.92, 1.0), 120, 5)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e * key * rad * rad, col, size * rad
        lo = bpy.data.objects.new(nm, ld); s.collection.objects.link(lo)
        lo.location = Vector(ctr) + Vector(d).normalized() * rad * 4
        lo.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()




def ao_on():
    s = bpy.context.scene.eevee
    for k, v in (("use_gtao", True), ("gtao_distance", 0.6), ("use_raytracing", True), ("use_shadows", True)):
        try:
            setattr(s, k, v)
        except Exception:
            pass


def shoot(obj, path, d, size, pad=1.05, lens=50, fmt="WEBP", key=1.0, rad_override=None):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr, rad = (lo + hi) / 2, (hi - lo).length / 2
    if rad_override:
        rad = rad_override
    for o in [o for o in bpy.context.scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    rig(rad, ctr, key)
    cam = camera(lens)
    aim(cam, ctr, d, rad * pad / math.tan(cam.data.angle / 2))
    cam.data.clip_start, cam.data.clip_end = rad * 0.05, rad * 50
    eevee((size, size), samples=64, transparent=True, fmt=fmt)
    ao_on() if os.environ.get("FLEET_AO", "1") == "1" else None
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- ships: one toy set (modelled ~20 long, exported at 0.1)
# Shared rules: bevel BEV everywhere, a warm orange trim on every ship, teal glowing engines with a soft plume,
# dark graphite structure, chunky proportions (hull height about a fifth of the length).
BEV = 0.35
TRIM = lambda: M("trim", "#ff8a3a", 0.3, 0.35, coat=0.5)
JET = lambda: M("jet", "#7ff8ee", 0.0, 0.3, "#4fd6c8", 9)
PLUME = lambda: M("plume", "#5fe8dc", 0.0, 0.6, "#4fd6c8", 2.2)
NAV_G, NAV_R = (lambda: M("nav-g", "#9fffe8", 0, 0.3, "#4fd6c8", 7)), (lambda: M("nav-r", "#ff8090", 0, 0.3, "#ff3050", 7))


def engine(x, y, z, r, L, shell):
    cyl(r, L, x, y, z, shell, axis="X", v=32, bevel=BEV * 0.4)
    cyl(r * 1.1, L * 0.16, x + L * 0.28, y, z, TRIM(), axis="X", v=32)
    cyl(r * 0.9, L * 0.32, x - L * 0.62, y, z, MET(), axis="X", v=32, r2=r * 1.08)
    cyl(r * 0.82, 0.08, x - L * 0.79, y, z, JET(), axis="X", v=32)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r * 0.78, radius2=0, depth=r * 3.2,
                                    location=(x - L * 0.8 - r * 1.6, y, z), rotation=(0, -math.pi / 2, 0))
    track(bpy.context.active_object, PLUME(), smooth=True)


def navs(x, y, z, r=0.28):
    light(x, y, z, NAV_G(), r)
    light(x, -y, z, NAV_R(), r)


def skiff():
    hull, deck = paint("sk-hull", "#8796ac", 0.4), paint("sk-deck", "#c9d2dc", 0.2)
    top([(0, 11), (-9, 11), (-15, 7), (-19, 0)], -1.6, 2.4, hull, BEV, mirror=False)
    top([(0, -11), (-9, -11), (-15, -7), (-19, 0)], -1.6, 2.4, hull, BEV, mirror=False)
    top([(0, 11), (0, -11), (-19, 0)], -1.6, 2.4, hull, BEV, mirror=False)
    top([(-1, 9.5), (-8.5, 9.5), (-13.5, 6), (-13.5, -6), (-8.5, -9.5), (-1, -9.5)], 2.0, 2.9, deck, BEV)
    box(1.2, 21.5, 1.4, 0.2, 0, 2.2, AMB(), bevel=0.2)                                   # the striking strip
    ball(1, (-8.5, 0, 3.0), GLS(), scale=(4.2, 3.6, 2.2))                                  # canopy
    ring(3.8, 0.35, (-8.5, 0, 2.9), TRIM(), rot=(0, 0, 0), seg=48)
    for s in (-1, 1):
        w = top([(0, 10), (0, 21), (-4, 22.5), (-9.5, 19.5), (-12.5, 10)], -1.0, 1.4, hull, BEV, mirror=False)[0]
        if s < 0:
            w.scale.y = -1
        w.rotation_euler = (s * -0.2, 0, 0)
        box(0.9, 10.5, 1.1, 0.0, s * 15.8, 1.5 - 1.1, AMB(), bevel=0.15, rot=(s * -0.2, 0, 0))
        box(6, 0.6, 0.6, -6, s * 10.6, 2.0, TRIM(), bevel=0.15)
        engine(-6.5, s * 21.2, -1.2, 2.3, 13, paint("sk-pod", "#4a5668", 0.6))
        navs(1.0, 22.5, -1.6, 0.45) if s > 0 else None
    return finish("skiff")


def interceptor():
    white, red = paint("int-white", "#eef1f4", 0.1), paint("int-red", "#d8263a")
    side([(10.5, 0.2), (5, 1.8), (-2, 2.4), (-8.5, 2.0), (-9.5, 1.0), (-9.5, -1.4), (-4, -1.8), (6, -0.9)], 1.9, white, BEV)
    side([(10.6, 0.2), (8.2, 0.95), (8.2, -0.55)], 1.95, red, BEV * 0.5)
    ball(1, (2.6, 0, 1.9), GLS(), scale=(3.0, 1.15, 1.0))
    top([(2.5, 1.6), (-5.0, 8.0), (-8.0, 8.0), (-7.2, 1.6)], -0.45, 0.45, red, BEV)
    top([(-4.2, 6.2), (-5.2, 8.1), (-8.0, 8.1), (-7.6, 6.2)], -0.5, 0.5, white, BEV * 0.6)
    top([(6.5, 1.5), (3.0, 3.2), (1.8, 3.2), (2.6, 1.5)], -0.3, 0.3, red, BEV * 0.6)
    for s in (-1, 1):
        f = side([(-5.5, 1.6), (-9.0, 5.2), (-10.6, 5.2), (-10.0, 1.6)], 0.32, red, BEV * 0.6, y=s * 1.4)
        f.rotation_euler = (math.pi / 2 - s * 0.28, 0, 0)
        box(8, 0.25, 0.45, 1.0, s * 1.95, 0.4, TRIM(), bevel=0.1)
    navs(-7.2, 8.15, 0)
    engine(-9.0, 0, 0, 1.5, 2.8, MET())
    return finish("interceptor")


def hauler():
    yel, grey = paint("hau-yellow", "#f2b51e"), paint("hau-grey", "#7c8590", 0.4)
    box(4.8, 6.0, 4.2, 7.2, 0, 0.9, yel, bevel=BEV * 1.6)
    box(0.5, 4.6, 1.5, 9.65, 0, 1.75, GLS(), bevel=0.2, rot=(0, math.radians(-22), 0))
    box(0.8, 6.2, 0.8, 9.6, 0, -0.9, TRIM(), bevel=BEV * 0.6)
    box(15, 6.6, 1.3, -1.8, 0, -1.6, GRA(), bevel=BEV)
    for i, x in enumerate((2.6, -1.4, -5.4)):
        c = grey if i % 2 == 0 else yel
        box(3.7, 7.0, 3.6, x, 0, 0.9, c, bevel=BEV)
        for yy in (-3.55, 3.55):
            for dx in (-1.1, 0, 1.1):
                box(0.3, 0.2, 3.0, x + dx, yy, 0.9, GRA(), bevel=0.08)
        box(3.7, 7.1, 0.35, x, 0, 2.6, TRIM(), bevel=0.1)
    for y in (-2.4, 2.4):
        for z in (1.2, -0.9):
            engine(-9.8, y, z, 1.0, 2.4, grey)
    navs(9.5, 3.1, 2.4)
    return finish("hauler")


def miner():
    org, dark = paint("min-orange", "#e8731e", 0.3), M("min-steel", "#4c5562", 0.8, 0.38)
    drillm = M("min-drill", "#c8d0da", 0.95, 0.22)
    side([(6, 2.2), (0, 2.8), (-7, 2.6), (-8.6, 1.6), (-8.6, -1.8), (-5, -2.4), (5, -2.2)], 3.2, org, BEV * 1.4)
    box(4.6, 3.8, 1.6, -1.5, 0, 3.1, dark, bevel=BEV)
    box(1.4, 3.2, 1.0, 0.6, 0, 3.3, GLS(), bevel=0.25)
    box(13, 6.8, 0.5, -1, 0, -0.3, dark, bevel=0.15)                                       # graphite belt
    cyl(2.4, 1.3, 6.4, 0, 0, TRIM(), axis="X", v=40, bevel=0.1)
    cyl(2.1, 5.4, 9.6, 0, 0, drillm, axis="X", v=40, r2=0.2)
    for k in range(6):
        t = k / 6
        ring(2.05 - 1.75 * t, 0.16, (7.2 + t * 4.8, 0, 0), dark, rot=(0, math.pi / 2, 0), seg=32)
    for s in (-1, 1):
        box(6, 1.3, 1.3, 4.5, s * 3.8, -0.9, dark, bevel=BEV * 0.6, rot=(0, 0, s * math.radians(-6)))
        cyl(1.0, 0.9, 7.6, s * 4.15, -0.9, TRIM(), axis="X", v=24)
        cyl(0.9, 2.6, 9.3, s * 4.15, -0.9, drillm, axis="X", v=24, r2=0.1)
        for k in range(5):
            box(0.7, 0.12, 1.8, 3 - k * 1.3, s * 3.22, 0.3, BLK() if k % 2 else M("min-yel", "#f6c41e", 0.1, 0.4), bevel=0.05, rot=(0, math.radians(30), 0))
        engine(-9.3, s * 1.6, 0.2, 1.35, 2.8, dark)
    navs(5.5, 3.25, 1.9)
    return finish("miner")


def cutter():
    ice = M("cut-ice", "#5ea8dc", 0.45, 0.22, coat=0.8)
    blade = M("cut-blade", "#e4f4ff", 0.95, 0.12)
    edge = M("cut-edge", "#9ff8ff", 0.0, 0.2, "#6ff0ff", 4)
    side([(11, 0.1), (4, 1.6), (-6, 2.1), (-8, 1.2), (-8, -1.4), (-3, -1.8), (6, -0.8)], 2.1, ice, BEV)
    ball(1, (3.4, 0, 1.5), GLS(), scale=(2.8, 1.1, 0.9))
    top([(-3.5, 1.9), (4.2, 7.4), (5.6, 7.4), (-0.8, 1.9)], -0.32, 0.32, blade, BEV * 0.6)
    top([(5.6, 7.4), (6.2, 7.6), (0.4, 1.9), (-0.6, 1.9)], -0.36, 0.36, edge, 0.05)
    for k in range(4):
        box(1.6, 0.3, 1.6, -2.5 - k * 1.15, 0, 2.5, M("cut-fin", "#bfe8ff", 0.3, 0.3, "#5fd8ff", 0.8), bevel=0.1)
    for s in (-1, 1):
        box(7, 0.25, 0.45, 0.5, s * 2.1, 0.2, TRIM(), bevel=0.1)
        engine(-8.2, s * 1.2, -0.1, 0.95, 2.3, ice)
    navs(5.3, 7.5, 0, 0.3)
    return finish("cutter")


def long_range():
    teal, white = paint("lr-teal", "#1fa39a"), CER()
    cyl(0.9, 17, -0.5, 0, 0, GRA(), axis="X", v=24)
    ball(1, (8.4, 0, 0), teal, scale=(3.0, 2.2, 1.9))
    ring(2.22, 0.18, (8.6, 0, 0), GLS(), rot=(0, math.pi / 2, 0), seg=48)
    cyl(0.12, 5.0, 13.6, 0, 0.3, MET(), axis="X", v=8)
    light(16.2, 0, 0.3, NAV_R(), 0.22)
    for x in (3.6, 0.2, -3.2):
        cyl(1.9, 2.7, x, 0, 0, white, axis="X", v=40, bevel=BEV)
        cyl(1.96, 0.45, x, 0, 0, TRIM(), axis="X", v=40)
    cyl(0.16, 2.6, -1.6, 0, 2.6, MET(), axis="Z", v=8)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, location=(-1.6, 0, 5.8), segments=40, ring_count=20)
    dish = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(dish.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -1.05], context="VERTS")
    bm.to_mesh(dish.data); bm.free()
    dish.rotation_euler = (0, math.radians(-30), 0)
    sol = dish.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.12
    track(dish, white, smooth=True)
    cyl(0.1, 1.4, -1.6, 0, 4.6, MET(), axis="Z", v=8)
    for s in (-1, 1):
        box(2.6, 5.2, 0.16, -5.4, s * 3.9, 0, M("lr-solar", "#1c3a66", 0.6, 0.25, "#2a5aa0", 0.15), bevel=0.04)
        box(0.3, 1.6, 0.3, -5.4, s * 1.2, 0, TRIM(), bevel=0.05)
    navs(-5.4, 6.5, 0, 0.22)
    box(2.4, 3.6, 2.6, -8.6, 0, 0, teal, bevel=BEV)
    for y, z in ((0, 0.8), (-0.95, -0.6), (0.95, -0.6)):
        engine(-10.4, y, z, 0.7, 1.8, MET())
    return finish("long")


SHIPS = {"skiff": skiff, "interceptor": interceptor, "hauler": hauler, "miner": miner, "cutter": cutter, "long": long_range}

for k, fn in SHIPS.items():
    if ONLY and k not in ONLY:
        continue
    reset()
    o = fn()
    export(o, os.path.join(PUB, "models/ships", k + ".glb"), 0.1)
    shoot(o, os.path.join(PUB, "art/ships", "ship-%s.webp" % k), (0.55, -1.0, 0.55), 512, pad=0.95)
    shoot(o, os.path.join(PUB, "art/ships", "ship-%s-top.webp" % k), (0.0, -0.05, 1.0), 512, pad=0.95)
    print("FLEET", k, len(o.data.polygons))


# ---------------------------------------------------------------- chests: rarity grows in size, trim and sparkle
# tier: body colour, trim colour, lock glow, size, extras
TIERS = {"common": ("#5a7da6", "#a8b4c2", "#8fd0ff", 0.82, 0), "rare": ("#13a39a", "#ffc848", "#6ff8e8", 0.94, 1),
         "epic": ("#7a3ad0", "#ffc848", "#e090ff", 1.08, 2), "legendary": ("#f2b21e", "#fff2d0", "#fff0a0", 1.25, 3)}


def crystal(loc, h, r, m, tilt=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0, depth=h, location=loc, rotation=tilt)
    o = bpy.context.active_object
    track(o, m)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r, radius2=0, depth=h * 0.35, location=loc, rotation=(tilt[0] + math.pi, tilt[1], tilt[2]))
    track(bpy.context.active_object, m)


def chest(tier):
    col, trimc, glow, size, lv = TIERS[tier]
    body = paint("ch-body-" + tier, col, 0.85 if tier == "legendary" else 0.35, 0.3)
    trim = M("ch-trim-" + tier, trimc, 0.95 if lv else 0.8, 0.25 if lv else 0.4)
    lit = M("ch-glow-" + tier, glow, 0.0, 0.3, glow, 2.5 + lv)
    gem = M("ch-gem-" + tier, glow, 0.1, 0.05, glow, 0.5 + lv * 0.25, coat=1.0)
    box(1.6, 1.0, 0.72, 0, 0, 0.36, body, bevel=0.07)
    lid = prism([(math.cos(k * math.pi / 32) * 0.5, math.sin(k * math.pi / 32) * 0.5) for k in range(33)], -0.8, 0.8, body, bevel=0.04)
    lid.rotation_euler = (math.pi / 2, 0, math.pi / 2); lid.location.z = 0.76
    for p_ in lid.data.polygons:
        p_.use_smooth = True
    box(1.62, 1.02, 0.05, 0, 0, 0.74, lit, bevel=0.0)
    bands = (-0.62, 0.62) if lv == 0 else (-0.62, 0.0, 0.62)
    for x in bands:
        box(0.14, 1.05, 0.72, x, 0, 0.36, trim, bevel=0.02)
        ring(0.51, 0.05 + 0.01 * lv, (x, 0, 0.76), trim, rot=(0, math.pi / 2, 0), seg=48, half=(0, -1))
    if lv >= 1:
        for x in (-0.8, 0.8):
            for y in (-0.5, 0.5):
                box(0.16, 0.16, 0.74, x, y, 0.37, trim, bevel=0.04)
    box(0.42, 0.08, 0.46, 0, -0.53, 0.66, trim, bevel=0.04)
    star = prism([(math.cos(math.pi / 2 + k * math.pi / 5) * (0.15 if k % 2 == 0 else 0.065),
                   math.sin(math.pi / 2 + k * math.pi / 5) * (0.15 if k % 2 == 0 else 0.065)) for k in range(10)], 0, 0.05, lit, bevel=0.0)
    star.rotation_euler = (math.pi / 2, 0, 0); star.location = (0, -0.565, 0.68)
    if lv >= 1:                                                                                # crystal inlay on the lid front
        crystal((0, -0.42, 1.05), 0.34, 0.11, gem, tilt=(math.radians(-60), 0, 0))
    if lv >= 2:                                                                                # crystals on the lid and corners
        for x, h in ((-0.35, 0.32), (0.35, 0.3), (0.0, 0.42)):
            crystal((x, 0.05, 1.22 + h * 0.3), h, 0.09, gem, tilt=(0, math.radians(x * 30), 0))
        for x in (-0.8, 0.8):
            crystal((x, -0.5, 0.82), 0.22, 0.07, gem)
    if lv >= 3:                                                                                # horns, gems on the bands, a halo
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.1, radius2=0.0, depth=0.6, location=(s * 0.86, 0, 1.2), rotation=(0, s * math.radians(35), 0))
            track(bpy.context.active_object, trim, smooth=True)
        for x in (-0.62, 0.62):
            ball(0.07, (x, -0.53, 0.36), M("ch-ruby", "#ff3050", 0.1, 0.05, "#ff2040", 1.5, coat=1.0), seg=16)
            ball(0.06, (x, -0.36, 1.12), M("ch-sapph", "#4080ff", 0.1, 0.05, "#3060ff", 1.5, coat=1.0), seg=16)
        ring(0.95, 0.03, (0, 0.2, 0.75), M("ch-halo", "#ffd860", 0, 0.3, "#ffc840", 2.5), rot=(math.pi / 2, 0, 0), seg=64)
    return finish("chest-" + tier)


for t in TIERS:
    k = "chest-" + t
    if ONLY and k not in ONLY:
        continue
    reset()
    o = chest(t)
    export(o, os.path.join(PUB, "models/chests", k + ".glb"), TIERS[t][3])
    # same camera for every tier, so the size step reads on the shelf (legendary fills the frame)
    for path in [os.path.join(PUB, "art/chests", k + ".webp"), os.path.join(PUB, "art/base", "icon-" + k + ".webp")] + \
            ([os.path.join(PUB, "art/icons", "chest-legendary.webp")] if t == "legendary" else []):
        shoot(o, path, (0.45, -1.0, 0.6), 256, pad=1.0, key=0.8, rad_override=1.25 * 1.4)
    print("FLEET", k, len(o.data.polygons))


# ---------------------------------------------------------------- derelict probe
def probe():
    foil = M("pr-foil", "#c99a38", 0.95, 0.38)
    foil2 = M("pr-foil2", "#a87a28", 0.9, 0.5)
    white, frost = M("pr-white", "#e8ecf0", 0.05, 0.4), M("pr-frost", "#e8f6ff", 0.0, 0.6, alpha=0.85)
    dark, rtg = M("pr-dark", "#2a2e36", 0.6, 0.45), M("pr-rtg", "#3a3e46", 0.7, 0.5)
    dishglow = M("pr-dishglow", "#7ff8ee", 0.0, 0.3, "#4fd6c8", 5)
    cyl(1.0, 0.9, 0, 0, 0, foil, axis="Z", v=6, bevel=0.05)
    for k in range(6):
        ang = k * math.pi / 3 + math.pi / 6
        box(0.62, 0.03, 0.6, math.cos(ang) * 0.86, math.sin(ang) * 0.86, 0, foil2, bevel=0.02, rot=(0.05 * (k % 2), 0.04, ang + math.pi / 2))
        for j in range(3):                                                                     # louvres
            box(0.4, 0.035, 0.05, math.cos(ang) * 0.885, math.sin(ang) * 0.885, -0.18 + j * 0.12, dark, bevel=0.0, rot=(0, 0, ang + math.pi / 2))
    cyl(1.04, 0.08, 0, 0, 0.47, dark, axis="Z", v=6)                                           # top and bottom deck rims
    cyl(1.04, 0.08, 0, 0, -0.47, dark, axis="Z", v=6)
    cyl(0.25, 0.4, 0, 0, 0.62, MET(), axis="Z", v=16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(0, 0, 2.95), segments=48, ring_count=24)
    dish = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(dish.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -1.4], context="VERTS")
    bm.to_mesh(dish.data); bm.free()
    sol = dish.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.06
    track(dish, white, smooth=True)
    ring(1.7, 0.05, (0, 0, 1.55), MET(), seg=48)
    ring(1.62, 0.025, (0, 0, 1.58), dishglow, seg=64)                                          # glowing inner rim
    ring(0.6, 0.02, (0, 0, 0.92), dishglow, seg=48)
    for k in range(12):                                                                        # ribs on the back of the dish
        ang = k * math.pi / 6
        box(1.25, 0.04, 0.06, math.cos(ang) * 1.0, math.sin(ang) * 1.0, 1.08, MET(), bevel=0.0, rot=(0, math.radians(-38), ang))
    for k in range(3):
        ang = k * 2 * math.pi / 3
        p0, p1 = Vector((math.cos(ang) * 1.3, math.sin(ang) * 1.3, 1.4)), Vector((0, 0, 2.6))
        mid, dv = (p0 + p1) / 2, p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=dv.length, location=mid)
        st = bpy.context.active_object
        st.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
        track(st, MET())
    cyl(0.12, 0.4, 0, 0, 2.7, foil, axis="Z", v=16, r2=0.06)
    ball(0.07, (0, 0, 2.48), dishglow, seg=16)                                                 # glowing feed
    cyl(0.05, 2.0, -1.8, 0.4, -0.1, MET(), axis="X", v=8)
    cyl(0.26, 0.9, -3.0, 0.4, -0.1, rtg, axis="X", v=24)
    for k in range(6):
        ang = k * math.pi / 3
        box(0.8, 0.03, 0.5, -3.0, 0.4 + math.cos(ang) * 0.3, -0.1 + math.sin(ang) * 0.3, rtg, bevel=0.01, rot=(ang, 0, 0))
    cyl(0.3, 0.06, -3.48, 0.4, -0.1, M("pr-rtgglow", "#ff9050", 0, 0.4, "#ff6a20", 2.5), axis="X", v=24)
    cyl(0.03, 3.4, 1.8, -1.2, 0.0, MET(), axis="X", v=8)
    box(0.12, 0.12, 0.12, 3.5, -1.2, 0.0, white, bevel=0.02)
    cyl(0.015, 1.8, 0.3, 0.9, 1.2, MET(), axis="Z", v=6)                                       # whip antennae
    cyl(0.015, 1.4, -0.5, -0.7, 1.0, MET(), axis="Z", v=6)
    for k in range(3):
        ang = k * 2 * math.pi / 3 + 0.5
        for j in (-0.12, 0.12):
            cyl(0.06, 0.22, math.cos(ang) * 0.95 + j * math.sin(ang), math.sin(ang) * 0.95 - j * math.cos(ang), -0.55, MET(), axis="Z", v=12, r2=0.1)
    for k in range(4):                                                                         # cable runs down the bus
        ang = k * math.pi / 2 + 0.3
        cyl(0.02, 0.9, math.cos(ang) * 0.98, math.sin(ang) * 0.98, 0, dark, axis="Z", v=6)
    box(0.5, 0.04, 0.32, 0.0, -0.98, 0.05, M("pr-plate", "#f2d27a", 0.95, 0.25), bevel=0.02, rot=(0, 0, math.radians(-30)))
    light(0.55, -0.62, 0.36, CYA(), 0.12)
    for p, r in (((0.5, 0.4, 0.47), 0.35), ((-0.4, -0.3, 0.46), 0.28), ((0.9, -0.9, 1.6), 0.22), ((-1.2, 0.6, 1.62), 0.2)):
        ball(r, p, frost, scale=(1, 1, 0.3), seg=16)
    return finish("m-key-ice")


if not ONLY or "probe" in ONLY:
    reset()
    o = probe()
    o.rotation_euler = (math.radians(14), math.radians(-10), 0)
    bpy.context.view_layer.update()
    s = 2.0 / max(o.dimensions)
    export(o, os.path.join(PUB, "models/meteors/m-key-ice.glb"), s)
    pl = o.copy(); pl.data = o.data.copy(); bpy.context.scene.collection.objects.link(pl)
    me = pl.data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for poly in me.polygons:
        b_ = me.materials[poly.material_index].node_tree.nodes["Principled BSDF"]
        c = list(b_.inputs["Base Color"].default_value)
        if b_.inputs["Emission Strength"].default_value > 1:
            c = [1, 1, 1, 1]
        for li in poly.loop_indices:
            ca.data[li].color = c
    me.color_attributes.active_color = ca
    mats = list(me.materials); me.materials.clear(); me.materials.append(mats[0])
    for x in bpy.context.view_layer.objects:
        x.select_set(x is pl)
    bpy.context.view_layer.objects.active = pl
    kw = dict(filepath=os.path.join(PUB, "models/meteors/play/m-key-ice.glb"), export_format="GLB", use_selection=True)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw, export_colors=True)
    bpy.data.objects.remove(pl)
    shoot(o, os.path.join(PUB, "art/meteors", "m-key-ice.webp"), (0.5, -1.0, 0.45), 256, pad=0.95)
    shoot(o, os.path.join(PUB, "art/story", "probe.webp"), (0.6, -1.0, 0.25), 1024, pad=0.8)
    o.rotation_euler = (math.radians(28), math.radians(-38), math.radians(42))                 # a gentle tumble
    shoot(o, os.path.join(PUB, "art/story", "probe-tumble.webp"), (0.6, -1.0, 0.25), 1024, pad=0.8)
    print("FLEET probe", len(o.data.polygons))
