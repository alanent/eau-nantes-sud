"""La mémoire du direct, pour la page /jumeau/ : ce que la ville mesurait à une heure passée.

    python app/scripts/jumeau_memoire.py DOSSIER             un relevé de plus dans DOSSIER, et son index.json ; retire les relevés de plus de 3 jours
    python app/scripts/jumeau_memoire.py verifier DOSSIER    contrôle les fichiers
    python app/scripts/jumeau_memoire.py profil DOSSIER      dit combien d'heures de la semaine sont couvertes, semaine par semaine

Chaque relevé de trafic s'ajoute aussi à un résumé gardé pour toujours, profils/AAAA-Sss.json.gz (une semaine ISO, heure de Nantes) : par axe et par station, pour les
jours ouvrés, le samedi et le dimanche, heure par heure, le nombre de relevés, la somme des débits et celle des vitesses. Il sert à caler la simulation du trafic.

Le trafic, les parkings, l'air et les pollens ne gardent que leur dernière valeur à la source : ce script la note à chaque passage, un fichier par
relevé (AAAA-MM-JJ/HHMM.json, heure UTC) plus index.json. La Loire et la météo n'y sont pas : leurs sources donnent elles-mêmes le passé.
Une source en panne : les autres sont rangées, la panne est notée dans le relevé, et le script sort avec le code 3. Toutes en panne, ou index illisible :
rien n'est écrit, code 1. Dernier relevé de moins de 25 minutes : rien n'est écrit, code 4. Bibliothèque standard seulement (il tourne sur GitHub). Aucune donnée personnelle : des comptages par axe et par parking.
Le trafic de la rocade et des voies rapides vient des stations de la DIR Ouest (Bison Futé, un fichier refait toutes les six minutes, que la page ne peut pas lire elle-même).
Données : Bison Futé (Licence Ouverte 2.0), Nantes Métropole, Air Pays de la Loire, Pollinarium sentinelle de Nantes (Open Database License).
"""
import gzip, http.client, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

B = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/"; PLAFOND = 4_000_000; JOURS = 3; ATTENTE = 25      # jours gardés ; minutes au moins entre deux relevés
SOURCES = {
    "trafic": B + "244400404_fluidite-axes-routiers-nantes-metropole/exports/json?select=cha_id,mf1_debit,mf1_vit,etat_trafic,mf1_hd",
    "parkings": B + "244400404_parkings-publics-nantes-disponibilites/records?limit=100",
    "relais": B + "244400404_parcs-relais-nantes-metropole-disponibilites/records?limit=100",
    "air": B + "323266205_indice-atmo-nantes-metropole/records?where=code_zone%3D%2244109%22&order_by=date_ech%20desc&limit=6&select=date_ech,date_dif,code_qual,lib_qual,etat_indice",
    "pollens": B + "323266205_alerte-pollens-nantes/records?limit=40",
    "dir": "https://tipi.bison-fute.gouv.fr/bison-fute-ouvert/publicationsDIR/QTV-DIR/qtvDir.xml",
    "pollens_date": B + "323266205_alerte-pollens-nantes"}
ETATS = {"Fluide": "F", "Dense": "D", "Saturé": "S", "Bloqué": "B", "Indéterminé": "I"}      # une lettre par axe ; « ? » pour un état inconnu
NOM = re.compile(r"^\d{4}-\d\d-\d\d/\d{4}$")


def lit(u, brut=False):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=60) as r: b = r.read(PLAFOND + 1)
            if len(b) > PLAFOND: raise ValueError("réponse trop grosse")
            return b.decode("utf-8") if brut else json.loads(b)
        except (OSError, ValueError, http.client.HTTPException) as e: err = e; print("nouvel essai", type(e).__name__, file=sys.stderr); time.sleep(4 * (k + 1))
    raise RuntimeError(f"pas de réponse utilisable de {urllib.parse.urlsplit(u).netloc} ({type(err).__name__})")


def entier(v, bas=-1, haut=100000):
    try: return max(bas, min(haut, int(round(float(v)))))
    except (TypeError, ValueError): return None


def texte(v, n=80): return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def releve():
    """Un relevé : ce que chaque source dit à cet instant, réduit à ce que la page montre. → (relevé, sources en panne)"""
    R, pannes = {}, []
    def essai(k, f):
        try: R[k] = f()
        except Exception as e: pannes.append(k); print(f"{k} : {e}", file=sys.stderr)
    def trafic():
        L = sorted((r for r in lit(SOURCES["trafic"]) if entier(r.get("cha_id")) is not None), key=lambda r: entier(r["cha_id"])); assert len(L) > 300, f"{len(L)} axes seulement"
        return {"h": max(texte(r.get("mf1_hd"), 25) for r in L), "id": [entier(r["cha_id"]) for r in L], "q": [entier(r.get("mf1_debit")) for r in L], "v": [entier(r.get("mf1_vit"), -1, 200) for r in L], "e": "".join(ETATS.get(r.get("etat_trafic"), "?") for r in L)}
    def rocade():
        L = {}; h = ""
        for s in lit(SOURCES["dir"], True).split("<siteMeasurements>")[1:]:
            i = re.search(r'id="(M\w\w44\.\w{1,3})"', s)
            if not i: continue
            q, v, t = (re.search(rf"<{b}>([^<]+)</{b}>", s) for b in ("vehicleFlowRate", "speed", "measurementTimeDefault")); h = max(h, texte(t and t[1], 32)); L[i[1]] = [entier(q and q[1]), entier(v and v[1], -1, 200)]
        assert len(L) > 15 and h, f"{len(L)} stations seulement"; K = sorted(L); return {"h": h, "id": K, "q": [L[k][0] for k in K], "v": [L[k][1] for k in K]}
    def parcs(k, relais):
        L = lit(SOURCES[k])["results"]; assert len(L) > 5, f"{len(L)} parkings seulement"
        return [[texte(r.get("nom_complet") or r.get("grp_nom")), relais, round(float(r["location"]["lon"]), 5), round(float(r["location"]["lat"]), 5), entier(r.get("grp_disponible")), entier(r.get("grp_exploitation")), entier(r.get("grp_complet")), entier(r.get("grp_statut"), 0, 9), texte(r.get("grp_horodatage"), 25)] for r in L if r.get("location")]
    def air(): return [{c: texte(r.get(c), 20) if c != "code_qual" else entier(r.get(c), 0, 9) for c in ("date_ech", "date_dif", "code_qual", "lib_qual", "etat_indice")} for r in lit(SOURCES["air"])["results"]][:6]
    def pollens():
        L = lit(SOURCES["pollens"])["results"]; assert len(L) > 3
        try: d = texte(lit(SOURCES["pollens_date"])["metas"]["default"]["data_processed"], 25)
        except Exception: d = None
        return {"n": len(L), "emission": sorted(texte(r.get("name"), 30) for r in L if entier(r.get("state")) and entier(r.get("state")) > 0), "date": d}
    essai("trafic", trafic); essai("dir", rocade); essai("parkings", lambda: parcs("parkings", 0)); essai("relais", lambda: parcs("relais", 1)); essai("air", air); essai("pollens", pollens)
    return R, pannes


def lit_profil(f):
    with gzip.open(f, "rt", encoding="utf-8") as g: P = json.load(g)
    assert P.get("version") == 1, f + " illisible"; return P


def resume(dossier, R):
    """Ajoute un relevé au résumé de sa semaine. La même heure de mesure n'est comptée qu'une fois (la source ne se rafraîchit pas toujours entre deux passages)."""
    for quoi, cle in (("trafic", "axes"), ("dir", "stations")):
        X = R.get(quoi)
        if not X: continue
        try: t = datetime.fromisoformat(str(X.get("h") or R["t"]).replace("Z", "+00:00"))
        except ValueError: t = datetime.fromisoformat(R["t"].replace("Z", "+00:00"))
        t = (t if t.tzinfo else t.replace(tzinfo=ZoneInfo("Europe/Paris"))).astimezone(ZoneInfo("Europe/Paris")); an, sem, jour = t.isocalendar(); f = os.path.join(dossier, "profils", f"{an}-S{sem:02d}.json.gz")
        P = lit_profil(f) if os.path.exists(f) else {"version": 1, "semaine": f"{an}-S{sem:02d}", "heure": "Europe/Paris", "quoi": "72 cases par axe : 24 heures des jours ouvrés, puis du samedi, puis du dimanche ; n relevés, q somme des débits (véh/h), v somme des vitesses (km/h), nv relevés de vitesse", "vus": {}, "axes": {}, "stations": {}}
        h = t.strftime("%Y-%m-%dT%H:%M"); vus = P["vus"].setdefault(cle, [])
        if h in vus: continue
        vus.append(h); c = (0 if jour < 6 else jour - 5) * 24 + t.hour
        for i, q, v in zip(X["id"], X["q"], X["v"]):
            if q is None or q < 0: continue
            A = P[cle].setdefault(str(i), {"n": [0] * 72, "q": [0] * 72, "v": [0] * 72, "nv": [0] * 72}); A["n"][c] += 1; A["q"][c] += q
            if v is not None and v > 0: A["v"][c] += v; A["nv"][c] += 1
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + ".neuf", "wb") as g: g.write(gzip.compress(json.dumps(P, separators=(",", ":"), ensure_ascii=False).encode(), 9, mtime=0))
        os.replace(f + ".neuf", f)


def profil(dossier):
    d = os.path.join(dossier, "profils"); L = sorted(f for f in os.listdir(d) if f.endswith(".json.gz")) if os.path.isdir(d) else []
    for f in L:
        P = lit_profil(os.path.join(d, f)); H = [h for h in range(24) if any(a["n"][h] for a in P["axes"].values())]
        print(P["semaine"], "·", len(P["vus"].get("axes", [])), "relevés des axes,", len(P["vus"].get("stations", [])), "de la rocade · heures des jours ouvrés couvertes :", len(H), "sur 24 ·", os.path.getsize(os.path.join(d, f)) // 1024, "Ko")
    return 0 if L else 1


def range_(dossier):
    """Lit l'index, ajoute un relevé, retire ce qui a plus de 3 jours. Un index présent mais illisible arrête tout : on ne repart jamais de zéro."""
    f = os.path.join(dossier, "index.json"); I = {"version": 1, "releves": []}
    if os.path.exists(f):
        I = json.load(open(f, encoding="utf-8")); assert I.get("version") == 1 and isinstance(I.get("releves"), list) and all(NOM.match(n) for n in I["releves"]), "index.json illisible"
    if I["releves"] and datetime.now(timezone.utc) - datetime.strptime(I["releves"][-1], "%Y-%m-%d/%H%M").replace(tzinfo=timezone.utc) < timedelta(minutes=ATTENTE): print("trop tôt : dernier relevé", I["releves"][-1]); return 4
    R, pannes = releve()
    if len(pannes) == 6: print("aucune source ne répond : rien n'est écrit", file=sys.stderr); return 1
    n = datetime.now(timezone.utc); nom = n.strftime("%Y-%m-%d/%H%M"); R = {"t": n.strftime("%Y-%m-%dT%H:%M:%SZ"), "pannes": pannes, **R}
    os.makedirs(os.path.join(dossier, nom[:10]), exist_ok=True); json.dump(R, open(os.path.join(dossier, nom + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    limite = (n - timedelta(days=JOURS)).strftime("%Y-%m-%d/%H%M"); L = sorted({*I["releves"], nom})
    for vieux in [x for x in L if x < limite]:
        p = os.path.join(dossier, vieux + ".json")
        if os.path.exists(p): os.remove(p)
        if os.path.isdir(os.path.dirname(p)) and not os.listdir(os.path.dirname(p)): os.rmdir(os.path.dirname(p))
    L = [x for x in L if x >= limite]
    resume(dossier, R)
    json.dump({"version": 1, "jours": JOURS, "maj": R["t"], "releves": L, "quoi": "Trafic, parkings, air et pollens de Nantes, relevés par le projet à chaque passage du robot. Heures UTC.", "sources": ["DIR Ouest, Bison Futé (Licence Ouverte 2.0)", "Nantes Métropole", "Air Pays de la Loire", "Pollinarium sentinelle de Nantes"], "licence": "Open Database License (ODbL)"}, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{nom} : {os.path.getsize(os.path.join(dossier, nom + '.json')) / 1024:.0f} Ko · {len(L)} relevés gardés" + (f" · en panne : {', '.join(pannes)}" if pannes else "")); return 3 if pannes else 0


def verifier(dossier):
    I = json.load(open(os.path.join(dossier, "index.json"), encoding="utf-8")); L = I["releves"]; ok = I.get("version") == 1 and L == sorted(set(L)) and all(NOM.match(n) for n in L) and len(L) > 0
    for n in L:
        R = json.load(open(os.path.join(dossier, n + ".json"), encoding="utf-8")); t = datetime.strptime(R["t"], "%Y-%m-%dT%H:%M:%SZ"); ok &= t.strftime("%Y-%m-%d/%H%M") == n and isinstance(R["pannes"], list)
        if "trafic" in R: T = R["trafic"]; ok &= len(T["id"]) == len(T["q"]) == len(T["v"]) == len(T["e"]) > 300 and T["id"] == sorted(T["id"])
        if "dir" in R: D = R["dir"]; ok &= len(D["id"]) == len(D["q"]) == len(D["v"]) > 15 and D["id"] == sorted(D["id"]) and datetime.fromisoformat(D["h"]).tzinfo is not None
        for k in ("parkings", "relais"):
            if k in R: ok &= all(len(p) == 9 and -1.9 < p[2] < -1.2 and 47 < p[3] < 47.5 for p in R[k])
        ok &= any(k in R for k in ("trafic", "dir", "parkings", "relais", "air", "pollens"))
    if os.path.isdir(os.path.join(dossier, "profils")):
        for n in os.listdir(os.path.join(dossier, "profils")): P = lit_profil(os.path.join(dossier, "profils", n)); ok &= all(len(A[k]) == 72 and min(A[k]) >= 0 for c in ("axes", "stations") for A in P[c].values() for k in ("n", "q", "v", "nv"))
    d = (datetime.strptime(L[-1], "%Y-%m-%d/%H%M") - datetime.strptime(L[0], "%Y-%m-%d/%H%M")).days if L else 0; ok &= d <= JOURS
    print(("✓" if ok else "✗"), len(L), "relevés, du", L[0], "au", L[-1], "·", sum(os.path.getsize(os.path.join(dossier, n + ".json")) for n in L) // 1024, "Ko"); return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["profil"] and len(a) == 2: sys.exit(profil(a[1]))
    if a[:1] == ["verifier"] and len(a) == 2: sys.exit(verifier(a[1]))
    if len(a) != 1: sys.exit(__doc__)
    sys.exit(range_(a[0]))
