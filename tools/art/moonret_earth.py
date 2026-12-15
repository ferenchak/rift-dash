# v5r36: the small Earth in the Moon return's sky (route-moon-ret.webp and -wide, the ret_dock frame) swapped for the toon Earth
# of the launch (earth_toon.py): the old globe and its cloud rings are filled with the sky around them (each pixel takes the
# sky mirrored across a circle just outside the old disc, then softened), a soft blue air glow is laid in, and the toon globe
# (flat land colours, ink coasts, rounded clouds, three light bands, limb rims) is rendered over it at the old size.
#   python3 tools/art/moonret_earth.py /path/to/maps   (earth_specular_2048.jpg, earth_atmos_2048.jpg, earth_clouds_1024.png)
import sys, os
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import earth_toon as et
R = et.R


def refill(name, cx, cy, r, k=1.36):
    im = Image.open(os.path.join(R, name)).convert('RGB'); a = np.asarray(im).astype(np.float32); H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = xx - cx, yy - cy; d = np.hypot(dx, dy) + 1e-3; R1 = r * k
    m = d < R1; s = (2 * R1 - d) / d
    sx = np.clip(cx + dx * s, 0, W - 1).astype(int); sy = np.clip(cy + dy * s, 0, H - 1).astype(int)
    fill = a[sy, sx]
    soft = np.asarray(Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * .06))).astype(np.float32)
    w = np.clip((R1 - d) / (r * .12), 0, 1)[..., None]                    # feathered into the untouched sky
    out = a * (1 - w) + soft * w
    g = np.exp(-((d - r) / (r * .16)) ** 2) * (d > r * .9)                 # a soft air glow just outside the limb
    out = out + np.array([60, 140, 255], np.float32) * (g * .32)[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(R, name), quality=92, method=6)


if __name__ == '__main__':
    day, cld = et.toon_map()
    for name, cx, cy, r in [('route-moon-ret.webp', 150, 589, 113), ('route-moon-ret-wide.webp', 766.5, 231, 55)]:
        refill(name, cx, cy, r)
        et.earth(name, cx, cy, r, day, cld, lat0=8, lon0=12, tilt=-14, ss_=3)
