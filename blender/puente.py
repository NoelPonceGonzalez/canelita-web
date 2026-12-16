# Puente entre Claude y Blender para el proyecto Canelita.
# Mientras Blender esté abierto con este script, cada archivo .py que aparezca en la carpeta "cola" se ejecuta
# dentro de Blender, su resultado se escribe en "salida" y el archivo pasa a "hecho".
# Solo funciona en la sesión de Blender que se abre con "abrir-blender.bat"; al cerrar Blender, se acaba.
import bpy, os, io, json, time, traceback, contextlib

BASE = os.path.dirname(os.path.abspath(__file__))
COLA, HECHO, SALIDA = (os.path.join(BASE, d) for d in ("cola2", "hecho", "salida"))      # cola2: una instancia antigua que siga abierta mira la carpeta vieja y no estorba
for d in (COLA, HECHO, SALIDA):
    os.makedirs(d, exist_ok=True)

def _tick():
    try:
        with open(os.path.join(SALIDA, "estado2.json"), "w", encoding="utf-8") as f:
            json.dump({"vivo": time.time(), "blender": bpy.app.version_string, "pid": os.getpid()}, f)
        trabajos = sorted(n for n in os.listdir(COLA) if n.endswith(".py"))
        for nombre in trabajos[:1]:
            ruta = os.path.join(COLA, nombre)
            with open(ruta, encoding="utf-8") as f:
                codigo = f.read()
            buf, ok, t0 = io.StringIO(), True, time.time()
            ns = {"__name__": "__trabajo__", "bpy": bpy, "BASE": BASE, "SALIDA": SALIDA, "CANELITA": os.path.dirname(BASE)}
            try:
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    exec(compile(codigo, ruta, "exec"), ns)
            except Exception:
                ok = False
                buf.write(traceback.format_exc())
            with open(os.path.join(SALIDA, nombre[:-3] + ".log"), "w", encoding="utf-8") as f:
                f.write(("OK" if ok else "ERROR") + " en %.1f s\n" % (time.time() - t0) + buf.getvalue())
            os.replace(ruta, os.path.join(HECHO, nombre))
    except Exception:
        traceback.print_exc()
    return 1.0

bpy.app.timers.register(_tick, first_interval=1.0, persistent=True)
print("Puente de Canelita activo. Carpeta:", BASE)
