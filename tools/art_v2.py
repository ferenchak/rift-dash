#!/usr/bin/env python3
"""Convert the 3D renders on origin/art-v2-cast (public/art/v2/*.png) into game WebPs.

Rerunnable: fetches the branch, reads each PNG with `git show`, crops to the alpha
bounding box, resizes and writes WebP into public/art/. The PNGs never touch main.

  python3 tools/art_v2.py            # fetch + convert everything
  python3 tools/art_v2.py --no-fetch # use the branch as already fetched
"""
import io, os, subprocess, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = 'origin/art-v2-cast'
SRC = 'public/art/v2/'
OUT = os.path.join(ROOT, 'public', 'art')

# (source name, output path relative to public/art, mode, size)
#   box:    longest side = size, keeps aspect
#   square: padded to a centred square, then size x size
#   width:  width = size, keeps aspect
JOBS = [(f'boss-{b}', f'b/{b}.webp', 'box', 384) for b in ('heart', 'warden', 'overclock', 'ledger', 'hush')]
JOBS += [(f'coin-{c}', f'coin/{c}.webp', 'square', 96) for c in ('bit', 'eth', 'sol', 'pup', 'usd', 'cat', 'rug')]
JOBS += [('core', 'core.webp', 'square', 96), ('skiff', 'skiff.webp', 'width', 512)]

# The skiff is rendered in 3/4 view, so its hull runs downhill to the right. A vertical
# shear levels the deck, so the game can 3-slice it into a paddle (engines | deck | nose).
SHEAR = {'skiff': 0.17}


def git(*a):
    return subprocess.run(['git', '-C', ROOT, *a], check=True, capture_output=True).stdout


def load(name):
    im = Image.open(io.BytesIO(git('show', f'{REF}:{SRC}{name}.png'))).convert('RGBA')
    # ignore near-invisible fringe pixels when finding the bounding box
    box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if not box:
        raise SystemExit(f'{name}: empty alpha')
    im = im.crop(box)
    k = SHEAR.get(name)
    if k:
        off = int(k * im.width) + 2
        im = im.transform((im.width, im.height + off), Image.AFFINE, (1, 0, 0, k, 1, -off), resample=Image.BICUBIC)
        im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
    if name == 'skiff':
        # the render is lopsided (engines left, nose right): mirror the engine half so the paddle reads as one symmetric craft
        half = im.crop((0, 0, im.width // 2, im.height))
        sym = Image.new('RGBA', (half.width * 2, im.height), (0, 0, 0, 0))
        sym.paste(half, (0, 0)); sym.paste(half.transpose(Image.FLIP_LEFT_RIGHT), (half.width, 0))
        im = sym
    return im


def fit(im, mode, size):
    w, h = im.size
    if mode == 'square':
        s = max(w, h)
        sq = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        sq.paste(im, ((s - w) // 2, (s - h) // 2))
        return sq.resize((size, size), Image.LANCZOS)
    k = size / max(w, h) if mode == 'box' else size / w
    return im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)


def main():
    if '--no-fetch' not in sys.argv:
        git('fetch', 'origin', 'art-v2-cast:refs/remotes/origin/art-v2-cast')
    for name, rel, mode, size in JOBS:
        im = fit(load(name), mode, size)
        dst = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.save(dst, 'WEBP', quality=88, method=6, exact=False)
        print(f'{rel:22s} {im.size[0]}x{im.size[1]}  {os.path.getsize(dst) // 1024 + 1} KB')


if __name__ == '__main__':
    main()
