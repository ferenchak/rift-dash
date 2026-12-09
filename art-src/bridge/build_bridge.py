"""Rift Breaker v4: the Ark's bridge, seen from the pilot's seat. The game is played through its window.

  Blender -b -P art-src/bridge/build_bridge.py -- <art_out_dir> [W H]

Writes bridge-<W>x<H>.webp: the cockpit with a fully transparent window, so the game draws the planet
backdrop and the field behind it, plus bridge-window.json with the window's rectangle in pixels (the field
should fit inside it) and the console rectangle (the steering strip goes there).
Default 1080x2340 (19.5:9 phones); pass 1536 2048 for tablets.
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
W, H = (int(a[1]), int(a[2])) if len(a) > 2 else (1080, 2340)
os.makedirs(OUT, exist_ok=True)
reset()
sc = bpy.context.scene

def panel_mat(name, col, seam="#0a0d12", scale=2.2, metal=0.55, rough=0.42):
    """Gunmetal plating: panel seams from a brick texture (colour and bump), a little per-panel tint."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    tc = N.new("ShaderNodeTexCoord")
    t = N.new("ShaderNodeTexBrick")
    t.inputs["Scale"].default_value = scale
    t.inputs["Color1"].default_value = (*lin(col), 1)
    t.inputs["Color2"].default_value = (*[c * 0.8 for c in lin(col)], 1)
    t.inputs["Mortar"].default_value = (*lin(seam), 1)
    t.inputs["Mortar Size"].default_value = 0.012
    t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 2.6, 1.3
    L.new(tc.outputs["Object"], t.inputs["Vector"])
    L.new(t.outputs["Color"], b.inputs["Base Color"])
    bm = N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.35; bm.invert = True
    L.new(t.outputs["Fac"], bm.inputs["Height"]); L.new(bm.outputs[0], b.inputs["Normal"])
    return m


WALL = lambda: panel_mat("wall", "#2a3240", metal=0.3, rough=0.62)
PAD = lambda: panel_mat("pad", "#323b4a", scale=3.0, metal=0.3, rough=0.55)
TRIM = lambda: M("trim", "#3c4656", 0.7, 0.35)
ORNG = lambda: M("orange", "#ff8a3a", 0.3, 0.35, coat=0.5)                        # the fleet's warm trim
TEAL = lambda: M("teal-glow", "#7ff8ee", 0, 0.3, "#4fd6c8", 4)
TEALD = lambda: M("teal-dim", "#2a8a84", 0, 0.3, "#3fb8ac", 1.2)
AMBG = lambda: M("amber-glow", "#ffd08a", 0, 0.3, "#ffa040", 4)
AMBD = lambda: M("amber-dim", "#a06a2a", 0, 0.3, "#ff9030", 1.1)
REDG = lambda: M("red-glow", "#ff8090", 0, 0.3, "#ff3050", 4)
GLASS = lambda: M("bezel", "#141920", 0.6, 0.25)


def screen_mat(name, col, scale, kind="grid"):
    """An emissive display: a grid, bars or a radar sweep, procedural (this is a render, not glTF)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.02, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.15
    tc = N.new("ShaderNodeTexCoord")
    if kind == "grid":
        t = N.new("ShaderNodeTexBrick")
        t.inputs["Scale"].default_value = scale
        t.inputs["Color1"].default_value = t.inputs["Color2"].default_value = (0, 0, 0, 1)
        t.inputs["Mortar"].default_value = (1, 1, 1, 1)
        t.inputs["Mortar Size"].default_value = 0.02
        t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 0.5, 0.5
        t.offset = 0.0
        L.new(tc.outputs["UV"], t.inputs["Vector"])
        src = t.outputs["Color"]
    else:   # bars: noise steps
        t = N.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = scale
        L.new(tc.outputs["UV"], t.inputs["Vector"])
        r = N.new("ShaderNodeMath"); r.operation = "GREATER_THAN"; L.new(t.outputs["Fac"], r.inputs[0]); r.inputs[1].default_value = 0.55
        src = r.outputs[0]
    e = N.new("ShaderNodeMix"); e.data_type = "RGBA"
    L.new(src, e.inputs[0])
    e.inputs[6].default_value = (*[c * 0.05 for c in lin(col)], 1)
    e.inputs[7].default_value = (*lin(col), 1)
    L.new(e.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.12
    return m


# camera at the pilot's eye, looking +y
cam = camera(19)
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 36
cam.location = (0, 0, 0)
cam.rotation_euler = (math.pi / 2, 0, 0)
sc.render.resolution_x, sc.render.resolution_y = W, H
asp = W / H
vh = math.tan(math.atan(18 / 19))            # half-height per unit depth
D = 3.0                                      # depth of the window wall
hh, hw = vh * D, vh * D * asp                # half-extent visible at the wall

# window: a rounded opening that leaves a frame on all sides, more below for the console
WX, WZ0, WZ1 = hw * 0.86, -hh * 0.52, hh * 0.80
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D + 0.15, 0))
wall = bpy.context.active_object
wall.scale = (hw * 3, 0.3, hh * 3)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D + 0.15, (WZ0 + WZ1) / 2))
hole = bpy.context.active_object
hole.scale = (WX * 2, 1.0, WZ1 - WZ0)
bpy.ops.object.transform_apply(scale=True)
bv = hole.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.32, 12
bv.affect = "EDGES"
bpy.context.view_layer.objects.active = hole
bpy.ops.object.modifier_apply(modifier="b")
bo = wall.modifiers.new("h", "BOOLEAN"); bo.object, bo.operation = hole, "DIFFERENCE"
bpy.context.view_layer.objects.active = wall
bpy.ops.object.modifier_apply(modifier="h")
bpy.data.objects.remove(hole)
track(wall, WALL(), bevel=0.04)
# a trim ring around the opening: the same rounded rect, slightly bigger, as a thin frame in front
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D - 0.02, (WZ0 + WZ1) / 2))
ring = bpy.context.active_object
ring.scale = (WX * 2 + 0.16, 0.12, WZ1 - WZ0 + 0.16)
bpy.ops.object.transform_apply(scale=True)
bv = ring.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.38, 12
bpy.context.view_layer.objects.active = ring
bpy.ops.object.modifier_apply(modifier="b")
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D - 0.02, (WZ0 + WZ1) / 2))
cut = bpy.context.active_object
cut.scale = (WX * 2, 0.5, WZ1 - WZ0)
bpy.ops.object.transform_apply(scale=True)
bv = cut.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.32, 12
bpy.context.view_layer.objects.active = cut
bpy.ops.object.modifier_apply(modifier="b")
bo = ring.modifiers.new("h", "BOOLEAN"); bo.object, bo.operation = cut, "DIFFERENCE"
bpy.context.view_layer.objects.active = ring
bpy.ops.object.modifier_apply(modifier="h")
bpy.data.objects.remove(cut)
track(ring, TRIM())
# an orange trim and a thin teal light line hugging the opening (the rim light the window throws back in)
def rounded_frame(grow, depth, y, m, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, (WZ0 + WZ1) / 2))
    o = bpy.context.active_object
    o.scale = (WX * 2 + grow, depth, WZ1 - WZ0 + grow)
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new("b", "BEVEL"); bv.width, bv.segments = bevel, 12
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="b")
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, (WZ0 + WZ1) / 2))
    c = bpy.context.active_object
    c.scale = (WX * 2, depth * 4, WZ1 - WZ0)
    bpy.ops.object.transform_apply(scale=True)
    bv = c.modifiers.new("b", "BEVEL"); bv.width, bv.segments = 0.32, 12
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.modifier_apply(modifier="b")
    bo = o.modifiers.new("h", "BOOLEAN"); bo.object, bo.operation = c, "DIFFERENCE"
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="h")
    bpy.data.objects.remove(c)
    track(o, m)


rounded_frame(0.03, 0.04, D - 0.1, TEAL(), 0.335)
rounded_frame(0.10, 0.05, D - 0.09, ORNG(), 0.36)

# recessed lamps along the top of the frame, a header display, and two struts in the upper corners
for i in range(7):
    x = -WX * 0.75 + i * WX * 0.25
    cyl(0.03, 0.04, x, D - 0.1, WZ1 + 0.13, GLASS(), axis="Y", v=16)
    cyl(0.018, 0.05, x, D - 0.11, WZ1 + 0.13, TEAL() if i != 3 else AMBG(), axis="Y", v=16)
for sx in (-1, 1):
    box(0.09, 0.14, 1.6, sx * (WX - 0.15), D - 0.12, WZ1 - 0.1, TRIM(), bevel=0.03, rot=(0, sx * math.radians(-50), 0))
    box(0.03, 0.15, 1.2, sx * (WX - 0.15), D - 0.13, WZ1 - 0.1, ORNG(), bevel=0.01, rot=(0, sx * math.radians(-50), 0))
    for k in range(3):                                                         # status pips on the struts
        t = 0.3 + k * 0.25
        cyl(0.014, 0.03, sx * (WX - 0.15) + sx * (t - 0.5) * 1.6 * math.sin(math.radians(50)) * -1 * -1, D - 0.2,
            WZ1 - 0.1 + (t - 0.5) * 1.6 * math.cos(math.radians(50)), [TEAL, AMBG, REDG][k](), axis="Y", v=10)

# side walls: angled panels running back past the camera, with vents and status lights
for sx in (-1, 1):
    x0 = sx * hw * 1.02
    prism([(x0, D), (x0 + sx * 1.2, -0.5), (x0 + sx * 1.5, -0.5), (x0 + sx * 0.3, D)], -hh * 1.2, hh * 1.2, WALL(), bevel=0.02, seg=1)
    for k in range(5):
        z = -hh * 0.25 + k * 0.42
        box(0.03, 0.42, 0.06, x0 + sx * 0.25, D - 0.9, z, TEAL() if k % 2 == 0 else AMBG(), bevel=0.01,
            rot=(0, 0, sx * math.radians(-18)))

# ceiling: a sloped panel with a light bar
prism([(-hw * 1.4, D), (hw * 1.4, D), (hw * 1.4, 0.4), (-hw * 1.4, 0.4)], hh * 0.86, hh * 1.25, WALL(), bevel=0.03, seg=1)
box(hw * 1.2, 0.06, 0.03, 0, D - 0.55, hh * 0.86, TEALD(), bevel=0.01)

# console: an instrument bank under the window and a calm plated desk below it (the steering strip goes there).
# The parts and the instrument pictures are the home cockpit's, so both views read as one room.
PART.clear()                                                                   # the frame above is done; the console brings its own materials
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cockpit"))
import build_cockpit as ck   # noqa
from mathutils import Matrix

hull, hull2 = ck.mat("hull", (.045, .060, .095), .85, .34, wear=True), ck.mat("hull2", (.085, .105, .155), .85, .30, wear=True)
deckm, black, steel = ck.mat("deck", (.022, .030, .050), .7, .42, wear=True), ck.mat("black", (.006, .008, .012), .1, .5), ck.mat("steel", (.42, .47, .54), 1, .24)
soft, gt, ga, gi = ck.mat("soft", emit=ck.TEAL, es=1.1), ck.mat("gt", emit=ck.TEAL, es=1.5), ck.mat("ga", emit=ck.AMBER, es=2.0), ck.mat("gi", emit=ck.ICE, es=1.4)
P = lambda x, y, d: Vector(((x - .5) * 2 * vh * asp * d, d, (.5 - y) * 2 * vh * d))
T = lambda x, y, z: Matrix.Translation((x, y, z))


class Surf:
    def __init__(s, top, bot):
        s.a, s.b = P(.5, *top), P(.5, *bot); s.len = (s.b - s.a).length; up = (s.a - s.b).normalized(); n = Vector((1, 0, 0)).cross(up)
        s.R = Matrix((Vector((1, 0, 0)), up, n)).transposed().to_4x4()
    def at(s, x, v):
        p = s.a.lerp(s.b, v); return T((x - .5) * 2 * vh * asp * p.y, p.y, p.z) @ s.R


bank, desk = Surf((.782, 2.80), (.868, 2.62)), Surf((.874, 2.60), (1.05, 1.95))
for s_ in (bank, desk): ck.box(s_.at(.5, .5) @ T(0, 0, -.05), hw * 4, s_.len * 1.3, .03, black, 0)
zt = P(.5, .772, D - .12)
ck.box(T(0, D - .16, zt.z - .03) @ Matrix.Rotation(math.pi / 2, 4, "X"), hw * 4, .07, .06, hull2, .014)
ck.beam((-hw * 2, D - .225, zt.z - .006), (hw * 2, D - .225, zt.z - .006), .010, .010, ck.mat("sill", emit=ck.AMBER, es=1.6), .002)
bh = bank.len * .80; items = [("s", "radar", bh * 1.5), ("d", "dialB", bh), ("s", "wave", bh * 2.1), ("d", "dialA", bh), ("s", "route", bh * 1.5)]
gap = .06; tot = sum(i[2] for i in items) + gap * 4; wide = 2 * vh * asp * bank.a.lerp(bank.b, .5).y; fit = min(1, wide * .985 / tot); x = -tot * fit / 2
for kind, pic, w in items:
    w *= fit; h = bh * fit; mw = bank.at(.5 + (x + w / 2) / wide, .5); x += w + gap * fit
    ck.box(mw, w + .042, h + .042, .016, hull2, .006, .022); up = mw @ T(0, 0, .016)
    if kind == "s":
        ck.ring(up, w, h, .016, .010, black, .016, .003); ck.picture(mw, w, h, pic, .018); ck.ring(up, w + .020, h + .020, .006, .003, soft, .022, .0006)
    else:
        ck.ring(up, h * .99, h * .99, .022, .012, steel, h * .49, .004); ck.picture(mw, h, h, pic, .018)
ww = 2 * vh * asp * desk.a.lerp(desk.b, .5).y
ck.box(desk.at(.5, .42) @ T(0, 0, -.012), ww * .70, desk.len * .62, .012, deckm, .003, .04)
ck.ring(desk.at(.5, .42) @ T(0, 0, -.004), ww * .70, desk.len * .62, .022, .020, hull2, .04, .006)
ck.ring(desk.at(.5, .42) @ T(0, 0, .002), ww * .70 - .012, desk.len * .62 - .012, .004, .004, soft, .036, .001)
for s_ in (-1, 1):
    for r_, v in enumerate((.22, .62)):
        m_ = desk.at(.5 + s_ * .455, v); ck.box(m_ @ T(0, 0, -.004), ww * .13, desk.len * .36, .014, hull if r_ else hull2, .005, .016)
        for q in range(3): ck.box(m_ @ T((q - 1) * .062, .05, .010), .036, .012, .004, (gt, ga, gi)[(q + r_) % 3], .001, .005)
        for q in range(4): ck.box(m_ @ T(0, .01 - .024 * q, .009), ww * .085, .008, .003, black, 0)

for nm, loc, col, e, sz in (("win", (0, D + 2, 0), (0.75, 0.85, 1.0), 110, 3), ("dash", (0, D - 1.3, zt.z + .9), (1.0, 0.74, 0.5), 14, 1.2),
                            ("rimL", (-hw * 1.3, D - 0.6, 0.4), (0.35, 0.95, 0.9), 26, 1.2), ("rimR", (hw * 1.3, D - 0.6, 0.4), (0.35, 0.95, 0.9), 26, 1.2),
                            ("top", (0, D - 0.8, WZ1 + 0.7), (0.4, 0.9, 1.0), 10, 2), ("cab", (0, .2, .6), (.6, .75, 1), 22, 1.6)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, sz
    lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = loc
    tgt = Vector((0, 2.5, zt.z - .3)) if nm in ("dash", "cab") else Vector((0, 0, 0))
    lo.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.02, .03, .05, 1)
eevee((W, H), samples=64, transparent=True)                                     # sets the size and the output format
sc.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", True) for d in pr.devices]; sc.cycles.device = "GPU"
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.sample_clamp_indirect = 200, True, 4
sc.render.filepath = os.path.join(OUT, "bridge-%dx%d.webp" % (W, H))
bpy.ops.render.render(write_still=True)


def px(p):
    v = world_to_camera_view(sc, cam, Vector(p))
    return round(v.x * W), round((1 - v.y) * H)


bpy.context.view_layer.update()
x0, y0 = px((-WX, D, WZ1))
x1, y1 = px((WX, D, WZ0))
info = {"size": [W, H], "window": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "radius": round(0.32 / (2 * hw) * W)},
        "console": {"x": 0, "y": y1, "w": W, "h": H - y1},
        "note": "The window is transparent: draw the planet backdrop full-screen, the field inside 'window', the bridge on top; steer from 'console'."}
json.dump(info, open(os.path.join(OUT, "bridge-%dx%d.json" % (W, H)), "w"), indent=1)
print("BRIDGE", info)
