// Saca de la web (cliente/index.html) el catálogo y los ajustes de los accesorios, tal cual, a params.json (para ajuste.py).
import fs from 'fs';
const html = fs.readFileSync(process.argv[2], 'utf8');
const a = html.indexOf('const WEAR = {'), b = html.indexOf('let wearLib');
const code = html.slice(a, b) + '\nreturn { WEAR, WEAR_FIT, WEAR_ITEM };';
const { WEAR, WEAR_FIT, WEAR_ITEM } = new Function(code)();
const W = {}; for (const s in WEAR) W[s] = WEAR[s].map(x => x[0]);
fs.writeFileSync(process.argv[3], JSON.stringify({ WEAR: W, WEAR_FIT, WEAR_ITEM }, null, 1));
console.log('params', Object.values(W).flat().length);
