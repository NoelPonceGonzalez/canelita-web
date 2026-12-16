# Utilidades para los trabajos del chihuahua en Blender (adaptación de lib.py del león). Cada trabajo las carga con exec() después de ctx.py.
import os, math, bmesh
exec(open(os.path.join(PERRO, "cfg_%s.py" % NOMBRE), encoding="utf-8").read())
import numpy as np
from mathutils import Vector, Matrix, Quaternion
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Mesh"))
bpy.context.view_layer.update(); me = mesh.data; sc = bpy.context.scene; AW = arm.matrix_world.copy(); PB = arm.pose.bones
upd = lambda: bpy.context.view_layer.update()
for _pb in PB: _pb.rotation_mode = "QUATERNION"
order = []
def _walk(b):
    order.append(b.name)
    for ch in b.children: _walk(ch)
for _b in arm.data.bones:
    if not _b.parent: _walk(_b)
GIRO = CFG["giro"]
_f = arm.data.bones[CFG["lomo"][1]].head_local - arm.data.bones[CFG["lomo"][0]].head_local; _f = Vector((_f.x, _f.y, 0)) if Vector((_f.x, _f.y, 0)).length > 1e-3 else Vector((0, -1, 0)); F = Matrix.Rotation(GIRO, 3, "Z") @ _f.normalized(); S = Vector((-F.y, F.x, 0))      # delante y costado del cuerpo
X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1))                             # la cara mira a -Y
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, x)))
bump = lambda u, a=0.25, b=0.75: ease(u / a) * ease((1 - u) / (1 - b)) if 0 <= u <= 1 else 0.0   # sube, se mantiene y baja
TAU = 2 * math.pi

def slot_assign(act):
    ad = arm.animation_data or arm.animation_data_create(); ad.action = act
    try:
        if act and getattr(act, "slots", None) and ad.action_slot is None: ad.action_slot = act.slots[0]
    except Exception as e: print("slot", e)
_cache = {}
def sample(action, frame):
    """Pose local (matriz base de cada hueso) de una acción en un fotograma, con decimales."""
    key = (action, round(frame, 3))
    if key not in _cache:
        for n in FACE:
            if n in PB: PB[n].matrix_basis = Matrix.Identity(4)
        slot_assign(bpy.data.actions[action]); fi = int(math.floor(frame)); sc.frame_set(fi, subframe=frame - fi); upd()
        _cache[key] = {pb.name: (Matrix.Identity(4) if pb.name in CFG["fijos"] else pb.matrix_basis.copy()) for pb in PB}
        slot_assign(None)
        if GIRO:                                         # cuerpo en diagonal y cabeza al frente
            mudos = [(c, c.mute) for pb in PB for c in pb.constraints]
            for c, _m in mudos: c.mute = True
            set_pose(_cache[key]); delta(CFG["lomo"][0], rots=[(Z, GIRO)], pivot=PIVOTE); delta(CFG["cuello"], rots=[(Z, -0.40 * GIRO)]); delta(CFG["cabeza"], rots=[(Z, -0.55 * GIRO)])
            _cache[key] = capture()
            for c, _m in mudos: c.mute = _m
    return _cache[key]
def loop(action, frame):
    a = bpy.data.actions[action]; n = a.frame_range[1] - a.frame_range[0]
    return sample(action, a.frame_range[0] + (frame % n))
def blend(A, B, t):
    if t <= 0: return A
    if t >= 1: return B
    out = {}
    for n in A:
        la, qa, _ = A[n].decompose(); lb, qb, _ = B[n].decompose()
        out[n] = Matrix.Translation(la.lerp(lb, t)) @ qa.slerp(qb, t).to_matrix().to_4x4()
    return out
def set_pose(P):
    for pb in PB:
        if pb.name in P: pb.matrix_basis = P[pb.name]
    upd()
def delta(name, loc=(0, 0, 0), rots=(), pivot=None):
    """Mueve o gira un hueso respecto a los ejes del armazón, sumándolo a la pose actual."""
    pb = PB[name]; M = pb.matrix.copy(); p = Vector(pivot) if pivot is not None else M.translation.copy()
    for axis, ang in rots:
        if abs(ang) > 1e-6: M = Matrix.Translation(p) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-p) @ M
    pb.matrix = Matrix.Translation(Vector(loc)) @ M; upd()
def local(name, deg):                                   # huesos de un solo eje: párpados y mandíbula
    if name in PB: PB[name].rotation_quaternion = Quaternion((0, 1, 0), math.radians(deg)); PB[name].location = (0, 0, 0)
LID_CLOSED = 128                                        # misma escala que el león: 0 abierto, 128 cerrado
LID_REAL = float(np.degrees(np.load(os.path.join(PERRO, NOMBRE + "_malla.npz"))["lid_cerrar"][0]))     # giro real del párpado del perro para cerrar
def lids(deg, right=None): local("lid.L", deg * LID_REAL / 128); local("lid.R", (deg if right is None else right) * LID_REAL / 128)
# ---- cara: huesos añadidos (párpado inferior, inclinación del párpado, nariz y boca) ----
FACE = ("lid.L", "lid.R", "lidTilt.L", "lidTilt.R", "nose", "mouthLow", "mouthCorner", "tongue")
LOCBONES = ("mouthLow", "mouthCorner", "tongue") + tuple(CFG.get("locs", ()))                   # estos se mueven por traslación y hay que guardarla
_rest3 = lambda name: arm.data.bones[name].matrix_local.to_3x3()
def tloc(name, v):                                       # traslación en los ejes de la cabeza en reposo
    if name in PB: PB[name].location = _rest3(name).inverted() @ Vector(v); PB[name].rotation_quaternion = Quaternion()
def trot(name, rots):                                    # giro respecto a los ejes de la cabeza en reposo
    if name not in PB: return
    q = Quaternion()
    for axis, ang in rots: q = Quaternion(axis, ang) @ q
    R = _rest3(name).to_quaternion(); PB[name].rotation_quaternion = R.inverted() @ q @ R; PB[name].location = (0, 0, 0)
def tilt(deg): local("lidTilt.L", deg); local("lidTilt.R", -deg)        # positivo: ceño (enfado); negativo: pena
def low(deg): local("lidLow.L", -deg); local("lidLow.R", -deg)          # párpado inferior: sube (ojos de sonrisa)
MOUTH_OPEN = Vector((0, 0.009, -0.034))                 # recorrido del labio inferior con la boca muy abierta
def mouth(o=0.0, s=0.0, t=0.0):                          # o como en el león: -1 cerrada, 0 entreabierta, 1 muy abierta. s: comisuras. t: lengua fuera (0 a 1)
    k = max(0.0, (o + 1) / 2)
    if CFG.get("pico"): trot("mouthLow", [(X, CFG["pico"] * k)])                   # pico: la mandíbula baja gira en su bisagra
    else: tloc("mouthLow", MOUTH_OPEN * k); tloc("mouthCorner", (0, 0, (0.007 if s > 0 else 0.010) * s))
    t = t * CFG.get("lengua", 1.0)
    if "tongue" in PB:
        R = _rest3("tongue"); q = Quaternion(X, -0.55 * t); PB["tongue"].rotation_quaternion = R.to_quaternion().inverted() @ q @ R.to_quaternion()
        PB["tongue"].location = R.inverted() @ Vector((0, -0.024 * t, 0.002 * t))
def nose(p=0.0, y=0.0): trot("nose", [(X, p), (Z, y)])                  # p: punta arriba/abajo, y: a los lados
def ears(a, back=0.0, b=None):                           # positivo: orejas hacia fuera y abajo; back: hacia atrás; b: la derecha, si va distinta
    if not CFG["orejas_L"]: return
    b = a if b is None else b
    (l1, l2), (r1, r2) = CFG["orejas_L"], CFG["orejas_R"]
    delta(l1, rots=[(Y, 0.7 * a), (X, -back)]); delta(l2, rots=[(Y, 0.5 * a), (X, -0.5 * back)])
    delta(r1, rots=[(Y, -0.7 * b), (X, -back)]); delta(r2, rots=[(Y, -0.5 * b), (X, -0.5 * back)])

TIPS = CFG["puntas"]
_t = [arm.data.bones[b].head_local for b in TIPS.values()]; PIVOTE = Vector((sum(v.x for v in _t) / len(_t), sum(v.y for v in _t) / len(_t), 0))
tgt = {}
def ik_setup(chains):
    for k, bn in TIPS.items():
        e = bpy.data.objects.get("ik_" + k) or bpy.data.objects.new("ik_" + k, None)
        if e.name not in sc.collection.objects: sc.collection.objects.link(e)
        tgt[k] = e; pb = PB[bn]
        for c in list(pb.constraints): pb.constraints.remove(c)
        if chains.get(k):
            c = pb.constraints.new("IK"); c.target = e; c.chain_count = chains[k]; c.iterations = 200; c.use_stretch = False
def ik(on):
    for bn in TIPS.values():
        for c in PB[bn].constraints: c.mute = not on
def plant(P):
    ik(False); set_pose(P)
    pos = {k: (AW @ PB[bn].tail).copy() for k, bn in TIPS.items()}
    for k in tgt: tgt[k].location = pos[k]
    ik(True); upd()
    return pos

def record(frames, pose_fn):
    rec = []
    for f in frames:
        pose_fn(f); upd(); rec.append({n: PB[n].matrix.copy() for n in order})
    return rec
def bake(name, rec):
    ik(False)
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name); slot_assign(act); last = {}
    for f, mats in enumerate(rec):
        for n in order:
            b = arm.data.bones[n]; M = mats[n]
            if b.parent: L = (b.parent.matrix_local.inverted() @ b.matrix_local).inverted() @ (mats[b.parent.name].inverted() @ M)
            else: L = b.matrix_local.inverted() @ M
            loc, q, _ = L.decompose()
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q.copy(); pb = PB[n]; pb.rotation_quaternion = q; pb.scale = (1, 1, 1)
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if n.startswith("mane"): pb.scale = L.to_scale(); pb.keyframe_insert("scale", frame=f)
            if not b.parent or n in LOCBONES: pb.location = loc; pb.keyframe_insert("location", frame=f)
            else: pb.location = (0, 0, 0)
    act.use_fake_user = True; slot_assign(None)
    print("accion %-22s %3d fotogramas (%.1f s)" % (name, len(rec), (len(rec) - 1) / 24))
def _spring(target, loop, w, zeta, sub=8):
    """Punto que sigue a target(f) con un muelle; devuelve la posición en cada fotograma."""
    n = len(target) - 1; dt = 1 / 24; k = w * w; c = 2 * zeta * w; P = target[0].copy(); Vv = Vector(); out = [None] * (n + 1); passes = 3 if loop else 1
    tg = lambda f: target[f % n if loop else min(f, n)]
    for ps in range(passes):
        for f in range(n + (0 if loop else 1)):
            T0, T1 = tg(f), tg(f + 1)
            if ps == passes - 1: out[f] = P.copy()
            for s_ in range(sub):
                T = T0.lerp(T1, (s_ + 1) / sub); Vv += (k * (T - P) - c * Vv) * (dt / sub); P += Vv * (dt / sub)
    if loop: out[n] = out[0]
    return out
def _about(p, q): return Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p)
def _lagq(head, rigid, soft, lim, gain=1.0):
    q = (rigid - head).rotation_difference(soft - head); a = min(lim, q.angle * gain)
    return Quaternion(q.axis, a) if a > 1e-6 else Quaternion()
EARS = CFG.get("blandos") or (CFG["orejas_R"], CFG["orejas_L"]); TAIL = CFG["cola"]; MANE = CFG["mechones"]
def soft_dyn(rec, loop, ear=1.0, tailk=1.0):
    """Orejas y cola con inercia: siguen al cuerpo con un poco de retraso y rebote."""
    n = len(rec) - 1
    for base, tipb in EARS:
        Lb = arm.data.bones[base]; Lt = arm.data.bones[tipb]; tipl = Lb.matrix_local.inverted() @ (Lt.tail_local + (Lt.tail_local - Lt.head_local) * 1.2)
        tg = [rec[f][base] @ tipl for f in range(n + 1)]; sp = _spring(tg, loop, 15.0, 0.30)
        for f in range(n + 1):
            fin = 1.0 if loop else ease((1 - f / n) / 0.18)
            H = rec[f][base].translation.copy(); q = _lagq(H, tg[f], sp[f], 0.26, 1.3 * ear * fin); R1 = _about(H, q)
            q2 = Quaternion(q.axis, q.angle * 0.5) if q.angle > 1e-6 else Quaternion()
            rec[f][base] = R1 @ rec[f][base]; M2 = R1 @ rec[f][tipb]; rec[f][tipb] = _about(M2.translation.copy(), q2) @ M2
    tb = arm.data.bones[TAIL[-1]]; tipl = tb.matrix_local.inverted() @ tb.tail_local
    tg = [rec[f][TAIL[-1]] @ tipl for f in range(n + 1)]; sp = _spring(tg, loop, 11.0, 0.28)
    for f in range(n + 1):
        fin = 1.0 if loop else ease((1 - f / n) / 0.18)
        H = rec[f][TAIL[0]].translation.copy(); q = _lagq(H, tg[f], sp[f], 0.5, 1.2 * tailk * fin); qs = Quaternion(q.axis, q.angle * 1.2 / (len(TAIL) - 1)) if q.angle > 1e-6 else Quaternion(); C = Matrix.Identity(4)
        for name in TAIL[1:]:
            M = C @ rec[f][name]; Rk = _about(M.translation.copy(), qs); rec[f][name] = Rk @ M; C = Rk @ C
def mane_dyn(rec, loop, wob=0.045, puff=0.035):
    """Mechones (pecho y mejillas): siguen a su hueso padre con retraso, se mecen y se inflan un poco."""
    n = len(rec) - 1; dur = n / 24; cyc = max(1, round(dur / 1.7)) if loop else dur / 1.7
    for bi, name in enumerate(MANE):
        b = arm.data.bones[name]; par = b.parent.name; rel = b.parent.matrix_local.inverted() @ b.matrix_local; tipl = Vector((0, b.length * 1.5, 0))
        rig = [rec[f][par] @ rel for f in range(n + 1)]; tg = [M @ tipl for M in rig]; sp = _spring(tg, loop, 13.0 * (0.85 + 0.3 * ((bi * 0.618) % 1)), 0.30)
        for f in range(n + 1):
            u = f / n; M = rig[f]; Hd = M.translation.copy(); e = 1.0 if loop else bump(u, 0.12, 0.88); q = _lagq(Hd, tg[f], sp[f], 0.35, 1.3 * (1.0 if loop else ease((1 - u) / 0.18)))
            a1 = wob * e * math.sin(TAU * (cyc * u + bi * 0.37)); a2 = wob * e * math.sin(TAU * (cyc * u + bi * 0.61 + 0.25)); pf = 1 + puff * e * math.sin(TAU * (cyc * u + bi * 0.29 + 0.1))
            Lm = (Quaternion((1, 0, 0), a1) @ Quaternion((0, 0, 1), a2)).to_matrix().to_4x4() @ Matrix.Diagonal((pf, pf, pf, 1))
            rec[f][name] = _about(Hd, q) @ M @ Lm
def make(name, n, pose_fn, loop=False):
    """Graba n+1 fotogramas de pose_fn(f, u) con u de 0 a 1 y los guarda como acción. loop: el clip se repite."""
    rec = record(range(n + 1), lambda f: pose_fn(f, f / n)); soft_dyn(rec, loop); mane_dyn(rec, loop); bake(name, rec)

# ---------- hojas de contactos ----------
def camera(pos, rot, lens=50):
    cam = sc.camera; cam.location = pos; cam.rotation_euler = [math.radians(a) for a in rot]; cam.data.lens = lens
CAM_WEB = ((0.0, -2.05, 0.37), (89.5, 0, 0), 62)             # como se ve en la web
CAM_LADO = ((1.78, -1.03, 0.37), (89.5, 0, 60), 62)           # tres cuartos de lado
CAM_CARA = ((-0.05, -1.75, 0.44), (90, 0, 0), 85)
def shot(path, size):
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.filepath = path
    sc.display.shading.color_type = "TEXTURE"; sc.display.shading.light = "STUDIO"; sc.display.shading.show_specular_highlight = False; sc.display.shading.show_backface_culling = True
    ico = bpy.data.objects.get("Icosphere")
    if ico: ico.hide_render = True
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path); a = np.empty(size * size * 4, dtype=np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(size, size, 4)
def sheet(out_name, rows, size=230):
    """rows: lista de filas; cada fila es una lista de funciones que dejan la escena lista para la foto."""
    cols = max(len(r) for r in rows); big = np.zeros((size * len(rows), size * cols, 4), dtype=np.float32); big[..., 3] = 1
    tmp = os.path.join(SALIDA, "_tmp.png")
    for r, row in enumerate(rows):
        for c, fn in enumerate(row):
            fn(); upd(); a = shot(tmp, size); y0 = (len(rows) - 1 - r) * size
            big[y0:y0 + size, c * size:(c + 1) * size] = a
    out = bpy.data.images.new("hoja", size * cols, size * len(rows)); out.pixels.foreach_set(big.ravel())
    out.filepath_raw = os.path.join(SALIDA, out_name); out.file_format = "JPEG"; out.save(); bpy.data.images.remove(out)
    print("hoja", out_name, size * cols, "x", size * len(rows))
def at(action, frame, cam=CAM_WEB):
    def fn():
        ik(False); slot_assign(bpy.data.actions[action]); fi = int(math.floor(frame)); sc.frame_set(fi, subframe=frame - fi); camera(*cam)
    return fn
def done():
    slot_assign(None)

# ---------- cámara apuntando a un punto de la malla ya deformada ----------
def vnear(co):                                           # índice del vértice más cercano a un punto (malla en reposo)
    co = Vector(co); return min(range(len(me.vertices)), key=lambda i: (me.vertices[i].co - co).length_squared)
def vworld(i):
    dg = bpy.context.evaluated_depsgraph_get(); ob = mesh.evaluated_get(dg); return ob.matrix_world @ ob.data.vertices[i].co
def look(i, dist=1.0, yaw=0, lens=200, up=0.0):
    """Coloca la cámara mirando al vértice i desde delante (yaw en grados alrededor de Z, up = altura extra)."""
    upd(); p = vworld(i); a = math.radians(yaw); d = Vector((math.sin(a), -math.cos(a), 0)) * dist + Vector((0, 0, up))
    cam = sc.camera; cam.location = p + d; cam.data.lens = lens
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()

# ---------- poses propias ----------
def capture():
    """Pose actual (con restricciones aplicadas) como matrices base, para mezclarla como las de los clips."""
    upd(); out = {}
    for n in order:
        b = arm.data.bones[n]; M = PB[n].matrix
        out[n] = ((b.parent.matrix_local.inverted() @ b.matrix_local).inverted() @ (PB[b.parent.name].matrix.inverted() @ M)) if b.parent else (b.matrix_local.inverted() @ M)
    return {n: m.copy() for n, m in out.items()}
def blendg(A, B, tr, tf):
    """Mezcla con dos ritmos: cuartos traseros (tr) y delanteros (tf)."""
    out = {}
    for n in A:
        t = tr if (n.startswith(("rear", "tail")) or n in CFG["trasero"]) else tf
        if t <= 0: out[n] = A[n]; continue
        if t >= 1: out[n] = B[n]; continue
        la, qa, _ = A[n].decompose(); lb, qb, _ = B[n].decompose(); out[n] = Matrix.Translation(la.lerp(lb, t)) @ qa.slerp(qb, t).to_matrix().to_4x4()
    return out
