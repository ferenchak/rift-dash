// Rift Breaker: the cockpit's instruments come alive (home screen). Each screen of the rendered console gets a small canvas,
// warped onto the screen's exact place in the picture (art/cockpit/cockpit-<phone|wide>.json, written by build_cockpit.py map),
// and draws a live instrument on it. Every stop on the route looks and moves differently. No text anywhere.
//   radar   a sweep over the stop's rocks, the planet on the rim; the belts are crowded, the dead star bends the rings
//   wave    the stop's own signal: radio chatter at Earth, storms at Jupiter, a chirp at the dead star, a beacon at Landfall
//   route   the whole voyage, spaced by real distance (log scale): pulses of light run the next leg, longer legs take longer
//   ark     the ship from above: cargo pods, engines, hull and shield bars
//   vault   the crew cam: the stop's hero, looking about, on a flickering monitor with a heartbeat (the Doom face)
//   dials, horizon, and the strip of key lights under the console: a scanner chase in the stop's colour
// Load it after the game script: <script src="cockpitfx.js" defer></script>. It reads the game's STOPS, SKYW, stopNow, WORLDS,
// HOMEV and RM when they exist and stays still for reduced motion.
(() => {
  const PAL = {
    earth: ['#3fe0c8', '#5ab4ff', '#2a7cff'], moon: ['#cfd8e8', '#8fa4c8', '#5a6a88'], mars: ['#ff8a5a', '#ffc08a', '#c8442a'],
    belt: ['#f0a868', '#ffd8a0', '#a8643a'], jupiter: ['#ffb070', '#ffe0b0', '#c8743a'], saturn: ['#ffd890', '#fff0c8', '#b8945a'],
    neptune: ['#5aa8ff', '#9fd0ff', '#2a5ad8'], kuiper: ['#b8a8ff', '#e0d8ff', '#6a5ac8'], blackhole: ['#ff9a3a', '#c8a0ff', '#6a2aa8'],
    colony: ['#7cffb0', '#d8ffe8', '#2ab874']
  };
  const ORDER = ['earth', 'moon', 'mars', 'belt', 'jupiter', 'saturn', 'neptune', 'kuiper', 'blackhole', 'colony'];
  const AU = { earth: .001, moon: .0027, mars: 1, belt: 2.7, jupiter: 5.2, saturn: 9.5, neptune: 30, kuiper: 42, blackhole: 8000, colony: 268000 };
  const SIZE = { jupiter: 1.6, saturn: 1.5, neptune: 1.25, earth: 1.1, colony: 1.2, blackhole: 1.4, moon: .7, mars: .85, belt: .6, kuiper: .6 };
  const g = n => { try { return eval(n) } catch (e) { return undefined } };   // the game's own top-level consts (classic script)
  const rand = s => () => (s = (s * 16807) % 2147483647) / 2147483647;

  function stop() {
    const F = window.CKFX && CKFX.force; if (F) return { k: F, i: ORDER.indexOf(F), hero: CKFX.hero || 'spark' };   // for tests: CKFX.force = 'saturn'
    let i = -1;
    const S = g('STOPS'), sn = g('stopNow'), w = g('SKYW');
    if (S && sn && w !== undefined) i = sn(w);
    if (i < 0 && S) i = S.length - 1;
    const k = S && S[i] ? S[i].k : 'earth', W = g('WORLDS');
    const hero = W && w !== undefined && W[w] && W[w].hero || 'spark';
    return { k: PAL[k] ? k : 'earth', i: Math.max(0, ORDER.indexOf(k)), hero };
  }

  // ---- warping: a canvas of css size w x h onto the quad tl, tr, br, bl (page px)
  function warp(el, w, h, q) {
    const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q;
    let a, b, c, d, e = x0, f = y0, G = 0, H = 0;
    const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3;
    if (Math.abs(dx3) < 1e-9 && Math.abs(dy3) < 1e-9) { a = x1 - x0; c = x3 - x0; b = y1 - y0; d = y3 - y0 }
    else {
      const det = dx1 * dy2 - dx2 * dy1; G = (dx3 * dy2 - dx2 * dy3) / det; H = (dx1 * dy3 - dx3 * dy1) / det;
      a = x1 - x0 + G * x1; c = x3 - x0 + H * x3; b = y1 - y0 + G * y1; d = y3 - y0 + H * y3
    }
    el.style.transform = `matrix3d(${a / w},${b / w},0,${G / w},${c / h},${d / h},0,${H / h},0,0,1,0,${e},${f},0,1)`
  }

  // ---- the instruments: draw(c, w, h, t, s) with the canvas already scaled to css px
  const scr = (c, w, h, col) => {                                 // the glass: dark, a faint grid, a vignette
    c.fillStyle = '#04080c'; c.fillRect(0, 0, w, h);
    c.strokeStyle = col + '14'; c.lineWidth = 1; c.beginPath();
    for (let x = 0; x < w; x += 8) { c.moveTo(x + .5, 0); c.lineTo(x + .5, h) }
    for (let y = 0; y < h; y += 8) { c.moveTo(0, y + .5); c.lineTo(w, y + .5) }
    c.stroke()
  };
  const finish = (c, w, h, t) => {                                // scanlines, a rolling bar, the vignette
    c.fillStyle = 'rgba(0,0,0,.18)'; for (let y = 0; y < h; y += 3) c.fillRect(0, y, w, 1);
    const ry = ((t * .25) % 1.3 - .15) * h, gr = c.createLinearGradient(0, ry - 14, 0, ry + 14);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(.5, 'rgba(255,255,255,.05)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = gr; c.fillRect(0, ry - 14, w, 28);
    const v = c.createRadialGradient(w / 2, h / 2, Math.min(w, h) * .3, w / 2, h / 2, Math.max(w, h) * .72);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.6)'); c.fillStyle = v; c.fillRect(0, 0, w, h)
  };
  const glow = (c, col, b) => { c.shadowColor = col; c.shadowBlur = b };

  const ROCKS = {};
  function rocks(s) {                                             // the stop's blips: belts crowded, the dark sparse
    if (ROCKS[s.k]) return ROCKS[s.k];
    const r = rand(17 + s.i * 31), n = { belt: 22, kuiper: 16, saturn: 14, jupiter: 10, blackhole: 12, colony: 6, moon: 5 }[s.k] || 9, out = [];
    for (let i = 0; i < n; i++) out.push({ a: r() * 6.283, d: .15 + .8 * Math.sqrt(r()), s: .6 + r() * .9, v: (r() - .5) * .06, big: r() < .15 });
    return ROCKS[s.k] = out
  }

  function radar(c, w, h, t, s) {
    const [A, B, C] = PAL[s.k]; scr(c, w, h, A);
    const cx = w / 2, cy = h * .54, R = Math.min(w * .46, h * .46), hole = s.k === 'blackhole';
    c.save(); c.translate(cx, cy);
    // the planet, a lit arc low on the rim (the stop you are at)
    if (!hole) {
      const pr = R * (.55 + .25 * (SIZE[s.k] || 1)), py = R * 1.05 + pr * .55, gp = c.createRadialGradient(-pr * .3, py - pr * .4, pr * .1, 0, py, pr);
      gp.addColorStop(0, B + 'cc'); gp.addColorStop(.6, C + '88'); gp.addColorStop(1, C + '00');
      c.fillStyle = gp; c.beginPath(); c.arc(0, py, pr, 0, 7); c.fill();
      if (s.k === 'saturn') { c.strokeStyle = B + '99'; c.lineWidth = 2; c.beginPath(); c.ellipse(0, py - pr * .15, pr * 1.6, pr * .28, -.08, Math.PI * 1.05, Math.PI * 1.95); c.stroke() }
    }
    // rings: steady, or pulled in towards the dead star
    const u = Math.max(1, R / 30); c.strokeStyle = A + '90'; c.lineWidth = u;
    for (let k = 1; k <= 3; k++) {
      c.beginPath();
      if (hole) { const q = ((k / 3 + t * .12) % 1); c.ellipse(0, 0, R * q * 1.05, R * q * .8, t * .3, 0, 7) }
      else c.arc(0, 0, R * k / 3, 0, 7);
      c.stroke()
    }
    c.beginPath(); c.moveTo(-R, 0); c.lineTo(R, 0); c.moveTo(0, -R); c.lineTo(0, R); c.strokeStyle = A + '55'; c.stroke();
    // the sweep
    const sp = { blackhole: .55, kuiper: .7, neptune: .8, belt: 1.5, saturn: 1.2 }[s.k] || 1, ang = t * sp * 1.6 % 6.283;
    const gs = c.createConicGradient ? c.createConicGradient(ang - 1.1, 0, 0) : null;
    if (gs) { gs.addColorStop(0, A + '00'); gs.addColorStop(.17, A + 'b0'); gs.addColorStop(.175, A + '00'); gs.addColorStop(1, A + '00'); c.fillStyle = gs; c.beginPath(); c.arc(0, 0, R, 0, 7); c.fill() }
    c.save(); glow(c, A, 8); c.strokeStyle = B; c.lineWidth = 2 * u; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.cos(ang) * R, Math.sin(ang) * R); c.stroke(); c.restore();
    // blips light up when the sweep passes, then fade; in the dead star's pull they spiral in
    for (const b of rocks(s)) {
      let a = b.a + t * b.v, d = b.d;
      if (hole) { d = ((b.d - t * .03 * b.s) % 1 + 1) % 1 * .95 + .05; a += (1 - d) * 2.5 }
      const since = ((ang - a) % 6.283 + 6.283) % 6.283, li = Math.max(0, 1 - since / 4);
      if (li <= 0) continue;
      const x = Math.cos(a) * d * R, y = Math.sin(a) * d * R;
      c.fillStyle = (b.big ? '#ffd27a' : B); c.globalAlpha = li; glow(c, b.big ? '#ffb24a' : A, 6 * li);
      c.beginPath(); c.arc(x, y, ((b.big ? 2.6 : 1.6) * b.s + .6) * u, 0, 7); c.fill(); c.shadowBlur = 0; c.globalAlpha = 1
    }
    // the ship in the middle
    c.fillStyle = '#ffffff'; c.beginPath(); c.moveTo(0, -5 * u); c.lineTo(3.5 * u, 4 * u); c.lineTo(0, 2.4 * u); c.lineTo(-3.5 * u, 4 * u); c.closePath(); c.fill();
    c.restore(); finish(c, w, h, t)
  }

  const SIG = {                                                    // the stop's signal: y in -1..1 for x in 0..1 at time t
    earth: (x, t) => .45 * Math.sin(x * 40 + t * 6) * (Math.sin(x * 5 - t * 1.3) > .2 ? 1 : .15) + .12 * Math.sin(x * 120 + t * 20),
    moon: (x, t) => .15 * Math.sin(x * 12 + t * 2) + (Math.abs(((x + t * .25) % .5) - .25) < .012 ? .7 : 0),
    mars: (x, t) => .3 * Math.sin(x * 18 + t * 3) + .35 * (Math.sin(x * 211 + t * 37) * Math.sin(x * 97 - t * 13)),
    belt: (x, t) => { const p = (x * 7 + t * 1.7) % 1; return .2 * Math.sin(x * 30 + t * 4) + (p < .06 ? (1 - p / .06) * .9 * Math.sin(p * 200) : 0) },
    jupiter: (x, t) => .7 * Math.sin(x * 6 + t * .9) * Math.cos(x * 2.3 - t * .4) + .1 * Math.sin(x * 60 + t * 9),
    saturn: (x, t) => .35 * (Math.sin(x * 20 + t * 2) + Math.sin(x * 26 + t * 2.4) + Math.sin(x * 33 + t * 2.9)) / 1.5,
    neptune: (x, t) => .55 * Math.sin(x * 9 + t * 2.2) * (.5 + .5 * Math.sin(x * 3 + t * .8)) + .2 * Math.sin(x * 70 - t * 15),
    kuiper: (x, t) => { const p = (x + t * .18) % .34; return p < .02 ? .8 * Math.sin(p * 300) : .03 * Math.sin(x * 90 + t * 8) },
    blackhole: (x, t) => { const p = (t * .25 + x * .35) % 1; return .75 * Math.pow(p, 1.5) * Math.sin(Math.pow(p, 2.6) * 120) },
    colony: (x, t) => { const p = (x * 2.2 - t * .55) % 1, q = (p + 1) % 1; return q < .05 ? Math.sin(q / .05 * 6.283) * .8 : q < .1 ? -Math.sin((q - .05) / .05 * 3.14) * .3 : .02 * Math.sin(x * 60) }
  };
  function wave(c, w, h, t, s) {
    const [A, B] = PAL[s.k]; scr(c, w, h, A);
    const f = SIG[s.k], top = h * .1, mid = h * .4, amp = h * .28, n = Math.max(40, w | 0);
    // the trace, with an afterglow of the last few frames
    for (let k = 3; k >= 0; k--) {
      c.beginPath(); c.strokeStyle = k ? A + ['', '22', '33', '44'][k] : B; c.lineWidth = (k ? 3 : 1.8) * Math.max(1, h / 50); if (!k) glow(c, A, 8);
      for (let i = 0; i <= n; i++) { const x = i / n, y = mid - f(x, t - k * .04) * amp; i ? c.lineTo(x * w, y) : c.moveTo(x * w, y) }
      c.stroke(); c.shadowBlur = 0
    }
    // the spectrum under it, its bars driven by the same signal
    const nb = Math.max(10, Math.round(w / 9)), bw = w / nb, base = h * .94;
    for (let i = 0; i < nb; i++) {
      const x = (i + .5) / nb, e = Math.abs(f(x, t)) * .7 + .3 * Math.abs(f((x * 3.7) % 1, t * 1.3)), bh = Math.max(2, e * h * .36);
      const gr = c.createLinearGradient(0, base - bh, 0, base); gr.addColorStop(0, B); gr.addColorStop(1, A + '55');
      c.fillStyle = gr; c.fillRect(i * bw + 1, base - bh, bw - 2, bh)
    }
    c.fillStyle = A + '30'; c.fillRect(0, top * .5, w, 1); finish(c, w, h, t)
  }

  function route(c, w, h, t, s) {
    const [A, B] = PAL[s.k]; scr(c, w, h, A); const u = Math.min(1.8, Math.max(1, h / 40));
    // the stops spaced by real distance from the Sun, on a log scale, along a gentle wave
    const lo = Math.log10(AU.earth), hi = Math.log10(AU.colony), m = w * .08;
    const P = ORDER.map((k, i) => { const u = (Math.log10(AU[k]) - lo) / (hi - lo), x = m + u * (w - 2 * m); return [x, h * (.55 - .22 * Math.sin(u * 7.5 + .6))] });
    const leg = (i, u) => [P[i][0] + (P[i + 1][0] - P[i][0]) * u, P[i][1] + (P[i + 1][1] - P[i][1]) * u];
    // the legs behind are solid and warm, the ones ahead dotted
    for (let i = 0; i < P.length - 1; i++) {
      c.beginPath(); c.moveTo(...P[i]); c.lineTo(...P[i + 1]);
      if (i < s.i) { c.setLineDash([]); c.strokeStyle = '#ffb24a'; c.lineWidth = 2 * u } else { c.setLineDash([2 * u, 4 * u]); c.strokeStyle = A + '99'; c.lineWidth = 1.3 * u }
      c.stroke()
    }
    c.setLineDash([]);
    // distance as time: a pulse leaves the ship every second and runs the next legs at one speed, so a long leg takes long
    if (s.i < P.length - 1) {
      let tot = 0; const L = [];
      for (let i = s.i; i < P.length - 1; i++) { const d = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); L.push([i, d]); tot += d }
      for (let k = 0; k < 4; k++) {
        let run = ((t * 38 * u + k * tot / 4) % tot);
        for (const [i, d] of L) { if (run <= d) { const [x, y] = leg(i, run / d); c.save(); glow(c, B, 8); c.fillStyle = B; c.beginPath(); c.arc(x, y, 2 * u, 0, 7); c.fill(); c.restore(); break } run -= d }
      }
    }
    // the stops: lit behind, dim ahead, the gate of the dead star a ring, Landfall green
    P.forEach(([x, y], i) => {
      const k = ORDER[i], r = (2.2 * (SIZE[k] || 1) + 1) * u, col = PAL[k][0];
      c.save(); if (i <= s.i) glow(c, col, 6);
      c.fillStyle = i <= s.i ? col : col + '55'; c.strokeStyle = col;
      if (k === 'blackhole') { c.lineWidth = 1.5; c.beginPath(); c.arc(x, y, r + 1, 0, 7); c.stroke() } else { c.beginPath(); c.arc(x, y, r, 0, 7); c.fill() }
      if (k === 'saturn') { c.lineWidth = 1; c.beginPath(); c.ellipse(x, y, r * 2, r * .6, -.3, 0, 7); c.stroke() }
      c.restore()
    });
    // where we are: a pulsing ring, and the ship nosing a little way down the next leg
    const [px, py] = P[s.i], pu = (Math.sin(t * 2) + 1) / 2;
    c.strokeStyle = '#ffffff'; c.globalAlpha = 1 - pu * .8; c.lineWidth = 1.5; c.beginPath(); c.arc(px, py, (5 + pu * 7) * u, 0, 7); c.stroke(); c.globalAlpha = 1;
    if (s.i < P.length - 1) {
      const u = .12 + .1 * Math.sin(t * .9), [sx, sy] = leg(s.i, u), an = Math.atan2(P[s.i + 1][1] - py, P[s.i + 1][0] - px);
      c.save(); c.translate(sx, sy); c.rotate(an); c.fillStyle = '#ffffff'; glow(c, '#ffb24a', 6);
      c.scale(u, u); c.beginPath(); c.moveTo(6, 0); c.lineTo(-4, -3.5); c.lineTo(-2, 0); c.lineTo(-4, 3.5); c.closePath(); c.fill(); c.restore()
    }
    finish(c, w, h, t)
  }

  function ark(c, w, h, t, s) {
    const [A, B] = PAL[s.k]; scr(c, w, h, A);
    const sx = w * .58, cy = h * .5, L = Math.min(w * .7, h * 1.9), W2 = L * .17;
    c.save(); c.translate(sx, cy);
    // engines at the back (left), flickering
    for (const e of [-1, 1]) {
      const f = .7 + .3 * Math.sin(t * 23 + e * 2) * Math.sin(t * 7.1), fl = L * .2 * f, gr = c.createLinearGradient(-L * .5, 0, -L * .5 - fl, 0);
      gr.addColorStop(0, '#ffe8b0'); gr.addColorStop(.4, '#ff9a3a'); gr.addColorStop(1, 'rgba(255,120,40,0)');
      c.fillStyle = gr; c.beginPath(); c.moveTo(-L * .5, e * W2 * .55 - 3); c.lineTo(-L * .5 - fl, e * W2 * .55); c.lineTo(-L * .5, e * W2 * .55 + 3); c.fill()
    }
    // the hull outline
    c.strokeStyle = B; c.lineWidth = 1.4; glow(c, A, 5);
    c.beginPath(); c.moveTo(L * .5, 0); c.lineTo(L * .3, -W2); c.lineTo(-L * .45, -W2); c.lineTo(-L * .5, -W2 * .6); c.lineTo(-L * .5, W2 * .6); c.lineTo(-L * .45, W2); c.lineTo(L * .3, W2); c.closePath(); c.stroke(); c.shadowBlur = 0;
    // cargo pods: two rows that light up one after another, the hold breathing
    const n = 6;
    for (let r = 0; r < 2; r++) for (let i = 0; i < n; i++) {
      const x = -L * .38 + i * L * .11, y = (r ? 1 : -1) * W2 * .45, on = ((t * 2.2 - i * .35 - r * .2) % 3 + 3) % 3 < 1.6;
      c.fillStyle = on ? (i === 3 && r ? '#ffb24a' : A) : A + '30'; c.fillRect(x, y - W2 * .3, L * .085, W2 * .6)
    }
    c.restore();
    // hull, shield, charge: chunky bars down the left, like a status bar
    const bars = [['#5cff8a', .86 + .04 * Math.sin(t * .7)], [A, .6 + .25 * Math.sin(t * 1.3 + s.i)], ['#ffb24a', (t * .07 + s.i * .1) % 1]];
    bars.forEach(([col, v], i) => {
      const x = w * .05, y = h * (.2 + i * .25), bw = w * .2, bh = h * .14;
      c.fillStyle = col + '25'; c.fillRect(x, y, bw, bh);
      const cells = 6, on = Math.round(v * cells); for (let k = 0; k < on; k++) { c.fillStyle = col; c.fillRect(x + k * bw / cells + 1, y + 1, bw / cells - 2, bh - 2) }
    });
    finish(c, w, h, t)
  }

  const FACE = {};
  function face(s) {
    if (!FACE[s.hero]) { const im = new Image(); im.decoding = 'async'; im.onload = () => im.ok = 1; im.src = 'art/' + s.hero + '.webp'; FACE[s.hero] = im }
    return FACE[s.hero]
  }
  function vault(c, w, h, t, s) {                                  // the crew cam, the Doom face of this ship
    const [A, B] = PAL[s.k]; c.fillStyle = '#04080c'; c.fillRect(0, 0, w, h);
    const im = face(s), ch = h * .78;
    if (im.ok) {
      // looks left, ahead, right, ahead: a glance every few seconds, a nod when the signal spikes
      const ph = (t * .35 + s.i * .3) % 4, look = ph < 1 ? 0 : ph < 1.6 ? -1 : ph < 2.4 ? 0 : ph < 3 ? 1 : 0, sh = Math.sin(t * 1.7) * .01;
      const size = Math.max(w * .62, ch * 1.5), x = (w - size) / 2 + look * w * .06, y = ch * .46 - size * .33 + sh * h;   // v5r22: the eyes on the monitor's middle (head top at 9 %, eyes near 33 % of the portrait)
      c.save(); c.beginPath(); c.rect(0, 0, w, ch); c.clip(); c.drawImage(im, x, y, size, size);
      c.globalCompositeOperation = 'color'; c.fillStyle = A + '70'; c.fillRect(0, 0, w, ch); c.globalCompositeOperation = 'source-over';
      if (((t * 3.1) % 7) < .12) { for (let k = 0; k < 5; k++) { const yy = Math.random() * ch; c.drawImage(c.canvas, 0, yy * 2, w * 2, 6, (Math.random() - .5) * 14, yy, w, 3) } }   // a glitch now and then
      c.restore()
    }
    c.fillStyle = (t % 1.4) < .7 ? '#ff4a5a' : '#ff4a5a33'; c.beginPath(); c.arc(w * .08, h * .09, Math.max(2, h * .035), 0, 7); c.fill();   // live
    // a heartbeat along the bottom
    c.strokeStyle = '#5cff8a'; c.lineWidth = 1.4; glow(c, '#5cff8a', 5); c.beginPath();
    const by = h * .9, n = 60;
    for (let i = 0; i <= n; i++) { const x = i / n, p = ((x * 1.4 - t * .8) % 1 + 1) % 1, y = p < .04 ? -Math.sin(p / .04 * 3.14) * h * .09 : p < .07 ? Math.sin((p - .04) / .03 * 3.14) * h * .04 : 0; i ? c.lineTo(x * w, by + y) : c.moveTo(0, by + y) }
    c.stroke(); c.shadowBlur = 0; finish(c, w, h, t)
  }

  const round = fn => (c, w, h, t, s) => {                         // dials are round: clip, draw, keep the steel bezel of the art
    c.clearRect(0, 0, w, h); c.save(); c.beginPath(); c.ellipse(w / 2, h / 2, w * .44, h * .44, 0, 0, 7); c.clip(); fn(c, w, h, t, s); c.restore()
  };
  const dial = sp => round((c, w, h, t, s) => {
    const [A, B] = PAL[s.k]; c.fillStyle = '#05090d'; c.fillRect(0, 0, w, h);
    const cx = w / 2, cy = h / 2, R = Math.min(w, h) * .4;
    for (let k = 0; k <= 10; k++) { const a = Math.PI * (.75 + k * .15); c.strokeStyle = k > 7 ? '#ff5d73' : A; c.lineWidth = k % 5 ? 1 : 2; c.beginPath(); c.moveTo(cx + Math.cos(a) * R * .78, cy + Math.sin(a) * R * .78); c.lineTo(cx + Math.cos(a) * R * .95, cy + Math.sin(a) * R * .95); c.stroke() }
    const v = .45 + .2 * Math.sin(t * sp + s.i) + .05 * Math.sin(t * sp * 7.3), a = Math.PI * (.75 + v * 1.5);
    c.strokeStyle = B; c.lineWidth = 2; glow(c, A, 5); c.beginPath(); c.moveTo(cx, cy); c.lineTo(cx + Math.cos(a) * R * .85, cy + Math.sin(a) * R * .85); c.stroke(); c.shadowBlur = 0;
    c.fillStyle = '#9aa6b8'; c.beginPath(); c.arc(cx, cy, R * .08, 0, 7); c.fill()
  });
  const horizon = round((c, w, h, t, s) => {
    const roll = Math.sin(t * .4 + s.i) * .25, pitch = Math.sin(t * .27) * h * .1;
    c.save(); c.translate(w / 2, h / 2); c.rotate(roll);
    c.fillStyle = '#2a6cc8'; c.fillRect(-w, -h * 2 + pitch, w * 2, h * 2); c.fillStyle = '#8a5a34'; c.fillRect(-w, pitch, w * 2, h * 2);
    c.strokeStyle = '#ffffff'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(-w, pitch); c.lineTo(w, pitch); c.stroke();
    for (let k = -2; k <= 2; k++) if (k) { c.beginPath(); c.moveTo(-w * .1, pitch + k * h * .09); c.lineTo(w * .1, pitch + k * h * .09); c.stroke() }
    c.restore(); c.strokeStyle = '#ffb24a'; c.lineWidth = 2.5; c.beginPath(); c.moveTo(w * .28, h / 2); c.lineTo(w * .44, h / 2); c.lineTo(w * .5, h * .56); c.lineTo(w * .56, h / 2); c.lineTo(w * .72, h / 2); c.stroke()
  });
  const DRAW = { radar, wave, route, ark, vault, dialA: dial(.9), dialB: dial(1.6), horizon };

  // the key lights along the console: a scanner sweep in the stop's colour, a spark of the key's own colour now and then
  function keys(c, w, h, t, s, K) {
    c.clearRect(0, 0, w, h); const [A] = PAL[s.k], rows = {};
    for (const k of K) (rows[k.y.toFixed(3)] = rows[k.y.toFixed(3)] || []).push(k);
    const ROWC = Object.values(rows);
    ROWC.forEach((row, ri) => {
      row.sort((a, b) => a.x - b.x); const n = row.length, pos = (Math.sin(t * 1.4 + ri * .8) * .5 + .5) * (n - 1);
      row.forEach((k, i) => {
        const d = Math.abs(i - pos), on = Math.max(0, 1 - d / 1.6) * .9, tw = (Math.sin(t * 3 + i * 12.9898 + ri * 4) > .97) ? 1 : 0;
        const col = tw ? ({ t: '#3fe0c8', a: '#ffb24a', i: '#8fc0ff', r: '#ff5d73' })[k.c] : A, a = Math.max(on, tw);
        if (a < .05) return;
        c.globalAlpha = a; c.fillStyle = col; glow(c, col, 14 * a);
        c.beginPath(); c.roundRect(k.x - k.w / 2, k.y - k.h / 2, k.w, k.h, k.h / 2); c.fill()
      })
    });
    c.globalAlpha = 1; c.shadowBlur = 0
  }

  // ---- plumbing: follow the cockpit picture, build one canvas per screen, run at 30 fps on the home screen only
  const MAPS = {}, layer = document.createElement('div');
  layer.className = 'ckfx'; layer.style.cssText = 'position:absolute;left:0;top:0;width:0;height:0;pointer-events:none';
  let cur = null, items = [], keyItem = null, last = 0, key = '';
  function map(k) { if (!MAPS[k]) { MAPS[k] = 1; fetch('art/cockpit/cockpit-' + k + '.json').then(r => r.json()).then(j => { MAPS[k] = j; key = '' }).catch(() => { }) } return typeof MAPS[k] === 'object' ? MAPS[k] : null }
  function build(img) {
    const k = /cockpit-wide/.test(img.src) ? 'wide' : 'phone', M = map(k), r = img.getBoundingClientRect(), host = img.parentNode;
    if (!M || !r.width) return;
    const sig = k + r.left + 'x' + r.top + 'x' + r.width + 'x' + r.height; if (sig === key) return; key = sig;
    if (layer.parentNode !== host) host.appendChild(layer);
    const hr = host.getBoundingClientRect(), ox = r.left - hr.left, oy = r.top - hr.top;
    layer.innerHTML = ''; items = []; keyItem = null; const dpr = Math.min(2, devicePixelRatio || 1);
    for (const S of M.screens) {
      if (!DRAW[S.pic]) continue;
      const P = S.quad.map(([x, y]) => [ox + x * r.width, oy + y * r.height]), q = [P[3], P[2], P[1], P[0]];   // json: bl, br, tr, tl
      const w = Math.max(20, Math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])), h = Math.max(14, Math.hypot(q[3][0] - q[0][0], q[3][1] - q[0][1]));
      const cv = document.createElement('canvas'); cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      cv.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px;transform-origin:0 0;opacity:.96`; warp(cv, w, h, q);
      layer.appendChild(cv); const c = cv.getContext('2d'); c.scale(dpr, dpr); items.push({ c, w, h, f: DRAW[S.pic] })
    }
    if (M.keys && M.keys.length) {
      const K = M.keys.map(([x, y, c]) => ({ x: ox + x * r.width, y: oy + y * r.height, c }));
      const xs = K.map(k => k.x).sort((a, b) => a - b); let sp = 1e9; for (let i = 1; i < xs.length; i++) if (xs[i] - xs[i - 1] > 2) sp = Math.min(sp, xs[i] - xs[i - 1]);
      const kw = Math.min(60, sp * .62), kh = kw * .5, x0 = Math.min(...K.map(k => k.x)) - kw * 2, y0 = Math.min(...K.map(k => k.y)) - kh * 6;
      const W = Math.max(...K.map(k => k.x)) - x0 + kw * 2, H = Math.max(...K.map(k => k.y)) - y0 + kh * 6;
      const cv = document.createElement('canvas'); cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.cssText = `position:absolute;left:${x0}px;top:${y0}px;width:${W}px;height:${H}px;mix-blend-mode:screen`;
      layer.appendChild(cv); const c = cv.getContext('2d'); c.scale(dpr, dpr);
      keyItem = { c, w: W, h: H, K: K.map(k => ({ x: k.x - x0, y: k.y - y0, w: kw, h: kh, c: k.c })) }
    }
  }
  function frame(now) {
    requestAnimationFrame(frame);
    const img = document.getElementById('ckImg'), home = g('HOMEV'), rm = g('RM') || matchMedia('(prefers-reduced-motion: reduce)').matches;
    const vis = img && img.classList.contains('ok') && !document.hidden && (!home || home());
    layer.style.display = vis ? '' : 'none'; if (!vis) return;
    build(img); if (now - last < 33) return; last = now;
    const s = stop(), t = rm ? 12.3 : now / 1000;
    if (rm && cur === s.k + key && items.every(i => i.done)) return; cur = s.k + key;
    for (const it of items) { it.c.save(); it.f(it.c, it.w, it.h, t, s); it.c.restore(); it.done = 1 }
    if (keyItem) keys(keyItem.c, keyItem.w, keyItem.h, t, s, keyItem.K)
  }
  addEventListener('resize', () => { key = '' });
  requestAnimationFrame(frame);
  window.CKFX = Object.assign(window.CKFX || {}, { relayout: () => { key = '' } })
})();
