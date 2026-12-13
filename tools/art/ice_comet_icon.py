# v5r24: the ice comet's icon (public/art/cosmic/ice-comet.webp, 192 px): the same faceted shard and frost trail the field draws (iceShard in index.html)
import math
from PIL import Image, ImageDraw, ImageFilter
S = 4; N = 192 * S; im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
cx, cy, L, W, ang = N * .56, N * .58, N * .34, N * .135, -.5
tx, ty = math.cos(ang - math.pi / 2 * 1.6), math.sin(ang - math.pi / 2 * 1.6); nx, ny = -ty, tx
trail = Image.new('RGBA', (N, N), (0, 0, 0, 0)); td = ImageDraw.Draw(trail); tl = N * .5
for i in range(40):
    u = i / 40; a = int(120 * (1 - u)); w = W * (.9 + u * 1.2)
    x, y = cx + tx * tl * u, cy + ty * tl * u; td.ellipse((x - w, y - w, x + w, y + w), fill=(150, 210, 255, a // 2))
trail = trail.filter(ImageFilter.GaussianBlur(10 * S)); im.alpha_composite(trail)
for i in range(9):
    u = (i * .137 + .2) % 1; o = math.sin(i * 2.7) * W * (.4 + u * 1.3); x, y = cx + tx * tl * u + nx * o, cy + ty * tl * u + ny * o; r = (1.6 + (1 - u) * 1.6) * S * 1.6
    d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 246, 255, int(255 * (1 - u) * .9)))
def rot(p): x, y = p; c, s = math.cos(ang), math.sin(ang); return (cx + x * c - y * s, cy + x * s + y * c)
P = [(0, -L), (W, -L * .38), (W * .82, L * .5), (0, L * .78), (-W * .82, L * .5), (-W, -L * .38)]; C = (0, -L * .05)
d.polygon([rot(p) for p in P], outline=(10, 26, 60, 255), width=int(3.4 * S * 1.6))
for a, b, c in [(0, 1, '#dff4ff'), (1, 2, '#6fb4ff'), (2, 3, '#2f6fd8'), (3, 4, '#1d4ea8'), (4, 5, '#4a90f0'), (5, 0, '#a8dcff')]:
    d.polygon([rot(C), rot(P[a]), rot(P[b])], fill=c)
d.line([rot(P[5]), rot(P[0]), rot(P[1])], fill=(244, 251, 255, 230), width=int(1.4 * S * 1.6)); d.line([rot(P[0]), rot(C)], fill=(244, 251, 255, 230), width=int(1.2 * S * 1.6))
for q in P: d.line([rot(C), rot(q)], fill=(191, 230, 255, 140), width=S * 2)
im.resize((192, 192), Image.LANCZOS).save('public/art/cosmic/ice-comet.webp', quality=90, method=6)
