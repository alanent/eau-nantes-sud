"""Réunit les pièces d'un cadre en fichiers légers pour la page : .venv/bin/python -I cartes/jumeau/assembler.py essai
Maillages au format de fichiers.ecrit() (uv de 0 à 1, « jour » : part de ciel vue, numéro : bâtiment + 1), images en trois tailles, info.json.
Axes : x est, y nord, z altitude, en mètres depuis le centre du carré."""
import gzip, json, os, shutil, sys
import numpy as np, rasterio
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D, relief
import fichiers
from fichiers import lisse, masques
MODELES = masques(D)
Image.MAX_IMAGE_PIXELS = None
def relu(c):                                                       # jamais de photo de façade non relue (visages, plaques) dans le site
    r = json.load(open("cartes/jumeau/facades_relues.json"))["relus"].get(c); return r == 0 or r is not None and os.path.getmtime(f"{D}{c}_facades/habille.json") > r and os.path.exists(f"{D}{c}_facades/atlas.fait")
if not relu(sys.argv[1]): raise SystemExit(sys.argv[1] + " : façades pas encore relues, ou refaites avant la relecture. Voir relecture.py.")
nom = sys.argv[1]; b = CADRES[nom]; O = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); C = b[2] - b[0]; S = f"{D}{nom}/"; W = f"app/site/jumeau/tuiles/{nom}/"; os.makedirs(W, exist_ok=True); info = {"cadre": b, "origine": O.tolist()}
mns, mnt, T = relief(nom)


def ciel(pts, rayon=45, na=16):                                    # part du ciel vue d'un point (x, y, z), d'après le relief de surface : l'ombre douce de contact
    X, Y, Z = pts.T; v = np.zeros(len(pts), "f4"); d = np.array([.7, 1.5, 2.6, 4.2, 6.5, 10, 15, 23, 34, rayon])
    for k in range(na):
        a = 2 * np.pi * (k + .5) / na; m = np.zeros(len(pts), "f4")
        for q in d:
            c, l = ~T * (X + O[0] + q * np.cos(a), Y + O[1] + q * np.sin(a)); h = mns[np.clip(l.astype(int), 0, mns.shape[0] - 1), np.clip(c.astype(int), 0, mns.shape[1] - 1)]; m = np.maximum(m, (h - Z) / q)
        v += 1 - m / np.sqrt(1 + m * m)
    return v / na


def plan(p, c=C): return np.column_stack([p[:, 0] / c + .5, .5 - p[:, 1] / c])     # texture vue du ciel : le nord en haut


TEINTES = json.load(open(D + "ile/teintes.json")) if os.path.exists(D + "ile/teintes.json") else {}      # cartes/jumeau/raccord.py
def accorde(im, n): g = TEINTES.get(n, (1, 1, 1)); return im.point([min(255, round(v * k)) for k in g for v in range(256)])


def mosaique(motif, repli, cote=2048, mode="RGB"):                  # quatre carrés de 250 m en une image
    m = Image.new(mode, (2 * cote, 2 * cote)); ok = all(os.path.exists(S + motif.format(i, j)) for i in (0, 1) for j in (0, 1))
    for i in (0, 1):
        for j in (0, 1): m.paste(Image.open(S + motif.format(i, j) if ok else D + f"ortho/{b[0] + 250 * i}_{b[1] + 250 * j}.jpg").convert(mode).resize((cote, cote), Image.LANCZOS), (i * cote, (1 - j) * cote))
    if not ok: print("   (provisoire :", motif, ")")
    return m


ecrit = lambda f, *a: fichiers.ecrit(W + f, *a); image = lambda src, dst, *a: fichiers.image(src, W + dst, *a)


# ---------------------------------------------------------------- bâtiments : un morceau pour les toits, un par page de façades, un pour les murs cachés
B = np.load(S + "bati.npz"); F = json.load(open(S + "facades.json")); A = json.load(open(S + "atlas.json")) if os.path.exists(S + "atlas.json") else [None] * len(F); info["batiments"] = json.load(open(S + "batiments.json")); tri, kind, bat, fac = B["tri"].astype("f8"), B["kind"], B["bat"], B["fac"]
# Propre au quartier des Nefs. « MASQUES » : volumes pleins remplacés par un modèle ; « OUVERT » : murs qui n'existent pas en vrai
# (façade : distance au premier coin, de et à, puis altitude sous laquelle c'est ouvert), pour voir la charpente et passer dessous.
MASQUES = {"essai": [7]}.get(nom, []) + [i for i, x in enumerate(info["batiments"]) if x["id"] in MODELES]; OUVERT = {"essai": {2279: (41.3, 200, 17.3), 2277: (-1, 99, 17.3), 2221: (-1, 99, 17.3), 2247: (-1, 99, 17.3), 2288: (-1, 99, 17.3), 2219: (-1, 99, 17.3), 2214: (-1, 99, 17.3), 2257: (-1, 99, 15.2), 2266: (-1, 99, 15.2)}}.get(nom, {})
def ouvre(tri, kind, bat, fac):
    g = ~np.isin(bat, MASQUES); plus = []
    for k, (u0, u1, zh) in OUVERT.items():
        a, e = np.array(F[k]["a"]), np.array(F[k]["b"]); d = (e - a) / np.linalg.norm(e - a); vide = shapely.box(u0, -99, u1, zh)
        for i in np.flatnonzero((fac == k) & (kind != 0)):
            t = tri[i]; o = np.cross(t[1] - t[0], t[2] - t[0]); reste = shapely.Polygon(np.column_stack([(t[:, :2] - a) @ d, t[:, 2]])).buffer(0).difference(vide); g[i] = False
            for q in shapely.get_parts(shapely.constrained_delaunay_triangles(reste)) if not reste.is_empty else []:
                c = np.asarray(q.exterior.coords)[:3]; w = np.column_stack([a + c[:, :1] * d, c[:, 1]]); w = w if np.cross(w[1] - w[0], w[2] - w[0]) @ o > 0 else w[::-1]; plus.append((w, i))
    j = [i for _, i in plus]; return tuple(np.concatenate([x[g], y]) for x, y in ((tri, np.array([w for w, _ in plus]).reshape(-1, 3, 3)), (kind, kind[j]), (bat, bat[j]), (fac, fac[j])))
tri, kind, bat, fac = ouvre(tri, kind, bat, fac)
def emprunte(F, A):                                                 # un mur mal vu de la rue mais visible du ciel reprend la façade d'un autre mur du même bâtiment : {mur: (modèle, nombre de répétitions)}
    L = lambda f: float(np.hypot(f["b"][0] - f["a"][0], f["b"][1] - f["a"][1])); par, E = {}, {}
    for k, (f, a) in enumerate(zip(F, A)):
        if a and f["aire"] > 40 and L(f) > 5: par.setdefault(f["bat"], []).append(k)
    for k, (f, a) in enumerate(zip(F, A)):
        if a or f["aire"] < 8 or f["bat"] not in par: continue
        l, h = L(f), f["z1"] - f["z0"]; note = lambda q: 2 * abs(np.log((F[q]["z1"] - F[q]["z0"]) / h)) + abs(np.log(L(F[q]) / l)) * (.5 if L(F[q]) < l else 1); q = min(par[f["bat"]], key=note); E[k] = (q, max(1, round(l / L(F[q]))))
    return E
E = emprunte(F, A)
def coupe(tri, kind, bat, fac):                                     # coupe les murs qui répètent leur modèle, pour que chaque morceau ait ses propres coordonnées de texture
    g = np.ones(len(tri), bool); plus = []; mor = np.zeros(len(tri), int)
    for i in np.flatnonzero((kind != 0) & np.isin(fac, [k for k, e in E.items() if e[1] > 1])):
        k = fac[i]; n = E[k][1]; a, e = np.array(F[k]["a"]), np.array(F[k]["b"]); l = np.linalg.norm(e - a); d = (e - a) / l; t = tri[i]; o = np.cross(t[1] - t[0], t[2] - t[0]); P = shapely.Polygon(np.column_stack([(t[:, :2] - a) @ d, t[:, 2]])).buffer(0); g[i] = False
        for j in range(n):
            x = P.intersection(shapely.box(-9 if j == 0 else l * j / n, -99, l + 9 if j == n - 1 else l * (j + 1) / n, 999))
            for y in shapely.get_parts(x):
                if y.geom_type != "Polygon" or y.area < 1e-4: continue
                for q in shapely.get_parts(shapely.constrained_delaunay_triangles(y)): c = np.asarray(q.exterior.coords)[:3]; w = np.column_stack([a + c[:, :1] * d, c[:, 1]]); plus.append((w if np.cross(w[1] - w[0], w[2] - w[0]) @ o > 0 else w[::-1], i, j))
    j = [i for _, i, _ in plus]; return (*(np.concatenate([x[g], y]) for x, y in ((tri, np.array([w for w, _, _ in plus]).reshape(-1, 3, 3)), (kind, kind[j]), (bat, bat[j]), (fac, fac[j]))), np.concatenate([mor[g], np.array([m for _, _, m in plus], int)]))
tri, kind, bat, fac, mor = coupe(tri, kind, bat, fac); print("  ", sum(1 for k in E), "murs empruntent la façade d'un mur voisin")
pages = sorted({a["p"] for a in A if a}); taille = {k: Image.open(S + f"facades_{k}.jpg").size for k in pages}; ordre, P, U, N, J, I, M = [], [], [], [], [], [], []; dehors = (np.abs(tri[..., :2]) > C / 2).any((1, 2)); debord = float(np.ceil(max(np.abs(tri[(kind == 0) & dehors][..., :2]).max() if ((kind == 0) & dehors).any() else 0, C / 2) / 10) * 20); info["debord"] = debord; pag = np.array([(-3 if h else -2) if k == 0 else (A[f]["p"] if A[f] else A[E[f][0]]["p"] if f in E else -1) for k, f, h in zip(kind, fac, dehors)]); deb = 0
g = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
for m in [-3, -2, -1, *pages]:
    s = np.flatnonzero(pag == m)
    if not len(s): continue
    p = tri[s].reshape(-1, 3); n = np.repeat(g[s], 3, 0); f = np.repeat(fac[s], 3)
    if m <= -2: uv = plan(p, debord if m == -3 else C); j = ciel(p + [0, 0, .3])
    else:
        a, e, z1, z0 = (np.array([F[k][c] for k in f]) for c in ("a", "b", "z1", "z0")); d = e - a; l = np.linalg.norm(d, axis=1); u = ((p[:, :2] - a) * d).sum(1) / l ** 2; w = (z1 - p[:, 2]) / np.maximum(z1 - z0, .01); j = ciel(p + n * .8)
        if m < 0: uv = np.column_stack([u * l / 200, (p[:, 2] + 10) / 200])
        else: mm = np.repeat(mor[s], 3); src = np.array([E[k][0] if k in E else k for k in f]); nb = np.array([E[k][1] if k in E else 1 for k in f]); u = np.clip(u * nb - mm, 0, 1); u = np.where(mm % 2 == 1, 1 - u, u); s1, s0 = (np.array([F[k][c] for k in src]) for c in ("z1", "z0")); droit = (src != f) & (z1 < s1 + 1) & (z0 > s0 - 1); w = np.where(droit, (s1 - p[:, 2]) / (s1 - s0), w); r = np.array([[A[k][c] for c in "xylh"] for k in src], float); uv = np.column_stack([(r[:, 0] + np.clip(u, 0, 1) * r[:, 2]) / taille[m][0], (r[:, 1] + np.clip(w, 0, 1) * r[:, 3]) / taille[m][1]])
    P.append(p); U.append(uv); N.append(n); J.append(j); I.append(np.repeat(bat[s], 3) + 1); M.append({"m": "toit" if m == -2 else "toit_pres" if m == -3 else "mur" if m == -1 else f"facades_{m}", "a": deb, "n": len(p)}); deb += len(p)
P, U, N, J, I = map(np.concatenate, (P, U, N, J, I)); cle = np.column_stack([np.round(P / .01), np.round(U * 65535), np.round(N * 127), np.round(J * 60), I]).astype("i8")
_, i0, inv = np.unique(cle, axis=0, return_index=True, return_inverse=True); ecrit("bati.bin", P[i0], U[i0], N[i0], J[i0], I[i0], inv.ravel(), M)
for k in pages:
    image(S + f"facades_{k}.jpg", f"facades_{k}", (4096, 2048, 1024))
    if os.path.exists(S + f"facades_nuit_{k}.jpg"): image(S + f"facades_nuit_{k}.jpg", f"nuit_{k}", (1024,), 70)
info["pages"] = pages; info["aire"] = round(sum(f["aire"] for f, a in zip(F, A) if a)); info["reel"] = round(sum(f["aire"] * a["reel"] for f, a in zip(F, A) if a) / max(sum(f["aire"] for f, a in zip(F, A) if a), 1), 3)
# ---------------------------------------------------------------- sol
if os.path.exists(S + "sol.npz"): q = np.load(S + "sol.npz"); v, f = q["v"].astype("f8"), q["f"].astype("i8")
else:
    k = np.arange(-250, 251, 2.); X, Y = np.meshgrid(k, k); c, l = ~T * (X + O[0], Y + O[1]); v = np.column_stack([X.ravel(), Y.ravel(), mnt[l.astype(int), c.astype(int)].ravel()]).astype("f8"); m = len(k); a = (np.arange(m - 1)[:, None] * m + np.arange(m - 1)).ravel(); f = np.concatenate([np.stack([a, a + 1, a + m], 1), np.stack([a + 1, a + m + 1, a + m], 1)])
g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); raide = g[:, 2] / np.maximum(np.linalg.norm(g, axis=1), 1e-9) < .45; fp = f[~raide]; w = v[f[raide]].reshape(-1, 3); n = np.concatenate([lisse(v, fp), np.repeat(g[raide] / np.linalg.norm(g[raide], axis=1, keepdims=True), 3, 0)])      # parois de quai : leurs propres sommets, pour une arête nette
e = np.concatenate([fp[:, [0, 1]], fp[:, [1, 2]], fp[:, [2, 0]]]); c_ = e[:, 0] * len(v) + e[:, 1]; e = e[~np.isin(c_, e[:, 1] * len(v) + e[:, 0])]; au = lambda k: (np.abs(np.abs(v[e[:, 0], k]) - C / 2) < .01) & (np.abs(v[e[:, 0], k] - v[e[:, 1], k]) < .01); e = e[au(0) | au(1)]      # une jupe d'un mètre et demi sous le bord : aucun jour avec le carré voisin
p0, p1 = v[e[:, 0]], v[e[:, 1]]; bas = np.array([0, 0, 1.5]); jupe = np.stack([p0, p0 - bas, p1, p1, p0 - bas, p1 - bas], 1).reshape(-1, 3); w = np.concatenate([w, jupe]); n = np.concatenate([n, np.tile([0., 0, 1], (len(jupe), 1))])
vv = np.concatenate([v, w]); ff = np.concatenate([fp.ravel(), len(v) + np.arange(len(w))]); ecrit("sol.bin", vv, plan(vv), n, np.ones(len(vv)), np.zeros(len(vv), int), ff, [{"m": "sol", "a": 0, "n": len(ff)}])
k = (np.arange(1024) + .5) / 1024 * C - C / 2; X, Y = np.meshgrid(k, -k); c, l = ~T * (X.ravel() + O[0], Y.ravel() + O[1]); jour = ciel(np.column_stack([X.ravel(), Y.ravel(), mnt[l.astype(int), c.astype(int)] + .2]), 40).reshape(1024, 1024)      # l'ombre douce du sol, à 50 cm
sous = Image.new("L", (1024, 1024)); dr = ImageDraw.Draw(sous)      # sous les halles ouvertes, la verrière laisse passer le jour
for t in tri[(kind == 0) & np.isin(bat, sorted({F[k]["bat"] for k in OUVERT}))]: dr.polygon([((x + C / 2) / C * 1024, (C / 2 - y) / C * 1024) for x, y, _ in t], fill=255)
sous = ndimage.gaussian_filter(np.asarray(sous) / 255., 4); jour = np.maximum(jour, .5 * sous)
Image.fromarray((ndimage.gaussian_filter(jour, 1) * 255).astype("u1")).save(W + "jour.webp", quality=80, method=6)
for dst in ("sol", "toits"): image(accorde(mosaique(dst + "_{}_{}.jpg", None), nom), dst, (4096, 2048, 1024), 78)
if debord > C and (pag == -3).any():                                # les toits qui dépassent du carré : morceaux de photo pris aux carrés voisins, qui les ont redressés aussi
    k = 2048 / debord; m = Image.new("RGB", (2048, 2048), (128, 125, 120))
    for n_, c in CADRES.items():
        for i in (0, 1):
            for j in (0, 1):
                x, y = c[0] + 250 * i - O[0], c[1] + 250 * j - O[1]; f = f"{D}{n_}/toits_{i}_{j}.jpg"
                if x < debord / 2 and x + 250 > -debord / 2 and y < debord / 2 and y + 250 > -debord / 2 and os.path.exists(f): z = [round((debord / 2 + x) * k), round((debord / 2 - y - 250) * k), round((debord / 2 + x + 250) * k), round((debord / 2 - y) * k)]; m.paste(accorde(Image.open(f), n_).resize((z[2] - z[0], z[3] - z[1]), Image.LANCZOS), z[:2])
    image(m, "toits_bord", (2048,), 74)
if os.path.exists(S + "sol_matiere_0_0.png"): mosaique("sol_matiere_{}_{}.png", None, 512, "L").save(W + "matiere.webp", lossless=True)
# éclairage public : l'image de la lumière reçue au sol ; les mâts viennent de l'inventaire de Nantes Métropole, ceux des Nefs du modèle Blender
f = D + "ile/luminaires.json"; c_ = np.array(O) - [354500, 6688350]; mats = [(q["x"] - c_[0], q["y"] - c_[1], q["h"], 1.1 + .4 * min(q["tetes"], 3)) for q in json.load(open(f))] if os.path.exists(f) else []
if nom == "essai":
    from lampes import nefs
    mats += [(x, y, h, 1.5 if h > 6 else .8) for x, y, h in nefs()]
mats = [q for q in mats if max(abs(q[0]), abs(q[1])) < C / 2 + 30]
if mats:
    lu = np.zeros((1024, 1024), "f4"); u = (np.arange(1024) + .5) / 1024 * C - C / 2
    for x, y, h, f in mats: i_, j_ = (np.flatnonzero(np.abs(q) < 9 * h) for q in (-u - y, u - x)); lu[np.ix_(i_, j_)] += f / (1 + ((-u[i_] - y)[:, None] ** 2 + (u[j_] - x)[None] ** 2) / h ** 2) ** 2.2
    Image.fromarray((np.clip(1 - np.exp(-lu), 0, 1) * 255).astype("u1")).save(W + "lampes.webp", quality=85, method=6); print("  ", len(mats), "lampadaires")
# ---------------------------------------------------------------- eau et arbres du carré ; ce qui est commun à l'île est assemblé par assembler_ile.py
for f in ("eau.json", "arbres.json"):
    if os.path.exists(S + f): shutil.copy(S + f, W + f)
json.dump(info, open(W + "info.json", "w"), ensure_ascii=False, separators=(",", ":")); print("total", sum(os.path.getsize(W + f) for f in os.listdir(W)) // 1024, "Ko")
