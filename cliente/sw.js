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
// Cómo se ve: la cara de su mascota como imagen, una huella en la barra de estado, un emoji según el aviso y dos botones.
// Los avisos de verdad se quedan en pantalla hasta que se tocan y suenan y vibran cada vez que se repiten (el sonido es el
// de notificaciones del móvil: una web no puede poner otro ni saltarse el modo silencio).
const EMOJI = { muyBaja: '🆘', baja: '🔻', alta: '🔺', muyAlta: '⚠️', bajando: '↘️', subiendo: '↗️', sinDatos: '📡', prueba: '🔔' };
const VIBRA = { muyBaja: [500, 150, 500, 150, 500, 150, 800], baja: [300, 120, 300, 120, 300], muyAlta: [300, 120, 300, 120, 300], prueba: [200, 100, 200] };
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch {}
  e.waitUntil((async () => {
    const cs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const visible = cs.some(c => c.visibilityState === 'visible');
    const real = d.tipo && d.tipo !== 'prueba';
    const cara = typeof d.m === 'string' && /^[a-z0-9_]{2,30}$/.test(d.m) ? `assets/avatares/${d.m}.webp` : 'icon-192.png';
    await self.registration.showNotification(`${EMOJI[d.tipo] || ''} ${d.t || 'Canelita'}`.trim(), {
      body: d.b || '', icon: cara, badge: 'badge-96.png', tag: 'canelita-glucosa', renotify: true, silent: visible,
      requireInteraction: real, timestamp: Number(d.ts) || Date.now(), data: d, lang: 'es',
      vibrate: visible ? undefined : (VIBRA[d.tipo] || [250, 120, 250]),
      actions: real ? [{ action: 'visto', title: '✓ Visto' }, { action: '30', title: '⏰ En 30 min' }] : [],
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
