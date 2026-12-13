"""Rift Breaker v5r19: the pieces that pop out of the open victory crate (the crate's own cargo, rendered alone):
a faceted stargold nugget and a glowing seed canister. 256 x 256 RGBA each, under the crate's light rig.
  /tmp/bpyenv/bin/python art-src/props/build_pop.py <out_dir>    ->  pop-nugget.png, pop-canister.png
tools/art/crate_post.py is not needed: convert with PIL to public/art/chests/pop-*.webp (see the end of this file).
"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa
argv = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = argv[0] if argv else "/tmp/pop"; os.makedirs(OUT, exist_ok=True)


def scene():
    S = reset(); S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples, S.cycles.use_denoising = 64, True
    S.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in S.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    S.render.film_transparent = True; S.render.resolution_x = S.render.resolution_y = 256
    S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.06, .07, .11, 1)
    for nm, loc, col, e, sz in (("key", (-3, -5, 6), "#ffe2c0", 700, 3), ("rimc", (-5, 3, 2.5), "#7cc8ff", 600, 2), ("rimw", (5, 3, 2), "#ffb070", 600, 2), ("fill", (3, -4, 1), "#aab8ff", 140, 4)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.size, ld.color = e, sz, lin(col)
        lo = bpy.data.objects.new(nm, ld); S.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = .5; o = bpy.data.objects.new("c", c); S.collection.objects.link(o)
    o.location = (0, -4, 1.2); o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat("-Z", "Y").to_euler(); S.camera = o
    return S


S = scene(); GOLD = M("nug", "#ffc64a", .55, .24, "#ffb030", .45)   # alone it has no hold to reflect: less metal, a faint warm glow
random.seed(3); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.16, location=(0, 0, 0)); n = bpy.context.active_object
for v in n.data.vertices: v.co *= .78 + random.random() * .44
n.scale = (1.25, 1, .85); n.rotation_euler = (.4, .7, .2); track(n, GOLD, smooth=False)
S.render.filepath = os.path.join(OUT, "pop-nugget.png"); bpy.ops.render.render(write_still=True)

S = scene(); GLASS = M("can", "#bff6ff", .05, .05, "#8fe4ff", 2.2); TRIM = M("steel", "#a9b4c6", .9, .3)
cyl(.06, .3, 0, 0, 0, GLASS, axis="Z", v=24); cyl(.07, .04, 0, 0, .16, TRIM, axis="Z", v=24); cyl(.07, .04, 0, 0, -.16, TRIM, axis="Z", v=24)
for o in []:   # upright (a per-part tilt pulled the caps off the tube)
    if o.type == "MESH": o.rotation_euler = (0, .5, 0)
S.render.filepath = os.path.join(OUT, "pop-canister.png"); bpy.ops.render.render(write_still=True)
