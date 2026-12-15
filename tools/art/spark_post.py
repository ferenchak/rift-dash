# v5r35: finishing pass for tools/art/spark_toon.py renders: a soft warm glow around the orange eyes and chest light (the
# lit parts are found by colour), then the game sizes: art/spark.webp 768x768, art/full/spark.webp 480x640 (RGBA WebP).
#   python3 tools/art/spark_post.py <render dir> <public dir>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
src, pub = sys.argv[1], sys.argv[2]


def glow(im, rad):
    a = np.asarray(im).astype(np.float32) / 255
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    lit = ((r > .85) & (g > .35) & (g < .85) & (b < .4) & (al > .5)).astype(np.float32)
    m = Image.fromarray((lit * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(rad))
    k = np.asarray(m).astype(np.float32)[..., None] / 255 * .55
    col = np.array([1.0, .62, .25], np.float32)
    rgb = 1 - (1 - a[..., :3]) * (1 - k * col)   # screen the warm light over the art
    out = np.dstack([rgb, np.maximum(al, np.minimum(1, k[..., 0] * .0 + al))])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


p = glow(Image.open(os.path.join(src, 'p.png')).convert('RGBA'), 14).resize((768, 768), Image.LANCZOS)
p.save(os.path.join(pub, 'art/spark.webp'), quality=90, method=6)
f = glow(Image.open(os.path.join(src, 'f.png')).convert('RGBA'), 7).resize((480, 640), Image.LANCZOS)
f.save(os.path.join(pub, 'art/full/spark.webp'), quality=90, method=6)
print('ok', p.size, f.size)
