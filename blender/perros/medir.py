# Medidas de un animal para ajustar los accesorios (en reposo, espacio del esqueleto). Uso: blender -b X.blend --python medir.py -- <cabeza> <cuello>
import bpy, sys, json
import numpy as np
CAB, CUE = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Mesh")), None) or next(o for o in bpy.data.objects if o.type == "MESH")
me = mesh.data; B = arm.data.bones; T = arm.matrix_world.inverted() @ mesh.matrix_world
gname = {g.index: g.name for g in mesh.vertex_groups}; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
co = co @ np.array(T.to_3x3()).T + np.array(T.translation)
dom = np.array([gname[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in me.vertices])
hijos = {b.name for b in B[CAB].children_recursive}; todo = np.isin(dom, list(hijos | {CAB}))
cab = np.array(B["ancla_cabeza"].head_local); cara = np.array(B["ancla_cara"].head_local); cue = np.array(B["ancla_cuello"].head_local)
out = {"cab": cab.round(4).tolist(), "cara": cara.round(4).tolist(), "cue": cue.round(4).tolist()}
tops = {}
for dz in (0.03, 0.05, 0.08):
    m = todo & (np.abs(co[:, 2] - (cab[2] - dz)) < 0.008) & (np.hypot(co[:, 0] - cab[0], co[:, 1] - cab[1]) < 0.22)
    if m.sum() > 5: tops[str(dz)] = [round(float((co[m][:, 0].max() - co[m][:, 0].min()) / 2), 4), round(float((co[m][:, 1].max() - co[m][:, 1].min()) / 2), 4), round(float((co[m][:, 0].max() + co[m][:, 0].min()) / 2 - cab[0]), 4), round(float((co[m][:, 1].max() + co[m][:, 1].min()) / 2 - cab[1]), 4)]
out["top"] = tops
eL, eR = np.array(B["lid.L"].head_local), np.array(B["lid.R"].head_local); d = float(np.linalg.norm(eL - eR)); out["d"] = round(d, 4); out["ojoL"] = (eL - cara).round(4).tolist(); out["ojoR"] = (eR - cara).round(4).tolist()
fr = []
for e in (eL, eR):
    m = todo & (np.abs(co[:, 0] - e[0]) < 0.4 * d) & (np.abs(co[:, 2] - e[2]) < 0.4 * d) & (co[:, 1] < e[1])
    fr.append(round(float(co[m][:, 1].min() - cara[1]), 4) if m.sum() else None)
out["ojo_delante"] = fr
m = todo & (np.abs(co[:, 0] - cara[0]) < 0.6 * d) & (np.abs(co[:, 2] - (cara[2] - 0.5 * d)) < 0.3 * d); out["hocico_delante"] = round(float(co[m][:, 1].min() - cara[1]), 4) if m.sum() else None
nc = np.isin(dom, [CUE, CAB]); sl = []
for k in range(-10, 13):
    z = cue[2] + k * 0.01; m = nc & (np.abs(co[:, 2] - z) < 0.01)
    if m.sum() < 10: continue
    x0, x1, y0, y1 = co[m][:, 0].min(), co[m][:, 0].max(), co[m][:, 1].min(), co[m][:, 1].max()
    sl.append([k, int(m.sum()), round(float((x0 + x1) / 2 - cue[0]), 3), round(float((y0 + y1) / 2 - cue[1]), 3), round(float((x1 - x0) / 2), 3), round(float((y1 - y0) / 2), 3)])
out["cuello"] = sl
print("MEDIDAS", json.dumps(out))
