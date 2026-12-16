# Trabajo del puente: rehacer animaciones (opcional), revisar y exportar los animales indicados, cada uno en un Blender aparte.
import os, subprocess
PERRO = os.path.join(BASE, "perros"); out = os.path.join(SALIDA, "revision")
def corre(args, t=600):
    r = subprocess.run([bpy.app.binary_path, "-b"] + args, capture_output=True, text=True, timeout=t); return r.stdout, r.stderr
for nom in ANIMALES:
    bl = os.path.join(PERRO, nom + ".blend")
    if REHACER:
        o, e = corre([bl, "--python", os.path.join(PERRO, "rehacer.py"), "--", nom]); print("\n".join(l for l in o.splitlines() if l.startswith(("REHECHO", "vuelta", "cola")) or "rror" in l or "Traceback" in l)); print(e[-600:])
    o, e = corre([bl, "--python", os.path.join(PERRO, "revisar.py"), "--", nom, out]); i = o.find("=="); print(o[i:o.find("FIN")] if i >= 0 else o[-1500:]); print(e[-500:])
    if EXPORTAR:
        o, e = corre([bl, "--python", os.path.join(PERRO, "exportar.py"), "--", os.path.join(PERRO, nom + "_export.glb")]); print("\n".join(l for l in o.splitlines() if "EXPORTADO" in l or "rror" in l)); print(e[-300:])
