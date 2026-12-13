"""v5r21: the five Workshop upgrade icons as one toon set (the review found the styles mixed and Thrusters reading as a lamp).
Every icon: matte toon materials (no chrome), the direction's own colour plus bone white and ink, one ink outline of the same
weight, the same 3/4 camera and light rig, framed to the same size. Thrusters is a rocket nozzle (a flared bell with a hot
throat and a short flame), not a lamp.

  /tmp/bpyenv/bin/python art-src/ui/build_v5_dir_icons.py -- <out_dir> [ids]      (Cycles CPU)
  python3 art-src/ui/build_v5_dir_icons.py --post <out_dir> [ids]                 (crop, fit and the ink line, PIL)
  ids: up-hull up-engine up-strike up-reactor up-magnet
"""
import sys, os, math
# the ink line is drawn after the render, the same weight on every icon: the silhouette grown by ~3 px in ink, under the art
# (a solidify shell drew over the faces in Cycles), then the result fit to the same margin in 256 px
def post(OUT, ONLY):
    from PIL import Image, ImageFilter
    if 1:
        for name in ("up-hull", "up-engine", "up-strike", "up-reactor", "up-magnet"):
            if ONLY and name not in ONLY: continue
            f = os.path.join(OUT, name + ".webp"); im = Image.open(f).convert("RGBA")
            bb = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
            im = im.crop(bb); k = 232 / max(im.size); im = im.resize((max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k))), Image.LANCZOS)
            c = Image.new("RGBA", (256, 256)); c.alpha_composite(im, ((256 - im.size[0]) // 2, (256 - im.size[1]) // 2))
            al = c.getchannel("A").filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(.7))
            ink = Image.new("RGBA", (256, 256), (7, 11, 24, 255)); ink.putalpha(al)
            ink.alpha_composite(c); ink.save(f, quality=90, method=6)


if "--post" in sys.argv:
    q = sys.argv[sys.argv.index("--post") + 1:]; post(q[0], set(q[1:])); sys.exit()
import bpy, bmesh
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["/tmp/r21/ico"]
OUT = a[0]; ONLY = set(a[1:]); os.makedirs(OUT, exist_ok=True)
INK = "#070b18"; BONE = "#eef0f4"


def T(col, emit=None, es=0.0):
    """a matte toon paint (one roughness, no metal, a light coat for a soft highlight)"""
    return M("t-%s-%s-%s" % (col, emit, es), col, 0.0, 0.55, emit, es, coat=0.25)


def ink_mat():
    if "ink" in MATS: return MATS["ink"]
    m = bpy.data.materials.new("ink"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry")
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*lin(INK), 1); e.inputs[1].default_value = 1
    t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    # the shell's normals are flipped: its faces toward the camera are see-through, the far ones draw the ink line
    nt.links.new(g.outputs["Backfacing"], mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0]); MATS["ink"] = m; return m


def outline_all(w=0.045):
    for o in list(PART):
        if o.type != "MESH" or o.get("noink"): continue
        o.data.materials.append(ink_mat())
        s = o.modifiers.new("ink", "SOLIDIFY"); s.thickness = w; s.offset = 1; s.use_flip_normals = True
        s.material_offset = len(o.data.materials) - 1; s.use_rim = False


def lathe(prof, m, seg=48, loc=(0, 0, 0)):
    """spin a (r, z) profile round Z"""
    me = bpy.data.meshes.new("l"); bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=seg, use_merge=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("l", me); bpy.context.scene.collection.objects.link(o); o.location = loc
    track(o, m, smooth=True); return o


def tilt(deg_x=0, deg_y=0, deg_z=0):
    piv = bpy.data.objects.new("piv", None); bpy.context.scene.collection.objects.link(piv)
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o.parent is None: o.parent = piv
    piv.rotation_euler = (math.radians(deg_x), math.radians(deg_y), math.radians(deg_z))


def up_hull():
    pts = [(0, 1.0), (0.85, 0.7), (0.78, -0.1), (0, -1.0), (-0.78, -0.1), (-0.85, 0.7)]
    o = prism(pts, -0.16, 0.16, T(BONE), bevel=0.07); o.rotation_euler = (math.radians(90), 0, 0)
    o = prism([(x * 0.7, y * 0.7) for x, y in pts], -0.22, 0.22, T("#3d7de8"), bevel=0.05); o.rotation_euler = (math.radians(90), 0, 0)
    o = prism([(x * 0.3 - 0.18, y * 0.3 + 0.28) for x, y in pts], -0.24, 0.24, T("#9cc6ff"), bevel=0.03); o.rotation_euler = (math.radians(90), 0, 0); o["noink"] = 1


def up_engine():
    # a rocket nozzle seen from the side: a bone-white combustion chamber with an orange band and two fuel lines, a narrow
    # throat, a curved bell (de Laval) with a hot ring inside, and a long tapered plume (so it never reads as a lamp shade)
    lathe([(0.0, 1.0), (0.3, 1.0), (0.33, 0.96), (0.33, 0.5), (0.26, 0.42), (0.0, 0.42)], T(BONE))
    lathe([(0.0, 0.66), (0.355, 0.66), (0.355, 0.56), (0.0, 0.56)], T("#ff9a3a"))
    N = 14; out = [(0.12 + 0.54 * (k / N) ** 1.7, 0.38 - 0.96 * k / N) for k in range(N + 1)]
    inn = [(r - 0.045, z) for r, z in reversed(out)]
    lathe([(0.15, 0.44)] + out + inn + [(0.11, 0.44)], T("#3a4256"))      # a trumpet bell: a narrow throat that flares out to a wide lip
    for k in (10,):                                                    # cooling bands round the bell
        r, z = out[k]; o = lathe([(r - 0.01, z + 0.03), (r + 0.03, z + 0.03), (r + 0.03, z - 0.02), (r - 0.01, z - 0.02)], T("#ff9a3a")); o["noink"] = 1
    o = lathe([(0.0, 0.2), (0.12, 0.2), (0.17, 0.08), (0.0, 0.08)], T("#ffe2a0", "#ffb040", 6.0)); o["noink"] = 1      # hot throat
    o = lathe([(0.5, -0.56), (0.42, -0.85), (0.28, -1.2), (0.12, -1.5), (0.0, -1.6)], T("#ffb060", "#ff8a30", 3.5)); o["noink"] = 1   # plume
    for sx in (-1, 1):
        cyl(0.045, 0.5, sx * 0.36, 0, 0.78, T("#ff9a3a"), axis="Z", v=12)
    tilt(14, -58, 0)


def up_strike():
    box(1.7, 0.34, 0.34, 0, 0, -0.55, T("#3a4256"), bevel=0.08)
    box(1.5, 0.1, 0.12, 0, -0.18, -0.52, T("#ffb24a", "#ffa030", 3), bevel=0.03)["noink"] = 1
    pts = [(0.0, 1.25), (-0.28, 0.6), (-0.05, 0.6), (-0.25, 0.2), (0.3, 0.75), (0.07, 0.75), (0.25, 1.25)]
    pts = [(x * 1.45 - 0.05, y * 1.45 - 0.75) for x, y in pts]
    o = prism(pts, -0.1, 0.1, T("#ff7a5a"), bevel=0.03); o.rotation_euler = (math.radians(90), 0, 0)
    o = prism([(x * 0.55 + 0.02, y * 0.55 + 0.2) for x, y in pts], -0.12, 0.12, T("#ffd2b8"), bevel=0.01); o.rotation_euler = (math.radians(90), 0, 0); o["noink"] = 1


def up_reactor():
    o = sph(0.5, (0, 0, 0), T("#fff2b0", "#ffd060", 1.2))
    for rot in ((math.radians(70), 0, 0), (math.radians(70), 0, math.radians(60)), (math.radians(70), 0, math.radians(-60))):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.075, major_segments=64, minor_segments=12, rotation=rot)
        track(bpy.context.active_object, T("#4fd6c8"), smooth=True)


def sph(r, loc, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.active_object; track(o, m, smooth=True); o.data.shade_smooth(); return o


def up_magnet():
    bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.22, major_segments=48, minor_segments=16, location=(0, 0, 0.15), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object; bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.05], context="VERTS"); bm.to_mesh(o.data); bm.free()
    track(o, T("#ffc94a"), smooth=True)
    for x in (-0.6, 0.6):
        cyl(0.22, 0.45, x, 0, -0.08, T("#ffc94a"), axis="Z", v=24)
        cyl(0.225, 0.24, x, 0, -0.42, T(BONE), axis="Z", v=24)
    sph(0.15, (0, 0, -0.75), T("#fff2b0", "#ffd060", 1.5))


ICONS = {"up-hull": up_hull, "up-engine": up_engine, "up-strike": up_strike, "up-reactor": up_reactor, "up-magnet": up_magnet}
for name, fn in ICONS.items():
    if ONLY and name not in ONLY: continue
    reset(); fn()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.2, 0.26, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
    for nm, loc, col, e in (("key", (-4, -5, 6), (1.0, 0.92, 0.82), 1100), ("rim", (5, 4, 3), (0.55, 0.85, 1.0), 900), ("fill", (3, -6, -1), (0.75, 0.8, 1.0), 260)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy, ld.color, ld.size = e, col, 5
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam = camera(50); bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" for c in o.bound_box]
    ctr = (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2
    rad = max((p - ctr).length for p in pts)
    d = Vector((0.3, -1.0, 0.35)).normalized()
    cam.location = ctr + d * rad * 1.0 / math.tan(cam.data.angle / 2)
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256
    sc.render.image_settings.file_format = "WEBP"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.quality = 90
    sc.render.filepath = os.path.join(OUT, name + ".webp")
    bpy.ops.render.render(write_still=True); print("ICON", name)
