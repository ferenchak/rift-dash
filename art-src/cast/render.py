"""Render Rift Breaker v2 cast GLBs to transparent PNGs.

Run headless:
  Blender -b -P art-src/cast/render.py -- public/models/cast/spark.glb public/art/v2 [id ...]
Writes <id>.png (1024x1024 3/4 head-and-shoulders, whole object for non-humanoids)
and <id>-full.png (768x1024 full body). Bosses: 1024 whole object, 3/4 view;
skiff, core and coins: 512 (coins turned face-on with a slight tilt).
"""
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB_DIR, OUT_DIR = argv[0], argv[1]
CHARS = ["spark", "forge", "quill", "bo", "rook", "nyx", "gully", "hush"]
BOSSES = ["boss-heart", "boss-warden", "boss-overclock", "boss-ledger", "boss-hush"]
COINS = ["coin-bit", "coin-eth", "coin-sol", "coin-pup", "coin-usd", "coin-cat", "coin-rug"]
IDS = argv[2:] or CHARS + BOSSES + ["skiff", "core"] + COINS

# Per-model framing: crop = top fraction of height shown in the portrait
# (None = whole object), yaw = turn of the model in degrees, lift = shift of
# the portrait centre as a fraction of the crop height.
CFG = {
    "forge": dict(crop=None, yaw=0),
    "bo": dict(crop=0.42),
    "gully": dict(crop=0.36),
    "rook": dict(crop=0.38),
}
for _b in BOSSES:
    CFG[_b] = dict(crop=None, full=False)
CFG["skiff"] = dict(crop=None, full=False, res=512, az=35.0, elev=0.35)
CFG["core"] = dict(crop=None, full=False, res=512)
for _c in COINS:
    # coins: face turned to the camera, slight tilt
    CFG[_c] = dict(crop=None, full=False, res=512, coin=True, az=18.0, elev=0.18)
# emissive pieces keep their colour better with the punchier AgX look
for _e in ("core", "boss-overclock", "boss-heart"):
    CFG[_e]["look"] = "AgX - Punchy"
DEFAULT = dict(crop=0.33, yaw=0, lift=0.0, az=32.0, elev=0.08, full=True, res=1024, coin=False)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            s.render.engine = eng
            break
        except TypeError:
            pass
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    for vt in ("AgX", "Filmic"):
        try:
            s.view_settings.view_transform = vt
            break
        except TypeError:
            pass
    try:
        s.view_settings.look = "AgX - Base Contrast" if s.view_settings.view_transform == "AgX" else "Medium Contrast"
    except TypeError:
        pass
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.05, 0.06, 0.08, 1)
    bg.inputs[1].default_value = 0.35
    try:
        s.eevee.taa_render_samples = 64
    except AttributeError:
        pass
    return s


def world_verts(objs):
    pts = []
    for o in objs:
        if o.type != "MESH":
            continue
        m = o.matrix_world
        pts.extend(m @ v.co for v in o.data.vertices)
    return pts


def area(name, loc, target, color, energy, size):
    d = bpy.data.lights.new(name, "AREA")
    d.color, d.energy, d.size = color, energy, size
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def render_one(mid):
    cfg = {**DEFAULT, **CFG.get(mid, {})}
    s = reset()
    if cfg.get("look"):
        s.view_settings.look = cfg["look"]
    bpy.ops.import_scene.gltf(filepath=os.path.join(GLB_DIR, mid + ".glb"))
    objs = [o for o in s.objects if o.type == "MESH"]
    # rotate whole import around Z (roots only)
    for o in s.objects:
        if o.parent is None:
            o.rotation_euler.z += math.radians(cfg["yaw"])
    bpy.context.view_layer.update()
    if cfg["coin"]:
        # turn the disc's thinnest axis towards the camera (-Y)
        from mathutils import Matrix
        p0 = world_verts(objs)
        ext = [max(v[i] for v in p0) - min(v[i] for v in p0) for i in range(3)]
        thin = ext.index(min(ext))
        R = {0: Matrix.Rotation(math.radians(90), 4, "Z"), 1: Matrix.Identity(4),
             2: Matrix.Rotation(math.radians(90), 4, "X")}[thin]
        for o in s.objects:
            if o.parent is None:
                o.matrix_world = R @ o.matrix_world
        bpy.context.view_layer.update()
    pts = world_verts(objs)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    h = hi.z - lo.z
    size = max(hi - lo)

    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    s.collection.objects.link(cam)
    s.camera = cam
    cam_d.lens = 85

    def place(center, half_h, half_w, aspect_w, aspect_h):
        # camera on the model's front (-Y), turned by az for a 3/4 view
        az = math.radians(cfg["az"])
        sensor = cam_d.sensor_width
        fov_w = 2 * math.atan(sensor / 2 / cam_d.lens)
        cam_d.sensor_fit = "HORIZONTAL"
        fov_h = 2 * math.atan(math.tan(fov_w / 2) * aspect_h / aspect_w)
        dist = max(half_h / math.tan(fov_h / 2), half_w / math.tan(fov_w / 2)) + size * 0.5
        d = Vector((math.sin(az), -math.cos(az), cfg["elev"]))
        cam.location = center + d.normalized() * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.clip_end = dist * 10
        return dist

    c_all = (lo + hi) / 2
    R = size * 3
    area("key", c_all + Vector((-R * 0.8, -R, R * 0.7)), c_all, (1.0, 0.55, 0.25), 1100 * size * size, size * 1.2)
    area("rim", c_all + Vector((R * 0.9, R, R * 0.4)), c_all, (0.2, 0.85, 0.9), 2000 * size * size, size * 0.8)
    area("rim2", c_all + Vector((-R * 0.9, R * 0.8, R * 0.2)), c_all, (0.25, 0.85, 0.9), 600 * size * size, size * 0.8)
    area("fill", c_all + Vector((R, -R * 0.6, R * 0.1)), c_all, (0.85, 0.9, 1.0), 250 * size * size, size * 2)

    if cfg["full"]:
        # full body 768x1024
        s.render.resolution_x, s.render.resolution_y = 768, 1024
        place(c_all, h / 2 * 1.08, max(hi.x - lo.x, hi.y - lo.y) / 2 * 1.08, 768, 1024)
        s.render.filepath = os.path.join(OUT_DIR, mid + "-full.png")
        bpy.ops.render.render(write_still=True)

    # portrait / object shot, square
    s.render.resolution_x = s.render.resolution_y = cfg["res"]
    if cfg["crop"] is None:
        # fit the projected extent: radius of the bounding sphere is safe for any view
        rad = (hi - lo).length / 2
        place(c_all, rad * 0.95, rad * 0.95, 1, 1)
    else:
        top = hi.z
        z0 = top - cfg["crop"] * h
        sub = [p for p in pts if p.z >= z0]
        # centre on the median of the head-and-shoulders vertices, so props
        # (drones, shields, trays) don't pull the head off-centre
        sx = sorted(p.x for p in sub)[len(sub) // 2]
        sy = sorted(p.y for p in sub)[len(sub) // 2]
        half = (top - z0) / 2 * 1.08
        cz = (top + z0) / 2 + cfg["lift"] * (top - z0)
        place(Vector((sx, sy, cz)), half, half, 1, 1)
    s.render.filepath = os.path.join(OUT_DIR, mid + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", mid, "height", round(h, 3), "tris", sum(len(o.data.polygons) for o in objs))


os.makedirs(OUT_DIR, exist_ok=True)
for mid in IDS:
    render_one(mid)
