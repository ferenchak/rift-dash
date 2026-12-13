# v5r29: one clean swirl-nebula sky (art-src/gemini/bg/sky-plate.webp, 1026x1822) from the v29 Gemini paintings, which share
# the same painted sky under different bodies (Saturn, Jupiter, Neptune, Ceres). Per pixel: the median of the paintings that
# show sky there (outside each body's fitted circle and ring), so a moon or an asteroid in one painting drops out; the few
# pixels no painting shows as sky are filled by a normalised blur of the rest. route_bg.py lays this sky behind the older
# paintings (Earth, the colony) so every stop has the one sky.
# usage: python3 tools/art/gemini/sky_plate.py
import numpy as np
from PIL import Image
from scipy import ndimage as nd
SRC = 'art-src/gemini/bg/'
BODY = {'jupiter': (531, 1518, 605), 'neptune': (530, 1519, 606), 'belt': (535, 1499, 587), 'saturn': (511, 1210, 356)}
def main():
    A = {k: np.asarray(Image.open(SRC + k + '.webp').convert('RGB')).astype(np.float32) for k in BODY}
    H, W, _ = A['jupiter'].shape; ys, xs = np.mgrid[0:H, 0:W]
    V = {}
    for k, (cx, cy, r) in BODY.items():
        V[k] = np.hypot(xs - cx, ys - cy) > r + 26
    # the moons (Jupiter's two, Neptune's one) and Saturn's ring (its cream and its dark gaps, found by colour, widened)
    for k, mo in (('jupiter', ((230, 462, 58), (320, 380, 36))), ('neptune', ((230, 464, 58),))):
        for mx, my, mr in mo: V[k] &= np.hypot(xs - mx, ys - my) > mr
    R, G, B = A['saturn'][..., 0], A['saturn'][..., 1], A['saturn'][..., 2]
    ring = (R > 120) & (G > 105) & (R - B < 110) & (np.hypot(xs - BODY['saturn'][0], ys - BODY['saturn'][1]) < 800)
    ring = nd.binary_opening(ring, iterations=2); ring = nd.binary_dilation(ring, iterations=22)
    lab, nl = nd.label(ring); sz = nd.sum(ring, lab, range(1, nl + 1)); ring = np.isin(lab, 1 + np.where(sz > 20000)[0])
    V['saturn'] &= ~ring
    # anything that differs from Saturn's sky where Saturn shows sky (an asteroid, another sun) is not this painting's sky
    for k in ('jupiter', 'neptune', 'belt'):
        V[k] &= ~(V['saturn'] & (np.abs(A[k] - A['saturn']).mean(2) > 30))
    ks = list(BODY); S = np.stack([A[k] for k in ks]); M = np.stack([V[k] for k in ks])
    n = M.sum(0)
    Sn = np.where(M[..., None], S, np.nan)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); med = np.nanmedian(Sn, 0)   # 3-4 votes: an outlier (moon, asteroid) drops out
    out = np.nan_to_num(med)
    ok = n > 0
    # holes: a normalised blur of the plate round them, widening until every hole is filled
    for sg in (20, 60, 180, 500):
        w = nd.gaussian_filter(ok.astype(np.float32), sg); f = np.stack([nd.gaussian_filter(out[..., c] * ok, sg) for c in range(3)], -1) / (w[..., None] + 1e-6)
        new = (~ok) & (w > .02); out[new] = f[new]; ok = ok | new
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(SRC + 'sky-plate.webp', quality=92, method=6)
    print('holes', int((~ok).sum()), 'single-vote px', int((n == 1).sum()))
if __name__ == '__main__': main()
