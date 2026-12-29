"""L'eau trouble de la Loire devant les prises d'eau de Nantes : les analyses depuis 2016, le débit depuis 1900, et une probabilité à la Roche.

    .venv/bin/python -I app/scripts/jumeau_bouchon.py controler   les critères B0 à B8, à l'écran seulement
    .venv/bin/python -I app/scripts/jumeau_bouchon.py prevoir     tests/simulation/bouchon_previsions_2026.json : réglages et prévisions figés ; un fichier déjà là n'est jamais récrit, seulement comparé
    .venv/bin/python -I app/scripts/jumeau_bouchon.py ecrire      app/site/jumeau/simulation/bouchon.json, et la clé « resultats » de tests/simulation/bouchon.json
    .venv/bin/python -I app/scripts/jumeau_bouchon.py juger       B8, quand les analyses de 2026 seront dans data/jumeau/bouchon/ ; une seule fois : le jugement est gardé dans tests/simulation/bouchon.json et la commande refuse de le refaire

Trois choses à ne pas mélanger
  mesuré    les analyses d'eau brute (contrôle sanitaire, Hub'Eau) et le débit à Montjean-sur-Loire (déduit de la hauteur d'eau).
  calculé   la probabilité de 100 mg/L ou plus à la Roche, et la force de marée.
  supposé   que l'eau trouble des basses eaux vient du bouchon vaseux : une analyse ne dit pas d'où vient la vase.
L'eau brute de la rivière n'est pas l'eau du robinet.

Le calcul : régression logistique, probabilité = 1 / (1 + exp(-(c + a ln(Q15) + b F))).
  Q15   débit moyen des 15 derniers jours, jour même compris, en m3/s
  F     force de marée relative : demi-amplitude à midi, heure universelle, des quatre ondes d'une demi-journée (M2, S2, N2, K2) mesurées au pont Anne-de-Bretagne (simulation/nantes/loire_modele.py), divisée par sa moyenne sur 19 ans. 1 = marée moyenne. Ce n'est PAS le coefficient officiel.
  Domaine : débit du jour sous 850 m3/s. Pénalité de 1 sur les pentes, variables centrées et réduites ; elle n'a pas été réglée.

Comment les variables ont été choisies, après avoir vu les notes de 2016 à 2025 (donc pas à l'aveugle) : on part du débit moyen de 15 jours, fenêtre reprise de la recherche ; une variable n'est ajoutée que si son gain, années retirées au hasard, reste au-dessus de zéro dans 95 cas sur 100. La marée passe, le débit du jour ne passe pas. Le calcul le plus simple, sans marée, réussit pourtant déjà B1, B2, B3 et B5 : la marée est un petit plus, pas une nécessité. Ce calcul simple est donc figé aussi, comme témoin pour 2026. Une fenêtre de 45 jours et une marée avancée d'un jour notaient mieux : non retenues, pour ne pas régler sur les réponses.

Pièges de la source : l'heure est publiée sans dire si elle est légale ou universelle (00:00 = inconnue) ; la valeur 0 veut dire « sous la limite de mesure » ; la position publiée pour la Roche et pour l'Erdre est le même point, ce n'est donc pas celle des prises ; jusqu'en 2016 tous les volumes sont publiés sous « la Roche », ensuite sous « Mauves » (sans doute un changement d'étiquette).
Données : Hub'Eau (Naïades, Hydroportail, banque des prélèvements), Licence Ouverte Etalab.
"""
import collections, csv, json, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np

R = Path(__file__).resolve().parents[2]; D = R / "data/jumeau/bouchon"; T = R / "tests/simulation"; SORTIE = R / "app/site/jumeau/simulation/bouchon.json"; PREV = T / "bouchon_previsions_2026.json"
PRISES = {"mauves": "BS000087", "roche": "BS000089", "erdre": "BS000090"}; SEUIL, DOMAINE, GRAINE = 100, 850, 20261229; CLASSES = (("faible", 0, .2), ("moyen", .2, .6), ("fort", .6, 1.0001)); TRANCHES = ((0, 150), (150, 220), (220, 350), (350, 850))
#        nom : multiples de l'heure, de la lune, du soleil, du périgée ; amplitude (m) et phase (rad) relevées dans app/site/loire.json le 29 décembre 2026, figées ici
ONDES = {"M2": ((2, -2, 2, 0), 1.9784, 2.4583), "S2": ((2, 0, 0, 0), .6442, -3.0975), "N2": ((2, -3, 2, 1), .3885, 2.4289), "K2": ((2, 0, 2, 0), .1739, -3.0975)}
AN0 = date(2016, 1, 1); ISO = date.fromisoformat


# ------------------------------------------------------------------ lire
def debits():
    q = {ISO(x["date_obs_elab"]): x["resultat_obs_elab"] / 1000 for f in sorted(D.glob("montjean_*.json")) for x in json.loads(f.read_text())["data"]} | {ISO(r["date"]): float(r["valeur"]) for r in csv.DictReader(open(R / "data/historique/loire_montjean_q.csv"))}
    j = sorted(q); assert j[0] == date(1900, 1, 1) and (j[-1] - j[0]).days + 1 == len(j), "trou dans les débits"; return j, np.array([q[k] for k in j])


def analyses(code):
    """[(jour, heure ou None, turbidité, matières, conductivité, écartée ?)], un par prélèvement."""
    o = collections.defaultdict(dict)
    for p in ("1295", "1305", "1303"):
        for x in json.loads((D / f"{code}_{p}.json").read_text())["data"]: assert x["resultat"] is not None and (x["resultat"] == 0) == (x["code_remarque"] == "2") and x["libelle_qualification"] == "Correcte"; o[x["date_prelevement"], x["heure_prelevement"], x["code_prelevement"]][p] = x["resultat"]
    return [(ISO(k[0]), None if k[1][:5] == "00:00" else k[1][:5], v.get("1295"), v.get("1305"), v.get("1303"), ecartee(v.get("1295"), v.get("1305"))) for k, v in sorted(o.items())]


def ecartee(t, m): return None not in (t, m) and max(t, m) >= 50 and not .2 * t <= m <= 5 * t


def reseau(code):
    """Matières en suspension des stations de surveillance : {jour: valeur}, doublons du même jour ramenés à leur moyenne."""
    o = collections.defaultdict(list)
    for x in json.loads((D / f"{code}_1305.json").read_text())["data"]: o[ISO(x["date_prelevement"])].append(x["resultat"])
    return {k: float(np.mean(v)) for k, v in o.items()}


# ------------------------------------------------------------------ calculer
def force(jours):
    d = np.array([(k - date(2000, 1, 1)).days for k in jours], float); s, h, p, N = 218.3165 + 13.17639648 * d, 280.4661 + .98564736 * d, 83.3535 + .11140353 * d, np.radians(125.0445 - .05295377 * d); z = 0      # à 12 h, heure universelle
    for n, ((a, b, c, e), A, g) in ONDES.items():
        f, u = (1, 0) if n == "S2" else (1.024 + .286 * np.cos(N), -np.radians(17.7) * np.sin(N)) if n == "K2" else (1 - .037 * np.cos(N), -np.radians(2.1) * np.sin(N))
        z = z + f * A * np.exp(1j * (np.radians(a * 180 + b * s + c * h + e * p) + u - g))
    return np.abs(z)


F0 = round(float(force([date(2000, 1, 1) + timedelta(i) for i in range(6940)]).mean()), 4)
def marees(jours): return force(jours) / F0


def pentes(X, y, pen=1.):
    """Régression logistique par la méthode de Newton ; rend les coefficients dans les unités de X, constante en tête."""
    m, s = X.mean(0), X.std(0); G = np.c_[np.ones(len(X)), (X - m) / s]; w = np.zeros(G.shape[1]); P = np.diag([1e-9] + [pen] * X.shape[1])
    for _ in range(80):
        p = proba(G[:, 1:], w); pas = np.linalg.solve(G.T @ (G * (p * (1 - p))[:, None]) + P, G.T @ (p - y) + P @ w); w = w - pas
        if np.abs(pas).max() < 1e-11: break
    else: raise SystemExit("la régression ne converge pas")
    return np.r_[w[0] - (w[1:] * m / s).sum(), w[1:] / s]


def proba(X, w): return 1 / (1 + np.exp(-(w[0] + X @ w[1:])))


def sans_elle(X, y, an, Z=None):
    """Chaque année prédite par des réglages faits sans elle ; Z : ce qu'on donne à la place de X au moment de prédire."""
    p = np.zeros(len(y)); Z = X if Z is None else Z
    for a in np.unique(an): t = an != a; p[~t] = proba(Z[~t], pentes(X[t], y[t]))
    return p


def par_mois(y, an, mo):
    p = np.zeros(len(y))
    for i in range(len(y)): t = (an != an[i]) & (mo == mo[i]); assert t.any(); p[i] = y[t].mean()
    return p


def brier(p, y): return float(((p - y) ** 2).mean())


def marge(k, n, z=1.645):
    """Marge à 90 % d'une fréquence (Wilson)."""
    if not n: return [0., 1.]
    f, c = k / n, 1 + z * z / n; e = z * np.sqrt(f * (1 - f) / n + z * z / 4 / n / n) / c; m = (f + z * z / 2 / n) / c; return [round(float(max(0, m - e)), 3), round(float(min(1, m + e)), 3)]


def tirages(an, n=4000):
    """Années entières tirées au hasard, avec remise : les analyses d'un même été se ressemblent."""
    g = np.random.default_rng(GRAINE); U = np.unique(an); W = [np.flatnonzero(an == a) for a in U]; return [np.concatenate([W[i] for i in g.integers(0, len(U), len(U))]) for _ in range(n)]


def fourchette(v, bas=5, haut=95): return [round(float(q), 4) for q in np.percentile(v, (bas, haut))]


def fr(v, d=1): return f"{v:.{d}f}".replace(".", ",")
def pct(v): return f"{100 * v:.0f} %"
def classe(p): return next(n for n, a, b in CLASSES if a <= p < b)


class Jeu:
    """Tout ce qui sert plusieurs fois : débits, analyses triées, tableau d'apprentissage à la Roche."""
    def __init__(s, tri=True, prise="roche"):
        s.j, s.q = debits(); s.k = {d: i for i, d in enumerate(s.j)}; c = np.r_[0, np.cumsum(s.q)]; s.q15 = np.full(len(s.q), np.nan); s.q15[14:] = (c[15:] - c[:-15]) / 15; s.f = marees(s.j)
        s.L = [x for x in analyses(PRISES[prise]) if x[0] in s.k and x[3] is not None and s.q[s.k[x[0]]] < DOMAINE and x[0].year < 2026 and not (tri and x[5])]
        s.i = np.array([s.k[x[0]] for x in s.L]); s.mes = np.array([x[3] for x in s.L]); s.ntu = np.array([x[2] for x in s.L]); s.y = (s.mes >= SEUIL) * 1.; s.an = np.array([x[0].year for x in s.L]); s.mo = np.array([x[0].month for x in s.L])
    def X(s, noms, i=None, dec=0):
        i = s.i if i is None else i; f = s.f if not dec else marees([d + timedelta(dec) for d in s.j]); return np.column_stack([{"q": np.log(s.q), "q15": np.log(s.q15), "f": f}[n][i] for n in noms])


RETENU = ("q15", "f"); ESSAIS = (("q",), ("q15",), ("q", "f"), ("q15", "f"), ("q", "q15", "f"))


def reglages(J):
    """Réglages figés, arrondis : ce sont les valeurs arrondies qui servent partout."""
    w = [round(float(v), 4) for v in pentes(J.X(RETENU), J.y)]; v, u = ([round(float(v), 4) for v in pentes(J.X((n,)), J.y)] for n in ("q", "q15"))
    return {"constante": w[0], "ln_debit_15_jours": w[1], "force_maree": w[2], "force_moyenne_m": F0}, {"frequence_par_mois": [round(float(J.y[J.mo == m].mean()), 4) for m in range(1, 13)], "debit_du_jour_seul": {"constante": v[0], "ln_debit_du_jour": v[1]}, "temoin_sans_maree": {"constante": u[0], "ln_debit_15_jours": u[1]}}


def notes(J, noms=RETENU):
    p = sans_elle(J.X(noms), J.y, J.an); a = p >= .5; y = J.y == 1; return p, brier(p, J.y), int((a & y).sum()), int(y.sum()), int((a & ~y).sum()), int((~y).sum())


# ------------------------------------------------------------------ contrôler
def controles():
    J = Jeu(); B = Jeu(tri=False); V = {}; C = {}; tt = tirages(J.an)
    def dit(cle, nom, ok, texte, **k): V[cle] = {"nom": nom, "verdict": {True: "réussi", False: "raté"}.get(ok, ok), "resultat": texte, **k}; print(f"  [{V[cle]['verdict'].upper()}] {cle} | {texte}")
    dit("B0_coefficient", "Coefficient de marée", "non fait", "Aucune liste officielle de coefficients sur le disque. Le mot n'apparaît pas dans la page. Le calcul prend une force de marée relative, dite calculée : 1 = marée moyenne.")
    p, b, vu, nt, fa, nc = notes(J); m, q1 = brier(par_mois(J.y, J.an, J.mo), J.y), notes(J, ("q",))[1]; e = {n: (sans_elle(J.X(n), J.y, J.an) - J.y) ** 2 for n in ESSAIS}; em = (par_mois(J.y, J.an, J.mo) - J.y) ** 2; gain = [1 - e[RETENU][t].mean() / em[t].mean() for t in tt]; gq = [(e["q",] - e[RETENU])[t].mean() for t in tt]
    _, bb, vb, ntb, fb, ncb = notes(B); mb, qb = brier(par_mois(B.y, B.an, B.mo), B.y), notes(B, ("q",))[1]
    # le choix des variables refait à l'intérieur : chaque année est prédite sans avoir pesé ni sur les réglages, ni sur le choix
    ch, pi = {}, np.zeros(len(J.y))
    for a in np.unique(J.an):
        t = J.an != a; n = min(ESSAIS, key=lambda n: brier(sans_elle(J.X(n)[t], J.y[t], J.an[t]), J.y[t])); ch[int(a)] = "+".join(n); pi[~t] = proba(J.X(n)[~t], pentes(J.X(n)[t], J.y[t]))
    bi = brier(pi, J.y); N = {"+".join(n): round(float(v.mean()), 4) for n, v in e.items()}; print("    notes par choix de variables :", N, "| choix refait sans l'année :", ch, round(bi, 4))
    dit("B1_probabilite", "Probabilité à la Roche, chaque année prédite sans elle", b <= .8 * m and b < q1 and bb <= .8 * mb and bb < qb, f"Erreur de {fr(b, 3)}, contre {fr(m, 3)} pour la fréquence par mois ({pct(1 - b / m)} de moins, 20 % demandés) et {fr(q1, 3)} pour le débit du jour seul (0 serait parfait). {len(J.y)} analyses, {nt} troubles. Sans le tri : {fr(bb, 3)}, {fr(mb, 3)} et {fr(qb, 3)}. Prises une à une, {sum(e[RETENU][J.an == a].mean() <= .8 * em[J.an == a].mean() for a in np.unique(J.an))} années sur 10 passent les 20 % : une seule année, comme 2026, peut donc rater. Années déjà vues : ce n'est pas un test à l'aveugle.",
        brier=round(b, 4), brier_mois=round(m, 4), brier_debit_du_jour=round(q1, 4), gain_sur_le_mois_marge_90=fourchette(gain), gain_sur_le_debit_marge_90=fourchette(gq), sans_tri={"n": len(B.y), "troubles": ntb, "brier": round(bb, 4), "brier_mois": round(mb, 4), "brier_debit_du_jour": round(qb, 4)}, autres_choix_de_variables=N, choix_refait_sans_l_annee={"brier": round(bi, 4), "choix": ch}, par_annee={int(a): [int((J.an == a).sum()), int(J.y[J.an == a].sum()), round(float(e[RETENU][J.an == a].mean()), 3), round(float(em[J.an == a].mean()), 3)] for a in np.unique(J.an)})
    sa = p >= .5; y1 = J.y == 1; mv, mf = (fourchette([sa[t][g[t]].mean() for t in tt]) for g in (y1, ~y1)); w1, w2 = marge(vu, nt), marge(fa, nc)
    dit("B2_alertes", "Jours annoncés troubles, au seuil de 50 %", vu / nt >= .6 and fa / nc < .2 and vb / ntb >= .6 and fb / ncb < .2, f"{vu} jours troubles annoncés sur {nt}, soit {pct(vu / nt)} (marge à 90 % : {pct(w1[0])} à {pct(w1[1])}). {fa} annonces à tort sur {nc} jours clairs, soit {pct(fa / nc)} ({pct(w2[0])} à {pct(w2[1])}). Sans le tri : {vb} sur {ntb} et {fb} sur {ncb}.", marge_annees_tirees={"annonces": mv, "fausses_alertes": mf})
    K = []
    for n, lo, hi in CLASSES: g = (p >= lo) & (p < hi); k, t = int(J.y[g].sum()), int(g.sum()); f = marge(k, t); K.append({"classe": n, "de": lo, "a": min(hi, 1), "analyses": t, "troubles": k, "frequence": round(k / t, 3), "marge_90": f, "ok": f[0] < hi and f[1] >= lo, "dedans": lo <= k / t < hi})
    dit("B3_probabilite_juste", "Le calcul dit-il des chances justes ?", all(k["ok"] for k in K), "Trouble observé : " + " ; ".join(f"« {k['classe']} » {k['troubles']} fois sur {k['analyses']} ({pct(k['frequence'])})" for k in K) + ".", classes=[{q: v for q, v in k.items() if q not in ("ok",)} for k in K]); C["classes"] = K
    # B4, Mauves
    M = Jeu(prise="mauves"); MB = Jeu(tri=False, prise="mauves"); o = {}
    for nom, G, y in (("100 mg/L", M, M.y), ("sans tri", MB, MB.y), ("50 NFU", M, (M.ntu >= 50) * 1.)):
        t = G.an <= 2021; qi = G.q[G.i]; h = np.zeros(len(y))
        for lo, hi in TRANCHES: g = (qi >= lo) & (qi < hi); h[g] = y[t & g].mean()
        r = proba(G.X(RETENU)[~t], pentes(G.X(RETENU)[t], y[t])); o[nom] = (brier(r, y[~t]), brier(h[~t], y[~t]), int(y[t].sum()), int(t.sum()), int(y[~t].sum()), int((~t).sum()))
    a, c, n1, N1, n2, N2 = o["100 mg/L"]; ok = a <= .9 * c
    dit("B4_mauves", "Mauves : réglé sur 2016 à 2021, jugé sur 2022 à 2025", ok, f"Erreur de {fr(a, 4)} pour le calcul, {fr(c, 4)} pour la fréquence par tranche de débit : {pct(1 - a / c)} de mieux, 10 % demandés. Trop peu de cas : {n1} analyses troubles sur {N1} pour régler, {n2} sur {N2} pour juger. " + ("" if ok else "La page montre seulement les fréquences observées."), autres={k: {"calcul": round(v[0], 4), "tranches": round(v[1], 4), "troubles_pour_juger": v[4]} for k, v in o.items()})
    # B5, tous les jours et pas seulement ceux des analyses
    P = quotidien(J); g = (J.q >= 500) & (J.q < DOMAINE) & ~np.isnan(P); z = np.flatnonzero(g); h = int(z[P[z].argmax()]); an = (J.q[J.i] >= 500); w, _ = reglages(J); W = np.array([w["constante"], w["ln_debit_15_jours"], w["force_maree"]]); al = np.arange(14, len(J.q)); al = al[(J.q[al] >= 500) & (J.q[al] < DOMAINE)]; pa = proba(J.X(RETENU, al), W); fo = [str(J.j[i]) for i in al[pa >= .6]]
    dit("B5_temoin_clair", "Entre 500 et 850 m3/s, aucun « fort » à la Roche, de 2016 à 2026", not (P[z] >= .6).any() and not (p[an] >= .6).any(), f"Aucun « fort » sur {len(z)} jours de 2016 à 2026, ni sur les {int(an.sum())} jours d'analyse. Le plus haut : {pct(P[h])} le {J.j[h]:%d/%m/%Y}." + (f" Ce n'est pas une règle absolue : appliqué à tous les débits depuis 1900, le calcul dirait « fort » {len(fo)} jour sur {len(al)}." if fo else ""), forts_depuis_1900=fo)
    # B6 : débits d'une autre année au même jour ; marée décalée ; sans puis avec un nouveau réglage
    def ailleurs(n): return np.array([J.k[date(2016 + (J.j[i].year - 2016 + n) % 10, J.j[i].month, min(J.j[i].day, 28) if J.j[i].month == 2 else J.j[i].day)] for i in J.i])
    X = J.X(RETENU); dq = [np.column_stack([J.X(("q15",), ailleurs(n)), X[:, 1]]) for n in range(1, 10)]; d1 = [brier(sans_elle(X, J.y, J.an, Z), J.y) for Z in dq]; d2 = [brier(sans_elle(Z, J.y, J.an), J.y) for Z in dq]; dm = {n: J.X(RETENU, dec=n) for n in (-7, 7)}; m1 = {n: brier(sans_elle(X, J.y, J.an, Z), J.y) for n, Z in dm.items()}; m2 = {n: brier(sans_elle(Z, J.y, J.an), J.y) for n, Z in dm.items()}
    gm = fourchette([(e["q15",] - e[RETENU])[t].mean() for t in tt]); gd = fourchette([(e["q15",] - ((sans_elle(J.X(("q", "q15")), J.y, J.an) - J.y) ** 2))[t].mean() for t in tt]); g_ = np.random.default_rng(GRAINE); tb = np.array([J.X(("f",), dec=n)[:, 0] for n in range(15)]); pm = [brier(sans_elle(np.column_stack([X[:, 0], tb[g_.integers(0, 15, 10)[J.an - 2016], np.arange(len(J.y))]]), J.y, J.an), J.y) for _ in range(1000)]; bf = notes(J, ("f",))[1]; r7 = {n: fourchette([((sans_elle(Z, J.y, J.an) - J.y) ** 2 - e[RETENU])[t].mean() for t in tt]) for n, Z in dm.items()}; assert gm[0] > 0 > gd[0], "le choix des variables ne suit plus la règle écrite en tête"
    print("    marée :", gm, "débit du jour en plus :", gd, "décalée et réglée de nouveau :", r7, "marée seule", round(bf, 4), "débits réglés de nouveau", round(min(d2), 4))
    ps, bs, vs, ns, fs, cs = notes(J, ("q15",)); ks = [[int(J.y[(ps >= lo) & (ps < hi)].sum()), int(((ps >= lo) & (ps < hi)).sum())] for _, lo, hi in CLASSES]
    ok = min(d1 + d2) > b and min(list(m1.values()) + list(m2.values())) > b
    dit("B6_temoins_faux", "Mêmes calculs avec de fausses données", ok, f"Erreur vraie : {fr(b, 3)}. Débits d'une autre année : {fr(min(d1), 3)} à {fr(max(d1), 3)}. Marée décalée de 7 jours : {fr(m1[-7], 3)} et {fr(m1[7], 3)}. Si on règle de nouveau le calcul sur la marée décalée : {fr(m2[-7], 3)} et {fr(m2[7], 3)}. C'est encore moins bien, mais de peu, et l'écart avec 7 jours de plus n'est pas sûr. Essai plus sévère, ajouté après coup : la marée de chaque année décalée au hasard de 0 à 14 jours, puis nouveau réglage ; {sum(v <= b for v in pm)} essais sur {len(pm)} font aussi bien que la vraie marée. Sans aucune marée, le calcul réussit aussi B1 à B3 : erreur de {fr(bs, 3)}, {vs} jours troubles annoncés sur {ns}, {fs} annonces à tort sur {cs}. La marée aide donc un peu ; 2026 le dira mieux.",
        calcul_sans_maree={"brier": round(bs, 4), "annonces": [vs, ns], "fausses_alertes": [fs, cs], "troubles_sur_analyses_faible_moyen_fort": ks},
        debits_autre_annee_regles_de_nouveau=[round(min(d2), 4), round(max(d2), 4)], maree_7_jours={"sans_nouveau_reglage": {str(k): round(v, 4) for k, v in m1.items()}, "avec_nouveau_reglage": {str(k): round(v, 4) for k, v in m2.items()}, "ecart_avec_nouveau_reglage_marge_90": {str(k): v for k, v in r7.items()}}, gain_de_la_maree={"brier_sans_maree": round(float(e["q15",].mean()), 4), "brier_maree_seule": round(bf, 4), "marge_90": gm, "decalages_au_hasard_aussi_bons": f"{sum(v <= b for v in pm)} sur {len(pm)}"}, gain_du_debit_du_jour_en_plus_marge_90=gd)
    n = collections.Counter(d.year for d, v in zip(J.j, J.q) if v < 150); six = sorted(a for a, v in n.items() if v > 100 and a <= 2022)
    dit("B7_debits", "Années à plus de 100 jours sous 150 m3/s, de 1900 à 2022", six == [1904, 1906, 1947, 1949, 1950, 2019], "Les six années citées par le GIP Loire Estuaire, exactement : " + ", ".join(f"{a} ({n[a]} jours)" for a in six) + ". Déjà vu pendant la recherche."); C["bas"] = n
    dit("B8_annee_2026", "Année 2026, jamais vue", "en attente", "Les analyses de 2026 ne sont pas publiées. Réglages et prévisions sont écrits dans tests/simulation/bouchon_previsions_2026.json. Jugement une seule fois, avec les seuils de B1 et B2.")
    # constats hors critères
    H = {}; sl = {d: v for d, v in reseau("04137000").items() if J.q[J.k[d]] < DOMAINE and J.k[d] >= 14}; i = np.array([J.k[d] for d in sl]); v = np.array(list(sl.values())); ps = proba(J.X(RETENU, i), W); H["sainte_luce"] = {"depuis": min(sl).year, "classes": [{"classe": n, "analyses": int(((ps >= lo) & (ps < hi)).sum()), "troubles": int((v[(ps >= lo) & (ps < hi)] >= SEUIL).sum())} for n, lo, hi in CLASSES]}
    an_ = [(v, d) for d, v in reseau("04136100").items() if J.q[J.k[d]] < 400]; H["ancenis"] = {"analyses_sous_400": len(an_), "maximum": max(an_)[0], "le": str(max(an_)[1])}
    hx = {ISO(r["date"]): float(r["valeur"]) for r in csv.DictReader(open(R / "data/historique/loire_nantes_h.csv"))}; u = [d for d in J.j if d.year in range(2016, 2026) and J.q[J.k[d]] < 250 and d in hx]; h_ = np.array([hx[d] for d in u]); H["force_contre_hauteurs"] = {"jours": len(u), "correlation": {str(n): round(float(np.corrcoef(marees([d + timedelta(n) for d in u]), h_)[0, 1]), 3) for n in (-7, -2, -1, 0, 1, 2, 7)}}; print("    hors critères :", json.dumps(H, ensure_ascii=False))
    return J, V, C, H


def quotidien(J):
    """Probabilité jour par jour depuis 2016 : chaque année passée avec des réglages faits sans elle, 2026 avec les réglages figés. NaN hors du domaine."""
    P = np.full(len(J.q), np.nan); w, _ = reglages(J)
    for a in range(2016, J.j[-1].year + 1):
        i = np.array([k for k in range(J.k[date(a, 1, 1)], len(J.j)) if J.j[k].year == a and J.q[k] < DOMAINE]); t = J.an != a; P[i] = proba(J.X(RETENU, i), pentes(J.X(RETENU)[t], J.y[t]) if a < 2026 else np.array([w["constante"], w["ln_debit_15_jours"], w["force_maree"]]))
    return P


# ------------------------------------------------------------------ prévoir, juger 2026
def previsions():
    J = Jeu(); P = quotidien(J); w, riv = reglages(J); i0 = J.k[date(2026, 1, 1)]; vu = J.q15[J.i].min()
    return {"quoi": "Prévisions de 2026 à la prise de la Roche (BS000089), écrites avant la publication des analyses de 2026. Ne plus rien changer ici.", "ecrit": "2026-12-29", "critere": "B8 de tests/simulation/bouchon.json", "annonce": "probabilité de 100 mg/L ou plus de matières en suspension, débit du jour sous 850 m3/s",
            "formule": "p = 1 / (1 + exp(-(constante + ln_debit_15_jours x ln(debit moyen des 15 derniers jours, jour même compris) + force_maree x force)))", "reglages": w, "maree": "force = demi-amplitude à midi UTC des ondes M2, S2, N2, K2 du pont Anne-de-Bretagne, divisée par force_moyenne_m ; détail dans app/scripts/jumeau_bouchon.py", "ondes": {n: {"amplitude_m": A, "phase_rad": g} for n, (_, A, g) in ONDES.items()},
            "rivaux_figes": riv, "regle_sur": f"{len(J.y)} analyses de 2016 à 2025, dont {int(J.y.sum())} troubles, 3 écartées par le tri",
            "jugement": {"analyses": "toutes celles de 2026 à BS000089, débit du jour sous 850 m3/s, même tri ; note donnée aussi sans le tri", "seuils": ["erreur (Brier) au moins 20 % plus basse que la fréquence par mois", "erreur plus basse que le débit du jour seul", "à 50 % : au moins 60 % des jours troubles annoncés", "moins de 20 % de fausses alertes parmi les jours clairs"], "temoin": "Le calcul sans marée (temoin_sans_maree, débit moyen de 15 jours seul) est noté à côté, pour savoir si la marée aide sur une année jamais vue. Il ne change pas le verdict.", "une_seule_fois": True, "commande": ".venv/bin/python -I app/scripts/jumeau_bouchon.py juger"},
            "limites": [f"Les débits de 2026 ne sont pas définitifs. Ceux d'ici font foi, même s'ils sont corrigés plus tard.", f"Débits connus jusqu'au {J.j[-1]:%d/%m/%Y}. Après, appliquer la formule au débit publié, sans rien régler.", f"{sum(J.q15[i0:] < vu)} jours de 2026 ont un débit moyen de 15 jours plus bas que toutes les analyses qui ont servi à régler ({fr(vu)} m3/s) : le calcul y est prolongé au-delà de ce qu'il a appris. Même chose pour la marée, plus faible que toutes celles apprises, {int(((J.f[i0:] < J.f[J.i].min()) & (J.q[i0:] < DOMAINE)).sum())} jours sous 850 m3/s."],
            "colonnes": ["jour", "débit du jour (m3/s)", "débit moyen de 15 jours (m3/s)", "force de marée", "probabilité", "classe"], "jours": [[str(J.j[i]), round(float(J.q[i]), 1), round(float(J.q15[i]), 1), round(float(J.f[i]), 3), *((None, "hors domaine") if np.isnan(P[i]) else (round(float(P[i]), 3), classe(P[i])))] for i in range(i0, len(J.j)) if J.j[i].year == 2026]}


def prevoir():
    d = json.loads(json.dumps(previsions()))
    if PREV.exists(): e = json.loads(PREV.read_text()); k = min(len(e["jours"]), len(d["jours"])); print("  prévisions déjà figées, non récrites ;", "identiques" if e["reglages"] == d["reglages"] and e["rivaux_figes"] == d["rivaux_figes"] and e["jours"][:k] == d["jours"][:k] else "ATTENTION : le calcul d'aujourd'hui diffère, le fichier figé fait foi"); return
    s = json.dumps({k: v for k, v in d.items() if k != "jours"}, ensure_ascii=False, indent=1); PREV.write_text(s[:-2] + ',\n "jours": [\n' + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in d["jours"]) + "\n ]\n}\n"); json.loads(PREV.read_text()); n = collections.Counter(x[5] for x in d["jours"]); print(f"  {PREV.name} : {len(d['jours'])} jours, {dict(n)}, réglages {d['reglages']}")


def juger(lignes=None):
    """B8. Lit les réglages et les débits figés ; lignes sert seulement à essayer la commande."""
    f = T / "bouchon.json"; R_ = json.loads(f.read_text())
    if lignes is None and "jugement" in R_["resultats"]["B8_annee_2026"]: print("  2026 est déjà jugée, une seule fois :", json.dumps(R_["resultats"]["B8_annee_2026"], ensure_ascii=False)); return
    e = json.loads(PREV.read_text()); w, v, mois, sm = e["reglages"], *(e["rivaux_figes"][k] for k in ("debit_du_jour_seul", "frequence_par_mois", "temoin_sans_maree")); J = Jeu(); fig = {x[0]: x for x in e["jours"]}; S = {}
    A = [x for x in (lignes or analyses(PRISES["roche"])) if x[3] is not None and (lignes or x[0].year == 2026)]
    if not A: print("  analyses de 2026 pas encore publiées : rien à juger"); return
    if lignes is None and max(x[0] for x in A) < date(2026, 12, 1): print("  l'année 2026 n'est pas complète : on attend, le jugement ne se fait qu'une fois"); return
    if any(x[0] not in J.k for x in A): print("  débits manquants après le", J.j[-1], ": compléter data/historique/loire_montjean_q.csv d'abord"); return
    for tri in (True, False):
        E = []
        for d, _, _, m, _, bad in A:
            x = fig.get(str(d)) or [str(d), J.q[J.k[d]], J.q15[J.k[d]], J.f[J.k[d]]]
            if x[1] < DOMAINE and not (tri and bad): E.append((m >= SEUIL, 1 / (1 + np.exp(-(w["constante"] + w["ln_debit_15_jours"] * np.log(x[2]) + w["force_maree"] * x[3]))), mois[d.month - 1], 1 / (1 + np.exp(-(v["constante"] + v["ln_debit_du_jour"] * np.log(x[1])))), 1 / (1 + np.exp(-(sm["constante"] + sm["ln_debit_15_jours"] * np.log(x[2]))))))
        y, p, a, q, sa = np.array(E, float).T; b = [brier(z, y) for z in (p, a, q, sa)]; o = y == 1; vu, fa = ((p[g] >= .5).mean() if g.any() else None for g in (o, ~o)); S["avec le tri" if tri else "sans le tri"] = {"analyses": len(y), "troubles": int(o.sum()), "erreur": dict(zip(("calcul", "mois", "debit_du_jour", "temoin_sans_maree"), (round(z, 4) for z in b))), "annonces": vu, "fausses_alertes": fa, "B1": b[0] <= .8 * b[1] and b[0] < b[2], "B2": None if None in (vu, fa) else bool(vu >= .6 and fa < .2)}
    S = json.loads(json.dumps(S, default=float)); t = S["avec le tri"]; b26 = t["erreur"]; print(json.dumps(S, ensure_ascii=False, indent=1))
    if lignes is None: R_["resultats"]["B8_annee_2026"] |= {"verdict": "pas assez de cas" if t["B2"] is None else "réussi" if t["B1"] and t["B2"] else "raté", "resultat": f"{t['analyses']} analyses de 2026, {t['troubles']} troubles. Erreur de {fr(b26['calcul'], 3)}, contre {fr(b26['mois'], 3)} pour la fréquence par mois et {fr(b26['debit_du_jour'], 3)} pour le débit du jour seul.", "jugement": S}; f.write_text(json.dumps(R_, ensure_ascii=False, indent=1) + "\n"); print("  jugement gardé ; phrases de la page à récrire")
    return S


# ------------------------------------------------------------------ écrire
def code36(v, n, m=1):
    """n signes par valeur, en base 36 ; des points = pas de valeur."""
    c = "0123456789abcdefghijklmnopqrstuvwxyz"; o = ""
    for x in v:
        k = None if np.isnan(x) else round(float(x) * m); assert k is None or 0 <= k < 36 ** n
        o += "." * n if k is None else "".join(c[k // 36 ** i % 36] for i in range(n - 1, -1, -1))
    return o


def au_pour_cent(P):
    """Arrondi au pour cent qui ne fait jamais changer de classe (19,6 % reste « faible »)."""
    P = np.asarray(P, float); a = np.round(P, 2); b = np.array([c for _, c, _ in CLASSES[1:]]); return np.where(np.digitize(a, b) != np.digitize(P, b), np.floor(P * 100) / 100, a)


def proche(L, d, n=7):
    """L'analyse du jour, sinon la plus proche à moins de n jours, avec sa vraie date."""
    g = sorted((abs((x[0] - d).days), x) for x in L if abs((x[0] - d).days) <= n); return None if not g else {"date": str(g[0][1][0]), "heure": g[0][1][1], "turbidite": g[0][1][2], "matieres": g[0][1][3], "meme_jour": g[0][0] == 0, **({"douteuse": True} if g[0][1][5] else {})}


def ecrire():
    J, V, C, H = controles(); assert PREV.exists(), "lancer « prevoir » d'abord"; ok = all(V[k]["verdict"] == "réussi" for k in ("B1_probabilite", "B2_alertes", "B3_probabilite_juste")); assert ok, "B1 à B3 : la probabilité ne se montre pas"; e = json.loads(PREV.read_text()); w, riv = reglages(J); assert e["reglages"] == w and e["rivaux_figes"] == riv, "réglages différents de ceux qui sont figés"
    f = T / "bouchon.json"; vieux = json.loads(f.read_text()).get("resultats", {}).get("B8_annee_2026", {}); assert "jugement" not in vieux, "2026 est jugée : récrire les phrases, et garder ce jugement"
    A = {n: analyses(c) for n, c in PRISES.items()}; P = quotidien(J); bas_ = J.q15[J.i].min(); i0 = J.k[AN0]; r1 = lambda x: None if x is None else int(x) if x == int(x) else round(x, 2)
    fq = []; Mv = [x for x in A["mauves"] if x[3] is not None and not x[5]]
    for lo, hi in TRANCHES + ((850, 99999),): g = [x for x in Mv if lo <= J.q[J.k[x[0]]] < hi]; k = sum(x[3] >= SEUIL for x in g); fq.append({"debit_de": lo, "debit_a": hi if hi < 9e4 else None, "analyses": len(g), "troubles": k, "frequence": round(k / len(g), 3), "marge_90": marge(k, len(g)), "turbidite_50_ou_plus": sum(x[2] >= 50 for x in g), "surtout_crues": lo >= DOMAINE})
    RJ = []
    for d, titre in ((date(2017, 6, 27), "La turbidité la plus forte mesurée à Mauves, de 2016 à 2025"), (date(2019, 7, 23), "Eau trouble à Mauves en plein été"), (date(2022, 10, 11), "L'eau la plus trouble mesurée à la Roche, de 2016 à 2025"), (date(2026, 8, 18), "Été 2026 : le débit le plus bas de l'année, analyses pas encore publiées")):
        i = J.k[d]; a = {n: proche(L, d) for n, L in A.items()}; k = f"{100 * au_pour_cent(P[i]):.0f} % de chances d'eau trouble (« {classe(P[i])} »)"; g = a["roche"]; loin = bool(J.q15[i] < bas_)
        if not any(a.values()): mot = f"Pas encore d'analyses publiées. À la Roche, notre calcul donne {k}."
        elif not g or not g["meme_jour"]: mot = f"Aucune analyse à la Roche ce jour-là. Notre calcul y donne {k}."
        else: tr = g["matieres"] >= SEUIL; mot = f"À la Roche, l'analyse trouve {f"{g['matieres']:,.0f}".replace(',', chr(160))} mg/L, {'au-dessus' if tr else 'en dessous'} de notre seuil d'eau trouble. Notre calcul donne {k}" + (" : il s'est trompé ce jour-là." if tr != (P[i] >= .5) else ".")
        if loin: mot += " Prudence : la Loire est ce jour-là plus basse que dans toutes les analyses qui ont servi à régler le calcul."
        RJ.append({"phrase": mot, "debit_jamais_appris": loin, "date": str(d), "titre": titre, "debit": round(float(J.q[i])), "debit_15_jours": round(float(J.q15[i])), "force_maree": round(float(J.f[i]), 2), "probabilite_roche": float(au_pour_cent(P[i])), "classe": classe(P[i]), "analyses": a if any(a.values()) else None}); print("   ", json.dumps(RJ[-1], ensure_ascii=False))
    T_ = lambda n, c: max((x for x in A[n] if not x[5] and x[c] is not None), key=lambda x: x[c]); assert T_("mauves", 2)[0] == date(2017, 6, 27) and T_("roche", 2)[0] == T_("roche", 3)[0] == date(2022, 10, 11) and J.q[J.k[date(2026, 1, 1)]:].argmin() == (date(2026, 8, 18) - date(2026, 1, 1)).days
    pr = collections.defaultdict(lambda: collections.defaultdict(float))
    for x in json.loads((D / "preleve.json").read_text())["data"]:
        n = {"OPR0000586331": "mauves", "OPR0000082542": "etiquette_roche"}.get(x["code_ouvrage"]) or ("basse_goulaine" if x["code_usage"] == "AEP" else None)
        if n: pr[x["annee"]][n] += x["volume"] / 1e6
    n26 = collections.Counter(classe(p) for p in P[J.k[date(2026, 1, 1)]:] if not np.isnan(p)); bas = C["bas"]; rang = sorted((bas[a] for a in range(1900, 2027)), reverse=True).index(bas[2026]) + 1; K = {k["classe"]: k for k in C["classes"]}; n0 = fq[0]; b2 = notes(J)[2:]; assert rang == 3 and J.j[-1] >= date(2026, 12, 1)
    ph = {"avant_tout": "L'eau de la rivière n'est pas l'eau du robinet : elle est traitée avant d'arriver chez vous.",
          "bouchon": "Le bouchon vaseux est une masse d'eau très chargée en vase, brassée par la marée. Quand la Loire est basse, il peut remonter jusqu'à Nantes.", "bouchon_source": "GIP Loire Estuaire",
          "mesure": f"Mesuré : {sum(map(len, A.values()))} prélèvements d'eau brute aux trois prises, de 2016 à 2025.", "calcule": "Calculé : la probabilité d'eau trouble à la Roche, d'après le débit de la Loire et la force de la marée.", "suppose": "Supposé : quand la Loire est basse, cette eau trouble vient du bouchon vaseux. Une analyse ne dit pas d'où vient la vase.",
          "trouble": "Ici, « eau trouble » veut dire 100 milligrammes de matières ou plus par litre.", "classes": {n: f"Probabilité {t} : quand le calcul dit cela, {K[n]['troubles']} analyses sur {K[n]['analyses']} trouvent de l'eau trouble (2016 à 2025)." for n, t in (("faible", "faible"), ("moyen", "moyenne"), ("fort", "forte"))}, "hors_domaine": "Loire à 850 m3/s ou plus : pas de calcul. L'eau trouble vient alors sans doute surtout des crues.",
          "preuve": f"Contrôle à la Roche, Loire sous 850 m3/s, de 2016 à 2025, chaque année calculée sans ses analyses : le calcul annonce {b2[0]} des {b2[1]} jours d'eau trouble, et se trompe {b2[2]} fois sur les {b2[3]} autres jours. Mais nous connaissions déjà ces analyses. Le vrai test sera l'année 2026.", "maree": "Le débit compte bien plus que la marée. La marée semble aider un peu le calcul, mais ce n'est pas encore vérifié sur une année nouvelle. Sa force est calculée par nous : 1 veut dire marée moyenne.",
          "mauves": f"À Mauves, l'eau trouble est rare : {n0['troubles']} analyses sur {n0['analyses']} quand la Loire est sous 150 m3/s. Notre calcul n'y fait pas nettement mieux qu'un simple comptage : nous montrons donc le comptage.",
          "ete_2026": f"En 2026, la Loire est restée {bas[2026]} jours sous 150 m3/s jusqu'au {J.j[-1].day} décembre. Depuis 1900, seules deux années en comptent plus : 1904 ({bas[1904]}) et 1949 ({bas[1949]}). Ces débits de 2026 peuvent encore être corrigés. Les analyses de 2026 ne sont pas encore publiées : l'eau trouble de cet été est seulement calculée.",
          "heures": "Les heures sont celles qui sont publiées. Les trois prélèvements d'un même jour ne sont pas simultanés.", "tri": "Points pâles : analyses douteuses, où la turbidité et les matières ne s'accordent pas. Nous les montrons, mais elles ne servent pas au calcul.", "pompage": "Nous ne savons pas quels jours le pompage a pu être réduit : nous n'avons trouvé aucune liste publique.", "ancenis": f"À Ancenis, plus en amont, {H['ancenis']['analyses_sous_400']} analyses faites depuis 1994 quand la Loire est sous 400 m3/s : aucune ne dépasse {fr(H['ancenis']['maximum'], 0)} mg/L."}
    assert V["B4_mauves"]["verdict"] == "raté" and V["B6_temoins_faux"]["verdict"] == "réussi", "phrases à récrire"
    d = {"source": "Hub'Eau : Naïades (contrôle sanitaire des eaux brutes), Hydroportail (DREAL Pays de la Loire), banque nationale des prélèvements (agence de l'eau Loire-Bretagne). Licence Ouverte Etalab.", "lu_le": "2026-12-29", "lecture": {"analyses": "[jours depuis le 1er janvier 2016, heure telle que publiée ou null, turbidité en NFU, matières en suspension en mg/L, conductivité en µS/cm, 1 si douteuse]. Valeur 0 : sous la limite de mesure. null : pas de valeur.", "debit": "trois signes par jour, base 36, m3/s, depuis « de »", "force_maree": "deux signes par jour, base 36, centièmes ; 100 = marée moyenne ; calculée", "probabilite": "deux signes par jour, base 36, pour cent ; « .. » = hors du domaine (850 m3/s ou plus). Arrondi sans jamais changer de classe. 00 = moins de 1 pour cent : ne pas écrire 0 %. Avant 2026, chaque année est calculée sans ses propres analyses.", "sous_150": "jours par an sous 150 m3/s, un nombre par année ; 2026 jusqu'au dernier jour connu"},
         "prises": {"mauves": {"nom": "Mauves-sur-Loire", "role": "prise principale", "station": PRISES["mauves"]}, "roche": {"nom": "La Roche, Nantes", "role": "prise d'appoint", "station": PRISES["roche"]}, "erdre": {"nom": "Canal Saint-Félix, sur l'Erdre", "role": "prise de secours", "station": PRISES["erdre"]}, "position": "Hub'Eau publie le même point pour la Roche et pour l'Erdre : ce n'est pas la place des prises. Ne pas s'en servir pour poser les repères."},
         "analyses": {n: [[(x[0] - AN0).days, x[1], r1(x[2]), r1(x[3]), r1(x[4])] + [1] * x[5] for x in L] for n, L in A.items()}, "de": str(AN0), "au": str(J.j[-1]), "debit": code36(J.q[i0:], 3), "force_maree": code36(J.f[i0:], 2, 100), "probabilite": code36(au_pour_cent(P[i0:]), 2, 100), "sous_150": {"de": 1900, "v": [bas[a] for a in range(1900, J.j[-1].year + 1)]},
         "classes": [{"nom": n, "de": lo, "a": min(hi, 1), "analyses": K[n]["analyses"], "troubles": K[n]["troubles"], "marge_90": K[n]["marge_90"]} for n, lo, hi in CLASSES], "reglages": w, "jours_2026": dict(n26), "mauves_par_debit": fq, "rejouer": RJ,
         "prelevements": {"unite": "millions de m3 par an", "note": "Jusqu'en 2016, tout est publié sous « la Roche » ; à partir de 2017, sous « Mauves ». C'est sans doute un changement d'étiquette, pas de lieu (notre lecture). Par an seulement : ne dit rien d'un arrêt de quelques jours. Rien n'est publié pour la prise de l'Erdre.", "annees": {a: {k: round(x, 1) for k, x in q.items()} for a, q in sorted(pr.items())}},
         "phrases": ph, "constats": H, "controles": [{"id": k[:2], **{q: x[q] for q in ("nom", "verdict", "resultat")}, **({"nom": "Force de marée comparée à la référence officielle", "resultat": "Nous n'avons pas la liste officielle des marées. Nous calculons donc une force de marée relative : 1 = marée moyenne."} if k[:2] == "B0" else {})} for k, x in V.items()]}
    t = json.dumps(d, ensure_ascii=False, separators=(",", ":"), allow_nan=False); assert not any(c in t for c in ("\u2013", "\u2014", "oefficient")), "tiret long, ou mot interdit par B0"; SORTIE.write_text(t); print(f"  bouchon.json {SORTIE.stat().st_size / 1024:.1f} Ko"); assert SORTIE.stat().st_size < 90 * 1024; relire(J, P)
    b = json.loads(f.read_text()); av = {k: x for k, x in b.items() if k != "resultats"}
    ec = {n: [[str(x[0]), x[1], x[2], x[3]] for x in L if x[5]] for n, L in A.items()}
    b["resultats"] = {"calcule_le": "2026-12-29", "script": "app/scripts/jumeau_bouchon.py", "lecture": "Années 2016 à 2025 déjà vues : ces réussites ne sont pas des preuves à l'aveugle. Le jugement de 2026 (B8) reste à faire.", "calcul_retenu": {"variables": "débit moyen de 15 jours et force de marée", "reglages": w, "pourquoi": "Le débit moyen de 15 jours seul, plus simple, réussit déjà B1, B2, B3 et B5 ; la marée est gardée car B6 est réussi et son gain tient quand on tire les années au hasard ; le débit du jour en plus n'apporte rien. Choix fait après avoir vu les notes."}, "analyses_ecartees_date_heure_turbidite_matieres": ec, **V, "hors_criteres": H}
    f.write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n"); assert {k: x for k, x in json.loads(f.read_text()).items() if k != "resultats"} == av


def relire(J, P):
    """Relit le fichier comme la page le fera, et le compare aux sources."""
    d = json.loads(SORTIE.read_text()); i0 = J.k[AN0]; n = len(J.j) - i0; lu = lambda s, k: [None if "." in s[i:i + k] else int(s[i:i + k], 36) for i in range(0, len(s), k)]
    q, f, p = lu(d["debit"], 3), lu(d["force_maree"], 2), lu(d["probabilite"], 2); assert len(q) == len(f) == len(p) == n and all(abs(a - b) <= .5 for a, b in zip(q, J.q[i0:])) and all((a is None) == (b >= DOMAINE) for a, b in zip(p, J.q[i0:])); assert max(abs(a / 100 - b) for a, b in zip(p, P[i0:]) if a is not None) < .01 and all(classe(a / 100) == classe(b) for a, b in zip(p, P[i0:]) if a is not None); assert sum(len(d["analyses"][k]) for k in PRISES) == 502 + 244 + 123 and len(d["sous_150"]["v"]) == 127; print("  relecture : tout concorde")


if __name__ == "__main__":
    for f in sys.argv[1:] or ("controler",): print(f); {"controler": controles, "prevoir": prevoir, "ecrire": ecrire, "juger": juger}[f]()
