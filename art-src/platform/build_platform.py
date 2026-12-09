"""Rift Breaker v4: the breaker platform, modelled in detail and kept modular for the game.

The paddle changes width in play, so the platform ships as parts that the game lays out:
  body       centre deck with cockpit, ram bar, hazard plates and vents   (x -11..11, y -19..0, z 0..8)
  wing-seg   one deck segment, 4 units long in +x, tiled along each wing (root at x 0, front edge y 0)
  wing-tip   the cap at the end of a wing, with a fin and a nav light     (starts at x 0, grows +x)
  pod        engine nacelle with intake, rings and nozzle; nozzle at -y   (axis along y)
Units are the game's (field3d.js: the old body was CW 11 wide, 19 long, 8 high); +y is forward, +z is up.
Materials are plain glTF PBR colours, so detail is geometry: bevels, panel seams, bolts, vents, lights.

  Blender -b -P art-src/platform/build_platform.py -- <glb_out_dir> <art_out_dir>
writes platform.glb (named nodes body / wing-seg / wing-tip / pod), platform-assembled.glb (a 3-segment
preview) and platform-hero.webp, platform-top.webp.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
GLB_OUT, ART_OUT = a[0], a[1]
os.makedirs(GLB_OUT, exist_ok=True)
os.makedirs(ART_OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def lin(h):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(h[i:i + 2], 16)) for i in (1, 3, 5))


MATS = {}


def M(name, col, metal=0.3, rough=0.45, emit=None, es=0.0, alpha=1.0, coat=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1)
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = metal, rough
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = es
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            pass
    MATS[name] = m
    return m


CER = lambda: M("ceramic", "#e6eaee", 0.05, 0.35, coat=0.4)          # white armour
GRA = lambda: M("graphite", "#2a313c", 0.6, 0.4)                       # dark structure
MET = lambda: M("metal", "#8c96a4", 0.85, 0.28)                        # bare metal trims
HAZ = lambda: M("hazard", "#ff8a30", 0.1, 0.45)                        # orange hazard plates
BLK = lambda: M("black", "#14171c", 0.2, 0.6)
AMB = lambda: M("amber", "#ff9a20", 0.0, 0.3, "#ffa030", 2.5)            # striking strip (game colour)
CYA = lambda: M("cyan", "#4fd6c8", 0.0, 0.3, "#4fd6c8", 5)             # nav and deck lights
RED = lambda: M("red", "#ff4060", 0.0, 0.3, "#ff3050", 6)
NOZ = lambda: M("nozzle", "#ff7a2f", 0.0, 0.4, "#ff7a2f", 8)
GLS = lambda: M("glass", "#0b1a22", 0.2, 0.05, "#4fd6c8", 0.25, coat=1.0)

PART = []          # objects of the part being built


def track(o, m, smooth=False, bevel=0.0, seg=2):
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = smooth
    if bevel:
        bv = o.modifiers.new("b", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, seg, "ANGLE"
        bv.harden_normals = False
        if smooth:
            o.data.shade_smooth()
    PART.append(o)
    return o


def box(sx, sy, sz, x, y, z, m, bevel=0.15, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z), rotation=rot)
    o = bpy.context.active_object
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(scale=True)
    return track(o, m, bevel=bevel)


def cyl(r, L, x, y, z, m, axis="Y", v=24, r2=None, bevel=0.0, smooth=True):
    rot = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis]
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=L, location=(x, y, z), rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=L, location=(x, y, z), rotation=rot)
    o = bpy.context.active_object
    track(o, m, smooth, bevel)
    if smooth:
        o.data.shade_smooth_by_angle(angle=math.radians(40)) if hasattr(o.data, "shade_smooth_by_angle") else None
    return o


def prism(pts, z0, z1, m, bevel=0.4, seg=3):
    """Extrude a 2D outline (x, y) from z0 to z1."""
    me = bpy.data.meshes.new("p")
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    if f.normal.z > 0:
        f.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("p", me)
    S.collection.objects.link(o)
    return track(o, m, bevel=bevel, seg=seg)


def bolts(xs, y, z, r=0.22, m=None):
    for x in xs:
        cyl(r, 0.12, x, y, z, m or MET(), axis="Z", v=8, smooth=False)


def finish(name):
    """Apply modifiers, join the part into one object called name, origin at the world origin."""
    for o in PART:
        for x in bpy.context.view_layer.objects:
            x.select_set(x is o)
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for x in bpy.context.view_layer.objects:
        x.select_set(x in PART)
    bpy.context.view_layer.objects.active = PART[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = o.data.name = name
    PART.clear()
    return o


# ---------------------------------------------------------------- body
def body():
    out = [(-11, 0), (11, 0), (11, -9), (7, -15), (0, -19), (-7, -15), (-11, -9)]
    prism(out, 0.6, 4.6, GRA(), bevel=0.9)                                    # lower hull
    inner = [(x * 0.94, y * 0.95 - 0.3) for x, y in out]
    prism(inner, 4.4, 6.2, CER(), bevel=0.7)                                  # white upper armour
    # deck plates with seams: three plates sitting proud of the armour
    for x0, x1 in ((-9.6, -3.4), (-3.0, 3.0), (3.4, 9.6)):
        prism([(x0, -1.6), (x1, -1.6), (x1, -7.6), (x0, -7.6)], 6.1, 6.45, CER(), bevel=0.18, seg=2)
    for x in (-3.2, 3.2):
        box(0.18, 6.4, 0.3, x, -4.6, 6.3, GRA(), bevel=0.04)                  # seam channels
    bolts([-9.2, -3.8, 3.8, 9.2], -2.0, 6.5)
    bolts([-9.2, -3.8, 3.8, 9.2], -7.2, 6.5)
    # cockpit: a raised collar with a smooth glass canopy, set back on the deck
    cyl(4.0, 1.2, 0, -10.6, 6.5, GRA(), axis="Z", v=40, bevel=0.25)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, -10.6, 6.9), segments=48, ring_count=24)
    c = bpy.context.active_object
    c.scale = (3.4, 4.2, 2.1)
    bm = bmesh.new(); bm.from_mesh(c.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
    bm.to_mesh(c.data); bm.free()
    track(c, GLS(), smooth=True)
    c.data.shade_smooth()
    box(0.35, 8.2, 0.25, 0, -10.6, 9.0, MET(), bevel=0.08)                    # canopy frame
    # ram bar across the front: dark beam, amber striking strip, hazard plates
    box(22.6, 1.8, 3.2, 0, 0.5, 3.6, GRA(), bevel=0.5)
    box(21.6, 0.5, 1.1, 0, 1.45, 4.3, AMB(), bevel=0.2)
    for i in range(14):                                                     # hazard chevrons on top of the bar
        x = -10.4 + i * 1.6
        box(0.8, 1.5, 0.12, x, 0.3, 5.22, HAZ() if i % 2 == 0 else BLK(), bevel=0.03, rot=(0, 0, math.radians(35)))
    box(22.0, 0.3, 0.9, 0, 1.38, 2.6, HAZ(), bevel=0.08)
    # side armour plates with vents
    for sx in (-1, 1):
        box(0.8, 7.5, 2.6, sx * 11.2, -4.6, 3.2, CER(), bevel=0.3)
        for k in range(5):
            box(0.3, 0.45, 1.4, sx * 11.65, -1.8 - k * 1.25, 3.2, BLK(), bevel=0.06)
        cyl(0.45, 0.4, sx * 10.6, -13.0, 5.4, CYA(), axis="Z", v=16)           # deck lights
        cyl(0.45, 0.4, sx * 5.6, -16.2, 5.0, RED() if sx < 0 else CYA(), axis="Z", v=16)
    # rear: engine block with three vents and a spine antenna
    prism([(-5, -14.4), (5, -14.4), (3, -18.2), (-3, -18.2)], 4.0, 6.8, GRA(), bevel=0.4)
    for x in (-2.4, 0, 2.4):
        box(1.6, 0.4, 1.4, x, -17.4, 5.6, BLK(), bevel=0.08)
        box(1.3, 0.2, 0.25, x, -17.65, 5.6, NOZ(), bevel=0.04)
    cyl(0.12, 4.5, 4.2, -15.0, 8.6, MET(), axis="Z", v=8)
    cyl(0.25, 0.3, 4.2, -15.0, 10.9, RED(), axis="Z", v=12)
    # belly keel
    prism([(-4, -1), (4, -1), (3, -14), (-3, -14)], -0.6, 0.8, GRA(), bevel=0.4)
    return finish("body")


# ---------------------------------------------------------------- wing segment (4 long, tiles along +x)
SEG = 4.0


def wing_seg():
    # deck slab: white top with a seam at each end, dark underside; front edge at y 0, back at -12.5
    prism([(0.08, 0), (SEG - 0.08, 0), (SEG - 0.08, -12.0), (0.08, -12.0)], 2.0, 3.6, CER(), bevel=0.35)
    prism([(0, -0.6), (SEG, -0.6), (SEG, -11.4), (0, -11.4)], 0.6, 2.2, GRA(), bevel=0.1, seg=1)
    box(SEG, 0.9, 1.1, SEG / 2, 0.15, 2.9, GRA(), bevel=0.2)                   # leading-edge beam
    box(SEG - 0.3, 0.35, 0.5, SEG / 2, 0.7, 3.1, AMB(), bevel=0.1)             # striking strip
    box(SEG - 0.9, 3.4, 0.2, SEG / 2, -6.5, 3.62, MET(), bevel=0.06)           # inset service hatch
    box(SEG - 1.4, 0.18, 0.18, SEG / 2, -5.2, 3.75, GRA(), bevel=0.02)
    bolts([0.6, SEG - 0.6], -2.0, 3.62, r=0.18)
    bolts([0.6, SEG - 0.6], -10.6, 3.62, r=0.18)
    box(1.2, 0.5, 0.6, SEG / 2, -12.0, 2.6, HAZ(), bevel=0.08)                 # rear marker
    return finish("wing-seg")


def wing_tip():
    prism([(0, 0), (2.6, 0), (4.0, -4), (2.2, -10.5), (0, -12.0)], 2.0, 3.6, CER(), bevel=0.4)
    prism([(0, -0.6), (2.2, -0.6), (3.2, -4), (1.8, -10), (0, -11.4)], 0.6, 2.2, GRA(), bevel=0.1, seg=1)
    box(2.6, 0.9, 1.1, 1.3, 0.15, 2.9, GRA(), bevel=0.2)
    box(2.3, 0.35, 0.5, 1.2, 0.7, 3.1, AMB(), bevel=0.1)
    prism([(1.0, -5.0), (2.4, -5.0), (2.0, -10.0), (1.2, -10.4)], 3.4, 6.8, GRA(), bevel=0.25)   # fin
    cyl(0.4, 0.5, 3.6, -3.6, 3.0, CYA(), axis="X", v=14)                       # nav light
    return finish("wing-tip")


# ---------------------------------------------------------------- engine pod (axis along y, nozzle at -y)
def pod():
    """A slim nacelle that sits on the wing near its tip: nose cone forward, rings, fins, glowing nozzle."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 1.0, 0), segments=32, ring_count=16)
    n = bpy.context.active_object
    n.scale = (2.2, 3.4, 2.2)
    bm = bmesh.new(); bm.from_mesh(n.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.01], context="VERTS")
    bm.to_mesh(n.data); bm.free()
    track(n, CER(), smooth=True); n.data.shade_smooth()
    cyl(0.5, 0.6, 0, 4.35, 0, CYA(), axis="Y", v=16)                           # sensor tip
    cyl(2.2, 11.0, 0, -4.5, 0, CER(), axis="Y", v=32)                          # body
    for y in (-1.2, -5.0, -8.6):
        cyl(2.32, 0.55, 0, y, 0, GRA(), axis="Y", v=32)                        # rings
    for x in (-1.6, 1.6):
        box(0.5, 3.0, 0.5, x, -3.0, 1.75, BLK(), bevel=0.08)                   # intake scoops
    for ang in (0, 180):                                                       # side fins
        r = math.radians(ang)
        box(2.2, 4.2, 0.3, math.cos(r) * 2.9, -8.6, 0, GRA(), bevel=0.1)
    cyl(2.3, 2.2, 0, -11.1, 0, MET(), axis="Y", v=32, r2=1.8, bevel=0.1)       # nozzle bell
    cyl(1.6, 0.3, 0, -12.15, 0, NOZ(), axis="Y", v=32)                         # glowing throat
    return finish("pod")


parts = [body(), wing_seg(), wing_tip(), pod()]
for i, o in enumerate(parts):
    o.location = (0, 0, 0)

# export the parts at the origin, one node each
for x in bpy.context.view_layer.objects:
    x.select_set(x in parts)
bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, "platform.glb"), export_format="GLB", use_selection=True)

# assembled preview: body, three segments a side, tips, pods under the wings, slight droop like the game
asm = []


def dup(o, loc, rot=(0, 0, 0), sx=1):
    d = o.copy()
    d.data = o.data
    S.collection.objects.link(d)
    d.location, d.rotation_euler, d.scale = loc, rot, (sx, 1, 1)
    asm.append(d)
    return d


DROOP, CW, N = 0.2, 11, 3
for sgn in (-1, 1):
    piv = bpy.data.objects.new("wing", None)
    S.collection.objects.link(piv)
    piv.location = (sgn * (CW - 1), 0, 2.2)
    piv.rotation_euler = (0, sgn * DROOP * -1, 0)
    for k in range(N):
        d = dup(parts[1], (sgn * k * SEG, 0, 0), sx=sgn)
        d.parent = piv
    t = dup(parts[2], (sgn * N * SEG, 0, 0), sx=sgn)
    t.parent = piv
    p = dup(parts[3], (sgn * (N * SEG - 1.0), -3.0, 5.8))
    p.parent = piv
    asm.append(piv)
asm.append(dup(parts[0], (0, 0, 0)))
for o in parts:
    o.hide_render = True
    o.hide_set(True)
for x in bpy.context.view_layer.objects:
    x.select_set(x in asm)
bpy.ops.export_scene.gltf(filepath=os.path.join(GLB_OUT, "platform-assembled.glb"), export_format="GLB", use_selection=True)

# ---------------------------------------------------------------- renders
S.render.engine = "BLENDER_EEVEE"
S.eevee.taa_render_samples = 64
S.view_settings.view_transform = "Standard"
S.render.film_transparent = True
S.render.image_settings.file_format, S.render.image_settings.color_mode, S.render.image_settings.quality = "WEBP", "RGBA", 90
w = bpy.data.worlds.new("w")
S.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.28, 0.36, 1)
for nm, loc, col, e in (("key", (-30, -40, 50), (1.0, 0.93, 0.85), 14000), ("rim", (40, 30, 20), (0.45, 0.7, 1.0), 12000), ("fill", (30, -40, -10), (0.7, 0.75, 1), 3000)):
    ld = bpy.data.lights.new(nm, "AREA")
    ld.energy, ld.color, ld.size = e, col, 30
    lo = bpy.data.objects.new(nm, ld)
    S.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cd)
S.collection.objects.link(cam)
S.camera = cam


def shot(path, d, lens, dist, ctr=(0, -6, 3), res=(1280, 720)):
    S.render.resolution_x, S.render.resolution_y = res
    cd.lens = lens
    v = Vector(d).normalized()
    cam.location = Vector(ctr) + v * dist
    cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    S.render.filepath = path
    bpy.ops.render.render(write_still=True)


shot(os.path.join(ART_OUT, "platform-hero.webp"), (0.55, 1.0, 0.55), 50, 95)
shot(os.path.join(ART_OUT, "platform-rear.webp"), (-0.5, -1.0, 0.5), 50, 95)
cd.type = "ORTHO"
cd.ortho_scale = 50
shot(os.path.join(ART_OUT, "platform-top.webp"), (0, 0, 1), 50, 80, res=(1024, 512))
print("PLATFORM", [(o.name, len(o.data.polygons)) for o in parts])
