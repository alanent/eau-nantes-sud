"""Habille les façades d'un cadre : vraies photos de rue (Panoramax, licence Etalab) redressées, sinon façades dessinées.
    .venv/bin/python -I cartes/jumeau/facades.py essai <étape>
Étapes, dans l'ordre ; chacune reprend là où elle s'est arrêtée et rend la main au bout de 50 s :
    liste     photos à 360° utiles autour du cadre, copie réduite de chacune (2048 px)
    poses     position et orientation de chaque photo, recalées sur les toits du LiDAR
    choix     pour chaque façade, les photos qui la voient le mieux (distance, angle, toits et arbres devant)
    photos    ces photos en grand (6144 px)
    fusion    photos redressées sur le plan de chaque façade, calées entre elles, puis fondues en une seule sans arbre ni voiture quand une autre vue le permet
    habille   trous rebouchés avec le reste de la façade ; façades sans photo composées à partir de celles du bâtiment ou des voisins ; hangars et petits murs dessinés
    atlas     les pages facades_k.jpg, facades_nuit_k.jpg et atlas.json
« essai » garde ses photos de 6144 px et son tri à l'oeil. Les autres carrés de l'île (chaîne : facades_ile.py) n'ont que les photos de 2048 px de
panoramax/ile_liste.json et un tri automatique (examen, juste). Mesuré contre le tri à l'oeil d'« essai », sur les mêmes images : 31 photos refusées à la main
sur 32 le sont aussi par les filtres, qui ne gardent en contrepartie que 53 % de la surface acceptée à la main. Le rez-de-chaussée caché par des voitures
est redessiné dans la matière du mur (pied_net) et ne compte pas comme vraie photo. Intermédiaires : data/jumeau/ile/<carré>_facades/."""
import json, os, sys, time, urllib.request
import shapely
import concurrent.futures as cf, multiprocessing as mp
import numba as nb, numpy as np, rasterio, scipy.ndimage as nd
from PIL import Image
sys.path.insert(0, "cartes/jumeau")
from preparer import LEGERS, CADRES, D, autour, releve, relief, zone

nom = sys.argv[1]; b = CADRES[nom]; O = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]); S = f"{D}{nom}/"; PX = D + "panoramax/"; T0 = time.time(); LIMITE = float(os.environ.get("LIMITE", 50)); PROCS = int(os.environ.get("PROCS", 4))
# « essai » s'appuie sur des photos de 6144 px et un tri à l'oeil ; le reste de l'île (ILE) sur des photos de 2048 px et des filtres automatiques.
# FACADES_BANC=<dossier> repasse « essai » comme un carré ordinaire, sans toucher à ce qui est livré : c'est là que les filtres sont mesurés.
BANC = os.environ.get("FACADES_BANC"); ILE = nom != "essai" or bool(BANC); TRAV = (BANC + "/" if BANC else f"{D}{nom}_facades/") if ILE else f"{PX}{nom}_"; SORTIE = BANC + "/" if BANC else S; LARG, FOND = (2048, PX + "sd/") if ILE else (6144, PX + "hd/"); ILE and os.makedirs(TRAV, exist_ok=True)
API = "https://api.panoramax.xyz/api/search?"


# ---------- la ville en relief ----------
def voisins(tri, kind, bat, fac, m=260):                           # les bâtiments des carrés d'à côté : ils cachent des façades et font la ligne des toits ; façade -1, ils ne sont pas à habiller ici
    P = [(tri, kind, bat, fac)]
    for n, c in CADRES.items():
        if n == nom or not os.path.exists(f"{D}{n}/bati.npz") or max(abs(c[0] - b[0]), abs(c[1] - b[1])) > 500 + m: continue
        z = np.load(f"{D}{n}/bati.npz"); t = z["tri"].astype("f8"); t[..., :2] += np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]) - O; k = (np.abs(t[..., :2]).max((1, 2)) < 250 + m); P.append((t[k], z["kind"][k], z["bat"][k] * 0, z["fac"][k] * 0 - 1))
    return [np.concatenate(x) for x in zip(*P)]


def ville():
    z = np.load(S + "bati.npz"); tri, kind, bat, fac = z["tri"].astype("f8"), z["kind"], z["bat"], z["fac"]
    if os.path.exists(D + "MNT_nantes.tif") and ILE and not BANC: mns, mnt, T = relief(nom, 620, "f8")
    else:
        with rasterio.open(D + "MNS.tif") as r: mns, T = r.read(1).astype("f8"), r.transform
        with rasterio.open(D + "MNT.tif") as r: mnt = r.read(1).astype("f8")
    if ILE: tri, kind, bat, fac = voisins(tri, kind, bat, fac)
    C = dict(tri=tri, kind=kind, bat=bat, fac=fac, mns=mns, mnt=mnt, x0=T.c - O[0], y1=T.f - O[1])
    # toits seuls, à 25 cm : ce qui cache une façade à part les arbres
    p = .25; x0, y1 = tri[..., 0].min() - 2, tri[..., 1].max() + 2; H = np.full((int((y1 - tri[..., 1].min() + 2) / p), int((tri[..., 0].max() + 2 - x0) / p)), -99.); peint(H, tri[kind == 0], x0, y1, p); C.update(toit=H, tx=x0, ty=y1)
    # arêtes vues contre le ciel, et bords de façade (coins et haut des murs)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); k = np.sort((np.round(e, 1) @ np.array([1., 1e4, 1e8])), 1); _, i = np.unique(k.round(0), axis=0, return_index=True); C["aretes"] = e[i]
    e = np.concatenate([tri[kind == 1][:, [0, 1]], tri[kind == 1][:, [1, 2]], tri[kind == 1][:, [2, 0]]]); f = np.tile(fac[kind == 1], 3); q = np.sort((np.round(e, 2) @ np.array([1., 1e3, 1e6])).round(1), 1)
    _, i, n = np.unique(np.c_[f, q], axis=0, return_index=True, return_counts=True); i = i[n == 1]; e, f = e[i], f[i]; F = json.load(open(S + "facades.json")); z0 = np.array([F[j]["z0"] if j >= 0 else 9. for j in f]); vu = np.array([j < 0 or F[j]["libre"] > .3 and F[j]["aire"] > 15 for j in f])
    L = np.linalg.norm(e[:, 0] - e[:, 1], axis=1); m = vu & (L > 1.5) & (e[..., 2].max(1) > z0 + 1.5); C["bords"] = e[m]; C["F"] = F; return C


@nb.njit(cache=True)
def peint(H, tri, x0, y1, p):                                      # altitude du toit le plus haut dans chaque case
    for t in tri:
        x, y, z = (t[:, 0] - x0) / p - .5, (y1 - t[:, 1]) / p - .5, t[:, 2]; d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9: continue
        for l in range(max(0, int(np.ceil(y.min()))), min(H.shape[0], int(y.max()) + 1)):
            for c in range(max(0, int(np.ceil(x.min()))), min(H.shape[1], int(x.max()) + 1)):
                u = ((y[1] - y[2]) * (c - x[2]) + (x[2] - x[1]) * (l - y[2])) / d; v = ((y[2] - y[0]) * (c - x[2]) + (x[0] - x[2]) * (l - y[2])) / d
                if u > -1e-6 and v > -1e-6 and u + v < 1 + 1e-6: H[l, c] = max(H[l, c], u * z[0] + v * z[1] + (1 - u - v) * z[2])


def alt(a, C, x, y): return a[np.clip(((C["y1"] - np.asarray(y)) / .5).astype(int), 0, a.shape[0] - 1), np.clip(((np.asarray(x) - C["x0"]) / .5).astype(int), 0, a.shape[1] - 1)]


@nb.njit(fastmath=True, cache=True)
def horizon(E, cx, cy, cz, N):                                     # hauteur angulaire des toits, par azimut (N azimuts depuis le nord, sens horaire)
    h = np.full(N, -1.5); k = 2 * np.pi / N
    for e in range(len(E)):
        ax, ay, az, bx, by, bz = E[e, 0, 0] - cx, E[e, 0, 1] - cy, E[e, 0, 2] - cz, E[e, 1, 0] - cx, E[e, 1, 1] - cy, E[e, 1, 2] - cz
        if az < 0 and bz < 0: continue
        t0 = np.arctan2(ax, ay); dt = (np.arctan2(bx, by) - t0 + np.pi) % (2 * np.pi) - np.pi
        if dt < 0: t0 += dt; dt = -dt
        for i in range(int(np.ceil(t0 / k)), int(np.floor((t0 + dt) / k)) + 1):
            s, c = np.sin(i * k), np.cos(i * k); q = (bx - ax) * c - (by - ay) * s; w = 0. if abs(q) < 1e-9 else min(max(-(ax * c - ay * s) / q, 0.), 1.)
            r = np.hypot(ax + (bx - ax) * w, ay + (by - ay) * w)
            if r > .5: h[i % N] = max(h[i % N], np.arctan2(az + (bz - az) * w, r))
    return h


@nb.njit(fastmath=True, cache=True)
def utiles(E, h, cx, cy, cz):                                      # arêtes qui approchent la ligne d'horizon : les autres n'y passeront jamais
    o = np.zeros(len(E), nb.boolean); n = len(h); k = 2 * np.pi / n
    for e in range(len(E)):
        t = np.empty(2); v = np.empty(2)
        for j in range(2):
            x, y, z = E[e, j, 0] - cx, E[e, j, 1] - cy, E[e, j, 2] - cz; t[j] = np.arctan2(x, y); v[j] = np.arctan2(z, np.hypot(x, y))
        dt = (t[1] - t[0] + np.pi) % (2 * np.pi) - np.pi; m = int(abs(dt) / k) + 2; q = 0.
        for i in range(-20, m + 21):
            q = min(max(i / m, 0.), 1.)
            if v[0] + (v[1] - v[0]) * q > h[int(round((t[0] + dt * i / m) / k)) % n] - (.1 if abs(dt) > .3 else 0.): o[e] = True; break
    return o


@nb.njit(fastmath=True, cache=True)
def horizon_mns(M, x0, y1, cx, cy, cz, N, r0):
    h = np.full(N, -1.5)
    for i in range(N):
        s, c = np.sin(i * 2 * np.pi / N), np.cos(i * 2 * np.pi / N); r = r0
        while r < 600:
            l, k = int((y1 - cy - r * c) / .5), int((cx + r * s - x0) / .5)
            if l < 0 or k < 0 or l >= M.shape[0] or k >= M.shape[1]: break
            h[i] = max(h[i], np.arctan2(M[l, k] - cz, r)); r += max(.3, r * .004)
    return h


@nb.njit(fastmath=True, cache=True)
def cache(H, x0, y1, p, P, cx, cy, cz, avant):                     # vrai si un toit coupe la vue entre l'oeil et le point (on s'arrête « avant » mètres devant)
    o = np.zeros(len(P), nb.boolean)
    for i in range(len(P)):
        dx, dy, dz = P[i, 0] - cx, P[i, 1] - cy, P[i, 2] - cz; r = np.hypot(dx, dy); s = .5
        while s < r - avant:
            l, k = int((y1 - cy - dy * s / r) / p), int((cx + dx * s / r - x0) / p)
            if 0 <= l < H.shape[0] and 0 <= k < H.shape[1] and H[l, k] > cz + dz * s / r: o[i] = True; break
            s += p
    return o


# ---------- la caméra : photo équirectangulaire, centre de l'image = azimut ----------
@nb.njit(fastmath=True, cache=True)
def rot(q):                                                        # q = x, y, z, cap, tangage, roulis (radians) -> repère de l'appareil (droite, avant, haut)
    a, t, r = q[3], q[4], q[5]; ca, sa, ct, st, cr, sr = np.cos(a), np.sin(a), np.cos(t), np.sin(t), np.cos(r), np.sin(r)
    d = np.array([ca, -sa, 0.]); f = np.array([sa * ct, ca * ct, st]); h = np.array([-sa * st, -ca * st, ct]); R = np.empty((3, 3)); R[0] = d * cr + h * sr; R[1] = f; R[2] = h * cr - d * sr; return R


@nb.njit(fastmath=True, cache=True)
def vise(P, q, W, H):                                              # point du monde -> pixel (colonne, ligne)
    R = rot(q); o = np.empty((len(P), 2))
    for i in range(len(P)):
        x, y, z = P[i, 0] - q[0], P[i, 1] - q[1], P[i, 2] - q[2]; a, c, e = R[0, 0] * x + R[0, 1] * y + R[0, 2] * z, R[1, 0] * x + R[1, 1] * y + R[1, 2] * z, R[2, 0] * x + R[2, 1] * y + R[2, 2] * z
        o[i, 0] = (np.arctan2(a, c) / (2 * np.pi) + .5) * W; o[i, 1] = (.5 - np.arctan2(e, np.hypot(a, c)) / np.pi) * H
    return o


# ---------- étape 1 : la liste ----------
def telecharge(url, p, essais=3):
    for k in range(essais):
        try:
            with urllib.request.urlopen(url, timeout=25) as r: d = r.read()
            open(p + ".tmp", "wb").write(d); os.rename(p + ".tmp", p); return True
        except Exception: time.sleep(1 + k)
    return False


def liste():
    from pyproj import Transformer
    p = TRAV + "liste.json"; os.makedirs(PX + "sd", exist_ok=True)
    if ILE:                                                        # déjà choisies et téléchargées par telechargement/panoramax_ile.py
        t = Transformer.from_crs(4326, 2154, always_xy=True); L = json.load(open(PX + zone(nom) + "_liste.json")); x, y = t.transform(*np.array([f["geometry"]["coordinates"][:2] for f in L]).T); m = (x > b[0] - 60) & (x < b[2] + 60) & (y > b[1] - 60) & (y < b[3] + 60)
        L = [f for f, k in zip(L, m) if k]; n = len(L); L = [f for f in L if os.path.exists(f"{FOND}{f['id']}.jpg")]; json.dump(L, open(p, "w")); return print(len(L), "photos sur", n, "de la liste")
    if not os.path.exists(p):
        t = Transformer.from_crs(2154, 4326, always_xy=True); M = 60
        def q(c):
            u = API + "bbox=" + ",".join("%.6f" % v for v in (*t.transform(c[0], c[1]), *t.transform(c[0] + 125, c[1] + 125))) + "&limit=1000"; return json.load(urllib.request.urlopen(u, timeout=40))["features"]
        with cf.ThreadPoolExecutor(3) as x: R = list(x.map(q, [(x, y) for x in np.arange(b[0] - M, b[2] + M, 125) for y in np.arange(b[1] - M, b[3] + M, 125)]))
        ok = lambda f: f["properties"].get("license") == "etalab-2.0" and f["properties"].get("pers:interior_orientation", {}).get("field_of_view") == 360 and f["properties"]["datetime"] > "2024-06"      # les CC-BY-SA imposeraient leur licence aux textures
        json.dump(list({f["id"]: f for r in R for f in r if ok(f)}.values()), open(p, "w"))
    L = json.load(open(p)); R = [f for f in L if not os.path.exists(f"{PX}sd/{f['id']}.jpg")]
    with cf.ThreadPoolExecutor(4) as x: list(x.map(lambda f: time.time() - T0 < LIMITE and telecharge(f["assets"]["sd"]["href"], f"{PX}sd/{f['id']}.jpg"), R))
    print(len(L), "photos,", sum(not os.path.exists(f"{PX}sd/{f['id']}.jpg") for f in L), "à télécharger")


# ---------- étape 2 : les poses ----------
N = 1024; HAUT = {"Qoo": 2.35, "ima": 2.2, "Max": 1.9}


def flou_large(x):                                                  # flou de 24 pixels ; quatre fois plus vite sur une image réduite, écart insensible
    if not ILE: return nd.gaussian_filter(x, 24, mode="wrap")
    q = nd.gaussian_filter(x.reshape(N // 8, 8, N // 4, 8).mean((1, 3)), 3, mode="wrap"); return np.repeat(np.repeat(q, 8, 0), 8, 1)


def prepare_photo(id, q, C):
    """Ce qu'il faut pour noter une pose : par colonne, le gain à mettre la limite du ciel à telle ligne ; et les contours, orientés."""
    im = Image.open(f"{PX}sd/{id}.jpg").convert("RGB").resize((N * 2, N), Image.BILINEAR); a = np.asarray(im, "f4") / 255; g = a @ np.array([.3, .5, .2], "f4")
    ec = np.sqrt(np.maximum(nd.gaussian_filter(g * g, 2, mode="wrap") - nd.gaussian_filter(g, 2, mode="wrap") ** 2, 0)); cl = np.digitize(ec, [.012, .03, .07]); c = (a * 11.99).astype(int); I = c[..., 0] * 432 + c[..., 1] * 36 + c[..., 2] * 3; I = (c[..., 0] * 12 + c[..., 1]) * 12 + c[..., 2] + 1728 * cl
    h = np.maximum(horizon(C["aretes"], *q[:3], 2 * N), horizon_mns(C["mns"], C["x0"], C["y1"], *q[:3], 2 * N, 3.)); az = (np.arange(2 * N) + .5) / (2 * N) * 2 * np.pi - np.pi + q[3]; hv = h[np.round(az / (2 * np.pi) * 2 * N).astype(int) % (2 * N)]; ho = (.5 - hv / np.pi) * N
    l = np.arange(N)[:, None]; ciel = (l < ho - 25) & (l < N * .47); ville_ = (l > ho + 25) & (l < N * .56); w = np.ones(I.shape)
    n1, n0 = np.bincount(I[ciel], minlength=6912).reshape(4, 12, 12, 12).astype("f8"), np.bincount(I[ville_], minlength=6912).reshape(4, 12, 12, 12).astype("f8"); n1, n0 = (nd.gaussian_filter(x / max(x.sum(), 1), (.4, .8, .8, .8)) + 2e-6 for x in (n1, n0))
    L = np.clip(np.log(n1 / n0) / 2, -1, 1).ravel()[I]; R_, V_, B_ = a[..., 0], a[..., 1], a[..., 2]; L[(V_ > R_ * 1.04) & (V_ > B_ * 1.12) | (g < .16)] = 0        # feuillage : ne dit rien sur les toits
    cum = np.concatenate([np.zeros((1, 2 * N)), np.cumsum(L[:int(N * .56)], 0)]) * 180 / N        # en degrés de ciel bien classé
    gr = []
    for s in (5, 2):
        k = nd.gaussian_filter(g, s, mode="wrap"); gx, gy = np.gradient(k, axis=1), np.gradient(k, axis=0); m = np.sqrt(flou_large(gx * gx + gy * gy)) + 2e-3; gr.append(np.stack([gx / m, gy / m], -1).astype("f4"))
    return cum, gr


@nb.njit(fastmath=True, cache=True)
def note(q, E, poids, cum, mieux, G, P, dP, coupe, wc):
    n = len(poids); H = cum.shape[1] // 2; h = horizon(E, q[0], q[1], q[2], n); R = rot(q); s = 0.; sw = 1e-6
    for i in range(n):
        if poids[i] <= 0 or h[i] < -1: continue
        a = i * 2 * np.pi / n; x, y, z = np.sin(a) * np.cos(h[i]), np.cos(a) * np.cos(h[i]), np.sin(h[i]); u, v, w = R[0, 0] * x + R[0, 1] * y + R[0, 2] * z, R[1, 0] * x + R[1, 1] * y + R[1, 2] * z, R[2, 0] * x + R[2, 1] * y + R[2, 2] * z
        c = int((np.arctan2(u, v) / (2 * np.pi) + .5) * 2 * H) % (2 * H); l = (.5 - np.arctan2(w, np.hypot(u, v)) / np.pi) * H; l0 = int(min(max(l, 0), cum.shape[0] - 2)); m = cum[l0, c] + (cum[l0 + 1, c] - cum[l0, c]) * (l - l0)
        s += poids[i] * min(mieux[l0, c] - m, coupe); sw += poids[i]
    ciel = s / sw; A = vise(P, q, 2 * H, H); B = vise(dP, q, 2 * H, H); t = 0.
    for i in range(len(P)):
        dx, dy = B[i, 0] - A[i, 0], B[i, 1] - A[i, 1]; r = np.hypot(dx, dy) + 1e-9
        if r > 50: continue
        c, l = int(A[i, 0]) % (2 * H), min(max(int(A[i, 1]), 0), H - 1); t += min(abs(-G[l, c, 0] * dy + G[l, c, 1] * dx) / r, 2.5)
    return ciel, wc * t / max(len(P), 1)


def cherche(q0, sig, args, coupe, wc, n, rg, prior=None):          # recherche au hasard qui se resserre autour des meilleures poses
    E, poids, cum, mieux, G, P, dP = args; q0 = np.asarray(q0, "f8"); pr = q0 if prior is None else prior[0]; sp = sig * 1.3 if prior is None else prior[1]
    def f(q): c, t = note(q, E, poids, cum, mieux, G, P, dP, coupe, wc); return c - t + .12 * float((((q - pr) / sp) ** 2).sum())
    m, s = q0.copy(), sig.copy(); best = (f(m), m)
    for tour in range(n):
        Q = m + rg.normal(size=(28 if s[0] < 2 else 36, 6)) * s; v = np.array([f(q) for q in Q]); o = np.argsort(v)[:7]
        if v[o[0]] < best[0]: best = (v[o[0]], Q[o[0]].copy())
        m = .7 * Q[o].mean(0) + .3 * best[1]; s = np.maximum(.65 * s + .35 * (Q[o].std(0) * 1.3), sig * .015)
    return best


def pose(a):
    id, q0, sig, prior = a; C = VILLE; q0, sig = np.array(q0), np.array(sig); rg = np.random.default_rng(1)
    try: cum, G = prepare_photo(id, q0, C)
    except Exception as e: return id, None
    d = np.abs(C["aretes"].mean(1)[:, :2] - q0[:2]).max(1); E = C["aretes"][d < 260]; n = 1024
    hb = horizon(E, *q0[:3], n); hm = horizon_mns(C["mns"], C["x0"], C["y1"], *q0[:3], n, 2.); hm = nd.maximum_filter1d(hm, 7, mode="wrap"); w = np.where(hm > hb + .03, .15, 1.) * (hb > .02)      # derrière un arbre, le toit compte moins
    B = C["bords"]; m = np.abs(B.mean(1)[:, :2] - q0[:2]).max(1) < 90; B = B[m]; P, dP = [], []
    for x, y in B:
        L = np.linalg.norm(y - x); k = max(2, int(L / .5)); t = (np.arange(k) + .5) / k; p = x + (y - x) * t[:, None]; P.append(p); dP.append(p + (y - x) / L * .05)
    P, dP = (np.concatenate(P), np.concatenate(dP)) if P else (np.zeros((0, 3)), np.zeros((0, 3)))
    if len(P):
        r = np.linalg.norm(P - q0[:3], axis=1); v = ~cache(C["toit"], C["tx"], C["ty"], .25, P, *q0[:3], 1.2) & (r > 2.5) & (r < 80); P, dP, r = P[v], dP[v], r[v]
        if len(P) > 1200: j = rg.choice(len(P), 1200, replace=False, p=(1 / r) / (1 / r).sum()); P, dP = P[j], dP[j]
    h0 = horizon(E, *q0[:3], n); E = E[utiles(E, h0 - .1, *q0[:3])]; mieux = nd.maximum_filter1d(cum, 121, axis=0, mode="nearest"); A = lambda g: (E, w, cum, mieux, G[g], P, dP); tours = 6 if ILE and prior else 9
    pr = None if prior is None else (np.array(prior[0]), np.array(prior[1]))
    v0, q = min((cherche(q0, sig, A(0), 6., 1., tours, rg, pr) for _ in range(1 if prior else 2 if ILE else 3)), key=lambda x: x[0]); v1, q = cherche(q, sig * .25, A(1), 2.5, 1., tours, rg, pr or (q0, sig * 1.3)); c, t = note(q, *A(1), 2.5, 1.)
    # sûreté : la même note pour des poses décalées au hasard ; une bonne pose s'en détache
    Z = np.array([note(q + rg.normal(size=6) * np.array([.6, .6, .1, .025, .01, .01]), *A(1), 2.5, 1.) for _ in range(40)]); return id, dict(q=[round(float(x), 5) for x in q], ciel=round(float(c), 3), bord=round(float(t), 3), ciel0=round(float(Z[:, 0].mean()), 3), bord0=round(float(Z[:, 1].mean()), 3), part=round(float((w > 0).mean()), 3), n=len(P))


def utiles_facades(C, Q, n_max=5):
    """Pour l'île : avant de caler quoi que ce soit, les quelques photos qui serviront à chaque façade, d'après leur seul GPS ; l'imajbox d'abord, son GPS est bien meilleur."""
    I = [i for i in Q if np.abs(np.array(Q[i]["q"][:2])).max() < 310]; E = np.array([Q[i]["q"] for i in I]).reshape(-1, 6); note_ = np.array([{"ima": 1., "Qoo": .7}.get(Q[i]["ap"], .35) for i in I]); V, vx, vy = feuilles(); garde = set()
    for j in visibles(C["F"]):
        f = C["F"][j]; a, u, n, L = base(f)
        if not len(I) or f["aire"] < 14: continue
        P = points(f, 1.6).reshape(-1, 3); d = (E[:, :2] - a) @ n; s = (E[:, :2] - a) @ u; K = np.flatnonzero((d > 2) & (np.hypot(d, np.maximum(0, np.maximum(-s, s - L))) < 38)); G = []
        for k in K: o, g = regard(P, n[0], n[1], E[k, :3], C["toit"], C["tx"], C["ty"], V, vx, vy); G.append(o * np.exp(-g * 1.2) * note_[k])
        if not len(K): continue
        G = np.array(G); T = np.zeros((3, len(P))); pris = []
        while len(pris) < n_max:
            q = np.maximum(G - T.min(0), 0).mean(1); q[pris] = 0; k = int(q.argmax())
            if q[k] < .012: break
            pris.append(k); T[T.argmin(0), np.arange(len(P))] = np.maximum(T.min(0), G[k])
        if pris and (T.max(0) > .1).mean() > .35: garde |= {I[K[k]] for k in pris}
    return [i for i in sorted(Q, key=lambda i: Q[i]["t"]) if i in garde]


def poses():
    # premier passage : chaque photo seule ; deuxième : rappel vers les corrections des photos voisines du même parcours, sûreté à l'appui
    C = ville(); globals()["VILLE"] = C; Q = brutes(C); p = TRAV + "poses.json"; A = json.load(open(p)) if os.path.exists(p) else {"1": {}, "2": {}}
    mur = np.array([(np.array(f["a"]) + f["b"]) / 2 for f in C["F"] if f["libre"] > .3 and f["aire"] > 8]); garde = []; vus = {}
    for i in sorted(Q, key=lambda i: Q[i]["t"]):
        x = np.array(Q[i]["q"][:2]); l = vus.setdefault(Q[i]["col"], [])
        if not ILE and np.abs(x).max() < (b[2] - b[0]) / 2 + 50 and np.linalg.norm(mur - x, axis=1).min() < 60 and all(np.linalg.norm(x - y) > 2.8 for y in l): garde.append(i); l.append(x)
    if ILE:
        if "garde" not in A or A.get("liste", len(Q)) != len(Q): A["2"] = {}; A["liste"] = len(Q); A["garde"] = utiles_facades(C, Q); json.dump(A, open(p, "w")); print(len(A["garde"]), "photos utiles sur", len(Q))
        garde = A["garde"]
    for tour in sys.argv[3:] or ("1", "2"):
        T = []
        if ILE and tour == "2": A["2"].update({i: A["1"][i] for i in garde if Q[i]["ap"] in BIAIS})
        for i in garde:
            if i in A[tour]: continue
            s = np.array(SIG[Q[i]["ap"]]); pr = None; q0 = np.array(Q[i]["q"])
            if tour == "1" and ILE and Q[i]["ap"] in BIAIS: d, s = map(np.array, BIAIS[Q[i]["ap"]]); q0 = q0 + d; pr = (q0, s)
            if tour == "2":
                # cap, hauteur, tangage et roulis : biais de l'appareil, presque le même sur tout le parcours ; position : erreur du GPS, qui varie doucement
                V = [j for j in garde if Q[j]["ap"] == Q[i]["ap"] and A["1"].get(j)]; d = np.array([np.linalg.norm(np.array(Q[j]["q"][:2]) - q0[:2]) + 200 * (Q[j]["col"] != Q[i]["col"]) for j in V]); c = np.array([surete(A["1"][j]) for j in V]) ** 2 + 1e-5
                dq = np.array([np.array(A["1"][j]["q"]) - Q[j]["q"] for j in V]); tr = lambda v, h, z: np.c_[v[:, 0] * np.cos(h) - z * v[:, 1] * np.sin(h), z * v[:, 0] * np.sin(h) + v[:, 1] * np.cos(h), v[:, 2:]]; dq = tr(dq, np.array([Q[j]["q"][3] for j in V]), 1); m, e = np.zeros(6), np.zeros(6)
                for k in range(6): w = c * np.exp(-d / (12 if k < 2 else 120)); m[k] = mediane(dq[:, k], w); e[k] = mediane(np.abs(dq[:, k] - m[k]), w) * 1.5
                m = tr(m[None], q0[3], -1)[0]; pr = (q0 + m, np.clip(e, s * .1, s * .6)); q0, s = pr[0], pr[1] * 1.3
            T.append((i, q0, s, pr))
        with mp.get_context("fork").Pool(PROCS) as pool:
            for i, r in pool.imap_unordered(pose, T):
                A[tour][i] = r
                if time.time() - T0 > LIMITE: pool.terminate(); break
        json.dump(A, open(p, "w")); print("passage", tour, ":", len(A[tour]), "/", len(garde))
        if len(A[tour]) < len(garde): return
    r = [x for x in A["2"].values() if x]; any(x["part"] > .1 for x in r) and print("écart moyen à la ligne des toits : milieu %.2f°, 90 %% sous %.2f°" % tuple(np.percentile([x["ciel"] for x in r if x["part"] > .1], (50, 90))))


def surete(r): return max(0, (r["ciel0"] - r["ciel"])) * r["part"] + max(0, r["bord0"] * -1 + r["bord"]) * .3 if r else 0
def fiable(r, ap):                                                  # 0 : pose rejetée ; sinon confiance de 0,3 à 1
    if not r or r["part"] < .04 and r["bord"] - r["bord0"] < .1: return 0
    v = (r["ciel0"] - r["ciel"]) * min(1, r["part"] * 2) + max(0, r["bord"] - r["bord0"]); return 0 if v < .08 else min(1, .3 + v) * (.5 if ap == "Max" else 1)
def mediane(v, w): o = np.argsort(v); c = np.cumsum(w[o]); return float(v[o[np.searchsorted(c, c[-1] / 2)]])


def _ouvre(): global VILLE; VILLE = ville()


def brutes(C):                                                     # poses de départ : GPS, azimut de la photo, hauteur habituelle de l'appareil
    from pyproj import Transformer
    t = Transformer.from_crs(4326, 2154, always_xy=True); Q = {}
    for f in json.load(open(TRAV + "liste.json")):
        x, y = np.array(t.transform(*f["geometry"]["coordinates"][:2])) - O; ap = f["properties"]["pers:interior_orientation"]["camera_model"][:3]
        if ILE and ap not in ("ima", "Qoo"): continue               # caméras d'action : cap et assiette trop incertains
        if alt(C["mns"], C, x, y) - alt(C["mnt"], C, x, y) > 5 and cache(C["toit"], C["tx"], C["ty"], .25, np.array([[x + .1, y, 60.]]), x, y, 5., -9.)[0]: continue        # sous un toit (les Nefs)
        Q[f["id"]] = dict(q=[x, y, float(alt(C["mnt"], C, x, y)) + HAUT.get(ap, 2.2), np.radians(f["properties"]["view:azimuth"] or 0), 0., 0.], ap=ap, col=f["collection"], t=f["properties"]["datetime"])
    return Q
BIAIS = {"ima": ([-.1, 0, -.08, np.radians(3.1), 0, 0], [.9, .7, .08, np.radians(.35), np.radians(.35), np.radians(.3)])}      # imajbox : écart médian et dispersion mesurés sur 333 photos d'« essai » (droite, avant, haut, cap, tangage, roulis)
SIG = {"ima": [1.2, 1.2, .2, .05, .015, .015], "Qoo": [4.5, 4.5, .25, .1, .02, .02], "Max": [4.5, 4.5, .3, .15, .05, .05]}


# ---------- étape 3 : quelles photos pour quelle façade ----------
def visibles(F): return [i for i, f in enumerate(F) if f["libre"] > .3 and f["aire"] > 8 and f["z1"] - f["z0"] > 2]


def base(f): a, e = np.array(f["a"]), np.array(f["b"]); L = max(1e-6, np.linalg.norm(e - a)); u = (e - a) / L; return a, u, np.array([u[1], -u[0]]), L       # origine, sens a -> b, normale extérieure


def feuilles_ile(m=60):                                            # pareil, avec les bords des carrés voisins ; gardé sur le disque
    import laspy
    p = TRAV + "feuilles.npz"; x0, y0 = b[0] - m, b[1] - m; n = (b[2] - b[0] + 2 * m) * 2
    if not os.path.exists(p):
        V = np.zeros((n, n, 120), bool)
        for k, c in CADRES.items():
            if not os.path.exists(releve(f"{D}{k}.las")) or max(abs(c[0] - b[0]), abs(c[1] - b[1])) > 500: continue
            with laspy.open(releve(f"{D}{k}.las")) as r:
                for q in r.chunk_iterator(2_000_000):
                    c_ = np.asarray(q.classification); x, y, z = np.asarray(q.x), np.asarray(q.y), np.asarray(q.z); g = (c_ >= 3) & (c_ <= 5) & (x >= x0) & (y >= y0) & (x < x0 + n / 2) & (y < y0 + n / 2); V[((x[g] - x0) * 2).astype(int), ((y[g] - y0) * 2).astype(int), np.clip((z[g] * 2).astype(int), 0, 119)] = True
        np.savez_compressed(p, v=np.packbits(V), n=n)
    return np.unpackbits(np.load(p)["v"])[:n * n * 120].reshape(n, n, 120).astype(bool), x0 - O[0], y0 - O[1]


def feuilles():                                                    # végétation du LiDAR en cases de 50 cm
    import laspy
    if ILE: return feuilles_ile()
    p = laspy.read(releve(f"{D}{nom}.las")); c = np.asarray(p.classification); m = (c >= 3) & (c <= 5); x, y, z = (np.asarray(v)[m] for v in (p.x, p.y, p.z)); x0, y0 = b[0] - 15, b[1] - 15
    V = np.zeros((int((b[2] - b[0] + 30) * 2) + 1, int((b[3] - b[1] + 30) * 2) + 1, 120), bool); V[((x - x0) * 2).astype(int), ((y - y0) * 2).astype(int), np.clip((z * 2).astype(int), 0, 119)] = True; return V, x0 - O[0], y0 - O[1]


@nb.njit(fastmath=True, cache=True)
def regard(P, nx, ny, e, H, tx, ty, V, vx, vy):                    # par point du mur : netteté de 0 à 1 (1 = de face à moins de 12 m), 0 si caché ; et part de feuillage traversé
    o = np.zeros(len(P)); g = np.zeros(len(P))
    for i in range(len(P)):
        dx, dy, dz = P[i, 0] - e[0], P[i, 1] - e[1], P[i, 2] - e[2]; r = np.sqrt(dx * dx + dy * dy + dz * dz); c = -(dx * nx + dy * ny) / r
        if c < .17 or r > 70 or dz / r < -.42: continue
        h = np.hypot(dx, dy); s = .5; ok = True; f = 0
        while s < h - .3:
            x, y, z = e[0] + dx * s / h, e[1] + dy * s / h, e[2] + dz * s / h
            if s < h - 1.2:
                l, k = int((ty - y) / .25), int((x - tx) / .25)
                if 0 <= l < H.shape[0] and 0 <= k < H.shape[1] and H[l, k] > z: ok = False; break
            l, k, m = int((x - vx) * 2), int((y - vy) * 2), int(z * 2)
            if 0 <= l < V.shape[0] and 0 <= k < V.shape[1] and 0 <= m < V.shape[2] and V[l, k, m]: f += 1
            s += .25
        if ok: o[i] = min(1., c * 12 / r); g[i] = f * .25
    return o, g


def points(f, pas):
    a, u, n, L = base(f); m, k = max(1, round(L / pas)), max(1, round((f["z1"] - f["z0"]) / pas)); s, z = np.meshgrid((np.arange(m) + .5) / m * L, f["z1"] - (np.arange(k) + .5) / k * (f["z1"] - f["z0"])); return np.stack([a[0] + u[0] * s, a[1] + u[1] * s, z], -1)


def choix():
    C = ville(); F = C["F"]; A = json.load(open(TRAV + "poses.json"))["2"]; Q = brutes(C); V, vx, vy = feuilles()
    I = [i for i in A if A[i] and i in Q and fiable(A[i], Q[i]["ap"])]; E = np.array([A[i]["q"] for i in I]).reshape(-1, 6); sur = np.array([fiable(A[i], Q[i]["ap"]) for i in I]); R = {}; couv = tot = 0
    for j in visibles(F):
        f = F[j]; a, u, n, L = base(f); P = points(f, .7).reshape(-1, 3); d = (E[:, :2] - a) @ n; s = (E[:, :2] - a) @ u; ds = np.maximum(0, np.maximum(-s, s - L)); K = np.flatnonzero((d > 1.5) & (np.hypot(d, ds) < 55)); G = []
        for k in K:
            o, g = regard(P, n[0], n[1], E[k, :3], C["toit"], C["tx"], C["ty"], V, vx, vy); G.append(o * np.exp(-g * 1.2) * sur[k])
        tot += f["aire"]
        if not len(K): continue
        G = np.array(G); pris = []; T = np.zeros((5, len(P)))      # on ajoute la photo qui améliore le plus les 5 meilleures vues de chaque point
        while len(pris) < (5 if ILE else 12):
            q = np.maximum(G - T.min(0), 0).mean(1); q[pris] = 0; k = int(q.argmax())
            if q[k] < .008: break
            pris.append(k); T[T.argmin(0), np.arange(len(P))] = np.maximum(T.min(0), G[k])
        if pris and (T.max(0) > .12).mean() > (.55 if ILE else .2) and (not ILE or f["aire"] > 28 and L > 4 and f["z1"] - max(f["z0"], f["sol"]) > 4): R[j] = [[I[K[k]], round(float(G[k].mean()), 3)] for k in pris]; couv += f["aire"] * (T.max(0) > .12).mean()
    json.dump(R, open(TRAV + "choix.json", "w")); print(len(I), "photos fiables sur", len(A), "·", len(R), "façades vues ·", round(100 * couv / tot), "% de la surface ·", len({p for r in R.values() for p, _ in r}), "photos utiles")


def photos():
    L = {f["id"]: f for f in json.load(open(TRAV + "liste.json"))}; os.makedirs(PX + "hd", exist_ok=True); I = {p for r in json.load(open(TRAV + "choix.json")).values() for p, _ in r}; R = [i for i in I if not os.path.exists(f"{PX}hd/{i}.jpg")]
    def g(i):
        p = f"{PX}hd/{i}.jpg"
        if time.time() - T0 < LIMITE and telecharge(L[i]["assets"]["hd"]["href"], p + ".brut"): Image.open(p + ".brut").convert("RGB").resize((6144, 3072), Image.LANCZOS).save(p + ".jpg", quality=90); os.remove(p + ".brut"); os.rename(p + ".jpg", p)
    with cf.ThreadPoolExecutor(4) as x: list(x.map(g, R))
    print(len(I), "photos,", sum(not os.path.exists(f"{PX}hd/{i}.jpg") for i in I), "à télécharger")


# ---------- étape 4 : redresser et fondre ----------
RES = .07 if ILE else .05; MARGE = 1.                             # 5 cm par pixel (7 cm avec les photos de 2048 px) ; une marge autour du mur, pour caler les vues entre elles
CACHE = {}


def grande(i):                                                     # photo et ses réductions successives, gardées en mémoire pour les façades voisines
    if i not in CACHE:
        while len(CACHE) >= 7: CACHE.pop(next(iter(CACHE)))
        im = Image.open(f"{FOND}{i}.jpg"); im.load()
        if VILLE[1][i][2] == "Qoo": im = Image.fromarray(np.clip(np.asarray(im) * np.array([1.035, 1.005, .945], "f4"), 0, 255).astype("u1"))      # dominante violette de cet appareil, corrigée à moitié de l'écart mesuré sur les façades vues aussi par l'imajbox
        CACHE[i] = [np.asarray(im)] + [np.asarray(im.reduce(2 ** k)) for k in (1, 2, 3)]
    else: CACHE[i] = CACHE.pop(i)
    return CACHE[i]


@nb.njit(fastmath=True, cache=True)
def lit(I, uv):                                                    # couleur interpolée, l'image se referme sur elle-même en largeur
    H, W = I.shape[:2]; o = np.zeros((len(uv), 3), np.uint8)
    for i in range(len(uv)):
        x, y = uv[i, 0] * W - .5, min(max(uv[i, 1] * H - .5, 0.), H - 1.001); c, l = int(np.floor(x)), int(y); fx, fy = x - c, y - l; c0, c1 = c % W, (c + 1) % W
        for k in range(3): o[i, k] = np.uint8((I[l, c0, k] * (1 - fx) + I[l, c1, k] * fx) * (1 - fy) + (I[l + 1, c0, k] * (1 - fx) + I[l + 1, c1, k] * fx) * fy + .5)
    return o


def grille(f, p, m, av=0):                                            # points du plan de la façade, marge comprise, un tous les p mètres
    a, u, n, L = base(f); h = f["z1"] - f["z0"]; w, k = max(2, round(L / p)), max(2, round(h / p)); q = round(m / p); s, z = np.meshgrid((np.arange(-q, w + q) + .5) / w * L, f["z1"] - (np.arange(-q, k + q) + .5) / k * h); return np.stack([a[0] + u[0] * s + n[0] * av, a[1] + u[1] * s + n[1] * av, z], -1), n, q


def redresse(f, i, q, dep=None, av=0, res=RES):
    G, n, mg = grille(f, res, MARGE, av)
    if dep is not None: G = G + np.stack([dep[0][..., None] * np.array([*base(f)[1], 0]), -dep[1][..., None] * np.array([0, 0, 1.])]).sum(0)
    P = G.reshape(-1, 3); q = np.array(q); uv = vise(P, q, 1, 1); d = P - q[:3]; r = np.linalg.norm(d, axis=1); c = np.clip(-(d[:, :2] @ n) / r, .05, 1); niv = np.clip(np.floor(np.log2(res / (r * 2 * np.pi / LARG) * np.sqrt(c)) + .3), 0, 3).astype(int); o = np.zeros((len(P), 3), "u1"); I = grande(i)
    for k in np.unique(niv): m = niv == k; o[m] = lit(I[k], uv[m])
    return o.reshape(G.shape)


def contours(a, v):                                                # contours fins, normalisés, nuls hors du masque
    g = nd.gaussian_filter(a.astype("f4") @ np.array([.3, .5, .2], "f4"), 1); gx, gy = nd.sobel(g, 1), nd.sobel(g, 0); m = np.sqrt(nd.gaussian_filter(gx * gx + gy * gy, 8)) + 6; v = nd.binary_erosion(v, iterations=2); return np.stack([np.clip(gx / m, -2, 2) * v, np.clip(gy / m, -2, 2) * v]), v.astype("f4")


def decale(A, va, B, vb, r):                                       # ressemblance de B décalée sur A, pour tous les décalages jusqu'à r pixels
    n = [x + 2 * r for x in va.shape]; f = lambda x: np.fft.rfft2(x, n); g = lambda x: np.fft.irfft2(x, n); c = sum(g(f(A[k]) * np.conj(f(B[k]))) for k in (0, 1)); e = sum(g(f(A[k] ** 2) * np.conj(f(vb))) for k in (0, 1)); h = sum(g(f(va) * np.conj(f(B[k] ** 2))) for k in (0, 1)); s = c / (np.sqrt(np.maximum(e * h, 0)) + 30)
    i = np.arange(-r, r + 1); return s[np.ix_(i, i)]


def cale(A, va, B, vb, r, bl=60):                                  # déplacement de B vers A : un décalage par morceau de mur, puis une variation affine
    H, W = va.shape; ny, nx = max(1, round(H / bl)), max(1, round(W / bl)); X, Y, D_, P_ = [], [], [], []; S0 = decale(A, va, B, vb, r); l, c = np.unravel_index((S0 - .0004 * r * np.hypot(*np.mgrid[-r:r + 1, -r:r + 1])).argmax(), S0.shape); g = np.array([c - r, l - r], float); pic = S0[l, c]
    for i in range(ny):
        for j in range(nx):
            s = np.s_[i * H // ny:(i + 1) * H // ny, j * W // nx:(j + 1) * W // nx]
            if va[s].mean() < .25 or vb[s].mean() < .25: continue
            S_ = decale(A[(slice(None),) + s], va[s], B[(slice(None),) + s], vb[s], r); S_ = S_ - .003 * np.hypot(np.arange(-r, r + 1)[:, None] - g[1], np.arange(-r, r + 1)[None] - g[0]); l, c = np.unravel_index(S_.argmax(), S_.shape)
            if S_[l, c] > .12: X.append((j + .5) / nx - .5); Y.append((i + .5) / ny - .5); D_.append((c - r, l - r)); P_.append(S_[l, c])
    M = np.zeros((3, 2)); M[0] = g
    if len(X) >= 4:
        T = np.c_[np.ones(len(X)), X, Y]; D_ = np.array(D_, float); w = np.array(P_); reg = np.diag([.02, .3, .3]) * len(X) * .15
        for _ in range(6): M = np.linalg.solve(T.T @ (w[:, None] * T) + reg, T.T @ (w[:, None] * D_) + reg @ np.array([g, [0, 0], [0, 0]])); e = np.linalg.norm(D_ - T @ M, axis=1); w = np.array(P_) / (1 + (e / 1.5) ** 2)
    x, y = np.meshgrid((np.arange(W) + .5) / W - .5, (np.arange(H) + .5) / H - .5); return M[0, 0] + M[1, 0] * x + M[2, 0] * y, M[0, 1] + M[1, 1] * x + M[2, 1] * y, float(pic)


def agrandit(a, forme): return nd.zoom(a.astype("f4"), [forme[0] / a.shape[0], forme[1] / a.shape[1]], order=1, mode="nearest", grid_mode=True)[:forme[0], :forme[1]]


def avancee(f, K):                                                 # le vrai mur est parfois devant ou derrière celui du modèle : on garde le recul qui met les vues d'accord
    K = K[:5]; pas = np.arange(-2.5, 1.51, .5); T = np.zeros(len(pas))
    if len(K) < 2: return 0.
    for t, av in enumerate(pas):
        X = [contours(redresse(f, k["i"], k["q"], None, av, 2 * RES), k["ok2"]) for k in K]
        for u in range(1, len(K)):
            for v in range(min(u, 2)): T[t] += decale(*X[v], *X[u], 5).max() * K[u]["n"] * K[v]["n"]
    T /= T.max() + 1e-9; t = int(np.argmax(T - .03 * np.abs(pas))); d = 0.
    if 0 < t < len(pas) - 1: d = .5 * (T[t - 1] - T[t + 1]) / (T[t - 1] - 2 * T[t] + T[t + 1] - 1e-9)
    return float(pas[t] + .5 * np.clip(d, -.5, .5)) if T[t] - T[5] > .03 else 0.


def ciel_vert(a, g):                                               # g : feuillage du LiDAR devant le mur ; pixels de ciel (clairs ou bleus, sans détail) et de feuillage
    x = a.astype("f4"); R, V, B = x[..., 0], x[..., 1], x[..., 2]; g = x.mean(-1); e = np.sqrt(np.maximum(nd.gaussian_filter(g * g, 3) - nd.gaussian_filter(g, 3) ** 2, 0)); ciel = ((B > R + 12) & (B > 110) | (g > 205)) & (e < 7); ciel = nd.binary_opening(ciel, iterations=3)
    l, n = nd.label(ciel); haut = np.unique(l[:max(3, int(MARGE / RES))]); ciel = np.isin(l, haut[haut > 0]); ciel[int((MARGE + 1.8) / RES):] = False; c_ = int((MARGE + 1.5) / RES)
    cote = np.unique(np.concatenate([l[:, :3], l[:, -3:]], 1)); cote = np.isin(l, cote[cote > 0]); cote[:, c_:-c_] = False; cote[int(len(a) * .75):] = False; ciel |= cote; vert = nd.gaussian_filter(((V > R * 1.03 + 1) & (V > B * 1.1 + 2) | (V > R * .97) & (V > B * 1.22 + 2) & (V < 140) | (nd.maximum_filter(g, 15) > .25) & (V < 55) & (B < V * .82) & (V > R * .86)).astype("f4"), 5) > .33; return ciel, vert


def fond(a):
    j, f, vues = a; C, A, V, vx, vy = VILLE; I = [i for i, _ in vues if os.path.exists(f"{FOND}{i}.jpg")]
    if not I: return j, None
    Gc, n, _ = grille(f, .4, MARGE); K = []
    for i in I:
        q = A[i][0]; o, g = regard(Gc.reshape(-1, 3), n[0], n[1], np.array(q[:3]), C["toit"], C["tx"], C["ty"], V, vx, vy); im = redresse(f, i, q); fo = im.shape[:2]; feu = agrandit(np.minimum(g, 3).reshape(Gc.shape[:2]), fo); o = agrandit(np.where(g < 1.1, o * np.exp(-1.5 * g), 0).reshape(Gc.shape[:2]), fo); c, v = ciel_vert(im, feu); K.append(dict(feu=feu, i=i, q=q, im=im, o=o, ok=(o > .06) & ~c & ~v, ciel=c, sur=A[i][1], n=o.mean() * A[i][1]))
    fam = {}                                                       # un appareil de référence par façade : mêmes feuillage et lumière ; les autres ne servent qu'à compléter
    for k in K: fam.setdefault(A[k["i"]][2], []).append(k["o"][::4, ::4] * k["ok"][::4, ::4] * k["sur"])
    t = max(fam, key=lambda a: np.max(fam[a], 0).mean() * (1 if a == "ima" else .8 if a == "Qoo" else .4))
    for k in K:
        if A[k["i"]][2] != t: k["o"] = np.where(k["o"] > .06, np.maximum(k["o"] * .3, .061), 0); k["n"] *= .3
    K.sort(key=lambda k: -k["n"]); r = int(.9 / (2 * RES)); red = lambda x: x[::2, ::2]
    for k in K: x = k["im"]; k["ok2"] = agrandit(k["ok"], grille(f, 2 * RES, MARGE)[0].shape[:2]) > .5
    av = avancee(f, K)
    for k in K:
        if av: k["im"] = redresse(f, k["i"], k["q"], None, av)
        x = k["im"]; k["c"], k["v"] = contours(np.asarray(Image.fromarray(x).resize((x.shape[1] // 2, x.shape[0] // 2), Image.BOX)), k["ok"][:x.shape[0] // 2 * 2, :x.shape[1] // 2 * 2][::2, ::2])
    A0, v0 = K[0]["c"], K[0]["v"]; K[0]["d"] = (np.zeros(v0.shape), np.zeros(v0.shape), 1.); som, poi = A0 * 1., v0 * 1.
    for tour in (0, 1):
        for t, k in enumerate(K):
            if tour == 0 and t == 0: continue
            if tour: d = k["d"]; m = lambda x: nd.shift(x, (d[1].mean(), d[0].mean()), order=1); S1, P1 = som - np.stack([m(x) for x in k["c"]]), poi - m(k["v"])
            else: S1, P1 = som, poi
            if (P1 > .5).sum() < 200: k.setdefault("d", (np.zeros(v0.shape), np.zeros(v0.shape), 0.)); continue
            va = (P1 > .5).astype("f4"); dx, dy, s = cale(S1 / np.maximum(P1, 1) * va, va, k["c"], k["v"], r)
            if tour: som, poi = S1, P1
            k["d"] = (dx, dy, s); som = som + np.stack([nd.shift(x, (dy.mean(), dx.mean()), order=1) for x in k["c"]]); poi = poi + nd.shift(k["v"], (dy.mean(), dx.mean()), order=1)
    bon = [k for k in K if k["d"][2] > .16 or len(K) == 1 or k is K[0]]; w = np.array([k["n"] * k["sur"] for k in bon]) + 1e-6; m = [sum(wi * k["d"][c].mean() for wi, k in zip(w, bon)) / w.sum() for c in (0, 1)]        # la moyenne des vues fait foi, pas la première
    vues_ = []
    for k in bon:
        dx, dy = (agrandit(k["d"][c] - m[c], k["im"].shape[:2]) * 2 for c in (0, 1)); im = redresse(f, k["i"], k["q"], (-dx * RES, -dy * RES), av); c, v = ciel_vert(im, k["feu"]); vues_.append((im, k["o"] * ((k["o"] > .06) & ~nd.binary_dilation(c, iterations=2) & ~nd.binary_dilation(v, iterations=3)), k, c))
    z = np.s_[int(MARGE / RES):-int(MARGE / RES), int(MARGE / RES):-int(MARGE / RES)]; I_ = np.stack([x[0][z] for x in vues_]).astype("f4"); W = np.stack([x[1][z] for x in vues_]).astype("f4") * np.array([max(.35, k["sur"]) for k in bon], "f4")[:, None, None]
    # même exposition pour toutes, vers la photo de référence de l'appareil le plus régulier (imajbox), sinon la meilleure
    ref = 0; L_ = np.log(I_ + 6); g = np.zeros((len(bon), 3)); fait = [ref]
    for t in sorted(range(len(bon)), key=lambda t: -((W[t] > 0) & (W[ref] > 0)).sum()):
        if t == ref: continue
        c = [(((W[t] > 0) & (W[u] > 0)), u) for u in fait]; m_, u = max(c, key=lambda x: x[0].sum()); fait.append(t)
        if m_.sum() > 400: e = np.median(L_[u][m_][::7], 0) + g[u] - np.median(L_[t][m_][::7], 0); g[t] = e.mean() + np.clip(e - e.mean(), -.09, .09)
    I_ = np.clip(np.exp(L_ + g[:, None, None]) - 6, 0, 255)
    # chaque pixel vient de la vue la plus nette parmi celles qui sont d'accord avec les autres
    pas = 4; h, l = I_.shape[1:3]; ph, pl = max(1, h // pas), max(1, l // pas); mi = lambda x: np.asarray(Image.fromarray(x).resize((pl, ph), Image.BOX)); wc = np.stack([mi((x > 0).astype("f4")) * mi(x) for x in W]); P = np.stack([np.stack([mi(x[..., c] * (y > 0)) / np.maximum(mi((y > 0).astype("f4")), .05) for c in range(3)], -1) for x, y in zip(I_, W)]); P = np.stack([nd.gaussian_filter(x, (.8, .8, 0)) for x in P])
    sw = wc.sum(0) + 1e-6; Dk = np.stack([sum(wc[t] * np.minimum(np.abs(x - P[t]).mean(-1), 60) for t in range(len(P))) / np.maximum(sw - wc[u], .02) for u, x in enumerate(P)]); sc = np.where(wc > .02, np.log(np.maximum(wc, .02)) * 1.3 - Dk / 9, -30); sc = np.stack([nd.gaussian_filter(np.maximum(x, -12), 3) for x in sc]); sc = np.where(wc > .02, sc, -40); e = np.exp((sc - sc.max(0)) * 5); e = np.stack([nd.gaussian_filter(x, .7) for x in e]); w = np.stack([agrandit(x, (h, l)) for x in e]) * (W > 0) + 1e-9 * (W > 0); s = w.sum(0); out = (I_ * w[..., None]).sum(0) / np.maximum(s, 1e-12)[..., None]
    vu = (W > 0).any(0); acc = float((Dk * wc).sum() / (wc * (sw - wc > .05)).sum()) if len(bon) > 1 and (wc * (sw - wc > .05)).sum() > 0 else 99.
    doute = agrandit((np.stack([np.where(wc[u] > .02, Dk[u], 99) for u in range(len(bon))]).min(0) > 24).astype("f4"), (h, l)) > .5; doute[:max(0, h - int((f["sol"] + 2.8 - f["z0"]) / RES))] = False        # au pied du mur, les vues se contredisent : voitures, passants
    haut = ~vu & np.stack([x[3][z] for x in vues_]).any(0)
    Image.fromarray(np.dstack([np.clip(out, 0, 255), np.where(doute, 90, 255) * vu + 30 * haut]).astype("u1")).save(f"{TRAV}f/{j}.png"); return j, dict(n=len(bon), av=round(av, 2), vu=round(float(vu.mean()), 3), accord=round(acc, 2), pic=[round(k["d"][2], 2) for k in bon], dep=[[round(float((k["d"][c].mean() - m[c]) * 2 * RES), 2) for c in (0, 1)] for k in bon], net=round(float(W.max(0).mean()), 3), sur=round(float(max(k["sur"] for k in bon)), 2), vues=[k["i"] for k in bon], gain=[[round(float(v), 2) for v in x] for x in g], ref=ref)


def fusion():
    os.makedirs(TRAV + "f", exist_ok=True); C = ville(); Q = brutes(C); A = json.load(open(TRAV + "poses.json"))["2"]; A = {i: (r["q"], fiable(r, Q[i]["ap"]), Q[i]["ap"]) for i, r in A.items() if r and i in Q}; globals()["VILLE"] = (C, A, *feuilles()); X = json.load(open(TRAV + "choix.json")); F = C["F"]; p = TRAV + "fusion.json"; R = json.load(open(p)) if os.path.exists(p) else {}
    T = [(int(j), F[int(j)], v) for j, v in X.items() if (j in sys.argv[3:] if len(sys.argv) > 3 else j not in R)]; T.sort(key=lambda t: (F[t[0]]["bat"], t[1]["a"]))
    with mp.get_context("fork").Pool(PROCS) as pool:
        for j, r in pool.imap_unordered(fond, T, chunksize=3):
            R[str(j)] = r
            if time.time() - T0 > LIMITE: pool.terminate(); break
    json.dump(R, open(p, "w")); print(len(R), "/", len(X), "façades fondues")


# ---------- étape 5 : habiller toutes les façades ----------
def ajuste(a, n, g0=0, g1=0):                                      # amène une image à n lignes en ôtant ou en répétant un morceau, coupé là où ça se raccorde ; les bords g0 et g1 sont gardés
    for _ in range(12):
        L = len(a); d = n - L
        if abs(d) <= max(3, .07 * n): break
        s = nd.gaussian_filter1d(np.stack([x.mean(1) for x in np.array_split(a.astype("f4"), min(24, a.shape[1]), 1)], 1), 1.5, axis=0); best = (1e9,); mi = L - g0 - g1
        for e in range(max(8, abs(d) - int(.06 * n)) if d < 0 else min(120, abs(d), mi // 3) if mi > 60 else 24, min(int(mi * .85), abs(d) + int(.05 * n)) + 1, 2):
            c = nd.uniform_filter1d(np.abs(s[e:] - s[:-e]).mean((1, 2)), 13)[g0:L - g1 - e + 1]
            if len(c) and c.min() - .006 * e < best[0]: best = (c.min() - .006 * e, int(c.argmin()) + g0, e)
        if len(best) < 3: break
        _, z, e = best; F_ = min(5, z, L - z - e); f = np.linspace(0, 1, 2 * F_ + 1)[:, None, None] if F_ > 0 else None
        if d < 0: o = np.concatenate([a[:z], a[z + e:]]).astype("f4"); j = z; A_, B_ = a[z - F_:z + F_ + 1], a[z + e - F_:z + e + F_ + 1]
        else: o = np.concatenate([a[:z + e], a[z:]]).astype("f4"); j = z + e; A_, B_ = a[z + e - F_:z + e + F_ + 1], a[z - F_:z + F_ + 1]
        if f is not None and len(A_) == len(B_) == len(f): o[j - F_:j + F_ + 1] = A_ * (1 - f) + B_ * f
        a = o.astype("u1")
    return a if len(a) == n else np.asarray(Image.fromarray(a).resize((a.shape[1], n), Image.LANCZOS))


def rebouche(a, ok):                                               # comble les trous en recopiant la façade elle-même, décalée d'un pas de travée ou d'étage
    if ok.all(): return a
    H, W = ok.shape; h, w = max(1, H // 2), max(1, W // 2); k = (min(H, 2 * h), min(W, 2 * w)); q = nd.gaussian_filter(np.asarray(Image.fromarray(a[:k[0], :k[1]]).resize((w, h), Image.BOX)).astype("f4"), (.7, .7, 0)); m = ok[:k[0]:2, :k[1]:2][:h, :w]; m = nd.binary_erosion(m, border_value=1); a = a.astype("f4"); ok = nd.binary_erosion(ok, iterations=2, border_value=1); reste = ~ok; out = a * ok[..., None]
    n = (2 * h, 2 * w); f = lambda x: np.fft.rfft2(x, n); g = lambda x: np.fft.irfft2(x, n); y = nd.binary_dilation(~m, iterations=18) & m; V = m.astype("f4"); Q = (q - q[m].mean(0) if m.any() else q) * V[..., None]; fV = f(V)
    for tour in range(7):
        r = ~m if tour == 0 else reste[:k[0]:2, :k[1]:2][:h, :w]
        if r.sum() < 6 or y.sum() < 60: break
        yy = (y & nd.binary_dilation(r, iterations=18)).astype("f4")
        if yy.sum() < 60: break
        e = sum(g(np.conj(f(Q[..., c] ** 2 * yy)) * fV) + g(np.conj(f(yy)) * f(Q[..., c] ** 2)) - 2 * g(np.conj(f(Q[..., c] * yy)) * f(Q[..., c])) for c in range(3)); nb_ = g(np.conj(f(yy)) * fV); cv = g(np.conj(f(r.astype("f4"))) * fV) / r.sum()        # écart moyen, part de l'anneau comparable, part du trou comblée
        dy, dx = np.meshgrid(np.fft.fftfreq(n[0], 1 / n[0]), np.fft.fftfreq(n[1], 1 / n[1]), indexing="ij"); c = np.sqrt(np.maximum(e, 0) / np.maximum(nb_, 1) / 3) + 26 * (1 - np.clip(cv, 0, 1)) + 7 * (np.abs(dy) > 2) + .008 * np.hypot(dx, dy) + 1e3 * ((np.hypot(dx, dy) < 5) | (nb_ < .25 * yy.sum()) | (cv < .03)); i = np.unravel_index(c.argmin(), c.shape)
        if c[i] > 900: break
        oy, ox = int(dy[i]) * 2, int(dx[i]) * 2; src = nd.shift(a, (-oy, -ox, 0), order=0, cval=0); sv = nd.shift(ok.astype("u1"), (-oy, -ox), order=0, cval=0) > 0; p = reste & sv; bord = nd.binary_dilation(p, iterations=6) & sv & ~p; d = 1 - np.clip(nd.distance_transform_edt(~p) / 7, 0, 1)
        co = np.clip(np.median(out[bord], 0) / np.maximum(np.median(src[bord], 0), 8), .8, 1.25) if bord.sum() > 30 else 1.; out = np.where(sv[..., None], out * (1 - d[..., None]) + np.clip(src * co, 0, 255) * d[..., None], out); reste = reste & ~p
    if reste.any():                                                # ce qui reste : la couleur la plus proche sur la même ligne, puis lissage
        l = (~reste).any(1); i = nd.distance_transform_edt(reste, sampling=(6, 1), return_distances=False, return_indices=True) if l.any() else None
        if i is not None: x = out[i[0], i[1]]; out = np.where(reste[..., None], nd.gaussian_filter(x, (2, 8, 0)), out)
    return np.clip(out, 0, 255).astype("u1")


def expositions(R):                                                # exposition de chaque photo, déduite de toutes les façades vues par deux photos : une même teinte d'un bâtiment à l'autre
    from scipy.sparse import coo_matrix, linalg
    ap = {f["id"]: f["properties"]["pers:interior_orientation"]["camera_model"][:3] for f in json.load(open(TRAV + "liste.json"))}; I = sorted({v for r in R.values() if r for v in r["vues"]}); n = {i: k for k, i in enumerate(I)}; C_ = {"Qoo": len(I), "Max": len(I) + 1}; l, c, v, y = [], [], [], []; m = 0
    for r in R.values():
        if not r: continue
        for t, i in enumerate(r["vues"]):
            if t != r["ref"] and any(r["gain"][t]): l += [m, m]; c += [n[r["vues"][r["ref"]]], n[i]]; v += [1, -1]; y.append(np.mean(r["gain"][t])); m += 1
    for i in I:
        l.append(m); c.append(n[i]); v.append(.5)
        if ap[i] in C_: l.append(m); c.append(C_[ap[i]]); v.append(-.5)
        y.append(0); m += 1
    x = linalg.lsqr(coo_matrix((v, (l, c)), (m, len(I) + 2)).tocsr(), np.array(y))[0]; print("écart d'exposition des appareils :", {k: round(float(x[j]), 2) for k, j in C_.items()}); return {i: float(x[n[i]]) for i in I}


# relevé à l'oeil sur les planches de contrôle, en coordonnées locales pour survivre à un nouveau numérotage des façades
A_LA_MAIN = {"essai": dict(rejet=[(-102, -143), (-93, -157), (242, 250), (-158, -240), (-85, -15), (-197, -99), (314, 213), (250, -91), (-112, -186), (239, -93), (138, -111), (-111, -35), (185, 232), (98, -217), (-137, -19), (-95, -222), (-98, -224), (-111, -229), (177, -67), (223, 201), (-99, -229), (-79, -195), (187, -211), (159, 242), (-105, -185), (203, 54), (-35, -181), (200, -98), (95, -77), (-81, -33), (146, -212), (103, -179)], source=[(213, 167, 0, 0), (-15, -60, 0, 0), (160, -217, 0, 0), (205, 57, 0, 0), (-139, -22, 0, 0), (259, 231, 0, 0), (228, 224, 0, 0), (-54, -17, 0.27, 0.72), (-62, -63, 0.42, 1), (214, 213, 0, 0.85), (188, -202, 0, 0), (-236, -101, 0, 0), (-41, -238, 0, 0), (-4, -63, 0, 0), (261, 48, 0, 0), (-59, -240, 0.05, 1), (248, -28, 0, 0.7), (150, 221, 0, 0.6), (187, 227, 0, 0), (-39, -230, 0, 0.55), (178, 201, 0, 0), (-76, -224, 0, 0), (91, -226, 0.38, 1), (205, 260, 0, 0), (-151, -241, 0, 0), (-111, -123, 0, 0), (-5, -62, 0, 0), (-113, -27, 0, 0), (-51, -77, 0, 0), (-79, -195, 0, 0), (85, 17, 0.5, 0.93), (-132, -247, 0.42, 1), (202, 237, 0, 0), (-102, -215, 0, 0), (190, 230, 0, 0), (-105, -185, 0, 0)], halles=["BATIMENT0000000302923132"])}
def marque(f, quoi):
    if ILE: return None
    m = (np.array(f["a"]) + f["b"]) / 2; return next((p[2:] or True for p in A_LA_MAIN.get(nom, {}).get(quoi, []) if np.hypot(m[0] - p[0], m[1] - p[1]) < 1.5), None)        # source : part de la largeur, de gauche à droite, qu'on peut recopier ailleurs (sans enseigne, arbre ni flou)


def bonne(r, f):                                                   # la photo mérite-t-elle d'être posée ?
    if not r or marque(f, "rejet") or r["vu"] < .45 or r["net"] < .09: return False
    p = np.mean(sorted(r["pic"])[-3:]); return r["n"] > 1 and (p > .4 or p > .27 and r["net"] > .34) and not (r["accord"] > 23 and p < .5) or r["n"] == 1 and r["sur"] > .5 and r["net"] > .25


def reelle(a):
    j, f, x, *cp = a; q = np.asarray(Image.open(f"{TRAV}f/{j}.png")); cp = round(cp[0] / RES) if cp and cp[0] else 0; tout = len(q); q = q[:tout - cp]; c = q[..., :3].astype("f4") / 255 * np.exp(-x) * 1.3; m = float(np.percentile(c[q[..., 3] > 200].mean(-1)[::9], 70)) if (q[..., 3] > 200).any() else .55; c = c * (.6 / max(m, .1)) ** .45; c = np.where(c > .78, .78 + .2 * np.tanh((c - .78) / .3), c); ok = nd.binary_opening(q[..., 3] > 200, iterations=3) & (np.asarray(Image.open(f"{TRAV}f/{j}_m.png"))[:tout - cp] > 0 if ILE else True); vrai = float(ok.mean()) * len(q) / tout; h = len(q); m = min(h - 8, int(2.2 / RES)); v = q[..., :3].astype("f4"); g = v.mean(-1); e = np.sqrt(np.maximum(nd.gaussian_filter(g * g, 4) - nd.gaussian_filter(g, 4) ** 2, 0)); n_, _ = nd.label(nd.binary_erosion((g > 170) & (e < 5) & (v[..., 2] > v[..., 0] - 6) & ok, iterations=4)); t = np.bincount(n_.ravel())[1:]
    if not ILE and len(t) and t.max() * RES * RES > max(12, .06 * ok.size * RES * RES): return j, 0.      # du ciel au milieu du mur : la photo ne montre pas cette façade
    if m > 0:                                                      # ciel vu au-dessus de l'acrotère réel : on prolonge le haut du mur
        ciel = q[..., 3] == 30; ciel[m:] = False; bas = np.where(ciel.any(0), h - 1 - np.argmax(ciel[::-1], 0), -1); bas = np.where(bas >= 0, nd.maximum_filter1d(bas, 15) + 5, -1); l = np.arange(h)[:, None]; t = (l <= bas[None]) & (bas[None] >= 0) & ok[np.clip(bas + 6, 0, h - 1), np.arange(ok.shape[1])][None]
        if t.any(): x = np.stack([c[np.clip(bas + d, 0, h - 1), np.arange(c.shape[1])] for d in (2, 4, 6)]).mean(0); x = nd.gaussian_filter1d(x, 6, axis=0); c = np.where(t[..., None], x[None] * (1 - .25 * (l < 4)[..., None]), c); ok |= t
    pose_ = rebouche((c * 255).astype("u1"), ok) if ok.any() else None
    if pose_ is not None: Image.fromarray(pose_).save(f"{TRAV}h/{j}.png")
    return j, vrai


def teinte(a): v = a.reshape(-1, 3); g = v.mean(1); return np.median(v[g >= np.percentile(g, 55)], 0)        # couleur du mur : la moitié claire


def teinte_haut(a):                                                # couleur dominante du mur au-dessus des voitures et des enseignes (la plus fréquente de la moitié claire), et part de l'image qui a cette couleur
    v = a[int(len(a) * .06):max(8, int(len(a) * .72))].reshape(-1, 3).astype("f4"); g = v.mean(1); n = nd.gaussian_filter1d(np.histogram(g, 64, (0, 256))[0].astype("f8"), 2.5) * (np.arange(64) + 8.) ** .5; n[:int(np.percentile(g, 35) // 4)] = 0; m = np.argmax(n) * 4 + 2
    c = np.median(v[np.abs(g - m) < 14], 0); return c, float((np.abs(v - c).max(1) < 32).mean())


def teinte_sure(a):                                                # d'une photo écartée, on ne prend que la clarté si elle tire au vert ou au bleu : c'est l'ombre et le ciel, pas l'enduit
    c, p = teinte_haut(a); froid = float(np.clip((max(c[1], c[2]) - c[0] + 2) / 10, 0, 1)); return c * (1 - .85 * froid) + c.mean() * np.array([1.03, 1., .95], "f4") * .85 * froid, p


def bruit(rg, h, l, e): x = nd.gaussian_filter(rg.normal(size=(h, l)), e, mode="wrap"); return x / (x.std() + 1e-6)


def mur_nu(rg, h, l, c):                                           # petit mur, acrotère, local en toiture : enduit, joints, couvertine
    a = np.ones((h, l, 3), "f4") * c; a *= (1 + .018 * bruit(rg, h, l, 1) + .03 * bruit(rg, h, l, (14, 5)))[..., None]; pas = int(rg.integers(24, 60))
    if h > 30: a[:, pas // 2::pas] *= .93
    a[:3] *= .72; a[3:6] *= 1.06; a[-max(2, h // 25):] *= .9; return np.clip(a, 0, 255).astype("u1")


def hangar(rg, h, l, c):                                           # bardage nervuré, bandeau vitré en haut, portes en bas
    x = np.arange(l); a = np.ones((h, l, 3), "f4") * c; a *= (1 + .07 * np.sign(np.sin(x * 2 * np.pi / 5)) + .03 * (x // int(rg.integers(18, 24)) % 2))[None, :, None]; a *= (1 + .025 * bruit(rg, h, l, (25, 3)) + .012 * bruit(rg, h, l, 1))[..., None]; pose_ = int(rg.integers(100, 130))
    if h > 110: z0, z1 = 16, 16 + min(36, h // 6); a[z0:z1] = np.array([92, 98, 101]) * (1 + .05 * bruit(rg, z1 - z0, l, (8, 12)))[..., None]; a[z0:z1, ::24] = c * .6; a[[z0, z1]] = c * .55
    if h > 70:
        for k in range(pose_ // 2, l - 90, pose_ * int(rg.integers(2, 4))): t = min(h - 10, int(rg.integers(64, 90))); w = int(rg.integers(60, 84)); t0 = c * rg.uniform(.45, .8); a[-t:, k:k + w] = t0; a[-t::10, k:k + w] *= .85; a[-t - 3:-t, k - 3:k + w + 3] = c * .5; a[-t:, [k, k + w]] = c * .4
    a[:, ::pose_] *= .8; a[:4] *= .6; a[-8:] = np.array([120, 118, 114]); return np.clip(a, 0, 255).astype("u1")


def halle(rg, h, l, c, clos):                                      # les Nefs : poteaux et poutres rivetés, panneaux clairs entre les poteaux ou charpente ouverte sur l'ombre
    fer = np.array([84, 62, 56.]); x, y = np.arange(l), np.arange(h)[:, None]; pas = 110; mi = int(h * .48); a = np.ones((h, l, 3), "f4") * (np.array([166, 168, 165.]) if clos else np.array([46, 43, 42.]))
    if clos: a *= (1 + .1 * (rg.random(l // 13 + 1)[x // 13] - .5) + .03 * np.sign(np.sin(x * 1.6)))[None, :, None]; a[(y[:, 0] > mi - 24) & (y[:, 0] < mi + 26)] = fer * .75; a[int(h * .72):, :] *= np.where(rg.random(l // 55 + 1)[x // 55] < .3, .45, 1)[None, :, None]
    else:
        a *= (1.25 - .5 * y / h)[..., None]
        for k in range(3): z = int(h * (.12 + .28 * k)); a[z:z + 5] = fer * .9; a[z + 26:z + 31] = fer * .8; t = (np.abs((x + y) % 52 - 26) < 2) | (np.abs((x - y) % 52 - 26) < 2); q = np.s_[z:z + 28]; a[q][t[q]] = fer * .8
        a[int(h * .8):] = np.array([120, 116, 110]) * (1 + .12 * (rg.random(l // 60 + 1)[x // 60] - .5))[None, :, None]
    a[:, x % pas < 7] = fer; a[:, x % pas == 7] = fer * .55; a[:14] = np.array([150, 153, 154]); a[14:18] = fer * .5; a *= (1 + .025 * bruit(rg, h, l, (12, 2)) + .015 * bruit(rg, h, l, 1))[..., None]; return np.clip(a, 0, 255).astype("u1")


def composee(a):
    j, f, dons, c, genre = a; rg = np.random.default_rng(j); h, l = max(2, round((f["z1"] - f["z0"]) / RES)), max(2, round(base(f)[3] / RES)); src = None
    if genre == "nu" or not dons and genre != "hangar": o = mur_nu(rg, h, l, c)
    elif genre == "hangar": o = hangar(rg, h, l, c)
    elif genre == "halle": o = halle(rg, h, l, c, (f["a"][1] + f["b"][1]) / 2 > 10)
    else:
        src, g, meme = dons[int(rg.integers(0, min(len(dons), 2)))]; q = np.asarray(Image.open(f"{TRAV}h/{src}.png")); k = q.shape[1]; f0, f1 = marque(g, "source") or (0, 1); q = q[:, int(k * max(.03, f0)):int(k * min(.97, f1))]; px = lambda z: int(round(z / RES)); bas = f["z0"] <= f["sol"] + 2.5
        if meme and g["z1"] >= f["z1"] - .8 and g["z0"] <= f["z0"] + 1.5: z = max(0, px(g["z1"] - f["z1"])); q = q[z:z + h]        # même bâtiment : mêmes étages, aux mêmes altitudes
        else:                                                      # sinon on cale le sol et le haut, et on ajoute ou retire des étages
            q = q[:max(20, len(q) - px(max(0, g["sol"] - g["z0"])))] if bas else q[:max(20, len(q) - px(max(0, g["sol"] + 3.8 - g["z0"])))]; sous = px(max(0, f["sol"] - f["z0"])) if bas else 0; q = ajuste(q, max(2, h - sous), 8, px(3.4) if bas else 8)
        q = ajuste(np.ascontiguousarray(q), h, 8, min(60, h // 4)) if abs(len(q) - h) > 6 else np.concatenate([q, np.repeat(q[-1:], max(0, h - len(q)), 0)])[:h]; k = q.shape[1]
        if k > l * 1.6: d = int(rg.integers(0, k - int(l * 1.25))); q = q[:, d:d + int(l * 1.25)]
        q = np.ascontiguousarray(ajuste(np.ascontiguousarray(q.transpose(1, 0, 2)), l).transpose(1, 0, 2)); o = np.clip(q * rg.uniform(.94, 1.05) * (1 + rg.uniform(-.01, .01, 3)), 0, 255).astype("u1")
    Image.fromarray(o).save(f"{TRAV}h/{j}.png"); return j, src


def nuit(a, rg):                                                   # vitres : zones sombres et nettes, d'une taille de fenêtre ; on en éclaire une partie
    g = nd.gaussian_filter(a.astype("f4").mean(-1), 1); h, l = g.shape; w = np.percentile(g, 62); m = nd.binary_opening(g < w * .66, np.ones((9, 7))); m = nd.binary_closing(m, np.ones((3, 3))); n_, k = nd.label(m); o = np.zeros((h, l), "f4")
    for i, s in enumerate(nd.find_objects(n_)):
        z, x = s; hh, ll = z.stop - z.start, x.stop - x.start; q = n_[s] == i + 1; ar = q.sum() * RES * RES
        if ar < .4 or hh < 12 or q.mean() < .45: continue
        for u in range(0, max(1, round(hh / 58))):                 # grande vitrage : découpé par étage et par pièce
            for v in range(0, max(1, round(ll / 64))):
                if rg.random() < .42: a_, b_ = max(1, round(hh / 58)), max(1, round(ll / 64)); t = np.s_[u * hh // a_:(u + 1) * hh // a_, v * ll // b_:(v + 1) * ll // b_]; o[s][t] = np.maximum(o[s][t], q[t] * rg.uniform(120, 255))
    return np.asarray(Image.fromarray(np.clip(o * (.75 + .5 * g / max(w, 1)), 0, 255).astype("u1")).resize((max(1, l // 2), max(1, h // 2)), Image.BOX))


def habille():
    if ILE: return habille_ile()
    os.makedirs(TRAV + "h", exist_ok=True); F = json.load(open(S + "facades.json")); B = json.load(open(S + "batiments.json")); R = json.load(open(TRAV + "fusion.json")); V = visibles(F); X = expositions(R); O_ = {}
    ok = {int(j): r for j, r in R.items() if bonne(r, F[int(j)])}
    with mp.get_context("fork").Pool(PROCS) as pool: part = dict(pool.imap_unordered(reelle, [(j, F[j], X[r["vues"][r["ref"]]]) for j, r in ok.items()], chunksize=4))
    part = {j: p for j, p in part.items() if p > .3}; H = lambda f: f["z1"] - max(f["z0"], f["sol"]); T = []; mil = {j: (np.array(F[j]["a"]) + F[j]["b"]) / 2 for j in V}; D_ = [j for j in part if part[j] > .62 and marque(F[j], "source") != (0, 0) and ok[j]["accord"] < 28 and np.mean(sorted(ok[j]["pic"])[-3:]) > .4 and ok[j]["net"] > .14 and H(F[j]) > 5 and base(F[j])[3] > 7]; coul = {j: teinte(np.asarray(Image.open(f"{TRAV}h/{j}.png"))) for j in part}
    for j in V:
        if j in part: continue
        f = F[j]; L = base(f)[3]; h = f["z1"] - f["z0"]; u = B[f["bat"]]; haut = f["z0"] > f["sol"] + 2.5; n = base(f)[2]
        def cout(d): g = F[d]; meme = g["bat"] == f["bat"]; return (0 if meme else .8 + np.linalg.norm(mil[d] - mil[j]) / 70) + 1.4 * abs(np.log(H(g) / max(H(f), 2.5))) * (not (meme and haut)) + 1.2 * (1 - part[d]) + .4 * (B[g["bat"]]["usage"][:4] != u["usage"][:4]) - .5 * ok[d]["net"]
        o = sorted(D_, key=cout)[:3]; w = sorted(coul, key=lambda d: 40 * (F[d]["bat"] != f["bat"]) + np.linalg.norm(mil[d] - mil[j]))[:3]; c = np.median([coul[d] for d in w], 0) if w else np.array([170, 168, 162.])
        genre = "halle" if u["id"] in A_LA_MAIN.get(nom, {}).get("halles", []) and h > 6 and L > 6 else "nu" if h < 3.2 or L < 1.6 or haut and h < 4.2 else "hangar" if u["usage"].startswith("Indus") and h < 12 or u["usage"].startswith("Comm") and (u["h"] or 9) < 9 and L > 18 else "photo"
        if genre in ("hangar", "photo") and not (o and F[o[0]]["bat"] == f["bat"]):      # bâtiment bas : sa propre façade photographiée, même petite, vaut mieux qu'un dessin
            p = sorted((d for d in part if F[d]["bat"] == f["bat"] and part[d] > .62 and H(F[d]) > 2.4 and base(F[d])[3] > 5 and marque(F[d], "source") != (0, 0)), key=lambda d: -F[d]["aire"])[:2]
            if p: o, genre = p, "photo"
        T.append((j, f, [(d, F[d], F[d]["bat"] == f["bat"]) for d in o], c, genre))
    with mp.get_context("fork").Pool(PROCS) as pool: src = dict(pool.imap_unordered(composee, T, chunksize=6))
    at = {t[0]: t[4] for t in T}; json.dump({str(j): dict(reel=round(part[j], 2), genre="photo") if j in part else dict(reel=0, genre={"photo": "composee"}.get(at[j], at[j]), source=src[j]) for j in V}, open(TRAV + "habille.json", "w")); A_ = sum(F[j]["aire"] for j in V)
    print(len(part), "façades photographiées sur", len(V), "· part de la surface en vraie photo : %.0f %%" % (100 * sum(F[j]["aire"] * part[j] for j in part) / A_), "· habillées :", {g: round(100 * sum(F[j]["aire"] for j in at if at[j] == g) / A_) for g in ("photo", "hangar", "halle", "nu")}, "% ·", round(time.time() - T0), "s")


# ---------- l'île : un examen automatique à la place du tri à l'oeil, et des murs dessinés ----------
def bandes_floues(v, ok):
    """Colonnes du mur où l'image est floue alors que le reste est net (une seule vue, trop rasante d'un côté) : par bandes de 2,5 m, le détail fin rapporté au détail moyen
    tombe sous .22 et sous la moitié de ce qu'il vaut dans les bandes nettes. Les bandes sans relief (mur aveugle) ne disent rien."""
    g = v.mean(-1); m = nd.binary_erosion(ok, iterations=2); fin, moyen = g - nd.gaussian_filter(g, .8), nd.gaussian_filter(g, 1.2) - nd.gaussian_filter(g, 3.5); B = np.array_split(np.arange(ok.shape[1]), max(3, min(24, round(ok.shape[1] * RES / 2.5)))); o = np.zeros(ok.shape[1], bool); q = []
    for s in B: k = m[:, s]; q.append((np.nan, 0) if k.mean() < .3 else (np.sqrt((fin[:, s][k] ** 2).mean()) / (np.sqrt((moyen[:, s][k] ** 2).mean()) + 1), np.sqrt((moyen[:, s][k] ** 2).mean())))
    n, c = np.array(q).T
    if np.isfinite(n).sum() < 3: return o
    net = np.nanpercentile(n, 80); fort = np.nanmedian(c[np.isfinite(n)])
    for s, x, y in zip(B, n, c):
        if x < min(.22, .5 * net) and y > .6 * fort: o[s] = True
    return o


def examen(a):
    """Mesures sur la façade fondue. aplomb : part des contours nets qui sont horizontaux ou verticaux (un mur bien redressé en a beaucoup ; un arbre, une voiture,
    une rue en fuite ou une photo mal calée, peu) ; biais : pente de ses lignes, en degrés ; ciel, vert : parts du mur. Les morceaux de mur sans aplomb
    (arbre, passant, vues mal raccordées) et les bandes floues sont retirés du masque <j>_m.png et seront rebouchés comme les autres trous."""
    j, f = a; q = np.asarray(Image.open(f"{TRAV}f/{j}.png")); v = q[..., :3].astype("f4"); e_ = lambda m: m / RES; ok = nd.binary_opening(q[..., 3] > 200, iterations=2); d = dict(vu0=round(float(ok.mean()), 3), haut=round(float((q[..., 3] == 30).mean()), 3)); vide = {**d, "vu": 0, "aplomb": 0, "biais": 9, "ciel": 0, "vert": 0, "pied": 0, "teinte": None}
    dedans = nd.binary_erosion(ok, iterations=3, border_value=1)
    if d["vu0"] < .3 or dedans.sum() < 400: return j, vide
    g = nd.gaussian_filter(v @ np.array([.3, .5, .2], "f4"), e_(.09)); gx, gy = nd.gaussian_filter(g, 1, order=(0, 1)), nd.gaussian_filter(g, 1, order=(1, 0)); A_, B_, C_ = (nd.gaussian_filter(x, e_(.125)) for x in (gx * gx, gy * gy, gx * gy)); an = np.degrees(.5 * np.arctan2(2 * C_, A_ - B_)); e = (an + 45) % 90 - 45; w = np.sqrt((A_ - B_) ** 2 + 4 * C_ ** 2)
    s = max(np.percentile(w[dedans], 85), 1.); k = dedans & (w > s); w = np.sqrt(w); tot = w[k].sum(); d["aplomb"] = round(float(w[k & (np.abs(e) < 8)].sum() / tot), 3); b_ = []
    for axe in (0, 1): z = k & ((np.abs(an) < 45) == (axe == 0)) & (np.abs(e) < 14); h, _ = np.histogram(e[z], 56, (-14, 14), weights=w[z]); h = nd.gaussian_filter1d(h.astype("f8"), 2); b_.append(abs(float(np.argmax(h) - 27.5) / 2) if h.sum() > .08 * tot else 0); part_ = min(part_, float(w[z].sum() / tot)) if axe else float(w[z].sum() / tot)
    t = dedans & (w > np.sqrt(s) * .55); n0 = nd.gaussian_filter((w * t).astype("f4"), e_(.8)); n1 = nd.gaussian_filter((w * (t & (np.abs(e) < 9))).astype("f4"), e_(.8)); r = n1 / np.maximum(n0, 1e-6); bas = (np.arange(len(q)) > len(q) - e_(f["sol"] + 2.3 - f["z0"]))[:, None]; mal = (n0 > .5 * np.median(n0[dedans])) & (r < np.where(bas, .46, .38))
    R, V, B = v[..., 0], v[..., 1], v[..., 2]; gr = v.mean(-1); et = np.sqrt(np.maximum(nd.gaussian_filter(gr * gr, 4) - nd.gaussian_filter(gr, 4) ** 2, 0)); clair = np.percentile(gr[ok], 60); lisse = nd.binary_opening(ok & (et < 5) & ((B > R + 8) & (B - R > np.median((B - R)[ok]) + 6) & (gr > clair) | (gr > max(215, min(252, np.percentile(gr[ok], 70) + 12)))), iterations=4); vert = ok & (nd.gaussian_filter(((V > R * 1.02 + 1) & (V > B * 1.12 + 2)).astype("f4"), 3) > .4)
    mur = ok & (np.arange(len(q))[:, None] > .4 * len(q)) & ~bas; mur = mur if mur.sum() > 400 else ok; ref = np.percentile(gr[mur], (50, 75)); mur &= gr >= ref[0]; bleu = B - R; pale = nd.binary_opening(ok & (et < 8) & (gr > ref[0]) & ((bleu > np.median(bleu[mur]) + 7) | (gr > ref[1] + 14)), iterations=5) | ok & (nd.gaussian_filter((ok & (gr > ref[0] - 6) & (bleu > np.median(bleu[mur]) + 9)).astype("f4"), e_(.2)) > .6); pale |= nd.binary_dilation(q[..., 3] == 30, iterations=3); l_, n_ = nd.label(pale); bord = np.unique(np.concatenate([l_[:3].ravel(), l_[:int(len(q) * .7), :3].ravel(), l_[:int(len(q) * .7), -3:].ravel()])) if n_ else []; ta = np.bincount(l_.ravel(), minlength=n_ + 1); fond_ = nd.binary_dilation(np.isin(l_, [i for i in bord if i and ta[i] > .015 * ok.size]), iterations=6) & ok      # grande plage claire et lisse qui entre par le haut ou un côté : le ciel derrière un mur plus court que le modèle
    pb = bas[:, 0] & (np.arange(len(q)) < len(q) - e_(f["sol"] - f["z0"]) if f["sol"] > f["z0"] else bas[:, 0]); kp = t & pb[:, None]; d["aplomb_pied"] = round(float(w[kp & (np.abs(e) < 8)].sum() / max(w[kp].sum(), 1e-6)), 3); lig = np.where(dedans & (np.abs(an) > 82), w, 0).sum(1) / np.maximum(dedans.sum(1), len(q[0]) * .3); lig = nd.gaussian_filter1d(lig, 2); d["etage"] = 0
    for bas_, haut_ in ((2.7, 4.3), (4.3, 6.4)):                   # un camion dépasse parfois la première ligne : on monte alors d'un cran
        y0, y1 = (int(len(q) - e_(f["sol"] - f["z0"] + v_)) for v_ in (haut_, bas_))
        if not 0 < y0 < y1 - 4 or y1 > len(q): break
        y = y0 + int(np.argmax(lig[y0:y1])); d["etage"] = round((len(q) - y) * RES, 2); m = np.s_[max(0, y - int(e_(1.3))):y]; kp = t[m]
        if w[m][kp & (np.abs(e[m]) < 8)].sum() > .62 * w[m][kp].sum(): break      # aplomb_pied : voitures et passants le font chuter ; etage : hauteur de la ligne la plus nette au-dessus du rez-de-chaussée
    hp = int(e_(max(2.8, f["sol"] - f["z0"] + 2.8))); fl = bandes_floues(v[:-hp], ok[:-hp]) if len(q) > hp + 30 else np.zeros(len(q[0]), bool); d["flou"] = round(float(fl.mean()), 3); ok2 = ok & ~mal & ~vert & ~fond_ & ~fl[None]; c = v[ok2 & (gr >= np.percentile(gr[ok], 55)) & (gr < 235)]; Image.fromarray((ok2 * 255).astype("u1")).save(f"{TRAV}f/{j}_m.png")
    d["deux"] = round(part_, 3); d["fond"] = round(float(fond_.sum() / ok.sum()), 3); d["coupe"] = bool(d["etage"] and f["z0"] < f["sol"] + 1 and f["z1"] - f["sol"] > d["etage"] + 2.6 and (d["aplomb_pied"] < .7 or ok2[pb].mean() < .82)); hors = ok2[:len(q) - int(e_(d["etage"]))] if d["coupe"] else ok2
    d.update(vu=round(float(hors.mean()), 3), mal=round(float((mal & ok).sum() / ok.sum()), 3), biais=round(max(b_), 2), ciel=round(float(lisse.sum() / ok.sum()), 3), vert=round(float(vert.sum() / ok.sum()), 3), pied=round(float(ok2[bas[:, 0]][:, ~fl].mean()) if bas.any() and not fl.all() else 1, 3), teinte=[round(float(x), 1) for x in np.median(c, 0)] if len(c) > 50 else None); return j, d


def juste(r, e, f):                                                 # la photo peut-elle être posée ? seuils réglés sur le tri à l'oeil d'« essai » (voir facades_ile.py)
    if not r or not e or e["teinte"] is None: return False
    p = np.mean(sorted(r["pic"])[-3:]); a, h = e["aplomb"], f["z1"] - f["sol"]; grille_ = a > .82 and p > .4; sain = r["n"] > 2 and p > .38 and r["accord"] < 21 and e["mal"] < .11 and r["net"] > .2      # grille_ : trame très nette ; sain : plusieurs vues qui se recouvrent bien
    taille = f["z1"] - max(f["z0"], f["sol"]) > 4 and base(f)[3] > 4 and f["aire"] > 28; droit = a > (.59 if sain else .65 if h > 6.4 else .75) and e["biais"] <= (5 if sain and a > .66 else 3 if a > .72 else 2.3) and e["deux"] > .07
    libre = e["vu"] > .74 and e["ciel"] < .05 and e["haut"] + e["fond"] < .12 and e["vert"] < .08 and e["mal"] < .22; bas = e["coupe"] or e["aplomb_pied"] > .6 and e["pied"] > .75 or sain and h < 7.5 and e["pied"] > .68 and e["aplomb_pied"] > .55
    return taille and droit and libre and bas and r["accord"] < (31 if grille_ else 25) and r["net"] > .14 and (r["n"] > 1 and p > .27 or r["n"] == 1 and r["sur"] > .5 and r["net"] > .25)


def profils(F):                                                    # descente du haut de chaque mur sous son point le plus haut : ([positions], [mètres]) ; None si le haut est droit
    z = np.load(S + "bati.npz"); m = z["kind"] == 1; T, K = z["tri"][m].astype("f8"), z["fac"][m]; o = np.argsort(K, kind="stable"); T, K = T[o], K[o]; i = np.searchsorted(K, np.arange(len(F) + 1)); P_ = {}
    for j, f in enumerate(F):
        t = T[i[j]:i[j + 1]]; a, u, _, L = base(f); x = np.linspace(.01, .99, 33); h = np.full(33, -99.)
        for q in t:
            s = (q[:, :2] - a) @ u / L
            for p, k in ((0, 1), (1, 2), (2, 0)):
                if abs(s[k] - s[p]) > 1e-4: w = (x - s[p]) / (s[k] - s[p]); g = (w >= -.02) & (w <= 1.02); h[g] = np.maximum(h[g], q[p, 2] + (q[k, 2] - q[p, 2]) * np.clip(w[g], 0, 1))
        d = np.where(h > -50, f["z1"] - h, 0); P_[j] = (x, d) if d.max() > .35 else None
    return P_


def colore(s, c, uni):
    """Style s aux couleurs d'une photo du bâtiment : la teinte de son mur, telle quelle, et une matière qui ne la contredit pas ; uni : part de la photo qui a cette teinte."""
    c = np.clip(c, 32, 236); i = s["i"]; s = dict(s, mur=tuple(c), pierre=s["pierre"] and c.mean() > 110, allege=tuple(np.clip(c * (.9 if i % 2 else 1.06), 0, 240)), bas=tuple(c * .84), plein=uni > .4)
    if s["peau"] in ("brique", "bois") and c[0] - c[2] < 28: s["peau"] = "enduit"
    if s["genre"] in ("residence", "entrepot"): s["accent"] = tuple(np.clip(c * 1.1 + 6, 0, 240))
    if s["genre"] == "bureaux": s["variante"] = "bandeau" if s["variante"] == "rideau" and uni > .3 else "rideau" if uni < .17 else s["variante"]
    return s


# Les maisons peintes de Trentemoult : sept sur dix prennent une des teintes vues sur les photos de rue du village. Laquelle va sur quelle maison est supposé, sauf là où une photo la montre (colore).
TRENTEMOULT = (353050, 6687080, 353560, 6687480); PECHEURS = [(172, 194, 208), (182, 122, 90), (216, 176, 108), (218, 176, 160), (92, 122, 160), (162, 84, 70), (150, 174, 146), (228, 212, 174), (112, 164, 172), (226, 224, 216), (204, 150, 96), (124, 114, 98)]


RUE_AUSSI = {"v32", "v33", "c22", "v23", "v24", "v34", "v43"}                                         # l'île Feydeau et Commerce : des parcelles en lanière, dont la façade sur rue, étroite, passait pour un pignon aveugle


def cote_rue(F, B, O_):
    """Les murs de maison qui donnent sur une rue ou un quai : une rue à moins de 20 m droit devant, ou la Loire à moins de 35 m, sans bâtiment entre les deux. role_de leur met des fenêtres même quand la maison présente son petit côté.
    Réservé à Rezé, aux carrés faits après et à ceux de RUE_AUSSI ; les autres carrés de l'île et du centre, relus et livrés avant, gardent leurs façades."""
    from shapely.strtree import STRtree
    import facades_ile as di
    c = CADRES[nom]; Z = shapely.box(*c).buffer(120); G = []
    for q, g in autour(c, 130):
        p = shapely.Polygon(np.array(g[0])[:, :2])
        if p.intersects(Z): G.append(shapely.make_valid(p).buffer(-.3))
    R = [l for l in (shapely.LineString(np.array(f["geometry"]["coordinates"])[:, :2]) for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"] if not str(f["properties"]["position_par_rapport_au_sol"]).startswith("-") and f["properties"]["nature"] not in ("Type autoroutier", "Bretelle")) if l.intersects(Z)]; TG, TR = STRtree(G), STRtree(R); o = set(); E = []
    for n, q in CADRES.items():
        if n[0] in "rnsm" and shapely.box(*q).intersects(Z) and os.path.exists(f"{D}{n}/eau.json"): m = np.array([(q[0] + q[2]) / 2, (q[1] + q[3]) / 2]); E += [shapely.make_valid(shapely.Polygon(np.array(g[0]) + m, [np.array(h) + m for h in g[1:]])) for g in json.load(open(f"{D}{n}/eau.json"))["polygones"]]
    TE = STRtree(E)
    for j, f in enumerate(F):
        st = O_.get(f["bat"])
        if not st or st["genre"] not in ("maison", "ancien", "residence", "hlm") or f["libre"] < .4 and not di.a_fenetres(nom, f): continue
        if di.a_fenetres(nom, f): o.add((*f["a"], *f["b"], f["z0"])); continue
        if f["z0"] > f["sol"] + 2.5 and (nom not in RUE_AUSSI or base(f)[3] < 6.5 or f["z1"] - f["z0"] < 4.5 or f["libre"] < .6): continue      # une façade dont le bas est un auvent, une terrasse fermée ou une arcade : son mur commence plus haut
        a, e = np.array(f["a"]) + O[:2], np.array(f["b"]) + O[:2]; L = np.hypot(*(e - a))
        if L < 3 or f["z1"] - f["z0"] < 2.2: continue
        u = (e - a) / L; n = np.array([u[1], -u[0]])
        for t in (.5, .25, .75):
            p = a + (e - a) * t; ligne = shapely.LineString([p + n * .8, p + n * 20]); k = TR.query(ligne, "intersects")
            vue = shapely.LineString([p + n * .8, p + n * 35]); d = [shapely.Point(p).distance(ligne.intersection(R[i])) for i in k] + [shapely.Point(p).distance(vue.intersection(E[i])) for i in TE.query(vue, "intersects")]
            if not d: continue
            q = shapely.LineString([p + n * .8, p + n * max(1., min(d))])
            if not len(TG.query(q, "intersects")): o.add((*f["a"], *f["b"], f["z0"])); break
    return o


def styles(F, B):
    """Style de chaque bâtiment (facades_ile.style). Date manquante : un numéro BD TOPO de saisie récente (au-dessus de 304 000 000) vaut 2010, car
    82 à 90 % des bâtiments datés de l'île qui ont un tel numéro sont d'après 2000 ; sinon la date des voisins de même taille à moins de 70 m. Toit plat : moins de 45 % de sa surface en pente (au moins 0,59 pour
    neuf bâtiments sur dix d'avant 1945, 0 pour la moitié de ceux d'après 2000). La couleur vient ensuite d'une photo du bâtiment quand il y en a une (colore)."""
    import facades_ile as di
    z = np.load(S + "bati.npz"); t = z["tri"][z["kind"] == 0].astype("f8"); bb = z["bat"][z["kind"] == 0]; ar = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]) / 2; emp = np.bincount(bb, ar, len(B)); n_ = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])); pe = n_[:, 2] / np.maximum(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1), 1e-9); incl = np.bincount(bb, ar * ((pe < .97) & (pe > .42)), len(B)) / np.maximum(emp, .1); ce = np.stack([np.bincount(bb, ar * t[..., k].mean(1), len(B)) for k in (0, 1)], 1) / np.maximum(emp, .1)[:, None]; O_ = {}
    par = {}; [par.setdefault(f["bat"], []).append(f) for f in F]; mat = {q["cleabs"]: q["materiaux_des_murs"] or "" for q, _ in autour(b, 300)}; an = np.array([int(x["date"]) if (x["date"] or "").isdigit() else 0 for x in B]); ht = []
    for i, x in enumerate(B):
        q = par.get(i, []); bas = [f for f in q if f["z0"] < f["sol"] + 2.5 and f["libre"] > .25] or q
        if not bas: ht.append((0, 3)); continue
        zs = float(np.median([f["sol"] for f in bas])); o = sorted(bas, key=lambda f: f["z1"]); c = np.cumsum([base(f)[3] for f in o]); ht.append((zs, o[int(np.searchsorted(c, c[-1] * .5))]["z1"]))
    for i, x in enumerate(B):
        zs, zh = ht[i]; h = max(2.2, zh - zs); a = an[i]
        if not a and x["id"][8:].isdigit() and int(x["id"][8:]) > 304e6: a = 2010
        if not a: v = [an[k] for k in range(len(B)) if an[k] and np.hypot(*(ce[k] - ce[i])) < 70 and abs(np.log(max(ht[k][1] - ht[k][0], 1) / h)) < .35]; a = int(np.median(v)) if len(v) >= 2 else 0
        plat = incl[i] < .45; s = di.style(dict(x, usage=x["usage"] or "", etages=x["etages"] or 0), h, float(emp[i]), a, plat, zs, zh, di.STYLES.get(nom, {}).get("genres", {}).get(x["id"]), mat.get(x["id"], ""))
        x_, y_ = ce[i] + O
        if s["genre"] in ("maison", "ancien") and s["peau"] == "enduit" and TRENTEMOULT[0] < x_ < TRENTEMOULT[2] and TRENTEMOULT[1] < y_ < TRENTEMOULT[3] and s["i"] % 10 < 7: s["mur"] = PECHEURS[s["i"] // 10 % len(PECHEURS)]
        O_[i] = dict(s, emprise=float(emp[i]), centre=ce[i])
    if nom[0] in "rnsm" or nom in RUE_AUSSI:
        o = cote_rue(F, B, O_); g = {nom: di.STYLES.get(nom, {}).get("rue", [])}; o = set(o) | {(*f["a"], *f["b"], f["z0"]) for f in F if g[nom] and di.note_de(g, nom, f) is not None}      # et les murs qui avaient déjà des fenêtres : une façade retrouvée à côté ne les leur ôte pas
        for v in O_.values(): v["cote_rue"] = o
    return O_


def role_de(f, murs, st):                                           # « rue » : mur à fenêtres ; « pignon » : mur latéral ou mitoyen, aveugle ou presque
    _, u, _, L = base(f); g = st["genre"]
    if g in ("hangar", "commerce", "eglise", "nu"): return "rue" if L >= .6 * max(base(m)[3] for m in murs) else "pignon"
    if (*f["a"], *f["b"], f["z0"]) in st.get("cote_rue", ()): return "rue"
    if (f["z0"] > f["sol"] + 2.5 or f["libre"] < .55) and g not in ("bureaux", "recent"): return "pignon"
    if g not in ("maison", "ancien", "hlm", "residence", "entrepot", "annexe"): return "rue"
    d = {}
    for m in murs: a = round(np.degrees(np.arctan2(*base(m)[1])) / 10) * 10 % 180; d[a] = d.get(a, 0) + m["aire"] * (m["libre"] > .3)
    p = max(d, key=d.get); e = abs((np.degrees(np.arctan2(*u)) - p + 90) % 180 - 90); return "pignon" if e > 50 and L < (16 if g == "hlm" else 14) else "rue"


def matiere(o, n, c, rg):
    """n lignes de mur nu qui prolongent la photo o vers le bas : couleur et nervures de chaque colonne, grain recopié par petits carreaux pris entre les fenêtres."""
    l = o.shape[1]; q = o[-round(6 / RES):].astype("f4"); g = q.mean(-1); et = np.sqrt(np.maximum(nd.uniform_filter(g * g, 5) - nd.uniform_filter(g, 5) ** 2, 0)); d = np.abs(q - c).max(-1); seuil = max(24., np.percentile(d, 25)); m = nd.binary_erosion((d < seuil) & (et < max(9., np.percentile(et[d < seuil], 60))), iterations=1, border_value=1)
    if m.sum() < 60: m = d <= np.percentile(d, 30)
    flou = lambda x, s: nd.gaussian_filter1d(x, s, axis=0, mode="nearest"); w = m * np.linspace(.25, 1, len(q))[:, None]; sw = w.sum(0); col = (q * w[..., None]).sum(0) + c * .3; col /= (sw + .3)[:, None]; large = flou(col * (sw + .3)[:, None], 26) / flou((sw + .3)[:, None], 26); large = c + np.clip(large - c, -22, 22); plein = m.mean(0) > .35
    fin = q - nd.gaussian_filter(q, (5, 5, 0)); nerv = np.where(plein[:, None], (fin * m[..., None]).sum(0) / np.maximum(m.sum(0), 1)[:, None], 0); out = np.broadcast_to(large + np.clip(nerv, -25, 25), (n, l, 3)).copy(); r_ = (fin - nerv) * m[..., None]; r_ -= r_.sum((0, 1)) / max(m.sum(), 1)
    p = 12; f = np.minimum(np.minimum(np.arange(p) + 1, np.arange(p)[::-1] + 1) / 4, 1); f = (f[:, None] * f)[..., None]; S_ = nd.uniform_filter(m.astype("f4"), p)[p // 2:-p // 2, p // 2:-p // 2] if min(q.shape[:2]) > p + 2 else np.zeros((1, 1)); K = np.argwhere(S_ > min(.97, max(S_.max() - .03, .6))); v_ = nd.uniform_filter((r_ ** 2).sum(-1), p)[p // 2:-p // 2, p // 2:-p // 2] if S_.size > 1 else S_; v_ = v_[K[:, 0], K[:, 1]]; K = K[v_ <= np.percentile(v_, 65)] if len(K) > 40 else K        # les carreaux les plus unis : ni câble, ni bord de fenêtre
   
    if len(K) > 8:
        a, b_ = np.zeros((n + 2 * p, l + 2 * p, 3), "f4"), np.zeros((n + 2 * p, l + 2 * p, 1), "f4")
        for y in range(0, n + p, 8):
            for x in range(0, l + p, 8): u, v_ = K[rg.integers(len(K))]; t = r_[u:u + p, v_:v_ + p]; t = t[:, ::-1] if rg.random() < .5 else t; a[y:y + p, x:x + p] += t * f; b_[y:y + p, x:x + p] += f ** 2
        out += (a / np.sqrt(np.maximum(b_, .05)))[4:4 + n, 4:4 + l] * .9
    else: out += rg.normal(size=(n, l, 1)) * 2.5
    out *= 1 + .02 * nd.gaussian_filter(rg.normal(size=(n, l)), (10, 16))[..., None] * 40; return np.clip(out, 0, 255)


def baies_du_bas(o, c):                                            # fenêtres du dernier étage photographié : [début, fin] en mètres, et la part de ce mur qui n'est pas du mur
    q = nd.gaussian_filter(o[-round(3 / RES):].astype("f4"), (1, 1, 0)); d = np.abs(q - c).max(-1); sombre = c.mean() - q.mean(-1); autre = (d > 27) & (np.abs(sombre) > 20) | (d > 50); p = nd.uniform_filter1d(autre.mean(0), 5); n_, k = nd.label(p > .24); B = [((s.start) * RES, s.stop * RES) for s, in nd.find_objects(n_)]
    B = [b for b in B if .55 < b[1] - b[0] < 7]; return B, float(autre.mean())


def etage_repete(o):                                               # hauteur d'étage qui se répète en bas de la photo, en pixels ; 0 si rien ne se répète
    s = nd.gaussian_filter1d(np.stack([x.mean((1, 2)) for x in np.array_split(o.astype("f4"), min(24, o.shape[1]), 1)], 1), 2, axis=0); a, b_ = round(2.5 / RES), round(3.7 / RES); w = a
    if len(o) < b_ + w: return 0
    e = np.array([np.abs(s[-w:] - s[-w - k:-k]).mean() for k in range(a, b_ + 1)]); r = np.array([np.abs(s[-w:] - s[-w - k:-k]).mean() for k in range(8, min(len(o) - w, b_) + 1)]); return a + int(e.argmin()) if e.min() < .74 * np.median(r) and e.argmin() not in (0, len(e) - 1) else 0


def pied_net(a):
    """Le bas d'une façade photographiée, caché par des voitures, des arbres ou une enseigne : redessiné sous la photo, dans la matière du mur. Quand il manque plus d'un niveau,
    les étages reprennent le dernier étage photographié ; le rez-de-chaussée suit l'usage et la longueur du mur (facades_ile.rez)."""
    import facades_ile as di
    j, f, st, hb = a; rg = np.random.default_rng(j); o = np.asarray(Image.open(f"{TRAV}h/{j}.png").convert("RGB")); n = round((f["z1"] - f["z0"]) / RES) - len(o)
    if n < 2: return j
    dessous = max(0, f["sol"] - f["z0"]); L = base(f)[3]; c = teinte(o[-round(5 / RES):]); c0 = teinte_haut(o)[0]; c = c0 if c[2] - c[0] - c0[2] + c0[0] > 25 else c; q = o[-round(5 / RES):].reshape(-1, 3).astype("f4"); t = np.abs(q - c).max(1) < 30; c = np.median(q[t], 0) if t.sum() > 200 else c; B, part = baies_du_bas(o, c); aveugle = part < .07 or not B and part < .16
    h = n * RES - dessous; e = etage_repete(o); k = 0; he = e or round(2.85 / RES)
    while h - (k + 1) * he * RES > 2.55 and h - k * he * RES > 4.75: k += 1
    m = matiere(o, n, c, rg); y0 = k * he
    if k and e: m[:y0] = np.concatenate([o[-e:]] * k).astype("f4")
    T = di.Toile(L, (n - y0) * RES, tuple(c), rg); T.a = np.stack([np.asarray(Image.fromarray(m[y0:, :, i].astype("f4")).resize((T.w, T.h), Image.BICUBIC)) for i in range(3)], -1)
    if k and not e:                                                # étages sans modèle sûr : le mur et des fenêtres au droit de celles du dessus
        E_ = di.Toile(L, y0 * RES, tuple(c), rg); E_.a = np.stack([np.asarray(Image.fromarray(m[:y0, :, i].astype("f4")).resize((E_.w, E_.h), Image.BICUBIC)) for i in range(3)], -1)
        if not aveugle:
            for i in range(k): y = (i + 1) * he * RES; [di.fenetre(E_, u, y - 2.3, v, y - .85, np.array(st["men"]), max(1, round((v - u) / .8)), 0, .3, c * 1.08, c, marge=.1) for u, v in B if v - u < 5]
        m[:y0] = np.asarray(Image.fromarray(E_.fini()[0]).resize((o.shape[1], y0), Image.BOX))
    g = di.genre_pied(st, L, f["z1"] - f["sol"], aveugle); di.rez(T, dict(st, mur=tuple(c)), f, g, B, h - y0 * RES); d = np.asarray(Image.fromarray(T.fini()[0]).resize((o.shape[1], n - y0), Image.BOX)); Image.fromarray(np.concatenate([o, m[:y0].astype("u1"), d])).save(f"{TRAV}h/{j}.png"); return j


def dessinee(a):
    import facades_ile as di
    j, f, st, role, haut = a; L = base(f)[3]; o, n = di.dessine(f, L, st, role, haut, j); Image.fromarray(o).save(f"{TRAV}h/{j}.png"); Image.fromarray(n).save(f"{TRAV}h/{j}_n.png"); return j, None


def habille_ile():
    os.makedirs(TRAV + "h", exist_ok=True); F = json.load(open(S + "facades.json")); B = json.load(open(S + "batiments.json")); R = json.load(open(TRAV + "fusion.json")); import facades_ile as di; V = [j for j in visibles(F) if not di.prete(nom, F[j])]; X = expositions(R) if any(R.values()) else {}; tour = mp.get_context("fork").Pool
    with tour(PROCS) as pool: E = dict(pool.imap_unordered(examen, [(j, F[int(j)]) for j, r in R.items() if r], chunksize=4))
    json.dump(E, open(TRAV + "examen.json", "w")); ok = {int(j): r for j, r in R.items() if juste(r, E.get(j), F[int(j)])}
    import facades_ile as di
    for j in ok:                                                   # enseigne coupée, tramway, voitures : on coupe la photo plus haut
        if di.texte(nom, F[j]): E[str(j)].update(coupe=True, etage=round(di.texte(nom, F[j]) + F[j]["sol"] - F[j]["z0"], 2))
    with tour(PROCS) as pool: part = dict(pool.imap_unordered(reelle, [(j, F[j], X[r["vues"][r["ref"]]], E[str(j)]["coupe"] and E[str(j)]["etage"]) for j, r in ok.items()], chunksize=4))
    tout = part; part = {j: p for j, p in part.items() if p > .45 and not (p < .56 and ok[j]["net"] < .33) and not di.refuse(nom, F[j])}; coul = {}; murs = {}; [murs.setdefault(f["bat"], []).append(f) for f in F]
    for j in (j for j in tout if tout[j] > .3): coul.setdefault(F[j]["bat"], []).append((j in part, j, *(teinte_haut if j in part else teinte_sure)(np.asarray(Image.open(f"{TRAV}h/{j}.png")))))
    st = styles(F, B); mil = lambda f: (np.array(f["a"]) + f["b"]) / 2
    def teint(j):                                                  # le style d'un mur, à la couleur de la photo la plus proche du même bâtiment ; une photo écartée ne compte qu'à défaut d'une autre
        q = coul.get(F[j]["bat"]); s = st[F[j]["bat"]]
        if not q: return s, None
        g = max(x[0] for x in q); x = min((x for x in q if x[0] == g), key=lambda x: np.hypot(*(mil(F[x[1]]) - mil(F[j]))) - .3 * base(F[x[1]])[3]); return colore(s, *x[2:]), x[1]
    with tour(PROCS) as pool: list(pool.imap_unordered(pied_net, [(j, F[j], teint(j)[0], E[str(j)]["etage"]) for j in part if E[str(j)]["coupe"]], chunksize=4))
    H = lambda f: f["z1"] - max(f["z0"], f["sol"]); don = [j for j in part if modele(ok[j], E[str(j)], F[j]) and di.texte(nom, F[j]) is None and H(F[j]) > 5 and base(F[j])[3] > 7]; role = {j: role_de(F[j], murs[F[j]["bat"]], st[F[j]["bat"]]) for j in V}; pr = profils(F); voisin = {}; usage_ = {}
    for i, s in st.items():                                        # un bâtiment sans photo peut reprendre la façade d'un voisin du même genre et de même hauteur ; deux emprunts au plus par façade
        if any(F[d]["bat"] == i for d in don) or s["genre"] not in ("recent", "ancien", "maison", "bureaux", "hlm", "residence") or s["i"] % 100 >= 40: continue
        c = [d for d in don if st[F[d]["bat"]]["genre"] == s["genre"] and usage_.get(d, 0) < 2 and np.hypot(*(st[F[d]["bat"]]["centre"] - s["centre"])) < 160 and abs(np.log((st[F[d]["bat"]]["he"] * st[F[d]["bat"]]["n"]) / (s["he"] * s["n"]))) < .25]
        if c: voisin[i] = min(c, key=lambda d: usage_.get(d, 0)); usage_[voisin[i]] = usage_.get(voisin[i], 0) + 1
    T, D_, comme, genre = [], [], {}, {}; vus = {}
    for j in sorted((j for j in V if j not in part), key=lambda j: -F[j]["aire"]):
        f = F[j]; L = base(f)[3]; h = f["z1"] - f["z0"]; s, vue = teint(j); s, seul = di.habit(nom, f, B[f["bat"]]["id"], s); role[j] = "rue" if seul else role[j]; haut = f["z0"] > f["sol"] + 2.5; petit = h < 2.6 or L < 1.4 or haut and h < 3.4; pro = [d for d in don if F[d]["bat"] == f["bat"]]; o = sorted(pro, key=lambda d: abs(np.log(H(F[d]) / max(H(f), 2.5))) + .3 * abs(np.log(base(F[d])[3] / L)))[:2] or ([voisin[f["bat"]]] if f["bat"] in voisin else [])
        g = "nu" if petit or di.aveugle(nom, f) else "photo" if o and role[j] == "rue" and L > 4 and h > 6 and pr[j] is None else s["genre"]
        cle = (f["bat"], vue, g, role[j], round(L / (.5 if g != "nu" else 1.5)), round(h / (.3 if g != "nu" else .8)), round((f["z0"] - f["sol"]) / .5)) if g != "photo" and pr[j] is None and not seul else j      # murs jumeaux d'un bâtiment : une seule image
        genre[j] = g
        if cle in vus: comme[j] = vus[cle]; continue
        vus[cle] = j
        if g == "photo": T.append((j, f, [(d, F[d], F[d]["bat"] == f["bat"]) for d in o], np.array(s["mur"]), "photo"))
        else: D_.append((j, f, dict(s, genre=g), role[j], pr[j]))
    with tour(PROCS) as pool: src = dict(pool.imap_unordered(composee, T, chunksize=4)); fait = list(pool.imap_unordered(dessinee, D_, chunksize=8))
    if len(fait) < len(D_): raise SystemExit(f"{len(D_) - len(fait)} façades non dessinées")
    pres = {int(j) for j in json.load(open(TRAV + "choix.json"))}; I = {str(j): dict(reel=round(part[j], 2), genre="photo") if j in part else dict(reel=0, genre={"photo": "composee", "nu": "nu"}.get(genre[j], "dessin"), dessin=genre[j], source=src.get(j), **({"comme": comme[j]} if j in comme else {})) for j in V}
    for j in V: I[str(j)]["rue"] = j in pres or F[j]["bat"] in {F[k]["bat"] for k in part}
    json.dump(I, open(TRAV + "habille.json", "w")); A_ = sum(F[j]["aire"] for j in V); de = lambda q: round(100 * sum(F[j]["aire"] for j in V if j in genre and q(genre[j])) / A_)
    print(len(R), "façades fondues,", len(part), "photos gardées,", len(don), "modèles ·", len(V), "façades visibles,", round(A_), "m² · vraie photo : %.1f %% de la surface" % (100 * sum(F[j]["aire"] * part[j] for j in part) / A_), "· composées", de(lambda g: g == "photo"), "% · dessinées", de(lambda g: g not in ("photo", "nu")), "% · murs nus", de(lambda g: g == "nu"), "% ·", {k: sum(s["genre"] == k for s in st.values()) for k in sorted({s["genre"] for s in st.values()})}, round(time.time() - T0), "s")


def modele(r, e, f): return e["vu"] > .8 and e["aplomb"] > .68 and e["biais"] <= 1.5 and r["n"] > 1 and np.mean(sorted(r["pic"])[-3:]) > .3 and r["accord"] < 26 and r["net"] > .1 


# ---------- étape 6 : l'atlas ----------
def atlas():
    F = json.load(open(S + "facades.json")); I = json.load(open(TRAV + "habille.json")); G = 4; P = 4096; ECH = {"photo": 1, "composee": 1.35, "hangar": 1.6, "halle": 1.6, "nu": 2.4, "dessin": 1.05}
    def range_(k):                                                 # étagères : les plus hautes d'abord
        T = []
        for j, r in I.items():
            if "comme" in r: continue
            f = F[int(j)]; h, l = f["z1"] - f["z0"], base(f)[3]; p = max(k * ECH[r["genre"]] * (1.4 if not r["rue"] else 1), .05 if r["genre"] == "dessin" else RES) if ILE else k * ECH[r["genre"]]; T.append((max(4, min(P - 2 * G, round(h / p))), max(4, min(P - 2 * G, round(l / p))), int(j)))
        T.sort(reverse=True); E, o = [], {}; pages = [0]
        for h, l, j in T:
            for e in E:
                if e[3] + l + 2 * G <= P and e[2] >= h + 2 * G: break
            else:
                g = next((g for g, y in enumerate(pages) if y + h + 2 * G <= P), None)
                if g is None: pages.append(0); g = len(pages) - 1
                e = [g, pages[g], h + 2 * G, 0]; pages[g] += h + 2 * G; E.append(e)
            o[j] = (e[0], e[3] + G, e[1] + G, l, h); e[3] += l + 2 * G
        return len(pages), o
    k = RES
    if ILE:                                                        # deux pages ; trois si deux demandaient plus de 9,5 cm par pixel pour une photo
        k = .09 if nom in LEGERS else .05
        while range_(k)[0] > 2 and k < .095: k += .0025
        if range_(k)[0] > 2: k = RES
        while range_(k)[0] > 3: k += .0025
    while range_(k)[0] > 4: k += .0025
    n, o = range_(k); rg = np.random.default_rng(7); A = [np.zeros((P, P, 3), "u1") for _ in range(n)]; N_ = [np.zeros((P // 2, P // 2), "u1") for _ in range(n)]; J = [None] * len(F)
    for j, (p, x, y, l, h) in o.items():
        q = Image.open(f"{TRAV}h/{j}.png").convert("RGB"); a = np.asarray(q); m = np.asarray(q.resize((l, h), Image.LANCZOS)); A[p][y - G:y + h + G, x - G:x + l + G] = np.pad(m, ((G, G), (G, G), (0, 0)), "edge"); g = I[str(j)]["genre"]
        if g != "nu": u = Image.fromarray(np.asarray(Image.open(f"{TRAV}h/{j}_n.png")) if g == "dessin" else nuit(a, rg)).resize((max(1, l // 2), max(1, h // 2)), Image.BILINEAR); N_[p][y // 2:y // 2 + u.height, x // 2:x // 2 + u.width] = np.asarray(u)
        J[j] = dict(p=p, x=x, y=y, l=l, h=h, reel=I[str(j)]["reel"])
    for j, r in I.items():
        if "comme" in r: J[int(j)] = dict(J[r["comme"]])
    for i in range(n): u = max(y + h + G for p, x, y, l, h in o.values() if p == i); u = min(P, -(-u // 16) * 16); Image.fromarray(A[i][:u]).save(f"{SORTIE}facades_{i}.jpg", quality=86); Image.fromarray(N_[i][:u // 2]).save(f"{SORTIE}facades_nuit_{i}.jpg", quality=80); print("page", i, "4096 x", u, round(os.path.getsize(f"{SORTIE}facades_{i}.jpg") / 1e6, 1), "Mo")
    for i in range(n, 5):                                          # pages d'un passage précédent, devenues inutiles
        for q in ("facades", "facades_nuit"):
            if ILE and os.path.exists(f"{SORTIE}{q}_{i}.jpg"): os.remove(f"{SORTIE}{q}_{i}.jpg")
    json.dump(J, open(SORTIE + "atlas.json", "w")); print("pas des façades photographiées : %.1f cm" % (k * 100), "·", sum(x is not None for x in J), "façades sur", len(F))


if __name__ == "__main__":
    etape = sys.argv[2]
    {"liste": liste, "poses": poses, "choix": choix, "photos": photos, "fusion": fusion, "habille": habille, "atlas": atlas}[etape]()
