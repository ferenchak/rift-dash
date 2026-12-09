"""Rift Breaker v4: the two short clips around every stage.

  launch  (4 s)  the hangar bay opens under the Ark's bridge, the platform slides out, lights up its strip and
                 flies off towards the asteroids in front of the planet
  return  (4 s)  the platform comes home into the bay, the Ark's engines flare and it jumps on to the next stop

  Blender -b -P art-src/clips/build_clips.py -- <platform-assembled.glb> <meteor glb dir> <route webp> <out dir> [launch|return] [W H]

Writes PNG frames to <out>/<clip>/f####.png at 24 fps (encode with ffmpeg). Portrait 720x1280 by default.
"""
import bpy, sys, os, math, random
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, os.path.join(HERE, "..", "ark"))
from kit import *   # noqa
import build_ark

a = sys.argv[sys.argv.index("--") + 1:]
PLAT, METEORS, ROUTE, OUT = a[:4]
CLIPS = [c for c in a[4:] if c in ("launch", "return")] or ["launch", "return"]
nums = [int(x) for x in a[4:] if x.isdigit()]
W, H = (nums[0], nums[1]) if len(nums) == 2 else (720, 1280)
FPS, N = 24, 96


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = list(set(bpy.data.objects) - before)
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    return root, new


def backdrop(cam_dist=900):
    """The route picture on a big emissive card far behind the action, plus a dim star dome."""
    img = bpy.data.images.load(ROUTE)
    m = bpy.data.materials.new("bd"); m.use_nodes = True
    N_, L = m.node_tree.nodes, m.node_tree.links
    N_.remove(N_["Principled BSDF"])
    t = N_.new("ShaderNodeTexImage"); t.image = img
    e = N_.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.0
    L.new(t.outputs[0], e.inputs[0]); L.new(e.outputs[0], N_["Material Output"].inputs[0])
    w, h = img.size
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, cam_dist, 0), rotation=(math.pi / 2, 0, 0))
    p = bpy.context.active_object
    p.scale = (cam_dist * 2.6 * w / h, cam_dist * 2.6, 1)
    p.data.materials.append(m)
    return p


def stars():
    w = bpy.context.scene.world
    N_, L = w.node_tree.nodes, w.node_tree.links
    bg = N_["Background"]
    tc = N_.new("ShaderNodeTexCoord")
    v = N_.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 260
    L.new(tc.outputs["Generated"], v.inputs["Vector"])
    st = N_.new("ShaderNodeMapRange"); L.new(v.outputs["Distance"], st.inputs[0])
    st.inputs[1].default_value, st.inputs[2].default_value, st.inputs[3].default_value, st.inputs[4].default_value = 0.04, 0.0, 0.0, 6.0
    mx = N_.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.inputs[0].default_value = 1
    mx.inputs[6].default_value = (0.006, 0.008, 0.016, 1)
    cc = N_.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(st.outputs[0], cc.inputs[i])
    L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], bg.inputs[0])


def asteroids(n=14, seed=4):
    rnd = random.Random(seed)
    ids = sorted(f[:-4] for f in os.listdir(METEORS) if f.startswith("m-") and f.endswith(".glb"))
    out = []
    for i in range(n):
        root, _ = import_glb(os.path.join(METEORS, rnd.choice(ids) + ".glb"))
        root.location = (rnd.uniform(-80, 80), rnd.uniform(220, 420), rnd.uniform(-60, 60))
        s = rnd.uniform(5, 14)
        root.scale = (s, s, s)
        root.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))
        root.keyframe_insert("rotation_euler", frame=1)
        root.rotation_euler.x += rnd.uniform(-1, 1); root.rotation_euler.z += rnd.uniform(-1, 1)
        root.keyframe_insert("rotation_euler", frame=N)
        out.append(root)
    return out


def setup():
    reset()
    sc = bpy.context.scene
    sc.render.fps, sc.frame_start, sc.frame_end = FPS, 1, N
    ark = build_ark.build()
    plat, parts = import_glb(PLAT)
    plat.scale = (0.42,) * 3
    backdrop()
    asteroids()
    lights(scale=6, bg=(0.01, 0.012, 0.02))
    stars()
    for k in range(3):                                   # light inside the hangar bay
        ld = bpy.data.lights.new("bay", "POINT"); ld.energy, ld.color = 40000, (1.0, 0.8, 0.55)
        lo = bpy.data.objects.new("bay", ld); bpy.context.scene.collection.objects.link(lo)
        lo.location = Vector(build_ark.BAY) + Vector((-8 + k * 8, -6, 1.5))
    cam = camera(35)
    cam.data.sensor_fit = "VERTICAL"
    eevee((W, H), samples=32, transparent=False, fmt="PNG")
    sc.render.image_settings.color_mode = "RGB"
    mats = {m.name: m for p in parts if p.type == "MESH" for m in p.data.materials}
    return sc, ark, plat, cam, mats


def emit_key(mat_prefix, mats, frames_vals):
    for nm, m in mats.items():
        if nm.startswith(mat_prefix):
            b = m.node_tree.nodes.get("Principled BSDF")
            if not b:
                continue
            inp = b.inputs["Emission Strength"]
            for f, v in frames_vals:
                inp.default_value = v
                inp.keyframe_insert("default_value", frame=f)


def key_cam(cam, f, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)


def key_obj(o, f, loc, rot=None):
    o.location = loc
    o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert("rotation_euler", frame=f)


BAY = Vector(build_ark.BAY)


def fcurves(o):
    """F-curves of an object's action in Blender 4 (action.fcurves) and 5 (layered actions)."""
    if not (o.animation_data and o.animation_data.action):
        return []
    act = o.animation_data.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for ly in getattr(act, "layers", []):
        for st in ly.strips:
            for cb in st.channelbags:
                out += list(cb.fcurves)
    return out


def follow(sc, cam, obj, keys):
    """Key the camera position relative to where obj is at each frame; a Track To keeps obj centred."""
    tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt)
    for f, off, look in keys:
        sc.frame_set(f)
        p = obj.matrix_world.translation.copy()
        cam.location = p + Vector(off); cam.keyframe_insert("location", frame=f)
        tgt.location = p + Vector(look); tgt.keyframe_insert("location", frame=f)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"

for clip in CLIPS:
    sc, ark, plat, cam, mats = setup()
    inside = BAY + Vector((0, -10, 0))
    if clip == "launch":
        # the platform waits inside, slides to the lip, then fires and leaves towards the asteroids
        key_obj(plat, 1, inside, (0, 0, 0))
        key_obj(plat, 30, BAY + Vector((0, 4, 0)))
        key_obj(plat, 44, BAY + Vector((0, 12, -1.5)), (math.radians(-4), 0, 0))
        key_obj(plat, 96, BAY + Vector((0, 260, 10)), (math.radians(2), 0, 0))
        emit_key("amber", mats, [(1, 0.0), (26, 0.0), (34, 4.0)])
        emit_key("nozzle", mats, [(1, 0.5), (40, 0.8), (48, 14.0), (96, 10.0)])
        def lerp(u, v, t):
            return tuple(x + (y - x) * t for x, y in zip(u, v))
        keys = []
        for f in range(1, N + 1, 6):                      # camera swings from in front of the bay to behind the platform
            t = smooth((f - 30) / 66)
            c = lerp((30, 64, -14), (5, -52, 16), t)
            c = (c[0] + 22 * math.sin(math.pi * t), c[1], c[2])       # swing wide around the platform
            keys.append((f, c, lerp((0, -2, 1), (0, 60, 2), smooth((f - 72) / 24))))
        keys.append((N, (5, -52, 16), (0, 60, 2)))
        follow(sc, cam, plat, keys)
    else:
        # the platform returns into the bay, then the Ark's engines flare and it jumps forward
        key_obj(plat, 1, BAY + Vector((0, 160, 14)), (math.radians(3), 0, math.radians(180)))
        key_obj(plat, 40, BAY + Vector((0, 14, -1)), (0, 0, math.radians(180)))
        key_obj(plat, 52, inside, (0, 0, math.radians(180)))
        plat.hide_render = False; plat.keyframe_insert("hide_render", frame=55)
        plat.hide_render = True; plat.keyframe_insert("hide_render", frame=56)
        emit_key("nozzle", mats, [(1, 8.0), (40, 3.0), (52, 0.3)])
        # shot A (1-55): a fixed camera beside the bay watches the platform come home
        tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt)
        for f in range(1, 56, 4):
            sc.frame_set(f)
            tgt.location = plat.matrix_world.translation; tgt.keyframe_insert("location", frame=f)
        cam.location = BAY + Vector((36, 58, -16)); cam.keyframe_insert("location", frame=1)
        # shot B (56-96): a wide view from the side as the Ark leaves
        cam.location = Vector((70, -360, 60)); cam.keyframe_insert("location", frame=56)
        cam.location = Vector((60, -330, 54)); cam.keyframe_insert("location", frame=96)
        tgt.location = Vector((0, -20, 0)); tgt.keyframe_insert("location", frame=56)
        tgt.location = Vector((0, 40, 0)); tgt.keyframe_insert("location", frame=96)
        c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
        for o in (cam, tgt):
            for fc in fcurves(o):
                pre = [kp for kp in fc.keyframe_points if kp.co[0] < 56]
                if pre:
                    pre[-1].interpolation = "CONSTANT"
        # Ark jump: engines flare, the ship slides forward and stretches like it is leaving at speed
        for m in bpy.data.materials:
            if m.name.startswith("nozzle") and m.users:
                nd = m.node_tree.nodes
                b = nd["Principled BSDF"].inputs["Emission Strength"] if "Principled BSDF" in nd else nd["S"].inputs[1]
                base = b.default_value
                for f, v in ((60, 1.0), (72, 2.5), (80, 4.0), (96, 4.0)):      # the plumes swell as the Ark jumps
                    b.default_value = base * v; b.keyframe_insert("default_value", frame=f)
        ark.keyframe_insert("location", frame=70)
        ark.location = (0, 60, 0); ark.keyframe_insert("location", frame=80)
        ark.location = (0, 2600, 0); ark.keyframe_insert("location", frame=88)
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = 1.5
    d = os.path.join(OUT, clip)
    os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "f")
    if os.environ.get("CLIP_DEBUG"):
        exec(open(os.environ["CLIP_DEBUG"]).read()); continue
    frames = os.environ.get("CLIP_FRAMES")
    if frames:
        for f in [int(x) for x in frames.split(",")]:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(d, "f%04d" % f)
            bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    print("CLIP", clip)
