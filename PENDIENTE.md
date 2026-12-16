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
- **Accesorios de verdad.** Sombreros, gafas y collares (modelos 3D, por ejemplo con Meshy). Los cuatro animales ya
  tienen los huesos `ancla_cabeza`, `ancla_cara` y `ancla_cuello`, y la ropa de cada mascota ya se guarda en la cuenta
  (`perfiles.cuidados[mascota].ropa`). Falta: los modelos, colgarlos en la web y la tienda.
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
