# Blender aparte, sin ventana: abre el GLB final (el que usa la web) en una escena vacía y saca fotos de varias animaciones.
import bpy, os, sys, math
from mathutils import Vector
glb, out = sys.argv[sys.argv.index("--") + 1], sys.argv[sys.argv.index("--") + 2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene
print("ACCIONES", sorted(a.name for a in bpy.data.actions))
print("HUESOS", len(arm.data.bones), "MALLAS", [(o.name, len(o.data.vertices)) for o in bpy.data.objects if o.type == "MESH"])
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 62
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.color_type = "TEXTURE"; sc.display.shading.light = "STUDIO"; sc.display.shading.show_backface_culling = True; sc.display.shading.show_specular_highlight = False
sc.render.resolution_x = sc.render.resolution_y = 300; sc.render.image_settings.file_format = "PNG"
def slot(act):
    ad = arm.animation_data or arm.animation_data_create(); ad.action = act
    try:
        if getattr(act, "slots", None) and ad.action_slot is None: ad.action_slot = act.slots[0]
    except Exception as e: print("slot", e)
i = 0
for name, k, d in (("canelita_depie", 0.3, (0, -1.6, 0.0)), ("canelita_dormido", 0.2, (0, -1.6, 0.0)), ("canelita_bostezo", 0.5, (0, -1.6, 0.0)), ("canelita_decaido", 0.3, (0, -1.6, 0.0)), ("canelita_pata", 0.5, (1.3, -0.9, 0.0)), ("canelita_mareado", 0.25, (0, -1.6, 0.0))):
    a = bpy.data.actions[name]; slot(a); sc.frame_set(int(a.frame_range[0] + (a.frame_range[1] - a.frame_range[0]) * k))
    dv = Vector(d); cam.location = Vector((0, 0, 0.36)) + dv; cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, "glb_%d_%s.png" % (i, name[9:])); bpy.ops.render.render(write_still=True); i += 1
print("FOTOS", i)
