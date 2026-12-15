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
import bpy, bmesh
from mathutils import Vector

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


def box(lo, hi, col, edge=True):
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r['verts']; cen = (lo + hi) / 2; s = hi - lo
    for v in vs: v.co = Vector((cen.x + v.co.x * s.x, cen.y + v.co.y * s.y, cen.z + v.co.z * s.z))
    fs = {f for v in vs for f in v.link_faces}
    for f in fs:
        f.material_index = 0; f.smooth = False
        for l in f.loops: l[cl] = (*col, 1.0); l[uvl].uv = UV
    if not edge: return
    # a dark chamfer on every edge: a drawn ink line round the block, and the outline hull (pushed along the normals) closes
    # over the corners instead of splitting open there
    es = list({e for f in fs for e in f.edges})
    bv = bmesh.ops.bevel(bm, geom=es + vs, offset=.0042, offset_type='OFFSET', segments=1, profile=.5, affect='EDGES', clamp_overlap=True)
    for f in bv['faces']:
        f.material_index = 0; f.smooth = False
        for l in f.loops: l[cl] = (*INK, 1.0); l[uvl].uv = UV


G = .008   # the gap between blocks along the spine and between the rows
for gi, (a, b) in enumerate(GROUPS):
    for row, (z0, z1) in enumerate([(G / 2, YZ), (-YZ, -G / 2)]):
        box(Vector((a + G / 2, -YZ, z0)), Vector((b - G / 2, YZ, z1)), PAL[row][gi])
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
for f in bm.faces:
    if f.calc_center_median().x < -.47:
        h, l, s = hls(f)
        if s < .3 and l < .16:
            for lp in f.loops: lp[cl] = (*HULL, 1.0)
for f in bm.faces: f.smooth = False
bm.to_mesh(me); bm.free()
me.update()
print('ark faces', len(me.polygons), 'greebles', len(small), 'removed', len(small) - len(mid) + (len(mid) + 1) // 2)
lit = bpy.data.objects['ark-lit']; k = lit.scale.x / ob.scale.x; off = lit.location / ob.scale.x
bl = bmesh.new(); bl.from_mesh(lit.data)
inside = [f for f in bl.faces for c in [f.calc_center_median() * k + off] if abs(c.y) <= YZ + .01 and abs(c.z) <= YZ + .01 and GROUPS[0][0] - .01 <= c.x <= GROUPS[-1][1] + .01]
bmesh.ops.delete(bl, geom=inside, context='FACES'); bl.to_mesh(lit.data); bl.free(); print('container lights removed', len(inside))   # the containers' status lights sat on the old boxes
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_vertex_color='ACTIVE', export_yup=True)
