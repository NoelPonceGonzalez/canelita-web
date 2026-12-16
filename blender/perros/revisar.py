# Revisión de un animal en un Blender aparte (sin ventana): números de cada animación y hojas de 12 fotogramas.
# Uso: blender -b <animal>.blend --python revisar.py -- <nombre> <carpeta de salida>
import bpy, os, sys, math
NOMBRE, SALIDA = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2]
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(SALIDA, exist_ok=True)
exec(open(os.path.join(BASE, "perros", "ctx.py"), encoding="utf-8").read())
exec(open(os.path.join(PERRO, "libp.py"), encoding="utf-8").read())
w = bpy.data.worlds.get("blanco") or bpy.data.worlds.new("blanco"); w.color = (1, 1, 1); sc.world = w; sc.view_settings.view_transform = "Standard"
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.image_settings.file_format = "PNG"
for pb in PB:
    for c in list(pb.constraints): pb.constraints.remove(c)
if sc.camera is None:
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
A = lambda n: bpy.data.actions["canelita_" + n]
def pose_at(n, f):
    slot_assign(A(n)); fi = int(math.floor(f)); sc.frame_set(fi, subframe=f - fi); upd()
    return {pb.name: pb.matrix.copy() for pb in PB}
def dif(P, Q):                                           # mayor giro entre dos poses (grados, y en qué hueso) y desplazamiento de la raíz
    worst, wb = 0, ""
    for n in P:
        a = math.degrees(P[n].to_quaternion().rotation_difference(Q[n].to_quaternion()).angle); a = min(a, 360 - a)
        if a > worst: worst, wb = a, n
    root = arm.data.bones[0].name
    return worst, wb, (P[root].translation - Q[root].translation).length
def minz():
    dg = bpy.context.evaluated_depsgraph_get(); ob = mesh.evaluated_get(dg); n = len(ob.data.vertices); co = np.zeros(n * 3); ob.data.vertices.foreach_get("co", co)
    return float(co.reshape(n, 3)[:, 2].min() + ob.matrix_world.translation.z)
LOOPS = ["depie", "sentado", "quieto", "decaido", "dormido", "alerta", "festejo", "mareado", "inquieto"]
TODAS = ["depie", "sentado", "quieto", "decaido", "dormido", "alerta", "sentarse", "levantarse", "tumbarse", "despertar", "vuelta", "bostezo", "estirar", "olfatear", "festejo", "mareado", "inquieto", "sacudirse", "pata"]
blandos = [b for par in EARS if par for b in par] + list(TAIL[1:]) + list(MANE)
print("== %s: huesos blandos %s" % (NOMBRE, blandos))
print("%-11s %5s | %-26s | %-30s | %-9s | %s" % ("animación", "fot", "cierre del bucle", "mayor salto entre fotogramas", "z mínima", "blandos: giro máx por fotograma"))
for nm in TODAS:
    n = int(A(nm).frame_range[1]); Ps = [pose_at(nm, f) for f in range(n + 1)]; zs = [];
    for f in range(0, n + 1, 3): sc.frame_set(f); upd(); zs.append(minz())
    cierre = "%.1f° %s" % dif(Ps[0], Ps[n])[:2] if nm in LOOPS else "-"
    salto, sb, sf = 0, "", 0
    for f in range(n):
        a, b_, _ = dif(Ps[f], Ps[f + 1])
        if a > salto: salto, sb, sf = a, b_, f
    bl = max((min(x, 360 - x) for x in (math.degrees(Ps[f][b].to_quaternion().rotation_difference(Ps[f + 1][b].to_quaternion()).angle) for f in range(n) for b in blandos)), default=0)
    print("%-11s %5d | %-26s | %5.1f° en %-14s f%-3d | %+.3f    | %.1f°" % (nm, n, cierre, salto, sb, sf, min(zs), bl))
def quien_baja(nm, f):
    slot_assign(A(nm)); sc.frame_set(f); upd(); dg = bpy.context.evaluated_depsgraph_get(); ob = mesh.evaluated_get(dg); n = len(ob.data.vertices); co = np.zeros(n * 3); ob.data.vertices.foreach_get("co", co)
    z = co.reshape(n, 3)[:, 2] + ob.matrix_world.translation.z; idx = np.argsort(z)[:60]; cnt = {}
    for i in idx:
        g = max(mesh.data.vertices[i].groups, key=lambda x: x.weight); nmb = mesh.vertex_groups[g.group].name; cnt[nmb] = cnt.get(nmb, 0) + 1
    pies = {k: round((AW @ PB[b].tail).z, 3) for k, b in TIPS.items()}
    print("  lo más bajo en %s f%d: z %.3f, huesos %s, puntas de las patas %s" % (nm, f, z.min(), sorted(cnt.items(), key=lambda x: -x[1])[:4], pies))
for nm, f in (("depie", 0), ("sentado", 0), ("dormido", 0), ("estirar", int(A("estirar").frame_range[1] * 0.55))): quien_baja(nm, f)
print("== empalmes (la web funde 0,25-0,4 s; importa que la postura sea la misma)")
def emp(a, fa, b, fb=0):
    na = A(a).frame_range[1]; d_ = dif(pose_at(a, na if fa == "fin" else 0), pose_at(b, fb)); print("  %-22s -> %-10s giro máx %5.1f° (%s), raíz %.3f" % (a + " " + fa, b, d_[0], d_[1], d_[2]))
emp("sentarse", "fin", "sentado"); emp("levantarse", "fin", "depie"); emp("tumbarse", "fin", "dormido"); emp("despertar", "fin", "depie")
for g in ("vuelta", "estirar", "olfatear", "sacudirse"): emp(g, "ini", "depie"); emp(g, "fin", "depie")
for g in ("bostezo", "pata"): emp(g, "ini", "sentado"); emp(g, "fin", "sentado")
emp("depie", "ini", "sentarse"); emp("sentado", "ini", "levantarse"); emp("depie", "ini", "tumbarse"); emp("dormido", "ini", "despertar")
# hojas: 12 fotogramas por animación
def fila(nm):
    n = A(nm).frame_range[1]; return [at("canelita_" + nm, n * k / 11.0001, CAM_WEB) for k in range(12)]
for i in range(0, len(TODAS), 5):
    sheet("rev_%s_%d.jpg" % (NOMBRE, i // 5 + 1), [fila(nm) for nm in TODAS[i:i + 5]], 230)
print("FIN")
