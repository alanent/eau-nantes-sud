"""Un arbre par houppier du LiDAR : place, pied, hauteur, rayon, bas de couronne ; l'essence vient de l'inventaire de la ville quand un arbre y est noté tout près.
    .venv/bin/python -I cartes/jumeau/arbres.py essai [controle.png]
Sortie : data/jumeau/ile/<cadre>/arbres.json = {types, champs, a: une ligne par arbre, base: hauteur du bas de couronne, repère, bilan}."""
import collections, json, os, sys
sys.path.insert(0, "cartes/jumeau")
import laspy, numpy as np, rasterio
from rasterio.features import rasterize
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from shapely.geometry import shape
import shapely
from skimage.segmentation import watershed
from preparer import CADRES, D, releve

P = .5; M = 15; O = [354500, 6688350]                              # maille, marge autour du cadre, origine du repère local (le milieu du cadre)
TERRASSES = [(1089., 976., 1100.5, 986.), (709., 839.5, 718., 845.), (400.5, 791.5, 402.5, 795.8)]      # tables et chaises que le LiDAR fait prendre pour des buissons (places du Bouffay, du Commerce et Graslin) : x0, y0, x1, y1 dans le repère de la page
PAS_ARBRES = [(383.6, 796.2), (399.4, 792.5)]                      # place Graslin : un lampadaire-bouquet et un arbuste en bac, dessinés par ajouts/places_ouest.js
TYPES = ["rond", "haut", "platane", "bouleau", "peuplier", "pin", "conifere", "jeune", "buisson", "haie", "palmier", "saule"]
GENRES = {"Platanus": "platane", **{g: "palmier" for g in ("Trachycarpus", "Cordyline", "Chamaerops", "Phoenix", "Washingtonia")}, "Salix": "saule", "Betula": "bouleau", "Pinus": "pin", **{g: "conifere" for g in "Abies Picea Cedrus Sequoia Sequoiadendron Metasequoia Taxodium Cupressus Cupressocyparis Chamaecyparis Calocedrus Thuja Cryptomeria Pseudotsuga Larix Tsuga Araucaria Taxus Juniperus Cunninghamia".split()}, "Metasequoïa": "conifere"}


def genre(e, h, r, con):                                           # le modèle d'après l'essence, sinon d'après la forme
    g = e.split(" ")[0] if e else ""
    if g in GENRES: return GENRES[g]
    if g == "Populus" and ("italica" in e.lower() or h > 6 * r): return "peuplier"
    if con and not g: return "conifere"
    if h < 6.5 and r < 2.1: return "jeune"
    if h > 7.5 * r and h > 9: return "peuplier"
    return "haut" if h > 3.1 * r else "rond"


def lire(nom, b):                                                  # le nuage et les rasters du cadre élargi de M mètres
    s = laspy.read(releve(D + nom + ".las")); x, y, z = np.asarray(s.x), np.asarray(s.y), np.asarray(s.z); c = np.asarray(s.classification); nr = np.asarray(s.number_of_returns)
    W, H = int((b[2] - b[0] + 2 * M) / P), int((b[3] - b[1] + 2 * M) / P); tr = rasterio.transform.from_origin(b[0] - M, b[3] + M, P, P)
    with rasterio.open(D + "MNT_metropole.vrt") as r: mnt = r.read(1, window=rasterio.windows.from_bounds(b[0] - M, b[1] - M, b[2] + M, b[3] + M, r.transform), boundless=True, fill_value=np.nan)
    mnt = np.where(np.isfinite(mnt) & (mnt > -50), mnt, np.nan); mnt = mnt[tuple(nd.distance_transform_edt(np.isnan(mnt), return_distances=False, return_indices=True))]
    j = ((x - b[0] + M) / P).astype(int); i = ((b[3] + M - y) / P).astype(int); k = (i >= 0) & (i < H) & (j >= 0) & (j < W); x, y, z, c, nr, i, j = (q[k] for q in (x, y, z, c, nr, i, j))
    h = z - nd.map_coordinates(mnt, [(b[3] + M - y) / P - .5, (x - b[0] + M) / P - .5], order=1, mode="nearest")
    em = [shape(f["geometry"]) for f in json.load(open(f"{D}{nom}_emprises.geojson"))["features"]]
    bati = rasterize([(g, 1) for g in em], out_shape=(H, W), transform=tr, dtype="u1") > 0 if em else np.zeros((H, W), bool)
    b6 = np.zeros((H, W), int); np.add.at(b6, (i[(c == 6) & (h > 2)], j[(c == 6) & (h > 2)]), 1)   # et les toits que la carte ignore
    return x, y, z, c, nr, i, j, h, mnt, (bati & (nd.uniform_filter((b6 > 0).astype("f4"), 3) > .3)) | (b6 >= 2)


def photo(b, nom):                                                   # la photo aérienne à 20 cm : indice de vert et clarté, en repère Lambert-93
    from PIL import Image
    import glob, os
    o = np.zeros(((b[3] - b[1]) * 5, (b[2] - b[0]) * 5, 3), "f4")
    for g in glob.glob(D + "ortho/*.jpg"):
        X, Y = map(int, os.path.basename(g)[:-4].split("_"))
        if b[0] <= X < b[2] and b[1] <= Y < b[3]: i, j = (b[3] - Y - 250) * 5, (X - b[0]) * 5; o[i:i + 1250, j:j + 1250] = np.asarray(Image.open(g).convert("RGB").resize((1250, 1250), Image.BOX))
    if os.path.exists(f"{D}{nom}_sol/rvb.png"): Image.MAX_IMAGE_PIXELS = None; o = np.asarray(Image.open(f"{D}{nom}_sol/rvb.png").convert("RGB")).astype("f4")[250:-250, 250:-250]
    s = o.sum(2) + 1; vert = (2 * o[..., 1] - o[..., 0] - o[..., 2]) / s; lum = s / 3

    def lire(x, y, r):                                             # médianes dans un disque ; None hors du cadre
        i, j = int((b[3] - y) * 5), int((x - b[0]) * 5); k = max(2, int(r * 5)); a = slice(max(0, i - k), i + k + 1), slice(max(0, j - k), j + k + 1)
        if not (0 <= i < vert.shape[0] and 0 <= j < vert.shape[1]): return None
        return float(np.median(vert[a])), float(np.median(lum[a]))
    return lire


def inventaire():
    b = open("app/site/jumeau/donnees/arbres.bin", "rb").read(); n = int(np.frombuffer(b, "<u4", 2)[1]); o = 8; out = []
    for t in ("<u2", "<u2", "<u2", "<u2", "u1", "u1", "u1"): a = np.frombuffer(b, t, n, o); o += a.nbytes; out.append(a)
    x, y, e, an, h, r, dr = out; return x / 1.5 + 328000, y / 2 + 6676200, e, h / 4, r / 4, dr


def main(nom, controle=None):
    b = CADRES[nom]; O[:] = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2; x, y, z, c, nr, i, j, h, mnt, bati = lire(nom, b); H, W = mnt.shape
    v = (c >= 3) & (c <= 5) & (h > .4) & (h < 45) & ~bati[i, j]; n = np.zeros((H, W)); mx = np.zeros((H, W)); multi = np.zeros((H, W)); sol = np.zeros((H, W)); durs = np.zeros((H, W))
    np.add.at(n, (i[v], j[v]), 1); np.maximum.at(mx, (i[v], j[v]), h[v]); np.add.at(multi, (i[v], j[v]), nr[v] > 1); g = c == 2; np.add.at(sol, (i[g], j[g]), 1); g = (c == 1) & (h > 1.5); np.add.at(durs, (i[g], j[g]), 1)
    # 1. les houppiers : cimes du relief lissé, puis partage des eaux ; plus l'arbre est haut, plus on cherche loin une cime voisine
    plein = nd.grey_closing(mx, 3); can = nd.binary_opening(plein > 2.2, np.ones((2, 2))); can = nd.binary_closing(can, np.ones((3, 3))) & ~bati; lis = nd.gaussian_filter(np.where(can, plein, 0), 1.3)
    pic = can & (lis > 1.6) & (lis == nd.maximum_filter(lis, 5))
    dense = nd.uniform_filter(n, 7) > 4.5                              # feuillage dense en mars : persistants et conifères, aux cimes plus serrées
    for h0, d in ((5, 3), (8, 4.5), (13, 6), (18, 8)): pic &= (lis < h0) | (lis == nd.maximum_filter(lis, footprint=np.hypot(*np.mgrid[-d:d + .1:P, -d:d + .1:P]) <= d / 1.6)) | (dense & (lis == nd.maximum_filter(lis, 7)))
    lab, _ = nd.label(pic, np.ones((3, 3))); seg = watershed(-lis, lab, mask=can); N = seg.max(); idx = np.arange(1, N + 1)
    tree = cKDTree(np.c_[inv[0], inv[1]]) if (inv := inventaire()) else None; ess = json.load(open("app/site/jumeau/donnees/especes.json"))
    s = seg[i, j]; ov = np.flatnonzero(v & (s > 0)); ov = ov[np.argsort(s[ov], kind="stable")]; bornes = np.searchsorted(s[ov], np.arange(1, N + 2)); boites = nd.find_objects(seg)
    A, BAS, FEU, rejets, pris = [], [], [], collections.Counter(), set(); rng = np.random.default_rng(3); foto = photo(b, nom)
    for k in range(1, N + 1):
        q = ov[bornes[k - 1]:bornes[k]]
        if boites[k - 1] is None or len(q) < 12: rejets["trop peu de points"] += 1; continue
        w = seg[boites[k - 1]] == k; aire = w.sum() * P * P; hq = h[q]; ha = float(np.percentile(hq, 99.5)); px, py = x[q], y[q]
        cov = np.cov(np.c_[px, py].T); la = np.sqrt(np.maximum(np.linalg.eigvalsh(cov), 1e-4)); allonge = la[1] / la[0]
        m1 = multi[boites[k - 1]][w].sum() / max(n[boites[k - 1]][w].sum(), 1); du = durs[boites[k - 1]][w].sum() / len(q)
        if ha < 2.2 or aire < .7: rejets["minuscule"] += 1; continue
        if (allonge > 4.5 and ha > 5) or (m1 < .06 and ha > 4) or du > 1.5: rejets["mât, flèche ou façade"] += 1; continue
        e = np.ones(len(q)) if ha < 3 else np.clip(hq / ha, .2, 1); cx, cy = np.average(px, weights=e), np.average(py, weights=e)      # le tronc : le milieu de la couronne
        p_ = foto(cx, cy, .7 * np.sqrt(aire / np.pi))
        if p_ and ((p_[1] > 110 and p_[0] < .025) or (p_[1] > 75 and p_[0] < -.005)): rejets["abattu depuis le vol (photo)"] += 1; continue
        d = np.hypot(px - cx, py - cy); r = float(np.clip(.5 * np.sqrt(aire / np.pi) + .5 * np.percentile(d, 93), .5, .62 * ha + .6))
        pr = np.sort(hq[hq > .12 * ha]); bas = float(np.percentile(pr, 6)) if len(pr) > 8 else .2 * ha; bas = min(bas, .55 * ha)
        # conifère ? pointu et opaque en mars, quand les feuillus sont nus
        cone = float(np.median(plein[boites[k - 1]][w]) / ha); dens = (d < r).sum() / (np.pi * r * r); con = ha > 5 and cone < .64 and dens > 18
        esp, src = "", ""
        for dd, a in zip(*tree.query([cx, cy], 4)):
            if dd < min(3.2, 1.5 + .5 * r) and a not in pris and ha > 1.8: esp = "" if ess[inv[2][a]].startswith(("Inconnu", "EMPLACEMENT")) else ess[inv[2][a]]; pris.add(a); src = a; break
        zp = float(mnt[int(np.clip((b[3] + M - cy) / P, 0, H - 1)), int(np.clip((cx - b[0] + M) / P, 0, W - 1))])
        if not esp and ha > 9 and ha > 6.5 * r: rejets["mât, flèche ou façade"] += 1; continue
        A.append([cx, cy, zp, ha, r, "", 0, 0, esp]); BAS.append(bas); FEU.append((con, cone, dens, m1, src))
    # 2. essence inconnue : les voisins de même taille décident quand la forme hésite
    XY = np.array([a[:2] for a in A]); t2 = cKDTree(XY); con = np.array([f[0] for f in FEU])
    for k, a in enumerate(A):
        vo = [m for m in t2.query_ball_point(XY[k], 14) if m != k and A[m][3] > 5]; c2 = con[k] or (len(vo) >= 3 and con[vo].mean() > .6 and FEU[k][2] > 18 and FEU[k][1] < .72)
        a[5] = genre(a[8], a[3], a[4], bool(c2) and a[3] > 4)
    nb = len(A); XY = [tuple(a[:2]) for a in A]; t2 = cKDTree(XY); ajoutes = 0      # l'inventaire connaît de jeunes arbres que le vol n'a pas vus : gardés si la photo est verte
    for a in np.flatnonzero((inv[0] >= b[0]) & (inv[0] < b[2]) & (inv[1] >= b[1]) & (inv[1] < b[3])):
        X, Y = float(inv[0][a]), float(inv[1][a]); q = int((b[3] + M - Y) / P), int((X - b[0] + M) / P); e_ = ess[inv[2][a]]
        if a in pris or bati[q] or e_.startswith("EMPLACEMENT") or any(np.hypot(A[m][0] - X, A[m][1] - Y) < max(2.2, .85 * A[m][4]) for m in t2.query_ball_point([X, Y], 12)): continue
        p_ = foto(X, Y, 1.0)
        if p_ is None or p_[0] < .06: continue
        ha = float(np.clip(inv[3][a], 2.5, 6)); A.append([X, Y, float(mnt[q]), ha, float(np.clip(inv[4][a] / 2, .7, .3 * ha)), "", 0, 0, "" if e_ == "Inconnu" else e_]); BAS.append(.3 * ha); A[-1][5] = genre(A[-1][8], ha, A[-1][4], False); ajoutes += 1
    # 3. buissons et haies : la végétation de 0,6 à 2,2 m, hors des couronnes ; une bande étroite et longue est une haie, tournée dans son sens
    bas_ = nd.binary_opening((plein > .6) & (nd.uniform_filter(n, 3) > .8) & ~bati & ~nd.binary_dilation(can, iterations=1) & ~nd.binary_dilation(durs > 2), np.ones((2, 2))); dist = nd.distance_transform_edt(bas_) * P
    lb, nl = nd.label(bas_, np.ones((3, 3)))
    for k, bo in enumerate(nd.find_objects(lb), 1):
        ii, jj = np.nonzero(lb[bo] == k); 
        if len(ii) < 5: continue
        ii += bo[0].start; jj += bo[1].start; hm = float(np.median(plein[ii, jj])); p = np.c_[jj, -ii] * P; larg = 2 * np.percentile(dist[ii, jj], 92); long_ = len(ii) * P * P / max(larg, .5); haie = larg < 3 and long_ > 4.5 and hm > .7
        ordre = np.argsort(-dist[ii, jj] + rng.uniform(0, .3, len(ii))); reste = np.ones(len(ii), bool)
        for m in ordre:                                              # semis serré : chaque touffe couvre son rayon
            if not reste[m]: continue
            r = float(np.clip(dist[ii[m], jj[m]] * (1.05 if haie else 1.15) + (.15 if haie else .1), .5, 1.7)); dd = np.hypot(*(p - p[m]).T); reste &= dd > r * 1.05; lo = p[dd < 3.2]; an = 0.
            if haie and len(lo) > 3: vv = np.linalg.eigh(np.cov(lo.T))[1][:, 1]; an = float(np.arctan2(vv[1], vv[0]))
            i0, j0 = ii[m], jj[m]; hh = float(np.clip(plein[i0, j0], .6, 2.6))
            A.append([b[0] - M + (j0 + .5) * P, b[3] + M - (i0 + .5) * P, float(mnt[i0, j0]), hh, r, "haie" if haie else "buisson", an, 0, ""]); BAS.append(0.)
    # une cime qui dépasse le quai a son milieu au-dessus de l'eau : le pied revient sur la berge, la cime reste à son altitude
    f_eau = f"{D}{nom}/eau.json"; eau = json.load(open(f_eau))["polygones"] if os.path.exists(f_eau) else []; rives = 0
    if eau:
        G = shapely.union_all([shapely.make_valid(shapely.Polygon(np.array(q[0]) + O, [np.array(t) + O for t in q[1:]])) for q in eau]); terre = shapely.box(b[0] - M + 2, b[1] - M + 2, b[2] + M - 2, b[3] + M - 2).difference(G.buffer(1.1)); pres = G.buffer(.5); mouille = shapely.contains_xy(pres, [a[0] for a in A], [a[1] for a in A]); garde = np.ones(len(A), bool)
        for k in np.flatnonzero(mouille):
            a = A[k]; pt = shapely.Point(a[0], a[1])
            if a[5] in ("buisson", "haie") or terre.is_empty: garde[k] = not G.contains(pt); continue
            q = shapely.get_coordinates(shapely.shortest_line(pt, terre))[1]; z1 = float(mnt[int(np.clip((b[3] + M - q[1]) / P, 0, H - 1)), int(np.clip((q[0] - b[0] + M) / P, 0, W - 1))]); h1 = a[2] + a[3] - z1; d1 = float(np.hypot(*(q - a[:2])))
            if d1 > a[4] + 3 or h1 < 1.6: garde[k] = False; continue
            BAS[k] = max(.1 * h1, BAS[k] - (z1 - a[2])); a[0], a[1], a[2], a[3] = float(q[0]), float(q[1]), z1, h1; a[4] = min(a[4], .62 * h1 + .6); rives += 1
        rejets["dans l'eau"] += int((~garde).sum()); nb0 = nb; nb = int(garde[:nb].sum()); FEU = [f for f, g_ in zip(FEU, garde[:nb0]) if g_]; A = [a for a, g_ in zip(A, garde) if g_]; BAS = [q for q, g_ in zip(BAS, garde) if g_]
    cu = np.array([(.93983 * x + .34166 * y, .93983 * y - .34166 * x) for x, y in ((a[0] - 354617.8, a[1] - 6688760.) for a in A)]).reshape(-1, 2); garde = [not (a[5] in ("buisson", "haie") and (69 < u < 86 and -14.5 < v < 1.5 or -22 < u < -15.5 and -6 < v < 1.5)) for a, (u, v) in zip(A, cu)]      # la cour et le puits du mémorial, modelés à part
    garde = [g_ and not (a[5] in ("buisson", "haie") and any(x0 < a[0] - 354500 < x1 and y0 < a[1] - 6688350 < y1 for x0, y0, x1, y1 in TERRASSES)) for a, g_ in zip(A, garde)]
    garde = [g_ and not any(np.hypot(a[0] - 354500 - x, a[1] - 6688350 - y) < .6 for x, y in PAS_ARBRES) for a, g_ in zip(A, garde)]
    nb = sum(garde[:nb]); FEU = [f for f, g_ in zip(FEU, garde) if g_]; BAS = [q for q, g_ in zip(BAS, garde) if g_]; A = [a for a, g_ in zip(A, garde) if g_]
    # 4. dans le cadre seulement, en repère local
    out, bs = [], []; dans = [b[0] <= a[0] < b[2] and b[1] <= a[1] < b[3] for a in A]
    for a, bb, ok in zip(A, BAS, dans):
        if not ok: continue
        if a[5] != "haie": a[6] = rng.uniform(0, 2 * np.pi)
        out.append([round(a[0] - O[0], 2), round(a[1] - O[1], 2), round(a[2], 2), round(a[3], 2), round(a[4], 2), TYPES.index(a[5]), round(a[6] % (2 * np.pi), 2), round(float(rng.beta(3, 3)), 2), a[8]]); bs.append(round(bb, 2))
    gr = np.array([o[3] for o in out if TYPES[o[5]] not in ("buisson", "haie")]); hi = [(o[3], inv[3][f[4]], inv[5][f[4]] & 1) for o, f in zip([a for a, d in zip(A[:nb], dans[:nb]) if d], [f for f, d in zip(FEU, dans[:nb]) if d]) if f[4] != ""]
    m = (inv[0] >= b[0]) & (inv[0] < b[2]) & (inv[1] >= b[1]) & (inv[1] < b[3]); surv = np.array([[a, c_] for a, c_, e_ in hi if not e_]) if hi else np.zeros((0, 2))
    bilan = dict(arbres=len(gr), par_type=collections.Counter(TYPES[o[5]] for o in out), hauteur_mediane=float(np.median(gr)), inventaire_dans_le_cadre=int(m.sum()), apparies=len(hi), hauteur_mesuree_appariee=len(surv), ajoutes_de_l_inventaire=ajoutes, ramenes_sur_la_berge=rives, ecart_median_hauteur=float(np.median(surv[:, 0] - surv[:, 1])) if len(surv) else None, rejets=rejets)
    json.dump({"types": TYPES, "champs": ["x", "y", "z_pied", "hauteur", "rayon", "type", "rotation", "teinte", "essence"], "a": out, "base": bs, "bilan": bilan}, open(f"{D}{nom}/arbres.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(bilan, ensure_ascii=False, indent=1)); print(collections.Counter(o[8] for o in out if o[8]).most_common(25))
    if controle: dessin(controle, b, out, inv, m)


def dessin(f, b, out, inv, m):                                     # contrôle : les couronnes sur la photo
    from PIL import Image, ImageDraw
    import glob, os
    im = Image.new("RGB", ((b[2] - b[0]) * 6, (b[3] - b[1]) * 6)); K = 6
    for g in glob.glob(D + "ortho/*.jpg"): X, Y = map(int, os.path.basename(g)[:-4].split("_")); im.paste(Image.open(g).resize((250 * K, 250 * K)), ((X - b[0]) * K, (b[3] - Y - 250) * K))
    d = ImageDraw.Draw(im); C = dict(rond="#ffe000", haut="#ff9000", platane="#ff00ff", bouleau="#ffffff", peuplier="#ff5050", pin="#00ffff", conifere="#0090ff", palmier="#ff80ff", jeune="#a0ff40", buisson="#c08040", haie="#ff4000")
    for o in out: X, Y = (o[0] + O[0] - b[0]) * K, (b[3] - O[1] - o[1]) * K; r = o[4] * K; d.ellipse((X - r, Y - r, X + r, Y + r), outline=C[TYPES[o[5]]], width=2)
    for X, Y in zip((inv[0][m] - b[0]) * K, (b[3] - inv[1][m]) * K): d.line((X - 5, Y, X + 5, Y), fill="red", width=2); d.line((X, Y - 5, X, Y + 5), fill="red", width=2)
    im.save(f, quality=88)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
