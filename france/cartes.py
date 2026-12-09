"""De la goutte à la mer : le jeu de cartes des chaînes de confluence, à imprimer en A4, au dessin épuré.

    python france/cartes.py   ->  france/out/cartes_confluences.pdf (la règle, six planches de neuf cartes, le dos des cartes)

54 cartes de 63 × 88 mm : 4 mers et 50 cours d'eau (les dix fleuves de la carte muette, la Maine, puis les plus grands bassins en
France : voir france/muette.py). Chaque carte montre le cours d'eau sur une petite France, son chemin jusqu'à la mer, et dit où il se
jette : dans le premier cours d'eau du jeu que son eau rencontre en aval (france/ecoulements.py, CADRE=1), ou dans la mer. On joue en
posant chaque carte contre celle où elle se jette : le Loir, la Sarthe, la Maine, la Loire, l'océan Atlantique.

Variables : N (nombre de cours d'eau, 50 par défaut ; avec les 4 mers, un multiple de 9 remplit les planches) · SUFFIXE du fichier.
"""
import json, os, sys, time
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import text_to_path
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter1d, binary_dilation
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

N = int(os.environ.get("N", 50)); SUFFIXE = os.environ.get("SUFFIXE", "")
RES = 100; X0, X1, Y0G, Y1G = 96000, 1248000, 6036000, 7128000          # la grille de la France et le cadre de l'eau calculée : ceux de l'affiche (carte.py)
PN, PS = 30000 // RES, 75000 // RES; Y0, Y1 = Y0G - PS * RES, Y1G + PN * RES; W, H = (X1 - X0) // RES, (Y1G - Y0G) // RES + PN + PS; VY0, VY1 = Y0G - 8000, Y1G + 8000
LP, HP, CW, CH = 210.0, 297.0, 63.0, 88.0; BX, BY = (LP - 3 * CW) / 2, (HP - 3 * CH) / 2   # la page A4 et la carte, en millimètres ; neuf cartes par planche, sans intervalle
CMW = 52.0; CMH = CMW * (VY1 - VY0) / (X1 - X0)                    # la petite France d'une carte
FRANCE, COTE, COURS, MOYEN, PALE, ENCRE, GRIS, TEXTE, TRAIT = "#f7f0de", "#a8a89c", "#1c58b5", "#6f9ad6", "#c3d5ee", "#1c2733", "#56606a", "#0b3470", "#b9b9b9"
MERS = {"Atlantique": ("l'océan Atlantique", "vers l'Atlantique", "#a9cbe8"), "Manche": ("la Manche", "vers la Manche", "#f1d6a8"),
        "mer du Nord": ("la mer du Nord", "vers la mer du Nord", "#e6b0a2"), "Méditerranée": ("la mer Méditerranée", "vers la Méditerranée", "#a8dbc8")}   # (nom, versant, teinte) : les teintes de l'affiche
P = "france/data/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
TR = from_origin(X0, Y1, RES, RES); LL = Transformer.from_crs(2154, 4326, always_xy=True).transform
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1]); t0 = time.time(); os.makedirs("france/out", exist_ok=True)

# --- l'eau calculée, les noms, et les cours d'eau du jeu (le même choix que la carte muette, plus la Maine) -------------------------
reg = [shape(f["geometry"]) for f in json.load(open("france/data/regions.json"))["features"]]
france = unary_union([g.simplify(1500) for g in reg]).buffer(0); france = [orient(p, 1.0) for p in getattr(france, "geoms", [france]) if p.area > 5e7]   # sans les îles de moins de 50 km²
fr = rasterize([(g, 1) for g in reg], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
pres_fr = binary_dilation(fr[::4, ::4], iterations=5); en_france = lambda c: pres_fr[c // W // 4, c % W // 4]; del fr   # en France, ou à 2 km de la frontière (le Rhin)
acc = np.load(f"france/data/acc_cadre_{RES}m.npy"); dr = np.load(f"france/data/dir_cadre_{RES}m.npy"); assert acc.shape == (H, W), acc.shape
d = np.load(f"france/data/noms_cadre_{RES}m.npz"); NOMS, OFF, CEL = list(d["noms"]), d["off"], d["cel"]
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); ORDRE = np.lexsort((-np.diff(OFF), -BV))
FLEUVES = ["la Loire", "la Seine", "la Garonne", "le Rhône", "le Rhin", "la Meuse", "l'Adour", "la Charente", "la Vilaine", "la Somme"]
AJOUTS = ["la Maine"]                                              # trop courte pour le choix automatique (11 km), mais c'est elle qui porte la Sarthe et la Mayenne à la Loire
HORS_JEU = {"le Bréda", "le Coulon ou le Calavon", "Langhe Gracht", "la Noxe", "le Douet", "la Souffel", "l'Artière"}
qui = np.full(H * W, -1, np.int32); groupe = np.arange(len(NOMS)); propre = np.zeros(len(NOMS)); long_fr = np.zeros(len(NOMS))
for k in ORDRE:                                                    # pour chaque nom : son bassin au bout de son propre lit en France, et sa longueur en France
    c = CEL[OFF[k]:OFF[k + 1]]; l = qui[c] < 0
    if not l.any(): continue
    i, j = np.divmod(c, W); m = l & en_france(c); long_fr[k] = (np.r_[0, np.hypot(np.diff(i), np.diff(j))] * RES / 1000)[m].sum(); propre[k] = acc.flat[c[m][-1]] if m.any() else 0
    d_ = dr.flat[c[-1]]; suite = qui[c[~l][0]] if not l.all() else qui[c[-1] + DI[d_] * W + DJ[d_]] if d_ >= 0 else -1
    if suite >= 0 and NOMS[suite] == NOMS[k]: groupe[k] = groupe[suite]   # la même rivière en plusieurs morceaux, de part et d'autre de la frontière
    qui[c[l]] = k
g_bv = np.zeros(len(NOMS)); np.maximum.at(g_bv, groupe, propre); g_fr = np.bincount(groupe, weights=long_fr, minlength=len(NOMS)); tri = np.argsort(-g_bv)
cand = [g for g in tri if g_fr[g] >= 30 and NOMS[g] not in HORS_JEU and not NOMS[g].startswith(("Ruisseau", "Ravin", "Riou", "Rec ", "Còrrec", "Rau "))]
tete = [next(g for g in tri if NOMS[g] == n) for n in FLEUVES + AJOUTS]; JEU = (tete + [g for g in cand if g not in tete])[:N]; DANS = set(JEU)

# --- où se jette chaque cours d'eau : on suit son eau jusqu'au premier cours d'eau du jeu, puis jusqu'à la mer -------------------------
NOM = {"Gave de Pau": "le gave de Pau", "Gave d'Oloron": "le gave d'Oloron"}   # comme les autres, avec l'article
SORTE = {"la Dordogne": "rivière"}                                 # elle rejoint la Garonne dans l'estuaire de la Gironde : pas un fleuve, mais sa carte se pose contre l'océan
NOTE = {"la Garonne": "par l'estuaire de la Gironde", "la Dordogne": "par l'estuaire de la Gironde, avec la Garonne", "le Rhin": "par l'Allemagne et les Pays-Bas",
        "la Meuse": "par la Belgique et les Pays-Bas", "l'Escaut": "par la Belgique et les Pays-Bas", "la Moselle": "à Coblence, en Allemagne", "la Sarre": "près de Trèves, en Allemagne"}
def ligne(c, lisse=20, pas=20):                                    # cellules -> ligne lissée et allégée, en Lambert-93
    x, y = X0 + (c % W + 0.5) * RES, Y1 - (c // W + 0.5) * RES
    if len(c) > 3: xs, ys = gaussian_filter1d(x, lisse, mode="nearest"), gaussian_filter1d(y, lisse, mode="nearest"); xs[[0, -1]], ys[[0, -1]] = x[[0, -1]], y[[0, -1]]; x, y = xs, ys
    ii = np.r_[np.arange(0, len(c) - 1, pas), len(c) - 1]; return np.c_[x[ii], y[ii]]
cartes = {}
for g in JEU:
    lits = []
    for k in np.flatnonzero(groupe == g): c = CEL[OFF[k]:OFF[k + 1]]; c = c[(qui[c] == k) & (acc.flat[c] >= 20)]; lits.append(ligne(c)) if len(c) > 1 else None   # son propre lit, morceau par morceau
    c = CEL[OFF[g]:OFF[g + 1]]; cur = c[qui[c] == g][-1]; fin = cur; suite, cible = [cur], None
    while dr.flat[cur] >= 0:                                       # en aval de son dernier morceau
        cur = cur + DI[dr.flat[cur]] * W + DJ[dr.flat[cur]]; suite.append(cur); q = qui[cur]
        if cible is None and q >= 0 and groupe[q] in DANS and groupe[q] != g: cible = groupe[q]
    i, j = divmod(int(cur), W); lon, lat = LL(X0 + (j + 0.5) * RES, Y1 - (i + 0.5) * RES)   # là où l'eau quitte la carte : quelle mer ?
    bord = i in (0, H - 1) or j in (0, W - 1); own = c[qui[c] == g]; xo, yo = X0 + (own % W + 0.5) * RES, Y1 - (own // W + 0.5) * RES
    ib = np.flatnonzero((yo <= VY1 - 3000) & (yo >= VY0 + 3000) & (xo >= X0 + 3000) & (xo <= X1 - 3000))[-1]; ia = max(ib - 300, 0)   # s'il quitte le cadre avant la mer : une flèche, au bord de la vue
    fleche = (np.array([xo[ia], yo[ia]]), np.array([xo[ib], yo[ib]])) if cible is None and bord else None
    mer = "mer du Nord" if bord or (lat > 50.95 and lon > 1.6) else "Manche" if lat >= 48.45 else "Atlantique" if lon < 1.0 else "Méditerranée"
    cartes[g] = dict(nom=NOM.get(NOMS[g], NOMS[g]), lits=lits, suite=ligne(np.array(suite)), cible=cible, mer=mer, bassin=float(g_bv[g]), bout=ligne(np.array([fin, fin]))[0], fleche=fleche,
                     sorte=SORTE.get(NOMS[g], "rivière" if cible is not None else "fleuve"), note=NOTE.get(NOMS[g], ""), frontiere=not en_france(np.array([fin]))[0])
def rang(g): return 1 if cartes[g]["cible"] is None else 1 + rang(cartes[g]["cible"])   # nombre de cartes entre ce cours d'eau et sa mer, lui compris
for g in JEU: cartes[g]["rang"] = rang(g)
n_fl = sum(s["sorte"] == "fleuve" for s in cartes.values()); n_riv = len(cartes) - n_fl; plus_longue = max(JEU, key=rang)
print(f"{len(JEU)} cours d'eau : {n_fl} fleuves, {n_riv} rivières · chaîne la plus longue : {rang(plus_longue)} cartes depuis {cartes[plus_longue]['nom']} · {time.time() - t0:.0f} s", flush=True)
for nom_mer in MERS: print(f"   {nom_mer} : " + ", ".join(s["nom"] + (" → " + cartes[s["cible"]]["nom"] if s["cible"] is not None else "") for s in cartes.values() if s["mer"] == nom_mer), flush=True)

# --- le dessin ------------------------------------------------------------------------------------------------------------------------
mm = lambda t: t * 25.4 / 72                                      # points -> millimètres
def larg_mm(s, style, t): return mm(text_to_path.get_text_width_height_descent(s, police(style, t), False)[0])
def page():                                                        # une page A4, en millimètres, origine en bas à gauche
    fig = plt.figure(figsize=(LP / 25.4, HP / 25.4), facecolor="white"); pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, LP); pg.set_ylim(0, HP); return fig, pg
def texte(pg, x, y, s, style="regular", t=7.0, coul=ENCRE, **kw): return pg.text(x, y, s, fontproperties=police(style, t), color=coul, **{"va": "baseline", "zorder": 9, **kw})
def ajuste(s, style, t, l):                                        # la plus grande taille, au plus t, où s tient dans l mm
    while larg_mm(s, style, t) > l: t *= 0.96
    return t
def para(pg, x, y, s, l, style="regular", t=9.0, coul=ENCRE, inter=1.42):   # un paragraphe coupé à la largeur l ; rend la ligne de base suivante
    cur = ""
    for mot in [m for m in s.split(" ") if m] + [None]:
        essai = (cur + " " + mot).strip() if mot else None
        if mot is None or (cur and larg_mm(essai, style, t) > l): texte(pg, x, y, cur, style, t, coul); y -= mm(t) * inter; cur = mot
        else: cur = essai
    return y
def traits(pg):                                                    # les traits de coupe : le long des cartes, un peu au-delà de la planche
    for q in range(4):
        pg.plot([BX + q * CW] * 2, [BY - 4, HP - BY + 4], color=TRAIT, lw=0.3, zorder=20); pg.plot([BX - 4, LP - BX + 4], [BY + q * CH] * 2, color=TRAIT, lw=0.3, zorder=20)
FOND = [Path.make_compound_path(*[Path(np.asarray(r_.coords), closed=True) for r_ in (p.exterior, *p.interiors)]) for p in france]
def petite_france(fig, x0, y0, fonces, moyens=(), point=None, fleche=None):     # la France, les cours d'eau du jeu en pâle, ceux de la carte par-dessus
    ax = fig.add_axes([x0 / LP, y0 / HP, CMW / LP, CMH / HP]); ax.set_axis_off(); ax.set_xlim(X0, X1); ax.set_ylim(VY0, VY1)
    ax.add_patch(PathPatch(Path.make_compound_path(*FOND), facecolor=FRANCE, edgecolor=COTE, lw=0.3, joinstyle="round", zorder=1))
    ax.add_collection(LineCollection([l for s in cartes.values() for l in s["lits"]], colors=PALE, linewidths=0.45, capstyle="round", joinstyle="round", zorder=2))
    if len(moyens): ax.add_collection(LineCollection(moyens, colors=MOYEN, linewidths=0.9, capstyle="round", joinstyle="round", zorder=3))
    ax.add_collection(LineCollection([l for l, _ in fonces], colors=COURS, linewidths=[e for _, e in fonces], capstyle="round", joinstyle="round", zorder=4))
    if point is not None: ax.scatter([point[0]], [point[1]], s=3.4 ** 2, facecolor="white", edgecolor=COURS, linewidth=0.9, zorder=5, clip_on=False)   # là où il se jette
    if fleche is not None: ax.annotate("", xy=fleche[1], xytext=fleche[0], arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.5", color=COURS, lw=1.6, shrinkA=0, shrinkB=0), zorder=5)
def bandeau(pg, x0, y0, teinte, gauche, droite):
    pg.add_patch(Rectangle((x0, y0 + CH - 9.5), CW, 9.5, facecolor=teinte, edgecolor="none", zorder=1))
    texte(pg, x0 + 4, y0 + CH - 6.0, gauche, "demi", 6.6); texte(pg, x0 + CW - 4, y0 + CH - 6.0, droite, "medium", 6.6, ha="right")
def carte_cours(fig, pg, x0, y0, s):
    nom_mer, versant, teinte = MERS[s["mer"]]; bandeau(pg, x0, y0, teinte, s["sorte"].upper(), versant)
    texte(pg, x0 + CW / 2, y0 + CH - 18.6, s["nom"], "demi", ajuste(s["nom"], "demi", 15.5, CW - 8), ha="center")
    petite_france(fig, x0 + (CW - CMW) / 2, y0 + 15.5, [(l, 1.6) for l in s["lits"]], [s["suite"]], None if s["fleche"] else s["bout"], s["fleche"])
    cible = cartes[s["cible"]]["nom"] if s["cible"] is not None else nom_mer; texte(pg, x0 + 4, y0 + 10.4, "se jette dans", "regular", 6.2, GRIS)
    texte(pg, x0 + 4, y0 + 5.6, cible, "demi", ajuste(cible, "demi", 10.0, CW - 31), TEXTE)
    texte(pg, x0 + CW - 4, y0 + 10.4, "bassin à la frontière" if s["frontiere"] else "bassin versant", "regular", 6.2, GRIS, ha="right")
    texte(pg, x0 + CW - 4, y0 + 5.6, f"{float(format(s['bassin'], '.3g')):,.0f} km²".replace(",", "\u00a0"), "medium", 8.2, ha="right")   # trois chiffres significatifs
    if s["note"]: texte(pg, x0 + 4, y0 + 2.6, s["note"], "italique", 5.4, GRIS)
def carte_mer(fig, pg, x0, y0, cle):
    nom_mer, _, teinte = MERS[cle]; les = [s for s in cartes.values() if s["mer"] == cle]; directs = [s for s in les if s["cible"] is None]; bandeau(pg, x0, y0, teinte, "MER", "le bout des chaînes")
    pg.add_patch(Rectangle((x0, y0), CW, 13.6, facecolor=teinte, edgecolor="none", zorder=1))
    texte(pg, x0 + CW / 2, y0 + CH - 18.6, nom_mer, "demi", ajuste(nom_mer, "demi", 15.5, CW - 8), ha="center")
    petite_france(fig, x0 + (CW - CMW) / 2, y0 + 15.5, [(l, 0.7 + 0.9 * (s["cible"] is None)) for s in les for l in s["lits"]])
    texte(pg, x0 + 4, y0 + 8.6, f"{len(directs)} cartes se posent ici", "demi", 8.0); texte(pg, x0 + 4, y0 + 4.2, f"{len(les)} cours d'eau du jeu y arrivent", "regular", 6.4)

fichier = f"france/out/cartes_confluences{SUFFIXE}.pdf"; ordre = sorted(JEU, key=lambda g: (list(MERS).index(cartes[g]["mer"]), -cartes[g]["bassin"])); faces = [("mer", m) for m in MERS] + [("cours", g) for g in ordre]
with PdfPages(fichier, metadata={"Title": "De la goutte à la mer : le jeu des chaînes de confluence"}) as pdf:
    # la règle du jeu
    fig, pg = page(); X, L = 22.0, LP - 44.0; texte(pg, X - 0.4, HP - 34, "DE LA GOUTTE À LA MER", "demi", 30)
    texte(pg, X, HP - 43, "Le jeu des chaînes de confluence · 2 à 4 joueurs · à partir de 8 ans · 15 minutes", "regular", 11, GRIS)
    y = para(pg, X, HP - 58, "Une goutte de pluie tombée dans le Loir rejoint la Sarthe, puis la Maine, puis la Loire, puis l'océan Atlantique. Chaque fois que deux cours d'eau se rencontrent, "
             "c'est une confluence ; d'une confluence à l'autre, l'eau suit une chaîne jusqu'à la mer. À toi de reconstruire celles de la France.", L, "regular", 10.5) - 5
    ex = [cartes[g] for g in JEU if cartes[g]["nom"] in ("le Loir", "la Sarthe", "la Maine", "la Loire")]; ex.sort(key=lambda s: -s["rang"]); ex = [(s["nom"], MERS[s["mer"]][2]) for s in ex] + [("l'océan Atlantique", MERS["Atlantique"][2])]
    lb, eb = 27.0, (L - 5 * 27.0) / 4                               # une chaîne en exemple : cinq cartes, de l'amont à la mer
    for q, (n_, teinte) in enumerate(ex):
        xb = X + q * (lb + eb); pg.add_patch(FancyBboxPatch((xb + 0.8, y - 13.2), lb - 1.6, 12.4, boxstyle="round,pad=0.8,rounding_size=1.6", facecolor="white" if q < 4 else teinte, edgecolor=ENCRE, lw=0.6, zorder=3))
        pg.add_patch(Rectangle((xb + 0.2, y - 2.6), lb - 0.4, 2.2, facecolor=teinte, edgecolor="none", zorder=4)); texte(pg, xb + lb / 2, y - 9.2, n_, "demi", ajuste(n_, "demi", 9.5, lb - 3), ha="center")
        if q < 4: pg.annotate("", xy=(xb + lb + eb - 0.6, y - 7), xytext=(xb + lb + 0.6, y - 7), arrowprops=dict(arrowstyle="-|>", color=COURS, lw=1.1, shrinkA=0, shrinkB=0), zorder=5)
    y -= 26
    for titre, corps in (("LE MATÉRIEL", [f"54 cartes : 4 mers, {n_fl} fleuves, qui se jettent dans la mer, et {n_riv} rivières, qui se jettent dans un autre cours d'eau (sauf la Dordogne : elle rejoint la Garonne dans l'estuaire de la Gironde, et sa carte se pose contre l'océan). Sur chaque carte, le cours d'eau est en bleu foncé "
                                           "et son chemin jusqu'à la mer en bleu moyen ; un rond marque l'endroit où il se jette, une flèche celui où il quitte la carte. Le bas de la carte dit où, et la couleur du haut dit vers quelle mer."]),
                         ("LA MISE EN PLACE", ["Pose les 4 mers au milieu de la table, bien écartées. Mélange les autres cartes et distribues-en 6 à chaque joueur. Le reste forme la pioche."]),
                         ("À TON TOUR", ["Pose une carte de ta main contre la carte où elle se jette : un fleuve contre sa mer, une rivière contre le cours d'eau qu'elle rejoint, s'il est déjà sur la table. "
                                         "Plusieurs rivières peuvent se jeter dans la même carte : les chaînes se ramifient, comme un arbre.",
                                         "Si tu ne peux rien poser, pioche une carte ; si elle peut se poser, pose-la tout de suite. Puis c'est au joueur suivant."]),
                         ("LA FIN", ["Le premier qui n'a plus de carte gagne. Aucun blocage possible : en piochant, on finit toujours par pouvoir poser une carte."]),
                         ("POUR ALLER PLUS LOIN", ["Les experts : cache le bas de ta carte avec le pouce et annonce où elle se jette avant de la poser. Si tu te trompes, reprends-la et pioche une carte.",
                                                   f"La grande chaîne, seul ou en équipe : reconstruis tout l'arbre des cours d'eau, des 4 mers aux {n_riv} rivières, le plus vite possible.",
                                                   "La bataille : chacun retourne une carte, le plus grand bassin versant remporte le pli."])):
        texte(pg, X, y, titre, "demi", 9.5); y -= 5.6
        for p_ in corps: y = para(pg, X, y, p_, L, "regular", 10.0) - 1.6
        y -= 4.0
    para(pg, X, 30, "Pour fabriquer le jeu : imprime les six planches à 100 %, sans « ajuster à la page », sur du papier épais (200 g ou plus), puis découpe le long des traits gris. La dernière page est le dos des cartes : "
         "imprime-la au verso des planches si tu veux. Le bassin versant est toute la surface dont l'eau passe par le cours d'eau ; il est calculé sur le relief : c'est un ordre de grandeur.", L, "regular", 8.0, GRIS, 1.4)
    texte(pg, X, 14, "Eau calculée sur le relief : IGN, RGE ALTI® et Copernicus DEM GLO-90 · Noms : IGN, BD TOPO® · Projection Lambert-93", "regular", 6.0, GRIS)
    pdf.savefig(fig); fig.savefig(fichier[:-4] + "_regle.png", dpi=110); plt.close(fig)
    # les planches : neuf cartes par page
    for p_ in range(0, len(faces), 9):
        fig, pg = page(); traits(pg)
        for q, (sorte, cle) in enumerate(faces[p_:p_ + 9]):
            x0, y0 = BX + (q % 3) * CW, HP - BY - (q // 3 + 1) * CH; carte_mer(fig, pg, x0, y0, cle) if sorte == "mer" else carte_cours(fig, pg, x0, y0, cartes[cle])
        pdf.savefig(fig); fig.savefig(f"{fichier[:-4]}_planche{p_ // 9 + 1}.png", dpi=150) if p_ < 18 else None; plt.close(fig)
    # le dos des cartes : le même pour toutes, un peu en retrait du bord pour tolérer un verso mal calé
    fig, pg = page(); t_ = np.linspace(0, 1, 60)
    for q in range(9):
        x0, y0 = BX + (q % 3) * CW, HP - BY - (q // 3 + 1) * CH; pg.add_patch(FancyBboxPatch((x0 + 5, y0 + 5), CW - 10, CH - 10, boxstyle="round,pad=1.5,rounding_size=2.5", facecolor="#dce8f5", edgecolor="none", zorder=1))
        for r_ in range(9): pg.plot(x0 + 7 + (CW - 14) * t_, y0 + 12 + r_ * 8 + 1.3 * np.sin(2 * np.pi * (3 * t_ + r_ / 2)), color="white" if r_ != 4 else "#dce8f5", lw=1.3, solid_capstyle="round", zorder=2)
        pg.add_patch(Rectangle((x0 + 7, y0 + CH / 2 - 6.5), CW - 14, 13, facecolor="#dce8f5", edgecolor="none", zorder=3))
        texte(pg, x0 + CW / 2, y0 + CH / 2 + 0.8, "DE LA GOUTTE", "demi", 9.5, COURS, ha="center"); texte(pg, x0 + CW / 2, y0 + CH / 2 - 4.0, "À LA MER", "demi", 9.5, COURS, ha="center")
    pdf.savefig(fig); plt.close(fig)
print(f"ok {fichier} : la règle, {-(-len(faces) // 9)} planches de cartes ({len(faces)} cartes), le dos · {time.time() - t0:.0f} s", flush=True)
