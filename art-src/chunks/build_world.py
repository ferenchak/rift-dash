"""Rift Dash street chunks, one per world. Headless:
    WORLD=emberlight blender -b --python build_world.py
Blender coords: X right, Y = down the track (glTF -Z), Z up. Chunk spans Y 0..32 and tiles end to end.
Needs ./rift-dash (game repo), ./polyhaven and ./polyhaven_models (fetch_polyhaven.py).
"""
import functools, builtins
print = functools.partial(builtins.print, flush=True)
import bpy, bmesh, os, math, time, random
import numpy as np
from mathutils import Vector, Matrix

WORLD = os.environ.get('WORLD', 'emberlight')
ROOT = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(ROOT, 'rift-dash', 'public', 'models', 'props')
PH = os.path.join(ROOT, 'polyhaven')
PHM = os.path.join(ROOT, 'polyhaven_models')
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)
LEN = 32.0
PLAT_H = 0.6
SL_TOP = 0.18
LANES = (-2.5, 0.0, 2.5)
LM_RES = 2048
LM_SAMPLES = int(os.environ.get('LM_SAMPLES', 96))
MAX_GLB = 6_000_000
T0 = time.time()
random.seed(hash(WORLD) & 0xffff)
np.random.seed(hash(WORLD) & 0xffff)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'  # Metal hangs in -b mode on this Mac
coll = scene.collection

# ============================================================== world configs
W = {
    'emberlight': dict(
        tex=dict(platform=('cobblestone_floor_03', 2.4, 0, (1, 1, 1)), ballast=('gravel_stones', 2.0, 0, (0.42, 0.40, 0.39)),
                 rail=('rusty_metal_02', 1.0, 0.55, (1, 1, 1)), sleeper=('weathered_planks', 2.0, 0, (0.55, 0.5, 0.46)),
                 parapet=('medieval_blocks_02', 1.5, 0, (0.9, 0.88, 0.86)), cloth=('velour_velvet', 1.0, 0, (0.55, 0.06, 0.04)),
                 deck=('weathered_planks', 2.0, 0, (0.6, 0.55, 0.5))),
        sky=(0.012, 0.02, 0.04), fog=((0.025, 0.03, 0.05), 30, 90), exposure=0.8),
    'shardfall': dict(
        tex=dict(platform=('granite_tile_02', 2.0, 0, (0.95, 0.97, 1.0)), ballast=('rocky_gravel', 2.0, 0, (0.45, 0.48, 0.5)),
                 rail=('metal_plate_02', 1.0, 0.85, (0.8, 0.85, 0.9)), sleeper=('brushed_concrete', 2.0, 0, (0.7, 0.72, 0.75)),
                 parapet=('castle_brick_02_white', 2.0, 0, (0.9, 0.95, 1.0)), cloth=('velour_velvet', 1.0, 0, (0.05, 0.35, 0.4)),
                 rib=('marble_01', 2.0, 0, (0.9, 0.95, 1.0))),
        sky=(0.008, 0.025, 0.032), fog=((0.035, 0.1, 0.12), 12, 60), exposure=0.55),
    'undergear': dict(
        tex=dict(platform=('red_brick_floor', 2.0, 0, (0.8, 0.75, 0.7)), ballast=('gravel_floor_03', 2.0, 0, (0.35, 0.33, 0.32)),
                 rail=('rusty_metal_05', 1.0, 0.6, (1, 1, 1)), sleeper=('rusty_metal_sheet', 2.0, 0.7, (0.6, 0.55, 0.5)),
                 parapet=('medieval_red_brick', 2.0, 0, (0.85, 0.8, 0.78)), wall=('dark_brick_wall', 2.0, 0, (0.8, 0.75, 0.72)),
                 pipe=('green_metal_rust', 1.0, 0.6, (1, 1, 1))),
        sky=(0.002, 0.002, 0.003), fog=((0.12, 0.05, 0.02), 14, 50), exposure=0.4),
    'hollow': dict(
        tex=dict(platform=('slate_floor_02', 2.0, 0, (0.75, 0.78, 0.85)), ballast=('dark_rock', 2.0, 0, (0.4, 0.42, 0.46)),
                 rail=('rusty_metal_03', 1.0, 0.6, (0.8, 0.85, 0.9)), sleeper=('dark_wooden_planks', 2.0, 0, (0.6, 0.6, 0.65)),
                 parapet=('castle_wall_slates', 2.0, 0, (0.8, 0.85, 0.95)), ruin=('castle_brick_07', 2.0, 0, (0.55, 0.6, 0.7)),
                 rock=('dark_rock', 4.0, 0, (0.5, 0.52, 0.58))),
        sky=(0.002, 0.005, 0.009), fog=((0.006, 0.022, 0.03), 20, 80), exposure=0.6),
}[WORLD]
HERO = {'platform', 'ballast', 'parapet'}  # 2K diffuse (rails are 7 cm wide: 1K is plenty)


# ============================================================== helpers
def link(nt, a, b): nt.links.new(a, b)


def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    link(nt, b.outputs[0], out.inputs['Surface'])
    return m, nt, b


def mix_mul(nt, src, rgb):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'
    m.inputs['Factor'].default_value = 1.0
    link(nt, src, m.inputs[6]); m.inputs[7].default_value = (*rgb, 1)
    return m.outputs[2]


def seamless_tile(t):  # metres per repeat that divides the chunk length exactly
    return LEN / max(1, round(LEN / t))


def ph_material(role):
    aid, tile, metal, tint = W['tex'][role]
    m, nt, b = new_mat(f'{WORLD}_{role}')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    def tex(name, cs, maxres):
        p = os.path.join(PH, aid, name + '.jpg')
        key = f'{aid}_{name}'
        img = bpy.data.images.get(key)
        if img is None:
            img = bpy.data.images.load(p); img.name = key; img.colorspace_settings.name = cs
            if img.size[0] > maxres: img.scale(maxres, maxres)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        link(nt, uvn.outputs[0], t.inputs['Vector']); return t
    d = tex('diff', 'sRGB', 2048 if role in HERO else 1024)
    col = d.outputs['Color']
    if tuple(tint) != (1, 1, 1): col = mix_mul(nt, col, tint)
    link(nt, col, b.inputs['Base Color'])
    r = tex('rough', 'Non-Color', 1024)
    sr = nt.nodes.new('ShaderNodeSeparateColor'); link(nt, r.outputs['Color'], sr.inputs[0])
    link(nt, sr.outputs['Green'], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = metal
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'
    link(nt, tex('nor', 'Non-Color', 1024).outputs['Color'], nm.inputs['Color'])
    link(nt, nm.outputs[0], b.inputs['Normal'])
    m['tile'] = seamless_tile(tile)
    return m


def flat_material(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    m['tile'] = 2.0
    return m


def box_uv(obj, tile=None):
    """World-space box projection into UV0; tile divides LEN so ends match."""
    me = obj.data
    if tile is None:
        tile = me.materials[0].get('tile', 2.0) if me.materials else 2.0
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    mw = obj.matrix_world; r = mw.to_3x3()
    for f in bm.faces:
        n = r @ f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = mw @ l.vert.co
            u, v = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
            l[uvl].uv = (u / tile, v / tile)
    bm.to_mesh(me); bm.free()
    me.uv_layers[0].name = 'UVMap'


def new_obj(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def bevel(o, width, segs=2, angle=30):
    mod = o.modifiers.new('bv', 'BEVEL'); mod.width = width; mod.segments = segs
    mod.limit_method = 'ANGLE'; mod.angle_limit = math.radians(angle); mod.harden_normals = False
    apply_mods(o)


def apply_mods(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)


def box(name, c, s, mat, bev=0.02, segs=2, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    o = new_obj(name, bm, mat); o.location = c; o.rotation_euler = rot
    apply_xf(o)
    if bev: bevel(o, min(bev, min(s) * 0.45), segs)
    return o


def apply_xf(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def join(objs, name):
    objs = [o for o in objs if o]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o


def rounded_rect(x0, z0, x1, z1, r, segs=2, corners=(1, 1, 1, 1)):
    """Clockwise (x,z) outline with bevelled corners: bl, tl, tr, br."""
    pts = []
    cs = [((x0, z0), (x0 + r, z0 + r), math.pi, 1.5 * math.pi),        # bottom-left
          ((x0, z1), (x0 + r, z1 - r), 0.5 * math.pi, math.pi),        # top-left
          ((x1, z1), (x1 - r, z1 - r), 0.0, 0.5 * math.pi),            # top-right
          ((x1, z0), (x1 - r, z0 + r), 1.5 * math.pi, 2 * math.pi)]    # bottom-right
    order = [0, 1, 2, 3]
    for k in order:
        corner, cen, a0, a1 = cs[k]
        if not corners[k] or r <= 0: pts.append(corner); continue
        # clockwise traversal: bl goes a1->a0 reversed etc.
        angs = [a1 - (a1 - a0) * i / segs for i in range(segs + 1)] if k in (0,) else None
        if k == 0: angs = [math.pi + (0.5 * math.pi) * (1 - i / segs) for i in range(segs + 1)]   # 1.5pi -> pi
        if k == 1: angs = [math.pi - (0.5 * math.pi) * i / segs for i in range(segs + 1)]         # pi -> 0.5pi
        if k == 2: angs = [0.5 * math.pi - (0.5 * math.pi) * i / segs for i in range(segs + 1)]   # 0.5pi -> 0
        if k == 3: angs = [-(0.5 * math.pi) * i / segs for i in range(segs + 1)]                  # 0 -> -0.5pi
        for a in angs: pts.append((cen[0] + r * math.cos(a), cen[1] + r * math.sin(a)))
    return pts


def extrude_y(name, pts, mat, x0=0.0, z0=0.0, y0=0.0, y1=LEN, closed=True, caps=False, smooth=False, flip=False):
    """Extrude an (x,z) outline along +Y. No end caps by default so chunks butt seamlessly."""
    if closed:
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area > 0: pts = list(reversed(pts))   # clockwise -> outward normals
    if flip: pts = list(reversed(pts))
    bm = bmesh.new()
    a = [bm.verts.new((x0 + x, y0, z0 + z)) for x, z in pts]
    b = [bm.verts.new((x0 + x, y1, z0 + z)) for x, z in pts]
    n = len(pts)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i])); f.smooth = smooth
    if caps and closed:
        bm.faces.new(list(reversed(a))); bm.faces.new(b)
    return new_obj(name, bm, mat)


def extrude_x(name, pts_yz, mat, x0, x1, smooth=False):
    """Extrude a closed (y,z) outline along +X (for things crossing the track)."""
    area = sum(pts_yz[i][0] * pts_yz[(i + 1) % len(pts_yz)][1] - pts_yz[(i + 1) % len(pts_yz)][0] * pts_yz[i][1] for i in range(len(pts_yz)))
    if area < 0: pts_yz = list(reversed(pts_yz))
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in pts_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in pts_yz]
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n; f = bm.faces.new((a[i], a[j], b[j], b[i])); f.smooth = smooth
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm, mat)


def arch_band(name, cx, cz, r_in, r_out, a0, a1, y0, y1, mat, segs=24):
    """Arch ring sector in the X-Z plane (angles in degrees, 0 = +X), extruded y0..y1, closed."""
    outer = [(cx + r_out * math.cos(math.radians(a0 + (a1 - a0) * i / segs)), cz + r_out * math.sin(math.radians(a0 + (a1 - a0) * i / segs))) for i in range(segs + 1)]
    inner = [(cx + r_in * math.cos(math.radians(a1 - (a1 - a0) * i / segs)), cz + r_in * math.sin(math.radians(a1 - (a1 - a0) * i / segs))) for i in range(segs + 1)]
    o = extrude_y(name, outer + inner, mat, y0=y0, y1=y1, caps=True)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    bevel(o, 0.03, 2, 35)
    return o


def cylinder_y(name, x, z, r, mat, segs=16, y0=0.0, y1=LEN):
    pts = [(r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    return extrude_y(name, pts, mat, x0=x, z0=z, y0=y0, y1=y1, smooth=True)


def catenary(name, p0, p1, sag, radius, mat, n=24):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 1; cu.resolution_u = 1
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    pts = []
    for i in range(n):
        t = i / (n - 1)
        p = Vector(p0).lerp(Vector(p1), t); p.z -= sag * 4 * t * (1 - t)
        sp.points[i].co = (*p, 1); pts.append(p.copy())
    o = bpy.data.objects.new(name, cu); coll.objects.link(o)
    o.data.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    return o, pts


# ============================================================== materials
mats = {k: ph_material(k) for k in W['tex']}
iron = mats.get('rail')
puddle_mat = flat_material(f'{WORLD}_puddle', (0.015, 0.018, 0.022), rough=0.04)
glow_warm = flat_material(f'{WORLD}_glow_warm', (1.0, 0.6, 0.25), emit=(1.0, 0.55, 0.2), emit_strength=12)
glow_cool = flat_material(f'{WORLD}_glow_cool', (0.4, 1.0, 1.0), emit=(0.25, 0.95, 1.0), emit_strength=10)


def make_lava_image():
    n = 512
    rng = np.random.default_rng(3)
    acc = np.zeros((n, n), np.float32)
    for oc, amp in ((8, 1.0), (16, 0.5), (32, 0.25), (64, 0.12)):
        g = rng.random((oc, oc)).astype(np.float32)
        g = np.kron(g, np.ones((n // oc, n // oc), np.float32))
        k = n // oc
        for ax in (0, 1):  # cheap smoothing, wraps -> tileable
            g = sum(np.roll(g, s, axis=ax) for s in range(-k // 2, k // 2)) / k
        acc += g * amp
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    crust = np.clip((acc - 0.45) * 4, 0, 1)
    col = np.stack([1.0 - 0.85 * crust, 0.35 * (1 - crust) + 0.02, 0.03 * (1 - crust), np.ones_like(acc)], -1)
    img = bpy.data.images.new(f'{WORLD}_lava', n, n); img.pixels[:] = col.ravel(); img.pack()
    return img


# ============================================================== street (shared contract)
street = []      # lightmap group A
extras_A = []    # procedural / Poly Haven model objects, also group A
meshy = []       # Meshy instances, lightmap group B (reuse UV0)
lights = []

bed = extrude_y('rail_bed', [(-6.5, -0.5), (-6.5, 0.0), (6.5, 0.0), (6.5, -0.5)], mats['ballast'])
street.append(bed)
for i, lane in enumerate(LANES):
    street.append(extrude_y(f'berm_{i}', [(-1.55, 0), (-1.2, 0.1), (1.2, 0.1), (1.55, 0)], mats['ballast'], x0=lane, closed=False))
PLAT_OUT = 12.5 if WORLD == 'undergear' else 13.0
for s in (-1, 1):
    tag = 'L' if s < 0 else 'R'
    x_in, x_out = (6.5, PLAT_OUT)
    pts = rounded_rect(x_in, -0.5, x_out, PLAT_H, 0.05, 2, corners=(0, 1, 1, 0) if s > 0 else (0, 1, 1, 0))
    if s < 0: pts = [(-x, z) for x, z in pts]
    street.append(extrude_y(f'platform_{tag}', pts, mats['platform']))
    face = rounded_rect(6.42, -0.45, 6.52, PLAT_H - 0.02, 0.02, 2, corners=(0, 1, 1, 0))
    if s < 0: face = [(-x, z) for x, z in face]
    street.append(extrude_y(f'platform_face_{tag}', face, mats['parapet']))
    par = rounded_rect(6.85, PLAT_H, 7.15, PLAT_H + 0.88, 0.03, 2, corners=(0, 1, 1, 0))
    cap = rounded_rect(6.78, PLAT_H + 0.88, 7.22, PLAT_H + 0.98, 0.03, 2)
    if s < 0: par = [(-x, z) for x, z in par]; cap = [(-x, z) for x, z in cap]
    street.append(extrude_y(f'parapet_{tag}', par, mats['parapet']))
    street.append(extrude_y(f'parapet_cap_{tag}', cap, mats['parapet']))
    posts = [box('post', (s * 7.0, i * 4.0 + 2.0, PLAT_H + 0.55), (0.5, 0.5, 1.12), mats['parapet'], bev=0.03) for i in range(8)]
    street.append(join(posts, f'parapet_posts_{tag}'))

sleepers = []
for lane in LANES:
    for i in range(50):
        o = box('sl', (lane + random.uniform(-0.02, 0.02), i * 0.64 + 0.32, SL_TOP - 0.08), (2.2, 0.24, 0.16), mats['sleeper'],
                bev=0.015, segs=1, rot=(0, 0, random.uniform(-0.012, 0.012)))
        sleepers.append(o)
street.append(join(sleepers, 'sleepers'))
RAIL = [(-0.075, 0.0), (0.075, 0.0), (0.075, 0.008), (0.035, 0.022), (0.009, 0.032),
        (0.008, 0.125), (0.034, 0.135), (0.036, 0.162), (0.030, 0.170), (0.018, 0.172),
        (-0.018, 0.172), (-0.030, 0.170), (-0.036, 0.162), (-0.034, 0.135), (-0.008, 0.125),
        (-0.009, 0.032), (-0.035, 0.022), (-0.075, 0.008)]
rails = [extrude_y('rail', RAIL, mats['rail'], x0=lane + side, z0=SL_TOP, smooth=True) for lane in LANES for side in (-0.62, 0.62)]
street.append(join(rails, 'rails'))


# ============================================================== imports
def window_emission(mat, strength, want_warm=True, want_cool=True):
    """Glowing windows/crystals: mask bright saturated warm/cyan texels of the base colour into an emissive map."""
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    node = b.inputs['Base Color'].links[0].from_node
    while node.type != 'TEX_IMAGE': node = node.inputs[0].links[0].from_node
    src = node.image; w, h = src.size
    px = np.array(src.pixels[:], np.float32).reshape(-1, 4)[:, :3]
    mx, mn = px.max(1), px.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4)
    r, g, bb = px[:, 0], px[:, 1], px[:, 2]
    warm = (mx > 0.62) & (sat > 0.55) & (r >= g) & (g > bb) if want_warm else np.zeros(len(px), bool)
    cool = (mx > 0.55) & (sat > 0.45) & (bb > r * 1.4) & (g > r * 1.3) if want_cool else np.zeros(len(px), bool)
    mask = (warm | cool).astype(np.float32)
    em = np.zeros((len(px), 4), np.float32); em[:, :3] = px * mask[:, None]; em[:, 3] = 1
    img = bpy.data.images.new(f'{mat.name}_emissive', w, h); img.pixels[:] = em.ravel(); img.pack()
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    link(nt, node.inputs['Vector'].links[0].from_socket if node.inputs['Vector'].is_linked else nt.nodes.new('ShaderNodeUVMap').outputs[0], t.inputs['Vector'])
    link(nt, t.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    try: mat.cycles.emission_sampling = 'NONE'
    except Exception as e: print('emission_sampling', e)
    print(f'EMISSIVE {mat.name} {mask.mean()*100:.1f}% texels')


def import_glb(path, tag, decimate=1.0, max_tex=None, keep_tex=True):
    before = set(bpy.data.objects)
    if path.endswith('.glb') or path.endswith('.gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == 'MESH']
    for o in new:
        if o.type != 'MESH': continue
        o.parent = None if o.parent is None else o.parent
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
    o = join(ms, f'src_{tag}')
    apply_xf(o)
    if decimate < 1.0:
        mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = decimate; apply_mods(o)
    zmin = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= zmin
    if o.data.uv_layers: o.data.uv_layers[0].name = 'UVMap'
    for i, m in enumerate(o.data.materials):
        if m and not m.name.startswith(tag): m.name = f'{tag}_m{i}'
        if m and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and not n.image.name.startswith(tag):
                    n.image.name = f'{tag}_{n.image.name}'
                    if max_tex and n.image.size[0] > max_tex: n.image.scale(max_tex, max_tex)
    o.hide_render = True; o.hide_set(True)
    return o


def instance(src, name, loc, height=None, scale=None, rot_z=0.0, rot=None, sx=1.0):
    o = src.copy(); o.data = src.data.copy(); o.name = name
    coll.objects.link(o); o.hide_render = False; o.hide_set(False)
    h = max(v.co.z for v in src.data.vertices) or 1.0
    k = scale if scale else height / h
    o.scale = (k * sx, k, k); o.rotation_euler = rot if rot else (0, 0, rot_z); o.location = loc
    apply_xf(o)
    return o


def dims_of(o):
    xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]; zs = [v.co.z for v in o.data.vertices]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)


SRC = {}
def meshy_src(key, dec):
    if key not in SRC:
        SRC[key] = import_glb(os.path.join(PROPS, key + '.glb'), key, dec)
    return SRC[key]


PH_DEC = {'wooden_crate_01': 0.12, 'wooden_crate_02': 0.15, 'barrel_03': 0.45, 'wine_barrel_01': 0.1,
          'wooden_lantern_01': 0.08, 'hanging_industrial_lamp': 0.08, 'industrial_storage_cart': 0.06,
          'painted_wooden_bench': 1.0, 'boulder_01': 0.02}


def bg_src(key):
    # lower-poly copy for the background row; shares the same materials
    if 'bg_' + key not in SRC:
        base = meshy_src(key, 0.33)
        o = base.copy(); o.data = base.data.copy(); o.name = f'src_bg_{key}'; coll.objects.link(o)
        mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = 0.45; o.hide_set(False); apply_mods(o); o.hide_set(True)
        SRC['bg_' + key] = o
    return SRC['bg_' + key]


def ph_src(key, dec=1.0, height=None):
    dec = PH_DEC.get(key, dec)
    if key not in SRC:
        p = os.path.join(PHM, key, f'{key}_1k.gltf')
        SRC[key] = import_glb(p, key, dec, max_tex=512)
    return SRC[key]


def place_building(key, s, y, height, depth_scale=1.0, front=8.2, dec=0.33, name=None):
    src = meshy_src(key, dec)
    _, d, h = dims_of(src)  # after +-90 rotation, model depth (Y) runs along X
    k = height / h
    x = s * (front + d * k * depth_scale / 2)
    o = instance(src, name or f'bld_{key}_{"L" if s < 0 else "R"}_{int(y)}', (x, y, PLAT_H), height=height,
                 rot_z=math.radians(90 if s < 0 else -90), sx=depth_scale)
    meshy.append(o)
    return o


def facade_x(o, s):
    xs = [v.co.x for v in o.data.vertices]
    return min(xs) if s > 0 else max(xs)


def balcony(s, x_face, y, z, width=2.4, mat=None):
    mat = mat or iron
    parts = [box('bal_slab', (x_face - s * 0.45, y, z), (0.9, width, 0.14), mats['parapet'], bev=0.03)]
    xr = x_face - s * 0.86
    parts.append(box('bal_rail', (xr, y, z + 0.95), (0.06, width, 0.06), mat, bev=0.015))
    for yy in np.linspace(y - width / 2 + 0.08, y + width / 2 - 0.08, 7):
        parts.append(box('bal_bar', (xr, yy, z + 0.5), (0.04, 0.04, 0.85), mat, bev=0))
    for yy in (y - width / 2 + 0.03, y + width / 2 - 0.03):
        parts.append(box('bal_side', (x_face - s * 0.45, yy, z + 0.95), (0.84, 0.05, 0.05), mat, bev=0))
    extras_A.append(join(parts, f'balcony_{s}_{int(y)}_{int(z)}'))


def banner(s, x_face, y, ztop, w=1.1, h=3.2):
    bm = bmesh.new()
    rows = 8
    vs = []
    for r in range(rows + 1):
        t = r / rows
        bulge = 0.12 * math.sin(math.pi * t)
        z = ztop - h * t
        row = [bm.verts.new((x_face - s * (0.08 + bulge), y + (c - 0.5) * w, z)) for c in (0, 1)]
        vs.append(row)
    # swallow-tail bottom
    tip = bm.verts.new((x_face - s * 0.08, y, ztop - h + 0.35))
    for r in range(rows):
        bm.faces.new((vs[r][0], vs[r][1], vs[r + 1][1], vs[r + 1][0]) if s > 0 else (vs[r][1], vs[r][0], vs[r + 1][0], vs[r + 1][1]))
    o = new_obj(f'banner_{s}_{int(y)}', bm, mats['cloth'])
    rod = box('banner_rod', (x_face - s * 0.1, y, ztop + 0.05), (0.06, w + 0.3, 0.06), iron, bev=0.01)
    solid = o.modifiers.new('sol', 'SOLIDIFY'); solid.thickness = 0.02; apply_mods(o)
    extras_A.append(join([o, rod], f'banner_{s}_{int(y)}'))


def rock(name, loc, size, seed, mat, subdiv=3, flip=False):
    rng = np.random.default_rng(seed)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    k = [(rng.normal(size=3), rng.uniform(1.5, 4.0), rng.uniform(0, 6.28), rng.uniform(0.08, 0.22)) for _ in range(7)]
    sq = rng.uniform(0.55, 0.9, 3)
    for v in bm.verts:
        p = v.co.copy(); d = 1.0
        for dirv, f, ph, amp in k:
            d += amp * math.sin(f * (p.x * dirv[0] + p.y * dirv[1] + p.z * dirv[2]) + ph)
        d = max(d, 0.55)
        v.co = Vector((p.x * d * sq[0], p.y * d * sq[1], p.z * d * sq[2] * (1.6 if flip else 1.0)))
        if flip and v.co.z > 0: v.co.z *= 0.15   # flat top, jagged hanging bottom
    for f in bm.faces: f.smooth = True
    o = new_obj(name, bm, mat)
    o.scale = (size, size, size); o.location = loc
    o.rotation_euler = (0, 0, rng.uniform(0, 6.28)) if flip else tuple(rng.uniform(0, 6.28, 3))
    apply_xf(o)
    return o


def puddle(x, y, r, seed):
    rng = random.Random(seed)
    bm = bmesh.new(); n = 18
    c = bm.verts.new((x, y, PLAT_H + 0.004))
    ring = [bm.verts.new((x + r * (0.7 + 0.3 * rng.random()) * math.cos(2 * math.pi * i / n) * 1.4,
                          y + r * (0.7 + 0.3 * rng.random()) * math.sin(2 * math.pi * i / n), PLAT_H + 0.004)) for i in range(n)]
    for i in range(n): bm.faces.new((c, ring[i], ring[(i + 1) % n]))
    extras_A.append(new_obj(f'puddle_{seed}', bm, puddle_mat))


def point(name, loc, power, col, r=0.15):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = r
    o = bpy.data.objects.new(name, l); o.location = loc; coll.objects.link(o); lights.append(o); return o


def area(name, loc, rot, size, power, col, size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = col; l.shape = 'RECTANGLE'
    l.size = size; l.size_y = size_y or size
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot; coll.objects.link(o); lights.append(o); return o


def sun(name, rot, strength, col, ang=2.0):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = strength; l.color = col; l.angle = math.radians(ang)
    o = bpy.data.objects.new(name, l); o.rotation_euler = rot; coll.objects.link(o); lights.append(o); return o


def clutter(key, loc, height=None, scale=None, rot_z=None, dec=1.0):
    src = ph_src(key, dec)
    o = instance(src, f'{key}_{len(extras_A)}', loc, height=height, scale=scale, rot_z=rot_z if rot_z is not None else random.uniform(0, 6.28))
    extras_A.append(o); return o


def lamps_row(height=4.6, col=(1.0, 0.58, 0.28), power=450, ys=(8.0, 24.0)):
    src = meshy_src('lamp', 0.4)
    for s in (-1, 1):
        for y in ys:
            o = instance(src, f'lamp_{"L" if s < 0 else "R"}_{int(y)}', (s * 6.8, y, PLAT_H), height=height, rot_z=math.radians(90 if s < 0 else -90))
            meshy.append(o)
            point(f'lamp_light_{s}_{y}', (s * 6.5, y, PLAT_H + height * 0.84), power, col)


def overhead_cables(ys, z_l, z_r, sag, lantern_key, lantern_h, light_col, light_power, x_l=-8.4, x_r=8.4, glow=None):
    for y in ys:
        o, pts = catenary(f'cable_{int(y)}', (x_l, y, z_l), (x_r, y + random.uniform(-0.6, 0.6), z_r), sag, 0.018, iron)
        extras_A.append(o)
        for t in (0.3, 0.7) if lantern_key else ():
            p = pts[int(t * (len(pts) - 1))]
            src = ph_src(lantern_key, 0.25)
            lz = p.z - 0.35 - lantern_h
            lan = instance(src, f'lantern_{int(y)}_{t}', (p.x, p.y, lz), height=lantern_h, rot_z=random.uniform(0, 6.28))
            extras_A.append(lan)
            wire, _ = catenary(f'wire_{int(y)}_{t}', (p.x, p.y, p.z), (p.x, p.y, lz + lantern_h), 0.0, 0.006, iron, n=2)
            extras_A.append(wire)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=lantern_h * 0.13, location=(p.x, p.y, lz + lantern_h * 0.45))
            bulb = bpy.context.active_object; bulb.data.materials.append(glow or glow_warm); extras_A.append(bulb)
            point(f'lantern_light_{y}_{t}', (p.x, p.y, lz + lantern_h * 0.45), light_power, light_col, 0.1)


def window_spill(s, y, x_face, col, power, height=5.0, width=6.0):
    # soft area light hugging the facade: stands in for the glow from emissive windows
    area(f'spill_{s}_{int(y)}', (x_face - s * 0.6, y, PLAT_H + height), (0, math.radians(90 if s > 0 else -90), 0), width, power, col, 3.0)


def world_color(c, strength=1.0):
    w = bpy.data.worlds.new('w'); scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (*c, 1); bg.inputs['Strength'].default_value = strength


# ============================================================== worlds
def build_emberlight():
    layout = {-1: [('tower_a', 5.5, 12.5, 1.0), ('tower_b', 16.0, 10.0, 0.8), ('tower_a', 26.5, 15.0, 1.15)],
              +1: [('tower_b', 5.5, 11.0, 0.9), ('tower_a', 16.0, 14.0, 1.0), ('tower_b', 26.5, 12.5, 1.1)]}
    for s, items in layout.items():
        for key, y, h, ds in items:
            b = place_building(key, s, y, h, ds)
            fx = facade_x(b, s)
            if key == 'tower_a': balcony(s, fx, y, PLAT_H + 4.4); balcony(s, fx, y + random.uniform(-1, 1), PLAT_H + 8.2, 2.0)
            else: banner(s, fx, y + 2.6, PLAT_H + 8.5); banner(s, fx, y - 2.6, PLAT_H + 8.5)
            window_spill(s, y, fx, (1.0, 0.55, 0.22), 260)
        for i, (key, y, h) in enumerate([('tower_b', 9.0, 19.0), ('tower_a', 24.0, 22.0)]):
            src = meshy_src('bg_' + key, 0.15) if False else bg_src(key)
            _, d, hh = dims_of(src); k = h / hh
            o = instance(src, f'bg_{key}_{s}_{i}', (s * (17.5 + d * k / 2), y, PLAT_H - 1.0), height=h, rot_z=math.radians(90 if s < 0 else -90) + random.uniform(-0.2, 0.2))
            meshy.append(o)
    lamps_row()
    overhead_cables((3.0, 12.0, 29.0), 7.5, 8.2, 1.1, 'wooden_lantern_01', 0.55, (1.0, 0.55, 0.22), 60)
    # iron footbridge across the track at y=20
    yb, zb = 20.5, 7.2
    parts = [box('deck', (0, yb, zb), (17.2, 2.2, 0.22), mats['deck'], bev=0.03)]
    for side in (-1, 1):
        yy = yb + side * 1.05
        parts.append(box('girder', (0, yy, zb - 0.32), (17.2, 0.14, 0.5), iron, bev=0.02))
        parts.append(box('handrail', (0, yy, zb + 1.0), (17.2, 0.07, 0.07), iron, bev=0.015))
        for xx in np.arange(-8.0, 8.01, 1.0):
            parts.append(box('rail_post', (xx, yy, zb + 0.55), (0.06, 0.06, 0.9), iron, bev=0))
        for xx in np.arange(-7.5, 7.51, 1.5):  # truss diagonals
            parts.append(box('truss', (xx, yy, zb - 0.32), (1.55, 0.08, 0.08), iron, bev=0, rot=(0, math.radians(18 if int(xx * 2) % 2 else -18), 0)))
    extras_A.append(join(parts, 'footbridge'))
    for x in (-5.0, 5.0):
        catenary_o, _ = catenary(f'bridge_chain_{x}', (x, yb, zb - 0.55), (x, yb, zb - 1.6), 0, 0.01, iron, n=2)
        extras_A.append(catenary_o)
    # platform clutter
    for s in (-1, 1):
        clutter('wooden_crate_02', (s * 9.6, 3.2, PLAT_H), height=0.46, rot_z=0.1)
        clutter('wooden_crate_01', (s * 9.9, 3.4, PLAT_H + 0.46), height=0.35)
        clutter('barrel_03', (s * 10.4, 13.5, PLAT_H), height=0.93)
        clutter('barrel_03', (s * 10.9, 14.2, PLAT_H), height=0.93)
        clutter('painted_wooden_bench', (s * 8.0, 11.0 if s < 0 else 20.0, PLAT_H), height=0.89, rot_z=math.radians(90 if s < 0 else -90))
        clutter('wine_barrel_01', (s * 9.0, 28.5, PLAT_H), height=0.87, dec=0.25)
        puddle(s * 8.6, 6.5 + (3 if s > 0 else 0), 0.6, 10 + s); puddle(s * 9.7, 22.0, 0.9, 20 + s)
    # light rig: warm forge key from +X, turquoise fill
    sun('key_forge', (math.radians(58), 0, math.radians(95)), 1.3, (1.0, 0.42, 0.12))
    area('forge_glow', (12.0, 16.0, 2.5), (0, math.radians(-90), 0), 4.0, 1800, (1.0, 0.38, 0.08), 30)
    sun('fill_rift', (math.radians(40), 0, math.radians(-80)), 0.35, (0.25, 0.85, 0.9), 8.0)
    area('fill_sky', (0, 16, 24), (0, 0, 0), 26, 800, (0.3, 0.8, 0.95), 40)
    for o in SRC.values():
        if o.name.startswith('src_tower') or o.name == 'src_lamp':
            for m in o.data.materials: window_emission(m, 3.5)


def build_shardfall():
    layout = {-1: [('tower_b', 6.0, 13.0, 0.9), ('tower_a', 17.0, 16.0, 1.1), ('tower_b', 27.0, 10.5, 0.8)],
              +1: [('tower_a', 5.0, 15.0, 1.0), ('tower_b', 15.5, 12.0, 1.0), ('tower_a', 26.5, 17.0, 1.1)]}
    for s, items in layout.items():
        for key, y, h, ds in items:
            b = place_building(key, s, y, h, ds, front=8.6)
            fx = facade_x(b, s)
            if key == 'tower_a': balcony(s, fx, y, PLAT_H + 5.0, 2.6)
            else: banner(s, fx, y + 2.4, PLAT_H + 9.0, 1.0, 3.6)
            window_spill(s, y, fx, (0.4, 0.85, 1.0), 160)
        for i, (key, y, h) in enumerate([('tower_a', 10.0, 24.0), ('tower_b', 25.0, 20.0)]):
            src = bg_src(key); _, d, hh = dims_of(src); k = h / hh
            meshy.append(instance(src, f'bg_{key}_{s}_{i}', (s * (18.0 + d * k / 2), y, PLAT_H - 1.0), height=h, rot_z=math.radians(90 if s < 0 else -90) + random.uniform(-0.2, 0.2)))
    lamps_row(4.8, (0.75, 0.92, 1.0), 180, ys=(4.0, 20.0))
    # crystal clusters growing from the platforms
    csrc = meshy_src('crystals', 0.25)
    spots = [(-1, 10.5, 2.6), (-1, 22.5, 3.4), (1, 11.0, 3.0), (1, 30.0, 2.2), (-1, 31.0, 1.6), (1, 21.5, 1.8), (-1, 2.5, 2.0)]
    for i, (s, y, h) in enumerate(spots):
        o = instance(csrc, f'crystal_{i}', (s * random.uniform(8.6, 10.5), y, PLAT_H - 0.1), height=h,
                     rot=(random.uniform(-0.25, 0.25), random.uniform(-0.25, 0.25), random.uniform(0, 6.28)))
        meshy.append(o)
        point(f'crystal_light_{i}', (o.location.x if False else s * 9.0, y, PLAT_H + h * 0.6), 160 * h, (0.25, 0.95, 1.0), 0.4)
    # glass canopy over the track: marble ribs + glass panes
    glass = flat_material(f'{WORLD}_glass', (0.55, 0.85, 0.9), rough=0.05, alpha=0.28)
    ribs, panes = [], []
    for y in (12.0, 15.0, 18.0, 21.0):
        ribs.append(arch_band(f'rib_{int(y)}', 0, 2.0, 9.2, 9.6, 12, 168, y - 0.2, y + 0.2, mats['rib'], 28))
    for i in range(14):
        a0, a1 = 12 + i * (156 / 14), 12 + (i + 1) * (156 / 14)
        r = 9.35
        p = [(r * math.cos(math.radians(a0)), 2.0 + r * math.sin(math.radians(a0))), (r * math.cos(math.radians(a1)), 2.0 + r * math.sin(math.radians(a1)))]
        bm = bmesh.new()
        v = [bm.verts.new((p[0][0], 12.0, p[0][1])), bm.verts.new((p[1][0], 12.0, p[1][1])), bm.verts.new((p[1][0], 21.0, p[1][1])), bm.verts.new((p[0][0], 21.0, p[0][1]))]
        bm.faces.new(v); panes.append(new_obj('pane', bm, glass))
    extras_A.append(join(ribs, 'canopy_ribs')); extras_A.append(join(panes, 'canopy_glass'))
    overhead_cables((4.5, 27.0), 7.0, 7.6, 0.9, 'wooden_lantern_01', 0.5, (0.4, 0.95, 1.0), 45, glow=glow_cool)
    for s in (-1, 1):
        clutter('wooden_crate_02', (s * 11.5, 8.0, PLAT_H), height=0.46)
        clutter('barrel_03', (s * 11.0, 18.5, PLAT_H), height=0.93)
        clutter('painted_wooden_bench', (s * 8.0, 15.0, PLAT_H), height=0.89, rot_z=math.radians(90 if s < 0 else -90))
        puddle(s * 8.8, 7.0 + (6 if s > 0 else 0), 0.8, 30 + s); puddle(s * 9.5, 25.5, 0.6, 40 + s)
    sun('moon', (math.radians(35), 0, math.radians(-70)), 0.9, (0.45, 0.8, 1.0), 1.0)
    area('fill_sky', (0, 16, 24), (0, 0, 0), 26, 700, (0.35, 0.8, 0.9), 40)
    sun('rim', (math.radians(70), 0, math.radians(180)), 0.4, (0.3, 1.0, 0.95), 4.0)
    for o in SRC.values():
        if o.name in ('src_tower_a', 'src_tower_b', 'src_lamp'):
            for m in o.data.materials: window_emission(m, 3.0)
        if o.name == 'src_crystals':
            for m in o.data.materials: window_emission(m, 8.0)


def build_undergear():
    WALL_X, VR, VCZ = 12.5, 16.0, -1.0
    zwall = VCZ + math.sqrt(VR * VR - WALL_X * WALL_X)
    for s in (-1, 1):
        tag = 'L' if s < 0 else 'R'
        wall = extrude_y(f'wall_{tag}', [(s * WALL_X, -0.5), (s * WALL_X, zwall)], mats['wall'], closed=False, flip=(s < 0))
        street.append(wall)
        # pipes on brackets along the wall
        for (zp, r) in ((2.6, 0.24), (3.35, 0.16), (5.4, 0.3)):
            street.append(cylinder_y(f'pipe_{tag}_{zp}', s * (WALL_X - 0.5 - r), zp, r, mats['pipe']))
            fl = [cylinder_y('flange', s * (WALL_X - 0.5 - r), zp, r + 0.05, mats['pipe'], 16, y, y + 0.12) for y in np.arange(1.94, LEN, 4.0)]
            extras_A.append(join(fl, f'flanges_{tag}_{zp}'))
        br = [box('bracket', (s * (WALL_X - 0.35), y, 3.0), (0.7, 0.12, 0.12), iron, bev=0.02) for y in np.arange(2.0, LEN, 4.0)]
        br += [box('bracket', (s * (WALL_X - 0.4), y, 5.0), (0.8, 0.12, 0.12), iron, bev=0.02) for y in np.arange(2.0, LEN, 4.0)]
        extras_A.append(join(br, f'brackets_{tag}'))
        # molten channel at the wall foot with iron lips
        lava = flat_material(f'{WORLD}_lava_{tag}', (1.0, 0.3, 0.02), rough=0.6, emit=(1.0, 0.32, 0.04), emit_strength=9)
        lt = lava.node_tree; bsdf = next(n for n in lt.nodes if n.type == 'BSDF_PRINCIPLED')
        ti = lt.nodes.new('ShaderNodeTexImage'); ti.image = LAVA
        lt.links.new(ti.outputs['Color'], bsdf.inputs['Emission Color']); lt.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
        ch = extrude_y(f'molten_{tag}', [(s * 10.9, PLAT_H + 0.01), (s * 11.8, PLAT_H + 0.01)], lava, closed=False, flip=(s < 0))
        street.append(ch)
        for xe in (10.85, 11.85):
            lip = rounded_rect(xe - 0.06, PLAT_H, xe + 0.06, PLAT_H + 0.12, 0.02, 2, (0, 1, 1, 0))
            if s < 0: lip = [(-x, z) for x, z in lip]
            street.append(extrude_y(f'lip_{tag}_{xe}', lip, iron))
        area(f'molten_light_{tag}', (s * 11.35, 16, PLAT_H + 0.4), (0, 0, 0), 0.8, 1400, (1.0, 0.35, 0.05), 32)
    # brick vault + iron ribs
    vpts = [(VR * math.cos(math.radians(a)), VCZ + VR * math.sin(math.radians(a))) for a in np.linspace(math.degrees(math.acos(WALL_X / VR)), 180 - math.degrees(math.acos(WALL_X / VR)), 20)]
    street.append(extrude_y('vault', vpts, mats['wall'], closed=False))
    a0 = math.degrees(math.acos(WALL_X / VR))
    ribs = [arch_band(f'rib_{y}', 0, VCZ, VR - 0.45, VR - 0.02, a0, 180 - a0, y - 0.25, y + 0.25, iron, 32) for y in (4.0, 12.0, 20.0, 28.0)]
    for y in (4.0, 12.0, 20.0, 28.0):
        for s in (-1, 1):
            ribs.append(box('pier', (s * (WALL_X - 0.3), y, zwall / 2), (0.6, 0.6, zwall + 1.0), iron, bev=0.04))
    extras_A.append(join(ribs, 'vault_ribs'))
    # hanging industrial lamps from the vault
    for y in (8.0, 16.0, 24.0):
        for x in (-4.5, 4.5):
            ztop = VCZ + math.sqrt(VR * VR - x * x) - 0.3
            lz = 7.0
            lamp = clutter('hanging_industrial_lamp', (x, y, lz), height=1.0, rot_z=0, dec=0.2)
            ch, _ = catenary(f'chain_{x}_{y}', (x, y, lz + 1.0), (x, y, ztop), 0, 0.012, iron, n=2)
            extras_A.append(ch)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.1, location=(x, y, lz + 0.12))
            bpy.context.active_object.data.materials.append(glow_warm); extras_A.append(bpy.context.active_object)
            point(f'hang_{x}_{y}', (x, y, lz + 0.05), 750, (1.0, 0.62, 0.3), 0.2)
    # forge machines on the platforms
    fsrc = meshy_src('forge_machine', 0.4)
    for i, (s, y, h) in enumerate([(-1, 7.0, 3.4), (1, 15.0, 3.8), (-1, 23.5, 3.0), (1, 29.0, 2.6)]):
        o = instance(fsrc, f'forge_{i}', (s * 9.6, y, PLAT_H), height=h, rot_z=math.radians(90 if s < 0 else -90) + random.uniform(-0.3, 0.3))
        meshy.append(o)
        point(f'forge_glow_{i}', (s * 8.6, y, PLAT_H + h * 0.4), 500, (1.0, 0.42, 0.1), 0.5)
    for s in (-1, 1):
        clutter('industrial_storage_cart', (s * 9.0, 12.0 if s < 0 else 3.5, PLAT_H), height=1.38, rot_z=0.05, dec=0.1)
        clutter('barrel_03', (s * 10.3, 19.0, PLAT_H), height=0.93)
        clutter('barrel_03', (s * 9.9, 19.8, PLAT_H), height=0.93)
        clutter('wooden_crate_02', (s * 8.4, 26.0, PLAT_H), height=0.46)
        puddle(s * 8.2, 10.0 + (5 if s > 0 else 0), 0.55, 50 + s)
    area('cool_fill', (0, 16, 12), (0, 0, 0), 10, 450, (0.3, 0.75, 0.85), 30)
    for o in SRC.values():
        if o.name == 'src_forge_machine':
            for m in o.data.materials: window_emission(m, 10.0)


def build_hollow():
    rocks_mat = mats['rock']
    def ruin_pillar(x, y, h, tilt=0.0):
        p = box('pillar', (x, y, PLAT_H + h / 2), (0.9, 0.9, h), mats['ruin'], bev=0.05, rot=(tilt, tilt * 0.5, random.uniform(-0.1, 0.1)))
        cap = box('capital', (x, y, PLAT_H + h + 0.12), (1.15, 1.15, 0.24), mats['parapet'], bev=0.04)
        return [p, cap]
    parts = []
    # broken arches over the track
    for y, a0, a1 in ((7.0, 0, 180), (19.0, 0, 118), (28.0, 64, 180)):
        parts.append(arch_band(f'arch_{y}', 0, 5.2, 7.6, 8.6, a0, a1, y - 0.6, y + 0.6, mats['ruin'], 30))
        for s in (-1, 1):
            if (s < 0 and a1 < 180) or (s > 0 and a0 > 0):
                parts += ruin_pillar(s * 8.1, y, random.uniform(2.0, 3.4), random.uniform(-0.08, 0.08))
            else:
                parts.append(box('arch_pier', (s * 8.1, y, PLAT_H + 2.3), (1.0, 1.2, 4.6), mats['ruin'], bev=0.05))
    # colonnade + ruined walls on the platforms
    for s in (-1, 1):
        for y in (2.5, 12.5, 15.5, 23.5):
            parts += ruin_pillar(s * 11.6, y + random.uniform(-0.5, 0.5), random.uniform(2.5, 7.0), random.uniform(-0.12, 0.12))
        top = [(0, 0)]
        xs = np.linspace(0, 6.0, 13)
        prof = [(float(x), float(random.uniform(1.2, 3.8))) for x in xs]
        bm = bmesh.new()
        outline = [(0.0, 0.0)] + prof + [(6.0, 0.0)]
        a = [bm.verts.new((s * 12.6, 9.0 + yv, PLAT_H + z)) for yv, z in outline]
        b = [bm.verts.new((s * 13.2, 9.0 + yv, PLAT_H + z)) for yv, z in outline]
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a); bm.faces.new(list(reversed(b)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(new_obj('ruin_wall', bm, mats['ruin']))
    ruins = join(parts, 'ruins'); extras_A.append(ruins)
    # floating rocks in the void
    for i in range(12):
        sd = -1 if i % 2 else 1
        extras_A.append(rock(f'float_rock_{i}', (sd * random.uniform(15, 26), random.uniform(2, 30), random.uniform(-5, 12)),
                             random.uniform(1.2, 3.5), 100 + i, rocks_mat, 3))
    # jagged rock hanging under each platform so the street reads as floating
    for sd in (-1, 1):
        for y in (4.0, 12.0, 20.0, 28.0):
            extras_A.append(rock(f'under_rock_{sd}_{y}', (sd * 10.0, y, -0.45), random.uniform(3.0, 3.6), 200 + int(y) + sd, rocks_mat, 3, flip=True))
    # rift shards
    csrc = meshy_src('crystals', 0.45)
    for i, (s, y, h) in enumerate([(-1, 5.0, 1.6), (1, 17.0, 2.2), (-1, 26.0, 1.4)]):
        o = instance(csrc, f'shard_{i}', (s * 9.8, y, PLAT_H - 0.1), height=h, rot_z=random.uniform(0, 6.28)); meshy.append(o)
        point(f'shard_light_{i}', (s * 9.2, y, PLAT_H + h * 0.6), 260 * h, (0.25, 1.0, 0.95), 0.3)
    lamps_row(4.4, (0.6, 0.95, 1.0), 160, ys=(12.0, 28.0))
    for s in (-1, 1):
        clutter('wooden_crate_02', (s * 10.2, 21.0, PLAT_H), height=0.46, rot_z=0.4)
        puddle(s * 8.5, 14.0 + (6 if s > 0 else 0), 0.7, 60 + s)
    # strong turquoise rim from the far end + cold fill
    sun('rim', (math.radians(78), 0, math.radians(180)), 3.2, (0.2, 1.0, 0.92), 3.0)
    sun('side_rim_L', (math.radians(70), 0, math.radians(-95)), 1.0, (0.25, 0.9, 1.0), 3.0)
    sun('fill', (math.radians(35), 0, math.radians(60)), 0.18, (0.55, 0.45, 0.9), 10.0)
    area('void_glow', (0, 16, -8), (math.pi, 0, 0), 30, 500, (0.2, 0.7, 0.8), 40)
    for o in SRC.values():
        if o.name in ('src_crystals', 'src_lamp'):
            for m in o.data.materials: window_emission(m, 8.0)


world_color(W['sky'])
if WORLD == 'undergear':
    LAVA = make_lava_image()
globals()['build_' + WORLD]()

# ghost copies of lights near the ends, so the next chunk's lamps light this one's ends too
for l in list(lights):
    if l.data.type in ('POINT', 'AREA') and l.data.type == 'POINT':
        y = l.location.y
        if y < 6.0 or y > LEN - 6.0:
            g = point(l.name + '_ghost', (l.location.x, y + LEN if y < 6.0 else y - LEN, l.location.z), l.data.energy * 0.7, l.data.color)
for o in list(SRC.values()): bpy.data.objects.remove(o, do_unlink=True)

# ============================================================== bevel/UV0 for procedural parts, cleanup
for o in street + extras_A:
    if o.data.uv_layers and o.data.uv_layers[0].name == 'UVMap' and o.name.split('_')[0] in (
            'wooden', 'barrel', 'painted', 'wine', 'hanging', 'industrial', 'lantern'):
        continue
    box_uv(o)
LM_OBJS = street + extras_A + meshy
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in LM_OBJS)
print(f'GEOMETRY objects={len(LM_OBJS)} tris={tris}')

# ============================================================== lightmap UV (UV1)
t_uv = time.time()
for o in LM_OBJS:
    while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[1])
    uv = o.data.uv_layers.new(name='LightmapUV'); o.data.uv_layers.active = uv
groupA = street + extras_A
bpy.ops.object.select_all(action='DESELECT')
for o in groupA: o.select_set(True)
bpy.context.view_layer.objects.active = groupA[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.uv.pack_islands(rotate=True, margin=0.002, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
SPLIT = 0.5
allu = [l.uv for o in groupA for l in o.data.uv_layers['LightmapUV'].data]
umin, umax = min(u.x for u in allu), max(u.x for u in allu); vmin, vmax = min(u.y for u in allu), max(u.y for u in allu)
ins = 3.0 / LM_RES
for o in groupA:
    for l in o.data.uv_layers['LightmapUV'].data:
        l.uv = (ins + (l.uv.x - umin) / (umax - umin) * (SPLIT - 2 * ins), ins + (l.uv.y - vmin) / (vmax - vmin) * (1 - 2 * ins))
# Meshy instances: their own non-overlapping UV0, shelf-packed as squares into the right half
def want_px(o):
    _, _, h = dims_of(o); n = o.name
    if n.startswith('bld_'): return 512
    if n.startswith('bg_'): return 256
    if n.startswith(('forge_', 'crystal_')): return 256
    return 128
items = sorted(((o, want_px(o)) for o in meshy), key=lambda t: -t[1])
RW, RH = int(LM_RES * (1 - SPLIT)), LM_RES
scale = 1.0
while True:
    x = y = row = 0; place = []; ok = True
    for o, s in items:
        s = max(32, int(s * scale))
        if x + s > RW: x, y, row = 0, y + row, 0
        if y + s > RH: ok = False; break
        place.append((o, x, y, s)); x += s; row = max(row, s)
    if ok: break
    scale *= 0.9
pin = 3.0
for o, px_, py_, s in place:
    u0 = (LM_RES * SPLIT + px_ + pin) / LM_RES; v0 = (py_ + pin) / LM_RES; k = (s - 2 * pin) / LM_RES
    src_uv = o.data.uv_layers['UVMap'].data; dst = o.data.uv_layers['LightmapUV'].data
    for a_, b_ in zip(src_uv, dst):
        b_.uv = (u0 + (a_.uv.x % 1.0) * k, v0 + (a_.uv.y % 1.0) * k)
print(f'LMUV {time.time()-t_uv:.1f}s meshy_scale={scale:.2f}')
for o in LM_OBJS: o.data.uv_layers.active = o.data.uv_layers['LightmapUV']
CHUNK = join(LM_OBJS, f'chunk_{WORLD}')   # one object: one bake pass, fewer draw calls
LM_OBJS = [CHUNK]

# ============================================================== bake
lm = bpy.data.images.new(f'{WORLD}_lm_raw', LM_RES, LM_RES, float_buffer=True)
all_mats = {m for o in LM_OBJS for m in o.data.materials if m}
for m in all_mats:
    nt = m.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = lm; n.name = 'LM_BAKE'
    u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'LightmapUV'; link(nt, u.outputs[0], n.inputs['Vector'])
    nt.nodes.active = n
scene.cycles.samples = LM_SAMPLES
scene.render.bake.margin = 8
bpy.ops.object.select_all(action='DESELECT')
for o in LM_OBJS: o.select_set(True)
bpy.context.view_layer.objects.active = LM_OBJS[0]
t_b = time.time()
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=8)
BAKE_S = time.time() - t_b
print(f'LMBAKE {BAKE_S:.1f}s samples={LM_SAMPLES} res={LM_RES}')

# denoise (OIDN via compositor in a throwaway scene)
t_d = time.time()
raw_exr = os.path.join(OUT, f'{WORLD}_lm_raw.exr'); dn_exr = os.path.join(OUT, f'{WORLD}_lm_dn.exr')
lm.filepath_raw = raw_exr; lm.file_format = 'OPEN_EXR'; lm.save()
src_img = bpy.data.images.load(raw_exr)
dsc = bpy.data.scenes.new('denoise')
dsc.render.resolution_x = dsc.render.resolution_y = LM_RES; dsc.render.resolution_percentage = 100
dsc.render.engine = 'CYCLES'; dsc.cycles.samples = 1
dsc.view_settings.view_transform = 'Standard'
dsc.render.image_settings.file_format = 'OPEN_EXR'; dsc.render.image_settings.color_depth = '32'
ng = bpy.data.node_groups.new('dn', 'CompositorNodeTree'); dsc.compositing_node_group = ng
ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
ni = ng.nodes.new('CompositorNodeImage'); ni.image = src_img
nd = ng.nodes.new('CompositorNodeDenoise')
try: nd.inputs['HDR'].default_value = True
except Exception: pass
no = ng.nodes.new('NodeGroupOutput')
ng.links.new(ni.outputs['Image'], nd.inputs['Image']); ng.links.new(nd.outputs['Image'], no.inputs[0])
dsc.render.filepath = dn_exr
bpy.ops.render.render(scene=dsc.name, write_still=True)
den = bpy.data.images.load(dn_exr)
px = np.array(den.pixels[:], np.float32).reshape(-1, 4)
rawpx = np.array(src_img.pixels[:], np.float32).reshape(-1, 4)
covered = rawpx[:, :3].max(1) > 1e-5
px[~covered, :3] = 0  # keep empty atlas space black
print(f'DENOISE {time.time()-t_d:.1f}s')
lum = px[covered, :3].max(1)
p99 = float(np.percentile(lum, 99.3)) if covered.any() else 1.0
LM_INT = max(p99, 1e-4)
enc = np.clip(px[:, :3] / LM_INT, 0, 1) ** (1 / 2.2)
lm8 = bpy.data.images.new(f'chunk_{WORLD}_lightmap', LM_RES, LM_RES)
lm8.pixels[:] = np.concatenate([enc, np.ones((len(enc), 1), np.float32)], 1).ravel()
lm8.filepath_raw = os.path.join(OUT, f'chunk_{WORLD}_lightmap.png'); lm8.file_format = 'PNG'; lm8.save()
scene.render.image_settings.file_format = 'WEBP'; scene.render.image_settings.quality = 88
lm8.save_render(os.path.join(OUT, f'chunk_{WORLD}_lightmap.webp'), scene=scene)
for f in (raw_exr, dn_exr): os.remove(f)
print(f'LMSCALE {LM_INT:.4f}')

# ============================================================== preview render (real lights) with mist
bpy.context.window_manager  # noqa
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 24
cam = bpy.data.objects.new('preview_cam', cam_d); coll.objects.link(cam)
cam.location = (0, -8, 4)
cam.rotation_euler = (Vector((0, 24, 1.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1600, 900, 100
scene.cycles.samples = 128; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = W['exposure']
fog_c, fog_near, fog_far = W['fog']
try:
    scene.view_layers[0].use_pass_mist = True
    scene.world.mist_settings.start = fog_near; scene.world.mist_settings.depth = fog_far - fog_near
    cg = bpy.data.node_groups.new('mist', 'CompositorNodeTree'); scene.compositing_node_group = cg
    cg.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = cg.nodes.new('CompositorNodeRLayers')
    mx = cg.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mm = cg.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.75
    cg.links.new(rl.outputs['Mist'], mm.inputs[0]); cg.links.new(mm.outputs[0], mx.inputs['Factor'])
    cg.links.new(rl.outputs['Image'], mx.inputs[6]); mx.inputs[7].default_value = (*fog_c, 1)
    out = cg.nodes.new('NodeGroupOutput'); cg.links.new(mx.outputs[2], out.inputs[0])
except Exception as e:
    print('MIST skipped', e)
for m in all_mats:
    n = m.node_tree.nodes.get('LM_BAKE')
    if n: m.node_tree.nodes.remove(n)
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUT, f'chunk_{WORLD}.png')
t_r = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER {time.time()-t_r:.1f}s')

# ============================================================== export
for o in LM_OBJS:
    o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True
    o.name = o.name.replace('.', '_')
scene['lightmap'] = f'chunk_{WORLD}_lightmap.webp'
scene['lightmapUV'] = 1
scene['lightmapIntensity'] = round(LM_INT, 4)
scene['lightmapEncoding'] = 'sRGB'
scene['world'] = WORLD
scene['fogColor'] = list(fog_c); scene['fogNear'] = fog_near; scene['fogFar'] = fog_far
scene['length'] = LEN
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f'chunk_{WORLD}.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in LM_OBJS: o.select_set(True)
glb = os.path.join(OUT, f'chunk_{WORLD}.glb')
def export(q):
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT',
                              export_image_format='WEBP', export_image_quality=q, export_lights=False, export_cameras=False,
                              export_extras=True, export_draco_mesh_compression_enable=True,
                              export_draco_mesh_compression_level=7, export_draco_position_quantization=16,
                              export_draco_normal_quantization=10, export_draco_texcoord_quantization=16)
    return os.path.getsize(glb)


DOWNSIZED = []
size = None
while True:
    for q in (80, 72, 64, 56):
        size = export(q); print(f'EXPORT q={q} size={size} downsized={DOWNSIZED}')
        if size < MAX_GLB: break
    if size < MAX_GLB: break
    big = [im for im in bpy.data.images if im.size[0] >= 2048 and im.name.endswith('_diff') and im.users]
    if not big: break
    # drop the noisiest 2K diffuse (ballast first: it is darkened and compresses worst) to 1K
    big.sort(key=lambda im: (0 if 'gravel' in im.name or 'rock' in im.name else 1))
    big[0].scale(1024, 1024); DOWNSIZED.append(big[0].name)
print(f'RESULT world={WORLD} glb={size} q={q} downsized={DOWNSIZED} tris={tris} bake_s={BAKE_S:.1f} lm_webp={os.path.getsize(os.path.join(OUT, f"chunk_{WORLD}_lightmap.webp"))} total_s={time.time()-T0:.1f}')
