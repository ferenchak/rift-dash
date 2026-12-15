# v5r36: the ark's flat hull texture for the toon cinematics (public/models/ark/ark-toon.webp). The Meshy hull texture
# (ark-hull, 1024 px, grey panels with lines, vents, rivets and grime; the containers' colour is in the vertex colours) is read
# out of ark-meshy.glb, its panels are found as the regions between the dark lines, and each large panel is filled with one of
# three light tones by its mean; lines, vents, rivets and slivers take the tone of the nearest panel. The result is flat colour
# blocks with no small detail, so the vertex paint reads as flat-coloured containers under the two-tone toon shading.
#   python3 tools/art/ark_toon_tex.py
import io, json, os, struct
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public', 'models', 'ark')
b = open(os.path.join(P, 'ark-meshy.glb'), 'rb').read()
L = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + L]); o = 20 + L; BIN = b[o + 8:o + 8 + struct.unpack('<I', b[o:o + 4])[0]]
im = next(i for i in J['images'] if i.get('name') == 'ark-hull'); bv = J['bufferViews'][im['bufferView']]; s = bv.get('byteOffset', 0)
a = np.asarray(Image.open(io.BytesIO(BIN[s:s + bv['byteLength']])).convert('L')).astype(np.float32) / 255
line = nd.binary_dilation((a < nd.median_filter(a, 5) - .08) | (a < .62), iterations=1)   # panel lines, vents, rivets
lab, n = nd.label(~line); ids = np.arange(1, n + 1)
area = nd.sum(np.ones_like(a), lab, index=ids); mean = nd.mean(a, lab, index=ids); big = area >= 1500
tone = np.where(mean > .93, 1.0, np.where(mean > .84, .97, .94))
lut = np.zeros(n + 1, np.float32); ok = np.zeros(n + 1, bool); lut[1:][big] = tone[big]; ok[1:][big] = True
out = lut[lab]; idx = nd.distance_transform_edt(~ok[lab], return_distances=False, return_indices=True); out = out[idx[0], idx[1]]
Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)).resize((512, 512), Image.LANCZOS).convert('RGB').save(os.path.join(P, 'ark-toon.webp'), quality=90, method=6)
print('ark-toon.webp', n, int(big.sum()))
