"""Les données du Parc naturel régional Livradois-Forez, pour la carte de cartes/lieux/zone.py (ZONE=lf) :

    python telechargement/donnees_lf.py [parc mnt trous cosia wfs rpg osm communes ortho large]      ->  data/lf/
    ZONE=quimper python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes                 ->  data/quimper/ (le bassin de l'Odet)
    ZONE=quimper_ville python telechargement/donnees_lf.py lidar batiments                           ->  data/quimper_ville/ (la ville en 3D, cartes/lieux/vue3d_ville.py)

  parc.geojson              limite du parc (PatriNat, MNHN, couche patrinat_pnr:pnr de la Géoplateforme)
  mnt_5m.npy                relief LiDAR HD de l'IGN, pas de 5 m (float32, m NGF) ; « trous » : RGE ALTI là où le LiDAR manque
  cosia_5m.npy              occupation du sol CoSIA de l'IGN, pas de 5 m : le numéro de la classe de légende (0 à 16, 255 = rien)
  troncons_hydro.geojson, surfaces_hydro.geojson    BD TOPO (réseau, noms, plans d'eau)
  rpg.geojson               Registre parcellaire graphique (dernière année) : le groupe de culture de chaque parcelle,
                            pour séparer les prairies des cultures, que CoSIA confond
  zones_humides.geojson     OpenStreetMap, natural=wetland (tourbières, prairies humides)
  ortho_5m.jpg              mosaïque satellite SPOT 2025 de l'IGN, pixels de 5 m, pour la vue en 3D (« ortho », à demander)
  ortho_large_30m.jpg       la même autour du cadre (180 × 225 km, pixels de 30 m) : le lointain de la vue en 3D (« large », à demander)
  mnt_2m.npy, mns_2m.npy    (« lidar ») le relief et la surface LiDAR HD de l'IGN au pas de 2 m (bâti, arbres), pour une vue en 3D
  batiments.geojson         (« batiments ») les bâtiments de la BD TOPO : nature, hauteur, étages, altitudes du sol et du toit
  communes.json             geo.api.gouv.fr : nom, mairie, population des communes du Puy-de-Dôme, de la Haute-Loire, de la Loire et de l'Allier
et data/france/osm/waterways_lf.json (les cours d'eau nommés d'OpenStreetMap).

Le cadre (74 × 104,3 km en Lambert-93) contient le parc, à 1 : 185 000 sur une feuille A2 en portrait. Les tuiles WMS sont écrites
au fil de l'eau dans le fichier final ; une reprise ne refait que les tuiles qui manquent (data/lf/<couche>_fait.json).
Données : IGN (Licence Ouverte Etalab 2.0), PatriNat, ASP, © les contributeurs d'OpenStreetMap (ODbL).
"""
import io, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests
from PIL import Image
from pyproj import Transformer

# ZONE=quimper : les mêmes données pour un autre cadre (le bassin de l'Odet, de Quimper à la mer), dans data/<zone>/
LIEUX = {"lf": dict(cadre=(709800, 6445600, 783800, 6549900), deps=("63", "43", "42", "03")),
         "quimper": dict(cadre=(153500, 6772800, 207500, 6810400), deps=("29",)),
         "finistere_sud": dict(cadre=(116000, 6755000, 226000, 6831600), deps=("29", "56", "22")),   # le Finistère au sud de la rade de Brest, 110 × 76,6 km : de Sein au Morbihan, des Glénan à Crozon et Carhaix
         "bretagne": dict(cadre=(96400, 6686000, 412400, 6906000), deps=("29", "22", "56", "35", "44", "50", "53"), pas=20),   # la Bretagne, 316 × 220 km, d'Ouessant à Fougères,
                                                                    # de Belle-Île aux Sept-Îles : relief et CoSIA au pas de 20 m, les géométries simplifiées
         "quimper_ville": dict(cadre=(167100, 6787900, 174500, 6793130), deps=("29",)),   # Quimper et ses collines, 7,4 × 5,2 km, pour la vue en 3D
         "vernet_ville": dict(cadre=(733200, 6481000, 743800, 6488500), deps=("63",)),   # le Vernet-la-Varenne, le cadre de sa carte A3, pour la vue en 3D
         "vernet_zoom": dict(cadre=(731600, 6482600, 739000, 6489400), deps=("63",)),   # le Vernet-la-Varenne et ses hameaux, 7,4 × 6,8 km, pour la vue en 3D A1
         "lozemond": dict(cadre=(735700, 6484100, 737900, 6486100), deps=("63",)),   # Lozemond, du Moulinet à Farges, avec la Borie, 2,2 × 2 km : LiDAR et CoSIA à 1 m (fin)
         "lozemond_grand": dict(cadre=(734450, 6483500, 738000, 6487000), deps=("63",)),   # Lozemond en plus grand, 3,55 × 3,5 km : du plan d'eau des Sagnes à Torsiac, de Pierre Grosse au bas de la vallée du Cé
         "lozemond_large": dict(cadre=(734450, 6482300, 740000, 6488000), deps=("63",)),   # plus large encore, 5,55 × 3,7 km : jusqu'au Sapt et à Sainte-Catherine
         "redon": dict(cadre=(308000, 6731000, 326000, 6748000), deps=("35", "56", "44")),   # Redon, Saint-Jean-la-Poterie et les marais de l'Oust et de la Vilaine,
                                                                    # 18 × 17 km : de l'Île aux Pies à Rieux, de Peillac à Avessac (simulation/redon/redon_eau.py)
         "redon_bandes": dict(cadre=(314700, 6737900, 319700, 6742300), deps=("56", "35")),   # le zoom de Saint-Jean-la-Poterie, 5 × 4,4 km : les Bandes d'en Haut,
                                                                    # l'Arz, l'Oust et le canal, du bourg à Saint-Perreux et Redon (RES=1 ... fin ; cartes/redon/redon_zoom.py)
         "redon_large": dict(cadre=(310000, 6735300, 322000, 6745900), deps=("56", "35", "44")),   # autour des Bandes d'en Haut, 12 × 10,6 km : l'Arz en amont,
                                                                    # Saint-Vincent-sur-Oust, Redon en entier, le marais vers Rieux (RES=2 ... fin ; ZOOM=large cartes/redon/redon_zoom.py)
         "redon_grand": dict(cadre=(311400, 6735000, 325800, 6745180), deps=("56", "35", "44")),   # le grand Redon, 14,4 × 10,2 km centré sur la ville (la proportion
                                                                   # de l'A1) : les Bandes d'en Haut, l'Oust, la Vilaine, Saint-Nicolas, les marais de l'Isac (RES=2 ... fin lieux ; cartes/redon/redon_3d.py)
         "quimper_app": dict(cadre=(165000, 6783000, 180000, 6795000), deps=("29",)),   # Quimper et ses trois rivières, 15 × 12 km, pour la page de l'application
                                                                    # (ZONE=quimper_app ... lieux batiments ; simulation/quimper/quimper_eau.py, app/scripts/app_lieu.py quimper)
         "quimperle": dict(cadre=(204000, 6764000, 218000, 6777000), deps=("29", "56")),   # Quimperlé, l'Ellé, l'Isole et la Laïta, 14 × 13 km, pour la page de l'application
         "rennes": dict(cadre=(343000, 6779000, 362000, 6798000), deps=("35",)),   # Rennes, la Vilaine, l'Ille, la Flume et la Seiche, 19 × 19 km, pour la page de l'application
         "brest": dict(cadre=(138000, 6829000, 160000, 6844000), deps=("29",)),   # Brest, la Penfeld, l'Élorn et le fond de la rade, 22 × 15 km, pour la page de l'application
         "nm": dict(cadre=(351200, 6677000, 371200, 6705000), deps=("44",), out="data/nm", meta=False)}   # ZONE=nm ... rpg : les parcelles des cadres de la Sèvre
                                                                    # et de l'Erdre, dans data/nm (sans toucher à son meta.json) : prairies et cultures en 3D
LIEU = os.environ.get("ZONE", "lf"); DEPS = LIEUX[LIEU]["deps"]; PAS = LIEUX[LIEU].get("pas", 5)   # le pas du relief et de CoSIA, m
XA, YA, XB, YB = CADRE_LF = LIEUX[LIEU]["cadre"]                  # le cadre, Lambert-93 (comme ZONES[...] dans cartes/lieux/zone.py)
LARGE = 700000, 6385000, 880000, 6610000                           # autour, jusqu'aux monts du Lyonnais : le lointain de la vue en 3D
OUT = LIEUX[LIEU].get("out", f"data/{LIEU}"); os.makedirs(OUT, exist_ok=True); os.makedirs("data/france/osm", exist_ok=True)
WMS, WFS = "https://data.geopf.fr/wms-r", "https://data.geopf.fr/wfs/ows"
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"
QUOI = sys.argv[1:] or ["parc", "mnt", "cosia", "wfs", "rpg", "osm", "communes"]
t0 = time.time()
if LIEUX[LIEU].get("meta", True): json.dump({"bbox_l93": [XA, YA, XB, YB]}, open(f"{OUT}/meta.json", "w"))

def essais(f, n=8, attente=20):
    for k in range(n):
        try: return f()
        except Exception as e: print(f"  nouvel essai {k + 1} : {type(e).__name__} {str(e)[:120]}", flush=True); time.sleep(attente)
    raise RuntimeError("service indisponible")

def getmap(layer, fmt, bb, w, h):
    def un():
        r = S.get(WMS, params=dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS=layer, STYLES="", CRS="EPSG:2154",
                                   BBOX=",".join(map(str, bb)), WIDTH=w, HEIGHT=h, FORMAT=fmt), timeout=300)
        r.raise_for_status()
        if "xml" in r.headers.get("content-type", ""): raise RuntimeError(r.text[:300])
        return r.content
    return essais(un)

def mosaique(nom, layer, fmt, res, dtype, decode, tuile=2000, bandes=1, cadre=None):
    """Assemble les tuiles WMS dans data/lf/<nom>.npy (ligne 0 = nord), quatre à la fois ; reprend là où il s'était arrêté."""
    XA, YA, XB, YB = cadre or CADRE_LF
    H, W = round((YB - YA) / res), round((XB - XA) / res); f = f"{OUT}/{nom}.npy"; fj = f"{OUT}/{nom}_fait.json"
    fait = set(map(tuple, json.load(open(fj)))) if os.path.exists(fj) and os.path.exists(f) else set()
    m = np.lib.format.open_memmap(f, "r+" if fait else "w+", dtype, (H, W) if bandes == 1 else (H, W, bandes))
    L = [(i, j) for i in range(0, H, tuile) for j in range(0, W, tuile) if (i, j) not in fait]
    print(f"{nom} : {W} × {H} cases de {res} m, {len(L)} tuiles à faire", flush=True)
    def une(ij):
        i, j = ij; h, w = min(tuile, H - i), min(tuile, W - j)
        bb = (XA + j * res, YB - (i + tuile) * res, XA + (j + tuile) * res, YB - i * res)      # une tuile entière, rognée ensuite
        return ij, essais(lambda: decode(getmap(layer, fmt, bb, tuile, tuile), tuile))[:h, :w]   # une réponse tronquée : on redemande la tuile
    with ThreadPoolExecutor(4) as ex:
        for k, ((i, j), a) in enumerate(ex.map(une, L)):
            m[i:i + a.shape[0], j:j + a.shape[1]] = a; fait.add((i, j))
            if k % 4 == 3 or k == len(L) - 1: m.flush(); json.dump(sorted(fait), open(fj, "w"))
            print(f"  {nom} {k + 1}/{len(L)} · {time.time() - t0:.0f} s", flush=True)
    m.flush(); return m

bil = lambda b, n: np.frombuffer(b, "<f4").reshape(n, n)
# la légende CoSIA, dans l'ordre (couleurs relevées sur la légende de la Géoplateforme) ; une tuile rééchantillonnée mêle deux teintes
# au bord des objets : chaque pixel prend la classe de la teinte la plus proche (table de 32 × 32 × 32 teintes)
COSIA = [("Bâtiment", (206, 112, 121)), ("Zone perméable", (152, 119, 82)), ("Zone imperméable", (166, 170, 183)), ("Piscine", (98, 208, 255)),
         ("Sol nu", (187, 176, 150)), ("Surface eau", (51, 117, 161)), ("Neige", (233, 239, 254)), ("Conifère", (18, 100, 33)),
         ("Feuillu", (76, 145, 41)), ("Broussaille", (181, 195, 53)), ("Vigne", (176, 130, 144)), ("Pelouse", (140, 215, 106)),
         ("Culture", (222, 207, 85)), ("Terre labourée", (208, 163, 73)), ("Serre", (185, 226, 212)), ("Coupe", (223, 139, 82)), ("Autre", (34, 34, 34))]
_q = (np.arange(32) * 8 + 4).astype("i4"); _g = np.stack(np.meshgrid(_q, _q, _q, indexing="ij"), -1).reshape(-1, 3)
TABLE = np.abs(_g[:, None, :] - np.array([c for _, c in COSIA], "i4")[None]).sum(-1).argmin(-1).astype("u1"); del _g
def cosia(b, n):
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGBA")); q = (a[..., :3] >> 3).astype("i4")
    return np.where(a[..., 3] > 127, TABLE[(q[..., 0] << 10) | (q[..., 1] << 5) | q[..., 2]], 255).astype("u1")

photo = lambda b, n: np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))

def wfs(typename, out, garde=None, nmax=5000):
    feats, start = [], 0
    while True:
        def page():
            r = S.get(WFS, params=dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES=typename, SRSNAME="EPSG:2154",
                                       BBOX=f"{XA},{YA},{XB},{YB},EPSG:2154", OUTPUTFORMAT="application/json", COUNT=nmax, STARTINDEX=start), timeout=300)
            r.raise_for_status(); return r.json()["features"]
        f = essais(page)
        if garde: f = [dict(type="Feature", properties={k: x["properties"].get(k) for k in garde}, geometry=x["geometry"]) for x in f]
        if PAS > 5: f = [x for x in (dict(x, geometry=allege(x["geometry"])) for x in f) if x["geometry"]]   # un grand cadre : simplifiées au quart du pas, au mètre près
        feats += f; print(f"  {typename} : {len(feats)} · {time.time() - t0:.0f} s", flush=True)
        if len(f) < nmax: break
        start += nmax
    json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w")); return feats

def allege(g):
    from shapely.geometry import mapping, shape
    if not g: return g
    import shapely
    g_ = shapely.make_valid(shape(g).simplify(PAS / 4)); r_ = lambda c: [r_(u) for u in c] if isinstance(c[0], (list, tuple)) else [round(c[0]), round(c[1])]
    m_ = mapping(g_); return dict(type=m_["type"], coordinates=r_(m_["coordinates"])) if not g_.is_empty and m_["type"] != "GeometryCollection" else None

def overpass(q, out):
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter") * 4:
        try:
            r = S.post(url, data={"data": q}, timeout=400); r.raise_for_status(); n = len(r.json()["elements"])
            open(out, "w").write(r.text); return n
        except Exception as ex: print("  Overpass, nouvel essai :", url, str(ex)[:80], flush=True); time.sleep(20)
    raise RuntimeError("Overpass ne répond pas")

def overpass_morceaux(q, out, n=4):                               # un grand cadre : la requête en n × n morceaux (« {bb} » dans q), réunis sans doublon
    if PAS <= 5: return overpass(q.replace("{bb}", BB84), out)
    s_, o_, n_, e_ = map(float, BB84.split(",")); E, vus = [], set()
    for i in range(n):
        for j in range(n):
            bb = f"{s_ + (n_ - s_) * i / n:.4f},{o_ + (e_ - o_) * j / n:.4f},{s_ + (n_ - s_) * (i + 1) / n:.4f},{o_ + (e_ - o_) * (j + 1) / n:.4f}"
            overpass(q.replace("{bb}", bb), out + ".morceau")
            for el in json.load(open(out + ".morceau"))["elements"]:
                if (el["type"], el["id"]) not in vus: vus.add((el["type"], el["id"])); E.append(el)
            print(f"  Overpass, morceau {i * n + j + 1}/{n * n} : {len(E)} éléments", flush=True)
    os.remove(out + ".morceau"); json.dump({"elements": E}, open(out, "w")); return len(E)

to84 = Transformer.from_crs(2154, 4326, always_xy=True)
pts = [to84.transform(x, y) for x in (XA, XB) for y in (YA, YB)]
BB84 = f"{min(p[1] for p in pts) - .01:.4f},{min(p[0] for p in pts) - .01:.4f},{max(p[1] for p in pts) + .01:.4f},{max(p[0] for p in pts) + .01:.4f}"

if "parc" in QUOI:
    f = [x for x in wfs("patrinat_pnr:pnr", f"{OUT}/parc.geojson") if x["properties"].get("nom_site") == "Livradois-Forez"]
    json.dump({"type": "FeatureCollection", "features": f}, open(f"{OUT}/parc.geojson", "w")); print("parc :", len(f), "contour", flush=True)
if "mnt" in QUOI:
    m = mosaique(f"mnt_{PAS}m", "IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", PAS, "f4", bil); del m
if "mnt" in QUOI or "trous" in QUOI:                               # là où le LiDAR manque (quelques taches) : le RGE ALTI, tuile par tuile
    from scipy.ndimage import binary_dilation, median_filter
    m = np.load(f"{OUT}/mnt_{PAS}m.npy", mmap_mode="r+"); T = 2000; n0 = 0
    for i in range(0, m.shape[0], T):
        for j in range(0, m.shape[1], T):
            b = np.asarray(m[i:i + T, j:j + T])                    # au bord d'un trou, le service mêle « sans donnée » et altitude : des cases aberrantes,
            t_ = binary_dilation((b < -1000) | (np.abs(b - median_filter(b, 5)) > 30), iterations=2)   # à plus de 30 m de leurs voisines ; on les remplace avec leur bordure
            if not t_.any(): continue
            r = essais(lambda: bil(getmap("ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES", "image/x-bil;bits=32", (XA + j * PAS, YB - (i + T) * PAS, XA + (j + T) * PAS, YB - i * PAS), T, T), T))[:b.shape[0], :b.shape[1]]   # une réponse tronquée : on redemande
            m[i:i + T, j:j + T] = np.where(t_ & (r > -1000), r, b); n0 += int(t_.sum())
    m.flush(); v = np.asarray(m[::10, ::10])
    print(f"relief : {n0} cases sans LiDAR ou aberrantes remplacées par le RGE ALTI ; {v.min():.0f} à {v.max():.0f} m ; reste {int((np.asarray(m) < -1000).sum())} cases sans donnée", flush=True); del m
if "lidar" in QUOI:                                                 # le relief et la surface LiDAR HD au pas de 2 m ; là où ils manquent, le RGE ALTI, puis le relief
    for nom_, couche_ in (("mnt_2m", "MNT"), ("mns_2m", "MNS")):
        m = mosaique(nom_, f"IGNF_LIDAR-HD_{couche_}_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 2, "f4", bil, tuile=1400)
        t_ = np.asarray(m) < -1000; print(f"{nom_} : {100 * t_.mean():.2f} % sans LiDAR ; {float(np.asarray(m)[~t_].min()):.1f} à {float(np.asarray(m)[~t_].max()):.1f} m", flush=True)
        if t_.any() and couche_ == "MNT":
            from scipy.ndimage import distance_transform_edt
            r_ = mosaique("rgealti_2m", "ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES", "image/x-bil;bits=32", 2, "f4", bil, tuile=1400)
            m[:] = np.where(t_ & (np.asarray(r_) > -1000), r_, m); del r_; os.remove(f"{OUT}/rgealti_2m.npy"); os.remove(f"{OUT}/rgealti_2m_fait.json")
        if t_.any() and couche_ == "MNS": m[:] = np.where(t_, np.load(f"{OUT}/mnt_2m.npy"), m)
        m.flush(); del m
if "mns" in QUOI:                                                   # la surface LiDAR HD au pas de 5 m, sur le même cadre que le relief : ce qui dépasse du sol
    m = mosaique("mns_5m", "IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", 5, "f4", bil)   # (arbres, bâtiments), gardé en
    t_ = np.lib.format.open_memmap(f"{OUT}/sursol_5m.npy", "w+", "u1", m.shape); r_ = np.load(f"{OUT}/mnt_5m.npy", mmap_mode="r")   # décimètres × 2 (0 à 51 m)
    for i in range(0, m.shape[0], 1000):
        s_, z_ = np.asarray(m[i:i + 1000]), np.asarray(r_[i:i + 1000])
        t_[i:i + 1000] = np.clip(np.round(np.where(s_ > -1000, s_ - z_, 0) * 5), 0, 255).astype("u1")
    t_.flush(); v = np.asarray(t_[::4, ::4]); print(f"sursol : {100 * (v >= 10).mean():.1f} % du cadre à plus de 2 m ; 99e centile {np.percentile(v, 99) / 5:.1f} m", flush=True)
    del m, t_; os.remove(f"{OUT}/mns_5m.npy"); os.remove(f"{OUT}/mns_5m_fait.json")
if "fin" in QUOI:                                                  # un petit cadre, au plus fin : relief, surface (gardée en hauteur au-dessus du sol) et CoSIA au pas RES m (1 m)
    r_ = float(os.environ.get("RES", 1)); n_ = f"{r_:g}m"
    t_ = mosaique(f"mnt_{n_}", "IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", r_, "f4", bil)
    s_ = mosaique(f"mns_{n_}", "IGNF_LIDAR-HD_MNS_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", "image/x-bil;bits=32", r_, "f4", bil)
    t_, s_ = np.asarray(t_), np.asarray(s_); print(f"relief : {100 * (t_ < -1000).mean():.2f} % sans LiDAR, {t_[t_ > -1000].min():.0f} à {t_.max():.0f} m", flush=True)
    np.save(f"{OUT}/sursol_{n_}.npy", np.clip(np.round(np.where((s_ > -1000) & (t_ > -1000), s_ - t_, 0) * 5), 0, 255).astype("u1"))
    os.remove(f"{OUT}/mns_{n_}.npy"); os.remove(f"{OUT}/mns_{n_}_fait.json")
    m = mosaique(f"cosia_{n_}", "IGNF_COSIA_2024-2026", "image/png", r_, "u1", cosia)
    h = np.bincount(np.asarray(m).ravel(), minlength=256); h = h / h.sum()
    print("CoSIA : " + ", ".join(f"{n} {100 * h[k]:.1f} %" for k, (n, _) in enumerate(COSIA) if h[k] >= 0.001) + f", rien {100 * h[255]:.2f} %", flush=True); del m
if "photo" in QUOI:                                                # la photographie aérienne de l'IGN (BD ORTHO, la plus récente) au pas de 30 cm, pour le sol des vues 3D
    import io
    from PIL import Image
    pp_ = float(os.environ.get("PHOTO_PAS", "0.3")); np_ = f"photo_0m{round(pp_ * 100):02d}"   # PHOTO_PAS=0.5 : au pas de 50 cm (un grand cadre)
    p_ = mosaique(np_, "ORTHOIMAGERY.ORTHOPHOTOS", "image/jpeg", pp_, "u1", lambda b, n: np.asarray(Image.open(io.BytesIO(b)).convert("RGB")), bandes=3)
    Image.fromarray(np.asarray(p_)).save(f"{OUT}/{np_}.png"); print(f"photo : {OUT}/{np_}.png, {p_.shape[1]} × {p_.shape[0]} px", flush=True)
    del p_; os.remove(f"{OUT}/{np_}.npy"); os.remove(f"{OUT}/{np_}_fait.json")
if "batiments" in QUOI:
    wfs("BDTOPO_V3:batiment", f"{OUT}/batiments.geojson", garde=("nature", "usage_1", "hauteur", "nombre_d_etages", "altitude_minimale_sol", "altitude_maximale_toit",
                                                                     "materiaux_des_murs", "materiaux_de_la_toiture"))   # les matériaux : du cadastre (fichiers fonciers), codés sur deux chiffres
if "lieux" in QUOI:                                                 # les lieux-dits habités de la BD TOPO (bourgs, hameaux, quartiers) : un nom et un point, pour les vues 3D
    f = wfs("BDTOPO_V3:zone_d_habitation", f"{OUT}/lieux_dits.geojson", garde=("toponyme", "nature", "importance"))
    from shapely.geometry import mapping, shape as forme
    json.dump({"type": "FeatureCollection", "features": [dict(type="Feature", properties=x["properties"], geometry=mapping(forme(x["geometry"]).representative_point()))
                                                         for x in f if x["geometry"]]}, open(f"{OUT}/lieux_dits.geojson", "w"))
if "ortho" in QUOI:                                                 # la photo, pour la vue en 3D (cartes/lieux/vue3d_lf.py) : la mosaïque satellite SPOT 2025 de l'IGN,
    # d'une seule teinte sur tout le cadre (la BD ORTHO, département par département et année par année, fait des escaliers de dalles de 1 km)
    m = mosaique("ortho_5m", os.environ.get("ORTHO", "ORTHOIMAGERY.ORTHO-SAT.SPOT.2025"), "image/jpeg", 5, "u1", photo, bandes=3)
    Image.MAX_IMAGE_PIXELS = None; Image.fromarray(np.asarray(m)).save(f"{OUT}/ortho_5m.jpg", quality=92, subsampling=0); del m
    os.remove(f"{OUT}/ortho_5m.npy"); os.remove(f"{OUT}/ortho_5m_fait.json")
    print(f"orthophoto : {OUT}/ortho_5m.jpg, {os.path.getsize(f'{OUT}/ortho_5m.jpg') / 1e6:.0f} Mo", flush=True)
if "large" in QUOI:                                                 # la même image autour du cadre, pixels de 30 m : le lointain de la vue en 3D
    m = mosaique("ortho_large_30m", os.environ.get("ORTHO", "ORTHOIMAGERY.ORTHO-SAT.SPOT.2025"), "image/jpeg", 30, "u1", photo, bandes=3, cadre=LARGE)
    Image.MAX_IMAGE_PIXELS = None; Image.fromarray(np.asarray(m)).save(f"{OUT}/ortho_large_30m.jpg", quality=92, subsampling=0); del m
    os.remove(f"{OUT}/ortho_large_30m.npy"); os.remove(f"{OUT}/ortho_large_30m_fait.json")
    print(f"image du lointain : {OUT}/ortho_large_30m.jpg, {os.path.getsize(f'{OUT}/ortho_large_30m.jpg') / 1e6:.0f} Mo", flush=True)
if "cosia" in QUOI:
    m = mosaique(f"cosia_{PAS}m", "IGNF_COSIA_2024-2026", "image/png", PAS, "u1", cosia)
    h = np.bincount(np.asarray(m[::4, ::4]).ravel(), minlength=256); h = h / h.sum()
    print("CoSIA : " + ", ".join(f"{n} {100 * h[k]:.1f} %" for k, (n, _) in enumerate(COSIA) if h[k] >= 0.001) + f", rien {100 * h[255]:.2f} %", flush=True); del m
if "wfs" in QUOI:
    wfs("BDTOPO_V3:troncon_hydrographique", f"{OUT}/troncons_hydro.geojson")
    wfs("BDTOPO_V3:surface_hydrographique", f"{OUT}/surfaces_hydro.geojson")
if "rpg" in QUOI:
    wfs("RPG.LATEST:parcelles_graphiques", f"{OUT}/rpg.geojson", garde=("code_group", "code_cultu"))
if "osm" in QUOI:
    n = overpass_morceaux('[out:json][timeout:300];(way["waterway"]["name"]({bb});relation["type"="waterway"]["name"]({bb}););out tags geom;', f"data/france/osm/waterways_{LIEU}.json")
    print(f"OpenStreetMap : {n} cours d'eau nommés", flush=True)
    from shapely.geometry import LineString, Polygon, box, mapping
    from shapely.ops import polygonize, unary_union
    to93 = Transformer.from_crs(4326, 2154, always_xy=True).transform; xy = lambda g: [to93(p["lon"], p["lat"]) for p in g]
    tmp = f"{OUT}/_wetland.json"; overpass_morceaux('[out:json][timeout:300];(way["natural"="wetland"]({bb});relation["natural"="wetland"]({bb}););out tags geom;', tmp)
    F, CADRE = [], box(XA, YA, XB, YB)
    for el in json.load(open(tmp))["elements"]:
        t = el.get("tags", {})
        if el["type"] == "way":
            c = xy(el.get("geometry", [])); g = Polygon(c) if len(c) >= 4 else None
        else:                                                           # multipolygone : contours extérieurs moins les trous
            ext = [LineString(xy(m_["geometry"])) for m_ in el.get("members", []) if m_.get("role") != "inner" and len(m_.get("geometry", [])) >= 2]
            inn = [LineString(xy(m_["geometry"])) for m_ in el.get("members", []) if m_.get("role") == "inner" and len(m_.get("geometry", [])) >= 2]
            g = unary_union(list(polygonize(unary_union(ext)))) if ext else None
            if g is not None and inn: g = g.difference(unary_union(list(polygonize(unary_union(inn)))))
        if g is None: continue
        g = g.buffer(0).intersection(CADRE)
        if not g.is_empty and g.area > 500: F.append(dict(type="Feature", properties=dict(nature=t.get("wetland", ""), nom=t.get("name", "")), geometry=mapping(g)))
    json.dump(dict(type="FeatureCollection", features=F), open(f"{OUT}/zones_humides.geojson", "w")); os.remove(tmp)
    from shapely.geometry import shape
    print(f"zones humides : {len(F)}, {sum(shape(f['geometry']).area for f in F) / 1e6:.1f} km²", flush=True)
if "fonds" in QUOI:                                                 # les fonds marins du cadre (EMODnet Bathymetry, pleine résolution : 1/16 de minute d'arc, ≈ 115 m), en dalles
    import ssl, urllib.request                                      # de 1° × 1°, reprojetés au pas de 50 m sur le cadre ; les cases sans donnée prennent la valeur de la plus proche
    from rasterio.io import MemoryFile; from rasterio.warp import reproject, transform_bounds; from rasterio.enums import Resampling
    from rasterio.transform import from_origin; from scipy.ndimage import distance_transform_edt
    RF = 50; HF, WF = (YB - YA) // RF, (XB - XA) // RF; z_ = np.full((HF, WF), np.nan, "f4")
    lo0, la0, lo1, la1 = transform_bounds(2154, 4326, XA, YA, XB, YB, densify_pts=21)
    TLS = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE", "/etc/ssl/cert.pem"))
    URLF = ("https://ows.emodnet-bathymetry.eu/wcs?service=WCS&version=2.0.1&request=GetCoverage&CoverageId=emodnet__mean&format=image/tiff"
            "&subset=Lat({},{})&subset=Long({},{})")
    def dalle(ll):
        la, lo = ll
        def un():
            with urllib.request.urlopen(URLF.format(la, la + 1, lo, lo + 1), timeout=300, context=TLS) as r: o = r.read()
            if o[:2] not in (b"II", b"MM"): raise ValueError(o[:120].decode("utf8", "replace"))
            with MemoryFile(o) as m, m.open() as s_: return s_.read(1).astype("f4"), s_.transform
        return ll, essais(un, attente=10)
    L_ = [(la, lo) for la in range(int(np.floor(la0)), int(np.ceil(la1))) for lo in range(int(np.floor(lo0)), int(np.ceil(lo1)))]
    with ThreadPoolExecutor(4) as ex:
        for k, ((la, lo), (a_, tr_)) in enumerate(ex.map(dalle, L_)):
            a_[~np.isfinite(a_) | (a_ < -12000) | (a_ > 9000)] = np.nan; d_ = np.full((HF, WF), np.nan, "f4")
            reproject(a_, d_, src_transform=tr_, src_crs=4326, dst_transform=from_origin(XA, YB, RF, RF), dst_crs=2154, resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
            z_ = np.where(np.isfinite(d_), d_, z_); print(f"  fonds {k + 1}/{len(L_)} · {time.time() - t0:.0f} s", flush=True)
    vide = ~np.isfinite(z_); print(f"fonds : {100 * vide.mean():.2f} % sans donnée, comblés par la plus proche", flush=True)
    if vide.any(): z_ = z_[tuple(distance_transform_edt(vide, return_distances=False, return_indices=True))]
    np.savez_compressed(f"{OUT}/fonds_{RF}m.npz", z=np.round(np.minimum(z_, 0)).astype("i2"), cadre=np.array([XA, YA, XB, YB]), pas=RF)
    print(f"fonds : {OUT}/fonds_{RF}m.npz, {WF} × {HF}, jusqu'à {np.nanmin(z_):.0f} m", flush=True)
if "communes" in QUOI:
    C = []
    for dep in DEPS:
        r = essais(lambda: S.get(f"https://geo.api.gouv.fr/departements/{dep}/communes", params=dict(fields="nom,code,population,centre,mairie", format="json"), timeout=120))
        r.raise_for_status(); C += r.json()
    json.dump(C, open(f"{OUT}/communes.json", "w")); print(f"communes : {len(C)}", flush=True)
print(f"LF_TELECHARGE {time.time() - t0:.0f} s", flush=True)
