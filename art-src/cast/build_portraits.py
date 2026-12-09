"""Rift Breaker: head-and-shoulders portraits of everyone who speaks, for the story frames and the small icons.

  Blender -b -P art-src/cast/build_portraits.py -- <meshy_raw_dir> <out_dir> [ids]

Needs the source GLBs of the cast (meshy/raw/<id>.glb; not in the repo, too large). Writes <id>.webp, 768 x 768 with alpha.
Framing: the top of the head at 9 % and the chin near 55 %, shoulders running off the sides, the face on the centre line, so the
portrait works whole and also in the game's 150 % crop. Also writes full/bo.webp: Bo had no head, this adds one to both pictures.
"""
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from kit import *   # noqa

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, ONLY = a[0], a[1], set(a[2:])
os.makedirs(os.path.join(OUT, "full"), exist_ok=True)
# id: top of the head, chin, face centre x, camera direction, rim colour, second rim, exposure of the key
CAST = {
    "spark": (.95, .66, 0, (.42, -1, .03), "#4fd6c8", "#ff9a5a", 1.0),
    "quill": (.95, .67, None, (-.30, -1, .02), "#8ab8ff", "#ffb070", 1.25),
    "bo":    (1.29, .88, 0, (.46, -1, .10), "#4fd6c8", "#ffa040", 1.5),
    "rook":  (.95, .68, None, (-.34, -1, .02), "#ffb45a", "#7ab0ff", .95),
    "nyx":   (.95, .62, None, (.22, -1, .0), "#c070ff", "#4fd6c8", 1.5),
    "forge": (.98, -.62, 0, (.42, -1, .12), "#4fd6c8", "#ff7a4a", 1.2),
    "gully": (.95, .70, None, (-.26, -1, .04), "#ffc060", "#b070ff", 1.15),
    "hush":  (.95, .68, 0, (.40, -1, .02), "#58f0dc", "#8a6aff", .25),
}


def area(loc, to, size, e, col):
    l = bpy.data.lights.new("l", "AREA"); l.size, l.energy, l.color = size, e, lin(col)
    o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def bo_head():
    """A squat camera head on a short neck: dark visor, one big amber lens, ear drums with hazard bands."""
    sh, dk, st = M("bo-shell", "#8f9aa6", .35, .48), M("bo-dark", "#15191f", .5, .35), M("bo-steel", "#aeb8c4", .9, .28)
    yl, am, te = M("bo-hazard", "#ffb020", .1, .45), M("bo-lens", "#ff8a20", 0, .1, "#ff7a14", 3.0), M("bo-lamp", "#7ff8ee", 0, .3, "#4fd6c8", 3.5)
    y0 = -.02
    for k in range(4): cyl(.095 - .004 * (k % 2) * 4, .022, 0, y0, .955 + k * .024, dk if k % 2 else st, axis="Z", v=32)
    box(.46, .34, .24, 0, y0, 1.15, sh, bevel=.045)
    box(.40, .30, .030, 0, y0, 1.275, sh, bevel=.013)
    box(.39, .04, .165, 0, y0 - .168, 1.155, dk, bevel=.018)
    box(.44, .075, .030, 0, y0 - .172, 1.250, yl, bevel=.010)                       # brow
    cyl(.074, .05, -.055, y0 - .195, 1.158, st, axis="Y", v=48); cyl(.062, .056, -.055, y0 - .198, 1.158, dk, axis="Y", v=48)
    cyl(.048, .060, -.055, y0 - .200, 1.158, am, axis="Y", v=48)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.012, location=(-.073, y0 - .232, 1.178)); track(bpy.context.active_object, M("bo-glint", "#ffffff", 0, .1, "#ffffff", 4), smooth=True)
    for i in range(3): cyl(.014, .05, .085 + .036 * i, y0 - .186, 1.185, te if i < 2 else am, axis="Y", v=20)
    for i in range(4): box(.12, .05, .009, .118, y0 - .174, 1.142 - i * .019, st, bevel=.002)   # speaker
    box(.24, .10, .05, 0, y0 - .10, 1.035, st, bevel=.014)
    for s in (-1, 1):
        cyl(.078, .05, s * .245, y0, 1.155, dk, axis="X", v=36); cyl(.060, .065, s * .252, y0, 1.155, yl, axis="X", v=36); cyl(.036, .075, s * .255, y0, 1.155, st, axis="X", v=28)
    cyl(.006, .16, .165, y0 + .08, 1.36, st, axis="Z", v=10)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.014, location=(.165, y0 + .08, 1.445)); track(bpy.context.active_object, te, smooth=True)


def ghost(ms):
    """The signal: a dark figure that only its edges light, torn sideways in bands."""
    m = bpy.data.materials.new("ghost"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.004, .01, .016, 1); b.inputs["Roughness"].default_value = .35
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .42; pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.7; L.new(lw.outputs["Facing"], pw.inputs[0])
    g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], sp.inputs[0])
    si = N.new("ShaderNodeMath"); si.operation = "MULTIPLY"; si.inputs[1].default_value = 420; L.new(sp.outputs[2], si.inputs[0]); sn = N.new("ShaderNodeMath"); sn.operation = "SINE"; L.new(si.outputs[0], sn.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; mr.inputs[3].default_value, mr.inputs[4].default_value = .45, 1.5; L.new(sn.outputs[0], mr.inputs[0])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(pw.outputs[0], mu.inputs[0]); L.new(mr.outputs[0], mu.inputs[1]); L.new(mu.outputs[0], b.inputs["Emission Strength"])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*lin("#7a5cff"), 1), (*lin("#58f0dc"), 1); mz = N.new("ShaderNodeMapRange"); mz.inputs[1].default_value, mz.inputs[2].default_value = .35, .95
    L.new(sp.outputs[2], mz.inputs[0]); L.new(mz.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Emission Color"])
    rnd = random.Random(4); bands = [(rnd.uniform(.3, .95), rnd.uniform(.006, .03), rnd.choice((-1, 1)) * rnd.uniform(.012, .05)) for _ in range(13)]
    for o in ms:
        o.data.materials.clear(); o.data.materials.append(m); n = len(o.data.vertices); co = np.empty(n * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(n, 3); mw = np.array(o.matrix_world); w = co @ mw[:3, :3].T + mw[:3, 3]
        for z, h, dx in bands: w[np.abs(w[:, 2] - z) < h, 0] += dx
        o.matrix_world = Matrix(); o.data.vertices.foreach_set("co", w.ravel()); o.data.update()
    lit = M("sig", "#58f0dc", 0, .3, "#58f0dc", 2.5)
    for _ in range(46):
        x, z = rnd.gauss(0, .24), rnd.uniform(.36, .98)
        if abs(x) > .10: s = rnd.uniform(.004, .013); box(s * rnd.choice((1, 2.5, 5)), s, s, x, rnd.uniform(-.1, .12), z, lit, bevel=0)
    for s in (-1, 1): box(.024, .012, .007, s * .027 + .004, -.088, .842, M("eye", "#eafffb", 0, .3, "#d8fffa", 5), bevel=.002)


def shoot(path, res):
    sc = bpy.context.scene; eevee((res, res), samples=32, transparent=True); sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", True) for d in pr.devices]; sc.cycles.device = "GPU"
    sc.cycles.samples, sc.cycles.use_denoising, sc.render.filepath = 160, True, path; bpy.ops.render.render(write_still=True)


for id_, (top, chin, cx, d, c1, c2, kx) in CAST.items():
    if ONLY and id_ not in ONLY: continue
    reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, id_ + ".glb")); ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if cx is None:                                                                    # the face's own centre line
        v = np.concatenate([np.array([o.matrix_world @ x.co for x in list(o.data.vertices)[::40]]) for o in ms]); h = v[(v[:, 2] > chin + .05) & (np.abs(v[:, 0]) < .22)]; cx = float(np.median(h[:, 0]))
    if id_ == "bo": bo_head()
    if id_ == "hush": ghost(ms)
    win = (top - chin) / {"forge": .80, "bo": .42}.get(id_, .47); cz = top + .09 * win - win / 2; tgt = Vector((cx, 0, cz)); dv = Vector(d).normalized()
    side = Vector((-dv.y, dv.x, 0)).normalized(); up = Vector((0, 0, 1)); s = win / .7; E = s * s
    area(tgt + (dv * 1.1 - side * .9 + up * .9) * s, tgt, .8 * s, 26 * kx * E, "#ffeedd")          # key, opposite the rim
    area(tgt + (dv * 1.4 + side * 1.0 - up * .1) * s, tgt, 1.4 * s, 9 * kx * E, "#a8c4ff")         # fill
    area(tgt + (-dv * .9 + side * 1.0 + up * .5) * s, tgt, .5 * s, 46 * E, c1); area(tgt + (-dv * .9 - side * 1.1 + up * .35) * s, tgt, .5 * s, 30 * E, c2)
    sc = bpy.context.scene; sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.10, .12, .17, 1)
    cam = camera(85); cam.data.clip_start = .01; aim(cam, tgt, d, win * 85 / 36)
    shoot(os.path.join(OUT, id_ + ".webp"), 768); print("PORTRAIT", id_, round(cx, 3), flush=True)
    if id_ == "bo":
        area(Vector((-1.6, -2.4, 1.4)), (0, 0, 0), 2, 130, "#ffeedd"); area(Vector((2.0, 1.6, .6)), (0, 0, -.2), 1, 120, c1); area(Vector((-2.0, 1.6, .2)), (0, 0, -.3), 1, 80, c2)
        aim(cam, (0, 0, .24), (.46, -1, .08), 2.75 * 85 / 36); shoot(os.path.join(OUT, "full", "bo.webp"), 512)
