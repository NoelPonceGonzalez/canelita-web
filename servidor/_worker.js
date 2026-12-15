// Puente de glucosa de Canelita (Cloudflare Pages, modo avanzado).
// Recibe las credenciales de seguidor del usuario, pregunta a LibreLinkUp o a Dexcom Share y devuelve las
// últimas lecturas. No guarda nada: ni credenciales ni glucosas. Tampoco escribe nada de eso en los registros.
// Aviso: usa accesos no oficiales de Abbott y Dexcom, que pueden cambiar sin previo aviso.

const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const fail = (error, mensaje, status = 200) => json({ ok: false, error, mensaje }, status);

/* ---------- FreeStyle Libre (LibreLinkUp) ---------- */
// Sin 'user-agent' Abbott corta la conexión antes de mirar nada más (los Workers no mandan ninguno por su cuenta).
const LLU_HEADERS = { 'content-type': 'application/json', accept: 'application/json', product: 'llu.android', version: '4.16.0', 'cache-control': 'no-cache',
  'accept-encoding': 'gzip', 'user-agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36' };
const LLU_TREND = { 1: -2.5, 2: -1.5, 3: 0, 4: 1.5, 5: 2.5 };          // flecha de Abbott -> mg/dL por minuto aproximados
const lluTime = s => { const t = Date.parse(s + ' UTC'); return Number.isFinite(t) ? t : null; };
async function sha256hex(text) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
}
async function lluLogin(usuario, clave) {
  let host = 'api-eu.libreview.io';
  for (let i = 0; i < 2; i++) {
    const r = await fetch(`https://${host}/llu/auth/login`, { method: 'POST', headers: LLU_HEADERS, body: JSON.stringify({ email: usuario, password: clave }) });
    if (r.status === 429) throw { error: 'bloqueado', mensaje: 'Abbott ha limitado los intentos. Espera unos minutos.' };
    const j = await r.json().catch(() => null);
    if (!j) throw { error: 'proveedor', mensaje: r.status >= 400 ? `Abbott ha rechazado la conexión de Canelita (código ${r.status}).` : `LibreLinkUp no ha respondido como se esperaba (código ${r.status}).` };
    if (j.data?.redirect && j.data.region) { host = `api-${j.data.region}.libreview.io`; continue; }
    if (j.status === 4) throw { error: 'terminos', mensaje: 'Abre la app LibreLinkUp, acepta las condiciones pendientes y vuelve a intentarlo.' };
    if (j.data?.lockout || j.error?.message === 'locked') throw { error: 'bloqueado', mensaje: 'La cuenta está bloqueada temporalmente por demasiados intentos.' };
    if (j.status !== 0 || !j.data?.authTicket?.token) throw { error: 'credenciales', mensaje: 'Correo o contraseña de LibreLinkUp incorrectos.' };
    return { host, token: j.data.authTicket.token, cuenta: await sha256hex(j.data.user.id) };
  }
  throw { error: 'proveedor', mensaje: 'LibreLinkUp no ha indicado la región de la cuenta.' };
}
async function lluGet(s, path) {
  const r = await fetch(`https://${s.host}${path}`, { headers: { ...LLU_HEADERS, authorization: `Bearer ${s.token}`, 'account-id': s.cuenta } });
  if (r.status === 401 || r.status === 403) throw { relogin: true };
  if (r.status === 429) throw { error: 'bloqueado', mensaje: 'Abbott ha limitado las consultas. Espera unos minutos.' };
  const j = await r.json().catch(() => null);
  if (!j || j.status !== 0) throw { relogin: true };
  if (typeof j.ticket?.token === 'string' && j.ticket.token) s.token = j.ticket.token;   // LibreLinkUp renueva el permiso en cada respuesta: nos quedamos con el último
  return j.data;
}
// Sin contraseña (sensor vinculado a la cuenta): solo se usa la sesión guardada; si Abbott la rechaza, hay que volver a vincular.
async function libre(usuario, clave, sesion) {
  if (!(sesion && sesion.host && sesion.token) && !clave) throw { error: 'caducada', mensaje: 'LibreLinkUp ha cerrado el permiso de Canelita. Vuelve a vincular el sensor.' };
  let s = sesion && sesion.host && sesion.token ? sesion : await lluLogin(usuario, clave);
  for (let i = 0; i < 2; i++) {
    try {
      if (!s.paciente) {
        const conns = await lluGet(s, '/llu/connections');
        if (!Array.isArray(conns) || !conns.length) throw { error: 'sin-conexion', mensaje: 'Esta cuenta de LibreLinkUp no sigue a nadie todavía. Acepta la invitación en la app.' };
        s.paciente = conns[0].patientId;
      }
      const data = await lluGet(s, `/llu/connections/${s.paciente}/graph`);
      const m = data?.connection?.glucoseMeasurement;
      if (!m) throw { error: 'sin-datos', mensaje: 'LibreLinkUp no tiene ninguna lectura reciente.' };
      const lecturas = [{ mgdl: Math.round(m.ValueInMgPerDl), time: lluTime(m.FactoryTimestamp) }];
      for (const g of (data.graphData || []).slice(-4).reverse()) lecturas.push({ mgdl: Math.round(g.ValueInMgPerDl), time: lluTime(g.FactoryTimestamp) });
      return { ok: true, sensor: 'libre', lecturas: lecturas.filter(l => l.mgdl > 0 && l.time), ritmo: LLU_TREND[m.TrendArrow] ?? null, sesion: s };
    } catch (e) {
      if (e.relogin && !clave) throw { error: 'caducada', mensaje: 'LibreLinkUp ha cerrado el permiso de Canelita. Vuelve a vincular el sensor.' };
      if (e.relogin && i === 0) { s = await lluLogin(usuario, clave); continue; }
      if (e.relogin) throw { error: 'proveedor', mensaje: 'LibreLinkUp ha rechazado la sesión.' };
      throw e;
    }
  }
}

/* ---------- Dexcom (Dexcom Share) ---------- */
const DEX_APP = 'd89443d2-327c-4a6f-89e5-496bbb0317db';
const DEX_TREND = { DoubleUp: 3, SingleUp: 2, FortyFiveUp: 1, Flat: 0, FortyFiveDown: -1, SingleDown: -2, DoubleDown: -3 };
const dexBase = region => `https://${region === 'us' ? 'share2.dexcom.com' : 'shareous1.dexcom.com'}/ShareWebServices/Services`;
async function dexPost(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body || {}) });
  const j = await r.json().catch(() => null);
  if (!r.ok) {
    const code = j?.Code || '';
    if (/MaxAttempts/i.test(code)) throw { error: 'bloqueado', mensaje: 'Dexcom ha bloqueado la cuenta un rato por demasiados intentos.' };
    if (/Password|AccountNotFound|InvalidArgument/i.test(code)) throw { error: 'credenciales', mensaje: 'Usuario o contraseña de Dexcom incorrectos.' };
    if (/Session/i.test(code)) throw { relogin: true };
    throw { error: 'proveedor', mensaje: 'Dexcom no ha respondido como se esperaba.' };
  }
  return j;
}
async function dexLogin(usuario, clave, region) {
  const base = dexBase(region);
  const accountId = await dexPost(`${base}/General/AuthenticatePublisherAccount`, { accountName: usuario, password: clave, applicationId: DEX_APP });
  const sessionId = await dexPost(`${base}/General/LoginPublisherAccountById`, { accountId, password: clave, applicationId: DEX_APP });
  if (!sessionId || /^0{8}-/.test(sessionId)) throw { error: 'credenciales', mensaje: 'Dexcom no ha abierto la sesión. Revisa que «Compartir» esté activado en la app.' };
  return { region, id: sessionId };
}
async function dexcom(usuario, clave, region, sesion) {
  if (!(sesion && sesion.id) && !clave) throw { error: 'caducada', mensaje: 'Dexcom ha cerrado el permiso de Canelita. Vuelve a vincular el sensor.' };
  let s = sesion && sesion.id ? sesion : await dexLogin(usuario, clave, region);
  for (let i = 0; i < 2; i++) {
    try {
      const rows = await dexPost(`${dexBase(s.region)}/Publisher/ReadPublisherLatestGlucoseValues?sessionId=${encodeURIComponent(s.id)}&minutes=90&maxCount=4`);
      if (!Array.isArray(rows) || !rows.length) throw { error: 'sin-datos', mensaje: 'Dexcom no tiene ninguna lectura reciente. Revisa que «Compartir» esté activado y haya al menos un seguidor.' };
      const lecturas = rows.map(x => ({ mgdl: Math.round(x.Value), time: Number((String(x.WT).match(/\d+/) || [])[0]) })).filter(l => l.mgdl > 0 && l.time);
      const t = rows[0].Trend, paso = typeof t === 'string' ? DEX_TREND[t] : null;
      return { ok: true, sensor: 'dexcom', lecturas, ritmo: paso == null ? null : paso * 1.0, sesion: s };
    } catch (e) {
      if (e.relogin && !clave) throw { error: 'caducada', mensaje: 'Dexcom ha cerrado el permiso de Canelita. Vuelve a vincular el sensor.' };
      if (e.relogin && i === 0) { s = await dexLogin(usuario, clave, region); continue; }
      if (e.relogin) throw { error: 'proveedor', mensaje: 'Dexcom ha rechazado la sesión.' };
      throw e;
    }
  }
}

// Diagnóstico sin credenciales: ¿responde Abbott a este servidor? Pide un dato público (la lista de regiones) y dice qué vuelve.
async function diag() {
  const out = {};
  for (const host of ['api-eu.libreview.io', 'api.libreview.io']) {
    try {
      const r = await fetch(`https://${host}/llu/config/country?country=ES`, { headers: LLU_HEADERS }); const t = await r.text();
      let esJson = false; try { JSON.parse(t); esJson = true; } catch {}
      out[host] = { codigo: r.status, tipo: r.headers.get('content-type'), json: esJson, inicio: esJson ? '' : t.replace(/\s+/g, ' ').slice(0, 160) };
    } catch (e) { out[host] = { error: String(e).slice(0, 120) }; }
  }
  return json({ ok: true, diag: out });
}

async function glucosa(request) {
  if (request.method === 'GET' && new URL(request.url).searchParams.has('diag')) return diag();
  if (request.method !== 'POST') return fail('metodo', 'Solo se admite POST.', 405);
  const origin = request.headers.get('origin');
  if (origin && origin !== new URL(request.url).origin) return fail('origen', 'Petición no permitida.', 403);
  let b; try { b = await request.json(); } catch { return fail('peticion', 'Petición mal formada.', 400); }
  const usuario = String(b.usuario || '').trim(), clave = String(b.clave || '');
  if (!usuario || !clave || usuario.length > 200 || clave.length > 200) return fail('credenciales', 'Faltan el usuario o la contraseña.');
  try {
    if (b.sensor === 'libre') return json(await libre(usuario, clave, b.sesion));
    if (b.sensor === 'dexcom') return json(await dexcom(usuario, clave, b.region === 'us' ? 'us' : 'ous', b.sesion));
    return fail('sensor', 'Sensor no reconocido.', 400);
  } catch (e) {
    if (e && e.error) return fail(e.error, e.mensaje);
    return fail('proveedor', 'No se ha podido contactar con el servicio del sensor.');
  }
}

// Solo se exporta el objeto por defecto: Cloudflare trata cada exportación con nombre como un punto de entrada.
// servidor-local.mjs usa la función a través de este mismo objeto.
export default {
  glucosa,
  libre, dexcom,                       // los usa server.mjs para el sensor vinculado a la cuenta
  async fetch(request, env) {
    if (new URL(request.url).pathname === '/api/glucosa') return glucosa(request);
    return env.ASSETS.fetch(request);
  },
};
