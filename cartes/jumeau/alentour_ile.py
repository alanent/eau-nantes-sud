"""La version légère de toute l'île et de ses alentours : ce que la page montre au loin, et partout où un carré détaillé n'est pas chargé.
    .venv/bin/python -I cartes/jumeau/alentour_ile.py images sol photo bati arbres      (chaque étape relit les précédentes ; « tout » les fait toutes)
Repère île : mètres depuis (354500, 6688350), x est, y nord, z altitude. Tout est rangé par morceau : un carré de preparer.CADRES, ou « dehors_<i> », pavé de 1250 m.
Lit aussi, dans chaque carré déjà calculé, bati.npz (vrais toits), sol.npz et eau.json (bord et rive exacts) : relancer sol, photo, bati, arbres quand il y en a de nouveaux.
Sort dans data/jumeau/ile/ile/ :
    alentour_sol.npz    v (x, y, z), f (triangles rangés par morceau), uv (sur alentour.jpg, v = 0 au sud) ; terrain entier, quais verticaux, lit de la Loire à -4 m
    alentour_eau.json   niveau et polygones de la Loire, d'un seul tenant sous les carrés ; autres = [{niveau, polygones}] : bassins et canaux, où le sol passe 40 cm sous l'eau
    alentour.jpg, alentour_ile_0.jpg, alentour_ile_1.jpg    photos ; leur emprise est dans alentour.json, nord en haut
    alentour_bati.npz   tri (n, 3, 3), couleur (n, 3), toit (0 mur, 1 toit), morceau (n), origine (n) : 1 LiDAR, 0 BD TOPO
    alentour_bati.bin   les mêmes triangles, compressés (gzip), sans normales : la page les déplie et calcule les normales de face. uint32 taille de l'en-tête,
                        JSON {pas, groupes G, sommets N, indices K, morceaux: [{m, g, ng, v, i}]}, puis colonne après colonne : int32 x, y, z (G) origine de groupe en « pas » ;
                        int16 dx, dy, dz (N) ; uint8 r, v, b, toit, nombre de sommets, nombre de triangles (G) ; uint8 indices (K), dans le groupe. Groupes à la suite ; g, v, i : début du morceau
    arbres_loin.npz     a = x, y, pied, hauteur, rayon, teinte 0 à 1 (0 sombre et bleuté, 1 clair et jaune) ; morceau ; forme 0 feuillu, 1 conifère, 2 en colonne ; couleur (r, v, b) lue sur la photo, éclaircie de 20 % (elle compte les ombres du houppier)
    arbres_loin.bin     le même, 12 octets par arbre rangés par champ : int16 x, y (1/4 m), int16 pied (1/20 m), uint8 hauteur (1/4 m), rayon (1/8 m), forme, r, v, b
    alentour.json       boite, photos, morceaux_sol [{m, a, n}], morceaux_bati et morceaux_arbres (noms, dans l'ordre des numéros), bilans"""
import gzip, io, json, os, struct, sys, time, urllib.request
import numpy as np, rasterio, rasterio.features, shapely, shapely.ops
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import Delaunay, cKDTree
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, HORS, batiments, plans, proprietaire
Image.MAX_IMAGE_PIXELS = None

O = np.array([354500., 6688350.]); S = D + "ile/"; W = S + "brut/"; os.makedirs(W, exist_ok=True); FOND, NIV = -4., 2.23; NM = np.array([328000, 6676200, 6705000])
BO = (-3300, -3350, 5700, 5650); FEN = (-2500, -3350, 4500, 4650)                                # l'emprise ; la fenêtre du relief à 50 cm
CAR = {n: (b[0] - O[0], b[1] - O[1], b[2] - O[0], b[3] - O[1]) for n, b in CADRES.items() if n not in HORS}; NOMS = list(CAR); CARRES = shapely.union_all([shapely.box(*b) for b in CAR.values()])
XP, YP = [-3300, -2000, -750, 500, 1750, 3000, 4250, 5700], [-3350, -2750, -1250, 0, 1250, 2750, 4250, 5650]; PAVES = [(x0, y0, x1, y1) for y0, y1 in zip(YP, YP[1:]) for x0, x1 in zip(XP, XP[1:])]; BORDS = {n: (b[0] - O[0], b[1] - O[1], b[2] - O[0], b[3] - O[1]) for n in HORS for b in [CADRES[n]] if b[0] - O[0] < BO[2] and b[2] - O[0] > BO[0] and b[1] - O[1] < BO[3] and b[3] - O[1] > BO[1]}
MORCEAUX = NOMS + [f"dehors_{i}" for i in range(len(PAVES))] + list(BORDS)      # BORDS : carrés à cheval sur le bord de l'emprise ; leurs bâtiments et leurs arbres légers ont leur morceau, leur sol est effacé par la page
BOITES = dict(zip(MORCEAUX, [list(map(float, b)) for b in (*CAR.values(), *PAVES, *BORDS.values())]))
PHOTOS = [("alentour.jpg", BO, 4096), ("alentour_ile_0.jpg", (-750, -1250, 1750, 1250), 4096), ("alentour_ile_1.jpg", (1750, -1250, 4250, 1250), 4096),
          ("alentour_nord_0.jpg", (-1250, 1250, 1250, 2750), 4096), ("alentour_nord_1.jpg", (1250, 1250, 3750, 2750), 4096), ("alentour_nord_2.jpg", (250, 2750, 2750, 4250), 4096), ("alentour_ouest.jpg", (-2000, -1250, -750, 1250), 2048), ("alentour_reze_0.jpg", (-2000, -2750, 500, -1250), 4096), ("alentour_reze_1.jpg", (500, -2750, 3000, -1250), 4096)]
croix = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]
t0 = time.time(); dit = lambda *a: print(f"[{time.time() - t0:4.0f} s]", *a, flush=True)


def morceau(p, bords=False):                                        # le morceau où tombe chaque point
    m = np.full(len(p), -1)
    if bords:
        for n, b in BORDS.items(): m[(p[:, 0] >= b[0]) & (p[:, 0] <= b[2]) & (p[:, 1] >= b[1]) & (p[:, 1] <= b[3])] = MORCEAUX.index(n)
    for k, b in enumerate([*CAR.values(), *PAVES]): m[(m < 0) & (p[:, 0] >= b[0]) & (p[:, 0] <= b[2]) & (p[:, 1] >= b[1]) & (p[:, 1] <= b[3])] = k
    return m


def dessin(g, b, pas, val=None):                                    # géométries -> masque (ou étiquettes), ligne 0 au nord
    h, l = round((b[3] - b[1]) / pas), round((b[2] - b[0]) / pas); g = list(np.atleast_1d(g)); L = [(q, 1 if val is None else int(v)) for q, v in zip(g, val if val is not None else g) if not q.is_empty]
    a = rasterio.features.rasterize(L, (h, l), transform=rasterio.transform.from_origin(b[0], b[3], pas, pas), dtype="u1" if val is None else "i4") if L else np.zeros((h, l), "u1"); return a > 0 if val is None else a


def lire(a, p, b, pas, ordre=1): return ndi.map_coordinates(a, [(b[3] - p[:, 1]) / pas - .5, (p[:, 0] - b[0]) / pas - .5], order=ordre, mode="nearest")


def comble(a, trou):                                                # surface tendue sur les trous, partie du plus proche voisin connu
    v = a[tuple(ndi.distance_transform_edt(trou, return_distances=False, return_indices=True))].astype("f4")
    for s in (16, 8, 4, 2, 1): v = np.where(trou, ndi.gaussian_filter(v, s), a)
    return v


# ---------------------------------------------------------------- 1. ce qui vient de l'IGN en plus : photo, nature du sol, hauteur des arbres
def wms(couche, b, l, h, fmt="image/png"):
    u = f"https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&STYLES=&CRS=EPSG:2154&FORMAT={fmt}&LAYERS={couche}&BBOX={b[0] + O[0]},{b[1] + O[1]},{b[2] + O[0]},{b[3] + O[1]}&WIDTH={l}&HEIGHT={h}"
    for k in range(6):
        try: time.sleep(1.1); return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=120).read()
        except Exception as e: dit("attente :", str(e)[:80]); time.sleep(3 * 2 ** k)
    raise SystemExit("abandon : " + couche)


def mosaique(couche, b, l, h, nx, ny, fmt="image/png"):              # une grande image en nx x ny demandes
    im = None; X, Y = [round(l * i / nx) for i in range(nx + 1)], [round(h * j / ny) for j in range(ny + 1)]; px, py = (b[2] - b[0]) / l, (b[3] - b[1]) / h
    for i in range(nx):
        for j in range(ny):
            d = wms(couche, (b[0] + X[i] * px, b[3] - Y[j + 1] * py, b[0] + X[i + 1] * px, b[3] - Y[j] * py), X[i + 1] - X[i], Y[j + 1] - Y[j], fmt)
            if "tiff" in fmt:
                with rasterio.open(io.BytesIO(d)) as r: a = r.read(1)
            else: a = np.asarray(Image.open(io.BytesIO(d)).convert("RGB"))
            if im is None: im = np.zeros((h, l, *a.shape[2:]), a.dtype)
            im[Y[j]:Y[j + 1], X[i]:X[i + 1]] = a
    return im


def etendu(l, h):                                                   # l'emprise a grandi : on garde ce qui est déjà là et on ne demande que la bande du nord ; « cadre.json » dit de quelle emprise date ce qui est sur le disque
    f = W + "cadre.json"; v = json.load(open(f)) if os.path.exists(f) else [-3300, -3350, 5700, 3650]
    if v != list(BO):
        assert v[:3] == list(BO[:3]) and v[3] < BO[3], "seul le nord s'étend tout seul"; b, k = (BO[0], v[3], BO[2], BO[3]), BO[3] - v[3]; ny = -(-k // 2500)
        for e in ("emprises.npz", "alentour.png", "alentour.npy"): os.path.exists(W + e) and os.remove(W + e)
        if os.path.exists(W + "cosia.png"):
            a = np.asarray(Image.open(W + "cosia.png").convert("RGB"))
            if a.shape[0] < h: Image.fromarray(np.concatenate([mosaique("IGNF_COSIA_2024-2026", b, l, k, 4, ny), a])).save(W + "cosia.png"); dit("nature du sol, bande du nord")
        if os.path.exists(W + "mnh.npy"):
            a = np.load(W + "mnh.npy")
            if a.shape[0] < h: n = mosaique("IGNF_LIDAR-HD_MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", b, l, k, 4, ny, "image/geotiff"); np.save(W + "mnh.npy", np.concatenate([np.where((n > -5) & (n < 120), n, 0).astype("f2"), a])); dit("hauteurs, bande du nord")
    json.dump(list(BO), open(f, "w"))


def images():
    etendu(BO[2] - BO[0], BO[3] - BO[1])
    for f, b, l in PHOTOS:
        o = W + f.replace(".jpg", ".png"); h = round(l * (b[3] - b[1]) / (b[2] - b[0]))
        if not os.path.exists(o): Image.fromarray(mosaique("HR.ORTHOIMAGERY.ORTHOPHOTOS", b, l, h, 2, 2)).save(o); dit(o)
    l, h = BO[2] - BO[0], BO[3] - BO[1]
    if not os.path.exists(W + "cosia.png"): Image.fromarray(mosaique("IGNF_COSIA_2024-2026", BO, l, h, 4, 3)).save(W + "cosia.png"); dit("nature du sol")
    if not os.path.exists(W + "mnh.npy"): a = mosaique("IGNF_LIDAR-HD_MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93", BO, l, h, 4, 3, "image/geotiff"); np.save(W + "mnh.npy", np.where((a > -5) & (a < 120), a, 0).astype("f2")); dit("hauteurs")


# ---------------------------------------------------------------- 2. le relief et l'eau
def reliefs():                                                      # MNT exact à 50 cm dans la fenêtre, et le MNT à 2 m partout (avec 200 m de marge)
    with rasterio.open(D + "MNT_nantes.tif") as r: fin = r.read(1).astype("f4")
    m = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); b = (BO[0] - 200, BO[1] - 200, BO[2] + 200, BO[3] + 200); j0, i0 = int((NM[2] - O[1] - b[3]) / 2), int((b[0] + O[0] - NM[0]) / 2); gros = np.array(m[j0:j0 + (b[3] - b[1]) // 2, i0:i0 + (b[2] - b[0]) // 2]).astype("f4"); b = (NM[0] + 2 * i0 - O[0], 0, 0, NM[2] - 2 * j0 - O[1]); return fin, gros, (b[0], b[3] - 2 * gros.shape[0], b[0] + 2 * gros.shape[1], b[3])


RANGS = set(MORCEAUX)


def emprises():                                                     # toutes les emprises de la BD TOPO : précises autour de l'île, celles de l'application ailleurs
    f = W + "emprises.npz"; pour = "v2|" + "|".join(f"{n}:{b}" for n, b in CADRES.items())      # chaque emprise y porte son carré : un carré de plus, et la liste est à refaire, sinon ses bâtiments sont dessinés deux fois
    if not (os.path.exists(f) and (q := np.load(f)) and "pour" in q and str(q["pour"]) == pour):
        P, H, C, T = [], [], [], []
        d = open("app/site/bati.bin", "rb").read(); nb = struct.unpack("<I", d[:4])[0]; pos = 4; toits = np.frombuffer(open("app/site/jumeau/donnees/toits.bin", "rb").read(), "u1", offset=8).reshape(5, -1); ce, tc = [], []
        for i in range(nb):
            c, h = d[pos], d[pos + 1] / 2; p = np.frombuffer(d, "<u2", 2 * c, pos + 2).reshape(-1, 2) + NM[:2].astype("f8"); pos += 2 + 4 * c; q = p[0] - O
            if not (BO[0] < q[0] < BO[2] and BO[1] < q[1] < BO[3]): continue
            ce.append(p.mean(0)); tc.append((toits[0, i] >= 8, toits[1, i] / 10))      # de l'application, seulement la forme du toit : « batiments » couvre toute l'emprise
        ar = cKDTree(np.array(ce))
        for q, g in batiments():
            a = np.array(g[0], float); x = (a[0] - O)
            if not (BO[0] < x[0] < BO[2] and BO[1] < x[1] < BO[3]): continue
            r, k = ar.query(a[:-1].mean(0)); n = proprietaire(a); P.append(a); H.append(q["hauteur"] or 3.); C.append(MORCEAUX.index(n) if n in RANGS else -1); T.append(tc[k] if r < 6 else (False, 0))
        n = np.cumsum([0] + [len(p) for p in P]); np.savez(f, p=np.concatenate(P) - O, n=n, h=np.array(H, "f4"), carre=np.array(C), pente=np.array([t[0] for t in T]), faite=np.array([t[1] for t in T], "f4"), pour=pour)
    return np.load(f)


def polygones(E): return np.array([shapely.make_valid(shapely.Polygon(E["p"][a:b])) if b - a > 3 else shapely.Polygon() for a, b in zip(E["n"], E["n"][1:])])


def basses(h, b, loire, niveau, pas=2, large=130):                  # l'eau que la carte oublie : au ras du fleuve (60 cm), d'un seul tenant avec lui, à moins de 130 m ; « niveau » peut varier avec x
    lit = dessin([loire], b, pas) > 0; pres = dessin([loire.buffer(large)], b, pas) > 0; r = 2; k = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + .3; q = ndi.binary_opening(pres & (h < niveau + .6) & (h > niveau - 3.5) | lit, k) | lit
    lab, _ = ndi.label(q); q = np.isin(lab, np.unique(lab[lit])) & (lab > 0); a = ndi.binary_opening(q & ~lit, k); lab, _ = ndi.label(a); c = np.bincount(lab.ravel()); c[0] = 0; a = np.isin(lab, np.flatnonzero(c * pas * pas > 1500)); a = ndi.binary_dilation(a, k) & q      # rejoint le lit sans laisser de liseré
    g = [shapely.geometry.shape(s) for s, v in rasterio.features.shapes(a.astype("u1"), mask=a, transform=rasterio.transform.from_origin(b[0], b[3], pas, pas)) if v]; return shapely.make_valid(shapely.simplify(shapely.union_all(g).buffer(1.5).buffer(-1.), 1.5)) if g else shapely.Polygon()


def hydro():                                                        # surfaces d'eau de la BD TOPO : (la Loire et ce qui est à son niveau, les autres avec le leur)
    fin, gros, bg = reliefs(); tout = shapely.box(*BO); L, A = [], []
    for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
        g = shapely.transform(shapely.make_valid(shapely.force_2d(shapely.geometry.shape(f["geometry"]))), lambda p: p - O)
        if not g.intersects(tout): continue
        g = g.intersection(tout); i = g.buffer(-3); m = dessin([i], bg, 2) if not i.is_empty else np.zeros(1, bool); z = float(np.median(gros[m])) if m.sum() > 20 else None
        if z is None or g.area < 1500 or (f["properties"]["persistance"] != "Permanent" and z > NIV + .6): continue
        if z < NIV + 1.6: L.append(g)
        elif not shapely.box(*FEN).contains(g): A.append((round(z, 2), g.difference(shapely.box(*FEN))))
    A += [(z, shapely.transform(g, lambda p: p - O).intersection(tout)) for z, g in plans()]      # dans la fenêtre du relief fin, les mêmes niveaux que les carrés
    loire = shapely.union_all(L); plus = basses(gros, bg, loire, NIV).intersection(tout); dit("eau basse oubliée par la carte :", round(plus.area / 1e4, 1), "ha"); return fin, gros, bg, shapely.union_all([loire, plus.buffer(.01)]), A


def rive(fin, loire):                                                # la rive à l'œil du LiDAR dans la fenêtre : là où le MNT est au ras de l'eau, près de l'eau de la carte
    from skimage import measure
    m = fin.reshape(fin.shape[0] // 2, 2, -1, 2).mean((1, 3)); niv = float(np.median(m[dessin([loire.buffer(-15)], FEN, 1)])); pres = dessin([loire.buffer(18)], FEN, 1); coeur = dessin([loire.buffer(-9)], FEN, 1); e = (pres & (m < niv + .75)) | coeur
    r = 2; k = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + .3; e = ndi.binary_opening(ndi.binary_closing(np.pad(e, 6, mode="edge"), k), k)[6:-6, 6:-6]
    for s, v in ((e, 400), (~e, 250)): lab, _ = ndi.label(s); c = np.bincount(lab.ravel()); c[0] = 10 ** 9; e[c[lab] < v] ^= True
    q = np.pad(ndi.gaussian_filter(np.pad(e, 1, mode="edge").astype("f4"), .8), 1); g = shapely.Polygon()
    for c in measure.find_contours(q, .5): g = shapely.symmetric_difference(g, shapely.make_valid(shapely.Polygon(np.stack([c[:, 1] - 2 + .5 + FEN[0], FEN[3] - (c[:, 0] - 2 + .5)], 1))))
    g = shapely.intersection(shapely.simplify(g, 1.), shapely.box(*FEN)); dit("eau au LiDAR : niveau du vol %.2f m, %d ha" % (niv, g.area / 1e4)); return g


def livres(): return [n for n in CAR if os.path.exists(f"{D}{n}/sol.npz") and os.path.exists(f"{D}{n}/eau.json")]


def propre(g, aire=150): return shapely.union_all([shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area > aire]) for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > aire])


def conforme(P, Z, seg, haut):                                       # coupe en deux les segments imposés que la triangulation a sautés, jusqu'à ce qu'ils y soient tous
    vers = np.arange(len(P)); q = cKDTree(P).query_pairs(.03, output_type="ndarray"); np.minimum.at(vers, q.max(1) if len(q) else [], q.min(1) if len(q) else []); garde = np.flatnonzero(vers == np.arange(len(P))); vers = np.searchsorted(garde, vers[vers]); P, Z = P[garde], Z[garde]      # points confondus à 3 cm près
    seg = np.sort(vers[seg], 1); seg = np.unique(seg[seg[:, 0] != seg[:, 1]], axis=0)
    for tour in range(12):
        d = Delaunay(P); e = np.sort(np.concatenate([d.simplices[:, [0, 1]], d.simplices[:, [1, 2]], d.simplices[:, [2, 0]]]), 1); n = len(P); cle = np.unique(e[:, 0].astype("i8") * n + e[:, 1]); s = np.sort(seg, 1); k = ~np.isin(s[:, 0].astype("i8") * n + s[:, 1], cle)
        if not k.any() or tour == 11: break
        a, b = seg[k].T; mi = (P[a] + P[b]) / 2; j = n + np.arange(len(mi)); P = np.concatenate([P, mi]); Z = np.r_[Z, haut(mi, Z[a], Z[b])]; seg = np.concatenate([seg[~k], np.c_[a, j], np.c_[j, b]])
    dit("   segments imposés :", len(seg), "·", tour, "tours, encore absents :", int(k.sum()), [(P[i].round(3).tolist(), P[j].round(3).tolist()) for i, j in seg[k][:6]]); return P, Z, seg, d


def retire(g, b):                                                   # l'eau d'un carré déborde de 60 cm sous sa rive : on les enlève, sauf au bord du carré, où elle continue chez le voisin
    if g.is_empty: return g
    c = shapely.box(*b); L = [q for q in shapely.get_parts(shapely.intersection(shapely.buffer(g, .02), shapely.boundary(c.buffer(-.01, join_style="mitre")))) if q.length > 1.4]; L = shapely.get_parts(shapely.line_merge(shapely.union_all(L))) if L else []
    bande = [shapely.buffer(shapely.ops.substring(q, .6, q.length - .6), .75, cap_style="flat", join_style="mitre") for q in L if q.length > 1.4]; return shapely.intersection(shapely.union_all([shapely.buffer(g, -.6, join_style="mitre"), *bande]), c)


def sol(budget=122000):
    fin, gros, bg, loire, autres = hydro(); cadre = shapely.box(*BO); fen = shapely.box(*FEN); E = emprises(); G = polygones(E)
    eau = shapely.union_all([rive(fin, loire), shapely.simplify(shapely.difference(loire, fen), 1.5)]); eau = shapely.buffer(shapely.buffer(eau, 1.5, join_style="mitre"), -1.5, join_style="mitre"); fait = livres(); bords = []
    for n in fait:                                                   # un carré déjà fait impose sa rive et les sommets de son bord
        b = CAR[n]; c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); q = json.load(open(f"{D}{n}/eau.json"))["polygones"]; g = shapely.union_all([shapely.make_valid(shapely.Polygon(np.array(p[0]) + c, [np.array(h) + c for h in p[1:]])) for p in q]) if q else shapely.Polygon()
        eau = shapely.union_all([shapely.difference(eau, shapely.box(*b)), retire(g, b)]); s = np.load(f"{D}{n}/sol.npz"); v = s["v"].astype("f8"); f = s["f"]; t = v[f]; v = np.unique(t[(t[..., 2] > FOND + .05).all(1)].reshape(-1, 3).round(3), axis=0); v[:, :2] += c; k = (np.minimum(np.abs(v[:, 0] - b[0]), np.abs(v[:, 0] - b[2])) < 2e-3) | (np.minimum(np.abs(v[:, 1] - b[1]), np.abs(v[:, 1] - b[3])) < 2e-3); bords.append(v[k])
    eau = propre(shapely.set_precision(shapely.intersection(shapely.simplify(shapely.buffer(shapely.buffer(eau, .2, join_style="mitre"), -.2, join_style="mitre"), .3), cadre), .01)); shapely.prepare(eau); dit("carrés déjà faits :", fait, "· Loire", round(eau.area / 1e4), "ha en", len(shapely.get_parts(eau)), "morceaux")
    # le terrain à 1 m dans la fenêtre, à 2 m dehors ; sous les bâtiments il est tendu d'un bord à l'autre
    m1 = fin.reshape(fin.shape[0] // 2, 2, -1, 2).mean((1, 3)); bat = ndi.binary_dilation(dessin(G, FEN, 1)); we = dessin([eau], FEN, 1); m1 = comble(ndi.median_filter(m1, 3), bat | we); bat2 = dessin(G, bg, 2); m2 = comble(ndi.gaussian_filter(gros, .8), bat2 | dessin([eau], bg, 2)); LQ = [(z, shapely.difference(g, eau)) for z, g in autres]
    trou1, trou2 = ndi.binary_dilation((m1 < .5) & ~we, iterations=3) & ~we, ndi.binary_dilation((m2 < .5) & ~dessin([eau], bg, 2)) & ~dessin([eau], bg, 2); m1, m2 = comble(m1, trou1 | we), comble(m2, trou2 | dessin([eau], bg, 2))      # un puits sec plus bas que le fleuve est une erreur du relief ou un ouvrage : comblé
    for z, g in LQ:                                                  # bassins et canaux plus hauts que la Loire : le fond passe un peu sous l'eau
        if g.is_empty: continue
        k = dessin([g], FEN, 1); m1[k] = z - .4; k = dessin([g], bg, 2); m2[k] = z - .4
    haut1, haut2 = ndi.grey_dilation(np.where(we, -9, m1), size=5), ndi.grey_dilation(m2, size=3)
    dedans = lambda p: (p[:, 0] > FEN[0] + 1) & (p[:, 0] < FEN[2] - 1) & (p[:, 1] > FEN[1] + 1) & (p[:, 1] < FEN[3] - 1)
    def z_de(p, a1, a2): return np.where(dedans(p), lire(a1, p, FEN, 1), lire(a2, p, bg, 2))
    def quai(p): z = z_de(p, haut1, haut2); return np.where(z < NIV + .5, np.minimum(z, NIV - .15), z)
    exact = lambda p: np.where(dedans(p), lire(fin, p, FEN, .5), lire(gros, p, bg, 2))
    # points imposés : bords des carrés tous les 2 m, rive, tour de l'emprise
    P, seg = [], []; index = {}
    def point(p, z):
        k = (round(p[0], 3), round(p[1], 3))
        if k not in index: index[k] = len(P); P.append((k[0], k[1], z))
        return index[k]
    lignes = shapely.line_merge(shapely.union_all([shapely.boundary(shapely.box(*b)) for b in CAR.values()])); sec = shapely.difference(shapely.union_all([shapely.boundary(shapely.box(*b)) for b in CAR.values()]), eau); impose = np.unique(np.concatenate(bords).round(3), axis=0) if bords else np.zeros((0, 3)); arbre = cKDTree(impose[:, :2]) if len(impose) else None
    for b in CAR.values():
        for x0, y0, x1, y1 in ((b[0], b[1], b[2], b[1]), (b[0], b[3], b[2], b[3]), (b[0], b[1], b[0], b[3]), (b[2], b[1], b[2], b[3])):
            g = shapely.intersection(shapely.LineString([(x0, y0), (x1, y1)]), sec)
            for h in shapely.get_parts(g):
                if h.geom_type != "LineString" or h.length < 1e-3: continue
                c = np.array(h.coords); u = np.array([x1 - x0, y1 - y0]) / 500.; s = np.sort((c - [x0, y0]) @ u); s = np.unique(np.r_[s[0], np.arange(np.ceil(s[0] / 2 + 1e-6) * 2, s[-1] - 1e-6, 2), s[-1]]); q = np.array([x0, y0]) + s[:, None] * u; z = exact(q)
                if arbre is not None:                                # sommets repris du carré détaillé
                    l = [i for i in arbre.query_ball_point((q[0] + q[-1]) / 2, np.linalg.norm(q[-1] - q[0]) / 2 + .7) if abs((impose[i, 0] - x0) * u[1] - (impose[i, 1] - y0) * u[0]) < 5e-3]
                    v = impose[l]; a = (v[:, :2] - [x0, y0]) @ u; k = (a > s[0] + .05) & (a < s[-1] - .05); v, a = v[k], a[k]
                    if len(v): k = cKDTree(v[:, :2]).query(q)[0] > .9; k[[0, -1]] = True; a = np.r_[a, s[k]]; o = np.argsort(a); z = np.r_[v[:, 2], z[k]][o]; q = np.array([x0, y0]) + a[o][:, None] * u
                bout = shapely.distance(shapely.boundary(eau), shapely.points(q)) < 1e-3; z = np.where(bout & (z < NIV + .5), np.minimum(z, NIV - .15), z); i = [point(p, w) for p, w in zip(q, z)]; seg += [(a, d) for a, d in zip(i, i[1:]) if a != d]
    nb = len(P); coupe = shapely.unary_union([shapely.boundary(eau), shapely.boundary(cadre)]); noeud = shapely.intersection(shapely.boundary(eau), shapely.union_all([shapely.boundary(shapely.box(*b)) for b in CAR.values()])); noeud = shapely.multipoints(shapely.get_coordinates(noeud)); fines = shapely.box(*CARRES.bounds).buffer(400)
    for g in shapely.get_parts(shapely.difference(shapely.boundary(eau), shapely.boundary(cadre))):
        for h in shapely.get_parts(shapely.difference(g, shapely.buffer(noeud, 1e-6)) if not noeud.is_empty else g):
            if h.length < .05: continue
            q = shapely.get_coordinates(shapely.segmentize(h, 8. if h.intersects(fines) else 16.)); ou = [(round(a, 3), round(c, 3)) in index for a, c in q]; z = quai(q); i = [point(p, w) for p, w in zip(q, z)]; seg += [(a, d) for a, d in zip(i, i[1:]) if a != d]
    r = shapely.get_coordinates(shapely.segmentize(shapely.boundary(cadre), 40.)); sec = ~shapely.contains_xy(eau, *r.T); [point(p, w) for p, w in zip(r[sec], z_de(r, m1, m2)[sec])]; P = np.array(P); seg = np.array(seg); dit("points imposés :", nb, "au bord des carrés,", len(P) - nb, "sur les rives et le tour")
    # on ajoute, triangle par triangle, le point le plus mal rendu
    pos = lambda b, pas: np.stack(np.meshgrid(np.arange(b[0] + pas / 2, b[2], pas), np.arange(b[1] + pas / 2, b[3], pas)), -1).reshape(-1, 2); G1 = pos(FEN, 3); dc = shapely.contains_xy(CARRES, *G1.T); G2 = pos(BO, 10); G2 = G2[~shapely.contains_xy(fen, *G2.T)]; Q = np.concatenate([G1, G2]); tol = np.r_[np.where(dc, .22, .45), np.full(len(G2), 1.1)]
    k = ~shapely.contains_xy(eau, *Q.T); Q, tol = Q[k], tol[k]; fixe = cKDTree(P[:, :2]); k = fixe.query(Q)[0] > 2.2; Q, tol = Q[k], tol[k]; Z = z_de(Q, m1, m2); tol = np.where(z_de(Q, bat.astype("f4"), bat2.astype("f4")) > .3, tol * 3, tol); reste = budget - len(P); r1 = m1.astype("f4"); crete = (r1 - ndi.uniform_filter(ndi.minimum_filter(r1, 25), 25) > 1.2) & (r1 > 4.5) & (r1 < 10.5) & ~bat; tol = np.where(z_de(Q, crete.astype("f4"), np.zeros_like(bat2, "f4")) > .5, .16, tol)      # digues, quais et routes sur remblai, à la hauteur des crues : rendus d'abord, sinon l'eau les traverse
    ligne = crete & (r1 > 6.2) & (r1 < 9) & (r1 > ndi.grey_dilation(r1, size=9) - .25); k = np.flatnonzero(z_de(Q, ligne.astype("f4"), np.zeros_like(bat2, "f4")) > .5); cel = np.floor(Q[k] / 9).astype("i8"); _, pr = np.unique(cel, axis=0, return_index=True); pr = k[pr]; dit("points semés sur les remblais :", len(pr)); P = np.concatenate([P, np.c_[Q[pr], Z[pr]]])
    for tour in range(30):
        d = Delaunay(P[:, :2]); s = d.find_simplex(Q); tr = d.transform[s]; uv = np.einsum("ijk,ik->ij", tr[:, :2], Q - tr[:, 2]); w = P[d.simplices[s], 2]; h = uv[:, 0] * w[:, 0] + uv[:, 1] * w[:, 1] + (1 - uv.sum(1)) * w[:, 2]; e = np.abs(h - Z) / tol
        o = np.lexsort((-e, s)); pr = o[np.r_[True, s[o][1:] != s[o][:-1]]]; pr = pr[e[pr] > 1]; manque = budget - len(P)
        if len(pr) < 100 or manque < 50: break
        pr = pr[np.argsort(-e[pr])][:min(manque, max(3000, len(P) // 3))]; P = np.concatenate([P, np.c_[Q[pr], Z[pr]]])
    dit("terrain :", tour, "tours,", len(P), "points ; écart au MNT 50 %% %.2f, 90 %% %.2f, 99 %% %.2f m dans la fenêtre" % tuple(np.percentile(np.abs(h - Z)[tol < .9], [50, 90, 99])))
    xy, z, seg, d = conforme(P[:, :2], P[:, 2], seg, lambda p, a, b: np.where(shapely.distance(CARRES.boundary, shapely.points(p)) < 1e-3, (a + b) / 2, quai(p)))
    f = d.simplices; q = xy[f]; ar = croix(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); f = np.where(ar[:, None] > 0, f, f[:, ::-1]); c = q.mean(1); f = f[(np.abs(ar) > 1e-4) & ~shapely.contains_xy(eau, *c.T)]; V = np.c_[xy, z]
    # parois vers l'eau, puis le lit, découpé comme le reste
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); nv = len(V); cle = lambda e: e[:, 0].astype("i8") * nv + e[:, 1]; seul = e[~np.isin(cle(e), cle(e[:, ::-1]))]; me = V[seul].mean(1); seul = seul[~((np.minimum(me[:, 0] - BO[0], BO[2] - me[:, 0]) < .1) | (np.minimum(me[:, 1] - BO[1], BO[3] - me[:, 1]) < .1))]
    loin = shapely.distance(shapely.boundary(eau), shapely.points(V[seul].mean(1)[:, :2])); dit("parois :", len(seul), "arêtes dont", int((loin > .5).sum()), "hors de la rive (il en faut 0)", V[seul][loin > .5].mean(1).round(1)[:6].tolist())
    dm = [morceau(V[f].mean(1)[:, :2])]; n0 = len(V); a = V[seul]; k = len(seul); bas = a.copy(); bas[..., 2] = FOND; i = np.arange(k) + n0; V = [V, a[:, 0], a[:, 1], bas[:, 0], bas[:, 1]]; F = [f, np.stack([i, i + 2 * k, i + k], 1), np.stack([i + k, i + 2 * k, i + 3 * k], 1)]
    dd = V[0][f].mean(1)[:, :2]; ka = dict(zip(cle(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])).tolist(), np.tile(np.arange(len(f)), 3).tolist())); mp = dm[0][[ka[x] for x in cle(seul).tolist()]]; dm += [mp, mp]; n0 += 4 * k; reste = eau; lit = []
    for m, b in enumerate([*CAR.values(), *PAVES]):
        g = shapely.intersection(eau, shapely.box(*b)); g = shapely.difference(g, CARRES) if m >= len(NOMS) else g
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.make_valid(shapely.simplify(shapely.buffer(g, .4), .2)))) if not g.is_empty else []:
            c = shapely.get_coordinates(t)[:3]; lit.append((c if croix(c[1] - c[0], c[2] - c[0]) > 0 else c[::-1], m))
    L = np.array([c for c, _ in lit]); V = np.concatenate([*V, np.c_[L.reshape(-1, 2), np.full(3 * len(L), FOND)]]); F.append(np.arange(3 * len(L)).reshape(-1, 3) + n0); dm.append(np.array([m for _, m in lit])); F = np.concatenate(F); dm = np.concatenate(dm); o = np.argsort(dm, kind="stable"); F, dm = F[o], dm[o]; de = np.searchsorted(dm, np.arange(len(MORCEAUX) + 1)) * 3
    np.savez_compressed(S + "alentour_sol.npz", v=V.astype("f4"), f=F.astype("u4"), uv=np.stack([(V[:, 0] - BO[0]) / (BO[2] - BO[0]), (V[:, 1] - BO[1]) / (BO[3] - BO[1])], 1).astype("f4")); np.savez_compressed(W + "terrain.npz", m1=m1.astype("f4"), m2=m2.astype("f4"), bg=np.array(bg))
    anneaux = lambda g: [[[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in [p.exterior, *p.interiors]] for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 20]
    json.dump({"niveau": NIV, "polygones": anneaux(shapely.simplify(shapely.buffer(eau, .8, join_style="mitre"), .15).intersection(cadre)), "autres": [{"niveau": z, "polygones": anneaux(shapely.simplify(shapely.buffer(g, .5), .5))} for z, g in LQ if g.area > 300]}, open(S + "alentour_eau.json", "w"), separators=(",", ":")); json.dump(shapely.to_wkt(eau), open(W + "eau.json", "w"))
    note(boite=BO, boites=BOITES, morceaux_sol=[{"m": n, "a": int(de[k]), "n": int(de[k + 1] - de[k])} for k, n in enumerate(MORCEAUX) if de[k + 1] > de[k]], bilan_sol={"sommets": len(V), "triangles": len(F), "parois": 2 * k, "lit": len(L), "carres_repris": fait}); dit("sol :", len(V), "sommets,", len(F), "triangles dont", 2 * len(seul), "de paroi et", len(L), "de lit")


def note(**q):                                                      # alentour.json se remplit étape par étape
    f = S + "alentour.json"; d = json.load(open(f)) if os.path.exists(f) else {}; d.update(q); json.dump(d, open(f, "w"), ensure_ascii=False)


# ---------------------------------------------------------------- 3. les photos : mêmes gains que les carrés, ombres bleutées à moitié relevées, eau assombrie
def photo():
    eau = shapely.from_wkt(json.load(open(W + "eau.json"))); gain = np.array(json.load(open(D + "essai_sol/gains.json")), "f4"); E = emprises(); G = polygones(E); P = []
    for f, b, l in PHOTOS:
        A = (np.asarray(Image.open(W + f.replace(".jpg", ".png"))).astype("f4") / 255) ** 2.2; h = A.shape[0]; pas = (b[2] - b[0]) / l; lum = A.mean(-1); we = dessin([eau], b, pas)[:h, :l]
        omb = np.clip((.075 - lum) / .05, 0, 1) * np.clip((A[..., 2] / (A[..., 0] + .004) - 1.05) / .35, 0, 1) * np.clip((A[..., 2] / (A[..., 1] + .004) - .95) / .15, 0, 1) * ~we; omb = ndi.gaussian_filter(omb, 1 / pas)[..., None]
        A = A * (1 + omb * np.array([2.2, 1.7, 1.0], "f4")) * gain; ve = (np.array([44, 52, 50]) / 255) ** 2.2; dans = ndi.binary_erosion(we, iterations=max(1, round(4 / pas))); A[we] = .5 * A[we] + .5 * ve; A[dans] = ve; lu = A.mean(-1, keepdims=True); A = np.clip(lu + (A - lu) * 1.1, 0, 1)
        np.save(W + f.replace(".jpg", ".npy"), (255 * A ** (1 / 2.2)).round().astype("u1"))      # avec les toits : leur couleur sert aux bâtiments
        t = ndi.binary_erosion(dessin(G, b, pas)[:h, :l], iterations=max(1, round(1.2 / pas)))       # sous les toits, invisible : un aplat, plus léger
        k = max(1, round(24 / pas)); s = ndi.uniform_filter((~t).astype("f4"), k); fond = np.stack([ndi.uniform_filter(A[..., c] * ~t, k) / np.maximum(s, 1e-3) for c in range(3)], -1); A = np.where((t & (s > .02))[..., None], fond, A)
        Image.fromarray((255 * np.clip(A, 0, 1) ** (1 / 2.2)).round().astype("u1")).save(S + f, quality=88, optimize=True); P.append({"f": f, "boite": list(b), "px": [l, h]}); dit(f, (l, h), os.path.getsize(S + f) // 1024, "Ko")
    note(photos=P)


# ---------------------------------------------------------------- 4. les bâtiments
def allege(t, r):                                                    # réunit les sommets proches d'un même bâtiment : le plus important absorbe ses voisins, les triangles aplatis disparaissent
    p, inv = np.unique(t.reshape(-1, 3).round(2), axis=0, return_inverse=True); inv = inv.ravel(); ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); w = np.bincount(inv, np.repeat(ar, 3)); vers = np.full(len(p), -1); A = cKDTree(p * [1, 1, .8])
    for i in np.argsort(-w):
        if vers[i] < 0: v = [j for j in A.query_ball_point(p[i] * [1, 1, .8], r) if vers[j] < 0]; vers[v] = i
    f = vers[inv].reshape(-1, 3); k = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); q = p[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); k &= np.linalg.norm(n, axis=1) > .25; return q[k], k


MURS = np.array([(214, 204, 186), (226, 219, 205), (200, 190, 172), (188, 182, 172), (222, 210, 190), (170, 160, 148)])


def pates(E, G, loin, ok, coul, Z, mo):                                  # au loin, les bâtiments accolés de même hauteur et de même teinte ne font qu'un
    H = E["h"].astype("f8"); par = np.arange(len(G)); ar = shapely.area(G)
    def tete(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    c = np.flatnonzero(ok & (loin > 450)); t = shapely.STRtree(G[c]); a, b = t.query(shapely.buffer(G[c], .3), predicate="intersects"); a, b = c[a], c[b]; k = (a < b) & (np.abs(Z[a] + H[a] - Z[b] - H[b]) < 2.6) & (np.abs(coul[a] - coul[b]).max(1) < 42) & (np.abs(Z[a] - Z[b]) < 3) & (mo[a] == mo[b])      # chacun dans son morceau : la page en éteint un sans l'autre
    for i, j in zip(a[k], b[k]):
        i, j = tete(i), tete(j)
        if i != j and ar[i] + ar[j] < 2500: par[j] = i; ar[i] += ar[j]
    g = np.array([tete(i) for i in c]); o = np.argsort(g, kind="stable"); c, g = c[o], g[o]; G = G.copy(); H = H.copy(); pente = E["pente"].copy(); n0 = int(ok.sum())
    for l in np.split(c, np.flatnonzero(np.diff(g)) + 1):
        if len(l) < 2: continue
        i = tete(l[0]); u = shapely.buffer(shapely.union_all(shapely.buffer(G[l], .35, join_style="mitre")), -.35, join_style="mitre"); w = shapely.area(G[l])
        if u.geom_type != "Polygon" or sum(shapely.Polygon(r).area for r in u.interiors) > 150: continue      # une vraie cour reste ouverte
        ok[l] = False; ok[i] = True; G[i] = u; haut = np.average(Z[l] + H[l], weights=w); Z[i] = Z[l].min(); H[i] = haut - Z[i]; coul[i] = np.average(coul[l], axis=0, weights=w); pente[i] = np.average(pente[l], weights=w) > .5
    print("   pâtés de maisons :", n0, "->", int(ok.sum()), "volumes"); return G, H, pente


def compact(T, C, TO, MO):                                           # le même en bien plus léger : voir l'en-tête
    p = np.round(T / .1).astype("i8"); cle = np.column_stack([C, TO]); n = np.flatnonzero(np.r_[True, (np.diff(MO) != 0) | (np.diff(cle, axis=0) != 0).any(1), True]); g = []; V, I = [], []
    for a, b in zip(n, n[1:]):
        for a2 in range(a, b, 80): u, i = np.unique(p[a2:min(b, a2 + 80)].reshape(-1, 3), axis=0, return_inverse=True); g.append((*u[0], *C[a], TO[a], len(u), len(i) // 3, MO[a])); V.append(u - u[0]); I.append(i.ravel())
    g = np.array(g); V, I = np.concatenate(V), np.concatenate(I); assert np.abs(V).max() < 32768 and np.abs(g[:, :3]).max() < 2 ** 17; m = g[:, 9]; de = np.searchsorted(m, np.arange(len(MORCEAUX) + 1)); cs, ci = np.r_[0, np.cumsum(g[:, 7])], np.r_[0, np.cumsum(g[:, 8] * 3)]
    t = json.dumps({"pas": .1, "groupes": len(g), "sommets": len(V), "indices": len(I), "morceaux": [{"m": q, "g": int(de[k]), "ng": int(de[k + 1] - de[k]), "v": int(cs[de[k]]), "i": int(ci[de[k]])} for k, q in enumerate(MORCEAUX) if de[k + 1] > de[k]]}).encode(); t += b" " * (-(len(t) + 4) % 4)
    o = len(t).to_bytes(4, "little") + t + g[:, :3].T.astype("<i4").tobytes() + V.T.astype("<i2").tobytes() + (g[:, 3:9].T.astype("u1").tobytes()) + I.astype("u1").tobytes(); open(S + "alentour_bati.bin", "wb").write(gzip.compress(o, 9)); dit("alentour_bati.bin :", len(g), "groupes,", len(V), "sommets,", os.path.getsize(S + "alentour_bati.bin") // 1024, "Ko")


def bati():
    E = emprises(); G = polygones(E); q = np.load(W + "terrain.npz"); m1, m2, bg = q["m1"], q["m2"], q["bg"]; I = [(b, np.load(W + f.replace(".jpg", ".npy"), mmap_mode="r")) for f, b, _ in PHOTOS][::-1]; g = np.random.default_rng(2); TR, CO, TO, MO, OR = [], [], [], [], []; nt = np.zeros(5, int); fait = [n for n in CAR if os.path.exists(f"{D}{n}/bati.npz")]
    def couleur(P):                                                  # médiane de la photo sur l'emprise, la plus fine qui la couvre
        b0 = P.bounds; b, a = next((b, a) for b, a in I if b0[0] > b[0] and b0[1] > b[1] and b0[2] < b[2] and b0[3] < b[3]) if BO[0] < b0[0] and BO[1] < b0[1] and b0[2] < BO[2] and b0[3] < BO[3] else I[-1]; pas = (b[2] - b[0]) / a.shape[1]; x0, x1 = np.clip([(b0[0] - b[0]) / pas, (b0[2] - b[0]) / pas + 1], 0, a.shape[1]).astype(int); y0, y1 = np.clip([(b[3] - b0[3]) / pas, (b[3] - b0[1]) / pas + 1], 0, a.shape[0]).astype(int); v = np.asarray(a[y0:y1, x0:x1]).reshape(-1, 3)
        if len(v) < 4: return np.array([150, 140, 130.])
        xx, yy = np.meshgrid((np.arange(x0, x1) + .5) * pas + b[0], b[3] - (np.arange(y0, y1) + .5) * pas); k = shapely.contains_xy(P, xx, yy).ravel(); return np.clip(np.median(v[k] if k.sum() > 2 else v, 0), 35, 235)
    def mur(h): c = MURS[g.integers(len(MURS))] * g.uniform(.92, 1.05); return np.clip(c if h < 25 else .5 * c + 95, 0, 235)
    def ajoute(t, c, k, m, o=0): t = np.asarray(t, "f8").reshape(-1, 3, 3); TR.append(t); CO.append(np.tile(np.asarray(c), (len(t), 1))); TO.append(np.full(len(t), k, "u1")); MO.append(np.full(len(t), m)); OR.append(np.full(len(t), o, "u1"))
    # l'île : les toits du LiDAR, sans les murs que rien ne montre, réduits à leurs grandes formes
    n0 = n1 = 0; repris = [0] * 4
    for n in fait:
        B = np.load(f"{D}{n}/bati.npz"); F = json.load(open(f"{D}{n}/facades.json")); cache = np.array([f["libre"] < .04 for f in F] + [False]); m = NOMS.index(n); o = B["origine"][:2] - O; k = ~((B["kind"] == 1) & cache[B["fac"]]); T, K, J = B["tri"][k].astype("f8"), B["kind"][k], B["bat"][k]; T[..., :2] += o; n0 += len(B["tri"])
        for j in np.unique(J):
            s = J == j; t = T[s]; to = K[s] == 0
            if not to.any(): continue
            em = shapely.union_all(shapely.make_valid(shapely.polygons(t[to][..., :2]))); ra = float(np.clip(.8 + .38 * np.sqrt(s.sum() / 40), 1., 2.6))
            for essai in (ra, ra * .55, ra * .3, 0):                 # un toit qui se déchire en s'allégeant s'allège moins
                u, garde = allege(t, essai) if essai else (t, np.ones(len(t), bool))
                if not essai or shapely.difference(em, shapely.union_all(shapely.make_valid(shapely.polygons(u[to[garde]][..., :2])))).area < max(9., min(25., .06 * em.area)): break
            to = to[garde]; n1 += len(u); repris[(ra, ra * .55, ra * .3, 0).index(essai)] += 1; h = float(np.ptp(t[..., 2])); ajoute(u[to], couleur(em), 1, m, 1); ajoute(u[~to], mur(h), 0, m, 1); nt[4] += 1
    dit("toits du LiDAR :", len(fait), "carrés,", nt[4], "bâtiments,", n0, "->", n1, "triangles ; allégés à fond, moins, à peine, pas du tout :", repris)
    # ailleurs : l'emprise de la carte, sa hauteur, un toit simple ; les murs mitoyens sont ôtés, les petites annexes lointaines aussi
    ce = np.array([p.centroid.coords[0] if not p.is_empty else (1e6, 1e6) for p in G]); loin = shapely.distance(CARRES, shapely.points(ce)); aire = shapely.area(G); H = E["h"].astype("f8"); dej = np.isin(E["carre"], [NOMS.index(n) for n in fait]); ok = ~dej & (aire > 12) & (H >= 1.5) & ~((loin > 250) & (aire < 45) & (H < 5)) & ~((loin > 700) & (aire < 80) & (H < 5)); mo = np.where(E["carre"] >= 0, E["carre"], morceau(ce, True)); ok &= mo >= 0; hors = ok & (E["carre"] < 0) & (mo < len(NOMS)); mo[hors] = [len(NOMS) + next(i for i, b in enumerate(PAVES) if b[0] <= x <= b[2] and b[1] <= y <= b[3]) for x, y in ce[hors]]
    dans = lambda p: (p[:, 0] > FEN[0] + 1) & (p[:, 0] < FEN[2] - 1) & (p[:, 1] > FEN[1] + 1) & (p[:, 1] < FEN[3] - 1); pieds = np.where(dans(E["p"]), lire(m1, E["p"], FEN, 1), lire(m2, E["p"], bg, 2)); Z = np.array([pieds[a:b].min() for a, b in zip(E["n"], E["n"][1:])]); coul = np.zeros((len(G), 3)); u = np.flatnonzero(ok); coul[u] = [couleur(G[i]) for i in u]; G, H, PE = pates(E, G, loin, ok, coul, Z, mo); arbre = shapely.STRtree(G)
    for i in np.flatnonzero(ok & (mo >= 0)):
        P = G[i] if G[i].geom_type == "Polygon" else max(shapely.get_parts(G[i]), key=lambda x: x.area)
        if P.geom_type != "Polygon": P = max((q for q in shapely.get_parts(P) if q.geom_type == "Polygon"), key=shapely.area, default=shapely.Polygon())      # collection imbriquée
        P = shapely.simplify(shapely.Polygon(P.exterior), .5 if loin[i] < 400 else 1. if loin[i] < 450 else 1.8); P = max(shapely.get_parts(shapely.make_valid(P)), key=shapely.area) if P.geom_type != "Polygon" else P; P = shapely.orient_polygons(P) if P.geom_type == "Polygon" and not P.is_empty else P
        if P.is_empty or P.geom_type != "Polygon" or P.area < 12: continue
        p = np.array(P.exterior.coords)[:-1]; h = H[i]; z = Z[i]; m = mo[i]; ct = coul[i]; cm = mur(h); zt = z + h; pente, faite, a_ = PE[i], E["faite"][i], P.area; vois = [j for j in arbre.query(P.buffer(.4)) if j != i and ok[j]]; r = shapely.minimum_rotated_rectangle(P) if pente and a_ < (450 if loin[i] < 450 else 900) else None; murs = p
        if r is not None and r.geom_type == "Polygon" and a_ / r.area > (.8 if loin[i] < 450 else .72) and (a_ < 450 or a_ / r.length < 4):                    # maison : deux pans, ou quatre si elle est isolée
            r = np.array(r.exterior.coords)[:4]; r = r if croix(r[1] - r[0], r[2] - r[1]) > 0 else r[::-1]; l0, l1 = np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1]); r = r if l0 >= l1 else np.roll(r, -1, 0); lo, la = max(l0, l1), min(l0, l1); u = (r[1] - r[0]) / lo; w = np.array([-u[1], u[0]]); c = r.mean(0)
            t_ = shapely.points([c + s * (lo / 2 + .8) * u for s in (1, -1)] + [c + s * (la / 2 + .8) * w for s in (1, -1)]); acc = np.array([any(G[j].intersects(q) for j in vois) for q in t_])
            if acc[2:].sum() > acc[:2].sum() and lo / la < 2.2: r = np.roll(r, -1, 0); lo, la = la, lo; u = (r[1] - r[0]) / lo      # rang de maisons : le faîte suit la rue
            hf = np.clip(faite if .8 < faite < 6 else .3 * la, .8, min(4.5, .5 * la)); cr = not acc.any() and a_ > 90 and lo / la < 1.7; rec = min(.45 * la, .4 * lo) if cr else 0; zt -= 0 if faite == 0 else min(hf, h * .4) * .5; m0, m1_ = (r[0] + r[3]) / 2 + u * rec, (r[1] + r[2]) / 2 - u * rec
            A, B_, C, D_ = (np.r_[q, zt] for q in r); E_, F_ = np.r_[m0, zt + hf], np.r_[m1_, zt + hf]; ajoute([[A, B_, F_], [A, F_, E_], [C, D_, E_], [C, E_, F_]], ct, 1, m); ajoute([[B_, C, F_], [D_, A, E_]], ct if cr else cm, int(cr), m); murs = r; nt[2 if cr else 1] += 1
        else:
            dd = min(3., .56 * a_ / P.length); ha = P.buffer(-dd, join_style="mitre", mitre_limit=2.) if pente and a_ > 45 and loin[i] < 1000 else None; tr = lambda g: np.array([shapely.get_coordinates(q)[:3] for q in shapely.get_parts(shapely.constrained_delaunay_triangles(g))]).reshape(-1, 3, 2)
            if ha is not None and ha.geom_type == "Polygon" and not ha.is_empty and ha.area > .12 * a_:      # ville ancienne : versants tout autour, dessus presque plat
                hf = float(np.clip(faite if .8 < faite < 5 else 2.2, 1., 3.)); zt -= .5 * hf if faite else 0; ha = shapely.simplify(ha, .4 if loin[i] < 450 else 1.5); t = np.concatenate([tr(shapely.difference(P, ha)), tr(ha)]); zz = zt + hf * (shapely.distance(P.exterior, shapely.points(t)) > .1 * dd); nt[3] += 1
            else: t = tr(P); zz = np.full(t.shape[:2], zt); nt[0] += 1
            t = np.concatenate([t, zz[..., None]], -1); w = croix(t[:, 1, :2] - t[:, 0, :2], t[:, 2, :2] - t[:, 0, :2]) < 0; t[w] = t[w][:, ::-1]; ajoute(t, ct, 1, m)
        a, e = murs, np.roll(murs, -1, 0); l = np.linalg.norm(e - a, axis=1); k = l > .3
        if vois:                                                     # mur mitoyen : caché si le voisin est au moins aussi haut
            d = (e - a) / np.maximum(l, .01)[:, None]; de = np.stack([d[:, 1], -d[:, 0]], 1) * .7; te = np.stack([a + (e - a) * s + de for s in (.2, .5, .8)], 1); cp = np.zeros((len(a), 3), bool)
            for j in vois:
                if Z[j] + H[j] > zt - .6: cp |= shapely.contains_xy(G[j], te[..., 0], te[..., 1])
            k &= ~cp.all(1)
        a, e = a[k], e[k]; o = np.ones((len(a), 1)); a0, a1, e0, e1 = np.c_[a, o * (z - 1)], np.c_[a, o * zt], np.c_[e, o * (z - 1)], np.c_[e, o * zt]; ajoute(np.stack([np.stack([a0, e0, e1], 1), np.stack([a0, e1, a1], 1)], 1), cm, 0, m)
    T, C, TO, MO, OR = map(np.concatenate, (TR, CO, TO, MO, OR)); o = np.argsort(MO, kind="stable"); compact(T[o], (C[o] / 4).round().clip(0, 63).astype(int) * 4, TO[o], MO[o]); np.savez_compressed(S + "alentour_bati.npz", tri=T[o].astype("f4"), couleur=(C[o] / 4).round().clip(0, 63).astype("u1") * 4, toit=TO[o], morceau=MO[o].astype("u2"), origine=OR[o])
    note(boites=BOITES, morceaux_bati=MORCEAUX, bilan_bati={"plats": int(nt[0]), "deux_pans": int(nt[1]), "quatre_pans": int(nt[2]), "versants": int(nt[3]), "lidar": int(nt[4]), "triangles": len(T), "carres_lidar": fait}); dit(int(nt.sum()), "bâtiments :", nt[0], "plats,", nt[1], "à deux pans,", nt[2], "à quatre pans,", nt[3], "à versants,", nt[4], "du LiDAR ;", len(T), "triangles")


# ---------------------------------------------------------------- 5. les arbres : un par houppier
def arbres(maxi=100000):
    h = np.load(W + "mnh.npy").astype("f4")
    with rasterio.open(D + "MNS_nantes.tif") as r: s = r.read(1)
    with rasterio.open(D + "MNT_nantes.tif") as r: s = s - r.read(1)
    j, i = BO[3] - FEN[3], FEN[0] - BO[0]; s = s.reshape(s.shape[0] // 2, 2, -1, 2).max((1, 3)); h[j:j + s.shape[0], i:i + s.shape[1]] = s; del s
    co = np.asarray(Image.open(W + "cosia.png").convert("RGB")).astype("i4"); d = lambda c: np.abs(co - c).sum(-1); feu, con = d((76, 145, 41)) < 40, d((18, 100, 33)) < 40; dur = (d((206, 112, 121)) < 40) | (d((51, 117, 161)) < 40); G = polygones(emprises()); eau = shapely.from_wkt(json.load(open(W + "eau.json"))); toit = ndi.binary_dilation(dessin(G, BO, 1))
    vert = ndi.binary_dilation(feu | con, iterations=2) & ~toit & ~ndi.binary_erosion(dur, iterations=2) & ~dessin([eau.buffer(-2)], BO, 1); h = np.where(vert & (h < 45), h, 0); lis = ndi.gaussian_filter(h, 1.3); dit("couvert d'arbres de plus de 2,5 m :", round(float((h > 2.5).sum()) / 1e4), "ha")
    from skimage.segmentation import watershed
    som = np.zeros(h.shape, "i4"); y, x = np.nonzero((lis == ndi.maximum_filter(lis, 5)) & (lis > 2.2)); o = np.argsort(-lis[y, x]); y, x = y[o], x[o]; H = lis[y, x]; A = cKDTree(np.c_[x, y]); pris = np.ones(len(x), bool)      # un seul sommet dans un rayon qui croît avec la hauteur
    for k, v in enumerate(A.query_ball_point(np.c_[x, y], np.clip(1.2 + .13 * H, 1.6, 4.2))):
        if pris[k]: w = np.array(v); pris[w[w > k]] = False
    y, x = y[pris], x[pris]; som[y, x] = np.arange(len(x)) + 1; lab = watershed(-lis, som, mask=h > 2); n = len(x); ai = np.bincount(lab.ravel(), minlength=n + 1)[1:]; ht = ndi.maximum(h, lab, np.arange(1, n + 1)); cx = np.array(ndi.center_of_mass(np.ones_like(h), lab, np.arange(1, n + 1))); r = np.sqrt(ai / np.pi); dit(n, "houppiers")
    # un « arbre » de plus de 22 m collé à une tour presque aussi haute est un morceau de la tour
    E = emprises(); hb = ndi.grey_dilation(dessin(G, BO, 1, np.round(E["h"] * 10)), size=(25, 25)) / 10.; ok = (r > 1.) & (ht > 2.5) & (ht < 14 * r + 4) & (ht < 38) & ~((ht > 28) & (ht > 6 * r)) & ~((ht > 22) & (hb[y, x] > .7 * ht)); im = np.asarray(np.load(W + "alentour.npy", mmap_mode="r")); pas = (BO[2] - BO[0]) / im.shape[1]; v = im[np.clip((np.arange(h.shape[0]) + .5) / pas, 0, im.shape[0] - 1).astype(int)][:, np.clip((np.arange(h.shape[1]) + .5) / pas, 0, im.shape[1] - 1).astype(int)]; coul = np.stack([ndi.mean(v[..., k], lab, np.arange(1, n + 1)) for k in range(3)], 1); cf = ndi.mean(con, lab, np.arange(1, n + 1)) > .5
    ce = np.where(((r > 2.5) & np.isfinite(cx[:, 0]))[:, None], cx, np.c_[y, x]) + .5; xy = np.c_[BO[0] + ce[:, 1], BO[3] - ce[:, 0]]; L = shapely.distance(CARRES, shapely.points(xy)); ok &= shapely.contains_xy(shapely.box(*BO).buffer(-3), *xy.T); note_ = ai * np.sqrt(ht) / (1 + L / 500)      # trop d'arbres : on garde les plus grands et les plus proches
    k = np.flatnonzero(ok); k = k[np.argsort(-note_[k])][:maxi]; perdu = ok.sum() - len(k); q = np.load(W + "terrain.npz"); p = xy[k]; dans = (p[:, 0] > FEN[0] + 1) & (p[:, 0] < FEN[2] - 1) & (p[:, 1] > FEN[1] + 1) & (p[:, 1] < FEN[3] - 1); z = np.where(dans, lire(q["m1"], p, FEN, 1), lire(q["m2"], p, q["bg"], 2)); z = np.maximum(z, NIV - .2)
    C = coul[k]; C = np.clip((C + (np.median(C, 0) - C) * .25) * [1.22, 1.20, .98], 0, 255); lu = C.mean(1); ja = (C[:, 0] - C[:, 2]) / np.maximum(lu, 1); rang = lambda a: np.argsort(np.argsort(a)) / max(len(a) - 1, 1); te = np.clip(.6 * rang(lu) + .4 * rang(ja), 0, 1); R = np.clip(r[k] * 1.08, 1., 9); fo = np.where(cf[k], 1, np.where((ht[k] > 6.5 * R) & (ht[k] > 12), 2, 0)); mo = morceau(p, True); o = np.argsort(mo, kind="stable")
    a = np.column_stack([p, z, ht[k], R, te])[o].astype("f4"); mo, fo, C = mo[o], fo[o], C[o].round().clip(0, 255).astype("u1"); np.savez_compressed(S + "arbres_loin.npz", a=a, morceau=mo.astype("u2"), forme=fo.astype("u1"), couleur=C)
    open(S + "arbres_loin.bin", "wb").write(np.round(a[:, 0] * 4).astype("<i2").tobytes() + np.round(a[:, 1] * 4).astype("<i2").tobytes() + np.round(a[:, 2] * 20).astype("<i2").tobytes() + np.round(np.clip(a[:, 3] * 4, 0, 255)).astype("u1").tobytes() + np.round(np.clip(a[:, 4] * 8, 0, 255)).astype("u1").tobytes() + fo.astype("u1").tobytes() + C.T.tobytes())
    nb = np.bincount(mo, minlength=len(MORCEAUX)); note(morceaux_arbres=MORCEAUX, bilan_arbres={"arbres": len(a), "sur_les_carres": int(nb[:len(NOMS)].sum()), "laisses_faute_de_place": int(perdu), "par_forme": np.bincount(fo, minlength=3).tolist()}); dit(len(a), "arbres dont", int(nb[:len(NOMS)].sum()), "sur les carrés ;", int(perdu), "laissés ; hauteur médiane %.1f, rayon %.1f m ; formes" % (np.median(a[:, 3]), np.median(a[:, 4])), np.bincount(fo))


if __name__ == "__main__":
    F = {"images": images, "sol": sol, "photo": photo, "bati": bati, "arbres": arbres}
    for e in (list(F) if sys.argv[1:] in ([], ["tout"]) else sys.argv[1:]): F[e]()
