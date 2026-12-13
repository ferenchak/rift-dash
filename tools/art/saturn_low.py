# v5r16: a return backdrop for Saturn with the planet low in frame (route-saturn-ret[-wide].webp): the return cinematic frames
# the ark in the lower third, so the planet moves down and grows to fill the bottom; its old place is filled with the empty
# starfield from lower in the same image. python3 tools/art/saturn_low.py
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = 'public/art/route/'
def mask(W, H, cx, cy, rx, ry, ang, pr, pcx, pcy, feather):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    # rings: a rotated ellipse; planet: a circle
    t = np.linspace(0, 2 * np.pi, 200); ca, sa = np.cos(ang), np.sin(ang)
    pts = [(cx + rx * np.cos(a) * ca - ry * np.sin(a) * sa, cy + rx * np.cos(a) * sa + ry * np.sin(a) * ca) for a in t]
    d.polygon(pts, fill=255); d.ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather))
def go(src, dst, sys_box, k, ny, fill_dy, fill_dx=0):
    im = Image.open(R + src).convert('RGB'); W, H = im.size
    cx, cy, rx, ry, ang, pr, pcx, pcy = sys_box
    m = mask(W, H, cx, cy, rx * 1.1, ry * 1.5, ang, pr * 1.05, pcx, pcy, W * .012)
    # 1) erase: the starfield from fill_dy lower, blended in under the mask
    if fill_dx:   # tile the empty left part of the sky (x 0..fill_dx) across, row by row
        a = np.asarray(im); xs = np.arange(W) % fill_dx; below = Image.fromarray(a[:, xs])
    else: below = im.transform(im.size, Image.AFFINE, (1, 0, 0, 0, 1, fill_dy))
    base = Image.composite(below, im, m)
    # 2) the system, scaled k about its centre and moved so its centre sits at ny*H
    sysim = im.resize((round(W * k), round(H * k)), Image.LANCZOS); sm = m.resize(sysim.size, Image.LANCZOS)
    ox, oy = round(cx - cx * k), round(ny * H - cy * k)
    lay = Image.new('RGB', (W, H)); lm = Image.new('L', (W, H), 0); lay.paste(sysim, (ox, oy)); lm.paste(sm, (ox, oy))
    out = Image.composite(lay, base, lm)
    out.save(R + dst, quality=90); return out
# tall 1080x2340: rings centred near (540,1020), half-axes 560x200, tilt -12 deg; planet r 250 at (500,980)
go('route-saturn.webp', 'route-saturn-ret.webp', (540, 1020, 560, 205, np.radians(-13), 255, 505, 985), 1.3, .74, 700)

go('route-saturn-wide.webp', 'route-saturn-ret-wide.webp', (1200, 515, 560, 205, np.radians(-14), 230, 1130, 465), 1.2, .7, 0, 620)
