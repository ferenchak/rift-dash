# v5r29: the idle glow is recoloured from the old orange to the soft blue of the in-game flames (cine3d/field3d).
# v5r28: the home and unlock skiff pictures from the current skiff.glb, framed like the shipped ones:
#   node tools/art/skiff_hero.cjs $(npm root -g) .62 0 3.72   (OUT=/tmp/r28h/), then
#   python3 tools/art/skiff_hero_fit.py /tmp/r28h/skiff-hero.png
# The render is shifted down 57 px (the shipped frame's placement); the lit picture is the same ship with the idling engine glows
# (art-src/ships/skiff-glow.png, cut once from the v5r16 lit picture: its pixels outside the ship) laid under it.
import sys, os, numpy as np
from PIL import Image
R = 'public/art/ships/'; G = 'art-src/ships/skiff-glow.png'
if not os.path.exists(G):   # cut the glow layer from the shipped pictures (only once, before they are replaced)
    h = np.asarray(Image.open(R + 'skiff-hero.webp').convert('RGBA')); l = np.asarray(Image.open(R + 'skiff-hero-lit.webp').convert('RGBA')).copy()
    l[h[..., 3] > 8] = 0; Image.fromarray(l).save(G, optimize=True)
a = np.asarray(Image.open(sys.argv[1]).convert('RGBA')); a = np.roll(a, 57, 0); a[:57] = 0
hero = Image.fromarray(a); hero.save(R + 'skiff-hero.webp', quality=90, method=6)
g = np.asarray(Image.open(G).convert('RGBA')).astype(np.float32)
v = g[..., :3].max(-1, keepdims=True) / 255.   # brightness of the old flame -> white-cyan core, blue tail
blue = np.array([64, 150, 255], np.float32); core = np.array([225, 250, 255], np.float32)
g[..., :3] = blue * (1 - v**2) + core * v**2
g[..., 3] *= .85
lit = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); lit.alpha_composite(hero); lit.save(R + 'skiff-hero-lit.webp', quality=90, method=6)
print('ok', os.path.getsize(R + 'skiff-hero.webp'), os.path.getsize(R + 'skiff-hero-lit.webp'))
