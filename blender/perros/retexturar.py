# Blender aparte: vuelve a cargar la textura de color de un animal en su .blend y guarda.  Uso: blender -b X.blend --python retexturar.py -- <nombre>
import bpy, os, sys
nom = sys.argv[sys.argv.index("--") + 1]; d = os.path.dirname(os.path.abspath(__file__))
im = bpy.data.images["perro_color"]
if im.packed_file: im.unpack(method="REMOVE")
im.filepath = os.path.join(d, nom + "_color.png"); im.reload(); im.pack(); bpy.ops.wm.save_mainfile(); print("RETEXTURADO", nom, tuple(im.size))
