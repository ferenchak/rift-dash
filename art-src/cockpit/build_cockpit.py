"""Rift Breaker v5: the bridge of the Long Shot, seen from the pilot's seat.

Renders the cockpit frame only (console, canopy struts, glass gasket, HUD glows) with a
transparent windshield, so the game draws the stage sky and meteors behind it.

Headless (Blender 5.3 as a Python module, Cycles CPU; EEVEE needs a display):
  /tmp/bpyenv/bin/python art-src/cockpit/build_cockpit.py <out_dir> [phone|wide ...]
Env: CK_PREVIEW=1 renders at a quarter size with 16 samples.
Writes cockpit-<layout>.png (RGBA); convert to webp with art-src/cockpit/to_webp.py.
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector

args = [a for a in sys.argv[1:] if not a.endswith('.py')]
OUT = args[0] if args else '/tmp/ck/render'
LAYOUTS = args[1:] or ['phone', 'wide']
PREV = bool(os.environ.get('CK_PREVIEW'))
SIZES = {'phone': (1080, 2340), 'wide': (2560, 1440)}
FOV = math.radians(64)  # vertical field of view


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, base, metal=0.0, rough=0.5, emit=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    return m


def panel_mat(name, base, metal=.65, rough=.42, scale=9.0):
    """Gunmetal with fine panel seams and wear from noise, so big surfaces don't read as flat plastic."""
    m = mat(name, base, metal, rough)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    vor = N.new('ShaderNodeTexBrick'); vor.inputs['Scale'].default_value = scale * .6
    vor.inputs['Mortar Size'].default_value = .012; vor.inputs['Color1'].default_value = (1, 1, 1, 1); vor.inputs['Color2'].default_value = (1, 1, 1, 1)
    vor.inputs['Mortar'].default_value = (0, 0, 0, 1); vor.offset = 0.5
    L.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 0.6
    L.new(vor.outputs['Color'], ramp.inputs['Fac'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    L.new(ramp.outputs['Color'], bump.inputs['Height'])
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 40
    L.new(tc.outputs['Object'], noise.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough - .12; mr.inputs['To Max'].default_value = rough + .15
    L.new(noise.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    nb = N.new('ShaderNodeBump'); nb.inputs['Strength'].default_value = 0.08
    L.new(noise.outputs['Fac'], nb.inputs['Height']); L.new(nb.outputs['Normal'], bump.inputs['Normal'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    # darken seams
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*[c * .35 for c in base], 1); mix.inputs[7].default_value = (*base, 1)
    L.new(ramp.outputs['Color'], mix.inputs['Factor']); L.new(mix.outputs[2], b.inputs['Base Color'])
    return m


def prism(name, profile, x0, x1, m, bevel=.012, seg=3):
    """Extrude a (y, z) profile along x."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in profile]
    b = [bm.verts.new((x1, y, z)) for y, z in profile]
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a))); bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.data.materials.append(m)
    if bevel:
        bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = seg; bv.limit_method = 'ANGLE'
    for f in me.polygons: f.use_smooth = True
    return ob


def beam(name, p0, p1, w, d, m, bevel=.01):
    """A box beam between two points, w wide (screen-facing), d deep."""
    p0, p1 = Vector(p0), Vector(p1)
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object; ob.name = name
    v = p1 - p0
    ob.location = (p0 + p1) / 2
    ob.scale = (w, d, v.length)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized())
    ob.data.materials.append(m)
    bv = ob.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    bpy.ops.object.shade_smooth()
    return ob


def plane(name, c, sx, sy, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=c, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.scale = (sx, sy, 1)
    ob.data.materials.append(m)
    return ob


def build(layout):
    reset()
    W, H = SIZES[layout]
    if PREV: W, H = W // 4, H // 4
    asp = W / H
    th = math.tan(FOV / 2)
    sc = bpy.context.scene
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle_y = FOV if asp < 1 else math.radians(48)
    if asp >= 1: th = math.tan(math.radians(48) / 2)
    cam.rotation_euler = (math.radians(90), 0, 0)  # looking along +Y, z up
    # where things sit: depth D for the dash; screen fractions measured from the centre
    D = 2.3
    hw = D * th * asp  # half visible width at depth D
    # ---------------- materials
    gun = panel_mat('gun', (.05, .06, .09), .75, .42, 7)
    gun2 = panel_mat('gun2', (.08, .095, .14), .65, .36, 11)
    dark = mat('dark', (.008, .01, .016), .2, .72)
    rimA = mat('rimA', (.05, .02, .0), 0, .4, (1, .5, .18), 1.2)
    rubber = mat('rubber', (.015, .016, .02), 0, .8)
    teal = mat('teal', (.02, .1, .1), 0, .3, (.31, .84, .78), 2.2)
    tealS = mat('tealS', (.01, .04, .05), 0, .25, (.12, .42, .46), .55)
    amber = mat('amber', (.1, .05, .01), 0, .3, (1, .55, .2), 2.2)
    red = mat('red', (.1, .01, .02), 0, .3, (1, .23, .36), 2)
    glassrim = mat('glassrim', (.02, .04, .06), 0, .2, (.45, .8, 1), 1.4)
    # ---------------- console (dashboard) across the bottom
    zt = -D * th * (0.42 if asp < 1 else 0.52)    # top edge of the dash in the frame
    prof = [(1.05, zt - .55), (1.15, zt - .3), (1.45, zt - .17), (D + .1, zt), (D + .22, zt + .03), (D + .26, zt - .06), (D + .3, zt - 2.5), (1.05, zt - 2.5)]
    X = hw * 2.2
    prism('dash', prof, -X, X, gun, .02)
    # glare shield lip (rubber)
    prism('lip', [(D + .08, zt + .005), (D + .3, zt + .045), (D + .32, zt + .005), (D + .1, zt - .02)], -X, X, rubber, .006)
    # front armrest rail
    prism('rail', [(1.0, zt - .58), (1.12, zt - .5), (1.2, zt - .6), (1.08, zt - .7)], -X, X, gun2, .02)
    # instrument bays on the slope: left and right screens, a row of keys; the middle stays calm for the Start button
    def onslope(x, t, w, h, m, lift=.004):
        y = 1.45 + (D - 1.45) * t
        z = (zt - .17) + .17 * t + lift
        ang = math.atan2(.17, D - 1.45)
        return plane('p', (x, y, z), w, h, m, (ang, 0, 0))
    sx = hw * (0.62 if asp < 1 else 0.55)
    sw = hw * (0.42 if asp < 1 else 0.3)
    for s in (-1, 1):
        onslope(s * sx, .55, sw * 1.12, .42, dark, .006)            # bezel
        onslope(s * sx, .55, sw, .34, tealS if s < 0 else tealS, .009)  # screen glow
        for i in range(5):                                       # bar graph lines on the screen
            onslope(s * sx - sw * .35 + i * sw * .17, .5, sw * .06, .08 + .05 * ((i * 7 + (s > 0)) % 3), teal if s < 0 else amber, .012)
        for i in range(6):                                       # key row
            onslope(s * sx - sw * .45 + i * sw * .18, .14, sw * .1, .06, [teal, amber, dark, dark, red, teal][(i + (s > 0) * 2) % 6], .01)
    # centre: launch bay hatch outline with hazard stripes, dim so the Start button owns it
    onslope(0, .45, hw * .62, .56, rimA, .003)   # launch bay rim (amber), the Start button sits here
    onslope(0, .45, hw * .6, .53, dark, .005)
    for i in range(9):
        onslope(-hw * .24 + i * hw * .06, .12, hw * .025, .05, amber if i % 2 == 0 else dark, .008)
    # ---------------- canopy: two A-pillars, a top bow, a gasket glow along the glass edge
    top = D * th * (0.86 if asp < 1 else 0.8)
    px = hw * (1.04 if asp < 1 else 0.86)
    for s in (-1, 1):
        a = (s * px, D + .2, zt + .02); b = (s * px * (.94 if asp < 1 else .8), D + .2, top)
        beam('pillar', a, b, .16 if asp < 1 else .26, .22, gun, .02)
        beam('pillarIn', (a[0] - s * .11, a[1] - .1, a[2] + .05), (b[0] - s * .1, b[1] - .1, b[2] - .02), .02, .02, glassrim, .004)
        # rivets
        for i in range(9):
            t = (i + .5) / 9
            p = Vector(a).lerp(Vector(b), t)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.012, location=(p.x - s * .06, p.y - .12, p.z), segments=10, ring_count=6)
            bpy.context.object.data.materials.append(gun2)
        # side cheek panels (only seen on wide)
        if asp >= 1:
            prism('cheek', [(1.0, zt), (D + .2, zt + .02), (D + .2, top), (1.0, top + .4)], s * px * 1.02, s * hw * 2, gun2, .02)
    # top bow: slightly arched bar with a grab handle
    n = 14
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        f = lambda t: (-px * .9 + 2 * px * .9 * t, D + .2, top + .05 * math.sin(math.pi * t))
        beam('bow', f(t0), f(t1), .18, .2 if asp < 1 else .24, gun, .0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, D + .05, top + .18)); ob = bpy.context.object
    ob.scale = (hw * 4, .4, .3); ob.data.materials.append(gun2)
    beam('gasketT', (-px * .74, D + .08, top - .095), (px * .74, D + .08, top - .095), .015, .015, glassrim, .003)
    beam('gasketB', (-px * .95, D + .12, zt + .05), (px * .95, D + .12, zt + .05), .012, .012, glassrim, .003)
    # a small amber warning lamp on each pillar foot
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.03, location=(s * px * .93, D + .05, zt + .1))
        bpy.context.object.data.materials.append(amber if s > 0 else teal)
    for s in (-1, 1):
        bx = s * hw * (0.9 if asp < 1 else 0.62)
        beam('lever', (bx, 1.5, zt - .2), (bx + s * .02, 1.62, zt + .02), .035, .035, gun2, .01)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.04, location=(bx + s * .02, 1.62, zt + .04)); bpy.context.object.data.materials.append(red if s < 0 else rubber)
    for i in range(12):
        x = -px * .6 + i * px * .11
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, D - .05, top + .02)); ob = bpy.context.object
        ob.scale = (.025, .03, .05); ob.data.materials.append([teal, dark, dark, amber][i % 4])
    # ---------------- lights: cool starlight through the glass, a warm cabin fill from behind, teal spill
    def area(name, loc, rot, size, energy, col):
        l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = col
        o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)
    area('sky', (0, D + 3, 1.6), (math.radians(-120), 0, 0), 4, 170, (.78, .86, 1))
    area('rimL', (-hw * 2, D + 1, .4), (math.radians(-100), math.radians(-40), 0), 2, 120, (.55, .7, 1))
    area('fill', (0, -.6, .5), (math.radians(70), 0, 0), 3, 30, (1, .7, .45))
    area('teal', (0, 1.4, zt + .4), (math.radians(180), 0, 0), 1.5, 25, (.3, .85, .8))
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.01, .012, .02, 1)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .4
    # ---------------- render
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, H; r.film_transparent = True
    sc.cycles.device = 'CPU'; sc.cycles.samples = 16 if PREV else 96; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    os.makedirs(OUT, exist_ok=True)
    r.filepath = os.path.join(OUT, 'cockpit-' + layout + ('-prev' if PREV else '') + '.png')
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'cockpit-' + layout + '.blend'))
    print('wrote', r.filepath)


for lay in LAYOUTS:
    build(lay)
