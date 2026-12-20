"""Valide ou refuse les noms de cours d'eau proposés par les visiteurs de l'application (Firestore, projet « rezeau »).

    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/noms_valider.py                 liste les propositions en attente
    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/noms_valider.py ok  <doc> …     publie ces propositions (noms/<cours d'eau>)
    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/noms_valider.py non <doc> …     les supprime sans les publier
    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/noms_valider.py retire <id> …   retire un nom déjà publié

Les visiteurs déposent leurs propositions dans « propositions » (écriture seule). Seuls les noms copiés dans « noms » par ce script
sont affichés à tout le monde. La clé de compte de service ne doit jamais être versionnée.
"""
import os, sys
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
PROJET = os.environ.get("FIREBASE_PROJECT", "rezeau"); URL = f"https://firestore.googleapis.com/v1/projects/{PROJET}/databases/(default)/documents/"
S = AuthorizedSession(service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"], scopes=["https://www.googleapis.com/auth/datastore"]))
def liste(col):
    out, tok = [], ""
    while True:
        r = S.get(URL + col, params={"pageSize": 300, "pageToken": tok}, timeout=60); r.raise_for_status(); d = r.json(); out += d.get("documents", []); tok = d.get("nextPageToken", "")
        if not tok: return out
champ = lambda d, k: d.get("fields", {}).get(k, {}).get("stringValue", "")
cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
if cmd in ("ok", "non"):
    for doc in args:
        r = S.get(URL + "propositions/" + doc, timeout=60); r.raise_for_status(); d = r.json()
        if cmd == "ok":
            S.patch(URL + "noms/" + champ(d, "id"), json={"fields": {"nom": {"stringValue": champ(d, "nom")}}}, timeout=60).raise_for_status()
        S.delete(URL + "propositions/" + doc, timeout=60).raise_for_status(); print("publié" if cmd == "ok" else "supprimé", doc, champ(d, "id"), repr(champ(d, "nom")))
elif cmd == "retire":
    for i in args: S.delete(URL + "noms/" + i, timeout=60).raise_for_status(); print("retiré", i)
else:
    P = liste("propositions"); print(len(P), "proposition(s) en attente")
    for d in sorted(P, key=lambda d: d["createTime"]): print(" ", d["name"].split("/")[-1], d["createTime"][:16], "cours d'eau", champ(d, "id"), "->", repr(champ(d, "nom")))
    N = liste("noms"); print(len(N), "nom(s) publié(s)")
    for d in N: print(" ", d["name"].split("/")[-1], "->", repr(champ(d, "nom")))
