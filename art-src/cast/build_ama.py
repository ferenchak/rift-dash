"""Rift Breaker v5r15: Ama's portrait (the girl at Landfall who writes to Spark), built in Blender, no Meshy credits.

  /tmp/bpyenv/bin/python art-src/cast/build_ama.py <out_dir>      (bpy as a module, Cycles CPU)

Same framing and light rig as build_portraits.py: head-and-shoulders, the top of the head near 9 %, the face on the centre line,
warm key opposite a teal rim and a warm second rim, 768 x 768 with alpha. A ten-year-old in a knitted mustard jumper with a
colony patch (a sprout), two puffs of hair tied in red.
"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith(".py") else "/tmp/ama"
os.makedirs(OUT, exist_ok=True)


def sss(name, col, sub, rough=.5):
    m = M(name, col, 0, rough)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = .25
    b.inputs["Subsurface Radius"].default_value = (*sub,)
    b.inputs["Subsurface Scale"].default_value = .02
    return m


def ball(r, loc, scale, m, sub=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, rotation=rot, segments=48, ring_count=32)
    o = bpy.context.active_object; o.scale = scale
    if sub:
        s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    return track(o, m, smooth=True)


def knit(col):
    """A jumper: a base colour broken by fine vertical ribs (a wave texture into bump)."""
    m = M("knit", col, 0, .85)
    N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"; w.inputs["Scale"].default_value = 60; w.inputs["Distortion"].default_value = 2
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .35; L.new(w.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Sheen Weight"].default_value = .6
    return m


def build():
    reset()
    skin = sss("skin", "#9a6440", (1, .35, .2), .48)
    hair = M("hair", "#1c120c", 0, .55); hb = hair.node_tree.nodes["Principled BSDF"]; hb.inputs["Sheen Weight"].default_value = .4
    white = M("eyew", "#f4f1ec", 0, .25)
    iris = M("iris", "#3a2414", 0, .15, coat=1)
    glint = M("glint", "#ffffff", 0, .1, "#ffffff", 6)
    lip = sss("lip", "#7a3a2c", (1, .3, .2), .4)
    blush = M("blush", "#c06048", 0, .6, alpha=.35)
    jumper = knit("#d9a031")
    collar = M("collar", "#efe6d6", 0, .7)
    patch = M("patch", "#2a6e66", 0, .6)
    leaf = M("leaf", "#7fd36a", 0, .5, "#7fd36a", .4)
    pencil = M("pencil", "#e8b030", 0, .45); lead = M("lead", "#2a2420", 0, .4); wood = M("wood", "#e9c9a0", 0, .6)

    # head, slightly wide like a child's, chin forward a touch
    ball(.115, (0, 0, 1.12), (1.0, .96, 1.1), skin)
    for s in (-1, 1):
        ball(.026, (s * .112, .01, 1.115), (.45, 1, 1.25), skin)               # ears
        ball(.02, (s * .058, -.097, 1.078), (1.2, .35, .75), blush, sub=1)     # cheeks
        # eyes: a white, a big dark iris, a glint (Pixar-ish, readable at 60 px)
        ball(.024, (s * .042, -.092, 1.125), (1, .7, 1.05), white, sub=1)
        ball(.0155, (s * .042, -.108, 1.124), (1, .45, 1.1), iris, sub=1)
        ball(.004, (s * .036, -.116, 1.133), (1, 1, 1), glint, sub=0)
        # brows
        bpy.ops.mesh.primitive_cube_add(size=1, location=(s * .044, -.103, 1.162), rotation=(0, s * .18, 0)); o = bpy.context.active_object; o.scale = (.03, .008, .006)
        b = o.modifiers.new("b", "BEVEL"); b.width = .003; track(o, hair)
    ball(.013, (0, -.118, 1.095), (1.1, .9, .9), skin)                           # nose
    # a closed smile: one thin curve following the face
    cu = bpy.data.curves.new("smile", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0032; cu.bevel_resolution = 4
    sp = cu.splines.new("POLY"); pts = [(-.024 + .048 * i / 12) for i in range(13)]; sp.points.add(len(pts) - 1)
    for i, x in enumerate(pts): sp.points[i].co = (x, -.1085 + 10 * x * x, 1.064 + 16 * x * x, 1)
    o = bpy.data.objects.new("smile", cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(lip)

    # hair: a cap over the back and top with a side parting, two puffs high on the sides
    ball(.123, (0, .03, 1.168), (1.04, .96, .95), hair)
    for i, (x, z, r) in enumerate(((-.06, 1.2, .2), (-.025, 1.212, .1), (.015, 1.214, -.05))):   # a soft fringe in three locks
        ball(.034, (x, -.085 + .01 * i, z), (1.3, .6, .55), hair, rot=(0, r, 0))
    for s in (-1, 1): ball(.062, (s * .115, .03, 1.235), (1, 1, 1), hair)
    for s in (-1, 1): ball(.022, (s * .09, .02, 1.205), (1.2, 1, .6), M("tie", "#e24a3a", 0, .5))   # hair ties

    # neck, jumper, collar, patch
    cyl(.038, .07, 0, .0, .99, skin, axis="Z", v=32)
    ball(.25, (0, .02, .765), (1.12, .62, .8), jumper)
    bpy.ops.mesh.primitive_torus_add(major_radius=.052, minor_radius=.016, location=(0, .0, .962)); o = bpy.context.active_object; o.scale = (1.1, .9, 1)
    track(o, collar, smooth=True)
    bpy.ops.mesh.primitive_cylinder_add(radius=.04, depth=.01, location=(.12, -.14, .86), rotation=(math.radians(80), 0, math.radians(-20)))
    o = bpy.context.active_object; track(o, patch, bevel=.004, smooth=True)
    ball(.016, (.121, -.15, .865), (.6, .3, 1.1), leaf, sub=1, rot=(0, .5, 0))   # a sprout on the colony patch


def area(loc, to, size, e, col):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy, l.color = size, e, lin(col)
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


build()
top, chin = 1.30, 1.02
win = (top - chin) / .47; cz = top + .09 * win - win / 2; tgt = Vector((0, 0, cz)); d = Vector((.30, -1, .02)).normalized()
side = Vector((-d.y, d.x, 0)).normalized(); up = Vector((0, 0, 1)); s = win / .7; E = s * s
area(tgt + (d * 1.1 - side * .9 + up * .9) * s, tgt, .8 * s, 26 * 1.1 * E, "#ffeedd")
area(tgt + (d * 1.4 + side * 1.0 - up * .1) * s, tgt, 1.4 * s, 9 * 1.1 * E, "#a8c4ff")
area(tgt + (-d * .9 + side * 1.0 + up * .5) * s, tgt, .5 * s, 46 * E, "#4fd6c8"); area(tgt + (-d * .9 - side * 1.1 + up * .35) * s, tgt, .5 * s, 30 * E, "#ffb070")
sc = bpy.context.scene; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.10, .12, .17, 1)
cam = camera(85); cam.data.clip_start = .01; aim(cam, tgt, d, win * 85 / 36)
eevee((768, 768), samples=32, transparent=True); sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
sc.cycles.samples, sc.cycles.use_denoising = int(os.environ.get("SAMPLES", 96)), True
sc.view_settings.view_transform = "AgX"
sc.render.filepath = os.path.join(OUT, "ama.webp"); bpy.ops.render.render(write_still=True); print("PORTRAIT ama", flush=True)
