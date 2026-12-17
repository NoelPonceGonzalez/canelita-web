// Pasa a la web (cliente/index.html) los ajustes encontrados en Blender: WEAR_ITEM con un ajuste propio por mascota y el
// anillo del cuello de cada mascota (WEAR_FIT). Uso: node aplica.mjs <index.html> <cambios.json>
import fs from 'fs';
const [file, camb] = process.argv.slice(2);
let html = fs.readFileSync(file, 'utf8');
const nl = html.includes('\r\n') ? '\r\n' : '\n';
const a = html.indexOf('const WEAR = {'), b = html.indexOf('let wearLib');
const { WEAR, WEAR_FIT, WEAR_ITEM } = new Function(html.slice(a, b) + '\nreturn { WEAR, WEAR_FIT, WEAR_ITEM };')();
const C = JSON.parse(fs.readFileSync(camb, 'utf8'));
const PETS = Object.keys(WEAR_FIT);
const r3 = v => Math.round(v * 1000) / 1000;
const same = (x, y) => JSON.stringify(x) === JSON.stringify(y);
const lit = o => '{ ' + Object.entries(o).map(([k, v]) => `${k}: ${typeof v === 'object' && !Array.isArray(v) ? lit(v) : Array.isArray(v) ? '[' + v.map(r3).join(', ') + ']' : typeof v === 'string' ? `'${v}'` : r3(v)}`).join(', ') + ' }';
const out = [];
for (const slot of Object.keys(WEAR)) for (const [item] of WEAR[slot]) {
  const key = slot + '_' + item, i0 = WEAR_ITEM[key] || {};
  const base = Object.fromEntries(Object.entries(i0).filter(([k]) => k !== 'pet'));
  const pet = {};
  for (const p of PETS) {
    const m = { ...(i0.pet && i0.pet[p]), ...((C[p] || {})[key] || {}) };
    for (const k of Object.keys(m)) if (same(m[k], base[k])) delete m[k];
    if (m.o && m.o.every(v => Math.abs(v - 0) < 0.0005) && !base.o) delete m.o;
    if (Object.keys(m).length) pet[p] = m;
  }
  const e = { ...base }; if (Object.keys(pet).length) e.pet = pet;
  if (Object.keys(e).length) out.push(`  ${key}: ${lit(e)},`);
}
const s0 = html.indexOf('const WEAR_ITEM = {'), s1 = html.indexOf(nl + '};', s0) + nl.length + 2;
html = html.slice(0, s0) + ['const WEAR_ITEM = {   // generado con blender/accesorios/ajuste (aplica.mjs): cada accesorio, ajustado a cada mascota', ...out, '};'].join(nl) + html.slice(s1);
// anillo del cuello
for (const p of PETS) {
  const f = ((C[p] || {})._fit || {}).cuello; if (!f) continue;
  const re = new RegExp(`(  ${p}:\\s*\\{.*?cuello: )\\{[^}]*\\}( \\},)`);
  if (!re.test(html)) throw new Error('no encuentro WEAR_FIT ' + p);
  const fx = { s: f.s, o: f.o }; if (f.g) fx.g = f.g;
  html = html.replace(re, `$1${lit(fx)}$2`);
}
fs.writeFileSync(file, html);
console.log('accesorios con ajuste:', out.length);
