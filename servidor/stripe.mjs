// Pagos con Stripe (proveedor oficial) usando su API REST, sin dependencias.
// Solo se usa en el servidor: la clave secreta nunca llega al navegador.
import { createHmac, timingSafeEqual } from 'node:crypto';

const API = 'https://api.stripe.com/v1';

// Stripe recibe los datos como formulario: { a: { b: 1 }, c: [x] } → a[b]=1&c[0]=x
export function formEncode(obj, prefix = '', out = []) {
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null) continue;
    const key = prefix ? `${prefix}[${k}]` : k;
    if (typeof v === 'object') formEncode(v, key, out);
    else out.push(encodeURIComponent(key) + '=' + encodeURIComponent(String(v)));
  }
  return out.join('&');
}

async function call(secret, method, path, body, idempotencyKey) {
  const headers = { authorization: `Bearer ${secret}`, 'stripe-version': '2024-06-20' };
  if (body) headers['content-type'] = 'application/x-www-form-urlencoded';
  if (idempotencyKey) headers['idempotency-key'] = idempotencyKey;
  let r;
  try { r = await fetch(API + path, { method, headers, body: body ? formEncode(body) : undefined }); }
  catch { throw { error: 'pagos', mensaje: 'No se ha podido contactar con el sistema de pagos. Inténtalo en un momento.' }; }
  const j = await r.json().catch(() => null);
  if (!r.ok) throw { error: 'pagos', status: r.status, mensaje: 'El sistema de pagos ha rechazado la operación.', detalle: j?.error?.message };
  return j;
}

// Página de pago de Stripe para una compra. El precio sale de nuestra base de datos, nunca del navegador.
export function crearPago(secret, { compraId, usuarioId, email, mascota, nombre, accesorio, titulo, importe, moneda, volver }) {
  return call(secret, 'POST', '/checkout/sessions', {
    mode: 'payment',
    client_reference_id: usuarioId,
    customer_email: email || undefined,
    line_items: [{ quantity: 1, price_data: { currency: moneda.toLowerCase(), unit_amount: importe, product_data: { name: titulo || `Mascota ${nombre}`, description: 'Desbloqueo permanente en Canelita' } } }],
    metadata: { compra: compraId, usuario: usuarioId, mascota, accesorio },
    payment_intent_data: { metadata: { compra: compraId, usuario: usuarioId, mascota, accesorio } },
    success_url: `${volver}#compra=ok&sesion={CHECKOUT_SESSION_ID}`,
    cancel_url: `${volver}#compra=cancelada`,
    expires_at: Math.floor(Date.now() / 1000) + 60 * 60,         // la página de pago caduca en 1 hora
  }, `canelita-${compraId}`);
}
export const leerPago = (secret, id) => call(secret, 'GET', `/checkout/sessions/${encodeURIComponent(id)}`);
export const devolver = (secret, paymentIntent, motivo) =>
  call(secret, 'POST', '/refunds', { payment_intent: paymentIntent, reason: 'duplicate', metadata: { motivo } }, `refund-${paymentIntent}`);

// Comprueba que un aviso (webhook) viene de verdad de Stripe: firma HMAC-SHA256 y como mucho 5 minutos de antigüedad.
export function verificarAviso(rawBody, cabecera, secretoWebhook, ahora = Date.now()) {
  if (!cabecera || !secretoWebhook) return null;
  const partes = Object.fromEntries(String(cabecera).split(',').map(p => p.split('=')).filter(p => p.length === 2).map(([k, v]) => [k.trim(), v.trim()]));
  const t = Number(partes.t);
  const firmas = String(cabecera).split(',').filter(p => p.trim().startsWith('v1=')).map(p => p.trim().slice(3));
  if (!t || !firmas.length || Math.abs(ahora / 1000 - t) > 300) return null;
  const esperada = createHmac('sha256', secretoWebhook).update(`${t}.${rawBody}`).digest();
  const ok = firmas.some(f => { const b = Buffer.from(f, 'hex'); return b.length === esperada.length && timingSafeEqual(b, esperada); });
  if (!ok) return null;
  try { return JSON.parse(rawBody); } catch { return null; }
}
// Sesión de pago a la que pertenece un cobro (para las devoluciones).
export async function sesionDePago(secret, paymentIntent) {
  const r = await call(secret, 'GET', `/checkout/sessions?payment_intent=${encodeURIComponent(paymentIntent)}&limit=1`);
  return r?.data?.[0] || null;
}
