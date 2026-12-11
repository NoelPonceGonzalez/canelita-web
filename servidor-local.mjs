// Servidor para probar Canelita en el ordenador con el puente de glucosa incluido.
// Uso:  node servidor-local.mjs   y abrir http://localhost:8788
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import worker from './_worker.js';
const { glucosa } = worker;

const root = fileURLToPath(new URL('.', import.meta.url));
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.png': 'image/png', '.glb': 'model/gltf-binary' };
http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost:8788');
    if (url.pathname === '/api/glucosa') {
      const chunks = []; for await (const c of req) chunks.push(c);
      const r = await glucosa(new Request(url, { method: req.method, headers: req.headers, body: req.method === 'POST' ? Buffer.concat(chunks) : undefined }));
      res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(await r.text()); return;
    }
    const rel = normalize(decodeURIComponent(url.pathname)).replace(/^([/\\])+/, '') || 'index.html';
    if (rel.startsWith('..') || rel.startsWith('_worker') || rel.startsWith('servidor-local')) { res.writeHead(404); res.end(); return; }
    const data = await readFile(join(root, rel));
    res.writeHead(200, { 'content-type': TYPES[extname(rel)] || 'application/octet-stream', 'cache-control': 'no-store' }); res.end(data);
  } catch { res.writeHead(404); res.end('No encontrado'); }
}).listen(8788, () => console.log('Canelita en http://localhost:8788'));
