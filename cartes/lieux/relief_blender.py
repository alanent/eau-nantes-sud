"""Le relief ombré d'une carte rendu par Blender (Cycles) : le terrain en 3D, vu d'en haut, éclairé par un soleil et par le ciel.

    Blender -b --factory-startup --python cartes/lieux/relief_blender.py -- MNT.npy SORTIE.png LARGEUR HAUTEUR [PAS_MNT FACTEUR EXAG SOLEIL]

MNT.npy   : grille d'altitudes (float32, m), ligne 0 au nord, qui couvre exactement le cadre de la carte (ex. data/lf/mnt_5m.npy)
SORTIE    : PNG 16 bits en niveaux de gris, LARGEUR × HAUTEUR pixels : les pixels de la carte (zone.py le relit tel quel)
PAS_MNT   : pas de la grille, m (5) ; FACTEUR : on moyenne FACTEUR × FACTEUR cases (4 : un maillage de 20 m)
EXAG      : relief grossi (3) ; SOLEIL : hauteur du soleil au-dessus de l'horizon, degrés (30). Le soleil vient du nord-ouest.

Caméra orthographique : pas de perspective, chaque pixel tombe à sa place sur la carte. La vue de biais (PLAN) se fait ensuite
dans zone.py, sur l'image finie. Avec --factory-startup, les préférences de Blender de l'utilisateur ne sont ni lues ni changées.
"""
import math, sys, time
import bpy, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
MNT, SORTIE, LX, LY = a[0], a[1], int(a[2]), int(a[3])
PAS, F, EXAG, SOLEIL = (float(a[4]) if len(a) > 4 else 5.0), (int(a[5]) if len(a) > 5 else 4), (float(a[6]) if len(a) > 6 else 3.0), (float(a[7]) if len(a) > 7 else 30.0)
t0 = time.time()

m = np.load(MNT, mmap_mode="r"); H0, W0 = (m.shape[0] // F) * F, (m.shape[1] // F) * F; z = np.empty((H0 // F, W0 // F), np.float32)
for i in range(0, H0, 400 * F): z[i // F:(i + 400 * F) // F] = np.asarray(m[i:i + 400 * F, :W0]).reshape(-1, F, W0 // F, F).mean((1, 3))
ny, nx = z.shape; R = PAS * F; W, H = m.shape[1] * PAS, m.shape[0] * PAS; z0 = float(np.percentile(z, 1))
print(f"maillage {nx}×{ny} de {R:g} m, {z.min():.0f} à {z.max():.0f} m, {time.time() - t0:.0f} s", flush=True)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)         # la scène de départ de Blender, vidée
sc = bpy.context.scene
ii, jj = np.mgrid[0:ny, 0:nx]
co = np.stack([(jj.ravel() + 0.5) * R, (ny - ii.ravel() - 0.5) * R, (z.ravel() - z0) * EXAG], 1).astype(np.float32); del ii, jj
q = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]).ravel().astype(np.int32)
me = bpy.data.meshes.new("relief")
me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); del co
me.loops.add(4 * len(q)); me.loops.foreach_set("vertex_index", np.stack([q, q + nx, q + nx + 1, q + 1], 1).ravel())
me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(q), 4, dtype=np.int32)); del q
me.update(calc_edges=True); me.shade_smooth()
ob = bpy.data.objects.new("relief", me); sc.collection.objects.link(ob)
print(f"{len(me.vertices):,} sommets, {time.time() - t0:.0f} s".replace(",", " "), flush=True)

mat = bpy.data.materials.new("blanc"); mat.use_nodes = True                # un plâtre blanc mat
bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bs.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); bs.inputs["Roughness"].default_value = 1.0
for nm in ("Specular IOR Level", "Specular"):
    if nm in bs.inputs: bs.inputs[nm].default_value = 0.0
me.materials.append(mat)
cd = bpy.data.cameras.new("dessus"); cd.type = "ORTHO"; cd.ortho_scale = max(W, H); cd.clip_start = 1.0; cd.clip_end = float(z.max() - z0) * EXAG + 2000
cam = bpy.data.objects.new("dessus", cd); sc.collection.objects.link(cam); cam.location = (W / 2, H / 2, float(z.max() - z0) * EXAG + 1000); sc.camera = cam
ld = bpy.data.lights.new("soleil", "SUN"); ld.energy = 1.0; ld.angle = math.radians(3.0)
sun = bpy.data.objects.new("soleil", ld); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(90 - SOLEIL), 0, math.radians(225))  # la lumière vient du nord-ouest
wo = bpy.data.worlds.new("ciel"); wo.use_nodes = True; sc.world = wo        # le ciel : une lumière blanche venue de partout
bg = next(n for n in wo.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.3

try: sc.render.engine = "CYCLES"
except TypeError as e: sys.exit(f"pas de Cycles : {e}")
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(d.type != "CPU" for d in pr.devices): break
for d in pr.devices: d.use = True
sc.cycles.device = "GPU" if any(d.type != "CPU" for d in pr.devices) else "CPU"
sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = LX, LY, 100
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -0.25
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "BW"; sc.render.image_settings.color_depth = "16"
sc.render.filepath = SORTIE
print(f"rendu {LX}×{LY} sur {sc.cycles.device} ({pr.compute_device_type}), relief ×{EXAG:g}, soleil à {SOLEIL:g}°", flush=True)
bpy.ops.render.render(write_still=True)
print(f"BLENDER_OK {SORTIE} {time.time() - t0:.0f} s", flush=True)
