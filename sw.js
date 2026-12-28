/* Keeps the whole of Ideate on the iPad, so it opens and works with no internet.
   build.py fills in FILES: every file of the site with a hash of what is in it. A release changes the hashes, which makes this
   file itself different; the browser sees that, runs install again, and only the files that changed are fetched.
   Files are kept under name?h=hash, so the version in use stays whole until the new one is complete and takes over. */
const FILES = {
 "index.html": "6de8c650b4f5a38c",
 "manifest.webmanifest": "a81f6f8a87c41ad5",
 "apple-touch-icon.png": "38b0692e555b7f5d",
 "icon-192.png": "2a70d1fd3d7cb71e",
 "icon-512.png": "69213d1916ce8ef4",
 "three.min.js": "9274bbcec8d96168",
 "manifold.js": "ca3c8a88df63bb30",
 "manifold.wasm": "b172438703ef72de",
 "pdf.min.js": "44ec6f011027ee77",
 "pdf.worker.min.js": "bd88805178a26c72",
 "rhino3dm.js": "d05140aaa58d80fe",
 "rhino3dm.wasm": "20a91f630bf065a5",
 "inter-cyrillic-ext.woff2": "5c1368cd7e58bef1",
 "inter-cyrillic.woff2": "b79dfca183e19e35",
 "inter-greek-ext.woff2": "5f0b6a188c6e7e0b",
 "inter-greek.woff2": "1932849ebef77917",
 "inter-latin-ext.woff2": "67278d9f80ca49fb",
 "inter-latin.woff2": "b7d69bafd0704aab",
 "inter-vietnamese.woff2": "aa031584c23259a2"
};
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
