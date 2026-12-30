"""Îlots de chaleur, l'estimation du jour : que donne la météo du moment, sans attendre un satellite ?

Critères, domaine et formes : tests/simulation/chaleur_direct.json, écrits le 30 décembre 2026 avant ce programme. Aucun nouveau réglage.
  jour   moyenne des quatre images Landsat du réglage + ce que le bilan de chaleur (chaleur_ville.py) ajoute ou retire selon la météo, pour chacune des sept natures de sol
  nuit   carte de fin de nuit x force de la nuit (écart jour-nuit à la campagne), comme chaleur_nuit.py
Météo mesurée : Bouguenais et quatre postes de campagne (Météo-France). Météo de la page : Open-Meteo, son passé gardé dans data/jumeau/atelier/direct/chaleur/meteo (petites réponses).

  .venv/bin/python -I app/scripts/chaleur_direct.py colonnes        les sept colonnes de sol, d'après les entrées du réglage (une fois)
  .venv/bin/python -I app/scripts/chaleur_direct.py choix           F1 ou F2, G1 ou G2, sur les dates du réglage seulement
  .venv/bin/python -I app/scripts/chaleur_direct.py juge_jour | juge_nuit   les critères, une seule fois ; écrit dans chaleur_direct.json
  .venv/bin/python -I app/scripts/chaleur_direct.py page            constats d'après et app/site/jumeau/simulation/chaleur_jour.json

Verdict du 30 décembre 2026 : la nuit réussit avec la météo connue, rate avec la prévision de la veille ; le jour à 13 h rate. La page n'estime donc que la dernière nuit terminée.
"""
import json, math, os, sys
os.environ.setdefault("NUMBA_NUM_THREADS", "2"); os.environ.setdefault("OMP_NUM_THREADS", "2"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "2"); os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "2")
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]; sys.dont_write_bytecode = True; sys.path[:0] = [str(R / "app/scripts"), str(R / "tests/simulation")]
import canicule_juge as juge
CRIT = R / "tests/simulation/chaleur_direct.json"; W = R / "data/jumeau/atelier/direct/chaleur"; M = W / "meteo"; J = json.load(open(CRIT)); REG, JUG = J["jour"]["reglage"], J["jour"]["jugement"]
PASSAGE, NH = 10 + 53 / 60, 85                     # UTC ; heures lues : de 72 h avant minuit à midi compris


# ------------------------------------------------------------------ la météo : [heure, (air, humidité, vent m/s, soleil W/m², pluie mm)], de J - 72 h à J + 12 h
def mesuree(j):
    import chaleur_ville as v, csv, gzip
    A = v.meteo(j)[0][:NH]; r = v.releves(); d = datetime.fromisoformat(j); H = [d + timedelta(hours=h) for h in range(-72, 13)]
    if all(t in r for t in H): p = [np.nan_to_num(r[t][6]) for t in H]
    else:                                           # 2018 : la pluie du jour seulement, posée à midi
        Q = {l["AAAAMMJJ"]: l["RR"] for l in csv.DictReader(gzip.open(R / "data/jumeau/brut/vent/Q_44_previous-1950-2024_RR-T-Vent.csv.gz", "rt"), delimiter=";") if l["NUM_POSTE"].strip() == "44020001" and l["AAAAMMJJ"][:4] == j[:4]}; p = [float(Q[t.strftime("%Y%m%d")]) if t.hour == 12 and t < d else 0. for t in H]
    return np.c_[A, p]


VAR = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "shortwave_radiation", "precipitation")
def lit(nom, var=VAR, suffixe=""):
    d = json.load(open(M / nom)); d = d if isinstance(d, list) else [d]; t = d[0]["hourly"]["time"]; return t, np.stack([np.array([q["hourly"][k + suffixe] for k in var], float).T for q in d])


def modele(j):
    t, a = lit(f"jour_{j}.json"); i = t.index(int(datetime.fromisoformat(j).replace(tzinfo=timezone.utc).timestamp())); return a[0][i - 72:i + 13]


# ------------------------------------------------------------------ le bilan de chaleur, une colonne par nature de sol (la même écriture que chaleur_ville.un_pas, au soleil partiel près)
def forcage(A, j, pas=300):
    """Comme chaleur_ville.forcages, mais pour n'importe quel tableau de météo."""
    import chaleur_ville as v
    d = datetime.fromisoformat(j); n = int(round((72 + PASSAGE) * 3600 / pas)); K = np.full(NH, np.nan); F = np.zeros((n, 7))
    for h in range(NH):
        s = np.mean([max(0, math.sin(v.astre(d + timedelta(hours=h - 72, minutes=-m))[0])) for m in range(5, 60, 10)]); K[h] = A[h, 3] / (1367 * s) if s > .08 else np.nan
    ok = np.isfinite(K); K = np.clip(np.interp(np.arange(NH), np.where(ok)[0], K[ok]), 0, .85)
    for i in range(n):
        h = (i + .5) * pas / 3600; T, U, V = (np.interp(h, np.arange(NH), A[:, c]) for c in range(3)); k = np.interp(h, np.arange(NH) - .5, K); s = max(0, math.sin(v.astre(d + timedelta(hours=h - 72))[0])); G = 1367 * k * s
        kd = 1 - .09 * k if k <= .22 else .9511 - .1604 * k + 4.388 * k ** 2 - 16.638 * k ** 3 + 12.336 * k ** 4 if k <= .8 else .165
        e = U / 100 * 6.112 * math.exp(17.62 * T / (243.12 + T)); w = 46.5 * e / (T + 273.15); eps = 1 - (1 + w) * math.exp(-math.sqrt(1.2 + 3 * w)); nua = min(1, max(0, 1 - k / .72)); eps = eps * (1 - .8 * nua) + .8 * nua
        q = (h % 24 - 5) * 2; F[i] = T, e, max(V, .5), G * (1 - kd), G * kd, eps * 5.67e-8 * (T + 273.15) ** 4, int(q) if 0 <= q < 32 else -1
    return F


def sept(A, j, Q, p, pas=300):
    """Température de surface des sept natures de sol à l'heure du satellite. Q : colonnes (clarté, feuillage, eau des feuilles, rugosité, ciel, part au soleil par demi-heure)."""
    F = forcage(A, j, pas); c = np.arange(7); moy = F[:, 0].mean(); eau = c == 3; t = np.where(eau, moy + 1, moy); t2 = np.where(eau, moy + 1, moy + 5); al, g, ea, L, sv = (np.array(Q[k]) for k in ("al", "fv", "ea", "lz", "sv")); S = np.array(Q["soleil"]); g = np.where(eau, 1, g); r2 = (~eau).astype(float); w = 2 * np.pi / 86400
    abri = np.where((c == 4) | (c == 2), 1, .4 + .6 * sv); kb = 2 * g + p[1] * (1 - g); I = np.select([c == 1, c == 2, c == 4], [1206., p[4], .35 * p[5]], p[5] * (1 - .4 * g)); C = np.where(eau, 4.18e6 * 1.5, I * 82.93)
    for ta, e, u, sd, sf, ciel, bit in F:
        s = S[int(bit)] if bit >= 0 else 0.; tk = t + 273.15; q = (1 - al) * (sd * s + sf * sv + .15 * (sd + sf) * (1 - sv)) + .96 * (sv * (ciel - 5.67e-8 * tk ** 4) + (1 - sv) * 5.67e-8 * .5 * ((ta + 273.15) ** 4 - tk ** 4)); dq = -.96 * 4 * 5.67e-8 * tk ** 3 * (.5 + .5 * sv)
        hc = np.where(eau, 4 + 2.5 * u, (.16 * u * 1.277 * abri / (L * (L + kb)) * 1200 + 1.52 * np.maximum(t - ta, 0) ** (1 / 3)) * p[0]); sec = 1 + max(0., 6.112 * math.exp(17.62 * ta / (243.12 + ta)) - e) / 15; rs = np.where(eau, 0, np.where(c == 4, p[3], p[2]) * sec * np.exp(-p[6] * ea))
        es = 6.112 * np.exp(17.62 * t / (243.12 + t)); k = np.where(es > e, g * hc / .66 / (1 + rs * hc / 1200), 0); le = k * (es - e); dl = k * es * 4283 / (243.12 + t) ** 2; f = q + hc * (ta - t) - le; df = dq - hc - dl; a = w * r2; t = t + pas * (f / C - a * (t - t2)) / (1 + pas * (a - df / C)); t2 = t2 + pas / 86400 * (t - t2) * r2
    return t


def colonnes(*dates):
    """Moyenne de chaque nature de sol sur la ville, aux quatre dates du réglage. Aucune température. Une date par lancement si on la nomme (1 Go de mémoire) ; sans argument : la moyenne des quatre."""
    import chaleur_ville as v
    K = ("al", "fv", "ea", "lz", "sv")
    for d in dates:
        assert d in REG; e = v.entrees(d); o = {k: [float(e[k][e["cl"] == c].mean(dtype="f8")) / (255 if k == "sv" else 1) for c in range(7)] for k in K}; o["soleil"] = [[float(((e["sol"][e["cl"] == c] >> np.uint32(b)) & 1).mean()) for c in range(7)] for b in range(32)]; (W / f"colonnes_{d}.json").write_text(json.dumps(o)); print(d, {k: np.round(o[k], 3).tolist() for k in K}, flush=True)
    if not dates: E = [json.load(open(W / f"colonnes_{d}.json")) for d in REG]; (W / "colonnes.json").write_text(json.dumps({k: np.round(np.mean([e[k] for e in E], 0), 4).tolist() for k in E[0]}))


class Jour:
    """Les trois formes de carte du jour, d'après les images du réglage « dates »."""
    def __init__(s, dates=REG):
        import chaleur_ville as v
        s.p = v.valeurs(); s.Q = json.load(open(W / "colonnes.json")); s.S = juge.sols(); s.f = np.stack([v.flou(x, s.p[8]) for x in s.S.astype("f8")]); s.m = {d: juge.landsat(d) for d in dates}; s.met = {d: mesuree(d) for d in dates}
        assez = lambda x: np.where(np.isfinite(x).sum(0) >= min(2, len(dates)), np.nanmean(x, 0), np.nan)
        with np.errstate(all="ignore"):
            import warnings; warnings.simplefilter("ignore"); m = np.stack(list(s.m.values())); tous = np.isfinite(m).all(0) & (s.S[3] < .05); niv = m[:, tous].mean(1); s.naive = assez(m - niv[:, None, None]) + niv.mean(); air = np.array([s.air(s.met[d]) for d in dates]); s.r1 = assez(m - air[:, None, None]); s.r2 = assez(np.stack([s.m[d] - s.sols(s.met[d], d) for d in dates]))
    air = staticmethod(lambda A: float(np.interp(72 + PASSAGE, np.arange(NH), A[:, 0])))
    def sols(s, A, j): return np.tensordot(sept(A, j, s.Q, s.p), s.f, 1)
    def cartes(s, A, j): return {"naive": s.naive, "F1": s.r1 + s.air(A), "F2": s.r2 + s.sols(A, j)}


def note(p, m, ok): n = juge.note(p, m, ok); n["total_K"] = round(math.hypot(n["ecart_centre_K"], n["biais_K"]), 2); return n


# ------------------------------------------------------------------ la nuit
def force_modele(t, a):
    """Force de la nuit d'après la page : une ligne par soir (date du matin qui suit), mêmes heures que chaleur_nuit.meteo_nuits. a : [poste, heure, (air, vent, nuages)]."""
    o = {}; c = np.median(a[:, :, 0], 0)
    for i in range(0, len(t) - 31, 24): d = datetime.fromtimestamp(t[i], timezone.utc).date(); o[(d + timedelta(1)).isoformat()] = {"dtr": c[i + 9:i + 20].max() - c[i + 21:i + 32].min(), "vent": a[0, i + 22:i + 29, 1].mean(), "nuages": a[0, i + 20:i + 29, 2].mean()}
    return o


def nuits_modele(veille=False):
    o = {}
    for f in sorted(M.glob("nuit_veille_*.json" if veille else "nuit_2*.json")): t, a = lit(f.name, ("temperature_2m", "wind_speed_10m", "cloud_cover"), "_previous_day1" if veille else ""); o.update(force_modele(t, a))
    return o


class Nuit:
    def __init__(s):
        import chaleur_nuit as n
        s.n, s.M, s.met = n, n.mailles(), n.meteo_nuits(*n.postes()); s.reg = n.lit_reglage()["surface"]["aqua"]; s.H = s.reg["heure_solaire_moyenne"]; s.vues = n.nuits_vues(s.M)["aqua"]
    def dtr(s, d): return float(s.met.loc[s.n.veille(d, "aqua")]["dtr"])
    def amp(s, d, dtr, c): return s.n.ampleur({"dtr": dtr}, "aqua", d, c, s.H)
    def centre(s, x, ok): return x - np.nanmean(x[s.M["campagne"] & ok])
    def cartes(s, N, c=None):
        """Naïve et G2 d'après les nuits N."""
        import warnings; warnings.simplefilter("ignore"); c = s.reg["heure_par_h"] if c is None else c; x = np.stack([s.centre(q["m"], np.isfinite(q["m"])) for q in N]); a = np.array([s.amp(q["date"], s.dtr(q["date"]), c) for q in N])[:, None, None]; v = np.isfinite(x); assez = v.sum(0) >= len(N) / 2; z = np.nan_to_num(x); w = v * a * a; return np.where(assez, np.nanmean(x, 0), np.nan), np.where(assez, (z * a).sum(0) / np.maximum(w.sum(0), 1e-9), np.nan)
    def note(s, p, m):
        """Ressemblance, erreur sur l'écart ville-campagne, erreur par carreau (les deux cartes centrées sur la campagne)."""
        o = s.M["terre"] & np.isfinite(m) & np.isfinite(p); u, c = o & s.M["ville"], o & s.M["campagne"]; mi = s.M["mi"]; e = (p - p[c].mean() - m + m[c].mean())[o]; return {"corr": float(np.corrcoef(p[o], m[o])[0, 1]), "mineral": float(np.corrcoef(mi[o], m[o])[0, 1]), "ecart": float(p[u].mean() - p[c].mean() - m[u].mean() + m[c].mean()), "rmse": float(np.sqrt((e ** 2).mean())), "carreaux": e}


def carreaux(L):
    """Ce que vaut UN carreau, toutes nuits mises ensemble : erreur moyenne en degrés, part des carreaux qui se trompent de plus de 0,5 et de 1 °C, erreur tenue neuf fois sur dix."""
    e = np.abs(np.concatenate([n["carreaux"] for n in L])); return {"nuits": len(L), "erreur_K": round(float(e.mean()), 2), "au_dela_de_0_5_pct": round(100 * float((e > .5).mean())), "au_dela_de_1_pct": round(100 * float((e > 1).mean())), "neuf_fois_sur_dix_K": round(float(np.quantile(e, .9)), 1)}


def resume(L): q = lambda k: np.array([r[k] for r in L]); return {"nuits": len(L), "ressemblance": round(float(np.median(q("corr"))), 3), "ressemblance_part_minerale": round(float(np.median(q("mineral"))), 3), "erreur_ecart_K": round(float(np.abs(q("ecart")).mean()), 3), "biais_ecart_K": round(float(q("ecart").mean()), 2), "erreur_par_carreau_K": round(float(np.median(q("rmse"))), 3)}


# ------------------------------------------------------------------ le choix des formes, sur le réglage
def choix():
    r = {"jour": {}, "nuit": {}}; T = {k: [] for k in ("naive", "F1", "F2")}
    for d in REG:
        x = Jour([q for q in REG if q != d]); m = juge.landsat(d); ok = (x.S[3] < .05) & ~juge.blocs(); n = {k: note(p, m, ok) for k, p in x.cartes(mesuree(d), d).items()}; r["jour"][d] = n; [T[k].append(n[k]["total_K"]) for k in T]; print(d, n, flush=True)
    r["jour"]["total_moyen_K"] = {k: round(float(np.mean(v)), 2) for k, v in T.items()}; r["jour"]["choisie"] = "F1" if r["jour"]["total_moyen_K"]["F1"] <= r["jour"]["total_moyen_K"]["F2"] else "F2"
    s = Nuit(); L = {"naive": [], "G1": [], "G2": []}
    for q in sorted({n["periode"] for n in s.vues}):
        N = [n for n in s.vues if n["periode"] != q]; a = s.n.regle_un(s.M, N, s.met, "aqua", s.H, s.M["libre"]); nv, g2 = s.cartes(N, a["heure"]); g1 = s.n.motif(a, s.M["X"])
        for n in s.vues:
            if n["periode"] == q: k = s.amp(n["date"], s.dtr(n["date"]), a["heure"]); [L[c].append(s.note(p, n["m"])) for c, p in (("naive", nv), ("G1", g1 * k), ("G2", g2 * k))]
    r["nuit"] = {k: resume(v) for k, v in L.items()}; rq = {k: round(float(np.sqrt(np.mean([n["rmse"] ** 2 for n in v]))), 3) for k, v in L.items()}; r["nuit"]["erreur_quadratique_K"] = rq; r["nuit"]["choisie"] = "G1" if rq["G1"] < rq["G2"] else "G2"
    J["choix_des_formes"] = {"fait_le": datetime.now().strftime("%Y-%m-%d %H h %M"), "sur": "dates et nuits du réglage, chacune (ou chaque période) prédite sans elle", **r}; CRIT.write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); print(json.dumps(r["jour"]["total_moyen_K"]), r["jour"]["choisie"], json.dumps(r["nuit"], indent=1))


# ------------------------------------------------------------------ le domaine
def clair(A, j):
    """Soleil reçu de minuit à 11 h UTC, en part de celui d'un ciel clair (Haurwitz 1945, comme chaleur_sol.py)."""
    import chaleur_ville as v
    d = datetime.fromisoformat(j); s = lambda t: max(0, math.sin(v.astre(t)[0])); c = [np.mean([1098 * q * math.exp(-.057 / q) if (q := s(d + timedelta(hours=h, minutes=-m))) > .02 else 0 for m in range(5, 60, 10)]) for h in range(1, 12)]; return float(A[73:84, 3].sum() / sum(c))


def traits(A, j): return {"clair": round(clair(A, j), 3), "air": round(float(A[83, 0]), 1), "vent": round(float(A[83, 2]), 1), "pluie": round(float(A[1:73, 4].sum()), 1)}


def plages():
    T = [traits(mesuree(d), d) for d in REG + JUG]; return {k: [min(t[k] for t in T), max(t[k] for t in T)] for k in ("air", "vent", "pluie")}


def accepte(t, j, P): return "06-01" <= j[5:] <= "08-31" and t["clair"] >= .85 and P["air"][0] - 1 <= t["air"] <= P["air"][1] + 1 and P["vent"][0] - 1 <= t["vent"] <= P["vent"][1] + 1 and P["pluie"][0] - 1 <= t["pluie"] <= P["pluie"][1] + 1


# ------------------------------------------------------------------ le jugement : une seule fois
def inscrit(cle, r): J[cle] = {"juge_le": datetime.now().strftime("%Y-%m-%d %H h %M"), **r}; CRIT.write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); print(json.dumps(J[cle], ensure_ascii=False, indent=1))


def d1(n): return n["rang"] >= .70 and n["ecart_centre_K"] <= 1.5 and abs(n["biais_K"]) <= 3
def d2(T, c): return bool(np.mean(T["naive"]) - np.mean(T[c]) >= .5 and sum(a < b for a, b in zip(T[c], T["naive"])) >= 4)


def juge_jour():
    assert "resultat_jour" not in J, "déjà jugé"; c = J["choix_des_formes"]["jour"]["choisie"]; x = Jour(); ok = (x.S[3] < .05) & juge.blocs(); P = plages(); r = {"forme_jugee": c, "plages_du_domaine": P}; m = {d: juge.landsat(d) for d in JUG}; T = {}
    for nom, met in (("meteo_mesuree", mesuree), ("meteo_open_meteo", modele)):
        A = {d: met(d) for d in JUG}; o = {d: {**{k: note(p, m[d], ok) for k, p in x.cartes(A[d], d).items()}, "traits": (t := traits(A[d], d)), "acceptee": accepte(t, d, P)} for d in JUG}; T[nom] = {k: [o[d][k]["total_K"] for d in JUG] for k in ("naive", "F1", "F2")}; r[nom] = {"dates": o, "total_moyen_K": {k: round(float(np.mean(v)), 2) for k, v in T[nom].items()}, "seuils_de_C2_tenus": {d: bool(d1(o[d][c])) for d in JUG}, "D2": d2(T[nom], c)}
        if nom == "meteo_mesuree": faux = [note(x.cartes(A[JUG[(i + k) % 5]], JUG[(i + k) % 5])[c], m[d], ok)["total_K"] for k in range(1, 5) for i, d in enumerate(JUG)]; r["temoin_meteo_d_un_autre_jour_total_moyen_K"] = round(float(np.mean(faux)), 2); r["D4"] = float(np.mean(faux)) > float(np.mean(T[nom][c]))
    a, b = r["meteo_mesuree"], r["meteo_open_meteo"]; r["D1"] = all(a["seuils_de_C2_tenus"].values()); r["D2"] = a["D2"]; r["D3"] = all(b["seuils_de_C2_tenus"].values()) and b["D2"] and sum(v["acceptee"] for v in b["dates"].values()) >= 4
    r["image_du_2026_07_05_recopiee_total_K"] = {d: note(x.m["2026-07-05"], m[d], ok)["total_K"] for d in JUG}
    import chaleur_ville as ville
    terre = (x.S[3] < .05) & np.isfinite(x.r2)                                  # D5 : ce que l'erreur de la prévision change à la carte
    niveau = lambda A, d: (lambda q: q[terre])(x.cartes(A, d)[c]); L = {"aujourd_hui": [], "demain": []}
    for y in (2024, 2025, 2026):
        t, a_ = lit(f"ete_{y}.json"); tv, v_ = lit(f"ete_veille_{y}.json", VAR, "_previous_day1"); assert t == tv; a_, v_ = a_[0], v_[0]
        for i in range(96, len(t), 24):
            d = datetime.fromtimestamp(t[i], timezone.utc).date().isoformat(); A = a_[i - 72:i + 13]; V = np.vstack([a_[i - 72:i - 24], v_[i - 24:i + 13]])
            try: Me = mesuree(d); assert all(datetime.fromisoformat(d) + timedelta(hours=h) in ville.releves() for h in range(-72, 13))
            except (AssertionError, KeyError): continue                                                  # un relevé manque à Bouguenais : journée laissée
            for k, X in (("aujourd_hui", A), ("demain", V)):
                if accepte(traits(X, d), d, P): e = niveau(X, d) - niveau(Me, d); L[k].append((float(np.abs(e).mean()), float(e.mean()), accepte(traits(Me, d), d, P), d))
    r["D5"] = {}
    for k, l in L.items(): e = np.array([q[0] for q in l]); vrai = float(np.mean([q[2] for q in l])); r["D5"][k] = {"journees": len(l), "ecart_moyen_K": round(float(e.mean()), 2), "neuf_sur_dix_K": round(float(np.quantile(e, .9)), 2), "biais_K": round(float(np.mean([q[1] for q in l])), 2), "aussi_acceptees_avec_la_mesure": round(vrai, 2), "reussi": bool(e.mean() <= 1 and np.quantile(e, .9) <= 2.5 and vrai >= .8)}
    r["carte_du_jour"] = bool(r["D1"] and r["D2"] and r["D3"] and r["D4"] and r["D5"]["aujourd_hui"]["reussi"]); r["carte_de_demain"] = bool(r["carte_du_jour"] and r["D5"]["demain"]["reussi"]); inscrit("resultat_jour", r)


def nuits_jugees(s):
    """Les 52 nuits du juge : {date, m}."""
    from rasterio.transform import Affine
    B = juge.nuit("scelle")["aqua"]; B.pop("bilan"); L = []
    for f in sorted((juge.D / "scelle").glob("modis_*.npz")):
        z = np.load(f)
        for d in sorted(B):
            if f"{d}_aqua_LST_Night_1km" in z.files: a = z[f"{d}_aqua_LST_Night_1km"]; ok = (a > 0) & ((z[f"{d}_aqua_QC_Night"] & 3) <= 1); L.append({"date": d, "m": np.where(ok, a * .02 - 273.15, np.nan)})
    assert len(L) == 52; return L


def juge_nuit():
    assert "resultat_nuit" not in J, "déjà jugé"; s = Nuit(); g = J["choix_des_formes"]["nuit"]["choisie"]; naive, g2 = s.cartes(s.vues); forme = g2 if g == "G2" else s.n.carte({"surface": {"aqua": s.reg}}, "aqua", s.M["X"]); L = nuits_jugees(s); h = s.reg["heure_par_h"]; hf, pv = nuits_modele(), nuits_modele(True); r = {"forme_jugee": g}
    def passe(dtr, N): return resume([s.note(forme * s.amp(n["date"], dtr(n["date"]), h), n["m"]) for n in N])
    e1 = lambda q: q["ressemblance"] >= .65 and q["ressemblance"] > q["ressemblance_part_minerale"] and q["erreur_ecart_K"] <= .5; nv = resume([s.note(naive, n["m"]) for n in L]); e2 = lambda q, n: q["erreur_ecart_K"] < n["erreur_ecart_K"] and q["erreur_par_carreau_K"] <= n["erreur_par_carreau_K"]
    r["naive"] = nv; r["meteo_mesuree"] = a = passe(s.dtr, L); r["meteo_open_meteo"] = b = passe(lambda d: hf[d]["dtr"], L); r["E1"], r["E2"], r["E3"] = bool(e1(a)), bool(e2(a, nv)), bool(e1(b) and e2(b, nv))
    q = np.full(forme.shape, np.nan); q[5:, 5:] = forme[:-5, :-5]; dec = resume([s.note(q, n["m"]) for n in L if np.isfinite(q[s.M["ville"] & np.isfinite(n["m"])]).any()])["ressemblance"]; X = [n["date"] for n in L]; D = np.array([s.dtr(d) for d in X]); rng = np.random.default_rng(1); N1 = [s.note(forme, n["m"]) for n in L]; ref = [x["ecart"] for x in N1]
    ec = np.array([float(np.nanmean(forme[s.M["terre"] & s.M["ville"] & np.isfinite(n["m"])]) - np.nanmean(forme[s.M["campagne"] & np.isfinite(n["m"])])) for n in L]); mes = ec - np.array(ref); faux = [np.abs(ec * np.array([s.amp(d, v, h) for d, v in zip(X, rng.permutation(D))]) - mes).mean() for _ in range(200)]; r["temoins"] = {"decalee_5km_ressemblance": dec, "forces_melangees_erreur_ecart_K": round(float(np.mean(faux)), 3)}; r["E4"] = bool(dec < .65 and np.mean(faux) > a["erreur_ecart_K"])
    V = [n for n in L if n["date"] in pv and np.isfinite(pv[n["date"]]["dtr"])]; r["la_veille"] = {**(v := passe(lambda d: pv[d]["dtr"], V)), "naive_memes_nuits": resume([s.note(naive, n["m"]) for n in V])}; r["E5"] = bool(e1(v)) if len(V) >= 20 else None
    T = [hf[n["date"]] for n in s.vues + L]; r["plages_du_domaine"] = {"dtr": [round(float(f([t["dtr"] for t in T])), 1) for f in (min, max)], "vent": [round(float(f([t["vent"] for t in T])), 1) for f in (min, max)], "nuages_max": round(float(np.quantile([t["nuages"] for t in T], .9)))}; r["ecart_jour_nuit_open_meteo_moins_mesure_K"] = {"moyen": round(float(np.mean([hf[d]["dtr"] - s.dtr(d) for d in X])), 2), "absolu": round(float(np.mean([abs(hf[d]["dtr"] - s.dtr(d)) for d in X])), 2)}
    r["carte_de_la_nuit"] = bool(r["E1"] and r["E2"] and r["E3"] and r["E4"]); inscrit("resultat_nuit", r)


# ------------------------------------------------------------------ constats ajoutés après le jugement, et le fichier de la page
SORTIE = R / "app/site/jumeau/simulation/chaleur_jour.json"


def page():
    """Écrit les constats faits après le jugement (ils n'y changent rien) et chaleur_jour.json : la carte moyenne des nuits du réglage, à multiplier par la force de la nuit."""
    par_mois = lambda N: {m: sum(n["date"][:7] == m for n in N) for m in sorted({n["date"][:7] for n in N})}; s = Nuit(); _, g2 = s.cartes(s.vues); r, q = J["resultat_nuit"], J["resultat_jour"]; assert r["forme_jugee"] == "G2" and r["carte_de_la_nuit"] and not q["carte_du_jour"]; h = s.reg["heure_par_h"]; hf = nuits_modele(); D = r["plages_du_domaine"]; L = nuits_jugees(s)
    ok = lambda t: D["dtr"][0] <= t["dtr"] <= D["dtr"][1] and D["vent"][0] <= t["vent"] <= D["vent"][1] and t["nuages"] <= D["nuages_max"]; N = [(s.note(g2 * s.amp(n["date"], hf[n["date"]]["dtr"], h), n["m"]), ok(hf[n["date"]])) for n in L]; e = [abs(n["ecart"]) for n, _ in N]
    J["constats_apres"] = {"nuits_au_dela_de_0_5": int(sum(v > .5 for v in e)), "pire_nuit_K": round(max(e), 1), "nuits_du_jugement_acceptees_par_le_domaine": int(sum(k for _, k in N)), "notes_sur_celles_ci": resume([n for n, k in N if k]), "un_carreau_sur_celles_ci": carreaux([n for n, k in N if k]), "nuits_par_mois": {"jugement": par_mois(L), "reglage": par_mois(s.vues)}, "nuits_de_juin_a_aout_acceptees": [int(sum(ok(t) for d, t in hf.items() if "06-01" <= d[5:] <= "08-31")), sum("06-01" <= d[5:] <= "08-31" for d in hf)], "note": "calculés après le jugement, pour informer ; ils ne changent aucun verdict"}
    ici = json.load(open(R / "app/site/jumeau/simulation/chaleur.json"))["nuit"]; vide = np.array([m is None and c is None for m, c in zip(ici["mesure"], ici["calcul"])]); assert g2.size == vide.size == ici["lignes"] * ici["colonnes"]; g = np.where(vide, np.nan, g2.ravel()); an = max(s.H, key=float); f = math.exp(h * (s.H[an] - s.n.H0["aqua"])); ville = (s.M["ville"] & np.isfinite(g2)).ravel() & ~vide
    a, k, b, c = J["constats_apres"], J["constats_apres"]["un_carreau_sur_celles_ci"], q["meteo_mesuree"]["dates"], q["D5"]["aujourd_hui"]; v2 = lambda x: f"{x:.2f}".replace(".", ","); v1 = lambda x: f"{x:.1f}".replace(".", ","); w = r["meteo_open_meteo"]; pire = max(b, key=lambda d: b[d]["F1"]["ecart_centre_K"])
    d = {"ecrit_le": datetime.now().strftime("%Y-%m-%d"), "quoi": "estimation de la nuit dernière : écart de surface avec la campagne (°C) = motif x force ; force = écart jour-nuit de la campagne / 16 x heure", "motif": [None if not np.isfinite(x) else round(float(x), 2) + 0. for x in g], "ecart": round(float(g[ville].mean()), 3), "diviseur": s.n.DTR0, "heure": round(f, 4), "heure_du_satellite": round((s.H[an] + 1.55 / 15 + 2) % 24, 1),
         "points": [[47.206, -1.564], [47.15, -1.609], [47.425, -1.514], [47.142, -1.337], [47.21, -1.829], [47.006, -1.783]], "points_note": "Nantes pour le temps du moment, puis cinq postes de campagne : Bouguenais (vent et nuages), Nort-sur-Erdre, Le Pallet, Le Pellerin, Saint-Même", "saison": ["06-01", "08-31"], "plages": D,
         "note": {"nuits": w["nuits"], "ressemblance": w["ressemblance"], "erreur": w["erreur_ecart_K"], "permis": .5, "naive": r["naive"]["erreur_ecart_K"], "au_dela": a["nuits_au_dela_de_0_5"], "pire": a["pire_nuit_K"], "veille": r["la_veille"]["erreur_ecart_K"], "carreau": {"nuits": k["nuits"], "erreur": k["erreur_K"], "plus_de_1": k["au_dela_de_1_pct"], "neuf_sur_dix": k["neuf_fois_sur_dix_K"]}}, "jour": {"pire_date": pire, "pire_ecart": b[pire]["F1"]["ecart_centre_K"], "permis": 1.5, "journees": c["journees"], "faux_clairs": round(100 * (1 - c["aussi_acceptees_avec_la_mesure"]))},
         "controles": [
             {"nom": "Estimation de la nuit dernière, d'après la météo", "regle": "ressemblance : 0,65 au moins ; écart entre ville et campagne à 0,5 °C près ; faire mieux que la même carte toutes les nuits", "verdict": "réussi", "resultat": f"52 nuits : ressemblance {v2(w['ressemblance'])}, erreur {v2(w['erreur_ecart_K'])} °C, contre {v2(r['naive']['erreur_ecart_K'])} pour la même carte toutes les nuits. {a['nuits_au_dela_de_0_5']} nuits dépassent 0,5 °C, la pire atteint {v1(a['pire_nuit_K'])} °C. Avec la météo d'une autre nuit, l'erreur monte à {v2(r['temoins']['forces_melangees_erreur_ecart_K'])} °C"},
             {"nom": "Estimation de la nuit dernière, un carreau à la fois", "regle": "aucune n'avait été écrite pour un carreau seul", "verdict": "constat", "resultat": f"sur les {k['nuits']} nuits où la page aurait montré la carte, un carreau se trompe de {v1(k['erreur_K'])} °C en moyenne ; {k['au_dela_de_0_5_pct']} % des carreaux dépassent 0,5 °C, {k['au_dela_de_1_pct']} % dépassent 1 °C, et un sur dix dépasse {v1(k['neuf_fois_sur_dix_K'])} °C"},
             {"nom": "La nuit prochaine, annoncée la veille", "regle": "0,5 °C d'erreur au plus sur l'écart entre ville et campagne", "verdict": "raté", "resultat": f"{v2(r['la_veille']['erreur_ecart_K'])} °C, avec la prévision météo de la veille"},
             {"nom": "Estimation du jour à 13 h, contre Landsat", "regle": "à chaque date, 1,5 °C d'écart au plus, sans le décalage moyen", "verdict": "raté", "resultat": f"quatre dates sur cinq ; {v2(b[pire]['F1']['ecart_centre_K'])} °C le 11 août 2022"},
             {"nom": "Estimation du jour à 13 h, la météo annoncée", "regle": "8 journées annoncées claires sur 10 doivent convenir aussi d'après la météo mesurée", "verdict": "raté", "resultat": f"{round(100 * c['aussi_acceptees_avec_la_mesure'])} % des {c['journees']} journées, étés 2024 à 2026"}]}
    assert pire == "2022-08-11"; SORTIE.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"))); CRIT.write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); print(json.dumps(J["constats_apres"], ensure_ascii=False)); print({k: v for k, v in d.items() if k != "motif"}, SORTIE.stat().st_size, "octets,", sum(x is not None for x in d["motif"]), "carreaux")


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
