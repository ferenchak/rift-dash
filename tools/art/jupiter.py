# v5r12: a clean, high-resolution Jupiter for the route backdrops (route-jupiter[-c|-wide].webp): the old disc had smeared
# brush streaks. A banded equirectangular map (smooth turbulence, festoons, the Great Red Spot) is projected onto the same
# disc as before (centre and radius fitted per file), lit from the upper left with limb darkening and a thin lit rim, then
# composited over the old sky (stars, nebula, the small moon are kept). Supersampled 2x.
# SRC=<dir with the v5r11 route-jupiter*.webp> python3 tools/art/jupiter.py [out_dir]   (the sky comes from SRC; default: in place)
import sys, os
import numpy as np
from PIL import Image, ImageFilter

R = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'art', 'route')
OUT = sys.argv[1] if len(sys.argv) > 1 else R
SRC = os.environ.get('SRC', R)
rng = np.random.default_rng(7)

def noise(w, h, cells_x, cells_y, seed):
    r = np.random.default_rng(seed).random((cells_y, cells_x)).astype(np.float32)
    im = Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im, np.float32) / 255.0 - .5

def fbm(w, h, base_x, base_y, seed, octaves=4):
    out = np.zeros((h, w), np.float32); a = 1.0; t = 0
    for o in range(octaves):
        out += a * noise(w, h, base_x * 2 ** o, base_y * 2 ** o, seed + o); t += a; a *= .5
    return out / t

def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

# latitude profile (deg, colour): polar haze, zones (cream) and belts (rust and tan); smooth between control points
PROF = [(-90, '#6e5a4c'), (-64, '#8e7058'), (-50, '#c6a682'), (-42, '#efe0c2'), (-35, '#c47c4a'), (-30, '#ecdcbc'),
        (-24, '#f6ecd6'), (-17, '#b4582c'), (-12, '#c66e3a'), (-7, '#ead2ae'), (0, '#f6ead2'), (5, '#f1e0c0'),
        (8, '#b0532a'), (12, '#9e4622'), (16, '#d0864e'), (21, '#f3e4c8'), (28, '#e6cca6'), (33, '#b8764a'),
        (39, '#ecdab8'), (48, '#c8a47c'), (62, '#937258'), (90, '#6e5a4c')]
PL = np.array([p[0] for p in PROF], np.float32); PC = np.stack([hexc(p[1]) for p in PROF])

def texture(W=6144, H=3072):   # v5r15: 1.5x
    lat = (np.linspace(90, -90, H, dtype=np.float32)[:, None]).repeat(W, 1)
    lon = (np.linspace(-180, 180, W, dtype=np.float32)[None, :]).repeat(H, 0)
    # smooth turbulence: long in longitude, short in latitude (soft flowing bands, no brush streaks)
    t1 = fbm(W, H, 10, 24, 11, 4); t2 = fbm(W, H, 28, 60, 23, 3)
    warp = 2.4 * t1 + .8 * t2 + .55 * fbm(W, H, 60, 180, 31, 3)   # v5r15: a mid-scale layer, so the lower disc has eddies up close
    # festoons along the equatorial belt edges and small waves elsewhere
    warp += .9 * np.sin(np.radians(lon) * 14 + lat * .3) * np.exp(-((lat - 7) / 4.5) ** 2)
    warp += .6 * np.sin(np.radians(lon) * 9 + 1.3) * np.exp(-((lat + 14) / 4) ** 2)
    la = np.clip(lat + warp, -90, 90)
    col = np.stack([np.interp(la, PL, PC[:, c]) for c in range(3)], -1)
    # fine, low-contrast cloud texture
    fine = fbm(W, H, 80, 160, 41, 3)
    col *= (1 + .10 * fine[..., None])
    # v5r16: a finer cloud grain still (the return pushes in on the disc; without it the bands read as an upscaled blur)
    col *= (1 + .07 * fbm(W, H, 240, 520, 61, 2)[..., None])
    # v5r15: thin streaks drawn out along the bands (the cinematic pushes in on the lower half, where the old map read as soft)
    streak = fbm(W, H, 48, 300, 51, 3)
    col *= (1 + .1 * streak[..., None])
    # the Great Red Spot: an ellipse at 22 S with a pale collar and a little swirl
    lon0, lat0, a, b = -30.0, -22.0, 13.0, 6.4
    dx = (lon - lon0) / a; dy = (la - lat0) / b; d = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx) + 1.6 * np.exp(-d * 1.8)
    sw = .5 + .5 * np.cos(ang * 2 + d * 9)
    spot = np.clip(1.15 - d, 0, 1) ** .7
    red = hexc('#c4553a') * (1 - .25 * sw[..., None]) + hexc('#e07a4f') * (.25 * sw[..., None])
    col = col * (1 - spot[..., None]) + red * spot[..., None]
    collar = np.exp(-((d - 1.18) / .16) ** 2)
    col = col * (1 - .55 * collar[..., None]) + hexc('#f6ecdc') * (.55 * collar[..., None])
    # a few white ovals in the southern temperate belt
    for lo, lt, s in [(20, -33, 2.4), (70, -33.5, 2.0), (140, -34, 2.2), (-120, -33, 1.8)]:
        q = np.exp(-(((lon - lo) / (s * 1.6)) ** 2 + ((la - lt) / s) ** 2))
        col = col * (1 - .8 * q[..., None]) + hexc('#f8f1e6') * (.8 * q[..., None])
    # v5r17: more contrast between the belts and the zones (the bands read soft at phone size)
    mu = col.mean((0, 1), keepdims=True); col = mu + (col - mu) * 1.18
    return np.clip(col, 0, 1)

def sample(tex, u, v):
    H, W, _ = tex.shape; x = (u % 1) * (W - 1); y = np.clip(v, 0, 1) * (H - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); x1 = (x0 + 1) % W; y1 = np.minimum(y0 + 1, H - 1)
    fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy

def render(name, cx, cy, r, tex, ss=2, tilt=-9, pitch=-20, lon_off=0):
    src = Image.open(os.path.join(SRC, name)).convert('RGB'); W, H = src.size
    Ws, Hs = W * ss, H * ss
    ys, xs = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    nx = ((xs + .5) / ss - cx) / r; ny = -((ys + .5) / ss - cy) / r
    rr = nx * nx + ny * ny; inside = rr < 1
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    # view: the north pole tipped toward us (pitch) and the bands slanted (tilt)
    t, p = np.radians(tilt), np.radians(pitch)
    x1 = nx * np.cos(t) - ny * np.sin(t); y1 = nx * np.sin(t) + ny * np.cos(t)
    y2 = y1 * np.cos(p) + nz * np.sin(p); z2 = -y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(y2, -1, 1))); lon = np.degrees(np.arctan2(x1, z2)) + lon_off
    col = sample(tex, (lon + 180) / 360, (90 - lat) / 180)
    L = np.array([-.5, .55, .67]); L /= np.linalg.norm(L)
    ndl = nx * L[0] + ny * L[1] + nz * L[2]
    lit = np.clip((ndl + .12) / 1.12, 0, 1) ** .9
    limb = .55 + .45 * nz ** .45
    shade = (.06 + .94 * lit) * limb
    rim = np.clip(1 - nz, 0, 1) ** 6 * np.clip(ndl + .3, 0, 1) * .55
    out = col * shade[..., None] + np.array([.75, .85, 1.0]) * rim[..., None]
    # v5r17: a fresnel atmosphere: warm haze thickening into the limb (stronger on the lit side), and a halo outside it below
    fr = (1 - nz) ** 2.4; air = np.array([1.0, .86, .66])
    out = out * (1 - .4 * fr[..., None]) + air * (fr * (.12 + .7 * lit))[..., None]
    out = np.clip(out, 0, 1)
    big = np.asarray(src.resize((Ws, Hs), Image.BICUBIC), np.float32) / 255
    m = inside[..., None].astype(np.float32)
    comp = big * (1 - m) + out * m
    dist = np.sqrt(rr); ex = np.clip(dist - 1, 0, None)
    side = np.clip((nx / np.maximum(dist, 1e-3) * L[0] + ny / np.maximum(dist, 1e-3) * L[1]) * .9 + .45, 0, 1)
    halo = (np.exp(-ex / .01) * .7 + np.exp(-ex / .045) * .22) * side * (dist >= 1)
    comp = comp + air * halo[..., None] * (1 - comp)
    img = Image.fromarray((np.clip(comp, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    # v5r16: a light unsharp mask on the disc only (crisp band edges at phone resolution, the sky untouched)
    from PIL import ImageFilter
    dm = Image.fromarray((inside * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img = Image.composite(img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=120, threshold=1)), img, dm)   # v5r17: sharper bands
    img.save(os.path.join(OUT, name), quality=90, method=6)
    print(name, W, H)

if __name__ == '__main__':
    tex = texture()
    # discs fitted (RANSAC on the lit limb) to the previous art, so the new planet sits exactly where the old one did
    render('route-jupiter.webp', 605, 1804, 734, tex)
    render('route-jupiter-c.webp', 302.5, 902, 367, tex)
    render('route-jupiter-wide.webp', 1162, 1413, 931, tex, lon_off=10)
