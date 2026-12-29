"""La délinquance enregistrée dans les 24 communes de Nantes Métropole, de 2016 à 2025 : le nombre de faits et le taux, par commune, par année et par indicateur.

    .venv/bin/python -I app/scripts/jumeau_delinquance.py            → app/site/jumeau/couches/delinquance.json, puis le contrôle
    .venv/bin/python -I app/scripts/jumeau_delinquance.py verifier   le contrôle seul

Lu, sans rien télécharger : data/jumeau/delinquance/communes.csv.gz (service statistique ministériel de la sécurité intérieure, SSMSI ; produit le 25 juin 2026, publié le 9 juillet 2026) et app/site/jumeau/couches/communes.json (la liste des communes).

delinquance.json : {source, annees, communes: [code…], peu, textes, indicateurs: [{id, nom, officiel, groupe, unite: [un, plusieurs], pour, date, visiteurs, note, bornes, dec, dont?}…], valeurs: {id: {code: [[nombre…], [taux…]]}}}
  nombre et taux suivent l'ordre de « annees » ; null : non publié, on ne sait pas (parfois un vrai zéro, jamais montré comme tel) ; 0 : aucun fait enregistré, trois années de suite
  pour : ce que le taux divise, en milliers (« habitants » ou « logements ») ; bornes : les quatre limites entre les cinq classes, la borne va à la classe du dessus et la classe se lit sur le taux arrondi au centième, celui du fichier ; les mêmes bornes pour toutes les années
  date : le texte qui dit de quelle année il s'agit, « enregistrement » ou « elucidation » (stupéfiants) ; visiteurs : faux quand le taux ne monte pas avec les gens de passage (cambriolages, par logement ; escroqueries, au domicile de la victime)
  dont : les personnes mises en cause par amende forfaitaire, comprises dans l'usage de stupéfiants et jamais à y ajouter ; peu : sous ce nombre de faits, la page prévient que le taux varie beaucoup

Ce que le script s'interdit : additionner des indicateurs, classer des communes, donner un score, ou montrer la moyenne du département (complement_info) à la place d'une valeur non publiée.

Ce que veut dire un trou : la notice publie une commune « pour laquelle plus de 5 faits ont été enregistrés pendant 3 années successives », ou aucun fait trois années de suite. Lu dans la base : les trois années sont l'année elle-même et les deux d'avant (2016 et 2017 suivent 2018),
et 5 faits tout juste sont publiés. Une année non publiée peut donc avoir eu bien plus de cinq faits, si l'une des deux précédentes en avait peu, ou aucun, si l'une d'elles en avait quelques-uns : on ne peut rien en déduire."""
import functools, hashlib, json, os, re, sys
import numpy as np, pandas as pd

BASE, SHA1 = "data/jumeau/delinquance/communes.csv.gz", "ff67c9c06137b98f2c99d9b9f5230a21aaf735b3"; C = "app/site/jumeau/couches/"; F = C + "delinquance.json"      # SHA1 : l'empreinte donnée par data.gouv.fr
ANNEES, PEU = list(range(2016, 2026)), 20; AFD = "Usage de stupéfiants (AFD)"
SOURCE = {"nom": "Ministère de l'Intérieur, service statistique ministériel de la sécurité intérieure (SSMSI), base communale de la délinquance enregistrée par la police et la gendarmerie nationales", "licence": "Licence Ouverte Etalab 2.0", "produit": "2026-06-25", "publie": "2026-07-09",
          "page": "https://www.data.gouv.fr/datasets/bases-statistiques-communale-departementale-et-regionale-de-la-delinquance-enregistree-par-la-police-et-la-gendarmerie-nationales"}
TEXTES = {
    "titre": "Délinquance enregistrée",
    "toujours": "Ce sont les faits enregistrés par la police et la gendarmerie. Ce ne sont pas tous les faits commis, ni l'insécurité ressentie.",
    "non_publie": "Non publié : trop peu de faits, sur trois ans, pour être diffusé",
    "non_publie_regle": "Le ministère publie un chiffre seulement si la commune a eu plus de 5 faits pendant 3 années successives, ou aucun fait pendant 3 années successives. Les années 2016, 2017 et 2018 sont publiées ensemble, ou pas du tout. Sans chiffre, on ne sait pas : l'année a pu compter zéro fait, quelques faits, ou plus de cinq.",
    "zero": "Aucun fait enregistré, trois années de suite. Cela ne prouve pas qu'il n'y en a eu aucun.",
    "peu": "Peu de faits : varie beaucoup d'une année à l'autre",
    "ville_centre": "La ville-centre et les communes à grandes zones commerciales reçoivent chaque jour des gens qui n'y habitent pas. Leur taux par habitant est donc mécaniquement plus haut.",
    "echelle": "Le chiffre vaut pour toute la commune. Rien n'est publié par quartier, par rue ou par adresse.",
    "separes": "Chaque indicateur se lit seul. Ils ne comptent pas la même chose : des victimes, des véhicules, des infractions ou des personnes mises en cause. Ils ne s'additionnent pas.",
    "enregistrement": "L'année est celle de l'enregistrement. Les faits peuvent être plus anciens.",
    "elucidation": "L'année est celle où l'affaire a été élucidée : la police a entendu la personne, ou la gendarmerie a clos la procédure. Les faits peuvent être plus anciens.",
    "trous": "Années non publiées : on ne sait pas. Ce n'est pas forcément zéro.",
    "plaintes": "Un chiffre peut monter parce que les plaintes sont plus nombreuses.",
    "base": "Taux calculés par le ministère avec la population et les logements du recensement de la même année. Pour 2024 et 2025, la population est celle de 2023. Pour 2023, 2024 et 2025, les logements sont ceux de 2022."}
INF, VIC, VEH, MEC = ["infraction", "infractions"], ["victime", "victimes"], ["véhicule", "véhicules"], ["personne mise en cause", "personnes mises en cause"]; VOLS, VIO, STU = "Vols et cambriolages", "Violences", "Stupéfiants"
UNITES = {"Infraction": INF, "Victime": VIC, "Victime entendue": ["victime entendue", "victimes entendues"], "Véhicule": VEH, "Mis en cause": MEC}
PHYSIQUES = "Depuis juillet 2025, cet indicateur compte aussi les violences envers les moins de 15 ans. Toutes les années ont été recalculées de la même façon."
# id, nom court, nom officiel, groupe, quatre bornes rondes, chiffres après la virgule à l'affichage, note
IND = [
    ("cambriolages", "Cambriolages de logements", "Cambriolages de logement", VOLS, [6, 8, 10, 14], 1, "Le taux est pour 1 000 logements, pas pour 1 000 habitants. D'après des enquêtes de 2011 à 2018, 74 % des victimes portaient plainte."),
    ("vols_dans_vehicules", "Vols dans les véhicules", "Vols dans les véhicules", VOLS, [3, 5, 7, 10], 1, "On compte les véhicules, dans la commune du vol. Un parking à cheval sur deux communes peut être attribué à l'une ou à l'autre."),
    ("vols_vehicules", "Vols de véhicules", "Vols de véhicule", VOLS, [2, 3, 4, 5], 1, "On compte les véhicules volés, dans la commune du vol."),
    ("vols_accessoires", "Vols d'accessoires sur véhicules", "Vols d'accessoires sur véhicules", VOLS, [2, 3, 4, 6], 1, "On compte les véhicules touchés, pas les pièces volées."),
    ("vols_sans_violence", "Vols sans violence contre des personnes", "Vols sans violence contre des personnes", VOLS, [4, 5, 7, 10], 1, "Seulement les vols contre des personnes : les cambriolages et les vols liés aux véhicules sont à part. On compte les victimes entendues, dans la commune du vol et non dans celle où elles habitent."),
    ("vols_violents", "Vols violents sans arme", "Vols violents sans arme", VOLS, [.5, 1, 1.5, 2], 2, "Les faits sont peu nombreux dans la plupart des communes, et souvent non publiés."),
    ("vols_armes", "Vols avec armes", "Vols avec armes", VOLS, [.2, .3, .4, .5], 2, "Armes à feu, armes blanches ou objets utilisés comme armes. Les faits sont peu nombreux dans la plupart des communes, et souvent non publiés."),
    ("violences_famille", "Violences physiques dans la famille", "Violences physiques intrafamiliales", VIO, [1.5, 2, 2.5, 3], 1, "Toutes les victimes ne portent pas plainte. Une hausse peut venir de plaintes plus nombreuses. " + PHYSIQUES),
    ("violences_hors_famille", "Violences physiques hors de la famille", "Violences physiques hors cadre familial", VIO, [1, 1.5, 2, 3], 1, "Toutes les victimes ne portent pas plainte. Une hausse peut venir de plaintes plus nombreuses. " + PHYSIQUES),
    ("violences_sexuelles", "Violences sexuelles", "Violences sexuelles", VIO, [.75, 1, 1.5, 2], 2, "D'après des enquêtes de 2011 à 2018, 12 % seulement des victimes hors ménage portaient plainte. Une hausse peut venir de plaintes plus nombreuses."),
    ("degradations", "Destructions et dégradations", "Destructions et dégradations volontaires", "Dégradations", [5, 6, 8, 10], 1, "On compte les infractions, pas le montant des dégâts."),
    ("stup_usage", "Usage de stupéfiants", "Usage de stupéfiants", STU, [1, 1.5, 2, 3], 1, "On compte des personnes mises en cause, donc aussi l'activité de la police et de la gendarmerie. Les amendes forfaitaires sont comprises depuis 2020 environ. Une hausse ne se lit pas comme une hausse de la consommation."),
    ("stup_trafic", "Trafic de stupéfiants", "Trafic de stupéfiants", STU, [.25, .5, .75, 1], 2, "On compte des personnes mises en cause, donc aussi l'activité de la police et de la gendarmerie. Une personne mise en cause dans deux communes compte une fois dans chacune."),
    ("escroqueries", "Escroqueries et fraudes au paiement", "Escroqueries et fraudes aux moyens de paiement", "Escroqueries", [3, 4, 5, 6], 1, "Les victimes sont comptées dans la commune où elles habitent, pas au lieu des faits. Une part importante a lieu sur internet."),
]
communes = lambda: json.load(open(C + "communes.json", encoding="utf-8"))["communes"]


@functools.cache
def base():
    """Les lignes des 24 communes, telles que publiées, rangées par indicateur, commune et année."""
    d = pd.read_csv(BASE, sep=";", decimal=",", dtype={"CODGEO_2026": str}, na_values=["NA"], low_memory=False); d = d[d.CODGEO_2026.isin([c["code"] for c in communes()])]
    d = d.set_index(["indicateur", "CODGEO_2026", "annee"]).sort_index(); assert d.index.is_unique; return d


def suite(d, officiel, code, col, f): return [None if s.est_diffuse != "diff" else f(s[col]) for s in (d.loc[(officiel, code, a)] for a in ANNEES)]
rond = lambda t: int(q) if (q := round(float(t), 2)) == int(q) else q


def main():
    d = base(); K = [c["code"] for c in communes()]; I = []
    for i, nom, off, g, bornes, dec, note in IND:
        u, = d.loc[off].unite_de_compte.unique(); q = {"id": i, "nom": nom, "officiel": off, "groupe": g, "unite": UNITES[u], "pour": "logements" if i == "cambriolages" else "habitants", "date": "elucidation" if u == "Mis en cause" else "enregistrement", "visiteurs": i not in ("cambriolages", "escroqueries"), "note": note, "bornes": bornes, "dec": dec}
        if i == "stup_usage": q["dont"] = {"nom": "dont par amende forfaitaire", "officiel": "dont amendes forfaitaires délictuelles (AFD) pour usage de stupéfiants", "depuis": 2020, "nombre": {k: suite(d, AFD, k, "nombre", int) for k in K}}
        I.append(q)
    V = {i: {k: [suite(d, off, k, "nombre", int), suite(d, off, k, "taux_pour_mille", rond)] for k in K} for i, _, off, *_ in IND}
    with open(F + ".tmp", "w", encoding="utf-8") as f: json.dump({"source": SOURCE, "annees": ANNEES, "communes": K, "peu": PEU, "textes": TEXTES, "indicateurs": I, "valeurs": V}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(F + ".tmp", F)


def verifier():
    D = json.load(open(F, encoding="utf-8")); d = base(); ok = True; K, I, V = D["communes"], D["indicateurs"], D["valeurs"]; brut = open(F, encoding="utf-8").read()
    def dit(nom, v, cond): nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    dit("fichier du ministère intact (empreinte de data.gouv.fr)", "", hashlib.sha1(open(BASE, "rb").read()).hexdigest() == SHA1)
    dit("base", (len(d), "lignes,", d.index.get_level_values(0).nunique(), "indicateurs"), len(d) == 24 * 10 * 15 and set(d.index.get_level_values(0)) == {q["officiel"] for q in I} | {AFD})
    p = d[d.est_diffuse == "diff"]; g = p.index.get_level_values(0) == "Cambriolages de logement"; h, l = p[~g], p[g]; e = (h.nombre / h.insee_pop * 1000 - h.taux_pour_mille).abs().max(); el = (l.nombre / l.insee_log * 1000 - l.taux_pour_mille).abs().max(); ll = (l.nombre / l.taux_pour_mille * 1000 - l.insee_log).abs(); flou = 5.1e-8 / l.taux_pour_mille * l.insee_log
    dit("taux recalculé depuis le nombre et la population", f"{len(h)} valeurs publiées, écart au plus {e:.0e} (la base donne 7 décimales)", e <= 5.1e-8)
    dit("taux recalculé depuis le nombre et les logements", f"{len(l)} valeurs publiées, écart au plus {el:.3f} pour 1 000 ; le ministère divise par un nombre de logements non arrondi, à {ll.max():.2f} logement au plus de l'entier publié", (ll <= .5 + flou).all() and len(h) + len(l) == len(p))
    n = [len(s) for q in I for k in K for s in V[q["id"]][k]]; dit("communes x années x indicateurs", (len(K), "x", len(D["annees"]), "x", len(I), "=", sum(n) // 2), K == [c["code"] for c in communes()] and len(K) == 24 and D["annees"] == ANNEES and len(I) == len(V) == 14 and set(n) == {10} and sum(n) == 2 * 3360)
    S = [(d.loc[(off, k, a)], N[j], T[j]) for q in I for off in [q["officiel"]] for k in K for N, T in [V[q["id"]][k]] for j, a in enumerate(ANNEES)]; S2 = [(d.loc[(AFD, k, a)], x) for q in I if "dont" in q for k in K for a, x in zip(ANNEES, q["dont"]["nombre"][k])]
    nd = sum(s.est_diffuse == "ndiff" for s, *_ in S); dit("non publié : toujours null, jamais un nombre ; et rien d'autre n'est null", (nd, "sur", len(S), "; amendes :", sum(s.est_diffuse == "ndiff" for s, _ in S2), "sur", len(S2)), all((s.est_diffuse == "ndiff") == (n is None) == (t is None) for s, n, t in S) and len(S2) == 240 and all((s.est_diffuse == "ndiff") == (n is None) for s, n in S2))
    dit("valeurs publiées recopiées juste", "", all(n is None or n == s.nombre and abs(t - s.taux_pour_mille) <= .005001 for s, n, t in S) and all(n is None or n == s.nombre for s, n in S2))
    N25 = lambda i: V[i]["44109"][0][9]; x = [N25(i) for i in ("cambriolages", "vols_dans_vehicules", "degradations")]; dit("Nantes 2025 : cambriolages, vols dans les véhicules, dégradations", x, x == [1227, 2392, 2895])
    z = [(N, j) for q in I for N, _ in V[q["id"]].values() for j in range(10) if N[j] == 0]; dit("zéros", (len(z), "; plus petit nombre publié après zéro :", min(n for _, n, _ in S if n)), all(N[a] in (0, None) for N, j in z for a in ((0, 1, 2) if j < 2 else (j - 2, j - 1))) and min(n for _, n, _ in S if n) >= 5)
    c5 = sum(N[j] is None and any(N[j + 1:j + 3]) for q in I for N, _ in V[q["id"]].values() for j in range(2, 10)); print(f"    d'après la règle des trois années, {c5} valeurs non publiées sur {nd} avaient quand même au moins 5 faits : elles précèdent de peu une année publiée")
    dit("2016, 2017 et 2018 sont publiées ensemble, comme le dit la notice", "", all(len({x is None for x in N[:3]}) == 1 for q in I for N, _ in V[q["id"]].values()))
    u = next(q for q in I if "dont" in q); w = [(a, b) for k in K for a, b in zip(u["dont"]["nombre"][k], V[u["id"]][k][0]) if a is not None and b is not None]; dit("les amendes ne dépassent jamais l'usage, et aucune avant 2020", len(w), all(a <= b for a, b in w) and all(x == 0 for N in u["dont"]["nombre"].values() for x in N[:4]))
    z0 = sum(N[j] is None and 0 in N[j + 1:j + 3] for q in I for N, _ in V[q["id"]].values() for j in range(10)); dit("non publiées qui étaient de vrais zéros, d'après un zéro publié ensuite : aucun texte ne dit le contraire", z0, z0 > 0 and not re.search(r"(?i)pas (un|des) zéro", brut))
    sa = sum(a is None and bool(b) for k in K for a, b in list(zip(u["dont"]["nombre"][k], V[u["id"]][k][0]))[4:]); print(f"    usage publié mais part des amendes non publiée, depuis 2020 : {sa} fois ; la fiche le dit")
    dit("gens de passage : ni pour les cambriolages, ni pour les escroqueries ; élucidation : les stupéfiants seulement", "", {q["id"] for q in I if not q["visiteurs"]} == {"cambriolages", "escroqueries"} and all((q["date"] == "elucidation") == (q["unite"] == MEC) for q in I) and {q["date"] for q in I} <= set(D["textes"]))
    f = [n for _, n, _ in S if n]; dit(f"taux qui reposent sur moins de {PEU} faits", (sum(n < PEU for n in f), "sur", len(f), "nombres publiés non nuls"), D["peu"] == PEU)
    print("  part de chaque classe sur dix ans, en % des taux publiés, de la plus claire à la plus foncée :"); bord = 0
    for q in I:
        b = q["bornes"]; P = [(s.taux_pour_mille, t) for s, n, t in S if n is not None and s.name[0] == q["officiel"]]; c = np.digitize([t for _, t in P], b); h = np.bincount(c, minlength=5); bord += int((c != np.digitize([t for t, _ in P], b)).sum())
        dit("   " + q["nom"].ljust(39), (" / ".join(map(str, b)).ljust(18), (100 * h / h.sum()).round().astype(int).tolist(), "effectifs", h.tolist()), len(h) == 5 and h.min() > 0 and b == sorted(set(b)) and len(b) == 4)
    print(f"    la classe se lit sur le taux arrondi au centième, celui de la page : {bord} taux sur {sum(n is not None for _, n, _ in S)} passent ainsi juste au-dessus d'une borne")
    m = " ".join([*D["textes"].values(), *(q[c] for q in I for c in ("nom", "note", "groupe"))]); dit("mots écartés", re.findall(r"(?i)criminalit\w*|dangereu\w*|\w*sûre?s?\b|—|–", m), not re.search(r"(?i)criminalit|dangereu|—|–|\bsûre?s?\b", m) and m.lower().count("insécurité") == 1 and "l'insécurité ressentie" in D["textes"]["toujours"])
    dit("ni total, ni moyenne du département", "", "complement" not in brut and "total" not in brut.lower() and "moyenne" not in brut.lower()); dit("poids", f"{len(brut.encode()) / 1000:.1f} Ko", len(brut.encode()) < 60000)
    s = {q["id"]: q for q in json.load(open(C + "dates.json", encoding="utf-8"))["sources"]}.get("delinquance"); r = json.load(open(C + "sources.json", encoding="utf-8")).get("delinquance"); dit("source inscrite dans dates.json et sources.json", s and s["dates"], s and r and "25 juin 2026" in s["reserve"] and "9 juillet 2026" in s["reserve"])
    print("delinquance.json est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["verifier"]): sys.exit(__doc__)
    if not sys.argv[1:]: main()
    sys.exit(verifier())
