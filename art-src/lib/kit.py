"""Shared Blender modelling kit for the v4 art: PBR colour materials, boxes, cylinders, prisms, joining.
import with: sys.path.insert(0, <repo>/art-src/lib); from kit import *"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

S = bpy.context.scene


def reset():
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    MATS.clear()
    PART.clear()
    return S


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
    bpy.context.scene.collection.objects.link(o)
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




def lights(scale=1.0, bg=(0.25, 0.28, 0.36)):
    s = bpy.context.scene
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*bg, 1)
    for nm, loc, col, e in (("key", (-30, -40, 50), (1.0, 0.93, 0.85), 14000), ("rim", (40, 30, 20), (0.45, 0.7, 1.0), 12000), ("fill", (30, -40, -10), (0.7, 0.75, 1), 3000)):
        ld = bpy.data.lights.new(nm, "AREA")
        ld.energy, ld.color, ld.size = e * scale * scale, col, 30 * scale
        lo = bpy.data.objects.new(nm, ld); s.collection.objects.link(lo)
        lo.location = Vector(loc) * scale
        lo.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def camera(lens=50):
    s = bpy.context.scene
    cd = bpy.data.cameras.new("c"); cd.lens = lens; cd.clip_end = 5000
    cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam
    return cam


def aim(cam, ctr, d, dist):
    v = Vector(d).normalized()
    cam.location = Vector(ctr) + v * dist
    cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()


def eevee(res=(1280, 720), samples=64, transparent=True, fmt="WEBP"):
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = samples
    s.view_settings.view_transform = "Standard"
    s.render.film_transparent = transparent
    s.render.resolution_x, s.render.resolution_y = res
    s.render.image_settings.file_format = fmt
    if fmt == "WEBP":
        s.render.image_settings.color_mode, s.render.image_settings.quality = "RGBA", 90
