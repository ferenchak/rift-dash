"""Rift Breaker v5r17: toon portraits for Quill, Gully and Nyx (v5r19: and Spark), so every human face matches Ama (build_ama.py) and the
toon robots (Bo, Spark, Rook). The old Quill was a photoreal render, Gully and Nyx were semi-real.

  /tmp/bpyenv/bin/python art-src/cast/build_cast.py <out_dir> [quill,gully,nyx]      (bpy as a module, Cycles CPU)

Same framing and light rig as Ama: head and shoulders, the top of the head near 9 %, warm key, teal and warm rims,
768 x 768 with alpha. Adults: a longer face and smaller eyes than Ama's, the same soft clay-toon surfaces.
  quill  cartographer: dark hair in a side braid, a survey lens over one eye, a charcoal jacket with a high collar, a stylus
  gully  trader: swept grey hair, a goatee and a grin, a plum coat with gold lapels over a white shirt
  nyx    scout: a deep hood and cloak, pale blue-grey skin, eyes that glow faintly teal
"""
import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

argv = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = argv[0] if argv else "/tmp/cast"
WHO = (argv[1] if len(argv) > 1 else "quill,gully,nyx").split(",")
os.makedirs(OUT, exist_ok=True)


def sss(name, col, sub=(1, .35, .2), rough=.5):
    m = M(name, col, 0, rough)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = .25
    b.inputs["Subsurface Radius"].default_value = (*sub,)
    b.inputs["Subsurface Scale"].default_value = .02
    return m


def cloth(name, col, rough=.8, scale=90):
    m = M(name, col, 0, rough)
    N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 4
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .15; L.new(n.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Sheen Weight"].default_value = .5
    return m


def ball(r, loc, scale, m, sub=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, rotation=rot, segments=48, ring_count=32)
    o = bpy.context.active_object; o.scale = scale
    if sub:
        s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    return track(o, m, smooth=True)


def curve(pts, depth, m, name="c"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = depth; cu.bevel_resolution = 4
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(m); return o


def face(skin, brow, iris_col, glow=0, grin=0, lipc="#8a4a3c", patch=False):
    """An adult toon face on a head centred at (0, 0, 1.12)."""
    white = M("eyew", "#f4f1ec", 0, .25)
    iris = M("iris", iris_col, 0, .15, iris_col if glow else None, glow, coat=1)
    glint = M("glint", "#ffffff", 0, .1, "#ffffff", 6)
    lip = sss("lip", lipc, rough=.4)
    ball(.108, (0, 0, 1.12), (.93, .95, 1.17), skin)                            # head, longer than a child's
    ball(.06, (0, -.03, 1.055), (1.05, .9, .85), skin)                          # jaw and chin
    for s in (-1, 1):
        ball(.024, (s * .1, .012, 1.115), (.45, 1, 1.3), skin)                  # ears
        if not (patch and s == 1):
            ball(.019, (s * .038, -.088, 1.13), (1.05, .65, .9), white, sub=1)
            ball(.0115, (s * .038, -.101, 1.129), (1, .45, 1.05), iris, sub=1)
            ball(.003, (s * .033, -.108, 1.136), (1, 1, 1), glint, sub=0)
            ball(.021, (s * .038, -.09, 1.143), (1.1, .6, .35), skin, sub=1)    # a lid, so adults look less wide-eyed
        bpy.ops.mesh.primitive_cube_add(size=1, location=(s * .04, -.097, 1.163), rotation=(0, s * .14, 0)); o = bpy.context.active_object; o.scale = (.034, .009, .0075)
        b = o.modifiers.new("b", "BEVEL"); b.width = .003; track(o, brow)
    ball(.014, (0, -.112, 1.095), (1, 1.1, 1.25), skin)                         # nose
    w = .026 + grin * .008
    curve([(-w + 2 * w * i / 12, -.1015 + 9 * (-w + 2 * w * i / 12) ** 2, 1.052 + (14 + grin * 10) * (-w + 2 * w * i / 12) ** 2) for i in range(13)], .0032, lip, "smile")
    cyl(.04, .09, 0, .0, .985, skin, axis="Z", v=32)                           # neck


def quill():
    skin = sss("skin", "#e2b498"); hair = M("hair", "#2a1a14", 0, .5); hair.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = .4
    face(skin, hair, "#3a6a8a", lipc="#a0524a", patch=True)
    ball(.118, (0, .028, 1.162), (1.02, .98, 1.02), hair)                          # hair cap, parted, pulled back
    ball(.04, (-.045, -.07, 1.19), (1.5, .75, .5), hair, rot=(0, .3, 0))      # a sweep over the brow
    for i in range(9):                                                         # the braid over her right shoulder
        t = i / 8; ball(.03 - .008 * t, (-.085 - .05 * t, .03 - .06 * t, 1.08 - .2 * t), (1, 1, 1.2), hair)
    ball(.016, (-.135, -.03, .875), (1, 1, 1), M("tie", "#4fd6c8", 0, .4))
    # the survey lens over her left eye: a dark rim, a glowing teal glass, a strap round the head
    gm = M("lens", "#0b1a22", .2, .05, "#4fd6c8", 1.5, coat=1); rim = M("rim", "#3a3f4a", .8, .3)
    cyl(.026, .014, .038, -.096, 1.13, rim, axis="Y", v=32); cyl(.019, .016, .038, -.1, 1.13, gm, axis="Y", v=32)
    box(.07, .008, .008, .085, -.06, 1.135, rim, bevel=.003, rot=(0, 0, math.radians(-55)))   # the arm back to the ear
    # a charcoal jacket with a high collar and a teal seam, a stylus behind the ear
    jk = cloth("jacket", "#2b303b", .7)
    ball(.25, (0, .03, .76), (1.08, .6, .78), jk)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(s * .052, -.03, .975), rotation=(math.radians(-12), s * math.radians(14), s * math.radians(-18)))
        o = bpy.context.active_object; o.scale = (.06, .03, .1); b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = .012, 3; track(o, jk)
    box(.012, .01, .2, -.03, -.14, .86, M("seam", "#4fd6c8", 0, .4, "#4fd6c8", .8), bevel=.004)
    cyl(.006, .11, .1, .03, 1.16, M("sty", "#c9a040", .9, .3), axis="Y", v=12)
    return 1.29, 1.0


def gully():
    skin = sss("skin", "#d39a74"); grey = M("hair", "#c4beb6", 0, .5); grey.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = .5
    face(skin, grey, "#4a3220", grin=1, lipc="#8a4636")
    ball(.112, (0, .035, 1.165), (1.0, 1.0, .95), grey)                          # swept back
    for i, (x, z) in enumerate(((-.05, 1.25), (-.015, 1.262), (.025, 1.258), (.058, 1.24))):
        ball(.03, (x, -.02 + .01 * i, z - .025), (1.0, 2.0, .5), grey, rot=(math.radians(-15), 0, 0))
    ball(.024, (0, -.098, 1.02), (.9, .6, 1.05), grey)                           # goatee
    for s in (-1, 1): ball(.018, (s * .088, -.02, 1.13), (.5, 1, 1.6), grey)    # sideburns
    coat = cloth("coat", "#5c2a6e", .65); gold = M("gold", "#d8a640", 1, .3); shirt = cloth("shirt", "#efe9de", .7, 140)
    ball(.25, (0, .03, .76), (1.12, .6, .78), coat)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=.075, depth=.01, location=(0, -.142, .9), rotation=(math.radians(90), math.radians(180), 0)); track(bpy.context.active_object, shirt)
    box(.018, .01, .1, 0, -.15, .88, M("tie", "#1d2230", .2, .5), bevel=.004)
    for s in (-1, 1):   # gold-edged lapels
        bpy.ops.mesh.primitive_cube_add(size=1, location=(s * .06, -.13, .9), rotation=(math.radians(-15), 0, s * math.radians(-28)))
        o = bpy.context.active_object; o.scale = (.03, .02, .14); b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = .006, 2; track(o, cloth("lapel", "#3c1a4a", .5))
        box(.006, .022, .145, s * .078, -.13, .9, gold, bevel=.002, rot=(math.radians(-15), 0, s * math.radians(-28)))
    cyl(.012, .006, .13, -.135, .84, gold, axis="Y", v=16)                       # a trader's pin
    return 1.285, 1.0


def nyx():
    skin = sss("skin", "#a9bccf", (.5, .6, 1)); brow = M("brow", "#3a3a50", 0, .6)
    face(skin, brow, "#4fd6c8", glow=2.5, lipc="#6a6a8a")
    hood = cloth("hood", "#4b3654", .85, 60)
    # a deep hood: a shell round the head, open at the front
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(0, .02, 1.15), segments=48, ring_count=32); h = bpy.context.active_object; h.scale = (1, 1.02, 1.12)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.135, location=(0, .01, 1.14), segments=48, ring_count=32); inner = bpy.context.active_object; inner.scale = (.95, 1, 1.08)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.12, location=(0, -.19, 1.115), segments=48, ring_count=32); fr = bpy.context.active_object; fr.scale = (.85, 1, 1.2)
    for c in (inner, fr):
        md = h.modifiers.new("b", "BOOLEAN"); md.object = c; md.operation = "DIFFERENCE"; md.solver = "EXACT"; c.hide_render = True
    s = h.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
    track(h, hood, smooth=True)
    ball(.26, (0, .04, .76), (1.1, .62, .82), hood)                             # the cloak
    for s in (-1, 1):
        ball(.05, (s * .095, -.02, 1.0), (.8, .8, 1.4), hood)                   # where the hood falls onto the cloak
    cl = M("clasp", "#c9cfd8", .9, .3); cyl(.02, .01, 0, -.15, .92, cl, axis="Y", v=24); cyl(.009, .012, 0, -.156, .92, M("cg", "#4fd6c8", 0, .3, "#4fd6c8", 3), axis="Y", v=16)
    return 1.33, 1.0


def spark():
    """v5r19: Spark, the pilot AI, in the same clay-toon style (the old portrait was a glossy, realistic android): a soft white
    shell head with a dark visor and a warm orange light band across it, white cable 'hair' swept back into a tail, small ear
    pods, a white shell body with dark side straps and the orange hexagon on the chest."""
    shell = M("shell", "#eceff4", 0, .38); grey = M("grey", "#5b6372", .2, .5); dark = M("dark", "#1d2230", .1, .35)
    glow = M("band", "#ff7a2f", 0, .3, "#ff8a3a", 3.2); orange = M("org", "#ff8a2a", 0, .4, "#ff7a2f", .6)
    ball(.118, (0, 0, 1.13), (1.0, 1.02, 1.12), shell)                                   # the head
    ball(.1235, (0, -.008, 1.125), (1.0, 1.0, .46), dark)                                 # visor, wrapping the front
    ball(.1255, (0, -.011, 1.122), (.84, 1.0, .13), glow)                                # the light band in it
    for sx in (-1, 1):
        cyl(.034, .03, sx * .118, .005, 1.12, grey, axis="X", v=24)                      # ear pods
        cyl(.022, .034, sx * .121, .005, 1.12, orange, axis="X", v=24)
    for i, x0 in enumerate((-.035, 0, .035)):                                           # cable hair swept back into a tail
        curve([(x0, .02, 1.25), (x0 * .8, .09, 1.22), (x0 * .5, .14, 1.14), (x0 * .2, .16, 1.04), (0, .155, .96)], .022, shell, "hair%d" % i)
    cyl(.045, .1, 0, .01, 1.0, grey, axis="Z", v=24)                                    # neck
    ball(.25, (0, .03, .76), (1.1, .6, .78), shell)                                      # the body
    for sx in (-1, 1):
        box(.04, .02, .26, sx * .17, -.11, .8, dark, bevel=.008, rot=(math.radians(-12), 0, sx * math.radians(-10)))   # straps
        ball(.052, (sx * .24, .02, .88), (1, .9, .8), grey)                               # shoulder caps
    cyl(.045, .012, 0, -.15, .87, orange, axis="Y", v=6); cyl(.03, .016, 0, -.152, .87, shell, axis="Y", v=6)   # the hexagon
    return 1.275, 1.0


def area(loc, to, size, e, col):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy, l.color = size, e, lin(col)
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


for who in WHO:
    reset()
    top, chin = {"quill": quill, "gully": gully, "nyx": nyx, "spark": spark}[who]()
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
    sc.render.filepath = os.path.join(OUT, who + ".webp"); bpy.ops.render.render(write_still=True); print("PORTRAIT", who, flush=True)
