# Añade a un animal los huesos de anclaje para accesorios (no deforman la malla ni cambian ninguna animación):
#   ancla_cabeza  encima de la cabeza (sombreros, coronas, lazos)      eje Y del hueso = hacia arriba
#   ancla_cara    entre los ojos, sobre la superficie (gafas, antifaz) eje Y del hueso = hacia delante
#   ancla_cuello  en la base del cuello (collares, pañuelos, capas)    eje Y del hueso = hacia arriba
# Uso: blender -b <animal>.blend --python anclas.py -- <hueso de la cabeza> <hueso del cuello>
import bpy, sys
import numpy as np
from mathutils import Vector
CAB, CUE = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Mesh")), None) or next(o for o in bpy.data.objects if o.type == "MESH")
me = mesh.data; B = arm.data.bones; T = arm.matrix_world.inverted() @ mesh.matrix_world
gname = {g.index: g.name for g in mesh.vertex_groups}; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
co = co @ np.array(T.to_3x3()).T + np.array(T.translation)                       # vértices en reposo, en el espacio del esqueleto
dom = np.array([gname[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in me.vertices])
hijos = {b.name for b in B[CAB].children_recursive}
cab = dom == CAB; pelo = np.array([d.startswith("mane") and d in hijos for d in dom]); todo = np.isin(dom, list(hijos | {CAB}))
c = co[cab].mean(axis=0)
r = np.hypot(co[:, 0] - c[0], co[:, 1] - c[1]); col = (cab | pelo) & (r < 0.05)
top = Vector((c[0], c[1], co[col][:, 2].max()))
if "lid.L" in B and "lid.R" in B: ojos = (B["lid.L"].head_local + B["lid.R"].head_local) / 2
else: ojos = Vector((c[0], c[1], c[2]))
cerca = todo & (np.abs(co[:, 0] - ojos.x) < 0.025) & (np.abs(co[:, 2] - ojos.z) < 0.025)
cara = Vector((ojos.x, co[cerca][:, 1].min(), ojos.z))                         # la cara mira a -Y: el punto más adelantado entre los ojos
cuello = B[CUE].head_local.copy()
datos = {"ancla_cabeza": (top, Vector((0, 0, 0.05)), CAB), "ancla_cara": (cara, Vector((0, -0.05, 0)), CAB), "ancla_cuello": (cuello, Vector((0, 0, 0.05)), CUE)}
bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode="EDIT")
E = arm.data.edit_bones
for nm, (p, d, padre) in datos.items():
    if nm in E: E.remove(E[nm])
    b = E.new(nm); b.head = p; b.tail = p + d; b.roll = 0; b.parent = E[padre]; b.use_connect = False; b.use_deform = False
bpy.ops.object.mode_set(mode="OBJECT")
for nm, (p, d, padre) in datos.items(): print("ANCLA %-13s en (%.3f, %.3f, %.3f) hijo de %s" % (nm, p.x, p.y, p.z, padre))
print("altura del modelo %.3f, cabeza de z %.3f a %.3f" % (co[:, 2].max() - co[:, 2].min(), co[todo][:, 2].min(), co[todo][:, 2].max()))
bpy.ops.wm.save_mainfile(); print("ANCLAS GUARDADAS", bpy.data.filepath)
