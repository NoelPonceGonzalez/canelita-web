# Medidas y huesos del perro negro (los usa libp.py y animaciones_perro.py)
# giro: Meshy lo dejó mirando recto; se gira el cuerpo en diagonal y la cabeza sigue mirando al frente, como el león y el chihuahua.
CFG = dict(orejas_L=("spine.L_01", "spine.L_02"), orejas_R=("spine.R_01", "spine.R_02"), cuello="head_01", cabeza="head_02",
           cola=["tail_0%d" % i for i in range(1, 5)], puntas={"FL": "frontLeg.L_04", "FR": "frontLeg.R_04", "RL": "rearFoot.L_01", "RR": "rearFoot.R_01"},
           lomo=("spine_01", "spine_03"), trasero=("spine_01",), giro=-0.55, cara=(-0.001, -0.27, 0.44), boca=(-0.001, -0.33, 0.325),
           tipo="mediano", mechones=["mane01", "mane02", "mane03"], tumbado=0.074, sit_fix=(0.012, 0.045), estirar_sube=0.035,
           fijos=("head_03", "head_04"))      # huesos del hocico que Meshy mueve en sus clips: se dejan quietos, la boca la abre mouthLow
