"""Prépare les couches d'informations de la maquette (app/site/jumeau/couches/), à partir des données brutes et des fichiers de jumeau.py.

    .venv/bin/python -I app/scripts/jumeau_couches.py                    toutes les étapes
    .venv/bin/python -I app/scripts/jumeau_couches.py crues sources      seulement celles-ci
    .venv/bin/python -I app/scripts/jumeau_couches.py verifier           relit tous les fichiers : tailles, bornes, cohérence

  surfaces    les images de classes de jumeau.py, redessinées au pas de 4 m sur l'emprise de la maquette ; iris.png (« surfaces lcz bruit » : celles-ci seulement)
  batiments   batiments_id.png (quel bâtiment, au pas de 3 m), batiments.bin (ses attributs, et le lien avec les bâtiments des carrés), batiments.json
  iris        iris.json : population, revenus, prix, énergie, îlot de chaleur des IRIS présents
  transport   transport.json : une ligne = des tracés continus, l'aller et le retour confondus quand ils suivent le même chemin ; trams : les voies d'OpenStreetMap, puis la BD TOPO au-delà de ce relevé
  points      points.json : écoles, santé, commerces, lieux frais, sites classés…, sans nom de personne
  arbres      arbres.bin + especes.json : l'inventaire des arbres de Nantes Métropole
  pieds       pieds.bin : le sol le plus bas au pied de chaque bâtiment, pour dire lesquels une crue touche
  pluie       pluie.bin : les axes de ruissellement de /nantes, vers l'aval, hors des rivières
  crues       crue_*.bin, crue_sol.bin, crues.json : les simulations de /nantes, heure par heure, recadrées ; surfaces touchées recalculées avec la formule de la page
  bilan       complète crues.json : bâtiments et habitants touchés à chaque image (à relancer après « crues » ou « pieds »)
  sevre       sevre.json : la Sèvre en amont du barrage de Pont-Rousseau, séparée de la Loire, avec son niveau de retenue
  vase        vase.bin : les berges de la Loire sous le niveau du vol LiDAR, en pente figurée, pour la marée basse (après « sevre »)
  officiel    ppri.png : les zones des plans de prévention des inondations ; reperes.json : les repères de crue, face à nos simulations (après « crues »)
  sources     sources.json : producteur, licence et limite de chaque couche

Emprise : 9 × 9 km (Lambert 93). Repère de la maquette : origine (354500, 6688350), x vers l'est ; y vers le nord dans les fichiers JSON, z = -y dans la page.
Vie privée : comme jumeau.py, ni propriétaire ni exploitant ; les noms d'officines, souvent des patronymes, sont remplacés par « Pharmacie ».
"""
import collections, datetime, gzip, importlib.util, json, math, os, re, shutil, struct, sys, tempfile, zipfile
import numpy as np
import pandas as pd
import rasterio.features as rf
from rasterio.transform import from_origin
import shapely
from shapely.strtree import STRtree
from PIL import Image

sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("jumeau", os.path.join(ICI, "jumeau.py")); J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)      # se place aussi à la racine du projet
C = "app/site/jumeau/couches/"; ILE = "data/jumeau/ile/"
E = (351200, 6685000, 360200, 6694000); O = (354500, 6688350); BOITE = shapely.box(*E)
R4, W4, H4 = 4, 2250, 2250; R3, W3, H3 = 3, 3000, 3000
SURF = ["zones_humides", "plu", "boisements", "proteges", "lcz", "bruit_route", "bruit_fer"]; BRGM = ["argiles", "nappes"]
USAGES = ["inconnu", "logement individuel", "logement collectif", "commerces, bureaux et services", "industrie et logistique", "agriculture", "annexe (garage, abri…)", "sport", "culte"]
CHAUF = ["inconnu", "gaz", "électricité", "fioul", "bois", "réseau de chaleur"]


def poids(nom): return f"{nom} {os.path.getsize(C + nom) / 1024:.0f} Ko"


def ecrit(nom, d):
    json.dump(d, open(C + nom, "w"), ensure_ascii=False, separators=(",", ":"), allow_nan=False); print(" ", poids(nom), flush=True)


def ecrit_gz(nom, b):
    with open(C + nom, "wb") as f: f.write(gzip.compress(b, 9, mtime=0))


def numeros(nom):                                                  # une image de numéros : R + 256 V + 65536 B
    a = np.asarray(Image.open(C + nom)).astype(int); return a[..., 0] | a[..., 1] << 8 | a[..., 2] << 16


def rvb(a): return np.dstack([a & 255, a >> 8 & 255, a >> 16 & 255]).astype("u1")


def cadres():                                                      # CADRES de cartes/jumeau/preparer.py, sans charger laspy
    ns = {}; exec(open("cartes/jumeau/preparer.py").read().split("def relief")[0].replace("import laspy, numpy as np", "import numpy as np"), ns); return {n: b for n, b in ns["CADRES"].items() if n[0] != "m" or (b[0] < E[2] and b[1] < E[3] and b[2] > E[0] and b[3] > E[1] and os.path.exists(f"{ILE}{n}/batiments.json"))}      # ceux des communes, s'ils touchent l'emprise des couches


# ------------------------------------------------------------------ surfaces
def surfaces():
    T = tempfile.mkdtemp() + "/"; donnees = J.D; cadre = ("X0", "Y0", "X1", "Y1", "R", "W", "H", "TR", "DOM", "D", "en_parallele"); avant = [getattr(J, k) for k in cadre]; argv = sys.argv
    J.X0, J.Y0, J.X1, J.Y1, J.R, J.W, J.H, J.TR, J.DOM, J.D = *E, R4, W4, H4, from_origin(E[0], E[3], R4, R4), BOITE, T
    def un_par_un(L):                                              # au lieu de tout lancer ensemble : chaque lecture prend plusieurs Go
        for f in L:
            if f.__name__ != "brgm": en_parallele([f])
    en_parallele, J.en_parallele = J.en_parallele, un_par_un; sys.argv = [a for a in argv if a != "iris"]; J.surfaces(); sys.argv = argv      # « iris » est ici le nom d'une autre étape
    for k, v in zip(cadre, avant): setattr(J, k, v)
    noms = json.load(open(donnees + "iris_noms.json"))
    if os.path.exists(T + "iris_noms.json"): assert json.load(open(T + "iris_noms.json")) == noms, "numéros d'IRIS différents de donnees/"
    for n in SURF + ["iris"]:
        if os.path.exists(T + n + ".png"): shutil.copy(T + n + ".png", C + n + ".png"); print(" ", poids(n + ".png"))
    shutil.rmtree(T)
    for n in BRGM:                                                 # source grossière (24 m) : la case de 12 m où tombe le centre de chaque case de 4 m
        a = np.asarray(Image.open(donnees + n + ".png")); i = ((6705000 - (E[3] - R4 * (np.arange(H4) + .5))) // 12).astype(int); j = ((E[0] + R4 * (np.arange(W4) + .5) - 328000) // 12).astype(int)
        Image.fromarray(a[np.ix_(i, j)]).save(C + n + ".png", optimize=True); print(" ", poids(n + ".png"))


# ------------------------------------------------------------------ bâtiments
def batiments():
    P, hh = J.lit_bati(); A = J.lit_attributs(); assert len(P) == len(A["hab"])
    G = np.array([shapely.Polygon(p) for p in P]); L = np.flatnonzero(shapely.intersects(G, BOITE)); n = len(L); G = shapely.make_valid(G[L]); aire = shapely.area(G); print(" ", n, "bâtiments dans l'emprise")
    # l'image : les grands d'abord, les petits par-dessus ; un bâtiment qui n'attrape aucun centre de case prend celle de son point intérieur
    o = np.argsort(-aire); a = rf.rasterize(((G[k], int(k) + 1) for k in o), out_shape=(H3, W3), transform=from_origin(E[0], E[3], R3, R3), fill=0, dtype="int32")
    xy = shapely.get_coordinates(shapely.point_on_surface(G)); i, j = ((E[3] - xy[:, 1]) // R3).astype(int), ((xy[:, 0] - E[0]) // R3).astype(int); dans = (i >= 0) & (i < H3) & (j >= 0) & (j < W3)
    vu = np.isin(np.arange(1, n + 1), a); p = np.flatnonzero(~vu & dans); q = p[a[i[p], j[p]] == 0]; a[i[q], j[q]] = q + 1; print("  sans aucune case :", int((~np.isin(np.arange(1, n + 1), a) & dans).sum()))
    Image.fromarray(rvb(a)).save(C + "batiments_id.png", optimize=True); print(" ", poids("batiments_id.png"))
    # le lien avec les bâtiments des carrés : le polygone de bati.bin qui contient leur point intérieur (le plus ressemblant s'il y en a plusieurs), sinon celui qu'ils recouvrent le plus, à 30 % au moins
    N = {q["cleabs"]: g for q, g in json.load(open(ILE + "batiments_nantes.json"))}; carres, ids = {}, []      # l'emprise centrale seulement : au-delà, les fiches n'ont que la BD TOPO
    for c in cadres(): l = json.load(open(ILE + c + "/batiments.json")); carres[c] = [len(ids), len(l)]; ids += [b["id"] for b in l]
    M = len(ids); K = shapely.make_valid(np.array([shapely.Polygon(N[k][0], N[k][1:]) if k in N else shapely.Polygon() for k in ids])); s = shapely.area(K); i, j = STRtree(G).query(K, predicate="intersects")
    inter = shapely.area(shapely.intersection(K[i], G[j])); dedans = shapely.contains(G[j], shapely.point_on_surface(K)[i]); note = np.where(dedans, 1 + inter / (s[i] + aire[j] - inter), np.where(inter > .3 * s[i], inter / np.maximum(s[i], .01), 0)); lien = np.zeros(M, "u4")
    for k in np.argsort(note, kind="stable"):
        if note[k] > 0: lien[i[k]] = j[k] + 1
    g30 = s >= 30; print("  bâtiments des carrés :", M, "· reliés : %.1f %%" % (100 * (lien > 0).mean()), "· de 30 m² et plus : %.1f %% de %d" % (100 * (lien[g30] > 0).mean(), g30.sum()), "· de moins de 30 m² (absents de bati.bin pour la plupart) : %.1f %% de %d" % (100 * (lien[~g30] > 0).mean(), (~g30).sum()))
    r = lambda k: np.minimum(np.round(A[k][L] * 10), 65535).astype("<u2"); cols = [r("hab"), r("log"), A["iris"][L].astype("<u2"), np.round(hh[L] * 10).astype("<u2"), *(A[k][L].astype("u1") for k in ("usage", "an", "dpe", "ch"))]
    b = b"".join(c.tobytes() for c in cols); b += bytes(-len(b) % 4); ecrit_gz("batiments.bin", struct.pack("<4I", 0x3143414A, n, M, 0) + b + lien.tobytes()); print(" ", poids("batiments.bin")); ecrit("batiments.json", {"carres": carres, "n": n, "usages": USAGES, "chauffages": CHAUF})


# ------------------------------------------------------------------ pieds : le sol le plus bas autour de chaque bâtiment
def pieds():
    """pieds.bin : pour chaque bâtiment de batiments.bin, le bas de son pied (10e centile du sol sur son contour, un point tous les 2 m) et l'endroit de ce point.
    Sol : LiDAR à 50 cm là où il est téléchargé, à 2 m ailleurs. Les points du contour posés sur l'eau de la BD TOPO sont écartés ; un bâtiment tout entier sur l'eau n'a pas de valeur."""
    import rasterio
    from scipy.ndimage import map_coordinates
    P, _ = J.lit_bati(); G = np.array([shapely.Polygon(p) for p in P]); L = np.flatnonzero(shapely.intersects(G, BOITE)); G = shapely.make_valid(G[L]); n = len(G)
    c, k = shapely.get_coordinates(shapely.segmentize(shapely.boundary(G), 2.), return_index=True); print(" ", n, "bâtiments,", len(c), "points de contour", flush=True)
    M = 20; j0, j1, i0, i1 = (6705000 - E[3]) // 2 - M, (6705000 - E[1]) // 2 + M, (E[0] - 328000) // 2 - M, (E[2] - 328000) // 2 + M; m2 = np.array(np.load("data/nm/mnt_2m.npy", mmap_mode="r")[j0:j1, i0:i1], "f4"); m2[m2 < -100] = np.nan
    z = map_coordinates(m2, [(6705000 - c[:, 1]) / 2 - .5 - j0, (c[:, 0] - 328000) / 2 - .5 - i0], order=1, mode="nearest", cval=np.nan); del m2
    with rasterio.open(ILE + "MNT_nantes.tif") as r: a = r.read(1); b = r.bounds; pas = r.res[0]
    f = (c[:, 0] > b.left + 1) & (c[:, 0] < b.right - 1) & (c[:, 1] > b.bottom + 1) & (c[:, 1] < b.top - 1); zf = map_coordinates(a, [(b.top - c[f, 1]) / pas - .5, (c[f, 0] - b.left) / pas - .5], order=1, mode="nearest"); del a
    bon = np.isfinite(zf) & (zf > -100); q = np.flatnonzero(f)[bon]; z[q] = zf[bon]; fin = np.zeros(len(c), bool); fin[q] = True
    eau = shapely.union_all([g for g in (shapely.make_valid(J.shape(t["geometry"])) for t in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]) if g.intersects(BOITE)]).buffer(1); shapely.prepare(eau); z[shapely.contains(eau, shapely.points(c))] = np.nan
    x = np.zeros(n, "<u2"); y = np.zeros(n, "<u2"); sol = np.full(n, -32768, "<i2"); o = np.argsort(k, kind="stable"); deb = np.searchsorted(k[o], np.arange(n + 1))
    for i in range(n):
        t = o[deb[i]:deb[i + 1]]; v = z[t]; d = np.isfinite(v)
        if not d.any(): continue
        t, v = t[d], v[d]; s_ = np.percentile(v, 10); j = t[np.argmin(np.abs(v - s_))]; sol[i] = round(float(s_) * 100); x[i] = min(max(round((c[j, 0] - E[0]) * 4), 0), 65535); y[i] = min(max(round((E[3] - c[j, 1]) * 4), 0), 65535)
    fins = np.bincount(k, fin, n) > 0; print("  sans valeur (sur l'eau ou hors relief) :", int((sol == -32768).sum()), "· au LiDAR à 50 cm : %.1f %%" % (100 * fins.mean()), "· sol de %.1f à %.1f m, médiane %.1f m" % (sol[sol > -32768].min() / 100, sol.max() / 100, np.median(sol[sol > -32768]) / 100))
    ecrit_gz("pieds.bin", struct.pack("<2I", 0x3144504A, n) + x.tobytes() + y.tobytes() + sol.tobytes()); print(" ", poids("pieds.bin"))


# ------------------------------------------------------------------ pluie : les chemins que prend l'eau quand il pleut
def pluie():
    """pluie.bin : les axes de ruissellement de /nantes (simulation/nantes/nm_talwegs.py, LiDAR moyenné à 4 m, bâtiments en obstacles, tracés dès 1 ha drainé), recadrés.
    Chaque ligne est donnée de l'amont vers l'aval et porte la surface qui ruisselle jusqu'à elle (km², pondérée par l'occupation du sol). Ce qui passe sur les rivières et les plans d'eau de la BD TOPO est retiré."""
    from scipy.ndimage import map_coordinates
    F = json.load(open("data/nm/talwegs_4m_bati.geojson"))["features"]; G = np.array([shapely.LineString(f["geometry"]["coordinates"]) for f in F]); eff = np.array([f["properties"]["eff"] for f in F], "f4"); k = np.flatnonzero(shapely.intersects(G, BOITE)); G, eff = shapely.intersection(G[k], BOITE), eff[k]
    eau = shapely.union_all([g for g in (shapely.make_valid(J.shape(t["geometry"])) for t in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]) if g.intersects(BOITE)]).buffer(2); G = shapely.simplify(shapely.difference(G, eau), 1.)
    P, e = shapely.get_parts(G, return_index=True); ok = (shapely.get_type_id(P) == 1) & (shapely.length(P) >= 12); P, e = P[ok], eff[e[ok]]
    M = 20; j0, j1, i0, i1 = (6705000 - E[3]) // 2 - M, (6705000 - E[1]) // 2 + M, (E[0] - 328000) // 2 - M, (E[2] - 328000) // 2 + M; m2 = np.array(np.load("data/nm/mnt_2m.npy", mmap_mode="r")[j0:j1, i0:i1], "f4"); alt = lambda c: map_coordinates(m2, [(6705000 - c[:, 1]) / 2 - .5 - j0, (c[:, 0] - 328000) / 2 - .5 - i0], order=1, mode="nearest")
    L, monte = [], 0
    for g in P:
        c = shapely.get_coordinates(g); z = alt(c[[0, -1]])
        monte += z[1] > z[0] + .05                                  # pysheds les donne de l'amont vers l'aval ; celles qui montent sur le relief brut traversent une cuvette comblée par le calcul
        L.append(np.round((c - O) * 2).astype("<i2"))
    n = np.array([len(c) for c in L], "<u2"); b = struct.pack("<3I", 0x31554C50, len(L), int(n.sum())) + n.tobytes(); b += bytes(-len(b) % 4) + e.astype("<f4").tobytes() + np.concatenate(L).tobytes()
    ecrit_gz("pluie.bin", b); print("  %d lignes, %.0f km, %d points, dont %d qui remontent sur le relief brut (cuvettes comblées) · surface qui ruisselle de %.2f à %.0f ha · %s" % (len(L), shapely.length(P).sum() / 1000, n.sum(), monte, e.min() * 100, e.max() * 100, poids("pluie.bin")))


# ------------------------------------------------------------------ IRIS
def iris():
    d = json.load(open(J.D + "iris.json")); an = d["annees"][-1]; out = {}; petits = []
    for i in np.unique(numeros("iris.png")):
        if not i: continue
        o = d["iris"][i - 1]; q = {k: o[k] for k in ("n", "vn", "pop", "j", "a", "log", "rev", "pauv", "est", "fg", "an", "pa", "na", "pm", "nm", "icu") if o.get(k) is not None}
        for k, s in (("eh", "er"), ("gh", "gr")):
            v = o.get(s)
            if v and v[-1] and o.get("pop", 0) >= 100: q[k] = round(1000 * v[-1] / o["pop"])
            elif v and v[-1]: petits.append(o["n"])
        out[str(i)] = q
    print("  IRIS :", len(out), "· année", an, "· électricité", sum("eh" in q for q in out.values()), "· gaz", sum("gh" in q for q in out.values()), "· moins de 100 habitants, énergie par habitant sans signification :", sorted(set(petits)))
    out["annee_energie"] = an; ecrit("iris.json", out)


# ------------------------------------------------------------------ transports
TROU = [(355517.1, 6692357.4), (355457.9, 6691533.9)]              # ligne 2, entre Morrhonnière - Petit Port et Michelet - Sciences : les deux bouts de rail entre lesquels la BD TOPO n'a rien (OpenStreetMap a ces voies ; ce repère ne sert plus qu'à « verifier », qui compare aux rails de la BD TOPO)


def voies_tram():
    """Les tracés que suivent les lignes de tram, en (points, sens unique ?, poids) pour graphe() : les voies d'OpenStreetMap (osm_ajouts.json, chacune dessinée dans le sens de la circulation), et au-delà de ce relevé les rails de la BD TOPO.
    Quand la voie de l'autre sens est à côté, à 9 m au plus, chacune des deux est ramenée au milieu : l'aller et le retour font un seul tracé, entre les deux voies."""
    from scipy.sparse import csr_matrix, diags
    from scipy.spatial import cKDTree
    PAS, LARGE = 5, 9; V = []; cle = lambda p: (round(p[0], 2), round(p[1], 2)); ids, P = {}, []
    for e in json.load(open(J.B + "mobilier/osm_ajouts.json"))["elements"]:
        t = e.get("tags") or {}
        if t.get("railway") != "tram" or e["type"] != "way" or len(e.get("geometry") or []) < 2: continue
        p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(np.array(J.L93.transform([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])).T), PAS)); k = []
        for q in p:
            if cle(q) not in ids: ids[cle(q)] = len(P); P.append(q)
            k.append(ids[cle(q)])
        V.append((k, "service" in t))
    P = np.array(P); n = len(P); S = np.array([(a, b) for k, se in V if not se for a, b in zip(k, k[1:]) if a != b]); u = P[S[:, 1]] - P[S[:, 0]]; u /= np.hypot(*u.T)[:, None]; T = np.zeros((n, 2)); np.add.at(T, S[:, 0], u); np.add.at(T, S[:, 1], u); T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]
    # en chaque point, la voie la plus proche qui va en sens contraire, en travers de la voie : la moitié de l'écart
    N = np.c_[-T[:, 1], T[:, 0]]; c = np.flatnonzero(np.hypot(*T.T) > .5); i, j = STRtree(shapely.linestrings(np.stack([P[S[:, 0]], P[S[:, 1]]], 1))).query(shapely.linestrings(np.stack([P[c] - N[c] * LARGE, P[c] + N[c] * LARGE], 1)), predicate="intersects"); i = c[i]
    w = P[S[j, 0]] - P[i]; x = (w[:, 0] * u[j, 1] - w[:, 1] * u[j, 0]) / (N[i, 0] * u[j, 1] - N[i, 1] * u[j, 0] + 1e-12); ok = ((T[i] * u[j]).sum(1) < -.8) & (np.abs(x) > 2) & (np.abs(x) <= LARGE); d = np.full(n, np.nan)
    for a, b in sorted(zip(i[ok], x[ok]), key=lambda q: -abs(q[1])): d[a] = b / 2
    D = np.where(np.isnan(d), 0, d)[:, None] * N; A = csr_matrix((np.ones(2 * len(S)), (np.r_[S[:, 0], S[:, 1]], np.r_[S[:, 1], S[:, 0]])), shape=(n, n)); A.data[:] = 1; M = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A; vu = ~np.isnan(d)
    for _ in range(4): trou = ~vu & (A @ vu.astype(float) > 0); D[trou] = ((A @ (D * vu[:, None])) / np.maximum(A @ vu.astype(float), 1)[:, None])[trou]; vu |= trou      # un manque de quelques mètres entre deux points sûrs, et le bout d'une voie, prennent l'écart de leurs voisins
    for _ in range(10): D[c] = (D[c] + (M @ D)[c]) / 2              # là où les voies s'écartent ou se rejoignent, le tracé passe en douceur de l'une à l'entre-deux
    Q = P + D; out = [(Q[k], not se, 2 if se else 1) for k, se in V]
    sens = {a: k for k, (l, se) in enumerate(V) if not se for a in l}; K = cKDTree(Q[c]); lien = set()      # les deux sens, ramenés au même endroit, communiquent (un arrêt est posé sur l'un ou l'autre) : 3 m de pénalité, assez peu pour changer de voie à l'arrêt même
    for a in c:
        for b in c[K.query_ball_point(Q[a], 3)]:
            if a < b and T[a] @ T[b] < -.8 and np.hypot(*(P[a] - P[b])) > 2 and abs((Q[a] - Q[b]) @ N[a]) < .5 and sens[a] != sens[b]: lien.add((a, b))
    out += [(np.array([Q[a], Q[b]]), False, 3 / max(math.dist(Q[a], Q[b]), .01)) for a, b in lien]
    # au-delà du relevé : la BD TOPO, raccordée au point d'OpenStreetMap le plus proche
    U = shapely.union_all([shapely.LineString(P[k]) for k, _ in V]); Z = U.buffer(12); K = cKDTree(Q); km = 0; racc = []
    for f in J.feats("voie_ferree.geojson"):
        if f["properties"]["nature"] != "Tramway" or f["properties"]["etat_de_l_objet"] != "En service": continue
        for g in shapely.get_parts(shapely.LineString(shapely.get_coordinates(J.shape(f["geometry"]))).difference(Z)):
            if g.length < 1: continue
            p = shapely.get_coordinates(g); km += g.length / 1000; out.append((p, False, 1))
            for b in (p[0], p[-1]):
                if abs(U.distance(shapely.Point(b)) - 12) < .1: a = K.query(b)[1]; out.append((np.array([b, Q[a]]), False, 1)); racc.append((b - O).round().astype(int).tolist())
    print("  voies de tram d'OpenStreetMap : %.1f km, dont %.0f %% à côté de la voie de l'autre sens (tracé au milieu) · au-delà de ce relevé, BD TOPO : %.1f km, raccords :" % (sum(shapely.LineString(P[k]).length for k, _ in V) / 1000, 100 * np.mean(~np.isnan(d[c])), km), racc, flush=True); return out


def sans_retour(p):
    """Une suite de points sans ses allers-retours de moins de 4 m : à un arrêt de tram, le trajet passe d'une voie à l'autre et peut reculer de quelques pas."""
    p = [tuple(q) for q in p]; k = 1
    while 0 < k < len(p) - 1:
        a, b = np.subtract(p[k], p[k - 1]), np.subtract(p[k + 1], p[k]); u, v = np.hypot(*a), np.hypot(*b)
        if min(u, v) < 4 and a @ b < -.7 * u * v: del p[k]; k = max(1, k - 1)
        else: k += 1
    return np.array(p)


def transport():
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree
    z = zipfile.ZipFile(J.B + "gtfs.zip"); lit = lambda n, **k: pd.read_csv(z.open(n + ".txt"), dtype=str, keep_default_na=False, **k)      # la ligne « NA » n'est pas une valeur absente
    st, ro, tr, cal, exc = lit("stops"), lit("routes"), lit("trips", usecols=["route_id", "service_id", "trip_id", "shape_id"]), lit("calendar"), lit("calendar_dates")
    # le jour ordinaire : un jour de semaine dont le nombre total de voyages est le plus courant, au milieu de la période
    actifs = collections.defaultdict(set); jour = lambda s: datetime.datetime.strptime(s, "%Y%m%d").date()
    for r in cal.itertuples():
        d, f = jour(r.start_date), jour(r.end_date)
        while d <= f:
            if r[2 + d.weekday()] == "1": actifs[d].add(r.service_id)
            d += datetime.timedelta(1)
    for r in exc.itertuples(): (actifs[jour(r.date)].add if r.exception_type == "1" else actifs[jour(r.date)].discard)(r.service_id)
    nbs = tr.groupby("service_id").size().to_dict(); tot = {d: sum(nbs.get(s, 0) for s in a) for d, a in sorted(actifs.items()) if d.weekday() < 5}; mode = collections.Counter(tot.values()).most_common(1)[0][0]; j = [d for d in tot if tot[d] == mode]; ordi = j[len(j) // 2]
    voy = tr[tr.service_id.isin(actifs[ordi])].groupby("route_id").size().to_dict(); print("  jour ordinaire :", ordi, "·", mode, "voyages (", len(j), "jours pareils )", flush=True)
    # les parcours de chaque ligne : ceux qui font au moins 3 % de ses voyages (les autres sont des déviations ou des rentrées au dépôt)
    rep = tr.drop_duplicates("shape_id"); nb = tr.groupby(["route_id", "shape_id"]).size().reset_index(name="n"); nb = nb[nb.n >= .03 * nb.groupby("route_id").n.transform("sum")].sort_values(["route_id", "n"], ascending=[True, False]); rep = rep[rep.shape_id.isin(nb.shape_id)]; garde = set(rep.trip_id); q = []
    for c in lit("stop_times", usecols=["trip_id", "stop_id", "stop_sequence"], chunksize=1000000): q.append(c[c.trip_id.isin(garde)])
    t = pd.concat(q); t["stop_sequence"] = t.stop_sequence.astype(int); suite = t.sort_values(["trip_id", "stop_sequence"]).groupby("trip_id").stop_id.agg(list).to_dict(); trip = dict(zip(rep.shape_id, rep.trip_id))
    X, Y = J.L93.transform(st.stop_lon.astype(float).values, st.stop_lat.astype(float).values); X, Y = dict(zip(st.stop_id, X)), dict(zip(st.stop_id, Y)); nom = dict(zip(st.stop_id, st.stop_name)); ro = ro.set_index("route_id")
    parcours = {r: [suite[trip[s]] for s in g.shape_id] for r, g in nb.groupby("route_id")}; loin = shapely.box(E[0] - 300, E[1] - 300, E[2] + 300, E[3] + 300); shapely.prepare(loin)
    paires = collections.defaultdict(set)                          # par réseau : les paires d'arrêts voisins qui passent dans l'emprise
    for r, L in parcours.items():
        for l in L:
            for a, b in zip(l, l[1:]):
                if a != b and shapely.intersects(loin, shapely.LineString([(X[a], Y[a]), (X[b], Y[b])])): paires[ro.route_type[r]].add((a, b))
    zone = shapely.box(E[0] - 12000, E[1] - 12000, E[2] + 12000, E[3] + 12000)
    def graphe(lignes):                                            # le même que jumeau.py : (points, sens unique ?, poids)
        ids = {}; pts = []; I, K, V = [], [], []
        def nd(p):
            k = (round(p[0], 1), round(p[1], 1))
            if k not in ids: ids[k] = len(pts); pts.append(p)
            return ids[k]
        for p, sens, w in lignes:
            p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 25))
            for a, b in zip(p[:-1], p[1:]): i, k = nd(a), nd(b); d = max(math.dist(a, b), .01) * w; I.extend((i, k)); K.extend((k, i)); V.extend((d, d * (4 if sens else 1)))
        return np.array(pts), csr_matrix((V, (I, K)), shape=(len(pts),) * 2)
    PDS = {1: 3, 2: 1.3, 3: 1.1, 4: 1, 5: 1}; Q = {}; droits = []
    route = [(p, s, PDS[c]) for c, s, _, p in J.routes() if zone.contains(shapely.Point(p[0][:2]))]; print("  tronçons de rue :", len(route), flush=True)
    GR = graphe(route)
    for modes, (pts, G) in ((("0",), graphe(voies_tram())), (("3", "11"), GR)):
        T = cKDTree(pts); pr = sorted(set().union(*(paires[m] for m in modes))); ua = {s: T.query((X[s], Y[s])) for p in pr for s in p}; dep = collections.defaultdict(list)
        for a, b in pr: dep[ua[a][1]].append((a, b))
        src = list(dep)
        for o in range(0, len(src), 100):
            lot = src[o:o + 100]; d, pre = dijkstra(G, indices=lot, return_predecessors=True, limit=20000)
            for l, s in enumerate(lot):
                for a, b in dep[s]:
                    e = ua[b][1]; vol = math.dist((X[a], Y[a]), (X[b], Y[b])); ch = []
                    if np.isfinite(d[l, e]) and ua[a][0] < 60 and ua[b][0] < 60:
                        k = e
                        while k != s and k >= 0: ch.append(k); k = pre[l, k]
                        ch.append(s); c = pts[ch[::-1]]
                        if len(ch) < 2 or np.hypot(*np.diff(c, axis=0).T).sum() > (2.5 if vol < 1000 else 8) * vol + 300: ch = []      # deux arrêts éloignés peuvent être séparés par la Loire
                    if ch: Q[a, b] = shapely.get_coordinates(shapely.simplify(shapely.LineString(c), .1 if modes == ("0",) else .3))
                    else: droits.append((nom[a], nom[b]))
    print("  paires d'arrêts :", {m: len(p) for m, p in paires.items()}, "· sans chemin, en ligne droite :", droits, flush=True)
    for m in paires.values():
        for a, b in m: Q.setdefault((a, b), np.array([(X[a], Y[a]), (X[b], Y[b])]))
    # assemblage : chaque parcours, du plus fréquent au plus rare, n'ajoute que ce qui n'est pas déjà tracé à 6 m près
    lignes, num, controle = [], {}, []
    for r in sorted(parcours, key=lambda r: int(ro.route_sort_order[r])):
        faits, deja, tout = [], set(), []                          # faits : listes de points
        for l in parcours[r]:
            suite_ = False                                         # le tracé en cours se prolonge-t-il ?
            for a, b in zip(l, l[1:]):
                if (a, b) not in Q: suite_ = False; continue
                if (a, b) in deja: suite_ = False; continue
                deja.add((a, b)); p = shapely.LineString(Q[a, b])
                if p.length < 1: continue
                tout.append(p); vieux = shapely.MultiLineString([f for f in faits if len(f) > 1]) if faits else None; reste = p.difference(vieux.buffer(6)) if vieux else p
                if vieux and vieux.distance(shapely.Point(p.coords[0])) < .05 and p.intersection(vieux.buffer(.05)).length < 1 and reste.length > p.length - 14: reste = p      # rien en commun que le point de départ : tel quel
                for m in sorted((m for m in shapely.get_parts(reste) if m.length > 15), key=lambda m: p.project(shapely.Point(m.coords[0]))):
                    c = [tuple(v) for v in m.coords]
                    if vieux:                                      # les bouts coupés à 6 m rejoignent le tracé existant
                        for k, bout in ((0, c[0]), (len(c), c[-1])):
                            v = shapely.Point(bout); d = vieux.distance(v)
                            if .05 < d < 6.5: u = shapely.shortest_line(v, vieux).coords[1]; c = [u, *c] if k == 0 else [*c, u]
                    if suite_ and math.dist(faits[-1][-1], c[0]) < .06: faits[-1] += c[1:]
                    else: faits.append(c)
                    suite_ = math.dist(c[-1], p.coords[-1]) < .06
                if reste.is_empty: suite_ = False
        if not faits: continue
        ml = shapely.line_merge(shapely.simplify(shapely.MultiLineString(faits), .1 if ro.route_type[r] == "0" else .8)); cou = [g for g in shapely.get_parts(shapely.intersection(ml, BOITE)) if g.geom_type == "LineString" and g.length > 5]
        if not cou: continue
        cou = [shapely.LineString(sans_retour(g.coords)) if ro.route_type[r] == "0" else g for g in shapely.get_parts(shapely.line_merge(shapely.MultiLineString(cou)))]; cou.sort(key=lambda g: -g.length); num[r] = len(lignes); v = shapely.MultiLineString(cou)
        for p in tout:
            for g in (g for g in shapely.get_parts(shapely.intersection(p, BOITE)) if g.length > 0): controle.append((ro.route_short_name[r], float(shapely.distance(shapely.points(shapely.get_coordinates(shapely.segmentize(g, 10))), v).max())))
        c = ro.route_color[r]; lignes.append([ro.route_short_name[r], ro.route_long_name[r], "#" + (c or "888888"), int(ro.route_type[r]), int(voy.get(r, 0)), [[round(float(v), 1) for v in (shapely.get_coordinates(g) - O).ravel()] for g in cou]])
    e = np.array([d for _, d in controle]); print("  lignes :", len(lignes), "· polylignes :", sum(len(l[5]) for l in lignes), "· un parcours s'écarte du tracé de sa ligne de %.1f m au plus, %.1f m pour 99 %% des tronçons" % (e.max(), np.quantile(e, .99)), [c for c in controle if c[1] > 16][:12])
    # arrêts : même nom, à moins de 120 m
    sert = collections.defaultdict(set)
    for r in num:
        for l in parcours[r]:
            for s in l:
                if E[0] <= X[s] <= E[2] and E[1] <= Y[s] <= E[3]: sert[s].add(num[r])
    par = collections.defaultdict(list); arrets = []
    for s in sorted(sert): par[nom[s]].append(s)
    for n, L in sorted(par.items()):
        while L:
            g = [L.pop(0)]
            while k := [s for s in L if any(math.dist((X[s], Y[s]), (X[v], Y[v])) < 120 for v in g)]: g += k; L = [s for s in L if s not in k]
            q = [s for s in g if any(lignes[i][3] == 0 for i in sert[s])] or g; arrets.append([round(float(np.mean([X[s] for s in q])) - O[0], 1), round(float(np.mean([Y[s] for s in q])) - O[1], 1), n, sorted(set().union(*(sert[s] for s in g)))])      # une station de tram reste au bord de ses rails
    ecrit("transport.json", {"lignes": lignes, "arrets": arrets}); print("  arrêts :", len(arrets))


# ------------------------------------------------------------------ points
LIEU = re.compile(r"^(?:grande |la |selas )*pharmacie (?:(?:de la|de l|du|des|de toutes) |de (?:beaulieu|beautour|malakoff|paris|sevres)$|saint|sainte|(?:grande ouche|atout sud|place |prairie au duc|rond point|talensac|verte$))|^grande pharmacie de paris$", re.I)
ENSEIGNES = {"aldi": "Aldi", "lidl": "Lidl", "auchan": "Auchan", "biocoop": "Biocoop", "carrefour": "Carrefour", "monoprix": "Monoprix", "galeries lafayette": "Galeries Lafayette", "chlorophylle": "Chlorophylle"}


def points():
    d = json.load(open(J.D + "points.json")); CAT = d["cat"]; P = []; ote = collections.Counter()
    for c, x, y, nom, _, *info in d["p"]:
        if not (E[0] <= x <= E[2] and E[1] <= y <= E[3]): continue
        k = CAT[c]
        if nom.lower().startswith("fin de droit"): ote["crèche fermée"] += 1; continue      # l'INSEE garde un temps les établissements dont l'autorisation a pris fin
        if k == "pharmacie" and not LIEU.search(nom): ote["nom d'officine"] += 1; nom = "Pharmacie"      # souvent le patronyme du titulaire
        if k == "marche":                                         # l'INSEE donne la société exploitante : on ne garde que les enseignes connues
            v = next((v for m, v in ENSEIGNES.items() if m in nom.lower()), ""); ote["société de supermarché"] += not v; nom = v
        if k in ("icpe", "seveso") and J.nom_de_personne(nom): ote["nom de personne"] += 1; nom = "Site classé"
        P.append([c, x - O[0], y - O[1], nom, *info])
    S = []
    for n, t in (("znieff1", "ZNIEFF de type 1"), ("sic", "Natura 2000 (habitats)"), ("zps", "Natura 2000 (oiseaux)")):      # le point est placé dans la partie du site visible ici, pas au milieu du site entier
        for f in J.feats(n + ".geojson"):
            g = J.geom(f).intersection(BOITE); q = f["properties"]
            if g.area > 1000: p = max(shapely.get_parts(g), key=shapely.area).representative_point(); S.append([round(p.x) - O[0], round(p.y) - O[1], q["nom_site"].capitalize() if q["nom_site"].isupper() else q["nom_site"], t, q["url_fiche"]])
    ecrit("points.json", {"cat": CAT, "p": P, "sites": S}); print("  ", dict(collections.Counter(CAT[p[0]] for p in P)), "· sites :", len(S), "· ôtés :", dict(ote))


# ------------------------------------------------------------------ arbres
def arbres():
    A = json.load(open(J.B + "arbres.json")); d = pd.DataFrame([{**{k: a[k] for k in ("lib_genre", "lib_espece", "lib_hauteur_totale", "annee_plantation")}, "lon": a["geo_point_2d"]["lon"], "lat": a["geo_point_2d"]["lat"]} for a in A]); del A
    x, y = J.L93.transform(d.lon.values, d.lat.values); an = pd.to_numeric(d.annee_plantation, errors="coerce"); an = an.where(an.between(1500, 2027))
    h = d.lib_hauteur_totale.map(J.HAUT); est = h.isna(); dec = (an // 10).fillna(0)      # hauteur absente : même règle que jumeau.py
    for g in ([d.lib_genre, dec], [d.lib_genre]): h = h.fillna(h.groupby(g).transform("median"))
    h = h.fillna(h.median()); genre = d.lib_genre.fillna("Inconnu"); esp = (genre + " " + d.lib_espece.fillna("").replace("sp.", "")).str.strip()
    q = np.flatnonzero((x >= E[0]) & (x <= E[2]) & (y >= E[1]) & (y <= E[3])); q = q[np.lexsort((x[q] // 250, y[q] // 250))]; n = len(q); cod, noms = pd.factorize(esp.values[q], sort=True); G = dict(zip(esp.values[q], genre.values[q]))
    cols = [np.round((x[q] - O[0]) * 4).astype("<i2"), np.round((y[q] - O[1]) * 4).astype("<i2"), cod.astype("<u2"), np.nan_to_num(an.values[q]).astype("<u2"), np.round(h.values[q] * 4).astype("u1"), np.zeros(n, "u1")]      # remarquable : l'inventaire n'a pas ce champ
    ecrit_gz("arbres.bin", struct.pack("<2I", 0x3141414A, n) + b"".join(c.tobytes() for c in cols)); print(" ", poids("arbres.bin"), n, "arbres · année connue : %.0f %%" % (100 * np.isfinite(an.values[q]).mean()), "· hauteur estimée : %.0f %%" % (100 * est.values[q].mean()), "· espèce inconnue : %.0f %%" % (100 * (genre.values[q] == "Inconnu").mean()))
    ecrit("especes.json", [[s, G[s]] for s in noms])


# ------------------------------------------------------------------ crues : la lecture de /nantes (nantes.html), en Python
class Nantes:
    """La grille précise (30 m), les forçages et le décodage des résultats, recopiés de nantes.html : mêmes formules, mêmes arrondis."""
    def __init__(s):
        s.M = json.load(open("app/site/meta.json")); s.LO = json.load(open("app/site/loire.json")); s.HI = json.load(open("app/site/historique.json")); s.NW, s.NH, s.dx = s.M["W"], s.M["H"], s.M["dx"]
        a = np.asarray(Image.open("app/site/grille_a.png").convert("RGB")).astype(int); b = np.asarray(Image.open("app/site/grille_b.png").convert("RGB")); assert a.shape[:2] == (s.NH, s.NW)
        z = ((a[..., 0] << 8 | a[..., 1]) / 500 - 10).astype("f4"); s.bat = b[..., 0].astype(int); s.mk = b[..., 1].astype(int); z[s.mk & 1 > 0] = np.maximum(z[s.mk & 1 > 0], 0); s.z = z.astype("f8"); s.nErd = int((s.mk & 8 > 0).sum())
        s.loire, s.erd = (s.mk & 1 > 0) & (s.mk & 8 == 0), s.mk & 8 > 0; s.zq = np.floor(s.z / .02 + .5).astype(int); s.lits(); s.fixe = s.mk & 13 > 0
    def lits(s):                                                   # l'état de repos ajoute au lit des rivières les cases mouillées à moins de 3 cases d'un cours d'eau
        from scipy.ndimage import maximum_filter
        b = open("app/site/repos_fin.bin", "rb").read(); m, w, h, n = struct.unpack("<4I", b[:16]); assert (m, w, h, len(b)) == (0x52455030, s.NW, s.NH, 16 + 16 * n)
        e = np.zeros(s.NW * s.NH); e[np.frombuffer(b, "<u4", n, 16)] = np.frombuffer(b, "<f4", n, 16 + 4 * n); e = e.reshape(s.NH, s.NW)
        s.mk[maximum_filter((s.mk & 14 > 0).astype("u1"), 7, mode="constant").astype(bool) & (s.mk & 13 == 0) & (e > .05)] |= 4
    # -- forçages
    def scenario(s, P, DUR): s.P, s.DUR, s.ERS = P, DUR, None
    @staticmethod
    def bosse(t, t0, up, dn): return .5 - .5 * math.cos(math.pi * min(max((t - (t0 - up)) / up if t < t0 else 1 - (t - t0) / dn, 0), 1))
    @staticmethod
    def parJour(a, t): x = min(max(t / 24 - .5, 0), len(a) - 1); i = min(math.floor(x), len(a) - 2); return a[i] + (a[i + 1] - a[i]) * (x - i)
    def maree(s, t):
        T = s.M["tide"]; v = T["v"]; per = 24.84 / T["dt"]; x = (t - 72.25 - T["t0"]) / T["dt"]
        if x > len(v) - 2: x -= math.ceil((x - (len(v) - 2)) / per) * per
        i = math.floor(x); return v[0] if i < 0 else v[-1] if i >= len(v) - 1 else v[i] + (v[i + 1] - v[i]) * (x - i)
    def astro(s, ms):
        r = math.pi / 180; d = (ms - 946728000000) / 864e5; hu = ms % 864e5 / 36e5; S, h, p, N = 218.3165 + 13.17639648 * d, 280.4661 + .98564736 * d, 83.3535 + .11140353 * d, (125.0445 - .05295377 * d) * r; cN, sN = math.cos(N), math.sin(N); fm, um, m = 1 - .037 * cN, -2.1 * r * sN, 0
        for n, (amp, ph) in s.LO["ondes"].items():
            (a, b, c, e), k = s.LO["arg"][n]; v = (a * 15 * hu + b * S + c * h + e * p + k) * r; f = 1
            if n in ("M2", "N2", "MS4"): f = fm; v += um
            elif n in ("M4", "MN4"): f = fm * fm; v += 2 * um
            elif n == "K2": f = 1.024 + .286 * cN; v -= 17.7 * r * sN
            elif n == "K1": f = 1.006 + .115 * cN; v -= 8.9 * r * sN
            elif n == "O1": f = 1.009 + .187 * cN; v += 10.8 * r * sN
            m += f * amp * math.cos(v - ph)
        return m
    def loZm(s, q): p = s.LO["p"]; k = q / 1000; return p[0] + p[1] * k + p[2] * k * k + p[3] * math.sqrt(k)
    MER = {"ix": [0.888, 1.206, 1.698, 2.239, 3.089, 3.919, 4.957, 5.917], "dm": [1.013, 0.906, 0.761, 0.633, 0.494, 0.393, 0.299, 0.236], "dp": [0.950, 0.903, 0.775, 0.799, 0.779, 0.785, 0.613, 0.489], "db": [0.933, 0.630, 0.389, 0.285, 0.221, 0.181, 0.141, 0.120], "mp": 2.753, "mb": -2.802}
    def reportMer(s, c, m):                                        # la part d'une mer plus haute qui arrive à Nantes (table du modèle 1D de l'estuaire, recopiée de nantes.html)
        if not s.P.get("mer"): return 0
        K = s.MER; itp = lambda Y: float(np.interp(c, K["ix"], Y)); dm = itp(K["dm"]); f = min(max(m / (K["mp"] if m >= 0 else K["mb"]), 0), 1); return s.P["mer"] * (dm + (itp(K["dp"] if m >= 0 else K["db"]) - dm) * f)
    FIL = {"c": [0.8, 1.5, 2.2, 2.75, 3.9], "ile": [0, 0.027, 0.086, 0.126, 0.2], "bel": [0, 0.104, 0.283, 0.336, 0.336], "am": [0, 0.1, 0.215, 0.26, 0.26]}
    def crue(s, t):
        P = s.P
        if P.get("crJ"): return s.parJour(P["crJ"], t)
        m0 = min(P["pic"], .9 + .35 * max(P["pic"] - .9, 0)); return m0 + (P["pic"] - m0) * s.bosse(t, 72, 48, 60)
    def niveau(s, t):
        P = s.P; clip = lambda x, a, b: min(max(x, a), b)
        if P.get("qJ"): q = s.parJour(P["qJ"], t); p = s.LO["p"]; c = s.loZm(q); m = s.astro(P["t0"] + t * 36e5); return c + 1 / (1 + (q / 1000 / p[4]) ** p[5]) * m + s.parJour(P["resJ"], t) + P["sur"] * s.bosse(t, 72, 18, 18) + s.reportMer(c, m)
        m0 = min(P["pic"], .9 + .35 * max(P["pic"] - .9, 0)); c = m0 + (P["pic"] - m0) * s.bosse(t, 72, 48, 60); a = P["amort"] * (1 - .6 * clip((c - 2) / 4, 0, 1)); m = s.maree(t) - s.M["tide"]["mean"]; return c + a * m + P["sur"] * s.bosse(t, 72, 18, 18) + s.reportMer(c, m)
    def qErdre(s, t):
        P = s.P
        if P.get("erJ"): return 2.1 * s.parJour(P["erJ"], t)
        b = min(15 + .08 * P["sev"], P["sev"]); return 2.1 * .12 * (b + (P["sev"] - b) * s.bosse(t, 70, 40, 50))
    def erdre(s, t):
        E0 = s.M["erdre_z"]
        if s.ERS is None:
            A0 = max(s.nErd * s.dx * s.dx, 1e6) * 1.5; e = E0; s.ERS = [E0]
            for k in range(s.DUR * 4):
                qi = s.qErdre(k / 4); head = e - s.niveau(k / 4); A = A0 * (1 + max(e - E0, 0)); qo = min(150 * math.sqrt(head), max(qi + (e - E0) * A / 21600, 0), head * A / 900 + qi) if head > 0 else 0; e = min(max(e + (qi - qo) * 900 / A, E0), E0 + 3); s.ERS.append(e)
        x = min(max(t * 4, 0), len(s.ERS) - 1); i = min(math.floor(x), len(s.ERS) - 2); e = s.ERS[i] + (s.ERS[i + 1] - s.ERS[i]) * (x - i); n = s.niveau(t); return max(e, n) if n > 6 else e
    # -- dates réelles : la période simulée autour d'une date
    def jour(s, d): return (datetime.date.fromisoformat(d) - datetime.date.fromisoformat(s.HI["d0"])).days
    def fenetre(s, i):
        q, v, r, n = s.HI["q"], s.HI["s"], s.HI["r"], s.HI["n"]; i = min(max(i, 6), n - 6); m5 = lambda a: max(a[i + k] or 0 for k in range(-2, 3)); qm, sm = m5(q), m5(v); act = lambda k: (qm >= 2000 and (q[k] or 0) >= .7 * qm) or (sm >= 80 and (v[k] or 0) >= .3 * sm) or (r[k] or 0) >= 15; a, b = i - 2, i + 2
        while a > i - 6 and a > 0 and act(a - 1): a -= 1
        while b < i + 5 and b < n - 1 and act(b + 1): b += 1
        return a, b
    # -- images
    def ouvre(s, id, dossier="app/site/resultats/"):
        b = gzip.open(f"{dossier}fin_{id}.bin").read(); m, w, h, nf, sl = struct.unpack("<5I", b[:20]); assert (m, w, h) == (0x3143454C, s.NW, s.NH); sg = json.loads(b[20:20 + sl]); P = sg[6]; assert sg[:4] == [1, 1, s.NW, s.NH] and nf == sg[4] + 1
        if "i0" in P: P["t0"] = datetime.datetime.fromisoformat(s.HI["d0"] + "T00:00:00+00:00").timestamp() * 1000 + P["i0"] * 864e5      # la signature arrondit à 6 chiffres
        s.scenario(P, sg[4]); o = 20 + (sl + 3 & ~3); ln = np.frombuffer(b, "<u4", nf, o + 4 * nf); o += 8 * nf; F = []
        for l in ln: F.append(b[o:o + l]); o += int(l)
        return F
    @staticmethod
    def varints(b):
        a = np.frombuffer(b, "u1").astype("i8"); fin = np.flatnonzero(a < 128)
        if not len(fin): return np.zeros(0, "i8")
        deb = np.r_[0, fin[:-1] + 1]; rang = np.arange(len(a)) - np.repeat(deb, fin - deb + 1); return np.add.reduceat((a & 127) << 7 * rang, deb)
    def applique(s, cur, fr):                                      # ajoute une image à l'état décodé
        v = []; p = 0
        for _ in range(2):
            x = d = 0
            while True:
                o = fr[p]; p += 1; x |= (o & 127) << d; d += 7
                if o < 128: break
            v.append(x)
        n, og = v; g = s.varints(fr[p:p + og]).reshape(-1, 2); w = s.varints(fr[p + og:]); assert len(g) == n and g[:, 1].sum() == len(w)
        if n: r = g[:, 1]; f = np.cumsum(g.sum(1)); cur[np.repeat(f - np.r_[0, np.cumsum(r)[:-1]] - r, r) + np.arange(len(w))] += np.where(w & 1, -(w + 1 >> 1), w >> 1)
    def hauteur(s, cur, t):                                        # aller(k) : la hauteur d'eau partout, la Loire et l'Erdre à leur niveau imposé
        q = cur.reshape(s.NH, s.NW); h = np.where(q > 0, np.maximum((q + s.zq) * .02 - s.z, 0), 0); eta = s.niveau(t); sl = .015 + .035 * min(max((eta - 3) / 4, 0), 1); sec = h
        k = (s.M["bbox"][0] + .5 * s.dx - s.M["anne_x"] + np.arange(s.NW) * s.dx) / 1000; fil = sl * k
        if s.P.get("pente"):                                       # la ligne d'eau en trois pentes (FIL de nantes.html), selon le niveau moyen de la Loire sans la marée
            c = s.loZm(s.parJour(s.P["qJ"], t)) if s.P.get("qJ") else s.crue(t); a, b, d = (float(np.interp(c, s.FIL["c"], s.FIL[v])) for v in ("ile", "bel", "am")); fil = sl * np.minimum(k + 3.3, 0) + a * np.clip(k, -3.3, 7.53) + b * np.clip(k - 7.53, 0, 3.18) + d * np.maximum(k - 10.71, 0)
        h = np.where(s.loire, np.maximum(eta + fil - s.z, 0), h); return sec, np.where(s.erd, np.maximum(s.erdre(t) - s.z, 0), h), eta
    def chiffres(s, h):                                            # stats() : « sous l'eau » (km²) et « de quartiers bâtis touchés, plus de 20 cm » (ha)
        m = ~s.fixe & (h > .05); return m.sum() * s.dx * s.dx / 1e6, (s.bat * (m & (h > .2) & (s.bat > 64))).sum() / 255 * s.dx * s.dx / 1e4


MER_D = "data/jumeau/crues/"
MER_2100 = [("classique", "Hiver classique, mer de 2100", "La même grande marée et le même coup de vent, avec la mer 1 m plus haut"), ("1910", "Crue de 1910, mer de 2100", "La même crue, avec la mer 1 m plus haut")]


def fenetre_crue(N):                                               # les cases de 30 m qui couvrent l'emprise : colonnes c0 à c1, lignes l0 à l1 (exclues)
    x0, _, _, y1 = N.M["bbox"]; dx = int(N.dx); return (E[0] - x0) // dx, -((x0 - E[2]) // dx), (y1 - E[3]) // dx, -((E[1] - y1) // dx)


def crues():
    N = Nantes(); c0, c1, l0, l1 = fenetre_crue(N); l, h = c1 - c0, l1 - l0; F = np.s_[l0:l1, c0:c1]; X, Y = N.M["bbox"][0] + c0 * 30, N.M["bbox"][3] - l0 * 30; print("  fenêtre :", l, "×", h, "cases, coin nord-ouest", (X, Y), flush=True)
    ecrit_gz("crue_sol.bin", np.round(N.z[F] * 100).astype("<i2").tobytes()); page = open("app/site/nantes.html").read(); L = []
    for id, nom, d in re.findall(r'\{id:"(\w+)", n:\d, nom:"([^"]+)", d:"([^"]+)"', page): L.append((id, nom, d, None))
    for e in N.HI["ev"]: a, _ = N.fenetre(N.jour(e["d"])); L.append((f"h{a}", e["t"], e["s"], (datetime.date.fromisoformat(N.HI["d0"]) + datetime.timedelta(a)).isoformat()))
    fic = {f[4:-4] for f in os.listdir("app/site/resultats") if f.startswith("fin_")}; assert fic == {q[0] for q in L}, fic ^ {q[0] for q in L}
    for id, nom, d in MER_2100:                                    # les mêmes situations avec la mer 1 m plus haut : calculées par /nantes (?ecrire-resultats&mer=1), rangées hors du site
        if os.path.exists(f"{MER_D}fin_{id}-mer100.bin"): L.insert([q[0] for q in L].index(id) + 1, (id + "-mer100", nom, d, None))
    liste = []
    for id, nom, d, debut in L:
        fr = N.ouvre(id, MER_D if id.endswith("-mer100") else "app/site/resultats/"); cur = np.zeros(N.NW * N.NH, "i8"); S, km, ha, lo = [], [], [], []
        for k, f in enumerate(fr):
            N.applique(cur, f); sec, e, eta = N.hauteur(cur, k); a, b = N.chiffres(sec); km.append(a); ha.append(b); lo.append(eta); e = e[F]; S.append(np.where(e >= .03, np.round((N.z[F] + e) * 100), -32768).astype("<i2"))
        S = np.stack(S)
        for pas in (1, 2, 3):                                      # une image par heure ; toutes les 2 ou 3 heures si le fichier dépasse 1 Mo
            s = S[::pas]; dif = np.concatenate([s[:1].view("<u2"), s[1:].view("<u2") - s[:-1].view("<u2")]).reshape(len(s), -1).view("u1").reshape(len(s), -1, 2)
            z = gzip.compress(struct.pack("<4I", 0x3155434A, l, h, len(s)) + dif.transpose(0, 2, 1).tobytes(), 9, mtime=0)
            if len(z) < 1e6: break
        open(C + f"crue_{id}.bin", "wb").write(z); r = lambda a, n: [round(float(v), n) for v in a[::pas]]
        liste.append({"id": id, "nom": nom, "d": d, "debut": debut, "pas_h": pas, "n": len(s), "km2": r(km, 4), "ha": r(ha, 3), "loire": r(lo, 4), "ko": round(len(z) / 1024)}); print("  %-10s %4d Ko, une image toutes les %d h, %d images · fin : %.1f km², %.0f ha, Loire %.2f m · plus fort : %.1f km², %.0f ha" % (id, len(z) / 1024, pas, len(s), km[-1], ha[-1], lo[-1], max(km), max(ha)), flush=True)
    ecrit("crues.json", {"x0": X - O[0], "z0": O[1] - Y, "pas": 30, "l": l, "h": h, "sol": "crue_sol.bin", "liste": liste})


def bilan():
    """Ajoute à crues.json, image par image : « bat », les bâtiments de la maquette avec plus de 20 cm d'eau au pied, et « hab », leurs habitants estimés.
    Un bâtiment est touché quand le modèle met de l'eau dans la case de 30 m où se trouve le bas de son pied, et que cette eau dépasse de 20 cm le sol du LiDAR à cet endroit (pieds.bin).
    Une case sèche pour le modèle ne compte donc jamais, même si une voisine est mouillée plus haut : couches.js applique la même règle."""
    c = json.load(open(C + "crues.json")); l, h = c["l"], c["h"]
    b = gzip.open(C + "pieds.bin").read(); n = struct.unpack("<2I", b[:8])[1]; x, y = np.frombuffer(b, "<u2", 2 * n, 8).reshape(2, n) / 4; sp = np.frombuffer(b, "<i2", n, 8 + 4 * n).astype(int); hab = np.frombuffer(gzip.open(C + "batiments.bin").read(), "<u2", n, 16) / 10
    i = np.clip(((E[0] - O[0] + x - c["x0"]) // 30).astype(int), 0, l - 1); j = np.clip(((O[1] - E[3] + y - c["z0"]) // 30).astype(int), 0, h - 1); case = j * l + i
    for q in c["liste"]:
        f = gzip.open(C + f"crue_{q['id']}.bin").read(); nk = struct.unpack("<4I", f[:16])[3]; o = np.frombuffer(f, "u1", offset=16).reshape(nk, 2, h * l); S = np.cumsum(o[:, 0].astype("u2") | o[:, 1].astype("u2") << 8, axis=0, dtype="u2").view("i2"); q["bat"], q["hab"] = [], []
        for s_ in S:
            e = s_[case].astype(int); t = (sp > -32768) & (e > -32768) & (e - sp >= 20); q["bat"].append(int(t.sum())); q["hab"].append(int(round(hab[t].sum())))
        k = int(np.argmax(q["bat"])); print("  %-10s au plus fort (image %d) : %5d bâtiments, %6d habitants · à la première image : %d · à la dernière : %d" % (q["id"], k, q["bat"][k], q["hab"][k], q["bat"][0], q["bat"][-1]), flush=True)
    ecrit("crues.json", c)


# ------------------------------------------------------------------ la Sèvre derrière son barrage
BARRAGE = [(355978, 6687187), (356028, 6687236)]                   # BD TOPO, construction linéaire « Barrage de Pont Rousseau »
RETENUE = 2.4                                                      # m NGF, ESTIMÉ : le barrage s'ouvre « environ 1 h avant et après la pleine mer » (EPTB Sèvre nantaise), soit 2,2 à 2,5 m à Nantes
                                                                   # par marée moyenne (57 pleines mers de fin 2026), et reste fermé aux petites marées (pleine mer à 2,3 m). La cote réelle n'est pas publiée.


def sevre():
    """sevre.json : les nappes de tuiles/ile/eau.json, la Loire d'un côté, la Sèvre en amont du barrage de l'autre (même repère : x vers l'est, y vers le nord).
    La page tient la Sèvre à max(Loire, retenue) : le barrage la retient à marée basse et s'efface quand la Loire monte plus haut."""
    from shapely.ops import split
    e = json.load(open("app/site/jumeau/tuiles/ile/eau.json")); G = [shapely.make_valid(shapely.Polygon(p[0], p[1:])) for p in e["polygones"]]; a, b = np.array(BARRAGE, float) - O; u = (b - a) / np.hypot(*(b - a)); coupe = shapely.LineString([a - 45 * u, b + 45 * u])
    i = int(np.argmax([g.area for g in G])); P = sorted(shapely.get_parts(split(G[i], coupe)), key=shapely.area); assert len(P) >= 2 and P[-1].area > .9 * G[i].area, [round(q.area) for q in P]
    S = [q for q in P[:-1] if q.area > 200]; am = shapely.Point(*(a + b) / 2 + 400 * np.array([u[1], -u[0]]) * np.sign(np.dot(S[0].centroid.coords[0] - (a + b) / 2, [u[1], -u[0]])))      # un point 400 m en amont du barrage
    S += [g for k, g in enumerate(G) if k != i and g.distance(shapely.MultiPolygon(S)) < 400 and g.centroid.y < S[0].centroid.y + 200]; L = [P[-1]] + [g for k, g in enumerate(G) if k != i and not any(g.equals(q) for q in S)]
    assert abs(sum(g.area for g in L + S) - sum(g.area for g in G)) < 50 and 5e4 < sum(g.area for g in S) < 4e5, (sum(g.area for g in S), sum(g.area for g in G))
    an = lambda g: [[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in [g.exterior, *g.interiors]]
    ecrit("sevre.json", {"retenue": RETENUE, "barrage": [[round(float(v), 1) for v in a], [round(float(v), 1) for v in b]], "loire": [an(q) for g in L for q in shapely.get_parts(g) if q.geom_type == "Polygon"], "sevre": [an(q) for g in S for q in shapely.get_parts(g) if q.geom_type == "Polygon"]})
    print("  Loire : %d nappes, %.1f ha · Sèvre en amont du barrage : %d nappes, %.1f ha, de y = %d à %d" % (len(L), sum(g.area for g in L) / 1e4, len(S), sum(g.area for g in S) / 1e4, min(g.bounds[1] for g in S), max(g.bounds[3] for g in S)))


VASE_L, VASE_HAUT, VASE_BAS = 20., 2.15, -2.6                      # largeur de la berge figurée (m) ; elle part du bord de l'eau le jour du vol LiDAR et descend sous la plus basse mer (-1,9 m)


def vase():
    """vase.bin : un ruban le long des rives de la Loire, du bord de l'eau du vol LiDAR (2,2 m) jusqu'à 20 m vers le large, où il passe sous la plus basse mer.
    FIGURÉ : aucun relevé ouvert ne donne le fond de la Loire dans Nantes. La place des rives est réelle, la pente est imaginée (1 pour 4), la même partout, quais compris.
    Fichier : « VAS1 », nombre de sommets, de triangles, altitude au bord puis au large (Float32) ; x, y en quarts de mètre (Int16, y vers le nord) ; la part de la descente (Uint8, 0 au bord, 255 au large) ; les triangles (Uint16)."""
    q = json.load(open(C + "sevre.json")); a, b = np.array(q["barrage"]); cadre = shapely.box(E[0] - O[0], E[1] - O[1], E[2] - O[0], E[3] - O[1]).boundary.buffer(3); V = []; F = []; n = 0
    for p in q["loire"]:
        g = shapely.make_valid(shapely.Polygon(p[0], [t for t in p[1:] if shapely.Polygon(t).area > 2000]))      # sans les piles de pont
        rive = shapely.boundary(g).difference(cadre).difference(shapely.LineString([a, b]).buffer(6)); r = shapely.segmentize(shapely.simplify(g.intersection(rive.buffer(VASE_L)), .7), 10.)
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(r)):
            c = shapely.get_coordinates(t)[:3]
            if (c[1, 0] - c[0, 0]) * (c[2, 1] - c[0, 1]) - (c[1, 1] - c[0, 1]) * (c[2, 0] - c[0, 0]) < 0: c = c[::-1]
            V.append(c); F.append([n, n + 1, n + 2]); n += 3
    V = np.concatenate(V); u, inv = np.unique(np.round(V * 4).astype(int), axis=0, return_inverse=True); F = inv.reshape(-1)[np.array(F)]; assert len(u) < 65536 and np.abs(u).max() < 32768, len(u)
    rives = shapely.union_all([shapely.boundary(shapely.Polygon(p[0], [t for t in p[1:] if shapely.Polygon(t).area > 2000])) for p in q["loire"]]).difference(cadre).difference(shapely.LineString([a, b]).buffer(6)); shapely.prepare(rives)
    d = np.clip(shapely.distance(shapely.points(u / 4), rives) / VASE_L, 0, 1); k = np.round(d * 255).astype("u1"); pad = b"\0" * (-len(u) & 1)
    ecrit_gz("vase.bin", struct.pack("<3I2f", 0x31534156, len(u), len(F), VASE_HAUT, VASE_BAS) + u.astype("<i2").tobytes() + k.tobytes() + pad + F.astype("<u2").tobytes()); print(" ", poids("vase.bin"), "·", len(u), "sommets,", len(F), "triangles, %.1f km de rives, %.1f ha" % (rives.length / 1000, sum(shapely.Polygon(u[f] / 4).area for f in F) / 1e4))


# ------------------------------------------------------------------ cartes officielles et repères de crue
INO = "data/jumeau/brut/inondation/"                               # telechargement/inondation.py
PPRI = [("Loire, zone naturelle : plus de 1 m d'eau", {"R", "RUI_R1"}), ("Loire, zone naturelle : moins de 1 m", {"r"}), ("Loire, zone bâtie : plus de 1 m d'eau", {"B", "RUI_B1", "RUBC_B2"}), ("Loire, zone bâtie : moins de 1 m", {"b", "be", "RUI_b1", "RUBC_b2"}),
        ("Sèvre : champ d'expansion des crues", "expansion"), ("Sèvre : zone bâtie inondable", "zone urban")]      # classes 1 à 6 de ppri.png ; « RUI » (un point) et « NiV » (non inondable) ne sont pas dessinés
MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
FACE = {"2026": "h18672", "1910": "1910"}                          # l'année d'un repère -> la simulation qui lui correspond (1910 : un scénario, pas une reconstitution)


def gml(nom):
    """Les objets d'un fichier GML de MapServer : (géométrie, attributs en minuscules). Les coordonnées sont en Lambert 93, x puis y."""
    for m in open(INO + nom, encoding="utf-8", errors="replace").read().split("<wfs:member>")[1:]:
        P = []
        for q in re.findall(r"<gml:Polygon.*?</gml:Polygon>", m, re.S):
            A = [np.array(a.split(), float).reshape(-1, 2) for a in re.findall(r"<gml:posList[^>]*>([^<]*)<", q)]; P.append(shapely.Polygon(A[0], A[1:]))
        yield shapely.make_valid(shapely.MultiPolygon(P)), {k.lower(): v for k, v in re.findall(r"<ms:(\w+)>([^<]*)</ms:\1>", m)}


def sol_en(x, y):
    """Le sol du LiDAR en des points : à 50 cm là où il est téléchargé, à 2 m ailleurs (comme pieds)."""
    import rasterio
    from scipy.ndimage import map_coordinates
    x, y = np.asarray(x, float), np.asarray(y, float); j0, i0 = int((6705000 - y.max()) // 2) - 3, int((x.min() - 328000) // 2) - 3; m2 = np.array(np.load("data/nm/mnt_2m.npy", mmap_mode="r")[j0:int((6705000 - y.min()) // 2) + 4, i0:int((x.max() - 328000) // 2) + 4], "f4"); m2[m2 < -100] = np.nan
    z = map_coordinates(m2, [(6705000 - y) / 2 - .5 - j0, (x - 328000) / 2 - .5 - i0], order=1, mode="nearest")
    with rasterio.open(ILE + "MNT_nantes.tif") as r:
        b = r.bounds; f = (x > b.left + 1) & (x < b.right - 1) & (y > b.bottom + 1) & (y < b.top - 1); v = np.array([q[0] for q in r.sample(list(zip(x[f], y[f])))], float) if f.any() else np.zeros(0)
    bon = np.isfinite(v) & (v > -100); z[np.flatnonzero(f)[bon]] = v[bon]; return z


def officiel():
    """ppri.png : les zones réglementaires des deux plans de prévention (Loire aval 2014, Sèvre nantaise 1998), au pas de 4 m.
    reperes.json : les repères de crue de la base nationale, un point par endroit, avec le niveau de nos simulations de 2026 et de 1910 au même endroit
    (la case de 30 m avec au moins 20 cm d'eau la plus proche, à 60 m au plus) ; et le nombre de bâtiments de la maquette dans chaque zone du plan."""
    from pyproj import Transformer
    tr = from_origin(E[0], E[3], R4, R4); a = np.zeros((H4, W4), "u1"); loire = list(gml("ppri_loire.gml")); sevre = list(gml("ppri_sevre.gml")); vus = collections.Counter()
    for k, (_, cle) in reversed(list(enumerate(PPRI, 1))):         # la Loire par-dessus la Sèvre, le plus d'eau par-dessus le moins
        G = [g for g, q in (sevre if isinstance(cle, str) else loire) if (q.get("carto", "").startswith(cle) if isinstance(cle, str) else q["codezone"] in cle)]; vus[k] = len(G); a[rf.rasterize([(g, 1) for g in G], out_shape=a.shape, transform=tr).astype(bool)] = k
    assert sum(vus.values()) >= len(loire) + len(sevre) - 2 and min(vus.values()) > 0, vus; Image.fromarray(a).save(C + "ppri.png", optimize=True); print(" ", poids("ppri.png"), "· hectares par classe :", {k: round((a == k).sum() * 16 / 1e4) for k in vus}, flush=True)
    b = gzip.open(C + "pieds.bin").read(); n = struct.unpack("<2I", b[:8])[1]; px, py = np.frombuffer(b, "<u2", 2 * n, 8).reshape(2, n) / 4; sp = np.frombuffer(b, "<i2", n, 8 + 4 * n).astype(int); hab = np.frombuffer(gzip.open(C + "batiments.bin").read(), "<u2", n, 16) / 10
    z = np.where(sp > -32768, a[np.clip((py // 4).astype(int), 0, H4 - 1), np.clip((px // 4).astype(int), 0, W4 - 1)], 0); bat = [int((z == k).sum()) for k in range(1, 7)]; hb = [int(round(hab[z == k].sum())) for k in range(1, 7)]; print("  bâtiments dont le bas du pied est dans une zone :", bat, sum(bat), "· habitants :", hb, sum(hb))
    c = json.load(open(C + "crues.json")); l, h = c["l"], c["h"]; sol30 = np.frombuffer(gzip.open(C + "crue_sol.bin").read(), "<i2").reshape(h, l).astype(int)
    def haut(id):                                                  # la surface la plus haute atteinte dans chaque case (cm), là où il y a eu au moins 20 cm d'eau
        f = gzip.open(C + f"crue_{id}.bin").read(); nk = struct.unpack("<4I", f[:16])[3]; o = np.frombuffer(f, "u1", offset=16).reshape(nk, 2, h * l); m = np.cumsum(o[:, 0].astype("u2") | o[:, 1].astype("u2") << 8, axis=0, dtype="u2").view("i2").max(0).reshape(h, l).astype(int); return np.where(m - sol30 >= 20, m, -32768)
    S = {an: haut(id) for an, id in FACE.items()}; i = np.clip(((E[0] - O[0] + px - c["x0"]) // 30).astype(int), 0, l - 1); j = np.clip(((O[1] - E[3] + py - c["z0"]) // 30).astype(int), 0, h - 1); t = (sp > -32768) & (S["1910"][j, i] - sp >= 20)
    print("  scénario 1910 face au plan de la Loire : %d bâtiments touchés dont %d dans une zone du plan ; %d bâtiments des zones du plan, dont %d touchés" % (t.sum(), (t & (z > 0)).sum(), ((z > 0) & (z < 5)).sum(), (t & (z > 0) & (z < 5)).sum()))
    T = Transformer.from_crs(4326, 2154, always_xy=True); R = []; ote = collections.Counter()
    for f in sorted(os.listdir(INO)):
        if not f.startswith("reperes_"): continue
        for F in json.load(open(INO + f))["features"]:
            q = F["properties"]; x, y = T.transform(*F["geometry"]["coordinates"])
            if not (E[0] <= x <= E[2] and E[1] <= y <= E[3]): ote["hors de l'emprise"] += 1; continue
            assert not J.nom_de_personne(q["Description"]), q["Description"]; alt = q["Altitude calculée de l'eau (nivellement le plus récent)"]; ngf = q["Système altimétrique (nivellement le plus récent)"].startswith("NGF IGN 1969")
            if isinstance(alt, (int, float)) and not ngf: ote["altitude sans système altimétrique"] += 1
            an = q["Année"] if q["Année"].isdigit() else None; quand = " ".join(v for v in (q["Jour"] and str(int(q["Jour"])).replace("1", "1er") if q["Jour"] == "1" else q["Jour"] and str(int(q["Jour"])), MOIS[int(q["Mois"])] if q["Mois"] else "", an) if v) if an else ""
            R.append({"x": x, "y": y, "nom": " ".join(q["Description"].split()), "eau": q["Hydrographies"].replace("La ", ""), "an": an, "quand": quand, "alt": round(float(alt), 2) if isinstance(alt, (int, float)) and ngf else None, "nature": q["Nature du repère"].split(" (")[0], "url": q["URL"]})
    zs = sol_en([r["x"] for r in R], [r["y"] for r in R]); lieux = collections.defaultdict(list)
    for r, s in zip(R, zs): r["sol"] = None if np.isnan(s) else round(float(s), 2); lieux[(round(r["x"]), round(r["y"]))].append(r)
    P = []; E_ = collections.defaultdict(list)
    for (x, y), L in sorted(lieux.items()):
        for r in list(L):                                          # deux lignes au même endroit pour la même crue : la plus basse, plus d'un mètre sous le sol, n'est pas le niveau de l'eau
            if r["alt"] is not None and r["sol"] is not None and r["alt"] < r["sol"] - 1 and any(o is not r and o["quand"] == r["quand"] and o["alt"] is not None and o["alt"] > r["alt"] + .5 for o in L): L.remove(r); ote["doublon sous le sol"] += 1
        vu = set(); M = []
        for r in sorted(L, key=lambda r: (-(r["alt"] or 0), r["an"] or "")):
            if (r["an"], r["alt"]) in vu: ote["même crue, même niveau"] += 1; continue
            vu.add((r["an"], r["alt"])); sim = None
            if r["an"] in S:                                       # notre simulation au même endroit
                ci, cj = int((x - O[0] - c["x0"]) // 30), int((O[1] - y - c["z0"]) // 30); v = [(abs(a_) + abs(b_), S[r["an"]][cj + b_, ci + a_]) for a_ in (-2, -1, 0, 1, 2) for b_ in (-2, -1, 0, 1, 2) if 0 <= cj + b_ < h and 0 <= ci + a_ < l and S[r["an"]][cj + b_, ci + a_] > -32768]
                if v: sim = round(min(v)[1] / 100, 2)
                if sim is not None and r["alt"] is not None: E_[r["an"]].append(sim - r["alt"])
            M.append([int(r["an"]) if r["an"] else None, r["quand"], r["alt"], r["nature"], sim])
        r = L[0]; P.append([round(x - O[0], 1), round(y - O[1], 1), r["nom"], r["eau"], r["sol"], M, r["url"]])
    for an, e in sorted(E_.items()): e = np.array(e); print("  repères de %s face à la simulation %s : %d repères, écart moyen %+.2f m, la moitié à moins de %.2f m, au pire %.2f m" % (an, FACE[an], len(e), e.mean(), np.median(abs(e)), abs(e).max()))
    acc = {an: {"n": len(e), "moyen": round(float(np.mean(e)), 2), "median": round(float(np.median(np.abs(e))), 2), "pire": round(float(np.max(np.abs(e))), 2)} for an, e in E_.items()}
    ecrit("reperes.json", {"p": P, "accord": acc, "ppri": {"noms": [q[0] for q in PPRI], "bat": bat, "hab": hb}}); print("  ", len(P), "endroits,", sum(len(q[5]) for q in P), "niveaux · ôtés :", dict(ote))


# ------------------------------------------------------------------ sources
def sources():
    LO = "Licence Ouverte Etalab 2.0"; OD = "Open Database License (ODbL)"      # lues le 23 décembre 2026 sur data.gouv.fr, insee.fr, georisques.gouv.fr et data.nantesmetropole.fr
    s = lambda a, b, c: {"source": a, "licence": b, "note": c}      # les dates des données n'y sont pas : elles viennent de jumeau_sources.json (voir jumeau_maj.py)
    bd = "CSTB, Base de données nationale des bâtiments (BDNB) ouverte, millésime 2026-02-b"; Q = json.load(open(C + "reperes.json")); zb, zh = sum(Q["ppri"]["bat"]), sum(Q["ppri"]["hab"]); fr = lambda v: f"{v:,}".replace(",", " ")
    SOL_NOTE = "Heures où le soleil est visible, par ciel clair, sans compter les nuages. Le LiDAR voit le dessus des arbres : leur ombre est comptée comme en feuilles, même en hiver, et le sol sous eux n'est pas calculé. Moyenne par case de 4 m : un trottoir étroit se mêle au toit voisin."
    ecrit("sources.json", {
        "usage": s(bd + " ; IGN, BD TOPO", LO, "Un seul usage par bâtiment, le principal : une boutique au pied d'un immeuble n'apparaît pas."),
        "epoque": s(bd + " (année de construction des fichiers fonciers)", LO, "L'année manque pour une partie des bâtiments ; celles d'avant 1771 sont ramenées à 1771."),
        "energie": s(bd + " (étiquette représentative des logements)", LO, "Seuls les logements diagnostiqués ont une étiquette ; elle est celle du groupe de bâtiments, pas de chaque logement."),
        "chauffage": s(bd + " (énergie de chauffage du diagnostic représentatif)", LO, "Connu seulement là où un diagnostic existe."),
        "chaleur": s("Nantes Métropole, annexes du PLUm, pour les conduites ; CSTB, BDNB ouverte, millésime 2026-02-b, pour les bâtiments ; Géorisques pour les chaufferies", LO, "Le tracé publié ne dit ni le nom du réseau, ni le diamètre, ni ce qui est en service."),
        "habitants": s("INSEE, recensement de la population 2023 par IRIS et carreaux de 200 m Filosofi 2021 ; répartition par bâtiment : calcul du projet", LO, "Estimation : les habitants d'un carreau sont partagés entre ses bâtiments selon leurs logements ; ce n'est pas un comptage."),
        "ventes": s("Demandes de valeurs foncières (DVF) géolocalisées, data.gouv.fr ; rattachement des parcelles aux bâtiments : " + bd, LO, "Ventes d'un seul logement, sans local d'activité, rattachées à la parcelle et non au bâtiment exact. Les logements neufs vendus sur plan n'ont pas de surface publiée : ils ne comptent pas dans le prix au m²."),
        "parc": s(bd + " (répertoire du parc locatif social et registre national des copropriétés)", LO, "Le rattachement se fait par l'adresse ou la parcelle : des copropriétés et des logements sociaux manquent."),
        "revenus": s("INSEE, carreaux de 200 m Filosofi 2021, regroupés par IRIS", LO, "Moyenne par quartier, recomposée à partir de carreaux de 200 m dont certains sont estimés par l'INSEE."),
        "prix": s("Demandes de valeurs foncières (DVF) géolocalisées, data.gouv.fr", LO, "Médiane par IRIS du prix au m² des ventes d'un seul logement, donnée à partir de 5 ventes."),
        "conso": s("Agence ORE, consommation annuelle d'électricité et de gaz par IRIS, %d" % json.load(open(J.D + "iris.json"))["annees"][-1], LO, "Consommation résidentielle livrée, rapportée aux habitants du recensement 2023 ; bois, fioul et réseau de chaleur n'y sont pas."),
        "icu": s("CSTB, cartographie nationale des indicateurs liés à l'îlot de chaleur urbain", LO, "Une seule valeur par grand quartier (les 7 premiers chiffres du code IRIS), calculée par un modèle pour une année type 2010-2020 : ce n'est pas la chaleur d'aujourd'hui."),
        "zones_humides": s("SYLOA, zones humides du SAGE Estuaire de la Loire, portail data.paysdelaloire.fr", OD, "Inventaire d'étude : il ne remplace pas une délimitation réglementaire sur le terrain."),
        "plu": s("Nantes Métropole, plan local d'urbanisme métropolitain (PLUm), Géoportail de l'urbanisme", LO, "Zones regroupées en grandes familles ; le centre historique n'a pas de zone dans ce fichier, et seul le règlement du PLUm fait foi."),
        "boisements": s("IGN, BD Forêt version 2 et haies (service de la Géoplateforme)", LO, "Les bois sont dessinés d'après des photos aériennes de 2009 : certains ont changé depuis. Les haies sont élargies à 8 m pour rester visibles."),
        "proteges": s("PatriNat, ZNIEFF de type 1 et sites Natura 2000, via la Géoplateforme", LO, "Contours établis à petite échelle (1:100 000 pour certains) : la limite n'est pas exacte à la parcelle."),
        "lcz": s("Cerema, zones climatiques locales de Nantes d'après une image SPOT de 2022, data.gouv.fr", LO, "Type de quartier déduit d'une image satellite, pas une température mesurée."),
        "bruit_route": s("Cerema, avec l'Université Gustave Eiffel, pour l'État, cartes de bruit stratégiques 2022 de la Loire-Atlantique, réseau routier non concédé (indicateur Lden)", LO, "Bruit modélisé, seulement autour des grands axes et au-dessus de 55 dB ; les rues ordinaires n'y sont pas."),
        "bruit_fer": s("Cerema, avec l'Université Gustave Eiffel, pour l'État, cartes de bruit stratégiques 2022 de la Loire-Atlantique, réseau ferroviaire non concédé (indicateur Lden)", LO, "Bruit modélisé, seulement autour des grandes voies ferrées et au-dessus de 55 dB ; le tramway n'y est pas."),
        "argiles": s("BRGM, exposition au retrait-gonflement des argiles, carte Géorisques de 2026", LO, "Carte régionale agrandie (pas de 24 m) : elle ne dit rien d'une parcelle précise."),
        "nappes": s("BRGM, remontées de nappe, carte nationale de 2018, Géorisques", LO, "Carte à maille large, agrandie : elle indique une possibilité, pas une inondation constatée."),
        "transport": s("Naolib, horaires GTFS du réseau, portail Nantes Métropole ; tracés des trams : © les contributeurs d'OpenStreetMap, et IGN, BD TOPO (Licence Ouverte) là où ce relevé s'arrête ; tracés des bus : IGN, BD TOPO", OD, "Le trait d'une ligne de tram passe entre ses deux voies. Entre deux arrêts, le tracé est le plus court chemin par les rues ou les rails : il peut différer du trajet réel."),
        "points": s("INSEE, base permanente des équipements 2025 ; Géorisques, installations classées ; Nantes Métropole, îlots de fraîcheur", LO, "Certains équipements sont placés à l'adresse ou à la rue près ; les noms de personnes sont ôtés."),
        "arbres": s("Nantes Métropole, inventaire du patrimoine arboré", LO, "Seuls les arbres gérés par les collectivités y sont. Leur hauteur est donnée par classe."),
        "ppri": s("DDTM de la Loire-Atlantique, plans de prévention des risques d'inondation : Loire aval dans l'agglomération nantaise (approuvé le 31 mars 2014) et Sèvre nantaise (approuvé le 3 décembre 1998)", LO, f"Dans ces zones, la maquette compte {fr(zb)} bâtiments, soit environ {fr(round(zh, -2))} habitants. Zones regroupées par hauteur d'eau ; le plan de la Sèvre est tracé au 1:25 000. Seuls les règlements des plans font foi."),
        "reperes": s("Base nationale des repères de crue (reperesdecrues.developpement-durable.gouv.fr), © Vigicrues, lue le 23 décembre 2026", "réutilisation libre en citant la source", "Marques, plaques et laisses relevées par l'État, des collectivités et des habitants ; certaines sont placées à quelques mètres près. Les niveaux sans altitude NGF ne sont pas tracés."),
        "soleil_hiver": s("Calcul du projet (jumeau_couches.py soleil) sur le relief de surface du LiDAR HD de l'IGN, au pas de 1 m", LO + " (données d'entrée)", SOL_NOTE),
        "soleil_ete": s("Calcul du projet (jumeau_couches.py soleil) sur le relief de surface du LiDAR HD de l'IGN, au pas de 1 m", LO + " (données d'entrée)", SOL_NOTE),
        "sols": s("IGN, CoSIA, occupation du sol lue sur les photos aériennes, au pas de 4 m", LO, "Lecture automatique des photos : une cour gravillonnée ou un toit végétalisé peuvent être mal classés. Sous les arbres, on ne sait pas ce qu'il y a au sol."),
        "pluie": s("Calcul du projet (simulation/nantes/nm_talwegs.py) sur le relief IGN LiDAR HD moyenné à 4 m, bâtiments de la BD TOPO en obstacles, occupation du sol CoSIA", LO + " (données d'entrée)", "Chemins déduits du relief seul, tracés à partir d'un hectare drainé : les égouts, les bordures de trottoir et les murets n'y sont pas."),
        "crue": s("Simulation du projet (page /nantes, grille de 30 m) ; relief IGN LiDAR HD, débits et hauteurs Hub'Eau, pluie Météo-France", LO + " (données d'entrée)", "Modèle simplifié à but pédagogique. Les niveaux de la Loire et de la mer viennent de mesures, mais l'étendue de l'eau n'a pas été calée sur une crue observée : ce n'est ni une prévision ni une carte réglementaire."),
        "delinquance": s("Ministère de l'Intérieur, service statistique ministériel de la sécurité intérieure (SSMSI), base communale de la délinquance enregistrée par la police et la gendarmerie nationales, data.gouv.fr", LO, "Ce sont les faits enregistrés par la police et la gendarmerie, pas tous les faits commis, ni l'insécurité ressentie. Les petits nombres ne sont pas publiés : plus d'un chiffre sur quatre manque. Rien n'est publié par quartier, par rue ou par adresse."),
        "air": s("Air Pays de la Loire, data.airpl.org : mesures des stations de 2000 à 2025, cartes calculées de 2025", "ODbL 1.0 pour les mesures ; CC BY-SA d'après leur fiche pour les cartes", "Les courbes sont des mesures, station par station. Les cartes sont un calcul pour 2025, arrondi au microgramme, par case de 10 m : ce n'est pas l'air d'une rue précise, et une carte ne se compare pas à celle d'une autre année. Pour le NO₂, une grande tache entoure la station du boulevard des Frères-Goncourt : le calcul s'appuie peut-être sur cette station, ce n'est pas vérifié."),
        "ilots": s("Calcul du projet (chaleur_ville.py, chaleur_nuit.py) sur le relief, les bâtiments et les arbres de l'IGN (LiDAR HD, BD TOPO), les sols CoSIA, la météo mesurée par Météo-France et les couleurs vues par Landsat ; mesures : Landsat 8 et 9 (USGS et NASA), MODIS sur Aqua (NASA)", LO + " pour l'IGN et Météo-France ; images Landsat : domaine public (USGS) ; températures de nuit MODIS (NASA) : licence à confirmer", "Température des surfaces vues du ciel, pas de l'air. Carreaux de 100 m l'après-midi, d'environ 1 km en fin de nuit : rien à l'adresse. Vérifié par satellite vers 13 h et en fin de nuit. Le soir et l'air dans les quartiers ont raté leurs contrôles. Les ombres sont calculées, pas vérifiées."),
        "moustiques": s("ARS Pays de la Loire, communes classées au 19 novembre 2026 et bons gestes ; Nantes Métropole, gestes ; Santé publique France (Odissé), déclarations obligatoires de 2012 à 2025", "aucune licence affichée pour l'ARS, à confirmer ; Licence Ouverte 2.0 pour Santé publique France", "L'année est celle du classement par l'ARS, pas celle du premier moustique. « Pas encore classée » ne veut pas dire « sans moustique ». Le jardin est imaginaire."),
        "bouchon": s("Hub'Eau : analyses de l'eau brute (Naïades), débit de la Loire à Montjean (Hydroportail, DREAL Pays de la Loire), prélèvements (agence de l'eau Loire-Bretagne) ; ce qu'est le bouchon vaseux : GIP Loire Estuaire ; probabilité à la Roche et force de la marée : calcul du projet (jumeau_bouchon.py)", LO + " (données d'entrée)", "L'eau de la rivière n'est pas l'eau du robinet : elle est traitée avant. Les analyses sont des mesures, la probabilité est un calcul. L'année 2026 n'est pas encore vérifiée. Les trois repères sont des lieux approchés.")})


# ------------------------------------------------------------------ sols et soleil
def sols():
    """sols.png : l'occupation du sol CoSIA de l'IGN au pas de 4 m (data/nm/cosia_4m.npy, la grille de /nantes). 1 sol nu, 2 revêtu (routes, parkings, cours), 3 bâti, 4 eau, 5 arbres, 6 herbe, 7 cultures."""
    a = np.load("data/nm/cosia_4m.npy", mmap_mode="r"); b = json.load(open("data/nm/meta.json"))["bbox_l93"]; assert a.shape == (round((b[3] - b[1]) / 4), round((b[2] - b[0]) / 4)); i, j = round((b[3] - E[3]) / 4), round((E[0] - b[0]) / 4); c = np.asarray(a[i:i + H4, j:j + W4]) + 1
    Image.fromarray(c.astype("u1")).save(C + "sols.png", optimize=True); n = np.bincount(c.ravel(), minlength=8); terre = n.sum() - n[4]; print("  %s · hors eau : bâti %.0f %%, revêtu %.0f %%, sol nu %.0f %%, arbres %.0f %%, herbe %.0f %%, cultures %.0f %% · imperméable (bâti et revêtu) : %.0f %%" % (poids("sols.png"), *(100 * n[k] / terre for k in (3, 2, 1, 5, 6, 7)), 100 * (n[2] + n[3]) / terre))


def astre(jour, minute):
    """Hauteur et azimut du soleil à Nantes (radians, azimut depuis le nord vers l'est), le jour de l'année `jour`, à `minute` minutes UTC. Formules courantes de la NOAA."""
    lat, lon = math.radians(47.2125), -1.5536; g = 2 * math.pi / 365 * (jour - 1 + (minute / 60 - 12) / 24)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g)); d = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g) - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g)
    h = math.radians((minute + eq + 4 * lon) / 4 - 180); el = math.asin(math.sin(lat) * math.sin(d) + math.cos(lat) * math.cos(d) * math.cos(h)); az = math.atan2(-math.sin(h), math.tan(d) * math.cos(lat) - math.sin(lat) * math.cos(h)) % (2 * math.pi); return el, az


def soleil():
    """soleil_hiver.png et soleil_ete.png : heures de soleil direct par ciel clair, le 21 décembre et le 21 juin, sur le relief de surface du LiDAR (toits et dessus des arbres compris), au pas de 1 m puis moyennées à 4 m.
    Un point est à l'ombre quand un obstacle, à moins de 1 024 m dans la direction du soleil, dépasse la ligne qui va vers lui. Classes : 1 moins d'1 h, 2 de 1 à 3, 3 de 3 à 5, 4 de 5 à 8, 5 de 8 à 11, 6 plus de 11 ; 0 hors du relevé."""
    import time, rasterio
    t0 = time.time(); d = rasterio.open("data/jumeau/ile/MNS_nantes.tif"); b = d.bounds; h, l = round((b.top - b.bottom)), round((b.right - b.left)); H = np.empty((h, l), "f4"); f = d.height // h
    for r in range(0, h, 1000): v = d.read(1, window=((r * f, (r + 1000) * f), (0, d.width))).astype("f4"); v[~np.isfinite(v) | (v < -50) | (v > 500)] = -50; H[r:r + 1000] = v.reshape(v.shape[0] // f, f, l, f).max((1, 3))      # au pas de 1 m, le plus haut des quatre points de 50 cm
    G = np.empty_like(H); PAS, EPS = 15, .6
    for nom, jour in (("hiver", 355), ("ete", 172)):
        S = np.zeros(H.shape, "f4"); n = 0
        for minute in range(0, 1440, PAS):
            el, az = astre(jour, minute + PAS / 2)
            if el < math.radians(1.5): continue
            t = math.tan(el); u = (-math.cos(az), math.sin(az)); F = H.copy(); k = 1      # u : un pas vers le soleil, en (ligne, colonne)
            while k < 1024 and k * t < 160:                                              # F : le plus haut de ce qui se dresse vers le soleil, rabaissé de la pente du rayon ; la portée double à chaque tour
                dr, dc = round(k * u[0]), round(k * u[1]); G[:] = F; a = (slice(max(0, -dr), h - max(0, dr)), slice(max(0, -dc), l - max(0, dc))); c = (slice(max(0, dr), h - max(0, -dr)), slice(max(0, dc), l - max(0, -dc))); np.maximum(F[a], F[c] - k * t, out=G[a]); F, G = G, F; k *= 2
            S += (F <= H + EPS) * (PAS / 60); n += 1
        print("  %s : %d positions du soleil, jour de %.1f h · %.0f s" % (nom, n, n * PAS / 60, time.time() - t0), flush=True)
        m = S.reshape(h // 4, 4, l // 4, 4).mean((1, 3)); c = 1 + np.digitize(m, [1, 3, 5, 8, 11]); out = np.zeros((H4, W4), "u1"); i, j = round((E[3] - b.top) / 4), round((b.left - E[0]) / 4); out[i:i + h // 4, j:j + l // 4] = c; Image.fromarray(out).save(C + f"soleil_{nom}.png", optimize=True)
        np.save(f"data/jumeau/soleil_{nom}_1m.npy", (S * 4).round().astype("u1")); print("  %s · part de la surface par classe (1 à 6) : %s · moyenne %.1f h" % (poids(f"soleil_{nom}.png"), (np.bincount(c.ravel(), minlength=7)[1:] / c.size * 100).round(1).tolist(), S.mean()), flush=True)


# ------------------------------------------------------------------ vérifications
def verifier():
    ok = True
    def dit(nom, v, cond):
        nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    lit = lambda n: json.load(open(C + n)); un = lambda n: gzip.open(C + n).read(); mx = {"zones_humides": 8, "plu": 14, "boisements": 7, "proteges": 3, "lcz": 17, "bruit_route": 5, "bruit_fer": 5, "argiles": 3, "nappes": 2}
    for n in SURF + BRGM:                                          # chaque image de classes face à celle de jumeau.py au pas de 12 m
        im = Image.open(C + n + ".png"); a = np.asarray(im); g = np.asarray(Image.open(J.D + n + ".png")); i = ((6705000 - (E[3] - 4 * (np.arange(H4) + .5))) // 12).astype(int); j = ((E[0] + 4 * (np.arange(W4) + .5) - 328000) // 12).astype(int); e = (a == g[np.ix_(i, j)]).mean(); dit(n + ".png", (im.size, im.mode, "classes", np.unique(a).tolist(), "accord avec 12 m : %.1f %%" % (100 * e)), im.size == (W4, H4) and im.mode == "L" and a.max() <= mx[n] and e > .85)
    noms = json.load(open(J.D + "iris_noms.json")); a = numeros("iris.png"); I = lit("iris.json"); dit("iris.png", (a.shape, len(np.unique(a)) - (a == 0).any()), a.shape == (H4, W4) and a.max() <= len(noms)); dit("iris.json", len(I) - 1, {int(k) for k in I if k.isdigit()} == set(np.unique(a)) - {0} and all(I[k]["n"] == noms[int(k) - 1]["n"] for k in I if k.isdigit()))
    dit("kWh par habitant", {k: (min(v), int(np.median(v)), max(v)) for k in ("eh", "gh") for v in [[q[k] for q in I.values() if isinstance(q, dict) and k in q]]}, True); dit("prix à partir de 5 ventes", "", all((q.get("na", 5) >= 5 and q.get("nm", 5) >= 5) for q in I.values() if isinstance(q, dict)))
    b = un("batiments.bin"); m, n, M, z = struct.unpack("<4I", b[:16]); t = 12 * n + (-12 * n % 4); dit("batiments.bin", (n, M, len(b)), m == 0x3143414A and z == 0 and len(b) == 16 + t + 4 * M); o = 16; V = {}
    for k, ty in (("hab", "<u2"), ("log", "<u2"), ("iris", "<u2"), ("haut", "<u2"), ("usage", "u1"), ("an", "u1"), ("dpe", "u1"), ("ch", "u1")): V[k] = np.frombuffer(b, ty, n, o); o += n * np.dtype(ty).itemsize
    lien = np.frombuffer(b, "<u4", M, 16 + t); B = lit("batiments.json"); cad = list(cadres()); dit("bornes des attributs", {k: int(v.max()) for k, v in V.items()}, V["usage"].max() < len(B["usages"]) and V["ch"].max() < len(B["chauffages"]) and V["dpe"].max() <= 7 and V["iris"].max() <= len(noms)); dit("habitants dans l'emprise", (int(V["hab"].sum() / 10), "recensement des IRIS touchés", sum(q.get("pop", 0) for q in I.values() if isinstance(q, dict))), True)
    dit("carrés", len(B["carres"]), list(B["carres"]) == cad and B["n"] == n and sum(v[1] for v in B["carres"].values()) == M and lien.max() <= n); autre = [c for c in cad if os.path.exists(f"app/site/jumeau/tuiles/{c}/info.json") and [q["id"] for q in json.load(open(f"app/site/jumeau/tuiles/{c}/info.json"))["batiments"]] != [q["id"] for q in json.load(open(f"{ILE}{c}/batiments.json"))]]
    long_ = [c for c in cad if len(json.load(open(f"{ILE}{c}/batiments.json"))) != B["carres"][c][1]]; dit("ordre des bâtiments dans tuiles/*/info.json, carrés différents", (autre, long_), not autre and not long_); a = numeros("batiments_id.png"); dit("batiments_id.png", (a.shape, int(a.max()), "bâtiments visibles : %.2f %%" % (100 * (len(np.unique(a)) - 1) / n)), a.shape == (H3, W3) and a.max() <= n and (len(np.unique(a)) - 1) / n > .98)
    H = {q["cleabs"]: (q["hauteur"], g) for q, g in json.load(open(ILE + "batiments_nantes.json"))}; ids = [q["id"] for c in cad for q in json.load(open(f"{ILE}{c}/batiments.json"))]; k = [i for i in range(M) if lien[i] and H[ids[i]][0]]; e = np.array([abs(V["haut"][lien[i] - 1] / 10 - H[ids[i]][0]) for i in k]); dit("hauteur du bâtiment relié : même valeur à 1 m près", "%.1f %%" % (100 * (e < 1).mean()), (e < 1).mean() > .95)
    p = shapely.get_coordinates(shapely.point_on_surface(np.array([shapely.Polygon(H[ids[i]][1][0], H[ids[i]][1][1:]) for i in k]))); d = (p[:, 0] > E[0]) & (p[:, 0] < E[2]) & (p[:, 1] > E[1]) & (p[:, 1] < E[3]); p, k = p[d], np.array(k)[d]; v = a[((E[3] - p[:, 1]) // 3).astype(int), ((p[:, 0] - E[0]) // 3).astype(int)]; e = (v == lien[k]).mean(); dit("l'image donne le même numéro au milieu du bâtiment", "%.1f %%" % (100 * e), e > .95)
    T = lit("transport.json"); xy = np.array([c for l in T["lignes"] for q in l[5] for c in zip(q[::2], q[1::2])]); dit("transport.json", (len(T["lignes"]), "lignes", len(T["arrets"]), "arrêts", xy.min(0).tolist(), xy.max(0).tolist()), xy[:, 0].min() >= -3300.1 and xy[:, 0].max() <= 5700.1 and xy[:, 1].min() >= -3350.1 and xy[:, 1].max() <= 5650.1 and all(0 <= i < len(T["lignes"]) for q in T["arrets"] for i in q[3]))
    rails = shapely.MultiLineString([shapely.get_coordinates(J.shape(f["geometry"])) for f in J.feats("voie_ferree.geojson") if f["properties"]["nature"] == "Tramway" and f["properties"]["etat_de_l_objet"] == "En service"]); trou = shapely.LineString(TROU).buffer(150)
    for l in T["lignes"]:
        if l[3] == 0: g = [shapely.LineString(np.reshape(q, (-1, 2)) + O) for q in l[5]]; v = shapely.points(np.concatenate([shapely.get_coordinates(shapely.segmentize(q, 5)) for q in g])); d = shapely.distance(v[~shapely.contains(trou, v)], rails); dit("tram " + l[0], ("km %.1f" % (sum(q.length for q in g) / 1000), len(g), "polylignes, voyages", l[4], "écart aux rails au plus %.2f m (hors du tronçon absent de la BD TOPO : %d %% des points)" % (d.max(), 100 - 100 * len(d) / len(v))), d.max() < 7)
    p = lit("points.json"); dit("points.json", (len(p["p"]), "points", len(p["sites"]), "sites"), all(-3300 <= q[1] <= 5700 and -3350 <= q[2] <= 5650 and 0 <= q[0] < len(p["cat"]) for q in p["p"]))
    b = un("arbres.bin"); m, n = struct.unpack("<2I", b[:8]); x, y = np.frombuffer(b, "<i2", 2 * n, 8).reshape(2, n) / 4; esp = np.frombuffer(b, "<u2", n, 8 + 4 * n); S = lit("especes.json"); dit("arbres.bin", (n, "arbres", len(S), "espèces", x.min(), x.max(), y.min(), y.max()), m == 0x3141414A and len(b) == 8 + 10 * n and esp.max() == len(S) - 1 and x.min() >= -3300 and x.max() <= 5700)
    q = lit("points.json"); mal = [p[3] for p in q["p"] if q["cat"][p[0]] in ("icpe", "seveso") and J.nom_de_personne(p[3]) or q["cat"][p[0]] == "pharmacie" and p[3] != "Pharmacie" and not LIEU.search(p[3])]; dit("aucun nom de personne dans les points", mal, not mal)
    c = lit("crues.json"); l, h = c["l"], c["h"]; sol = np.frombuffer(un("crue_sol.bin"), "<i2").reshape(h, l); dit("fenêtre des crues", (c["x0"], c["z0"], l, h), c["x0"] <= -3300 and c["z0"] <= -3650 and c["x0"] + 30 * l >= 5700 and c["z0"] + 30 * h >= 3350)
    b = un("pieds.bin"); m, n = struct.unpack("<2I", b[:8]); sp = np.frombuffer(b, "<i2", n, 8 + 4 * n); nb = B["n"]; dit("pieds.bin", (n, "bâtiments, sans valeur", int((sp == -32768).sum()), "sol de", sp[sp > -32768].min() / 100, "à", sp.max() / 100, "m"), m == 0x3144504A and n == nb and len(b) == 8 + 6 * n and (sp == -32768).mean() < .005 and sp[sp > -32768].min() > -500 and sp.max() < 12000)
    b = un("pluie.bin"); m, nl, np_ = struct.unpack("<3I", b[:12]); o = 12 + 2 * nl + (2 * nl & 2); nn = np.frombuffer(b, "<u2", nl, 12); ef = np.frombuffer(b, "<f4", nl, o); xy = np.frombuffer(b, "<i2", 2 * np_, o + 4 * nl).reshape(-1, 2) / 2; dit("pluie.bin", (nl, "lignes", np_, "points, x", xy[:, 0].min(), xy[:, 0].max(), "y", xy[:, 1].min(), xy[:, 1].max()), m == 0x31554C50 and nn.sum() == np_ and nn.min() >= 2 and len(b) == o + 4 * nl + 4 * np_ and ef.min() > 0 and xy[:, 0].min() >= -3300.5 and xy[:, 0].max() <= 5700.5 and xy[:, 1].min() >= -3350.5 and xy[:, 1].max() <= 5650.5)
    a = np.asarray(Image.open(C + "ppri.png")); Q = lit("reperes.json"); dit("ppri.png", (a.shape, "classes", np.unique(a).tolist(), "bâtiments dans les zones", sum(Q["ppri"]["bat"])), a.shape == (H4, W4) and a.max() == len(PPRI) == len(Q["ppri"]["bat"]) and .05 < (a > 0).mean() < .25 and 1000 < sum(Q["ppri"]["bat"]) < nb / 10)
    alt = [m[2] for q in Q["p"] for m in q[5] if m[2] is not None]; sim = [abs(m[4] - m[2]) for q in Q["p"] for m in q[5] if m[2] is not None and m[4] is not None]; dit("reperes.json", (len(Q["p"]), "endroits,", len(alt), "niveaux de", min(alt), "à", max(alt), "m ; écart à nos simulations au pire", max(sim), "m", Q["accord"]), len(Q["p"]) >= 40 and all(-3300 <= q[0] <= 5700 and -3350 <= q[1] <= 5650 and q[6].startswith("https://www.reperesdecrues.developpement-durable.gouv.fr/") for q in Q["p"]) and 2 < min(alt) and max(alt) < 9 and max(sim) < 1 and Q["accord"]["2026"]["n"] >= 15)
    Q = lit("sevre.json"); ha = lambda L: sum(shapely.Polygon(p[0], p[1:]).area for p in L) / 1e4; tu = json.load(open("app/site/jumeau/tuiles/ile/eau.json")); dit("sevre.json", ("Loire %.1f ha, Sèvre %.1f ha, retenue" % (ha(Q["loire"]), ha(Q["sevre"])), Q["retenue"], "m"), abs(ha(Q["loire"]) + ha(Q["sevre"]) - ha(tu["polygones"])) < .01 and 10 < ha(Q["sevre"]) < 40 and tu["niveau"] < Q["retenue"] < 3)
    b = un("vase.bin"); m, ns, nf, haut, bas = struct.unpack("<3I2f", b[:20]); xy = np.frombuffer(b, "<i2", 2 * ns, 20).reshape(-1, 2) / 4; k = np.frombuffer(b, "u1", ns, 20 + 4 * ns); ix = np.frombuffer(b, "<u2", 3 * nf, 20 + 5 * ns + (ns & 1)); eau_ = shapely.union_all([shapely.Polygon(p[0], p[1:]) for p in Q["loire"]]).buffer(.6)
    dit("vase.bin", (ns, "sommets,", nf, "triangles, de", round(haut, 2), "à", round(bas, 2), "m"), m == 0x31534156 and len(b) == 20 + 5 * ns + (ns & 1) + 6 * nf and ix.max() == ns - 1 and bas < -1.95 < tu["niveau"] - .2 < haut < tu["niveau"] and k.min() == 0 and k.max() == 255 and shapely.contains(eau_, shapely.points(xy)).mean() > .995)
    Q = lit("objets.json"); nfl = sum(1 for b_ in Q["bateaux"] if not b_[0]); dit("objets.json", (nfl, "bateaux,", len(Q["bateaux"]) - nfl, "pontons,", len(Q["trains"]), "trains,", len(Q["poteaux"]), "poteaux,", len(Q["portiques"]), "portiques,", len(Q["oeuvres"]), "œuvres,", len(Q["abris"]), "constructions absentes de la carte"), len(Q["abris"]) > 2000 and all(len(a_[5]) >= 6 and 1.5 < a_[1] < 45 for a_ in Q["abris"]) and nfl > 200 and len(Q["trains"]) >= 5 and len(Q["oeuvres"]) > 100 and all(-3300 <= b_[1] <= 5700 and -3350 <= b_[2] <= 5650 and 3 < b_[4] < 50 and len(b_[9]) % 6 == 0 for b_ in Q["bateaux"]) and all(-3300 <= q["x"] <= 5700 and q["n"] for q in Q["oeuvres"]))
    bt = un("tombes.bin"); mt, nt = struct.unpack("<2I", bt[:8]); dit("tombes.bin", (nt, "volumes"), mt == 0x314D4F54 and len(bt) == 8 + 13 * nt and nt > 3000)
    for q in c["liste"]:
        dit(f"bilan de {q['id']}", ("au plus fort", max(q.get("bat", [0])), "bâtiments,", max(q.get("hab", [0])), "habitants ; au début", q.get("bat", [None])[0]), len(q.get("bat", [])) == q["n"] == len(q.get("hab", [])) and q["bat"][0] <= 5 and max(q["bat"]) <= nb)
        b = un(f"crue_{q['id']}.bin"); m, l_, h_, n = struct.unpack("<4I", b[:16]); a = np.frombuffer(b, "u1", offset=16).reshape(n, 2, h * l); s = np.cumsum(a[:, 0].astype("u2") | a[:, 1].astype("u2") << 8, axis=0, dtype="u2").view("i2").reshape(n, h, l); e = np.where(s > -32768, s.astype(int) - sol, 0); k = [len(q[v]) for v in ("km2", "ha", "loire")]
        dit(f"crue_{q['id']}.bin", (n, "images, pas", q["pas_h"], "h, eau de", int(e[s > -32768].min()), "à", int(e.max()), "cm,", q["ko"], "Ko"), (m, l_, h_, n) == (0x3155434A, l, h, q["n"]) and set(k) == {n} and e[s > -32768].min() >= 2 and q["ko"] < 977)
    for n, m_ in (("sols", 7), ("soleil_hiver", 6), ("soleil_ete", 6)): im = Image.open(C + n + ".png"); a = np.asarray(im); dit(n + ".png", (im.size, im.mode, "part par classe, en % :", (np.bincount(a.ravel(), minlength=m_ + 1) / a.size * 100).round(1).tolist()), im.size == (W4, H4) and im.mode == "L" and a.max() <= m_ and (a > 0).mean() > .5)
    s = lit("sources.json"); cles = "usage epoque energie chauffage chaleur habitants ventes parc revenus prix conso icu zones_humides plu boisements proteges lcz bruit_route bruit_fer argiles nappes transport points arbres ppri reperes soleil_hiver soleil_ete sols pluie crue delinquance air ilots moustiques bouchon".split(); dit("sources.json", len(s), list(s) == cles)
    print("  total : %.1f Mo" % (sum(os.path.getsize(C + f) for f in os.listdir(C)) / 1e6)); print("tout est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


ETAPES = [("surfaces", surfaces), ("batiments", batiments), ("pieds", pieds), ("pluie", pluie), ("iris", iris), ("transport", transport), ("points", points), ("arbres", arbres), ("crues", crues), ("bilan", bilan), ("sevre", sevre), ("vase", vase), ("officiel", officiel), ("sols", sols), ("soleil", soleil), ("sources", sources)]
if __name__ == "__main__":
    if set(sys.argv[1:]) - {*dict(ETAPES), "verifier"}: sys.exit(f"étape inconnue ; au choix : {', '.join(dict(ETAPES))}, verifier")
    os.makedirs(C, exist_ok=True); choix = [a for a in sys.argv[1:] if a in dict(ETAPES)]
    for nom, f in ETAPES:
        if nom in choix or len(sys.argv) < 2: print(nom, flush=True); f()
    if "verifier" in sys.argv or len(sys.argv) < 2: sys.exit(verifier())
