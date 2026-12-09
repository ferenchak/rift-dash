// Rift Breaker v5 economy check: a free player on days 1, 7 and 30, plus a light spender for comparison.
// Live-ops numbers (tasks, tracks, supply drop, directions, shop, survival) are read from public/liveops.js (its ECON block);
// play income per level and chest contents mirror index.html (win(), chestRoll()). Run: node tools/econ_sim.mjs
import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../public/liveops.js', import.meta.url), 'utf8');
const ECON = new Function('return ' + src.slice(src.indexOf('const ECON = {') + 13, src.indexOf('\n  };', src.indexOf('const ECON = {')) + 4))();

// player profiles: levels a day (energy allows ~30), share of daily tasks done, supply drops claimed, crew missions, survival runs
const P = {
  casual: { lv: 5, tasks: 2, drops: 1, crew: 0.5, surv: 1, days: .7 },
  regular: { lv: 12, tasks: 4, drops: 2, crew: 2, surv: 2, days: .95 },
  spender: { lv: 14, tasks: 4, drops: 2, crew: 2, surv: 3, days: 1, weekly: 1, starter: 1 } };
const CHEST = { common: { cr: 110, bp: .3, parts: 3 }, rare: { cr: 250, bp: 2.5, parts: 7.5 }, epic: { cr: 500, bp: 5, parts: 17.5 } };
const rnd = (() => { let s = 42; return () => (s = (s * 16807) % 2147483647) / 2147483647 })();

function sim(name, days) {
  const p = P[name], st = { cr: 0, q: 0, bp: 0, parts: 0, dir: { hull: 0, thr: 0, core: 0, pups: 0, salv: 0 }, chests: 0, rocks: 0, story: 0, wk: 0, mo: 0, wkGot: [], moGot: [], earnCr: 0, earnQ: 0, spentQ: 0 };
  const open = (k, n = 1) => { for (let i = 0; i < n; i++) { const c = CHEST[k]; st.cr += c.cr; st.earnCr += c.cr; st.bp += c.bp; st.parts += c.parts; st.chests++ } };
  const pay = g => { if (g.cr) { st.cr += g.cr; st.earnCr += g.cr } if (g.q) { st.q += g.q; st.earnQ += g.q } if (g.bp) st.bp += g.bp; if (g.parts) st.parts += g.parts; if (g.en) st.en = (st.en || 0) + g.en; if (g.chest) { const C = typeof g.chest === 'string' ? { [g.chest]: 1 } : g.chest; for (const [k, v] of Object.entries(C)) open(k, v) } };
  if (p.starter) { pay({ q: 200, chest: { epic: 1 }, cr: 2000 }) }
  st.parts += ECON.starterParts * 5;
  for (let d = 1; d <= days; d++) {
    if (d % 7 === 1) { st.wk = 0; st.wkGot = []; if (p.weekly) pay({ q: 300, chest: { epic: 3 }, parts: 30 }) }
    if (d % 30 === 1) { st.mo = 0; st.moGot = [] }
    if (rnd() > p.days) continue;                               // a day off
    // play: stargold per level falls a little as first clears run out (first clear 40 + 2 per level, streaks, neutron catches)
    for (let i = 0; i < p.lv; i++) { const first = st.story < 50 && rnd() < .8; const g = first ? 70 + 2 * st.story : 55; if (first) st.story++; const sal = 1 + (Math.min(st.dir.salv, 30) + 2 * Math.max(0, st.dir.salv - 30)) / 100;
      st.cr += Math.round(g * sal); st.earnCr += Math.round(g * sal); st.rocks += 45; if (first && st.story % 10 === 0) { st.q += ECON.bossQ; st.earnQ += ECON.bossQ; open('epic') } if (first && st.story % 4 === 0) open('common') }
    while (st.rocks >= ECON.rocksPerQ) { st.rocks -= ECON.rocksPerQ; st.q++; st.earnQ++ }
    // survival: stargold per second for the first runs, ~80 s a run
    for (let i = 0; i < p.surv; i++) { const g = Math.round(80 * (i < ECON.surv.payRuns ? ECON.surv.perSec[0] : ECON.surv.perSec[1])) + 40; st.cr += g; st.earnCr += g }
    // tasks and tracks
    const pts = p.tasks * ECON.daily.pts + Math.floor(p.crew) * ECON.daily.crewPts * (d > 2 ? 1 : 0);
    for (const [need, g] of ECON.daily.nodes) if (pts >= need) pay(g);
    st.wk += pts; st.mo += pts;
    ECON.weekly.nodes.forEach(([need, g], i) => { if (st.wk >= need && !st.wkGot.includes(i)) { st.wkGot.push(i); pay(g) } });
    ECON.monthly.nodes.forEach(([need, g], i) => { if (st.mo >= need && !st.moGot.includes(i)) { st.moGot.push(i); pay(g) } });
    for (let i = 0; i < p.drops; i++) open('common');
    // a third of stargold goes to refits, modules and ships elsewhere; the rest into directions, cheapest first
    let budget = st.cr * .66;
    for (;;) {
      const ks = Object.keys(st.dir).filter(k => st.dir[k] < ECON.dirMax).sort((a, b) => st.dir[a] - st.dir[b]); if (!ks.length) break;
      const k = ks[0], c = ECON.dirCost(st.dir[k] + 1); if (c.cr > budget || c.parts > st.parts) break;
      budget -= c.cr; st.cr -= c.cr; st.parts -= c.parts; st.dir[k]++;
    }
    // shards: the spender buys an epic chest whenever possible; free players buy an energy refill on busy days only
    if (name === 'spender') while (st.q >= ECON.shop.chest.epic.q) { st.q -= ECON.shop.chest.epic.q; st.spentQ += ECON.shop.chest.epic.q; open('epic') }
    if (d === days) return st;
  }
  return st;
}
const rows = [];
for (const name of Object.keys(P)) for (const d of [1, 7, 30]) {
  const s = sim(name, d), lv = Object.values(s.dir), avg = lv.reduce((a, b) => a + b, 0) / 5;
  rows.push({ player: name, day: d, stargoldEarned: s.earnCr, shardsEarned: s.earnQ, shardsHeld: s.q, chestsOpened: s.chests, chestsPerDay: +(s.chests / d).toFixed(1), dirAvg: +avg.toFixed(1), dirMin: Math.min(...lv), dirMax: Math.max(...lv), partsLeft: s.parts, stargoldLeft: Math.round(s.cr) });
}
console.table(rows);
const reg30 = rows.find(r => r.player === 'regular' && r.day === 30), cas30 = rows.find(r => r.player === 'casual' && r.day === 30), sp30 = rows.find(r => r.player === 'spender' && r.day === 30);
const ultraAll = 5 * [31, 32, 33, 34, 35].reduce((a, L) => a + ECON.ultraCost(L).q, 0);
console.log('\nChecks');
console.log('- free regular opens a chest most sessions:', reg30.chestsPerDay >= 2 ? 'yes' : 'NO', '(' + reg30.chestsPerDay + ' a day)');
console.log('- free regular directions at day 30: average level', reg30.dirAvg, 'of', ECON.dirMax, reg30.dirAvg >= 12 ? '(good progress)' : '(TOO SLOW)');
console.log('- free casual directions at day 30: average level', cas30.dirAvg, cas30.dirAvg >= 6 ? '(steady)' : '(TOO SLOW)');
console.log('- free regular shards a day:', (reg30.shardsEarned / 30).toFixed(1), '-> a rare chest every', (ECON.shop.chest.rare.q / (reg30.shardsEarned / 30)).toFixed(1), 'days, all ultra levels (' + ultraAll + ') in', Math.round(ultraAll / (reg30.shardsEarned / 30)), 'days');
console.log('- light spender ($1.99 starter + $4.99 a week) vs free regular at day 30: directions', sp30.dirAvg, 'vs', reg30.dirAvg, '(' + Math.round((sp30.dirAvg / reg30.dirAvg - 1) * 100) + '% ahead)');
