# crop the play-field close-up out of tiers-<size>.png (the three hit tiers, intact and hit) and scale it 2x
import sys
from PIL import Image
for f in sys.argv[1:]:
    im = Image.open(f); w, h = im.size
    c = im.crop((int(w * .1), int(h * .21), int(w * .92), int(h * .45)))   # v5r12: the 9-column grid, rows from y 110 of the field
    c = c.resize((c.width * 3, c.height * 3), Image.LANCZOS); c.save(f.replace('tiers-', 'tiers_crop-'))
