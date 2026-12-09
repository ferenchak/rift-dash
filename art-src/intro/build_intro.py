"""Rift Breaker v3: the launch cinematic, 14 s at 24 fps, why the skiff flies out at all.

Headless:
  Blender -b -P art-src/intro/build_intro.py -- <skiff.glb> <meteor_glb_dir> <frames_dir> <W> <H> [first last]

Beats (captions are shown by the game, see public/intro/captions.json):
  0.0-3.5   Earth orbit at night side dawn. A red star ahead pulses: the signal from Proxima b.
  3.5-7.0   The skiff Long Shot lights its engines and pulls away; Earth falls behind.
  7.0-10.5  The fold drive: stars stretch into streaks, the empty distance is skipped.
  10.5-14   A white flash, drop-out in front of a dense stream of rock: the first field.
<skiff.glb> is the cast skiff (art-v2-cast: public/models/cast/skiff.glb); <meteor_glb_dir> holds uncompressed
meteor GLBs as build_meteors.py writes them (before gltf-transform). Frames go to <frames_dir>/f####.png;
encode with ffmpeg (see art-src/intro/README.md).
"""
import bpy, sys, os, math, random
from mathutils import Vector, Euler

a = sys.argv[sys.argv.index("--") + 1:]
SKIFF, METEORS, OUT, W, H = a[0], a[1], a[2], int(a[3]), int(a[4])
F0, F1 = (int(a[5]), int(a[6])) if len(a) > 6 else (1, 336)
FPS = 24
T_SIGNAL, T_IGNITE, T_FOLD, T_DROP, T_END = 1, 85, 169, 253, 336
rnd = random.Random(42)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = "BLENDER_EEVEE"
S.eevee.taa_render_samples = 24
try:
    S.render.use_motion_blur = True
    S.render.motion_blur_shutter = 0.6
except AttributeError:
    pass
S.render.fps = FPS
S.frame_start, S.frame_end = F0, F1
S.render.resolution_x, S.render.resolution_y = W, H
S.view_settings.view_transform = "AgX"
S.render.image_settings.file_format = "PNG"
S.render.filepath = os.path.join(OUT, "f")
world = bpy.data.worlds.new("w")
S.world = world
world.use_nodes = True
BG = world.node_tree.nodes["Background"]
BG.inputs[0].default_value = (0.004, 0.006, 0.014, 1)


def key(obj, path, frame, value, index=-1):
    """Set a property and keyframe it."""
    if path.startswith("data."):
        obj, path = obj.data, path[5:]
    target, attr = obj, path
    if "." in path:
        head, attr = path.rsplit(".", 1)
        for p in head.split("."):
            target = getattr(target, p)
    if index >= 0:
        getattr(target, attr)[index] = value
    else:
        setattr(target, attr, value)
    obj.keyframe_insert(data_path=path, frame=frame, index=index)


def node_key(sock, frame, value):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = m.node_tree.nodes
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*color, 1)
    e.inputs[1].default_value = strength
    m.node_tree.links.new(e.outputs[0], N["Material Output"].inputs[0])
    return m, e


def ico(name, loc, r, mat, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    return o


def sphere(name, loc, r, mat, seg=96):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    o.name = name
    o.data.materials.append(mat)
    return o


def show_between(obj, f_on, f_off):
    for f, hide in ((F0 - 1, True), (f_on, False), (f_off, True)):
        if f is None:
            continue
        obj.hide_render = hide
        obj.keyframe_insert("hide_render", frame=max(f, 0))
        obj.hide_viewport = hide
        obj.keyframe_insert("hide_viewport", frame=max(f, 0))
    if f_on <= F0:
        pass


# ---------------------------------------------------------------- Earth and Moon
def earth_mat():
    m = bpy.data.materials.new("earth")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.06, 12
    land = N.new("ShaderNodeMapRange")
    L.new(nz.outputs[0], land.inputs[0])
    land.inputs[1].default_value, land.inputs[2].default_value = 0.52, 0.535
    mx = N.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    L.new(land.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value = (0.006, 0.025, 0.08, 1)
    mx.inputs[7].default_value = (0.16, 0.15, 0.07, 1)
    cl = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], cl.inputs["Vector"])
    cl.inputs["Scale"].default_value, cl.inputs["Detail"].default_value, cl.inputs["Distortion"].default_value = 0.12, 12, 0.7
    cm = N.new("ShaderNodeMapRange")
    L.new(cl.outputs[0], cm.inputs[0])
    cm.inputs[1].default_value, cm.inputs[2].default_value = 0.55, 0.72
    mx2 = N.new("ShaderNodeMix")
    mx2.data_type = "RGBA"
    L.new(cm.outputs[0], mx2.inputs[0])
    L.new(mx.outputs[2], mx2.inputs[6])
    mx2.inputs[7].default_value = (0.95, 0.96, 1.0, 1)
    L.new(mx2.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return m


def atmo_mat():
    m = bpy.data.materials.new("atmo")
    m.use_nodes = True
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attr, val)
        except (AttributeError, TypeError):
            pass
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.5
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    L.new(lw.outputs["Facing"], pw.inputs[0])
    pw.inputs[1].default_value = 4.0
    e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = (0.25, 0.55, 1.0, 1)
    e.inputs[1].default_value = 3.0
    t = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], mx.inputs[0])
    L.new(t.outputs[0], mx.inputs[1])
    L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs[0])
    return m


earth = sphere("earth", (0, 70, -66), 60, earth_mat(), 160)
atm = sphere("atmo", (0, 70, -66), 61.2, atmo_mat(), 96)
atm.parent = earth
atm.location = (0, 0, 0)
moon_m = bpy.data.materials.new("moon")
moon_m.use_nodes = True
moon_m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.3, 0.29, 0.27, 1)
moon = sphere("moon", (-34, 120, 10), 3.2, moon_m, 64)
# Earth and Moon fall behind once the engines are lit, and are gone in the fold
key(earth, "location", T_IGNITE + 12, (0, 70, -66))
key(earth, "location", T_FOLD + 10, (0, 40, -110))
key(moon, "location", T_IGNITE + 12, (-34, 120, 10))
key(moon, "location", T_FOLD + 10, (-60, 40, 0))
for o in (earth, atm, moon):
    show_between(o, F0, T_FOLD + 20)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
S.collection.objects.link(sun)
sun.data.energy, sun.data.color = 3.5, (1.0, 0.95, 0.88)
sun.rotation_euler = (math.radians(55), math.radians(-25), math.radians(-35))

# ---------------------------------------------------------------- stars: one field that stretches in the fold
star_m, _ = emit_mat("star", (0.85, 0.9, 1.0), 6.0)
field = bpy.data.objects.new("field", None)
S.collection.objects.link(field)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
proto = bpy.context.active_object
proto.data.materials.append(star_m)
star_me = proto.data
bpy.data.objects.remove(proto)
for i in range(1400):
    ang, rad = rnd.uniform(0, 6.283), 35 + rnd.random() ** 0.6 * 220
    o = bpy.data.objects.new("s%d" % i, star_me)
    S.collection.objects.link(o)
    o.parent = field
    o.location = (math.cos(ang) * rad, rnd.uniform(-60, 900), math.sin(ang) * rad * 0.8 + 20)
    s = rnd.uniform(0.1, 0.35) * (rad / 120) ** 0.8
    o.scale = (s, s, s)
key(field, "scale", T_FOLD, (1, 1, 1))
key(field, "scale", T_FOLD + 30, (1, 12, 1))
key(field, "scale", T_DROP - 4, (1, 20, 1))
key(field, "scale", T_DROP + 2, (1, 1, 1))
key(field, "location", T_FOLD, (0, 0, 0))
key(field, "location", T_DROP - 4, (0, -9000, 0))
key(field, "location", T_DROP + 2, (0, 0, 0))
key(field, "location", T_END, (0, -40, 0))

# the fold tunnel: thin streaks that rush past the ship while the drive skips the empty distance
streak_m, _ = emit_mat("streak", (0.7, 0.85, 1.0), 5.0)
tunnel = bpy.data.objects.new("tunnel", None)
S.collection.objects.link(tunnel)
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1, depth=1)
proto = bpy.context.active_object
proto.data.materials.append(streak_m)
st_me = proto.data
bpy.data.objects.remove(proto)
for i in range(700):
    ang, rad = rnd.uniform(0, 6.283), 5 + rnd.random() ** 0.7 * 45
    o = bpy.data.objects.new("t%d" % i, st_me)
    S.collection.objects.link(o)
    o.parent = tunnel
    o.rotation_euler = (math.radians(90), 0, 0)
    L, w = rnd.uniform(20, 90), rnd.uniform(0.012, 0.035) * (1 + rad / 40)
    o.scale = (w, w, L)
    o.location = (math.cos(ang) * rad, rnd.uniform(0, 2600), math.sin(ang) * rad * 0.8)
key(tunnel, "location", T_FOLD + 2, (0, 0, 0))
key(tunnel, "location", T_DROP - 2, (0, -2600, 0))
for fc in tunnel.animation_data.action.fcurves if hasattr(tunnel.animation_data.action, "fcurves") else []:
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
show_between(tunnel, T_FOLD + 2, T_DROP - 1)
for o in tunnel.children:
    show_between(o, T_FOLD + 2, T_DROP - 1)

# the signal: a red star ahead that pulses, with rings going out from it
beacon_m, beacon_e = emit_mat("beacon", (1.0, 0.25, 0.12), 30)
beacon = ico("proxima", (14, 600, 95), 2.2, beacon_m)
for f in range(T_SIGNAL, T_IGNITE + 30, 18):
    node_key(beacon_e.inputs[1], f, 30)
    node_key(beacon_e.inputs[1], f + 5, 160)
    node_key(beacon_e.inputs[1], f + 12, 30)
show_between(beacon, F0, T_FOLD + 6)
ring_m, ring_e = emit_mat("ring", (1.0, 0.35, 0.2), 0)
for k in range(3):
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.03, location=(14, 600, 95), rotation=(math.radians(90), 0, 0))
    rg = bpy.context.active_object
    rg.data.materials.append(ring_m)
    f = T_SIGNAL + 6 + k * 22
    key(rg, "scale", f, (2, 2, 2))
    key(rg, "scale", f + 30, (40, 40, 40))
    show_between(rg, f, f + 30)
for f in range(T_SIGNAL, T_IGNITE, 22):
    node_key(ring_e.inputs[1], f + 6, 12)
    node_key(ring_e.inputs[1], f + 26, 0)

# ---------------------------------------------------------------- the skiff
ship = bpy.data.objects.new("ship", None)
S.collection.objects.link(ship)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SKIFF)
for o in set(bpy.data.objects) - before:
    if o.type == "MESH":
        o.parent = ship
        o.rotation_euler = (0, 0, math.radians(90))   # the skiff nose is +X: turn it to +Y, engines at the back
        o.location = (0, 0, 0)
core_m, core_e = emit_mat("core", (1.0, 0.42, 0.1), 4)
core = ico("core", (0, 0.1, 0.3), 0.12, core_m, 3)
core.parent = ship
cl = bpy.data.objects.new("corel", bpy.data.lights.new("corel", "POINT"))
S.collection.objects.link(cl)
cl.parent = ship
cl.location = (0, 0.1, 0.6)
cl.data.energy, cl.data.color = 25, (1.0, 0.55, 0.2)
eng_m, eng_e = emit_mat("engine", (0.25, 0.6, 1.0), 0)
flames = []
for x in (-0.42, 0.42):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.085, radius2=0.0, depth=0.8, location=(x, -1.35, 0.02),
                                    rotation=(math.radians(90), 0, 0))
    fl = bpy.context.active_object
    fl.data.materials.append(eng_m)
    fl.parent = ship
    flames.append(fl)
el = bpy.data.objects.new("engl", bpy.data.lights.new("engl", "POINT"))
S.collection.objects.link(el)
el.parent = ship
el.location = (0, -1.6, 0.1)
el.data.color = (0.45, 0.8, 1.0)
node_key(eng_e.inputs[1], T_IGNITE, 0)
node_key(eng_e.inputs[1], T_IGNITE + 6, 9)
node_key(eng_e.inputs[1], T_IGNITE + 14, 5)
node_key(eng_e.inputs[1], T_FOLD, 6)
node_key(eng_e.inputs[1], T_DROP, 10)
node_key(eng_e.inputs[1], T_DROP + 20, 4)
for fl in flames:
    key(fl, "scale", F0, (0.001, 0.001, 0.001))
    key(fl, "scale", T_IGNITE, (0.001, 0.001, 0.001))
    key(fl, "scale", T_IGNITE + 8, (1.3, 1.3, 1.6))
    key(fl, "scale", T_FOLD, (1.1, 1.1, 1.2))
    key(fl, "scale", T_DROP - 6, (1.4, 1.4, 3.0))
    key(fl, "scale", T_DROP + 12, (1.0, 1.0, 0.9))
key(el, "data.energy", T_IGNITE, 0)
key(el, "data.energy", T_IGNITE + 6, 300)
key(el, "data.energy", T_FOLD, 180)
# the ship idles, then surges forward, shakes in the fold, and settles at drop-out
key(ship, "location", F0, (0, 0, 0))
key(ship, "location", T_IGNITE, (0, 0.2, 0))
key(ship, "location", T_IGNITE + 20, (0, 1.6, 0.1))
key(ship, "location", T_FOLD, (0, 0.8, 0))
key(ship, "location", T_DROP, (0, 0.4, 0))
key(ship, "location", T_END, (0, 0.6, 0.15))
key(ship, "rotation_euler", F0, (0, math.radians(-4), 0))
key(ship, "rotation_euler", T_IGNITE, (math.radians(2), 0, 0))
key(ship, "rotation_euler", T_FOLD, (0, math.radians(3), 0))
key(ship, "rotation_euler", T_END, (math.radians(-3), math.radians(-6), 0))
for f in range(T_FOLD + 4, T_DROP - 2, 3):   # fold shake
    key(ship, "location", f, (rnd.uniform(-0.03, 0.03), 0.8 - 0.4 * (f - T_FOLD) / (T_DROP - T_FOLD), rnd.uniform(-0.03, 0.03)))

# ---------------------------------------------------------------- drop-out: the first dense field
rocks = bpy.data.objects.new("rocks", None)
S.collection.objects.link(rocks)
stream = ["m-pebble", "m-chondrite", "m-fusion", "m-dust", "m-carbon", "m-ice-pebble", "m-iron-small", "m-glass"]
protos = []
for kid in stream:
    f = os.path.join(METEORS, kid + ".glb")
    if not os.path.exists(f):
        continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            protos.append(o)
        else:
            bpy.data.objects.remove(o)
for i in range(46):
    p = rnd.choice(protos)
    o = bpy.data.objects.new("r%d" % i, p.data)
    S.collection.objects.link(o)
    o.parent = rocks
    y = rnd.uniform(14, 90)
    side = rnd.uniform(1.6, 3.5 + y * 0.18)
    ang = rnd.uniform(0, 6.283)
    o.location = (math.cos(ang) * side, y, math.sin(ang) * side * 0.6 + 0.6)
    s = rnd.uniform(0.35, 1.3) * (1 + y / 60)
    o.scale = (s, s, s)
    o.rotation_euler = (rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
    key(o, "rotation_euler", T_END, (o.rotation_euler.x + rnd.uniform(-1, 1), o.rotation_euler.y + rnd.uniform(-1, 1), o.rotation_euler.z))
    show_between(o, T_DROP, None)
for p in protos:
    p.hide_render = p.hide_viewport = True
key(rocks, "location", T_DROP, (0, 6, 0))
key(rocks, "location", T_END, (0, -4, 0))

# ---------------------------------------------------------------- flash at drop-out
node_key(BG.inputs[1], T_DROP - 5, 1.0)
node_key(BG.inputs[1], T_DROP - 1, 260.0)
node_key(BG.inputs[1], T_DROP + 4, 40.0)
node_key(BG.inputs[1], T_DROP + 12, 1.0)

# ---------------------------------------------------------------- camera
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
S.collection.objects.link(cam)
S.camera = cam
cam.data.sensor_fit = "AUTO"
cam.data.clip_end = 3000
portrait = H > W
tgt = bpy.data.objects.new("tgt", None)
S.collection.objects.link(tgt)
c = cam.constraints.new("TRACK_TO")
c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
zoom = 0.78 if portrait else 1.0   # portrait frames are narrow: pull the lens wider
for f, loc, look, lens in ((F0, (3.6, -7.5, 2.4), (0, 6, 1.2), 30),
                           (T_IGNITE, (2.4, -5.4, 1.5), (0, 6, 0.6), 30),
                           (T_IGNITE + 24, (1.6, -5.0, 1.1), (0, 8, 0.5), 28),
                           (T_FOLD, (1.2, -4.4, 0.9), (0, 10, 0.4), 26),
                           (T_DROP - 4, (0.6, -3.6, 0.7), (0, 10, 0.3), 18),
                           (T_DROP + 6, (1.2, -5.0, 1.4), (0, 14, 1.0), 26),
                           (T_END, (1.8, -6.2, 2.2), (0, 18, 1.2), 28)):
    key(cam, "location", f, loc)
    key(tgt, "location", f, look)
    key(cam, "data.lens", f, lens * zoom)

os.makedirs(OUT, exist_ok=True)
if os.environ.get("INTRO_FRAMES"):   # quick look: only these frames
    for f in map(int, os.environ["INTRO_FRAMES"].split(",")):
        S.frame_set(f)
        S.render.filepath = os.path.join(OUT, "t%04d.png" % f)
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
