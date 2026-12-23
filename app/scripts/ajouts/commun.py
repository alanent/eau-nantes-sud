"""Ce que les chantiers d'ajouts partagent : le repère de la page, le sol, le LiDAR hors sol, les emprises des bâtiments, OpenStreetMap, l'écriture du fichier lu par la page.
Un chantier commence par :    import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
Repère de la page : x vers l'est, y vers le nord, en mètres depuis O (Lambert 93) ; altitudes en mètres NGF. Voir LISEZMOI.md."""
import json, os, sys
import numpy as np
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D
O = np.array([354500., 6688350.]); BRUT = "data/jumeau/brut/mobilier/"; W = "data/jumeau/objets/"; SORTIE = "app/site/jumeau/couches/ajouts/"
LIVRES = [n for n in CADRES if n != "essai" and os.path.isdir("app/site/jumeau/tuiles/" + n) and os.path.exists(f"{W}{n}.npz")]      # les carrés de 500 m en ligne
_c = {}


def xy(lon, lat):
    """Longitude et latitude (nombres ou tableaux) vers le repère de la page."""
    if "tr" not in _c: from pyproj import Transformer; _c["tr"] = Transformer.from_crs(4326, 2154, always_xy=True)
    x, y = _c["tr"].transform(lon, lat); return x - O[0], y - O[1]


def carre(x, y):
    """Le carré livré qui contient ce point, ou None : rien ne se dessine hors des carrés livrés."""
    return next((n for n in LIVRES if CADRES[n][0] <= x + O[0] < CADRES[n][2] and CADRES[n][1] <= y + O[1] < CADRES[n][3]), None)


def _lit(nom, x, y):
    import rasterio
    if nom not in _c: _c[nom] = rasterio.open(D + nom)
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); v = np.array([q[0] for q in _c[nom].sample(np.c_[x + O[0], y + O[1]])], float); return v


def sol(x, y):
    """Altitude du sol (MNT du LiDAR, en m NGF) en un point ou en un tableau de points ; toujours un tableau."""
    return _lit("MNT_nantes.tif", x, y)


def dessus(x, y):
    """Altitude du dessus de tout (MNS du LiDAR : toits, arbres, ponts)."""
    return _lit("MNS_nantes.tif", x, y)


def osm(nom="osm_ajouts.json", **tags):
    """Les éléments d'un relevé OpenStreetMap de data/jumeau/brut/mobilier/ ; osm(amenity="toilets") ne garde que ceux qui portent ces étiquettes (valeur None : la clé suffit)."""
    k = "osm:" + nom
    if k not in _c: _c[k] = [e for e in json.load(open(BRUT + nom))["elements"] if e.get("tags")]
    return [e for e in _c[k] if all((a.replace("__", ":") in e["tags"]) if v is None else e["tags"].get(a.replace("__", ":")) == v for a, v in tags.items())]


def trace(e):
    """Les points d'un élément, dans le repère de la page : tableau (n, 2). Un nœud donne un seul point."""
    if e["type"] == "node": return np.array([xy(e["lon"], e["lat"])])
    g = e.get("geometry") or []; return np.array([xy(q["lon"], q["lat"]) for q in g if q]) if g else np.zeros((0, 2))


def place(e):
    """Le centre d'un élément (x, y), ou None."""
    p = trace(e); return (float(p[:, 0].mean()), float(p[:, 1].mean())) if len(p) else None


def ferme(e):
    """Vrai si le tracé est un contour fermé d'au moins trois points."""
    g = e.get("geometry") or []; return len(g) >= 4 and g[0] == g[-1]


def nuage(n):
    """Les points du LiDAR qui ne sont ni sol, ni arbre, ni bâtiment connu, dans le carré n : tableaux x, y (repère de la page), z (NGF), h (hauteur au-dessus du sol), k (classe : 1 non classé, 6 bâtiment hors emprise, 9 eau, 64 et 67 divers)."""
    if "n:" + n not in _c: q = np.load(f"{W}{n}.npz"); _c["n:" + n] = {k: q[k] for k in ("x", "y", "z", "h", "k")}
    return _c["n:" + n]


def haut(x, y, r=3., q=99.5, hmin=.5, hmax=80., mini=5):
    """Hauteur au-dessus du sol que le LiDAR voit à moins de r mètres du point (centile q des points entre hmin et hmax), ou None s'il y a moins de `mini` points ou si le point est hors des carrés livrés."""
    n = carre(x, y)
    if n is None: return None
    N = nuage(n); m = (np.abs(N["x"] - x) < r) & (np.abs(N["y"] - y) < r) & (N["h"] > hmin) & (N["h"] < hmax) & (N["k"] != 9); m[m] = np.hypot(N["x"][m] - x, N["y"][m] - y) < r
    return float(np.percentile(N["h"][m], q)) if m.sum() >= mini else None


def photo(n, x, y):
    """Couleur (r, v, b de 0 à 255) de la photo aérienne de l'IGN (20 cm) aux points donnés du carré n ; l'image entière : np.asarray(Image.open(f"{D}{n}_sol/rvb.png")), 5 pixels par mètre, 50 m de marge autour du carré, le nord en haut."""
    from PIL import Image
    if "p:" + n not in _c: _c["p:" + n] = np.asarray(Image.open(f"{D}{n}_sol/rvb.png").convert("RGB"))
    a = _c["p:" + n]; b = CADRES[n]; x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); i = np.clip(((x + O[0] - b[0] + 50) * 5).astype(int), 0, a.shape[1] - 1); j = np.clip(((b[3] + 50 - y - O[1]) * 5).astype(int), 0, a.shape[0] - 1); return a[j, i]


def batiments():
    """(arbre de recherche, tableau des emprises) des bâtiments de la carte, dans le repère de la page (shapely)."""
    if "bat" not in _c:
        import shapely; G = []
        for n in LIVRES: G += [shapely.geometry.shape(f["geometry"]) for f in json.load(open(f"{D}{n}_emprises.geojson"))["features"]]
        G = shapely.transform(np.array(G), lambda p: p[:, :2] - O); _c["bat"] = (shapely.STRtree(G), G)
    return _c["bat"]


def dans_bati(x, y, marge=0.):
    """Vrai si le point est dans un bâtiment de la carte, ou à moins de `marge` mètres."""
    import shapely; A, G = batiments(); p = shapely.Point(x, y); return any(G[i].distance(p) <= marge for i in A.query(p.buffer(marge + .01)))


def ecrit(nom, d, note=""):
    """Écrit app/site/jumeau/couches/ajouts/<nom>.json (compact) et dit son poids. La page le lit tel quel : nombres arrondis, clés courtes."""
    os.makedirs(SORTIE, exist_ok=True); f = SORTIE + nom + ".json"; json.dump(d, open(f, "w"), ensure_ascii=False, separators=(",", ":")); print(f"{f} : {os.path.getsize(f) / 1024:.0f} Ko {note}")
