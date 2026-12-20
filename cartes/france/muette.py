"""Carte muette des cours d'eau de France : un jeu à imprimer, au dessin épuré.

    NIVEAU=1 python cartes/france/muette.py   ->  out/france/muette_N1_A3.pdf (à remplir) et muette_N1_A3_corrige.pdf

La France en aplat clair, ses cours d'eau calculés (cartes/france/ecoulements.py, CADRE=1) et, sur ceux du jeu, un ruban blanc où écrire le
nom à la main : couché dans le lit quand le cours d'eau est assez long, sinon posé à plat, à côté, et relié au lit par un trait.
Trois niveaux : 1, dix fleuves ; 2, cinquante fleuves et rivières ; 3, deux cents cours d'eau (les plus grands bassins en France).
Sous la carte, la règle du jeu et les noms à placer. Le corrigé est la même page, les noms écrits dans les rubans. Les PDF sont
vectoriels : nets à toutes les tailles, et légers.

Le cahier (ZONES=toutes) : les 212 cours d'eau du jeu de cartes (cartes/france/cartes.py), en treize planches A4 qui zooment chacune sur un
bassin ou une région, et leurs treize corrigés :

    ZONES=toutes python cartes/france/muette.py   ->  out/france/muette_cahier_A4.pdf et muette_cahier_A4_corrige.pdf

Variables : ZONES (« toutes », ou des clés de ZONES séparées par des virgules) · NIVEAU (1, 2, 3) · FORMAT (A4 à A1 ; par défaut A3, et A2 pour le niveau 3, le plus petit format où ses 200 rubans tiennent) · H_RUBAN (hauteur du ruban, en mm de papier) · SEUIL (km² à partir desquels un cours
d'eau est tracé) · AIDE=0 (sans la liste des noms à placer) · SUFFIXE du fichier.
"""
import ast, json, os, re, sys, time, unicodedata
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import TextPath, text_to_path
from pyproj import Transformer, Geod
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter1d, binary_dilation
from shapely.geometry import box as sbox, shape
from shapely.geometry.polygon import orient
from shapely.ops import transform as stransform, unary_union
sys.path.insert(0, "cartes/france"); from shp import polygones

env = lambda n, d: type(d)(os.environ.get(n, d))
ZONES_DEM = os.environ.get("ZONES", "")                          # le cahier : des planches qui zooment chacune sur un bassin
NIVEAU = int(env("NIVEAU", 3 if ZONES_DEM else 1)); FORMAT = os.environ.get("FORMAT", "A4" if ZONES_DEM else "A2" if NIVEAU == 3 else "A3").upper(); PAGE = {"A4": (210, 297), "A3": (297, 420), "A2": (420, 594), "A1": (594, 841)}[FORMAT]; F = PAGE[0] / 297
H_RUBAN = env("H_RUBAN", 5.0 if ZONES_DEM else {1: 7.0, 2: 5.0, 3: 4.0}[NIVEAU]); SEUIL = env("SEUIL", {1: 400.0, 2: 200.0, 3: 80.0}[NIVEAU]); AIDE = int(env("AIDE", 1)); SUFFIXE = os.environ.get("SUFFIXE", "")
N_JEU = 212 if ZONES_DEM else {1: 10, 2: 50, 3: 200}[NIVEAU]; NIVEAU_VILLES = 4 if ZONES_DEM else {1: 2, 2: 3, 3: 3}[NIVEAU]; L_MAX = {"A4": 2.4, "A3": 2.8, "A2": 3.6, "A1": 4.8}[FORMAT]
RES = 100; X0, X1, Y0G, Y1G = 96000, 1248000, 6036000, 7128000          # la grille de la France et le cadre de la carte : les mêmes que ceux de l'affiche (carte.py)
PN, PS = 30000 // RES, 75000 // RES; Y0, Y1 = Y0G - PS * RES, Y1G + PN * RES; W, H = (X1 - X0) // RES, (Y1G - Y0G) // RES + PN + PS; VY0F, VY1F = Y0G - 8000, Y1G + 8000; ASPECT_F = (VY1F - VY0F) / (X1 - X0); ASPECT = 1.18 if ZONES_DEM else ASPECT_F   # la carte entière ne montre que la France : 8 km de marge au nord et au sud de sa grille ; une planche du cahier est plus haute, elle a moins de noms à loger dessous
t0 = time.time(); os.makedirs("out/france", exist_ok=True)
# la maquette : millimètres de l'A3, origine en bas à gauche ; les autres formats l'agrandissent ou la réduisent. Le titre, la carte, puis la règle et les noms
LP, HP = 297.0, 420.0; PMM = 72 / 25.4; KT = F ** 0.25; marge = 10 / F ** 0.25; MX0, MX1 = marge, LP - marge; mw = MX1 - MX0; mh = mw * ASPECT; MY1 = HP - marge - 21.0; MY0 = MY1 - mh
BLANC, MER, VOISIN, FRANCE, COTE, COURS, PALE, LAC, ENCRE, GRIS, TEXTE = "#ffffff", "#e3edf5", "#f1f0ed", "#f7f0de", "#98a3ad", "#1c58b5", "#a9c4e8", "#8fb2e2", "#1c2733", "#56606a", "#0b3470"
P = "data/france/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
TR = from_origin(X0, Y1, RES, RES); L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform; CADRE_LL = (-8, 39.5, 12, 53); CADRE = sbox(*CADRE_LL); CADRE_G = sbox(X0, Y0, X1, Y1); LL = Transformer.from_crs(2154, 4326, always_xy=True).transform
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1])

# --- terre, France, lacs, eau calculée ---------------------------------------------------------------------------------------------
terres = [g for g in (stransform(L93, g.intersection(CADRE)).intersection(CADRE_G) for _, g in polygones("data/france/ne_land/ne_10m_land.shp", CADRE_LL)) if not g.is_empty]
reg = [shape(f["geometry"]) for f in json.load(open("data/france/regions.json"))["features"]]; france = unary_union([g.simplify(150) for g in reg]).buffer(0)
fr = rasterize([(g, 1) for g in reg], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
pres_fr = binary_dilation(fr[::4, ::4], iterations=5); en_france = lambda c: pres_fr[c // W // 4, c % W // 4]   # en France, ou à 2 km de la frontière (le Rhin)
lacs = []; GEO = Geod(ellps="WGS84")                               # les lacs de France (et le Léman), sauf ceux que l'occupation du sol voit surtout en marais (la Brière)
for n in ("ne_10m_lakes", "ne_10m_lakes_europe"):
    for _, g in polygones(f"data/france/ne_lacs/{n}.shp", CADRE_LL):
        gm = stransform(L93, g)
        if abs(GEO.geometry_area_perimeter(g)[0]) / 1e6 > 8 and gm.intersects(france) and not any(gm.intersects(l) for l in lacs): lacs.append(gm)
lac = rasterize([(g, k + 1) for k, g in enumerate(lacs)], out_shape=(H, W), transform=TR, dtype="int32"); sel = lac > 0
ouvert = np.bincount(lac[sel], weights=np.load(f"data/france/occsol_{RES}m.npz")["eau"][sel] >= 128, minlength=len(lacs) + 1) / np.maximum(np.bincount(lac[sel], minlength=len(lacs) + 1), 1) >= 0.5
lacs = [g for k, g in enumerate(lacs) if ouvert[k + 1]]; del lac, sel
acc = np.load(f"data/france/acc_cadre_{RES}m.npy"); dr = np.load(f"data/france/dir_cadre_{RES}m.npy"); assert acc.shape == (H, W), acc.shape
d = np.load(f"data/france/noms_cadre_{RES}m.npz"); NOMS, OFF, CEL = list(d["noms"]), d["off"], d["cel"]
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); ORDRE = np.lexsort((-np.diff(OFF), -BV))   # du plus grand bassin au plus petit ; à bassin égal, le plus long d'abord
print(f"données {time.time() - t0:.0f} s", flush=True)

# --- les cours d'eau du jeu : les dix fleuves, puis les plus grands bassins en France --------------------------------------------------
FLEUVES = ["la Loire", "la Seine", "la Garonne", "le Rhône", "le Rhin", "la Meuse", "l'Adour", "la Charente", "la Vilaine", "la Somme"]   # le niveau 1
HORS_JEU = {"le Bréda", "le Coulon ou le Calavon", "Langhe Gracht", "la Noxe", "le Douet", "la Souffel", "l'Artière", "la Conie", "la Chée"}   # un canal, et des ruisseaux dont le tracé calculé emprunte le lit d'un autre
qui = np.full(H * W, -1, np.int32); groupe = np.arange(len(NOMS)); propre = np.zeros(len(NOMS)); long_fr = np.zeros(len(NOMS))
for k in ORDRE:                                                    # pour chaque nom : son bassin au bout de son propre lit en France, et sa longueur en France
    c = CEL[OFF[k]:OFF[k + 1]]; l = qui[c] < 0
    if not l.any(): continue
    i, j = np.divmod(c, W); m = l & en_france(c); long_fr[k] = (np.r_[0, np.hypot(np.diff(i), np.diff(j))] * RES / 1000)[m].sum(); propre[k] = acc.flat[c[m][-1]] if m.any() else 0
    d_ = dr.flat[c[-1]]; suite = qui[c[~l][0]] if not l.all() else qui[c[-1] + DI[d_] * W + DJ[d_]] if d_ >= 0 else -1
    if suite >= 0 and NOMS[suite] == NOMS[k]: groupe[k] = groupe[suite]   # la même rivière en plusieurs morceaux (le Rhin, la Meuse, la Moselle, de part et d'autre de la frontière)
    qui[c[l]] = k
g_bv = np.zeros(len(NOMS)); np.maximum.at(g_bv, groupe, propre); g_fr = np.bincount(groupe, weights=long_fr, minlength=len(NOMS))
tri = np.argsort(-g_bv); cand = [g for g in tri if g_fr[g] >= 30 and NOMS[g] not in HORS_JEU and not NOMS[g].startswith(("Ruisseau", "Ravin", "Riou", "Rec ", "Còrrec", "Rau "))]
AJOUTS = ["la Maine"] if ZONES_DEM else []                        # le cahier joue avec les cours d'eau du jeu de cartes
fl = [next(g for g in tri if NOMS[g] == n) for n in FLEUVES + AJOUTS]; LISTE = (fl + [g for g in cand if g not in fl])[:N_JEU]
PLANCHES = [(None, None, set(LISTE), (X0, VY0F, X1, VY1F))]         # (clé, titre, cours d'eau à nommer, vue) : par défaut, la France entière

# --- le cahier : une planche par bassin. Chaque cours d'eau va à la planche de sa racine la plus proche en aval (lui compris) -------------
CIBLE = {"la Lys": "l'Escaut", "la Vendée": "la Sèvre Niortaise", "la Dive": "le Thouet", "l'Ornain": "la Saulx", "la Tille": "la Saône"}   # les confluences que l'eau calculée ne rend pas (comme cartes.py)
ZONES = [  # (clé, titre, racines : « nom », ou pour un homonyme « nom|mer » ou « nom>mer » (le fleuve), tronc demandé aussi sur cette planche)
    ("loire_amont", "La Loire en amont de Tours", ["la Loire"], []),
    ("loire_aval", "La Loire en aval de Tours et la Vendée", ["la Maine", "la Vienne", "le Thouet", "la Sèvre Nantaise", "l'Erdre", "le Lay", "la Sèvre Niortaise"], ["la Loire"]),
    ("bretagne_normandie", "La Bretagne et la Normandie", ["la Vilaine", "le Blavet", "l'Aulne", "le Couesnon", "la Rance", "le Trieux", "la Sélune", "la Sienne", "la Vire", "la Douve", "l'Orne|Manche", "la Dives", "la Touques"], []),
    ("seine_amont", "La Seine en amont de Paris", ["la Seine"], []),
    ("seine_aval_nord", "La Seine en aval de Paris et le Nord", ["l'Oise", "l'Eure", "la Risle", "l'Epte", "la Somme", "la Canche", "l'Authie", "la Bresle", "l'Escaut"], ["la Seine"]),
    ("meuse_rhin", "La Meuse, la Moselle et le Rhin", ["le Rhin", "la Meuse"], []),
    ("saone", "La Saône et le haut Rhône", ["la Saône", "l'Ain", "l'Arve", "le Fier"], ["le Rhône"]),
    ("rhone", "Le Rhône, l'Isère et la Durance", ["le Rhône"], []),
    ("provence_corse", "La Provence et la Corse", ["le Var", "l'Argens", "l'Arc>mer", "le Golo", "le Tavignano"], []),
    ("languedoc", "Le Languedoc et le Roussillon", ["l'Aude", "l'Hérault", "l'Orb", "la Têt", "l'Agly", "le Vidourle", "le Tech"], []),
    ("garonne", "La Garonne", ["la Garonne"], []),
    ("dordogne_charente", "La Dordogne et la Charente", ["la Dordogne", "la Charente", "la Seudre"], []),
    ("adour", "L'Adour et les Landes", ["l'Adour", "la Leyre"], [])]
if ZONES_DEM:
    dans = set(LISTE); cible, mer = {}, {}
    for g in LISTE:                                                # en aval de son propre lit : le premier cours d'eau du jeu, puis la mer
        c = CEL[OFF[g]:OFF[g + 1]]; cur = c[qui[c] == g][-1]; cible[g] = None
        while dr.flat[cur] >= 0:
            cur = cur + DI[dr.flat[cur]] * W + DJ[dr.flat[cur]]; q = qui[cur]
            if cible[g] is None and q >= 0 and groupe[q] in dans and groupe[q] != g: cible[g] = groupe[q]
        i, j = divmod(int(cur), W); lon, lat = LL(X0 + (j + 0.5) * RES, Y1 - (i + 0.5) * RES)
        mer[g] = "mer du Nord" if i in (0, H - 1) or j in (0, W - 1) or (lat > 50.95 and lon > 1.6) else "Manche" if lat >= 48.45 else "Atlantique" if lon < 1.0 else "Méditerranée"
    for n_, c_ in CIBLE.items():
        g, gc = [next((g for g in LISTE if NOMS[g] == x), None) for x in (n_, c_)]
        if g is not None and gc is not None: cible[g] = gc; mer[g] = mer[gc]
    planche = {}
    for g in LISTE:
        a = g
        while a is not None and g not in planche:
            planche.update({g: z for z, zo in enumerate(ZONES) if NOMS[a] in zo[2] or f"{NOMS[a]}|{mer[a]}" in zo[2] or (cible[a] is None and NOMS[a] + ">mer" in zo[2])}); a = cible[a]
    troncs = {n for zo in ZONES for n in zo[3]}; PLANCHES = []    # un tronc partagé (la Loire, la Seine, le Rhône) ne décide pas du cadrage
    for z, (cle, titre, _, aussi) in enumerate(ZONES):
        membres = [g for g in LISTE if planche.get(g) == z]; cs = []
        for g in membres:
            for k in np.flatnonzero(groupe == g) if NOMS[g] not in troncs else (): c = CEL[OFF[k]:OFF[k + 1]]; c = c[qui[c] == k]; cs.append(c[en_france(c)])
        cs = np.concatenate(cs); x, y = X0 + (cs % W + 0.5) * RES, Y1 - (cs // W + 0.5) * RES; m_ = max(15000.0, 0.06 * max(np.ptp(x), np.ptp(y)))
        w_ = max(np.ptp(x) + 2 * m_, (np.ptp(y) + 2 * m_) / ASPECT); h_ = w_ * ASPECT; xc = float(np.clip((x.min() + x.max()) / 2, X0 + w_ / 2, X1 - w_ / 2)); yc = float(np.clip((y.min() + y.max()) / 2, Y0 + h_ / 2, Y1 - h_ / 2))
        if ZONES_DEM == "toutes" or cle in ZONES_DEM.split(","): PLANCHES.append((cle, titre, set(membres) | {g for g in LISTE if NOMS[g] in aussi}, (xc - w_ / 2, yc - h_ / 2, xc + w_ / 2, yc + h_ / 2)))
        print(f"   {titre} : {len(membres) + len(aussi)} cours d'eau · {w_ / 1000:.0f} km de large", flush=True)
    print("   sans planche : " + (", ".join(NOMS[g] for g in LISTE if g not in planche) or "aucun"), flush=True)
    NOM_CAHIER = f"out/france/muette_cahier_{FORMAT}{SUFFIXE}"; PDF_Q, PDF_C = PdfPages(NOM_CAHIER + ".pdf"), PdfPages(NOM_CAHIER + "_corrige.pdf")
FR_LOC = [q for q in getattr(france.simplify(4000), "geoms", [france]) if q.area > 2e8]   # la France du petit plan de situation

# --- chaque planche : sa vue, ce qui est tracé, les rubans, la page ---------------------------------------------------------------------
for iz, (CLE_Z, TITRE_Z, JEU, (VX0, VY0, VX1, VY1)) in enumerate(PLANCHES):
    MPP = (VX1 - VX0) / (mw * F * PMM); ECHELLE = (VX1 - VX0) / (mw * F / 1000); CADRE_M = sbox(VX0, VY0, VX1, VY1)   # mètres de terrain par point de papier ; échelle de la carte
    print(f"{TITRE_Z or f'niveau {NIVEAU}'} · {FORMAT} · 1 : {ECHELLE:,.0f} · rubans de {H_RUBAN:g} mm · un trait dès {SEUIL:g} km²".replace(",", " "), flush=True)
    principal = {g: max(np.flatnonzero(groupe == g), key=lambda k: long_fr[k]) for g in JEU}   # d'une rivière en plusieurs morceaux, celui qui porte le ruban : le plus long en France
    du_jeu = np.isin(groupe, list(JEU))[np.maximum(qui, 0)] & (qui >= 0)   # les cellules du lit d'un cours d'eau à nommer, hors de France aussi
    vue_m = np.zeros((H, W), bool); vue_m[max(int((Y1 - VY1) / RES) - 30, 0):int((Y1 - VY0) / RES) + 30, max(int((VX0 - X0) / RES) - 30, 0):int((VX1 - X0) / RES) + 30] = True   # la vue, et 3 km autour
    # --- ce qui est tracé, épaisseurs, grilles d'occupation ------------------------------------------------------------------------------
    pres = np.repeat(np.repeat(pres_fr, 4, 0), 4, 1)[:H, :W]
    montre = vue_m & (dr >= 0) & (((acc >= SEUIL) & pres) | (du_jeu.reshape(H, W) & (acc >= min(SEUIL, 25.0)))); del pres   # les cours d'eau de France ; ceux du jeu en entier, de leur source à la mer
    L_MIN = 0.26 * KT; FILET = 0.10 * KT; EXPO = np.log((L_MAX - FILET) / L_MIN) / np.log(117700 / SEUIL)
    def largeur(a): return FILET + L_MIN * (np.maximum(a, SEUIL) / SEUIL) ** EXPO   # points : du premier trait au fleuve
    def carte_ij(i, j): return X0 + (np.asarray(j) + 0.5) * RES, Y1 - (np.asarray(i) + 0.5) * RES   # centre d'une cellule -> Lambert-93
    GR = 0.5                                                          # grilles de la carte, au demi-point : la place prise par les noms et les rubans, la plus grande surface drainée par case
    GW, GH = int(mw * F * PMM / GR) + 1, int(mh * F * PMM / GR) + 1; occupe = np.zeros((GH, GW), bool); AMAX = np.zeros((GH, GW), "f4")
    def g_xy(x, y): return ((np.asarray(x) - VX0) / MPP / GR).astype(int), ((VY1 - np.asarray(y)) / MPP / GR).astype(int)
    S = np.flatnonzero(montre); sx, sy = carte_ij(*np.divmod(S, W)); gx, gy = g_xy(sx, sy); dedans = (gx >= 0) & (gx < GW) & (gy >= 0) & (gy < GH); np.maximum.at(AMAX, (gy[dedans], gx[dedans]), acc.flat[S][dedans])
    JG = np.zeros((GH, GW), bool); q_ = dedans & du_jeu[S]; JG[gy[q_], gx[q_]] = True   # les cases où passe un cours d'eau du jeu
    DISQUES = {}
    def disque(r):
        if r not in DISQUES: o = np.arange(-r, r + 1); DISQUES[r] = (o[:, None] ** 2 + o[None] ** 2) <= r * r
        return DISQUES[r]
    def libre(gx, gy, r):
        d = disque(r)
        for x, y in zip(gx, gy):
            if x - r < 0 or y - r < 0 or x + r >= GW or y + r >= GH: return False
            if (occupe[y - r:y + r + 1, x - r:x + r + 1] & d).any(): return False
        return True
    def marque(gx, gy, r):
        d = disque(r)
        for x, y in zip(gx, gy):
            if r <= x < GW - r and r <= y < GH - r: occupe[y - r:y + r + 1, x - r:x + r + 1] |= d
    def dessous(x, y, r_pt):                                           # plus grande surface drainée qui passe sous un texte ou un ruban
        r = int(np.ceil(r_pt / GR)); m = 0.0
        for gx, gy in zip(*g_xy(x, y)): m = max(m, float(AMAX[max(gy - r, 0):gy + r + 1, max(gx - r, 0):gx + r + 1].max(initial=0)))
        return m
    def sur_le_jeu(x, y, r_pt):                                        # un cours d'eau du jeu passe-t-il sous le ruban ?
        r = int(np.ceil(r_pt / GR)); return any(JG[max(gy - r, 0):gy + r + 1, max(gx - r, 0):gx + r + 1].any() for gx, gy in zip(*g_xy(x, y)))
    CACHE = {}
    def glyphe(ch, style, t):
        k = (ch, style, t)
        if k not in CACHE: CACHE[k] = TextPath((0, 0), ch, size=t, prop=police(style, t))
        return CACHE[k]
    def avances(s, style, t):
        fp = police(style, t); w = [text_to_path.get_text_width_height_descent(s[:k], fp, ismath=False)[0] if k else 0 for k in range(len(s) + 1)]
        return np.array(w[:-1]), np.diff(w)
    glyphes = []                                                       # (chemin de la lettre en mètres, sorte, épaisseur du halo en points)
    def pose(s, style, t, cx, cy, ang, adv, sorte, halo=0.0):
        for ch, x, y, a, av in zip(s, cx, cy, ang, adv):
            if ch == " ": continue
            g = glyphe(ch, style, t); v = g.vertices - [av / 2, 0.33 * t]; c, si_ = np.cos(a), np.sin(a)
            glyphes.append((Path(np.c_[v[:, 0] * c - v[:, 1] * si_, v[:, 0] * si_ + v[:, 1] * c] * MPP + [x, y], g.codes), sorte, halo))
    def a_plat(s, style, t, x, y, esp=0.0, ancre="c"):                 # texte droit : centres des lettres, selon l'ancrage (g, c, d)
        pen, adv = avances(s, style, t); pen = pen + esp * t * np.arange(len(s)); L = pen[-1] + adv[-1]; return x + (pen + adv / 2 - {"g": 0, "c": L / 2, "d": L}[ancre]) * MPP, np.full(len(s), float(y)), adv

    # --- mers, pays voisins et villes : des repères, posés avant les rubans, qui les contournent --------------------------------------------
    REPERES = [("MANCHE", 0.25, 0.865, "mer", 9.5), ("OCÉAN", 0.095, 0.507, "mer", 9.5), ("ATLANTIQUE", 0.095, 0.477, "mer", 9.5), ("MER MÉDITERRANÉE", 0.745, 0.085, "mer", 9.5),
               ("BELGIQUE", 0.610, 0.940, "pays", 7.2), ("ALLEMAGNE", 0.877, 0.830, "pays", 7.2), ("SUISSE", 0.826, 0.551, "pays", 7.2), ("ITALIE", 0.876, 0.376, "pays", 7.2),
               ("ESPAGNE", 0.138, 0.118, "pays", 7.2), ("ROYAUME-UNI", 0.36, 0.985, "pays", 7.2)]
    for s, fx, fy, sorte, t in REPERES:                                # en fractions de la grille de la France
        if not (VX0 < X0 + fx * (X1 - X0) < VX1 and VY0 < Y0G + fy * (Y1G - Y0G) < VY1): continue
        t *= KT; st = "medium_italique" if sorte == "mer" else "medium"; cx, cy, adv = a_plat(s, st, t, X0 + fx * (X1 - X0), Y0G + fy * (Y1G - Y0G), 0.35)
        pose(s, st, t, cx, cy, np.zeros(len(s)), adv, sorte); marque(*g_xy(cx, cy), int((0.55 * t + 1) / GR))
    VILLES = next(ast.literal_eval(n.value) for n in ast.parse(open("cartes/france/carte.py").read()).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "VILLES")   # les villes de l'affiche
    V_STYLE = {1: ("demi", 6.8, 1.55), 2: ("demi", 5.9, 1.25), 3: ("medium", 5.2, 1.0), 4: ("medium", 4.8, 0.85)}      # (police, taille, rayon du rond) en points
    ronds = []
    for nom, lon, lat, niv in VILLES:
        x, y = L93(lon, lat); i, j = int((Y1 - y) / RES), int((x - X0) / RES)
        if niv > NIVEAU_VILLES or not (0 <= i < H and 0 <= j < W and fr[i, j]): continue   # les villes de France seulement
        st, t, r = V_STYLE[niv]; t *= KT; r *= KT; e_ = (r + 0.40 * t) * MPP; h_ = (r + 0.62 * t) * MPP; choix = None
        for ancre, ox, oy in (("g", e_, 0), ("d", -e_, 0), ("g", 0.5 * r * MPP, h_), ("g", 0.5 * r * MPP, -h_), ("d", -0.5 * r * MPP, h_), ("d", -0.5 * r * MPP, -h_), ("c", 0, h_), ("c", 0, -h_)):
            cx, cy, adv = a_plat(nom, st, t, x + ox, y + oy, 0.02, ancre); gx, gy = g_xy(cx, cy); rr = int(np.ceil((0.5 * t + 0.6) / GR))
            if not libre(gx, gy, rr): continue
            gene = dessous(cx, cy, 0.8 * t)                             # on prend la place qui recouvre le plus petit cours d'eau
            if choix is None or gene < choix[0]: choix = (gene, cx, cy, adv, gx, gy, rr)
            if not gene: break
        if choix: _, cx, cy, adv, gx, gy, rr = choix; marque(gx, gy, rr); marque(*g_xy([x], [y]), int(np.ceil((r + 0.8) / GR))); ronds.append((x, y, r)); pose(nom, st, t, cx, cy, np.zeros(len(nom)), adv, "ville", 0.34 * t)

    # --- les rubans vides, du plus grand cours d'eau au plus petit ------------------------------------------------------------------------
    vides, liens, faits = [], [], set()                                # (nom, tracé du ruban, hauteur en points) ; (point du lit, bord du ruban) pour un ruban posé à côté ; ceux qui ont leur ruban
    LETTRE = 0.42                                                      # largeur prévue pour une lettre écrite à la main, en hauteurs de ruban ; une lettre de marge à chaque bout
    def remplit(nom, px, py, ang, hr, Lm):                             # garde le ruban, et écrit le nom au milieu pour le corrigé, lu de gauche à droite
        marque(*g_xy(px, py), int(np.ceil((hr / 2 + 1.0) / GR))); vides.append((nom, np.c_[px, py], hr))
        if px[-1] < px[0] - 0.3 * Lm: px, py, ang = px[::-1], py[::-1], ang[::-1] + np.pi
        t = round(0.50 * hr, 1); pen, adv = avances(nom, "demi_italique", t); f = min(1.0, 0.92 * Lm / MPP / (pen[-1] + adv[-1]))
        if f < 1: t = round(t * f, 1); pen, adv = avances(nom, "demi_italique", t)
        d = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(py)))]; sc = Lm / 2 + (pen + adv / 2 - (pen[-1] + adv[-1]) / 2) * MPP
        pose(nom, "demi_italique", t, np.interp(sc, d, px), np.interp(sc, d, py), np.interp(sc, d, ang), adv, "corrige")
    def ruban_dans_le_lit(nom, c, x, y, ok, hr, lisse):                # un ruban de hr points de haut, assez long pour écrire le nom à la main, couché dans le lit du cours d'eau
        Lm = (len(nom) + 2) * LETTRE * hr * MPP; sig = max(2.0, lisse * hr * MPP / RES); xs = gaussian_filter1d(x, sig, mode="nearest"); ys = gaussian_filter1d(y, sig, mode="nearest")
        s = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]; S_ = s[-1]; bons = np.nonzero(ok)[0]
        if not bons.size or Lm + hr * MPP > 0.5 * (s[bons[-1]] - s[bons[0]]): return False   # il cacherait plus de la moitié du cours d'eau : le ruban ira à côté
        mauvais = np.r_[0, np.cumsum(~ok)]; milieu = (s[bons[0]] + s[bons[-1]]) / 2; debuts = np.arange(0, S_ - Lm, max(Lm / 12, 2 * RES)); r = int(np.ceil((hr / 2 + 1.0) / GR))
        for s0 in debuts[np.argsort(np.abs(debuts + Lm / 2 - milieu))]:
            k0, k1 = np.searchsorted(s, [s0, s0 + Lm]); k1 = min(k1, len(s) - 1)
            if mauvais[k1 + 1] - mauvais[k0] > 0: continue             # hors du trait, hors de France ou dans le lit d'un plus grand
            ss = np.linspace(s0, s0 + Lm, max(8, int(Lm / (0.25 * hr * MPP)))); px, py = np.interp(ss, s, xs), np.interp(ss, s, ys); ang = np.unwrap(np.arctan2(np.gradient(py), np.gradient(px)))
            if np.ptp(ang) > 1.0 or np.hypot(x[k0:k1 + 1] - xs[k0:k1 + 1], y[k0:k1 + 1] - ys[k0:k1 + 1]).max() > 0.5 * hr * MPP: continue   # trop courbe pour y écrire, ou la rivière sortirait du ruban
            amax = acc.flat[c[k0:k1 + 1]].max()
            if not libre(*g_xy(px, py), r) or dessous(px, py, 0.5 * hr) > max(1.6 * amax, amax + 20): continue   # un cours d'eau bien plus grand passerait dessous
            remplit(nom, px, py, ang, hr, Lm); return True
        return False
    def ruban_a_cote(nom, c, x, y, ok, hr, _):                         # le cours d'eau est trop court ou trop sinueux pour son ruban : le ruban se pose à plat, à côté, relié au lit par un trait
        h = hr * MPP; Lm = (len(nom) + 2) * LETTRE * h; bons = np.nonzero(ok)[0]; r = int(np.ceil((hr / 2 + 1.0) / GR)); n = max(8, int(Lm / (0.25 * h))); choix = None
        places = [(cote * (Lm / 2 + (0.5 + e_) * h), dy * h) for e_ in (0.35, 0.9, 1.6) for cote in (1, -1) for dy in (0, 0.5, -0.5)]                      # à droite ou à gauche du point d'attache,
        places += [(dx * Lm / 2, cote * (0.5 + e_) * h) for e_ in (0.35, 0.9, 1.6, 2.5, 3.6, 5.0, 7.0, 9.5) for cote in (1, -1) for dx in (0, 0.5, -0.5, 1, -1)]   # au-dessus ou au-dessous
        for qa, part_ in enumerate((0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.1, 0.9) if bons.size else ()):   # le point d'attache : vers le milieu du lit, là où aucun nom n'est posé
            k = bons[int(part_ * (len(bons) - 1))]; xa, ya = x[k], y[k]
            if not libre(*g_xy([xa], [ya]), 2): continue
            for ox, oy in places:
                px, py = np.linspace(xa + ox - Lm / 2, xa + ox + Lm / 2, n), np.full(n, ya + oy)
                if not libre(*g_xy(px, py), r): continue
                xl = float(np.clip(xa, px[0], px[-1])); long_ = np.hypot(xl - xa, oy); nl = max(4, int(long_ / (1.5 * MPP))); lx, ly = np.linspace(xa, xl, nl), np.linspace(ya, ya + oy, nl)
                if not libre(*g_xy(lx, ly), 1): continue                # le trait d'attache ne passe sous aucun autre ruban
                cout = 0.6 * np.log10(max(dessous(px, py, 0.5 * hr), SEUIL) / SEUIL) + 1.5 * sur_le_jeu(px, py, 0.5 * hr) + 0.3 * long_ / h + 0.2 * qa   # ni sur un cours d'eau du jeu, ni loin du lit, ni loin de son milieu
                if choix is None or cout < choix[0]: choix = (cout, px, py, lx, ly)
        if choix is None: return False
        _, px, py, lx, ly = choix; liens.append(((lx[0], ly[0]), (lx[-1], ly[-1]))); marque(*g_xy(lx, ly), 2); remplit(nom, px, py, np.zeros(n), hr, Lm); return True
    ESSAIS = ((ruban_dans_le_lit, 1, 0.6), (ruban_dans_le_lit, 1, 1.0), (ruban_dans_le_lit, 0.88, 0.6), (ruban_a_cote, 1, 0), (ruban_a_cote, 0.85, 0), (ruban_a_cote, 0.72, 0))   # (façon, taille, lissage du tracé)
    pris = np.zeros(H * W, bool); HR = H_RUBAN * PMM                   # pris : cellules déjà attribuées à un cours d'eau plus important
    for k in ORDRE:
        c = CEL[OFF[k]:OFF[k + 1]]; ok = montre.flat[c] & ~pris[c] & en_france(c); pris[c] = True; g = groupe[k]
        if g in JEU and principal[g] == k and ok.any():
            x, y = carte_ij(*np.divmod(c, W))
            if any(f_(NOMS[k], c, x, y, ok, HR * q_, li) for f_, q_, li in ESSAIS): faits.add(g)
    print(f"{len(faits)} rubans sur {len(JEU)}, dont {len(liens)} à côté du lit · {len(ronds)} villes" + "".join(f" · sans ruban : {', '.join(l)}" for l in [[NOMS[g] for g in JEU if g not in faits]] if l) + f" · {time.time() - t0:.0f} s", flush=True)

    # --- la page -------------------------------------------------------------------------------------------------------------------------
    fig = plt.figure(figsize=(PAGE[0] / 25.4, PAGE[1] / 25.4), facecolor=BLANC)
    pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, LP); pg.set_ylim(0, HP)             # la maquette, en millimètres de l'A3
    ax = fig.add_axes([MX0 / LP, MY0 / HP, mw / LP, mh / HP]); ax.set_axis_off(); ax.set_xlim(VX0, VX1); ax.set_ylim(VY0, VY1)   # la carte, en Lambert-93
    mm = lambda t: t * 25.4 / 72                                      # points -> millimètres
    def texte(x, y, s, style="regular", t=7.2, coul=ENCRE, **kw): return pg.text(x, y, s, fontproperties=police(style, t * F), color=coul, **{"va": "baseline", "zorder": 9, **kw})
    def larg_mm(s, style, t): return mm(text_to_path.get_text_width_height_descent(s, police(style, t), False)[0])
    def para(x, y, s, l, style="regular", t=7.2, coul=ENCRE, inter=1.34):   # écrit un paragraphe coupé à la largeur l (mm de la maquette) ; rend la ligne de base suivante
        cur = ""
        for mot in [m for m in s.split(" ") if m] + [None]:
            essai = (cur + " " + mot).strip() if mot else None
            if mot is None or (cur and larg_mm(essai, style, t) > l): texte(x, y, cur, style, t, coul); y -= mm(t) * inter; cur = mot
            else: cur = essai
        return y
    def chemins(g):                                                    # polygones (avec leurs trous) -> chemins
        return [Path.make_compound_path(*[Path(np.asarray(r_.coords), closed=True) for r_ in (p_.exterior, *p_.interiors)]) for p_ in (orient(q, 1.0) for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and not q.is_empty)]
    def dessine(ps, z_, **kw):
        for q in range(0, len(ps), 300): ax.add_patch(PathPatch(Path.make_compound_path(*ps[q:q + 300]), zorder=z_, **kw))
    ax.add_patch(Rectangle((VX0, VY0), VX1 - VX0, VY1 - VY0, facecolor=MER, edgecolor="none", zorder=0))
    dessine([p for g in terres for p in chemins(g.intersection(CADRE_M).simplify(150 if ZONES_DEM else 300))], 1, facecolor=VOISIN, edgecolor=COTE, lw=0.3 * KT, joinstyle="round")
    dessine(chemins(france.intersection(CADRE_M)), 2, facecolor=FRANCE, edgecolor=COTE, lw=0.5 * KT, joinstyle="round")

    # --- l'eau : les cellules tracées sont enchaînées en lignes, lissées, d'une confluence à l'autre -------------------------------------
    pos = np.full(H * W, -1, np.int32); pos[S] = np.arange(S.size); d = dr.flat[S]; aval = pos[np.clip(S + DI[d] * W + DJ[d], 0, H * W - 1)]; del pos   # l'aval de chaque cellule tracée (-1 : la mer, ou plus rien)
    deg = np.bincount(aval[aval >= 0], minlength=S.size); al, dl = aval.tolist(), deg.tolist(); sa = acc.flat[S]; sj = du_jeu[S]; lots = {}
    for q in np.flatnonzero(deg != 1).tolist():                        # une ligne part de chaque source et de chaque confluence, et s'arrête à la confluence suivante
        ch = [q]; n = al[q]
        while n >= 0:
            ch.append(n)
            if dl[n] != 1: break
            n = al[n]
        if len(ch) < 2: continue
        ch = np.array(ch); sig = float(np.clip(0.8 * largeur(sa[ch[0]]) * MPP / RES, 2.0, 20.0)); x, y = gaussian_filter1d(sx[ch], sig, mode="nearest"), gaussian_filter1d(sy[ch], sig, mode="nearest");   # lissage à la mesure du trait : pas de méandre plus étroit que lui
        x[[0, -1]], y[[0, -1]] = sx[ch[[0, -1]]], sy[ch[[0, -1]]]
        cle = np.clip(np.floor(np.log10(sa[ch[:-1]]) * 8), 0, 60).astype(int) * 2 + sj[ch[:-1]]; b = np.r_[0, np.flatnonzero(np.diff(cle)) + 1, len(cle)]   # même épaisseur, même sorte
        for b0, b1 in zip(b[:-1], b[1:]): ii = np.r_[np.arange(b0, b1, 3), b1]; lots.setdefault(int(cle[b0]), []).append(np.c_[x[ii], y[ii]])
    for cle, lot in sorted(lots.items()):                              # les cours d'eau du jeu en bleu soutenu, par-dessus les autres, plus pâles
        ax.add_collection(LineCollection(lot, colors=COURS if cle % 2 else PALE, linewidths=float(largeur(10 ** ((cle // 2 + 0.5) / 8))), capstyle="round", joinstyle="round", zorder=3 + 0.2 * (cle % 2)))
    print(f"{S.size:,} cellules en {sum(len(l) for l in lots.values()):,} lignes · {time.time() - t0:.0f} s".replace(",", " "), flush=True)
    dessine([p for g in lacs for p in chemins(g)], 3.4, facecolor=LAC, edgecolor=LAC, lw=0.2 * KT, joinstyle="round")
    dessine([p for p, s_, _ in glyphes if s_ == "mer"], 4, facecolor="#6f8fae", edgecolor="none"); dessine([p for p, s_, _ in glyphes if s_ == "pays"], 4, facecolor="#a09a92", edgecolor="none")
    for ep, coul in ((1.9 * KT, BLANC), (0.8 * KT, COURS)) if liens else (): ax.add_collection(LineCollection(liens, linewidths=ep, colors=coul, capstyle="round", zorder=5 - ep / 10))   # le trait d'attache, et son point sur le lit
    if liens: ax.scatter([l[0][0] for l in liens], [l[0][1] for l in liens], s=(2.8 * KT) ** 2, facecolor=COURS, edgecolor=BLANC, linewidth=0.6 * KT, zorder=4.95)
    for ep, coul in ((0.0, COURS), (1.3 * KT, BLANC)): ax.add_collection(LineCollection([v[1] for v in vides], linewidths=[v[2] - ep for v in vides], colors=coul, capstyle="round", joinstyle="round", zorder=5 + ep / 10))   # les rubans : blancs, cernés de bleu
    lot = [(p, h_) for p, s_, h_ in glyphes if s_ == "ville"]          # les villes : halo clair, puis encre
    for hw in sorted({h_ for _, h_ in lot}): dessine([p for p, h_ in lot if h_ == hw], 6, facecolor="none", edgecolor=FRANCE, lw=hw, joinstyle="round")
    dessine([p for p, _ in lot], 7, facecolor=ENCRE, edgecolor="none")
    ax.scatter([r_[0] for r_ in ronds], [r_[1] for r_ in ronds], s=[(2 * r_[2]) ** 2 for r_ in ronds], facecolor=BLANC, edgecolor=ENCRE, linewidth=0.5 * KT, zorder=6.5)
    ax.add_patch(Rectangle((VX0, VY0), VX1 - VX0, VY1 - VY0, fill=False, edgecolor=ENCRE, lw=0.5 * F, zorder=20, clip_on=False))

    # --- le titre, la règle du jeu et les noms à placer -----------------------------------------------------------------------------------
    HAUT = HP - marge; COMPTE = f"{len(vides)} {['fleuves', 'rivières', 'cours d’eau'][NIVEAU - 1]} à retrouver"; TITRE = (TITRE_Z or COMPTE).replace("’", "'"); XE = MX1 - (23.0 if ZONES_DEM else 0.0); tt = 25.0
    while larg_mm(TITRE.upper(), "demi", tt) > XE - MX0: tt *= 0.97
    texte(MX0 - 0.3, HAUT - 8.6, TITRE.upper(), "demi", tt)
    SOUS = f"Carte muette {iz + 1} sur {len(PLANCHES)} · {COMPTE.replace('’', chr(39))}" if ZONES_DEM else f"Carte muette, niveau {NIVEAU} sur 3"
    sous_titre = texte(MX0, HAUT - 15.2, SOUS + " · écris dans chaque ruban blanc le nom du cours d'eau", "regular", 9.6 if not ZONES_DEM else 8.6, GRIS)
    KM = 200 if VX1 - VX0 > 800e3 else 100 if VX1 - VX0 > 380e3 else 50; lg = KM * 1000 / (VX1 - VX0) * mw; ey = HAUT - 15.2   # l'échelle graphique, à sa longueur exacte sur la page imprimée à 100 %
    pg.plot([XE - lg, XE], [ey, ey], color=ENCRE, lw=0.6 * F, solid_capstyle="butt", zorder=9)
    for v in (0, KM // 2, KM): pg.plot([XE - lg + v / KM * lg] * 2, [ey, ey + 1.2], color=ENCRE, lw=0.6 * F, solid_capstyle="butt", zorder=9); texte(XE - lg + v / KM * lg, ey + 2.4, f"{v} km" if v == KM else str(v), "regular", 6.2, GRIS, ha="center" if v < KM else "right")
    if ZONES_DEM:                                                      # le plan de situation : où est la planche en France
        loc = fig.add_axes([(MX1 - 19.0) / LP, (HAUT - 18.8) / HP, 19.0 / LP, 19.0 * ASPECT_F / HP]); loc.set_axis_off(); loc.set_xlim(X0, X1); loc.set_ylim(VY0F, VY1F)
        loc.add_patch(PathPatch(Path.make_compound_path(*[p_ for q in FR_LOC for p_ in chemins(q)]), facecolor=FRANCE, edgecolor=COTE, lw=0.3 * F, joinstyle="round"))
        loc.add_patch(Rectangle((VX0, VY0), VX1 - VX0, VY1 - VY0, facecolor=COURS, alpha=0.18, edgecolor="none")); loc.add_patch(Rectangle((VX0, VY0), VX1 - VX0, VY1 - VY0, fill=False, edgecolor=COURS, lw=0.8 * F, clip_on=False))
    LY = MY0 - 7.0; CW = 0.23 * mw; texte(MX0, LY, "LA RÈGLE DU JEU", "demi", 7.4)
    y = para(MX0, LY - 4.8, "Chaque ruban blanc attend le nom d'un cours d'eau, tracé en bleu foncé : le ruban est couché dans son lit, ou relié à lui par un trait.", CW, "regular", 6.8, ENCRE, 1.32) - 1.2
    y = para(MX0, y, "Écris-y son nom, puis coche-le dans la liste. Un ruban long attend un nom long.", CW, "regular", 6.8, ENCRE, 1.32) - 1.2
    para(MX0, y, "Des indices : la ville où il passe, la mer où il arrive, la rivière qu'il rejoint." + (" Les cours d'eau en bleu pâle ne sont pas demandés ici." if ZONES_DEM else ""), CW, "regular", 6.8, GRIS, 1.32)
    if AIDE:                                                           # les noms à placer, par ordre alphabétique (sans l'article), chacun avec sa case à cocher : les lettres les plus grandes qui tiennent
        cle = lambda n: unicodedata.normalize("NFD", re.sub(r"^(la |le |les |l')", "", n).lower()).encode("ascii", "ignore")
        liste = sorted((v[0] for v in vides), key=cle); XL = MX0 + CW + 10.0; texte(XL, LY, "LES NOMS À PLACER", "demi", 7.4); y0 = LY - 5.6; dispo = y0 - (marge + 7.0); t = 10.0
        while True:
            il = mm(t) * 1.55; nl = int(dispo / il) + 1; nc = -(-len(liste) // nl); lc = max(larg_mm(n, "regular", t) for n in liste) + 1.25 * mm(t) + 4.0
            if nc * lc <= MX1 - XL + 4.0 or t * F < 5.2: break
            t *= 0.95
        nc = max(nc, min(len(liste) // 5, int((MX1 - XL + 4.0) / (lc + 6.0)))) or 1; nl = -(-len(liste) // nc); pas = min(lc + 6.0, (MX1 - XL + 4.0) / nc); cote = 0.66 * mm(t)   # au moins cinq noms par colonne
        for q, n in enumerate(liste):
            x_, y_ = XL + (q // nl) * pas, y0 - (q % nl) * il; texte(x_ + cote + 0.55 * mm(t), y_, n, "regular", t)
            pg.add_patch(Rectangle((x_, y_ - 0.04 * cote), cote, cote, facecolor=BLANC, edgecolor=ENCRE, lw=0.35 * F, zorder=9))
    texte(MX0, marge + 0.6, "Eau calculée sur le relief : IGN, RGE ALTI® et Copernicus DEM GLO-90 · Noms : IGN, BD TOPO® · Côtes et lacs : Natural Earth · Lacs en eau : ESA WorldCover 2021, CC BY 4.0 · "
          "Projection Lambert-93", "regular", 5.0, GRIS)

    # --- fichiers : la carte à remplir, puis son corrigé (les noms dans les rubans) ---------------------------------------------------------
    nom = NOM_CAHIER if ZONES_DEM else f"out/france/muette_N{NIVEAU}_{FORMAT}{SUFFIXE}"
    for fin_ in ("", "_corrige"):
        if fin_: dessine([p for p, s_, _ in glyphes if s_ == "corrige"], 7, facecolor=TEXTE, edgecolor="none"); sous_titre.set_text(SOUS + " · corrigé")
        if ZONES_DEM: (PDF_C if fin_ else PDF_Q).savefig(fig); fig.savefig(f"{nom}_{iz + 1:02d}_{CLE_Z}_apercu.png", dpi=1500 / (PAGE[1] / 25.4)) if fin_ else None
        else: fig.savefig(nom + fin_ + ".pdf", metadata={"Title": TITRE.capitalize() + (" : corrigé" if fin_ else "")}); fig.savefig(nom + fin_ + "_apercu.png", dpi=2400 / (PAGE[1] / 25.4))
    plt.close(fig)
if ZONES_DEM: PDF_Q.close(); PDF_C.close()
print(f"ok {NOM_CAHIER if ZONES_DEM else nom}.pdf et son corrigé · {time.time() - t0:.0f} s", flush=True)
