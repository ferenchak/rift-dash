// Rift Breaker: the base (story v3, docs/story-v3-meteors.md sections 7-11).
// A station that grows between flights: hangar (ships and cores), storage (materials that grow slowly),
// Earth uplink (shipments for stargold), foundry (alloys), defence ring (meteor showers),
// mission board (daily and weekly crew requests) and raid dock (timed raids for energy). Station supplies are earned in play and can’t be
// sold or cashed out.
// index.html calls window.RiftBase(api) inside its closure; this file owns the data, the save fields and the base screen.
window.RiftBase = function (X) {
  'use strict';
  const rb = X.rb, $ = id => document.getElementById(id);

  // ================= ECON: every number of the base economy in one place =================
  const ECON = {
    unlockLvl: 20,                       // old saves: the base was open after the Belt (stage 2)
    unlockPlvl: 3,                       // now it opens at player level 3
    plainChance: .4,                     // a plain rock leaves 1 common material 40% of the time
    // ore rocks (code v) by kind: [material, count]; the rest of the v rocks give 2 of their common material
    ore: { 'g-sgra-4': [['dust', 1], ['metal', 2]], 'g-lmc-4': [['oliv', 1], ['ice', 2]], 'g-and-4': [['diam', 1], ['stone', 2]], 'm-carbon': [['stone', 2]], 'm-platinum': [['plat', 1], ['metal', 1]], 'm-pallasite': [['oliv', 1], ['metal', 1]],
      'm-ammonia': [['ice', 3]], 'm-ice-core': [['dust', 1], ['ice', 1]], 'm-presolar': [['dust', 1]], 'm-diamond': [['diam', 1], ['stone', 1]] },
    drill: [['metal', 3]],               // an iron rock the miner drills through
    boss: [[['metal', 4], ['plat', 1]], [['metal', 6], ['plat', 2], ['oliv', 2]], [['ice', 8], ['dust', 1], ['diam', 1]], [['stone', 6], ['diam', 2], ['dust', 2]], [['metal', 6], ['diam', 2], ['dust', 3]],
      [['metal', 8], ['dust', 3]], [['ice', 8], ['oliv', 3], ['plat', 1]], [['stone', 8], ['diam', 3], ['dust', 2]]],   // 5-7: galaxy chapters
    value: { stone: 2, metal: 4, ice: 4 },          // credits per unit shipped to Earth
    cap: [0, 150, 400, 1000], rareCap: [0, 40, 100, 200],   // storage room per material, by storage level
    growth: [0, .01, .015, .02],         // hydroponics and refinery: common stock grows this much per real hour
    growthMaxH: 24,                      // growth while away counts at most 24 hours
    cargo: [                             // uplink level needed, units packed, minutes in flight, blueprints, credit bonus
      { k: 'crate', n: 'Supply crate', lv: 1, units: 30, min: 10, bp: 1, bonus: 1 },
      { k: 'hold', n: 'Cargo hold', lv: 2, units: 80, min: 30, bp: 2, bonus: 1.1 },
      { k: 'freighter', n: 'Full freighter', lv: 3, units: 200, min: 60, bp: 4, bonus: 1.25 }],
    uplinkSpeed: [1, 1, 1, .75],         // uplink level 3 flies 25% faster
    starter: { cr: 150, bp: 0, mat: { stone: 60, metal: 40, ice: 20, plat: 1, oliv: 2 } },   // first visit, for saves from before the base
    // cost of each level in credits, blueprints and mined materials (level 1 of hangar, storage, uplink, missions comes with the base)
    module: {
      hangar: [null, null, { cr: 180, bp: 1, metal: 40, stone: 30 }, { cr: 480, bp: 3, metal: 90, plat: 2 }],
      storage: [null, null, { cr: 150, stone: 60 }, { cr: 420, bp: 2, stone: 120, metal: 40 }],
      uplink: [null, null, { cr: 210, bp: 1, metal: 30, ice: 30 }, { cr: 540, bp: 2, metal: 80, plat: 1 }],
      foundry: [null, { cr: 240, stone: 40, metal: 20 }, { cr: 360, bp: 2, metal: 60, oliv: 1 }, { cr: 660, bp: 4, metal: 120, diam: 1 }],
      defence: [null, { cr: 300, bp: 1, stone: 60 }, { cr: 480, bp: 2, metal: 60, stone: 60 }, { cr: 780, bp: 4, metal: 120, diam: 1 }],
      missions: [null, null, { cr: 270, bp: 1, stone: 40 }, { cr: 600, bp: 3, ice: 60, oliv: 1 }],
      raids: [null, { cr: 360, bp: 2, metal: 40, ice: 20 }, { cr: 540, bp: 3, metal: 80, ice: 40 }, { cr: 840, bp: 5, plat: 2, dust: 1 }] },
    // one build drone: a module takes real time to build (by the level it reaches); it can only be sped up by waiting
    buildMs: [0, 60e3, 10 * 60e3, 45 * 60e3],
    // player level needed to build a module's first level, and to raise any module to level 2 and 3
    plvl: { first: { foundry: 4, defence: 5, raids: 6 }, up: [0, 0, 4, 7] },
    // mission board: 3 daily missions (4 from level 2), 1 weekly; level 3 gives rerolls. Every reward is finite per day/week.
    missions: { daily: [0, 3, 4, 4], rerolls: [0, 0, 0, 2],
      reward: { cr: [50, 80], mat: [18, 30], bpCr: 25, rare: .08, en: 5 },   // a daily pays stargold, or common material, or 50 stargold; 8% add 1 rare; each also gives 5 energy
      weekly: { cr: 200, bp: 2, mat: 40, rare: 1, en: 10 } },
    // raid dock: 3 raids a week, 3 linked levels each, one attempt costs raidEn energy
    fuel: { in: { ice: 12 }, cap: [0, 3, 4, 6], start: 1 },   // v5r3: no more fuel cells; kept only to migrate old tanks
    raidEn: 6,                                                // a raid attempt costs 6 energy (each old fuel cell became 6 energy)
    raid: { parts: 3, par: 80, hard: [0, 4, 5, 6],                        // par seconds per part; rock hardness by tier
      loot: [null, { cr: 80, metal: 15, stone: 15 }, { cr: 120, metal: 25, ice: 15, bp: 1 }, { cr: 180, metal: 30, stone: 20, bp: 2 }],
      rare: [0, .25, .5, 1], time: [.6, 1.5], lossStep: .15, lossMin: .5, full: 2, after: .3 },   // full loot for the first 2 clears of a raid a week, then 30%, no blueprints or rares
    gate: { lvl: 50 },                                                    // the long-range ship and the relay gate open after level 50
    shower: { delayH: 4, graceH: 72, loss: .15, armourFull: 6, win: { cr: 60, mat: { stone: 10, metal: 6 } } },
    refit3: { hull: 'comp', thr: 'osteel', cra: 'pmesh', shd: 'dplate' }   // tier 3 refits also need one alloy
  };

  // v5r3: blueprints are folded into stargold (BPX each). Every cost and reward that named blueprints is turned into stargold here, once.
  const BPX = X.BPX || 25, foldBp = o => { if (o && o.bp) { o.cr = (o.cr || 0) + o.bp * BPX; delete o.bp } return o };
  for (const k in ECON.module) ECON.module[k].forEach(foldBp); ECON.raid.loot.forEach(foldBp); foldBp(ECON.missions.weekly); foldBp(ECON.starter);
  const MATS = [
    { k: 'stone', n: 'Chondrite stone', c: '#b8a890' }, { k: 'metal', n: 'Iron-nickel', c: '#9aa4b0' }, { k: 'ice', n: 'Water ice', c: '#bfe6f8' },
    { k: 'plat', n: 'Platinum', c: '#f4f0e8', rare: 1 }, { k: 'oliv', n: 'Olivine', c: '#b8d84a', rare: 1 },
    { k: 'diam', n: 'Nanodiamonds', c: '#e8f8ff', rare: 1 }, { k: 'dust', n: 'Presolar dust', c: '#d8c8ff', rare: 1 }];
  // icons: art/cosmic/res-<k>.webp (art-src/cosmic); a coloured dot until they load
  const resIco = (k, sz) => '<img class="resi" src="art/cosmic/res-' + k + '.webp" alt="" width="' + (sz || 22) + '" height="' + (sz || 22) + '">';
  const MAT = Object.fromEntries(MATS.map(m => [m.k, m]));
  // the common material each rock class leaves
  const CLS = { dust: 'stone', stone: 'stone', crust: 'stone', basalt: 'stone', carbon: 'stone', tholin: 'stone', glass: 'stone', shard: 'stone',
    debris: 'metal', iron: 'metal', stonyiron: 'metal', key: 'metal', ore: 'metal', pallasite: 'metal',
    ice: 'ice', comet: 'ice', oreice: 'ice', volatile: 'ice' };
  const ICE = new Set(['ice', 'comet', 'oreice']), METAL = new Set(['iron', 'stonyiron', 'debris', 'pallasite', 'basalt']);

  const ALLOYS = [
    { k: 'comp', n: 'Basalt composite', c: '#a89888', lv: 1, in: { stone: 12, metal: 4 }, use: 'Hull tier 3, the miner, 1 point of armour' },
    { k: 'osteel', n: 'Olivine steel', c: '#b8d84a', lv: 1, in: { metal: 6, oliv: 1 }, use: 'Thrusters tier 3, the interceptor' },
    { k: 'cryo', n: 'Cryo steel', c: '#9fe0ff', lv: 1, in: { metal: 4, ice: 8 }, use: 'The thermal core, the ice cutter' },
    { k: 'pmesh', n: 'Platinum mesh', c: '#f4f0e8', lv: 2, in: { metal: 4, plat: 1 }, use: 'Cradle tier 3, the magnetic core' },
    { k: 'dplate', n: 'Diamond plate', c: '#e8f8ff', lv: 2, in: { stone: 10, diam: 1 }, use: 'Shield tier 3, 2 points of armour' },
    { k: 'sglass', n: 'Stardust glass', c: '#d8c8ff', lv: 3, in: { ice: 6, dust: 1 }, use: 'The gravity core' }];
  const ALLOY = Object.fromEntries(ALLOYS.map(a => [a.k, a]));

  // ships: a stat preset on the paddle, on top of the refit parts. w = width, thr = steer speed, cargo = salvage multiplier
  const SHIPS = [
    { k: 'skiff', n: 'Breaker skiff', d: 'Balanced. The skiff you launched from the Long Shot.', w: 1, thr: 1, lv: 1, cost: null },
    { k: 'hauler', n: 'Hauler', d: 'Wide and slow. Easy catches, 25% more parts.', w: 1.25, thr: .8, cargo: 1.25, lv: 1, cost: { stone: 40, metal: 30 } },
    { k: 'interceptor', n: 'Interceptor', d: (typeof matchMedia === 'function' && matchMedia('(pointer:coarse)').matches) ? 'Narrow and fast. Double-tap to dash.' : 'Narrow and fast. Shift or double-tap to dash.', w: .82, thr: 1.3, dash: 1, lv: 2, cost: { metal: 40, osteel: 2 } },
    { k: 'miner', n: 'Miner', d: 'Drills through one iron rock a level for 3 metal. One shield fewer.', w: 1, thr: .95, drill: 1, shd: -1, lv: 2, cost: { metal: 60, comp: 1 } },
    { k: 'cutter', n: 'Ice cutter', d: 'Heated hull. Ice rocks take one extra hit of damage.', w: .95, thr: 1.05, ice: 1, lv: 3, cost: { ice: 40, cryo: 2 } },
    { k: 'long', n: 'Long-range', d: 'Light hull, big fuel tanks. The only ship that can fly through the ring.', w: .9, thr: 1.1, lv: 1, cost: { cr: 400 + 6 * BPX, metal: 40 }, story: 1 }];
  const CORES = [
    { k: 'plasma', n: 'Plasma core', d: 'Balanced. Good against stone.', tint: null, lv: 1, cost: null },
    { k: 'iron', n: 'Iron slug', d: 'Heavy and slow: 2 damage a hit, 3 against metal rocks.', tint: '#9aa4b0', speed: .86, lv: 1, cost: { metal: 50 } },
    { k: 'shard', n: 'Shatter core', d: 'Splits into three on its first hit after a catch.', tint: '#bff6ef', lv: 1, cost: { stone: 40, plat: 1 } },
    { k: 'thermal', n: 'Thermal core', d: 'Melts through one ice rock after each catch.', tint: '#ff5d3a', lv: 2, cost: { ice: 30, cryo: 1 } },
    { k: 'magnet', n: 'Magnetic core', d: 'Pulls falling ore and power-ups to your skiff.', tint: '#d8c8ff', lv: 2, cost: { pmesh: 1, metal: 20 } },
    { k: 'gravity', n: 'Gravity core', d: 'Bends gently towards the nearest rock. Hard to lose.', tint: '#7f9cff', lv: 3, cost: { sglass: 1, oliv: 2 } },
    { k: 'void', n: 'Void core', d: 'Sees through the flares of the dark. Opens after the story.', tint: '#3e2f72', lv: 9, cost: null, later: 1 }];
  const SHIP = Object.fromEntries(SHIPS.map(s => [s.k, s])), CORE = Object.fromEntries(CORES.map(c => [c.k, c]));

  // station modules and where they sit on the map (x, y as a share of the map). crew from story v2.
  const MODS = [
    { k: 'hangar', n: 'Hangar', x: .5, y: .82, crew: 'nyx', line: 'Nyx keeps the ships warm. Pick one, then pick its core.' },
    { k: 'storage', n: 'Storage', x: .19, y: .6, crew: 'gully', line: 'Gully runs the bins. Stone, metal and ice grow a little each hour in the hydroponics and refinery.' },
    { k: 'uplink', n: 'Earth uplink', x: .5, y: .17, crew: 'quill', line: 'Quill aims the dish home. Earth pays for cargo in stargold.' },
    { k: 'foundry', n: 'Foundry', x: .81, y: .6, crew: 'bo', line: 'Bo melts metal with rare finds into alloys for tier 3 refits, new ships, cores and armour.' },
    { k: 'missions', n: 'Task board', x: .19, y: .27, crew: 'quill', line: 'Quill pins the crew’s requests here. New ones every day, a bigger one every week.' },
    { k: 'raids', n: 'Run dock', x: .81, y: .27, crew: 'nyx', line: 'Nyx flies you into one dense field on a clock: three levels back to back, a big haul or nothing.' },
    { k: 'defence', n: 'Defence ring', x: .5, y: .5, crew: 'rook', ring: 1, line: 'Rook watches the sky. Alloy armour on the ring decides how much a meteor shower takes from storage.' }];
  const MOD = Object.fromEntries(MODS.map(m => [m.k, m]));

  // ================= save: new fields with defaults; old saves keep working =================
  function norm() {
    const m = rb.mat = Object.assign({}, rb.mat && typeof rb.mat === 'object' ? rb.mat : {});
    for (const x of MATS) m[x.k] = Math.max(0, Math.floor(+m[x.k] || 0));
    const b = rb.base = Object.assign({}, rb.base && typeof rb.base === 'object' ? rb.base : {});
    b.on = b.on ? 1 : 0; b.cr = Math.max(0, Math.floor(+b.cr || 0)); b.bp = Math.max(0, Math.floor(+b.bp || 0));
    // one pool of credits and blueprints for the whole game: they live in rb.bit and rb.eth (old save keys); the base's own move in once
    if (!b.cur2) { rb.bit = (+rb.bit || 0) + b.cr; rb.eth = (+rb.eth || 0) + b.bp; b.cr = b.bp = 0; b.cur2 = 1 }
    if (b.bld && !(b.bld.end > 0 && MOD[b.bld.k])) b.bld = null;
    b.mod = Object.assign({ hangar: 1, storage: 1, uplink: 1, foundry: 0, defence: 0, missions: 1, raids: 0 }, b.mod || {});
    for (const k in b.mod) b.mod[k] = Math.max(0, Math.min(3, b.mod[k] | 0));
    for (const k of ['hangar', 'storage', 'uplink', 'missions']) b.mod[k] = Math.max(1, b.mod[k]);
    b.ms = b.ms && typeof b.ms === 'object' && Array.isArray(b.ms.list) ? b.ms : { d: '', list: [], rr: 0, wk: '', w: null };
    const R = b.raid = Object.assign({ fuel: 0, best: {}, clr: {}, wk: '', sel: 0, tier: 1 }, b.raid && typeof b.raid === 'object' ? b.raid : {});
    R.fuel = Math.max(0, R.fuel | 0); if (R.fuel > 0 && X.energy) { X.energy(R.fuel * ECON.raidEn); R.fuel = 0 }   // v5r3: fuel cells become energy
    R.best = Object.assign({}, R.best); R.clr = Object.assign({}, R.clr); R.sel = Math.max(0, Math.min(2, R.sel | 0)); R.tier = Math.max(1, Math.min(3, R.tier | 0));
    b.ships = Array.isArray(b.ships) ? b.ships.filter(k => SHIP[k]) : []; if (!b.ships.includes('skiff')) b.ships.unshift('skiff');
    b.cores = Array.isArray(b.cores) ? b.cores.filter(k => CORE[k]) : []; if (!b.cores.includes('plasma')) b.cores.unshift('plasma');
    if (!b.ships.includes(b.ship)) b.ship = 'skiff'; if (!b.cores.includes(b.core)) b.core = 'plasma';
    b.alloy = Object.assign({}, b.alloy || {}); for (const a of ALLOYS) b.alloy[a.k] = Math.max(0, b.alloy[a.k] | 0);
    b.arm = Math.max(0, Math.min(6, b.arm | 0)); b.frac = Object.assign({}, b.frac || {}); b.seen = Object.assign({}, b.seen || {});
    if (b.out && !(b.out.end > 0 && b.out.at > 0 && b.out.p)) b.out = null;
    const t0 = Date.now() + (b.skew || 0);
    if (b.out && b.out.end - t0 > 2 * 36e5) { const d = b.out.end - b.out.at; b.out.at = t0; b.out.end = t0 + Math.min(d, 36e5) }
  }
  norm();

  const plvl = () => X.plvl ? X.plvl() : 99;
  const unlocked = () => !!(rb.base.on || rb.lvl >= ECON.unlockLvl || plvl() >= ECON.unlockPlvl);
  const lv = k => rb.base.mod[k] | 0;
  const cap = k => (MAT[k].rare ? ECON.rareCap : ECON.cap)[lv('storage')];
  const ship = () => SHIP[rb.base.ship] || SHIPS[0], core = () => CORE[rb.base.core] || CORES[0];
  const nm = (k, v) => MAT[k] ? MAT[k].n.toLowerCase() : ALLOY[k] ? ALLOY[k].n.toLowerCase() : k === 'cr' ? 'stargold' : k === 'bp' ? (v === 1 ? 'blueprint' : 'blueprints') : k === 'en' ? 'energy' : k;
  const costTxt = c => Object.entries(c).map(([k, v]) => v + ' ' + nm(k, v)).join(', ');
  const stock = k => k === 'cr' ? rb.bit : k === 'bp' ? rb.eth : MAT[k] ? rb.mat[k] : rb.base.alloy[k] | 0;
  const short = c => { for (const [k, v] of Object.entries(c || {})) if (stock(k) < v) return v - stock(k) + ' more ' + nm(k, v - stock(k)); return '' };
  function pay(c) {
    if (short(c)) return false;
    for (const [k, v] of Object.entries(c)) { if (k === 'cr') rb.bit -= v; else if (k === 'bp') rb.eth -= v; else if (MAT[k]) rb.mat[k] -= v; else rb.base.alloy[k] -= v }
    return true;
  }

  // ================= salvage during a level =================
  // every unit also goes on G.matFx (kind, count, where it broke) so index.html can fly it to the HUD
  let at = null;
  function add(G, k, n) { const M = G.mat || (G.mat = {}); M[k] = (M[k] || 0) + n; if (at) (G.matFx || (G.matFx = [])).push({ k, n, c: MAT[k].c, x: at[0], y: at[1] });
    if (MAT[k].rare && !rb.base.seen[k]) { rb.base.seen[k] = 1; X.toast(MAT[k].n + ' found', MAT[k].c, 'A rare find. It goes to your station storage.', 1) } }
  function salvage(G, k) {
    if (!G || G.mode === 'duel') return;
    at = [k.x + k.w / 2, k.y + k.h / 2]; try { salvage1(G, k) } finally { at = null }
  }
  function salvage1(G, k) {
    if (k.k === 'B') { for (const [m, n] of ECON.boss[Math.min(ECON.boss.length - 1, G.L.w)]) add(G, m, n); return }
    const kd = k.kind; if (!kd) return;
    if (k.drilled) { for (const [m, n] of ECON.drill) add(G, m, n); return }
    if (k.k === 'v') { const t = ECON.ore[kd.id]; if (t) for (const [m, n] of t) add(G, m, n); else add(G, CLS[kd.cls] || 'stone', 2); if (G.core && G.core.k === 'magnet') add(G, 'metal', 1); return }
    if (Math.random() < ECON.plainChance) add(G, CLS[kd.cls] || 'stone', 1);
  }
  // put a level's salvage into storage (hauler bonus, storage room). Returns what actually went in.
  function bank(G) {
    const M = G && G.mat; if (!M) return {};
    const mult = (G.ship && G.ship.cargo) || 1, got = {};
    for (const k in M) { const n = Math.round(M[k] * (MAT[k].rare ? 1 : mult)), room = Math.max(0, cap(k) - rb.mat[k]), put = Math.min(n, room); rb.mat[k] += put; got[k] = put }
    G.matBanked = got; G.mat = null; return got;
  }
  const isIce = k => !!(k.kind && ICE.has(k.kind.cls)), isMetal = k => k.k === 'l' || !!(k.kind && METAL.has(k.kind.cls));

  // ================= time: storage growth, shipments and showers =================
  const now = () => Date.now() + (rb.base.skew || 0);   // skew is only moved by the #test fast-forward
  let grewNote = null;
  function tick() {
    if (!unlocked() || !rb.base.starter) return;   // growth and showers start with the first visit
    const b = rb.base, t = now();
    if (!b.tick || !(b.tick > 0)) b.tick = t;
    if (!(b.since > 0)) b.since = t;
    // a clock set back does not move the mark back: growth waits until real time passes the last tick again
    const h = Math.min(ECON.growthMaxH, Math.max(0, (t - b.tick) / 36e5)), r = ECON.growth[lv('storage')], grew = {};
    if (h > 0) {
      for (const k of ['stone', 'metal', 'ice']) {
        const f = (b.frac[k] || 0) + rb.mat[k] * r * h, n = Math.floor(f); b.frac[k] = f - n;
        const put = Math.max(0, Math.min(n, cap(k) - rb.mat[k])); if (put) { rb.mat[k] += put; grew[k] = put }
      }
      if (h >= 1 && Object.keys(grew).length) grewNote = grew;
    }
    b.tick = Math.max(b.tick, t);
    finishBuild();
    // one shower warning a day, from the second day of the station on; if nobody answers it, it hits a few hours later
    // and the armour decides the loss. During the first days (grace) a shower only warns: nothing is lost.
    const d = X.today();
    if ((!b.shw || b.shw.d !== d) && new Date(b.since).toLocaleDateString('sv') !== d) b.shw = { d, at: t + ECON.shower.delayH * 36e5, st: 'warn' };
    if (b.shw && b.shw.st === 'warn' && b.shw.at - t > ECON.shower.delayH * 36e5) b.shw.at = t + ECON.shower.delayH * 36e5;   // clock set back
    if (b.shw && b.shw.st === 'warn' && t >= b.shw.at) brace(true);
    X.persist();
  }
  const armMax = () => lv('defence') * 2;
  const graceLeft = () => Math.max(0, (rb.base.since || now()) + ECON.shower.graceH * 36e5 - now());
  const lossShare = () => graceLeft() > 0 ? 0 : ECON.shower.loss * Math.max(0, 1 - Math.min(rb.base.arm, armMax()) / ECON.shower.armourFull);
  function brace(auto) {
    const s = rb.base.shw; if (!s || s.st !== 'warn') return;
    const f = lossShare(), lost = {};
    for (const k of ['stone', 'metal', 'ice']) { const n = Math.floor(rb.mat[k] * f); if (n) { rb.mat[k] -= n; lost[k] = n } }
    s.st = 'hit'; s.lost = lost; s.auto = auto ? 1 : 0; s.grace = graceLeft() > 0 ? 1 : 0; X.track('shower_brace', { armour: rb.base.arm, auto: !!auto }); X.persist();
  }
  function showerWon() {
    const s = rb.base.shw; if (!s || s.st !== 'warn') return null;
    s.st = 'won'; const W = ECON.shower.win; rb.bit += W.cr; for (const k in W.mat) rb.mat[k] = Math.min(cap(k), rb.mat[k] + W.mat[k]);
    X.persist(); return W;
  }

  // ================= actions =================
  function cargoPack(c) {   // packs the fullest common bins first, in proportion to stock
    const ks = ['stone', 'metal', 'ice'].filter(k => rb.mat[k] > 0), tot = ks.reduce((a, k) => a + rb.mat[k], 0);
    if (tot < c.units) return null;
    const p = {}; let left = c.units;
    ks.sort((a, b) => rb.mat[b] - rb.mat[a]).forEach((k, i) => { const n = i === ks.length - 1 ? left : Math.min(left, Math.round(c.units * rb.mat[k] / tot)); p[k] = n; left -= n });
    for (const k in p) if (p[k] > rb.mat[k]) return null;
    const cr = Math.round(Object.entries(p).reduce((a, [k, n]) => a + n * ECON.value[k], 0) * c.bonus);
    return { p, cr: cr + c.bp * BPX, bp: 0, ms: Math.round(c.min * 6e4 * ECON.uplinkSpeed[lv('uplink')]) };
  }
  function send(ck) {
    const c = ECON.cargo.find(x => x.k === ck); if (!c || rb.base.out || lv('uplink') < c.lv) return false;
    const P = cargoPack(c); if (!P) return false;
    for (const k in P.p) rb.mat[k] -= P.p[k];
    const t = now(); rb.base.out = { k: c.k, at: t, end: t + P.ms, cr: P.cr, bp: P.bp, p: P.p };
    X.track('shipment_sent', { cargo: c.k, credits: P.cr }); note('cargo'); X.persist(); X.sfx(220, .9, 'sine', .05, 880); return true;
  }
  function unload() {
    const o = rb.base.out; if (!o || now() < o.end) return false;
    rb.bit += o.cr + (o.bp | 0) * BPX; o.cr += (o.bp | 0) * BPX; o.bp = 0; rb.base.out = null; rb.base.sent = (rb.base.sent | 0) + 1;
    X.track('shipment_received', { credits: o.cr, blueprints: o.bp }); X.persist(); X.sfx(660, .3, 'triangle', .06, 1320); return o;
  }
  function make(ak) {
    const a = ALLOY[ak]; if (!a || lv('foundry') < a.lv || !pay(a.in)) return false;
    rb.base.alloy[ak]++; X.track('alloy_made', { alloy: ak }); note('alloy'); X.persist(); X.sfx(330, .25, 'sawtooth', .05, 660); return true;
  }
  // the player level a module's next level asks for (0 = open)
  const gateFor = mk => { const L = lv(mk); return L ? ECON.plvl.up[L + 1] || 0 : ECON.plvl.first[mk] || 0 };
  const building = () => rb.base.bld || null;
  // building: pay now, the drone works for ECON.buildMs; the module keeps working at its old level until done
  function upgrade(mk) {
    const L = lv(mk), c = ECON.module[mk] && ECON.module[mk][L + 1]; if (!c || rb.base.bld || plvl() < gateFor(mk) || !pay(c)) return false;
    const t = now(); rb.base.bld = { k: mk, lv: L + 1, at: t, end: t + ECON.buildMs[L + 1] };
    X.track('module_build_started', { module: mk, level: L + 1 }); X.persist(); X.sfx(330, .3, 'sawtooth', .05, 990); return true;
  }
  function finishBuild() {
    const B = rb.base.bld; if (!B || now() < B.end) return null;
    rb.base.bld = null; rb.base.mod[B.k] = Math.max(lv(B.k), B.lv); 
    X.track('module_built', { module: B.k, level: B.lv }); X.xp && X.xp(20 * B.lv, 'build'); X.persist();
    X.toast(MOD[B.k].n + ' level ' + B.lv, '#4fd6c8', 'The build drone is free again.'); return B;
  }
  function own(list, k, D, ev) {
    const b = rb.base, have = b[list].includes(k), it = D[k]; if (!it || it.later || (it.story && !X.storyDone())) return false;
    if (!have) { if (lv('hangar') < it.lv || !it.cost || !pay(it.cost)) return false; b[list].push(k); X.track(ev === 'ship' ? 'ship_built' : 'core_built', { k }) }
    b[ev] = k; X.track(ev === 'ship' ? 'ship_selected' : 'core_selected', { [ev]: k }); X.persist(); return true;
  }
  const pickShip = k => own('ships', k, SHIP, 'ship'), pickCore = k => own('cores', k, CORE, 'core');
  function fitArmour(ak) {
    const pts = { comp: 1, dplate: 2 }[ak]; if (!pts || !lv('defence') || rb.base.arm >= armMax() || !(rb.base.alloy[ak] > 0)) return false;
    rb.base.alloy[ak]--; rb.base.arm = Math.min(armMax(), rb.base.arm + pts); X.track('armour_fitted', { alloy: ak, armour: rb.base.arm }); X.persist(); return true;
  }
  function starter() {
    if (rb.base.starter) return null; rb.base.starter = 1; rb.base.on = 1; const S = ECON.starter;
    rb.bit += S.cr; rb.eth += S.bp; for (const k in S.mat) rb.mat[k] = Math.min(cap(k), rb.mat[k] + S.mat[k]); X.persist(); return S;
  }

  // ================= mission board: daily and weekly requests from the crew, tied to real play =================
  function seeded(str) { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296 } }
  const weekOf = d => { const t = new Date(d + 'T12:00'); t.setDate(t.getDate() - (t.getDay() + 6) % 7); return t.toLocaleDateString('sv') };   // the Monday of a local date
  const CLSN = { stone: 'stone', metal: 'metal', ice: 'ice' };
  // each kind: who asks, in their voice (short), and what counts
  const MKIND = {
    break: { who: { stone: ['gully', 'Stone sells by the tonne. Break me a heap, pilot.'], metal: ['bo', 'The foundry is hungry. Metal rocks, please. Many.'], ice: ['bo', 'Ice keeps the hull cool. Bring me some, gently.'] },
      t: m => 'Break ' + m.n + ' ' + m.x + ' rocks', d: [20, 35], w: 150 },
    catch: { who: [['gully', 'Ore in the hand beats ore in the rock. Catch it.'], ['spark', 'Every charge I fill is a trick I keep. More ore.']], t: m => 'Catch ' + m.n + ' ore', d: [25, 40], w: 200 },
    clean: { who: [['rook', 'By the book: come home with every core you took.'], ['rook', 'One clean run. No losses. By the book.']], t: m => m.n > 1 ? 'Clear ' + m.n + ' levels without losing a core' : 'Clear a level without losing a core', d: [1, 1], w: 4 },
    stage: { who: [['quill', 'My map of that stage has gaps. Fly it again for me.'], ['nyx', 'Take the new gear out where it counts.']],
      t: m => (m.n > 1 ? 'Clear ' + m.n + ' levels' : 'Clear a level') + ' in ' + X.stageName(m.x.s) + (m.x.ship ? ' in the ' + SHIP[m.x.ship].n.toLowerCase() : m.x.core ? ' with the ' + CORE[m.x.core].n.toLowerCase() : ''), d: [1, 1], w: 5 },
    cargo: { who: [['quill', 'Earth wants proof we’re alive. Send them a cargo.'], ['forge', 'Earth control here. The labs want samples. Ship a cargo.']], t: m => m.n > 1 ? 'Send ' + m.n + ' cargos to Earth' : 'Send a cargo to Earth', d: [1, 1], w: 3 },
    alloy: { who: [['bo', 'The furnace is warm. Make something with it.']], t: m => 'Make ' + m.n + ' alloys at the foundry', d: [2, 3], w: 6 } };
  const rareOpen = () => ['plat', 'oliv'].concat(rb.lvl >= 30 ? ['diam', 'dust'] : []);
  function mkMission(seed, used, weekly) {
    const r = seeded(seed), pool = Object.keys(MKIND).filter(k => !used.includes(k) && (k !== 'alloy' || lv('foundry') > 0));
    const k = pool[Math.floor(r() * pool.length)] || 'catch', K = MKIND[k], m = { k, p: 0, got: 0, wk: weekly ? 1 : 0 };
    if (k === 'break') { m.x = ['stone', 'metal', 'ice'][Math.floor(r() * 3)]; [m.crew, m.line] = K.who[m.x] }
    else { [m.crew, m.line] = K.who[Math.floor(r() * K.who.length)] }
    if (k === 'stage') { const open = Math.min(4, Math.floor(rb.lvl / 10)); m.x = { s: Math.floor(r() * (open + 1)) }; const sh = rb.base.ships.filter(s => s !== 'skiff'), co = rb.base.cores.filter(c => c !== 'plasma');
      if (sh.length && (r() < .5 || !co.length)) m.x.ship = sh[Math.floor(r() * sh.length)]; else if (co.length) m.x.core = co[Math.floor(r() * co.length)] }
    m.n = weekly ? K.w : K.d[0] + Math.floor(r() * (K.d[1] - K.d[0] + 1));
    if (k === 'break' || k === 'catch') m.n = Math.round(m.n / 5) * 5;
    const E = ECON.missions, rw = {};
    if (weekly) { const W = E.weekly, c = ['stone', 'metal', 'ice'][Math.floor(r() * 3)]; rw.cr = W.cr; rw.bp = W.bp; rw[c] = W.mat; const ro = rareOpen(); rw[ro[Math.floor(r() * ro.length)]] = W.rare; rw.en = W.en }
    else { const q = r(); if (q < .45) rw.cr = E.reward.cr[0] + Math.floor(r() * (E.reward.cr[1] - E.reward.cr[0] + 1)); else if (q < .8) rw[['stone', 'metal', 'ice'][Math.floor(r() * 3)]] = E.reward.mat[0] + Math.floor(r() * (E.reward.mat[1] - E.reward.mat[0] + 1)); else { rw.cr = E.reward.bpCr + BPX }
      if (r() < E.reward.rare) { const ro = rareOpen(); rw[ro[Math.floor(r() * ro.length)]] = 1 } rw.en = E.reward.en }
    m.r = rw; return m;
  }
  function ensureMs() {
    const M = rb.base.ms, d = X.today(), w = weekOf(d), slots = ECON.missions.daily[lv('missions')];
    // claimed slots are remembered by date (and week), so moving the device clock back and forth cannot pay a mission twice
    const D = M.done = M.done && typeof M.done === 'object' ? M.done : {}, was = m => { m.got = 1; m.p = m.n; return m };
    if (M.d !== d) { M.d = d; M.rr = 0; M.list = []; }
    while (M.list.length < slots) { const i = M.list.length, m = mkMission('ms' + d + '_' + i, M.list.map(m => m.k), 0); M.list.push(D[d + '_' + i] ? was(m) : m) }
    if (M.wk !== w || !M.w) { M.wk = w; M.w = mkMission('mw' + w, [], 1); if (D['w' + w]) was(M.w) }
    return M;
  }
  const msAll = () => { const M = ensureMs(); return M.list.concat([M.w]) };
  const ready = () => unlocked() ? msAll().filter(m => m.p >= m.n && !m.got).length : 0;
  // index.html and the base report play here: rock broken, ore caught, level cleared, cargo sent, alloy made
  function note(ev, a) {
    if (!unlocked()) return; a = a || {}; let hit = null;
    for (const m of msAll()) {
      if (m.got || m.p >= m.n) continue; let inc = 0;
      if (ev === 'rock' && m.k === 'break' && CLS[a.cls] === m.x) inc = 1;
      else if (ev === 'catch' && m.k === 'catch') inc = 1;
      else if (ev === 'clear' && !/duel|coop|shower/.test(a.mode)) {
        if (m.k === 'clean' && a.lost === 0) inc = 1;
        if (m.k === 'stage' && a.w === m.x.s && (!m.x.ship || a.ship === m.x.ship) && (!m.x.core || a.core === m.x.core)) inc = 1 }
      else if (ev === 'cargo' && m.k === 'cargo') inc = 1;
      else if (ev === 'alloy' && m.k === 'alloy') inc = 1;
      if (inc) { m.p = Math.min(m.n, m.p + inc); if (m.p >= m.n) hit = m }
    }
    if (hit) { X.toast('Task done', '#4fd6c8', MKIND[hit.k].t(hit) + '. Claim it on the task board.'); X.chip && X.chip() }
    if (ev !== 'rock' && ev !== 'catch') X.persist();
  }
  const rewardTxt = r => Object.entries(r).map(([k, v]) => (+v).toLocaleString('en') + ' ' + nm(k, v)).join(', ');
  function give(r) { const lost = {};
    for (const [k, v] of Object.entries(r)) { if (k === 'cr') rb.bit += v; else if (k === 'bp') rb.eth += v; else if (k === 'en') X.energy && X.energy(v); else if (MAT[k]) { const put = Math.min(v, Math.max(0, cap(k) - rb.mat[k])); rb.mat[k] += put; if (put < v) lost[k] = v - put } }
    return lost }
  function claim(i) {
    const all = msAll(), m = all[i]; if (!m || m.got || m.p < m.n) return false;
    m.got = 1; const M = rb.base.ms, D = M.done = M.done || {}; D[m.wk ? 'w' + M.wk : M.d + '_' + i] = 1;
    const ks = Object.keys(D).sort((a, b) => a.replace(/^w/, '').localeCompare(b.replace(/^w/, ''))); while (ks.length > 40) delete D[ks.shift()];
    const lost = give(m.r); X.track('mission_claimed', { kind: m.k, weekly: !!m.wk, crew: m.crew }); X.xp && X.xp(m.wk ? 60 : 25, 'mission');
    // a supply chest for the whole daily board, a rare one for the weekly
    let chest = null; if (m.wk) chest = 'rare'; else if (M.list.every(x => x.got)) chest = 'common'; if (chest && X.chest) X.chest(chest, 'missions');
    X.persist(); X.sfx(660, .3, 'triangle', .06, 1320); X.chip && X.chip();
    return { m, lost, chest };
  }
  function reroll(i) {
    const M = ensureMs(), m = M.list[i]; if (!m || m.got || m.p >= m.n || M.rr >= ECON.missions.rerolls[lv('missions')]) return false;
    M.rr++; M.list[i] = mkMission('ms' + M.d + '_r' + M.rr + '_' + i, M.list.map(x => x.k), 0); X.track('mission_reroll', { kind: m.k }); X.persist(); return true;
  }

  // ================= raid dock: three timed raids a week, fuel per attempt, a personal board =================
  const RMODS = { iron: { n: 'Dense iron', d: 'Iron rocks crowd the field' }, dark: { n: 'Low light', d: 'Only your core lights the field' }, fast: { n: 'Fast cores', d: 'Cores fly 20% faster' },
    drift: { n: 'Drifting rows', d: 'The rows bob up and down' }, crust: { n: 'Thick crust', d: 'Every rock takes one more hit' }, dry: { n: 'Dry field', d: 'No ore showers' }, lean: { n: 'Two cores', d: 'You start with two cores, not three' } };
  const RNAMES = ['Iron reef', 'Cinder lanes', 'Black shoal', 'Glass drift', 'Comet run', 'Hollow ring', 'Salt flats', 'Old quarry'];
  function raids() {
    const wk = weekOf(X.today()), r = seeded('raid' + wk), names = RNAMES.slice(), ks = Object.keys(RMODS), open = Math.min(4, Math.floor(rb.lvl / 10));
    return [0, 1, 2].map(i => { const n = names.splice(Math.floor(r() * names.length), 1)[0], mods = [];
      while (mods.length < 3) { const k = ks[Math.floor(r() * ks.length)]; if (!mods.includes(k)) mods.push(k) }
      return { id: wk + ':' + i, i, n, w: Math.floor(r() * (open + 1)), mods, seed: 'raid' + wk + '_' + i } });
  }
  const fuelCap = () => ECON.fuel.cap[lv('raids')];
  function makeFuel() {
    const R = rb.base.raid; if (!lv('foundry') || !lv('raids') || R.fuel >= fuelCap() || !pay(ECON.fuel.in)) return false;
    R.fuel++; X.track('fuel_made', { fuel: R.fuel }); X.persist(); X.sfx(330, .25, 'sawtooth', .05, 660); return true;
  }
  function startRaid(i, tier) {
    const R = rb.base.raid, def = raids()[i]; tier = tier || R.tier;
    if (!def || lv('raids') < tier || !X.enHave || X.enHave() < ECON.raidEn) return false;
    X.enUse(ECON.raidEn); R.sel = i; R.tier = tier; X.persist(); X.track('raid_started', { raid: def.n, tier, mods: def.mods.slice(0, tier >= 3 ? 3 : 2).join(',') });
    X.raid(def, tier); return true;
  }
  // a raid's mods by tier: two, or all three at tier 3
  const raidMods = (def, tier) => def.mods.slice(0, tier >= 3 ? 3 : 2);
  function finishRaid(def, tier, won, t, lost) {
    const R = rb.base.raid, E = ECON.raid; t = Math.max(1, Math.round(t));
    X.track('raid_finished', { raid: def.n, tier, won: !!won, time: t, lost });
    if (!won) { X.persist(); return null }
    const n = R.clr[def.id] | 0, full = n < E.full, f = Math.max(E.time[0], Math.min(E.time[1], E.par * E.parts / t)) * Math.max(E.lossMin, 1 - E.lossStep * lost) * (full ? 1 : E.after), rw = {};
    for (const [k, v] of Object.entries(E.loot[tier])) rw[k] = Math.max(1, Math.round(v * f));
    if (full && seeded(def.id + n + t)() < E.rare[tier]) rw[['plat', 'oliv', 'dust', 'diam', 'diam'][def.w] || 'plat'] = 1;
    const lostCap = give(rw); R.clr[def.id] = n + 1;
    { const ks = Object.keys(R.clr).sort(); while (ks.length > 30) delete R.clr[ks.shift()] }   // ten weeks of clears are plenty to stop replays
    const B = R.best[def.id] = (R.best[def.id] || []).concat([{ t, lost, tier }]).sort((a, b) => a.t - b.t).slice(0, 3);
    for (const id in R.best) if (id.split(':')[0] !== def.id.split(':')[0]) delete R.best[id];    // boards are per week
    X.persist(); return { rw, f, full, rank: B.findIndex(x => x.t === t && x.lost === lost) + 1, lostCap };
  }
  const clock = s => { s = Math.round(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0') };

  // ================= the base screen =================
  const UI = { sel: 'hangar', anim: null, iv: 0, cargo: 'crate' };
  const pips = n => '<span class="bpip" aria-hidden="true">' + [1, 2, 3].map(i => '<i' + (i <= n ? ' class="on"' : '') + '></i>').join('') + '</span>';
  const matDot = (c, big) => '<i class="mdot' + (big ? ' big' : '') + '" style="--mc:' + c + '" aria-hidden="true"></i>';
  const mins = ms => { const s = Math.max(0, Math.ceil(ms / 1000)); return s >= 3600 ? Math.floor(s / 3600) + ' h ' + Math.floor(s % 3600 / 60) + ' min' : s >= 60 ? Math.ceil(s / 60) + ' min' : s + ' s' };

  function open(sel) {
    if (!unlocked()) return false;
    const st = starter(); tick();
    if (sel && MOD[sel]) UI.sel = sel; else if (rb.base.out && now() >= rb.base.out.end) UI.sel = 'uplink'; else if (rb.base.shw && rb.base.shw.st === 'warn' && lv('defence')) UI.sel = 'defence'; else if (ready()) UI.sel = 'missions';
    X.show('base'); render(); X.track('base_opened', { first: !!st });
    if (st) X.toast('Station', '#e3b95c', 'Earth sent a starter crate: ' + (+st.cr).toLocaleString('en') + ' stargold and supplies.', 1);
    clearInterval(UI.iv); UI.iv = setInterval(() => { if ($('base').hidden) { clearInterval(UI.iv); return } if (rb.base.bld && finishBuild()) { render(); X.renderMenu(); return } if (rb.base.out || rb.base.bld) { renderBal(); if (UI.sel === 'uplink' || (rb.base.bld && rb.base.bld.k === UI.sel)) renderPanel(); if (ISO) isoTimers(); else draw() } }, 1000);
    requestAnimationFrame(() => { const f = $('baseHot').querySelector('[aria-pressed=true]'); if (f) f.focus({ preventScroll: true }) });
    return true;
  }
  function renderBal() {
    const b = rb.base, B = b.bld;
    $('baseBal').innerHTML = '<span class="rp">' + resIco('stone') + rb.mat.stone + '</span><span class="rp">' + resIco('metal') + rb.mat.metal + '</span><span class="rp">' + resIco('ice') + rb.mat.ice + '</span>' +
      MATS.filter(x => x.rare && rb.mat[x.k]).map(x => '<span class="rp">' + resIco(x.k) + rb.mat[x.k] + '</span>').join('') +
      (B ? '<span class="rp bld">' + MOD[B.k].n + ' ' + (now() >= B.end ? 'done' : 'in ' + mins(B.end - now())) + '</span>' : '') +
      (b.out ? '<span class="rp">' + (now() >= b.out.end ? 'Shipment landed' : 'Shipment lands in ' + mins(b.out.end - now())) + '</span>' : '');
    $('baseBal').setAttribute('aria-label', MATS.map(x => rb.mat[x.k] + ' ' + nm(x.k)).join(', '));
    const s = b.shw, w = $('baseWarn');
    w.hidden = !(s && (s.st === 'warn' || (s.st === 'hit' && s.lost && !s.told)));
    if (s && s.st === 'warn') w.innerHTML = '<b>Meteor shower today.</b> It reaches the station in ' + mins(s.at - now()) + '. ' + (graceLeft() > s.at - now() ? 'Rook’s crew can still catch this one, so nothing will be lost. ' : '') + '<button class="btn sm" data-mod="defence">Get ready</button>';
    else if (s && s.st === 'hit') { const l = Object.entries(s.lost || {}); w.innerHTML = '<b>The shower passed.</b> ' + (l.length ? 'Storage lost ' + l.map(([k, n]) => n + ' ' + nm(k)).join(', ') + '.' : s.grace ? 'Rook’s crew caught it. Nothing was lost.' : 'The armour held. Nothing was lost.'); s.told = 1; X.persist() }
  }
  // ---------- isometric base (art/base, art-src/base): platform, one sprite per module and level, pads from base-layout.json ----------
  let ISO = null;
  fetch('art/base/base-layout.json').then(r => r.ok ? r.json() : null).then(j => { if (j && j.pads && j.platform) { ISO = j; if (!$('base').hidden) render() } }).catch(() => { });
  function isoTimers() { const B = rb.base.bld; $('baseHot').querySelectorAll('[data-t]').forEach(el => { el.textContent = B && B.k === el.dataset.t ? mins(B.end - now()) : '' }) }
  function renderIso() {
    const H = $('baseHot'), [PW, PH] = ISO.platform.size, pct = (v, d) => (v / d * 100).toFixed(3) + '%', B = rb.base.bld;
    $('baseMap').classList.add('iso'); $('baseMap').style.setProperty('--ar', PW + '/' + PH);
    const order = MODS.slice().sort((a, b) => ISO.pads[a.k][1] - ISO.pads[b.k][1]);
    let art = '<img class="plat" src="art/base/' + ISO.platform.file + '" alt="">';
    for (const m of order) { const L = lv(m.k), pad = ISO.pads[m.k]; if (!L || !pad) continue; const sp = ISO.sprites[m.k + '-' + Math.min(3, L)]; if (!sp) continue;
      // the sprite canvas may reach past the platform's edge (transparent margin): clip it to the platform
      const l = pad[0] - sp.anchor[0], L0 = Math.max(0, l), R0 = Math.min(PW, l + sp.size[0]), w = R0 - L0;
      const bx = w === sp.size[0] ? 0 : (l - L0) / (w - sp.size[0]) * 100;
      art += '<i class="mod' + (B && B.k === m.k ? ' bld' : '') + '" style="left:' + pct(L0, PW) + ';top:' + pct(pad[1] - sp.anchor[1], PH) + ';width:' + pct(w, PW) + ';height:' + pct(sp.size[1], PH) + ';background-image:url(art/base/' + sp.file + ');background-size:' + pct(sp.size[0], w) + ' 100%;background-position:' + bx.toFixed(2) + '% 0"></i>' }
    $('baseArt').innerHTML = art;
    H.innerHTML = order.map(m => { const L = lv(m.k), pad = ISO.pads[m.k], gate = !L && plvl() < gateFor(m.k), bld = B && B.k === m.k, st = L ? 'level ' + L : gate ? 'locked, player level ' + gateFor(m.k) : 'not built';
      const pos = 'left:' + pct(pad[0], PW) + ';top:' + pct(pad[1], PH);
      if (!L && !bld) return '<button class="ipad' + (gate ? ' lock' : '') + '" data-mod="' + m.k + '" aria-pressed="' + (UI.sel === m.k) + '" aria-label="' + m.n + ', ' + st + '" style="' + pos + '"><span class="ib">' + (gate ? LOCK : '+') + '</span><span class="in">' + (gate ? 'Level ' + gateFor(m.k) : 'Build') + '</span></button>';
      return '<button class="itag" data-mod="' + m.k + '" aria-pressed="' + (UI.sel === m.k) + '" aria-label="' + m.n + ', ' + st + (bld ? ', building' : '') + '" style="' + pos + '"><span>' + (TAGN[m.k] || m.n) + '</span><b>' + (L || '') + '</b><i data-t="' + m.k + '"></i></button>' }).join('');
    isoTimers();
  }
  // short names on the map tags (the panel and the aria-label keep the full name)
  const TAGN = { missions: 'Tasks', uplink: 'Uplink', raids: 'Runs', defence: 'Defence' };
  function render() {
    renderBal();
    if (ISO) { renderIso(); renderPanel(); return }
    const H = $('baseHot');
    H.innerHTML = MODS.map(m => { const L = m.teaser ? 0 : lv(m.k), st = m.teaser ? 'Coming later' : L ? 'Level ' + L : 'Not built';
      return '<button class="bslot' + (m.ring ? ' ring' : '') + (m.teaser ? ' tz' : L ? '' : ' nb') + '" data-mod="' + m.k + '" aria-pressed="' + (UI.sel === m.k) + '" aria-label="' + m.n + ', ' + st.toLowerCase() + '" style="left:' + m.x * 100 + '%;top:' + m.y * 100 + '%"><span>' + m.n + '</span>' + (m.teaser ? '' : pips(L)) + '</button>' }).join('');
    renderPanel(); draw();
  }
  const LOCK = '<svg class="lk" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2.5" fill="currentColor"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" fill="none" stroke="currentColor" stroke-width="2.4"/></svg>';
  const costChips = c => '<span class="costs">' + Object.entries(c).map(([k, v]) => { const ok = stock(k) >= v, ic = MAT[k] ? resIco(k, 20) : k === 'cr' ? '<img class="resi" src="art/icons/cur-stargold.webp" alt="" width="20" height="20">' : k === 'bp' ? '<img class="resi" src="art/ui/cur-blueprint.webp" alt="" width="20" height="20">' : matDot(ALLOY[k] ? ALLOY[k].c : '#fff');
    return '<span class="cc' + (ok ? '' : ' no') + '" aria-label="' + v + ' ' + nm(k, v) + (ok ? '' : ', you have ' + stock(k)) + '">' + ic + (ok ? v : stock(k) + '/' + v) + '</span>' }).join('') + '</span>';
  function upRow(mk, prim) {
    const L = lv(mk), c = ECON.module[mk][L + 1], B = rb.base.bld;
    if (B && B.k === mk) { const u = Math.max(0, Math.min(1, (now() - B.at) / Math.max(1, B.end - B.at)));
      return '<div class="prow bup"><div><b>Building level ' + B.lv + '</b><div class="prog" role="progressbar" aria-label="Build" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(u * 100) + '"><i style="width:' + u * 100 + '%"></i></div><p>Ready in ' + mins(B.end - now()) + '. The drone works while you fly.</p></div></div>' }
    if (!c) return '<p class="bnote">Level 3. Fully built.</p>';
    const sh = short(c), gate = gateFor(mk), verb = L ? 'Upgrade to level ' + (L + 1) : 'Build the ' + MOD[mk].n.toLowerCase(), tm = mins(ECON.buildMs[L + 1]);
    const act = plvl() < gate ? '<span class="need">' + LOCK + 'Player level ' + gate + '</span>' : B ? '<span class="need">Drone busy: ' + MOD[B.k].n + '</span>' : sh ? '<span class="need">Needs ' + sh + '</span>' : '<button class="btn ' + (!L && prim !== false ? 'go' : 'tide') + '" data-up="' + mk + '">' + (L ? 'Upgrade' : 'Build') + '</button>';
    return '<div class="prow bup"><div><b>' + verb + '</b><p>' + UPNOTE[mk][L + 1] + '. Takes ' + tm + '.</p>' + costChips(c) + '</div>' + act + '</div>';
  }
  const UPNOTE = {
    hangar: [, , 'Opens the interceptor, the miner, the thermal and magnetic cores', 'Opens the ice cutter and the gravity core'],
    missions: [, , 'A fourth daily task', 'Two rerolls a day for tasks you don’t want'],
    raids: [, 'Three runs a week, ' + ECON.raidEn + ' energy an attempt', 'Tier 2 runs: harder rocks, more loot', 'Tier 3 runs: a third modifier, the best loot, a sure rare find'],
    storage: [, , 'Room for 400 of each common material, faster growth', 'Room for 1,000, growth 2% an hour'],
    uplink: [, , 'Opens the cargo hold: 80 units', 'Opens the full freighter, flights 25% faster'],
    foundry: [, 'Makes composite, olivine steel and cryo steel', 'Adds platinum mesh and diamond plate', 'Adds stardust glass'],
    defence: [, 'Room for 2 points of armour', 'Room for 4 points of armour', 'Room for 6: a full ring stops a whole shower'] };
  function head(m) {
    const L = m.teaser ? 0 : lv(m.k);
    return '<div class="bhd"><i class="crew" style="background-image:url(art/' + m.crew + '.webp)" aria-hidden="true"></i><div><h3>' + m.n + '</h3><p>' + (m.teaser ? 'Coming in a later update' : L ? 'Level ' + L + ' of 3' : 'Not built yet') + '</p></div></div><p class="bline">' + m.line + '</p>';
  }
  function itemRow(it, list, cur, kind) {
    const has = rb.base[list].includes(it.k), on = cur === it.k, gate = lv('hangar') < it.lv;
    let act;
    if (it.later) act = '<span class="need">Later</span>';
    else if (it.story && !X.storyDone()) act = '<span class="need">Opens after level ' + ECON.gate.lvl + '</span>';
    else if (on) act = '<span class="need on">In use</span>';
    else if (has) act = '<button class="btn tide" data-' + kind + '="' + it.k + '">Use</button>';
    else if (gate) act = '<span class="need">Needs hangar level ' + it.lv + '</span>';
    else { const sh = short(it.cost); act = sh ? '<span class="need">Needs ' + sh + '</span>' : '<button class="btn tide" data-' + kind + '="' + it.k + '">Build</button>' }
    return '<div class="prow' + (on ? ' sel' : '') + (it.later || (it.story && !X.storyDone()) ? ' later' : '') + '"><canvas class="pv" width="168" height="72" data-pv="' + kind + ':' + it.k + '" aria-hidden="true"></canvas><div><b>' + it.n + '</b><p>' + it.d + '</p>' + (!has && it.cost && !it.later ? '<p class="cost">' + costTxt(it.cost) + '</p>' : '') + '</div>' + act + '</div>';
  }
  const CREWN = { quill: 'Quill', bo: 'Bo', rook: 'Rook', nyx: 'Nyx', gully: 'Gully', spark: 'Spark', forge: 'Earth control' };
  function fuelRow() { const R = rb.base.raid, full = R.fuel >= fuelCap(), sh = short(ECON.fuel.in);
    return '<div class="list"><div class="prow alloy"><span class="ing" aria-hidden="true">' + matDot(MAT.ice.c, 1) + '<s>=</s>' + matDot('#ffb24a', 1) + '</span><div><b>Fuel cell, ' + R.fuel + ' of ' + fuelCap() + ' in the tank</b><p>' + costTxt(ECON.fuel.in) + '</p><p>For one run at the run dock</p></div>' +
      (full ? '<span class="need">Tank full</span>' : sh ? '<span class="need">Needs ' + sh + '</span>' : '<button class="btn tide" data-fuel>Make</button>') + '</div></div>' }
  // rock kinds whose ore holds a material: icons and names, for the storage list
  const srcs = k => { const R = X.rocks ? X.rocks() : []; const ids = Object.keys(ECON.ore).filter(id => ECON.ore[id].some(([m]) => m === k) && (!/^g-/.test(id) || (rb.rocks || {})[id]));   // galaxy rocks only once met
    return ids.map(id => { const r = R.find(o => o.id === id); return '<img class="ric" src="art/meteors/toy/' + id + '.webp" data-rk="' + id + '" onerror="rbIco(this)" alt="" width="22" height="22">' + (r ? r.n.toLowerCase() : id) }).join(', ') };
  function renderPanel() {
    const m = MOD[UI.sel], P = $('baseP'), b = rb.base; let h = head(m);
    if (m.k === 'hangar') {
      h += '<h4 class="bsec">Ship</h4><div class="list">' + SHIPS.map(s => itemRow(s, 'ships', b.ship, 'ship')).join('') + '</div>';
      h += '<h4 class="bsec">Core</h4><div class="list">' + CORES.map(c => itemRow(c, 'cores', b.core, 'core')).join('') + '</div>' + upRow('hangar');
      h += '<button class="btn go full blaunch" data-launch>' + X.launchText() + ' in the ' + ship().n.toLowerCase().replace('breaker ', '') + '</button>';
    } else if (m.k === 'storage') {
      h += '<ul class="mats">' + MATS.map(x => { const n = rb.mat[x.k], c = cap(x.k); return '<li>' + matDot(x.c, 1) + '<span><b>' + x.n + '</b><small>' + (x.rare ? 'Rare, from ' + srcs(x.k) : 'Grows ' + (ECON.growth[lv('storage')] * 100) + '% an hour') + '</small></span><em>' + n + ' / ' + c + '</em><i class="bar" aria-hidden="true"><i style="width:' + Math.min(100, n / c * 100) + '%;background:' + x.c + '"></i></i></li>' }).join('') + '</ul>';
      if (grewNote) h += '<p class="bnote">While you were away the hydroponics and refinery added ' + Object.entries(grewNote).map(([k, n]) => n + ' ' + nm(k)).join(', ') + '.</p>';
      h += '<p class="bnote">Growth counts up to 24 hours away. Full bins stop growing.</p>';
      const al = ALLOYS.filter(a => b.alloy[a.k]); if (al.length) h += '<h4 class="bsec">Alloys</h4><ul class="mats">' + al.map(a => '<li>' + matDot(a.c, 1) + '<span><b>' + a.n + '</b><small>' + a.use + '</small></span><em>' + b.alloy[a.k] + '</em></li>').join('') + '</ul>';
      h += upRow('storage') + '<p class="bnote">Station parts are supplies. They stay at the station.</p>';
    } else if (m.k === 'uplink') {
      const o = b.out;
      if (o) {
        const u = Math.max(0, Math.min(1, (now() - o.at) / Math.max(1, o.end - o.at))), done = now() >= o.end;
        h += '<div class="ship"><p><b>' + (done ? 'The shipment reached Earth' : 'Shipment on its way') + '</b></p><p>' + Object.entries(o.p).map(([k, n]) => n + ' ' + nm(k)).join(', ') + '. Earth pays ' + (o.cr + (o.bp | 0) * BPX) + ' stargold.</p>' +
          '<div class="prog" role="progressbar" aria-label="Shipment" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(u * 100) + '"><i style="width:' + u * 100 + '%"></i></div><p class="bnote">' + (done ? 'Ready to unload.' : 'Lands in ' + mins(o.end - now()) + '.') + '</p></div>';
        if (done) h += '<button class="btn go full" data-unload>Unload ' + (+o.cr).toLocaleString('en') + ' stargold</button>';
      } else {
        if (!ECON.cargo.some(c => c.k === UI.cargo && lv('uplink') >= c.lv)) UI.cargo = 'crate';
        h += '<div class="copt" role="radiogroup" aria-label="Cargo size">' + ECON.cargo.map(c => { const P = cargoPack(c), gate = lv('uplink') < c.lv;
          return '<button class="ccard" role="radio" data-cargo="' + c.k + '" aria-checked="' + (UI.cargo === c.k) + '"' + (gate ? ' disabled' : '') + '><b>' + c.n + '</b><small>' + (gate ? 'Uplink level ' + c.lv : c.units + ' units, ' + mins(c.min * 6e4 * ECON.uplinkSpeed[lv('uplink')])) + '</small><small>' + (gate ? '' : P ? P.cr + ' stargold, ' + c.bp + ' ' + nm('bp', c.bp) : 'Needs ' + c.units + ' common units') + '</small></button>' }).join('') + '</div>';
        const C = ECON.cargo.find(c => c.k === UI.cargo), P = cargoPack(C);
        h += '<p class="bnote">' + (P ? 'Packs ' + Object.entries(P.p).filter(([, n]) => n).map(([k, n]) => n + ' ' + nm(k)).join(', ') + ' from your fullest bins.' : 'Not enough stone, metal and ice for this cargo yet. Fly a level to catch more.') + '</p>';
        h += '<button class="btn go full" data-send' + (P ? '' : ' disabled') + '>Send to Earth</button>';
      }
      h += upRow('uplink');
    } else if (m.k === 'foundry') {
      if (!lv('foundry')) h += upRow('foundry');
      else {
        h += '<div class="list">' + ALLOYS.map(a => { const gate = lv('foundry') < a.lv, sh = short(a.in);
          return '<div class="prow alloy" data-row="' + a.k + '"><span class="ing" aria-hidden="true">' + Object.keys(a.in).map(k => matDot(MAT[k].c, 1)).join('<s>+</s>') + '<s>=</s>' + matDot(a.c, 1) + '</span><div><b>' + a.n + (b.alloy[a.k] ? ', ' + b.alloy[a.k] + ' made' : '') + '</b><p>' + costTxt(a.in) + '</p><p>For ' + a.use.replace(/^./, c => c.toLowerCase()) + '</p></div>' +
            (gate ? '<span class="need">Foundry level ' + a.lv + '</span>' : sh ? '<span class="need">Needs ' + sh + '</span>' : '<button class="btn tide" data-make="' + a.k + '">Make</button>') + '</div>' }).join('') + '</div>' + upRow('foundry');
      }
    } else if (m.k === 'defence') {
      const s = b.shw;
      const gl = graceLeft();
      if (gl > 0) h += '<p class="bnote">For the next ' + mins(gl) + ' Rook’s crew catches what gets through, so showers only warn you. After that, a shower takes up to ' + Math.round(ECON.shower.loss * 100) + '% of your stone, metal and ice unless the ring is armoured.</p>';
      if (!lv('defence')) h += (gl > 0 ? '' : '<p class="bnote">Without the ring, a shower takes ' + Math.round(ECON.shower.loss * 100) + '% of your stone, metal and ice. You can still fly out and break it.</p>') + upRow('defence', !(s && s.st === 'warn'));
      else h += '<div class="armour" aria-label="Armour ' + b.arm + ' of ' + armMax() + '">' + Array.from({ length: 6 }, (_, i) => '<i class="' + (i < b.arm ? 'on' : i < armMax() ? '' : 'off') + '"></i>').join('') + '</div><p class="bnote">Armour ' + b.arm + ' of ' + armMax() + '. A shower would take ' + Math.round(lossShare() * 100) + '% of your stone, metal and ice.</p>' +
        (b.arm < armMax() ? '<div class="row bfit"><button class="btn" data-arm="comp"' + (b.alloy.comp ? '' : ' disabled') + '>Fit composite, +1 (' + b.alloy.comp + ')</button><button class="btn" data-arm="dplate"' + (b.alloy.dplate ? '' : ' disabled') + '>Fit diamond plate, +2 (' + b.alloy.dplate + ')</button></div>' : '');
      if (s && s.st === 'warn') h += '<div class="ship warn"><p><b>Meteor shower in ' + mins(s.at - now()) + '</b></p><p>Fly out and break it before it lands for ' + (+ECON.shower.win.cr).toLocaleString('en') + ' stargold. ' + (lossShare() > 0 ? 'Or brace and let the armour take it: you would lose ' + Math.round(lossShare() * 100) + '%.' : 'Or let it pass: nothing will be lost.') + '</p></div><button class="btn go full" data-shower>Defend the station</button><button class="btn full" data-brace>' + (lossShare() > 0 ? 'Brace with armour' : 'Let it pass') + '</button>';
      else h += '<p class="bnote">' + (s && s.st === 'won' ? 'You broke today’s shower.' : s && s.st === 'hit' ? 'Today’s shower has passed.' : '') + ' The next warning comes tomorrow.</p>';
      if (lv('defence')) h += upRow('defence');
    } else if (m.k === 'missions') {
      const M = ensureMs(), all = msAll(), first = all.findIndex(x => x.p >= x.n && !x.got), rrl = ECON.missions.rerolls[lv('missions')] - M.rr;
      const card = (x, i) => { const done = x.p >= x.n, t = MKIND[x.k].t(x);
        const act = x.got ? '<span class="need on">Claimed</span>' : done ? '<button class="btn ' + (i === first ? 'go' : 'tide') + '" data-claim="' + i + '">Claim</button>' : !x.wk && rrl > 0 ? '<button class="btn" data-reroll="' + i + '" aria-label="Swap for a new task: ' + t + '">Swap</button>' : '';
        return '<div class="msn' + (x.got ? ' got' : done ? ' done' : '') + '"><i class="crew" style="background-image:url(art/' + x.crew + '.webp)" aria-hidden="true"></i><div class="mb"><p class="mq"><b>' + CREWN[x.crew] + '.</b> ' + x.line + '</p><p class="mt">' + t + '</p>' +
          '<div class="prog" role="progressbar" aria-label="' + t + '" aria-valuemin="0" aria-valuemax="' + x.n + '" aria-valuenow="' + x.p + '"><i style="width:' + x.p / x.n * 100 + '%"></i></div><p class="mr">' + (x.got ? 'Done' : done ? 'Ready to claim' : x.p + ' of ' + x.n) + '. Pays ' + rewardTxt(x.r) + '.</p></div>' + act + '</div>' };
      const mid = new Date(); mid.setHours(24, 0, 0, 0);
      h += '<h4 class="bsec">Today</h4><div class="list">' + M.list.map(card).join('') + '</div><p class="bnote">New tasks in ' + mins(mid - Date.now()) + '.' + (ECON.missions.rerolls[lv('missions')] ? ' Swaps left today: ' + Math.max(0, rrl) + '.' : '') + '</p>';
      h += '<h4 class="bsec">This week</h4><div class="list">' + card(M.w, M.list.length) + '</div>' + upRow('missions');
    } else if (m.k === 'raids') {
      if (!lv('raids')) h += '<p class="bnote">Each week three runs open. A run is three levels back to back on one clock, with your cores carried through. Every attempt costs ' + ECON.raidEn + ' energy.</p>' + upRow('raids');
      else {
        const R = b.raid, L = raids(), tier = Math.min(R.tier, lv('raids')), sel = L[R.sel] || L[0], E = ECON.raid, nClr = R.clr[sel.id] | 0;
        const enOk = X.enHave && X.enHave() >= ECON.raidEn;
        h += '<div class="copt" role="radiogroup" aria-label="Run target">' + L.map(d => { const bst = (R.best[d.id] || [])[0];
          return '<button class="ccard" role="radio" data-raid="' + d.i + '" aria-checked="' + (d === sel) + '"><b>' + d.n + '</b><small>' + X.stageName(d.w) + '</small><small>' + (bst ? 'Best ' + clock(bst.t) : 'No time yet') + '</small></button>' }).join('') + '</div>';
        h += '<div class="tiers" role="radiogroup" aria-label="Tier">' + [1, 2, 3].map(t => '<button class="btn" role="radio" data-tier="' + t + '" aria-checked="' + (t === tier) + '"' + (lv('raids') < t ? ' disabled aria-label="Tier ' + t + ', needs dock level ' + t + '"' : '') + '>Tier ' + t + '</button>').join('') + '</div>';
        const ms = raidMods(sel, tier), lt = E.loot[tier], board = R.best[sel.id] || [];
        h += '<div class="ship rdet"><p><b>' + sel.n + ', tier ' + tier + '</b></p><ul class="rmods">' + ms.map(k => '<li><b>' + RMODS[k].n + '.</b> ' + RMODS[k].d + '.</li>').join('') + '</ul>' +
          '<p class="bnote">' + (nClr >= E.full ? 'Cleared ' + nClr + ' times this week, so it pays ' + Math.round(E.after * 100) + '% now. ' : '') + 'At par, ' + clock(E.par * E.parts) + ' with no cores lost, it pays ' + rewardTxt(lt) + (E.rare[tier] >= 1 ? ' and a rare find' : E.rare[tier] ? ', sometimes a rare find' : '') + '. Faster runs pay up to half again; each lost core takes ' + Math.round(E.lossStep * 100) + '% off.</p>' +
          (board.length ? '<ol class="rboard" aria-label="Your best times this week">' + board.map(x => '<li><b>' + clock(x.t) + '</b> ' + (x.lost ? x.lost + ' core' + (x.lost > 1 ? 's' : '') + ' lost' : 'no cores lost') + ', tier ' + x.tier + '</li>').join('') + '</ol>' : '<p class="bnote">No times yet. Your best three this week go here.</p>') + '</div>';
        h += '<h4 class="bsec">Ship and core</h4><div class="pick" role="group" aria-label="Ship">' + b.ships.map(k => '<button class="btn" data-rship="' + k + '" aria-pressed="' + (b.ship === k) + '">' + SHIP[k].n + '</button>').join('') + '</div>' +
          '<div class="pick" role="group" aria-label="Core">' + b.cores.map(k => '<button class="btn" data-rcore="' + k + '" aria-pressed="' + (b.core === k) + '">' + CORE[k].n + '</button>').join('') + '</div>';
        h += '<button class="btn go full blaunch" data-rgo' + (enOk ? '' : ' disabled') + '>' + (enOk ? 'Launch ' + sel.n.toLowerCase() + ', ' + ECON.raidEn + ' energy' : 'Needs ' + ECON.raidEn + ' energy') + '</button>' + upRow('raids');
      }
    } else h += '';
    P.innerHTML = h;
    P.querySelectorAll('[data-pv]').forEach(c => { const [t, k] = c.dataset.pv.split(':'); X.preview(c.getContext('2d'), t, t === 'ship' ? SHIP[k] : CORE[k]) });
  }

  // the station map: a hub, spokes and one drawing per module that grows with its level
  function draw() {
    const c = $('baseC'); if (!c || $('base').hidden) return;
    const r = c.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1); if (!r.width) return;
    if (c.width !== Math.round(r.width * d) || c.height !== Math.round(r.height * d)) { c.width = Math.round(r.width * d); c.height = Math.round(r.height * d) }
    const g = c.getContext('2d'), W = r.width, H = r.height, s = Math.min(W / 360, H / 330), P = m => [m.x * W, m.y * H], t = performance.now() / 1000;
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, W, H);
    $('baseHot').style.setProperty('--bs', Math.max(1, Math.min(1.7, s)).toFixed(2));   // slots grow with the drawings on big maps
    // sky: the stage planet low on one side, a few stars
    const pl = X.planet(); const pr = Math.max(W, H) * .5, pg = g.createRadialGradient(W * .05 - pr * .3, H * 1.05 - pr * .3, pr * .1, W * .05, H * 1.05, pr);
    pg.addColorStop(0, pl[0]); pg.addColorStop(.5, pl[1]); pg.addColorStop(1, pl[2]); g.globalAlpha = .35; g.fillStyle = pg; g.beginPath(); g.arc(W * .05, H * 1.05, pr, 0, 7); g.fill(); g.globalAlpha = 1;
    g.fillStyle = '#ece4d4'; for (let i = 0; i < 46; i++) { g.globalAlpha = .15 + (i % 5) * .08; g.fillRect((i * 137) % W, (i * 89 + i * i) % H, i % 7 ? 1 : 1.6, i % 7 ? 1 : 1.6) } g.globalAlpha = 1;
    const hub = [W * .5, H * .5];
    // defence ring around everything: segments = level x 4, armour in gold
    const RR = Math.min(W * .47, H * .47), L = lv('defence');
    g.lineWidth = 5 * s; g.lineCap = 'round';
    for (let i = 0; i < 24; i++) { const a0 = i / 24 * 6.283 + .04, a1 = a0 + 6.283 / 24 - .08, built = i < L * 8, arm = i < Math.round(rb.base.arm / 6 * 24);
      g.strokeStyle = !built ? '#ffffff10' : arm ? '#e3b95c' : '#4a5568'; if (!built) g.setLineDash([3, 5]); g.beginPath(); g.ellipse(hub[0], hub[1], RR, RR * .92, 0, a0, a1); g.stroke(); g.setLineDash([]) }
    // spokes
    for (const m of MODS) { if (m.ring) continue; const [x, y] = P(m), on = !m.teaser && lv(m.k); g.strokeStyle = on ? '#3a4456' : '#ffffff14'; g.lineWidth = (on ? 4 : 2) * s; if (!on) g.setLineDash([4, 6]); g.beginPath(); g.moveTo(hub[0], hub[1]); g.lineTo(x, y); g.stroke(); g.setLineDash([]) }
    // hub
    g.fillStyle = '#222a36'; g.strokeStyle = '#4a5568'; g.lineWidth = 2; g.beginPath(); g.arc(hub[0], hub[1], 26 * s, 0, 7); g.fill(); g.stroke();
    g.fillStyle = '#4fd6c8'; g.globalAlpha = .7; g.beginPath(); g.arc(hub[0], hub[1], 7 * s, 0, 7); g.fill(); g.globalAlpha = 1;
    const A = UI.anim, au = A ? Math.min(1, (performance.now() - A.t0) / (X.RM() ? 150 : 800)) : 1;
    for (const m of MODS) {
      if (m.ring) continue; const [x, y] = P(m), Lm = m.teaser ? 0 : lv(m.k); g.save(); g.translate(x, y - 14 * s); g.scale(s * 1.45, s * 1.45);
      if (!Lm) { g.strokeStyle = m.teaser ? '#ffffff22' : '#4fd6c866'; g.setLineDash([4, 4]); g.lineWidth = 1.5; g.beginPath(); g.roundRect(-30, -20, 60, 40, 8); g.stroke(); g.setLineDash([]);
        g.strokeStyle = m.teaser ? '#ffffff33' : '#4fd6c8'; g.lineWidth = 2; g.beginPath(); g.moveTo(-6, 0); g.lineTo(6, 0); if (!m.teaser) { g.moveTo(0, -6); g.lineTo(0, 6) } g.stroke(); g.restore(); continue }
      ART[m.k](g, Lm, t);
      if (A && A.k === m.k && au < 1) { g.globalCompositeOperation = 'lighter'; g.globalAlpha = 1 - au; const hg = g.createRadialGradient(0, 0, 2, 0, 0, 46); hg.addColorStop(0, '#fff4d6'); hg.addColorStop(.4, '#ffb24a'); hg.addColorStop(1, '#ff7a2f00'); g.fillStyle = hg; g.beginPath(); g.arc(0, 0, 46, 0, 7); g.fill() }
      g.restore();
    }
    if (A && au < 1) requestAnimationFrame(draw); else UI.anim = null;
  }
  const box = (g, x, y, w, h, c1, c2) => { const gr = g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, c1); gr.addColorStop(1, c2); g.fillStyle = gr; g.beginPath(); g.roundRect(x, y, w, h, 4); g.fill(); g.strokeStyle = '#00000066'; g.lineWidth = 1; g.stroke() };
  const ART = {
    hangar(g, L) { const w = 40 + L * 10; box(g, -w / 2, -14, w, 28, '#3a4456', '#1b212b'); g.fillStyle = '#0b0e13'; g.fillRect(-w / 2 + 4, -8, w - 8, 18);
      const n = Math.min(3, rb.base.ships.length); for (let i = 0; i < n; i++) { const sx = (i - (n - 1) / 2) * 16; g.fillStyle = i === 0 ? '#ffb24a' : '#8a94a2'; g.beginPath(); g.moveTo(sx - 6, 6); g.lineTo(sx + 6, 6); g.lineTo(sx, -4); g.fill() }
      g.fillStyle = '#ffb24a'; for (let i = 0; i < L; i++) g.fillRect(-w / 2 + 4 + i * 6, -12, 4, 2) },
    storage(g, L) { const n = L + 1; for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * 16, f = Math.min(1, (rb.mat.stone + rb.mat.metal + rb.mat.ice) / (3 * cap('stone')));
      box(g, x - 7, -16, 14, 32, '#4a5568', '#222a36'); g.fillStyle = ['#b8a890', '#9aa4b0', '#bfe6f8', '#b8d84a'][i]; g.globalAlpha = .8; g.fillRect(x - 5, 14 - 28 * f, 10, 28 * f); g.globalAlpha = 1 } },
    uplink(g, L, t) { const R = 10 + L * 4; g.strokeStyle = '#8a94a2'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, 14); g.lineTo(0, 2); g.stroke();
      g.fillStyle = '#ece4d4'; g.beginPath(); g.ellipse(0, 0, R, R * .45, 0, Math.PI, 0); g.fill(); g.fillStyle = '#4fd6c8'; g.beginPath(); g.arc(0, -R * .5, 2.5, 0, 7); g.fill();
      const o = rb.base.out; if (o) { const u = Math.max(0, Math.min(1, (now() - o.at) / Math.max(1, o.end - o.at))); g.strokeStyle = '#4fd6c8'; g.lineWidth = 3; g.beginPath(); g.arc(0, 2, R + 6, Math.PI, Math.PI + Math.PI * u); g.stroke() } },
    foundry(g, L) { box(g, -20, -12, 40, 26, '#5a4c42', '#2a1e18'); const mg = g.createRadialGradient(0, 6, 1, 0, 6, 12); mg.addColorStop(0, '#fff4d6'); mg.addColorStop(.5, '#ff7a2f'); mg.addColorStop(1, '#ff7a2f00'); g.fillStyle = mg; g.fillRect(-10, 0, 20, 12);
      for (let i = 0; i < L; i++) { const x = -14 + i * 12; g.fillStyle = '#3a4456'; g.fillRect(x, -24, 6, 12); g.fillStyle = '#ffb24a88'; g.fillRect(x + 1, -26, 4, 2) } },
    // a board with one pinned note per daily slot; a note glows when its mission is ready to claim
    missions(g, L) { box(g, -24, -16, 48, 30, '#3a4456', '#1b212b'); const M = rb.base.ms, n = ECON.missions.daily[L];
      for (let i = 0; i < n; i++) { const x = -19 + i * (38 / Math.max(1, n - 1)) - 4, m = M.list[i], rdy = m && m.p >= m.n && !m.got; g.fillStyle = rdy ? '#4fd6c8' : m && m.got ? '#5a6472' : '#ece4d4'; g.fillRect(x, -10, 8, 10); g.fillStyle = '#ff7a2f'; g.fillRect(x + 3, -12, 2, 2) }
      g.fillStyle = '#e3b95c'; g.fillRect(-20, 4, 40 * Math.min(1, (M.w ? M.w.p / M.w.n : 0)), 3) },
    // docking arms with a narrow raider; more arms with each level, fuel cells as amber lights
    raids(g, L) { g.strokeStyle = '#8a94a2'; g.lineWidth = 3; g.lineCap = 'round'; for (let i = 0; i < L + 1; i++) { const a = -Math.PI / 2 + (i - L / 2) * .7; g.beginPath(); g.moveTo(0, 12); g.lineTo(Math.cos(a) * 24, 12 + Math.sin(a) * 22); g.stroke() }
      g.fillStyle = '#ffb24a'; g.beginPath(); g.moveTo(0, -12); g.lineTo(7, 8); g.lineTo(-7, 8); g.fill(); g.fillStyle = '#1b212b'; g.fillRect(-2, -2, 4, 6);
      const R = rb.base.raid; for (let i = 0; i < fuelCap(); i++) { g.fillStyle = i < R.fuel ? '#ffb24a' : '#3a4456'; g.fillRect(-15 + i * 6, 16, 4, 4) } }
  };

  // ================= events =================
  const pulse = k => { UI.anim = { k, t0: performance.now() }; draw() };
  $('baseHot').addEventListener('click', e => { const b = e.target.closest('[data-mod]'); if (!b) return; UI.sel = b.dataset.mod; render(); $('baseHot').querySelector('[data-mod="' + UI.sel + '"]').focus({ preventScroll: true });
    if (innerWidth < 900) $('baseP').scrollIntoView({ block: 'nearest', behavior: X.RM() ? 'auto' : 'smooth' }) });
  $('baseWarn').addEventListener('click', e => { const b = e.target.closest('[data-mod]'); if (b) { UI.sel = b.dataset.mod; render() } });
  $('baseP').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || b.disabled) return; const D = b.dataset; let ok = false, focus = null;
    if (D.up) { ok = upgrade(D.up); if (ok) { pulse(D.up); X.toast('Building ' + MOD[D.up].n.toLowerCase(), '#4fd6c8', 'Level ' + rb.base.bld.lv + ' in ' + mins(rb.base.bld.end - rb.base.bld.at) + '.') } }
    else if (D.ship) { ok = pickShip(D.ship); focus = '[data-launch]' }
    else if (D.core) { ok = pickCore(D.core); focus = '[data-launch]' }
    else if (D.cargo) { UI.cargo = D.cargo; ok = true; focus = '[data-cargo="' + D.cargo + '"]' }
    else if (D.send !== undefined) { ok = send(UI.cargo); if (ok) { pulse('uplink'); X.toast('Shipment sent', '#4fd6c8', 'Earth answers when it lands.') } }
    else if (D.unload !== undefined) { const o = unload(); ok = !!o; if (o) { pulse('uplink'); X.toast('+' + (+o.cr).toLocaleString('en') + ' stargold', '#e3b95c', 'Paid by Earth') } }
    else if (D.make) { ok = make(D.make); if (ok) { pulse('foundry'); X.toast(ALLOY[D.make].n, ALLOY[D.make].c); focus = '[data-make="' + D.make + '"]' } }
    else if (D.arm) { ok = fitArmour(D.arm); focus = '[data-arm="' + D.arm + '"]' }
    else if (D.brace !== undefined) { brace(false); ok = true }
    else if (D.claim) { const c = claim(+D.claim); ok = !!c; if (c) { pulse('missions'); const l = Object.entries(c.lost); X.toast('Task claimed', '#e3b95c', rewardTxt(c.m.r) + (l.length ? '. Storage was full: ' + l.map(([k, n]) => n + ' ' + nm(k)).join(', ') + ' did not fit' : '')) } }
    else if (D.reroll) { ok = reroll(+D.reroll); focus = '[data-reroll="' + D.reroll + '"]' }
    else if (D.raid) { rb.base.raid.sel = +D.raid; ok = true; focus = '[data-raid="' + D.raid + '"]' }
    else if (D.tier) { rb.base.raid.tier = +D.tier; ok = true; focus = '[data-tier="' + D.tier + '"]' }
    else if (D.rship) { ok = pickShip(D.rship); focus = '[data-rship="' + D.rship + '"]' }
    else if (D.rcore) { ok = pickCore(D.rcore); focus = '[data-rcore="' + D.rcore + '"]' }
    else if (D.fuel !== undefined) { ok = makeFuel(); if (ok) { pulse('foundry'); X.toast('Fuel cell made', '#ffb24a'); focus = '[data-fuel]' } }
    else if (D.rgo !== undefined) { X.persist(); startRaid(rb.base.raid.sel, rb.base.raid.tier); return }
    else if (D.shower !== undefined) { X.shower(); return }
    else if (D.launch !== undefined) { X.launch(); return }
    if (ok) { if (D.raid || D.tier) X.persist(); render(); X.renderMenu(); const f = focus && $('baseP').querySelector(focus); if (f && !f.disabled) f.focus({ preventScroll: true }); else if (!b.isConnected) { const g = $('baseP').querySelector('.go,.btn:not([disabled])'); if (g) g.focus({ preventScroll: true }) } }
  });
  addEventListener('resize', () => draw());

  // the menu tile: what is waiting at the base
  function tile() {
    if (!unlocked()) return null; tick(); const b = rb.base;
    if (b.out) return now() >= b.out.end ? 'Shipment landed' : 'Shipment lands in ' + mins(b.out.end - now());
    if (b.shw && b.shw.st === 'warn') return 'Meteor shower today';
    { const n = ready(); if (n) return n === 1 ? '1 task ready' : n + ' tasks ready' }
    return b.starter ? ship().n + ', ' + core().n.toLowerCase() : 'Station is ready';
  }

  // what a rock kind leaves, in words, for the star map's rock list
  function leaves(r) {
    const list = a => a.map(([k, n]) => n + ' ' + nm(k)).join(' and ');
    if (r.code === 'v') return 'Leaves ' + (ECON.ore[r.id] ? list(ECON.ore[r.id]) : '2 ' + nm(CLS[r.cls] || 'stone'));
    if (r.code === 'x') return 'The miner can drill it for metal';
    return 'Sometimes leaves ' + nm(CLS[r.cls] || 'stone');
  }
  return { ECON, MATS, MAT, resIco, gift: give, building, finishBuild, gateFor, lv, leaves, note, ready, raids, raidMods, RMODS, finishRaid, clock, rewardTxt, ensureMs, SHIPS, CORES, ALLOYS, ship, core, salvage, bank, isIce, isMetal, unlocked, open, tile, tick, showerWon, brace, draw, render, nm,
    // the one-tap upgrade after a level: can this ship or core be built and fitted right now?
    canOwn: (list, k) => { const D = list === 'ships' ? SHIP : CORE, it = D[k]; return !!(it && !it.later && !(it.story && !X.storyDone()) && !rb.base[list].includes(k) && lv('hangar') >= it.lv && it.cost && !short(it.cost)) },
    pickShip, pickCore, costTxt, costChips,
    alloyFor: k => ECON.refit3[k], hasAlloy: k => (rb.base.alloy[k] | 0) > 0, useAlloy: k => { rb.base.alloy[k]--; X.persist() },
    // #test helpers
    test: { finish() { if (rb.base.bld) { rb.base.bld.end = now(); finishBuild(); if (!$('base').hidden) render() } }, unlock() { rb.base.on = 1; X.persist() }, ff(ms) { rb.base.skew = (rb.base.skew || 0) + ms; tick(); if (!$('base').hidden) render() }, send, unload, make, upgrade, pickShip, pickCore, fitArmour, sel(k) { UI.sel = k; render() }, claim, reroll, makeFuel, startRaid, msAll } };
};
