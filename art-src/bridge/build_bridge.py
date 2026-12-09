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
    t.inputs["Brick Width"].default_value, t.inputs["Row Height"].default_value = 0.9, 0.45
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

# console: a sloped desk under the window with three live displays, gauges, switch banks and two handles
CZ = WZ0 - 0.06
prism([(-hw * 1.6, D - 0.05), (hw * 1.6, D - 0.05), (hw * 1.6, 1.1), (-hw * 1.6, 1.1)], -hh * 1.5, CZ, WALL(), bevel=0.04, seg=2)
DECK = math.radians(-16)
deck = box(hw * 3.2, 1.6, 0.1, 0, D - 1.6, CZ - 0.28, PAD(), bevel=0.03, rot=(DECK, 0, 0))
box(hw * 3.2, 0.07, 0.05, 0, D - 0.06, CZ + 0.1, ORNG(), bevel=0.015)              # orange sill under the glass
box(hw * 3.2, 0.02, 0.012, 0, D - 0.1, CZ + 0.075, TEAL(), bevel=0.0)


def flat(o, rx, rz=0.0):
    """Lay a part in a tilted plane, turned by rz within it. kit.box() applies its transform, so pivot on the part's own centre first."""
    if o.location.length < 1e-6:
        for x in bpy.context.view_layer.objects:
            x.select_set(x is o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    o.rotation_mode = "ZYX"
    o.rotation_euler = (rx, 0, rz)
    return o


SA = math.radians(70)
SU, SV, SN = Vector((1, 0, 0)), Vector((0, math.cos(SA), math.sin(SA))), Vector((0, -math.sin(SA), math.cos(SA)))


def screen(x, w, col, kind):
    org = Vector((x, D - 0.82, CZ + 0.19))
    at = lambda u, v, dn=0.006: org + SU * u + SV * v + SN * dn
    hiM, loM = (TEAL(), TEALD()) if col == "teal" else (AMBG(), AMBD())
    sm = screen_mat("scr-" + kind, "#4fd6c8" if col == "teal" else "#ffb24a", 22, "grid")
    bpy.ops.mesh.primitive_plane_add(size=1, location=org, rotation=(SA, 0, 0))
    p = bpy.context.active_object
    p.scale = (w * 0.86, 0.3, 1)
    track(p, sm)
    box(w * 0.86 + 0.07, 0.05, 0.38, x, D - 0.70, CZ + 0.15, GLASS(), bevel=0.012, rot=(math.radians(-20), 0, 0))
    box(w * 0.86 + 0.08, 0.02, 0.012, x, D - 0.69, CZ + 0.33, ORNG(), bevel=0.004, rot=(math.radians(-20), 0, 0))
    hw_ = w * 0.43
    if kind == "radar":
        for r_, m_ in ((0.045, loM), (0.09, loM), (0.13, hiM)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r_, minor_radius=0.0035, major_segments=64, minor_segments=6, location=at(0, 0))
            track(flat(bpy.context.active_object, SA), m_)
        for rz in (0, math.pi / 2):
            flat(box(0.27, 0.003, 0.002, *at(0, 0), loM, bevel=0), SA, rz)
        for k in range(10):                                                    # the sweep: a fan of fading lines
            o = box(0.13, 0.004, 0.002, *at(math.cos(0.7 + k * 0.06) * 0.065, math.sin(0.7 + k * 0.06) * 0.065, 0.007), hiM if k > 6 else loM, bevel=0)
            flat(o, SA, 0.7 + k * 0.06)
        for u, v in ((0.05, 0.07), (-0.08, -0.03), (0.02, -0.1), (0.1, -0.02)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=at(u, v, 0.008), segments=12, ring_count=6)
            track(bpy.context.active_object, REDG() if u < 0 else hiM, smooth=True)
        for k in range(4):                                                     # readouts at the sides
            box(0.05, 0.004, 0.012, *at(-hw_ + 0.05, 0.1 - k * 0.04), hiM if k == 0 else loM, bevel=0)
            box(0.04, 0.004, 0.012, *at(hw_ - 0.045, 0.1 - k * 0.04), loM, bevel=0)
    elif kind == "bars":
        n = 12
        for k in range(n):
            h_ = 0.04 + 0.16 * abs(math.sin(k * 1.7 + 0.4)) * (0.5 + 0.5 * math.sin(k * 0.5))
            u = -hw_ + 0.03 + k * (2 * hw_ - 0.06) / (n - 1)
            o = box(0.016, h_, 0.004, *at(u, -0.12 + h_ / 2), hiM if k % 4 == 1 else loM, bevel=0)
            flat(o, SA)
        prev = None
        for k in range(40):                                                    # waveform across the top
            u = -hw_ + 0.02 + k * (2 * hw_ - 0.04) / 39
            v = 0.09 + 0.03 * math.sin(k * 0.55) * math.cos(k * 0.13)
            if prev:
                du, dv = u - prev[0], v - prev[1]
                o = box(math.hypot(du, dv) + 0.003, 0.0045, 0.003, *at((u + prev[0]) / 2, (v + prev[1]) / 2, 0.008), hiM, bevel=0)
                flat(o, SA, math.atan2(dv, du))
            prev = (u, v)
        o = box(2 * hw_ - 0.02, 0.0025, 0.002, *at(0, 0.045), loM, bevel=0); flat(o, SA)
    else:                                                                      # route map: a dotted path, planet, the Ark marker
        for k in range(26):
            t = k / 25
            u, v = -hw_ + 0.04 + t * (2 * hw_ - 0.08), -0.08 + 0.15 * math.sin(t * math.pi) * 0.9
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006 if k % 5 else 0.011, location=at(u, v, 0.007), segments=10, ring_count=5)
            track(bpy.context.active_object, hiM if t < 0.45 else loM, smooth=True)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.035, minor_radius=0.004, major_segments=48, minor_segments=6, location=at(hw_ - 0.04, -0.08))
        track(flat(bpy.context.active_object, SA), hiM)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.022, depth=0.003, location=at(hw_ - 0.04, -0.08))
        track(flat(bpy.context.active_object, SA), loM)
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.02, radius2=0, depth=0.004, location=at(-hw_ + 0.04 + 0.45 * (2 * hw_ - 0.08), 0.055, 0.009))
        track(flat(bpy.context.active_object, SA, -0.4), AMBG())
        for k in range(3):
            box(0.06, 0.004, 0.012, *at(-hw_ + 0.06, 0.11 - k * 0.035), hiM if k == 0 else loM, bevel=0)


screen(-hw * 0.62, hw * 0.46, "teal", "radar")
screen(0, hw * 0.5, "amber", "bars")
screen(hw * 0.62, hw * 0.46, "teal", "route")

# on the console top, in front of the displays: a gauge in each gap, a lit switch bank along the front
def gauge(x, y, r, m, frac, tilt=math.radians(62)):
    c = Vector((x, y, CZ + r * 1.25))
    n = Vector((0, -math.sin(tilt), math.cos(tilt)))
    box(r * 1.6, 0.06, r * 1.25, x, y + 0.05, CZ + r * 0.6, GLASS(), bevel=0.01)                 # pedestal
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r * 1.15, depth=0.03, location=c)
    track(flat(bpy.context.active_object, tilt), TRIM())
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.15, minor_radius=r * 0.06, major_segments=48, minor_segments=6, location=c + n * 0.016)
    track(flat(bpy.context.active_object, tilt), ORNG())
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=0.034, location=c + n * 0.002)
    track(flat(bpy.context.active_object, tilt), GLASS())
    for k in range(9):                                                         # tick marks, lit up to the reading
        a_ = math.pi * (1.25 - 1.5 * k / 8)
        o = box(r * 0.16, r * 0.05, 0.004, *(c + n * 0.02 + Vector((math.cos(a_) * r * 0.78, 0, 0)) + Vector((0, math.cos(tilt), math.sin(tilt))) * (math.sin(a_) * r * 0.78)),
                m if k / 8 <= frac else TRIM(), bevel=0)
        flat(o, tilt, a_)
    a_ = math.pi * (1.25 - 1.5 * frac)
    o = box(r * 0.7, r * 0.07, 0.006, *(c + n * 0.024 + Vector((math.cos(a_) * r * 0.33, 0, 0)) + Vector((0, math.cos(tilt), math.sin(tilt))) * (math.sin(a_) * r * 0.33)), REDG(), bevel=0)
    flat(o, tilt, a_)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.12, location=c + n * 0.026, segments=12, ring_count=6)
    track(bpy.context.active_object, ORNG(), smooth=True)


gauge(-hw * 0.317, 2.2, 0.085, TEAL(), 0.7)
gauge(hw * 0.317, 2.2, 0.085, AMBG(), 0.4)
caps = [TEAL, AMBG, TEAL, TEAL, REDG, TEAL, AMBG, TEAL, TEAL, AMBG, TEAL, REDG]
for i in range(12):                                                            # switch bank: lit caps over toggles
    x = -0.62 + i * 0.1127
    box(0.085, 0.09, 0.03, x, 1.86, CZ + 0.015, GLASS(), bevel=0.01, rot=(math.radians(-25), 0, 0))
    box(0.05, 0.034, 0.018, x, 1.88, CZ + 0.035, caps[i](), bevel=0.006, rot=(math.radians(-25), 0, 0))
    cyl(0.008, 0.05, x, 1.84, CZ + 0.05, MET(), axis="Z", v=8)
box(1.4, 0.012, 0.01, 0, 1.92, CZ + 0.002, TEALD(), bevel=0)
for sx in (-1, 1):                                                             # throttle handles
    cyl(0.025, 0.42, sx * hw * 0.88, 1.6, CZ - 0.25, MET(), axis="Z", v=12)
    cyl(0.032, 0.05, sx * hw * 0.88, 1.6, CZ - 0.1, ORNG(), axis="Z", v=16)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(sx * hw * 0.88, 1.6, CZ - 0.02))
    track(bpy.context.active_object, AMBG() if sx < 0 else TEAL(), smooth=True)

lights(scale=0.08, bg=(0.02, 0.025, 0.04))
for nm, loc, col, e, sz in (("win", (0, D + 2, 0), (0.75, 0.85, 1.0), 110, 3), ("dash", (0, D - 1.2, CZ + 0.6), (1.0, 0.7, 0.4), 22, 3),
                            ("rimL", (-hw * 1.3, D - 0.6, 0.4), (0.35, 0.95, 0.9), 26, 1.2), ("rimR", (hw * 1.3, D - 0.6, 0.4), (0.35, 0.95, 0.9), 26, 1.2),
                            ("scr", (0, D - 1.0, CZ + 0.05), (1.0, 0.75, 0.45), 6, 1.5), ("top", (0, D - 0.8, WZ1 + 0.7), (0.4, 0.9, 1.0), 10, 2)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, sz
    lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
eevee((W, H), samples=64, transparent=True)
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
