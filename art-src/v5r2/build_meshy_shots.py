"""Rift Breaker v5r2: the Meshy Ark and platform in the clips, the story frames and the victory card.

  python (bpy 5.3) build_meshy_shots.py -- <decoded glb dir> <route dir> <out dir> <what...>

  what: launch | return   PNG frames to <out>/<clip>/f####.png (24 fps, 96 frames), encode with ffmpeg (see README)
        story             ark-depart/pull/arrive/decide.png, 1080x2340, transparent
        victory           victory-ship.png, 900x700, transparent: the platform lit for the victory card
The GLBs are meshopt-compressed in the repo; decode them first (node /tmp/gt/dec.mjs <in dir> <out dir>).
Cycles on the CPU (EEVEE does not run headless here). CLIP_FRAMES=1,30,96 renders only those frames.
"""
import bpy, sys, os, math, random
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
GLB, ROUTE, OUT = a[:3]
WHAT = a[3:]
FPS, N = 24, 96
DEBUG = os.environ.get("CLIP_FRAMES")


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def imp(name, scale, rotz=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GLB, name))
    objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.scale = (scale,) * 3
    root.rotation_euler = (0, 0, rotz)
    return root, [o for o in objs if o.type == "MESH"]


def emit_mat(name, col, strength, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N_, L = m.node_tree.nodes, m.node_tree.links
    N_.remove(N_["Principled BSDF"])
    em = N_.new("ShaderNodeEmission"); em.inputs[0].default_value = (*lin(col), 1); em.inputs[1].default_value = strength
    out = N_["Material Output"]
    if alpha is None:
        L.new(em.outputs[0], out.inputs[0])
    else:   # soft edges: facing the camera = solid, the silhouette fades out
        lw = N_.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
        inv = N_.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        L.new(lw.outputs["Facing"], inv.inputs[1])
        mul = N_.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = alpha
        L.new(inv.outputs[0], mul.inputs[0])
        tr, mx = N_.new("ShaderNodeBsdfTransparent"), N_.new("ShaderNodeMixShader")
        L.new(mul.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs[0])
    return m, em.inputs[1]


def sun(frm, e, col):
    ld = bpy.data.lights.new("s", "SUN"); ld.energy, ld.color = e, col; ld.angle = math.radians(2)
    lo = bpy.data.objects.new("s", ld); bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = (-Vector(frm)).to_track_quat("-Z", "Y").to_euler()
    return lo


def light_rig(k=1.0):
    sun((-0.7, -0.5, 0.6), 4.2 * k, (1.0, 0.92, 0.82))      # warm key, front left, above
    sun((0.8, 1.0, 0.25), 3.0 * k, (0.5, 0.72, 1.0))        # cool rim from behind
    sun((0.3, -0.6, -0.7), 0.5 * k, (0.6, 0.65, 0.8))       # low fill from below


def world(dark=(0.004, 0.005, 0.01), stars=True):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N_, L = w.node_tree.nodes, w.node_tree.links
    bg = N_["Background"]; bg.inputs[0].default_value = (*dark, 1)
    if stars:
        tc = N_.new("ShaderNodeTexCoord"); v = N_.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 300
        L.new(tc.outputs["Generated"], v.inputs["Vector"])
        st = N_.new("ShaderNodeMapRange"); L.new(v.outputs["Distance"], st.inputs[0])
        st.inputs[1].default_value, st.inputs[2].default_value, st.inputs[3].default_value, st.inputs[4].default_value = 0.035, 0.0, 0.0, 4.0
        mx = N_.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.inputs[0].default_value = 1
        mx.inputs[6].default_value = (*dark, 1)
        cc = N_.new("ShaderNodeCombineColor")
        for i in range(3):
            L.new(st.outputs[0], cc.inputs[i])
        L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], bg.inputs[0])
    lp = N_.new("ShaderNodeLightPath"); mr = N_.new("ShaderNodeMapRange")
    L.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); mr.inputs[3].default_value, mr.inputs[4].default_value = 0.0, 1.0
    L.new(mr.outputs[0], bg.inputs[1])


def backdrop(path, dist=1400, h=2.0, lift=0.0):
    img = bpy.data.images.load(path)
    m = bpy.data.materials.new("bd"); m.use_nodes = True
    N_, L = m.node_tree.nodes, m.node_tree.links
    N_.remove(N_["Principled BSDF"])
    t = N_.new("ShaderNodeTexImage"); t.image = img
    e = N_.new("ShaderNodeEmission"); e.inputs[1].default_value = 0.9
    L.new(t.outputs[0], e.inputs[0]); L.new(e.outputs[0], N_["Material Output"].inputs[0])
    w, hh = img.size
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, dist, lift), rotation=(math.pi / 2, 0, 0))
    p = bpy.context.active_object
    p.scale = (dist * h * w / hh, dist * h, 1)
    p.data.materials.append(m)
    p.visible_shadow = False
    return p


def camera(lens, loc, tgt):
    cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 20000; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    cam = bpy.data.objects.new("c", cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return cam


def cycles(w, h, samples=24, transparent=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = samples
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"


def ark_setup():
    ark, meshes = imp("ark-meshy.glb", 100, math.radians(-90))     # nose (-x in the file) turned to +y
    bpy.context.view_layer.update()
    pts = [ark.matrix_world @ (o.matrix_local @ Vector(c)) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return ark, lo, hi


def engines(ark, lo, hi, strength_keys=None, plume_len=0.0):
    """Three glowing engine bells at the stern, parented to the Ark, with optional plumes."""
    cy = lo.y + 1.5
    glow, gin = emit_mat("eng", "#ff6a1a", 30)
    pl, pin = emit_mat("plume", "#ff8a40", 10, alpha=0.9)
    objs = []
    for x, z in ((-6.5, -3.5), (6.5, -3.5), (0, 7)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=2.0, location=(x, cy, z), segments=24, ring_count=12)
        s = bpy.context.active_object; s.scale = (1, 0.35, 1); s.data.materials.append(glow); s.parent = ark
        s.matrix_parent_inverse = ark.matrix_world.inverted(); objs.append(s)
        if plume_len:
            bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=2.6, radius2=0.2, depth=plume_len, location=(x, cy - plume_len / 2, z), rotation=(math.pi / 2, 0, 0))
            c = bpy.context.active_object; c.data.materials.append(pl); c.parent = ark; c.matrix_parent_inverse = ark.matrix_world.inverted(); objs.append(c)
            if strength_keys and len(strength_keys) > 2:     # plumes only once the engines go past cruise
                c.hide_render = True; c.keyframe_insert("hide_render", frame=1)
                c.hide_render = False; c.keyframe_insert("hide_render", frame=strength_keys[2][0])
    ld = bpy.data.lights.new("engl", "POINT"); ld.energy, ld.color = 60000, (1, 0.6, 0.3)
    lo_ = bpy.data.objects.new("engl", ld); bpy.context.scene.collection.objects.link(lo_); lo_.location = (0, cy - 10, 0); lo_.parent = ark
    lo_.matrix_parent_inverse = ark.matrix_world.inverted()
    if strength_keys:
        for f, v in strength_keys:
            gin.default_value = v; gin.keyframe_insert("default_value", frame=f)
            pin.default_value = v / 4; pin.keyframe_insert("default_value", frame=f)
            ld.energy = 2000 * v; ld.keyframe_insert("energy", frame=f)
    return objs


def platform(scale=22):
    """An empty in world axes (nose +y) that carries the platform; animate the empty, hang trails on it."""
    root, meshes = imp("platform-meshy.glb", scale, math.radians(90))   # the width (y in the file) across x; nose to +y
    pf = bpy.data.objects.new("pf", None); bpy.context.scene.collection.objects.link(pf)
    root.parent = pf
    return pf


def trail(parent, length=60, r=2.2, offsets=((-11, 0), (11, 0))):
    """Engine trails behind the platform's two pods: long soft cones, scaled by the parent's speed in the keys."""
    m, s = emit_mat("trail", "#ffa050", 14, alpha=1.0)
    out = []
    for x, z in offsets:
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r, radius2=0.05, depth=1, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object; c.data.materials.append(m)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
        for v in c.data.vertices:
            v.co.y -= 0.5                                                  # grow backwards from the nozzle
        c.parent = parent; c.location = (x, -5.5, z)
        out.append(c)
    return out, s


def key_scale_y(objs, keys):
    for c in objs:
        for f, L_ in keys:
            c.scale = (1, max(0.01, L_), 1); c.keyframe_insert("scale", frame=f)


def asteroids(n, seed, box):
    rnd = random.Random(seed)
    ids = sorted(f for f in os.listdir(os.path.join(GLB, "met")) if f.endswith(".glb"))
    for i in range(n):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(GLB, "met", rnd.choice(ids)))
        objs = [o for o in bpy.data.objects if o not in before]
        root = bpy.data.objects.new("r", None); bpy.context.scene.collection.objects.link(root)
        for o in objs:
            if o.parent is None:
                o.parent = root
        root.location = [rnd.uniform(*box[k]) for k in range(3)]
        s = rnd.uniform(3, 9); root.scale = (s, s, s)
        root.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))
        root.keyframe_insert("rotation_euler", frame=1)
        root.rotation_euler.x += rnd.uniform(-.8, .8); root.keyframe_insert("rotation_euler", frame=N)


def key(o, f, loc=None, rot=None, attr=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)


def track_cam(cam, tgt_keys):
    t = bpy.data.objects.new("tgt", None); bpy.context.scene.collection.objects.link(t)
    for f, p in tgt_keys:
        t.location = p; t.keyframe_insert("location", frame=f)
    c = cam.constraints.new("TRACK_TO"); c.target = t; c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return t


def render_anim(name):
    sc = bpy.context.scene
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    sc.frame_start, sc.frame_end, sc.render.fps = 1, N, FPS
    if DEBUG:
        for f in [int(x) for x in DEBUG.split(",")]:
            sc.frame_set(f); sc.render.filepath = os.path.join(d, "f%04d" % f); bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = os.path.join(d, "f"); bpy.ops.render.render(animation=True)
    print("CLIP", name)


W, H = int(os.environ.get("CW", 720)), int(os.environ.get("CH", 1280))

if "launch" in WHAT:
    sc = reset(); world(); light_rig()
    ark, lo, hi = ark_setup()
    engines(ark, lo, hi, [(1, 2.5), (N, 2.5)])
    key(ark, 1, (0, 0, 0)); key(ark, N, (0, 8, 0))
    plat = platform(30)
    tr, ts = trail(plat)
    # the platform waits under the Ark's belly, drops clear, lights up (a flash) and burns away towards the planet
    key(plat, 1, (0, 8, -16), (0, 0, 0)); key(plat, 22, (10, 16, -34), (math.radians(-6), math.radians(10), 0))
    key(plat, 30, (14, 26, -36), (math.radians(-2), math.radians(6), 0))
    key(plat, 96, (34, 300, 20), (math.radians(4), math.radians(-6), 0))
    key_scale_y(tr, [(1, 0.01), (27, 0.01), (31, 70), (40, 50), (96, 120)])
    ts.default_value = 0; ts.keyframe_insert("default_value", frame=27)
    ts.default_value = 60; ts.keyframe_insert("default_value", frame=30)
    ts.default_value = 16; ts.keyframe_insert("default_value", frame=40)
    fl, fs = emit_mat("flash", "#fff0d0", 0, alpha=1.0)                  # ignition flash at the pods
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 0), segments=24, ring_count=12)
    f_ = bpy.context.active_object; f_.data.materials.append(fl); f_.parent = plat; f_.location = (0, -7, 0)
    for f, s_, e in ((27, 0.001, 0), (29, 4, 60), (32, 6, 18), (38, 0.001, 0)):
        f_.scale = (s_,) * 3; f_.keyframe_insert("scale", frame=f); fs.default_value = e; fs.keyframe_insert("default_value", frame=f)
    fla = bpy.data.lights.new("fl", "POINT"); fla.color = (1, 0.8, 0.55)
    flo = bpy.data.objects.new("fl", fla); sc.collection.objects.link(flo); flo.parent = plat; flo.location = (0, -9, 0)
    for f, e in ((27, 0), (29, 4e6), (34, 6e5), (40, 1.5e5), (96, 1.5e5)):
        fla.energy = e; fla.keyframe_insert("energy", frame=f)
    asteroids(10, 4, ((-140, 140), (380, 900), (-120, 160)))
    # 3/4 hero, pulled back: the whole Ark in frame from behind and above, then the camera leans after the platform
    cam = camera(32, (58, -190, 74), (0, 0, 0))
    key(cam, 1, (58, -190, 74)); key(cam, 96, (50, -200, 70))
    track_cam(cam, [(1, (0, 10, -8)), (30, (2, 18, -14)), (70, (6, 80, -4)), (96, (8, 120, 0))])
    cycles(W, H, int(os.environ.get("SAMPLES", 20)), transparent=True)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.6
    render_anim("launch")

if "return" in WHAT:
    sc = reset(); world(); light_rig()
    ark, lo, hi = ark_setup()
    engines(ark, lo, hi, [(1, 2.5), (56, 2.5), (64, 24), (74, 90), (96, 120)], plume_len=70)
    key(ark, 1, (0, 0, 0)); key(ark, 66, (0, 6, 0))
    key(ark, 74, (0, 30, 0)); key(ark, 86, (0, 2600, 0))
    plat = platform(30)
    tr, ts = trail(plat)
    key(plat, 1, (-30, 260, 30), (math.radians(6), math.radians(-10), math.pi))
    key(plat, 36, (-2, 34, -26), (math.radians(2), math.radians(-3), math.pi))
    key(plat, 50, (0, 8, -16), (0, 0, math.pi))
    # docked: the empty carries the mesh, and hide_render on an empty does not hide its children, so shrink it away instead
    plat.scale = (1, 1, 1); plat.keyframe_insert("scale", frame=52)
    plat.scale = (0.001,) * 3; plat.keyframe_insert("scale", frame=53)
    key_scale_y(tr, [(1, 60), (30, 30), (44, 6), (50, 0.01)])
    # docking: a ring of light sweeps down the hull from the nose to the bay as the platform settles
    rm, rs = emit_mat("sweep", "#7ff0e3", 0, alpha=1.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=15, minor_radius=0.7, major_segments=96, minor_segments=12, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
    ring = bpy.context.active_object; ring.data.materials.append(rm)
    rl = bpy.data.lights.new("sw", "POINT"); rl.color = (0.5, 0.95, 0.9)
    rlo = bpy.data.objects.new("sw", rl); sc.collection.objects.link(rlo); rlo.parent = ring
    for f, y, e, le in ((38, hi.y - 2, 0, 0), (42, hi.y - 6, 25, 3e5), (58, lo.y + 26, 25, 3e5), (64, lo.y + 20, 0, 0)):
        ring.location = (0, y, 0); ring.keyframe_insert("location", frame=f)
        ring.scale = (1, 1, 1) if e else (0.001,) * 3; ring.keyframe_insert("scale", frame=f)
        rs.default_value = e; rs.keyframe_insert("default_value", frame=f)
        rl.energy = le; rl.keyframe_insert("energy", frame=f)
    asteroids(8, 7, ((-160, 160), (420, 900), (-120, 160)))
    cam = camera(32, (58, -190, 74), (0, 0, 0))
    key(cam, 1, (58, -190, 74)); key(cam, 96, (66, -210, 80))
    track_cam(cam, [(1, (-10, 80, 6)), (40, (0, 10, -6)), (66, (0, 0, 0)), (76, (0, 40, 0)), (96, (0, 200, 0))])
    cycles(W, H, int(os.environ.get("SAMPLES", 20)), transparent=True)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.8
    render_anim("return")

if "story" in WHAT:
    SHOTS = {   # camera direction from the Ark's centre, roll (deg), engine glow, plume length, distance factor, shift_y
        "depart": ((-0.55, 1.0, 0.4), 0, 8, 0, 1.25, 0.14),
        "pull":   ((0.55, -1.0, 0.3), 28, 60, 90, 1.35, -0.02),
        "arrive": ((0.25, -1.0, 0.75), -8, 14, 30, 0.95, 0.18),
        "decide": ((1.0, 0.05, 0.12), 0, 6, 0, 1.2, 0.22),
    }
    for shot, (d, roll, glow, pl, pad, shift) in SHOTS.items():
        sc = reset(); world(stars=False); light_rig(1.1)
        ark, lo, hi = ark_setup()
        ark.rotation_euler = (0, math.radians(roll), math.radians(-90))
        engines(ark, lo, hi, [(1, glow)], plume_len=pl)
        ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
        dist = rad * pad / math.tan(math.radians(40) / 2)
        cam = camera(33, ctr + Vector(d).normalized() * dist, ctr)
        cam.data.shift_y = shift
        cycles(1080, 2340, int(os.environ.get("SAMPLES", 32)), transparent=True)
        sc.render.filepath = os.path.join(OUT, "ark-" + shot + ".png"); bpy.ops.render.render(write_still=True)
        print("STORY", shot)

if "victory" in WHAT:
    sc = reset(); world(stars=False); light_rig(1.3)
    plat = platform(30)
    plat.rotation_euler = (math.radians(-14), 0, math.radians(90 + 180 + 18))
    cam = camera(50, (0, -58, 20), (0, 0, 0))
    cycles(900, 700, int(os.environ.get("SAMPLES", 48)), transparent=True)
    sc.render.filepath = os.path.join(OUT, "victory-ship.png"); bpy.ops.render.render(write_still=True)
    print("VICTORY")
