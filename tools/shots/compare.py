# v5r13: rocks as pre-rendered sprites against the old 3D rocks (?rock3d): full 390x844 frames side by side,
# and the 40 px tier thumbnails (Mars and Saturn), each shown at 40 px and 3x nearest.
# python3 compare.py <sprite shots dir> <3d shots dir> <sprite thumbs dir> <3d thumbs dir> <out dir>
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
S, S3, T, T3, O = sys.argv[1:6]
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
except Exception: F = f = ImageFont.load_default()
for n in ['tiers', 'rally_mars', 'play']:
    a, b = S + n + '-p390.png', S3 + n + '-p390.png'
    if not (os.path.exists(a) and os.path.exists(b)): continue
    A, B = Image.open(b).convert('RGB'), Image.open(a).convert('RGB')
    o = Image.new('RGB', (A.width * 2 + 30, A.height + 60), (10, 12, 20)); d = ImageDraw.Draw(o)
    o.paste(A, (0, 60)); o.paste(B, (A.width + 30, 60))
    d.text((20, 16), '3D rocks (before)', font=F, fill=(200, 205, 220)); d.text((A.width + 50, 16), 'Sprites (Blender Cycles, now)', font=F, fill=(255, 210, 120))
    o.save(O + 'cmp_' + n + '-p390.png')
for stop in ['mars', 'saturn']:
    rows = []
    for lab, D in [('3D', T3), ('Sprites', T)]:
        fs = sorted(glob.glob(D + 'tier_' + stop + '_*.png')); rows.append((lab, fs))
    if not rows[0][1]: continue
    n = len(rows[0][1]); o = Image.new('RGB', (110 + n * 130, 20 + 2 * 190 + 30), (10, 12, 20)); d = ImageDraw.Draw(o)
    for i, nm in enumerate(os.path.basename(x)[len('tier_' + stop + '_'):-4] for x in rows[0][1]): d.text((110 + i * 130, 4), nm, font=f, fill=(170, 175, 190))
    for r, (lab, fs) in enumerate(rows):
        y = 30 + r * 190; d.text((10, y + 10), lab, font=f, fill=(255, 210, 120) if r else (200, 205, 220))
        for i, fn in enumerate(fs):
            t = Image.open(fn).convert('RGB').resize((40, 40), Image.LANCZOS)
            o.paste(t, (110 + i * 130, y)); o.paste(t.resize((120, 120), Image.NEAREST), (110 + i * 130, y + 50))
    o.save(O + 'cmp_tiers40-' + stop + '.png')
print('ok')
