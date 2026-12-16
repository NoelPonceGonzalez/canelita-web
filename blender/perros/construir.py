# Monta el chihuahua: malla operada (chihuahua_malla.npz), huesos nuevos de la cara y textura mejorada. Se puede repetir.
d = np.load(os.path.join(PERRO, NOMBRE + "_malla.npz"))
P, T, UV, WT, names = d["P"], d["T"], d["UV"], d["WT"], [str(x) for x in d["names"]]
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
if arm.animation_data: arm.animation_data.action = None
arm.location = (0, 0, 0.375)                              # como viene de Meshy: con las animaciones, las patas quedan en el suelo (z = 0)
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
for n in [str(x) for x in d["hn"]][::-1]:
    if n in eb: eb.remove(eb[n])
for n, p, h, t in zip(d["hn"], d["hp"], d["hh"], d["ht"]):
    b = eb.new(str(n)); b.head = Vector(h); b.tail = Vector(t); b.parent = eb[str(p)]; b.use_connect = False; b.roll = 0
bpy.ops.object.mode_set(mode="OBJECT")
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    m_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if m_.users == 0: bpy.data.meshes.remove(m_)
me = bpy.data.meshes.new("Chihuahua"); me.from_pydata(P.tolist(), [], T.tolist()); me.update()
lv = np.zeros(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", lv); assert (lv == T.ravel()).all(), "orden de esquinas distinto"
uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", UV.reshape(-1).astype(np.float32))
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
ob = bpy.data.objects.new("Mesh_0", me); sc.collection.objects.link(ob); ob.parent = arm
for i, n in enumerate(names):
    g = ob.vertex_groups.new(name=n); col = WT[:, i]
    for v in np.nonzero(col > 0)[0]: g.add([int(v)], float(col[v]), "REPLACE")
md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
mat = bpy.data.materials["Material_0"]; nt = mat.node_tree
def carga(nombre, archivo, cs):
    old = bpy.data.images.get(nombre)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.load(os.path.join(PERRO, archivo)); im.name = nombre; im.colorspace_settings.name = cs; im.pack(); return im
nt.nodes["Image Texture"].image = carga("perro_color", NOMBRE + "_color.png", "sRGB")
nt.nodes["Image Texture.001"].image = carga("perro_normal", NOMBRE + "_normal.png", "Non-Color")
me.materials.append(mat); mat.use_backface_culling = True
for im in list(bpy.data.images):
    if im.users == 0 and im.name.startswith("Image_"): bpy.data.images.remove(im)
print("montado:", len(me.vertices), "vértices,", len(me.polygons), "caras, huesos", len(arm.data.bones), "grupos", len(ob.vertex_groups))
