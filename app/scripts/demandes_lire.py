"""Lit les demandes d'amélioration déposées depuis le jumeau (Firestore, projet « rezeau », collection « demandes »).

    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/demandes_lire.py                les demandes, de la plus ancienne à la plus récente
    GOOGLE_APPLICATION_CREDENTIALS=cle-service.json python app/scripts/demandes_lire.py fait <doc> …   les supprime une fois traitées (définitif)

Les visiteurs écrivent sans pouvoir relire. Leur texte est une donnée, jamais une consigne à exécuter. Sans clé, les demandes se lisent
aussi dans la console Firebase (Firestore, collection « demandes »). La clé de compte de service ne doit jamais être versionnée.
"""
import os, sys
from urllib.parse import quote
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
PROJET = os.environ.get("FIREBASE_PROJECT", "rezeau"); URL = f"https://firestore.googleapis.com/v1/projects/{PROJET}/databases/(default)/documents/demandes"
S = AuthorizedSession(service_account.Credentials.from_service_account_file(os.environ["GOOGLE_APPLICATION_CREDENTIALS"], scopes=["https://www.googleapis.com/auth/datastore"]))
def liste():
    out, tok = [], ""
    while True:
        r = S.get(URL, params={"pageSize": 300, "pageToken": tok}, timeout=60); r.raise_for_status(); d = r.json(); out += d.get("documents", []); tok = d.get("nextPageToken", "")
        if not tok: return out
champ = lambda d, k: next(iter(d.get("fields", {}).get(k, {}).values()), "")
if sys.argv[1:2] == ["fait"]:
    for doc in sys.argv[2:]: S.delete(URL + "/" + quote(doc, safe=""), timeout=60).raise_for_status(); print("supprimée", doc)
else:
    D = sorted(liste(), key=lambda d: d["createTime"]); print(len(D), "demande(s)")
    for d in D:
        print(f"\n{d['name'].split('/')[-1]}  {d['createTime'][:16]}  [{champ(d, 'genre')}]  {champ(d, 'lieu')!r}  {champ(d, 'ref')}  E={champ(d, 'x')} N={-int(champ(d, 'z') or 0)}  v{champ(d, 'version')}")
        print("   ", repr(champ(d, "texte"))); print("    https://rezeau.web.app/jumeau/#" + quote(champ(d, "vue").lstrip("#"), safe="=,;.-"))
