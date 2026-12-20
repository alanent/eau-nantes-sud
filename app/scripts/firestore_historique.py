"""Enregistre l'historique des mesures dans Firestore (projet Firebase « rezeau »), collection « mesures ».

    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/firestore_historique.py

Un document par année (mesures/1975 … mesures/2026) : tableaux d'une valeur par jour, mêmes clés que app/site/historique.json
(q Loire à Montjean, h Loire à Nantes, s et v Sèvre, e Erdre, r pluie), et mesures/_meta (épisodes marquants, ajustements).
Les fichiers viennent de app/scripts/app_historique.py (data/historique/firestore). La clé de compte de service se crée dans la
console Firebase (Paramètres du projet → Comptes de service) ; elle ne doit jamais être versionnée.
"""
import glob, json, os
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
# API REST (et non gRPC, souvent bloqué par les proxys d'entreprise) : un PATCH par document
PROJET = os.environ.get("FIREBASE_PROJECT", "rezeau")
URL = f"https://firestore.googleapis.com/v1/projects/{PROJET}/databases/(default)/documents/mesures/"
cred = service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"], scopes=["https://www.googleapis.com/auth/datastore"])
S = AuthorizedSession(cred)
def val(v):
    if v is None: return {"nullValue": None}
    if isinstance(v, bool): return {"booleanValue": v}
    if isinstance(v, int): return {"integerValue": str(v)}
    if isinstance(v, float): return {"doubleValue": v}
    if isinstance(v, str): return {"stringValue": v}
    if isinstance(v, list): return {"arrayValue": {"values": [val(x) for x in v]}}
    return {"mapValue": {"fields": {k: val(x) for k, x in v.items()}}}
n = 0
for f in sorted(glob.glob("data/historique/firestore/*.json")):
    d = json.load(open(f)); nom = os.path.basename(f)[:-5]
    if nom == "_meta": d["top"] = [{"titre": k, "episodes": v} for k, v in d["top"].items()]     # Firestore n'aime pas les clés à parenthèses
    r = S.patch(URL + nom, json={"fields": {k: val(v) for k, v in d.items()}}, timeout=120); r.raise_for_status(); n += 1
print(n, "documents écrits dans mesures/")
