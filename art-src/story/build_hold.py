"""Rift Breaker: the Ark's hold, where the seed vault is kept. A backdrop for the calm story scenes.

  Blender -b -P art-src/story/build_hold.py -- <out_dir> [phone|wide] [preview]

Writes hold.webp (1080x2340) and hold-wide.webp (1920x1080). An aisle between racks of lit seed trays, cold blue light, mist on
the floor and the round vault door at the end. One tray glows amber: tray 212. The lower third stays calm for the dialogue box.
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cockpit"))
import build_cockpit as ck   # noqa  (the same parts and materials as the bridge)

a = sys.argv[sys.argv.index("--") + 1:]
OUT, PREV = a[0], "preview" in a
SHAPES = [s for s in a[1:] if s in ("phone", "wide")] or ["phone", "wide"]
T = lambda x, y, z: Matrix.Translation((x, y, z))
R = lambda d, ax: Matrix.Rotation(math.radians(d), 4, ax)


def inst(me, mw):
    o = bpy.data.objects.new("i", me); bpy.context.collection.objects.link(o); o.matrix_world = mw; return o


def sprout(seed):
    """A stem with two or four leaves, about 0.16 tall."""
    rnd = random.Random(seed); bm = bmesh.new(); h = rnd.uniform(.08, .15)
    bmesh.ops.create_cone(bm, segments=6, radius1=.006, radius2=.004, depth=h); bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    for lv in range(rnd.choice((1, 2))):
        for s in (-1, 1):
            z = h * (1 - lv * .42); L = rnd.uniform(.05, .075) * (1 - lv * .15); up = rnd.uniform(.35, .8); pts = []
            for k in range(6):
                t = k / 5; w = math.sin(math.pi * min(1, t * .92 + .04)) * L * .30; c = Vector((s * t * L, 0, z + L * (up * t - .55 * t * t)))
                pts.append((bm.verts.new(c + Vector((0, -w, w * .3))), bm.verts.new(c), bm.verts.new(c + Vector((0, w, w * .3)))))
            for p, q in zip(pts, pts[1:]): bm.faces.new((p[0], p[1], q[1], q[0])); bm.faces.new((p[1], p[2], q[2], q[1]))
    me = bpy.data.meshes.new("sprout"); bm.to_mesh(me); bm.free(); me.materials.append(ck.mat("leaf", (.12, .62, .10), 0, .45, emit=(.10, .55, .12), es=.35)); me.shade_smooth(); return me


def build(shape):
    bpy.ops.wm.read_factory_settings(use_empty=True); ck.MATS.clear(); sc = bpy.context.scene; ph = shape == "phone"
    W, H = (1080, 2340) if ph else (1920, 1080); rnd = random.Random(21)
    half, top, eye = (1.55, 4.9, 1.75) if ph else (2.3, 3.7, 1.55); LEN, MOD = 17.0, 1.5
    hull, hull2, deck, black = ck.mat("hull", (.06, .08, .12), .7, .38, wear=True), ck.mat("hull2", (.16, .20, .28), .7, .34, wear=True), ck.mat("deck", (.035, .045, .065), .8, .24, wear=True), ck.mat("black", (.008, .01, .014), .1, .5)
    white, soil, frost = ck.mat("white", (.42, .48, .56), .2, .42, wear=True), ck.mat("soil", (.035, .022, .014), 0, .9), ck.mat("frost", (.55, .68, .82), 0, .6)
    back, warm = ck.mat("back", emit=(.05, .24, .72), es=.9), ck.mat("warm", emit=(1, .46, .10), es=1.6)
    tube, dot, dota = ck.mat("tube", emit=(.45, .74, 1), es=3.2), ck.mat("dot", emit=ck.TEAL, es=3), ck.mat("dota", emit=ck.AMBER, es=4)
    plants = [sprout(i) for i in range(7)]
    # ---- one tray, built once and instanced: a lit niche with a lip, side walls and soil
    RH = .50; rows = int((top - .75) / RH); tw = MOD - .20
    for s in (-1, 1):
        for m in range(int(LEN / MOD)):
            y = 1.2 + m * MOD + MOD / 2; f = T(s * half, y, 0) @ R((-90 + (30 if ph else 12)) * s, "Z") @ R(90, "X")   # turned a little towards us, so the trays show
            ck.box(f @ T(s * MOD / 2, top / 2, -.20), .13, top, .30, hull2, .02); ck.box(f @ T(s * MOD / 2, top / 2, .10), .045, top, .02, white, .006)
            for k in range(3): ck.box(f @ T(s * MOD / 2, .9 + k * 1.15, .12), .02, .26, .006, dot if (m + k) % 3 else dota, .002)
            ck.box(f @ T(0, .26, -.18), tw, .44, .24, hull, .02)                    # plinth with vents
            for k in range(5): ck.box(f @ T(0, .14 + k * .055, .062), tw * .8, .022, .006, black, 0)
            for r in range(rows):
                z = .52 + r * RH + RH / 2; amber = s > 0 and m == 1 and r == (4 if ph else 2); g = f @ T(0, z, 0)
                ck.box(g @ T(0, 0, -.34), tw, RH - .05, .01, warm if amber else back, 0)
                for dy in (-1, 1): ck.box(g @ T(0, dy * (RH / 2 - .03), -.33), tw, .035, .36, white if dy < 0 else hull2, .008)
                for dx in (-1, 1): ck.box(g @ T(dx * (tw / 2 - .012), 0, -.33), .024, RH - .05, .34, hull2, .005)
                ck.box(g @ T(0, -RH / 2 + .075, -.30), tw - .05, .055, .26, soil, .01); ck.box(g @ T(0, -RH / 2 + .085, -.03), tw - .02, .085, .035, white, .010)
                ck.box(g @ T(tw * .40, -RH / 2 + .087, .006), .07, .022, .004, dota if amber else dot, .002); ck.box(g @ T(-tw * .28, -RH / 2 + .087, .006), .26, .030, .003, black, .003)
                ck.box(g @ T(0, RH / 2 - .055, -.06), tw - .06, .012, .012, tube if r % 2 else back, 0)
                if rnd.random() < .5: ck.box(g @ T(rnd.uniform(-.4, .4), -RH / 2 + .131, -.03), rnd.uniform(.15, .5), .006, .03, frost, .002)
                for k in range(9):
                    if rnd.random() < .94: inst(rnd.choice(plants), g @ T(-tw / 2 + tw * (k + .5) / 9 + rnd.uniform(-.03, .03), -RH / 2 + .10, -.16 + rnd.uniform(-.06, .05)) @ R(-90, "X") @ R(rnd.uniform(0, 360), "Z") @ Matrix.Scale(rnd.uniform(1.15, 2.0), 4))
    # ---- floor: plates with a light line down each side and a grating along the middle
    for m in range(int(LEN / MOD) + 2):
        y = -.2 + m * MOD
        for s in (-1, 1): ck.box(T(s * half * .62, y, -.05), half * .70, MOD - .03, .05, deck, .010)
        for k in range(9): ck.box(T(0, y - MOD / 2 + (k + .5) * MOD / 9, -.05), half * .46, .085, .045, hull2, .006)
    for s in (-1, 1): ck.box(T(s * half * .255, LEN / 2, -.02), .022, LEN, .022, tube, 0); ck.box(T(s * (half - .02), LEN / 2, .0), .05, LEN, .05, back, 0)
    ck.box(T(0, LEN / 2, -.3), half * 3, LEN * 1.2, .1, black, 0)
    # ---- ceiling: ribs, cold tubes and pipes
    for m in range(int(LEN / MOD) + 1):
        y = 1.2 + m * MOD; ck.box(T(0, y, top - .10), half * 2.3, .16, .26, hull2, .03)
        for s in (-1, 1): ck.beam((s * half * 1.02, y, top - .62), (s * half * .52, y, top - .05), .14, .14, white, .02)
        if m % 2 == 0: ck.box(T(0, y + MOD / 2, top - .04) @ R(180, "X"), half * .9, .10, .04, tube, .01)
    ck.box(T(0, LEN / 2, top + .16), half * 3, LEN * 1.3, .1, hull, 0)
    for x, r_, mm in ((-.62, .07, white), (-.42, .045, hull2), (.50, .09, hull2), (.70, .045, ck.mat("pipe", (.50, .20, .05), .6, .35))): ck.cyl(T(x * half, LEN, top - .16) @ R(90, "X"), r_, LEN, mm, bevel=0)
    # ---- the vault door at the end
    cz, rr = top * (.47 if ph else .50), min(half * .70, top * .40); D = T(0, LEN, cz) @ R(90, "X")
    ck.box(D @ T(0, 0, -.1), half * 2.4, top * 1.6, .1, hull, 0); ck.cyl(D, rr * 1.16, .22, hull2, bevel=.03, seg=64); ck.cyl(D @ T(0, 0, .2), rr, .16, white, r2=rr * .93, bevel=.02, seg=64)
    ck.cyl(D @ T(0, 0, .22), rr * .52, .22, hull2, bevel=.02, seg=48); ck.cyl(D @ T(0, 0, .42), rr * .40, .05, back, seg=48)
    ck.ring(D @ T(0, 0, .20), rr * 2.06, rr * 2.06, .05, .035, tube, rr * 1.029, .004)
    for k in range(12): ck.box(D @ R(k * 30, "Z") @ T(0, rr * .74, .34), .13, rr * .30, .08, hull, .015); ck.box(D @ R(k * 30 + 15, "Z") @ T(0, rr * 1.08, .22), .09, .05, .02, dot if k % 4 else dota, .004)
    for k in range(3): ck.box(D @ R(k * 60, "Z") @ T(0, 0, .46), .07, rr * .80, .05, white, .012)

    def area(loc, to, sx, sy, e, col):
        l = bpy.data.lights.new("l", "AREA"); l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", sx, sy, e, col; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    for m in range(0, int(LEN / MOD), 2): area((0, 1.2 + (m + .5) * MOD, top - .25), (0, 1.2 + (m + .5) * MOD, 0), half, .4, 34, (.55, .78, 1))
    area((0, -1.0, top * .7), (0, 4, 1.4), 2, 2, 46, (.62, .76, 1)); area((0, LEN - 2.2, cz), (0, LEN, cz), 1.5, 1.5, 60, (.6, .85, 1))
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.02, .04, .09, 1)
    v = bpy.data.materials.new("mist"); v.use_nodes = True; N, L = v.node_tree.nodes, v.node_tree.links; N.remove(N["Principled BSDF"])      # cold air: thin everywhere, thick by the floor
    vs = N.new("ShaderNodeVolumeScatter"); vs.inputs["Color"].default_value = (.55, .78, 1, 1); vs.inputs["Anisotropy"].default_value = .3; g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], sp.inputs[0])
    n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.1; n.inputs["Detail"].default_value = 4; L.new(g.outputs["Position"], n.inputs["Vector"]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = 0, .75, .42, 0; L.new(sp.outputs[2], mr.inputs[0])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(mr.outputs[0], mu.inputs[0]); L.new(n.outputs[0], mu.inputs[1]); ad = N.new("ShaderNodeMath"); ad.inputs[1].default_value = .010; L.new(mu.outputs[0], ad.inputs[0]); L.new(ad.outputs[0], vs.inputs["Density"]); L.new(vs.outputs[0], N["Material Output"].inputs["Volume"])
    ck.box(T(0, LEN / 2, 0), half * 2.1, LEN + 4, top, v, 0)

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(70 if ph else 54); cam.data.clip_start = .02
    cam.location = (0 if ph else -.25, -1.4, eye); cam.rotation_euler = (math.radians(92 if ph else 91), 0, math.radians(0 if ph else -2)); cam.data.shift_y = -.09 if ph else -.06
    r = sc.render; r.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", True) for d in pr.devices]; sc.cycles.device = "GPU"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.volume_bounces, sc.cycles.sample_clamp_indirect = 64 if PREV else 320, True, 6, 1, 3
    sc.view_settings.view_transform = "Standard"; r.resolution_x, r.resolution_y = (W // 2, H // 2) if PREV else (W, H)
    r.image_settings.file_format, r.image_settings.quality, r.filepath = "WEBP", 84, os.path.join(OUT, "hold" + ("" if ph else "-wide") + ".webp"); bpy.ops.render.render(write_still=True); print("HOLD", shape, flush=True)


os.makedirs(OUT, exist_ok=True)
for s_ in SHAPES: build(s_)
