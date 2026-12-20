"""Rendre une vue de cartes/lieux/vue3d_ville.py avec Blender en arrière-plan, sans interface (plus sobre en mémoire qu'un Blender ouvert) :

    Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '<réglages JSON>'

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

t0 = time.time(); V = json.loads(sys.argv[sys.argv.index("--") + 1]); R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
V.setdefault("racine", R)
p = bpy.context.preferences.addons["cycles"].preferences           # la carte graphique (Metal sur un Mac)
for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try: p.compute_device_type = t; break
    except TypeError: continue
p.refresh_devices()
for d in p.devices: d.use = True
g = dict(globals(), VILLE=V); exec(open(f"{R}/cartes/lieux/vue3d_ville.py").read(), g); sc = bpy.data.scenes[f"{V['zone']} 3D"]   # VILLE : la scène se construit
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
ME = f"{R}/{g['VD'](V['zone'])}/{V['zone']}_fond_{V.get('variante')}_eau.png"
if V.get("variante") and os.path.exists(ME) and "_brut_" in V["sortie"]:   # l'eau peinte sur le relief (dessine) : où on la voit vraiment, après les arbres
    noir = bpy.data.materials.new("noir"); noir.use_nodes = True; nn = noir.node_tree; nn.nodes.clear()   # et les crêtes ; habille la devine en transparence ailleurs
    nn.links.new(nn.nodes.new("ShaderNodeEmission").outputs[0], nn.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]); nn.nodes["Emission"].inputs["Color"].default_value = (0, 0, 0, 1)
    carte = bpy.data.materials[f"{V['zone']}_carte"]; mp_ = next(x for x in carte.node_tree.nodes if x.type == "MAPPING")
    me_ = bpy.data.materials.new("masque_eau"); me_.use_nodes = True; nm = me_.node_tree; nm.nodes.clear()
    tc = nm.nodes.new("ShaderNodeTexCoord"); mp = nm.nodes.new("ShaderNodeMapping"); ti = nm.nodes.new("ShaderNodeTexImage"); em = nm.nodes.new("ShaderNodeEmission"); so = nm.nodes.new("ShaderNodeOutputMaterial")
    for k in ("Location", "Scale"): mp.inputs[k].default_value = mp_.inputs[k].default_value
    ti.image = bpy.data.images.load(ME); ti.image.colorspace_settings.name = "Non-Color"; ti.extension = "CLIP"
    nm.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nm.links.new(mp.outputs["Vector"], ti.inputs["Vector"]); nm.links.new(ti.outputs["Color"], em.inputs["Color"]); nm.links.new(em.outputs[0], so.inputs["Surface"])
    for o in sc.objects:
        for sl in o.material_slots: sl.material = me_ if o.name == f"{V['zone']}_relief" else noir
    for ng in bpy.data.node_groups:
        for n in ng.nodes:
            if n.type == "SET_MATERIAL": n.inputs["Material"].default_value = noir
    w = bpy.data.worlds.new("nuit"); w.use_nodes = True; next(x for x in w.node_tree.nodes if x.type == "BACKGROUND").inputs["Strength"].default_value = 0.0; sc.world = w
    sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0
    try: sc.view_settings.view_transform = "Raw"
    except TypeError: pass
    r.image_settings.color_mode = "BW"; r.filepath = V["sortie"].replace("_brut_", "_masque_eau_")
    try: bpy.ops.render.render(write_still=True, scene=sc.name)
    except RuntimeError as e_:                                      # la carte graphique sans assez de mémoire (un grand cadre, après le rendu) : le processeur
        print(f"masque de l'eau : {e_} ; sur le processeur", flush=True); sc.cycles.device = "CPU"; bpy.ops.render.render(write_still=True, scene=sc.name)
    print(f"ok {r.filepath} · {time.time() - t0:.0f} s", flush=True)
