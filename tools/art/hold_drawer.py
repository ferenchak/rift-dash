# v5r19: the cargo hold frames (art/story/hold[-wide].webp) had one drawer left glowing orange on the right rack; it read as a
# stray UI box. The drawer is replaced by the one a row above it (same column, same perspective), feathered in.
# python3 tools/art/hold_drawer.py <story dir>
import sys, os
import numpy as np
from PIL import Image, ImageFilter
D = sys.argv[1]
for name, box, dy in (('hold.webp', (880, 560, 1080, 760), 158), ('hold-wide.webp', (1380, 360, 1580, 500), 100)):
    im = Image.open(os.path.join(D, name)).convert('RGB'); a = np.asarray(im).astype(np.float32)
    m = np.zeros(a.shape[:2], np.float32); x0, y0, x1, y1 = box
    sub = a[y0:y1, x0:x1]; m[y0:y1, x0:x1] = ((sub[..., 0] - sub[..., 2] > 10) & (sub[..., 0] > 55)).astype(np.float32)
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(23)).filter(ImageFilter.GaussianBlur(5))
    m = np.asarray(mi, np.float32)[..., None] / 255
    src = np.roll(a, dy, 0)   # the pixels one drawer up, moved down onto this one
    out = a * (1 - m) + src * m
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(D, name), quality=90, method=6); print(name)
