// Rift Breaker service worker: the page itself is network-first (a new deploy shows up on the next load),
// our scripts are network-first too; art, models and three.js are served from the cache and refreshed in the background, so a level
// you have played before still loads offline. Analytics, the RPC, the leaderboards (/api/) and the voice archive are never cached.
const V = 'rb-v5r21b', SHELL = ['./', 'base.js', 'liveops.js', 'field3d.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).catch(() => {}).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
const CDN = /^https:\/\/(cdn\.jsdelivr\.net\/npm\/three@|fonts\.(googleapis|gstatic)\.com\/)/;
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET') return;
  const same = u.origin === location.origin;
  if (!same && !CDN.test(r.url)) return;                       // posthog, RPC, anything else: straight to the network
  if (same && (u.pathname.includes('/voice/') || u.pathname.endsWith('/health') || u.pathname.startsWith('/api/') || /\.(mp4|webm)$/.test(u.pathname))) return;   // the clips stream with range requests
  if (r.mode === 'navigate' || (same && /\.html?$|\/$/.test(u.pathname))) {
    // network-first for the page; the cached copy is the offline fallback only
    e.respondWith(fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(k => k.put('./', c)); } return res; })
      .catch(() => caches.match('./', { ignoreSearch: true })));
    return;
  }
  if (same && /\.(js|json|webmanifest)$/.test(u.pathname)) {
    // our own scripts change with the page, so they are network-first too (never an old script under a new page)
    e.respondWith(fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(k => k.put(r, c)); } return res; })
      .catch(() => caches.match(r, { ignoreSearch: true })));
    return;
  }
  // stale-while-revalidate for everything else we keep
  e.respondWith(caches.open(V).then(c => c.match(r).then(hit => {
    const net = fetch(r).then(res => { if (res.ok || res.type === 'opaque') c.put(r, res.clone()); return res; }).catch(() => hit);
    if (hit) { e.waitUntil(net); return hit; }
    return net;
  })));
});
