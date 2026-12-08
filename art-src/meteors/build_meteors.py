"""Rift Breaker v3: the 40 meteoroid kinds as GLBs and 256 px icons.

Headless:
  Blender -b -P art-src/meteors/build_meteors.py -- <base_dir> <glb_out_dir> <png_out_dir> [kind-id ...]

<base_dir> holds the six Meshy base shapes (round, jagged, slab, rubble, comet, shard .glb,
already simplified). Pebble, prism (crystal cluster) and debris (satellite, probe, marker) are
built here. Each kind = its shape + a small seeded deformation + a material made from its
colour, vein colour and class (metal, roughness, ore veins, crystal glints, ice, glow), baked
to 512 px base colour and emission textures. One joined mesh per GLB, at most 10k triangles.
Kinds, colours and classes mirror ROCKS / RCLS in public/index.html (branch voyage-v3).
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
BASE, GLB_OUT, PNG_OUT = a[0], a[1], a[2]
ONLY = a[3:]
TEX = 512
MAX_TRIS = 9500

# class -> [metal, rough, veins, glints, ice, glow]   (RCLS)
RCLS = {"dust": [0, .95, 0, .15, 0, 0], "stone": [0, .85, 0, .55, 0, 0], "crust": [.15, .55, 0, .25, 0, 0],
        "debris": [.85, .3, 0, 0, 0, 0], "iron": [.9, .42, 0, 0, 0, 0], "volatile": [0, .4, .55, 0, .4, .9],
        "ore": [.25, .55, 1, 0, 0, 0], "pallasite": [.75, .3, 0, 1, 0, 0], "glass": [.1, .12, 0, 0, .9, .4],
        "key": [.55, .4, 0, 0, 0, 1], "basalt": [0, .8, 0, .2, 0, 0], "stonyiron": [.55, .45, 0, .7, 0, 0],
        "carbon": [0, .9, 0, .12, 0, 0], "ice": [0, .18, 0, .25, 1, 0], "tholin": [0, .7, 0, .35, .25, 0],
        "comet": [0, .9, 0, .35, .45, 0], "shard": [.35, .45, 0, .3, .1, 0], "oreice": [0, .2, .9, 0, .9, 0]}

# id, class, shape, colour, vein colour   (ROCKS)
KINDS = [
    ("m-pebble", "dust", "pebble", "#b8a890", "#ffd08a"), ("m-chondrite", "stone", "round", "#9a958c", "#efe8dc"),
    ("m-fusion", "crust", "jagged", "#5a4c42", "#1a1512"), ("m-debris", "debris", "debris", "#b0b4bc", "#e3b95c"),
    ("m-iron-small", "iron", "slab", "#7a8088", "#c9cfd8"), ("m-ice-pebble", "volatile", "round", "#cfe8f4", "#ff5d73"),
    ("m-carbon", "ore", "round", "#2e2a28", "#ffc14a"), ("m-glass", "glass", "prism", "#2a3a30", "#bfffd8"),
    ("m-key-stream", "key", "jagged", "#5a6a70", "#4fd6c8"), ("m-dust", "dust", "rubble", "#a89880", "#ffd08a"),
    ("m-s-type", "stone", "jagged", "#a88a68", "#f0e0c0"), ("m-l-chondrite", "stone", "round", "#c8c0b0", "#ffffff"),
    ("m-basalt", "basalt", "slab", "#4e4644", "#a09088"), ("m-m-type", "iron", "slab", "#6a6e76", "#c9cfd8"),
    ("m-platinum", "ore", "slab", "#7a7a80", "#f4f0e8"), ("m-pallasite", "pallasite", "round", "#7a6a5a", "#b8d84a"),
    ("m-mesosiderite", "stonyiron", "jagged", "#6a625a", "#d8dce4"), ("m-c-type", "carbon", "rubble", "#3a3634", "#8a7a6a"),
    ("m-volatile-belt", "volatile", "jagged", "#8a6a5a", "#ff5d73"), ("m-key-belt", "key", "debris", "#c9a040", "#4fd6c8"),
    ("m-water-ice", "ice", "prism", "#cfeaf8", "#ffffff"), ("m-methane", "volatile", "round", "#e8a8b8", "#ff5d73"),
    ("m-nitrogen", "ice", "round", "#e4e0f4", "#ffffff"), ("m-tholin", "tholin", "jagged", "#a85a44", "#ffd0b8"),
    ("m-dirty-snow", "comet", "rubble", "#8a8a90", "#e8f4ff"), ("m-ammonia", "oreice", "round", "#b8d8e0", "#7fe6da"),
    ("m-ice-core", "oreice", "prism", "#9fc8ec", "#c8f0ff"), ("m-frozen-iron", "iron", "slab", "#5a6878", "#cfe8ff"),
    ("m-crystal-ice", "glass", "prism", "#d8f4ff", "#ffffff"), ("m-key-ice", "key", "debris", "#c8ccd4", "#4fd6c8"),
    ("m-oort", "comet", "comet", "#8a92a0", "#dfefff"), ("m-dark-comet", "crust", "comet", "#3a363e", "#8a7aa0"),
    ("m-interstellar", "shard", "shard", "#8a6a5a", "#ffb88a"), ("m-graphite", "carbon", "pebble", "#4a4a52", "#9a9aa8"),
    ("m-presolar", "ore", "round", "#4a4458", "#d8c8ff"), ("m-diamond", "pallasite", "jagged", "#3a3a40", "#e8f8ff"),
    ("m-rogue-iron", "iron", "slab", "#4e4a56", "#c9cfd8"), ("m-cryovolcanic", "volatile", "round", "#b8c8d8", "#ff5d73"),
    ("m-quasi", "glass", "jagged", "#3a3048", "#c8b4ff"), ("m-key-dark", "key", "debris", "#c9a040", "#4fd6c8"),
    # galaxy chapters after the gate at Proxima b
    ("g-sgra-1", "crust", "jagged", "#3a2620", "#ffa030"), ("g-sgra-2", "glass", "prism", "#4a3410", "#ffe0a0"),
    ("g-sgra-3", "iron", "slab", "#3e4048", "#e8ecff"), ("g-sgra-4", "pallasite", "prism", "#24242e", "#fff6d8"),
    ("g-lmc-1", "dust", "rubble", "#7a5a68", "#ff9ab8"), ("g-lmc-2", "ice", "round", "#e07898", "#ff5a90"),
    ("g-lmc-3", "volatile", "jagged", "#2a2224", "#ff5030"), ("g-lmc-4", "glass", "prism", "#3a2a48", "#ffb0e0"),
    ("g-and-1", "ice", "shard", "#4a78e0", "#c8e4ff"), ("g-and-2", "iron", "slab", "#5a5248", "#d8c8a0"),
    ("g-and-3", "carbon", "round", "#1a1828", "#7a5aff"), ("g-and-4", "key", "debris", "#8a8ea0", "#7ad0ff"),
]
# per-kind overrides so kinds that share a class still look different:
#   base: Meshy shape to start from, scale: stretch before the wobble, deform: wobble strength,
#   pits: thumbprint dents cut into the geometry (iron), etch: Widmanstatten strength,
#   frost: white rime on the upward faces, vents: glowing vent holes instead of cracks, dark: crust darkening
TWEAK = {
    "m-iron-small": dict(base="slab", scale=(1.0, 1.0, 1.0), deform=0.06, pits=0.06, etch=0.0),
    "m-m-type": dict(base="round", scale=(1.0, 0.82, 0.62), deform=0.05, etch=0.45),
    "m-frozen-iron": dict(base="jagged", scale=(1.0, 0.95, 0.8), deform=0.06, etch=0.2, frost=0.8),
    "m-rogue-iron": dict(base="shard", fit=(1.0, 0.5, 0.42), deform=0.05, pits=0.06, etch=0.0, dark=0.35),
    "m-ice-pebble": dict(base="round", scale=(1.0, 0.75, 0.5), deform=0.22, frost=1.0, glow=0.35),
    "m-methane": dict(base="rubble", scale=(1.0, 0.9, 0.85), deform=0.06),
    "g-sgra-1": dict(base="jagged", scale=(1.0, 0.8, 0.7), deform=0.1, glow=0.9, dark=0.5),     # plasma-scorched
    "g-sgra-3": dict(base="round", scale=(1.0, 0.92, 0.85), deform=0.03, pits=0.04, etch=0.55, dark=0.2),  # neutron-dense
    "g-lmc-1": dict(base="rubble", scale=(1.0, 0.85, 0.75), deform=0.08, glow=0.3),            # nebula dust clod
    "g-lmc-2": dict(base="round", scale=(1.0, 0.85, 0.7), deform=0.16, frost=0.2, keep=True),             # pink hydrogen ice
    "g-lmc-3": dict(base="jagged", scale=(1.0, 0.9, 0.9), deform=0.12, vents=True, dark=0.3),  # supernova slag
    "g-and-1": dict(base="shard", fit=(1.0, 0.45, 0.35), deform=0.04, frost=0.15, glow=0.4, keep=True),            # blue-ice spiral shard
    "g-and-2": dict(base="comet", scale=(1.0, 0.8, 0.7), deform=0.06, pits=0.05, etch=0.3),     # ancient metal
    "g-and-3": dict(base="round", scale=(1.0, 0.95, 0.8), deform=0.12, glow=0.6),              # void stone
    "m-cryovolcanic": dict(base="round", scale=(1.0, 1.0, 0.92), deform=0.04, vents=True, dark=0.45),
}
DEBRIS_STYLE = {"g-and-4": "wreck", "m-debris": "satellite", "m-key-belt": "marker", "m-key-ice": "probe", "m-key-dark": "plaque"}


def lin(hexcol):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(hexcol[i:i + 2], 16)) for i in (1, 3, 5))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 1
    s.render.bake.margin = 6
    return s


def only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def tris(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def normalise(obj):
    """Centre on the origin, longest half-extent 1, transforms applied."""
    only(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in obj.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)])
    hi = Vector([max(v[i] for v in vs) for i in range(3)])
    c, r = (lo + hi) / 2, max(hi - lo) / 2
    for v in obj.data.vertices:
        v.co = (v.co - c) / r


def cap_tris(obj, limit=MAX_TRIS):
    if tris(obj) > limit:
        only(obj)
        m = obj.modifiers.new("dec", "DECIMATE")
        m.ratio = limit / tris(obj) * 0.97
        bpy.ops.object.modifier_apply(modifier="dec")


# ---------------------------------------------------------------- shapes
def load_base(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE, name + ".glb"))
    new = [o for o in set(bpy.data.objects) - before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in new:
        if o.type != "MESH":
            for ch in o.children:
                ch.parent = None
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    obj = meshes[0]
    if len(meshes) > 1:
        only(obj)
        for m in meshes[1:]:
            m.select_set(True)
        bpy.ops.object.join()
    obj.name = "base_" + name
    normalise(obj)
    cap_tris(obj)
    return obj


def smart_uv(obj):
    only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")


def join(parts, name):
    only(parts[0])
    for p in parts[1:]:
        p.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


def make_prism(seed):
    """A spray of 5-7 hexagonal crystals with pointed tips, growing from one root."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    n = rnd.choice([5, 6, 7])
    for i in range(n):
        L = rnd.uniform(1.0, 1.5) if i == 0 else rnd.uniform(0.45, 1.1)
        r = rnd.uniform(0.2, 0.26) if i == 0 else rnd.uniform(0.09, 0.18)
        tilt = 0 if i == 0 else rnd.uniform(0.45, 1.05)
        az = i * 2 * math.pi / (n - 1) + rnd.uniform(-0.3, 0.3)
        M = Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Rotation(rnd.uniform(0, 1), 4, "Z")
        ring = lambda z: [bm.verts.new(M @ Vector((r * math.cos(k * math.pi / 3), r * math.sin(k * math.pi / 3), z))) for k in range(6)]
        lo, hi = ring(-0.15), ring(L)
        tip = bm.verts.new(M @ Vector((0, 0, L + r * 1.6)))
        bm.faces.new(list(reversed(lo)))
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((lo[k], lo[k2], hi[k2], hi[k]))
            bm.faces.new((hi[k], hi[k2], tip))
    o = bpy.data.objects.new("prism", bpy.data.meshes.new("prism"))
    bpy.context.scene.collection.objects.link(o)
    bm.to_mesh(o.data)
    bm.free()
    o.rotation_euler = (math.radians(65), 0, math.radians(25))
    normalise(o)
    smart_uv(o)
    return o


def box(size, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    return o


def make_debris(style, seed):
    parts = []
    if style == "satellite":
        parts.append(box((0.5, 0.6, 0.5), (0, 0, 0)))
        for s in (-1, 1):
            parts.append(box((1.1, 0.04, 0.45), (s * 0.85, 0, 0)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.04, depth=0.5, location=(0, 0, 0.45))
        parts.append(bpy.context.active_object)
    elif style == "probe":
        parts.append(box((0.45, 0.45, 0.55), (0, 0, -0.1)))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.6, location=(0, 0, 0.5))
        dish = bpy.context.active_object
        bm = bmesh.new()
        bm.from_mesh(dish.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -0.25], context="VERTS")
        bm.to_mesh(dish.data)
        bm.free()
        dish.scale = (1, 1, 0.5)
        sol = dish.modifiers.new("s", "SOLIDIFY")
        sol.thickness = 0.04
        only(dish)
        bpy.ops.object.modifier_apply(modifier="s")
        parts.append(dish)
        for ang in (0, 2.1, 4.2):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=0.9,
                                                location=(math.cos(ang) * 0.45, math.sin(ang) * 0.45, -0.35),
                                                rotation=(math.sin(ang) * 1.1, -math.cos(ang) * 1.1, 0))
            parts.append(bpy.context.active_object)
    elif style == "marker":
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.06, depth=1.8, location=(0, 0, 0))
        parts.append(bpy.context.active_object)
        parts.append(box((0.5, 0.35, 0.4), (0, 0, -0.55)))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.16, location=(0, 0, 0.95))
        parts.append(bpy.context.active_object)
        parts.append(box((0.5, 0.03, 0.32), (0.3, 0, 0.55)))
    elif style == "wreck":  # a broken arc of an alien gate ring with loose plates
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.16, major_segments=48, minor_segments=8)
        ring = bpy.context.active_object
        bm = bmesh.new()
        bm.from_mesh(ring.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if math.atan2(v.co.y, v.co.x) < -0.6], context="VERTS")
        bm.to_mesh(ring.data)
        bm.free()
        parts.append(ring)
        for k, ang in enumerate((0.0, 1.1, 2.2)):
            parts.append(box((0.28, 0.08, 0.5), (math.cos(ang) * 1.0, math.sin(ang) * 1.0, 0.0), (0.3 * k, 0, ang)))
        parts.append(box((0.3, 0.22, 0.06), (0.55, -0.75, 0.25), (0.6, 0.4, 0.2)))
        parts.append(box((0.2, 0.15, 0.05), (0.2, -0.95, -0.2), (0.2, 1.0, 0.5)))
    else:  # plaque: a probe bus with a gold plaque and a long boom
        parts.append(box((0.7, 0.5, 0.25), (0, 0, 0)))
        parts.append(box((0.45, 0.04, 0.3), (0, -0.28, 0.05)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.03, depth=1.6, location=(0.9, 0, 0), rotation=(0, math.radians(90), 0))
        parts.append(bpy.context.active_object)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.1, location=(1.7, 0, 0))
        parts.append(bpy.context.active_object)
    for p in parts:
        only(p)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o = join(parts, "debris_" + style)
    normalise(o)
    smart_uv(o)
    return o


def deform(obj, seed, strength):
    """Small seeded wobble so kinds that share a base shape get their own silhouette."""
    tex = bpy.data.textures.new("w%d" % seed, "CLOUDS")
    tex.noise_scale = 0.6
    only(obj)
    m = obj.modifiers.new("w", "DISPLACE")
    m.texture, m.strength, m.mid_level = tex, strength, 0.5
    m.texture_coords = "OBJECT"
    e = bpy.data.objects.new("wofs", None)
    bpy.context.scene.collection.objects.link(e)
    e.location = (seed * 1.37, seed * 0.71, seed * 2.3)
    m.texture_coords_object = e
    bpy.ops.object.modifier_apply(modifier="w")
    bpy.data.objects.remove(e)


def pits(obj, seed, depth):
    """Thumbprint dents (regmaglypts) pushed into the surface, so they show under any in-game tint."""
    tex = bpy.data.textures.new("p%d" % seed, "VORONOI")
    tex.noise_scale = 0.28
    tex.distance_metric = "DISTANCE"
    only(obj)
    m = obj.modifiers.new("p", "DISPLACE")
    m.texture, m.strength, m.mid_level = tex, depth, 1.0
    m.texture_coords = "OBJECT"
    bpy.ops.object.modifier_apply(modifier="p")
    sm = obj.modifiers.new("s", "SMOOTH")
    sm.factor, sm.iterations = 0.6, 4
    bpy.ops.object.modifier_apply(modifier="s")


# ---------------------------------------------------------------- material
def build_material(obj, kid, cls, colour, vein, seed, base_img=None, normal_img=None):
    p = RCLS[cls]
    metal, rough, veins, glints, ice, glow = p
    tw = TWEAK.get(kid, {})
    glow = tw.get("glow", glow)
    m = bpy.data.materials.new("mat_" + kid)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    L.new(bsdf.outputs[0], out.inputs[0])

    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def mth(op, x, y=0.0, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in ((0, x), (1, y)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(fac, c1, c2, blend="MIX"):
        n = node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        for i, v in ((0, fac), (6, c1), (7, c2)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif isinstance(v, tuple):
                n.inputs[i].default_value = (*v, 1)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[2]

    tc = node("ShaderNodeTexCoord")
    co = node("ShaderNodeVectorMath", operation="ADD")
    L.new(tc.outputs["Object"], co.inputs[0])
    co.inputs[1].default_value = (seed * 3.1, seed * 1.7, seed * 0.9)
    pos = co.outputs[0]

    # surface detail: the Meshy base colour's light and dark, or procedural noise
    if base_img:
        t = node("ShaderNodeTexImage", image=base_img)
        bw = node("ShaderNodeRGBToBW")
        L.new(t.outputs[0], bw.inputs[0])
        det = bw.outputs[0]
        lo, hi = 0.15, 0.75
    else:
        nz = node("ShaderNodeTexNoise")
        L.new(pos, nz.inputs["Vector"])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 6.0, 8.0
        det = nz.outputs[0]
        lo, hi = 0.3, 0.7
    mr = node("ShaderNodeMapRange")
    L.new(det, mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value = lo, hi
    mr.inputs[3].default_value, mr.inputs[4].default_value = 0.55, 1.35
    col = mix(1.0, lin(colour), mr.outputs[0], "MULTIPLY")
    emit = mix(0.0, (0, 0, 0), (0, 0, 0))
    vc = lin(vein)

    if veins and not tw.get("vents"):
        vo = node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        wn = node("ShaderNodeTexNoise")
        L.new(pos, wn.inputs["Vector"])
        wn.inputs["Scale"].default_value = 3.0
        wp = node("ShaderNodeVectorMath", operation="ADD")
        L.new(pos, wp.inputs[0])
        sc = node("ShaderNodeVectorMath", operation="SCALE")
        L.new(wn.outputs[1], sc.inputs[0])
        sc.inputs["Scale"].default_value = 0.25
        L.new(sc.outputs[0], wp.inputs[1])
        L.new(wp.outputs[0], vo.inputs["Vector"])
        vo.inputs["Scale"].default_value = 3.5
        mask = mth("LESS_THAN", vo.outputs["Distance"], 0.035)
        col = mix(mth("MULTIPLY", mask, veins), col, vc)
        emit = mix(mth("MULTIPLY", mask, veins * 0.9), emit, vc)
    if glints:
        vo = node("ShaderNodeTexVoronoi", feature="F1")
        L.new(pos, vo.inputs["Vector"])
        vo.inputs["Scale"].default_value = 14.0
        sep = node("ShaderNodeSeparateColor")
        L.new(vo.outputs["Color"], sep.inputs[0])
        spot = mth("MULTIPLY", mth("LESS_THAN", vo.outputs["Distance"], 0.28),
                   mth("GREATER_THAN", sep.outputs[0], 1.0 - 0.45 * glints))
        col = mix(spot, col, vc)
        emit = mix(mth("MULTIPLY", spot, 0.25 * glints), emit, vc)
    if tw.get("dark"):
        sh = node("ShaderNodeTexNoise")
        L.new(pos, sh.inputs["Vector"])
        sh.inputs["Scale"].default_value = 2.0
        col = mix(mth("MULTIPLY", mth("GREATER_THAN", sh.outputs[0], 0.45), tw["dark"]), col, (0.03, 0.03, 0.035))
    if cls == "iron" and tw.get("etch", 0.35):   # Widmanstatten pattern: crossing etched bands
        en = node("ShaderNodeTexNoise")
        L.new(pos, en.inputs["Vector"])
        en.inputs["Scale"].default_value = 1.2
        es = node("ShaderNodeVectorMath", operation="SCALE")
        L.new(en.outputs[1], es.inputs[0])
        es.inputs["Scale"].default_value = 0.5
        ea = node("ShaderNodeVectorMath", operation="ADD")
        L.new(pos, ea.inputs[0])
        L.new(es.outputs[0], ea.inputs[1])
        etch_pos = ea.outputs[0]
        lines = None
        for k, axis in enumerate("XYZ"):
            w = node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=axis)
            L.new(etch_pos, w.inputs["Vector"])
            w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 1.6 + k * 0.5, 4.0
            band = mth("GREATER_THAN", w.outputs["Fac"], 0.975)
            lines = band if lines is None else mth("MAXIMUM", lines, band)
        col = mix(mth("MULTIPLY", lines, tw.get("etch", 0.35)), col, vc)
    if ice and cls != "glass" and not tw.get("keep"):   # glass (and "keep" kinds) hold their own colour
        col = mix((ice if cls in ("ice", "oreice") else ice * 0.3) * 0.35, col, (0.8, 0.92, 1.0))
        emit = mix(ice * 0.06, emit, (0.6, 0.85, 1.0))
    if tw.get("frost"):   # rime on the faces turned up
        sepn = node("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Normal"], sepn.inputs[0])
        fn = node("ShaderNodeTexNoise")
        L.new(pos, fn.inputs["Vector"])
        fn.inputs["Scale"].default_value = 9.0
        up = mth("ADD", sepn.outputs[2], mth("MULTIPLY", fn.outputs[0], 0.6))
        rime = mth("MULTIPLY", mth("GREATER_THAN", up, 0.55), tw["frost"])
        col = mix(rime, col, (0.86, 0.93, 1.0))
    if tw.get("vents"):   # glowing vent holes with a dark rim
        vv = node("ShaderNodeTexVoronoi", feature="F1")
        L.new(pos, vv.inputs["Vector"])
        vv.inputs["Scale"].default_value = 2.6
        hole = mth("LESS_THAN", vv.outputs["Distance"], 0.15)
        rim = mth("LESS_THAN", vv.outputs["Distance"], 0.3)
        col = mix(rim, col, (0.02, 0.02, 0.025))
        col = mix(hole, col, vc)
        emit = mix(mth("MULTIPLY", hole, 2.5), emit, vc)
        glow = 0
    if glow:
        nz = node("ShaderNodeTexNoise")
        L.new(pos, nz.inputs["Vector"])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 3.0, 6.0
        cv = node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")   # thin crack lines, also crisp on flat faces
        cw = node("ShaderNodeVectorMath", operation="ADD")
        L.new(pos, cw.inputs[0])
        cs = node("ShaderNodeVectorMath", operation="SCALE")
        L.new(nz.outputs[1], cs.inputs[0])
        cs.inputs["Scale"].default_value = 0.35
        L.new(cs.outputs[0], cw.inputs[1])
        L.new(cw.outputs[0], cv.inputs["Vector"])
        cv.inputs["Scale"].default_value = 2.2
        crack = mth("LESS_THAN", cv.outputs["Distance"], 0.012 if cls == "key" else 0.022)
        if cls == "key":   # beacons: a glowing band instead of cracks
            sepz = node("ShaderNodeSeparateXYZ")
            L.new(tc.outputs["Object"], sepz.inputs[0])
            crack = mth("MAXIMUM", crack, mth("LESS_THAN", mth("ABSOLUTE", sepz.outputs[2]), 0.06))
        col = mix(mth("MULTIPLY", crack, glow), col, vc)
        emit = mix(mth("MULTIPLY", crack, glow * 2.5), emit, vc)

    bsdf.inputs["Metallic"].default_value = min(metal, 0.7)
    bsdf.inputs["Roughness"].default_value = max(rough, 0.3) if cls == "glass" else rough
    if cls in ("ice", "oreice") and not tw.get("keep"):
        bsdf.inputs["Coat Weight"].default_value = 0.5
    if normal_img:
        nt = node("ShaderNodeTexImage", image=normal_img)
        nt.image.colorspace_settings.name = "Non-Color"
        nm = node("ShaderNodeNormalMap")
        L.new(nt.outputs[0], nm.inputs["Color"])
        L.new(nm.outputs[0], bsdf.inputs["Normal"])
    obj.data.materials.clear()
    obj.data.materials.append(m)

    # bake colour and emission to 512 textures, then wire them in place of the procedural graph
    def bake(sock, name, scale=1.0):
        img = bpy.data.images.new(name, TEX, TEX, alpha=False)
        t = node("ShaderNodeTexImage", image=img)
        em = node("ShaderNodeEmission")
        L.new(sock, em.inputs[0])
        em.inputs[1].default_value = scale
        L.new(em.outputs[0], out.inputs[0])
        for n in N:
            n.select = False
        t.select = True
        N.active = t
        only(obj)
        bpy.ops.object.bake(type="EMIT")
        img.pack()
        return t

    tcol = bake(col, kid + "_col")
    has_emit = veins or glints > 0.3 or glow or ice > 0.5
    temit = bake(emit, kid + "_emit") if has_emit else None
    L.new(bsdf.outputs[0], out.inputs[0])
    L.new(tcol.outputs[0], bsdf.inputs["Base Color"])
    if temit:
        L.new(temit.outputs[0], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return m


def bake_ao(obj):
    """Ambient occlusion into a vertex colour (glTF COLOR_0), so crevices stay dark under any in-game tint."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 32
    ca = obj.data.color_attributes.new("AO", "BYTE_COLOR", "POINT")
    obj.data.color_attributes.active_color = ca
    s.render.bake.target = "VERTEX_COLORS"
    only(obj)
    bpy.ops.object.bake(type="AO")
    s.render.bake.target = "IMAGE_TEXTURES"
    s.cycles.samples = 1
    # lift the floor so AO shades rather than blackens
    for d in ca.data:
        v = 0.35 + 0.65 * d.color[0]
        d.color = (v, v, v, 1)


# ---------------------------------------------------------------- icon render
def render_icon(obj, path):
    s = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            s.render.engine = eng
            break
        except TypeError:
            pass
    s.render.resolution_x = s.render.resolution_y = 256
    s.render.film_transparent = True
    s.view_settings.view_transform = "AgX"
    s.render.image_settings.file_format = "WEBP"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.quality = 85
    if not s.world:
        s.world = bpy.data.worlds.new("w")
        s.world.use_nodes = True
        s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.22, 0.26, 1)
        s.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    cam = s.camera
    if not cam:
        cd = bpy.data.cameras.new("c")
        cd.type = "ORTHO"
        cam = bpy.data.objects.new("c", cd)
        s.collection.objects.link(cam)
        s.camera = cam
        for name, loc, col, e in (("key", (-3, -4, 4), (1.0, 0.86, 0.7), 600),
                                  ("rim", (4, 3, 2), (0.45, 0.75, 1.0), 900),
                                  ("fill", (4, -4, -1), (0.8, 0.85, 1.0), 120)):
            ld = bpy.data.lights.new(name, "AREA")
            ld.energy, ld.color, ld.size = e, col, 3
            lo = bpy.data.objects.new(name, ld)
            s.collection.objects.link(lo)
            lo.location = loc
            lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    d = Vector((0.55, -1.0, 0.45)).normalized()
    cam.location = d * 10
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 2.35
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- main
os.makedirs(GLB_OUT, exist_ok=True)
os.makedirs(PNG_OUT, exist_ok=True)
for i, (kid, cls, shape, colour, vein) in enumerate(KINDS):
    if ONLY and kid not in ONLY:
        continue
    s = reset()
    rnd = random.Random(i * 101 + 7)
    base_img = normal_img = None
    tw = TWEAK.get(kid, {})
    if shape in ("round", "jagged", "slab", "rubble", "comet", "shard", "pebble"):
        obj = load_base(tw.get("base") or ("round" if shape == "pebble" else shape))
        mat0 = obj.data.materials[0] if obj.data.materials else None
        if mat0:
            for n in mat0.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    lk = n.outputs[0].links
                    to = lk[0].to_socket.name if lk else ""
                    if to == "Base Color" or (lk and lk[0].to_node.type == "MIX"):
                        base_img = base_img or n.image
                    elif lk and lk[0].to_node.type == "NORMAL_MAP":
                        normal_img = n.image
        if shape == "pebble":
            obj.scale = (1.25, 0.9, 0.7)
            normalise(obj)
            deform(obj, i, 0.18)
        else:
            obj.scale = tw.get("scale") or [rnd.uniform(0.82, 1.18) for _ in range(3)]
            normalise(obj)
            deform(obj, i, tw.get("deform") or rnd.uniform(0.05, 0.13))
        if tw.get("fit"):   # set the extents ratio, longest axis first
            normalise(obj)
            vs = [v.co for v in obj.data.vertices]
            ext = [max(v[k] for v in vs) - min(v[k] for v in vs) for k in range(3)]
            order = sorted(range(3), key=lambda k: -ext[k])
            sc = [1, 1, 1]
            for rank, k in enumerate(order):
                sc[k] = tw["fit"][rank] / (ext[k] / ext[order[0]])
            for v in obj.data.vertices:
                v.co = Vector([v.co[k] * sc[k] for k in range(3)])
        if tw.get("pits"):
            pits(obj, i, tw["pits"])
        obj.rotation_euler = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28))
        normalise(obj)
    elif shape == "prism":
        obj = make_prism(i)
    else:
        obj = make_debris(DEBRIS_STYLE.get(kid, "satellite"), i)
    for o in list(bpy.data.objects):
        if o is not obj:
            bpy.data.objects.remove(o)
    cap_tris(obj)
    only(obj)
    bpy.ops.object.shade_smooth() if shape not in ("debris", "prism") else bpy.ops.object.shade_flat()
    build_material(obj, kid, cls, colour, vein, i, base_img, normal_img)
    bake_ao(obj)
    only(obj)
    obj.name = kid
    bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, kid + ".glb"), export_format="GLB", use_selection=True,
                              export_vertex_color="ACTIVE")
    render_icon(obj, os.path.join(PNG_OUT, kid + ".webp"))
    print("KIND", kid, shape, "tris", tris(obj))
