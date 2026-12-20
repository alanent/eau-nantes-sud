"""Hauteurs d'eau observées le long de l'estuaire de la Loire (Hub'Eau, temps réel, ~30 derniers jours)
et débit de la Loire à Montjean (amont de la marée dynamique).

    python simulation/nantes/download_estuaire.py   ->  data/estuaire/<code>_H.csv, data/estuaire/montjean_Q.csv

Sert à caler le modèle 1D de l'estuaire (simulation/nantes/estuaire_1d.py)."""
import json, urllib.request, csv, os
API = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/observations_tr"
STATIONS = {  # code : (nom, distance à Nantes-Anne de Bretagne vers l'aval, km, approx. le long du chenal)
    "M842001201": "Montoir-de-Bretagne", "M841000101": "Paimboeuf", "M840000101": "Cordemais",
    "M800002201": "Le Pellerin", "M800001010": "Nantes (Anne de Bretagne)", "M622001010": "Mauves-sur-Loire",
}
os.makedirs("data/estuaire", exist_ok=True)

def get(code, grandeur):
    rows, url = [], f"{API}?code_entite={code}&grandeur_hydro={grandeur}&size=20000&sort=asc&fields=date_obs,resultat_obs"
    while url:
        d = json.load(urllib.request.urlopen(url, timeout=60))
        rows += [(r["date_obs"], r["resultat_obs"]) for r in d["data"]]
        url = d.get("next")
    return rows

for code, nom in STATIONS.items():
    r = get(code, "H")
    with open(f"data/estuaire/{code}_H.csv", "w") as f:
        w = csv.writer(f); w.writerow(["date_utc", "H_mm"]); w.writerows(r)
    print(code, nom, len(r), r[0][0] if r else "-", r[-1][0] if r else "-")
r = get("M530001010", "Q")                    # La Loire à Montjean-sur-Loire (débit, l/s)
with open("data/estuaire/montjean_Q.csv", "w") as f:
    w = csv.writer(f); w.writerow(["date_utc", "Q_ls"]); w.writerows(r)
print("Montjean Q", len(r))
