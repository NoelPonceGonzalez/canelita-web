# Ajuste de los accesorios a cada mascota (con Blender)

Copia de las herramientas que hay en `Canelita/blender/accesorios/ajuste/` (allí es donde se ejecutan; las fotos se quedan allí).

Sirven para poner cada accesorio sobre cada mascota exactamente como lo hace la web, con las mallas de verdad y la mascota
sentada (su postura más habitual), medir si flota o atraviesa y buscar un ajuste propio para cada combinación.

1. `extrae.mjs` saca de `cliente/index.html` el catálogo y los ajustes actuales → `params.json`.
2. `anclas.json` son los huesos de anclaje de cada mascota en reposo, sacados de la web (`?debug`, `__canelita.wearAnchors`).
3. `ajuste.py` (Blender en segundo plano) en modo `medir` coloca y fotografía cada combinación (de frente y de lado) y mide;
   en modo `ajustar` baja cada gorro hasta que su borde se apoya en la cabeza, acerca las gafas a la cara, etc.
   Las reglas de cada accesorio están en `reglas.json`; lo encontrado va a `cambios.json`.
4. `hoja.py` y `compara.py` juntan las fotos en hojas para revisarlas; `lote.py` lanza varias pasadas seguidas.
5. `aplica.mjs` pasa los ajustes a la web: reescribe `WEAR_ITEM` (con un ajuste por mascota dentro de `pet`) y el anillo del
   cuello de `WEAR_FIT`. `cambios_final.json` es lo que se aplicó la última vez (diciembre de 2026).

Al añadir una mascota nueva: sacar sus anclas desde la web, añadirla a `anclas.json`, pasar `ajustar` y revisar las hojas.

## Cuello, flotador y colgantes (diciembre de 2026)

- `anillo`: corta el cuerpo con el plano del collar y le ajusta una elipse (tamaño, centro e inclinación del corte más
  estrecho) → `WEAR_FIT.cuello` de cada mascota. En el león, sin la melena (sus vértices cuelgan de los huesos `mane*`):
  el collar va al cuello de verdad, por debajo de la melena.
- Los collares son una correa plana (`correa()` en `accesorios.py`, radio interior 1), no un tubo.
- `aro`: el flotador rodea la tripa; va sujeto al lomo (`pecho: true`, el padre de `head_01`), con su inclinación (`g`) y
  ladeo (`rol`) propios por mascota.
- `colgar`: para cada colgante, cuánto puede girar hacia el cuerpo sin meterse (`tope`, en grados) en las posturas sentada y
  de pie; `sale` lo adelanta un poco donde el pecho abulta (pingüino).
- `despegar`: aleja algo (las alas) hasta que no se mete en el cuerpo.
- La postura se elige con `{"_postura": ["canelita_depie", 0.3]}` como último argumento.
