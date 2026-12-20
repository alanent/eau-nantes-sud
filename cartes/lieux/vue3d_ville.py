"""Un quartier en 3D : le relief LiDAR, la carte façon Sèvre ou Erdre posée dessus, les bâtiments de la BD TOPO montés à leur
hauteur et les arbres tirés du LiDAR (une boule par houppier), un peu grossis pour la lisibilité.

En deux temps :
  1. la texture, puis les données (relief à 4 m, bâtiments, arbres) dans data/nm/vue3d/<zone>.npz :
       ZONE=vertou FOND=data/nm/vue3d/vertou_fond.png FOND_BATI="#e7e2d9" .venv/bin/python -I cartes/lieux/zone.py
       ZONE=vertou .venv/bin/python -I cartes/lieux/vue3d_ville.py
  2. la scène, dans Blender (onglet Scripting, ou par le serveur MCP) ; elle se construit dans sa propre scène « vertou 3D » :
       VILLE = dict(zone="vertou", sol=3.0, haut=2.0, racine="<dépôt>"); exec(open("<dépôt>/cartes/lieux/vue3d_ville.py").read())
     sol : l'exagération du relief ; haut : celle des bâtiments et des arbres, en plus de celle du relief sous eux.
"""
import json, os, re, time, unicodedata
import numpy as np

ZONES = {"vertou": dict(bbox=(359600, 6680800, 363800, 6683768)),      # la Sèvre à Vertou, 4,2 × 3 km (les cadres de zone.py, du même nom)
         "erdre_nantes": dict(bbox=(355000, 6690400, 357968, 6694600)),   # l'Erdre dans Nantes, des Facultés à la Jonelière, 3 × 4,2 km
         "erdre_chapelle": dict(bbox=(356300, 6697200, 359268, 6701400),  # l'Erdre large, entre La Chapelle et Carquefou, 3 × 4,2 km :
                                mns=[("data/mns/erdre_chapelle.npy", 356300, 6701400)]),   # son LiDAR de surface : python telechargement/download_mns.py erdre_chapelle
         # les cadres entiers des cartes de zone.py, vus de biais sans perspective ; le LiDAR de surface de la grande vue, complété (download_mns.py)
         "sevre": dict(bbox=(352000, 6677000, 371200, 6690400), maillage=8, ortho=True,
                       mns=[("data/mns/grand.npy", 341000, 6694600), ("data/mns/sevre_est.npy", 367000, 6690400)]),
         "erdre": dict(bbox=(351200, 6686000, 364800, 6705000), maillage=8, ortho=True,
                       mns=[("data/mns/grand.npy", 341000, 6694600), ("data/mns/erdre_nord.npy", 351200, 6705000)]),
         # Quimper et ses collines, 7,4 × 5,2 km (ZONE=quimper_ville python telechargement/donnees_lf.py lidar batiments) ; ses données à elle :
         # relief et surface LiDAR à 2 m, CoSIA en 17 classes à 5 m (5 : l'eau, 7 : les conifères, en cônes), bâtiments et cours d'eau de la BD TOPO
         "quimper": dict(bbox=(167100, 6787900, 174500, 6793130), maillage=4, ortho=True, vd="data/quimper/vue3d",
                         mnt=("data/quimper_ville/mnt_2m.npy", 167100, 6793130), mns=[("data/quimper_ville/mns_2m.npy", 167100, 6793130)],
                         sol=("data/quimper/cosia_5m.npy", 153500, 6810400, 5.0), eau=5, resineux=7, bati="data/quimper_ville/batiments.geojson",
                         hydro="data/quimper", communes="data/quimper/communes.json", contours=None, toits="#5d6470", murs="#efe9df",   # ardoise et murs blancs
                       lieux_dits="data/quimper_ville/lieux_dits.geojson", hameaux_max=5)}
ZONES["vernet"] = dict(bbox=(733200, 6481000, 743800, 6488500), maillage=4, ortho=True, vd="data/vernet_ville/vue3d",    # le cadre de la carte A3 du Vernet-la-Varenne
                       mnt=("data/vernet_ville/mnt_2m.npy", 733200, 6488500), mns=[("data/vernet_ville/mns_2m.npy", 733200, 6488500)],
                       sol=("data/lf/cosia_5m.npy", 709800, 6549900, 5.0), eau=5, resineux=7, bati="data/vernet_ville/batiments.geojson",
                       hydro="data/lf", communes="data/lf/communes.json", contours=None, toits="#9a5444", murs="#ece4d6",
                       lieux_dits="data/vernet_ville/lieux_dits.geojson", hameaux_max=6)   # tuiles et crépi : les maisons ressortent
# la carte A2 de Quimper entière (zone.py, ZONE=quimper), 54 × 37,6 km : relief à 5 m, maillé à 20 m ; pas de LiDAR de surface sur un tel cadre, les arbres
# sont posés d'après CoSIA (arbres="sol", un pour arbres_pas m de bois, comme le semis de la carte à plat) ; les bâtiments élargis de bati_marge m, sinon
# invisibles au 1 : 94 000 (ZONE=quimper python telechargement/donnees_lf.py batiments) ; la mer de zone.py, à plat
ZONES["odet"] = dict(bbox=(153500, 6772800, 207500, 6810400), pas=5.0, maillage=20, ortho=True, vd="data/quimper/vue3d",
                     mnt=("data/quimper/mnt_5m.npy", 153500, 6810400), mer="data/quimper/mer_5m.npy", arbres="sol", arbres_pas=42.0,
                     sol=("data/quimper/cosia_5m.npy", 153500, 6810400, 5.0), eau=5, resineux=7, feuillus=8, bati="data/quimper/batiments.geojson",
                     bati_marge=3.0, simplifie=1.5, hydro="data/quimper", communes="data/quimper/communes.json", contours=None,
                     toits="#5d6470", murs="#efe9df")
# le Parc naturel régional Livradois-Forez entier, 74 × 104,3 km (le cadre de zone.py, ZONE=lf), en A1 à l'italienne, vu de l'ouest : la plaine de
# l'Allier devant, le Livradois, la vallée de la Dore, les monts du Forez au fond. Le relief LiDAR à 5 m, maillé à 20 m ; les arbres et les bâtiments
# tirés du LiDAR de surface à 5 m (python telechargement/donnees_lf.py mns : data/lf/sursol_5m.npy, ce qui dépasse du sol) : un arbre par carré de
# arbres_pas m où les houppiers couvrent assez de terrain, posé sur le plus haut d'entre eux, à sa hauteur ; un bloc par carré de 10 m que CoSIA voit
# bâti, à la hauteur du LiDAR. Les cours d'eau et la limite du parc sont peints dans la texture (cours="texture") : ils épousent le relief, se
# cachent derrière les crêtes, et les arbres s'écartent de leur lit.
ZONES["parc"] = dict(bbox=(709800, 6445600, 783800, 6549900), pas=5.0, maillage=20, ortho=True, vd="data/lf/vue3d", lidar5=True, vue="ouest",
                     mnt=("data/lf/mnt_5m.npy", 709800, 6549900), sursol="data/lf/sursol_5m.npy", sol=("data/lf/cosia_5m.npy", 709800, 6549900, 5.0),
                     eau=5, resineux=7, bati_cosia=0, arbres_pas=30.0, echelle=128000, cours="texture", cours_min=1.0, parc="data/lf/parc.geojson",
                     pale_dehors=0.0, cours_calque="cours_calque", cours_bleus=("#4a8fe0", "#0c43a8"), cours_gros=1.25, cours_lw_min=1.15, cours_lw_max=3.4,
                     hydro="data/lf", communes="data/lf/communes.json", contours=None, toits="#9a5444", murs="#ece4d6",
                     texture="_eau", coin="haut_gauche", arbres_points=True, communes_min=(0, 5000))   # toutes les communes du parc
# Sauxillanges, Usson, le Vernet-la-Varenne et Saint-Germain-l'Herm, 23 × 20 km (le cadre de zone.py, ZONE=sauxillanges), en A1 au 1 : 30 000 environ,
# vu du sud : les mêmes données que le parc, de plus près ; un arbre par carré de 10 m, le relief maillé à 10 m
ZONES["sauxillanges"] = dict(ZONES["parc"], bbox=(724000, 6479000, 747000, 6499000), maillage=10, arbres_pas=10.0, echelle=30000, vue="sud", lit_marge=25.0,
                             cours_min=0.3, cours_gros=1.2, cours_lw_min=1.3, cours_lw_max=4.4, communes_min=(0, 0))
# le Vernet-la-Varenne et ses hameaux, 7,4 × 6,8 km autour du bourg, en A1 au 1 : 9 000 environ, vu du sud : le LiDAR à 5 m comme le parc, mais les
# contours des bâtiments de la BD TOPO (bati) et les noms des hameaux (ZONE=vernet_zoom python telechargement/donnees_lf.py batiments lieux)
ZONES["vernet_zoom"] = dict(ZONES["parc"], bbox=(731600, 6482600, 739000, 6489400), maillage=5, arbres_pas=10.0, echelle=9000, vue="sud", lit_marge=20.0,
                            cours_min=0.1, cours_gros=1.0, cours_lw_min=1.6, cours_lw_max=5.0, communes_min=(0, 0),
                            bati="data/vernet_zoom/batiments.geojson", lieux_dits="data/vernet_zoom/lieux_dits.geojson", hameaux_max=5)
# Lozemond, du Moulinet à Farges, avec la Borie, 2,2 × 2 km, en A1 au 1 : 2 700 environ, vu du sud : relief, surface LiDAR et CoSIA à 1 m
# (ZONE=lozemond python telechargement/donnees_lf.py fin) ; un arbre par houppier, les résineux en cônes, avec leur tronc ; les maisons de la BD TOPO
ZONES["lozemond"] = dict(ZONES["parc"], bbox=(735700, 6484100, 737900, 6486100), pas=1.0, maillage=1, echelle=2700, vue="sud", houppiers=True, arbres_pas=1.0,
                         mnt=("data/lozemond/mnt_1m.npy", 735700, 6486100), sursol="data/lozemond/sursol_1m.npy", sol=("data/lozemond/cosia_1m.npy", 735700, 6486100, 1.0),
                         lit_pas=1.0, lit_marge=3.0, nuage="data/lozemond/laz/*.copc.laz", nuage_voxel=0.6, grain_sol=0.0, photo="data/lozemond/photo_0m30.png", nuage_rvb=True, toits="#8d4f40", toits_clair="#a96f5a", cours_min=0.01, cours_gros=1.0, cours_lw_min=2.0, cours_lw_max=6.0, cours_liseré=2.0, communes_min=(0, 0),
                         arbres_points=False, bati="data/vernet_zoom/batiments.geojson", lieux_dits="data/vernet_zoom/lieux_dits.geojson", hameaux_max=6)
# Lozemond en « dessin » (VARIANTE=dessin) : les mêmes données, mais le sol peint par occupation du sol au lieu de la photographie, des courbes de
# niveau tous les 5 m, les arbres et les toits en aplats ; le relief grossi 2 fois, son ombrage davantage, un soleil rasant de l'ouest-nord-ouest,
# et un socle : le bord sud coupé net, de la gorge du Cé au plateau, qui porte le titre et la légende
ZONES["lozemond"]["variantes"] = {"dessin": dict(
    photo=None, nuage_rvb=False, toits_photo=False, texture="_dessin", retouche=(40, 22, 45), toits="#b4533d", toits_clair="#d07a58", murs="#f1e9da", courbes=(5.0, 25.0),
    rendu=dict(sol=2.0, haut=1.0, plongee=40, ombrage=1.6, socle=30.0, cadre_juste=True, marge=1.02, moteur="CYCLES", azimut=250, hauteur_soleil=26,
               soleil=4.2, soleil_coul="#fff0d8", ciel=0.55, ciel_coul="#dfe8f5", pale=0, px=(4961, 3508)))}
# Lozemond « mixte » (VARIANTE=mixte), en A2 : le dessin, mais le sol peint posé en transparence sur la photographie aérienne (photo_mix : la part du
# sol peint, la saturation, l'éclaircie de la photo) ; les cours d'eau tracés par-dessus la vue (cours_style="trait") : continus, lissés, effilés
ZONES["lozemond"]["variantes"]["mixte"] = dict(ZONES["lozemond"]["variantes"]["dessin"], texture="_mixte", photo_mix=(0.3, 1.3, 0.85), cours_calque=None,
                                               cours_style="trait", cours_noms=("Cé",), cours_coul="etangs", cours_discrets=True, cours_3d=True, cours_cache=0.7, cours_discrets_alpha=(0.65, 0.35),
                                               rendu=dict(ZONES["lozemond"]["variantes"]["dessin"]["rendu"], px=(7016, 4961)))
# Lozemond « pâle » (VARIANTE=pale), en A1 : comme l'Erdre et la Sèvre en A2, le sol est la carte à plat, pâle (zone.py, FOND sans SOL3D ni ses cours
# d'eau : lozemond_fond_pale.png), les arbres en verts unis ; les ruisseaux ne sont ni peints ni tracés (traces=False) : le Cé garde seulement son nom
ZONES["lozemond"]["variantes"]["pale"] = dict(photo=None, nuage_rvb=False, toits_photo=False, texture="_pale", traces=False, cours_calque=None,
                                              rendu=dict(sol=1.2, haut=1.0, plongee=45, decale=0, px=(9933, 7016), moteur="CYCLES", azimut=135, hauteur_soleil=30,
                                                         soleil=3.8, ciel=0.5, pale=0, passes=32))
# Lozemond « maquette » (VARIANTE=maquette), en A1 : la variante pâle, mais les arbres comme à l'Erdre, une boule par houppier du LiDAR (au lieu du nuage),
# et les maisons grossies 1,5 fois (bati_grossi) pour qu'on les voie
ZONES["lozemond"]["variantes"]["maquette"] = dict(ZONES["lozemond"]["variantes"]["pale"], nuage=None, arbres_houppiers=True,
                                                  rendu=dict(ZONES["lozemond"]["variantes"]["pale"]["rendu"], bati_grossi=1.5))
# Lozemond en plus grand, 3,55 × 3,5 km, en A1 au 1 : 4 500 environ (ZONE=lozemond_grand python telechargement/donnees_lf.py fin ; le nuage : 16 dalles, data/lozemond_grand/laz) :
# du plan d'eau des Sagnes à Torsiac, de Pierre Grosse au bas de la vallée du Cé. Le sol peint d'après l'occupation du sol (SOL3D) ; le nuage ne sert qu'aux toits.
ZONES["lozemond_grand"] = dict({k: v for k, v in ZONES["lozemond"].items() if k != "variantes"}, bbox=(734450, 6483500, 738000, 6487000), echelle=6500,
                               mnt=("data/lozemond_grand/mnt_1m.npy", 734450, 6487000), sursol="data/lozemond_grand/sursol_1m.npy",
                               sol=("data/lozemond_grand/cosia_1m.npy", 734450, 6487000, 1.0), nuage="data/lozemond_grand/laz/*.copc.laz",
                               photo=None, nuage_rvb=False, toits_photo=False)
# sa « maquette » (VARIANTE=maquette) : les arbres comme à l'Erdre, une boule ou un cône par houppier du LiDAR ; les maisons grossies 1,5 fois ; le Cé et les
# ruisseaux peints au fond de leur vallon (dessine, avec les courbes de niveau, tous les 5 et 25 m), d'un bleu franc (cours_3d_coul), les étangs aussi, et devinés sous les arbres ;
# la vue de la variante « mixte » : le relief grossi 2 fois, une lumière rasante, le cadre coupé net en socle, qui porte l'encart sous la 3D
ZONES["lozemond_grand"]["variantes"] = {"maquette": dict(
    texture="_maquette", nuage=None, arbres_houppiers=True, cours_calque=None, courbes=(5.0, 25.0), cours_3d_coul="#80b3df",
    cours_style="trait", cours_noms=("Cé",), cours_coul="etangs", cours_discrets=True, cours_3d=True, cours_cache=0.7, cours_discrets_alpha=(0.65, 0.35),
    rendu=dict(ZONES["lozemond"]["variantes"]["mixte"]["rendu"], px=(9933, 7016), passes=32, bati_grossi=1.5))}   # en A1
# la même maquette, plus large, 5,55 × 3,7 km, en A2 au 1 : 9 500 environ (ZONE=lozemond_large python telechargement/donnees_lf.py fin batiments lieux ; le nuage : 24 dalles,
# data/lozemond_large/laz) : du plan d'eau des Sagnes à Bellevue au-dessus du Sapt, de Pierre Grosse à Sainte-Catherine ; les données débordent d'1 km
# au nord et au sud (36 dalles) : la vue montre la fenêtre (vue_cadre) et l'image coupe le relief droit, sans tranche ni ligne de crête
ZONES["lozemond_large"] = dict({k: v for k, v in ZONES["lozemond_grand"].items() if k != "variantes"}, bbox=(734450, 6482300, 740000, 6488000), echelle=6500,
                               mnt=("data/lozemond_large/mnt_1m.npy", 734450, 6488000), sursol="data/lozemond_large/sursol_1m.npy",
                               sol=("data/lozemond_large/cosia_1m.npy", 734450, 6488000, 1.0), nuage="data/lozemond_large/laz/*.copc.laz",
                               bati="data/lozemond_large/batiments.geojson", lieux_dits="data/lozemond_large/lieux_dits.geojson",
                               photo_toits="data/lozemond_large/photo_0m50.png", toits_photo=True,   # PHOTO_PAS=0.5 ZONE=lozemond_large python telechargement/donnees_lf.py photo   # ZONE=lozemond_large python telechargement/donnees_lf.py batiments lieux
                               variantes={"maquette": dict(ZONES["lozemond_grand"]["variantes"]["maquette"], rendu=dict(ZONES["lozemond_grand"]["variantes"]["maquette"]["rendu"], plongee=48, socle=0, vue_cadre=(6483300, 6487000), bas_libre=0.17, haut_libre=0.03, marge=1.03, px=(7016, 4961), passes=40,
                                   arbres_style="maquette", murs_varies=True, toits_varies=True, toits_gris=0.12, debord=0.08, toits_photo_classe=True))})   # des arbres et des maisons de maquette   # en A2 : la 3D calée en haut, l'encart en bandeau dessous
VD = lambda zone: ZONES.get(zone, {}).get("vd", "data/nm/vue3d")   # où vivent la texture, les données et la caméra d'un cadre


def donnees(vd, zone):                                             # le fichier du cadre ; arbres_houppiers : ses arbres d'un par houppier (prepare_parc, avec un nuage)
    d = np.load(f"{vd}/{zone}.npz")
    if not ZONES.get(zone, {}).get("arbres_houppiers"): return d
    d = {k: d[k] for k in d.files}; d.update({k: v for k, v in np.load(f"{vd}/{zone}_houppiers.npz").items()}); return d


def variante(zone, nom):                                           # une variante d'un cadre : ses données, mais d'autres réglages, sa texture, sa caméra
    if nom:                                                        # et ses fichiers à elle (<zone>_<variante>_…)
        ZONES[zone].update(ZONES[zone]["variantes"][nom]); TEXTES[zone] = dict(TEXTES[zone], **TEXTES[zone].get("variantes", {}).get(nom, {}))
    return f"_{nom}" if nom else ""
P = 2.0                                                            # le pas du relief et du LiDAR, en mètres
try:
    import bpy
except ImportError:
    bpy = None


def prepare_parc(zone):
    """Un grand cadre et son LiDAR à 5 m (ZONES["parc"]) : la texture avec ses cours d'eau, les arbres, les bâtiments, par bandes (la mémoire)."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from PIL import Image, ImageDraw
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import distance_transform_edt, map_coordinates
    import shapely
    from shapely.geometry import shape
    Image.MAX_IMAGE_PIXELS = None; t0 = time.time(); Zz = ZONES[zone]; vd = VD(zone); x0, y0, x1, y1 = Zz["bbox"]; L, Hh = x1 - x0, y1 - y0
    P = float(Zz["pas"]); H, W = int(round(Hh / P)), int(round(L / P)); E = float(Zz["echelle"]); MPT = 0.3528e-3 * E   # mètres de terrain par point de la feuille
    mnt, sur, sol = (np.load(f, mmap_mode="r") for f in (Zz["mnt"][0], Zz["sursol"], Zz["sol"][0]))
    i0, j0 = int(round((Zz["mnt"][2] - y1) / P)), int(round((x0 - Zz["mnt"][1]) / P))   # un cadre plus petit que les grilles du parc : sa fenêtre
    mnt, sur, sol = (a_[i0:i0 + H, j0:j0 + W] for a_ in (mnt, sur, sol))
    assert mnt.shape == sur.shape == sol.shape == (H, W), (mnt.shape, sur.shape, sol.shape)
    pm = float(Zz["maillage"]); f_ = int(pm / P); m4 = np.empty((H // f_, W // f_), "f4")   # le relief du maillage (la moyenne des cases de 5 m)
    for i in range(0, m4.shape[0], 400): m4[i:i + 400] = np.asarray(mnt[i * f_:(i + 400) * f_, :m4.shape[1] * f_], "f4").reshape(-1, f_, m4.shape[1], f_).mean((1, 3))
    def z_maille(x, y):                                            # la hauteur du maillage rendu (sommets au centre des cases), x et y depuis le coin sud-ouest
        return map_coordinates(m4, [np.clip((Hh - y) / pm - 0.5, 0, m4.shape[0] - 1), np.clip(x / pm - 0.5, 0, m4.shape[1] - 1)], order=1)
    PARC = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(Zz["parc"]))["features"]])

    # 1. la texture : le sol de zone.py (FOND), pâli hors du parc ; les cours d'eau de la carte à plat et la limite du parc peints dessus
    tex = np.asarray(Image.open(f"{vd}/{zone}_fond.png").convert("RGB")).copy(); th, tw = tex.shape[:2]; sx, sy = L / tw, Hh / th
    dans_t = rasterize([(PARC, 1)], out_shape=(th, tw), transform=from_origin(x0, y1, sx, sy), dtype="uint8")
    pap = np.array([246, 243, 236], "f4"); k_ = float(Zz.get("pale_dehors", 0.0))
    for b in range(0, th, 1024):
        q = (1 - dans_t[b:b + 1024, :, None].astype("f4")) * k_; tex[b:b + 1024] = np.round(tex[b:b + 1024] * (1 - q) + pap * q).astype("u1")
    del dans_t
    cc = np.load(f"{vd}/{zone}_fond_cours.npz"); A_, B_ = cc["a"].astype("f8"), cc["b"].astype("f8"); km2 = cc["km2"]
    ech_carte = L / (float(cc["carte_mm"]) / 1000); k_l = ech_carte / E                  # un point de la carte à plat -> un point de la feuille
    ok = km2 >= float(Zz.get("cours_min", 1.0)); A_, B_, km2 = A_[ok], B_[ok], km2[ok]; coul = cc["coul"][ok]
    lw = np.clip(cc["lw"][ok] * k_l * float(Zz.get("cours_gros", 1.0)), float(Zz.get("cours_lw_min", 0.9)), float(Zz.get("cours_lw_max", 2.6))); lm = lw * MPT
    if Zz.get("cours_bleus"):                                       # des bleus francs, du ruisseau (clair) à la rivière (profond), comme « 1001 cours d'eau »
        u_ = np.clip(np.log10(km2 / float(Zz.get("cours_min", 1.0))) / np.log10(500), 0, 1)[:, None]; c0_, c1_ = (np.array([int(h_[k:k + 2], 16) / 255 for k in (1, 3, 5)]) for h_ in Zz["cours_bleus"])
        coul = c0_ * (1 - u_) + c1_ * u_
    hors = ~shapely.contains_xy(PARC, (A_[:, 0] + B_[:, 0]) / 2 + x0, (A_[:, 1] + B_[:, 1]) / 2 + y0)   # hors du parc, les cours d'eau pâlissent comme le sol
    coul = np.where(hors[:, None], coul * (1 - k_) + pap / 255 * k_, coul)                            # épaisseur sur la feuille (pt), puis sur le terrain (m)
    fig = plt.figure(figsize=(tw / 72, th / 72), dpi=72); fig.figimage(tex, 0, 0, origin="upper", zorder=-10); del tex   # 1 point = 1 pixel de la texture
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, tw); ax.set_ylim(th, 0); ax.axis("off"); ax.patch.set_alpha(0)
    pg = lambda p: np.c_[p[:, 0] / sx, th - p[:, 1] / sy]
    for p in getattr(PARC, "geoms", [PARC]):                       # la limite du parc : une bande verte transparente, un trait fin
        c_ = pg(np.asarray(shapely.segmentize(p.exterior, 40.0).coords) - [x0, y0])
        ax.plot(c_[:, 0], c_[:, 1], color="#5d7d52", alpha=0.35, lw=3.6 * MPT / sx, solid_capstyle="round", zorder=1)
        ax.plot(c_[:, 0], c_[:, 1], color="#3d5636", lw=0.8 * MPT / sx, solid_capstyle="round", zorder=2)
    CAL = Zz.get("cours_calque")                                    # les cours d'eau sur un calque à part (RGBA) : Blender les montre sans ombre, d'une couleur franche
    if CAL:
        fig.canvas.draw(); Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).save(f"{vd}/{zone}_fond{Zz.get('texture', '')}.png"); plt.close(fig)
        fig = plt.figure(figsize=(tw / 72, th / 72), dpi=72); fig.patch.set_alpha(0)
        ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, tw); ax.set_ylim(th, 0); ax.axis("off"); ax.patch.set_alpha(0)
    o_ = np.argsort(lw); sg = np.stack([pg(A_), pg(B_)], 1)[o_]
    if CAL:                                                         # un liseré clair, le lit bleu, et sur les rivières un reflet au milieu : un ruban d'eau
        ax.add_collection(LineCollection(sg, colors="#fbfaf5", linewidths=(lm[o_] + float(Zz.get("cours_liseré", 1.5)) * MPT) / sx, capstyle="round", joinstyle="round", zorder=3))
        ax.add_collection(LineCollection(sg, colors=coul[o_], linewidths=lm[o_] / sx, capstyle="round", joinstyle="round", zorder=4))
        r_ = lw[o_] >= 1.9
        ax.add_collection(LineCollection(sg[r_], colors="#9cc3f2", alpha=0.85, linewidths=0.28 * lm[o_][r_] / sx, capstyle="round", joinstyle="round", zorder=5))
        fig.canvas.draw(); Image.fromarray(np.asarray(fig.canvas.buffer_rgba()).copy()).save(f"{vd}/{zone}_{CAL}.png"); plt.close(fig); del sg
    else:
      ax.add_collection(LineCollection(sg, colors="#f6f3ec", alpha=0.8, linewidths=(lm[o_] + 1.3 * MPT) / sx, capstyle="round", joinstyle="round", zorder=3))
      ax.add_collection(LineCollection(sg, colors=coul[o_], linewidths=lm[o_] / sx, capstyle="round", joinstyle="round", zorder=4))
      fig.canvas.draw(); Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).save(f"{vd}/{zone}_fond{Zz.get('texture', '')}.png"); plt.close(fig); del sg
    print(f"texture {tw}×{th} px ({sx:.1f} m), {ok.sum():_} segments de cours d'eau (dès {Zz.get('cours_min', 1.0):g} km², {lw.min():.2f} à {lw.max():.2f} pt), {time.time() - t0:.0f} s".replace("_", " "), flush=True)

    # 2. le lit des cours d'eau, élargi : les arbres s'en écartent (grille de 10 m)
    R = float(Zz.get("lit_pas", 10.0)); lit = Image.new("L", (int(L / R), int(Hh / R)), 0); dr = ImageDraw.Draw(lit)
    for a, b, w in zip(A_, B_, lm):
        dr.line([(a[0] / R, (Hh - a[1]) / R), (b[0] / R, (Hh - b[1]) / R)], fill=255, width=max(1, int(round((w + 2 * float(Zz.get("lit_marge", 25.0))) / R))))   # le lit dégagé : la largeur peinte, et de chaque côté
    lit = np.asarray(lit) > 0; print(f"lit des cours d'eau : {100 * lit.mean():.1f} % du cadre", flush=True)

    # 3. par bandes : un arbre par carré de arbres_pas m, un bloc par carré de 10 m bâti
    k = int(round(Zz["arbres_pas"] / P)); nci, ncj = H // k, W // k; rng = np.random.default_rng(1); AR, BA = [], []
    BATI, EAU, RES = Zz["bati_cosia"], Zz["eau"], Zz["resineux"]; dist_eau = []
    if Zz.get("houppiers"):                                         # au plus fin (1 m) : un arbre par houppier, le sommet du LiDAR lissé ; plus l'arbre est haut,
        from scipy.ndimage import gaussian_filter, maximum_filter   # plus on cherche loin un sommet plus haut (un grand chêne n'a qu'une cime)
        s = np.asarray(sur).astype("f4") / 5; c = np.asarray(sol)
        li = lit[np.clip((np.arange(H) * P / R).astype(int), 0, lit.shape[0] - 1)][:, np.clip((np.arange(W) * P / R).astype(int), 0, lit.shape[1] - 1)]
        can = (s >= 2.5) & (c != BATI) & (c != EAU) & ~li; g = gaussian_filter(np.where(can, s, 0.0), 1.0 / P)
        pic = can & (g >= 3.0) & (g == maximum_filter(g, 3))
        for h0, w0 in ((8, 3), (15, 5), (22, 7)): pic &= (g < h0) | (g == maximum_filter(g, int(round(w0 / P)) | 1))
        i, j = np.nonzero(pic); hh = np.clip(s[i, j], 3.0, 40.0); con = maximum_filter((c == RES).astype("u1"), 3)[i, j] > 0
        AR = [np.c_[(j + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P, Hh - (i + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P, hh,
                    np.clip(0.9 + 0.2 * hh, 1.4, 6.5) * rng.uniform(0.9, 1.1, i.size), con].astype("f4")]
        BA = [np.zeros((0, 3), "f4")]; nci = 0; print(f"{i.size:_} houppiers (hauteur médiane {np.median(hh):.1f} m)".replace("_", " "), flush=True); del g, pic, li
    for c0 in range(0, nci, 60):
        r0, r1 = c0 * k, min(nci, c0 + 60) * k; nr = r1 // k - c0
        s = np.asarray(sur[r0:r1, :ncj * k]).astype("f4") / 5; c = np.asarray(sol[r0:r1, :ncj * k])
        li = lit[np.clip((np.arange(r0, r1) * P / R).astype(int), 0, lit.shape[0] - 1)][:, np.clip((np.arange(ncj * k) * P / R).astype(int), 0, lit.shape[1] - 1)]
        can = (s >= 2.5) & (c != BATI) & (c != EAU) & ~li; h = np.where(can, s, 0.0)
        blo = lambda a: a.reshape(nr, k, ncj, k).transpose(0, 2, 1, 3).reshape(nr, ncj, k * k)
        hb = blo(h); n_ = (hb > 0).sum(-1); fr = n_ / (k * k); am = hb.argmax(-1); hm = hb.max(-1); nres = blo(can & (c == RES)).sum(-1)
        ci, cj = np.nonzero(fr >= 0.12)
        if ci.size:
            a_ = am[ci, cj]; i = r0 + ci * k + a_ // k; j = cj * k + a_ % k
            AR.append(np.c_[(j + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P, Hh - (i + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P, np.clip(hm[ci, cj], 3.0, 40.0),
                            0.5 * Zz["arbres_pas"] * np.clip(0.4 + 0.8 * np.sqrt(fr[ci, cj]), 0.45, 1.1), nres[ci, cj] > 0.5 * n_[ci, cj]].astype("f4"))
        bt = (c == BATI).reshape(nr * k // 2, 2, ncj * k // 2, 2); hbt = np.where(bt, s.reshape(bt.shape), 0).max((1, 3)); bi, bj = np.nonzero(bt.sum((1, 3)) >= 2)
        if bi.size:
            hh = hbt[bi, bj]; BA.append(np.c_[(bj + 0.5) * 2 * P, Hh - (r0 / 2 + bi + 0.5) * 2 * P, np.where(hh >= 2.5, np.clip(hh, 3.0, 30.0), 6.0)].astype("f4"))
        print(f"  bande {c0 // 60 + 1}/{-(-nci // 60)} · {sum(map(len, AR)):_} arbres, {sum(map(len, BA)):_} blocs bâtis · {time.time() - t0:.0f} s".replace("_", " "), flush=True)
    AR, BA = np.concatenate(AR), np.concatenate(BA)
    dans = lambda x, y: shapely.contains_xy(PARC, x + x0, y + y0).astype("f4")
    BX = dict(bat_xy=np.zeros((0, 2), "f4"), bat_off=np.zeros(1, "i4"), bat_h=np.zeros(0, "f4"), bat_base=np.zeros(0, "f4"))
    if Zz.get("bati"):                                              # de près : les contours des bâtiments de la BD TOPO, montés à leur hauteur, au lieu des blocs de 10 m
        from shapely.geometry import box
        from shapely.geometry.polygon import orient
        cadre = box(x0, y0, x1, y1); xy, off, hh, base, mat_ = [], [0], [], [], []
        prin = lambda c_: int(next((ch for ch in str(c_ or "") if ch.isdigit() and ch != "0"), "0"))   # le matériau principal : le premier chiffre non nul du code
        for f in json.load(open(Zz["bati"]))["features"]:
            g = shapely.force_2d(shape(f["geometry"])).buffer(0); p_ = f["properties"]
            if not g.intersects(cadre): continue
            h = p_.get("hauteur") or ((p_.get("altitude_maximale_toit") or 0) - (p_.get("altitude_minimale_sol") or 0)) or 3.0 * (p_.get("nombre_d_etages") or 1)
            for q in getattr(g.intersection(cadre), "geoms", [g.intersection(cadre)]):
                if q.geom_type == "Polygon" and q.area > 4:
                    c_ = np.asarray(orient(q.simplify(0.3), 1.0).exterior.coords)[:-1] - [x0, y0]
                    xy.append(c_); off.append(off[-1] + len(c_)); hh.append(float(np.clip(h, 2.5, 40))); base.append(float(z_maille(c_[:, 0], c_[:, 1]).min()))
                    mat_.append((prin(p_.get("materiaux_des_murs")), prin(p_.get("materiaux_de_la_toiture")), p_.get("usage_1") == "Agricole" or p_.get("nature") == "Industriel, agricole ou commercial",
                                 p_.get("nature") in ("Eglise", "Chapelle", "Château", "Tour, donjon")))
        BX = dict(bat_xy=np.concatenate(xy).astype("f4"), bat_off=np.array(off, "i4"), bat_h=np.array(hh, "f4"), bat_base=np.array(base, "f4"),
                  bat_dans=dans(*np.array([c_.mean(0) for c_ in np.split(np.concatenate(xy), off[1:-1])]).T),
                  bat_mur=np.array([m_[0] for m_ in mat_], "u1"), bat_toit=np.array([m_[1] for m_ in mat_], "u1"),   # 1 pierre, 3 béton, 4 briques, 5 aggloméré, 6 bois ;
                  bat_agri=np.array([m_[2] for m_ in mat_], bool), bat_pierre=np.array([m_[3] for m_ in mat_], bool))   # 1 tuiles, 2 ardoises, 3 zinc ou tôle, 4 béton
        BA = BA[:0]; print(f"{len(hh):_} bâtiments de la BD TOPO".replace("_", " "), flush=True)

    # 4. les chiffres du chapeau : le couvert des arbres à moins de 100 m des cours d'eau tracés, et plus loin, dans le parc (grille de 20 m)
    g20 = rasterize([(PARC, 1)], out_shape=m4.shape, transform=from_origin(x0, y1, pm, pm), dtype="uint8") > 0
    fl = max(1, int(round(pm / R)))                                 # le lit sur la grille du maillage : par blocs s'il est plus fin, au plus proche sinon
    li20 = (lit[:m4.shape[0] * fl, :m4.shape[1] * fl].reshape(m4.shape[0], fl, m4.shape[1], fl).any((1, 3)) if pm >= R else
            lit[np.ix_(np.minimum(((np.arange(m4.shape[0]) + 0.5) * pm / R).astype(int), lit.shape[0] - 1), np.minimum(((np.arange(m4.shape[1]) + 0.5) * pm / R).astype(int), lit.shape[1] - 1))]); pres = distance_transform_edt(~li20) * pm <= 100
    cv = np.zeros(m4.shape, "f4")
    for i in range(0, H // f_ * f_, 400 * f_): cv[i // f_:i // f_ + 400] = (np.asarray(sur[i:i + 400 * f_, :m4.shape[1] * f_]) >= 13).reshape(-1, f_, m4.shape[1], f_).mean((1, 3))
    stats = dict(couvert_pres=float(cv[pres & g20].mean()), couvert_loin=float(cv[~pres & g20].mean()), z_bas=float(np.percentile(m4[g20], 1)), z_haut=float(m4[g20].max()),
                 km_cours=float(np.hypot(*(B_ - A_).T).sum() / 1000), arbres_dans=float(dans(AR[:, 0], AR[:, 1]).sum()))
    json.dump(stats, open(f"{vd}/{zone}_chiffres.json", "w")); print(stats, flush=True)
    if Zz.get("nuage"):                                             # le vrai LiDAR : le nuage de points classé de l'IGN (dalles .copc.laz), la végétation (3, 4, 5) et les
        import glob, laspy                                          # bâtiments (6), un point par voxel de nuage_voxel m ; chacun gardé en hauteur au-dessus du sol
        VX = float(Zz.get("nuage_voxel", 0.6)); mn_ = np.asarray(mnt, "f4"); b6 = []; out = {k: [] for k in ("x", "y", "h", "c", "con", "sol")}
        for f in sorted(glob.glob(Zz["nuage"])):
            las = laspy.read(f); X, Y, Zp, c = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z, "f4"), np.asarray(las.classification); del las
            ok = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1) & np.isin(c, (3, 4, 5, 6)); X, Y, Zp, c = X[ok] - x0, Y[ok] - y0, Zp[ok], c[ok]
            if not X.size: continue
            zs = map_coordinates(mn_, [(Hh - Y) / P - 0.5, X / P - 0.5], order=1, mode="nearest"); h = Zp - zs; ok = h > 0.4; X, Y, h, c, zs = X[ok], Y[ok], h[ok], c[ok], zs[ok]
            b6.append(np.c_[X[c == 6], Y[c == 6], (zs + h)[c == 6]])     # les points des toits, tous, pour caler les toits
            key = ((X // VX).astype("i8") * 100000 + (Y // VX).astype("i8")) * 400 + np.clip(h // VX, 0, 399).astype("i8")
            _, k_ = np.unique(key, return_index=True); X, Y, h, c, zs = X[k_], Y[k_], h[k_], c[k_], zs[k_]
            ii, jj = np.clip(((Hh - Y) / P).astype(int), 0, H - 1), np.clip((X / P).astype(int), 0, W - 1)
            ok = (c == 6) | ~lit[np.clip(((Hh - Y) / R).astype(int), 0, lit.shape[0] - 1), np.clip((X / R).astype(int), 0, lit.shape[1] - 1)]   # le lit des cours d'eau dégagé
            X, Y, h, c, zs, ii, jj = X[ok], Y[ok], h[ok], c[ok], zs[ok], ii[ok], jj[ok]
            for k, v in zip(out, (X, Y, h, c, np.asarray(sol)[ii, jj] == RES, zs)): out[k].append(v)
            print(f"  {os.path.basename(f)} : {X.size:_} points gardés · {time.time() - t0:.0f} s".replace("_", " "), flush=True)
        out = {k: np.concatenate(v) for k, v in out.items()}; rvb = {}
        if len(BX["bat_h"]): BX.update(toits_lidar(BX, np.concatenate(b6)))
        PT_ = Zz.get("photo") or Zz.get("photo_toits")              # photo_toits : la photographie pour la couleur des toits seulement, pas pour le sol
        if PT_ and os.path.exists(PT_):                             # la couleur de la photographie aérienne sous chaque point (lissée sur 1 m : les feuilles, pas leurs trous)
            from PIL import Image
            from scipy.ndimage import gaussian_filter as gf_
            Image.MAX_IMAGE_PIXELS = None; ph = np.asarray(Image.open(PT_).convert("RGB"), "f4"); e_ = json.load(open(f"{vd}/{zone}_fond.json"))["bbox"]
            ph = np.stack([gf_(ph[..., k], 1.5) for k in range(3)], -1)
            if Zz.get("photo"):
                pi_ = np.clip(((e_[3] - (out["y"] + y0)) / (e_[3] - e_[1]) * ph.shape[0]).astype(int), 0, ph.shape[0] - 1)
                pj_ = np.clip(((out["x"] + x0 - e_[0]) / (e_[2] - e_[0]) * ph.shape[1]).astype(int), 0, ph.shape[1] - 1)
                rvb = dict(rvb=np.clip(ph[pi_, pj_], 0, 255).astype("u1"))
            if "toit_bat" in BX:                                    # chaque toit de la couleur de la photo sur lui (la médiane, à 50 cm du bord)
                tr_ = []; xyb, ofb = BX["bat_xy"], BX["bat_off"]
                for k in range(len(BX["bat_h"])):
                    fp_ = shapely.Polygon(xyb[ofb[k]:ofb[k + 1]]).buffer(-0.5); bx_ = fp_.bounds if not fp_.is_empty else None
                    if bx_ is None: tr_.append((140, 90, 70)); continue
                    gx_, gy_ = np.meshgrid(np.arange(bx_[0], bx_[2], 0.3), np.arange(bx_[1], bx_[3], 0.3)); gx_, gy_ = gx_.ravel(), gy_.ravel(); m_ = shapely.contains_xy(fp_, gx_, gy_)
                    if m_.sum() < 3: tr_.append((140, 90, 70)); continue
                    ii_ = np.clip(((e_[3] - (gy_[m_] + y0)) / (e_[3] - e_[1]) * ph.shape[0]).astype(int), 0, ph.shape[0] - 1); jj_ = np.clip(((gx_[m_] + x0 - e_[0]) / (e_[2] - e_[0]) * ph.shape[1]).astype(int), 0, ph.shape[1] - 1)
                    tr_.append(np.median(ph[ii_, jj_], 0))
                BX["toit_rvb"] = np.clip(tr_, 0, 255).astype("u1")
            del ph
        np.savez(f"{vd}/{zone}_nuage.npz", xy=np.c_[out["x"], out["y"]].astype("f4"), h=out["h"].astype("f4"), c=out["c"].astype("u1"), con=out["con"], sol=out["sol"].astype("f4"), **rvb)
        print(f"nuage : {len(out['h']):_} points ({int((out['c'] == 6).sum()):_} de bâtiments)".replace("_", " "), flush=True)
        np.savez(f"{vd}/{zone}_houppiers.npz", arb_xy=AR[:, :2], arb_sol=z_maille(AR[:, 0], AR[:, 1]).astype("f4"), arb_h=AR[:, 2], arb_r=AR[:, 3],   # gardés à part :
                 arb_con=AR[:, 4] > 0.5, arb_dans=dans(AR[:, 0], AR[:, 1]))   # la variante « maquette » les reprend, un par houppier
        AR = AR[:0]                                                 # les arbres sont le nuage lui-même
    np.savez(f"{vd}/{zone}.npz", bbox=np.array([x0, y0, x1, y1], "f8"), mnt=m4, pas=pm, **BX, bat_cel=BA[:, :3], bat_cel_sol=z_maille(BA[:, 0], BA[:, 1]).astype("f4"), bat_cel_dans=dans(BA[:, 0], BA[:, 1]),
             arb_xy=AR[:, :2], arb_sol=z_maille(AR[:, 0], AR[:, 1]).astype("f4"), arb_h=AR[:, 2], arb_r=AR[:, 3], arb_con=AR[:, 4] > 0.5, arb_dans=dans(AR[:, 0], AR[:, 1]))
    print(f"ok {vd}/{zone}.npz : {len(AR):_} arbres (dont {int((AR[:, 4] > 0.5).sum()):_} résineux), {len(BA):_} blocs bâtis · {time.time() - t0:.0f} s".replace("_", " "), flush=True)


def lignes_eau(zone, bbox, Zz=None):
    """Les cours d'eau calculés sur le relief (le fichier _fond_cours de prepare), en lignes continues de la source ou d'une confluence à la suivante,
    lissées : [(points xy, km² drainés à chaque point, fort)], fort pour la rivière nommée (cours_noms) ; et les plans d'eau de la BD TOPO."""
    import shapely
    from shapely.geometry import box, shape
    Zz = Zz or ZONES[zone]; x0, y0, x1, y1 = bbox
    cc = np.load(f"{VD(zone)}/{zone}_fond_cours.npz"); km_ = cc["km2"]; ok_ = km_ >= float(Zz.get("cours_min", 0.01)); A_, B_, km_ = (cc["a"] + cc["origine"])[ok_], (cc["b"] + cc["origine"])[ok_], km_[ok_]
    cle = lambda P_: [tuple(q) for q in np.round(P_, 3)]; deb = {k: i for i, k in enumerate(cle(A_))}
    aval = np.array([deb.get(k, -1) for k in cle(B_)]); nam = np.bincount(aval[aval >= 0], minlength=len(A_))   # le segment suivant ; combien arrivent sur chacun
    chaines = []
    for i in np.flatnonzero(nam != 1):                              # une chaîne part d'une source ou d'une confluence, et va jusqu'à la suivante
        c_ = [i]
        while aval[c_[-1]] >= 0 and nam[aval[c_[-1]]] == 1 and len(c_) < 100000: c_.append(aval[c_[-1]])
        chaines.append(c_)
    PLANS = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{Zz.get('hydro', 'data/nm')}/surfaces_hydro.geojson"))["features"]
                                 if f["geometry"]]).intersection(box(x0, y0, x1, y1)).buffer(-1.0); shapely.prepare(PLANS)   # sur un étang, pas de trait
    def lisse(P_, v_, sig):                                         # la ligne rééchantillonnée tous les mètres, puis lissée (une gaussienne de sig m) ; les extrémités
        d_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P_, axis=0).T))]   # restent en place (le reflet de la ligne autour d'elles), les confluences se touchent
        if d_[-1] < 3: return P_, v_
        t_ = np.linspace(0, d_[-1], max(3, int(d_[-1]) + 1)); Q_ = np.c_[np.interp(t_, d_, P_[:, 0]), np.interp(t_, d_, P_[:, 1])]; w_ = np.interp(t_, d_, v_)
        r_ = min(int(3 * sig), len(Q_) - 1)
        if r_ < 1: return Q_, w_
        Qe = np.r_[2 * Q_[0] - Q_[r_:0:-1], Q_, 2 * Q_[-1] - Q_[-2:-r_ - 2:-1]]; g_ = np.exp(-0.5 * (np.arange(-r_, r_ + 1) / sig) ** 2); g_ /= g_.sum()
        return np.c_[np.convolve(Qe[:, 0], g_, "valid"), np.convolve(Qe[:, 1], g_, "valid")], w_
    NOMS_ = Zz.get("cours_noms")                                    # la rivière nommée : les lignes calculées qui suivent son tracé de la BD TOPO
    if NOMS_:
        TRN = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{Zz.get('hydro', 'data/nm')}/troncons_hydro.geojson"))["features"]
                                   if f["geometry"] and (f["properties"].get("cpx_toponyme_de_cours_d_eau") or "").endswith(NOMS_)]).intersection(box(x0 - 50, y0 - 50, x1 + 50, y1 + 50))
        FORT = [bool(np.mean(shapely.distance(TRN, shapely.points(B_[c_, 0], B_[c_, 1])) < 40) >= 0.6
                     and np.median(km_[c_]) >= float(Zz.get("cours_noms_min", 0.3))) for c_ in chaines]   # pas les petits affluents qui la longent
        if not Zz.get("cours_discrets"): chaines = [c_ for c_, f_ in zip(chaines, FORT) if f_]; FORT = [True] * len(chaines)   # la rivière seule
    else: FORT = [True] * len(chaines)
    return [(*lisse(np.r_[A_[c_[:1]], B_[c_]], np.r_[km_[c_[0]], km_[c_]], float(Zz.get("cours_lisse", 5.0))), f_) for c_, f_ in zip(chaines, FORT)], PLANS


def largeur_eau(km, fort):                                          # la largeur peinte sur le relief, en m : la rivière de 3 à 5 m, les ruisseaux de 1,2 à 2,6 m
    lk = np.clip(np.log10(np.maximum(km, 1e-3) / 0.01) / 3.0, 0, 1)
    return np.where(fort, np.clip(3.4 + 1.6 * np.log10(np.maximum(km, 0.1) / 0.5) / np.log10(20), 3.0, 5.0), 1.2 + 1.4 * lk)


def dessine(zone, nom):
    """La texture d'une variante « dessin » : le sol peint du cadre (prepare), avec ses courbes de niveau, d'une encre sépia qui fonce la couleur du sol."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, map_coordinates
    Image.MAX_IMAGE_PIXELS = None; t0 = time.time(); Zz = ZONES[zone]; vd = VD(zone); R = Zz["variantes"][nom]; d = np.load(f"{vd}/{zone}.npz"); pas = float(d["pas"])
    tex = np.asarray(Image.open(f"{vd}/{zone}_fond{Zz.get('texture', '')}.png").convert("RGB")).astype("f4"); th, tw = tex.shape[:2]
    eau = (tex[..., 2] > tex[..., 0] + 25) & (tex[..., 2] > tex[..., 1])                # l'eau peinte : ni photo, ni courbes
    if R.get("photo_mix") and Zz.get("photo"):                      # la photographie dessous, éclaircie ; le sol peint par-dessus, en transparence ; puis un peu de saturation
        k_, sat_, gam_ = R["photo_mix"]; ph = Image.open(Zz["photo"]).convert("RGB").resize((tw, th), Image.LANCZOS)
        ph = 255 * (np.asarray(ph, "f4") / 255) ** gam_; m_ = tex * k_ + ph * (1 - k_); del ph; g_ = m_.mean(-1, keepdims=True)
        m_ = np.clip(g_ + (m_ - g_) * sat_, 0, 255); tex = np.where(eau[..., None], tex, m_); del m_, g_
    lis = gaussian_filter(d["mnt"].astype("f4"), float(R.get("courbes_lisse", 2.5)) / pas); z = np.empty((th, tw), "f4")   # un relief un peu lissé : des courbes souples
    jj = (np.arange(tw) + 0.5) * lis.shape[1] / tw - 0.5
    for r0 in range(0, th, 512):                                    # le relief sous chaque pixel de la texture, par bandes
        ii = (np.arange(r0, min(th, r0 + 512)) + 0.5) * lis.shape[0] / th - 0.5; gi, gj = np.meshgrid(ii, jj, indexing="ij")
        z[r0:r0 + 512] = map_coordinates(lis, [gi, gj], order=1, mode="nearest")
    gy, gx = np.gradient(z); pente = np.maximum(np.hypot(gx, gy), 0.004); del gx, gy   # en m par pixel ; au-dessous de 1 % environ, la courbe s'affine au lieu de s'étaler
    e1, e2 = R.get("courbes", (5.0, 25.0)) or (0, 0); mpx = (d["bbox"][2] - d["bbox"][0]) / tw; a = np.zeros((th, tw), "f4")   # courbes=None : pas de courbes
    for e, larg, force in ((e1, float(R.get("courbes_m", 1.1)), 0.42), (e2, 1.9 * float(R.get("courbes_m", 1.1)), 0.62)) if e1 else ():   # les maîtresses plus larges et plus foncées
        f = z / e; dist = np.abs(f - np.rint(f)) * e / pente; a = np.maximum(a, np.clip(larg / mpx / 2 + 0.5 - dist, 0, 1) * force)   # la distance à la courbe, en pixels
    a[eau] = 0; encre = np.array([0.50, 0.36, 0.26], "f4")         # l'encre : la couleur du sol, foncée et tirée vers le brun
    tex = tex * (1 - a[..., None]) + tex * encre * a[..., None]
    if R.get("cours_3d"):                                           # la rivière et les ruisseaux peints sur le relief, de la couleur des étangs : la 3D les cache
        from PIL import ImageDraw                                   # derrière les crêtes et sous les arbres, comme le reste du sol
        e = json.load(open(f"{vd}/{zone}_fond.json"))["bbox"]; k2 = 2; sx_, sy_ = k2 * tw / (e[2] - e[0]), k2 * th / (e[3] - e[1])   # dessinées deux fois plus fin, puis réduites
        coul = np.median(tex[eau], 0) if eau.any() else np.array([95, 154, 214], "f4"); LIG, _ = lignes_eau(zone, d["bbox"], dict(Zz, **R))
        if R.get("cours_3d_coul"): coul = np.array([int(R["cours_3d_coul"][k:k + 2], 16) for k in (1, 3, 5)], "f4"); tex[eau] = coul   # un bleu franc, les étangs aussi
        cal = {f_: Image.new("L", (k2 * tw, k2 * th), 0) for f_ in (True, False)}; dr = {f_: ImageDraw.Draw(c_) for f_, c_ in cal.items()}
        for P_, v_, f_ in sorted(LIG, key=lambda l_: l_[2]):
            if len(P_) < 2: continue
            t_ = np.gradient(P_, axis=0); t_ /= np.maximum(np.linalg.norm(t_, axis=1, keepdims=True), 1e-9); n_ = np.c_[-t_[:, 1], t_[:, 0]]
            hw_ = largeur_eau(v_, f_)[:, None] / 2; G_, D_ = P_ + n_ * hw_, P_ - n_ * hw_
            px = lambda Q_: np.c_[(Q_[:, 0] - e[0]) * sx_, (e[3] - Q_[:, 1]) * sy_]
            g_, d_, c_ = px(G_), px(D_), px(P_)
            for k in range(len(P_) - 1): dr[f_].polygon([tuple(g_[k]), tuple(g_[k + 1]), tuple(d_[k + 1]), tuple(d_[k])], fill=255)
            for k in (0, len(P_) - 1):                              # les bouts arrondis
                r_ = float(hw_[k, 0]) * sx_; dr[f_].ellipse([c_[k, 0] - r_, c_[k, 1] - r_, c_[k, 0] + r_, c_[k, 1] + r_], fill=255)
        fo_, ru_ = (np.asarray(cal[f_].resize((tw, th), Image.BOX), "f4") / 255 for f_ in (True, False)); del cal, dr
        ae = np.maximum(fo_, float(R.get("cours_3d_ruisseaux", 0.75)) * ru_)   # les ruisseaux un peu transparents sur le sol
        tex = tex * (1 - ae[..., None]) + coul * ae[..., None]
        Image.fromarray(np.round(255 * np.maximum(fo_, ru_)).astype("u1")).save(f"{vd}/{zone}_fond_{nom}_eau.png")   # où est l'eau : le masque du rendu (vue3d_rendu)
        print(f"eau peinte : {len(LIG)} lignes, couleur des étangs #{''.join(f'{int(round(c)):02x}' for c in coul)}, {100 * float((ae > 0.5).mean()):.2f} % du sol", flush=True)
    Image.fromarray(np.clip(np.round(tex), 0, 255).astype("u1")).save(f"{vd}/{zone}_fond_{nom}.png")
    print(f"ok {vd}/{zone}_fond_{nom}.png : {tw}×{th} px, courbes tous les {e1:g} m (maîtresses : {e2:g} m), {100 * float((a > 0.2).mean()):.1f} % du sol · {time.time() - t0:.0f} s", flush=True)


def prepare(zone):
    if ZONES.get(zone, {}).get("lidar5"): return prepare_parc(zone)
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import binary_dilation, gaussian_filter, maximum_filter
    import shapely
    from shapely.geometry import box, shape
    from shapely.geometry.polygon import orient
    P = float(ZONES[zone].get("pas", 2.0))                         # le pas des grilles : 2 m (LiDAR), 5 m sur la carte entière de Quimper
    t0 = time.time(); x0, y0, x1, y1 = ZONES[zone]["bbox"]; H, W = int((y1 - y0) / P), int((x1 - x0) / P)

    def coupe(f, ox, oy, pas=P):                                   # une grille nord en haut, de coin haut gauche (ox, oy)
        m = np.load(f, mmap_mode="r"); i0, j0 = int(round((oy - y1) / pas)), int(round((x0 - ox) / pas))
        return np.array(m[i0:i0 + int((y1 - y0) / pas), j0:j0 + int((x1 - x0) / pas)], "f4")
    Zz = ZONES[zone]; vd = VD(zone); os.makedirs(vd, exist_ok=True); EAU = Zz.get("eau", 3)   # la classe de l'eau dans l'occupation du sol
    mnt = coupe(*Zz.get("mnt", ("data/nm/mnt_2m.npy", 328000, 6705000))); SOLA = Zz.get("arbres") == "sol"   # SOLA : les arbres d'après CoSIA, sans LiDAR de surface
    mer = coupe(Zz["mer"], *Zz["mnt"][1:]) > 0 if Zz.get("mer") else np.zeros((H, W), bool)   # la mer de zone.py : à plat, au niveau 0
    mnt[mer | (mnt < -100)] = 0.0; mns = None if SOLA else np.full((H, W), np.nan, "f4")
    for f, ox, oy in ([] if SOLA else ZONES[zone].get("mns", [("data/mns/grand.npy", 341000, 6694600)])):   # le LiDAR de surface, assemblé de ses morceaux
        m = np.load(f, mmap_mode="r"); di, dj = int(round((oy - y1) / P)), int(round((x0 - ox) / P))
        i0, i1, j0, j1 = max(0, -di), min(H, m.shape[0] - di), max(0, -dj), min(W, m.shape[1] - dj)
        if i1 > i0 and j1 > j0: mns[i0:i1, j0:j1] = m[i0 + di:i1 + di, j0 + dj:j1 + dj]
    if not SOLA: print(f"LiDAR de surface : {100 * float(np.isfinite(mns).mean()):.1f} % du cadre", flush=True); mns = np.where(np.isfinite(mns), mns, mnt)
    fs, sx, sy, sp = Zz.get("sol", ("data/nm/cosia_4m.npy", 328000, 6705000, 4.0)); ms_ = np.load(fs, mmap_mode="r")   # l'occupation du sol, au plus proche, au pas de 2 m
    ii = ((sy - y1) / sp + (np.arange(H) + 0.5) * P / sp).astype(int); jj = ((x0 - sx) / sp + (np.arange(W) + 0.5) * P / sp).astype(int)
    sol = np.asarray(ms_[ii.min():ii.max() + 1, jj.min():jj.max() + 1])[np.ix_(ii - ii.min(), jj - jj.min())]
    assert mnt.shape == sol.shape == (H, W) and (mns is None or mns.shape == (H, W)), (mnt.shape, sol.shape)

    # les bâtiments : le fichier de 600 Mo lu d'un bloc, mais seuls ceux du cadre décodés
    txt = open(Zz.get("bati", "data/nm/batiments.geojson"), encoding="utf-8").read(); dec = json.JSONDecoder(); cadre = box(x0, y0, x1, y1)
    num = re.compile(r"\[+\s*(-?[\d.]+),\s*(-?[\d.]+)"); polys, haut, natures = [], [], {}
    k = txt.find('{"type": "Feature"')
    while k >= 0:
        c = txt.find('"coordinates"', k); m_ = num.search(txt, c, c + 200)
        x, y = float(m_.group(1)), float(m_.group(2)); suite = txt.find('{"type": "Feature"', c)
        if x0 - 300 < x < x1 + 300 and y0 - 300 < y < y1 + 300:
            f, _ = dec.raw_decode(txt, k); p = f["properties"]
            g = shapely.force_2d(shape(f["geometry"])).buffer(0)
            if Zz.get("bati_marge"): g = g.buffer(Zz["bati_marge"], join_style="mitre")   # élargi : une maison se voit encore au 1 : 94 000
            if g.intersects(cadre):
                h = p.get("hauteur") or ((p.get("altitude_maximale_toit") or 0) - (p.get("altitude_minimale_sol") or 0)) or 3.0 * (p.get("nombre_d_etages") or 1)
                h = float(np.clip(h, 2.5, 80)); natures[p.get("nature")] = natures.get(p.get("nature"), 0) + 1
                for q in getattr(g.intersection(cadre), "geoms", [g.intersection(cadre)]):
                    if q.geom_type == "Polygon" and q.area > 4: polys.append(orient(q.simplify(Zz.get("simplifie", 0.3)), 1.0)); haut.append(h)
        k = suite
    del txt
    print(f"{len(polys)} bâtiments ({', '.join(f'{n} {v}' for n, v in sorted(natures.items(), key=lambda a: -a[1]))}), {time.time() - t0:.0f} s", flush=True)

    # le sol sous chaque bâtiment : le point le plus bas du relief sous son contour
    def z_sous(xy):
        j = np.clip(((xy[:, 0] - x0) / P).astype(int), 0, W - 1); i = np.clip(((y1 - xy[:, 1]) / P).astype(int), 0, H - 1); return mnt[i, j]
    xy, off, base = [], [0], []
    for q in polys:
        c_ = np.asarray(q.exterior.coords)[:-1]; xy.append(c_); off.append(off[-1] + len(c_)); base.append(float(z_sous(c_).min()))
    xy = np.concatenate(xy).astype("f8") if xy else np.zeros((0, 2))

    if SOLA:                                                       # les arbres d'après CoSIA : une quinconce bousculée, un arbre là où le bois l'emporte, plus rares
        from scipy.ndimage import uniform_filter                  # dans les bois clairs (le semis de la carte à plat) ; chaque arbre figure un bout de bois
        pa = float(Zz.get("arbres_pas", 42.0)); k = max(1, int(round(pa / P))); rng = np.random.default_rng(1); arbre = np.isin(sol, (Zz["resineux"], Zz["feuillus"]))
        bois = uniform_filter(arbre.astype("f4"), k); conif = uniform_filter((sol == Zz["resineux"]).astype("f4"), k)
        dy = pa * 0.866; ny_, nx_ = int((y1 - y0) / dy) + 1, int((x1 - x0) / pa) + 1
        ax_ = (x0 + (np.arange(nx_)[None] + 0.5 * (np.arange(ny_)[:, None] % 2) + rng.uniform(-0.35, 0.35, (ny_, nx_))) * pa).ravel()
        ay_ = (y1 - (np.arange(ny_)[:, None] + 0.5 + rng.uniform(-0.35, 0.35, (ny_, nx_))) * dy).ravel()
        i = np.clip(((y1 - ay_) / P).astype(int), 0, H - 1); j = np.clip(((ax_ - x0) / P).astype(int), 0, W - 1)
        ok = (ax_ > x0) & (ax_ < x1) & (ay_ > y0) & (ay_ < y1) & (bois[i, j] > rng.uniform(0.30, 0.95, i.size))
        i, j, ax_, ay_ = i[ok], j[ok], ax_[ok], ay_[ok]; con = conif[i, j] > 0.5 * bois[i, j]; del bois, conif
        h = np.where(con, 18.0, 14.0) * rng.uniform(0.85, 1.15, i.size); r = 0.42 * pa * rng.uniform(0.9, 1.1, i.size)   # le houppier (×1,2 au rendu) : le pas du semis
    else:                                                          # les arbres : le LiDAR moins le relief, hors des bâtiments et de l'eau ; un arbre par sommet local du houppier
        bati = rasterize(((q, 1) for q in polys), out_shape=(H, W), transform=from_origin(x0, y1, P, P), dtype="uint8").astype(bool)
        chm = np.where(binary_dilation(bati, iterations=1) | (sol == EAU), 0, np.clip(mns - mnt, 0, 45)); s = gaussian_filter(chm, 0.8)
        pic = (s >= 3.0) & (s == maximum_filter(s, 3)); pic &= (s < 9) | (s == maximum_filter(s, 5)); pic &= (s < 18) | (s == maximum_filter(s, 7))
        i, j = np.nonzero(pic); h = s[i, j]; rng = np.random.default_rng(1); arbre = s >= 3.0
        ax_ = x0 + (j + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P; ay_ = y1 - (i + 0.5 + rng.uniform(-0.3, 0.3, i.size)) * P
        r = np.clip(1.5 + 0.32 * h, 2.0, 8.0)                      # le rayon du houppier, d'après la hauteur
        con = (sol[i, j] == Zz["resineux"]) if "resineux" in Zz else np.zeros(i.size, bool)   # un arbre sur un sol de conifères : un résineux
    def dans_bassin(x, y):                                         # 1 dans le bassin de la rivière de la carte, 0 dehors (zone.py, FOND) ; 1 partout sans bassin
        f = f"{vd}/{zone}_fond_bassin.png"
        if not os.path.exists(f): return np.ones(len(x), "f4")
        from PIL import Image
        b = np.asarray(Image.open(f)); e = json.load(open(f"{vd}/{zone}_fond.json"))["bbox"]
        j = np.clip(((x - e[0]) / (e[2] - e[0]) * b.shape[1]).astype(int), 0, b.shape[1] - 1); i = np.clip(((e[3] - y) / (e[3] - e[1]) * b.shape[0]).astype(int), 0, b.shape[0] - 1)
        return (b[i, j] / 255).astype("f4")
    print(f"{i.size} arbres (hauteur médiane {np.median(h):.1f} m, couvert {100 * float(arbre.mean()):.0f} % du cadre), {time.time() - t0:.0f} s", flush=True)

    from scipy.ndimage import distance_transform_edt              # le couvert des arbres à moins de 100 m de l'eau, et plus loin (hors de l'eau)
    st = 2 if SOLA else 1; eau = ((sol == EAU) | mer)[::st, ::st]; pres = (distance_transform_edt(~eau) * P * st <= 100) & ~eau; arbre = arbre[::st, ::st]   # (un pixel sur deux au pas de 5 m)
    z_ = mnt[~mer] if mer.any() else mnt
    stats = dict(couvert_pres=float(arbre[pres].mean()), couvert_loin=float(arbre[~pres & ~eau].mean()), z_bas=float(np.percentile(z_, 1)), z_haut=float(np.percentile(z_, 99))); del z_
    json.dump(stats, open(f"{vd}/{zone}_chiffres.json", "w")); print(stats, flush=True)
    pm = float(ZONES[zone].get("maillage", 4)); f_ = int(pm / P)    # le relief du maillage : 4 m, 8 m pour les grands cadres
    m4 = mnt[:H // f_ * f_, :W // f_ * f_].reshape(H // f_, f_, W // f_, f_).mean((1, 3))
    cen = np.array([np.asarray(q.centroid.coords)[0] for q in polys]).reshape(-1, 2)
    print(f"dont {int(con.sum())} résineux", flush=True)
    np.savez_compressed(f"{vd}/{zone}.npz", arb_con=con, bbox=np.array([x0, y0, x1, y1], "f8"), mnt=m4.astype("f4"), pas=pm,
                        bat_xy=(xy - [x0, y0]).astype("f4"), bat_off=np.array(off, "i4"), bat_h=np.array(haut, "f4"), bat_base=np.array(base, "f4"),
                        bat_dans=dans_bassin(cen[:, 0], cen[:, 1]), arb_xy=np.c_[ax_ - x0, ay_ - y0].astype("f4"), arb_sol=mnt[i, j], arb_h=h.astype("f4"), arb_r=r.astype("f4"),
                        arb_dans=dans_bassin(ax_, ay_))
    print(f"ok {vd}/{zone}.npz, {time.time() - t0:.0f} s", flush=True)


def toits_lidar(BX, pts):                                          # chaque toit calé sur les points LiDAR (classe 6) tombés dans son contour : on essaie un toit plat,
    import shapely; from shapely.geometry import Polygon             # à deux pans (faîtage en long ou en travers), à croupes, en appentis, et on garde celui qui colle
    xy, off, base, hb = BX["bat_xy"], BX["bat_off"], BX["bat_base"], BX["bat_h"]   # le mieux (un peu de prime à la simplicité) ; puis les pans découpés dans le contour
    co, tri, cb, mx, mo, mz, typ = [], [], [], [], [0], [], []
    cle = (pts[:, 0] // 50).astype(int) * 100000 + (pts[:, 1] // 50).astype(int) if len(pts) else np.zeros(0, int)
    ordre = np.argsort(cle); cle_s = cle[ordre]
    for k in range(len(hb)):
        c_ = xy[off[k]:off[k + 1]].astype("f8"); fp = Polygon(c_).buffer(0)
        if fp.geom_type != "Polygon": fp = max(fp.geoms, key=lambda g: g.area)
        rc = np.asarray(fp.minimum_rotated_rectangle.exterior.coords)[:4]; e0, e1 = rc[1] - rc[0], rc[2] - rc[1]
        if np.linalg.norm(e0) < np.linalg.norm(e1): e0, e1 = e1, e0
        Lg, Wd = np.linalg.norm(e0), np.linalg.norm(e1); u, v = e0 / Lg, e1 / Wd; ctr = rc.mean(0); e = (Lg - Wd) / 2
        x0_, y0_, x1_, y1_ = fp.bounds; sel = []
        for gx in range(int(x0_ // 50), int(x1_ // 50) + 1):
            for gy in range(int(y0_ // 50), int(y1_ // 50) + 1):
                a_, b_ = np.searchsorted(cle_s, [gx * 100000 + gy, gx * 100000 + gy + 1]); sel.append(ordre[a_:b_])
        q = pts[np.concatenate(sel)] if sel else np.zeros((0, 3)); q = q[shapely.contains_xy(fp.buffer(-0.4), q[:, 0], q[:, 1])] if len(q) else q
        S_ = lambda P_: (P_ - ctr) @ u; T_ = lambda P_: (P_ - ctr) @ v
        O_ = [0.0]                                                  # le faîtage, au milieu ou décalé (o, en m) : un pan plus large que l'autre
        modeles = dict(plat=lambda s_, t_: [np.ones_like(s_)], pans=lambda s_, t_: [np.ones_like(s_), -np.abs(t_ - O_[0])],
                       pans_travers=lambda s_, t_: [np.ones_like(s_), -np.abs(s_ - O_[0])], croupes=lambda s_, t_: [np.ones_like(s_), -np.maximum(np.abs(t_), np.abs(s_) - e)],
                       appentis=lambda s_, t_: [np.ones_like(s_), t_], appentis_long=lambda s_, t_: [np.ones_like(s_), s_])
        best = ("plat", np.array([base[k] + hb[k]]), 9e9, 0.0)
        if len(q) >= 12:
            s_, t_, z_ = S_(q[:, :2]), T_(q[:, :2]), q[:, 2]
            essais = [(n_, 0.0) for n_ in modeles] + [("pans", o) for o in np.linspace(-0.3, 0.3, 9) * Wd if o] + [("pans_travers", o) for o in np.linspace(-0.3, 0.3, 9) * Lg if o]
            for nom, o in essais:
                O_[0] = o; fn = modeles[nom]; A = np.stack(fn(s_, t_), 1); m = np.ones(len(z_), bool)
                for _ in range(3):
                    cf = np.linalg.lstsq(A[m], z_[m], rcond=None)[0]; r = z_ - A @ cf; mad = np.median(np.abs(r[m])); m = np.abs(r) < max(0.4, 3 * mad)
                    if m.sum() < 8: break
                rms = float(np.sqrt(np.mean(r[m] ** 2))) + 0.06 * (A.shape[1] - 1) + 0.5 * (1 - m.mean()) + 0.03 * (o != 0) + 0.05 * nom.startswith("appentis")
                if nom in ("pans", "pans_travers", "croupes") and not 0.15 < cf[1] < 1.6: continue
                if nom.startswith("appentis") and not 0.08 < abs(cf[1]) < 0.9: continue
                if rms < best[2]: best = (nom, cf, rms, o)
        nom, cf, o = best[0], best[1], best[3]; O_[0] = o; typ.append(nom)
        f_ = lambda P_: np.stack(modeles[nom](S_(P_), T_(P_)), 1) @ cf
        mur_min = float(f_(np.asarray(fp.exterior.coords)[:-1]).min()) - base[k]          # au moins 2,2 m de mur sous la gouttière la plus basse
        if mur_min < 2.2: cf = cf.copy(); cf[0] += 2.2 - mur_min
        B_ = 300.0; W_ = lambda pts_: Polygon(ctr + np.asarray(pts_, "f8") @ np.array([u, v]))
        reg = dict(plat=[W_([(-B_, -B_), (B_, -B_), (B_, B_), (-B_, B_)])], appentis=None, appentis_long=None,
                   pans=[W_([(-B_, o), (B_, o), (B_, B_), (-B_, B_)]), W_([(-B_, -B_), (B_, -B_), (B_, o), (-B_, o)])],
                   pans_travers=[W_([(o, -B_), (B_, -B_), (B_, B_), (o, B_)]), W_([(-B_, -B_), (o, -B_), (o, B_), (-B_, B_)])],
                   croupes=[W_([(-e, 0), (e, 0), (e + B_, B_), (-e - B_, B_)]), W_([(-e, 0), (-e - B_, -B_), (e + B_, -B_), (e, 0)]),
                            W_([(e, 0), (e + B_, B_), (e + B_, -B_)]), W_([(-e, 0), (-e - B_, -B_), (-e - B_, B_)])])
        regs = reg[nom] or reg["plat"]; bord = []
        for rg in regs:
            pc = fp.intersection(rg)
            for g in getattr(pc, "geoms", [pc]):
                if g.geom_type != "Polygon" or g.area < 1e-3: continue
                bord += list(np.asarray(g.exterior.coords)[:-1])
                for t3 in shapely.constrained_delaunay_triangles(g).geoms:
                    p3 = np.asarray(t3.exterior.coords)[:3]; n0 = len(co); z3 = f_(p3) - base[k]
                    co += [(*p3[j], z3[j]) for j in range(3)]; cb += [k] * 3
                    tri.append((n0, n0 + 1, n0 + 2) if (p3[1, 0] - p3[0, 0]) * (p3[2, 1] - p3[0, 1]) - (p3[1, 1] - p3[0, 1]) * (p3[2, 0] - p3[0, 0]) > 0 else (n0, n0 + 2, n0 + 1))
        ring = fp.exterior; bord = np.array([p_ for p_ in bord + list(np.asarray(ring.coords)[:-1]) if ring.distance(shapely.Point(p_)) < 1e-6])
        bord = bord[np.argsort([ring.project(shapely.Point(p_)) for p_ in bord])]
        bord = bord[np.r_[True, np.linalg.norm(np.diff(bord, axis=0), axis=1) > 1e-4]]
        if shapely.LinearRing(bord).is_ccw is False: bord = bord[::-1]
        mx.append(bord); mo.append(mo[-1] + len(bord)); mz.append(f_(bord) - base[k])
    from collections import Counter
    print("toits calés sur le LiDAR : " + ", ".join(f"{n} {t}" for t, n in Counter(typ).most_common()), flush=True)
    return dict(toit_co=np.array(co, "f4"), toit_tri=np.array(tri, "i4"), toit_bat=np.array(cb, "i4"), mur_xy=np.concatenate(mx).astype("f4"),
                mur_off=np.array(mo, "i4"), mur_dz=np.concatenate(mz).astype("f4"))


def rgb_lin(h):                                                    # une couleur #rrggbb en linéaire, pour Blender
    c = np.array([int(h[k:k + 2], 16) / 255 for k in (1, 3, 5)]); return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def scene(V):
    import bmesh
    zone = V.get("zone", "vertou"); suf = variante(zone, V.get("variante")); V = dict(ZONES.get(zone, {}).get("rendu", {}), **V)   # les réglages de la variante, sauf avis contraire
    ex_s, ex_h = float(V.get("sol", 3.0)), float(V.get("haut", 2.0)); racine = V["racine"]
    vd = f"{racine}/{VD(zone)}"; d = donnees(vd, zone); x0, y0, x1, y1 = d["bbox"]; L, Hh = x1 - x0, y1 - y0
    mnt = d["mnt"]; pas = float(d["pas"]); z0 = float(np.percentile(mnt, 0.5)); Z = lambda z: (np.asarray(z) - z0) * ex_s
    nom = f"{zone} 3D"; sc = bpy.data.scenes.get(nom) or bpy.data.scenes.new(nom)
    if bpy.context.window is not None: bpy.context.window.scene = sc   # sans fenêtre (Blender -b), la scène se rend par son nom
    for o in list(sc.collection.all_objects): bpy.data.objects.remove(o, do_unlink=True)   # seulement les objets de cette scène-ci

    def objet(n, me, mat):
        o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(mat); return o

    def pale(m, b, sorte):                                          # hors du bassin de la carte, la couleur pâlit vers le papier, comme la carte
        nt = m.node_tree; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "dans"; at.attribute_type = sorte
        src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = b.inputs["Base Color"].default_value
        mx.inputs[7].default_value = rgb_lin("#f6f3ec"); ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = -float(V.get("pale", 0.55)); ma.inputs[2].default_value = float(V.get("pale", 0.55))   # (1 - dans) × pâleur
        nt.links.new(at.outputs["Fac"], ma.inputs[0]); nt.links.new(ma.outputs[0], mx.inputs[0])
        if src is not None: nt.links.new(src, mx.inputs[6])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])

    def matiere(n, coul=None, rough=0.85):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True
        b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = rough
        if coul: b.inputs["Base Color"].default_value = rgb_lin(coul)
        return m, b

    # le relief, texturé par la carte à plat (calée par son emprise)
    pas_r = pas
    if V.get("maille") and float(V["maille"]) > pas:               # un maillage plus lâche pour le rendu (la mémoire de la carte graphique) : le relief rééchantillonné
        pas_r = float(V["maille"]); ny_, nx_ = int(mnt.shape[0] * pas / pas_r), int(mnt.shape[1] * pas / pas_r)
        fi = np.clip((np.arange(ny_) + 0.5) * pas_r / pas - 0.5, 0, mnt.shape[0] - 1.001); fj = np.clip((np.arange(nx_) + 0.5) * pas_r / pas - 0.5, 0, mnt.shape[1] - 1.001)
        i0, j0 = fi.astype(int), fj.astype(int); di, dj = (fi - i0)[:, None], (fj - j0)[None]
        mnt_r = (mnt[i0][:, j0] * (1 - di) + mnt[i0 + 1][:, j0] * di) * (1 - dj) + (mnt[i0][:, j0 + 1] * (1 - di) + mnt[i0 + 1][:, j0 + 1] * di) * dj
    else: mnt_r = mnt
    ny, nx = mnt_r.shape; jj, ii = np.meshgrid(np.arange(nx), np.arange(ny))
    co = np.c_[((jj + 0.5) * pas_r).ravel(), (Hh - (ii + 0.5) * pas_r).ravel(), Z(mnt_r).ravel()]
    q = (ii[:-1, :-1] * nx + jj[:-1, :-1]).ravel(); faces = np.c_[q, q + nx, q + nx + 1, q + 1]; del ii, jj, q
    me = bpy.data.meshes.new(f"{zone}_relief")                     # sommets et faces posés d'un bloc (from_pydata passerait par des listes Python)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.astype("f4").ravel()); me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.astype("i4").ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype="i4")); del co, faces; me.update(calc_edges=True)
    try: me.shade_smooth()
    except AttributeError: pass
    if bpy.data.materials.get(f"{zone}_carte"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_carte"])   # refaite de zéro : ses nœuds ne s'empilent pas
    m_sol, b = matiere(f"{zone}_carte", rough=0.95); nt = m_sol.node_tree
    tex = next((x for x in nt.nodes if x.type == "TEX_IMAGE"), None) or nt.nodes.new("ShaderNodeTexImage")
    PH_ = ZONES.get(zone, {}).get("photo")                         # photo : la photographie aérienne (BD ORTHO, même cadre que le fond) au lieu du sol peint
    tex.image = bpy.data.images.load(os.path.abspath(PH_) if PH_ else f"{vd}/{zone}_fond{ZONES.get(zone, {}).get('texture', '')}.png", check_existing=True); tex.image.reload(); tex.extension = "EXTEND"
    e = json.load(open(f"{vd}/{zone}_fond.json"))["bbox"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = ((x0 - e[0]) / (e[2] - e[0]), (y0 - e[1]) / (e[3] - e[1]), 0)
    mp.inputs["Scale"].default_value = (1 / (e[2] - e[0]), 1 / (e[3] - e[1]), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"]); nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    GR = float(V.get("grain_sol", ZONES.get(zone, {}).get("grain_sol", 0)))
    if GR:                                                          # de près : un grain dans les prés et les champs (deux bruits, de 2 et 12 m), pour qu'ils ne soient pas lisses
        mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0; acc = None
        for sc_, poids in ((0.45, 0.6), (0.08, 0.4)):
            nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = sc_; nz.inputs["Detail"].default_value = 3.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
            mr.inputs["To Min"].default_value = -GR * poids; mr.inputs["To Max"].default_value = GR * poids; nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
            if acc is None: acc = mr
            else: ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(acc.outputs[0], ad.inputs[0]); nt.links.new(mr.outputs[0], ad.inputs[1]); acc = ad
        un = nt.nodes.new("ShaderNodeMath"); un.operation = "ADD"; un.inputs[1].default_value = 1.0; nt.links.new(acc.outputs[0], un.inputs[0])
        nt.links.new(tex.outputs["Color"], mu.inputs[6]); nt.links.new(un.outputs[0], mu.inputs[7]); nt.links.new(mu.outputs[2], b.inputs["Base Color"])
    CAL = ZONES.get(zone, {}).get("cours_calque")
    if CAL and os.path.exists(f"{vd}/{zone}_{CAL}.png"):           # les cours d'eau : une couleur franche, sans ombre ni lumière du relief, mais posés sur lui
        tc_ = nt.nodes.new("ShaderNodeTexImage"); tc_.image = bpy.data.images.load(f"{vd}/{zone}_{CAL}.png", check_existing=True); tc_.image.reload()
        tc_.extension = "CLIP"; tc_.interpolation = "Cubic"; nt.links.new(mp.outputs["Vector"], tc_.inputs["Vector"])
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(V.get("cours_eclat", 1.0)); nt.links.new(tc_.outputs["Color"], em.inputs["Color"])
        mi = nt.nodes.new("ShaderNodeMixShader"); out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
        nt.links.new(tc_.outputs["Alpha"], mi.inputs[0]); nt.links.new(b.outputs[0], mi.inputs[1]); nt.links.new(em.outputs[0], mi.inputs[2]); nt.links.new(mi.outputs[0], out.inputs["Surface"])
    OMB = float(V.get("ombrage", 0))
    if OMB and pas_r == pas:                                        # l'ombrage : la lumière éclaire le sol comme si le relief était OMB fois plus grossi encore, et lissé
        def flou(a, r):                                             # (les grandes formes, pas les sillons) ; les ombres portées restent celles du vrai relief
            for ax_ in (0, 1):                                      # trois moyennes glissantes de 2 r + 1 cases : à peu près une gaussienne (pas de scipy dans Blender)
                for _ in range(3):
                    c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax_ else (0, 0) for k in (0, 1)], mode="edge"), ax_, dtype="f8")
                    a = ((c[2 * r + 1:] - c[:-2 * r - 1]) if ax_ == 0 else (c[:, 2 * r + 1:] - c[:, :-2 * r - 1])) / (2 * r + 1)
            return a
        ml = 0.65 * flou(mnt.astype("f8"), max(1, int(round(float(V.get("ombrage_lisse", 6.0)) / pas)))) + 0.35 * flou(mnt.astype("f8"), max(1, int(round(1.5 / pas))))
        gy, gx = np.gradient(ml * (ex_s * OMB), pas); nn = np.stack([-gx, gy, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        me.attributes.new("normale", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", nn.astype("f4").ravel()); del ml, gx, gy, nn
        an = nt.nodes.new("ShaderNodeAttribute"); an.attribute_name = "normale"; vn = nt.nodes.new("ShaderNodeVectorMath"); vn.operation = "NORMALIZE"
        nt.links.new(an.outputs["Vector"], vn.inputs[0]); nt.links.new(vn.outputs["Vector"], b.inputs["Normal"])
    objet(f"{zone}_relief", me, m_sol)
    SOC = float(V.get("socle", 0)); z_soc = None
    if SOC:                                                         # le socle : le cadre coupé net sur ses quatre bords, jusqu'à SOC m sous le point le plus bas ;
        z_soc = float(Z(mnt_r).min()) - SOC                         # le bord tourné vers la caméra montre le profil du relief (un bloc-diagramme)
        bi = np.r_[np.full(nx, ny - 1), np.arange(ny - 2, -1, -1), np.zeros(nx - 1, int), np.arange(1, ny - 1)]
        bj = np.r_[np.arange(nx), np.full(ny - 1, nx - 1), np.arange(nx - 2, -1, -1), np.zeros(ny - 2, int)]
        haut_ = np.c_[(bj + 0.5) * pas_r, Hh - (bi + 0.5) * pas_r, Z(mnt_r[bi, bj])]; n_b = len(haut_); bas_ = haut_.copy(); bas_[:, 2] = z_soc; v = np.arange(n_b)
        ms = bpy.data.meshes.new(f"{zone}_socle"); ms.from_pydata(np.r_[haut_, bas_], [], np.c_[v, (v + 1) % n_b, n_b + (v + 1) % n_b, n_b + v].tolist()); ms.update()
        if bpy.data.materials.get(f"{zone}_socle"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_socle"])
        m_so = bpy.data.materials.new(f"{zone}_socle"); m_so.use_nodes = True; ns = m_so.node_tree; ns.nodes.clear()   # une couleur de papier, sans ombre : un peu plus soutenue vers le bas
        ge = ns.nodes.new("ShaderNodeNewGeometry"); sp = ns.nodes.new("ShaderNodeSeparateXYZ"); mr = ns.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = z_soc
        mr.inputs["From Max"].default_value = float(Z(mnt_r).max()); mx = ns.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = rgb_lin(V.get("socle_bas", "#d6cbb8")); mx.inputs[7].default_value = rgb_lin(V.get("socle_haut", "#ebe4d5"))
        em = ns.nodes.new("ShaderNodeEmission"); so_ = ns.nodes.new("ShaderNodeOutputMaterial")
        ns.links.new(ge.outputs["Position"], sp.inputs[0]); ns.links.new(sp.outputs["Z"], mr.inputs["Value"]); ns.links.new(mr.outputs[0], mx.inputs[0])
        col_ = mx.outputs[2]
        for e_, ep_, fo_ in ((5.0, 0.35, 0.10), (25.0, 0.8, 0.28)):   # les strates de la tranche : l'altitude, tous les 5 m (fin) et 25 m (marqué)
            ma = ns.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = 1.0 / (ex_s * e_); ma.inputs[2].default_value = z0 / e_
            fr = ns.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; lt = ns.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = ep_ / e_
            mu_ = ns.nodes.new("ShaderNodeMath"); mu_.operation = "MULTIPLY"; mu_.inputs[1].default_value = fo_
            mm = ns.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.inputs[7].default_value = rgb_lin("#8a6a4a")
            ns.links.new(sp.outputs["Z"], ma.inputs[0]); ns.links.new(ma.outputs[0], fr.inputs[0]); ns.links.new(fr.outputs[0], lt.inputs[0]); ns.links.new(lt.outputs[0], mu_.inputs[0])
            ns.links.new(mu_.outputs[0], mm.inputs[0]); ns.links.new(col_, mm.inputs[6]); col_ = mm.outputs[2]
        ns.links.new(col_, em.inputs["Color"]); ns.links.new(em.outputs[0], so_.inputs["Surface"]); objet(f"{zone}_socle", ms, m_so)

    # les bâtiments : chaque contour monté de son pied (le plus bas du relief sous lui) à sa hauteur, exagérée
    xy, off, h, base = d["bat_xy"], d["bat_off"], d["bat_h"], d["bat_base"]; N = len(xy); n_ = np.diff(off); CEL = "bat_cel" in d and len(d["bat_cel"]) > 0   # CEL : des blocs tirés du LiDAR
    GB = float(V.get("bati_grossi", 1.0)); bk_ = np.repeat(np.arange(len(h)), n_); cen = np.array([xy[off[k]:off[k + 1]].mean(0) for k in range(len(h))]).reshape(-1, 2)
    gros = lambda p_, k_: cen[k_] + (p_ - cen[k_]) * GB           # bati_grossi : les maisons agrandies autour de leur centre, pour qu'on les voie ; aussi en hauteur
    pied = 1.0 + 4.0 * (GB - 1.0); xy = gros(xy, bk_) if len(xy) else xy
    zb = np.repeat(Z(base) - pied * ex_s, n_); zt = np.repeat(Z(base) + h * ex_h * GB, n_)       # d'un bloc : le pied et le toit de chaque sommet, puis les faces
    co = np.r_[np.c_[xy, zb], np.c_[xy, zt]]; v = np.arange(N); suiv = v + 1; suiv[off[1:] - 1] = off[:-1]
    faces = np.c_[v, suiv, N + suiv, N + v].tolist() + [list(range(N + off[k], N + off[k + 1])) for k in range(len(h))]
    me = bpy.data.meshes.new(f"{zone}_batiments"); me.from_pydata(co, [], faces); me.validate(clean_customdata=False); me.update()
    dans_b = np.repeat(d["bat_dans"] if "bat_dans" in d else np.ones(len(h), "f4"), n_)
    if len(me.vertices) == 2 * N: me.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", np.r_[dans_b, dans_b].astype("f4"))
    Zz = ZONES.get(zone, {}); m_bat, b = matiere(f"{zone}_bati", V.get("coul_bati", Zz.get("murs", "#c4b8ab")), 0.8)
    if Zz.get("toits"):                                             # le toit (face tournée vers le ciel) plus sombre que les murs : la maison se lit par sa valeur
        nt = m_bat.node_tree; ge = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = rgb_lin(Zz.get("murs", "#c4b8ab")); mx.inputs[7].default_value = rgb_lin(Zz["toits"])
        nt.links.new(ge.outputs["Normal"], sp.inputs[0]); nt.links.new(sp.outputs["Z"], gt.inputs[0]); nt.links.new(gt.outputs[0], mx.inputs[0])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    pale(m_bat, b, "INSTANCER" if CEL else "GEOMETRY")
    TL = "toit_co" in d and len(d["toit_co"]) > 0                  # les toits calés sur le LiDAR remplacent les blocs et les pignons
    if N and not TL: objet(f"{zone}_batiments", me, m_bat)
    if N and Zz.get("pignons") and not TL:                                     # de très près : un toit à deux pans sur chaque maison à peu près rectangulaire, le faîtage
        def rectangle(c_):                                         # le plus petit rectangle qui contient le contour (sans shapely, absent de Blender) : un côté du
            c_ = c_.astype("f8"); best = None                       # rectangle porte toujours un côté de l'enveloppe ; on les essaie tous
            for k_ in range(len(c_)):
                d_ = c_[(k_ + 1) % len(c_)] - c_[k_]; n_d = np.linalg.norm(d_)
                if n_d < 1e-6: continue
                u_ = d_ / n_d; v_ = np.array([-u_[1], u_[0]]); a_, b_ = c_ @ u_, c_ @ v_
                ar_ = (a_.max() - a_.min()) * (b_.max() - b_.min())
                if best is None or ar_ < best[0]: best = (ar_, u_, v_, a_.min(), a_.max(), b_.min(), b_.max())
            ar_, u_, v_, a0, a1, b0, b1 = best
            return ar_, np.array([u_ * a0 + v_ * b0, u_ * a1 + v_ * b0, u_ * a1 + v_ * b1, u_ * a0 + v_ * b1])
        co_, fa_ = [], []                                           # dans le sens de la longueur, la pente d'environ 35° ; les autres gardent leur toit plat
        for k in range(len(h)):
            c_ = xy[off[k]:off[k + 1]]; aire = 0.5 * abs(np.dot(c_[:, 0], np.roll(c_[:, 1], -1)) - np.dot(c_[:, 1], np.roll(c_[:, 0], -1)))
            ar_, r_ = rectangle(c_)
            if aire < 20 or aire / max(ar_, 1e-6) < 0.8: continue
            e01, e12 = np.linalg.norm(r_[1] - r_[0]), np.linalg.norm(r_[2] - r_[1])
            if e01 < e12: r_ = np.roll(r_, -1, 0); e01, e12 = e12, e01           # r_[0]→r_[1] : le long côté
            if e12 > 22: continue                                   # trop large pour un toit à deux pans (un hangar) : plat
            z0_ = float(Z(base[k]) + h[k] * ex_h); zf = z0_ + 0.7 * e12 / 2 * ex_h; m0, m1 = (r_[0] + r_[3]) / 2, (r_[1] + r_[2]) / 2
            n0 = len(co_); co_ += [(*r_[0], z0_), (*r_[1], z0_), (*r_[2], z0_), (*r_[3], z0_), (*m0, zf), (*m1, zf)]
            fa_ += [(n0, n0 + 1, n0 + 5, n0 + 4), (n0 + 2, n0 + 3, n0 + 4, n0 + 5), (n0 + 3, n0, n0 + 4), (n0 + 1, n0 + 2, n0 + 5)]
        if co_:
            mt = bpy.data.meshes.new(f"{zone}_toits"); mt.from_pydata(co_, [], fa_); mt.update()
            for pg_ in mt.polygons:                                 # les pans tournés vers le ciel (le matériau colore en toit ce qui regarde en haut)
                if pg_.normal.z < 0: pg_.flip()
            mt.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(co_), "f4")); objet(f"{zone}_toits", mt, m_bat)
            print(f"{len(fa_) // 4} toits à deux pans", flush=True)

    if TL:                                                          # les murs suivent le toit (pignons compris), du pied au bord du toit ; les toits, pan par pan
        mxy, mof, mdz = d["mur_xy"], d["mur_off"], d["mur_dz"]; n_m = np.diff(mof); Nm = len(mxy); bk = np.repeat(np.arange(len(n_m)), n_m)
        mxy = gros(mxy, bk); co = np.r_[np.c_[mxy, Z(base[bk]) - pied * ex_s], np.c_[mxy, Z(base[bk]) + mdz * ex_h * GB]]; v = np.arange(Nm); suiv = v + 1; suiv[mof[1:] - 1] = mof[:-1]
        me = bpy.data.meshes.new(f"{zone}_murs"); me.from_pydata(co, [], np.c_[v, suiv, Nm + suiv, Nm + v].tolist()); me.update()
        me.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", np.ones(2 * Nm, "f4"))
        if V.get("murs_varies"):                                    # chaque maison son crépi : du blanc cassé au beige et au gris de pierre
            rm_ = np.random.default_rng(11); L3 = lambda cs_: np.array([rgb_lin(c_)[:3] for c_ in cs_])
            crepi_, pierre_ = L3(("#efe8dc", "#e8dfcf", "#e2d6c2", "#ddd5c8", "#e6dac4")), L3(("#c9bda6", "#bcb09a", "#cfc2a9", "#b7ad9d"))   # le granite et l'arkose du pays
            cm_ = crepi_[rm_.integers(0, len(crepi_), len(base))]
            if "bat_mur" in d:                                      # le matériau du cadastre : la pierre, le béton, la brique, le bois ; sinon un crépi
                bm_ = d["bat_mur"]; pr_ = (bm_ == 1) | (bm_ == 2) | d["bat_pierre"]
                cm_[pr_] = pierre_[rm_.integers(0, len(pierre_), int(pr_.sum()))]
                for k_, c_ in ((3, "#d8d5ce"), (4, "#b3705a"), (6, "#8e6a4b")): cm_[bm_ == k_] = rgb_lin(c_)[:3]
                cm_[(bm_ == 0) & d["bat_agri"]] = rgb_lin("#cdc6b8")[:3]   # une grange sans matériau connu : un bardage gris clair
            km_ = cm_[bk]
            me.attributes.new("couleur", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[np.r_[km_, km_], np.ones(2 * Nm)].astype("f4").ravel())
            if bpy.data.materials.get(f"{zone}_murs_varies"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_murs_varies"])
            m_m, bm_ = matiere(f"{zone}_murs_varies", None, 0.85); am_ = m_m.node_tree.nodes.new("ShaderNodeAttribute"); am_.attribute_name = "couleur"
            m_m.node_tree.links.new(am_.outputs["Color"], bm_.inputs["Base Color"]); objet(f"{zone}_murs", me, m_m)
        else: objet(f"{zone}_murs", me, m_bat)
        tc, tb = d["toit_co"], d["toit_bat"]; DB = 1.0 + float(V.get("debord", 0.0))   # debord : le toit dépasse un peu des murs, son ombre souligne la maison
        ct = np.c_[cen[tb] + (tc[:, :2] - cen[tb]) * GB * DB, Z(base[tb]) + tc[:, 2] * ex_h * GB]
        mt = bpy.data.meshes.new(f"{zone}_toits"); mt.from_pydata(ct, [], d["toit_tri"].tolist()); mt.update()
        rng_t = np.random.default_rng(5); tn = rng_t.random(len(base))[tb]; t0_, t1_ = np.array(rgb_lin(Zz.get("toits", "#9a5444"))[:3]), np.array(rgb_lin(Zz.get("toits_clair", "#b8705a"))[:3])
        ctoit = t0_ * (1 - tn[:, None]) + t1_ * tn[:, None]
        if V.get("toits_varies"):                                   # des tuiles plus ou moins cuites et passées, et quelques toits gris (ardoise, fibrociment)
            pt_ = np.array([rgb_lin(c_)[:3] for c_ in ("#8e4a3b", "#a0553f", "#b0654a", "#9a5d4c", "#b87458", "#86503f")]); rt_ = np.random.default_rng(12)
            kt_ = rt_.integers(0, len(pt_), len(base)); gr_ = rt_.random(len(base)) < float(V.get("toits_gris", 0.12))
            cb_ = np.where(gr_[:, None], np.array([rgb_lin(c_)[:3] for c_ in ("#6d6a68", "#7d7975")])[rt_.integers(0, 2, len(base))], pt_[kt_])
            if "bat_toit" in d:                                     # le matériau du cadastre plutôt que le hasard : tuiles, ardoise, tôle, béton
                bt_ = d["bat_toit"]; cb_ = pt_[kt_]
                for k_, c_ in ((2, "#5c6067"), (3, "#8e9599"), (4, "#a29d94")): cb_[bt_ == k_] = rgb_lin(c_)[:3]
                cb_[(bt_ == 0) & d["bat_agri"]] = rgb_lin("#8e9599")[:3]   # une grange sans matériau connu : un toit de tôle
            ctoit = cb_[tb]
        if "toit_rvb" in d and Zz.get("toits_photo", True):         # la couleur de chaque toit sur la photographie (toits_photo_part : sa part, mêlée au matériau)
            sr_ = (d["toit_rvb"][tb].astype("f4") / 255.0) ** 1.1; g_ = sr_.mean(1, keepdims=True); sr_ = np.clip(g_ + (sr_ - g_) * float(V.get("toits_sat", 1.8)), 0, 1)
            kp_ = float(V.get("toits_photo_part", 1.0)); ctoit = ctoit * (1 - kp_) + np.where(sr_ <= 0.04045, sr_ / 12.92, ((sr_ + 0.055) / 1.055) ** 2.4) * kp_
            if V.get("toits_photo_classe"):                          # la photo dit seulement si le toit est de tuiles ou gris, et sa clarté ; la teinte, la palette
                ph_ = d["toit_rvb"].astype("f4"); rouge_ = ph_[:, 0] - ph_[:, 1:].mean(1); cl_ = np.clip(ph_.mean(1) / np.median(ph_.mean(1)), 0.8, 1.2)
                tuile_ = rouge_ > float(V.get("toits_rouge", 14.0))
                if "bat_toit" in d: tuile_ = np.where(d["bat_toit"] == 1, True, np.where(np.isin(d["bat_toit"], (2, 3, 4)), False, tuile_))   # le cadastre l'emporte
                gris_ = np.array([rgb_lin(c_)[:3] for c_ in ("#5c6067", "#7a7f83", "#959a9d")])[np.clip(((ph_.mean(1) - 90) / 45).astype(int), 0, 2)]
                if "bat_toit" in d:
                    for k_, c_ in ((2, "#5c6067"), (3, "#8e9599"), (4, "#a29d94")): gris_[d["bat_toit"] == k_] = rgb_lin(c_)[:3]
                cb_ = np.where(tuile_[:, None], np.clip(pt_[kt_] * cl_[:, None] ** 2.2, 0, 1), gris_); ctoit = cb_[tb]
                print(f"toits : {int(tuile_.sum())} de tuiles, {int((~tuile_).sum())} gris (photo et cadastre)", flush=True)
        mt.attributes.new("couleur", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[ctoit, np.ones(len(tb))].astype("f4").ravel())
        if bpy.data.materials.get(f"{zone}_toits_lidar"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_toits_lidar"])
        m_t, bt = matiere(f"{zone}_toits_lidar", None, 0.75); at = m_t.node_tree.nodes.new("ShaderNodeAttribute"); at.attribute_name = "couleur"
        m_t.node_tree.links.new(at.outputs["Color"], bt.inputs["Base Color"]); objet(f"{zone}_toits", mt, m_t)
        print(f"toits LiDAR : {len(base)} bâtiments, {len(d['toit_tri'])} triangles", flush=True)

    # les arbres : un nuage de points (le centre de chaque houppier), une boule posée sur chacun par les nœuds de géométrie
    a_xy, g, ha, r = d["arb_xy"], d["arb_sol"], d["arb_h"], d["arb_r"]
    if GB > 1.0 and len(h) and len(a_xy):                          # les maisons grossies : les arbres qu'elles couvrent maintenant s'effacent
        gard = np.ones(len(a_xy), bool)
        for k in range(len(h)):
            q_ = gros(d["bat_xy"][off[k]:off[k + 1]], np.full(off[k + 1] - off[k], k)); lo_, hi_ = q_.min(0) - 1.0, q_.max(0) + 1.0
            c_ = np.nonzero(gard & np.all((a_xy >= lo_) & (a_xy <= hi_), 1))[0]
            if not c_.size: continue
            px_, py_ = a_xy[c_, 0], a_xy[c_, 1]; ins_ = np.zeros(c_.size, bool); qa, qb = q_, np.roll(q_, -1, 0)
            for (xa, ya), (xb, yb) in zip(qa, qb):                  # le point dans le polygone : les côtés croisés par un rayon vers l'est
                cr_ = (ya > py_) != (yb > py_); ins_ ^= cr_ & (px_ < xa + (py_ - ya) * (xb - xa) / np.where(yb == ya, 1e-9, yb - ya))
            gard[c_[ins_]] = False
        a_xy, g, ha, r = a_xy[gard], g[gard], ha[gard], r[gard]; d = dict({k: d[k] for k in (d.files if hasattr(d, "files") else d)}, arb_con=d["arb_con"][gard], arb_dans=d["arb_dans"][gard])
        print(f"maisons grossies ×{GB:g} : {int((~gard).sum())} arbres effacés", flush=True)
    H_ = ha * ex_h; r = r * float(V.get("houppier", 1.2))       # le houppier, un peu grossi, de 0,3 H au sommet ; le tronc dessous
    m_arb, b = matiere(f"{zone}_arbres", None, 0.9); nt = m_arb.node_tree
    oi = nt.nodes.new("ShaderNodeObjectInfo"); cr = nt.nodes.new("ShaderNodeValToRGB")   # chaque arbre un peu plus clair ou plus foncé
    cr.color_ramp.elements[0].color = rgb_lin(V.get("arbre_fonce", "#4f7f45")); cr.color_ramp.elements[1].color = rgb_lin(V.get("arbre_clair", "#86b06a"))
    nt.links.new(oi.outputs["Random"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    STY = V.get("arbres_style") == "maquette"                       # des arbres de maquette : houppiers bosselés, sapins étagés, une palette plus large
    if STY:
        def palette(cr_, couls):                                    # une rampe de couleurs, à intervalles égaux
            el_ = cr_.color_ramp.elements
            while len(el_) < len(couls): el_.new(0.5)
            for k_, c_ in enumerate(couls): el_[k_].position = k_ / (len(couls) - 1); el_[k_].color = rgb_lin(c_)
        def eclaire(nt_, b_, coul_, fort_):                         # le dessus de la forme plus clair, le dessous plus sombre : la lumière de la maquette peinte
            ge_ = nt_.nodes.new("ShaderNodeNewGeometry"); sz_ = nt_.nodes.new("ShaderNodeSeparateXYZ"); mr_ = nt_.nodes.new("ShaderNodeMapRange")
            mr_.inputs["From Min"].default_value = -0.6; mr_.inputs["From Max"].default_value = 1.0; mr_.inputs["To Min"].default_value = -fort_; mr_.inputs["To Max"].default_value = fort_
            hs_ = nt_.nodes.new("ShaderNodeHueSaturation"); ad_ = nt_.nodes.new("ShaderNodeMath"); ad_.inputs[1].default_value = 1.0
            nt_.links.new(ge_.outputs["Normal"], sz_.inputs[0]); nt_.links.new(sz_.outputs["Z"], mr_.inputs["Value"]); nt_.links.new(mr_.outputs["Result"], ad_.inputs[0])
            nt_.links.new(ad_.outputs[0], hs_.inputs["Value"]); nt_.links.new(coul_, hs_.inputs["Color"]); nt_.links.new(hs_.outputs["Color"], b_.inputs["Base Color"])
        palette(cr, ("#3c6a3a", "#52844a", "#6a9851", "#80a95a", "#97b462")); eclaire(nt, b, cr.outputs["Color"], 0.16)
    pale(m_arb, b, "INSTANCER")
    m_tr, _ = matiere(f"{zone}_troncs", "#6b5a48", 0.9)
    def semis(n, centre, echelle, forme, mat, dans=None):                     # un nuage de points ; les nœuds de géométrie posent une forme sur chacun
        me = bpy.data.meshes.new(n); me.from_pydata(centre, [], []); me.update()
        me.attributes.new("echelle", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", echelle.astype("f4").ravel()); o = objet(n, me, mat)
        me.attributes.new("dans", "FLOAT", "POINT").data.foreach_set("value", (dans if dans is not None else np.ones(len(centre))).astype("f4"))
        ng = bpy.data.node_groups.get(n) or bpy.data.node_groups.new(n, "GeometryNodeTree"); ng.nodes.clear()
        if not ng.interface.items_tree:
            ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n_in, n_out = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
        if forme == "boule" and STY:                               # un houppier bosselé : la sphère poussée le long de ses normales par un bruit
            f0 = ng.nodes.new("GeometryNodeMeshIcoSphere"); f0.inputs["Subdivisions"].default_value = 3; f0.inputs["Radius"].default_value = 1.0
            sp_ = ng.nodes.new("GeometryNodeSetPosition"); no_ = ng.nodes.new("ShaderNodeTexNoise"); no_.inputs["Scale"].default_value = 1.6; no_.inputs["Detail"].default_value = 1.0
            nr_ = ng.nodes.new("GeometryNodeInputNormal"); mm_ = ng.nodes.new("ShaderNodeMath"); mm_.operation = "MULTIPLY_ADD"; mm_.inputs[1].default_value = 0.55; mm_.inputs[2].default_value = -0.26
            vs_ = ng.nodes.new("ShaderNodeVectorMath"); vs_.operation = "SCALE"
            ng.links.new(no_.outputs["Fac"], mm_.inputs[0]); ng.links.new(nr_.outputs["Normal"], vs_.inputs[0]); ng.links.new(mm_.outputs[0], vs_.inputs["Scale"])
            ng.links.new(f0.outputs["Mesh"], sp_.inputs["Geometry"]); ng.links.new(vs_.outputs["Vector"], sp_.inputs["Offset"]); f = sp_
        elif forme == "cone" and STY:                               # un sapin : trois cônes empilés, de plus en plus étroits
            jo_ = ng.nodes.new("GeometryNodeJoinGeometry")
            for rb_, dp_, zc_ in ((1.0, 1.3, -0.35), (0.74, 1.05, 0.12), (0.48, 0.85, 0.575)):
                c0_ = ng.nodes.new("GeometryNodeMeshCone"); c0_.inputs["Vertices"].default_value = 9; c0_.inputs["Radius Top"].default_value = 0.0
                c0_.inputs["Radius Bottom"].default_value = rb_; c0_.inputs["Depth"].default_value = dp_
                tr_ = ng.nodes.new("GeometryNodeTransform"); tr_.inputs["Translation"].default_value = (0.0, 0.0, zc_)
                ng.links.new(c0_.outputs["Mesh"], tr_.inputs["Geometry"]); ng.links.new(tr_.outputs["Geometry"], jo_.inputs["Geometry"])
            f = jo_
        elif forme == "boule": f = ng.nodes.new("GeometryNodeMeshIcoSphere"); f.inputs["Subdivisions"].default_value = 2; f.inputs["Radius"].default_value = 1.0
        elif forme == "cone":
            f = ng.nodes.new("GeometryNodeMeshCone"); f.inputs["Vertices"].default_value = 10; f.inputs["Radius Top"].default_value = 0.0
            f.inputs["Radius Bottom"].default_value = 1.0; f.inputs["Depth"].default_value = 2.0
        elif forme == "cube": f = ng.nodes.new("GeometryNodeMeshCube"); f.inputs["Size"].default_value = (2.0, 2.0, 2.0)
        else: f = ng.nodes.new("GeometryNodeMeshCylinder"); f.inputs["Vertices"].default_value = 6; f.inputs["Radius"].default_value = 1.0; f.inputs["Depth"].default_value = 2.0
        sm = ng.nodes.new("GeometryNodeSetShadeSmooth"); att = ng.nodes.new("GeometryNodeInputNamedAttribute"); att.data_type = "FLOAT_VECTOR"; att.inputs["Name"].default_value = "echelle"
        iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); smat = ng.nodes.new("GeometryNodeSetMaterial"); smat.inputs["Material"].default_value = mat
        ng.links.new(f.outputs[0], sm.inputs["Geometry"]); ng.links.new(n_in.outputs[0], iop.inputs["Points"]); ng.links.new(sm.outputs["Geometry"], iop.inputs["Instance"])
        if STY and forme in ("boule", "cone"):                      # chacun tourné au hasard autour de la verticale : les bosses ne se répètent pas
            rv_ = ng.nodes.new("FunctionNodeRandomValue"); rv_.data_type = "FLOAT_VECTOR"; vi_ = [x_ for x_ in rv_.inputs if x_.enabled]
            vi_[0].default_value = (0.0, 0.0, 0.0); vi_[1].default_value = (0.0, 0.0, 6.2832)
            ng.links.new(next(x_ for x_ in rv_.outputs if x_.enabled), iop.inputs["Rotation"])
        ng.links.new(att.outputs["Attribute"], iop.inputs["Scale"]); ng.links.new(iop.outputs["Instances"], smat.inputs["Geometry"]); ng.links.new(smat.outputs["Geometry"], n_out.inputs[0])
        o.modifiers.new("formes", "NODES").node_group = ng
    con = d["arb_con"].astype(bool) if "arb_con" in d else np.zeros(len(ha), bool); da = d["arb_dans"] if "arb_dans" in d else np.ones(len(ha), "f4"); f_ = ~con
    POINTS = bool(ZONES.get(zone, {}).get("arbres_points"))         # des millions d'arbres : un nuage de points, que Cycles rend en sphères (dix fois moins de mémoire
    if POINTS:                                                      # que des objets instanciés) ; le houppier touche le sol tant que l'arbre n'est pas élancé
        rr = np.maximum(r, 0.42 * H_); zc = Z(g) + np.maximum(H_ - rr, 0.6 * rr); u_ = np.random.default_rng(2).random(len(rr))[:, None]
        cl_ = lambda a_, b_: np.array(rgb_lin(V.get(a_, b_))[:3])
        col = np.where(con[:, None], cl_("resineux_fonce", "#24492c") * (1 - u_) + cl_("resineux_clair", "#4a7a4e") * u_,
                       cl_("arbre_fonce", "#4f7f45") * (1 - u_) + cl_("arbre_clair", "#86b06a") * u_)
        col = col * (1 - (1 - da[:, None]) * float(V.get("pale", 0.55))) + np.array(rgb_lin("#f6f3ec")[:3]) * (1 - da[:, None]) * float(V.get("pale", 0.55))
        pc = bpy.data.pointclouds.new(f"{zone}_arbres"); pc.resize(len(rr)); pc.attributes["position"].data.foreach_set("vector", np.c_[a_xy, zc].astype("f4").ravel())
        (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", rr.astype("f4"))
        pc.attributes.new("couleur", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[col, np.ones(len(rr))].astype("f4").ravel())
        if bpy.data.materials.get(f"{zone}_arbres_points"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_arbres_points"])
        m_pt, b = matiere(f"{zone}_arbres_points", None, 0.9); at = m_pt.node_tree.nodes.new("ShaderNodeAttribute"); at.attribute_name = "couleur"
        m_pt.node_tree.links.new(at.outputs["Color"], b.inputs["Base Color"]); objet(f"{zone}_arbres", pc, m_pt); con = np.zeros(len(rr), bool)
    else: semis(f"{zone}_arbres", np.c_[a_xy, Z(g) + 0.65 * H_][f_], np.c_[r, r, np.maximum(0.35 * H_, 0.8 * r)][f_], "boule", m_arb, da[f_])
    if con.any():                                                   # les résineux : un cône sombre, du dixième de la hauteur à la cime
        m_res, b = matiere(f"{zone}_resineux", None, 0.9); nt = m_res.node_tree
        oi = nt.nodes.new("ShaderNodeObjectInfo"); cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = rgb_lin(V.get("resineux_fonce", "#24492c")); cr.color_ramp.elements[1].color = rgb_lin(V.get("resineux_clair", "#4a7a4e"))
        nt.links.new(oi.outputs["Random"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
        if STY: palette(cr, ("#1f4229", "#2c5934", "#3c6b45", "#4f7d57")); eclaire(nt, b, cr.outputs["Color"], 0.18)
        pale(m_res, b, "INSTANCER")
        semis(f"{zone}_resineux", np.c_[a_xy, Z(g) + 0.55 * H_][con], np.c_[0.7 * r, 0.7 * r, 0.45 * H_][con], "cone", m_res, da[con])
    ortho = bool(V.get("ortho", ZONES.get(zone, {}).get("ortho", False)))
    if CEL:                                                         # les blocs bâtis du LiDAR : un cube de 10 m (un peu élargi) par case, monté à sa hauteur
        bc = d["bat_cel"]; hb_ = bc[:, 2] * ex_h; lb_ = 5.0 * float(V.get("bati_large", 1.25))
        semis(f"{zone}_batiments", np.c_[bc[:, :2], Z(d["bat_cel_sol"]) - 2.0 + hb_ / 2], np.c_[np.full(len(bc), lb_), np.full(len(bc), lb_), hb_ / 2 + 1.0], "cube", m_bat, d["bat_cel_dans"])
    if V.get("troncs", not ortho): semis(f"{zone}_troncs", np.c_[a_xy, Z(g) + 0.2 * H_], np.c_[0.07 * r + 0.15, 0.07 * r + 0.15, 0.2 * H_ + 0.5], "tronc", m_tr)   # invisibles sur un grand cadre
    NU = f"{vd}/{zone}_nuage.npz"
    if ZONES.get(zone, {}).get("nuage") and os.path.exists(NU):    # le vrai LiDAR : chaque point de végétation et de toit, une petite sphère ; vert (plus sombre sur
        nu = np.load(NU); xy_, h_, c_, con_ = nu["xy"], nu["h"], nu["c"], nu["con"]; rng_ = np.random.default_rng(3)
        rv_ = nu["rvb"] if "rvb" in nu and ZONES[zone].get("nuage_rvb") else None
        if "toit_co" in d and len(d["toit_co"]):
            k_ = c_ != 6; xy_, h_, c_, con_ = xy_[k_], h_[k_], c_[k_], con_[k_]; rv_ = rv_[k_] if rv_ is not None else None; nu = dict(sol=nu["sol"][k_], h=h_)   # les toits sont pleins   # les conifères de CoSIA), tuile sur les toits
        cel = ((xy_[:, 0] // 4).astype("i8") * 7919 + (xy_[:, 1] // 4).astype("i8") * 104729) % 1000 / 1000.0   # un ton par carré de 4 m : chaque arbre le sien
        u_ = np.clip(0.75 * cel + 0.25 * rng_.random(len(h_)), 0, 1)[:, None]; L_ = lambda k, d_: np.array(rgb_lin(V.get(k, d_))[:3])
        col = np.where(con_[:, None], L_("resineux_fonce", "#24492c") * (1 - u_) + L_("resineux_clair", "#4a7a4e") * u_, L_("arbre_fonce", "#4f7f45") * (1 - u_) + L_("arbre_clair", "#86b06a") * u_)
        col = np.where((c_ == 3)[:, None], L_("broussaille", "#a6c27a") * (0.85 + 0.15 * u_), col); col = np.where((c_ == 4)[:, None], col * 1.12, col)
        col = np.where((c_ == 6)[:, None], np.array(rgb_lin(ZONES[zone].get("toits", "#9a5444"))[:3]) * (0.85 + 0.3 * rng_.random(len(h_)))[:, None], col)
        if rv_ is not None:                                         # la couleur de la photographie, un peu relevée (ses ombres s'ajouteraient à celles du rendu)
            sr_ = (rv_.astype("f4") / 255.0) ** 0.75 * float(V.get("rvb_gain", 1.12)); g_ = sr_.mean(1, keepdims=True); sr_ = np.clip(g_ + (sr_ - g_) * float(V.get("rvb_sat", 1.35)), 0, 1)
            col = np.where(sr_ <= 0.04045, sr_ / 12.92, ((sr_ + 0.055) / 1.055) ** 2.4)
            col = col * (0.92 + 0.16 * rng_.random(len(h_)))[:, None]
        hh_ = np.where(c_ == 6, 1.0, ex_h); zz_ = Z(nu["sol"]) + nu["h"] * hh_; ra_ = np.where(c_ == 6, 0.34, np.where(c_ == 3, 0.32, 0.42)) * float(V.get("grain", 1.0))
        pc = bpy.data.pointclouds.new(f"{zone}_nuage"); pc.resize(len(h_)); pc.attributes["position"].data.foreach_set("vector", np.c_[xy_, zz_].astype("f4").ravel())
        (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", ra_.astype("f4"))
        pc.attributes.new("couleur", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[col, np.ones(len(h_))].astype("f4").ravel())
        if bpy.data.materials.get(f"{zone}_nuage"): bpy.data.materials.remove(bpy.data.materials[f"{zone}_nuage"])
        m_nu, b = matiere(f"{zone}_nuage", None, 0.9); at = m_nu.node_tree.nodes.new("ShaderNodeAttribute"); at.attribute_name = "couleur"
        m_nu.node_tree.links.new(at.outputs["Color"], b.inputs["Base Color"]); objet(f"{zone}_nuage", pc, m_nu)
        print(f"nuage LiDAR : {len(h_):_} points".replace("_", " "), flush=True)

    # la lumière : le soleil du nord-ouest des cartes, un ciel couleur papier ; la caméra au sud, plongeante
    so = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN")); sc.collection.objects.link(so)
    so.data.energy = V.get("soleil", 3.2); so.data.color = rgb_lin(V.get("soleil_coul", "#ffffff"))[:3]; so.data.angle = np.radians(3); so.rotation_euler = (np.radians(90 - V.get("hauteur_soleil", 35)), 0, np.radians(V.get("azimut", 225)))   # 225 : du nord-ouest
    w = bpy.data.worlds.get(f"{zone}_ciel") or bpy.data.worlds.new(f"{zone}_ciel"); w.use_nodes = True; sc.world = w
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); bg.inputs["Color"].default_value = rgb_lin(V.get("ciel_coul", "#f6f3ec")); bg.inputs["Strength"].default_value = V.get("ciel", 0.75)
    if not any(x.type == "LIGHT_PATH" for x in w.node_tree.nodes):   # vu directement, le fond est le papier exact ; il n'éclaire qu'à V["ciel"]
        nt_ = w.node_tree; lp = nt_.nodes.new("ShaderNodeLightPath"); b2 = nt_.nodes.new("ShaderNodeBackground"); b2.inputs["Color"].default_value = rgb_lin("#f6f3ec")
        ms = nt_.nodes.new("ShaderNodeMixShader"); so_ = next(x for x in nt_.nodes if x.type == "OUTPUT_WORLD")
        nt_.links.new(lp.outputs["Is Camera Ray"], ms.inputs[0]); nt_.links.new(bg.outputs[0], ms.inputs[1]); nt_.links.new(b2.outputs[0], ms.inputs[2]); nt_.links.new(ms.outputs[0], so_.inputs["Surface"])
    cible = bpy.data.objects.new("cible", None); sc.collection.objects.link(cible); cible.location = (L / 2, Hh * (0.5 + V.get("nord", -0.10)), float(Z(np.median(mnt))))   # un peu au sud du milieu : pas de ciel dans le cadre
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); sc.collection.objects.link(cam); sc.camera = cam
    el, dist = np.radians(V.get("plongee", 58)), V.get("distance", 1.0) * max(L, Hh); cam.data.lens = V.get("focale", 50); cam.data.clip_end = 5 * L; cam.data.clip_start = 5
    sc.render.resolution_x, sc.render.resolution_y = V.get("px", (3000, 2000)); sc.render.film_transparent = False; ech = 0.0
    if ortho:                                                       # de biais, sans perspective : tout le cadre, à la même échelle partout ; le papier autour
        a = sc.render.resolution_x / sc.render.resolution_y; mg = float(V.get("marge", 1.03)); zc = float(Z(np.median(mnt)))
        OUEST = V.get("vue", ZONES.get(zone, {}).get("vue")) == "ouest"; Lw, Ld = (Hh, L) if OUEST else (L, Hh)   # la largeur de l'image, la profondeur de la vue
        lh, lv = Lw * mg, (Ld * np.sin(el) + float(Z(np.percentile(mnt, 99.5)) - Z(np.median(mnt))) * np.cos(el)) * mg   # ce que l'image doit montrer, en largeur et en hauteur
        monte = 0.0
        if V.get("cadre_juste") and not OUEST:                      # le cadre au plus juste : du pied du socle (ou du point le plus bas) à la cime des arbres du fond
            vv = (Hh / 2 - (np.arange(mnt.shape[0])[:, None] + 0.5) * pas) * np.sin(el) + (Z(mnt) - zc) * np.cos(el); v1 = float(vv.max()) + float(V.get("cime", 25.0)) * ex_h * np.cos(el)
            v0 = min(float(vv.min()), -Hh / 2 * np.sin(el) + (z_soc - zc) * np.cos(el)) if z_soc is not None else float(vv.min()); del vv
            lv = (v1 - v0) * mg; monte = (v1 + v0) / 2
            if V.get("vue_cadre"):                                  # une fenêtre du cadre : de son point le plus bas à son point le plus haut dans l'image, le relief
                yo0, yo1 = V["vue_cadre"]; i0, i1 = int((y1 - yo1) / pas), int(np.ceil((y1 - yo0) / pas))   # autour la prolonge : la carte, coupée droit en haut et en bas
                vv = (Hh / 2 - (np.arange(mnt.shape[0])[:, None] + 0.5) * pas) * np.sin(el) + (Z(mnt) - zc) * np.cos(el); v1, v0 = float(vv[i0:i1].max()), float(vv[i0:i1].min())
                print(f"fenêtre : le relief déborde de {float(vv[0].min()) - v1:.0f} m au-dessus et de {v0 - float(vv[-1].max()):.0f} m au-dessous (positifs : la carte continue)", flush=True)
                del vv; lv = v1 - v0; monte = (v1 + v0) / 2
        bl, hl = float(V.get("bas_libre", 0.0)), float(V.get("haut_libre", 0.0)); lv_ = lv / (1 - bl - hl)   # bas_libre, haut_libre : les parts du bas et du haut de l'image laissées au papier
        ech = max(lh, lv_ * a) if a >= 1 else max(lv_, lh / a); cam.data.type = "ORTHO"; cam.data.ortho_scale = ech
        coupe = None
        if bl and V.get("cadre_juste") and not OUEST: monte += lv / 2 - (ech / a if a >= 1 else ech) * (0.5 - hl)   # la 3D calée sous la marge du haut : le reste en bas
        if V.get("vue_cadre"): hv_ = ech / a if a >= 1 else ech; coupe = [hl, hl + lv / hv_]   # où l'image coupe la carte, en haut et en bas (part de la hauteur)
        D = 3 * max(L, Hh); cam.rotation_euler = (float(np.pi / 2 - el), 0.0, -np.pi / 2 if OUEST else 0.0); cam.data.clip_end = 3 * D
        if OUEST: cam.location = (L / 2 - D * np.cos(el) + float(V.get("decale", 0.0)) * L, Hh / 2, zc + D * np.sin(el))   # à l'ouest, regardant vers l'est
        else: cam.location = (L / 2, Hh / 2 - D * np.cos(el) + float(V.get("decale", 0.0)) * Hh + monte * np.sin(el), zc + D * np.sin(el) + monte * np.cos(el))
    else:
        cam.location = (L / 2, Hh / 2 - dist * np.cos(el), float(Z(np.median(mnt))) + dist * np.sin(el))
        t = cam.constraints.new("TRACK_TO"); t.target = cible; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
    try: sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True     # EEVEE : l'ombre portée douce et l'occlusion entre les arbres
    except AttributeError: pass
    if V.get("moteur") == "CYCLES":                                 # Cycles : les ombres et la lumière du ciel exactes, entre des millions d'arbres
        sc.render.engine = "CYCLES"; sc.cycles.samples = int(V.get("passes", 64)); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3
        try: sc.cycles.device = "GPU"
        except TypeError: pass
    try: sc.view_settings.view_transform = "Standard"              # les couleurs de la carte telles quelles (AgX les délave)
    except TypeError: pass
    sc.view_layers[0].update()                                      # la caméra, pour poser les noms sur l'image (habille)
    json.dump(dict(matrice=[list(r_) for r_ in cam.matrix_world], focale=cam.data.lens, capteur=cam.data.sensor_width, z0=z0, sol=ex_s, haut=ex_h,
                   houppier=float(V.get("houppier", 1.2)), plongee=float(V.get("plongee", 58)), ortho=ech, socle=z_soc, coupe=coupe if ortho else None), open(f"{vd}/{zone}{suf}_camera.json", "w"))
    print(f"scène « {nom} » : {len(h)} bâtiments, {len(ha)} arbres, relief ×{ex_s:g}, hauteurs ×{ex_h:g}")
    return sc


PAPIER, ENCRE, GRIS, TEXTE = "#f6f3ec", "#1c2733", "#56606a", "#0b3470"
TEXTES = {                                                         # le titre, le chapeau (les chiffres viennent de prepare), le coin de l'encart
    "vertou": dict(titre="LA SÈVRE À VERTOU", coin="bas_gauche",
                   chapeau="La Sèvre Nantaise traverse Vertou entre {z_bas} et {z_haut} m d'altitude. À moins de 100 m de l'eau, "
                           "les arbres couvrent {pres} % du sol ; plus loin, sur le plateau des champs et des serres, {loin} %."),
    "erdre_nantes": dict(titre="L'ERDRE À NANTES", coin="bas_droite",
                         chapeau="L'Erdre traverse le nord de Nantes. La ville vient jusqu'à ses rives, mais à moins de 100 m de l'eau les arbres "
                                 "couvrent encore {pres} % du sol, contre {loin} % dans les quartiers alentour."),
    "erdre_chapelle": dict(titre="L'ERDRE ENTRE LA CHAPELLE-SUR-ERDRE ET CARQUEFOU", coin="bas_droite",
                           chapeau="Au nord de Nantes, l'Erdre s'élargit en un long plan d'eau. À moins de 100 m de ses rives, les arbres couvrent {pres} % "
                                   "du sol, contre {loin} % plus loin, entre prés, champs et lotissements."),
    "sevre": dict(titre="LA SÈVRE NANTAISE", coin="bas_gauche", riviere="la Sèvre Nantaise", noms=40, long_min=500,   # les cadres et les textes des cartes à plat (zone.py) ;
                                                                                             # sur la Sèvre, tous les cours d'eau nommés de la BD TOPO, jusqu'aux ruisseaux de 500 m
                  chapeau="Née dans les collines des Deux-Sèvres, elle a fait plus de cent kilomètres quand elle arrive ici, et rejoint la Loire entre Rezé "
                          "et Nantes. À moins de 100 m de l'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin."),
    "erdre": dict(titre="L'ERDRE", coin="bas_droite", riviere="l'Erdre",
                  chapeau="Née en Anjou, elle s'étale entre Sucé et Nantes en un long plan d'eau tranquille, y reçoit le Gesvres puis le Cens, et rejoint "
                          "la Loire à Nantes. À moins de 100 m de l'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin."),
    "vernet": dict(titre="LE VERNET-LA-VARENNE", coin="bas_droite", renomme={"Le Vernet-Chaméane": "Le Vernet-la-Varenne"},   # le bourg, chef-lieu de la commune nouvelle
                   hameaux=[("Lozemond", 736944, 6485091)],
                   chapeau="Sur les hauteurs du Livradois, entre {z_bas} et {z_haut} m d'altitude : le bourg du Vernet-la-Varenne (aujourd'hui dans la commune du Vernet-Chaméane), "
                           "Sainte-Catherine et, à l'est, "
                           "Saint-Germain-l'Herm. Ici, les ruisseaux naissent, entre prés et forêts de sapins. Au bord de l'eau, les prés l'emportent : à moins de "
                           "100 m des ruisseaux, les arbres ne couvrent que {pres} % du sol, contre {loin} % plus loin."),
    "quimper": dict(titre="QUIMPER", coin="bas_droite", riviere="l'Odet", lieux=[("mont Frugy", 170688, 6789514)], sans=("nu", "coupes"),
                    chapeau="Kemper, en breton : le confluent. Au cœur de la ville, le Steïr rejoint l'Odet au pied du mont Frugy (70 m), puis l'Odet "
                            "file vers la mer entre ses rives boisées. Autour, la ville grimpe sur les collines, jusque vers {z_haut} m. À moins de 100 m "
                            "de l'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin.")}
TEXTES["odet"] = dict(titre="QUIMPER", coin="bas_gauche", riviere="l'Odet", sans=("nu", "coupes"),   # la carte A2 entière (zone.py), en 3D
                      chapeau="Kemper, en breton : le confluent. Née dans les Montagnes Noires, l'Odet reçoit le Jet aux portes de la ville, puis le Steir "
                              "en son cœur, où la marée remonte jusqu'aux quais. Son estuaire mène à la mer, à Bénodet. À moins de 100 m de l'eau, "
                              "les arbres couvrent {pres} % du sol, contre {loin} % plus loin.")
TEXTES["parc"] = dict(titre="LIVRADOIS-FOREZ", coin="haut_gauche", sans=("nu", "coupes", "route"), noms=50, long_min=6000,
                      coul_cours="#1f5fc4", coul_bourgs="#4e2f1c",                     # les rivières en bleu, comme l'eau ; les bourgs en brun : on les distingue d'un coup d'œil
                      lieux=[("Pierre-sur-Haute", 764000, 6505500)],
                      riviere="la Dore", forts=("la Dore", "l'Allier"), plans_min=3e5,
                      chapeau="Entre la plaine de l'Allier et celle de la Loire, les monts du Livradois et du Forez : des croupes de granite, de forêts et de prés, "
                              "entre {z_bas} et {z_haut} m d'altitude. 81 % de l'eau du parc rejoint l'Allier, dont la moitié par la Dore ; le reste file vers la Loire. "
                              "À moins de 100 m des cours d'eau, les arbres couvrent {pres} % du sol du parc, contre {loin} % plus loin.",
                      details="Vue de l'ouest, de biais et sans perspective : tout est à la même échelle, au 1 : {echelle} environ ; ce qui est haut remonte vers l'est. "
                              "{arbres} arbres tirés du LiDAR HD de l'IGN, un par carré de {pas} m où les houppiers couvrent le sol, à la hauteur du plus haut d'entre eux ; "
                              "en cône là où CoSIA voit des conifères ({resineux}). {blocs} blocs de 10 m que CoSIA voit bâtis, montés à la hauteur du LiDAR. "
                              "Les cours d'eau qui drainent au moins {cours_min} km² ({km} km) sont posés sur le relief, d'un bleu franc que l'ombre des versants ne ternit pas : "
                              "ils en suivent chaque pli et passent derrière les crêtes ; les arbres s'écartent de leur lit. Le sol est peint d'après CoSIA et le registre "
                              "parcellaire. Pour la lisibilité, le relief est grossi {sol} fois, les arbres et les bâtiments {haut} fois.")
TEXTES["parc"]["sources"] = ("Relief, arbres et bâtiments : IGN, LiDAR HD (RGE ALTI® là où il manque) · Cours d'eau calculés sur le relief ; noms et plans d'eau : IGN, "
                             "BD TOPO® · Occupation du sol : IGN, CoSIA · Limite du parc : PatriNat (OFB, MNHN) · Zones humides : © les contributeurs d'OpenStreetMap (ODbL) · "
                             "Communes : geo.api.gouv.fr · Rendu 3D : Blender (Cycles)")
TEXTES["sauxillanges"] = dict(TEXTES["parc"], titre="DE SAUXILLANGES À SAINT-GERMAIN-L'HERM", coin="haut_droite", noms=80, long_min=1500, riviere=None, forts=(), plans_min=2e4,
                              lieux=[], renomme={"Le Vernet-Chaméane": "Le Vernet-la-Varenne"},
                              chapeau="Au pied du Livradois, de la butte d'Usson et des coteaux de Sauxillanges jusqu'au plateau de Saint-Germain-l'Herm : des vallons "
                                      "boisés et des prés entre {z_bas} et {z_haut} m d'altitude. Dans le parc, à moins de 100 m des cours d'eau, les arbres "
                                      "couvrent {pres} % du sol, contre {loin} % plus loin.",
                              details=TEXTES["parc"]["details"].replace("Vue de l'ouest", "Vue du sud").replace("remonte vers l'est", "remonte vers le nord"))
TEXTES["vernet_zoom"] = dict(TEXTES["sauxillanges"], titre="LE VERNET-LA-VARENNE", coin="haut_gauche", noms=40, bourgs_k=1.6, long_min=600, plans_min=3e3,
                             chapeau="Le bourg et ses hameaux, sur les hauteurs du Livradois, entre {z_bas} et {z_haut} m d'altitude : des prés, des bois, "
                                     "des haies et les sources des ruisseaux. À moins de 100 m des cours d'eau, les arbres couvrent {pres} % du sol, "
                                     "contre {loin} % plus loin.",
                             details="Vue du sud, de biais et sans perspective : tout est à la même échelle, au 1 : {echelle} environ ; ce qui est haut remonte vers "
                                     "le nord. {batis} bâtiments de la BD TOPO montés à leur hauteur ; {arbres} arbres tirés du LiDAR HD de l'IGN, un par carré "
                                     "de {pas} m où les houppiers couvrent le sol, à la hauteur du plus haut d'entre eux, en cône là où CoSIA voit des conifères "
                                     "({resineux}). Les cours d'eau qui drainent au moins {cours_min} km² ({km} km) sont posés sur le relief, d'un bleu franc "
                                     "que l'ombre des versants ne ternit pas ; les arbres s'écartent de leur lit. Le sol est peint d'après CoSIA et le registre "
                                     "parcellaire. Pour la lisibilité, le relief est grossi {sol} fois, les arbres et les bâtiments {haut} fois.")
TEXTES["vernet_zoom"]["sources"] = TEXTES["parc"]["sources"].replace("Relief, arbres et bâtiments : IGN, LiDAR HD", "Relief et arbres : IGN, LiDAR HD").replace(
    "noms et plans d'eau : IGN, BD TOPO®", "bâtiments, noms, hameaux et plans d'eau : IGN, BD TOPO®")
TEXTES["lozemond"] = dict(TEXTES["vernet_zoom"], titre="LOZEMOND", coin="haut_droite", noms=20, long_min=200, plans_min=500,
                          chapeau="Au Vernet-la-Varenne, du Moulinet à Farges, avec la Borie de l'autre côté du ruisseau : le hameau de Lozemond, ses "
                                  "prés, ses haies et ses bois, entre {z_bas} et {z_haut} m d'altitude. À moins de 100 m des cours d'eau, les arbres "
                                  "couvrent {pres} % du sol, contre {loin} % plus loin.",
                          details="Vue du sud, de biais et sans perspective : tout est à la même échelle, au 1 : {echelle} environ ; ce qui est haut remonte "
                                  "vers le nord. Les arbres et les haies sont le nuage de points du LiDAR HD de l'IGN (2022), tel quel : "
                                  "{points} points, un par cube de 60 cm, chacun à sa hauteur au-dessus du sol et de la couleur de la photographie "
                                  "aérienne à sa place. Les {batis} bâtiments suivent les contours de la BD TOPO ; leur toit (deux pans, appentis ou plat), sa pente, son "
                                  "orientation et sa hauteur sont calés sur les points du LiDAR tombés sur chacun. "
                                  "Les cours d'eau qui drainent au moins {cours_min} km² ({km} km) sont calculés sur le relief LiDAR à 2 m et posés "
                                  "sur lui, d'un bleu franc ; leur lit est dégagé des branches. Le sol est la photographie aérienne de l'IGN, "
                                  "posée sur le relief. Le relief est grossi {sol} fois.")
TEXTES["lozemond"]["sources"] = TEXTES["vernet_zoom"]["sources"].replace("Relief et arbres : IGN, LiDAR HD (RGE ALTI® là où il manque)", "Relief, arbres et toits : IGN, LiDAR HD (nuage de points classé)").replace(
    "Occupation du sol : IGN, CoSIA", "Photographie aérienne : IGN, BD ORTHO® ; occupation du sol : IGN, CoSIA")
TEXTES["lozemond"]["variantes"] = {"dessin": dict(                   # le sol peint, les courbes de niveau, le socle : le titre et la légende sur la tranche
    coin="socle", sans=("nu", "coupes", "route", "parc"),
    details="Vue du sud, de biais et sans perspective : tout est à la même échelle, au 1 : {echelle} environ ; ce qui est haut remonte vers le nord. "
            "Le relief est grossi {sol} fois et coupé net au sud : la tranche montre son profil, de la gorge du Cé au plateau. Les courbes de niveau "
            "sont tracées tous les 5 m, plus fortes tous les 25 m. Les arbres et les haies sont le nuage de points du LiDAR HD de l'IGN (2022), tel quel : "
            "{points} points, un par cube de 60 cm, chacun à sa hauteur au-dessus du sol. Les {batis} bâtiments suivent les contours de la BD TOPO ; "
            "la forme, la pente et la hauteur de leur toit sont calées sur les points du LiDAR. Les cours d'eau qui drainent au moins {cours_min} km² "
            "({km} km) sont calculés sur le relief. Le sol est peint d'après CoSIA et le registre parcellaire.",
    sources=TEXTES["lozemond"]["sources"].replace("Photographie aérienne : IGN, BD ORTHO® ; occupation du sol : IGN, CoSIA", "Occupation du sol : IGN, CoSIA")
                                         .replace("Limite du parc : PatriNat (OFB, MNHN) · ", "").replace("Communes : geo.api.gouv.fr · ", ""))}
TEXTES["lozemond"]["variantes"]["mixte"] = dict(TEXTES["lozemond"]["variantes"]["dessin"], coul_cours="#0b4aa6",
    leg_riviere="Le Cé et les étangs",
    details=TEXTES["lozemond"]["variantes"]["dessin"]["details"].replace(" Les cours d'eau qui drainent au moins {cours_min} km² ({km} km) sont calculés sur le relief.",
            " Le Cé et les ruisseaux qui drainent au moins {cours_min} km² ({km} km), calculés sur le relief, sont peints au fond de leur vallon, "
            "de la couleur des étangs ; là où les arbres les cachent, ils se devinent en transparence.").replace("Le sol est peint d'après CoSIA et le registre parcellaire.", "Le sol est peint d'après CoSIA et le registre parcellaire, "
            "en transparence sur la photographie aérienne de l'IGN (30 cm)."),
    sources=TEXTES["lozemond"]["variantes"]["dessin"]["sources"].replace("Occupation du sol : IGN, CoSIA", "Photographie aérienne : IGN, BD ORTHO® ; occupation du sol : IGN, CoSIA"))
TEXTES["lozemond"]["variantes"]["pale"] = dict(sans=("nu", "coupes", "route", "parc"),
    details=TEXTES["lozemond"]["details"].replace(" et de la couleur de la photographie aérienne à sa place", "")
            .replace("Les cours d'eau qui drainent au moins {cours_min} km² ({km} km) sont calculés sur le relief LiDAR à 2 m et posés sur lui, d'un bleu franc ; "
                     "leur lit est dégagé des branches. Le sol est la photographie aérienne de l'IGN, posée sur le relief.",
                     "Le sol est la carte à plat, peinte d'après CoSIA et le registre parcellaire ; les ruisseaux n'y sont pas tracés, le Cé est seulement nommé."),
    sources=TEXTES["lozemond"]["variantes"]["dessin"]["sources"].replace("Cours d'eau calculés sur le relief ; ", ""))
TEXTES["lozemond"]["variantes"]["maquette"] = dict(TEXTES["lozemond"]["variantes"]["pale"],
    details=TEXTES["lozemond"]["variantes"]["pale"]["details"].replace(
        "Les arbres et les haies sont le nuage de points du LiDAR HD de l'IGN (2022), tel quel : {points} points, un par cube de 60 cm, chacun à sa hauteur au-dessus du sol.",
        "Les {arbres} arbres sont posés un par houppier repéré dans le LiDAR HD de l'IGN (2022), à sa hauteur, en cône là où CoSIA voit des conifères.")
        .replace("sont calés sur les points du LiDAR tombés sur chacun.", "sont calés sur les points du LiDAR tombés sur chacun ; pour qu'on les voie, ils sont grossis 1,5 fois."),
    sources=TEXTES["lozemond"]["variantes"]["pale"]["sources"].replace(" (nuage de points classé)", ""))
TEXTES["lozemond_grand"] = dict(TEXTES["lozemond"], variantes={}, coin="socle", noms_max=1, coul_cours="#0b4aa6", leg_riviere="Le Cé et les étangs", sans=("nu", "coupes", "route", "parc"),
    hameaux=[("le Moulinet", 736526, 6484781)],                    # un lieu-dit d'OpenStreetMap, au bord du Cé, que la BD TOPO ne nomme pas
    chapeau="Au Vernet-la-Varenne, du plan d'eau des Sagnes à Torsiac et de Pierre Grosse à Sainte-Catherine : le Cé dans sa vallée, ses ruisseaux, le hameau de Lozemond, "
            "ses prés, ses haies et ses bois, entre {z_bas} et {z_haut} m d'altitude. À moins de 100 m des cours d'eau, les arbres couvrent {pres} % du sol, contre {loin} % plus loin.",
    details="Vue du sud, de biais et sans perspective : tout est à la même échelle, au 1 : {echelle} environ ; ce qui est haut remonte vers le nord. "
            "Les {arbres} arbres sont posés un par houppier repéré dans le LiDAR HD de l'IGN (2022), à sa hauteur, en cône là où CoSIA voit des conifères. "
            "Les {batis} bâtiments suivent les contours de la BD TOPO ; leur toit (deux pans, appentis ou plat), sa pente, son orientation et sa hauteur sont "
            "calés sur les points du LiDAR tombés sur chacun ; pour qu'on les voie, ils sont grossis 1,5 fois. Le Cé et les ruisseaux qui drainent au moins "
            "{cours_min} km² ({km} km), calculés sur le relief, sont peints au fond de leur vallon, du bleu des étangs ; là où les arbres les cachent, ils se "
            "devinent en transparence. Le sol est peint d'après CoSIA et le registre parcellaire ; les courbes de niveau sont tracées tous les 5 m, plus fortes tous les 25 m. Le relief est grossi {sol} fois et coupé net au sud : la tranche montre son profil, "
            "de la vallée du Cé aux plateaux.",
    sources=TEXTES["lozemond"]["variantes"]["dessin"]["sources"])
TEXTES["lozemond_large"] = dict(TEXTES["lozemond_grand"], encart_dessous=True, noms_ou={"le Cé": (736900, 6485430)},   # le Cé nommé près de l'étang de la Borie hameaux=TEXTES["lozemond_grand"]["hameaux"] + [("Sainte-Catherine", 737096, 6483568), ("le Sapt", 738884, 6484801), ("Bellevue", 739707, 6485232)],
    details=TEXTES["lozemond_grand"]["details"].replace(" Le relief est grossi {sol} fois et coupé net au sud : la tranche montre son profil, de la vallée du Cé aux plateaux.", " Le relief est grossi {sol} fois."),
    chapeau=TEXTES["lozemond_grand"]["chapeau"].replace("du plan d'eau des Sagnes à Torsiac et de Pierre Grosse à Sainte-Catherine", "du plan d'eau des Sagnes à Bellevue, au-dessus du Sapt, et de Pierre Grosse à Sainte-Catherine"))
SOURCES = ("Relief et arbres : IGN, LiDAR HD · Bâtiments, cours d'eau et plans d'eau : IGN, BD TOPO® · Occupation du sol : IGN, CoSIA · "
           "Zones humides : © les contributeurs d'OpenStreetMap (ODbL) · Communes : geo.api.gouv.fr · Rendu 3D : Blender (EEVEE)")


def habille(zone):                                                 # le rendu (brut, ou agrandi par super-résolution) avec son encart, ses noms et le nord
    import glob
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.patheffects as pe
    from matplotlib.font_manager import FontProperties
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Circle, FancyArrow, Rectangle
    from matplotlib.textpath import TextPath
    from PIL import Image
    import shapely
    from shapely.geometry import box, shape
    from shapely.ops import polylabel
    from pyproj import Transformer
    Image.MAX_IMAGE_PIXELS = None; t0 = time.time()
    suf = variante(zone, os.environ.get("VARIANTE"))                # VARIANTE=dessin : ses réglages, son rendu, sa caméra
    FEUILLE = os.environ.get("FEUILLE", "A1"); vd = VD(zone); Zz = ZONES.get(zone, {})   # FEUILLE=A3 : la même mise en page, ses textes grossis d'un quart
    brut = os.environ.get("BRUT") or sorted(glob.glob(f"out/france/super_resolution/{zone}{suf}_3d_{FEUILLE}_brut_*.png"))[-1]
    im = Image.open(brut).convert("RGB")
    if Zz.get("retouche"):                                          # la retouche, comme en photo : le contraste local (un masque flou de grand rayon, léger), puis la netteté
        from PIL import ImageFilter
        r_, k1, k2 = Zz["retouche"]; s_ = im.size[0] / 4961
        im = im.filter(ImageFilter.UnsharpMask(radius=r_ * s_, percent=k1, threshold=2)).filter(ImageFilter.UnsharpMask(radius=1.2 * s_, percent=k2, threshold=3))
    W, H = im.size; pw = {"A1": 841, "A2": 594, "A3": 420}[FEUILLE] if W > H else {"A1": 594, "A2": 420, "A3": 297}[FEUILLE]   # à l'italienne ou à la française
    DPI_F = W / (pw / 25.4); DPI = W / ((841 if W > H else 594) / 25.4) * (1.25 if FEUILLE == "A3" else 1.0)   # DPI_F : sur la feuille ; DPI : la mise en page de l'A1
    MM = DPI / 25.4; PT = DPI / 72
    cam = json.load(open(f"{vd}/{zone}{suf}_camera.json")); ch = json.load(open(f"{vd}/{zone}_chiffres.json")); d = donnees(vd, zone)
    fj_ = f"{vd}/{zone}_fond{Zz.get('texture', '')}.json"; LEG_SOL = json.load(open(fj_ if os.path.exists(fj_) else f"{vd}/{zone}_fond.json")).get("legende")   # la légende du sol telle que la texture l'a peinte (zone.py, FOND)
    x0, y0, x1, y1 = d["bbox"]; Lx, Ly = x1 - x0, y1 - y0; mnt, pas = d["mnt"], float(d["pas"])
    Mi = np.linalg.inv(np.array(cam["matrice"])); k_ = cam["focale"] / cam["capteur"] * max(W, H)

    def page(x, y, dz=0.0):                                        # Lambert-93 -> pixels de l'image, comme la caméra de Blender (capteur sur le grand côté)
        x, y = np.asarray(x, "f8") - x0, np.asarray(y, "f8") - y0
        i = np.clip(((Ly - y) / pas).astype(int), 0, mnt.shape[0] - 1); j = np.clip((x / pas).astype(int), 0, mnt.shape[1] - 1)
        q = np.c_[x, y, (mnt[i, j] - cam["z0"]) * cam["sol"] + dz, np.ones(x.size)] @ Mi.T; z = -q[:, 2]
        if cam.get("ortho"): return W / 2 + q[:, 0] / cam["ortho"] * max(W, H), H / 2 - q[:, 1] / cam["ortho"] * max(W, H)
        return W / 2 + k_ * q[:, 0] / z, H / 2 - k_ * q[:, 1] / z
    police = lambda st: FontProperties(fname=f"data/france/polices/avenir_{st}.ttf")
    def large(s_, st, t): return TextPath((0, 0), s_, size=t, prop=police(st)).get_extents().width * PT   # en pixels
    def coupe(texte, st, t, lg):                                    # les lignes d'un paragraphe de largeur lg (pixels)
        out, l_ = [], ""
        for m_ in texte.split(" "):                                   # les espaces insécables restent dans le mot
            if l_ and large(l_ + " " + m_, st, t) > lg: out.append(l_); l_ = m_
            else: l_ = (l_ + " " + m_).strip()
        return out + [l_]

    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    ax.imshow(np.asarray(im), extent=(0, W, H, 0), interpolation="none", zorder=0)
    halo = lambda t, f=0.28: [pe.withStroke(linewidth=f * t + 1.6, foreground=PAPIER, alpha=0.92)]
    pris = []                                                       # ce qui est déjà posé (polygones en pixels) : rien ne s'y superpose

    # les cours d'eau de la carte à plat (zone.py, FOND) : tracés par-dessus l'image, comme les noms, sinon les arbres les cachent ; derrière une crête, rien
    n_cours = 0; SANS_TRACES = os.environ.get("COURS") == "0" or Zz.get("traces") is False; fc_ = "" if SANS_TRACES else f"{vd}/{zone}_fond_cours.npz"; V3 = False   # COURS=0 : les noms des rivières, sans leurs tracés (la Sèvre A2)
    if os.path.exists(fc_) and Zz.get("cours_style") == "trait":   # tracés par-dessus la vue : des lignes continues de la source à l'aval, lissées, de plus en plus larges
        st_ = max(1, int(np.ceil(np.sqrt(mnt.size / 4e6)))); gi, gj = np.mgrid[0:mnt.shape[0]:st_, 0:mnt.shape[1]:st_]
        gv = page(x0 + (gj.ravel() + 0.5) * pas, y1 - (gi.ravel() + 0.5) * pas)[1].reshape(gi.shape); vmin = np.minimum.accumulate(gv[::-1], 0)[::-1]; del gv
        from scipy.ndimage import binary_closing, binary_opening
        LIGNES, PLANS = lignes_eau(zone, (x0, y0, x1, y1)); chaines = LIGNES
        couvert = None
        if Zz.get("sursol") and os.path.exists(Zz["sursol"]):       # sous les arbres : le couvert le plus haut à moins de 6 m (le lit est dégagé de 3 m)
            from scipy.ndimage import maximum_filter
            couvert = maximum_filter(np.asarray(np.load(Zz["sursol"], mmap_mode="r"), "f4") / 5, int(round(12 / pas)) | 1) >= 4.0
        if Zz.get("cours_coul") == "etangs":                        # la couleur des étangs tels que le rendu les montre (la médiane de leurs pixels)
            ec_ = []
            for g_ in getattr(PLANS.buffer(-3.0), "geoms", [PLANS.buffer(-3.0)]):
                if g_.is_empty: continue
                bx_ = g_.bounds; gx_, gy_ = np.meshgrid(np.arange(bx_[0], bx_[2], 1.0), np.arange(bx_[1], bx_[3], 1.0)); m_ = shapely.contains_xy(g_, gx_.ravel(), gy_.ravel())
                uu_, vv_ = page(gx_.ravel()[m_], gy_.ravel()[m_]); ok__ = (uu_ >= 0) & (uu_ < W) & (vv_ >= 0) & (vv_ < H)
                ec_.append(np.asarray(im)[vv_[ok__].astype(int), uu_[ok__].astype(int)])
            ec_ = np.concatenate(ec_).astype("f4") if ec_ and sum(map(len, ec_)) else np.array([[94, 153, 217]], "f4")
            bl_ = ec_[:, 2] - ec_[:, :2].max(1)                     # l'eau franche : les pixels les plus bleus (pas les rives ombrées ni les branches)
            COUL_EAU = np.median(ec_[bl_ >= np.percentile(bl_, 60)], 0) / 255
            print(f"la couleur des étangs : #{''.join(f'{int(round(255 * c)):02x}' for c in COUL_EAU)}", flush=True)
        sg, kk, al, fo = [], [], [], []
        MQ_ = brut.replace("_brut_", "_masque_eau_"); V3 = bool(Zz.get("cours_3d")) and os.path.exists(MQ_)   # l'eau peinte sur le relief : ici, seulement son voile
        if V3:
            from PIL import ImageDraw
            from scipy.ndimage import gaussian_filter, maximum_filter as mf_
            voile = Image.new("L", (W, H), 0); dv = ImageDraw.Draw(voile); n_v = 0
        for P_, v_, fort_ in sorted(LIGNES, key=lambda l_: l_[2]):
            u_, w_ = page(P_[:, 0], P_[:, 1], 1.0); i_ = np.clip(((y1 - P_[:, 1]) / pas / st_).astype(int), 0, vmin.shape[0] - 1)
            vu_ = w_ <= vmin[i_, np.clip(((P_[:, 0] - x0) / pas / st_).astype(int), 0, vmin.shape[1] - 1)] + 1.0 * MM   # derrière une crête : rien
            pp_ = max(1, len(P_) - 1) / max(np.hypot(*np.diff(P_, axis=0).T).sum(), 1e-6)   # points par mètre
            if len(vu_) > 2:                                        # un trou de moins de 120 m (un éperon devant) se bouche ; un bout vu de moins de 25 m tombe
                vu_ = binary_closing(vu_, np.ones(max(3, int(120 * pp_)) | 1, bool), border_value=1) & vu_.any()
                vu_ = binary_opening(vu_, np.ones(max(3, int(25 * pp_)) | 1, bool)) | (vu_ & (len(vu_) < 25 * pp_))
            dedans_ = ~shapely.contains_xy(PLANS, P_[:, 0], P_[:, 1])
            if V3:                                                  # l'empreinte de l'eau sur l'image (ses deux rives projetées), là où aucune crête ne la cache
                t_ = np.gradient(P_, axis=0); t_ /= np.maximum(np.linalg.norm(t_, axis=1, keepdims=True), 1e-9); n_ = np.c_[-t_[:, 1], t_[:, 0]]
                hw_ = largeur_eau(v_, fort_)[:, None] / 2; ug, vg = page(*(P_ + n_ * hw_).T, 0.3); ud, vd_ = page(*(P_ - n_ * hw_).T, 0.3)
                ok_ = vu_.astype(bool) & dedans_; lv_ = int(round(255 * (float(Zz.get("cours_cache", 0.5)) if fort_ else Zz.get("cours_discrets_alpha", (0.65, 0.3))[1])))
                for k in np.flatnonzero(ok_[:-1] & ok_[1:]): dv.polygon([(ug[k], vg[k]), (ug[k + 1], vg[k + 1]), (ud[k + 1], vd_[k + 1]), (ud[k], vd_[k])], fill=lv_); n_v += 1
                continue
            if Zz.get("cours_coul") == "etangs":                    # la rivière entière : pleine là où on la voit, en transparence là où les arbres ou une crête la cachent
                cache_ = ~vu_.astype(bool)
                if couvert is not None:
                    cache_ |= couvert[np.clip(((y1 - P_[:, 1]) / pas).astype(int), 0, couvert.shape[0] - 1), np.clip(((P_[:, 0] - x0) / pas).astype(int), 0, couvert.shape[1] - 1)]
                n_l = max(1, int(30 * pp_)); a_ = np.convolve(np.pad(cache_.astype("f4"), n_l, mode="edge"), np.ones(2 * n_l + 1) / (2 * n_l + 1), "valid")   # adouci sur 30 m
                a0_, a1_ = (1.0, float(Zz.get("cours_cache", 0.5))) if fort_ else Zz.get("cours_discrets_alpha", (0.65, 0.3))   # les ruisseaux : discrets, et plus
                a_ = a0_ - (a0_ - a1_) * np.clip(a_ * 1.4, 0, 1)    # encore sous les arbres ; derrière une crête, rien (leur trait passerait sur la crête)
                k_ = dedans_[:-1] & dedans_[1:] & ((vu_[:-1] & vu_[1:]) if not fort_ else True); al.append(((a_[:-1] + a_[1:]) / 2)[k_]); fo.append(np.full(int(k_.sum()), fort_))
            else:
                vu_ &= dedans_; k_ = vu_[:-1] & vu_[1:]
            sg.append(np.stack([np.c_[u_[:-1], w_[:-1]], np.c_[u_[1:], w_[1:]]], 1)[k_]); kk.append(((v_[:-1] + v_[1:]) / 2)[k_])
        if V3:                                                      # le voile : seulement où l'eau n'est pas déjà visible dans le rendu (sous les arbres)
            vis_ = mf_(np.asarray(Image.open(MQ_).convert("L").resize((W, H)), "f4") / 255, 5)
            a_v = gaussian_filter(np.asarray(voile, "f4") / 255, 0.8) * np.clip(1 - 1.5 * vis_, 0, 1); del voile, vis_
            ax.imshow(np.dstack([np.broadcast_to(COUL_EAU, (H, W, 3)), a_v]).astype("f4"), extent=(0, W, H, 0), interpolation="none", zorder=0.5)
            n_cours = n_v; print(f"cours d'eau : peints sur le relief ; {len(LIGNES)} lignes, voile sur {n_v:_} segments, {100 * float((a_v > 0.05).mean()):.2f} % de l'image".replace("_", " "), flush=True)
    if os.path.exists(fc_) and Zz.get("cours_style") == "trait" and not V3:
        sg, kk = np.concatenate(sg), np.concatenate(kk); al = np.concatenate(al) if al else np.ones(len(kk)); fo = np.concatenate(fo) if fo else np.ones(len(kk), bool)
        lk = np.clip(np.log10(kk / float(Zz.get("cours_min", 0.01))) / 3.0, 0, 1)   # de la source (0) à 1 000 fois plus d'eau (1)
        lw_ = (0.6 + 3.4 * lk ** 1.3) * DPI_F / DPI                 # de 0,6 à 4 pt sur la feuille
        c0_, c1_ = (np.array([int(h_[k:k + 2], 16) / 255 for k in (1, 3, 5)]) for h_ in Zz.get("cours_bleus_trait", ("#3f8ad8", "#0a3f94")))
        coul_ = c0_ * (1 - lk[:, None]) + c1_ * lk[:, None]
        if Zz.get("cours_coul") == "etangs":                        # une seule rivière, d'une seule eau : la couleur des étangs, à peine plus large vers l'aval
            lw_ = np.where(fo, np.clip(2.2 + 1.4 * np.log10(np.maximum(kk, 0.1) / 0.5) / np.log10(20), 2.0, 3.6), 0.8 + 1.2 * lk) * DPI_F / DPI   # les ruisseaux de 0,8 à 2 pt
            coul_ = np.tile(COUL_EAU, (len(kk), 1))
        o_ = np.argsort(lw_); o_ = np.r_[o_[~fo[o_]], o_[fo[o_]]]  # les ruisseaux dessous, la rivière par-dessus
        pap_ = np.array([int(PAPIER[k:k + 2], 16) / 255 for k in (1, 3, 5)]); of_ = o_[fo[o_]]
        ax.add_collection(LineCollection(sg[of_], colors=np.c_[np.tile(pap_, (len(of_), 1)), 0.6 * al[of_]],
                                         linewidths=lw_[of_] + 0.9 * DPI_F / DPI, capstyle="round", joinstyle="round", zorder=4))   # un liseré clair, fin, sur la rivière seule
        ax.add_collection(LineCollection(sg[o_], colors=np.c_[coul_[o_], al[o_]], linewidths=lw_[o_], capstyle="round", joinstyle="round", zorder=4.1))
        n_cours = len(sg); print(f"cours d'eau : {len(chaines)} lignes, {n_cours:_} segments lissés tracés".replace("_", " "), flush=True)
    elif os.path.exists(fc_) and Zz.get("cours") != "texture" and Zz.get("cours_style") != "trait":   # cours="texture" : déjà peints sur le relief (prepare_parc)
        cc = np.load(fc_); A_, B_ = cc["a"] + cc["origine"], cc["b"] + cc["origine"]
        st_ = max(1, int(np.ceil(np.sqrt(mnt.size / 4e6)))); gi, gj = np.mgrid[0:mnt.shape[0]:st_, 0:mnt.shape[1]:st_]
        gv = page(x0 + (gj.ravel() + 0.5) * pas, y1 - (gi.ravel() + 0.5) * pas)[1].reshape(gi.shape)
        vmin = np.minimum.accumulate(gv[::-1], 0)[::-1]; del gv         # le plus haut point de l'image vu au sud de chaque maille : ce qui est plus bas est caché
        def vu(P_):
            u_, v_ = page(P_[:, 0], P_[:, 1], 1.0); i_ = np.clip(((y1 - P_[:, 1]) / pas / st_).astype(int), 0, vmin.shape[0] - 1)
            return u_, v_, v_ <= vmin[i_, np.clip(((P_[:, 0] - x0) / pas / st_).astype(int), 0, vmin.shape[1] - 1)] + 0.5 * MM
        ua, va, oka = vu(A_); ub, vb, okb = vu(B_)
        from scipy.ndimage import uniform_filter                    # l'eau déjà visible dans l'image (une rivière large, à découvert, même pâlie) : pas de trait dessus
        px_ = np.asarray(im).astype("i2"); e_ = ((px_[..., 2] > px_[..., 0] + 18) & (px_[..., 2] >= px_[..., 1] - 3) & (px_[..., 2] > 150) & (px_[..., 0] > 90))   # bleu clair : pas les hachures des zones humides
        e_ = (e_ | ((px_[..., 2] > px_[..., 0] + 90) & (10 * px_[..., 1] < 6 * px_[..., 2]) & (px_[..., 2] > 120))).astype("f4"); del px_   # ou le bleu des rivières (mer_bleue), plus pur que leurs hachures
        um, vm = np.clip((ua + ub) / 2, 0, W - 1).astype(int), np.clip((va + vb) / 2, 0, H - 1).astype(int); km_ = cc["km2"]
        eau_vue = (uniform_filter(e_, 9)[vm, um] >= 0.25) & (km_ >= 20)   # les ruisseaux (moins de 20 km²), toujours tracés : leur lit ne se voit pas à cette échelle
        eau_vue |= (uniform_filter(e_, int(np.ceil(120 / (Lx / W))) | 1)[vm, um] >= 0.2) & (km_ >= 100); del e_   # une rivière élargie : le calcul longe parfois sa berge
        ka, kb = cc["a"].view("u8").ravel(), cc["b"].view("u8").ravel(); n_ = ka.size; o_ = np.argsort(ka); q_ = np.clip(np.searchsorted(ka[o_], kb), 0, n_ - 1)
        aval = np.where(ka[o_][q_] == kb, o_[q_], np.arange(n_)); amont = np.arange(n_); o_ = np.argsort(cc["km2"], kind="stable"); amont[aval[o_]] = o_   # l'affluent principal
        amont[aval == np.arange(n_)] = np.arange(n_)[aval == np.arange(n_)]
        SURF = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{Zz.get('hydro', 'data/nm')}/surfaces_hydro.geojson"))["features"]
                                    if f["geometry"]]).intersection(box(x0 - 100, y0 - 100, x1 + 100, y1 + 100))
        mx_, my_ = (A_[:, 0] + B_[:, 0]) / 2, (A_[:, 1] + B_[:, 1]) / 2
        dans_lit = shapely.contains_xy(SURF.buffer(20), mx_, my_)      # un filet du relief dans un plan d'eau ou le long de sa rive : rien
        hors_lit = ~shapely.contains_xy(SURF.buffer(30), mx_, my_)     # un fleuve (plus de 1 000 km²) seulement dans son lit : pas de raccourci par la plaine
        TR_ = [shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{Zz.get('hydro', 'data/nm')}/troncons_hydro.geojson"))["features"] if f["geometry"]]
        TR_ = shapely.STRtree([g for g in TR_ if g.intersects(box(x0 - 200, y0 - 200, x1 + 200, y1 + 200))]); gros = np.flatnonzero(km_ >= 20)
        sur_tr = np.zeros(km_.size, bool); sur_tr[gros[np.unique(TR_.query(shapely.points(mx_[gros], my_[gros]), predicate="dwithin", distance=40)[0])]] = True
        sc_ = (eau_vue | ((km_ >= 20) & ~sur_tr) | ((km_ >= 1000) & hors_lit) | ((km_ < 20) & dans_lit)).astype("f4")   # une rivière (plus de 20 km²) : pas sur l'eau déjà visible, et à moins de
        for _ in range(300): sc_ = (sc_ + sc_[aval] + sc_[amont]) / 3  # 40 m de son tracé de la BD TOPO (pas le long d'une berge, ni en travers d'un marais) ; décidé
        ok = oka & okb & (sc_ < 0.4)                                   # par tronçon : ni pointillés sous les ponts, ni bouts de trait entre deux biefs
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components         # ce qui reste en morceaux de moins de 400 m, isolés dans un marais : rien
        k_ = np.flatnonzero(ok & ok[aval] & (aval != np.arange(n_))); _, lab_ = connected_components(coo_matrix((np.ones(k_.size), (k_, aval[k_])), shape=(n_, n_)), directed=False)
        ok &= np.bincount(lab_, weights=np.hypot(*(B_ - A_).T) * ok)[lab_] >= 400
        ue, _ = page(np.array([x0, x1]), np.array([(y0 + y1) / 2] * 2)); k_l = abs(ue[1] - ue[0]) / DPI_F * 25.4 / float(cc["carte_mm"])   # pt de la carte -> pt de la feuille
        sg = np.stack([np.c_[ua, va], np.c_[ub, vb]], 1)[ok]; lw_ = np.clip(cc["lw"][ok] * k_l, 0.75, 2.4) * DPI_F / DPI; o_ = np.argsort(lw_)   # de 0,75 à 2,4 pt sur la feuille
        ax.add_collection(LineCollection(sg[o_], colors=PAPIER, linewidths=lw_[o_] + 1.1, alpha=0.75, capstyle="round", joinstyle="round", zorder=4))
        ax.add_collection(LineCollection(sg[o_], colors=cc["coul"][ok][o_], linewidths=lw_[o_], capstyle="round", joinstyle="round", zorder=4.1))
        n_cours = int(ok.sum()); print(f"cours d'eau : {n_cours:_} segments tracés ; {100 * (1 - float((oka & okb).mean())):.1f} % cachés derrière une crête, {100 * float(eau_vue.mean()):.1f} % sur de l'eau déjà visible, {100 * float(((km_ >= 20) & ~sur_tr).mean()):.1f} % loin du tracé de la BD TOPO ; traits ×{k_l:.2f}".replace("_", " "), flush=True)

    # l'encart : titre, chapeau, détails, légende, sources
    T = TEXTES[zone]; Lg, pad = 178 * MM, 9 * MM; li = Lg - 2 * pad
    chap = T["chapeau"].format(z_bas=round(ch["z_bas"]), z_haut=round(ch["z_haut"]), pres=round(100 * ch["couvert_pres"]), loin=round(100 * ch["couvert_loin"]))
    fr_ = lambda v: f"{v:g}".replace(".", ",")                     # 2,5 et non 2.5
    ent = lambda v: f"{v:,}".replace(",", " "); km = lambda v: f"{v / 1000:.1f}".replace(".0", "").replace(".", ",")
    vue = ("Vue du sud, de biais et sans perspective : tout est à la même échelle, ce qui est haut remonte vers le nord." if cam.get("ortho") else "Vue du sud, en plongée.")
    bassin = " Hors du bassin de la rivière, la vue pâlit, comme la carte." if os.path.exists(f"{vd}/{zone}_fond_bassin.png") else ""
    n_con = int(d["arb_con"].sum()) if "arb_con" in d else 0
    rpg_ = (", et le registre parcellaire pour les prairies, les cultures" + (" et les vignes" if any(l_[0] == "vignes" for l_ in LEG_SOL or []) else "")) \
        if os.path.exists(f"{Zz.get('hydro', 'data/nm')}/rpg.geojson") else ""
    rpg_ = rpg_.replace("prairies, les cultures", "prairies et les cultures") if "vignes" not in rpg_ else rpg_
    cours_ = " Les cours d'eau de la carte à plat sont tracés par-dessus la vue, sauf derrière les crêtes." if n_cours else ""
    det = (f"{vue} {ent(len(d['bat_h']))} bâtiments de la BD TOPO montés à leur hauteur, {ent(len(d['arb_h']))} arbres tirés du LiDAR, "
           f"un par houppier{f', en cône là où CoSIA voit des conifères ({ent(n_con)})' if n_con else ''}. Le sol est peint d'après CoSIA, l'occupation du sol de l'IGN{rpg_}.{cours_} Pour la lisibilité, le relief est grossi {fr_(cam['sol'])} fois, les bâtiments et les arbres {fr_(cam['haut'])} fois, "
           f"les houppiers élargis d'un cinquième. Le cadre fait {km(Lx)} × {km(Ly)} km.{bassin}")
    if T.get("details"):                                            # un grand cadre et son LiDAR à 5 m (prepare_parc) : son propre texte
        e_ = cam["ortho"] / (pw * max(W, H) / W / 1000)              # l'échelle sur la feuille (son grand côté)
        det = T["details"].format(echelle=ent(int(round(e_, -3 if e_ >= 10000 else -2))), arbres=ent(len(d["arb_h"])), pas=f"{Zz['arbres_pas']:g}", resineux=ent(n_con), blocs=ent(len(d["bat_cel"])), batis=ent(len(d["bat_h"])),
                                  points=ent(len(np.load(f"{vd}/{zone}_nuage.npz")["h"])) if os.path.exists(f"{vd}/{zone}_nuage.npz") else "0",
                                  cours_min=fr_(Zz.get("cours_min", 1.0)), km=ent(int(round(ch["km_cours"], -2))) if ch["km_cours"] >= 100 else fr_(round(ch["km_cours"], 1)), sol=fr_(cam["sol"]), haut=fr_(cam["haut"]))
    if suf:                                                         # une variante : les nombres et leurs unités ne se séparent pas en fin de ligne
        ins = lambda t_: re.sub(r"(\d) (?=(\d{3}|%|m\b|km|1 :))", "\\1\u00a0", t_).replace("1 : ", "1\u00a0:\u00a0")
        chap, det = ins(chap), ins(det)
    SOLA = Zz.get("arbres") == "sol"                               # les arbres d'après CoSIA, les bâtiments élargis : la carte entière de Quimper
    if SOLA: det = (det.replace("montés à leur hauteur, ", f"montés à leur hauteur et élargis de {Zz.get('bati_marge', 0):g} m, ")
                    .replace(" arbres tirés du LiDAR, un par houppier", f" arbres posés d'après CoSIA, un par carré de bois d'environ {round(Zz.get('arbres_pas', 40), -1):g} m")
                    .replace(" fois, les houppiers élargis d'un cinquième.", " fois."))
    BLOCS = [(coupe(T["titre"], "demi", 40, li), "demi", 40, ENCRE, 1.08), (coupe(chap, "regular", 15.5, li), "regular", 15.5, ENCRE, 1.32),
             (coupe(det, "regular", 10.5, li), "regular", 10.5, GRIS, 1.35)]
    LEG = [("arbre", "Arbres (LiDAR)"), ("bati", "Bâtiments (BD TOPO)"), ("#aac9e6", "Cours d'eau, plans d'eau"), ("humide", "Zones humides"),
           ("#dde7bf", "Prairies, pelouses"), ("#f4eed6", "Cultures"), ("#e7e2d9", "Serres, bâti léger, cours"), ("#d8d2c8", "Routes, parkings")]
    if LEG_SOL:                                                     # le sol de la texture, chaque classe avec sa couleur et son motif
        LEG = [("arbre", "Feuillus (LiDAR)" if n_con else "Arbres (LiDAR)")] + ([("cone", "Résineux (LiDAR)")] if n_con else []) + [("bati", "Bâtiments (BD TOPO)")]
        LEG += [((c_, k_), l_) for m_, c_, l_, k_ in LEG_SOL if m_ not in T.get("sans", ())]   # sans : les classes trop rares dans le cadre
    if SOLA: LEG = [(a_, b_.replace("(LiDAR)", "(CoSIA)")) for a_, b_ in LEG]
    if Zz.get("photo"):                                             # le sol : la photographie, pas de classes
        LEG = [x_ for x_ in LEG if x_[0] in ("arbre", "cone", "bati")][:1] + [x_ for x_ in LEG if x_[0] == "bati"] + [(x_, l_) for x_, l_ in LEG if str(l_).startswith("Cours d'eau")] + [("#7f8a5e", "Sol : photographie aérienne (BD ORTHO®)")]
        LEG = [(a_, "Arbres (LiDAR)" if a_ == "arbre" else b_) for a_, b_ in LEG]
    if Zz.get("nuage"): LEG = [(a_, {"Arbres (LiDAR)": "Arbres et haies (nuage LiDAR)", "Bâtiments (BD TOPO)": "Bâtiments (BD TOPO, toits du LiDAR)"}.get(b_, b_)) for a_, b_ in LEG]
    if Zz.get("lidar5"): LEG = [(a_, b_.replace("(BD TOPO)", "(BD TOPO)" if Zz.get("bati") else "(LiDAR)").replace("Cours d'eau, plans d'eau", "Plans d'eau")) for a_, b_ in LEG] + [("#2f63b8", f"Cours d'eau (dès {Zz.get('cours_min', 1.0):g} km² drainé)".replace(".", ",")), ("parc", "Limite du parc")]
    if Zz.get("mer"): LEG = [(a_, "Cours d'eau, plans d'eau, mer" if b_ == "Cours d'eau, plans d'eau" else b_) for a_, b_ in LEG]   # la mer du même bleu
    if Zz.get("photo"): LEG = [x_ for x_ in LEG if x_[1] != "Limite du parc"]   # un petit cadre dans le parc : pas de limite à montrer
    if "parc" in T.get("sans", ()): LEG = [x_ for x_ in LEG if x_[0] != "parc"]
    if SANS_TRACES: LEG = [x_ for x_ in LEG if x_[0] != "#2f63b8"]   # les ruisseaux ne sont pas tracés : pas d'entrée pour eux
    if Zz.get("cours_noms") and Zz.get("cours_coul") == "etangs":  # la rivière et les étangs, d'une seule eau : une seule entrée
        LEG = [x_ for x_ in LEG if not (isinstance(x_[0], tuple) and x_[1].startswith(("Cours d'eau", "Plans d'eau"))) and x_[1] != "Plans d'eau"]
        LEG = [("riviere", T.get("leg_riviere", "La rivière et les étangs")) if a_ == "#2f63b8" else (a_, b_) for a_, b_ in LEG]
        if Zz.get("cours_discrets"): LEG.insert([x_[0] for x_ in LEG].index("riviere") + 1, ("ruisseaux", f"Ruisseaux (dès {Zz.get('cours_min', 1.0):g} km² drainé)".replace(".", ",")))
    if Zz.get("courbes"): LEG.append(("courbes", f"Courbes de niveau ({Zz['courbes'][0]:g} m, {Zz['courbes'][1]:g} m)"))
    nl_ = (len(LEG) + 1) // 2
    LD_ = Zz.get("lieux_dits", f"{Zz.get('hydro', 'data/nm')}/lieux_dits.geojson"); LD_ = LD_ if os.path.exists(LD_) and os.environ.get("HAMEAUX") != "0" else None   # HAMEAUX=0 : sans les hameaux (l'Erdre A2, comme l'A1)
    SRC_ = SOURCES.replace("Relief et arbres : IGN, LiDAR HD", "Relief : IGN, LiDAR HD, RGE ALTI®") if SOLA else T.get("sources", SOURCES)
    src_t = (SRC_.replace("cours d'eau et plans d'eau : IGN", "cours d'eau, plans d'eau et lieux-dits : IGN") if LD_ else SRC_).replace("Occupation du sol : IGN, CoSIA · ", "Occupation du sol : IGN, CoSIA ; ASP, RPG · ") if rpg_ else SRC_
    src = coupe((SRC_.replace("cours d'eau et plans d'eau : IGN", "cours d'eau, plans d'eau et lieux-dits : IGN") if LD_ else SRC_).replace("Occupation du sol : IGN, CoSIA · ", "Occupation du sol : IGN, CoSIA ; ASP, RPG · ") if rpg_ else SRC_, "regular", 7.5, li)
    h_ = sum(len(l_) * t * PT * e for l_, _, t, _, e in BLOCS) + 2 * 4.5 * MM + nl_ * 8.5 * MM + 3 * MM + len(src) * 7.5 * PT * 1.35 + 2 * pad
    COUPE = cam.get("coupe"); SOCLE = T["coin"] == "socle" and (cam.get("socle") is not None or bool(COUPE)); ML, kl = MM, 1.0   # ML, kl : la taille de la légende
    if SOCLE:
        if COUPE:                                                   # la carte coupée droit en haut et en bas : le papier au-dessus, l'encart en bandeau dessous
            vh, vb = COUPE[0] * H, COUPE[1] * H
            for r_ in ((0, 0, W, vh), (0, vb, W, H - vb)): ax.add_patch(Rectangle(r_[:2], r_[2], r_[3], facecolor=PAPIER, edgecolor="none", zorder=6))
            cx, cy, Lg = 16 * MM, vb + 9 * MM, W - 32 * MM - 34 * MM; h_ = H - 14 * MM - cy; bord = 0
            us = np.array([0.0, W]); vs = np.array([vb, vb]); pris.append(box(0, 0, W, vh))
        else:                                                       # sur la tranche du socle : le titre et le chapeau, le détail et les sources, la légende, côte à côte
            xs = x0 + (np.arange(mnt.shape[1]) + 0.5) * pas; us, vs = page(xs, np.full(xs.size, y0 + pas / 2))   # le haut de la tranche : le profil du bord sud
            vb = float(H / 2 - (np.array([Lx / 2, pas / 2, cam["socle"], 1.0]) @ Mi.T)[1] / cam["ortho"] * max(W, H))   # son pied
            bord = 5 * MM; vt = np.maximum.accumulate((vs + 22.0 * cam["haut"] * np.cos(np.radians(cam["plongee"])) / cam["ortho"] * max(W, H))[::-1])[::-1] + bord   # sous les arbres du bord
            u1 = min(float(us[-1]), W - 8 * MM) - bord; k0 = int(np.argmax((u1 - us) * np.clip(vb - bord - vt, 0, None))); cx, cy, Lg, h_ = float(us[k0]) + bord, float(vt[k0]), u1 - float(us[k0]) - bord, vb - bord - float(vt[k0])
            if T.get("encart_dessous"): cx, cy, Lg = 16 * MM, vb + 9 * MM, W - 32 * MM - 34 * MM; h_ = H - 14 * MM - cy   # sous le socle, sur le papier, toute la largeur (le nord au bout)
        LEG = [(a_, {"Arbres et haies (nuage LiDAR)": "Arbres et haies (LiDAR)", "Bâtiments (BD TOPO, toits du LiDAR)": "Bâtiments, toits du LiDAR"}.get(b_, b_)
                .replace(" (dès ", " (dès ").replace(" drainé)", ")")) for a_, b_ in LEG]   # des libellés courts : la légende tient en deux colonnes
        gout = 10 * MM; l1, l2 = 0.27 * (Lg - 2 * gout), 0.35 * (Lg - 2 * gout); l3 = Lg - 2 * gout - l1 - l2
        for kl in np.arange(1.3, 0.5, -0.02):                       # le plus grand corps qui tient dans la hauteur
            B1 = [(coupe(T["titre"], "demi", 46 * kl, l1), "demi", 46 * kl, ENCRE, 1.08), (coupe(chap, "regular", 15.5 * kl, l1), "regular", 15.5 * kl, ENCRE, 1.32)]
            B2 = [(coupe(det, "regular", 10.5 * kl, l2), "regular", 10.5 * kl, GRIS, 1.35), (coupe(src_t, "regular", 7.5 * kl, l2), "regular", 7.5 * kl, GRIS, 1.35)]
            hh_ = [sum(len(l_) * t * PT * e for l_, _, t, _, e in B_) + 4.0 * MM * kl for B_ in (B1, B2)] + [nl_ * 8.5 * MM * kl]
            if max(hh_) <= h_: break
        ML = MM * kl; pris += [shapely.Polygon(np.r_[np.c_[us, vs], [[us[-1], H], [us[0], H]]]).buffer(0), box(cx - bord, cy - bord, cx + Lg + bord, cy + h_ + bord)]   # la tranche et l'encart, pas le relief au-dessus
        for B_, xb in ((B1, cx), (B2, cx + l1 + gout)):
            y = cy
            for lignes, st, t, coul, e in B_:
                for l_ in lignes: ax.text(xb, y, l_, fontproperties=police(st), fontsize=t, color=coul, va="top", zorder=9); y += t * PT * e
                y += 4.0 * MM * kl
        lx_, lc_, y = cx + l1 + l2 + 2 * gout, l3 / 2 - 1 * MM, cy + 1.0 * ML; src = []
        while kl > 0.5 and max(large(l_, "regular", 11 * kl) for _, l_ in LEG) + 8.5 * ML > lc_: kl -= 0.02; ML = MM * kl   # chaque libellé tient dans sa colonne
        print(f"encart sur le socle : {Lg / MM * 25.4 / DPI_F * MM:.0f} × {h_ / DPI_F * 25.4:.0f} mm, corps ×{kl:.2f}", flush=True)
    else:
        m_ = 14 * MM; cx = m_ if T["coin"].endswith("gauche") else W - m_ - Lg; cy = H - m_ - h_ if T["coin"].startswith("bas") else m_
        ax.add_patch(Rectangle((cx, cy), Lg, h_, facecolor=PAPIER, alpha=0.94, edgecolor=ENCRE, lw=0.6, zorder=8)); pris.append(box(cx - 4 * MM, cy - 4 * MM, cx + Lg + 4 * MM, cy + h_ + 4 * MM))
        y = cy + pad
        for k, (lignes, st, t, coul, e) in enumerate(BLOCS):
            for l_ in lignes: ax.text(cx + pad, y, l_, fontproperties=police(st), fontsize=t, color=coul, va="top", zorder=9); y += t * PT * e
            y += 4.5 * MM if k < 2 else 3 * MM
        lx_, lc_ = cx + pad, li / 2
    for n_, (sorte, lib) in enumerate(LEG):                         # la légende, sur deux colonnes
        x = lx_ + (n_ % 2) * lc_; yy = y + (n_ // 2) * 8.5 * ML; c_ = yy + 2.6 * ML
        if sorte == "arbre":
            ax.plot([x + 3 * ML, x + 3 * ML], [c_ + 0.6 * ML, c_ + 3.0 * ML], color="#6b5a48", lw=1.2, zorder=9)
            ax.add_patch(Circle((x + 3 * ML, c_ - 0.3 * ML), 2.3 * ML, facecolor="#6f9a58", edgecolor="#3f6a3a", lw=0.6, zorder=10))
        elif sorte == "cone":
            ax.plot([x + 3 * ML, x + 3 * ML], [c_ + 1.6 * ML, c_ + 3.0 * ML], color="#6b5a48", lw=1.2, zorder=9)
            ax.add_patch(plt.Polygon([(x + 0.9 * ML, c_ + 1.8 * ML), (x + 5.1 * ML, c_ + 1.8 * ML), (x + 3 * ML, c_ - 3.0 * ML)], closed=True, facecolor="#3a6a40", edgecolor="#24492c", lw=0.6, zorder=10))
        elif isinstance(sorte, tuple):                              # une classe du sol : sa couleur, et son motif s'il en a un
            ax.add_patch(Rectangle((x, c_ - 2.2 * ML), 6 * ML, 4.4 * ML, facecolor=sorte[0], edgecolor="#b5aea4", lw=0.5, zorder=9))
            if sorte[1]:
                for q_, dx_ in ((-1.1, 0.0), (0.3, 1.2), (1.6, 0.4)): ax.plot([x + (1.0 + dx_) * ML, x + (3.4 + dx_) * ML], [c_ + q_ * ML] * 2, color=sorte[1], lw=0.9, zorder=10)
        elif sorte == "bati":
            ax.add_patch(Rectangle((x + 0.8 * ML, c_ - 1.2 * ML), 4.4 * ML, 3.4 * ML, facecolor=Zz.get("murs", "#b3a698"), edgecolor="#7d7266", lw=0.5, zorder=9))   # le mur
            ax.add_patch(Rectangle((x + 0.8 * ML, c_ - 2.6 * ML), 4.4 * ML, 1.4 * ML, facecolor=Zz.get("toits", "#d6ccc1"), edgecolor="#7d7266", lw=0.5, zorder=9))   # le toit
        elif sorte == "courbes":
            tt_ = np.linspace(0, 1, 30)
            for dy_, lw__, al_ in ((-1.3, 0.8, 0.7), (0.2, 1.5, 0.9), (1.7, 0.8, 0.7)): ax.plot(x + tt_ * 6 * ML, c_ + (dy_ + 0.55 * np.sin(tt_ * 5.5 + dy_)) * ML, color="#8a6a4a", lw=lw__ * kl, alpha=al_, zorder=9)
        elif sorte == "parc":
            ax.plot([x, x + 6 * ML], [c_, c_], color="#5d7d52", alpha=0.45, lw=6, solid_capstyle="butt", zorder=9); ax.plot([x, x + 6 * ML], [c_, c_], color="#3d5636", lw=1.2, zorder=10)
        elif sorte == "riviere":                                    # le trait de la rivière et un étang, de la couleur des étangs du rendu
            ce_ = tuple(COUL_EAU) if "COUL_EAU" in locals() else "#5f9ad6"
            from matplotlib.patches import Ellipse                  # un petit étang, et la rivière qui en sort en ondulant
            ax.add_patch(Ellipse((x + 4.3 * ML, c_ - 1.0 * ML), 3.6 * ML, 2.4 * ML, angle=-12, facecolor=ce_, edgecolor=PAPIER, lw=0.8, zorder=10))
            tt_ = np.linspace(0, 1, 24); xr_, yr_ = x + 0.2 * ML + tt_ * 3.4 * ML, c_ + 2.3 * ML - tt_ * 2.6 * ML + 0.45 * ML * np.sin(tt_ * 6.3)
            ax.plot(xr_, yr_, color=PAPIER, lw=2.6 * kl + 1.2, solid_capstyle="round", zorder=9); ax.plot(xr_, yr_, color=ce_, lw=2.6 * kl, solid_capstyle="round", zorder=10)
        elif sorte == "ruisseaux":                                  # un fil d'eau fin et transparent
            ce_ = tuple(COUL_EAU) if "COUL_EAU" in locals() else "#5f9ad6"; tt_ = np.linspace(0, 1, 20)
            ax.plot(x + tt_ * 6 * ML, c_ + 1.6 * ML - tt_ * 3.2 * ML + 0.7 * ML * np.sin(tt_ * 6), color=ce_, alpha=0.7, lw=1.8 * kl, solid_capstyle="round", zorder=10)
        elif sorte == "#2f63b8" and Zz.get("cours_style") == "trait":
            tt_ = np.linspace(0, 1, 12)
            for q_ in range(11): ax.plot(x + tt_[q_:q_ + 2] * 6 * ML, c_ + (1.2 - 2.4 * tt_[q_:q_ + 2]) * ML + 0.5 * ML * np.sin(tt_[q_:q_ + 2] * 6), color=PAPIER, lw=(0.6 + 2.2 * tt_[q_]) * kl + 1.5, solid_capstyle="round", zorder=9)
            for q_ in range(11): ax.plot(x + tt_[q_:q_ + 2] * 6 * ML, c_ + (1.2 - 2.4 * tt_[q_:q_ + 2]) * ML + 0.5 * ML * np.sin(tt_[q_:q_ + 2] * 6), color=tuple(np.array([0.37, 0.62, 0.88]) * (1 - tt_[q_]) + np.array([0.04, 0.29, 0.65]) * tt_[q_]), lw=(0.6 + 2.2 * tt_[q_]) * kl, solid_capstyle="round", zorder=10)
        elif sorte == "#2f63b8":
            ax.plot([x, x + 6 * ML], [c_ + 1 * ML, c_ - 1 * ML], color=PAPIER, lw=4.2, solid_capstyle="round", zorder=9); ax.plot([x, x + 6 * ML], [c_ + 1 * ML, c_ - 1 * ML], color=sorte, lw=2.4, solid_capstyle="round", zorder=10)
        else:
            ax.add_patch(Rectangle((x, c_ - 2.2 * ML), 6 * ML, 4.4 * ML, facecolor="#cfe3da" if sorte == "humide" else sorte, edgecolor="#b5aea4", lw=0.5, zorder=9))
            if sorte == "humide":
                for q_ in (-1.1, 0.3, 1.6): ax.plot([x + 1.2 * ML, x + 4.8 * ML], [c_ + q_ * ML] * 2, color="#4f8fbd", lw=0.9, zorder=10)
        ax.text(x + 8.5 * ML, c_, lib, fontproperties=police("regular"), fontsize=11 * kl, color=ENCRE, va="center", zorder=9)
    y += nl_ * 8.5 * MM + 3 * MM
    for l_ in src: ax.text(cx + pad, y, l_, fontproperties=police("regular"), fontsize=7.5, color=GRIS, va="top", zorder=9); y += 7.5 * PT * 1.35

    # le nord, dans le coin du haut opposé à l'encart
    u_, v_ = page(np.array([x0 + Lx / 2, x0 + Lx / 2]), np.array([y0 + Ly / 2, y0 + Ly / 2 + 400])); a_ = np.arctan2(v_[1] - v_[0], u_[1] - u_[0])
    nx_ = W - 24 * MM if T["coin"].endswith("gauche") else 24 * MM; ny_ = 26 * MM; Ln = 16 * MM
    if SOCLE and T.get("encart_dessous"): nx_, ny_ = W - 30 * MM, cy + h_ / 2   # au bout du bandeau, la 3D montant jusqu'en haut
    ax.add_patch(FancyArrow(nx_ - Ln / 2 * np.cos(a_), ny_ - Ln / 2 * np.sin(a_), Ln * np.cos(a_), Ln * np.sin(a_), width=1.0 * MM, head_width=4.4 * MM, head_length=5 * MM,
                            length_includes_head=True, fc=ENCRE, ec=PAPIER, lw=1.2, zorder=9))
    ax.text(nx_ + (Ln / 2 + 5 * MM) * np.cos(a_), ny_ + (Ln / 2 + 5 * MM) * np.sin(a_), "N", fontproperties=police("demi"), fontsize=18, color=ENCRE, ha="center", va="center", zorder=9, path_effects=halo(18))
    pris.append(box(nx_ - 16 * MM, ny_ - 22 * MM, nx_ + 16 * MM, ny_ + 16 * MM))

    def place(s_, st, t, u, v, ang, coul):                          # un nom, s'il tient dans l'image et ne couvre rien de déjà posé
        w, h = large(s_, st, t), 0.95 * t * PT; ca, sa = np.cos(np.radians(ang)), -np.sin(np.radians(ang))
        g = shapely.Polygon([(u + ca * a * w / 2 - sa * b * h / 2, v + sa * a * w / 2 + ca * b * h / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(1.5 * MM)
        if not box(8 * MM, 8 * MM, W - 8 * MM, H - 8 * MM).contains(g) or any(g.intersects(q) for q in pris): return False
        ax.text(u, v, s_, fontproperties=police(st), fontsize=t, color=coul, ha="center", va="center", rotation=ang, rotation_mode="anchor", zorder=7, path_effects=halo(t)); pris.append(g); return True

    # les communes : à leur mairie si elle est dans le cadre, sinon au cœur de leur part du cadre
    tr = Transformer.from_crs(4326, 2154, always_xy=True); cadre = box(x0, y0, x1, y1)
    C44 = json.load(open(Zz.get("communes", "data/france/geo_api/communes_44.json"))); grand = max(Lx, Ly) > 8000; HY = Zz.get("hydro", "data/nm")
    mairies = {c["nom"]: tr.transform(*(c.get("mairie") or c["centre"])["coordinates"]) for c in C44}; pop = {c["nom"]: c.get("population") or 0 for c in C44}
    CAND = {n: [xy_] for n, xy_ in mairies.items() if cadre.buffer(-300).contains(shapely.Point(xy_))}   # la mairie dans le cadre
    if Zz.get("communes_min"):                                      # un grand cadre : les communes assez peuplées (dans le parc, et dehors)
        PRC_ = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(Zz["parc"]))["features"]]) if Zz.get("parc") else cadre
        CAND = {n: v for n, v in CAND.items() if pop.get(n, 0) >= Zz["communes_min"][0 if PRC_.contains(shapely.Point(v[0])) else 1]}
    for f in (json.load(open(Zz.get("contours", "data/nm_communes.geojson")))["features"] if Zz.get("contours", "data/nm_communes.geojson") else []):   # sinon, une grande part du cadre
        g = shapely.transform(shape(f["geometry"]), lambda a: np.c_[tr.transform(a[:, 0], a[:, 1])]).intersection(cadre); nom = f["properties"]["nom"]
        if g.area < 0.05 * cadre.area or nom in CAND: continue
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area); c_ = polylabel(g.buffer(-200) if not g.buffer(-200).is_empty else g, 20)
        CAND[nom] = [(c_.x, c_.y), tuple(g.representative_point().coords[0])]
    n_com = 0
    for nom, pts in sorted(CAND.items(), key=lambda q: -pop.get(q[0], 0)):
        nom_ = T.get("renomme", {}).get(nom, nom); t = (24 if nom == "Nantes" or nom_.upper() == T["titre"] else 14) if grand else 22 if nom_.upper() == T["titre"] else 17
        if Zz.get("communes_min"): t = (17 if pop.get(nom, 0) >= 8000 else 14 if pop.get(nom, 0) >= 2500 else 11.5) * T.get("bourgs_k", 1.0)   # de près, les bourgs en plus grand que les hameaux
        for px_, py_ in pts:
            u, v = page(np.array([px_]), np.array([py_]), 30.0)
            if any(place(nom_.upper(), "demi", t, u[0], v[0] + dv * MM, 0, T.get("coul_bourgs", ENCRE)) for dv in (0, -9, 9, -18, 18)): n_com += 1; break

    for nom, x_, y_ in T.get("lieux", []):                         # les lieux nommés du texte (une colline) : en italique, au sommet
        u, v = page(np.array([x_]), np.array([y_]), 15.0); any(place(nom, "demi_italique", 17, u[0], v[0] + dv * MM, 0, "#5a4632") for dv in (0, 6, 12, -6))

    # les cours d'eau nommés (BD TOPO), le long de leur tracé vu dans l'image, là où il est assez droit
    def propre(n):                                                  # « Fleuve la Loire », « Ruisseau la Goulaine » : la Loire, la Goulaine ; mais « Rivière de Chaméane »
        n = re.sub(r"^(Rivière|Fleuve|Ruisseau) (?!(de |du |des |d'|d’))", "", n.split("/")[0]).strip()
        return {"l'Illette": "l'Îlette"}.get(n, n)                     # la BD TOPO l'écrit des deux façons
    RIV = {}
    for f in json.load(open(f"{HY}/troncons_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_cours_d_eau")
        if n:
            g = shapely.force_2d(shape(f["geometry"])).intersection(cadre)
            if not g.is_empty: RIV.setdefault(propre(n), []).append(g)
    RIV = sorted(((n, shapely.line_merge(shapely.unary_union(v))) for n, v in RIV.items()), key=lambda q: (q[0] != T.get("riviere"), q[0] != "la Loire", -q[1].length))   # la rivière de la carte d'abord
    EAU_S = shapely.unary_union([shapely.force_2d(shape(f["geometry"])) for f in json.load(open(f"{HY}/surfaces_hydro.geojson"))["features"] if f["geometry"]]).intersection(cadre).buffer(5)
    EAU_S = EAU_S.buffer(15); shapely.prepare(EAU_S); n_riv = 0           # un peu large : les ponts et les jointures des surfaces ne coupent pas le lit
    dv_ = -np.array(cam["matrice"])[:3, 2]                           # la direction de la vue
    def visible(c_):                                                # un point du terrain que rien ne cache : on remonte le rayon vers la caméra, pas à pas
        P_ = np.c_[c_[:, 0] - x0, c_[:, 1] - y0]; i = np.clip(((Ly - P_[:, 1]) / pas).astype(int), 0, mnt.shape[0] - 1); j = np.clip((P_[:, 0] / pas).astype(int), 0, mnt.shape[1] - 1)
        z_ = (mnt[i, j] - cam["z0"]) * cam["sol"] + 4.0; vu_ = np.ones(len(P_), bool)
        for t_ in np.arange(4 * pas, 30000.0, pas):                 # la berge toute proche ne compte pas : le lit peint suit le maillage
            x_, y_, zz_ = P_[:, 0] - t_ * dv_[0], P_[:, 1] - t_ * dv_[1], z_ - t_ * dv_[2]
            ins = (x_ >= 0) & (x_ < Lx) & (y_ >= 0) & (y_ < Ly)
            if not ins.any() or (zz_ > zmax_).all(): break
            i = np.clip(((Ly - y_) / pas).astype(int), 0, mnt.shape[0] - 1); j = np.clip((x_ / pas).astype(int), 0, mnt.shape[1] - 1)
            vu_ &= ~(ins & ((mnt[i, j] - cam["z0"]) * cam["sol"] > zz_ + 15.0))
        return vu_
    NR_ = T.get("noms", 16 if grand else 8); zmax_ = float((mnt.max() - cam["z0"]) * cam["sol"])
    for k, (nom, g) in enumerate(RIV[:NR_]):
        if g.length < (T.get("long_min", 0.08 * max(Lx, Ly)) if grand else 500): continue
        fort = nom in T.get("forts", (T.get("riviere"), "la Loire")) if grand else k == 0   # la rivière de la carte et la Loire : en grand, plusieurs fois sur un grand cadre
        st, t = ("demi_italique", 19 if grand else 22) if fort else ("medium_italique", 13 if grand else 15)
        nmax = min((min(3 if nom == T.get("riviere") else 2, 1 + int(g.length / 7000)) if grand else 2) if fort else 1, T.get("noms_max", 9)); tol = (0.85, 0.5) if grand else (0.92, 0.35)   # noms_max : chaque nom au plus tant de fois
        if T.get("noms") and not fort: t = 13 if g.length > 15000 else 11.5 if g.length > 7000 else 10   # un grand cadre : les petites rivières en plus petit
        w = large(nom, st, t); poses = []
        suites = []; mouille = g.intersection(EAU_S).length >= 0.3 * g.length   # une rivière large : son nom sur son lit en eau, pas sur un bief qui s'en écarte
        for l_ in getattr(g, "geoms", [g]):
            c_ = np.asarray(shapely.segmentize(l_, 10).coords); u, v = page(c_[:, 0], c_[:, 1], 3.0)
            dedans = (u > 0) & (u < W) & (v > 0) & (v < H) & (shapely.contains_xy(EAU_S, c_[:, 0], c_[:, 1]) if mouille else True)
            if T.get("noms") and dedans.any():
                from scipy.ndimage import binary_closing                # une coupure de moins de 150 m (un pont, un coude) ne coupe pas le nom
                dedans &= binary_closing(visible(c_), np.ones(15, bool), border_value=1)
            q = np.nonzero(dedans)[0]
            suites += [(u[b], v[b]) for b in np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1) if b.size > 4]
        for tol in (tol,) + (((0.7, 1.0), (0.55, 1.8)) if fort or T.get("noms") else ()):   # la rivière de la carte, si elle serpente : son nom suit moins bien le lit, mais il y est
            ou_ = T.get("noms_ou", {}).get(nom) or T.get("noms_ou", {}).get(nom.split(" ", 1)[-1]); ou_ = page(np.array([ou_[0]]), np.array([ou_[1]]), 3.0) if ou_ else None   # noms_ou : le nom au plus près de ce point
            for u, v in sorted(suites, key=lambda q: float(np.hypot(q[0] - ou_[0][0], q[1] - ou_[1][0]).min()) if ou_ else -len(q[0])):
                sl = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(v)))]
                if sl[-1] < 1.2 * w: continue
                cibles = [float(sl[int(np.argmin(np.hypot(u - ou_[0][0], v - ou_[1][0])))] / sl[-1])] if ou_ else list(np.linspace(0.15, 0.85, nmax)) if nmax > 1 else [0.5]
                for c0 in cibles:
                    debuts = np.arange(0, sl[-1] - 1.15 * w, max(w / 10, 3))
                    for s0 in debuts[np.argsort(np.abs(debuts + 0.575 * w - c0 * sl[-1]))]:
                        a, b = np.searchsorted(sl, [s0, s0 + 1.15 * w]); b = min(b, len(sl) - 1)
                        du, dv = u[b] - u[a], v[b] - v[a]; corde = np.hypot(du, dv)
                        if corde < tol[0] * (sl[b] - sl[a]) or corde < w: continue
                        ecart = np.abs((u[a:b + 1] - u[a]) * dv - (v[a:b + 1] - v[a]) * du) / corde
                        if ecart.max() > tol[1] * t * PT: continue
                        if any(np.hypot((u[a] + u[b]) / 2 - p_[0], (v[a] + v[b]) / 2 - p_[1]) < 0.25 * max(W, H) for p_ in poses): continue
                        ang = np.degrees(np.arctan2(-dv, du)); ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
                        if place(nom, st, t, (u[a] + u[b]) / 2, (v[a] + v[b]) / 2, ang, T.get("coul_cours", TEXTE)): poses.append(((u[a] + u[b]) / 2, (v[a] + v[b]) / 2)); break
                    if len(poses) >= nmax: break
                if len(poses) >= nmax: break
            if poses: break
        if not poses and T.get("noms") and suites:                    # le dernier recours : à l'horizontale, juste au-dessus ou au-dessous de l'eau
            u, v = max(suites, key=lambda q: np.hypot(np.diff(q[0]), np.diff(q[1])).sum())
            for f_ in (0.5, 0.3, 0.7, 0.15, 0.85):
                k_ = int(f_ * (len(u) - 1))
                if any(place(nom, st, t, u[k_] + du_ * w, v[k_] + dv_ * t * PT, 0, T.get("coul_cours", TEXTE)) for du_, dv_ in ((0, -0.95), (0, 0.95), (0.4, -0.95), (-0.4, 0.95))): poses.append((u[k_], v[k_])); break
        n_riv += bool(poses)
        if not poses and os.environ.get("SUIVI"): print(f"  sans nom : {nom} ({g.length / 1000:.0f} km), {len(suites)} morceaux vus, le plus long {max([np.hypot(np.diff(u_), np.diff(v_)).sum() for u_, v_ in suites] or [0]) / w:.1f} × son nom", flush=True)
    PL = {}                                                          # les plans d'eau qui ont un nom : une fois chacun, sur sa plus grande part
    for f in json.load(open(f"{HY}/surfaces_hydro.geojson"))["features"]:
        n = f["properties"].get("cpx_toponyme_de_plan_d_eau")
        if n and f["geometry"]:
            g = shapely.force_2d(shape(f["geometry"])).intersection(cadre)
            if g.area > PL.get(propre(n), shapely.Point()).area: PL[propre(n)] = g
    for n, g in sorted(PL.items(), key=lambda q: -q[1].area):
        if g.area > T.get("plans_min", 5e4 if grand else 1e4) and n != T.get("riviere"):
            c_ = g.representative_point(); u, v = page(np.array([c_.x]), np.array([c_.y]), 3.0)
            any(place(n, "italique", 12, u[0], v[0] + dv * MM, 0, TEXTE) for dv in (0, -7, 7))

    # les hameaux (lieux-dits habités de la BD TOPO) : un point et leur nom, après l'eau, là où il reste de la place ; les plus importants d'abord
    n_ham = 0
    if LD_:
        deja = {c["nom"].lower() for c in C44} | {n.lower() for n in T.get("renomme", {}).values()}
        HAM = [(0, n, x_, y_) for n, x_, y_ in T.get("hameaux", [])]; vus = {h[1].lower() for h in HAM}
        for f in json.load(open(LD_))["features"]:
            p_ = f["properties"]; n = unicodedata.normalize("NFC", p_.get("toponyme") or ""); x_, y_ = f["geometry"]["coordinates"][:2]
            if (n and p_.get("nature") in ("Lieu-dit habité", "Quartier") and not n.startswith("Commune d") and n.lower() not in deja | vus and not any(d_.endswith(" " + n.lower()) for d_ in deja)
                    and int(p_.get("importance") or 9) <= Zz.get("hameaux_max", 3) and x0 + 150 < x_ < x1 - 150 and y0 + 150 < y_ < y1 - 150):
                HAM.append((int(p_.get("importance") or 9), n, x_, y_)); vus.add(n.lower())
        for rang, n, x_, y_ in sorted(HAM):
            u, v = page(np.array([x_]), np.array([y_]), 8.0); u, v = float(u[0]), float(v[0]); r_ = 0.75 * MM
            pt_ = shapely.Point(u, v).buffer(r_ + 0.6 * MM)
            if not (8 * MM < u < W - 8 * MM and 8 * MM < v < H - 8 * MM) or any(pt_.intersects(q) for q in pris):
                if rang == 0: print(f"  {n} : pas de place à ({u / W:.2f}, {v / H:.2f}) de la page", flush=True)   # un nom demandé, et pas posé
                continue
            t = (12 if rang <= 2 else 10.5) if grand else (14 if rang <= 2 else 12.5); w, hh = large(n, "medium", t), 0.95 * t * PT / 2
            if any(place(n, "medium", t, u + du, v + dv, 0, "#3f3a35") for du, dv in ((w / 2 + 1.8 * MM, 0), (-w / 2 - 1.8 * MM, 0), (0, -hh - 1.6 * MM), (0, hh + 1.6 * MM))):
                ax.add_patch(Circle((u, v), r_, facecolor="#3f3a35", edgecolor=PAPIER, lw=1.0, zorder=7)); pris.append(pt_); n_ham += 1   # à droite, à gauche, dessus, dessous
            elif rang == 0: print(f"  {n} : pas de place pour son nom à ({u / W:.2f}, {v / H:.2f}) de la page", flush=True)
    nom = f"out/france/{zone}{suf}_3d_{FEUILLE}"; fig.canvas.draw(); out = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()); plt.close(fig)
    out.save(nom + ".png", dpi=(DPI_F, DPI_F)); out.save(nom + ".pdf", resolution=DPI_F, quality=94, subsampling=0, title=T["titre"].title() + " en 3D")
    out.thumbnail((2400, 2400)); out.save(nom + "_apercu.jpg", quality=88)
    print(f"ok {nom}.png ({W}×{H}, {DPI_F:.0f} ppp en {FEUILLE}) · {n_com} communes, {n_ham} hameaux, {n_riv} cours d'eau nommés · {time.time() - t0:.0f} s", flush=True)


if bpy is not None and "VILLE" in globals():
    scene(VILLE)
elif bpy is None and __name__ == "__main__":
    if os.environ.get("VARIANTE") and not os.environ.get("HABILLE"): dessine(os.environ.get("ZONE", "vertou"), os.environ["VARIANTE"])   # la texture de la variante
    else: (habille if os.environ.get("HABILLE") else prepare)(os.environ.get("ZONE", "vertou"))
