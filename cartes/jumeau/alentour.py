"""L'entourage lointain d'un cadre, léger : relief et photo sur 4 x 4 km, eau, bâtiments simplifiés à 2 km, le tout troué du cadre.
    .venv/bin/python -I cartes/jumeau/alentour.py essai          (après sol.py : le bord du trou reprend les sommets de sol.npz)
Sort dans data/jumeau/ile/<cadre>/ : alentour_sol.npz (v, f, uv), alentour.jpg (4 km), alentour_pres.jpg (1 km), alentour_eau.json, alentour_bati.npz (tri, couleur, toit)."""
import io, json, os, struct, sys, urllib.request
import numpy as np, rasterio.features, rasterio.transform, shapely
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import Delaunay
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D

nom = sys.argv[1]; b = CADRES[nom]; O = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); LX, LY = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
S = f"{D}{nom}/"; W = f"{D}{nom}_sol/"; R = 2000; N = 4096; NM = np.array([328000, 6676200, 6705000]); FOND = -4.
eau = json.load(open(S + "eau.json")); NIV = eau["niveau"]; cadre = shapely.box(-LX, -LY, LX, LY); tout = shapely.box(-R, -R, R, R)
dessin = lambda g, x0, y1, pas, h, l: rasterio.features.rasterize([(g, 1)], (h, l), transform=rasterio.transform.from_origin(x0, y1, pas, pas), dtype="u1") > 0      # polygone -> masque
croix = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]

# relief à 2 m
m = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); M = 100; j0, i0 = int((NM[2] - O[1] - R) / 2) - M, int((O[0] - R - NM[0]) / 2) - M; n = R + 2 * M; mnt = np.array(m[j0:j0 + n, i0:i0 + n]); X0, Y1 = NM[0] + 2 * i0 - O[0], NM[2] - 2 * j0 - O[1]
quai = ndi.grey_dilation(mnt, size=5); lisse = ndi.gaussian_filter(mnt, 2.)
lire = lambda a, p: ndi.map_coordinates(a, [(Y1 - p[:, 1]) / 2 - .5, (p[:, 0] - X0) / 2 - .5], order=1, mode="nearest")

# eau : surfaces de la BD TOPO ; contre le cadre, on prolonge sur 8 m la rive relevée au LiDAR
G = []
for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]:
    a = np.array(f["geometry"]["coordinates"][0][0][0] if f["geometry"]["type"] == "MultiPolygon" else f["geometry"]["coordinates"][0][0])[:2] - O
    if np.abs(a).max() > 60000: continue
    g = shapely.transform(shapely.make_valid(shapely.force_2d(shapely.geometry.shape(f["geometry"]))), lambda p: p - O)
    if g.intersects(tout): g = g.intersection(tout.buffer(50)); G.append((g, f["properties"]["persistance"]))
def niveau(g): g = g.buffer(-3); p = dessin(g, X0, Y1, 2, n, n) if not g.is_empty else np.zeros(1, bool); return float(np.median(mnt[p])) if p.sum() > 20 else None
L = []
for g, per in G:
    z = niveau(g)
    if z is None or g.area < 3000 or (per != "Permanent" and z > NIV + .6): continue
    L.append((NIV if z < NIV + 1.6 else round(z, 2), g))
s = np.load(S + "sol.npz"); v, f = s["v"].astype("f8"), s["f"]; t = v[f]; terre = t[(t[..., 2] > FOND + .05).all(1)].reshape(-1, 3); bord = []; ouv = []
for ax, sg, l in ((0, -1, LX), (0, 1, LX), (1, -1, LY), (1, 1, LY)):
    p = np.unique(terre[np.abs(terre[:, ax] - sg * l) < 1e-3].round(4), axis=0); o = 1 - ax; p = p[np.argsort(p[:, o])]; bord.append(p); c = p[:, o]; lim = LY if ax == 0 else LX; e = np.r_[-lim, c, lim]
    for a, d in zip(e[:-1], e[1:]):
        if d - a > 2.5: r = [0, 0, 0, 0]; r[o], r[o + 2] = a, d; r[ax], r[ax + 2] = sorted((sg * l, sg * (l + 8))); ouv.append(shapely.box(*r))
bord = np.unique(np.concatenate(bord), axis=0); anneau = shapely.box(-LX - 8, -LY - 8, LX + 8, LY + 8); E = {}
for z, g in L: E.setdefault(z, []).append(g)
E = {z: shapely.union_all(g) for z, g in E.items()}
for z in E:
    g = shapely.difference(E[z], anneau); g = shapely.union_all([g, *ouv]) if z == NIV else g; g = shapely.intersection(shapely.simplify(g, 1.5), tout).difference(cadre); E[z] = shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 800])
W_ = shapely.union_all(list(E.values())); shapely.prepare(W_); json.dump({"niveau": NIV, "polygones": [[[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in [p.exterior, *p.interiors]] for z in E for p in shapely.get_parts(E[z])], "niveaux": [z for z in E for p in shapely.get_parts(E[z])]}, open(S + "alentour_eau.json", "w")); print("eau :", {z: (len(shapely.get_parts(g)), round(g.area / 1e4)) for z, g in E.items()}, "(niveau : morceaux, hectares)")

# maillage : 10 m près du cadre, 20 puis 40 m au loin
P = []
for pas, d0, d1 in ((10, 6, 300), (20, 300, 900), (40, 900, 9000)):
    x, y = np.meshgrid(np.arange(-R, R + 1, pas), np.arange(-R, R + 1, pas)); d = np.maximum(np.abs(x) - LX, np.abs(y) - LY); k = (d >= d0) & (d < d1); P.append(np.stack([x[k], y[k]], 1).astype("f8"))
P = np.concatenate(P); P = P[~shapely.contains_xy(W_, *P.T) & (shapely.distance(shapely.boundary(W_), shapely.points(P)) > 4)]
rive = [shapely.get_coordinates(shapely.segmentize(r, 12.))[:-1] for p in shapely.get_parts(W_) for r in [p.exterior, *p.interiors]]; rive = np.unique(np.concatenate(rive).round(3), axis=0); rive = rive[shapely.distance(cadre, shapely.points(rive)) > .5]
zl = np.where(np.maximum(np.abs(P[:, 0]) - LX, np.abs(P[:, 1]) - LY) > 300, lire(lisse, P), lire(mnt, P)); V = np.concatenate([bord, np.c_[P, zl], np.c_[rive, np.maximum(lire(quai, rive), NIV + .3)]])
d = Delaunay(V[:, :2]); f = d.simplices; q = V[f, :2]; ar = croix(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); f = np.where(ar[:, None] > 0, f, f[:, ::-1]); c = q.mean(1); f = f[(np.abs(ar) > 1e-3) & ~shapely.contains_xy(cadre, *c.T) & ~shapely.contains_xy(W_, *c.T)]
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); cle = lambda e: e[:, 0].astype("i8") * len(V) + e[:, 1]; seul = e[~np.isin(cle(e), cle(e[:, ::-1]))]; me = V[seul].mean(1); bc = (np.abs(me[:, :2]).max(1) > R - .1) | (shapely.distance(shapely.boundary(cadre), shapely.points(me[:, :2])) < .01); seul = seul[~bc]
n0 = len(V); a = V[seul]; k = len(seul); bas = a.copy(); bas[..., 2] = FOND; i = np.arange(k) + n0; V = np.concatenate([V, a[:, 0], a[:, 1], bas[:, 0], bas[:, 1]]); f = np.concatenate([f, np.stack([i, i + 2 * k, i + k], 1), np.stack([i + k, i + 2 * k, i + 3 * k], 1)])
lit = np.array([shapely.get_coordinates(t)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(W_))]); w = croix(lit[:, 1] - lit[:, 0], lit[:, 2] - lit[:, 0]) < 0; lit[w] = lit[w][:, ::-1]; n0 = len(V); V = np.concatenate([V, np.c_[lit.reshape(-1, 2), np.full(3 * len(lit), FOND)]]); f = np.concatenate([f, np.arange(3 * len(lit)).reshape(-1, 3) + n0])
np.savez_compressed(S + "alentour_sol.npz", v=V.astype("f4"), f=f.astype("u4"), uv=((V[:, :2] + R) / (2 * R)).astype("f4")); print("sol lointain :", len(V), "sommets,", len(f), "triangles ;", len(bord), "sommets repris au bord du cadre")

# photo : 4 x 4 km en 4096 px, puis 1 x 1 km en 4096 px pour les abords ; mêmes gains que la photo du cadre, ombres bleutées à moitié relevées
def photo(fic, r):
    if not os.path.exists(W + fic + ".png"):
        im = Image.new("RGB", (N, N))
        for i in (0, 1):
            for j in (0, 1):
                x, y = O[0] - r + i * r, O[1] - r + j * r; u = f"https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=HR.ORTHOIMAGERY.ORTHOPHOTOS&STYLES=&CRS=EPSG:2154&BBOX={x},{y},{x + r},{y + r}&WIDTH={N // 2}&HEIGHT={N // 2}&FORMAT=image/png"
                im.paste(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=120).read())).convert("RGB"), (i * N // 2, (1 - j) * N // 2))
        im.save(W + fic + ".png")
    A = (np.asarray(Image.open(W + fic + ".png")).astype("f4") / 255) ** 2.2; gain = np.array(json.load(open(W + "gains.json")), "f4"); lum = A.mean(-1); we = dessin(shapely.union_all([W_, *[shapely.Polygon(q[0], q[1:]) for q in eau["polygones"]]]), -r, r, 2 * r / N, N, N)
    omb = np.clip((.075 - lum) / .05, 0, 1) * np.clip((A[..., 2] / (A[..., 0] + .004) - 1.05) / .35, 0, 1) * np.clip((A[..., 2] / (A[..., 1] + .004) - .95) / .15, 0, 1) * ~we; omb = ndi.gaussian_filter(omb, 1000 / r)[..., None]
    A = A * (1 + omb * np.array([2.2, 1.7, 1.0], "f4")) * gain; A[we] = .5 * A[we] + .5 * (np.array([44, 52, 50]) / 255) ** 2.2; l = A.mean(-1, keepdims=True); A = np.clip(l + (A - l) * 1.1, 0, 1); I = (255 * A ** (1 / 2.2)).round().astype("u1"); Image.fromarray(I).save(S + fic + ".jpg", quality=85, optimize=True); return I


I8 = photo("alentour", R); photo("alentour_pres", 500)

# bâtiments simplifiés
d = open("app/site/bati.bin", "rb").read(); nb = struct.unpack("<I", d[:4])[0]; pos = 4; T = np.frombuffer(open("app/site/jumeau/donnees/toits.bin", "rb").read(), "u1", offset=8).reshape(5, -1); Pg, H, K = [], [], []; dec = NM[:2] - O; u16 = np.frombuffer
for i in range(nb):
    c, h = d[pos], d[pos + 1] / 2; p = u16(d, "<u2", 2 * c, pos + 2).reshape(-1, 2); pos += 2 + 4 * c; q = p[0] + dec
    if q[0] * q[0] + q[1] * q[1] > (R - 30) ** 2: continue
    p = p + dec
    if p[:, 0].max() > -LX and p[:, 0].min() < LX and p[:, 1].max() > -LY and p[:, 1].min() < LY: continue       # déjà dans le cadre
    if len(p) > 1 and (p[0] == p[-1]).all(): p = p[:-1]
    if len(p) < 3: continue
    a = croix(p, np.roll(p, -1, 0)).sum() / 2
    if abs(a) < 12 or h < 1.5: continue
    Pg.append(p if a > 0 else p[::-1]); H.append(h); K.append(i)
polys = np.array([shapely.Polygon(p) for p in Pg]); arbre = shapely.STRtree(polys); tri, col, toit = [], [], []; g = np.random.default_rng(2); MUR = np.array([(214, 204, 186), (226, 219, 205), (200, 190, 172), (188, 182, 172), (222, 210, 190), (170, 160, 148)]); nt = [0, 0, 0, 0]
def ajoute(t, c, k): t = np.asarray(t, "f8").reshape(-1, 3, 3); tri.append(t); col.append(np.tile(np.asarray(c), (len(t), 1))); toit.append(np.full(len(t), k, "u1"))
for p, h, i, P_ in zip(Pg, H, K, polys):
    c = p.mean(0); z = float(lire(mnt, p.astype("f8")).min()); aire = P_.area; ij = np.clip(((np.stack([R - p[:, 1], p[:, 0] + R], 1)) * N / 2 / R).astype(int), 0, N - 1); y0, x0 = ij.min(0); y1, x1 = ij.max(0) + 1; vue = I8[y0:y1, x0:x1].reshape(-1, 3)
    if len(vue) > 3: xx, yy = np.meshgrid((np.arange(x0, x1) + .5) * 2 * R / N - R, R - (np.arange(y0, y1) + .5) * 2 * R / N); k = shapely.contains_xy(P_, xx, yy).ravel(); vue = vue[k] if k.sum() > 2 else vue
    ct = np.clip(np.median(vue, 0), 35, 235); cm = MUR[g.integers(len(MUR))] * g.uniform(.92, 1.05); cm = np.clip(cm if h < 25 else .5 * cm + 95, 0, 235); zt = z + h; pente = T[0, i] >= 8; faite = T[1, i] / 10; rect = shapely.minimum_rotated_rectangle(P_) if pente and aire < 450 else None
    if rect is not None and rect.geom_type == "Polygon" and aire / rect.area > .8 and P_.is_valid:
        r = np.array(rect.exterior.coords)[:4]; r = r if croix(r[1] - r[0], r[2] - r[1]) > 0 else r[::-1]; l0, l1 = np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1]); r = r if l0 >= l1 else np.roll(r, -1, 0); lo, la = max(l0, l1), min(l0, l1); u = (r[1] - r[0]) / lo; w = np.array([-u[1], u[0]]); ce = r.mean(0)
        t_ = shapely.points([ce + s * (lo / 2 + .8) * u for s in (1, -1)] + [ce + s * (la / 2 + .8) * w for s in (1, -1)]); acc = np.array([len(arbre.query(q, "intersects")) > 0 for q in t_]); mi_u, mi_w = acc[:2].sum(), acc[2:].sum()
        if mi_w > mi_u and lo / la < 2.2: r = np.roll(r, -1, 0); lo, la = la, lo; u = (r[1] - r[0]) / lo                          # rang de maisons : le faîte suit la rue
        hf = np.clip(faite if .8 < faite < 6 else .3 * la, .8, min(4.5, .5 * la)); croupe = not acc.any() and aire > 90 and lo / la < 1.7; rec = min(.45 * la, .4 * lo) if croupe else 0; z0 = zt - (0 if faite == 0 else min(hf, h * .4) * .5); m0, m1 = (r[0] + r[3]) / 2 + u * rec, (r[1] + r[2]) / 2 - u * rec
        A3, B3, C3, D3 = (np.r_[q, z0] for q in r); E3, F3 = np.r_[m0, z0 + hf], np.r_[m1, z0 + hf]; ajoute([[A3, B3, F3], [A3, F3, E3], [C3, D3, E3], [C3, E3, F3]], ct, 1); ajoute([[B3, C3, F3], [D3, A3, E3]], ct if croupe else cm, int(croupe)); base = r; zt = z0; nt[2 if croupe else 1] += 1
    else:
        t = [shapely.get_coordinates(q)[:3] for q in shapely.get_parts(shapely.constrained_delaunay_triangles(P_ if P_.is_valid else shapely.make_valid(P_)))]
        if not t: continue
        dd = min(3., .28 * aire / P_.length * 2); haut_ = P_.buffer(-dd, join_style="mitre", mitre_limit=2.) if pente and aire > 45 and P_.is_valid else None
        if haut_ is not None and haut_.geom_type == "Polygon" and not haut_.is_empty and haut_.area > .12 * aire:      # ville ancienne : versants tout autour, dessus presque plat
            hf = float(np.clip(faite if .8 < faite < 5 else 2.2, 1., 3.)); z0 = zt - (.5 * hf if faite else 0); t = [shapely.get_coordinates(q)[:3] for g_ in (shapely.difference(P_, haut_), haut_) for q in shapely.get_parts(shapely.constrained_delaunay_triangles(g_))]; t = np.array(t); k = croix(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) < 0; t[k] = t[k][:, ::-1]
            zz = z0 + hf * (shapely.distance(P_.exterior, shapely.points(t)) > .1 * dd); ajoute(np.concatenate([t, zz[..., None]], -1), ct, 1); zt = z0; nt[3] += 1
        else: t = np.array(t); k = croix(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) < 0; t[k] = t[k][:, ::-1]; ajoute(np.concatenate([t, np.full((*t.shape[:2], 1), zt)], -1), ct, 1); nt[0] += 1
        base = p
    a, e = base, np.roll(base, -1, 0); o = np.ones((len(a), 1)); a0, a1, e0, e1 = np.c_[a, o * (z - 1)], np.c_[a, o * zt], np.c_[e, o * (z - 1)], np.c_[e, o * zt]; ajoute(np.stack([np.stack([a0, e0, e1], 1), np.stack([a0, e1, a1], 1)], 1), cm, 0)
tri, col, toit = np.concatenate(tri), np.concatenate(col), np.concatenate(toit); np.savez_compressed(S + "alentour_bati.npz", tri=tri.astype("f4"), couleur=col.round().astype("u1"), toit=toit); print(len(Pg), "bâtiments :", nt[0], "plats,", nt[1], "à deux pans,", nt[2], "à quatre pans,", nt[3], "à versants ;", len(tri), "triangles")
