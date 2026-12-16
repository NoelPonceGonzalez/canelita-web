# Hoja de comprobación a tamaño grande, en un Blender aparte: blender -b <animal>.blend --python ver.py -- <nombre> <salida.jpg> <tamaño> "<anim>:<f1>,<f2>…;<anim>:…" [suelo]
# Cada animación sale en dos filas: de frente (como la web) y de tres cuartos. Con «suelo» se pone un plano en z=0.
import bpy, os, sys, math
a_ = sys.argv[sys.argv.index("--") + 1:]; NOMBRE, OUT, SIZE, SPEC = a_[0], a_[1], int(a_[2]), a_[3]
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SALIDA = os.path.join(BASE, "salida", "revision"); os.makedirs(SALIDA, exist_ok=True)
exec(open(os.path.join(BASE, "perros", "ctx.py"), encoding="utf-8").read())
exec(open(os.path.join(PERRO, "libp.py"), encoding="utf-8").read())
w = bpy.data.worlds.get("blanco") or bpy.data.worlds.new("blanco"); w.color = (1, 1, 1); sc.world = w; sc.view_settings.view_transform = "Standard"
sc.render.engine = "BLENDER_WORKBENCH"; sc.render.image_settings.file_format = "PNG"
if sc.camera is None:
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
if "suelo" in a_:
    pm = bpy.data.meshes.new("suelo"); pm.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); po = bpy.data.objects.new("suelo", pm); sc.collection.objects.link(po)
    mat = bpy.data.materials.new("suelo"); mat.diffuse_color = (0.78, 0.86, 0.95, 1); pm.materials.append(mat)
CAM_F = ((0.0, -2.05, 0.42), (88, 0, 0), 62); CAM_3 = ((1.45, -1.45, 0.55), (82, 0, 45), 62)
rows = []
for part in SPEC.split(";"):
    nm, fs = part.split(":"); n = bpy.data.actions["canelita_" + nm].frame_range[1]; fr = [float(x) * n for x in fs.split(",")]
    rows.append([at("canelita_" + nm, min(f, n - 0.001), CAM_F) for f in fr]); rows.append([at("canelita_" + nm, min(f, n - 0.001), CAM_3) for f in fr])
sheet(OUT, rows, size=SIZE); print("FIN")
