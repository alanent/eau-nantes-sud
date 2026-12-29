"""Îlots de chaleur, étape 2 : la carte de l'après-midi. Température des surfaces de Nantes, heure par heure, points de 4 m.

Méthode : un bilan de chaleur par point de 4 m (soleil, rayonnement du ciel, vent, évaporation, chaleur stockée), sans régression sur les images.
  couches   relief, bâtiments, arbres, eau, nature du sol. LiDAR à 0,5 m ; hors LiDAR : relief à 2 m, hauteurs de la BD TOPO, arbres supposés à la hauteur médiane mesurée ailleurs
  ciel      part de ciel visible, 32 directions, 200 m : vue d'en haut (toits, cimes, sols) et vue d'un piéton
  soleil    ombres des bâtiments, des arbres et du relief, toutes les 30 minutes : vues d'en haut, et pour un piéton
  bilan     deux températures par point (surface et profondeur d'un jour), météo mesurée à Bouguenais, trois jours de mise en route
Entrées du jour : météo et réflectances Landsat (clarté, vigueur des plantes). Jamais la température de surface d'une date mise de côté :
« reflectances(date) » ne charge que les clés nommées dans CLES. Réglages : tests/simulation/canicule_reglages.json.
Constaté le 29 décembre 2026 sur les quatre dates vues, chacune prédite sans elle : écart centré de 1,16 à 1,29 K, contre 1,75 à 2,3 pour les seuls sols. Mais :
  - une régression sur les sols et les couleurs vues par satellite fait aussi bien (1,15 à 1,29 K) : à 13 h, le bilan de chaleur n'apporte rien de plus ;
  - soleil retourné au nord, ou ombres retirées : même note. À 13 h le satellite ne vérifie donc PAS les ombres ;
  - heure par heure, 4 à 5 K d'écart moyen avec l'herbe de Bouguenais, trop chaud matin et soir ; l'eau est 2 à 7 K trop froide.
Relecture du même jour (second programme, écrit à part) : corrigés l'instant d'arrivée (10 h 50 au lieu de 10 h 53), le nord vrai (3,3° dans la grille) et le mur voisin compté trop loin ;
réglage refait une fois ensuite. Carré de 500 m du centre : 0,2 K d'écart entre les deux programmes par maille de 100 m (0,75 au pire), mais 0,8 K en moyenne par point de 4 m : ne pas lire la carte au point près.
Dans le centre, 18 % des axes de rue tombent dans une case comptée « bâtiment » : la grille de 4 m efface une partie des rues étroites.
Constantes : « usuel » veut dire valeur courante des manuels, citée de mémoire et non relue.

  .venv/bin/python -I app/scripts/chaleur_ville.py couches               une fois (3 min)
  .venv/bin/python -I app/scripts/chaleur_ville.py ciel                  une fois (1 min)
  .venv/bin/python -I app/scripts/chaleur_ville.py regle                 dates vues, blocs de réglage : quatre épreuves tournantes puis réglage final
  .venv/bin/python -I app/scripts/chaleur_ville.py jour <date>           écrit jour_<date>.npy pour tests/simulation/canicule_juge.py
  .venv/bin/python -I app/scripts/chaleur_ville.py temoins <date>        écrit temoin_sols_<date>.npy et temoin_soleil_<date>.npy
  .venv/bin/python -I app/scripts/chaleur_ville.py page 2026-07-05       écrit page_jour.npz
"""
import csv, gzip, json, math, os, sys, time
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
import numpy as np, rasterio
from numba import njit, prange
from rasterio.transform import Affine, from_origin
from rasterio.warp import reproject, Resampling
from rasterio.windows import from_bounds
R = Path(__file__).resolve().parents[2]; D = R / "data/jumeau/canicule"; C = D / "calcul"; REGLAGES = R / "tests/simulation/canicule_reglages.json"
sys.path[:0] = [str(R / "app/scripts"), str(R / "tests/simulation")]
import chaleur_sol, canicule_juge as juge
X0, Y0, X1, Y1 = 349000, 6681000, 363000, 6699000; P = 4; NY, NX = (Y1 - Y0) // P, (X1 - X0) // P; T4 = from_origin(X0, Y1, P, P); L93 = "EPSG:2154"
NU, REVETU, BATI, EAU, ARBRE, HERBE, CULTURE = range(7)
CLES = ("red", "nir08", "blue", "swir16", "swir22", "qa_pixel")   # jamais lwir11
INSTANTS = [5 + k / 2 + .25 for k in range(32)]                    # UTC, milieux de demi-heures de 5 h à 21 h ; un bit par instant
PASSAGE = 10 + 53 / 60                                             # UTC : Landsat 8 et 9 passent ici à 10 h 53, à la minute près sur les dates vues
LAT, LON = 47.21, -1.55; NORD = math.radians(3.30)                  # à Nantes, le nord vrai est à 3,3° à l'est du haut de la grille Lambert 93 (pyproj)


# ---------------------------------------------------------------- 1. couches
def hors_lidar(manque):
    """Hauteurs de la BD TOPO là où le LiDAR manque. Le fichier de 600 Mo est lu au fil de l'eau."""
    from rasterio.features import rasterize
    dec, tampon, formes, vus = json.JSONDecoder(), "", [], 0
    with open(R / "data/nm/batiments.geojson", encoding="utf-8") as f:
        tampon = f.read(1 << 20); tampon = tampon[tampon.index('"features"'):]; tampon = tampon[tampon.index("[") + 1:]
        while True:
            tampon = tampon.lstrip(", \n\r")
            if tampon.startswith("]"): break
            try: o, k = dec.raw_decode(tampon)
            except ValueError:
                plus = f.read(1 << 22)
                if not plus: break
                tampon += plus; continue
            tampon = tampon[k:] if len(tampon) - k < 1 << 16 else tampon[k:]; vus += 1
            g = o["geometry"]; x, y = (g["coordinates"][0][0][0] if g["type"] == "MultiPolygon" else g["coordinates"][0][0])[:2]
            if not (X0 < x < X1 and Y0 < y < Y1) or not manque[min(NY - 1, int((Y1 - y) / P)), min(NX - 1, int((x - X0) / P))]: continue
            formes.append((g, float(o["properties"].get("hauteur") or 4)))
    print(vus, "bâtiments lus,", len(formes), "hors LiDAR"); formes.sort(key=lambda q: q[1]); return rasterize(formes, (NY, NX), transform=T4, fill=0, dtype="f4")


def couches():
    from scipy.ndimage import binary_dilation, binary_opening
    f = C / "couches_4m.npz"; C.mkdir(parents=True, exist_ok=True); s, m = np.full((NY, NX), np.nan, "f4"), np.full((NY, NX), np.nan, "f4"); n = 125    # 125 lignes de 4 m à la fois
    for nom, o in (("MNS", s), ("MNT", m)):
        with rasterio.open(R / f"data/jumeau/ile/{nom}_metropole.vrt") as d:
            for i in range(0, NY, n):
                a = d.read(1, window=from_bounds(X0, Y1 - (i + n) * P, X1, Y1 - i * P, d.transform)).reshape(n, 8, NX, 8); ok = (a != 0) & np.isfinite(a) & (a > -20); k = ok.sum((1, 3)); o[i:i + n] = np.where(k >= 32, np.where(ok, a, 0).sum((1, 3)) / np.maximum(k, 1), np.nan)
    b = juge.json.load(open(R / "data/nm/meta.json"))["bbox_l93"]; i, j = (b[3] - Y1) // P, (X0 - b[0]) // P; cl = np.array(np.load(R / "data/nm/cosia_4m.npy", mmap_mode="r")[i:i + NY, j:j + NX])
    r = np.load(R / "data/nm/mnt_2m.npy", mmap_mode="r"); r = np.array(r[2 * i:2 * (i + NY), 2 * j:2 * (j + NX)]).reshape(NY, 2, NX, 2).mean((1, 3)); lidar = np.isfinite(s) & np.isfinite(m)
    print("LiDAR sur %.1f %% du cadre ; relief 2 m moins LiDAR, médiane %.2f m" % (100 * lidar.mean(), np.nanmedian((r - m)[::10, ::10]))); sol = np.where(np.isfinite(m), m, r); h = np.where(lidar, np.maximum(s - sol, 0), 0)
    vert = cl >= ARBRE; hm = float(np.median(h[lidar & (cl == ARBRE)])); print("hauteur médiane des arbres mesurée %.1f m, supposée hors LiDAR" % hm); hb, ha = np.where(vert | (cl == EAU), 0, h), np.where(vert, h, 0)
    t = hors_lidar(~lidar); hb = np.where(~lidar, t, hb); ha = np.where(~lidar & (cl == ARBRE), hm, ha); ha[ha < 1.5] = 0; hb[hb < 1] = 0; ha[hb > 0] = 0
    pont = binary_opening((cl == REVETU) & (hb > 2) & ~binary_dilation(cl == BATI, np.ones((5, 5), bool)), np.ones((3, 3), bool)); pont = binary_dilation(pont, np.ones((3, 3), bool)) & (cl == REVETU) & (hb > 1); sol = np.where(pont, sol + hb, sol); hb[pont] = 0; print("tabliers de pont %.1f ha : comptés comme sol, on y marche" % (pont.sum() * P * P / 1e4))
    np.savez_compressed(f, sol=sol.astype("f4"), bati=hb.astype("f4"), arbre=ha.astype("f4"), classe=cl, lidar=lidar); print("écrit", f.name, f.stat().st_size >> 20, "Mo ; bâti médian %.1f m" % np.median(hb[(cl == BATI) & (hb > 0)]))


def charge(*q): z = np.load(C / "couches_4m.npz"); return [z[k] for k in q]


# ---------------------------------------------------------------- 2. ciel visible et ombres
# Rayons : r en mètres, pas de 1 m sur les 40 premiers mètres, départ à 3 m. Avec un pas de 4 m dès le départ, le mur de la case voisine était compté à 4 m au lieu de 2 à 3 :
# trop de ciel (0,72 contre 0,61 sur le LiDAR à 0,5 m dans le centre ; 0,68 avec ce pas) et trop de soleil. Il en reste : la grille de 4 m lisse les façades et les cimes.
@njit(parallel=True, fastmath=True)
def ciel_haut(Z, nd, portee):
    """Part de ciel vue depuis la surface la plus haute (toit, cime ou sol), récepteur horizontal : 1 - moyenne de sin² de l'horizon."""
    ny, nx = Z.shape; O = np.empty((ny, nx), np.uint8); ca = np.cos(np.arange(nd) * 2 * np.pi / nd) / 4; sa = np.sin(np.arange(nd) * 2 * np.pi / nd) / 4
    for i in prange(ny):
        for j in range(nx):
            s = 0.
            for d in range(nd):
                b, r = 0., 3
                while r <= 4 * portee:
                    y, x = int(np.floor(i + sa[d] * r + .5)), int(np.floor(j + ca[d] * r + .5))
                    if y < 0 or x < 0 or y >= ny or x >= nx: break
                    t = (Z[y, x] - Z[i, j]) / r
                    if t > b: b = t
                    r += 1 if r < 40 else 4
                s += b * b / (1 + b * b)
            O[i, j] = int(255 * (1 - s / nd) + .5)
    return O


@njit(parallel=True, fastmath=True)
def ciel_pieton(S, B, A, nd, portee, tau, tronc):
    """Ciel vu à 1,1 m du sol. Les bâtiments cachent tout, un houppier laisse passer la part tau, rien ne bouche sous le houppier. 0 dans un bâtiment."""
    ny, nx = S.shape; O = np.zeros((ny, nx), np.uint8); ca = np.cos(np.arange(nd) * 2 * np.pi / nd) / 4; sa = np.sin(np.arange(nd) * 2 * np.pi / nd) / 4
    for i in prange(ny):
        for j in range(nx):
            if B[i, j] > 0: continue
            z = S[i, j] + 1.1; s = 0.
            for d in range(nd):
                b = 0.; h = 1e3 if A[i, j] > 2.5 else 0.; l = (A[i, j] * tronc - 1.1) / 3. if h > 0 else 1e9
                if l < 0: l = 0.
                r = 3 - 1
                while r < 4 * portee:
                    r += 1 if r < 40 else 4; y, x = int(np.floor(i + sa[d] * r + .5)), int(np.floor(j + ca[d] * r + .5))
                    if y < 0 or x < 0 or y >= ny or x >= nx: break
                    if y == i and x == j: continue
                    g = S[y, x] - z; t = (g + B[y, x]) / r
                    if t > b: b = t
                    if A[y, x] > 0:
                        t = (g + A[y, x]) / r; u = (g + A[y, x] * tronc) / r
                        if t > h: h = t
                        if u < l: l = u
                if l < b: l = b
                q = b * b / (1 + b * b)
                if h > l: q += (1 - tau) * (h * h / (1 + h * h) - l * l / (1 + l * l))
                s += q
            O[i, j] = int(255 * max(0., 1 - s / nd) + .5)
    return O


@njit(parallel=True, fastmath=True)
def ombre_haut(Z, O, bit, vx, vy, pente, zmax):
    """Met le bit si la surface la plus haute du point reçoit le soleil. (vx, vy) : vers le soleil ; pente : montée du rayon par point de 4 m."""
    ny, nx = Z.shape
    for i in prange(ny):
        for j in range(nx):
            z, r, vu = Z[i, j] + .3, 3, True
            while r < 1600:
                h = z + pente * r / 4
                if h > zmax: break
                y, x = int(np.floor(i + vy * r / 4 + .5)), int(np.floor(j + vx * r / 4 + .5))
                if y < 0 or x < 0 or y >= ny or x >= nx: break
                if (y != i or x != j) and Z[y, x] > h: vu = False; break
                r += 1 if r < 40 else 4 if r < 100 else 8 if r < 300 else 16
            if vu: O[i, j] |= np.uint32(1) << np.uint32(bit)


@njit(parallel=True, fastmath=True)
def ombre_pieton(S, B, A, vx, vy, pente, zmax, tau, tronc):
    """Part du soleil direct qui arrive à un piéton (0 à 255) : 0 derrière un bâtiment ou le relief, tau sous ou derrière un houppier."""
    ny, nx = S.shape; O = np.zeros((ny, nx), np.uint8)
    for i in prange(ny):
        for j in range(nx):
            if B[i, j] > 0: continue
            z, r, v = S[i, j] + 1.1, 3, 1.
            if A[i, j] > 2.5 and z + pente * .75 > S[i, j] + A[i, j] * tronc: v = tau
            while r < 1600:
                h = z + pente * r / 4
                if h > zmax: break
                y, x = int(np.floor(i + vy * r / 4 + .5)), int(np.floor(j + vx * r / 4 + .5))
                if y < 0 or x < 0 or y >= ny or x >= nx: break
                if (y != i or x != j) and S[y, x] + B[y, x] > h: v = 0.; break
                if A[y, x] > 0 and S[y, x] + A[y, x] > h and h > S[y, x] + A[y, x] * tronc: v = tau
                r += 1 if r < 40 else 4 if r < 100 else 8 if r < 300 else 16
            O[i, j] = int(255 * v + .5)
    return O


TAU, TRONC = .03, .25      # feuillage : 3 % du soleil passe ; bas du houppier au quart de la hauteur (réglages courants de SOLWEIG, usuel)


def ciel():
    s, b, a = charge("sol", "bati", "arbre"); t = time.time(); h = ciel_haut((s + b + a).astype("f4"), 32, 50); p = ciel_pieton(s, b, a, 32, 50, TAU, TRONC); np.savez_compressed(C / "ciel_4m.npz", haut=h, pieton=p)
    print("ciel visible %.0f s ; vu d'en haut %.2f, d'un piéton hors bâtiments %.2f" % (time.time() - t, h.mean() / 255, p[b == 0].mean() / 255))


def astre(t):
    """Hauteur et azimut du soleil (radians ; azimut vers l'est, compté depuis le HAUT DE LA GRILLE Lambert 93 et non le nord vrai), instant UTC. Série de Spencer, comme chaleur_sol.soleil."""
    j = t.timetuple().tm_yday + (t.hour + t.minute / 60) / 24; g = 2 * math.pi * (j - 1) / 365.25
    d = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g); e = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    h = math.radians((t.hour * 60 + t.minute + t.second / 60 + e + 4 * LON) / 4 - 180); a = math.radians(LAT); s = math.sin(a) * math.sin(d) + math.cos(a) * math.cos(d) * math.cos(h)
    return math.asin(s), NORD + math.pi + math.atan2(math.sin(h), math.cos(h) * math.sin(a) - math.tan(d) * math.cos(a))


def soleil_haut(date, retourne=False):
    """32 bits par point : soleil sur la surface vue du ciel, un bit par demi-heure de 5 h à 21 h UTC. « retourne » : soleil au nord (témoin)."""
    s, b, a = charge("sol", "bati", "arbre"); Z = (s + b + a).astype("f4"); O = np.zeros(Z.shape, "u4"); j = datetime.fromisoformat(date)
    for k, h in enumerate(INSTANTS):
        el, az = astre(j + timedelta(hours=h))
        if el > .02: ombre_haut(Z, O, k, math.sin(az), (1 if retourne else -1) * math.cos(az), 4 * math.tan(el), float(Z.max()))
    return O


# ---------------------------------------------------------------- 3. météo, matières, bilan
@lru_cache(None)
def releves(): return chaleur_sol.meteo()


def meteo(date):
    """Relevés horaires (UTC) de 0 h trois jours avant à 24 h : air, humidité, vent, soleil reçu ; pluie sur 30 jours ; origine."""
    M = releves(); j = datetime.fromisoformat(date); H = [j + timedelta(hours=h) for h in range(-72, 26)]
    if all(t in M for t in H):
        A = np.array([M[t][:4] for t in H]); assert np.isfinite(A).all(), "relevé manquant à Bouguenais"; return A, sum(M[t][6] for t in (j - timedelta(hours=h) for h in range(720)) if t in M and M[t][6] == M[t][6]), "mesurée heure par heure"
    Q = {l["AAAAMMJJ"]: l for l in csv.DictReader(gzip.open(R / "data/jumeau/brut/vent/Q_44_previous-1950-2024_RR-T-Vent.csv.gz", "rt"), delimiter=";") if l["NUM_POSTE"].strip() == "44020001" and l["AAAAMMJJ"][:4] == date[:4]}
    q = lambda t, c: float(Q[t.strftime("%Y%m%d")][c]); A = []
    for t in H:                                        # heures non conservées sur le disque : reconstituées d'après les extrêmes et le vent moyen du jour
        n, x, v = q(t, "TN"), q(t, "TX"), q(t, "FFM"); f = .5 - .5 * math.cos(math.pi * (t.hour - 4) / 11) if 4 <= t.hour <= 15 else .5 + .5 * math.cos(math.pi * ((t.hour - 15) % 24) / 13); T = n + (x - n) * f; e = 6.112 * math.exp(17.62 * (n - 1) / (243.12 + n - 1))
        s = np.mean([max(0, math.sin(astre(t - timedelta(minutes=m))[0])) for m in range(5, 60, 10)]); A.append((T, min(100, 100 * e / (6.112 * math.exp(17.62 * T / (243.12 + T)))), v * (.6 + .8 * f), 1098 * s * math.exp(-.057 / s) if s > .02 else 0))
    return np.array(A), sum(q(j - timedelta(n), "RR") for n in range(1, 31)), "reconstituée d'après les extrêmes du jour ; ciel clair et humidité supposés"


@lru_cache(None)
def forcages(date, pas, fin):
    """Météo à chaque pas de temps : air, vapeur, vent, soleil direct et diffus sur un sol plat, ciel infrarouge, numéro du bit d'ombre."""
    A, pluie, origine = meteo(date); j = datetime.fromisoformat(date); n = int(round((72 + fin) * 3600 / pas)); F = np.zeros((n, 7), "f4"); K = np.zeros(98); milieu = np.arange(98) - .5
    for h in range(98):
        s = np.mean([max(0, math.sin(astre(j + timedelta(hours=h - 72, minutes=-m))[0])) for m in range(5, 60, 10)]); K[h] = A[h, 3] / (1367 * s) if s > .08 else np.nan
    ok = np.isfinite(K); K = np.clip(np.interp(np.arange(98), np.where(ok)[0], K[ok]), 0, .85)
    for i in range(n):
        h = (i + .5) * pas / 3600; t = j + timedelta(hours=h - 72); T, U, V = (np.interp(h, np.arange(98), A[:, c]) for c in range(3)); k = np.interp(h, milieu, K); s = max(0, math.sin(astre(t)[0])); G = 1367 * k * s
        kd = 1 - .09 * k if k <= .22 else .9511 - .1604 * k + 4.388 * k ** 2 - 16.638 * k ** 3 + 12.336 * k ** 4 if k <= .8 else .165       # part diffuse, Erbs 1982 (usuel)
        e = U / 100 * 6.112 * math.exp(17.62 * T / (243.12 + T)); w = 46.5 * e / (T + 273.15); eps = 1 - (1 + w) * math.exp(-math.sqrt(1.2 + 3 * w)); nua = min(1, max(0, 1 - k / .72)); eps = eps * (1 - .8 * nua) + .8 * nua                   # ciel clair : Prata 1996 (usuel)
        q = (h % 24 - 5) * 2; F[i] = T, e, max(V, .5), G * (1 - kd), G * kd, eps * 5.67e-8 * (T + 273.15) ** 4, int(q) if 0 <= q < 32 else -1
    return F, pluie, origine


#                 sol nu revêtu  bâti  eau   arbres herbe cultures   valeurs usuelles (Oke 1987 et manuels, de mémoire)
CLARTE = np.array([.20, .13, .17, .06, .15, .20, .19], "f4")         # part du soleil renvoyée
VERT   = np.array([.15, .08, .05, .0, .90, .60, .50], "f4")          # part de feuillage vivant
HUMIDE = np.array([-.05, -.08, -.08, .0, .30, .12, .05], "f4")      # NDMI attendu (ordres de grandeur supposés ; seul l'écart à cette attente compte)
PRISE  = np.array([1., .5, .25, 0, .4, 1., 1.], "f4")                # où mettre l'écart de verdure vu par satellite


def reflectances(date):
    """Réflectances Landsat du jour, 30 m : clarté, indices de végétation et d'eau des feuilles (NDMI). Ne charge que les clés de CLES, jamais une température."""
    with np.load(D / ("vu" if date in juge.VUES else "scelle") / f"landsat_{date}.npz") as z:
        q = {k: z[k] for k in CLES}; t = Affine(*z["red_t"]); tq = Affine(*z["qa_pixel_t"]); crs = str(z["crs"])
    i, j = round((tq.f - t.f) / 30), round((t.c - tq.c) / 30); f = q["red"].shape; qa = q.pop("qa_pixel")[i:i + f[0], j:j + f[1]]; ok = ((qa & 0b111111) == 0) & np.all([v > 0 for v in q.values()], 0); r = {k: np.clip(v * 2.75e-5 - .2, 0, 1) for k, v in q.items()}
    a = .356 * r["blue"] + .130 * r["red"] + .373 * r["nir08"] + .085 * r["swir16"] + .072 * r["swir22"] - .0018    # Liang 2001 (usuel)
    v = (r["nir08"] - r["red"]) / np.maximum(r["nir08"] + r["red"], .01); return np.where(ok, a, np.nan).astype("f4"), np.where(ok, v, np.nan).astype("f4"), np.where(ok, (r["nir08"] - r["swir16"]) / np.maximum(r["nir08"] + r["swir16"], .01), np.nan).astype("f4"), t, crs


def matieres(date, cl, image=None):
    """Clarté et feuillage à 4 m : tables par nature de sol, décalées pour que leur moyenne sur 30 m rende ce que le satellite voit ce jour-là."""
    a, v, w, t, crs = image or reflectances(date); v = np.clip((v - .10) / .78, 0, 1)       # part verte linéaire entre sol nu 0,10 et feuillage dense 0,88 (usuel)
    def cale(vu, table, poids, bas, haut):
        m30 = lambda x: juge.moyenne(x, T4, L93, t, vu.shape, crs); base = table[cl]; p = poids[cl]; e = (vu - m30(base)) / np.maximum(m30(p), .1); e = np.nan_to_num(e); o = np.zeros((NY, NX), "f4"); reproject(e.astype("f4"), o, src_transform=t, src_crs=crs, dst_transform=T4, dst_crs=L93, resampling=Resampling.bilinear); return np.clip(base + o * p, bas, haut).astype("f4")
    terre = np.ones(7, "f4"); terre[EAU] = 0; return cale(a, CLARTE, terre, .04, .60), cale(v, VERT, PRISE, 0, 1), np.clip(cale(w, HUMIDE, terre, -1, 1) - HUMIDE[cl], -.3, .3)


#   nom             usuel  bas   haut   sens
PARAMS = [
    ("echange_air",  1.0,  .5,  2.0, "multiplie les échanges de chaleur entre surface et air"),
    ("frein_mineral", 7.,  2.,  20., "résistance en plus des surfaces minérales, ln(z0m/z0h)"),
    ("rs_herbe",    60., 20., 400., "résistance de l'herbe et des cultures à l'évaporation, s/m, air humide ; les plantes se ferment quand l'air est sec (Leuning, 15 hPa, usuel)"),
    ("rs_arbre",    80., 25., 500., "résistance des arbres à l'évaporation, s/m"),
    ("inertie_bati", 700., 200., 1800., "inertie des toits, J/m²/K/s^0,5"),
    ("inertie_sol", 900., 400., 1800., "inertie des sols nus, sous l'herbe et les cultures"),
    ("soif",          3.,  0.,  8., "effet de l'eau des feuilles, vue dans l'infrarouge moyen (NDMI), sur l'évaporation : résistance x exp(-soif x écart)"),
    ("air_quartier", .10,  0.,  .40, "part de l'écart de surface du quartier (500 m) reprise par l'air"),
    ("flou_capteur",  45.,  30., 70., "flou du capteur thermique de Landsat (points d'origine de 100 m), écart-type en mètres ; n'agit que sur la comparaison à l'image"),
]
INERTIE_REVETU = 1206.                              # asphalte : racine de 0,75 W/m/K x 1,94 MJ/m³/K (Oke 1987, usuel) ; fixée, non réglée
NOMS = [p[0] for p in PARAMS]; USUEL, BAS, HAUT = (np.array([p[k] for p in PARAMS], float) for k in (1, 2, 3))
Z0 = np.array([.005, .01, .3, .0005, 1., .03, .05]); PAS = 300      # secondes. À 600, l'instant d'arrivée tombait à 10 h 50 et la carte était 0,35 à 0,5 K trop froide ; à 300, moins de 0,02 K d'écart avec un pas de 60


@njit(parallel=True, fastmath=True)
def un_pas(Ts, T2, cl, al, fv, eau, lz, sv, sol, dT, f, pas, p, bit):
    """Un pas de temps du bilan de chaleur. Tableaux [maille de 100 m, point] ; dT : écart d'air de la maille ; p : réglages de PARAMS."""
    ta0, ea, u, sd, sf, ciel = f[0], f[1], f[2], f[3], f[4], f[5]; u50 = u * 1.277; sec = 1 + max(0., 6.112 * np.exp(17.62 * ta0 / (243.12 + ta0)) - ea) / 15.; w = 2 * np.pi / 86400.
    for m in prange(Ts.shape[0]):
        ta = ta0 + dT[m]
        for n in range(Ts.shape[1]):
            c = cl[m, n]; t = Ts[m, n]; v = sv[m, n] / 255.; g = fv[m, n]; s = 1. if bit >= 0 and (sol[m, n] >> np.uint32(bit)) & 1 else 0.
            tk = t + 273.15; q = (1 - al[m, n]) * (sd * s + sf * v + .15 * (sd + sf) * (1 - v)) + .96 * (v * (ciel - 5.67e-8 * tk ** 4) + (1 - v) * 5.67e-8 * .5 * ((ta + 273.15) ** 4 - tk ** 4)); dq = -.96 * 4 * 5.67e-8 * tk ** 3 * (.5 + .5 * v)
            if c == 3: C = 4.18e6 * 1.5; hc = 4 + 2.5 * u; rs = 0.; g = 1.; r2 = 0.                                   # eau : couche brassée de 1,5 m (supposé)
            else:
                kb = 2. * g + p[1] * (1 - g); L = lz[m, n]; abri = 1. if c == 4 or c == 2 else .4 + .6 * v; hc = .16 * u50 * abri / (L * (L + kb)) * 1200.
                if t > ta: hc += 1.52 * (t - ta) ** (1 / 3)
                hc *= p[0]; I = INERTIE_REVETU if c == 1 else p[4] if c == 2 else (.35 * p[5] if c == 4 else p[5] * (1 - .4 * g)); C = I * 82.93; rs = (p[3] if c == 4 else p[2]) * sec * np.exp(-p[6] * eau[m, n]); r2 = 1.
            es = 6.112 * np.exp(17.62 * t / (243.12 + t)); le = 0.; dl = 0.
            if es > ea and g > 0: k = g * hc / .66 / (1 + rs * hc / 1200.); le = k * (es - ea); dl = k * es * 4283. / (243.12 + t) ** 2
            F = q + hc * (ta - t) - le; dF = dq - hc - dl; a = w * r2
            Ts[m, n] = t + pas * (F / C - a * (t - T2[m, n])) / (1 + pas * (a - dF / C)); T2[m, n] += pas / 86400. * (t - T2[m, n]) * r2


def range_blocs(x):
    """[4500, 3500] -> [25200 mailles de 100 m, 625 points]."""
    return x.reshape(180, 25, 140, 25).transpose(0, 2, 1, 3).reshape(25200, -1).copy()


def entrees(date, points=625, sols_melanges=False, soleil_nord=False, sans_couleur=False):
    """Tout ce qu'il faut au bilan pour un jour. Témoins : sols (nature et couleur) échangés entre mailles de 100 m, graine 1 ; soleil au nord."""
    from scipy.ndimage import binary_opening
    cl, b, a = charge("classe", "bati", "arbre"); sv = np.load(C / "ciel_4m.npz")["haut"]; al, fv, ea = matieres(date, cl); sol = soleil_haut(date, soleil_nord)
    grand = binary_opening(b > 2, np.ones((7, 7), bool))                          # grands toits (28 m au moins dans les deux sens) : plats et lisses, comme une route
    h = np.where(cl == ARBRE, np.maximum(a, 3), np.where((cl == BATI) & ~grand, np.maximum(b, 3), 0)); z0 = np.where(grand & (cl == BATI), .01, Z0[cl]); lz = np.log(50 / np.maximum(z0, .1 * h)).astype("f4"); E = {k: range_blocs(v) for k, v in dict(cl=cl, al=al, fv=fv, ea=ea, lz=lz, sv=sv, sol=sol).items()}
    if sols_melanges:
        o = np.random.default_rng(1).permutation(25200)
        for k in ("cl", "al", "fv", "lz", "ea")[:1 if sans_couleur else 5]: E[k] = E[k][o]
    if points < 625:                                   # échantillon pour le réglage : points de chaque maille rangés par nature, ciel et verdure, puis pris à pas constant
        o = np.argsort(E["cl"].astype("f4") * 1000 + (E["sv"] >> 5) * 10 + E["fv"], 1)[:, ((np.arange(points) + .5) * 625 / points).astype(int)]; E = {k: np.take_along_axis(x, o, 1) for k, x in E.items()}
    return E


def bilan(date, E, p, fin, pas=PAS, garde=()):
    """Température de surface (°C) à « fin » heures UTC ; « garde » : heures dont on rend aussi la carte complète, en dixièmes de °C."""
    from scipy.ndimage import gaussian_filter
    F, pluie, _ = forcages(date, pas, fin); p = np.asarray(p, float); moy = float(F[:, 0].mean()); f = E["cl"].shape; Ts = np.full(f, moy, "f4"); T2 = np.full(f, moy + 5, "f4"); eau = E["cl"] == EAU; Ts[eau] = moy + 1; T2[eau] = moy + 1; dT = np.zeros(f[0], "f4"); sorties = {}
    terre = (~eau).mean(1) > .5; pleins = {int(round((72 + h) * 3600 / pas)): h for h in garde}
    for i in range(len(F)):
        un_pas(Ts, T2, E["cl"], E["al"], E["fv"], E["ea"], E["lz"], E["sv"], E["sol"], dT, F[i, :6].astype("f8"), float(pas), p, int(F[i, 6]))
        if i % 3 == 2 and p[7] > 0: m = Ts.mean(1); dT = (p[7] * (gaussian_filter(m.reshape(180, 140), 5, mode="nearest").ravel() - m[terre].mean())).astype("f4")
        if i + 1 in pleins: sorties[pleins[i + 1]] = np.round(Ts * 10).astype("i2")
    return (Ts, sorties) if garde else Ts


def flou(x, sigma):
    """Flou gaussien d'une carte à 100 m, écart-type en mètres : poids exacts entre mailles entières, valables même si le flou est plus fin que la maille."""
    from scipy.ndimage import convolve1d
    u = np.arange(-399.5, 400); g = np.exp(-.5 * (u / sigma) ** 2); w = np.array([(g * np.maximum(0, 1 - np.abs(u / 100 - n))).sum() for n in range(-3, 4)]); w /= w.sum(); return convolve1d(convolve1d(x, w, 0, mode="nearest"), w, 1, mode="nearest")


def carte(Ts, p):
    """Ce que verrait le satellite : moyenne à 100 m, floutée comme par le capteur."""
    return flou((Ts if Ts.ndim == 1 else Ts.mean(1)).reshape(180, 140).astype("f8"), p[8])


# ---------------------------------------------------------------- 4. réglage : dates vues, hors des blocs mis de côté
def ajuste(dates, E, mesures, ok, depart=USUEL, essais=4, dit=False):
    """Moindres carrés bornés. Écart centré de chaque date, biais compté au quart, rappel léger vers les valeurs usuelles (0,1 K pour toute la plage)."""
    from scipy.optimize import least_squares
    x0 = (np.asarray(depart) - BAS) / (HAUT - BAS); u0 = (USUEL - BAS) / (HAUT - BAS)
    memoire = {}
    def ecarts(x):
        r = []; v = BAS + x * (HAUT - BAS)
        for d in dates:
            q = (d, *v[:8])
            if q not in memoire: memoire[q] = bilan(d, E[d], v, PASSAGE, 1200).mean(1)
            p = carte(memoire[q], v); k = ok & np.isfinite(mesures[d]); e = (p - mesures[d])[k]; n = math.sqrt(k.sum()); r += [(e - e.mean()) / n, [.5 * e.mean()]]
        if dit: print("  ", np.round(v, 2), "écarts centrés", [round(float(np.sqrt((q ** 2).sum())), 2) for q in r[::2]], "biais", [round(2 * q[0], 1) for q in r[1::2]], flush=True)
        return np.concatenate(r + [.1 * (x - u0)])
    return BAS + least_squares(ecarts, np.clip(x0, .02, .98), bounds=(0, 1), diff_step=.04, max_nfev=essais, x_scale=1.).x * (HAUT - BAS)


def rival(dates, m, ok, S):
    """Le rival du juge (régression sur les parts de sol), appris sur les dates données."""
    X = np.c_[S.reshape(7, -1).T, np.ones(25200)]; A, Y = [], []
    for d in dates: k = (ok & np.isfinite(m[d])).ravel(); A.append(X[k]); Y.append(m[d].ravel()[k] - m[d].ravel()[k].mean())
    return (X @ np.linalg.lstsq(np.vstack(A), np.hstack(Y), rcond=None)[0]).reshape(180, 140)


def regle(*quoi):
    """Une étape par lancement : « prepare », puis chaque date (réglage sur les trois autres), puis « tout », puis « bilan ». Sans argument : tout à la suite."""
    import pickle
    F = C / "regle_entrees.pkl"; T = C / "regle_essais.json"; S = juge.sols(); ok = (S[3] < .05) & ~juge.blocs(); m = {d: juge.landsat(d) for d in juge.VUES}; essais = json.loads(T.read_text()) if T.exists() else {}
    quoi = quoi or ("prepare", *juge.VUES, "tout", "bilan")
    if "prepare" in quoi: pickle.dump({d: entrees(d, 25) for d in juge.VUES}, open(F, "wb"))
    E = pickle.load(open(F, "rb"))
    for q in (*juge.VUES, "tout"):
        if q not in quoi: continue
        x = ajuste([d for d in juge.VUES if d != q], E, m, ok); essais[q] = [float("%.4g" % v) for v in x]; T.write_text(json.dumps(essais)); print(q, essais[q], flush=True)
    if "bilan" not in quoi: return
    r = {}
    for d in juge.VUES:
        autres = [a for a in juge.VUES if a != d]; r[d] = {"calcul_date_jamais_vue": juge.note(carte(bilan(d, E[d], essais[d], PASSAGE, 1200), essais[d]), m[d], ok), "calcul_valeurs_usuelles_sans_reglage": juge.note(carte(bilan(d, E[d], USUEL, PASSAGE, 1200), USUEL), m[d], ok),
            "calcul_regle_sur_les_quatre": juge.note(carte(bilan(d, E[d], essais["tout"], PASSAGE, 1200), essais["tout"]), m[d], ok), "rival_sols_date_jamais_vue": juge.note(rival(autres, m, ok, S), m[d], ok),
            "rival_sols_avec_le_meme_flou": juge.note(rival(autres, m, ok, np.stack([flou(x, essais[d][8]) for x in S.astype("f8")])), m[d], ok), "autres_dates_recopiees": {a: juge.note(m[a], m[d], ok) for a in autres}, "reglage_sans_cette_date": dict(zip(NOMS, essais[d]))}
        for k in ("rival_sols_date_jamais_vue", "rival_sols_avec_le_meme_flou"): r[d][k].pop("biais_K")
        r[d]["meteo"] = meteo(d)[2]
    s = {"quoi": "Réglages du bilan de chaleur de app/scripts/chaleur_ville.py", "ecrit": datetime.now().strftime("%Y-%m-%d"), "appris_sur": "quatre images Landsat déjà vues, hors des blocs de 1 km mis de côté ; mailles de moins de 5 % d'eau. Aucune date mise de côté n'a été ouverte.",
         "correction_statistique": "aucune", "valeurs": dict(zip(NOMS, essais["tout"])), "plages": {p[0]: {"usuel": p[1], "de": p[2], "a": p[3], "sens": p[4]} for p in PARAMS},
         "au_bord": [n for n, v, b, h in zip(NOMS, essais["tout"], BAS, HAUT) if min(v - b, h - v) < .03 * (h - b)], "epreuves_tournantes": r}
    REGLAGES.write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n"); print(json.dumps(r, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- 5. cartes pour le juge, page
def valeurs(): return list(json.loads(REGLAGES.read_text())["valeurs"].values())


def jour(date):
    v = valeurs(); T = carte(bilan(date, entrees(date), v, PASSAGE), v); np.save(C / f"jour_{date}.npy", T.astype("f4")); print("jour", date, meteo(date)[2], "; températures calculées de %.0f à %.0f °C" % (T.min(), T.max()))


def temoins(date):
    for nom, q in (("sols", dict(sols_melanges=True)), ("soleil", dict(soleil_nord=True))): np.save(C / f"temoin_{nom}_{date}.npy", carte(bilan(date, entrees(date, **q), valeurs(), PASSAGE), valeurs()).astype("f4")); print("témoin", nom, date, flush=True)


def page(date="2026-07-05"):
    """Grilles à 5 m, de 6 h à 22 h (heure de Nantes en été : UTC + 2) : soleil direct pour un piéton, température de surface."""
    x0, y0, x1, y1 = 351200, 6685000, 360200, 6694000; f = ((y1 - y0) // 5, (x1 - x0) // 5); t5 = from_origin(x0, y1, 5, 5); H = list(range(6, 23)); sol, b, a = charge("sol", "bati", "arbre"); j = datetime.fromisoformat(date); zmax = float((sol + b + a).max())
    def a5(x): o = np.full(f, np.nan, "f4"); reproject(x.astype("f4"), o, src_transform=T4, src_crs=L93, dst_transform=t5, dst_crs=L93, resampling=Resampling.bilinear); return o
    def proche(x): o = np.zeros(f, "f4"); reproject(x.astype("f4"), o, src_transform=T4, src_crs=L93, dst_transform=t5, dst_crs=L93, resampling=Resampling.nearest); return o
    S = np.zeros((17, *f), "u1"); toit = proche(b > 0) > 0
    for k, h in enumerate(H):
        el, az = astre(j + timedelta(hours=h - 2))
        if el > .01: S[k] = np.clip(np.round(proche(ombre_pieton(sol, b, a, math.sin(az), -math.cos(az), 4 * math.tan(el), zmax, TAU, TRONC)) / 255 * 100), 0, 100)
        S[k][toit] = 255
    _, T = bilan(date, entrees(date), valeurs(), 20.01, garde=[h - 2 for h in H]); V = np.stack([np.round(a5(T[h - 2].reshape(180, 140, 25, 25).transpose(0, 2, 1, 3).reshape(NY, NX))) for h in H]).astype("i2")
    c = proche(np.load(C / "ciel_4m.npz")["pieton"]) / 255 * 100
    np.savez_compressed(C / "page_jour.npz", soleil=S, surface=V, ciel=np.where(toit, 255, np.round(c)).astype("u1"), heures=np.array(H), date=date, bbox_l93=np.array([x0, y0, x1, y1]), pas_m=5, echelle_soleil="part du soleil direct à 1,1 m du sol, en % ; 255 = bâtiment", echelle_surface="dixièmes de °C, surface vue du ciel (toit, cime, sol)", echelle_ciel="part de ciel visible pour un piéton, en % ; 255 = bâtiment")
    print("page", (C / "page_jour.npz").stat().st_size >> 20, "Mo ; au soleil à 14 h : %.0f %% des points hors bâtiments ; surface médiane par heure" % (100 * (S[8][~toit] > 50).mean()), [round(float(np.median(v)) / 10, 1) for v in V])


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    {"couches": couches, "ciel": ciel, "regle": regle, "jour": jour, "temoins": temoins, "page": page}[sys.argv[1]](*sys.argv[2:])
