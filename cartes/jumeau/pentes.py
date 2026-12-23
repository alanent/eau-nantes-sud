"""Versants éblouis : sur la photo aérienne, l'ardoise tournée vers le soleil sort presque blanche et l'autre versant gris foncé. Chaque versant est ramené à la teinte
des versants moins éclairés du même toit, si la matière est la même (rapport rouge / bleu) ; sans versant témoin, à la loi moyenne mesurée sur toute la ville.
    .venv/bin/python -I cartes/jumeau/pentes.py tout               → réécrit toits_*.jpg ; les images d'origine restent dans <carré>_sol/toits_brut_*.jpg
À relancer après chaque « sol.py livre ». Les toits plats (moins de 12°) ne changent pas."""
import json, os, subprocess, sys, shutil, concurrent.futures as cf
import numpy as np
from PIL import Image
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D
PAS, PLAT = .25, 12.; TRAV = D + "ile/pentes/"


def versants(m):                                                   # triangles de toit d'un carré (repère Lambert), versant de chacun (-1 : plat), et par versant : bâtiment, normale
    B = np.load(f"{D}{m}/bati.npz"); k = B["kind"] == 0; c = CADRES[m]; t = B["tri"][k].astype("f8") + [(c[0] + c[2]) / 2, (c[1] + c[3]) / 2, 0]; q = B["bat"][k]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); n = n / np.maximum(a, 1e-9)[:, None] * np.where(n[:, 2:] < 0, -1, 1); raide = (n[:, 2] < np.cos(np.radians(PLAT))) & (a > 1e-6); v = np.full(len(t), -1); V = []
    for i in sorted(np.flatnonzero(raide), key=lambda i: (q[i], -a[i])):
        for j in range(len(V) - 1, -1, -1):
            if V[j][0] != q[i]: j = -1; break
            if V[j][1] @ n[i] > .985: v[i] = j; break
        if v[i] < 0: V.append((q[i], n[i])); v[i] = len(V) - 1
    return t, v, V


def carte(nom):                                                    # versant vu en chaque point du carré : (carré propriétaire, versant)
    import sol
    b = CADRES[nom]; o = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0]); T, I, N, n = [], [], [], 0
    for m, c in CADRES.items():
        if abs(c[0] - b[0]) > 500 or abs(c[1] - b[1]) > 500 or not os.path.exists(f"{D}{m}/bati.npz"): continue
        t, v, V = versants(m); t = t - o; p = (np.abs(t[..., 0]).min(1) < sol.LX) & (np.abs(t[..., 1]).min(1) < sol.LY); T.append(t[p]); I.append(np.where(v[p] < 0, -1, v[p] + n)); N += [(m, j) for j in range(len(V))]; n += len(V)
    T, I = np.concatenate(T), np.concatenate(I); _, q = sol.raster(T, np.arange(len(T)), PAS); return np.where(q >= 0, I[q], -1), N


def images(nom, ecrit=None):                                       # les quatre images de 250 m en une seule, nord en haut
    S, W = f"{D}{nom}/", f"{D}{nom}_sol/"; f = [(i, j) for i in range(4) for j in range(4) if os.path.exists(f"{S}toits_{i}_{j}.jpg")]; L, H = max(i for i, _ in f) + 1, max(j for _, j in f) + 1; m = 2048; A = np.zeros((H * m, L * m, 3), "u1")
    for i, j in f:
        s = (slice((H - 1 - j) * m, (H - j) * m), slice(i * m, (i + 1) * m)); p = f"{W}toits_brut_{i}_{j}.jpg"
        if ecrit is not None: Image.fromarray(ecrit[s]).save(f"{S}toits_{i}_{j}.jpg", quality=85, optimize=True); continue
        if not os.path.exists(p): shutil.copy(f"{S}toits_{i}_{j}.jpg", p)
        A[s] = np.asarray(Image.open(p))
    return A


def etale(q, A): i, j = (np.arange(n) * h // n for n, h in zip(A.shape[:2], q.shape)); return q[i][:, j]


def mesure(nom):                                                   # couleurs de chaque versant, au plus 500 pixels par versant et par carré
    q, N = carte(nom); A = images(nom); h, l = q.shape; i, j = np.mgrid[:h, :l]; X = A[(i + .5).astype(int) * A.shape[0] // h, (j + .5).astype(int) * A.shape[1] // l]; k = np.flatnonzero(q.ravel() >= 0); np.random.default_rng(1).shuffle(k); k = k[np.argsort(q.ravel()[k], kind="stable")]; u, d, n = np.unique(q.ravel()[k], return_index=True, return_counts=True)
    R = {f"{N[a][0]}/{N[a][1]}": (int(c), X.reshape(-1, 3)[k[b:b + min(c, 500)]]) for a, b, c in zip(u, d, n)}; np.savez_compressed(f"{TRAV}{nom}.npz", cle=np.array(list(R)), n=[r[0] for r in R.values()], d=np.cumsum([0] + [len(r[1]) for r in R.values()]), x=np.concatenate([r[1] for r in R.values()]) if R else np.zeros((0, 3), "u1"))


def gains():
    P = {}
    for m in CADRES:
        z = np.load(f"{TRAV}{m}.npz"); x = z["x"]; d = z["d"]
        for c, n, a, e in zip(z["cle"], z["n"], d, d[1:]): P.setdefault(str(c), []).append((n, x[a:e]))
    G, F = {}, []; C = {}
    for m in CADRES:
        _, _, V = versants(m); s = json.load(open(f"{D}{m}_sol/soleil.json")); az, h = np.radians(s["azimut"]), np.radians(s["hauteur"]); s = np.array([np.sin(az) * np.cos(h), np.cos(az) * np.cos(h), np.sin(h)])
        for j, (q, n) in enumerate(V):
            r = P.get(f"{m}/{j}")
            if r: x = np.median(np.log((np.concatenate([a[1] for a in r]) / 255.).clip(.01) ** 2.2), 0); C.setdefault((m, int(q)), []).append((j, float(n @ s), sum(a[0] for a in r), x))
    meme = lambda x, y: abs((x[0] - x[2]) - (y[0] - y[2])) < .4
    for L in C.values():                                           # la loi moyenne : écart de clarté selon l'écart d'éclairement, entre versants d'un même toit
        T = [a for a in L if a[1] < .55 and a[2] > 60]
        for a in L:
            if T and a[2] > 60: t = max(T, key=lambda c: c[2]); F.append((a[1], a[3].mean() - t[3].mean())) if meme(a[3], t[3]) else None
    F = np.array(F); xs = np.arange(-.3, 1.01, .1); loi = np.array([np.median(F[np.abs(F[:, 0] - x) < .08, 1]) if (np.abs(F[:, 0] - x) < .08).sum() > 30 else np.nan for x in xs]); loi = np.interp(xs, xs[~np.isnan(loi)], loi[~np.isnan(loi)]); loi -= loi[xs < .55].mean(); loi = np.maximum.accumulate(np.maximum(loi, 0)); print("clarté en plus selon l'éclairement :", dict(zip(xs.round(1).tolist(), np.exp(loi).round(2).tolist())))
    A_ = [a for L in C.values() for a in L if a[1] < .55 and a[2] > 200 and a[3][0] - a[3][2] < .1]; ard = np.median([a[3] - a[3].mean() for a in A_], 0); print('teinte de l’ardoise (log R, V, B) :', ard.round(2))
    n = [0, 0, 0]
    for (m, _), L in C.items():
        T = [a for a in L if a[1] < .6 and a[2] > 60]
        for j, e, p, x in L:
            c = float(np.interp(e, xs, loi)); g = np.zeros(3)
            if c > .1:
                Y = [a for a in T if meme(a[3], x) and a[0] != j and a[1] < e - .1]
                if Y and p > 60:                                   # témoin : les versants moins éclairés, au poids de leur surface ; une part de la correction peut manquer si le toit est vraiment plus clair de ce côté
                    y = np.average([a[3] - np.interp(a[1], xs, loi) for a in Y], 0, [a[2] for a in Y]); g = np.clip(y - x, -max(1.9, 1.3 * c), 0); g = np.where(y.mean() - x.mean() < 0, g, 0); n[0] += 1
                elif x[0] - x[2] < .35: f = np.clip((x.mean() + 2.6) / 1.2, 0, 1); g = -c * f + .8 * f * (ard - (x - x.mean())) * (x[0] - x[2] < .2); n[1] += 1      # un versant déjà sombre n'a pas besoin de la loi
                else: g = np.full(3, -.5 * c); n[2] += 1           # tuile sans témoin : la moitié
            G[f"{m}/{j}"] = [round(float(v), 3) for v in g]
    print("versants repris d'après un témoin", n[0], "· d'après la loi", n[1], "· tuiles sans témoin", n[2], "· sur", len(G)); json.dump(G, open(TRAV + "gains.json", "w"))


def bouche(A):                                                     # toits restés à l'ombre d'un bout à l'autre : le remplissage y laisse des taches noires rayées ; on y étend la teinte des toits voisins
    from scipy import ndimage as ndi
    n = ndi.binary_opening(ndi.uniform_filter((A.max(-1) < 40).astype("f4"), 15) > .5, iterations=3); n = ndi.binary_dilation(n, iterations=14)
    if not n.any(): return A, 0
    a = A[::4, ::4].astype("f4"); k = ~n[::4, ::4] & (a.max(-1) > 46); w = sum(ndi.gaussian_filter(k.astype("f4"), s) * f for s, f in ((8, 1), (30, .02), (120, .0005))); c = np.stack([sum(ndi.gaussian_filter(np.where(k, a[..., q], 0), s) * f for s, f in ((8, 1), (30, .02), (120, .0005))) / np.maximum(w, 1e-9) for q in range(3)], -1)
    c = np.stack([ndi.zoom(c[..., q], 4, order=1) for q in range(3)], -1) * .8; c += (ndi.gaussian_filter(np.random.default_rng(5).normal(0, 1, n.shape), 1.5) * 14)[..., None]; f = ndi.gaussian_filter(n.astype("f4"), 2.5)[..., None]
    return np.clip(A * (1 - f) + c * f, 0, 255), n.mean()


def applique(nom):
    from scipy import ndimage as ndi
    G = json.load(open(TRAV + "gains.json")); q, N = carte(nom); g = np.array([G.get(f"{m}/{j}", [0, 0, 0]) for m, j in N] + [[0, 0, 0]], "f4")[q]; A, noir = bouche(images(nom))
    g = np.stack([ndi.gaussian_filter(etale(ndi.minimum_filter(g[..., k], 3), A), 1.2) for k in range(3)], -1); X = (A / 255.).astype("f4") ** 2.2 * np.exp(g); mauve = np.log((X[..., 0] + X[..., 2]).clip(1e-4) / 2 / X[..., 1].clip(1e-4)); mauve = np.where((etale(q, A) >= 0) & (X[..., 0] < 1.15 * X[..., 2]), ndi.gaussian_filter(mauve, 4), 0); X[..., 1] *= np.exp((mauve - .14).clip(0, .4)); images(nom, np.clip(255 * X ** (1 / 2.2), 0, 255).round().astype("u1")); print(nom, "%.0f %% des toits en pente repris, %.2f %% de taches noires comblées" % (100 * ((g.mean(-1) < -.1) & (etale(q, A) >= 0)).sum() / max(1, (etale(q, A) >= 0).sum()), 100 * noir), flush=True)


if __name__ == "__main__":
    os.makedirs(TRAV, exist_ok=True); f = sys.argv[1]
    if f == "tout":
        lance = lambda a: subprocess.run([sys.executable, "-I", __file__, *a], check=True)
        with cf.ThreadPoolExecutor(2) as x: list(x.map(lance, [("mesure", m) for m in CADRES]))
        gains()
        with cf.ThreadPoolExecutor(2) as x: list(x.map(lance, [("applique", m) for m in CADRES]))
    elif f == "reprise":                                           # sans remesurer
        gains()
        with cf.ThreadPoolExecutor(2) as x: list(x.map(lambda m: subprocess.run([sys.executable, "-I", __file__, "applique", m], check=True), CADRES))
    else: sys.argv = ["sol.py", sys.argv[2]]; globals()[f](sys.argv[1])
