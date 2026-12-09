"""Rift Breaker round 3: a stylised toy rock set that matches the fleet (chunky facets, bevelled edges, warm key and
cool rim light), in two states per kind: intact and cracked (split into chunks with glowing seams).

  Blender -b -P art-src/meteors/build_toyrocks.py -- <public dir> [kind-id ...]

Writes, for each of the kinds in KINDS (the 40 voyage kinds plus the 12 galaxy ones):
  models/meteors/toy/<id>.glb          intact, radius about 1, one mesh, real materials + COLOR_0 (flat face colours)
  models/meteors/toy/<id>-cracked.glb  the hit state: the same rock in 2-4 chunks, seams lit in the kind's vein colour
  art/meteors/toy/<id>.webp, <id>-cracked.webp   256 px sprites, transparent
Kinds, colours and classes are the same table as build_meteors.py (ROCKS / RCLS in index.html).
"""
import bpy, bmesh, sys, os, math, random, hashlib
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
PUB = a[0]
ONLY = set(a[1:])
GLB = os.path.join(PUB, "models/meteors/toy")
ART = os.path.join(PUB, "art/meteors/toy")
os.makedirs(GLB, exist_ok=True); os.makedirs(ART, exist_ok=True)

# the kinds table lives in build_meteors.py; read it from there so the two never drift
src = open(os.path.join(HERE, "build_meteors.py")).read()
ns = {}
exec(src[src.index("RCLS = {"):src.index("# per-kind overrides")], ns)
RCLS, KINDS = ns["RCLS"], ns["KINDS"]

BEVEL = 0.06


def seed_of(kid):
    return int(hashlib.md5(kid.encode()).hexdigest()[:8], 16)


def bright(hexcol):
    r, g, b = lin(hexcol)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mk(bm_fn):
    me = bpy.data.meshes.new("rock")
    bm = bmesh.new()
    bm_fn(bm)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("rock", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def ico(bm, sub, r=1.0, at=(0, 0, 0), scale=(1, 1, 1)):
    g = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in g["verts"]:
        v.co = Vector((v.co.x * scale[0] + at[0], v.co.y * scale[1] + at[1], v.co.z * scale[2] + at[2]))
    return g["verts"]


def wobble(verts, rnd, amt):
    """Low-frequency lumps: push each vertex along its direction by a sum of a few random lobes."""
    lobes = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(), rnd.uniform(0.4, 1.0)) for _ in range(5)]
    for v in verts:
        d = v.co.normalized() if v.co.length else Vector((0, 0, 1))
        k = sum(w * max(0.0, d.dot(l)) ** 2 for l, w in lobes) / 2.5
        v.co *= 1 + amt * (k - 0.35) + rnd.uniform(-amt, amt) * 0.35


def shape(kind_shape, rnd):
    def round_(bm):
        wobble(ico(bm, 1, scale=(1, 0.92, 0.85)), rnd, 0.3)

    def jagged(bm):
        wobble(ico(bm, 1, scale=(1.15, 0.9, 0.8)), rnd, 0.5)

    def slab(bm):
        g = bmesh.ops.create_cube(bm, size=1.6)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        for v in bm.verts:
            v.co = Vector((v.co.x * 1.15, v.co.y * 0.85, v.co.z * 0.6))
            v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.08

    def rubble(bm):
        for k in range(4):
            ang = k * 2.1 + rnd.uniform(0, 0.5)
            r = rnd.uniform(0.42, 0.6) if k else 0.7
            at = (math.cos(ang) * 0.45 * (k > 0), math.sin(ang) * 0.4 * (k > 0), rnd.uniform(-0.2, 0.25) * (k > 0))
            wobble(ico(bm, 1, r, at), rnd, 0.3)

    def comet(bm):
        vs = ico(bm, 2, scale=(1.0, 0.8, 0.75))
        for v in vs:
            if v.co.x < 0:
                v.co.x *= 1.0 + 0.9 * (-v.co.x)
                v.co.y *= 1 - 0.45 * (-v.co.x); v.co.z *= 1 - 0.45 * (-v.co.x)
        wobble(vs, rnd, 0.18)

    def shard(bm):
        pts = [(1.3, 0, 0), (-1.1, 0, 0), (0, 0.45, 0), (0, -0.45, 0), (0.1, 0, 0.38), (-0.1, 0, -0.38), (0.5, 0.25, 0.22), (-0.45, -0.22, 0.2)]
        vs = [bm.verts.new(Vector(p) + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.06) for p in pts]
        bmesh.ops.convex_hull(bm, input=vs)

    def pebble(bm):
        wobble(ico(bm, 1, 0.8, scale=(1, 0.85, 0.7)), rnd, 0.14)

    def prism(bm):                                   # a cluster of hex crystals on a small rock foot
        wobble(ico(bm, 1, 0.55, (0, 0, -0.45), (1.3, 1.1, 0.55)), rnd, 0.2)
        for k in range(5):
            h = rnd.uniform(0.7, 1.1) if k else 1.4
            r = rnd.uniform(0.17, 0.24) if k else 0.3
            ax = Vector((math.cos(k * 1.3 + 0.4), math.sin(k * 1.3 + 0.4), 0))
            tilt = Matrix.Rotation(rnd.uniform(0.35, 0.75) * (k > 0), 4, ax)
            base = Vector((ax.y, -ax.x, 0)) * 0.3 * (k > 0) + Vector((0, 0, -0.4))
            for g, z in ((bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r, depth=h), h / 2),
                         (bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=0, depth=r * 1.6), h + r * 0.8)):
                for v in g["verts"]:
                    v.co = tilt @ (v.co + Vector((0, 0, z))) + base

    def debris(bm):                                  # a toy canister: a drum with end caps and a fin
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.55, radius2=0.55, depth=1.6)
        for v in g["verts"]:
            v.co = Vector((v.co.z, v.co.y, v.co.x))
        for x in (-0.85, 0.85):
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.62, radius2=0.62, depth=0.18)
            for v in g["verts"]:
                v.co = Vector((v.co.z + x, v.co.y, v.co.x))
        g = bmesh.ops.create_cube(bm, size=1)
        for v in g["verts"]:
            v.co = Vector((v.co.x * 0.9, v.co.y * 1.9, v.co.z * 0.06 + 0.0))

    return {"round": round_, "jagged": jagged, "slab": slab, "rubble": rubble, "comet": comet, "shard": shard,
            "pebble": pebble, "prism": prism, "debris": debris}[kind_shape]


def materials(kid, cls, col, vein):
    metal, rough, veins, glints, ice, glow = RCLS[cls]
    body = M("tr-body-" + kid, col, metal * 0.55, max(0.3, rough * 0.8), coat=0.35 + 0.4 * ice)
    lit = bright(vein) > 0.25
    if glow or veins:
        acc = M("tr-acc-" + kid, vein, 0.1, 0.3, vein, 2.5 if glow else 1.4)
    elif glints:
        acc = M("tr-acc-" + kid, vein, 0.6, 0.2, vein, 0.4, coat=1.0)
    else:
        acc = M("tr-acc-" + kid, vein if lit else col, 0.2, 0.5)
    frost = M("tr-frost", "#eef8ff", 0.0, 0.35, coat=0.6)
    hot = (glow or veins) and lit
    crack = M("tr-crack-" + kid, vein if hot else "#ffc070", 0, 0.3, vein if hot else "#ff8a30", 5)
    r_, g_, b_ = lin(col)
    dark = M("tr-body2-" + kid, "#%02x%02x%02x" % tuple(int(255 * (c * 0.62) ** (1 / 2.2)) for c in (r_, g_, b_)), metal * 0.55, max(0.3, rough * 0.8))
    return [body, acc, frost, crack, dark]


def paint(o, rnd, cls, shape_):
    """Face materials: 0 body, 1 accent (ore veins, vents, gem studs, key bands), 2 frost on the up faces."""
    metal, rough, veins, glints, ice, glow = RCLS[cls]
    me = o.data
    up = Vector((0.2, -0.3, 1)).normalized()
    share = 0.04 + 0.12 * max(veins, glints, glow)
    for p in me.polygons:
        if shape_ == "prism" and p.center.z > -0.1:
            p.material_index = 1 if (glow or veins or ice > 0.5) and rnd.random() < 0.5 else 0
        elif shape_ == "debris":
            p.material_index = 1 if abs(p.center.x) > 0.75 else 0
        elif rnd.random() < share:
            p.material_index = 1
        elif shape_ not in ("debris",) and rnd.random() < 0.3:
            p.material_index = 4
        elif ice > 0.3 and p.normal.dot(up) > 0.55 and rnd.random() < 0.7 * ice:
            p.material_index = 2
        p.use_smooth = False


def finish_mesh(o, bevel=BEVEL):
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments, bv.limit_method = bevel, 2, "NONE"
    bv.harden_normals = False
    for x in bpy.context.view_layer.objects:
        x.select_set(x is o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="b")
    # centre and normalise to radius 1
    bb = [Vector(c) for c in o.bound_box]
    ctr = sum(bb, Vector()) / 8
    me = o.data
    for v in me.vertices:
        v.co -= ctr
    r = max(v.co.length for v in me.vertices)
    for v in me.vertices:
        v.co /= r
    me.update()


def crack(o, rnd, pieces):
    """The hit state: cut the rock by planes through the middle, cap each cut with the glowing crack material,
    and push the chunks apart a little so the seams show. All chunks go into one mesh."""
    n1 = Vector((rnd.uniform(-0.3, 0.3), 1, rnd.uniform(-0.4, 0.4))).normalized()
    n2 = Vector((1, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.5, 0.5))).normalized()
    c0 = Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)))
    signs = [(1, 1), (1, -1), (-1, 1), (-1, -1)] if pieces == 4 else [(0, 1), (0, -1)]
    out = bmesh.new()
    for s1, s2 in signs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        for n, sg in ((n1, s1), (n2, s2)):
            if not sg:
                continue
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c0, plane_no=n * sg, clear_outer=True)
            for f in bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)["faces"]:
                f.material_index = 3
        if not bm.verts:
            bm.free(); continue
        ctr = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        push = (ctr - c0).normalized() * 0.11 if (ctr - c0).length > 1e-4 else Vector()
        tw = Matrix.Rotation(rnd.uniform(-0.1, 0.1), 4, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 1)).normalized())
        vm = {}
        for v in bm.verts:
            vm[v] = out.verts.new(tw @ (v.co - ctr) + ctr + push)
        for f in bm.faces:
            try:
                nf = out.faces.new([vm[v] for v in f.verts])
                nf.material_index = f.material_index
            except ValueError:
                pass
        bm.free()
    me = bpy.data.meshes.new("cracked")
    out.normal_update()
    out.to_mesh(me); out.free()
    for m in o.data.materials:
        me.materials.append(m)
    j = bpy.data.objects.new("cracked", me)
    bpy.context.scene.collection.objects.link(j)
    for p in j.data.polygons:
        p.use_smooth = False
    return j


def vcol(o):
    """COLOR_0: each face's material colour (emission colour for lit faces), for engines that read vertex colour only."""
    me = o.data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        b = me.materials[p.material_index].node_tree.nodes["Principled BSDF"]
        lit = b.inputs["Emission Strength"].default_value > 1
        c = list((b.inputs["Emission Color"] if lit else b.inputs["Base Color"]).default_value)
        for li in p.loop_indices:
            ca.data[li].color = c
    me.color_attributes.active_color = ca


def export(o, path):
    for x in bpy.context.view_layer.objects:
        x.select_set(x is o)
    bpy.context.view_layer.objects.active = o
    kw = dict(filepath=path, export_format="GLB", use_selection=True)
    try:
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw, export_colors=True)


def rig():
    for o in [o for o in bpy.context.scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.05, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    for nm, loc, col, e, sz in (("key", (-3, -4, 4), (1.0, 0.88, 0.74), 700, 3), ("rim", (3, 4.5, 2.2), (0.45, 0.85, 1.0), 1300, 2),
                                ("fill", (4, -3, -1), (0.55, 0.65, 0.9), 90, 4)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, sz
        lo = bpy.data.objects.new(nm, ld); bpy.context.scene.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = camera(50)
    aim(cam, (0, 0, 0), (0.45, -1.0, 0.55), 1.12 / math.tan(cam.data.angle / 2))
    eevee((256, 256), samples=48, transparent=True, fmt="WEBP")
    try:
        bpy.context.scene.eevee.use_raytracing = True
    except Exception:
        pass


def shoot(o, path):
    for x in bpy.context.scene.objects:
        if x.type == "MESH":
            x.hide_render = x is not o
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


for kid, cls, shp, col, vein in KINDS:
    if ONLY and kid not in ONLY:
        continue
    reset()
    rnd = random.Random(seed_of(kid))
    o = mk(shape(shp, rnd))
    for m in materials(kid, cls, col, vein):
        o.data.materials.append(m)
    paint(o, rnd, cls, shp)
    if shp not in ("prism", "debris", "shard", "slab"):     # turn round rocks so each kind shows a different face
        R = Matrix.Rotation(rnd.uniform(0, 6.28), 4, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized())
        o.data.transform(R)
    finish_mesh(o)
    rig()
    c = crack(o, random.Random(seed_of(kid) + 7), 2 if shp in ("pebble", "shard") else 4)
    for ob, suffix in ((o, ""), (c, "-cracked")):
        vcol(ob)
        export(ob, os.path.join(GLB, kid + suffix + ".glb"))
        shoot(ob, os.path.join(ART, kid + suffix + ".webp"))
    print("TOY", kid, len(o.data.polygons), len(c.data.polygons))
