"""Rift Breaker v5r17: the supply-crate family (replaces the fantasy treasure chests), built in Blender, no Meshy credits.

  /tmp/bpyenv/bin/python art-src/props/build_crates.py <out_dir> [tier,tier] [closed|open|both]

A sealed seed-vault cargo crate: vault-blue painted steel, orange impact trim on the corners and the seam, two latches,
an emissive status light and a seal strip in the tier's colour, a seed mark on the front. Tiers differ by size and trim:
  common     small, one orange band, cyan light
  rare       wider, orange corner bumpers, side handles, teal light
  epic       tall, double trim, light strips down the corners, violet light
  legendary  epic shell with gold trim, gold light
The open state hinges the lid back on its rear edge; inside, seed canisters and faceted stargold nuggets under a strong
light that spills up the lid. Renders 768 x 768 RGBA PNG per tier and state (<tier>.png, <tier>-open.png), one camera
for all, so the sizes read as tiers and closed -> open crossfades line up. tools/art/crate_post.py makes the webps.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

argv = [a for a in sys.argv[1:] if not a.endswith(".py")]
OUT = argv[0] if argv else "/tmp/crates"
TIERS = (argv[1] if len(argv) > 1 else "common,rare,epic,legendary").split(",")
STATES = {"both": ("closed", "open")}.get(argv[2] if len(argv) > 2 else "both", (argv[2],) if len(argv) > 2 else ())
os.makedirs(OUT, exist_ok=True)

LIGHT = {"common": "#8fe4ff", "rare": "#4fe6c8", "epic": "#c49aff", "legendary": "#ffd25a"}
SIZE = {"common": (1.0, .72, .70), "rare": (1.16, .78, .78), "epic": (1.24, .84, .92), "legendary": (1.28, .86, .96)}   # width, depth, height


def rbox(sx, sy, sz, x, y, z, m, bevel=.06, seg=4, rot=(0, 0, 0)):
    o = box(sx, sy, sz, x, y, z, m, bevel=0, rot=rot)
    b = o.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method = bevel, seg, "NONE"
    o.data.shade_smooth(); return o


def paint(name, col, rough=.42, metal=.35, scale=24.0):
    """Painted steel with a faint wear: noise into roughness and a little bump."""
    m = M(name, col, metal, rough)
    N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 8
    r = N.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = rough - .12; r.inputs["To Max"].default_value = rough + .18
    L.new(n.outputs["Fac"], r.inputs["Value"]); L.new(r.outputs["Result"], b.inputs["Roughness"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .06; L.new(n.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = .25; b.inputs["Coat Roughness"].default_value = .3
    return m


def nugget(r, loc, m, seed):
    """A faceted gold nugget: a low icosphere pushed about, flat shaded."""
    random.seed(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=loc)
    o = bpy.context.active_object
    for v in o.data.vertices:
        v.co *= .75 + random.random() * .5
    o.scale = (1 + random.random() * .4, 1, .7 + random.random() * .3)
    o.rotation_euler = (random.random() * 3, random.random() * 3, random.random() * 3)
    return track(o, m, smooth=False)


def build(tier, open_):
    S = reset(); S.render.engine = "CYCLES"; S.cycles.device = "CPU"
    S.cycles.samples, S.cycles.use_denoising = int(os.environ.get("SAMPLES", 64)), True
    S.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in S.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    S.view_settings.look = "None"
    S.render.film_transparent = True; S.render.resolution_x = S.render.resolution_y = 768
    S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
    W, D, H = SIZE[tier]; gold = tier == "legendary"; lc = LIGHT[tier]
    BLUE = paint("vault", "#2f63b8"); DEEP = paint("deep", "#1b3c7a", .5); ORG = paint("orange", "#ff8a2a", .38, .15, 30)
    TRIM = M("gold", "#e8b54a", 1, .26) if gold else M("steel", "#a9b4c6", .9, .3)
    DARK = M("dark", "#151b28", .4, .5); LED = M("led", lc, 0, .2, lc, 2.2)
    INNER = M("inner", "#0d1830", .2, .6, lc, .6); GOLD = M("nug", "#ffc64a", 1, .18); GLASS = M("can", "#bff6ff", .05, .05, lc, 2.2)
    hb = H * .70                                    # body height, lid on top
    # body: a rounded block with the hold cut out of its top
    body = rbox(W, D, hb, 0, 0, hb / 2, BLUE, bevel=.07)
    cut = box(W - .16, D - .16, hb, 0, 0, hb / 2 + .14, BLUE, bevel=0); PART.remove(cut)
    bo = body.modifiers.new("cut", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    cut.hide_render = True
    # hold floor glow and the cargo
    box(W - .18, D - .18, .02, 0, 0, .15, INNER, bevel=0)
    if open_:
        n = 4 if tier == "common" else 5
        for i in range(n):
            x = (i - (n - 1) / 2) * (W - .3) / (n - 1) * .9
            cyl(.07, hb - .3, x, D * .12, .15 + (hb - .3) / 2, GLASS, axis="Z", v=20)
            cyl(.08, .05, x, D * .12, hb - .13, TRIM, axis="Z", v=20)
        rnd = random.Random(7)
        for i in range({"common": 8, "rare": 11, "epic": 14, "legendary": 18}[tier]):
            nugget(.07 + rnd.random() * .06, (rnd.uniform(-W / 2 + .17, W / 2 - .17), rnd.uniform(-D / 2 + .15, -D * .04), hb - .1 + rnd.random() * .08), GOLD, i)
        for i in range(6):   # a heap under the nuggets, so they sit on cargo, not in the air
            rbox(W * .14, D * .3, hb * .5, (i - 2.5) * W * .14, -D * .2, hb * .25 + .14, DEEP, bevel=.02)
    # front panel, seed mark, status light, latches
    rbox(W * .62, .03, hb * .52, 0, -D / 2 - .005, hb * .46, DEEP, bevel=.02)
    cyl(.075, .02, -W * .2, -D / 2 - .025, hb * .48, LED, axis="Y", v=24)
    cyl(.095, .02, -W * .2, -D / 2 - .018, hb * .48, DARK, axis="Y", v=24)
    leaf = [(0, -.07), (.045, -.02), (.04, .04), (0, .085), (-.04, .04), (-.045, -.02)]
    pr = prism([(W * .12 + x, hb * .48 + y) for x, y in leaf], 0, .02, ORG, bevel=.004, seg=2)
    pr.rotation_euler = (math.pi / 2, 0, 0); pr.location = (0, -D / 2 - .02, 0)
    for sx in (-1, 1):
        rbox(.09, .05, .2, sx * W * .36, -D / 2 - .02, hb - .02, DARK, bevel=.015)
        rbox(.07, .03, .05, sx * W * .36, -D / 2 - .045, hb - .06, TRIM, bevel=.01)
    for sx in (-1, 1):   # two pressed ribs on each end
        for z in (.38, .6):
            rbox(.02, D * .5, .035, sx * (W / 2 + .004), 0, hb * z, DEEP, bevel=.008)
    # orange trim: the seam band, corner bumpers by tier, skids
    band = rbox(W + .02, D + .02, .07, 0, 0, hb - .05, ORG, bevel=.025)
    bc = band.modifiers.new("cut", "BOOLEAN"); bc.object = cut; bc.operation = "DIFFERENCE"; bc.solver = "EXACT"
    if tier != "common":
        for sx in (-1, 1):
            for sy in (-1, 1):
                rbox(.11, .11, hb * .78, sx * (W / 2 - .03), sy * (D / 2 - .03), hb * .42, ORG, bevel=.03)
        for sx in (-1, 1):   # side handles
            rbox(.04, D * .4, .04, sx * (W / 2 + .05), 0, hb * .55, TRIM, bevel=.012)
            for sy in (-1, 1):
                rbox(.06, .04, .04, sx * (W / 2 + .025), sy * D * .18, hb * .55, TRIM, bevel=.01)
    else:
        rbox(W + .02, D + .02, .06, 0, 0, hb * .3, ORG, bevel=.02)
    if tier in ("epic", "legendary"):
        rbox(W + .02, D + .02, .05, 0, 0, hb * .18, ORG, bevel=.02)
        for sx in (-1, 1):
            box(.012, .012, hb * .5, sx * (W / 2 + .03), -D / 2 + .02, hb * .44, LED, bevel=0)
    for sx in (-1, 1):
        rbox(W * .3, D + .04, .05, sx * W * .3, 0, .025, DARK, bevel=.015)
    # lid: a raised slab with its own trim, hinged on the rear top edge
    lid = []
    lh = H - hb
    PART_before = len(PART)
    rbox(W + .03, D + .03, lh * .55, 0, 0, hb + lh * .275, BLUE, bevel=.06)
    rbox(W * .72, D * .62, lh * .45, 0, 0, hb + lh * .55 + lh * .2, DEEP, bevel=.05)
    rbox(W * .76, .05, .04, 0, -D * .31, hb + lh * .95, ORG, bevel=.015)
    rbox(W * .5, .02, .025, 0, -D / 2 - .01, hb + lh * .3, LED, bevel=.006)   # the seal strip
    if tier != "common":
        for sx in (-1, 1):
            rbox(.12, D + .05, .06, sx * (W / 2 - .06), 0, hb + lh * .5, ORG, bevel=.025)
    if tier in ("epic", "legendary"):
        cyl(.07, .03, W * .3, D * .12, hb + lh + .01, DARK, axis="Z", v=20)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.05, location=(W * .3, D * .12, hb + lh + .03)); track(bpy.context.active_object, LED, smooth=True)
    if open_:
        # v5r19: the lid's inside is a real surface, not a flat slab: a recessed deep-blue panel, an orange gasket round the rim,
        # two crossed stiffening ribs, rivets at the corners, a stencilled seed mark and a strip light in the tier's colour
        z0 = hb - .012
        rbox(W * .84, D * .74, .02, 0, 0, z0, DEEP, bevel=.012)
        for (sx, sy, x, y) in ((W * .98, .035, 0, -D / 2 + .03), (W * .98, .035, 0, D / 2 - .03), (.035, D * .98, -W / 2 + .03, 0), (.035, D * .98, W / 2 - .03, 0)):
            rbox(sx, sy, .03, x, y, z0 - .005, ORG, bevel=.01)
        ang = math.atan2(D * .7, W * .8)
        for sg in (-1, 1):
            rbox(math.hypot(W * .8, D * .7) * .96, .045, .03, 0, 0, z0 - .02, TRIM, bevel=.01, rot=(0, 0, sg * ang))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl(.025, .02, sx * W * .38, sy * D * .32, z0 - .02, TRIM, axis="Z", v=12)
        rbox(W * .46, .03, .012, 0, D * .26, z0 - .02, LED, bevel=.004)
        lf = prism([(x * 1.4, y * 1.4) for x, y in leaf], 0, .012, ORG, bevel=.003, seg=2); lf.location = (W * .28, -D * .2, z0 - .03); lf.rotation_euler = (math.pi, 0, 0)
    lid = PART[PART_before:]
    piv = bpy.data.objects.new("hinge", None); S.collection.objects.link(piv); piv.location = (0, D / 2, hb)
    for o in lid:
        o.parent = piv; o.location -= piv.location
    if open_:
        piv.rotation_euler = (math.radians(-108), 0, 0)
        # the light in the hold, spilling up the lid
        L2 = bpy.data.lights.new("up", "POINT"); L2.energy = 90; L2.color = tuple(lin(lc)); L2.shadow_soft_size = .3
        lo2 = bpy.data.objects.new("up", L2); S.collection.objects.link(lo2); lo2.location = (0, D * .05, hb - .1)
    # the game's light rig: warm key upper left, cool rim behind left, warm rim behind right, low fill
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.06, .07, .11, 1)
    for nm, loc, col, e, sz in (("key", (-3, -5, 6), "#ffe2c0", 900, 3), ("rimc", (-5, 3, 2.5), "#7cc8ff", 700, 2), ("rimw", (5, 3, 2), "#ffb070", 650, 2), ("fill", (3, -4, 1), "#aab8ff", 160, 4)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.size, ld.color = e, sz, lin(col)
        lo = bpy.data.objects.new(nm, ld); S.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = camera(50)
    aim(cam, (0, 0, .58), (-.55, -1, .62), float(os.environ.get('DIST', 3.75)))
    S.render.filepath = os.path.join(OUT, tier + ("-open" if open_ else "") + ".png")
    bpy.ops.render.render(write_still=True)


for t in TIERS:
    for st in STATES:
        build(t, st == "open")
