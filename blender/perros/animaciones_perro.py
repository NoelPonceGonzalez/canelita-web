# Las 19 animaciones de Canelita para el chihuahua: las mismas que el león, con carácter de perro pequeño
# (cola rápida, saltitos, orejas grandes que acompañan). Lo cargan los trabajos después de ini.py.
# Cara: lids(grados) párpado (0 abierto, ~30 relajado, 128 cerrado), tilt(+ceño / -pena),
#       mouth(o, s, t) con o de -1 (cerrada) a 1 (muy abierta), s las comisuras y t la lengua fuera; nose(p, y) la nariz.
STAND, SIT, WALK = "dog_yaoweiba", "fox_mon_xiaohuli_01_sit", "dog_walk"
STRETCH, SNIFF = "fox_mon_xiaohuli_01_idle1", "cat_idle2"
flen = lambda a: bpy.data.actions[a].frame_range[1] - bpy.data.actions[a].frame_range[0]
st0, sit0 = sample(STAND, 0), sample(SIT, 0)
s2 = lambda u, k=1, ph=0: math.sin(TAU * k * u + ph)
LOW = {"FL": 2, "FR": 2, "RL": 3, "RR": 3}           # IK solo en la parte baja de las patas: el tronco no se deforma
def head(pitch=0, yaw=0, roll=0):
    delta(CFG["cuello"], rots=[(X, 0.4 * pitch), (Z, 0.4 * yaw), (Y, 0.4 * roll)]); delta(CFG["cabeza"], rots=[(X, 0.6 * pitch), (Z, 0.6 * yaw), (Y, 0.6 * roll)])
def body(loc=(0, 0, 0), pitch=0, roll=0, yaw=0, pivot=None): delta("spine_01", loc=loc, rots=[(S, pitch), (F, roll), (Z, yaw)], pivot=pivot)
set_pose(st0); _z0 = PB[TAIL[-1]].tail.z; delta("tail_01", rots=[(S, 0.3)]); TS = 1 if PB[TAIL[-1]].tail.z > _z0 else -1; set_pose(st0)      # sentido en que sube la cola
def tail(up=0, side=0): delta("tail_01", rots=[(S, TS * up), (Z, side)])
def flick(u, at, w=0.1): return bump((u - at) / w, 0.4, 0.6)
def face(l=30, t=0, m=0.0, s=0.0, np_=0.0, ny=0.0, r=None, tg=0.0): lids(l, r); tilt(t); mouth(m, s, tg); nose(np_, ny)
CALM = 30                                             # párpado relajado
PEQ = CFG["tipo"] == "pequeno"                        # perro pequeño: cola más rápida, más saltitos y pasos más cortos
NCOLA, NSALTOS = (3, 3) if PEQ else (2, 2)

# ---------- sentado: el clip de Meshy hunde las patas traseras en el suelo; se sube un poco el cuerpo y se recogen esas patas ----------
SITFIX = CFG.get("sit_fix"); _sitc = {}
def sitp(P):
    if not SITFIX: return P
    if id(P) not in _sitc:
        ik_setup({"RL": 3, "RR": 3}); pos = plant(P)
        for kk in ("RL", "RR"): tgt[kk].location = Vector((pos[kk].x, pos[kk].y, SITFIX[1]))
        delta("spine_01", loc=(0, 0, SITFIX[0])); upd(); _sitc[id(P)] = capture(); ik(False); ik_setup({})
    return _sitc[id(P)]
sit0 = sitp(sit0)

# ---------- postura tumbada: en esfinge, con las patas recogidas (no hay clip que sirva) ----------
ik_setup({"FL": 3, "FR": 3, "RL": 3, "RR": 3}); _p = plant(st0)
for k in ("FL", "FR"): tgt[k].location = _p[k] + F * 0.035                       # manos hacia delante
for k in ("RL", "RR"): tgt[k].location = _p[k] + F * 0.02
delta("spine_01", loc=(0, 0, -CFG["tumbado"]), rots=[(S, 0.03)]); tail(up=-1.0, side=0.35); upd(); lie0 = capture(); ik(False); ik_setup({})
print("cola: sentido", TS)

# ---------- posturas en reposo ----------
def depie(f, u):                                      # contento: cola rápida, jadea con la lengua fuera
    set_pose(loop(STAND, u * NCOLA * flen(STAND)))
    face(l=CALM - 6 + 5 * s2(u), m=0.25 + 0.25 * s2(u, 9), s=0.8, np_=0.03 * s2(u, 9), tg=0.55 + 0.12 * s2(u, 9))
    head(yaw=0.12 * s2(u), roll=0.07 * s2(u, 2)); ears(-0.10 * flick(u, 0.55) + 0.03 * s2(u, 3))
make("canelita_depie", 76, depie, loop=True)
def sentado(f, u):                                    # tranquilo: boca casi cerrada, la abre un momento, mueve la nariz y ladea la cabeza
    set_pose(sitp(loop(SIT, u * 3 * flen(SIT)))); k = flick(u, 0.5, 0.22)
    face(l=CALM + 4 * s2(u, 1, 0.6) - 18 * flick(u, 0.30, 0.16), m=-0.9 + 1.0 * k, s=0.6, np_=0.07 * flick(u, 0.12, 0.05) + 0.07 * flick(u, 0.19, 0.05), ny=0.05 * flick(u, 0.78, 0.08), tg=0.4 * k)
    head(yaw=0.20 * s2(u), roll=0.14 * s2(u, 1, 1.0), pitch=0.03 * s2(u, 2)); ears(-0.12 * flick(u, 0.3) - 0.08 * flick(u, 0.72), b=-0.12 * flick(u, 0.34) + 0.10 * flick(u, 0.72))
make("canelita_sentado", 96, sentado, loop=True)
def quieto(f, u):                                     # serio y quieto (muy alta, muy baja o sin valor)
    set_pose(sit0); face(l=46, t=8, m=-1, s=-0.4)
    body(loc=Z * 0.0025 * s2(u, 2)); head(pitch=-0.03 + 0.01 * s2(u, 2)); ears(0.06, 0.10)
make("canelita_quieto", 96, quieto, loop=True)
def decaido(f, u):                                    # triste: párpados caídos, boca hacia abajo y orejas gachas
    set_pose(sitp(loop(SIT, u * flen(SIT)))); face(l=62 + 3 * s2(u), t=-18, m=-1, s=-1)
    body(loc=-Z * 0.006 + Z * 0.003 * s2(u, 2)); head(pitch=0.28 + 0.03 * s2(u), roll=0.08); ears(0.50, 0.30); tail(up=-0.3)
make("canelita_decaido", 96, decaido, loop=True)
def dormido(f, u):
    set_pose(lie0); face(l=LID_CLOSED, m=-1 + 0.25 * max(0, s2(u, 2)), s=0.4)
    body(loc=Z * 0.004 * s2(u, 2)); delta(CFG["lomo"][1], rots=[(S, 0.02 * s2(u, 2))]); head(pitch=0.34 + 0.02 * s2(u, 2), roll=0.16); ears(0.40 + 0.03 * s2(u, 2), 0.20)
make("canelita_dormido", 96, dormido, loop=True)
def alerta(f, u):                                     # tieso, ojos muy abiertos, orejas de punta, olisqueando
    s = s2(u); look_ = math.copysign(abs(s) ** 0.35, s)
    set_pose(loop(STAND, u * flen(STAND))); face(l=0, m=-0.9, s=0, np_=0.07 * s2(u, 6))
    body(loc=Z * 0.008 + F * 0.006); head(pitch=-0.07, yaw=0.30 * look_); ears(-0.20 + 0.10 * flick(u, 0.25) + 0.10 * flick(u, 0.75), -0.10); tail(up=0.30)
make("canelita_alerta", 72, alerta, loop=True)

# ---------- cambios de postura ----------
def sentarse(f, u):
    set_pose(blendg(st0, sit0, ease(u / 0.85), ease((u - 0.1) / 0.9))); face(l=CALM, m=-0.6, s=0.6)
    body(loc=Z * 0.028 * bump(u, 0.25, 0.6)); head(pitch=0.10 * bump(u, 0.3, 0.6)); ears(0.10 * bump(u, 0.3, 0.6))
make("canelita_sentarse", 36, sentarse)
def levantarse(f, u):
    set_pose(blendg(sit0, st0, ease((u - 0.1) / 0.9), ease(u / 0.85))); face(l=CALM - 8 * bump(u), m=-0.5, s=0.6)
    body(loc=Z * 0.022 * bump(u, 0.3, 0.65)); head(pitch=-0.08 * bump(u, 0.3, 0.6)); ears(-0.08 * bump(u, 0.3, 0.6))
make("canelita_levantarse", 32, levantarse)
ALL4 = {"FL": 3, "FR": 3, "RL": 3, "RR": 3}
def echado(e):                                        # de pie (e=0) a tumbado (e=1) con las cuatro patas clavadas: no se hunden por el camino
    _q = plant(st0)
    for k in ("FL", "FR"): tgt[k].location = _q[k] + F * 0.035 * e
    for k in ("RL", "RR"): tgt[k].location = _q[k] + F * 0.02 * e
    delta("spine_01", loc=(0, 0, -CFG["tumbado"] * e), rots=[(S, 0.03 * e)]); tail(up=-1.0 * e, side=0.35 * e)
ik_setup(ALL4)
def tumbarse(f, u):
    echado(ease(u / 0.85))
    face(l=CALM + (LID_CLOSED * 0.75 - CALM) * ease((u - 0.3) / 0.7), m=-0.7 - 0.3 * u, s=0.4); head(pitch=0.25 * ease((u - 0.3) / 0.7) + 0.08 * bump(u, 0.4, 0.7)); ears(0.3 * ease((u - 0.4) / 0.6), 0.15 * ease((u - 0.4) / 0.6))
make("canelita_tumbarse", 44, tumbarse)
def despertar(f, u):
    echado(1 - ease((u - 0.2) / 0.8)); w = 1 - ease(u / 0.45)
    face(l=CALM + (LID_CLOSED * 0.7 - CALM) * w, m=-0.8 + 1.3 * bump(u, 0.3, 0.6), s=0.3); head(pitch=0.25 * w - 0.12 * bump(u, 0.35, 0.7)); ears(0.3 * w, 0.15 * w)
make("canelita_despertar", 44, despertar)
ik(False); ik_setup({})

# ---------- vuelta andando: pasitos cortos y rápidos, giro casi sobre sí mismo ----------
ik(False); n = flen(WALK); fwd = []
for i in range(int(n) + 1):
    set_pose(sample(WALK, i)); fwd.append(PB[TIPS["FL"]].tail.dot(F))
d = [fwd[i + 1] - fwd[i] for i in range(len(fwd) - 1)]; back = sorted(x for x in d if x < 0)
v = -sum(back[: max(1, len(back) // 2)]) / max(1, len(back) // 2)            # avance por fotograma con la pata apoyada
NC, SHORT = (4, 0.60) if PEQ else (3, 0.70); stride = v * n * SHORT; r = NC * stride / TAU
print("vuelta: zancada %.3f, radio %.3f con %d ciclos" % (stride, r, NC))
set_pose(st0); centre = sum((PB[b].tail for b in TIPS.values()), Vector()) / 4; centre.z = 0; pivot = centre + S * r
def vuelta(f, u):
    E = u - math.sin(TAU * u) / TAU; rate = 1 - math.cos(TAU * u)
    set_pose(blend(st0, loop(WALK, NC * n * E), SHORT * ease(u / 0.08) * ease((1 - u) / 0.08))); face(l=CALM - 5, m=0.2, s=0.8, tg=0.5)
    body(yaw=TAU * E, roll=0.03 * rate, pivot=pivot); head(yaw=0.14 * rate); ears(0.05 * rate)
make("canelita_vuelta", 60, vuelta)

# ---------- gestos ----------
def bostezo(f, u):
    e = bump(u, 0.32, 0.68); set_pose(sitp(loop(SIT, u * 2 * flen(SIT))))
    face(l=CALM + (LID_CLOSED - CALM) * ease((e - 0.2) / 0.5), m=-0.9 + 2.5 * e, s=0.6 - 0.9 * e, np_=0.08 * e, tg=0.5 * e)
    head(pitch=-0.22 * e, roll=0.05 * e); ears(0.30 * e, 0.25 * e)
make("canelita_bostezo", 64, bostezo)
ik_setup({"RL": 3, "RR": 3})
def estirar(f, u):
    k = ease(u / 0.12) * ease((1 - u) / 0.12); plant(blend(st0, sample(STRETCH, u * flen(STRETCH)), k)); delta("spine_01", loc=(0, 0, CFG.get("estirar_sube", 0) * k))
    e = bump((u - 0.28) / 0.5, 0.35, 0.65); face(l=CALM + (LID_CLOSED - CALM) * e, m=-0.6 + 1.4 * e, s=0.5 - 0.5 * e, tg=0.3 * e); ears(0.25 * e, 0.2 * e)
make("canelita_estirar", 88, estirar)
ik(False); ik_setup({})
def olfatear(f, u):                                   # solo la parte de olisquear el suelo, y vuelve; la nariz no para
    t = 0.60 * flen(SNIFF) * min(1.0, u / 0.82); k = ease(u / 0.1) * ease((1 - u) / 0.12)
    P = blend(st0, sample(SNIFF, t), ease(u / 0.16)); set_pose(blend(P, st0, ease((u - 0.80) / 0.20)))
    face(l=CALM - 8, m=-0.95, s=0.3, np_=0.09 * k * s2(u, 9), ny=0.06 * k * s2(u, 4)); ears(-0.08, -0.08)
make("canelita_olfatear", 76, olfatear)
def festejo(f, u):                                    # tres saltitos, ojos muy abiertos y lengua fuera en el aire
    h = (u * NSALTOS) % 1; set_pose(loop(STAND, u * (NSALTOS + 1) * flen(STAND)))
    crouch = math.sin(math.pi * h / 0.25) if h < 0.25 else (math.sin(math.pi * (h - 0.82) / 0.18) * 0.6 if h > 0.82 else 0)
    air = math.sin(math.pi * (h - 0.25) / 0.57) if 0.25 <= h <= 0.82 else 0
    face(l=(CALM - 5) * (1 - air), m=0.1 + 0.9 * air, s=1, tg=0.7 * air); body(loc=Z * ((0.085 if PEQ else 0.10) * air - 0.02 * crouch), pitch=-0.07 * air + 0.06 * crouch, yaw=0.10 * s2(u))
    head(pitch=0.03 * air + 0.05 * crouch, roll=0.08 * s2(u)); ears(-0.1 * air + 0.12 * crouch); tail(up=0.3)
make("canelita_festejo", 54 if PEQ else 46, festejo, loop=True)

# ---------- con las patas apoyadas ----------
ik_setup(LOW); pos = plant(st0)
def mareado(f, u):                                    # se balancea, un ojo más caído que el otro y la boca floja
    set_pose(st0); face(l=72 + 6 * s2(u, 2), r=58 - 6 * s2(u, 2), t=-10, m=0.1 + 0.2 * s2(u, 2), s=-0.6, tg=0.75)
    body(loc=S * 0.020 * s2(u) + F * 0.008 * math.cos(TAU * u) - Z * 0.008, roll=0.07 * s2(u), pitch=0.03 * math.cos(TAU * u))
    head(roll=0.20 * s2(u, 1, -0.9), pitch=0.12 + 0.08 * math.cos(TAU * u - 0.9), yaw=0.12 * s2(u)); tail(up=-0.28, side=0.15 * s2(u)); ears(0.40, 0.10, 0.25)
make("canelita_mareado", 96, mareado, loop=True)
def inquieto(f, u):                                   # nervioso y con el ceño fruncido: cambia el peso de pata y resopla
    set_pose(loop(STAND, u * 3 * flen(STAND))); face(l=52, t=20, m=-0.7 + 0.45 * abs(s2(u, 3)), s=-0.9)
    tgt["FL"].location = pos["FL"] + Z * 0.028 * max(0, s2(u, 3)); tgt["FR"].location = pos["FR"] + Z * 0.028 * max(0, -s2(u, 3))
    body(loc=S * 0.012 * s2(u, 3) + Z * 0.004 * abs(s2(u, 3)), roll=0.04 * s2(u, 3)); head(yaw=0.30 * s2(u), roll=0.06 * s2(u, 2)); ears(0.12 - 0.10 * abs(s2(u, 3)), 0.25)
make("canelita_inquieto", 60, inquieto, loop=True)
for k in tgt: tgt[k].location = pos[k]
def sacudirse(f, u):
    e = bump(u, 0.18, 0.78); ph = f * TAU * 5.6 / 24; set_pose(st0)
    face(l=CALM + (LID_CLOSED - CALM) * ease(e / 0.6), m=-0.9, s=0.2); body(roll=0.09 * e * math.sin(ph)); head(roll=-0.30 * e * math.sin(ph + 0.7), pitch=0.08 * e)
    ears(0.25 * e + 0.2 * e * math.sin(ph + 1.0), 0.1 * e, 0.25 * e - 0.2 * e * math.sin(ph + 1.0)); tail(side=0.45 * e * math.sin(ph + 1.4))
make("canelita_sacudirse", 44, sacudirse)
ik(False); ik_setup({})
def pata(f, u):                                       # sentado, levanta la pata doblando codo y muñeca
    e = ease(u / 0.2) * ease((1 - u) / 0.22); w = math.sin(f * 0.8) * e; set_pose(sitp(loop(SIT, u * 2 * flen(SIT))))
    face(l=CALM - 12 * e, m=-0.6 + 1.2 * e, s=1, tg=0.5 * e)
    body(loc=-S * 0.006 * e, roll=-0.03 * e); head(roll=0.16 * e, yaw=0.05 * e); ears(-0.10 * e)
    delta("frontLeg.L_02", rots=[(S, -(0.45 + 0.04 * w) * e)]); delta("frontLeg.L_03", rots=[(S, -(1.2 + 0.14 * w) * e)]); delta("frontLeg.L_04", rots=[(S, 0.5 * e)])
make("canelita_pata", 66, pata)
ik(False); ik_setup({})
set_pose(st0); face(l=0)
