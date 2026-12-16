# Todas las animaciones de Canelita, hechas a medida para este león. Lo cargan los trabajos después de lib.py.
# Cara: lids(grados) párpado superior (0 abierto del todo, ~45 relajado, 128 cerrado), tilt(+ceño / -pena),
#       mouth(o, s) con o de -1 (cerrada) a 1 (muy abierta) y s las comisuras, nose(p, y) la nariz.
STAND, SIT, LIE, OVER, WALK = "dog_yaoweiba", "fox_mon_xiaohuli_01_sit", "rabbit_ANIM_Rabbit_IdleLieDown", "dog_dog_over", "dog_walk"
STRETCH, SNIFF = "fox_mon_xiaohuli_01_idle1", "cat_idle2"
flen = lambda a: bpy.data.actions[a].frame_range[1] - bpy.data.actions[a].frame_range[0]
st0, sit0, lie0 = sample(STAND, 0), sample(SIT, 0), sample(LIE, 0)
s2 = lambda u, k=1, ph=0: math.sin(TAU * k * u + ph)
LOW = {"FL": 2, "FR": 2, "RL": 3, "RR": 3}           # IK solo en la parte baja de las patas: el tronco no se deforma
def head(pitch=0, yaw=0, roll=0): delta("head_01", rots=[(X, pitch), (Z, yaw), (Y, roll)])
def body(loc=(0, 0, 0), pitch=0, roll=0, yaw=0, pivot=None): delta("spine_01", loc=loc, rots=[(S, pitch), (F, roll), (Z, yaw)], pivot=pivot)
def tail(up=0, side=0): delta("tail_01", rots=[(S, up), (Z, side)])
def flick(u, at, w=0.1): return bump((u - at) / w, 0.4, 0.6)
def face(l=45, t=0, m=0.0, s=0.0, np_=0.0, ny=0.0, r=None): lids(l, r); tilt(t); mouth(m, s); nose(np_, ny)
CALM = 50                                             # párpado relajado: ya no va con los ojos abiertos del todo

# ---------- posturas en reposo ----------
ik_setup({})
def depie(f, u):                                      # contento, moviendo la cola y jadeando
    set_pose(loop(STAND, u * 2 * flen(STAND)))
    face(l=CALM - 3 + 4 * s2(u), m=0.30 + 0.30 * s2(u, 8), s=0.7, np_=0.03 * s2(u, 8))
    head(yaw=0.12 * s2(u), roll=0.05 * s2(u, 2)); ears(-0.16 * flick(u, 0.55))
make("canelita_depie", 76, depie, loop=True)
def sentado(f, u):                                    # tranquilo: boca casi cerrada, la abre un momento, mueve la nariz
    set_pose(loop(SIT, u * 3 * flen(SIT))); k = flick(u, 0.5, 0.22)
    face(l=CALM + 4 * s2(u, 1, 0.6) - 22 * flick(u, 0.30, 0.16), m=-0.75 + 0.95 * k, s=0.6, np_=0.07 * flick(u, 0.12, 0.05) + 0.07 * flick(u, 0.19, 0.05), ny=0.05 * flick(u, 0.78, 0.08))
    head(yaw=0.22 * s2(u), roll=0.08 * s2(u, 1, 1.0), pitch=0.03 * s2(u, 2)); ears(-0.18 * flick(u, 0.3) - 0.12 * flick(u, 0.72))
make("canelita_sentado", 96, sentado, loop=True)
def quieto(f, u):                                     # serio y quieto (muy alta, muy baja o sin valor)
    set_pose(sit0); face(l=50, t=7, m=-1, s=-0.35)
    body(loc=Z * 0.0025 * s2(u, 2)); head(pitch=-0.03 + 0.01 * s2(u, 2)); ears(-0.10)
make("canelita_quieto", 96, quieto, loop=True)
def decaido(f, u):                                    # triste: párpados caídos hacia fuera y boca hacia abajo
    set_pose(loop(SIT, u * flen(SIT))); face(l=62 + 3 * s2(u), t=-18, m=-1, s=-1)
    body(loc=-Z * 0.006 + Z * 0.003 * s2(u, 2)); head(pitch=0.30 + 0.03 * s2(u), roll=0.08); ears(0.36); tail(up=-0.3)
make("canelita_decaido", 96, decaido, loop=True)
def dormido(f, u):
    set_pose(loop(LIE, u * flen(LIE))); face(l=LID_CLOSED, m=-1 + 0.3 * max(0, s2(u, 2)), s=0.4)
    delta("spine_02", rots=[(S, 0.02 * s2(u, 2))]); head(pitch=0.30 + 0.015 * s2(u, 2), roll=0.12); ears(0.30)
make("canelita_dormido", 96, dormido, loop=True)
def alerta(f, u):                                     # tieso, ojos muy abiertos, orejas de punta, olisqueando
    s = s2(u); look_ = math.copysign(abs(s) ** 0.35, s)
    set_pose(loop(STAND, u * flen(STAND))); face(l=0, m=-0.9, s=0, np_=0.07 * s2(u, 6))
    body(loc=Z * 0.010 + F * 0.006); head(pitch=-0.07, yaw=0.30 * look_); ears(-0.24 + 0.08 * flick(u, 0.25) + 0.08 * flick(u, 0.75)); tail(up=0.38)
make("canelita_alerta", 72, alerta, loop=True)

# ---------- cambios de postura ----------
def sentarse(f, u):
    P = blend(sample(OVER, ease(min(1, u / 0.85)) * flen(OVER)), sit0, ease((u - 0.55) / 0.45))
    set_pose(blend(st0, P, ease(u / 0.12))); face(l=CALM, m=-0.4, s=0.6); head(pitch=0.10 * bump(u, 0.3, 0.6))
make("canelita_sentarse", 40, sentarse)
def levantarse(f, u):
    P = blend(sit0, sample(OVER, (1 - ease(u / 0.9)) * flen(OVER)), ease(u / 0.3))
    set_pose(blend(P, st0, ease((u - 0.7) / 0.3))); face(l=CALM - 8 * bump(u), m=-0.4, s=0.6); head(pitch=-0.08 * bump(u, 0.3, 0.6))
make("canelita_levantarse", 36, levantarse)
half = sample(OVER, 0.72 * flen(OVER))               # a medio sentar: primero baja la grupa y después el pecho
def tumbarse(f, u):
    A = blend(st0, half, ease(u / 0.5)); set_pose(blend(A, lie0, ease((u - 0.35) / 0.65)))
    face(l=CALM + (LID_CLOSED * 0.75 - CALM) * ease((u - 0.3) / 0.7), m=-0.7 - 0.3 * u, s=0.4); head(pitch=0.12 * bump(u, 0.4, 0.7))
make("canelita_tumbarse", 44, tumbarse)
def despertar(f, u):
    A = blend(lie0, half, ease(u / 0.5)); set_pose(blend(A, st0, ease((u - 0.4) / 0.6)))
    face(l=CALM + (LID_CLOSED * 0.7 - CALM) * (1 - ease(u / 0.45)), m=-0.8 + 0.9 * bump(u, 0.3, 0.6), s=0.3); head(pitch=-0.10 * bump(u, 0.35, 0.7))
make("canelita_despertar", 44, despertar)

# ---------- vuelta andando: pasos cortos y giro casi sobre sí mismo ----------
ik(False); n = flen(WALK); fwd = []
for i in range(int(n) + 1):
    set_pose(sample(WALK, i)); fwd.append(PB[TIPS["FL"]].tail.dot(F))
d = [fwd[i + 1] - fwd[i] for i in range(len(fwd) - 1)]; back = sorted(x for x in d if x < 0)
v = -sum(back[: max(1, len(back) // 2)]) / max(1, len(back) // 2)            # avance por fotograma con la pata apoyada
NC, SHORT = 3, 0.65; stride = v * n * SHORT; r = NC * stride / TAU
print("vuelta: zancada %.3f, radio %.3f con %d ciclos" % (stride, r, NC))
set_pose(st0); centre = sum((PB[b].tail for b in TIPS.values()), Vector()) / 4; centre.z = 0; pivot = centre + S * r
def vuelta(f, u):
    E = u - math.sin(TAU * u) / TAU; rate = 1 - math.cos(TAU * u)
    set_pose(blend(st0, loop(WALK, NC * n * E), SHORT * ease(u / 0.08) * ease((1 - u) / 0.08))); face(l=CALM - 5, m=0.2, s=0.7)
    body(yaw=TAU * E, roll=0.025 * rate, pivot=pivot); head(yaw=0.14 * rate)
make("canelita_vuelta", 58, vuelta)

# ---------- gestos ----------
def bostezo(f, u):
    e = bump(u, 0.32, 0.68); set_pose(loop(SIT, u * 2 * flen(SIT)))
    face(l=CALM + (LID_CLOSED - CALM) * ease((e - 0.2) / 0.5), m=-0.75 + 2.3 * e, s=0.6 - 0.9 * e, np_=0.08 * e)
    head(pitch=-0.20 * e, roll=0.05 * e); ears(0.26 * e)
make("canelita_bostezo", 64, bostezo)
def estirar(f, u):
    set_pose(blend(st0, sample(STRETCH, u * flen(STRETCH)), ease(u / 0.1) * ease((1 - u) / 0.1)))
    e = bump((u - 0.28) / 0.5, 0.35, 0.65); face(l=CALM + (LID_CLOSED - CALM) * e, m=-0.5 + 1.3 * e, s=0.5 - 0.5 * e); ears(0.2 * e)
make("canelita_estirar", 88, estirar)
def olfatear(f, u):                                   # solo la parte de olisquear el suelo, y vuelve; la nariz no para
    t = 0.60 * flen(SNIFF) * min(1.0, u / 0.82); k = ease(u / 0.1) * ease((1 - u) / 0.12)
    P = blend(st0, sample(SNIFF, t), ease(u / 0.08)); set_pose(blend(P, st0, ease((u - 0.82) / 0.18)))
    face(l=CALM - 8, m=-0.9, s=0.3, np_=0.09 * k * s2(u, 9), ny=0.06 * k * s2(u, 4)); ears(-0.1)
make("canelita_olfatear", 76, olfatear)
def festejo(f, u):                                    # dos saltitos, ojos muy abiertos y boca abierta en el aire
    h = (u * 2) % 1; set_pose(loop(STAND, u * 3 * flen(STAND)))
    crouch = math.sin(math.pi * h / 0.25) if h < 0.25 else (math.sin(math.pi * (h - 0.82) / 0.18) * 0.6 if h > 0.82 else 0)
    air = math.sin(math.pi * (h - 0.25) / 0.57) if 0.25 <= h <= 0.82 else 0
    face(l=(CALM - 5) * (1 - air), m=0.1 + 0.9 * air, s=1); body(loc=Z * (0.10 * air - 0.022 * crouch), pitch=-0.05 * air + 0.05 * crouch)
    head(pitch=0.03 * air + 0.05 * crouch, roll=0.06 * s2(u)); ears(-0.2 * air + 0.15 * crouch); tail(up=0.4)
make("canelita_festejo", 44, festejo, loop=True)

# ---------- con las patas apoyadas ----------
ik_setup(LOW); pos = plant(st0)
def mareado(f, u):                                    # se balancea, un ojo más caído que el otro y la boca floja
    set_pose(st0); face(l=72 + 6 * s2(u, 2), r=58 - 6 * s2(u, 2), t=-10, m=0.25 + 0.2 * s2(u, 2), s=-0.6)
    body(loc=S * 0.022 * s2(u) + F * 0.008 * math.cos(TAU * u) - Z * 0.008, roll=0.07 * s2(u), pitch=0.03 * math.cos(TAU * u))
    head(roll=0.20 * s2(u, 1, -0.9), pitch=0.12 + 0.08 * math.cos(TAU * u - 0.9), yaw=0.12 * s2(u)); tail(up=-0.28, side=0.15 * s2(u)); ears(0.18)
make("canelita_mareado", 96, mareado, loop=True)
def inquieto(f, u):                                   # nervioso y con el ceño fruncido: cambia el peso de pata y resopla
    set_pose(loop(STAND, u * 2 * flen(STAND))); face(l=56, t=20, m=-0.55 + 0.45 * abs(s2(u, 2)), s=-0.9)
    tgt["FL"].location = pos["FL"] + Z * 0.03 * max(0, s2(u, 2)); tgt["FR"].location = pos["FR"] + Z * 0.03 * max(0, -s2(u, 2))
    body(loc=S * 0.014 * s2(u, 2) + Z * 0.004 * abs(s2(u, 2)), roll=0.04 * s2(u, 2)); head(yaw=0.30 * s2(u), roll=0.06 * s2(u, 2)); ears(-0.14 * abs(s2(u, 2)))
make("canelita_inquieto", 60, inquieto, loop=True)
for k in tgt: tgt[k].location = pos[k]
def sacudirse(f, u):
    e = bump(u, 0.18, 0.78); ph = f * TAU * 5.2 / 24; set_pose(st0)
    face(l=CALM + (LID_CLOSED - CALM) * ease(e / 0.6), m=-0.85, s=0.2); body(roll=0.09 * e * math.sin(ph)); head(roll=-0.30 * e * math.sin(ph + 0.7), pitch=0.08 * e)
    ears(0.32 * e * abs(math.sin(ph))); tail(side=0.45 * e * math.sin(ph + 1.4))
make("canelita_sacudirse", 44, sacudirse)
ik(False); ik_setup({})
def pata(f, u):                                       # sentado, levanta la pata doblando codo y muñeca (sin IK: el pecho no se deforma)
    e = ease(u / 0.2) * ease((1 - u) / 0.22); w = math.sin(f * 0.8) * e; set_pose(loop(SIT, u * 2 * flen(SIT)))
    face(l=CALM - 12 * e, m=-0.4 + 0.9 * e, s=1)
    body(loc=-S * 0.006 * e, roll=-0.03 * e); head(roll=0.13 * e, yaw=0.05 * e); ears(-0.14 * e)
    delta("frontLeg.L_02", rots=[(S, -(0.45 + 0.04 * w) * e)]); delta("frontLeg.L_03", rots=[(S, -(1.2 + 0.14 * w) * e)]); delta("frontLeg.L_04", rots=[(S, 0.5 * e)])
make("canelita_pata", 66, pata)
ik(False); ik_setup({})
set_pose(st0); face(l=0)
