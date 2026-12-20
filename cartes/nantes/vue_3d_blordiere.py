"""Vue inclinée en relief du quartier de la Blordière (affiche « La circulation de l'eau »), en Blender sans interface.

    TEXTURE=1 python cartes/nantes/affiche_circulation_blordiere.py 600        # carte seule + data/blordiere/relief_3d.npy
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup -P cartes/nantes/vue_3d_blordiere.py -- [apercu]
    python cartes/nantes/affiche_blordiere_3d.py                               # encart titre -> out/affiche_blordiere_eau_3d.*

La carte est drapée sur le relief LiDAR au pas de 1 m (hauteurs ×EXAG). Les bâtiments BD TOPO sont levés à leur hauteur (×HB) :
ils portent une ombre sous le soleil du nord-ouest. Plein cadre, format 50 × 70 cm. Réglages par variables : CAM_E, CAM_R, CAM_T.
Sortie : out/_3d_blordiere.png (+ out/_3d_blordiere.json).
"""
import bpy, json, sys, os, math
import numpy as np
from mathutils import Vector

ROOT = os.getcwd()
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "apercu" in args
X0, X1, Y0, Y1 = 355800, 358200, 6683800, 6686773   # même cadre que cartes/nantes/affiche_circulation_blordiere.py
EXAG, HB = 3.0, 1.8                              # exagération du relief ; des hauteurs de bâtiments
ELEV = float(os.environ.get('CAM_E', 60.0))      # angle de la caméra au-dessus de l'horizon
PX = (5906, 8268)                                # 50 × 70 cm à 300 dpi
U = (X1 - X0) / 1600.0
PAPER = (0.905, 0.871, 0.799)                    # crème (linéaire)
BLEU = (0.008, 0.023, 0.319)                     # outremer (linéaire)

sol, hb = np.load(f"{ROOT}/data/blordiere/relief_3d.npy")    # sol (eau aplanie) et hauteur des bâtiments, pas de 1 m
z = sol * EXAG + hb * HB
k = 3 if PREVIEW else 1
H, W = z.shape[0] // k, z.shape[1] // k
z = z[:H * k:k, :W * k:k] if k > 1 else z
cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; step = k
xs = (X0 + (np.arange(W) + 0.5) * step - cx) / U; ys = (Y1 - (np.arange(H) + 0.5) * step - cy) / U
gx, gy = np.meshgrid(xs, ys)
verts = np.column_stack([gx.ravel(), gy.ravel(), z.ravel() / U]).astype("f4")
ii = np.arange(H * W).reshape(H, W)
quads = np.column_stack([ii[1:, :-1].ravel(), ii[1:, 1:].ravel(), ii[:-1, 1:].ravel(), ii[:-1, :-1].ravel()])
uv_u = (gx * U + cx - X0) / (X1 - X0); uv_v = (gy * U + cy - Y0) / (Y1 - Y0)
ring = np.concatenate([ii[0, :], ii[1:, -1], ii[-1, -2::-1], ii[-2:0:-1, 0]])
BASE_Z = float(verts[:, 2].min()) - 12.0
nb = len(verts); bottom = verts[ring].copy(); bottom[:, 2] = BASE_Z
verts = np.vstack([verts, bottom])
kk = np.arange(len(ring)); k2 = (kk + 1) % len(ring)
skirt = np.column_stack([ring[kk], nb + kk, nb + k2, ring[k2]])
n_top = len(quads); quads = np.vstack([quads, skirt])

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
me.polygons.foreach_set("use_smooth", np.zeros(len(quads), bool))
me.polygons.foreach_set("material_index", np.r_[np.zeros(n_top, "i4"), np.ones(len(quads) - n_top, "i4")])
ob = bpy.data.objects.new("Relief", me); sc.collection.objects.link(ob)

def papier(name, color_socket_from=None, color=None, emis=0.50):
    """diffus + émission : la couleur de la carte reste fidèle, le soleil ne fait que moduler"""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); d = N.new("ShaderNodeBsdfDiffuse"); e = N.new("ShaderNodeEmission"); a = N.new("ShaderNodeAddShader")
    e.inputs["Strength"].default_value = emis
    if color_socket_from:
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(color_socket_from); t.interpolation = "Cubic"; t.extension = "EXTEND"
        nt.links.new(t.outputs["Color"], d.inputs["Color"]); nt.links.new(t.outputs["Color"], e.inputs["Color"])
    else:
        d.inputs["Color"].default_value = (*color, 1); e.inputs["Color"].default_value = (*color, 1)
    nt.links.new(d.outputs[0], a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], out.inputs["Surface"])
    return mat
ob.data.materials.append(papier("Carte", f"{ROOT}/out/_texture_blordiere.png"))
ob.data.materials.append(papier("Tranche", color=BLEU, emis=0.6))
# feuille de papier sous le bloc
bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, BASE_Z))
bpy.context.active_object.data.materials.append(papier("Feuille", color=PAPER, emis=0.56))

sun = bpy.data.lights.new("Soleil", "SUN"); sun.energy = 2.2; sun.angle = math.radians(4)
so = bpy.data.objects.new("Soleil", sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(58), 0, math.radians(-125))      # lumière du nord-ouest, ~32° au-dessus de l'horizon
sc.world = bpy.data.worlds.new("Papier"); sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (*PAPER, 1); bg.inputs["Strength"].default_value = 0.0

depth = 1600.0 * (Y1 - Y0) / (X1 - X0)
cam = bpy.data.cameras.new("Cam"); cam.lens = 70; cam.sensor_width = 36; cam.clip_end = 80000
co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
R = float(os.environ.get('CAM_R', 3050.0)); el = math.radians(ELEV)
target = Vector((0, float(os.environ.get('CAM_T', -0.07)) * depth, 0))
co.location = target + Vector((0, -R * math.cos(el), R * math.sin(el)))
co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()

for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: pass
sc.render.resolution_x, sc.render.resolution_y = (PX[0] // 5, PX[1] // 5) if PREVIEW else PX
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
try: sc.eevee.taa_render_samples = 16 if PREVIEW else 64
except Exception: pass
sc.render.image_settings.file_format = "PNG"
OUT = f"{ROOT}/out/_3d_blordiere{'_apercu' if PREVIEW else ''}.png"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
lab = []                                          # position à l'image (0-1, depuis le bas gauche) des noms de lieux, posés ensuite à plat
for e in json.load(open(f"{ROOT}/data/blordiere/etiquettes_3d.json")):
    r = min(max(int(Y1 - e["y"]), 0), sol.shape[0] - 1); c = min(max(int(e["x"] - X0), 0), sol.shape[1] - 1)
    zz = float(sol[max(r - 15, 0):r + 15, max(c - 15, 0):c + 15].max()) * EXAG + 14 * HB
    v = world_to_camera_view(sc, co, Vector(((e["x"] - cx) / U, (e["y"] - cy) / U, zz / U)))
    lab.append(dict(n=e["n"], fort=e["fort"], u=v.x, v=v.y))
json.dump(dict(exag=EXAG, hb=HB, elev=ELEV, labels=lab), open(f"{ROOT}/out/_3d_blordiere.json", "w"), ensure_ascii=False)
print("rendu", OUT)
