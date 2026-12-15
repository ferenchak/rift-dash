# v5r35: the Earth disc in the route backdrops (route-earth.webp, -c, -wide; the launch cinematic and the Earth stop) repainted
# as a toon globe: simplified coastlines with an ink line, a five-colour land palette in big flat regions (forest, grass, steppe,
# desert, ice), a flat sea with a lighter shelf band, rounded clouds with a clean edge and a blue-grey underside, light bands and
# the warm/teal limb rims of planet_toon.
# v5r37: crisp at full output size. The v5r35 pass cut every shape on a 4096 map (itself upscaled from 2048/1024 sources) and
# blurred the cuts there, so on the screen each edge was several pixels soft. Now only smooth *fields* live on the map (the sea
# field, five land-class fields, the shelf field, the cloud field); they are sampled per output pixel (2x supersampled) and cut
# there, with an anti-aliasing width of one supersampled pixel taken from the field's own screen-space gradient. The coast ink
# line is drawn the same way, a constant ~1.6 px wide on the screen. So every fill and line is vector-like at the output size.
# Added: a soft terminator with a night side (deep blue, the clouds dimmed with it) and an atmosphere rim: a blue band inside the
# limb and a soft halo just outside the disc, warm on the lit side, teal on the dark side.
# The sky around the disc comes from art-src/route/earth-sky/ (the backdrops as they were before this pass), so a rerun does
# not stack the halo.
#   python3 tools/art/earth_toon.py <maps dir with earth_specular_2048.jpg, earth_atmos_2048.jpg, earth_clouds_1024.png>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter
MAPS = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', 'public', 'art', 'route')
SKY = os.path.join(HERE, '..', '..', 'art-src', 'route', 'earth-sky')
sys.argv = [sys.argv[0], MAPS, R]
import planet_toon as pt
ss, sample = pt.ss, pt.sample
W0, H0 = 4096, 2048


def arr(im):
    return np.asarray(im, np.float32) / 255


def blurf(a, r):
    """Gaussian blur of a float field without 8-bit banding (the fields are cut later, so their slopes must stay smooth)."""
    return gaussian_filter(np.clip(a, 0, 1).astype(np.float32), r, mode=('nearest', 'wrap'))


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def fields():
    spec = arr(Image.open(os.path.join(MAPS, 'earth_specular_2048.jpg')).convert('L').resize((W0, H0), Image.BICUBIC))
    seaf = blurf(spec, 9)                                     # cut at .5: simplified coasts (small inlets and islets melt away)
    land = 1 - ss(.45, .55, seaf)
    day = arr(Image.open(os.path.join(MAPS, 'earth_atmos_2048.jpg')).convert('RGB').resize((W0, H0), Image.BICUBIC))
    r, g, b = day[..., 0], day[..., 1], day[..., 2]; lum = day.mean(-1)
    lat = np.abs(90 - (np.arange(H0) + .5) / H0 * 180)[:, None] * np.ones((1, W0), np.float32)
    ice = np.clip(np.clip((lum - .62) * 6, 0, 1) + ss(62, 72, lat), 0, 1)
    desert = np.clip((r - g) * 7 + (lum - .38) * 2.5, 0, 1) * (1 - ss(55, 65, lat))
    forest = np.clip((g - r) * 5 + (.32 - lum) * 4, 0, 1)
    steppe = np.clip(1 - np.abs(r - g) * 9, 0, 1) * np.clip((lum - .25) * 4, 0, 1) * .8
    grass = np.full_like(lum, .55)
    F = np.stack([blurf(x, 12) for x in (forest, grass, steppe, desert, ice)], -1)
    near = blurf(land, 6)                                     # cut at .17: the lighter shelf band along the coasts
    cl = arr(Image.open(os.path.join(MAPS, 'earth_clouds_1024.png')).convert('RGBA').getchannel('A').resize((W0, H0), Image.BICUBIC))
    c = blurf(cl, 10)                                         # cut at .275: the big rounded cloud shapes only
    th = blurf(ss(.25, .3, c), 18)                            # cloud thickness: their shadow on the ground
    return seaf, F, near, c, th


def cut(f, t, soft=1.0):
    """f >= t as a crisp mask with a one-pixel anti-aliased edge, measured on the screen (supersampled) grid."""
    gy, gx = np.gradient(f)
    g = np.sqrt(gx * gx + gy * gy) + 1e-6
    return np.clip((f - t) / (g * soft) + .5, 0, 1)


def line(f, t, w):
    """A line w supersampled pixels wide along the contour f == t, anti-aliased."""
    gy, gx = np.gradient(f)
    g = np.sqrt(gx * gx + gy * gy) + 1e-6
    d = np.abs(f - t) / g
    return np.clip(w / 2 - d + .5, 0, 1)


PAL = np.stack([hexc('#3f9a4c'), hexc('#6fbf52'), hexc('#b9c46a'), hexc('#e8c47c'), hexc('#eef4fa')])
NIGHT = hexc('#0e1a46')
LE = np.array([-.8, .35, .5], np.float32); LE /= np.linalg.norm(LE)   # v5r37: the sun more from the left, so the night side shows at the right of the launch frames


def earth(name, cx, cy, r, FL, lat0=-6, lon0=20, tilt=-14, ss_=2):
    seaf, F, near, cf, thf = FL
    sky = Image.open(os.path.join(SKY, name)).convert('RGB'); W, H = sky.size
    halo_r = r * 1.07
    x0, x1 = max(0, int(cx - halo_r) - 2), min(W, int(cx + halo_r) + 3)
    y0, y1 = max(0, int(cy - halo_r) - 2), min(H, int(cy + halo_r) + 3)
    bw, bh = x1 - x0, y1 - y0
    ys, xs = np.mgrid[0:bh * ss_, 0:bw * ss_].astype(np.float32)
    nx = ((xs + .5) / ss_ + x0 - cx) / r; ny = -((ys + .5) / ss_ + y0 - cy) / r
    rr = nx * nx + ny * ny; dist = np.sqrt(rr); nz = np.sqrt(np.clip(1 - rr, 0, 1))
    t, p = np.radians(tilt), np.radians(lat0)
    X1 = nx * np.cos(t) - ny * np.sin(t); Y1 = nx * np.sin(t) + ny * np.cos(t)
    Y2 = Y1 * np.cos(p) + nz * np.sin(p); Z2 = -Y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(Y2, -1, 1))); lon = np.degrees(np.arctan2(X1, Z2)) + lon0
    u, v = (lon + 180) / 360, (90 - lat) / 180
    L = LE; ndl = nx * L[0] + ny * L[1] + nz * L[2]
    # ground: flat land classes (the strongest field wins, cut per output pixel), a flat sea with a flat shelf band
    sf = sample(seaf, u, v); sea = cut(sf, .5)
    Fs = sample(F, u, v); lc = PAL[Fs.argmax(-1)]
    sh = cut(sample(near, u, v), .17)
    sc = hexc('#2b74c8') * (1 - sh)[..., None] + hexc('#3f90d8') * sh[..., None]
    col = sc * sea[..., None] + lc * (1 - sea)[..., None]
    ink = line(sf, .5, 1.6 * ss_)
    col = col * (1 - .75 * ink[..., None]) + hexc('#163f6a') * (.75 * ink)[..., None]
    # light: two flat day bands with a crisp step, then a soft terminator into a deep blue night
    lit2 = cut(ndl, .36, 1.5)
    band = .78 + .22 * lit2
    # v5r38: a crisp toon terminator (a cut on the light, like the day bands) into a clear night on the right third, deepening
    # softly past it; v5r37's soft ramp alone barely showed in the launch frames
    night = np.clip(.72 * (1 - cut(ndl, .2, 1.5)) + .28 * ss(.2, -.3, ndl), 0, 1)
    c = sample(cf, u, v); ca = cut(c, .275); th = sample(thf, u, v)
    cs = cut(sample(cf, u + .0016, v + .0012), .275)          # the cloud's shadow on the ground, offset away from the light
    ground = col * (1 - .2 * cs * (1 - ca))[..., None] * band[..., None]
    under = cut(sample(cf, u + .003, v + .0022), .275)       # the cloud shifted toward the dark side: its lower edge
    lower = np.clip(ca - under, 0, 1)
    cw = hexc('#fbfdff') * lit2[..., None] + hexc('#d4def0') * (1 - lit2)[..., None]
    cw = cw * (1 - .2 * lower)[..., None] + hexc('#7f95c4') * (.2 * lower)[..., None]
    out = ground * (1 - ca[..., None]) + cw * ca[..., None]
    out = out * (1 - .8 * night[..., None]) + NIGHT * (.8 * night)[..., None] * (1 - .25 * ca[..., None]) + hexc('#3a4a80') * (.82 * night * ca * .25)[..., None]
    # atmosphere inside the limb: a blue band, brighter on the lit side, a teal edge on the dark side, a thin ink line at the edge
    fr = ss(.55, .985, 1 - nz) ; lit = ss(-.25, .45, ndl); back = ss(.05, -.45, ndl)
    air = hexc('#8fd0ff')
    out = out * (1 - .35 * fr * (1 - .5 * back))[..., None] + air * (fr * (.25 + .75 * lit))[..., None] * .8
    rim = ss(.955, .994, dist) * (dist < 1)
    out = out + hexc('#fff2d8') * (rim * lit * .55)[..., None] + hexc('#4fd6c8') * (rim * back * .45)[..., None]
    edge = line(dist * r * ss_, r * ss_ * .9985, 1.4 * ss_)
    out = out * (1 - .55 * edge[..., None]) + hexc('#17305a') * (.55 * edge)[..., None]
    # the sky with a soft halo just outside the disc (its glow follows the light round the limb)
    big = arr(sky.crop((x0, y0, x1, y1)).resize((bw * ss_, bh * ss_), Image.BICUBIC))
    hz = np.clip((dist - 1) / .06, 0, 1); halo = (1 - hz) ** 2.2 * (dist >= .995)
    lit_o = ss(-.35, .55, nx * L[0] + ny * L[1])               # the light's side of the limb, seen from outside
    hc = hexc('#9fd8ff') * (.55 * lit_o + .12)[..., None] + hexc('#4fd6c8') * (.25 * (1 - lit_o))[..., None]
    big = big + hc * halo[..., None] * .7
    m = cut(-dist, -1.0)[..., None]
    comp = big * (1 - m) + np.clip(out, 0, 1) * m
    tile = Image.fromarray((np.clip(comp, 0, 1) * 255 + .5).astype(np.uint8)).resize((bw, bh), Image.LANCZOS)
    sky.paste(tile, (x0, y0))
    sky.save(os.path.join(R, name), quality=92, method=6); print(name, W, H, 'disc', round(2 * r), 'px')


if __name__ == '__main__':
    FL = fields()
    only = os.environ.get('ONLY')
    for name, args, kw in [('route-earth.webp', (454, 1873, 835), {}), ('route-earth-c.webp', (227, 936.5, 417.5), {}),
                           ('route-earth-wide.webp', (984.6, 1365.4, 1058), dict(lat0=14, lon0=-6))]:
        if only and only not in name: continue
        earth(name, *args, FL, **kw)
