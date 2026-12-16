# Rehace las 19 animaciones de un animal en un Blender aparte (sin ventana) y guarda su .blend.
# Uso: blender -b <animal>.blend --python rehacer.py -- <nombre>
import bpy, os, sys, math
NOMBRE = sys.argv[sys.argv.index("--") + 1]
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SALIDA = os.path.join(BASE, "salida")
exec(open(os.path.join(BASE, "perros", "ctx.py"), encoding="utf-8").read())
exec(open(os.path.join(PERRO, "libp.py"), encoding="utf-8").read())
for a in [a for a in bpy.data.actions if a.name.startswith("canelita_")]: bpy.data.actions.remove(a)
exec(open(os.path.join(PERRO, "animaciones_pinguino.py" if NOMBRE == "pinguino" else "animaciones_perro.py"), encoding="utf-8").read())
ik(False); ik_setup({}); done(); bpy.ops.wm.save_mainfile(); print("REHECHO", NOMBRE, len([a for a in bpy.data.actions if a.name.startswith("canelita_")]))
