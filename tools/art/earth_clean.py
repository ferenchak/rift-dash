# v5r19: a clean, high-res Earth for the route backdrops (route-earth[-c|-wide].webp; launch and the Earth return play over them).
# v5r18's toon pass quantised the map into flat patches (it read as camouflage) and its hard-edged clouds read as snow over
# Africa. This keeps the map at full detail: the three.js example earth_day_4096.jpg (NASA Blue Marble, no clouds, ice only at
# the poles), a light grade toward the cast (warmer land, friendlier sea, a touch of saturation, no posterising), a soft
# separate cloud layer (earth_clouds_1024.png, blurred, at most ~half opacity and thinned over tropical land so Africa stays
# clear), soft two-step light with a gentle terminator, a warm rim on the lit limb, a teal back rim and the thin blue halo.
# The sky around the disc comes from the v5r16 files (before any Earth pass, so the halo is not doubled).
# SRC=<dir with the v5r16 route-earth*.webp> python3 tools/art/earth_clean.py <maps dir> [out_dir]
import sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planet_toon as P

MAPS = P.MAPS


def maps():
    day = Image.open(os.path.join(MAPS, 'earth_day_4096.jpg')).convert('RGB')
    day = ImageEnhance.Color(day).enhance(1.18).filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=1))
    d = np.asarray(day, np.float32) / 255
    sea = np.clip((d[..., 2] - d[..., 0]) * 3, 0, 1)[..., None] * np.clip(1 - d.mean(-1) * 2.2, 0, 1)[..., None]
    d = d * (1 - .5 * sea) + (d * .5 + np.array([.08, .26, .55])) * .5 * sea            # deep sea lifted toward the game's blue
    land = 1 - sea
    d = d * (1 - .3 * land) + np.clip(d * np.array([1.1, 1.04, .9]) * 1.12 + .02, 0, 1) * .3 * land   # warmer, lighter land
    H, W = d.shape[:2]
    cl = Image.open(os.path.join(MAPS, 'earth_clouds_1024.png')).convert('RGBA').getchannel('A').resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    c = np.asarray(cl, np.float32) / 255
    lat = np.linspace(90, -90, H)[:, None] * np.ones((1, W))
    trop = P.ss(40, 22, np.abs(lat + 8))                                                # thin the tropical bands (no blobs over Africa)
    c = c * (1 - .7 * trop * land[..., 0]) * (1 - .35 * trop)
    c = np.clip(c * 1.15, 0, 1) ** 1.5 * .58
    return np.clip(d, 0, 1), c


def earth(name, cx, cy, r, day, cld, lat0=-6, lon0=20, tilt=-14, ss_=2):
    src = Image.open(os.path.join(P.SRC, name)).convert('RGB'); W, H = src.size
    Ws, Hs, nx, ny, nz, dist = P.grid(W, H, cx, cy, r, ss_)
    t, p = np.radians(tilt), np.radians(lat0)
    x1 = nx * np.cos(t) - ny * np.sin(t); y1 = nx * np.sin(t) + ny * np.cos(t)
    y2 = y1 * np.cos(p) + nz * np.sin(p); z2 = -y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(y2, -1, 1))); lon = np.degrees(np.arctan2(x1, z2)) + lon0
    u, v = (lon + 180) / 360, (90 - lat) / 180
    col = P.sample(day, u, v); c = P.sample(cld, u, v); cs = P.sample(cld, u + .0018, v + .0013)
    L = np.array([-.62, .5, .6]); L /= np.linalg.norm(L)
    ndl = nx * L[0] + ny * L[1] + nz * L[2]
    lit = .1 + .45 * P.ss(-.15, .12, ndl) + .45 * P.ss(.1, .6, ndl)                    # soft two-step light (a light toon grade)
    col = col * (1 - .22 * cs[..., None])
    ground = col * lit[..., None] + np.array([.04, .07, .16]) * P.ss(.05, -.2, ndl)[..., None] * .5
    cloud = np.array([.97, .98, 1.0]) * (.25 + .75 * P.ss(-.15, .3, ndl))[..., None] + np.array([.05, .08, .16]) * P.ss(.1, -.2, ndl)[..., None]
    out = ground * (1 - c[..., None]) + cloud * c[..., None]
    P.composite(src, out, r, ss_, cx, cy, ndl, nz, L, dist, W, H, Ws, Hs, np.array([.45, .75, 1.0]), name)


if __name__ == '__main__':
    day, cld = maps()
    earth('route-earth.webp', 454, 1873, 835, day, cld)
    earth('route-earth-c.webp', 227, 936.5, 417.5, day, cld)
    earth('route-earth-wide.webp', 1142.5, 1592.7, 1094.5, day, cld, lat0=-30, lon0=15)
