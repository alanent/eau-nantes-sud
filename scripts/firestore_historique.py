"""Enregistre l'historique des mesures dans Firestore (projet Firebase « rezeau »), collection « mesures ».

    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python scripts/firestore_historique.py

Un document par année (mesures/1975 … mesures/2026) : tableaux d'une valeur par jour, mêmes clés que app/historique.json
(q Loire à Montjean, h Loire à Nantes, s et v Sèvre, e Erdre, r pluie), et mesures/_meta (épisodes marquants, ajustements).
Les fichiers viennent de scripts/app_historique.py (data/historique/firestore). La clé de compte de service se crée dans la
console Firebase (Paramètres du projet → Comptes de service) ; elle ne doit jamais être versionnée.
"""
import glob, json, os
from google.cloud import firestore
db = firestore.Client(project=os.environ.get("FIREBASE_PROJECT", "rezeau")); col = db.collection("mesures"); n = 0
for f in sorted(glob.glob("data/historique/firestore/*.json")):
    d = json.load(open(f)); nom = os.path.basename(f)[:-5]
    if nom == "_meta": d["top"] = [{"titre": k, "episodes": v} for k, v in d["top"].items()]     # Firestore n'aime pas les clés à parenthèses
    col.document(nom).set(d); n += 1
print(n, "documents écrits dans mesures/")
