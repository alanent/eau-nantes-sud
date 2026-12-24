"""Les grands ponts de la métropole hors de la maquette détaillée : Cheviré, Bellevue, Thouaré et Mauves sur la Loire, la Beaujoire, la Jonelière et l'A11 sur l'Erdre, cinq ponts sur la Sèvre.
    .venv/bin/python -I cartes/jumeau/ponts_metropole.py            → app/site/jumeau/tuiles/metropole/ponts.bin et ponts.json, lus par metropole_ponts.js
Repère « île » : mètres depuis (354500, 6688350), x est, y nord, z altitude IGN69. Aucun téléchargement : tout est déjà dans data/.
Mesuré : le tracé (BD TOPO, data/jumeau/brut/ponts.geojson et voie_ferree.geojson) ; l'altitude et la largeur du tablier (LiDAR HD de l'IGN, surface à 2 m, data/mns/ ; à Mauves, hors de ces relevés, les altitudes
de la BD TOPO, à 1,5 m près) ; le sol (data/nm/mnt_2m.npy) ; les bouts de chaque pont, là où le tablier quitte le sol.
Publié : la portée et la hauteur du caisson de Cheviré, les travées de Thouaré, de Mauves et du pont de l'Erdre (Cerema, DIR Ouest, Structurae, Inventaire du patrimoine, Département de Loire-Atlantique). Cheviré : les 21 piles sont calées sur les ombres de neuf d'entre elles, sur la photo aérienne à 2 m
(data/nm/ortho_loire_2m.jpg), et sur le compte publié (9 piles au nord, 12 au sud) ; la longueur est imposée, 1 562 m, celle du Cerema ; la BD TOPO compte 1 673 et 1 683 m, avec l'ouvrage du bout sud, dessiné après la culée. La dernière pile sort à 8,8 m de haut pour 8,69 m publiés.
Supposé : la place des autres piles, l'épaisseur et la forme des tabliers quand rien ne les donne, la section des piles, les garde-corps, les teintes (sauf le bleu de Thouaré et de Mauves, décrit par le Département). Chaque fiche le dit.
ponts.bin (gzip) : uint32 taille, JSON {lots: [{pont, fin, o, pas, n, nt}]}, puis pour chaque lot, en colonnes : n int16 x, y, z (écart au sommet précédent, en « pas » depuis o), 3 nt uint16 (écart entre indices), nt uint8 (teinte, dans la palette de ponts.json).
« fin » : ce qui ne se voit que de près (garde-corps, marques au sol, treillis secondaires) ; la page le masque de loin."""
import gzip, json, os, struct
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

O = np.array([354500., 6688350.]); SORTIE = "app/site/jumeau/tuiles/metropole/"; B = "data/jumeau/brut/"
MNT = (np.load("data/nm/mnt_2m.npy", mmap_mode="r"), 328000, 6705000); MNS = {"grand": (np.load("data/mns/grand.npy", mmap_mode="r"), 341000, 6694600), "erdre": (np.load("data/mns/erdre_nord.npy", mmap_mode="r"), 351200, 6705000)}
LIGNES = {f["properties"]["cleabs"][-9:]: np.array(f["geometry"]["coordinates"], float) - [*O, 0] for n in ("ponts", "voie_ferree") for f in json.load(open(f"{B}{n}.geojson"))["features"]}
TEINTES = {"beton": (178, 175, 166), "clair": (196, 193, 184), "dessous": (150, 147, 139), "pile": (170, 167, 158), "enrobe": (92, 93, 95), "bande": (112, 112, 112), "ligne": (232, 232, 226), "acier": (128, 142, 152), "bleu": (98, 122, 142), "bleu2": (86, 107, 124), "garde": (150, 155, 158), "pierre": (156, 149, 134), "ballast": (128, 121, 112), "rail": (88, 78, 72), "piste": (142, 128, 116), "remblai": (128, 130, 112)}
NT = list(TEINTES)


# ---------------------------------------------------------------- lire
def lit(g, p):                                                       # une grille de l'IGN à 2 m, aux points p
    a, ox, oy = g; i, j = (p[..., 0] + O[0] - ox) / 2 - .5, (oy - p[..., 1] - O[1]) / 2 - .5; i0, j0 = int(i.min()) - 2, int(j.min()) - 2
    return ndi.map_coordinates(np.array(a[j0:int(j.max()) + 3, i0:int(i.max()) + 3]), [j - j0, i - i0], order=1, mode="nearest")


def pas1(p, pas=1.):                                                 # une ligne, un point par mètre
    p = p[np.r_[True, np.hypot(*np.diff(p[:, :2], axis=0).T) > .05]]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; s = np.linspace(0, d[-1], round(d[-1] / pas) + 1); return np.stack([np.interp(s, d, p[:, k]) for k in range(p.shape[1])], 1)


def chaine(ids):                                                     # des tronçons de la BD TOPO mis bout à bout, dans le sens du premier
    c = LIGNES[ids[0]]
    for i in ids[1:]:
        a = LIGNES[i]; k = int(np.argmin([np.hypot(*(x[:2] - y[:2])) for x, y in ((c[-1], a[0]), (c[-1], a[-1]), (c[0], a[0]), (c[0], a[-1]))])); c = np.concatenate([[c, a], [c, a[::-1]], [a[::-1], c], [a, c]][k])
    return c


def suite(c, l=150):                                                # la même route au-delà du dernier point : le tronçon d'autoroute posé au sol qui part de là
    for f in json.load(open(B + "routes.geojson"))["features"]:
        if f["properties"]["nature"] != "Type autoroutier" or f["properties"]["position_par_rapport_au_sol"] != "0": continue
        q = np.array([x[:2] for x in f["geometry"]["coordinates"]], float) - O; q = q if np.hypot(*(q[0] - c[-1, :2])) < 1 else q[::-1]
        if np.hypot(*(q[0] - c[-1, :2])) < 1: q = pas1(q)[1:l]; return np.concatenate([c, np.c_[q, np.zeros((len(q), c.shape[1] - 2))]])
    return c


def decale(p, c): return p[:, :2] + repere(p, 20)[1] * c               # une ligne parallèle, c mètres à gauche


def repere(p, l=10):                                                 # tangente et normale (vers la gauche) en chaque point
    t = ndi.gaussian_filter1d(np.gradient(p[:, :2], axis=0), l, axis=0, mode="nearest"); t /= np.hypot(*t.T)[:, None]; return t, np.stack([-t[:, 1], t[:, 0]], 1)


def droit(p, a, b): u, w = p[0] - p[8], p[-1] - p[-9]; return np.concatenate([p[0] + u / np.hypot(*u[:2]) * np.arange(a, 0, -1)[:, None], p, p[-1] + w / np.hypot(*w[:2]) * np.arange(1, b + 1)[:, None]])      # prolongée tout droit de a et b mètres


class Tablier:
    """Un tablier : axe au mètre, bords (gauche > 0 > droite, en mètres depuis l'axe), altitude z du LiDAR, sol, et [a, b], l'étendue du pont : là où il quitte le sol."""
    def __init__(s, axe, droite, gauche, relief, avant=60, apres=60, z=None, arbres=0):
        s.p = droit(axe[:, :2], avant, apres); s.d, s.g = droite, gauche; s.t, s.n = repere(s.p); v = np.linspace(droite + 1.2, gauche - 1.2, 9); q = s.p[:, None] + s.n[:, None] * v[None, :, None]
        s.sol = ndi.grey_opening(np.percentile(lit(MNT, q), 25, axis=1), 45, mode="nearest")      # sans les fausses buttes : à Bellevue, un bout de tablier est resté dans le relief, au milieu de la Loire
        s.moy = np.median(lit(MNT, q), 1)
        if z is None: h = np.percentile(lit(MNS[relief], q), 35, axis=1); z = ndi.gaussian_filter1d(ndi.percentile_filter(ndi.median_filter(h, 25, mode="nearest"), 40, 15, mode="nearest"), 9, mode="nearest")      # ni camions ni arbres
        else: z = np.r_[np.full(avant, np.nan), z, np.full(apres, np.nan)]; m = np.isfinite(z); r = np.median(lit(MNT, q), 1); z[~m] = r[~m]; z = np.where(m & (z - r < .3), np.maximum(z, r), z); z = ndi.gaussian_filter1d(z, 6, mode="nearest")
        if arbres:                                 # des arbres couvrent le tablier : une courbe de ce degré, ajustée par le bas sur la longueur du pont ; au-delà, le sol
            i = np.arange(avant, len(h) - apres); u = np.linspace(-1, 1, len(i)); k = np.ones(len(i), bool)
            for _ in range(12): c = np.polyfit(u[k], h[i][k], arbres); e = h[i] - np.polyval(c, u); k = (e < .25) & (e > -.6)
            z = np.median(lit(MNT, q), 1); z[i] = np.polyval(c, u); z = ndi.gaussian_filter1d(z, 3, mode="nearest"); print(f"   courbe ajustée sur {k.mean():.0%} des points, écart médian {np.median(np.abs(e[k])):.2f} m")
        s.z = z; h = z - s.sol > 1.5; l, _ = ndi.label(h); k = np.bincount(l.ravel()); k[0] = 0; i = np.flatnonzero(l == k.argmax()); s.a, s.b = int(i[0]), int(i[-1])

    def en(s, x):                                                    # point, tangente, normale et altitude à x mètres
        i = np.arange(len(s.p)); f = lambda a: np.stack([np.interp(x, i, a[:, k]) for k in (0, 1)], -1); t = f(s.t); return f(s.p), t, np.stack([-t[..., 1], t[..., 0]], -1), np.interp(x, i, s.z), np.interp(x, i, s.sol)


# ---------------------------------------------------------------- dessiner : des triangles et leur teinte
class Tas:
    def __init__(s): s.T = {0: [], 1: []}
    def tri(s, t, c, fin=0): t = np.asarray(t, float).reshape(-1, 3, 3); s.T[fin].append((t, np.full(len(t), NT.index(c), "u1") if isinstance(c, str) else np.asarray(c, "u1")))
    def quad(s, a, b, c, d, teinte, fin=0): s.tri(np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)]), teinte, fin)

    def loft(s, P, teintes, fin=0, ferme=True):                      # P (stations, points, 3) ; une teinte par côté du profil
        k = P.shape[1]
        for j in range(k if ferme else k - 1): s.quad(P[:-1, j], P[1:, j], P[1:, (j + 1) % k], P[:-1, (j + 1) % k], teintes[j % len(teintes)], fin)
        if ferme:
            for e in (0, -1): m = P[e].mean(0); s.tri(np.stack([np.stack([m, P[e, j], P[e, (j + 1) % k]]) for j in range(k)]), "dessous", fin)

    def boite(s, c, t, a, b, z0, z1, teinte, fin=0, dessus=True, a2=None, b2=None):      # un fût rectangulaire : a le long du pont, b en travers
        n = np.array([-t[1], t[0]]); a2, b2 = a2 or a, b2 or b; A, H = ([np.r_[c + t * x * u / 2 + n * y * w / 2, z] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for u, w, z in ((a, b, z0), (a2, b2, z1)))
        for i in range(4): s.quad(A[i], A[(i + 1) % 4], H[(i + 1) % 4], H[i], teinte, fin)
        if dessus: s.quad(*H, teinte, fin)

    def barre(s, a, b, l, h, teinte, fin=0):                         # une pièce droite de a à b (tableaux), l de large, h de haut
        a, b = np.atleast_2d(a), np.atleast_2d(b); t = b - a; t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t, [0, 0, 1.]); m = np.linalg.norm(u, axis=1, keepdims=True); u = np.where(m > .05, u / np.maximum(m, 1e-9), [1., 0, 0]); w = np.cross(u, t); u = u * l / 2; w = w * h / 2; C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4): (x, y), (X, Y) = C[i], C[(i + 1) % 4]; s.quad(a + u * x + w * y, b + u * x + w * y, b + u * X + w * Y, a + u * X + w * Y, teinte, fin)


def ruban(W, a, b, h, teinte, fin=0): u = np.array([0, 0, h / 2]); W.quad(a - u, b - u, b + u, a + u, teinte, fin)      # une pièce vue de côté : une seule face


def pt(q, n, z, v, dz=0.): return np.concatenate([q + n * np.broadcast_to(v, len(q))[:, None], (z + dz)[:, None]], 1)


def bandes(T, voies, larg=3.5):                                      # le dessus : bordures, bandes d'arrêt, lignes blanches et chaussées ; rend [(v, teinte à partir de v)...] et les v des lignes tiretées
    b, tirets = [(T.d, "beton")], []
    for c, n in voies: l = n * larg / 2; b += [(c - l - .22, "ligne"), (c - l, "enrobe"), (c + l, "ligne"), (c + l + .22, "bande")]; tirets += [c - l + larg * k for k in range(1, n)]
    b.insert(1, (T.d + .45, "bande")); b.append((T.g - .45, "beton")); return b, tirets


def etages(a, b, pas, plus=()): return np.unique(np.round(np.r_[np.linspace(a, b, max(2, int(np.ceil((b - a) / pas)) + 1)), [x for x in plus if a <= x <= b]], 2))


def dessus(W, T, a, b, haut, tirets, pas):                           # les marques et les garde-corps, visibles de près
    q, t, n, z, _ = T.en(etages(a, b, pas))
    for v in (T.d + .12, T.g - .12):
        for h, e in ((1.05, .12), (.6, .08)): W.quad(pt(q[:-1], n[:-1], z[:-1], v, h - e), pt(q[1:], n[1:], z[1:], v, h - e), pt(q[1:], n[1:], z[1:], v, h), pt(q[:-1], n[:-1], z[:-1], v, h), "garde", 1)
        Q, t2, N, Z, _ = T.en(np.arange(a + 1, b, 3.4)); d = np.c_[t2 * .06, np.zeros(len(t2))]; u, w = pt(Q, N, Z, v), pt(Q, N, Z, v, 1.); W.quad(u - d, u + d, w + d, w - d, "garde", 1)
    for v in tirets:
        x = np.arange(a + 2, b - 4, 13.); (q0, _, n0, z0, _), (q1, _, n1, z1, _) = T.en(x), T.en(x + 3); W.quad(*(pt(q, n, z, v + e, .05) for q, n, z, e in ((q0, n0, z0, -.09), (q1, n1, z1, -.09), (q1, n1, z1, .09), (q0, n0, z0, .09))), "ligne", 1)
    if haut:                                                         # la glissière du milieu
        for h in (.75, .45): W.quad(*(pt(q[i], n[i], z[i], haut[0], y) for i, y in ((slice(None, -1), h - .3), (slice(1, None), h - .3), (slice(1, None), h), (slice(None, -1), h))), "garde", 1)


def profil(W, T, x, haut, epais, caisson=None, teinte="dessous", bord=.35, cote="beton"):
    """Le tablier sur les stations x : « epais » mètres de haut en chaque station ; caisson = (demi-largeur en haut, en bas) des âmes, ou None pour une dalle pleine."""
    q, t, n, z, _ = T.en(x); e = np.broadcast_to(epais, len(x)); m = (T.d + T.g) / 2; P, C = [], []
    for v, c in haut: P.append(pt(q, n, z, v)); C.append(c)
    P.append(pt(q, n, z, T.g)); C.append(cote)
    if caisson: h, b = caisson; e2 = np.minimum(e * .3, .95); P += [pt(q, n, z, T.g, -bord), pt(q, n, z, m + h, -e2), pt(q, n, z, m + b, -e), pt(q, n, z, m - b, -e), pt(q, n, z, m - h, -e2), pt(q, n, z, T.d, -bord)]; C += [teinte, teinte, teinte, teinte, teinte, cote]
    else: P += [pt(q, n, z, T.g, -e), pt(q, n, z, T.d, -e)]; C += [teinte, cote]
    W.loft(np.stack(P, 1), C)


def bipoutre(W, T, x, haut, epais, ecart):                           # dalle de béton sur deux poutres d'acier
    profil(W, T, x, haut, .32); q, t, n, z, _ = T.en(x); e = np.broadcast_to(epais, len(x)); m = (T.d + T.g) / 2
    for v in (m - ecart / 2, m + ecart / 2): W.loft(np.stack([pt(q, n, z, v - .3, -.32), pt(q, n, z, v + .3, -.32), pt(q, n, z, v + .3, -e), pt(q, n, z, v - .3, -e)], 1), ["acier"])


def plein(W, T, a, b, haut):                                         # le remblai entre deux murs, du tablier jusqu'à 4 m sous le sol du relevé (celui de la page est plus grossier)
    if b - a < .5: return
    x = etages(a, b, 8); q, t, n, z, _ = T.en(x); s = [np.minimum(lit(MNT, q + n * v), z) - 4 for v in (T.g, T.d)]; P = [pt(q, n, z, v) for v, _ in haut] + [pt(q, n, z, T.g), pt(q, n, s[0], T.g), pt(q, n, s[1], T.d)]; W.loft(np.stack(P, 1), [c for _, c in haut] + ["beton", "dessous", "beton"])


def page():                                                          # le sol de la maquette détaillée, au pas de 8 m : dans son emprise, plus grossier que le relevé
    if not PAGE: I = json.load(open("app/site/jumeau/tuiles/ile/ile.json"))["relief"]; PAGE.update(I, a=np.frombuffer(gzip.open("app/site/jumeau/tuiles/ile/relief.bin").read(), "u1").reshape(I["h"], I["l"]) * I["dz"] + I["z"])
    return PAGE
PAGE = {}


def bouts(W, T, a, b, haut, l=75):
    """Au-delà des culées, tant que le relief ne rejoint pas la chaussée. Dans l'emprise détaillée, le talus de la route manque au sol de la page, plus grossier : une rampe de l mètres, supposée, y ramène alors la chaussée."""
    A, B = a, b
    for x0, pas in ((a, -1), (b, 1)):
        if x0 is None: continue
        g = page(); x = np.arange(x0, x0 + pas * (l + 1), pas); q = T.en(np.clip(x, 0, len(T.p) - 1))[0]; i, j = (q[:, 0] - g["x0"]) / g["pas"] - .5, (-q[:, 1] - g["z0"]) / g["pas"] - .5
        if 0 <= x[-1] < len(T.p) and i.min() > 1 and j.min() > 1 and i.max() < g["l"] - 2 and j.max() < g["h"] - 2:
            sol = ndi.map_coordinates(g["a"], [j, i], order=1); k = np.round(x).astype(int)
            if np.median(T.z[k][8:30] - sol[8:30]) > 1: u = np.linspace(0, 1, l + 1); u = u * u * (3 - 2 * u); T.z[k] = T.z[k] * (1 - u) + (sol[-9:].max() + .05) * u; plein(W, T, min(x0, x[-1]), max(x0, x[-1]), haut); A, B = min(A, x[-1]), max(B, x[-1]); T.marche = (A, B); T.rampe = 1; print(f"   rampe de {l} m, {T.z[k[0]]:.1f} à {T.z[k[-1]]:.1f} m"); continue
        x = x0
        while 0 < x + pas * 2 < len(T.p) - 1 and T.z[int(x)] - T.moy[int(x)] > .25: x += pas * 2
        x = np.clip(x + pas * 2, 0, len(T.p) - 1); plein(W, T, min(x0, x), max(x0, x), haut)


def culee(W, T, x, sens, e):                                          # le mur où s'appuie le tablier
    q, t, n, z, s = (np.squeeze(v) for v in T.en(np.array([x + sens * 1.2]))); m = q + n * (T.d + T.g) / 2; W.boite(m, t, 2.4, T.g - T.d - .3, min(s, z) - 1.5, z - .05 - .32, "pile")


def pile(W, T, x, e, a, b, tete=None, v=None, teinte="pile", fond=0):  # un fût, du dessous du tablier (e plus bas que la chaussée) jusque sous le sol
    q, t, n, z, s = (np.squeeze(u) for u in T.en(np.array([x]))); c = q + n * ((T.d + T.g) / 2 if v is None else v); W.boite(c, t, a, b, s - (7 if s < 5 else 2), z - e, teinte, 0, False)
    if tete: W.boite(c, t, a, b, z - e - 1.6, z - e + .02, teinte, 0, True, a * 1.05, tete)
    if s < 5 and fond: W.boite(c, t, a + 2.4, b + 2.4, s - 7, s + .9, "pile")


def courbe(x, bouts_, pile_, cle):                                    # épaisseur d'un caisson de hauteur variable : parabole entre deux piles, « cle » aux culées
    k = np.clip(np.searchsorted(bouts_, x, "right") - 1, 0, len(bouts_) - 2); a, b = bouts_[k], bouts_[k + 1]; u = (x - a) / np.maximum(b - a, 1e-6); g, d = k == 0, k == len(bouts_) - 2; w = np.where(g, np.clip((u - .35) / .65, 0, 1), np.where(d, np.clip((.65 - u) / .65, 0, 1), np.abs(2 * u - 1))); return cle + (pile_ - cle) * w ** 2


def reguliers(a, b, n): return np.linspace(a, b, n + 1)


def treillis(W, T, a, b, piles, haut, cage, panneau, bas=.95):
    """Deux poutres en treillis de part et d'autre d'un tablier porté en bas : membrures, montants et croix ; « cage » : entretoises au-dessus de la chaussée. Piles de maçonnerie."""
    x = etages(a, b, 15, piles); profil(W, T, x, bandes(T, [((T.d + T.g) / 2, 2)], 2.5)[0], .45, cote="bleu2"); N = max(2, round((b - a) / panneau)); y = np.linspace(a, b, N + 1); q, t, n, z, _ = T.en(y)
    for v in (T.d - .25, T.g + .25):
        B0, H0 = pt(q, n, z, v, -bas), pt(q, n, z, v, haut - bas); g = np.unique(np.r_[np.arange(0, N, 3), N])
        for M in (B0, H0): W.barre(M[g[:-1]], M[g[1:]], .5, .42, "bleu")
        W.barre(B0, H0, .3, .22, "bleu"); ruban(W, B0[:-1], H0[1:], .34, "bleu2"); ruban(W, H0[:-1], B0[1:], .34, "bleu2")
        m = (B0 + H0) / 2; [ruban(W, (M[:-1] + M[1:]) / 2, m[i], .24, "bleu2", 1) for M in (B0, H0) for i in (slice(1, None), slice(None, -1))]
    ruban(W, pt(q, n, z, T.d - .25, -bas + .15), pt(q, n, z, T.g + .25, -bas + .15), .55, "bleu2", 1)
    if cage:
        G, D_ = pt(q, n, z, T.g + .25, haut - bas), pt(q, n, z, T.d - .25, haut - bas); W.barre(G, D_, .25, .35, "bleu"); W.barre(G[:-1], D_[1:], .12, .12, "bleu2", 1)
    for p in piles:
        c, t, n, z, s = (np.squeeze(u) for u in T.en(np.array([p]))); m = c + n * (T.d + T.g) / 2; l = T.g - T.d + 2.2; z1 = z - bas - .25; f = np.array([(-1.5, -l / 2), (1.5, -l / 2), (1.5, l / 2), (0, l / 2 + 1.5), (-1.5, l / 2)]); f = np.concatenate([f[:1], [(0, -l / 2 - 1.5)], f[1:]])
        A = [np.stack([np.r_[m + t * x * k + n * y * k, h] for x, y in f]) for k, h in ((1.18, s - 7), (1, z1 - .7), (1.12, z1 - .7), (1.12, z1))]; W.loft(np.stack(A), ["pierre"])


def passerelle(W, T, a, b, v, l):                                     # une piste en encorbellement hors des poutres
    x = etages(a, b, 15); q, t, n, z, _ = T.en(x); s = np.sign(v); P = np.stack([pt(q, n, z, v), pt(q, n, z, v + s * l), pt(q, n, z, v + s * l, -.25), pt(q, n, z, v, -.25)], 1); W.loft(P, ["piste", "bleu2", "bleu2", "bleu2"])
    for h in (1.2, .65): W.quad(*(pt(q[i], n[i], z[i], v + s * l, y) for i, y in ((slice(None, -1), h - .07), (slice(1, None), h - .07), (slice(1, None), h), (slice(None, -1), h))), "garde", 1)


# ---------------------------------------------------------------- les ponts
PONTS, LOTS, MARCHE = [], [], []; f0 = lambda v, d=0: f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def pont(nom, W, T, a, b, note, lignes=(), centre=None, longueur=None, hauteur=None):
    """Range un pont : ses triangles, sa fiche, son repère, et la bande où l'on peut marcher."""
    if any(getattr(t, "rampe", 0) for t in T): note += " Au bout, le talus de la route manque au sol de cette maquette : une rampe de 75 m, supposée, y ramène la chaussée."
    T0 = T[0]; c = T0.en(np.array([(a + b) / 2]))[0][0]; h = max(float((t.z - t.sol)[int(t.a):int(t.b)].max()) for t in T); L = longueur or f"{f0(b - a)} m, mesurée entre les deux culées"
    fiche = {"nom": nom, "x": round(float(c[0]), 1), "y": round(float(c[1]), 1), "lignes": [["Longueur", L], ["Chaussée au plus haut", hauteur or f"{f0(T0.z[int(a):int(b) + 1].max(), 1)} m d'altitude, {f0(h)} m au-dessus du sol ou de l'eau du relevé"], *map(list, lignes)], "note": note}; PONTS.append(fiche)
    for fin in (0, 1):
        if not W.T[fin]: continue
        P = np.concatenate([t for t, _ in W.T[fin]]); k = np.concatenate([c for _, c in W.T[fin]]); o = np.round((P.reshape(-1, 3).min(0) + P.reshape(-1, 3).max(0)) / 2, 1); e = np.abs(P - o).max(); pas = float(np.ceil(max(.01, e / 32700) * 1000) / 1000); Q = np.round((P - o) / pas).astype("i4")
        ok = (np.ptp(Q, axis=1).max(1) > 0) & (np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]).astype(float), axis=1) > 0); Q, k = Q[ok], k[ok]; o_ = np.argsort(k, kind="stable")
        s, inv = np.unique(Q.reshape(-1, 3), axis=0, return_inverse=True); f = inv.reshape(-1, 3); assert len(s) < 65536, (nom, len(s)); LOTS.append(({"pont": len(PONTS) - 1, "fin": fin, "o": o.tolist(), "pas": pas, "n": len(s), "nt": len(f)}, s, f, k))
    for t in T:
        A, Z = getattr(t, "marche", (t.a, t.b)); x = etages(A, Z, 18); q, _, n, z, _ = t.en(x); g, d = q + n * (t.g - .3), q + n * (t.d + .3); MARCHE.append(np.round(np.c_[g, d, z], 2).tolist())
    print(f"{nom:42s} {f0(b - a):>6} m, z {T0.z[int(a):int(b) + 1].max():5.1f}, au-dessus du sol {h:4.1f} m, larg. {' + '.join(f0(t.g - t.d, 1) for t in T)}, {sum(l[0]['nt'] for l in LOTS if l[0]['pont'] == len(PONTS) - 1)} triangles, centre {c.round()}")


IGN = "Tracé de la BD TOPO de l'IGN ; altitude et largeur du tablier relevées au LiDAR HD de l'IGN, à 2 m près en plan. "


def chevire():
    a, b = (pas1(chaine(i)) for i in (["255792710", "295263789", "295263801"], ["029484858", "255792717", "341206064"])); a, b = (suite(x if x[0, 1] > x[-1, 1] else x[::-1]) for x in (a, b)); m = pas1(ndi.gaussian_filter1d((a + b[cKDTree(b[:, :2]).query(a[:, :2])[1]]) / 2, 12, axis=0, mode="nearest"))[:, :2]
    v = np.arange(-20, 20.1, .5); t, n = repere(m); h = lit(MNS["grand"], m[:, None] + n[:, None] * v[None, :, None]); z = np.median(h[:, 34:47], 1); w = h > z[:, None] - 1.5; g, d = np.array([[v[k][-1], v[k][0]] for k in w]).T; c = ndi.gaussian_filter1d(ndi.median_filter((g + d) / 2, 81, mode="nearest"), 40, mode="nearest"); print("   Cheviré : largeur relevée", round(float(np.median(g - d)), 1), "m")
    T = Tablier(m + n * c[:, None], -12.3, 12.3, "grand", 40, 0); W = Tas(); D = 40 + 1.  # la culée nord, au bord du plateau
    NORD = [557.5, 491.5, 427, 362.5, 298, 233.5, 169, 104.5, 40]; SUD = [799.5, 869.5, *(934.5 + 65 * k for k in range(10))]; FIN = 1562; P = [D + s for s in NORD[::-1] + SUD]; n1, s1 = D + NORD[0], D + SUD[0]; A, Z = D, D + FIN
    haut, tir = bandes(T, [(-6.05, 3), (6.05, 3)]); joint = (n1 + 40, s1 - 40)
    ep = lambda x: np.select([(x >= n1 - 45) & (x < n1), (x >= n1) & (x <= joint[0]), (x > joint[0]) & (x < joint[1]), (x >= joint[1]) & (x <= s1), (x > s1) & (x <= s1 + 45)], [4.5 + 4.5 * ((x - n1 + 45) / 45) ** 2, 5.4 + 3.6 * ((joint[0] - x) / 40) ** 2, 5.4, 5.4 + 3.6 * ((x - joint[1]) / 40) ** 2, 4.5 + 4.5 * ((s1 + 45 - x) / 45) ** 2], 4.5)
    for u, w, tt in ((A, joint[0] - .15, "dessous"), (joint[0] + .15, joint[1] - .15, "acier"), (joint[1] + .15, Z, "dessous")):
        fins = [q for c in (n1, s1) for q in np.arange(c - 45, c + 46, 7.5)]; x = etages(u, w, 13, [*P, *fins]); profil(W, T, x, haut, ep(x), (5.6, 4.4), tt, .3, "clair" if tt == "dessous" else "acier")
    for p in P: g = p in (n1, s1); pile(W, T, p, 9 if g else 4.5, 8. if g else 2.6, 9. if g else 6.4, 10.5 if g else 8.4, fond=g)
    culee(W, T, A, -1, 4.5); culee(W, T, Z, 1, 4.5); dessus(W, T, A, Z, (0,), tir, 13); r0, r1 = Z + 41, Z + 100; plein(W, T, Z, r0, haut); x = etages(r0, r1, 12); profil(W, T, x, haut, 1.3); pile(W, T, (r0 + r1) / 2, 1.3, 1.2, 18); bouts(W, T, None, r1, haut); bouts(W, T, A, None, haut); L = r1 + int(np.argmax(T.z[int(r1):] - T.moy[int(r1):] < .25)); print("   sud :", [f"{x}: {T.z[x]:.1f}/{T.moy[x]:.1f}" for x in range(int(Z), len(T.p), 12)]); T.marche = (A - 2, L); T.a, T.b = int(A), int(Z)
    i = int((n1 + s1) / 2); pont("Pont de Cheviré", W, [T], A, Z, "Tracé de la BD TOPO, altitude relevée au LiDAR HD de l'IGN. Les piles sont placées d'après l'ombre de neuf d'entre elles sur la photo aérienne et le compte publié : 9 au nord, 12 au sud. La longueur est celle publiée par le Cerema, pas une mesure ; un petit ouvrage la prolonge au sud, d'environ 60 m, avec une pile de plus. Portée, largeur et hauteur du caisson : Cerema, DIR Ouest, Structurae et Infos Nantes. Supposés : la section des piles, la forme exacte du caisson, les garde-corps et les teintes. Il n'y a pas de lampadaires : les 104 mâts, éteints depuis des années, ont été enlevés à l'été 2025 (Ouest-France).",
         [["Largeur", "24,6 m, publiée"], ["Travée centrale", "242 m, dont 162 m en acier posés entre deux consoles de béton de 40 m"], ["Hauteur du caisson", "4,5 à 9 m en béton, 5,4 m en acier"], ["Piles", "21"], ["Pente", f"jusqu'à {f0(100 * np.abs(np.gradient(ndi.gaussian_filter1d(T.z[int(A):int(Z)], 20))).max(), 1)} %, mesurée"], ["Ouvert en", "1991"], ["Porte", "le périphérique, deux fois trois voies"]], longueur=f"{f0(Z - A)} m d'une culée à l'autre, publiée", hauteur=f"{f0(T.z[i - 60:i + 60].max(), 1)} m d'altitude, au milieu de la Loire")


def bellevue():
    l = pas1(LIGNES["118177376"]); A, B_ = Tablier(l, -11.5, 2.85, "grand"), Tablier(decale(l, 8.05), -5.1, 5.1, "grand"); W = Tas()
    for T, voies, bj in ((A, [(-1.5, 3)], (4.6, 3.6)), (B_, [(0, 2)], (3.3, 2.6))):
        a, b = T.a, T.b; k = (b - a) / 385; P = a + np.cumsum([0, 72.5, 80, 80, 80, 72.5]) * k; haut, tir = bandes(T, voies)
        if T is A: haut = [(-11.5, "beton"), (-11.1, "piste"), (-8.0, "beton"), *[q for q in haut if q[0] > -8]]
        x = etages(a, b, 8, P); profil(W, T, x, haut, courbe(x, P, 4.6, 2.2), bj)
        for p in P[1:-1]: pile(W, T, p, 4.6, 2.6, bj[1] * 2, fond=1)
        culee(W, T, a, -1, 2.2); culee(W, T, b, 1, 2.2); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut)
    pont("Pont de Bellevue", W, [A, B_], A.a, A.b, IGN + "Deux ponts côte à côte, en béton précontraint, à caisson de hauteur variable (Structurae) ; travées courantes de 80 m d'après la même source. Supposés : la place exacte des piles, l'épaisseur du caisson (4,6 m sur pile, 2,2 m au milieu), les piles et les garde-corps.", [["Construit en", "1970, doublé en 1990"], ["Porte", "le périphérique, et une piste cyclable en amont"]])
    W = Tas(); L = []
    for ids, d, g, voies in ((["118177389"], -3.1, 7., [(1.6, 2)]), (["275141159", "244939304"], -10., 4.8, [(-2.6, 3)]), (["118177394"], -6., 5.2, [(-1, 1)])):
        T = Tablier(pas1(chaine(ids)), d, g, "grand"); a, b = T.a, T.b; haut, tir = bandes(T, voies); P = reguliers(a, b, 4); x = etages(a, b, 12, P); profil(W, T, x, haut, 1.6, (min(3.2, (g - d) * .3), min(2.8, (g - d) * .26)), bord=.4)
        for p in P[1:-1]: pile(W, T, p, 1.6, 1.4, (g - d) * .5)
        culee(W, T, a, -1, 1.6); culee(W, T, b, 1, 1.6); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut); L.append(T)
    pont("Pont de Bellevue, viaduc sud", W, L, L[0].a, L[0].b, IGN + "Trois tabliers voisins au-dessus d'un ancien bras de Loire. Supposés : les piles, l'épaisseur des tabliers (1,6 m) et les garde-corps.", [["Porte", "le périphérique et une bretelle"]])


def loire_fer():                                                     # Thouaré et Mauves : quatre ponts en treillis de 1882
    bleu = "La teinte bleue est décrite par le Département, son ton est approché. "
    for nom, ids, d, g, trav, cage, note, lg in (
        ("Grand Pont de Thouaré", ["029401410", "029401365", "340785366"], -2.6, 3.2, [38.5] + [45] * 7 + [38.5], False, "Travées : Structurae et l'Inventaire du patrimoine. ", "392 m, neuf travées"),
        ("Pont du Haut-Village, à Thouaré", ["029401471"], -4., 1.8, [38.5, 45, 45, 45, 38.5], False, "Longueur : Inventaire du patrimoine ; le partage en cinq travées est déduit de celui du Grand Pont. ", "212 m"),
        ("Grand Pont de Mauves", ["029399253", "029399302", "340778390"], -2.9, 2.9, [39] + [45] * 9 + [39], True, "Travées : Département de Loire-Atlantique. ", "482 m, onze travées"),
        ("Pont de la Pinsonnière, à Mauves", ["029399223", "340778287"], -2.9, 2.9, [46, 46], True, "Longueur et travées : Inventaire du patrimoine. ", "92 m, deux travées")):
        l = pas1(chaine(ids)); m = "Mauves" in nom; T = Tablier(l, d, g, "grand", 60, 60, np.interp(np.arange(len(l)), *[(lambda q: (np.linspace(0, len(l) - 1, len(q)), q[:, 2]))(l)][0]) if m else None, 0 if m else 4 if "Grand" in nom else 2); L = sum(trav); c = (T.a + T.b) / 2
        if m: M = T.sol[T.a - 8:T.b + 8]; bas = np.flatnonzero(M < np.percentile(M, 30) + 1.6) + T.a - 8; c = (bas[0] + bas[-1]) / 2
        a, b = c - L / 2, c + L / 2; P = a + np.cumsum([0, *trav]); W = Tas(); treillis(W, T, a, b, P[1:-1], 5.6 if cage else 4.6, cage, 4.5)
        haut = bandes(T, [((d + g) / 2, 2)], 2.5)[0]; culee(W, T, a, -1, .5); culee(W, T, b, 1, .5); bouts(W, T, a, b, haut)
        if m: passerelle(W, T, a, b, T.g + .6, 2.); passerelle(W, T, a, b, T.d - .6, 2.)
        T.a, T.b = int(a), int(b); pont(nom, W, [T], a, b, (("Tracé et altitudes de la BD TOPO de l'IGN, à 1,5 m près en hauteur : ce pont est hors de nos relevés LiDAR. " if m else IGN) + note + bleu + f"Supposés : la hauteur des poutres ({'5,6' if cage else '4,6'} m), le dessin du treillis et la forme des piles de pierre{', ainsi que les entretoises au-dessus de la chaussée' if cage else ''}."),
             [["Construit en", "1879 à 1882, réparé après 1944"] if "Haut" not in nom and "Pins" not in nom else ["Construit en", "1879 à 1882"], ["Structure", "deux poutres d'acier en treillis, chaussée entre les deux"], *([["Pistes", "une de chaque côté, 2 m de large, posées en 2020"]] if m else [])], longueur=lg)


def erdre():
    l = pas1(chaine(["340777516", "029410148"])); S, N = Tablier(l, -5.2, 5., "erdre", 40, 200), Tablier(decale(l, 10.35), -5.2, 5.2, "erdre", 40, 200); W = Tas(); TR = np.cumsum([0, 50, 75, 95, 75, 75, 75, 55])
    for T in (S, N):
        P = float(np.argmin(np.hypot(*(T.p - [3112.5, 7585]).T))) + TR; a, b = P[0], P[-1]; haut, tir = bandes(T, [(0, 2)]); x = etages(a, b, 12, P); bipoutre(W, T, x, haut, 3.6, 5.6)
        for p in P[1:-1]: [pile(W, T, p, 3.6, 2., 2., v=(T.d + T.g) / 2 + e) for e in (-2.8, 2.8)]
        culee(W, T, a, -1, 3.6); culee(W, T, b, 1, 3.6); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut); T.a, T.b = int(a), int(b)
    pont("Pont de l'Erdre (A11)", W, [S, N], S.a, S.b, IGN + "Longueur et travées : Structurae, qui décrit deux poutres d'acier sous une dalle de béton (une autre source parle de béton précontraint). Supposés : le sens dans lequel se suivent les travées, la hauteur des poutres (3,6 m), les piles et les garde-corps.", [["Travées", "50, 75, 95, 75, 75, 75 et 55 m"], ["Construit en", "1991 à 1993"], ["Porte", "l'autoroute A11, périphérique nord"]], longueur="500 m, deux tabliers")
    W = Tas(); L = []
    for ids, d, g, c in ((0, -4.5, 4.1, 0), (8.1, -3.9, 3.9, 0)):
        T = Tablier(decale(pas1(LIGNES["029410916"]), ids), d, g, "grand", 80, 80); a, b = T.a, T.b; k = (b - a) / 205; P = a + np.array([0, 55, 150, 205]) * k; haut, tir = bandes(T, [(c, 2)], 3.3); x = etages(a, b, 6, P); profil(W, T, x, haut, courbe(x, P, 5., 2.2), (2.7, 2.3))
        for p in P[1:-1]: pile(W, T, p, 5., 2.4, 5., fond=1)
        culee(W, T, a, -1, 2.2); culee(W, T, b, 1, 2.2); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut); L.append(T)
    pont("Pont de la Beaujoire", W, L, L[0].a, L[0].b, IGN + "Béton précontraint, poutre de hauteur variable, quatre piles : Structurae et Wikipédia. Supposés : la place des piles, au bord de l'eau, l'épaisseur du tablier (5 m sur pile, 2,2 m au milieu) et les garde-corps.", [["Construit en", "1975 à 1977"], ["Porte", "le périphérique est"]])
    T = Tablier(pas1(LIGNES["028752024"]), -6.6, 3.3, "grand", 30, 30); W = Tas(); a, b = T.a, T.b; P = a + np.array([0, .26, .74, 1]) * (b - a); r = [(-6.6, "beton"), (-6.2, "piste"), (-3.6, "ballast")]
    for v in (-2.0, 1.3): r += [(v - .75, "rail"), (v - .67, "ballast"), (v + .67, "rail"), (v + .75, "ballast")]
    haut = [*r, (2.9, "beton")]; x = etages(a, b, 6, P); profil(W, T, x, haut, courbe(x, P, 4.6, 2.2), (3.1, 2.6))
    for p in P[1:-1]: pile(W, T, p, 4.6, 2.4, 5.6, fond=1)
    culee(W, T, a, -1, 2.2); culee(W, T, b, 1, 2.2); dessus(W, T, a, b, None, [], 16); bouts(W, T, a, b, haut)
    pont("Pont de la Jonelière", W, [T], a, b, IGN + "La BD TOPO y fait passer la voie ferrée, le tramway et une voie étroite sur un seul tablier. Supposés : le type du pont, les piles, l'épaisseur du tablier et la place des voies. Les fils et les poteaux ne sont pas dessinés.", [["Largeur", "10 m environ, mesurée"], ["Porte", "la voie ferrée vers Châteaubriant et le tramway"]])


def sevre():
    W = Tas(); L = []
    for ids, d, g, c in ((0, -3.3, 7.3, 1.6), (12.7, -5.3, 5.3, 0)):
        T = Tablier(decale(pas1(LIGNES["029469734"]), ids), d, g, "grand"); a, b = T.a, T.b; P = reguliers(a, b, 6); haut, tir = bandes(T, [(c, 3 if ids else 2)], 3.1 if ids else 3.4); x = etages(a, b, 14, P); profil(W, T, x, haut, 2.3, (3.2, 2.6))
        for p in P[1:-1]: pile(W, T, p, 2.3, 1.8, 4.6)
        culee(W, T, a, -1, 2.3); culee(W, T, b, 1, 2.3); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut); L.append(T)
    pont("Viaduc de la Sèvre (périphérique)", W, L, L[0].a, L[0].b, IGN + "Aucune fiche technique trouvée : les piles, réparties régulièrement, l'épaisseur des tabliers (2,3 m) et les garde-corps sont supposés.", [["Porte", "le périphérique sud, entre les portes de Vertou et des Sorinières"]])
    for nom, i, d, g, n, e, porte in (("Pont du boulevard de Vendée", "340768702", -5.8, 5.6, 7, 2.1, "le boulevard de Vendée"), ("Pont des Bourdonnières", "029471867", -5.8, 5.8, 11, 2., "une rue de Nantes, au-dessus de la Sèvre et de ses prairies"),
                                      ("Pont du boulevard Guichet-Sérex, à Vertou", "258702581", -4.2, 4.2, 3, 1.3, "la route métropolitaine 115"), ("Pont de la route métropolitaine 105, à Vertou", "029465717", -4.6, 4.6, 3, 1.4, "la route métropolitaine 105")):
        T = Tablier(pas1(LIGNES[i]), d, g, "grand", *((80, 80) if "Vertou" not in nom else (40, 40)), None, 2 if "Vertou" in nom else 0); W = Tas(); a, b = T.a, T.b; P = reguliers(a, b, n); haut, tir = bandes(T, [(0, 2)], 3.4 if g > 5 else 3.); haut = [haut[0], (haut[1][0], "piste"), *haut[2:-2], (haut[-2][0], "piste"), haut[-1]]; x = etages(a, b, 14, P); profil(W, T, x, haut, e, (3., 2.4) if e > 1.5 else None)
        for p in P[1:-1]: pile(W, T, p, e, 1.4, 4.4 if e > 1.5 else 6.4)
        culee(W, T, a, -1, e); culee(W, T, b, 1, e); dessus(W, T, a, b, None, tir, 16); bouts(W, T, a, b, haut)
        pont(nom, W, [T], a, b, IGN + f"Aucune fiche technique trouvée : les piles, réparties régulièrement, l'épaisseur du tablier ({f0(e, 1)} m) et les garde-corps sont supposés.", [["Porte", porte]])


def ecrit():
    os.makedirs(SORTIE, exist_ok=True); t = json.dumps({"lots": [l[0] for l in LOTS]}).encode(); t += b" " * (-len(t) % 4); e = lambda a, d: np.diff(a, prepend=0).astype(d).tobytes(); o = struct.pack("<I", len(t)) + t
    for _, s, f, k in LOTS: o += b"".join(e(s[:, i], "<i2") for i in range(3)) + e(f.ravel(), "<u2") + k.tobytes(); o += b"\0" * (len(o) % 2)
    open(SORTIE + "ponts.bin", "wb").write(gzip.compress(o, 9, mtime=0)); json.dump({"teintes": list(TEINTES.values()), "ponts": PONTS, "tabliers": MARCHE}, open(SORTIE + "ponts.json", "w"), ensure_ascii=False, separators=(",", ":"))
    n = [sum(l[0]["nt"] for l in LOTS if l[0]["fin"] == f) for f in (0, 1)]; print("triangles :", n[0], "toujours,", n[1], "de près ; fichiers :", *(f"{f} {os.path.getsize(SORTIE + f) / 1024:.0f} Ko" for f in ("ponts.bin", "ponts.json")))


if __name__ == "__main__": chevire(); bellevue(); loire_fer(); erdre(); sevre(); ecrit()
