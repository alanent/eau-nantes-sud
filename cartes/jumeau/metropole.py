"""Nantes Métropole autour de la maquette détaillée : les 24 communes en version légère, hors de l'emprise BO d'alentour_ile.py. Rien n'est téléchargé.
    .venv/bin/python -I cartes/jumeau/metropole.py sol photo eau bati arbres controle      (« tout » les fait toutes ; chaque étape se relance seule, l'eau et les emprises sont gardées dans data/jumeau/metropole/)
Repère : mètres depuis O = (354500, 6688350) en Lambert 93, x est, y nord, z altitude. Pavés de 2250 m, « i_j » : x de -3300 + 2250 i à + 2250, y de -3350 + 2250 j ; BO est fait des seize pavés 0..3 x 0..3.
Mesuré : le relief (MNT de l'IGN au pas de 2 m), la photo (IGN, 4 m, et 2 m le long de la Loire, de l'Erdre et de la Sèvre), les emprises de la BD TOPO, les rives, l'altitude des plans d'eau.
Repris de la BD TOPO sans que nous puissions les vérifier : hauteurs et faîtes des bâtiments ; pour la moitié des bâtiments, l'IGN les a déduits d'une interpolation et non d'un relevé (étape « bati », bilan).
Supposé : hauteur des bâtiments sans hauteur (2,4 m jusqu'à 20 m², 3 m, 6 m au-delà de 300 m², et assez pour dépasser du terrain en pente, 9 m au plus), forme des toits, faîtes absents de la BD TOPO, fond des eaux et pente des berges. Imaginé : la place, la taille et la teinte des arbres, semés dans les zones « arbres » de CoSIA.
Sort dans app/site/jumeau/tuiles/metropole/, tout en gzip sauf les images :
    metropole.json    pavés : i, j, dedans (touche une commune), bornes en hauteur, photos, bâtiments, arbres ; bilans ; boite = emprise du relief
    sol_loin.bin      le relief grossier de tous les pavés, à la suite ; sol_<i>_<j>.bin : le relief fin d'un pavé des communes. Format : « arbre() »
    couture.bin       int16 x0, y0, z0, x1, y1, z1 (x, y en 1/4 m, z en 1/50 m) : le bord du terrain de BO, d'où descend une bande qui ferme le raccord
    large.webp        toute la zone, 14 m par point ; photo_<i>_<j>_640.webp et _1024.webp (là où une photo à 2 m existe)
    eau.bin           « nappe() » : la Loire (z = écart au niveau de la page), la Sèvre aval (écart à la retenue), les autres (altitude)
    bati_<i>_<j>_0.bin les grands bâtiments, _1.bin tous les autres. Format : « ecrit_bati() »
    arbres_<i>_<j>.bin 250 x 250 cases de 9 m, uint8 0 à 3 : part de la case couverte d'arbres ; la page y sème les arbres, toujours aux mêmes places"""
import glob, gzip, json, mmap, os, pickle, struct, sys, time
from multiprocessing import get_context
import numpy as np, rasterio.features, rasterio.transform, rasterio.warp, shapely
from numba import njit
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None

O = np.array([354500., 6688350.]); NM = (-26500., -12150., 16700., 16650.); BO = (-3300, -3350, 5700, 5650); FEN = (-2500, -3350, 4500, 4650); FOND, NIV, ERDRE, RETENUE = -4., 2.23, 4.49, 2.4
W = "data/jumeau/metropole/"; S = "app/site/jumeau/tuiles/metropole/"; C = 2250; N = 512; PAS = C / N; ICI = range(-11, 9), range(-4, 9); PAVES = [(i, j) for j in ICI[1] for i in ICI[0] if not (0 <= i < 4 and 0 <= j < 4)]
DELTA = [(5700, 0), (6400, .55), (7500, 1.25), (10000, 1.65), (12250, 1.99), (13750, 2.26), (15250, 2.61), (17000, 2.92)]      # la ligne d'eau de la Loire vers l'amont, au-dessus de son niveau à Nantes : médianes du MNT dans le lit
t0 = time.time(); dit = lambda *a: print(f"[{time.time() - t0:4.0f} s]", *a, flush=True); coin = lambda i, j: (BO[0] + C * i, BO[1] + C * j); delta = lambda x: np.interp(x, *zip(*DELTA)); croix = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]; ici = lambda g: shapely.transform(shapely.make_valid(shapely.force_2d(g)), lambda p: p - O)


def polys(g): return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1] if not g.is_empty else []


def union(l): return shapely.union_all([p for g in l for q in shapely.get_parts(g) for p in shapely.get_parts(q) if p.geom_type == "Polygon"]) if len(l) else shapely.Polygon()


def dessin(L, x0, y1, h, l, pas, val=1, fond=0, t="u1"):             # géométries (ou couples géométrie, valeur) -> image, ligne 0 au nord
    L = [(q if isinstance(q, tuple) else (q, val)) for q in L]; L = [q for q in L if not q[0].is_empty]
    return rasterio.features.rasterize(L, (h, l), transform=rasterio.transform.from_origin(x0, y1, pas, pas), dtype=t, fill=fond) if L else np.full((h, l), fond, t)


def garde(nom, f):                                                   # un résultat gardé sur le disque
    if not os.path.exists(W + nom): r = f(); pickle.dump(r, open(W + nom, "wb")); return r
    return pickle.load(open(W + nom, "rb"))


def communes(): return garde("communes.pkl", lambda: [(q["properties"]["nom"], shapely.make_valid(shapely.transform(shapely.geometry.shape(q["geometry"]), lambda p: np.stack(rasterio.warp.transform("EPSG:4326", "EPSG:2154", p[:, 0], p[:, 1]), 1) - O))) for q in json.load(open("data/nm_communes.geojson"))["features"]])


def mnt(x0, y1, h, l, pas=1):                                        # le relief à 2 m d'une fenêtre ; hors de l'emprise, le bord est prolongé
    m = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); j = np.clip(int((NM[3] - y1) // 2) + pas * np.arange(h), 0, m.shape[0] - 1); i = np.clip(int((x0 - NM[0]) // 2) + pas * np.arange(l), 0, m.shape[1] - 1)
    a = np.array(m[j[0]:j[-1] + 1, i[0]:i[-1] + 1])[j - j[0]][:, i - i[0]].astype("f4"); trou = a < -50
    return a[tuple(ndi.distance_transform_edt(trou, return_distances=False, return_indices=True))] if trou.any() and not trou.all() else np.where(trou, 0, a)


# ---------------------------------------------------------------- l'eau, commune au relief et aux nappes
def hydro():
    """loire : lit permanent ; vases : bancs et vasières que l'eau couvre parfois ; sevre : de BO au seuil de Vertou ; autres = [(polygone, niveau, ou None pour un cours d'eau qui descend)]."""
    U = shapely.union_all([g for _, g in communes()]); D = shapely.box(*NM); bo = shapely.box(*BO); pres = U.buffer(300); shapely.prepare(pres); L = []
    for q in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
        p = q["properties"]; g = ici(shapely.geometry.shape(q["geometry"])); coule = p["nature"] in ("Ecoulement naturel", "Canal"); perm = p["persistance"] == "Permanent"
        if p["position_par_rapport_au_sol"] != "0" or not g.intersects(D) or g.area < (1000 if g.intersects(pres) else 20000) or not (perm or p["nature"] == "Ecoulement naturel"): continue
        g = union([g.intersection(D)]); b = g.bounds; x0, y1 = NM[0] + 2 * ((b[0] - NM[0]) // 2), NM[3] - 2 * ((NM[3] - b[3]) // 2); k = max(1, int(np.sqrt((b[2] - b[0]) * (b[3] - b[1]) / 4 / 4e6))); h, l = int((y1 - b[1]) / 2 / k) + 2, int((b[2] - x0) / 2 / k) + 2
        a = mnt(x0, y1, h, l, k); m = dessin([g.buffer(-3)], x0, y1, h, l, 2 * k) > 0; m = m if m.sum() > 4 else dessin([g], x0, y1, h, l, 2 * k) > 0
        if m.sum() > 4: L.append((g, float(np.median(a[m])), coule, perm, p["nature"]))
    R = [q for q in L if q[4] == "Ecoulement naturel" and q[1] < 5.4 and not (q[0].centroid.y > 1600 and 900 < q[0].centroid.x < 6500) and not (q[0].bounds[1] < -4500)]; ok = np.array([q[0].area > 5e5 and q[3] for q in R]); G = np.array([q[0] for q in R])      # la Loire : de proche en proche depuis les grands morceaux du lit
    for _ in range(12): z = shapely.union_all(G[ok]).buffer(2); shapely.prepare(z); ok |= shapely.intersects(z, G)
    est = {id(R[k]) for k in np.flatnonzero(ok)}; r = {"loire": union([q[0] for q in R if id(q) in est and q[3]]), "vases": union([q[0] for q in R if id(q) in est and not q[3]]), "sevre": [], "autres": []}
    for q in L:
        if id(q) in est or not q[3]: continue
        g, z, coule = q[:3]
        if coule and g.centroid.y > 1600 and 900 < g.centroid.x < 6500 and 4.3 < z < 4.8: r["autres"].append((g, ERDRE))
        else: r["autres"].append((g, None if coule else round(z, 2)))
    sys.path.insert(0, "cartes/jumeau"); from alentour_ile import basses                                # vers l'amont, la carte oublie des bras entiers à marée basse : la même règle que dans BO ; vers l'aval, elle n'apporterait rien
    b = (4500, -3550, NM[2], 8000); h, l = 5775, int((b[2] - b[0]) // 2); m = mnt(b[0], b[3], h, l); r["loire"] = union([r["loire"], basses(m, b, union([r["loire"], r["vases"]]).intersection(shapely.box(*b)), NIV + delta(b[0] + 2 * np.arange(l) + 1)[None]).buffer(.01)])
    dit("eau : Loire", round(r["loire"].area / 1e4), "ha, bancs et vasières", round(r["vases"].area / 1e4), "ha,", len(r["autres"]), "autres surfaces"); return r


def niveaux():
    """Altitude de l'eau au pas de 8 m, prolongée de 60 m autour : le MNT dans le lit des cours d'eau, lissé ; une seule valeur par plan d'eau."""
    H = garde("eau.pkl", hydro); h, l = 3600, 5400; r = np.empty((h, l), "f4")
    for k in range(30): r[120 * k:120 * k + 120] = mnt(NM[0], NM[3] - 960 * k, 480, 21600).reshape(120, 4, l, 4).min((1, 3))
    riv = dessin([g for g, z in H["autres"] if z is None], NM[0], NM[3], h, l, 8) > 0; s = ndi.gaussian_filter(riv.astype("f4"), 4); v = np.where(riv, ndi.gaussian_filter(np.where(riv, r, 0), 4) / np.maximum(s, 1e-4), 0)
    v = v[tuple(ndi.distance_transform_edt(~riv, return_distances=False, return_indices=True))]; lac = dessin([(g.buffer(24), z) for g, z in H["autres"] if z is not None], NM[0], NM[3], h, l, 8, fond=-99, t="f4"); return np.where(lac > -90, lac, v).astype("f4")


def lire(a, x, y, pas, x0=NM[0], y1=NM[3], ordre=1): return ndi.map_coordinates(a, [(y1 - y) / pas - .5, (x - x0) / pas - .5], order=ordre, mode="nearest")


# ---------------------------------------------------------------- 1. le relief
def bord():
    """Les segments du terrain de BO posés sur son bord : le terrain d'ici doit partir de là."""
    q = np.load("data/jumeau/ile/ile/alentour_sol.npz"); v, f = q["v"].astype("f8"), q["f"]; e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); L = {}
    for k, (a, b) in {"o": (0, BO[0]), "e": (0, BO[2]), "s": (1, BO[1]), "n": (1, BO[3])}.items(): s = v[e[(np.abs(v[e][..., a] - b) < .02).all(1)]]; c = 1 - a; o = np.argsort(s[..., c], 1); s = np.take_along_axis(s, o[..., None], 1); L[k] = s[np.abs(s[:, 1, c] - s[:, 0, c]) > .01]
    return L


def cote(seg, c, t):                                                 # hauteur du bord de BO aux abscisses t ; là où il n'a pas de terrain, c'est un lit : la Loire, la Sèvre, FOND
    z = np.full(len(t), -99.)
    for p, q in seg: k = (t >= p[c] - 1e-6) & (t <= q[c] + 1e-6); z[k] = np.maximum(z[k], p[2] + (q[2] - p[2]) * (t[k] - p[c]) / (q[c] - p[c]))
    return np.where(z > -90, z, FOND)


def quais(seg, c):                                                   # où le terrain du bord de BO tombe à pic dans un lit
    s = np.sort(seg[:, :, c], 1); s = s[np.argsort(s[:, 0])]; m = np.maximum.accumulate(s[:, 1]); k = np.flatnonzero(s[1:, 0] > m[:-1] + .05); return np.r_[m[k], s[k + 1, 0]]


def finesse():
    """Écart toléré entre le relief dessiné et le relief mesuré, au pas de 8 m : 20 cm au bord de l’eau, 35 cm dans les vallées, 60 cm ailleurs, 4 m hors des communes ; et sa version de loin."""
    h, l = 3600, 5400; H = garde("eau.pkl", hydro); U = [g for _, g in communes()]; val = ("Loire", "Erdre", "Sèvre", "Chèzine", "Chézine", "Cens", "Gesvres", "Goulaine", "Acheneau", "Maine", "Ognon")
    V = [ici(shapely.geometry.shape(q["geometry"])) for q in json.load(open("data/nm/troncons_hydro.geojson"))["features"] if any(n in (q["properties"].get("cpx_toponyme_de_cours_d_eau") or "") for n in val)]
    d = lambda L: ndi.distance_transform_edt(dessin(L, NM[0], NM[3], h, l, 8) == 0) * 8; dv = d([g for g in V if not g.is_empty] + [H["loire"]]); grand = [H["loire"], H["vases"]] + [g for g, z in H["autres"] if g.area > 4e4]; de, dg = d(grand + [g for g, _ in H["autres"]]), d(grand); com = ndi.binary_dilation(dessin(U, NM[0], NM[3], h, l, 8) > 0, iterations=6)
    return {"fin": np.where(com, np.where(de < 40, .2, np.where(dv < 400, .35, .6)), 4).astype("f4"), "loin": np.where(com, np.where(dg < 40, .8, np.where(dv < 400, 2., 2.8)), np.where(dg < 40, 1.5, 6.)).astype("f4")}


@njit(cache=True)
def ecarts(h, w, n):                                                 # l'écart de chaque milieu, le plus grand de ses descendants compris : deux voisins se coupent alors toujours ensemble (RTIN)
    e = np.zeros((n + 1, n + 1), np.float32); nt = n * n * 2 - 2; np_ = nt - n * n
    for i in range(nt - 1, -1, -1):
        k = i + 2; ax = ay = bx = by = cx = cy = 0
        if k & 1: bx = by = cx = n
        else: ax = ay = cy = n
        k >>= 1
        while k > 1:
            mx, my = (ax + bx) >> 1, (ay + by) >> 1
            if k & 1: bx, by, ax, ay = ax, ay, cx, cy
            else: ax, ay, bx, by = bx, by, cx, cy
            cx, cy = mx, my; k >>= 1
        mx, my = (ax + bx) >> 1, (ay + by) >> 1; v = abs((h[ay, ax] + h[by, bx]) / 2 - h[my, mx]) * w[my, mx]
        if i < np_: v = max(v, e[(ay + cy) >> 1, (ax + cx) >> 1], e[(by + cy) >> 1, (bx + cx) >> 1])
        if v > e[my, mx]: e[my, mx] = v
    return e


@njit(cache=True)
def parcours(q, e, n):                                               # même parcours que dans metropole.js : une décision par milieu, puis l'écart à la moyenne des bouts
    vu = np.zeros((n + 1, n + 1), np.uint8); bits = np.zeros((n + 1) * (n + 1), np.uint8); res = np.zeros((n + 1) * (n + 1), np.int32); nb = nr = tri = 0; pile = [(n, n, 0, 0, 0, n), (0, 0, n, n, n, 0)]
    while pile:
        ax, ay, bx, by, cx, cy = pile.pop(); mx, my = (ax + bx) >> 1, (ay + by) >> 1
        if abs(ax - cx) + abs(ay - cy) > 1:
            if not vu[my, mx]:
                c = e[my, mx] > 1; vu[my, mx] = 1 if c else 2; bits[nb] = c; nb += 1
                if c: res[nr] = q[my, mx] - ((q[ay, ax] + q[by, bx]) >> 1); nr += 1
            if vu[my, mx] == 1: pile.append((bx, by, cx, cy, mx, my)); pile.append((cx, cy, ax, ay, mx, my)); continue
        tri += 1
    return bits[:nb], res[:nr], tri


def arbre(z, tol):
    """Un relief de 513 x 513 hauteurs (ligne 0 au nord) en triangles rectangles coupés en deux tant que l'écart dépasse la tolérance. uint32 : décisions, écarts ; int16 : les quatre coins (no, ne, so, se) en 1/20 m ;
    les décisions, un bit chacune ; puis les écarts en 1/20 m, signe replié, octets bas puis octets hauts. Rend (octets, triangles)."""
    q = np.round(z * 20).astype("i4"); b, r, t = parcours(q, ecarts(z.astype("f4"), (1 / tol).astype("f4"), N), N); u = ((r << 1) ^ (r >> 31)).astype("<u2"); return struct.pack("<2I4h", len(b), len(r), q[0, 0], q[0, -1], q[-1, 0], q[-1, -1]) + np.packbits(b, bitorder="little").tobytes() + u.view("u1").reshape(-1, 2).T.tobytes(), t


def rampes():
    """Les 90 m de route au bout de chaque grand pont (ponts.json) : là, le talus de la route est gardé tel que relevé, même au ras de l'eau. Sans ponts.json, rien : relancer « sol » après ponts_metropole.py."""
    f = S + "ponts.json"; L = []
    for t in json.load(open(f))["tabliers"] if os.path.exists(f) else []:
        t = np.array(t)[:, :4].reshape(-1, 2, 2)
        for a, b in ((t[0], t[1]), (t[-1], t[-2])): c = a.mean(0); d = c - b.mean(0); d /= np.hypot(*d); L.append(shapely.LineString([c + d, c + 90 * d]).buffer(np.hypot(*(a[0] - a[1])) / 2 + 2, cap_style="flat"))
    return L


def relief(i, j):
    """Les 513 x 513 hauteurs d'un pavé, ligne 0 au nord : MNT lissé, lits creusés, berges en pente douce pour que la rive reste nette, raccord au bord de BO."""
    x0, y0 = coin(i, j); M = 32; l = C // 2 + 2 * M; X0, Y1 = x0 - 2 * M, y0 + C + 2 * M; a = brut = ndi.gaussian_filter(mnt(X0, Y1, l, l), 1.1); H = EAU["h"]; b = shapely.box(X0, Y1 - 2 * l, X0 + 2 * l, Y1); xx = X0 + 2 * np.arange(l) + 1
    def signe(L): m = dessin(L, X0, Y1, l, l, 2) > 0; return None if not m.any() else ndi.gaussian_filter(np.where(m, -ndi.distance_transform_edt(m) + .5, ndi.distance_transform_edt(~m) - .5).astype("f4") * 2, .8)
    s = signe([union([H["loire"].intersection(b)])])
    if s is not None: z = NIV + delta(xx)[None]; a = np.where(s > 0, np.where(s < 24, np.minimum(a, z + .45 * s), a), np.maximum(FOND, np.minimum(z + .35 * s, np.maximum(a, z + .35 * s))))
    s = signe([H["autres"][k][0] for k in EAU["arbre"].query(b)])
    if s is not None: yy = Y1 - 2 * np.arange(l) - 1; gx, gy = np.meshgrid(xx, yy); z = lire(EAU["niv"], gx, gy, 8); a = np.where(s > 0, np.where(s < 16, np.minimum(a, z + .06 + .4 * s), a), np.maximum(z - 2.5, z + .4 * s - .05))
    if EAU["rampes"]: m = dessin(EAU["rampes"], X0, Y1, l, l, 2) > 0; a = np.where(m, np.maximum(a, brut), a)
    t = np.arange(N + 1) * PAS; gx, gy = np.meshgrid(x0 + t, y0 + C - t); h = ndi.map_coordinates(a, [(Y1 - gy) / 2 - .5, (gx - X0) / 2 - .5], order=1)
    mouille = dessin([H["loire"], H["vases"], *(H["autres"][k][0] for k in EAU["arbre"].query(b))], x0 - PAS / 2, y0 + C + PAS / 2, N + 1, N + 1, PAS) > 0 if -1 <= i <= 4 and -1 <= j <= 4 else None
    for k, ligne, d, c, u in (("o", i == -1 and 0 <= j < 4, x0 + C - gx, 1, gy[:, 0]), ("e", i == 4 and 0 <= j < 4, gx - x0, 1, gy[:, 0]), ("s", j == -1 and 0 <= i < 4, y0 + C - gy, 0, gx[0]), ("n", j == 4 and 0 <= i < 4, gy - y0, 0, gx[0])):
        if not ligne: continue
        b_ = cote(EAU["bord"][k], c, u); e = b_ - {"o": h[:, -1], "e": h[:, 0], "s": h[0], "n": h[-1]}[k]; g = quais(EAU["bord"][k], c); lon = np.full(len(u), 45.); lit = b_ == FOND
        if lit.any(): lon[lit] = np.clip(5 * np.abs(u[lit, None] - g[None]).min(1), 45, 250)      # dans un lit aussi, le fond part de celui de BO, sans banc ni barrage en travers ; loin du quai il rejoint le relief plus lentement : la rive passe en biais d'un tracé à l'autre
        h = h + np.clip(1 - d / np.where(mouille, lon[:, None] if c else lon[None], 45.), 0, 1) * (e[:, None] if c else e[None])
    return h


EAU = {}
def _eau():
    if not EAU: H = garde("eau.pkl", hydro); EAU.update(h=H, niv=garde("niveaux.pkl", niveaux), tol=garde("finesse.pkl", finesse), bord=garde("bord.pkl", bord), rampes=rampes(), arbre=shapely.STRtree([g for g, _ in H["autres"]]))


def _sol(ij):
    _eau(); i, j = ij; x0, y0 = coin(i, j); h = relief(i, j); t = np.arange(N + 1) * PAS; gx, gy = np.meshgrid(x0 + t, y0 + C - t); r = []
    pres = dessin(EAU["rampes"], x0 - PAS / 2, y0 + C + PAS / 2, N + 1, N + 1, PAS) > 0
    for k in ("fin", "loin"):
        tol = lire(EAU["tol"][k], gx, gy, 8, ordre=0).astype("f4"); tol[pres] = np.minimum(tol[pres], .15 if k == "fin" else 1); colle = .06 if k == "fin" else .5
        if 0 <= j < 4 and i in (-1, 4): tol[:, -1 if i < 0 else 0] = colle
        if 0 <= i < 4 and j in (-1, 4): tol[0 if j < 0 else -1] = colle
        r.append(arbre(h, tol))
    return ij, r, float(h.min()), float(h.max())


def _dedans(): U = shapely.union_all([g for _, g in communes()]); shapely.prepare(U); return {(i, j) for i, j in PAVES if U.intersects(shapely.box(*coin(i, j), coin(i, j)[0] + C, coin(i, j)[1] + C))}


def note(**k):                                                       # complète metropole.json sans perdre ce que les autres étapes y ont mis
    f = S + "metropole.json"; a = json.load(open(f)) if os.path.exists(f) else {"t": C, "x0": BO[0], "y0": BO[1], "boite": NM, "paves": {}}; p = k.pop("paves", {}); a.update(k)
    for n, v in p.items(): a["paves"].setdefault(n, {}).update(v)
    o = json.dumps(a, ensure_ascii=False, separators=(",", ":"), default=float); open(f, "w").write(o)


def ecrit(nom, o): open(S + nom, "wb").write(gzip.compress(o, 9)); return os.path.getsize(S + nom)


def sol():
    _eau(); D = _dedans(); G, P, ko, nt = [], {}, 0, [0, 0]
    with get_context("fork").Pool(3) as p:
        for (i, j), (f, g), a, b in p.imap(_sol, PAVES, chunksize=4):
            n = f"{i}_{j}"; P[n] = {"i": i, "j": j, "bas": round(a, 1), "haut": round(b, 1), "loin": [sum(map(len, G)), len(g[0])]}; G.append(g[0]); nt[0] += g[1]
            if (i, j) in D: ko += ecrit(f"sol_{n}.bin", f[0]); nt[1] += f[1]; P[n].update(dedans=1, tri=f[1])
    k = ecrit("sol_loin.bin", b"".join(G)); s = np.concatenate([v.reshape(-1, 6) for v in EAU["bord"].values()]); m = ecrit("couture.bin", np.round(s * [4, 4, 50, 4, 4, 50]).astype("<i2").tobytes())
    note(paves=P, bilan_sol={"paves": len(PAVES), "dans_les_communes": len(D), "triangles_loin": nt[0], "triangles_fins": nt[1]}); dit(len(PAVES), "pavés dont", len(D), "dans les communes ;", nt[0], "triangles de loin,", k // 1024, "Ko ;", nt[1], "triangles fins,", ko // 1024, "Ko ; couture", m // 1024, "Ko")


# ---------------------------------------------------------------- 2. la photo
SOURCES = [("ortho_nm_4m", 328000, 6705000, 4), ("ortho_loire_2m", 348000, 6694000, 2), ("ortho_erdre_2m", 353000, 6705000, 2), ("ortho_sevre_2m", 355500, 6687500, 2)]


def source(k):                                                       # l'image dépliée une fois sur le disque, lue ensuite par fenêtres
    f = W + SOURCES[k][0] + ".npy"
    if not os.path.exists(f): np.save(f, np.asarray(Image.open("data/nm/" + SOURCES[k][0] + ".jpg").convert("RGB")))
    return np.load(f, mmap_mode="r")


def teinte(A, we):                                                   # le même traitement que la photo de BO (alentour_ile.photo) : ombres relevées, gains, un peu de couleur ; l'eau unie
    A = (A.astype("f4") / 255) ** 2.2; lum = A.mean(-1); omb = np.clip((.075 - lum) / .05, 0, 1) * np.clip((A[..., 2] / (A[..., 0] + .004) - 1.05) / .35, 0, 1) * np.clip((A[..., 2] / (A[..., 1] + .004) - .95) / .15, 0, 1) * ~we
    A = A * (1 + omb[..., None] * np.array([2.2, 1.7, 1.], "f4")) * np.array(json.load(open("data/jumeau/ile/essai_sol/gains.json")), "f4"); A[we] = (np.array([44, 52, 50]) / 255) ** 2.2; lu = A.mean(-1, keepdims=True); return np.clip(lu + (A - lu) * 1.1, 0, 1)


def terne(A, x0, y1, pas):                                           # hors des 24 communes : moins de couleur et de contraste, de plus en plus vers l'horizon
    h, l = A.shape[:2]; m = EAU["loin_des_communes"]; gx, gy = np.meshgrid(x0 + pas * (np.arange(l) + .5), y1 - pas * (np.arange(h) + .5)); d = lire(m, gx, gy, 16); k = np.clip(d / 30, 0, 1) * np.clip(.62 + d / 12000, 0, .9)
    g = A.mean(-1, keepdims=True); return A + ((.35 * g + .65 * np.array([.155, .165, .15], "f4")) - A) * k[..., None]


def fenetre(x0, y1, h, l, pas, fines=True):                           # la photo traitée d'une fenêtre, et si une source à 2 m la couvre en partie
    out = np.zeros((h, l, 3), "u1"); vu = False
    for k, (_, X, Y, p) in enumerate(SOURCES[:4 if fines else 1]):
        a = source(k); u = (x0 + O[0] - X) / p, (Y - O[1] - y1) / p; r = pas / p; i0, i1, j0, j1 = int(np.floor(u[0])), int(np.ceil(u[0] + l * r)), int(np.floor(u[1])), int(np.ceil(u[1] + h * r)); I, J = np.clip(np.arange(i0, i1 + 1), 0, a.shape[1] - 1), np.clip(np.arange(j0, j1 + 1), 0, a.shape[0] - 1)
        x, y = X - O[0] + p * a.shape[1], Y - O[1] - p * a.shape[0]; ox = np.clip([(X - O[0] - x0) / pas, (x - x0) / pas], 0, l).round().astype(int); oy = np.clip([(y1 - Y + O[1]) / pas, (y1 - y) / pas], 0, h).round().astype(int)
        if k and (ox[1] - ox[0] < 2 or oy[1] - oy[0] < 2): continue
        im = np.asarray(Image.fromarray(np.asarray(a[J[0]:J[-1] + 1])[J - J[0]][:, I]).resize((l, h), Image.LANCZOS, box=(u[0] - i0, u[1] - j0, u[0] - i0 + l * r, u[1] - j0 + h * r)))
        if k == 0: out[:] = im
        else: out[oy[0]:oy[1], ox[0]:ox[1]] = im[oy[0]:oy[1], ox[0]:ox[1]]; vu = True
    H = EAU["h"]; b = shapely.box(x0, y1 - h * pas, x0 + l * pas, y1); we = dessin([union([H["loire"].intersection(b)]), *[H["autres"][k][0] for k in EAU["arbre"].query(b)]], x0, y1, h, l, pas) > 0; return teinte(out, we), vu


def _loin(): d = dessin([g for _, g in communes()], NM[0], NM[3], 1800, 2700, 16) == 0; return (ndi.distance_transform_edt(d) * 16).astype("f4")


def _photo(ij):
    i, j = ij; x0, y0 = coin(i, j); r = []
    for c in (1024, 640):
        A, vu = fenetre(x0, y0 + C, c, c, C / c)
        if c == 1024 and not vu: continue
        A = terne(A, x0, y0 + C, C / c); f = f"{S}photo_{i}_{j}_{c}.webp"; Image.fromarray((255 * A ** (1 / 2.2)).round().astype("u1")).save(f, quality=78, method=6); r.append((c, os.path.getsize(f)))
    return ij, r


def photo():
    _eau(); EAU["loin_des_communes"] = garde("loin_des_communes.pkl", _loin); [source(k) for k in range(4)]; P, ko = {}, {640: 0, 1024: 0}
    l, h = 3072, 2048; A = terne(fenetre(NM[0], NM[3], h, l, 43200 / l, False)[0], NM[0], NM[3], 43200 / l); Image.fromarray((255 * A ** (1 / 2.2)).round().astype("u1")).save(S + "large.webp", quality=70, method=6); dit("photo large", os.path.getsize(S + "large.webp") // 1024, "Ko"); del A
    with get_context("fork").Pool(3) as p:
        for (i, j), r in p.imap_unordered(_photo, sorted(_dedans())): P[f"{i}_{j}"] = {"photos": sorted(c for c, _ in r)}; [ko.__setitem__(c, ko[c] + o) for c, o in r]
    note(paves=P); dit(len(P), "pavés ;", {c: f"{v / 1e6:.1f} Mo" for c, v in ko.items()}, sum(1024 in v["photos"] for v in P.values()), "pavés à 2 m")


# ---------------------------------------------------------------- 3. les nappes d'eau
def nappe(g, z, dalle=C, bande=None):
    """Un polygone coupé par pavés (et par bandes de 250 m quand sa surface penche), en triangles : [(pavé, sommets x y z, indices)]."""
    r = []
    for p in polys(g):
        b = p.bounds
        for i in range(int((b[0] - BO[0]) // C), int((b[2] - BO[0]) // C) + 1):
            for j in range(int((b[1] - BO[1]) // C), int((b[3] - BO[1]) // C) + 1):
                x0, y0 = coin(i, j); V, I = [], []; n = 0
                for u in range(C // bande if bande else 1):
                    for w in range(C // bande if bande else 1):
                        c = bande or C; q = p.intersection(shapely.box(x0 + c * u, y0 + c * w, x0 + c * u + c, y0 + c * w + c))
                        for s in polys(q):
                            t = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(s))).reshape(-1, 4, 2)[:, :3]
                            if not len(t): continue
                            t = np.where((croix(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) < 0)[:, None, None], t[:, ::-1], t); a, inv = np.unique(t.reshape(-1, 2).round(2), axis=0, return_inverse=True); V.append(a); I.append(inv.ravel() + n); n += len(a)
                if n: V = np.concatenate(V); r.append(((i, j), np.c_[V, z(V[:, 0], V[:, 1])], np.concatenate(I)))
    return r


def drape(g, niveau):
    """L'eau dans la bande de BO hors de FEN : le relief grossier y passe par endroits plusieurs mètres au-dessus de la rivière ; l'eau est alors peinte dessus, 12 cm plus haut. À reprendre dans alentour_ile.py en creusant ce lit."""
    q = np.load("data/jumeau/ile/ile/alentour_sol.npz"); T = q["v"].astype("f8")[q["f"]]; T = T[croix(T[:, 1, :2] - T[:, 0, :2], T[:, 2, :2] - T[:, 0, :2]) > .01]; P = shapely.polygons(T[:, :, :2]); r = []
    for k in shapely.STRtree(P).query(g, predicate="intersects"):
        a, b, c = T[k]; n = np.cross(b - a, c - a); r += nappe(shapely.intersection(P[k], g), lambda x, y: np.clip(a[2] - (n[0] * (x - a[0]) + n[1] * (y - a[1])) / n[2] + .12, niveau, niveau + 12))
    return r


def eau():
    """uint32 nappes ; pour chacune : int16 genre (0 Loire, 1 Sèvre, 2 autres), i, j, 0 ; uint32 sommets, indices ; puis, toutes nappes à la suite, x, y en int16 (1/10 m depuis le coin sud-ouest du pavé), z en int16 (1/100 m ; 1/100 au-dessus de 0), et les indices en uint16."""
    _eau(); H = EAU["h"]; bo, fen = shapely.box(*BO), shapely.box(*FEN); niv = lambda x, y: lire(EAU["niv"], x, y, 8); net = lambda g, r, s=.8: shapely.make_valid(shapely.simplify(g.buffer(r), s)); D = shapely.box(*NM).buffer(-420, join_style="mitre"); L = []      # l'eau s'arrête avec le relief, dans la brume du bord des données
    lo = shapely.difference(union([net(H["loire"], 6), net(H["vases"], 1)]), bo).intersection(D); est = shapely.box(BO[2], NM[1], NM[2], NM[3]); L += [(0, *q) for q in nappe(lo.intersection(est), lambda x, y: delta(x), bande=250)] + [(0, *q) for q in nappe(lo.difference(est), lambda x, y: 0 * x)]
    for g, z in H["autres"]:
        g = net(g, 4 if g.area > 4000 else 2.5).intersection(D)
        if z is not None: L += [(2, *q) for q in nappe(shapely.difference(g, bo), lambda x, y: 0 * x + z)] + [(2, *q) for q in drape(shapely.difference(g.intersection(bo), fen), z)]; continue
        g = shapely.difference(g, bo); aval = g.bounds[1] > -6000 and g.bounds[3] > -3400 and 1000 < g.bounds[0] < 7000 if not g.is_empty else False
        for q in nappe(g, niv, bande=125):
            v = q[1]; k = aval and np.median(v[:, 2]) < 3.2; L.append((1 if k else 2, q[0], np.c_[v[:, :2], np.maximum(v[:, 2] - RETENUE, 0) if k else v[:, 2]], q[2]))
    G = {}
    for k, ij, v, f in L: G.setdefault((k, *ij), []).append((v, f))
    A, X, Y, Z, F, ha = [struct.pack("<I", len(G))], [], [], [], [], [0, 0, 0]
    for (k, i, j), l in sorted(G.items()):
        n = np.cumsum([0] + [len(v) for v, _ in l]); v = np.concatenate([v for v, _ in l]); f = np.concatenate([f + d for (_, f), d in zip(l, n)]); assert len(v) < 65536; t = v[f].reshape(-1, 3, 3); ha[k] += abs(croix(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])).sum() / 2e4; A.append(struct.pack("<4h2I", k, i, j, 0, len(v), len(f))); v = np.round((v - [*coin(i, j), 0]) * [10, 10, 100]).astype("<i2"); X.append(v[:, 0]); Y.append(v[:, 1]); Z.append(v[:, 2]); F.append(f.astype("<u2"))
    k = ecrit("eau.bin", b"".join(A) + b"".join(np.concatenate(q).tobytes() for q in (X, Y, Z, F))); note(bilan_eau={"loire_ha": round(ha[0]), "sevre_ha": round(ha[1]), "autres_ha": round(ha[2]), "surfaces": len(H["autres"])}); dit(len(G), "nappes,", sum(map(len, X)), "sommets,", sum(map(len, F)) // 3, "triangles,", k // 1024, "Ko ; hectares :", [round(v) for v in ha])


# ---------------------------------------------------------------- 4. les bâtiments
USAGES = ["Indifférencié", "Résidentiel", "Annexe", "Commercial et services", "Industriel", "Agricole", "Sportif", "Religieux", "Serre", "Château", "Silo", "Autre"]


def emprises():
    """Les bâtiments de la BD TOPO dans les 24 communes et hors de BO (BO garde ceux dont le premier sommet y tombe, comme alentour_ile.py), lus en flux."""
    f = open("data/nm/batiments.geojson", "rb"); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ); D = b'{"type": "Feature", "id"'; i = m.find(D); P, R, NR, A = [], [], [], []; bilan = {"lus": 0, "projets": 0}
    while i >= 0:
        j = m.find(D, i + 10); s = m[i:j if j > 0 else len(m)]; q = json.JSONDecoder().raw_decode(s.decode())[0]; i = j; p = q["properties"]; bilan["lus"] += 1; g = q["geometry"]["coordinates"][0]; x, y = g[0][0][0] - O[0], g[0][0][1] - O[1]
        if BO[0] < x < BO[2] and BO[1] < y < BO[3]: continue
        if p["etat_de_l_objet"] == "En projet": bilan["projets"] += 1; continue
        r = [np.array(a, "f8")[:-1, :2] - O for a in g]; r = [r[0], *(a for a in r[1:] if shapely.Polygon(a).area > 60)]; P += r; R += [len(a) for a in r]; NR.append(len(r)); mn, mx = p["altitude_minimale_toit"], p["altitude_maximale_toit"]
        u = p["nature"] if p["nature"] in ("Serre", "Château", "Silo") else p["usage_1"]; A.append((-1 if p["hauteur"] is None else p["hauteur"], -1 if mn is None or mx is None else mx - mn, USAGES.index(u) if u in USAGES else 11, bool(p["construction_legere"]), (p["methode_d_acquisition_altimetrique"] or "").startswith("Interpolation")))
    P = np.concatenate(P); R = np.array(R); NR = np.array(NR); A = np.array(A, "f4"); d = np.r_[0, np.cumsum(R)]; pr = np.r_[0, np.cumsum(NR)]; p0 = P[d[pr[:-1]]]; dans = np.zeros(len(NR), bool); com = np.full(len(NR), -1, "i1")
    for k, (_, g) in enumerate(communes()): shapely.prepare(g); com[(com < 0) & shapely.contains_xy(g, p0[:, 0], p0[:, 1])] = k
    dit(bilan, len(NR), "hors de BO,", int((com >= 0).sum()), "dans les communes"); return {"p": P.astype("f4"), "d": d, "r": pr, "a": A, "com": com, "bilan": bilan}


def maison(p, faite, la):                                            # un contour coupé par l'axe du faîte : [A, …, B, …] et le rang de B, ou None si l'axe le coupe plus de deux fois
    r = shapely.get_coordinates(shapely.minimum_rotated_rectangle(shapely.Polygon(p)))[:4]
    if len(r) < 4: return None
    if np.linalg.norm(r[1] - r[0]) < np.linalg.norm(r[2] - r[1]): r = np.roll(r, -1, 0)
    c = r.mean(0); u = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0]); s = (p - c) @ np.array([-u[1], u[0]]); s = np.where(np.abs(s) < 1e-3, 1e-3, s); k = np.flatnonzero(np.sign(s) != np.sign(np.roll(s, -1)))
    if len(k) != 2: return None
    q = [p[a] + (p[(a + 1) % len(p)] - p[a]) * s[a] / (s[a] - s[(a + 1) % len(p)]) for a in k]; a, b = k; un = p[a + 1:b + 1]; deux = np.concatenate([p[b + 1:], p[:a + 1]]); return np.concatenate([[q[0]], un, [q[1]], deux]), len(un) + 1


def remplaces():                                                     # un point au milieu de chaque bâtiment que remplace un modèle Blender (emblemes_<nom>.json), pour l'ôter d'ici
    m = {c for f in glob.glob("data/jumeau/ile/ile/emblemes_*.json") for c in json.load(open(f))["masque"]}; f = "data/jumeau/brut/exterieurs/emprises.json"
    return [shapely.Polygon(q["rings"][0]).representative_point() for l in json.load(open(f)).values() for q in l if q["id"] in m] if os.path.exists(f) else []


def _bati(ij):
    """Un pavé : simplifie les contours, choisit les toits, lit la couleur sur la photo et le pied sur le relief."""
    i, j = ij; E = EAU["emp"]; x0, y0 = coin(i, j); K = EAU["par"].get(ij, []); out = [[], []]; n = dict(bat=0, supposee=0, interpolee=0, deux_pans=0, faite_mesure=0, plats=0, cours=0, petits=0)
    if not len(K): return ij, out, n
    M = 40; l = C // 2 + 2 * M; X0, Y1 = x0 - 2 * M, y0 + C + 2 * M; ph = (255 * fenetre(X0, Y1, l, l, 2)[0] ** (1 / 2.2)); z = ndi.gaussian_filter(mnt(X0, Y1, l, l), 1); ga = np.random.default_rng(1000 + 40 * i + j); L = []
    for k in K:
        r = [E["p"][E["d"][a]:E["d"][a + 1]].astype("f8") for a in range(E["r"][k], E["r"][k + 1])]; L.append((k, shapely.Polygon(r[0], r[1:])))
    lab = dessin([(g, q + 1) for q, (_, g) in enumerate(L)], X0, Y1, l, l, 2, t="i4"); ix = np.arange(1, len(L) + 1); cou = np.stack([ndi.median(ph[..., c], lab, ix) for c in range(3)], 1); absent = np.bincount(lab.ravel(), minlength=len(L) + 1)[1:] == 0
    for q, (k, g) in enumerate(L):
        g = g if g.is_valid else max(polys(shapely.make_valid(g)), key=lambda a: a.area, default=shapely.Polygon()); aire = g.area; h, fa, us, leg, itp = E["a"][k]; n["bat"] += 1
        if aire < 4: n["petits"] += 1; continue
        tol = .25 if aire < 400 else .5; s = shapely.simplify(g, tol)
        while len(s.exterior.coords) > 240: tol *= 1.5; s = shapely.simplify(g, tol)
        s = shapely.orient_polygons(s) if s.geom_type == "Polygon" and s.is_valid and s.area > 3 else shapely.orient_polygons(g.convex_hull); p = np.array(s.exterior.coords)[:-1]; T = [np.array(t.coords)[:-1] for t in s.interiors if 3 <= len(t.coords) - 1 < 250]; n["cours"] += len(T); sup = h <= 0
        if sup: h = 6. if aire > 300 else 3. if aire > 20 else 2.4; n["supposee"] += 1
        n["interpolee"] += int(itp and not sup)
        la = shapely.get_coordinates(shapely.minimum_rotated_rectangle(s))[:3]; co, lo = sorted([np.linalg.norm(la[1] - la[0]), np.linalg.norm(la[2] - la[1])]); m = None; B = 0; hf = 0
        if 24 < aire < 420 and not T and us in (0, 1, 2, 5) and not leg and h < 11 and aire / max(co * lo, 1) > .68 and not (fa >= 0 and fa < .5): m = maison(p, fa, co)
        if m and len(m[0]) < 250: p, B = m; mes = .5 <= fa <= 7; hf = float(np.clip(fa if mes else .32 * co, .6, .62 * co)); n["deux_pans"] += 1; n["faite_mesure"] += int(mes)
        else: n["plats"] += 1
        i_, j_ = np.clip((p[:, 0] - X0) / 2, 0, l - 1).astype(int), np.clip((Y1 - p[:, 1]) / 2, 0, l - 1).astype(int); pied = z[j_, i_].min(); h = max(h, min(z[j_, i_].max() - pied + 2, 9.)) if sup else h; c = ph[j_[0], i_[0]] if absent[q] else cou[q]; c = np.clip(c * ga.uniform(.95, 1.05), 38, 235)
        if any(g.contains(o) for o in EAU["hors"]): n["remplaces"] = n.get("remplaces", 0) + 1; continue
        out[0 if aire > 700 or h > 14 else 1].append((p - [x0, y0], [t - [x0, y0] for t in T], B, pied, h, hf, c, int(us) | (128 if sup else 64 if itp else 0)))
    return ij, out, n


def ecrit_bati(nom, L):
    """uint32 bâtiments, points, cours ; puis des colonnes : uint8 points du contour, cours, rang du second bout du faîte (0 : toit plat ; le premier bout est le point 0), usage (bit 7 : hauteur supposée ; bit 6 : hauteur interpolée par l'IGN), faîte (1/10 m) ;
    uint16 couleur du toit (5, 6, 5 bits), pied (1/10 m + 100), hauteur (1/10 m), octets bas puis hauts ; uint8 points de chaque cour ; et les points, contour puis cours, en écarts au précédent (1/10 m, signe replié), x puis y, octets bas puis hauts."""
    def cle(q): a, b = (np.clip(q[0][0] / 70, 0, 63)).astype(int); return sum(((a >> k & 1) << 2 * k) | ((b >> k & 1) << 2 * k + 1) for k in range(6))
    L = sorted(L, key=cle); u2 = lambda a: np.asarray(a).round().astype("<u2").view("u1").reshape(-1, 2).T.tobytes(); u1 = lambda a: np.asarray(a).round().astype("u1").tobytes(); pts = np.concatenate([a for q in L for a in (q[0], *q[1])]); d = np.diff(np.round(pts * 10).astype("i4"), axis=0, prepend=0); d = (d << 1) ^ (d >> 31); C_ = np.array([q[6] for q in L]); T = [len(t) for q in L for t in q[1]]
    return ecrit(nom, struct.pack("<3I", len(L), len(pts), len(T)) + u1([len(q[0]) for q in L]) + u1([len(q[1]) for q in L]) + u1([q[2] for q in L]) + u1([q[7] for q in L]) + u1([min(q[5] * 10, 255) for q in L]) + u2((C_[:, 0].astype(int) >> 3) << 11 | (C_[:, 1].astype(int) >> 2) << 5 | C_[:, 2].astype(int) >> 3) + u2([(q[3] + 100) * 10 for q in L]) + u2([q[4] * 10 for q in L]) + u1(T) + u2(d[:, 0]) + u2(d[:, 1]))


def bati():
    _eau(); E = EAU["emp"] = garde("emprises.pkl", emprises); [source(k) for k in range(4)]; p = E["p"][E["d"][E["r"][:-1]]]; ok = E["com"] >= 0; I, J = ((p[:, 0] - BO[0]) // C).astype(int), ((p[:, 1] - BO[1]) // C).astype(int); par = EAU["par"] = {}
    for k in np.flatnonzero(ok): par.setdefault((int(I[k]), int(J[k])), []).append(k)
    EAU["hors"] = remplaces()
    P, tot, ko = {}, {}, [0, 0]; [os.remove(S + f) for f in os.listdir(S) if f.startswith("bati_")]
    with get_context("fork").Pool(3) as pool:
        for (i, j), out, n in pool.imap_unordered(_bati, sorted(par, key=lambda q: -len(par[q]))):
            for k, v in n.items(): tot[k] = tot.get(k, 0) + v
            P[f"{i}_{j}"] = {"bati": [len(o) for o in out], "h": round(max([q[3] + q[4] + q[5] for o in out for q in o], default=0), 1)}
            for k, o in enumerate(out): ko[k] += ecrit_bati(f"bati_{i}_{j}_{k}.bin", o) if o else 0
    note(paves=P, usages=USAGES, bilan_bati={**tot, "grands": sum(v["bati"][0] for v in P.values()), "par_commune": {c: int((E["com"] == k).sum()) for k, (c, _) in enumerate(communes())}}); dit(tot, "| grands", sum(v["bati"][0] for v in P.values()), "|", [f"{v / 1e6:.2f} Mo" for v in ko])


# ---------------------------------------------------------------- 5. les arbres
def arbres():
    _eau(); m = np.load("data/nm/cosia_4m.npy", mmap_mode="r"); U = [g for _, g in communes()]; P, ko, n = {}, 0, 0
    for i, j in sorted(_dedans()):
        x0, y0 = coin(i, j); k = np.arange(1125) * 2 + 1; a = m[np.clip(((NM[3] - (y0 + C - k)) // 4).astype(int), 0, 7199)][:, np.clip(((x0 + k - NM[0]) // 4).astype(int), 0, 10799)] == 4; a &= (dessin(U, x0, y0 + C, 1125, 1125, 2) > 0) & (dessin([EAU["h"]["loire"]], x0, y0 + C, 1125, 1125, 2) == 0)      # pas d'arbre dans le lit
        f = ndi.map_coordinates(ndi.uniform_filter(a.astype("f4"), 5), [g.ravel() for g in np.meshgrid((np.arange(250) + .5) * 4.5 - .5, (np.arange(250) + .5) * 4.5 - .5, indexing="ij")], order=1).reshape(250, 250); q = np.round(f * 3).astype("u1"); s = int((q > 0).sum())
        if s: ko += ecrit(f"arbres_{i}_{j}.bin", q.tobytes()); n += s; P[f"{i}_{j}"] = {"arbres": s}
    note(paves=P, bilan_arbres={"cases": n}); dit(n, "cases d'arbres en", len(P), "pavés,", ko // 1024, "Ko")


# ---------------------------------------------------------------- 6. contrôle
def controle():
    A = json.load(open(S + "metropole.json")); f = {n: os.path.getsize(S + n) for n in os.listdir(S)}; g = lambda d: sum(v for n, v in f.items() if n.startswith(d)) / 1e6; tot = sum(f.values()) / 1e6; un = lambda n: gzip.open(S + n).read(); ok = []
    def dit_(nom, v, c): ok.append(bool(c)); print(("  ✓ " if c else "  ✗ ") + nom, v)
    dit_("poids", {d: f"{g(d):.2f} Mo" for d in ("sol_loin", "sol_", "large", "photo_", "eau", "bati_", "arbres_", "couture", "metropole")} | {"total": f"{tot:.1f} Mo"}, tot < 45); p = sum(f[n] for n in ("metropole.json", "sol_loin.bin", "couture.bin", "large.webp", "eau.bin")) / 1e6; dit_("premier affichage", f"{p:.2f} Mo", p < 2.5)
    manque = [n for n, v in A["paves"].items() for x in ([f"sol_{n}.bin"] if v.get("dedans") else []) + [f"photo_{n}_{c}.webp" for c in v.get("photos", [])] + [f"bati_{n}_{k}.bin" for k, c in enumerate(v.get("bati", [])) if c] + ([f"arbres_{n}.bin"] if v.get("arbres") else []) if x not in f]; dit_("fichiers annoncés et absents", manque[:5], not manque)
    _eau(); n = 0; ec = []
    for i, j in [(-1, 1), (4, 2), (2, -1), (1, 4), (-6, 2), (6, 5)]: e = np.abs(decode(un(f"sol_{i}_{j}.bin")) - relief(i, j)); ec.append(np.percentile(e, [50, 95, 99.9]).round(2).tolist())
    dit_("relief fin, écart au MNT travaillé (m, à 50, 95 et 99,9 %)", ec, max(e[1] for e in ec) < 1.3); e, pic, lit = raccord(un); dit_("raccord, tout le tour de BO, un point tous les 2 m (m, à 50, 95 et 100 %)", (np.percentile(e[~pic], [50, 95, 100]).round(2).tolist(), "; dont les lits", round(float(e[lit & ~pic].max()), 2), ";", int(pic.sum()) * 2, "m laissés, à une maille d'un quai à pic"), np.percentile(e[~pic], 95) < .07 and e[~pic].max() < .25)
    for n_, v in A["paves"].items():
        for k, c in enumerate(v.get("bati", [])):
            if c: q = struct.unpack("<3I", un(f"bati_{n_}_{k}.bin")[:12])[0]; n += q; ok.append(q == c)
    e = enfouis(A, un); print("  · bâtiments dont le sol dessiné atteint la gouttière à un coin au moins :", e)
    B = A["bilan_bati"]; dit_("bâtiments", (n, "écrits ;", B["petits"], "de moins de 4 m² laissés ; hauteur supposée", B["supposee"], f"({100 * B['supposee'] / B['bat']:.1f} %)"), n + B["petits"] == B["bat"]); print("tout est cohérent" if all(ok) else "ÉCARTS À REGARDER"); return 0 if all(ok) else 1


def enfouis(A, un):                                                  # sur ce que la page dessine : contours simplifiés, relief fin déplié ; [hauteur de la BD TOPO, hauteur supposée], puis les mêmes avec 30 cm de marge
    r = np.zeros((2, 2), int)
    for n_, v in A["paves"].items():
        z = decode(un(f"sol_{n_}.bin")) if any(v.get("bati", [])) else None
        for k, c in enumerate(v.get("bati", [])):
            if not c: continue
            b = un(f"bati_{n_}_{k}.bin"); n, np_, nt = struct.unpack("<3I", b[:12]); o = 12
            def u1(m): nonlocal o; a = np.frombuffer(b, "u1", m, o); o += m; return a.astype("i4")
            u2 = lambda m: (lambda a: a[:m] | a[m:] << 8)(u1(2 * m)); NP, NC, _, US, _ = (u1(n) for _ in range(5)); _, PI, HA = (u2(n) for _ in range(3)); T = u1(nt); x, y = (np.cumsum((d >> 1) ^ -(d & 1)) / 10 for d in (u2(np_), u2(np_)))
            d = np.r_[0, np.cumsum(T)]; q = np.r_[0, np.cumsum(NC)]; L = NP + d[q[1:]] - d[q[:-1]]; a = np.r_[0, np.cumsum(L)[:-1]]; h = ndi.map_coordinates(z, [(C - y) / PAS, x / PAS], order=1, mode="nearest"); haut = np.array([h[i:i + m].max() for i, m in zip(a, NP)]); e = haut - (PI - 1000 + HA) / 10
            for m in (0, 1): r[m] += [int(((e >= -.3 * m) & (US < 128)).sum()), int(((e >= -.3 * m) & (US > 127)).sum())]
    return r.tolist()


def raccord(un):                                                     # écart entre le bord de BO et le relief d'ici, sur les 36 km du tour ; pic : à moins d'une maille (4,4 m) d'un quai ; lit : au fond de la Loire ou de la Sèvre
    E, F, L = [], [], []; t = np.arange(N + 1) * PAS
    for k, c, l in (("o", 1, [(-1, j) for j in range(4)]), ("e", 1, [(4, j) for j in range(4)]), ("s", 0, [(i, -1) for i in range(4)]), ("n", 0, [(i, 4) for i in range(4)])):
        q = quais(EAU["bord"][k], c)
        for i, j in l:
            z = decode(un(f"sol_{i}_{j}.bin")); x0, y0 = coin(i, j); u = (y0 if c else x0) + np.arange(1, C, 2.); v = np.interp(u, (y0 if c else x0) + t, {"o": z[::-1, -1], "e": z[::-1, 0], "s": z[0], "n": z[-1]}[k]); b = cote(EAU["bord"][k], c, u); E.append(np.abs(b - v)); L.append(b == FOND); F.append(np.abs(u[:, None] - q[None]).min(1) < PAS if len(q) else np.zeros(len(u), bool))
    return np.concatenate(E), np.concatenate(F), np.concatenate(L)


def decode(b):                                                       # relit « arbre() » et remplit les 513 x 513 hauteurs par triangles : ce que la page dessine
    nb, nr, *c = struct.unpack("<2I4h", b[:16]); o = 16 + (nb + 7) // 8; bits = np.unpackbits(np.frombuffer(b, "u1", o - 16, 16), bitorder="little"); r = np.frombuffer(b, "u1", 2 * nr, o).reshape(2, -1).astype("i4"); r = r[0] | r[1] << 8; return _decode(bits, (r >> 1) ^ -(r & 1), np.array(c, "i4"), N) / 20


@njit(cache=True)
def _decode(bits, res, c, n):
    z = np.zeros((n + 1, n + 1), np.float32); q = np.zeros((n + 1, n + 1), np.int32); q[0, 0], q[0, n], q[n, 0], q[n, n] = c[0], c[1], c[2], c[3]; vu = np.zeros((n + 1, n + 1), np.uint8); nb = nr = 0; pile = [(n, n, 0, 0, 0, n), (0, 0, n, n, n, 0)]
    while pile:
        ax, ay, bx, by, cx, cy = pile.pop(); mx, my = (ax + bx) >> 1, (ay + by) >> 1
        if abs(ax - cx) + abs(ay - cy) > 1:
            if not vu[my, mx]:
                vu[my, mx] = 1 if bits[nb] else 2; nb += 1
                if vu[my, mx] == 1: q[my, mx] = ((q[ay, ax] + q[by, bx]) >> 1) + res[nr]; nr += 1
            if vu[my, mx] == 1: pile.append((bx, by, cx, cy, mx, my)); pile.append((cx, cy, ax, ay, mx, my)); continue
        D = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        for y in range(min(ay, by, cy), max(ay, by, cy) + 1):
            for x in range(min(ax, bx, cx), max(ax, bx, cx) + 1):
                u, v = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / D, ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / D
                if u >= -1e-9 and v >= -1e-9 and u + v <= 1 + 1e-9: z[y, x] = u * q[ay, ax] + v * q[by, bx] + (1 - u - v) * q[cy, cx]
    return z


if __name__ == "__main__":
    os.makedirs(W, exist_ok=True); os.makedirs(S, exist_ok=True); F = {"sol": sol, "photo": photo, "eau": eau, "bati": bati, "arbres": arbres, "controle": controle}
    if set(sys.argv[1:]) - {*F, "tout"}: sys.exit("étape inconnue ; au choix : " + ", ".join(F) + ", tout")
    r = [F[e]() for e in (list(F) if sys.argv[1:] in ([], ["tout"]) else sys.argv[1:])]; sys.exit(r[-1] or 0)
