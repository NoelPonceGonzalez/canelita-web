# Monta el pingüino desde cero: esqueleto propio (Meshy no supo ponérselo), malla operada, pesos y textura mejorada. Se puede repetir.
d = np.load(os.path.join(PERRO, "pinguino_malla.npz"))
P, T, UV, WT, names = d["P"], d["T"], d["UV"], d["WT"], [str(x) for x in d["names"]]
sc = bpy.context.scene
mat = bpy.data.materials.get("Material_0")
for o in [o for o in bpy.data.objects if o.type in ("MESH", "ARMATURE")]:
    dat = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if dat.users == 0: (bpy.data.meshes if isinstance(dat, bpy.types.Mesh) else bpy.data.armatures).remove(dat)
ad = bpy.data.armatures.new("purebind_armature"); arm = bpy.data.objects.new("purebind_armature", ad); sc.collection.objects.link(arm)
bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT"); eb = ad.edit_bones
for n, p, h, t in zip(d["hn"], d["hp"], d["hh"], d["ht"]):
    b = eb.new(str(n)); b.head = Vector(h); b.tail = Vector(t); b.roll = 0
for n, p in zip(d["hn"], d["hp"]):
    if str(p): eb[str(n)].parent = eb[str(p)]; eb[str(n)].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
me = bpy.data.meshes.new("Pinguino"); me.from_pydata(P.tolist(), [], T.tolist()); me.update()
lv = np.zeros(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", lv); assert (lv == T.ravel()).all(), "orden de esquinas distinto"
uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", UV.reshape(-1).astype(np.float32))
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
ob = bpy.data.objects.new("Mesh_0", me); sc.collection.objects.link(ob); ob.parent = arm
for i, n in enumerate(names):
    g = ob.vertex_groups.new(name=n); colw = WT[:, i]
    for v in np.nonzero(colw > 0)[0]: g.add([int(v)], float(colw[v]), "REPLACE")
md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm
nt = mat.node_tree
def carga(nombre, archivo, cs):
    old = bpy.data.images.get(nombre)
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.load(os.path.join(PERRO, archivo)); im.name = nombre; im.colorspace_settings.name = cs; im.pack(); return im
nt.nodes["Image Texture"].image = carga("perro_color", "pinguino_color.png", "sRGB")
nt.nodes["Image Texture.001"].image = carga("perro_normal", "pinguino_normal.png", "Non-Color")
me.materials.append(mat); mat.use_backface_culling = True
for im in list(bpy.data.images):
    if im.users == 0 and im.name.startswith("Image_"): bpy.data.images.remove(im)
print("montado:", len(me.vertices), "vértices,", len(me.polygons), "caras, huesos", len(ad.bones), "grupos", len(ob.vertex_groups))
