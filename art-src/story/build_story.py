"""Rift Breaker v4 story art: the Ark on its journey, and the "asteroids cleared" end card.

  Blender -b -P art-src/story/build_story.py -- <platform-assembled.glb> <out_dir> [ids]

  ark-<shot>.png   1080x2340, transparent: the Ark alone, framed for one story beat. The code (or compose.py)
                   lays it over the matching route backdrop (public/art/route/route-<stop>.webp):
                     depart     3/4 front view, leaving Earth with the colony cargo        -> route-earth
                     pull       rolled hard, engines at full burn, escaping the black hole  -> route-blackhole
                     arrive     from behind and above, heading down to the colony world     -> route-colony
                     decide     side view, small, slow - a neutral shot behind choice cards -> any stop
  endcard.png      1080x1080, transparent: the platform over a gold sunburst, with a blank ribbon below
                   for the code to write "Asteroids cleared" (or any title) on. Ribbon centre in endcard.json.
"""
import bpy, sys, os, math, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, os.path.join(HERE, "..", "ark"))
from kit import *   # noqa
import build_ark

a = sys.argv[sys.argv.index("--") + 1:]
PLAT, OUT = a[:2]
ONLY = set(a[2:])
os.makedirs(OUT, exist_ok=True)


def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo + hi) / 2, (hi - lo).length / 2


def engines(ark, strength):
    for m in ark.data.materials:
        if m and m.name.lower().startswith("nozzle"):
            b = m.node_tree.nodes.get("Principled BSDF")
            if b:
                b.inputs["Emission Strength"].default_value *= strength


def plume(loc, length, r, rot):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r, radius2=0, depth=length, location=loc, rotation=rot)
    o = bpy.context.active_object
    m = bpy.data.materials.new("plume"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1, 0.6, 0.3, 1)
    b.inputs["Emission Color"].default_value = (1, 0.55, 0.2, 1)
    b.inputs["Emission Strength"].default_value = 6
    b.inputs["Alpha"].default_value = 0.6
    o.data.materials.append(m)
    return o


SHOTS = {   # direction from the Ark's centre to the camera, roll of the Ark (deg), engine boost, framing, shift_y
    "depart": ((-0.55, 1.0, 0.4), 0, 1.0, 1.9, 0.14),
    "pull":   ((0.55, -1.0, 0.3), 28, 3.0, 2.1, -0.02),
    "arrive": ((0.25, -1.0, 0.75), -8, 1.5, 1.25, 0.18),
    "decide": ((1.0, 0.05, 0.12), 0, 1.0, 1.9, 0.22),
}

for shot, (d, roll, boost, pad, shift) in SHOTS.items():
    if ONLY and "ark-" + shot not in ONLY:
        continue
    reset()
    ark = build_ark.build()
    ark.rotation_euler = (0, math.radians(roll), 0)
    engines(ark, boost)
    ctr, rad = bounds([ark])
    if boost > 1.2:                     # visible burn behind the three engines
        bpy.context.view_layer.update()
        lo_y = min((ark.matrix_world @ Vector(c)).y for c in ark.bound_box)
        for x in (-9, 0, 9):
            plume((x, lo_y - 18 * boost, -2), 36 * boost, 5, (-math.pi / 2, 0, 0))
    lights(scale=6, bg=(0.01, 0.012, 0.02))
    cam = camera(45)
    aim(cam, ctr, d, rad * pad / math.tan(cam.data.angle / 2))
    cam.data.shift_y = shift
    eevee((1080, 2340), samples=64, transparent=True, fmt="PNG")
    bpy.context.scene.render.filepath = os.path.join(OUT, "ark-" + shot + ".png")
    bpy.ops.render.render(write_still=True)
    print("STORY", shot)


if not ONLY or "endcard" in ONLY:
    reset()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=PLAT)
    plat = [o for o in set(bpy.data.objects) - before]
    ctr, rad = bounds(plat)
    root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
    for o in plat:
        if o.parent is None:
            o.parent = root
    root.location = -ctr
    root.scale = (17 / rad,) * 3                                  # platform about 28 units across
    root.rotation_euler = (math.radians(-12), 0, math.radians(180))
    gold = M("ray", "#ffb040", 0.0, 0.5, "#ff9a20", 0.9, 1.0)
    for k in range(18):                                          # sunburst behind the platform
        ang = k * math.pi / 9
        w = 0.05
        pts = [(0, 0), (math.cos(ang - w) * 24, math.sin(ang - w) * 24), (math.cos(ang + w) * 24, math.sin(ang + w) * 24)]
        o = prism(pts, -0.05, 0.05, gold, bevel=0)
        o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 30, 2)
    for r, es in ((10, 0.6), (6, 1.4)):
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=r, fill_type="NGON", location=(0, 31 - r * 0.01, 2), rotation=(math.pi / 2, 0, 0))
        track(bpy.context.active_object, M("halo%d" % r, "#ffd890", 0.0, 0.5, "#ffc860", es))
    # the ribbon: a wide band with folded tails, slightly curved towards the camera
    red, dark, trim = M("rib", "#e83a50", 0.1, 0.45, "#c82038", 0.5), M("ribd", "#a01e32", 0.1, 0.5, "#801020", 0.3), M("ribt", "#ffc848", 0.9, 0.3, "#ffb030", 0.6)
    bz = -15
    band = [(-17, bz - 3), (17, bz - 3), (17, bz + 3), (-17, bz + 3)]
    o = prism(band, -0.6, 0.6, red, bevel=0.3); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -6, 0)
    for sx in (-1, 1):
        tail = [(sx * 15, bz - 5), (sx * 21, bz - 5), (sx * 19, bz - 2), (sx * 21, bz + 1), (sx * 15, bz + 1)]
        o = prism(tail, -0.5, 0.5, dark, bevel=0.2); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -4, 0)
        for zz in (bz - 3.1, bz + 3.1):
            o = prism([(-17, zz - 0.35), (17, zz - 0.35), (17, zz + 0.35), (-17, zz + 0.35)], -0.7, 0.7, trim, bevel=0.1)
            o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -6.2, 0)
    lights(scale=1.2, bg=(0.02, 0.02, 0.03))
    cam = camera(50)
    aim(cam, (0, 0, -3), (0, -1, 0.12), 72)
    eevee((1080, 1080), samples=64, transparent=True, fmt="PNG")
    bpy.context.scene.render.filepath = os.path.join(OUT, "endcard.png")
    bpy.ops.render.render(write_still=True)
    # where the ribbon lands in the picture, for the code's title text
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    pts = [world_to_camera_view(sc, cam, Vector(p)) for p in ((-17, -6.6, bz - 3), (17, -6.6, bz + 3))]
    x0, x1 = sorted(p.x * 1080 for p in pts); y0, y1 = sorted((1 - p.y) * 1080 for p in pts)
    json.dump({"size": [1080, 1080], "ribbon": {"x": round(x0), "y": round(y0), "w": round(x1 - x0), "h": round(y1 - y0)}},
              open(os.path.join(OUT, "endcard.json"), "w"), indent=1)
    print("STORY endcard")
