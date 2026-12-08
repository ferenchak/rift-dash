// Rift Dash static server: serves ./public, proxies /voice/* to the voice archive.
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { gzipSync } from 'node:zlib';

const ROOT = join(process.cwd(), 'public');
const VOICE = process.env.VOICE_ORIGIN || 'https://riftdash-voice-production.up.railway.app';
const RPC = process.env.SOLANA_RPC || '';
const TYPES = { '.html': 'text/html; charset=utf-8', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.glb': 'model/gltf-binary', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.mp3': 'audio/mpeg', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json' };
// text responses are gzipped once and kept in memory (index.html is ~250 kB raw, ~60 kB gzipped)
const GZ = new Map(), ZIP = /^(text\/|application\/(json|manifest\+json))/;

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://x');
    if (url.pathname === '/health') { res.end('ok'); return; }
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
    if (file.endsWith('.html') && RPC) body = Buffer.from(body.toString().replace('<head>', `<head><script>window.RIFT_RPC=${JSON.stringify(RPC)}</script>`));
    const fresh = type.startsWith('text/html') || file.endsWith('sw.js');
    const head = { 'content-type': type, 'cache-control': fresh ? 'no-cache' : 'public, max-age=86400', vary: 'accept-encoding' };
    if (ZIP.test(type) && /\bgzip\b/.test(req.headers['accept-encoding'] || '') && body.length > 1024) {
      const st = await stat(file), key = file + ':' + st.mtimeMs + ':' + (RPC ? 1 : 0);
      let z = GZ.get(key); if (!z) { z = gzipSync(body, { level: 9 }); GZ.set(key, z); }
      head['content-encoding'] = 'gzip'; res.writeHead(200, head); res.end(z); return;
    }
    res.writeHead(200, head);
    res.end(body);
  } catch { res.writeHead(404, { 'content-type': 'text/plain' }); res.end('Not found'); }
}).listen(process.env.PORT || 3000, () => console.log('Rift Dash on', process.env.PORT || 3000));
