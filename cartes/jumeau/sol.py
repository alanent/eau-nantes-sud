"""Le sol d'un cadre : maillage allégé du terrain LiDAR, et photo aérienne redressée, sans ombres ni voitures volantes.
    .venv/bin/python -I cartes/jumeau/sol.py essai maillage photo devers soleil redresse ombres_sol ombres_toits reconstruit_sol reconstruit_toits livre
Chaque étape tient en une minute environ et relit ce que la précédente a posé dans data/jumeau/ile/<cadre>_sol/ :
    maillage           sol.npz (terrain allégé, quais verticaux, lit du fleuve à -4 m) et eau.json
    photo              photo et infrarouge de l'IGN à 20 cm, nature du sol (CoSIA), avec 50 m de marge
    devers, soleil     de combien les toits penchent dans la photo ; d'où venait la lumière
    redresse           toits remis à leur place, masques de ce que la photo cache (murs, toits, arbres)
    ombres_*           ombres repérées par le calcul puis par la couleur, et éclaircies
    reconstruit_*      ce qui était caché est refait en recopiant le sol voisin de même nature
    livre              sol_i_j.jpg, toits_i_j.jpg (2048 px pour 250 m, nord en haut), sol_matiere_i_j.png (512 px)"""
import json, os, sys, time
import numpy as np, rasterio, shapely
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
from numba import njit
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, plans, releve

nom = sys.argv[1]; b = CADRES[nom]; ox, oy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; LX, LY = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
S = f"{D}{nom}/"; W = f"{D}{nom}_sol/"; os.makedirs(W, exist_ok=True); FOND = -4.; NIVEAU = 2.23      # le niveau de la Loire est le même partout, quelle que soit la marée le jour du vol


def relief(n, marge=0):                                            # fenêtre d'un relief à 0,5 m, ligne 0 au nord
    with rasterio.open(f"{D}{n}_metropole.vrt") as r:
        w = rasterio.windows.from_bounds(b[0] - marge, b[1] - marge, b[2] + marge, b[3] + marge, r.transform); return r.read(1, window=w)


def croix(u, v): return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def lire(a, x, y, pas=.5, marge=0., ordre=1):                      # valeur d'une grille au point local (x, y), interpolée entre centres de pixels
    return ndi.map_coordinates(a, [(LY + marge - np.asarray(y)) / pas - .5, (np.asarray(x) + LX + marge) / pas - .5], order=ordre, mode="nearest")


@njit(cache=False)
def _pose(tri, val, z, q, x0, y1, pas):                            # tampon de profondeur vu de dessus
    H, L = z.shape
    for t in range(len(tri)):
        a, c, d = tri[t]; den = (c[1] - d[1]) * (a[0] - d[0]) + (d[0] - c[0]) * (a[1] - d[1])
        if abs(den) < 1e-9: continue
        i0 = max(0, int((min(a[0], c[0], d[0]) - x0) / pas - .5)); i1 = min(L - 1, int((max(a[0], c[0], d[0]) - x0) / pas + .5))
        j0 = max(0, int((y1 - max(a[1], c[1], d[1])) / pas - .5)); j1 = min(H - 1, int((y1 - min(a[1], c[1], d[1])) / pas + .5))
        for j in range(j0, j1 + 1):
            y = y1 - (j + .5) * pas
            for i in range(i0, i1 + 1):
                x = x0 + (i + .5) * pas
                u = ((c[1] - d[1]) * (x - d[0]) + (d[0] - c[0]) * (y - d[1])) / den; v = ((d[1] - a[1]) * (x - d[0]) + (a[0] - d[0]) * (y - d[1])) / den
                if u < -1e-4 or v < -1e-4 or u + v > 1.0001: continue
                h = u * a[2] + v * c[2] + (1 - u - v) * d[2]
                if h > z[j, i]: z[j, i] = h; q[j, i] = val[t]


def raster(tri, val, pas, marge=0.):                               # altitude et étiquette du triangle le plus haut (-1 : rien)
    H, L = round(2 * (LY + marge) / pas), round(2 * (LX + marge) / pas); z = np.full((H, L), -1e3, "f8"); q = np.full((H, L), -1, "i4")
    _pose(tri.astype("f8"), np.asarray(val, "i4"), z, q, -LX - marge, LY + marge, pas); return z.astype("f4"), q


def toits():
    T, Q, n = [], [], 0                                            # avec les toits des carrés voisins qui touchent celui-ci
    for m, c in CADRES.items():
        if abs(c[0] - b[0]) > 500 or abs(c[1] - b[1]) > 500 or not os.path.exists(f"{D}{m}/bati.npz"): continue
        B = np.load(f"{D}{m}/bati.npz"); k = B["kind"] == 0; t = B["tri"][k] + np.array([(c[0] + c[2]) / 2 - ox, (c[1] + c[3]) / 2 - oy, 0], "f4"); q = B["bat"][k].astype("i4"); pres = (np.abs(t[..., 0]).min(1) < LX + 60) & (np.abs(t[..., 1]).min(1) < LY + 60) if m != nom else np.ones(len(t), bool)
        if not pres.any(): continue
        u, q = np.unique(q[pres], return_inverse=True); T.append(t[pres]); Q.append(q.astype("i4") + n); n += len(u)
    return (np.concatenate(T), np.concatenate(Q)) if T else (np.zeros((0, 3, 3), "f4"), np.zeros(0, "i4"))


def emprises():                                                    # toutes les emprises autour du cadre, celles des carrés voisins comprises
    o = []
    for n, c in CADRES.items():
        if abs(c[0] - b[0]) <= 500 and abs(c[1] - b[1]) <= 500 and os.path.exists(f"{D}{n}_emprises.geojson"): o += json.load(open(f"{D}{n}_emprises.geojson"))["features"]
    return o


def comble(a, trou, tours=400):                                    # surface tendue sur les trous, partie du plus proche voisin connu
    i = ndi.distance_transform_edt(trou, return_distances=False, return_indices=True); v = a[tuple(i)].astype("f4")
    for s in (16, 8, 4, 2, 1, 1): v = np.where(trou, ndi.gaussian_filter(v, s), a)
    return v


# ---------------------------------------------------------------------------------------------- A. le maillage
def carte_eau(forme, M):                                            # l'eau de surface de la BD TOPO, sur la grille du relief
    from rasterio.features import rasterize
    G = [shapely.force_2d(shapely.geometry.shape(f["geometry"])) for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"] if f["geometry"]]; q = shapely.box(b[0] - M, b[1] - M, b[2] + M, b[3] + M); G = [g for g in G if g.intersects(q)]
    return rasterize([(g, 1) for g in G], out_shape=forme, transform=rasterio.transform.from_origin(b[0] - M, b[3] + M, .5, .5), dtype="u1") > 0 if G else np.zeros(forme, bool)


def carte_haute(forme, M):                                          # celle qui a son propre niveau : Erdre, étangs, retenues
    from rasterio.features import rasterize
    q = shapely.box(b[0] - M, b[1] - M, b[2] + M, b[3] + M); G = [g for _, g in plans() if g.intersects(q)]
    return rasterize([(g.buffer(3), 1) for g in G], out_shape=forme, transform=rasterio.transform.from_origin(b[0] - M, b[3] + M, .5, .5), dtype="u1") > 0 if G else np.zeros(forme, bool)


def riviere(mnt, M, bati):                                         # masque d'eau à 0,5 m : là où le LiDAR n'a pas de sol, relié au fleuve
    import laspy
    p = laspy.read(releve(f"{D}{nom}.las")); C = np.asarray(p.classification); x, y, z = np.asarray(p.x) - ox, np.asarray(p.y) - oy, np.asarray(p.z)
    q = (C == 9) & (z < NIVEAU + 1.5); niv = float(np.median(z[q])) if q.sum() > 200 else NIVEAU; n = mnt.shape[0]; onde = (C == 9) & (z < niv + 1.5)      # sur un terrain synthétique, des échos classés eau sont à 9 m d'altitude
    def grille(m): g = np.zeros(mnt.shape, bool); g[np.clip(((LY + M - y[m]) * 2).astype(int), 0, n - 1), np.clip(((x[m] + LX + M) * 2).astype(int), 0, mnt.shape[1] - 1)] = True; return g
    def bord(f, m, r): return f(np.pad(m, r, mode="edge"), np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + .3)[r:-r, r:-r]
    def gros(m, t): lab, _ = ndi.label(m); c = np.bincount(lab.ravel()); c[0] = 0; return np.isin(lab, np.flatnonzero(c > t))
    g2 = grille(C == 2); vu = bord(ndi.binary_dilation, g2, 2); plat = np.abs(z - lire(comble(np.where(g2, mnt, 0), ~g2), x, y, marge=M)) < .5
    g = bord(ndi.binary_closing, g2 | (grille(plat & np.isin(C, (1, 3))) & bord(ndi.binary_dilation, g2, 6)), 3); bas = mnt < niv + 2.5; terre = bord(ndi.binary_opening, g, 7) & (~bas | bord(ndi.binary_opening, g & bas, 10))      # l'ouverture (3,5 m ; 5 m au ras de l'eau) enlève passerelles et pontons
    terre = gros(g & bord(ndi.binary_dilation, terre, 1), 800); lab, k = ndi.label(~terre & ~bati); t = np.bincount(lab[grille(onde) & ~terre & ~bati], minlength=k + 1); t[0] = 0
    muet = ~terre & ~bati & (mnt < NIVEAU + 2) & ~bord(ndi.binary_dilation, g2, 4); carte = carte_eau(mnt.shape, M) & ~carte_haute(mnt.shape, M); lm, km = ndi.label(muet); c = np.bincount(lm[carte & muet], minlength=km + 1); c[0] = 0; muet = np.isin(lm, np.flatnonzero(c > 2000))      # l'eau lisse ne renvoie parfois rien : bas, sans aucun écho de sol et dans l'eau de la carte, c'est aussi le fleuve
    eau = np.isin(lab, np.flatnonzero(t > 30)) | muet
    lab, k = ndi.label(bati)                                                                        # bateaux et pontons couverts : entourés d'eau
    for i in range(1, k + 1): m = lab == i; c = ndi.binary_dilation(m, iterations=3) & ~m; eau |= m & (eau[c].mean() > .5)
    eau = ~gros(~eau, 2000); eau &= (mnt < niv + 2) | bati | (ndi.distance_transform_edt(~grille(onde)) < 8) | carte_eau(mnt.shape, M)      # un trou dans une chaussée haute, sans écho d'eau et hors de l'eau de la carte : ce n'est pas la Loire
    return gros(bord(ndi.binary_opening, eau, 4), 2000), NIVEAU, vu


def le_long(a, m, n=5):                                            # lisse les marches dans le sens de leur longueur : les crêtes en dents de scie redeviennent droites
    for _ in range(2):
        g = ndi.gaussian_filter(a, .7); gy, gx = np.gradient(g); s = lambda v: ndi.gaussian_filter(v, 2.5); J, K, L = s(gx * gx), s(gy * gy), s(gx * gy); th = .5 * np.arctan2(2 * L, J - K) + np.pi / 2; j, i = np.nonzero(m); c, d = np.cos(th[j, i]), np.sin(th[j, i]); t = np.arange(-n, n + 1); w = np.exp(-(t / (.5 * n)) ** 2)
        v = sum(wi * ndi.map_coordinates(a, [j + ti * d, i + ti * c], order=1, mode="nearest") for wi, ti in zip(w, t)) / w.sum(); a = a.copy(); a[j, i] = v
    return a


def contour(eau, T): return fini(brut(eau, T))                      # rive : contour du masque, redressé à 80 cm près (les quais sont droits)


def brut(eau, T):
    from skimage import measure
    q = np.pad(ndi.gaussian_filter(np.pad(eau, 1, mode="edge").astype("f4"), 1.), 1); L = []; p = shapely.Polygon()
    for c in measure.find_contours(q, .5): L.append(shapely.make_valid(shapely.Polygon(T(c - 2))))
    for g in sorted(L, key=lambda g: -g.area): p = shapely.symmetric_difference(p, g)
    return p


def fini(p):
    p = [g for g in shapely.get_parts(shapely.simplify(p, .8)) if g.geom_type == "Polygon" and g.area > 60]; return shapely.union_all([shapely.Polygon(g.exterior, [r for r in g.interiors if shapely.Polygon(r).area > 60]) for g in p])


def masque():                                                       # l'eau vue depuis ce carré et ses 15 m de marge
    M = 15; mnt = relief("MNT", M).astype("f4"); zt, _ = raster(*toits(), .5, M); eau, _, _ = riviere(mnt, M, zt > -900); os.makedirs(W, exist_ok=True); np.save(W + "masque.npy", eau)


def rive():                                                         # une seule rive pour toute la maquette : le contour se cherche carré par carré, dans son masque réuni à ceux des voisins, puis les morceaux se recollent
    M = 15; masques = {n: c for n, c in CADRES.items() if os.path.exists(f"{D}{n}_sol/masque.npy")}; lus = {}; P = []
    def lu(n): lus[n] = lus[n] if n in lus else np.load(f"{D}{n}_sol/masque.npy"); return lus[n]
    for n, c in masques.items():
        x0, y0, x1, y1 = c[0] - M, c[1] - M, c[2] + M, c[3] + M; pres = [q for q, d in masques.items() if d[0] - M < x1 and d[2] + M > x0 and d[1] - M < y1 and d[3] + M > y0]; g = np.zeros((int((y1 - y0) * 2), int((x1 - x0) * 2)), bool)
        for q in pres:
            m, d = lu(q), masques[q]; i, j = int((y1 - d[3] - M) * 2), int((d[0] - M - x0) * 2); i0, j0, i1, j1 = max(i, 0), max(j, 0), min(i + m.shape[0], g.shape[0]), min(j + m.shape[1], g.shape[1])
            if i1 > i0 and j1 > j0: g[i0:i1, j0:j1] |= m[i0 - i:i1 - i, j0 - j:j1 - j]
        if not g.any(): continue
        ici = shapely.box(c[0] - 14, c[1] - 14, c[2] + 14, c[3] + 14); autres = [masques[q] for q in pres if q != n]; ici = shapely.difference(ici, shapely.union_all([shapely.box(*d) for d in autres])) if autres else ici      # sa part : lui, et 14 m autour là où il n'a pas de voisin
        P.append(shapely.intersection(brut(g, lambda q: np.stack([q[:, 1] * .5 + .25 + x0, y1 - .25 - q[:, 0] * .5], 1)), ici, grid_size=.001))
    p = fini(shapely.union_all(P, grid_size=.001)); p = shapely.difference(p, shapely.union_all([g.buffer(1, join_style="mitre") for _, g in plans()])); p = shapely.union_all([g for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > 60]); open(os.environ.get("RIVE", D + "ile/rive.wkt"), "w").write(shapely.to_wkt(p, rounding_precision=3)); print("rive de l'île :", round(p.area / 1e4, 1), "ha,", len(shapely.get_parts(p)), "pièces")


def maillage():
    M = 15; mnt = relief("MNT", M).astype("f4"); zt, qb = raster(*toits(), .5, M); dessous = zt > -900; eau, niv, vu = riviere(mnt, M, dessous)
    T = lambda c: np.stack([c[:, 1] * .5 + .25 - LX - M, LY + M - .25 - c[:, 0] * .5], 1)
    f_rive = D + "ile/rive.wkt"; cadre = shapely.box(-LX, -LY, LX, LY)
    if os.path.exists(f_rive): poly = shapely.affinity.translate(shapely.from_wkt(open(f_rive).read()), -ox, -oy); poly = shapely.union_all([g for g in shapely.get_parts(shapely.intersection(poly, cadre)) if g.geom_type == "Polygon" and g.area > .5])
    else: poly = contour(eau, T); poly = shapely.union_all([g for g in shapely.get_parts(shapely.intersection(poly, cadre)) if g.geom_type == "Polygon" and g.area > 60])
    # terrain : bruit ôté sans adoucir les marches ; sous les bâtiments et contre la rive, valeurs reprises au sol voisin
    med = ndi.median_filter(mnt, 3); sol = np.where(np.abs(med - mnt) < .06, .5 * med + .5 * mnt, med); K = [(j, i) for j in range(-2, 3) for i in range(-2, 3)]
    for _ in range(2):
        s = np.zeros_like(sol); w = np.zeros_like(sol)
        for j, i in K: v = np.roll(sol, (j, i), (0, 1)); e = np.exp(-((v - sol) / .07) ** 2 - (i * i + j * j) / 5.); s += e * v; w += e
        sol = s / w
    xc, yc = np.meshgrid(np.arange(mnt.shape[1]) * .5 + .25 - LX - M, LY + M - .25 - np.arange(mnt.shape[0]) * .5); dr = np.full(xc.shape, 1e3) if poly.is_empty else shapely.distance(shapely.boundary(poly), shapely.points(xc, yc)); dans = shapely.contains_xy(poly, xc, yc); np.save(W + "eau_05.npy", dans[2 * M:-2 * M, 2 * M:-2 * M])
    trou = ndi.binary_dilation(dessous) | (~vu & (ndi.distance_transform_edt(~dessous) < 14))          # sous un toit, ou contre lui sans un seul point au sol : le MNT y est inventé
    rive = dans | (dr < .8); emp = shapely.union_all([shapely.make_valid(shapely.geometry.shape(f["geometry"])) for f in emprises()]); ile = ndi.binary_dilation(shapely.contains_xy(emp, xc + ox, yc + oy), iterations=3) & ~trou & ~rive
    plein = comble(np.where(trou, 0, sol), trou | rive | ile); ile &= sol - plein > 1.5; lab, k = ndi.label(ile); hm = np.r_[0, ndi.maximum(sol - plein, lab, np.arange(1, k + 1))][lab] if k else 0 * plein
    faux = ile & (hm > 7); sol = np.where(trou | rive | faux, plein, sol)                            # terrasse prise dans un bâtiment : gardée si elle est basse, sinon c'est un toit pris pour du sol
    marche = ndi.binary_dilation(np.hypot(*np.gradient(sol, .5)) > .8, iterations=2) & ~rive & ~trou; sol = le_long(sol, marche)
    HAUT = [(z, shapely.difference(shapely.affinity.translate(g, -ox, -oy), poly.buffer(1))) for z, g in plans() if g.intersects(shapely.box(*b).buffer(M))]      # Erdre, canal, douves, étangs : un fond un mètre sous leur propre niveau, des bords francs
    for z, g in HAUT:
        d_ = shapely.contains_xy(g, xc, yc); pr = shapely.contains_xy(g.buffer(2), xc, yc) & ~d_; sol = np.where(d_, z - 1, np.where(pr & ~dessous, np.maximum(sol, z + .12), sol))
    tol = np.where(trou, .5, np.where(relief("MNS", M) - mnt > 1.5, .12, .06)).astype("f4")
    # points imposés : bord du cadre tous les 2 m à l'altitude exacte du MNT, rive tous les mètres
    bx = np.arange(-LX, LX + .1, 2); by = np.arange(-LY, LY + .1, 2); B = np.concatenate([np.stack([bx, 0 * bx - LY], 1), np.stack([bx, 0 * bx + LY], 1), np.stack([0 * by[1:-1] - LX, by[1:-1]], 1), np.stack([0 * by[1:-1] + LX, by[1:-1]], 1)])
    rives = [shapely.segmentize(r, 1.) for g in shapely.get_parts(poly) for r in [g.exterior, *g.interiors]]; R = np.concatenate([np.zeros((0, 2)), *(shapely.get_coordinates(r)[:-1] for r in rives)]); surb = (np.abs(np.abs(R[:, 0]) - LX) < 1e-6) | (np.abs(np.abs(R[:, 1]) - LY) < 1e-6)
    inb = shapely.contains_xy(poly, B[:, 0], B[:, 1]) | (shapely.distance(poly, shapely.points(B)) < 1e-6); coins = R[surb]; coins = coins[[shapely.distance(shapely.boundary(cadre).difference(poly), shapely.Point(p)) < 1e-6 for p in coins]]
    zB = lire(mnt, B[:, 0], B[:, 1], marge=M)
    for z, g in HAUT: zB = np.where(shapely.contains_xy(g, B[:, 0], B[:, 1]), z - 1, zB)
    zR = lambda p: lire(sol, p[:, 0], p[:, 1], marge=M, ordre=0)
    def pied(z): return np.where(z < niv + .5, np.minimum(z, niv - .15), z)                          # grève : la terre passe un peu sous l'eau
    Rl = R[~surb]; fixe = np.concatenate([np.c_[B[~inb], zB[~inb]], np.c_[Rl, pied(zR(Rl))], np.c_[coins, pied(zR(coins))]])
    for z, g in HAUT:                                              # le bord des eaux hautes, imposé des deux côtés : sans lui, un triangle enjambe la marche et sort du pied des murs
        for r, zq in ((-.2, lambda c: np.full(len(c), z - 1)), (.3, lambda c: np.maximum(zR(c), z + .12))):
            q = shapely.get_coordinates(shapely.segmentize(shapely.simplify(shapely.buffer(g, r, join_style="mitre"), .1), 1.2)); q = np.unique(q.round(2), axis=0); q = q[(np.abs(q[:, 0]) < LX - .4) & (np.abs(q[:, 1]) < LY - .4)]; q = q[~shapely.contains_xy(poly.buffer(.5), q[:, 0], q[:, 1])] if not poly.is_empty else q
            fixe = np.concatenate([fixe, np.c_[q, zq(q)]]) if len(q) else fixe
    pts = fixe.copy()
    m = (np.abs(xc) < LX - .3) & (np.abs(yc) < LY - .3) & ~dans & (dr > .45); X, Y, Z, E = xc[m], yc[m], sol[m], tol[m]
    t0 = time.time(); G = np.stack([X, Y], 1)
    for tour in range(40):                                         # on ajoute, triangle par triangle, le point le plus mal rendu
        d = Delaunay(pts[:, :2]); s = d.find_simplex(G); tr = d.transform[s]; uv = np.einsum("ijk,ik->ij", tr[:, :2], G - tr[:, 2]); wz = pts[d.simplices[s], 2]; h = uv[:, 0] * wz[:, 0] + uv[:, 1] * wz[:, 1] + (1 - uv.sum(1)) * wz[:, 2]
        e = np.abs(h - Z) / E; o = np.lexsort((-e, s)); prem = o[np.r_[True, s[o][1:] != s[o][:-1]]]; prem = prem[e[prem] > 1]
        if len(prem) < 30 or len(pts) > 29000: break
        prem = prem[np.argsort(-e[prem])][:max(400, len(pts) // 3)]; pts = np.concatenate([pts, np.c_[G[prem], Z[prem]]])
    d = Delaunay(pts[:, :2]); f = d.simplices; c = pts[f, :2].mean(1); q = pts[f, :2]; ar = croix(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); f = np.where(ar[:, None] > 0, f, f[:, ::-1]); f = f[(np.abs(ar) > 1e-5) & ~shapely.contains_xy(poly, c[:, 0], c[:, 1])]
    print("maillage :", tour, "tours", len(pts), "points", len(f), "triangles", round(time.time() - t0), "s ; erreur 95 %% %.3f, 99 %% %.3f, max %.2f m (hors dessous de toits)" % (*np.percentile(np.abs(h - Z)[E < .4], [95, 99]), np.abs(h - Z)[E < .4].max()))
    # parois : toute arête de la terre qui donne sur l'eau descend jusqu'au fond ; puis le fond lui-même
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); cle = lambda e: e[:, 0].astype("i8") * len(pts) + e[:, 1]; seul = e[~np.isin(cle(e), cle(e[:, ::-1]))]; me = pts[seul].mean(1); seul = seul[(np.abs(np.abs(me[:, 0]) - LX) > 1e-3) & (np.abs(np.abs(me[:, 1]) - LY) > 1e-3)]
    V = [pts]; F = [f]; n = len(pts); a = pts[seul]; bas = a.copy(); bas[..., 2] = FOND; k = len(seul); V += [a[:, 0], a[:, 1], bas[:, 0], bas[:, 1]]; i = np.arange(k); F += [np.stack([n + i, n + 2 * k + i, n + k + i], 1), np.stack([n + k + i, n + 2 * k + i, n + 3 * k + i], 1)]; n += 4 * k
    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.intersection(shapely.buffer(poly, .3), cadre))):
        c = shapely.get_coordinates(t)[:3]; c = c if croix(c[1] - c[0], c[2] - c[0]) > 0 else c[::-1]; V.append(np.c_[c, [FOND] * 3]); F.append(np.array([[n, n + 1, n + 2]])); n += 3
    V, F = np.concatenate(V).astype("f4"), np.concatenate(F).astype("u4"); np.savez_compressed(S + "sol.npz", v=V, f=F); os.path.exists(S + "sol_brut.npz") and os.remove(S + "sol_brut.npz"); print(len(V), "sommets,", len(F), "triangles dont", 2 * k, "de paroi")
    large = shapely.intersection(shapely.buffer(poly, .6, join_style="mitre"), cadre)                # l'eau passe de 60 cm sous la terre : pas de jour à la rive
    json.dump({"niveau": niv, "polygones": [[[[round(x, 2), round(y, 2)] for x, y in r.coords[:-1]] for r in [g.exterior, *g.interiors]] for g in shapely.get_parts(large) if g.geom_type == "Polygon" and not g.is_empty]}, open(S + "eau.json", "w")); print("eau à", niv, "m,", round(poly.area), "m²")
    np.save(W + "terrain.npy", sol[2 * M:-2 * M, 2 * M:-2 * M])


# ---------------------------------------------------------------------------------------------- B. la photo
MP, PP = 50, .2                                                    # marge et pas de la photo d'origine (20 cm)


def rebouche(creux=5.5, aire=400):                                  # puits ouverts dans la rue (rampes de parking, fouilles) que le LiDAR a vus jusqu'au fond : on les referme au niveau du bord le plus bas
    a = np.load(W + "terrain.npy"); eau = np.load(W + "eau_05.npy"); base = np.where(eau, NIVEAU, a); m = np.full_like(base, 1e3); m[0], m[-1], m[:, 0], m[:, -1] = base[0], base[-1], base[:, 0], base[:, -1]
    for _ in range(6000):
        q = np.maximum(base, ndi.minimum_filter(m, 3))
        if np.array_equal(q, m): break
        m = q
    p = m - base; lab, k = ndi.label(p > .15); n_ = np.bincount(lab.ravel()); o = np.zeros(a.shape, bool)
    for i in range(1, k + 1):
        if n_[i] < 40: continue
        t = lab == i; f = t & (p > 1.5)
        if p[t].max() > creux and f.sum() / 4 < aire: o |= f; print("  refermé :", round(float(p[t].max()), 1), "m de creux,", round(f.sum() / 4), "m²")
    if not o.any(): return
    g = ndi.binary_dilation(o, iterations=2) & (p > .05); a = np.where(g, m, a); d = np.load(S + "sol.npz"); v = d["v"].copy(); j = np.clip((LY - v[:, 1]) * 2, 0, a.shape[0] - 1).astype(int); i = np.clip((v[:, 0] + LX) * 2, 0, a.shape[1] - 1).astype(int); k = g[j, i] & (v[:, 2] < m[j, i])
    v[k, 2] = m[j, i][k]; np.savez_compressed(S + "sol.npz", v=v, f=d["f"]); np.save(W + "terrain.npy", a); print("  ", int(k.sum()), "sommets relevés")


def photo():                                                       # couleurs et proche infrarouge, sans recompression
    import urllib.request as u
    for n, l in (("rvb", "HR.ORTHOIMAGERY.ORTHOPHOTOS"), ("irc", "ORTHOIMAGERY.ORTHOPHOTOS.IRC"), ("cosia", "IGNF_COSIA_2024-2026")):
        if os.path.exists(W + n + ".png"): continue
        q = f"https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&STYLES=&CRS=EPSG:2154&FORMAT=image/png&LAYERS={l}&BBOX={b[0] - MP},{b[1] - MP},{b[2] + MP},{b[3] + MP}&WIDTH={round((2 * LX + 2 * MP) / PP)}&HEIGHT={round((2 * LY + 2 * MP) / PP)}"
        for k in range(4):                                         # le serveur de l'IGN a des absences d'une minute
            try: im = u.urlopen(u.Request(q, headers={"User-Agent": "python"}), timeout=120).read(); break
            except OSError:
                if k == 3: raise
                time.sleep(20 * (k + 1))
        assert im[:4] == b"\x89PNG", im[:200]; open(W + n + ".part", "wb").write(im); os.replace(W + n + ".part", W + n + ".png")      # une panne ne laisse pas de photo vide derrière elle


def image(n):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; return np.asarray(Image.open(W + n + ".png").convert("RGB")).astype("f4")


def pix(a, x, y, ordre=1): return lire(a, x, y, PP, MP, ordre)


def devers():                                                      # un point haut de h mètres est vu en p + h (p - n) / H : n nadir, H hauteur de vol
    from scipy.optimize import minimize
    tri, bat = toits(); mnt = np.load(W + "terrain.npy"); g = np.log(image("rvb") @ [.3, .59, .11] + 15); E = {}
    for t, i, p in zip(np.round(tri / .02).astype(int), bat, tri):
        for k in range(3): a, c = tuple(t[k]), tuple(t[(k + 1) % 3]); E.setdefault((min(a, c), max(a, c)), []).append((p[k], p[(k + 1) % 3], i))
    P, N, Q = [], [], []
    for v in E.values():                                           # arêtes libres des toits : rives, décrochements
        if len(v) > 1: continue
        a, c, i = v[0]; d = c - a; l = np.hypot(*d[:2])
        if l < 2: continue
        n = int(l / .4); t = (np.arange(n) + .5) / n; P.append(a + t[:, None] * d); N.append(np.tile([d[1] / l, -d[0] / l], (n, 1))); Q.append(np.full(n, i))
    P, N, Q = map(np.concatenate, (P, N, Q)); h = P[:, 2] - lire(mnt, P[:, 0] + 1.5 * N[:, 0], P[:, 1] + 1.5 * N[:, 1]); x, y = P[:, 0], P[:, 1]
    def grad(s): q = ndi.gaussian_filter(g, s); gy, gx = np.gradient(q); return gx, -gy
    def force(G, x, y, m=slice(None)): return np.minimum(np.abs(pix(G[0], x, y) * N[m, 0] + pix(G[1], x, y) * N[m, 1]), .25)
    p = np.array([200., -200, 5800]); haut = h > 5
    for s in (2., 1.):
        G = grad(s); u = np.array([100, 100, 1000.]); f = lambda q: -force(G, x + h * (x - q[0] * 100) / q[2] / 1000, y + h * (y - q[1] * 100) / q[2] / 1000)[haut].mean(); q0 = p / u
        p = minimize(f, q0, method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-7, maxiter=500, initial_simplex=q0 + np.vstack([np.zeros(3), np.eye(3) * .5]))).x * u
    nx, ny, H = p; X, Y = x + h * (x - nx) / H, y + h * (y - ny) / H; G = grad(.9); D = np.zeros((bat.max() + 1, 2)); av, ap = [], []
    for i in range(len(D)):                                        # puis chaque bâtiment est calé à mieux que l'emprise de la BD TOPO : au plus 1 m
        m = np.flatnonzero((Q == i) & (h > 2)); 
        if len(m) < 25: continue
        pas = np.arange(-10, 11) * .1; s = np.array([[force(G, X[m] + dx, Y[m] + dy, m).mean() for dx in pas] for dy in pas]); s = ndi.gaussian_filter(s, .7) - .012 * (pas[None] ** 2 + pas[:, None] ** 2); j, k = np.unravel_index(s.argmax(), s.shape)
        if s[j, k] > 1.08 * s[10, 10]: D[i] = pas[k], pas[j]
    t = np.arange(-1.5, 1.51, .1)                                  # erreur restante, en travers de chaque arête
    for nm, d in (("modèle seul", 0 * D), ("avec calage par bâtiment", D)):
        V = np.stack([force(G, X + d[Q, 0] + k * N[:, 0], Y + d[Q, 1] + k * N[:, 1]) for k in t], 1); a = np.r_[0, np.cumsum((np.abs(np.diff(N, axis=0)) > 1e-3).any(1) | (np.hypot(*np.diff(P[:, :2], axis=0).T) > 1))]
        A = np.stack([np.bincount(a, V[:, k] * (h > 3)) for k in range(len(t))], 1); c = np.bincount(a); A = ndi.gaussian_filter1d(A[c > 12], 1, axis=1); e = t[A.argmax(1)]; e = np.abs(e[A.max(1) > 2 * np.median(A, 1)]); print(nm, ":", len(e), "arêtes nettes, écart médian %.2f m, 80 %% sous %.2f m, sous 50 cm : %d %%" % (np.median(e), np.percentile(e, 80), 100 * (e < .5).mean()))
    f = lambda x, y: ((x - nx) / H, (y - ny) / H); print("nadir local (%.0f, %.0f), hauteur de vol %.0f m ; décalage par mètre de hauteur : " % (nx, ny, H) + ", ".join("%s (%.3f, %.3f)" % (n, *f(x, y)) for n, x, y in (("SO", -LX, -LY), ("SE", LX, -LY), ("NO", -LX, LY), ("NE", LX, LY)))); print("calage par bâtiment, norme médiane %.2f m" % np.median(np.hypot(*D.T)), "nuls :", (D == 0).all(1).sum(), "/", len(D))
    json.dump({"nadir": [nx, ny], "H": H, "batiments": D.round(2).tolist()}, open(W + "devers.json", "w"))


@njit(parallel=False)
def _ombre(z, zp, sx, sy, sz, pas, zmax):                          # hauteur dont le rayon vers le soleil passe sous l'obstacle (> 0 : à l'ombre)
    H, L = z.shape; o = np.full((H, L), -99., "f4"); n = int(zmax / sz / pas) + 1
    for j in range(H):
        for i in range(L):
            for k in range(1, n):
                h = zp[j, i] + k * pas * sz; 
                if h > zmax: break
                u, v = i + k * sx, j - k * sy; a, c = int(u), int(v)
                if u < 0 or v < 0 or a >= L - 1 or c >= H - 1: break
                fu, fv = u - a, v - c; q = (z[c, a] * (1 - fu) + z[c, a + 1] * fu) * (1 - fv) + (z[c + 1, a] * (1 - fu) + z[c + 1, a + 1] * fu) * fv
                if q - h > o[j, i]: o[j, i] = q - h
    return o


def rayons(z, zp, az, ht, pas):                                    # azimut depuis le nord, hauteur, en degrés
    a, t = np.radians(az), np.tan(np.radians(ht)); return _ombre(z.astype("f4"), zp.astype("f4"), np.sin(a), np.cos(a), t, pas, float(np.percentile(z, 99.99)))


def soleil():                                                      # la direction qui range le mieux les pixels sombres du sol dans l'ombre calculée
    mns, mnt = relief("MNS", MP), relief("MNT", MP); h = mns - mnt; n = mns.shape[0]; c = (np.arange(n) + .5) * .5 - LX - MP; x, y = np.meshgrid(c, -c); g = ndi.gaussian_filter(np.log(image("rvb") @ [.3, .59, .11] + 8), 1.); g = pix(g, x, y); ir = ndi.gaussian_filter(image("irc"), (1, 1, 0)); nd = pix((ir[..., 0] - ir[..., 1]) / (ir.sum(-1) - ir[..., 2] + 8), x, y)
    eau = np.pad(np.load(W + "eau_05.npy"), 100, mode="edge"); m = (ndi.maximum_filter(h, 3) < .7) & ~ndi.binary_dilation(eau, iterations=6) & (nd < .25); m[:60] = m[-60:] = False; m[:, :60] = m[:, -60:] = False
    # le masque hors arbres : au printemps ils étaient nus, leur ombre d'été ne se calcule pas aussi bien
    demi = lambda a: ndi.uniform_filter(a, 2)[::2, ::2]; z1, z0, m1, g1 = demi(mns), demi(mnt), m[::2, ::2], demi(g)
    def note(az, ht): o = rayons(z1, z0, az, ht, 1.)[m1] > .3; return np.corrcoef(o, -g1[m1])[0, 1]
    az, ht = max(((a, t) for a in range(90, 300, 15) for t in range(20, 70, 8)), key=lambda q: note(*q))
    for da, dt in ((5, 3), (2, 1.5), (.7, .5), (.25, .25)):
        for _ in range(4):
            q = max(((az + i * da, ht + j * dt) for i in (-1, 0, 1) for j in (-1, 0, 1)), key=lambda q: note(*q))
            if q == (az, ht): break
            az, ht = q
    print("soleil de la photo : azimut %.1f°, hauteur %.1f°, corrélation %.2f" % (az, ht, note(az, ht)), "; à côté (+3°)", round(note(az + 3, ht), 2), round(note(az, ht + 3), 2)); json.dump({"azimut": az, "hauteur": ht}, open(W + "soleil.json", "w"))
    r = np.zeros((*m.shape, 3), "u1"); r[..., 0] = np.clip(np.exp(g), 0, 255); r[..., 1] = r[..., 0]; r[..., 2] = r[..., 0]; o = rayons(mns, mnt, az, ht, .5) > .3; r[o & m, 0] = 255
    from PIL import Image
    Image.fromarray(r[100:-100, 100:-100]).save(W + "ombre_controle.png")


PS, MS = 250 / 2048, 128                                          # pas des images livrées ; marge de travail, en pixels


def grille():
    n, m = round(2 * LY / PS) + 2 * MS, round(2 * LX / PS) + 2 * MS; return np.meshgrid((np.arange(m) + .5 - MS) * PS - LX, LY - (np.arange(n) + .5 - MS) * PS)


def agrandit(a, x, y, pas, marge, ordre=1): return np.stack([lire(a[..., k], x, y, pas, marge, ordre) for k in range(a.shape[2])], -1) if a.ndim == 3 else lire(a, x, y, pas, marge, ordre)


def redresse():                                                    # chaque pixel de toit et de sol va chercher la photo là où il est vu ; masques de ce qui est caché
    v = json.load(open(W + "devers.json")); (nx, ny), H = v["nadir"], v["H"]; cale = np.array(v["batiments"] + [[0, 0]]); x, y = grille(); M = 30
    rvb = np.log(image("rvb") + 6); mm = relief("MNT", M); t = np.load(W + "terrain.npy"); mm = mm.astype("f4"); mm[2 * M:-2 * M, 2 * M:-2 * M] = np.where(np.load(W + "eau_05.npy"), 2.2, t)
    mnt = lire(mm, x, y, marge=M).astype("f4"); mns = lire(relief("MNS", M), x, y, marge=M).astype("f4"); zt, qb = raster(*toits(), PS, MS * PS); toit = qb >= 0; zt = np.where(toit, zt, mnt)
    ir = image("irc"); nd = pix((ir[..., 0] - ir[..., 1]) / (ir[..., 0] + ir[..., 1] + 8), x, y); co = image("cosia"); L = np.array([(206, 112, 121), (166, 170, 183), (51, 117, 161), (76, 145, 41), (18, 100, 33), (140, 215, 106), (181, 195, 53), (152, 119, 82), (222, 207, 85), (208, 163, 73)]); K = np.array([1, 2, 3, 4, 4, 5, 5, 6, 6, 6], "u1")
    c = K[np.stack([np.abs(co - l).sum(-1) for l in L]).argmin(0)]; c = lire(c, x, y, PP, MP, 0).astype("u1")
    encore = ndi.binary_dilation((c == 1) | (c == 4) | (nd > .12), iterations=12)                    # ce que le vol de 2024 a vu et que la photo montre encore
    haut = np.where(toit, zt, np.where((mns - mnt > 2.5) & encore, mns, mnt)) - mnt                  # bâti net, le reste d'après le relief
    dx, dy = (x - nx) / H, (y - ny) / H; J, I = np.mgrid[:x.shape[0], :x.shape[1]].astype("f4")
    def cache(h, seuil):                                                                       # le même rayon, plus haut : y a-t-il quelque chose ?
        o = np.zeros(x.shape, bool)
        for k in np.arange(2., 46, 1.5):
            z = ndi.map_coordinates(haut, [J + k * dy / PS, I - k * dx / PS], order=0, mode="nearest"); o |= z > h + k + seuil
        return o
    d = cale[qb]; ht = zt - mnt; X, Y = x + ht * dx + d[..., 0], y + ht * dy + d[..., 1]; T = np.stack([pix(rvb[..., k], X, Y, 3) for k in range(3)], -1).astype("f4"); T[~toit] = 0
    G = np.stack([pix(rvb[..., k], x, y, 3) for k in range(3)], -1).astype("f4"); ct = cache(ht, .8) & toit; ct = (ndi.binary_dilation(ct, iterations=4) | (ndi.maximum_filter(np.where(toit, ht, 0), 11) > ht + 1.5)) & toit; cs = cache(0 * ht, 0.) & ~toit
    cs = ndi.binary_dilation(cs | toit, iterations=6) & ~toit                                        # 70 cm de sûreté au pied des murs
    veg = mns - mnt > 1.5; arb = (c == 4) | (ndi.binary_dilation(veg & ~toit, iterations=8) & (nd > .12)); arb = ndi.binary_dilation(ndi.binary_opening(arb, iterations=2), np.hypot(*np.mgrid[-5:6, -5:6]) < 5.4) & ~toit
    eau = lire(np.load(W + "eau_05.npy").astype("f4"), x, y) > .5
    import laspy
    p = laspy.read(releve(f"{D}{nom}.las")); C = np.asarray(p.classification); px, py = np.asarray(p.x) - ox, np.asarray(p.y) - oy; hz = np.asarray(p.z) - lire(relief("MNT", 15), px, py, marge=15); n5 = round(2 * LX + 40), round(2 * LY + 40)
    h2 = lambda m: ndi.gaussian_filter(np.histogram2d(LY + 20 - py[m], px[m] + LX + 20, bins=(n5[1], n5[0]), range=((0, n5[1]), (0, n5[0])))[0], 1.5); bv = h2(np.isin(C, (3, 4)) & (hz > .25) & (hz < 3)); fv = bv / (bv + h2(C == 2) + .3); basse = lire(fv.astype("f4"), x, y, 1., 20)      # part de broussaille près du sol, même sous les couronnes
    q = np.isin(C, (1, 64)) & (hz > 12)                                                             # grues et mâts : hauts, hors toits et feuillages
    dresse = ndi.binary_dilation((mns - mnt > 3) & ~toit, iterations=4)
    np.savez(W + "redresse.npz", basse=basse.astype("f4"), mat=lire((np.histogram2d(LY + 20 - py[q], px[q] + LX + 20, bins=(n5[1], n5[0]), range=((0, n5[1]), (0, n5[0])))[0] > 0).astype("f4"), x, y, 1., 20) > .3, dresse=dresse, haut=(mns - mnt).astype("f4"), T=T, G=G, toit=toit, qb=qb.astype("i2"), ht=ht, ct=ct, cs=cs, arb=arb, eau=eau, classe=c, nd=nd.astype("f4")); print("caché : %.1f %% des toits, %.1f %% du sol ; sous les arbres %.1f %% du sol" % (100 * ct.sum() / toit.sum(), 100 * cs.sum() / (~toit).sum(), 100 * arb.sum() / (~toit).sum()))


Q = 4


def bas(v): h, l = v.shape[0] // Q, v.shape[1] // Q; return v[:h * Q, :l * Q].reshape(h, Q, l, Q, *v.shape[2:]).mean((1, 3), dtype="f4")


def haut(v):                                                       # du quart à la pleine taille, en bilinéaire
    def un(v, ax): n = v.shape[ax]; t = (np.arange(n * Q) + .5) / Q - .5; i = np.clip(np.floor(t).astype(int), 0, n - 2); f = np.clip(t - i, 0, 1).astype("f4").reshape([-1 if k == ax else 1 for k in range(v.ndim)]); return np.take(v, i, ax) * (1 - f) + np.take(v, i + 1, ax) * f
    return un(un(v, 0), 1)


def mediane(a, m): b_ = bas(bas(a)); n = max(3, int(m / PS / Q / Q) | 1); return haut(haut(ndi.median_filter(b_, (n, n) + (1,) * (a.ndim - 2))))      # médiane locale, fenêtre en mètres


def flou(a, m, sig, grand=True):                                   # moyenne locale (sig en mètres) des seuls pixels de m, et leur poids ; calculée au quart
    f = lambda v: ndi.gaussian_filter(v, sig / PS / Q, truncate=3); P = f(bas(m.astype("f4"))); r = np.stack([f(bas(a[..., k] * m)) / (P + 1e-5) for k in range(a.shape[2])], -1)
    return (haut(r), haut(P)) if grand else (r, P)


def relume(A, ok, o, cl, part, prior, nom_):                           # A : couleurs en log ; o : ombre calculée ; cl : nature du sol ; rend l'image éclaircie, le masque adouci et la bande de bord
    sd = (ndi.distance_transform_edt(o) - ndi.distance_transform_edt(~o)).astype("f4") * PS; L, S_ = ok & (sd < -1.2), ok & (sd > .8)
    if min(L.sum(), S_.sum()) < 500: print(nom_, ": trop peu d'ombre pour la mesurer, photo laissée telle quelle"); return A.astype("f4"), np.zeros(ok.shape, bool), np.full(ok.shape, -99, "f4"), np.zeros(ok.shape, "f4")
    mL, pL = flou(A, L, 7.); mS, pS = flou(A, S_, 7.); g = np.random.default_rng(1); f = lambda m, c: (A[m] - c[m])[g.integers(0, m.sum(), 200000)]
    C = np.cov(np.r_[f(L, mL), f(S_, mS)].T); glo = np.median(A[L], 0) - np.median(A[S_], 0); w = np.linalg.solve(C + 1e-3 * np.eye(3), glo); w /= w @ glo                          # direction qui sépare le mieux ombre et soleil
    cL = np.where(pL[..., None] > .02, mL, np.median(A[L], 0)); cL = np.maximum(cL, np.median(A[L], 0) - .3 * glo) if part > .7 else cL; cS = np.where(pS[..., None] > .02, mS, cL - glo); cS = np.minimum(cS, cL - .8 * glo); a = ((cL - A) @ w) / np.maximum((cL - cS) @ w, .4); a = ndi.gaussian_filter(np.clip(a, -.5, 1.5), 1.5)
    M = (a - .4 + prior * np.clip(sd / 1.5, -1, 1) > 0) & ok; M = ndi.binary_opening(ndi.median_filter(M, 7), iterations=2); lab, _ = ndi.label(M); t = np.bincount(lab.ravel()); t[0] = 0; M = t[lab] > 150; lab, _ = ndi.label(~M); t = np.bincount(lab.ravel()); t[0] = 0; M = t[lab] < 150
    d = (ndi.distance_transform_edt(M) - ndi.distance_transform_edt(~M)).astype("f4") * PS; rL, rS = ok & (d < -1) & (d > -3.5), ok & (d > .8) & (d < 3.3); vL, wL = flou(A, rL, 1.4); vS, wS = flou(A, rS, 1.4); k = vL - vS; ww = np.minimum(wL, wS); sel = (ww > .03) & ok & (np.abs(d) < 1.5)
    k0 = np.median(k[sel], 0); mad = np.median(np.abs(k[sel] - k0), 0) + .05; bon = sel & ((np.abs(k - k0) / mad).max(-1) < 2.5); lo, pl = flou(k, bon, 3.); K = k0 + (lo - k0) * (pl / (pl + .02))[..., None]    # rapport soleil / ombre mesuré de part et d'autre des bords
    if 1:                                                          # et surtout : amener chaque ombre au niveau du sol éclairé voisin de même nature
        Km = K.copy()
        for c in np.unique(cl[ok & M]):
            q = cl == c; e = ok & ~M & q & (d < -1); ref = np.median(A[e], 0) if e.sum() > 3000 else np.median(A[rL], 0); a1, p1 = flou(A, e, 9., False); a2, p2 = flou(A, ok & q & (d > .7), 3., False); a1 = ref + (a1 - ref) * (p1 / (p1 + .01))[..., None]; m = q & (haut(p2) > .01); Km[m] = haut(a1 - a2)[m]
        f = part * np.clip((d + .5) / 1.5, 0, 1)[..., None]; K = K * (1 - f) + Km * f; K = np.stack([ndi.gaussian_filter(K[..., q], 6) for q in range(3)], -1)
    K = np.clip(K, .4 * k0, 2.3 * k0)
    al = ndi.gaussian_filter(np.clip(((cL - A) @ w) / np.maximum(K @ w, .4), -.5, 1.5), 1.); s = np.clip(np.where(d > .6, (al - .15) / .4, al), 0, 1) * np.clip((d + 1.3) / .5, 0, 1); s = s.astype("f4")           # taches de soleil dans l'ombre : laissées
    ch = A - A.mean(-1, keepdims=True); net = np.stack([ndi.gaussian_filter(ch[..., q], 3) for q in range(3)], -1) + ndi.gaussian_filter(A.mean(-1), .7)[..., None]        # dans l'ombre, le bruit de couleur ressortirait
    R = A * (1 - s[..., None]) + net * s[..., None] + s[..., None] * K; print(nom_, ": ombre %.1f %%, gain médian (R, V, B) x%.2f x%.2f x%.2f ; séparation" % (100 * M.sum() / ok.sum(), *np.exp(k0)), w.round(2))
    if part > .7: p, q = ok & M & (d > 1) & (cl == 2), ok & ~M & (d < -1) & (cl == 2); e = np.median(R[p], 0) - np.median(R[q], 0); R -= s[..., None] * (e - e.mean()); print("dominante résiduelle ôtée", (e - e.mean()).round(3))
    return R.astype("f4"), M, d.astype("f4"), a


def ombres(quoi):
    z = np.load(W + "redresse.npz"); so = json.load(open(W + "soleil.json")); x, y = grille(); M = 50; q = 2; x2, y2 = x[::q, ::q] + PS / 2, y[::q, ::q] - PS / 2; mnt, mns = relief("MNT", M), relief("MNS", M); toit, ht = z["toit"], z["ht"]
    sol = lire(mnt, x2, y2, marge=M).astype("f4"); s = lire(mns, x2, y2, marge=M).astype("f4"); r = np.where(toit[::q, ::q], sol + ht[::q, ::q], 0); s = np.where(toit[::q, ::q], np.maximum(r, np.minimum(s, r + 3)), s); up = lambda a: ndi.zoom(a, q, order=1, grid_mode=True, mode="nearest")
    og = up(rayons(s, sol, so["azimut"], so["hauteur"], PS * q)) > 0; ot = up(rayons(s, np.maximum(s, r), so["azimut"], so["hauteur"], PS * q)) > .25
    vu = ~toit & ~z["cs"] & ~z["arb"] & ~z["eau"]; cl = z["classe"]; cl = np.where(cl == 5, 5, np.where(cl == 6, 6, 2)).astype("u1")
    tr, _ = toits(); N = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; a, h = np.radians(so["azimut"]), np.radians(so["hauteur"])
    face = np.r_[N @ [np.sin(a) * np.cos(h), np.cos(a) * np.cos(h), np.sin(h)], 0][raster(tr, np.arange(len(tr)), PS, MS * PS)[1]] > .38       # pan tourné vers le soleil ; l'autre est sombre par nature, pas par ombre portée
    if quoi == "sol": R, m, d, a = relume(z["G"], vu, og, cl, .9, .25, "sol"); o = og
    else: R, m, d, a = relume(z["T"], toit & ~z["ct"] & face, ot & toit, z["qb"] % 7, .6, .35, "toits"); o = ot
    np.savez(W + f"ombres_{quoi}.npz", R=R, m=m, d=d, o=o, a=a.astype("f4"))


def ombres_sol(): ombres("sol")
def ombres_toits(): ombres("toits")


# remplissage par morceaux copiés : chaque pixel inconnu prend celui dont l'entourage lui ressemble le plus, dans un sol de même nature
@njit(fastmath=True)
def _cout(I, conf, j, i, y, x, r, borne):
    H, L = conf.shape; c = 0.; w = 0.
    for v in range(-r, r + 1):
        a, d = j + v, y + v
        if a < 0 or a >= H or d < 0 or d >= H: continue
        for u in range(-r, r + 1):
            e, f = i + u, x + u
            if e < 0 or e >= L or f < 0 or f >= L: continue
            k = conf[a, e]; w += k; t0 = I[a, e, 0] - I[d, f, 0]; t1 = I[a, e, 1] - I[d, f, 1]; t2 = I[a, e, 2] - I[d, f, 2]; c += k * min(t0 * t0 + t1 * t1 + t2 * t2, .5)
        if c > borne * 1.0 * ((2 * r + 1) ** 2): return 1e9
    return c / w if w > 0 else 1e9


@njit(fastmath=True)
def _cherche(I, conf, src, cls, J, C, tours, r, R, graine):        # J : pour chaque inconnu, où copier
    np.random.seed(graine); H, L = conf.shape; n = len(cls); P = cls; m = P.shape[0]
    for t in range(tours):
        s = 1 if t % 2 == 0 else -1
        for q in range(m) if s > 0 else range(m - 1, -1, -1):
            j, i, c = P[q, 0], P[q, 1], P[q, 2]; by, bx = J[j, i, 0], J[j, i, 1]; b = _cout(I, conf, j, i, by, bx, r, 1e9) + 2e-6 * ((by - j) ** 2 + (bx - i) ** 2) * (400. / (R * R)) if by >= 0 else 1e9
            for dj, di in ((s, 0), (0, s)):
                a, e = j - dj, i - di
                if 0 <= a < H and 0 <= e < L and J[a, e, 0] >= 0:
                    y, x = J[a, e, 0] + dj, J[a, e, 1] + di
                    if 0 <= y < H and 0 <= x < L and src[y, x] == c and (y != by or x != bx):
                        k = _cout(I, conf, j, i, y, x, r, b) + 2e-6 * ((y - j) ** 2 + (x - i) ** 2) * (400. / (R * R))
                        if k < b: b, by, bx = k, y, x
            w = R
            cy, cx = (by, bx) if by >= 0 else (j, i)
            while w >= 1:
                for _ in range(1 if by >= 0 else 40):
                    y, x = cy + np.random.randint(-w, w + 1), cx + np.random.randint(-w, w + 1)
                    if 0 <= y < H and 0 <= x < L and src[y, x] == c:
                        k = _cout(I, conf, j, i, y, x, r, b) + 2e-6 * ((y - j) ** 2 + (x - i) ** 2) * (400. / (R * R))
                        if k < b: b, by, bx = k, y, x
                w = w // 2 if by >= 0 else (0 if w > 40 * R else w * 3)
            J[j, i, 0], J[j, i, 1] = by, bx; C[j, i] = b


@njit(fastmath=True)
def _vote(I, J, P, r, dur):
    N = np.empty((len(P), 3), "f4"); H, L = J.shape[:2]
    for q in range(len(P)):
        j, i = P[q, 0], P[q, 1]; a = np.zeros(3); w = 0.
        for v in range(-r, r + 1):
            for u in range(-r, r + 1):
                e, f = j + v, i + u
                if e < 0 or f < 0 or e >= H or f >= L or J[e, f, 0] < 0: continue
                y, x = J[e, f, 0] - v, J[e, f, 1] - u
                if y < 0 or x < 0 or y >= H or x >= L: continue
                k = np.exp(-(u * u + v * v) * dur); w += k
                for c in range(3): a[c] += k * I[y, x, c]
        for c in range(3): N[q, c] = a[c] / w if w > 0 else I[j, i, c]
    for q in range(len(P)): I[P[q, 0], P[q, 1]] = N[q]


def proche(src, P, forme):
    J = np.full((*forme, 2), -1, "i4")
    for k in np.unique(P[:, 2]): i = ndi.distance_transform_edt(src != k, return_distances=False, return_indices=True); q = P[P[:, 2] == k]; J[q[:, 0], q[:, 1]] = i[:, q[:, 0], q[:, 1]].T
    return J


def remplit(I, trou, src, nature, portee=14., niveaux=6, dit=""):  # I log-couleurs ; trou à remplir ; src : nature des pixels qu'on a le droit de copier (0 : aucun) ; nature voulue
    I = I.astype("f4").copy(); pyr = [(I, trou, src, nature)]
    for _ in range(niveaux - 1):
        a, t, s, c = pyr[-1]; h, l = a.shape[0] // 2, a.shape[1] // 2; k = (~t).astype("f4"); f = lambda v: v[:2 * h, :2 * l].reshape(h, 2, l, 2, *v.shape[2:]); w = f(k).sum((1, 3)); b = f(a * k[..., None]).sum((1, 3)) / np.maximum(w, 1e-6)[..., None]
        s4 = f(s).transpose(0, 2, 1, 3).reshape(h, l, 4); s2 = np.where((s4 == s4[..., :1]).all(-1), s4[..., 0], 0); c2 = f(c).transpose(0, 2, 1, 3).reshape(h, l, 4)[..., 0]; pyr.append((b, w < 2, s2.astype("u1"), c2))
    J = None
    for n in range(niveaux - 1, -1, -1):
        a, t, s, c = pyr[n]; a = a.astype("f4"); P = np.stack([*np.nonzero(t), c[t]], 1).astype("i4"); R = max(4, int(portee / PS / 2 ** n)); H, L = t.shape
        c_ok = np.array([(s == k).any() for k in range(256)]); P = P[c_ok[P[:, 2]]]
        if J is None:
            J = proche(s, P, (H, L)); i = ndi.distance_transform_edt(t, return_distances=False, return_indices=True); a = a[tuple(i)]
        else:
            J2 = np.full((H, L, 2), -1, "i4"); j, i = P[:, 0], P[:, 1]; p = J[np.minimum(j // 2, J.shape[0] - 1), np.minimum(i // 2, J.shape[1] - 1)]; v = np.where(p >= 0, p * 2 + np.stack([j % 2, i % 2], 1), -1); v[(v[:, 0] >= H) | (v[:, 1] >= L)] = -1
            bon = (v[:, 0] >= 0); bon[bon] = s[v[bon, 0], v[bon, 1]] == P[bon, 2]; J2[j[bon], i[bon]] = v[bon]; J2[j[~bon], i[~bon]] = proche(s, P[~bon], (H, L))[j[~bon], i[~bon]]; bon[:] = True; v = J2[j, i]; J = J2; i = ndi.distance_transform_edt(t, return_distances=False, return_indices=True); a = np.where(t[..., None], a[tuple(i)], a); m = bon; a[P[m, 0], P[m, 1]] = a[v[m, 0], v[m, 1]]
        d = ndi.distance_transform_edt(t).astype("f4"); conf = np.where(t, .25 + .75 * np.exp(-d / 3), 1.5).astype("f4"); C = np.zeros((H, L), "f4")
        for k in range({0: 1, 1: 1, 2: 3}.get(n, 6)): _cherche(a, conf, s, P, J, C, 2 if n > 1 else 1, 3 if n else 2, R, k + 10 * n); _vote(a, J, P, 2 if n else 1, .3 if n > 1 else 1.5 if n else 4.)
        pyr[n] = (a, t, s, c)
        if n == 0: print(dit, len(P), "pixels remplis", flush=True)
    return pyr[0][0], J


def bordure(ok, M, dehors, dedans):                                # bande de part et d'autre de la limite entre ombre et soleil
    a = ok & M; c = ok & ~M; return (c & (ndi.distance_transform_edt(~a) * PS < dehors)) | (a & (ndi.distance_transform_edt(~c) * PS < dedans))


def reconstruit_sol():
    z = np.load(W + "redresse.npz"); o = np.load(W + "ombres_sol.npz"); R, M, d = o["R"], o["m"], o["d"]; toit, eau, arb = z["toit"], z["eau"], z["arb"]; ok = ~toit & ~eau & ~z["cs"] & ~arb; c = z["classe"]
    # nature voulue : celle du sol connu alentour, de proche en proche ; 1 dur, 2 herbe, 3 terre
    nat = np.where(c == 5, 2, np.where(c == 6, 3, 1)).astype("u1"); nat[ok & (c != 5) & (c != 6) & (z["nd"] > .2)] = 2; v = np.stack([bas((ok & (nat == k)).astype("f4")) for k in (1, 2, 3)]); n = np.zeros(v.shape[1:], "u1")
    for sg in (1.5, 3, 6, 12, 40): q = np.stack([ndi.gaussian_filter(a, sg / PS / Q, truncate=2.5) for a in v]); m = (n == 0) & (q.sum(0) > .02); n[m] = q.argmax(0)[m] + 1
    n = np.repeat(np.repeat(np.maximum(n, 1), Q, 0), Q, 1); n[arb & (z["basse"] > .3)] = 2; n = np.where(arb, np.where(ndi.uniform_filter((n == 2).astype("f4"), 21) > .5, 2, np.where(n == 2, 1, n)), n); nature = np.where(ok, nat, n)
    # petites taches sombres et bleutées en plein soleil : passants, poteaux, treillis de grue et leur ombre
    g = R.mean(-1); r = round(.9 / PS); f = ndi.grey_closing(ndi.gaussian_filter(g, .7), size=2 * r - 1); t = f - ndi.gaussian_filter(g, .7); bleu = ndi.gaussian_filter(R[..., 2] - R[..., 0], 1); bleu -= mediane(bleu, 12); tache = ok & ~M & (nature != 2) & (t > .22) & (bleu > .02)
    mat = z["mat"] & ~ndi.binary_dilation(bas(toit.astype("f4")) > 0, iterations=10).repeat(Q, 0).repeat(Q, 1) & ~arb; lab, _ = ndi.label(ndi.binary_dilation(mat, iterations=8)); nb = np.bincount(lab.ravel()); nb[0] = 0; mat = nb[lab] > 8000; print("grues :", int((nb > 8000).sum())); mat = ndi.distance_transform_edt(~mat) * PS if mat.any() else np.full(ok.shape, 1e3); tache |= ok & ~M & (nature != 2) & (((haut(ndi.grey_closing(bas(g), size=9)) - g > .45) & (bleu > .05)) | ((haut(ndi.grey_closing(bas(g), size=15)) - g > .25) & (bleu > .02) & (mat < 60))); petit = ok & ~M & (nature != 2) & (ndi.gaussian_filter(t, .7) > .3); lab, _ = ndi.label(petit); nb = np.bincount(lab.ravel()); petit &= nb[lab] < 260; tache = ndi.binary_dilation(ndi.binary_opening(tache | petit, iterations=1), iterations=5) & ok & ~M
    teinte = np.abs((R[..., :2] - R[..., 1:]) - mediane(R[..., :2] - R[..., 1:], 20)).max(-1); vif = (nature == 1) & (ndi.gaussian_filter(teinte, 1) > .16)          # couleurs vives : à ne pas recopier ailleurs
    vif0 = ndi.binary_opening(vif, iterations=5); dresse = z["dresse"] & ~toit; tache |= ok & (dresse | (vif & (ndi.distance_transform_edt(~dresse) * PS < 4)) | ((mat < 45) & ndi.binary_dilation((ndi.gaussian_filter(R[..., 1] - R[..., 2], 1) > .15) & (teinte > .1), iterations=9)))               # grue, mâts : dessinés à plat, ils seraient faux
    eclat = ok & M & ((o["a"] < .5) | (np.abs(g - mediane(g, 6)) > .28)) & (nature == 1); eclat = ndi.binary_dilation(ndi.binary_opening(eclat), iterations=3) & ok & M; roux = R[..., 0] - R[..., 2]; roux -= mediane(roux, 12); eclat |= ndi.binary_dilation(ok & (d > -2.5) & (nature == 1) & ~vif0 & (ndi.gaussian_filter(roux, 1) > .07), iterations=2) & ok | (ok & M & (nature == 1) & (teinte > .1) & (ndi.distance_transform_edt(~toit) * PS < 3)); gros, _ = ndi.label(eclat); nb = np.bincount(gros.ravel()); eclat &= nb[gros] < 4000; tache |= eclat      # taches de soleil sous les feuillages
    blanc = (g - ndi.grey_opening(ndi.gaussian_filter(g, .7), size=13) > .17) & (nature == 1)
    pres = ndi.distance_transform_edt(toit) * PS < 2.5; rive = ndi.distance_transform_edt(eau) * PS < 2; trou = ~ok & (~toit | pres) & (~eau | rive) | bordure(ok, M, 1.4, .7) | tache
    src = np.where(ok & ~ndi.binary_dilation(trou | ~ok, iterations=3) & (d < -.8) & (ndi.maximum_filter(t, 5) < .3) & ~vif & ~blanc & (g > np.log(55)), nature, 0).astype("u1")
    for k in (2, 3):                                               # nature trop rare en plein soleil : on accepte aussi l'ombre éclaircie
        if (src == k).sum() < 40000: src[(nature == k) & ok & (g > np.log(55)) & ~ndi.binary_dilation(trou, iterations=3)] = k
    print("taches effacées : %.2f %% du sol" % (100 * tache.sum() / ok.sum()), "; sources", [(k, int((src == k).sum())) for k in (1, 2, 3)])
    i = ndi.distance_transform_edt(~ok | trou, return_distances=False, return_indices=True); R = np.where((ok | trou)[..., None], R, R[tuple(i)]); A, J = remplit(R, trou, src, nature, 16., 7, "sol")
    dur = nature == 1; q4, w4 = bas(np.where((dur & ok & ~trou)[..., None], A, 0)), bas((dur & ok & ~trou).astype("f4")); g4 = lambda v, sg: ndi.gaussian_filter(v, (sg / PS / Q,) * 2 + (0,) * (v.ndim - 2), truncate=3)     # les pièces rapportées prennent la teinte moyenne du sol qui les entoure
    cible, w = np.zeros_like(q4), np.zeros_like(w4)
    for sg in (2., 5., 12., 30.): v, u = g4(q4, sg), g4(w4, sg); f = np.clip(u / .15, 0, 1) * (1 - w); cible += f[..., None] * v / (u[..., None] + 1e-5); w += f
    e4 = bas((dur & (ok | trou)).astype("f4")); m4 = g4(bas(np.where((dur & (ok | trou))[..., None], A, 0)), 1.5) / (g4(e4, 1.5)[..., None] + 1e-5); A = A + (.8 * ndi.gaussian_filter((trou & dur).astype("f4"), 3))[..., None] * np.clip(haut(g4(cible / (w[..., None] + 1e-5), 1.) - m4), -.5, .5) * (dur & trou)[..., None]
    masse = ndi.gaussian_filter(((ndi.distance_transform_edt(arb) * PS > 2.5) & (nature == 2)).astype("f4"), 8)[..., None]; A = A * (1 - .6 * masse) + .6 * masse * (A - np.array([.38, .27, .36]))      # sous-bois : plus sombre, plus vert
    np.savez(W + "sol_plein.npz", A=A.astype("f4"), nature=nature, trou=trou, connu=ok | trou)


def reconstruit_toits():
    z = np.load(W + "redresse.npz"); o = np.load(W + "ombres_toits.npz"); toit = z["toit"]; ok = toit & ~z["ct"]; M = o["m"] & ok; n = np.where(toit, z["qb"] % 200 + 1, 0).astype("u1"); trou = (z["ct"] & toit) | bordure(ok, M, .9, .5); hb = np.where(toit, z["ht"], -5); marche = ndi.maximum_filter(hb, 19) - ndi.minimum_filter(hb, 19) > 1.5; R = o["R"]; i = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); R = R[tuple(i)]; src = np.where(ok & ~M & ~ndi.binary_dilation(trou, iterations=2) & ~marche & (np.abs(R.mean(-1) - mediane(R.mean(-1), 6)) < .35), n, 0).astype("u1")
    A, J = remplit(R, trou, src, n, 10., 6, "toits"); np.savez(W + "toits_plein.npz", A=A.astype("f4"), toit=toit)


EAU, NEUTRE = (44, 52, 50), (128, 125, 120)


def livre():                                                       # couleurs d'une surface sans éclairage, découpe en carrés de 250 m
    from PIL import Image
    z = np.load(W + "redresse.npz"); s = np.load(W + "sol_plein.npz"); t = np.load(W + "toits_plein.npz"); toit, eau = z["toit"], z["eau"]; M = np.load(W + "ombres_sol.npz")["m"]; dur = ~toit & ~eau & ~s["trou"] & (s["nature"] == 1) & ~M; lin = lambda a: np.clip((np.exp(a) - 6) / 255, 0, 1.2) ** 2.2
    ref = np.median(lin(s["A"][dur]), 0); g = ref.mean() / ref; k = .30 / ref.mean(); k = min(k, 1.)
    if dur.sum() < .04 * dur.size: print("sol dur trop rare (%.1f %%) pour servir d'étalon : gain commun" % (100 * dur.mean())); g, k = np.ones(3), .95      # sinon un seul chemin blanc assombrit tout le carré
    print("sol dur au soleil :", (ref ** (1 / 2.2) * 255).round(), "-> gain", (g * k).round(2)); json.dump((g ** .8 * k).tolist() if nom == "essai" else json.load(open(D + "essai_sol/gains.json")), open(W + "gains.json", "w"))
    def teint(a, c):
        a = a + .45 * (a - np.stack([ndi.gaussian_filter(a[..., q], 1.3) for q in range(3)], -1)).clip(-.25, .25); v = lin(a) * g ** .8 * k; l = v.mean(-1, keepdims=True); v = l + (v - l) * 1.12; v = np.clip(v, .004, None); p = .30 * k; v = p * (v / p) ** c; return np.clip(255 * np.clip(v, 0, .92) ** (1 / 2.2), 0, 255)
    A = teint(s["A"], 1.08); d1 = (~toit & ~eau & (s["nature"] == 1)).astype("f4"); f = ndi.gaussian_filter(((M | s["trou"]) & (d1 > 0)).astype("f4"), 4)[..., None]; cr = A - A.mean(-1, keepdims=True); v, w = flou(cr, d1 > 0, 2.5); A -= .55 * f * v * np.clip(w * 4, 0, 1)[..., None]   # sols durs relevés ou refaits : dominante divisée par deux
    r = np.random.default_rng(3).normal(0, 1, toit.shape).astype("f4"); r = (ndi.gaussian_filter(r, 1.2) * 6 + ndi.gaussian_filter(r, 12) * 40)[..., None]; f = ndi.gaussian_filter(s["connu"].astype("f4"), 3)[..., None] * s["connu"][..., None]; A = np.where(eau[..., None] & ~s["trou"][..., None], EAU, A * f + (np.array(NEUTRE) + r) * (1 - f))
    T = teint(t["A"], 1.05); i = ndi.distance_transform_edt(~toit, return_indices=True); dist, i = i; f = np.clip((dist - 8) / 16, 0, 1)[..., None]; T = T[tuple(i)] * (1 - f) + np.array(NEUTRE) * f
    mat = np.array([0, 60, 180, 120], "u1")[s["nature"]]; mat[eau & ~s["trou"]] = 0; mat[(z["basse"] > .3) & (mat != 0) & z["arb"]] = 180
    H, L = toit.shape; m = 2048
    for i in range((L - 2 * MS) // m):
        for j in range((H - 2 * MS) // m):
            q = (slice(H - MS - (j + 1) * m, H - MS - j * m), slice(MS + i * m, MS + (i + 1) * m))
            for n, a in (("sol", A), ("toits", T)): Image.fromarray(a[q].round().astype("u1")).save(f"{S}{n}_{i}_{j}.jpg", quality=85, optimize=True)
            v = mat[q].reshape(512, 4, 512, 4).transpose(0, 2, 1, 3).reshape(512, 512, 16); v = np.sort(v, -1)[..., 8]; Image.fromarray(v).save(f"{S}sol_matiere_{i}_{j}.png")
    print({n: round(100 * float((mat[~toit] == n).mean()), 1) for n in (0, 60, 120, 180, 240)})


if __name__ == "__main__":
    for e in sys.argv[2:]: t = time.time(); globals()[e](); print(e, round(time.time() - t), "s", flush=True)
