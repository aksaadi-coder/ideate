/* Keeps the whole of Ideate on the iPad, so it opens and works with no internet.
   build.py fills in FILES: every file of the site with a hash of what is in it. A release changes the hashes, which makes this
   file itself different; the browser sees that, runs install again, and only the files that changed are fetched.
   Files are kept under name?h=hash, so the version in use stays whole until the new one is complete and takes over. */
const FILES = {/*FILES*/};
const CACHE = 'ideate-app', key = f => new URL(f + '?h=' + FILES[f], registration.scope).href;

async function keep(cache, f) {
  if (await cache.match(key(f))) return;   // already here, from this version or the one before
  const r = await fetch(key(f), { cache: 'no-store' }); if (!r.ok) throw new Error(f + ': ' + r.status);
  const sum = new Uint8Array(await crypto.subtle.digest('SHA-256', await r.clone().arrayBuffer()));
  if (![...sum].map(b => b.toString(16).padStart(2, '0')).join('').startsWith(FILES[f])) throw new Error(f + ' is from another version');   // a release still on its way out: tried again later
  await cache.put(key(f), r);
}
addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => Promise.all(Object.keys(FILES).map(f => keep(c, f))))));
addEventListener('activate', e => e.waitUntil((async () => {
  const c = await caches.open(CACHE), want = new Set(Object.keys(FILES).map(key));
  for (const r of await c.keys()) if (!want.has(r.url)) await c.delete(r);
  await clients.claim();
})()));
addEventListener('message', e => { if (e.data === 'use') skipWaiting(); });
addEventListener('fetch', e => {
  const u = new URL(e.request.url), base = registration.scope;
  if (e.request.method !== 'GET' || !(u.origin + u.pathname).startsWith(base)) return;
  const f = (u.origin + u.pathname).slice(base.length) || 'index.html';
  if (!Object.hasOwn(FILES, f)) return;
  e.respondWith(caches.open(CACHE).then(c => c.match(key(f))).then(r => r || fetch(e.request)));
});
