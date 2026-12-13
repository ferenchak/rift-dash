"""v5r19: shop crates that read apart by colour. Recolours only the blue body of the
standard crate renders (orange trim, LEDs and shadow stay), so the starter pack,
the weekly cache and the free daily supply no longer look like one box.
python3 tools/art/shop_crates.py public/art/chests"""
import sys, numpy as np
from PIL import Image
D = sys.argv[1]
def recolour(src, dst, hue, sat=1.0, val=1.0):
    im = Image.open(f'{D}/{src}.webp').convert('RGBA')
    a = np.array(im); hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    h = hsv[..., 0] * 360 / 255; s = hsv[..., 1] / 255
    # soft mask over the blue body (hue 190..260), faded at the edges of the band and on grey pixels
    m = np.clip(1 - np.abs(h - 222) / 40, 0, 1) * np.clip((s - .12) / .2, 0, 1)
    nh = (h + (hue - 222) * m) % 360
    hsv[..., 0] = nh * 255 / 360
    hsv[..., 1] = np.clip(hsv[..., 1] * (1 + (sat - 1) * m), 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * (1 + (val - 1) * m), 0, 255)
    rgb = Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')
    out = np.dstack([np.array(rgb), a[..., 3]])
    Image.fromarray(out, 'RGBA').save(f'{D}/{dst}.webp', quality=88, method=6)
# v5r21: the starter pack stays in the crate family (the review found the magenta box off-palette): a deep navy body and
# the orange trim turned to bright gold, so it reads as the premium crate of the same set
def starter(src, dst):
    im = Image.open(f'{D}/{src}.webp').convert('RGBA')
    a = np.array(im); hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    h = hsv[..., 0] * 360 / 255; s = hsv[..., 1] / 255
    mb = np.clip(1 - np.abs(h - 222) / 40, 0, 1) * np.clip((s - .12) / .2, 0, 1)
    mt = np.clip(1 - np.abs(h - 32) / 22, 0, 1) * np.clip((s - .2) / .2, 0, 1)
    h = h + (228 - 222) * mb + (46 - 32) * mt
    hsv[..., 0] = (h % 360) * 255 / 360
    hsv[..., 1] = np.clip(hsv[..., 1] * (1 + .08 * mb - .12 * mt), 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * (1 - .28 * mb + .12 * mt), 0, 255)
    rgb = Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')
    Image.fromarray(np.dstack([np.array(rgb), a[..., 3]]), 'RGBA').save(f'{D}/{dst}.webp', quality=88, method=6)
starter('vic-legendary', 'shop-starter')   # navy and gold premium crate
recolour('cache-weekly', 'shop-weekly', 170, 1.0, 1.08)      # teal cache stack
