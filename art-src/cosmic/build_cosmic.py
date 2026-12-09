"""Rift Breaker v3: the space objects that replace the crypto coins, the gravity bodies and the resource icons.

Headless:
  Blender -b -P art-src/cosmic/build_cosmic.py -- <glb_dir> <icon_dir> [ids]

Every object is built from simple parts, joined into ONE mesh with ONE material whose colour (with baked
ambient occlusion and the glow painted in) sits in a single 512 texture: field3d.js loads pickups that way
(first mesh, material.map, emissiveMap = map). Run gltf-transform on the GLBs afterwards (README).
The ids, names and what each one does are in public/data/cosmic.json.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
GLB_OUT, ICON_OUT = a[0], a[1]
ONLY = set(a[2:])
TEX = 512


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 16
    s.render.bake.margin = 6
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.22, 0.26, 1)
    return s


PARTS = []


def mat(colour, glow=0.0, var=0.25, scale=5.0, ao=0.6, kind="noise", c2=None, edge=0.0, edge_col=None):
    """A bake material: emission = colour x surface noise x AO, plus a glow lift. kind: noise | radial | cracks | bands."""
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    em = N.new("ShaderNodeEmission")
    L.new(em.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord")

    def math_(op, x, y):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in ((0, x), (1, y)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(fac, x, y, blend="MIX"):
        n = N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", blend
        for i, v in ((0, fac), (6, x), (7, y)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif isinstance(v, tuple):
                n.inputs[i].default_value = (*v, 1)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[2]

    nz = N.new("ShaderNodeTexNoise")
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 8
    base = lin(colour)
    if kind == "radial":   # colour by distance from the object centre: c2 at the inside, colour at the outside
        vl = N.new("ShaderNodeVectorMath")
        vl.operation = "LENGTH"
        L.new(tc.outputs["Object"], vl.inputs[0])
        mr = N.new("ShaderNodeMapRange")
        L.new(vl.outputs["Value"], mr.inputs[0])
        mr.inputs[1].default_value, mr.inputs[2].default_value = edge or 0.35, 1.0
        col = mix(mr.outputs[0], lin(c2), base)
        # spiral streaks
        wv = N.new("ShaderNodeTexWave")
        wv.wave_type, wv.rings_direction = "RINGS", "SPHERICAL"
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 6, 6, 4
        col = mix(0.35, col, wv.outputs["Color"], "MULTIPLY")
    elif kind == "cracks":   # glowing cracks between dark plates
        vo = N.new("ShaderNodeTexVoronoi")
        vo.feature = "DISTANCE_TO_EDGE"
        L.new(tc.outputs["Object"], vo.inputs["Vector"])
        vo.inputs["Scale"].default_value = scale
        mr = N.new("ShaderNodeMapRange")
        L.new(vo.outputs["Distance"], mr.inputs[0])
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.02, 0.09
        col = mix(mr.outputs[0], lin(c2), base)
    elif kind == "bands":    # rainbow along x, for the spectrum fan
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs[0])
        cr = N.new("ShaderNodeValToRGB")
        L.new(math_("MULTIPLY_ADD", sep.outputs[2], 1.4) if False else sep.outputs[2], cr.inputs[0])
        col = cr.outputs[0]
        el = cr.color_ramp.elements
        el[0].position, el[0].color = 0.0, (1, 0.05, 0.02, 1)
        el[1].position, el[1].color = 1.0, (0.35, 0.05, 1, 1)
        for p, c in ((0.2, (1, 0.45, 0.02)), (0.4, (1, 0.95, 0.1)), (0.6, (0.1, 1, 0.2)), (0.8, (0.05, 0.4, 1))):
            e = el.new(p)
            e.color = (*c, 1)
    else:
        col = base
    if kind != "bands":
        mr = N.new("ShaderNodeMapRange")
        L.new(nz.outputs[0], mr.inputs[0])
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.3, 0.7
        mr.inputs[3].default_value, mr.inputs[4].default_value = 1 - var, 1 + var
        col = mix(1.0, col, mr.outputs[0], "MULTIPLY")
    if ao > 0:
        aon = N.new("ShaderNodeAmbientOcclusion")
        aon.inputs["Distance"].default_value = 0.4
        mr = N.new("ShaderNodeMapRange")
        L.new(aon.outputs["AO"], mr.inputs[0])
        mr.inputs[3].default_value = 1 - ao
        col = mix(1.0, col, mr.outputs[0], "MULTIPLY")
    if glow:   # lift towards white: the texture carries the glow, the game adds emissive = map
        col = mix(glow * 0.45, col, (1, 1, 1), "SCREEN")
    L.new(col, em.inputs[0])
    return m


def add(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    PARTS.append(o)
    return o


def sphere(r, loc=(0, 0, 0), sub=4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    return bpy.context.active_object


def uvs(r, loc=(0, 0, 0), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    return bpy.context.active_object


def torus(R, r, loc=(0, 0, 0), rot=(0, 0, 0), seg=64, mseg=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=mseg, location=loc, rotation=rot)
    return bpy.context.active_object


def cone(r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), v=24):
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    return bpy.context.active_object


def cyl(r, depth, loc=(0, 0, 0), rot=(0, 0, 0), v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=depth, location=loc, rotation=rot)
    return bpy.context.active_object


def box(size, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    return o


def displace(o, strength, scale=1.2, seed=0):
    t = bpy.data.textures.new("d", "CLOUDS")
    t.noise_scale = scale
    t.noise_depth = 2
    md = o.modifiers.new("d", "DISPLACE")
    md.texture, md.strength = t, strength
    md.texture_coords = "LOCAL"
    o.location.x += 0   # keep
    return o


def arc(R, r, frac, loc, rot):
    """An open torus arc (a prominence loop): a torus with the lower part cut away."""
    o = torus(R, r, loc=(0, 0, 0), rot=(0, 0, 0), seg=48, mseg=8)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    cut = [v for v in bm.verts if math.atan2(v.co.y, v.co.x) < -math.pi * (1 - frac) + math.pi * 0 and v.co.y < 0]
    bmesh.ops.delete(bm, geom=cut, context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    o.rotation_euler = rot
    o.location = loc
    return o


# ---------------------------------------------------------------- the objects
def neutron():      # bit -> Neutron star: heavy core
    add(sphere(0.42), mat("#cfe6ff", glow=0.55, var=0.15, scale=9, ao=0))
    t = 0.45
    add(torus(0.8, 0.045, rot=(t, 0.2, 0)), mat("#6fb4ff", glow=0.35, var=0.1, ao=0.2))
    add(torus(0.62, 0.03, rot=(t + 1.3, 0.2, 0)), mat("#8fc4ff", glow=0.3, var=0.1, ao=0.2))
    ax = Matrix.Rotation(t, 4, "X") @ Matrix.Rotation(0.2, 4, "Y")
    for s in (1, -1):
        c = cone(0.13, 0.0, 0.55, rot=(0, 0, 0))
        c.matrix_world = ax @ Matrix.Translation((0, 0, s * 0.68)) @ (Matrix.Rotation(math.pi, 4, "X") if s < 0 else Matrix())
        add(c, mat("#bfe0ff", glow=0.5, var=0.05, ao=0))


def spectro():      # eth -> Spectral prism: breaks every rock of the same make-up
    p = cyl(0.62, 0.55, rot=(0, 0, math.radians(90)), v=3)
    p.rotation_euler = (math.radians(90), 0, math.radians(30))
    add(p, mat("#d8ecff", glow=0.15, var=0.08, scale=3, ao=0.4))
    bpy.ops.object.shade_flat()
    add(box((0.9, 0.06, 0.06), loc=(-0.75, 0, 0.12), rot=(0, math.radians(-12), 0)), mat("#ffffff", glow=0.6, var=0, ao=0))
    # the fan of colours leaving the far face
    bpy.ops.mesh.primitive_plane_add(size=1)
    f = bpy.context.active_object
    bm = bmesh.new()
    v0 = bm.verts.new((0.3, 0, -0.05))
    vs = [bm.verts.new((0.95, 0, -0.55 + 0.9 * k / 6)) for k in range(7)]
    for k in range(6):
        bm.faces.new((v0, vs[k], vs[k + 1]))
    bm.to_mesh(f.data)
    bm.free()
    sol = f.modifiers.new("s", "SOLIDIFY")
    sol.thickness = 0.05
    add(f, mat("#ffffff", kind="bands", ao=0, glow=0.15))


def flare():        # sol -> Solar flare: fast, burning core
    add(sphere(0.55), mat("#ffc040", glow=0.2, var=0.35, scale=12, ao=0, kind="cracks", c2="#ff5010"))
    rnd = random.Random(3)
    for i in range(14):
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        c = cone(0.07, 0.0, rnd.uniform(0.25, 0.42))
        c.matrix_world = Matrix.Translation(d * 0.6) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        add(c, mat("#ffd070", glow=0.5, var=0.1, ao=0))


def moonlets():     # pup -> Moonlets: five echo cores
    add(uvs(0.36), mat("#b89a78", var=0.4, scale=7, ao=0.5))
    tilt = (math.radians(70), 0.25, 0)
    add(torus(0.78, 0.018, rot=tilt), mat("#e8c06a", glow=0.3, var=0.1, ao=0))
    M = Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y")
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        o = sphere(0.12, sub=3)
        o.location = M @ Vector((math.cos(a) * 0.78, math.sin(a) * 0.78, 0))
        add(o, mat("#e8e2d4", var=0.35, scale=12, ao=0.3, glow=0.15))


def magneto():      # usd -> Magnetosphere: wide ship and floor shields
    add(uvs(0.34), mat("#2f7a9a", var=0.4, scale=5, ao=0.3, kind="cracks", c2="#3f8a50"))
    for k in range(5):
        o = torus(0.62, 0.028, rot=(math.radians(90), 0, k * math.pi / 5), mseg=8)
        o.scale = (1.35, 1.35, 1.0)
        o.location.z = 0
        add(o, mat("#5ae8b0", glow=0.4, var=0.1, ao=0))


def beacon():       # cat -> Backup beacon: the next lost core restores
    add(cyl(0.26, 0.7, v=8), mat("#dcd6ea", var=0.15, scale=4, ao=0.6))
    bpy.ops.object.shade_flat()
    add(cone(0.42, 0.05, 0.16, loc=(0, 0, 0.45)), mat("#bdb4d8", var=0.1, ao=0.5))
    add(cyl(0.02, 0.4, loc=(0, 0, 0.7)), mat("#e8e4f0", ao=0))
    add(sphere(0.07, loc=(0, 0, 0.92), sub=3), mat("#d8a6ff", glow=0.7, ao=0))
    for s in (1, -1):
        add(box((0.62, 0.02, 0.3), loc=(s * 0.6, 0, -0.05)), mat("#3a3a7a", var=0.2, scale=20, ao=0.3, kind="cracks", c2="#8a8ad8"))
    add(sphere(0.09, loc=(0, -0.26, 0.05), sub=3), mat("#d8a6ff", glow=0.65, ao=0))


def slag():         # rug -> Slag: shrinks the ship, drains the fullest ring
    o = sphere(0.68, sub=4)
    displace(o, 0.28, 0.6)
    add(o, mat("#241e22", kind="cracks", c2="#ff5a28", scale=3.2, var=0.3, ao=0.4))


def blackhole():    # gravity body
    add(uvs(0.3), mat("#020203", var=0, ao=0))
    d = torus(0.72, 0.33, rot=(0, 0, 0), seg=96, mseg=24)
    d.scale = (1, 1, 0.07)
    add(d, mat("#a8200a", kind="radial", c2="#fff2c8", edge=0.38, var=0.25, scale=3, ao=0, glow=0.1))
    add(torus(0.34, 0.02, rot=(math.radians(90), 0, 0)), mat("#ffe6b0", glow=0.6, ao=0))


def star(col, spot, glow):
    def f():
        add(uvs(0.85, seg=96), mat(col, glow=glow, var=0.35, scale=11, ao=0, kind="cracks", c2=spot))
    return f


def pulsar():
    add(sphere(0.26), mat("#e6f2ff", glow=0.6, ao=0, var=0.1))
    add(torus(0.45, 0.025, rot=(math.radians(80), 0, 0)), mat("#7ab0ff", glow=0.3, ao=0))
    for s in (1, -1):
        c = cone(0.13, 0.01, 0.9, loc=(0.15 * s, 0, s * 0.62), rot=(0 if s > 0 else math.pi, -0.25 * s, 0))
        c.rotation_euler = (math.pi if s > 0 else 0, -0.25 * s, 0)
        add(c, mat("#8ab8ff", glow=0.4, ao=0, var=0.05))


# resources: rendered as icons only
def r_stone():
    o = sphere(0.6, sub=3)
    o.scale = (1.1, 0.85, 0.8)
    displace(o, 0.22, 0.5)
    add(o, mat("#9a8a74", var=0.45, scale=9, ao=0.7))


def r_metal():
    o = sphere(0.6, sub=3)
    o.scale = (1.1, 0.9, 0.75)
    displace(o, 0.12, 0.6)
    add(o, mat("#7a838e", var=0.4, scale=5, ao=0.6))


def r_ice():
    for k, (lo, sc) in enumerate((((0, 0, 0), 0.55), ((0.38, 0.1, -0.15), 0.32), ((-0.32, -0.1, -0.2), 0.3))):
        o = cyl(sc * 0.5, sc * 1.8, loc=lo, rot=(0.3 * k, 0.4 - 0.5 * k, 0), v=6)
        add(o, mat("#bfe6f8", glow=0.2, var=0.15, scale=3, ao=0.4))
        bpy.ops.object.shade_flat()
        t = cone(sc * 0.5, 0.0, sc * 0.5, v=6)
        t.matrix_world = o.matrix_world @ Matrix.Translation((0, 0, sc * 1.15))
        add(t, mat("#d8f2ff", glow=0.25, var=0.1, ao=0.3))
        bpy.ops.object.shade_flat()


def r_plat():
    o = sphere(0.55, sub=3)
    o.scale = (1.15, 0.9, 0.7)
    displace(o, 0.15, 0.4)
    add(o, mat("#e0d8c4", var=0.25, scale=6, ao=0.7))


def r_oliv():
    rnd = random.Random(5)
    for k in range(6):
        o = cyl(0.13, rnd.uniform(0.5, 0.85), v=6)
        d = Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 1)).normalized()
        o.matrix_world = Matrix.Translation((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2), -0.2)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        add(o, mat("#9ec83a", glow=0.15, var=0.2, scale=4, ao=0.5))
        bpy.ops.object.shade_flat()
    o = sphere(0.45, sub=2)
    o.scale = (1.2, 0.9, 0.4)
    o.location.z = -0.35
    add(o, mat("#4a4038", var=0.3, scale=8, ao=0.6))


def r_diam():
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.6, radius2=0, depth=0.62, location=(0, 0, 0.31))
    add(bpy.context.active_object, mat("#e8f8ff", glow=0.3, var=0.15, scale=3, ao=0.3))
    bpy.ops.object.shade_flat()
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.6, radius2=0, depth=0.62, location=(0, 0, -0.31), rotation=(math.pi, 0, 0))
    add(bpy.context.active_object, mat("#bfe4ff", glow=0.2, var=0.15, scale=3, ao=0.3))
    bpy.ops.object.shade_flat()


def r_dust():
    rnd = random.Random(8)
    for k in range(40):
        r = rnd.uniform(0.03, 0.09)
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.6))).normalized() * rnd.uniform(0, 0.75) ** 0.8
        add(sphere(r, loc=d, sub=2), mat(rnd.choice(["#a888ff", "#ffb060", "#70b0ff", "#ff80c0", "#ffffff"]), glow=0.3, ao=0, var=0.1))


OBJECTS = {
    # pickups (replace coin-*.glb): id -> builder
    "neutron": neutron, "spectro": spectro, "flare": flare, "moonlets": moonlets, "magneto": magneto, "beacon": beacon, "slag": slag,
    # gravity bodies
    "blackhole": blackhole, "star-sun": star("#ffd448", "#e86a10", 0.2), "star-red": star("#ff5a22", "#8a1206", 0.1),
    "star-blue": star("#dce8ff", "#6a8cff", 0.3), "pulsar": pulsar,
}
RESOURCES = {"stone": r_stone, "metal": r_metal, "ice": r_ice, "plat": r_plat, "oliv": r_oliv, "diam": r_diam, "dust": r_dust}


def only(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def join_and_bake(name):
    for o in PARTS:
        only(o)
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    for o in bpy.context.view_layer.objects:
        o.select_set(o in PARTS)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    img = bpy.data.images.new(name + "_col", TEX, TEX, alpha=False)
    for m in o.data.materials:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = img
        for n in m.node_tree.nodes:
            n.select = False
        t.select = True
        m.node_tree.nodes.active = t
    only(o)
    bpy.ops.object.bake(type="EMIT")
    img.pack()
    fm = bpy.data.materials.new(name)
    fm.use_nodes = True
    b = fm.node_tree.nodes["Principled BSDF"]
    t = fm.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = img
    fm.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    o.data.materials.clear()
    o.data.materials.append(fm)
    o.name = name
    return o, t, b


def render_icon(o, path, glowy):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x = s.render.resolution_y = 192
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"   # AgX washes the saturated glows out
    s.render.image_settings.file_format = "WEBP"
    s.render.image_settings.color_mode = "RGBA"
    s.render.image_settings.quality = 85
    m = o.data.materials[0]
    b, t = m.node_tree.nodes["Principled BSDF"], [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
    m.node_tree.links.new(t.outputs[0], b.inputs["Emission Color"])   # as the game does: emissive = map
    b.inputs["Emission Strength"].default_value = 0.55 if glowy else 0.15
    if o.name in ("res-metal", "res-plat"):
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.85, 0.3
    cd = bpy.data.cameras.new("c")
    cd.type = "ORTHO"
    cam = bpy.data.objects.new("c", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    for nm, loc, col, e in (("key", (-3, -4, 4), (1.0, 0.9, 0.8), 260), ("rim", (4, 3, 2), (0.5, 0.75, 1.0), 380)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e, col, 3
        lo = bpy.data.objects.new(nm, ld)
        s.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    d = Vector((0.35, -1.0, 0.5)).normalized()
    cam.location = d * 10
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cam.data.ortho_scale = 2.15 * max(max(abs(v[i]) for v in bb) for i in range(3))
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


GLOWY = {"neutron", "flare", "blackhole", "star-sun", "star-red", "star-blue", "pulsar", "beacon", "dust", "magneto"}
os.makedirs(GLB_OUT, exist_ok=True)
os.makedirs(ICON_OUT, exist_ok=True)
for kind, table in (("obj", OBJECTS), ("res", RESOURCES)):
    for k, fn in table.items():
        if ONLY and k not in ONLY:
            continue
        reset()
        PARTS.clear()
        fn()
        bpy.ops.object.select_all(action="DESELECT")
        for o in PARTS:
            only(o)
            bpy.ops.object.shade_smooth() if not o.data.polygons or len(o.data.polygons) > 40 else None
        name = ("res-" if kind == "res" else "") + k
        o, t, b = join_and_bake(name)
        if kind == "obj":
            only(o)
            bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, k + ".glb"), export_format="GLB", use_selection=True)
        render_icon(o, os.path.join(ICON_OUT, name + ".webp"), k in GLOWY)
        print("OBJ", name, len(o.data.polygons))
