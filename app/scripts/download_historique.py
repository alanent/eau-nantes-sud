"""Historique quotidien de l'eau à Nantes : niveaux, débits et pluie.

    python app/scripts/download_historique.py      -> data/historique/<série>.csv (date, valeur) et series.json

Sources :
  Hub'Eau hydrométrie, observations élaborées (obs_elab) : débit moyen journalier QmnJ (l/s) et hauteur maximale
  journalière HIXnJ (mm à l'échelle de la station).
  Météo-France, données climatologiques de base quotidiennes (data.gouv.fr), département 44 : cumul de pluie RR (mm)
  à Nantes-Bouguenais (aéroport, poste 44020001).
"""
import csv, gzip, io, json, os, time, urllib.request
API = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
MF = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/Q_44_%s_RR-T-Vent.csv.gz"
DEBUT = "1975-01-01"
SERIES = {  # nom : (code station, grandeur, libellé, unité, facteur)
    "loire_montjean_q": ("M530001010", "QmnJ", "La Loire à Montjean-sur-Loire, débit moyen du jour", "m³/s", 0.001),
    "loire_nantes_h": ("M800001010", "HIXnJ", "La Loire à Nantes (pont Anne de Bretagne), hauteur maximale du jour", "m à l'échelle", 0.001),
    "loire_mauves_h": ("M622001010", "HIXnJ", "La Loire à Mauves-sur-Loire, hauteur maximale du jour", "m à l'échelle", 0.001),
    "sevre_vertou_h": ("M750242010", "HIXnJ", "La Sèvre Nantaise à Vertou, hauteur maximale du jour", "m à l'échelle", 0.001),
    "sevre_clisson_q": ("M730242011", "QmnJ", "La Sèvre Nantaise à Clisson, débit moyen du jour", "m³/s", 0.001),
    "maine_remouille_q": ("M745301010", "QmnJ", "La Maine à Remouillé, débit moyen du jour", "m³/s", 0.001),
    "erdre_nort_q": ("M633302010", "QmnJ", "L'Erdre à Nort-sur-Erdre, débit moyen du jour", "m³/s", 0.001),
    "ognon_q": ("M820502010", "QmnJ", "L'Ognon aux Sorinières, débit moyen du jour", "m³/s", 0.001),
}
os.makedirs("data/historique", exist_ok=True); INFO = {}

def lire(url):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "etude-hydrologie-opendata"}), timeout=120).read()
        except Exception as e: print("  nouvel essai", type(e).__name__, flush=True); time.sleep(15)
    raise RuntimeError(url)

def ecrire(nom, rows, lib, unite, source):
    rows = sorted(set(rows))
    with open(f"data/historique/{nom}.csv", "w") as f:
        w = csv.writer(f); w.writerow(["date", "valeur"]); w.writerows(rows)
    INFO[nom] = {"libelle": lib, "unite": unite, "source": source, "debut": rows[0][0] if rows else None, "fin": rows[-1][0] if rows else None, "n": len(rows)}
    print(nom, len(rows), INFO[nom]["debut"], INFO[nom]["fin"], flush=True)

for nom, (code, g, lib, unite, k) in SERIES.items():
    rows = []; url = f"{API}?code_entite={code}&grandeur_hydro_elab={g}&date_debut_obs_elab={DEBUT}&size=20000&fields=date_obs_elab,resultat_obs_elab"
    while url:
        d = json.loads(lire(url)); rows += [(r["date_obs_elab"], round(r["resultat_obs_elab"] * k, 3)) for r in d["data"] if r["resultat_obs_elab"] is not None]; url = d.get("next")
    ecrire(nom, rows, lib, unite, f"Hub'Eau hydrométrie, station {code}, {g}")

rows = []
for part in ("previous-1950-2024", "latest-2025-2026"):
    t = gzip.decompress(lire(MF % part)).decode("utf-8", "replace")
    for r in csv.DictReader(io.StringIO(t), delimiter=";"):
        if r["NUM_POSTE"].strip() == "44020001" and r["RR"].strip() and r["AAAAMMJJ"] >= DEBUT.replace("-", ""):
            d = r["AAAAMMJJ"]; rows.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", float(r["RR"])))
ecrire("pluie_nantes", rows, "Pluie du jour à Nantes-Bouguenais (aéroport)", "mm", "Météo-France, climatologie quotidienne, poste 44020001")
json.dump(INFO, open("data/historique/series.json", "w"), ensure_ascii=False, indent=1)
