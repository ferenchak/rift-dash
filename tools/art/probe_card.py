# v5r34: composite the toon probe render (RGBA, 1920x1080) over the choice card's navy starfield and write
# public/art/events/probe.webp (960x540). python3 tools/art/probe_card.py render.png public/art/events/probe.webp
import sys, random
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1], sys.argv[2]
W, H = 960, 540
bg = Image.new('RGB', (W, H)); px = bg.load()
cx, cy = W * .58, H * .45
for y in range(H):
    for x in range(W):
        d = min(1.0, (((x - cx) / (W * .62)) ** 2 + ((y - cy) / (H * .75)) ** 2) ** .5)
        t = d * d * (3 - 2 * d)
        px[x, y] = (round(29 + (10 - 29) * t), round(41 + (14 - 41) * t), round(78 + (35 - 78) * t))
rnd = random.Random(34); st = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(st)
for _ in range(260):
    x, y = rnd.random() * W, rnd.random() * H; r = rnd.choice((.6, .8, 1.0, 1.0, 1.4, 1.8)); a = rnd.randint(90, 235)
    dr.ellipse((x - r, y - r, x + r, y + r), fill=(235, 240, 255, a))
bg = Image.alpha_composite(bg.convert('RGBA'), st)
fg = Image.open(src).convert('RGBA').resize((W, H), Image.LANCZOS)
glow = fg.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * .35)   # soft cool halo so the ink edge sits on the navy
bg = Image.alpha_composite(bg, Image.merge('RGBA', (Image.new('L', (W, H), 120), Image.new('L', (W, H), 150), Image.new('L', (W, H), 230), glow)))
Image.alpha_composite(bg, fg).convert('RGB').save(out, 'WEBP', quality=86, method=6)
