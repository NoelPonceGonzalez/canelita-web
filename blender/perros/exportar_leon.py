# Se ejecuta en un Blender aparte, sin ventana: abre el .blend del perro, deja solo las animaciones canelita_* y exporta el GLB.
import bpy, os, sys
out = sys.argv[sys.argv.index("--") + 1]
for a in list(bpy.data.actions):
    if not a.name.startswith("canelita_"): bpy.data.actions.remove(a)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); mesh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Mesh"))
for o in list(bpy.data.objects):
    if o not in (arm, mesh): bpy.data.objects.remove(o, do_unlink=True)
for pb in arm.pose.bones:
    for c in list(pb.constraints): pb.constraints.remove(c)
    pb.matrix_basis.identity()
if arm.animation_data: arm.animation_data.action = None
kw = dict(filepath=out, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_skins=True,
          export_yup=True, export_apply=False, export_image_format="AUTO", export_optimize_animation_size=False, export_anim_slide_to_zero=False)
try: bpy.ops.export_scene.gltf(**kw)
except TypeError as e:
    print("opciones no admitidas:", e); bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=True)
print("EXPORTADO", out, os.path.getsize(out))
