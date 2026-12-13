# v5r17: Earth with real continents for the route backdrops (route-earth[-c|-wide].webp; the launch cinematic plays over them).
# The old disc was procedural noise (blotchy continents, soft tiling clouds). This projects an equirectangular Blue Marble map
# onto the same disc (centre and radius fitted to the old art by RANSAC on the blue limb), adds the cloud layer with a faint
# shadow, lights it from the upper left with a soft terminator, and puts a fresnel atmosphere on it: a blue rim inside the limb
# and a thin halo outside it, strongest on the lit side. The sky (stars, nebula, the Moon) is kept from the old file.
# Maps: three.js example textures earth_atmos_2048.jpg and earth_clouds_1024.png (raw.githubusercontent.com/mrdoob/three.js,
# examples/textures/planets), derived from NASA's Blue Marble (public domain).
# SRC=<dir with the v5r16 route-earth*.webp> python3 tools/art/earth_map.py <maps dir> [out_dir]
import sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

R = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'art', 'route')
MAPS = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else R; SRC = os.environ.get('SRC', R)


def load_maps():
    day = Image.open(os.path.join(MAPS, 'earth_atmos_2048.jpg')).convert('RGB')
    day = ImageEnhance.Color(day).enhance(1.25); day = ImageEnhance.Brightness(day).enhance(1.12)
    day = day.resize((4096, 2048), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    d = np.asarray(day, np.float32) / 255
    # lift the deep ocean towards the game's blue a touch, so the sea reads as sea next to the navy UI
    sea = np.clip((d[..., 2] - d[..., 0]) * 3, 0, 1)[..., None] * np.clip(1 - d.mean(-1) * 2.2, 0, 1)[..., None]
    d = d * (1 - .45 * sea) + np.array([.07, .2, .42]) * .45 * sea
    cl = Image.open(os.path.join(MAPS, 'earth_clouds_1024.png')).convert('RGBA').getchannel('A').resize((4096, 2048), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.5))
    c = np.asarray(cl, np.float32) / 255
    c = np.clip(c * 1.3, 0, 1) ** 1.25 * .85
    return np.clip(d, 0, 1), c


def sample(tex, u, v):
    H, W = tex.shape[:2]; x = (u % 1) * (W - 1); y = np.clip(v, 0, 1) * (H - 1)
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); x1 = (x0 + 1) % W; y1 = np.minimum(y0 + 1, H - 1)
    fx = x - x0; fy = y - y0
    if tex.ndim == 3: fx, fy = fx[..., None], fy[..., None]
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy


def render(name, cx, cy, r, day, cld, lat0=-6, lon0=20, tilt=-14, ss=2):
    src = Image.open(os.path.join(SRC, name)).convert('RGB'); W, H = src.size
    Ws, Hs = W * ss, H * ss
    ys, xs = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    nx = ((xs + .5) / ss - cx) / r; ny = -((ys + .5) / ss - cy) / r
    rr = nx * nx + ny * ny; inside = rr < 1; dist = np.sqrt(rr)
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    t, p = np.radians(tilt), np.radians(lat0)
    x1 = nx * np.cos(t) - ny * np.sin(t); y1 = nx * np.sin(t) + ny * np.cos(t)
    y2 = y1 * np.cos(p) + nz * np.sin(p); z2 = -y1 * np.sin(p) + nz * np.cos(p)
    lat = np.degrees(np.arcsin(np.clip(y2, -1, 1))); lon = np.degrees(np.arctan2(x1, z2)) + lon0
    u, v = (lon + 180) / 360, (90 - lat) / 180
    col = sample(day, u, v); c = sample(cld, u, v)
    cs = sample(cld, u + .0016, v + .0012)                                # the clouds' shadow, offset away from the sun
    col = col * (1 - .35 * cs[..., None])
    col = col * (1 - c[..., None]) + np.array([.97, .98, 1.0]) * c[..., None]
    L = np.array([-.62, .5, .6]); L /= np.linalg.norm(L)
    ndl = nx * L[0] + ny * L[1] + nz * L[2]
    lit = np.clip((ndl + .15) / 1.15, 0, 1) ** .85                       # a soft terminator
    shade = .03 + .97 * lit
    # fresnel atmosphere inside the limb: blue haze that thickens towards the edge, brighter on the lit side
    fr = (1 - nz) ** 2.6
    air = np.array([.42, .68, 1.0])
    out = col * shade[..., None] * (1 - .55 * fr[..., None]) + air * (fr * (.18 + .9 * lit))[..., None]
    out = np.clip(out, 0, 1)
    big = np.asarray(src.resize((Ws, Hs), Image.BICUBIC), np.float32) / 255
    m = np.clip((1 - dist) * r * ss / 1.5, 0, 1)[..., None]              # an anti-aliased disc edge
    comp = big * (1 - m) + out * m
    # the halo outside the limb: a thin glow that falls off over ~3% of the radius, on the lit side
    ex = np.clip(dist - 1, 0, None)
    side = np.clip(((nx / np.maximum(dist, 1e-3)) * L[0] + (ny / np.maximum(dist, 1e-3)) * L[1]) * .9 + .45, 0, 1)
    halo = (np.exp(-ex / .012) * .9 + np.exp(-ex / .05) * .25) * side * (dist >= 1)
    comp = comp + air * halo[..., None] * (1 - comp)
    img = Image.fromarray((np.clip(comp, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img.save(os.path.join(OUT, name), quality=90, method=6)
    print(name, W, H)


if __name__ == '__main__':
    day, cld = load_maps()
    # discs fitted (RANSAC on the blue limb) to the v5r16 art, so the new planet sits where the old one did
    render('route-earth.webp', 454, 1873, 835, day, cld)
    render('route-earth-c.webp', 227, 936.5, 417.5, day, cld)
    render('route-earth-wide.webp', 1142.5, 1592.7, 1094.5, day, cld, lat0=-30, lon0=15)
