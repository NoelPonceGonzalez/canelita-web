# Accesorios de Canelita, hechos por código. Uso: blender -b --factory-startup --python accesorios.py -- <carpeta de salida>
# Cada accesorio es un objeto con el origen en su punto de anclaje, Z arriba y el frente hacia -Y, en medidas «unidad»:
#   cabeza_*  la unidad es el radio de la coronilla; el origen, el punto más alto de la cabeza
#   cara_*    la unidad es la distancia entre los ojos; el origen, entre los ojos, sobre la cara
#   cuello_*  la unidad es el radio del cuello; el origen, el centro del cuello
# La web los escala y coloca en cada mascota (huesos ancla_cabeza, ancla_cara y ancla_cuello).
import bpy, bmesh, sys, os, math
from mathutils import Matrix, Vector
OUT = sys.argv[sys.argv.index("--") + 1]; os.makedirs(os.path.join(OUT, "miniaturas"), exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
MATS = {}
def mat(hexa, rough=0.55):
    if hexa in MATS: return MATS[hexa]
    if hexa.startswith("x#"):                                        # cristal: la web lo hace transparente (material «accx_…»)
        m = mat(hexa[1:], 0.15); c = m.copy(); c.name = "accx_" + hexa[2:]; MATS[hexa] = c; return c
    c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]; lin = [((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c]
    m = bpy.data.materials.new("acc_" + hexa[1:]); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = 0
    m.diffuse_color = (*lin, 1); MATS[hexa] = m; return m
class Pieza:
    def __init__(self, nombre): self.bm = bmesh.new(); self.nombre = nombre; self.mats = []; self.hijos = []; self.pivote = None
    # Pieza hija que se mueve en la web: tipo gira, muelle, cuelga, tela, aletea, flota, brilla, llama, barre o gota. Su geometría se
    # escribe con el origen en «pivote» (el punto sobre el que se mueve), en coordenadas de la pieza madre.
    def hijo(self, tipo, pivote=(0, 0, 0)):
        h = Pieza(f"{self.nombre}__{tipo}{len(self.hijos)}"); h.pivote = Vector(pivote); self.hijos.append(h); return h
    def _mi(self, color):
        m = mat(color)
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def _add(self, geom, color, M):
        mi = self._mi(color); vs = [g for g in geom if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.transform(self.bm, matrix=M, verts=vs)
        for f in {f for v in vs for f in v.link_faces}: f.material_index = mi; f.smooth = True
    def esfera(self, color, r, loc=(0, 0, 0), esc=(1, 1, 1), rot=None, medio=False):
        gr = r * max(esc) >= 0.3
        g = bmesh.ops.create_uvsphere(self.bm, u_segments=24 if gr else 14, v_segments=14 if gr else 8, radius=r)["verts"]
        if medio:
            abajo = [v for v in g if v.co.z < -1e-5]; bmesh.ops.delete(self.bm, geom=abajo, context="VERTS"); g = [v for v in g if v.is_valid]
        self._add(g, color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*esc, 1)))
    def cono(self, color, r1, r2, h, loc=(0, 0, 0), rot=None, seg=28, esc=(1, 1, 1)):
        g = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h)["verts"]
        self._add(g, color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*esc, 1)))
    def toro(self, color, R, r, loc=(0, 0, 0), rot=None, esc=(1, 1, 1), seg=40, sub=10, giro=0.0):
        vs = [[self.bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
               for b in (2 * math.pi * j / sub for j in range(sub))] for a in (giro + 2 * math.pi * i / seg for i in range(seg))]
        for i in range(seg):
            for j in range(sub): self.bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sub], vs[i][(j + 1) % sub]))
        self._add([v for row in vs for v in row], color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*esc, 1)))
    def correa(self, color, R, alto, grueso, loc=(0, 0, 0), seg=56, sub=16, p=0.35):
        # correa plana alrededor del cuello (radio interior R - grueso/2): sección casi rectangular con las esquinas redondeadas
        sec = [(grueso / 2 * math.copysign(abs(math.cos(b)) ** p, math.cos(b)), alto / 2 * math.copysign(abs(math.sin(b)) ** p, math.sin(b)))
               for b in (2 * math.pi * j / sub for j in range(sub))]
        vs = [[self.bm.verts.new(((R + x) * math.cos(a), (R + x) * math.sin(a), z)) for x, z in sec] for a in (2 * math.pi * i / seg for i in range(seg))]
        for i in range(seg):
            for j in range(sub): self.bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sub], vs[i][(j + 1) % sub]))
        self._add([v for row in vs for v in row], color, Matrix.Translation(loc))
    def prisma(self, color, pts, grosor, loc=(0, 0, 0), rot=None):           # polígono en XZ, con grosor en Y
        a = [self.bm.verts.new((x, -grosor / 2, z)) for x, z in pts]; b = [self.bm.verts.new((x, grosor / 2, z)) for x, z in pts]; n = len(pts)
        self.bm.faces.new(a); self.bm.faces.new(b[::-1])
        for i in range(n): self.bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
        self._add(a + b, color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)))
    def caja(self, color, sx, sy, sz, loc=(0, 0, 0), rot=None):
        g = bmesh.ops.create_cube(self.bm, size=1)["verts"]
        self._add(g, color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    def tubo(self, color, r, a, b, seg=10, r2=None):                           # cilindro (o cono) de un punto a otro
        a = Vector(a); b = Vector(b); d = b - a
        self.cono(color, r, r if r2 is None else r2, d.length, tuple((a + b) / 2), rot=Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4(), seg=seg)
    def cupula(self, colores, r, loc=(0, 0, 0), esc=(1, 1, 1), por=5, v=8, giro=0.0):   # media esfera a gajos de colores
        n = len(colores); M = Matrix.Translation(loc) @ Matrix.Diagonal((*esc, 1))
        for k, c in enumerate(colores):
            a0 = giro + 2 * math.pi * k / n; a1 = giro + 2 * math.pi * (k + 1) / n
            vs = [[self.bm.verts.new((r * math.cos(t) * math.cos(a), r * math.cos(t) * math.sin(a), r * math.sin(t))) for a in (a0 + (a1 - a0) * i / por for i in range(por + 1))]
                  for t in (math.pi / 2 * j / v for j in range(v))]
            top = self.bm.verts.new((0, 0, r))
            for j in range(v - 1):
                for i in range(por): self.bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for i in range(por): self.bm.faces.new((vs[v - 1][i], vs[v - 1][i + 1], top))
            self._add([x for row in vs for x in row] + [top], c, M)
    def anillo(self, color, r0, r1, g, loc=(0, 0, 0), rot=None, esc=(1, 1, 1), seg=36):   # aro plano (como una arandela)
        an = [2 * math.pi * i / seg for i in range(seg)]
        ar = [[self.bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in an] for r, z in ((r0, -g / 2), (r1, -g / 2), (r1, g / 2), (r0, g / 2))]
        for k in range(4):
            for i in range(seg): self.bm.faces.new((ar[k][i], ar[k][(i + 1) % seg], ar[(k + 1) % 4][(i + 1) % seg], ar[(k + 1) % 4][i]))
        self._add([v for r in ar for v in r], color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*esc, 1)))
    def arco(self, color, R, r, a0, a1, loc=(0, 0, 0), rot=None, esc=(1, 1, 1), seg=24, sub=10, tapas=True):   # trozo de toro
        cs, sn = math.cos, math.sin
        vs = [[self.bm.verts.new(((R + r * cs(b)) * cs(a), (R + r * cs(b)) * sn(a), r * sn(b))) for b in (2 * math.pi * j / sub for j in range(sub))]
              for a in (a0 + (a1 - a0) * i / seg for i in range(seg + 1))]
        for i in range(seg):
            for j in range(sub): self.bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][(j + 1) % sub], vs[i][(j + 1) % sub]))
        if tapas: self.bm.faces.new(vs[0]); self.bm.faces.new(vs[-1][::-1])
        self._add([v for row in vs for v in row], color, Matrix.Translation(loc) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*esc, 1)))
    def lamina(self, color, f, nu=10, nv=8, g=0.05):                 # tela con grosor: f(u en -1..1, v en 0..1) -> punto
        P = [[Vector(f(-1 + 2 * i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        def nrm(i, j):
            n = (P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]).cross(P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)])
            return n.normalized() if n.length > 1e-9 else Vector((0, 1, 0))
        A = [[self.bm.verts.new(P[i][j] + nrm(i, j) * g / 2) for j in range(nv + 1)] for i in range(nu + 1)]
        B = [[self.bm.verts.new(P[i][j] - nrm(i, j) * g / 2) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                self.bm.faces.new((A[i][j], A[i + 1][j], A[i + 1][j + 1], A[i][j + 1])); self.bm.faces.new((B[i][j + 1], B[i + 1][j + 1], B[i + 1][j], B[i][j]))
        borde = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
        for k in range(len(borde)):
            (i0, j0), (i1, j1) = borde[k], borde[(k + 1) % len(borde)]
            self.bm.faces.new((A[i0][j0], B[i0][j0], B[i1][j1], A[i1][j1]))
        self._add([v for row in A + B for v in row], color, Matrix.Identity(4))
    def fin(self):
        if not len(self.bm.verts):                                    # solo sujeta piezas hijas: un vacío
            self.bm.free(); ob = bpy.data.objects.new(self.nombre, None); bpy.context.scene.collection.objects.link(ob)
            for h in self.hijos: hob = h.fin(); hob.parent = ob; hob.location = h.pivote
            return ob
        bm = self.bm
        if self.nombre.startswith("cara_") and self.nombre != "cara_visor":   # se curvan hacia atrás por los lados, como la cara
            for v in bm.verts: v.co.y += 0.2 * v.co.x * v.co.x
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        duras = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.75]
        if duras: bmesh.ops.split_edges(bm, edges=duras)
        me = bpy.data.meshes.new(self.nombre); bm.to_mesh(me); bm.free()
        for m in self.mats: me.materials.append(m)
        ob = bpy.data.objects.new(self.nombre, me); bpy.context.scene.collection.objects.link(ob)
        for h in self.hijos: hob = h.fin(); hob.parent = ob; hob.location = h.pivote
        return ob
RX = Matrix.Rotation(math.pi / 2, 4, "X"); RYq = lambda a: Matrix.Rotation(a, 4, "Y"); RZ = lambda a: Matrix.Rotation(a, 4, "Z")
NEGRO, ROJO, ORO, BLANCO, AZUL, ROSA, VERDE, MORADO, AMARILLO = "#26262b", "#d8433a", "#f2b632", "#f6f3ee", "#3f7fd9", "#f27aa5", "#2fa58a", "#8a5bd6", "#ffd23f"
LISTA = []
def pieza(nombre, etiqueta):
    p = Pieza(nombre); LISTA.append((nombre, etiqueta)); return p
# ---------- cabeza ----------
p = pieza("cabeza_copa", "Chistera"); p.cono(NEGRO, 0.78, 0.78, 0.07, (0, 0, -0.03)); p.cono(NEGRO, 0.48, 0.52, 0.72, (0, 0, 0.36)); p.cono(ROJO, 0.50, 0.505, 0.15, (0, 0, 0.09)); p.fin()
p = pieza("cabeza_corona", "Corona"); p.cono(ORO, 0.56, 0.60, 0.24, (0, 0, 0.08))
for i in range(6):
    a = 2 * math.pi * i / 6 - math.pi / 2; p.cono(ORO, 0.15, 0.0, 0.32, (0.44 * math.cos(a), 0.44 * math.sin(a), 0.34), seg=16); p.esfera(BLANCO, 0.055, (0.45 * math.cos(a), 0.45 * math.sin(a), 0.51))
for i, c in ((-1, AZUL), (0, ROJO), (1, VERDE)):
    a = -math.pi / 2 + i * 0.75; p.esfera(c, 0.075, (0.585 * math.cos(a), 0.585 * math.sin(a), 0.09))
p.fin()
p = pieza("cabeza_fiesta", "Gorro de fiesta"); p.cono(MORADO, 0.46, 0.02, 1.0, (0, 0, 0.46), seg=32); p.toro(AMARILLO, 0.46, 0.07, (0, 0, -0.02)); p.esfera(AMARILLO, 0.13, (0, 0, 0.98))
for k, (a, z) in enumerate(((-1.6, 0.18), (-0.5, 0.42), (-2.6, 0.45), (-1.4, 0.66), (0.6, 0.2), (2.4, 0.22), (1.5, 0.5))):
    rr = 0.46 * (1 - (z + 0.04) / 1.0) + 0.005; p.esfera((AMARILLO, ROSA, VERDE)[k % 3], 0.055, (rr * math.cos(a), rr * math.sin(a), z), esc=(1, 1, 1))
p.fin()
p = pieza("cabeza_gorra", "Gorra"); p.esfera(ROJO, 0.74, (0, 0, -0.16), esc=(1, 1.04, 0.74), medio=True); p.cono("#b3302a", 0.62, 0.62, 0.05, (0, -0.62, -0.13), esc=(1, 0.95, 1), rot=Matrix.Rotation(-0.12, 4, "X")); p.esfera(BLANCO, 0.07, (0, 0, 0.385)); p.fin()
p = pieza("cabeza_lana", "Gorro de lana"); p.esfera(VERDE, 0.80, (0, 0, -0.22), esc=(1, 1, 0.95), medio=True); p.toro(BLANCO, 0.79, 0.11, (0, 0, -0.2), sub=12)
h = p.hijo("muelle", (0, 0, 0.5)); h.esfera(BLANCO, 0.21, (0, 0, 0.1)); p.fin()                       # el pompón se bambolea
p = pieza("cabeza_lazo", "Lazo")
for sx in (-1, 1): p.esfera(ROSA, 1, (sx * 0.36, 0, 0.2), esc=(0.36, 0.15, 0.27), rot=RYq(sx * 0.25))
p.esfera("#e0527f", 0.14, (0, 0, 0.17)); p.fin()
p = pieza("cabeza_flor", "Flor")
for i in range(6):
    a = 2 * math.pi * i / 6; p.esfera(BLANCO, 1, (0.2 * math.cos(a) + 0.3, 0.0, 0.2 * math.sin(a) + 0.22), esc=(0.15, 0.07, 0.15))
p.esfera(AMARILLO, 1, (0.3, -0.03, 0.22), esc=(0.12, 0.08, 0.12)); p.fin()
# ---------- cara ----------
def patillas(p, color, x, z=0.06, largo=0.55): [p.cono(color, 0.035, 0.035, largo, (sx * x, largo / 2 - 0.02, z), rot=RX, seg=10) for sx in (-1, 1)]
def puente(p, color, ancho, z=0.08): p.cono(color, 0.04, 0.04, ancho, (0, 0, z), rot=Matrix.Rotation(math.pi / 2, 4, "Y"), seg=10)
p = pieza("cara_redondas", "Gafas redondas")
for sx in (-1, 1): p.toro(NEGRO, 0.44, 0.05, (sx * 0.52, 0, 0), rot=RX @ RZ(0))
puente(p, NEGRO, 0.2); patillas(p, NEGRO, 0.96); p.fin()
p = pieza("cara_sol", "Gafas de sol")
for sx in (-1, 1): p.toro(NEGRO, 0.46, 0.055, (sx * 0.53, 0, 0), rot=RX); p.cono("#15151c", 0.455, 0.455, 0.04, (sx * 0.53, 0, 0), rot=RX)
puente(p, NEGRO, 0.2, 0.14); patillas(p, NEGRO, 0.98, 0.1); p.fin()
p = pieza("cara_rosas", "Gafas rosas")
for sx in (-1, 1): p.toro(ROSA, 0.56, 0.055, (sx * 0.53, 0, 0), rot=RX, seg=4, giro=math.pi / 4, sub=8)
puente(p, ROSA, 0.3, 0.1); patillas(p, ROSA, 0.93, 0.1); p.fin()
p = pieza("cara_estrella", "Gafas de estrella")
est = [((0.5 if i % 2 == 0 else 0.24) * math.cos(math.pi / 2 + i * math.pi / 5), (0.5 if i % 2 == 0 else 0.24) * math.sin(math.pi / 2 + i * math.pi / 5)) for i in range(10)]
for sx in (-1, 1): p.prisma(AMARILLO, est, 0.06, (sx * 0.53, 0, 0)); p.cono("#15151c", 0.2, 0.2, 0.065, (sx * 0.53, 0, 0), rot=RX)
puente(p, AMARILLO, 0.5, 0.05); patillas(p, AMARILLO, 0.9, 0.05); p.fin()
# ---------- cuello ----------
p = pieza("cuello_collar", "Collar"); p.correa(ROJO, 1.035, 0.26, 0.07); p.toro(ORO, 0.07, 0.02, (0, -1.13, -0.1), rot=RX, seg=16, sub=6); p.cono(ORO, 0.19, 0.19, 0.05, (0, -1.15, -0.32), rot=RX); p.fin()
p = pieza("cuello_panuelo", "Pañuelo"); p.correa(AZUL, 1.03, 0.22, 0.06); p.prisma(AZUL, [(-0.8, 0.05), (0.8, 0.05), (0, -0.95)], 0.07, (0, -1.02, -0.02), rot=Matrix.Rotation(0.22, 4, "X"))
for x, z in ((-0.3, -0.12), (0.3, -0.12), (0, -0.4), (0, -0.7), (-0.5, 0.0), (0.5, 0.0)): p.esfera(BLANCO, 1, (x, -1.065 + 0.22 * z, z - 0.03), esc=(0.06, 0.02, 0.06))
p.fin()
p = pieza("cuello_pajarita", "Pajarita"); p.correa(NEGRO, 1.025, 0.16, 0.05)
for sx in (-1, 1): p.cono(ROJO, 0.07, 0.26, 0.4, (sx * 0.27, -1.1, 0), rot=Matrix.Rotation(sx * math.pi / 2, 4, "Y"), seg=20, esc=(1, 0.5, 1))
p.esfera("#b3302a", 0.11, (0, -1.1, 0)); p.fin()
p = pieza("cuello_cascabel", "Cascabel"); p.correa(VERDE, 1.03, 0.24, 0.06)
h = p.hijo("cuelga", (0, -1.08, -0.06)); h.toro(ORO, 0.05, 0.018, (0, 0, -0.03), rot=RX, seg=12, sub=6); h.esfera(ORO, 0.2, (0, -0.08, -0.14))
h.cono(NEGRO, 0.03, 0.03, 0.2, (0, -0.25, -0.18), rot=Matrix.Rotation(math.pi / 2, 4, "Y"), seg=8); p.fin()
p = pieza("cuello_bufanda", "Bufanda"); p.toro(AMARILLO, 1.16, 0.17, esc=(1, 1, 1.1), sub=12); p.cono(AMARILLO, 0.17, 0.2, 0.9, (0.45, -1.28, -0.5), rot=Matrix.Rotation(0.15, 4, "Y"), seg=14, esc=(1, 0.55, 1)); p.cono(ROJO, 0.2, 0.2, 0.12, (0.5, -1.28, -0.82), rot=Matrix.Rotation(0.15, 4, "Y"), seg=14, esc=(1.02, 0.57, 1)); p.fin()
# =====================================================================================================================
# Segunda tanda (bloqueados en la web hasta que haya tienda)
# =====================================================================================================================
MARRON, CREMA, GRIS, CELESTE, NARANJA, PERLA, LENTE = "#8a5a34", "#f3e6c8", "#9aa3ad", "#7cc4f0", "#f28c28", "#fbf6ee", "#15151c"
C, S, PI = math.cos, math.sin, math.pi
def estrella(s, n=5, k=0.45): return [((s if i % 2 == 0 else s * k) * C(PI / 2 + i * PI / n), (s if i % 2 == 0 else s * k) * S(PI / 2 + i * PI / n)) for i in range(2 * n)]
def corazon(s, n=30): return [(s * S(t) ** 3, s * (13 * C(t) - 5 * C(2 * t) - 2 * C(3 * t) - C(4 * t) + 2.5) / 16) for t in (2 * PI * i / n for i in range(n))]
def diadema(p, color, R=0.66, zc=-0.6): p.toro(color, R, 0.045, (0, 0, zc), rot=RX)
def sobre(r, a, t, c=(0, 0, 0), esc=(1, 1, 1)): return (c[0] + r * esc[0] * C(t) * C(a), c[1] + r * esc[1] * C(t) * S(a), c[2] + r * esc[2] * S(t))   # punto de una cúpula
# ---------- cabeza ----------
p = pieza("cabeza_helice", "Gorra de hélice")
p.cupula(["#2f4fb5", "#f7b52c", "#d9362e", "#f7b52c", "#2f4fb5", "#d9362e"], 0.74, (0, 0, -0.16), esc=(1, 1.04, 0.76), giro=PI / 6)
p.cono("#1f8f4e", 0.62, 0.62, 0.05, (0, -0.62, -0.13), esc=(1, 0.95, 1), rot=Matrix.Rotation(-0.12, 4, "X"))
p.esfera("#d9362e", 0.08, (0, 0, 0.41)); p.cono("#d9362e", 0.025, 0.025, 0.3, (0, 0, 0.55), seg=8); p.esfera("#f7b52c", 0.055, (0, 0, 0.52)); p.esfera("#2f4fb5", 0.05, (0, 0, 0.61))
h = p.hijo("gira", (0, 0, 0.71))                                    # la hélice gira
for sx in (-1, 1): h.esfera("#d9362e", 1, (sx * 0.36 * C(0.45), sx * 0.36 * S(0.45), 0), esc=(0.38, 0.12, 0.025), rot=RZ(0.45) @ Matrix.Rotation(sx * 0.3, 4, "X"))
h.esfera("#d9362e", 0.05, (0, 0, 0)); p.fin()
p = pieza("cabeza_vaquero", "Vaquero"); M1 = "#a8743f"
p.cono(M1, 1.0, 1.0, 0.05, (0, 0, -0.02), esc=(1, 0.88, 1))
for sx in (-1, 1): p.esfera(M1, 1, (sx * 0.9, 0, 0.07), esc=(0.2, 0.7, 0.1), rot=RYq(-sx * 0.5))
p.cono(M1, 0.52, 0.44, 0.5, (0, 0, 0.25), esc=(1, 0.9, 1)); p.esfera(M1, 0.44, (0, 0, 0.5), esc=(1, 0.9, 0.28)); p.cono("#5a3a1e", 0.535, 0.515, 0.1, (0, 0, 0.06), esc=(1, 0.9, 1)); p.esfera(ORO, 0.06, (0, -0.475, 0.06)); p.fin()
p = pieza("cabeza_mago", "Mago"); M1 = "#4338a8"
p.cono(M1, 0.9, 0.9, 0.05, (0, 0, -0.02)); p.cono(M1, 0.5, 0.03, 1.15, (0, 0, 0.55), seg=32); p.toro(AMARILLO, 0.475, 0.05, (0, 0, 0.05))
for a, z, s in ((-1.57, 0.32, 0.13), (-0.55, 0.55, 0.09), (-2.55, 0.6, 0.09), (-1.4, 0.8, 0.07), (0.9, 0.35, 0.1), (2.3, 0.4, 0.1)):
    rr = 0.5 - 0.47 * (z + 0.025) / 1.15 + 0.012; p.prisma(AMARILLO, estrella(s), 0.03, (rr * C(a), rr * S(a), z), rot=RZ(a + PI / 2) @ Matrix.Rotation(-0.39, 4, "X"))
p.fin()
p = pieza("cabeza_chef", "Chef"); p.cono(PERLA, 0.5, 0.52, 0.42, (0, 0, 0.17))
for i in range(6): p.esfera(PERLA, 0.3, (0.36 * C(PI * i / 3), 0.36 * S(PI * i / 3), 0.55))
p.esfera(PERLA, 0.4, (0, 0, 0.66)); p.toro("#d9d6cf", 0.515, 0.03, (0, 0, 0.0)); p.fin()
p = pieza("cabeza_santa", "Navidad"); p.cono(ROJO, 0.56, 0.3, 0.5, (0, 0, 0.27)); p.esfera(ROJO, 0.3, (0, 0, 0.5)); p.toro(BLANCO, 0.56, 0.14, (0, 0, 0.02), sub=12)
h = p.hijo("muelle", (0.05, 0, 0.62))                               # la punta caída se bambolea
h.cono(ROJO, 0.3, 0.1, 0.45, (0.12, 0, 0.04), rot=RYq(0.8)); h.esfera(ROJO, 0.1, (0.28, 0, 0.19)); h.cono(ROJO, 0.1, 0.06, 0.25, (0.39, 0, 0.12), rot=RYq(1.9)); h.esfera(BLANCO, 0.15, (0.55, 0, 0.04)); p.fin()
p = pieza("cabeza_vikingo", "Vikingo"); p.esfera(GRIS, 0.74, (0, 0, -0.16), esc=(1, 1, 0.8), medio=True); p.toro(ORO, 0.74, 0.07, (0, 0, -0.14)); p.toro(ORO, 0.74, 0.05, (0, 0, -0.16), rot=RYq(PI / 2), esc=(0.81, 1.01, 1))
for sx in (-1, 1): p.cono(CREMA, 0.17, 0.11, 0.32, (sx * 0.72, 0, 0.12), rot=RYq(sx * 1.1)); p.esfera(CREMA, 0.11, (sx * 0.86, 0, 0.19)); p.cono(CREMA, 0.11, 0.0, 0.36, (sx * 0.95, 0, 0.36), rot=RYq(sx * 0.25))
p.fin()
p = pieza("cabeza_boina", "Boina"); M1 = "#8e2443"; p.esfera(M1, 0.78, (0.08, 0, 0.1), esc=(1, 1, 0.36), rot=RYq(0.18)); p.toro("#5e1830", 0.5, 0.06, (0, 0, -0.02)); p.cono(M1, 0.03, 0.03, 0.14, (0.13, 0, 0.42), seg=8); p.fin()
p = pieza("cabeza_paja", "Sombrero de paja"); M1 = "#e9c46a"; p.cono(M1, 1.05, 1.05, 0.045, (0, 0, -0.02)); p.toro(M1, 1.05, 0.035, (0, 0, -0.02)); p.cono(M1, 0.5, 0.46, 0.4, (0, 0, 0.2)); p.esfera(M1, 0.46, (0, 0, 0.4), esc=(1, 1, 0.2)); p.cono(AZUL, 0.515, 0.5, 0.13, (0, 0, 0.08)); p.fin()
p = pieza("cabeza_tiara", "Tiara"); p.toro(ORO, 0.56, 0.045)
for i, h in ((-2, 0.16), (-1, 0.24), (0, 0.36), (1, 0.24), (2, 0.16)):
    a = -PI / 2 + i * 0.33; p.cono(ORO, 0.09, 0.0, h, (0.56 * C(a), 0.56 * S(a), h / 2), seg=12); p.esfera(ROSA if i else CELESTE, 0.05 if i else 0.07, (0.56 * C(a), 0.56 * S(a), h + 0.02))
p.fin()
p = pieza("cabeza_conejo", "Orejas de conejo"); diadema(p, BLANCO)
for sx in (-1, 1):                                                  # cada oreja se bambolea por su cuenta
    h = p.hijo("muelle", (sx * 0.3, 0, 0.06)); h.esfera(BLANCO, 1, (sx * 0.02, 0, 0.54), esc=(0.17, 0.08, 0.55), rot=RYq(sx * 0.18)); h.esfera(ROSA, 1, (sx * 0.02, -0.045, 0.54), esc=(0.09, 0.05, 0.4), rot=RYq(sx * 0.18))
p.fin()
p = pieza("cabeza_gato", "Orejas de gato"); diadema(p, NEGRO)
for sx in (-1, 1): p.prisma(NEGRO, [(-0.2, 0), (0.2, 0), (0, 0.38)], 0.1, (sx * 0.4, 0, 0.0), rot=RYq(sx * 0.3)); p.prisma(ROSA, [(-0.11, 0.05), (0.11, 0.05), (0, 0.26)], 0.1, (sx * 0.4, -0.012, 0.0), rot=RYq(sx * 0.3))
p.fin()
p = pieza("cabeza_reno", "Reno"); diadema(p, MARRON)
for sx in (-1, 1):
    p.cono(MARRON, 0.07, 0.05, 0.6, (sx * 0.42, 0, 0.3), rot=RYq(sx * 0.45), seg=10); p.cono(MARRON, 0.045, 0.02, 0.26, (sx * 0.6, 0, 0.42), rot=RYq(sx * 1.2), seg=8)
    p.cono(MARRON, 0.045, 0.02, 0.24, (sx * 0.36, 0, 0.385), rot=RYq(-sx * 0.5), seg=8); p.esfera(MARRON, 0.05, (sx * 0.55, 0, 0.57))
p.fin()
p = pieza("cabeza_birrete", "Graduación"); p.cono(NEGRO, 0.5, 0.46, 0.3, (0, 0, 0.1)); p.caja(NEGRO, 1.25, 1.25, 0.05, (0, 0, 0.27), rot=RZ(PI / 4)); p.esfera(ORO, 0.06, (0, 0, 0.31))
p.tubo(ORO, 0.018, (0, 0, 0.305), (0.88, 0, 0.305), seg=8); p.esfera(ORO, 0.03, (0.88, 0, 0.305))
h = p.hijo("cuelga", (0.88, 0, 0.305)); h.tubo(ORO, 0.018, (0, 0, 0), (0, 0, -0.3), seg=8); h.cono(ORO, 0.07, 0.02, 0.18, (0, 0, -0.37), seg=12); p.fin()   # la borla cuelga
p = pieza("cabeza_obra", "Casco"); M1 = "#ffc61a"; p.esfera(M1, 0.76, (0, 0, -0.16), esc=(1, 1.02, 0.82), medio=True); p.toro(M1, 0.76, 0.06, (0, 0, -0.15), esc=(1, 1.02, 1)); p.cono(M1, 0.5, 0.5, 0.05, (0, -0.55, -0.14), esc=(1, 0.8, 1)); p.esfera(M1, 1, (0, 0, 0.43), esc=(0.1, 0.6, 0.07)); p.fin()
p = pieza("cabeza_aureola", "Aureola"); h = p.hijo("flota", (0, 0, 0.42)); h.toro("#ffd95a", 0.5, 0.065, rot=Matrix.Rotation(0.15, 4, "X"), sub=12); p.fin()
p = pieza("cabeza_marinero", "Marinero"); p.cono(PERLA, 0.5, 0.66, 0.26, (0, 0, 0.1)); p.esfera(PERLA, 0.66, (0, 0, 0.23), esc=(1, 1, 0.16)); p.cono("#27408b", 0.515, 0.535, 0.09, (0, 0, 0.02)); p.esfera(ROJO, 0.07, (0, 0, 0.34)); p.fin()
p = pieza("cabeza_pirata", "Pirata"); E = (1, 1.02, 0.78); p.esfera(ROJO, 0.8, (0, 0, -0.2), esc=E, medio=True)
for a, t in ((-1.57, 0.5), (-0.7, 0.3), (-2.44, 0.3), (-1.1, 0.95), (-2.1, 0.95), (0.3, 0.6), (2.84, 0.6), (1.57, 0.4), (0.9, 1.05), (2.2, 1.05), (-0.1, 0.12), (-3.0, 0.12)): p.esfera(BLANCO, 0.07, sobre(0.79, a, t, (0, 0, -0.2), E))
p.esfera(ROJO, 0.13, (0.68, 0.25, 0.12)); p.cono(ROJO, 0.12, 0.03, 0.36, (0.84, 0.28, -0.04), rot=RYq(-0.45), esc=(1, 0.5, 1), seg=12); p.cono(ROJO, 0.11, 0.03, 0.32, (0.9, 0.36, 0.04), rot=RYq(-1.0), esc=(1, 0.5, 1), seg=12); p.fin()
p = pieza("cabeza_unicornio", "Unicornio"); p.cono("#fff3d6", 0.16, 0.0, 0.8, (0, -0.1, 0.38), seg=20)
for z in (0.08, 0.24, 0.4, 0.56): p.toro(ORO, 0.16 * (0.78 - z) / 0.8 + 0.004, 0.024, (0, -0.1, z), rot=Matrix.Rotation(0.25, 4, "X"), seg=20, sub=6)
for k, c in enumerate((ROSA, CELESTE, AMARILLO)): p.esfera(c, 0.15, (0, 0.14 + 0.19 * k, 0.1 - 0.09 * k))
p.fin()
p = pieza("cabeza_seta", "Seta"); E = (1, 1, 0.72); p.esfera(ROJO, 0.95, (0, 0, -0.12), esc=E, medio=True); p.toro(PERLA, 0.92, 0.06, (0, 0, -0.12))
for a, t in ((-1.57, 0.55), (-0.5, 0.35), (-2.64, 0.35), (0.6, 0.7), (2.5, 0.7), (1.57, 0.3), (-1.3, 1.15), (0.0, 1.3)): p.esfera(PERLA, 0.13, sobre(0.93, a, t, (0, 0, -0.12), E))
p.fin()
p = pieza("cabeza_rana", "Rana"); M1 = "#6cc04a"; p.esfera(M1, 0.78, (0, 0, -0.18), esc=(1, 1.02, 0.78), medio=True)
for sx in (-1, 1): p.esfera(M1, 0.2, (sx * 0.34, -0.25, 0.4)); p.esfera(BLANCO, 0.14, (sx * 0.34, -0.36, 0.42)); p.esfera(NEGRO, 0.075, (sx * 0.34, -0.47, 0.43)); p.esfera(ROSA, 1, (sx * 0.47, -0.59, 0.08), esc=(0.09, 0.04, 0.06))
p.fin()
# ---------- cara ----------
p = pieza("cara_corazon", "Gafas de corazón")
for sx in (-1, 1): p.prisma(ROJO, corazon(0.5), 0.06, (sx * 0.53, 0, 0)); p.prisma(LENTE, corazon(0.36), 0.075, (sx * 0.53, 0, 0.01))
puente(p, ROJO, 0.3, 0.14); patillas(p, ROJO, 0.95, 0.14); p.fin()
p = pieza("cara_aviador", "Aviador")
for sx in (-1, 1): p.toro(ORO, 0.46, 0.035, (sx * 0.53, 0, -0.04), rot=RX, esc=(1, 1.12, 1)); p.cono("#3d5a45", 0.455, 0.455, 0.03, (sx * 0.53, 0, -0.04), rot=RX, esc=(1, 1.12, 1))
puente(p, ORO, 0.3, 0.2); puente(p, ORO, 0.2, 0.04); patillas(p, ORO, 0.97, 0.12); p.fin()
p = pieza("cara_tresd", "Gafas 3D"); p.caja(BLANCO, 2.1, 0.07, 0.72, (0, 0, 0))
for sx, c in ((-1, "#e03a3a"), (1, "#2fb5e0")): p.caja(c, 0.78, 0.09, 0.46, (sx * 0.53, 0, 0))
patillas(p, BLANCO, 0.98, 0.1); p.fin()
p = pieza("cara_monoculo", "Monóculo"); p.toro(ORO, 0.42, 0.05, (0.53, 0, 0), rot=RX)
for k in range(10): t = k / 9; p.esfera(ORO, 0.035, (0.96 + 0.1 * t, 0.04 * t, -0.08 - 0.95 * t))
p.fin()
p = pieza("cara_antifaz", "Antifaz"); M1 = "#2b4fd6"
for sx in (-1, 1): p.anillo(M1, 0.36, 0.64, 0.07, (sx * 0.5, 0, 0), rot=RX, esc=(1.08, 0.92, 1)); p.prisma(M1, [(0, -0.2), (0.34, 0.2), (0, 0.16)], 0.07, (sx * 1.1, 0, 0.1), rot=RYq(0) if sx > 0 else Matrix.Scale(-1, 4, (1, 0, 0)))
patillas(p, M1, 1.06, 0.05); p.fin()
p = pieza("cara_parche", "Parche"); p.esfera(NEGRO, 1, (0.53, 0, 0), esc=(0.46, 0.08, 0.44)); p.tubo(NEGRO, 0.03, (0.3, 0, 0.3), (-0.98, 0, 0.5)); p.tubo(NEGRO, 0.03, (-0.98, 0, 0.5), (-0.98, 0.55, 0.5)); p.tubo(NEGRO, 0.03, (0.93, 0, 0.12), (0.98, 0.55, 0.2)); p.fin()
p = pieza("cara_esqui", "Gafas de nieve"); p.esfera("#ff9d3c", 1, (0, 0.02, 0.02), esc=(0.96, 0.1, 0.33)); p.toro("#2b2b33", 1.0, 0.075, (0, 0.02, 0.02), rot=RX, esc=(0.98, 0.35, 1))
p.esfera(BLANCO, 1, (-0.42, -0.075, 0.12), esc=(0.2, 0.02, 0.06), rot=RYq(0.35))
for sx in (-1, 1): p.caja(AZUL, 0.05, 0.6, 0.22, (sx * 1.0, 0.3, 0.02))
p.fin()
p = pieza("cara_pixel", "Gafas píxel"); u = 0.13; p.caja(NEGRO, 2.2, 0.06, u, (0, 0, 0.26))
for sx in (-1, 1):
    p.caja(NEGRO, 0.78, 0.06, u * 2, (sx * 0.55, 0, 0.26 - u * 1.5)); p.caja(NEGRO, 0.52, 0.06, u, (sx * 0.55, 0, 0.26 - u * 3))
    p.caja(BLANCO, u, 0.07, u, (sx * 0.55 - 0.2, 0, 0.26 - u)); p.caja(BLANCO, u, 0.07, u, (sx * 0.55 - 0.07, 0, 0.26 - 2 * u))
patillas(p, NEGRO, 1.05, 0.26); p.fin()
# ---------- cuello ----------
p = pieza("cuello_corbata", "Corbata"); M1 = "#2f55c8"; p.correa(BLANCO, 1.025, 0.18, 0.05)
p.prisma("#24429c", [(-0.2, 0.08), (0.2, 0.08), (0.12, -0.2), (-0.12, -0.2)], 0.14, (0, -1.1, 0)); p.prisma(M1, [(-0.12, -0.18), (0.12, -0.18), (0.26, -1.15), (0, -1.42), (-0.26, -1.15)], 0.07, (0, -1.1, 0), rot=Matrix.Rotation(-0.12, 4, "X")); p.fin()
p = pieza("cuello_medalla", "Medalla"); p.correa(AZUL, 1.025, 0.2, 0.05)
h = p.hijo("cuelga", (0, -1.07, 0.03))
h.prisma(AZUL, [(-0.3, 0.05), (-0.12, 0.05), (0.08, -0.55), (-0.08, -0.55)], 0.05, (0, 0, -0.03)); h.prisma(ROJO, [(0.3, 0.05), (0.12, 0.05), (-0.08, -0.55), (0.08, -0.55)], 0.05, (0, -0.01, -0.03))
h.cono(ORO, 0.27, 0.27, 0.07, (0, -0.03, -0.78), rot=RX); h.prisma("#fff1b8", estrella(0.16), 0.09, (0, -0.03, -0.78)); p.fin()
p = pieza("cuello_perlas", "Perlas")
for i in range(24): p.esfera(PERLA, 0.14, (1.13 * C(2 * PI * i / 24), 1.13 * S(2 * PI * i / 24), 0))
p.fin()
p = pieza("cuello_lei", "Collar de flores")
for i in range(14): a = 2 * PI * i / 14; p.esfera((ROSA, AMARILLO, PERLA, NARANJA)[i % 4], 0.22, (1.2 * C(a), 1.2 * S(a), 0.05 * (-1) ** i), esc=(1, 1, 0.8))
p.fin()
p = pieza("cuello_cadena", "Cadena"); p.toro(ORO, 1.07, 0.07, sub=8)
h = p.hijo("cuelga", (0, -1.13, -0.05)); h.tubo(ORO, 0.03, (0, 0, 0), (0, -0.03, -0.15), seg=8); h.prisma(ORO, estrella(0.3), 0.1, (0, -0.05, -0.4)); p.fin()
p = pieza("cuello_lazo", "Lazo grande"); p.correa(ROSA, 1.025, 0.2, 0.05)
for sx in (-1, 1): p.cono(ROSA, 0.08, 0.34, 0.55, (sx * 0.36, -1.13, 0), rot=RYq(sx * PI / 2), seg=20, esc=(1, 0.5, 1)); p.prisma(ROSA, [(sx * 0.02, 0), (sx * 0.16, 0), (sx * 0.42, -0.72), (sx * 0.2, -0.62)], 0.05, (0, -1.12, 0))
p.esfera("#e0527f", 0.13, (0, -1.14, 0)); p.fin()
p = pieza("cuello_sheriff", "Sheriff"); p.correa(MARRON, 1.035, 0.26, 0.07); p.prisma(ORO, estrella(0.36, n=6, k=0.6), 0.08, (0, -1.14, -0.22)); p.esfera("#fff1b8", 0.1, (0, -1.17, -0.22), esc=(1, 0.5, 1)); p.fin()
p = pieza("cuello_corazon", "Corazón"); p.correa(ROSA, 1.025, 0.2, 0.05)
h = p.hijo("cuelga", (0, -1.1, -0.05)); h.tubo(ORO, 0.025, (0, 0, 0), (0, -0.04, -0.15), seg=8); h.prisma(ROJO, corazon(0.3), 0.14, (0, -0.05, -0.37)); p.fin()
p = pieza("cuello_guirnalda", "Guirnalda"); p.toro("#2e8b57", 1.16, 0.16, sub=10)
for i in range(10): a = 2 * PI * (i + 0.5) / 10; p.esfera((ROJO, ORO)[i % 2], 0.11, (1.31 * C(a), 1.31 * S(a), 0.05 * (-1) ** i))
p.fin()
p = pieza("cuello_hueso", "Hueso"); p.correa(CELESTE, 1.03, 0.24, 0.06)
h = p.hijo("cuelga", (0, -1.1, -0.08)); h.tubo(GRIS, 0.02, (0, 0, 0), (0, -0.05, -0.18), seg=8); h.tubo(PERLA, 0.07, (-0.22, -0.05, -0.26), (0.22, -0.05, -0.26))
for sx in (-1, 1):
    for dz in (-0.07, 0.07): h.esfera(PERLA, 0.1, (sx * 0.26, -0.05, -0.26 + dz))
p.fin()
# =====================================================================================================================
# Tercera tanda: llamativos, algunos con piezas que se mueven (hélice, antenas, llama, alas, luces…)
# =====================================================================================================================
def bez(a, b, c, d, n=8): return [tuple((1 - t) ** 3 * Vector(a) + 3 * (1 - t) ** 2 * t * Vector(b) + 3 * (1 - t) * t * t * Vector(c) + t ** 3 * Vector(d)) for t in (i / n for i in range(n + 1))]
def cuerno(p, color, pts, r0, r1, seg=12):                           # tubo que se afina siguiendo una curva
    n = len(pts) - 1
    for i in range(n):
        ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
        p.tubo(color, ra, pts[i], pts[i + 1], seg=seg, r2=rb)
        if i: p.esfera(color, ra, pts[i])
    p.esfera(color, r1 * 1.05 + 0.004, pts[-1])
def alinea(v): return Vector((0, 0, 1)).rotation_difference(Vector(v).normalized()).to_matrix().to_4x4()
def zcab(y): return -0.2 + 0.5 * math.sqrt(max(0.0, 1 - (y / 0.75) ** 2))     # altura aproximada de la coronilla a lo largo del centro
def inclina(y): return math.atan((zcab(y + 0.01) - zcab(y - 0.01)) / 0.02)
def flor(p, c, rot, color, s=0.1, centro=AMARILLO, n=5):
    M = Matrix.Translation(c) @ rot
    for i in range(n):
        a = 2 * PI * i / n; p.esfera(color, 1, tuple(M @ Vector((s * 0.85 * C(a), s * 0.85 * S(a), 0))), esc=(s * 0.62, s * 0.4, s * 0.2), rot=rot @ RZ(a))
    p.esfera(centro, s * 0.42, tuple(c), esc=(1, 1, 0.75), rot=rot)
def digito(p, ch, x0, z0, color, h=0.17, w=0.2, t=0.06):            # número de 7 segmentos (para «2027»)
    seg = {"0": "abcdef", "2": "abged", "7": "abc"}[ch]
    H = {"a": (x0, z0 + h), "g": (x0, z0), "d": (x0, z0 - h)}
    V = {"f": (x0 - w / 2, z0 + h / 2), "b": (x0 + w / 2, z0 + h / 2), "e": (x0 - w / 2, z0 - h / 2), "c": (x0 + w / 2, z0 - h / 2)}
    for k in seg:
        if k in H: p.caja(color, w + t, 0.06, t, (H[k][0], 0, H[k][1]))
        else: p.caja(color, t, 0.06, h + t, (V[k][0], 0, V[k][1]))

# ---------- cabeza ----------
p = pieza("cabeza_dino", "Crestas de dino")                         # dos filas de placas abiertas en zigzag: se ven también de frente
for k in range(7):
    y = -0.5 + 1.05 * k / 6; h = 0.26 + 0.16 * math.sin(PI * (k + 0.5) / 7); sx = 1 if k % 2 else -1; w = h * 0.62
    R = Matrix.Rotation(inclina(y), 4, "X") @ Matrix.Rotation(sx * 0.42, 4, "Y") @ RZ(PI / 2); c = (sx * 0.05, y, zcab(y) - 0.08)
    p.prisma("#4fb860", [(-w, 0), (w, 0), (w * 0.72, h * 0.55), (0, h), (-w * 0.72, h * 0.55)], 0.11, c, rot=R)
    p.prisma("#a6e89a", [(-w * 0.5, h * 0.2), (w * 0.5, h * 0.2), (w * 0.36, h * 0.52), (0, h * 0.74), (-w * 0.36, h * 0.52)], 0.12, c, rot=R)
p.fin()
p = pieza("cabeza_dragon", "Cuernos de dragón")
for sx in (-1, 1):
    pts = bez((sx * 0.3, -0.06, 0.12), (sx * 0.36, -0.03, 0.5), (sx * 0.43, 0.3, 0.72), (sx * 0.52, 0.6, 0.76), 10)
    cuerno(p, "#f2e3c0", pts, 0.12, 0.014, seg=14)
    for i in (1, 3, 5, 7): r = 0.12 + (0.014 - 0.12) * i / 10; p.toro("#c9a86a", r * 1.02, 0.016, pts[i], rot=alinea(Vector(pts[i + 1]) - Vector(pts[i - 1])), seg=20, sub=6)
    p.toro("#7b4fb8", 0.125, 0.03, pts[0], rot=alinea(Vector(pts[1]) - Vector(pts[0])), seg=20, sub=8)
p.fin()
p = pieza("cabeza_alien", "Antenas de alien"); diadema(p, "#5fd35a")
for sx in (-1, 1):                                                  # se bambolean y la bola brilla
    h = p.hijo("muelle", (sx * 0.27, 0, -0.6 + math.sqrt(0.66 ** 2 - 0.27 ** 2)))
    pts = bez((0, 0, 0), (sx * 0.02, 0, 0.25), (sx * 0.12, 0, 0.42), (sx * 0.2, 0, 0.56), 6); cuerno(h, "#5fd35a", pts, 0.035, 0.026, seg=10)
    g = h.hijo("brilla", pts[-1]); g.esfera("#c8ff4f", 0.1, (0, 0, 0.07))
p.fin()
p = pieza("cabeza_magdalena", "Magdalena")
p.cono("#f48fb1", 0.36, 0.48, 0.3, (0, 0, 0.1), seg=32)
for i in range(16): a = 2 * PI * i / 16; p.tubo("#e0699a", 0.022, (0.365 * C(a), 0.365 * S(a), -0.04), (0.485 * C(a), 0.485 * S(a), 0.245), seg=6)
for R, r, z in ((0.42, 0.13, 0.3), (0.29, 0.12, 0.44), (0.15, 0.1, 0.56)): p.toro("#fff3e6", R, r, (0, 0, z), sub=12)
p.esfera("#fff3e6", 0.1, (0, 0, 0.63))
for k in range(18):
    R, r, zc = ((0.42, 0.13, 0.3), (0.29, 0.12, 0.44), (0.15, 0.1, 0.56))[k % 3]; a = 2.39996 * k; t = 0.5 + 0.35 * ((k * 7) % 5) / 4
    p.esfera(("#ff5a8a", "#4aa8ff", "#ffd23f", "#5cd36a", "#b57bff")[k % 5], 1, ((R + r * C(t)) * C(a), (R + r * C(t)) * S(a), zc + r * S(t)), esc=(0.045, 0.016, 0.016), rot=RZ(a + k) @ RYq(0.4))
p.tubo(BLANCO, 0.045, (0, 0, 0.66), (0, 0, 0.95), seg=12)
for z in (0.72, 0.8, 0.88): p.toro("#62b5ff", 0.046, 0.012, (0, 0, z), seg=14, sub=6)
p.tubo(NEGRO, 0.008, (0, 0, 0.95), (0, 0, 1.0), seg=6)
h = p.hijo("llama", (0, 0, 1.0)); h.esfera("#ffb627", 1, (0, 0, 0.075), esc=(0.055, 0.055, 0.1)); p.fin()     # la llama tiembla y brilla
p = pieza("cabeza_tiburon", "Gorro de tiburón")                      # un tiburón que se come la cabeza: dientes, ojos y aleta
E = (1, 1.04, 0.8); p.esfera("#7f93a8", 0.78, (0, 0, -0.2), esc=E, medio=True)
p.esfera("#eef2f6", 0.78, (0, -0.02, -0.2), esc=(0.86, 1.0, 0.42), medio=True)               # tripa blanca por delante
p.arco("#e57373", 0.75, 0.06, PI * 1.08, PI * 1.92, (0, 0, -0.19), esc=(1, 1.04, 1), seg=24, sub=8)
for i in range(11):
    a = PI * (1.1 + 0.8 * i / 10); p.cono(BLANCO, 0.065, 0.0, 0.15, (0.76 * C(a), 0.79 * S(a), -0.28), rot=Matrix.Rotation(PI, 4, "X"), seg=10)
for sx in (-1, 1): p.esfera(NEGRO, 0.085, (sx * 0.56, -0.42, 0.12)); p.esfera(BLANCO, 0.03, (sx * 0.56 - 0.02, -0.5, 0.15))
p.prisma("#7f93a8", [(-0.3, -0.05), (0.32, -0.05), (0.27, 0.12), (0.22, 0.3), (0.2, 0.44), (0.08, 0.38), (-0.05, 0.27), (-0.18, 0.13)], 0.16, (0, 0.05, 0.36), rot=RZ(PI / 2))
p.fin()
p = pieza("cabeza_arcoiris", "Arcoíris")
for k, c in enumerate(("#ff5a5a", "#ff9d3a", "#ffd93a", "#5cd36a", "#4aa8ff", "#9b6bff")): p.arco(c, 0.42 - 0.05 * k, 0.032, 0, PI, (0, 0, 0), rot=RX, seg=28, sub=8)
for sx in (-1, 1):
    for x, z, r in ((0.3, -0.02, 0.12), (0.18, -0.05, 0.09), (0.42, -0.05, 0.09), (0.3, 0.08, 0.08)): p.esfera("#fbfdff", r, (sx * x, -0.02, z))
p.fin()
p = pieza("cabeza_cresta", "Cresta punk")
cols = ("#ff4f9a", "#ff5fd0", "#e46bff", "#b46bff", "#8b7bff", "#6b8bff", "#4aa8ff", "#3ec0ff", "#3ed0ff")
for k in range(9):
    y = -0.48 + 1.0 * k / 8; hh = 0.3 + 0.22 * math.sin(PI * (k + 0.5) / 9); sx = 1 if k % 2 else -1
    R = Matrix.Rotation(inclina(y) - 0.3, 4, "X") @ Matrix.Rotation(sx * 0.28, 4, "Y"); base = Vector((sx * 0.035, y, zcab(y) - 0.07))
    p.cono(cols[k], 0.12, 0.0, hh, tuple(base + R @ Vector((0, 0, hh / 2))), rot=R, esc=(0.7, 1, 1), seg=16)
p.fin()
p = pieza("cabeza_nube", "Nubecita")                                 # flota encima y le llueve
h = p.hijo("flota", (0, 0, 0.62))
for x, y, z, r in ((0, 0, 0.02, 0.22), (-0.22, 0.02, -0.03, 0.17), (0.22, 0.02, -0.04, 0.16), (-0.1, 0.05, 0.13, 0.16), (0.12, 0.03, 0.11, 0.15), (0, 0.12, 0, 0.2)): h.esfera("#f4f7fb", r, (x, y, z))
for sx in (-1, 1): h.esfera(NEGRO, 0.026, (sx * 0.07, -0.205, 0.04)); h.esfera("#ff9db8", 1, (sx * 0.135, -0.175, -0.01), esc=(0.035, 0.012, 0.022))
h.arco(NEGRO, 0.035, 0.009, PI * 1.15, PI * 1.85, (0, -0.215, 0.0), rot=RX, seg=10, sub=6)
for k, x in enumerate((-0.12, 0.03, 0.15)): g = h.hijo("gota", (x, 0, -0.2)); g.esfera("#5fb4ff", 0.035, (0, 0, 0)); g.cono("#5fb4ff", 0.034, 0.0, 0.06, (0, 0, 0.045), seg=10)
p.fin()
p = pieza("cabeza_flores", "Corona de flores"); p.toro("#4f9a4a", 0.55, 0.05, (0, 0, 0.0), sub=8)
for i in range(10):
    a = 2 * PI * i / 10 + 0.1; flor(p, Vector((0.55 * C(a), 0.55 * S(a), 0.05)), RZ(a) @ RYq(0.75), ("#ff8fb1", "#ffffff", "#ffd23f", "#c9a7ff", "#ffb38a")[i % 5], s=0.13, centro=("#ffd23f", "#ffb627")[i % 2])
    b = a + PI / 10; p.esfera("#5fb35a", 1, (0.58 * C(b), 0.58 * S(b), 0.0), esc=(0.1, 0.04, 0.02), rot=RZ(b + PI / 2) @ RYq(0.3))
p.fin()
p = pieza("cabeza_diablo", "Cuernitos")
for sx in (-1, 1): cuerno(p, "#e53935", bez((sx * 0.28, -0.05, 0.0), (sx * 0.3, -0.06, 0.2), (sx * 0.36, -0.02, 0.32), (sx * 0.47, 0.03, 0.4), 6), 0.1, 0.012, seg=14)
p.fin()
# ---------- cara ----------
p = pieza("cara_nochevieja", "Año nuevo")
for sx in (-1, 1): p.toro(ORO, 0.42, 0.055, (sx * 0.53, 0, 0), rot=RX); p.cono("#3a2257", 0.41, 0.41, 0.03, (sx * 0.53, 0, 0), rot=RX)
puente(p, ORO, 0.24, 0.06); patillas(p, ORO, 0.95, 0.06)
for ch, x in zip("2027", (-0.45, -0.15, 0.15, 0.45)): digito(p, ch, x, 0.62, ORO)
for sx, c in ((-1, ROSA), (1, CELESTE)): p.prisma(c, estrella(0.14), 0.05, (sx * 1.02, 0, 0.42))
p.fin()
p = pieza("cara_buceo", "Buceo")
p.anillo("#1e88e5", 0.62, 0.8, 0.13, (0, -0.03, 0.02), rot=RX, esc=(1.25, 0.82, 1)); p.cono("x#bfe8ff", 0.63, 0.63, 0.03, (0, -0.02, 0.02), rot=RX, esc=(1.25, 0.82, 1))
p.esfera(BLANCO, 1, (-0.42, -0.05, 0.24), esc=(0.16, 0.01, 0.045), rot=RYq(0.5))
for sx in (-1, 1): p.caja(NEGRO, 0.06, 0.65, 0.2, (sx * 1.0, 0.33, 0.02))
cuerno(p, "#ffd23f", bez((0.98, 0.1, -0.45), (1.14, 0.1, -0.05), (1.14, 0.12, 0.45), (1.06, 0.18, 0.95), 8), 0.07, 0.07, seg=12); p.cono(NARANJA, 0.09, 0.09, 0.12, (1.06, 0.18, 1.0), seg=14)
p.fin()
p = pieza("cara_visor", "Visor")
A = 0.95
p.lamina("x#3de0ff", lambda u, v: (1.0 * math.sin(u * A), 0.95 - 1.0 * math.cos(u * A), -0.22 + 0.44 * v), nu=16, nv=3, g=0.05)
for z in (-0.22, 0.22): p.arco("#cfd8e3", 1.0, 0.03, -PI / 2 - A, -PI / 2 + A, (0, 0.95, z), seg=24, sub=8)
for sx in (-1, 1): p.esfera("#cfd8e3", 0.1, (sx * math.sin(A), 0.95 - math.cos(A), 0), esc=(0.6, 1, 1))
h = p.hijo("barre", (0, 0.95, 0)); h.caja("#ff4fd8", 0.05, 0.02, 0.38, (0, -1.045, 0)); p.fin()    # una luz recorre el visor
p = pieza("cara_bigote", "Bigote"); M = "#6b4329"
for sx in (-1, 1):
    pts = bez((sx * 0.06, 0, 0), (sx * 0.26, -0.02, -0.16), (sx * 0.56, -0.02, -0.12), (sx * 0.6, 0, 0.12), 12)
    for i, q in enumerate(pts): t = i / 12; p.esfera(M, 0.11 - 0.075 * t, q)
p.esfera(M, 0.1, (0, 0, 0.01)); p.fin()
# ---------- cuello ----------
p = pieza("cuello_alas", "Alas de ángel")                            # aletean
for sx in (-1, 1):
    h = p.hijo("aletea", (sx * 0.12, 0.45, -0.2))
    for k in range(6):
        ph = math.radians(2 + 11 * k); L = 0.72 + 0.13 * k
        h.esfera(BLANCO, 1, (sx * C(ph) * L * 0.5, 0.0, S(ph) * L * 0.5), esc=(L * 0.5, 0.05, 0.12), rot=RYq(-sx * ph))
    for x, z, e in ((0.18, 0.1, 0.22), (0.34, 0.2, 0.19), (0.14, 0.3, 0.16)): h.esfera("#fff4dc", 1, (sx * x, -0.03, z), esc=(e, 0.07, e * 0.75), rot=RYq(-sx * 0.45))
p.fin()
p = pieza("cuello_murcielago", "Alas de murciélago")                 # aletean
for sx in (-1, 1):
    h = p.hijo("aletea", (sx * 0.12, 0.45, -0.15))
    mem = [(0, -0.05), (0.2, 0.32), (0.6, 0.55), (1.15, 0.5), (1.0, 0.18), (0.82, 0.3), (0.7, 0.04), (0.5, 0.18), (0.36, -0.06), (0.18, 0.08)]
    h.prisma("#6a45a3", [(sx * x, z) for x, z in mem], 0.04)
    for x, z in ((1.15, 0.5), (1.0, 0.18), (0.7, 0.04), (0.36, -0.06)): h.tubo("#3d2463", 0.025, (0, -0.01, 0), (sx * x, -0.01, z), seg=8)
    h.esfera("#3d2463", 0.06, (0, -0.01, 0))
p.fin()
p = pieza("cuello_capa", "Capa de héroe"); p.correa("#c62828", 1.025, 0.14, 0.05); p.esfera(ORO, 0.14, (0, -1.08, 0)); p.prisma("#fff1b8", estrella(0.09), 0.06, (0, -1.2, 0))
h = p.hijo("tela", (0, 0.95, -0.05))                                 # tela: cae un poco hacia el suelo y ondea al moverse
# la capa rodea la espalda como un abrigo: sale del cuello y se abre hacia atrás y hacia los lados al bajar, para ir por
# fuera del lomo (de lado no asoma por delante y por detrás no se mete en el cuerpo)
def capa_pt(u, v):
    R, th = 1.0 + 1.15 * v, u * (0.95 + 0.25 * v)
    return (R * math.sin(th), -0.95 + R * math.cos(th) + 0.3 * v, -1.26 * v - 0.1 * (1 - u * u) * v)
h.lamina("#e53935", capa_pt, nu=14, nv=8, g=0.05)
p.fin()
p = pieza("cuello_flotador", "Flotador de patito")                   # va sujeto al cuerpo (al lomo, ver WEAR_ITEM.hueso en la web)
h = p
for k in range(8): h.arco((ROJO, BLANCO)[k % 2], 1.28, 0.36, 2 * PI * k / 8, 2 * PI * (k + 1) / 8, seg=6, sub=14, tapas=False)
h.esfera("#ffd23f", 0.3, (0, -1.42, 0.5)); h.cono(NARANJA, 0.1, 0.02, 0.2, (0, -1.74, 0.46), rot=RX, esc=(1, 0.55, 1), seg=14)
for sx in (-1, 1): h.esfera(NEGRO, 0.045, (sx * 0.12, -1.67, 0.6)); h.esfera("#ff9db8", 1, (sx * 0.2, -1.6, 0.47), esc=(0.05, 0.02, 0.035))
p.fin()
p = pieza("cuello_luces", "Luces de Navidad"); p.toro("#2e6b3a", 1.03, 0.035, sub=8)
for i in range(12):                                                 # cada bombilla parpadea a su ritmo
    a = 2 * PI * i / 12; b = (1.06 * C(a), 1.06 * S(a), -0.03); p.cono("#2e6b3a", 0.05, 0.05, 0.08, (b[0], b[1], b[2] - 0.02), seg=10)
    g = p.hijo("brilla", (b[0], b[1], b[2] - 0.06)); g.esfera(("#ff4d4d", "#ffd23f", "#4dd96b", "#4aa8ff", "#ff7ad9")[i % 5], 1, (0, 0, -0.1), esc=(0.075, 0.075, 0.12))
p.fin()
p = pieza("cuello_pinchos", "Collar de pinchos"); p.correa(NEGRO, 1.04, 0.32, 0.08)
for i in range(10): a = 2 * PI * (i + 0.5) / 10; p.cono("#dfe4ea", 0.08, 0.0, 0.22, (1.17 * C(a), 1.17 * S(a), 0), rot=RZ(a) @ RYq(PI / 2), seg=14)
p.toro("#dfe4ea", 0.1, 0.03, (0, -1.15, -0.13), rot=RX, seg=14, sub=6)
p.fin()
# ---------- exportar ----------
bpy.ops.object.select_all(action="SELECT")
kw = dict(filepath=os.path.join(OUT, "accesorios.glb"), export_format="GLB", export_yup=True, export_apply=True, export_animations=False)
try: bpy.ops.export_scene.gltf(export_texcoords=False, **kw)
except TypeError: bpy.ops.export_scene.gltf(**kw)
print("EXPORTADO", os.path.getsize(os.path.join(OUT, "accesorios.glb")), [n for n, _ in LISTA])
# ---------- miniaturas ----------
sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 160; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.display.shading.color_type = "MATERIAL"; sc.display.shading.light = "STUDIO"; sc.view_settings.view_transform = "Standard"
try: sc.display.shading.show_shadows = False; sc.display.shading.show_cavity = True; sc.display.render_aa = "16"
except Exception as e: print(e)
cd = bpy.data.cameras.new("cam"); cd.type = "ORTHO"; cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
raices = [o for o in sc.collection.objects if o.parent is None and o.name != "cam"]
for o in raices:
    vis = {o, *o.children_recursive}
    for x in sc.collection.objects: x.hide_render = x not in vis and x.name != "cam"
    pts = [m.matrix_world @ Vector(c) for m in vis if m.type == "MESH" for c in m.bound_box]; c = sum(pts, Vector()) / len(pts); size = max((p - c).length for p in pts) * 2
    d = Vector((0.45, -1, 0.42 if not o.name.startswith("cuello") else 0.75)).normalized(); cam.location = c + d * 6; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cd.ortho_scale = size * 0.98
    sc.render.filepath = os.path.join(OUT, "miniaturas", o.name + ".png"); bpy.ops.render.render(write_still=True)
print("FIN")
