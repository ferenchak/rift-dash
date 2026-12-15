# v5r35: the Earth disc in the route backdrops (route-earth.webp, -c, -wide; the launch cinematic and the Earth stop) repainted
# as a toon globe, in the look of the small toon Earth in route-moon-ret: simplified coastlines (the sea mask blurred and cut),
# a five-colour land palette in big flat regions (forest, grass, steppe, desert, ice), a flat sea with a lighter shelf band
# along the coasts, an ink line on the coasts, rounded cloud swirls with a clean edge and a blue-grey underside, three light
# bands and the warm/teal limb rims of planet_toon. The sky around the disc is kept (the stray brown scribble in the phone
# sky's upper left is painted out first).
#   python3 tools/art/earth_toon.py <maps dir with earth_specular_2048.jpg, earth_atmos_2048.jpg, earth_clouds_1024.png>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
MAPS = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', 'public', 'art', 'route')
sys.argv = [sys.argv[0], MAPS, R]
import planet_toon as pt
ss, sample, grid, light = pt.ss, pt.sample, pt.grid, pt.light
W0, H0 = 4096, 2048


def arr(im):
    return np.asarray(im, np.float32) / 255


def blur(a, r):
    return arr(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)))


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def toon_map():
    spec = arr(Image.open(os.path.join(MAPS, 'earth_specular_2048.jpg')).convert('L').resize((W0, H0), Image.BICUBIC))
    sea = ss(.45, .55, blur(spec, 9))                         # simplified coasts: small inlets and islets melt away
    land = 1 - sea
    day = arr(Image.open(os.path.join(MAPS, 'earth_atmos_2048.jpg')).convert('RGB').resize((W0, H0), Image.BICUBIC))
    r, g, b = day[..., 0], day[..., 1], day[..., 2]; lum = day.mean(-1)
    lat = np.abs(90 - (np.arange(H0) + .5) / H0 * 180)[:, None] * np.ones((1, W0))
    # land classes as smooth fields, then the strongest wins: big flat regions with soft-cut borders
    ice = np.clip((lum - .62) * 6, 0, 1) + ss(62, 72, lat)
    desert = np.clip((r - g) * 7 + (lum - .38) * 2.5, 0, 1) * (1 - ss(55, 65, lat))
    forest = np.clip((g - r) * 5 + (.32 - lum) * 4, 0, 1)
    steppe = np.clip(1 - np.abs(r - g) * 9, 0, 1) * np.clip((lum - .25) * 4, 0, 1) * .8
    grass = np.full_like(lum, .55)
    F = np.stack([blur(x / 2 if x.max() > 1 else x, 10) for x in (forest, grass, steppe, desert, np.clip(ice, 0, 1))], -1)
    cls = F.argmax(-1)
    pal = np.stack([hexc('#3f9a4c'), hexc('#6fbf52'), hexc('#b9c46a'), hexc('#e8c47c'), hexc('#eef4fa')])
    lc = pal[cls]
    lc = np.stack([blur(lc[..., i], 1.6) for i in range(3)], -1)   # anti-aliased borders between regions
    # sea: one friendly blue, a lighter shelf band along the coasts, and the ink line on the coast itself
    near = blur(land, 6)
    sc = hexc('#2b74c8') * (1 - ss(.05, .3, near))[..., None] + hexc('#3f90d8') * ss(.05, .3, near)[..., None]
    col = sc * sea[..., None] + lc * land[..., None]
    edge = np.clip(1 - np.abs(blur(land, 2.2) - .5) * 2.6, 0, 1)
    col = col * (1 - .7 * edge[..., None]) + hexc('#163f6a') * (.7 * edge)[..., None]
    # clouds: the big shapes only, rounded and cut with a clean edge
    cl = arr(Image.open(os.path.join(MAPS, 'earth_clouds_1024.png')).convert('RGBA').getchannel('A').resize((W0, H0), Image.BICUBIC))
    c = blur(cl, 10)
    a = ss(.25, .3, c)
    a = blur(a, 1.4)
    th = blur(a, 18)
    return np.clip(col, 0, 1), np.dstack([a, th])


def earth(name, cx, cy, r, day, cld, lat0=-6, lon0=20, tilt=-14, ss_=2):
    src = Image.open(os.path.join(R, name)).convert('RGB'); W, H = src.size
    Ws, Hs, nx, ny, nz, dist = grid(W, H, cx, cy, r, ss_)
    t, p = np.radians(tilt), np.radians(lat0)
    x1 = nx * np.cos(t) - ny * np.sin(t); y1 = nx * np.sin(t) + ny * np.cos(t)
    y2 = y1 * np.cos(p) + nz * np.sin(p); z2 = -y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(y2, -1, 1))); lon = np.degrees(np.arctan2(x1, z2)) + lon0
    u, v = (lon + 180) / 360, (90 - lat) / 180
    col = sample(day, u, v); C2 = sample(cld, u, v); c = C2[..., 0]; th = C2[..., 1]
    under = sample(cld[..., 0], u + .003, v + .0022)          # the cloud shape shifted toward the dark side: its underside
    ndl, band, L = light(nx, ny, nz)
    band = .32 + .3 * ss(-.12, .02, ndl) + .38 * ss(.2, .3, ndl)   # three flat bands with short steps
    shadow = sample(cld[..., 0], u + .0016, v + .0012)
    ground = col * (1 - .22 * shadow[..., None]) * band[..., None] + np.array([.04, .08, .2]) * ss(.05, -.15, ndl)[..., None] * .5
    cw = np.where((ndl > .25)[..., None], hexc('#fbfdff'), hexc('#aebfdc'))
    cw = cw * (1 - .18 * np.clip((c - under) * 3, 0, 1))[..., None] + hexc('#3050a0') * (.06 * np.clip((c - under) * 3, 0, 1))[..., None]   # a blue-grey lower edge on each cloud
    cw = cw * (.45 + .55 * ss(-.15, .0, ndl))[..., None]
    out = ground * (1 - c[..., None]) + cw * c[..., None]
    # limb: the warm rim on the lit side and the teal rim on the dark side, a thin ink line at the edge
    fr = ss(.6, .98, 1 - nz); lit = ss(-.2, .5, ndl); back = ss(.0, -.5, ndl)
    air = np.array([.5, .8, 1.0])
    out = out * (1 - .3 * fr[..., None]) + air * (fr * (.3 + .7 * lit))[..., None] * .75
    rim = ss(.93, .99, dist) * (dist < 1)
    out = out + np.array([1.0, .95, .85]) * (rim * lit * .5)[..., None] + np.array([.3, .85, .8]) * (rim * back * .4)[..., None]
    ink = ss(.992, .997, dist) * (dist < 1.0)
    out = out * (1 - .5 * ink[..., None]) + hexc('#17305a') * (.5 * ink)[..., None]
    big = arr(src.resize((Ws, Hs), Image.BICUBIC))
    m = np.clip((1 - dist) * r * ss_ / 1.5, 0, 1)[..., None]
    comp = big * (1 - m) + np.clip(out, 0, 1) * m
    img = Image.fromarray((np.clip(comp, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img.save(os.path.join(R, name), quality=90, method=6); print(name, W, H)


def describble(name, box):
    im = Image.open(os.path.join(R, name)).convert('RGB'); a = np.asarray(im).astype(np.float32)
    x0, y0, x1, y1 = box; reg = im.crop(box)
    med = np.asarray(reg.filter(ImageFilter.MedianFilter(13))).astype(np.float32); rr = a[y0:y1, x0:x1]
    d = (rr[..., 0] - rr[..., 2]) - (med[..., 0] - med[..., 2])
    m = ((d > 8) | (np.abs(rr - med).sum(-1) > 16)).astype(np.uint8) * 255
    m = np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(5))).astype(np.float32)[..., None] / 255
    a[y0:y1, x0:x1] = rr * (1 - m) + med * m
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(R, name), quality=92, method=6)


if __name__ == '__main__':
    describble('route-earth.webp', (90, 505, 260, 690)); describble('route-earth-c.webp', (45, 250, 130, 345))
    day, cld = toon_map()
    earth('route-earth.webp', 454, 1873, 835, day, cld)
    earth('route-earth-c.webp', 227, 936.5, 417.5, day, cld)
    earth('route-earth-wide.webp', 984.6, 1365.4, 1058, day, cld, lat0=14, lon0=-6)   # v5r35: refitted (the v5r29 sky moved the disc)
