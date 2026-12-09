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


def engine(x, y, z, r, L, shell, jet, glow=None):
    cyl(r, L, x, y, z, shell, axis="X", v=32, bevel=0.06)
    cyl(r * 1.08, L * 0.18, x + L * 0.3, y, z, GRA(), axis="X", v=32)
    cyl(r * 0.92, L * 0.35, x - L * 0.6, y, z, MET(), axis="X", v=32, r2=r * 1.12)
    cyl(r * 0.85, 0.05, x - L * 0.79, y, z, jet, axis="X", v=32)
    if glow:   # a soft cone of exhaust behind
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r * 0.8, radius2=0, depth=r * 3, location=(x - L * 0.8 - r * 1.5, y, z), rotation=(0, -math.pi / 2, 0))
        track(bpy.context.active_object, glow, smooth=True)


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


def shoot(obj, path, d, size, pad=1.05, lens=50, fmt="WEBP", key=1.0):
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr, rad = (lo + hi) / 2, (hi - lo).length / 2
    for o in [o for o in bpy.context.scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    rig(rad, ctr, key)
    cam = camera(lens)
    aim(cam, ctr, d, rad * pad / math.tan(cam.data.angle / 2))
    cam.data.clip_start, cam.data.clip_end = rad * 0.05, rad * 50
    eevee((size, size), samples=64, transparent=True, fmt=fmt)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- ships (modelled ~20 long, exported at 0.1)
def interceptor():
    white, red = paint("int-white", "#eef1f4", 0.1), paint("int-red", "#d8263a")
    side([(10.5, 0.1), (5, 1.1), (-2, 1.5), (-8.5, 1.2), (-9.5, 0.6), (-9.5, -0.8), (-4, -1.1), (6, -0.6)], 1.15, white, 0.35)
    side([(10.5, 0.1), (8.5, 0.55), (8.5, -0.35)], 1.2, red, 0.1)                         # red nose cone band
    ball(1, (2.4, 0, 1.15), GLS(), scale=(2.8, 0.75, 0.75))                                  # canopy
    top([(2.5, 1.0), (-5.5, 7.8), (-7.8, 7.8), (-7.2, 1.0)], -0.18, 0.18, red, 0.08)          # swept wings
    top([(-4.6, 6.0), (-5.6, 7.9), (-7.8, 7.9), (-7.4, 6.0)], -0.2, 0.2, white, 0.05)         # white wing tips
    top([(6.5, 0.9), (2.5, 2.4), (1.5, 2.4), (2.6, 0.9)], -0.12, 0.12, red, 0.05)             # canards
    for s in (-1, 1):
        f = side([(-5.5, 1.0), (-9.2, 4.4), (-10.4, 4.4), (-9.8, 1.0)], 0.12, red, 0.06, y=s * 1.0)
        f.rotation_euler = (math.pi / 2 - s * 0.25, 0, 0)
        light(-7.6, s * 7.85, 0, CYA() if s > 0 else RED(), 0.22)
        box(7, 0.08, 0.25, 1.5, s * 1.16, 0.2, red, bevel=0.02)                              # side stripe
    engine(-9.2, 0, 0, 1.0, 2.4, MET(), NOZ(), M("int-jet", "#ffb060", 0, 0.5, "#ff8a30", 3, 0.5))
    return finish("interceptor")


def hauler():
    yel, grey = paint("hau-yellow", "#f2b51e"), paint("hau-grey", "#7c8590", 0.4)
    box(4.6, 5.4, 3.4, 7.2, 0, 0.6, yel, bevel=0.45)                                       # cab
    box(0.4, 4.4, 1.3, 9.45, 0, 1.25, GLS(), bevel=0.15, rot=(0, math.radians(-22), 0))     # windshield
    for k in range(6):                                                                       # hazard band on the bumper
        box(0.5, 0.7, 0.6, 9.6, -2.25 + k * 0.9, -0.75, BLK() if k % 2 else yel, bevel=0.05, rot=(math.radians(25), 0, 0))
    box(15, 6.2, 1.0, -1.8, 0, -1.4, GRA(), bevel=0.25)                                      # chassis
    for i, x in enumerate((2.6, -1.4, -5.4)):
        c = grey if i % 2 == 0 else yel
        box(3.7, 6.8, 3.2, x, 0, 0.7, c, bevel=0.2)
        for yy in (-3.45, 3.45):
            for dx in (-1.2, -0.4, 0.4, 1.2):
                box(0.18, 0.12, 2.8, x + dx, yy, 0.7, MET(), bevel=0.03)                     # container ribs
        box(3.0, 0.1, 0.5, x, -3.48, 1.6, BLK(), bevel=0.02)                                  # label plate
    for y in (-2.3, 2.3):
        for z in (0.9, -0.9):
            engine(-9.8, y, z, 0.85, 2.2, grey, NOZ())
        box(12, 0.5, 0.6, -1, y * 1.3, -2.1, GRA(), bevel=0.1)                                # landing skids
    for s in (-1, 1):
        light(9.4, s * 2.6, 2.1, AMB(), 0.25)
        light(-7.4, s * 3.5, 2.4, RED() if s < 0 else CYA(), 0.2)
    return finish("hauler")


def miner():
    org, dark = paint("min-orange", "#e8731e", 0.3), M("min-steel", "#5a626e", 0.85, 0.35)
    side([(6, 1.9), (0, 2.5), (-7, 2.3), (-8.6, 1.5), (-8.6, -1.6), (-5, -2.2), (5, -2.0)], 3.0, org, 0.5)
    box(4.6, 3.6, 1.3, -1.5, 0, 2.8, dark, bevel=0.3)                                        # top cab
    box(1.4, 3.0, 0.8, 0.6, 0, 3.0, GLS(), bevel=0.2)
    cyl(2.3, 1.2, 6.4, 0, 0, dark, axis="X", v=40, bevel=0.1)                                # drill collar
    cyl(2.0, 5.2, 9.5, 0, 0, M("min-drill", "#b8c0ca", 0.95, 0.22), axis="X", v=40, r2=0.15)  # main drill
    for k in range(6):                                                                         # cutting rings on the cone
        t = k / 6
        ring(2.0 - 1.75 * t - 0.05, 0.12, (7.2 + t * 4.8, 0, 0), dark, rot=(0, math.pi / 2, 0), seg=32)
    for s in (-1, 1):
        box(6, 1.0, 1.0, 4.5, s * 3.6, -0.8, dark, bevel=0.2, rot=(0, 0, s * math.radians(-6)))   # arms
        cyl(0.9, 0.8, 7.6, s * 3.95, -0.8, org, axis="X", v=24)
        cyl(0.8, 2.4, 9.2, s * 3.95, -0.8, M("min-drill", "#b8c0ca", 0.95, 0.22), axis="X", v=24, r2=0.08)
        for k in range(5):                                                                     # hazard stripes on the flanks
            box(0.7, 0.1, 1.6, 3 - k * 1.3, s * 3.02, 0.2, BLK() if k % 2 else M("min-yel", "#f6c41e", 0.1, 0.4), bevel=0.02, rot=(0, math.radians(30), 0))
        engine(-9.3, s * 1.5, 0, 1.25, 2.6, dark, NOZ())
        light(5.5, s * 3.05, 1.6, AMB(), 0.25)
    return finish("miner")


def cutter():
    ice = M("cut-ice", "#5ea8dc", 0.45, 0.22, coat=0.8)
    blade = M("cut-blade", "#e4f4ff", 0.95, 0.12)
    edge = M("cut-edge", "#7ff0ff", 0.0, 0.2, "#6ff0ff", 4)
    side([(11, 0.0), (4, 0.9), (-6, 1.2), (-8, 0.7), (-8, -0.8), (-3, -1.0), (6, -0.45)], 1.3, ice, 0.3)
    ball(1, (3.4, 0, 0.85), GLS(), scale=(2.6, 0.7, 0.55))
    top([(-3.5, 1.2), (4.2, 7.0), (5.4, 7.0), (-1.0, 1.2)], -0.1, 0.1, blade, 0.03)           # forward-swept blades
    top([(5.4, 7.0), (5.9, 7.2), (0.2, 1.2), (-0.8, 1.2)], -0.12, 0.12, edge, 0.0)            # glowing leading edges
    top([(8.5, 0.6), (11.2, 0.0), (8.5, -0.0)], -0.05, 0.05, edge, 0.0)                     # glowing nose edge
    for k in range(4):                                                                         # radiator fins
        box(1.6, 0.12, 1.4, -2.5 - k * 1.1, 0, 1.7, M("cut-fin", "#bfe8ff", 0.3, 0.3, "#5fd8ff", 0.8), bevel=0.04)
    for s in (-1, 1):
        engine(-8.2, s * 0.8, -0.1, 0.65, 2.0, ice, M("cut-jet", "#8ff4ff", 0, 0.3, "#5ff0ff", 8), M("cut-plume", "#9ff4ff", 0, 0.5, "#4fe0ff", 2.5, 0.45))
        light(4.9, s * 7.1, 0, M("cut-tip", "#ffffff", 0, 0.3, "#c8f8ff", 6), 0.2)
    return finish("cutter")


def long_range():
    teal, white = paint("lr-teal", "#1fa39a"), CER()
    cyl(0.55, 17, -0.5, 0, 0, GRA(), axis="X", v=24)                                        # spine
    ball(1, (8.4, 0, 0), teal, scale=(2.8, 1.7, 1.5))                                         # command pod
    ring(1.72, 0.12, (8.6, 0, 0), GLS(), rot=(0, math.pi / 2, 0), seg=48)                     # window band
    cyl(0.07, 5.5, 13.6, 0, 0.2, MET(), axis="X", v=8)                                        # long antenna forward
    light(16.4, 0, 0.2, RED(), 0.16)
    for x in (3.6, 0.2, -3.2):                                                               # fuel tanks
        cyl(1.45, 2.6, x, 0, 0, white, axis="X", v=40, bevel=0.35)
        cyl(1.5, 0.35, x, 0, 0, teal, axis="X", v=40)
    cyl(0.12, 2.6, -1.6, 0, 1.7, MET(), axis="Z", v=8)                                        # dish mast
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.9, location=(-1.6, 0, 4.85), segments=40, ring_count=20)
    dish = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(dish.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -1.0], context="VERTS")
    bm.to_mesh(dish.data); bm.free()
    dish.rotation_euler = (0, math.radians(-30), 0)
    cyl(0.08, 1.4, -1.6, 0, 3.6, MET(), axis="Z", v=8)                                        # feed horn
    sol = dish.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.08
    track(dish, white, smooth=True)
    for s in (-1, 1):
        box(2.4, 5.0, 0.08, -5.4, s * 3.4, 0, M("lr-solar", "#1c3a66", 0.6, 0.25, "#2a5aa0", 0.15), bevel=0.02)
        box(0.2, 1.4, 0.2, -5.4, s * 0.9, 0, MET(), bevel=0.03)
        light(-5.4, s * 5.9, 0, CYA() if s > 0 else RED(), 0.16)
    box(2.2, 3.2, 2.2, -8.6, 0, 0, teal, bevel=0.3)                                          # engine block
    for y, z in ((0, 0.75), (-0.8, -0.55), (0.8, -0.55)):
        engine(-10.2, y, z, 0.55, 1.6, MET(), M("lr-jet", "#8ff4ff", 0, 0.3, "#4fd6c8", 7))
    return finish("long")


SHIPS = {"interceptor": interceptor, "hauler": hauler, "miner": miner, "cutter": cutter, "long": long_range}

for k, fn in SHIPS.items():
    if ONLY and k not in ONLY:
        continue
    reset()
    o = fn()
    export(o, os.path.join(PUB, "models/ships", k + ".glb"), 0.1)
    shoot(o, os.path.join(PUB, "art/ships", "ship-%s.webp" % k), (0.55, -1.0, 0.55), 512, pad=0.95)
    shoot(o, os.path.join(PUB, "art/ships", "ship-%s-top.webp" % k), (0.0, -0.05, 1.0), 512, pad=0.95)
    print("FLEET", k, len(o.data.polygons))


# ---------------------------------------------------------------- chests
TIERS = {"common": ("#5a7da6", "#8fd0ff"), "rare": ("#13a39a", "#6ff8e8"), "epic": ("#7a3ad0", "#e090ff"), "legendary": ("#e8a818", "#fff0a0")}


def chest(tier):
    col, glow = TIERS[tier]
    body = paint("ch-body-" + tier, col, 0.35 if tier != "legendary" else 0.8, 0.35)
    gold = M("ch-gold", "#ffc848", 0.95, 0.22)
    if tier == "legendary":
        gold = M("ch-gold-w", "#fff0c8", 0.95, 0.18)                                          # pale gold on gold
    lit = M("ch-glow-" + tier, glow, 0.0, 0.3, glow, 2.5)
    box(1.6, 1.0, 0.72, 0, 0, 0.36, body, bevel=0.07)
    lid = prism([(math.cos(k * math.pi / 32) * 0.5, math.sin(k * math.pi / 32) * 0.5) for k in range(33)], -0.8, 0.8, body, bevel=0.04)
    lid.rotation_euler = (math.pi / 2, 0, math.pi / 2); lid.location.z = 0.76
    for p_ in lid.data.polygons:
        p_.use_smooth = True
    box(1.62, 1.02, 0.05, 0, 0, 0.74, lit, bevel=0.0)                                          # glowing seam
    for x in (-0.62, 0.0, 0.62):                                                               # gold bands
        w = 0.16 if x else 0.12
        box(w, 1.05, 0.72, x, 0, 0.36, gold, bevel=0.02)
        ring(0.51, 0.05, (x, 0, 0.76), gold, rot=(0, math.pi / 2, 0), seg=48, half=(0, -1))
    for x in (-0.8, 0.8):                                                                      # corner caps
        for y in (-0.5, 0.5):
            box(0.16, 0.16, 0.74, x, y, 0.37, gold, bevel=0.04)
    box(0.42, 0.08, 0.46, 0, -0.53, 0.66, gold, bevel=0.04)                                    # lock plate
    star = prism([(math.cos(math.pi / 2 + k * math.pi / 5) * (0.15 if k % 2 == 0 else 0.065),
                   math.sin(math.pi / 2 + k * math.pi / 5) * (0.15 if k % 2 == 0 else 0.065)) for k in range(10)], 0, 0.05, lit, bevel=0.0)
    star.rotation_euler = (math.pi / 2, 0, 0); star.location = (0, -0.565, 0.68)
    for x in (-0.36, 0.36):                                                                    # studs
        for z in (0.16, 0.56):
            ball(0.035, (x, -0.51, z), gold, seg=12)
    return finish("chest-" + tier)


for t in TIERS:
    k = "chest-" + t
    if ONLY and k not in ONLY:
        continue
    reset()
    o = chest(t)
    export(o, os.path.join(PUB, "models/chests", k + ".glb"), 1.0)
    shoot(o, os.path.join(PUB, "art/chests", k + ".webp"), (0.45, -1.0, 0.6), 256, pad=0.98, key=0.8)
    shoot(o, os.path.join(PUB, "art/base", "icon-" + k + ".webp"), (0.45, -1.0, 0.6), 256, pad=0.98, key=0.8)
    if t == "legendary":
        shoot(o, os.path.join(PUB, "art/icons", "chest-legendary.webp"), (0.45, -1.0, 0.6), 256, pad=0.98, key=0.8)
    print("FLEET", k, len(o.data.polygons))


# ---------------------------------------------------------------- derelict probe
def probe():
    foil = M("pr-foil", "#c99a38", 0.95, 0.38)
    foil2 = M("pr-foil2", "#a87a28", 0.9, 0.5)
    white, frost = M("pr-white", "#e8ecf0", 0.05, 0.4), M("pr-frost", "#e8f6ff", 0.0, 0.6, alpha=0.85)
    cyl(1.0, 0.9, 0, 0, 0, foil, axis="Z", v=6, bevel=0.05)                                    # hexagonal bus
    for k in range(6):                                                                         # crinkled foil panels
        ang = k * math.pi / 3 + math.pi / 6
        box(0.62, 0.03, 0.6, math.cos(ang) * 0.86, math.sin(ang) * 0.86, 0, foil2, bevel=0.02, rot=(0.05 * (k % 2), 0.04, ang + math.pi / 2))
    cyl(0.25, 0.4, 0, 0, 0.62, MET(), axis="Z", v=16)                                          # dish mount
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.2, location=(0, 0, 2.95), segments=48, ring_count=24)
    dish = bpy.context.active_object                                                           # parabolic high-gain dish
    bm = bmesh.new(); bm.from_mesh(dish.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -1.4], context="VERTS")
    bm.to_mesh(dish.data); bm.free()
    sol = dish.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.06
    track(dish, white, smooth=True)
    ring(1.7, 0.05, (0, 0, 1.55), MET(), seg=48)
    for k in range(3):                                                                         # feed tripod and horn
        ang = k * 2 * math.pi / 3
        p0, p1 = Vector((math.cos(ang) * 1.3, math.sin(ang) * 1.3, 1.4)), Vector((0, 0, 2.6))
        mid, dv = (p0 + p1) / 2, p1 - p0
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=dv.length, location=mid)
        st = bpy.context.active_object
        st.rotation_euler = dv.to_track_quat("Z", "Y").to_euler()
        track(st, MET())
    cyl(0.12, 0.4, 0, 0, 2.7, foil, axis="Z", v=16, r2=0.06)
    # RTG on a boom, with fins
    cyl(0.05, 2.0, -1.8, 0.4, -0.1, MET(), axis="X", v=8)
    cyl(0.26, 0.9, -3.0, 0.4, -0.1, M("pr-rtg", "#3a3e46", 0.7, 0.5), axis="X", v=24)
    for k in range(6):
        ang = k * math.pi / 3
        box(0.8, 0.03, 0.5, -3.0, 0.4 + math.cos(ang) * 0.3, -0.1 + math.sin(ang) * 0.3, M("pr-rtg", "#3a3e46", 0.7, 0.5), bevel=0.01, rot=(ang, 0, 0))
    # magnetometer boom with a sensor at the tip
    cyl(0.03, 3.4, 1.8, -1.2, 0.0, MET(), axis="X", v=8)
    box(0.12, 0.12, 0.12, 3.5, -1.2, 0.0, white, bevel=0.02)
    # thrusters
    for k in range(3):
        ang = k * 2 * math.pi / 3 + 0.5
        cyl(0.09, 0.25, math.cos(ang) * 0.95, math.sin(ang) * 0.95, -0.5, MET(), axis="Z", v=12, r2=0.14)
    # the stamped plate the crew reads, and the status light that still blinks
    box(0.5, 0.04, 0.32, 0.0, -0.98, 0.05, M("pr-plate", "#f2d27a", 0.95, 0.25), bevel=0.02, rot=(0, 0, math.radians(-30)))
    light(0.55, -0.62, 0.36, CYA(), 0.12)
    # frost caught on the upper side
    for p, r in (((0.5, 0.4, 0.47), 0.35), ((-0.4, -0.3, 0.46), 0.28), ((0.9, -0.9, 1.6), 0.22), ((-1.2, 0.6, 1.62), 0.2)):
        ball(r, p, frost, scale=(1, 1, 0.3), seg=16)
    return finish("m-key-ice")


if not ONLY or "probe" in ONLY:
    reset()
    o = probe()
    o.rotation_euler = (math.radians(14), math.radians(-10), 0)
    bpy.context.view_layer.update()
    dims = o.dimensions
    s = 2.0 / max(dims)                                                                        # about 2 units, like the other kinds
    export(o, os.path.join(PUB, "models/meteors/m-key-ice.glb"), s)
    # in play the game takes the first mesh's geometry and COLOR_0 only, under its own rock material:
    # bake each material's colour into the vertex colours of a one-material copy
    pl = o.copy(); pl.data = o.data.copy(); bpy.context.scene.collection.objects.link(pl)
    me = pl.data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for poly in me.polygons:
        mat = me.materials[poly.material_index]
        b_ = mat.node_tree.nodes["Principled BSDF"]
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
    print("FLEET probe", len(o.data.polygons))
