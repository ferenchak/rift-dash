"""Rift Breaker: the Ark in full detail, for the real-time launch and return scenes (public/cine3d.js).

  Blender -b -P art-src/ark/build_ark2.py -- <out_dir> [render_prefix]

Writes <out_dir>/ark-m-raw.glb (metres, nose at +y, for ark.glb) and <out_dir>/ark-raw.glb (nose at -x, long axis x, about 0.96 long: the frame cine3d.js expects). Pack it with
  npx @gltf-transform/cli optimize ark-raw.glb ark-meshy.glb --simplify false --compress meshopt --texture-compress webp
Same layout as before: bow with the hangar, cargo, seed vault, habitat ring, radiators, reactor and engines.
Two materials carry everything: "hull" (one tiling plate sheet, tinted per part by COLOR_0) and "lit" (one emissive sheet:
window rows, light strips, glows). Work is in metres, 191.6 long, centred on the origin.
cine3d.js fixes these spots: hangar mouth at (-66.4, +-10.8, -5.8); main nozzles at the tail, (y, z) = (3.2, 6.4) and (-3.2, -6.4).
"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]; PRE = a[1] if len(a) > 1 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(11)
HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ the sheets (numpy)
N = 1024
TILE = 30.0            # metres one hull tile covers


def plates(seed=3):
    """Rectangles that tile the sheet, split at random: (x0, y0, x1, y1)."""
    r = np.random.default_rng(seed); out, todo = [], [(0, 0, N, N, 0)]
    while todo:
        x0, y0, x1, y1, d = todo.pop(); w, h = x1 - x0, y1 - y0
        if d < 2 or (max(w, h) > 120 and r.random() < .86 and d < 8):
            k = r.choice([.35, .5, .62])
            if w * r.uniform(.8, 1.25) > h: c = x0 + int(w * k) // 8 * 8; todo += [(x0, y0, c, y1, d + 1), (c, y0, x1, y1, d + 1)]
            else: c = y0 + int(h * k) // 8 * 8; todo += [(x0, y0, x1, c, d + 1), (x0, c, x1, y1, d + 1)]
        else: out.append((x0, y0, x1, y1))
    return out


def hull_sheets():
    r = np.random.default_rng(5); H_ = np.zeros((N, N)); C = np.ones((N, N)) * .86; Ro = np.ones((N, N)) * .46
    for x0, y0, x1, y1 in plates():
        w, h = x1 - x0, y1 - y0; t = r.choice([.84, .90, .94, .97, 1.0]); s = (slice(y0, y1), slice(x0, x1)); C[s] = t; Ro[s] = r.uniform(.34, .6); H_[s] = r.choice([0, 0, .35])
        k = r.random()
        if k < .16 and min(w, h) > 60:                                  # a louvred vent
            for v in range(y0 + 16, y1 - 16, 12): H_[v:v + 6, x0 + 16:x1 - 16] -= 1.3; C[v:v + 6, x0 + 16:x1 - 16] *= .34
        elif k < .34 and min(w, h) > 60:                                # an access hatch
            q = (slice(y0 + 18, y1 - 18), slice(x0 + 18, x1 - 18)); H_[q] += .8; C[q] *= 1.05
            H_[y0 + 18:y0 + 21, x0 + 18:x1 - 18] -= 1.6; H_[y1 - 21:y1 - 18, x0 + 18:x1 - 18] -= 1.6
        elif k < .42: C[y0 + 8:y0 + 14, x0 + 8:x1 - 8] *= .55            # a painted line
        for cx in (x0 + 9, x1 - 9):                                      # rivets at the corners
            for cy in (y0 + 9, y1 - 9): yy, xx = np.ogrid[cy - 4:cy + 4, cx - 4:cx + 4]; m = ((yy - cy + .5) ** 2 + (xx - cx + .5) ** 2) < 7; H_[cy - 4:cy + 4, cx - 4:cx + 4][m] += .9; C[cy - 4:cy + 4, cx - 4:cx + 4][m] *= .72
        for d, f in ((0, .30), (1, .42), (2, .74)):                      # seams, and dirt gathering next to them
            for q in ((slice(y0 + d, y0 + d + 1), slice(x0, x1)), (slice(y1 - d - 1, y1 - d), slice(x0, x1)), (slice(y0, y1), slice(x0 + d, x0 + d + 1)), (slice(y0, y1), slice(x1 - d - 1, x1 - d))): C[q] *= f ** .45; H_[q] = -2.2 + d * .9
    n = np.zeros((N, N))                                                 # tileable grime
    for o in (4, 8, 16, 32, 64):
        g = r.random((o, o)); yy, xx = np.meshgrid(np.arange(N) * o / N, np.arange(N) * o / N, indexing="ij"); y0, x0 = yy.astype(int), xx.astype(int); fy, fx = yy - y0, xx - x0; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        n += (g[y0 % o, x0 % o] * (1 - fy) * (1 - fx) + g[(y0 + 1) % o, x0 % o] * fy * (1 - fx) + g[y0 % o, (x0 + 1) % o] * (1 - fy) * fx + g[(y0 + 1) % o, (x0 + 1) % o] * fy * fx) / (o ** .5)
    n = (n - n.mean()) / n.std(); C *= np.clip(1 - .05 * np.clip(n, 0, 3), .8, 1); Ro += .05 * n
    gy, gx = (np.roll(H_, -1, 0) - np.roll(H_, 1, 0)) * .42, (np.roll(H_, -1, 1) - np.roll(H_, 1, 1)) * .42
    L = np.sqrt(gx * gx + gy * gy + 1); nm = np.stack([-gx / L, -gy / L, 1 / L], -1) * .5 + .5
    return np.repeat(C[..., None], 3, 2), nm, np.stack([np.ones_like(C), np.clip(Ro, .2, .9), np.full_like(C, .35)], -1)


def lit_sheet():
    """512 x 512, rows of 64 px: 0 warm windows, 1 cool windows, 2 teal strip, 3 amber strip, 4 vault glow, 5 nozzle glow, 6 red, 7 white."""
    r = np.random.default_rng(8); im = np.zeros((512, 512, 3)); 
    for row, cols in ((0, ((1, .66, .25), (1, .54, .15), (1, .78, .42))), (1, ((.62, .88, 1), (.5, .8, 1), (.9, .97, 1)))):
        y = row * 64; im[y:y + 64] = (.012, .016, .024)
        for i in range(16):
            x = i * 32; v = r.random()
            c = np.array(cols[int(r.integers(3))]) * (r.uniform(.75, 1) if v < .74 else .10); im[y + 14:y + 50, x + 5:x + 27] = c; im[y + 14:y + 22, x + 5:x + 27] *= .72
    for row, c in ((2, (.10, .95, .80)), (3, (1, .45, .08)), (4, (.12, .95, .62)), (5, (1, .50, .16)), (6, (1, .10, .14)), (7, (1, 1, 1))): im[row * 64:row * 64 + 64] = c
    for i in range(512): im[256:320, i] *= .62 + .38 * abs(math.sin(i / 512 * math.pi * 8))
    return im


def image(name, arr, nc=False):
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.colorspace_settings.name = "Non-Color" if nc else "sRGB"
    px = np.ones((h, w, 4), np.float32); px[..., :3] = arr[::-1]; im.pixels.foreach_set(np.clip(px, 0, 1).ravel()); im.filepath_raw = os.path.join(OUT, name + ".png"); im.file_format = "PNG"; im.save(); im.pack(); return im


def materials():
    C, nm, mr = hull_sheets(); nm, mr = (x.reshape(512, 2, 512, 2, 3).mean((1, 3)) for x in (nm, mr))
    m = bpy.data.materials.new("hull"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; T = lambda im: (lambda t: (setattr(t, "image", im), t)[1])(nt.nodes.new("ShaderNodeTexImage"))
    c = T(image("ark-hull", C)); n = T(image("ark-normal", nm, True)); q = T(image("ark-orm", mr, True)); vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Color"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    nt.links.new(c.outputs[0], mx.inputs[6]); nt.links.new(vc.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    nn = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], b.inputs["Normal"])
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(q.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    l = bpy.data.materials.new("lit"); l.use_nodes = True; nt = l.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = image("ark-lit", lit_sheet())
    b.inputs["Base Color"].default_value = (.01, .012, .016, 1); b.inputs["Roughness"].default_value = .3; nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.15
    return m, l


# ------------------------------------------------------------------ geometry: everything goes into two bmeshes
WHITE, CREAM, GREY, DARK, STEEL = (.60, .63, .69), (.56, .52, .45), (.17, .20, .26), (.08, .095, .13), (.27, .31, .38)   # linear; the scene's key light is strong
ORANGE, TEALC, NAVY, RUST = (.80, .21, .02), (.02, .26, .28), (.05, .11, .30), (.36, .17, .10)
HB, LB = bmesh.new(), bmesh.new()
HC = HB.loops.layers.float_color.new("Color"); HU = HB.loops.layers.uv.new("UVMap"); LU = LB.loops.layers.uv.new("UVMap")


def paint(faces, col, shade=.06):
    """Tint a part and lay the plate sheet over it by box projection, at a random offset so parts do not repeat."""
    k = 1 + rnd.uniform(-shade, shade); ou, ov = rnd.random(), rnd.random()
    for f in faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, v = ((1, 2), (0, 2), (0, 1))[ax]
        for l in f.loops: l[HC] = (*[c * k for c in col], 1); l[HU].uv = (l.vert.co[u] / TILE + ou, l.vert.co[v] / TILE + ov)


def add(bm, col, mw=None, bevel=0.0, shade=.06):
    """Bevel a small mesh, move it into place and merge it into the hull."""
    if bevel:
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .5]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    if mw is not None: bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mp = {v: HB.verts.new(v.co) for v in bm.verts}; fs = [HB.faces.new([mp[v] for v in f.verts]) for f in bm.faces]
    for f in fs: f.normal_update()
    paint(fs, col, shade); bm.free(); return fs


T = lambda x, y, z: Matrix.Translation((x, y, z))
RX = lambda d: Matrix.Rotation(math.radians(d), 4, "X")
RY = lambda d: Matrix.Rotation(math.radians(d), 4, "Y")
RZ = lambda d: Matrix.Rotation(math.radians(d), 4, "Z")


def box(mw, sx, sy, sz, col, bevel=.15, shade=.06, taper=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        t = 1 if taper is None or v.co.z < 0 else taper; v.co = Vector((v.co.x * sx * t, v.co.y * sy * t, v.co.z * sz))
    return add(bm, col, mw, bevel, shade)


def lathe(mw, prof, col, seg=24, shade=.05, smooth=True):
    """Revolve (x, r) pairs around the x axis."""
    bm = bmesh.new(); R = []
    for x, r in prof: R.append([bm.verts.new((x, r * math.cos(2 * math.pi * (i + .5) / seg), r * math.sin(2 * math.pi * (i + .5) / seg))) for i in range(seg)])
    for p, q in zip(R, R[1:]):
        for i in range(seg): bm.faces.new((p[i], p[(i + 1) % seg], q[(i + 1) % seg], q[i]))
    if prof[0][1] > .01: bm.faces.new(R[0][::-1])
    if prof[-1][1] > .01: bm.faces.new(R[-1])
    fs = add(bm, col, mw, 0, shade)
    ou = rnd.random()                                                    # wrap the sheet round the axis instead of projecting it
    inv = mw.inverted()
    for f in fs:
        if len(f.verts) > 4: continue
        an = [math.atan2(*(inv @ l.vert.co).zy) for l in f.loops]; m0 = an[0]
        for l, t in zip(f.loops, an):
            t = m0 + (t - m0 + math.pi) % (2 * math.pi) - math.pi; p = inv @ l.vert.co; r = max(1.0, math.hypot(p.y, p.z))
            l[HU].uv = (p.x / TILE + ou, t / (2 * math.pi) * max(1, round(2 * math.pi * r / TILE)))
    return fs


def loft(secs, col, bevel=.25):
    """A chamfered hull through sections (x, half width, top, bottom, chamfer)."""
    bm = bmesh.new(); R = []
    for x, w, t, b, c in secs:
        R.append([bm.verts.new((x, *p)) for p in ((w, b + c), (w, t - c), (w - c, t), (-w + c, t), (-w, t - c), (-w, b + c), (-w + c, b), (w - c, b))])
    for p, q in zip(R, R[1:]):
        for i in range(8): bm.faces.new((p[i], p[(i + 1) % 8], q[(i + 1) % 8], q[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1]); return add(bm, col, None, bevel)


def lit(mw, w, h, row, t=.12, rep=None):
    """An emissive slab: w along the local x, h along y, t thick along z. Window rows repeat every 16 windows (rep tiles)."""
    v0 = 1 - (row + 1) / 8 + .004; v1 = 1 - row / 8 - .004; rep = rep or (max(1, round(w / 1.5)) / 16 if row < 2 else 1); off = rnd.randrange(16) / 16
    P = [(-w / 2, -h / 2, t), (w / 2, -h / 2, t), (w / 2, h / 2, t), (-w / 2, h / 2, t), (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    V = [LB.verts.new(mw @ Vector(p)) for p in P]; mid = (v0 + v1) / 2
    for k, f in enumerate(((0, 1, 2, 3), (4, 5, 1, 0), (2, 6, 7, 3), (1, 5, 6, 2), (4, 0, 3, 7))):
        fc = LB.faces.new([V[i] for i in f])
        for l, i in zip(fc.loops, f):
            p = P[i]; l[LU].uv = ((p[0] / w + .5) * rep + off, (v0 if p[1] < 0 else v1) if k == 0 or row >= 2 else v0 + .006)


def side(x, s, y, z, tilt=0):
    """A frame on a flank: local x along the ship, y up, z outwards (s = +1 or -1 side)."""
    m = Matrix(((1, 0, 0, 0), (0, 0, s, 0), (0, 1, 0, 0), (0, 0, 0, 1))); return T(x, s * y, z) @ m @ RX(tilt)


def greeble(mw, w, h, n, cols=(GREY, STEEL, DARK), hi=.9):
    """Small machinery on a w x h patch: boxes, pipes and domes."""
    for _ in range(n):
        x, y = rnd.uniform(-w / 2, w / 2), rnd.uniform(-h / 2, h / 2); k = rnd.random(); c = rnd.choice(cols)
        if k < .62: box(mw @ T(x, y, 0), rnd.uniform(.5, 2.6), rnd.uniform(.4, 1.5), rnd.uniform(.4, hi), c, .08, taper=rnd.choice((None, .8)))
        elif k < .86: L = rnd.uniform(2, min(7, w * .6)); lathe(mw @ T(max(-w / 2, min(w / 2 - L, x)), y, .22), [(0, .16), (L, .16)], c, 6)
        else: lathe(mw @ T(x, y, 0) @ RY(-90), [(0, .55), (.35, .55), (.6, .3)], c, 10)


# ------------------------------------------------ bow: a stepped wedge with the hangar through it
def bow():
    loft([(-95.8, 1.8, -1.2, -4.6, .8), (-88, 5.6, 1.6, -8.6, 1.6), (-77, 9.2, 3.2, -11.4, 2.2), (-57, 10.2, 3.6, -12.2, 2.4), (-50, 10.2, 3.4, -11.6, 2.4), (-46.5, 7.6, 2.4, -8.6, 2)], STEEL)
    loft([(-92.5, 2.6, .1, -1.9, .5), (-86, 5.4, 3.2, -1.9, 1), (-75, 8.3, 5.6, -1.9, 1.5), (-58, 9.3, 6.2, -1.9, 1.6), (-49, 9.0, 5.8, -1.9, 1.6)], WHITE)      # upper shell
    loft([(-87.5, 3.0, 4.2, 2.4, .4), (-78, 5.6, 7.4, 2.4, .9), (-60, 6.4, 8.2, 2.4, 1), (-51, 6.0, 7.6, 2.4, 1)], CREAM)                                      # deck armour
    loft([(-83, .9, 6.5, 4, .2), (-70, 1.3, 9.0, 4, .3), (-50, 1.3, 9.0, 4, .3)], ORANGE, .12)                                                                # a keel line down the back
    for s in (1, -1):
        for i in range(5):                                             # overlapping cheek plates
            x = -86.5 + i * 5.2; w = 4.9 + i * .95 - max(0, i - 3) * .6; box(T(x + 2.4, s * (w + .2), 2.2) @ RZ(s * (14 - i * 3)), 4.7, .7, 4.2, (WHITE, CREAM)[i % 2], .22)
        lit(side(-71.5, s, 9.0, -1.15) @ RY(-2), 26, .30, 2, .25)      # teal running line
        for k, (x0, L, z, y) in enumerate(((-65.5, 13, 4.15, 8.98), (-65.5, 11, 5.35, 8.0))):   # crew decks
            lit(side(x0, s, y, z, -22 if k else -5), L, .85, 0, .22)
        # the hangar: a deep framed mouth, lit from inside
        hx, hz = -66.4, -5.8
        box(side(hx, s, 9.7, hz), 17, 12.4, 1.6, GREY, .3)
        for dy in (5.4, -5.4): box(side(hx, s, 10.9, hz + dy), 16.6, 1.5, 1.8, WHITE, .3)
        for dx in (7.5, -7.5): box(side(hx + dx, s, 10.9, hz), 1.7, 12.2, 1.8, WHITE, .3)
        box(side(hx, s, 10.45, hz), 13.2, 9.2, .2, DARK, 0)
        for dy in (4.45, -4.45): lit(side(hx, s, 11.0, hz + dy), 12.8, .34, 3, .5)
        for k in range(4): lit(side(hx - 4.8 + 3.2 * k, s, 10.56, hz), .22, 7.6, 3, .06)
        for k in range(8): box(side(hx - 5.6 + 1.6 * k, s, 11.85, hz - 5.4), .8, 1.2, .16, ORANGE if k % 2 else DARK, 0)
        greeble(side(-53.6, s, 10.2, -5), 5, 10, 12); greeble(side(-80, s, 8.0, -6.6) @ RY(17 * s * s), 8, 4, 8)
        lit(side(-91, s, 4.3, -3.2) @ RY(-26), 4.5, .26, 2, .5)
    # bridge tower
    loft([(-70, 3.4, 10.6, 7, .8), (-66, 4.8, 13.4, 7, 1.1), (-54, 4.8, 13.8, 7, 1.1), (-51, 4.0, 12.4, 7, 1)], WHITE)
    loft([(-65, 3.2, 15.2, 13, .6), (-55, 3.4, 15.6, 13, .6)], GREY, .15)
    lit(T(-67.4, 0, 12.2) @ RZ(-90) @ RX(45), 6.8, 1.7, 1, .4, rep=5 / 16)                                # bridge glass, looking forward
    for s in (1, -1):
        lit(side(-60, s, 4.8, 11.6), 10, .8, 1, .18); lit(side(-60, s, 4.8, 9.6), 10, .7, 0, .18)
    for x, h in ((-63, 7), (-61.4, 4.6), (-57, 9)): lathe(T(x, rnd.uniform(-1.5, 1.5), 15.4) @ RY(-90), [(0, .22), (h * .6, .13), (h, .05)], STEEL, 6)
    lit(T(-57, 0, 24.6), .6, .6, 6, .5)
    greeble(T(-59, 0, 15.6), 7, 4, 8); greeble(T(-74, 0, 7.8) @ RY(-9), 12, 7, 14); greeble(T(-70, 0, -12.1) @ RX(180), 30, 12, 26)
    lathe(T(-53, 0, 14) @ RY(-72), [(0, .4), (1.6, .4), (1.7, .8), (2.0, 2.2), (2.8, 3.6), (2.95, 3.6), (2.2, 2.0), (2.0, .3)], WHITE, 20)     # dish


# ------------------------------------------------ spine, cargo and the seed vault
def spine():
    lathe(T(0, 0, 0), [(-47, 4.4), (72, 4.4)], DARK, 8)
    for x in range(-45, 72, 4): lathe(T(x, 0, 0), [(-.5, 5.0), (-.5, 5.5), (.5, 5.5), (.5, 5.0)], GREY, 8, shade=.15)
    for an in (22, 68, 112, 158, 202, 248, 292, 338):
        c, s_ = math.cos(math.radians(an)), math.sin(math.radians(an)); lathe(T(0, c * 5.9, s_ * 5.9), [(-46, .28), (70, .28)], (STEEL, ORANGE, STEEL, RUST)[(an // 45) % 4], 6)
    for an in (45, 135, 225, 315):
        lit(T(37.5, 0, 0) @ RX(an) @ T(0, 0, 5.5), 18, .26, 2, .2)


def container(mw, col):
    L, W_, H_ = 8.6, 6.2, 5.0
    box(mw, L, W_, H_, col, .25, .12)
    for k in range(6): box(mw @ T(-3.2 + k * 1.28, 0, H_ / 2), .55, W_ - 1.2, .34, col, 0, .12)
    for y in (-1, 1):
        for k in range(6): box(mw @ T(-3.2 + k * 1.28, y * W_ / 2, 0), .55, .34, H_ - 1.2, col, 0, .12)
    for x in (-1, 1): box(mw @ T(x * (L / 2 - .25), 0, .05), .7, W_ + .35, H_ + .35, GREY, .12)
    lit(mw @ T(3.0, 2.3, H_ / 2 + .28), .5, .5, rnd.choice((2, 3, 2)), .14)


def cargo():
    cols = (WHITE, ORANGE, TEALC, CREAM, ORANGE, NAVY, TEALC)
    for b in range(3):
        x0 = -38.5 + b * 20.5
        for r in range(6):
            for j in range(2):
                if (b, r, j) in ((1, 4, 1), (2, 1, 0)): continue           # two empty cradles
                container(T(x0 + j * 9.1, 0, 0) @ RX(r * 60 + 30) @ T(0, 0, 9.4), cols[(b * 3 + r * 2 + j * 4) % 7])
        for x in (x0 - 4.9, x0 + 13.95):                                # cradle frames
            for r in range(6): box(T(x, 0, 0) @ RX(r * 60 + 30) @ T(0, 0, 8.8), .5, 8.6, .8, STEEL, .1); box(T(x, 0, 0) @ RX(r * 60) @ T(0, 0, 8.2), .5, .8, 6, STEEL, .1)
    X = 24.5                                                            # the seed vault: an armoured drum with lit seed bays
    lathe(T(X, 0, 0), [(-2.2, 5.5), (-1, 9.2), (0, 9.8), (1, 9.2), (1, 8.4), (11, 8.4), (11, 9.2), (12, 9.8), (13, 9.2), (14.2, 5.5)], WHITE, 32)
    for k in range(12):
        m = T(X + 6, 0, 0) @ RX(k * 30); box(m @ RX(15) @ T(0, 0, 8.7), 10.4, 1.3, 1.5, (GREY, STEEL)[k % 2], .15)
        lit(m @ T(0, 0, 8.45), 8.6, 1.9, 4, .25); box(m @ T(0, 0, 8.7), .35, 2.2, .5, GREY, 0)
    lathe(T(X + 6, 0, 0), [(-.7, 9.5), (-.7, 9.9), (.7, 9.9), (.7, 9.5)], ORANGE, 32)


# ------------------------------------------------ habitat ring
def ring():
    X, R, n = 47.0, 26.6, 36
    for i in range(n):
        m = T(X, 0, 0) @ RX(360 / n * i); L = 2 * math.pi * (R + 2.2) / n; M_ = m @ T(0, 0, R) @ RZ(90); big = i % 3 == 0
        bm = bmesh.new(); w = 3.1 if big else 2.7; h = 2.5 if big else 2.1                                  # one module: wider outside than inside
        for x, k in ((-.5, 0), (.5, 0)):
            for y, z in ((-w, -h + .9), (-w, h - .9), (-w + .9, h), (w - .9, h), (w, h - .9), (w, -h + .9), (w - .9, -h), (-w + .9, -h)): bm.verts.new((x * (L * (1 + (z - 2.2) / (R + 2.2)) - .18), y, z))
        bm.verts.ensure_lookup_table(); V = bm.verts
        for j in range(8): bm.faces.new((V[j], V[(j + 1) % 8], V[8 + (j + 1) % 8], V[8 + j]))
        bm.faces.new([V[j] for j in range(8)][::-1]); bm.faces.new([V[8 + j] for j in range(8)]); add(bm, (WHITE, CREAM, WHITE)[i % 3] if not big else STEEL, M_, .1)
        for s in (1, -1):
            f = M_ @ Matrix(((1, 0, 0, 0), (0, 0, s, s * w), (0, 1, 0, 0), (0, 0, 0, 1)))
            if big: lit(f @ T(0, 1.0, 0), .5, .5, 3 if i % 2 else 2, .2); box(f @ T(0, -.5, 0), 2.0, 1.2, .3, GREY, .08)
            else: lit(f @ T(0, .55, 0), L - 1.0, .85, 0, .12, rep=3 / 16); lit(f @ T(0, -.85, 0), L - 1.0, .16, 2, .12)
        if not big: lit(M_ @ T(0, 0, h), L - 1.3, 1.5, 0, .1, rep=3 / 16)
        else: box(M_ @ T(0, 0, h), L * .6, 3, .7, ORANGE if i % 9 == 0 else GREY, .12)
    lathe(T(X, 0, 0), [(-3.6, 6), (-3, 7.4), (3, 7.4), (3.6, 6)], WHITE, 24)
    lathe(T(X, 0, 0), [(-.8, 7.6), (-.8, 7.9), (.8, 7.9), (.8, 7.6)], ORANGE, 24)
    for i in range(6):
        m = T(X, 0, 0) @ RX(i * 60); L = R - 2.2 - 7; box(m @ T(0, 0, 7 + L / 2), 1.7, 1.7, L, GREY, .2)
        for s in (1, -1): lathe(m @ T(s * 1.5, 0, 7) @ RY(-90), [(0, .24), (L, .24)], STEEL, 6)
        for k in range(4): box(m @ T(0, 0, 9 + k * 4.2), 4.0, 2.3, .6, (WHITE, ORANGE)[k == 3], .1)
        for s in (1, -1): lit(m @ T(0, s * .86, 7 + L / 2) @ RX(-90 * s) @ RZ(90), L - 4, .22, 2, .1)


# ------------------------------------------------ radiators, reactor, engines
def stern():
    for s in (1, -1):
        for k in range(3):
            x = 59.5 + k * 4.4; box(T(x, s * 20.5, 0), 3.9, 27, .34, (GREY, NAVY, GREY)[k], .08)
            for j in range(7): box(T(x, s * (8.8 + j * 3.9), 0), 3.7, .28, .8, STEEL, .05)
            for q in (-1, 1): lit(T(x, s * 20.5, q * .18) @ (RX(0) if q > 0 else RX(180)) @ RZ(90), 25.5, .24, 3, .12)
        for x in (57.4, 70.5): lathe(T(x, s * 5, 0) @ RZ(90 * s), [(0, .55), (29.6, .3)], STEEL, 8)
        lit(T(64, s * 34.6, .3), .7, .7, 6 if s > 0 else 2, .4)
    lathe(T(0, 0, 0), [(70.5, 5), (71.5, 9.6), (73, 10.2), (74, 9.4), (74, 8.6), (80, 8.6), (80, 9.6), (81.5, 10.2), (82.6, 9.6), (83.6, 7)], GREY, 28)
    for x in (72.6, 81.4): lathe(T(x, 0, 0), [(-.45, 10.1), (-.45, 10.45), (.45, 10.45), (.45, 10.1)], ORANGE, 28)
    for k in range(14): m = T(77, 0, 0) @ RX(k * 360 / 14); box(m @ T(0, 0, 8.9), 5.4, 1.5, 1.1, (STEEL, DARK)[k % 2], .15)
    for k in range(7): lit(T(77, 0, 0) @ RX(k * 360 / 7 + 13) @ T(0, 0, 8.6), 4.6, .3, 3, .3)
    for k, an in enumerate((0, 90, 180, 270)):                         # fuel spheres
        m = T(84.2, 0, 0) @ RX(an + 22) @ T(0, 0, 9.4); lathe(m, [(-3.1 * math.cos(math.pi * i / 10), 3.1 * math.sin(math.pi * i / 10) + .011) for i in range(11)], (WHITE, CREAM)[k % 2], 16); lathe(m, [(-.35, 3.12), (-.35, 3.3), (.35, 3.3), (.35, 3.12)], ORANGE, 16)
    for (y, z), r in (((3.2, 6.4), 5.3), ((-3.2, -6.4), 5.3), ((-8.4, 4.4), 2.5), ((8.4, -4.4), 2.5)):
        x1 = 95.8 if r > 4 else 93.2; m = T(0, y, z)
        lathe(m, [(82.5, r * .62), (86.2, r * .62), (86.2, r * .46), (87.2, r * .40), (88.4, r * .62), (90.6, r * .86), (x1 - .4, r), (x1, r), (x1, r * .92), (90.6, r * .76), (88.6, r * .5)], STEEL, 28)
        for x, f in ((89.2, .76), (91.2, .93), (93.2, .99)):
            if x < x1 - .6: lathe(m, [(x - .22, r * f), (x - .22, r * f + .3), (x + .22, r * f + .3), (x + .22, r * f)], (DARK, RUST, GREY)[int(x) % 3], 28)
        for k in range(8): q = m @ RX(k * 45); lathe(q @ T(86.4, 0, r * .56) @ RY(math.degrees(-math.atan2(r * .34, 5))), [(0, .16), (5.2, .12)], RUST, 5)
        f = [LB.verts.new(m @ Vector((89.2, r * .6 * math.cos(2 * math.pi * k / 20), r * .6 * math.sin(2 * math.pi * k / 20)))) for k in range(20)]; fc = LB.faces.new(f)
        for l in fc.loops: l[LU].uv = (.5, 1 - 5.5 / 8)


bow(); spine(); cargo(); ring(); stern()
HM, LM = materials(); obs = []
for bm, nm, m in ((HB, "ark-hull", HM), (LB, "ark-lit", LM)):
    if bm is LB: bm.normal_update()
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); me.materials.append(m); o = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(o); obs.append(o)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
co = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in obs]); lo, hi = co.min(0), co.max(0); print("ARK box", lo.round(1), hi.round(1), "tris", sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons))
for o in obs:
    o.data.transform(Matrix.Scale(1 / 200, 4) @ T(*(-(lo + hi) / 2 * np.array([1, 0, 0])))); o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "ark-raw.glb"), export_format="GLB", use_selection=True, export_vertex_color="MATERIAL", export_animations=False)

# the same ship in metres with the nose at +y (glTF -z), the frame the older ark.glb had
for o in obs: o.data.transform(Matrix.Scale(200, 4) @ RZ(-90))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "ark-m-raw.glb"), export_format="GLB", use_selection=True, export_vertex_color="MATERIAL", export_animations=False)
