"""Les vues en 3D du Livradois-Forez, côté Blender : le relief habillé d'une image, vu par une caméra en perspective.

    Blender -b --factory-startup --python cartes/lieux/vue3d_blender.py -- PARAMETRES.json

Lancé par cartes/lieux/vue3d_lf.py (le parc entier) ou cartes/lieux/vue3d_lieu.py (un village, de près), qui écrivent PARAMETRES.json (caméra,
soleil, fichiers) et relisent la vue (PNG RGBA 8 bits, transparent là où il n'y a pas de terrain). On ne garde de chaque maillage
que ce que la caméra voit (et une marge, pour les ombres portées). La distance de chaque pixel à la caméra, qui dit quelles
rivières se voient, est calculée par le script appelant (un rendu de plus ici demandait trop de mémoire).
- Le parc entier : deux maillages, le cadre (relief LiDAR à 20 m, x = X − XA, y = Y − YA, z = (altitude − z0) × exag) et le
  lointain autour (relief national à 100 m).
- Un village (« couches ») : des maillages emboîtés, du plus grossier au plus fin, chacun troué là où le suivant le remplace ;
  leur z est déjà prêt dans un fichier .npy. Chacun est habillé de dalles de photo aérienne, une image par dalle.
Les préférences de Blender ne sont pas touchées.
"""
import json, math, sys, time
import bpy, numpy as np
from mathutils import Matrix, Vector

P = json.load(open(sys.argv[sys.argv.index("--") + 1])); t0 = time.time()
RX, RY = P["res"]
CAM = np.array(P["camera"], float); C, RT, UP, FW = CAM[:3, 3], CAM[:3, 0], CAM[:3, 1], -CAM[:3, 2]; S_ = P["focale"] / P["capteur"]; SH = P["shift"]

def vu(co, marge=0.10):                                             # ce sommet tombe-t-il dans l'image (ou tout près), avant la brume ?
    d = co - C; dep = d @ FW; u = 0.5 + (d @ RT) / dep * S_ - SH[0]; v = 0.5 - ((d @ UP) / dep * S_ - SH[1]) * RX / RY
    return (dep > 0) & (u > -marge) & (u < 1 + marge) & (v > -marge) & (v < 1 + marge) & (np.einsum("ij,ij->i", d, d) < P["dmax"] ** 2)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene

def maille(nom, co, quads):
    me = bpy.data.meshes.new(nom); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    me.loops.add(quads.size); me.loops.foreach_set("vertex_index", np.ascontiguousarray(quads, np.int32).ravel())
    me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.update(calc_edges=True); ob = bpy.data.objects.new(nom, me); sc.collection.objects.link(ob); return ob, me

def terrain(nom, zz, x0, y0, R, trou=None, dalles=None):
    """Un sommet au centre de chaque case de R m (x0 : bord ouest, y0 : bord nord) ; seules les faces vues ; trou = (xa, ya, xb, yb) à laisser vide.
    dalles : la photo en dalles carrées (voir habille), une matière par dalle."""
    ny, nx = zz.shape; x = (x0 + (np.arange(nx) + 0.5) * R).astype(np.float32); y = (y0 - (np.arange(ny) + 0.5) * R).astype(np.float32)
    co = np.empty((ny, nx, 3), np.float32); co[..., 0] = x[None, :]; co[..., 1] = y[:, None]; co[..., 2] = zz; co = co.reshape(-1, 3)
    g = np.zeros(ny * nx, bool)
    for a in range(0, ny * nx, 4_000_000): g[a:a + 4_000_000] = vu(co[a:a + 4_000_000].astype(np.float64))
    g = g.reshape(ny, nx); k = g[:-1, :-1] | g[1:, :-1] | g[1:, 1:] | g[:-1, 1:]
    if trou:                                                        # le lointain passe juste sous le bord du cadre, pas dessous tout entier
        d_ = ((x > trou[0]) & (x < trou[2]))[None, :] & ((y > trou[1]) & (y < trou[3]))[:, None]
        k &= ~(d_[:-1, :-1] & d_[1:, :-1] & d_[1:, 1:] & d_[:-1, 1:])
    q = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :])[k]; quads = np.stack([q, q + nx, q + nx + 1, q + 1], 1); del q, k, g
    pris = np.zeros(ny * nx, bool); pris[quads.ravel()] = True; rang = np.cumsum(pris) - 1
    ob, me = maille(nom, co[pris], rang[quads]); me.shade_smooth()
    if dalles: habille(ob, me, 0.5 * (co[quads[:, 0], :2] + co[quads[:, 2], :2]), dalles)
    print(f"{nom} : {int(pris.sum()):,} sommets de {R:g} m sur {ny * nx:,} · {time.time() - t0:.0f} s".replace(",", " "), flush=True); return ob

def matiere(nom):                                                   # mate, sans reflet
    mat = bpy.data.materials.new(nom); mat.use_nodes = True; nt = mat.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 1.0
    for nm in ("Specular IOR Level", "Specular"):
        if nm in bs.inputs: bs.inputs[nm].default_value = 0.0
    return mat, nt, bs
def photo(nom, image, x0, y0, w, h):                                # l'image posée sur le terrain : u = (x − x0) / w, v = (y − y0) / h (y0 : bord sud)
    mat, nt, bs = matiere(nom); tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / w, 1 / h, 1); mp.inputs["Location"].default_value = (-x0 / w, -y0 / h, 0)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(image); tx.extension = "EXTEND"; tx.interpolation = "Cubic"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); sortie = tx.outputs["Color"]
    D_ = P.get("developpe")                                         # la photo éclaircie ou ravivée avant d'être éclairée : [saturation, valeur, gamma]
    if D_:
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = D_[0]; hs.inputs["Value"].default_value = D_[1]
        F_ = P.get("flancs")                                        # les flancs raides (lisières, murs), où la photo est étirée : assombris, comme à l'ombre des feuillages
        if F_:                                                      # [pente où ça commence, où c'est complet (z de la normale), ce qu'il reste de lumière]
            ge = nt.nodes.new("ShaderNodeNewGeometry"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
            for nm, v in (("From Min", F_[0]), ("From Max", F_[1]), ("To Min", D_[1]), ("To Max", D_[1] * F_[2])): mr.inputs[nm].default_value = v
            nt.links.new(ge.outputs["Normal"], sx.inputs[0]); nt.links.new(sx.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], hs.inputs["Value"])
        ga = nt.nodes.new("ShaderNodeGamma"); ga.inputs["Gamma"].default_value = D_[2]
        nt.links.new(sortie, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], ga.inputs["Color"]); sortie = ga.outputs["Color"]
    nt.links.new(sortie, bs.inputs["Base Color"]); return mat
def habille(ob, me, centres, G):
    """Une matière par dalle de photo. G : x0, y1 (coin nord-ouest de la grille), pas (côté d'une dalle, m), marge (ce que l'image
    couvre de plus que sa dalle, m), images {"i,j": fichier} (i vers le sud, j vers l'est). Une dalle sans image : une teinte unie."""
    j = np.floor((centres[:, 0] - G["x0"]) / G["pas"]).astype(np.int64); i = np.floor((G["y1"] - centres[:, 1]) / G["pas"]).astype(np.int64)
    code = i * 100000 + j; rang = np.zeros(len(code), np.int32); uni = None
    for n, c in enumerate(np.unique(code)):
        i_, j_ = divmod(int(c), 100000); f = G["images"].get(f"{i_},{j_}"); m_ = G.get("marge", 0.0)
        if f: mat = photo(f"{ob.name} {i_},{j_}", f, G["x0"] + j_ * G["pas"] - m_, G["y1"] - (i_ + 1) * G["pas"] - m_, G["pas"] + 2 * m_, G["pas"] + 2 * m_)
        else:
            if uni is None: uni, _, bs = matiere(f"{ob.name} sans photo"); bs.inputs["Base Color"].default_value = (*P.get("sans_photo", (0.16, 0.2, 0.12)), 1)
            mat = uni
        ob.data.materials.append(mat); rang[code == c] = n
    me.polygons.foreach_set("material_index", rang); me.update()
    print(f"  {ob.name} : {len(ob.data.materials)} dalles de photo", flush=True)
def jupe(nom, zz, x0, y0, R, fond, mat):                            # une jupe sous le bord d'un maillage : pas de jour entre lui et celui d'en dessous
    ny, nx = zz.shape; bord = np.r_[np.arange(nx), (np.arange(1, ny) * nx + nx - 1), (ny - 1) * nx + np.arange(nx - 2, -1, -1), np.arange(ny - 2, 0, -1) * nx]
    bx, by = x0 + (bord % nx + 0.5) * R, y0 - (bord // nx + 0.5) * R; bz = zz.ravel()[bord]; n = len(bord); k = np.arange(n); k1 = (k + 1) % n
    ob, _ = maille(nom, np.r_[np.c_[bx, by, bz], np.c_[bx, by, bz - fond]], np.stack([k, k + n, k1 + n, k1], 1)); ob.data.materials.append(mat)

if P.get("couches"):                                                # un village : des maillages emboîtés, du plus grossier au plus fin
    for L in P["couches"]:
        zc = np.load(L["mnt"]).astype(np.float32); ob = terrain(L["nom"], zc, L["x0"], L["y1"], L["pas"], trou=L.get("trou"), dalles=L["photos"])
        if L.get("jupe") and len(ob.data.materials): jupe(L["nom"] + ", jupe", zc, L["x0"], L["y1"], L["pas"], L["jupe"], ob.data.materials[0])   # un niveau hors du champ n'a ni sommet ni matière
        del zc
else:                                                               # le parc entier : le cadre à 20 m, le lointain à 100 m
    F, PAS, EXAG, Z0 = P["facteur"], P["pas"], P["exag"], P["z0"]
    m = np.load(P["mnt"], mmap_mode="r"); H0, W0 = (m.shape[0] // F) * F, (m.shape[1] // F) * F; z = np.empty((H0 // F, W0 // F), np.float32)
    for i in range(0, H0, 400 * F): z[i // F:(i + 400 * F) // F] = np.asarray(m[i:i + 400 * F, :W0]).reshape(-1, F, W0 // F, F).mean((1, 3))
    R = PAS * F; W, H = z.shape[1] * R, z.shape[0] * R; zz = (z - Z0) * EXAG; del z, m
    parc = terrain("parc", zz, 0.0, float(H), R); parc.data.materials.append(photo("photo", P["texture"], 0.0, 0.0, W, H))
    jupe("jupe", zz, 0.0, float(H), R, 150.0 * EXAG, parc.data.materials[0]); del zz
    if P.get("loin"):
        L = P["loin"]; zl = (np.load(L["mnt"]).astype(np.float32) - Z0) * EXAG; RL = L["pas"]; m_ = 1.5 * RL
        loin = terrain("lointain", zl, L["x0"], L["y1"], RL, trou=(m_, m_, W - m_, H - m_))
        loin.data.materials.append(photo("photo du lointain", L["texture"], L["x0"], L["y0"], L["x1"] - L["x0"], L["y1"] - L["y0"])); del zl

cd = bpy.data.cameras.new("vue"); cd.type = "PERSP"; cd.lens = P["focale"]; cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = P["capteur"]
cd.shift_x, cd.shift_y = P["shift"]; cd.clip_start = P.get("pres", 100.0); cd.clip_end = P["dmax"] * 1.2
cam = bpy.data.objects.new("vue", cd); sc.collection.objects.link(cam); cam.matrix_world = Matrix(P["camera"]); sc.camera = cam
ld = bpy.data.lights.new("soleil", "SUN"); ld.energy = P["soleil"][2]; ld.angle = math.radians(P.get("soleil_flou", 2.0)); ld.color = P.get("couleur_soleil", (1, 1, 1))
sun = bpy.data.objects.new("soleil", ld); sc.collection.objects.link(sun)
az, el = map(math.radians, P["soleil"][:2])                         # d'où vient la lumière : azimut depuis le nord, hauteur au-dessus de l'horizon
d = (-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), -math.sin(el))    # le sens de la lumière
sun.rotation_euler = Vector((0, 0, -1)).rotation_difference(Vector(d)).to_euler()
wo = bpy.data.worlds.new("ciel"); wo.use_nodes = True; sc.world = wo
bg = next(n for n in wo.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*P["ciel"][:3], 1); bg.inputs[1].default_value = P["ciel"][3]

try: sc.render.engine = "CYCLES"
except TypeError as e: sys.exit(f"pas de Cycles : {e}")
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
    try: pr.compute_device_type = t
    except TypeError: continue
    pr.get_devices()
    if any(dv.type != "CPU" for dv in pr.devices): break
for dv in pr.devices: dv.use = True
sc.cycles.device = "GPU" if any(dv.type != "CPU" for dv in pr.devices) else "CPU"
sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.resolution_percentage = 100
sc.render.film_transparent = True; sc.cycles.max_bounces = 4
for nom, v in (("view_transform", P.get("rendu", "Standard")), ("look", P.get("allure", "None"))):   # le développement de l'image, s'il existe dans ce Blender
    try: setattr(sc.view_settings, nom, v)
    except TypeError as e: print(f"{nom} : {v} inconnu ({str(e)[:200]})", flush=True)
sc.view_settings.exposure = P.get("exposition", 0.0)
sc.cycles.samples = P["passes"]; sc.cycles.use_denoising = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = P["sortie_vue"]; print(f"vue {RX}×{RY} sur {sc.cycles.device} · {time.time() - t0:.0f} s", flush=True)
bpy.ops.render.render(write_still=True); print(f"VUE3D_OK · {time.time() - t0:.0f} s", flush=True)
