// Canelita: caché mínima para que la app instalada abra aunque falle la red.
// Siempre se intenta primero la red (así las versiones nuevas llegan solas); la copia guardada solo se usa si no hay conexión.
// La glucosa (/api/…) nunca se guarda: se pide siempre en directo.
const CACHE = 'canelita-v1';
const OK_HOSTS = [self.location.host, 'cdn.jsdelivr.net', 'fonts.googleapis.com', 'fonts.gstatic.com'];
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || !OK_HOSTS.includes(u.host) || u.pathname.startsWith('/api/')) return;
  e.respondWith(
    fetch(e.request).then(r => {
      if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)).catch(() => {}); }
      return r;
    }).catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || (e.request.mode === 'navigate' ? caches.match('./') : undefined)).then(r => r || Response.error()))
  );
});
