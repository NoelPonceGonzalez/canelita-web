# Cómo hacer una mascota de Canelita, de la foto a la web

Dec 14, 2026

Todos los pasos en orden, con lo que hay que pegar en cada sitio. Es el método con el que salieron el chihuahua, el perro negro y el pingüino. Lo que va entre corchetes se rellena para cada animal.

## Resumen

1. Foto del animal.
2. Google Gemini: convertir la foto en una imagen de juguete chibi.
3. Chat de Claude: comprobar que la imagen vale antes de gastar créditos.
4. Meshy: pegar el prompt con la imagen y obtener el modelo en GLB.
5. Guardar el GLB en la carpeta Canelita y abrir Blender.
6. Chat de Claude: pasar el modelo por Blender (cara, textura, 19 animaciones).
7. Probar la mascota en la página de animales.
8. Chat de Claude: ajustar los accesorios a su cuerpo en Blender (`blender/ajuste`). Sin este paso la web no la deja vestirse.
9. Pasar los archivos al compañero para la web.

## Paso 1. La foto

Una foto del animal real o una referencia, donde se vean bien los colores y las marcas. Si representa a un animal concreto, apuntar lo que no puede cambiar (por ejemplo: negro entero, orejas grandes de punta).

## Paso 2. Google Gemini: la imagen chibi

Subir la foto a Gemini y pegar esto:

```
Convierte la foto adjunta en un render 3D de [animal] estilo juguete de vinilo chibi.
Respeta sus colores y marcas: [ ].
De pie a cuatro patas, cuerpo entero, vista tres cuartos de frente, boca cerrada con sonrisa suave, ojos grandes.
Una sola cola. Patas, cola y orejas separadas del cuerpo. Pelo liso en mechones grandes, sin pelos finos.
Fondo blanco liso, sin suelo, sin sombra, sin texto. Una sola imagen.
```

Cambios según el animal:

- Personaje de pie (dos patas): cambiar «de pie a cuatro patas» por «de pie, piernas cortas pero visibles y separadas, brazos o aletas separados del cuerpo en toda su longitud».
- Punta de la cola de otro color: añadir «punta pintada en la textura, no pieza aparte». Si no, Meshy hace dos colas.
- Animal negro: añadir «negro carbón con brillos suaves, sin cambiarle el color».
- Perro real: no pedir «más chibi», porque acorta el hocico y sale un gato. Eso se ajusta luego en Blender.

## Paso 3. Chat de Claude: verificar la imagen

Pegar la imagen de Gemini (y la foto original) en el chat de Claude con esto:

```
Revisa esta imagen antes de subirla a Meshy para una mascota de Canelita. Es [animal]; tiene que respetar: [ ]. Dime si vale o qué le pido a Gemini que corrija.
```

Lo que tiene que cumplir para pasar a Meshy:

- Parece el animal correcto y respeta colores y marcas.
- Render 3D tipo juguete, no ilustración ni pelo pintado pelo a pelo.
- Cuerpo entero, sin nada cortado.
- Boca cerrada.
- Una sola cola; patas, cola y orejas separadas del cuerpo.
- Fondo blanco, sin suelo ni sombra (la sombra crea una peana en el modelo).
- Sin texto ni varias vistas en la misma imagen.

Si falla algo, se vuelve a Gemini con la corrección y se repite este paso. No pasar a Meshy hasta que esté bien: ahí cada intento gasta créditos.

## Paso 4. Meshy: el modelo 3D

Abrir Meshy, adjuntar la imagen aprobada en su asistente y pegar un solo prompt. Hay tres, según el cuerpo.

Mientras trabaja, Meshy se para dos o tres veces a enseñar el resultado y espera un sí. Antes de decir que sí conviene pegar sus capturas en el chat de Claude para que las revise.

### Cuatro patas (perro, gato, león…)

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

### Dos patas (osito, mono, robot…)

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

### Rechoncho, sin rig (pingüino, pollito, búho…)

El rig de Meshy falla con cuerpos redondos de patas muy cortas. Aquí solo se pide el modelo; los huesos se hacen en Blender.

```
Mascota 3D con la imagen adjunta (método meshy-mascota-3d). Solo modelo, sin rig ni animaciones.
Personaje: [ ]. Colores a respetar: [ ].
Presupuesto máximo: [20] créditos. Comprueba primero qué cuenta de Meshy está abierta y su saldo.

1. Corrige la imagen con Nano Banana Pro: de pie, cuerpo entero, pies visibles y separados, aletas o alas separadas del cuerpo en toda su longitud, pico o boca cerrados, fondo blanco sin suelo ni sombra. Enséñamela y espera mi sí.
2. Image to 3D con Meshy 6 Lite, textura mate sin PBR y remesh a 10K. Comprueba que la descarga no pide PRO; si el remesh hace que la pida, quédate con el modelo sin remesh. Enséñame frente, lado, detrás y arcilla, y espera mi sí.
3. Descarga el GLB sin rig. No hagas rig ni animaciones.

Avísame antes de gastar créditos fuera del presupuesto o antes de cualquier paso que pueda impedir la descarga gratis.
```

### Qué mirar antes de cada sí

- Modelo: se parece a la imagen, colores correctos, una sola cola, sin peana bajo los pies, patas separadas.
- Esqueleto: la cola tiene varios huesos y las orejas tienen hueso.
- Descarga: el botón no pide PRO.

### Límites del plan gratis

- Meshy 6 Lite se descarga con textura. Meshy 6 normal y Meshy 7 piden PRO.
- El rig es uno al día por cuenta.
- Licencia CC BY 4.0: hay que citar a Meshy.

## Paso 5. Guardar el GLB y abrir Blender

1. Guardar el GLB descargado en `Documents\Canelita\blender\perros` con el nombre `[animal]_meshy.glb`.
2. Abrir Blender con doble clic en `Documents\Canelita\blender\abrir-blender.bat` y dejarlo abierto. Así Claude puede manejarlo.
3. El chat de Claude tiene que estar abierto en la app de escritorio de ese PC, con la carpeta `Canelita` añadida.

## Paso 6. Chat de Claude: pasarlo por Blender

Pegar esto en el chat:

```
Tengo el GLB de Meshy de [animal] en Canelita\blender\perros\[animal]_meshy.glb y Blender está abierto. Pásalo por Blender igual que el chihuahua, el perro negro y el pingüino: huesos de cara (párpados, boca, lengua, nariz), mejora de textura, las 19 animaciones canelita_* adaptadas a su cuerpo, movimiento de orejas, cola y pelo, repaso animación por animación y prueba en la página de animales. Dame el [animal]_canelita.glb y los datos para la web (giro del párpado y hueso de la cabeza). No subas nada.
```

Lo que hace Claude en este paso:

- Añade a la cara los huesos que Meshy no trae: párpados, boca, lengua y nariz.
- Repasa la textura (ojos, nariz, interior de la boca).
- Rehace las 19 animaciones propias con expresión en la cara: depie, sentado, quieto, decaido, dormido, alerta, sentarse, levantarse, tumbarse, despertar, vuelta, bostezo, estirar, olfatear, festejo, mareado, inquieto, sacudirse y pata.
- Añade el movimiento de orejas, cola y mechones.
- Revisa cada animación: que los bucles cierren, que no haya tirones y que no se hunda en el suelo.
- Exporta `[animal]_canelita.glb`, de unos 2 MB.

## Paso 7. Probar en la página de animales

1. Doble clic en `Documents\Canelita\prueba-animales\ver-animales.bat`.
2. Abrir `http://localhost:8790` en el navegador.
3. Elegir la mascota en la barra de arriba y mirar: que parpadee, que abra la boca al bostezar, las estrellas del mareo y las «z» al dormir sobre la cabeza, y que la sombra quede debajo.

Esta página es solo de prueba. No se publica.

## Paso 8. Pasarlo al compañero

Por cada mascota nueva hay que darle:

- `[animal]_canelita.glb`, que va en la carpeta `assets` junto al del león.
- La carita `[animal].png` para el selector.
- Dos datos que da Claude al terminar el paso 6: el giro del párpado (`lid`) y el hueso de la cabeza (`head`).

Con eso añade una línea a la tabla `MASCOTS` de la web. Las animaciones, los huesos de la cara y el tamaño son los mismos que los del león, así que no tiene que tocar nada más. Las instrucciones completas están en `LEEME-MASCOTAS.md`, dentro de `mascotas-canelita.zip`.

| Mascota | Archivo | lid | head |
| --- | --- | --- | --- |
| León | leon\_canelita.glb | 2.23 | head\_02 |
| Chihuahua | chihuahua\_canelita.glb | 1.36 | head\_03 |
| Perro negro | negro\_canelita.glb | 1.18 | head\_02 |
| Pingüino | pinguino\_canelita.glb | 0.82 | head\_02 |

## Dónde está cada cosa

- Prompts de Meshy sueltos: `Documents\Canelita\PROMPTS-MESHY.md`.
- Modelos y archivos de Blender: `Documents\Canelita\blender\perros`.
- Página de prueba: `Documents\Canelita\prueba-animales`.
- Paquete para el compañero: `Documents\Canelita\mascotas-canelita.zip`.

## Próximas mascotas

Las mascotas se agrupan en dos tipos de cuerpo, cada uno con su esqueleto. Así las animaciones y los accesorios se reaprovechan dentro de cada grupo sin rehacer a los perros a dos patas.

| Animal | Tipo de cuerpo | Por qué |
| --- | --- | --- |
| Gato | Cuatro patas | El que más gente va a querer |
| Conejo | Cuatro patas | Sentado queda natural y las orejas largas dan juego |
| Zorro | Cuatro patas | Parecido a los perros, sale rápido |
| Ajolote | Cuatro patas | Muy de moda; acuático pero con patitas |
| Tortuga | Cuatro patas | Para dormir se mete en el caparazón |
| Osito o panda | Rechoncho de pie | Mismo método que el pingüino |
| Pollito | Rechoncho de pie | Mismo método que el pingüino |
| Búho | Rechoncho de pie | Mismo método que el pingüino |
| Dinosaurio chibi | Rechoncho de pie | A los niños les encanta |

Para Meshy: los de cuatro patas van con el prompt de cuatro patas; los rechonchos, con el prompt sin rig.

### Sombreros y disfraces

- Sombreros, gafas, lazos y collares valen para todas las mascotas aunque tengan cuerpos distintos. Hace falta que cada una tenga un hueso «sombrero» encima de la cabeza, que se mueve con ella; por mascota solo se ajusta el tamaño.
- Los disfraces de cuerpo entero (camiseta, capa, traje) se ajustan a una forma concreta: hay que hacer una versión por tipo de cuerpo, es decir, dos por disfraz.
- Pendiente: añadir el hueso «sombrero» al león, el chihuahua, el perro negro y el pingüino.

### Peces

Se dejan para más adelante. Un pez no puede sentarse, tumbarse ni dar la pata, así que sus 19 animaciones habría que inventarlas de otra forma (nadar tranquilo, flotar boca arriba al dormir, dar vueltas mareado) y la web tendría que dejarlo flotando en vez de apoyado en el suelo. Para algo acuático ya, el ajolote o la tortuga sirven sin ese trabajo extra.
