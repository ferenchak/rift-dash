# v5r21: the strap gets a highlight and an edge from its own mask (mband); cracks are light lines with a hot core (no near-black
# line), visible from the first hit.
# v5r19: the volatile rock's marker is a molten core with red spikes (rock_sprites.py hotcore); the first crack is a thicker, glowing line.
# v5r18: specials carry a glyph-cut gem (no painted glyph); the first crack stage is thicker and lighter.
# v5r14: wider, brighter crack stages (stage 2 crosses the whole rock from two impacts, so hit 0, 1 and 2 read apart at 40 px), a thin
# warm rim on the lit edge of every rock, and the special marker (gem) glows in its kind's colour with a small dark glyph
# (ore a diamond, power-up a plus, volatile a cross) so the kind does not rest on colour alone.
# v5r13: play-rock sprites. Takes the Cycles renders from tools/art/rock_sprites.py (640x544, 4x the play size: a beauty pass per
# stop and a rock / crystal mask per shape), adds the glowing crack stages, a tight crystal glow and the dark outline, and packs one
# webp atlas per stop: public/art/meteors/play/<stop>.webp (6 x 5 frames of 140 x 124) + rocks.json (frame map, anchor).
# python3 rock_post.py <render dir> <public dir>
import sys, os, json, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
SRC, PUB = sys.argv[1], sys.argv[2]
PAL = json.load(open(os.path.join(SRC, '..', 'pal.json')))
SPEC = {'v': '#ffc14a', 'p': '#4cf0a6', 'c': '#ff3b30'}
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
    def ray(x, y, a, L, depth, w0):   # v5r16: short, kinked steps (jagged, never a straight spoke)
        pts = [(x, y, w0)]; step = 9; n = max(3, int(L / step)); a0 = a
        for i in range(n):
            a = a0 + rnd.uniform(-.85, .85) + (rnd.choice([-1, 1]) * .9 if rnd.random() < .18 else 0); x += math.cos(a) * step * rnd.uniform(.7, 1.3); y += math.sin(a) * step * rnd.uniform(.7, 1.3)
            if not inside(x, y): break
            pts.append((x, y, w0 * (1 - .75 * (i + 1) / n)))
            if depth and i > 1 and rnd.random() < .2: ray(x, y, a0 + rnd.choice([-1, 1]) * rnd.uniform(.5, .9), L * .4, depth - 1, w0 * .6)
        if len(pts) > 1: paths.append(pts)
    # v5r23: the two hit stages read apart at 40 px: hit 1 is one short starburst (three rays, a third of the rock); hit 2 is a fracture
    # right across the rock from two impacts, longer and branching, drawn in a hotter orange (draw_cracks/frame)
    k = 1.9 if stage >= 2 else 2.6   # v5r18: the first crack is thicker, so it reads at 40 px; v5r19: thicker again (t2 Jupiter/Saturn)
    # v5r16: three uneven rays from the first hit (no even spacing, so the first crack never reads as a plus or a star)
    a0 = rnd.uniform(0, 6.28)
    for a, f in [(a0, 1.0), (a0 + rnd.uniform(1.9, 2.6), rnd.uniform(.55, .8)), (a0 + rnd.uniform(3.6, 4.4), rnd.uniform(.4, .7))]:
        ray(hits[0][0], hits[0][1], a, (w * .42 if stage == 1 else w * .7) * f, 1 if stage == 1 else 2, 10 * k)
    if stage >= 2:
        for a in [rnd.uniform(0, 6.28) + i * 1.3 for i in range(5)]: ray(hits[1][0], hits[1][1], a, w * .42 * rnd.uniform(.85, 1.2), 2, 9 * k)
    return paths, hits[:stage]
def draw_cracks(size, paths, hits, stage, glowc):
    S = 2; W, H = size[0] * S, size[1] * S   # drawn at 2x then reduced, so the lines stay clean; each segment tapers
    dark = Image.new('L', (W, H), 0); core = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(dark); dc = ImageDraw.Draw(core)
    for pts in paths:
        for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
            wd = (w0 + w1) / 2
            dd.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=255, width=max(2, int(wd * 1.8 * S)))
            dc.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=255, width=max(1, int(wd * .62 * S)))   # v5r24: a thin hot core inside a broad dark line   # v5r21: a wide light core, a thin dark lip
            for (x, y, ww) in ((x0, y0, w0), (x1, y1, w1)):
                r = ww * .9 * S; dd.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255); r = ww * .31 * S; dc.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=255)
    dark = dark.resize(size, Image.LANCZOS); core = core.resize(size, Image.LANCZOS)
    glow = core.filter(ImageFilter.GaussianBlur(3 if stage == 1 else 4))   # v5r24: the glow stays inside the line (a wide orange glow read as rust)   # v5r21: a tight glow, so the crack stays a line at 40 px
    return dark, core, glow
def frame(stop, name, mname, stage, seed):
    pal = PAL[stop]; crys = hexrgb(pal[2]); body = hexrgb(pal[0])
    dn = os.path.join(SRC, name + '-d%d.png' % stage)   # v5r20: each hit stage has its own render (chunk out, darker)
    im = Image.open(dn if stage and os.path.exists(dn) else os.path.join(SRC, name + '.png')).convert('RGBA')
    rm = Image.open(os.path.join(SRC, mname + '-mrock.png')).getchannel('A')
    cm = Image.open(os.path.join(SRC, mname + '-mcry.png')).getchannel('A')
    mp = os.path.join(SRC, mname + '-mmark.png'); mk = Image.open(mp).getchannel('A') if os.path.exists(mp) else None
    spc = SPEC.get(name.rsplit('-', 1)[-1]) if mk else None
    A = im.getchannel('A')
    bp = os.path.join(SRC, mname + '-mband.png')
    if os.path.exists(bp):   # v5r21: the steel strap: lifted a step, a thin dark edge and a bright highlight on its lit (upper-left) side
        bm = ImageChops.multiply(Image.open(bp).getchannel('A').point(lambda v: 255 if v > 110 else 0), A.point(lambda v: 255 if v > 128 else 0))
        if bm.getbbox():
            ed = ImageChops.subtract(bm, bm.filter(ImageFilter.MinFilter(7))).filter(ImageFilter.GaussianBlur(1.2))
            hl = ImageChops.multiply(ImageChops.subtract(bm, ImageChops.offset(bm, 7, 10)).filter(ImageFilter.GaussianBlur(2.2)), bm.filter(ImageFilter.MinFilter(3)))
            rgb = np.array(im).astype(np.float32); b_ = np.array(bm.filter(ImageFilter.GaussianBlur(1)))[..., None] / 255.
            e_ = np.array(ed)[..., None] / 255.; h_ = np.array(hl)[..., None] / 255.
            # v5r25: the strap is dark gunmetal now: no lift, the dark edge kept, and a softer, tinted highlight (it must stay under the core)
            rgb[..., :3] = rgb[..., :3] * (1 - .6 * e_) + np.array([6, 9, 18]) * .6 * e_
            rgb[..., :3] = rgb[..., :3] * (1 - .45 * h_) + np.array(mix(hexrgb(pal[1]), (255, 255, 255), .55)) * .45 * h_
            im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
    if stage:
        body = ImageChops.subtract(A.point(lambda v: 255 if v > 128 else 0), cm.filter(ImageFilter.MaxFilter(7)))
        if mk: body = ImageChops.subtract(body, mk.filter(ImageFilter.MaxFilter(9)))   # the rock and its straps, not the spikes
        paths, hits = crack_paths(seed, body, stage)
        dark, core, glow = draw_cracks(im.size, paths, hits, stage, crys)
        clip = body.filter(ImageFilter.MinFilter(5))
        dark = ImageChops.multiply(dark, clip); core = ImageChops.multiply(core, clip); glow = ImageChops.multiply(glow, clip.filter(ImageFilter.MaxFilter(9)))
        rgb = np.array(im).astype(np.float32)
        d = np.array(dark)[..., None] / 255.; c = np.array(core)[..., None] / 255.; g = np.array(glow)[..., None] / 255.
        rgb[..., :3] *= (1 - .55 * stage * .5 * np.array(rm)[..., None] / 255.) if False else 1   # (no overall darkening)
        dk = .94   # v5r24: dark crack lines (near-black) with a glowing core, on both stages; was .6/.7
        # v5r21: the crack is a light, glowing line (the review could not see the dark hit-1 crack at 40 px); a thin dark lip keeps its edge   # v5r20: deeper cracks (near-black lines on every stage)   # v5r18: stage 1 is a lighter line: a softer dark edge round a bright core
        rgb[..., :3] = rgb[..., :3] * (1 - d * dk) + np.array([12, 6, 8]) * d * dk   # v5r16: the crack is a dark line first, the glow only faint inside it
        c = c * 1.0; g = g * .35   # v5r19: the first crack glows (it was a faint line on the pale rocks)
        hot = np.array(mix(crys, (255, 252, 240), .6)) if stage == 1 else np.array((255, 196, 96)); gc = np.array(mix(crys, (255, 240, 200), .25)) if stage == 1 else np.array((255, 130, 50))   # v5r23: hit 2 burns orange (hit 1 stays the crystal's white-hot)
        rgb[..., :3] = rgb[..., :3] * (1 - (0 if os.path.exists(dn) else (.12 if stage == 1 else .26)) * np.array(clip)[..., None] / 255.) + gc * g * (1.5 if stage == 2 else 1.1)   # v5r20: the darkening per hit is in the render now   # stage 2 also darkens the rock a step
        rgb[..., :3] = rgb[..., :3] * (1 - c) + hot * c
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
    # crystal glow: tight, behind the sprite (it rims the spikes, never a wash over the rock)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    if cm.getbbox():
        cg = cm.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .55))
        out.paste(Image.new('RGBA', im.size, crys + (255,)), (0, 0), cg)
    if mk and spc:   # the marker: a glow in the kind's colour round the gem, and the kind's glyph on it
        kc = hexrgb(spc); mg = mk.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * .55)))   # v5r20: a soft light round the 3D canister, not a halo disc
        out.paste(Image.new('RGBA', im.size, kc + (255,)), (0, 0), mg)
        # v5r18: the gem itself is cut in the kind's glyph (rock_sprites.py), so no glyph is painted on top
        # a soft light from the gem onto the rock round it (added on top, inside the silhouette)
        hal = np.array(mk.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(10)), np.float32)[..., None] / 255. * .22
        rgb = np.array(im).astype(np.float32); rgb[..., :3] = rgb[..., :3] + np.array(kc) * hal * (rgb[..., 3:] / 255.); im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
    # v5r23: rim-lit crystals: a bright cool line on each crystal's lit edge and a dark ink line under it, so the cluster reads as
    # separate lit spikes at 40 px (it smudged into one cyan patch)
    if cm.getbbox():
        cs = cm.point(lambda v: 255 if v > 120 else 0)
        ce = ImageChops.multiply(ImageChops.subtract(cs, ImageChops.offset(cs, 4, 5)).filter(ImageFilter.GaussianBlur(1.1)), A.point(lambda v: 255 if v > 100 else 0))
        cd = ImageChops.subtract(cs, ImageChops.offset(cs, -4, -5)).filter(ImageFilter.GaussianBlur(1.2))
        rgb = np.array(im).astype(np.float32); e_ = np.array(ce)[..., None] / 255. * .9; d_ = np.array(cd)[..., None] / 255. * .55
        rgb[..., :3] = rgb[..., :3] * (1 - d_) + np.array([6, 10, 22]) * d_
        rgb[..., :3] = rgb[..., :3] * (1 - e_) + np.array(mix(crys, (255, 255, 255), .75)) * e_; im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
    # thin warm rim: the lit (upper-left) edge of the silhouette, about 1 px at play size
    sol = A.point(lambda v: 255 if v > 100 else 0)
    edge = ImageChops.subtract(sol, ImageChops.offset(sol, 5, 6)).filter(ImageFilter.GaussianBlur(1.6))
    edge = ImageChops.multiply(edge, sol.filter(ImageFilter.MinFilter(3)))
    rgb = np.array(im).astype(np.float32); e = np.array(edge)[..., None] / 255. * .75
    rgb[..., :3] = rgb[..., :3] * (1 - e) + np.array([255, 214, 150]) * e; im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGBA')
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
    for sp in ('' if stop.startswith('gold') else 'vpc'):   # v5r32: the gold atlas holds the two plain shapes only (frames 0-11)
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
b = Image.open(os.path.join(SRC, 'mask-v0-t1-v-mmark.png')).getchannel('A').point(lambda x: 255 if x > 128 else 0).getbbox()
meta['pal'] = {k: '#%02x%02x%02x' % mix(hexrgb(v[0]), (255, 255, 255), .12) for k, v in PAL.items()}   # shard colour per stop (index.html, field3d.js)
meta['mk'] = {'cx': round(((b[0] + b[2]) / 2 - CROP[0]) / 448, 4), 'cy': round(((b[1] + b[3]) / 2 - CROP[1]) / 396, 4), 'r': round((b[2] - b[0]) / 2 / 448, 4)}
json.dump(meta, open(os.path.join(PUB, 'art/meteors/play/rocks.json'), 'w'))
print(meta)
