"""De la goutte à la mer : le jeu de cartes des confluences, à imprimer en A4 recto verso, au dessin épuré.

    python cartes/france/cartes.py          ->  out/france/cartes_confluences_216.pdf  (4 mers et 212 cours d'eau)
    N=50 python cartes/france/cartes.py     ->  out/france/cartes_confluences_54.pdf   (4 mers et 50 cours d'eau : le petit jeu)

Des cartes de 63 × 88 mm. Au recto, la question : le nom d'un cours d'eau et quatre indices (sa longueur, son bassin versant, son
débit moyen en hiver et en été, de Hub'Eau), sur une petite France où rien ne dit où il coule. Au verso, la réponse : où il se jette (le
premier cours d'eau du jeu que son eau rencontre en aval, ou la mer : cartes/france/ecoulements.py, CADRE=1) et son chemin jusqu'à la mer.
On annonce où le cours d'eau se jette, on retourne la carte pour vérifier, et on la pose contre celle où il se jette : le Loir, la
Sarthe, la Maine, la Loire, l'océan Atlantique. Le fichier : la règle, le corrigé au dos, puis chaque planche de neuf cartes en
recto et en verso. Les cours d'eau : les dix fleuves de la carte muette, la Maine, puis les plus grands bassins en France.

Variables : N (nombre de cours d'eau, 212 par défaut ; avec les 4 mers, un multiple de 9 remplit les planches) · SUFFIXE du fichier ·
APERCUS (les planches dont on garde un aperçu PNG, « 1 » par défaut).

Pour un imprimeur de cartes (un vrai jeu, coupé et arrondi) : EXPORT=1 python cartes/france/cartes.py   ->  out/france/cartes_confluences_216_imprimeur/
une image par face (001_recto.png, 001_verso.png…, en RVB) et le même jeu en un PDF d'une page par face (recto puis verso, carte par
carte), au format de coupe plus le fond perdu, sans traits de coupe ; la règle et le corrigé restent dans le PDF A4. Variables :
COUPE (le format de coupe en mm, « 63x88 » par défaut ; « 63.5x88.9 » pour le format poker, la carte centrée), FP (le fond perdu
autour, 3 mm par défaut), DPI (300 par défaut).
"""
import io, json, os, re, sys, time, unicodedata, urllib.request
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.textpath import text_to_path
from PIL import Image
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter1d, binary_dilation
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

N = int(os.environ.get("N", 212)); SUFFIXE = os.environ.get("SUFFIXE", ""); APERCUS = {int(v) - 1 for v in os.environ.get("APERCUS", "1").split(",") if v}
EXPORT = bool(os.environ.get("EXPORT")); COUPE = tuple(float(v) for v in os.environ.get("COUPE", "63x88").split("x")); FP = float(os.environ.get("FP", 3)); DPI = int(os.environ.get("DPI", 300))
RES = 100; X0, X1, Y0G, Y1G = 96000, 1248000, 6036000, 7128000          # la grille de la France et le cadre de l'eau calculée : ceux de l'affiche (carte.py)
PN, PS = 30000 // RES, 75000 // RES; Y0, Y1 = Y0G - PS * RES, Y1G + PN * RES; W, H = (X1 - X0) // RES, (Y1G - Y0G) // RES + PN + PS; VY0, VY1 = Y0G - 8000, Y1G + 8000
LP, HP, CW, CH = 210.0, 297.0, 63.0, 88.0; BX, BY = (LP - 3 * CW) / 2, (HP - 3 * CH) / 2   # la page A4 et la carte, en millimètres ; neuf cartes par planche, sans intervalle
CMW = 52.0; CMH = CMW * (VY1 - VY0) / (X1 - X0)                    # la petite France d'une carte
FRANCE, COTE, COURS, MOYEN, PALE, ENCRE, GRIS, TEXTE, TRAIT = "#f7f0de", "#a8a89c", "#1c58b5", "#6f9ad6", "#c3d5ee", "#1c2733", "#56606a", "#0b3470", "#b9b9b9"; NEUTRE = "#e9e7e1"
MERS = {"Atlantique": ("l'océan Atlantique", "vers l'Atlantique", "#a9cbe8"), "Manche": ("la Manche", "vers la Manche", "#f1d6a8"),
        "mer du Nord": ("la mer du Nord", "vers la mer du Nord", "#e6b0a2"), "Méditerranée": ("la mer Méditerranée", "vers la Méditerranée", "#a8dbc8")}   # (nom, versant, teinte) : les teintes de l'affiche
P = "data/france/polices/avenir_"; police = lambda s, t: FontProperties(fname=f"{P}{s}.ttf", size=t)
TR = from_origin(X0, Y1, RES, RES); LL = Transformer.from_crs(2154, 4326, always_xy=True).transform
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1]); t0 = time.time(); os.makedirs("out/france", exist_ok=True)

# --- l'eau calculée, les noms, et les cours d'eau du jeu (le même choix que la carte muette, plus la Maine) -------------------------
reg = [shape(f["geometry"]) for f in json.load(open("data/france/regions.json"))["features"]]
france = unary_union([g.simplify(1500) for g in reg]).buffer(0); france = [orient(p, 1.0) for p in getattr(france, "geoms", [france]) if p.area > 5e7]   # sans les îles de moins de 50 km²
fr = rasterize([(g, 1) for g in reg], out_shape=(H, W), transform=TR, dtype="uint8").astype(bool)
pres_fr = binary_dilation(fr[::4, ::4], iterations=5); en_france = lambda c: pres_fr[c // W // 4, c % W // 4]; del fr   # en France, ou à 2 km de la frontière (le Rhin)
acc = np.load(f"data/france/acc_cadre_{RES}m.npy"); dr = np.load(f"data/france/dir_cadre_{RES}m.npy"); assert acc.shape == (H, W), acc.shape
d = np.load(f"data/france/noms_cadre_{RES}m.npz"); NOMS, OFF, CEL = list(d["noms"]), d["off"], d["cel"]
BV = np.array([acc.flat[CEL[OFF[k + 1] - 1]] for k in range(len(NOMS))]); ORDRE = np.lexsort((-np.diff(OFF), -BV))
FLEUVES = ["la Loire", "la Seine", "la Garonne", "le Rhône", "le Rhin", "la Meuse", "l'Adour", "la Charente", "la Vilaine", "la Somme"]
AJOUTS = ["la Maine"]                                              # trop courte pour le choix automatique (11 km), mais c'est elle qui porte la Sarthe et la Mayenne à la Loire
HORS_JEU = {"le Bréda", "le Coulon ou le Calavon", "Langhe Gracht", "la Noxe", "le Douet", "la Souffel", "l'Artière", "la Conie", "la Chée"}   # la Conie : un grand bassin de Beauce presque sans eau ; la Chée : le calcul lui donne l'eau de l'Ornain
qui = np.full(H * W, -1, np.int32); groupe = np.arange(len(NOMS)); propre = np.zeros(len(NOMS)); long_fr = np.zeros(len(NOMS)); long_tot = np.zeros(len(NOMS))
for k in ORDRE:                                                    # pour chaque nom : son bassin au bout de son propre lit en France, et sa longueur en France
    c = CEL[OFF[k]:OFF[k + 1]]; l = qui[c] < 0
    if not l.any(): continue
    i, j = np.divmod(c, W); m = l & en_france(c); pas_ = np.r_[0, np.hypot(np.diff(i), np.diff(j))] * RES / 1000; long_fr[k] = pas_[m].sum(); long_tot[k] = pas_[l].sum(); propre[k] = acc.flat[c[m][-1]] if m.any() else 0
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
        "la Meuse": "par la Belgique et les Pays-Bas", "l'Escaut": "par la Belgique et les Pays-Bas", "la Moselle": "à Coblence, en Allemagne", "la Sarre": "près de Trèves, en Allemagne",
        "la Lys": "à Gand, en Belgique", "l'Arve": "à Genève, en Suisse", "la Sambre": "à Namur, en Belgique", "la Nied": "en Allemagne",
        "la Leyre": "par le bassin d'Arcachon", "Gave d'Oloron": "ensemble, ils forment les Gaves réunis"}
CIBLE = {"la Lys": "l'Escaut", "la Vendée": "la Sèvre Niortaise", "la Dive": "le Thouet", "l'Ornain": "la Saulx", "la Tille": "la Saône"}                                     # les confluences que l'eau calculée ne rend pas (plaines et marais, où le relief ne décide pas)
def ligne(c, lisse=20, pas=20):                                    # cellules -> ligne lissée et allégée, en Lambert-93
    x, y = X0 + (c % W + 0.5) * RES, Y1 - (c // W + 0.5) * RES
    if len(c) > 3: xs, ys = gaussian_filter1d(x, lisse, mode="nearest"), gaussian_filter1d(y, lisse, mode="nearest"); xs[[0, -1]], ys[[0, -1]] = x[[0, -1]], y[[0, -1]]; x, y = xs, ys
    ii = np.r_[np.arange(0, len(c) - 1, pas), len(c) - 1]; return np.c_[x[ii], y[ii]]
cartes = {}
for g in JEU:
    lits, pales = [], []
    for k in np.flatnonzero(groupe == g): c = CEL[OFF[k]:OFF[k + 1]]; c = c[(qui[c] == k) & (acc.flat[c] >= 20)]; (lits.append(ligne(c)), pales.append(ligne(c, 40, 70))) if len(c) > 1 else None   # son propre lit, morceau par morceau
    c = CEL[OFF[g]:OFF[g + 1]]; cur = c[qui[c] == g][-1]; fin = cur; suite, cible = [cur], None
    while dr.flat[cur] >= 0:                                       # en aval de son dernier morceau
        cur = cur + DI[dr.flat[cur]] * W + DJ[dr.flat[cur]]; suite.append(cur); q = qui[cur]
        if cible is None and q >= 0 and groupe[q] in DANS and groupe[q] != g: cible = groupe[q]
    i, j = divmod(int(cur), W); lon, lat = LL(X0 + (j + 0.5) * RES, Y1 - (i + 0.5) * RES)   # là où l'eau quitte la carte : quelle mer ?
    bord = i in (0, H - 1) or j in (0, W - 1); own = c[qui[c] == g]; xo, yo = X0 + (own % W + 0.5) * RES, Y1 - (own // W + 0.5) * RES
    ib = np.flatnonzero((yo <= VY1 - 3000) & (yo >= VY0 + 3000) & (xo >= X0 + 3000) & (xo <= X1 - 3000))[-1]; ia = max(ib - 300, 0)   # s'il quitte le cadre avant la mer : une flèche, au bord de la vue
    fleche = (np.array([xo[ia], yo[ia]]), np.array([xo[ib], yo[ib]])) if cible is None and bord else None
    mer = "mer du Nord" if bord or (lat > 50.95 and lon > 1.6) else "Manche" if lat >= 48.45 else "Atlantique" if lon < 1.0 else "Méditerranée"
    cartes[g] = dict(nom=NOM.get(NOMS[g], NOMS[g]), lits=lits, pales=pales, suite=ligne(np.array(suite), 30, 40), cible=cible, mer=mer, bassin=float(g_bv[g]), bout=ligne(np.array([fin, fin]))[0], fleche=fleche,
                     sorte=SORTE.get(NOMS[g], "rivière" if cible is not None else "fleuve"), note=NOTE.get(NOMS[g], ""), frontiere=not en_france(np.array([fin]))[0])
for n_, c_ in CIBLE.items():
    g, gc = [next((g for g in JEU if NOMS[g] == x), None) for x in (n_, c_)]
    if g is not None and gc is not None: cartes[g].update(cible=gc, mer=cartes[gc]["mer"], sorte="rivière", fleche=None, suite=None)
for s in sorted(cartes.values(), key=lambda s: s["suite"] is None): s["moyens"] = [s["suite"]] if s["suite"] is not None else cartes[s["cible"]]["lits"] + cartes[s["cible"]]["moyens"]   # le chemin jusqu'à la mer

# --- les indices du recto : la longueur (le tracé calculé) et le débit moyen en hiver et en été (Hub'Eau, à la station la plus en aval) ---
g_tot = np.bincount(groupe, weights=long_tot, minlength=len(NOMS)); HY = "https://hubeau.eaufrance.fr/api/v2/hydrometrie"; os.makedirs("data/france/hydro", exist_ok=True)
AN0, AN1, HIVER, ETE = 1995, 2024, (12, 1, 2), (6, 7, 8)          # trente ans ; l'hiver de décembre à février, l'été de juin à août
def hubeau(url, fichier):                                          # une réponse de Hub'Eau, gardée sur le disque
    if not os.path.exists(fichier):
        for essai in range(5):
            try: d = json.load(urllib.request.urlopen(url, timeout=120)); break
            except Exception as e: print("   Hub'Eau, nouvel essai :", type(e).__name__, flush=True); time.sleep(5 * (essai + 1))
        else: raise SystemExit(f"Hub'Eau ne répond pas : {url}")
        json.dump(d, open(fichier, "w"))
    return json.load(open(fichier))
def stations():                                                    # le référentiel des stations hydrométriques, page par page
    f = "data/france/hydro/stations.json"
    if not os.path.exists(f):
        u, st = f"{HY}/referentiel/stations?size=5000&fields=code_station,libelle_station,libelle_cours_eau,longitude_station,latitude_station", []
        while u: d = json.load(urllib.request.urlopen(u, timeout=180)); st += d["data"]; u = d.get("next")
        json.dump(st, open(f, "w"))
    return json.load(open(f))
def court(n): n = unicodedata.normalize("NFD", (n or "").lower()); n = "".join(c for c in n if unicodedata.category(c) != "Mn").replace("-", " ").replace("’", "'"); n = re.sub(r"\[.*?\]|\(.*?\)|\b(riviere|canalisee|canalise|fleuve)\b", " ", n); return re.sub(r"^(le |la |les |l')", "", re.sub(r"\s+", " ", n).strip())
def noms_st(st): return {court(st["libelle_cours_eau"]), court(re.split(r" (?:à|au|aux|en|\[)", st["libelle_station"] or "")[0])} - {""}   # le cours d'eau de la station, ou le début de son nom
def saisons(code):                                                 # les débits moyens mensuels (QmM, en l/s) -> le débit moyen d'hiver et d'été, en m³/s
    d = hubeau(f"{HY}/obs_elab?code_entite={code}&grandeur_hydro_elab=QmM&date_debut_obs_elab={AN0}-01-01&date_fin_obs_elab={AN1}-12-31&size=1000", f"data/france/hydro/qmm_{code}.json")["data"]
    mois = {}
    for o in d:
        if o["resultat_obs_elab"] is not None: mois.setdefault(int(o["date_obs_elab"][5:7]), []).append(o["resultat_obs_elab"] / 1000)
    if any(len(mois.get(m, [])) < 4 for m in HIVER + ETE): return None   # au moins quatre ans pour chaque mois
    return [float(np.mean([np.mean(mois[m]) for m in S])) for S in (HIVER, ETE)]
VERS93 = Transformer.from_crs(4326, 2154, always_xy=True).transform; par_nom = {}
for st in stations():
    if st["longitude_station"] is not None:
        for n_ in noms_st(st): par_nom.setdefault(n_, []).append(st)
cand_ = {}
for g in JEU:                                                      # les stations qui portent son nom, à moins de 2,5 km de son lit calculé (en plaine, le tracé calculé s'écarte du vrai)
    own = np.flatnonzero(np.isin(qui, np.flatnonzero(groupe == g))); oi, oj = np.divmod(own, W)
    for st in par_nom.get(court(NOMS[g]), []):
        x, y = VERS93(st["longitude_station"], st["latitude_station"]); dd = np.hypot(oi - (Y1 - y) / RES, oj - (x - X0) / RES); k_ = dd.argmin()
        if dd[k_] * RES <= 2500: cand_.setdefault(g, []).append((float(acc.flat[own[k_]]), st["code_station"], st["libelle_station"]))
for g, s in cartes.items():                                        # la station la plus en aval qui a des mesures (sur trente ans au plus) ; son débit ramené au bassin entier
    s.update(longueur=float(g_fr[g] if s["frontiere"] else g_tot[g]), hiver=None, ete=None, station="")
    for bv_st, code, lib in sorted(cand_.get(g, []), reverse=True):
        if bv_st < 0.4 * s["bassin"]: break                        # trop en amont : le débit ne dirait plus grand-chose du cours d'eau entier
        q = saisons(code)
        if q: k_ = s["bassin"] / max(bv_st, 1e-6); s.update(hiver=q[0] * min(k_, 2.5), ete=q[1] * min(k_, 2.5), station=f"{lib} ({bv_st / s['bassin']:.0%} du bassin)"); break
sans = [s["nom"] for s in cartes.values() if s["hiver"] is None]
print(f"débits : {len(cartes) - len(sans)} cours d'eau sur {len(cartes)} ; sans station : {', '.join(sans)} · {time.time() - t0:.0f} s", flush=True)
def rang(g): return 1 if cartes[g]["cible"] is None else 1 + rang(cartes[g]["cible"])   # nombre de cartes entre ce cours d'eau et sa mer, lui compris
for g in JEU: cartes[g]["rang"] = rang(g)
n_fl = sum(s["sorte"] == "fleuve" for s in cartes.values()); n_riv = len(cartes) - n_fl; plus_longue = max(JEU, key=rang)
print(f"{len(JEU)} cours d'eau : {n_fl} fleuves, {n_riv} rivières · chaîne la plus longue : {rang(plus_longue)} cartes depuis {cartes[plus_longue]['nom']} · {time.time() - t0:.0f} s", flush=True)
aff = lambda s: float(format(s["bassin"], ".3g"))                # le bassin versant tel qu'il est écrit sur la carte
contre = [s["nom"] + " → " + cartes[s["cible"]]["nom"] for s in cartes.values() if s["cible"] is not None and aff(cartes[s["cible"]]) <= aff(s)]
print(f"l'indice de la règle (on se jette dans un bassin plus grand) : {len(contre)} exception(s) " + ", ".join(contre), flush=True)   # 0 attendu
for nom_mer in MERS: print(f"   {nom_mer} : " + ", ".join(s["nom"] + (" → " + cartes[s["cible"]]["nom"] if s["cible"] is not None else "") for s in cartes.values() if s["mer"] == nom_mer), flush=True)

# --- le dessin ------------------------------------------------------------------------------------------------------------------------
mm = lambda t: t * 25.4 / 72                                      # points -> millimètres
def larg_mm(s, style, t): return mm(text_to_path.get_text_width_height_descent(s, police(style, t), False)[0])
def page(l=LP, h=HP):                                              # une page (A4 par défaut), en millimètres, origine en bas à gauche
    fig = plt.figure(figsize=(l / 25.4, h / 25.4), facecolor="white"); pg = fig.add_axes([0, 0, 1, 1]); pg.set_axis_off(); pg.set_xlim(0, l); pg.set_ylim(0, h); return fig, pg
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
FOND = [Path.make_compound_path(*[Path(np.asarray(r_.coords), closed=True) for r_ in (p.exterior, *p.interiors)]) for p in [q.simplify(3500) for q in france]]
def petite_france(fig, x0, y0, fonces, moyens=(), point=None, fleche=None, larg=CMW):   # la France, les cours d'eau du jeu en pâle, ceux de la carte par-dessus
    l, h = fig.get_size_inches() * 25.4; ax = fig.add_axes([x0 / l, y0 / h, larg / l, larg * CMH / CMW / h]); ax.set_axis_off(); ax.set_xlim(X0, X1); ax.set_ylim(VY0, VY1)
    ax.add_patch(PathPatch(Path.make_compound_path(*FOND), facecolor=FRANCE, edgecolor=COTE, lw=0.3, joinstyle="round", zorder=1))
    ax.add_collection(LineCollection([l for s in cartes.values() for l in s["pales"]], colors=PALE, linewidths=0.45, capstyle="round", joinstyle="round", zorder=2))
    if len(moyens): ax.add_collection(LineCollection(moyens, colors=MOYEN, linewidths=0.9, capstyle="round", joinstyle="round", zorder=3))
    ax.add_collection(LineCollection([l for l, _ in fonces], colors=COURS, linewidths=[e for _, e in fonces], capstyle="round", joinstyle="round", zorder=4))
    if point is not None: ax.scatter([point[0]], [point[1]], s=3.4 ** 2, facecolor="white", edgecolor=COURS, linewidth=0.9, zorder=5, clip_on=False)   # là où il se jette
    if fleche is not None: ax.annotate("", xy=fleche[1], xytext=fleche[0], arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.5", color=COURS, lw=1.6, shrinkA=0, shrinkB=0), zorder=5)
def pave(pg, x, y, l, h, teinte): pg.add_patch(FancyBboxPatch((x, y), l, h, boxstyle="round,pad=0,rounding_size=1.5", facecolor=teinte, edgecolor="none", zorder=1))
def tete_carte(pg, x0, y0, teinte, gauche, droite, nom):           # le bandeau, en retrait du bord (un verso mal calé ne déborde pas sur la carte voisine), et le nom
    pave(pg, x0 + 3, y0 + CH - 11, CW - 6, 8, teinte); texte(pg, x0 + 6, y0 + CH - 8.3, gauche, "demi", 6.6); texte(pg, x0 + CW - 6, y0 + CH - 8.3, droite, "medium", 6.6, ha="right")
    texte(pg, x0 + CW / 2, y0 + CH - 19.4, nom, "demi", ajuste(nom, "demi", 15.5, CW - 8), ha="center")
def chiffre(v, sig=2):                                             # 1 400, 48, 2,3 : deux chiffres significatifs, à la française
    v = float(format(v, f".{sig}g")); return f"{v:,.0f}".replace(",", " ") if v >= 10 ** (sig - 1) else f"{v:.{sig - 1 - int(np.floor(np.log10(v)))}f}".replace(".", ",")
def km(v): return f"{round(v) if v < 50 else 5 * round(v / 5) if v < 100 else 10 * round(v / 10):,}".replace(",", " ") + " km"   # au km, aux 5 km, aux 10 km
CMR = 44.0                                                         # la petite France du recto, plus petite : la place des indices
def recto(fig, pg, x0, y0, s):                                     # la question : le nom et quatre indices, sans le tracé (qui dirait où il coule) ni où il va
    tete_carte(pg, x0, y0, NEUTRE, "OÙ VA SON EAU ?", "réponse au dos", s["nom"])
    petite_france(fig, x0 + (CW - CMR) / 2, y0 + 23.5, [], larg=CMR)   # la même pour toutes les questions : les cours d'eau du jeu, en pâle
    fr_ = s["frontiere"]; xs = (x0 + 5, x0 + CW / 2 + 1.5)
    for (xl, yl), etiquette, valeur in (((0, 1), "longueur en France" if fr_ else "longueur", km(s["longueur"])),
                                        ((1, 1), "bassin à la frontière" if fr_ else "bassin versant", f"{float(format(s['bassin'], '.3g')):,.0f} km²".replace(",", " ")),   # trois chiffres significatifs
                                        ((0, 0), "débit en hiver", chiffre(s["hiver"]) + " m³/s" if s["hiver"] else None),
                                        ((1, 0), "débit en été", chiffre(s["ete"]) + " m³/s" if s["ete"] else None)):
        y_ = y0 + 5.6 + yl * 9.6; texte(pg, xs[xl], y_ + 4.8, etiquette, "regular", 6.2, GRIS)
        texte(pg, xs[xl], y_, valeur or "non mesuré", "medium" if valeur else "regular", 8.2 if valeur else 6.8, ENCRE if valeur else GRIS)
def verso(fig, pg, x0, y0, s):                                     # la réponse : où il se jette, et son chemin jusqu'à la mer
    nom_mer, versant, teinte = MERS[s["mer"]]; tete_carte(pg, x0, y0, teinte, s["sorte"].upper(), versant, s["nom"])
    petite_france(fig, x0 + (CW - CMW) / 2, y0 + 15.0, [(l, 1.6) for l in s["lits"]], s["moyens"], None if s["fleche"] else s["bout"], s["fleche"])
    cible = cartes[s["cible"]]["nom"] if s["cible"] is not None else nom_mer; texte(pg, x0 + 5, y0 + 11.0, "se jette dans", "regular", 6.2, GRIS)
    texte(pg, x0 + 5, y0 + 6.9, cible, "demi", ajuste(cible, "demi", 10.5, CW - 10), TEXTE)
    if s["note"]: texte(pg, x0 + 5, y0 + 3.9, s["note"], "italique", 5.4, GRIS)    # à plus de 3 mm du bord : la marge de sécurité d'un imprimeur
def carte_mer(fig, pg, x0, y0, cle):                               # la même des deux côtés : elle est sur la table dès le début
    nom_mer, _, teinte = MERS[cle]; les = [s for s in cartes.values() if s["mer"] == cle]; directs = [s for s in les if s["cible"] is None]; tete_carte(pg, x0, y0, teinte, "MER", "le bout des chaînes", nom_mer)
    petite_france(fig, x0 + (CW - CMW) / 2, y0 + 15.0, [(l, 0.7 + 0.9 * (s["cible"] is None)) for s in les for l in s["lits"]]); pave(pg, x0 + 3, y0 + 3, CW - 6, 10.4, teinte)
    texte(pg, x0 + 6, y0 + 8.9, f"{len(directs)} cartes se posent ici", "demi", 8.0); texte(pg, x0 + 6, y0 + 5.0, f"{len(les)} cours d'eau du jeu y arrivent", "regular", 6.4)

ordre = sorted(JEU, key=lambda g: (list(MERS).index(cartes[g]["mer"]), -cartes[g]["bassin"])); faces = [("mer", m) for m in MERS] + [("cours", g) for g in ordre]
fichier = f"out/france/cartes_confluences_{len(faces)}{SUFFIXE}.pdf"; n_pl = -(-len(faces) // 9); MAIN = 5

if EXPORT:   # pour un imprimeur de cartes : chaque face seule, au format de coupe plus le fond perdu (blanc, comme le fond des cartes), la carte au centre
    TW, TH = COUPE; LF, HF = TW + 2 * FP, TH + 2 * FP; x0, y0 = FP + (TW - CW) / 2, FP + (TH - CH) / 2; dossier = fichier[:-4] + "_imprimeur"; os.makedirs(dossier, exist_ok=True)
    note = next((n_ for n_, (sorte, cle) in enumerate(faces, 1) if sorte == "cours" and cartes[cle]["note"]), 1); GABARIT = {1, 5, note}   # une mer, un cours d'eau, une note
    with PdfPages(dossier + ".pdf", metadata={"Title": "De la goutte à la mer : le jeu des confluences, pour l'imprimeur"}) as pdf:
        for n_, (sorte, cle) in enumerate(faces, 1):
            for cote in ("recto", "verso"):
                fig, pg = page(LF, HF); carte_mer(fig, pg, x0, y0, cle) if sorte == "mer" else (recto if cote == "recto" else verso)(fig, pg, x0, y0, cartes[cle])
                pdf.savefig(fig); b = io.BytesIO(); fig.savefig(b, format="png", dpi=DPI); Image.open(b).convert("RGB").save(f"{dossier}/{n_:03d}_{cote}.png", dpi=(DPI, DPI))
                if n_ in GABARIT:                                      # l'aperçu de contrôle : la coupe en rouge, la marge de sécurité (3 mm) en pointillé
                    pg.add_patch(Rectangle((FP, FP), TW, TH, fill=False, edgecolor="#d0312d", lw=0.5, zorder=30)); pg.add_patch(Rectangle((FP + 3, FP + 3), TW - 6, TH - 6, fill=False, edgecolor="#d0312d", lw=0.4, ls=(0, (3, 3)), zorder=30))
                    fig.savefig(f"{dossier}_gabarit_{n_:03d}_{cote}.png", dpi=200)
                plt.close(fig)
            print(f"   {n_}/{len(faces)}", flush=True) if n_ % 50 == 0 else None
    print(f"ok {dossier}/ : {2 * len(faces)} faces de {LF:g} × {HF:g} mm ({round(LF / 25.4 * DPI)} × {round(HF / 25.4 * DPI)} px à {DPI} dpi), coupe {TW:g} × {TH:g} mm, et {dossier}.pdf · {time.time() - t0:.0f} s", flush=True)
    sys.exit()
with PdfPages(fichier, metadata={"Title": "De la goutte à la mer : le jeu des confluences"}) as pdf:
    # page 1 : la règle du jeu
    fig, pg = page(); X, L = 22.0, LP - 44.0; texte(pg, X - 0.4, HP - 30, "DE LA GOUTTE À LA MER", "demi", 30)
    texte(pg, X, HP - 39, "Le jeu des confluences · 2 à 6 joueurs · 20 minutes", "regular", 11, GRIS)
    y = para(pg, X, HP - 52, "Une goutte de pluie tombée dans le Loir rejoint la Sarthe, puis la Maine, puis la Loire, puis l'océan Atlantique. Chaque fois que deux cours d'eau se rencontrent, "
             "c'est une confluence ; d'une confluence à l'autre, l'eau suit une chaîne jusqu'à la mer. Sais-tu où se jette chaque cours d'eau ?", L, "regular", 10.5) - 4
    ex = [cartes[g] for g in JEU if cartes[g]["nom"] in ("le Loir", "la Sarthe", "la Maine", "la Loire")]; ex.sort(key=lambda s: -s["rang"]); ex = [(s["nom"], MERS[s["mer"]][2]) for s in ex] + [("l'océan Atlantique", MERS["Atlantique"][2])]
    lb, eb = 27.0, (L - 5 * 27.0) / 4                               # une chaîne en exemple : cinq cartes, de l'amont à la mer
    for q, (n_, teinte) in enumerate(ex):
        xb = X + q * (lb + eb); pg.add_patch(FancyBboxPatch((xb + 0.8, y - 13.2), lb - 1.6, 12.4, boxstyle="round,pad=0.8,rounding_size=1.6", facecolor="white" if q < 4 else teinte, edgecolor=ENCRE, lw=0.6, zorder=3))
        pg.add_patch(Rectangle((xb + 0.2, y - 2.6), lb - 0.4, 2.2, facecolor=teinte, edgecolor="none", zorder=4)); texte(pg, xb + lb / 2, y - 9.2, n_, "demi", ajuste(n_, "demi", 9.5, lb - 3), ha="center")
        if q < 4: pg.annotate("", xy=(xb + lb + eb - 0.6, y - 7), xytext=(xb + lb + 0.6, y - 7), arrowprops=dict(arrowstyle="-|>", color=COURS, lw=1.1, shrinkA=0, shrinkB=0), zorder=5)
    y -= 24
    for titre, corps in (("LE MATÉRIEL", [f"{len(faces)} cartes : 4 mers et {len(JEU)} cours d'eau. Au recto, la question : le nom d'un cours d'eau et quatre indices, sa longueur, son bassin versant, "
                                           "son débit moyen en hiver et en été ; rien ne dit où il coule. Au verso, la réponse : la mer ou le cours d'eau où il se jette, son tracé, et son chemin jusqu'à la mer."]),
                         ("LA MISE EN PLACE", [f"Pose les 4 mers au milieu de la table, bien écartées. Mélange les autres cartes, question dessus : on ne regarde jamais un verso à l'avance. Chaque joueur reçoit {MAIN} cartes "
                                               "et les pose devant lui, question visible. Le reste forme la pioche, question dessus."]),
                         ("À TON TOUR", ["Choisis une de tes cartes et annonce où ce cours d'eau se jette : « le Loir se jette dans la Sarthe ». Puis retourne-la pour vérifier.",
                                         "Gagné : pose-la, réponse visible, contre la carte où elle se jette. Si cette carte n'est pas encore sur la table, pose-la à part : elles se rejoindront quand l'autre arrivera.",
                                         "Perdu : glisse-la sous la pioche et prends la carte du dessus. C'est au joueur suivant."]),
                         ("LA FIN", ["Le premier qui a posé toutes ses cartes gagne. Sur la table, les chaînes dessinent peu à peu les bassins des quatre mers."]),
                         ("UN INDICE", ["Un cours d'eau se jette toujours dans un cours d'eau au bassin versant plus grand que le sien : compare les nombres. "
                                         "Et les cartes déjà posées, réponse visible, montrent où coulent les cours d'eau de la table."]),
                         ("POUR ALLER PLUS LOIN", ["Pour commencer : regardez ensemble le corrigé (au dos de cette page) pendant deux minutes avant de jouer.",
                                                   "La grande chaîne, seul ou en équipe : reconstruis tout l'arbre des cours d'eau sans regarder les versos, puis vérifie avec le corrigé.",
                                                   "La partie longue : on joue jusqu'à la dernière carte de la pioche ; celui qui a posé le plus de cartes gagne.",
                                                   "La bataille : chacun retourne une carte de la pioche, le plus grand bassin versant remporte le pli."])):
        texte(pg, X, y, titre, "demi", 9.5); y -= 5.4
        for p_ in corps: y = para(pg, X, y, p_, L, "regular", 9.8) - 1.4
        y -= 3.2
    para(pg, X, 31.5, "Pour fabriquer le jeu : imprime tout le fichier en recto verso, à 100 % (sans « ajuster à la page »), en retournant sur le bord long, sur du papier épais (200 g ou plus), puis découpe "
         "le long des traits gris du recto. Sans recto verso : imprime les pages impaires à partir de la page 3 ; un arbitre vérifie sur le corrigé. Les indices sont des ordres de grandeur : le bassin "
         "versant (la surface dont l'eau passe par le cours d'eau) et la longueur sont calculés sur le relief ; les débits sont les moyennes de décembre à février et de juin à août, "
         f"de {AN0} à {AN1}, à la station la plus en aval, ramenées au bassin entier.", L, "regular", 8.0, GRIS, 1.4)
    texte(pg, X, 11, "Eau calculée sur le relief : IGN, RGE ALTI® et Copernicus DEM GLO-90 · Noms : IGN, BD TOPO® · Débits : Hub'Eau, eaufrance · Projection Lambert-93", "regular", 6.0, GRIS)
    pdf.savefig(fig); fig.savefig(fichier[:-4] + "_regle.png", dpi=110); plt.close(fig)
    # page 2, au dos de la règle : le corrigé, l'arbre des confluences mer par mer
    fig, pg = page(); texte(pg, X - 0.3, HP - 30, "LE CORRIGÉ", "demi", 24)
    para(pg, X, HP - 39, "Chaque cours d'eau se jette dans celui qui est écrit au-dessus de lui, un cran à gauche. Ceux du premier rang, en gras, se jettent dans la mer.", L, "regular", 10, GRIS)
    enf = {}
    for g in JEU: enf.setdefault(cartes[g]["cible"] if cartes[g]["cible"] is not None else cartes[g]["mer"], []).append(g)
    def arbre(cle, niv=0): return [e for g in sorted(enf.get(cle, []), key=lambda g: -cartes[g]["bassin"]) for e in [(niv, g)] + arbre(g, niv + 1)]
    lg = [e for m in MERS for e in [("mer", m)] + arbre(m) + [None]][:-1]; ncol = 4 if len(lg) <= 180 else 5; nl = -(-len(lg) // ncol)   # toutes les mers à la suite, coulées en colonnes
    Xc, lc = 15.0, (LP - 30.0) / ncol; lh = min(5.2, 222 / nl); t = min(9.5, lh / mm(1) / 1.45)
    for r_, e in enumerate(lg):
        if e is None: continue
        xc, yl = Xc + (r_ // nl) * lc, HP - 60 - (r_ % nl) * lh
        if e[0] == "mer": pave(pg, xc, yl - 0.28 * lh, lc - 3, 0.92 * lh, MERS[e[1]][2]); texte(pg, xc + 1.5, yl, MERS[e[1]][0], "demi", t); continue
        niv, g = e; x = xc + 1.5 + niv * 3.0; texte(pg, x, yl, cartes[g]["nom"], "demi" if niv == 0 else "regular", ajuste(cartes[g]["nom"], "regular", t, xc + lc - 3.5 - x))
        if niv: pg.plot([x - 2.2, x - 2.2, x - 0.7], [yl + 0.75 * lh, yl + 0.3 * mm(t), yl + 0.3 * mm(t)], color=COTE, lw=0.4, solid_joinstyle="round", zorder=5)
    pdf.savefig(fig); fig.savefig(fichier[:-4] + "_corrige.png", dpi=110); plt.close(fig)
    # les planches : neuf cartes par feuille, le recto puis le verso (les colonnes inversées, pour un retournement sur le bord long)
    for p_ in range(0, len(faces), 9):
        for cote in ("recto", "verso"):
            fig, pg = page(); traits(pg) if cote == "recto" else None; texte(pg, LP / 2, 7, f"planche {p_ // 9 + 1} sur {n_pl} · {cote}", "regular", 6.0, GRIS, ha="center")
            for q, (sorte, cle) in enumerate(faces[p_:p_ + 9]):
                x0, y0 = BX + (q % 3 if cote == "recto" else 2 - q % 3) * CW, HP - BY - (q // 3 + 1) * CH
                carte_mer(fig, pg, x0, y0, cle) if sorte == "mer" else (recto if cote == "recto" else verso)(fig, pg, x0, y0, cartes[cle])
            pdf.savefig(fig); fig.savefig(f"{fichier[:-4]}_planche{p_ // 9 + 1}_{cote}.png", dpi=150) if p_ // 9 in APERCUS else None; plt.close(fig)
print(f"ok {fichier} : la règle, le corrigé, {n_pl} planches recto verso ({len(faces)} cartes) · {time.time() - t0:.0f} s", flush=True)
