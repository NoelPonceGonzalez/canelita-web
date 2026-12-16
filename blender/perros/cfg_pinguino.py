# Medidas y huesos del pingüino (los usa libp.py y animaciones_pinguino.py). Esqueleto hecho a mano: no hay clips de Meshy.
CFG = dict(orejas_L=None, orejas_R=None, cuello="head_01", cabeza="head_02", cola=["tail_01", "tail_02"],
           puntas={"RL": "foot.L", "RR": "foot.R"}, lomo=("spine_01", "spine_02"), trasero=("spine_01",), giro=0.0,
           cara=(0.0, -0.21, 0.44), boca=(0.0, -0.25, 0.405), tipo="pinguino", mechones=["mane01"], tumbado=0.0, fijos=(),
           blandos=(("flipper.R_01", "flipper.R_02"), ("flipper.L_01", "flipper.L_02")), locs=("foot.L", "foot.R"), pico=0.55, lengua=0.45)
