"""SUPERSEDED in v5r22: the crates now come from the Gemini sheets (art-src/gemini, tools/art/gemini/crates.py).
v5r17: the supply crates (art-src/props/build_crates.py renders) into the game's webps.

  python3 tools/art/crate_post.py /tmp/crates public/art

vic-<tier>[-open].webp 384: one square crop shared by all eight renders, so tiers keep their sizes and closed -> open lines up;
the open state gets the light spilling out of the hold (a soft beam and a glow in the tier's colour, added over the render).
chest-<tier>[-meshy].webp 256 and icons/chest-legendary.webp: the closed crates, one crop for all tiers.
chests/cache-weekly.webp 430 x 360: the weekly cache, an epic crate with a common one leaning on it.
"""
import sys, os
from PIL import Image, ImageFilter, ImageChops, ImageDraw

SRC, ART = sys.argv[1], sys.argv[2]
T = ["common", "rare", "epic", "legendary"]
COL = {"common": (143, 228, 255), "rare": (79, 230, 200), "epic": (196, 154, 255), "legendary": (255, 210, 90)}
im = {(t, o): Image.open(os.path.join(SRC, t + ("-open" if o else "") + ".png")).convert("RGBA") for t in T for o in (0, 1)}


def union(keys, pad):
    bb = [im[k].getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox() for k in keys]
    x0, y0, x1, y1 = min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb)
    cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) + pad * 2
    return (int(cx - s / 2), int(cy - s / 2), int(cx + s / 2), int(cy + s / 2))


def spill(a, t):
    """Light out of the open hold: the bright pixels of the mouth, blurred wide, plus a soft beam upward."""
    W, H = a.size; c = COL[t]
    lum = a.convert("RGB").convert("L"); al = a.getchannel("A")
    hot = ImageChops.multiply(lum.point(lambda v: 255 if v > 205 else 0), al)
    bb = hot.crop((0, 0, W, int(H * .7))).getbbox() or (W // 3, H // 3, 2 * W // 3, H // 2)
    beam = Image.new("L", (W, H), 0); d = ImageDraw.Draw(beam)
    mx0, mx1, my = bb[0] + (bb[2] - bb[0]) * .12, bb[2] - (bb[2] - bb[0]) * .12, (bb[1] + bb[3]) / 2
    d.polygon([(mx0, my), (mx1, my), (mx1 + W * .1, my - H * .42), (mx0 - W * .1, my - H * .42)], fill=120)
    beam = beam.filter(ImageFilter.GaussianBlur(W * .05))
    fade = Image.linear_gradient("L").resize((W, H)).point(lambda v: v)   # 0 at the top, 255 at the bottom
    beam = ImageChops.multiply(beam, fade)
    glow = hot.filter(ImageFilter.GaussianBlur(W * .03)).point(lambda v: min(255, int(v * 2.2)))
    L = ImageChops.lighter(beam, glow)
    col = Image.new("RGBA", (W, H), c + (0,)); col.putalpha(L)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0)); base.alpha_composite(col); base.alpha_composite(a)
    # the mouth's light also over the lid's lower half and the cargo: an additive pass where the crate is
    add = Image.merge("RGB", [glow.point(lambda v, k=k: int(v * k / 255 * .55)) for k in c])
    rgb = ImageChops.add(base.convert("RGB"), add)
    # v5r18: warm light inside: the lid's underside and the hold lit gold from the mouth (it read flat blue), and a short burst of
    # rays from the mouth behind the lid; the gold is mixed with the tier's colour
    import numpy as np
    warm = np.array([255, 200, 110], np.float32) * .88 + np.array(c, np.float32) * .12
    A = np.asarray(al, np.float32) / 255; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    cxm, cym = (bb[0] + bb[2]) / 2, my
    above = np.clip((cym - ys) / (H * .38), 0, 1); near = np.exp(-((xs - cxm) / (W * .26)) ** 2)
    lid = (1 - above) * (ys < cym + H * .02) * near * A
    hold = np.exp(-(((xs - cxm) / (W * .22)) ** 2 + ((ys - cym - H * .02) / (H * .07)) ** 2)) * A
    R = np.asarray(rgb, np.float32)
    k = (lid * .22 + hold * .7)[..., None]   # v5r19: the lid now has its own lit detail (build_crates.py), so less flat gold over it
    R = R * (1 - .35 * k) + warm * k + warm * (hold * .25)[..., None]
    ang = np.arctan2(ys - cym, xs - cxm); dist = np.hypot(xs - cxm, ys - cym) / W
    rays = (np.cos(ang * 9 + .4) * .5 + .5) ** 6 * np.clip((cym - ys) / (H * .12), 0, 1) * np.clip(1 - dist / .5, 0, 1) * np.clip(dist / .06, 0, 1)
    edge = np.clip(np.minimum(np.minimum(xs, W - 1 - xs), ys) / (W * .14), 0, 1)
    bur = rays * (1 - A) * .55 * edge
    out_a = np.maximum(A, bur)
    Rb = (R * A[..., None] + warm * bur[..., None] * (1 - A[..., None])) / np.maximum(out_a, 1e-3)[..., None]
    out = Image.fromarray(np.clip(np.dstack([Rb, out_a * 255]), 0, 255).astype(np.uint8), "RGBA"); return out


def bbox(keys):
    bb = [im[k].getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox() for k in keys]
    return min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb)


def recentre(box, keys):
    """The shared crop size, moved to centre this tier (closed and open together) in it."""
    x0, y0, x1, y1 = bbox(keys); s = box[2] - box[0]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (int(cx - s / 2), int(cy - s / 2), int(cx - s / 2) + s, int(cy - s / 2) + s)


V0 = union(list(im.keys()), 18)
for t in T:
    V = recentre(V0, [(t, 0), (t, 1)])
    for o in (0, 1):
        a = im[(t, o)]
        if o:
            a = spill(a, t)
        a.crop(V).resize((384, 384), Image.LANCZOS).save(os.path.join(ART, "chests", "vic-%s%s.webp" % (t, "-open" if o else "")), quality=88, method=6)
C0 = union([(t, 0) for t in T], 10)
for t in T:
    a = im[(t, 0)].crop(recentre(C0, [(t, 0)])).resize((256, 256), Image.LANCZOS)
    for n in ("chest-%s.webp" % t,):
        a.save(os.path.join(ART, "chests", n), quality=88, method=6)
    if t == "legendary":
        a.save(os.path.join(ART, "icons", "chest-legendary.webp"), quality=88, method=6)
# the weekly cache: an epic crate, a common one in front of it to the right
e = im[("epic", 0)].crop(bbox([("epic", 0)])); c = im[("common", 0)].crop(bbox([("common", 0)]))
e = e.resize((int(e.width * 1.15), int(e.height * 1.15)), Image.LANCZOS); c = c.resize((int(c.width * .82), int(c.height * .82)), Image.LANCZOS)
cv = Image.new("RGBA", (int(e.width + c.width * .55), int(e.height + c.height * .22)), (0, 0, 0, 0))
cv.alpha_composite(e, (0, 0))
sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); sh.putalpha(c.getchannel("A").point(lambda v: v * .5).filter(ImageFilter.GaussianBlur(14)))
cv.alpha_composite(sh, (cv.width - c.width - 30, cv.height - c.height - 4)); cv.alpha_composite(c, (cv.width - c.width - 10, cv.height - c.height - 20))
bb = cv.getchannel("A").getbbox(); cv = cv.crop(bb)
k = min(410 / cv.width, 344 / cv.height); cv = cv.resize((int(cv.width * k), int(cv.height * k)), Image.LANCZOS)
out = Image.new("RGBA", (430, 360), (0, 0, 0, 0)); out.alpha_composite(cv, ((430 - cv.width) // 2, 360 - cv.height - 6))
out.save(os.path.join(ART, "chests", "cache-weekly.webp"), quality=88, method=6)
print("crop", V0, C0)
