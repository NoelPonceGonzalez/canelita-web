# León: apoya las patas en el suelo en todas las animaciones canelita_* (las posturas de Meshy de sentado y tumbado
# dejaban las patas por debajo del suelo, una trasera más que las demás). Se ejecuta en un Blender aparte, sin ventana:
#   blender -b leon.blend --python perros/leon_suelo.py -- [solo]      («solo» = medir y hacer las hojas, sin tocar nada)
# En cada fotograma: 1) sube el cuerpo lo que haga falta para que las patas (la mediana de las cuatro) y la tripa
# queden sobre el suelo; 2) la pata que aún quede por debajo se sube con IK en su parte baja. Lo que está en el aire
# (saltos, la pata que saluda) no se toca.
import bpy, os, sys, math, shutil
import numpy as np
SOLO = "solo" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
PERRO = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(PERRO); SALIDA = os.path.join(BASE, "salida", "revision"); os.makedirs(SALIDA, exist_ok=True)
src = [l for l in open(os.path.join(BASE, "lib.py"), encoding="utf-8").read().splitlines() if not l.startswith(("win = ", "_ctx = "))]
exec("\n".join(src))
LOW = {"FL": 2, "FR": 2, "RL": 3, "RR": 3}
# ---- qué vértices son de cada pata (parte baja) y cuáles del tronco ----
gname = {g.index: g.name for g in mesh.vertex_groups}; dom = []
for v in me.vertices:
    best = max(v.groups, key=lambda g: g.weight, default=None); dom.append(gname[best.group] if best else "")
dom = np.array(dom); chain = {}
for k, tip in TIPS.items():
    b = arm.data.bones[tip]; names = []
    for _ in range(LOW[k]): names.append(b.name); b = b.parent
    chain[k] = np.isin(dom, names)
torso = np.array([d.startswith(("spine", "frontLeg", "rearLeg", "rearFoot")) for d in dom]) & ~np.any(list(chain.values()), axis=0)
print("vertices por pata", {k: int(m.sum()) for k, m in chain.items()}, "tronco", int(torso.sum()))
def zs():
    dg = bpy.context.evaluated_depsgraph_get(); ob = mesh.evaluated_get(dg); n = len(ob.data.vertices); co = np.empty(n * 3); ob.data.vertices.foreach_get("co", co)
    M = ob.matrix_world; co = co.reshape(n, 3); return co[:, 0] * M[2][0] + co[:, 1] * M[2][1] + co[:, 2] * M[2][2] + M[2][3]
def lows():
    z = zs(); return {k: float(np.percentile(z[m], 2)) for k, m in chain.items()}, float(np.percentile(z[torso], 1)), float(z.min())
ik_setup(LOW); ik(False); ROOTS = [b.name for b in arm.data.bones if not b.parent]; UP = AW.inverted().to_3x3() @ Z
def fix(name, f, stats):
    ik(False); set_pose(sample(name, f)); upd(); L, T, m0 = lows()
    lift = max(0.0, -float(np.median(list(L.values()))), -T)
    if lift > 1e-5:
        for n in ROOTS: PB[n].matrix = Matrix.Translation(UP * lift) @ PB[n].matrix
        upd()
    L, T, _ = lows(); on = [k for k in L if L[k] < -0.003]
    for k in on: tgt[k].location = (AW @ PB[TIPS[k]].tail) + Z * (-L[k])
    for k in on: PB[TIPS[k]].constraints[0].mute = False
    if on:
        upd(); L2, _, _ = lows()
        for k in on: tgt[k].location.z += -L2[k]
        upd()
    L3, T3, m3 = lows()
    stats["antes"] = min(stats.get("antes", 9), m0); stats["sube"] = max(stats.get("sube", 0), lift); stats["patas"] = min(stats.get("patas", 9), min(L3.values()))
    stats["despues"] = min(stats.get("despues", 9), m3); stats["ik"] = stats.get("ik", 0) + (1 if on else 0)
names = sorted(a.name for a in bpy.data.actions if a.name.startswith("canelita_"))
if not SOLO:
    shutil.copyfile(bpy.data.filepath, os.path.join(BASE, "leon_antes_suelo.blend")) if not os.path.exists(os.path.join(BASE, "leon_antes_suelo.blend")) else None
    print("== %-22s %8s %8s %8s %8s  ik" % ("animación", "antes", "sube", "patas", "después"))
    for name in names:
        a = bpy.data.actions[name]; f0, f1 = int(a.frame_range[0]), int(a.frame_range[1]); st = {}; rec = []
        for f in range(f0, f1 + 1):
            fix(name, f, st); rec.append({n: PB[n].matrix.copy() for n in order})
        bake(name, rec)
        print("   %-22s %8.3f %8.3f %8.3f %8.3f  %d/%d" % (name, st["antes"], st["sube"], st["patas"], st["despues"], st["ik"], f1 - f0 + 1))
    ik(False); ik_setup({}); slot_assign(None)
    for pb in PB: pb.matrix_basis.identity()
    bpy.ops.wm.save_mainfile(); print("GUARDADO", bpy.data.filepath)
# ---- comprobación: lo más bajo de cada animación ya guardada y hojas con el suelo puesto ----
print("== comprobación (z mínima de las patas / de todo el cuerpo)")
for name in names:
    a = bpy.data.actions[name]; lo, mi = 9, 9
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, 2):
        slot_assign(a); sc.frame_set(f); upd(); L, T, m = lows(); lo = min(lo, min(L.values())); mi = min(mi, m)
    print("   %-22s %7.3f %7.3f" % (name, lo, mi))
w = bpy.data.worlds.get("blanco") or bpy.data.worlds.new("blanco"); w.color = (1, 1, 1); sc.world = w; sc.view_settings.view_transform = "Standard"
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.image_settings.file_format = "PNG"
pm = bpy.data.meshes.new("suelo"); pm.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new("suelo", pm); sc.collection.objects.link(po)
mat = bpy.data.materials.new("suelo"); mat.diffuse_color = (0.78, 0.86, 0.95, 1); pm.materials.append(mat)
CAM_PIES = ((0.05, -2.3, 0.30), (84, 0, 0), 95)
A = lambda n: "canelita_" + n
def fila(n, cam, k=8):
    a = bpy.data.actions[A(n)]; f0, f1 = a.frame_range; return [at(A(n), f0 + (f1 - f0) * i / (k - 1 if n in ("sentarse", "levantarse", "tumbarse", "despertar", "pata", "bostezo", "estirar", "olfatear", "vuelta", "sacudirse") else k), cam) for i in range(k)]
sheet("rev_leon_1.jpg", [fila(n, CAM_PIES) for n in ("sentado", "quieto", "decaido", "dormido", "pata", "bostezo")], size=300)
sheet("rev_leon_2.jpg", [fila(n, CAM_PIES) for n in ("sentarse", "levantarse", "tumbarse", "despertar", "depie", "estirar")], size=300)
sheet("rev_leon_3.jpg", [fila(n, CAM_WEB) for n in ("vuelta", "olfatear", "festejo", "mareado", "inquieto", "sacudirse", "alerta")], size=260)
print("FIN")
