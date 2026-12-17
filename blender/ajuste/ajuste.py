# Ajuste de los accesorios de Canelita sobre cada mascota, con las mallas de verdad.
# Se lanza en segundo plano:  blender -b --factory-startup --python ajuste.py -- <carpeta ajuste> <modo> [mascotas]
#   modo «medir»:   pone cada accesorio como lo pone la web (params.json + anclas.json + cambios.json si existe), mide cuánto
#                   flota o se mete en el animal y saca dos fotos (de frente y de lado) de cada combinación.
#   modo «ajustar»: además busca, para cada mascota y accesorio, la altura (o el tamaño, en lo del cuello) que lo deja apoyado
#                   sin atravesar, y lo guarda en cambios.json.
# params.json sale de la web con extrae.mjs; anclas.json son los huesos de anclaje de cada mascota en reposo, sacados de la web.
import bpy, sys, os, json, math, time, re
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
D, MODO = argv[0], argv[1]
PETS = argv[2].split(',') if len(argv) > 2 and argv[2] else ['leon', 'chihuahua', 'negro', 'pinguino']
SOLO = set(argv[3].split(',')) if len(argv) > 3 and argv[3] else None          # solo estos accesorios (p. ej. cabeza_lana)
FASE = argv[4] if len(argv) > 4 else MODO
EXTRA = json.loads(argv[6]) if len(argv) > 6 and argv[6] else {}
WEB = os.path.abspath(os.path.join(D, '..', '..', '..', 'canelita-web'))
ASSETS = os.path.join(WEB, 'cliente', 'assets')
P = json.load(open(os.path.join(D, 'params.json'), encoding='utf-8'))
A = json.load(open(os.path.join(D, 'anclas.json'), encoding='utf-8'))
CAMBIOS_F = os.path.join(D, argv[5] if len(argv) > 5 and argv[5] else 'cambios.json')
CAMBIOS = json.load(open(CAMBIOS_F, encoding='utf-8')) if os.path.exists(CAMBIOS_F) else {}
REGLAS = json.load(open(os.path.join(D, 'reglas.json'), encoding='utf-8'))
FOTOS = os.path.join(D, 'fotos', FASE)
os.makedirs(FOTOS, exist_ok=True)

C = Matrix.Rotation(math.radians(90), 4, 'X'); Ci = C.inverted()          # de la escena de la web (Y arriba) a Blender (Z arriba)
DEG = math.pi / 180

def m4(e):                                     # matriz de three.js (por columnas) → mathutils
    return Matrix([[e[0], e[4], e[8], e[12]], [e[1], e[5], e[9], e[13]], [e[2], e[6], e[10], e[14]], [e[3], e[7], e[11], e[15]]])

def q3(v):
    return Quaternion((v[3], v[0], v[1], v[2]))

def params(pet, slot, item):
    i0 = P['WEAR_ITEM'].get(slot + '_' + item, {})
    it = {k: v for k, v in i0.items() if k != 'pet'}
    it.update((i0.get('pet') or {}).get(pet, {}))
    it.update(CAMBIOS.get(pet, {}).get(slot + '_' + item, {}))
    return it

def ajuste_sitio(pet, slot):
    f = dict(P['WEAR_FIT'][pet][slot]); f.update(CAMBIOS.get(pet, {}).get('_fit', {}).get(slot, {}))
    return f

def unidad(pet, slot):
    s = ajuste_sitio(pet, slot)['s']
    return (s[0] + s[1]) / 2 if isinstance(s, list) else s

POSE = {}                                       # hueso de anclaje en la postura en que se mide (sentado), en la escena de la web

def matriz(pet, slot, it, reposo=False):
    """Lo mismo que dress() en la web: matriz del accesorio en la escena de la web."""
    f = P['WEAR_FIT'][pet][slot] if reposo else ajuste_sitio(pet, slot); s = f['s']; a = A[pet]['slots'][slot]
    u = (s[0] + s[1]) / 2 if isinstance(s, list) else s; k = it.get('k') or 1; io = it.get('o') or [0, 0, 0]
    ox, oy, oz = f['o'][0] + io[0] * u, f['o'][1] + io[1] * u, f['o'][2] + io[2] * u
    fix = q3(a['fix']); q = fix.copy()
    if it.get('lado') and f.get('R'):
        an = it['lado'] * DEG; ox += f['R'] * math.sin(an); oz += f['R'] * (math.cos(an) - 1)
        q = q @ Quaternion((0, 0, 1), -an)
    if it.get('giro'):
        q = q @ Quaternion((0, 1, 0), it['giro'] * DEG)
    if it.get('rol'):
        q = q @ Quaternion((0, 0, 1), -it['rol'] * DEG)
    g = (f.get('g') or 0) + (it.get('g') or 0) * DEG
    if g:
        q = q @ Quaternion((1, 0, 0), g)
    pos = fix @ Vector((ox, oz, -oy))
    sc = Vector((s[0] * k, u * k, s[1] * k)) if isinstance(s, list) else Vector((s * k,) * 3)
    B = m4(a['B']) if reposo or (pet, slot) not in POSE else POSE[(pet, slot, 'pecho') if it.get('pecho') and (pet, slot, 'pecho') in POSE else (pet, slot)]
    return B @ Matrix.LocRotScale(pos, q, sc)

def mundo(M3):
    return C @ M3 @ Ci

# ---------- escena ----------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_object_outline = False; sh.show_shadows = True
sc.display.shadow_focus = 0.3
sc.render.resolution_x = sc.render.resolution_y = 260
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new('W')
sc.render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.clip_start = 0.01; cam.data.clip_end = 20

# accesorios: se cargan una vez; de cada uno se guardan sus vértices en su propio espacio
bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, 'accesorios', 'accesorios.glb'))
RAIZ = {}
for ob in list(bpy.data.objects):
    if re.fullmatch(r'(cabeza|cara|cuello)_[a-z0-9]+', ob.name):
        RAIZ[ob.name] = ob
for ob in RAIZ.values():                       # sin padre, para poder colocarlas a mano
    mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = mw
bpy.context.view_layer.update()

def arbol(r):
    out = [r]
    for ch in r.children_recursive:
        out.append(ch)
    return out

def movil(ob, r):
    x = ob
    while x is not None:
        if '__' in x.name:
            return True
        if x == r:
            return False
        x = x.parent
    return False

rng = np.random.default_rng(7)
VERT, NORM = {}, {}
for name, r in RAIZ.items():
    ri = r.matrix_world.inverted()
    est, mov, nor = [], [], []
    for ob in arbol(r):
        if ob.type != 'MESH':
            continue
        m = np.array(ri @ ob.matrix_world)
        v = np.array([x.co for x in ob.data.vertices])
        if not len(v):
            continue
        w = v @ m[:3, :3].T + m[:3, 3]
        if movil(ob, r):
            mov.append(w)
        else:
            n = np.array([x.normal for x in ob.data.vertices]) @ np.linalg.inv(m[:3, :3])   # normales al espacio del accesorio
            n /= np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
            est.append(np.hstack([w, n]))
    est = np.unique(np.round(np.concatenate(est), 6), axis=0) if est else np.zeros((0, 6))
    mov = np.concatenate(mov) if mov else np.zeros((0, 3))
    if len(est) > 1600:
        est = est[rng.choice(len(est), 1600, replace=False)]
    if len(mov) > 600:
        mov = mov[rng.choice(len(mov), 600, replace=False)]
    VERT[name] = (est[:, :3], mov)
    NORM[name] = est[:, 3:]
MOVS = {}                                       # colgantes y telas: su pivote y sus vértices, en el espacio del accesorio
for name, r in RAIZ.items():
    ri = r.matrix_world.inverted(); lst = []
    for ob in arbol(r):
        if re.search(r'__(cuelga|tela)\d+$', ob.name):
            piv = np.array((ri @ ob.matrix_world).translation)
            vs = []
            for o2 in [ob] + list(ob.children_recursive):
                if o2.type == 'MESH':
                    m = np.array(ri @ o2.matrix_world); v = np.array([x.co for x in o2.data.vertices]); vs.append(v @ m[:3, :3].T + m[:3, 3])
            if vs:
                v = np.concatenate(vs); v = v[::max(1, len(v) // 500)]
                lst.append((ob.name, piv, v))
    MOVS[name] = lst
for ob in bpy.data.objects:
    if ob.name.split('.')[0] in ('cam',):
        continue
    ob.hide_render = True
TODO_ACC = set(bpy.data.objects)

def ver(r, si):
    for ob in arbol(r):
        ob.hide_render = not si

def coloca(r, M3):
    r.matrix_world = mundo(M3)

def puntos_frente(name, Mb, frac):
    est, _ = VERT[name]
    est = est[est[:, 1] <= np.quantile(est[:, 1], frac)]          # sin las patillas: lo de delante (Y = atrás)
    m = np.array(Mb)
    return est @ m[:3, :3].T + m[:3, 3]

def borde(name, regla):
    """Índices del borde de abajo: lo más bajo, sin las caras de debajo (que quedan tapadas) y, si hay «radio», sin el ala."""
    est = VERT[name][0]; n = NORM[name]
    z = est[:, 2]; zmin = z.min(); alto = z.max() - zmin
    sel = n[:, 2] > -0.35
    if regla.get('radio'):
        sel &= np.hypot(est[:, 0], est[:, 1]) <= regla['radio']
    zz = z[sel].min() if sel.any() else zmin
    sel &= z <= zz + regla.get('banda', 0.12) * alto
    return np.nonzero(sel)[0]

def puntos(name, Mb):
    m = np.array(Mb)
    est, mov = VERT[name]
    f = lambda v: v @ m[:3, :3].T + m[:3, 3]
    return f(est), f(mov)

# ---------- mascotas ----------
POSTURA = tuple(EXTRA.get('_postura', ('canelita_sentado', 0.1)))
def carga_mascota(pet):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, pet + '_canelita.glb'))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    arm = next(o for o in nuevos if o.type == 'ARMATURE')
    for b in arm.pose.bones:
        b.matrix_basis.identity()
    act = bpy.data.actions.get(POSTURA[0])
    if act:                                   # la postura en la que más se la ve: sentada
        if not arm.animation_data:
            arm.animation_data_create()
        arm.animation_data.action = act
        sc.frame_set(int(act.frame_range[0] + (act.frame_range[1] - act.frame_range[0]) * POSTURA[1]))
    else:
        print('SIN POSTURA', pet)
    bpy.context.view_layer.update()
    for slot in A[pet]['slots']:
        pb = arm.pose.bones.get('ancla_' + slot)
        if not pb:
            continue
        delta = (arm.matrix_world @ pb.matrix) @ (arm.matrix_world @ pb.bone.matrix_local).inverted()
        POSE[(pet, slot)] = Ci @ delta @ C @ m4(A[pet]['slots'][slot]['B'])
        pe = arm.pose.bones.get('head_01')
        if pe and pe.parent:                     # «pecho»: lo que va sujeto al lomo (el padre de head_01) y no al cuello
            dp = (arm.matrix_world @ pe.parent.matrix) @ (arm.matrix_world @ pe.parent.bone.matrix_local).inverted()
            POSE[(pet, slot, 'pecho')] = Ci @ dp @ C @ m4(A[pet]['slots'][slot]['B'])
    dg = bpy.context.evaluated_depsgraph_get()
    vs, ps, off, es, mel = [], [], 0, [], []
    for o in nuevos:
        if o.type != 'MESH' or not any(m.type == 'ARMATURE' for m in o.modifiers):
            continue
        e = o.evaluated_get(dg); me = e.to_mesh()
        mw = np.array(o.matrix_world)
        v = np.array([x.co for x in me.vertices]); v = v @ mw[:3, :3].T + mw[:3, 3]
        vs.append(v); ps += [[i + off for i in p.vertices] for p in me.polygons]
        es.append(np.array([ed.vertices[:] for ed in me.edges]) + off)
        gm = {g.index for g in o.vertex_groups if g.name.startswith('mane')}      # la melena cuelga de sus propios huesos
        mel.append(np.array([sum(g.weight for g in x.groups if g.group in gm) > 0.25 for x in o.data.vertices]))
        off += len(v)
        e.to_mesh_clear()
    global ARISTAS, MELENA
    ARISTAS, MELENA = np.concatenate(es), np.concatenate(mel)
    for o in nuevos:
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers):
            o.hide_render = True  
    V = np.concatenate(vs)
    bvh = BVHTree.FromPolygons([tuple(x) for x in V], ps)
    return nuevos, V, bvh

def firmadas(bvh, pts):
    out = np.empty(len(pts))
    for i, p in enumerate(pts):
        loc, nor, idx, dist = bvh.find_nearest(Vector(p))
        if loc is None:
            out[i] = 9; continue
        d = Vector(p) - loc
        out[i] = dist if d.dot(nor) >= 0 else -dist
    return out

def mide(bvh, name, Mb):
    est, mov = puntos(name, Mb)
    se = firmadas(bvh, est) if len(est) else np.array([9.0])
    sm = firmadas(bvh, mov) if len(mov) else np.array([9.0])
    return {'p3': float(np.percentile(se, 3)), 'min': float(se.min()), 'dentro': float((se < -0.006).mean()),
            'hondo': float((se < -0.02).mean()), 'mov_dentro': float((sm < -0.006).mean()) if len(mov) else 0.0}

# cámara de cada sitio: punto al que mira (en la escena de la web, relativo al ancla) y tamaño del encuadre
ENC = {'cabeza': ((0, -0.02, 0), 0.62), 'cara': ((0, -0.02, 0), 0.5), 'cuello': ((0, -0.06, 0), 0.66)}

def foto(pet, slot, item, H):
    b = [x for col in zip(*[list(r) for r in POSE[(pet, slot)]]) for x in col] if (pet, slot) in POSE else A[pet]['slots'][slot]['B']
    off, esc = ENC[slot]
    t3 = Vector((b[12] + off[0] * H, b[13] + off[1] * H + (0.13 * H if slot == 'cabeza' else 0), b[14] + off[2] * H))
    t = (C @ t3.to_4d()).to_3d()
    cam.data.ortho_scale = esc * H
    rutas = []
    for vista, dirc in (('f', Vector((0.12, -1, 0.1))), ('l', Vector((1, -0.25, 0.06)))):
        dirc.normalize()
        cam.location = t + dirc * 3
        cam.rotation_euler = (-dirc).to_track_quat('-Z', 'Y').to_euler()
        ruta = os.path.join(FOTOS, '%s_%s_%s_%s.png' % (pet, slot, item, vista))
        sc.render.filepath = ruta
        bpy.ops.render.render(write_still=True)
        rutas.append(ruta)
    return rutas

def lista():
    for slot, items in P['WEAR'].items():
        for item in items:
            if SOLO and (slot + '_' + item) not in SOLO:
                continue
            yield slot, item

# ---------- búsqueda del ajuste ----------
def direccion(pet, slot, it):
    """Hacia dónde se mueve el accesorio para apoyarlo, en las medidas del modelo [derecha, atrás, arriba]."""
    if slot == 'cara':
        return Vector((0, 1, 0))
    f = ajuste_sitio(pet, slot)
    q = Quaternion()
    if it.get('lado') and f.get('R'):
        q = q @ Quaternion((0, 0, 1), -it['lado'] * DEG)
    d3 = q @ Vector((0, -1, 0))                   # recto hacia abajo (solo se tuerce con «lado»): la inclinación no cuenta                   # abajo, en el espacio del hueso (Y arriba)
    return Vector((d3.x, -d3.z, d3.y))            # → [derecha, atrás, arriba]

def busca(f, lo, hi, n=22):
    """f(lo) > 0 > f(hi): bisección."""
    flo, fhi = f(lo), f(hi)
    if flo <= 0:
        return lo, False
    if fhi >= 0:
        return hi, False
    for _ in range(n):
        m = (lo + hi) / 2
        if f(m) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2, True

def ajusta(pet, slot, item, bvh, H):
    key = slot + '_' + item
    regla = REGLAS.get(key, {})
    regla = {**REGLAS.get('_' + slot, {}), **REGLAS.get(pet + ':_' + slot, {}), **regla, **REGLAS.get(pet + ':' + key, {})}
    if regla.get('modo') == 'nada':
        return None
    it = params(pet, slot, item)
    objetivo = regla.get('meta', -0.005) * H
    pc = regla.get('pc', 3)
    r = RAIZ[key]

    idx = borde(key, regla) if slot == 'cabeza' and not regla.get('diadema') else None
    if regla.get('diadema'):                                   # diadema: la cinta, que baja por los lados, pegada a la cabeza
        est0 = VERT[key][0]; idx = np.nonzero(est0[:, 2] < np.quantile(est0[:, 2], 0.35))[0]
    def contacto(it2):
        if idx is not None:
            est, _ = puntos(key, mundo(matriz(pet, slot, it2)))
            return float(np.percentile(firmadas(bvh, est[idx]), regla.get('pcb', 30)))
        if regla.get('frente'):
            est = puntos_frente(key, mundo(matriz(pet, slot, it2)), regla['frente'])
        else:
            est, _ = puntos(key, mundo(matriz(pet, slot, it2)))
        return float(np.percentile(firmadas(bvh, est), pc))

    if regla.get('modo') == 'talla':                           # anillos del cuello: cambia el tamaño hasta abrazar
        k0 = it.get('k') or 1
        lo, hi = regla.get('rango', [0.7, 1.5])
        m, ok = busca(lambda x: objetivo - contacto({**it, 'k': k0 * x}), lo, hi)
        return {'k': round(k0 * m, 3)}, ok
    d = direccion(pet, slot, it)
    u = unidad(pet, slot)
    io = list(it.get('o') or [0, 0, 0])
    def g(t):                                                  # t en medidas de la escena: >0 acerca
        it2 = dict(it); it2['o'] = [io[i] + d[i] * t / u for i in range(3)]
        return contacto(it2) - objetivo
    lim = regla.get('lim', 0.14) * H
    t, ok = busca(g, -lim, lim)
    if not ok:                                                 # sin solución clara: se deja como estaba (se revisa a mano)
        return {}, False
    return {'o': [round(io[i] + d[i] * t / u, 3) for i in range(3)]}, ok

def nelder(f, x0, paso, n=160):
    x0 = np.array(x0, float); N = len(x0)
    S = [x0] + [x0 + np.eye(N)[i] * paso[i] for i in range(N)]
    F = [f(x) for x in S]
    for _ in range(n):
        o = np.argsort(F); S = [S[i] for i in o]; F = [F[i] for i in o]
        c = np.mean(S[:-1], axis=0)
        xr = c + (c - S[-1]); fr = f(xr)
        if fr < F[0]:
            xe = c + 2 * (c - S[-1]); fe = f(xe)
            S[-1], F[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < F[-2]:
            S[-1], F[-1] = xr, fr
        else:
            xc = c + 0.5 * (S[-1] - c); fc = f(xc)
            if fc < F[-1]:
                S[-1], F[-1] = xc, fc
            else:
                S = [S[0]] + [S[0] + 0.5 * (x - S[0]) for x in S[1:]]; F = [F[0]] + [f(x) for x in S[1:]]
    i = int(np.argmin(F)); return S[i], F[i]

def ajusta_cuello(pet, bvh, H, ref='collar'):
    """El anillo del cuello de cada mascota: altura, avance, inclinación y tamaño (ancho y fondo) para que abrace el cuello."""
    f0 = ajuste_sitio(pet, 'cuello'); key = 'cuello_' + ref
    meta = REGLAS.get('_anillo', {}).get('meta', -0.004) * H
    s0 = f0['s']; o0 = f0['o']; g0 = f0.get('g') or 0
    def fit(x):
        return {'s': [s0[0] * x[0], s0[1] * x[1]], 'o': [o0[0], o0[1] + x[2] * H, o0[2] + x[3] * H], 'g': g0 + x[4]}
    def coste(x):
        if not (0.55 < x[0] < 1.6 and 0.55 < x[1] < 1.6 and abs(x[2]) < 0.1 and abs(x[3]) < 0.1 and abs(x[4]) < 0.9):
            return 9
        CAMBIOS.setdefault(pet, {}).setdefault('_fit', {})['cuello'] = fit(x)
        est, _ = puntos(key, mundo(matriz(pet, 'cuello', {})))
        sd = firmadas(bvh, est)
        e = np.sort(np.abs(sd - meta))[: int(len(sd) * 0.85)]
        return float(e.mean() + 3 * max(0, (meta - 0.01 * H) - np.percentile(sd, 2)))
    guarda = CAMBIOS.get(pet, {}).get('_fit', {}).get('cuello')
    x, c = nelder(coste, [1, 1, 0, 0, 0], [0.12, 0.12, 0.02, 0.02, 0.2])
    CAMBIOS.setdefault(pet, {}).setdefault('_fit', {})['cuello'] = {k: (v if k != 's' and k != 'o' else [round(z, 4) for z in v]) for k, v in fit(x).items()}
    CAMBIOS[pet]['_fit']['cuello']['g'] = round(CAMBIOS[pet]['_fit']['cuello']['g'], 4)
    print('CUELLO', pet, CAMBIOS[pet]['_fit']['cuello'], 'coste %.4f -> %.4f' % (coste([1, 1, 0, 0, 0]) if False else 0, c))

if MODO == 'geo':
    for name in sorted(RAIZ):
        if not name.startswith('cabeza'):
            continue
        est = VERT[name][0]; n = NORM[name]; z = est[:, 2]; r = np.hypot(est[:, 0], est[:, 1])
        if not len(z):
            print('GEO %-18s sin vértices fijos (%d móviles)' % (name, len(VERT[name][1]))); continue
        low = z <= z.min() + 0.12 * (z.max() - z.min())
        print('GEO %-18s z %.2f..%.2f  r max %.2f  r(bajos) %.2f..%.2f  abajo %.0f%%' % (name, z.min(), z.max(), r.max(), r[low].min(), r[low].max(), 100 * (n[:, 2] < -0.5).mean()))
    raise SystemExit

def corte(V, c, ex, ey, ez, usar, rmax, nb=72):
    """Contorno del cuerpo cortado por el plano del anillo: para cada dirección, el punto más cercano al centro."""
    sd = (V - c) @ ez
    a, b = ARISTAS[:, 0], ARISTAS[:, 1]
    ok = usar[a] & usar[b] & (sd[a] * sd[b] < 0)
    a, b = a[ok], b[ok]; t = sd[a] / (sd[a] - sd[b])
    Pp = V[a] + (V[b] - V[a]) * t[:, None]
    u, w = (Pp - c) @ ex, (Pp - c) @ ey
    r, th = np.hypot(u, w), np.arctan2(w, u)
    k = r < rmax
    u, w, r, th = u[k], w[k], r[k], th[k]
    bi = ((th + np.pi) / (2 * np.pi) * nb).astype(int) % nb
    cu, cw = [], []
    for i in range(nb):
        m = bi == i
        if m.any():
            j = np.argmin(np.where(m, r, 9)); cu.append(u[j]); cw.append(w[j])
    return np.array(cu), np.array(cw)

def elipse(u, w):
    X = np.stack([u * u, w * w, u, w], 1)
    p = np.linalg.lstsq(X, np.ones(len(u)), rcond=None)[0]
    A_, B_, C_, D_ = p
    u0, w0 = -C_ / (2 * A_), -D_ / (2 * B_)
    F = 1 + C_ * C_ / (4 * A_) + D_ * D_ / (4 * B_)
    return u0, w0, math.sqrt(max(1e-9, F / A_)), math.sqrt(max(1e-9, F / B_))

def ajusta_anillo(pet, V, H):
    """El anillo del cuello abraza el cuello de verdad: se corta el cuerpo con el plano del collar y se le ajusta una elipse."""
    RG = {**REGLAS.get('_anillo', {}), **EXTRA}
    rp = RG.get(pet, {})
    f0 = dict(ajuste_sitio(pet, 'cuello'))
    usar = ~MELENA if rp.get('sin_melena') else np.ones(len(V), bool)
    CAMBIOS.setdefault(pet, {}).setdefault('_fit', {})['cuello'] = f0
    def marco(g):
        f0['g'] = g
        Mb = mundo(matriz(pet, 'cuello', {}))
        ex, ey, ez = (Mb.col[i].to_3d().normalized() for i in range(3))
        c = Mb.translation + ez * rp.get('dz', 0) * H + ey * rp.get('dy', 0) * H
        return Mb, c, ex, ey, ez
    if 'g' in rp:
        f0['g'] = rp['g']
    else:                                                      # inclinación: la del corte más estrecho (perpendicular al cuello)
        mejor = None
        for g in np.arange(-0.9, 0.91, 0.1):
            Mb, c, ex, ey, ez = marco(float(g))
            u, w = corte(V, np.array(c), np.array(ex), np.array(ey), np.array(ez), usar, rp.get('rmax', 0.25) * H)
            if len(u) < 40:
                continue
            u0, w0, a, b = elipse(u, w)
            if mejor is None or a * b < mejor[0]:
                mejor = (a * b, float(g))
        f0['g'] = mejor[1] if mejor else (f0.get('g') or 0)
    Mb = mundo(matriz(pet, 'cuello', {}))
    c0 = Mb.translation.copy()
    ex, ey, ez = (Mb.col[i].to_3d().normalized() for i in range(3))
    c = c0 + ez * rp.get('dz', 0) * H + ey * rp.get('dy', 0) * H
    cn, ex_, ey_, ez_ = (np.array(x) for x in (c, ex, ey, ez))
    for _ in range(3):                                         # el centro se recoloca y se vuelve a cortar
        u, w = corte(V, cn, ex_, ey_, ez_, usar, rp.get('rmax', 0.25) * H)
        if len(u) < 30:
            print('ANILLO', pet, 'contorno pobre', len(u)); return
        u0, w0, a, b = elipse(u, w)
        cn = cn + u0 * ex_ + w0 * ey_
    gap = RG.get('meta', -0.003) * H
    s0, s1 = a + gap, b + gap
    d = Ci @ Vector(cn - np.array(c0)).to_4d().to_3d() if False else (Ci.to_3x3() @ Vector(cn - np.array(c0)))
    Bp = POSE.get((pet, 'cuello'), m4(A[pet]['slots']['cuello']['B']))
    v = q3(A[pet]['slots']['cuello']['fix']).inverted() @ (Bp.to_3x3().normalized().inverted() @ d)
    o = [f0['o'][0] + v.x, f0['o'][1] - v.z, f0['o'][2] + v.y]
    fit = {'s': [round(s0, 4), round(s1, 4)], 'o': [round(x, 4) for x in o]}
    if f0.get('g'):
        fit['g'] = round(f0['g'], 4)
    CAMBIOS[pet]['_fit']['cuello'] = fit
    print('AJUSTE ANILLO', pet, fit, 'contorno', len(u), 'radios %.3f %.3f' % (a, b))

def ajusta_aro(pet, key, V, H):
    """Un aro (el flotador) alrededor del cuerpo: tamaño y centro según el corte del cuerpo en su plano."""
    rg = {**REGLAS.get(key, {}), **EXTRA.get(key, {})}
    slot, item = key.split('_', 1)
    it = params(pet, slot, item); k0 = it.get('k') or 1
    if rg.get('girar', True):                                  # inclinación: la del corte más estrecho (perpendicular al cuerpo)
        mejor = None
        for gd in range(-45, 46, 5):
            for rd in range(-45, 46, 5):
                Mb = mundo(matriz(pet, slot, {**it, 'g': gd, 'rol': rd}))
                ex, ey, ez = (np.array(Mb.col[i].to_3d().normalized()) for i in range(3))
                u, w = corte(V, np.array(Mb.translation), ex, ey, ez, np.ones(len(V), bool), rg.get('rmax', 0.4) * H)
                if len(u) < 50:
                    continue
                _, _, a, b = elipse(u, w)
                if mejor is None or a * b < mejor[0]:
                    mejor = (a * b, gd, rd)
        if mejor:
            it['g'], it['rol'] = mejor[1], mejor[2]
    Mb = mundo(matriz(pet, slot, it))
    ex, ey, ez = (Mb.col[i].to_3d().normalized() for i in range(3))
    c0 = np.array(Mb.translation); cn = c0.copy()
    for _ in range(3):
        u, w = corte(V, cn, np.array(ex), np.array(ey), np.array(ez), np.ones(len(V), bool), rg.get('rmax', 0.4) * H)
        if len(u) < 30:
            print('AJUSTE ARO', pet, 'contorno pobre', len(u)); return
        u0, w0, a, b = elipse(u, w)
        cn = cn + u0 * ex + w0 * ey
    f = ajuste_sitio(pet, slot); s = f['s']; sx, sy = (s[0], s[1]) if isinstance(s, list) else (s, s)
    rin = rg.get('rin', 0.92); hueco = rg.get('hueco', 0.004) * H
    k = max((a + hueco) / (rin * sx), (b + hueco) / (rin * sy))
    d = Ci.to_3x3() @ Vector(cn - c0)
    Bp = POSE.get((pet, slot, 'pecho') if it.get('pecho') else (pet, slot))
    v = q3(A[pet]['slots'][slot]['fix']).inverted() @ (Bp.to_3x3().normalized().inverted() @ d)
    u_ = unidad(pet, slot); io = it.get('o') or [0, 0, 0]
    o = [io[0] + v.x / u_, io[1] - v.z / u_, io[2] + v.y / u_]
    CAMBIOS.setdefault(pet, {}).setdefault(key, {}).update({'k': round(k, 3), 'o': [round(x, 3) for x in o], 'g': it.get('g', 0), 'rol': it.get('rol', 0)})
    print('AJUSTE ARO', pet, key, CAMBIOS[pet][key], 'radios %.3f %.3f' % (a, b))

def ajusta_colgar(pet, key, bvh):
    """Hasta dónde puede ir un colgante hacia el cuerpo sin meterse: el giro (en grados, + = hacia atrás) que lo deja apoyado."""
    slot, item = key.split('_', 1)
    it = params(pet, slot, item); Mb = np.array(mundo(matriz(pet, slot, it)))
    tope = None
    for nombre, piv, v in MOVS.get(key, []):
        def dentro(gd):
            a = math.radians(gd); R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
            w = (v - piv) @ R.T + piv; w = w @ Mb[:3, :3].T + Mb[:3, 3]
            return float((firmadas(bvh, w) < -REGLAS.get('_colgar', {}).get('hondo', 0.003)).mean())
        if dentro(0) < 0.04:                                   # libre: puede irse hacia atrás hasta tocar
            t = 0
            for gd in range(5, 61, 5):
                if dentro(gd) >= 0.04:
                    break
                t = gd
        else:                                                  # metido: hacia delante hasta que quede fuera
            t = -90
            for gd in range(-5, -91, -5):
                if dentro(gd) < 0.04:
                    t = gd; break
        tope = t if tope is None else min(tope, t)
    if tope is not None:
        CAMBIOS.setdefault(pet, {}).setdefault(key, {})['tope'] = tope
        print('AJUSTE COLGAR', pet, key, tope)

def ajusta_despegar(pet, key, bvh, H):
    """Aleja un accesorio en una dirección (p. ej. las alas hacia atrás) hasta que no se meta en el cuerpo."""
    rg = {**REGLAS.get(key, {}), **EXTRA.get(key, {})}
    slot, item = key.split('_', 1)
    it = params(pet, slot, item); io = list(it.get('o') or [0, 0, 0]); d = rg.get('dir', [0, 1, 0])
    for t in np.arange(0, rg.get('max', 1.5) + 1e-6, 0.05):
        it2 = {**it, 'o': [io[i] + d[i] * t for i in range(3)]}
        est, mov = puntos(key, mundo(matriz(pet, slot, it2)))
        pts = np.concatenate([est, mov]) if len(mov) else est
        if float((firmadas(bvh, pts) < -0.004).mean()) < rg.get('thr', 0.02):
            break
    CAMBIOS.setdefault(pet, {}).setdefault(key, {})['o'] = [round(x, 3) for x in it2['o']]
    print('AJUSTE DESPEGAR', pet, key, it2['o'], 't=%.2f' % t)

# ---------- trabajo ----------
res = {}
t0 = time.time()
for pet in PETS:
    nuevos, V, bvh = carga_mascota(pet)
    box = A[pet]['box']; H = box[4] - box[1]
    res[pet] = {}
    if MODO == 'cuello':
        ajusta_cuello(pet, bvh, H)
    if MODO == 'anillo':
        ajusta_anillo(pet, V, H)
    if MODO == 'aro':
        for key in (SOLO or []):
            ajusta_aro(pet, key, V, H)
    if MODO == 'colgar':
        for key in (SOLO or []):
            ajusta_colgar(pet, key, bvh)
    if MODO == 'despegar':
        for key in (SOLO or []):
            ajusta_despegar(pet, key, bvh, H)
    for slot, item in lista():
        key = slot + '_' + item
        if key not in RAIZ:
            print('FALTA', key); continue
        if MODO == 'ajustar' or (MODO == 'cuello' and slot == 'cuello'):
            out = ajusta(pet, slot, item, bvh, H)
            if out:
                cam_, ok = out
                CAMBIOS.setdefault(pet, {}).setdefault(key, {}).update(cam_)
                res[pet].setdefault(key, {})['ok'] = ok
        it = params(pet, slot, item)
        M3 = matriz(pet, slot, it)
        r = RAIZ[key]
        coloca(r, M3)
        res[pet].setdefault(key, {}).update(mide(bvh, key, mundo(M3)))
        res[pet][key]['it'] = it
        if '--sinfotos' not in argv:
            ver(r, True); foto(pet, slot, item, H); ver(r, False)
    # comprobación: la fórmula da lo mismo que la web
    for key, e in A[pet]['test'].items():
        sl, itn = key.split('_', 1)
        i0 = P['WEAR_ITEM'].get(key, {})
        base = {k: v for k, v in i0.items() if k != 'pet'}; base.update((i0.get('pet') or {}).get(pet, {}))
        M, E = matriz(pet, sl, base, reposo=True), m4(e)
        err = max(abs(M[i][j] - E[i][j]) for i in range(4) for j in range(4))
        print('PRUEBA', pet, key, 'error %.2e' % err)
    for o in nuevos:
        bpy.data.objects.remove(o, do_unlink=True)
    print('MASCOTA', pet, 'en %.0f s' % (time.time() - t0))

if MODO in ('ajustar', 'cuello', 'anillo', 'aro', 'colgar', 'despegar'):
    json.dump(CAMBIOS, open(CAMBIOS_F, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
json.dump(res, open(os.path.join(D, 'medidas_%s.json' % FASE), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('FIN %.0f s' % (time.time() - t0))
