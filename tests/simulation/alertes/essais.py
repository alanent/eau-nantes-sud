"""Éprouve app/scripts/jumeau_vigilances.py sans réseau, et prépare les exemples que la page peut rejouer.

    python3 -I tests/simulation/alertes/essais.py             les essais
    python3 -I tests/simulation/alertes/essais.py exemples    les essais, puis réécrit exemples/*.json

sources/ : vrais fichiers officiels, réduits à la Loire-Atlantique et à quatre tronçons (30 décembre 2026) ; le chiffre du nom est l'heure de publication, en temps universel.
sources/dossiers.json : la vraie liste des publications de ces jours. Aucune archive publique de la couleur des tronçons de Vigicrues n'a été trouvée :
les jours passés n'ont donc que la vigilance de Météo-France, et la source « crues » y est notée « jamais ».
exemples/ : ce que le robot aurait écrit. « horloge » est l'heure à donner à la page pour le rejeu ; « exemple » dit ce que c'est, et si c'est un vrai jour.
"""
import copy, http.server, importlib.util, json, os, sys, threading, time
from datetime import datetime, timedelta, timezone
ICI = os.path.dirname(os.path.abspath(__file__)); S = importlib.util.spec_from_file_location("v", os.path.join(ICI, "../../../app/scripts/jumeau_vigilances.py")); v = importlib.util.module_from_spec(S); S.loader.exec_module(v)
DOSSIERS = json.load(open(ICI + "/sources/dossiers.json")); VIGI = open(ICI + "/sources/vigicrues_20261230085522.json", "rb").read(); H = v.heure; COMPTE = [0, 0]


def ok(quoi, vrai):
    COMPTE[not vrai] += 1; print("✓" if vrai else "✗", quoi)


def monde(n, crues=None, change=None, coupe=()):
    """Une fausse connexion qui sert les vrais fichiers, tels qu'on les aurait vus à l'heure n. change : {adresse: octets}. coupe : débuts d'adresse en panne."""
    lus = []
    def lit(u):
        lus.append(u)
        if any(u.startswith(c) for c in coupe): raise v.Panne("la source ne répond pas")
        if change and u in change: return change[u]
        if u == v.CRUES:
            if crues is None: raise v.Panne("pas d'archive publique de la couleur des tronçons pour ce jour")
            return crues
        p = u.removeprefix(v.METEO); M = p.strip("/").split("/"); j = "/".join(M[:3]); D = {h: L for h, L in DOSSIERS.get(j, {}).items() if v.iso(n) >= f"{'-'.join(M[:3])}T{h[:2]}:{h[2:4]}:{h[4:]}Z"}
        if p.endswith(v.CARTE): return open(f"{ICI}/sources/meteo_{''.join(M[:4])}.json", "rb").read()
        L = [h + "/" for h in D] if len(M) == 3 else D.get(M[3], [])
        return ("<h1>Index of</h1><a href='../'>..</a>" + "".join(f'<a href="x">{x}</a>' for x in L) if L else "<h1>No Files Available for Listing</h1>").encode()
    lit.lus = lus; return lit


def passe(t, avant=None, **k):
    n = H(t); l = monde(n, **k); V, mal = v.passage(avant or {}, n, l, lambda s: None); v.verifie(V); return V, mal, l.lus


m = lambda V: V["sources"]["meteo"]; c = lambda V: V["sources"]["crues"]; dep = lambda V, i=0: m(V)["periodes"][i]["departement"]
EX = {}

# --- de vrais jours
V, *_ = passe("2026-02-19T15:30:00Z"); EX["crue_rouge_2026-02-19"] = (V, "Vrai jour : crues, vigilance rouge pour toute la Loire-Atlantique, sans heures ni nom de rivière")
ok("crue du 19 février 2026 : rouge crues, sans heures, aujourd'hui et demain", dep(V)["risques"]["crues"] == {"couleur": 4, "plages": []} and dep(V, 1)["couleur"] == 4 and m(V)["periodes"][0]["littoral"]["couleur"] == 2)
ok("pas d'archive de Vigicrues : « jamais », sans couleur inventée", c(V)["etat"] == "jamais" and "troncons" not in c(V))
V, *_ = passe("2026-06-24T09:00:00Z"); EX["canicule_rouge_2026-06-24"] = (V, "Vrai jour : canicule, vigilance rouge, et orages en jaune")
ok("canicule du 24 juin 2026 : rouge ; valable jusqu'à minuit heure de Paris (22 h universelles)", dep(V)["risques"]["canicule"]["couleur"] == 4 and m(V)["periodes"][0]["fin"] == "2026-06-24T22:00:00Z")
ok("en été, le prochain rendez-vous est 16 h à Paris, soit 14 h universelles", m(V)["prochaine"] == "2026-06-24T14:00:00Z")
V, *_ = passe("2023-11-01T15:30:00Z"); EX["tempete_ciaran_2023-11-01"] = (V, "Vrai jour : la tempête Ciaran, vent en orange le soir, vagues-submersion en orange sur la côte le lendemain")
ok("tempête Ciaran : vent orange à partir de 21 h universelles, vagues orange sur la côte seulement", dep(V)["risques"]["vent"]["plages"][-1] == ["2023-11-01T21:00:00Z", "2023-11-01T23:00:00Z", 3] and m(V)["periodes"][1]["littoral"]["couleur"] == 3 and "vagues-submersion" not in dep(V)["risques"])
V, *_ = passe("2026-11-01T06:00:00Z"); EX["calme_2026-11-01"] = (V, "Vrai jour calme : tout est vert"); ok("jour calme : tout vert, et le vert est écrit risque par risque", dep(V)["couleur"] == 1 and len(dep(V)["risques"]) >= 5)
A, mal, _ = passe("2026-12-30T14:31:00Z", crues=VIGI); EX["aujourdhui_2026-12-30"] = (A, "Vrai jour : vent et orages en jaune à partir du soir ; les quatre tronçons sont au vert"); ok("30 décembre 2026 : les deux sources lues, vent et orages en jaune", not mal and dep(A)["risques"]["vent"]["couleur"] == dep(A)["risques"]["orages"]["couleur"] == 2)
ok("Nantes est dans « Loire estuaire » et « Sèvre nantaise aval »", {t["code"] for t in c(A)["troncons"] if t["nantes"]} == {"ML15", "ML18"})

# --- calendrier
V, *_ = passe("2026-10-25T03:10:00Z"); EX["nuit_changement_heure_2026-10-25"] = (V, "Vraie nuit du passage à l'heure d'hiver : avant 6 h, la source ne donne pas le lendemain"); ok("avant 6 h : une seule période ; le dossier le plus récent n'a que du texte, on prend celui d'avant", len(m(V)["periodes"]) == 1 and m(V)["dossier"] == "2026/10/25/030435/")
ok("passage à l'heure d'hiver : 6 h à Paris = 5 h universelles", m(V)["prochaine"] == "2026-10-25T05:00:00Z")
V, *_ = passe("2026-03-29T04:30:00Z"); ok("passage à l'heure d'été : 16 h à Paris = 14 h universelles ; la journée finit à 22 h", m(V)["prochaine"] == "2026-03-29T14:00:00Z" and m(V)["periodes"][0]["fin"] == "2026-03-29T22:00:00Z")
V, *_ = passe("2026-01-01T02:00:00Z"); EX["nouvel_an_2026-01-01"] = (V, "Vraie nuit du Nouvel An : la dernière publication est celle de la veille à 16 h, sa période « demain » est devenue aujourd'hui")
ok("Nouvel An, 2 h : dossier du jour vide, on lit celui du 31 décembre, encore valable, avec le 1er janvier dedans", m(V)["dossier"] == "2025/12/31/150012/" and m(V)["etat"] == "ok" and m(V)["periodes"][1]["jour"] == "2026-01-01")

# --- pannes
n = "2026-12-30T14:50:00Z"; sauf = lambda s: {k: x for k, x in s.items() if k not in ("etat", "essai", "panne")}
V, mal, _ = passe(n, A, coupe=(v.METEO,), crues=VIGI); EX["panne_meteo"] = (V, "Panne simulée : Météo-France ne répond pas, la dernière valeur est gardée avec ses vraies heures"); ok("Météo-France en panne : ancienne valeur et anciennes heures gardées, Vigicrues lue quand même", mal == ["meteo"] and m(V)["etat"] == "panne" and sauf(m(V)) == sauf(m(A)) and m(V)["lu"] == "2026-12-30T14:31:00Z" and c(V)["etat"] == "ok" and c(V)["lu"] == n)
W, *_ = passe("2026-12-30T15:20:00Z", V, coupe=(v.METEO, v.CRUES)); ok("deux passages en panne : le début de la panne ne bouge pas, rien n'est rajeuni", m(W)["panne"]["depuis"] == n and m(W)["lu"] == m(A)["lu"] and c(W)["lu"] == n)
X, *_ = passe("2026-12-30T15:30:00Z", W, crues=VIGI); ok("la source revient : la panne s'efface", m(X)["etat"] == "ok" and m(X)["panne"] is None)
V, *_ = passe(n, coupe=("https",)); EX["rien_lu"] = (V, "Panne simulée : premier passage, aucune source ne répond"); ok("premier passage sans aucune source : « jamais », ni couleur ni heure de publication", all(s["etat"] == "jamais" and "publie" not in s and "perime" not in s for s in V["sources"].values()))
V, mal, _ = passe("2026-12-30T16:30:00Z", A, crues=VIGI); EX["source_muette"] = (V, "Cas simulé : la source répond mais la publication de 16 h n'est jamais venue"); ok("publication de 16 h manquante : « ancienne » à 17 h 30, pas « ok » ; Vigicrues attend 19 h", m(V)["etat"] == "ancienne" and mal == ["meteo"] and c(V)["etat"] == "ok")
V, mal, _ = passe("2027-01-04T09:00:00Z", A, crues=VIGI); ok("trois jours sans dossier : panne, valeur de décembre gardée avec ses heures ; Vigicrues figée depuis cinq jours : « ancienne »", m(V)["etat"] == "panne" and m(V)["publie"] == m(A)["publie"] and c(V)["etat"] == "ancienne")
carte = v.METEO + "2026/12/30/050004/" + v.CARTE; brut = open(ICI + "/sources/meteo_20261230050004.json", "rb").read(); D = json.loads(brut)
def abime(f): d = copy.deepcopy(D); f(d["product"]); return json.dumps(d).encode()
for quoi, b in (("coupé en deux", brut[:len(brut) // 2]), ("vide", b""), ("page d'erreur à la place", b"<html>maintenance</html>"), ("sans le 44", abime(lambda p: p["periods"][0]["timelaps"]["domain_ids"].pop(0))), ("sans période", abime(lambda p: p["periods"].clear())),
                ("couleur 7", abime(lambda p: p["periods"][0]["timelaps"]["domain_ids"][0].update(max_color_id=7))), ("couleur du département plus basse que celle d'un risque", abime(lambda p: p["periods"][0]["timelaps"]["domain_ids"][0].update(max_color_id=1))),
                ("heure sans fuseau", abime(lambda p: p.update(update_time="2026-12-30T05:00:07"))), ("heure dans le futur", abime(lambda p: p.update(update_time="2027-12-30T05:00:07Z"))), ("liste au lieu d'un objet", b"[]"), ("null", b"null")):
    V, mal, _ = passe(n, change={carte: b}, crues=VIGI); U = json.loads(VIGI); ok(f"fichier de Météo-France {quoi} : panne, aucune couleur", m(V)["etat"] == "jamais" and "periodes" not in m(V) and c(V)["etat"] == "ok")
for quoi, f in (("sans la Loire estuaire", lambda d: d["features"].pop(next(i for i, x in enumerate(d["features"]) if x["properties"]["CdEntCru"] == "ML15"))), ("couleur 0", lambda d: d["features"][0]["properties"].update(NivInfViCr=0)), ("couleur absente", lambda d: d["features"][0]["properties"].pop("NivInfViCr")), ("sans heure", lambda d: d.pop("DtHrInfoVigiCru"))):
    d = json.loads(VIGI); f(d); V, mal, _ = passe(n, A, crues=json.dumps(d).encode()); ok(f"fichier de Vigicrues {quoi} : panne, ancienne valeur gardée", mal == ["crues"] and sauf(c(V)) == sauf(c(A)))
d = json.loads(VIGI); d["DtHrInfoVigiCru"] = "2026-12-29T10:41:00+00:00"; V, mal, _ = passe(n, A, crues=json.dumps(d).encode()); ok("la source rend une publication plus ancienne : refusée, on garde la plus récente", mal == ["crues"] and c(V)["publie"] == c(A)["publie"])
V, mal, _ = passe(n, change={v.METEO + "2026/12/30/": b"<html>nouveau site</html>"}, crues=VIGI); ok("la liste des dossiers change de forme : panne", m(V)["etat"] == "jamais")
V, mal, lus = passe(n, A, crues=VIGI); ok("même publication : le fichier de 200 Ko n'est pas repris, « lu » avance, « publie » non", carte not in lus and m(V)["lu"] == n and m(V)["publie"] == m(A)["publie"] and m(V)["periodes"] == m(A)["periodes"])
Q = []; l = monde(H("2026-10-25T03:05:30Z")); v.passage({}, H("2026-10-25T03:05:30Z"), l, Q.append); ok("dossier de moins de trois minutes sans carte : on attend une fois, 45 s", Q == [45])
p = H("2026-12-30T08:55:22Z"); ok("Vigicrues à 9 h 55 : le prochain rendez-vous est 16 h, pas 10 h", v.rendez_vous("crues", p)[0] == H("2026-12-30T15:00:00Z")); ok("après 16 h : le lendemain matin, au-delà du Nouvel An", v.rendez_vous("crues", H("2026-12-31T15:05:00Z"))[0] == H("2027-01-01T09:00:00Z") and v.rendez_vous("meteo", H("2026-12-31T15:00:05Z"))[0] == H("2027-01-01T05:00:00Z"))

# --- la lecture elle-même, sur un petit serveur de cet ordinateur : une source qui traîne ne doit pas emporter l'autre
class Serveur(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = self.path.strip("/"); self.send_response(404 if q == "absent" else 200); self.send_header("Content-Length", "6" if q in ("bon", "absent") else "600"); self.end_headers()
        try:
            for _ in range(1 if q != "lent" else 100): self.wfile.write(b"abcdef"); self.wfile.flush(); time.sleep(.2 if q == "lent" else 0)
        except OSError: pass
E = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Serveur); threading.Thread(target=E.serve_forever, daemon=True).start()
def essaie(chemin, secondes=20):
    t = time.monotonic()
    try: r = v.lecteur(secondes, attend=lambda s: None)(f"http://127.0.0.1:{E.server_port}/{chemin}")
    except v.Panne as e: r = str(e)
    return r, time.monotonic() - t
ok("lecture simple, refus 404, réponse coupée", [essaie(q)[0] for q in ("bon", "absent", "coupe")] == [b"abcdef", "la source répond par une erreur 404", "la source ne répond pas"])
r, t = essaie("lent", 1); ok(f"source qui goutte (20 secondes en tout) : arrêtée après {t:.1f} s pour 1 s permise", r == "la source est trop lente" and t < 3)
n = H("2026-12-30T14:50:00Z"); ordre = []; v.passage({}, n, lambda u: ordre.append(u) or monde(n, crues=VIGI)(u), lambda s: None); ok("Vigicrues est lue en premier", ordre[0] == v.CRUES); E.shutdown()

d = json.loads(VIGI)
for f in d["features"]: f["properties"]["NivInfViCr"] = {"ML15": 3, "ML14": 4, "ML18": 2, "ML17": 1}[f["properties"]["CdEntCru"]]
V, *_ = passe("2026-12-30T14:31:00Z", crues=json.dumps(d).encode()); EX["INVENTE_troncons_en_couleur"] = (V, "COULEURS DES TRONÇONS INVENTÉES pour essayer l'affichage : ce jour-là tout était vert"); ok("les couleurs des tronçons vont au bon tronçon", {t["code"]: t["couleur"] for t in c(V)["troncons"]} == {"ML15": 3, "ML14": 4, "ML18": 2, "ML17": 1})
print(COMPTE[0], "essais réussis,", COMPTE[1], "ratés")
if sys.argv[1:] == ["exemples"] and not COMPTE[1]:
    os.makedirs(ICI + "/exemples", exist_ok=True)
    for k, (V, dit) in EX.items():
        with open(f"{ICI}/exemples/{k}.json", "w", encoding="utf-8") as g: json.dump({"exemple": dit, "horloge": V["ecrit"], **V}, g, ensure_ascii=False, indent=1)
    print(len(EX), "exemples écrits")
sys.exit(1 if COMPTE[1] else 0)
