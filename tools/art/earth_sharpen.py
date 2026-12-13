# v5r16: Earth read as smeared after the v5r15 cloud calming. Restore crisp detail on the disc only: an unsharp mask at two radii
# (fine cloud edges and coastlines), weighted to the lit disc (the sky, stars and limb glow are untouched).
# python3 tools/art/earth_sharpen.py   (in place on public/art/route/route-earth[-wide|-c].webp)
import numpy as np
from PIL import Image, ImageFilter
R = 'public/art/route/'
for name in ('route-earth.webp', 'route-earth-wide.webp', 'route-earth-c.webp'):
    im = Image.open(R + name).convert('RGB'); a = np.asarray(im, np.float32)
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    disc = Image.fromarray((np.clip((lum - 28) / 30, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
    s = im.filter(ImageFilter.UnsharpMask(radius=2.4, percent=55, threshold=2)).filter(ImageFilter.UnsharpMask(radius=.9, percent=60, threshold=1))
    Image.composite(s, im, disc).save(R + name, quality=92, method=6); print(name, im.size)
