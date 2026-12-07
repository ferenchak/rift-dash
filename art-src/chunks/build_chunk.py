"""Rift Dash — Emberlight street chunk builder.
Run: blender -b --python build_chunk.py
Blender coords: X right, Y = down the track (glTF -Z), Z up. Chunk spans Y 0..32.
"""
import functools, builtins
print = functools.partial(builtins.print, flush=True)
import bpy, bmesh, os, math, time, random
import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(ROOT, 'rift-dash', 'public', 'models', 'props')
OUT = os.path.join(ROOT, 'out')
TEX = os.path.join(OUT, 'tex')
os.makedirs(TEX, exist_ok=True)
LEN, HALF_W = 32.0, 13.0
PLAT_H = 0.6
TEX_RES = 512
LM_RES = 1024
LM_SAMPLES = int(os.environ.get('LM_SAMPLES', 128))
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
if os.environ.get('USE_GPU'):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU'
    print('CYCLES devices:', [d.name for d in prefs.devices if d.use])
else:
    scene.cycles.device = 'CPU'  # Metal hangs in -b mode on this Mac


def link(nt, a, b):
    nt.links.new(a, b)


# ---------------------------------------------------------------- material helpers
def mix_rgb(nt, fac, a, b, mode='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: link(nt, fac, m.inputs['Factor'])
    for sock, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, tuple): sock.default_value = (*v, 1)
        else: link(nt, v, sock)
    return m.outputs[2]


def new_mat(name):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    link(nt, bsdf.outputs[0], out.inputs['Surface'])
    return m, nt, bsdf


T = time.time()
# ---------------------------------------------------------------- Poly Haven CC0 materials (1K)
PH = os.path.join(ROOT, 'polyhaven')
PH_SETS = {  # role: (asset id, metres per repeat, metallic, base-colour multiplier)
    'platform': ('cobblestone_floor_03', 2.4, 0.0, (1.0, 1.0, 1.0)),
    'ballast': ('gravel_stones', 2.0, 0.0, (0.42, 0.40, 0.39)),   # darker: read too bright in game
    'rail': ('rusty_metal_02', 1.0, 0.55, (1.0, 1.0, 1.0)),
    'sleeper': ('weathered_planks', 2.0, 0.0, (0.55, 0.5, 0.46)),
    'parapet': ('medieval_blocks_02', 1.5, 0.0, (0.9, 0.88, 0.86)),
}
TILE = {k: v[1] for k, v in PH_SETS.items()}


def ph_material(role):
    aid, _, metal, tint = PH_SETS[role]
    m, nt, b = new_mat(f'emberlight_{role}')
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    def tex(name, cs):
        img = bpy.data.images.load(os.path.join(PH, aid, name + '.jpg'))
        img.name = f'{aid}_{name}'; img.colorspace_settings.name = cs
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
        link(nt, uvn.outputs[0], t.inputs['Vector']); return t
    d = tex('diff', 'sRGB')
    if tint != (1.0, 1.0, 1.0):
        link(nt, mix_rgb(nt, 1.0, d.outputs['Color'], tint, 'MULTIPLY'), b.inputs['Base Color'])
    else:
        link(nt, d.outputs['Color'], b.inputs['Base Color'])
    r = tex('rough', 'Non-Color')
    sr = nt.nodes.new('ShaderNodeSeparateColor'); link(nt, r.outputs['Color'], sr.inputs[0])
    link(nt, sr.outputs['Green'], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = metal
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'
    link(nt, tex('nor', 'Non-Color').outputs['Color'], nm.inputs['Color'])
    link(nt, nm.outputs[0], b.inputs['Normal'])
    return m


mats = {k: ph_material(k) for k in PH_SETS}

# ---------------------------------------------------------------- geometry helpers
def box_uv(obj, tile):
    """World-space box projection into UV0, tile = metres per texture repeat."""
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    mw = obj.matrix_world
    for f in bm.faces:
        n = (mw.to_3x3() @ f.normal); ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = mw @ l.vert.co
            if ax == 2: u, v = co.x, co.y
            elif ax == 0: u, v = co.y, co.z
            else: u, v = co.x, co.z
            l[uvl].uv = (u / tile, v / tile)
    bm.to_mesh(me); bm.free()
    me.uv_layers[0].name = 'UVMap'


def make_box(name, cx, cy, cz, sx, sy, sz, mat, bevel=0.0, segs=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    o = bpy.context.active_object; o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('bv', 'BEVEL'); mod.width = bevel; mod.segments = segs
        bpy.ops.object.modifier_apply(modifier='bv')
    o.data.materials.append(mat)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o


def extrude_profile(name, pts, x0, z0, mat, y0=0.0, y1=LEN, closed_ends=True):
    """Extrude an (x,z) polygon along +Y from y0 to y1."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    a = [bm.verts.new((x0 + x, y0, z0 + z)) for x, z in pts]
    b = [bm.verts.new((x0 + x, y1, z0 + z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    if closed_ends:
        bm.faces.new(list(reversed(a))); bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    for poly in me.polygons: poly.use_smooth = False
    return o


street = []
cy = LEN / 2
# railway bed: 13 m wide, top at z=0, dark ballast
bed = make_box('rail_bed', 0, cy, -0.25, 13.0, LEN, 0.5, mats['ballast'])
box_uv(bed, TILE['ballast']); street.append(bed)
# ballast shoulders under each lane: trapezoid berm 3.0 m wide at base, 2.3 m top, 0.1 m high
berms = [extrude_profile(f'berm_{i}', [(-1.5, 0), (1.5, 0), (1.15, 0.1), (-1.15, 0.1)], lane, 0.0, mats['ballast'])
         for i, lane in enumerate((-2.5, 0.0, 2.5))]
bm_o = join(berms, 'ballast_berms'); box_uv(bm_o, TILE['ballast']); street.append(bm_o)
for s in (-1, 1):
    wall = make_box(f'platform_{"L" if s < 0 else "R"}', s * 9.75, cy, PLAT_H / 2 - 0.25, 6.5, LEN, PLAT_H + 0.5, mats['platform'])
    box_uv(wall, TILE['platform']); street.append(wall)
    face = make_box(f'platform_face_{s}', s * 6.55, cy, PLAT_H / 2 - 0.2, 0.1, LEN, PLAT_H + 0.4, mats['parapet'])
    box_uv(face, TILE['parapet']); street.append(face)
    par = make_box(f'parapet_{s}', s * 7.0, cy, PLAT_H + 0.45, 0.3, LEN, 0.9, mats['parapet'], bevel=0.03)
    box_uv(par, TILE['parapet']); street.append(par)
    cap = make_box(f'parapet_cap_{s}', s * 7.0, cy, PLAT_H + 0.95, 0.44, LEN, 0.1, mats['parapet'], bevel=0.02)
    box_uv(cap, TILE['parapet']); street.append(cap)
    posts = [make_box(f'post_{s}_{i}', s * 7.0, i * 4.0 + 2.0, PLAT_H + 0.5, 0.5, 0.5, 1.1, mats['parapet'], bevel=0.03) for i in range(8)]
    p = join(posts, f'parapet_posts_{s}'); box_uv(p, TILE['parapet']); street.append(p)

# wooden sleepers: 2.2 x 0.24 x 0.16, every 0.64 m (50 per lane), top 0.08 above ballast top (0.18)
SL_TOP = 0.18
sleepers = []
for lane in (-2.5, 0.0, 2.5):
    for i in range(50):
        jit = random.uniform(-0.02, 0.02)
        o = make_box('sl', lane + jit, i * 0.64 + 0.32, SL_TOP - 0.08, 2.2, 0.24, 0.16, mats['sleeper'], bevel=0.015, segs=1)
        o.rotation_euler.z = random.uniform(-0.012, 0.012)
        sleepers.append(o)
sl = join(sleepers, 'sleepers')
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
box_uv(sl, TILE['sleeper']); street.append(sl)

# rails: flat-bottom profile (UIC60-like: 172 mm tall, 150 mm foot, 72 mm head), centred at +-0.62 per lane
RAIL = [(-0.075, 0.0), (0.075, 0.0), (0.075, 0.008), (0.035, 0.022), (0.009, 0.032),
        (0.008, 0.125), (0.034, 0.135), (0.036, 0.162), (0.030, 0.170), (0.018, 0.172),
        (-0.018, 0.172), (-0.030, 0.170), (-0.036, 0.162), (-0.034, 0.135), (-0.008, 0.125),
        (-0.009, 0.032), (-0.035, 0.022), (-0.075, 0.008)]
rails = []
plates = []
for lane in (-2.5, 0.0, 2.5):
    for side in (-0.62, 0.62):
        x = lane + side
        rails.append(extrude_profile('rail', RAIL, x, SL_TOP, mats['rail']))
rl = join(rails, 'rails'); box_uv(rl, TILE['rail'])
for poly in rl.data.polygons: poly.use_smooth = True
street.append(rl)



# ---------------------------------------------------------------- props
def import_prop(name, decimate):
    bpy.ops.import_scene.gltf(filepath=os.path.join(PROPS, name + '.glb'))
    objs = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    o = objs[0]
    for x in bpy.context.selected_objects:
        if x is not o and x.type != 'MESH': bpy.data.objects.remove(x, do_unlink=True)
    o.parent = None
    o.name = f'src_{name}'
    for i, m in enumerate(o.data.materials):
        m.name = f'{name}_mat'
    for im in {n.image for m in o.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}:
        im.name = f'{name}_{im.name}'
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # base on z=0
    zmin = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices: v.co.z -= zmin
    if decimate < 1.0:
        mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = decimate
        bpy.ops.object.modifier_apply(modifier='dec')
    o.data.uv_layers[0].name = 'UVMap'
    o.hide_render = True; o.hide_set(True)
    return o


src = {'tower_a': import_prop('tower_a', 0.35), 'tower_b': import_prop('tower_b', 0.3), 'lamp': import_prop('lamp', 0.4)}


def place(key, name, x, y, z, height, rot_z):
    s = src[key]
    o = s.copy(); o.data = s.data.copy(); o.name = name
    bpy.context.collection.objects.link(o)
    o.hide_render = False; o.hide_set(False)
    h = max(v.co.z for v in s.data.vertices)
    k = height / h
    o.scale = (k, k, k); o.rotation_euler = (0, 0, rot_z); o.location = (x, y, z)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def depth_after_rot(key, height):
    s = src[key]; h = max(v.co.z for v in s.data.vertices); k = height / h
    ys = [v.co.y for v in s.data.vertices]
    return (max(ys) - min(ys)) * k


props = []
# Left side (x<0) faces +X: rot +90deg; right side faces -X: rot -90deg
layout = {
    -1: [('tower_a', 5.5, 12.0), ('tower_b', 16.0, 11.0), ('tower_a', 26.5, 14.0)],
    +1: [('tower_b', 5.5, 10.5), ('tower_a', 16.0, 13.5), ('tower_b', 26.5, 12.0)],
}
for s, items in layout.items():
    for i, (key, y, hgt) in enumerate(items):
        d = depth_after_rot(key, hgt)
        x = s * (8.2 + d / 2)
        props.append(place(key, f'bld_{"L" if s < 0 else "R"}{i}_{key}', x, y, PLAT_H, hgt, math.radians(90 if s < 0 else -90)))
LAMP_H = 4.6
lamp_pos = []
for s in (-1, 1):
    for y in (8.0, 24.0):
        props.append(place('lamp', f'lamp_{"L" if s < 0 else "R"}_{int(y)}', s * 6.8, y, PLAT_H, LAMP_H, math.radians(90 if s < 0 else -90)))
        lamp_pos.append((s * 6.8, y))
for s in src.values(): bpy.data.objects.remove(s, do_unlink=True)

# ---------------------------------------------------------------- lights (night, forge on +X)
def area(name, loc, rot, size, power, col, shape='RECTANGLE', size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = col; l.shape = shape
    l.size = size; l.size_y = size_y or size
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot
    bpy.context.collection.objects.link(o); return o

def sun(name, rot, strength, col, ang=2.0):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = strength; l.color = col; l.angle = math.radians(ang)
    o = bpy.data.objects.new(name, l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o); return o

def point(name, loc, power, col, r=0.15):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = col; l.shadow_soft_size = r
    o = bpy.data.objects.new(name, l); o.location = loc
    bpy.context.collection.objects.link(o); return o

# key: warm forge glow from +X, low and grazing
sun('key_forge', (math.radians(58), 0, math.radians(95)), 1.4, (1.0, 0.42, 0.12))
area('forge_glow', (12.0, 16.0, 2.5), (0, math.radians(-90), 0), 4.0, 2500, (1.0, 0.38, 0.08), 'RECTANGLE', 30)
# cool turquoise fill from -X / above
sun('fill_rift', (math.radians(40), 0, math.radians(-80)), 0.35, (0.25, 0.85, 0.9), 8.0)
area('fill_sky', (0, 16, 22), (0, 0, 0), 26, 900, (0.3, 0.8, 0.95), 'RECTANGLE', 40)
for (x, y) in lamp_pos:
    point(f'lamp_light_{x}_{y}', (x - math.copysign(0.3, x), y, PLAT_H + LAMP_H * 0.84), 220, (1.0, 0.58, 0.28))

world = bpy.data.worlds.new('night'); scene.world = world
try: world.use_nodes = True
except Exception: pass
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs['Color'].default_value = (0.012, 0.02, 0.04, 1); bg.inputs['Strength'].default_value = 1.0

# ---------------------------------------------------------------- lightmap UVs (UV1) — one atlas for the chunk
# drop never-visible faces (box bottoms) so they don't waste lightmap space
for o in street:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context='FACES')
    bm.to_mesh(o.data); bm.free()
lm_objs = street + props
t_uv = time.time()
for o in lm_objs:
    uv = o.data.uv_layers.new(name='LightmapUV')
    o.data.uv_layers.active = uv
# street: smart project together, then pack into left half u 0..0.5
bpy.ops.object.select_all(action='DESELECT')
for o in street: o.select_set(True)
bpy.context.view_layer.objects.active = street[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.uv.pack_islands(rotate=True, margin=0.003, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
# stretch packed street islands to fill u 0..0.5, v 0..1 exactly
allu = [l.uv for o in street for l in o.data.uv_layers['LightmapUV'].data]
umin = min(u.x for u in allu); umax = max(u.x for u in allu)
vmin = min(u.y for u in allu); vmax = max(u.y for u in allu)
ins = 2.0 / LM_RES
for o in street:
    for l in o.data.uv_layers['LightmapUV'].data:
        l.uv = (ins + (l.uv.x - umin) / (umax - umin) * (0.5 - 2 * ins), ins + (l.uv.y - vmin) / (vmax - vmin) * (1 - 2 * ins))
# props: reuse their own (non-overlapping) UV0 atlas, placed into tiles on the right half
inset = 4.0 / LM_RES
bld = [o for o in props if o.name.startswith('bld_')]
lmp = [o for o in props if o.name.startswith('lamp_')]
tiles = [(0.5 + (i % 2) * 0.25, (i // 2) * 0.25, 0.25) for i in range(len(bld))]
tiles += [(0.5 + (i % 2) * 0.125, 0.75 + (i // 2) * 0.125, 0.125) for i in range(len(lmp))]
for o, (u0, v0, sz) in zip(bld + lmp, tiles):
    src_uv = o.data.uv_layers['UVMap'].data; dst = o.data.uv_layers['LightmapUV'].data
    k = sz - 2 * inset
    for a_, b_ in zip(src_uv, dst):
        u, v = a_.uv.x % 1.0, a_.uv.y % 1.0
        b_.uv = (u0 + inset + u * k, v0 + inset + v * k)
for o in lm_objs:
    o.data.uv_layers.active = o.data.uv_layers['LightmapUV']
print(f'LMUV {time.time()-t_uv:.1f}s')

lm = bpy.data.images.new('emberlight_lightmap', LM_RES, LM_RES, float_buffer=True)
all_mats = {m for o in lm_objs for m in o.data.materials}
for m in all_mats:
    nt = m.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = lm; n.name = 'LM_BAKE'
    u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'LightmapUV'; link(nt, u.outputs[0], n.inputs['Vector'])
    nt.nodes.active = n

# ---------------------------------------------------------------- bake lighting
scene.cycles.samples = LM_SAMPLES
scene.render.bake.margin = 6
scene.render.bake.use_clear = True
bpy.ops.object.select_all(action='DESELECT')
for o in lm_objs: o.select_set(True)
bpy.context.view_layer.objects.active = lm_objs[0]
t_bake = time.time()
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6)
BAKE_S = time.time() - t_bake
print(f'LMBAKE {BAKE_S:.1f}s samples={LM_SAMPLES}')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'chunk_emberlight.blend'))

# encode HDR lightmap into 8-bit: scale so 99th pct -> 1.0
px = np.array(lm.pixels[:], dtype=np.float32).reshape(-1, 4)
lum = px[:, :3].max(axis=1)
p99 = float(np.percentile(lum[lum > 1e-4], 99)) if (lum > 1e-4).any() else 1.0
scale = 1.0 / max(p99, 1e-4)
enc = np.clip(px[:, :3] * scale, 0, 1) ** (1 / 2.2)  # sRGB-ish gamma for 8-bit precision
lm8 = bpy.data.images.new('chunk_emberlight_lightmap', LM_RES, LM_RES, alpha=False)
lm8.colorspace_settings.name = 'sRGB'
lm8.pixels[:] = np.concatenate([enc, np.ones((enc.shape[0], 1), np.float32)], axis=1).ravel()
lm8.filepath_raw = os.path.join(OUT, 'chunk_emberlight_lightmap.png'); lm8.file_format = 'PNG'; lm8.save()
print(f'LMSCALE intensity_to_restore={1/scale:.4f} (lightmap stored sRGB, multiply linear by this)')

# ---------------------------------------------------------------- preview render (real lights, Cycles)
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 24
cam = bpy.data.objects.new('preview_cam', cam_d); bpy.context.collection.objects.link(cam)
cam.location = (0, -8, 4)  # glTF (0,4,8)
look = Vector((0, 24, 1.0)) - cam.location
cam.rotation_euler = look.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy' if 'AgX - Punchy' in [i.identifier for i in scene.view_settings.bl_rna.properties['look'].enum_items] else 'None'
scene.view_settings.exposure = 0.6
for m in all_mats:
    n = m.node_tree.nodes.get('LM_BAKE')
    if n: m.node_tree.nodes.active = n
scene.render.filepath = os.path.join(OUT, 'chunk_emberlight.png')
scene.render.image_settings.file_format = 'PNG'
t_r = time.time()
bpy.ops.render.render(write_still=True)
print(f'RENDER {time.time()-t_r:.1f}s')

# ---------------------------------------------------------------- export prep: lightmap ships as sidecar webp, UV1 = LightmapUV
for m in all_mats:
    n = m.node_tree.nodes.get('LM_BAKE')
    if n: m.node_tree.nodes.remove(n)
lmw = bpy.data.images.load(os.path.join(OUT, 'chunk_emberlight_lightmap.png'))
lmw.file_format = 'WEBP'
scene.render.image_settings.file_format = 'WEBP'; scene.render.image_settings.quality = 90
lmw.save_render(os.path.join(OUT, 'chunk_emberlight_lightmap.webp'), scene=scene)
for o in lm_objs:
    o.data.uv_layers.active = o.data.uv_layers['UVMap']
    o.data.uv_layers['UVMap'].active_render = True
scene['lightmap'] = 'chunk_emberlight_lightmap.webp'
scene['lightmapUV'] = 1
scene['lightmapIntensity'] = round(1 / scale, 4)
scene['lightmapEncoding'] = 'sRGB'
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.name = o.name.replace('.', '_')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'chunk_emberlight.blend'))

bpy.ops.object.select_all(action='DESELECT')
for o in lm_objs: o.select_set(True)
glb = os.path.join(OUT, 'chunk_emberlight.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                          export_apply=True, export_texcoords=True, export_normals=True,
                          export_tangents=False, export_materials='EXPORT', export_image_format='WEBP',
                          export_image_quality=int(os.environ.get('IMG_Q', 55)), export_lights=False, export_cameras=False,
                          export_extras=True, export_meshopt_compression_enable=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in lm_objs)
print(f'RESULT glb={os.path.getsize(glb)} tris={tris} bake_s={BAKE_S:.1f} total_s={time.time()-T:.1f}')
