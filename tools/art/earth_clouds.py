# v5r15: calm the over-sharpened cloud swirls on Earth's lower left (route-earth[-wide].webp; the launch cinematic pushes in there).
# Cloud pixels (bright, unsaturated) are replaced by a soft, edge-preserving average of themselves, weighted by a mask that is
# strongest on the lower-left limb; land, sea and the limb stay as they were. The glare blob on the limb is pulled down a stop.
# python3 tools/art/earth_clouds.py <src_dir> <out_dir>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
S, O = sys.argv[1], sys.argv[2]
for name, region in (('route-earth.webp', (0.0, .42, .85, 1.0)), ('route-earth-wide.webp', (0.0, .45, .55, 1.0))):
    im = Image.open(os.path.join(S, name)).convert('RGB'); W, H = im.size
    a = np.asarray(im, np.float32) / 255
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    med = np.asarray(im.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    mx, mn = a.max(-1), a.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    cloud = np.clip((mx - .45) / .25, 0, 1) * np.clip((.42 - sat) / .25, 0, 1)
    cloud = np.asarray(Image.fromarray((cloud * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    x0, y0, x1, y1 = region; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); u = xs / W; v = ys / H
    w = np.clip((x1 - u) / (x1 - x0) * 1.6, 0, 1) * np.clip((v - y0) / (y1 - y0) * 1.6, 0, 1)
    k = (cloud * w)[..., None]
    out = a * (1 - k) + (.55 * med + .45 * soft) * k
    glare = np.clip((out.mean(-1) - .82) / .15, 0, 1)[..., None] * w[..., None]
    out = out * (1 - .35 * glare) + out * .78 * (.35 * glare)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(O, name), quality=90, method=6); print(name)
