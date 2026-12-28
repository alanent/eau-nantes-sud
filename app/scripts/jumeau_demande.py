"""La demande de déplacements du jumeau (phase B, lot 2) : qui va d'où à où.

  .venv/bin/python -I app/scripts/jumeau_demande.py insee      flux domicile-travail 2022 qui touchent la métropole
  .venv/bin/python -I app/scripts/jumeau_demande.py matrice    les trajets en voiture de l'enquête 2015, posés sur le réseau → data/jumeau/simulation/demande.json

Source : INSEE, recensement 2022, base des flux de mobilité (géographie 2025), https://www.insee.fr/fr/statistiques/8582949
Ce sont des actifs de 15 ans ou plus, tous modes confondus : ni des voitures, ni des trajets d'un jour donné.
Sous 200 personnes, l'INSEE demande de lire un flux comme un ordre de grandeur.

Enquête : EDGT Loire-Atlantique 2015, Cerema, Nantes Métropole, Département de Loire-Atlantique, Carene, Syndicat mixte des transports de la Presqu'île de Guérande (producteurs), Licence Ouverte 2.0.
Elle ne compte que les habitants de la zone d'enquête, un jour ouvré d'octobre à mars : ni les visiteurs, ni le transit, ni les camions de passage. trafic.mjs les ajoute aux portes du cadre.
Rien d'individuel ne sort de data/ : la page ne reçoit que des débits par rue.
"""
import collections, csv, hashlib, io, json, sys, zipfile
from pathlib import Path

R = Path(__file__).resolve().parents[2]
D = R / "data/jumeau/simulation"
SUD = {"44009": "Basse-Goulaine", "44018": "Bouaye", "44020": "Bouguenais", "44024": "Brains", "44101": "La Montagne", "44120": "Le Pellerin", "44143": "Rezé",
       "44150": "Saint-Aignan-Grandlieu", "44166": "Saint-Jean-de-Boiseau", "44171": "Saint-Léger-les-Vignes", "44190": "Saint-Sébastien-sur-Loire", "44198": "Les Sorinières", "44215": "Vertou"}
NORD = {"44026": "Carquefou", "44035": "La Chapelle-sur-Erdre", "44047": "Couëron", "44074": "Indre", "44094": "Mauves-sur-Loire", "44109": "Nantes", "44114": "Orvault",
        "44162": "Saint-Herblain", "44172": "Sainte-Luce-sur-Loire", "44194": "Sautron", "44204": "Thouaré-sur-Loire"}
METRO = SUD | NORD


def insee():
    F, noms, total = [], {}, 0
    with zipfile.ZipFile(D / "insee_flux_2022/base-flux-2022_csv.zip") as z, z.open(z.namelist()[0]) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, "utf-8"), delimiter=";"):
            n = float(r["NBFLUX_C22_ACTOCC15P"]); total += n
            if r["CODGEO"] in METRO or r["DCLT"] in METRO:
                F.append((r["CODGEO"], r["DCLT"], n)); noms[r["CODGEO"]] = r["LIBGEO"]; noms[r["DCLT"]] = r["L_DCLT"]
    for c, n in METRO.items(): assert noms.get(c) == n, (c, n, noms.get(c))
    (D / "flux_insee_metropole.json").write_text(json.dumps({"source": "INSEE, RP 2022, flux domicile-travail, géographie 2025", "noms": noms, "flux": [[a, b, round(n, 1)] for a, b, n in F]}, ensure_ascii=False))
    s = lambda A, B: sum(n for a, b, n in F if a in A and b in B)
    dehors = set(noms) - set(METRO)
    print(f"France : {total:,.0f} actifs ; touchant la métropole : {len(F)} flux, {sum(n for *_, n in F):,.0f} actifs")
    print(f"dedans {s(METRO, METRO):,.0f} ; entrants {s(dehors, METRO):,.0f} ; sortants {s(METRO, dehors):,.0f}")
    print(f"sud vers nord {s(SUD, NORD):,.0f} (dont Nantes {s(SUD, {'44109'}):,.0f}) ; nord vers sud {s(NORD, SUD):,.0f} (dont de Nantes {s({'44109'}, SUD):,.0f}) ; Nantes dans Nantes {s({'44109'}, {'44109'}):,.0f}")
    O = {"44047", "44074", "44114", "44162", "44194"}
    print(f"sud vers l'ouest de la rive nord, sans Nantes {s(SUD, O):,.0f} ; retour croisé {s(O, SUD):,.0f}")
    for t, X in (("sud vers nord", [(n, a, b) for a, b, n in F if a in SUD and b in NORD]), ("nord vers sud", [(n, a, b) for a, b, n in F if a in NORD and b in SUD])):
        print(t, "; ".join(f"{noms[a]} → {noms[b]} {n:,.0f}" for n, a, b in sorted(X, reverse=True)[:7]))
    print("entrants, premières communes :", "; ".join(f"{noms[a]} {n:,.0f}" for n, a in sorted(((sum(n for a, b, n in F if a == c and b in METRO), c) for c in dehors), reverse=True)[:10]))


# Ce qui est hors du cadre. Codes de l'enquête : 9 + numéro INSEE. Positions à la main (latitude, longitude) pour les plus cités, sinon un point par département.
LOIN = {"35238": (48.11, -1.68), "85047": (46.84, -1.88), "49099": (47.06, -.88), "49007": (47.47, -.55), "85191": (46.67, -1.43), "85146": (46.97, -1.31), "85076": (47.06, -1.25), "56260": (47.66, -2.76), "79191": (46.32, -.46),
        "56121": (47.75, -3.37), "29019": (48.39, -4.49), "37261": (47.39, .69), "49023": (47.20, -.99), "72181": (48., .2), "75056": (48.86, 2.35), "49331": (47.69, -.87), "49054": (47.56, -1.04)}
DEPT = {"85": (46.85, -1.4), "49": (47.2, -.9), "35": (47.85, -1.7), "56": (47.6, -2.5), "22": (48.5, -2.8), "29": (48.2, -4.1), "53": (48.07, -.77), "72": (48., .2), "79": (46.4, -.5), "17": (46.1, -1.), "33": (44.84, -.58), "86": (46.6, .3)}
LOIRE = [(47.285, -2.17), (47.295, -2.03), (47.28, -1.90), (47.235, -1.80), (47.21, -1.74), (47.195, -1.62), (47.205, -1.55), (47.24, -1.48), (47.28, -1.40), (47.30, -1.39), (47.345, -1.28), (47.363, -1.17), (47.385, -1.)]      # l'axe du fleuve, grossier : dit la rive d'un lieu hors du cadre
TRAVERSEES = {"Saint-Nazaire": (47.285, -2.17), "Oudon": (47.343, -1.283), "Ancenis": (47.362, -1.178)}      # ponts hors du cadre
TRANCHES = {"soir": (16, 19), "matin": (7, 9), "jour": (9, 16), "nuit": None}      # heures de départ ; nuit = le reste. La tranche « pointe » (17 h à 18 h) s'y ajoute pour le scénario, hors du total du jour


def voies_osm(N, C, h, J, np):
    """Les voies ouvertes aux voitures, par sens de chaque rue, là où OpenStreetMap les donne (ODbL) : 0 ailleurs. La largeur de la BD TOPO compte la bande d'arrêt : elle ne suffit pas sur les voies rapides."""
    import shapely
    from pyproj import Transformer
    T = Transformer.from_crs(4326, 2154, always_xy=True); L = []; V = []
    ent = lambda t, k: int(t[k]) if str(t.get(k, "")).isdigit() else None
    def bus(t, s): x = t.get("bus:lanes" + s) or t.get("psv:lanes" + s); n = sum(v == "designated" for v in x.split("|")) if x else 0; return n or ent(t, "lanes:bus" + s) or ent(t, "lanes:psv" + s) or 0
    for w in json.load(open(R / "data/osm/rues.json"))["elements"]:
        t = w.get("tags", {}); n = ent(t, "lanes")
        if n is None or "geometry" not in w or t.get("highway") in ("service", "pedestrian", "track", "footway", "cycleway"): continue
        g = np.array(T.transform([q["lon"] for q in w["geometry"]], [q["lat"] for q in w["geometry"]])).T - J.O
        if t.get("oneway") in ("yes", "-1") or t.get("junction") == "roundabout": f, b = max(1, n - bus(t, "")), 0
        else: f = ent(t, "lanes:forward") or (n - (ent(t, "lanes:backward") or n // 2)); b = ent(t, "lanes:backward") or (n - f); f, b = max(1, f - bus(t, ":forward")), max(1, b - bus(t, ":backward"))
        if t.get("oneway") == "-1": g = g[::-1]
        L.append(shapely.LineString(g)); V.append((f, b))
    A = shapely.STRtree(L); fin = np.cumsum(C["n"]); out = np.zeros((h["n"], 2), int); x0, y0 = np.cumsum(C["x0"]), np.cumsum(C["y0"])
    for e in range(h["n"]):
        if C["imp"][e] > 4 and (C["genre"][e] & 7) != 3: continue
        i, j = fin[e] - C["n"][e], fin[e]; p = np.c_[x0[e] + np.cumsum(C["x"][i:j]), y0[e] + np.cumsum(C["y"][i:j])]; l = shapely.LineString(p); lg = l.length
        if lg < 5: continue
        vu = []
        for f in np.arange(.5, max(1, min(12, lg // 60))) / max(1, min(12, lg // 60)):
            q = l.interpolate(f, True); u = np.subtract(*[np.array(l.interpolate(min(max(f * lg + d, 0), lg)).coords[0]) for d in (4, -4)]); m = None
            for k in A.query(q.buffer(9)):
                w = L[k]; d = w.distance(q)
                if d > 9: continue
                a = w.project(q); v = np.subtract(*[np.array(w.interpolate(min(max(a + z, 0), w.length)).coords[0]) for z in (4, -4)]); c = u @ v / max(np.hypot(*u) * np.hypot(*v), 1e-9); un = V[k][1] == 0; uni = bool(C["genre"][e] & 8)
                if abs(c) < .94 or un != uni or (un and c < 0): continue
                if m is None or d < m[0]: m = (d, V[k] if c > 0 else V[k][::-1])
            if m: vu.append(m[1])
        if vu: out[e] = np.median(np.array(vu), 0).round()
    return out


def matrice():
    import numpy as np, shapely
    from pyproj import Transformer
    from scipy.spatial import cKDTree
    sys.path.insert(0, str(R / "app/scripts")); import jumeau_simulation as J
    M = J.M; M.T = str(R / "app/site/jumeau/simulation") + "/"; h, C = M.relit("rues.bin"); T = np.load(D / "trafic.npz"); N, bord = T["noeuds"], T["bord"]; G = np.random.default_rng(2015); L93 = Transformer.from_crs(4326, 2154, always_xy=True)
    pos = lambda ll: np.array(L93.transform(ll[1], ll[0])) - J.O; e = D / "edgt_2015"; lit = lambda n: list(csv.DictReader(open(e / "zones" / n, encoding="utf-8"), delimiter=";"))
    fl = np.array([pos(q) for q in LOIRE]); sud = lambda p: bool(p[1] < np.interp(p[0], fl[:, 0], fl[:, 1]))
    cadre = np.array(M.METRO, float).reshape(2, 2) - J.O; dedans = lambda p: bool((p > cadre[0]).all() and (p < cadre[1]).all())
    # les carrefours où un trajet peut commencer : pas une voie rapide, pas une rue de passage seulement
    deg = np.bincount(np.concatenate([C["a"], C["b"]]), minlength=h["noeuds"]); bon = np.zeros(h["noeuds"], bool); ok = ((C["genre"] & 7) != 3) & ((C["genre"] & 48) == 0) & (C["imp"] >= 3) & (C["imp"] <= 5); bon[C["a"][ok]] = bon[C["b"][ok]] = True; K = np.flatnonzero(bon & (deg >= 3) & ~bord); A = cKDTree(N[K])
    F = json.load(open(R / "data/jumeau/brut/iris.geojson"))["features"]; cl = next(k for k in F[0]["properties"] if k.lower() == "code_iris"); P = [shapely.from_geojson(json.dumps(f["geometry"])) for f in F]; t = shapely.STRtree(P); iris = np.full(len(K), "", object); i, j = t.query(shapely.points(N[K] + J.O), predicate="within"); iris[i] = [str(F[x]["properties"][cl]) for x in j]
    Z = {}; vide = 0; secteurs = collections.defaultdict(list); mailles = collections.defaultdict(list)
    for z in lit("EDGT44_2015_ZF.csv"):
        p = np.array([float(z["XL93"]), float(z["YL93"])]) - J.O; secteurs[f"{int(z['Id_st']):03d}"].append(p); c = f"{int(z['Id_zf_cerema']):06d}"
        if not dedans(p):                                          # hors du cadre : un lieu par maille, fine près du bord
            d = float(np.maximum(np.maximum(cadre[0] - p, p - cadre[1]), 0).max()); m = 2500 if d < 12000 else 8000; k = tuple((np.floor(p / m) * m + m / 2).astype(int)); Z[c] = ("M%d_%d_%d" % (m, *k), None); mailles[Z[c][0]].append(p); continue
        k = np.array(A.query_ball_point(p, 1.5 * (float(z["Sm"]) / np.pi) ** .5 + 100), int); m = k[iris[k] == z["Id_iris"]] if z["Id_iris"] and len(k) else np.array([], int)
        if not len(m) and len(k): m = k[[s[:5] == z["Id_commune"] for s in iris[k]]]
        if not len(m): m = np.array([A.query(p)[1]]); vide += 1
        Z[c] = (c, [int(q) for q in K[G.choice(m, min(3, len(m)), replace=False)]])
    for g in lit("EDGT44_2015_GT.csv"):
        if g["Z_fine"] and f"{int(g['Z_fine']):06d}" in Z: Z.setdefault(f"{int(g['S_tirage']):03d}{int(g['cod_PGT_2']) % 1000:03d}", Z[f"{int(g['Z_fine']):06d}"])
    ext, XE = {}, []
    def dehors(nom, p):
        if nom not in ext: ext[nom] = len(XE); XE.append(p)
        return -1 - ext[nom]
    def bout(c):
        if c in Z: q, l = Z[c]; return l if l else [dehors(q, np.mean(mailles[q], 0))]
        if c[0] == "9" and c[:3] != "999": q = c[1:]; return [dehors(q if q in LOIN else "D" + q[:2], pos(LOIN.get(q) or DEPT.get(q[:2]) or ((46.4, -.5) if q[:2] in ("16", "24", "31", "40", "64", "65", "87", "19", "47", "81", "82", "11", "66", "09") else (47.5, 0.))))]
        if c[:4] == "3523": return [dehors("Redon", pos((47.65, -2.08)))]
        if c[:3] in secteurs: v = [q for k, q in Z.items() if k[:3] == c[:3]]; w = [n for q in v if q[1] for n in q[1]]; return [int(G.choice(w))] if w else [dehors("S" + c[:3], np.mean(secteurs[c[:3]], 0))]
        return None
    Pz = {}; f = e / "donnees/txt"
    for l in open(f / "02b_EDGT_44_PERSO_FAF_TEL_ModifPCS_2016-04-14.txt", encoding="latin1"): Pz[l[1:13]] = l[59:67]
    # un trajet = un parcours au volant, même s'il finit en tram ou en train (parcs-relais) ; l'heure est celle du départ du déplacement
    H = {l[1:15]: int(l[25:27]) % 24 for l in open(f / "02c_EDGT_44_DEPLA_FAF_TEL_DIST_2015-11-10.txt", encoding="latin1")}
    X = collections.Counter(); brut = collections.Counter(); perdu = tot = loins = 0; centre = shapely.Point(1000, 1000).buffer(9000)
    for l in open(f / "02d_EDGT_44_TRAJET_FAF_TEL_DIST_2015-11-10.txt", encoding="latin1"):
        if l[18:20] not in ("21", "81"): continue
        w = float(Pz[l[1:13]]); tot += w; a, b = bout(l[20:26]), bout(l[26:32])
        if a is None or b is None: perdu += w; continue
        if a[0] < 0 and b[0] < 0 and not centre.intersects(shapely.LineString([XE[-1 - a[0]], XE[-1 - b[0]]])): loins += w; continue      # de dehors à dehors sans passer par l'agglomération
        hd = H[l[1:15]]; tr = [next((k for k, v in TRANCHES.items() if v and v[0] <= hd < v[1]), "nuit")] + (["pointe"] if hd == 17 else []); n = max(len(a), len(b)); a, b = G.permutation(a), G.permutation(b)
        for t in tr:
            brut[t] += 1
            for i in range(n): X[t, int(a[i % len(a)]), int(b[i % len(b)])] += w / n
    heures = {k: (v[1] - v[0]) if v else 24 - sum(q[1] - q[0] for q in TRANCHES.values() if q) for k, v in TRANCHES.items()}; heures["pointe"] = 1
    # les portes : les bouts de rue hors du cadre, sur les routes d'importance 1 à 4
    pt = sorted({int(q) for x in np.flatnonzero(C["imp"] <= 4) for q in (C["a"][x], C["b"][x]) if bord[q]}); vite = {q for x in np.flatnonzero((C["genre"] & 7) == 3) for q in (int(C["a"][x]), int(C["b"][x]))}
    TV = [pos(q) for q in TRAVERSEES.values()]; VITE, LENT, ACCES = 25., 17., 240      # m/s à vol d'oiseau, détour compris, et secondes pour rejoindre une voie rapide : supposés ; une voie rapide ne vaut donc le détour qu'au-delà d'une douzaine de kilomètres
    def loin(p, q, v): d = lambda a, b: float(np.hypot(*(np.asarray(a) - b))); return (d(p, q) if sud(p) == sud(q) else min(d(p, t) + d(t, q) for t in TV)) / v
    arcs = [[i, q, round(loin(p, N[q], VITE) + ACCES if q in vite else loin(p, N[q], LENT))] for i, p in enumerate(XE) for q in pt]
    # la rive de chaque lieu : 0 nord, 1 île ou autre morceau, 2 sud ; dans le cadre, d'après le réseau privé de ses ponts et de ses bacs
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    o = C["pont"] == 0; _, k = connected_components(coo_matrix((np.ones(o.sum()), (C["a"][o], C["b"][o])), (h["noeuds"],) * 2), directed=False); de = lambda x, y: k[np.hypot(*(N - (x, y)).T).argmin()]; nord, su = de(1000, 1300), de(1000, -2500); assert nord != su; rive = [0 if q == nord else 2 if q == su else 1 for q in k]; print("rives, carrefours :", collections.Counter(rive))
    vo = voies_osm(N, C, h, J, np); print("voies connues d'OpenStreetMap :", int((vo[:, 0] > 0).sum()), "rues")
    # les comptages : une section = une valeur publiée ; un cinquième est mis de côté (règle écrite dans tests/simulation/juillet2025.json)
    S = collections.defaultdict(list); nom = {}
    for x in np.flatnonzero(T["tmj"] > 0):
        v = float(T["tmj"][x]); S[v].append(int(x))
        if T["num"][x]: nom.setdefault(v, str(T["num"][x]))
    n0 = lambda v: f"{nom.get(v, '')}|{v:.0f}"; ECARTEES = {"D178|3830"}      # 3 830 entre 24 445 et 28 648 sur la même route continue : comptage mal placé
    sec = [{"nom": (n := f"{nom.get(v, '')}|{v:.0f}"), "tmj": v, "rues": l, "cote": int(hashlib.sha256(n.encode()).hexdigest(), 16) % 5 == 1} for v, l in S.items() if n0(v) not in ECARTEES]
    out = {"tranches": {k: {"heures": heures[k], "od": [[a, b, round(w / heures[k], 3)] for (t, a, b), w in X.items() if t == k]} for k in heures}, "rive": rive, "rivex": [2 if sud(p) else 0 for p in XE], "voies": vo.ravel().tolist(), "dehors": list(ext), "xe": [[round(float(c)) for c in p] for p in XE], "portes": pt, "arcs": arcs, "sections": sec,
           "larg": [round(float(v), 1) for v in T["w"]], "num": [str(v) for v in T["num"]], "points": sorted({q for z in Z.values() if z[1] for q in z[1]})}
    json.dump(out, open(D / "demande.json", "w"), separators=(",", ":"))
    print(f"trajets de conducteurs : {tot:,.0f} par jour ouvré ; {perdu / tot:.1%} sans lieu connu ; zones sans carrefour trouvé : {vide} ; lieux hors cadre : {len(XE)} ; portes : {len(pt)} ; points : {len(out['points'])}")
    print(f"  hors du cadre de bout en bout, laissés de côté : {loins:,.0f} par jour")
    for k in heures: od = out["tranches"][k]["od"]; print(f"  {k:6} {heures[k]:2} h  {sum(o[2] for o in od):9,.0f} véhicules par heure, {brut[k]} trajets enquêtés, {len({o[0] for o in od})} départs ; touchant le cadre {sum(o[2] for o in od if o[0] >= 0 or o[1] >= 0):,.0f}")
    print("sections comptées :", len(sec), "dont mises de côté", sum(s["cote"] for s in sec), [s["nom"] for s in sec if s["cote"]])


if __name__ == "__main__":
    {"insee": insee, "matrice": matrice}[sys.argv[1]]()
