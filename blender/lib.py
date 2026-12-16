# Utilidades comunes para los trabajos de Canelita en Blender. Cada trabajo las carga con exec().
import os, math, bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion
win = bpy.context.window_manager.windows[0]
_ctx = bpy.context.temp_override(window=win); _ctx.__enter__()
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Mesh"))
me = mesh.data; sc = bpy.context.scene; AW = arm.matrix_world; PB = arm.pose.bones
upd = lambda: bpy.context.view_layer.update()
for _pb in PB: _pb.rotation_mode = "QUATERNION"
order = []
def _walk(b):
    order.append(b.name)
    for ch in b.children: _walk(ch)
for _b in arm.data.bones:
    if not _b.parent: _walk(_b)
F = Vector((-0.63, -0.776, 0)).normalized(); S = Vector((0.776, -0.63, 0)).normalized()      # delante y costado del cuerpo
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
        _cache[key] = {pb.name: pb.matrix_basis.copy() for pb in PB}
        slot_assign(None)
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
def lids(deg, right=None): local("lid.L", deg); local("lid.R", deg if right is None else right)
LID_CLOSED = 128
# ---- cara: huesos añadidos (párpado inferior, inclinación del párpado, nariz y boca) ----
FACE = ("lid.L", "lid.R", "lidTilt.L", "lidTilt.R", "lidLow.L", "lidLow.R", "nose", "mouthLow", "mouthCorner", "jaw")
LOCBONES = ("mouthLow", "mouthCorner")                   # estos se mueven por traslación y hay que guardarla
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
MOUTH_CLOSE = Vector((0, 0.007, 0.0265)); MOUTH_OPEN = Vector((0, -0.002, -0.013))
def mouth(o=0.0, s=0.0):                                 # o: -1 cerrada, 0 como viene (sonrisa), 1 muy abierta. s: comisuras (+ sonrisa, - pena)
    tloc("mouthLow", MOUTH_CLOSE * (-o) if o < 0 else MOUTH_OPEN * o); tloc("mouthCorner", (0, 0, (0.006 if s > 0 else 0.011) * s))
def nose(p=0.0, y=0.0): trot("nose", [(X, p), (Z, y)])                  # p: punta arriba/abajo, y: a los lados
def ears(a):  delta("head_03", rots=[(Y, -a)]); delta("head_04", rots=[(Y, a)])     # positivo: orejas hacia fuera y abajo

TIPS = {"FL": "frontLeg.L_04", "FR": "frontLeg.R_04", "RL": "rearFoot.L_02", "RR": "rearFoot.R_02"}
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
MANE = sorted(b.name for b in arm.data.bones if b.name.startswith("mane"))
def mane_dyn(rec, loop, wob=0.05, puff=0.04):
    """Melena esponjosa: cada mechón sigue a la cabeza con retraso (muelle), se mece y se infla un poco."""
    if not MANE: return
    Hrest = arm.data.bones["head_02"].matrix_local; n = len(rec) - 1; dt = 1 / 24; sub = 8; dur = n / 24
    cyc = max(1, round(dur / 1.7)) if loop else dur / 1.7
    for bi, name in enumerate(MANE):
        b = arm.data.bones[name]; rel = Hrest.inverted() @ b.matrix_local; tipl = Vector((0, b.length, 0))
        w = 13.0 * (0.8 + 0.4 * ((bi * 0.618) % 1)); k = w * w; c = 2 * 0.30 * w
        rigid = lambda f: rec[f % n if loop else min(f, n)]["head_02"] @ rel
        P = rigid(0) @ tipl; V = Vector(); out = [None] * (n + 1); passes = 3 if loop else 1
        for ps in range(passes):
            for f in range(n + (0 if loop else 1)):
                T0 = rigid(f) @ tipl; T1 = rigid(f + 1) @ tipl
                if ps == passes - 1: out[f] = P.copy()
                for s_ in range(sub):
                    T = T0.lerp(T1, (s_ + 1) / sub); V += (k * (T - P) - c * V) * (dt / sub); P += V * (dt / sub)
        if loop: out[n] = out[0]
        for f in range(n + 1):
            u = f / n; M = rigid(f); Hd = M.translation.copy(); dr = M @ tipl - Hd; ds = out[f] - Hd
            q = dr.rotation_difference(ds)
            if q.angle > 0.5: q = Quaternion(q.axis, 0.5)
            st = min(1.10, max(0.93, ds.length / dr.length)); e = 1.0 if loop else bump(u, 0.12, 0.88)
            a1 = wob * e * math.sin(TAU * (cyc * u + bi * 0.37)); a2 = wob * e * math.sin(TAU * (cyc * u + bi * 0.61 + 0.25))
            pf = 1 + puff * e * math.sin(TAU * (cyc * u + bi * 0.29 + 0.1))
            Lm = (Quaternion((1, 0, 0), a1) @ Quaternion((0, 0, 1), a2)).to_matrix().to_4x4() @ Matrix.Diagonal((pf, pf * st, pf, 1))
            rec[f][name] = Matrix.Translation(Hd) @ q.to_matrix().to_4x4() @ Matrix.Translation(-Hd) @ M @ Lm
def make(name, n, pose_fn, loop=False):
    """Graba n+1 fotogramas de pose_fn(f, u) con u de 0 a 1 y los guarda como acción. loop: el clip se repite."""
    rec = record(range(n + 1), lambda f: pose_fn(f, f / n)); mane_dyn(rec, loop); bake(name, rec)

# ---------- hojas de contactos ----------
def camera(pos, rot, lens=50):
    cam = sc.camera; cam.location = pos; cam.rotation_euler = [math.radians(a) for a in rot]; cam.data.lens = lens
CAM_WEB = ((0.05, -2.3, 0.44), (88, 0, 0), 62)             # como se ve en la web
CAM_LADO = ((2.0, -1.15, 0.44), (88, 0, 60), 62)           # tres cuartos de lado
CAM_CARA = ((0.13, -1.4, 0.47), (89, 0, 8), 85)
def shot(path, size):
    sc.render.resolution_x = sc.render.resolution_y = size; sc.render.filepath = path
    sc.display.shading.color_type = "TEXTURE"; sc.display.shading.light = "STUDIO"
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
    slot_assign(None); _ctx.__exit__(None, None, None)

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
