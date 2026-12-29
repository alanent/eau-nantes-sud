"""Îlots de chaleur, la nuit : l'écart de température entre la ville et la campagne, par quartier (pas par rue).

1. Surface. Sept descripteurs du lieu (sols minéraux, volume bâti, part minérale à 2,5 km, arbres, eau, altitude, proximité d'une grande eau),
   moyennés dans un disque de 800 m, multipliés par l'écart jour-nuit mesuré à la campagne. Réglé sur les nuits MODIS déjà vues, soir (Terra) et
   fin de nuit (Aqua) à part, sans aucune maille qui touche un bloc mis de côté. Contrôles : une période entière retirée, puis des carrés de 5 km.
2. Air. MODIS voit la surface. Les postes de campagne ne suffisent pas à passer à l'air (essai raté, gardé dans les réglages) : l'échelle vient de
   l'équation publiée de Theeuwes et coll. 2017 (doi 10.1002/joc.4717), donc SUPPOSÉE. Le poste Nantes-Ville ne sert qu'à juger, une fois (C6).
Résultats au 29 décembre 2026 : C5 tenu sur les nuits déjà vues (ne prouve rien) ; C6 raté (0,72 K pour 0,7) ; C7 raté (maximum trop fort).
Relu le même jour : murs mitoyens retirés (le ciel visible du centre était trop petit) et mailles réservées écartées au moindre contact. Mêmes verdicts.
Choix faits sur les nuits vues : une vingtaine de jeux de descripteurs comparés. Le creux du relief n'apporte rien et n'est pas gardé.

  .venv/bin/python -I app/scripts/chaleur_nuit.py descripteurs               couches à 100 m sur les 24 communes (1 min)
  .venv/bin/python -I app/scripts/chaleur_nuit.py regle                      réglage et contrôles -> tests/simulation/canicule_reglages_nuit.json
  .venv/bin/python -I app/scripts/chaleur_nuit.py nuits 2026-07-04 2026-07-14   cartes nuit_<date>_<terra|aqua>.npy, sans température MODIS
  .venv/bin/python -I app/scripts/chaleur_nuit.py air                        passage à l'air, sans Nantes-Ville
  .venv/bin/python -I app/scripts/chaleur_nuit.py juge_air                   critère C6, une seule fois
  .venv/bin/python -I app/scripts/chaleur_nuit.py page                       critère C7 et calcul/page_nuit.npz
« regle » et « air » refusent de tourner une fois C6 jugé, sauf avec --tout-refaire : changer le calcul après coup demande de le dire.
"""
import json, math, os, re, sys
os.environ.setdefault("OMP_NUM_THREADS", "4"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "4"); os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "4")
from datetime import date, timedelta
from pathlib import Path
import numpy as np
from scipy import ndimage as nd, signal
from rasterio.features import rasterize
from rasterio.transform import Affine, from_origin
from rasterio.warp import reproject, transform, Resampling
R = Path(__file__).resolve().parents[2]; D = R / "data/jumeau/canicule"; C = D / "calcul"; REG = R / "tests/simulation/canicule_reglages_nuit.json"
X0, Y0, X1, Y1 = json.load(open(R / "data/nm/meta.json"))["bbox_l93"]; G = from_origin(X0, Y1, 100, 100); F = (round((Y1 - Y0) / 100), round((X1 - X0) / 100))


def cercle(a, r):
    """Moyenne dans un disque de r mètres (mailles de 100 m), sans compter ce qui sort du cadre."""
    n = int(r // 100) + 1; y, x = np.mgrid[-n:n + 1, -n:n + 1] * 100; k = (x * x + y * y <= r * r).astype("f8"); ok = np.isfinite(a)
    c = lambda q: nd.convolve(q, k, mode="constant") if n < 9 else signal.fftconvolve(q, k, "same")
    return c(np.where(ok, a, 0.)) / np.maximum(c(ok.astype("f8")), 1e-9)


def batiments():
    """Volume bâti (m³ par m² de sol) et surface de murs à l'air libre, d'après la BD TOPO : lue par morceaux, chaque bâtiment posé à son centre."""
    import shapely
    V, M = np.zeros(F), np.zeros(F); G_, H_, K_ = [], [], []; n = sans = 0; pos = re.compile(r"\[(-?[\d.]+), (-?[\d.]+)(?:, -?[\d.e+-]+)?\]"); haut = re.compile(r'"hauteur": ([\d.]+|null)')
    def pose(t):
        nonlocal n, sans
        i = t.find('"coordinates": '); j = t.find('"geometry_name"')
        if i < 0 or j < 0: return
        h = haut.search(t, j); h = float(h[1]) if h and h[1] != "null" else None; sans += h is None; h = h or 4.
        for poly in t[i:j].split("]]], [[["):
            p = np.array(pos.findall(poly.split("]], [[")[0]), "f8")                      # contour extérieur : les cours intérieures sont comptées pleines
            if len(p) < 4: continue
            x, y = p[:, 0], p[:, 1]; s = abs(np.dot(x - x[0], np.roll(y, 1) - y[0]) - np.dot(y - y[0], np.roll(x, 1) - x[0])) / 2; a, b = int((Y1 - y.mean()) // 100), int((x.mean() - X0) // 100)
            if 0 <= a < F[0] and 0 <= b < F[1]: V[a, b] += s * h / 1e4; G_.append(shapely.polygons(p)); H_.append(h); K_.append((a, b))
        n += 1
    with open(R / "data/nm/batiments.geojson") as f:
        reste = ""
        while m := f.read(1 << 24): l = (reste + m).split('{"type": "Feature", '); reste = l.pop(); [pose(t) for t in l]
        pose(reste)
    # murs mitoyens retirés : entre deux bâtiments accolés, seule la différence de hauteur voit le ciel (40 % des murs du centre)
    g = shapely.make_valid(np.array(G_)); h = np.array(H_); m = shapely.length(g) * h; tout = m.sum(); a, b = shapely.STRtree(g).query(g, predicate="intersects"); k = a < b; a, b = a[k], b[k]; c = shapely.boundary(g)
    for i in range(0, len(a), 20000): u, v = a[i:i + 20000], b[i:i + 20000]; l = shapely.length(shapely.intersection(shapely.buffer(c[u], .15, quad_segs=1), c[v])); l = np.where(l < .5, 0, l) * np.minimum(h[u], h[v]); np.subtract.at(m, u, l); np.subtract.at(m, v, l)
    m = m.clip(0); np.add.at(M, tuple(np.array(K_).T), m / 1e4); print(n, "bâtiments,", sans, "sans hauteur (4 m supposés) ; murs mitoyens retirés :", round(100 * (1 - m.sum() / tout)), "%"); return V, M


def descripteurs():
    """Couches brutes à 100 m sur les 24 communes -> calcul/nuit_couches.npz."""
    q = {}; a = np.load(R / "data/nm/cosia_4m.npy", mmap_mode="r")
    for i, k in enumerate(("nu", "revetu", "bati", "eau", "arbres", "herbe", "cultures")): q[k] = np.stack([(np.asarray(a[j * 25:j * 25 + 25]) == i).reshape(25, F[1], 25).mean((0, 2)) for j in range(F[0])])
    a = np.load(R / "data/nm/mnt_2m.npy", mmap_mode="r"); z = []
    for j in range(F[0]): b = np.asarray(a[j * 50:j * 50 + 50]).reshape(50, F[1], 50).transpose(1, 0, 2).reshape(F[1], -1); b = np.where(b < -50, np.nan, b); z.append(np.nanmean(b, 1) if np.isfinite(b).any(1).all() else np.array([np.nanmean(l) if np.isfinite(l).any() else np.nan for l in b]))
    q["alt"] = np.stack(z); q["volume"], q["murs"] = batiments()
    from shapely.geometry import shape
    T = [(str(f["properties"]["cpx_toponyme_de_cours_d_eau"]), f["geometry"]) for f in json.load(open(R / "data/nm/troncons_hydro.geojson"))["features"] if f["geometry"]]
    for k, m in (("loire", ("Fleuve la Loire", "la Loire")), ("erdre", ("l'Erdre/Canal de Nantes à Brest", "Rivière l'Erdre"))): q["d_" + k] = nd.distance_transform_edt(rasterize([shape(g) for n, g in T if n in m], F, transform=G, all_touched=True) == 0) * 100.
    C.mkdir(parents=True, exist_ok=True); np.savez_compressed(C / "nuit_couches.npz", **{k: v.astype("f4") for k, v in q.items()})
    for k, v in q.items(): print(f"{k:9s} moyenne {np.nanmean(v):8.2f}  de {np.nanmin(v):8.2f} à {np.nanmax(v):8.2f}  absents {int(np.isnan(v).sum())}")


def grille(couches, t, crs, f):
    """Moyenne des couches à 100 m sur les mailles MODIS."""
    o = {}
    for k, v in couches.items(): o[k] = np.full(f, np.nan, "f8"); reproject(v.astype("f8"), o[k], src_transform=G, src_crs="EPSG:2154", src_nodata=np.nan, dst_transform=t, dst_crs=crs, dst_nodata=np.nan, resampling=Resampling.average)
    return o


def reserves(t, crs, f):
    """Mailles MODIS qui touchent, même d'un coin, un bloc de 1 km mis de côté : jamais utilisées dans un ajustement. Points tous les 5 m, bords compris."""
    o = np.zeros(f, bool); u, v = np.meshgrid(np.arange(0, 1001, 5.), np.arange(0, 1001, 5.))
    for b in json.load(open(R / "tests/simulation/canicule.json"))["mis_de_cote"]["blocs_1km"]["liste"]:
        x, y = (1000 * int(k) for k in b.split("_")); x, y = map(np.array, transform("EPSG:2154", crs, (x + u).ravel(), (y + v).ravel())); o[np.floor((y - t.f) / t.e).astype(int), np.floor((x - t.c) / t.a).astype(int)] = True
    return o


CAMPAGNE = ("44020001", "44110002", "44117002", "44120002", "44181001")      # Bouguenais, Nort-sur-Erdre, Le Pallet, Le Pellerin, Saint-Même : leur médiane sert de « campagne »
VILLE = "44109012"


def postes(avec_ville=False):
    """Relevés horaires (UTC), juin à août 2020-2026 (et une journée de marge). Nantes-Ville n'est lu que si on le demande."""
    import pandas as pd
    d = pd.concat([pd.read_csv(R / f"data/jumeau/brut/vent/H_44_{f}.csv.gz", sep=";", usecols=["NUM_POSTE", "AAAAMMJJHH", "T", "FF", "GLO", "N", "U"], dtype={"NUM_POSTE": str}) for f in ("previous-2020-2024", "latest-2025-2026")])
    d["NUM_POSTE"] = d.NUM_POSTE.str.strip(); d["h"] = pd.to_datetime(d.AAAAMMJJHH.astype(str), format="%Y%m%d%H"); d = d[(d.h.dt.month.between(6, 8) | ((d.h.dt.month == 9) & (d.h.dt.day == 1)) | ((d.h.dt.month == 5) & (d.h.dt.day == 31)))]
    if not avec_ville: d = d[d.NUM_POSTE != VILLE]
    T = d.pivot(index="h", columns="NUM_POSTE", values="T"); b = d[d.NUM_POSTE == "44020001"].set_index("h"); return T, b[["FF", "GLO", "N", "U"]].astype(float)


def meteo_nuits(T, B):
    """Une ligne par soir (jour J, nuit de J à J+1) : soleil du jour, écart jour-nuit de la campagne, vent du soir et de la nuit."""
    import pandas as pd
    h = pd.Timedelta(hours=1); c = T[list(CAMPAGNE)].median(axis=1); o = {}
    for j in sorted({t.normalize() for t in T.index}):
        q = lambda s, a, b, f: getattr(s.reindex(pd.date_range(j + a * h, j + b * h, freq="h")), f)()
        o[j.date().isoformat()] = {"soleil": q(B.GLO, 1, 24, "sum") / .36 / 24, "dtr": q(c, 9, 19, "max") - q(c, 21, 31, "min"), "tmax": q(c, 9, 19, "max"), "vent_soir": q(B.FF, 19, 22, "mean"), "vent_nuit": q(B.FF, 22, 28, "mean"), "nuages": q(B.N, 19, 28, "mean")}
    return pd.DataFrame(o).T


NOMS = ("mineral", "volume", "ville", "arbres", "eau", "altitude", "bord"); RAYON = 800; DTR0 = 16.
H0 = {"terra": 20.5, "aqua": 3.4}


def voisinage(r=RAYON):
    """Les sept descripteurs, à 100 m, chacun moyenné dans un disque de r mètres (2,5 km pour « ville »)."""
    q = {k: v.astype("f8") for k, v in np.load(C / "nuit_couches.npz").items()}; c = lambda a: cercle(a, r); mi = q["revetu"] + q["bati"]; z = np.where(np.isfinite(q["alt"]), q["alt"], np.nanmedian(q["alt"]))
    b = np.exp(-nd.distance_transform_edt(cercle(q["eau"], 300) < .5) * 100 / 1000)                     # proximité d'une grande eau : Loire, Erdre, Sèvre large, lac de Grand-Lieu
    return dict(zip(NOMS, (c(mi), np.sqrt(c(q["volume"]).clip(0)), cercle(mi, 2500), c(q["arbres"]), c(q["eau"]), c(z) / 10, c(b)))), q


def cadre_modis():
    """Grille MODIS prise dans un fichier déjà vu : position seulement."""
    z = np.load(D / "vu/modis_2022-07-11.npz"); return Affine(*z["t"]), str(z["crs"]), z["2022-07-11_terra_QC_Night"].shape


def mailles():
    """Descripteurs, campagne et mailles permises sur la grille MODIS (mêmes définitions que le juge)."""
    t, crs, f = cadre_modis(); V, q = voisinage(); X = np.stack(list(grille(V, t, crs, f).values())); g = grille({"mi": q["revetu"] + q["bati"], "eau": q["eau"]}, t, crs, f); touche = reserves(t, crs, f)
    dans = np.isfinite(g["mi"]); terre = dans & (g["eau"] < .10); return {"X": np.nan_to_num(X), "V": np.stack(list(V.values())), "q": q, "mi": g["mi"], "dans": dans, "terre": terre, "campagne": terre & (g["mi"] <= .10), "ville": terre & (g["mi"] >= .60), "libre": terre & ~touche}


def nuits_vues(M):
    """Nuits vues à plus de 60 %, qualité 0 ou 1, avec la météo du jour qui précède."""
    N = {"terra": [], "aqua": []}
    for f in sorted((D / "vu").glob("modis_*.npz")):
        z = np.load(f)
        for k in sorted(z.files):
            if not k.endswith("_LST_Night_1km"): continue
            d, s = k.split("_")[:2]; a = z[k]; ok = (a > 0) & ((z[f"{d}_{s}_QC_Night"] & 3) <= 1)
            if ok[M["dans"]].mean() >= .6: N[s].append({"date": d, "periode": f.stem[6:13], "m": np.where(ok, a * .02 - 273.15, np.nan), "heure": float(np.median(z[f"{d}_{s}_Night_view_time"][ok]) / 10)})
    return N


def veille(d, sat): return d if sat == "terra" else (date.fromisoformat(d) - timedelta(1)).isoformat()


def heure_an(d, H):
    """Heure de passage moyenne de l'année, interpolée : les deux satellites dérivent. Jamais lue dans une image mise de côté."""
    t = int(d[:4]) + (int(d[5:7]) - .5) / 12; return float(np.interp(t, *zip(*sorted((float(a), h) for a, h in H.items()))))


def ampleur(w, sat, d, c, H): return max(float(w["dtr"]), 0) / DTR0 * (math.exp(c * (heure_an(d, H) - H0[sat])) if c else 1.)


def ajuste(X, nuits, A, masque):
    """Moindres carrés, moyenne de chaque nuit retirée : seuls les écarts entre mailles comptent."""
    P, Y = [], []
    for n, a in zip(nuits, A): o = masque & np.isfinite(n["m"]); x = X[:, o] * a; P.append((x - x.mean(1, keepdims=True)).T); Y.append(n["m"][o] - n["m"][o].mean())
    P, Y = np.vstack(P), np.hstack(Y); b = np.linalg.lstsq(P, Y, rcond=None)[0]; return b, float(((Y - P @ b) ** 2).mean())


def regle_un(M, nuits, meteo, sat, H, masque):
    """Sept coefficients de lieu ; pour Aqua, un huitième pour l'heure de passage."""
    borne = M["X"][:, masque].max(1); X = np.minimum(M["X"], borne[:, None, None]); essais = []
    for c in np.arange(-.30, .101, .05) if sat == "aqua" and len({n["date"][:4] for n in nuits}) > 1 else (0.,):
        c = round(float(c), 2); b, e = ajuste(X, nuits, [ampleur(meteo.loc[veille(n["date"], sat)], sat, n["date"], c, H) for n in nuits], masque); essais.append((e, c, b))
    e, c, b = min(essais, key=lambda r: r[0]); return {"coefficients": b, "heure": c, "borne": borne}


def motif(r, X): return np.tensordot(np.asarray(r["coefficients"]), np.minimum(X, np.asarray(r["borne"])[:, None, None]), 1)


def note(p, m, M, masque):
    o = masque & np.isfinite(m); u, c = o & M["ville"], o & M["campagne"]; return float(np.corrcoef(p[o], m[o])[0, 1]), float(p[u].mean() - p[c].mean() - m[u].mean() + m[c].mean()), float(np.corrcoef(M["mi"][o], m[o])[0, 1]), float(m[u].mean() - m[c].mean())


def bilan(S):
    S = np.array(S); return {"nuits": len(S), "correlation_mediane": round(float(np.median(S[:, 0])), 3), "correlation_part_minerale": round(float(np.median(S[:, 2])), 3), "erreur_moyenne_ecart_K": round(float(np.abs(S[:, 1]).mean()), 2), "biais_ecart_K": round(float(S[:, 1].mean()), 2), "erreur_si_ecart_fixe_K": round(float(np.abs(S[:, 3] - np.median(S[:, 3])).mean()), 2)}


def regle(*o):
    """Réglage de la carte de surface, puis contrôles : une période entière laissée de côté, puis des carrés de 5 km."""
    garde(o); M = mailles(); W = meteo_nuits(*postes()); N = nuits_vues(M); i, j = np.mgrid[:M["mi"].shape[0], :M["mi"].shape[1]]; carre = (i // 5) * 100 + j // 5; o = {}
    print("mailles permises", int(M["libre"].sum()), "sur", int(M["terre"].sum()), "; très minérales", int((M["libre"] & M["ville"]).sum()), "sur", int(M["ville"].sum()))
    for s, nu in N.items():
        H = {}
        for n in nu: H.setdefault(n["periode"][:4], []).append(n["heure"])
        H = {str(int(a) + .54): round(float(np.mean(h)), 2) for a, h in H.items()}; w = [W.loc[veille(n["date"], s)] for n in nu]; amp = lambda n, v, r: ampleur(v, s, n["date"], r["heure"], H); r = regle_un(M, nu, W, s, H, M["libre"]); par, blo = [], []; P = [np.full(M["mi"].shape, np.nan) for _ in nu]; det = {}
        for q in sorted({n["periode"] for n in nu}):
            a = regle_un(M, [n for n in nu if n["periode"] != q], W, s, H, M["libre"]); S = [note(motif(a, M["X"]) * amp(n, v, a), n["m"], M, M["libre"]) for n, v in zip(nu, w) if n["periode"] == q]; par += S; det[q] = bilan(S)
        for k in np.unique(carre[M["libre"]]):
            a = regle_un(M, nu, W, s, H, M["libre"] & (carre != k)); x = motif(a, M["X"])
            for p, n, v in zip(P, nu, w): p[carre == k] = (x * amp(n, v, a))[carre == k]
        blo = [note(p, n["m"], M, M["libre"]) for p, n in zip(P, nu)]; ref = float(motif(r, M["X"])[M["campagne"]].mean())
        o[s] = {"coefficients": dict(zip(NOMS, r["coefficients"].round(3).tolist())), "heure_par_h": r["heure"], "bornes": dict(zip(NOMS, r["borne"].round(3).tolist())), "zero_campagne": round(ref, 3), "heure_solaire_moyenne": H, "nuits": [n["date"] for n in nu], "periode_laissee_de_cote": bilan(par), "detail_periodes": det, "carres_5km_laisses_de_cote": bilan(blo)}
        print(s, json.dumps({k: v for k, v in o[s].items() if k != "nuits"}, ensure_ascii=False, indent=1))
    json.dump({"but": "Écart de température la nuit entre ville et campagne : réglages de app/scripts/chaleur_nuit.py", "ecrit": date.today().isoformat(), "surface": {"formule": f"écart (K) = écart jour-nuit de la campagne / {DTR0:.0f} x exp(heure x (heure de passage - {H0})) x (somme des coefficients x descripteurs - zéro campagne)", "rayon_m": RAYON, "mailles_permises": int(M["libre"].sum()), "mailles_tres_minerales_permises": int((M["libre"] & M["ville"]).sum()), "choix": "Descripteurs, rayon et ampleur choisis sur ces mêmes nuits vues, d'après la période laissée de côté : ces notes sont donc un peu flatteuses. Rayon de 500 m essayé : corrélation plus basse d'environ 0,01. Creux du relief (1, 2 et 3 km), herbe, cultures, distances séparées à la Loire et à l'Erdre : pas de gain net.", "regle_du_masque": "aucune maille MODIS qui touche, même d'un coin, un bloc de 1 km mis de côté", "lecture_des_coefficients": "À ne pas lire un par un. « mineral » (800 m) et « ville » (2,5 km) sont corrélés à 0,9 : le premier sort négatif, leur somme est positive. « eau » et « bord » se compensent aussi (corrélation 0,7). Les arbres sortent positifs parce que MODIS voit les cimes, plus chaudes la nuit que l'herbe : cela ne dit rien de l'air sous les arbres. Ces coefficients ne permettent pas de calculer « et si on plantait ici ? ».", **o}}, open(REG, "w"), ensure_ascii=False, indent=1)


def lit_reglage(): return json.load(open(REG))


def garde(o):
    """Le calcul est figé une fois C6 jugé."""
    if REG.exists() and "C6" in lit_reglage() and "--tout-refaire" not in o: sys.exit("C6 est déjà jugé avec ces réglages : ajouter --tout-refaire, et le dire.")


def carte(reg, s, X):
    r = reg["surface"][s]; return motif({"coefficients": list(r["coefficients"].values()), "borne": list(r["bornes"].values())}, X) - r["zero_campagne"]


def nuits(debut, fin):
    """Écrit nuit_<date>_<terra|aqua>.npy sans ouvrir une température MODIS : météo, sol et grille seulement."""
    reg = lit_reglage(); M = mailles(); W = meteo_nuits(*postes()); d = date.fromisoformat(debut); k = 0; P = {s: np.where(M["dans"], carte(reg, s, M["X"]), np.nan) for s in ("terra", "aqua")}
    while d <= date.fromisoformat(fin):
        j = d.isoformat()
        for s in P:
            a = ampleur(W.loc[veille(j, s)], s, j, reg["surface"][s]["heure_par_h"], reg["surface"][s]["heure_solaire_moyenne"]) if veille(j, s) in W.index else math.nan
            if math.isfinite(a): np.save(C / f"nuit_{j}_{s}.npy", (P[s] * a).astype("f4")); k += 1
            else: print("météo absente :", j, s)
        d += timedelta(1)
    print(k, "cartes écrites")


POSTES = {"44020001": (350962, 6682381, 26), "44120002": (334743, 6690065, 4), "44117002": (371150, 6680271, 35), "44110002": (359907, 6712480, 13), "44181001": (336855, 6667161, 4), "44188001": (346843, 6669178, 18)}   # Lambert 93 et altitude ; Le Pallet ramené de 340 m au bord du cadre
GRAND_BLOTTEREAU = {"fiche": (-1.514, 47.227667), "fichier": (-1.505667, 47.227667)}; NUIT = [22, 23, 0, 1, 2, 3, 4]


def force(T, B):
    """Force de la nuit F (K), équation de Theeuwes et coll. 2017 : (soleil x écart jour-nuit³ / vent)^(1/4). Moyennes sur 24 h, relevés de la campagne."""
    import pandas as pd
    h = pd.Timedelta(hours=1); c = T[list(CAMPAGNE)].median(axis=1); o = {}
    for j in sorted({t.normalize() for t in T.index}):
        q = lambda s, a, b, f: getattr(s.reindex(pd.date_range(j + a * h, j + b * h, freq="h")), f)()
        o[j] = (q(B.GLO, 1, 24, "mean") / .36 / 1200 * max(q(c, 8, 31, "max") - q(c, 8, 31, "min"), 0) ** 3 / max(q(B.FF, 8, 31, "mean"), .5)) ** .25
    return pd.Series(o)


def forme():
    """(2 - ciel visible - part de végétation) dans 500 m, d'après la même équation ; ciel visible tiré de la surface de murs (rue sans fin)."""
    q = {k: v.astype("f8") for k, v in np.load(C / "nuit_couches.npz").items()}; veg = cercle(q["arbres"] + q["herbe"] + q["cultures"], 500); hw = cercle(q["murs"], 500) / 2 / (1 - cercle(q["bati"], 500)); ciel = np.sqrt(hw ** 2 + 1) - hw; return 2 - ciel - veg, ciel, veg


def ou(x, y): return int((Y1 - y) // 100), int((x - X0) // 100)


def air(*o):
    """Passage de la surface à l'air, SANS le poste Nantes-Ville."""
    import pandas as pd
    garde(o); reg = lit_reglage(); V, _ = voisinage(); V = np.stack(list(V.values())); P = (carte(reg, "terra", V) + carte(reg, "aqua", V)) / 2; T, B = postes(); assert VILLE not in T.columns; Fo = force(T, B); U, ciel, veg = forme(); r5 = T[list(CAMPAGNE)].median(axis=1)
    n = T.index[T.index.hour.isin(NUIT) & T.index.month.isin([6, 7, 8])]; f = Fo.reindex((n - pd.Timedelta(hours=12)).normalize()).values.astype(float)
    # 1. essai avec les seuls postes : écart = a x surface + b x altitude
    A, Y, K = [], [], []
    for k, (x, y, z) in POSTES.items():
        i, j = ou(x, y); p = P[i, j] if 0 <= i < F[0] and 0 <= j < F[1] else 0.; e = (T[k] - r5).reindex(n).values; o = np.isfinite(e) & np.isfinite(f); A.append(np.c_[p * f[o], (z - 15) / 10 * f[o]]); Y.append(e[o]); K += [k] * int(o.sum())
    A, Y, K = np.vstack(A), np.hstack(Y), np.array(K); ajust = lambda o: np.linalg.lstsq(A[o], Y[o], rcond=None)[0]; tous = ajust(K == K); sans = {k: round(float(ajust(K != k)[0]), 3) for k in POSTES}
    # 2. échelle donnée par l'équation publiée, là où elle est valable (végétation 40 % ou moins, ciel 0,2 à 0,9), eau écartée
    q = np.load(C / "nuit_couches.npz"); d = (veg <= .4) & (ciel >= .2) & (ciel <= .9) & (cercle(q["eau"].astype("f8"), 500) < .1); beta = float((U[d] * P[d]).sum() / (P[d] ** 2).sum())
    # 3. de l'écart le plus fort de la nuit à la moyenne de 22 h à 4 h UTC : rapport mesuré entre Bouguenais et les quatre postes de campagne, nuits fortes
    e = T["44020001"] - T[[k for k in CAMPAGNE if k != "44020001"]].median(axis=1); L = []
    for j, v in Fo.items():
        w = e.reindex(pd.date_range(j + pd.Timedelta(hours=20), periods=11, freq="h"))
        if j.month in (6, 7, 8) and v >= np.nanquantile(Fo.dropna(), .67) and w.notna().all(): L.append((w.iloc[2:9].mean(), w.max()))
    L = np.array(L); prof = float(L[:, 0].mean() / L[:, 1].mean())
    reg["air"] = {"formule": "écart d'air le plus fort de la nuit (K) = beta x motif de surface (moyenne Terra et Aqua) x F ; moyenne de 22 h à 4 h UTC = ce maximum x profil", "F": "(soleil/1200 x écart jour-nuit³ / vent)^(1/4), moyennes sur 24 h, Theeuwes et coll. 2017 (doi 10.1002/joc.4717)", "beta": round(beta, 4), "beta_origine": "SUPPOSÉ par l'équation publiée, sur %d mailles de 100 m où elle est valable" % int(d.sum()), "profil": round(prof, 3), "profil_origine": "mesuré à Bouguenais, %d nuits fortes" % len(L), "profil_autre": round(float(np.polyfit(L[:, 1], L[:, 0], 1)[0]), 3), "profil_autre_origine": "pente de la moyenne sur le maximum, mêmes nuits : moins gonflée par le bruit d'une heure. Envisagée après avoir vu que la première règle donnait un écart moyen plus petit que celui, déjà connu, de Nantes-Ville : donnée à côté, elle ne compte pas pour C6.", "erreur_publiee_K": .91,
                  "essai_avec_les_seuls_postes": {"facteur_surface": round(float(tous[0]), 3), "facteur_altitude_par_10m": round(float(tous[1]), 3), "facteur_surface_sans_un_poste": sans, "verdict": "RATÉ : le facteur change de signe selon le poste retiré. Les six postes sont à la campagne ou à l'aéroport, ils ne disent rien d'un quartier dense."}, "F_moyen_ete": round(float(np.nanmean(f)), 2), "poste_ville_utilise": False, "position_principale_du_poste": "fiche"}
    for nom, (lo, la) in GRAND_BLOTTEREAU.items():
        x, y = transform("EPSG:4326", "EPSG:2154", [lo], [la]); i, j = ou(x[0], y[0]); reg["air"].setdefault("poste_ville", {})[nom] = {"x": round(x[0]), "y": round(y[0]), "motif_surface": round(float(P[i, j]), 3), "forme_equation": round(float(U[i, j]), 3), "vegetation": round(float(veg[i, j]), 2), "ciel": round(float(ciel[i, j]), 2)}
    json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1); print(json.dumps(reg["air"], ensure_ascii=False, indent=1)); print("dispersion équation / motif dans le domaine (écart type, K, F=5) :", round(float((U[d] - beta * P[d]).std() * 5), 2), "; place Royale : équation", round(float(U[ou(355198, 6689322)] * 5), 2), "motif", round(float(beta * P[ou(355198, 6689322)] * 5), 2))


def ecart_air(reg, motif_surface, F_): return reg["air"]["beta"] * motif_surface * F_


def juge_air():
    """Critère C6, une seule fois : l'air calculé au poste Nantes-Ville contre l'air mesuré, 22 h à 4 h UTC, juin à août 2020-2026."""
    import pandas as pd
    reg = lit_reglage()
    if "C6" in reg: sys.exit("C6 est déjà jugé : " + json.dumps(reg["C6"], ensure_ascii=False))
    T, B = postes(avec_ville=True); Fo = force(T, B); r5 = T[list(CAMPAGNE)].median(axis=1); d = (T[VILLE] - r5)[T.index.hour.isin(NUIT) & T.index.month.isin([6, 7, 8])]; f = Fo.reindex((d.index - pd.Timedelta(hours=12)).normalize()).values.astype(float); o = d.notna().values & np.isfinite(f); y, f = d.values[o], f[o]; A = reg["air"]; mae = lambda e: round(float(np.abs(e).mean()), 3); res = {}
    fort = f >= np.quantile(f, .67)
    for nom, p in A["poste_ville"].items():
        for regle_, g in (("premiere_regle", ecart_air(reg, p["motif_surface"], f) * A["profil"]), ("autre_profil", ecart_air(reg, p["motif_surface"], f) * A["profil_autre"]), ("equation_seule", p["forme_equation"] * f * A["profil"])): res[f"{nom}, {regle_}"] = {"ecart_moyen_absolu_K": mae(y - g), "biais_K": round(float((g - y).mean()), 2), "nuits_fortes_K": mae((y - g)[fort]), "correlation": round(float(np.corrcoef(g, y)[0, 1]), 3)}
    v = res["fiche, premiere_regle"]["ecart_moyen_absolu_K"]
    reg["C6"] = {"juge_le": date.today().isoformat(), "seuil_K": .7, "heures": int(len(y)), "verdict": "RÉUSSI" if v <= .7 else "RATÉ", "regle_qui_compte": "fiche, premiere_regle", "resultats": res, "ville_egale_campagne_K": mae(y), "ecart_fixe_K": mae(y - np.median(y)), "ecart_fixe_valeur": round(float(np.median(y)), 2), "ecart_fixe_note": "l'écart fixe est tiré des mesures de Nantes-Ville elles-mêmes : un rival qui connaît la réponse", "nuits_fortes": {"ville_egale_campagne_K": mae(y[fort]), "ecart_fixe_K": mae((y - np.median(y))[fort]), "ecart_mesure_moyen_K": round(float(y[fort].mean()), 2)}, "meilleur_possible_avec_F": {"facteur": round(float((y * f).sum() / (f * f).sum()), 3), "ecart_moyen_absolu_K": mae(y - f * (y * f).sum() / (f * f).sum()), "note": "réglé sur Nantes-Ville : pas une prévision, seulement la limite de cette forme de calcul"}, "deuxieme_passage": "Jugé une première fois à 0,706 K (RATÉ). Refait après une relecture : murs mitoyens retirés du calcul du ciel visible, et 2 mailles qui touchaient un bloc mis de côté sorties du réglage. Ces corrections ont été choisies pour leur justesse, pas pour la note ; seuil et règle inchangés.", "pas_aveugle": "L'écart moyen de Nantes-Ville (environ +1,5 °C en début de nuit) était déjà connu par la recherche des données."}
    json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1); print(json.dumps(reg["C6"], ensure_ascii=False, indent=1))


def page(j="2026-07-05", carre=(351200, 6685000, 360200, 6694000)):
    """Carte à 100 m de l'écart d'air, nuit du jour j au lendemain -> calcul/page_nuit.npz. Donne aussi C7 : l'écart le plus fort de la nuit dans la commune de Nantes."""
    import pandas as pd
    from rasterio.warp import transform_geom
    reg = lit_reglage(); A = reg["air"]; V, q = voisinage(); V = np.stack(list(V.values())); P = (carte(reg, "terra", V) + carte(reg, "aqua", V)) / 2; T, B = postes(avec_ville=True); F_ = float(force(T, B)[pd.Timestamp(j)]); fort = ecart_air(reg, P, F_)
    # fourchette à 80 % : erreur publiée de l'équation, désaccord équation / motif, dispersion constatée à Nantes-Ville
    n = T.index[T.index.hour.isin(NUIT) & T.index.month.isin([6, 7, 8])]; f = pd.Series(force(T, B).reindex((n - pd.Timedelta(hours=12)).normalize()).values, n).astype(float); r5 = T[list(CAMPAGNE)].median(axis=1); e = (T[VILLE] - r5).reindex(n); m = pd.DataFrame({"e": e - ecart_air(reg, A["poste_ville"]["fiche"]["motif_surface"], f) * A["profil"], "f": f, "n": (n - pd.Timedelta(hours=12)).normalize()}).groupby("n").mean(); m = m[m.f >= m.f.quantile(.67)].e.dropna()
    bas, haut = np.quantile(m, [.1, .9]); d = 1.28 * math.hypot(A["erreur_publiee_K"], .11 * F_); nantes = [t["geometry"] for t in json.load(open(R / "data/nm_communes.geojson"))["features"] if "Nantes" in [str(v) for v in t["properties"].values()]]; assert len(nantes) == 1
    g = nantes[0]; x = np.array(re.findall(r"-?[\d.]+", json.dumps(g["coordinates"]))[:2], float); g = g if x[0] > 1000 else transform_geom("EPSG:4326", "EPSG:2154", g); com = (rasterize([g], F, transform=G) == 1) & (q["eau"] < .5)
    i, k = int((Y1 - carre[3]) / 100), int((carre[0] - X0) / 100); u = (slice(i, i + round((carre[3] - carre[1]) / 100)), slice(k, k + round((carre[2] - carre[0]) / 100))); c = lambda a: a[u].astype("f4")
    np.savez_compressed(C / "page_nuit.npz", ecart_max=c(fort), ecart_max_bas=c(fort - d), ecart_max_haut=c(fort + d), ecart_moyen=c(fort * A["profil"]), ecart_moyen_bas=c(fort * A["profil"] + bas), ecart_moyen_haut=c(fort * A["profil"] + haut), eau=c(q["eau"]), emprise=np.array(carre), pas=100, nuit=j, unite="K au-dessus de la campagne, air, estimé, non mesuré dans le centre ; ligne 0 au nord, moyenne = 22 h à 4 h UTC (0 h à 6 h à Nantes) ; fourchette de la moyenne : 8 nuits fortes sur 10 au seul poste Nantes-Ville, sans garantie dans le centre")
    h = pd.date_range(pd.Timestamp(j) + pd.Timedelta(hours=20), periods=11, freq="h"); mes = (T[VILLE] - r5).reindex(h); a = np.where(com, fort, np.nan); w = float(np.nanmax(a)); y, x = np.unravel_index(np.nanargmax(a), a.shape)
    reg["C7"] = {"nuit": j, "F": round(F_, 2), "ecart_max_nantes_K": round(w, 2), "lieu_l93": [int(X0 + 100 * x + 50), int(Y1 - 100 * y - 50)], "ecart_max_99e_centile_K": round(float(np.nanquantile(a, .99)), 2), "ecart_max_mediane_nantes_K": round(float(np.nanmedian(a)), 2), "fourchette_80_K": round(d, 2), "bornes_du_critere_K": [2.5, 6], "verdict": "RÉUSSI" if 2.5 <= w <= 6 else "RATÉ", "poste_nantes_ville": {"mesure_heure_par_heure_20h_a_6h_UTC": mes.round(1).tolist(), "calcul_max": round(float(ecart_air(reg, A["poste_ville"]["fiche"]["motif_surface"], F_)), 2), "calcul_moyen": round(float(ecart_air(reg, A["poste_ville"]["fiche"]["motif_surface"], F_) * A["profil"]), 2), "mesure_moyen": round(float(mes.iloc[2:9].mean()), 2)}, "ecart_moyen_fourchette_80_K": [round(float(bas), 2), round(float(haut), 2)]}
    json.dump(reg, open(REG, "w"), ensure_ascii=False, indent=1); print(json.dumps(reg["C7"], ensure_ascii=False, indent=1)); z = np.load(C / "page_nuit.npz"); [print(k, z[k].shape, np.quantile(z[k], [0, .1, .5, .9, 1]).round(2)) for k in z.files if z[k].ndim == 2]


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
