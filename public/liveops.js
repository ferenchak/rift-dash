// Rift Breaker v5 live ops: the two currencies, daily tasks with daily, weekly and monthly reward tracks, the free supply drop,
// five upgrade directions, the shop (with a store-purchase bridge), survival mode and the leaderboards.
// index.html calls window.RiftLive(api) inside its closure, after the base; this file owns its data, its save fields (rb.lo, rb.q),
// its screens and its styles. Every feature here appears only once it is unlocked: no locked icons.
//
// Currencies: stargold (save key rb.bit, the old credits) is the everyday currency; Nova coins (rb.q) are the rare one,
// earned in play, from tasks, tracks and ranks, and buyable in the app. v5r3: blueprints, fuel cells and refit kits folded into stargold and energy; what stays is energy, stargold, Nova and upgrade parts.
// Store purchases: the web build charges nothing. A native wrapper can set window.RB_IAP = { buy(productId) -> Promise<{ok, id?}>,
// price?(productId) -> '€1.99', restore?() -> Promise<[productId]> } and every real-money button goes through it.
window.RiftLive = function (X) {
  'use strict';
  const rb = X.rb, $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Math.round(n).toLocaleString('en');

  // ================= ECON: every live-ops number in one place (tools/econ_sim.mjs reads the same values) =================
  const ECON = {
    welcome: { q: 50, parts: 10 },                           // once, for saves from before v5 (rb.lvl > 0)
    starterParts: 4,                                         // every new pilot: parts for the first two levels of each direction
    daily: { tasks: 4, pts: 20, crewPts: 10,                 // 4 tasks of 20 points; each crew mission claimed at the base adds 10
      nodes: [[20, { chest: 'common' }], [40, { cr: 120, parts: 3 }], [60, { q: 5, en: 10 }], [80, { chest: 'common', q: 5 }]] },
    weekly: { nodes: [[100, { chest: 'rare' }], [250, { q: 30, parts: 10 }], [400, { chest: 'epic' }], [550, { q: 50, cr: 75 }]] },
    monthly: { nodes: [[300, { chest: 'epic' }], [800, { q: 100 }], [1400, { chest: 'epic', parts: 25 }], [2000, { q: 150, cr: 3000 }]] },
    drop: { everyMs: 8 * 3600e3, cap: 2 },                   // a free supply chest every 8 hours, up to 2 waiting
    rocksPerQ: 150, bossQ: 10, levelQ: 5,                    // Nova found in play: 1 per 150 rocks broken, 10 per first boss clear, 5 per player level
    dirMax: 30, ultraMax: 35,
    dirCost: L => ({ cr: Math.round(80 * Math.pow(1.15, L - 1) / 10) * 10, parts: Math.ceil(L / 2) + 1 }),
    ultraCost: L => ({ q: 100 + 50 * (L - 31), parts: 15 }),
    chestParts: { common: [2, 4, 1], rare: [6, 9, 2], epic: [15, 20, 3] },   // [min, max, directions]
    shop: { chest: { common: { cr: 400 }, rare: { q: 60 }, epic: { q: 180 } }, energy: { n: 20, q: [40, 60, 80] },
      ships: { hauler: 150, interceptor: 250, miner: 250, cutter: 300 }, paints: { nebula: 0, quasar: 250, aurora: 300, eclipse: 400 } },
    surv: { unlockLvl: 13, payRuns: 3, perSec: [.2, .05], firstQ: 10, waveS: 45 },   // stargold per second survived: full for 3 runs a day, then a trickle
    seasonStart: '2027-01-09',   // v5r9: the first ranked season (local date); until then the board shows practice bots, marked as bots
    lb: [[1, 500], [3, 300], [10, 200], [25, 120], [100, 60], [null, 20]]
  };
  const PRODUCTS = [
    { id: 'rb.offer.starter', n: 'Starter pack', usd: '$1.99', once: 1, g: { q: 200, chest: { epic: 1 }, cr: 2000, skin: 'nebula' }, why: 'Once per pilot' },
    { id: 'rb.offer.weekly', n: 'Weekly cache', usd: '$4.99', weekly: 1, g: { q: 300, chest: { epic: 3 }, parts: 30 } },
    { id: 'rb.chest.rare5', n: '5 rare chests', usd: '$2.99', g: { chest: { rare: 5 } } },
    { id: 'rb.chest.epic5', n: '5 epic chests', usd: '$7.99', g: { chest: { epic: 5 } } },
    { id: 'rb.nova.80', n: 'Handful', usd: '$0.99', g: { q: 80 }, pack: 1 },
    { id: 'rb.nova.500', n: 'Pouch', usd: '$4.99', g: { q: 500 }, pack: 2, tag: 'Popular' },
    { id: 'rb.nova.1200', n: 'Crate', usd: '$9.99', g: { q: 1200 }, pack: 3, bonus: '+20%' },
    { id: 'rb.nova.2600', n: 'Strongbox', usd: '$19.99', g: { q: 2600 }, pack: 4, bonus: '+30%' },
    { id: 'rb.nova.6800', n: 'Hoard', usd: '$49.99', g: { q: 6800 }, pack: 5, bonus: '+36%' },
    { id: 'rb.nova.14500', n: 'Galaxy', usd: '$99.99', g: { q: 14500 }, pack: 6, bonus: '+45%', tag: 'Best value' }];
  const PROD = Object.fromEntries(PRODUCTS.map(p => [p.id, p]));

  // five upgrade directions. The old core upgrades (rb.up) are now milestones of Core, Power-ups and Salvage, so the field code keeps reading rb.up.
  const DIRS = [
    { k: 'hull', n: 'Hull', part: 'hull plates', img: 'art/icons/up-hull.webp', col: '#7fb8ff',
      stat: L => '+' + fx1(hullPct(L)) + '% skiff width' + (shieldsAt(L) ? ', +' + shieldsAt(L) + ' floor shield' + (shieldsAt(L) > 1 ? 's' : '') : ''),
      ms: [[15, '+1 floor shield every level'], [35, 'Ultra: a second floor shield']] },
    { k: 'thr', n: 'Thrusters', part: 'thruster coils', img: 'art/icons/up-engine.webp', col: '#ffb24a',
      stat: L => '+' + fx1(thrPct(L)) + '% steering speed', ms: [[10, 'Steering +10%'], [20, 'Steering +20%'], [30, 'Steering +30%'], [35, 'Ultra: steering +37.5%']] },
    { k: 'core', n: 'Core', part: 'core cells', img: 'art/icons/up-strike.webp', col: '#ff7a5a',
      stat: L => { const p = Math.min(5, Math.floor(L / 5)), l = coreLives(L); return (p >= 5 ? 'Every hit double' : p ? 'Every ' + ['', 'fifth', 'fourth', 'third', 'second'][p] + ' hit double' : 'Normal damage') + ', ' + (3 + l) + ' cores' },
      ms: [[5, '20% double hit'], [10, '25% double hit'], [12, 'A fourth core'], [15, '33% double hit'], [20, '50% double hit'], [24, 'A fifth core'], [25, 'Every hit doubles'], [32, 'Ultra: a sixth core'], [35, 'Ultra: a seventh core']] },
    { k: 'pups', n: 'Power-ups', part: 'lens crystals', img: 'art/icons/up-reactor.webp', col: '#9ff7ec',
      stat: L => (9 + 2 * pupDur(L)) + ' s power-ups' + (pupRing(L) ? ', charges fill ' + pupRing(L) + ' sooner' : ''),
      ms: [[5, '+2 s power-ups'], [12, 'Charges fill 1 catch sooner'], [15, '+4 s power-ups'], [24, 'Charges fill 2 sooner'], [25, '+4 s power-ups'], [32, 'Ultra: +2 s power-ups'], [35, 'Ultra: +2 s power-ups']] },
    { k: 'salv', n: 'Salvage', part: 'salvage claws', img: 'art/icons/up-magnet.webp', col: '#ffd24a',
      stat: L => '+' + salvPct(L) + '% stargold' + (salvLuck(L) ? ', ore ×' + fx1(1 + .2 * salvLuck(L)) : ''),
      ms: [[8, 'Ore ×1.2'], [16, 'Ore ×1.4'], [24, 'Ore ×1.6'], [30, '+30% stargold'], [34, 'Ultra: ore ×1.8']] }];
  const DIR = Object.fromEntries(DIRS.map(d => [d.k, d]));
  const fx1 = v => (Math.round(v * 10) / 10).toString();
  const ult = L => Math.max(0, L - ECON.dirMax), base = L => Math.min(L, ECON.dirMax);
  const hullPct = L => .6 * base(L) + 1 * ult(L), shieldsAt = L => (L >= 15 ? 1 : 0) + (L >= 35 ? 1 : 0);
  const thrPct = L => 1 * base(L) + 1.5 * ult(L);
  const coreLives = L => (L >= 12) + (L >= 24) + (L >= 32) + (L >= 35);
  const pupDur = L => Math.min(5, Math.floor(L / 5)) + (L >= 32) + (L >= 35), pupRing = L => (L >= 12) + (L >= 24);
  const salvPct = L => base(L) + 2 * ult(L), salvLuck = L => Math.min(3, Math.floor(L / 8)) + (L >= 34);

  // ================= save: rb.lo and rb.q, migrated once =================
  const plvl = () => X.plvl ? X.plvl() : 1;
  function norm() {
    rb.q = Math.max(0, Math.floor(+rb.q || 0));
    const L = rb.lo = rb.lo && typeof rb.lo === 'object' ? rb.lo : {};
    L.dir = Object.assign({ hull: 0, thr: 0, core: 0, pups: 0, salv: 0 }, L.dir || {});
    L.parts = Object.assign({ hull: 0, thr: 0, core: 0, pups: 0, salv: 0 }, L.parts || {});
    for (const d of DIRS) { L.dir[d.k] = Math.max(0, Math.min(ECON.ultraMax, L.dir[d.k] | 0)); L.parts[d.k] = Math.max(0, L.parts[d.k] | 0) }
    if (!L.v) {
      // v5 migration: the old core upgrades become direction levels that give at least as much as before
      const u = rb.up || {}, at = (v, steps) => steps[Math.min(v | 0, steps.length - 1)] || 0;
      L.dir.core = Math.max(L.dir.core, 5 * Math.min(5, u.power | 0), at(u.lives, [0, 12, 24]));
      L.dir.pups = Math.max(L.dir.pups, 5 * Math.min(5, u.dur | 0), at(u.ring, [0, 12, 24]));
      L.dir.salv = Math.max(L.dir.salv, 8 * Math.min(3, u.luck | 0));
      L.v = 1; L.since = Date.now();
      // parts to start with: enough for the first levels everywhere; more for pilots who were already flying
      const wp = (rb.lvl | 0) > 0 ? ECON.welcome.parts : ECON.starterParts; for (const d of DIRS) L.parts[d.k] += wp;
      if ((rb.lvl | 0) > 0) { rb.q += ECON.welcome.q; L.welcome = 1 }
    }
    L.rk = L.rk | 0; L.fast = Object.assign({}, L.fast); L.lbq = Array.isArray(L.lbq) ? L.lbq.slice(-20) : []; L.lbc = Object.assign({}, L.lbc); L.sw = Object.assign({}, L.sw);
    L.iap = Object.assign({}, L.iap); for (const k of Object.keys(L.iap)) if (/^rb\.quasar\./.test(k)) { const n = k.replace('rb.quasar.', 'rb.nova.'); L.iap[n] = (L.iap[n] | 0) + (L.iap[k] | 0); delete L.iap[k] }  /* v5: quasar shards became Nova; the balance stays in rb.q */ L.buy = Object.assign({}, L.buy); L.plv = L.plv | 0; L.boss = Object.assign({}, L.boss);
    if (!L.drop || !(L.drop.t > 0)) L.drop = { n: 1, t: Date.now() };
    applyUp();
  }
  // the field reads rb.up for the core, power-ups and salvage milestones
  function applyUp() {
    const D = rb.lo.dir, u = rb.up = rb.up || {};
    u.power = Math.min(5, Math.floor(D.core / 5)); u.lives = coreLives(D.core);
    u.dur = pupDur(D.pups); u.ring = pupRing(D.pups); u.luck = salvLuck(D.salv);
  }

  // ================= clocks: the local day, its week and month; robust to a clock moved back =================
  const dayNow = () => { const d = X.today(); if (rb.lo.dmax && d < rb.lo.dmax) return rb.lo.dmax; rb.lo.dmax = d; return d };
  const weekOf = d => { const t = new Date(d + 'T12:00'); t.setDate(t.getDate() - (t.getDay() + 6) % 7); return t.toLocaleDateString('sv') };
  const monthOf = d => d.slice(0, 7);
  const msToMidnight = () => { const n = new Date(); const m = new Date(n); m.setHours(24, 0, 0, 0); return m - n };
  const msToMonday = () => { const n = new Date(), m = new Date(n); m.setHours(24, 0, 0, 0); while (m.getDay() !== 1) m.setDate(m.getDate() + 1); return m - n };
  const msToMonth = () => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth() + 1, 1) - n };
  const span = ms => { const s = Math.max(0, Math.ceil(ms / 1000)), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
    return d ? d + 'd ' + h + 'h' : h ? h + 'h ' + m + 'm' : m ? m + 'm' : s + 's' };
  // short form for tight headers: 9h 46m, 4d 9h
  const spanS = ms => { const s = Math.max(0, Math.ceil(ms / 1000)), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return d ? d + 'd ' + h + 'h' : h ? h + 'h ' + m + 'm' : Math.max(1, m) + 'm' };
  // the supply drop works like energy: a clock set back cannot block it for long, a clock set forward pays at most the cap
  const nowT = () => Date.now() + (rb.enSkew || 0);
  function drop() {
    const D = rb.lo.drop, t = nowT(), E = ECON.drop;
    if (D.t > t) D.t = t;
    if (D.n >= E.cap) { D.t = t; return D }
    const k = Math.floor((t - D.t) / E.everyMs); if (k > 0) { D.n = Math.min(E.cap, D.n + k); D.t = D.n >= E.cap ? t : D.t + k * E.everyMs }
    return D;
  }
  const dropNext = () => { const D = drop(); return D.n >= ECON.drop.cap ? 0 : ECON.drop.everyMs - (nowT() - D.t) };

  // ================= unlocks: a feature exists only once it is open =================
  const OPEN = {
    tasks: () => (rb.lvl | 0) >= 1 || plvl() >= 2,
    shop: () => plvl() >= 2 || (rb.lvl | 0) >= 3,
    upgrades: () => !X.tabLocked || !X.tabLocked('forge'),
    surv: () => (rb.lvl | 0) >= ECON.surv.unlockLvl,
    offers: () => plvl() >= 3 };

  // ================= tasks: four a day, seeded by the date; points fill the daily, weekly and monthly tracks =================
  const TASKS = {
    clear: { t: n => 'Clear ' + n + ' levels', n: [3, 3], go: 'play', icon: 'art/icons/badge-clear.webp' },   // v5r14: the play ship from the home pad, in the icon set's 3/4 light
    rocks: { t: n => 'Break ' + n + ' rocks', n: [100, 150], go: 'play', icon: 'art/icons/badge-rocks.webp' },
    catch: { t: n => 'Catch ' + n + ' power-ups', n: [6, 10], go: 'play', icon: 'art/cosmic/neutron.webp' },
    chest: { t: () => 'Open a chest', n: [1, 1], go: 'rewards', icon: 'art/icons/badge-chest.webp' },
    upgrade: { t: () => 'Upgrade your ship', n: [1, 1], go: 'upgrades', ok: () => OPEN.upgrades(), icon: 'art/icons/up-engine.webp' },
    stars3: { t: () => 'Get 3 stars', n: [1, 1], go: 'play', icon: 'art/icons/badge-stars3.webp' },
    clean: { t: () => 'Clear, no core lost', n: [1, 1], go: 'play', icon: 'art/icons/up-hull.webp' },
    surv: { t: n => 'Survive ' + n + ' s in Rows', n: [60, 90], go: 'surv', ok: () => OPEN.surv(), icon: 'art/icons/badge-surv.webp' },
    shower: { t: () => 'Fly a meteor shower', n: [1, 1], go: 'shower', ok: () => (rb.lvl | 0) >= 2, icon: 'art/icons/badge-shower.webp' } };
  function seeded(str) { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296 } }
  function day() {
    const d = dayNow(), L = rb.lo;
    if (!L.d || L.d.k !== d) {
      const r = seeded('lo' + d), pool = Object.keys(TASKS).filter(k => k !== 'clear' && (!TASKS[k].ok || TASKS[k].ok())), list = [];
      list.push(mk('clear', r));
      while (list.length < ECON.daily.tasks && pool.length) list.push(mk(pool.splice(Math.floor(r() * pool.length), 1)[0], r));
      L.d = { k: d, list, pts: 0, got: [] };
    }
    const w = weekOf(L.d.k), m = monthOf(L.d.k);
    if (!L.w || L.w.k !== w) L.w = { k: w, pts: 0, got: [] };
    if (!L.m || L.m.k !== m) L.m = { k: m, pts: 0, got: [] };
    return L.d;
  }
  function mk(k, r) { const T = TASKS[k], n = T.n[0] + Math.floor(r() * (T.n[1] - T.n[0] + 1)); return { k, n: k === 'rocks' ? Math.round(n / 10) * 10 : k === 'surv' ? Math.round(n / 30) * 30 : n, p: 0, got: 0 } }   // v5r9: survival targets in round half-minutes (60 or 90 s)
  const taskTxt = t => TASKS[t.k].t(t.n);
  function bump(k, inc, max) {
    const D = day(); let hit = null;
    for (const t of D.list) { if (t.k !== k || t.got || t.p >= t.n) continue; t.p = max ? Math.max(t.p, Math.min(t.n, inc)) : Math.min(t.n, t.p + inc); if (t.p >= t.n) hit = t }
    if (hit) { X.toast('Task done', '#9ff7ec', taskTxt(hit) + '. Claim it under Tasks.'); X.renderMenu && setTimeout(() => sideRender(), 0) }
    return hit;
  }
  function addPts(n) { const D = day(); D.pts += n; rb.lo.w.pts += n; rb.lo.m.pts += n }
  function claimTask(i) {
    const D = day(), t = D.list[i]; if (!t || t.got || t.p < t.n) return false;
    t.got = 1; addPts(ECON.daily.pts); X.track('task_claimed', { task: t.k }); X.sfx(660, .25, 'triangle', .06, 1320); X.persist(); return true;
  }
  const trackOf = k => k === 'd' ? [day(), ECON.daily] : k === 'w' ? (day(), [rb.lo.w, ECON.weekly]) : (day(), [rb.lo.m, ECON.monthly]);
  function claimNode(k, i) {
    const [S, E] = trackOf(k), n = E.nodes[i]; if (!n || S.pts < n[0] || S.got.includes(i)) return null;
    S.got.push(i); const got = grant(n[1], 'track_' + k); X.track('track_claimed', { track: k, node: i }); X.persist(); return got;
  }
  const readyNodes = () => { day(); let c = 0; for (const k of ['d', 'w', 'm']) { const [S, E] = trackOf(k); E.nodes.forEach((n, i) => { if (S.pts >= n[0] && !S.got.includes(i)) c++ }) } return c };
  const readyTasks = () => day().list.filter(t => t.p >= t.n && !t.got).length;
  const chestsWaiting = () => { const c = rb.chests || {}; return (c.common | 0) + (c.rare | 0) + (c.epic | 0) };
  const rewardsBadge = () => OPEN.tasks() ? readyTasks() + readyNodes() + drop().n + chestsWaiting() : chestsWaiting();

  // ================= grants: one place that pays a reward bundle and lists what it paid =================
  const PARTN = k => DIR[k].part;
  function rollParts(n, dirs) {
    const out = {}, ks = DIRS.map(d => d.k);
    // lean towards the directions you are building, but every one can drop
    const pick = () => { const w = ks.map(k => 1 + Math.min(4, (rb.lo.dir[k] | 0) / 6)), s = w.reduce((a, b) => a + b, 0); let x = Math.random() * s; for (let i = 0; i < ks.length; i++) { x -= w[i]; if (x <= 0) return ks[i] } return ks[0] };
    const use = []; while (use.length < Math.min(dirs, ks.length)) { const k = pick(); if (!use.includes(k)) use.push(k) }
    let left = n; use.forEach((k, i) => { const v = i === use.length - 1 ? left : Math.max(1, Math.round(n / use.length)); out[k] = (out[k] || 0) + v; left -= v });
    return out;
  }
  function grant(g, why) {
    const items = [];
    if (g.cr) { rb.bit += g.cr; items.push(['art/icons/cur-stargold.webp', fmt(g.cr) + ' stargold']) }
    if (g.q) { rb.q += g.q; items.push(['art/icons/cur-nova.webp', g.q + ' Nova']) }
    if (g.bp) { rb.bit += g.bp * 25; items.push(['art/icons/cur-stargold.webp', fmt(g.bp * 25) + ' stargold']) }
    if (g.en) { X.enAdd(g.en, why); items.push(['art/base/icon-energy.webp', g.en + ' energy']) }
    if (g.parts) { const P = typeof g.parts === 'number' ? rollParts(g.parts, g.parts >= 20 ? 3 : g.parts >= 8 ? 2 : 1) : g.parts; for (const [k, v] of Object.entries(P)) { rb.lo.parts[k] += v; items.push([DIR[k].img, v + ' ' + PARTN(k), k]) } }
    if (g.chest) { const C = typeof g.chest === 'string' ? { [g.chest]: 1 } : g.chest; for (const [k, v] of Object.entries(C)) { for (let i = 0; i < v; i++) X.chestAdd(k, why, 1); items.push(['art/chests/chest-' + k + '.webp', (v > 1 ? v + ' ' : '') + X.chestName(k).replace(/^Supply chest$/, 'Supply chest') + (v > 1 ? 's' : '')]) } }
    if (g.skin && !rb.skins.includes(g.skin)) { rb.skins.push(g.skin); items.push(['art/ships/ship-skiff.webp', X.skinName(g.skin) + ' paint']) }
    X.persist(); X.renderTop && X.renderTop(); return items;
  }
  const gotHTML = items => '<ul class="lo-got">' + items.map((it, i) => '<li style="--i:' + i + '">' + (it[2] ? partIco(it[2], 44) : '<img src="' + it[0] + '" alt="">') + '<span>' + esc(it[1]) + '</span></li>').join('') + '</ul>';
  // a reward line for cards: icons and amounts, short
  function rewardChips(g) {
    const c = [];
    if (g.chest) { const C = typeof g.chest === 'string' ? { [g.chest]: 1 } : g.chest; for (const [k, v] of Object.entries(C)) c.push('<span class="lo-rc"><img src="art/chests/chest-' + k + '.webp" alt="">×' + v + '<i class="sr">' + v + ' ' + X.chestName(k) + '</i></span>') }
    if (g.q) c.push('<span class="lo-rc"><img src="art/icons/cur-nova.webp" alt="">' + g.q + '<i class="sr"> Nova</i></span>');
    if (g.cr) c.push('<span class="lo-rc"><img src="art/icons/cur-stargold.webp" alt="">' + fmt(g.cr) + '<i class="sr"> stargold</i></span>');
    if (g.parts) c.push('<span class="lo-rc">' + partIco(null, 26) + (typeof g.parts === 'number' ? g.parts : '') + '<i class="sr"> upgrade parts</i></span>');
    if (g.en) c.push('<span class="lo-rc"><img src="art/base/icon-energy.webp" alt="">' + g.en + '<i class="sr"> energy</i></span>');
    if (g.skin) c.push('<span class="lo-rc">' + paintSwatch(g.skin) + 'Paint<i class="sr">: ' + X.skinName(g.skin).replace(/ skiff$/, '') + ' paint for your skiff</i></span>');
    return c.join('');
  }
  // a part icon: the direction's art on a small plate in its colour; null = a generic part
  function partIco(k, sz) {
    const D = k ? DIR[k] : null;
    return '<span class="lo-part" style="--pc:' + (D ? D.col : '#c3cbea') + ';--sz:' + (sz || 26) + 'px" aria-hidden="true">' + (D ? '<img src="' + D.img + '" alt="">' : '<svg viewBox="0 0 24 24"><path d="M12 2l2.2 3.1 3.7-.9.4 3.8 3.4 1.8-1.9 3.3 1.9 3.3-3.4 1.8-.4 3.8-3.7-.9L12 22l-2.2-3.1-3.7.9-.4-3.8-3.4-1.8 1.9-3.3-1.9-3.3 3.4-1.8.4-3.8 3.7.9z" fill="#c3cbea" stroke="#070b18" stroke-width="1.6"/><circle cx="12" cy="12" r="3.6" fill="#22305c" stroke="#070b18" stroke-width="1.4"/></svg>') + '</span>';
  }

  // ================= events from play =================
  let survOn = 0;
  function note(ev, a) {
    a = a || {};
    if (ev === 'rock') { rb.lo.rk++; bump('rocks', 1); if (rb.lo.rk % ECON.rocksPerQ === 0) { rb.q++; X.toast('A Nova coin', '#c79bff', 'Found in the rubble. Every ' + ECON.rocksPerQ + ' rocks hide one.'); X.renderTop && X.renderTop() } }
    else if (ev === 'catch') bump('catch', 1);
    else if (ev === 'clear') { if (!/duel|coop|shower|surv/.test(a.mode || '')) bump('clear', 1) }
    else if (ev === 'chest') bump('chest', 1);
    else if (ev === 'upgrade') bump('upgrade', 1);
    if (ev !== 'rock' && ev !== 'catch') X.persist();
  }
  // a level won: fastest clear, stars, clean, first boss
  function won(G) {
    if (!G || !G.L) return;
    if (G.mode === 'solo' || G.mode === 'galaxy') {
      const stars = 1 + (G.lost === 0 ? 1 : 0) + (G.t < 60 + G.L.pat.length * 8 ? 1 : 0);
      if (stars >= 3) bump('stars3', 1); if (G.lost === 0) bump('clean', 1);
      const b = (G.mode === 'solo' ? 'lvl-' : 'gal-') + (G.li + 1), t = Math.round(G.t * 100) / 100, old = rb.lo.fast[b];
      if (t >= 6 && (!old || t < old)) { rb.lo.fast[b] = t; G.lvBest = { t, old: old || null }; if (old) setTimeout(() => X.toast('New best time', '#9ff7ec', clock(t) + ' on this level, ' + clock(old - t) + ' faster.'), 1600); lbPost(b, t, { rocks: G.rocksN | 0 }) }
      if (G.L.boss && !rb.lo.boss[b]) { rb.lo.boss[b] = 1; rb.q += ECON.bossQ; G.bossQ = ECON.bossQ }
    }
    if (G.mode === 'daily') bump('shower', 1);
    X.persist();
  }
  function started(G) { if (G && G.mode === 'daily') { bump('shower', 1); X.persist() } }
  function levelUp(L) { if (L > (rb.lo.plv | 0)) { rb.lo.plv = L; rb.q += ECON.levelQ } }
  function xp(n, why) { if (why === 'mission') { addPts(ECON.daily.crewPts); X.persist() } }

  // ================= chests: parts in every chest =================
  function chestExtra(k, out) { const C = ECON.chestParts[k]; if (!C) return; const n = C[0] + Math.floor(Math.random() * (C[1] - C[0] + 1)); out.parts = rollParts(n, C[2]) }
  function chestApply(o) { if (o.parts) for (const [k, v] of Object.entries(o.parts)) rb.lo.parts[k] += v }
  const chestItems = o => o.parts ? Object.entries(o.parts).map(([k, v]) => [DIR[k].img, v + ' ' + PARTN(k), k]) : [];

  // ================= upgrade directions =================
  const dirL = k => rb.lo.dir[k] | 0;
  function dirCost(k) { const L = dirL(k) + 1; if (L > ECON.ultraMax) return null; return L > ECON.dirMax ? ECON.ultraCost(L) : ECON.dirCost(L) }
  function canUp(k) { const c = dirCost(k); if (!c) return false; return (!c.cr || rb.bit >= c.cr) && (!c.q || rb.q >= c.q) && rb.lo.parts[k] >= c.parts }
  function upDir(k) {
    if (!canUp(k)) return false; const c = dirCost(k);
    if (c.cr) rb.bit -= c.cr; if (c.q) rb.q -= c.q; rb.lo.parts[k] -= c.parts; rb.lo.dir[k]++; applyUp();
    X.track('direction_up', { dir: k, level: rb.lo.dir[k], ultra: rb.lo.dir[k] > ECON.dirMax ? 1 : 0 }); note('upgrade'); X.persist(); return true;
  }
  const upReady = () => OPEN.upgrades() ? DIRS.filter(d => canUp(d.k)).length : 0;
  const mul = k => k === 'hull' ? 1 + hullPct(dirL('hull')) / 100 : k === 'thr' ? 1 + thrPct(dirL('thr')) / 100 : k === 'salv' ? 1 + salvPct(dirL('salv')) / 100 : 1;
  const shields = () => shieldsAt(dirL('hull'));
  // the cheapest direction to raise next, for the end-of-level line
  function nextBuy() {
    let b = null; for (const d of DIRS) { const c = dirCost(d.k); if (!c || c.q) continue; const gap = Math.max(c.cr - rb.bit, 0), pg = Math.max(0, c.parts - rb.lo.parts[d.k]); if (pg) continue; if (!b || gap < b.gap) b = { d, gap } }
    return b;
  }
  // v5r3: one stat change per row, what the next level gives: a milestone if it lands there, else the step (+1% steer), else the next milestone
  const STEP = { hull: L => fx1(hullPct(L + 1) - hullPct(L)) + '% width', thr: L => fx1(thrPct(L + 1) - thrPct(L)) + '% steer', salv: L => (salvPct(L + 1) - salvPct(L)) + '% stargold' };
  // v5r4: the card says what the next level changes as before -> after, in a few words (no orphan words on a phone)
  const NTH = ['none', '1 in 5', '1 in 4', '1 in 3', '1 in 2', 'all'];
  const VAL = { hull: L => [fx1(100 + hullPct(L)) + '%', 'width'], thr: L => [fx1(100 + thrPct(L)) + '%', 'steering'], salv: L => [(100 + salvPct(L)) + '%', 'stargold'],   // v5r5: absolute values
    pups: L => [(9 + 2 * pupDur(L)) + ' s', 'power-ups'], core: L => [NTH[Math.min(5, Math.floor(L / 5))], 'hits double'] };
  const LIVES = { core: L => [(3 + coreLives(L)) + '', 'cores'], hull: L => [shieldsAt(L) + '', 'floor shields'], pups: L => [pupRing(L) + '', 'faster charges'], salv: L => ['×' + fx1(1 + .2 * salvLuck(L)), 'ore'] };
  // v5r7: a stat bar instead of small numbers (+0.6% read as nothing): the fill is the level on the way to 30, the next level a lit step;
  // the exact values stay in the label for screen readers
  function statBar(d, L, lab, a, b) { const M = ECON.dirMax, w = Math.min(100, L / M * 100), st = Math.max(4, Math.min(100 - w, 100 / M * 1.6));
    return '<small>' + lab + '</small><span class="lo-sbar" role="img" aria-label="' + lab + ' ' + a + ' now, ' + b + ' at the next level"><i style="width:' + w + '%"></i><b style="left:' + w + '%;width:' + st + '%"></b></span>' }
  // v5r8: the effect as a number (the total the next level brings, "+8% width"), and the level as filled segments of its band of five
  const EFF = { hull: L => '+' + fx1(hullPct(L)) + '% width', thr: L => '+' + fx1(thrPct(L)) + '% steering', salv: L => '+' + salvPct(L) + '% stargold' };
  const MSICO = '<svg class="lo-msi" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 6.5h10v7.5H3z" fill="#ffd27a" stroke="#070b18" stroke-width="1.4" stroke-linejoin="round"/><path d="M2 4h12v3H2z" fill="#ffb24a" stroke="#070b18" stroke-width="1.4" stroke-linejoin="round"/><path d="M8 4v10" stroke="#c2410c" stroke-width="1.6"/><path d="M8 4C6 1 4 2.4 5.4 4M8 4c2-3 4-1.6 2.6 0" fill="none" stroke="#070b18" stroke-width="1.3"/></svg>';
  function segs(L, nocap) { const ul = L >= ECON.dirMax, a = ul ? ECON.dirMax : Math.floor(L / 5) * 5, n = ul ? ECON.ultraMax - ECON.dirMax : 5, f = L - a;
    const togo = a + n - L;   // v5r13: the pips count the shown level (badge L + 1) inside its band, and say how far the milestone is
    return '<span class="lo-segw"><span class="lo-segs" role="img" aria-label="Level ' + (L + 1) + ', ' + togo + ' to the next milestone">' + Array.from({ length: n }, (_, i) => '<i class="' + (i < f ? 'on' : i === f ? 'nx' : '') + '"></i>').join('') + MSICO + '</span>' + (nocap ? '' : '<small class="lo-segl" aria-hidden="true">' + togo + ' to go</small>') + '</span>' }   // v5r28: the count sits at the bar's end, after the milestone mark (its own line made the card dense)   // v5r10: no caption; the last pip carries a small reward mark (the milestone)
  const PCT = { 'none': 0, '1 in 5': 20, '1 in 4': 25, '1 in 3': 33, '1 in 2': 50, 'all': 100 };
  function gain(a, b) {
    if (b[1] === 'hits double') return PCT[b[0]] + '% double hit';
    const na = parseFloat(String(a[0]).replace(/[^0-9.]/g, '')), nb = parseFloat(String(b[0]).replace(/[^0-9.]/g, ''));
    if (/^×/.test(b[0])) return b[0] + ' ' + b[1];
    if (isFinite(na) && isFinite(nb)) { const dd = Math.round((nb - na) * 10) / 10, u = / s$/.test(b[0]) ? ' s' : '', lab = dd === 1 && !u ? b[1].replace(/s$/, '') : b[1]; return '+' + dd + u + ' ' + lab }
    return b[0] + ' ' + b[1];
  }
  function delta(d, L) {
    const lv = '<small class="lo-lv">Lv ' + (L + 1) + ' → ' + (L + 2) + '</small> ';   // v5r14: one line, "Lv 8 → 9 +4.8% width" (no repeated "Next level")
    if (EFF[d.k] && L < ECON.ultraMax) { const a = EFF[d.k](L), b = EFF[d.k](L + 1); if (a !== b) return '<span class="lo-v">' + lv + '<b>' + b + '</b></span>' + segs(L) }
    // v5r9: what the next level adds, in one phrase: "+1 s power-ups", "20% double hit", "+1 core"
    for (const f of [VAL[d.k], LIVES[d.k]]) { if (!f) continue; const a = f(L), b = f(L + 1); if (a[0] !== b[0]) return '<span class="lo-v">' + lv + '<b>' + gain(a, b) + '</b></span>' + segs(L) }
    const n = d.ms.find(x => x[0] > L); return '<span class="lo-v">' + lv + '<b>' + (n ? n[1].replace(/^Ultra: /, '') : '+1 level') + '</b></span>' + segs(L);   // v5r21: the milestone line shows on every row, Best next too
  }
  function renderUp(el) {
    if (!el) return;
    const rec = DIRS.filter(d => canUp(d.k)).sort((a, b) => dirL(a.k) - dirL(b.k))[0];
    // levels are shown from 1 (the base ship is level 1); every affordable upgrade uses the one primary colour
    const BASE0 = { hull: 'Base width, no floor shield', thr: 'Base steering speed', salv: 'Base stargold, no ore bonus' };
    el.innerHTML = '<div class="lo-dirs">' + DIRS.map(d => {
      const L = dirL(d.k), c = dirCost(d.k), max = !c, ultra = L >= ECON.dirMax, next = d.ms.find(m => m[0] > L), have = rb.lo.parts[d.k], can = canUp(d.k);
      const seg = L >= ECON.dirMax ? [ECON.dirMax, ECON.ultraMax] : [Math.floor(L / 5) * 5, Math.floor(L / 5) * 5 + 5];
      const pct = max ? 100 : Math.round((L - seg[0]) / (seg[1] - seg[0]) * 100);
      const cost = max || have >= c.parts ? '' : '<span class="lo-cost"><span class="lo-pp no"><small>Needs ' + (c.parts - have) + ' more ' + d.part + '</small></span></span>';
      const nw = t => can ? t : '<b class="lo-no">' + t + '</b>', price = max ? '' : (c.cr ? '<img src="art/icons/cur-stargold.webp" alt="">' + nw(fmt(c.cr)) : '') + (c.q ? '<img src="art/icons/cur-nova.webp" alt="">' + nw(c.q) : ''), priceSr = max ? '' : [c.cr ? fmt(c.cr) + ' stargold' : '', c.q ? c.q + ' Nova' : ''].filter(Boolean).join(' and ');   // v5r9: the price is the button
      return '<article class="lo-dir' + (ultra ? ' ultra' : '') + (max ? ' max' : '') + (!max && !can ? ' no' : '') + (rec && rec.k === d.k ? ' rec' : '') + '" style="--dc:' + d.col + '"><div class="lo-dico"><img src="' + d.img + '" alt=""></div>' +   /* v5r29: no level badge on the icon: the "Lv 8 → 9" line already says it */
        '<div class="lo-dtx"><h3>' + d.n + (ultra ? ' <em>Ultra</em>' : '') + (rec && rec.k === d.k ? ' <small class="lo-rtag">Best next</small>' : '') + '</h3><p class="lo-delta">' + (max ? 'Fully upgraded' : delta(d, L)) + '</p>' +
        cost + '</div>' +
        (max ? '<span class="lo-max">Max</span>' : '<button class="btn go lo-upb" data-dir="' + d.k + '"' + (can ? '' : ' aria-disabled="true"') + ' aria-label="Upgrade ' + d.n + ' to level ' + (L + 2) + ' for ' + priceSr + '">' + price + '</button>') + '</article>' }).join('') + '</div>';
  }
  function upClick(e) {
    const b = e.target.closest('[data-dir]'); if (!b) return; const k = b.dataset.dir;
    if (!canUp(k)) { const c = dirCost(k), D = DIR[k]; const why = rb.lo.parts[k] < c.parts ? 'Needs ' + (c.parts - rb.lo.parts[k]) + ' more ' + D.part + '. Chests drop them.' : c.q ? 'Needs ' + (c.q - rb.q) + ' more Nova.' : 'Needs ' + fmt(c.cr - rb.bit) + ' more stargold.'; X.toast(D.n, '#ffc84a', why, 1); return }
    upDir(k); const el = b.closest('[id]'); renderUp(el); X.renderTop(); X.sfx(520, .18, 'triangle', .07, 1040); setTimeout(() => X.sfx(1040, .25, 'sine', .05), 90);
    const D = DIR[k], L = dirL(k), card = el.querySelector('[data-dir="' + k + '"]'); if (card) { card.focus({ preventScroll: true }); const a = card.closest('.lo-dir'); if (a && !X.RM()) { a.classList.add('lo-pop'); setTimeout(() => a.classList.remove('lo-pop'), 500) } }
    const m = D.ms.find(x => x[0] === L); X.toast(D.n + ' level ' + (L + 1), D.col, m ? m[1] : D.stat(L), m ? 1 : 0);
    X.renderMenu && X.renderMenu();
  }

  // ================= shop =================
  const iapOn = () => !!(window.RB_IAP && typeof window.RB_IAP.buy === 'function');
  // v5r10: web build only. The store builds (App Store, Google Play, Steam) always run inside a native wrapper that sets
  // window.RB_IAP, so iapOn() is true there and these lines never show; only the plain web page (no bridge) uses them.
  const WEBONLY = {   /*web-only*/
    sheetT: 'Available in the app',   /*web-only*/
    sheetP: n => n + ' can be bought in the Rift Breaker app for iPhone and Android. Nothing is charged here, and everything else in the shop works with what you earn in play.',   /*web-only*/
    packs: 'Real-money purchases work in the app. Nothing is charged on the web.'   /*web-only*/
  };
  const priceOf = p => { try { const v = window.RB_IAP && window.RB_IAP.price && window.RB_IAP.price(p.id); if (v) return String(v) } catch (e) { } return p.usd };
  const weekKey = () => weekOf(dayNow());
  const prodOk = p => p.once ? !(rb.lo.iap[p.id] > 0) : p.weekly ? rb.lo.buy['w_' + p.id] !== weekKey() : true;
  async function buyReal(id) {
    const p = PROD[id]; if (!p || !prodOk(p)) return;
    X.track('iap_tap', { product: id, bridge: iapOn() ? 1 : 0 });
    if (!iapOn()) { X.msg('<h2 class="st">' + WEBONLY.sheetT + '</h2><p>' + WEBONLY.sheetP(esc(p.n)) + '</p>', '<button class="btn go" data-a="lo-shop">Back to the shop</button>'); return }
    let r = null; try { r = await window.RB_IAP.buy(id) } catch (e) { r = null }
    if (!r || !r.ok) { X.toast('Purchase cancelled', '#a9b3d1', 'Nothing was charged.', 1); return }
    const tx = r.id || r.transactionId; rb.lo.txn = Array.isArray(rb.lo.txn) ? rb.lo.txn : [];
    if (tx && rb.lo.txn.includes(tx)) return; if (tx) { rb.lo.txn.push(tx); rb.lo.txn = rb.lo.txn.slice(-50) }
    rb.lo.iap[id] = (rb.lo.iap[id] | 0) + 1; if (p.weekly) rb.lo.buy['w_' + id] = weekKey();
    const items = grant(p.g, 'iap'); X.track('iap_purchase', { product: id }); reveal(p.n, items);
  }
  // a purchase paid with stargold or Nova
  function pay(c) { if ((c.cr && rb.bit < c.cr) || (c.q && rb.q < c.q)) return false; if (c.cr) rb.bit -= c.cr; if (c.q) rb.q -= c.q; return true }
  function short(c) { return c.q && rb.q < c.q ? 'You need ' + (c.q - rb.q) + ' more Nova.' : 'You need ' + fmt(c.cr - rb.bit) + ' more stargold.' }
  const enBuys = () => { const b = rb.lo.buy; return b.end === dayNow() ? b.enn | 0 : 0 };
  function buySoft(kind, k) {
    const S = ECON.shop; let c, g, n;
    if (kind === 'chest') { c = S.chest[k]; g = { chest: k }; n = X.chestName(k) }
    else if (kind === 'energy') { const i = enBuys(); if (i >= S.energy.q.length) { X.toast('Energy', '#ffc84a', 'Three refills a day. More tomorrow.', 1); return }; c = { q: S.energy.q[i] }; g = { en: S.energy.n }; n = 'Energy refill' }
    else if (kind === 'ship') { c = { q: S.ships[k] }; n = shipN(k) }
    else if (kind === 'paint') { c = { q: S.paints[k] }; g = { skin: k }; n = X.skinName(k) + ' paint' }
    else if (kind === 'free') { if (rb.lo.buy.free === dayNow()) return; rb.lo.buy.free = dayNow(); const items = grant({ chest: 'common' }, 'shop_free'); X.track('shop_free', {}); reveal('Free daily supply', items, 1); return }
    if (!c) return;
    if (!pay(c)) { X.msg('<h2 class="st">Not enough yet</h2><p>' + short(c) + (c.q ? ' Tasks, the reward tracks and weekly ranks pay them, and every ' + ECON.rocksPerQ + ' rocks you break hide one.' : '') + '</p>', (c.q ? '<button class="btn go" data-a="lo-packs">See Nova packs</button>' : '') + '<button class="btn' + (c.q ? '' : ' go') + '" data-a="lo-shop">Back</button>'); return }
    if (kind === 'energy') { rb.lo.buy.end = dayNow(); rb.lo.buy.enn = enBuys() + 1 }
    let items;
    if (kind === 'ship') { const b = rb.base; if (!b.ships.includes(k)) b.ships.push(k); X.persist(); items = [['art/ships/ship-' + k + '.webp', shipN(k)]] }
    else items = grant(g, 'shop');
    X.track('shop_buy', { kind, item: k || kind, q: c.q || 0, cr: c.cr || 0 }); X.persist(); X.renderTop();
    if (kind === 'chest') { renderShop(); X.toast(n, '#ffc84a', 'Bought. Open it now or later under Tasks.', 1); openChestNow(); return }
    reveal(n, items, 1);
  }
  const shipN = k => { const s = X.BASE && X.BASE.SHIPS.find(x => x.k === k); return s ? s.n : k };
  function reveal(title, items, soft) {
    X.msg('<h2 class="st">' + esc(title) + '</h2>' + gotHTML(items), '<button class="btn go" data-a="lo-shop">Done</button>');
    X.sfx(880, .3, 'triangle', .06, 1320); if (!soft) X.sfx(1320, .4, 'sine', .05);
  }
  function openChestNow() { X.openChests() }
  function shopSection(id, title, body, note) { return '<section class="lo-sec" id="' + id + '" aria-labelledby="' + id + 'H"><h3 id="' + id + 'H">' + title + '</h3>' + (note ? '<p class="lo-sub">' + note + '</p>' : '') + body + '</section>' }
  // v5r7: paint shows as a paint tin with a nebula swirl (the skiff picture was too small to read in a chip)
  // v5r9: the paint reward is a swatch of the painted skiff (top-down, in the paint's colours), not a tin
  // v5r10: the paint chip is the paint itself: a round sample in the skiff's body colours with its trim as a stripe
  // v5r12: a real swatch: a fanned paint-chip deck in the paint's own three colours (trim, hull, shade), each chip with its ink edge
  function paintSwatch(id) { const c = (X.skinCol && X.skinCol(id)) || ['#ff9ad8', '#8a4a9a', '#2a1238'];
    const chip = (rot, fill) => '<g transform="rotate(' + rot + ' 14 25)"><rect x="9.5" y="3" width="9" height="21" rx="2.2" fill="' + fill + '" stroke="#070b18" stroke-width="1.6"/><rect x="11" y="18.5" width="6" height="3.6" rx="1" fill="#f2ecdf" stroke="#070b18" stroke-width="1"/></g>';
    return '<svg class="lo-pico" viewBox="0 0 28 28" width="28" height="28" aria-hidden="true">' + chip(-28, c[2]) + chip(0, c[1]) + chip(28, c[0]) + '<circle cx="14" cy="25" r="1.6" fill="#c9d2e8" stroke="#070b18" stroke-width="1"/></svg>' }
  const PAINTICO = '<svg class="lo-pico" viewBox="0 0 28 28" width="26" height="26" aria-hidden="true"><defs><linearGradient id="lpg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff7ac0"/><stop offset=".5" stop-color="#8a6aff"/><stop offset="1" stop-color="#4fd6c8"/></linearGradient></defs><path d="M6 10h16v12a3 3 0 0 1-3 3H9a3 3 0 0 1-3-3z" fill="#c9d2e8" stroke="#070b18" stroke-width="1.6"/><ellipse cx="14" cy="10" rx="8" ry="3" fill="url(#lpg)" stroke="#070b18" stroke-width="1.6"/><path d="M19 11c0 3 2 3 2 6" stroke="url(#lpg)" stroke-width="2.6" stroke-linecap="round" fill="none"/><path d="M9 15h6" stroke="#8a96b8" stroke-width="1.4" stroke-linecap="round"/></svg>';
  const priceBtn = (attr, c, label) => '<button class="btn lo-price ' + (c.q ? 'lo-violet' : c.cr ? 'go' : 'go') + '" ' + attr + ' aria-label="' + esc(label) + '">' + (c.q ? '<img src="art/icons/cur-nova.webp" alt="">' + c.q : c.cr ? '<img src="art/icons/cur-stargold.webp" alt="">' + fmt(c.cr) : 'Free') + '</button>';
  function renderShop(focusSel) {
    const el = $('loShopB'); if (!el) return; const S = ECON.shop, h = [];
    // offers
    const offers = PRODUCTS.filter(p => (p.once || p.weekly) && prodOk(p) && OPEN.offers());
    if (offers.length) h.push(shopSection('loOff', 'Offers', offers.map(p => '<article class="lo-offer' + (p.once ? ' star' : ' wk') + '">' + (p.once ? '<span class="lo-rib">Best value</span>' : '') + '<div class="lo-oart" aria-hidden="true"><img class="c" src="' + (p.once ? 'art/chests/shop-starter.webp' : 'art/chests/shop-weekly.webp') + '" alt=""></div><div class="lo-otx"><h4>' + p.n + '</h4><p class="lo-tag">' + (p.once ? p.why : 'New every Monday</p><p class="lo-tag"><span class="lo-tchip"><svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5"/><path d="M8 4.5V8l2.5 1.5"/></svg>Ends in ' + span(msToMonday()) + '</span>') + '</p>' + '</div><div class="lo-rcs">' + rewardChips(p.g) + '</div>' + '<button class="btn go lo-usd" data-iap="' + p.id + '">' + priceOf(p) + '</button></article>').join('')));
    // daily
    const free = rb.lo.buy.free !== dayNow(), en = enBuys(), enC = S.energy.q[en];
    h.push(shopSection('loDay', 'Daily', '<div class="lo-grid2"><article class="lo-card rar-common' + (free ? ' lo-hot' : '') + '"><img src="art/chests/chest-common.webp" alt=""><h4>Free supply</h4><p>One supply chest a day</p>' + (free ? '<button class="btn go" data-buy="free">Claim</button>' : '<span class="lo-done">Back in ' + span(msToMidnight()) + '</span>') + '</article>' +
      '<article class="lo-card rar-energy"><img src="art/base/icon-energy.webp" alt=""><h4>+' + S.energy.n + ' energy</h4><p>' + (S.energy.q.length - en) + ' of ' + S.energy.q.length + ' left today</p>' + (enC ? priceBtn('data-buy="energy"', { q: enC }, 'Buy 20 energy for ' + (+enC).toLocaleString('en') + ' Nova') : '<span class="lo-done">More tomorrow</span>') + '</article></div>'));
    // chests
    h.push(shopSection('loCh', 'Chests', '<div class="lo-grid3">' + ['common', 'rare', 'epic'].map(k => '<article class="lo-card ch rar-' + k + ' ' + k + '"><img src="art/chests/chest-' + k + '.webp" alt=""><h4>' + X.chestName(k) + '</h4>' + priceBtn('data-buy="chest" data-k="' + k + '"', S.chest[k], 'Buy a ' + X.chestName(k).toLowerCase() + ' for ' + (S.chest[k].q ? S.chest[k].q + ' Nova' : S.chest[k].cr + ' stargold')) + '</article>').join('') + '</div>' +
      '<div class="lo-bundles">' + PRODUCTS.filter(p => /^rb\.chest/.test(p.id)).map(p => '<button class="lo-bundle" data-iap="' + p.id + '"><img src="art/chests/chest-' + Object.keys(p.g.chest)[0] + '.webp" alt=""><span><b>' + p.n + '</b><small>Bundle</small></span><em>' + priceOf(p) + '</em></button>').join('') + '</div>' +
      '<button class="lo-link" data-odds>What chests hold</button>'));
    // ships and paints
    const own = (rb.base && rb.base.ships) || [], ships = Object.keys(S.ships).filter(k => !own.includes(k));
    const paints = Object.keys(S.paints).filter(k => S.paints[k] > 0 && !rb.skins.includes(k));
    if (ships.length || paints.length) h.push(shopSection('loShip', 'Ships and paint', '<div class="lo-grid2">' + ships.map(k => { const s = X.BASE.SHIPS.find(x => x.k === k); return '<article class="lo-card ship"><img src="art/ships/ship-' + k + '.webp" alt=""><h4>' + s.n + '</h4><p>' + esc(s.d) + '</p>' + priceBtn('data-buy="ship" data-k="' + k + '"', { q: S.ships[k] }, 'Buy the ' + s.n.toLowerCase() + ' for ' + (+S.ships[k]).toLocaleString('en') + ' Nova') + '</article>' }).join('') +
      paints.map(k => '<article class="lo-card paint"><canvas width="160" height="44" data-skin="' + k + '" aria-hidden="true"></canvas><h4>' + X.skinName(k) + '</h4><p>Paint for every ship</p>' + priceBtn('data-buy="paint" data-k="' + k + '"', { q: S.paints[k] }, 'Buy ' + X.skinName(k) + ' paint for ' + (+S.paints[k]).toLocaleString('en') + ' Nova') + '</article>').join('') + '</div>', ships.length ? 'Ships here skip the hangar build. You can still build them at the station with station parts.' : ''));
    // Nova packs
    h.push(shopSection('loPacks', 'Nova', '<div class="lo-grid3 packs">' + PRODUCTS.filter(p => p.pack).map(p => '<button class="lo-pack" data-iap="' + p.id + '">' + (p.tag ? '<span class="lo-flag">' + p.tag + '</span>' : '') + '<span class="lo-pile p' + p.pack + '" aria-hidden="true">' + '<img src="art/icons/cur-nova.webp" alt="">'.repeat(Math.min(4, Math.ceil(p.pack / 1.5))) + '</span><b>' + fmt(p.g.q) + '</b>' + (p.bonus ? '<small>' + p.bonus + ' extra</small>' : '<small>' + p.n + '</small>') + '<em>' + priceOf(p) + '</em></button>').join('') + '</div>',
      iapOn() ? '' : WEBONLY.packs));
    h.push('<p class="lo-foot">Prices in US dollars before tax. Your store shows the price in your currency. ' + (window.RB_IAP && window.RB_IAP.restore ? '<button class="lo-link" data-restore>Restore purchases</button>' : '') + '</p>');
    el.innerHTML = h.join('');
    el.querySelectorAll('canvas[data-skin]').forEach(c => X.drawPaint && X.drawPaint(c, c.dataset.skin));
    $('loShopBal').innerHTML = balHTML();
    if (focusSel) { const f = el.querySelector(focusSel) || $(focusSel.replace(/^#/, '')); if (f) f.scrollIntoView({ block: 'start', behavior: X.RM() ? 'auto' : 'smooth' }) }
  }
  const balHTML = () => '<span class="lo-bal"><img src="art/icons/cur-stargold.webp" alt="">' + fmt(rb.bit) + '<i class="sr"> stargold</i></span><span class="lo-bal q"><img src="art/icons/cur-nova.webp" alt="">' + fmt(rb.q) + '<i class="sr"> Nova</i></span>';
  function oddsSheet() {
    X.msg('<h2 class="st">What chests hold</h2><div class="lo-odds"><table><thead><tr><th scope="col">Chest</th><th scope="col">Always</th><th scope="col">Sometimes</th></tr></thead><tbody>' +
      '<tr><th scope="row">Supply</th><td>140–220 stargold, 2–4 upgrade parts</td><td>–</td></tr>' +
      '<tr><th scope="row">Rare</th><td>360–480 stargold, 6–9 upgrade parts</td><td>–</td></tr>' +
      '<tr><th scope="row">Epic</th><td>980 stargold, 15–20 upgrade parts</td><td>–</td></tr></tbody></table></div><p class="lo-sub">Parts lean towards the directions you build most. Every chest pays out in full; nothing is left to chance but which kinds.</p>', '<button class="btn go" data-a="lo-shop">Back to the shop</button>');
  }

  // ================= leaderboards: a small JSON API, local bests when it is out of reach =================
  const API = (window.RB_API || '') + '/api/lb/';
  let PID = ''; try { PID = localStorage.getItem('riftdash_pid') || ''; if (!/^p_[a-z0-9]{8,32}$/.test(PID)) { PID = 'p_' + Array.from(crypto.getRandomValues(new Uint8Array(12)), b => (b % 36).toString(36)).join(''); localStorage.setItem('riftdash_pid', PID) } } catch (e) { PID = 'p_' + Math.random().toString(36).slice(2, 14).padEnd(10, '0') }
  const pName = () => rb.lo.name || 'Spark';   // v5r12: the pilot's own name (Spark) until they choose one, never a number
  const myAva = () => { const im = document.querySelector('#profB img'); return '<img class="av" src="' + (im ? im.getAttribute('src') : 'art/spark.webp') + '" alt="">' };
  const clock = s => { s = Math.max(0, s); const m = Math.floor(s / 60), r = s - m * 60; return m + ':' + (r < 10 ? '0' : '') + (s < 60 ? r.toFixed(1) : Math.floor(r)) };
  async function call(path, opt) {
    const c = new AbortController(), to = setTimeout(() => c.abort(), 4000);
    try { const r = await fetch(API + path, Object.assign({ signal: c.signal, headers: { 'content-type': 'application/json' } }, opt || {})); clearTimeout(to); const j = await r.json().catch(() => null); return { ok: r.ok, status: r.status, j } }
    catch (e) { clearTimeout(to); return { ok: false, status: 0, j: null } }
  }
  let lbOnline = null;
  async function lbPost(board, s, m) {
    const body = { id: PID, name: pName(), s, m: m || {} }, r = await call(board, { method: 'POST', body: JSON.stringify(body) });
    if (!r.ok && r.status !== 400 && r.status !== 422) { lbOnline = r.status === 429 ? lbOnline : false; rb.lo.lbq = rb.lo.lbq.filter(x => x.b !== board).concat([{ b: board, s, m: m || {} }]).slice(-20); X.persist(); return null }
    lbOnline = true; return r.ok ? r.j : null;
  }
  async function lbFlush() { const q = rb.lo.lbq.splice(0); X.persist(); for (const x of q) await lbPost(x.b, x.s, x.m) }
  async function lbGet(board, week) { const r = await call(board + '?id=' + encodeURIComponent(PID) + (week ? '&week=' + week : '')); lbOnline = !!r.ok; return r.ok ? r.j : null }
  const lastWeek = () => { const t = new Date(weekKey() + 'T12:00'); t.setDate(t.getDate() - 7); return t.toLocaleDateString('sv') };
  // league medals by rank: Nova for #1, gold for the top 3, silver for the top 10, bronze for the top 25
  const medal = r => r === 1 ? 'art/icons/league-nova.webp' : r <= 3 ? 'art/icons/league-gold.webp' : r <= 10 ? 'art/icons/league-silver.webp' : r <= 25 ? 'art/icons/league-bronze.webp' : '';
  const lbReward = rank => (ECON.lb.find(([r]) => r == null || rank <= r) || [0, 0])[1];
  // server weeks are UTC Mondays; the local key is close enough to ask for "last week", and the server answers with its own key
  async function lbClaimCheck() {
    const w = lastWeek(); if (!rb.lo.sw[w] || rb.lo.lbc[w]) return null;
    const j = await lbGet('surv', w); if (!j || !j.me) return null; rb.lo.lbw = { w, rank: j.me.rank, n: j.n, q: j.me.reward || lbReward(j.me.rank) }; X.persist(); return rb.lo.lbw;
  }
  function lbClaim() { const c = rb.lo.lbw; if (!c || rb.lo.lbc[c.w]) return; rb.lo.lbc[c.w] = 1; rb.q += c.q; X.track('lb_reward', { rank: c.rank, q: c.q }); X.persist(); X.renderTop(); reveal('Week ' + c.w + ': #' + c.rank, [['art/icons/cur-nova.webp', c.q + ' Nova']]); }

  // ================= survival: endless rising rows; score = seconds survived =================
  const survRuns = () => { const s = rb.lo.sr; return s && s.d === dayNow() ? s.n | 0 : 0 };
  function survStart() { if (!OPEN.surv()) return; X.initAudio(); survOn = 1; X.track('surv_start', { runs: survRuns() }); X.newGame('surv', 0) }
  function survEnd(G, quiet) {
    survOn = 0; const t = Math.round(G.t * 100) / 100, n = survRuns() + 1, E = ECON.surv; rb.lo.sr = { d: dayNow(), n };
    const pay = Math.round(t * (n <= E.payRuns ? E.perSec[0] : E.perSec[1])); rb.bit += pay; G.loot.bit += 0;
    const best = rb.lo.sbest || 0, wk = weekKey(), wb = (rb.lo.swb && rb.lo.swb.w === wk) ? rb.lo.swb.s : 0, first = !rb.lo.sq;
    if (first && t >= 30) { rb.lo.sq = 1; rb.q += E.firstQ }
    if (t > best) rb.lo.sbest = t; if (t > wb) rb.lo.swb = { w: wk, s: t };
    bump('surv', Math.floor(t), 1); X.track('surv_end', { secs: Math.round(t), run: n, quit: quiet ? 1 : 0 });
    if (t >= 5) { rb.lo.sw[wk] = 1; const ks = Object.keys(rb.lo.sw).sort(); while (ks.length > 8) delete rb.lo.sw[ks.shift()] }
    X.persist();
    const post = t > wb && t >= 5 ? lbPost('surv', t, { rocks: G.rocksN | 0 }) : Promise.resolve(null);
    if (quiet) return;
    X.msg('<h2 class="st">You held ' + clock(t) + '</h2><div class="lo-sres"><div><small>This run</small><b>' + clock(t) + '</b></div><div><small>Best</small><b>' + clock(Math.max(best, t)) + '</b></div><div><small id="loRankL">Week best</small><b id="loRank">' + clock(Math.max(wb, t)) + '</b></div></div>' +
      (t > best && best > 0 ? '<p class="lo-new">New best, ' + clock(t - best) + ' longer.</p>' : '') +
      '<div class="lo-rcs" style="justify-content:center;margin:0 0 8px">' + rewardChips({ cr: pay, q: first && t >= 30 ? E.firstQ : 0 }).replace(/(<img[^>]*>)/g, '$1+') + '</div>' +
      '<p class="lo-sub">' + (n < E.payRuns ? 'Full pay for ' + (E.payRuns - n) + ' more run' + (E.payRuns - n > 1 ? 's' : '') + ' today.' : n === E.payRuns ? 'That was today’s last full-pay run. Ranks still count every run.' : 'Ranks count every run. Full pay is back tomorrow.') + '</p>',
      '<button class="btn go" data-a="lo-survgo">Again</button><button class="btn" data-a="lo-surv">Ranks</button><button class="btn" data-a="menu">Menu</button>');
    post.then(j => { const el = $('loRank'); if (!el || !j || !j.rank) return; el.textContent = '#' + j.rank; $('loRankL').textContent = 'Week rank' });
  }

  // ================= screens: Rewards, Shop, Survival (layers made here, shown with X.show) =================
  const CSS = `
/* v5r3: track numbers sit under the bar, never under a chest; stacked chests keep their own column; short no-wrap timers */
.lo-track header{flex-wrap:wrap;row-gap:2px}.lo-track header small{white-space:nowrap}.lo-track h3 .lo-pt{white-space:nowrap}

.lo.layer.page{z-index:4;padding-top:max(8px,env(safe-area-inset-top))}
.lo .pin{width:min(600px,100%);display:flex;flex-direction:column;gap:10px;padding-bottom:16px}
.lo-hd{position:sticky;top:-8px;z-index:2;display:grid;grid-template-columns:44px 1fr 44px;align-items:center;gap:8px;min-height:56px;margin:-8px -16px 0;padding:8px 16px 10px;background:#152152;box-shadow:0 8px 14px -8px #000c,0 1px 0 #ffffff14}
.lo-hd h2.st{margin:0;font:800 26px/1.1 var(--ui);color:#fff;text-shadow:0 3px 0 var(--ink);text-align:center}
.lo-hd .x{position:static;width:44px;min-height:44px;padding:0}
.lo-hd .lo-bals{grid-column:1/-1;display:flex;justify-content:center;gap:8px}
.lo-bal{display:inline-flex;align-items:center;gap:4px;height:34px;padding:0 12px 0 4px;border-radius:17px;background:#070b18cc;border:2px solid var(--ink);box-shadow:inset 0 0 0 1px #ffffff1a;font:800 14px var(--ui);color:#fff;font-variant-numeric:tabular-nums}
.lo-bal img{width:28px;height:28px;margin:-4px 0}
.lo-sub{margin:0;font:600 13px/1.45 var(--ui);color:var(--muted)}
.lo-sec{display:grid;gap:8px}.lo-sec>h3{margin:8px 0 0;font:800 18px var(--ui);color:#fff;text-shadow:0 2px 0 var(--ink)}
.lo-card,.lo-task,.lo-track,.lo-offer,.lo-dir,.lo-hero,.lo-rows,.lo-drop{background:linear-gradient(180deg,#24356e,#1a2547);border:2px solid var(--ink);border-radius:18px;box-shadow:0 4px 0 var(--ink)}
/* tasks */
.lo-task{display:grid;grid-template-columns:48px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 10px 10px 8px}
.lo-task>img{width:48px;height:48px;object-fit:contain;filter:drop-shadow(0 2px 0 var(--ink))}
.lo-task b{display:block;font:800 15px/1.25 var(--ui);color:#fff}
.lo-task .lo-bar{margin-top:6px}
.lo-task small{display:block;font:700 12px var(--ui);color:var(--muted);margin-top:3px}
.lo-task.done{background:linear-gradient(180deg,#1f5a64,#173a4a);box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #4fd6c8}
.lo-task.got{opacity:.62}.lo-task .lo-ok{font:800 13px var(--ui);color:#9ff7ec;padding:0 8px}
.lo-task .btn{min-height:44px;padding:0 14px;font-size:14px}
/* v5r8: the points chip sits on the right of the title row and never wraps; Go is a brighter secondary button */
.lo-task .lo-tt{display:flex;align-items:flex-start;gap:8px}.lo-task .lo-tt b{flex:1;min-width:0}
#loRew{padding-bottom:calc(20px + env(safe-area-inset-bottom))}.lo-drop b{white-space:nowrap}.lo-chrow .lo-chs img{width:42px;height:42px}.lo-chrow .lo-chs span+span{margin-left:-18px}.lo-chrow{gap:8px}#loRew .lo-task{padding:15px 10px 15px 8px}#loRew .lo-task>img{width:54px;height:54px}#loRew .lo-task{grid-template-columns:54px minmax(0,1fr) auto}   /* v5r12: no tab bar under Tasks: less dead space at the bottom, roomier task rows */.lo-task .lo-tt .lo-pts{flex:none;margin:1px 0 0;vertical-align:0;white-space:nowrap}
.lo-task .btn[data-go]{background:#1a2547;color:#dfe6ff;border-color:var(--ink);box-shadow:0 3px 0 var(--ink),inset 0 0 0 2px #7f95d066}   /* v5r9: Go is secondary; orange is only for Claim */
.lo-pts{display:inline-flex;align-items:center;gap:3px;margin-left:6px;padding:1px 7px;border-radius:8px;background:#070b18;color:#ffc84a;font:800 11.5px var(--ui);vertical-align:2px}
.lo-bar{display:block;height:12px;border-radius:7px;background:#070b18;border:2px solid var(--ink);overflow:hidden;position:relative}
.lo-bar i{display:block;height:100%;background:linear-gradient(180deg,#9ff7ec,#3fc4b6);border-radius:5px;min-width:0}
/* the track: a bar with chests along it */
.lo-track{padding:12px 14px 14px}
.lo-track header{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.lo-track h3{margin:0;font:800 17px var(--ui);color:#fff}.lo-track header small{font:700 12.5px var(--ui);color:var(--muted)}
.lo-pt{font:800 15px var(--ui);color:#ffc84a;font-variant-numeric:tabular-nums}
.lo-road{position:relative;margin:30px 6px 4px;height:14px}
.lo-road .lo-bar{height:14px}
.lo-road .lo-bar i{background:linear-gradient(180deg,#ffe08a,#ffb13b)}
.lo-node{position:absolute;top:50%;transform:translate(-50%,-62%);display:grid;justify-items:center;gap:0;background:none;border:0;padding:0;cursor:pointer;color:#fff;min-width:48px;min-height:48px}
.lo-node img{width:48px;height:48px;object-fit:contain;filter:drop-shadow(0 3px 0 var(--ink))}
.lo-node .lo-np{font:800 11px var(--ui);padding:0 6px;border-radius:7px;background:#070b18;color:#c3cbea;margin-top:-6px}
.lo-node.rdy img{animation:loBob 1.4s ease-in-out infinite}.lo-node.rdy .lo-np{background:#ffc84a;color:#2a1204}
.lo-node.lo-goal:not(.got) img{filter:drop-shadow(0 3px 0 var(--ink)) drop-shadow(0 0 10px #ffc84a99)}.lo-node.got img{filter:grayscale(.8) brightness(.6) drop-shadow(0 3px 0 var(--ink))}.lo-node.got .lo-np{background:#4fd6c8;color:#04211e}
.lo-node .lo-qn{position:absolute;right:-2px;top:-4px;display:inline-flex;align-items:center;gap:1px;padding:0 5px 0 1px;border-radius:9px;background:#2a0f6a;border:2px solid var(--ink);font:800 11px/16px var(--ui);color:#fff}.lo-node .lo-qn img{width:16px;height:16px;animation:none;filter:none}
@keyframes loBob{50%{transform:translateY(-5px) rotate(-4deg)}}
.lo-ms{display:grid;gap:8px;margin-top:10px}
.lo-m{display:grid;grid-template-columns:56px minmax(0,1fr) auto;align-items:center;gap:10px;padding:8px 10px;border-radius:14px;background:#0b1326;border:2px solid var(--ink)}
.lo-m>b{font:800 16px var(--ui);color:#ffc84a;text-align:center;font-variant-numeric:tabular-nums}.lo-m.got{opacity:.6}.lo-m.rdy{box-shadow:inset 0 0 0 2px #ffc84a}
.lo-m .btn{min-height:44px;padding:0 14px;font-size:14px}.lo-m .lo-ok{font:800 13px var(--ui);color:#9ff7ec}
.lo-rcs{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center}
.lo-rc{display:inline-flex;align-items:center;gap:2px;font:800 14px var(--ui);color:#fff;font-variant-numeric:tabular-nums}.lo-rc img{width:30px;height:30px;object-fit:contain;filter:drop-shadow(0 2px 0 var(--ink))}
/* chests row + supply drop */
.lo-drop{display:grid;grid-template-columns:72px minmax(0,1fr) auto;align-items:center;gap:10px;padding:10px 12px}
.lo-drop img{width:72px;height:72px;object-fit:contain;filter:drop-shadow(0 4px 0 var(--ink))}
.lo-drop b{display:block;font:800 16px var(--ui);color:#fff}.lo-drop small{display:block;font:700 12.5px var(--ui);color:var(--muted)}
.lo-drop.lo-hot{background:linear-gradient(180deg,#4a3a12,#2a2210);box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #ffc84a}
.lo-drop .btn{min-height:48px;padding:0 16px}
.lo-delta .lo-was{opacity:.7;font-weight:700}.lo-delta b{color:#fff;font-weight:800}.lo-delta .lo-v{white-space:nowrap}.lo-delta small{display:block;font:700 12.5px var(--ui);color:var(--muted)}
.lo-drop:not(.lo-chrow){grid-template-columns:100px minmax(0,1fr) auto;padding:6px 12px 6px 6px}.lo-drop:not(.lo-chrow)>img{width:96px;height:96px;margin:-10px 0;transform:scale(1.6);filter:drop-shadow(0 2px 0 var(--ink)) drop-shadow(0 0 10px #ffc84a66)}.lo-drop:not(.lo-chrow) b{font-size:18px}
.lo-chs{display:flex;gap:8px;align-items:center}.lo-chs span{position:relative;display:inline-block}.lo-chs img{width:48px;height:48px}
.lo-chs b{position:absolute;right:-6px;top:-6px;min-width:22px;height:22px;border-radius:11px;background:var(--red);border:2px solid var(--ink);font:800 12px/18px var(--ui);color:#fff;text-align:center}
/* upgrade directions */
.lo-dirs{display:grid;gap:10px}
.lo-dir{display:grid;grid-template-columns:76px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px;border-left:6px solid var(--dc)}
.lo-dir.ultra{background:linear-gradient(180deg,#3a2378,#22174a);box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #b48cff}
.lo-dico{position:relative;width:76px;height:76px;border-radius:16px;background:radial-gradient(circle at 50% 40%,color-mix(in srgb,var(--dc) 55%,#22305c),#0b1326 75%);border:2px solid var(--ink);display:grid;place-items:center}
.lo-dico img{width:66px;height:66px;object-fit:contain;filter:drop-shadow(0 3px 0 var(--ink))}
.lo-dico b{position:absolute;left:50%;bottom:-10px;transform:translateX(-50%);min-width:30px;height:24px;padding:0 6px;border-radius:12px;background:linear-gradient(180deg,#ffe08a,#ffb13b);border:2px solid var(--ink);font:800 13px/20px var(--ui);color:#2a1204;text-align:center}
.lo-dir.ultra .lo-dico b{background:linear-gradient(180deg,#e2ccff,#9a6cff);color:#1c0850}
.lo-dtx h3{margin:0;font:800 17px/1.2 var(--ui);color:#fff}.lo-dtx h3 em{font-style:normal;font:800 11px var(--ui);padding:1px 7px;border-radius:7px;background:#b48cff;color:#1c0850;vertical-align:2px}
.lo-dtx p{margin:2px 0 0;font:600 13px/1.35 var(--ui);color:#d7defa}.lo-dtx .lo-next{color:var(--muted);font-size:12px}
.lo-dtx .lo-bar{height:10px;margin-top:6px}.lo-dtx .lo-bar i{background:linear-gradient(180deg,#ffe08a,#ffb13b)}.lo-dir.ultra .lo-bar i{background:linear-gradient(180deg,#e2ccff,#9a6cff)}
.lo-cost{display:flex;flex-wrap:wrap;gap:2px 10px;margin-top:6px;font:800 13px var(--ui);color:#fff;font-variant-numeric:tabular-nums}.lo-cost span{display:inline-flex;align-items:center;gap:3px}.lo-cost img{width:22px;height:22px}.lo-cost .no{color:#ff8a9c}
.lo-upb{min-height:48px;padding:0 14px;font-size:14px}.lo-upb[aria-disabled=true]{filter:saturate(.3) brightness(.85)}
.lo-max{font:800 13px var(--ui);color:#9ff7ec;padding:0 6px}
/* v5r7 workshop: stat bar with the next level lit; the level badge sits on the icon's corner, clear of the art; unaffordable is plain grey */
.lo-segs{display:flex;gap:3px;margin:6px 0 2px;max-width:180px}.lo-segs i{flex:1;height:9px;border-radius:3px;background:#0b1326;box-shadow:inset 0 0 0 1.5px var(--ink)}
.lo-segs i.on{background:linear-gradient(180deg,color-mix(in srgb,var(--dc) 75%,#fff),var(--dc));box-shadow:inset 0 0 0 1.5px var(--ink)}.lo-segs i.nx{box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--dc) 70%,#fff)}
.lo-delta .lo-v b{font-size:17px}
.lo-sbar{position:relative;display:block;height:12px;margin:5px 0 2px;border-radius:6px;background:#0b1326;box-shadow:inset 0 0 0 1.5px var(--ink),inset 0 2px 3px #0008;overflow:hidden;max-width:180px}
.lo-sbar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px 0 0 6px;background:linear-gradient(180deg,color-mix(in srgb,var(--dc) 80%,#fff),var(--dc))}
.lo-sbar b{position:absolute;top:0;bottom:0;background:repeating-linear-gradient(135deg,#fff8,#fff8 3px,#fff3 3px,#fff3 6px);box-shadow:0 0 8px #fff8}
.lo-dico b{left:auto;right:-8px;top:-8px;bottom:auto;transform:none;min-width:26px;height:22px;font-size:12px;line-height:18px}
.lo-upb{display:inline-flex;align-items:center;justify-content:center;gap:5px;font-variant-numeric:tabular-nums}.lo-upb img{width:24px;height:24px;flex:none}.lo-upb[aria-disabled=true] img{filter:grayscale(1) brightness(.85)}
.lo-segw{display:flex;flex-direction:column;align-items:flex-start;gap:1px}.lo-segw .lo-segs{width:110px;margin:6px 0 0}.lo-segw small{flex:none;font:600 11.5px var(--ui);color:#9aa6c8;white-space:nowrap}
/* v5r11: out of reach keeps the button's colour; only the price turns red-orange (on a dark backing, so it still reads) */
.lo-upb[aria-disabled=true]{filter:none}.lo-upb[aria-disabled=true] img{filter:none}.lo-upb .lo-no{font:inherit;color:#ff6a3d;background:#1a0b06e0;padding:1px 7px 2px;border-radius:8px;text-shadow:none}
.lo-dir.no{filter:none}.lo-dir.no .lo-dico{filter:saturate(.4) brightness(.85)}
.lo-dir.lo-pop{animation:loPop .45s var(--ease)}@keyframes loPop{40%{transform:scale(1.03)}}
.lo-part{flex:none;display:inline-grid;place-items:center;width:var(--sz);height:var(--sz);border-radius:30%;background:radial-gradient(circle at 50% 35%,color-mix(in srgb,var(--pc) 70%,#fff),color-mix(in srgb,var(--pc) 60%,#0b1326));border:2px solid var(--ink);overflow:hidden;vertical-align:middle}
.lo-part img{width:118%;height:118%;object-fit:contain}.lo-part svg{width:92%;height:92%}
.lo-violet{color:#fff;background:linear-gradient(180deg,#b48cff,#7a4cf0);border-color:var(--ink);box-shadow:var(--lip),inset 0 2px 0 #ffffff70,inset 0 -3px 0 #4a22b8}.lo-violet:hover{background:linear-gradient(180deg,#c4a2ff,#8a5cff)}
/* shop */
.lo-grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.lo-grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.lo-card{display:grid;justify-items:center;align-content:start;gap:4px;padding:10px 8px 12px;text-align:center}
.lo-card>img{width:72px;height:72px;object-fit:contain;filter:drop-shadow(0 4px 0 var(--ink))}.lo-card.ship>img{width:100%;height:84px}
.lo-card h4{margin:0;font:800 14px/1.2 var(--ui);color:#fff}.lo-card p{margin:0;font:600 12px/1.35 var(--ui);color:var(--muted);flex:1}
.lo-card .btn{min-height:44px;width:100%;margin-top:auto;padding:0 8px;font-size:15px}.lo-card.lo-hot{box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #ffc84a}
.lo-card.ch.rare{background:linear-gradient(180deg,#24418a,#1a2b5c)}.lo-card.ch.epic{background:linear-gradient(180deg,#3a2378,#22174a)}
.lo-card canvas{width:100%;height:84px}
.lo-done{font:700 12px var(--ui);color:var(--muted);min-height:44px;display:grid;place-items:center}
.lo-price{gap:4px}.lo-price img{width:26px;height:26px;margin:-4px 0}
.lo-offer{display:grid;grid-template-columns:96px minmax(0,1fr);gap:4px 12px;align-items:center;padding:12px;background:linear-gradient(135deg,#4a2a9a,#22174a 60%,#1a2547);position:relative;overflow:hidden}
.lo-offer.star{background:linear-gradient(135deg,#ff9a3c,#c9541b 30%,#4a2a9a 75%)}
.lo-offer.wk{background:linear-gradient(135deg,#1d7aa0,#163e72 55%,#1a2547)}   /* v5r11: the weekly cache has its own colour and chest stack, apart from the starter pack */
.lo-oart{position:relative;width:96px;height:96px;grid-row:span 2}.lo-oart img{position:absolute;object-fit:contain;filter:drop-shadow(0 4px 0 var(--ink))}
.lo-oart .c{width:84px;height:84px;left:0;top:8px}.lo-oart .q{width:46px;height:46px;right:-6px;top:-4px}.lo-oart .s{width:58px;height:58px;right:-10px;bottom:-8px}
.lo-otx h4{margin:0;font:800 20px/1.1 var(--ui);color:#fff;text-shadow:0 2px 0 var(--ink)}.lo-tag{margin:2px 0 6px;font:700 12px var(--ui);color:#ffe0b8}
.lo-usd{grid-column:2;justify-self:start;min-height:48px;min-width:120px;font-size:18px}
.lo-bundles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.lo-bundle,.lo-pack{position:relative;cursor:pointer;color:#fff;border:2px solid var(--ink);border-radius:16px;box-shadow:0 4px 0 var(--ink);background:linear-gradient(180deg,#2b3c74,#22305c);font-family:var(--ui)}
.lo-bundle{display:grid;grid-template-columns:48px minmax(0,1fr) auto;align-items:center;gap:6px;padding:6px 10px 6px 6px;min-height:60px;text-align:left}
.lo-bundle img{width:48px;height:48px}.lo-bundle b{display:block;font:800 13px/1.2 var(--ui)}.lo-bundle small{font:700 11px var(--ui);color:var(--muted)}
.lo-bundle em,.lo-pack em{font-style:normal;font:800 14px var(--ui);padding:6px 10px;border-radius:12px;background:linear-gradient(180deg,#8ff36a,#3fbf2a);color:#062200;border:2px solid var(--ink);white-space:nowrap}
.lo-bundle:active,.lo-pack:active{transform:translateY(3px);box-shadow:0 1px 0 var(--ink)}
.lo-pack{display:grid;justify-items:center;gap:2px;padding:12px 6px 10px;background:linear-gradient(180deg,#3a2378,#22174a)}
.lo-pack b{font:800 18px var(--ui);color:#fff;text-shadow:0 2px 0 var(--ink);font-variant-numeric:tabular-nums}.lo-pack small{font:700 11px var(--ui);color:#d8c8ff;min-height:14px}
.lo-pack em{margin-top:4px;width:100%}
.lo-pile{position:relative;height:56px;width:72px;display:block}.lo-pile img{position:absolute;width:34px;height:34px;bottom:0;filter:drop-shadow(0 2px 0 var(--ink))}
.lo-pile img:nth-child(1){left:19px;width:40px;height:40px;bottom:6px}.lo-pile img:nth-child(2){left:0;transform:rotate(-20deg)}.lo-pile img:nth-child(3){right:0;transform:rotate(18deg)}.lo-pile img:nth-child(4){left:22px;bottom:-4px;width:30px;height:30px}
.lo-pile.p1 img:nth-child(1){width:46px;height:46px;left:13px}
.lo-flag{position:absolute;top:-10px;left:50%;transform:translateX(-50%);padding:1px 8px;border-radius:8px;background:var(--red);border:2px solid var(--ink);font:800 11px/16px var(--ui);color:#fff;white-space:nowrap;z-index:1}
.lo-link{background:none;border:0;color:#9ff7ec;font:700 13px var(--ui);text-decoration:underline;cursor:pointer;min-height:44px;padding:0 4px;justify-self:start}
.lo-foot{margin:4px 0 0;font:600 12px/1.45 var(--ui);color:var(--muted)}
.lo-odds{overflow-x:auto}.lo-odds table{width:100%;border-collapse:collapse;font:600 13px/1.4 var(--ui);text-align:left}.lo-odds th,.lo-odds td{padding:8px 6px;border-bottom:2px solid #070b1880;vertical-align:top}.lo-odds thead th{color:var(--muted);font-size:12px}.lo-odds tbody th{color:#fff}
.lo-got{list-style:none;margin:6px 0 10px;padding:0;display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
.lo-got li{display:grid;justify-items:center;gap:2px;width:96px;padding:8px 4px;border-radius:16px;background:linear-gradient(180deg,#2b3c74,#1a2547);border:2px solid var(--ink);box-shadow:0 4px 0 var(--ink);font:800 13px/1.2 var(--ui);color:#fff;animation:got .42s var(--ease) both;animation-delay:calc(.15s + var(--i)*.12s)}
.lo-got li img{width:48px;height:48px;object-fit:contain}
/* survival and ranks */
.lo-hero{position:relative;overflow:hidden;padding:16px;display:grid;gap:6px;background:radial-gradient(120% 90% at 85% 10%,#ff3b5c55,#0000 60%),linear-gradient(180deg,#2a2a6a,#1a2547)}
.lo-hero h3{margin:0;font:800 24px/1.1 var(--ui);color:#fff;text-shadow:0 3px 0 var(--ink)}.lo-hero p{margin:0;font:600 13.5px/1.45 var(--ui);color:#d7defa;max-width:calc(100% - 92px)}
.lo-hero .lo-hi{display:flex;gap:16px;margin:4px 0}.lo-hero .lo-hi div{display:grid}.lo-hero .lo-hi small{font:700 12px var(--ui);color:var(--muted)}.lo-hero .lo-hi b{font:800 26px var(--ui);color:#ffc84a;text-shadow:0 2px 0 var(--ink);font-variant-numeric:tabular-nums}
.lo-hero .btn.go{min-height:56px;font-size:18px;justify-self:start;padding:0 28px}
.lo-hero .lo-art{position:absolute;right:-22px;top:-18px;width:120px;opacity:.85;pointer-events:none;filter:drop-shadow(0 6px 0 var(--ink))}
.lo-rows{list-style:none;margin:0;padding:6px;display:grid;gap:4px}
.lo-rows li{display:grid;grid-template-columns:44px minmax(0,1fr) auto;align-items:center;gap:8px;min-height:44px;padding:4px 10px 4px 4px;border-radius:12px;background:#0b1326}
.lo-rows li.me{background:linear-gradient(180deg,#1f5a64,#173a4a);box-shadow:inset 0 0 0 2px #4fd6c8}
.lo-rows .rk{display:grid;place-items:center;width:36px;height:36px;border-radius:12px;background:#22305c;border:2px solid var(--ink);font:800 14px var(--ui);color:#fff;font-variant-numeric:tabular-nums}
.lo-rows li:nth-child(1) .rk{background:linear-gradient(180deg,#ffe08a,#ffb13b);color:#2a1204}.lo-rows li:nth-child(2) .rk{background:linear-gradient(180deg,#f4f7fb,#a8b4c8);color:#1b212b}.lo-rows li:nth-child(3) .rk{background:linear-gradient(180deg,#f0b080,#b8643e);color:#2a1204}
.lo-rows li.me .rk{background:#4fd6c8;color:#04211e}
.lo-rows .nm{font:700 14px var(--ui);color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.lo-rows .sc{font:800 15px var(--ui);color:#ffc84a;font-variant-numeric:tabular-nums}
.lo-rows .rk.md{background:none!important;border:0}.lo-rows .rk.md img{width:40px;height:40px;object-fit:contain}
.lo-si{width:22px;height:22px;object-fit:contain;margin:-4px 6px -5px 0;vertical-align:middle}.lo-ti{width:28px;height:28px;object-fit:contain;margin:-6px 8px -7px 0;vertical-align:middle}
.lo-rows li.empty{display:block;text-align:center;color:var(--muted);font:600 13px/1.5 var(--ui);padding:14px}
.lo-claim{display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 12px;border-radius:18px;border:2px solid var(--ink);box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #ffc84a;background:linear-gradient(180deg,#4a3a12,#2a2210)}
.lo-claim img{width:56px;height:56px}.lo-claim b{display:block;font:800 15px var(--ui);color:#fff}.lo-claim small{font:700 12.5px var(--ui);color:#ffe0b8}
.lo-tiers{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.lo-tiers div{display:grid;justify-items:center;padding:6px;border-radius:12px;background:#0b1326;border:2px solid var(--ink);font:800 12px var(--ui);color:var(--muted)}.lo-tiers b{display:inline-flex;align-items:center;gap:2px;color:#fff;font-size:14px}.lo-tiers img{width:22px;height:22px}
.lo-name{display:flex;align-items:center;justify-content:space-between;gap:10px;font:700 13.5px var(--ui);color:#d7defa}.lo-name b{color:#fff}
.lo-lvsel{display:flex;gap:6px;overflow-x:auto;padding:2px 2px 6px;scrollbar-width:thin}.lo-lvsel button{flex:none;min-width:48px;min-height:44px;border-radius:12px;border:2px solid var(--ink);background:linear-gradient(180deg,#2b3c74,#22305c);color:#fff;font:800 14px var(--ui);box-shadow:0 3px 0 var(--ink);cursor:pointer}
.lo-lvsel button[aria-pressed=true]{background:linear-gradient(180deg,#ffd27a,#ff9a3c);color:#2a1204}
.lo-off{margin:0;padding:8px 12px;border-radius:12px;background:#0b1326;border:2px dashed #34488c;font:600 13px/1.45 var(--ui);color:#c3cbea}
.lo-sres{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:6px 0 8px}.lo-sres div{display:grid;padding:8px 4px;border-radius:14px;background:#0b1326;border:2px solid var(--ink)}.lo-sres small{font:700 12px var(--ui);color:var(--muted)}.lo-sres b{font:800 20px var(--ui);color:#ffc84a;font-variant-numeric:tabular-nums}
.lo-new{margin:0 0 6px;font:800 14px var(--ui);color:#9ff7ec}
.lo-input{width:100%;min-height:48px;border-radius:12px;border:2px solid var(--ink);background:#0b1326;color:#fff;font:700 16px var(--ui);padding:0 12px}.lo-input:focus-visible{outline:3px solid #fff;outline-offset:2px}
.lo-err{min-height:1.3em;margin:4px 0 0;font:700 13px var(--ui);color:#ff8a9c}
.lo .lo-node:focus-visible,.lo .lo-bundle:focus-visible,.lo .lo-pack:focus-visible,.lo .lo-link:focus-visible,.lo-lvsel button:focus-visible{outline:3px solid #fff;outline-offset:3px}
.sb.lo-sb .ib{background:radial-gradient(circle at 50% 35%,#7a4cf0,#2a0f6a 72%)}.sb.lo-sb.surv .ib{background:radial-gradient(circle at 50% 35%,#ff6a7a,#5a1028 72%)}
.sb.lo-sb.tasks .ib{background:radial-gradient(circle at 50% 35%,#4fd6c8,#173a4a 72%)}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:inset(50%);white-space:nowrap}
@media (max-width:440px){.lo-bundles{grid-template-columns:1fr}}
@media (max-width:380px){.tb{gap:4px;padding-left:6px;padding-right:6px}.tb .cp{padding:0 7px 0 3px;font-size:12.5px;gap:3px}.tb .cp img{width:22px;height:22px}.tb .cp.en{padding-right:26px}.tb .cp .cv+.cv{margin-left:1px}.tb .cp.ic{width:40px;height:40px}#forge .seg .btn{font-size:12.5px;padding:0 2px}}
@media (max-height:700px){.side{gap:8px}.sb .ib{width:48px;height:48px;border-radius:15px}.sb .ib img{width:46px;height:46px}.sb .sl{font-size:11px}}
@media (max-width:380px){.lo-grid3{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.lo-card{padding:8px 4px 10px}.lo-card>img{width:56px;height:56px}.lo-dir{grid-template-columns:64px minmax(0,1fr);}.lo-dico{width:64px;height:64px}.lo-dico img{width:54px;height:54px}.lo-dir .lo-upb,.lo-dir .lo-max{grid-column:2;justify-self:start}.lo-bundles{grid-template-columns:1fr}}
@media (min-width:900px){.lo .pin{width:min(720px,100%)}.lo-dirs{grid-template-columns:1fr}}
/* v5r2: Tasks, Shop, Workshop and Survival polish */
.lo-pp{display:inline-flex;align-items:center;gap:6px}.lo-pbar{width:56px;height:8px;border-radius:4px;background:#0b1326;border:1.5px solid var(--ink);overflow:hidden;display:block}.lo-pbar i{display:block;height:100%;background:linear-gradient(90deg,#4fd6c8,#9ff7ec)}
.lo-pp.no .lo-pbar i{background:linear-gradient(90deg,#ff8a9c,#ffb0bc)}.lo-pp small{font:700 12px var(--ui);color:#c9d2f0}.lo-pp.ok small{color:#9ff7c0}.lo-pp.no{color:inherit}
#forge .tabs.seg .btn{white-space:nowrap;font-size:13px;padding:0 4px;min-width:0}
.lo-chs{gap:18px}.lo-chs b{right:-10px;top:-8px}
.lo-none{display:block;font:700 13px/1.3 var(--ui);color:#c9d2f0}
.lo-rows li.me{position:relative;z-index:1;background:linear-gradient(90deg,#ffb24a40,#ff7a2f26)!important;box-shadow:inset 0 0 0 2px #ffb24a,0 -6px 16px #0008}
.lo-rows li.pod{min-height:58px;font-size:17px}.lo-rows li.pod .rk img{width:34px;height:34px}.lo-rows li.pod .sc{font-size:18px}
.lo-offer.star{position:relative;box-shadow:0 0 0 2px #ffd27a,0 0 28px #ffb24a88,0 6px 0 var(--ink)}
.lo-rib{position:absolute;top:10px;right:-34px;z-index:2;transform:rotate(35deg);width:140px;padding:5px 0;text-align:center;font:800 12px var(--ui);color:#2a1204;background:linear-gradient(180deg,#ffe08a,#ffb24a);box-shadow:0 2px 0 var(--ink)}
.lo-offer{overflow:hidden}
@media (prefers-reduced-motion:reduce){.lo-node.rdy img,.lo-got li,.lo-dir.lo-pop{animation:none!important}}
.rfx .lo-node.rdy img,.rfx .lo-got li,.rfx .lo-dir.lo-pop{animation:none!important}

.lo-road{margin:34px 10px 26px}
.lo-node{transform:translate(-50%,-80%);min-height:40px}
.lo-node img{width:40px;height:40px}
.lo-node .lo-np{position:absolute;top:calc(100% + 4px);left:50%;transform:translateX(-50%);margin-top:0;white-space:nowrap}
.lo-node .lo-qn{top:-10px;right:-10px}
.lo-chrow{grid-template-columns:auto minmax(0,1fr) auto}
.lo-btns{display:flex;flex-direction:column;gap:6px}
.lo-chrow .lo-chs{gap:0;padding-right:8px}.lo-chrow .lo-chs span+span{margin-left:-16px}.lo-chrow .lo-chs img{width:48px;height:48px}
.lo-chrow .lo-chs b{right:-4px;top:-6px}
/* v5r7: one red badge on the chest stack (the total), and the daily timer keeps its line clear of the track's Nova chip */
.lo-chs{position:relative}.lo-chrow .lo-chs b.lo-chn{position:absolute;right:-2px;top:-8px}
.lo-track header small{display:block;white-space:nowrap;flex-basis:100%}.lo-track .lo-road{margin-top:22px}

/* v5r3 shop: the "Best value" tag sits inside the card (it was clipped as a rotated ribbon); rarity frames and a glow behind each item */
.lo-offer.star{padding-top:34px}
.lo-rib{top:8px;right:10px;transform:none;width:auto;padding:3px 10px;border-radius:999px;border:2px solid var(--ink);box-shadow:0 2px 0 var(--ink);font:800 12px/1.2 var(--ui)}
.lo-card[class*=rar-]{--rc:#9fb4d8;border-color:var(--rc);box-shadow:0 4px 0 var(--ink),inset 0 0 0 1px #ffffff14,0 0 0 2px var(--ink)}
.lo-card[class*=rar-]>img{position:relative;filter:drop-shadow(0 4px 0 var(--ink)) drop-shadow(0 0 14px color-mix(in srgb,var(--rc) 70%,transparent))}
.lo-card[class*=rar-]::before{content:'';position:absolute;left:50%;top:10px;width:86px;height:86px;transform:translateX(-50%);border-radius:50%;background:radial-gradient(closest-side,color-mix(in srgb,var(--rc) 45%,transparent),transparent);pointer-events:none}
.lo-card{position:relative}
.rar-common{--rc:#c9d6ea}.rar-rare{--rc:#4fd6c8}.rar-epic{--rc:#b58cff}.rar-energy{--rc:#7fb8ff}.lo-card.lo-hot{--rc:#ffd27a}

/* v5r3 workshop: one stat change per row, in the branch colour */
.lo-dtx .lo-delta{margin:2px 0 6px;font:800 15px/1.25 var(--ui);color:var(--dc,#fff)}

/* v5r3 leaderboard: podium, rows, and your own rank card */
.lo-pod{display:grid;grid-template-columns:1fr 1.15fr 1fr;align-items:end;gap:8px;margin:4px 0 10px}
.lo-pd{position:relative;display:grid;justify-items:center;gap:2px;padding:10px 6px 0;border-radius:16px 16px 6px 6px;background:linear-gradient(180deg,#2a3c7a,#1a2547);border:2px solid var(--ink);box-shadow:0 4px 0 var(--ink);min-width:0}
.lo-pd img{width:40px;height:40px}.lo-pd b{font:700 12.5px/1.2 var(--ui);color:#fff;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lo-pd span{font:800 14px var(--ui);color:#ffc84a;font-variant-numeric:tabular-nums}
.lo-pd i{display:block;width:100%;margin-top:6px;padding:6px 0;text-align:center;font:800 18px var(--ui);font-style:normal;color:#fff;border-top:2px solid var(--ink);background:#22305c;border-radius:0 0 4px 4px}
.lo-pd.p1{border-color:#ffd27a;box-shadow:0 4px 0 var(--ink),0 0 18px #ffb24a55}.lo-pd.p1 i{padding:16px 0;background:linear-gradient(180deg,#ffe08a,#ffb13b);color:#2a1204}.lo-pd.p1 img{width:52px;height:52px}
.lo-pd.p2 i{padding:10px 0;background:linear-gradient(180deg,#f4f7fb,#a8b4c8);color:#1b212b}.lo-pd.p3 i{background:linear-gradient(180deg,#e8a86a,#b06a30);color:#2a1204}
.lo-pd.me{box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #4fd6c8}
/* v5r17: the podium shows each racer's avatar, with the medal pinned to it */
.lo-pd .pav{position:relative;display:block;width:48px;height:48px;margin-top:2px}.lo-pd.p1 .pav{width:60px;height:60px}
.lo-pd .pav .av{display:grid;place-items:center;width:100%;height:100%;border-radius:50%;box-sizing:border-box;object-fit:cover;background:radial-gradient(circle at 40% 35%,#2a3a6e,#121a3a);box-shadow:0 0 0 2px var(--ink),0 0 0 4px #a8b4c8}
.lo-pd.p1 .pav .av{box-shadow:0 0 0 2px var(--ink),0 0 0 4px #ffd27a}.lo-pd.p3 .pav .av{box-shadow:0 0 0 2px var(--ink),0 0 0 4px #e8a86a}.lo-pd.me .pav .av{box-shadow:0 0 0 2px var(--ink),0 0 0 4px #4fd6c8}
.lo-pd .pav .av svg{width:62%;height:62%}.av.bot.pic{object-fit:cover;padding:0;background:radial-gradient(circle at 40% 35%,#2a3a6e,#121a3a)}.lo-pd .pav .av.ini{background:linear-gradient(180deg,#ffb24a,#e07a2a);color:#2a1204;font:800 16px var(--ui)}
.lo-pd .pav img.md{position:absolute;right:-8px;bottom:-6px;width:24px;height:24px}.lo-pd.p1 .pav img.md{width:28px;height:28px}
.lo-pd b{margin-top:6px}
.lo-mecard{display:grid;grid-template-columns:56px minmax(0,1fr) 44px;align-items:center;gap:10px;margin-top:10px;padding:10px 12px;border-radius:16px;background:linear-gradient(180deg,#1f5a64,#173a4a);border:2px solid var(--ink);box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #4fd6c8}
.lo-mecard .rk{font:800 22px var(--ui);color:#bff5ee;text-align:center}.lo-mecard b{display:block;font:800 15px var(--ui);color:#fff}.lo-mecard small{font:600 12.5px var(--ui);color:#c9f0ea}.lo-mecard img{width:44px;height:44px}
.lo-bot{width:16px;height:16px;vertical-align:-3px;margin-left:5px;flex:none}.lo-rows .nm{display:flex;align-items:center;min-width:0}
.lo-mecard{margin:10px 0;box-shadow:0 0 0 2px #ffb24a,0 4px 0 var(--ink)!important}
/* v5r7: before your first run the rank card shows a ghost rank (the place you'd take) and a Play button */
.lo-mecard.ghost{grid-template-columns:56px minmax(0,1fr) auto}.lo-mecard.ghost .rk{color:#bff5ee80;border:2px dashed #bff5ee66;border-radius:12px;font-size:18px;padding:6px 0}.lo-mecard.ghost .btn{min-height:44px;padding:0 18px;font-size:15px}
.lo-pd .lo-bot{display:table;margin:3px auto 0}.lo-bot{display:inline-block;margin-left:6px;padding:0 6px;border-radius:6px;background:#2a1f5a;color:#d8ccff;font:700 10.5px/17px var(--ui);font-style:normal;vertical-align:2px}.lo-prac svg.moi{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;vertical-align:-3px;margin-right:5px}
.lo-mecard.ghost .rk{border:0!important;background:#0b1326;box-shadow:inset 0 0 0 2px #4fd6c8;color:#bff5ee!important}   /* v5r9: a solid rank chip */
.lo-mecard{grid-template-columns:52px 40px minmax(0,1fr) 44px}.lo-mecard.ghost{grid-template-columns:52px 40px minmax(0,1fr) auto}.lo-mecard img.av{width:40px;height:40px;border-radius:50%;object-fit:cover;background:#1b2550;box-shadow:0 0 0 2px #070b18,0 0 0 4px #4fd6c8aa}   /* v5r12: the player's own avatar on their row */
.lo-prac{margin:4px 0 8px;text-align:center;font:600 12.5px var(--ui);color:var(--muted)}.lo-prac .lo-tag{display:inline-block;padding:3px 12px;border-radius:999px;background:#2a1f5a;box-shadow:inset 0 0 0 1.5px #c8b4ff66;color:#e4dcff;font:800 12px var(--ui)}
.lo-pod+.lo-rows li:nth-child(n) .rk{background:#22305c;color:#fff}.lo-pod+.lo-rows li.me .rk{background:#4fd6c8;color:#04211e}
/* v5r5 tasks: Claim is the orange action, Open is secondary; milestone chests larger with room for their badges; task icons on one tile */
.lo-chrow .btn:not(.go){background:linear-gradient(180deg,#34488c,#22305c);color:#fff}
.lo-chrow .lo-chs b.lo-chn{left:-6px;right:auto;top:-8px}   /* v5r12: the count sits on the chest art's corner, away from the title */
.lo-node .lo-np{top:calc(100% + 12px)!important}   /* v5r12: more air between a milestone's icon and its number */
.lo-road{margin:44px 30px 28px}
.lo-road .lo-bar{background:linear-gradient(180deg,#1e2a52,#141d3c);box-shadow:inset 0 1px 0 #ffffff12}.lo-road .lo-bar .lo-tk{position:absolute;top:2px;bottom:2px;width:2px;margin-left:-1px;border-radius:1px;background:#ffffff38}.lo-road .lo-bar .lo-tk:last-child{display:none}   /* v5r13: a faint track with a tick under each milestone */
.lo-node{min-width:64px}.lo-node img{width:64px;height:64px}
.lo-offer .lo-rcs:has(>:nth-child(4)){grid-template-columns:repeat(2,minmax(0,1fr))}.lo-offer .lo-rc{white-space:nowrap}.lo-node .lo-qn{top:-12px;right:-12px}
.lo-track{overflow:visible}
.lo-task>img{box-sizing:border-box;width:52px;height:52px;padding:7px;border-radius:14px;background:radial-gradient(circle at 50% 35%,#2e3f7c,#121b3a 75%);box-shadow:inset 0 0 0 2px #ffffff1a,0 2px 0 var(--ink);filter:none}
.lo-task>img[src*="/badge-"]{padding:2px}   /* v5r27: the gunmetal task badges fill their tile (the glyph read at ~30% of it) */
.lo-task{grid-template-columns:52px minmax(0,1fr) auto}
/* shop: the offer shows its chest alone; reward chips in an even row; the weekly timer is a chip */
.lo-oart .c{width:96px;height:96px;left:0;top:0}
/* v5r7: the starter pack's chest at twice the size, breaking out over the card's edge; price buttons glow */
.lo-offer.star{overflow:visible}.lo-offer.star .lo-oart .c{width:172px;height:172px;left:-40px;top:-62px;filter:drop-shadow(0 6px 0 var(--ink)) drop-shadow(0 0 18px #ffd27a88)}
.lo-offer .lo-usd,.lo-price{box-shadow:0 4px 0 var(--ink),0 0 0 2px #ffd27a55,0 0 18px #ffb24a99}.lo-price.lo-violet{box-shadow:0 4px 0 var(--ink),0 0 0 2px #c8b4ff55,0 0 18px #8a6aff99}
.lo-rc .lo-pico{flex:none}
.lo-offer .lo-rcs{display:grid;grid-template-columns:repeat(auto-fit,minmax(70px,1fr));gap:6px}
.lo-offer .lo-rc{justify-content:center;height:36px;padding:0 8px 0 4px;border-radius:12px;background:#070b1880;box-shadow:inset 0 0 0 1px #ffffff1f;font-size:13.5px}.lo-offer .lo-rc img{width:26px;height:26px}
/* v5r8: long item names wrap inside their pill; the weekly chest larger; the starter chest stays inside the card */
.lo-offer .lo-rc{white-space:normal!important;min-width:0;height:auto;min-height:36px;line-height:1.1;text-align:left;font-size:13px}.lo-offer .lo-rc img{flex:none}
.lo-offer:not(.star) .lo-oart .c{width:124px;height:124px;left:-16px;top:-14px}
.lo-offer.wk .lo-oart .c{width:104px;height:104px;left:2px;top:-4px}   /* v5r13: the weekly chests sit inside the card (they were cut at its left edge) */
.lo-offer.star .lo-oart .c{width:150px;height:150px;left:-18px;top:-46px}
/* v5r9: the starter pack: a bigger chest, its rewards in one row under it, the price across the card */
.lo-offer.star{grid-template-columns:132px minmax(0,1fr)}.lo-offer.star .lo-oart{width:132px;height:104px;grid-row:span 1}.lo-offer.star .lo-oart .c{width:150px;height:150px;left:-6px;top:-34px}   /* v5r10: the epic chest (what the pack gives), framed inside the card */
.lo-offer.star .lo-rcs{grid-column:1/-1;display:flex!important;flex-wrap:nowrap;gap:6px;margin-top:8px}.lo-offer.star .lo-rc{flex:1 1 auto;justify-content:center;gap:4px;padding:0 8px 0 5px;white-space:nowrap!important}
.lo-offer.star .lo-usd{grid-column:1/-1;justify-self:center;min-width:60%}
.lo-tchip{display:inline-flex;align-items:center;gap:5px;height:24px;padding:0 10px 0 7px;border-radius:12px;background:#070b18b3;color:#ffe0b8;font:700 12px var(--ui)}
.lo-tchip svg{width:13px;height:13px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round}
/* workshop: what you can buy now glows, what you can't is greyed; tabs keep off the pill edge */
.lo-dir.no,.lo-dir.no .lo-dico{filter:none}   /* v5r10: cards out of reach keep their colour; only the price button greys */
.lo-segs{align-items:center}.lo-segs .lo-msi{flex:none;width:15px;height:15px;margin-left:2px}
.lo-dir.rec{border-color:#ffd27a;border-left-width:2px;padding-left:14px;box-shadow:inset 6px 0 0 var(--dc),0 4px 0 var(--ink),0 0 22px #ffb24a66}   /* v5r29: the gold edge is the card's own border and the accent strip sits inside it (it ran outside the gold ring) */
.lo-dir.rec .lo-upb{box-shadow:0 4px 0 var(--ink),0 0 14px #ffb24a99,inset 0 2px 0 #ffffff8c}
/* v5r12: one can't-afford look for every price: a dark slate button, a lock, the price in soft red (no orange at all) */
.lo-upb[aria-disabled=true]{background:#252e4c!important;color:#ffb0a0!important;box-shadow:0 4px 0 var(--ink),inset 0 0 0 2px #46527a!important;text-shadow:none}
.lo-upb[aria-disabled=true]::before{content:'';width:12px;height:14px;flex:none;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 14'%3E%3Cpath d='M3 6V4a3 3 0 0 1 6 0v2h1a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm1.6 0h2.8V4a1.4 1.4 0 0 0-2.8 0z'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 14'%3E%3Cpath d='M3 6V4a3 3 0 0 1 6 0v2h1a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm1.6 0h2.8V4a1.4 1.4 0 0 0-2.8 0z'/%3E%3C/svg%3E") center/contain no-repeat}
.lo-upb[aria-disabled=true] .lo-no{background:none;color:inherit;padding:0}
.lo-upb[aria-disabled=true]::before{content:none!important;display:none}.lo-upb[aria-disabled=true] .lo-no{color:#ff7a6a}   /* v5r13: out of reach is the price in red, no padlock */
.lo-segw .lo-segl{display:block;margin-top:3px;font:700 11px var(--ui);color:var(--muted);letter-spacing:0}
.lo-segw{flex-direction:row;align-items:center;gap:7px}.lo-segw .lo-segl{margin:6px 0 0;font:700 12px/1 var(--ui);white-space:nowrap}   /* v5r28: the milestone count at the end of the pip bar */
.lo-upb[aria-disabled=true] img{filter:grayscale(.7) brightness(.8)}
#forge .tabs.seg{padding:4px 6px;gap:2px}#forge .tabs.seg .btn{padding:0 10px}@media (max-width:400px){#forge .tabs.seg .btn{padding:0 8px;font-size:12px;flex:1 1 auto}}
/* v5r14 workshop: "Lv 8 → 9" sits in front of the gain on one line; an upgrade out of reach is a plainly disabled button (flat slate,
   muted price, grey coin), never red numbers on a grey button */
.lo-delta .lo-v{display:flex!important;align-items:baseline;flex-wrap:nowrap;gap:0 6px;white-space:nowrap}.lo-delta .lo-lv{display:inline!important;font:700 12.5px var(--ui);color:#b8c2da;letter-spacing:0;white-space:nowrap}.lo-delta .lo-v b{font-size:15.5px!important}
.lo-delta .lo-lv{color:#dfe6f7!important}.lo-segw small.lo-segl{color:#c9d2ea!important}   /* v5r24: the grey Lv and milestone lines a step lighter (contrast on the navy card) */
.lo-upb[aria-disabled=true]{background:#1b2238!important;color:#7f8aa6!important;box-shadow:inset 0 0 0 1.5px #343f60!important;text-shadow:none!important;cursor:not-allowed}
.lo-upb[aria-disabled=true] .lo-no{color:inherit!important;background:none!important;padding:0!important}.lo-upb[aria-disabled=true] img{filter:grayscale(1) brightness(.7)!important;opacity:.8}
/* v5r14 tasks: each milestone chip hangs right under its node on the bar (a short stem ties them), not in a loose row below */
.lo-road{margin-bottom:22px!important}.lo-node .lo-np{top:calc(100% + 1px)!important}.lo-node .lo-np::before{content:'';position:absolute;left:50%;top:-5px;width:2px;height:5px;margin-left:-1px;background:#070b18}
.lo-track .lo-road{margin-top:46px}
.lo-more{margin-top:14px}.lo-more h3{margin:0 4px 8px;font:800 16px var(--ui);color:#fff}
.lo-mini{display:grid;grid-template-columns:40px minmax(0,1fr) 56px;align-items:center;gap:12px;width:100%;margin-bottom:10px;padding:10px 12px;border-radius:16px;background:linear-gradient(180deg,#22305c,#1a2547);border:2px solid var(--ink);box-shadow:0 4px 0 var(--ink);color:#fff;text-align:left;cursor:pointer}
.lo-mini .lo-ti{width:36px;height:36px}.lo-mini .lo-mt{display:grid;gap:5px;min-width:0}.lo-mini b{font:800 15px var(--ui)}.lo-mini .lo-bar{height:10px}.lo-mini .lo-bar i{background:linear-gradient(180deg,#ffe08a,#ffb13b)}
.lo-mini small{font:600 12.5px var(--ui);color:var(--muted)}.lo-mini em{font-style:normal;color:#ffc84a;font-weight:800}.lo-mini .lo-mx{width:56px;height:56px;object-fit:contain;filter:drop-shadow(0 3px 0 var(--ink))}
.lo-mini:focus-visible{outline:3px solid #fff;outline-offset:3px}
#loRew .lo-task{padding:10px 10px 10px 8px}.lo-more{margin-top:10px}.lo-more h3{margin-bottom:6px;font-size:15px}
.lo-mini{grid-template-columns:30px minmax(0,1fr) 44px;gap:10px;padding:7px 12px;margin-bottom:8px}.lo-mini .lo-ti{width:30px;height:30px}.lo-mini .lo-mt{gap:4px}.lo-mini b{font-size:14px}.lo-mini .lo-mx{width:44px;height:44px}   /* v5r16: one icon size on the track, and the timer line clear of the first chest */
/* v5r14 leaderboard: the player's row in the list carries the avatar, name and place (the separate "#4 Spark" banner is gone) */
.lo-rows li.me.big{display:grid!important;grid-template-columns:40px 40px minmax(0,1fr) auto!important;align-items:center;min-height:64px;gap:10px;background:linear-gradient(180deg,#1f5a64,#173a4a)!important;box-shadow:inset 0 0 0 2px #ffb24a,0 0 14px #ffb24a44!important}
.lo-rows li.me.big .nm{display:grid;gap:1px;line-height:1.15;text-align:left;justify-items:start}.lo-rows li.me.big .nm b{font:800 16px var(--ui);color:#fff}.lo-rows li.me.big .nm small{font:600 12.5px var(--ui);color:#c9f0ea}
.lo-rows li.me.big img.av{width:40px;height:40px;border-radius:50%;object-fit:cover;flex:none;background:#1b2550;box-shadow:0 0 0 2px #070b18,0 0 0 4px #4fd6c8aa}
.lo-rows li.me.big .sc{font-size:18px}
/* v5r14 shop: the weekly cache card is laid out like the starter pack: the chest at the same scale with the same glow, its
   contents on one row, the price button centred under them */
.lo-offer.wk{grid-template-columns:132px minmax(0,1fr);overflow:visible;padding-top:20px;box-shadow:0 0 0 2px #7fd8ff88,0 0 24px #4fb8ff55,0 6px 0 var(--ink)}
.lo-offer.wk .lo-oart{width:132px;height:104px;grid-row:span 1}
.lo-offer.wk .lo-oart .c{width:150px;height:150px;left:-6px;top:-30px;filter:drop-shadow(0 6px 0 var(--ink)) drop-shadow(0 0 18px #ffd27a88)}
.lo-offer.wk .lo-rcs{grid-column:1/-1;display:flex!important;flex-wrap:nowrap;gap:6px;margin-top:8px}.lo-offer.wk .lo-rc{flex:1 1 auto;justify-content:center;gap:4px;padding:0 8px 0 5px;white-space:nowrap!important}
.lo-offer.wk .lo-usd{grid-column:1/-1;justify-self:center;min-width:60%}
/* v5r15 workshop: "Lv 5 → 6" is its own small row and the gain sits under it, wrapping inside its column, so it never runs
   under the level number or the price button */
.lo-delta .lo-v{display:flex!important;flex-direction:column;align-items:flex-start;gap:1px;white-space:normal!important;min-width:0}
.lo-delta .lo-v b{white-space:normal!important;overflow-wrap:anywhere;line-height:1.15;font-size:15px!important}
.lo-dtx{min-width:0}
@media (max-width:380px){.lo-dir{grid-template-columns:64px minmax(0,1fr) auto!important}.lo-dir .lo-upb,.lo-dir .lo-max{grid-column:auto!important;justify-self:end!important;padding:0 10px}.lo-dir .lo-upb img{width:22px;height:22px}}   /* v5r15: with the gain on its own row there is room for the price beside it again */
.lo-offer.wk{padding-top:22px}.lo-offer.wk .lo-oart .c{width:140px!important;height:140px!important;left:2px!important;top:-18px!important}   /* v5r15: the weekly cache chests sit inside the card, under its top edge */
/* v5r19: the Nova badge on the last chest sits at its upper left, inside the card and clear of the track */
.lo-node .lo-qn{top:-14px!important;right:auto!important;left:-16px!important}
/* v5r19: the hourglass stands whole inside the leaderboard hero card */
.lo-hero .lo-art{right:8px!important;top:10px!important;width:96px!important;opacity:.95}
/* v5r19: Best next names the gold outline (the lowest upgrade you can afford now) */
.lo-rtag{display:inline-block;margin-left:6px;padding:2px 7px;border-radius:8px;background:#e3b95c;color:#2a1a00;font:800 11px/1.2 var(--ui);vertical-align:3px}
/* v5r21: Best next sits on the title line (the row keeps the rhythm of the others) */
.lo-dtx h3{display:flex;align-items:center;gap:6px;flex-wrap:nowrap;white-space:nowrap;min-width:0}.lo-dtx h3 .lo-rtag{flex:none;margin-left:0;padding:2px 6px;font-size:10.5px;vertical-align:0}
/* v5r19: an out-of-reach price stays readable: light text on an outlined slab, the icon in colour */
.lo-upb[aria-disabled=true]{background:#202a48!important;color:#dfe6f5!important;box-shadow:inset 0 0 0 1.5px #6f7fa8!important}
.lo-upb[aria-disabled=true] img{filter:none!important;opacity:.95}
/* v5r19: the starter pack shows the gold crate, the weekly cache its violet stack, the free daily supply a smaller common crate */
#loDay .lo-card.rar-common>img{width:70%!important;margin-left:auto;margin-right:auto}
`;
  const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
  const app = $('app');
  function layer(id, title, extra) {
    const d = document.createElement('div'); d.className = 'layer page lo'; d.id = id; d.hidden = true; d.setAttribute('role', 'region'); d.setAttribute('aria-labelledby', id + 'H');
    d.innerHTML = '<div class="pin"><header class="lo-hd"><span></span><h2 class="st" id="' + id + 'H">' + title + '</h2><button class="btn x" data-loclose aria-label="Close">✕</button>' + (extra || '') + '</header><div id="' + id + 'B"></div></div>';
    app.appendChild(d); X.layers.push(id); return d;
  }
  layer('loRew', 'Tasks'); layer('loShop', 'Shop', '<div class="lo-bals" id="loShopBal"></div>'); layer('loSurv', 'Rising rows');
  let opener = null;
  function open(id, back) { opener = back || document.activeElement; X.initAudio && X.initAudio(); X.show(id); X.track('tab_viewed', { tab: id }) }
  function close() { const o = opener; opener = null; X.renderMenu(); X.show('menu'); if (o && o.isConnected && o.getClientRects().length) o.focus() }
  for (const id of ['loRew', 'loShop', 'loSurv']) $(id).addEventListener('click', e => { if (e.target.closest('[data-loclose]')) close() });
  addEventListener('keydown', e => { if (e.code !== 'Escape') return; const o = ['loRew', 'loShop', 'loSurv'].find(l => !$(l).hidden); if (o && $('msg').hidden && !X.G()) { e.stopImmediatePropagation(); close() } }, true);

  // ---- Rewards ----
  let rTab = 'd';
  function nodeHTML(k, S, E, i) {
    const n = E.nodes[i], max = E.nodes[E.nodes.length - 1][0], rdy = S.pts >= n[0] && !S.got.includes(i), got = S.got.includes(i), g = n[1], ch = g.chest ? (typeof g.chest === 'string' ? g.chest : Object.keys(g.chest)[0]) : null;
    const img = ch ? 'art/chests/chest-' + ch + '.webp' : g.q ? 'art/icons/cur-nova.webp' : 'art/icons/cur-stargold.webp';
    const goal = i === E.nodes.length - 1, prem = goal && ch && g.q;   // v5r34: a goal crate that carries Nova too wears the purple premium crate (the Weekly cache art), so the top reward looks worth more   // v5r33: the track's last node is its goal: a larger crate with a warm glow, so it reads as worth the most
    return '<button class="lo-node' + (rdy ? ' rdy' : '') + (got ? ' got' : '') + (goal ? ' lo-goal' : '') + '" style="left:' + (n[0] / max * 100) + '%" data-node="' + k + ':' + i + '" aria-label="' + n[0] + ' points: ' + esc(txtOf(g)) + (got ? ', claimed' : rdy ? ', ready to claim' : '') + '"><img src="' + (prem ? 'art/chests/shop-weekly.webp' : img) + '" alt="" style="transform-origin:50% 100%;scale:' + (prem ? 1.5 : ({ common: 1.3, rare: 1.12, epic: 1, legendary: .84 }[ch] || (g.q ? .8 : .84)) * (goal && ch ? 1.26 : 1)).toFixed(2) + '">' + (ch && g.q ? '<span class="lo-qn"><img src="art/icons/cur-nova.webp" alt="">' + g.q + '</span>' : '') + '<span class="lo-np">' + (got ? '✓' : n[0]) + '</span></button>';
  }
  function txtOf(g) { const p = []; if (g.chest) { const C = typeof g.chest === 'string' ? { [g.chest]: 1 } : g.chest; for (const [k, v] of Object.entries(C)) p.push(v + ' ' + X.chestName(k).toLowerCase()) } if (g.q) p.push(g.q + ' Nova'); if (g.cr) p.push(fmt(g.cr) + ' stargold'); if (g.parts) p.push(g.parts + ' upgrade parts'); if (g.en) p.push(g.en + ' energy'); return p.join(', ') }
  function trackHTML(k) {
    const [S, E] = trackOf(k), max = E.nodes[E.nodes.length - 1][0], pct = Math.min(100, S.pts / max * 100);
    const title = k === 'd' ? 'Today' : k === 'w' ? 'This week' : new Date(S.k + '-15').toLocaleDateString('en', { month: 'long' });
    const left = k === 'd' ? 'New tasks in ' + spanS(msToMidnight()) : k === 'w' ? 'Resets in ' + spanS(msToMonday()) : 'Resets in ' + spanS(msToMonth());
    return '<section class="lo-track" aria-label="' + title + ' reward track"><header><h3><img class="lo-ti" src="art/icons/badge-' + ({ d: 'daily', w: 'weekly', m: 'monthly' }[k]) + '.webp" alt="">' + title + ' <span class="lo-pt">' + S.pts + ' / ' + (+max).toLocaleString('en') + ' points</span></h3><small>' + left + '</small></header><div class="lo-road"><span class="lo-bar"><i style="width:' + pct + '%"></i>' + E.nodes.map(n => '<b class="lo-tk" style="left:' + (n[0] / E.nodes[E.nodes.length - 1][0] * 100) + '%"></b>').join('') + '</span>' + E.nodes.map((_, i) => nodeHTML(k, S, E, i)).join('') + '</div>' +
      (k === 'd' ? '' : '<div class="lo-ms">' + E.nodes.map((n, i) => { const got = S.got.includes(i), rdy = S.pts >= n[0] && !got; return '<div class="lo-m' + (got ? ' got' : rdy ? ' rdy' : '') + '"><b>' + n[0] + '</b><div class="lo-rcs">' + rewardChips(n[1]) + '</div>' + (got ? '<span class="lo-ok">Claimed</span>' : rdy ? '<button class="btn go" data-node="' + k + ':' + i + '">Claim</button>' : '<span class="lo-ok" style="color:var(--muted)">' + (n[0] - S.pts) + ' to go</span>') + '</div>' }).join('') + '</div>') + '</section>';
  }
  function renderRew(focusSel) {
    const el = $('loRewB'); if (!el) return; const D = day(), dp = drop(), cn = chestsWaiting(), nx = dropNext(), h = [];
    // chests waiting and the free supply drop
    // v5r11: one row for the supply drop and the chests waiting: claim the drop first, then the same row opens them all
    const chs = ['epic', 'rare', 'common'].filter(k => rb.chests[k] > 0);
    h.push('<section class="lo-drop' + (dp.n ? ' lo-hot' : '') + (cn ? ' lo-chrow' : '') + '">' + (cn ? '<span class="lo-chs">' + chs.map(k => '<span><img src="art/chests/chest-' + k + '.webp" alt="' + X.chestName(k) + '"></span>').join('') + '<b class="lo-chn" aria-hidden="true">' + cn + '</b></span>' : '<img src="art/chests/chest-common.webp" alt="">') +
      '<div><b>Supply drop</b><small>' + (dp.n ? 'Ready now' : cn ? cn + ' chest' + (cn > 1 ? 's' : '') + ' to open' : 'Next in ' + span(nx)) + '</small></div>' + (dp.n ? '<button class="btn go" data-drop>Claim</button>' : cn ? '<button class="btn go" data-open aria-label="Open ' + cn + ' chest' + (cn > 1 ? 's' : '') + '">Open</button>' : '') + '</section>');   // v5r12: one primary button (Claim, then Open), one line under the title, the count on the chest art
    if (OPEN.tasks()) {
      h.push('<div class="seg" role="tablist" aria-label="Reward tracks">' + [['d', 'Daily'], ['w', 'Weekly'], ['m', 'Monthly']].map(([k, n]) => { const [S, E] = trackOf(k), r = E.nodes.filter((x, i) => S.pts >= x[0] && !S.got.includes(i)).length + (k === 'd' ? readyTasks() : 0); return '<button class="btn' + (rTab === k ? ' on' : '') + '" role="tab" aria-selected="' + (rTab === k) + '" data-rt="' + k + '"><img class="lo-si" src="art/icons/badge-' + ({ d: 'daily', w: 'weekly', m: 'monthly' }[k]) + '.webp" alt="">' + n + (r ? ' <b class="lo-pts" style="background:var(--red);color:#fff">' + r + '</b>' : '') + '</button>' }).join('') + '</div>');
      h.push(trackHTML(rTab));
      if (rTab === 'd') h.push('<div class="lo-sec">' + D.list.map((t, i) => { const T = TASKS[t.k], done = t.p >= t.n, pct = Math.round(t.p / t.n * 100);
        return '<article class="lo-task' + (t.got ? ' got' : done ? ' done' : '') + '"><img src="' + T.icon + '" alt=""><div><div class="lo-tt"><b>' + taskTxt(t) + '</b><span class="lo-pts">+' + ECON.daily.pts + '</span></div><span class="lo-bar" role="progressbar" aria-label="' + esc(taskTxt(t)) + '" aria-valuemin="0" aria-valuemax="' + t.n + '" aria-valuenow="' + t.p + '"><i style="width:' + pct + '%"></i></span><small>' + Math.min(t.p, t.n) + ' / ' + t.n + '</small></div>' +
          (t.got ? '<span class="lo-ok">Done</span>' : done ? '<button class="btn go" data-task="' + i + '">Claim</button>' : '<button class="btn" data-go="' + T.go + '">Go</button>') + '</article>' }).join('') + '</div>');
      // v5r17: under today's tasks, the week and the month as two short rows (progress and next reward), so the screen shows all three tracks
      if (rTab === 'd') h.push('<div class="lo-more"><h3>Longer tracks</h3>' + ['w', 'm'].map(k => { const [S, E] = trackOf(k), max = E.nodes[E.nodes.length - 1][0], pct = Math.min(100, S.pts / max * 100), nx = E.nodes.find((n, i) => !S.got.includes(i)), rdy = E.nodes.filter((n, i) => S.pts >= n[0] && !S.got.includes(i)).length, g = nx && nx[1], ch = g && g.chest ? (typeof g.chest === 'string' ? g.chest : Object.keys(g.chest)[0]) : null, nm = k === 'w' ? 'This week' : new Date(S.k + '-15').toLocaleDateString('en', { month: 'long' });
        return '<button class="lo-mini" data-rt="' + k + '" aria-label="' + nm + ': ' + S.pts + ' of ' + max + ' points' + (rdy ? ', ' + rdy + ' ready to claim' : nx ? ', next: ' + esc(txtOf(g)) + ' at ' + nx[0] : '') + '"><img class="lo-ti" src="art/icons/badge-' + (k === 'w' ? 'weekly' : 'monthly') + '.webp" alt=""><span class="lo-mt"><b>' + nm + '</b><span class="lo-bar"><i style="width:' + pct + '%"></i></span><small>' + S.pts + ' / ' + (+max).toLocaleString('en') + ' points' + (rdy ? ', <em>' + rdy + ' ready</em>' : '') + '</small></span>' + (nx ? '<img class="lo-mx" src="' + (ch ? 'art/chests/chest-' + ch + '.webp' : g.q ? 'art/icons/cur-nova.webp' : 'art/icons/cur-stargold.webp') + '" alt="">' : '') + '</button>' }).join('') + '</div>');
    }
    el.innerHTML = h.join('');
    if (focusSel) { const f = el.querySelector(focusSel); if (f) f.focus({ preventScroll: true }) }
  }
  $('loRew').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.rt) { rTab = b.dataset.rt; renderRew('[data-rt="' + rTab + '"]'); return }
    if (b.dataset.task != null) { if (claimTask(+b.dataset.task)) { renderRew(); const f = $('loRewB').querySelector('.lo-node.rdy') || $('loRewB').querySelector('[data-task]'); if (f) f.focus({ preventScroll: true }); X.toast('+' + (+ECON.daily.pts).toLocaleString('en') + ' points', '#ffc84a', 'Today, this week and this month.') } return }
    if (b.dataset.node) { const [k, i] = b.dataset.node.split(':'), items = claimNode(k, +i); if (items) { X.msg('<h2 class="st">Reward claimed</h2>' + gotHTML(items), (items.some(x => /chest-/.test(x[0])) ? '<button class="btn go" data-a="lo-open">Open it now</button>' : '') + '<button class="btn' + (items.some(x => /chest-/.test(x[0])) ? '' : ' go') + '" data-a="lo-rew">Back</button>'); X.sfx(880, .35, 'triangle', .07, 1320) } else { const [S, E] = trackOf(k), n = E.nodes[+i]; if (!S.got.includes(+i)) X.toast(n[0] - S.pts + ' points to go', '#ffc84a', txtOf(n[1]) + ' at ' + n[0] + ' points.', 1) } return }
    if (b.hasAttribute('data-drop')) { const D = drop(); if (D.n > 0) { const full = D.n >= ECON.drop.cap; D.n--; if (full) D.t = nowT(); X.chestAdd('common', 'drop', 1); X.track('drop_claimed', {}); X.persist(); X.openChests() } return }
    if (b.hasAttribute('data-open')) { X.openChests(); return }
    if (b.dataset.go) { go(b.dataset.go); return }
  });
  function go(w) {
    if (w === 'play') { close(); const p = $('playB'); if (p) p.focus() }
    else if (w === 'rewards') { X.openChests() }
    else if (w === 'upgrades') { X.goTab('forge'); X.forgeTab && X.forgeTab('up') }
    else if (w === 'surv') { renderSurv(); open('loSurv') }
    else if (w === 'shower') { close(); const d = $('dayB'); if (d) d.click() }
  }

  // ---- Shop ----
  $('loShop').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.iap) { buyReal(b.dataset.iap); return }
    if (b.dataset.buy) { buySoft(b.dataset.buy, b.dataset.k); return }
    if (b.hasAttribute('data-odds')) { oddsSheet(); return }
    if (b.hasAttribute('data-restore')) { Promise.resolve(window.RB_IAP.restore()).then(ids => { let n = 0; for (const id of ids || []) { const p = PROD[id]; if (p && p.once && !(rb.lo.iap[id] > 0)) { rb.lo.iap[id] = 1; grant(p.g, 'restore'); n++ } } X.toast(n ? 'Purchases restored' : 'Nothing to restore', '#9ff7ec'); renderShop() }).catch(() => X.toast('Restore failed', '#ff8a9c', 'Try again in a moment.', 1)); return }
  });

  // ---- Survival and ranks ----
  let sTab = 'w', sLv = null, sReq = 0;
  // v5r3: the board is never an error box. Offline (or before anyone else has played) it fills with AI rival pilots, named as AI,
  // seeded by board and week so they stay put; the podium shows the top three and your own rank card is always there.
  // v5r4: rivals carry pilot names and a small robot glyph (BOT) instead of an (AI) tag; the glyph keeps them apart from real players
  const AIN = ['Juno Park', 'Ade Okafor', 'Rhea Castillo', 'Ilya Brandt', 'Sana Iqbal', 'Kofi Mensah', 'Lena Hart', 'Dax Moreau', 'Ines Duarte', 'Oren Bell', 'Yuki Tan', 'Zoe Achebe'];
  const BOT = '<svg class="lo-bot" viewBox="0 0 20 20" role="img" aria-label="AI rival"><title>AI rival</title><rect x="4" y="6" width="12" height="10" rx="3" fill="#9ff0ff"/><rect x="9.2" y="2.5" width="1.6" height="3.5" fill="#9ff0ff"/><circle cx="10" cy="2.5" r="1.6" fill="#ffb24a"/><circle cx="7.6" cy="10.6" r="1.5" fill="#0b1326"/><circle cx="12.4" cy="10.6" r="1.5" fill="#0b1326"/><rect x="7" y="13.4" width="6" height="1.2" rx=".6" fill="#0b1326"/></svg>';
  // v5r16: every row carries a face: the practice bots a small robot in a disc, real pilots their initials, the player their portrait
  const BOTF = '<svg viewBox="0 0 20 20" aria-hidden="true"><rect x="4" y="6" width="12" height="10" rx="3" fill="#9ff0ff"/><rect x="9.2" y="2.5" width="1.6" height="3.5" fill="#9ff0ff"/><circle cx="10" cy="2.5" r="1.6" fill="#ffb24a"/><circle cx="7.6" cy="10.6" r="1.5" fill="#0b1326"/><circle cx="12.4" cy="10.6" r="1.5" fill="#0b1326"/><rect x="7" y="13.4" width="6" height="1.2" rx=".6" fill="#0b1326"/></svg>';
  const BOTP = n => 'art/bots/' + String(n).toLowerCase().replace(/[^a-z]+/g, '-') + '.webp';   // v5r18: each practice pilot has a toon portrait (art-src/cast/build_bots.py)
  const rowAva = x => x.ai ? (AIN.includes(x.name) ? '<img class="av bot pic" src="' + BOTP(x.name) + '" alt="">' : '<span class="av bot">' + BOTF + '</span>') : '<span class="av ini" aria-hidden="true">' + esc(String(x.name || '?').trim().split(/\s+/).map(w => w[0] || '').join('').slice(0, 2).toUpperCase()) + '</span>';
  // v5r7: plain names; one line over the board says the rivals are practice pilots (no robot on every row)
  const who = x => esc(x.name) + (x.me ? ' (you)' : '') + (x.ai ? '<em class="lo-bot" title="Practice bot">bot</em>' : '');
  // v5r10: one clock on the weekly board: the time to the weekly reset (Monday 00:00 local), so it never contradicts "This week"
  function seasonTag() { const n = new Date(), m = new Date(n); m.setHours(0, 0, 0, 0); m.setDate(m.getDate() + ((8 - m.getDay()) % 7 || 7)); const h = Math.max(1, Math.ceil((m - n) / 36e5)); return 'Resets in ' + (h >= 24 ? Math.floor(h / 24) + 'd' : h + 'h') }
  function rivals(board, hi) {
    let h = 2166136261; for (const ch of board + '|' + weekKey()) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
    const r = () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296 };
    const names = AIN.slice().sort(() => r() - .5).slice(0, 9), base = hi ? 70 + r() * 40 : 30 + r() * 30;
    return names.map((n, i) => ({ name: n, s: Math.round(hi ? base * (2.6 - i * .2) * (.92 + r() * .16) : base * (1 + i * .12) * (.92 + r() * .16)), ai: 1 }));
  }
  function boardWith(list, hi, mine) {
    const all = list.filter(x => !x.me).concat(mine ? [{ name: pName(), s: mine, me: true }] : []);
    all.sort((a, b) => hi ? b.s - a.s : a.s - b.s); all.forEach((x, i) => x.rank = i + 1); return all;
  }
  function podiumHTML(all) {
    const p = all.slice(0, 3); if (p.length < 3) return '';
    return '<div class="lo-pod" aria-label="Top three">' + [1, 0, 2].map(i => { const x = p[i]; return '<div class="lo-pd p' + (i + 1) + (x.me ? ' me' : '') + '"><span class="pav">' + (x.me ? myAva() : rowAva(x)) + '<img class="md" src="art/icons/league-' + ['gold', 'silver', 'bronze'][i] + '.webp" alt="' + ['First', 'Second', 'Third'][i] + '"></span><b>' + who(x) + '</b><span>' + clock(x.s) + '</span><i aria-hidden="true">' + (i + 1) + '</i></div>' }).join('') + '</div>';
  }
  function meCard(all, hi) {
    const me = all.find(x => x.me), n = all.length;
    if (!me) return '<section class="lo-mecard ghost"><span class="rk" aria-label="No rank yet">#' + (n + 1) + '</span>' + myAva() + '<div><b>' + esc(pName()) + '</b><small>' + (hi && rb.lo.sbest ? 'Your best ' + clock(rb.lo.sbest) + '. No run this week.' : 'No time this week yet.') + '</small></div>' + (hi ? '<button class="btn go" data-surv>Play</button>' : '<img src="art/icons/rank-speed.webp" alt="">') + '</section>';
    return '<section class="lo-mecard"><span class="rk">#' + me.rank + '</span>' + myAva() + '<div><b>' + esc(pName()) + '</b><small>' + clock(me.s) + (hi ? ' survived' : '') + ', ' + me.rank + ' of ' + n + '</small></div><img src="art/icons/' + (hi ? 'rank-survival' : 'rank-speed') + '.webp" alt=""></section>';
  }
  function boardHTML(all, hi, note) {
    const ai = all.some(x => x.ai);
    return (ai ? '<p class="lo-prac"><span class="lo-tag"><svg class="moi" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.2"/><path d="M8 4.6V8l2.6 1.6"/></svg>' + seasonTag() + '</span></p>' : '') + podiumHTML(all) + (all.some(x => x.me && x.rank > 3 && x.rank <= 10) ? '' : meCard(all, hi)) + '<ol class="lo-rows">' + all.slice(3, 10).map(r => r.me ? '<li class="me big"><span class="rk">' + r.rank + '</span>' + myAva() + '<span class="nm"><b>' + esc(pName()) + '</b><small>' + r.rank + ' of ' + all.length + (hi ? ' this week' : '') + '</small></span><span class="sc">' + clock(r.s) + '</span></li>' : '<li class="av4"><span class="rk">' + r.rank + '</span>' + rowAva(r) + '<span class="nm">' + who(r) + '</span><span class="sc">' + clock(r.s) + '</span></li>').join('') + '</ol>'   /* v5r14: when the player is in the list, their row is the highlighted card (no separate banner above it) */ + (note && !ai ? '<p class="lo-sub">' + note + '</p>' : '');
  }
  function rowsHTML(top, hi, mine) {
    if (!top || !top.length) return '<ol class="lo-rows"><li class="empty">' + (mine ? 'You are the first here. Your time is on the board.' : 'No times yet. Be the first.') + '</li></ol>';
    return '<ol class="lo-rows">' + top.map(r => '<li class="av4 ' + (r.me ? 'me' : '') + (r.rank <= 3 ? ' pod' : '') + '"><span class="rk' + (medal(r.rank) ? ' md' : '') + '">' + (medal(r.rank) ? '<img src="' + medal(r.rank) + '" alt=""><i class="sr">' + r.rank + '</i>' : r.rank) + '</span>' + (r.me ? myAva() : rowAva(r)) + '<span class="nm">' + who(r) + '</span><span class="sc">' + clock(r.s) + '</span></li>').join('') + '</ol>';
  }
  function renderSurv(focusSel) {
    const el = $('loSurvB'); if (!el) return; const wk = weekKey(), wb = rb.lo.swb && rb.lo.swb.w === wk ? rb.lo.swb.s : 0, h = [], c = rb.lo.lbw && !rb.lo.lbc[rb.lo.lbw.w] ? rb.lo.lbw : null;
    if (c) h.push('<section class="lo-claim"><img src="art/icons/cur-nova.webp" alt=""><div><b>Last week: #' + c.rank + ' of ' + c.n + '</b><small>Your weekly rising rows reward</small></div><button class="btn go" data-lbclaim>Claim ' + c.q + '</button></section>');
    h.push('<section class="lo-hero"><img class="lo-art" src="art/icons/rank-survival.webp" alt=""><h3>Outlast the rows</h3><p>No energy needed.</p><div class="lo-hi">' + (rb.lo.sbest ? '<div><small>Your best</small><b>' + clock(rb.lo.sbest) + '</b></div><div><small>This week</small><b>' + (wb ? clock(wb) : '–') + '</b></div>' : '<span class="lo-none">Play to set a record</span>') + '</div><button class="btn go" data-surv>Start a run</button></section>');
    h.push('<div class="seg" role="tablist" aria-label="Leaderboards"><button class="btn' + (sTab === 'w' ? ' on' : '') + '" role="tab" aria-selected="' + (sTab === 'w') + '" data-st="w"><img class="lo-si" src="art/icons/rank-survival.webp" alt="">This week</button><button class="btn' + (sTab === 'f' ? ' on' : '') + '" role="tab" aria-selected="' + (sTab === 'f') + '" data-st="f"><img class="lo-si" src="art/icons/rank-speed.webp" alt="">Fastest clears</button></div>');
    if (sTab === 'w') {
      h.push('<div id="loBoard"><ol class="lo-rows"><li class="empty">Loading the board…</li></ol></div>');
      h.push('<details class="recap"><summary><img class="lo-si" src="art/icons/rank-trophy.webp" alt="">Weekly rewards</summary><div class="lo-tiers">' + ECON.lb.map(([r, q], i) => '<div>' + (r == null ? 'Everyone else' : r === 1 ? '#1' : '#' + ((ECON.lb[i - 1] || [0])[0] + 1) + '–' + r) + '<b><img src="art/icons/cur-nova.webp" alt="">' + q + '<i class="sr"> Nova</i></b></div>').join('') + '</div><p class="lo-sub">Paid in Nova after the week ends on Sunday at midnight UTC. Claim them here.</p></details>');
    } else {
      const lv = Object.keys(rb.lo.fast).filter(b => /^lvl-/.test(b)).map(b => +b.slice(4)).sort((a, b) => a - b), gl = Object.keys(rb.lo.fast).filter(b => /^gal-/.test(b)).map(b => +b.slice(4)).sort((a, b) => a - b);
      const all = lv.map(n => 'lvl-' + n).concat(gl.map(n => 'gal-' + n)); if (!all.includes(sLv)) sLv = all[all.length - 1] || null;
      if (!sLv) h.push('<p class="lo-sub">Clear a level and your time shows up here, with everyone else’s fastest on the same level.</p>');
      else { h.push('<div class="lo-lvsel" role="group" aria-label="Level">' + all.map(b => '<button data-lv="' + b + '" aria-pressed="' + (b === sLv) + '" aria-label="' + (b[0] === 'l' ? 'Level ' : 'Galaxy level ') + b.slice(4) + '">' + (b[0] === 'g' ? 'G' : '') + b.slice(4) + '</button>').join('') + '</div>');
        h.push('<p class="lo-name"><span>' + (sLv[0] === 'l' ? 'Level ' : 'Galaxy level ') + sLv.slice(4) + '. Your fastest: <b>' + clock(rb.lo.fast[sLv]) + '</b></span></p><div id="loBoard"><ol class="lo-rows"><li class="empty">Loading the board…</li></ol></div>') }
    }
    h.push('<p class="lo-name"><span>On the boards as <b>' + esc(pName()) + '</b></span><button class="btn" data-rename style="min-height:44px;padding:0 14px;font-size:14px">Change name</button></p>');
    el.innerHTML = h.join('');
    if (focusSel) { const f = el.querySelector(focusSel); if (f) f.focus({ preventScroll: true }) }
    const board = sTab === 'w' ? 'surv' : sLv; if (!board) return; const my = ++sReq;
    lbFlush().then(() => lbGet(board)).then(j => {
      if (my !== sReq || $('loSurv').hidden) return; const B = $('loBoard'); if (!B) return;
      const hi = sTab === 'w', mine = hi ? wb : rb.lo.fast[board];
      if (!j || !(j.top || []).filter(r => !r.me).length) { B.innerHTML = boardHTML(boardWith(rivals(board, hi), hi, mine), hi, j ? 'AI pilots hold the board until others fly here.' : 'Offline. AI pilots fill the board; your times go up when you are back.'); return }
      let top = j.top || []; if (j.me && !top.some(r => r.me)) top = top.concat([{ rank: j.me.rank, name: pName(), s: j.me.s, me: true }]);
      top = top.slice().sort((a, b) => a.rank - b.rank); B.innerHTML = boardHTML(top, hi, j.n ? j.n + ' pilot' + (j.n > 1 ? 's' : '') + (hi ? ' this week' : '') : '');
    });
    lbClaimCheck().then(c2 => { if (c2 && !c && !$('loSurv').hidden && my === sReq) renderSurv() });
  }
  function rename() {
    X.msg('<h2 class="st">Pilot name</h2><p class="lo-sub">Shown on the leaderboards. 3 to 16 letters or numbers.</p><label class="sr" for="loNm">Pilot name</label><input class="lo-input" id="loNm" maxlength="16" autocomplete="off" spellcheck="false" value="' + esc(pName()) + '"><p class="lo-err" id="loNmE" role="alert"></p>',
      '<button class="btn go" data-a="lo-name">Save</button><button class="btn" data-a="lo-surv">Cancel</button>');
    const i = $('loNm'); if (i) { i.focus(); i.select(); i.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); const s = $('msgP').querySelector('[data-a="lo-name"]'); s && s.click() } }) }
  }
  const NAME = /^[\p{L}\p{N}][\p{L}\p{N} _.-]{1,14}[\p{L}\p{N}]$/u;
  $('loSurv').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.hasAttribute('data-surv')) { survStart(); return }
    if (b.dataset.st) { sTab = b.dataset.st; renderSurv('[data-st="' + sTab + '"]'); return }
    if (b.dataset.lv) { sLv = b.dataset.lv; renderSurv('[data-lv="' + sLv + '"]'); return }
    if (b.hasAttribute('data-rename')) { rename(); return }
    if (b.hasAttribute('data-lbclaim')) { lbClaim(); return }
  });
  // actions from the shared message panel (data-a="lo-...")
  function act(a) {
    if (a === 'shop') { renderShop(); open('loShop', opener) }
    else if (a === 'packs') { renderShop('#loPacks'); open('loShop', opener); setTimeout(() => renderShop('#loPacks'), 30) }
    else if (a === 'rew') { renderRew(); open('loRew', opener) }
    else if (a === 'open') X.openChests();
    else if (a === 'surv') { renderSurv(); open('loSurv', opener) }
    else if (a === 'survgo') survStart();
    else if (a === 'enbuy') buySoft('energy');
    else if (a === 'name') { const i = $('loNm'), v = i ? i.value.trim().replace(/\s+/g, ' ') : ''; if (!NAME.test(v)) { $('msg').hidden = false; const er = $('loNmE'); if (er) er.textContent = 'Use 3 to 16 letters or numbers. Spaces, dots and dashes go in the middle.'; return 'keep' } rb.lo.name = v; X.persist(); X.track('lb_name', {}); renderSurv(); open('loSurv', opener); const nb = $('loSurvB').querySelector('[data-rename]'); nb && nb.focus() }
  }

  // ================= home entry points: buttons appear only when open =================
  function sideBtn(id, cls, img, label) { const b = document.createElement('button'); b.className = 'sb lo-sb ' + cls; b.id = id; b.innerHTML = '<span class="ib"><img src="' + img + '" alt=""></span><span class="sl">' + label + '</span><b class="bdg" hidden></b>';  return b }
  const sides = { loShopS: ['shop', 'art/ui/side-shop.webp', 'Shop', 'r', () => { renderShop(); open('loShop') }, OPEN.shop],
    loSurvS: ['surv', 'art/ui/side-rows.webp', 'Rising rows', 'l', () => { renderSurv(); open('loSurv') }, OPEN.surv] };
  function sideRender() {
    for (const [id, [cls, img, label, side, fn, ok]] of Object.entries(sides)) {
      let b = $(id); const host = document.querySelector('.side.' + side);
      if (!ok() || !host) { if (b) b.hidden = true; continue }
      if (!b) { b = sideBtn(id, cls, img, label); b.onclick = fn; host.appendChild(b); if (id === 'loSurvS') b.setAttribute('aria-label', 'Rising rows') } b.hidden = false;
      const n = id === 'loShopS' ? (rb.lo.buy.free !== dayNow() ? 1 : 0) : (rb.lo.lbw && !rb.lo.lbc[rb.lo.lbw.w] ? 1 : 0), bd = b.querySelector('.bdg'); bd.hidden = !n; bd.textContent = n;
      b.setAttribute('aria-label', label + (n ? (id === 'loShopS' ? ', free daily supply waiting' : ', weekly reward waiting') : ''));
    }
    // Rewards: tasks, track nodes, supply drop and chests on one badge
    const cb = $('chestN'); if (cb) { const n = rewardsBadge(); cb.hidden = !n; cb.textContent = n; const r = $('chestB'); r && r.setAttribute('aria-label', 'Tasks' + (n ? ', ' + n + ' waiting' : '')) }
    if (X.sideLayout) X.sideLayout();
  }
  function rewards() { renderRew(); open('loRew') }
  // the Nova balance on the top bar opens the shop once it exists
  function topRender() { const q = $('mQ'); if (q) q.textContent = rb.q >= 1e4 ? (rb.q / 1e3).toFixed(rb.q >= 1e5 ? 0 : 1) + 'K' : fmt(rb.q) }
  setInterval(() => { if (!$('loRew').hidden && !$('loRew').contains(document.activeElement)) renderRew(); if (!$('menu').hidden) sideRender() }, 15000);

  norm(); day(); X.persist();
  return {
    partsTotal: () => Object.values(rb.lo.parts).reduce((a, b) => a + (b | 0), 0),
    ECON, DIRS, PRODUCTS, note, won, started, levelUp, xp, chestExtra, chestApply, chestItems, mul, shields, nextBuy, upReady, renderUp, upClick,
    sideRender, topRender, rewards, rewardsBadge, act, survEnd, survOn: () => survOn, open, renderShop, renderRew, renderSurv, OPEN,
    enBuyBtn: () => { if (!OPEN.shop()) return ''; const i = enBuys(), c = ECON.shop.energy.q[i]; return c ? '<button class="btn lo-violet" data-a="lo-enbuy"><img src="art/icons/cur-nova.webp" alt="" style="width:26px;height:26px;margin:-4px 0">' + c + ' for +' + ECON.shop.energy.n + ' energy</button>' : '' },
    pid: () => PID, clock,
    test: { day, drop, claimTask, claimNode, bump, addPts, upDir, canUp, dirCost, buySoft, buyReal, lbPost, lbGet, PROD, grant, rollParts, survStart, setName: n => { rb.lo.name = n }, weekKey, lastWeek, lbClaimCheck, lbClaim, dayNow }
  };
};
