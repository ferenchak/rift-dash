"""Rift Breaker: the bridge of the Long Shot, seen from the pilot's seat (the home screen).

Renders the frame and console only, with a clear windshield: the game draws the route and the meteors behind it.

  Blender -b -P art-src/cockpit/build_cockpit.py -- <out_dir> [phone|wide] [preview]

Writes cockpit-phone.webp (1080x2340) and cockpit-wide.webp (2560x1440), RGBA. The window opening, the sill (dash .69 / .73)
and the launch bay's centre (.81 / .89) are the game's CK constants in index.html: keep them when changing this file.
Instrument pictures come from art-src/cockpit/screens (see screens.mjs). Everything is placed in screen fractions.
"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]; PREV = "preview" in a; MAP = "map" in a          # map: write cockpit-<layout>.json (screen quads, key lights) instead of rendering                                # (build_bridge.py imports the parts from here)
LAYOUTS = [s for s in a[1:] if s in ("phone", "wide")] or ["phone", "wide"]
HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = {"phone": (1080, 2340), "wide": (2560, 1440)}
FOVS = {"phone": math.radians(64), "wide": math.radians(48)}
D = 2.3
TEAL, AMBER, ICE, RED = (.18, .92, .80), (1, .50, .13), (.42, .74, 1), (1, .16, .22)
os.makedirs(OUT, exist_ok=True)
MATS = {}


def mat(name, base=(0, 0, 0), metal=0.0, rough=.5, emit=None, es=0.0, coat=0.0, wear=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    if wear:
        tc, n, r = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 9, 8
        r.inputs[3].default_value, r.inputs[4].default_value = rough - .13, rough + .17
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"]); nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
    MATS[name] = m; return m


def screen_mat(pic, es=1.5):
    if pic in MATS: return MATS[pic]
    m = bpy.data.materials.new(pic); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "screens", pic + ".png"), check_existing=True)
    b.inputs["Base Color"].default_value = (.005, .008, .01, 1); b.inputs["Roughness"].default_value = .16
    nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = es
    MATS[pic] = m; return m


def link(me, m, mw, bevel=0.0, seg=3):
    o = bpy.data.objects.new("o", me); bpy.context.collection.objects.link(o); o.data.materials.append(m); o.matrix_world = mw
    if bevel:
        bv = o.modifiers.new("b", "BEVEL"); bv.width, bv.segments, bv.limit_method = bevel, seg, "ANGLE"
        me.shade_smooth()
    return o


def box(mw, w, h, t, m, bevel=.004, corner=0.0):
    """A slab w x h standing t proud of the plane mw (x right, y up the surface, z out of it); corner rounds its outline."""
    bm = bmesh.new()
    if corner:
        pts = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for k in range(7):
                an = math.radians(a0 + 15 * k); pts.append((sx * (w / 2 - corner) + corner * math.cos(an), sy * (h / 2 - corner) + corner * math.sin(an)))
    else:
        pts = [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    lo, hi = [bm.verts.new((*p, 0)) for p in pts], [bm.verts.new((*p, t)) for p in pts]
    bm.faces.new(hi); bm.faces.new(lo[::-1]); n = len(pts)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free()
    return link(me, m, mw, bevel)


def ring(mw, w, h, t, thick, m, corner, bevel=.003):
    """A rounded rectangular frame around a w x h opening."""
    def outline(w_, h_, c_):
        p = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for k in range(7):
                an = math.radians(a0 + 15 * k); p.append((sx * (w_ / 2 - c_) + c_ * math.cos(an), sy * (h_ / 2 - c_) + c_ * math.sin(an)))
        return p
    i_, o_ = outline(w, h, corner), outline(w + 2 * thick, h + 2 * thick, corner + thick); n = len(i_); bm = bmesh.new()
    V = [[bm.verts.new((*p, z)) for p in ps] for ps, z in ((i_, 0), (i_, t), (o_, t), (o_, 0))]
    for r in range(4):
        for k in range(n): bm.faces.new((V[r][k], V[r][(k + 1) % n], V[(r + 1) % 4][(k + 1) % n], V[(r + 1) % 4][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("r"); bm.to_mesh(me); bm.free(); return link(me, m, mw, bevel)


def cyl(mw, r, t, m, r2=None, bevel=.003, seg=40):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=t)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, t / 2)); me = bpy.data.meshes.new("c"); bm.to_mesh(me); bm.free(); return link(me, m, mw, bevel)


def picture(mw, w, h, pic, lift, es=1.5):
    me = bpy.data.meshes.new("p"); me.from_pydata([(-w / 2, -h / 2, lift), (w / 2, -h / 2, lift), (w / 2, h / 2, lift), (-w / 2, h / 2, lift)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    o = link(me, screen_mat(pic, es), mw); o.name = "pic:" + pic; return o


def beam(p0, p1, w, d, m, bevel=.01):
    p0, p1 = Vector(p0), Vector(p1); v = p1 - p0
    mw = Matrix.Translation(p0) @ Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()
    return box(mw, w, d, v.length, m, bevel)


def build(layout):
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()
    W, H = SIZES[layout]; ph = layout == "phone"; asp = W / H; th = math.tan(FOVS[layout] / 2); sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = FOVS[layout]; cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.clip_start = .01
    hw = D * th * asp
    P = lambda x, y, d: Vector(((x - .5) * 2 * th * asp * d, d, (.5 - y) * 2 * th * d))

    class Surf:
        """A slope across the console between two lines given as (screen y, depth)."""
        def __init__(s, top, bot):
            s.a, s.b = P(.5, *top), P(.5, *bot); s.len = (s.b - s.a).length; up = (s.a - s.b).normalized(); n = Vector((1, 0, 0)).cross(up)
            s.R = Matrix((Vector((1, 0, 0)), up, n)).transposed().to_4x4()
        def at(s, x, v):
            p = s.a.lerp(s.b, v); return Matrix.Translation((((x - .5) * 2 * th * asp) * p.y, p.y, p.z)) @ s.R
        def w(s, f, v=.5): return f * 2 * th * asp * s.a.lerp(s.b, v).y

    hull = mat("hull", (.045, .060, .095), .85, .34, wear=True)
    hull2 = mat("hull2", (.085, .105, .155), .85, .30, wear=True)
    deck = mat("deck", (.022, .030, .050), .70, .42, wear=True)
    black = mat("black", (.006, .008, .012), .1, .5)
    trim = mat("trim", (.55, .30, .10), 1, .28)
    steel = mat("steel", (.42, .47, .54), 1, .24)
    g_teal, g_amb, g_ice, g_red = mat("gt", emit=TEAL, es=1.5), mat("ga", emit=AMBER, es=2.2), mat("gi", emit=ICE, es=1.4), mat("gr", emit=RED, es=1.6)
    soft = mat("soft", emit=TEAL, es=1.1); rimg = mat("rimg", emit=(.30, .74, 1), es=1.15)

    if ph: bank, desk, front = Surf((.700, 2.16), (.768, 2.06)), Surf((.770, 2.05), (.888, 1.60)), Surf((.893, 1.58), (1.03, 1.46))
    else: bank, desk, front = Surf((.748, 2.16), (.822, 2.07)), Surf((.826, 2.05), (.962, 1.72)), Surf((.966, 1.70), (1.06, 1.62))
    # ------------------------------------------------ body under everything, and the sill in front of the glass
    for s, t in ((bank, -.05), (desk, -.05), (front, -.05)): box(s.at(.5, .5) @ Matrix.Translation((0, 0, t)), hw * 4, s.len * 1.25, .03, black, 0)
    zt = P(.5, .69 if ph else .73, D).z
    box(Matrix.Translation((0, D + .02, zt - .075)) @ Matrix.Rotation(math.pi / 2, 4, "X"), hw * 4.4, .11, .05, hull2, .012)
    beam((-hw * 2.2, D - .045, zt - .028), (hw * 2.2, D - .045, zt - .028), .010, .010, mat("sill", emit=AMBER, es=1.6), .002)

    # ------------------------------------------------ instrument bank: separate modules with gaps between them
    def module(s, x, v, w, h, kind, pic, es=1.5):
        mw = s.at(x, v); box(mw, w + .030, h + .030, .012, hull2, .005, .016)
        if kind == "screen":
            ring(mw @ Matrix.Translation((0, 0, .012)), w, h, .012, .007, black, .012, .002); picture(mw, w, h, pic, .0135, es)
            ring(mw @ Matrix.Translation((0, 0, .012)), w + .014, h + .014, .004, .0022, soft, .016, .0005)
        else:
            r = h / 2; ring(mw @ Matrix.Translation((0, 0, .012)), 2 * r * .99, 2 * r * .99, .016, .009, steel, r * .985, .003); picture(mw, 2 * r, 2 * r, pic, .0135, es)
    bh = bank.len * (.80 if ph else .80)
    px_ = lambda w_: w_ / bank.w(1)                                  # a world width as a screen fraction
    if ph:
        sw, ww, dw = bh * 1.5, bh * 2.1, bh
        items = [("screen", "radar", sw), ("dial", "dialB", dw), ("screen", "wave", ww), ("dial", "dialA", dw), ("screen", "route", sw)]
    else:
        ww, dw = bh * 4.0, bh
        items = [("dial", "dialB", dw), ("dial", "horizon", dw), ("screen", "wave", ww), ("dial", "dialA", dw), ("dial", "dialB", dw)]
    gap = .046; tot = sum(i[2] for i in items) + gap * (len(items) - 1)
    fit = min(1, bank.w(.985) / tot) if ph else 1; x = -tot * fit / 2
    for kind, pic, w in items:
        w *= fit; hh = bh * fit; module(bank, .5 + px_(x + w / 2), .5, w if kind == "screen" else hh, hh, kind, pic); x += w + gap * fit
    if not ph:
        for s in (-1, 1):                                            # vents and key rows outside the dials, up to the wings
            for k in range(9): box(bank.at(.5 + s * (.222 + k * .0052), .5), .010, bh, .012, black if k % 2 else hull2, .002)

    # ------------------------------------------------ the desk: plated, with the launch bay recessed in the middle
    by = .81 if ph else .89
    dy = lambda y: next(v / 200 for v in range(-20, 221) if (lambda p: .5 - p.z / (2 * th * p.y))(desk.a.lerp(desk.b, v / 200)) >= y)
    vb = dy(by); bw, bl = (desk.w(.64, vb), desk.len * .70) if ph else (desk.w(.25, vb), desk.len * .74)
    mw = desk.at(.5, vb)
    box(mw @ Matrix.Translation((0, 0, -.018)), bw + .05, bl + .05, .006, black, 0)
    box(mw @ Matrix.Translation((0, 0, -.013)), bw, bl, .004, deck, .002, .03)
    ring(mw @ Matrix.Translation((0, 0, -.010)), bw, bl, .022, .020, hull2, .032, .005)
    ring(mw @ Matrix.Translation((0, 0, -.008)), bw - .012, bl - .012, .004, .0045, g_amb, .028, .001)
    for s in (-1, 1):                                                # runway lights towards the window, faint under the button
        for k in range(5):
            box(mw @ Matrix.Translation((s * bw * .40, bl * (-.36 + .18 * k), -.009)), .030, .008, .002, mat("run%d" % k, emit=AMBER, es=.35 + k * .35), .001, .003)
    side = (desk.w(1.25, .5) - bw) / 2
    for s in (-1, 1):                                                # plates either side of the bay
        cx = bw / 2 + .034
        for k, (wf, m) in enumerate(((.30, hull), (.34, hull2), (.36, hull))):
            w = side * wf - .006; c = cx + w / 2
            for r, (vc, hf) in enumerate(((.24, .46), (.75, .50))):
                box(Matrix.Translation(desk.at(.5, vc).translation + Vector((s * c, 0, 0))) @ desk.R, w, desk.len * hf - .008, .010, m if r else hull2, .004, .008)
            cx += w + .006
    # ------------------------------------------------ front rail: levers and lit keys on the phone, a key strip on wide
    box(front.at(.5, .04) @ Matrix.Translation((0, 0, -.004)), hw * 3, .030, .026, hull2, .010)
    rnd = random.Random(5)
    def keys(s, x0, x1, v, n, size):
        for i in range(n):
            x_ = x0 + (x1 - x0) * (i + .5) / n; q = rnd.random(); m_ = s.at(x_, v)
            box(m_, size * 1.25, size * 1.25, .006, black, .002, size * .2); box(m_, size, size, .014, hull2, .003, size * .2)
            k_ = box(m_ @ Matrix.Translation((0, size * .18, .014)), size * .5, size * .16, .0012, g_teal if q < .5 else g_amb if q < .78 else g_ice if q < .94 else g_red, 0, size * .07)
            k_.name = "key:" + ("t" if q < .5 else "a" if q < .78 else "i" if q < .94 else "r")
    if ph:
        h2 = front.len * .60
        for x_, pic in ((.155, "ark"), (.845, "vault")): module(front, x_, .48, h2 * 1.5, h2, "screen", pic, 1.35)
        keys(front, .325, .675, .27, 6, .042); keys(front, .325, .675, .52, 6, .042)
        for i in range(5):                                           # a bank of faders under the keys
            m_ = front.at(.36 + .07 * i, .80); box(m_, .006, .060, .003, black, 0); box(m_ @ Matrix.Translation((0, -.018 + .012 * ((i * 3) % 4), 0)), .022, .012, .014, steel, .003)
    else:
        keys(front, .30, .70, .40, 22, .034)
        for s in (-1, 1):                                            # angled side consoles, each with one large screen
            c = P(.5 + s * .372, .872, 1.86)
            R = Matrix.Rotation(-s * math.radians(17), 4, "Z") @ Matrix.Rotation(math.radians(33), 4, "X")
            mw = Matrix.Translation(c) @ R; h_, w_ = .225, .36
            box(mw @ Matrix.Translation((0, -.01, -.05)), w_ + .11, h_ + .10, .05, hull, .012, .03); box(mw, w_ + .055, h_ + .05, .010, hull2, .005, .022)
            ring(mw @ Matrix.Translation((0, 0, .010)), w_, h_, .014, .008, black, .014, .002); picture(mw, w_, h_, "radar" if s < 0 else "route", .0125)
            ring(mw @ Matrix.Translation((0, 0, .010)), w_ + .016, h_ + .016, .005, .0025, soft, .018, .0005)
            c = P(.5 + s * .508, .862, 1.74); R = Matrix.Rotation(-s * math.radians(38), 4, "Z") @ Matrix.Rotation(math.radians(38), 4, "X")
            mw = Matrix.Translation(c) @ R; h_, w_ = .20, .30
            box(mw @ Matrix.Translation((0, -.01, -.05)), w_ + .10, h_ + .10, .05, hull, .012, .03); box(mw, w_ + .05, h_ + .045, .010, hull2, .005, .022)
            ring(mw @ Matrix.Translation((0, 0, .010)), w_, h_, .014, .008, black, .014, .002); picture(mw, w_, h_, "ark" if s < 0 else "vault", .0125)
            for i in range(3):                                       # throttle levers beside the bay
                b_ = desk.at(.5 + s * (.172 + .022 * i), .52); box(b_, .012, .20, .004, black, 0)
                tip = b_.translation + Vector((0, .02 + .03 * i, .085)); beam(b_.translation, tip, .010, .010, steel, .002)
                cyl(Matrix.Translation(tip - Vector((.019, 0, 0))) @ Matrix.Rotation(math.pi / 2, 4, "Y"), .014, .038, trim if i == 1 else black, bevel=.004)

    # ------------------------------------------------ canopy: the same opening as before, in plated beams with a lit gasket
    top = D * th * (.86 if ph else .80); px = hw * (1.04 if ph else .86)
    for s in (-1, 1):
        A, B = Vector((s * px, D + .2, zt + .02)), Vector((s * px * (.94 if ph else .8), D + .2, top)); w = .16 if ph else .26
        ex = (A - B) * .06; beam(A + ex, B - ex * 1.6, w, .16, hull, .02)
        if ph: box(Matrix.Translation((s * (hw * 1.30), D + .22, (zt + top) / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X"), hw * .52, (top - zt) * 1.4, .02, black, 0)
        beam(A, B, w, .22, hull, .02)
        n = 7 if ph else 5
        for i in range(n):                                           # plates with gaps, a status light in every second one
            p, q = A.lerp(B, (i + .06) / n), A.lerp(B, (i + .94) / n); off = Vector((s * w * .10, -.115, 0)); beam(p + off, q + off, w * .62, .02, hull2 if i % 2 else hull, .006)
            mid = (p + q) / 2 + Vector((s * w * .10, -.130, 0)); beam(mid - Vector((0, 0, .035)), mid + Vector((0, 0, .035)), .006, .006, g_teal if i % 2 else g_amb, .001)
        beam((A.x - s * w * .62, D + .10, zt + .05), (B.x - s * w * .58, D + .10, top - .02), .011, .011, rimg, .003)
        if not ph:
            for k, (y0, y1) in enumerate(((1.75, D + .16), (1.2, 1.73))):   # cabin walls, plated, with one long light
                me = bpy.data.meshes.new("w"); X0, X1 = s * px * 1.06, s * hw * 1.15
                f = lambda y: X0 + (X1 - X0) * (D + .16 - y) / (D + .16 - 1.2)
                me.from_pydata([(f(y0), y0, zt - .1), (f(y1), y1, zt - .1), (f(y1), y1, top + .3), (f(y0), y0, top + .3)], [], [(0, 1, 2, 3)]); link(me, hull, Matrix()).modifiers.new("s", "SOLIDIFY").thickness = .02
            beam((s * px * 1.06, D + .15, zt - .1), (s * px * 1.06, D + .15, top + .3), .05, .05, hull2, .01)
            beam((s * px * 1.04, D + .1, zt + .30), (s * hw * 1.10, 1.3, zt + .30), .010, .010, soft, .002)
    n = 14; f = lambda t: Vector((-px * .9 + 2 * px * .9 * t, D + .2, top + .05 * math.sin(math.pi * t)))
    for i in range(n): beam(f(i / n), f((i + 1) / n), .18, .2 if ph else .24, hull, 0)
    beam((-px * .74, D + .08, top - .095), (px * .74, D + .08, top - .095), .010, .010, rimg, .003)
    box(Matrix.Translation((0, D + .23, top + .22)) @ Matrix.Rotation(math.pi / 2, 4, "X"), hw * 4, .30, .02, hull, 0)
    n = 7 if ph else 13; span = hw * 2.3                              # overhead panel: plates, vents and small lights
    for i in range(n):
        c = -span / 2 + span * (i + .5) / n; m_ = Matrix.Translation((c, D + .02, top + .16)) @ Matrix.Rotation(math.radians(66), 4, "X")
        box(m_, span / n - .014, .30, .02, hull2 if i % 2 else hull, .008, .012)
        if i % 2:
            for k in range(5): box(m_ @ Matrix.Translation((0, -.09 + .032 * k, .020)), span / n * .6, .012, .003, black, 0)
        else:
            for k in range(3): box(m_ @ Matrix.Translation((-.030 + .030 * k, -.105, .020)), .014, .014, .004, (g_teal, g_amb, g_ice)[(k + i) % 3], .001, .004)
    box(Matrix.Translation((0, D + .1, top + .50)) @ Matrix.Rotation(math.radians(60), 4, "X"), hw * 4, .5, .03, black, 0)

    # ------------------------------------------------ light: cold from outside, a warm pool over the console, the screens do the rest
    def area(loc, to, size, e, col, sy=None):
        l = bpy.data.lights.new("l", "AREA"); l.size, l.energy, l.color = size, e, col
        if sy: l.shape, l.size_y = "RECTANGLE", sy
        o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area((0, D + 2.2, 1.3), (0, 1.8, zt - .1), 3.2, 120, (.70, .84, 1))
    area((-hw * 1.6, D + 1.2, .5), (0, 1.6, zt), 1.4, 70, (.45, .65, 1)); area((hw * 1.6, D + 1.2, .5), (0, 1.6, zt), 1.4, 45, (.75, .6, 1))
    area((0, 1.2, zt + .75), (0, 1.9, zt - .1), .8, 7, (1, .72, .45)); area((0, .1, .2), (0, 2.3, .1), 1.4, 9, (.55, .72, 1))
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.05, .08, .14, 1); sc.world.node_tree.nodes["Background"].inputs[1].default_value = .35

    r = sc.render; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", True) for d in pr.devices]; sc.cycles.device = "GPU"
    except Exception as e: print("cpu", e)
    r.resolution_x, r.resolution_y = (W // 2, H // 2) if PREV else (W, H); r.film_transparent = True
    sc.cycles.samples = 48 if PREV else 256; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.sample_clamp_indirect = 4
    sc.view_settings.view_transform = "Standard"
    sc.use_nodes = False
    if MAP:                                                          # no render: where every instrument picture and key light lands
        from bpy_extras.object_utils import world_to_camera_view as w2c
        bpy.context.view_layer.update(); out = {"w": W, "h": H, "screens": [], "keys": []}
        for o in sc.objects:
            if o.type != "MESH" or ":" not in o.name: continue
            kind, what = o.name.split(":")[0], o.name.split(":")[1].split(".")[0]
            if kind == "pic":                                        # the picture quad's corners: bottom-left, bottom-right, top-right, top-left
                q = [w2c(sc, cam, o.matrix_world @ v.co) for v in o.data.vertices]
                out["screens"].append({"pic": what, "quad": [[round(c.x, 5), round(1 - c.y, 5)] for c in q]})
            else:
                c = w2c(sc, cam, o.matrix_world @ (sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)))
                out["keys"].append([round(c.x, 5), round(1 - c.y, 5), what])
        out["keys"].sort(key=lambda k: (round(k[1], 2), k[0]))
        import json; json.dump(out, open(os.path.join(OUT, "cockpit-" + layout + ".json"), "w"), separators=(",", ":")); print("MAP", layout, len(out["screens"]), len(out["keys"]), flush=True); return
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"; r.filepath = os.path.join(OUT, "cockpit-" + layout + ".png")
    bpy.ops.render.render(write_still=True); print("COCKPIT", layout, flush=True)


if __name__ == "__main__":
    for l in LAYOUTS: build(l)
