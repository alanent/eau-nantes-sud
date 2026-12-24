"""Les 24 communes de Nantes Métropole pour la maquette : limites, mairie, superficie, habitants et nombre de bâtiments.

    .venv/bin/python -I app/scripts/jumeau_communes.py            → app/site/jumeau/couches/communes.json, puis le contrôle
    .venv/bin/python -I app/scripts/jumeau_communes.py verifier   le contrôle seul

Lu, sans rien télécharger : data/jumeau/brut/iris.geojson (contours IGN et INSEE, réunis par commune), bpe.zip (place des mairies), rp_POPULATION_PRINC.zip (habitants),
data/nm/batiments.geojson (BD TOPO, 609 Mo, lu en flux ; le compte est gardé dans data/jumeau/metropole/communes_bati.npz), data/nm/mnt_2m.npy (relief),
data/nm_communes.geojson (liste des 24 communes ; ses limites servent de contrôle).

communes.json : {pop, communes: [{code, nom, x, y, z, p, km2, hab, bat, leger}…], arcs: [[a, b, [dx, dy, z…]]…]}
  x, y : la mairie, en mètres depuis l'origine de la maquette, y vers le nord ; z : altitude du sol ; p : 1 si l'INSEE la place à moins de 100 m, 5 à moins de 500 m
  arcs : chaque bout de limite n'est écrit qu'une fois, entre les communes de rang a et b (b = -1 : dehors) ; deux voisines ont donc exactement le même trait. Points en écarts, le premier depuis l'origine."""
import collections, csv, io, json, os, re, sys, zipfile
import numpy as np, shapely
from shapely.strtree import STRtree

O = np.array([354500, 6688350]); NM = (328000, 6676200, 371200, 6705000); F, CACHE = "app/site/jumeau/couches/communes.json", "data/jumeau/metropole/communes_bati.npz"; BRUT = "data/jumeau/brut/"
TOL, PAS, DZ, EAU = 10., 50., 1.5, 3.       # en mètres : simplification des limites, pas de lecture du relief, écart d'altitude toléré entre deux points gardés, et le trait jamais plus bas (il passerait sous la Loire)
NOMS = {f["properties"]["code"]: f["properties"]["nom"] for f in json.load(open("data/nm_communes.geojson"))["features"]}; CODES = sorted(NOMS, key=lambda c: NOMS[c]); EPCI = "244400404"


# ------------------------------------------------------------------ limites
def contours():
    """Les communes d'origine : l'union des quartiers INSEE de chacune, qui s'emboîtent au mètre près."""
    I = collections.defaultdict(list)
    for f in json.load(open(BRUT + "iris.geojson"))["features"]:
        if f["properties"]["code_insee"] in NOMS: I[f["properties"]["code_insee"]] += list(shapely.get_parts(shapely.force_2d(shapely.from_geojson(json.dumps(f["geometry"])))))
    assert set(I) == set(NOMS); return np.array([shapely.coverage_union_all(np.array(I[c])) for c in CODES])


def arcs(G):
    """Coupe les limites aux points où trois territoires se touchent : un arc par paire de voisines."""
    cote = collections.defaultdict(list)
    for i, g in enumerate(G):
        for a in shapely.get_rings(g):
            p = [tuple(q) for q in shapely.get_coordinates(a).round().astype(int).tolist()]
            for u, v in zip(p, p[1:]):
                if u != v: cote[min(u, v), max(u, v)].append(i)
    assert max(map(len, cote.values())) <= 2; paire = {e: (min(l), max(l)) if len(l) == 2 else (l[0], -1) for e, l in cote.items()}; V = collections.defaultdict(list)
    for (u, v), q in paire.items(): V[u].append((v, q)); V[v].append((u, q))
    noeud = {u for u, l in V.items() if len(l) != 2 or l[0][1] != l[1][1]}; vus, out = set(), []
    def suit(u, v, q):
        L = [u, v]; vus.add((min(u, v), max(u, v)))
        while L[-1] not in noeud and L[-1] != L[0]: w = next(w for w, _ in V[L[-1]] if w != L[-2]); vus.add((min(L[-1], w), max(L[-1], w))); L.append(w)
        out.append((q, L))
    for depart in (sorted(noeud), sorted(V)):                  # puis les limites fermées, sans nœud
        for u in depart:
            for v, q in V[u]:
                if (min(u, v), max(u, v)) not in vus: suit(u, v, q)
    assert len(vus) == len(paire); return out


_mnt = None
def sol(p, r=3):
    """Le plus haut du terrain à r cases (2 m) autour de chaque point : le trait ne s'enfonce pas dans un talus."""
    global _mnt
    if _mnt is None: _mnt = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); assert _mnt.shape == ((NM[3] - NM[1]) // 2, (NM[2] - NM[0]) // 2)
    j, i = ((p[:, 0] - NM[0]) // 2).astype(int), ((NM[3] - p[:, 1]) // 2).astype(int); return np.array([np.nanmax(_mnt[max(a - r, 0):a + r + 1, max(b - r, 0):b + r + 1]) for a, b in zip(i, j)], float)


def drape(L):
    """Pose un arc sur le relief : lu tous les 50 m, puis allégé là où la pente est régulière. Les sommets du tracé restent tous."""
    p = np.array(L, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.unique(np.r_[s, *[np.linspace(a, b, max(int(np.ceil((b - a) / PAS)), 1) + 1) for a, b in zip(s, s[1:])]]); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]; z = np.maximum(sol(q), EAU); garde = np.isin(t, s)
    def coupe(a, b):
        if b - a < 2: return
        e = np.abs(z[a + 1:b] - np.interp(t[a + 1:b], (t[a], t[b]), (z[a], z[b]))); k = int(e.argmax())
        if e[k] > DZ: garde[a + 1 + k] = True; coupe(a, a + 1 + k); coupe(a + 1 + k, b)
    k = np.flatnonzero(garde)
    for a, b in zip(k, k[1:]): coupe(int(a), int(b))
    return np.c_[q, z][garde].round().astype(int)


# ------------------------------------------------------------------ mairies, habitants, bâtiments
def mairies():
    """Base permanente des équipements de l'INSEE, type A129 (mairie) ; les 1,5 Go du tableau sont lus en flux."""
    out = {}
    with zipfile.ZipFile(BRUT + "bpe.zip") as z, z.open("BPE25.csv") as f:
        T = next(csv.reader([f.readline().decode()], delimiter=";"))
        for l in f:
            if b'"A129"' in l and EPCI.encode() in l:
                d = dict(zip(T, next(csv.reader([l.decode()], delimiter=";"))))
                if d["TYPEQU"] == "A129" and d["EPCI"] == EPCI: assert d["DEPCOM"] not in out; out[d["DEPCOM"]] = (float(d["LAMBERT_X"]), float(d["LAMBERT_Y"]), {"< 100": 1, "[100 - 500[": 5}[d["TR_DIST_PRECISION"]])
    assert set(out) == set(NOMS); return out


def habitants():
    """Recensement : la commune entière si l'INSEE la donne, sinon la somme de ses quartiers."""
    C, I, an = {}, collections.Counter(), set()
    with zipfile.ZipFile(BRUT + "rp_POPULATION_PRINC.zip") as z, z.open(next(n for n in z.namelist() if n.endswith("_data.csv"))) as f:
        for d in csv.DictReader(io.TextIOWrapper(f, "utf-8"), delimiter=";"):
            if d["GEO"][:5] in NOMS and d["RP_MEASURE"] == "POP" and all(d[k] == "_T" for k in ("SEX", "AGE", "IMMI", "NATIONALITY_TYPE", "HAR")):
                an.add(d["TIME_PERIOD"]); v = float(d["OBS_VALUE"])
                if d["GEO_OBJECT"] == "COM": C[d["GEO"]] = v
                elif d["GEO_OBJECT"] == "IRIS": I[d["GEO"][:5]] += v
    assert len(an) == 1 and set(C) | set(I) == set(NOMS); return int(an.pop()), {c: round(C.get(c, I[c])) for c in NOMS}


def lit_bati():
    """Le milieu de chaque bâtiment en service de la BD TOPO (mètres depuis O), et s'il est de construction légère (abri, hangar ouvert…)."""
    src = "data/nm/batiments.geojson"; cle = [os.path.getsize(src), int(os.path.getmtime(src))]
    if os.path.exists(CACHE):
        q = np.load(CACHE)
        if q["cle"].tolist() == cle: return q["xy"], q["leger"]
    dec, suite, bloc, o, xy, leger, ids, ecartes = json.JSONDecoder(), re.compile(r"[\s,]*"), "", 0, [], [], set(), 0
    with open(src, encoding="utf-8") as f:
        bloc = f.read(1 << 22); o = bloc.index("[") + 1
        while True:                                                                          # un bâtiment à la fois, le fichier par morceaux de 4 Mo : la mémoire reste petite
            o = suite.match(bloc, o).end()
            if bloc[o:o + 1] == "]": break
            try: q, o = dec.raw_decode(bloc, o)
            except json.JSONDecodeError: n = f.read(1 << 22); assert n, "fichier coupé"; bloc = bloc[o:] + n; o = 0; continue
            p = q["properties"]
            if p["etat_de_l_objet"] != "En service" or p["cleabs"] in ids or not q["geometry"]: ecartes += 1; continue
            ids.add(p["cleabs"]); a = np.concatenate([np.array(r[0], float)[:, :2] for r in q["geometry"]["coordinates"]]); xy.append((a.min(0) + a.max(0)) / 2 - O); leger.append(bool(p["construction_legere"]))
    xy, leger = np.array(xy, np.float32), np.array(leger); os.makedirs(os.path.dirname(CACHE), exist_ok=True); np.savez_compressed(CACHE, xy=xy, leger=leger, cle=cle)
    print("  BD TOPO :", len(xy), "bâtiments en service ;", ecartes, "écartés (en double ou hors service)"); return xy, leger


def main():
    G0 = contours(); assert shapely.coverage_is_valid(G0); G = shapely.coverage_simplify(G0, TOL); A = arcs(G); T = [(q, drape(L)) for q, L in A]
    M, (an, H) = mairies(), habitants(); xy, leger = lit_bati(); i, j = STRtree(G0).query(shapely.points(xy + O), predicate="within"); n = np.bincount(j, minlength=len(CODES)); nl = np.bincount(j[leger[i]], minlength=len(CODES))
    com = [{"code": c, "nom": NOMS[c], "x": round(M[c][0] - O[0]), "y": round(M[c][1] - O[1]), "z": round(float(sol(np.array([M[c][:2]]), 1)[0])), "p": M[c][2], "km2": round(G0[k].area / 1e6, 1), "hab": H[c], "bat": int(n[k]), "leger": int(nl[k])} for k, c in enumerate(CODES)]
    out = []
    for (a, b), p in T: d = p - np.r_[O.astype(int), 0]; out.append([a, b, np.c_[np.diff(d[:, :2], axis=0, prepend=0), d[:, 2]].ravel().tolist()])
    with open(F, "w", encoding="utf-8") as f: json.dump({"pop": an, "communes": com, "arcs": out}, f, ensure_ascii=False, separators=(",", ":"))


def verifier():
    D = json.load(open(F)); C, A = D["communes"], []; G0 = contours(); ok = True
    def dit(nom, v, cond): nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    for a, b, q in D["arcs"]: p = np.array(q).reshape(-1, 3); A.append((a, b, np.cumsum(p[:, :2], axis=0) + O, p[:, 2]))
    G = []
    for k in range(len(C)): P = shapely.get_parts(shapely.polygonize([shapely.LineString(p) for a, b, p, _ in A if k in (a, b)])); G.append(P[0] if len(P) == 1 else shapely.union_all(P))
    G = np.array(G); dit("communes", len(C), len(C) == 24 and [c["code"] for c in C] == CODES); dit("limites", (len(A), "arcs,", sum(len(p) for _, _, p, _ in A), "points,", "%.0f km," % (sum(shapely.LineString(p).length for _, _, p, _ in A) / 1000), os.path.getsize(F) // 1024, "Ko"), os.path.getsize(F) < 200 * 1024)
    dit("raccords exacts entre voisines (ni trou ni chevauchement)", "", shapely.coverage_is_valid(G) and all(g.geom_type == "Polygon" for g in G)); e = [shapely.hausdorff_distance(a, b) for a, b in zip(G, G0)]; dit("écart aux limites d'origine", "au plus %.0f m" % max(e), max(e) < 45)
    s = np.array([shapely.area(g) / 1e6 for g in G]); dit("superficie", "écart au plus %.2f %%, total %.1f km²" % (100 * max(abs(s / (shapely.area(G0) / 1e6) - 1)), sum(c["km2"] for c in C)), max(abs(s / (shapely.area(G0) / 1e6) - 1)) < .01)
    from pyproj import Transformer; t = Transformer.from_crs(4326, 2154, always_xy=True); R = {f["properties"]["code"]: shapely.transform(shapely.from_geojson(json.dumps(f["geometry"])), lambda c: np.c_[t.transform(c[:, 0], c[:, 1])]) for f in json.load(open("data/nm_communes.geojson"))["features"]}
    e = [G0[k].symmetric_difference(R[c]).area / R[c].area for k, c in enumerate(CODES)]; dit("accord avec data/nm_communes.geojson", "au moins %.2f %% de la surface" % (100 * (1 - max(e))), max(e) < .01)
    dit("chaque mairie est dans sa commune", [c["nom"] for c, g in zip(C, G) if not shapely.contains_xy(g, c["x"] + O[0], c["y"] + O[1])], all(shapely.contains_xy(g, c["x"] + O[0], c["y"] + O[1]) for c, g in zip(C, G))); dit("mairies placées à moins de 100 m", sum(c["p"] == 1 for c in C), True)
    z = np.concatenate([q for *_, q in A]); dit("altitudes des limites", (int(z.min()), int(z.max())), z.min() >= EAU and z.max() < 110); dit("altitudes des mairies", {c["nom"]: c["z"] for c in C}, all(0 <= c["z"] < 90 for c in C))
    dit("habitants au 1er janvier %d" % D["pop"], sum(c["hab"] for c in C), 600000 < sum(c["hab"] for c in C) < 800000); dit("bâtiments", (sum(c["bat"] for c in C), "dont légers", sum(c["leger"] for c in C)), all(c["bat"] > 500 for c in C))
    for c in C: print("   ", c["nom"].ljust(26), str(c["km2"]).rjust(5), "km²", str(c["hab"]).rjust(7), "hab.", str(c["bat"]).rjust(6), "bâtiments, dont", c["leger"], "légers")
    print("communes.json est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["verifier"]): sys.exit(__doc__)
    if not sys.argv[1:]: main()
    sys.exit(verifier())
