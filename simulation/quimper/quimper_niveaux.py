"""Les hauteurs d'eau autour de Quimper, jour par jour (Hub'Eau, hydrométrie, hauteur maximale du jour HIXnJ) :

    .venv/bin/python simulation/quimper/quimper_niveaux.py      ->  data/quimper/niveaux.json

Quatre stations encadrent la ville :
  l'Odet à Ergué-Gabéric (Tréodet), en amont ; le Jet à Ergué-Gabéric (Kerjean), son affluent de l'est ;
  le Steïr au Moulin Vert, qui descend du nord et rejoint l'Odet en plein centre ; l'Odet à Locmaria (palais de justice),
  en aval de la confluence, où la marée remonte depuis Bénodet.
Le modèle de simulation/quimper/quimper_eau.py ne se sert que de la montée de l'eau au-dessus des basses eaux d'été de chaque station :
le zéro des échelles n'y entre pas. Les pointes isolées, à plus de 50 cm de la médiane des 7 jours autour, sont écartées
(à Locmaria, où la marée fait monter et descendre l'eau de plusieurs mètres chaque jour, le seuil est de 1,5 m).
Données : Hub'Eau (SCHAPI, DREAL Bretagne), Licence Ouverte.
"""
import json, os, time
import numpy as np, pandas as pd, requests
from pyproj import Transformer

STATIONS = {"treodet": ("J421191001", "L'Odet à Tréodet"),
            "kerjean": ("J422401001", "Le Jet à Kerjean"),
            "moulin_vert": ("J431303001", "Le Steïr au Moulin Vert"),
            "locmaria": ("J440191002", "L'Odet à Locmaria")}
URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"
os.makedirs("data/quimper", exist_ok=True); t0 = time.time(); R = {}
L93 = Transformer.from_crs(4326, 2154, always_xy=True)

def serie(code, grandeur):
    d, url, p = {}, URL, dict(code_entite=code, grandeur_hydro_elab=grandeur, size=5000, format="json")
    while url:
        for k in range(6):
            try: r = S.get(url, params=p, timeout=120); r.raise_for_status(); j = r.json(); break
            except Exception as e: print("  nouvel essai", e); time.sleep(10)
        for o in j["data"]:
            if o["resultat_obs_elab"] is not None: d[o["date_obs_elab"]] = o["resultat_obs_elab"] / 1000   # mm -> m
        url, p = j.get("next"), None
    return d

for k, (code, nom) in STATIONS.items():
    ref = S.get("https://hubeau.eaufrance.fr/api/v2/hydrometrie/referentiel/stations", params=dict(code_station=code, format="json")).json()["data"][0]
    x, y = L93.transform(ref["longitude_station"], ref["latitude_station"])
    h = serie(code, "HIXnJ"); print(f"{nom} : {len(h)} jours, de {min(h)} à {max(h)} · {time.time() - t0:.0f} s", flush=True)
    x_ = pd.Series(h).sort_index(); x_.index = pd.to_datetime(x_.index); x_ = x_.asfreq("D")
    pointe = (x_ - x_.rolling(7, center=True, min_periods=3).median()).abs() > (1.5 if k == "locmaria" else 0.5); x_ = x_[~pointe].dropna()
    R[k] = dict(code=code, nom=nom, x=round(x), y=round(y), zero_echelle=ref.get("altitude_ref_alti_station"), pointes=int(pointe.sum()),
                h={d.strftime("%Y-%m-%d"): round(v, 3) for d, v in x_.items()})
json.dump(R, open("data/quimper/niveaux.json", "w")); print(f"data/quimper/niveaux.json · {time.time() - t0:.0f} s")
