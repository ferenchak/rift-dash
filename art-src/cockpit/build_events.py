"""Rift Breaker v5: voyage event pictures, composited from the game's own renders and seen through the bridge glass.
  python3 art-src/cockpit/build_events.py <public dir> <cockpit render dir> <planet render dir>
Each picture: the stage sky (art/bg/<stage>-far.webp), the scene's subject (Blender planets, cosmic and meteor renders,
ships, crew portraits), light (glows, rays, streaks) and the cockpit frame (cockpit-wide.png) on top, so all events
read as one set: what the crew sees from the seat. Writes public/art/events/<id>.webp at 960x540."""
import sys, os, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance

PUB, CKD, PLD = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 960, 540
A = lambda p: Image.open(os.path.join(PUB, 'art', p)).convert('RGBA')
# v5r25: the planets are discs cut from the painted Gemini stop backdrops (art-src/gemini/bg, the same set as the route, story and
# cinematics), not the old Blender planet renders; the black hole keeps its render (its ring runs off the painting)
PAINTED = {'stream': 'earth', 'belt': 'mars', 'ice': 'neptune', 'centauri': 'colony', 'jupiter': 'jupiter'}
def painted_disc(k):
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'art', 'gemini'))
    import route_bg as RB
    a = RB.load(k); Hh, Ww, _ = a.shape; cx, cy, r = RB.DISC[k]; n = int(2 * r + 8)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32); X = xs - n / 2 + cx; Y = ys - n / 2 + cy; d = np.hypot(X - cx, Y - cy)
    # outside the painting: mirrored across the cut edge, pulled in to the same radius (always planet, never sky)
    xm = np.where(X < 0, -X, np.where(X > Ww - 1, 2 * (Ww - 1) - X, X)); ym = np.where(Y > Hh - 1, 2 * (Hh - 1) - Y, np.where(Y < 0, -Y, Y))
    dm = np.hypot(xm - cx, ym - cy) + 1e-3; f = np.minimum(1, np.minimum(d, r * .985) / dm)
    rgb = RB.bilinear(a, cx + (xm - cx) * f, cy + (ym - cy) * f)
    q = np.clip(d / r, 0, 1); rgb *= (1 - .22 * np.clip((q - .82) / .18, 0, 1) ** 1.5)[..., None]
    if k in RB.NIGHT:   # Earth: past the painting its night side (mirrored continents read as a pattern), the painted side fading into it
        out = ((X < 0) | (X > Ww - 1) | (Y > Hh - 1)).astype(np.float32); out = RB.nd.gaussian_filter(out, 40)[..., None] if hasattr(RB, 'nd') else out[..., None]
        out = np.clip(out * 2, 0, 1); rim = np.asarray(RB.LIMB[k], np.float32) * (.5 * np.exp(-((r - d) / (r * .02)) ** 2))[..., None]
        rgb = rgb * (1 - out) + (np.asarray([7, 9, 16], np.float32) + rim) * out
    al = np.clip((r - d) / 2.5, 0, 1) * 255
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8), 'RGBA')
_PLC = {}
def PL(s):
    if s in PAINTED:
        if s not in _PLC: _PLC[s] = painted_disc(PAINTED[s])
        return _PLC[s]
    return Image.open(os.path.join(PLD, 'planet-%s.png' % s)).convert('RGBA')


def sky(stage, tint=None):
    im = A('bg/%s-far.webp' % stage)
    s = max(W / im.width, H / im.height); im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    im = ImageEnhance.Brightness(im).enhance(1.25)
    if tint:
        im = Image.blend(im, Image.new('RGBA', (W, H), tint + (255,)), .12)
    return im


def put(base, im, cx, cy, size, rot=0, alpha=1.0, shadow=True):
    im = im.copy(); k = size / max(im.size); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1: im.putalpha(im.getchannel('A').point(lambda a: int(a * alpha)))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda a: int(a * .55)))
        sh = sh.filter(ImageFilter.GaussianBlur(10)); base.alpha_composite(sh, (int(cx - im.width / 2 + 6), int(cy - im.height / 2 + 10)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def glow(base, cx, cy, r, col, strength=1.0):
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for i in range(24, 0, -1):
        rr = r * i / 24; a = int(255 * strength * (1 - i / 24) ** 2)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col + (a,))
    g = g.filter(ImageFilter.GaussianBlur(r / 10 + 1))
    add = Image.new('RGB', (W, H)); add.paste(g.convert('RGB'), mask=g.getchannel('A'))
    rgb = ImageChops.add(base.convert('RGB'), add); base.paste(rgb.convert('RGBA'))


def streaks(base, n, col, ang, length, seed=1, box=(0, 0, W, H), width=2):
    r = random.Random(seed); g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for _ in range(n):
        x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3]); L = length * r.uniform(.4, 1)
        dx, dy = math.cos(ang) * L, math.sin(ang) * L
        for k in range(8):
            a = int(200 * (k + 1) / 8 * r.uniform(.5, 1))
            d.line((x + dx * k / 8, y + dy * k / 8, x + dx * (k + 1) / 8, y + dy * (k + 1) / 8), fill=col + (a,), width=width)
    base.alpha_composite(g.filter(ImageFilter.GaussianBlur(.6)))


def rays(base, cx, cy, col, n=14, seed=2, strength=.35):
    r = random.Random(seed); g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for i in range(n):
        a = i / n * 2 * math.pi + r.uniform(-.1, .1); w = r.uniform(.02, .06); L = r.uniform(.7, 1.3) * W
        d.polygon([(cx, cy), (cx + math.cos(a - w) * L, cy + math.sin(a - w) * L), (cx + math.cos(a + w) * L, cy + math.sin(a + w) * L)], fill=col + (int(255 * strength * r.uniform(.4, 1)),))
    base.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))


CK = None
def frame(base):
    """The bridge glass: the wide cockpit render, window centred, dash along the bottom."""
    global CK
    if CK is None:
        ck = Image.open(os.path.join(CKD, 'cockpit-wide.png')).convert('RGBA')
        k = 1300 / ck.width; CK = ck.resize((1300, int(ck.height * k)), Image.LANCZOS)
    y = int(H - 26 - CK.height * .73)
    base.alpha_composite(CK, ((W - CK.width) // 2, y))
    v = Image.new('L', (W, H), 0); d = ImageDraw.Draw(v); d.ellipse((-W * .25, -H * .35, W * 1.25, H * 1.25), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(80)); dark = Image.new('RGBA', (W, H), (3, 5, 12, 255))
    base.paste(Image.composite(base, dark, v))


def ev_flare(b):
    put(b, PL('stream'), 640, 600, 820, shadow=False); glow(b, 200, 130, 380, (255, 150, 60), 1.0); rays(b, 200, 130, (255, 190, 120), seed=3, strength=.5)
    put(b, A('cosmic/star-sun.webp'), 200, 130, 230, shadow=False); streaks(b, 70, (255, 200, 140), math.radians(25), 200, 4)   # v5r25: the sun itself (cosmic/flare.webp is the power-up badge now)
def ev_probe(b):
    glow(b, 500, 250, 320, (90, 140, 200), .6); put(b, A('meteors/m-key-ice.webp'), 480, 260, 420, rot=-18)
    streaks(b, 14, (200, 225, 255), math.radians(100), 50, 5)
def ev_tug(b):
    put(b, PL('belt'), 820, 120, 240, shadow=False); glow(b, 470, 250, 220, (255, 170, 90), .35)
    put(b, A('ships/ship-hauler.webp'), 460, 270, 500, rot=12); glow(b, 560, 215, 30, (255, 80, 90), 1.0)
def ev_jupiter(b):
    put(b, PL('jupiter'), 560, 330, 760, shadow=False); put(b, A('meteors/m-s-type.webp'), 200, 150, 70, rot=20)
    streaks(b, 18, (255, 220, 170), math.radians(160), 120, 7)
def ev_gully(b):
    put(b, PL('belt'), 760, 170, 200, shadow=False)
    sc = Image.new('RGBA', (360, 300), (8, 30, 34, 230)); d = ImageDraw.Draw(sc); d.rectangle((0, 0, 359, 299), outline=(79, 214, 200, 255), width=4)
    for y in range(0, 300, 6): d.line((0, y, 360, y), fill=(79, 214, 200, 22))
    g = A('full/gully.webp'); k = 300 / g.height; g = g.resize((int(g.width * k), 300), Image.LANCZOS); sc.alpha_composite(g, ((360 - g.width) // 2, 10))
    glow(b, 420, 240, 260, (79, 214, 200), .35); put(b, sc, 420, 240, 360, rot=-3)
def ev_breach(b):
    put(b, PL('ice'), 800, 110, 220, shadow=False); streaks(b, 50, (210, 230, 255), math.radians(200), 120, 9)
    glow(b, 430, 250, 260, (255, 110, 60), .7); glow(b, 430, 250, 50, (255, 255, 230), 1.0)
    r = random.Random(5); g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for i in range(13):   # cracks in the glass round the hole
        a = i / 13 * 2 * math.pi + r.uniform(-.2, .2); x, y = 430, 250
        for k in range(5):
            L = r.uniform(25, 55); a += r.uniform(-.35, .35); nx, ny = x + math.cos(a) * L, y + math.sin(a) * L
            d.line((x, y, nx, ny), fill=(230, 245, 255, 210 - k * 35), width=3 - k // 2); x, y = nx, ny
    for rr in (60, 110): d.arc((430 - rr, 250 - rr, 430 + rr, 250 + rr), 0, 360, fill=(230, 245, 255, 70), width=2)
    b.alpha_composite(g.filter(ImageFilter.GaussianBlur(.7)))
def ev_ice(b):
    put(b, PL('ice'), 820, 110, 260, shadow=False); glow(b, 450, 260, 260, (160, 220, 255), .45)
    put(b, A('meteors/m-water-ice.webp'), 450, 270, 420, rot=-10); put(b, A('meteors/m-crystal-ice.webp'), 690, 340, 110, rot=25)
def ev_letter(b):
    put(b, PL('centauri'), 300, 620, 760, shadow=False); glow(b, 600, 200, 220, (79, 214, 200), .5)
    sc = Image.new('RGBA', (300, 190), (8, 30, 34, 220)); d = ImageDraw.Draw(sc); d.rounded_rectangle((0, 0, 299, 189), 16, outline=(79, 214, 200, 255), width=4)
    for i, w in enumerate((220, 250, 180, 240, 120)): d.rounded_rectangle((24, 30 + i * 28, 24 + w, 42 + i * 28), 6, fill=(170, 240, 230, 150))
    d.ellipse((230, 120, 270, 160), fill=(255, 90, 100, 230)); d.polygon([(250, 118), (258, 104), (262, 112)], fill=(110, 220, 140, 255))
    put(b, sc, 600, 200, 300, rot=4)
def ev_tidal(b):
    rays(b, 470, 230, (255, 150, 70), n=22, seed=4, strength=.25); glow(b, 470, 230, 300, (255, 140, 60), .6)
    put(b, PL('sgra'), 470, 230, 440, shadow=False); streaks(b, 70, (255, 200, 150), math.radians(-20), 140, 11)
def ev_comet(b):
    t = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.polygon([(400, 300), (W - 40, 20), (W - 20, 240)], fill=(170, 210, 255, 150)); d.polygon([(400, 300), (W - 120, 0), (W - 60, 60)], fill=(255, 230, 200, 90))
    t = t.filter(ImageFilter.GaussianBlur(28)); b.alpha_composite(t)
    glow(b, 380, 300, 240, (190, 220, 255), .8); put(b, A('meteors/m-dark-comet.webp'), 370, 310, 300, rot=15)
    streaks(b, 70, (220, 240, 255), math.radians(-28), 120, 12, box=(420, 20, W - 60, 300))
def ev_silence(b):
    glow(b, 480, 190, 60, (255, 240, 210), 1.0)
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for i in range(1, 8): r = i * 50; d.arc((480 - r, 200 - r, 480 + r, 200 + r), 195, 345, fill=(79, 214, 200, int(230 / (1 + i * .5))), width=5)
    b.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.5))); put(b, A('meteors/m-oort.webp'), 760, 300, 110, rot=-25)
def ev_approach(b):
    glow(b, 200, 90, 160, (255, 120, 80), .9); put(b, A('cosmic/star-red.webp'), 200, 90, 90, shadow=False)
    put(b, PL('centauri'), 560, 400, 560, shadow=False); glow(b, 600, 230, 18, (79, 214, 200), 1.0)
def ev_pflare(b):
    rays(b, 330, 180, (255, 120, 80), n=16, seed=8, strength=.4); glow(b, 330, 180, 360, (255, 90, 60), 1.0)
    put(b, A('cosmic/star-red.webp'), 330, 180, 200, shadow=False); streaks(b, 60, (255, 170, 130), math.radians(20), 180, 13)

EV = {'flare': ('stream', ev_flare), 'probe': ('stream', ev_probe), 'tug': ('belt', ev_tug), 'jupiter': ('belt', ev_jupiter),
      'gully': ('belt', ev_gully), 'breach': ('ice', ev_breach), 'ice': ('ice', ev_ice), 'letter': ('centauri', ev_letter),
      'tidal': ('dark', ev_tidal), 'comet': ('dark', ev_comet), 'silence': ('dark', ev_silence), 'approach': ('centauri', ev_approach),
      'pflare': ('centauri', ev_pflare)}
os.makedirs(os.path.join(PUB, 'art', 'events'), exist_ok=True)
for k, (st, fn) in EV.items():
    if len(sys.argv) > 4 and k not in sys.argv[4:]: continue
    b = sky(st); fn(b); frame(b)
    b.convert('RGB').save(os.path.join(PUB, 'art', 'events', k + '.webp'), 'WEBP', quality=80, method=6)
    print(k)
