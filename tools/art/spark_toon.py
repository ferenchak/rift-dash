# v5r35: Spark, toon, built in Blender from primitives (no Meshy model has Spark's current look: the round white helmet, the
# dark visor and the warm orange happy eyes of art-src/gemini/spark.png). Flat cel tones on a Toon BSDF and an ink outline
# from tools/art/toon_kit.py, so the portrait sits with the toon probe and the painted cast.
#   /tmp/bpyenv/bin/python tools/art/spark_toon.py <public dir>
# -> art/spark.webp (768 RGBA, head and shoulders: the story portrait, the choice card and the home avatar)
#    art/full/spark.webp (480x640 RGBA, full body)
import bpy, bmesh, sys, os, math, tempfile
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); import toon_kit
PUB = sys.argv[-1]


def lin(h):
    return toon_kit._lin(h) + (1.0,)


def mat(name, hexc, em=None, es=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    P = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    P.inputs['Base Color'].default_value = lin(hexc); P.inputs['Metallic'].default_value = metal
    if em:
        P.inputs['Emission Color'].default_value = lin(em); P.inputs['Emission Strength'].default_value = es
    return m


def smooth(o, lvl=2):
    for p in o.data.polygons:
        p.use_smooth = True
    if lvl:
        s = o.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = lvl


def put(o, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    o.location = loc; o.rotation_euler = rot; o.scale = sc
    o.data.materials.clear(); o.data.materials.append(m)
    return o


def sphere(m, r=1, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32); o = bpy.context.object; smooth(o, 1); return put(o, m, **k)


def cyl(m, r, d, v=48, **k):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=v); o = bpy.context.object
    b = o.modifiers.new('bev', 'BEVEL'); b.width = min(r, d) * 0.18; b.segments = 3
    for p in o.data.polygons:
        p.use_smooth = True
    return put(o, m, **k)


def rbox(m, size, bev, **k):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new('bev', 'BEVEL'); b.width = bev; b.segments = 6; b.limit_method = 'NONE'
    for p in o.data.polygons:
        p.use_smooth = True
    k.setdefault('sc', (1, 1, 1)); return put(o, m, **k)


def torus(m, R, r, keep=None, **k):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=10); o = bpy.context.object
    if keep:   # keep only the part of the ring where keep(v) is true (an arc, a seam line on the visible side)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS'); bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = True
    return put(o, m, **k)


def half_disc(m, r, **k):
    """A filled half disc (the flat edge down): one happy closed eye."""
    bm = bmesh.new(); n = 28
    vs = [bm.verts.new((r * math.cos(math.pi * i / n), 0, r * 0.82 * math.sin(math.pi * i / n))) for i in range(n + 1)]
    bm.faces.new(vs); me = bpy.data.meshes.new('eye'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('eye', me); bpy.context.scene.collection.objects.link(o)
    s = o.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.02
    return put(o, m, **k)


def glow(o):
    """Glowing parts carry no ink line (they read as light, as in the painted portrait)."""
    c = bpy.data.collections.get('glow') or bpy.data.collections.new('glow')
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    for u in list(o.users_collection):
        u.objects.unlink(o)
    c.objects.link(o); return o


def build(full):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    W = mat('shell', '#eeeae4'); G = mat('joint', '#6d727c', metal=0.6); D = mat('dark', '#3a3f4a')
    V = mat('visor', '#161a24'); E = mat('glow', '#ff8a30', em='#ff7418', es=1.25)
    # head: a round helmet, slightly taller than wide
    sphere(W, 1, sc=(1.0, 0.96, 1.04))
    # the visor: a dark rounded window wrapping round the front of the helmet (a superellipse on the sphere)
    bm = bmesh.new(); NR, NP = 18, 128
    def on_sphere(X, Y):
        th, z = X * math.radians(64), -0.04 + Y * 0.31
        q = math.sqrt(max(0.0, 1 - z * z)); return (math.sin(th) * q, -math.cos(th) * q, z)
    c0 = bm.verts.new(on_sphere(0, 0)); rings = []
    for i in range(1, NR + 1):
        rho = i / NR; ring = []
        for j in range(NP):
            f = 2 * math.pi * j / NP; cf, sf = math.cos(f), math.sin(f)
            ring.append(bm.verts.new(on_sphere(rho * math.copysign(abs(cf) ** 0.5, cf), rho * math.copysign(abs(sf) ** 0.5, sf))))
        rings.append(ring)
    for j in range(NP):
        bm.faces.new((c0, rings[0][(j + 1) % NP], rings[0][j]))
    for i in range(NR - 1):
        for j in range(NP):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % NP], rings[i + 1][(j + 1) % NP], rings[i + 1][j]))
    me = bpy.data.meshes.new('visor'); bm.normal_update(); bm.to_mesh(me); bm.free()
    v = bpy.data.objects.new('visor', me); bpy.context.scene.collection.objects.link(v)
    s_ = v.modifiers.new('sol', 'SOLIDIFY'); s_.thickness = 0.035; s_.offset = 1
    smooth(v, 0); put(v, V, sc=(1.012, 0.972, 1.052))
    # happy eyes (filled half discs) and brows (arcs), glowing warm orange on the visor, drawn without ink
    for sx in (-1, 1):
        a = math.asin(0.37)
        glow(half_disc(E, 0.19, loc=(sx * 0.37, -0.975, -0.13), rot=(0, 0, sx * a)))
        glow(torus(E, 0.2, 0.04, keep=lambda c: c.y > 0.1, loc=(sx * 0.37, -0.97, 0.05), rot=(math.radians(90), 0, sx * a), sc=(1, 0.42, 1)))
    # ear pods
    for sx in (-1, 1):
        sphere(G, 0.33, loc=(sx * 0.93, 0.03, -0.02), sc=(0.55, 1, 1))
        sphere(W, 0.25, loc=(sx * 1.06, 0.03, -0.02), sc=(0.4, 1, 1))
    # neck, chest, shoulders and the hexagon light on the chest
    cyl(D, 0.3, 0.42, loc=(0, 0.02, -1.13))
    cyl(G, 0.4, 0.1, loc=(0, 0.02, -1.3))
    rbox(W, (1.55, 0.95, 1.55), 0.24, loc=(0, 0.05, -2.08))
    glow(cyl(E, 0.17, 0.06, v=6, loc=(0, -0.48, -1.95), rot=(math.radians(90), 0, math.radians(30))))
    cyl(G, 0.2, 0.03, v=6, loc=(0, -0.465, -1.95), rot=(math.radians(90), 0, math.radians(30)), sc=(1.3, 1.3, 1))
    for sx in (-1, 1):
        sphere(W, 0.36, loc=(sx * 0.98, 0.05, -1.55), sc=(1, 0.95, 0.9))
        cyl(D, 0.2, 0.3, loc=(sx * 0.98, 0.05, -1.95))
        cyl(W, 0.24, 0.62, loc=(sx * 0.99, 0.05, -2.35))
    if full:
        rbox(D, (1.1, 0.7, 0.3), 0.1, loc=(0, 0.05, -2.95))
        rbox(W, (1.2, 0.8, 0.45), 0.18, loc=(0, 0.05, -3.25))
        for sx in (-1, 1):
            sphere(D, 0.17, loc=(sx * 0.99, 0.05, -2.75))
            cyl(W, 0.2, 0.62, loc=(sx * 1.0, 0.05, -3.15))
            sphere(G, 0.2, loc=(sx * 1.0, 0.0, -3.6))
            cyl(D, 0.2, 0.3, loc=(sx * 0.34, 0.05, -3.6))
            cyl(W, 0.28, 0.85, loc=(sx * 0.34, 0.05, -4.15))
            sphere(D, 0.2, loc=(sx * 0.34, 0.05, -4.6))
            cyl(W, 0.25, 0.7, loc=(sx * 0.34, 0.05, -5.0))
            rbox(W, (0.5, 0.75, 0.32), 0.12, loc=(sx * 0.36, -0.08, -5.45))


def lift(dz=0.22):
    # a shorter neck: everything under the head moves up (the helmet bottom is at z -1.04)
    for o in bpy.context.scene.objects:
        if o.location.z < -0.9:
            o.location.z += dz


def shoot(path, full, size):
    sc = bpy.context.scene
    camd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', camd); sc.collection.objects.link(cam); sc.camera = cam
    yaw = math.radians(8)
    if full:
        camd.type = 'ORTHO'; camd.ortho_scale = 8.2; tgt = Vector((0, 0, -2.1)); dist = 30
    else:
        camd.lens = 85; tgt = Vector((0, 0, -0.3)); dist = 7.7
    d = Vector((math.sin(yaw), -math.cos(yaw), 0.06)).normalized()
    cam.location = tgt + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    camd.clip_start, camd.clip_end = 0.5, 100
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SAMP', 48)); sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.film_transparent = True
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    toon_kit.toonify(px=float(os.environ.get('INK', 2.2)) * size[0] / 1024, key_from=(0.9, -1.4, 1.2), rim_from=(-1.3, 0.8, 0.3), crease=118)
    ls = bpy.context.view_layer.freestyle_settings.linesets[0]
    if bpy.data.collections.get('glow'):
        ls.select_by_collection = True; ls.collection = bpy.data.collections['glow']; ls.collection_negation = 'EXCLUSIVE'
    im = sc.render.image_settings; im.file_format = 'PNG'; im.color_mode = 'RGBA'
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


tmp = tempfile.mkdtemp()
build(False); lift(); shoot(os.path.join(tmp, 'p.png'), False, (1536, 1536))
build(True); lift(); shoot(os.path.join(tmp, 'f.png'), True, (960, 1280))
print('SPARK', tmp)
