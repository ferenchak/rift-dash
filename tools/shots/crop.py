# crop the play-field close-up out of tiers-<size>.png (the three hit tiers, intact and hit) and scale it 2x
import sys
from PIL import Image
for f in sys.argv[1:]:
    im = Image.open(f); w, h = im.size
    c = im.crop((int(w * .14), int(h * .225), int(w * .9), int(h * .345)))
    c = c.resize((c.width * 3, c.height * 3), Image.LANCZOS); c.save(f.replace('tiers-', 'tiers_crop-'))
