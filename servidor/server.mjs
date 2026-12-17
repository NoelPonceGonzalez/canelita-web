// Servidor de Canelita (Node 18 o posterior, sin dependencias en producción).
//
//   npm run dev                desarrollo: se reinicia solo al cambiar el código (nodemon, ver nodemon.json)
//   node server.mjs            producción (Render), y abrir http://localhost:8788
//
// Hace cuatro cosas:
//   1. Sirve la web (index.html, iconos, el león…).
//   2. /api/glucosa   el lector de Libre y Dexcom (el mismo de _worker.js).
//   3. /api/auth/...  entrar (con correo o nombre de usuario), crear cuenta por pasos (código al correo, luego usuario y contraseña), renovar la sesión, salir y recuperar la contraseña, con Supabase Auth.
//   4. /api/perfil    los rangos y la fuente de cada usuario, guardados en la tabla «perfiles» de Supabase.
//
// La web que sirve está en ../cliente; este archivo y el resto del servidor, en esta carpeta (servidor).
//
// Configuración (variables de entorno, o un archivo .env junto a este, en la carpeta servidor):
//   SUPABASE_URL        https://xxxx.supabase.co
//   SUPABASE_ANON_KEY   la clave pública del proyecto («anon» o «publishable»). Nunca la «service_role» / «secret».
//   PORT                opcional; por defecto 8788 (Render pone la suya)
// Sin SUPABASE_URL la app funciona como antes, sin login.
//
// Las contraseñas de Canelita las comprueba Supabase: este servidor no las guarda ni las escribe en ningún registro.
// Tampoco guarda en la base de datos las contraseñas del sensor: esas se quedan solo en el móvil de cada uno.

import http from 'node:http';
import { gzipSync } from 'node:zlib';
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';
import { readFile, stat } from 'node:fs/promises';
import { existsSync, readFileSync } from 'node:fs';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import worker from './_worker.js';
import * as stripe from './stripe.mjs';
import * as avisos from './avisos.mjs';

const here = fileURLToPath(new URL('.', import.meta.url));        // carpeta servidor
const root = fileURLToPath(new URL('../cliente/', import.meta.url)); // carpeta cliente: lo único que se sirve

/* ---------- configuración ---------- */
const envFile = join(here, '.env');
if (existsSync(envFile)) {
  for (const line of readFileSync(envFile, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
    if (m && !line.trim().startsWith('#') && process.env[m[1]] === undefined) process.env[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
}
const SB_URL = (process.env.SUPABASE_URL || '').replace(/\/+$/, '');
const SB_KEY = process.env.SUPABASE_ANON_KEY || '';
const PORT = Number(process.env.PORT) || 8788;
// Dirección pública de la app (opcional). Es adonde llevan los botones de los correos. Si no se pone, se usa la
// dirección desde la que se ha abierto la app. Supabase solo la acepta si está en su lista de «Redirect URLs».
const APP_URL = (process.env.APP_URL || '').replace(/\/+$/, '');
// Clave para cifrar el permiso de sesión del sensor que se guarda en Supabase (32 bytes en base64). Sin ella no se
// puede vincular el sensor a la cuenta. Si cambia, los sensores vinculados dejan de valer y hay que volver a vincularlos.
const SENSOR_KEY = (() => {
  const v = (process.env.SENSOR_KEY || '').trim();
  const k = /^[0-9a-f]{64}$/i.test(v) ? Buffer.from(v, 'hex') : Buffer.from(v, 'base64');
  return k.length === 32 ? k : null;
})();
const AUTH = !!(SB_URL && SB_KEY);
// Tienda de mascotas (Stripe). Hacen falta las tres; si falta alguna, la tienda dice que los pagos no están activos
// y no se desbloquea nada. Nunca se simula un pago.
//   STRIPE_SECRET_KEY       clave secreta de Stripe (sk_test_… para pruebas, sk_live_… para cobrar de verdad)
//   STRIPE_WEBHOOK_SECRET   secreto de firma del webhook (whsec_…)
//   SUPABASE_SERVICE_KEY    clave de servicio de Supabase («service_role» o «secret»): solo para registrar compras
const STRIPE_KEY = (process.env.STRIPE_SECRET_KEY || '').trim();
const STRIPE_WHSEC = (process.env.STRIPE_WEBHOOK_SECRET || '').trim();
const SB_SERVICE = (process.env.SUPABASE_SERVICE_KEY || '').trim();
const PAGOS_OK = /^(sk|rk)_(test|live)_/.test(STRIPE_KEY) && /^whsec_/.test(STRIPE_WHSEC)
  && (/^sb_secret_/.test(SB_SERVICE) || decodeJwtRole(SB_SERVICE) === 'service_role');
const PAGOS = !!(AUTH && PAGOS_OK);
// Avisos de glucosa con la app cerrada (notificaciones push). Para que funcionen hacen falta:
//   VAPID_PUBLIC_KEY / VAPID_PRIVATE_KEY   las claves del servidor para firmar las notificaciones (se generan una vez)
//   VAPID_CONTACT                          un «mailto:» de contacto, que piden los servicios de notificaciones
//   SUPABASE_SERVICE_KEY                   para leer, sin que el usuario esté conectado, a quién hay que vigilar
//   SENSOR_KEY                             para leer la glucosa con el permiso guardado
// Y un servidor que no se duerma: es él quien mira la glucosa cada 2 minutos.
const VAPID = { publica: (process.env.VAPID_PUBLIC_KEY || '').trim(), privada: (process.env.VAPID_PRIVATE_KEY || '').trim(), contacto: (process.env.VAPID_CONTACT || '').trim() };
const SERVICE_OK = /^sb_secret_/.test(SB_SERVICE) || decodeJwtRole(SB_SERVICE) === 'service_role';
const PUSH = !!(AUTH && SENSOR_KEY && SERVICE_OK && /^mailto:.+@.+|^https:\/\//.test(VAPID.contacto) && avisos.clavesOk(VAPID));
if (SB_KEY && /service_role|^sb_secret_/.test(SB_KEY + (decodeJwtRole(SB_KEY) || ''))) {
  console.error('SUPABASE_ANON_KEY tiene una clave secreta (service_role). Pon la clave pública («anon» o «publishable»).');
  process.exit(1);
}
function decodeJwtRole(jwt) {
  try { return JSON.parse(Buffer.from(jwt.split('.')[1], 'base64url').toString()).role; } catch { return null; }
}

/* ---------- utilidades ---------- */
const SECURITY = {
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'same-origin',
  'x-frame-options': 'DENY',
  'permissions-policy': 'camera=(), microphone=(), geolocation=()',
};
function send(res, status, body, headers = {}) {
  res.writeHead(status, { ...SECURITY, ...headers });
  res.end(body);
}
const json = (res, status, obj) => send(res, status, JSON.stringify(obj), { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' });
const fail = (res, error, mensaje, status = 400) => json(res, status, { ok: false, error, mensaje });

async function readBody(req, limit = 16 * 1024) {
  const chunks = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > limit) throw Object.assign(new Error('grande'), { tooBig: true }); chunks.push(c); }
  return Buffer.concat(chunks);
}
async function readJson(req) {
  try { return JSON.parse((await readBody(req)).toString('utf8') || '{}'); } catch (e) { if (e.tooBig) throw e; return null; }
}
// Dirección a la que vuelven los enlaces de los correos (la propia app).
const appUrl = req => (APP_URL || origin(req)) + '/';
function origin(req) {
  const proto = (req.headers['x-forwarded-proto'] || '').split(',')[0].trim() || (req.socket.encrypted ? 'https' : 'http');
  return `${proto}://${req.headers['x-forwarded-host'] || req.headers.host}`;
}
// Las peticiones que cambian algo solo se aceptan desde la propia web (evita que otra página las haga en tu nombre).
function sameOrigin(req) {
  const o = req.headers.origin;
  return !o || o === origin(req);
}

// Freno sencillo para los intentos de entrar y de crear cuentas: 10 por minuto y por IP.
const hits = new Map();
function limited(req, key, max = 10, windowMs = 60_000) {
  const ip = (req.headers['x-forwarded-for'] || '').split(',')[0].trim() || req.socket.remoteAddress || '?';
  const k = key + '|' + ip, now = Date.now();
  const list = (hits.get(k) || []).filter(t => now - t < windowMs);
  list.push(now); hits.set(k, list);
  if (hits.size > 5000) for (const [kk, v] of hits) if (!v.some(t => now - t < windowMs)) hits.delete(kk);
  return list.length > max;
}

/* ---------- Supabase ---------- */
async function sb(path, { method = 'GET', token, body, headers = {}, apikey = SB_KEY } = {}) {
  let r;
  try {
    r = await fetch(SB_URL + path, {
      method,
      headers: { apikey, authorization: `Bearer ${token || apikey}`, 'content-type': 'application/json', accept: 'application/json', ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw { status: 502, error: 'supabase', mensaje: 'No se puede conectar con la base de datos. Inténtalo en un momento.' };
  }
  const text = await r.text(); let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  return { status: r.status, ok: r.ok, data };
}
// Con la clave de servicio: solo para lo que el usuario no puede hacer por sí mismo (registrar y confirmar compras).
const sbAdmin = (path, opts = {}) => sb(path, { ...opts, token: SB_SERVICE, apikey: SB_SERVICE });
// Traduce los errores de Supabase Auth a mensajes para el usuario.
function authError(data) {
  const code = data?.error_code || data?.code || data?.error || '';
  const msg = String(data?.msg || data?.error_description || data?.message || '');
  if (/invalid_credentials|invalid_grant/.test(code) || /invalid login/i.test(msg)) return ['credenciales', 'Usuario, correo o contraseña incorrectos.'];
  if (/usuario_ocupado/.test(msg)) return ['usuario-ocupado', 'Ese nombre de usuario ya está cogido. Prueba con otro.'];
  if (/usuario_no_valido/.test(msg)) return ['usuario', 'El nombre de usuario no es válido.'];
  if (/email_not_confirmed/.test(code) || /not confirmed/i.test(msg)) return ['sin-confirmar', 'Todavía no has confirmado el correo. Busca el mensaje de confirmación (mira también en spam).'];
  if (/user_already_exists|email_exists/.test(code) || /already registered/i.test(msg)) return ['existe', 'Ya hay una cuenta con ese correo. Entra con ella.'];
  if (/weak_password/.test(code) || /password should be/i.test(msg)) return ['debil', 'La contraseña es demasiado corta o sencilla. Usa al menos 5 caracteres.'];
  if (/email_address_invalid|validation_failed/.test(code) || /invalid.*email|unable to validate email/i.test(msg)) return ['correo', 'Ese correo no parece válido.'];
  if (/over_email_send_rate_limit|over_request_rate_limit/.test(code) || /rate limit/i.test(msg)) return ['limite', 'Demasiados intentos seguidos. Espera unos minutos.'];
  if (/signup_disabled/.test(code)) return ['cerrado', 'Ahora mismo no se pueden crear cuentas nuevas.'];
  if (/refresh_token|session/.test(code) || /refresh token/i.test(msg)) return ['sesion', 'Tu sesión ha caducado. Vuelve a entrar.'];
  return ['auth', 'No se ha podido completar. Inténtalo otra vez.'];
}
const session = d => ({ access: d.access_token, refresh: d.refresh_token, expiresAt: Date.now() + (Number(d.expires_in) || 3600) * 1000, email: d.user?.email || '', usuario: d.user?.user_metadata?.usuario || '' });
const validEmail = e => typeof e === 'string' && e.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);
const validPass = p => typeof p === 'string' && p.length >= 5 && p.length <= 128;
// Supabase no admite contraseñas de menos de 6 caracteres. A las de 5 se les añade siempre el mismo final antes de
// mandarlas (al crearlas, al cambiarlas y al entrar), así que para el usuario su contraseña sigue siendo la de 5.
const sbPass = p => (typeof p === 'string' && p.length === 5 ? p + '#canelita' : p);
// Nombre de usuario: de 3 a 20 letras minúsculas sin tildes, números, punto o guion bajo. Nunca lleva @, así se distingue del correo.
const validUser = u => typeof u === 'string' && /^[a-z0-9._]{3,20}$/.test(u);
const rpc = (fn, args) => sb(`/rest/v1/rpc/${fn}`, { method: 'POST', body: args });
// Añade a la sesión su nombre de usuario; «completa» dice si la cuenta ya lo tiene (si no, falta el paso 3).
async function withUsuario(ses, id) {
  const u = await sb(`/rest/v1/usuarios?id=eq.${encodeURIComponent(id || '')}&select=usuario`, { token: ses.access });
  const usuario = u.ok && Array.isArray(u.data) && u.data[0] ? u.data[0].usuario : '';
  return { completa: !!usuario, sesion: { ...ses, usuario } };
}

async function userFromToken(req) {
  const h = req.headers.authorization || '';
  const token = h.startsWith('Bearer ') ? h.slice(7) : '';
  if (!token || token.length > 4096) return null;
  const r = await sb('/auth/v1/user', { token });
  return r.ok && r.data?.id ? { id: r.data.id, email: r.data.email, token } : null;
}

/* ---------- perfil: lo que se guarda de cada usuario ---------- */
const MODES = ['none', 'demo', 'libre', 'dexcom', 'nightscout'];
// La lista de mascotas está en la tabla «mascotas» (catálogo); aquí solo se mira que el nombre tenga buena forma.
const MASCOTA_POR_DEFECTO = 'leon';                              // la de las cuentas nuevas (gratis)
const cleanMascota = m => (typeof m === 'string' && /^[a-z0-9_]{2,30}$/.test(m) ? m : null);

/* ---------- roles y permisos ----------
   El rol (user/legacy/admin) y el plan están en la tabla «cuentas», que el usuario puede leer pero no cambiar. Los permisos
   se deciden aquí, en el servidor, a partir del rol y del plan; la app solo los enseña. Para añadir suscripciones:
   nuevos planes en «cuentas.plan» y sus permisos en PERMISOS_PLAN. */
const PERMISOS_ROL = {
  user:  ['app', 'mascotas.gratis', 'mascotas.propias'],
  admin: ['*'],                                                     // todo, también lo que se añada en el futuro
  legacy: ['*', 'demo'],                                            // por encima de admin: todo lo suyo y, además, la demo
};
const PERMISOS_PLAN = { gratis: [] };                                 // p. ej. premium: ['mascotas.premium', …]
function permisos(rol, plan) {
  return [...new Set([...(PERMISOS_ROL[rol] || PERMISOS_ROL.user), ...(PERMISOS_PLAN[plan] || [])])];
}
const tiene = (lista, permiso) => lista.includes('*') || lista.includes(permiso);
// Accesorios del probador (los mismos que en la web, cliente/index.html → WEAR). Admin y legacy los tienen todos; los demás
// los desbloquean de uno en uno. El precio se decide aquí, nunca en el navegador, y depende de la categoría (ver ACC_PRECIOS).
const ACCESORIOS = {
  cabeza_dino: 'Crestas de dino', cabeza_dragon: 'Cuernos de dragón', cabeza_alien: 'Antenas de alien', cabeza_magdalena: 'Gorro magdalena', cabeza_tiburon: 'Aleta de tiburón',
  cabeza_arcoiris: 'Arcoíris', cabeza_cresta: 'Cresta punk', cabeza_nube: 'Nubecita', cabeza_flores: 'Corona de flores', cabeza_diablo: 'Cuernitos',
  cara_nochevieja: 'Gafas 2027', cara_visor: 'Visor futurista', cara_buceo: 'Gafas de buceo', cara_bigote: 'Bigote',
  cuello_alas: 'Alas de ángel', cuello_murcielago: 'Alas de murciélago', cuello_capa: 'Capa de héroe', cuello_flotador: 'Flotador de patito', cuello_luces: 'Luces de Navidad', cuello_pinchos: 'Collar de pinchos',
  cabeza_copa: 'Chistera', cabeza_corona: 'Corona', cabeza_helice: 'Gorra de hélice', cabeza_fiesta: 'Gorro de fiesta', cabeza_gorra: 'Gorra', cabeza_lana: 'Gorro de lana',
  cabeza_lazo: 'Lazo', cabeza_flor: 'Flor', cabeza_vaquero: 'Sombrero vaquero', cabeza_mago: 'Sombrero de mago', cabeza_chef: 'Gorro de chef', cabeza_santa: 'Gorro de Navidad',
  cabeza_vikingo: 'Casco vikingo', cabeza_pirata: 'Pañuelo pirata', cabeza_unicornio: 'Cuerno de unicornio', cabeza_rana: 'Gorro de rana', cabeza_seta: 'Gorro de seta',
  cabeza_conejo: 'Orejas de conejo', cabeza_gato: 'Orejas de gato', cabeza_reno: 'Cuernos de reno', cabeza_tiara: 'Tiara', cabeza_aureola: 'Aureola', cabeza_boina: 'Boina',
  cabeza_paja: 'Sombrero de paja', cabeza_marinero: 'Gorro de marinero', cabeza_birrete: 'Birrete', cabeza_obra: 'Casco de obra',
  cara_redondas: 'Gafas redondas', cara_sol: 'Gafas de sol', cara_rosas: 'Gafas rosas', cara_estrella: 'Gafas de estrella', cara_corazon: 'Gafas de corazón', cara_aviador: 'Gafas de aviador',
  cara_tresd: 'Gafas 3D', cara_pixel: 'Gafas píxel', cara_esqui: 'Gafas de nieve', cara_antifaz: 'Antifaz', cara_monoculo: 'Monóculo', cara_parche: 'Parche',
  cuello_collar: 'Collar', cuello_panuelo: 'Pañuelo', cuello_pajarita: 'Pajarita', cuello_cascabel: 'Cascabel', cuello_bufanda: 'Bufanda', cuello_corbata: 'Corbata', cuello_lazo: 'Lazo grande',
  cuello_medalla: 'Medalla', cuello_cadena: 'Cadena', cuello_perlas: 'Collar de perlas', cuello_lei: 'Collar de flores', cuello_corazon: 'Colgante de corazón', cuello_hueso: 'Colgante de hueso',
  cuello_sheriff: 'Placa de sheriff', cuello_guirnalda: 'Guirnalda',
};
// Categorías: básico (no se mueve), animado (tiene una pieza que se mueve sola: hélice, pompón, colgante, luces…) y especial
// (lo más vistoso). Lo que no está en ninguna lista es básico. Las mismas listas están en la web (WEAR_CATS) para las etiquetas.
const ACC_ANIMADO = new Set(['cabeza_helice', 'cabeza_lana', 'cabeza_santa', 'cabeza_conejo', 'cabeza_birrete', 'cabeza_alien',
  'cuello_medalla', 'cuello_cascabel', 'cuello_corazon', 'cuello_hueso', 'cuello_cadena', 'cuello_luces']);
const ACC_ESPECIAL = new Set(['cuello_alas', 'cuello_murcielago', 'cuello_capa', 'cabeza_nube', 'cabeza_aureola', 'cabeza_magdalena', 'cara_visor']);
const ACC_PRECIOS = { basico: { centimos: 50, moneda: 'EUR' }, animado: { centimos: 100, moneda: 'EUR' }, especial: { centimos: 200, moneda: 'EUR' } };   // 0,50 € es el mínimo de Stripe
const catAccesorio = a => (ACC_ESPECIAL.has(a) ? 'especial' : ACC_ANIMADO.has(a) ? 'animado' : 'basico');
const precioAccesorio = a => ACC_PRECIOS[catAccesorio(a)];
const cleanAccesorio = a => (typeof a === 'string' && Object.hasOwn(ACCESORIOS, a) ? a : null);
const tieneAccesorio = (cuenta, a) => !!(cuenta && cuenta.accesorios && (cuenta.accesorios.todos || cuenta.accesorios.mios.includes(a)));
// Rol, plan, permisos y mascotas de un usuario, leídos con su propia sesión (cada uno solo ve lo suyo).
async function cuentaDe(user) {
  const [c, cat, propias, apodos, acc] = await Promise.all([
    sb(`/rest/v1/cuentas?id=eq.${encodeURIComponent(user.id)}&select=rol,plan`, { token: user.token }),
    sb('/rest/v1/mascotas?select=id,nombre,apodo,personalidad,gratis,precio_centimos,moneda,orden&order=orden', { token: user.token }),
    sb(`/rest/v1/mascotas_usuario?usuario=eq.${encodeURIComponent(user.id)}&select=mascota`, { token: user.token }),
    sb(`/rest/v1/apodos?usuario=eq.${encodeURIComponent(user.id)}&select=mascota,apodo`, { token: user.token }),
    sb(`/rest/v1/accesorios_usuario?usuario=eq.${encodeURIComponent(user.id)}&select=accesorio`, { token: user.token }),   // si la tabla aún no existe, no tiene ninguno
  ]);
  const mios = new Map(((apodos.ok && apodos.data) || []).map(x => [x.mascota, x.apodo]));
  if (!c.ok || !cat.ok || !propias.ok) throw { status: 502, error: 'supabase', mensaje: 'No se ha podido leer tu cuenta. Inténtalo en un momento.' };
  const fila = Array.isArray(c.data) && c.data[0] ? c.data[0] : { rol: 'user', plan: 'gratis' };
  const lista = permisos(fila.rol, fila.plan);
  const mias = new Set((propias.data || []).map(x => x.mascota));
  const mascotas = (cat.data || []).map(m => ({
    id: m.id, nombre: m.nombre, apodo: m.apodo || m.nombre, miApodo: mios.get(m.id) || '', personalidad: m.personalidad || '', gratis: !!m.gratis,
    precio: m.gratis ? null : (m.precio_centimos ? { centimos: m.precio_centimos, moneda: m.moneda || 'EUR' } : null),
    desbloqueada: tiene(lista, 'mascotas.todas') || (m.gratis && tiene(lista, 'mascotas.gratis')) || (mias.has(m.id) && tiene(lista, 'mascotas.propias')),
  }));
  const accesorios = { todos: tiene(lista, 'accesorios.todos'), mios: ((acc.ok && Array.isArray(acc.data) && acc.data) || []).map(x => x.accesorio).filter(cleanAccesorio),
    precio: ACC_PRECIOS.basico, precios: ACC_PRECIOS, categorias: { animado: [...ACC_ANIMADO], especial: [...ACC_ESPECIAL] } };
  return { rol: fila.rol, plan: fila.plan, permisos: lista, mascotas, accesorios };
}
// Concede una compra que Stripe da por pagada. Si el usuario ya tenía esa mascota, se le devuelve el dinero.
async function concederPago(ses) {
  const compra = ses.metadata?.compra;
  if (!compra) throw { mensaje: 'Pago sin compra asociada' };
  const r = await sbAdmin('/rest/v1/rpc/conceder_compra', { method: 'POST', body: { p_compra: compra, p_referencia: ses.id, p_importe: ses.amount_total, p_moneda: ses.currency } });
  if (!r.ok) throw { mensaje: 'No se ha podido registrar la compra en la base de datos' };
  if (r.data === 'duplicada' && ses.payment_intent) {
    await stripe.devolver(STRIPE_KEY, ses.payment_intent, 'ya estaba desbloqueado').catch(e => console.error('Devolución:', e?.detalle || e));
    await marcarCompra(compra, 'reembolsada', 'duplicada');
  }
  return r.data;
}
async function marcarCompra(id, estado, soloSi = 'pendiente') {
  if (!id || !/^[0-9a-f-]{36}$/.test(id)) return;
  await sbAdmin(`/rest/v1/compras?id=eq.${id}&estado=eq.${soloSi}`, { method: 'PATCH', body: { estado }, headers: { prefer: 'return=minimal' } });
}

/* ---------- cifrado del permiso del sensor ----------
   AES-256-GCM con SENSOR_KEY. El id del usuario va como dato asociado: el permiso de una cuenta no se puede
   descifrar como si fuera de otra, aunque alguien copiara la fila. */
function seal(obj, userId) {
  const iv = randomBytes(12), c = createCipheriv('aes-256-gcm', SENSOR_KEY, iv);
  c.setAAD(Buffer.from(userId));
  const enc = Buffer.concat([c.update(JSON.stringify(obj), 'utf8'), c.final()]);
  return 'v1.' + Buffer.concat([iv, c.getAuthTag(), enc]).toString('base64');
}
function unseal(text, userId) {
  try {
    if (!String(text).startsWith('v1.')) return null;
    const buf = Buffer.from(text.slice(3), 'base64'), d = createDecipheriv('aes-256-gcm', SENSOR_KEY, buf.subarray(0, 12));
    d.setAAD(Buffer.from(userId)); d.setAuthTag(buf.subarray(12, 28));
    return JSON.parse(Buffer.concat([d.update(buf.subarray(28)), d.final()]).toString('utf8'));
  } catch { return null; }                                    // otra clave, otro usuario o datos tocados
}
// Para enseñar qué cuenta está vinculada sin guardarla entera: «pa•••@gmail.com», «ma•••o».
function maskAccount(u) {
  const [name, dom] = String(u).split('@');
  const vis = name.slice(0, Math.min(2, Math.max(1, name.length - 1)));
  return vis + '•••' + (dom ? '@' + dom : name.length > 3 ? name.slice(-1) : '');
}
// Energía, cariño y ropa de cada mascota (lo manda la app; aquí solo se limpia). «_activa» es la mascota que se estaba cuidando.
function cleanCare(o) {
  if (!o || typeof o !== 'object' || Array.isArray(o)) return null;
  const out = {}; let n = 0;
  const num = x => { x = Number(x); return Number.isFinite(x) ? Math.min(100, Math.max(0, Math.round(x * 10) / 10)) : 70; };
  for (const [id, v] of Object.entries(o)) {
    if (id === '_activa') { if (cleanMascota(v)) out._activa = v; continue; }
    if (!cleanMascota(id) || !v || typeof v !== 'object' || n >= 60) continue;
    const ropa = {};
    for (const k of ['cabeza', 'cara', 'cuello']) { const r = v.ropa && v.ropa[k]; ropa[k] = typeof r === 'string' && /^[a-z0-9_-]{1,40}$/.test(r) ? r : null; }
    const t = Number(v.t);
    out[id] = { e: num(v.e), c: num(v.c), t: Number.isFinite(t) && t > 0 ? Math.round(t) : Date.now(), ropa }; n++;
  }
  return n ? out : null;
}
// Ajustes de avisos de un dispositivo (los manda la app al suscribirse a las notificaciones).
function cleanAvisos(a) {
  a = a && typeof a === 'object' ? a : {}; const out = {};
  for (const k of ['on', 'muyBaja', 'baja', 'alta', 'muyAlta', 'rapido', 'sinDatos', 'sil']) out[k] = k === 'sil' ? a[k] === true : a[k] !== false;
  out.repetir = [0, 5, 10, 15, 30, 60].includes(Number(a.repetir)) ? Number(a.repetir) : 15;
  const hm = (v, d) => (typeof v === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(v) ? v : d);
  out.desde = hm(a.desde, '23:00'); out.hasta = hm(a.hasta, '07:00');
  out.zona = typeof a.zona === 'string' && /^[A-Za-z0-9_+\-\/]{1,64}$/.test(a.zona) ? a.zona : 'Europe/Madrid';
  return out;
}
function cleanRanges(r) {
  if (!r || typeof r !== 'object') return null;
  const out = {};
  for (const k of ['veryLow', 'low', 'high', 'veryHigh']) { const v = Number(r[k]); if (!Number.isFinite(v) || v < 20 || v > 600) return null; out[k] = Math.round(v); }
  if (!(out.veryLow < out.low && out.low < out.high && out.high < out.veryHigh)) return null;
  return out;
}
// De la fuente solo se guarda qué sensor es, el usuario de seguidor y la dirección de Nightscout. Nunca contraseñas ni tokens.
function cleanSource(s) {
  if (!s || typeof s !== 'object' || !MODES.includes(s.mode)) return null;
  return {
    mode: s.mode,
    user: '',                                     // la cuenta del sensor vive en la tabla «sensores» (enmascarada), no aquí
    url: typeof s.url === 'string' && /^https:\/\//i.test(s.url) ? s.url.trim().slice(0, 300) : '',
  };
}

/* ---------- rutas de la API ---------- */
async function api(req, res, url) {
  const p = url.pathname;

  if (p === '/api/glucosa') {
    const body = req.method === 'POST' ? await readBody(req) : undefined;
    const r = await worker.glucosa(new Request(origin(req) + p + url.search, { method: req.method, headers: { origin: req.headers.origin || '', 'content-type': 'application/json' }, body }));
    return send(res, r.status, await r.text(), Object.fromEntries(r.headers));
  }

  // «Despertador»: un servicio externo (cron-job.org) llama aquí cada 10 minutos para que Render no duerma el servidor
  // y así siga vigilando la glucosa para los avisos. No toca la base de datos: responde al momento.
  if (p === '/api/despierto' && (req.method === 'GET' || req.method === 'HEAD')) return json(res, 200, { ok: true, avisos: PUSH });
  if (p === '/api/config' && req.method === 'GET') return json(res, 200, { ok: true, auth: AUTH, pagos: PAGOS, push: PUSH, vapid: PUSH ? VAPID.publica : '' });

  if (!AUTH) return fail(res, 'sin-auth', 'Este servidor no tiene el login configurado.', 404);
  if (req.method !== 'GET' && !sameOrigin(req)) return fail(res, 'origen', 'Petición no permitida.', 403);

  if (req.method === 'POST' && p === '/api/auth/entrar') {
    if (limited(req, 'auth')) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    // Se entra con el correo o con el nombre de usuario (lo que lleve @ es un correo).
    const id = String(b?.identificador ?? b?.email ?? '').trim().toLowerCase(), password = b?.password;
    if (!id) return fail(res, 'correo', 'Escribe tu correo o tu nombre de usuario.');
    if (typeof password !== 'string' || !password || password.length > 128) return fail(res, 'debil', 'Escribe la contraseña.');
    let email = id;
    if (!id.includes('@')) {
      if (!validUser(id)) return fail(res, 'credenciales', 'Usuario, correo o contraseña incorrectos.');
      const u = await rpc('email_para_entrar', { p_usuario: id, p_password: sbPass(password) });
      if (!u.ok) return fail(res, 'supabase', u.status === 404 ? 'Falta preparar los nombres de usuario en Supabase (supabase.sql).' : 'No se ha podido comprobar el usuario.', 502);
      if (typeof u.data !== 'string' || !u.data) return fail(res, 'credenciales', 'Usuario, correo o contraseña incorrectos.');
      email = u.data;
    } else if (!validEmail(id)) return fail(res, 'correo', 'Ese correo no parece válido.');
    const r = await sb('/auth/v1/token?grant_type=password', { method: 'POST', body: { email, password: sbPass(password) } });
    if (!r.ok) { const [error, mensaje] = authError(r.data); return fail(res, error, mensaje, r.status >= 500 ? 502 : 400); }
    return json(res, 200, { ok: true, sesion: session(r.data) });
  }

  // Crear cuenta, por pasos: 1) se pide un código al correo, 2) se comprueba, 3) se eligen nombre de usuario y contraseña.
  if (req.method === 'POST' && p === '/api/auth/codigo') {
    if (limited(req, 'codigo', 5)) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    const email = String(b?.email || '').trim().toLowerCase();
    if (!validEmail(email)) return fail(res, 'correo', 'Escribe un correo válido.');
    const r = await sb('/auth/v1/otp?redirect_to=' + encodeURIComponent(appUrl(req)), { method: 'POST', body: { email, create_user: true } });
    if (!r.ok) {
      const code = String(r.data?.error_code || r.data?.code || ''), msg = String(r.data?.msg || r.data?.message || '');
      if (/email_address_not_authorized/.test(code) || /not authorized/i.test(msg)) return fail(res, 'correo-no-permitido', 'Ahora mismo no se pueden enviar códigos a ese correo (falta configurar el envío de correos en Supabase).', 400);
      if (/over_email_send_rate_limit|over_request_rate_limit/.test(code) || r.status === 429) return fail(res, 'limite', 'Se han enviado demasiados códigos. Espera un poco y vuelve a intentarlo.', 429);
      const [error, mensaje] = authError(r.data); return fail(res, error, mensaje, r.status >= 500 ? 502 : 400);
    }
    return json(res, 200, { ok: true, mensaje: `Te hemos enviado un código a ${email}.` });
  }

  // Comprueba el código de 6 cifras (con el correo) o el botón del correo (token_hash). El botón no lleva a Supabase
  // directamente sino a la app, y la app lo comprueba solo cuando la persona pulsa «Continuar»: así los antivirus y
  // los lectores de correo que abren los enlaces solos no gastan el enlace antes de tiempo.
  if (req.method === 'POST' && p === '/api/auth/verificar') {
    if (limited(req, 'verificar')) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    const tipo = b?.tipo === 'recovery' ? 'recovery' : 'email';
    let body;
    if (typeof b?.token_hash === 'string' && b.token_hash) {
      if (!/^[A-Za-z0-9_-]{20,200}$/.test(b.token_hash)) return fail(res, 'enlace', 'El enlace no es válido. Pide un código nuevo.');
      body = { type: tipo, token_hash: b.token_hash };
    } else {
      const email = String(b?.email || '').trim().toLowerCase(), codigo = String(b?.codigo || '').replace(/\s+/g, '');
      if (!validEmail(email)) return fail(res, 'correo', 'Escribe un correo válido.');
      if (!/^\d{6,10}$/.test(codigo)) return fail(res, 'codigo', 'Escribe el código que te ha llegado al correo.');
      body = { type: 'email', email, token: codigo };
    }
    const r = await sb('/auth/v1/verify', { method: 'POST', body });
    if (!r.ok || !r.data?.access_token) {
      if (r.status === 429) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un poco.', 429);
      return body.token_hash
        ? fail(res, 'enlace', 'Este enlace ya se ha usado o ha caducado. Pide uno nuevo desde la app.', 400)
        : fail(res, 'codigo', 'El código no es correcto o ha caducado. Revísalo o pide otro.', 400);
    }
    return json(res, 200, { ok: true, ...(await withUsuario(session(r.data), r.data.user?.id)) });
  }

  // Enlaces antiguos de Supabase (plantilla por defecto): la app recibe la sesión en la dirección y la valida aquí.
  if (req.method === 'POST' && p === '/api/auth/sesion') {
    if (limited(req, 'verificar')) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    const access = typeof b?.access === 'string' ? b.access : '', refresh = typeof b?.refresh === 'string' ? b.refresh : '';
    if (!access || access.length > 4096 || !refresh || refresh.length > 4096) return fail(res, 'enlace', 'El enlace no es válido. Pide un código nuevo.');
    const u = await sb('/auth/v1/user', { token: access });
    if (!u.ok || !u.data?.id) return fail(res, 'enlace', 'Este enlace ya se ha usado o ha caducado. Pide uno nuevo desde la app.', 401);
    const ses = { access, refresh, expiresAt: Date.now() + Math.min(Number(b.expiresIn) || 3600, 3600) * 1000, email: u.data.email || '', usuario: u.data.user_metadata?.usuario || '' };
    return json(res, 200, { ok: true, ...(await withUsuario(ses, u.data.id)) });
  }

  if (req.method === 'POST' && p === '/api/auth/completar') {
    if (limited(req, 'completar')) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const h = req.headers.authorization || '';
    const token = h.startsWith('Bearer ') ? h.slice(7) : '';
    if (!token || token.length > 4096) return fail(res, 'sesion', 'Ha caducado. Vuelve a pedir el código.', 401);
    const b = await readJson(req);
    const usuario = String(b?.usuario || '').trim().toLowerCase(), password = b?.password;
    if (!validUser(usuario)) return fail(res, 'usuario', 'El nombre de usuario tiene que tener de 3 a 20 caracteres: letras sin tildes, números, punto o guion bajo.');
    if (!validPass(password)) return fail(res, 'debil', 'La contraseña tiene que tener al menos 5 caracteres.');
    const libre = await rpc('usuario_disponible', { p_usuario: usuario });
    if (libre.ok && libre.data === false) return fail(res, 'usuario-ocupado', 'Ese nombre de usuario ya está cogido. Prueba con otro.');
    // Primero la contraseña (si falla, se puede repetir sin más) y luego el nombre.
    const pw = await sb('/auth/v1/user', { method: 'PUT', token, body: { password: sbPass(password), data: { usuario } } });
    if (pw.status === 401 || pw.status === 403) return fail(res, 'sesion', 'Ha caducado. Vuelve a pedir el código.', 401);
    // «same_password»: la cuenta ya tenía esa contraseña (por ejemplo, al repetir el paso 3). No es un error.
    if (!pw.ok && !/same_password/.test(String(pw.data?.error_code || pw.data?.code || ''))) { const [error, mensaje] = authError(pw.data); return fail(res, error, mensaje, pw.status >= 500 ? 502 : 400); }
    const nu = await sb('/rest/v1/rpc/elegir_usuario', { method: 'POST', token, body: { p_usuario: usuario } });
    if (!nu.ok) {
      const msg = String(nu.data?.message || '');
      if (/usuario_ocupado/.test(msg)) return fail(res, 'usuario-ocupado', 'Ese nombre de usuario ya está cogido. Prueba con otro.');
      return fail(res, 'supabase', 'No se ha podido guardar el nombre de usuario. Inténtalo otra vez.', 502);
    }
    return json(res, 200, { ok: true, usuario: typeof nu.data === 'string' ? nu.data : usuario });
  }

  if (req.method === 'POST' && p === '/api/auth/refrescar') {
    if (limited(req, 'refresh', 30)) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    if (typeof b?.refresh !== 'string' || !b.refresh || b.refresh.length > 4096) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    const r = await sb('/auth/v1/token?grant_type=refresh_token', { method: 'POST', body: { refresh_token: b.refresh } });
    if (!r.ok || !r.data?.access_token) { const [error, mensaje] = authError(r.data); return fail(res, error === 'auth' ? 'sesion' : error, error === 'auth' ? 'Tu sesión ha caducado. Vuelve a entrar.' : mensaje, 401); }
    return json(res, 200, { ok: true, sesion: session(r.data) });
  }

  if (req.method === 'POST' && p === '/api/auth/recuperar') {
    if (limited(req, 'recover', 5)) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const b = await readJson(req);
    const email = String(b?.email || '').trim().toLowerCase();
    if (!validEmail(email)) return fail(res, 'correo', 'Para recuperar la contraseña escribe tu correo (no el nombre de usuario) y vuelve a pulsar.');
    const rr = await sb('/auth/v1/recover?redirect_to=' + encodeURIComponent(appUrl(req)), { method: 'POST', body: { email } });
    if (rr.status === 429) return fail(res, 'limite', 'Ya te hemos enviado un correo hace poco. Espera un minuto antes de pedir otro.', 429);
    // Misma respuesta exista o no la cuenta, para no revelar qué correos están registrados.
    return json(res, 200, { ok: true, mensaje: 'Si hay una cuenta con ese correo, te llegará un mensaje para cambiar la contraseña.' });
  }

  // Nueva contraseña tras abrir el enlace de «¿Olvidaste la contraseña?» (con la sesión que da ese enlace).
  if (req.method === 'POST' && p === '/api/auth/nueva-clave') {
    if (limited(req, 'completar')) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
    const h = req.headers.authorization || '';
    const token = h.startsWith('Bearer ') ? h.slice(7) : '';
    if (!token || token.length > 4096) return fail(res, 'sesion', 'El enlace ha caducado. Vuelve a pedirlo desde «¿Olvidaste la contraseña?».', 401);
    const b = await readJson(req);
    if (!validPass(b?.password)) return fail(res, 'debil', 'La contraseña tiene que tener al menos 5 caracteres.');
    const pw = await sb('/auth/v1/user', { method: 'PUT', token, body: { password: sbPass(b.password) } });
    if (pw.status === 401 || pw.status === 403) return fail(res, 'sesion', 'El enlace ha caducado. Vuelve a pedirlo desde «¿Olvidaste la contraseña?».', 401);
    if (!pw.ok) {
      if (/same_password/.test(String(pw.data?.error_code || pw.data?.code || ''))) return fail(res, 'misma', 'Esa ya es tu contraseña. Elige una distinta o entra con ella.');
      const [error, mensaje] = authError(pw.data); return fail(res, error, mensaje, pw.status >= 500 ? 502 : 400);
    }
    return json(res, 200, { ok: true });
  }

  if (req.method === 'POST' && p === '/api/auth/salir') {
    const h = req.headers.authorization || '';
    if (h.startsWith('Bearer ')) await sb('/auth/v1/logout?scope=local', { method: 'POST', token: h.slice(7) }).catch(() => {});
    return json(res, 200, { ok: true });
  }

  /* ----- sensor vinculado a la cuenta ----- */
  if (p.startsWith('/api/sensor')) {
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    if (!SENSOR_KEY) return fail(res, 'sin-clave', 'El servidor no ha cargado la clave para vincular sensores (SENSOR_KEY). Si ya está puesta en .env o en Render, hay que reiniciar el servidor.', 503);
    const where = `/rest/v1/sensores?id=eq.${encodeURIComponent(user.id)}`;
    const readRow = async () => {
      const r = await sb(where + '&select=proveedor,metodo,cuenta,sesion,estado,vinculado,actualizado', { token: user.token });
      if (!r.ok) throw { status: 502, error: 'supabase', mensaje: r.status === 404 ? 'Falta crear la tabla «sensores» en Supabase (supabase.sql).' : 'No se ha podido leer el sensor de tu cuenta.' };
      return Array.isArray(r.data) ? r.data[0] || null : null;
    };
    const status = row => row ? { vinculado: true, proveedor: row.proveedor, metodo: row.metodo || (row.proveedor === 'dexcom' ? 'share' : 'librelinkup'), cuenta: row.cuenta, estado: row.estado, desde: row.vinculado } : { vinculado: false };

    if (p === '/api/sensor' && req.method === 'GET') return json(res, 200, { ok: true, ...status(await readRow()) });

    if (p === '/api/sensor' && req.method === 'DELETE') {
      if (!sameOrigin(req)) return fail(res, 'origen', 'Petición no permitida.', 403);
      const r = await sb(where, { method: 'DELETE', token: user.token, headers: { prefer: 'return=minimal' } });
      if (!r.ok) return fail(res, 'supabase', 'No se ha podido desvincular. Inténtalo otra vez.', 502);
      return json(res, 200, { ok: true, vinculado: false });
    }

    // Vincular: la contraseña de seguidor se usa aquí una sola vez para pedir el permiso de lectura y se descarta.
    if (p === '/api/sensor/vincular' && req.method === 'POST') {
      if (limited(req, 'vincular', 5)) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
      const b = await readJson(req);
      const sensor = b?.sensor === 'dexcom' ? 'dexcom' : b?.sensor === 'libre' ? 'libre' : null;
      const usuario = String(b?.usuario || '').trim(), clave = String(b?.clave || '');
      if (!sensor) return fail(res, 'sensor', 'Elige FreeStyle Libre o Dexcom.');
      // FreeStyle Libre se puede vincular con la cuenta de la app Libre/LibreLink (quien lleva el sensor) o con una de seguidor
      const metodo = sensor === 'dexcom' ? 'share' : b?.via === 'librelink' ? 'librelink' : 'librelinkup';
      if (!usuario || !clave || usuario.length > 200 || clave.length > 200) return fail(res, 'credenciales', 'Escribe el usuario y la contraseña de la cuenta del sensor.');
      let out;
      try {
        out = sensor === 'libre' ? await worker.libre(usuario, clave, null) : await worker.dexcom(usuario, clave, b?.region === 'us' ? 'us' : 'ous', null);
      } catch (e) {
        // Con la cuenta de la app Libre, Abbott puede no dar la glucosa por esta vía: se explica qué hacer en lugar de un error genérico.
        if (metodo === 'librelink' && (e?.error === 'credenciales' || e?.error === 'sin-conexion'))
          return fail(res, 'librelink-' + e.error, e.error === 'credenciales'
            ? 'Abbott no ha aceptado esa cuenta para compartir la glucosa. Revisa el correo y la contraseña de la app FreeStyle Libre, o vincula con «LibreLinkUp».'
            : 'Has entrado con tu cuenta de FreeStyle Libre, pero Abbott solo entrega la glucosa a cuentas de seguidor. En la app Libre ve a Conexiones → LibreLinkUp, invita a un correo tuyo, acéptalo en LibreLinkUp y vincula con «LibreLinkUp».');
        if (metodo === 'librelink' && e?.error === 'terminos') return fail(res, 'terminos', 'Abre la app FreeStyle Libre, acepta las condiciones pendientes y vuelve a intentarlo.');
        return fail(res, e?.error || 'proveedor', e?.mensaje || 'No se ha podido contactar con el servicio del sensor.');
      }
      const row = { id: user.id, proveedor: sensor, metodo, cuenta: maskAccount(usuario), sesion: seal(out.sesion, user.id), estado: 'ok', vinculado: new Date().toISOString(), actualizado: new Date().toISOString() };
      const w = await sb('/rest/v1/sensores?on_conflict=id', { method: 'POST', token: user.token, body: row, headers: { prefer: 'resolution=merge-duplicates,return=minimal' } });
      if (!w.ok) return fail(res, 'supabase', w.status === 404 ? 'Falta crear la tabla «sensores» en Supabase (supabase.sql).' : 'No se ha podido guardar la vinculación. Inténtalo otra vez.', 502);
      return json(res, 200, { ok: true, ...status(row), lecturas: out.lecturas, ritmo: out.ritmo });
    }

    // Leer la glucosa con el permiso guardado (sin contraseña). Si el proveedor lo ha cerrado, queda «caducada».
    if (p === '/api/sensor/lecturas' && req.method === 'POST') {
      if (limited(req, 'lecturas:' + user.id, 12)) return fail(res, 'limite', 'Demasiadas consultas seguidas. Espera un minuto.', 429);
      const row = await readRow();
      if (!row) return fail(res, 'sin-vincular', 'Todavía no has vinculado el sensor. Toca arriba, en la fuente.');
      if (row.estado === 'caducada') return fail(res, 'caducada', 'La vinculación con el sensor ha caducado. Toca arriba, en la fuente, para volver a vincularlo.');
      const ses = unseal(row.sesion, user.id);
      const marcar = estado => sb(where, { method: 'PATCH', token: user.token, body: { estado, actualizado: new Date().toISOString() }, headers: { prefer: 'return=minimal' } });
      if (!ses) { await marcar('caducada'); return fail(res, 'caducada', 'La vinculación con el sensor ya no es válida. Vuelve a vincularlo.'); }
      const antes = JSON.stringify(ses), tokenAntes = ses.token;   // el lector cambia «ses» sobre la marcha: se compara con la copia
      let out;
      try {
        out = row.proveedor === 'libre' ? await worker.libre('', '', ses) : await worker.dexcom('', '', ses.region, ses);
      } catch (e) {
        if (e?.error === 'caducada') { await marcar('caducada'); return fail(res, 'caducada', e.mensaje); }
        return fail(res, e?.error || 'proveedor', e?.mensaje || 'No se ha podido contactar con el servicio del sensor.');
      }
      // El proveedor ha cambiado algo de la sesión: se guarda. Si solo es el permiso renovado (llega en cada lectura),
      // basta con guardarlo una vez al día: el anterior sigue valiendo meses.
      const soloToken = JSON.stringify({ ...out.sesion, token: tokenAntes }) === antes;
      const viejo = !row.actualizado || Date.now() - Date.parse(row.actualizado) > 24 * 3600 * 1000;
      if (JSON.stringify(out.sesion) !== antes && (!soloToken || viejo))
        await sb(where, { method: 'PATCH', token: user.token, body: { sesion: seal(out.sesion, user.id), actualizado: new Date().toISOString() }, headers: { prefer: 'return=minimal' } });
      return json(res, 200, { ok: true, sensor: row.proveedor, lecturas: out.lecturas, ritmo: out.ritmo });
    }
    return fail(res, 'ruta', 'No existe.', 404);
  }

  /* ----- tienda de mascotas ----- */
  // Aviso de Stripe (webhook): es lo que confirma de verdad un pago. Se comprueba la firma antes de hacer nada.
  if (p === '/api/tienda/webhook' && req.method === 'POST') {
    if (!PAGOS) return fail(res, 'pagos-no-configurados', 'Pagos no configurados.', 503);
    const raw = (await readBody(req, 512 * 1024)).toString('utf8');
    const ev = stripe.verificarAviso(raw, req.headers['stripe-signature'], STRIPE_WHSEC);
    if (!ev) return fail(res, 'firma', 'Firma no válida.', 400);
    try {
      const o = ev.data?.object || {};
      if ((ev.type === 'checkout.session.completed' || ev.type === 'checkout.session.async_payment_succeeded') && o.payment_status === 'paid')
        await concederPago(o);
      else if (ev.type === 'checkout.session.expired' || ev.type === 'checkout.session.async_payment_failed')
        await marcarCompra(o.metadata?.compra, ev.type === 'checkout.session.expired' ? 'cancelada' : 'fallida');
      else if (ev.type === 'charge.refunded' && o.refunded && o.payment_intent) {
        const ses = await stripe.sesionDePago(STRIPE_KEY, o.payment_intent);
        if (ses) await sbAdmin('/rest/v1/rpc/revocar_compra', { method: 'POST', body: { p_referencia: ses.id } });
      }
      return json(res, 200, { ok: true });
    } catch (e) {
      console.error('Webhook de Stripe:', e?.mensaje || e);
      return fail(res, 'error', 'No se ha podido procesar el aviso.', 500);        // Stripe lo reintentará
    }
  }

  if (p.startsWith('/api/tienda/') || p === '/api/mascotas/apodo') {
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    const respCuenta = async extra => json(res, 200, { ok: true, ...extra, cuenta: await cuentaDe(user) });

    // Apodo propio para una mascota desbloqueada (vacío = volver al nombre original). Solo cambia para este usuario.
    if (p === '/api/mascotas/apodo' && req.method === 'PUT') {
      const b = await readJson(req);
      const mascota = cleanMascota(b?.mascota), apodo = String(b?.apodo ?? '').replace(/\s+/g, ' ').trim();
      if (!mascota) return fail(res, 'mascota', 'Esa mascota no existe.');
      if (apodo.length > 20) return fail(res, 'apodo', 'El apodo puede tener como mucho 20 caracteres.');
      if (/[<>{}\\]/.test(apodo)) return fail(res, 'apodo', 'El apodo no puede llevar < > { } ni \\.');
      const where = `/rest/v1/apodos?usuario=eq.${encodeURIComponent(user.id)}&mascota=eq.${encodeURIComponent(mascota)}`;
      const w = apodo
        ? await sb('/rest/v1/apodos?on_conflict=usuario,mascota', { method: 'POST', token: user.token, body: { usuario: user.id, mascota, apodo, actualizado: new Date().toISOString() }, headers: { prefer: 'resolution=merge-duplicates,return=minimal' } })
        : await sb(where, { method: 'DELETE', token: user.token, headers: { prefer: 'return=minimal' } });
      if (!w.ok) return fail(res, w.status === 403 || w.status === 401 ? 'mascota-bloqueada' : 'supabase', w.status === 403 || w.status === 401 ? 'Solo puedes ponerle apodo a las mascotas que tienes.' : 'No se ha podido guardar el apodo.', w.status === 403 ? 403 : 502);
      return respCuenta({});
    }

    // Historial de compras del usuario.
    if (p === '/api/tienda/compras' && req.method === 'GET') {
      const r = await sb(`/rest/v1/compras?usuario=eq.${encodeURIComponent(user.id)}&select=*&order=creado.desc`, { token: user.token });
      if (!r.ok) return fail(res, 'supabase', 'No se ha podido leer tu historial de compras.', 502);
      return json(res, 200, { ok: true, compras: (r.data || []).map(x => ({ mascota: x.mascota, accesorio: x.accesorio || null, estado: x.estado, importe_centimos: x.importe_centimos, moneda: x.moneda, creado: x.creado, confirmado: x.confirmado })) });
    }

    if (!PAGOS) return fail(res, 'pagos-no-configurados', 'Los pagos todavía no están activados en Canelita. No se te ha cobrado nada.', 503);

    // Empezar una compra: el servidor decide el precio y comprueba que no la tenga ya.
    if (p === '/api/tienda/comprar' && req.method === 'POST') {
      if (limited(req, 'comprar:' + user.id, 6)) return fail(res, 'limite', 'Demasiados intentos seguidos. Espera un minuto.', 429);
      const b = await readJson(req);
      const cuenta = await cuentaDe(user);
      const acc = cleanAccesorio(b?.accesorio);
      if (b?.accesorio !== undefined) {                              // un accesorio del probador
        if (!acc) return fail(res, 'accesorio', 'Ese accesorio no existe.');
        if (tieneAccesorio(cuenta, acc)) return fail(res, 'ya-lo-tienes', `Ya tienes «${ACCESORIOS[acc]}». No hace falta volver a comprarlo.`, 409);
        const c = await sbAdmin('/rest/v1/compras', { method: 'POST', body: { usuario: user.id, accesorio: acc, proveedor: 'stripe', importe_centimos: precioAccesorio(acc).centimos, moneda: precioAccesorio(acc).moneda }, headers: { prefer: 'return=representation' } });
        const compra = Array.isArray(c.data) ? c.data[0] : null;
        if (!c.ok || !compra) return fail(res, 'supabase', c.status === 400 || c.status === 404 ? 'La tienda de accesorios todavía no está preparada en la base de datos (supabase.sql).' : 'No se ha podido preparar la compra. Inténtalo otra vez.', 502);
        let ses;
        try {
          ses = await stripe.crearPago(STRIPE_KEY, { compraId: compra.id, usuarioId: user.id, email: user.email, accesorio: acc, titulo: `Accesorio: ${ACCESORIOS[acc]}`,
            importe: precioAccesorio(acc).centimos, moneda: precioAccesorio(acc).moneda, volver: appUrl(req) });
        } catch (e) {
          await marcarCompra(compra.id, 'fallida');
          console.error('Stripe:', e?.detalle || e?.mensaje || e);
          return fail(res, 'pagos', e?.mensaje || 'No se ha podido abrir el pago.', 502);
        }
        await sbAdmin(`/rest/v1/compras?id=eq.${compra.id}`, { method: 'PATCH', body: { referencia: ses.id }, headers: { prefer: 'return=minimal' } });
        return json(res, 200, { ok: true, url: ses.url });
      }
      const id = cleanMascota(b?.mascota);
      const m = cuenta.mascotas.find(x => x.id === id);
      if (!m) return fail(res, 'mascota', 'Esa mascota no existe.');
      if (m.desbloqueada) return fail(res, 'ya-la-tienes', `Ya tienes a ${m.miApodo || m.apodo}. No hace falta volver a comprarla.`, 409);
      if (!m.precio) return fail(res, 'sin-precio', 'Esta mascota no está a la venta.', 409);
      const c = await sbAdmin('/rest/v1/compras', { method: 'POST', body: { usuario: user.id, mascota: id, proveedor: 'stripe', importe_centimos: m.precio.centimos, moneda: m.precio.moneda }, headers: { prefer: 'return=representation' } });
      const compra = Array.isArray(c.data) ? c.data[0] : null;
      if (!c.ok || !compra) return fail(res, 'supabase', 'No se ha podido preparar la compra. Inténtalo otra vez.', 502);
      let ses;
      try {
        ses = await stripe.crearPago(STRIPE_KEY, { compraId: compra.id, usuarioId: user.id, email: user.email, mascota: id, nombre: `${m.apodo} (${m.nombre})`,
          importe: m.precio.centimos, moneda: m.precio.moneda, volver: appUrl(req) });
      } catch (e) {
        await marcarCompra(compra.id, 'fallida');
        console.error('Stripe:', e?.detalle || e?.mensaje || e);
        return fail(res, 'pagos', e?.mensaje || 'No se ha podido abrir el pago.', 502);
      }
      await sbAdmin(`/rest/v1/compras?id=eq.${compra.id}`, { method: 'PATCH', body: { referencia: ses.id }, headers: { prefer: 'return=minimal' } });
      return json(res, 200, { ok: true, url: ses.url });
    }

    // Al volver de la página de pago: se pregunta a Stripe (no se fía de la dirección) y, si está pagada, se concede.
    if (p === '/api/tienda/confirmar' && req.method === 'POST') {
      const b = await readJson(req);
      const id = String(b?.sesion || '');
      if (!/^cs_[A-Za-z0-9_]{10,200}$/.test(id)) return fail(res, 'sesion-pago', 'Esa compra no es válida.');
      const ses = await stripe.leerPago(STRIPE_KEY, id).catch(() => null);
      if (!ses || ses.metadata?.usuario !== user.id) return fail(res, 'sesion-pago', 'No encontramos esa compra en tu cuenta.', 404);
      if (ses.payment_status !== 'paid') return json(res, 200, { ok: true, estado: 'pendiente', mascota: ses.metadata?.mascota, accesorio: ses.metadata?.accesorio, cuenta: await cuentaDe(user) });
      const resultado = await concederPago(ses);
      return respCuenta({ estado: resultado, mascota: ses.metadata?.mascota, accesorio: ses.metadata?.accesorio });
    }

    // Restaurar compras: vuelve a mirar en Stripe las compras de esta cuenta que se quedaron sin confirmar.
    if (p === '/api/tienda/restaurar' && req.method === 'POST') {
      if (limited(req, 'restaurar:' + user.id, 3)) return fail(res, 'limite', 'Espera un minuto antes de volver a intentarlo.', 429);
      const r = await sb(`/rest/v1/compras?usuario=eq.${encodeURIComponent(user.id)}&estado=eq.pendiente&referencia=not.is.null&select=referencia`, { token: user.token });
      let restauradas = 0;
      for (const { referencia } of (r.ok && r.data) || []) {
        const ses = await stripe.leerPago(STRIPE_KEY, referencia).catch(() => null);
        if (ses && ses.metadata?.usuario === user.id && ses.payment_status === 'paid' && (await concederPago(ses)) === 'concedida') restauradas++;
      }
      return respCuenta({ restauradas });
    }
    return fail(res, 'ruta', 'No existe.', 404);
  }

  // Rol, plan, permisos y mascotas desbloqueadas de quien ha entrado.
  if (p === '/api/cuenta' && req.method === 'GET') {
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    try { return json(res, 200, { ok: true, ...(await cuentaDe(user)) }); }
    catch (e) { return fail(res, e.error || 'supabase', e.mensaje || 'No se ha podido leer tu cuenta.', e.status || 502); }
  }

  /* ----- avisos con la app cerrada (notificaciones push) ----- */
  if (p.startsWith('/api/avisos/') && req.method === 'POST') {
    if (!PUSH) return fail(res, 'avisos-no-configurados', 'Este servidor todavía no puede avisar con la app cerrada.', 503);
    const b = await readJson(req), ep = typeof b?.endpoint === 'string' ? b.endpoint : '';
    // Estas dos llegan también desde la notificación o al cerrar sesión, sin sesión: el endpoint solo lo conoce ese dispositivo.
    if (p === '/api/avisos/accion') {
      if (limited(req, 'av-accion', 30)) return fail(res, 'limite', 'Demasiadas peticiones.', 429);
      avisosAccion(ep, b?.accion === '30' ? '30' : 'visto'); return json(res, 200, { ok: true });
    }
    if (p === '/api/avisos/baja') {
      if (limited(req, 'av-baja', 20) || !avisos.endpointOk(ep)) return fail(res, 'datos', 'Suscripción no válida.');
      await sbAdmin(`/rest/v1/avisos_push?endpoint=eq.${encodeURIComponent(ep)}`, { method: 'DELETE', headers: { prefer: 'return=minimal' } });
      avSubs = avSubs.filter(x => x.endpoint !== ep); avState.delete(ep); return json(res, 200, { ok: true });
    }
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    if (p === '/api/avisos/suscribir') {
      if (limited(req, 'av-sub:' + user.id, 30)) return fail(res, 'limite', 'Demasiadas peticiones seguidas.', 429);
      const sub = avisos.limpiaSub(b?.sub);
      if (!sub) return fail(res, 'datos', 'Suscripción no válida.');
      const row = { ...sub, usuario: user.id, ajustes: cleanAvisos(b?.ajustes), actualizado: new Date().toISOString() };
      const r = await sbAdmin('/rest/v1/avisos_push?on_conflict=endpoint', { method: 'POST', body: row, headers: { prefer: 'resolution=merge-duplicates,return=minimal' } });
      if (!r.ok) return fail(res, 'supabase', r.status === 404 ? 'Falta crear la tabla «avisos_push» en Supabase (supabase.sql).' : 'No se ha podido guardar la suscripción.', 502);
      avSubsAt = 0; return json(res, 200, { ok: true });
    }
    if (p === '/api/avisos/probar') {
      if (limited(req, 'av-probar:' + user.id, 6)) return fail(res, 'limite', 'Demasiadas pruebas seguidas. Espera un minuto.', 429);
      const r = await sbAdmin(`/rest/v1/avisos_push?endpoint=eq.${encodeURIComponent(ep)}&usuario=eq.${encodeURIComponent(user.id)}&select=endpoint,p256dh,auth`);
      const sub = r.ok && Array.isArray(r.data) ? r.data[0] : null;
      if (!sub) return fail(res, 'sin-suscripcion', 'Este dispositivo no tiene activadas las notificaciones.');
      const espera = Math.min(30, Math.max(0, Number(b?.espera) || 0));
      const pf = await sbAdmin(`/rest/v1/perfiles?id=eq.${encodeURIComponent(user.id)}&select=mascota`);
      const m = cleanMascota(pf.ok && Array.isArray(pf.data) && pf.data[0] ? pf.data[0].mascota : null) || 'leon';
      setTimeout(() => { avisos.enviar(sub, { tipo: 'prueba', m, ts: Date.now(), t: 'Canelita · aviso de prueba', b: 'Así te avisaré aunque la app esté cerrada.' }, VAPID).then(x => { if (!x.ok) console.error('Aviso de prueba: el servicio de notificaciones respondió', x.status); }); }, espera * 1000);
      return json(res, 200, { ok: true, espera });
    }
    return fail(res, 'ruta', 'No existe.', 404);
  }

  if (p === '/api/perfil' && (req.method === 'GET' || req.method === 'PUT')) {
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    if (req.method === 'GET') {
      let r = await sb(`/rest/v1/perfiles?id=eq.${encodeURIComponent(user.id)}&select=rangos,fuente,mascota,cuidados,actualizado`, { token: user.token });
      if (!r.ok && r.status === 400) r = await sb(`/rest/v1/perfiles?id=eq.${encodeURIComponent(user.id)}&select=rangos,fuente,mascota,actualizado`, { token: user.token });   // base sin la columna «cuidados» todavía
      if (!r.ok) return fail(res, 'supabase', r.status === 404 ? 'Falta crear la tabla «perfiles» en Supabase (supabase.sql).' : 'No se ha podido leer tu perfil.', 502);
      const row = Array.isArray(r.data) ? r.data[0] : null;
      const u = await sb(`/rest/v1/usuarios?id=eq.${encodeURIComponent(user.id)}&select=usuario`, { token: user.token });
      const usuario = u.ok && Array.isArray(u.data) && u.data[0] ? u.data[0].usuario : '';
      // Si la mascota guardada ya no está desbloqueada (p. ej. la cuenta dejó de ser admin), vuelve a la de por defecto.
      let mascota = row ? cleanMascota(row.mascota) : null;
      if (mascota) {
        const cuenta = await cuentaDe(user).catch(() => null);
        const m = cuenta && cuenta.mascotas.find(x => x.id === mascota);
        if (cuenta && !(m && m.desbloqueada)) {
          mascota = MASCOTA_POR_DEFECTO;
          await sb(`/rest/v1/perfiles?id=eq.${encodeURIComponent(user.id)}`, { method: 'PATCH', token: user.token, body: { mascota }, headers: { prefer: 'return=minimal' } });
        }
      }
      if (row && !mascota) mascota = MASCOTA_POR_DEFECTO;           // cuenta sin mascota elegida: la gratuita de siempre
      return json(res, 200, { ok: true, email: user.email, usuario, perfil: row ? { rangos: cleanRanges(row.rangos), fuente: cleanSource(row.fuente), mascota, cuidados: cleanCare(row.cuidados), actualizado: row.actualizado } : null });
    }
    const b = await readJson(req);
    const rangos = cleanRanges(b?.rangos), fuente = cleanSource(b?.fuente), mascota = cleanMascota(b?.mascota), cuidados = cleanCare(b?.cuidados);
    if (b?.mascota !== undefined && !mascota) return fail(res, 'mascota', 'Esa mascota no existe.');
    if (mascota) {                                                // ¿la tiene desbloqueada? (la base de datos lo vuelve a comprobar)
      let cuenta;
      try { cuenta = await cuentaDe(user); } catch (e) { return fail(res, e.error || 'supabase', e.mensaje, e.status || 502); }
      const m = cuenta.mascotas.find(x => x.id === mascota);
      if (!m) return fail(res, 'mascota', 'Esa mascota no existe.');
      if (!m.desbloqueada) return fail(res, 'mascota-bloqueada', `La mascota «${m.nombre}» todavía no está desbloqueada en tu cuenta.`, 403);
    }
    // Lo que lleva puesto cada mascota: solo se guardan los accesorios que la cuenta tiene (comprados, o todos si es admin o legacy).
    if (cuidados && Object.values(cuidados).some(v => v && v.ropa && Object.values(v.ropa).some(Boolean))) {
      const cta = await cuentaDe(user).catch(() => null);
      for (const v of Object.values(cuidados)) if (v && v.ropa) for (const k of Object.keys(v.ropa)) if (v.ropa[k] && !tieneAccesorio(cta, cleanAccesorio(k + '_' + v.ropa[k]) || '')) v.ropa[k] = null;
    }
    if (!rangos && !fuente && !mascota && !cuidados) return fail(res, 'datos', 'No hay nada válido que guardar.');
    const row = { id: user.id, actualizado: new Date().toISOString() };
    if (rangos) row.rangos = rangos;
    if (fuente) row.fuente = fuente;
    if (cuidados) row.cuidados = cuidados;
    if (mascota) row.mascota = mascota;                           // solo se cambian las columnas que llegan
    const r = await sb('/rest/v1/perfiles?on_conflict=id', { method: 'POST', token: user.token, body: row, headers: { prefer: 'resolution=merge-duplicates,return=minimal' } });
    if (!r.ok && /mascota_bloqueada/.test(String(r.data?.message || ''))) return fail(res, 'mascota-bloqueada', 'Esa mascota todavía no está desbloqueada en tu cuenta.', 403);
    if (!r.ok) return fail(res, 'supabase', r.status === 404 ? 'Falta crear la tabla «perfiles» en Supabase (supabase.sql).' : 'No se ha podido guardar tu perfil.', 502);
    return json(res, 200, { ok: true });
  }

  return fail(res, 'ruta', 'No existe.', 404);
}

/* ---------- archivos de la web ---------- */
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.glb': 'model/gltf-binary',
  '.webp': 'image/webp', '.ico': 'image/x-icon', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8',
};
// Solo se sirve la carpeta cliente, y en ella nunca archivos ocultos ni nada que no sea de la web.
const GZIP = new Set(['.html', '.js', '.mjs', '.json', '.webmanifest', '.glb', '.svg', '.txt']);
const gzCache = new Map();
async function staticFile(req, res, url) {
  let rel;
  try { rel = normalize(decodeURIComponent(url.pathname)).replace(/^[/\\]+/, ''); } catch { return send(res, 400, 'Dirección no válida'); }
  if (!rel) rel = 'index.html';
  const parts = rel.split(/[/\\]/);
  if (rel.startsWith('..') || parts.some(x => x.startsWith('.')) || parts[0] === 'node_modules' || !TYPES[extname(rel)]) return send(res, 404, 'No encontrado');
  const file = join(root, rel);
  if (!file.startsWith(root.endsWith(sep) ? root : root + sep)) return send(res, 404, 'No encontrado');
  try {
    const st = await stat(file);
    if (!st.isFile()) return send(res, 404, 'No encontrado');
    const cache = rel === 'index.html' || rel === 'sw.js' || rel === 'manifest.webmanifest' ? 'no-cache' : 'public, max-age=86400';
    const headers = { 'content-type': TYPES[extname(rel)], 'cache-control': cache, vary: 'Accept-Encoding' };
    // Los modelos 3D y el código se envían comprimidos (un 35-40 % menos en las mascotas); se comprimen una vez y se guardan.
    if (GZIP.has(extname(rel)) && /\bgzip\b/.test(req.headers['accept-encoding'] || '')) {
      const key = file + '|' + st.mtimeMs;
      let gz = gzCache.get(key);
      if (!gz) { gz = gzipSync(await readFile(file), { level: 9 }); gzCache.set(key, gz); }
      return send(res, 200, req.method === 'HEAD' ? '' : gz, { ...headers, 'content-encoding': 'gzip', 'content-length': gz.length });
    }
    const data = await readFile(file);
    send(res, 200, req.method === 'HEAD' ? '' : data, headers);
  } catch { send(res, 404, 'No encontrado'); }
}

/* ---------- arranque ---------- */
http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    if (url.pathname.startsWith('/api/')) return await api(req, res, url);
    if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Método no permitido');
    return await staticFile(req, res, url);
  } catch (e) {
    if (e?.tooBig) return fail(res, 'grande', 'Petición demasiado grande.', 413);
    if (e?.status && e?.error) return fail(res, e.error, e.mensaje, e.status);
    console.error('Error:', e?.message || e);
    if (!res.headersSent) fail(res, 'servidor', 'Ha fallado algo en el servidor.', 500);
  }
}).listen(PORT, () => {
  if (AUTH) console.log(PUSH ? 'Avisos con la app cerrada: activados (se mira la glucosa cada 2 minutos).' : 'Avisos con la app cerrada: desactivados (faltan VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY, VAPID_CONTACT, SUPABASE_SERVICE_KEY o SENSOR_KEY).');
  console.log(`Canelita en http://localhost:${PORT}`);
  if (AUTH) console.log(PAGOS ? `Tienda de mascotas: activada (Stripe en modo ${STRIPE_KEY.startsWith('sk_live_') ? 'REAL' : 'pruebas'}).` : 'Tienda de mascotas: pagos desactivados (faltan STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET o SUPABASE_SERVICE_KEY).');
  if (AUTH) console.log(SENSOR_KEY ? 'Vincular el sensor a la cuenta: activado.' : 'Vincular el sensor a la cuenta: desactivado (falta SENSOR_KEY en .env).');
  console.log(AUTH ? `Login activado con Supabase (${new URL(SB_URL).host}).` : 'Login desactivado: falta SUPABASE_URL o SUPABASE_ANON_KEY (mira .env.example).');
});

/* ---------- avisos con la app cerrada: el servidor vigila la glucosa de quien tiene notificaciones activadas ----------
   Cada 2 minutos, por cada usuario con algún dispositivo suscrito y el sensor vinculado: lee la glucosa con el permiso
   guardado, decide con sus rangos y sus ajustes si toca avisar (avisos.evaluar) y manda la notificación. El estado de cada
   episodio (visto, pospuesto, última vez) vive en memoria: si el servidor se reinicia, como mucho repite un aviso. */
const AV_CADA = 2 * 60000;
const avState = new Map(), avLeido = new Map();
let avSubs = [], avSubsAt = 0, avBusy = false;
function avisosAccion(endpoint, cual) {                // «Visto» o «30 min»: vale para todos los dispositivos de ese usuario
  const s = avSubs.find(x => x.endpoint === endpoint);
  if (!s) return;
  for (const x of avSubs) if (x.usuario === s.usuario) { const st = avState.get(x.endpoint) || {}; avisos.accion(st, cual); avState.set(x.endpoint, st); }
}
async function avisosUsuario(uid, subs) {
  const q = encodeURIComponent(uid), where = `/rest/v1/sensores?id=eq.${q}`, minimal = { prefer: 'return=minimal' };
  const [s, pf] = await Promise.all([sbAdmin(where + '&select=proveedor,sesion,estado,actualizado'), sbAdmin(`/rest/v1/perfiles?id=eq.${q}&select=rangos,mascota`)]);
  const row = s.ok && Array.isArray(s.data) ? s.data[0] : null;
  if (!row) return;                                    // sin sensor vinculado no hay nada que vigilar
  const rangos = cleanRanges(pf.ok && Array.isArray(pf.data) && pf.data[0] ? pf.data[0].rangos : null) || avisos.RANGOS;
  const mascota = cleanMascota(pf.ok && Array.isArray(pf.data) && pf.data[0] ? pf.data[0].mascota : null) || 'leon';   // su cara sale en la notificación
  const caducada = 'La vinculación con el sensor ha caducado. Abre Canelita para volver a vincularlo.';
  let lectura = null, ritmo = null, motivo = '';
  const ses = row.estado === 'caducada' ? null : unseal(row.sesion, uid);
  if (!ses) motivo = caducada;
  else {
    const antes = JSON.stringify(ses), tokenAntes = ses.token;
    try {
      const out = row.proveedor === 'libre' ? await worker.libre('', '', ses) : await worker.dexcom('', '', ses.region, ses);
      const l = out.lecturas || [];
      if (l.length) { lectura = { mgdl: l[0].mgdl, time: l[0].time }; ritmo = out.ritmo != null ? out.ritmo : null; }
      const soloToken = JSON.stringify({ ...out.sesion, token: tokenAntes }) === antes;
      const viejo = !row.actualizado || Date.now() - Date.parse(row.actualizado) > 24 * 3600 * 1000;
      if (JSON.stringify(out.sesion) !== antes && (!soloToken || viejo))
        await sbAdmin(where, { method: 'PATCH', body: { sesion: seal(out.sesion, uid), actualizado: new Date().toISOString() }, headers: minimal });
    } catch (e) {
      if (e?.error === 'caducada') { await sbAdmin(where, { method: 'PATCH', body: { estado: 'caducada', actualizado: new Date().toISOString() }, headers: minimal }); motivo = caducada; }
      // cualquier otro fallo del proveedor es pasajero: no hay lectura esta vez y, si dura 20 minutos, sale «sin datos»
    }
  }
  for (const sub of subs) {
    const st = avState.get(sub.endpoint) || {}; avState.set(sub.endpoint, st);
    const a = avisos.evaluar(st, sub.ajustes, lectura, ritmo, rangos, Date.now(), motivo);
    if (!a) continue;
    const r = await avisos.enviar(sub, { ...a, m: mascota, ts: lectura ? lectura.time : Date.now() }, VAPID);
    if (r.gone) { await sbAdmin(`/rest/v1/avisos_push?endpoint=eq.${encodeURIComponent(sub.endpoint)}`, { method: 'DELETE', headers: minimal }); avSubsAt = 0; }
    else if (!r.ok) console.error('Avisos: el servicio de notificaciones respondió', r.status);
  }
}
async function avisosRonda() {
  if (avBusy) return;
  avBusy = true;
  try {
    if (Date.now() - avSubsAt > 60000) {
      const r = await sbAdmin('/rest/v1/avisos_push?select=endpoint,usuario,p256dh,auth,ajustes');
      if (r.ok && Array.isArray(r.data)) { avSubs = r.data; avSubsAt = Date.now(); for (const k of [...avState.keys()]) if (!avSubs.some(x => x.endpoint === k)) avState.delete(k); }
    }
    const users = new Map();
    for (const x of avSubs) { if (x.ajustes && x.ajustes.on === false) continue; if (!users.has(x.usuario)) users.set(x.usuario, []); users.get(x.usuario).push(x); }
    for (const [uid, subs] of users) {
      if (Date.now() - (avLeido.get(uid) || 0) < AV_CADA - 5000) continue;
      avLeido.set(uid, Date.now());
      try { await avisosUsuario(uid, subs); } catch (e) { console.error('Avisos:', e?.mensaje || e?.message || e); }
    }
  } catch (e) { console.error('Avisos:', e?.mensaje || e?.message || e); }
  finally { avBusy = false; }
}
if (PUSH) setInterval(avisosRonda, 30000);
