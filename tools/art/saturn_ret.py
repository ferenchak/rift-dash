# v5r19: the Saturn return backdrops (route-saturn-ret[-wide].webp), rebuilt. v5r16 pasted a scaled copy of the system over
# a patch of dark starfield (it read as a black disc in the nebula) and the copied ring showed through the planet's limb.
# Now: 1) the old system is removed from route-saturn[-wide].webp and the hole is filled by normalised blur of the sky around
# it (the nebula carries on through) plus the star layer from the empty sky; 2) Saturn is drawn fresh, low in the frame: a
# banded disc lit from the upper left (soft two-step light, warm rim, teal back rim), and a ring in the planet's equatorial
# plane with real depth: the far half is hidden by the planet, the near half crosses in front of it, the planet's shadow
# falls on the far ring behind it and the ring casts a thin shadow band on the disc.
# python3 tools/art/saturn_ret.py
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', 'public', 'art', 'route') + '/'


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def sysmask(W, H, cx, cy, rx, ry, ang, pr, pcx, pcy, feather):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    t = np.linspace(0, 2 * np.pi, 240); ca, sa = np.cos(ang), np.sin(ang)
    d.polygon([(cx + rx * np.cos(a) * ca - ry * np.sin(a) * sa, cy + rx * np.cos(a) * sa + ry * np.sin(a) * ca) for a in t], fill=255)
    d.ellipse((pcx - pr, pcy - pr, pcx + pr, pcy + pr), fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(feather)), np.float32) / 255


def pushpull(a, w):
    # push-pull fill: average the known pixels down a pyramid, then fill the holes back up with smooth upsampled colour
    if min(a.shape[:2]) < 4: return a
    H, W = a.shape[:2]; h2, w2 = (H + 1) // 2, (W + 1) // 2
    ap = np.zeros((h2 * 2, w2 * 2, 3), np.float32); wp = np.zeros((h2 * 2, w2 * 2), np.float32)
    ap[:H, :W] = a * w[..., None]; wp[:H, :W] = w
    sa = ap.reshape(h2, 2, w2, 2, 3).sum((1, 3)); sw = wp.reshape(h2, 2, w2, 2).sum((1, 3))
    lo = pushpull(sa / np.maximum(sw, 1e-6)[..., None], np.clip(sw, 0, 1))
    up = np.asarray(Image.fromarray(np.clip(lo * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    up = np.asarray(Image.fromarray((up * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    return a * w[..., None] + up * (1 - w[..., None])


def fill_sky(a, m):
    keep = (m < .02).astype(np.float32)
    base = np.dstack([np.asarray(Image.fromarray((a[..., c] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), np.float32) / 255 for c in range(3)])
    acc = pushpull(base, keep)
    acc = np.dstack([np.asarray(Image.fromarray((np.clip(acc[..., c], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255 for c in range(3)])
    rng = np.random.default_rng(3); acc = acc + (rng.random(acc.shape[:2])[..., None] - .5) / 255   # dither: no banding
    lum = a.mean(-1)
    hp = np.clip(a - base, 0, 1)
    H, W = lum.shape; st = np.zeros_like(a)
    for dx in (W // 2, W // 3, 2 * W // 3):
        sh = np.roll(hp, dx, 1); ok = np.roll(keep, dx, 1)[..., None]; st = np.where((st.sum(-1, keepdims=True) == 0) & (ok > 0), sh, st)
    filled = np.clip(acc + st, 0, 1)
    return a * (1 - m[..., None]) + filled * m[..., None]


def bands(lat, lon):
    # Saturn's cream and tan belts, soft-edged, with a little waviness
    y = np.sin(lat) + .012 * np.sin(lon * 6 + lat * 20)
    pal = np.array([[.97, .89, .68], [.91, .8, .57], [.98, .91, .72], [.87, .74, .52], [.95, .86, .64], [.85, .72, .5], [.93, .83, .6]])
    f = (y * 4.2 + 3.5) % len(pal); i0 = np.floor(f).astype(int) % len(pal); i1 = (i0 + 1) % len(pal); t = ss(.35, .65, f - np.floor(f))[..., None]
    c = pal[i0] * (1 - t) + pal[i1] * t
    pole = ss(.75, .98, np.abs(y))[..., None]; c = c * (1 - .35 * pole) + np.array([.62, .66, .62]) * .35 * pole
    return c


def ring_col(rr):
    # radial profile in planet radii: C ring (faint), B ring (bright), Cassini division, A ring, Encke gap
    a = np.zeros_like(rr)
    a += ss(1.24, 1.3, rr) * (1 - ss(1.5, 1.53, rr)) * .14
    a += ss(1.52, 1.56, rr) * (1 - ss(1.93, 1.95, rr)) * (.9 + .1 * np.sin(rr * 90))
    a += ss(2.0, 2.03, rr) * (1 - ss(2.24, 2.27, rr)) * .78 * (1 - .8 * ss(2.16, 2.17, rr) * (1 - ss(2.18, 2.19, rr)))
    col = np.dstack([np.full_like(rr, .95), .86 - .1 * ss(1.9, 2.3, rr), .66 - .14 * ss(1.9, 2.3, rr)])
    col = col * (.94 + .06 * np.sin(rr * 140) + .04 * np.sin(rr * 37))[..., None]
    return col, np.clip(a, 0, 1)


def render(src, dst, old, new, ss_=2):
    im = Image.open(R + src).convert('RGB'); W, H = im.size
    a = np.asarray(im, np.float32) / 255
    cx, cy, rx, ry, ang, pr, pcx, pcy = old
    m = sysmask(W, H, cx, cy, rx * 1.12, ry * 1.6, ang, pr * 1.1, pcx, pcy, W * .01)
    sky = fill_sky(a, np.clip(m * 1.15, 0, 1))
    Px, Py, Pr, tilt, sini = new
    Ws, Hs = W * ss_, H * ss_
    ys, xs = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    X = ((xs + .5) / ss_ - Px) / Pr; Y = ((ys + .5) / ss_ - Py) / Pr          # screen, in planet radii, y down
    ct, st_ = np.cos(tilt), np.sin(tilt)
    u = X * ct + Y * st_; v = -X * st_ + Y * ct                                 # rotate into the ring's frame (ring major axis along u)
    cosi = np.sqrt(1 - sini * sini)
    # planet: sphere; the pole axis is tilted toward the viewer by the ring's opening angle
    rr2 = u * u + v * v; inside = rr2 < 1; nz = np.sqrt(np.clip(1 - rr2, 0, 1))
    # body coordinates: rotate (v, nz) about u by the opening angle
    by = v * cosi - nz * sini; bz = v * sini + nz * cosi
    lat = np.arcsin(np.clip(-by, -1, 1)); lon = np.arctan2(u, bz)
    base = bands(lat, lon)
    L = np.array([-.72, -.42, .55]); L /= np.linalg.norm(L)   # v5r20: more side light, so the disc has a real terminator and night side                        # screen light: upper left, toward viewer (y down)
    Lu = L[0] * ct + L[1] * st_; Lv = -L[0] * st_ + L[1] * ct; Lz = L[2]
    ndl = u * Lu + v * Lv + nz * Lz
    lit = .07 + .43 * ss(-.14, .12, ndl) + .5 * ss(.12, .62, ndl)
    # the ring's shadow on the disc: project each surface point along the light onto the ring plane
    # ring plane in view space: normal n = (0, cosi, sini)? the plane holds the u axis and the direction (0, sini, -cosi)... use body frame
    Lby = Lv * cosi - Lz * sini; Lbx = Lu; Lbz = Lv * sini + Lz * cosi
    tpar = -by / np.where(np.abs(Lby) < 1e-4, 1e-4, Lby)
    hx = u + Lbx * tpar; hz = bz + Lbz * tpar; hr = np.sqrt(hx * hx + hz * hz)
    vs = v + .16; rrs = np.sqrt(u * u + (vs / sini) ** 2)   # v5r20: the ring's shadow on the disc: the ring's own ellipse moved up the disc (away from the upper-left light), one soft band (the ring's fine texture read as a smear)
    shad = ss(1.3, 1.45, rrs) * (1 - ss(2.1, 2.28, rrs)) * .55 * inside * (vs > 0)
    planet = base * (lit * (1 - shad))[..., None]
    fr = ss(.55, .98, 1 - nz); rim = ss(.88, .99, np.sqrt(rr2)) * inside
    planet = planet * (1 - .25 * fr[..., None]) + np.array([1, .9, .72]) * (rim * ss(-.1, .5, ndl) * .5)[..., None] + np.array([.86, .88, .9]) * (rim * ss(0, -.5, ndl) * .14)[..., None]   # v5r21: a faint pale rim on the night limb (was teal)
    pm = np.clip((1 - np.sqrt(rr2)) * Pr * ss_ / 1.5, 0, 1)
    # ring: points of the screen that lie on the ring plane: in body coords the plane is by = 0
    # screen point (u, v) with depth z on the plane: by = v*cosi - z*sini = 0 -> z = v*cosi/sini; radius in plane
    zr = v * cosi / sini; bzr = v * sini + zr * cosi; rr = np.sqrt(u * u + bzr * bzr)
    rc, ra = ring_col(rr)
    front = zr > 0                                                                  # nearer the viewer than the planet's centre plane
    # the planet's shadow on the ring: behind the planet away from the light
    d = np.array([-Lbx, -Lbz]); d /= np.linalg.norm(d) + 1e-6
    along = u * d[0] + bzr * d[1]; perp = np.abs(-u * d[1] + bzr * d[0])
    pshad = (along > 0) * ss(1.06, .9, perp) * .55
    rlit = .8 + .3 * ss(-.4, .4, -(u * Lu))                                       # a touch brighter on the lit side
    ringc = rc * (rlit * (1 - pshad))[..., None]
    aa = ra * np.clip(np.minimum(rr - 1.0, 4) * 50, 0, 1)
    sky_b = np.asarray(Image.fromarray((sky * 255).astype(np.uint8)).resize((Ws, Hs), Image.BICUBIC), np.float32) / 255
    # halo round the disc
    dist = np.sqrt(rr2); ex = np.clip(dist - 1, 0, None)
    halo = np.exp(-ex / .015) * .35 * (dist >= 1) * ss(-.2, .6, (u * Lu + v * Lv) / np.maximum(dist, 1e-3))
    out = sky_b + np.array([1, .88, .62]) * halo[..., None] * (1 - sky_b)
    back_a = aa * (~front); front_a = aa * front
    out = out * (1 - back_a[..., None]) + ringc * back_a[..., None]
    out = out * (1 - pm[..., None]) + planet * pm[..., None]
    out = out * (1 - front_a[..., None]) + ringc * front_a[..., None]
    img = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img.save(R + dst, quality=90, method=6); print(dst, W, H)


if __name__ == '__main__':
    # old system fits (v5r16 saturn_low.py); new: centre, radius, ring tilt, sin(opening)
    render('route-saturn.webp', 'route-saturn-ret.webp', (540, 1020, 560, 205, np.radians(-13), 255, 505, 985), (500, 1700, 300, np.radians(-13), .36))
    render('route-saturn-wide.webp', 'route-saturn-ret-wide.webp', (1200, 515, 560, 205, np.radians(-14), 230, 1130, 465), (1180, 760, 250, np.radians(-14), .36))
