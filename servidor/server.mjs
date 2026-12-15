// Servidor de Canelita (Node 18 o posterior, sin dependencias: no hace falta npm install).
//
//   node server.mjs            y abrir http://localhost:8788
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
import { readFile, stat } from 'node:fs/promises';
import { existsSync, readFileSync } from 'node:fs';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import worker from './_worker.js';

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
const AUTH = !!(SB_URL && SB_KEY);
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
async function sb(path, { method = 'GET', token, body, headers = {} } = {}) {
  let r;
  try {
    r = await fetch(SB_URL + path, {
      method,
      headers: { apikey: SB_KEY, authorization: `Bearer ${token || SB_KEY}`, 'content-type': 'application/json', accept: 'application/json', ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw { status: 502, error: 'supabase', mensaje: 'No se puede conectar con la base de datos. Inténtalo en un momento.' };
  }
  const text = await r.text(); let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  return { status: r.status, ok: r.ok, data };
}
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
    user: typeof s.user === 'string' ? s.user.trim().slice(0, 200) : '',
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

  if (p === '/api/config' && req.method === 'GET') return json(res, 200, { ok: true, auth: AUTH });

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
      const u = await rpc('email_para_entrar', { p_usuario: id, p_password: password });
      if (!u.ok) return fail(res, 'supabase', u.status === 404 ? 'Falta preparar los nombres de usuario en Supabase (supabase.sql).' : 'No se ha podido comprobar el usuario.', 502);
      if (typeof u.data !== 'string' || !u.data) return fail(res, 'credenciales', 'Usuario, correo o contraseña incorrectos.');
      email = u.data;
    } else if (!validEmail(id)) return fail(res, 'correo', 'Ese correo no parece válido.');
    const r = await sb('/auth/v1/token?grant_type=password', { method: 'POST', body: { email, password } });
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
    const pw = await sb('/auth/v1/user', { method: 'PUT', token, body: { password, data: { usuario } } });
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
    const pw = await sb('/auth/v1/user', { method: 'PUT', token, body: { password: b.password } });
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

  if (p === '/api/perfil' && (req.method === 'GET' || req.method === 'PUT')) {
    const user = await userFromToken(req);
    if (!user) return fail(res, 'sesion', 'Tu sesión ha caducado. Vuelve a entrar.', 401);
    if (req.method === 'GET') {
      const r = await sb(`/rest/v1/perfiles?id=eq.${encodeURIComponent(user.id)}&select=rangos,fuente,actualizado`, { token: user.token });
      if (!r.ok) return fail(res, 'supabase', r.status === 404 ? 'Falta crear la tabla «perfiles» en Supabase (supabase.sql).' : 'No se ha podido leer tu perfil.', 502);
      const row = Array.isArray(r.data) ? r.data[0] : null;
      const u = await sb(`/rest/v1/usuarios?id=eq.${encodeURIComponent(user.id)}&select=usuario`, { token: user.token });
      const usuario = u.ok && Array.isArray(u.data) && u.data[0] ? u.data[0].usuario : '';
      return json(res, 200, { ok: true, email: user.email, usuario, perfil: row ? { rangos: cleanRanges(row.rangos), fuente: cleanSource(row.fuente), actualizado: row.actualizado } : null });
    }
    const b = await readJson(req);
    const rangos = cleanRanges(b?.rangos), fuente = cleanSource(b?.fuente);
    if (!rangos && !fuente) return fail(res, 'datos', 'No hay nada válido que guardar.');
    const row = { id: user.id, actualizado: new Date().toISOString() };
    if (rangos) row.rangos = rangos;
    if (fuente) row.fuente = fuente;
    const r = await sb('/rest/v1/perfiles?on_conflict=id', { method: 'POST', token: user.token, body: row, headers: { prefer: 'resolution=merge-duplicates,return=minimal' } });
    if (!r.ok) return fail(res, 'supabase', r.status === 404 ? 'Falta crear la tabla «perfiles» en Supabase (supabase.sql).' : 'No se ha podido guardar tu perfil.', 502);
    return json(res, 200, { ok: true });
  }

  return fail(res, 'ruta', 'No existe.', 404);
}

/* ---------- archivos de la web ---------- */
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.glb': 'model/gltf-binary',
  '.ico': 'image/x-icon', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8',
};
// Solo se sirve la carpeta cliente, y en ella nunca archivos ocultos ni nada que no sea de la web.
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
    const data = await readFile(file);
    const cache = rel === 'index.html' || rel === 'sw.js' || rel === 'manifest.webmanifest' ? 'no-cache' : 'public, max-age=86400';
    send(res, 200, data, { 'content-type': TYPES[extname(rel)], 'cache-control': cache });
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
  console.log(`Canelita en http://localhost:${PORT}`);
  console.log(AUTH ? `Login activado con Supabase (${new URL(SB_URL).host}).` : 'Login desactivado: falta SUPABASE_URL o SUPABASE_ANON_KEY (mira .env.example).');
});
