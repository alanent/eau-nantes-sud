"""Relève les prévisions de Vigicrues pour la Loire et la Sèvre Nantaise et les écrit dans un petit fichier JSON.

    python app/scripts/previsions_vigicrues.py [sortie.json]

Vigicrues n'autorise pas la lecture de ses prévisions depuis une page web hébergée ailleurs : une tâche GitHub
(.github/workflows/previsions.yml) lance ce script toutes les heures et publie le fichier dans la branche « previsions »,
que l'application lit. Bibliothèque standard seulement. Données © Vigicrues (ministère de la Transition écologique).
Chaque point : [minutes depuis 1970, bas, prévu, haut] ; la fourchette bas-haut a 80 % de chances de contenir la valeur.
Hauteurs en mètres à l'échelle de la station, débits en m³/s.
"""
import json, sys, time, urllib.request
from datetime import datetime, timezone
STATIONS = {"M800001010": "Loire à Nantes", "M530001010": "Loire à Montjean-sur-Loire", "M750242010": "Sèvre Nantaise à Vertou"}
URL = "https://www.vigicrues.gouv.fr/services/previsions.json/index.php?CdStationHydro={}&GrdSimul={}&FormatDate=iso"
def lire(code, g):
    for essai in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(URL.format(code, g), headers={"User-Agent": "etude-hydrologie-opendata"}), timeout=60))
            s = d.get("Simul") or {}; pts = []
            for p in (s.get("Prevs") or [] if isinstance(s, dict) else []):
                t = int(datetime.fromisoformat(p["DtPrev"]).timestamp() // 60); pts.append([t, p.get("ResMinPrev"), p.get("ResMoyPrev"), p.get("ResMaxPrev")])
            return {"prod": s.get("DtProdSimul") if isinstance(s, dict) and pts else None, "pts": pts}
        except Exception as e: print(code, g, "nouvel essai", type(e).__name__, file=sys.stderr); time.sleep(5)
    return {"prod": None, "pts": []}
out = {"maj": datetime.now(timezone.utc).isoformat(timespec="minutes"), "source": "Vigicrues", "stations": {c: {"nom": n, "H": lire(c, "H"), "Q": lire(c, "Q")} for c, n in STATIONS.items()}}
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "previsions.json", "w"), separators=(",", ":"), ensure_ascii=False)
print({c: (len(s["H"]["pts"]), len(s["Q"]["pts"])) for c, s in out["stations"].items()})
