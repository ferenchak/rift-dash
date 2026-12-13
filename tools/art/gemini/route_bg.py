# v5r24: the stop backdrops from the painted Gemini skies (art-src/gemini/bg/<id>.webp, 1026x1822, planet in the lower half).
# phone  public/art/route/route-<id>.webp      1080x2340 cover-crop (mild unsharp after the 1.28x upscale)
# half   public/art/route/route-<id>-c.webp    540x1170
# wide   public/art/route/route-<id>-wide.webp 1920x1080: the painting at its own aspect in the middle (never stretched), fading
#        over its outer 270 px into a sky built from its own colours (sun lifted out, fresh stars); inside the planet's circle
#        a night side with a faint rim, so the planet stays a whole circle; a soft vignette darkens the outer sides.
# ret    route-<id>-ret[-wide].webp for RETLOW stops: the same with the planet lower in the frame.
# v5r25: Moon and Mars get a painted pass inside their disc (toon.py: edge-preserving flats, soft luminance bands), so they sit
#        with the toon set instead of reading as photos; on the wide cuts the disc outside the painting is the painting's own
#        surface mirrored across the cut edge and shaded off toward the limb (no dark night-side ring round the planet);
#        kuiper.webp is the newer painted Pluto (Gemini, v5r25).
# v5r27: moon.webp and kuiper.webp are new toon paintings (Gemini; Moon cream and lavender with clean craters, Pluto peach with
#        the heart), already painted, so neither gets a toon pass; their planet is wider than the frame (like Earth's), fitted
#        to the top limb (cx 513, cy 1605, r 755), and the wide cuts carry the disc on past the painting's sides.
# v5r28: mars.webp is a toon painting (Gemini: polar cap, two small moons, cartoon sun), wider than the frame like the Moon's
#        (limb fit cx 513, cy 1606, r 755), so no toon pass; kuiper.webp is the same Pluto with a toon Charon.
# usage: python3 tools/art/gemini/route_bg.py [ids...]   (prints the RET_DISC values for cine3d.js)
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toon import toon
from PIL import Image, ImageFilter
from scipy import ndimage as nd
SRC = 'art-src/gemini/bg/'; OUT = 'public/art/route/'
# planet circle in the painting (cx, cy, r) in source px (fitted to the limb)
DISC = {'earth': (530, 1785, 930), 'moon': (513, 1605, 755), 'mars': (513, 1606, 755), 'belt': (514, 1192, 375), 'jupiter': (535, 1382, 568),
        'saturn': (538, 1230, 406), 'neptune': (537, 1392, 599), 'kuiper': (513, 1605, 755), 'blackhole': (518, 1296, 314), 'colony': (534, 1372, 572)}
RING = {'saturn', 'blackhole'}   # a ring or disc runs off the painting: it fades into the sky at the sides
LIMB = {'earth': (110, 170, 255), 'colony': (120, 200, 210), 'neptune': (110, 160, 255), 'mars': (245, 170, 160), 'moon': (240, 226, 205), 'jupiter': (230, 200, 160), 'kuiper': (255, 196, 150)}
PULL = {'jupiter': .9}   # v5r25: Jupiter's painting is oblate: sample its surface well inside the fitted circle
NIGHT = {'earth'}
COVER = {'earth'}   # v5r26: Earth's wide cut is a cover crop of the painting (its planet is wider than the frame: no extended night-side disc)
WIDE_SRC = {'saturn': 'saturn-wide.webp'}   # v5r26: Saturn's wide cut is its own 16:9 painting with the whole ring (Gemini)   # the wide cut's disc past the painting is the night side (Earth's mirrored continents read as a pattern)
PAINT = {}   # v5r28: Mars is a toon painting now too (no pass)   # v5r27: the Moon's new painting needs no toon pass   # toon(r, eps, levels, mix) inside the disc
TOP = {'earth': .36, 'moon': .42, 'mars': .42, 'belt': .2, 'jupiter': .3, 'saturn': .26, 'neptune': .3, 'kuiper': .42, 'blackhole': .3, 'colony': .3}
RETLOW = {'saturn': (.06, .44), 'moon': (0, .44)}   # v5r25: the Moon's wide return keeps its sun in frame   # phone: extra drop of the planet as a fraction of the frame; wide: where the planet's top sits
SOFTX = {'moon', 'kuiper', 'mars'}   # v5r27: past the painting's sides the disc is the painting's surface blurred and shaded off (no mirrored craters)
def load(k):
    a = np.asarray(Image.open(SRC + k + '.webp').convert('RGB')).astype(np.float32)
    a[:, -3:] = a[:, -4:-3]   # v5r27: every painting's last columns carry a dark border (it showed as a vertical seam on the wide cuts' planets)
    if k in SOFTX: a[:, -6:] = a[:, -7:-6]; a[:, :2] = a[:, 2:3]
    if k in PAINT:
        r, eps, lv, mix = PAINT[k]; t = toon(a, r, eps, lv, .45, mix) * .88 + a * .12
        H, W, _ = a.shape; cx, cy, R = DISC[k]; ys, xs = np.mgrid[0:H, 0:W]; d = np.hypot(xs - cx, ys - cy)
        m = np.clip((R + 6 - d) / 12, 0, 1)[..., None]; a = t * m + a * (1 - m)
    return a
def unsharp(im, r=1.4, p=55): return im.filter(ImageFilter.UnsharpMask(radius=r, percent=p, threshold=2))
CRISP = {'saturn': (2.2, 110, 1.1)}   # v5r25: Saturn's painting is very soft (it read as a blurry upscale in the story frames): a firmer unsharp and a little contrast
def sky_rows(a, upto):
    """per-row sky colour (median of the darker half of each row above `upto`, carried down below it)"""
    H = a.shape[0]; L = a.mean(2); out = np.zeros((H, 3), np.float32); last = None
    for y in range(H):
        if y < upto:
            row = a[y]; m = L[y] < np.percentile(L[y], 55); last = np.median(row[m], 0)
        out[y] = last
    return nd.gaussian_filter1d(out, 30, axis=0)
def lift_bodies(a, upto):
    """the sun (and its glow) and small far bodies above the planet, replaced by the row's sky colour (no second sun)"""
    sky = sky_rows(a, upto); L = a.mean(2); m = L > sky.mean(1)[:, None] + 45; m[int(upto):] = False
    lab, n = nd.label(m); keep = np.zeros_like(m)
    for i in range(1, n + 1):
        cmp = lab == i
        if cmp.sum() > 30: keep |= cmp
    big = nd.binary_dilation(keep, iterations=60)
    w = nd.gaussian_filter(big.astype(np.float32), 22)[..., None]; w = np.clip(w * 1.6, 0, 1)
    return a * (1 - w) + sky[:, None, :] * w
def stars(H, W, seed, dens=1 / 2600):
    """a sparse star field like the painting's (small soft dots, a few four-point sparkles)"""
    r = np.random.default_rng(seed); img = np.zeros((H, W), np.float32)
    n = int(H * W * dens); ys = r.integers(0, H, n); xs = r.integers(0, W, n); v = r.random(n) ** 3 * 200 + 40
    img[ys, xs] = v; img = nd.gaussian_filter(img, .8) * 3.2
    for _ in range(int(n / 120)):
        y, x, L = r.integers(10, H - 10), r.integers(10, W - 10), r.integers(5, 10)
        for i in range(-L, L + 1):
            f = 200 * (1 - abs(i) / (L + 1)) ** 2; img[y, x + i] += f; img[y + i, x] += f
    return np.clip(nd.gaussian_filter(img, .5), 0, 255)
def bilinear(a, x, y):
    H, W, _ = a.shape; x = np.clip(x, 0, W - 1.001); y = np.clip(y, 0, H - 1.001)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)
def extend(k, a, pad, F=270):
    """source a (H,W,3) -> (H, W+2pad, 3). The painting keeps its own pixels and fades over its outer F px into the
    extension: the sky there is the painting's sky mirrored and softened (sun lifted out) with a fresh star field; inside the
    planet's circle a night side with a faint rim, so the planet stays a whole circle that shades off at its sides (never
    stretched). Rings/discs carry on along their slope at the edge and thin out into space."""
    H, W, _ = a.shape; cx, cy, r = DISC[k]; up = cy - r * 1.06; src = lift_bodies(a, up)
    ys, xs = np.mgrid[0:H, -pad:W + pad].astype(np.float32)
    left = xs < 0
    xm = np.clip(np.where(left, -xs, np.where(xs > W - 1, 2 * (W - 1) - xs, xs)), 0, W - 1)
    out = np.maximum(0, np.where(left, -xs, xs - (W - 1)))
    st = stars(H, W + 2 * pad, abs(hash(k)) % 999)[..., None]
    neb = np.stack([nd.gaussian_filter(src[..., c], 45) for c in range(3)], -1)
    rows = sky_rows(a, up)[ys.astype(int)]
    wn = np.clip((up - ys) / 260, 0, 1)[..., None]          # the nebula's colour only well above the planet
    sky = (bilinear(neb, xm, ys) * wn + rows * (1 - wn)) * 1.12 + st
    d = np.hypot(xs - cx, ys - cy)
    if k == 'belt':
        ext = sky   # the rocks thin out into open space at the sides
    elif k in RING:
        ext = sky
    else:
        rim = np.asarray(LIMB.get(k, (120, 160, 220)), np.float32) * (.45 * np.exp(-((r - d) / (r * .016)) ** 2))[..., None]
        # v5r25: the planet's own surface mirrored across the cut edge, darkening toward the limb like the painted side
        # the mirrored point is pulled in along its radius to the target's own radius, so it is always planet (never the sky beside
        # the limb) and carries the painting's limb shading at that distance
        dm = np.hypot(xm - cx, ys - cy) + 1e-3; f = np.minimum(1, np.minimum(d, r * PULL.get(k, .985)) / dm)
        q = np.clip(d / r, 0, 1); shade = (1 - .25 * np.clip((q - .85) / .15, 0, 1) ** 1.5)[..., None]
        surf = bilinear(a, cx + (xm - cx) * f, cy + (ys - cy) * f) * shade
        if k in SOFTX:
            ab = np.stack([nd.gaussian_filter(a[..., c], 28) for c in range(3)], -1)
            sh2 = (1 - .38 * np.clip((q - .72) / .28, 0, 1) ** 1.4)[..., None]
            surf = (bilinear(ab, cx + (xm - cx) * f, cy + (ys - cy) * f) * .8 + surf * .2) * sh2
        if k in NIGHT: surf = np.asarray([7, 9, 16], np.float32) + rim * .65
        ext = np.where((d < r)[..., None], surf + rim * .35, sky + rim * .5)
    # the blend: painting inside, fading over F px toward each cut edge
    e = np.where(left | (xs > W - 1), 0, np.minimum(xs, W - 1 - xs))
    w = np.clip(e / F, 0, 1); w = (w * w * (3 - 2 * w))[..., None]
    
    A = np.pad(a, ((0, 0), (pad, pad), (0, 0)), mode='edge')
    if k not in RING and k != 'belt' and k not in NIGHT:
        # v5r25: where the painted planet is narrower than the fitted circle (Jupiter is oblate), the painting's dark sky
        # inside the circle showed as a notch at the limb: there the extension's surface wins
        lum = A @ np.asarray([.3, .59, .11], np.float32); dk = np.clip((70 - lum) / 40, 0, 1) * (d < r * .99)
        w = w * (1 - dk[..., None] * (1 - w))
    return A * w + ext * (1 - w)
def vignette(img, k=.62):
    H, W, _ = img.shape; x = np.abs(np.linspace(-1, 1, W)); f = 1 - k * np.clip((x - .42) / .58, 0, 1) ** 1.6
    y = np.linspace(0, 1, H); g = 1 - .18 * np.clip((y - .82) / .18, 0, 1)
    return img * f[None, :, None] * g[:, None, None]
def wide(k, a, top, name):
    if k in COVER:
        H, W, _ = a.shape; cx, cy, r = DISC[k]; s = 1920 / W; wh = 1080 / s; yt = round(cy - r - top * wh)
        im = unsharp(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS, box=(0, yt, W, yt + wh)), 1.6, 70)
        x = np.abs(np.linspace(-1, 1, 1920)); f = 1 - .25 * np.clip((x - .6) / .4, 0, 1) ** 1.6
        Image.fromarray(np.clip(np.asarray(im).astype(np.float32) * f[None, :, None], 0, 255).astype(np.uint8)).save(OUT + name, quality=90, method=6)
        return [round(cx / W, 3), round((cy - yt) / wh, 3), round(r / W, 3)]
    if k in WIDE_SRC and '-ret' not in name:
        im = Image.open(SRC + WIDE_SRC[k]).convert('RGB'); im = im.resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.3, percent=60, threshold=2))
        im.save(OUT + name, quality=90, method=6); return None
    H, W, _ = a.shape; cx, cy, r = DISC[k]; ptop = cy - r
    # the window [yt, H] scaled to 1080 high, with the planet's top at `top` of the frame
    yt = int(round(max(0.0, (ptop - top * H) / (1 - top)))); Hs = H - yt; s = 1080 / Hs; Wn = 1920 / s
    pad = max(1, int(np.ceil((Wn - W) / 2)) + 2)
    e = extend(k, a, pad)[yt:]; x0 = (e.shape[1] - Wn) / 2
    im = Image.fromarray(np.clip(e, 0, 255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS, box=(x0, 0, x0 + Wn, e.shape[0]))
    im = Image.fromarray(np.clip(vignette(np.asarray(im).astype(np.float32)), 0, 255).astype(np.uint8))
    im = unsharp(im, 1.2, 40) if s > 1 else im
    if k in CRISP:
        from PIL import ImageEnhance
        r, pc, ct = CRISP[k]; im = ImageEnhance.Contrast(unsharp(im, r * .7, pc)).enhance(ct)
    im.save(OUT + name, quality=90, method=6)
    return [round((cx + pad - x0) / Wn, 3), round((cy - yt) / Hs, 3), round(r / Wn, 3)]   # the disc in the output, as fractions of w/h/w
def phone(k, a, drop=0.0):
    H, W, _ = a.shape; s = 2340 / H; Wn = 1080 / s; x0 = (W - Wn) / 2
    if drop:
        # the planet lower: the painting moves down by `drop` of the frame; the sky above is its own top rows mirrored upward
        d = int(round(drop * H)); a = np.concatenate([np.flipud(a[:d]), a[:H - d]], 0)
    im = unsharp(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1080, 2340), Image.LANCZOS, box=(x0, 0, x0 + Wn, H)))
    if k in CRISP:
        from PIL import ImageEnhance
        r, pc, ct = CRISP[k]; im = ImageEnhance.Contrast(unsharp(im, r, pc)).enhance(ct)
    return im
if __name__ == '__main__':
    ids = sys.argv[1:] or list(DISC)
    disc = {}
    for k in ids:
        a = load(k)
        p = phone(k, a); p.save(OUT + 'route-%s.webp' % k, quality=90, method=6)
        p.resize((540, 1170), Image.LANCZOS).save(OUT + 'route-%s-c.webp' % k, quality=88, method=6)
        w = wide(k, a, TOP[k], 'route-%s-wide.webp' % k)
        if k in RETLOW:
            dr, wt = RETLOW[k]; pr = phone(k, a, dr); pr.save(OUT + 'route-%s-ret.webp' % k, quality=90, method=6)
            ww = wide(k, a, wt, 'route-%s-ret-wide.webp' % k)
            H, W, _ = a.shape; cx, cy, r = DISC[k]; s = 2340 / H; Wn = 1080 / s
            disc[k] = {'p': [round((cx - (W - Wn) / 2) / Wn, 3), round((cy + dr * H) / H, 3), round(r / Wn, 3)], 'w': ww}
        elif w:   # v5r28: every stop's disc goes into RET_DISC (the phone cut is a centre crop of the painting)
            H, W, _ = a.shape; cx, cy, r = DISC[k]; Wn = 1080 / (2340 / H)
            disc[k] = {'p': [round((cx - (W - Wn) / 2) / Wn, 3), round(cy / H, 3), round(r / Wn, 3)], 'w': w}
        print(k, 'wide disc', w)
    print('RET_DISC', json.dumps(disc))
