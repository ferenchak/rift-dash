// Instrument pictures for the cockpit and bridge consoles, drawn as SVG (no words, no numbers) and shot with Chrome.
//   node art-src/cockpit/screens.mjs <out_dir>      needs playwright-core and an installed Chrome
import { createRequire } from 'module'; import fs from 'fs';
const req = createRequire(process.env.PW_HOME || import.meta.url), { chromium } = req('playwright-core');
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const T = '#58f0dc', A = '#ffb347', R = '#ff5a6e', B = '#6ab8ff', W = '#eafffb';
let sd = 7; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
const pol = (cx, cy, r, a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)].map(v => v.toFixed(1)).join(' ');
const grid = (w, h, s, c) => { let o = ''; for (let x = s; x < w; x += s) o += `M${x} 0V${h}`; for (let y = s; y < h; y += s) o += `M0 ${y}H${w}`; return `<path d="${o}" stroke="${c}" stroke-opacity=".16" stroke-width="1.5"/>` };
const frame = (w, h, c) => `<rect x="14" y="14" width="${w - 28}" height="${h - 28}" rx="20" fill="none" stroke="${c}" stroke-opacity=".5" stroke-width="3"/>`;
const ship = (x, y, s, c, r = 0) => `<path transform="translate(${x} ${y}) rotate(${r}) scale(${s})" d="M0 -14 L9 10 L0 5 L-9 10Z" fill="${c}"/>`;
const S = {
  radar: [900, 600, () => { const cx = 450, cy = 300; let o = grid(900, 600, 50, T) + frame(900, 600, T);
    for (const r of [70, 140, 210, 270]) o += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${r === 270 ? T : 'none'}" fill-opacity=".05" stroke="${T}" stroke-opacity="${r === 270 ? .95 : .45}" stroke-width="${r === 270 ? 6 : 3}"/>`;
    o += `<path d="M${cx - 270} ${cy}h540M${cx} ${cy - 270}v540" stroke="${T}" stroke-opacity=".4" stroke-width="3"/>`;
    for (let i = 0; i < 26; i++) o += `<path d="M${cx} ${cy}L${pol(cx, cy, 268, -1.25 + i * .035)}A268 268 0 0 1 ${pol(cx, cy, 268, -1.25 + (i + 1.1) * .035)}Z" fill="${T}" fill-opacity="${(.02 + i / 26 * .55).toFixed(3)}"/>`;
    for (const [a, r, s] of [[-.75, 180, 17], [-.2, 226, 12], [1.2, 150, 14], [2.3, 205, 20], [3.6, 110, 11], [4.1, 232, 13], [.6, 90, 9]]) { const [x, y] = pol(cx, cy, r, a).split(' '); o += `<circle cx="${x}" cy="${y}" r="${s * 1.9}" fill="${A}" fill-opacity=".22"/><circle cx="${x}" cy="${y}" r="${s}" fill="${A}"/>` }
    o += ship(cx, cy, 1.7, W); for (let i = 0; i < 7; i++) { o += `<rect x="46" y="${150 + i * 46}" width="${50 + rnd() * 70}" height="18" rx="9" fill="${T}" fill-opacity="${.45 + rnd() * .5}"/>`; o += `<rect x="${854 - (30 + i * 11)}" y="${150 + i * 46}" width="${30 + i * 11}" height="18" rx="9" fill="${i > 4 ? A : T}" fill-opacity=".8"/>` } return o }],
  route: [900, 600, () => { let o = grid(900, 600, 50, B) + frame(900, 600, B); const P = []; for (let i = 0; i <= 60; i++) { const t = i / 60; P.push([90 + t * 720, 470 - Math.sin(t * 2.6) * 250 - t * 40]) }
    const d = a => 'M' + a.map(p => p.map(v => v.toFixed(1)).join(' ')).join('L'); for (let i = 0; i < 70; i++) o += `<circle cx="${rnd() * 860 + 20}" cy="${rnd() * 560 + 20}" r="${1 + rnd() * 2.5}" fill="#fff" fill-opacity=".5"/>`;
    o += `<path d="${d(P)}" fill="none" stroke="${B}" stroke-opacity=".45" stroke-width="7" stroke-dasharray="4 18" stroke-linecap="round"/><path d="${d(P.slice(0, 24))}" fill="none" stroke="${A}" stroke-width="10" stroke-linecap="round"/>`;
    const st = [[0, 30, '#4aa0ff'], [7, 12, '#c8ccd4'], [15, 18, '#ff7a4a'], [33, 34, '#f0b878'], [41, 25, '#f0d890'], [49, 21, '#4a7aff'], [60, 36, '#48e8c0']];
    for (const [i, r, c] of st) { const [x, y] = P[i]; o += `<circle cx="${x}" cy="${y}" r="${r + 9}" fill="none" stroke="${c}" stroke-opacity=".5" stroke-width="3"/><circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`; if (i === 41) o += `<ellipse cx="${x}" cy="${y}" rx="48" ry="12" fill="none" stroke="${c}" stroke-width="6" transform="rotate(-16 ${x} ${y})"/>` }
    const [x, y] = P[24]; return o + `<circle cx="${x}" cy="${y}" r="34" fill="${A}" fill-opacity=".25"/>` + ship(x, y, 2, W, 72) }],
  ark: [900, 600, () => { let o = grid(900, 600, 50, T) + frame(900, 600, T); o += `<path d="M110 280l70-60h60l20-26h60l20 26h330l90 44 30 36-30 36-90 44H230l-50-30-70-10z" fill="${T}" fill-opacity=".13" stroke="${T}" stroke-width="6" stroke-linejoin="round"/>`;
    for (let i = 0; i < 6; i++) o += `<rect x="${262 + i * 66}" y="248" width="52" height="84" rx="9" fill="${i === 4 ? A : T}" fill-opacity="${i === 4 ? .9 : .55}"/>`;
    for (let i = 0; i < 3; i++) o += `<path d="M100 ${262 + i * 24}h${-26 - (i === 1 ? 22 : 0)}" stroke="${A}" stroke-width="11" stroke-linecap="round"/>`;
    for (let i = 0; i < 24; i++) { const h = 24 + Math.abs(Math.sin(i * .9) * 62) + rnd() * 24; o += `<rect x="${80 + i * 31.4}" y="${540 - h}" width="19" height="${h}" rx="5" fill="${i > 18 ? A : T}" fill-opacity=".85"/>` }
    for (let i = 0; i < 5; i++) o += `<circle cx="${600 + i * 52}" cy="96" r="15" fill="${i < 4 ? T : 'none'}" stroke="${T}" stroke-width="5"/>`; return o + `<rect x="80" y="84" width="400" height="24" rx="12" fill="${T}" fill-opacity=".2"/><rect x="80" y="84" width="322" height="24" rx="12" fill="${T}"/>` }],
  vault: [900, 600, () => { let o = grid(900, 600, 50, B) + frame(900, 600, B); for (let r = 0; r < 5; r++) for (let c = 0; c < 8; c++) { const x = 70 + c * 78, y = 72 + r * 94, hot = r === 3 && c === 5; o += `<rect x="${x}" y="${y}" width="64" height="76" rx="11" fill="${hot ? A : B}" fill-opacity="${hot ? .85 : (.16 + rnd() * .3).toFixed(2)}" stroke="${hot ? A : B}" stroke-width="4"/><path transform="translate(${x + 32} ${y + 42}) scale(1.35)" d="M0 14V0M0 2C-12 2-13-9-13-11 -4-12 0-6 0 2C0-6 4-14 13-14 13-6 8 0 0 2" fill="none" stroke="${hot ? '#402000' : W}" stroke-width="3.4" stroke-linecap="round"/>` }
    o += `<rect x="742" y="76" width="66" height="448" rx="33" fill="${B}" fill-opacity=".14" stroke="${B}" stroke-width="5"/><rect x="756" y="334" width="38" height="176" rx="19" fill="${B}"/>`; for (let i = 0; i < 9; i++) o += `<path d="M824 ${104 + i * 48}h${i % 2 ? 18 : 34}" stroke="${W}" stroke-opacity=".7" stroke-width="5"/>`; return o }],
  wave: [1200, 300, () => { let o = grid(1200, 300, 50, T) + frame(1200, 300, T); const ln = (f, c, w, op) => { let d = ''; for (let x = 40; x <= 1160; x += 5) d += (d ? 'L' : 'M') + x + ' ' + f(x).toFixed(1); return `<path d="${d}" fill="none" stroke="${c}" stroke-opacity="${op}" stroke-width="${w}" stroke-linejoin="round"/>` };
    for (let i = 0; i < 46; i++) { const h = 16 + 90 * Math.exp(-(((i - 15) / 7) ** 2)) + 120 * Math.exp(-(((i - 33) / 4) ** 2)) + rnd() * 18; o += `<rect x="${46 + i * 24.2}" y="${262 - h}" width="14" height="${h}" rx="4" fill="${i > 29 && i < 37 ? A : T}" fill-opacity=".5"/>` }
    return o + ln(x => 120 + Math.sin(x / 26) * 34 * Math.sin(x / 210) + Math.sin(x / 9) * 7, W, 5, .95) }],
  dialA: [512, 512, () => dial(A, 2.1, .72)], dialB: [512, 512, () => dial(T, -.5, .5)],
  horizon: [512, 512, () => { let o = `<clipPath id="c"><circle cx="256" cy="256" r="214"/></clipPath><g clip-path="url(#c)"><g transform="rotate(-14 256 256)"><rect x="-80" y="-80" width="680" height="350" fill="#1c5c9c"/><rect x="-80" y="270" width="680" height="330" fill="#8a4a20"/><path d="M-80 270H600" stroke="#fff" stroke-width="7"/>`;
    for (const [y, w] of [[200, 60], [140, 100], [340, 60], [400, 100]]) o += `<path d="M${256 - w} ${y}h${2 * w}" stroke="#fff" stroke-opacity=".85" stroke-width="5"/>`; return o + `</g></g><circle cx="256" cy="256" r="216" fill="none" stroke="${T}" stroke-width="10"/><path d="M110 262h90l20 24M402 262h-90l-20 24" fill="none" stroke="${A}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/><circle cx="256" cy="262" r="10" fill="${A}"/>` }],
};
function dial(c, need, fill) { let o = `<circle cx="256" cy="256" r="216" fill="${c}" fill-opacity=".05" stroke="${c}" stroke-opacity=".5" stroke-width="5"/>`; const a0 = 2.35, a1 = 7.07;
  const arc = (r, a, b) => `M${pol(256, 256, r, a)}A${r} ${r} 0 ${b - a > Math.PI ? 1 : 0} 1 ${pol(256, 256, r, b)}`;
  o += `<path d="${arc(176, a0, a1)}" fill="none" stroke="${c}" stroke-opacity=".2" stroke-width="26"/><path d="${arc(176, a0, a0 + (a1 - a0) * fill)}" fill="none" stroke="${c}" stroke-width="26"/><path d="${arc(176, a1 - .7, a1)}" fill="none" stroke="${R}" stroke-width="26"/>`;
  for (let i = 0; i <= 20; i++) { const a = a0 + (a1 - a0) * i / 20; o += `<path d="M${pol(256, 256, 146, a)}L${pol(256, 256, i % 5 ? 132 : 116, a)}" stroke="${W}" stroke-opacity=".9" stroke-width="${i % 5 ? 4 : 8}"/>` }
  const a = a0 + (a1 - a0) * fill; return o + `<path d="M${pol(256, 256, 12, a + 1.57)}L${pol(256, 256, 138, a)}L${pol(256, 256, 12, a - 1.57)}Z" fill="${W}"/><circle cx="256" cy="256" r="24" fill="${A}"/>` }
const b = await chromium.launch({ channel: 'chrome' });
for (const [k, [w, h, f]] of Object.entries(S)) { const p = await b.newPage({ viewport: { width: w, height: h } }); const bg = w === 512 ? '#04080c' : 'radial-gradient(ellipse at 50% 40%,#08323a,#03141c 75%)';
  await p.setContent(`<body style="margin:0;background:${bg}"><svg width="${w}" height="${h}" style="filter:drop-shadow(0 0 5px rgba(120,255,240,.55))">${f()}</svg>`); await p.screenshot({ path: `${out}/${k}.png` }); await p.close() }
await b.close();
