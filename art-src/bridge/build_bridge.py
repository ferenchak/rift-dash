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

WALL = lambda: M("wall", "#1c222c", 0.5, 0.5)
TRIM = lambda: M("trim", "#2e3846", 0.6, 0.45)
PAD = lambda: M("pad", "#262d38", 0.1, 0.8)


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
    e.inputs[6].default_value = (*[c * 0.18 for c in lin(col)], 1)
    e.inputs[7].default_value = (*lin(col), 1)
    L.new(e.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.9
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
# small lights along the top of the frame, and two struts in the upper corners
for i in range(9):
    x = -WX * 0.8 + i * WX * 0.2
    cyl(0.035, 0.05, x, D - 0.1, WZ1 + 0.14, CYA(), axis="Y", v=10)
for sx in (-1, 1):
    box(0.09, 0.14, 1.6, sx * (WX - 0.15), D - 0.12, WZ1 - 0.1, TRIM(), bevel=0.03, rot=(0, sx * math.radians(-50), 0))

# side walls: angled panels running back past the camera, with vents and status lights
for sx in (-1, 1):
    x0 = sx * hw * 1.02
    prism([(x0, D), (x0 + sx * 1.2, -0.5), (x0 + sx * 1.5, -0.5), (x0 + sx * 0.3, D)], -hh * 1.2, hh * 1.2, WALL(), bevel=0.02, seg=1)
    for k in range(5):
        z = -hh * 0.25 + k * 0.42
        box(0.03, 0.42, 0.06, x0 + sx * 0.25, D - 0.9, z, CYA() if k % 2 == 0 else AMB(), bevel=0.01,
            rot=(0, 0, sx * math.radians(-18)))

# ceiling: a sloped panel with a light bar
prism([(-hw * 1.4, D), (hw * 1.4, D), (hw * 1.4, 0.4), (-hw * 1.4, 0.4)], hh * 0.86, hh * 1.25, WALL(), bevel=0.03, seg=1)
box(hw * 1.2, 0.06, 0.03, 0, D - 0.55, hh * 0.86, CYA(), bevel=0.01)

# console: a sloped desk under the window with three displays, a centre radar, buttons and two handles
CZ = WZ0 - 0.06
prism([(-hw * 1.6, D - 0.05), (hw * 1.6, D - 0.05), (hw * 1.6, 1.1), (-hw * 1.6, 1.1)], -hh * 1.5, CZ, WALL(), bevel=0.04, seg=2)
deck = box(hw * 3.2, 1.6, 0.1, 0, D - 1.6, CZ - 0.28, PAD(), bevel=0.03, rot=(math.radians(-16), 0, 0))
box(hw * 3.2, 0.06, 0.04, 0, D - 0.06, CZ + 0.1, AMB(), bevel=0.01)           # amber lip under the glass
for i, (x, w, col, kind) in enumerate(((-hw * 0.62, hw * 0.46, "#4fd6c8", "grid"), (0, hw * 0.5, "#ffb24a", "grid"), (hw * 0.62, hw * 0.46, "#4fd6c8", "grid"))):
    sm = screen_mat("scr%d" % i, col, 18, kind)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, D - 0.82, CZ + 0.19), rotation=(math.radians(70), 0, 0))
    p = bpy.context.active_object
    p.scale = (w * 0.86, 0.3, 1)
    track(p, sm)
    box(w * 0.86 + 0.07, 0.05, 0.38, x, D - 0.70, CZ + 0.15, TRIM(), bevel=0.01, rot=(math.radians(-20), 0, 0))
for i in range(12):                                                            # button rows
    x = -hw * 0.9 + i * hw * 0.164
    for j, col in enumerate((CYA, AMB if i % 3 else RED)):
        cyl(0.028, 0.025, x, D - 1.35 - j * 0.12, CZ - 0.2 - j * 0.04, col(), axis="Z", v=10)
for sx in (-1, 1):                                                             # throttle handles
    cyl(0.025, 0.42, sx * hw * 0.88, 1.6, CZ - 0.25, MET(), axis="Z", v=12)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(sx * hw * 0.88, 1.6, CZ - 0.02))
    track(bpy.context.active_object, AMB() if sx < 0 else CYA(), smooth=True)

lights(scale=0.08, bg=(0.02, 0.025, 0.04))
for nm, loc, col, e in (("win", (0, D + 2, 0), (0.75, 0.85, 1.0), 110), ("dash", (0, D - 1.2, CZ + 0.6), (1.0, 0.7, 0.4), 30)):
    ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, 3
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
