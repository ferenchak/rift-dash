"""v5r24: the Tasks icons as gunmetal badges in the Gemini badge style (badges.py): the steel rim of the neutron badge
(art/cosmic/neutron.webp) turned gunmetal, a dark navy well, and the task's own art inside it (the skiff, a rock, the trophy,
the hourglass, the meteors, the chest); the three calendar tabs get a drawn calendar page (1, 7, 30).
  python3 -I tools/art/gemini/task_badges.py   ->  public/art/icons/badge-<id>.webp (160 px)
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public')
N = 320
def rim():
    src = Image.open(os.path.join(PUB, 'art/cosmic/neutron.webp')).convert('RGBA').resize((N, N), Image.LANCZOS)
    a = np.asarray(src).astype(np.float32); yy, xx = np.mgrid[0:N, 0:N]; d = np.hypot(yy - N / 2 + .5, xx - N / 2 + .5) / (N / 2)
    lum = a[..., :3] @ np.array([.3, .59, .11])
    g = np.stack([lum * .78 + 18, lum * .82 + 22, lum * .92 + 30], -1)   # gunmetal: the steel rim's shading, cooled and darkened
    ring = np.clip((d - .74) / .02, 0, 1)[..., None]
    well = np.zeros_like(g)   # the inner well: navy, lit from the upper left
    t = np.clip(np.hypot(yy - N * .36, xx - N * .36) / (N * .62), 0, 1)[..., None]
    well[:] = np.array([38, 52, 92]) * (1 - t) + np.array([10, 14, 30]) * t
    out = g * ring + well * (1 - ring)
    inner = np.clip((.745 - d) / .015, 0, 1) * np.clip((d - .70) / .03, 0, 1)   # a thin dark ink line where the well meets the rim
    out = out * (1 - inner[..., None] * .75)
    al = a[..., 3:4]
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), al]).astype(np.uint8), 'RGBA')
def place(base, art, scale=.6, dy=0):
    im = Image.open(os.path.join(PUB, art)).convert('RGBA'); bb = im.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox(); im = im.crop(bb)
    s = N * scale / max(im.size); im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda v: int(v * .6)))
    x, y = (N - im.width) // 2, (N - im.height) // 2 + int(dy * N)
    lay = Image.new('RGBA', (N, N), (0, 0, 0, 0)); lay.alpha_composite(sh, (x + 5, y + 7)); lay = lay.filter(ImageFilter.GaussianBlur(5))
    lay.alpha_composite(im, (x, y)); return clip(base, lay)
def clip(base, lay):
    yy, xx = np.mgrid[0:N, 0:N]; m = np.clip((N * .372 - np.hypot(yy - N / 2, xx - N / 2)) / 2, 0, 1).astype(np.float32)
    la = np.asarray(lay).copy().astype(np.float32); la[..., 3] *= m
    out = base.copy(); out.alpha_composite(Image.fromarray(la.astype(np.uint8), 'RGBA')); return out
def calendar(base, num):
    lay = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); x0, y0, x1, y1 = N * .3, N * .3, N * .7, N * .7
    d.rounded_rectangle((x0 + 6, y0 + 8, x1 + 6, y1 + 8), 18, fill=(0, 0, 0, 120))
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=(206, 214, 228, 255), outline=(14, 20, 38, 255), width=5)
    d.rounded_rectangle((x0, y0, x1, y0 + N * .11), 18, fill=(240, 160, 48, 255)); d.rectangle((x0 + 2, y0 + N * .07, x1 - 2, y0 + N * .11), fill=(240, 160, 48, 255))
    d.line((x0 + 2, y0 + N * .11, x1 - 2, y0 + N * .11), fill=(14, 20, 38, 255), width=4)
    for x in (N * .4, N * .6): d.rounded_rectangle((x - 6, y0 - 16, x + 6, y0 + 18), 6, fill=(60, 68, 84, 255), outline=(14, 20, 38, 255), width=3)
    f = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', int(N * (.2 if len(num) < 2 else .17)))
    d.text((N / 2, y0 + N * .26), num, font=f, fill=(20, 28, 52, 255), anchor='mm')
    return clip(base, lay.filter(ImageFilter.GaussianBlur(.6)))
def save(im, k): f = os.path.join(PUB, 'art/icons/badge-%s.webp' % k); im.resize((160, 160), Image.LANCZOS).save(f, 'WEBP', quality=88, method=6, alpha_quality=92); print(f)
if __name__ == '__main__':
    R = rim()
    # v5r27: the glyphs fill about 60% of the badge (they were ~30% by area), like the shop and upgrade icons; the wide skiff a little more
    for k, art, sc, dy in [('clear', 'art/icons/task-clear.webp', .72, .01), ('rocks', 'art/icons/task-rocks.webp', .64, 0), ('stars3', 'art/icons/rank-trophy.webp', .62, 0),
                           ('surv', 'art/icons/rank-survival.webp', .62, 0), ('shower', 'art/ui/ui-meteors.webp', .64, 0), ('chest', 'art/chests/chest-common.webp', .64, .01)]:
        save(place(R, art, sc, dy), k)
    for k, n in [('daily', '1'), ('weekly', '7'), ('monthly', '30')]: save(calendar(R, n), k)
