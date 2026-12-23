"""Prépare les fichiers du jumeau numérique de Nantes (app/site/jumeau/donnees/) à partir des données brutes (jumeau_brut.py).

    .venv/bin/python -I app/scripts/jumeau.py                      toutes les étapes
    .venv/bin/python -I app/scripts/jumeau.py bati points          seulement celles-ci
    .venv/bin/python -I app/scripts/jumeau.py verifier             compare les fichiers produits à leurs sources

  surfaces    images de classes au pas de 12 m (une valeur par classe, 0 = rien) + iris.png (numéro d'IRIS sur deux octets)
  bati        batiments.bin : usage, année, étiquette énergie, chauffage, logements, habitants, IRIS de chaque bâtiment de bati.bin
  toits       toits.bin : matériau, hauteur du faîte au-dessus du mur (BD TOPO) et couleur vue du ciel (photo IGN) de chaque toit
  ponts       ponts.json : tabliers des ponts à leur altitude ; clochers, cheminées, éoliennes, antennes, pylônes
  iris        iris.json : population, revenus, énergie, prix, îlot de chaleur, par IRIS (à lancer après « bati » et « surfaces »)
  points      points.json : écoles, santé, équipements, sites industriels, lieux frais, sites naturels, piézomètres
  photo       photo.jpg : photo aérienne IGN au pas de 12 m (la haute définition est demandée à l'IGN quand on s'approche)
  arbres      arbres.bin + especes.json : l'inventaire des arbres ; boisement.png : part du sol couverte d'arbres (CoSIA)
  transport   transport.json : lignes, arrêts et tracé entre deux arrêts (BD TOPO)
  rues        rues.bin : axes des rues et voies ferrées ; rues_m.png : longueur de rue dans chaque case de 30 m

Vie privée : les noms de propriétaires de la BDNB ne sont pas lus. Les ventes ne sortent qu'en médiane, à partir de 5 par IRIS.
"""
import collections, csv, io, json, math, os, re, sqlite3, struct, sys, zipfile
import numpy as np
import pandas as pd
import rasterio.features as rf
from rasterio.transform import from_origin
import shapely
from shapely.geometry import shape, box
from shapely.strtree import STRtree
from pyproj import Transformer
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
os.chdir(RACINE)
B, D, SITE = "data/jumeau/brut/", "app/site/jumeau/donnees/", "app/site/"
X0, Y0, X1, Y1 = 328000, 6676200, 371200, 6705000
R = 12                                                          # pas des images de classes (m)
W, H = (X1 - X0) // R, (Y1 - Y0) // R
TR = from_origin(X0, Y1, R, R)
DOM = box(X0, Y0, X1, Y1)
L93 = Transformer.from_crs(4326, 2154, always_xy=True)
ORTHO = lambda: next((f for f in ("data/nm/ortho_nm_4m.jpg",) if os.path.exists(f) and Image.open(f).size == (10800, 7200)), "data/nm/ortho_4m.jpg")
SOCIETES = {"SNCF Voyageurs", "SEMO Nantes", "GEOCYCLE France"}     # « NOM Prénom » en apparence


def nom_de_personne(s):
    """Une raison sociale écrite « NOM Prénom » est celle d'un particulier : elle n'est pas publiée."""
    return s not in SOCIETES and bool(re.fullmatch(r"(?:[A-ZÀ-Þ][A-ZÀ-Þ'’-]+ )+[A-ZÀ-Þ][a-zß-ÿ]+(?:[ -][A-ZÀ-Þ][a-zß-ÿ]+)*", (s or "").strip()))
COM = {f["properties"]["code"]: f["properties"]["nom"] for f in json.load(open("data/nm_communes.geojson"))["features"]}


# ------------------------------------------------------------------ outils
def feats(nom):
    return [f for f in json.load(open(B + nom))["features"] if f["geometry"]]


def geom(f, wgs=False):
    g = shape(f["geometry"])
    if wgs:
        g = shapely.transform(g, lambda a: np.column_stack(L93.transform(a[:, 0], a[:, 1])))
    return g if g.is_valid else g.buffer(0)


def tol(nom):
    return f"{nom} {os.path.getsize(D + nom) // 1024} Ko"


def image(nom, a):
    Image.fromarray(a).save(D + nom, optimize=True)
    print(" ", tol(nom), {int(k): int(n) for k, n in zip(*np.unique(a, return_counts=True))} if a.ndim == 2 and len(np.unique(a)) < 30 else a.shape, flush=True)


def ecrit(nom, d):
    json.dump(d, open(D + nom, "w"), ensure_ascii=False, separators=(",", ":"))
    print(" ", tol(nom), flush=True)


def trame(paires, tous=False):
    """Dessine des (géométrie, classe) : la dernière classe l'emporte."""
    paires = [(g, v) for g, v in paires if not g.is_empty and g.intersects(DOM)]
    return rf.rasterize(paires, out_shape=(H, W), transform=TR, fill=0, dtype="uint8", all_touched=tous) if paires else np.zeros((H, W), "u1")


def dbf(b):
    n, lh, lr = struct.unpack("<IHH", b[4:12]); ch = []; o = 32
    while b[o] != 13:
        ch.append((b[o:o + 11].split(b"\0")[0].decode(), b[o + 16])); o += 32
    a = np.frombuffer(b, "u1", n * lr, lh).reshape(n, lr); out = {}; p = 1
    for nom, lg in ch:
        out[nom] = np.char.strip(np.frombuffer(a[:, p:p + lg].tobytes(), f"S{lg}")); p += lg
    return out


def shp(b, garde=None):
    """Géométries d'un shapefile de polygones, dans l'ordre du .dbf (None hors du cadre)."""
    o = 100; k = -1
    while o < len(b):
        n = struct.unpack(">i", b[o + 4:o + 8])[0] * 2; r = memoryview(b)[o + 8:o + 8 + n]; o += 8 + n; k += 1
        if struct.unpack("<i", r[:4])[0] not in (5, 15, 25):
            yield k, None; continue
        bb = struct.unpack("<4d", r[4:36])
        if not (bb[0] < X1 and bb[2] > X0 and bb[1] < Y1 and bb[3] > Y0) or (garde is not None and not garde[k]):
            yield k, None; continue
        np_, nq = struct.unpack("<2i", r[36:44])
        parts = np.append(np.frombuffer(r[44:44 + 4 * np_], "<i4"), nq); pts = np.frombuffer(r[44 + 4 * np_:44 + 4 * np_ + 16 * nq], "<f8").reshape(-1, 2)
        ext, trous = [], []
        for a_, b_ in zip(parts[:-1], parts[1:]):
            q = pts[a_:b_]
            if len(q) < 4: continue
            (ext if np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) < 0 else trous).append(q)
        yield k, (ext, trous)


# ------------------------------------------------------------------ surfaces
ZH = ["Zones humides en bordures de l'estuaire", "Marais aménagés", "Zones humides de plaines alluviales", "Zones humides en bordures des grands étangs",
      "Mares", "Zones humides de bandes riveraines", "Zones humides hors bandes riveraines", "Zones humides à l'amont"]
PLU = [("UMa", 1), ("UMb", 2), ("UMc", 3), ("UMd", 4), ("UMe", 5), ("UE", 6), ("US", 7), ("1AU", 8), ("2AU", 9), ("A", 10), ("Nn", 11), ("Ns", 11), ("Nf", 12), ("N", 13), ("U", 14)]


def surfaces():
    def zh():
        out = []
        for f in feats("zh.geojson"):
            k = next((i + 1 for i, d in enumerate(ZH) if f["properties"]["typologie"].startswith(d)), 0)
            if k:
                x, y = L93.transform(f["properties"]["geo_point_2d"]["lon"], f["properties"]["geo_point_2d"]["lat"])
                if X0 - 5000 < x < X1 + 5000 and Y0 - 5000 < y < Y1 + 5000: out.append((geom(f, True), k))
        image("zones_humides.png", trame(out))
    def plu():
        out = []
        for f in feats("plu.geojson"):
            l = f["properties"]["libelle"]; k = next((v for d, v in PLU if l.startswith(d)), 0)
            if not k: print("  zone inconnue", l)
            out.append((geom(f, abs(shape(f["geometry"]).bounds[0]) < 180), k))
        image("plu.png", trame(out))
    def nature():
        F = {"Forêt fermée feuillus": 1, "Forêt fermée mixte": 2, "Forêt ouverte mixte": 2, "Forêt fermée conifères": 3, "Forêt ouverte conifères": 3, "Forêt ouverte feuillus": 4,
             "Peupleraie": 5, "Lande": 6, "Formation herbacée": 6, "Forêt fermée sans couvert arboré": 4}
        out = [(geom(f), F[f["properties"]["tfv_g11"]]) for f in feats("foret.geojson")]
        haies = [(geom(f), 7) for f in feats("haies.geojson")]
        a = trame(out); h = trame([(g.buffer(4) if "Line" in g.geom_type else g, 7) for g, _ in haies], tous=True)
        image("boisements.png", np.where(a > 0, a, h))
        p = np.zeros((H, W), "u1")                              # 1 ZNIEFF, 2 Natura 2000, 3 les deux
        p |= (trame([(geom(f), 1) for f in feats("znieff1.geojson")]) > 0).astype("u1")
        p |= (trame([(geom(f), 1) for n in ("sic", "zps") for f in feats(n + ".geojson")]) > 0).astype("u1") * 2
        image("proteges.png", p)
    def lcz():
        z = zipfile.ZipFile(B + "lcz.zip"); t = dbf(z.read("LCZ_SPOT_2022_Nantes.dbf")); c = t["lcz_int"].astype(float).astype(int); out = []
        for k, g in shp(z.read("LCZ_SPOT_2022_Nantes.shp")):
            if g is None or not 0 < c[k] < 18: continue
            for e in g[0]:                                      # les trous sont recouverts par les polygones qu'ils contiennent : on dessine les grands d'abord
                out.append((shapely.Polygon(e), int(c[k])))
        out.sort(key=lambda p: -p[0].area); image("lcz.png", trame(out))
    def bruit():
        z = zipfile.ZipFile(B + "bruit44.zip")
        for nom, src in (("bruit_route", "_R_A_LD_"), ("bruit_fer", "_F_A_LD_")):
            f = next(n for n in z.namelist() if src in n and n.endswith(".dbf")); t = dbf(z.read(f)); lv = t["LEGENDE"].astype(int); out = []
            for k, g in shp(z.read(f[:-3] + "shp")):
                if g is None: continue
                p = shapely.Polygon(g[0][0]) if len(g[0]) == 1 else shapely.MultiPolygon([shapely.Polygon(e) for e in g[0]])
                p = p.buffer(0)
                if g[1]: p = p.difference(shapely.union_all([shapely.Polygon(e).buffer(0) for e in g[1]]))
                out.append((p, (lv[k] - 50) // 5))              # 55 -> 1 … 75 -> 5
            out.sort(key=lambda p: p[1]); image(nom + ".png", trame(out))
    def brgm():
        def classe(f, coul):
            a = np.asarray(Image.open(B + f).convert("RGBA")).astype(int); d = np.stack([((a[..., :3] - c) ** 2).sum(-1) for c, _ in coul]); v = np.array([k for _, k in coul])[d.argmin(0)]
            v[a[..., 3] < 60] = 0; return np.asarray(Image.fromarray(v.astype("u1")).resize((W, H), 0))
        image("argiles.png", classe("argiles.png", [((253, 253, 151), 1), ((253, 163, 0), 2), ((253, 0, 0), 3)]))
        image("nappes.png", classe("nappes.png", [((251, 251, 251), 0), ((251, 125, 0), 1), ((225, 23, 26), 2)]))      # 1 cave, 2 débordement
    def iris():
        F = sorted(feats("iris.geojson"), key=lambda f: f["properties"]["code_iris"]); a = np.zeros((H, W), "u2")
        a = rf.rasterize([(geom(f), i + 1) for i, f in enumerate(F)], out_shape=(H, W), transform=TR, fill=0, dtype="uint16")
        image("iris.png", np.dstack([a & 255, a >> 8, a * 0]).astype("u1"))
        ecrit("iris_noms.json", [{"c": f["properties"]["code_iris"], "n": f["properties"]["nom_iris"], "v": f["properties"]["code_insee"], "vn": f["properties"]["nom_commune"], "t": f["properties"]["type_iris"]} for f in F])
    L = [zh, plu, nature, lcz, bruit, brgm, iris]; en_parallele([f for f in L if f.__name__ in sys.argv] or L)      # « surfaces brgm » : une seule


def en_parallele(L):
    """Chaque fonction dans son propre processus : elles ne dépendent pas les unes des autres."""
    ids = []
    for f in L:
        p = os.fork()
        if not p:
            c = 1
            try: f(); c = 0
            except Exception:
                import traceback; traceback.print_exc()
            sys.stdout.flush(); os._exit(c)
        ids.append((p, f.__name__))
    rate = [n for p, n in ids if os.waitpid(p, 0)[1]]
    if rate: raise SystemExit("échec : " + ", ".join(rate))


# ------------------------------------------------------------------ bâtiments
def lit_bati():
    b = open(SITE + "bati.bin", "rb").read(); n = struct.unpack("<I", b[:4])[0]; o = 4; P = []; hh = np.empty(n)
    for i in range(n):
        k = b[o]; hh[i] = b[o + 1] / 2; P.append(np.frombuffer(b, "<u2", 2 * k, o + 2).reshape(-1, 2).astype(float) + (X0, Y0)); o += 2 + 4 * k
    return P, hh


USAGES = {"Résidentiel individuel": 1, "Résidentiel collectif": 2, "Tertiaire": 3, "Dépendance": 6, "Secondaire": 4, "Primaire": 5}
BDT = {"Résidentiel": 1, "Commercial et services": 3, "Industriel": 4, "Agricole": 5, "Annexe": 6, "Sportif": 7, "Religieux": 8}
CHAUF = [("reseau", 5), ("fioul", 3), ("bois", 4), ("gaz", 1), ("electri", 2), ("électri", 2)]
CEL = 200


def bdnb(t, cols):
    with zipfile.ZipFile(B + "bdnb44.zip").open(f"csv/{t}.csv") as f:
        return pd.read_csv(f, sep=";", usecols=cols, dtype=str)


def carreaux():
    """Carreaux INSEE de 200 m (Filosofi 2021) qui touchent la carte."""
    t = Transformer.from_crs(2154, 3035, always_xy=True); x, y = t.transform([X0, X0, X1, X1], [Y0, Y1, Y0, Y1]); out = []
    cols = ["idcar_200m", "i_est_200", "ind", "men", "men_pauv", "ind_snv", "ind_0_3", "ind_4_5", "ind_6_10", "ind_11_17", "ind_65_79", "ind_80p"]
    with zipfile.ZipFile(B + "filosofi.zip").open("carreaux_200m_met.csv") as f:
        for d in pd.read_csv(f, usecols=cols, chunksize=400000):
            q = d.idcar_200m.str.extract(r"N(\d+)E(\d+)").astype(int); m = q[1].between(min(x) - 200, max(x)) & q[0].between(min(y) - 200, max(y))
            if m.any(): out.append(d[m].assign(N=q[0][m], E=q[1][m]))
    return pd.concat(out).reset_index(drop=True)


def bati():
    P, hh = lit_bati(); n = len(P); print(" ", n, "bâtiments", flush=True)
    G = np.array([shapely.Polygon(p) for p in P]); G = np.where(shapely.is_valid(G), G, shapely.buffer(G, 0)); C = shapely.point_on_surface(G); aire = shapely.area(G)
    # 1. BDNB : la construction qui contient le bâtiment, puis son groupe
    c = bdnb("batiment_construction", ["WKT", "batiment_groupe_id", "code_commune_insee"]); pr = c.WKT.str.extract(r"(\d+\.?\d*) (\d+\.?\d*)").astype(float)
    c = c[pr[0].between(X0, X1) & pr[1].between(Y0, Y1)].reset_index(drop=True); g = shapely.from_wkt(c.WKT.values); T = STRtree(g)
    i, j = T.query(C, predicate="within"); lien = np.full(n, -1); lien[i] = j
    reste = np.flatnonzero(lien < 0); i, j = T.query_nearest(C[reste], max_distance=3, all_matches=False); lien[reste[i]] = j
    print("  reliés à la BDNB : %.1f %%" % (100 * (lien >= 0).mean()), flush=True)
    gid = np.where(lien >= 0, c.batiment_groupe_id.values[lien], None); gs = pd.Series(gid)
    ffo = bdnb("batiment_groupe_ffo_bat", ["batiment_groupe_id", "annee_construction", "nb_log"]).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id")
    us = bdnb("batiment_groupe_synthese_propriete_usage", ["batiment_groupe_id", "usage_principal_bdnb_open"]).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id")
    dpe = bdnb("batiment_groupe_dpe_representatif_logement", ["batiment_groupe_id", "classe_bilan_dpe", "type_energie_chauffage"]).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id")
    an = pd.to_numeric(gs.map(ffo.annee_construction), errors="coerce").fillna(0).astype(int).to_numpy(copy=True); an[(an < 1200) | (an > 2027)] = 0
    # 2. BD TOPO : l'usage et le nombre de logements du bâtiment lui-même
    bt, nl = [], []; ug = []
    for f in json.load(open("data/nm/batiments.geojson"))["features"]:
        if not f["geometry"]: continue
        for q in f["geometry"]["coordinates"]: ug.append(shapely.Polygon([p[:2] for p in q[0]])); bt.append(BDT.get(f["properties"]["usage_1"], 0)); nl.append(f["properties"]["nombre_de_logements"] or 0)
    T2 = STRtree(ug); i, j = T2.query(C, predicate="within"); l2 = np.full(n, -1); l2[i] = j; bt, nl = np.array(bt + [0]), np.array(nl + [0]); u2, n2 = bt[l2], nl[l2]
    print("  usages BDNB :", us.usage_principal_bdnb_open.value_counts().to_dict(), flush=True)
    u1 = gs.map(us.usage_principal_bdnb_open).map(USAGES).fillna(0).astype(int).values
    usage = np.where((u2 >= 5) | (u1 == 0), u2, np.where((u2 == 4) & (u1 == 3), 4, u1))      # la BD TOPO précise agricole, annexe, sport et culte
    e = gs.map(dpe.classe_bilan_dpe).map({l: k + 1 for k, l in enumerate("ABCDEFG")}).fillna(0).astype(int).to_numpy(copy=True)
    e[~np.isin(usage, (1, 2, 3))] = 0
    ch = gs.map(dpe.type_energie_chauffage).fillna("").map(lambda s: next((k for m, k in CHAUF if m in s.lower()), 0)).values
    # 3. logements : ceux du groupe (fichiers fonciers), partagés selon le volume entre ses bâtiments d'habitation ; sinon ceux de la BD TOPO
    vol = aire * hh; ng = pd.to_numeric(gs.map(ffo.nb_log), errors="coerce").fillna(0).values; hab = np.isin(usage, (0, 1, 2, 3)); vh = vol * hab
    sg = pd.Series(vh).groupby(pd.factorize(gs)[0]).transform("sum").values; log = np.where((lien >= 0) & (sg > 0), ng * vh / np.maximum(sg, 1), 0); log = np.where((log == 0) & hab, n2, log)
    # 4. habitants : ceux de chaque carreau INSEE, partagés entre ses bâtiments selon les logements (à défaut, le volume des habitations)
    k = carreaux(); t = Transformer.from_crs(2154, 3035, always_xy=True); xy = shapely.get_coordinates(C); ex, ny = t.transform(xy[:, 0], xy[:, 1])
    cle = pd.Series(list(zip((ny // CEL * CEL).astype(int), (ex // CEL * CEL).astype(int)))); ix = {q: i for i, q in enumerate(zip(k.N, k.E))}; car = cle.map(ix).fillna(-1).astype(int).values
    habt = np.zeros(n); pd_ = [log, vol * np.isin(usage, (1, 2)), vol * hab, vol]; fait = np.zeros(len(k), bool)
    for w in pd_:
        ok = (car >= 0) & (w > 0); s = np.bincount(car[ok], w[ok], len(k)); q = ok & ~fait[np.maximum(car, 0)]; habt[q] = k.ind.values[car[q]] * w[q] / s[car[q]]; fait |= s > 0
    print("  habitants des carreaux de la carte : %d, placés dans un bâtiment : %d" % (k.ind.sum(), habt.sum()), flush=True)
    # 5. IRIS
    a = np.asarray(Image.open(D + "iris.png")); a = a[..., 0].astype(int) | a[..., 1].astype(int) << 8; ii = np.clip(((Y1 - xy[:, 1]) / R).astype(int), 0, H - 1); jj = np.clip(((xy[:, 0] - X0) / R).astype(int), 0, W - 1); iris = a[ii, jj]
    # 6. calage sur le recensement 2023 : les carreaux INSEE (2021) ne comptent que les ménages fiscaux ordinaires, sans les résidences d'étudiants ni les foyers.
    # Hors de la métropole, les IRIS sont coupés par le bord de la carte : on garde les carreaux tels quels. Ailleurs,
    # ils disent où l'on habite dans l'IRIS, le recensement dit combien.
    brut = habt.copy(); N = json.load(open(D + "iris_noms.json")); m = len(N) + 1; rp = np.array([0] + [sum(g) if g and o["v"] in COM else 0 for o, g in zip(N, recensement(N))]); fait = np.zeros(m, bool)
    for w in [brut, *pd_]:
        s = np.bincount(iris, w, m); q = (s > 0) & ~fait & (rp > 0) & ((s > .3 * rp) if w is brut else True); habt = np.where(q[iris], w * (rp / np.maximum(s, 1e-9))[iris], habt); fait |= q
    s = np.bincount(iris, brut, m)[1:]; f = rp[1:][s > 200] / s[s > 200]; print("  calage sur le recensement : facteur médian %.2f, de %.2f à %.2f pour 90 %% des IRIS" % (np.median(f), *np.quantile(f, [.05, .95])), "· IRIS sans carreau suffisant :", int((~(np.bincount(iris, brut, m) > .3 * rp) & (rp > 0)).sum()))
    parts = [usage.astype("u1"), np.where(an, np.clip(an - 1770, 1, 255), 0).astype("u1"), e.astype("u1"), ch.astype("u1"), np.minimum(np.round(log * 10), 65535).astype("<u2"), np.minimum(np.round(habt * 10), 65535).astype("<u2"), iris.astype("<u2")]
    open(D + "batiments.bin", "wb").write(struct.pack("<II", 0x3142554A, n) + b"".join(p.tobytes() for p in sorted(parts, key=lambda p: -p.dtype.itemsize)))
    print(" ", tol("batiments.bin"), "usages", np.bincount(usage).tolist(), "DPE", np.bincount(e).tolist(), "chauffage", np.bincount(ch).tolist(), "année connue %.0f %%" % (100 * (an > 0).mean()), "logements", int(log.sum()))
    # ce que l'étape « iris » reprend
    np.savez_compressed("data/jumeau/bati.npz", iris=iris, hab=brut, log=log, car=car, usage=usage, an=an, dpe=e, ch=ch); k.to_pickle("data/jumeau/carreaux.pkl")


def toits():
    P, hh = lit_bati(); n = len(P); G = np.array([shapely.Polygon(p) for p in P]); G = np.where(shapely.is_valid(G), G, shapely.buffer(G, 0)); C = shapely.point_on_surface(G); usage = lit_attributs()["usage"]
    ug, mat, mont = [], [], []
    for f in json.load(open("data/nm/batiments.geojson"))["features"]:
        if not f["geometry"]: continue
        q = f["properties"]; a, b = q["altitude_minimale_toit"], q["altitude_maximale_toit"]; r = b - a if a and b else 0
        for g in f["geometry"]["coordinates"]: ug.append(shapely.Polygon([p[:2] for p in g[0]])); mat.append(int((q["materiaux_de_la_toiture"] or "0")[0])); mont.append(r)
    i, j = STRtree(ug).query(C, predicate="within"); l = np.full(n, -1); l[i] = j; mat, mont = np.array(mat + [0])[l], np.array(mont + [0.])[l]; aire = shapely.area(G)
    pente = (hh < 26) & (((aire < 900) & (hh < 16) & (np.isin(mat, (1, 2)) | (usage == 1) | ((usage == 2) & np.isin(mat, (3, 9))))) | ((usage == 8) & (aire < 6000)))
    pente &= ~((mat == 4) | ((mont > 0) & (mont < .5)) | ((aire < 45) & (mat == 0)))
    o = np.asarray(Image.open(ORTHO())); h, w = o.shape[:2]; ids = rf.rasterize([(g, k + 1) for k, g in enumerate(G)], out_shape=(h, w), transform=from_origin(X0, Y1, 4, 4), fill=0, dtype="int32").ravel()
    nb = np.bincount(ids, minlength=n + 1)[1:]; xy = shapely.get_coordinates(C); pi = np.clip(((Y1 - xy[:, 1]) / 4).astype(int), 0, h - 1), np.clip(((xy[:, 0] - X0) / 4).astype(int), 0, w - 1)
    c = np.stack([np.where(nb > 0, np.bincount(ids, o[..., k].ravel(), n + 1)[1:] / np.maximum(nb, 1), o[pi[0], pi[1], k]) for k in range(3)], 1)
    a = np.column_stack([np.minimum(mat, 7) | pente * 8, np.clip(np.round(mont * 10), 0, 255), np.round(c)]).astype("u1"); open(D + "toits.bin", "wb").write(struct.pack("<II", 0x3154524A, n) + a.T.tobytes())
    print(" ", tol("toits.bin"), "toits en pente : %.0f %%" % (100 * pente.mean()), "· faîte connu pour %.0f %% d'entre eux" % (100 * (mont[pente] > 0).mean()), "· matériaux", np.bincount(mat, minlength=10).tolist())


def ponts():
    out = []
    def ajoute(t, large, p, z):
        for l in shapely.get_parts(shapely.LineString(np.column_stack([p, z])).simplify(.5)):
            q = shapely.get_coordinates(l, include_z=True)
            if len(q) > 1 and np.abs(q[:, 2]).max() < 200: out.append([t, large, *[int(v) for v in np.round((q - (X0, Y0, 0)) * (2, 2, 10)).ravel()]])
    larg = {5: 11, 4: 9, 3: 7.5, 2: 6, 1: 3}
    for f in feats("ponts.geojson"):
        q = f["properties"]; i = q["importance"]; c = 1 if q["nature"] in ("Sentier", "Chemin", "Route empierrée", "Escalier") else 5 if i == "1" else 4 if i in "23" else 3 if i == "4" else 2; p = np.array(f["geometry"]["coordinates"])
        if q["etat_de_l_objet"] == "En service": ajoute(c, max(round((q["largeur_de_chaussee"] or larg[c]) + 1.6, 1), 3), p[:, :2], p[:, 2])
    for f in feats("voie_ferree.geojson"):
        q = f["properties"]
        if str(q["position_par_rapport_au_sol"]) in ("1", "2", "3") and q["etat_de_l_objet"] == "En service": p = np.array(f["geometry"]["coordinates"]); ajoute(6 if q["nature"] == "Tramway" else 7, 5 if (q["nombre_de_voies"] or 1) < 2 else 9, p[:, :2], p[:, 2])
    N = {"Clocher": 1, "Minaret": 1, "Cheminée": 2, "Eolienne": 3, "Antenne": 4, "Autre construction élevée": 4}; haut = []
    for f in feats("ouvrages.geojson"):
        k = N.get(f["properties"]["nature"]); x, y, *z = f["geometry"]["coordinates"]; h = f["properties"]["hauteur"]
        if k and X0 < x < X1 and Y0 < y < Y1 and (h or k == 1): haut.append([k, round(x), round(y), round(h or 0, 1)])
    for f in feats("pylones.geojson"):
        x, y, *_ = f["geometry"]["coordinates"]
        if X0 < x < X1 and Y0 < y < Y1: haut.append([5, round(x), round(y), round(f["properties"].get("hauteur") or 30, 1)])
    ecrit("ponts.json", {"p": out, "h": haut}); print("  ", len(out), "tabliers ·", dict(collections.Counter(h[0] for h in haut)))


TRANCHES = ["Y_LT15", "Y15T24", "Y25T39", "Y40T54", "Y55T64", "Y65T79", "Y_GE80"]


def recensement(N):
    """Population 2023 par tranche d'âge de chaque IRIS ; pour une commune d'un seul IRIS, la donnée est publiée au niveau communal."""
    z = zipfile.ZipFile(B + "rp_POPULATION_PRINC.zip"); p = pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith("data.csv"))), sep=";", dtype=str, usecols=["GEO", "GEO_OBJECT", "SEX", "AGE", "IMMI", "NATIONALITY_TYPE", "HAR", "RP_MEASURE", "OBS_VALUE"])
    p = p[p.GEO.str.startswith(("44", "49")) & p.GEO_OBJECT.isin(["IRIS", "COM"]) & (p.SEX == "_T") & (p.IMMI == "_T") & (p.NATIONALITY_TYPE == "_T") & (p.HAR == "_T") & (p.RP_MEASURE == "POP") & p.AGE.isin(TRANCHES)]
    t = p.assign(v=p.OBS_VALUE.astype(float)).pivot_table(index="GEO", columns="AGE", values="v")[TRANCHES].fillna(0)
    lire = lambda c: t.loc[c].tolist() if c in t.index else None
    return [lire(o["c"]) or (lire(o["v"]) if o["c"].endswith("0000") else None) for o in N]


def lit_attributs():
    b = open(D + "batiments.bin", "rb").read(); m, n = struct.unpack("<II", b[:8]); assert m == 0x3142554A; o = 8; d = {}
    for nom, t in (("log", "<u2"), ("hab", "<u2"), ("iris", "<u2"), ("usage", "u1"), ("an", "u1"), ("dpe", "u1"), ("ch", "u1")):
        d[nom] = np.frombuffer(b, t, n, o); o += n * np.dtype(t).itemsize
    d["log"], d["hab"] = d["log"] / 10, d["hab"] / 10
    return d


# ------------------------------------------------------------------ IRIS
def iris():
    N = json.load(open(D + "iris_noms.json")); ix = {f["c"]: i for i, f in enumerate(N)}; z = np.load("data/jumeau/bati.npz"); k = pd.read_pickle("data/jumeau/carreaux.pkl"); m = len(N) + 1
    out = [dict(f) for f in N]
    for o, g in zip(out, recensement(N)):
        if g: o["ages"] = [round(v) for v in g]; o["pop"] = round(sum(g)); o["j"] = round(g[0]); o["a"] = round(g[5] + g[6])
    # revenus : chaque carreau est partagé entre les IRIS comme ses habitants
    ok = z["car"] >= 0; h = z["hab"]; pi = h / np.maximum(k.ind.values[np.maximum(z["car"], 0)], 1e-9) * ok
    s = lambda v: np.bincount(z["iris"], pi * v[np.maximum(z["car"], 0)], m)
    ind, snv, men, pauv, est = s(k.ind.values), s(k.ind_snv.values), s(k.men.values), s(k.men_pauv.values), s(k.ind.values * k.i_est_200.values)
    lg = np.bincount(z["iris"], z["log"], m)
    for i, o in enumerate(out):
        i += 1; o["log"] = round(lg[i])
        if ind[i] > 100: o["rev"] = round(snv[i] / ind[i], -1); o["pauv"] = round(100 * pauv[i] / men[i], 1); o["est"] = round(100 * est[i] / ind[i])
        q = z["iris"] == i; e = np.bincount(z["dpe"][q], minlength=8)[1:]
        if e.sum() >= 20: o["dpe"] = e.tolist(); o["fg"] = round(100 * (e[5] + e[6]) / e.sum(), 1)
        a = z["an"][q & np.isin(z["usage"], (1, 2)) & (z["an"] > 0)]
        if len(a) >= 20: o["an"] = int(np.median(a))
    # énergie
    e = pd.DataFrame(json.load(open(B + "energie.json"))); e = e[e.code_iris.isin(ix)]; e["f"] = np.where(e.filiere == "Gaz", "g", "e"); e["r"] = e.code_grand_secteur == "RESIDENTIEL"; an = sorted(e.annee.unique())
    for (c, f), g in e.groupby(["code_iris", "f"]):
        o = out[ix[c]]; r = g[g.r].groupby("annee")[["conso_totale_mwh", "nb_sites"]].sum(); t = g.groupby("annee").conso_totale_mwh.sum()
        o[f + "r"] = [round(float(r.conso_totale_mwh.get(a, 0))) or None for a in an]; o[f + "t"] = [round(float(t.get(a, 0))) or None for a in an]; o[f + "s"] = [int(r.nb_sites.get(a, 0) or 0) or None for a in an]
    # ventes 2023-2025 : une vente = une mutation d'un seul logement ; médiane au-delà de 5
    v = pd.concat([pd.read_csv(B + f"dvf/{a}_{c}.csv", dtype={"code_commune": str}, low_memory=False) for a in (2023, 2024, 2025) for c in COM]); v = v[v.nature_mutation == "Vente"]
    l = v[v.type_local.isin(["Maison", "Appartement"])]; nb = l.groupby("id_mutation").size(); l = l[l.id_mutation.isin(nb[nb == 1].index) & (l.surface_reelle_bati >= 9)].dropna(subset=["valeur_fonciere", "longitude", "latitude"])
    autres = v[v.type_local == "Local industriel. commercial ou assimilé"].id_mutation; l = l[~l.id_mutation.isin(autres)]; l["pm"] = l.valeur_fonciere / l.surface_reelle_bati; l = l[l.pm.between(500, 15000)]
    x, y = L93.transform(l.longitude.values, l.latitude.values); a = np.asarray(Image.open(D + "iris.png")); a = a[..., 0].astype(int) | a[..., 1].astype(int) << 8; q = (x > X0) & (x < X1) & (y > Y0) & (y < Y1); l = l[q]; l["i"] = a[((Y1 - y[q]) / R).astype(int), ((x[q] - X0) / R).astype(int)]
    for (i, t), g in l.groupby(["i", "type_local"]):
        if i and len(g) >= 5: o = out[i - 1]; o["pa" if t == "Appartement" else "pm"] = int(round(g.pm.median(), -1)); o["na" if t == "Appartement" else "nm"] = len(g)
    # chaleur urbaine (CSTB) : grands quartiers, reconnus par les 7 premiers chiffres de l'IRIS
    c = sqlite3.connect("data/jumeau/ext/indicateurs_icu/indicateurs_icu.gpkg"); I = {r[0]: r[1:] for r in c.execute("select code_giris, iuhi, veg_den, hvi from indicateurs_icu where code_giris like '44%'")}
    c = sqlite3.connect("data/jumeau/ext/veg_progressive_mitigation/veg_progressive_mitigation.gpkg"); pas = range(5, 95, 5); nomc = [r[1] for r in c.execute("pragma table_info(veg_progressive_mitigation)")]; pas = [p for p in pas if f"delta_temp_{p}" in nomc]; V = {}
    for r in c.execute("select code_giris, veg_area, veg_density, " + ",".join(f"add_veg_m2_{p}, delta_temp_{p}" for p in pas) + " from veg_progressive_mitigation where code_giris like '44%'"):
        q = [(r[3 + 2 * i], r[4 + 2 * i]) for i in range(len(pas)) if r[3 + 2 * i] and r[4 + 2 * i]]; V[r[0]] = {"aire": round(r[1] / r[2]) if r[2] else None, "c": [[round(a), round(t, 2)] for a, t in q]}
    icu = {g: {"t": round(I[g][0], 2), "veg": round(100 * I[g][1], 1), "vul": I[g][2], **V.get(g, {})} for g in I if any(o["c"][:7] == g for o in out)}
    for o in out:
        if o["c"][:7] in icu: o["icu"] = icu[o["c"][:7]]["t"]
    print("  secteurs de chaleur :", len(icu), "· IRIS avec recensement :", sum("pop" in o for o in out), "· revenus :", sum("rev" in o for o in out), "· prix :", sum("pa" in o or "pm" in o for o in out), "· énergie :", sum("er" in o for o in out))
    ecrit("iris.json", {"annees": [int(a) for a in an], "nm": sorted(COM), "iris": out, "icu": icu})


# ------------------------------------------------------------------ points
# types de la base permanente des équipements (INSEE) retenus : code, catégorie de la page, nom affiché quand l'INSEE n'en donne pas
BPE = {"C107": "ecole", "C108": "ecole", "C109": "ecole", "C201": "college", "C301": "lycee", "C302": "lycee", "C303": "lycee",
       "D101": "hopital", "D102": "hopital", "D103": "hopital", "D104": "hopital", "D106": "hopital", "D107": "hopital", "D108": "sante", "D113": "sante", "D307": "pharmacie", "D401": "agees", "D502": "creche",
       "A101": "secours", "A104": "secours", "A129": "mairie", "A206": "poste", "A207": "poste", "B104": "marche", "B105": "marche", "F101": "sport", "F121": "sport", "F303": "culture", "F305": "culture", "F307": "culture", "F312": "culture", "F315": "culture", "E107": "gare", "E108": "gare", "E109": "gare"}
CAT = ["ecole", "college", "lycee", "creche", "hopital", "sante", "pharmacie", "agees", "secours", "mairie", "poste", "marche", "sport", "culture", "gare", "icpe", "seveso", "frais", "piezo"]


def points():
    a = np.asarray(Image.open(D + "iris.png")); a = a[..., 0].astype(int) | a[..., 1].astype(int) << 8; F = []
    def ajoute(cat, x, y, nom, info=None):
        if not (X0 < x < X1 and Y0 < y < Y1): return
        F.append([CAT.index(cat), round(x), round(y), nom or "", int(a[int((Y1 - y) / R), int((x - X0) / R)])] + ([info] if info else []))
    noms = {}
    with zipfile.ZipFile(B + "bpe.zip").open("BPE25.csv") as f:
        d = pd.concat([c[(c.EPCI == "244400404")] for c in pd.read_csv(f, sep=";", dtype=str, usecols=["NOMRS", "TYPEQU", "LAMBERT_X", "LAMBERT_Y", "EPCI", "LIBCOM", "CAPACITE_D_ACCUEIL"], chunksize=500000)])
    print("  équipements de la métropole :", len(d), "· types retenus :", {k: int(n) for k, n in d[d.TYPEQU.isin(BPE)].TYPEQU.value_counts().items()})
    d = d[d.TYPEQU.isin(BPE)].dropna(subset=["LAMBERT_X"]).drop_duplicates(["TYPEQU", "NOMRS", "LAMBERT_X", "LAMBERT_Y"])
    vu = set()
    for r in d.itertuples():
        x, y = float(r.LAMBERT_X), float(r.LAMBERT_Y); c = BPE[r.TYPEQU]
        if (c, round(x), round(y), r.NOMRS) in vu: continue     # un hôpital compte une ligne par service
        vu.add((c, round(x), round(y), r.NOMRS)); ajoute(c, x, y, "" if r.NOMRS != r.NOMRS else r.NOMRS.title() if r.NOMRS.isupper() else r.NOMRS)
    for i in json.load(open(B + "icpe.json")):
        if i["regime"] not in ("Autorisation", "Enregistrement") or not i["longitude"] or i["etatActivite"] == "En fin d'exploitation": continue
        x, y = L93.transform(i["longitude"], i["latitude"]); s = i["statutSeveso"] or ""
        elevage = i["bovins"] or i["porcs"] or i["volailles"]     # une exploitation agricole porte souvent le nom d'une personne : il n'est pas repris
        ajoute("seveso" if s.startswith("Seveso") else "icpe", x, y, "Élevage" if elevage else "Site classé" if nom_de_personne(i["raisonSociale"]) else i["raisonSociale"], {"r": i["regime"], **({"s": s} if s.startswith("Seveso") else {})})
    for f in feats("fraicheur.geojson"): ajoute("frais", *L93.transform(*f["geometry"]["coordinates"]), f["properties"]["nom_ifu"], {"t": f["properties"]["type_ifu"], "h": f["properties"]["horaire_ifu"]})
    import requests
    try: s = requests.get("https://hubeau.eaufrance.fr/api/v1/niveaux_nappes/stations", params=dict(bbox=",".join("%.4f" % v for v in (*Transformer.from_crs(2154, 4326, always_xy=True).transform(X0, Y0), *Transformer.from_crs(2154, 4326, always_xy=True).transform(X1, Y1))), size=500), timeout=60).json()["data"]
    except (requests.RequestException, ValueError, KeyError) as e:             # Hub'Eau s'arrête parfois : les points de la fois d'avant sont gardés
        s = []; print("   Hub'Eau ne répond pas (%s) : piézomètres repris du fichier existant" % type(e).__name__); v = json.load(open(D + "points.json")) if os.path.exists(D + "points.json") else {"p": [], "cat": CAT}; F += [q for q in v["p"] if v["cat"][q[0]] == "piezo"]
    for p in s:
        if (p["date_fin_mesure"] or "") < "2025": continue
        ajoute("piezo", *L93.transform(p["x"], p["y"]), p["nom_commune"], {"b": p["code_bss"], "z": p["altitude_station"], "d": p["date_debut_mesure"], "p": p["profondeur_investigation"]})
    S = []
    for n, t in (("znieff1", "ZNIEFF de type 1"), ("sic", "Natura 2000 (habitats)"), ("zps", "Natura 2000 (oiseaux)")):
        for f in feats(n + ".geojson"):
            g = geom(f).intersection(DOM)
            if g.area > 1000: p = g.representative_point(); S.append([round(p.x), round(p.y), f["properties"]["nom_site"].capitalize() if f["properties"]["nom_site"].isupper() else f["properties"]["nom_site"], t, f["properties"]["url_fiche"]])
    ecrit("points.json", {"cat": CAT, "p": F, "sites": S}); print("  ", dict(collections.Counter(CAT[f[0]] for f in F)))


# ------------------------------------------------------------------ arbres
HAUT = {"0-5 m": 3.5, "6-10 m": 8, "11-15 m": 13, "16-20 m": 18, "21-30 m": 25, "31-40 m": 34}


def arbres():
    A = json.load(open(B + "arbres.json")); d = pd.DataFrame([{**{k: a[k] for k in ("lib_genre", "lib_espece", "lib_hauteur_totale", "diametre", "diametre_estime_couronne", "annee_plantation")}, "lon": a["geo_point_2d"]["lon"], "lat": a["geo_point_2d"]["lat"]} for a in A])
    x, y = L93.transform(d.lon.values, d.lat.values); h = d.lib_hauteur_totale.map(HAUT); est = h.isna()
    # hauteur absente : celle des arbres du même genre et du même âge ; à défaut du même genre, puis de tous
    an = pd.to_numeric(d.annee_plantation, errors="coerce"); an = an.where(an.between(1500, 2027)); dec = (an // 10).fillna(0)
    for g in ([d.lib_genre, dec], [d.lib_genre]): h = h.fillna(h.groupby(g).transform("median"))
    h = h.fillna(h.median()); cr = pd.to_numeric(d.diametre_estime_couronne, errors="coerce").where(lambda s: s.between(.5, 40)); crest = cr.isna(); cr = cr.fillna((h * .5).clip(1.5, 14))
    esp = (d.lib_genre.fillna("Inconnu") + " " + d.lib_espece.fillna("").replace("sp.", "")).str.strip(); cod, noms = pd.factorize(esp, sort=True)
    q = (x > X0) & (x < X1) & (y > Y0) & (y < Y1); print("  arbres hors du cadre :", int((~q).sum()), "· hauteur estimée :", int(est.sum()), "· couronne estimée :", int(crest.sum()), "·", len(noms), "espèces")
    o = np.lexsort((x // 480, y // 480)); o = o[q[o]]; n = len(o)
    P = [np.round((x[o] - X0) * 1.5).astype("<u2"), np.round((y[o] - Y0) * 2).astype("<u2"), cod[o].astype("<u2"), np.nan_to_num(an.values[o]).astype("<u2"), np.round(h.values[o] * 4).astype("u1"), np.round(cr.values[o] * 4).clip(1, 255).astype("u1"), (est.values[o] * 1 + crest.values[o] * 2).astype("u1")]
    open(D + "arbres.bin", "wb").write(struct.pack("<II", 0x3152414A, n) + b"".join(p.tobytes() for p in P)); ecrit("especes.json", list(noms)); print(" ", tol("arbres.bin"), n, "arbres")
    c = np.load("data/nm/cosia_4m.npy") == 4; a = c.reshape(c.shape[0] // 3, 3, c.shape[1] // 3, 3).mean((1, 3)); image("boisement.png", np.round(a * 9).astype("u1"))


# ------------------------------------------------------------------ rues et transports
def routes():
    """Routes de la BD TOPO : (classe, sens, niveau, points). Classe 5 = voie rapide … 2 = rue ordinaire, 1 = chemin."""
    for f in feats("routes.geojson"):
        q = f["properties"]; n, i = q["nature"], q["importance"]
        if q["etat_de_l_objet"] != "En service" or n in ("Bac ou liaison maritime", "Escalier"): continue
        c = 1 if n in ("Sentier", "Chemin", "Route empierrée") else 5 if n in ("Type autoroutier",) or i == "1" else 4 if i in ("2", "3") else 3 if i == "4" or n == "Bretelle" else 2
        p = np.array(f["geometry"]["coordinates"]); s = q["sens_de_circulation"]; yield c, s in ("Sens direct", "Sens inverse"), str(q["position_par_rapport_au_sol"]), p[::-1] if s == "Sens inverse" else p


def rues():
    out = []; rm = np.zeros((960, 1440)); n = 0; km = collections.Counter()
    L = [(c | (8 if h.startswith("-") else 16 if h in ("1", "2", "3") else 0), p) for c, _, h, p in routes()]
    for f in feats("voie_ferree.geojson"):
        if f["properties"]["nature"] == "Sans objet" or f["properties"]["etat_de_l_objet"] != "En service": continue
        s = str(f["properties"]["position_par_rapport_au_sol"]); L.append(((6 if f["properties"]["nature"] == "Tramway" else 7) | (8 if s.startswith("-") else 16 if s not in ("0", "None") else 0), shapely.get_coordinates(shape(f["geometry"]))))
    for c, p in L:
        s = shapely.LineString(p)
        if 1 < c & 7 < 6 and not c & 8:                         # longueur de rue de chaque case de la grille de crue
            d = np.arange(2.5, s.length, 5); q = shapely.get_coordinates(shapely.line_interpolate_point(s, d)); i = ((Y1 - q[:, 1]) / 30).astype(int); j = ((q[:, 0] - X0) / 30).astype(int); m = (i >= 0) & (i < 960) & (j >= 0) & (j < 1440); np.add.at(rm, (i[m], j[m]), 5); km[c & 7] += s.length / 1000
        s = s.intersection(DOM).simplify(1.0)
        for g in getattr(s, "geoms", [s]):
            if g.geom_type != "LineString" or g.is_empty: continue
            q = np.round((shapely.get_coordinates(g) - (X0, Y0)) * (1.5, 2)).astype(int); a = [c, 0]; pr = q[0]; b = struct.pack("<HH", *np.clip(q[0], 0, 65535)); k = 1
            for t in q[1:]:
                dx, dy = t - pr; pas = max(1, math.ceil(max(abs(dx), abs(dy)) / 127))
                for u in range(1, pas + 1):
                    v = pr + np.round((t - pr) * u / pas).astype(int) if u < pas else t; w = v - (pr if u == 1 else av); b += struct.pack("bb", *w); av = v; k += 1
                pr = t
                if k > 240: out.append(struct.pack("BB", c, k) + b); b = struct.pack("<HH", *np.clip(t, 0, 65535)); k = 1
            if k > 1: out.append(struct.pack("BB", c, k) + b)
    open(D + "rues.bin", "wb").write(struct.pack("<II", 0x3155524A, len(out)) + b"".join(out)); print(" ", tol("rues.bin"), len(out), "tracés ·", {k: round(v) for k, v in km.items()}, "km")
    image("rues_m.png", np.clip(np.round(rm / 2), 0, 255).astype("u1")); print("  rues :", round(rm.sum() / 1000), "km")


def transport():
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree
    z = zipfile.ZipFile(B + "gtfs.zip"); lit = lambda n, **k: pd.read_csv(z.open(n + ".txt"), dtype=str, **k)
    st, ro, tr = lit("stops"), lit("routes"), lit("trips", usecols=["route_id", "trip_id", "shape_id"]); rep = tr.drop_duplicates("shape_id")
    nb = tr.groupby("shape_id").size(); garde = set(rep.trip_id); q = []
    for c in lit("stop_times", usecols=["trip_id", "stop_id", "stop_sequence"], chunksize=1000000): q.append(c[c.trip_id.isin(garde)])      # tous les trajets d'un même tracé ont les mêmes arrêts
    t = pd.concat(q); t["stop_sequence"] = t.stop_sequence.astype(int); t = t.sort_values(["trip_id", "stop_sequence"]); t = t.merge(rep[["trip_id", "route_id"]], on="trip_id").merge(ro[["route_id", "route_type"]], on="route_id")
    sx, sy = L93.transform(st.stop_lon.astype(float).values, st.stop_lat.astype(float).values); st["x"], st["y"] = sx, sy; S = st.set_index("stop_id")
    s2 = t.groupby("trip_id").stop_id.shift(-1); pr = pd.DataFrame({"a": t.stop_id, "b": s2, "m": t.route_type}).dropna(); pr = pr[pr.a != pr.b].drop_duplicates(["a", "b"]); print("  paires d'arrêts :", len(pr), pr.m.value_counts().to_dict(), flush=True)
    def graphe(lignes):                                         # lignes : (points, sens) ; sens 0 = deux sens, 1 = sens du tracé
        ids = {}; pts = []; I, J, V = [], [], []
        def nd(p):
            k = (round(p[0], 1), round(p[1], 1))
            if k not in ids: ids[k] = len(pts); pts.append(p)
            return ids[k]
        for p, sens, poids in lignes:
            for a, b in zip(p[:-1], p[1:]):
                i, j = nd(a), nd(b); d = max(math.dist(a, b), .01) * poids; I.append(i); J.append(j); V.append(d); I.append(j); J.append(i); V.append(d * (4 if sens else 1))
        n = len(pts); G = csr_matrix((V, (I, J)), shape=(n, n)); return np.array(pts), G
    fer = [f for f in feats("voie_ferree.geojson") if f["properties"]["nature"] == "Tramway"]; tram = graphe([(shapely.get_coordinates(shapely.segmentize(shape(f["geometry"]), 25)).tolist(), 0, 1) for f in fer])
    P = {1: 3, 2: 1.3, 3: 1.1, 4: 1, 5: 1}; route = graphe([(shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 25)).tolist(), sens, P[c]) for c, sens, _, p in routes()])
    Q = {}; mauvais = 0
    for modes, (pts, G) in ((("0",), tram), (("3", "11"), route)):
        A = cKDTree(pts); q = pr[pr.m.isin(modes)]; ua = {s: A.query((S.x[s], S.y[s])) for s in set(q.a) | set(q.b)}; dep = collections.defaultdict(list)
        for a, b in zip(q.a, q.b): dep[ua[a][1]].append((a, b))
        src = list(dep)
        for o in range(0, len(src), 200):
            lot = src[o:o + 200]; d, pre = dijkstra(G, indices=lot, return_predecessors=True, limit=9000)
            for l, s in enumerate(lot):
                for a, b in dep[s]:
                    e = ua[b][1]; vol = math.dist((S.x[a], S.y[a]), (S.x[b], S.y[b])); ch = []
                    if np.isfinite(d[l, e]) and ua[a][0] < 60 and ua[b][0] < 60:
                        k = e
                        while k != s and k >= 0: ch.append(k); k = pre[l, k]
                        ch.append(s); c = pts[ch[::-1]]; lg = np.hypot(*np.diff(c, axis=0).T).sum()
                        if lg > 2.5 * vol + 300: ch = []
                    if len(ch) < 2: c = np.array([(S.x[a], S.y[a]), (S.x[b], S.y[b])]); mauvais += 1
                    Q[a, b] = shapely.get_coordinates(shapely.simplify(shapely.LineString(c), 2))
    for a, b, m in pr.itertuples(index=False):
        if (a, b) not in Q: Q[a, b] = np.array([(S.x[a], S.y[a]), (S.x[b], S.y[b])])
    used = sorted({s for k in Q for s in k}); ix = {s: i for i, s in enumerate(used)}; ct = lambda s: s.replace("FR_NAOLIB:Quay:", "")
    lig = collections.defaultdict(set)
    for a, r in zip(t.stop_id, t.route_id): lig[a].add(r)
    R_ = {r.route_id: i for i, r in enumerate(ro.itertuples())}
    def enc(p):
        q = np.round((p - (X0, Y0)) / 2).astype(int); return [int(v) for v in np.concatenate([q[:1], np.diff(q, axis=0)]).ravel()]
    ecrit("transport.json", {"lignes": [[r.route_id.replace("FR_NAOLIB:Line:", ""), r.route_short_name, r.route_long_name, "#" + (r.route_color if r.route_color == r.route_color else "888888"), int(r.route_type)] for r in ro.itertuples()],
                             "arrets": [[ct(s), S.stop_name[s], round(S.x[s]), round(S.y[s]), sorted(R_[r] for r in lig[s])] for s in used],
                             "traces": [[ix[a], ix[b], *enc(p)] for (a, b), p in Q.items()], "valide": z.read("calendar.txt").decode().split("\n")[1].split(",")[-1].strip()})
    print("  lignes", len(ro), "· arrêts", len(used), "· tracés droits faute de chemin :", mauvais, "sur", len(Q))


# ------------------------------------------------------------------ vérifications
def verifier():
    ok = True
    def dit(nom, v, cond):
        nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    I = json.load(open(D + "iris.json")); A = lit_attributs(); N = I["iris"]; nb = struct.unpack("<I", open(SITE + "bati.bin", "rb").read(4))[0]
    dit("un attribut par bâtiment", (len(A["hab"]), nb), len(A["hab"]) == nb)
    cc = np.array([0] + [int(o["v"]) for o in N])[A["iris"]]; hab = {c: A["hab"][cc == int(c)].sum() for c in COM}; rp = collections.Counter()
    for o in N: rp[o["v"]] += o.get("pop", 0)
    ec = {COM[c]: float(round(100 * (hab[c] / rp[c] - 1), 1)) for c in COM if rp[c]}
    dit("habitants placés face au recensement 2023, métropole", (round(sum(hab.values())), sum(rp[c] for c in COM)), abs(sum(hab.values()) / sum(rp[c] for c in COM) - 1) < .005)
    dit("écart par commune (%)", ec, max(map(abs, ec.values())) < 1 and len(ec) == 24)
    b = open(D + "arbres.bin", "rb").read(8); dit("arbres", struct.unpack("<II", b)[1], struct.unpack("<II", b)[1] >= 124583 - 5)
    dit("bâtiments d'habitation avec une année", "%.0f %%" % (100 * (A["an"][np.isin(A["usage"], (1, 2))] > 0).mean()), (A["an"][np.isin(A["usage"], (1, 2))] > 0).mean() > .8)
    dit("bâtiments dans un IRIS", "%.1f %%" % (100 * (A["iris"] > 0).mean()), (A["iris"] > 0).mean() > .97)
    for f in sorted(os.listdir(D)):
        s = os.path.getsize(D + f)
        if s > 3e6: dit("poids de " + f, "%.1f Mo" % (s / 1e6), s <= 3.2e6)
        if f.endswith(".png"): im = Image.open(D + f); dit("cadre de " + f, im.size, im.size in ((W, H), (1440, 960)))
    p = json.load(open(D + "points.json")); dit("points", len(p["p"]), len(p["p"]) > 1000)
    cles = set(re.findall(r'"(\w+)":', json.dumps(I) + json.dumps(p))); dit("champs publiés, sans propriétaire", sorted(cles), not any(re.search("propri|siren|siret", k) for k in cles))
    print("tout est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


def photo():
    o = Image.open(ORTHO()); print("  photo", o.size)
    o.resize((W, H), Image.LANCZOS).save(D + "photo.jpg", quality=84, optimize=True); print(" ", tol("photo.jpg"))


ETAPES = [("surfaces", surfaces), ("photo", photo), ("bati", bati), ("toits", toits), ("ponts", ponts), ("iris", iris), ("points", points), ("arbres", arbres), ("transport", transport), ("rues", rues)]
if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if "verifier" in sys.argv: sys.exit(verifier())
    for nom, f in ETAPES:
        if len(sys.argv) < 2 or nom in sys.argv[1:]: print(nom, flush=True); f()
