# v5r13: tone down the probe event art: the dish was blown out white. Compress highlights, shade the dish
# from a warm top-right key to a cool lower-left, and add a cyan rim light along its upper-right edge.
import sys, numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
H, W, _ = im.shape
lum = im @ np.array([.2126, .7152, .0722], np.float32)
m = np.clip((lum - .5) / .25, 0, 1)                       # the bright dish
mI = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
m = np.asarray(mI).astype(np.float32) / 255
# highlight roll-off (filmic shoulder) everywhere above .55
out = np.where(im > .55, .55 + (1 - np.exp(-(im - .55) * 2.4)) * .38, im)
# shading across the dish: lit top-right, falling off lower-left, cool grey-blue in shadow
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx, cy = 390, 220
d = ((xx - cx) * .7 - (yy - cy) * .7) / 260               # + toward upper right
sh = np.clip(.78 + .22 * d, .5, 1.02)[..., None]
tint = np.array([.86, .93, 1.0], np.float32) * (1 - np.clip(d, 0, 1)[..., None] * .4) + np.array([1.0, .95, .86], np.float32) * np.clip(d, 0, 1)[..., None] * .4
out = out * (1 - m[..., None]) + out * sh * tint * m[..., None]
# rim light: the dish mask edge, offset toward the upper right, cyan
from PIL import ImageDraw
mask = Image.fromarray(((np.asarray(mI) > 110) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
ImageDraw.floodfill(mask, (0, 0), 128)                    # outside = 128: everything else is the filled silhouette
mb = np.asarray(mask) != 128
mask = Image.fromarray((mb * 255).astype(np.uint8))
er = np.asarray(mask.filter(ImageFilter.MinFilter(9))) > 0
edge = (mb & ~er).astype(np.float32)
sh2 = edge
w = np.clip(.5 + 1.2 * d, 0, 1)
rim = np.asarray(Image.fromarray((sh2 * w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))).astype(np.float32) / 255
out = out + rim[..., None] * np.array([.35, .85, 1.0], np.float32) * .75
out = np.clip(out, 0, 1)
Image.fromarray((out * 255).astype(np.uint8)).save(dst, quality=88)
