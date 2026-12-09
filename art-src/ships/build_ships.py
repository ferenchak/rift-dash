"""Rift Breaker v3: the five ships after the skiff, built in Blender from the skiff model.

Headless:
  Blender -b -P art-src/ships/build_ships.py -- <skiff.glb> <glb_out> <art_out> [ids]

The skiff's nose is +X, its twin engines at -X, width along Y. Every class keeps the skiff hull (so they read as
one fleet) and changes its proportions and adds parts that say what it does:
  hauler       wide and heavy: two cargo pods on the sides and a container on top
  interceptor  long and narrow: swept red wings, tail fins, a third engine
  miner        a drill on the nose, two grab arms, hazard stripes
  cutter       ice cutter: a glowing heated blade across the nose, radiator fins
  long         long-range: stretched, two big fuel tanks, a long antenna
Writes <glb_out>/<id>.glb (run gltf-transform after), <art_out>/ship-<id>.webp (512, 3/4 view, for the hangar)
and <art_out>/ship-<id>-top.webp (512, from above).
"""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
SKIFF, GLB_OUT, ART_OUT = a[:3]
ONLY = set(a[3:])
os.makedirs(GLB_OUT, exist_ok=True)
os.makedirs(ART_OUT, exist_ok=True)


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def M(col, metal=0.4, rough=0.45, emit=None, es=0.0):
    m = bpy.data.materials.new(col)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    return m


PARTS = []


def put(o, m, smooth=False):
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    PARTS.append(o)
    return o


def box(sx, sy, sz, x, y, z, m, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z), rotation=rot)
    o = bpy.context.active_object
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = bevel, 2
    return put(o, m)


def cyl(r, L, x, y, z, m, axis="X", v=24, r2=None):
    rot = {"X": (0, math.radians(90), 0), "Y": (math.radians(90), 0, 0), "Z": (0, 0, 0)}[axis]
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=L, location=(x, y, z), rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=L, location=(x, y, z), rotation=rot)
    return put(bpy.context.active_object, m, True)


def sph(r, x, y, z, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12)
    o = bpy.context.active_object
    o.scale = scale
    return put(o, m, True)


def wedge(pts, z, thick, m):
    """A flat plate from a 2D outline (x, y) at height z."""
    import bmesh
    me = bpy.data.meshes.new("w")
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
    bm.to_mesh(me)
    o = bpy.data.objects.new("w", me)
    bpy.context.scene.collection.objects.link(o)
    so = o.modifiers.new("s", "SOLIDIFY")
    so.thickness, so.offset = thick, 0
    return put(o, m)


def engine_glow(x, y, z, r=0.07):
    return cyl(r, 0.04, x, y, z, M("#ffffff", emit="#7ac8ff", es=6), axis="X")


# ---------------------------------------------------------------- classes
ORANGE, DARK, RED = "#e8862a", "#3a404c", "#d8342a"


def hauler(hull):
    hull.scale = (1.0, 1.28, 1.2)
    paint, stripe = M(ORANGE, 0.3, 0.5), M(DARK, 0.6, 0.4)
    for s in (1, -1):
        box(1.05, 0.3, 0.28, -0.05, s * 0.98, 0.0, paint, bevel=0.05)
        for x in (-0.4, 0.0, 0.4):
            box(0.06, 0.32, 0.3, x - 0.05, s * 0.98, 0.0, stripe, bevel=0)
        box(0.5, 0.18, 0.06, -0.05, s * 0.8, 0.0, stripe, bevel=0)
        engine_glow(-0.6, s * 0.98, 0.0, 0.09)
    box(0.55, 0.62, 0.2, -0.15, 0, 0.26, M("#c8a02a", 0.3, 0.5), bevel=0.03)
    for y in (-0.2, 0.0, 0.2):
        box(0.57, 0.04, 0.21, -0.15, y, 0.26, stripe, bevel=0)


def interceptor(hull):
    hull.scale = (1.22, 0.7, 0.85)
    red = M(RED, 0.3, 0.4)
    for s in (1, -1):
        wedge([(-0.2, s * 0.4), (-1.05, s * 1.12), (-1.2, s * 1.12), (-0.95, s * 0.4)], 0.0, 0.04, red)
        wedge([(-0.75, s * 0.25), (-1.15, s * 0.25), (-1.2, s * 0.32)], 0.0, 0.03, M("#ffffff", 0.3, 0.4))
        b = box(0.45, 0.025, 0.28, -0.95, s * 0.32, 0.2, red, rot=(s * 0.25, 0, 0), bevel=0.01)
        box(0.9, 0.03, 0.02, 0.45, s * 0.36, 0.1, M("#ffffff", emit="#ff5a40", es=2), bevel=0)
    cyl(0.12, 0.45, -1.2, 0, 0.0, M(DARK, 0.7, 0.3))
    engine_glow(-1.43, 0, 0.0, 0.1)


def miner(hull):
    hull.scale = (1.0, 1.05, 1.15)
    yel, dark = M("#e8b830", 0.4, 0.4), M("#2a2a30", 0.6, 0.4)
    cyl(0.24, 0.6, 1.25, 0, 0.0, M("#9aa0a8", 0.9, 0.25), r2=0.02, v=32)
    for k in range(5):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22 - k * 0.04, minor_radius=0.025, location=(1.03 + k * 0.11, 0, 0), rotation=(0, math.radians(90), 0))
        put(bpy.context.active_object, M("#c8ced6", 0.9, 0.25), True)
    cyl(0.28, 0.12, 0.98, 0, 0.0, yel)
    for s in (1, -1):
        box(0.7, 0.1, 0.1, 0.85, s * 0.5, -0.02, yel)
        box(0.1, 0.24, 0.12, 1.22, s * 0.47, -0.02, dark, rot=(0, 0, s * 0.5))
        for k in range(4):
            box(0.12, 0.04, 0.16, -0.5 + k * 0.24, s * 0.7, 0.0, yel if k % 2 else dark, bevel=0)
    box(0.3, 0.3, 0.16, -0.35, 0, 0.22, dark)
    sph(0.05, -0.35, 0, 0.34, M("#ffffff", emit="#ffb030", es=6))


def cutter(hull):
    hull.scale = (1.05, 0.95, 1.0)
    hot = M("#ff6a20", 0.2, 0.3, emit="#ff4a10", es=3)
    wedge([(0.85, -0.72), (1.25, -0.25), (1.32, 0.0), (1.25, 0.25), (0.85, 0.72), (0.95, 0.0)], 0.0, 0.05, M("#c8ced6", 0.9, 0.2))
    wedge([(1.23, -0.27), (1.31, 0.0), (1.23, 0.27), (1.27, 0.0)], 0.0, 0.07, hot)
    for s in (1, -1):
        box(0.05, 0.03, 0.03, 1.05, s * 0.5, 0.0, hot, rot=(0, 0, -s * 0.85), bevel=0)
    fin = M("#bfe6f8", 0.5, 0.3, emit="#7ad8ff", es=0.4)
    for k in range(6):
        box(0.04, 0.5, 0.16, -0.55 + k * 0.12, 0, 0.22, fin, bevel=0.005)
    for s in (1, -1):
        box(0.8, 0.03, 0.06, 0.1, s * 0.64, 0.05, M("#7ad8ff", emit="#5ac8ff", es=1.5), bevel=0)


def long(hull):
    hull.scale = (1.35, 0.85, 1.0)
    white, band = M("#eef0f4", 0.4, 0.35), M(ORANGE, 0.3, 0.45)
    for s in (1, -1):
        cyl(0.17, 1.6, -0.2, s * 0.78, -0.02, white)
        sph(0.17, 0.6, s * 0.78, -0.02, white)
        sph(0.17, -1.0, s * 0.78, -0.02, white)
        for x in (-0.6, 0.2):
            cyl(0.18, 0.08, x, s * 0.78, -0.02, band)
        box(0.5, 0.2, 0.05, -0.2, s * 0.62, -0.02, M(DARK, 0.6), bevel=0)
        engine_glow(-1.18, s * 0.78, -0.02, 0.1)
    cyl(0.015, 0.9, 1.6, 0, 0.12, M("#c8ced6", 0.9, 0.3), v=8)
    sph(0.04, 2.05, 0, 0.12, M("#ffffff", emit="#ff4040", es=6))
    box(0.4, 0.3, 0.12, -0.2, 0, 0.2, M(DARK, 0.6))


def skiff(hull):
    pass


SHIPS = {"skiff": skiff, "hauler": hauler, "interceptor": interceptor, "miner": miner, "cutter": cutter, "long": long}


def render(path, d, w=512):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 32
    s.view_settings.view_transform = "Standard"
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = w
    s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.quality = "WEBP", "RGBA", 88
    cam = s.camera
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in s.objects if o.type == "MESH" for c in o.bound_box]
    ctr = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    rad = max((p - ctr).length for p in pts)
    v = Vector(d).normalized()
    cam.data.ortho_scale = rad * 2.05
    cam.location = ctr + v * 20
    cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler() if abs(v.z) < 0.99 else (0, 0, -math.pi / 2)   # top view: nose up
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


for k, fn in SHIPS.items():
    if ONLY and k not in ONLY:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.34, 0.4, 1)
    PARTS.clear()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SKIFF)
    hull = [o for o in set(bpy.data.objects) - before if o.type == "MESH"][0]
    hull.parent = None
    hull.location = (0, 0, 0)
    fn(hull)
    for o in PARTS:
        bpy.context.view_layer.objects.active = o
        for x in bpy.context.view_layer.objects:
            x.select_set(x is o)
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    for x in bpy.context.view_layer.objects:
        x.select_set(x is hull)
    bpy.context.view_layer.objects.active = hull
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for x in bpy.context.view_layer.objects:
        x.select_set(x is hull or x in PARTS)
    bpy.ops.object.join()
    ship = bpy.context.active_object
    ship.name = k
    for x in list(bpy.data.objects):
        if x.type != "MESH":
            bpy.data.objects.remove(x)
    bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, k + ".glb"), export_format="GLB", use_selection=True)
    for nm, loc, col, e in (("key", (-4, -5, 6), (1.0, 0.9, 0.8), 900), ("rim", (5, 4, 3), (0.45, 0.75, 1.0), 1200), ("fill", (4, -5, -1), (0.8, 0.85, 1), 250)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e, col, 4
        lo = bpy.data.objects.new(nm, ld)
        s.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd = bpy.data.cameras.new("c")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("c", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    render(os.path.join(ART_OUT, "ship-%s.webp" % k), (0.75, -1.0, 0.65))
    render(os.path.join(ART_OUT, "ship-%s-top.webp" % k), (0.0, 0.0, 1.0))
    print("SHIP", k, len(ship.data.polygons))
