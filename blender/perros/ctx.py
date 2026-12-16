# Contexto común de los trabajos del perro: ventana con vista 3D para que funcionen los operadores.
import os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
_wins = bpy.context.window_manager.windows
if len(_wins):                                           # con ventana (puente); sin ventana (Blender aparte, -b) no hace falta
    _w = _wins[0]; _kw = {"window": _w, "screen": _w.screen, "scene": _w.scene, "view_layer": _w.view_layer}
    _a = next((a for a in _w.screen.areas if a.type == "VIEW_3D"), None)
    if _a: _kw["area"] = _a; _kw["region"] = next(r for r in _a.regions if r.type == "WINDOW")
    _ctx = bpy.context.temp_override(**_kw); _ctx.__enter__()
PERRO = os.path.join(BASE, "perros")
NOMBRE = globals().get("NOMBRE", "chihuahua")          # qué perro: el trabajo lo fija antes de cargar esto
