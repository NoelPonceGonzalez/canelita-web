# Medidas y huesos del chihuahua (los usa libp.py y animaciones_perro.py)
CFG = dict(orejas_L=("head_06", "head_07"), orejas_R=("head_04", "head_05"), cuello="head_02", cabeza="head_03",
           cola=["tail_0%d" % i for i in range(1, 7)], puntas={"FL": "frontLeg.L_04", "FR": "frontLeg.R_04", "RL": "rearFoot.L_02", "RR": "rearFoot.R_02"},
           lomo=("spine_01", "spine_04"), trasero=("spine_01", "spine_02"), giro=0.0, cara=(-0.051, -0.34, 0.42), boca=(-0.051, -0.36, 0.36),
           tipo="pequeno", mechones=[], tumbado=0.076, fijos=(), sit_fix=(0.022, 0.047), estirar_sube=0.05)
