"""Rift Breaker: a stylised toy rock set that matches the fleet (chunky facets, bevelled edges, warm key and a rim
light in each kind's own colour), in two states per kind: intact and cracked (split into chunks with glowing seams).

Round 10: one rock family. The same rough chunky rock, more armoured with each hit it can take: 1 bare, 2 with two
bolted bands, 3 with bands and glowing crystals. 3-hit kinds also get a second crack stage, <id>-cracked2 (4 chunks).
The round 5 shapes (pebble, crystal fan, ...) are still here for debris and old ids. See README-toyrocks.md.

  Blender -b -P art-src/meteors/build_toyrocks.py -- <public dir> [kind-id ...]

Writes, for each of the kinds in KINDS (the 40 voyage kinds plus the 12 galaxy ones):
  models/meteors/toy/<id>.glb          intact, radius about 1, one mesh, real materials + COLOR_0 (flat face colours)
  models/meteors/toy/<id>-cracked.glb  the hit state: the same rock in 2-4 chunks, seams lit in the kind's vein colour
  art/meteors/toy/<id>.webp, <id>-cracked.webp   256 px sprites, transparent
Kinds, codes, colours and classes come from rocks.json, a copy of ROCKS + GROCKS in index.html (refresh it when the
table changes); the class table RCLS still comes from build_meteors.py.
"""
import bpy, bmesh, sys, os, math, random, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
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
RCLS = ns["RCLS"]
import json
KINDS = json.load(open(os.path.join(HERE, "rocks.json")))

BEVEL = 0.06


def seed_of(kid):
    return int(hashlib.md5(kid.encode()).hexdigest()[:8], 16)


def bright(hexcol):
    r, g, b = lin(hexcol)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mk(bm_fn):
    me = bpy.data.meshes.new("rock")
    bm = bmesh.new()
    bm.faces.layers.int.new(KEEP)          # made before any face: adding a layer later drops the face handles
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


KEEP = "keep"     # face int layer: 1 = the shape set this face's material itself, paint() leaves it


def keep(bm, faces, mat):
    lay = bm.faces.layers.int[KEEP]
    for f in faces:
        f.material_index = mat; f[lay] = 1


def hull(bm, rnd, n, sc=(1, 1, 1), at=(0, 0, 0), extra=()):
    """A chunky stone: the convex hull of n well-spread points on a squashed sphere, so it has a few big flat facets."""
    dirs = []
    while len(dirs) < n:
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        if all(d.dot(e) < .80 for e in dirs):
            dirs.append(d)
    vs = [bm.verts.new(Vector((d.x * sc[0], d.y * sc[1], d.z * sc[2])) * rnd.uniform(.9, 1.08) + Vector(at)) for d in dirs]
    vs += [bm.verts.new(Vector(e)) for e in extra]
    r = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=[g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def band(bm, rot, h, thick, rnd):
    """A metal band round the stone: a ring that hugs the surface (cast rays out from the axis), with four rivets."""
    tree = BVHTree.FromBMesh(bm); N = 28; rows = []
    for k in range(N):
        a = k / N * math.tau; d = rot @ Vector((math.cos(a), math.sin(a), 0)); r = .2
        for z in (-h, 0, h):
            o = rot @ Vector((0, 0, z)); hit = tree.ray_cast(o + d * 3, -d)
            if hit[0] is not None:
                r = max(r, (hit[0] - o).dot(d))
        rows.append([bm.verts.new(rot @ Vector((0, 0, z)) + d * (r + dr)) for z, dr in ((-h, -.04), (-h, thick), (h, thick), (h, -.04))])
    for k in range(N):
        A, B = rows[k], rows[(k + 1) % N]
        keep(bm, [bm.faces.new((A[i], B[i], B[i + 1], A[i + 1])) for i in range(3)], 5)
        if k % 7 == 3:
            c = sum((v.co for v in A[1:3]), Vector()) / 2; g = bmesh.ops.create_cube(bm, size=.09)
            for v in g["verts"]:
                v.co = v.co + c + (c - rot @ Vector((0, 0, 0))).normalized() * .03
            keep(bm, list({f for v in g["verts"] for f in v.link_faces}), 6)


def crystal(bm, rnd, foot=True):
    """Three fat hex crystals in a fan that faces the camera, each with a chisel tip; sides alternate light and dark."""
    for i, (tilt, r, h, x) in enumerate(((0, .40, 1.05, 0), (-38, .30, .72, -.22), (34, .28, .62, .22))):
        M_ = Matrix.Translation((x, rnd.uniform(-.06, .06), -.5)) @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Rotation(rnd.uniform(0, 1), 4, "Z")
        side = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r * .92, depth=h)
        tip = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=r * .92, radius2=0, depth=r * 1.15)
        for g, z in ((side, h / 2), (tip, h + r * .575)):
            for v in g["verts"]:
                v.co = M_ @ (v.co + Vector((0, 0, z)))
        sf = sorted({f for v in side["verts"] for f in v.link_faces}, key=lambda f: math.atan2(f.calc_center_median().y, f.calc_center_median().x))
        tf = list({f for v in tip["verts"] for f in v.link_faces} - set(sf))
        for j, f in enumerate(sf):
            keep(bm, [f], 0 if j % 2 else 4)
        for j, f in enumerate(tf):
            keep(bm, [f], 6 if j % 2 else 0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    if foot:
        n0 = set(bm.faces); fb = bmesh.new(); fb.faces.layers.int.new(KEEP); hull(fb, rnd, 9, (.75, .5, .28), (0, 0, -.55)); me_ = bpy.data.meshes.new("f"); fb.to_mesh(me_); fb.free(); bm.from_mesh(me_)
        keep(bm, [f for f in bm.faces if f not in n0], 4)


def studs(bm, rnd, n, size, mat=7):
    """Chunky crystals growing out of the rock, turned towards the camera side so the sprite shows them."""
    tree = BVHTree.FromBMesh(bm); cam = Vector((.45, -1, .55)).normalized(); used = []
    for _ in range(n * 30):
        if len(used) >= n:
            break
        d = (Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() + cam * .75).normalized()
        if any(d.dot(u) > .55 for u in used):
            continue
        hit = tree.ray_cast(d * 3, -d)
        if hit[0] is None:
            continue
        used.append(d); ax = (hit[1] * .55 + d * .45).normalized(); s_ = size * rnd.uniform(.8, 1.15); h = s_ * rnd.uniform(1.3, 1.7)
        R_ = ax.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rnd.uniform(0, 1), 4, "Z")
        base = hit[0] - ax * s_ * .6
        side = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=s_, radius2=s_ * .85, depth=h)
        tip = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=s_ * .85, radius2=0, depth=s_ * 1.1)
        for g, z in ((side, h / 2), (tip, h + s_ * .55)):
            for v in g["verts"]:
                v.co = Matrix.Translation(base) @ R_ @ (v.co + Vector((0, 0, z)))
        fs = list({f for g in (side, tip) for v in g["verts"] for f in v.link_faces})
        keep(bm, fs, mat)


def form(k):
    """Round 10: one rock family. The same rough rock, more armoured with every hit it can take:
    1 bare, 2 with bolted bands, 3 with bands and glowing crystals. Special codes add their own marks to the bare rock."""
    c, s_ = k["code"], k["shape"]
    if s_ == "debris" and c in "xk":
        return "debris"                      # dead satellites and probes stay man-made
    return {"1": "rock1", "2": "rock2", "3": "rock3", "x": "iron", "c": "vents", "v": "ore", "p": "power", "k": "beacon"}[c]


def form_r5(k):
    """What the rock looks like: by hits first, then by the kind's own shape."""
    c, s_ = k["code"], k["shape"]
    if c == "1":
        return "clump" if s_ == "rubble" else "pebble"
    if c in "23":
        base = {"comet": "comet", "shard": "shard", "slab": "brick", "prism": "crystal"}.get(s_, "stone")
        return base + ("+bands" if c == "3" and base != "crystal" else "")
    if s_ == "prism":
        return "crystal"
    return s_


def shape(f, rnd):
    def pebble(bm):
        wobble(ico(bm, 2, 1, scale=(1, .88, .74)), rnd, .10)

    def clump(bm):
        for k, (r, at) in enumerate(((.72, (0, 0, 0)), (.52, (.62, .25, -.1)), (.42, (-.5, .35, .12)))):
            wobble(ico(bm, 2, r, at, (1, .9, .8)), rnd, .08)

    def stone(bm):
        hull(bm, rnd, 13, (1.1, .95, .85))

    def comet(bm):
        hull(bm, rnd, 11, (.85, .8, .75), extra=[(-1.9, rnd.uniform(-.1, .1), rnd.uniform(-.1, .1))])

    def shard(bm):
        hull(bm, rnd, 10, (1.45, .5, .45))

    def brick(bm):
        hull(bm, rnd, 10, (1.25, .85, .6))

    def crystal_(bm):
        crystal(bm, rnd)

    def rock(bm):
        hull(bm, rnd, 16, (1.1, .95, .85))
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(16), verts=bm.verts[:], edges=bm.edges[:])   # big flat facets, not a net of triangles

    def B2(bm):
        tilt = Matrix.Rotation(rnd.uniform(-.25, .25), 4, "X")
        band(bm, tilt @ Matrix.Rotation(math.pi / 2, 4, "Y"), .14, .08, rnd)
        band(bm, tilt @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(.35, 4, "Y"), .12, .07, rnd)

    fam = {"rock1": [], "rock2": [B2], "rock3": [B2, lambda bm: studs(bm, rnd, 3, .32)],
           "iron": [B2, lambda bm: band(bm, Matrix.Rotation(.5, 4, "Z"), .16, .09, rnd)],
           "vents": [lambda bm: studs(bm, rnd, 3, .17)], "ore": [lambda bm: studs(bm, rnd, 3, .21)],
           "power": [lambda bm: studs(bm, rnd, 1, .38)],
           "beacon": [lambda bm: band(bm, Matrix.Rotation(math.pi / 2, 4, "Y"), .13, .08, rnd), lambda bm: studs(bm, rnd, 1, .24)]}
    if f in fam:
        def go(bm):
            rock(bm)
            for step in fam[f]:
                step(bm)
        return go
    base = {"pebble": pebble, "clump": clump, "stone": stone, "comet": comet, "shard": shard, "brick": brick, "crystal": crystal_}
    if f.split("+")[0] in base:
        def go(bm):
            base[f.split("+")[0]](bm)
            if f.endswith("+bands"):
                tilt = Matrix.Rotation(rnd.uniform(-.25, .25), 4, "X")
                band(bm, tilt @ Matrix.Rotation(math.pi / 2, 4, "Y"), .12, .07, rnd)
                band(bm, tilt @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Rotation(.35, 4, "Y"), .10, .06, rnd)
        return go
    return old_shape(f, rnd)


def old_shape(kind_shape, rnd):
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


def accent(col, vein):
    """The kind's own colour, shown on bands, crystals and cracks; a dark vein (scorched crust) uses the body colour."""
    return vein if bright(vein) > .12 else "#ff9a40"          # scorched crust glows like embers


def sat(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return max(c) - min(c)


def glow_col(acc_, warm):
    """A grey or white accent can't glow: crystals then glow icy blue, cracks glow ember orange."""
    if sat(acc_) <= .12:
        return "#ff8a30" if warm else "#8fe4ff"
    import colorsys                                   # pale tints (mint, peach) get pushed to a full colour so they glow
    h, s_, v = colorsys.rgb_to_hsv(*[int(acc_[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return "#%02x%02x%02x" % tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, max(s_, .62), 1))


def materials(kid, cls, col0, vein):
    metal, rough, veins, glints, ice, glow = RCLS[cls]
    acc_ = accent(col0, vein)
    col = mixh(col0, "#7a7068", .5)                 # the body stays rock: the kind's colour only tints it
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
    hot_ = glow_col(acc_, True)
    crack = M("tr-crack-" + kid, hot_, 0, 0.3, hot_, 1.4)
    r_, g_, b_ = lin(col)
    dark = M("tr-body2-" + kid, "#%02x%02x%02x" % tuple(int(255 * (c * 0.62) ** (1 / 2.2)) for c in (r_, g_, b_)), metal * 0.55, max(0.3, rough * 0.8))
    rim = rim_col(col0, vein)
    metal_ = M("tr-metal-" + kid, mixh("#7e8896", acc_, .45), .9, .3)
    edge = M("tr-edge-" + kid, mixh(col, rim, .3), metal * .4, .35, mixh(col, rim, .3), .15)
    g_ = glow_col(acc_, False)
    gem = M("tr-gem-" + kid, g_, .1, .15, g_, 1.25, coat=1.0)
    return [body, acc, frost, crack, dark, metal_, edge, gem]


def mixh(a, b, k):
    a, b = (a if isinstance(a, str) else "#%02x%02x%02x" % a), (b if isinstance(b, str) else "#%02x%02x%02x" % b)
    return "#" + "".join("%02x" % round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (1, 3, 5))


def rim_col(col, vein):
    """The rim light: the vein colour lifted towards white; a dark vein (scorched crust) uses the body colour instead."""
    return mixh(vein if bright(vein) > .12 else col, "#ffffff", .35)


def paint(o, rnd, cls, shape_):
    """Face materials: 0 body, 1 accent (ore veins, vents, gem studs, key bands), 2 frost on the up faces."""
    metal, rough, veins, glints, ice, glow = RCLS[cls]
    me = o.data
    up = Vector((0.2, -0.3, 1)).normalized()
    share = 0.04 + 0.12 * max(veins, glints, glow)
    kp = me.attributes.get(KEEP)
    for p in me.polygons:
        if kp and kp.data[p.index].value:
            pass
        elif shape_ == "rock":
            p.material_index = 2 if ice > 0.3 and p.normal.dot(up) > 0.55 and rnd.random() < 0.6 * ice else (4 if rnd.random() < .35 else 0)
        elif shape_ in ("pebble", "clump"):
            p.material_index = 1 if rnd.random() < share * .6 else 0
        elif shape_ == "prism" and p.center.z > -0.1:
            p.material_index = 1 if (glow or veins or ice > 0.5) and rnd.random() < 0.5 else 0
        elif shape_ == "debris":
            p.material_index = 1 if abs(p.center.x) > 0.75 else 0
        elif rnd.random() < share:
            p.material_index = 1
        elif shape_ not in ("debris",) and rnd.random() < 0.3:
            p.material_index = 4
        elif ice > 0.3 and p.normal.dot(up) > 0.55 and rnd.random() < 0.7 * ice:
            p.material_index = 2
        p.use_smooth = shape_ in ("pebble", "clump")


def finish_mesh(o, bevel=BEVEL, facets=False, radius=1.0):
    """Bevel, centre, scale to radius. Faceted shapes bevel only their real edges, and the bevel takes the light edge
    material, so every facet gets a bright rim in the game too (not only under the sprite rim light)."""
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments, bv.limit_method = bevel, 2, "NONE"
    if facets:
        bv.limit_method, bv.angle_limit, bv.material, bv.width = "ANGLE", math.radians(24), 6, bevel * .9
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
        v.co *= radius / r
    me.update()


def crack(o, rnd, pieces, push_=0.11):
    """The hit state: cut the rock by planes through the middle, cap each cut with the glowing crack material,
    and push the chunks apart a little so the seams show. All chunks go into one mesh."""
    n1 = Vector((rnd.uniform(-0.3, 0.3), 1, rnd.uniform(-0.4, 0.4))).normalized()
    n2 = Vector((1, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.5, 0.5))).normalized()
    c0 = Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1)))
    signs = [(1, 1), (1, -1), (-1, 1), (-1, -1)] if pieces == 4 else [(1, 0), (-1, 0)]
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
        push = (ctr - c0).normalized() * push_ if (ctr - c0).length > 1e-4 else Vector()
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


def rig(rimc=(0.45, 0.85, 1.0)):
    for o in [o for o in bpy.context.scene.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.05, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    for nm, loc, col, e, sz in (("key", (-3, -4, 4), (1.0, 0.88, 0.74), 700, 3), ("rim", (3, 4.5, 2.2), rimc, 2600, 2), ("rim2", (-3.5, 3.5, 2.6), rimc, 1300, 1.5),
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


for k in KINDS:
    kid, cls, col, vein = k["id"], k["cls"], k["col"], k["vein"]
    if ONLY and kid not in ONLY:
        continue
    reset()
    rnd = random.Random(seed_of(kid))
    shp = form(k)
    o = mk(shape(shp, rnd))
    for m in materials(kid, cls, col, vein):
        o.data.materials.append(m)
    fam = shp != "debris"
    paint(o, rnd, cls, "rock" if fam else shp)
    finish_mesh(o, facets=fam, radius=.9 if k["code"] == "1" else 1.0)
    rgb = tuple(int(rim_col(col, vein)[i:i + 2], 16) / 255 for i in (1, 3, 5))
    if not os.environ.get("NO_SPRITES"):
        rig(tuple(c ** 2.2 for c in rgb))
    stages = [(c_, sfx) for c_, sfx in ((crack(o, random.Random(seed_of(kid) + 7), 2, .15), "-cracked"),
                                       (crack(o, random.Random(seed_of(kid) + 7), 4, .22), "-cracked2"))
              if sfx == "-cracked" or k["code"] == "3"]
    for ob, suffix in [(o, "")] + stages:
        vcol(ob)
        export(ob, os.path.join(GLB, kid + suffix + ".glb"))
        if not os.environ.get("NO_SPRITES"):      # sprites can also be shot from the GLBs: art-src/meteors/shoot_toyrocks.mjs
            shoot(ob, os.path.join(ART, kid + suffix + ".webp"))
    print("TOY", kid, shp, len(o.data.polygons), len(stages[-1][0].data.polygons), flush=True)
