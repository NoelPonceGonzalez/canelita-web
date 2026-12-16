# Arranque de un trabajo del perro: contexto + utilidades.
exec(open(os.path.join(BASE, "perros", "ctx.py"), encoding="utf-8").read())
exec(open(os.path.join(PERRO, "libp.py"), encoding="utf-8").read())
