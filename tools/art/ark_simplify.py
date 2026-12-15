# v5r37: a simpler ark for the close cinematic views (launch, ret_earth, ret_dock), own Blender work on the Meshy model.
#  * the ~24 small ridged containers between the nose and the habitat ring are replaced by six large flat-colour blocks
#    (three along the spine, a top and a bottom row), with a dark spine core showing in the gaps between them;
#  * on the nose (command hull) the small greebles go (all parts under ~3.5% of the hull's length, every other one up to 6%;
#    the antennas and the dish on the bridge roof are kept) and the dark grime/greeble faces that stay are painted the light hull grey, so the nose cone
#    reads as two flat greys and its panels;
#  * the result is welded and flat-shaded like the source; the containers keep using the vertex paint (the toon pass in
#    cine3d.js snaps it to the flat container colours) and sample a flat light patch of the hull texture.
# The source is the Meshy ark as it was before this pass, kept in art-src/ark/ark-meshy-src.glb.
# Blender 5.3 (bpy). The source GLB is meshopt-compressed, which this bpy build cannot read, so it is decoded first:
#   node /tmp/gt/dec.mjs <dir with ark-meshy-src.glb> <out dir>            (gltf-transform dequantize, meshopt dropped)
#   /tmp/bpyenv/bin/python tools/art/ark_simplify.py <decoded ark-meshy.glb> <out.glb>
#   node tools/art/glb_pack.mjs <out.glb> public/models/ark/ark-meshy.glb 1024        (meshopt + webp, as before)
import sys, colorsys
import math
import bpy, bmesh
from mathutils import Vector, Matrix

SRC, OUT = sys.argv[-2], sys.argv[-1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = bpy.data.objects['ark-hull']; me = ob.data
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
cl = bm.loops.layers.color.get('Color') or bm.loops.layers.float_color.get('Color')
uvl = bm.loops.layers.uv.active


def hls(f):
    c = [0, 0, 0]
    for l in f.loops:
        for i in range(3): c[i] += l[cl][i]
    n = len(f.loops); return colorsys.rgb_to_hls(*(x / n for x in c))


def parts():
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); comp = []
        while st:
            a = st.pop(); comp.append(a)
            for e in a.edges:
                for b in e.link_faces:
                    if b.index not in seen: seen.add(b.index); st.append(b)
        out.append(comp)
    return out


def bbox(fs):
    vs = [v.co for f in fs for v in f.verts]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return lo, hi


bm.faces.ensure_lookup_table()
# ---- the containers: three groups along the spine (local x), each a top and a bottom block
GROUPS = [(-.447, -.265), (-.232, -.051), (-.018, .168)]
YZ = .126
dead = set()
for f in bm.faces:
    c = f.calc_center_median()
    if abs(c.y) <= YZ + .004 and abs(c.z) <= YZ + .004 and any(a - .006 <= c.x <= b + .006 for a, b in GROUPS): dead.add(f)
bmesh.ops.delete(bm, geom=list(dead), context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# linear vertex paint the toon pass snaps to its flat container colours (see PAINT in cine3d.js)
ORANGE, TEAL, BLUE, RUST, SPINE, INK = (.75, .2, .03), (.03, .36, .3), (.05, .16, .48), (.42, .09, .03), (.02, .022, .028), (.012, .014, .02)
PAL = [[ORANGE, TEAL, BLUE], [TEAL, RUST, ORANGE]]   # top row, bottom row (per group along the spine)
UV = (.125, .127)   # a flat, light patch of the hull texture (tools/art/ark_toon_tex.py's tone 1.0 area; Blender's v is flipped)


def paint(fs, col):
    for f in fs:
        f.material_index = 0; f.smooth = False
        for l in f.loops: l[cl] = (*col, 1.0); l[uvl].uv = UV


def box(lo, hi, col, edge=True):
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r['verts']; cen = (lo + hi) / 2; s = hi - lo
    for v in vs: v.co = Vector((cen.x + v.co.x * s.x, cen.y + v.co.y * s.y, cen.z + v.co.z * s.z))
    fs = {f for v in vs for f in v.link_faces}
    paint(fs, col)
    if not edge: return
    # v5r38: a real bevel (two facets in the block's own colour, so the toon light picks out a lit edge) instead of the thin dark
    # chamfer; the outline hull (pushed along the normals) closes over the rounded corners
    es = list({e for f in fs for e in f.edges})
    bv = bmesh.ops.bevel(bm, geom=es + vs, offset=.0085, offset_type='OFFSET', segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    paint(bv['faces'], col)


G = .008   # the gap between blocks along the spine and between the rows
STRAP = (.56, .56, .58)   # v5r38: one light cargo strap round each block (a third of the way along it), so it reads as cargo, not a placeholder
for gi, (a, b) in enumerate(GROUPS):
    for row, (z0, z1) in enumerate([(G / 2, YZ), (-YZ, -G / 2)]):
        box(Vector((a + G / 2, -YZ, z0)), Vector((b - G / 2, YZ, z1)), PAL[row][gi])
        sx = a + G / 2 + (b - a - G) * (.3 if (gi + row) % 2 else .66); o = .0022
        box(Vector((sx - .009, -YZ - o, z0 if row == 0 else z0 - o)), Vector((sx + .009, YZ + o, z1 + o if row == 0 else z1)), STRAP, False)
box(Vector((GROUPS[0][0], -YZ + .02, -.03)), Vector((GROUPS[-1][1], YZ - .02, .03)), SPINE, False)   # the dark core seen in the gaps

# ---- the nose: every other small greeble goes; dark grime faces that stay take the light hull grey
P = parts(); small = []
for p in P:
    lo, hi = bbox(p); sz = max(hi - lo)
    if hi.x < -.47 and sz < .06 and lo.z < .1: small.append(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2, sz, p))
small.sort(key=lambda t: (round(t[0], 3), round(t[1], 3), round(t[2], 3)))
mid = [t for t in small if t[3] >= .035]
gone = [f for t in small if t[3] < .035 for f in t[4]] + [f for i, t in enumerate(mid) if i % 2 == 0 for f in t[4]]
bmesh.ops.delete(bm, geom=gone, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
HULL = (.5, .5, .52)
# v5r38: every grey face of the nose (not only the dark grime) takes the one light hull grey, so the toon light reads it as two
# flat greys (lit and shadow) instead of the Meshy paint's light/dark mosaic; orange trims and other saturated paint stay
for f in bm.faces:
    if f.calc_center_median().x < GROUPS[0][0] - .002:
        h, l, s = hls(f)
        if s < .3:
            for lp in f.loops: lp[cl] = (*HULL, 1.0)

# ---- v5r38: ink panel lines on the nose: thin bands cut into the hull (bisected on both sides) and painted ink
LW = .0024   # half width (local units): ~2 px at the launch size, ~6 px in the close return views
LINES = [((1, 0, 0), -.85, None), ((1, 0, 0), -.56, None), ((1, 0, 0), -.70, (.035, 9)), ((0, 0, 1), .035, None)]   # (normal, offset, z range)
for nrm, c, zr in LINES:
    n = Vector(nrm)
    for d in (c - LW, c + LW):
        nose = [f for f in bm.faces if f.calc_center_median().x < -.475 and f.calc_center_median().x > -.985]
        g = list({v for f in nose for v in f.verts}) + list({e for f in nose for e in f.edges}) + nose
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * d, plane_no=n, dist=1e-6)
    for f in bm.faces:
        m = f.calc_center_median()
        if not (-.985 < m.x < -.475) or abs(m.dot(n) - c) > LW: continue
        if zr and not (zr[0] < m.z < zr[1]): continue
        if n.z and not (-.95 < m.x < -.5): continue
        h, l, s_ = hls(f)
        if s_ < .3: paint([f], INK)

# ---- v5r38: the tail (habitat drum, ring, engine section) rebuilt as a few simple solids to match the blocks: a thick orange ring
# on four spokes, light grey drums with one orange band, a dark spine and two light nozzles (where cine3d.js puts the flames)
for f in bm.faces: f.smooth = False   # the Meshy hull stays flat-shaded (only the new ring and drums below are smooth)
tail = [f for f in bm.faces if f.calc_center_median().x > GROUPS[-1][1] + .004]
bmesh.ops.delete(bm, geom=tail, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
LIGHT, DARK = (.52, .53, .56), (.09, .095, .11)


def solid(r, smooth=False):
    fs = {f for v in r['verts'] for f in v.link_faces}; paint(fs, COL[0])
    if smooth:
        for f in fs: f.normal_update(); f.smooth = abs(f.normal.x) < .5   # the drum's sides smooth, its end caps flat


def cyl(x0, x1, r0, col, r1=None, y=0, z=0, seg=28):
    COL[0] = col
    m = Matrix.Translation(((x0 + x1) / 2, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    solid(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0, radius2=r0 if r1 is None else r1, depth=x1 - x0, matrix=m), True)


def torus(xc, R, r, col, n=56, k=14):
    vs = [[bm.verts.new((xc + r * math.sin(b), (R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a))) for b in (2 * math.pi * j / k for j in range(k))] for a in (2 * math.pi * i / n for i in range(n))]
    fs = [bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % k], vs[i][(j + 1) % k])) for i in range(n) for j in range(k)]
    paint(fs, col)
    for f in fs: f.smooth = True   # smooth normals: the toon light draws one clean lit band round the ring, not a stepped facet per segment


def spoke(xc, a, r0, r1, col):
    COL[0] = col
    m = Matrix.Translation((xc, 0, 0)) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation((0, (r0 + r1) / 2, 0)) @ Matrix.Diagonal((.03, r1 - r0, .026, 1))
    solid(bmesh.ops.create_cube(bm, size=1.0, matrix=m))


COL = [LIGHT]
X0 = GROUPS[-1][1]
cyl(X0 - .004, .9, .04, DARK)                                   # spine
cyl(.225, .405, .105, LIGHT); cyl(.305, .327, .11, ORANGE)       # habitat drum and its band
RC, RR, Rr = .5, .262, .047
torus(RC, RR, Rr, ORANGE)                                       # the ring
cyl(RC - .045, RC + .045, .074, LIGHT)                          # hub
for i in range(4): spoke(RC, math.pi / 4 + i * math.pi / 2, .07, RR - Rr * .6, LIGHT)
cyl(.73, .865, .1, LIGHT); cyl(.785, .807, .105, ORANGE)        # engine section and its band
for sg in (1, -1): cyl(.865, 1.0, .032, LIGHT, r1=.056, y=sg * .033, z=sg * .067, seg=24)   # nozzles under the two flames
bm.to_mesh(me); bm.free()
me.update()
print('ark faces', len(me.polygons), 'greebles', len(small), 'removed', len(small) - len(mid) + (len(mid) + 1) // 2)
lit = bpy.data.objects['ark-lit']; k = lit.scale.x / ob.scale.x; off = lit.location / ob.scale.x
bl = bmesh.new(); bl.from_mesh(lit.data)
inside = [f for f in bl.faces for c in [f.calc_center_median() * k + off] if abs(c.y) <= YZ + .01 and abs(c.z) <= YZ + .01 and GROUPS[0][0] - .01 <= c.x <= GROUPS[-1][1] + .01]
inside += [f for f in bl.faces if (f.calc_center_median() * k + off).x > X0 + .004 and f not in inside]   # v5r38: and the old tail's window lights
bmesh.ops.delete(bl, geom=inside, context='FACES'); bl.to_mesh(lit.data); bl.free(); print('container lights removed', len(inside))   # the containers' status lights sat on the old boxes
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_vertex_color='ACTIVE', export_yup=True)
