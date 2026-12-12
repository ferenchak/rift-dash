# v5r7: Saturn read dull and grey in the story frame. Brighter, warmer grade on the planet and its rings, and a warm rim light
# along the planet's sunlit edge (the bright side, from the mask of lit pixels). python3 art-src/route/grade_saturn.py public
import sys
import numpy as np
from PIL import Image, ImageFilter
R = (sys.argv[1] if len(sys.argv) > 1 else 'public') + '/art/route/'
for n in ['route-saturn', 'route-saturn-c', 'route-saturn-wide']:
    im = Image.open(R + n + '.webp').convert('RGB'); a = np.asarray(im).astype(np.float32) / 255
    lum = a @ np.array([.299, .587, .114], np.float32)
    body = np.clip((lum - .12) / .2, 0, 1)                       # planet and rings (the sky stays as it is)
    # grade: lift mids, more warmth and saturation where the planet is
    g = np.power(a, .82); m = g.mean(axis=2, keepdims=True); g = m + (g - m) * 1.45
    g = g * np.array([1.06, 1.0, .9], np.float32)
    out = a * (1 - body[..., None]) + g * body[..., None]
    # rim light: the edge of the lit body, blurred, warm white, added
    s = max(im.size) / 1080
    mk = Image.fromarray((body * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2 * s))
    er = mk.filter(ImageFilter.MinFilter(int(9 * s) | 1))
    edge = np.clip(np.asarray(mk, np.float32) - np.asarray(er, np.float32), 0, 255) / 255
    edge = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4 * s)), np.float32) / 255
    out = out + edge[..., None] * np.array([1.0, .86, .62], np.float32) * .55
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(R + n + '.webp', quality=88, method=6)
    print(n)
