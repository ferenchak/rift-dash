"""Convert the cockpit renders to webp and print where the launch bay and the dash top sit (fractions of height),
for CK in index.html.  python3 art-src/cockpit/to_webp.py <render_dir> <public/art/cockpit>"""
import sys, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for lay in ('phone', 'wide'):
    im = Image.open(os.path.join(src, 'cockpit-%s.png' % lay)).convert('RGBA')
    W, H = im.size
    px = im.load()
    amb = [y for y in range(H // 2, H) for x in range(int(W * .4), int(W * .6), 7)
           if px[x, y][3] > 200 and px[x, y][0] > 150 and px[x, y][1] > 70 and px[x, y][2] < 90 and px[x, y][0] > px[x, y][2] * 2]
    dash = next(y for y in range(int(H * .4), H) if px[W // 2, y][3] > 230)
    print(lay, W, H, 'bay %.3f' % ((min(amb) + max(amb)) / 2 / H) if amb else 'bay ?', 'dash %.3f' % (dash / H))
    im.save(os.path.join(out, 'cockpit-%s.webp' % lay), 'WEBP', quality=82, method=6)
    print(os.path.getsize(os.path.join(out, 'cockpit-%s.webp' % lay)) // 1024, 'KB')
