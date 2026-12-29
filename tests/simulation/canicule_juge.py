"""Le juge des îlots de chaleur : critères C2 à C5 et témoins C9 de canicule.json. Écrit et enregistré avant que les cartes calculées existent.

  .venv/bin/python -I tests/simulation/canicule_juge.py jour vu          dates déjà vues, blocs de réglage : pour construire, ne prouve rien
  .venv/bin/python -I tests/simulation/canicule_juge.py jour scelle      dates ET blocs mis de côté : une seule fois, calcul figé et enregistré
  .venv/bin/python -I tests/simulation/canicule_juge.py nuit vu|scelle

Cartes attendues dans data/jumeau/canicule/calcul/ :
  jour_<date>.npy, temoin_sols_<date>.npy, temoin_soleil_<date>.npy   °C, 180 lignes x 140 colonnes, mailles de 100 m, coin nord-ouest (349000, 6699000), NaN si non calculé
  nuit_<date>_<terra|aqua>.npy                                        écart en K à la campagne, sur la grille MODIS du fichier (35 x 48)
Choix fixés ici : maille gardée si elle a moins de 5 % d'eau et plus de 95 % de points clairs ; minéral = revêtu + bâti d'après CoSIA ;
la nuit, quartier minéral = 60 % ou plus, campagne = 10 % ou moins, sans eau (moins de 10 %) ; pixel MODIS gardé si sa note de qualité est 0 ou 1.
Le rival C3 : régression sur les parts de sol, apprise sur les dates vues et les blocs de réglage, moyenne de chaque date retirée.
"""
import json, sys
from pathlib import Path
import numpy as np
from rasterio.transform import Affine, from_origin
from rasterio.warp import reproject, Resampling
from scipy.stats import spearmanr
R = Path(__file__).resolve().parents[2]; D = R / "data/jumeau/canicule"; C = D / "calcul"; J = json.load(open(R / "tests/simulation/canicule.json")); G = from_origin(349000, 6699000, 100, 100); F = (180, 140)
VUES, SCELLEES = J["deja_vu"]["landsat"], J["mis_de_cote"]["landsat"]


def moyenne(x, t, crs, g=G, f=F, gcrs="EPSG:2154"):
    o = np.full(f, np.nan, "f4"); reproject(x.astype("f4"), o, src_transform=t, src_crs=crs, src_nodata=np.nan, dst_transform=g, dst_crs=gcrs, dst_nodata=np.nan, resampling=Resampling.average); return o


def sols(g=G, f=F, gcrs="EPSG:2154"):
    """Parts : 0 sol nu, 1 revêtu, 2 bâti, 3 eau, 4 arbres, 5 herbe, 6 cultures."""
    b = json.load(open(R / "data/nm/meta.json"))["bbox_l93"]; a = np.load(R / "data/nm/cosia_4m.npy", mmap_mode="r"); t = from_origin(b[0], b[3], 4, 4); return np.stack([moyenne(np.asarray(a) == k, t, "EPSG:2154", g, f, gcrs) for k in range(7)])


def landsat(d):
    z = np.load(D / ("vu" if d in VUES else "scelle") / f"landsat_{d}.npz"); c = str(z["crs"]); ok = (z["lwir11"] > 0) & ((z["qa_pixel"] & 0b111111) == 0); t = np.where(ok, z["lwir11"] * .00341802 + 149 - 273.15, np.nan); a = Affine(*z["lwir11_t"])
    m = moyenne(t, a, c); m[moyenne(ok, a, c) < .95] = np.nan; return m


def blocs():
    y, x = np.mgrid[:F[0], :F[1]]; k = set(J["mis_de_cote"]["blocs_1km"]["liste"]); return np.array([[f"{349 + j // 10}_{6698 - i // 10}" in k for j in range(F[1])] for i in range(F[0])])


def note(p, m, ok):
    ok = ok & np.isfinite(p) & np.isfinite(m); p, m = p[ok], m[ok]; e = p - m; return {"mailles": int(ok.sum()), "rang": round(float(spearmanr(p, m)[0]), 3), "ecart_centre_K": round(float(e.std()), 2), "biais_K": round(float(e.mean()), 2)}


def c2(n): return n["rang"] >= .70 and n["ecart_centre_K"] <= 1.5 and abs(n["biais_K"]) <= 3


def jour(quoi):
    S = sols(); cote = blocs(); terre = S[3] < .05; ici = terre & (cote if quoi == "scelle" else ~cote); X = np.c_[S.reshape(7, -1).T, np.ones(F[0] * F[1])]; A, Y = [], []
    vues = {d: landsat(d) for d in VUES}
    for m in vues.values(): k = (terre & ~cote & np.isfinite(m) & np.isfinite(S).all(0)).ravel(); A.append(X[k]); Y.append(m.ravel()[k] - m.ravel()[k].mean())
    w = np.linalg.lstsq(np.vstack(A), np.hstack(Y), rcond=None)[0]; rival = (X @ w).reshape(F); ref = vues["2026-07-05"]; bilan = {}
    for d in SCELLEES if quoi == "scelle" else VUES:
        m = landsat(d) if quoi == "scelle" else vues[d]; f = C / f"jour_{d}.npy"; r = {"rival_sols": note(rival, m, ici), "autre_date_2026_07_05": note(ref, m, ici)}
        if f.exists():
            p = np.load(f); assert p.shape == F; ici_ = ici & np.isfinite(p); r["rival_sols"] = note(rival, m, ici_); r["calcul"] = note(p, m, ici_); r["C2"] = c2(r["calcul"]); r["C3"] = r["calcul"]["ecart_centre_K"] <= r["rival_sols"]["ecart_centre_K"] and r["calcul"]["rang"] >= r["rival_sols"]["rang"]
            q = np.full(F, np.nan); q[5:, 5:] = p[:-5, :-5]; r["temoin_decale_500m"] = note(q, m, ici_)
            for t in ("sols", "soleil"):
                if (C / f"temoin_{t}_{d}.npy").exists(): r["temoin_" + t] = note(np.load(C / f"temoin_{t}_{d}.npy"), m, ici_)
            r["temoins_qui_passent"] = [k for k in r if k.startswith("temoin_") and c2(r[k])]; bloc = cote if quoi == "scelle" else ~cote; g = {"eau": S[3], "arbres": S[4], "herbe": S[5], "mineral": S[1] + S[2]}; q = {k: [round(float(np.nanmedian(v[bloc & (s > .7) & np.isfinite(p) & np.isfinite(m)])), 1) for v in (p, m)] + [int((bloc & (s > .7) & np.isfinite(p) & np.isfinite(m)).sum())] for k, s in g.items()}
            o = [q[k][0] for k in g]; r["C4_medianes_calcul_mesure"] = q; r["C4"] = bool(o == sorted(o) and abs((q["mineral"][0] - q["arbres"][0]) - (q["mineral"][1] - q["arbres"][1])) <= 2.5)
        bilan[d] = r
    return bilan


def nuit(quoi):
    bilan = {"terra": {}, "aqua": {}}
    for f in sorted((D / ("scelle" if quoi == "scelle" else "vu")).glob("modis_*.npz")):
        z = np.load(f); crs, t = str(z["crs"]), Affine(*z["t"])
        for k in sorted(z.files):
            if not k.endswith("_LST_Night_1km"): continue
            d, sat = k.split("_")[:2]; a = z[k]; ok = (a > 0) & ((z[f"{d}_{sat}_QC_Night"] & 3) <= 1); S = sols(t, a.shape, crs) if "S" not in dir(nuit) or nuit.S.shape[1:] != a.shape else nuit.S; nuit.S = S; dans = np.isfinite(S).all(0); terre = dans & (S[3] < .10); mi = S[1] + S[2]; vu = float(ok[dans].mean())
            if vu < .6: continue
            m = np.where(ok, a * .02 - 273.15, np.nan); ur, ca = terre & (mi >= .6) & ok, terre & (mi <= .10) & ok; r = {"vu": round(vu, 2), "heure_solaire": round(float(np.median(z[f"{d}_{sat}_Night_view_time"][ok]) / 10), 1), "mineraux": int(ur.sum()), "campagne": int(ca.sum()), "ecart_mesure_K": round(float(m[ur].mean() - m[ca].mean()), 2), "rang_part_minerale": note(mi, m, terre)["rang"], "corr_part_minerale": round(float(np.corrcoef(mi[terre & ok], m[terre & ok])[0, 1]), 3)}
            c = C / f"nuit_{d}_{sat}.npy"
            if c.exists(): p = np.load(c); assert p.shape == a.shape; g = terre & ok & np.isfinite(p); r["corr"] = round(float(np.corrcoef(p[g], m[g])[0, 1]), 3); r["ecart_calcul_K"] = round(float(p[ur & g].mean() - p[ca & g].mean()), 2); q = np.full(p.shape, np.nan); q[5:, 5:] = p[:-5, :-5]; g = g & np.isfinite(q); r["corr_temoin_5km"] = round(float(np.corrcoef(q[g], m[g])[0, 1]), 3)
            bilan[sat][d] = r
    for s, l in bilan.items():
        v = [r for r in l.values() if "corr" in r]
        if v: md = lambda k: round(float(np.median([r[k] for r in v])), 3); e = [abs(r["ecart_calcul_K"] - r["ecart_mesure_K"]) for r in v]; l["bilan"] = {"nuits": len(v), "corr": md("corr"), "corr_part_minerale": md("corr_part_minerale"), "corr_temoin_5km": md("corr_temoin_5km"), "ecart_moyen_K": round(float(np.mean(e)), 2), "C5": md("corr") >= .65 and md("corr") > md("corr_part_minerale") and float(np.mean(e)) <= .5, "temoin_passe": md("corr_temoin_5km") >= .65}
        elif l: l["bilan"] = {"nuits": len(l), "corr_part_minerale": round(float(np.median([r["corr_part_minerale"] for r in l.values()])), 3)}
    return bilan


if __name__ == "__main__":
    f, quoi = sys.argv[1:3]
    if quoi == "scelle" and "--ouvrir" not in sys.argv: sys.exit("Les dates scellées ne s'ouvrent qu'une fois, calcul figé et enregistré : ajouter --ouvrir.")
    b = {"jour": jour, "nuit": nuit}[f](quoi); print(json.dumps(b, ensure_ascii=False, indent=1, default=bool))
