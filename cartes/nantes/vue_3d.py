"""Vue inclinée 3D d'une affiche (Blender en arrière-plan, sans toucher à la session ouverte).

    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup -P cartes/nantes/vue_3d.py -- <zone> [apercu]

Le relief LiDAR (MNT, exagéré) porte la texture de l'affiche à plat avec ses noms (out/_texture_<zone>.png,
produite par `TEXTURE=1 python cartes/nantes/affiche_relief.py <zone>`), posé comme un bloc à tranche sombre.
Sortie : out/_3d_<zone>.png
"""
import bpy, json, sys, os, math
import numpy as np
from mathutils import Vector

ROOT = os.getcwd()
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ZN = args[0] if args else "sud_loire"
PREVIEW = "apercu" in args
PLEIN = "plein" in args          # plein cadre : la carte remplit toute l'affiche (caméra plus haute et plus proche), sortie out/_3d_<zone>_plein.png
ZONES = {   # emprise (= texture), source MNT 2 m, pas du maillage (m), exagération, format, caméra (élévation°, recul)
    "blordiere": dict(bbox=(355800, 6683520, 358200, 6686880), mnt="data/ext", cell=4, exag=3.0, px=(5906, 8268), elev=48, dist=0.8),
    "reze":      dict(bbox=(351600, 6679900, 358600, 6689700), mnt="data/ext", cell=6, exag=5.0, px=(5906, 8268), elev=46, dist=0.8),
    "sud_loire": dict(bbox=(346000, 6678400, 362000, 6689600), mnt="data/ext", cell=10, exag=9.0, px=(11811, 8268), elev=40, dist=1.0),
    "grand":     dict(bbox=(341000, 6675100, 367000, 6693300), mnt="data/grand", cell=12, exag=10.0, px=(11811, 8268), elev=40, dist=1.0),
    # affiches claires de Nantes Métropole (texture de cartes/nantes/affiche_nm.py)
    "nm_nm":    dict(bbox=(328000, 6676200, 371200, 6705000), mnt="data/nm", cell=16, exag=14.0, px=(8858, 5906), elev=40, dist=1.0, clair=True),
    "nm_loire": dict(bbox=(348000, 6684000, 362000, 6694000), mnt="data/nm", cell=6, exag=8.0, px=(8268, 5906), elev=40, dist=1.0, clair=True),
    "nm_sevre": dict(bbox=(355500, 6677500, 369500, 6687500), mnt="data/nm", cell=6, exag=8.0, px=(8268, 5906), elev=40, dist=1.0, clair=True),
    "nm_erdre": dict(bbox=(353000, 6691000, 363000, 6705000), mnt="data/nm", cell=6, exag=8.0, px=(5906, 8268), elev=46, dist=0.8, clair=True),
}
Z = ZONES[ZN.replace("_ortho", "").replace("_mixte", "").replace("_uni", "").replace("_milieux", "")]      # variantes de fond de affiche_nm.py : même cadrage, autre texture
X0, Y0, X1, Y1 = Z["bbox"]
CELL, EXAG = Z["cell"], Z["exag"]
U = (X1 - X0) / 1600.0                       # le bloc fait toujours 1600 unités de large

# ---------------- relief : MNT 2 m moyenné au pas CELL
EX = json.load(open(f"{ROOT}/{Z['mnt']}/meta.json"))["bbox_l93"]
m2 = np.load(f"{ROOT}/{Z['mnt']}/mnt_2m.npy", mmap_mode="r")
k = int(CELL // 2) * (2 if PREVIEW else 1)
r0, c0 = int((EX[3] - Y1) / 2), int((X0 - EX[0]) / 2)
H, W = int((Y1 - Y0) / 2) // k, int((X1 - X0) / 2) // k
z = np.asarray(m2[r0:r0 + H * k, c0:c0 + W * k], dtype="f4").reshape(H, k, W, k).mean((1, 3))
step_m = 2 * k
if os.path.exists(f"{ROOT}/out/_mnt_{ZN}.npy"):      # relief nettoyé par affiche_nm.py (ponts et pics retirés), au pas de la texture
    a = np.load(f"{ROOT}/out/_mnt_{ZN}.npy"); p = (X1 - X0) / a.shape[1]; k = max(1, int(round(CELL / p))) * (2 if PREVIEW else 1)
    H, W = a.shape[0] // k, a.shape[1] // k; z = a[:H * k, :W * k].reshape(H, k, W, k).mean((1, 3)); step_m = p * k
z = np.clip(z, -3, None)
cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
xs = (X0 + (np.arange(W) + 0.5) * step_m - cx) / U
ys = (Y1 - (np.arange(H) + 0.5) * step_m - cy) / U
gx, gy = np.meshgrid(xs, ys)
verts = np.column_stack([gx.ravel(), gy.ravel(), (z.ravel() * EXAG / U)]).astype("f4")
ii = np.arange(H * W).reshape(H, W)
quads = np.column_stack([ii[1:, :-1].ravel(), ii[1:, 1:].ravel(), ii[:-1, 1:].ravel(), ii[:-1, :-1].ravel()])
uv_u = (gx * U + cx - X0) / (X1 - X0); uv_v = (gy * U + cy - Y0) / (Y1 - Y0)
# tranche du bloc
ring = np.concatenate([ii[0, :], ii[1:, -1], ii[-1, -2::-1], ii[-2:0:-1, 0]])
BASE_Z = float(verts[:, 2].min()) - 30.0
nb = len(verts)
bottom = verts[ring].copy(); bottom[:, 2] = BASE_Z
verts = np.vstack([verts, bottom])
kk = np.arange(len(ring)); k2 = (kk + 1) % len(ring)
skirt = np.column_stack([ring[kk], nb + kk, nb + k2, ring[k2]])
n_top = len(quads)
quads = np.vstack([quads, skirt])

# ---------------- scène vierge
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
me = bpy.data.meshes.new("relief")
me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel())
me.loops.add(quads.size); me.loops.foreach_set("vertex_index", quads.ravel().astype("i4"))
me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype="i4"))
me.polygons.foreach_set("loop_total", np.full(len(quads), 4, dtype="i4"))
me.update(calc_edges=True)
uv = me.uv_layers.new(name="UV")
uvs = np.column_stack([uv_u.ravel(), uv_v.ravel()]); uvs = np.vstack([uvs, uvs[ring]])
uv.data.foreach_set("uv", uvs[quads.ravel()].ravel().astype("f4"))
me.polygons.foreach_set("use_smooth", np.r_[np.ones(n_top, bool), np.zeros(len(quads) - n_top, bool)])
me.polygons.foreach_set("material_index", np.r_[np.zeros(n_top, "i4"), np.ones(len(quads) - n_top, "i4")])
ob = bpy.data.objects.new("Relief", me); sc.collection.objects.link(ob)

mat = bpy.data.materials.new("Carte"); mat.use_nodes = True
nt = mat.node_tree; N = nt.nodes
for n in list(N): N.remove(n)
out = N.new("ShaderNodeOutputMaterial")
tex = N.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f"{ROOT}/out/_texture_{ZN}.png"); tex.interpolation = "Cubic"
tex.extension = "EXTEND"
bsdf = N.new("ShaderNodeBsdfDiffuse")
emi = N.new("ShaderNodeEmission"); emi.inputs["Strength"].default_value = float(os.environ.get("EMI", 0.30)) if Z.get("clair") else 0.7
add = N.new("ShaderNodeAddShader")
nt.links.new(tex.outputs["Color"], bsdf.inputs["Color"]); nt.links.new(tex.outputs["Color"], emi.inputs["Color"])
nt.links.new(bsdf.outputs[0], add.inputs[0]); nt.links.new(emi.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], out.inputs["Surface"])
ob.data.materials.append(mat)
rim = bpy.data.materials.new("Tranche"); rim.use_nodes = True
rb = next(n for n in rim.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
rb.inputs["Base Color"].default_value = (0.80, 0.77, 0.70, 1) if Z.get("clair") else (0.012, 0.022, 0.045, 1); rb.inputs["Roughness"].default_value = 0.6
ob.data.materials.append(rim)

sun = bpy.data.lights.new("Soleil", "SUN"); sun.energy = float(os.environ.get("SUN", 2.5)) if Z.get("clair") else 3.0; sun.angle = math.radians(3)
so = bpy.data.objects.new("Soleil", sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(62), 0, math.radians(-115))
sc.world = bpy.data.worlds.new("Nuit"); sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.0024, 0.0045, 0.009, 1)
if Z.get("clair"):   # fond papier (#f5f2ea) vu par la caméra, mais lumière ambiante faible pour ne pas brûler la carte claire
    wn = sc.world.node_tree; bg.inputs["Color"].default_value = (1, 1, 1, 1); bg.inputs["Strength"].default_value = float(os.environ.get("AMB", 0.25))
    b2 = wn.nodes.new("ShaderNodeBackground"); b2.inputs["Color"].default_value = (0.913, 0.887, 0.823, 1)
    lp = wn.nodes.new("ShaderNodeLightPath"); mx = wn.nodes.new("ShaderNodeMixShader"); wo = next(n for n in wn.nodes if n.type == "OUTPUT_WORLD")
    wn.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); wn.links.new(bg.outputs[0], mx.inputs[1]); wn.links.new(b2.outputs[0], mx.inputs[2]); wn.links.new(mx.outputs[0], wo.inputs["Surface"])

# caméra depuis le sud : recul proportionnel à la taille du bloc
depth = 1600.0 * (Y1 - Y0) / (X1 - X0)
cam = bpy.data.cameras.new("Cam"); cam.lens = 50; cam.sensor_width = 36; cam.clip_end = 50000
port = Z["px"][1] > Z["px"][0]
co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
R = 2700.0 * Z["dist"] * max(1.0, depth / 1120.0) ** (0.9 if port else 0.75)
el = math.radians(Z["elev"])
target = Vector((0, (-0.2 if port else -0.09) * depth, 0))
if PLEIN: cam.lens = 70; el = math.radians(float(os.environ.get("CAM_E", 66))); R = float(os.environ.get("CAM_R", 2800)); target = Vector((0, float(os.environ.get("CAM_T", -0.02)) * depth, 0))
co.location = target + Vector((0, -R * math.cos(el), R * math.sin(el)))
co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()

if os.path.exists(f"{ROOT}/out/_noms_{ZN}.json"):     # place à l'image de chaque nom (et de deux points qui donnent sa direction), pour l'écrire à plat ensuite
    from bpy_extras.object_utils import world_to_camera_view
    sc.render.resolution_x, sc.render.resolution_y = Z["px"]; bpy.context.view_layer.update()
    def vue(x, y):
        r_, c_ = min(max(int((Y1 - y) / step_m), 0), H - 1), min(max(int((x - X0) / step_m), 0), W - 1)
        v = world_to_camera_view(sc, co, Vector(((x - cx) / U, (y - cy) / U, float(z[r_, c_]) * EXAG / U))); return round(v.x, 5), round(v.y, 5)
    L = []
    for l in json.load(open(f"{ROOT}/out/_noms_{ZN}.json")):
        (u, v), (au, av), (bu, bv) = vue(l["x"], l["y"]), vue(*l["a"]), vue(*l["b"]); L.append(dict(t=l["t"], g=l["g"], s=l["s"], u=u, v=v, au=au, av=av, bu=bu, bv=bv))
    json.dump(L, open(f"{ROOT}/out/_3d_{ZN}{'_plein' if PLEIN else ''}.json", "w"))
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: pass
px = Z["px"]
sc.render.resolution_x, sc.render.resolution_y = (px[0] // 6, px[1] // 6) if PREVIEW else px
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
try: sc.eevee.taa_render_samples = 16 if PREVIEW else 64
except Exception: pass
sc.render.image_settings.file_format = "PNG"
OUT = f"{ROOT}/out/_3d_{ZN}{'_plein' if PLEIN else ''}{'_apercu' if PREVIEW else ''}.png"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("rendu", OUT)
