# Canelita: lo que queda para más adelante

Lista viva de lo que hemos decidido dejar para el futuro. Se va actualizando cada vez que aparcamos algo.
Última actualización: 16/12/2026.

## Decidido, pero para más adelante

- **Servidor siempre despierto (plan A).** Pasar el servicio de Render al tipo de instancia **Starter** (unos 7 $/mes por
  servicio): no se duerme nunca y no depende de nadie de fuera. Se cambia en el servicio → Settings → Instance Type; la
  dirección web no cambia. Mientras tanto se usa el **plan B**: Supabase (tarea programada «canelita-despertador», con
  pg_cron y pg_net) llama cada 10 minutos a `https://canelita-dgi6.onrender.com/api/despierto`. Si cambia la dirección de
  Render, hay que cambiarla también en esa tarea.
  Pegas del plan B: el plan gratis tiene 750 horas al mes por espacio de trabajo (solo cabe un servicio encendido todo el
  mes) y, si el despertador falla, esa noche no hay avisos. Al pasar al plan A, borrar la tarea:
  `select cron.unschedule('canelita-despertador');`
- **Modo familia.** Que un familiar vea la mascota y la glucosa de otro y reciba sus avisos. Antes de hacerlo, decidir:
  quién invita a quién, qué ve exactamente el familiar, si recibe los avisos y cómo se deja de compartir.
- **Pagos con Stripe.** El código de la tienda (mascotas y accesorios a 0,50 €) y Supabase ya están listos. Falta poner
  `STRIPE_SECRET_KEY` y `STRIPE_WEBHOOK_SECRET` en Render y el webhook en Stripe
  (`https://canelita-dgi6.onrender.com/api/tienda/webhook`), y hacer una compra de prueba con una cuenta normal.
- **Chihuahua en Blender.** Baja 3–4 cm por debajo del suelo en algunas posturas. La web lo corrige; lo limpio sería
  pasarle el mismo arreglo que al león (`blender/perros/leon_suelo.py`).

## Por pensar

- **Moneda del juego.** Cómo se gana aparte de pagar con dinero (racha diaria, sensor conectado, responder a un aviso…).
  Nunca por tener la glucosa «bien»: un mal día no debe sentirse como un castigo.
- **Si la comida cuesta moneda o es gratis.**
- **Minijuegos.** De momento no.
- **Normativa.** Una app que da alarmas de glucosa puede contar como producto sanitario. Mirarlo antes de cobrar o de
  publicarla en serio.
- **Avisos con Nightscout.** Ahora, con la app cerrada solo avisa con Libre y Dexcom vinculados a la cuenta.

## Más ideas

- Racha diaria y álbum de logros (pegatinas).
- La mascota crece por etapas con el tiempo, sin volver atrás.
- Resumen del día contado por la mascota (tiempo en rango), sin juzgar.
- Tutorial de bienvenida la primera vez.
- Decorado y color de fondo.
- **Primera tanda, en marcha (17 dic):** ajolote, pulpo, tiburón y T-rex. Los cuatro se piden a Meshy solo como modelo
  (prompts en la guía «Cómo hacer una mascota», sección «Primera tanda»); huesos y animaciones propias en Blender (nadar,
  flotar, menear cola, branquias o tentáculos). El tiburón y el pulpo van flotando, sin apoyarse en el suelo.
- Más mascotas: gatos, conejo, zorro, tortuga (cuatro patas); osito, panda (por separado), pollito, búho (rechonchos).
  - Los gatos son los 3–4 gatos de Blanca, una amiga: uno por gato, a partir de sus fotos.
- **Siguientes animales (pedidos, 17 dic):** mono, delfín, unicornio, grifo y pulpo.
  - El mono es bípedo: rig «Humanoide», como el pingüino.
  - El delfín y el pulpo no tienen patas: no pueden sentarse ni andar como los demás. Les harán falta animaciones propias
    (nadar, flotar, dar saltitos en el agua, mover los tentáculos) y quizá su propio sitio en el cuello para los accesorios.
  - El unicornio y el grifo traen cuerno y alas propios: habrá que ocultar los accesorios que choquen con ellos
    (cuerno de unicornio, gorros altos, alas de ángel y de murciélago).
  - Cada uno, al terminarlo en Blender, pasa por el ajuste de accesorios (`blender/ajuste`). Hasta entonces la web no le
    ofrece accesorios.
- **Animales prehistóricos:** dinosaurio rex bebé, triceratops, estegosaurio, diplodocus, pterodáctilo, mamut, tigre dientes de sable, dodo.
- **Animales de fantasía:** dragón, unicornio, grifo, fénix, kitsune (zorro de nueve colas), pegaso, yeti, monstruo del lago, slime. Podrían tener accesorios propios (alas, cuernos) y salir como colección especial.
  Peces y animales sin patas, más adelante.

## Accesorios bloqueados (16 dic)

- Hay 54 accesorios (27 de cabeza, 12 de cara, 15 de cuello). Admin y legacy los tienen todos; el resto puede probárselos, pero no se guardan hasta comprarlos.
- Para liberar alguno sin tienda: añadir su nombre (por ejemplo `'cabeza_lazo'`) a `WEAR_FREE` en `cliente/index.html`.
- Párpados: las animaciones dejan el párpado medio bajado; la web lo corrige al vuelo (`lidFix`, valor `calm` de cada mascota). Si se rehacen las animaciones en Blender, bajar `CALM` y quitar esa corrección.
- `arrancar.bat` arranca el servidor en local y lo reinicia solo al cambiar el código o el `.env` (con Node 20 o superior).

## Colocación de los accesorios (16 dic, tarde)

- Cada mascota tiene su ajuste por sitio en `WEAR_FIT` (tamaño, posición, inclinación y `R`, el radio de la cabeza) y cada accesorio puede tener el suyo en `WEAR_ITEM` (`lado` para ir a un lado de la cabeza, como el lazo y la flor; `k`, `o`, `g`, `giro`; y `pet` para una mascota concreta).
- Revisados de cerca sentados (y el cuello también de pie). Falta mirarlos en el resto de animaciones (tumbado, estirarse, vuelta).
- Las gafas de sol casi no se distinguen sobre el perro negro (negro sobre negro): si molesta, darles montura de color.
- El probador es un carrusel como el de mascotas: el accesorio que queda en el centro es el que se pone.

## Tienda de accesorios (16 dic, tarde)

- Admin y legacy tienen todos los accesorios. Los demás los desbloquean de uno en uno según su categoría (17 dic): básico 0,50 €, animado 1 € y especial 2 € (`ACC_ANIMADO`, `ACC_ESPECIAL` y `ACC_PRECIOS` en `servidor/server.mjs`; 0,50 € es el mínimo que deja cobrar Stripe). Sin desbloquear se los pueden probar, pero no se guardan.
- El servidor ya no guarda accesorios que la cuenta no tenga.
- Supabase ya está preparado (16 dic). Solo falta activar Stripe (ver arriba).
- Cuenta con la comisión de Stripe: de cada 0,50 € se queda aproximadamente la mitad. Si no compensa, vender lotes o usar una moneda del juego.
- La lista de accesorios está repetida en la web (`WEAR`) y en el servidor (`ACCESORIOS`): al añadir uno hay que ponerlo en los dos sitios.

## Accesorios con movimiento (16 dic, noche)

- Ya hay 74 accesorios. Los nuevos: crestas de dino, cuernos de dragón, antenas de alien, magdalena con vela, gorro de tiburón, arcoíris, cresta punk, nubecita con lluvia, corona de flores, cuernitos; gafas 2027, visor, buceo, bigote; alas de ángel, alas de murciélago, capa, flotador de patito, luces de Navidad y collar de pinchos.
- Las piezas que se mueven son piezas hijas en Blender (`p.hijo("tipo", pivote)` en `accesorios.py`): gira, muelle, cuelga, aletea, flota, brilla, llama, barre y gota. La web las anima en `wearAnimate` (`cliente/index.html`). Lo demás va quieto.
- Todos revisados en las 4 mascotas sentadas, y en movimiento (vuelta, festejo, olfatear, estirarse, sacudirse, mareado, bostezo) con varias combinaciones.
- En el león, las alas y la capa se ven menos de frente porque la melena las tapa; desde atrás se ven enteras.

## Ajuste fino de los accesorios (16 dic, noche)

- Revisados los 74 en las 4 mascotas de frente y de tres cuartos. Cambios: las gafas se curvan hacia atrás por los lados (se pegan a la cara); en los perros, los sombreros de ala ancha van más pequeños para no atravesar las orejas; en el pingüino, los collares son más anchos para no hundirse en el cuerpo; alas y capa más pegadas a la espalda; la capa cae hacia el suelo (tipo «tela»).
- En el perro negro, las gafas negras pasan a montura plateada y el parche a granate, para que se vean.
- Sigue sin ser perfecto en vistas muy de lado (en la vuelta): alguna gafa puede rozar la mejilla del perro negro.
- Comer y cariño ya están para todos los usuarios.

## Mascotas hechas con Meshy de pago: qué hacer al montarlas en Blender (17 dic)

- Meshy (cuenta martinezponce.contact, de pago) hace solo la figura: forma y textura, sin esqueleto. Se generan por lotes y se descargan todas al final con nombre `[animal]_pro.glb` (Descargas → carpeta `nuevosMeshy`).
- **Los 4 rehechos** (león, chihuahua, perro negro y pingüino): a cada malla nueva se le pasa el esqueleto, las 19 animaciones, los párpados y los anclajes del modelo antiguo (transferir pesos), para no perder nada ni el ajuste de los accesorios.
  - León: hocico a crema cálido (sale gris), quitar o suavizar las líneas blancas de los ojos y las cejas, redondear el mechón en pico de la frente.
  - Perro negro: negro carbón con brillos grises suaves en vez de negro puro; resaltar o repintar ojos marrones y nariz.
  - Cuando estén los 4 sustituidos, quitar el aviso «Mascotas 3D creadas con Meshy AI (CC BY 4.0)» de la web (lo hecho con plan de pago es privado; no publicar nada en la comunidad de Meshy).
- **Animación del pelo y partes blandas**, como la melena del león (huesos propios que se mueven al andar o sacudirse): crin y cola del unicornio, branquias del ajolote, tentáculos del pulpo, orejas del conejo, cola del zorro, alas del grifo y del dragón (aleteo), aletas del tiburón y del delfín. Cada animal, con todas sus animaciones (sentado, contento, mareado, dormido…).
- **Cara viva en todos**, como ahora: párpados que parpadean y se cierran al dormir (huesos `lid`/`lidTilt` y su ajuste `lid`/`calm` en `MASCOTS`), boca que se abre (bostezo, festejo), orejas y cola que reaccionan. En los rehechos se reaprovechan; en los nuevos se crean (en el pulpo, tiburón y delfín, sin orejas: aletas o tentáculos).
- **Cambiar el color de una parte entera** sin perder dibujos ni sombras (p. ej. el caparazón de la tortuga de marrón a azul, la crin del unicornio).
- Idea para vender: **versiones de color** de un mismo animal (tortuga azul, zorro ártico blanco…), como extra igual que los accesorios.
- Lotes de Meshy (5 a 14, unos 40 animales más: fantasía, prehistóricos, comunes, acuáticos y los gatos de Blanca): lista, criterio del mínimo de animaciones y prompts en la guía «Cómo hacer una mascota», sección «Todos los lotes de Meshy».

## Acuáticos sin suelo: las mismas 19 animaciones, a su estilo (17 dic)

Pulpo, tiburón, delfín, foca, ballena y monstruo del lago no se apoyan en el suelo (el slime sí: va por el suelo dando botes, con variantes propias pero sin flotar). En la app NO se ve agua: flotan en el aire sobre el mismo fondo de siempre, sin suelo ni sombra de suelo. Tienen que tener las mismas 19 animaciones que el resto (la app pide cada una en su momento), pero cada una como la haría ese animal:

| Animación de siempre | Variante acuática |
| --- | --- |
| Sentado (reposo) | Flotar tranquilo en el sitio, subiendo y bajando un poco |
| De pie | Nadar suave sin avanzar, moviendo cola o aletas |
| Sentarse / levantarse / tumbarse / despertar (transiciones) | Bajar o subir despacio flotando, girarse a ponerse de lado o boca arriba |
| Dormido | Flotar boca arriba (o de lado) con los ojos cerrados, meciéndose |
| Bostezo | Bostezo con la boca bien abierta, aletas que se estiran |
| Estirarse | Estirar aletas, cola o tentáculos a la vez |
| Olfatear | Mirar a los lados moviendo el morro, acercarse a algo |
| Sacudirse | Sacudida rápida de cola o de cuerpo |
| Festejo | Salto hacia arriba con voltereta |
| Alerta | Parar en seco y levantar la cabeza |
| Inquieto | Nadar en círculos cortos |
| Mareado | Girar en espiral con las estrellas |
| Decaído | Hundirse un poco, aletas o tentáculos caídos |
| Quieto | Flotar casi sin moverse |
| Vuelta | Voltereta en el aire |
| Dar la pata | Saludar con una aleta o un tentáculo |

- Mismos nombres de clip (`canelita_sentado`, `canelita_dormido`…) para que la web no cambie su lógica: solo cambia cómo se ve.
- En la web: estos animales flotan en el aire, sin agua, sin suelo y sin sombra de suelo, con un leve vaivén siempre, y los accesorios de cuello se ajustan a su cuerpo (sin cuello).

## Accesorios con Meshy (idea, 17 dic; después de montar los animales)

- Gorros, gafas y collares sencillos siguen hechos en Blender (`accesorios.py`): ligeros, con piezas que se mueven y ajuste automático.
- Prueba: 3 o 4 accesorios «especiales» hechos en Meshy (coronas, cascos, sombreros con forma, mochilas) para ver si dan un toque extra. En Meshy: generarlos solos, fondo blanco, low poly, colores lisos estilo vinilo. En Blender: aligerarlos, centrarlos en su anclaje, separar las piezas que se mueven. Compararlos con los de Blender lado a lado y ver cuánto pesan (si pesan mucho, la web los carga uno a uno al probarlos).
- Lo más importante, venga de donde venga: cómo se aplica a cada animal. Todo accesorio pasa el ajuste de `blender/ajuste` (gorro apoyado, collar al cuello real, colgantes y alas sin meterse) y se revisa en varias posturas (sentado, de pie, tumbado, festejo) sin traspasar el cuerpo. Si no lo pasa en un animal, no se le ofrece a ese animal.
- Ropa de cuerpo entero (camiseta, chaleco, disfraz): hecha a partir de la piel de cada animal en Blender (copiar el tronco, engordarlo un poco), con su mismo esqueleto: así encaja a medida y no traspasa en ninguna animación.
- Lista por animal de los accesorios que no tienen sentido (cuerno en el unicornio, alas en grifo y dragón, gorros altos en el triceratops…): el probador no se los ofrece.
- **Regla (17 dic):** cada accesorio se ajusta primero a cada animal en Blender (talla, altura, giro, versión aro para los sin cuello). Solo si aun así no queda bien, se marca en `WEAR_NO` como no apto.
- **Ya hecho (17 dic):** `WEAR_NO` en `cliente/index.html` (por mascota, «sitio_accesorio»). El accesorio sale gris con señal de prohibido; al elegirlo, la mascota se ve borrosa con «Este accesorio no es apto para [nombre]. Lo sentimos…», no se le pone y no se puede comprar desde ella. Hoy está vacío: se rellena al montar cada animal nuevo.
- **Nunca vender algo que no se pueda poner** (las compras son por cuenta, no por mascota):
  - Primero se intenta que todo accesorio valga para casi todos los animales: excluir es el último recurso y solo donde no tiene sentido (el cuerno en el unicornio).
  - En el probador, cada accesorio dice a qué mascotas le queda («Le queda a: …»). Si a la mascota elegida no le queda, se puede ver en otra pero no se compra desde ahí.
  - El botón de comprar solo sale si le queda al menos a una mascota que la cuenta ya tenga desbloqueada. Si no, «Todavía no le queda a ninguna de tus mascotas» y no se cobra.
  - El servidor lo comprueba también al comprar (la lista de compatibilidad vive en el servidor, como los precios).
  - Si en el futuro se quitara un accesorio a un animal, quien lo compró lo sigue pudiendo usar en otro; si no le queda a ninguno de los suyos, se le devuelve.
