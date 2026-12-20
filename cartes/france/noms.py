"""Accroche chaque nom de la BD TOPO à son cours d'eau calculé :  RES=100 python cartes/france/noms.py  ->  data/france/noms_<RES>m.npz

La couche « cours d'eau » de la BD TOPO ne garde que des morceaux du tracé (98 km sur les 1 000 de la Loire : les tronçons larges
sont des surfaces), mais ces morceaux jalonnent tout le cours. Chaque jalon est posé sur la cellule la plus drainée à moins de
200 m ; on part du jalon le plus en amont et on suit l'eau jusqu'au dernier jalon rencontré. Le tracé obtenu est exactement
celui que dessine la carte, et le nom peut s'y inscrire. Un même nom peut donner plusieurs tracés quand le cours d'eau est coupé
(le Doubs, qui passe en Suisse). Enfin chaque tracé est prolongé vers l'aval tant que l'eau n'a pas d'autre nom : la BD TOPO
décrit les estuaires et les tronçons larges en surfaces, sans nom (la Garonne à Bordeaux, la Loire après Nantes).

    RES=100 CADRE=1 python cartes/france/noms.py  ->  data/france/noms_cadre_<RES>m.npz, sur le réseau de tout le cadre (ecoulements.py),
    avec en plus les grandes rivières des pays voisins, nommées en français.
"""
import json, os, re, time
from collections import defaultdict
import numpy as np
from shapely.geometry import shape
RES = int(os.environ.get("RES", 100)); CADRE = os.environ.get("CADRE") == "1"; SUF = "_cadre" if CADRE else ""; X0, Y1 = 96000, 7128000 + (30000 if CADRE else 0); t0 = time.time()
acc = np.load(f"data/france/acc{SUF}_{RES}m.npy"); dr = np.load(f"data/france/dir{SUF}_{RES}m.npy"); H, W = acc.shape
DI = np.array([-1, -1, 0, 1, 1, 1, 0, -1]); DJ = np.array([0, 1, 1, 1, 0, -1, -1, -1])
F = json.load(open("data/france/cours_ign.json"))["features"]
AUTRES = {"Rivière Escaut": "l'Escaut", "Rivière Sambre": "la Sambre", "Rivière Scarpe": "la Scarpe", "Rivière Aa": "l'Aa", "Rivière Sensée": "la Sensée",
          "Authie": "l'Authie", "la Villaine": "la Vilaine", "Avre": "l'Avre", "Yser": "l'Yser", "Ancre": "l'Ancre", "Ternoise": "la Ternoise", "Gouessant": "le Gouessant",
          "Hogneau": "l'Hogneau", "Omignon": "l'Omignon", "Écaillon": "l'Écaillon", "Erclin": "l'Erclin", "Helpe Majeure": "l'Helpe Majeure", "Helpe Mineure": "l'Helpe Mineure",
          "Selle ou Somme": "la Selle", "Selle ou Escaut": "la Selle", "Rupt de Mad": "le Rupt de Mad"}
# ouvrages et bras secondaires : ils longent une rivière et prendraient sa place sur la carte
ECARTES = re.compile(r"^(Canal|Ancien Canal|Canaux|Conduite|Rigole|Aqueduc|Galerie|Fossé|Bras |Contre|Dérivation|Coupure|Chenal|Roubine|Ancien |Vieux |Vieille )")
def propre(n):                           # « Rivière l'Allier » -> « l'Allier » ; « la Somme Canalisée », « la Somme Rivière » -> « la Somme »
    n = re.sub(r"^(Fleuve|Rivière|Ruisseau|Torrent) (?=(la |le |les |l'|a |u |i ))", "", n.strip()); n = re.sub(r"^((?:la |le |les |l').+) (Canalisée?|Rivière)$", r"\1", n)
    return AUTRES.get(n, n)
# un même nom en plusieurs objets proches (la Saône découpée par importance…) : un seul cours d'eau ; homonymes lointains : séparés
groupes = defaultdict(list)
for f in F:
    g = shape(f["geometry"]); imp = int(f["properties"]["importance"])
    nom = propre(f["properties"]["toponyme"])
    if ECARTES.match(nom): continue
    for k, (g2, imps) in enumerate(groupes[nom]):
        if g.distance(g2) < 5000: groupes[nom][k] = (g2.union(g), imps + [imp]); break
    else: groupes[nom].append((g, [imp]))
def jalons(g):
    xy = np.concatenate([np.asarray(l.coords)[:, :2] for l in (g.geoms if hasattr(g, "geoms") else [g])])
    i = ((Y1 - xy[:, 1]) / RES).astype(int); j = ((xy[:, 0] - X0) / RES).astype(int); ok = (i >= 2) & (j >= 2) & (i < H - 2) & (j < W - 2)
    i, j = i[ok], j[ok]; w = 200 // RES; best = np.full(i.size, -1.0); bi = i.copy(); bj = j.copy()
    for di in range(-w, w + 1):
        for dj in range(-w, w + 1):
            a = acc[i + di, j + dj]; m = a > best; best[m] = a[m]; bi[m] = i[m] + di; bj[m] = j[m] + dj
    c = np.unique(bi * W + bj); return c[acc.flat[c] > 0]
def suit(c, fin, n_max=40000):          # suit l'eau jusqu'à atteindre la surface drainée du jalon le plus aval (embouchure, confluence)
    p = [c]
    while len(p) < n_max and acc.flat[c] < fin:
        d = dr.flat[c]
        if d < 0: break
        c = c + DI[d] * W + DJ[d]; p.append(c)
    return np.array(p)
VOIS = np.array([di * W + dj for di in range(-2, 3) for dj in range(-2, 3)])
def yx(c): return np.c_[c // W, c % W].astype(float)
def trace(J):
    # le jalon le plus drainé marque la fin ; la source est loin de lui. Certains jalons tombent sur des bras secondaires presque
    # secs : on essaie les huit jalons les plus éloignés de la fin (espacés d'au moins 1 km) et on garde le tracé qui en couvre le plus.
    bout = J[np.argmax(acc.flat[J])]; fin = 0.98 * acc.flat[bout]
    loin = J[np.argsort(-np.hypot(*(yx(J) - yx(np.array([bout]))).T))]; tetes = []
    for c in loin:
        if all(np.hypot(*(yx(np.array([c])) - yx(np.array([t])))[0]) * RES > 1000 for t in tetes): tetes.append(c)
        if len(tetes) == 8: break
    meilleur = None
    for tete in tetes:
        p = suit(tete, fin)
        if acc.flat[p[-1]] < fin and dr.flat[p[-1]] >= 0: continue
        vu = set(p.tolist()); pres = np.array([any((c + v) in vu for v in VOIS) for c in J]); cover = pres.mean()
        if meilleur is None or cover > meilleur[0] + 0.02 or (cover > meilleur[0] - 0.02 and p.size > meilleur[1].size): meilleur = (cover, p, pres)
    return meilleur, acc.flat[bout]
noms, imps, chem = [], [], []; rates = 0
for nom, gs in groupes.items():
    for g, ims in gs:
        J = jalons(g)
        for passe in range(3):           # un cours d'eau coupé en plusieurs morceaux : on recommence avec les jalons que le tracé n'a pas couverts
            if J.size < (2 if passe == 0 else 15): break
            meilleur, a_bout = trace(J)
            if meilleur is None or meilleur[0] < 0.3 or meilleur[1].size < 5:
                if passe == 0:
                    rates += 1
                    if a_bout >= 400: print(f"   écarté : {nom} ({a_bout:.0f} km², {J.size} jalons, couverture {meilleur[0] if meilleur else 0:.2f})")
                break
            p = meilleur[1]
            while p.size > 2 and acc.flat[p[-1]] > 1.3 * acc.flat[p[-2]] + 1: p = p[:-1]   # le dernier pas entre dans la rivière qui le reçoit : on s'arrête avant
            a = acc.flat[p]; saut = np.nonzero(a[1:] > 1.6 * a[:-1] + 1)[0]; saut = saut[saut >= max(p.size - 61, 4)]
            if saut.size: p = p[:saut[0] + 1]                                              # … ou l'a suivie sur quelques kilomètres : on coupe au saut de surface drainée
            noms.append(nom); imps.append(min(ims)); chem.append(p); reste = J[~meilleur[2]]
            if reste.size < 0.2 * J.size: break
            J = reste
# cours d'eau connus que la BD TOPO ne permet pas d'accrocher : (nom, longitude, latitude d'un point à moins de 3 km du cours). On remonte de ce point
# jusqu'à la source en suivant toujours l'affluent le plus drainé, et on descend jusqu'à la mer, la frontière ou un cours d'eau déjà nommé.
AJOUTS = [("la Têt", 2.366, 42.587), ("le Doubs", 6.355, 46.905)]
# sur le cadre, les grandes rivières des voisins, des plus grandes aux plus petites (une rivière s'arrête en rejoignant une plus grande)
if CADRE: AJOUTS += [("le Rhin", 7.10, 50.73), ("le Rhin", 8.52, 47.58), ("le Rhône", 7.36, 46.23), ("le Pô", 8.64, 45.01), ("l'Èbre", 0.52, 40.81), ("le Main", 8.68, 50.11), ("la Moselle", 7.07, 49.92),
                     ("la Meuse", 5.60, 50.65), ("le Sègre", 0.62, 41.62), ("le Danube", 9.22, 48.09), ("l'Aar", 7.45, 46.95), ("le Neckar", 9.18, 48.78),
                     ("l'Escaut", 4.10, 51.03), ("le Tanaro", 8.21, 44.90), ("la Reuss", 8.31, 47.05), ("la Sarre", 6.98, 49.23), ("l'Aragon", -1.28, 42.58),
                     ("la Cinca", 0.19, 41.91), ("le Tessin", 9.02, 46.19), ("la Doire Baltée", 7.32, 45.74), ("la Sésia", 8.42, 45.32), ("la Limmat", 8.54, 47.38),
                     ("le Gállego", -0.79, 41.87), ("la Sarine", 7.16, 46.80), ("la Doire Ripaire", 7.05, 45.14), ("le Ter", 2.82, 41.98), ("le Llobregat", 1.93, 41.47)]
from pyproj import Transformer
L93 = Transformer.from_crs(4326, 2154, always_xy=True).transform; X0_, Y1_ = X0, Y1
pris = np.zeros(H * W, bool)
for p in chem: pris[p] = True
for nom, lon, lat in AJOUTS:
    x, y = L93(lon, lat); i, j = int((Y1_ - y) / RES), int((x - X0_) / RES); w = 3000 // RES   # le plus drainé à 3 km : le fleuve, pas un ruisseau voisin
    if not (w <= i < H - w and w <= j < W - w): print(f"   hors du cadre : {nom}"); continue
    a = acc[i - w:i + w + 1, j - w:j + w + 1]; di, dj = np.unravel_index(np.argmax(a), a.shape)
    c0 = (i - w + di) * W + (j - w + dj); haut = [c0]; c = c0
    while True:                                                    # vers l'amont
        v = [c - DI[q] * W - DJ[q] for q in range(8) if dr.flat[c - DI[q] * W - DJ[q]] == q]
        if not v: break
        c = max(v, key=lambda u: acc.flat[u])
        if acc.flat[c] < 2 or pris[c]: break                       # la source, ou un cours d'eau déjà nommé (le Rhin français pour le Rhin allemand)
        haut.append(c)
    bas = []; c = c0
    while dr.flat[c] >= 0:                                         # vers l'aval
        c = c + DI[dr.flat[c]] * W + DJ[dr.flat[c]]
        if pris[c]: break
        bas.append(c)
    p = np.array(haut[::-1] + bas); noms.append(nom); imps.append(2); chem.append(p); pris[p] = True
    print(f"   ajouté : {nom}, {p.size * RES / 1000:.0f} km, jusqu'à {acc.flat[p[-1]]:.0f} km²")
# prolongement vers l'aval tant que l'eau n'a pas d'autre nom et qu'aucune rivière comparable ne la rejoint (30 km au plus pour les petits cours d'eau)
n_prol = 0
for k in sorted(range(len(chem)), key=lambda k: -acc.flat[chem[k][-1]]):
    c = chem[k][-1]; plus = []; n_max = 4000 if acc.flat[c] >= 2000 else 300
    while len(plus) < n_max and dr.flat[c] >= 0:
        c2 = c + DI[dr.flat[c]] * W + DJ[dr.flat[c]]
        if pris[c2] or acc.flat[c2] > 1.3 * acc.flat[c] + 1: break
        plus.append(c2); c = c2
    if plus: chem[k] = np.r_[chem[k], plus]; pris[plus] = True; n_prol += 1
off = np.cumsum([0] + [c.size for c in chem])
np.savez(f"data/france/noms{SUF}_{RES}m.npz", noms=np.array(noms), imp=np.array(imps, "i1"), off=off, cel=np.concatenate(chem).astype("i8"))
lg = np.array([c.size for c in chem]) * RES / 1000
print(f"ok {len(noms)} tracés nommés ({rates} écartés, {n_prol} prolongés vers l'aval) · longueur médiane {np.median(lg):.0f} km · {time.time() - t0:.0f} s")
for n, l in sorted(zip(noms, lg), key=lambda t: -t[1])[:12]: print(f"   {n} {l:.0f} km")
