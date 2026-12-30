"""L'air à Nantes : ce que les stations mesurent depuis 2000, le premier confinement heure par heure, et deux cartes de 2025 en trois teintes.

    .venv/bin/python -I app/scripts/jumeau_air.py lire      interroge l'API d'Air Pays de la Loire (15 Mo au plus), garde les réponses dans data/jumeau/canicule/air/api/
    .venv/bin/python -I app/scripts/jumeau_air.py ecrire    contrôles, puis app/site/jumeau/simulation/air.json
    .venv/bin/python -I app/scripts/jumeau_air.py cartes    app/site/jumeau/couches/air_no2.png et air_pm25.png, relues sur 20 points

Les mesures heure par heure de la vue « En ce moment » ne passent pas par ici : la page les lit elle-même (app/site/jumeau/tableau.js, airDirect). Les stations en service y sont écrites à la main (POSTES) : à revoir quand « lire » trouve une station nouvelle ou arrêtée.

Trois choses à ne pas mélanger
  mesuré    les stations : moyennes annuelles, jours, heures, telles que publiées. Une année est dite non valide quand le producteur la marque ainsi (en principe, moins de 85 % de mesures).
  calculé   les cartes 2025 au pas de 10 m, faites par Air Pays de la Loire : valeurs entières, d'une seule année, sans suite d'une année à l'autre. Ce n'est pas « l'air de votre rue ».
  compté    les jours au-dessus du niveau journalier de l'OMS : comptés par le producteur, recomptés ici quand les jours ont été lus.
Boulevard Victor-Hugo (jusqu'au début de 2022) et boulevard des Frères-Goncourt (depuis décembre 2021) sont deux endroits différents : jamais une seule courbe.

Piège de la source, vérifié sur 555 jours de 2020 : l'heure publiée est celle de la FIN de la mesure, en temps universel ; le jour publié est la moyenne des heures 1 à 24.
Autre limite : la carte du NO2 monte en halo autour de la station Goncourt. Il est probable, non vérifié, que le producteur s'en sert pour la caler ; l'accord à cet endroit ne dit donc rien des autres rues. La page le dit (phrase_tache).
La carte 2024 n'est ni montrée ni comparée : d'après la recherche du 29 décembre 2026, non recalculé ici, elle raterait le contrôle au bord du trafic (20 contre 24, -17 %).

Règles de contrôle fixées avant de lire les réponses (en plus des critères déjà écrits dans la recherche du 29 décembre 2026) :
  semaine            du lundi au vendredi, gardée si au moins 4 jours valides à chaque station
  témoins 2021-2023  semaines entières de mars et d'avril ; part du boulevard = Victor-Hugo moins Bouteillerie ; au moins 9 sur 10 au-dessus de 2,5 µg/m3
  Trentemoult        semaine du 23 mars 2020 sous TOUTES les semaines du 6 janvier au 13 mars
  milieu urbain      moyenne de Bouteillerie, Chauvinière et Trentemoult
  années recalculées toutes celles lues en entier, plus quatre par polluant tirées au sort (graine 20261229) parmi les années valides depuis 2010
Données : Air Pays de la Loire, https://data.airpl.org. Mesures : licence ODbL 1.0. Cartes : une autre licence, à confirmer (d'après la recherche du 29 décembre 2026, la fiche écrit CC BY-SA mais son lien mène à CC BY 3.0).
"""
import json, random, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np, rasterio
from PIL import Image
from pyproj import Transformer

R = Path(__file__).resolve().parents[2]; A = R / "data/jumeau/canicule/air"; B = A / "api"; S = R / "app/site/jumeau"; U = "https://data.airpl.org/api/v1/"; Q = "code_configuration_de_mesure__code_point_de_prelevement__"
POL = {"NO2": "03", "PM2,5": "39", "PM10": "24", "O3": "08"}; NOM = {"NO2": "NO2", "PM2,5": "PM2.5", "PM10": "PM10", "O3": "O3"}; PLAFOND = 15e6
NM = {"44009", "44018", "44020", "44024", "44026", "44035", "44047", "44074", "44094", "44101", "44109", "44114", "44120", "44143", "44150", "44162", "44166", "44171", "44172", "44190", "44194", "44198", "44204", "44215"}
VH, BO, CH, TR, GO, PR, CO = "FR23140", "FR23188", "FR23107", "FR23238", "FR23251", "FR23259", "FR23239"; QUATRE = (VH, BO, CH, TR)
JOLI = {VH: "Boulevard Victor-Hugo", BO: "Bouteillerie", CH: "La Chauvinière", TR: "Trentemoult", GO: "Boulevard des Frères-Goncourt", PR: "Prairie au Duc", CO: "Les Couëts", "FR23058": "Usine des eaux", "FR23060": "Strasbourg", "FR23076": "Jardin botanique", "FR23059": "Sainte-Luce-sur-Loire", "FR23067": "Couëron, vélodrome", "FR23108": "Auvigné", "FR23113": "Square de la Gironde", "FR23122": "Laboratoire d'hygiène, boulevard Victor-Hugo", "FR23137": "Rue des Corbières", "FR23157": "Les Épinettes", "FR23179": "La Balinière", "FR23199": "Boulevard Eugène-Orieux"}
COMMUNE = {"FR23122": "Nantes", "FR23137": "Saint-Sébastien-sur-Loire", "FR23172": "Thouaré-sur-Loire"}      # la fiche de FR23122 dit La Chapelle-sur-Erdre, mais son point est sur l'île de Nantes
OMS_AN, OMS_JOUR, UE_2030 = {"NO2": 10, "PM2,5": 5, "PM10": 15}, {"NO2": 25, "PM2,5": 15, "PM10": 45, "O3": 100}, {"NO2": 20, "PM2,5": 10, "PM10": 20}
E = (351200, 6685000, 360200, 6694000); O = (354500, 6688350); PAS = 10
TEINTES = ["#9dc8f7", "#f9bc92", "#c2521a"]                        # la page lit le ROUGE de chaque point : 157, 249, 194 sont les numéros de classe
CARTES = {"NO2": ("2025_NO2_Moy.tif", "air_no2.png"), "PM2,5": ("2025_PM25_Moy.tif", "air_pm25.png")}


# ------------------------------------------------------------------ lire
def demande(nom, chemin, **k):
    """Toutes les pages d'une requête, 1 000 lignes à la fois (0,5 Mo environ). Rien n'est redemandé si la réponse est déjà là."""
    B.mkdir(parents=True, exist_ok=True); i = 0
    while True:
        f = B / f"{nom}_{i}.json"
        if not f.exists():
            if sum(g.stat().st_size for g in B.glob("*.json")) > PLAFOND - 6e5: raise SystemExit("plafond de 15 Mo atteint : arrêt")
            u = U + chemin + "?" + urllib.parse.urlencode({"count": "true", "limit": 1000, "offset": 1000 * i, **k}, safe=",:"); f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "client-python"}), timeout=90).read()); time.sleep(.4)
        d = json.loads(f.read_text())
        if k.get("limit") or 1000 * (i + 1) >= d["count"]: return       # « next » est rempli même à la dernière page
        i += 1


def lignes(nom): return [x for f in sorted(B.glob(nom + "_[0-9]*.json")) for x in json.loads(f.read_text())["results"]]


def jours(p, s, a, b): demande(f"jour_{POL[p]}_{s}_{a[:7]}", "mesure/journaliere/", **{Q + "code_polluant": POL[p], Q + "code_station__in": s + ",", "date_heure_tu__range": f"{a},{b}"})


def lire():
    f = B / "stations.json"; B.mkdir(parents=True, exist_ok=True)
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(U + "mesure/station-geojson/?" + urllib.parse.urlencode({"limit": 1000, "code_commune__code_departement__in": "44,"}, safe=","), headers={"User-Agent": "client-python"}), timeout=90).read())
    for p, c in POL.items():
        demande(f"an_{c}", "mesure/annuelle/", **{Q + "code_polluant": c, Q + "code_station__code_commune__code_departement__in": "44,"})
        demande(f"oms_{c}", "mesure/statistique/", **{Q + "code_polluant": c, Q + "code_station__code_commune__code_departement__in": "44,", "metrique_mesure__code": "daysAboveOMS"})
    for s in QUATRE: demande(f"heure_03_{s}", "mesure/horaire/", **{Q + "code_polluant": "03", Q + "code_station__in": s + ",", "date_heure_tu__range": "2020-01-31,2020-07-01"})
    for s, a, b in ((VH, 2017, 2022), (BO, 2017, 2023), (CH, 2020, 2020), (TR, 2020, 2020), (GO, 2025, 2025), (BO, 2025, 2025)):
        for y in range(a, b + 1): jours("NO2", s, f"{y}-01-01", f"{y}-12-31")
    for s in (CH, TR):
        for y in (2017, 2018, 2019, 2021): jours("NO2", s, f"{y}-02-01", f"{y}-06-30")
    for p in ("NO2", "PM2,5"): jours(p, PR, "2025-03-01", "2026-02-28")
    for p, s, y in tirage(): jours(p, s, f"{y}-01-01", f"{y}-12-31")
    for s in (VH, CH, TR): demande(f"dernier_03_{s}", "mesure/journaliere/", limit=1, **{Q + "code_polluant": "03", Q + "code_station__in": s + ","})
    print("réponses gardées :", len(list(B.glob("*.json"))), "fichiers,", round(sum(g.stat().st_size for g in B.glob("*.json")) / 1e6, 2), "Mo")


# ------------------------------------------------------------------ outils
def stations(): return {f["code"]: f for f in json.loads((B / "stations.json").read_text())["features"] if f["code_commune"] in NM}


def annuel(p):
    o = {}; st = stations()
    for x in lignes(f"an_{POL[p]}"):
        if x["code_station"] in st and x["metrique_mesure_code"] == "aMean" and x["valeur"] is not None: o.setdefault(x["code_station"], {})[int(x["date_heure_tu"][:4])] = (x["valeur"], x["validite"] is True)
    return {s: v for s, v in sorted(o.items()) if any(ok for _, ok in v.values())}


def tirage():
    r = random.Random(20261229); return [(p, *c) for p in ("PM2,5", "PM10", "O3") for c in sorted(r.sample(sorted((s, y) for s, v in annuel(p).items() for y, (_, ok) in v.items() if ok and y >= 2010), 4))]


def quotidien(p, s):
    """{jour: valeur non arrondie}, jours validés seulement ; en 2026, une partie n'est pas encore validée : gardée si elle n'est pas refusée."""
    return {date.fromisoformat(x["date_heure_tu"][:10]): x["valeur_originale"] for x in lignes(f"jour_{POL[p]}_{s}_*") if x["valeur_originale"] is not None and (x["validite"] is True or x["validite"] is None and x["date_heure_tu"] >= "2026")}


def entre(d, a, b): return [v for k, v in d.items() if date.fromisoformat(a) <= k <= date.fromisoformat(b)]


def moy(v): return float(np.mean(v)) if len(v) else float("nan")


def semaine(d, lundi):
    v = [d[lundi + timedelta(i)] for i in range(5) if lundi + timedelta(i) in d]; return moy(v) if len(v) >= 4 else None


def lundis(a, b):
    k = date.fromisoformat(a); k += timedelta(-k.weekday() % 7); o = []
    while k + timedelta(4) <= date.fromisoformat(b): o.append(k); k += timedelta(7)
    return o


def code36(v, m=1):
    """Deux signes par valeur, en base 36 ; « .. » = pas de mesure valide."""
    c = "0123456789abcdefghijklmnopqrstuvwxyz"; o = ""
    for x in v: k = None if x is None else max(0, round(x * m)); assert k is None or k < 1296; o += ".." if k is None else c[k // 36] + c[k % 36]
    return o


def fr(v, d=1): return f"{v:.{d}f}".replace(".", ",")


def heures(s): return {datetime.fromisoformat(x["date_heure_tu"][:19]) - timedelta(hours=1): x["valeur_originale"] for x in lignes(f"heure_03_{s}") if x["validite"] is True and x["valeur_originale"] is not None}      # début de l'heure, TU


# ------------------------------------------------------------------ carte contre stations
L93 = Transformer.from_crs(4326, 2154, always_xy=True)


def ici(tif, s):
    """Valeur de la carte au point publié de la station, puis la plus haute à moins de 30 m."""
    x, y = L93.transform(*stations()[s]["geometry"]["coordinates"])
    with rasterio.open(A / tif) as d: a = d.read(1); i, j = d.index(x, y)
    return int(a[i, j]), int(a[i - 3:i + 4, j - 3:j + 4].max())


def controles():
    V = []; dit = lambda nom, regle, ok, mesure, vu="": V.append({"nom": nom, "regle": regle, "verdict": "réussi" if ok is True else "raté" if ok is False else ok, "resultat": mesure, **({"deja_vu": vu} if vu else {})})
    # 1. années recalculées depuis les jours
    L = []; entiers = {("NO2", s, y) for s, a, b in ((VH, 2017, 2022), (BO, 2017, 2023), (CH, 2020, 2020), (TR, 2020, 2020), (GO, 2025, 2025), (BO, 2025, 2025)) for y in range(a, b + 1)} | set(tirage())
    for p, s, y in sorted(entiers):
        v = entre(quotidien(p, s), f"{y}-01-01", f"{y}-12-31"); pub = annuel(p).get(s, {}).get(y)
        if pub: L.append((p, s, y, len(v), moy(v), *pub))
    ok = [q for q in L if q[6]]; loin = [q for q in ok if not abs(q[4] - q[5]) <= .5]
    for q in L: print("   ", q[0], JOLI.get(q[1], q[1]), q[2], f"{q[3]} jours, recalculé {q[4]:.2f}, publié {q[5]}", "" if q[6] else "(année non valide, hors contrôle)", "<-- écart" if q in loin else "")
    dit("Moyenne annuelle recalculée depuis les jours", "écart de 0,5 µg/m3 au plus dans 95 % des cas", len(ok) - len(loin) >= .95 * len(ok), f"{len(ok) - len(loin)} années sur {len(ok)} ; écart le plus fort {fr(max(abs(q[4] - q[5]) for q in ok), 2)}. " + f"Années dites valides avec moins de 310 jours lus : {sum(q[3] < 310 for q in ok)}. Hors règle : " + " ; ".join(f"{q[0]} {JOLI.get(q[1], q[1])} {q[2]}, {fr(q[4], 2)} contre {fr(q[5])} publié, {q[3]} jours lus" for q in loin) + ". Le producteur arrondit ses moyennes à l'entier au-dessus de 10. Contrôle de lecture : ce sont les mêmes appareils.")
    e = []
    for s in QUATRE:
        h, d = heures(s), quotidien("NO2", s)
        for i in range(1, 149):
            k = date(2020, 2, 1) + timedelta(i); g = [h.get(datetime(k.year, k.month, k.day, q)) for q in range(24)]
            if None not in g and k in d: e.append(abs(moy(g) - d[k]))
    dit("Jour publié contre ses 24 heures, février à juin 2020", "pas de seuil annoncé avant : constat", "constat", f"écart le plus fort {fr(max(e), 2)} µg/m3 sur {len(e)} jours : heures et jours racontent la même chose")
    # 2. confinement
    D = {s: quotidien("NO2", s) for s in QUATRE}; conf = lambda s, y, a="03-18", b="05-10": moy(entre(D[s], f"{y}-{a}", f"{y}-{b}")); pc = lambda a, b: 100 * (a / b - 1)
    e = pc(conf(VH, 2020), conf(VH, 2019)); dit("Victor-Hugo, du 18 mars au 10 mai, 2020 face à 2019", "entre -55 et -75 % (publié : -65 %)", -75 <= e <= -55, f"{fr(e, 0)} % ({fr(conf(VH, 2020))} contre {fr(conf(VH, 2019))} µg/m3)", "du 17 mars au 10 mai")
    F = (BO, CH, TR); a, b = (moy([conf(s, y) for s in F]) for y in (2020, 2019)); e = pc(a, b); dit("Milieu urbain, mêmes dates (Bouteillerie, Chauvinière, Trentemoult)", "entre -44 et -64 % (publié : -54 %)", -64 <= e <= -44, f"{fr(e, 0)} % ({fr(a)} contre {fr(b)} µg/m3) ; " + ", ".join(f"{JOLI[s]} {fr(pc(conf(s, 2020), conf(s, 2019)), 0)} %" for s in F), "Bouteillerie et Chauvinière en partie")
    part = lambda k: None if None in (u := (semaine(D[VH], k), semaine(D[BO], k))) else u[0] - u[1]
    T = [(k, part(k)) for y in (2021, 2022, 2023) for k in lundis(f"{y}-03-01", f"{y}-04-30")]; W = [(k, v) for k, v in T if v is not None]; n = sum(v > 2.5 for _, v in W); print("    témoins, part du boulevard :", *(f"{k} {'absent' if v is None else round(v, 1)}" for k, v in T)); par = {y: sum(k.year == y for k, _ in W) for y in (2021, 2022, 2023)}; s23 = part(date(2020, 3, 23))
    dit("Témoins : part du boulevard (Victor-Hugo moins Bouteillerie), mars et avril 2021 à 2023", "au-dessus de 2,5 µg/m3 dans au moins 9 semaines sur 10", bool(W) and n >= .9 * len(W), f"{n} semaines sur {len(W)}, toutes en 2021 : la station a fermé le 2 janvier 2022, 2022 et 2023 ne peuvent pas être contrôlées ; la plus basse {fr(min(v for _, v in W)) if W else '-'}, contre {fr(s23)} la semaine du 23 mars 2020"); assert par[2022] == par[2023] == 0
    G = sorted((round(v, 1), k) for y in range(2017, 2022) for k in lundis(f"{y}-01-01", f"{y}-12-31") if (v := part(k)) is not None); B_ = [k for v, k in G if v <= 2.5 and k.year != 2020]
    suites = [(moy(u), k) for k in lundis("2017-01-01", "2021-12-31") if None not in (u := [part(k + timedelta(7 * i)) for i in range(4)])]; bas4 = min(suites); conf4 = min(v for v, k in suites if date(2020, 3, 16) <= k <= date(2020, 4, 13)); MA = [v for y in (2017, 2018, 2019, 2021) for k in lundis(f"{y}-03-01", f"{y}-04-30") if (v := part(k)) is not None]; assert bas4[1].year != 2020 and bas4[0] < conf4      # sinon, phrase à récrire
    dit("Part du boulevard, toutes les semaines de 2017 à 2021", "pas de seuil annoncé avant : constat", "constat", f"la semaine du 23 mars 2020 a la plus petite part des {len(G)} semaines ({fr(G[0][0])}) ; mais {len(B_)} semaines ordinaires passent aussi sous 2,5 (" + ", ".join(k.strftime("%d/%m/%Y") for k in sorted(B_)) + f"). Et quatre semaines de suite à partir du {bas4[1].strftime('%d/%m/%Y')} font une part moyenne de {fr(bas4[0])}, plus basse que les quatre plus basses du confinement ({fr(conf4)}) : ni une semaine ni une suite de semaines basses ne suffit à désigner le confinement. À la même saison, en revanche (mars et avril 2017, 2018, 2019 et 2021), la plus basse des {len(MA)} semaines est à {fr(min(MA))}"); assert G[0][1] == date(2020, 3, 23)
    AV = [(k, semaine(D[TR], k)) for k in lundis("2020-01-06", "2020-03-13")]; t = semaine(D[TR], date(2020, 3, 23)); av = [v for _, v in AV if v is not None]; print("    Trentemoult, semaines :", *(f"{k} {v if v is None else round(v, 1)}" for k, v in AV), "| 23 mars", round(t, 1)); sous = sum(t < v for v in av)
    dit("Trentemoult, semaine du 23 mars 2020", "sous toutes les semaines du 6 janvier au 13 mars", sous == len(av), f"{fr(t)} µg/m3 ; sous {sous} semaines sur {len(av)} (de {fr(min(av))} à {fr(max(av))})", "")
    M = [D[VH].get(date(2020, *q)) for q in ((1, 7), (1, 14), (1, 21), (1, 28), (2, 4), (2, 11), (3, 3), (3, 10))]; M = [v for v in M if v is not None]; v = D[VH][date(2020, 3, 17)]
    dit("Victor-Hugo, le 17 mars 2020", "« comme d'habitude » si la valeur est dans la plage des mardis ordinaires", min(M) <= v <= max(M), f"{fr(v)} µg/m3, pour {len(M)} mardis de {fr(min(M))} à {fr(max(M))}", "oui")
    # 3. cartes contre stations
    c = {}; K = {}
    for p, (tif, _) in CARTES.items():
        for s in stations():
            an = annuel(p).get(s, {}).get(2025); m = an[0] if an and an[1] else None
            if s == PR: d = quotidien(p, PR); u = [d.get(date(2025, 3, 1) + timedelta(i)) for i in range(365)]; q = [x for x in u if x is not None]; m = moy(q) if len(q) >= .85 * 365 else None; print(f"    Prairie au Duc {p} : {len(q)} jours sur 365 (mars 2025 à février 2026), moyenne {moy(q):.2f}"); K[p] = len(q)
            if m is not None: c[p, s] = (m, *ici(tif, s)); print(f"    carte {p} {JOLI.get(s, s)} : mesuré {m:.1f}, carte {c[p, s][1]}, plus haut à moins de 30 m {c[p, s][2]}")
    for p in CARTES:
        f = [(s, *v) for (q, s), v in c.items() if q == p and s not in (GO, PR)]; x = max(abs(q[2] - q[1]) for q in f); dit(f"Carte {p} 2025 contre les stations de fond", "écart de 2 µg/m3 au plus", x <= 2, " ; ".join(f"{JOLI[s]} : carte {b}, mesuré {fr(a)}" for s, a, b, _ in f), "oui ; ces stations ont pu servir à caler la carte")
        if (p, PR) in c: a, b, _ = c[p, PR]; dit(f"Carte {p} 2025 contre Prairie au Duc", "écart de 2 µg/m3 au plus sur 12 mois complets", abs(a - b) <= 2, f"carte {b}, mesuré {fr(a)} de mars 2025 à février 2026 ({K[p]} jours) : la période déborde de deux mois sur 2026", "mars à décembre 2025, NO2" if p == "NO2" else "")
        else: dit(f"Carte {p} 2025 contre Prairie au Duc", "écart de 2 µg/m3 au plus sur 12 mois complets", "non fait", f"seulement {K[p]} jours mesurés sur 365 : il en faut 85 %")
        a, b, h = c[p, GO]; e = pc(b, a); dit(f"Carte {p} 2025 au bord du trafic, boulevard des Frères-Goncourt", "écart de 15 % au plus", abs(e) <= 15, f"carte {b}, mesuré {fr(a)} ({fr(e, 0)} %) ; la valeur la plus haute de la carte à moins de 30 m est {h}", "oui" if p == "NO2" else "")
    for s in (BO, GO):
        v = entre(quotidien("NO2", s), "2025-01-01", "2025-12-31"); m = float(np.percentile(v, 95)); b, _ = ici("2025_NO2_PercJ95.tif", s); dit(f"Jours de pointe 2025 (95e centile journalier du NO2), {JOLI[s]}", "écart de 20 % au plus", abs(pc(b, m)) <= 20, f"carte {b}, mesuré {fr(m)} µg/m3 sur {len(v)} jours ({fr(pc(b, m), 0)} %)")
    # 4. jours OMS recomptés
    N = []
    for p, s, y in sorted(entiers):
        q = oms(p).get(s, {}).get(y)
        v = entre(quotidien(p, s), f"{y}-01-01", f"{y}-12-31")
        if p != "O3" and q is not None and len(v) >= .85 * 365: N.append((p, s, y, q, sum(np.floor(x + .5) > OMS_JOUR[p] for x in v), sum(x > OMS_JOUR[p] for x in v)))
    print("    jours OMS (publié, recompté arrondi, recompté sans arrondi) :", *(f"{p} {s} {y} {a}/{b}/{d}" for p, s, y, a, b, d in N), sep="\n      ")
    dit("Jours au-dessus du niveau journalier de l'OMS, recomptés", "pas de seuil annoncé avant : constat", "constat", f"{sum(a == b for *_, a, b, _ in N)} années sur {len(N)} identiques au compte du producteur, qui arrondit chaque jour à l'entier ; sans arrondi, jusqu'à {max(abs(d - a) for *_, a, _, d in N)} jours d'écart. Laissées de côté : les années lues à moins de 85 % des jours, et l'ozone")
    dit("Recoupement avec les fichiers européens", "99 % des heures à moins de 1 µg/m3", "non fait", "ces fichiers sont sur un autre site, que nous n'avons pas lu : le contrôle reste à faire")
    for q in V: print(f"  [{q['verdict'].upper()}] {q['nom']} | {q['regle']} | {q['resultat']}")
    return V, c


def oms(p):
    o = {}
    for x in lignes(f"oms_{POL[p]}"):
        if x["valeur"] is not None: o.setdefault(x["code_station"], {})[int(x["date_heure_tu"][:4])] = int(x["valeur"])
    return o


# ------------------------------------------------------------------ ecrire
def suite(v):
    a, b = min(v), max(v); return a, [v.get(y) for y in range(a, b + 1)]


def ecrire():
    V, c = controles(); st = stations(); an = {p: annuel(p) for p in POL}; J = {p: oms(p) for p in POL}; gardees = sorted({s for q in an.values() for s in q} | {PR}); F = []
    for s in gardees:
        f = st[s]; x, y = L93.transform(*f["geometry"]["coordinates"]); pts = [q for q in f["point_prelevement"] if q["polluant"] in NOM.values()]; conf = {q["polluant"]: [c for c in q["configuration_mesure"]] for q in pts}
        nat = sorted({q["nature_station"] for q in pts}); mes = {}
        for p, n in NOM.items():
            if conf.get(n): hs = all(q["etat"] == "HORS SERVICE" for q in pts if q["polluant"] == n); fin = max((k["date_hs"] or k["date_fin"] or "" for k in conf[n]), default="") if hs and all(k["date_hs"] or k["date_fin"] for k in conf[n]) else ""; der = lignes(f"dernier_03_{s}") if n == "NO2" and hs else []; mes[p] = {"debut": min(k["date_debut"] for k in conf[n]), "fin": (der[0]["date_heure_tu"][:10] if der else fin or str(max(an[p].get(s, {0: 0})) or "") or None) if hs else None, "en_service": not hs}
        F.append({"code": s, "nom": JOLI.get(s, f["nom"].capitalize()), "commune": COMMUNE.get(s, f["commune_nom"]), "type": {"Fond": "fond", "Trafic": "trafic"}.get(nat[0], "observation"), "en_service": f["etat"] == "EN SERVICE", "lon": round(f["geometry"]["coordinates"][0], 6), "lat": round(f["geometry"]["coordinates"][1], 6), "x": round(x - O[0], 1), "z": round(O[1] - y, 1), "mesures": mes})
    A_ = {}; J_ = {}
    for p in POL:
        A_[p] = {}; J_[p] = {}
        for s, v in an[p].items():
            a, L = suite(v); A_[p][s] = {"de": a, "v": [q and q[0] for q in L], "non_valides": [a + i for i, q in enumerate(L) if q and not q[1]]}
            j = {y: n for y, n in J[p].get(s, {}).items() if v.get(y, (0, False))[1]}
            if j: a, L = suite(j); J_[p][s] = {"de": a, "v": L}
    H = {}
    for s in QUATRE:                                               # à l'heure de Nantes ; le 29 mars, l'heure sautée reste vide
        h = {k.replace(tzinfo=ZoneInfo("UTC")).astimezone(ZoneInfo("Europe/Paris")).replace(tzinfo=None): v for k, v in heures(s).items()}; H[s] = [h.get(datetime(2020, 2, 1) + timedelta(hours=i)) for i in range(151 * 24)]; g = [v for v in H[s][45 * 24:46 * 24] if v is not None]; print(f"  {JOLI[s]} : {sum(v is not None for v in H[s])} heures sur 3623 ; 17 mars à l'heure de Nantes {moy(g):.1f} ({len(g)} h)")
    Dq = {s: quotidien("NO2", s) for s in QUATRE}; Q_ = {}
    for y in (2017, 2018, 2019, 2020, 2021): n = (date(y, 6, 30) - date(y, 2, 1)).days + 1; Q_[y] = {s: code36([Dq[s].get(date(y, 2, 1) + timedelta(i)) for i in range(n)], 10) for s in QUATRE}
    m = lambda s, y: round(moy(entre(Dq[s], f"{y}-03-17", f"{y}-05-10")), 1); manque = lambda s, y: 55 - len(entre(Dq[s], f"{y}-03-17", f"{y}-05-10")); bilan = {s: {y: None if manque(s, y) > 8 else m(s, y) for y in (2017, 2018, 2019, 2020, 2021)} for s in QUATRE}; print("  17 mars au 10 mai :", bilan); print("  jours manquants :", {s: {y: manque(s, y) for y in (2017, 2018, 2019, 2020, 2021)} for s in QUATRE})
    assert c["NO2", GO][:2] == (23, 20), "PHRASE à récrire"
    d = {"source": "Air Pays de la Loire, data.airpl.org ; mesures : ODbL 1.0 ; cartes : CC BY-SA d'après leur fiche, à confirmer", "lu_le": "2026-12-29", "unite": "µg/m3", "seuils": {"oms_an": OMS_AN, "oms_jour": OMS_JOUR, "europe_2030_an": UE_2030}, "notes": {"valide": "Année non valide : marquée ainsi par le producteur (en principe, moins de 85 % de mesures ; deux années dites valides en ont moins : PM2,5 Bouteillerie 2010, PM10 Chauvinière 2022). Elle reste en pâle, hors des traits.", "rues": "Boulevard Victor-Hugo et boulevard des Frères-Goncourt sont deux endroits différents : leurs traits ne se relient pas.", "jours_oms": "Jours au-dessus du repère : comptés par le producteur, chaque jour arrondi à l'entier. Ozone : en principe, plus haute moyenne sur 8 h du jour au-dessus de 100 ; règle de l'OMS, non recomptée ici. L'OMS admet 3 à 4 jours par an. Nous ne montrons que les années dont la moyenne est valide : la source publie aussi des comptes pour d'autres années.", "dates": "Le début et l'arrêt viennent en général de la fiche de la station. Le début est parfois plus ancien que les premières mesures publiées. Quelques arrêts ne s'accordent pas avec les moyennes publiées ensuite : nous montrons les deux, sans savoir laquelle des deux informations est fausse."},
         "stations": F, "annuel": A_, "jours_oms": J_, "confinement": {"polluant": "NO2", "lecture": "deux signes par valeur, base 36 ; « .. » = pas de mesure valide. heures : µg/m3, heure de Nantes, depuis le 1er février 2020 à 0 h ; la case 7 va de 7 h à 8 h. jours : dixièmes de µg/m3, depuis le 1er février de l'année, jours TU.", "du": "2020-03-17", "au": "2020-05-10", "heures": {s: code36(v) for s, v in H.items()}, "jours": Q_, "moyenne_17mars_10mai": bilan, "notes": "Victor-Hugo : rien du 4 au 12 juin 2020. Printemps 2021 : troisième confinement en avril, ce n'est pas une année ordinaire. La météo joue aussi sur ces valeurs."},
         "cartes": {p: {"image": f, "pas_m": PAS, "cadre_l93": E, "classes": [[t, h, [int(h[1:3], 16)]] for t, h in zip(noms(p), TEINTES)], "part_du_carre_pct": parts(f), "pile_sur_seuil_pct": pile(p), "stations": {s: {"mesure": round(v[0], 1), "carte": v[1]} for (q, s), v in c.items() if q == p}} for p, (_, f) in CARTES.items()}, "phrase_carte": PHRASE, "phrase_teintes": TEINTE, "phrase_tache": tache(F), "controles": V}
    f = S / "simulation/air.json"; f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"), allow_nan=False)); print(f"  air.json {f.stat().st_size / 1024:.1f} Ko"); assert f.stat().st_size < 60 * 1024


# ------------------------------------------------------------------ cartes
PHRASE = "Calcul d'Air Pays de la Loire pour 2025, pas une mesure. Au bord des rues passantes, il peut lire trop bas : boulevard des Frères-Goncourt, 20 sur la carte, 23 mesurés."


TEINTE = "La carte est arrondie au microgramme : le bord entre deux teintes n'est pas une frontière."


def tache(F):
    """La tache autour de la station Goncourt : ce que la carte y vaut vraiment, et la seule chose sûre sur sa cause."""
    assert [s["code"] for s in F if s["type"] == "trafic" and s["mesures"].get("NO2", {}).get("en_service")] == [GO], "PHRASE à récrire"
    with rasterio.open(A / CARTES["NO2"][0]) as d: a = d.read(1, window=d.window(*E))
    x, y = L93.transform(*stations()[GO]["geometry"]["coordinates"]); i, j = np.mgrid[0:900, 0:900]; r = np.hypot(E[0] + PAS * (j + .5) - x, E[3] - PAS * (i + .5) - y); o, u = OMS_AN["NO2"], UE_2030["NO2"]; h = (a > o) & (a <= u); p = 100 * float(np.isin(a[h], (o + 1, o + 2)).mean())
    print("  tache du NO2 : part des cases au-dessus de 10, par distance à la station :", *(f"{b} à {c} m {100 * (a[(r >= b) & (r < c)] > o).mean():.0f} %" for b, c in ((0, 500), (500, 1000), (1000, 1500), (4000, 6000))), f"; valeurs 11 ou 12 : {p:.1f} %"); assert p > 80 and (a[r < 500] > o).all()
    return f"Une grande tache entoure la station du boulevard des Frères-Goncourt, la seule encore en service au bord d'un grand axe. Le calcul s'appuie peut-être sur elle : nous ne l'avons pas vérifié. Sur la carte, {p:.0f} % des cases de cette teinte valent 11 ou 12, juste au-dessus de 10. La tache ne prouve pas que l'air y est moins bon qu'au centre."


def parts(png): n = np.bincount(np.asarray(Image.open(S / "couches" / png)).ravel(), minlength=4); return [round(100 * v / n.sum(), 2) for v in n[1:]]


def pile(p):
    """Part du carré dont la valeur, arrondie à l'entier, tombe juste sur un seuil : son côté du seuil n'est pas sûr."""
    with rasterio.open(A / CARTES[p][0]) as d: a = d.read(1, window=d.window(*E))
    return {str(s): round(100 * float(np.mean(a == s)), 2) for s in (OMS_AN[p], UE_2030[p])}


def noms(p): o, u = OMS_AN[p], UE_2030[p]; return [f"{o} ou moins (valeur arrondie)", f"{o + 1} à {u}", f"Plus de {u}"]      # valeurs entières : « {o} » peut cacher un peu plus que le niveau de l'OMS


def cartes():
    for p, (tif, png) in CARTES.items():
        with rasterio.open(A / tif) as d:
            i0, j0 = round((d.bounds.top - E[3]) / PAS), round((E[0] - d.bounds.left) / PAS); assert d.crs.to_epsg() == 2154 and abs(d.res[0] - PAS) < 1e-6 and (d.bounds.top - E[3]) % PAS == 0 and (E[0] - d.bounds.left) % PAS == 0; a = d.read(1)[i0:i0 + 900, j0:j0 + 900]; vide = d.nodata
        k = np.where(a == vide, 0, 1 + (a > OMS_AN[p]) + (a > UE_2030[p])).astype("u1"); im = Image.fromarray(k, "P"); im.putpalette([0, 0, 0] + [int(h[i:i + 2], 16) for h in TEINTES for i in (1, 3, 5)]); f = S / "couches" / png; im.save(f, optimize=True, transparency=0)
        n = np.bincount(k.ravel(), minlength=4) / k.size; print(f"  {png} {f.stat().st_size / 1024:.0f} Ko, {im.size} ; vide {n[0]:.1%}", *(f"{t} : {q:.2%}" for t, q in zip(noms(p), n[1:])), f"cases pile sur un seuil : {OMS_AN[p]} {np.mean(a == OMS_AN[p]):.1%}, {UE_2030[p]} {np.mean(a == UE_2030[p]):.1%} ; valeurs {a.min()} à {a.max()}", sep=" | ")
        # relecture comme la page : rouge du point, repère de la maquette ; la source est relue à part, par coordonnées
        rouge = np.asarray(Image.open(f).convert("RGBA")); g = np.random.default_rng(20261229); X, Y = g.uniform(E[0], E[2], 20), g.uniform(E[1], E[3], 20); num = [int(h[1:3], 16) for h in TEINTES]
        with rasterio.open(A / tif) as d: vrai = np.array([v[0] for v in d.sample(list(zip(X, Y)))]); C1 = lambda v: num[int(v > OMS_AN[p]) + int(v > UE_2030[p])]
        def lu(im, x, y): xp, zp = x - O[0], O[1] - y; return im[int((zp + 5650) / 9000 * im.shape[0]), int((xp + 3300) / 9000 * im.shape[1]), 0]
        bons = sum(lu(rouge, x, y) == C1(v) for x, y, v in zip(X, Y, vrai)); print("    20 points au hasard :", bons, "bons sur 20 ; valeurs de la source :", *vrai)
        # témoin : sur 20 points de chaque classe présente, une image retournée ou décalée doit se tromper
        P_ = [(E[0] + PAS * (j + .5), E[3] - PAS * (i + .5), num[q - 1]) for q in (1, 2, 3) if (k == q).any() for i, j in g.permutation(np.argwhere(k == q))[:20]]; juste = lambda im: sum(lu(im, x, y) == q for x, y, q in P_); print(f"    {len(P_)} points répartis entre les classes : image {juste(rouge)}, retournée nord-sud {juste(rouge[::-1])}, est-ouest {juste(rouge[:, ::-1])}, décalée de 200 m {juste(np.roll(rouge, 20, 1))}"); assert bons == 20 and juste(rouge) == len(P_)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("lire", "cartes", "ecrire"): print(f); globals()[f]()
