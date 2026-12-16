# Prompts de Meshy para las mascotas de Canelita

Un solo prompt por animal: se pega en el asistente de Meshy con la imagen adjunta y él hace todo seguido (imagen, modelo, huesos, animaciones y descarga). Solo hay que rellenar los corchetes.

- Animal a cuatro patas (perro, gato, león, zorro…): prompt 1.
- Personaje de pie con piernas (osito, mono, robot…): prompt 2.
- Personaje rechoncho sin piernas ni brazos claros (pingüino, pollito, búho…): prompt 3.

## Antes de pegar el prompt: la imagen

- Render 3D tipo juguete de vinilo, no ilustración ni pelo pintado pelo a pelo.
- Cuerpo entero, de frente o tres cuartos, fondo blanco, sin suelo ni sombra (la sombra crea una peana).
- Boca cerrada con sonrisa suave. Patas, cola y orejas separadas del cuerpo.
- Una sola imagen, sin texto.
- Si la punta de la cola es de otro color: «punta pintada en la textura, no pieza aparte» (si no, salen dos colas).
- Perro real: no pedir «más chibi», porque acorta el hocico y sale un gato. El chibi se ajusta después en Blender.
- Animal negro: «negro carbón con brillos suaves», sin cambiarle el color.

## Prompt 1: cuatro patas

```
Mascota 3D cuadrúpedo con la imagen adjunta (método meshy-mascota-3d).
Animal: [ ]. Colores y marcas a respetar: [ ].
Presupuesto máximo: [30] créditos. Comprueba primero qué cuenta de Meshy está abierta y su saldo.

1. Si hace falta, corrige la imagen con Nano Banana Pro: de pie a cuatro patas, cuerpo entero, boca cerrada con sonrisa suave, una sola cola, patas y cola separadas del cuerpo, sin pelos finos, fondo blanco sin suelo ni sombra.
2. Image to 3D con Meshy 6 Lite, textura mate sin PBR y remesh a 10K. Comprueba que la descarga no pide PRO; si el remesh hace que la pida, quédate con el modelo sin remesh. Enséñame frente, lado, detrás y arcilla, y espera mi sí.
3. Rig «Perro cuadrúpedo» una sola vez. Enséñame el esqueleto (cola con varios huesos, huesos en las orejas). Si el rig pide PRO o sale mal, para y avísame.
4. Animaciones: de pie moviendo la cola, sentado, acariciado sentado, andar, estirarse, olfatear, alerta, saltito y tumbado. Revisa cada una en arcilla y descarta las que deformen.
5. Descarga en GLB con «Todo agregado» y «Archivo único». Dame la lista final de nombres y las descartadas.

Avísame antes de gastar créditos fuera del presupuesto o antes de cualquier paso que pueda impedir la descarga gratis.
```

## Prompt 2: dos patas

```
Mascota 3D bípedo con la imagen adjunta (método meshy-mascota-3d).
Personaje: [ ]. Colores a respetar: [ ].
Presupuesto máximo: [40] créditos. Comprueba primero qué cuenta de Meshy está abierta y su saldo.

1. Corrige la imagen con Nano Banana Pro: de pie, cuerpo entero, piernas cortas pero visibles y separadas, brazos o aletas separados del cuerpo en toda su longitud (pose A), boca cerrada, fondo blanco sin suelo ni sombra. Enséñamela y espera mi sí.
2. Image to 3D con Meshy 6 Lite, textura mate sin PBR y remesh a 10K. Comprueba que la descarga no pide PRO; si el remesh hace que la pida, quédate con el modelo sin remesh. Enséñame frente, lado, detrás y arcilla, y espera mi sí.
3. Descarga un GLB de reserva sin rig.
4. Rig «Humanoide» una sola vez. Enséñame el esqueleto. Si los brazos quedan dentro del cuerpo, faltan huesos en los pies, se estira el costado o pide PRO, para y avísame. No lo repitas: con el GLB de reserva basta.
5. Animaciones: reposo, andar, saludar con un brazo, sentarse, saltito, mirar a los lados y tumbado. Revisa cada una en arcilla y descarta las que deformen.
6. Descarga en GLB con «Todo agregado» y «Archivo único». Dame la lista final de nombres y las descartadas.

Avísame antes de gastar créditos fuera del presupuesto o antes de cualquier paso que pueda impedir la descarga gratis.
```

## Prompt 3: rechoncho, sin rig (lo que funcionó con el pingüino)

El rig humanoide de Meshy falla con cuerpos redondos de patas muy cortas. En estos casos solo hace falta el modelo; los huesos y las animaciones se hacen en Blender, y así no se gasta el rig del día.

```
Mascota 3D con la imagen adjunta (método meshy-mascota-3d). Solo modelo, sin rig ni animaciones.
Personaje: [ ]. Colores a respetar: [ ].
Presupuesto máximo: [20] créditos. Comprueba primero qué cuenta de Meshy está abierta y su saldo.

1. Corrige la imagen con Nano Banana Pro: de pie, cuerpo entero, pies visibles y separados, aletas o alas separadas del cuerpo en toda su longitud, pico o boca cerrados, fondo blanco sin suelo ni sombra. Enséñamela y espera mi sí.
2. Image to 3D con Meshy 6 Lite, textura mate sin PBR y remesh a 10K. Comprueba que la descarga no pide PRO; si el remesh hace que la pida, quédate con el modelo sin remesh. Enséñame frente, lado, detrás y arcilla, y espera mi sí.
3. Descarga el GLB sin rig. No hagas rig ni animaciones.

Avísame antes de gastar créditos fuera del presupuesto o antes de cualquier paso que pueda impedir la descarga gratis.
```

## Ejemplos de cómo se rellenaron

- Chihuahua: `Animal: chihuahua chibi. Colores y marcas a respetar: marrón chocolate y blanco con marcas canela.`
- Perro negro: `Animal: perro tipo pastor, orejas grandes de punta. Colores y marcas a respetar: negro entero, sin cambiarle el color.`
- Pingüino: `Personaje: pingüino. Colores a respetar: negro y blanco, pico y pies naranjas.`

## Límites del plan gratis

- Meshy 6 Lite se descarga con textura. Meshy 6 normal y Meshy 7 piden PRO para descargar.
- El rig es uno al día por cuenta.
- Licencia CC BY 4.0: hay que citar «Mascotas 3D creadas con Meshy AI».

## Después de Meshy: prompt para Claude

Con el GLB descargado en la carpeta `Canelita`, y Blender abierto con `abrir-blender.bat`:

```
Tengo el GLB de Meshy de [animal] en [ruta]. Pásalo por Blender igual que el chihuahua, el perro negro y el pingüino: huesos de cara (párpados, boca, lengua, nariz), mejora de textura, las 19 animaciones canelita_* adaptadas a su cuerpo, movimiento de orejas, cola y pelo, repaso animación por animación y prueba en la página de animales. Dame el [animal]_canelita.glb y los datos para la web (giro del párpado y hueso de la cabeza). No subas nada.
```
