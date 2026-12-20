"""Les hauteurs d'eau autour de Redon, jour par jour, depuis 1996 (Hub'Eau, hydrométrie, hauteur maximale du jour HIXnJ) :

    python simulation/redon/redon_niveaux.py      ->  data/redon/niveaux.json

Quatre stations encadrent les marais de Redon et de Saint-Jean-la-Poterie :
  la Vilaine à Avessac (Painfaut), en amont ; l'Oust à Saint-Vincent-sur-Oust (l'Île aux Pies), au nord ;
  la Vilaine à Redon (quai Duguay-Trouin), au centre ; la Vilaine à Rieux (pont de Cran), en aval, devant le barrage d'Arzal.
Les hauteurs sont ramenées en mètres NGF : Redon a son zéro au zéro NGF (fiche de la station). L'Île aux Pies est prise au NGF
elle aussi : elle est au-dessus d'une écluse du canal de Nantes à Brest, et le relief LiDAR y voit l'Oust 0,9 m plus haut qu'à
Redon, l'écart de leurs basses eaux d'été (0,7 m). Pour Avessac et Rieux, le zéro est estimé en calant leurs basses eaux d'été (juillet à septembre) sur celles de Redon, aux mêmes jours : l'été, la Vilaine et l'Oust
aval forment un seul plan d'eau, retenu par le barrage d'Arzal. (L'altitude de 0,293 m donnée pour Rieux mettrait l'été de Rieux
30 cm au-dessus de Redon, en amont : elle n'est pas retenue.) Les pointes isolées, à plus de 50 cm de la médiane des 7 jours
autour (21 m à Redon le 3 décembre 2020), sont écartées.
Données : Hub'Eau (SCHAPI, DREAL Bretagne, Institut d'aménagement de la Vilaine), Licence Ouverte.
"""
import json, os, time
import numpy as np, requests

STATIONS = {"avessac": ("J798061001", "La Vilaine à Avessac", 326843, 6742697),
            "ile_aux_pies": ("J880023001", "L'Oust à l'Île aux Pies", 316413, 6746397),
            "redon": ("J900061001", "La Vilaine à Redon", 318527, 6739784),
            "rieux": ("J930061101", "La Vilaine à Rieux", 314920, 6732475)}
URL = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"
os.makedirs("data/redon", exist_ok=True); t0 = time.time(); R = {}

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

for k, (code, nom, x, y) in STATIONS.items():
    ref = S.get("https://hubeau.eaufrance.fr/api/v2/hydrometrie/referentiel/stations", params=dict(code_station=code, format="json")).json()["data"][0]
    h = serie(code, "HIXnJ"); print(f"{nom} : {len(h)} jours, {min(h)} à {max(h)} · {time.time() - t0:.0f} s", flush=True)
    R[k] = dict(code=code, nom=nom, x=x, y=y, zero=0.0 if k in ("redon", "ile_aux_pies") else None, h=h)

# le zéro des stations sans altitude : leurs basses eaux d'été (juillet-septembre) calées sur celles de Redon, aux mêmes jours
rd = R["redon"]["h"]
for k, s in R.items():
    if s["zero"] is not None: s["zero_source"] = "échelle au NGF"; continue
    j = [d for d in s["h"] if d in rd and d[5:7] in ("07", "08", "09")]
    s["zero"] = round(float(np.median([rd[d] - s["h"][d] for d in j])), 3); s["zero_source"] = f"calé sur Redon, {len(j)} jours d'été"
import pandas as pd
for k, s in R.items():
    x = pd.Series(s["h"]).sort_index(); x.index = pd.to_datetime(x.index); x = x.asfreq("D")
    pointe = (x - x.rolling(7, center=True, min_periods=3).median()).abs() > 0.5; x = x[~pointe].dropna()
    s["h"] = {d.strftime("%Y-%m-%d"): round(v + s["zero"], 3) for d, v in x.items()}; s["pointes"] = int(pointe.sum())
    print(f"{s['nom']} : zéro {s['zero']:+.2f} m NGF ({s['zero_source']}), {s['pointes']} pointes écartées", flush=True)
json.dump(R, open("data/redon/niveaux.json", "w")); print(f"data/redon/niveaux.json · {time.time() - t0:.0f} s")
