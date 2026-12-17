# Scripts de Blender de Canelita

Copia de los scripts que se usan para preparar las mascotas y los accesorios. Los modelos (`.blend`, `.glb` originales de
Meshy) no están en GitHub porque pesan mucho: viven en la carpeta `Canelita\blender` de quien los trabaja. Los modelos ya
terminados que usa la web sí están, en `cliente/assets/`.

Los pasos completos, en orden, están en [docs/COMO-HACER-UNA-MASCOTA.md](../docs/COMO-HACER-UNA-MASCOTA.md).

## Qué hay

- `abrir-blender.bat` y `puente.py`: abren Blender con el «puente». Mientras está abierto, cualquier `.py` que se deje en
  `blender\cola2` se ejecuta y su resultado queda en `blender\salida\<nombre>.log`.
- `lib.py` y `animaciones.py`: las animaciones del león (el primer modelo).
- `perros/`: el método para el resto de mascotas.
  - `cfg_<animal>.py`: los ajustes de cada animal (huesos, medidas).
  - `libp.py`, `ctx.py`, `construir.py`, `construir_pinguino.py`: el esqueleto y las herramientas comunes.
  - `animaciones_perro.py`, `animaciones_pinguino.py`: todas las animaciones (sentado, de pie, dar la pata, dormir…).
  - `_ciclo.py`, `rehacer.py`, `exportar.py`, `exportar_leon.py`: rehacer animaciones y exportar el `.glb` para la web.
  - `revisar.py`, `ver.py`, `hojas.py`, `medir.py`, `comprobar_glb.py`: hojas de imágenes y medidas para revisar el resultado.
  - `leon_suelo.py`: deja las patas del león apoyadas en el suelo en todas las posturas.
  - `anclas.py`: añade los huesos `ancla_cabeza`, `ancla_cara` y `ancla_cuello`, de donde cuelgan los accesorios.
  - `retexturar.py`: vuelve a aplicar la textura.
- `accesorios/accesorios.py`: los 74 accesorios del probador, hechos por código. Lo que se mueve (hélice, pompones, colgantes, alas, luces…) va en piezas hijas: `p.hijo("gira", pivote)`; la web las anima según el tipo. Exporta `accesorios.glb` y las miniaturas,
  que se copian a `cliente/assets/accesorios/`.

## Añadir un accesorio

1. Modelarlo en `accesorios/accesorios.py` con el nombre `<sitio>_<id>` (sitio: `cabeza`, `cara` o `cuello`).
2. Exportar con Blender y copiar `accesorios.glb` y su miniatura a `cliente/assets/accesorios/`.
3. Añadirlo a la lista `WEAR` de `cliente/index.html` y a `ACCESORIOS` de `servidor/server.mjs` (los dos sitios).
4. Si no queda bien en alguna mascota, ajustarlo en `WEAR_ITEM` de `cliente/index.html`.
