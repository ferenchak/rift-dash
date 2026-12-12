# v5r7: 1-hit ice kinds (m-water-ice, g-lmc-1) as jagged ice shards instead of smooth pebbles (read as pills/cotton).
# Draws a burst of six broken ice shards with off-centre tips (no rock foot, so it never reads as the power-up crystal fan), flat two-tone facets, a 2px dark rim, 256 px WebP.
# python3 art-src/meteors/ice_shards.py public
import sys, math
from PIL import Image, ImageDraw, ImageFilter
OUT = (sys.argv[1] if len(sys.argv) > 1 else 'public') + '/art/meteors/toy/'
KINDS = {'m-water-ice': ('#cfeaf8', '#ffffff', '#5a8eb8'), 'g-lmc-1': ('#e8b4d4', '#fff0fa', '#9a4a7a')}
def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
S = 4; N = 256 * S
def spike(cx, cy, ang, ln, wd):
    # a crystal: base centre (cx,cy), pointing at ang; returns left face, right face, tip cap polygons
    dx, dy = math.sin(ang), -math.cos(ang); px, py = -dy, dx
    b0 = (cx - px * wd, cy - py * wd); b1 = (cx + px * wd, cy + py * wd)
    m0 = (cx - px * wd + dx * ln * .72, cy - py * wd + dy * ln * .72); m1 = (cx + px * wd + dx * ln * .72, cy + py * wd + dy * ln * .72)
    mc = (cx + dx * ln * .66 + px * wd * .15, cy + dy * ln * .66 + py * wd * .15); bc = (cx + px * wd * .15, cy + py * wd * .15)
    tip = (cx + dx * ln + px * wd * .7, cy + dy * ln + py * wd * .7)   # off-centre, broken tip: a shard, not a gem
    return [b0, bc, mc, m0], [bc, b1, m1, mc], [m0, mc, tip], [mc, m1, tip]
for kid, (body, hi, dark) in KINDS.items():
    B, H, D = hx(body), hx(hi), hx(dark)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); sh = Image.new('L', (N, N), 0)
    dr = ImageDraw.Draw(im); ds = ImageDraw.Draw(sh)
    cx, cy = N * .5, N * .7
    sp = [(-1.25, .50, .11), (-.62, .66, .12), (.04, .80, .13), (.6, .62, .115), (1.22, .46, .10)]
    polys = []
    for a, l, w in sp: polys.append(spike(cx + math.sin(a) * N * .03, cy - math.cos(a) * N * .03, a, l * N * .78, w * N))
    foot = [(cx - N * .3, cy - N * .02), (cx - N * .18, cy + N * .1), (cx + N * .2, cy + N * .1), (cx + N * .31, cy - N * .02), (cx + N * .1, cy - N * .07), (cx - N * .12, cy - N * .07)]
    # dark rim: every shape drawn fat in ink first
    for P in polys:
        for f in P: ds.polygon(f, fill=255)
    hub = [(cx - N * .2, cy + N * .02), (cx - N * .08, cy + N * .1), (cx + N * .12, cy + N * .09), (cx + N * .21, cy + N * .01), (cx + N * .05, cy - N * .06), (cx - N * .1, cy - N * .05)]
    ds.polygon(hub, fill=255)
    rim = sh.filter(ImageFilter.MaxFilter(2 * S * 2 + 1))
    ink = Image.new('RGBA', (N, N), (7, 11, 24, 255)); im.paste(ink, (0, 0), rim)
    dr.polygon(hub, fill=mix(B, D, .55) + (255,)); dr.polygon(hub[:3] + [(cx, cy)], fill=mix(B, D, .75) + (255,))
    order = [0, 4, 1, 3, 2]
    for i in order:
        L, R, TL, TR = polys[i]
        dr.polygon(L, fill=mix(B, H, .55) + (255,)); dr.polygon(R, fill=mix(B, D, .38) + (255,))
        dr.polygon(TL, fill=H + (255,)); dr.polygon(TR, fill=mix(B, D, .15) + (255,))
        dr.line([L[1], L[2]], fill=H + (255,), width=S * 2)   # bright ridge
        for f in (L, R): dr.line(f + [f[0]], fill=(7, 11, 24, 255), width=int(S * 1.6))
        dr.line(TL + [TL[0]], fill=(7, 11, 24, 255), width=int(S * 1.6)); dr.line(TR + [TR[0]], fill=(7, 11, 24, 255), width=int(S * 1.6))
    out = im.resize((256, 256), Image.LANCZOS)
    out.save(OUT + kid + '.webp', 'WEBP', quality=90, method=6)
    out.save(OUT + kid + '-cracked.webp', 'WEBP', quality=90, method=6)
    print(kid)
