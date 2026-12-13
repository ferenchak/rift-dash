# v5r18: Earth and Mars in the route backdrops, shaded toward the game's toon look so they sit with the toon ark and skiff.
# Earth: the Blue Marble map flattened to a small painted palette (median + palette quantise, a little of the original kept),
# lit in three soft bands instead of a photographic falloff, with a warm-white rim on the lit limb and a teal back rim on the
# dark one (the same rim the ships get). The clouds are their own layer: a separate alpha texture (art-src/route/
# earth_clouds_toon.png) built from the three.js example cloud map for the large shapes plus fractal detail, cut with a soft
# threshold so each cloud has a clean edge, and shaded with the same bands (white on the lit side, blue-grey in shadow) with
# a faint cast shadow. Mars: the same treatment applied to its existing disc (palette flattened, bands, rims).
# The sky around each disc (stars, nebula, the Moon) is kept from the v5r16 files.
# SRC=<dir with the v5r16 route-earth*/route-mars*.webp> python3 tools/art/planet_toon.py <maps dir> [out_dir]
import sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', '..', 'public', 'art', 'route')
MAPS = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else R; SRC = os.environ.get('SRC', R)
CLOUD_OUT = os.path.join(HERE, '..', '..', 'art-src', 'route', 'earth_clouds_toon.png')


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def sample(tex, u, v):
    H, W = tex.shape[:2]; x = (u % 1) * (W - 1); y = np.clip(v, 0, 1) * (H - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); x1 = (x0 + 1) % W; y1 = np.minimum(y0 + 1, H - 1)
    fx = x - x0; fy = y - y0
    if tex.ndim == 3: fx, fy = fx[..., None], fy[..., None]
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy


def fbm(W, H, seed=7, octaves=6, base=8):
    rng = np.random.default_rng(seed); acc = np.zeros((H, W), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        n = base * 2 ** o; g = rng.random((max(2, n // 2), n)).astype(np.float32)
        # tile horizontally so the map wraps
        g = np.concatenate([g, g[:, :1]], 1)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((W + W // n, H), Image.BICUBIC)
        acc += np.asarray(im, np.float32)[:, :W] / 255 * amp; tot += amp; amp *= .55
    return acc / tot


def toon_palette(rgb, colors=12, keep=.25):
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    flat = im.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MedianFilter(5))
    q = flat.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB').filter(ImageFilter.GaussianBlur(1.2))
    q = np.asarray(q, np.float32) / 255; f = np.asarray(flat.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    return q * (1 - keep) + f * keep


def earth_maps():
    day = Image.open(os.path.join(MAPS, 'earth_atmos_2048.jpg')).convert('RGB')
    day = ImageEnhance.Color(day).enhance(1.15).resize((4096, 2048), Image.LANCZOS)
    d = np.asarray(day, np.float32) / 255
    sea = np.clip((d[..., 2] - d[..., 0]) * 3, 0, 1)[..., None] * np.clip(1 - d.mean(-1) * 2.2, 0, 1)[..., None]
    d = d * (1 - .75 * sea) + np.array([.16, .42, .78]) * .75 * sea          # a flat, friendly toon blue for the sea
    land = 1 - sea
    d = d * (1 - .25 * land) + (d * np.array([1.08, 1.0, .82]) + .05) * .25 * land   # warmer, lighter land
    d = toon_palette(np.clip(d, 0, 1), 28, .5)
    # clouds: large shapes from the map, detail from fractal noise, then a soft threshold for clean edges
    cl = Image.open(os.path.join(MAPS, 'earth_clouds_1024.png')).convert('RGBA').getchannel('A').resize((4096, 2048), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5))
    c = np.asarray(cl, np.float32) / 255
    n = np.asarray(Image.fromarray((fbm(4096, 2048, seed=7, octaves=4, base=48) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255
    n = np.clip((n - .5) * 2.2 + .5, 0, 1)   # more contrast: the big shapes break into puffs
    dens = c * (.35 + 1.1 * n)
    a = ss(.24, .34, dens) * .95
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    Image.fromarray((a * 255).astype(np.uint8)).resize((2048, 1024), Image.LANCZOS).save(CLOUD_OUT, optimize=True)
    thick = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    return np.clip(d, 0, 1), np.dstack([a, thick])


def light(nx, ny, nz):
    L = np.array([-.62, .5, .6]); L /= np.linalg.norm(L)
    ndl = nx * L[0] + ny * L[1] + nz * L[2]
    band = .2 + .4 * ss(-.12, .06, ndl) + .4 * ss(.22, .48, ndl)            # three bands: night, mid, day
    return ndl, band, L


def composite(src, out, r, ss_, cx, cy, ndl, nz, L, dist, W, H, Ws, Hs, air, name, backc=(.3, .85, .8)):
    # rims: warm-white on the lit limb, teal on the dark limb (as on the toon ships)
    fr = ss(.55, .98, 1 - nz)
    lit_side = ss(-.2, .5, ndl / np.maximum(1e-3, 1)); back = ss(.0, -.5, ndl)
    out = out * (1 - .35 * fr[..., None]) + air * (fr * (.25 + .75 * lit_side))[..., None] * .8
    rim = ss(.9, .985, dist) * (dist < 1)
    out = out + np.array([1.0, .93, .8]) * (rim * lit_side * .55)[..., None] + np.array(backc) * (rim * back * .45)[..., None]
    out = np.clip(out, 0, 1)
    big = np.asarray(src.resize((Ws, Hs), Image.BICUBIC), np.float32) / 255
    m = np.clip((1 - dist) * r * ss_ / 1.5, 0, 1)[..., None]
    comp = big * (1 - m) + out * m
    ex = np.clip(dist - 1, 0, None)
    nxx = (np.mgrid[0:Hs, 0:Ws][1] / ss_ - cx) / r; nyy = -(np.mgrid[0:Hs, 0:Ws][0] / ss_ - cy) / r
    side = np.clip(((nxx / np.maximum(dist, 1e-3)) * L[0] + (nyy / np.maximum(dist, 1e-3)) * L[1]) * .9 + .45, 0, 1)
    halo = (np.exp(-ex / .01) * .8 + np.exp(-ex / .045) * .22) * side * (dist >= 1)
    comp = comp + air * halo[..., None] * (1 - comp)
    img = Image.fromarray((np.clip(comp, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img.save(os.path.join(OUT, name), quality=90, method=6); print(name, W, H)


def grid(W, H, cx, cy, r, ss_):
    Ws, Hs = W * ss_, H * ss_
    ys, xs = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    nx = ((xs + .5) / ss_ - cx) / r; ny = -((ys + .5) / ss_ - cy) / r
    rr = nx * nx + ny * ny; dist = np.sqrt(rr); nz = np.sqrt(np.clip(1 - rr, 0, 1))
    return Ws, Hs, nx, ny, nz, dist


def earth(name, cx, cy, r, day, cld, lat0=-6, lon0=20, tilt=-14, ss_=2):
    src = Image.open(os.path.join(SRC, name)).convert('RGB'); W, H = src.size
    Ws, Hs, nx, ny, nz, dist = grid(W, H, cx, cy, r, ss_)
    t, p = np.radians(tilt), np.radians(lat0)
    x1 = nx * np.cos(t) - ny * np.sin(t); y1 = nx * np.sin(t) + ny * np.cos(t)
    y2 = y1 * np.cos(p) + nz * np.sin(p); z2 = -y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(y2, -1, 1))); lon = np.degrees(np.arctan2(x1, z2)) + lon0
    u, v = (lon + 180) / 360, (90 - lat) / 180
    col = sample(day, u, v); C2 = sample(cld, u, v); c = C2[..., 0]; th = C2[..., 1]; cs = sample(cld[..., 0], u + .0022, v + .0016); cl_ = sample(cld[..., 0], u - .0016, v - .0012)
    ndl, band, L = light(nx, ny, nz)
    col = col * (1 - .3 * cs[..., None])
    ground = col * band[..., None]
    night = np.array([.05, .09, .2])
    ground = ground * (1 - .5 * (band < .3)[..., None] * 0) + night * ss(.05, -.1, ndl)[..., None] * .4
    cloud = np.where((ndl > .32)[..., None], np.array([.98, .99, 1.0]), np.array([.66, .74, .9])) * (.35 + .65 * ss(-.1, 0, ndl))[..., None]
    cloud = cloud * (1 - .3 * np.clip((c - cl_) * 4, 0, 1))[..., None] + np.array([.0, .02, .06]) * np.clip((c - cl_) * 4, 0, 1)[..., None]   # the side away from the sun is blue-grey: each cloud reads as a puff
    cloud = cloud * (.8 + .2 * th)[..., None]   # thick middles brighter, thin edges a step darker
    c = c * (.62 + .38 * np.clip(th * 1.6, 0, 1))   # thin edges let the ground through
    out = ground * (1 - c[..., None]) + cloud * c[..., None]
    composite(src, out, r, ss_, cx, cy, ndl, nz, L, dist, W, H, Ws, Hs, np.array([.45, .75, 1.0]), name)


def mars(name, cx, cy, r, ss_=2):
    # the disc keeps its own surface (it is already a painted texture); its palette is flattened and it is relit in bands
    src = Image.open(os.path.join(SRC, name)).convert('RGB'); W, H = src.size
    Ws, Hs, nx, ny, nz, dist = grid(W, H, cx, cy, r, ss_)
    a = np.asarray(src, np.float32) / 255
    # undo most of the original falloff: divide by a blurred luminance so the albedo is even, then flatten the palette
    lum = a.mean(-1); blur = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(float(max(8, r / 6)))), np.float32) / 255
    alb = np.clip(a / np.maximum(blur, .08)[..., None] * .4, 0, 1)
    alb = toon_palette(alb, 16, .55)
    g = alb.mean(-1, keepdims=True); alb = g + (alb - g) * .78          # softer, less saturated red
    alb = alb * np.array([1.04, .97, .92]) + np.array([.05, .03, .02])
    albB = np.asarray(Image.fromarray((np.clip(alb, 0, 1) * 255).astype(np.uint8)).resize((Ws, Hs), Image.BICUBIC), np.float32) / 255
    ndl, band, L = light(nx, ny, nz)
    out = albB * band[..., None] + np.array([.12, .04, .06]) * ss(.0, -.3, ndl)[..., None] * .5
    composite(src, out, r, ss_, cx, cy, ndl, nz, L, dist, W, H, Ws, Hs, np.array([1.0, .72, .55]), name, backc=(.75, .45, .4))


def fit_disc(name, test):
    # least-squares circle through the edge of the planet mask (largest component), for discs without stored fits
    a = np.asarray(Image.open(os.path.join(SRC, name)).convert('RGB'), np.float32) / 255
    m = test(a)
    from PIL import ImageFilter as F
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(F.MedianFilter(9))
    m = np.asarray(mi) > 127
    e = m & ~np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(F.MinFilter(3))).astype(bool)
    ys, xs = np.nonzero(e)
    best = None; rng = np.random.default_rng(1)
    for _ in range(3000):   # RANSAC
        i = rng.choice(len(xs), 3, replace=False); x, y = xs[i].astype(float), ys[i].astype(float)
        A = np.array([[x[1] - x[0], y[1] - y[0]], [x[2] - x[0], y[2] - y[0]]]) * 2
        b = np.array([x[1] ** 2 - x[0] ** 2 + y[1] ** 2 - y[0] ** 2, x[2] ** 2 - x[0] ** 2 + y[2] ** 2 - y[0] ** 2])
        if abs(np.linalg.det(A)) < 1e-6: continue
        c = np.linalg.solve(A, b); rr = np.hypot(x[0] - c[0], y[0] - c[1])
        if rr < 50: continue
        inl = np.abs(np.hypot(xs - c[0], ys - c[1]) - rr) < 2.5; k = inl.sum()
        if best is None or k > best[0]: best = (k, c[0], c[1], rr)
    print('fit', name, best); return best[1], best[2], best[3]


if __name__ == '__main__':
    day, cld = earth_maps()
    earth('route-earth.webp', 454, 1873, 835, day, cld)
    earth('route-earth-c.webp', 227, 936.5, 417.5, day, cld)
    earth('route-earth-wide.webp', 1142.5, 1592.7, 1094.5, day, cld, lat0=-30, lon0=15)
    red = lambda a: (a[..., 0] > .22) & (a[..., 0] > a[..., 2] * 1.35)
    for n in ('route-mars.webp', 'route-mars-c.webp', 'route-mars-wide.webp'):
        cx, cy, r = fit_disc(n, red); mars(n, cx, cy, r * .995)
