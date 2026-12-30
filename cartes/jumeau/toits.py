"""Toits et murs d'un cadre, reconstruits par « roofer » sur le LiDAR HD, puis contrôlés contre le relief de surface.
    .venv/bin/python -I cartes/jumeau/toits.py essai
Sort dans data/jumeau/ile/<cadre>/ :
    bati.npz       triangles en mètres depuis le centre du cadre (x vers l'est, y vers le nord, z altitude) : toit et murs, bâtiment et façade de chacun
    facades.json   une entrée par façade : segment a -> b vu de l'extérieur (la gauche est a), pied z0, haut z1, part à l'air libre
    batiments.json les bâtiments, leur écart au LiDAR et la façon dont le toit a été obtenu"""
import collections, glob, json, os, subprocess, sys
import numpy as np, rasterio, shapely
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, autour, releve, relief

nom = sys.argv[1]; b = CADRES[nom]; O = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0.]); S = f"{D}{nom}/"; os.makedirs(S, exist_ok=True); R = "data/outils/roofer/"
if not glob.glob(f"{D}{nom}_toits/*.jsonl"):
    env = dict(os.environ, GDAL_DATA=os.path.abspath(R + "share/gdal"), PROJ_DATA=os.path.abspath(R + "share/proj"))
    subprocess.run([R + "bin/roofer", "--lod22", "--srs", "EPSG:2154", "-j", "6", "--h-roof-attribute", "ztoit", releve(f"{D}{nom}_bati.las") if os.path.exists(releve(f"{D}{nom}_bati.las")) else releve(f"{D}{nom}.las"), f"{D}{nom}_emprises.geojson", f"{D}{nom}_toits"], env=env, check=True, stdout=subprocess.DEVNULL)

mns, mnt, T = relief(nom)


def lit(a, x, y):
    c, l = ~T * (np.asarray(x) + O[0], np.asarray(y) + O[1]); return a[np.clip(l.astype(int), 0, a.shape[0] - 1), np.clip(c.astype(int), 0, a.shape[1] - 1)]


def triangule(P, trous, ux, uy):                                   # polygone plan de l'espace, trous compris -> triangles (indices de P)
    q = np.stack([P @ ux, P @ uy], 1); an = np.split(q, trous); g = shapely.Polygon(an[0], [t for t in an[1:] if len(t) > 2])
    if not g.is_valid: g = shapely.make_valid(g)
    T3 = [shapely.get_coordinates(t)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g))]
    if not T3: return np.zeros((0, 3), int)
    return np.linalg.norm(np.array(T3)[:, :, None] - q[None, None], axis=3).argmin(2)


# ce que le vol de 2024 dit de chaque emprise : au ras du sol, le bâtiment a disparu depuis (fiche ancienne) ou n'était pas encore bâti (fiche récente)
FICHE = {q["cleabs"]: q for q, _ in autour(b, 300)}; VU, EMP, NEUF, VOISIN = {}, {}, {}, []
for f in json.load(open(f"{D}{nom}_emprises.geojson"))["features"]:
    g = shapely.make_valid(shapely.geometry.shape(f["geometry"])).buffer(-.5); g = g if not g.is_empty else shapely.geometry.shape(f["geometry"]); x0, y0, x1, y1 = g.bounds; x, y = np.meshgrid(np.arange(x0, x1 + .5, .5), np.arange(y0, y1 + .5, .5)); k = shapely.contains_xy(g, x, y); x, y = (x[k], y[k]) if k.any() else (np.array([g.centroid.x]), np.array([g.centroid.y])); h = float(np.median(lit(mns, x - O[0], y - O[1]) - lit(mnt, x - O[0], y - O[1]))); VU[f["properties"]["cleabs"]] = h; EMP[f["properties"]["cleabs"]] = (shapely.make_valid(shapely.geometry.shape(f["geometry"])), lit(mns, x - O[0], y - O[1]) - lit(mnt, x - O[0], y - O[1]))
    if h > 5 and g.area > 100: VOISIN.append((g.centroid.x, g.centroid.y, h))
    elif h < 1 and (FICHE[f["properties"]["cleabs"]]["date_creation"] or "") >= "2024-03": NEUF[f["properties"]["cleabs"]] = (g.centroid.x, g.centroid.y, g.area)
VOISIN = np.array(VOISIN).reshape(-1, 3); etat = lambda c, q: "present" if VU[c] >= 1 else "neuf" if c in NEUF and FICHE[c]["etat_de_l_objet"] == "En service" else "absent"
def suppose(c):                                                     # hauteur d'un bâtiment neuf dont aucune donnée ne dit la hauteur : celle, au milieu, de ses cinq voisins mesurés
    x, y, a = NEUF[c]; d = np.hypot(VOISIN[:, 0] - x, VOISIN[:, 1] - y); return 3. if a < 60 or not len(d) else float(np.median(VOISIN[np.argsort(d)[:5], 2]))


def manque(c, et, S_):                                              # roofer n'a presque rien rendu là où un bâtiment se dresse, ou l'a posé sous le sol faute d'altitude dans la carte : la hauteur à donner à un volume simple, sinon None
    g, h = EMP[c]; co = shapely.get_coordinates(g)[:, :2] - O[:2]; sol = float(np.median(lit(mnt, co[:, 0], co[:, 1]))); toit = [P[:tr[0]] if tr else P for ty, P, tr in S_ if ty == "RoofSurface"]; aire = sum(abs(np.cross(P, np.roll(P, -1, 0))[:, 2].sum()) / 2 for P in toit)
    if et == "absent" or g.area < 12: return None
    sous = not toit or max(P[:, 2].max() for P in toit) < sol + (1.5 if et == "neuf" else .3)
    if not (sous or aire < .3 * g.area and (et == "neuf" or (h > 1.8).mean() > .5)): return None
    haut = float(np.percentile(h, 75)); f = FICHE[c]["hauteur"]; return f or (suppose(c) if et == "neuf" and c in NEUF else max(haut, 2.2))


def volume(c, ht):                                                 # l'emprise de la carte, montée d'un bloc depuis le point le plus bas de son pourtour
    S_ = []
    for g in shapely.get_parts(EMP[c][0]):
        if g.geom_type != "Polygon" or g.area < 3: continue
        g = shapely.geometry.polygon.orient(shapely.force_2d(g).simplify(.05), 1.); An = [np.array(a.coords)[:-1] - O[:2] for a in (g.exterior, *g.interiors)]; co = np.concatenate(An); so = lit(mnt, co[:, 0], co[:, 1]); z0, z1 = float(so.min()), float(np.median(so)) + ht; en = lambda q, z: np.column_stack([q, np.full(len(q), z)])
        S_.append(("RoofSurface", en(co, z1), list(np.cumsum([len(a) for a in An])[:-1])))
        for a in An: S_ += [("WallSurface", np.array([[*u, z0], [*v, z0], [*v, z1], [*u, z1]]), []) for u, v in zip(a, np.roll(a, -1, 0)) if np.hypot(*(v - u)) > .02]
    return S_


tri, kind, bat, fac, F, B, SIMPLES = [], [], [], [], [], [], []
for fl in sorted(glob.glob(f"{D}{nom}_toits/*.jsonl")):
    L = [json.loads(l) for l in open(fl)]; s, t = np.array(L[0]["transform"]["scale"]), np.array(L[0]["transform"]["translate"])
    for f in L[1:]:
        V = np.array(f["vertices"]).reshape(-1, 3) * s + t - O; at = next(o["attributes"] for o in f["CityObjects"].values() if o["type"] == "Building"); i = len(B); mu = collections.defaultdict(list); et = etat(at["cleabs"], at); hs = None
        if et == "neuf": hs = FICHE[at["cleabs"]]["hauteur"] or suppose(at["cleabs"])
        ht = hs or (VU[at["cleabs"]] if et == "present" and at["rf_roof_type"] in ("unknown", "no points") else None)      # toit plat que roofer a posé à la hauteur de la carte : on le met à celle du relief
        if ht: zs = V[:, 2].min(); V[:, 2] = np.where(V[:, 2] > zs + .5, zs + ht, V[:, 2])
        S_ = [(g["semantics"]["surfaces"][k]["type"], np.concatenate([V[r] for r in face]), list(np.cumsum([len(r) for r in face])[:-1])) for o in f["CityObjects"].values() for g in o.get("geometry", []) if g["lod"] == "2.2" for sh, sv in zip(g["boundaries"], g["semantics"]["values"]) for face, k in zip(sh, sv)]
        hm = manque(at["cleabs"], et, S_)
        if hm: S_ = volume(at["cleabs"], hm); SIMPLES.append(i); hs = hm if et == "neuf" else None
        for ty, P, tr in S_:
            if ty == "GroundSurface": continue
            A = P[:tr[0]] if tr else P; n = np.cross(A, np.roll(A, -1, 0)).sum(0); nn = np.linalg.norm(n)
            if nn < 1e-6: continue
            n /= nn
            if ty == "RoofSurface":
                I = triangule(P, tr, np.array([1., 0, 0]), np.array([0, 1., 0])); q = P[I]
                if et == "absent": continue
                w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 2] < 0; q[w] = q[w][:, ::-1]; tri.append(q); kind += [0] * len(q); bat += [i] * len(q); fac += [-1] * len(q)
            else:
                u = np.array([-n[1], n[0], 0]); u /= np.linalg.norm(u) + 1e-9; I = triangule(P, tr, u, np.array([0, 0, 1.])); q = P[I]; w = np.einsum("ij,j->i", np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), n) < 0; q[w] = q[w][:, ::-1]
                an = round(np.degrees(np.arctan2(n[1], n[0])) / 4) % 90; mu[(an, round(float(P[0] @ n) / .35))].append((q, n, u))
        for l in mu.values():
            q = np.concatenate([x[0] for x in l]); n = l[np.argmax([len(x[0]) for x in l])][1]; u = np.array([-n[1], n[0], 0]); d = q.reshape(-1, 3) @ u; dn = float(np.mean(q.reshape(-1, 3) @ n)); a, e = d.min(), d.max(); z0, z1 = float(q[..., 2].min()), float(q[..., 2].max())
            pt = np.array([u * v + n * (dn + 1.2) for v in np.linspace(a, e, max(3, int((e - a) / 2)))]); dehors = lit(mns, pt[:, 0], pt[:, 1]); aire = float(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2)
            F.append({"bat": i, "a": [round(float(v), 2) for v in (u * a + n * dn)[:2]], "b": [round(float(v), 2) for v in (u * e + n * dn)[:2]], "z0": round(z0, 2), "z1": round(z1, 2), "sol": round(float(np.median(lit(mnt, pt[:, 0], pt[:, 1]))), 2), "aire": round(aire, 1), "libre": 0. if et == "absent" else round(float(np.clip((z1 - np.maximum(dehors, z0)) / max(z1 - z0, .1), 0, 1).mean()), 2)})
            if et == "absent": continue
            tri.append(q); kind += [1] * len(q); bat += [i] * len(q); fac += [len(F) - 1] * len(q)
        B.append({"id": at["cleabs"], "h": round(float(at["h"] or 0), 1), "usage": at["usage"], "date": at["date"][:4], "etages": at["etages"], "mode": "boîte" if hm else at["rf_extrusion_mode"], "type": at["rf_roof_type"], "zsol": at.get("rf_h_ground"), "ztoit": at.get("rf_h_roof_70p"), "etat": et, "suppose": round(hs, 1) if hs and not FICHE[at["cleabs"]]["hauteur"] else None})
tri = np.concatenate(tri); kind, bat, fac = np.array(kind, "u1"), np.array(bat, "u2"), np.array(fac, "i4")
# contrôle : 40 000 points tirés sur les toits, comparés au relief de surface ; les points à moins d'un mètre d'un bord de toit sont écartés
def controle():
    g = np.random.default_rng(1); r = np.flatnonzero(kind == 0); q = tri[r]; ar = np.abs(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 2]) / 2; k = g.choice(len(r), 40000, p=ar / ar.sum()); w = g.dirichlet((1, 1, 1), 40000); p = np.einsum("ij,ijk->ik", w, q[k]); z = lit(mns, p[:, 0], p[:, 1])
    bord = np.max([np.abs(lit(mns, p[:, 0] + dx, p[:, 1] + dy) - z) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0) > 1.5; e = np.abs(p[:, 2] - z); nb = bat[r[k]]
    for i, x in enumerate(B): m = (nb == i) & ~bord; x["ecart"] = round(float(np.median(e[m])), 2) if m.sum() > 5 and x["etat"] == "present" else None
    return e, bord


e, bord = controle(); refaits = [i for i, x in enumerate(B) if (x["ecart"] or 0) > 1 and i not in SIMPLES]
for i in refaits:                                                  # toit raté de plus d'un mètre : boîte à la hauteur du relief
    m = bat == i; zs = tri[m][..., 2].min(); q = tri[m]; q[..., 2] = np.where(q[..., 2] > zs + .5, zs + VU[B[i]["id"]], q[..., 2]); tri[m] = q; B[i]["mode"] = "boîte"
    for f in F:
        if f["bat"] == i and f["z1"] > zs + .5: f["z1"] = round(float(zs + VU[B[i]["id"]]), 2)
if refaits: e, bord = controle()
np.savez_compressed(S + "bati.npz", tri=tri.astype("f4"), kind=kind, bat=bat, fac=fac, origine=O); json.dump(F, open(S + "facades.json", "w")); json.dump(B, open(S + "batiments.json", "w"), ensure_ascii=False)
v = np.array([x["ecart"] for x in B if x["ecart"] is not None]); print(len(B), "bâtiments,", len(tri), "triangles,", len(F), "façades dont", sum(f["libre"] > .3 and f["aire"] > 8 for f in F), "visibles,", round(sum(f["aire"] * (f["libre"] > .3) for f in F)), "m²")
print("écart au LiDAR, médiane par bâtiment : milieu %.2f m, 90 %% sous %.2f m ; ensemble des points %.2f m" % (np.median(v), np.percentile(v, 90), np.median(e[~bord])), "· mis en boîte :", len(refaits), "· volumes simples faute de toit :", len(SIMPLES), "· à revoir (> 1 m) :", [(i, x["ecart"], x["type"], x["h"]) for i, x in enumerate(B) if (x["ecart"] or 0) > 1], "· sans toit :", [(i, x["h"], x["date"]) for i, x in enumerate(B) if x["ecart"] is None and x["etat"] == "present"]); print("états :", dict(collections.Counter(x["etat"] for x in B)), "· hauteur supposée :", sum(x["suppose"] is not None for x in B))
