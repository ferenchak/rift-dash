# v5r20: a day/night terminator and an atmosphere rim on each planet in the route backdrops (the review found them lit flat).
# For each image the planet's disc is found (the longest bright run on each row, endpoints fitted to a circle), then shaded
# as a sphere lit from the upper left (the ark's key light in the cinematics): a soft terminator into a night side that keeps
# a little of the surface, a thin atmosphere glow on the lit limb (the planet's own air colour), a faint teal back rim on the
# night limb (the rim the ships get), and an atmosphere halo just outside the lit limb. The Moon and the Kuiper body get the
# terminator and a dust-thin rim only (no air). Saturn's return backdrop has its own script (saturn_ret.py).
# v5r21: no teal back rim anywhere; the Moon and the Kuiper body (no air) get no rim or halo, only the terminator.
# python3 tools/art/planet_shade.py [--check out_dir]   (run once on the v5r19 files; it reads the git copies via SRC if set)
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', 'public', 'art', 'route') + '/'
SRC = os.environ.get('SRC', R)
#            air colour        air strength  night level
AIR = {'earth': ((.55, .78, 1.0), 1.0, .16), 'moon': ((.9, .9, .92), .25, .1), 'mars': ((1.0, .66, .5), .7, .14),
       'jupiter': ((1.0, .9, .72), .7, .16), 'neptune': ((.6, .85, 1.0), .9, .16), 'kuiper': ((.9, .88, .86), .2, .12)}
def ss(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
SIDES = ('earth', 'moon', 'kuiper')
def find_disc(a, k=''):
    # the planet's region: bright-enough pixels (any channel, so a dark ocean counts) joined to a seed inside the disc (bottom
    # centre; the Kuiper body is small and found by its widest bright run instead); its limb points away from the image
    # border are fitted to a circle (trimmed least squares)
    mx = a.max(axis=2)
    m = Image.fromarray((mx > .2).astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(7))
    H, W = a.shape[:2]
    if k not in SIDES:
        # a cropped disc with a glow over its limb: three points on the top limb (a higher threshold skips the glow),
        # the circle through them
        hi = np.asarray(Image.fromarray((a.mean(axis=2) > .3).astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(9))) > 0
        need = int(H * .04); pts = []; xs = np.nonzero(hi[H - 6])[0]; x0, x1_ = (xs[0], xs[-1]) if len(xs) else (0, W - 1)
        for fx in (.1, .5, .9):
            x = int(x0 + (x1_ - x0) * fx); col = hi[:, x]
            for y in range(int(H * .2), H - need):
                if col[y:y + need].all(): pts.append((x, y)); break
        (x1, y1), (x2, y2), (x3, y3) = pts
        A = np.array([[2 * (x2 - x1), 2 * (y2 - y1)], [2 * (x3 - x1), 2 * (y3 - y1)]]); b = np.array([x2 * x2 - x1 * x1 + y2 * y2 - y1 * y1, x3 * x3 - x1 * x1 + y3 * y3 - y1 * y1])
        cx, cy = np.linalg.solve(A, b); return cx, cy, np.hypot(x1 - cx, y1 - cy)
    if k == 'kuiper':
        M = np.asarray(m) > 0; best = (0, 0, 0); rows = []
        for y in range(0, H, 2):
            d = np.diff(np.concatenate([[0], M[y].astype(np.int8), [0]])); st = np.nonzero(d == 1)[0]; en = np.nonzero(d == -1)[0]
            for s_, e in zip(st, en):
                rows.append((e - s_, (s_ + e) / 2, y))
                if e - s_ > best[0]: best = (e - s_, (s_ + e) / 2, y)
        # a small whole body: the rows of the same blob (centre near the widest row's) give its top and bottom; radius from both
        blob = [r for r in rows if abs(r[1] - best[1]) < best[0] * .4 and abs(r[2] - best[2]) < best[0] * 1.1 and r[0] > best[0] * .2]
        y0 = min(r[2] for r in blob); y1 = max(r[2] for r in blob)
        return float(best[1]), (y0 + y1) / 2, max(best[0], y1 - y0) / 2 * .98
    else: seed = (W // 2, H - 8)
    ImageDraw.floodfill(m, seed, 128)
    M = np.asarray(m) == 128; P = []
    for x in range(0, W, 2):
        ys = np.nonzero(M[:, x])[0]
        if len(ys) and ys[0] > 2: P.append((x, ys[0]))
    for y in (range(0, H, 2) if k in SIDES else []):   # side limbs only where they are clean (a halo or a crop bends them elsewhere)
        xs = np.nonzero(M[y])[0]
        if len(xs):
            if xs[0] > 3: P.append((xs[0], y))
            if xs[-1] < W - 4: P.append((xs[-1], y))
    P = np.array(P, np.float64)
    def fit(P):
        x, y = P[:, 0], P[:, 1]; A = np.c_[2 * x, 2 * y, np.ones(len(x))]; c = np.linalg.lstsq(A, x * x + y * y, rcond=None)[0]
        return c[0], c[1], np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    cx, cy, r = fit(P)
    for q in (80, 85, 90):
        d = np.abs(np.hypot(P[:, 0] - cx, P[:, 1] - cy) - r); P = P[d <= np.percentile(d, q)]; cx, cy, r = fit(P)
    return cx, cy, r
def bodym(a):
    m = Image.fromarray((a.max(axis=2) > .2).astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1))
    return np.asarray(m, np.float32) / 255
def shade(a, cx, cy, r, air, strength, night, body=None):
    H, W = a.shape[:2]; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xs + .5 - cx) / r; Y = (ys + .5 - cy) / r; d2 = X * X + Y * Y; d = np.sqrt(d2); inside = d < 1
    if body is not None:   # a lumpy body: shade its own silhouette as if it were the sphere of its size (no halo outside it)
        body = body * ss(1.2, 1.05, d); dd = np.maximum(d, 1e-3); k = np.minimum(dd, .985) / dd; X = X * k; Y = Y * k; d2 = X * X + Y * Y; d = np.sqrt(d2)
        nz = np.sqrt(np.clip(1 - d2, 0, 1)); L = np.array([-.62, -.5, .6]); L /= np.linalg.norm(L); ndl = X * L[0] + Y * L[1] + nz * L[2]
        lit = night + (1 - night) * ss(-.18, .32, ndl); b = body[..., None]
        out = a * (1 - (1 - lit)[..., None] * b)
        return np.clip(out, 0, 1)   # v5r21: an airless body gets no rim at all (the teal back rim read as an atmosphere)
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    L = np.array([-.62, -.5, .6]); L /= np.linalg.norm(L)
    ndl = X * L[0] + Y * L[1] + nz * L[2]
    lit = night + (1 - night) * ss(-.18, .32, ndl)                       # soft terminator into a night side that keeps some surface
    edge = np.clip((1 - d) * r / 1.2, 0, 1)                               # 1 px anti-aliased disc edge
    out = a.copy()
    k = (1 - (1 - lit) * edge)[..., None]; out = out * k
    air = np.array(air, np.float32)
    limb = ss(.72, 1.0, d) * inside * edge
    day = ss(-.05, .55, (X * L[0] + Y * L[1]) / np.maximum(d, 1e-3) * .7 + ndl * .3)
    if strength >= .5: out = out + air * (limb ** 2 * day * .55 * strength)[..., None] * (1 - out)        # air glow on the lit limb (air only)
    if strength >= .5: out = out + air * (ss(.93, 1.0, d) * inside * ss(.1, -.4, ndl) * .1 * strength)[..., None]   # v5r21: a faint back rim in the planet's own air colour, only where there is air (no teal)
    ex = np.clip(d - 1, 0, None) * r                                           # halo outside the lit limb, in pixels
    halo = np.exp(-ex / max(2.0, r * .025)) * (d >= 1) * ss(-.1, .6, (X * L[0] + Y * L[1]) / np.maximum(d, 1e-3)) * .5 * strength
    if strength >= .5: out = out + air * halo[..., None] * (1 - out)
    return np.clip(out, 0, 1)
if __name__ == '__main__':
    chk = sys.argv[sys.argv.index('--check') + 1] if '--check' in sys.argv else None
    for k in AIR:
        for v in ('', '-wide', '-c'):
            fn = 'route-' + k + v + '.webp'
            if not os.path.exists(SRC + fn): continue
            im = Image.open(SRC + fn).convert('RGB'); a = np.asarray(im, np.float32) / 255
            if v == '-c': cx, cy, r = [q / 2 for q in find_disc(np.asarray(Image.open(SRC + 'route-' + k + '.webp').convert('RGB'), np.float32) / 255, k)]   # the half-size cut of the tall image
            else: cx, cy, r = find_disc(a, k)
            print(fn, round(cx), round(cy), round(r))
            if chk:
                c = im.copy(); dr = ImageDraw.Draw(c); dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 0, 0), width=3); c.thumbnail((600, 600)); c.save(os.path.join(chk, 'fit-' + k + v + '.png'))
                o = Image.fromarray((shade(a, cx, cy, r, *AIR[k], body=bodym(a) if k == 'kuiper' else None) * 255 + .5).astype(np.uint8)); o.thumbnail((600, 600)); o.save(os.path.join(chk, 'sh-' + k + v + '.png')); continue
            o = Image.fromarray((shade(a, cx, cy, r, *AIR[k], body=bodym(a) if k == 'kuiper' else None) * 255 + .5).astype(np.uint8)); o.save(R + fn, quality=90, method=6)
