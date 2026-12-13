# v5r24: the stop backdrops from the painted Gemini skies (art-src/gemini/bg/<id>.webp, 1026x1822, planet in the lower half).
# phone  public/art/route/route-<id>.webp      1080x2340 cover-crop (mild unsharp after the 1.28x upscale)
# half   public/art/route/route-<id>-c.webp    540x1170
# wide   public/art/route/route-<id>-wide.webp 1920x1080: the painting at its own aspect in the middle (never stretched), fading
#        over its outer 270 px into a sky built from its own colours (sun lifted out, fresh stars); inside the planet's circle
#        a night side with a faint rim, so the planet stays a whole circle; a soft vignette darkens the outer sides.
# ret    route-<id>-ret[-wide].webp for RETLOW stops: the same with the planet lower in the frame.
# usage: python3 tools/art/gemini/route_bg.py [ids...]   (prints the RET_DISC values for cine3d.js)
import sys, json, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
SRC = 'art-src/gemini/bg/'; OUT = 'public/art/route/'
# planet circle in the painting (cx, cy, r) in source px (fitted to the limb)
DISC = {'earth': (530, 1785, 930), 'moon': (543, 1322, 527), 'mars': (535, 1331, 545), 'belt': (514, 1192, 375), 'jupiter': (535, 1382, 568),
        'saturn': (538, 1230, 406), 'neptune': (537, 1392, 599), 'kuiper': (519, 1394, 562), 'blackhole': (518, 1296, 314), 'colony': (534, 1372, 572)}
RING = {'saturn', 'blackhole'}   # a ring or disc runs off the painting: it fades into the sky at the sides
LIMB = {'earth': (110, 170, 255), 'colony': (120, 200, 210), 'neptune': (110, 160, 255), 'mars': (230, 150, 110), 'moon': (200, 200, 200), 'jupiter': (230, 200, 160), 'kuiper': (220, 200, 200)}
TOP = {'earth': .36, 'moon': .3, 'mars': .3, 'belt': .2, 'jupiter': .3, 'saturn': .26, 'neptune': .3, 'kuiper': .3, 'blackhole': .3, 'colony': .3}
RETLOW = {'saturn': (.06, .44)}   # phone: extra drop of the planet as a fraction of the frame; wide: where the planet's top sits
def load(k): return np.asarray(Image.open(SRC + k + '.webp').convert('RGB')).astype(np.float32)
def unsharp(im, r=1.4, p=55): return im.filter(ImageFilter.UnsharpMask(radius=r, percent=p, threshold=2))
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
        night = np.asarray([7, 9, 16], np.float32)
        rim = np.asarray(LIMB.get(k, (120, 160, 220)), np.float32) * (.45 * np.exp(-((r - d) / (r * .016)) ** 2))[..., None]
        ext = np.where((d < r)[..., None], night + rim, sky + rim * .5)
    # the blend: painting inside, fading over F px toward each cut edge
    e = np.where(left | (xs > W - 1), 0, np.minimum(xs, W - 1 - xs))
    w = np.clip(e / F, 0, 1); w = (w * w * (3 - 2 * w))[..., None]
    
    A = np.pad(a, ((0, 0), (pad, pad), (0, 0)), mode='edge')
    return A * w + ext * (1 - w)
def vignette(img, k=.62):
    H, W, _ = img.shape; x = np.abs(np.linspace(-1, 1, W)); f = 1 - k * np.clip((x - .42) / .58, 0, 1) ** 1.6
    y = np.linspace(0, 1, H); g = 1 - .18 * np.clip((y - .82) / .18, 0, 1)
    return img * f[None, :, None] * g[:, None, None]
def wide(k, a, top, name):
    H, W, _ = a.shape; cx, cy, r = DISC[k]; ptop = cy - r
    # the window [yt, H] scaled to 1080 high, with the planet's top at `top` of the frame
    yt = int(round(max(0.0, (ptop - top * H) / (1 - top)))); Hs = H - yt; s = 1080 / Hs; Wn = 1920 / s
    pad = max(1, int(np.ceil((Wn - W) / 2)) + 2)
    e = extend(k, a, pad)[yt:]; x0 = (e.shape[1] - Wn) / 2
    im = Image.fromarray(np.clip(e, 0, 255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS, box=(x0, 0, x0 + Wn, e.shape[0]))
    im = Image.fromarray(np.clip(vignette(np.asarray(im).astype(np.float32)), 0, 255).astype(np.uint8))
    im = unsharp(im, 1.2, 40) if s > 1 else im
    im.save(OUT + name, quality=90, method=6)
    return [round((cx + pad - x0) / Wn, 3), round((cy - yt) / Hs, 3), round(r / Wn, 3)]   # the disc in the output, as fractions of w/h/w
def phone(k, a, drop=0.0):
    H, W, _ = a.shape; s = 2340 / H; Wn = 1080 / s; x0 = (W - Wn) / 2
    if drop:
        # the planet lower: the painting moves down by `drop` of the frame; the sky above is its own top rows mirrored upward
        d = int(round(drop * H)); a = np.concatenate([np.flipud(a[:d]), a[:H - d]], 0)
    return unsharp(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1080, 2340), Image.LANCZOS, box=(x0, 0, x0 + Wn, H)))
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
        print(k, 'wide disc', w)
    print('RET_DISC', json.dumps(disc))
