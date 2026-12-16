# Hojas de contactos de las 19 animaciones (cada fila, una animación en 7 instantes vista como en la web + 3 de lado).
NOMBRES = ["depie", "sentado", "quieto", "decaido", "dormido", "alerta", "sentarse", "levantarse", "tumbarse", "despertar", "vuelta", "bostezo", "estirar", "olfatear", "festejo", "mareado", "inquieto", "sacudirse", "pata"]
def fila(nm):
    a = bpy.data.actions["canelita_" + nm]; n = a.frame_range[1]
    return [at(a.name, n * k / 6.0001, CAM_WEB) for k in range(7)] + [at(a.name, n * k, CAM_LADO) for k in (0.25, 0.5, 0.75)]
for i in range(0, len(NOMBRES), 5):
    sheet("%s_anim%d.jpg" % (PREF, i // 5 + 1), [fila(nm) for nm in NOMBRES[i:i + 5]], 200)
