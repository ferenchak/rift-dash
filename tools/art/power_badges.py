# v5r30: three new power badges built from the existing badge set: the moonlets badge's gunmetal bezel,
# a fresh night-blue face, the cosmic render (pulsar, black hole, a sun for the supernova) and a rim in the power's colour.
# python3 tools/art/power_badges.py  ->  public/art/cosmic/{pulsar-beam,event-horizon,supernova}.webp (192 px)
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
R = os.path.join(os.path.dirname(__file__), '..', '..', 'public', 'art', 'cosmic')
base = Image.open(os.path.join(R, 'moonlets.webp')).convert('RGBA')
S = base.size[0]; C = S / 2
def disc(r, blur=0):
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).ellipse((C - r, C - r, C + r, C + r), fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur)) if blur else m
def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def face(seed):
    f = Image.new('RGBA', (S, S)); px = f.load()
    for y in range(S):
        for x in range(S):
            d = math.hypot(x - C * .9, y - C * .85) / (C * .75)
            k = max(0, 1 - d)
            px[x, y] = (int(14 + 26 * k), int(22 + 34 * k), int(46 + 52 * k), 255)
    dr = ImageDraw.Draw(f); rnd = random.Random(seed)
    for _ in range(26):
        x, y, r = rnd.uniform(30, S - 30), rnd.uniform(30, S - 30), rnd.choice([.6, .8, 1.1, 1.4])
        a = rnd.randint(90, 200); dr.ellipse((x - r, y - r, x + r, y + r), fill=(220, 235, 255, a))
    return f
def glow(col, r, a=170, blur=14):
    g = Image.new('RGBA', (S, S), hexrgb(col) + (0,)); g.putalpha(disc(r, blur).point(lambda v: v * a // 255)); return g
def obj(name, size, dx=0, dy=0, rot=0):
    im = Image.open(os.path.join(R, name + '.webp')).convert('RGBA')
    im = im.crop(im.getbbox())
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True); im = im.crop(im.getbbox())
    im.thumbnail((size, size), Image.LANCZOS); o = Image.new('RGBA', (S, S))
    o.paste(im, (int(C - im.width / 2 + dx), int(C - im.height / 2 + dy)), im)
    # a soft bloom of the object itself, so it glows like the set's painted badges
    bl = o.filter(ImageFilter.GaussianBlur(7)); bl.putalpha(bl.getchannel('A').point(lambda v: min(255, v * 2)))
    return Image.alpha_composite(bl, o)
def rim(img, col):
    # tint the outer lip (r 84..95) toward the power's colour, keeping its light and shade
    t = Image.new('RGBA', (S, S), hexrgb(col) + (255,)); lit = ImageChops.multiply(img, t)
    lit = Image.blend(lit, ImageChops.screen(lit, t), .35)
    m = ImageChops.subtract(disc(96), disc(84)); out = img.copy(); out.paste(lit, (0, 0), m); return out
def build(fn, col, art, seed):
    b = base.copy(); f = face(seed)
    for layer in art: f = Image.alpha_composite(f, layer)
    b.paste(f, (0, 0), disc(68.5, .8)); b = rim(b, col)
    # a thin inner ring of the colour where the face meets the bezel, like the set's lit badges
    ring = Image.new('RGBA', (S, S), hexrgb(col) + (0,)); ring.putalpha(ImageChops.subtract(disc(70.5), disc(68)).point(lambda v: v * 150 // 255))
    b = Image.alpha_composite(b, ring); b.putalpha(ImageChops.multiply(b.getchannel('A'), base.getchannel('A')))
    b.save(os.path.join(R, fn + '.webp'), 'WEBP', quality=90, method=6); print(fn)
def burst(col, n, r0, r1, w, a=220):
    o = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(o)
    for i in range(n):
        an = i / n * 6.283 + .2; rr = r1 if i % 2 == 0 else r1 * .66
        p = [(C + math.cos(an - w) * r0, C + math.sin(an - w) * r0), (C + math.cos(an) * rr, C + math.sin(an) * rr), (C + math.cos(an + w) * r0, C + math.sin(an + w) * r0)]
        d.polygon(p, fill=hexrgb(col) + (a,))
    return o.filter(ImageFilter.GaussianBlur(1.2))
build('pulsar-beam', '#7fe8ff', [glow('#7fe8ff', 40, 190, 16), obj('pulsar', 128, rot=-28)], 3)
build('event-horizon', '#b48cff', [glow('#b48cff', 44, 120, 18), obj('blackhole', 136, dy=2, rot=14)], 5)
build('supernova', '#ff8ad8', [glow('#ff8ad8', 54, 150, 18), burst('#ff9ae0', 12, 30, 68, .2, 255), burst('#ffffff', 6, 26, 56, .2, 255), obj('star-sun', 62)], 7)
