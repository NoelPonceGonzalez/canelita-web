# Lanza varias pasadas de ajuste.py una detrás de otra (lote.json: [[modo, mascotas, accesorios, fase, cambios], ...]).
import sys, os, json, subprocess, bpy
D, L = sys.argv[sys.argv.index('--') + 1:][:2]
for args in json.load(open(os.path.join(D, L), encoding='utf-8')):
    r = subprocess.run([bpy.app.binary_path, '-b', '--factory-startup', '--python', os.path.join(D, 'ajuste.py'), '--', D] + args, capture_output=True, text=True)
    print('PASADA', args[3], '\n'.join(l for l in r.stdout.splitlines() if not l.strip().startswith(('Saved', '0', '1')) and ('rror' in l or l.startswith(('CUELLO', 'FIN', 'AJUSTE', 'Traceback', '  File'))))[-3000:], flush=True)
print('LOTE FIN', flush=True)
