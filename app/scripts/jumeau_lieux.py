"""Les noms pour la fiche au clic de la maquette : lieux, rues, eaux, ponts, monuments historiques et adresse de chaque bâtiment.

    .venv/bin/python -I app/scripts/jumeau_lieux.py      → app/site/jumeau/couches/lieux.json et adresses.bin
    .venv/bin/python -I app/scripts/jumeau_lieux.py loin → app/site/jumeau/couches/noms/ : rues, lieux et adresses des 24 communes, hors des 9 km du centre

Lu : data/jumeau/lieux/ (BD TOPO par le WFS de l'IGN ; merimee.json, lignes de Nantes de la base Mérimée), data/zoom/ban44.csv.gz (Base Adresse Nationale), data/jumeau/brut/routes.geojson.
noms/<colonne>_<rang>.bin (JSON en gzip) : une case de 3 km, chargée au premier clic dedans ; mètres depuis O, y vers le nord. {rues, voies, lieux} comme dans lieux.json ; adr : [x, y, rue (à partir de 1), numéro, indice de répétition] à la suite.
adresses.bin (gzip) : u4 nombre de bâtiments, puis par bâtiment, dans l'ordre de batiments.bin : u2 rue (à partir de 1), u2 numéro, u1 indice de répétition, u1 monument historique (à partir de 1)."""
import collections, gzip, importlib.util, json, os, re, struct, sys, unicodedata
import numpy as np, pandas as pd, shapely
from shapely.strtree import STRtree
sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_couches.py")); JC = importlib.util.module_from_spec(_s); _s.loader.exec_module(JC)
J, C, E, O, BOITE = JC.J, JC.C, JC.E, JC.O, JC.BOITE; L = "data/jumeau/lieux/"; lit = lambda n: json.load(open(L + n + ".json"))["features"]
plat = lambda c: [int(round(v)) for p in np.asarray(c)[:, :2] for v in (p[0] - O[0], p[1] - O[1])]
REP = ["", "bis", "ter", "quater", "A", "B", "C", "D", "E", "F", "G", "H"]


def anneaux(g, tol):
    g = shapely.simplify(shapely.force_2d(shapely.make_valid(g)), tol); return [plat(p.exterior.coords) for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 5]


def lieux(prefixe=""):
    out = []
    for n in ("zone_d_activite_ou_d_interet", "cimetiere", "terrain_de_sport", "equipement_de_transport", "construction_surfacique"):
        for f in lit(prefixe + n):
            p = f["properties"]; g = shapely.from_geojson(json.dumps(f["geometry"])) if f["geometry"] else None; nom = (p.get("toponyme") or "").strip(); nat = p["nature_detaillee"] or p["nature"]
            if g is None or g.area < 5 or p["etat_de_l_objet"] not in ("En service", None) or (not nom and n in ("zone_d_activite_ou_d_interet", "construction_surfacique")) or p["nature"] in ("Carrefour", "Pont"): continue
            a = anneaux(g, 1.5)
            if a: out.append((g.area, [nom[:1].upper() + nom[1:], nat, a]))
    return [q for _, q in sorted(out, key=lambda t: t[0])]                 # du plus petit au plus grand : le premier qui contient le clic est le plus précis


def rues():
    R = collections.defaultdict(list); W = {}
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        p = f["properties"]; n = p.get("nom_voie_ban_gauche")
        if not n or f["geometry"]["type"] != "LineString": continue
        g = shapely.LineString(np.asarray(f["geometry"]["coordinates"])[:, :2])
        if g.intersects(BOITE): R[n].append(shapely.simplify(g, 1)); W[n] = max(W.get(n, 0), float(p.get("largeur_de_chaussee") or 4))
    return R, W


def adresses(R):
    P, _ = J.lit_bati(); G = np.array([shapely.Polygon(p) for p in P]); G = shapely.make_valid(G[np.flatnonzero(shapely.intersects(G, BOITE))]); n = len(G)
    b = pd.read_csv("data/zoom/ban44.csv.gz", sep=";", usecols=["numero", "rep", "nom_voie", "x", "y", "type_position"], dtype={"rep": str}); b = b[(b.x > E[0]) & (b.x < E[2]) & (b.y > E[1]) & (b.y < E[3]) & (b.numero > 0) & (b.numero < 9000)].reset_index(drop=True)
    pt = shapely.points(b.x, b.y); i, j = STRtree(pt).query(G, predicate="dwithin", distance=12.0); d = shapely.distance(G[i], pt[j]); grand = shapely.area(G[i]) > 25      # les abris de jardin n'ont pas d'adresse
    o = np.lexsort((b.numero.values[j], np.round(d, 1), i)); noms = sorted(set(R) | set(b.nom_voie)); rang = {v: k + 1 for k, v in enumerate(noms)}; T = np.zeros((n, 3), int); vu = np.zeros(n, bool); D = np.full(n, np.nan)
    for k in o:
        if grand[k] and not vu[i[k]]: q = b.iloc[j[k]]; r = str(q.rep if isinstance(q.rep, str) else ""); r = r.lower() if r.lower() in REP else r.upper(); vu[i[k]] = True; D[i[k]] = d[k]; T[i[k]] = (rang[q.nom_voie], q.numero, REP.index(r) if r in REP else 0)
    print("  adresses :", int(vu.sum()), "bâtiments sur", int((shapely.area(G) > 25).sum()), "de plus de 25 m² ; distance médiane %.1f m" % np.nanmedian(D)); return G, noms, T


MOTS = re.compile(r"\b(de|la|le|les|du|des|d|l|saint|sainte|general|marechal)\b")
def cle(t): return " ".join(sorted(MOTS.sub(" ", re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())).split()))


def monuments(G):
    b = pd.read_csv("data/zoom/ban44.csv.gz", sep=";", usecols=["numero", "nom_voie", "code_insee", "x", "y"], dtype={"code_insee": str}); b = b[b.code_insee == "44109"]; ou = {}
    for n, v, x, y in zip(b.numero, b.nom_voie, b.x, b.y): ou.setdefault((int(n), cle(v)), (x, y))
    out = []; perdus = []; lien = np.zeros(len(G), int); t = STRtree(G)
    for q in json.load(open(L + "merimee.json")):
        c = q["coordonnees_au_format_WGS84"]; nom = q["Titre_editorial_de_la_notice"] or q["Denomination_de_l_edifice"]
        if not nom: continue
        if c: la, lo = map(float, str(c).split(",")); x, y = J.L93.transform(lo, la)
        else:                                                      # sans coordonnées : l'adresse de la notice, cherchée dans la Base Adresse Nationale
            m = [ou[k] for a in (q["Adresse_forme_editoriale"] or "").split(";") for m in [re.match(r"\s*(\d+)[\d\s,àbister-]*\s+(\D.+)", a)] if m for k in [(int(m.group(1)), cle(m.group(2)))] if k in ou]
            if not m: perdus.append((nom, q["Adresse_forme_editoriale"])); continue
            x, y = m[0]
        p = shapely.Point(x, y)
        if not p.within(BOITE): continue
        prot = sorted({(m.group(1), "classé" if "class" in m.group(2) else "inscrit") for m in re.finditer(r"(\d{4})[/\d]*\s*:\s*([^;]+)", q["Date_et_typologie_de_la_protection"] or "")}); s = (q["Siecle_de_la_campagne_principale_de_construction"] or "").replace(";", ", ")
        out.append([nom.strip()[:1].upper() + nom.strip()[1:], s, ", ".join(f"{b} en {a}" for a, b in prot[-2:]), int(x - O[0]), int(y - O[1])]); k = t.query_nearest(p, max_distance=12)
        if len(k): lien[k[0]] = len(out)
    print("  monuments historiques :", len(out), "· reliés à un bâtiment :", int((lien > 0).sum()), "· sans position :", perdus); return out, lien


def main():
    R, W = rues(); G, noms, T = adresses(R); mh, lien = monuments(G); rang = {v: k + 1 for k, v in enumerate(noms)}; li = lieux()
    eaux = [[f["properties"]["toponyme"], *[plat(shapely.simplify(shapely.LineString(np.asarray(c)[:, :2]), 5).coords) for c in (f["geometry"]["coordinates"] if f["geometry"]["type"].startswith("Multi") else [f["geometry"]["coordinates"]])]] for f in lit("cours_d_eau") if f["properties"]["toponyme"]]
    qu = [[f["properties"]["toponyme"], int(g.x - O[0]), int(g.y - O[1])] for f in lit("zone_d_habitation") if f["properties"]["toponyme"] for g in [shapely.centroid(shapely.from_geojson(json.dumps(f["geometry"])))]]
    po = [[p["nom"], round(p["longueur"]), round(p["largeur"], 1), [round(v, 1) for q in p["axe"] for v in q]] for p in json.load(open("data/jumeau/ile/ile/ponts.json"))["tabliers"]]
    JC.ecrit("lieux.json", {"rues": noms, "voies": [[rang[n], round(W[n], 1), *map(lambda g: plat(g.coords), l)] for n, l in R.items()], "lieux": li, "eaux": eaux, "quartiers": qu, "monuments": mh, "rep": REP, "ponts": po})
    a = np.zeros(len(G), dtype=[("r", "<u2"), ("n", "<u2"), ("p", "u1"), ("m", "u1")]); a["r"], a["n"], a["p"], a["m"] = T[:, 0], T[:, 1], T[:, 2], lien; JC.ecrit_gz("adresses.bin", struct.pack("<I", len(G)) + a["r"].tobytes() + a["n"].tobytes() + a["p"].tobytes() + a["m"].tobytes())
    print("  rues :", len(R), "· lieux :", len(li), "· eaux :", len(eaux), "· quartiers :", len(qu), "·", JC.poids("lieux.json"), JC.poids("adresses.bin")); print("  natures :", collections.Counter(q[1] for q in li).most_common(60))


COTE = 3000
def telecharge(b):                                                   # les lieux de la BD TOPO sur les 24 communes : les mêmes couches qu'au centre, une fois pour toutes
    import urllib.parse, urllib.request
    for n in ("zone_d_activite_ou_d_interet", "cimetiere", "terrain_de_sport", "equipement_de_transport", "construction_surfacique"):
        f = f"{L}loin_{n}.json"; T, tout = [], None
        if os.path.exists(f): continue
        while tout is None or len(T) < tout:
            p = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:" + n, OUTPUTFORMAT="application/json", SRSNAME="EPSG:2154", COUNT=1000, STARTINDEX=len(T), SORTBY="cleabs", CQL_FILTER="BBOX(geometrie,%d,%d,%d,%d,'EPSG:2154')" % tuple(b))
            with urllib.request.urlopen(urllib.request.Request("https://data.geopf.fr/wfs/ows?" + urllib.parse.urlencode(p), headers={"User-Agent": "python"}), timeout=120) as r: d = json.load(r)
            tout = d["totalFeatures"]; T += d["features"]
            if not d["features"]: break
        if len(T) != tout: raise SystemExit(f"{n} : {len(T)} objets lus sur {tout}")
        json.dump({"features": T}, open(f + ".tmp", "w")); os.replace(f + ".tmp", f); print(" ", n, len(T), flush=True)


def loin():
    sys.path.insert(0, "cartes/jumeau"); import metropole as M
    G = shapely.union_all([g for _, g in M.communes()]).buffer(30); b = np.array(G.bounds) + np.tile(O[:2], 2); telecharge(b); centre = shapely.box(E[0] - O[0], E[1] - O[1], E[2] - O[0], E[3] - O[1])
    V = []; W = collections.defaultdict(float)
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        p = f["properties"]; n = p.get("nom_voie_ban_gauche")
        if n and f["geometry"]["type"] == "LineString": V.append((n, float(p.get("largeur_de_chaussee") or 4), shapely.simplify(shapely.LineString(np.asarray(f["geometry"]["coordinates"])[:, :2] - O[:2]), 1)))
    a = pd.read_csv("data/zoom/ban44.csv.gz", sep=";", usecols=["numero", "rep", "nom_voie", "x", "y"], dtype={"rep": str}); a = a[(a.numero > 0) & (a.numero < 9000)]; ax, ay = a.x.values - O[0], a.y.values - O[1]; av, an = a.nom_voie.values, a.numero.values; ar = [str(r) if isinstance(r, str) else "" for r in a.rep]; ar = [REP.index(q) if q in REP else 0 for r in ar for q in [r.lower() if r.lower() in REP else r.upper()]]
    LI = lieux("loin_"); LG = [shapely.union_all([shapely.Polygon(np.reshape(q, (-1, 2))).buffer(0) for q in l[2]]) for l in LI]; tv, tl = STRtree([v[2] for v in V]), STRtree(LG); d = C + "noms/"; os.makedirs(d, exist_ok=True); vus = set(); cumul = collections.Counter()
    for i in range(int(G.bounds[0] // COTE), int(G.bounds[2] // COTE) + 1):
        for j in range(int(G.bounds[1] // COTE), int(G.bounds[3] // COTE) + 1):
            k = shapely.box(i * COTE, j * COTE, (i + 1) * COTE, (j + 1) * COTE); z = k.intersection(G).difference(centre)
            if z.area < 1: continue
            z = z.buffer(40); iv = sorted(tv.query(z, predicate="intersects")); il = sorted(tl.query(z, predicate="intersects")); m = np.flatnonzero((ax > k.bounds[0] - 40) & (ax < k.bounds[2] + 40) & (ay > k.bounds[1] - 40) & (ay < k.bounds[3] + 40)); m = m[shapely.contains_xy(z, ax[m], ay[m])]
            noms = sorted({V[q][0] for q in iv} | set(av[m])); rang = {v: q + 1 for q, v in enumerate(noms)}; R = collections.defaultdict(list); larg = {}
            for q in iv: R[V[q][0]].append(plat_(V[q][2])); larg[V[q][0]] = max(larg.get(V[q][0], 0), V[q][1])
            t = {"rues": noms, "voies": [[rang[n], round(larg[n], 1), *l] for n, l in R.items()], "lieux": [LI[q] for q in il], "adr": [int(v) for q in m for v in (round(ax[q]), round(ay[q]), rang[av[q]], an[q], ar[q])]}
            nom = f"{i}_{j}.bin"; vus.add(nom); JC.ecrit_gz("noms/" + nom, json.dumps(t, ensure_ascii=False, separators=(",", ":")).encode()); cumul.update(cases=1, rues=len(R), lieux=len(il), adresses=len(m), octets=os.path.getsize(d + nom))
    for f in set(os.listdir(d)) - vus: os.remove(d + f)
    print("  noms/ :", dict(cumul), "· la plus lourde :", max(os.path.getsize(d + f) for f in vus) // 1024, "Ko")
plat_ = lambda g: [int(round(v)) for v in shapely.get_coordinates(g).ravel()]


if __name__ == "__main__":
    if sys.argv[1:] == ["loin"]: loin(); sys.exit()
    if len(sys.argv) > 1: sys.exit(__doc__)
    main()
