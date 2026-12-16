// Canelita: avisos de glucosa con la app cerrada (notificaciones «Web Push»).
// Aquí está lo que no depende del resto del servidor: firmar y cifrar la notificación (sin librerías, con node:crypto)
// y decidir cuándo toca avisar. El servidor (server.mjs) pone la base de datos y la lectura del sensor.
//
// Cómo funciona: el navegador de cada dispositivo se «suscribe» y da una dirección (endpoint) de su servicio de
// notificaciones (Google, Apple, Mozilla o Microsoft) y dos claves. El servidor manda ahí el aviso cifrado con esas
// claves (RFC 8291, aes128gcm) y firmado con las claves VAPID del servidor (RFC 8292). Solo ese navegador puede leerlo.
import { createECDH, createHmac, createCipheriv, createSign, createPrivateKey, randomBytes } from 'node:crypto';

const b64u = b => Buffer.from(b).toString('base64url');
const hmac = (k, d) => createHmac('sha256', k).update(d).digest();

// Solo se envía a los servicios de notificaciones de los navegadores: el endpoint lo manda el cliente y no puede servir
// para que el servidor llame a cualquier dirección.
const HOSTS = [/^fcm\.googleapis\.com$/, /\.push\.services\.mozilla\.com$/, /\.notify\.windows\.com$/, /\.push\.apple\.com$/];
export function endpointOk(u) {
  try { const x = new URL(u); return typeof u === 'string' && u.length <= 1000 && x.protocol === 'https:' && HOSTS.some(r => r.test(x.hostname)); } catch { return false; }
}
export function limpiaSub(s) {
  const k = s && s.keys;
  if (!s || !endpointOk(s.endpoint) || !k || typeof k.p256dh !== 'string' || typeof k.auth !== 'string') return null;
  if (!/^[A-Za-z0-9_-]{80,100}$/.test(k.p256dh) || !/^[A-Za-z0-9_-]{16,32}$/.test(k.auth)) return null;
  return { endpoint: s.endpoint, p256dh: k.p256dh, auth: k.auth };
}

// Claves VAPID del servidor (se generan una vez y van en .env): publica = 65 bytes, privada = 32 bytes, en base64url.
export function generarClaves() { const e = createECDH('prime256v1'); e.generateKeys(); return { publica: b64u(e.getPublicKey()), privada: b64u(e.getPrivateKey()) }; }
export function clavesOk(v) {
  try { return Buffer.from(v.publica, 'base64url').length === 65 && Buffer.from(v.privada, 'base64url').length === 32; } catch { return false; }
}
function firma(endpoint, v) {
  const pub = Buffer.from(v.publica, 'base64url');
  const key = createPrivateKey({ format: 'jwk', key: { kty: 'EC', crv: 'P-256', d: v.privada, x: b64u(pub.subarray(1, 33)), y: b64u(pub.subarray(33, 65)) } });
  const head = b64u(JSON.stringify({ typ: 'JWT', alg: 'ES256' }));
  const body = b64u(JSON.stringify({ aud: new URL(endpoint).origin, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: v.contacto }));
  const sig = createSign('SHA256').update(head + '.' + body).sign({ key, dsaEncoding: 'ieee-p1363' });
  return `vapid t=${head}.${body}.${b64u(sig)}, k=${v.publica}`;
}
// Cifra el texto para un navegador concreto. «prueba» deja fijar la clave efímera y la sal (solo para comprobar el cifrado).
export function cifrar(sub, texto, prueba) {
  const ua = Buffer.from(sub.p256dh, 'base64url'), auth = Buffer.from(sub.auth, 'base64url');
  const e = createECDH('prime256v1');
  if (prueba) e.setPrivateKey(prueba.privada); else e.generateKeys();
  const as = e.getPublicKey(), secreto = e.computeSecret(ua);
  const ikm = hmac(hmac(auth, secreto), Buffer.concat([Buffer.from('WebPush: info\0'), ua, as, Buffer.from([1])]));
  const sal = prueba ? prueba.sal : randomBytes(16), prk = hmac(sal, ikm);
  const cek = hmac(prk, Buffer.concat([Buffer.from('Content-Encoding: aes128gcm\0'), Buffer.from([1])])).subarray(0, 16);
  const nonce = hmac(prk, Buffer.concat([Buffer.from('Content-Encoding: nonce\0'), Buffer.from([1])])).subarray(0, 12);
  const c = createCipheriv('aes-128-gcm', cek, nonce);
  const enc = Buffer.concat([c.update(Buffer.concat([Buffer.from(texto, 'utf8'), Buffer.from([2])])), c.final(), c.getAuthTag()]);
  const cab = Buffer.alloc(21); sal.copy(cab, 0); cab.writeUInt32BE(4096, 16); cab[20] = as.length;
  return Buffer.concat([cab, as, enc]);
}
// Manda una notificación. Devuelve { ok, status, gone }: «gone» = el navegador ya no tiene esa suscripción (hay que borrarla).
export async function enviar(sub, datos, v, ttl = 900) {
  if (!endpointOk(sub.endpoint)) return { ok: false, status: 0, gone: true };
  let r = null;
  try {
    r = await fetch(sub.endpoint, { method: 'POST', body: cifrar(sub, JSON.stringify(datos)),
      headers: { authorization: firma(sub.endpoint, v), 'content-encoding': 'aes128gcm', 'content-type': 'application/octet-stream', ttl: String(ttl), urgency: 'high' } });
  } catch { return { ok: false, status: 0, gone: false }; }
  return { ok: r.ok, status: r.status, gone: r.status === 404 || r.status === 410 };
}

/* ---------- cuándo avisar (la misma lógica que la app cuando está abierta) ---------- */
export const RANGOS = { veryLow: 54, low: 70, high: 180, veryHigh: 250 };
export const SIN_DATOS_MIN = 20;
const AVISOS = {
  muyBaja:  { t: 'Glucosa muy baja', nivel: 4, d: 'Mira la app de tu sensor.' },
  baja:     { t: 'Glucosa baja',     nivel: 3, d: 'Mira la app de tu sensor.' },
  muyAlta:  { t: 'Glucosa muy alta', nivel: 3, d: 'Mira la app de tu sensor.' },
  alta:     { t: 'Glucosa alta',     nivel: 2, d: 'Mira la app de tu sensor.' },
  bajando:  { t: 'Baja rápido',      nivel: 1, d: 'Sigue en rango, pero baja deprisa.' },
  subiendo: { t: 'Sube rápido',      nivel: 1, d: 'Sigue en rango, pero sube deprisa.' },
  sinDatos: { t: 'Sin datos de glucosa', nivel: 1, d: '' },
};
const flecha = r => (r == null ? '' : r >= 2 ? '↑' : r >= 1 ? '↗' : r <= -2 ? '↓' : r <= -1 ? '↘' : '→');
function enSilencio(aj, ahora) {
  if (!aj.sil) return false;
  let hm = '';
  try { hm = new Date(ahora).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: typeof aj.zona === 'string' ? aj.zona : undefined }); }
  catch { hm = new Date(ahora).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false }); }
  const p = s => { const [h, m] = String(s).split(':').map(Number); return ((h || 0) % 24) * 60 + (m || 0); };
  const m = p(hm), a = p(aj.desde || '23:00'), b = p(aj.hasta || '07:00');
  return a === b ? false : a < b ? (m >= a && m < b) : (m >= a || m < b);
}
// st: estado del episodio de ese dispositivo { tipo, last, ack, snooze, noData }. lectura: { mgdl, time } o null.
// Devuelve el aviso que toca mandar ahora ({ tipo, t, b }) o null.
export function evaluar(st, aj, lectura, ritmo, rangos, ahora = Date.now(), motivo = '') {
  aj = aj || {}; const rg = rangos || RANGOS;
  const activo = t => aj.on !== false && (t === 'bajando' || t === 'subiendo' ? aj.rapido !== false : aj[t] !== false);
  const fresca = !!lectura && ahora - lectura.time < SIN_DATOS_MIN * 60000;
  let tipo = null;
  if (fresca) {
    st.noData = 0; const v = lectura.mgdl;
    tipo = v <= rg.veryLow ? 'muyBaja' : v >= rg.veryHigh ? 'muyAlta' : v <= rg.low ? 'baja' : v >= rg.high ? 'alta'
         : ritmo != null && ritmo <= -2 ? 'bajando' : ritmo != null && ritmo >= 2 ? 'subiendo' : null;
  } else {
    st.noData = st.noData || (lectura ? lectura.time : ahora);
    if (ahora - st.noData >= SIN_DATOS_MIN * 60000) tipo = 'sinDatos';
  }
  if (tipo && !activo(tipo)) tipo = null;
  if (!tipo) { st.tipo = null; st.last = 0; st.ack = false; st.snooze = 0; return null; }
  if (tipo !== st.tipo) {
    const peor = AVISOS[tipo].nivel > (st.tipo ? AVISOS[st.tipo].nivel : 0);
    st.tipo = tipo;
    if (peor) { st.ack = false; st.snooze = 0; st.last = 0; }
  }
  if (st.ack || ahora < (st.snooze || 0)) return null;
  const rep = tipo === 'muyBaja' ? Math.min(Number(aj.repetir) || 5, 5) : Number(aj.repetir) || 0;   // la muy baja insiste cada 5 min hasta «Visto»
  if (st.last && !(rep > 0 && tipo !== 'sinDatos' && ahora - st.last >= rep * 60000)) return null;   // «sin datos» avisa una vez por episodio
  if (enSilencio(aj, ahora) && tipo !== 'muyBaja') return null;       // en silencio solo pasa la muy baja
  st.last = ahora;
  const a = AVISOS[tipo];
  if (tipo === 'sinDatos') return { tipo, t: a.t, b: motivo || `No llega glucosa desde hace ${Math.max(SIN_DATOS_MIN, Math.round((ahora - st.noData) / 60000))} min.` };
  return { tipo, t: `${a.t} · ${lectura.mgdl} mg/dL ${flecha(ritmo)}`.trim(), b: a.d };
}
export function accion(st, cual, ahora = Date.now()) {               // «Visto» o «30 min» pulsados en la notificación o en la app
  if (cual === 'visto') st.ack = true;
  else if (cual === '30') { st.snooze = ahora + 30 * 60000; st.last = 0; }
}
