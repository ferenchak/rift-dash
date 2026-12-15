# v5r34: the story probe art re-rendered toon (flat cel tones, ink outline), same model, camera and composition as
# art-src/fleet/build_fleet.py (which shoots it with EEVEE; the bpy module here has no EGL, so this uses Cycles).
#   /tmp/bpyenv/bin/python tools/art/toon_probe.py <public dir>
# -> art/story/probe.webp, art/story/probe-tumble.webp (1024 RGBA). The choice card art (art/events/probe.webp) comes
#    from tools/art/probe_pbr.py with TOON=1, then tools/art/probe_card.py.
import bpy, sys, os, math, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
PUB = sys.argv[-1]
FLEET = os.path.join(ROOT, 'art-src', 'fleet', 'build_fleet.py')
sys.argv = [FLEET, '--', tempfile.mkdtemp(), 'none']            # define the fleet helpers; build nothing
g = {'__file__': FLEET, '__name__': 'fleet'}
exec(compile(open(FLEET).read(), FLEET, 'exec'), g)
sys.path.insert(0, HERE); import toon_kit
from mathutils import Vector

def shoot_toon(path, d, size=1024, pad=0.8, lens=50):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr, rad = (lo + hi) / 2, (hi - lo).length / 2
    for o in [o for o in bpy.context.scene.objects if o.type in ('LIGHT', 'CAMERA')]:
        bpy.data.objects.remove(o)
    cam = g['camera'](lens); g['aim'](cam, ctr, d, rad * pad / math.tan(cam.data.angle / 2))
    cam.data.clip_start, cam.data.clip_end = rad * 0.05, rad * 50
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMP', 48)); sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.film_transparent = True
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    toon_kit.toonify(px=float(os.environ.get('INK', 2.2)), key_from=(1.0, -1.4, 1.0), rim_from=(-1.3, 0.6, 0.2))
    im = sc.render.image_settings; im.file_format = 'WEBP'; im.color_mode = 'RGBA'; im.quality = 90
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

g['reset'](); o = g['probe']()
o.rotation_euler = (math.radians(14), math.radians(-10), 0)
shoot_toon(os.path.join(PUB, 'art/story/probe.webp'), (0.6, -1.0, 0.25))
o.rotation_euler = (math.radians(28), math.radians(-38), math.radians(42))       # a gentle tumble
shoot_toon(os.path.join(PUB, 'art/story/probe-tumble.webp'), (0.6, -1.0, 0.25))
