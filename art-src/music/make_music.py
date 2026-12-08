"""Rift Breaker v3 music: calm, meditative loops for the voyage, and the 14 s launch cue under the intro.

Run with any Python that has numpy (Blender's own works):
  /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 art-src/music/make_music.py <out_dir> [track ...]
Writes <track>.wav (44.1 kHz stereo); encode with ffmpeg (see art-src/music/README.md).

Every loop is seamless: the reverb tail that rings past the end is folded back onto the start.
Sound: slow evolving pads (detuned additive saws through a moving low-pass), a quiet drone, soft
pentatonic bells, and a gentle pulsing arpeggio that gives the flight some motion without drums.
"""
import sys, os, math, wave
import numpy as np

SR = 44100
OUT = sys.argv[1]
ONLY = sys.argv[2:]
rng = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def env_adsr(n, a, r):
    """Linear attack, sustain 1, cosine release, in samples."""
    e = np.ones(n)
    a, r = min(a, n // 2), min(r, n // 2)
    e[:a] = np.linspace(0, 1, a)
    e[n - r:] = 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, r))
    return e


def pan(x, p):
    """p in -1..1, equal power."""
    a = (p + 1) * math.pi / 4
    return np.stack([x * math.cos(a), x * math.sin(a)])


def pad_note(f, dur, bright, seed):
    """Detuned additive saw with a slow moving low-pass, dur in s."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng(seed)
    cut = 2.5 + 2.0 * bright * (0.5 + 0.5 * np.sin(2 * math.pi * t / r.uniform(9, 15) + r.uniform(0, 6)))
    out = np.zeros(n)
    for d in (-0.006, -0.0015, 0.0025, 0.007):
        ph = r.uniform(0, 6.28)
        fd = f * (1 + d)
        for h in range(1, 9):
            if fd * h > 9000:
                break
            out += np.sin(2 * math.pi * fd * h * t + ph * h) / h * np.exp(-(h - 1) / cut)
    return out / 4


def bell(f, dur=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * math.pi * f * t) * np.exp(-t / 1.6) + 0.35 * np.sin(2 * math.pi * f * 2.76 * t) * np.exp(-t / 0.5) \
        + 0.12 * np.sin(2 * math.pi * f * 5.4 * t) * np.exp(-t / 0.2)
    x[:200] *= np.linspace(0, 1, 200)
    return x


def pluck(f, dur=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * math.pi * f * t) + 0.25 * np.sin(2 * math.pi * f * 3 * t) * np.exp(-t / 0.12)) * np.exp(-t / 0.28)
    x[:80] *= np.linspace(0, 1, 80)
    return x


def reverb_ir(sec, seed, damp=3500):
    r = np.random.default_rng(seed)
    n = int(sec * SR)
    t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / sec)
    # darken the tail: one-pole low-pass via cumulative filter in the frequency domain
    F = np.fft.rfft(ir)
    fr = np.fft.rfftfreq(n, 1 / SR)
    F /= np.sqrt(1 + (fr / damp) ** 2)
    ir = np.fft.irfft(F, n)
    ir[: int(0.012 * SR)] = 0           # pre-delay
    return ir / np.sqrt(np.sum(ir ** 2))


def convolve(x, ir):
    n = len(x) + len(ir) - 1
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:n]


def add(buf, x, at):
    i = int(at * SR)
    if i >= buf.shape[-1]:
        return
    j = min(buf.shape[-1], i + x.shape[-1])
    buf[..., i:j] += x[..., : j - i]


def finish(dry, wet_k, rev_sec, loop, peak=0.7):
    """Stereo reverb; for loops the tail is folded onto the start; normalise."""
    L, R = dry
    irL, irR = reverb_ir(rev_sec, 1), reverb_ir(rev_sec, 2)
    wl, wr = convolve(L, irL), convolve(R, irR)
    n = dry.shape[1]
    out = np.zeros((2, len(wl)))
    out[:, :n] += dry
    out[0] += wl * wet_k
    out[1] += wr * wet_k
    if loop:
        tail = out[:, n:]
        out = out[:, :n]
        k = 0
        while k < tail.shape[1]:
            m = min(n, tail.shape[1] - k)
            out[:, :m] += tail[:, k:k + m]
            k += m
    else:
        out = out[:, : n + int(1.5 * SR)]
        out[:, -int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))
    out -= out.mean(axis=1, keepdims=True)
    return out * (peak / np.max(np.abs(out)))


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").T.copy()
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("WROTE", name, round(x.shape[1] / SR, 1), "s")


# ---------------------------------------------------------------- the loops
# chords as MIDI notes; bells from a pentatonic over them; bpm drives the soft arpeggio
TRACKS = {
    # Earth orbit and the belt: warm D lydian, gently moving
    "voyage": dict(chords=[[50, 57, 64, 66, 69], [47, 54, 62, 64, 69], [43, 50, 57, 62, 66], [45, 52, 57, 59, 64]],
                   bells=[74, 76, 78, 81, 83, 86, 88], bpm=76, seg=12.0, bright=0.8, arp=0.10, bell_every=(1.8, 4.5),
                   drone=38, rev=4.5, wet=0.55),
    # the Ice Line: high, glassy, slower
    "ice": dict(chords=[[52, 59, 66, 71, 74], [48, 55, 62, 67, 71], [50, 57, 64, 69, 72], [47, 54, 62, 66, 71]],
                bells=[76, 78, 83, 85, 88, 90, 95], bpm=60, seg=14.0, bright=1.0, arp=0.07, bell_every=(2.5, 5.5),
                drone=40, rev=6.0, wet=0.7),
    # the Long Dark: low and sparse, a slow heartbeat
    "dark": dict(chords=[[45, 52, 60, 64], [41, 48, 57, 60], [43, 50, 58, 62], [40, 47, 55, 59]],
                 bells=[69, 72, 76, 79, 81], bpm=52, seg=16.0, bright=0.4, arp=0.05, bell_every=(4.0, 8.0),
                 drone=33, rev=7.0, wet=0.75),
    # beyond the gate: wide, golden, a little more lift
    "galaxy": dict(chords=[[49, 56, 63, 68, 72], [46, 53, 61, 65, 70], [42, 49, 58, 61, 66], [44, 51, 58, 63, 68]],
                   bells=[73, 75, 77, 80, 82, 85, 87], bpm=84, seg=12.0, bright=0.9, arp=0.12, bell_every=(1.6, 4.0),
                   drone=37, rev=5.5, wet=0.6),
}


def loop_track(name, c):
    c = dict(c, chords=c["chords"] * 2)   # the progression twice: bells and arpeggio differ, so ~1.5 min before a repeat
    seg, nch = c["seg"], len(c["chords"])
    total = seg * nch
    n = int(total * SR)
    dry = np.zeros((2, n))
    over = 3.0
    for k, ch in enumerate(c["chords"]):
        start = k * seg
        for j, note in enumerate(ch):
            x = pad_note(midi(note), seg + over, c["bright"], seed=k * 31 + j) * env_adsr(int((seg + over) * SR), int(3.5 * SR), int(4 * SR))
            x *= 0.16 if j else 0.2
            # wrap past the end, so the loop's last chord flows into the first
            st = pan(x, -0.6 + 1.2 * j / max(1, len(ch) - 1))
            i = int(start * SR)
            m = st.shape[1]
            if i + m <= n:
                dry[:, i:i + m] += st
            else:
                dry[:, i:] += st[:, : n - i]
                dry[:, : m - (n - i)] += st[:, n - i:]
    # drone: root and fifth, slow breathing
    t = np.arange(n) / SR
    breath = 0.6 + 0.4 * np.sin(2 * math.pi * t / total * 2)
    d = (np.sin(2 * math.pi * midi(c["drone"]) * t) + 0.4 * np.sin(2 * math.pi * midi(c["drone"] + 7) * t)) * 0.09 * breath
    dry += np.stack([d, d])
    # arpeggio: eighth notes from the current chord, swelling in the middle of each chord
    step = 60 / c["bpm"] / 2
    i = 0
    while i * step < total:
        at = i * step
        k = int(at // seg) % nch
        ch = c["chords"][k]
        tones = sorted(set(nt % 12 for nt in ch))
        oct_ = [nt for nt in range(62, 86) if nt % 12 in tones]
        pattern = [0, 2, 1, 3, 2, 4, 1, 3]
        note = oct_[pattern[i % 8] % len(oct_)]
        pos = (at % seg) / seg
        g = c["arp"] * (0.35 + 0.65 * math.sin(math.pi * pos)) * (1.0 if i % 2 == 0 else 0.7)
        add(dry, pan(pluck(midi(note)) * g, 0.5 * math.sin(i * 0.7)), at)
        i += 1
    # bells: sparse, random, from the pentatonic
    at = rng.uniform(0.5, 2.0)
    while at < total - 0.5:
        note = rng.choice(c["bells"])
        add(dry, pan(bell(midi(note)) * rng.uniform(0.05, 0.11), rng.uniform(-0.8, 0.8)), at)
        if rng.random() < 0.3:   # a soft echo-answer
            add(dry, pan(bell(midi(rng.choice(c["bells"]))) * 0.04, rng.uniform(-0.8, 0.8)), at + step * 3)
        at += rng.uniform(*c["bell_every"])
    # fold the dry overflow of bells past the end back to the start is handled by add() clipping; pads wrap above
    return finish(dry, c["wet"], c["rev"], loop=True)


# ---------------------------------------------------------------- the launch cue (matches the intro beats)
def launch():
    total = 14.0
    n = int(total * SR)
    dry = np.zeros((2, n))
    t = np.arange(n) / SR
    # 0-3.5: low drone and the signal ping, every 0.75 s like the red star's pulse
    drone = (np.sin(2 * math.pi * midi(38) * t) + 0.5 * np.sin(2 * math.pi * midi(45) * t)) * 0.12
    drone *= np.clip(t / 1.5, 0, 1) * np.clip((11.5 - t) / 1.0, 0.25, 1)
    dry += np.stack([drone, drone])
    for k in range(6):
        add(dry, pan(bell(midi(88), 2.5) * 0.09 * (1 - k * 0.1), 0.4), 0.3 + k * 0.75)
    # 3.5-7: engines: filtered noise rising, and a pad swell
    noise = rng.standard_normal(n)
    F = np.fft.rfft(noise)
    fr = np.fft.rfftfreq(n, 1 / SR)
    rumble = np.fft.irfft(F / (1 + (fr / 120) ** 2) ** 2, n)   # steep low-pass: a rumble, not a hiss
    rumble /= np.max(np.abs(rumble))
    eng = rumble * np.clip((t - 3.5) / 0.6, 0, 1) * np.clip((10.6 - t) / 0.3, 0, 1) * (0.25 + 0.15 * np.clip((t - 7) / 3.5, 0, 1))
    dry += np.stack([eng, eng * 0.95])
    for j, note in enumerate([50, 57, 62, 66, 69]):
        x = pad_note(midi(note), 7.4, 0.9, seed=90 + j) * env_adsr(int(7.4 * SR), int(2.5 * SR), int(0.4 * SR)) * 0.14
        add(dry, pan(x, -0.5 + 0.25 * j), 3.4)
    # 7-10.5: the fold: a rising sweep of shimmer
    sw_n = int(3.6 * SR)
    ts = np.arange(sw_n) / SR
    f0, f1 = 300, 2400
    ph = 2 * math.pi * (f0 * ts + (f1 - f0) * ts ** 3 / (3 * 3.6 ** 2))
    sweep = (np.sin(ph) + 0.5 * np.sin(ph * 1.5)) * (ts / 3.6) ** 2 * 0.12
    hiss = np.fft.irfft(np.fft.rfft(rng.standard_normal(sw_n)) * (np.fft.rfftfreq(sw_n, 1 / SR) > 3000), sw_n)
    hiss = hiss / np.max(np.abs(hiss)) * (ts / 3.6) ** 4 * 0.08
    add(dry, np.stack([sweep + hiss, sweep * 0.9 + hiss]), 7.0)
    # 10.5: drop-out: a wide bright chord and a low hit, then calm with bells
    hit_t = np.arange(int(3.5 * SR)) / SR
    boom = np.sin(2 * math.pi * 55 * hit_t * (1 + 0.6 * np.exp(-hit_t * 8))) * np.exp(-hit_t * 2.5) * 0.5
    add(dry, np.stack([boom, boom]), 10.5)
    for j, note in enumerate([38, 50, 57, 62, 66, 69, 74, 81]):
        x = pad_note(midi(note), 3.5, 1.0, seed=120 + j) * np.exp(-np.arange(int(3.5 * SR)) / SR / 1.6) * 0.12
        x[:400] *= np.linspace(0, 1, 400)
        add(dry, pan(x, -0.7 + 0.2 * j), 10.5)
    for k, note in enumerate([81, 86, 88, 93]):
        add(dry, pan(bell(midi(note), 3.0) * 0.08, -0.5 + 0.33 * k), 11.0 + k * 0.55)
    return finish(dry, 0.5, 4.0, loop=False, peak=0.8)


for name, c in TRACKS.items():
    if not ONLY or name in ONLY:
        write(name, loop_track(name, c))
if not ONLY or "launch" in ONLY:
    write("launch", launch())
