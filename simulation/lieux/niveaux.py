"""Les hauteurs d'eau aux stations d'un lieu, jour par jour (Hub'Eau, hydrométrie, hauteur maximale du jour HIXnJ) :

    .venv/bin/python simulation/lieux/niveaux.py quimperle      ->  data/quimperle/niveaux.json   (de même : rennes, brest)

Les stations sont dans simulation/lieux/lieux.py. Les pointes isolées, à plus de 50 cm de la médiane des 7 jours autour, sont écartées
(1,5 m aux stations où joue la marée). Le zéro de chaque échelle (m NGF) vient du référentiel de Hub'Eau, ou de lieux.py s'il y est donné.
Données : Hub'Eau (SCHAPI, DREAL Bretagne), Licence Ouverte.
"""
import json, os, sys, time
import pandas as pd, requests
from pyproj import Transformer
sys.path.insert(0, "simulation/lieux")
from lieux import LIEUX

LIEU = sys.argv[1]; C = LIEUX[LIEU]; MAREE = (C["maree"] or {}).get("station")
URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie"
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"
os.makedirs(f"data/{LIEU}", exist_ok=True); t0 = time.time(); R = {}
L93 = Transformer.from_crs(4326, 2154, always_xy=True)

def get(url, p):
    for k in range(6):
        try: r = S.get(url, params=p, timeout=120); r.raise_for_status(); return r.json()
        except Exception as e: print("  nouvel essai", e); time.sleep(10)
    raise RuntimeError(url)

def serie(code):
    d, url, p = {}, f"{URL}/obs_elab", dict(code_entite=code, grandeur_hydro_elab="HIXnJ", size=5000, format="json")
    while url:
        j = get(url, p)
        for o in j["data"]:
            if o["resultat_obs_elab"] is not None: d[o["date_obs_elab"]] = o["resultat_obs_elab"] / 1000   # mm -> m
        url, p = j.get("next"), None
    return d

for k, (code, nom) in C["stations"].items():
    ref = get(f"{URL}/referentiel/stations", dict(code_station=code, format="json"))["data"][0]
    x, y = L93.transform(ref["longitude_station"], ref["latitude_station"])
    h = serie(code); print(f"{nom} : {len(h)} jours, de {min(h)} à {max(h)} · {time.time() - t0:.0f} s", flush=True)
    x_ = pd.Series(h).sort_index(); x_.index = pd.to_datetime(x_.index); x_ = x_.asfreq("D")
    pointe = (x_ - x_.rolling(7, center=True, min_periods=3).median()).abs() > (1.5 if k == MAREE else 0.5); x_ = x_[~pointe].dropna()
    zero = C["maree"]["zero"] if k == MAREE and "zero" in C["maree"] else ref.get("altitude_ref_alti_station")
    R[k] = dict(code=code, nom=nom, x=round(x), y=round(y), zero_echelle=zero, pointes=int(pointe.sum()),
                h={d.strftime("%Y-%m-%d"): round(v, 3) for d, v in x_.items()})
json.dump(R, open(f"data/{LIEU}/niveaux.json", "w")); print(f"data/{LIEU}/niveaux.json · {time.time() - t0:.0f} s")
