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
// Avisos de glucosa que manda el servidor (también con la app cerrada). Si Canelita está a la vista, la notificación
// sale callada: el aviso con sonido ya lo da la propia app.
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch {}
  e.waitUntil((async () => {
    const cs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const visible = cs.some(c => c.visibilityState === 'visible');
    const real = d.tipo && d.tipo !== 'prueba';
    await self.registration.showNotification(d.t || 'Canelita', {
      body: d.b || '', icon: 'icon-192.png', badge: 'icon-192.png', tag: 'canelita-glucosa', renotify: !visible, silent: visible,
      requireInteraction: d.tipo === 'muyBaja', data: d, vibrate: visible ? undefined : (d.tipo === 'muyBaja' ? [300, 120, 300, 120, 300] : [220, 120, 220]),
      actions: real ? [{ action: 'visto', title: 'Visto' }, { action: '30', title: '30 min' }] : [],
    });
  })());
});
// Tocar la notificación abre Canelita (o la trae al frente). Sus botones «Visto» y «30 min» callan el aviso sin abrirla.
self.addEventListener('notificationclick', e => {
  e.notification.close();
  if (e.action === 'visto' || e.action === '30') {
    e.waitUntil(self.registration.pushManager.getSubscription().then(sub => sub && fetch('api/avisos/accion', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ endpoint: sub.endpoint, accion: e.action }) })).catch(() => {}));
    return;
  }
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(cs => (cs[0] ? cs[0].focus() : self.clients.openWindow('./'))));
});
