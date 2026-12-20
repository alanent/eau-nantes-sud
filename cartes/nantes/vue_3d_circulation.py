"""Vue inclinée en relief de l'affiche « La circulation de l'eau » (grand périmètre), en Blender sans interface.

    TEXTURE=1 python cartes/nantes/affiche_circulation.py 450 grand          # carte seule -> out/_texture_circulation_grand.png
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup -P cartes/nantes/vue_3d_circulation.py -- [apercu] [plein]
    python cartes/nantes/affiche_circulation_3d.py                           # titre, légende -> out/affiche_circulation_eau_3d.*

La carte est drapée sur le relief LiDAR (MNT moyenné à 10 m, hauteurs exagérées ×EXAG), posé comme un bloc de papier
à tranche bleue sur une feuille crème. Un soleil rasant du nord-ouest fait ressortir coteaux et vallons.
Sortie : out/_3d_circulation.png (+ out/_3d_circulation.json : exagération, angle).
"""
import bpy, json, sys, os, math
import numpy as np
from mathutils import Vector

ROOT = os.getcwd()
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "apercu" in args
PLEIN = "plein" in args                          # plein cadre : la carte remplit toute l'affiche (vue à 58°)
X0, Y0, X1, Y1 = json.load(open(f"{ROOT}/data/grand/meta.json"))["bbox_l93"]
CELL, EXAG = 10, 9.0
ELEV = float(os.environ.get('CAM_E', 58.0 if PLEIN else 47.0))   # angle de la caméra au-dessus de l'horizon
PX = (8268, 5906)                                # 70 × 50 cm à 300 dpi
U = (X1 - X0) / 1600.0
PAPER = (0.905, 0.871, 0.799)                    # crème (linéaire)
BLEU = (0.008, 0.023, 0.319)                     # outremer (linéaire)

z = np.load(f"{ROOT}/data/grand_fin/mnt_10m_plat.npy")       # produit par TEXTURE=1 affiche_circulation.py (plans d'eau aplanis)
k = 3 if PREVIEW else 1
H, W = z.shape[0] // k, z.shape[1] // k
z = np.clip(z[:H * k, :W * k].reshape(H, k, W, k).mean((1, 3)), -2, None); k *= CELL // 2
cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; step = 2 * k
xs = (X0 + (np.arange(W) + 0.5) * step - cx) / U; ys = (Y1 - (np.arange(H) + 0.5) * step - cy) / U
gx, gy = np.meshgrid(xs, ys)
verts = np.column_stack([gx.ravel(), gy.ravel(), z.ravel() * EXAG / U]).astype("f4")
ii = np.arange(H * W).reshape(H, W)
quads = np.column_stack([ii[1:, :-1].ravel(), ii[1:, 1:].ravel(), ii[:-1, 1:].ravel(), ii[:-1, :-1].ravel()])
uv_u = (gx * U + cx - X0) / (X1 - X0); uv_v = (gy * U + cy - Y0) / (Y1 - Y0)
ring = np.concatenate([ii[0, :], ii[1:, -1], ii[-1, -2::-1], ii[-2:0:-1, 0]])
BASE_Z = float(verts[:, 2].min()) - 22.0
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
me.polygons.foreach_set("use_smooth", np.r_[np.ones(n_top, bool), np.zeros(len(quads) - n_top, bool)])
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
ob.data.materials.append(papier("Carte", f"{ROOT}/out/_texture_circulation_grand.png"))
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
R = float(os.environ.get('CAM_R', 2650.0 if PLEIN else 3980.0)); el = math.radians(ELEV)
target = Vector((0, float(os.environ.get('CAM_T', -0.03 if PLEIN else 0.035)) * depth, 0))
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
OUT = f"{ROOT}/out/_3d_circulation{'_plein' if PLEIN else ''}{'_apercu' if PREVIEW else ''}.png"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
json.dump(dict(exag=EXAG, elev=ELEV, cell=CELL), open(f"{ROOT}/out/_3d_circulation.json", "w"))
print("rendu", OUT)
