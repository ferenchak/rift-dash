# v5r12: the seed vault is cold and dormant: repaint the cargo-hold backdrop (art/story/hold[-wide].webp) so the tray
# windows hold sealed, frosted trays instead of sprouting seedlings. Same composition and cold blue light: the green
# shoots are filled from the tray colour around them (normalised blur), then each lit tray window becomes frosted glass
# (pale ice over the old blue, fine crystal noise, a brighter rime along its lower edge, a thin lid seam). The amber
# tray (Tray 212) keeps its warm light, frosted lighter.
# SRC=<dir with the v5r11 hold*.webp> python3 tools/art/hold_frost.py [out_dir]
import os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(__file__)
DST = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'public', 'art', 'story')
SRC = os.environ.get('SRC', DST)

def blur(a, r):
    out = np.empty_like(a)
    for c in range(a.shape[2]):
        out[..., c] = np.asarray(Image.fromarray(np.clip(a[..., c], 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)
    return out

def fbm(h, w, cell, seed, octaves=3):
    o = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for k in range(octaves):
        cx, cy = max(2, int(w / cell * 2 ** k)), max(2, int(h / cell * 2 ** k))
        r = np.random.default_rng(seed + k).random((cy, cx)).astype(np.float32)
        o += amp * (np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 - .5)
        tot += amp; amp *= .5
    return o / tot

DOOR = {'hold.webp': (540, 950, 140), 'hold-wide.webp': (936, 474, 120)}   # the vault door stays as it is

def frost(name):
    """Soft repaint: no hard pane masks. Shoots are painted out from their surroundings, then every
    pixel is frosted by how blue it is, so frames and the vault door (grey) stay as they were."""
    im = Image.open(os.path.join(SRC, name)).convert('RGB'); W, H = im.size
    a = np.asarray(im, np.float32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    sc = max(W, H) / 2340
    yy, xx = np.mgrid[0:H, 0:W]; dx, dy, dr = DOOR[name]; door = (xx - dx) ** 2 + (yy - dy) ** 2 < dr * dr
    soft = lambda m, r: np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    def grow(m, k): return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k)), np.uint8) > 127
    # 1. shoots out: green (and the amber tray's shoots) replaced by the blurred pane around them
    green = (G > R + 30) & (G > B + 8) & (G > 70)
    amber = (R > 170) & (G > 120) & (B < 120) & (R > B + 80)
    gm = grow(green, 5)
    keep = (~gm).astype(np.float32)[..., None]
    for r in (4, 10, 24):
        fill = blur(a * keep, r) / np.maximum(blur(np.repeat(keep, 3, 2) * 255, r) / 255, 1e-3)
        a = np.where(gm[..., None] & (keep == 0), fill, a); keep = np.maximum(keep, (blur(np.repeat(keep, 3, 2) * 255, r)[..., :1] / 255 > .35).astype(np.float32))
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    # 2. how much of a pixel is lit pane: blue over the other channels, softened
    bl = np.clip((B - np.maximum(R, G) - 22) / 55, 0, 1) * (~door)
    bl = soft(bl, 1.5 * sc)
    am = soft(grow(amber, 7) & ~door, 2 * sc)
    lum = blur(a, 6 * sc).mean(2, keepdims=True) / 255
    n1 = fbm(H, W, 70 * sc, 3, 4); n2 = fbm(H, W, 10 * sc, 9, 2)
    t = np.clip(.8 + .1 * n1 + .06 * n2, 0, 1)[..., None]
    ice = np.array([206, 228, 246], np.float32) * t + np.array([120, 160, 200], np.float32) * (1 - t)
    fro = ice * np.clip(.35 + .9 * lum, 0, 1.15)
    # rime: brighter where the pane meets the frame below it
    down = np.zeros_like(bl); down[:-int(6 * sc)] = bl[int(6 * sc):]
    rim = np.clip((bl - down) * 2.2, 0, 1); rim = soft(rim, 3 * sc)[..., None]
    fro = fro * (1 - rim * .5) + np.array([246, 251, 255], np.float32) * rim * .5
    w = (bl * .9)[..., None]
    out = a * (1 - w) + fro * w
    # 3. the amber tray (Tray 212) keeps its warm light under a light frost
    t2 = np.clip(.4 + .15 * n1, 0, 1)[..., None]
    warm = (np.array([255, 206, 128], np.float32) * (1 - t2) + np.array([255, 236, 206], np.float32) * t2) * np.clip(.7 + .4 * lum, 0, 1.1)
    out = out * (1 - am[..., None] * .85) + warm * am[..., None] * .85
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(DST, name), quality=90, method=6)
    print(name, W, H, 'pane px', int((bl > .5).sum()), 'shoots', int(gm.sum()))

if __name__ == '__main__':
    for n in ['hold.webp', 'hold-wide.webp']:
        frost(n)
