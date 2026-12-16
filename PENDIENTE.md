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
- **Cuidado para todos.** Energía, cariño, comer y mimos están solo para legacy. Abrirlo al resto cuando esté probado.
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
- Más mascotas: gato, conejo, zorro, ajolote, tortuga (cuatro patas); osito, pollito, búho, dinosaurio (rechonchos).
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

- Admin y legacy tienen todos los accesorios. Los demás los desbloquean de uno en uno por 0,50 € (precio en `ACC_PRECIO`, `servidor/server.mjs`; es el mínimo que deja cobrar Stripe). Sin desbloquear se los pueden probar, pero no se guardan.
- El servidor ya no guarda accesorios que la cuenta no tenga.
- Supabase ya está preparado (16 dic). Solo falta activar Stripe (ver arriba).
- Cuenta con la comisión de Stripe: de cada 0,50 € se queda aproximadamente la mitad. Si no compensa, vender lotes o usar una moneda del juego.
- La lista de accesorios está repetida en la web (`WEAR`) y en el servidor (`ACCESORIOS`): al añadir uno hay que ponerlo en los dos sitios.
