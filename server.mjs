// Rift Dash static server: serves ./public, proxies /voice/* to the voice archive, and keeps the leaderboards (/api/lb/*).
import http from 'node:http';
import { readFile, stat, writeFile, rename, mkdir } from 'node:fs/promises';
import { readFileSync } from 'node:fs';
import { extname, join, normalize } from 'node:path';
import { gzipSync } from 'node:zlib';

const ROOT = join(process.cwd(), 'public');
const VOICE = process.env.VOICE_ORIGIN || 'https://riftdash-voice-production.up.railway.app';
const RPC = process.env.SOLANA_RPC || '';
const TYPES = { '.html': 'text/html; charset=utf-8', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json', '.mp4': 'video/mp4', '.webm': 'video/webm', '.m4a': 'audio/mp4' };
// text responses are gzipped once and kept in memory (index.html is ~250 kB raw, ~60 kB gzipped)
const GZ = new Map(), ZIP = /^(text\/|application\/(json|manifest\+json))/;

// ================= leaderboards =================
// Boards: "surv" (seconds survived, higher is better, one board per ISO week, weekly rewards by rank),
// "lvl-<n>" (story level n, fastest clear in seconds, lower is better, all time) and "gal-<n>" (galaxy chapter levels, same).
// Stored in one JSON file under DATA_DIR (default ./data). On Railway, attach a volume and set DATA_DIR to its mount path,
// otherwise the file is lost on every deploy. Players are anonymous: a random id made on the device and a display name they pick.
const DATA_DIR = process.env.DATA_DIR || './data';
const LB_FILE = join(DATA_DIR, 'leaderboards.json');
const LB = { weeks: {}, boards: {}, names: {} };   // weeks[week].surv[id] = {s, t, n}; boards[board][id] = {s, t}; names[id] = name
try { Object.assign(LB, JSON.parse(readFileSync(LB_FILE, 'utf8'))) } catch { /* first run */ }
let lbDirty = false, lbSaving = false;
async function lbSave() {
  if (!lbDirty || lbSaving) return; lbSaving = true; lbDirty = false;
  try { await mkdir(DATA_DIR, { recursive: true }); const tmp = LB_FILE + '.tmp'; await writeFile(tmp, JSON.stringify(LB)); await rename(tmp, LB_FILE) }
  catch (e) { console.warn('leaderboard save failed:', e.message); lbDirty = true }
  lbSaving = false;
}
setInterval(lbSave, 5000).unref();
// the Monday of a date, as YYYY-MM-DD, in UTC so every player shares one week
const weekOf = (t = Date.now()) => { const d = new Date(t); d.setUTCHours(12, 0, 0, 0); d.setUTCDate(d.getUTCDate() - (d.getUTCDay() + 6) % 7); return d.toISOString().slice(0, 10) };
const BOARD = /^(surv|lvl-([1-9]|[1-4]\d|50)|gal-([1-9]|[12]\d|30))$/;
const ID = /^p_[a-z0-9]{8,32}$/;
const NAME = /^[\p{L}\p{N}][\p{L}\p{N} _.-]{1,14}[\p{L}\p{N}]$/u;
const BLOCK = /(fuck|shit|cunt|nigg|fag|bitch|whore|nazi|hitler|rape)/i;
// anti-cheat sanity: survival can't be shorter than 5 s or longer than 2 hours; a level can't be cleared faster than 6 s
// or slower than 30 min; and nobody breaks more than 8 rocks a second, so the reported rock count has to fit the time.
function sane(board, s, m) {
  if (!Number.isFinite(s)) return 'score';
  const rocks = Number.isFinite(m && m.rocks) ? m.rocks : 0;
  if (rocks < 0 || rocks > 20000) return 'rocks';
  if (board === 'surv') { if (s < 5 || s > 7200) return 'range'; if (rocks > s * 8) return 'pace'; return '' }
  if (s < 6 || s > 1800) return 'range'; if (rocks < 5 || rocks > s * 8) return 'pace'; return '';
}
const RATE = new Map();   // ip -> [window start, count]: 20 writes a minute per address
function limited(ip) { const now = Date.now(), r = RATE.get(ip); if (!r || now - r[0] > 60e3) { RATE.set(ip, [now, 1]); return false } r[1]++; return r[1] > 20 }
setInterval(() => { const now = Date.now(); for (const [k, r] of RATE) if (now - r[0] > 120e3) RATE.delete(k) }, 60e3).unref();
function table(board, week) {
  const hi = board === 'surv', src = hi ? (LB.weeks[week] && LB.weeks[week].surv) || {} : LB.boards[board] || {};
  return Object.entries(src).map(([id, v]) => ({ id, s: v.s, t: v.t })).sort((a, b) => hi ? b.s - a.s || a.t - b.t : a.s - b.s || a.t - b.t);
}
// weekly survival rewards in Nova, by rank (also shown in the game)
const REWARDS = [[1, 500], [3, 300], [10, 200], [25, 120], [100, 60], [Infinity, 20]];
const rewardFor = rank => (REWARDS.find(([r]) => rank <= r) || [0, 0])[1];
const json = (res, code, o) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store' }); res.end(JSON.stringify(o)) };
function body(req) { return new Promise((ok, no) => { let b = ''; req.on('data', c => { b += c; if (b.length > 4096) { no(new Error('big')); req.destroy() } }); req.on('end', () => ok(b)); req.on('error', no) }) }
async function api(req, res, url) {
  const board = url.pathname.slice(8);
  if (!BOARD.test(board)) return json(res, 404, { error: 'board' });
  const week = /^\d{4}-\d{2}-\d{2}$/.test(url.searchParams.get('week') || '') ? url.searchParams.get('week') : weekOf();
  if (req.method === 'GET') {
    const rows = table(board, week), id = url.searchParams.get('id') || '', i = rows.findIndex(r => r.id === id);
    const out = { board, week: board === 'surv' ? week : null, n: rows.length, top: rows.slice(0, 50).map((r, k) => ({ rank: k + 1, name: LB.names[r.id] || 'Pilot', s: r.s, me: r.id === id || undefined })) };
    if (i >= 0) out.me = { rank: i + 1, s: rows[i].s, reward: board === 'surv' ? rewardFor(i + 1) : undefined };
    if (board === 'surv') out.rewards = REWARDS.map(([r, q]) => [r === Infinity ? null : r, q]);
    return json(res, 200, out);
  }
  if (req.method !== 'POST') return json(res, 405, { error: 'method' });
  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket.remoteAddress || '';
  if (limited(ip)) return json(res, 429, { error: 'slow down' });
  let o; try { o = JSON.parse(await body(req)) } catch { return json(res, 400, { error: 'json' }) }
  const id = String(o.id || ''), name = String(o.name || '').trim().replace(/\s+/g, ' '), s = Math.round(+o.s * 100) / 100;
  if (!ID.test(id)) return json(res, 400, { error: 'id' });
  if (!NAME.test(name) || BLOCK.test(name)) return json(res, 400, { error: 'name' });
  const bad = sane(board, s, o.m); if (bad) return json(res, 422, { error: bad });
  LB.names[id] = name;
  const hi = board === 'surv', now = Date.now();
  let bucket; if (hi) { const W = LB.weeks[weekOf(now)] = LB.weeks[weekOf(now)] || {}; bucket = W.surv = W.surv || {} } else bucket = LB.boards[board] = LB.boards[board] || {};
  const cur = bucket[id], better = !cur || (hi ? s > cur.s : s < cur.s);
  if (better) bucket[id] = { s, t: now };
  // keep 12 weeks of survival history
  const wk = Object.keys(LB.weeks).sort(); while (wk.length > 12) delete LB.weeks[wk.shift()];
  lbDirty = true;
  const rows = table(board, weekOf(now)), i = rows.findIndex(r => r.id === id);
  return json(res, 200, { ok: true, best: bucket[id].s, improved: better, rank: i + 1, n: rows.length, week: hi ? weekOf(now) : null });
}

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://x');
    if (url.pathname === '/health') { res.end('ok'); return; }
    if (url.pathname.startsWith('/api/lb/')) { await api(req, res, url); return; }
    if (url.pathname.startsWith('/voice/')) {
      const r = await fetch(VOICE + url.pathname);
      if (!r.ok) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { 'content-type': 'audio/mpeg', 'cache-control': 'public, max-age=604800' });
      res.end(Buffer.from(await r.arrayBuffer()));
      return;
    }
    let p = normalize(decodeURIComponent(url.pathname)).replace(/^(\.\.[\/\\])+/, '');
    if (p.endsWith('/')) p += 'index.html';
    const file = join(ROOT, p);
    if (!file.startsWith(ROOT)) { res.writeHead(403); res.end(); return; }
    await stat(file);
    let body = await readFile(file);
    const type = TYPES[extname(file)] || 'application/octet-stream';
    // v5r14: the RPC goes into web3.js only (the store build never loads it), never into the page the store build serves
    if (file.endsWith('web3.js') && RPC) body = Buffer.from(`window.RIFT_RPC=${JSON.stringify(RPC)};\n` + body.toString());
    const fresh = type.startsWith('text/html') || file.endsWith('sw.js');
    const head = { 'content-type': type, 'cache-control': fresh ? 'no-cache' : 'public, max-age=86400', vary: 'accept-encoding' };
    if (ZIP.test(type) && /\bgzip\b/.test(req.headers['accept-encoding'] || '') && body.length > 1024) {
      const st = await stat(file), key = file + ':' + st.mtimeMs + ':' + (RPC && file.endsWith('web3.js') ? 1 : 0);
      let z = GZ.get(key); if (!z) { z = gzipSync(body, { level: 9 }); GZ.set(key, z); }
      head['content-encoding'] = 'gzip'; res.writeHead(200, head); res.end(z); return;
    }
    // video and audio: byte ranges (Safari will not play a clip without them)
    if (/^(video|audio)\//.test(type)) {
      head['accept-ranges'] = 'bytes'; const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
      if (m) { const n = body.length; let a = m[1] === '' ? Math.max(0, n - (+m[2] || 0)) : +m[1], b = m[1] !== '' && m[2] !== '' ? Math.min(+m[2], n - 1) : n - 1;
        if (a > b || a >= n) { res.writeHead(416, { 'content-range': 'bytes */' + n }); res.end(); return }
        head['content-range'] = 'bytes ' + a + '-' + b + '/' + n; res.writeHead(206, head); res.end(body.subarray(a, b + 1)); return }
    }
    res.writeHead(200, head);
    res.end(body);
  } catch { if (!res.headersSent) { res.writeHead(404, { 'content-type': 'text/plain' }); res.end('Not found') } }
}).listen(process.env.PORT || 3000, () => console.log('Rift Dash on', process.env.PORT || 3000));
process.on('SIGTERM', async () => { await lbSave(); process.exit(0) });
