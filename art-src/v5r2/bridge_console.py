"""v5r2: the bridge console's three placeholder grid panels become dark glass displays (radar, vault, route).
  python3 bridge_console.py <bridge-1080x2340.webp in> <out webp>"""
import sys, math
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
src, out = sys.argv[1:3]
im = Image.open(src).convert("RGBA"); a = np.array(im).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
teal = (g > 100) & (b > 90) & (r < 90); orange = (r > 150) & (g > 80) & (g < 170) & (b < 80)
H = a.shape[0]
def box(mask, x0, x1):
    m = mask.copy(); m[:1825] = False; m[:, :x0] = False; m[:, x1:] = False
    ys, xs = np.nonzero(m); return xs.min(), ys.min(), xs.max(), ys.max()
panels = [box(teal, 0, 330), box(orange, 330, 760), box(teal, 760, 1080)]
print(panels)
d = ImageDraw.Draw(im)
T, A = (79, 214, 200), (255, 178, 74)
for i, (x0, y0, x1, y1) in enumerate(panels):
    w, h = x1 - x0 + 1, y1 - y0 + 1
    p = Image.new("RGBA", (w, h)); pd = ImageDraw.Draw(p)
    for y in range(h):                                     # dark glass with a soft vertical falloff
        k = y / h; pd.line([(0, y), (w, y)], fill=(int(10 + 8 * (1 - k)), int(16 + 12 * (1 - k)), int(26 + 16 * (1 - k)), 255))
    for y in range(0, h, 4):                               # faint scanlines
        pd.line([(0, y), (w, y)], fill=(255, 255, 255, 6))
    c = T if i != 1 else A
    cx, cy = w / 2, h / 2
    if i == 0:      # radar: rings, a sweep, three blips
        for rr in (0.18, 0.32, 0.46):
            R = min(w, h) * rr; pd.ellipse([cx - R, cy - R, cx + R, cy + R], outline=c + (90,), width=2)
        R = min(w, h) * 0.46
        for k in range(24):
            ang = -0.4 - k * 0.03; pd.line([(cx, cy), (cx + R * math.cos(ang), cy + R * math.sin(ang))], fill=c + (int(80 * (1 - k / 24)),), width=3)
        for bx, by in ((0.62, 0.36), (0.36, 0.62), (0.7, 0.66)):
            pd.ellipse([w * bx - 5, h * by - 5, w * bx + 5, h * by + 5], fill=c + (220,))
    elif i == 1:    # vault: a seed glyph, tray bars
        for k in range(8):
            bh = h * (0.25 + 0.5 * ((k * 37) % 10) / 10); x = w * 0.12 + k * w * 0.1
            pd.rounded_rectangle([x, h * 0.86 - bh, x + w * 0.06, h * 0.86], 3, fill=c + (150,))
        pd.line([(w * 0.08, h * 0.88), (w * 0.92, h * 0.88)], fill=c + (120,), width=2)
    else:           # route: dotted path with stops
        pts = [(w * 0.12, h * 0.8), (w * 0.3, h * 0.6), (w * 0.5, h * 0.66), (w * 0.68, h * 0.4), (w * 0.86, h * 0.22)]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = 10
            for t in range(n):
                if t % 2 == 0:
                    pd.line([(xa + (xb - xa) * t / n, ya + (yb - ya) * t / n), (xa + (xb - xa) * (t + 1) / n, ya + (yb - ya) * (t + 1) / n)], fill=c + (150,), width=3)
        for k, (x, y) in enumerate(pts):
            R = 7 if k < 4 else 10
            pd.ellipse([x - R, y - R, x + R, y + R], fill=(A if k == 2 else c) + (230,))
    glow = p.filter(ImageFilter.GaussianBlur(4)); p = Image.alpha_composite(glow, p)
    pd = ImageDraw.Draw(p)
    pd.rectangle([0, 0, w - 1, h - 1], outline=(255, 255, 255, 40), width=2)          # bezel highlight
    pd.line([(2, 2), (w - 3, 2)], fill=(255, 255, 255, 70), width=2)
    im.paste(p, (x0, y0))
im.save(out, "WEBP", quality=84)
