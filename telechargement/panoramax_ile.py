"""Photos de rue à 360° de Panoramax pour les façades de l'île (cartes/jumeau/facades.py) : licence Etalab 2.0 seulement, visages déjà floutés par le service.
    .venv/bin/python -I telechargement/panoramax_ile.py liste      ville : photos ouvertes à 360° des nouveaux carrés → panoramax/ville_tout.json (« ville », « reze » ou « anneau » à la fin des commandes suivantes)
    .venv/bin/python -I telechargement/panoramax_ile.py choix      depuis panoramax/tout.json (liste complète) → panoramax/ile_liste.json, photos espacées
    .venv/bin/python -I telechargement/panoramax_ile.py photos     → panoramax/sd/<id>.jpg (2048 px de large) ; se relance tel quel"""
import concurrent.futures as cf, gzip, json, os, sys, time, urllib.request
sys.path.insert(0, "cartes/jumeau")
import numpy as np
from preparer import CADRES, D, ZONES
P = D + "panoramax/"; ZONE = sys.argv[2] if len(sys.argv) > 2 else "ile"; TOUT, LISTE = f"{ZONE}_tout.json" if ZONE != "ile" else "tout.json", f"{ZONE}_liste.json"; NOMS = [n for n in CADRES if n in ZONES[ZONE] and (len(sys.argv) < 4 or n in sys.argv[3:])]; PLAFOND = {"ile": 7.5e9, "ville": 8.4e9, "reze": 11.2e9, "anneau": 10.75e9}[ZONE]                              # octets de photos en tout, l'essai compris : l'enveloppe du plan est de 10 Go


def liste():                                                       # la recherche rend 1000 photos au plus : une case trop pleine est coupée en quatre
    from pyproj import Transformer
    t = Transformer.from_crs(2154, 4326, always_xy=True); G = {}; vus = [0, 0]
    def lit(u):
        time.sleep(.5)                                             # le service limite le rythme : une demande à la fois, et on attend ce qu'il demande
        for k in range(8):
            try: r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python", "Accept-Encoding": "gzip"}), timeout=60); d = r.read(); vus[0] += len(d); vus[1] += 1; return json.loads(gzip.decompress(d) if r.headers.get("Content-Encoding") == "gzip" else d)["features"]      # quatorze fois moins à recevoir
            except Exception as e: err = e; time.sleep(min(120, max(5 * 2 ** k, int((getattr(e, "headers", None) or {}).get("Retry-After") or 0))))
        raise err
    def case(b):
        x, y = t.transform([b[0], b[2], b[0], b[2]], [b[1], b[1], b[3], b[3]]); F = lit(f"https://api.panoramax.xyz/api/search?limit=1000&bbox={min(x):.6f},{min(y):.6f},{max(x):.6f},{max(y):.6f}")
        if len(F) >= 1000 and b[2] - b[0] > 16: m, n = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; [case(q) for q in ((b[0], b[1], m, n), (m, b[1], b[2], n), (b[0], n, m, b[3]), (m, n, b[2], b[3]))]; return
        for f in F:
            if f["properties"].get("license") == "etalab-2.0" and f["properties"].get("pers:interior_orientation", {}).get("field_of_view") == 360: G[f["id"]] = f
    C = {(x, y) for n in NOMS for x in range(CADRES[n][0] - 125, CADRES[n][2] + 125, 125) for y in range(CADRES[n][1] - 125, CADRES[n][3] + 125, 125)}; C = sorted(C, key=lambda c: max(abs(c[0] - 355940), abs(c[1] - (6686800 if ZONE == "reze" else 6690600 if ZONE == "anneau" else 6689290))))      # autour du château, ou de Pont-Rousseau, d'abord
    os.makedirs(P + "cases", exist_ok=True)
    for i, c in enumerate(C):                                      # une case lue est gardée : la recherche reprend où elle s'est arrêtée
            f = f"{P}cases/{c[0]}_{c[1]}.json"; tout = dict(G); G.clear()
            if os.path.exists(f): G.update({q["id"]: q for q in json.load(open(f))})
            else: case((*c, c[0] + 125, c[1] + 125)); json.dump(list(G.values()), open(f + ".tmp", "w")); os.rename(f + ".tmp", f)
            G.update(tout)
            if i % 20 == 0: json.dump(list(G.values()), open(P + TOUT + ".tmp", "w")); os.rename(P + TOUT + ".tmp", P + TOUT); print(i, "/", len(C), len(G), "photos", round(vus[0] / 1e6), "Mo", flush=True)
    json.dump(list(G.values()), open(P + TOUT, "w")); print("fini :", len(G), "photos ouvertes à 360°,", vus[1], "pages,", round(vus[0] / 1e6), "Mo")


def choix(pas=6.):                                                 # MAX=6800 : pas plus de tant de photos nouvelles ; l'écart entre elles s'agrandit jusque-là
    from pyproj import Transformer
    t = Transformer.from_crs(4326, 2154, always_xy=True); L = [f for f in json.load(open(P + TOUT)) if f["properties"].get("license") == "etalab-2.0" and f["properties"].get("pers:interior_orientation", {}).get("field_of_view") == 360 and f["properties"]["datetime"] > "2024-06"]
    x, y = t.transform(*np.array([f["geometry"]["coordinates"][:2] for f in L]).T); B = np.array([CADRES[n] for n in NOMS]); dedans = ((x[:, None] > B[:, 0] - 60) & (x[:, None] < B[:, 2] + 60) & (y[:, None] > B[:, 1] - 60) & (y[:, None] < B[:, 3] + 60)).any(1)
    rang = np.array([0 if "Qoo" in str(f["properties"]["pers:interior_orientation"].get("camera_model")) else 1 for f in L]); deja = np.array([os.path.exists(f"{P}sd/{f['id']}.jpg") for f in L]); O = [int(i) for i in np.lexsort((x, rang, ~deja)) if dedans[i]]; X, Y, K, V = x.tolist(), y.tolist(), rang.tolist(), deja.tolist(); maxi = int(os.environ.get("MAX", 10 ** 9))
    while True:
        garde = []; G = {}
        for i in O:                                                # les appareils les plus récents d'abord, puis on comble
            c = (int(X[i] // pas), int(Y[i] // pas), K[i])
            if not V[i] and any((X[i] - X[k]) ** 2 + (Y[i] - Y[k]) ** 2 < pas * pas for a in (-1, 0, 1) for b in (-1, 0, 1) for k in G.get((c[0] + a, c[1] + b, c[2]), ())): continue
            G.setdefault(c, []).append(i); garde.append(i)
        neuves = sum(not V[i] for i in garde); print("écart", pas, "m :", neuves, "nouvelles", flush=True)
        if neuves <= maxi: break
        pas += 1
    json.dump([L[i] for i in garde], open(P + LISTE, "w")); print(len(L), "photos ouvertes,", int(dedans.sum()), "sur l'île et ses bords,", len(garde), "retenues,", int(deja.sum()), "déjà là")


def photos():
    os.makedirs(P + "sd", exist_ok=True); L = json.load(open(P + LISTE)); R = [f for f in L if not os.path.exists(f"{P}sd/{f['id']}.jpg")]; tot = [sum(e.stat().st_size for e in os.scandir(P + "sd"))]; n = [0]; t0 = time.time()
    def un(f):
        if tot[0] > PLAFOND - 2e9: return
        p = f"{P}sd/{f['id']}.jpg"
        for k in range(4):
            try:
                d = urllib.request.urlopen(urllib.request.Request(f["assets"]["sd"]["href"], headers={"User-Agent": "python"}), timeout=30).read(); open(p + ".tmp", "wb").write(d); os.rename(p + ".tmp", p); tot[0] += len(d); n[0] += 1; break
            except Exception: time.sleep(2 ** k)
        if n[0] % 500 == 0: print(n[0], "/", len(R), round(tot[0] / 1e9, 2), "Go", round(time.time() - t0), "s", flush=True)
    with cf.ThreadPoolExecutor(4) as x: list(x.map(un, R))
    print("fini :", sum(os.path.exists(f"{P}sd/{f['id']}.jpg") for f in L), "/", len(L), round(tot[0] / 1e9, 2), "Go")


if __name__ == "__main__": {"liste": liste, "choix": choix, "photos": photos}[sys.argv[1]]()
