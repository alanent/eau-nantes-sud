"""Prépare les simulations « Et si… ? » de la maquette (app/site/jumeau/simulation/).

    .venv/bin/python -I app/scripts/jumeau_simulation.py reseau      le réseau de calcul → rues.bin
    .venv/bin/python -I app/scripts/jumeau_simulation.py fond        l'eau et les communes de la carte légère → fond.json
    .venv/bin/python -I app/scripts/jumeau_simulation.py verifier    relit le fichier et contrôle les ponts

Réseau de calcul, à part de celui de l'affichage (circulation/reseau.bin) : toutes les rues ouvertes aux voitures de la BD TOPO dans l'emprise des 24 communes, souterrains compris,
et les deux bacs de Loire. Une rue qui passe sous un bâtiment reste ouverte ici. Une rue de vitesse nulle dans la BD TOPO (réservée, privée, piétonne) reste fermée.
Vitesses : la vitesse moyenne théorique de la BD TOPO, sans bouchon, ramenée à la limite sur la rocade (90 km/h) et sur le pont de Cheviré (70 km/h). Le retard aux carrefours est ajouté par calcul.js.
Clé stable d'un tronçon : l'empreinte de ses deux bouts et de son milieu au mètre ; les numéros, eux, changent à chaque refonte.
Un fichier = du gzip : longueur de l'en-tête, en-tête JSON, colonnes alignées sur 4 octets (le format de jumeau_circulation.py). Origine Lambert 93 (354500, 6688350), x vers l'est, y vers le nord, en mètres.
"""
import collections, gzip, importlib.util, json, os, sys

import numpy as np, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

_s = importlib.util.spec_from_file_location("circ", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_circulation.py")); M = importlib.util.module_from_spec(_s); _s.loader.exec_module(M)
O, S = M.O, "app/site/jumeau/simulation/"
# Les passages de la Loire et de ses bras, d'ouest en est : nom, puis un segment qui les coupe (mètres, repère de la maquette). Posés à la main, contrôlés par « verifier ».
PONTS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "simulation_ponts.json")))
BACS = [("Bac Couëron – Le Pellerin", (-14246, 579), (-13994, 855), 20, 3), ("Bac Basse-Indre – Indret", (-8298, -597), (-8185, -412), 15, 3)]      # bouts (BD TOPO) ; un départ toutes les n minutes (fiches La Loire à Vélo, à vérifier) ; traversée supposée


def coupe(p, ligne): return shapely.intersects(shapely.LineString(np.asarray(p)[:, :2] - O), shapely.LineString(ligne))


def reseau():
    R = [r for r in M.rues(boite=M.METRO) if r["cl"] < 4 and r["v"] > 0]; print("rues ouvertes :", len(R), "· souterraines :", sum(r["pos"] < 0 for r in R))
    # le numéro de route, par le tronçon qui a la même géométrie
    cle = lambda c: tuple(np.round(np.asarray(c)[:, :2].mean(0), 0)); NUM = {cle(f["geometry"]["coordinates"]): f["properties"].get("cpx_numero") or "" for f in json.load(open(M.TRAFIC + "numeros.json"))}
    for r in R: r["num"] = NUM.get(cle(r["p"]), "")
    chev = [p for p in PONTS if p["nom"] == "Cheviré"][0]["ligne"]
    for r in R:
        if r["num"].startswith("N844") or r["num"] == "N844": r["v"] = min(r["v"], 90)
        if coupe(r["p"], chev): r["v"] = min(r["v"], 70)
        for p in PONTS:                                            # état du pont au jour du réseau, quand la BD TOPO ne le donne pas
            if p.get("sens") and coupe(r["p"], p["ligne"]):
                u = np.array(r["p"][-1][:2]) - r["p"][0][:2]; r["sens"] = True
                if u @ np.array(p["sens"]) < 0: r["p"] = r["p"][::-1]
    # un bout de rue = un nœud, au décimètre
    k = lambda q: (round(q[0], 1), round(q[1], 1)); E = []
    for r in R: r["a"], r["b"] = k(r["p"][0]), k(r["p"][-1])
    tmj, _, _, _ = M.comptes(R)                                       # trafics moyens publiés : pour caler et contrôler les reports, jamais affichés d'ici
    for r, tj in zip(R, tmj):
        p = np.asarray(r["p"], float); L = float(np.hypot(*np.diff(p[:, :2], axis=0).T).sum())
        if L < .05: continue
        E.append({"a": k(p[0]), "b": k(p[-1]), "p": p[:, :2], "t": L / (r["v"] / 3.6), "L": L, "imp": r["imp"], "sens": r["sens"], "cl": r["cl"], "br": r["br"], "nom": r["nom"] or r["num"], "pos": r["pos"], "bac": 0, "w": r["w"] * L, "tmj": tj, "num": r["num"], "sous": r["pos"] < 0})
    B = np.array([e[c] for e in E for c in "ab"]); K = cKDTree(B); cles = [e[c] for e in E for c in "ab"]
    for n, a, b, freq, duree in BACS:
        q = [cles[K.query(np.array(c) + O)[1]] for c in (a, b)]; d = [round(float(K.query(np.array(c) + O)[0])) for c in (a, b)]; print(" ", n, ": quais à", d, "m d'une rue"); E.append({"a": q[0], "b": q[1], "p": np.array(q), "t": 60 * (freq / 2 + duree), "L": float(np.hypot(*(np.array(q[1]) - q[0]))), "imp": 5, "sens": False, "cl": 0, "br": False, "nom": n, "pos": 0, "bac": 1, "w": 0, "tmj": 0, "num": "", "sous": False})
    # on ne garde que les rues d'où l'on peut aller partout et revenir ; au-delà du cadre, on suppose qu'on peut faire demi-tour, sinon les autoroutes seraient coupées à leur dernier échangeur
    x0, y0, x1, y1 = M.METRO; dehors = lambda q: not (x0 < q[0] < x1 and y0 < q[1] < y1)
    def graphe():
        ids = {}; I = lambda q: ids.setdefault("dehors" if dehors(q) else q, len(ids)); a = np.array([I(e["a"]) for e in E]); b = np.array([I(e["b"]) for e in E]); s = np.array([e["sens"] for e in E]); i, j = np.concatenate([a, b[~s]]), np.concatenate([b, a[~s]]); _, c = connected_components(coo_matrix((np.ones(len(i)), (i, j)), (len(ids),) * 2), connection="strong"); g = np.bincount(c).argmax(); return a, b, c == g
    a, b, ok = graphe(); perdu = [e for e, x, y in zip(E, a, b) if not (ok[x] and ok[y])]; E = [e for e, x, y in zip(E, a, b) if ok[x] and ok[y]]; print("  rues sans aller et retour possible, retirées : %d, %.0f km" % (len(perdu), sum(e["L"] for e in perdu) / 1000), collections.Counter(e["imp"] for e in perdu))
    # deux rues qui se suivent sans carrefour n'en font qu'une : même sens, même importance, même nom
    deg = collections.defaultdict(list)
    for i, e in enumerate(E): deg[e["a"]].append(i); deg[e["b"]].append(i)
    mort = set(); meme = lambda r, s: all(r[c] == s[c] for c in ("sens", "imp", "nom", "cl", "br", "bac")) and (r["pos"] > 0) == (s["pos"] > 0) and not r["bac"]
    for n, l in list(deg.items()):
        if len(l) != 2 or l[0] == l[1]: continue
        r, s = E[l[0]], E[l[1]]
        if not meme(r, s): continue
        ir, js = l
        if r["sens"] and r["b"] != n: r, s, ir, js = s, r, js, ir
        for x, bon in ((r, "b"), (s, "a")):
            if x[bon] != n:
                if x["sens"]: break
                x["p"] = x["p"][::-1]; x["a"], x["b"] = x["b"], x["a"]
        if r["b"] != n or s["a"] != n or r["a"] == s["b"]: continue
        r["p"] = np.concatenate([r["p"], s["p"][1:]]); r["b"] = s["b"]; r["t"] += s["t"]; r["L"] += s["L"]; r["w"] += s["w"]; r["sous"] |= s["sous"]; r["tmj"] = r["tmj"] or s["tmj"]; mort.add(js); m = deg[s["b"]]; m[m.index(js)] = ir
    E = [e for i, e in enumerate(E) if i not in mort]
    TB = M.Tabliers(); o = M.ordre([e["p"] for e in E]); E = [E[i] for i in o]; P, Z = [], []
    for e in E:
        p = shapely.get_coordinates(shapely.simplify(shapely.LineString(e["p"]), 1.5)); z = np.zeros(len(p))
        if e["pos"] > 0: h, d = TB.z(p); z = np.where(np.isfinite(h) & (d < 8), np.maximum(np.round(h), 1), 0)
        P.append(p); Z.append(z)
    q = np.round(np.concatenate(P) - O).astype(int); n = np.array([len(p) for p in P]); k0 = np.cumsum(n) - n; d = np.diff(q, axis=0, prepend=[[0, 0]]); d[k0] = 0; o0 = np.diff(q[k0], axis=0, prepend=[[0, 0]])
    ids = {}; I = lambda c: ids.setdefault(c, len(ids)); a = [I(e["a"]) for e in E]; b = [I(e["b"]) for e in E]; noms = sorted({e["nom"] for e in E}); rang = {s: i for i, s in enumerate(noms)}; pont = []
    for e in E: pont.append(next((i + 1 for i, p in enumerate(PONTS) if e["bac"] == 0 and coupe(e["p"], p["ligne"])), 0) or (len(PONTS) + 1 + [x[0] for x in BACS].index(e["nom"]) if e["bac"] else 0))
    os.makedirs("data/jumeau/simulation", exist_ok=True); XY = np.array(list(ids)); np.savez_compressed("data/jumeau/simulation/trafic.npz", w=[e["w"] / e["L"] for e in E], tmj=[e["tmj"] for e in E], num=[e["num"] for e in E], sous=[e["sous"] for e in E], noeuds=XY - O, bord=[dehors(q) for q in ids])      # hors du dépôt : largeurs, trafics moyens, bouts de rue au bord du cadre
    os.makedirs(S, exist_ok=True); av = M.T; M.T = S
    M.ecrit("rues.bin", {"version": 1, "date": "2026-12-28", "licence": "Rues : BD TOPO (IGN), Licence Ouverte 2.0", "n": len(E), "noeuds": len(ids), "noms": noms, "ponts": PONTS + [{"nom": x[0], "bac": True} for x in BACS]}, [
        ("x0", o0[:, 0], "<i4"), ("y0", o0[:, 1], "<i4"), ("x", d[:, 0], "<i2"), ("y", d[:, 1], "<i2"), ("n", n, "<u2"), ("z", np.concatenate(Z).astype(int), "u1"), ("a", a, "<i4"), ("b", b, "<i4"), ("t", [max(1, round(e["t"] * 10)) for e in E], "<u2"), ("l", [min(65535, round(e["L"])) for e in E], "<u2"),
        ("nom", [rang[e["nom"]] for e in E], "<u2"), ("imp", [e["imp"] for e in E], "u1"), ("genre", [e["cl"] | (8 if e["sens"] else 0) | (16 if e["br"] else 0) | (32 if e["bac"] else 0) for e in E], "u1"), ("pont", pont, "u1")]); M.T = av
    print("tronçons :", len(E), "· carrefours :", len(ids), "· %.0f km" % (sum(e["L"] for e in E) / 1000)); verifier()


def fond():
    """Le fond de la carte légère : l'eau de plus de 2 ha, simplifiée à 8 m, et le nom des communes."""
    x0, y0, x1, y1 = M.METRO; Z = shapely.box(x0, y0, x1, y1); P = []
    for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
        g = shapely.make_valid(shapely.force_2d(M.J.shape(f["geometry"])))
        if g.area > 20000: P.append(g)
    U = shapely.simplify(shapely.intersection(shapely.buffer(shapely.union_all(P), 1), Z), 8); L = []
    for g in shapely.get_parts(U):
        if g.geom_type != "Polygon" or g.area < 20000: continue
        L.append([np.round((shapely.get_coordinates(r) - O)).astype(int).ravel().tolist() for r in [g.exterior, *[h for h in g.interiors if shapely.Polygon(h).area > 5000]]])
    C = [[c["nom"], c["x"], c["y"]] for c in json.load(open("app/site/jumeau/couches/communes.json"))["communes"]]
    json.dump({"source": "BD TOPO (IGN), Licence Ouverte 2.0", "cadre": [int(v) for v in (x0 - O[0], y0 - O[1], x1 - O[0], y1 - O[1])], "eau": L, "communes": C}, open(S + "fond.json", "w"), ensure_ascii=False, separators=(",", ":")); print("fond.json : %d plans d'eau, %d communes, %d Ko" % (len(L), len(C), os.path.getsize(S + "fond.json") // 1024))


def verifier():
    av = M.T; M.T = S; h, C = M.relit("rues.bin"); M.T = av; ok = True
    for i, p in enumerate(h["ponts"]):
        e = np.flatnonzero(C["pont"] == i + 1); s = C["genre"][e] & 8; print("  %-28s %d tronçons, %d à sens unique, vitesses %s" % (p["nom"], len(e), (s > 0).sum(), np.round(C["l"][e] / (C["t"][e] / 10) * 3.6).astype(int))); ok &= len(e) > 0
    print("✓" if ok else "✗ un pont sans rue"); return ok


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["reseau"]: reseau()
    elif a == ["fond"]: fond()
    elif a == ["verifier"]: sys.exit(0 if verifier() else 1)
    else: sys.exit(__doc__)
