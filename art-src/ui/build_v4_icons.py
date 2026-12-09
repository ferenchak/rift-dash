"""Rift Breaker v4 icons: the two new currencies, a legendary chest, the five upgrade branches, task calendars,
ranking icons and league medals. 256 px webp, transparent, same light rig as the v3 UI icons.

  Blender -b -P art-src/ui/build_v4_icons.py -- <out_dir> [ids]

  cur-stardust   soft currency: Stardust, glowing gold grains in a glass vial (earned everywhere, spent on upgrades)
  cur-nova       premium currency: Nova coin, a gold coin with a violet star crystal (rare, also bought)
  chest-legendary
  up-hull up-engine up-strike up-magnet up-reactor      the five upgrade branches of the platform
  task-daily task-weekly task-monthly                    task calendars (1 / 7 / 30)
  rank-speed rank-survival rank-trophy                   leaderboards: fastest run, longest survival, season cup
  league-bronze league-silver league-gold league-nova    league medals
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
ONLY = set(a[1:])
os.makedirs(OUT, exist_ok=True)


def C(col, metal=0.3, rough=0.4, emit=None, es=0.0, alpha=1.0):
    return M("%s-%s-%s-%s-%s" % (col, metal, rough, emit, es), col, metal, rough, emit, es, alpha)


def sph(r, loc, m, scale=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.scale = scale
    track(o, m, smooth=True)
    o.data.shade_smooth()
    return o


def text(t, loc, size, m, rot=(math.radians(90), 0, 0), ext=0.04):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.data.body = t
    o.data.size, o.data.extrude = size, ext
    o.data.align_x, o.data.align_y = "CENTER", "CENTER"
    o.data.materials.append(m)
    return o


def star_prism(r1, r0, z0, z1, m, n=5, rot=0.0, loc=(0, 0, 0), bevel=0.05):
    pts = []
    for k in range(2 * n):
        r = r1 if k % 2 == 0 else r0
        ang = math.pi / 2 + rot + k * math.pi / n
        pts.append((loc[0] + math.cos(ang) * r, loc[1] + math.sin(ang) * r))
    o = prism(pts, z0, z1, m, bevel=bevel, seg=2)
    bpy.context.view_layer.objects.active = o
    return o


def spin(deg):
    """Turn everything built so far about the vertical axis."""
    piv = bpy.data.objects.new("piv", None); bpy.context.scene.collection.objects.link(piv)
    for o in list(bpy.context.scene.objects):
        if o.type in ("MESH", "FONT") and o.parent is None:
            o.parent = piv
    piv.rotation_euler = (0, 0, math.radians(deg))


# ---------------------------------------------------------------- currencies
def cur_stardust():
    sph(0.62, (0, 0, -0.1), C("#cfe8ff", 0.0, 0.05, alpha=0.35), scale=(1, 1, 1.05))          # glass vial body
    cyl(0.22, 0.45, 0, 0, 0.66, C("#cfe8ff", 0.0, 0.05, alpha=0.35), axis="Z", v=32)           # neck
    cyl(0.25, 0.22, 0, 0, 0.96, C("#8a5a3a", 0.0, 0.8), axis="Z", v=24, bevel=0.03)          # cork
    rnd = random.Random(5)
    for _ in range(70):                                                                     # glowing gold grains
        r, th, ph = 0.5 * rnd.random() ** 0.5, rnd.uniform(0, 6.283), rnd.uniform(-1, 0.2)
        p = (math.cos(th) * r, math.sin(th) * r, -0.15 + ph * 0.45)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(0.03, 0.07), location=p)
        track(bpy.context.active_object, C("#ffd060", 0.2, 0.3, "#ffb020", rnd.uniform(2, 6)))
    for p in ((0.75, -0.1, 0.55), (-0.7, 0.1, 0.3), (0.5, -0.2, -0.75)):                    # sparkles outside
        star_prism(0.16, 0.04, -0.01, 0.01, C("#fff4c0", 0.0, 0.3, "#ffe080", 8), n=4, loc=(p[0], p[2]), bevel=0.0)
        bpy.context.active_object.rotation_euler = (math.radians(90), 0, 0)
        bpy.context.active_object.location.y = p[1]


def cur_nova():
    cyl(0.95, 0.24, 0, 0, 0, C("#ffc040", 0.95, 0.25), axis="Y", v=64, bevel=0.06)          # coin
    cyl(0.78, 0.26, 0, 0, 0, C("#e8a020", 0.95, 0.3), axis="Y", v=64)                       # recessed face
    star_prism(0.62, 0.26, 0.0, 0.12, C("#9a4aff", 0.1, 0.1, "#b070ff", 2.5), loc=(0, 0))   # violet crystal star
    o = bpy.context.active_object
    o.rotation_euler = (math.radians(90), 0, 0)
    o.location.y = -0.12
    for k in range(24):                                                                     # milled rim
        ang = k * math.pi / 12
        box(0.06, 0.28, 0.12, math.cos(ang) * 0.95, 0, math.sin(ang) * 0.95, C("#ffd870", 0.95, 0.25), bevel=0.01, rot=(0, -ang, 0))


def chest_legendary():
    col, trim, glow = "#c8501a", "#ffe080", "#ffd060"
    box(1.6, 1.0, 0.75, 0, 0, 0, C(col, 0.3, 0.5), bevel=0.06)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.6, location=(0, 0, 0.375), rotation=(0, math.radians(90), 0))
    o = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.01], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    track(o, C(col, 0.3, 0.5), smooth=True)
    for x in (-0.6, 0, 0.6):
        box(0.14, 1.04, 0.78, x, 0, 0, C(trim, 0.95, 0.25), bevel=0.02)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.51, minor_radius=0.05, location=(x, 0, 0.375), rotation=(0, math.radians(90), 0))
        o = bpy.context.active_object
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.01], context="VERTS")
        bm.to_mesh(o.data); bm.free()
        track(o, C(trim, 0.95, 0.25), smooth=True)
    star_prism(0.22, 0.09, -0.05, 0.05, C("#ffffff", 0.0, 0.2, glow, 6), loc=(0, 0.2))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); o.location.y = -0.6
    box(1.4, 0.02, 0.05, 0, -0.51, 0.36, C("#ffffff", emit=glow, es=8), bevel=0)
    for p in ((0.95, -0.2, 0.9), (-0.95, 0.0, 0.7)):
        star_prism(0.18, 0.05, -0.01, 0.01, C("#fff4c0", 0.0, 0.3, "#ffe080", 8), n=4, loc=(p[0], p[2]), bevel=0)
        bpy.context.active_object.rotation_euler = (math.radians(90), 0, 0)


# ---------------------------------------------------------------- upgrade branches
def up_hull():
    pts = [(0, 1.0), (0.85, 0.7), (0.78, -0.1), (0, -1.0), (-0.78, -0.1), (-0.85, 0.7)]
    o = prism(pts, -0.18, 0.18, C("#e6eaee", 0.1, 0.35), bevel=0.08)
    o.rotation_euler = (math.radians(90), 0, 0)
    o = prism([(x * 0.7, y * 0.7) for x, y in pts], -0.24, 0.24, C("#2a6ad8", 0.4, 0.35), bevel=0.05)
    o.rotation_euler = (math.radians(90), 0, 0)
    for x, z in ((-0.35, 0.35), (0.35, 0.35), (0, -0.3)):
        cyl(0.06, 0.1, x, -0.28, z, C("#c0c8d0", 0.9, 0.3), axis="Y", v=12)


def up_engine():
    cyl(0.45, 1.0, 0, 0.3, 0.25, C("#e6eaee", 0.1, 0.35), axis="Y", v=32, bevel=0.04)
    for y in (0.0, 0.5):
        cyl(0.48, 0.1, 0, y, 0.25, C("#2a313c", 0.6, 0.4), axis="Y", v=32)
    cyl(0.45, 0.45, 0, -0.42, 0.25, C("#8c96a4", 0.9, 0.3), axis="Y", v=32, r2=0.58)
    cyl(0.5, 0.05, 0, -0.66, 0.25, C("#ff7a2f", emit="#ff7a2f", es=8), axis="Y", v=32)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.48, radius2=0.0, depth=1.3, location=(0, -1.3, 0.25), rotation=(math.radians(90), 0, 0))
    track(bpy.context.active_object, C("#ffb24a", emit="#ff9a30", es=5, alpha=0.8), smooth=True)
    spin(-70)


def up_strike():
    box(1.9, 0.35, 0.45, 0, 0, 0, C("#2a313c", 0.6, 0.4), bevel=0.08)
    box(1.75, 0.12, 0.18, 0, -0.2, 0.05, C("#ffb24a", emit="#ffa030", es=6), bevel=0.03)
    for k in range(5):                                                                     # hazard tiles on top
        box(0.2, 0.36, 0.04, -0.7 + k * 0.35, 0, 0.24, C("#ff8a30" if k % 2 == 0 else "#14171c", 0.1, 0.5), bevel=0.01, rot=(0, 0, math.radians(30)))
    pts = [(0.0, 1.25), (-0.28, 0.6), (-0.05, 0.6), (-0.25, 0.2), (0.3, 0.75), (0.07, 0.75), (0.25, 1.25)]
    pts = [(x * 1.5, y * 1.5 - 0.2) for x, y in pts]
    o = prism(pts, -0.08, 0.08, C("#ffc030", 0.2, 0.3, "#ffa020", 2.5), bevel=0.02)          # a bolt striking down
    o.rotation_euler = (math.radians(90), 0, 0)
    o.location = (0.05, -0.1, -0.05)


def up_magnet():
    bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.2, major_segments=48, minor_segments=16, location=(0, 0, 0.15), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.05], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    track(o, C("#e03040", 0.3, 0.35), smooth=True)
    for x in (-0.6, 0.6):
        cyl(0.2, 0.45, x, 0, -0.08, C("#e03040", 0.3, 0.35), axis="Z", v=24)
        cyl(0.205, 0.22, x, 0, -0.42, C("#d0d8e0", 0.9, 0.25), axis="Z", v=24)
    for r in (0.25, 0.45):                                                                 # field arcs pulling a grain
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.025, major_segments=48, minor_segments=8, location=(0, 0, -0.62), rotation=(math.radians(90), 0, 0))
        o = bpy.context.active_object
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -0.02], context="VERTS")
        bm.to_mesh(o.data); bm.free()
        track(o, C("#4fd6c8", emit="#4fd6c8", es=6))
    sph(0.14, (0, 0, -1.05), C("#ffd060", 0.2, 0.3, "#ffb020", 4))


def up_reactor():
    sph(0.5, (0, 0, 0), C("#ffd060", 0.0, 0.3, "#ffa020", 5))
    for rot in ((math.radians(70), 0, 0), (math.radians(70), 0, math.radians(60)), (math.radians(70), 0, math.radians(-60))):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.06, major_segments=64, minor_segments=12, rotation=rot)
        track(bpy.context.active_object, C("#4fd6c8", 0.3, 0.3, "#4fd6c8", 2.5), smooth=True)
    for k in range(4):
        ang = k * math.pi / 2 + 0.4
        box(0.18, 0.18, 0.5, math.cos(ang) * 0.95, math.sin(ang) * 0.95, -0.55, C("#2a313c", 0.6, 0.4), bevel=0.04)


# ---------------------------------------------------------------- tasks and ranks
def calendar(n, col):
    def f():
        box(1.5, 0.16, 1.6, 0, 0, 0, C("#f2f4f6", 0.0, 0.5), bevel=0.06)
        box(1.5, 0.2, 0.42, 0, -0.02, 0.62, C(col, 0.2, 0.4), bevel=0.06)
        for x in (-0.45, 0.45):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.035, location=(x, -0.05, 0.86), rotation=(0, math.radians(90), 0))
            track(bpy.context.active_object, C("#8c96a4", 0.9, 0.3), smooth=True)
        text(str(n), (0, -0.1, -0.2), 0.95 if n < 10 else 0.8, C("#22283a", 0.1, 0.5), ext=0.05)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.05, location=(0.62, -0.2, -0.62), rotation=(math.radians(90), 0, 0))
        track(bpy.context.active_object, C("#3ad07a", emit="#2ab060", es=1.5), smooth=True)
    return f


def rank_speed():
    cyl(0.85, 0.3, 0, 0, 0, C("#e6eaee", 0.2, 0.35), axis="Y", v=64, bevel=0.05)
    cyl(0.72, 0.32, 0, 0, 0, C("#14171c", 0.2, 0.5), axis="Y", v=64)
    cyl(0.14, 0.3, 0, 0, 1.0, C("#8c96a4", 0.9, 0.3), axis="Z", v=16)
    cyl(0.2, 0.12, 0, 0, 1.18, C("#ff8a30", 0.2, 0.4), axis="Z", v=24, bevel=0.03)
    for k in range(12):
        ang = k * math.pi / 6
        box(0.04, 0.04, 0.12 if k % 3 else 0.2, math.cos(ang) * 0.6, -0.17, math.sin(ang) * 0.6, C("#4fd6c8", emit="#4fd6c8", es=3), bevel=0, rot=(0, -ang + math.pi / 2, 0))
    box(0.06, 0.04, 0.5, 0.17, -0.2, 0.18, C("#ff4060", emit="#ff3050", es=4), bevel=0, rot=(0, math.radians(-40), 0))


def rank_survival():
    for z, s in ((0.55, 1), (-0.55, -1)):
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.6, radius2=0.08, depth=1.0, location=(0, 0, z * 0.95), rotation=(0 if s > 0 else math.pi, 0, 0))
        track(bpy.context.active_object, C("#cfe8ff", 0.0, 0.05, alpha=0.35), smooth=True)
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.5, radius2=0.05, depth=0.5, location=(0, 0, -0.8))
    track(bpy.context.active_object, C("#ffd060", 0.2, 0.4, "#ffb020", 2), smooth=True)
    for z in (1.08, -1.08):
        cyl(0.75, 0.14, 0, 0, z, C("#8a5a3a", 0.1, 0.6), axis="Z", v=32, bevel=0.03)
    for ang in (45, 135, 225, 315):
        a_ = math.radians(ang)
        cyl(0.05, 2.1, math.cos(a_) * 0.62, math.sin(a_) * 0.62, 0, C("#8a5a3a", 0.1, 0.6), axis="Z", v=12)


def rank_trophy():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.62, location=(0, 0, 0.45), segments=48, ring_count=24)
    o = bpy.context.active_object
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.12], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    o.scale = (1, 1, 1.4)
    sol = o.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.06
    track(o, C("#ffc040", 0.95, 0.22), smooth=True)
    for x in (-0.68, 0.68):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.05, location=(x, 0, 0.35), rotation=(math.radians(90), 0, 0))
        track(bpy.context.active_object, C("#ffc040", 0.95, 0.22), smooth=True)
    cyl(0.1, 0.4, 0, 0, -0.45, C("#ffc040", 0.95, 0.22), axis="Z", v=24)
    cyl(0.36, 0.2, 0, 0, -0.72, C("#3a2a60", 0.4, 0.4), axis="Z", v=32, bevel=0.04)
    cyl(0.38, 0.05, 0, 0, -0.6, C("#ffc040", 0.95, 0.22), axis="Z", v=32)
    star_prism(0.25, 0.1, -0.03, 0.03, C("#9a4aff", 0.1, 0.1, "#b070ff", 3), loc=(0, 0.25))
    o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); o.location.y = -0.72


def medal(col, gem):
    def f():
        for sx, c2 in ((-1, "#2a6ad8"), (1, "#e03040")):
            box(0.32, 0.06, 0.9, sx * 0.2, 0.05, 0.75, C(c2, 0.1, 0.6), bevel=0.02, rot=(0, sx * math.radians(18), 0))
        cyl(0.62, 0.16, 0, 0, 0, C(col, 0.95, 0.25), axis="Y", v=64, bevel=0.04)
        cyl(0.48, 0.18, 0, 0, 0, C(col, 0.85, 0.35), axis="Y", v=64)
        star_prism(0.34, 0.14, 0.0, 0.09, C(gem, 0.2, 0.2, gem, 1.2))
        o = bpy.context.active_object; o.rotation_euler = (math.radians(90), 0, 0); o.location.y = -0.09
    return f


ICONS = {"cur-stardust": cur_stardust, "cur-nova": cur_nova, "chest-legendary": chest_legendary,
         "up-hull": up_hull, "up-engine": up_engine, "up-strike": up_strike, "up-magnet": up_magnet, "up-reactor": up_reactor,
         "task-daily": calendar(1, "#3ad0c0"), "task-weekly": calendar(7, "#9a4aff"), "task-monthly": calendar(30, "#ffb020"),
         "rank-speed": rank_speed, "rank-survival": rank_survival, "rank-trophy": rank_trophy,
         "league-bronze": medal("#c07a40", "#ffd0a0"), "league-silver": medal("#c8d0d8", "#e8f4ff"),
         "league-gold": medal("#ffc040", "#fff0c0"), "league-nova": medal("#ffc040", "#b070ff")}

for name, fn in ICONS.items():
    if ONLY and name not in ONLY:
        continue
    reset()
    fn()
    PART.clear()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.09, 1)
    for nm, loc, col, e in (("key", (-4, -5, 6), (1.0, 0.88, 0.74), 900), ("rim", (5, 4, 3), (0.45, 0.78, 1.0), 1300), ("fill", (3, -6, -1), (0.7, 0.75, 1.0), 200)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, 4
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = camera(50)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type in ("MESH", "FONT") for c in o.bound_box]
    ctr = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    rad = max((p - ctr).length for p in pts)
    d = Vector((0.35, -1.0, 0.45)).normalized()
    cam.location = ctr + d * rad * 1.08 / math.tan(cam.data.angle / 2)
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    eevee((256, 256), samples=48, transparent=True)
    sc.render.filepath = os.path.join(OUT, name + ".webp")
    bpy.ops.render.render(write_still=True)
    print("ICON", name)
