"""Télécharge les données brutes du jumeau numérique de Nantes dans data/jumeau/brut/ (rien n'est publié ici).

    .venv/bin/python -I app/scripts/jumeau_brut.py            tout ce qui manque
    .venv/bin/python -I app/scripts/jumeau_brut.py ign dvf    seulement ces étapes

Un fichier déjà présent n'est pas retéléchargé : l'effacer pour le mettre à jour.
Étapes : gros, portail, ign, georisques, brgm, dvf, energie, insee
"""
import json, os, sys, time, concurrent.futures as cf
import requests

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BRUT = os.path.join(RACINE, "data", "jumeau", "brut")
BB = [328000, 6676200, 371200, 6705000]                      # emprise de la carte, Lambert 93
COMMUNES = {f["properties"].get("code_insee") or f["properties"].get("code"): f["properties"]
            for f in json.load(open(os.path.join(RACINE, "data", "nm_communes.geojson")))["features"]}
S = requests.Session()
S.headers["User-Agent"] = "python-requests"


def get(url, **k):
    for essai in range(4):
        try:
            r = S.get(url, timeout=k.pop("timeout", 180), **k)
            if r.status_code < 500 and r.status_code != 429:
                r.raise_for_status()
                return r
        except (requests.ConnectionError, requests.Timeout):
            pass
        time.sleep(2 * (essai + 1))
    raise RuntimeError("échec : " + url)


def fichier(nom, url, **k):
    f = os.path.join(BRUT, nom)
    if os.path.exists(f) and os.path.getsize(f):
        return f"{nom} : déjà là"
    r = get(url, stream=True, timeout=600, **k)
    with open(f + ".partiel", "wb") as s:
        for b in r.iter_content(1 << 20):
            s.write(b)
    os.replace(f + ".partiel", f)
    return f"{nom} : {os.path.getsize(f) / 1e6:.1f} Mo"


def garde(nom, faire):
    f = os.path.join(BRUT, nom)
    if os.path.exists(f) and os.path.getsize(f):
        return f"{nom} : déjà là"
    d = faire()
    json.dump(d, open(f, "w"), ensure_ascii=False)
    n = len(d["features"]) if isinstance(d, dict) and "features" in d else len(d)
    return f"{nom} : {n} objets"


def routes():
    """Tronçons de route de la BD TOPO : beaucoup d'objets, lus par pages en parallèle et réduits aux champs utiles."""
    p = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames="BDTOPO_V3:troncon_de_route", outputFormat="application/json", srsName="EPSG:2154", count=5000,
             sortBy="cleabs", bbox=",".join(map(str, BB)) + ",urn:ogc:def:crs:EPSG::2154")
    garde = ("nature", "importance", "etat_de_l_objet", "position_par_rapport_au_sol", "largeur_de_chaussee", "sens_de_circulation", "nom_voie_ban_gauche", "vitesse_moyenne_vl")
    lire = lambda i: get("https://data.geopf.fr/wfs/ows", params={**p, "startIndex": i}).json()
    d = lire(0); total = d["totalFeatures"]; pages = [d]
    with cf.ThreadPoolExecutor(5) as ex:
        pages += ex.map(lire, range(5000, total, 5000))
    out = [{"type": "Feature", "geometry": {"type": f["geometry"]["type"], "coordinates": [[round(v, 1) for v in c[:2]] for c in f["geometry"]["coordinates"]]},
            "properties": {k: f["properties"].get(k) for k in garde}} for q in pages for f in q["features"]]
    if len(out) != total:
        raise RuntimeError(f"routes : {len(out)} lues sur {total}")
    return {"type": "FeatureCollection", "features": out}


def ponts():
    """Les routes au-dessus du sol, avec l'altitude de chaque point."""
    emprise = "BBOX(geometrie,%d,%d,%d,%d,'EPSG:2154')" % tuple(BB)
    fs = [f for n in "123" for f in wfs("BDTOPO_V3:troncon_de_route", f"position_par_rapport_au_sol='{n}' AND {emprise}")["features"]]
    return {"type": "FeatureCollection", "features": fs}


def wfs(couche, filtre=None, tri=None):
    """Toutes les pages d'une couche du service IGN, en Lambert 93."""
    base = "https://data.geopf.fr/wfs/ows"
    p = dict(service="WFS", version="2.0.0", request="GetFeature", typeNames=couche, outputFormat="application/json",
             srsName="EPSG:2154", count=5000)
    if filtre:
        p["cql_filter"] = filtre
    else:
        p["bbox"] = ",".join(map(str, BB)) + ",urn:ogc:def:crs:EPSG::2154"
    if tri:
        p["sortBy"] = tri
    out, total = [], None
    while total is None or len(out) < total:
        d = get(base, params={**p, "startIndex": len(out)}).json()
        total = d.get("totalFeatures") or d.get("numberMatched") or 0
        if not d["features"]:
            break
        out += d["features"]
    if total and len(out) != total:
        raise RuntimeError(f"{couche} : {len(out)} objets lus sur {total}")
    return {"type": "FeatureCollection", "features": out}


ODS = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/244400404_"
PDL = "https://data.paysdelaloire.fr/api/explore/v2.1/catalog/datasets/"
FIXE = "https://static.data.gouv.fr/resources/"
BDNB = "https://open-data.s3.fr-par.scw.cloud/bdnb_millesime_2026-02-b/millesime_2026-02-b_dep44/"
MELODI = "https://api.insee.fr/melodi/file/"

GROS = {
    "bdnb44.zip": BDNB + "open_data_millesime_2026-02-b_dep44_csv.zip",
    "lcz.zip": "https://www.data.gouv.fr/api/1/datasets/r/dfe6ad34-28fe-4cd2-a5c5-94573d1b0322",
    "filosofi.zip": "https://www.insee.fr/fr/statistiques/fichier/8735162/Filosofi2021_carreaux_200m_csv.zip",
    "bpe.zip": "https://www.insee.fr/fr/statistiques/fichier/8217525/BPE25.zip",
    "bruit44.zip": FIXE + "cartes-de-bruit-strategiques-des-reseaux-routiers-et-ferroviaires-non-concedes-directive-europeenne-2002-49-ce/20250409-133602/cbs2022-departement-044.zip",
    "icu.zip": FIXE + "cartographie-nationale-des-indicateurs-lies-a-lilot-de-chaleur-urbain/20250114-092141/indicateurs-icu.zip",
    "icu_veg.zip": FIXE + "cartographie-nationale-des-indicateurs-lies-a-lilot-de-chaleur-urbain/20260309-144301/veg-progressive-mitigation.zip",
}
PORTAIL = {
    "arbres.json": ODS + "patrimoine-arbore-nantes-metropole/exports/json",
    "fraicheur.geojson": ODS + "ilot-fraicheur-nantes-metropole/exports/geojson",
    "zh.geojson": PDL + "200055127_zones_humides_sageel_20220/exports/geojson",
    "corridors.geojson": PDL + "234400034_srce-corridors-cours-deau-assurant-des-connexions-entre-des-reservoirs/exports/geojson",
}
IGN = {
    "iris.geojson": ("STATISTICALUNITS.IRIS:contours_iris", None),
    "znieff1.geojson": ("patrinat_znieff1:znieff1", None),
    "sic.geojson": ("patrinat_sic:sic", None),
    "zps.geojson": ("patrinat_zps:zps", None),
    "haies.geojson": ("HAIES.BOCAGES:haie", None),
    "foret.geojson": ("LANDCOVER.FORESTINVENTORY.V2:formation_vegetale", None),
    "ouvrages.geojson": ("BDTOPO_V3:construction_ponctuelle", None),
    "pylones.geojson": ("BDTOPO_V3:pylone", None),
    "voie_ferree.geojson": ("BDTOPO_V3:troncon_de_voie_ferree", None),
    "plu.geojson": ("wfs_du:zone_urba", "partition='DU_244400404'"),
}


def georisques():
    def une(c):
        out, p = [], 1
        while True:
            d = get("https://georisques.gouv.fr/api/v1/installations_classees", params=dict(code_insee=c, page=p, page_size=100)).json()
            out += d["data"]
            if p >= d.get("total_pages", 1):
                return out
            p += 1
    with cf.ThreadPoolExecutor(4) as ex:
        return [x for l in ex.map(une, COMMUNES) for x in l]


def energie():
    base = "https://opendata.agenceore.fr/data-fair/api/v1/datasets/consommation-annuelle-d-electricite-et-gaz-par-iris/lines"
    out, url, par, total = [], base, dict(size=10000, qs="code_epci:244400404"), None      # « total » n'est donné que sur la première page
    while url:
        d = get(url, params=par).json()
        out += d["results"]
        total = total or d.get("total")
        url, par = (d.get("next") if d["results"] else None), None
    if len(out) != total:
        raise RuntimeError(f"énergie : {len(out)} lignes lues sur {total}")
    return out


def etapes():
    E = {}
    E["gros"] = [lambda n=n, u=u: fichier(n, u) for n, u in GROS.items()]
    E["portail"] = [lambda n=n, u=u: fichier(n, u) for n, u in PORTAIL.items()]
    def gtfs():
        d = get(ODS + "transports_commun_naolib_nantes_metropole_gtfs/records?limit=1").json()["results"][0]
        return fichier("gtfs.zip", d["fichier"]["url"])
    E["portail"].append(gtfs)
    E["ign"] = [lambda n=n, c=c: garde(n, lambda: wfs(*c)) for n, c in IGN.items()]
    E["ign"] += [lambda: garde("routes.geojson", routes), lambda: garde("ponts.geojson", ponts)]
    E["georisques"] = [lambda: garde("icpe.json", georisques)]
    w = "https://geoservices.brgm.fr/risques?service=WMS&version=1.3.0&request=GetMap&styles=&crs=EPSG:2154&bbox=" + ",".join(map(str, BB))
    E["brgm"] = [lambda n=n, c=c: fichier(n, f"{w}&layers={c}&width=1800&height=1200&format=image/png&transparent=true")
                 for n, c in (("argiles.png", "ALEARG_REALISE"), ("nappes.png", "REMNAPPE"))]
    os.makedirs(os.path.join(BRUT, "dvf"), exist_ok=True)
    E["dvf"] = [lambda a=a, c=c: fichier(f"dvf/{a}_{c}.csv", f"https://files.data.gouv.fr/geo-dvf/latest/csv/{a}/communes/44/{c}.csv")
                for a in range(2021, 2026) for c in COMMUNES]
    E["energie"] = [lambda: garde("energie.json", energie)]
    E["insee"] = [lambda n=n: fichier(f"rp_{n}.zip", f"{MELODI}DS_RP_{n}_IRIS/DS_RP_{n}_IRIS_2023_CSV_FR") for n in ("POPULATION_PRINC", "LOGEMENT_PRINC")]
    return E


if __name__ == "__main__":
    os.makedirs(BRUT, exist_ok=True)
    E = etapes()
    choix = sys.argv[1:] or list(E)
    rate = 0
    with cf.ThreadPoolExecutor(8) as ex:
        for f in cf.as_completed([ex.submit(t) for e in choix for t in E[e]]):
            try:
                m = f.result()
                if "déjà" not in m and not m.startswith("dvf/"):
                    print(m, flush=True)
            except Exception as e:
                rate += 1
                print("ÉCHEC", str(e)[:200], flush=True)
    print("terminé,", rate, "échec(s)")
    sys.exit(bool(rate))
