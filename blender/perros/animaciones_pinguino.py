# Las 19 animaciones de Canelita para el pingüino, hechas desde cero (no hay clips de Meshy que sirvan para un ave de pie).
# Mismos nombres y mismas posturas que el león y los perros; cambia el cuerpo: anadea, aletea, se sienta sobre la cola
# y para dormir se acurruca. Lo cargan los trabajos después de ini.py.
# Cara: lids(grados) párpado (0 abierto, ~30 relajado, 128 cerrado), tilt(+ceño / -pena), mouth(o, s, t) con o de -1 (pico
# cerrado) a 1 (muy abierto) y t la lengua.
s2 = lambda u, k=1, ph=0: math.sin(TAU * k * u + ph)
def flick(u, at, w=0.1): return bump((u - at) / w, 0.4, 0.6)
TILT0 = -6                                            # el borde del párpado, recto, ya parece un ceño: se inclina un poco hacia «dulce» de base
def face(l=30, t=0, m=-1.0, s=0.0, np_=0.0, ny=0.0, r=None, tg=0.0): lids(max(0.0, l), None if r is None else max(0.0, r)); tilt(t + TILT0); mouth(m, s, tg); nose(np_, ny)
CALM = 6                                              # ojos grandes y redondos: con el párpado más bajado parecía enfadado
BODYYAW, HEADYAW = -0.42, 0.24                        # cuerpo de tres cuartos, como las otras mascotas; la cara mira al frente
rest = {pb.name: Matrix.Identity(4) for pb in PB}
set_pose(rest); FOOT0 = {n: PB[n].matrix.copy() for n in ("foot.L", "foot.R")}
def frame(n): return (PB[n].matrix.to_3x3() @ arm.data.bones[n].matrix_local.to_3x3().inverted()).normalized()
KEYS = ("drop", "lean", "roll", "yaw", "chest", "hp", "hy", "hr", "aL", "aR", "fL", "fR", "a2L", "a2R", "tup", "tside", "fp", "ff", "liftL", "liftR", "fpL", "fpR", "fyaw", "fs", "fx")
def P_(**k): return {**{x: 0.0 for x in KEYS}, **k}
def mix(A, B, t): return {x: A[x] + (B[x] - A[x]) * t for x in KEYS}
def add(A, **k): B = dict(A); [B.__setitem__(x, B[x] + v) for x, v in k.items()]; return B
STAND = P_(aL=0.12, aR=0.12)
# sentado sobre el culete, con las patas hacia delante y las plantas mirando al frente (puntas arriba y un poco abiertas)
SIT = P_(drop=0.048, lean=-0.10, chest=0.05, hp=0.05, aL=0.14, aR=0.14, fL=-0.05, fR=-0.05, tup=0.6, fp=1.35, ff=0.068, fs=0.35, fx=0.020, liftL=0.018, liftR=0.018)
LIE = P_(drop=0.050, lean=0.10, chest=0.06, hp=0.32, hr=0.12, aL=-0.04, aR=-0.04, fL=0.25, fR=0.25, tup=0.25, fp=0.12, ff=-0.005)
def pose(P):
    set_pose(rest)
    pv = Vector((0, -0.11, 0.03)) if P["lean"] > 0 else Vector((0, 0.09, 0.03))
    delta("spine_01", rots=[(X, P["lean"]), (Y, P["roll"])], pivot=pv)
    delta("spine_01", loc=(0, 0, -P["drop"]), rots=[(Z, BODYYAW + P["yaw"])], pivot=PIVOTE)
    b1 = frame("spine_01"); delta("spine_02", rots=[(b1 @ X, P["chest"])]); delta("tail_01", rots=[(b1 @ X, P["tup"]), (b1 @ Z, P["tside"])])
    b2 = frame("spine_02"); hy = P["hy"] + HEADYAW
    delta("head_01", rots=[(b2 @ X, 0.4 * P["hp"]), (b2 @ Z, 0.4 * hy), (b2 @ Y, 0.4 * P["hr"])])
    b3 = frame("head_01"); delta("head_02", rots=[(b3 @ X, 0.6 * P["hp"]), (b3 @ Z, 0.6 * hy), (b3 @ Y, 0.6 * P["hr"])])
    delta("flipper.L_01", rots=[(b2 @ Y, -P["aL"]), (b2 @ X, P["fL"])]); delta("flipper.R_01", rots=[(b2 @ Y, P["aR"]), (b2 @ X, P["fR"])])
    f2 = frame("flipper.L_01"); delta("flipper.L_02", rots=[(f2 @ Y, -P["a2L"])]); f2 = frame("flipper.R_01"); delta("flipper.R_02", rots=[(f2 @ Y, P["a2R"])])
    Ry = Matrix.Translation(PIVOTE) @ Matrix.Rotation(BODYYAW + P["yaw"] + P["fyaw"], 4, "Z") @ Matrix.Translation(-PIVOTE)
    for n, sd in (("foot.L", "L"), ("foot.R", "R")):
        M0 = FOOT0[n]; heel = M0.translation.copy(); pit = P["fp"] + P["fp" + sd]; sg = 1 if heel.x > 0 else -1      # fs: puntas hacia fuera; fx: pies más separados
        M = Matrix.Translation(heel) @ Matrix.Rotation(sg * P["fs"], 4, "Z") @ Matrix.Rotation(-pit, 4, "X") @ Matrix.Translation(-heel) @ M0
        PB[n].matrix = Ry @ Matrix.Translation(Vector((sg * P["fx"], -P["ff"], P["lift" + sd]))) @ M
    upd()

# ---------- posturas en reposo ----------
def depie(f, u):                                      # contento: da saltitos en el sitio y aletea, pía con el pico
    b = max(0.0, s2(u, 4)); P = add(STAND, drop=-0.010 * b, aL=0.20 * b + 0.06 * s2(u, 8), aR=0.20 * b + 0.06 * s2(u, 8, 1), hr=0.07 * s2(u, 2), hy=0.10 * s2(u),
                                     tside=0.30 * s2(u, 4), chest=-0.03 * b, liftL=0.008 * b, liftR=0.008 * b)
    pose(P); face(l=CALM - 6 + 4 * s2(u), m=-1 + 0.45 * flick(u, 0.3, 0.06) + 0.45 * flick(u, 0.42, 0.06) + 0.55 * flick(u, 0.78, 0.08), tg=0.3 * flick(u, 0.78, 0.08))
make("canelita_depie", 76, depie, loop=True)
def sentado(f, u):                                    # tranquilo, mira a los lados, pía una vez y mueve las patas
    k = flick(u, 0.5, 0.16); P = add(SIT, hy=0.26 * s2(u), hr=0.12 * s2(u, 1, 1.0), hp=0.03 * s2(u, 2), aL=0.08 * flick(u, 0.5, 0.2), aR=0.08 * flick(u, 0.5, 0.2),
                                     fpL=0.10 * flick(u, 0.2, 0.06), fpR=0.10 * flick(u, 0.27, 0.06), chest=0.01 * s2(u, 3))
    pose(P); face(l=CALM + 4 * s2(u, 1, 0.6) - 18 * flick(u, 0.30, 0.16), m=-1 + 0.7 * k, tg=0.3 * k)
make("canelita_sentado", 96, sentado, loop=True)
def quieto(f, u):                                     # quieto y atento (muy alta, muy baja o sin valor): sin ceño, que en el pingüino parecía enfado
    pose(add(SIT, chest=0.012 * s2(u, 2), hp=-0.02 + 0.01 * s2(u, 2), aL=-0.10, aR=-0.10)); face(l=16 + 3 * s2(u), t=-3, m=-1)
make("canelita_quieto", 96, quieto, loop=True)
def decaido(f, u):                                    # triste: cabeza gacha, aletas colgando hacia delante, ceño de pena
    pose(add(SIT, hp=0.30 + 0.03 * s2(u), hr=0.08, drop=0.006 + 0.003 * s2(u, 2), aL=-0.10, aR=-0.10, fL=-0.25, fR=-0.25, tup=-0.25)); face(l=62 + 3 * s2(u), t=-18, m=-1)
make("canelita_decaido", 96, decaido, loop=True)
def dormido(f, u):                                    # acurrucado, respira despacio
    pose(add(LIE, chest=0.025 * s2(u, 2), drop=0.002 * s2(u, 2), hp=0.015 * s2(u, 2), aL=0.02 * s2(u, 2), aR=0.02 * s2(u, 2))); face(l=LID_CLOSED, m=-1)
make("canelita_dormido", 96, dormido, loop=True)
def alerta(f, u):                                     # muy tieso, aletas abiertas hacia atrás, mira a un lado y a otro
    s = s2(u); look_ = math.copysign(abs(s) ** 0.35, s)
    pose(add(STAND, drop=-0.008, chest=-0.06, hy=0.34 * look_, hp=-0.06, aL=0.30, aR=0.30, fL=0.30, fR=0.30, tup=0.15)); face(l=0, m=-1)
make("canelita_alerta", 72, alerta, loop=True)

# ---------- cambios de postura ----------
def sentarse(f, u):
    e = ease(u / 0.8); k = bump(u, 0.25, 0.65); plop = bump((u - 0.72) / 0.28, 0.35, 0.5)      # se deja caer: las patas salen hacia delante por el aire y el cuerpo rebota un poco al llegar
    pose(add(mix(STAND, SIT, e), drop=0.006 * plop, liftL=0.022 * k, liftR=0.022 * k, lean=-0.06 * k, chest=0.03 * plop, aL=0.30 * k, aR=0.30 * k, tup=-0.2 * k)); face(l=CALM - 6 * k, m=-1 + 0.5 * plop)
make("canelita_sentarse", 36, sentarse)
def levantarse(f, u):
    e = ease((u - 0.1) / 0.8); k = bump(u, 0.25, 0.6)                                             # se echa hacia delante, recoge las patas por el aire y se pone de pie
    pose(add(mix(SIT, STAND, e), lean=0.12 * k, liftL=0.020 * k, liftR=0.020 * k, aL=0.35 * k, aR=0.35 * k)); face(l=CALM - 8 * bump(u), m=-1)
make("canelita_levantarse", 32, levantarse)
def tumbarse(f, u):
    e = ease(u / 0.9); pose(mix(STAND, LIE, e)); face(l=CALM + (LID_CLOSED * 0.75 - CALM) * ease((u - 0.3) / 0.7), m=-1)
make("canelita_tumbarse", 44, tumbarse)
def despertar(f, u):
    e = ease((u - 0.15) / 0.85); w = 1 - ease(u / 0.45); st = bump(u, 0.3, 0.6)
    pose(add(mix(LIE, STAND, e), aL=0.7 * st, aR=0.7 * st, fL=-0.2 * st, fR=-0.2 * st, chest=-0.05 * st))
    face(l=CALM + (LID_CLOSED * 0.7 - CALM) * w, m=-1 + 0.9 * bump(u, 0.3, 0.6), tg=0.3 * bump(u, 0.3, 0.6))
make("canelita_despertar", 44, despertar)

# ---------- vuelta: anadeando, pasitos cortos alternando las patas ----------
NSTEP = 6
def vuelta(f, u):
    E = u - math.sin(TAU * u) / TAU; k = ease(u / 0.1) * ease((1 - u) / 0.1); w = s2(u, NSTEP / 2)
    P = add(STAND, yaw=TAU * E, roll=0.11 * w * k, hr=-0.08 * w * k, aL=0.38 * k + 0.08 * max(0, -w), aR=0.38 * k + 0.08 * max(0, w),
            liftL=0.020 * max(0, w) * k, liftR=0.020 * max(0, -w) * k, fpL=0.15 * max(0, w) * k, fpR=0.15 * max(0, -w) * k, tside=-0.25 * w * k, drop=0.004 * abs(w) * k)
    pose(P); face(l=CALM - 5, m=-1 + 0.4 * flick(u, 0.5, 0.15))
make("canelita_vuelta", 60, vuelta)

# ---------- gestos ----------
def bostezo(f, u):
    e = bump(u, 0.32, 0.68); pose(add(SIT, hp=-0.25 * e, hr=0.05 * e, chest=-0.05 * e, aL=0.65 * e, aR=0.65 * e, fL=0.15 * e, fR=0.15 * e))
    face(l=CALM + (LID_CLOSED - CALM) * ease((e - 0.2) / 0.5), m=-1 + 2.5 * e, tg=0.5 * e)
make("canelita_bostezo", 64, bostezo)
def estirar(f, u):
    e = bump((u - 0.15) / 0.7, 0.35, 0.65)
    pose(add(STAND, drop=-0.012 * e, chest=-0.12 * e, hp=-0.22 * e, aL=1.05 * e, aR=1.05 * e, fL=0.45 * e, fR=0.45 * e, a2L=0.25 * e, a2R=0.25 * e, tup=0.3 * e, fp=-0.15 * e))
    face(l=CALM + (LID_CLOSED - CALM) * e, m=-1 + 1.0 * e, tg=0.25 * e)
make("canelita_estirar", 88, estirar)
def olfatear(f, u):                                   # se inclina y picotea el suelo dos veces, y vuelve
    k = ease(u / 0.18) * ease((1 - u) / 0.2); pk = flick(u, 0.42, 0.07) + flick(u, 0.62, 0.07)
    pose(add(STAND, lean=0.22 * k, hp=(0.30 + 0.18 * pk) * k, fL=-0.30 * k, fR=-0.30 * k, aL=0.12 * k, aR=0.12 * k, tup=0.35 * k))
    face(l=CALM - 4, m=-1 + 0.6 * pk)
make("canelita_olfatear", 76, olfatear)
def festejo(f, u):                                    # dos saltos aleteando con el pico abierto
    h = (u * 2) % 1
    crouch = math.sin(math.pi * h / 0.25) if h < 0.25 else (math.sin(math.pi * (h - 0.82) / 0.18) * 0.6 if h > 0.82 else 0)
    air = math.sin(math.pi * (h - 0.25) / 0.57) if 0.25 <= h <= 0.82 else 0; fl = abs(math.sin(TAU * 3 * u))
    pose(add(STAND, drop=-0.09 * air + 0.018 * crouch, liftL=0.09 * air, liftR=0.09 * air, fp=-0.25 * air, chest=0.06 * crouch - 0.05 * air,
             aL=0.35 + 0.75 * fl * (0.3 + 0.7 * air), aR=0.35 + 0.75 * fl * (0.3 + 0.7 * air), hp=0.05 * crouch - 0.06 * air, yaw=0.10 * s2(u), tup=0.3 * air))
    face(l=(CALM - 5) * (1 - air), m=-1 + 1.6 * air + 0.3 * (1 - air), tg=0.5 * air)
make("canelita_festejo", 46, festejo, loop=True)

# ---------- con las patas apoyadas ----------
def mareado(f, u):                                    # se tambalea en círculo, un ojo más caído que el otro, pico flojo
    pose(add(STAND, roll=0.08 * s2(u), lean=0.04 * math.cos(TAU * u), hr=0.20 * s2(u, 1, -0.9), hp=0.10 + 0.08 * math.cos(TAU * u - 0.9), hy=0.12 * s2(u),
             aL=0.30 + 0.10 * s2(u, 1, 0.5), aR=0.30 - 0.10 * s2(u, 1, 0.5), fL=0.15, fR=0.15, tside=0.15 * s2(u), liftL=0.004 * max(0, s2(u)), liftR=0.004 * max(0, -s2(u))))
    face(l=72 + 6 * s2(u, 2), r=58 - 6 * s2(u, 2), t=-10, m=-0.55 + 0.2 * s2(u, 2), tg=0.7)
make("canelita_mareado", 96, mareado, loop=True)
def inquieto(f, u):                                   # nervioso: patalea en el sitio y sacude las aletas, con los ojos muy abiertos (preocupado, no enfadado)
    w = s2(u, 3)
    pose(add(STAND, roll=0.05 * w, liftL=0.016 * max(0, w), liftR=0.016 * max(0, -w), fpL=0.12 * max(0, w), fpR=0.12 * max(0, -w), hy=0.28 * s2(u), hr=0.06 * s2(u, 2),
             aL=0.15 + 0.12 * abs(s2(u, 6)), aR=0.15 + 0.12 * abs(s2(u, 6, 0.5)), tside=0.3 * s2(u, 6)))
    face(l=4, t=-5, m=-1 + 0.35 * abs(s2(u, 3)))
make("canelita_inquieto", 60, inquieto, loop=True)
def sacudirse(f, u):
    e = bump(u, 0.18, 0.78); ph = f * TAU * 5.6 / 24
    pose(add(STAND, roll=0.07 * e * math.sin(ph), hr=-0.28 * e * math.sin(ph + 0.7), hp=0.06 * e, aL=0.35 * e + 0.25 * e * abs(math.sin(ph + 1.0)),
             aR=0.35 * e + 0.25 * e * abs(math.sin(ph + 1.0)), tside=0.45 * e * math.sin(ph + 1.4), chest=0.03 * e * math.sin(ph * 2)))
    face(l=CALM + (LID_CLOSED - CALM) * ease(e / 0.6), m=-1)
make("canelita_sacudirse", 44, sacudirse)
def pata(f, u):                                       # sentado, saluda levantando la aleta que queda hacia la cámara y moviéndola de lado a lado
    e = ease(u / 0.2) * ease((1 - u) / 0.22); w = math.sin(f * 0.8) * e
    pose(add(SIT, aL=1.10 * e + 0.22 * w, fL=0.10 * e, a2L=0.12 * e + 0.30 * w, hr=0.14 * e, hy=0.05 * e, roll=-0.04 * e, aR=0.06 * e))
    face(l=CALM - 12 * e, m=-1 + 0.9 * e, tg=0.3 * e)
make("canelita_pata", 66, pata)
pose(STAND); face(l=0)
