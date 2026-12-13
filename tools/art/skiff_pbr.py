# v5r16: give the hero skiff (models/ships/skiff.glb, a palette-coloured toy model) a real PBR surface, baked in Blender:
# panel seams (dark lines in the colour, a groove in the normal map, rougher in the seams), grime and wear in the roughness,
# orange trim decals along the wings and nose, ambient occlusion, and emissive engine rings (orange) at each pod's rear.
# One material, 1024 maps (base, ORM, normal, emissive). Export GLB, then meshopt + webp with tools/art/glb_pack.mjs.
# v5r27: hero detail for the close-ups (launch_c, the docking beat): real bevels on every hard edge (geometry, plus the Bevel
# shader in the normal bake), edge wear on convex edges (light worn metal, from Cycles pointiness), deeper panel seams with
# small decals (nose chevrons and a vent grille on the deck, hazard stripes and ID plates
# on the wings) and a teal emissive trim strip along the body's sides. Bakes at 2048, packed at 2048 (webp).
# v5r28: the hero pass finished (the review still saw flat wing slabs and plain black thrusters): wider three-segment bevels;
# on each wing top two panel grooves with a rivet row, plates in slightly different tones, a vent grille (recessed slots in a light
# frame) and an orange arrow decal; the thrusters get real geometry: raised gunmetal rib rings along each pod and its nozzle
# housing, and a glowing teal-white nozzle lip ring round each exhaust.
# v5r29: the solid flame cones of the toy model (PaletteMaterial007) are deleted: the burn is soft additive light in the game
# (cine3d.js / field3d.js attach it at the nozzles). One more layer of hull detail: a wide bevel on the nose's edges, a gunmetal
# canopy frame (a ring round the dome's rim and two ribs over it), and on each wing-tip pod a nav light on the outer side (red to
# port, green to starboard), a white strobe at the rear, an antenna and two small equipment boxes on top.
# The source is the original toy model: git show 1c9c560:public/models/ships/skiff.glb, decompressed with gltf-transform.
# /tmp/bpyenv/bin/python tools/art/skiff_pbr.py <decompressed skiff.glb> <out.glb>   (maps saved to /tmp/r29k/; then Q=84 node tools/art/glb_pack.mjs out.glb public/models/ships/skiff.glb 1536)
import bpy, sys, math, numpy as np
src, dst = sys.argv[-2], sys.argv[-1]
RES = 2048
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12   # v5r27: 2048 bakes; colour, roughness and emission need few samples (the bevel normal and AO take more)
ob = [o for o in sc.objects if o.type == 'MESH'][0]; me = ob.data
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
# v5r27: bevel every hard edge (two segments, a few mm at game scale), so the close-ups catch a highlight on each edge
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT')   # the import splits every hard edge: weld them so they can bevel
# v5r29: delete the flame cones, then bevel the nose wide (its sharp edges ahead of the canopy, four segments)
import bmesh
from mathutils import Matrix, Vector
FLM = [i for i, m in enumerate(me.materials) if m.name == 'PaletteMaterial007']; HUL = [i for i, m in enumerate(me.materials) if m.name == 'PaletteMaterial001']
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in FLM], context='FACES')
bm.edges.ensure_lookup_table()
ne = [e for e in bm.edges if all(v.co.x > .36 for v in e.verts) and len(e.link_faces) == 2 and all(f.material_index in HUL for f in e.link_faces) and e.calc_face_angle(0) > math.radians(30)]
print('nose edges', len(ne), flush=True)
if ne: bmesh.ops.bevel(bm, geom=ne + list({v for e in ne for v in e.verts}), offset=.03, segments=4, profile=.5, affect='EDGES', clamp_overlap=True)
bm.to_mesh(me); bm.free(); me.update()
bv = ob.modifiers.new('bevel', 'BEVEL'); bv.width = .013; bv.segments = 3; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(32)   # v5r28: wider, three segments (the wing edges read as soft highlights)
bv.harden_normals = True; bv.miter_outer = 'MITER_ARC'; bv.use_clamp_overlap = True
bpy.ops.object.modifier_apply(modifier='bevel')
me = ob.data; me.calc_loop_triangles(); print('tris after bevel', len(me.loop_triangles), flush=True)
# v5r28: thruster detail as geometry, in the mesh's own frame (pods along X at y = +-.894, z = -.0465; tube radius .097 from x -.04 to
# .46, the nozzle housing tapering .101 -> .088 over x -.04 .. -.22, the exhaust ring at x -.226, r ~.08)
import bmesh
def ring_mat(name, col, metal, rough, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = emit; b.inputs['Emission Strength'].default_value = es
    me.materials.append(m); return len(me.materials) - 1
RIB = ring_mat('rib', (.62, .64, .68, 1), .55, .3); LIP = ring_mat('lip', (.4, 1, .85, 1), 0, .3, (.3, 1, .82, 1), 2.2)   # the lip under the bake's emission ceiling, so it stays teal (not clipped to white)
bm = bmesh.new(); bm.from_mesh(me)
def torus(x, yc, zc, R, r, mi, nu=28, nv=6):
    vs = [[bm.verts.new((x + r * math.sin(b), yc + (R + r * math.cos(b)) * math.cos(a), zc + (R + r * math.cos(b)) * math.sin(a))) for b in [j * 2 * math.pi / nv for j in range(nv)]] for a in [i * 2 * math.pi / nu for i in range(nu)]]
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i][j], vs[(i + 1) % nu][j], vs[(i + 1) % nu][(j + 1) % nv], vs[i][(j + 1) % nv])); f.material_index = mi; f.smooth = True
for yc in (.894, -.894):
    for x in (.03, .12, .21):   # ribs along the pod, behind its front ring (light gunmetal on the black tube)
        torus(x, yc, -.0465, .097, .009, RIB)
    for x, R in ((-.08, .1005), (-.18, .0905)):   # ribs on the nozzle housing (it tapers)
        torus(x, yc, -.0465, R, .008, RIB)
    torus(-.229, yc, -.0465, .083, .012, LIP, 32, 8)   # the nozzle lip
# v5r29: the canopy frame (the dome is an ellipsoid at x .122, z .13, semi-axes .177 / .152 / .093) and the pod details
FRM = ring_mat('frame', (.34, .36, .4, 1), .7, .32); NVR = ring_mat('navR', (1, .2, .15, 1), 0, .4, (1, .12, .08, 1), 2.2)
NVG = ring_mat('navG', (.3, 1, .45, 1), 0, .4, (.2, 1, .35, 1), 2.2); STB = ring_mat('strobe', (1, 1, 1, 1), 0, .3, (1, .97, .9, 1), 2.6); GRB = ring_mat('greeb', (.5, .52, .56, 1), .5, .45)
def tube(pts, r, mi, nv=6, closed=False):   # a round tube along a polyline
    n = len(pts); rings = []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] if closed or i < n - 1 else p) - (pts[i - 1] if closed or i > 0 else p); t.normalize()
        u = t.orthogonal().normalized(); w = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(j * 2 * math.pi / nv) + w * math.sin(j * 2 * math.pi / nv)) * r) for j in range(nv)])
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(nv):
            f = bm.faces.new((A[j], B[j], B[(j + 1) % nv], A[(j + 1) % nv])); f.material_index = mi; f.smooth = True
def prim(fn, mi, **kw):
    r = fn(bm, **kw); vs = set(r['verts'])
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi; f.smooth = fn is bmesh.ops.create_uvsphere
DC, DA, DB, DH = Vector((.122, 0, .13)), .177, .152, .093
tube([DC + Vector((math.cos(a) * (DA + .006), math.sin(a) * (DB + .006), -.004)) for a in [i * 2 * math.pi / 40 for i in range(40)]], .013, FRM, 8, True)   # the rim ring
tube([DC + Vector((math.cos(a) * (DA + .004), 0, math.sin(a) * (DH + .004))) for a in [i * math.pi / 16 for i in range(17)]], .008, FRM)   # the spine rib, nose to tail
tube([DC + Vector((0, math.cos(a) * (DB + .004), math.sin(a) * (DH + .004))) for a in [i * math.pi / 14 for i in range(15)]], .008, FRM)   # the cross rib
for sg in (1, -1):
    yc, zc, pr = .894 * sg, -.0465, .097
    prim(bmesh.ops.create_uvsphere, NVR if sg > 0 else NVG, u_segments=12, v_segments=8, radius=.017, matrix=Matrix.Translation((.33, yc + sg * (pr + .004), zc)))   # nav light, outer side
    prim(bmesh.ops.create_uvsphere, STB, u_segments=10, v_segments=6, radius=.014, matrix=Matrix.Translation((-.02, yc, zc + pr + .008)))   # strobe, rear top
    prim(bmesh.ops.create_cone, GRB, cap_ends=True, segments=8, radius1=.006, radius2=.004, depth=.08, matrix=Matrix.Translation((.3, yc + sg * .035, zc + pr + .036)))   # antenna
    prim(bmesh.ops.create_uvsphere, STB, u_segments=8, v_segments=5, radius=.007, matrix=Matrix.Translation((.3, yc + sg * .035, zc + pr + .078)))
    for x0 in (.075, .165):   # equipment boxes between the ribs on the pod's top
        prim(bmesh.ops.create_cube, GRB, size=1, matrix=Matrix.Translation((x0, yc, zc + pr + .004)) @ Matrix.Diagonal((.04, .034, .016, 1)))
for sg in (1, -1):   # v5r29: a zero-area triangle where each cone's tip was, so the model's bounds (and so its centring and scale in the game) stay as before
    f = bm.faces.new([bm.verts.new((-.542, .894 * sg, -.05 + .01 * i)) for i in range(3)]); f.material_index = FRM
bm.to_mesh(me); bm.free(); me.update(); me.calc_loop_triangles(); print('tris with rings', len(me.loop_triangles), flush=True)
# a second UV set for the bake (the first one points into the 64x4 palette)
bake_uv = me.uv_layers.new(name='bake'); me.uv_layers.active = bake_uv
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.003, area_weight=0, correct_aspect=False, scale_to_bounds=False)
pass   # (pack_islands would squeeze the islands to the 64x4 palette's aspect; smart_project already packs them)
bpy.ops.object.mode_set(mode='OBJECT')
def add(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def math_(nt, op, a, b=None, v=None):
    n = add(nt, 'ShaderNodeMath', operation=op)
    for i, x in enumerate([a, b]):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]
def src_of(nt, sock):   # the output feeding an input, or None
    for l in nt.links:
        if l.to_socket == sock: return l.from_socket
    return None
def band(nt, x, lo, hi, soft=.006):   # 1 inside [lo,hi], smooth edges
    a = math_(nt, 'SMOOTH_MIN', x, x, None)
    s1 = add(nt, 'ShaderNodeMapRange'); s1.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, s1.inputs[0]); s1.inputs[1].default_value = lo - soft; s1.inputs[2].default_value = lo + soft
    s2 = add(nt, 'ShaderNodeMapRange'); s2.interpolation_type = 'SMOOTHSTEP'; nt.links.new(x, s2.inputs[0]); s2.inputs[1].default_value = hi + soft; s2.inputs[2].default_value = hi - soft
    return math_(nt, 'MULTIPLY', s1.outputs[0], s2.outputs[0])
EMIT_ORANGE = (1, .46, .12, 1)
for mi, m in enumerate(me.materials):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; name = m.name
    tc = add(nt, 'ShaderNodeTexCoord'); sep = add(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    geo = add(nt, 'ShaderNodeNewGeometry'); vt = add(nt, 'ShaderNodeVectorTransform', vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT'); nt.links.new(geo.outputs['Normal'], vt.inputs[0])
    nsep = add(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(vt.outputs[0], nsep.inputs[0])
    X, Y, Z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    # panel seams: a 3D grid (one line family per axis, faded where the surface faces along that axis)
    lines = None   # two families: big panels with deep seams, and a faint fine grid of plates inside them
    for KS, W, A in [((3.6, 2.8, 5.0), (.03, .012), 1.0), ((10, 8.5, 13), (.03, .015), .3)]:
        for ax, K, nax in [(X, KS[0], nsep.outputs['X']), (Y, KS[1], nsep.outputs['Y']), (Z, KS[2], nsep.outputs['Z'])]:
            f = math_(nt, 'FRACT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', ax, K), .37))
            d = math_(nt, 'MINIMUM', f, math_(nt, 'SUBTRACT', 1, f))
            ln = add(nt, 'ShaderNodeMapRange'); ln.interpolation_type = 'SMOOTHSTEP'; nt.links.new(d, ln.inputs[0]); ln.inputs[1].default_value = W[0]; ln.inputs[2].default_value = W[1]
            face = math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', nax), math_(nt, 'ABSOLUTE', nax)))
            l = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', ln.outputs[0], face), A)
            lines = l if lines is None else math_(nt, 'MAXIMUM', lines, l)
    WING = None
    if name == 'PaletteMaterial001':
        # v5r28: the wing plates (tops |y| .45-.8, x -.05-.45): two chordwise grooves and one spanwise, deep; a vent grille's slots
        ay0 = math_(nt, 'ABSOLUTE', Y); WING = math_(nt, 'MULTIPLY', band(nt, ay0, .44, .81, .01), band(nt, X, -.07, .47, .01))
        wl = None
        for c0, w0, axv in ((.25, .006, X), (.385, .005, X), (.71, .005, ay0)):
            g0 = math_(nt, 'MULTIPLY', band(nt, axv, c0 - w0, c0 + w0, .0025), WING); wl = g0 if wl is None else math_(nt, 'MAXIMUM', wl, g0)
        VENT = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, X, .275, .365, .002), band(nt, ay0, .585, .675, .002)), WING)
        slot = math_(nt, 'MULTIPLY', band(nt, math_(nt, 'FRACT', math_(nt, 'MULTIPLY', X, 110)), .28, .72, .06), math_(nt, 'MULTIPLY', band(nt, X, .282, .358, .002), band(nt, ay0, .595, .665, .002)))
        lines = math_(nt, 'MAXIMUM', lines, math_(nt, 'MAXIMUM', wl, math_(nt, 'MULTIPLY', slot, WING)))
    noi = add(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 7; noi.inputs['Detail'].default_value = 8; nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    scr = add(nt, 'ShaderNodeTexNoise'); scr.inputs['Scale'].default_value = 60; scr.inputs['Detail'].default_value = 2; nt.links.new(tc.outputs['Object'], scr.inputs['Vector'])
    emissive = b.inputs['Emission Strength'].default_value > 1.01 or (src_of(nt, b.inputs['Emission Color']) is not None and name in ('PaletteMaterial002', 'PaletteMaterial006', 'PaletteMaterial007', 'PaletteMaterial008', 'PaletteMaterial009'))
    glow = name in ('PaletteMaterial002', 'PaletteMaterial003', 'PaletteMaterial006', 'PaletteMaterial007', 'PaletteMaterial008', 'PaletteMaterial009', 'lip', 'navR', 'navG', 'strobe')
    bc = src_of(nt, b.inputs['Base Color'])
    if not glow:
        # colour: seams dark, a little grime
        g = add(nt, 'ShaderNodeMapRange'); nt.links.new(noi.outputs['Fac'], g.inputs[0]); g.inputs[1].default_value = .35; g.inputs[2].default_value = .7; g.inputs[3].default_value = .8; g.inputs[4].default_value = 1.04
        k = math_(nt, 'MULTIPLY', g.outputs[0], math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', lines, .78)))   # v5r27: deeper seams
        kc = add(nt, 'ShaderNodeCombineColor'); [nt.links.new(k, kc.inputs[i]) for i in range(3)]
        mul = add(nt, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); mul.inputs['Fac'].default_value = 1
        if bc: nt.links.new(bc, mul.inputs[1])
        else: mul.inputs[1].default_value = b.inputs['Base Color'].default_value
        nt.links.new(kc.outputs[0], mul.inputs[2]); col = mul.outputs[0]
        # orange trim decals on the hull: a stripe down each wing, a chevron band across the nose
        if name in ('PaletteMaterial001',):
            ay = math_(nt, 'ABSOLUTE', Y)
            s1 = math_(nt, 'MULTIPLY', band(nt, ay, .5, .57), band(nt, X, -.28, .45, .02))
            chev = math_(nt, 'ADD', X, math_(nt, 'MULTIPLY', ay, .55))
            s2 = math_(nt, 'MULTIPLY', band(nt, chev, .33, .37), band(nt, ay, 0, .42, .02))
            s = math_(nt, 'MINIMUM', math_(nt, 'MAXIMUM', s1, s2), 1)
            s = math_(nt, 'MULTIPLY', s, math_(nt, 'SUBTRACT', 1, math_(nt, 'MULTIPLY', lines, .7)))
            mx = add(nt, 'ShaderNodeMixRGB'); nt.links.new(s, mx.inputs['Fac']); nt.links.new(col, mx.inputs[1]); mx.inputs[2].default_value = (.98, .4, .08, 1); col = mx.outputs[0]
            # v5r27 decals. up: faces looking up (the deck and the wing tops)
            up = add(nt, 'ShaderNodeMapRange'); nt.links.new(nsep.outputs['Z'], up.inputs[0]); up.inputs[1].default_value = .6; up.inputs[2].default_value = .85; up = up.outputs[0]
            side = math_(nt, 'SUBTRACT', 1, math_(nt, 'ABSOLUTE', nsep.outputs['Z']))
            cur = [col]
            def put(m, c):   # paint colour c where the mask m is 1
                mx = add(nt, 'ShaderNodeMixRGB'); nt.links.new(m, mx.inputs['Fac']); nt.links.new(cur[0], mx.inputs[1]); mx.inputs[2].default_value = c; cur[0] = mx.outputs[0]
            # two white chevrons on the deck ahead of the canopy, pointing at the nose
            for x0 in (.335, .385):
                cv = math_(nt, 'SUBTRACT', X, math_(nt, 'MULTIPLY', ay, -.6))
                put(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, cv, x0, x0 + .022, .003), band(nt, ay, 0, .13, .004)), up), (.86, .88, .9, 1))
            # a vent grille on the rear deck: dark slots across the body
            sl = math_(nt, 'FRACT', math_(nt, 'MULTIPLY', Y, 38)); sl = band(nt, sl, .2, .7, .04)
            put(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', sl, math_(nt, 'MULTIPLY', band(nt, X, -.27, -.17, .004), band(nt, ay, 0, .2, .004))), up), (.03, .035, .04, 1))
            # hazard stripes on the wing tops by the pods (amber and near black, diagonal)
            hz = math_(nt, 'FRACT', math_(nt, 'MULTIPLY', math_(nt, 'ADD', X, ay), 16)); hzm = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, ay, .74, .82, .004), band(nt, X, -.2, .1, .004)), up)
            put(math_(nt, 'MULTIPLY', hzm, band(nt, hz, 0, .5, .03)), (.95, .62, .1, 1)); put(math_(nt, 'MULTIPLY', hzm, band(nt, hz, .5, 1, .03)), (.04, .04, .05, 1))
            # ID plates: a light plate on each wing top with two dark bars on it (reads as a hull number at a glance)
            pm = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, ay, .56, .68, .003), band(nt, X, .02, .2, .003)), up)
            put(pm, (.82, .84, .86, 1))
            for y0, y1 in ((.585, .605), (.625, .655)):
                put(math_(nt, 'MULTIPLY', pm, math_(nt, 'MULTIPLY', band(nt, ay, y0, y1, .002), band(nt, X, .05, .17, .002))), (.08, .09, .11, 1))
            # v5r28 wing decals: plates in slightly different tones (a cell noise on a coarse grid), a rivet row each side of the
            # x .25 groove, the vent's light frame and dark slots, and an orange arrow toward the nose by the tip
            wn = add(nt, 'ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'
            cel = add(nt, 'ShaderNodeCombineXYZ'); nt.links.new(math_(nt, 'FLOOR', math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', X, .25), 7.4)), cel.inputs[0]); nt.links.new(math_(nt, 'FLOOR', math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', ay, .71), 7.4)), cel.inputs[1]); nt.links.new(cel.outputs[0], wn.inputs['Vector'])
            tone = add(nt, 'ShaderNodeMixRGB', blend_type='MULTIPLY'); nt.links.new(math_(nt, 'MULTIPLY', WING, up), tone.inputs['Fac']); nt.links.new(cur[0], tone.inputs[1])
            tv = add(nt, 'ShaderNodeMapRange'); nt.links.new(wn.outputs['Value'], tv.inputs[0]); tv.inputs[3].default_value = .84; tv.inputs[4].default_value = 1.08
            tc3 = add(nt, 'ShaderNodeCombineColor'); [nt.links.new(tv.outputs[0], tc3.inputs[i]) for i in range(3)]; nt.links.new(tc3.outputs[0], tone.inputs[2]); cur[0] = tone.outputs[0]
            rv0 = math_(nt, 'MULTIPLY', band(nt, math_(nt, 'FRACT', math_(nt, 'MULTIPLY', ay, 36)), .38, .62, .05), math_(nt, 'MAXIMUM', band(nt, X, .231, .238, .0015), band(nt, X, .262, .269, .0015)))
            RIV = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', rv0, WING), up); put(RIV, (.78, .8, .84, 1))
            put(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', VENT, up), math_(nt, 'SUBTRACT', 1, slot)), (.62, .65, .7, 1))
            put(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', slot, WING), up), (.025, .03, .035, 1))
            arr = math_(nt, 'ADD', X, math_(nt, 'MULTIPLY', math_(nt, 'ABSOLUTE', math_(nt, 'SUBTRACT', ay, .755)), 1.3))   # apex toward the nose
            AR = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, arr, .425, .45, .003), band(nt, ay, .725, .785, .003)), math_(nt, 'MULTIPLY', WING, up)); put(AR, (.98, .45, .08, 1))
            col = cur[0]
            # v5r27: the teal trim strip along the body's sides (emissive), a thin line at mid-height on the side walls
            trim = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', band(nt, Z, -.014, .002, .003), math_(nt, 'GREATER_THAN', side, .55)), band(nt, ay, 0, .5, .01))
            put2 = add(nt, 'ShaderNodeMixRGB'); nt.links.new(trim, put2.inputs['Fac']); nt.links.new(col, put2.inputs[1]); put2.inputs[2].default_value = (.35, 1, .9, 1); col = put2.outputs[0]
            em = add(nt, 'ShaderNodeMixRGB'); nt.links.new(trim, em.inputs['Fac']); em.inputs[2].default_value = (.3, 1, .88, 1)
            es0 = src_of(nt, b.inputs['Emission Color'])
            if es0: nt.links.new(es0, em.inputs[1])
            else: em.inputs[1].default_value = b.inputs['Emission Color'].default_value
            nt.links.new(em.outputs[0], b.inputs['Emission Color']); nt.links.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', trim, 3), b.inputs['Emission Strength'].default_value), b.inputs['Emission Strength'])
        # v5r27: edge wear: convex edges (Cycles pointiness) toward light bare metal
        geo2 = add(nt, 'ShaderNodeNewGeometry'); ew = add(nt, 'ShaderNodeMapRange'); nt.links.new(geo2.outputs['Pointiness'], ew.inputs[0]); ew.inputs[1].default_value = .53; ew.inputs[2].default_value = .62
        ewm = math_(nt, 'MULTIPLY', ew.outputs[0], .55)
        mw = add(nt, 'ShaderNodeMixRGB'); nt.links.new(ewm, mw.inputs['Fac']); nt.links.new(col, mw.inputs[1]); mw.inputs[2].default_value = (.72, .74, .78, 1); col = mw.outputs[0]
        nt.links.new(col, b.inputs['Base Color'])
        # roughness: base, grime, seams rougher, fine scratches
        rsrc = src_of(nt, b.inputs['Roughness']); rv = b.inputs['Roughness'].default_value
        r = math_(nt, 'ADD', math_(nt, 'MULTIPLY', noi.outputs['Fac'], .22), math_(nt, 'ADD', math_(nt, 'MULTIPLY', lines, .25), math_(nt, 'MULTIPLY', scr.outputs['Fac'], .12)))
        base_r = rsrc if rsrc else rv
        r = math_(nt, 'MINIMUM', math_(nt, 'ADD', math_(nt, 'MULTIPLY', base_r, .7), math_(nt, 'SUBTRACT', r, .12)), 1)
        nt.links.new(r, b.inputs['Roughness'])
    # bump: seams as grooves, scratches as fine relief
    h = math_(nt, 'SUBTRACT', math_(nt, 'SUBTRACT', 1, lines), math_(nt, 'MULTIPLY', scr.outputs['Fac'], .06))
    if WING is not None:   # v5r28: the rivets stand up, the vent is set into the plate
        h = math_(nt, 'ADD', math_(nt, 'SUBTRACT', h, math_(nt, 'MULTIPLY', VENT, .35)), math_(nt, 'MULTIPLY', RIV, .5))
    bm = add(nt, 'ShaderNodeBump'); bm.inputs['Strength'].default_value = 0 if glow else .9; bm.inputs['Distance'].default_value = .006; nt.links.new(h, bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal'])
    bvn = add(nt, 'ShaderNodeBevel'); bvn.samples = 8; bvn.inputs['Radius'].default_value = .014; nt.links.new(bvn.outputs[0], bm.inputs['Normal'])   # v5r27: rounded edges in the normal bake too
    # emissive engine rings: the nozzle ring turns orange-hot, and a second ring glows on each pod's rear section
    if name == 'PaletteMaterial006':
        b.inputs['Emission Color'].default_value = EMIT_ORANGE; b.inputs['Base Color'].default_value = (.5, .16, .04, 1); b.inputs['Emission Strength'].default_value = 1.1   # v5r29: 5 -> 1.1 on a dark base: with no cone over it the nozzle face read as a white disc; now a deep orange glow (the flame sprites carry the light)
        for l in list(nt.links):
            if l.to_socket in (b.inputs['Emission Color'], b.inputs['Base Color']): nt.links.remove(l)
    if name == 'PaletteMaterial005':
        ring = band(nt, X, -.17, -.125, .004); b.inputs['Emission Color'].default_value = EMIT_ORANGE; nt.links.new(math_(nt, 'MULTIPLY', ring, 5), b.inputs['Emission Strength'])
    if name == 'PaletteMaterial007':   # the flame cones: dimmer, so they never blow out
        s = b.inputs['Emission Strength'].default_value; b.inputs['Emission Strength'].default_value = min(s, 1.0)
# ---- bake: colour, roughness, metallic, AO, normal, emission into the bake UVs
def img(name, float_=False, col=True):
    im = bpy.data.images.new(name, RES, RES, alpha=False, float_buffer=float_); im.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; return im
def target(im):
    for m in me.materials:
        nt = m.node_tree; n = nt.nodes.get('__bake') or add(nt, 'ShaderNodeTexImage', name='__bake')
        n.image = im; uvn = nt.nodes.get('__bakeuv') or add(nt, 'ShaderNodeUVMap', name='__bakeuv'); uvn.uv_map = 'bake'; nt.links.new(uvn.outputs[0], n.inputs[0])
        nt.nodes.active = n
def bake(t, im, **kw):
    print('bake', t, flush=True); target(im); bpy.ops.object.bake(type=t, margin=8, uv_layer='bake', **kw)
IM = {k: img(k, k == 'emit', k in ('base', 'emit')) for k in ('base', 'rough', 'metal', 'ao', 'normal', 'emit')}
bake('DIFFUSE', IM['base'], pass_filter={'COLOR'})
bake('ROUGHNESS', IM['rough'])
sc.cycles.samples = 32; bake('NORMAL', IM['normal'], normal_space='TANGENT'); sc.cycles.samples = 12
bake('EMIT', IM['emit'])
sc.cycles.samples = 48; bake('AO', IM['ao']); sc.cycles.samples = 12
# metallic: route Metallic into an emission shader and bake that
for m in me.materials:
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    e = add(nt, 'ShaderNodeEmission', name='__metal'); s = src_of(nt, b.inputs['Metallic'])
    if s: nt.links.new(s, e.inputs['Color'])
    else: v = b.inputs['Metallic'].default_value; e.inputs['Color'].default_value = (v, v, v, 1)
    nt.links.new(e.outputs[0], out.inputs['Surface'])
bake('EMIT', IM['metal'])
px = lambda im: np.array(im.pixels[:], np.float32).reshape(RES, RES, 4)
emit = px(IM['emit']); es = float(max(1.0, emit[..., :3].max())); print('emission max', es)
emit[..., :3] /= es; IM['emit'].pixels = emit.ravel(); IM['emit'].update()
orm = np.ones((RES, RES, 4), np.float32); orm[..., 0] = .35 + .65 * px(IM['ao'])[..., 0]; orm[..., 1] = px(IM['rough'])[..., 0]; orm[..., 2] = px(IM['metal'])[..., 0]
IMorm = img('orm', False, False); IMorm.pixels = orm.ravel(); IMorm.update()
# ---- one clean material on the bake UVs
M = bpy.data.materials.new('skiff'); M.use_nodes = True; nt = M.node_tree; b = nt.nodes['Principled BSDF']
def tex(im, col):
    n = add(nt, 'ShaderNodeTexImage'); n.image = im; return n   # (setting the colour space again would reload the generated image blank)
tb = tex(IM['base'], True); nt.links.new(tb.outputs['Color'], b.inputs['Base Color'])
to = tex(IMorm, False); so = add(nt, 'ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], so.inputs[0]); nt.links.new(so.outputs['Green'], b.inputs['Roughness']); nt.links.new(so.outputs['Blue'], b.inputs['Metallic'])
# glTF exporter picks up occlusion from a glTF Material Output group named "glTF Material Output"
try:
    gm = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); gm.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gn = add(nt, 'ShaderNodeGroup'); gn.node_tree = gm; nt.links.new(so.outputs['Red'], gn.inputs['Occlusion'])
except Exception as e: print('no occlusion socket', e)
tn = tex(IM['normal'], False); nm = add(nt, 'ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
te = tex(IM['emit'], True); nt.links.new(te.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = es
me.materials.clear(); me.materials.append(M)
for p in me.polygons: p.material_index = 0
me.uv_layers.remove(me.uv_layers[0]); me.uv_layers['bake'].name = 'UVMap'
for k, im in list(IM.items()) + [('orm', IMorm)]:
    im.filepath_raw = '/tmp/r29k/skiff_' + k + '.png'; im.file_format = 'PNG'; im.save()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='WEBP', export_materials='EXPORT', use_selection=False, export_yup=True)
print('done', es)
