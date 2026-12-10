"""Rendre une vue de france/vue3d_ville.py avec Blender en arrière-plan, sans interface (plus sobre en mémoire qu'un Blender ouvert) :

    Blender -b --factory-startup --python france/vue3d_rendu.py -- '<réglages JSON>'

Les réglages : ceux de VILLE (zone, sol, haut, plongee, px, moteur…), et en plus
    sortie       le fichier PNG à écrire
    passes       les passes de Cycles
    pourcent     la taille du rendu, en % de px (100 par défaut)
    appareil     CPU pour rendre sur le processeur
    detail       [x, y, largeur, hauteur] : seulement ce morceau de l'image, centré sur le point (x, y) en Lambert-93, de largeur × hauteur pixels
"""
import json, os, sys, time
import bpy
import numpy as np

t0 = time.time(); V = json.loads(sys.argv[sys.argv.index("--") + 1]); R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V.setdefault("racine", R)
p = bpy.context.preferences.addons["cycles"].preferences           # la carte graphique (Metal sur un Mac)
for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try: p.compute_device_type = t; break
    except TypeError: continue
p.refresh_devices()
for d in p.devices: d.use = True
g = dict(globals(), VILLE=V); exec(open(f"{R}/france/vue3d_ville.py").read(), g); sc = bpy.data.scenes[f"{V['zone']} 3D"]   # VILLE : la scène se construit
if V.get("appareil") == "CPU": sc.cycles.device = "CPU"             # le processeur : plus lent, mais toute la mémoire (la carte graphique en manque pour un grand cadre)
r = sc.render; r.resolution_percentage = int(V.get("pourcent", 100)); sc.cycles.samples = int(V.get("passes", 24)); r.use_persistent_data = False
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.filepath = V["sortie"]
if V.get("detail"):                                                # un morceau de l'image, à pleine taille : pour juger le détail sans tout rendre
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    Zz = g["ZONES"][V["zone"]]; x0, y0, x1, y1 = Zz["bbox"]; d = np.load(f"{R}/{g['VD'](V['zone'])}/{V['zone']}.npz"); m = d["mnt"]; pas = float(d["pas"])
    x, y, w, h = V["detail"]; i, j = int((y1 - y) / pas), int((x - x0) / pas); z0 = float(np.percentile(m, 0.5))
    q = world_to_camera_view(sc, sc.camera, Vector((x - x0, y - y0, (m[i, j] - z0) * float(V.get("sol", 3.0)))))
    W, H = r.resolution_x, r.resolution_y; r.use_border = True; r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = q.x - w / W / 2, q.x + w / W / 2, q.y - h / H / 2, q.y + h / H / 2
print(f"scène prête · {time.time() - t0:.0f} s", flush=True)
bpy.ops.render.render(write_still=True, scene=sc.name)
print(f"ok {V['sortie']} · {time.time() - t0:.0f} s", flush=True)
