// Keeps the villa files (assets/) on the device, so a second visit does not download them again (~250 MB on high).
// Never stale: every request asks the server whether the file changed (If-None-Match / If-Modified-Since). A 304
// costs a few bytes and the stored copy is used; a 200 replaces it. If the network fails, the stored copy is used.
// Only runs on https or 127.0.0.1/localhost (browsers refuse service workers on plain http LAN addresses).
const CACHE = 'vana-assets-1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);   // an older scheme's copies
  await self.clients.claim();
})()));
self.addEventListener('fetch', (e) => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || !u.pathname.includes('/assets/') || r.headers.has('range')) return;
  e.respondWith(serve(u.href.split('#')[0], e));
});
async function serve(url, e) {
  const cache = await caches.open(CACHE), hit = await cache.match(url), h = new Headers();
  if (hit) {
    const et = hit.headers.get('etag'), lm = hit.headers.get('last-modified');
    if (et) h.set('if-none-match', et); if (lm) h.set('if-modified-since', lm);
  }
  let res;
  try { res = await fetch(url, { headers: h, cache: 'no-store' }); }
  catch (err) { if (hit) return hit; throw err; }                    // offline or dropped: the stored copy
  if (res.status === 304 && hit) return hit;
  if (res.status === 200 && res.type === 'basic') e.waitUntil(cache.put(url, res.clone()).catch(() => {}));   // full disk: just not stored
  return res;
}
