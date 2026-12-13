"""Rift Breaker v5r18: toon portraits for the practice-bot pilots on the leaderboards (they had one flat robot glyph each).

  /tmp/bpyenv/bin/python art-src/cast/build_bots.py <out_dir> [name,name,...]      (bpy as a module, Cycles CPU)

The same clay-toon faces, framing and light rig as the cast (build_cast.py: face(), the warm key, teal and warm rims), each
pilot in a flight helmet with the visor raised. Every pilot gets their own skin tone, helmet colour, stripe and visor tint, so
twelve rivals read apart at 48 px. 256 x 256 with alpha; the game keeps the "bot" tag next to the name.
"""
import bpy, sys, os, math, hashlib
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "build_cast.py")).read()
_argv = sys.argv; sys.argv = [sys.argv[0], "/tmp/_unused"]
exec(compile(SRC[:SRC.index("for who in WHO:")], "build_cast.py", "exec"))   # face(), ball(), cloth(), sss(), area(), kit
sys.argv = _argv
argv = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = argv[0] if argv else "/tmp/bots"; os.makedirs(OUT, exist_ok=True)

PILOTS = {   # name: skin, brow/hair, iris, helmet, stripe, visor tint
    'Juno Park':     ("#f0c8a8", "#2a1c18", "#3a2a20", "#e8eef6", "#4fd6c8", "#4fd6c8"),
    'Ade Okafor':    ("#8a5a3c", "#1a1210", "#2a1a10", "#ff8a3a", "#1d2230", "#ffb24a"),
    'Rhea Castillo': ("#d9a27c", "#3a2014", "#4a2a18", "#6a5acd", "#ffd27a", "#c8b4ff"),
    'Ilya Brandt':   ("#f2d0b8", "#c8a070", "#4a7aa0", "#4a5a70", "#ff6a5a", "#9fe8ff"),
    'Sana Iqbal':    ("#c98e68", "#1a1210", "#3a2416", "#2fb89c", "#f4f1ec", "#7ff0d0"),
    'Kofi Mensah':   ("#6e4630", "#141010", "#24160e", "#3a6ad8", "#ffd27a", "#9fc8ff"),
    'Lena Hart':     ("#f4d4c0", "#8a4a2a", "#4a7a5a", "#d84a6a", "#f4f1ec", "#ffb0c8"),
    'Dax Moreau':    ("#e0b090", "#2a2020", "#3a3a4a", "#2b303b", "#ff8a3a", "#ffb24a"),
    'Ines Duarte':   ("#d8a682", "#2a1610", "#4a2a18", "#ffd27a", "#1d2230", "#ffe6a0"),
    'Oren Bell':     ("#e8bc9c", "#5a3a20", "#3a5a7a", "#8a9aa8", "#4fd6c8", "#4fd6c8"),
    'Yuki Tan':      ("#f2d2b4", "#121014", "#2a2020", "#f4f1ec", "#ff5a6a", "#ff9aa8"),
    'Zoe Achebe':    ("#7a4e36", "#141010", "#2a1a10", "#9a5ad8", "#7ff0d0", "#c8b4ff"),
}
WHO = argv[1].split(",") if len(argv) > 1 else list(PILOTS)


def slug(n): return n.lower().replace(" ", "-")


def pilot(name):
    skin_c, brow_c, iris_c, helm_c, stripe_c, vis_c = PILOTS[name]
    skin = sss("skin", skin_c); brow = M("brow", brow_c, 0, .6)
    h = int(hashlib.md5(name.encode()).hexdigest(), 16)
    face(skin, brow, iris_c, grin=(h % 3) * .5, lipc="#8a4a3c")
    helm = M("helm", helm_c, .1, .32, coat=.6)
    # the helmet: a shell round the head with the face open, a chin guard, a centre stripe
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.152, location=(0, .02, 1.15), segments=48, ring_count=32); sh = bpy.context.active_object; sh.scale = (1, 1.04, 1.08)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.138, location=(0, .015, 1.145), segments=48, ring_count=32); inner = bpy.context.active_object; inner.scale = (.96, 1.02, 1.05)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.16, 1.1)); fr = bpy.context.active_object; fr.scale = (.2, .2, .17)
    for c in (inner, fr):
        md = sh.modifiers.new("b", "BOOLEAN"); md.object = c; md.operation = "DIFFERENCE"; md.solver = "EXACT"; c.hide_render = True
    bv = sh.modifiers.new("bv", "BEVEL"); bv.width, bv.segments = .006, 3
    track(sh, helm, smooth=True)
    st = M("stripe", stripe_c, .1, .35)
    # a stripe over the crown: a thin band of the shell, front to back, kept above the brow
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.156, location=(0, .02, 1.15), segments=48, ring_count=32); tr = bpy.context.active_object; tr.scale = (1, 1.04, 1.08)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .02, 1.3)); kb = bpy.context.active_object; kb.scale = (.05, .5, .2)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(0, .02, 1.15), segments=32, ring_count=16); ti = bpy.context.active_object; ti.scale = (1, 1.04, 1.08)
    for c, op in ((kb, "INTERSECT"), (ti, "DIFFERENCE")):
        md = tr.modifiers.new("b", "BOOLEAN"); md.object = c; md.operation = op; md.solver = "EXACT"; c.hide_render = True
    track(tr, st, smooth=True)
    # the raised visor across the brow: tinted glass with a glowing edge
    vis = M("visor", "#0b1a22", .2, .04, vis_c, .6, coat=1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.162, location=(0, .015, 1.17), segments=48, ring_count=32); v = bpy.context.active_object; v.scale = (1.0, 1.04, 1.05)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.05, 1.33)); keep = bpy.context.active_object; keep.scale = (.4, .3, .25)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .17, 1.2)); back = bpy.context.active_object; back.scale = (.5, .3, .6)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.15, location=(0, .015, 1.17), segments=32, ring_count=16); vin = bpy.context.active_object
    for c, op in ((keep, "INTERSECT"), (back, "DIFFERENCE"), (vin, "DIFFERENCE")):
        md = v.modifiers.new("b", "BOOLEAN"); md.object = c; md.operation = op; md.solver = "EXACT"; c.hide_render = True
    track(v, vis, smooth=True)
    for s in (-1, 1): cyl(.022, .02, s * .155, .02, 1.14, M("ear", stripe_c, .6, .3), axis="X", v=24)   # ear pods
    # a flight suit collar in the helmet colour, a dark undersuit
    suit = cloth("suit", "#24304a", .7)
    ball(.25, (0, .03, .76), (1.1, .6, .78), suit)
    bpy.ops.mesh.primitive_torus_add(major_radius=.07, minor_radius=.022, location=(0, -.005, .965), major_segments=48, minor_segments=12)
    track(bpy.context.active_object, helm, smooth=True)
    box(.03, .01, .03, .09, -.14, .86, M("badge", stripe_c, .2, .4, stripe_c, .6), bevel=.006)
    return 1.33, 1.0


for who in WHO:
    reset()
    top, chin = pilot(who)
    win = .47; tgt = Vector((0, 0, 1.15)); d = Vector((.30, -1, .02)).normalized()
    side = Vector((-d.y, d.x, 0)).normalized(); up = Vector((0, 0, 1)); s = win / .7; E = s * s
    area(tgt + (d * 1.1 - side * .9 + up * .9) * s, tgt, .8 * s, 26 * 1.1 * E, "#ffeedd")
    area(tgt + (d * 1.4 + side * 1.0 - up * .1) * s, tgt, 1.4 * s, 9 * 1.1 * E, "#a8c4ff")
    area(tgt + (-d * .9 + side * 1.0 + up * .5) * s, tgt, .5 * s, 46 * E, "#4fd6c8"); area(tgt + (-d * .9 - side * 1.1 + up * .35) * s, tgt, .5 * s, 30 * E, "#ffb070")
    sc = bpy.context.scene; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.10, .12, .17, 1)
    cam = camera(85); cam.data.clip_start = .01; aim(cam, tgt, d, win * 85 / 36)
    eevee((256, 256), samples=32, transparent=True); sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples, sc.cycles.use_denoising = int(os.environ.get("SAMPLES", 64)), True
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = os.path.join(OUT, slug(who) + ".webp"); bpy.ops.render.render(write_still=True); print("PORTRAIT", who, flush=True)
