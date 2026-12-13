# v5r13: play-rock sprites. Takes the Cycles renders from tools/art/rock_sprites.py (640x544, 4x the play size: a beauty pass per
# stop and a rock / crystal mask per shape), adds the glowing crack stages, a tight crystal glow and the dark outline, and packs one
# webp atlas per stop: public/art/meteors/play/<stop>.webp (6 x 5 frames of 140 x 124) + rocks.json (frame map, anchor).
# python3 rock_post.py <render dir> <public dir>
import sys, os, json, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
SRC, PUB = sys.argv[1], sys.argv[2]
PAL = json.load(open(os.path.join(SRC, '..', 'pal.json')))
CROP = (108, 72, 556, 468); K = 1 / 3.2; FW, FH = round(448 * K), round(396 * K); COLS = 6
def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))
def crack_paths(seed, mask, stage):
    # impact points on the rock, rays that grow with the stage (stage 1: short rays from one hit; stage 2: long rays + a second hit + branches)
    rnd = random.Random(seed); m = np.array(mask) > 128; ys, xs = np.nonzero(m)
    cx, cy = xs.mean(), ys.mean(); w = xs.max() - xs.min()
    def inside(x, y): xi, yi = int(x), int(y); return 0 <= yi < m.shape[0] and 0 <= xi < m.shape[1] and m[yi, xi]
    hits = [(cx - w * .1 + rnd.uniform(-8, 8), cy + w * .04 + rnd.uniform(-6, 6)), (cx + w * .22, cy + w * .02)]
    paths = []
    def ray(x, y, a, L, depth, w0):
        pts = [(x, y, w0)]; step = 15; n = max(2, int(L / step)); a0 = a
        for i in range(n):
            a = a0 + rnd.uniform(-.55, .55); x += math.cos(a) * step; y += math.sin(a) * step
            if not inside(x, y): break
            pts.append((x, y, w0 * (1 - .75 * (i + 1) / n)))
            if depth and i > 1 and rnd.random() < .2: ray(x, y, a0 + rnd.choice([-1, 1]) * rnd.uniform(.5, .9), L * .4, depth - 1, w0 * .6)
        if len(pts) > 1: paths.append(pts)
    k = 1.25 if stage >= 2 else 1
    for a in [rnd.uniform(0, 6.28) + i * 1.57 for i in range(4)]:
        ray(hits[0][0], hits[0][1], a, (w * .28 if stage == 1 else w * .46) * rnd.uniform(.8, 1.15), 0 if stage == 1 else 1, 22 * k)
    if stage >= 2:
        for a in [rnd.uniform(0, 6.28) + i * 2.1 for i in range(3)]: ray(hits[1][0], hits[1][1], a, w * .26 * rnd.uniform(.8, 1.2), 1, 18 * k)
    return paths, hits[:stage]
def draw_cracks(size, paths, hits, stage, glowc):
    S = 2; W, H = size[0] * S, size[1] * S   # drawn at 2x then reduced, so the lines stay clean; each segment tapers
    dark = Image.new('L', (W, H), 0); core = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(dark); dc = ImageDraw.Draw(core)
    for pts in paths:
        for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
            wd = (w0 + w1) / 2
            dd.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=255, width=max(2, int(wd * 1.9 * S)))
            dc.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=255, width=max(1, int(wd * .8 * S)))
            for (x, y, ww) in ((x0, y0, w0), (x1, y1, w1)):
                r = ww * .95 * S; dd.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255); r = ww * .4 * S; dc.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255)
    dark = dark.resize(size, Image.LANCZOS); core = core.resize(size, Image.LANCZOS)
    glow = core.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(12 if stage == 1 else 16))
    return dark, core, glow
def frame(stop, name, mname, stage, seed):
    pal = PAL[stop]; crys = hexrgb(pal[2]); body = hexrgb(pal[0])
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGBA')
    rm = Image.open(os.path.join(SRC, mname + '-mrock.png')).getchannel('A')
    cm = Image.open(os.path.join(SRC, mname + '-mcry.png')).getchannel('A')
    A = im.getchannel('A')
    if stage:
        body = ImageChops.subtract(A.point(lambda v: 255 if v > 128 else 0), cm.filter(ImageFilter.MaxFilter(7)))   # the rock and its straps, not the spikes
        paths, hits = crack_paths(seed, body, stage)
        dark, core, glow = draw_cracks(im.size, paths, hits, stage, crys)
        clip = body.filter(ImageFilter.MinFilter(5))
        dark = ImageChops.multiply(dark, clip); core = ImageChops.multiply(core, clip); glow = ImageChops.multiply(glow, clip.filter(ImageFilter.MaxFilter(9)))
        rgb = np.array(im).astype(np.float32)
        d = np.array(dark)[..., None] / 255.; c = np.array(core)[..., None] / 255.; g = np.array(glow)[..., None] / 255.
        rgb[..., :3] *= (1 - .55 * stage * .5 * np.array(rm)[..., None] / 255.) if False else 1   # (no overall darkening)
        rgb[..., :3] = rgb[..., :3] * (1 - d * .85) + np.array([22, 10, 6]) * d * .85
        hot = np.array(mix(crys, (255, 250, 235), .55)); gc = np.array(crys)
        rgb[..., :3] = rgb[..., :3] + gc * g * (1.1 if stage == 2 else .8)
        rgb[..., :3] = rgb[..., :3] * (1 - c) + hot * c
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
    # crystal glow: tight, behind the sprite (it rims the spikes, never a wash over the rock)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    if cm.getbbox():
        cg = cm.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .55))
        out.paste(Image.new('RGBA', im.size, crys + (255,)), (0, 0), cg)
    # dark outline: the silhouette grown by 2 px at play size
    ol = A.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1.5))
    ink = Image.new('RGBA', im.size, (7, 11, 24, 0)); ink.putalpha(ol)
    out = Image.alpha_composite(out, ink); out = Image.alpha_composite(out, im)
    return out.crop(CROP).resize((FW, FH), Image.LANCZOS)
def frames_for(stop):
    L = []
    for v in (0, 1):
        for t in (1, 2, 3):
            for st in range(t): L.append(('%s-v%d-t%d' % (stop, v, t), 'mask-v%d-t%d' % (v, t), st, v * 100 + t * 10))
    for sp in 'vpc':
        for t in (1, 2, 3):
            for st in range(t): L.append(('%s-v0-t%d-%s' % (stop, t, sp), 'mask-v0-t%d-%s' % (t, sp), st, 700 + t * 10 + ord(sp)))
    return L
os.makedirs(os.path.join(PUB, 'art/meteors/play'), exist_ok=True)
only = sys.argv[3].split(',') if len(sys.argv) > 3 else list(PAL)
for stop in only:
    F = frames_for(stop); rows = math.ceil(len(F) / COLS); at = Image.new('RGBA', (FW * COLS, FH * rows), (0, 0, 0, 0))
    for i, (n, m, st, sd) in enumerate(F):
        at.paste(frame(stop, n, m, st, sd), ((i % COLS) * FW, (i // COLS) * FH))
    at.save(os.path.join(PUB, 'art/meteors/play', stop + '.webp'), 'WEBP', quality=86, method=6); print(stop, os.path.getsize(os.path.join(PUB, 'art/meteors/play', stop + '.webp')))
# the rock body's centre and width in a frame (shape v0/v1 without crystals), so the game centres the rock, not the spikes
meta = {'fw': FW, 'fh': FH, 'cols': COLS, 'v': 2, 'base': {'v0': 0, 'v1': 6, 'sv': 12, 'sp': 18, 'sc': 24}, 'tier0': [0, 1, 3]}
for v in (0, 1):
    b = Image.open(os.path.join(SRC, 'mask-v%d-t1-mrock.png' % v)).getchannel('A').point(lambda x: 255 if x > 8 else 0).getbbox()
    meta['v%d' % v] = {'cx': round(((b[0] + b[2]) / 2 - CROP[0]) / 448, 4), 'cy': round(((b[1] + b[3]) / 2 - CROP[1]) / 396, 4), 'w': round((b[2] - b[0]) / 448, 4), 'h': round((b[3] - b[1]) / 396, 4)}
json.dump(meta, open(os.path.join(PUB, 'art/meteors/play/rocks.json'), 'w'))
print(meta)
