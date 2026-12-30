"""Le château des ducs de Bretagne et la tour LU, modelés d'après le LiDAR (places, cotes, baies des façades sur cour) et les photos de rue (formes, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_chateau.py -- [nom...] </dev/null
Sorties : data/jumeau/ile/ile/emblemes_chateau.glb, repère « île » (x est, y nord depuis 354500, 6688350), Y vers le haut, et emblemes_chateau.json (place, sources, bâtiments remplacés).
Tout est écrit en mètres dans ce repère, altitudes IGN69. Ce qui se répète (corbeaux, fenêtres, lucarnes) est copié par EXT_mesh_gpu_instancing. Avec un nom en argument, seul cet emblème est fait, dans $TMPDIR/chateau_essai.glb.
Une ligne de mur se suit en gardant le dehors à sa gauche ; un repère Rep(o, d) compte u le long de d, v vers sa droite (vers le dedans)."""
import json, math, os, struct, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_ile as I
E, B, lin, D = I.E, I.B, I.lin, I.D
unit, C, S = E.unit, math.cos, math.sin; rad = math.radians

MATS = dict(rempart=(.95, 0), granit=(.95, 0), tuffeau=(.9, 0), ardoise=(.62, .05), brique=(.92, 0), mat=(.92, 0), verre=(.16, .1), metal=(.5, .55)); PERIODE = dict(rempart=5., granit=5.2, tuffeau=3.2, ardoise=3., brique=2., mat=4.)
REMPART, GRANIT, TUFFEAU, ARDOISE, BRIQUE, PLOMB = lin((174, 159, 138)), lin((176, 167, 150)), lin((229, 220, 202)), lin((119, 123, 130)), lin((180, 134, 114)), lin((150, 154, 156))
DALLE, SOMBRE, VITRE, FER, CREPI, ENCADRE = lin((178, 170, 154)), lin((40, 37, 34)), lin((46, 54, 60)), lin((58, 60, 60)), lin((216, 203, 176)), lin((206, 176, 150)); FOND = 3.; COUR = 8.7


# ---- textures dessinées ici : presque blanches, elles multiplient la couleur des sommets
def images():
    g = np.random.default_rng(9); T = {}
    def bruit(N, py, px): a = g.random((py, px)); y, x = np.arange(N) * py / N, np.arange(N) * px / N; i, j = y.astype(int), x.astype(int); f, e = (y - i)[:, None], (x - j)[None]; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); i2, j2 = (i + 1) % py, (j + 1) % px; return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, j2] * (1 - f) * e + a[i2][:, j] * f * (1 - e) + a[i2][:, j2] * f * e
    def lits(N, P, H, larg, joint, tons, ton_joint, teinte=None, ombre=0.):   # assises de hauteurs H (somme P), blocs de largeur `larg` ; tons : (moyenne, écart) par assise
        c = np.ones((N, N, 3)); px = N / P; y0 = 0.; X = np.arange(N) / px
        for k, h in enumerate(H):
            r = slice(int(round(y0 * px)), int(round((y0 + h) * px))); n = max(2, int(round(P / g.uniform(*larg(k))))); b = np.sort((np.arange(n) + g.uniform(-.28, .28, n)) * P / n + g.uniform(0, P)) % P; b.sort(); q = np.searchsorted(b, X) % n; m, e = tons(k); t = g.normal(m, e, n)[q]; w = g.normal(0, 1, (n, 3))[q] * .008
            Y = np.arange(r.start, r.stop) / px - y0; dx = np.min(np.abs((X[None] - b[:, None] + P / 2) % P - P / 2), 0); dj = np.minimum(np.minimum(Y, h - Y)[:, None], dx[None]); j = np.clip(1 - dj / joint, 0, 1)[..., None]; a = (t[:, None] + w)[None] * (np.array(teinte(k)) if teinte else 1) * (1 - ombre * np.clip(1 - Y / (h * .35), 0, 1))[:, None, None]; c[r] = a * (1 - j) + ton_joint * j; y0 += h
        return c
    H = [x for _ in range(11) for x in (.365, 5 / 11 - .365)]; N = 768       # assises de granit et lits minces de schiste, comme sur les tours de l'ouest
    c = lits(N, 5., H, lambda k: (.45, .95) if k % 2 == 0 else (.3, .7), .016, lambda k: (.90, .05) if k % 2 == 0 else (.62, .05), .60, lambda k: (1, .985, .955) if k % 2 == 0 else (1., .985, .96)); c *= (.80 + .22 * bruit(N, 90, 90) + .14 * bruit(N, 14, 14))[..., None] * (1 - .16 * np.clip(bruit(N, 3, 40) - .5, 0, 1) * 2)[..., None]; T["rempart"] = c
    H = np.array([.36, .42, .33, .4, .15, .38, .44, .35, .39, .14, .41, .36, .4, .33, .34]); H = list(H / H.sum() * 5.2)
    c = lits(N, 5.2, H, lambda k: (.42, 1.05), .018, lambda k: (.90, .05) if k not in (4, 9) else (.79, .05), .68, lambda k: (1, .985, .955)); c *= (.78 + .24 * bruit(N, 100, 100) + .18 * bruit(N, 12, 12))[..., None] * (1 - .15 * np.clip(bruit(N, 2, 44) - .5, 0, 1) * 2)[..., None]; T["granit"] = c
    N = 512; c = lits(N, 3.2, [.32] * 10, lambda k: (.5, .85), .008, lambda k: (.955, .025), .80); c *= (.93 + .05 * bruit(N, 60, 60) + .04 * bruit(N, 7, 7))[..., None] * (1 - .07 * np.clip(bruit(N, 3, 44) - .55, 0, 1) * 2)[..., None]; T["tuffeau"] = c
    c = lits(N, 3., [.15] * 20, lambda k: (.2, .24), .008, lambda k: (.90, .085), .52, None, .22); T["ardoise"] = c * (.9 + .14 * bruit(N, 9, 9))[..., None]
    N = 256; T["mat"] = np.repeat((.92 + .07 * bruit(N, 64, 64) + .03 * bruit(N, 5, 5))[..., None], 3, 2)
    T["brique"] = lits(N, 2., [2 / 28] * 28, lambda k: (.2, .24), .008, lambda k: (.9, .1), .86) * (.88 + .16 * bruit(N, 12, 12))[..., None]
    for k, c in T.items(): n = len(c); a = np.ones((n, n, 4), "f4"); a[..., :3] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + k, n, n); im.pixels.foreach_set(a.ravel()); im.pack(); T[k] = im
    return T


# ---- les outils
class Rep:
    """Repère de bâtiment : u le long de d, v vers la droite de d (le dedans), z altitude."""
    def __init__(s, a, b): s.o = np.array(a, float); w = np.array(b, float) - s.o; s.L = float(np.hypot(*w)); s.d = w / s.L; s.r = np.array([s.d[1], -s.d[0]]); s.az = math.atan2(s.d[1], s.d[0])
    def xy(s, u, v=0.): return s.o + s.d * u + s.r * v
    def __call__(s, u, v, z): return (*s.xy(u, v), z)


arc = lambda c, r, a0, a1, n: [(c[0] + r * C(rad(a)), c[1] + r * S(rad(a))) for a in np.linspace(a0, a1, n)]
COPIES = {}


class Ch(I.Emb):
    """Un morceau du château : murs percés, rubans de rempart, toits, et la pose de copies."""
    plat = B.Pont.plat

    def __init__(s, nom): super().__init__(nom, (0, 0, 0), 0., sale=0); s.U = []

    def faces(s, V, F, c, m="mat", rond=False, uv=None):             # sans coordonnées données : projection sur le plan de chaque face, lits de pierre horizontaux
        V = np.asarray(V, float); m = "mat" if m == "peinture" else m
        if uv is None and m in PERIODE:
            W = V @ s.p[-1][:3, :3].T + s.p[-1][:3, 3]; per = PERIODE[m]; O, G, K = [], [], []; c = np.asarray(c, float)
            for k, f in enumerate(F):
                p = W[list(f)]; q = np.roll(p, -1, 0); n = unit(np.cross(p, q).sum(0)); h = np.array([-n[1], n[0], 0]); h = unit(h) if np.hypot(*h[:2]) > .18 else np.array([1., 0, 0]); t = np.cross(n, h); t = t if t[2] >= -.01 else -t; a = len(O); O += V[list(f)].tolist(); G += (np.stack([p @ h, p @ t], 1) / per).tolist(); K += [(c if c.ndim == 1 else c[f[i]] if rond and len(c) == len(V) else c[k]).tolist() for i in range(len(f))]; F = list(F); F[k] = tuple(range(a, a + len(f)))
            super().faces(O, F, np.array(K), m, True); s.U += G; s.L[-len(F):] = [rond] * len(F); return
        super().faces(V, F, c, m, rond); n = len(s.V) - len(s.U); s.U += (np.full((n, 2), np.nan) if uv is None else np.asarray(uv, float) if rond else np.concatenate([np.asarray(uv, float)[list(f)] for f in F])).tolist()

    def poly(s, P, c, m): s.faces(P, [tuple(range(len(P)))], c, m)

    def ruban(s, P, prof, c, m, ferme=False, pas=3.5, h=3.5, tache=True):   # un profil [(débord, altitude)...] tiré le long d'une ligne, dehors à gauche ; c, m : un par segment ou un seul
        P = np.asarray(P, float); Q = [P[0]]
        for a, b in zip(P, [*P[1:], *([P[0]] if ferme else [])]): n = max(1, int(np.hypot(*(b - a)) // pas)); Q += [a + (b - a) * (k + 1) / n for k in range(n)]
        Q = np.array(Q); T = np.diff(Q, axis=0); T /= np.hypot(*T.T)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); A = np.vstack([N[-1:] if ferme else N[:1], N]); Z = np.vstack([N, N[:1] if ferme else N[-1:]]); M = A + Z; M /= np.maximum((M * A).sum(1), .5)[:, None]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
        vif = {i for i in range(1, len(Q) - 1) if T[i - 1] @ T[i] < .9}; I_ = [i for i in range(len(Q)) for _ in range(1 + (i in vif))]; saut = {j for j in range(len(I_) - 1) if I_[j] == I_[j + 1]}; Q, M, L = Q[I_], M[I_], L[I_]      # arête vive aux angles
        for k, ((d0, z0), (d1, z1)) in enumerate(zip(prof, prof[1:])):
            col, mat = (c[k] if isinstance(c, list) else c), (m[k] if isinstance(m, list) else m)
            if col is None: continue
            n = max(1, int(round(abs(z1 - z0) / h))); f = np.linspace(0, 1, n + 1); dd, zz = d0 + (d1 - d0) * f, z0 + (z1 - z0) * f; V = np.concatenate([np.column_stack([Q + M * d, np.full(len(Q), z)]) for d, z in zip(dd, zz)]); w = len(Q); per = PERIODE.get(mat, 4.); lon = abs(z1 - z0) >= abs(d1 - d0)
            uv = np.concatenate([np.column_stack([L, np.full(w, z if lon else d)]) for d, z in zip(dd, zz)]) / per; K = np.tile(col, (len(V), 1))
            if tache and lon: h_ = np.modf(np.abs(np.sin(np.round(Q[:, 0] * 1.3) * 12.9898 + np.round(Q[:, 1] * 1.3) * 78.233)) * 43758.5453)[0]; K = K * np.where(V[:, 2] < 5.4, .62, 1)[:, None] * (1 - .38 * np.tile(h_ ** 1.7, len(V) // w) * np.clip(.35 + (V[:, 2] - 6) / 14, 0, 1))[:, None]      # coulures sombres, une colonne sur trois ou quatre, plus fortes en haut
            s.faces(V, [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(n) for j in range(w - 1) if j not in saut], K, mat, True, uv)

    def mur(s, a, b, z0, z1, c=TUFFEAU, m="tuffeau", baies=(), ep=.0):   # False : porte posée sur le mur ; mur droit percé : baies (u du milieu, seuil, largeur, hauteur, modèle ou None)
        baies = [q for q in baies if q[4] is not False]; R = Rep(a, b); u = sorted({0., R.L, *[round(x + k * w / 2, 3) for x, _, w, _, _ in baies for k in (-1, 1)]}); z = sorted({z0, z1, *[round(k, 3) for _, y, _, h, _ in baies for k in (y, y + h)], *np.linspace(z0, z1, max(2, int((z1 - z0) / 6) + 1)).round(3)[1:-1], *([z0 + 1.7, z0 + 3.] if z0 < 9.5 and z1 > z0 + 4 else [])}); V = [R(x, 0, y) for y in z for x in u]; n = len(u); F = []
        for i in range(len(z) - 1):
            for j in range(n - 1):
                x, y = (u[j] + u[j + 1]) / 2, (z[i] + z[i + 1]) / 2
                if not any(abs(x - q) < w / 2 and p < y < p + h for q, p, w, h, _ in baies): F.append((i * n + j + n, i * n + j + n + 1, i * n + j + 1, i * n + j))
        W = np.array(V); h_ = np.modf(np.abs(np.sin(np.round(W @ (3.1, 5.7, 1.3), 1) * 12.9898)) * 43758.5453)[0]; K = np.asarray(c)[None] * (1 - .13 * h_ ** 1.5 - (.17 * np.clip((z0 + 3. - W[:, 2]) / 1.3, 0, 1) if z0 < 9.5 else 0) * (.6 + .4 * h_))[:, None] * (1, .99, .97)      # salissures : pied de mur, coulures
        s.faces(V, F, K, m, True, [(u[j] / PERIODE[m], y / PERIODE[m]) for y in z for j in range(n)])
        for x, y, w, h, t in baies:
            if t: s.copie(t, R.xy(x), y, R.az + math.pi / 2, 1, w / MODELES[t][1], h / MODELES[t][2])

    def copie(s, t, xy, z, az, sx=1., sy=1., sz=1., c=(1, 1, 1)): COPIES.setdefault(t, []).append((*xy, z, az, sx, sy, sz, *c, s.nom))

    def corbeaux(s, P, z, pas=1., t="corbeau", h=1., sx=1., bouts=True):   # corbeaux le long d'une ligne, dehors à gauche ; z : dessous du parapet
        P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(1, int(round(L[-1] / pas)))
        for k in range(n):
            q = (k + .5) * L[-1] / n; i = min(np.searchsorted(L, q, "right") - 1, len(P) - 2); d = P[i + 1] - P[i]; p = P[i] + d * (q - L[i]) / (L[i + 1] - L[i]); s.copie(t, p, z, math.atan2(d[1], d[0]) + math.pi / 2, sx, L[-1] / n, h)

    def pan(s, *P, c=ARDOISE, m="ardoise"): s.poly(P, c, m)

    def souche(s, xy, z0, z1, a, b, az, c=BRIQUE, m="brique"):       # cheminée : souche et couronnement
        s.dans((*xy, 0), az); s.boite((0, 0, z0), (a, b, z1 - z0 - .45), c, m, dessous=False); s.boite((0, 0, z1 - .45), (a + .22, b + .22, .2), TUFFEAU * .8, "mat"); s.boite((0, 0, z1 - .25), (a + .06, b + .06, .25), c * .8, m); s.fin()

    def rampant(s, a, b, l=.34, ep=.22, crochets=0, c=TUFFEAU):      # couronnement d'un pignon, avec ses crochets
        a, b = np.asarray(a, float), np.asarray(b, float); s.poutre(a, b, l, c, "mat", h=ep)
        for k in range(crochets): s.copie("crochet", *(lambda p: (p[:2], p[2]))(a + (b - a) * (k + .5) / crochets), math.atan2(*(b - a)[1::-1]), 1, 1, 1)

    def epi(s, xy, z, h=1.4, c=FER): s.poutre((*xy, z - .3), (*xy, z + h), .07, c, "metal"); s.boite((*xy, z + h * .35), (.2, .2, .2), c, "metal", rz=.78)

    def fleche(s, xy, prof, n, c=ARDOISE, m="ardoise", a0=0.):       # toit rond ou à pans, d'un profil (r, z)
        P = [(xy[0] + C(a0 - 2 * math.pi * k / n), xy[1] + S(a0 - 2 * math.pi * k / n)) for k in range(n + 1)]; R = np.array(P) - xy
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(n): V = [(*(xy + R[k] * r0), z0), (*(xy + R[k + 1] * r0), z0), (*(xy + R[k + 1] * r1), z1), (*(xy + R[k] * r1), z1)]; s.poly(V if r1 > .03 else V[:3], c, m)


# ---- les pièces copiées : x vers le dehors, y le long du mur, z vers le haut ; (dessin, largeur, hauteur) d'origine
def bloc(s, x0, x1, y0, y1, z0, z1, c, m="mat", faces="xyYzZ"):      # boîte sans dos ; faces : x devant, y Y côtés, z Z dessous et dessus
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; F = dict(x=(1, 2, 6, 5), y=(0, 1, 5, 4), Y=(2, 3, 7, 6), z=(3, 2, 1, 0), Z=(4, 5, 6, 7)); s.faces(V, [F[k] for k in faces], c, m)


def corbeau(s, c=None, m="granit"):                                  # trois assises en quart de rond, et l'arc brisé qui les relie sous le parapet
    c = REMPART * 1.02 if c is None else c
    for k, (x, z0, z1) in enumerate(((.3, -1.15, -.72), (.58, -.72, -.02))): b = (.2, .32)[k]; P = [(0, z0), (x - b, z0), (x, z0 + b), (x, z1), (0, z1)]; n = 5; s.faces([(p, y, z) for y in (-.18, .18) for p, z in P], [(1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (0, 1, 2, 3, 4), (9, 8, 7, 6, 5)][:5 if k == 0 else 5], c * (1.04, .96)[k], m)
    A = [(-.5, -.02), (-.33, -.15), (-.18, -.44), (.18, -.44), (.33, -.15), (.5, -.02)]; Q = [(.6, y, z) for y, z in A] + [(.6, y, .04) for y, _ in A]; n = len(A); s.faces(Q, [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1) if i != 2], c, m); s.faces([(x, y, z) for x in (.6, .2) for y, z in A], [(i + n, i + 1 + n, i + 1, i) for i in (0, 1, 3, 4)], c * .5, m)


def corbeau_carre(s, table=True):                                                # tour du Fer à cheval : deux assises, tête carrée, table creusée entre deux
    c = GRANIT * 1.05
    for x, z0, z1, b, l in ((.3, -1.35, -.95, .22, .22), (.58, -.95, -.5, .24, .25), (.84, -.5, 0., .1, .29)): P = [(0, z0), (x - b, z0), (x, z0 + b), (x, z1), (0, z1)]; s.faces([(p, y, z) for y in (-l, l) for p, z in P], [(1, 6, 7, 2), (2, 7, 8, 3), (0, 1, 2, 3, 4), (9, 8, 7, 6, 5)], c, "granit")
    for y in (-1, 1) if table else (): a, b = sorted((y * .29, y * .5)); s.faces([(.8, a, -.42), (.8, b, -.42), (.8, b, 0), (.8, a, 0), (.3, a, -.42), (.3, b, -.42)], [(0, 1, 2, 3), (4, 5, 1, 0)], c * .8, "granit")
    s.faces([(.02, -.5, -1.2), (.02, .5, -1.2), (.02, .5, 0), (.02, -.5, 0)], [(0, 1, 2, 3)], c * .55, "granit")


def corbeau_nu(s): corbeau_carre(s, False)


def cadre(s, w, h, c, l=.17, e=.05, m="mat", linteau=True, appui=True):   # encadrement en relief autour d'une baie
    for y in (-1, 1): a, b = sorted((y * w / 2, y * (w / 2 + l))); bloc(s, 0, e, a, b, 0, h, c, m, "xyY")
    bloc(s, 0, e, -w / 2 - l, w / 2 + l, h, h + l, c, m)
    if linteau: bloc(s, 0, e + .1, -w / 2 - l - .1, w / 2 + l + .1, h + l, h + l + .1, c, m)
    if appui: bloc(s, 0, e + .12, -w / 2 - l - .06, w / 2 + l + .06, -.14, 0, c, m)


def niche(s, w, h, p=.32, c=TUFFEAU, g=VITRE, mv="verre"):           # tableau de la baie et vitrage
    V = [(x, y, z) for x in (0, -p) for y, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]; s.faces(V, [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)], c * .8, "mat"); s.faces(V[4:], [(0, 1, 2, 3)], g, mv)


def croisee(s, w=1.6, h=3.2, t=.64, k=1):                            # fenêtre à meneau et traverse de pierre
    niche(s, w, h); cadre(s, w, h, TUFFEAU * .97); q = [0.] if k == 1 else [-w / 4, 0, w / 4]
    for y in ([0.] if k else []): bloc(s, -.3, -.06, y - .08, y + .08, 0, h, TUFFEAU * .95, faces="xyY")
    bloc(s, -.3, -.06, -w / 2, w / 2, h * t - .08, h * t + .08, TUFFEAU * .95, faces="xzZ")
    for z in np.arange(.4, h, .4): bloc(s, -.31, -.305, -w / 2, w / 2, z - .012, z + .012, FER, "metal", "x")   # plombs


def demie(s): croisee(s, .9, 3.2, .62, 0)


def carreaux(s, w, h, nx, nz, l=.055, c=lin((214, 210, 198)), x=-.24, d=.12):   # croisée de bois à petits bois
    for y in (-1, 1): bloc(s, x - .05, x, y * w / 2 - (y > 0) * d, y * w / 2 + (y < 0) * d, 0, h, c, faces="xyY")
    for z in (0, h - d): bloc(s, x - .05, x, -w / 2, w / 2, z, z + d, c, faces="xzZ")
    for k in range(1, nx): bloc(s, x - .05, x - .01, -w / 2 + w * k / nx - l * (1.4 if 2 * k == nx else .5), -w / 2 + w * k / nx + l * (1.4 if 2 * k == nx else .5), 0, h, c, faces="x")
    for k in range(1, nz): z = h * k / nz; bloc(s, x - .05, x - .01, -w / 2, w / 2, z - l / 2, z + l / 2, c, faces="x")


STORE = lin((138, 144, 146))                                         # stores clairs derrière les vitres (photos)
def harnais(s, w=1.9, h=6.2): niche(s, w, h, .3, CREPI, STORE); cadre(s, w, h, ENCADRE, .22, .05); carreaux(s, w, h, 4, 9); bloc(s, -.3, -.12, -w / 2, w / 2, 4.75, 5.0, lin((206, 200, 186)), faces="xzZ")
def harnais_bas(s, w=1.6, h=3.): niche(s, w, h, .3, CREPI, STORE); cadre(s, w, h, ENCADRE, .22, .05); carreaux(s, w, h, 4, 5)


def jour(s, w=.8, h=1.):                                             # petite ouverture carrée des remparts : chambranle clair, fond sombre
    V = [(.012, y, z) for y, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]; s.faces(V, [(0, 1, 2, 3)], SOMBRE * .7, "mat"); cadre(s, w, h, GRANIT * 1.02, .16, .06, "granit", False, False); bloc(s, 0, .07, -w / 2 - .16, w / 2 + .16, -.14, 0, GRANIT, "granit", "xzZ")


def jour_blanc(s, w=.8, h=1.): V = [(.012, y, z) for y, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]; s.faces(V, [(0, 1, 2, 3)], SOMBRE * .7, "mat"); cadre(s, w, h, TUFFEAU * .9, .1, .04, "mat", False, False)
def passage(s): porte(s, bois=SOMBRE * .8)


def meurtriere(s, w=.5, h=.7): V = [(.012, y, z) for y, z in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))]; s.faces(V, [(0, 1, 2, 3)], SOMBRE * .8, "mat"); cadre(s, w, h, TUFFEAU * .92, .1, .025, "mat", False, False)


def porte(s, w=2.2, h=3.6, bois=lin((92, 72, 54))):                                          # porte en anse de panier, vantaux de bois
    P = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .74)] + [(w / 2 * C(a), h * .74 + h * .26 * S(a)) for a in np.linspace(0, math.pi, 9)[1:-1]] + [(-w / 2, h * .74)]; n = len(P); s.faces([(.02, y, z) for y, z in P], [tuple(range(n))], bois, "mat"); G = [(y * (1 + .4 / w) if z else y * (1 + .4 / w), z * (1 + .2 / h)) for y, z in P]
    s.faces([(x, *p) for x, L in ((.02, P), (.09, P), (.09, G), (0, G)) for p in L], [(i + k * n, i + 1 + k * n, i + 1 + (k + 1) * n, i + (k + 1) * n) for k in range(3) for i in range(1, n - 1)] + [(n - 1 + k * n, k * n, (k + 1) * n, n - 1 + (k + 1) * n) for k in range(3)], TUFFEAU * .9, "mat")


def crochet(s): s.faces([(-.16, 0, .08), (.16, 0, .08), (0, .13, .16), (0, -.13, .16), (-.05, 0, .42)], [(0, 3, 4), (3, 1, 4), (1, 2, 4), (2, 0, 4)], TUFFEAU * .86, "mat", True)


def pinacle(s, x, y, z, h, l=.2, c=TUFFEAU):                         # fût carré et pyramidion
    bloc(s, x - l, x, y - l / 2, y + l / 2, z, z + h * .55, c, faces="xyY"); k = l * .75; s.faces([(x + .04, y - k, z + h * .55), (x + .04, y + k, z + h * .55), (x - 2 * k, y + k, z + h * .55), (x - 2 * k, y - k, z + h * .55), (x - l / 2, y, z + h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], c * .93, "mat")


def lucarne(s, w=1.6, ton=.97):                                               # lucarne gothique : z = 0 au seuil (31,5 m sur la cour), gâble à crochets, pinacles, toit d'ardoise vers l'arrière
    T = TUFFEAU * ton; l = 1.28; zg, za = 3.15, 6.35
    for y in (-1, 1): a, b = sorted((y * w / 2, y * l)); bloc(s, -.35, .12, a, b, -1.35, zg, T, "tuffeau", "xyY"); pinacle(s, .32, y * (l - .02), 1.2, 4.2); bloc(s, 0, .24, y * l - .2, y * l + .2, .9, 1.2, T, "mat"); s.faces([(-.35, y * l, -1.35), (-3., y * l, -1.35), (-3., y * l, zg), (-.35, y * l, zg)], [(0, 1, 2, 3)], T, "tuffeau")
    bloc(s, -.35, .12, -w / 2, w / 2, -1.35, 0, T, "tuffeau", "x"); bloc(s, 0, .24, -l, l, -.16, 0, T); bloc(s, 0, .26, -l - .06, l + .06, zg - .22, zg, T)
    s.faces([(-.2, -w / 2, 0), (-.2, w / 2, 0), (-.2, w / 2, zg), (-.2, -w / 2, zg)], [(0, 1, 2, 3)], VITRE, "verre"); bloc(s, -.18, .02, -.08, .08, 0, zg, T, faces="xyY"); bloc(s, -.18, .02, -w / 2, w / 2, 1.5, 1.66, T, faces="xzZ"); bloc(s, -.18, .12, -w / 2, w / 2, zg - .45, zg - .2, T, faces="xz")
    s.faces([(.1, -l, zg), (.1, l, zg), (.1, 0, za), (-.25, -l, zg), (-.25, l, zg), (-.25, 0, za)], [(0, 1, 2), (4, 3, 5)], T, "tuffeau"); s.faces([(.17, y * .5, z) for y, z in ((-1.1, zg + .35), (1.1, zg + .35), (0, za - 1.05))], [(0, 1, 2)], T * .78, "mat")   # tympan creusé
    for y in (-1, 1):
        s.poutre((.0, y * (l + .1), zg), (.0, 0, za + .15), .42, T, "mat", h=.16)
        for k in range(5): f = (k + .4) / 5; yy, z = y * (l + .1) * (1 - f), zg + (za + .15 - zg) * f; s.faces([(.16, yy, z), (-.16, yy, z), (0, yy + y * .30, z + .20), (0, yy, z + .3)], [(0, 1, 2), (1, 3, 2), (3, 0, 2)], T * .84, "mat")
        s.faces([(-.2, y * (l + .05), zg - .05), (-3.2, y * (l + .05), zg - .05), (-4.2, 0, za - .5), (-.2, 0, za - .5)], [(0, 1, 2, 3)], ARDOISE, "ardoise")
    pinacle(s, .1, 0, za, 1.5, .2); bloc(s, -.06, .06, -.3, .3, za + .75, za + .9, T * .85)


def lucarne_ouest(s): lucarne(s, ton=.66)


def lucarne_bois(s, w=1.05, h=1.75):                                 # petite lucarne du Harnachement : z = 0 au seuil, fronton et joues d'ardoise
    c = lin((206, 198, 182))
    for y in (-1, 1): a, b = sorted((y * w / 2, y * .78)); bloc(s, -.2, .06, a, b, -.1, h, c, faces="xyY"); s.faces([(-.2, y * .78, -.3), (-2.6, y * .78, -.3), (-2.6, y * .78, h), (-.2, y * .78, h)], [(0, 1, 2, 3)], ARDOISE * .95, "ardoise"); s.faces([(.2, y * .98, h - .06), (-2.9, y * .98, h - .06), (-3.3, 0, h + .72), (.2, 0, h + .72)], [(0, 1, 2, 3)], ARDOISE, "ardoise")
    bloc(s, -.1, .1, -.9, .9, -.2, -.04, c); s.faces([(-.12, -w / 2, 0), (-.12, w / 2, 0), (-.12, w / 2, h), (-.12, -w / 2, h)], [(0, 1, 2, 3)], VITRE, "verre"); s.faces([(.08, -.9, h - .02), (.08, .9, h - .02), (.08, 0, h + .66)], [(0, 1, 2)], c, "mat"); bloc(s, 0, .14, -.92, .92, h - .1, h, c)
    for k in (-.02,): bloc(s, -.12, -.06, k - .03, k + .05, 0, h, c, faces="xyY")
    for z in (h * .33, h * .66): bloc(s, -.12, -.08, -w / 2, w / 2, z - .025, z + .025, c, faces="x")


def lucarne_pierre(s, w=1.3, h=2.45):                                # lucarne à fronton du Grand Gouvernement : z = 0 au seuil (27,7 m)
    T = TUFFEAU * .97; l = .98
    for y in (-1, 1): a, b = sorted((y * w / 2, y * l)); bloc(s, -.35, .1, a, b, -.1, h + .1, T, "tuffeau", "xyY"); s.faces([(-.3, y * l, 0), (-2.4, y * l, 0), (-2.4, y * l, h), (-.3, y * l, h)], [(0, 1, 2, 3)], T, "tuffeau"); s.faces([(.3, y * 1.22, h + .15), (-1.9, y * 1.22, h + .15), (-2.6, 0, h + 1.2), (.3, 0, h + 1.2)], [(0, 1, 2, 3)], ARDOISE, "ardoise")
    s.faces([(-.15, -w / 2, 0), (-.15, w / 2, 0), (-.15, w / 2, h), (-.15, -w / 2, h)], [(0, 1, 2, 3)], VITRE, "verre"); bloc(s, 0, .28, -1.18, 1.18, h, h + .2, T); s.faces([(.12, -1.15, h + .2), (.12, 1.15, h + .2), (.12, 0, h + 1.12)], [(0, 1, 2)], T, "tuffeau"); bloc(s, 0, .2, -l, l, -.15, 0, T); s.dans((.0, 0, 0)); carreaux(s, w, h, 2, 4, x=-.1, d=.08); s.fin()


def balustre(s, w=1., h=1.):                                         # un mètre de balustrade
    c = TUFFEAU * .95; bloc(s, -.24, 0, -.5, .5, 0, .16, c, faces="xzZ"); bloc(s, -.27, .03, -.5, .5, h - .16, h, c, faces="xzZ"); s.faces([(-.27, -.5, h - .16), (-.27, .5, h - .16), (-.27, .5, h), (-.27, -.5, h)], [(3, 2, 1, 0)], c, "mat")
    for y in (-.375, -.125, .125, .375): s.dans((-.12, y, 0)); s.tour([(.05, .16), (.085, h * .38), (.045, h * .66), (.06, h - .16)], 5, c, "mat"); s.fin()


def grille(s, w=2.):                                                 # deux mètres de garde-corps de fer
    for z in (.95, .15): s.barre((0, -1, z), (0, 1, z), .05, FER, "metal")
    for y in np.arange(-.9, 1, .2): s.plat((0, y, .15), (0, y, .95), .022, FER, "metal", (1, 0, 0))
    s.barre((0, -1, 0), (0, -1, 1.05), .06, FER, "metal")


MODELES = dict(corbeau_nu=(corbeau_nu, 1, 1), corbeau_carre=(corbeau_carre, 1, 1), corbeau=(corbeau, 1, 1), croisee=(croisee, 1.6, 3.2), demie=(demie, .9, 3.2), harnais=(harnais, 1.9, 6.2), harnais_bas=(harnais_bas, 1.6, 3.), jour=(jour, .8, 1.), jour_blanc=(jour_blanc, .8, 1.), passage=(passage, 2.2, 3.6), meurtriere=(meurtriere, .5, .7), porte=(porte, 2.2, 3.6), crochet=(crochet, 1, 1), lucarne=(lucarne, 1, 1), lucarne_ouest=(lucarne_ouest, 1, 1), lucarne_bois=(lucarne_bois, 1, 1), lucarne_pierre=(lucarne_pierre, 1, 1), balustre=(balustre, 1, 1), grille=(grille, 2, 1))


def balustrade(s, P, z, h=1.):                                       # le long d'une ligne, dehors à gauche
    for a, b in zip(P, P[1:]):
        R = Rep(a, b); n = max(1, int(round(R.L)))
        for k in range(n): s.copie("balustre", R.xy((k + .5) * R.L / n), z, R.az + math.pi / 2, 1, R.L / n, h)


# ---- les remparts
O_SUD, O_NORD = np.array((1332.1, 1116.13)), np.array((1339.2, 1134.75)); JAC, PORT, RIV, FERCH = np.array((1323.2, 1085.96)), np.array((1350.45, 1038.05)), np.array((1438.3, 1079.25)), np.array((1476.42, 1141.))
HT = lambda p: [(.28, FOND), (.26, 5.1), (0, 6.), (0, p)]            # fût : talus au ras de l'eau, puis à plomb


def fut(s, P, haut, m="rempart", c=REMPART, bas=.0): s.ruban(P, HT(haut) if not bas else [(-bas, FOND), (-bas, haut)], c, m)


def cartouche(s, c, r, a, da, z0, z1, col):                           # grande table de pierre claire : cadre, champ creusé, écu usé
    A = lambda k, d=0.: arc(c, r + d, a + da * k, a - da * k, 5); m = .32; h = z1 - z0; s.ruban(A(1), [(0, z0), (.09, z0), (.09, z0 + m), (.02, z0 + m), (.02, z1 - m), (.09, z1 - m), (.09, z1), (0, z1)], col, "tuffeau", tache=False, h=9); k = 1 - m / (2 * rad(da) * r) * 2
    for q in (1, -1): s.ruban([p for p in arc(c, r, a + da * (1 if q > 0 else -k), a + da * (k if q > 0 else -1), 2)], [(.0, z0), (.09, z0 + .01), (.09, z1 - .01), (0, z1)], col, "mat", tache=False, h=9)
    s.dans((c[0] + r * C(rad(a)), c[1] + r * S(rad(a)), z0 + h * .5), rad(a)); s.faces([(.10, y * .62 * h / 3.5, z * h / 3.5) for y, z in ((-1, .9), (-1, -.1), (-.7, -.75), (0, -1.15), (.7, -.75), (1, -.1), (1, .9))] + [(.02, y * .72 * h / 3.5, z * 1.08 * h / 3.5) for y, z in ((-1, .9), (-1, -.1), (-.7, -.75), (0, -1.15), (.7, -.75), (1, -.1), (1, .9))], [tuple(range(7))] + [(k_, k_ + 7, (k_ + 1) % 7 + 7, (k_ + 1) % 7) for k_ in range(7)], col * .88, "mat"); s.fin()


def bout(s, p, d, prof, c, m):                                         # ferme le bout d'un ruban en p ; d : direction du ruban, vers où regarde ce bout ; un polygone par rectangle de profil [(débord, débord, bas, haut)...]
    d = unit(np.array([*d, 0.]))[:2]; g = np.array([-d[1], d[0]])
    for v0, v1, z0, z1 in prof: s.poly([(*(p + g * v), z) for v, z in ((v0, z0), (v1, z0), (v1, z1), (v0, z1))], c, m)


def sols(s, *L):                                                     # dallages des chemins de ronde et des plates-formes
    for z, P in L: s.poly([(*p[:2], p[2] if len(p) > 2 else z) for p in P], DALLE, "mat")


def remparts():
    s = Ch("chateau_remparts"); R, G, T = REMPART, GRANIT, TUFFEAU
    # tours de la porte et courtine de l'ouest : fût de granit et de schiste, corbeaux, étage de tuffeau sous appentis
    for c, a0, a1 in ((O_NORD, 262, 20), (O_SUD, 283, 72)):
        P = arc(c, 7.42, a0, a1, 27)[::1]; k = arc(c, 7.42, 72 - 211 / 26, 72 - 422 / 26, 2) if c is O_SUD else []; fut(s, P + k, 22.55); s.corbeaux(P, 22.55, 1.1); P += k[:1]; s.ruban(P, [(.56, 22.55), (.56, 22.75), (.5, 22.85), (.5, 25.55), (.62, 25.7)], T, "tuffeau", tache=False); s.ruban(P, [(0, 22.55), (.56, 22.55)], SOMBRE, "mat", tache=False)
        for a in np.linspace(a0 - 22, a1 + 18, 7): s.copie("jour_blanc", c + 7.92 * np.array([C(rad(a)), S(rad(a))]), 23.95, rad(a), 1, 1.02, .88)
        a = 196 if c is O_SUD else 186; cartouche(s, c, 7.47, a, 12.5, 16.4, 19.9, lin((206, 196, 176)))
    X = Rep((1334.6, 1122.55), (1336.4, 1127.55)); s.ruban([X.xy(X.L, .9), X.xy(X.L + .45, .9)], [(0, FOND), (0, 22.4)], R, "rempart")      # le mur de la porte (gouvernement) s'arrêtait 30 cm avant la tour du nord
    A, Z = np.array((1331.75, 1111.35)), np.array((1326.2, 1095.15)); fut(s, [Z, A], 22.55); s.corbeaux([Z, A], 22.55, 1.1); s.ruban([Z, A], [(0, 22.55), (.56, 22.55), (.56, 22.75), (.5, 22.85), (.5, 25.55), (.62, 25.7)], [SOMBRE, T, T, T, T], ["mat"] + ["tuffeau"] * 4, tache=False); W = Rep(Z, A)
    for u, z, t, w, h in ((3.2, 24, "meurtriere", .55, .75), (6.6, 24, "meurtriere", .55, .75), (9.4, 24, "meurtriere", .55, .75), (13.6, 24, "meurtriere", .55, .75), (13.8, 16.2, "jour", .9, 1.9), (13.9, 13.4, "jour", .55, .55), (6.8, 17., "jour", .45, 1.), (4.2, 11., "jour", .5, .5)): s.copie(t, W.xy(u, -.51 if t == "meurtriere" else -.01), z, W.az + math.pi / 2, 1, w / MODELES[t][1], h / MODELES[t][2])
    # tour des Jacobins
    JS = [(1337.6, 1080.2), (1327.4, 1077.15)]; P = [*JS, *arc(JAC, 9.02, 293, 90, 40), (1326.35, 1095.25)]; P = [P[0], *[p for p in P[1:]]]; fut(s, P, 22.55); s.corbeaux(P, 22.55, 1.15); Q = P
    s.ruban(Q, [(0, 22.55), (.56, 22.55), (.56, 25.8), (-.5, 25.82), (-.5, 23.3)], [SOMBRE, R, G, R], ["mat", "rempart", "granit", "rempart"], tache=False); s.ruban(Q, [(.56, 25.62), (.66, 25.66), (.66, 25.84), (.56, 25.86)], G, "granit", tache=False)
    for a in (118, 146, 176, 205, 232, 258): s.copie("jour", JAC + 9.58 * np.array([C(rad(a)), S(rad(a))]), 24.45, rad(a), 1, 1., .85)
    cartouche(s, JAC, 9.05, 163, 7.5, 17., 20.6, lin((184, 170, 146)))
    sols(s, (23.6, [*[(*p, 23.45) for p in arc(JAC, 8.6, 293, 90, 20)], (1328.6, 1095.3, 23.6), (1330.8, 1090, 23.85), (1332., 1083, 23.85), (1332.2, 1081, 23.75), (1338, 1081.6, 23.4), (1337.5, 1079.6, 23.35)]))
    s.copie("jour", (1332.6, 1078.6), 13.2, -1.27, 1, 1.2, 1.9); s.copie("jour", (1331., 1078.15), 9.2, -1.27, 1, 1.5, 2.4)
    # courtine du Grand Logis, au-dessus d'elle la galerie découverte
    a, b = (1344.6, 1051.35), (1336.15, 1079.95); H = Rep(a, b); a2, b2 = H.xy(0, .5), H.xy(H.L, .5); fut(s, [a2, b2], 21.9); s.corbeaux([a2, b2], 21.9, 1.1); s.ruban([a2, b2], [(0, 21.9), (.56, 21.9), (.5, 22.1), (.5, 24.75), (.6, 24.85), (.6, 25.), (-.55, 25.02), (-.55, 23.2)], [SOMBRE] + [T] * 6, ["mat"] + ["tuffeau"] * 6, tache=False)
    for u in np.arange(2.2, H.L - 1, 4.55): s.ruban([H.xy(u - .55, -.0), H.xy(u + .55, -.0)], [(0, 24.05), (.05, 24.05), (.05, 24.2), (0, 24.2)], T * .9, "mat", tache=False)
    s.ruban([H.xy(0, -.02), H.xy(H.L, -.02)], [(0, 22.95), (.07, 22.98), (.07, 23.1), (0, 23.14)], T * .92, "mat", tache=False); sols(s, (23.25, [H.xy(0, 1.), H.xy(H.L, 1.), (1339.3, 1080.6), (1347.2, 1054.2)]))
    for u, z, w, h in ((3.6, 20.1, .55, .55), (9., 19.4, .55, .55), (24.6, 18.7, 1., 1.9), (22.8, 17.6, .45, .5), (14., 16.4, .5, .6), (6.6, 14.6, .7, .8), (6.4, 10.6, .55, .7)): s.copie("jour", H.xy(u, .49), z, H.az + math.pi / 2, 1, w / .8, h)
    s.ruban([(1347.4, 1053.75), H.xy(0, 0)], [(0, FOND), (0, 25.)], R, "rempart")
    # mur entre le logis et la tour du Port, puis la tour
    Q = [(1349.9, 1043.9), (1347.2, 1048.6), (1345.35, 1052.)]; fut(s, Q, 19.4); s.ruban(Q, [(0, 19.4), (-.75, 19.4), (-.75, 18.33), (-2.3, 18.33), (-3.9, 15.5)], [G, R, DALLE, DALLE], ["granit", "rempart", "mat", "mat"], tache=False); s.ruban(Q[1:], [(0, 19.4), (0, 20.5), (-.75, 20.5), (-.75, 19.4)], [R, G, R], ["rempart", "granit", "rempart"], tache=False)
    P = arc(PORT, 7.6, 16, -262, 44); s.ruban(P, [(-.52, FOND), (-.52, 9.3)], R, "rempart"); s.corbeaux(arc(PORT, 7.05, 16, -262, 44), 9.35, 1.2, "corbeau_nu", .8, .7); s.ruban(P, [(-.52, 9.3), (.04, 9.3), (.04, 9.5), (0, 9.6), (0, 17.75), (.32, 17.95), (.32, 18.05), (.25, 18.1), (.25, 19.4), (-.75, 19.42), (-.75, 18.33), (-1.55, 18.33)], [SOMBRE, G, G, R, G, G, G, R, G, R, DALLE], ["mat", "granit", "granit", "rempart", "granit", "granit", "granit", "rempart", "granit", "rempart", "mat"], tache=False)
    q = PORT + 7.6 * np.array([C(rad(16)), S(rad(16))]) - .52 * np.array([C(rad(16 - 139 / 43)), S(rad(16 - 139 / 43))]); s.ruban([*arc(PORT, 7.08, 29, 22, 2), q], [(0, FOND), (0, 9.3)], R, "rempart")
    for a, z, w, h in ((-172, 13.2, 1.4, 1.7), (-128, 13.2, .9, 1.1), (-60, 13., .9, 1.), (-12, 12.6, .9, 1.)): s.copie("jour", PORT + 7.6 * np.array([C(rad(a)), S(rad(a))]), z, rad(a), 1, w / .8, h)
    A = np.linspace(16, -240, 27); w = PORT - (1349.8, 1038.2); u = np.stack([np.cos(np.radians(A)), np.sin(np.radians(A))], 1); k = u @ w; t = np.sqrt(k * k - w @ w + 5.2 ** 2) - k - .03; V = [(*(PORT + u[i] * q), 18.32) for i in range(27) for q in (6.07, t[i])]; s.faces(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(26)], DALLE, "mat")      # la plate-forme va jusqu'au mur du puits, décalé vers l'ouest : un croissant restait vide
    s.ruban(arc((1349.8, 1038.2), 5.2, 60, -240, 30), [(0, 18.33), (0, 15.)], R, "rempart", tache=False); s.poly([(*p, 15.15) for p in arc((1349.8, 1038.2), 5.2, 0, 345, 24)], DALLE, "mat")
    sols(s, (18.33, [(1354.95, 1056.3), (1358.0, 1057.05), (1361.2, 1047.4), (1365.05, 1047.35), (1366.5, 1046.4), (1360.6, 1042.2), (1357., 1039.5), (1354.9, 1038.5), (1354.0, 1040.), (1354.5, 1041.6), (1358.6, 1043.6), (1359.2, 1045.2)]), (15.53, [(1347.6, 1053.7), (1355., 1056.3), (1359.2, 1045.2), (1358.5, 1042.6), (1350., 1040.), (1346.6, 1043.4), (1350.2, 1045.6)]))
    s.ruban([(1354.2, 1040.3), (1354.5, 1041.6), (1358.6, 1043.6), (1359.2, 1045.2), (1354.95, 1056.3)], [(0, 18.33), (0, 15.4)], R, "rempart", tache=False); s.ruban([(1358.36, 1056.95), (1361.5, 1047.2)], [(0, COUR), (0, 19.5), (-.6, 19.5), (-.6, 18.33)], [T, G, G], ["tuffeau", "granit", "granit"], tache=False); s.ruban([(1357.45, 1057.11), (1358.36, 1056.95)], [(0, COUR), (0, 19.5)], T, "tuffeau", tache=False)
    X = Rep((1361.35, 1058.2), (1364.95, 1047.2)); s.ruban([X.xy(-3.6), X.xy(0), X.xy(X.L)], [(0, COUR), (0, 10.8)], G, "granit", tache=False)            # la rampe du port et son mur
    for k in range(9): u0, u1 = X.L * k / 9, X.L * (k + 1) / 9; f = lambda u: np.interp(u, (0, X.L), (12.9, 19.2)); s.poly([X(u0, 0, 10.8), X(u1, 0, 10.8), X(u1, 0, f(u1)), X(u0, 0, f(u0))], G, "granit"); s.poly([X(u0, .55, f(u0)), X(u0, 0, f(u0)), X(u1, 0, f(u1)), X(u1, .55, f(u1))], G, "granit"); s.poly([X(u1, .55, 10), X(u0, .55, 10), X(u0, .55, f(u0)), X(u1, .55, f(u1))], G, "granit")
    s.poly([(1356.1, 1064.3, 9.65), (1359.6, 1064.3, 9.65), (1364.6, 1047.4, 18.3), (1361.2, 1047.4, 18.3)], DALLE, "mat")
    # courtine du sud, du port au Petit Gouvernement ; elle continue sous lui jusqu'à la tour de la Rivière. a : là où la rampe arrive ; le LiDAR suit le mur tout droit, crête à 19,4 m, 4 m plus loin, jusque dans la tour du Port
    a, b = np.array((1361.15, 1041.25)), np.array((1432.4, 1076.5)); K = Rep(b, a); zc = 1405.6; m0 = K.L * (b[0] - zc) / (b[0] - a[0]); bas = [(-.75, FOND), (-.75, 8.7)]
    s.ruban([b, a, K.xy(K.L + 4.6)], bas, R, "granit"); s.corbeaux([K.xy(0, .75), K.xy(K.L, .75)], 8.95, 1.25, "corbeau_nu", .8, .72); s.corbeaux([K.xy(K.L, .75), K.xy(K.L + 3.75, .75)], 8.95, 1.25, "corbeau_nu", .8, .72); s.ruban([b, a, K.xy(K.L + 4.1)], [(-.75, 8.7), (-.15, 8.9), (-.15, 17.4)], [SOMBRE, G], ["mat", "granit"], tache=False); s.ruban([b, K.xy(m0)], [(-.15, 17.4), (-.15, 17.6)], G, "granit", tache=False)
    s.ruban([K.xy(m0), a], [(-.15, 17.4), (.08, 17.75), (.08, 17.95), (0, 18.05), (0, 19.33), (-.9, 19.35), (-.9, 18.2), (-3.05, 18.25)], [G, G, G, G, G, G, DALLE], ["granit"] * 6 + ["mat"], tache=False)
    haut = [(-.15, 17.4), (.08, 17.75), (.08, 17.95), (0, 18.05), (0, 19.33), (-.9, 19.35), (-.9, 18.2)]; cour_ = [(-3.05, 18.25), (-3.05, 19.2), (-3.75, 19.2), (-3.75, COUR)]; ur, uf, up = 73.9, K.L + 4.1, m0 - 2.65      # ur : fin du parapet sur cour, ouvert devant la rampe (LiDAR) ; up : le pignon du Petit Gouvernement
    s.ruban([K.xy(m0), K.xy(m0 + (K.L - m0) * 6 / 7), K.xy(ur)], cour_, [G, G, T], "granit", tache=False); s.ruban([K.xy(ur), a], [(-3.05, 18.25), (-3.75, 18.25), (-3.75, COUR)], [DALLE, T], ["mat", "granit"], tache=False); bout(s, K.xy(ur), K.d, [(-3.75, -3.05, 18.25, 19.2)], G, "granit")
    s.ruban([a, K.xy(uf)], haut + [(-1.9, 18.3)], [G] * 6 + [DALLE], ["granit"] * 6 + ["mat"], tache=False); bout(s, K.xy(uf), K.d, [(-.9, 0, 18.2, 19.34)], G, "granit")
    s.ruban([K.xy(up), K.xy(m0)], haut + cour_, [G] * 6 + [DALLE, G, G, T], ["granit"] * 6 + ["mat"] + ["granit"] * 3, tache=False); bout(s, K.xy(up), -K.d, [(0, .9, 17.4, 19.34)], G, "granit")
    for u, z, w, h in ((m0 + 6, 13, .7, .8), (m0 + 15, 13, .7, .8), (m0 + 33, 13, .7, .8), (m0 + 40, 12, .9, 1.)): s.copie("jour", K.xy(u, .14), z, K.az + math.pi / 2, 1, w / .8, h)
    s.copie("porte", K.xy(m0 + 24.6, .74), 5.6, K.az + math.pi / 2, 1, .75, .8)
    # tour de la Rivière et courtine de l'est
    P = arc(RIV, 7.35, 76, -152 - 3 * 228 / 37, 41); s.ruban(P, [(-.6, FOND), (-.6, 8.9)], G, "granit"); s.corbeaux(arc(RIV, 6.75, 70, -150, 34), 9.05, 1.2, "corbeau_nu", .85, .74); s.ruban(P, [(-.6, 9.), (.02, 9.), (.02, 9.2), (0, 9.3), (0, 15.95), (.12, 16.05), (.12, 16.2), (0, 16.3), (0, 17.7)], [SOMBRE] + [G] * 7, ["mat"] + ["granit"] * 7, tache=False); s.ruban(arc(RIV, 7.35, 65, 65, 1) + P[2:], [(0, 17.7), (.2, 17.9), (.2, 19.2), (-.7, 19.22), (-.7, 18.2)], G, "granit", tache=False)      # le parapet s'arrête à celui de la courtine de l'est : le chemin de ronde passe (LiDAR)
    for a, z in ((-92, 10.6), (-62, 10.6), (-35, 10.5), (-8, 10.5), (14, 10.4), (32, 10.4)): s.copie("jour", RIV + 7.35 * np.array([C(rad(a)), S(rad(a))]), z, rad(a), 1, .85, .75)
    s.dans((1446.15, 1080.55, 0)); s.tour([(.1, 17.1), (.4, 17.5), (.72, 18.), (.8, 18.15), (.8, 19.5), (.9, 19.6), (.75, 19.75), (0, 19.8)], 10, G, "mat"); s.fin()                                                                 # échauguette
    a, b = np.array((1458.3, 1134.)), np.array((1441.8, 1085.35)); Q = Rep(a, b); s.ruban([a, b, Q.xy(Q.L + .7)], [(-.6, FOND), (-.6, 8.55)], G, "granit"); s.corbeaux([Q.xy(0, .6), Q.xy(Q.L, .6)], 9.05, 1.25, "corbeau_nu", .85, .74); s.ruban([a, b], [(-.6, 9.), (.02, 9.), (.02, 9.2), (0, 9.3), (0, 13.95), (.14, 14.05), (.14, 14.22), (0, 14.32), (0, 17.7), (.22, 17.9), (.22, 19.17), (-.68, 19.2), (-.68, 18.15), (-3.32, 18.12), (-3.32, 19.1), (-4.15, 19.1), (-4.15, COUR)], [SOMBRE] + [G] * 11 + [DALLE] + [G] * 3, ["mat"] + ["granit"] * 11 + ["mat"] + ["granit"] * 3, tache=False)
    s.ruban([a, b, Q.xy(Q.L + .7)], [(-.6, 8.55), (-.6, 9.)], G, "granit", tache=False)
    for u in (11.8, 19., 26., 32., 38.4):                             # croix potencées en relief
        s.dans((*Q.xy(u, 0), 0), Q.az + math.pi / 2); [bloc(s, 0, .1, y0, y1, z0, z1, G * .82, "granit") for y0, y1, z0, z1 in ((-.15, .15, 14.7, 17.1), (-.85, .85, 16.05, 16.35), (-.6, .6, 15.2, 15.45), (-.98, -.8, 15.85, 16.55), (.8, .98, 15.85, 16.55), (-.4, .4, 17.05, 17.25))]; s.fin()
    s.poly([(*p, 18.25) for p in [*arc(RIV, 6.7, 60, -150, 24), (1430.6, 1076.6), (1434.6, 1079.1), (1433.9, 1081.7), (1439.1, 1086.3), (1440.2, 1088.), (1443.6, 1087.4)]], DALLE, "mat"); s.ruban([(1433.9, 1081.5), (1439.3, 1086.6)][::1], [(.35, COUR), (.35, 19.2), (-.35, 19.2), (-.35, 18.2)], G, "granit", tache=False)
    # courtine du nord : parapet en glacis, chemin de ronde bas, châtelet au bout du pont
    P = [(1404.9, 1159.15), (1414.1, 1157.95), (1427.1, 1156.35)]; Q = [(1430.95, 1155.9), (1446.9, 1152.9), (1455.6, 1151.1)]; prof = [(.12, FOND), (.1, 5.4), (0, 6.), (0, 17.4), (-3.05, 19.3), (-3.05, 15.2), (-6.68, 15.32), (-6.68, 16.28), (-7., 16.28), (-7., COUR + .3)]; col = [G, G, G, G * .95, G, DALLE, G, G, G]; mm = ["granit"] * 5 + ["mat"] + ["granit"] * 3
    s.ruban(P, prof, col, mm); s.ruban(Q, prof, col, mm); s.ruban([P[-1], Q[0]], [(-3.05, 15.2), (-6.68, 15.32), (-6.68, 16.28), (-7., 16.28), (-7., COUR)], [DALLE, G, G, G], ["mat", "granit", "granit", "granit"], tache=False); s.ruban([(1433., 1155.35), (1450., 1152.15)], [(-.02, 9.9), (.03, 9.9)], G, "granit"); s.corbeaux([(1436., 1154.9), (1452.5, 1151.7)], 10.4, 1.3, sx=.55, h=.9)
    X = Rep(P[-1], Q[0]); W = [X.xy(0, 0), X.xy(X.L, 0), X.xy(X.L, 3.15), X.xy(0, 3.15)]                                                                      # châtelet
    for i, (a, b) in enumerate(zip(W, W[1:] + W[:1])): s.ruban([a, b], [(.08, 3. if i == 0 else 15.2), (.08, 19.4), (.08, 21.1)], [G, CREPI], ["granit", "mat"], tache=False); 
    s.poly([X(-.35, -.35, 20.95), X(-.35, 3.4, 23.2), X(X.L + .35, 3.4, 23.2), X(X.L + .35, -.35, 20.95)][::-1], PLOMB * 1.3, "mat"); [s.poly([X(u, -.08, 21.1), X(u, 3.23, 21.1), X(u, 3.23, 23.1)], CREPI, "mat") for u in (-.08, X.L + .08)]; s.poly([X(-.08, 3.23, 21.1), X(X.L + .08, 3.23, 21.1), X(X.L + .08, 3.23, 23.1), X(-.08, 3.23, 23.1)], CREPI, "mat")
    s.copie("porte", X.xy(X.L / 2, -.1), 8.85, X.az + math.pi / 2, 1, .82, .9); s.dans((*X.xy(X.L / 2, -.08), 0), X.az + math.pi / 2); bloc(s, 0, .1, -.95, .95, 13.8, 18.6, TUFFEAU * .82); [bloc(s, 0, .14, y - .12, y + .12, 13.4, 19., SOMBRE, faces="xyY") for y in (-1.35, 1.35)]; s.fin()
    # bastion Saint-Pierre
    P = [(1388.4, 1161.2), (1388.6, 1166.2), (1385., 1166.35), (1384.5, 1173.65), (1405.25, 1179.), (1402.75, 1162.1), (1404.85, 1161.6), (1404.95, 1159.05)]; s.ruban(P, [(.2, FOND), (.1, 5.2), (0, 6.), (0, 14.7), (.18, 14.85), (.18, 16.05)], G, "granit"); s.ruban(P[1:6], [(.18, 16.05), (-1.4, 16.02), (-2.1, 15.35)], G * .95, "granit"); s.ruban(P[5:], [(.18, 16.05), (.18, 19.2), (-1.2, 19.2)], G, "granit", tache=False)
    s.ruban(P[:2], [(.18, 16.05), (-1.2, 16.05), (-1.2, 15.3)], G, "granit", tache=False); sols(s, (15.33, [(1388.5, 1161.), (1388.6, 1166.), (1385.6, 1166.3), (1385.4, 1173.3), (1404.4, 1178.2), (1402.4, 1162), (1401.6, 1155.5), (1388.6, 1158.2)])); s.poly([(1401.2, 1161.8, 19.2), (1404.9, 1161.5, 17.6), (1404.95, 1159., 17.4), (1404.7, 1156.1, 19.3), (1401.3, 1156.5, 19.3)][::-1], G, "granit"); s.ruban([(1401.3, 1156.5), (1401.2, 1161.9)], [(0, 15.2), (0, 19.2)], G, "granit", tache=False); s.ruban([(1404.7, 1156.1), (1401.3, 1156.5)], [(0, 15.2), (0, 19.3)], G, "granit", tache=False)
    # courtine du nord-ouest, en demi-lune
    P = [(1344.75, 1138.6), (1345.35, 1141.), (1347.35, 1147.4), *arc((1368.64, 1141.32), 21.95, 163, 95, 16), (1388.5, 1161.2)]; s.ruban(P, [(.12, FOND), (.1, 5.3), (0, 6.), (0, 19.1), (-1.02, 19.15), (-1.02, 15.2), (-4.1, 15.15), (-4.1, 12.8)], [G, G, G, G, G, DALLE, G], ["granit"] * 5 + ["mat", "granit"]); s.ruban(P[:4], [(-4.1, 12.8), (-4.1, 10.)], G, "granit", tache=False)
    L = Rep((1367, 1163.1), (1388.5, 1161.2)); [s.copie("meurtriere", L.xy(u, -.01), 17.2, L.az + math.pi / 2, 1, .7, 1.2) for u in np.arange(2, 20, 2.6)]; [s.copie("meurtriere", np.array((1368.64, 1141.32)) + 21.96 * np.array([C(rad(a)), S(rad(a))]), 17.2, rad(a), 1, .7, 1.2) for a in range(102, 162, 7)]
    W = [((1344.1, 1139.2), 25.3), ((1345.45, 1143.), 23.2), ((1346.6, 1146.), 21.4), ((1347.9, 1149.), 19.15)]      # le mur de la demi-lune remonte vers la tour
    for (p, y), (q, y2) in zip(W, W[1:]): R = Rep(p, q); d = -.35; s.poly([R(R.L, d, 17), R(0, d, 17), R(0, d, y), R(R.L, d, y2)], G, "granit"); s.poly([R(0, d, y), R(0, 1.3, y), R(R.L, 1.3, y2), R(R.L, d, y2)], G, "granit"); s.poly([R(0, 1.3, 14), R(R.L, 1.3, 14), R(R.L, 1.3, y2), R(0, 1.3, y)], G, "granit")
    P = [(1342.6, 1137.6), (1344.3, 1139.9), (1347.2, 1138.7), (1347.7, 1135.7), (1345., 1134.8)]; s.poly([(*p, 23.4) for p in P], DALLE, "mat"); s.ruban([*P[1:4], (1348.4, 1136.02)], [(0, COUR), (0, 23.5)], G, "granit", tache=False)
    s.poly([(*p, 15.35) for p in ((1401.5, 1156.4), (1405.2, 1156.), (1405.2, 1152.3), (1403.2, 1151.2), (1401.7, 1153.))], DALLE, "mat")
    s.poly([(*p, 15.6) for p in ((1449., 1149.), (1459., 1148.5), (1459.4, 1144.), (1451.5, 1143.7))], DALLE, "mat"); s.ruban([(1459.4, 1143.9), (1451.6, 1143.6)], [(0, COUR), (0, 16.2), (-.5, 16.2), (-.5, 15.5)], G, "granit", tache=False)
    V = [(1452.4, 18.5), (1454.8, 19.3), (1458.4, 21.)]; [(s.poly([(x, 1146.9, z), (x2, 1146.9, z2), (x2, 1149.6, z2), (x, 1149.6, z)], DALLE, "mat"), s.poly([(x, 1146.9, 15.4), (x2, 1146.9, 15.4), (x2, 1146.9, z2), (x, 1146.9, z)], G, "granit")) for (x, z), (x2, z2) in zip(V, V[1:])]
    return s


# ---- la porte et le Grand Gouvernement
def pavillon(s, o, ang, uo, ue, lar, zb, zm, zf, chem, luc):         # haut comble en travers d'une tour : pignons à crochets, souches ; o : un point du faîte
    d = np.array([C(rad(ang)), S(rad(ang))]); R = Rep(np.array(o) + d * uo, np.array(o) + d * ue); l = lar; T = TUFFEAU; dz = .35 * (zf - zm) / l
    s.mur(R.xy(0, -l), R.xy(R.L, -l), zb, zm, T, baies=[(u, zm - 1.5, 1., 1.2, None) for u in ()]); s.mur(R.xy(R.L, l), R.xy(0, l), zb, zm, T)
    for u, k in ((0, 1), (R.L, -1)): V = [R(u, -l, zb), R(u, l, zb), R(u, l, zm), R(u, 0, zf), R(u, -l, zm)]; s.poly(V[::k], T, "tuffeau"); [s.rampant(R(u + k * .1, v * (l + .3), zm - dz * .8), R(u + k * .1, 0, zf + .35), .42, .2, 6) for v in (-1, 1)]
    for v in (-1, 1): s.pan(R(.2, v * (l + .35), zm - dz), R(R.L - .2, v * (l + .35), zm - dz), R(R.L - .2, 0, zf), R(.2, 0, zf)); s.ruban([R.xy(0, -l), R.xy(R.L, -l)] if v < 0 else [R.xy(R.L, l), R.xy(0, l)], [(0, zm - .45), (.22, zm - .3), (.22, zm - .12)], T * .95, "mat", tache=False)
    s.copie("pinacle_", R.xy(.1), zf + .3, 0) if False else s.epi(R.xy(.1), zf + .5, 1.3, TUFFEAU * .7)
    for u, a, b, z in chem: s.souche(R.xy(u), zf - 1.8, z, a, b, R.az)
    for v, u, q, z in luc: s.copie("lucarne_ouest", R.xy(u, v * l), z, R.az - v * math.pi / 2, q, q, q * 1.05)
    s.mur(R.xy(0, l), R.xy(0, -l), zb, zb + .1, T); return R


GG = Rep((1355.51, 1132.), (1341.22, 1097.53)); GZ = lambda x, y: .1272 * x - .0540 * y - 76.96


def gouvernement():
    s = Ch("chateau_grand_gouvernement"); T = TUFFEAU; G = GG; u0, u1 = -.95, 37.45
    N = lambda u, z, w, h, t="croisee": (u - u0, z, w, h, t); fen = [N(u, 16.3, 1.55, 3.7) for u in (1.35, 6.75, 20.9)] + [N(u, 16.3, 1.7, 3.9) for u in (24.8, 31.75)] + [N(37.2 - .55, 16.3, .9, 3.7, "demie")] + [N(u, 22.9, 1.55, 2.9) for u in (1.35, 6.75, 20.9)] + [N(24.8, 22.9, 1.7, 3.1), N(31.75, 22.55, 1.9, 3.4), N(36.65, 22.55, .9, 3.2, "demie"), N(13.75, 22.95, 1.6, 2.9)] + [N(33.4, 10.9, 1.2, 1.7, "croisee"), N(29.6, 9.95, 1.5, 2.9, False), N(34.8, 9.95, 1.4, 2.9, False)]
    a, b = G.xy(u0), G.xy(u1); s.mur(a, G.xy(u1 + .9), COUR, 28.2, T, baies=fen); [s.copie("porte", G.xy(u, -.01), 9.95, G.az + math.pi / 2, 1, w / 2.2, 2.9 / 3.6) for u, w in ((29.6, 1.5), (34.8, 1.4))]; s.ruban([a, b], [(0, 28.1), (.12, 28.2), (.18, 28.45), (.42, 28.55), (.42, 28.72)], T, "mat", tache=False); s.ruban([G.xy(u0), G.xy(22.6)], [(0, 25.75), (.09, 25.78), (.09, 25.98), (0, 26.)], T * .95, "mat", tache=False); s.ruban([a, b], [(0, 15.1), (.08, 15.12), (.08, 15.3), (0, 15.35)], T * .95, "mat", tache=False)
    # le comble brisé, ses versants et ses lucarnes
    s.pan(G(u0, -.45, 28.7), G(u1, -.45, 28.7), G(u1, .43, 29.42), G(u0, .43, 29.42)); s.pan(G(u0, .43, 29.42), G(u1, .43, 29.42), G(u1, 5., 37.9), G(u0, 5., 37.9)); s.pan(G(u0, 5., 37.9), G(21.6, 5., 37.9), G(21.6, 7.65, 33.2), G(u0, 7.65, 33.2)); u2, u3 = 40.9, 43.6; s.pan(G(u1, .43, 29.42), G(u2, .43, 29.42), G(u2, 5., 37.9), G(u1, 5., 37.9)); s.pan(G(21.6, 5.0, 37.9), G(u2, 5.0, 37.9), G(u2, 10.08, 28.85), G(21.6, 10.08, 28.85)); s.pan(G(21.6, 10.08, 28.85), G(u3, 10.08, 28.85), G(u3 + .6, 14.35, 25.45), G(21.6, 14.35, 25.45)); s.poutre(G(u0, 5., 37.95), G(u2, 5., 37.95), .3, PLOMB, "mat", h=.12)
    s.poly([G(u0, 0, 28), G(u0, 7.65, 28.), G(u0, 7.65, 33.2), G(u0, 5, 38.1), G(u0, .43, 29.6), G(u0, 0, 28.8)], T, "tuffeau"); s.mur(G.xy(u0, 8.2), G.xy(u0), COUR, 28., T, baies=[(3.3, 17., 1.3, 2.7, "croisee"), (3.3, 23., 1.3, 2.6, "croisee")]); s.rampant(G(u0 + .1, .3, 29.4), G(u0 + .1, 5, 38.2), .4, .2, 6); s.rampant(G(u0 + .1, 7.7, 33.4), G(u0 + .1, 5, 38.2), .4, .2, 3); s.poly([G(u2, .4, 28.8), G(u2, 10, 28.8), G(u2, 5, 38.1)], T, "tuffeau"); s.rampant(G(u2 - .1, 10.1, 29.1), G(u2 - .1, 5, 38.2), .4, .2, 6)
    for u in (1.35, 6.75, 20.6): s.copie("lucarne_pierre", G.xy(u, -.02), 27.7, G.az + math.pi / 2)
    for u, q in ((24.9, .84), (31.75, .8), (36.6, .74)): s.copie("lucarne", G.xy(u, 0), 27.75, G.az + math.pi / 2, .8, q * .95, q)
    for x, y, z, a, b_ in ((1344.45, 1119.2, 40.1, 1.9, 1.3), (1339.85, 1107.6, 40.1, 2., 1.5), (1335.8, 1096.45, 40.1, 1.8, 1.5)): s.souche((x, y), 34.5, z, a, b_, G.az + math.pi / 2)
    s.souche((1333.3, 1102.3), 27.8, 37.05, 1., 1.6, G.az + math.pi / 2)
    # avant-corps de la cour : perron à deux volées, porche bombé, fronton cintré (LiDAR)
    c, w = 13.75, 2.85; s.mur(G.xy(c - w, -.28), G.xy(c + w, -.28), 15.4, 28.6, T, baies=[(w, 22.95, 1.6, 2.9, "croisee"), (w, 15.45, 1.9, 3.6, False)]); s.copie("porte", G.xy(c, -.29), 15.42, G.az + math.pi / 2, 1, .87, 1.); [s.poly([G(c + k * w, -.28, 15.4), G(c + k * w, 0, 15.4), G(c + k * w, 0, 28.6), G(c + k * w, -.28, 28.6)], T, "tuffeau") for k in (-1, 1)]
    A = np.linspace(-1, 1, 11); F = [(c + w * 1.05 * x, 28.62 + 1.6 * math.sqrt(max(0, 1 - (x * .92) ** 2)) - 1.6 * math.sqrt(1 - .92 ** 2)) for x in A]; s.poly([G(u, -.3, z) for u, z in F], T, "tuffeau")
    for (p, z), (q, y) in zip(F, F[1:]): s.poly([G(p, -.62, z + .12), G(q, -.62, y + .12), G(q, 1.6, y + .5), G(p, 1.6, z + .5)], PLOMB, "mat"); s.poly([G(p, -.62, z - .16), G(q, -.62, y - .16), G(q, -.62, y + .12), G(p, -.62, z + .12)], T, "mat"); s.poly([G(p, -.62, z - .16), G(q, -.62, y - .16), G(q, -.28, y - .16), G(p, -.28, z - .16)], T * .8, "mat")
    s.ruban([G.xy(c - w, -.28), G.xy(c + w, -.28)], [(0, 28.3), (.3, 28.42), (.3, 28.6), (0, 28.62)], T, "mat", tache=False); s.dans(G(c, -.3, 26.9), G.az + math.pi / 2); bloc(s, 0, .16, -.8, .8, 0, 1.4, T * .93); s.fin()
    P = [(c + 2.75 * x, 20.25 + 2.15 * math.sqrt(max(0, 1 - x * x * .93))) for x in A]                                                                                            # porche : toit bombé sur quatre appuis
    for (p, z), (q, y) in zip(P, P[1:]): s.poly([G(p, -2., z), G(q, -2., y), G(q, -.2, y), G(p, -.2, z)], PLOMB * .9, "mat"); s.poly([G(p, -2., z - .3), G(q, -2., y - .3), G(q, -2., y), G(p, -2., z)], T, "mat"); s.poly([G(p, -1.98, z - .3), G(q, -1.98, y - .3), G(q, -.2, y - .3), G(p, -.2, z - .3)], T * .7, "mat")
    for u in (c - 2.5, c + 2.5): s.dans(G(u, -1.8, 15.4), G.az); s.boite((0, 0, 0), (.42, .42, 4.8), T, "tuffeau", dessous=False); s.boite((0, 0, 4.55), (.56, .56, .3), T); s.fin()
    e = 2.25; s.ruban([G.xy(c - 2.8), G.xy(c - 2.8, -e), G.xy(c + 2.8, -e), G.xy(c + 2.8)], [(0, COUR), (0, 15.4)], T, "tuffeau", tache=False); s.poly([G(c - 2.8, 0, 15.4), G(c + 2.8, 0, 15.4), G(c + 2.8, -e, 15.4), G(c - 2.8, -e, 15.4)], DALLE, "mat"); s.copie("porte", G.xy(c, -e - .02), 10., G.az + math.pi / 2, 1, .9, .85); balustrade(s, [G.xy(c - 2.8, -e), G.xy(c + 2.8, -e)], 15.4)
    for k in (-1, 1):
        p, q = c + k * 2.8, c + k * 11.6; n = 24
        for i in range(n):                                          # marches
            a, b = p + (q - p) * i / n, p + (q - p) * (i + 1) / n; z = 15.25 - (15.25 - 10.95) * (i + .5) / n; z2 = z - 4.3 / n; s.poly([G(a, 0, z), G(b, 0, z), G(b, -e, z), G(a, -e, z)], DALLE, "mat"); s.poly([G(b, 0, z), G(b, -e, z), G(b, -e, z2), G(b, 0, z2)], DALLE * .85, "mat")
        V = [G(p, -e, COUR), G(q, -e, COUR), G(q, -e, 11.1), G(p, -e, 15.45)]; s.poly(V if k > 0 else V[::-1], T, "tuffeau"); s.poly([G(q, 0, COUR), G(q, -e, COUR), G(q, -e, 10.95), G(q, 0, 10.95)], T, "tuffeau"); s.poly([G(q, 0, 10.6), G(q, -e, 10.6), G(q + k * 1.5, -e, 10.1), G(q + k * 1.5, 0, 10.1)], DALLE, "mat"); s.poutre(G(p, -e + .1, 16.3), G(q, -e + .1, 11.95), .3, T, "mat", h=.18)
        for i in range(18): f = (i + .5) / 18; u, z = p + (q - p) * f, 15.4 - 4.35 * f; s.poutre(G(u, -e + .1, z), G(u, -e + .1, z + .85), .13, T, "mat")
        s.dans(G(q, -e + .1, 10.9), G.az); s.boite((0, 0, 0), (.4, .4, 1.4), T); s.fin()
    # les deux pavillons des tours, l'appentis d'ardoise qui les ceint
    PN = pavillon(s, (1340.5, 1133.05), -20.8, -5.3, 5.2, 3.75, 25.5, 32.4, 39.45, ((.9, 1.4, 1.9, 42.7), (9.6, 1.3, 1.9, 42.6)), ((1, 5.4, .72, 31.),)); PS = pavillon(s, (1333.2, 1115.2), -29.5, -5.05, 5., 3.8, 25.5, 32.4, 39.5, ((.95, 1.5, 2., 42.7), (9.4, 1.3, 1.5, 42.7)), ((1, 5.2, .72, 31.),))
    for c, R, a0, a1 in ((O_NORD, PN, 262, 20), (O_SUD, PS, 283, 72)):
        P = np.array(arc(c, 8.1, a0, a1, 25)); d, r = R.d, R.r; o = R.o; L = []
        for p in P: w = p - o; u, v = w @ d, w @ r; L.append((u, v))
        def dedans(u, v):                                           # là où l'appentis touche les murs du pavillon : son rectangle, suivi depuis le centre
            uu, vv = np.clip(u, 0, R.L), np.clip(v, -3.75, 3.75); return R.xy(uu, vv), math.hypot(u - uu, v - vv)
        for (p, x), (q, y) in zip(zip(P, L), zip(P[1:], L[1:])): (a, da), (b, db) = dedans(*x), dedans(*y); s.poly([(*p, 25.55), (*a, 25.55 + .755 * da), (*b, 25.55 + .755 * db), (*q, 25.55)] if np.hypot(*(a - b)) > .05 else [(*p, 25.55), (*a, 25.55 + .755 * da), (*q, 25.55)], ARDOISE * 1.12, "ardoise") if not (c is O_NORD and R is PN and math.degrees(math.atan2(*(p - c)[::-1])) % 360 < 85) else [s.poly(V, ARDOISE * 1.12, "ardoise") for m1, m2 in (((np.array(p) * .45 + a * .55), (np.array(q) * .45 + b * .55)),) for V in ([(*p, 25.7), (*m1, 26.3), (*m2, 26.3), (*q, 25.7)], [(*m1, 26.3), (*a, 25.55 + .72 * da), (*b, 25.55 + .72 * db), (*m2, 26.3)])]
    P = [G.xy(u0, 7.65), G.xy(21.6, 7.65), (1339.2, 1112.2), (1334., 1115.2), (1336., 1121.2), (1337.4, 1125.), (1338.4, 1128.4), (1340.8, 1132.4), (1346., 1131.)]; s.poly([(*p, GZ(*p)) for p in P], PLOMB, "mat"); s.poly([G(21.6, 5., 37.9), G(21.6, 10.08, 28.85), G(21.6, 7.65, 33.2)], T, "tuffeau")
    s.mur(G.xy(21.6, 10.4), G.xy(21.6, 7.4), 27., 33.2, T); s.mur(G.xy(u0, 12.2), G.xy(u0, 7.), 24., 33., T)
    # contre la tour du sud, l'appentis, la terrasse et le mur de la porte laissaient un trou de 7 m2 vu du ciel ; une fente de 1 m au nord (cotes du LiDAR)
    Q = [((1334.6, 1123.83), (1332.41, 1119.95), 28.91), ((1335.65, 1123.41), (1333.39, 1119.4), 29.02), ((1336.63, 1122.85), (1334.37, 1118.85), 29.02)]; [s.poly([(*p, 25.55), (*a, z), (*b, y), (*q, 25.55)], ARDOISE * 1.12, "ardoise") for (p, a, z), (q, b, y) in zip(Q, Q[1:])]
    E_ = [(1334.75, 1118.65), (1334.9, 1120.9), (1334.53, 1122.35)]; s.ruban(E_, [(0, 26.5), (0, 32.5)], T, "tuffeau", tache=False)
    for P in ([*E_[:2], E_[2], (1336.1, 1121.75), (1336., 1121.2), (1335.15, 1118.6)], [(1345.3, 1130.6), (1346., 1131.), (1348.85, 1135.85), (1346.9, 1135.5)]): s.poly([(*p, GZ(*p)) for p in P], PLOMB, "mat")
    U = [((1329.6, 1095.95), (1329.9, 1098.3), 28.45), ((1331.3, 1095.95), (1331.3, 1098.), 29.5), ((1334.4, 1095.95), (1334.4, 1096.7), 34.5)]; [s.pan((*p, z), (*q, y), (*b, y), (*a, z)) for (p, a, z), (q, b, y) in zip(U, U[1:])]; s.poly([(*U[1][0], 29.5), (*U[2][0], 29.5), (*U[2][0], 34.5)], T, "tuffeau")      # le bas du grand toit, au-dessus de la tour des Jacobins : 6 m2 manquaient (LiDAR)
    # le châtelet d'entrée entre les tours : bas de granit, haut de tuffeau à fronton, campanile
    X = Rep((1334.6, 1122.55), (1336.4, 1127.55)); s.ruban([X.xy(0, .9), X.xy(X.L, .9)], [(0, FOND), (0, 22.4)], REMPART, "rempart"); s.corbeaux([X.xy(0, .9), X.xy(X.L, .9)], 22.4, 1.02, sx=1.3); s.mur(X.xy(-.2), X.xy(X.L + .2), 22.4, 33.2, T, baies=[(X.L / 2 + .2, 24.2, 1.5, 2.9, "croisee"), (X.L / 2 + .2, 30., .9, .8, "croisee")]); s.ruban([X.xy(-.2), X.xy(X.L + .2)], [(-.9, 22.4), (.06, 22.4), (.06, 22.7), (0, 22.75)], [SOMBRE, T, T], "mat", tache=False)
    for z in (32.6,): s.ruban([X.xy(-.35, 3.), X.xy(-.35), X.xy(X.L + .35), X.xy(X.L + .35, 3.)], [(0, z), (.3, z + .25), (.3, z + .55), (0, z + .6)], T, "mat", tache=False)
    F = [(X.L * f, 33.2 + 1.5 * math.sqrt(max(0, 1 - (2 * f - 1) ** 2 * .9)) - .35) for f in np.linspace(0, 1, 11)]; s.poly([X(0, .02, 33.1)] + [X(u, .02, z) for u, z in F] + [X(X.L, .02, 33.1)], T, "tuffeau")
    for (p, z), (q, y) in zip(F, F[1:]): s.poly([X(p, -.22, z), X(q, -.22, y), X(q, 1.2, y + .1), X(p, 1.2, z + .1)], T, "mat"); s.poly([X(p, -.22, z - .2), X(q, -.22, y - .2), X(q, -.22, y), X(p, -.22, z)], T, "mat")
    m = X.xy(X.L / 2 - .4, 3.5); W = [X.xy(-.3, .3), X.xy(X.L + .3, .3), X.xy(X.L + .3, 8.4), X.xy(-.3, 8.4)]; H = [m + (np.array(p) - m) * .30 for p in W]
    for i in range(4): j = (i + 1) % 4; s.pan((*W[i], 33.15), (*W[j], 33.15), (*H[j], 34.75), (*H[i], 34.75))
    s.poly([(*p, 34.75) for p in H], PLOMB, "mat"); s.mur(X.xy(-.2, 6.), X.xy(-.2), 27., 33.2, T); s.mur(X.xy(X.L + .2), X.xy(X.L + .2, 6.), 27., 33.2, T)
    s.dans((*m, 0)); s.tour([(1.5, 34.6), (1.5, 35.9), (1.65, 36.), (1.65, 36.2), (1.25, 36.3), (1.25, 36.5), (1.05, 36.6)], 8, T, "mat", rond=False); [s.poutre((.88 * C(a), .88 * S(a), 36.5), (.88 * C(a), .88 * S(a), 39.6), .2, T, "mat") for a in np.arange(8) * math.pi / 4]; s.tour([(.35, 36.6), (.55, 37.6), (.7, 38.0), (.1, 38.4)], 8, FER, "metal"); s.tour([(.9, 39.4), (1.25, 39.6), (1.25, 39.85), (1.2, 40.6), (.85, 41.3), (.35, 41.8), (.2, 42.6), (.05, 43.4)], 8, PLOMB * .75, "mat"); s.fin(); s.epi(m, 43.3, 1.9)
    for u in (-.1, X.L + .1): s.dans(X(u, .1, 33.7), X.az); s.boite((0, 0, 0), (.45, .45, .6), T); s.boite((0, 0, .6), (.16, .16, 1.), T * .8); s.boite((0, 0, 1.), (.6, .14, .16), T * .8); s.fin()
    s.copie("passage", X.xy(X.L / 2, .88), 10.2, X.az + math.pi / 2, 1, 1.25, 1.1); s.dans((*X.xy(X.L / 2, .9), 0), X.az + math.pi / 2); [bloc(s, .0, .03, y - .12, y + .12, 14.8, 19.2, SOMBRE * .7, faces="x") for y in (-1.75, 0., 1.4)]; s.fin()
    # le bas-côté entre l'aile, les Jacobins et la Couronne d'or (toits bas et verrière)
    P = [(1326.9, 1095.3), (1329.6, 1096.), (1335.4, 1095.6), (1337.7, 1095.2), (1337.7, 1091.7), (1330.4, 1091.8), (1329.4, 1093.6)]; s.poly([(*p, 29.5) for p in P], PLOMB, "mat"); s.ruban([P[5], P[6], P[0], P[1]], [(0, 23.4), (0, 29.5)], T, "tuffeau", tache=False); s.poly([(1330.8, 1095.8, 30.7), (1334.4, 1095.9, 31.1), (1334.4, 1093., 31.1), (1330.8, 1093., 30.7)], lin((150, 178, 168)), "verre"); s.ruban([(1330.8, 1093.), (1330.8, 1095.8), (1334.4, 1095.9), (1334.4, 1093.), (1330.8, 1093.)], [(0, 29.4), (0, 30.8)], PLOMB, "mat", tache=False)
    return s


# ---- la Couronne d'or et le Grand Logis
GL = Rep((1348.9, 1087.17), (1357.86, 1057.02))


def logis():
    s = Ch("chateau_grand_logis"); T = TUFFEAU; G = GL; H, W = 31.35, 11.69; bz = (4.45, 10.95, 15.7, 20.65, 25.25); lg = (2.0, 1.25, 1.35, 1.25, 1.9)
    fen = [(u, 18.3, w, 3.3, "croisee" if w > 1.5 else "demie") for u, w in zip(bz, lg)] + [(u, 23.25, w, 2.95, "croisee" if w > 1.5 else "demie") for u, w in zip(bz, lg)] + [(4.8, 10.75, 1.7, 2.1, "croisee"), (20.4, 10.7, 1.3, 2.1, "demie"), (9., 9.8, 1.5, 3.3, False), (25., 9.8, 1.4, 3., False), (15.7, 14.3, 1., 1.4, "demie"), (2.8, 13.6, .7, .9, "demie"), (11.5, 13.9, 1., 1.6, "demie")]
    s.mur(G.xy(-.7), G.xy(H), COUR, 29.7, T, baies=[(u + .7, *q) for u, *q in fen]); [s.copie("porte", G.xy(u, -.01), 9.75, G.az + math.pi / 2, 1, w / 2.2, h / 3.6) for u, w, h in ((9., 1.5, 3.3), (25., 1.4, 3.))]
    for u, w in zip(bz, lg): s.dans((*G.xy(u), 0), G.az + math.pi / 2); bloc(s, 0, .14, -w / 2 - .5, w / 2 + .5, 27.55, 27.72, T * .96); bloc(s, 0, .1, -w / 2 - .3, w / 2 + .3, 27.72, 29.5, T, "tuffeau", "xyY"); [bloc(s, .1, .16, y - .32, y + .32, 28., 29.3, T * .86) for y in (-w * .3, w * .3)]; s.fin()                                   # tables armoriées sous les lucarnes
    s.ruban([G.xy(0), G.xy(H)], [(0, 29.4), (.12, 29.5), (.2, 29.8), (.42, 29.95), (.42, 30.2), (0, 30.25)], T, "mat", tache=False); s.ruban([G.xy(0), G.xy(H)], [(0, 17.75), (.1, 17.78), (.1, 17.98), (0, 18.)], T * .95, "mat", tache=False)
    s.dans((*G.xy(28.), 0), G.az + math.pi / 2); P = [(0, -.8), (.42, -.55), (.42, .55), (0, .8)]; s.anneaux([[(x * f, y * f, z) for x, y in P] for z, f in ((13.4, .15), (14.4, 1), (27.4, 1), (28.4, .3))], T, "tuffeau", ferme=False, rond=False); s.fin()                                                             # garde-robe en saillie
    s.mur(G.xy(H, W), G.xy(1.2, W), 23., 28.6, T, baies=[(H - 25.4 + .0, 27.0, .1, .1, None)][:0]); L = Rep(G.xy(H, W), G.xy(1.2, W)); [s.copie("meurtriere", L.xy(H - u, -.01), 27.3, L.az + math.pi / 2, 1, .8, 1.) for u in (6.6, 12.4, 18.2, 23.2, 28.6)]; s.ruban([G.xy(H, W), G.xy(1.2, W)], [(0, 28.3), (.2, 28.45), (.2, 28.62)], T, "mat", tache=False)
    s.pan(G(.9, -.4, 30.2), G(H, -.4, 30.2), G(H, 1.4, 32.05), G(.9, 1.4, 32.05)); s.pan(G(.9, 1.4, 32.05), G(H, 1.4, 32.05), G(H, 5.45, 39.78), G(.9, 5.45, 39.78)); s.pan(G(.9, 5.45, 39.78), G(H, 5.45, 39.78), G(H, 9.86, 31.17), G(.9, 9.86, 31.17)); s.pan(G(.9, 9.86, 31.17), G(H, 9.86, 31.17), G(H, 12.05, 28.72), G(.9, 12.05, 28.72)); s.poutre(G(1, 5.45, 39.82), G(H, 5.45, 39.82), .32, PLOMB, "mat", h=.12)
    for u, k in ((H, 1), (.9, -1)):
        V = [G(u, 0, 15.2 if k > 0 else 28), G(u, 0, 30.2), G(u, 1.4, 32.2), G(u, 5.45, 40.05), G(u, 9.86, 31.4), G(u, W, 28.7), G(u, W, 15.2 if k > 0 else 23)]; s.poly(V[::-k], T, "tuffeau")
        for a, b, n in (((0, 30.2), (1.4, 32.35), 2), ((1.4, 32.35), (5.45, 40.2), 8), ((9.86, 31.55), (5.45, 40.2), 8), ((W, 28.9), (9.86, 31.55), 2)): s.rampant(G(u - k * .12, *a), G(u - k * .12, *b), .44, .22, n)
    Z = Rep(G.xy(H, 0), G.xy(H, W)); [s.copie(t, Z.xy(v, -.01), z, Z.az + math.pi / 2, 1, a, b) for v, z, t, a, b in ((3.6, 20.6, "jour", 1.4, 1.7), (7.6, 25.4, "jour", 1.4, 1.8), (3.6, 25.4, "jour", 1.4, 1.8), (5.45, 32., "jour", 1., 1.4))]
    for u in bz: s.copie("lucarne", G.xy(u), 31.5, G.az + math.pi / 2, 1., 1.12, 1.03)
    for u, q in ((3.3, .72), (9.7, 1.), (15.3, .72), (21.1, 1.), (25.2, 1.)): s.copie("lucarne_ouest", G.xy(u, W), 28.1, G.az - math.pi / 2, 1, q, .92)
    for x, y, z in ((1347.4, 1072.2, 43.5), (1348.4, 1069., 43.5), (1351.6, 1056.8, 43.4), (1344., 1085.2, 45.6)): s.souche((x, y), 36.5, z, 2.1, 1.25, G.az + math.pi / 2)
    # la tour de la Couronne d'or : deux cages d'escalier, entre elles les loges à l'italienne
    M = [(1337.7, 1092.3), (1337.7, 1095.2), (1338.6, 1096.2), (1340.7, 1096.95), (1341.1, 1096.1), (1341.15, 1095.1), (1345.05, 1092.2), (1346.0, 1092.35), (1346.35, 1091.45), (1347.85, 1090.95), (1348.65, 1091.05), (1349.35, 1087.55), (1348.4, 1086.7), (1347., 1085.2), (1343.3, 1085.7), (1342.8, 1091.), (1341., 1091.9), (1339., 1091.5)]
    for i, (a, b) in enumerate(zip(M, M[1:] + M[:1])):
        dehors = 2 <= i <= 10; R = Rep(a, b); q = []
        if i == 5:                                                  # façade diagonale : fenêtres, puis deux étages de loges (planchers à 29,4 et 35,3 m au LiDAR)
            q = [(R.L * f, z, 1.15, 2.6, "demie") for f in (.27, .73) for z in (17.2, 22.9)] + [(R.L / 2, 9.85, 1.6, 3.2, False)] + [(R.L / 2, z, R.L - .9, h, None) for z, h in ((29.45, 4.6), (35.4, 3.9))]
        elif i in (3, 8, 9, 10): q = [(R.L / 2, z, min(R.L * .5, 1.), 1.9, "demie") for z in (13.2, 18.6, 24., 29.6, 34.6)] if R.L > .9 else []
        s.mur(a, b, COUR if dehors else 28., 40., T, baies=q)
        if i == 5:
            s.copie("porte", R.xy(R.L / 2, -.01), 9.8, R.az + math.pi / 2, 1, .72, .88)
            for z, h in ((29.45, 4.6), (35.4, 3.9)):
                n = 3; l = (R.L - .9) / n; s.poly([R(.45, 1.5, z), R(R.L - .45, 1.5, z), R(R.L - .45, 1.5, z + h), R(.45, 1.5, z + h)][::-1], T * .5, "tuffeau"); s.poly([R(.45, 0, z), R(R.L - .45, 0, z), R(R.L - .45, 1.5, z), R(.45, 1.5, z)], DALLE * .8, "mat"); s.poly([R(.45, 0, z + h), R(R.L - .45, 0, z + h), R(R.L - .45, 1.5, z + h), R(.45, 1.5, z + h)][::-1], T * .4, "mat"); [s.poly([R(u, 0, z), R(u, 1.5, z), R(u, 1.5, z + h), R(u, 0, z + h)], T * .6, "mat") for u in (.45, R.L - .45)]
                for k in range(n):                                  # arcades en plein cintre sur colonnettes
                    u = .45 + l * (k + .5); r = l / 2 - .13; za = z + h - .35 - r; A = [math.pi - math.pi * j / 10 for j in range(11)]; P = [(u + r * C(a_), za + r * S(a_)) for a_ in A]; top = z + h + .02
                    s.faces([R(x, .02, y) for x, y in P] + [R(x, .02, top) for x, _ in P], [(j, j + 11, j + 12, j + 1) for j in range(10)], T, "tuffeau"); s.faces([R(x, .02, y) for x, y in P] + [R(x, .32, y) for x, y in P], [(j, j + 1, j + 12, j + 11) for j in range(10)], T * .7, "mat"); [s.poly([R(p, .02, za), R(p2, .02, za), R(p2, .02, top), R(p, .02, top)][::-1], T, "tuffeau") for p, p2 in ((u - l / 2, u - r), (u + r, u + l / 2))]
                for k in range(n + 1): u = .45 + l * k; s.dans(R(u, .17, z)); s.tour([(.17, 1.), (.13, 1.1), (.12, h - .75 - (l / 2 - .13)), (.2, h - .35 - (l / 2 - .13))], 8, T, "mat"); s.boite((0, 0, 0), (.36, .36, 1.), T); s.fin()
                balustrade(s, [R.xy(.45, -.02), R.xy(R.L - .45, -.02)], z, .95); s.ruban([a, b], [(0, z - .45), (.22, z - .3), (.22, z - .08), (0, z)], T, "mat", tache=False)
    s.ruban(M[2:12], [(0, 28.9), (.12, 29.), (.12, 29.2), (0, 29.3)], T, "mat", tache=False); s.ruban(M + M[:1], [(0, 39.3), (.15, 39.4), (.3, 39.75), (.3, 40.05), (-.1, 40.1)], T, "mat", tache=False); s.poly([(*p, 40.08) for p in M], PLOMB, "mat"); s.corbeaux(M[2:12], 39.6, .8, "corbeau", .6, .45); balustrade(s, [np.array(p) for p in M + M[:1]], 40.1, 1.05)
    c = np.array((1339.7, 1094.)); s.dans((*c, 0)); s.tour([(1.45, 40.), (1.45, 42.4)], 8, T, "tuffeau", rond=False); s.tour([(1.45, 42.2), (1.75, 42.6), (1.75, 42.9)], 8, T, "mat", rond=False); s.fin(); s.fleche(c, [(1.85, 42.85), (1.45, 43.5), (.5, 46.8), (.0, 48.7)], 8); s.epi(c, 48.4, 1.)
    c = np.array((1346., 1088.4)); s.dans((*c, 0)); s.tour([(2.05, 40.), (2.05, 42.6)], 8, T, "tuffeau", rond=False); s.tour([(2.05, 42.3), (2.35, 42.7), (2.35, 43.)], 8, T, "mat", rond=False); s.fin(); s.fleche(c, [(2.5, 42.95), (1.9, 44.), (.7, 49.8), (.0, 53.)], 8); s.epi(c, 52.6, 1.5); [s.copie("jour", c + (2.05 * C(rad(22.5)) + .01) * np.array([C(a), S(a)]), 40.9, a, 1, .8, 1.1) for a in np.arange(8) * math.pi / 4 + math.pi / 8]
    s.souche((1347.6, 1087.), 40., 45.6, 1., 2., rad(-52)); s.dans((*c, 0)); s.fin()
    s.dans((1336.3, 1092., 0), -.1); s.boite((0, 0, 29.), (2.5, 1.2, 6.2), T, "tuffeau", dessous=False); s.fin()
    # le corps en travers, du logis à la tour des Jacobins
    d = np.array((.9744, .2247)); X = Rep((1331.3, 1086.75), np.array((1331.3, 1086.75)) + d * 11.6); s.pan(X(0, -5.6, 28.9), X(X.L, -5.6, 28.9), X(X.L, 0, 37.), X(0, 0, 37.)); s.pan(X(0, 0, 37.), X(X.L, 0, 37.), X(X.L, 3.6, 31.6), X(0, 3.6, 31.6)); s.pan(X(0, 3.6, 31.6), X(X.L, 3.6, 31.6), X(X.L, 5.9, 30.1), X(0, 5.9, 30.1)); s.poly([X(0, -5.4, 23.6), X(0, 5.6, 23.6), X(0, 5.6, 30.2), X(0, 3.6, 31.7), X(0, 0, 37.2), X(0, -5.4, 29.1)], T, "tuffeau"); s.mur(X.xy(X.L - 2, 5.5), X.xy(0, 5.5), 23.3, 30.2, T, baies=[(3.2, 25.6, 1., 1.6, "demie"), (6.5, 25.6, 1., 1.6, "demie")]); s.mur(X.xy(0, -5.4), X.xy(X.L, -5.4), 27., 29., T)
    [s.rampant(X(.12, *a), X(.12, *b), .4, .2, n) for a, b, n in (((-5.6, 29.1), (0, 37.3), 7), ((3.6, 31.8), (0, 37.3), 4))]; s.copie("croisee", X.xy(-.01, 0), 27.4, X.az + math.pi, 1, .8, .7); s.souche((1331.9, 1087.2), 34., 38.2, 1.1, 2., X.az)
    return s


# ---- le Harnachement
def harnachement():
    s = Ch("chateau_harnachement"); H = Rep((1445.68, 1135.01), (1430.88, 1091.54)); L, W = H.L, 18.5; c = CREPI; ax = [2.55, 5.95, 9.25, 12.5, 15.95, 19.25, 26.85, 30.3, 33.7, 37., 40.4, 43.6]; ld = [5.9, 9.15, 12.4, 15.7, 30.2, 33.6, 36.85, 40.15]
    def face(a, b, ax, porte): s.mur(a, b, COUR, 25., c, "mat", [(u, 15.95, 1.9, 6.1, "harnais") for u in ax] + [(u, 10.8, 1.6, 2.9, "harnais_bas") for u in ax if u not in porte] + [(L / 2 if len(ax) > 7 else 0, 15.05, 2.6, 8.8, None)][:len(ax) > 7] + [(L / 2, 9.75, 2.4, 3.6, False)][:len(ax) > 7])
    for a, b, k in ((H.xy(0), H.xy(L), 0), (H.xy(L, W), H.xy(0, W), 1)):
        R = Rep(a, b); q = ax if not k else [L - u for u in ax][::-1]; face(a, b, q, ()); m = L / 2; s.copie("harnais", R.xy(m), 15.05, R.az + math.pi / 2, 1, 1.37, .72); s.copie("harnais", R.xy(m), 20.1, R.az + math.pi / 2, 1, 1.37, .6); s.poly([R(m - 1.3, .05, 19.4), R(m + 1.3, .05, 19.4), R(m + 1.3, .05, 20.1), R(m - 1.3, .05, 20.1)][::-1], c, "mat"); s.copie("porte", R.xy(m, -.07), 9.7, R.az + math.pi / 2, 1, 1.09, 1.)
        for u in ld: s.copie("lucarne_bois", R.xy(u if not k else L - u, .55), 26.0, R.az + math.pi / 2)
        s.copie("lucarne_bois", R.xy(m, .0), 25.2, R.az + math.pi / 2, 1.3, 2., 1.95); [bloc_mur(s, R, u, 9.2, 25., .55, .07) for u in (m - 1.9, m + 1.9, .3, L - .3)]
    for a, b, k_n in ((H.xy(0, W), H.xy(0), 1), (H.xy(L), H.xy(L, W), 0)): R = Rep(a, b); q = [2.6, 5.9, 9.25, 12.6, 15.9]; s.mur(a, b, COUR, 25., c, "mat", [(u, 15.95, 1.9, 6.1, "harnais") for u in q] + [(u, 10.8, 1.6, 2.9, "harnais_bas") for u in q if u != 9.25]); s.copie("porte", R.xy(9.25, -.01), 9.7, R.az + math.pi / 2, 1, .9, 1.); s.copie("lucarne_bois", R.xy(9.25, .3), 25.9, R.az + math.pi / 2, *((1.3, 1.7, 1.7) if k_n else (1.1, 1.35, 1.2))); [bloc_mur(s, R, u, 9.2, 25., .55, .07) for u in (.3, R.L - .3)]
    P = [H.xy(0), H.xy(L), H.xy(L, W), H.xy(0, W), H.xy(0)]; s.ruban(P, [(0, 14.75), (.09, 14.78), (.09, 14.95), (0, 15.)], ENCADRE * .95, "mat", tache=False); s.ruban(P, [(0, 24.5), (.12, 24.6), (.2, 24.9), (.45, 25.1), (.45, 25.35)], c * .97, "mat", tache=False); s.ruban(P, [(.06, COUR), (.06, 10.3), (0, 10.4)], GRANIT, "granit", tache=False)
    e, z0, z1 = .5, 25.4, 34.95; a, b, v = 7.7, L - 7.9, 9.2; Q = [H(-e, -e, z0), H(L + e, -e, z0), H(L + e, W + e, z0), H(-e, W + e, z0)]; A, Z = H(a, v, z1), H(b, v, z1); K = lambda p, q, f: tuple(np.array(p) * (1 - f) + np.array(q) * f - np.array([0, 0, .25 if f else 0]))
    s.pan(Q[0], Q[1], Z, A); s.pan(Q[1], Q[2], Z); s.pan(Q[2], Q[3], A, Z); s.pan(Q[3], Q[0], A); s.poutre(A, Z, .3, PLOMB, "mat", h=.12); [s.poutre(p, q, .2, PLOMB, "mat", h=.1) for p, q in ((Q[0], A), (Q[3], A), (Q[1], Z), (Q[2], Z))]; s.souche(H.xy(b - .4, v), 34., 35.6, .7, .9, H.az)
    K = Rep((1441.9, 1108.4), (1437.2, 1094.4)); [(s.pan(K(0, h * 2.75, 11.85), K(K.L, h * 2.75, 11.85), K(K.L, 0, 13.3), K(0, 0, 13.3), c=PLOMB, m="mat"), s.ruban([K.xy(0, -2.6), K.xy(K.L, -2.6)] if h < 0 else [K.xy(K.L, 2.6), K.xy(0, 2.6)], [(0, COUR), (0, 11.9)], c, "mat", tache=False)) for h in (-1, 1)]; [s.poly([K(u, -2.6, COUR), K(u, 2.6, COUR), K(u, 2.6, 11.9), K(u, 0, 13.25), K(u, -2.6, 11.9)], c, "mat") for u in (.05, K.L - .05)]; return s


def bloc_mur(s, R, u, z0, z1, l, e, c=ENCADRE): s.dans((*R.xy(u), 0), R.az + math.pi / 2); bloc(s, 0, e, -l / 2, l / 2, z0, z1, c, "mat", "xyY"); s.fin()   # chaîne d'angle


# ---- le Petit Gouvernement
def petit_gouvernement():
    s = Ch("chateau_petit_gouvernement"); T = TUFFEAU; X = Rep((1405.2, 1069.85), (1405.2 + .8953 * 21.6, 1069.85 + .4455 * 21.6)); L = X.L; ze, zf = 17.5, 24.95; n, sd = -4.45, 5.1       # v négatif : la cour
    s.mur(X.xy(0, n + .4), X.xy(L + .9, n + .4), 8.2, ze, T, baies=[(u, 12.9, 1.5, 2.7, "croisee") for u in (3.2, 13., 20.)] + [(u, 9.5, 1.2, 1.9, "demie") for u in (3.2, 13.)]); [s.copie("porte", X.xy(u, -5.45), 9.15, X.az + math.pi / 2, 1, .6, .73) for u in (9.3, 16.6)]
    s.ruban([X.xy(0, n + .4), X.xy(L, n + .4)], [(0, 17.), (.3, 17.25), (.3, 17.5)], T, "mat", tache=False); s.ruban([X.xy(0, n + .4), X.xy(L, n + .4)], [(0, 12.2), (.1, 12.22), (.1, 12.4), (0, 12.42)], T, "mat", tache=False); s.mur(X.xy(L, sd), X.xy(0, sd), 17.3, 17.6, T)
    s.pan(X(0, n, ze), X(L, n, ze), X(L, 0, zf), X(0, 0, zf)); s.pan(X(0, 0, zf), X(L, 0, zf), X(L, sd + .2, ze), X(0, sd + .2, ze))
    s.poly([X(0, n + .4, 8.2), X(0, sd, 8.2), X(0, sd, ze), X(0, 0, zf + .2), X(0, n + .4, ze + .2)], T, "tuffeau"); [s.rampant(X(.12, a, ze + .3), X(.12, 0, zf + .35), .4, .2, 6) for a in (n + .3, sd)]
    for u, z, w in ((9.3, 22.95, 1.75), (16.7, 23.05, 1.75)):         # deux grandes lucarnes sur la cour
        v = -5.35; k = lambda z_: n + (z_ - ze) / (zf - ze) * -n; s.mur(X.xy(u - w + .25, v), X.xy(u + w - .25, v), 8.2, 19.9, T, baies=[(w - .25, 17.4, 1.4, 2.2, "croisee"), (w - .25, 12.9, 1.5, 2.7, "croisee"), (w - .25, 9.2, 1.3, 2.6, False)]); s.poly([X(u - w + .25, v, 19.9), X(u + w - .25, v, 19.9), X(u, v, z + .3)], T, "tuffeau")
        for h in (-1, 1): s.pan(X(u + h * w, v - .15, 19.65), X(u + h * w, k(19.65) + .2, 19.65), X(u, k(z) + .2, z), X(u, v - .15, z)); s.poly([X(u + h * (w - .25), v, 8.2), X(u + h * (w - .25), n + .4, 8.2), X(u + h * (w - .25), n + .4, 17.4), X(u + h * (w - .25), k(19.9), 17.4), X(u + h * (w - .25), k(19.9), 19.9), X(u + h * (w - .25), v, 19.9)], T, "tuffeau"); s.rampant(X(u + h * w, v, 19.75), X(u, v, z + .35), .34, .18, 4)
        s.epi(X.xy(u, v), z + .4, .9, T * .8)
    u0, u1 = .5, 6.3; s.pan(X(u0, 1.7, 22.5), X(u1, 1.7, 22.5), X(u1, sd + .25, 20.75), X(u0, sd + .25, 20.75)); s.mur(X.xy(u1 - .2, sd), X.xy(u0 + .2, sd), 17.4, 20.9, T, baies=[(1.5, 18.2, 1.1, 1.7, "demie"), (4., 18.2, 1.1, 1.7, "demie")]); [s.poly([X(u, 1.9, 19), X(u, sd, 17.4), X(u, sd, 20.8), X(u, 1.8, 22.4)], T, "tuffeau") for u in (u0 + .2, u1 - .2)]   # appentis du sud
    for u, w, z in ((9.9, 1.75, 23.3), (18.6, 1.9, 23.3)):
        s.mur(X.xy(u + w - .2, sd), X.xy(u - w + .2, sd), 17.4, 20.4, T, baies=[(w - .2, 18., 1.3, 2., "croisee")]); s.poly([X(u + w - .2, sd, 20.4), X(u - w + .2, sd, 20.4), X(u, sd, z + .1)], T, "tuffeau")
        for h in (-1, 1): s.pan(X(u + h * w, sd + .2, 20.2), X(u + h * w, 2.6, 20.2), X(u, .6, z), X(u, sd + .2, z)); s.poly([X(u + h * (w - .2), sd, 17.4), X(u + h * (w - .2), 2.4, 17.4), X(u + h * (w - .2), 2.4, 20.4), X(u + h * (w - .2), sd, 20.4)], T, "tuffeau")
    s.souche(X.xy(.3, .3), 21., 28.8, 1.9, 1.5, X.az + math.pi / 2); s.souche(X.xy(1.2, 2.7), 20., 28., 1.5, 1.3, X.az + math.pi / 2); s.souche((1416.6, 1075.9), 22., 29.6, 2.2, 1.7, X.az)
    # le pavillon de l'est
    P = [np.array(p) for p in ((1422.45, 1083.55), (1429.25, 1086.98), (1434.75, 1079.22), (1425.6, 1074.85))]; ze = 25.35; m = sum(P) / 4; Q = [p + unit(p - m) * .55 for p in P]; A, Z = (1426.3, 1083.2, 29.7), (1429.5, 1079.4, 29.8)
    for (a, b), z, q in zip(zip(P, P[1:] + P[:1]), (8.2, 8.4, 17.4, 17.4), ([(2.4, 14.4, 1.4, 2.5, "croisee"), (2.4, 20.4, 1.4, 2.4, "croisee"), (5.4, 10., 1.2, 2.6, "demie"), (5.4, 20.4, 1.2, 2.4, "demie")], [(3., 11., 1.2, 2.2, "demie"), (3., 20.7, 1.2, 2.2, "demie"), (6.4, 20.7, 1.2, 2.2, "demie")], [(3., 20.8, 1.2, 2.2, "demie"), (7.2, 20.8, 1.2, 2.2, "demie")], [])): s.mur(a, b, z, 25., T, baies=q)
    s.ruban(P + P[:1], [(0, 24.6), (.25, 24.9), (.25, 25.2)], T, "mat", tache=False); q = [(*p, ze) for p in Q]; s.pan(q[0], q[1], A); s.pan(q[1], q[2], Z, A); s.pan(q[2], q[3], Z); s.pan(q[3], q[0], A, Z); s.souche((1425.2, 1080.), 27., 30.9, 1.2, 2.2, rad(-62)); [s.copie("lucarne_bois", p, 26.1, a) for p, a in (((1424., 1083.9), rad(116.5)), ((1431.4, 1077.9), rad(-64)))]
    return s


# ---- le Vieux Donjon
def donjon():
    s = Ch("chateau_vieux_donjon"); G, T = GRANIT, TUFFEAU
    N = [(1386.2, 1154.6), (1388.4, 1157.55), (1394.9, 1156.55), (1400.75, 1154.75), (1402.85, 1149.8), (1400.55, 1145.35), (1395.5, 1144.5), (1387.6, 1146.2)]; M = [(1400.45, 1145.5), (1400.1, 1140.8), (1396., 1133.95), (1391.2, 1135.5), (1386.6, 1139.), (1384.6, 1142.2), (1385.3, 1145.4), (1388., 1147.6)]; cn, cm = np.array((1394.9, 1150.3)), np.array((1393.6, 1140.6))
    s.ruban(N[7:] + N[:6], [(0, COUR), (0, 22.9)], G, "granit", tache=False); s.corbeaux(N[7:] + N[:6], 23.2, .85, sx=.85, h=.8); s.ruban(N[7:] + N[:6], [(0, 22.9), (.5, 23.2), (.5, 24.75), (-.35, 25.15), (-.35, 24.2)], [SOMBRE, G, G, G], ["mat", "granit", "granit", "granit"], tache=False)
    for a, b in zip(N[7:] + N[:5], N[:6]): R = Rep(a, b); [s.poutre(R(u, .2, 24.6), R(u, .2, 26.9), .16, SOMBRE * 1.6, "mat") for u in np.arange(.3, R.L, 1.5)]                                # galerie de bois ouverte sous le toit
    s.ruban(N + N[:1], [(-1.3, 24.), (-1.3, 27.2)], SOMBRE * 1.4, "mat", tache=False); s.poly([(*p, 24.3) for p in N], DALLE, "mat")
    for a, b in zip(N, N[1:] + N[:1]): a, b = np.array(a), np.array(b); p, q = cn + (a - cn) * 1.04, cn + (b - cn) * 1.04; p2, q2 = cn + (a - cn) * .55, cn + (b - cn) * .55; s.pan((*p, 26.75), (*q, 26.75), (*q2, 29.4), (*p2, 29.4)); s.pan((*p2, 29.4), (*q2, 29.4), (*cn, 34.1))
    s.epi(cn, 34., 1.2)
    s.ruban(M, [(0, COUR), (0, 21.9)], G, "granit", tache=False); s.corbeaux(M[:5], 22.2, .85, sx=.55, h=.7); s.ruban(M, [(0, 21.9), (.25, 22.2), (.25, 23.7), (-.4, 24.05), (-.4, 25.8)], G, "granit", tache=False); A, Z = np.array((1393.2, 1139.7)), np.array((1395.4, 1138.))
    V = [np.array(p) for p in ((1399.9, 1140.4), (1396., 1133.6), (1391.1, 1135.2), (1388.4, 1137.4), (1389.6, 1140.), (1394., 1142.2), (1397.6, 1141.8))]; F = [Z, Z, A, A, A, A, Z]; H = [25.6, 25.55, 25.6, 25.7, 28.3, 28.5, 26.6]
    for i in range(7): k = (i + 1) % 7; s.poly([(*V[i], H[i]), (*V[k], H[k]), (*F[k], 31.2)] + ([(*F[i], 31.2)] if F[i] is not F[k] else []), ARDOISE, "ardoise")
    s.pan((1384.8, 1139.2, 28.35), (1389.6, 1139.6, 28.3), (1394., 1142., 28.5), (1396.2, 1142.6, 28.3), (1396.2, 1146.2, 28.6), (1388., 1147.6, 28.6), (1384.8, 1145.4, 28.5)); s.pan((1396.2, 1142.6, 27.9), (1399., 1143.8, 27.), (1399., 1145.6, 27.2), (1396.2, 1146.2, 28.)); s.poly([(1396.4, 1141.2, 24.35), (1400.2, 1140.6, 24.3), (1400.6, 1145.2, 24.4), (1396.4, 1144.5, 24.4)], DALLE, "mat"); s.ruban([(1396.2, 1146.), (1396.2, 1141.6)], [(0, 24.2), (0, 28.)], T, "tuffeau", tache=False); s.ruban([(1388., 1147.6), (1384.8, 1145.4), (1384.8, 1139.2), (1388.4, 1137.6)][::-1], [(0, COUR), (0, 28.4)], G, "granit", tache=False)
    s.souche((1395.95, 1141.9), 26.5, 31.3, 2.4, 1.6, rad(-15)); s.souche((1394.2, 1146.6), 28., 33.9, 1.4, 1.2, rad(-15))
    c = np.array((1388.55, 1142.4)); s.dans((*c, 0)); s.tour([(1.75, COUR), (1.75, 16.), (1.75, 24), (1.75, 33.6), (1.95, 33.9), (1.95, 34.15)], 12, T, "mat", rond=False); s.fin(); s.fleche(c, [(2.05, 34.1), (1.5, 35.2), (.55, 38.8), (0, 41.2)], 12); s.epi(c, 40.9, .8)
    for a, b, L in ((N[4], N[5], ((2.5, 14., 1.1, 2.), (2.5, 19., 1.1, 2.))), (N[3], N[4], ((2.7, 14., 1.1, 2.), (2.7, 19.2, 1.1, 2.))), (N[2], N[3], ((3., 19., 1., 1.9),)), (N[1], N[2], ((3.2, 18.4, 1., 1.6),)), (M[1], M[2], ((2.4, 11., 1.2, 2.), (2.4, 15.4, 1.3, 2.4), (5.6, 15.4, 1.3, 2.4), (4., 19.3, 1., 1.4))), (M[2], M[3], ((2.5, 11., 1.2, 2.), (2.5, 15.4, 1.3, 2.4))), (M[3], M[4], ((2.9, 15.4, 1.3, 2.4),))):
        R = Rep(a, b); [s.copie("croisee", R.xy(u, -.33), z, R.az + math.pi / 2, 1, w / 1.6, h / 3.2) for u, z, w, h in L]
    s.copie("porte", Rep(M[2], M[3]).xy(3.9, -.02), 10., Rep(M[2], M[3]).az + math.pi / 2, 1, .6, .7); return s


# ---- la tour du Fer à cheval
def fer_a_cheval():
    s = Ch("chateau_fer_a_cheval"); G, T = GRANIT, TUFFEAU; r = 11.67; P = [(1459.2, 1148.5), (1454.75, 1149.75), (1455.3, 1152.7), (1465.8, 1152.72), *arc(FERCH, r, 90, -92, 40), (1467., 1130.2), (1457.6, 1131.35)]
    s.ruban(P[:3], [(0, COUR), (0, 21.)], G, "granit", tache=False); s.ruban(P[2:], [(.2, FOND), (.15, 5.6), (0, 6.6), (0, 21.)], G, "granit"); s.corbeaux(P[2:], 20.95, 1.22, "corbeau_carre"); s.ruban(P[1:], [(0, 21.), (.82, 20.95), (.82, 21.2), (.86, 21.3)], [SOMBRE, G, G], ["mat", "granit", "granit"], tache=False)
    s.ruban([*P[1:3], (1455.35, 1152.7)], [(.2, FOND), (.15, 5.6), (0, 6.6), (0, COUR)], G, "granit"); s.ruban([P[-1], P[-1] + 1.4 * unit(np.array([*P[-1], 0.]) - (*P[-2], 0.))[:2]], [(.2, FOND), (.15, 5.6), (0, 6.6), (0, 9.2)], G, "granit")      # les deux pieds de mur rejoignent ceux des courtines du nord et de l'est (cachés par les arbres : posés par continuité)
    s.ruban(P[1:], [(.8, 21.25), (.8, 22.25), (.2, 22.35), (.2, 20.6)], [T * .93] * 3, "tuffeau", tache=False); s.poly([(*p, 20.75) for p in [(1459.2, 1148.5), (1454.9, 1149.8), (1455.4, 1152.8), *arc(FERCH, r + .3, 90, -92, 26), (1457.4, 1131.2), (1459.5, 1137), (1460.8, 1145.8)]], DALLE, "mat")
    for a0, a1 in ((84, 52), (40, 12), (0, -30), (-42, -80)): Q = arc(FERCH, r, a0, a1, 9); s.ruban(Q, [(.8, 22.2), (.8, 22.66), (.86, 22.68), (.86, 22.8), (.2, 22.82), (.2, 22.3)], [T * .93, T * .7, T * .7, T * .7, T * .93], "mat", tache=False); [s.poly([(*(FERCH + (r + d) * np.array([C(rad(a)), S(rad(a))])), z) for d, z in ((.2, 22.2), (.8, 22.2), (.8, 22.8), (.2, 22.8))], T * .85, "mat") for a in (a0, a1)]
    for a in (62, 24, -14, -50, 100): p = FERCH + (r + .84) * np.array([C(rad(a)), S(rad(a))]); s.tuyau([(*p, 20.85), (*(p + .55 * np.array([C(rad(a)), S(rad(a))])), 21.05), (*(p + 1.05 * np.array([C(rad(a)), S(rad(a))])), 21.0)], [.17, .13, .09], G * .6, "mat", 6, (True, True))      # gargouilles
    for a, z, w, h in ((-7, 17., 1.4, 1.5), (-7, 9.7, 1.4, .6), (-58, 16.8, 1.2, 1.5), (-52, 9.8, .6, .6), (48, 17., 1.4, 1.5)): s.copie("jour", FERCH + (r + .01) * np.array([C(rad(a)), S(rad(a))]), z, rad(a), 1, w / .8, h)
    # le logis : haut comble à croupe ronde, pignon sur cour
    d = np.array((.998, -.0635)); X = Rep(np.array((1459.4, 1140.92)), np.array((1459.4, 1140.92)) + d * 16.2); l = 5.05; ze, zf = 25.05, 37.1; g = lambda v: (1.6 if v < 0 else -1.2) * abs(v) / l       # le pignon est de biais
    s.mur(X.xy(1.4, -l), X.xy(X.L, -l), 20.6, 24.9, T, baies=[(u, 21.7, 1.1, 2., "demie") for u in (3.4, 7.4, 11.6)]); s.mur(X.xy(X.L, l), X.xy(-1.1, l), 20.6, 24.9, T, baies=[(u, 21.7, 1.1, 2., "demie") for u in (3., 7.4, 11.6)]); K = [X.xy(X.L) + l * np.array([C(a), S(a)]) for a in np.linspace(math.pi / 2 - .0635, -math.pi / 2 - .0635, 15)]; s.ruban(K, [(0, 20.6), (0, 24.9)], T, "tuffeau", tache=False)
    B_ = [X.xy(1.5, -l), X.xy(X.L, -l)] + K + [X.xy(X.L, l), X.xy(-1.1, l)]; s.ruban(B_, [(0, 24.4), (.25, 24.7), (.25, 24.95)], T, "mat", tache=False); e = l + .33
    for v in (-1, 1): s.pan(X(g(v * l) + .2, v * e, ze), X(X.L, v * e, ze), X(X.L, 0, zf), X(.2, 0, zf))
    Q = [X.xy(X.L) + e * np.array([C(a), S(a)]) for a in np.linspace(math.pi / 2 - .0635, -math.pi / 2 - .0635, 15)]; [s.pan((*a, ze), (*b, ze), X(X.L, 0, zf)) for a, b in zip(Q, Q[1:])]; s.poutre(X(.2, 0, zf + .04), X(X.L, 0, zf + .04), .3, PLOMB, "mat", h=.12); s.epi(X.xy(X.L), zf, 1.3)
    a, b, m = np.array((1460.8, 1145.8)), np.array((1458.0, 1136.)), np.array((1459.35, 1140.92)); s.mur(b, a, COUR, 25., T, baies=[(3.2, 11.2, 1.5, 2.7, "croisee"), (6.8, 11.2, 1.5, 2.7, "croisee"), (3.2, 16.4, 1.5, 2.9, "croisee"), (6.8, 16.4, 1.5, 2.9, "croisee"), (5., 21.4, 1.6, 2.9, "croisee")]); s.poly([(*b, 25.), (*a, 25.), (*m, 37.55)], T, "tuffeau"); [s.rampant((*p, 25.1), (*m, 37.75), .44, .22, 10) for p in (a, b)]; R = Rep(b, a); s.copie("croisee", R.xy(5., -.02), 28., R.az + math.pi / 2, 1, .8, .9); s.epi(m, 37.6, 1.2, T * .7)
    s.mur(a, (1459.2, 1148.5), COUR, 21., T); s.souche((1465.75, 1145.25), 24., 37., 2.1, 1.1, X.az)
    c = np.array((1459.3, 1134.5)); s.dans((*c, 0)); s.tour([(2.3, COUR), (2.3, 15), (2.3, 21), (2.3, 26.9), (2.55, 27.2), (2.55, 27.4)], 14, T, "mat", rond=False); s.fin(); s.fleche(c, [(2.65, 27.35), (2.05, 28.4), (.7, 33.6), (0, 36.7)], 14); s.epi(c, 36.4, 1.); [s.copie("croisee", c + 2.31 * np.array([C(a), S(a)]), z, a, 1, .42, .5) for a, z in ((rad(196), 12.), (rad(196), 17.), (rad(196), 22.5), (rad(240), 14.5), (rad(240), 20))]
    c = np.array((1461.75, 1147.1)); s.dans((*c, 0)); s.tour([(1.35, 20.6), (1.35, 26.6), (1.55, 26.8), (1.55, 27.)], 8, T, "mat", rond=False); s.fin(); s.fleche(c, [(1.65, 26.95), (.7, 28.9), (0, 30.9)], 8)
    s.dans((1486.95, 1144.85, 0), rad(20)); s.boite((-.05, 0, 19.6), (3.1, 3.1, 6.7), T, "tuffeau", dessous=False); s.anneaux([E.carre(-.05, 0, 2., 2., 26.25), E.carre(-.05, 0, .1, .1, 28.55)], ARDOISE, "ardoise", rond=False); s.boite((-.05, 0, 26.1), (3.7, 3.7, .16), ARDOISE * .6, "mat"); bloc(s, 1.5, 1.54, -.35, .35, 23.6, 24.9, SOMBRE, "mat", "x"); s.fin(); return s


# ---- les deux ponts
def ponts():
    s = Ch("chateau_ponts"); G = GRANIT; W = Rep((1301.2, 1134.45), (1335.9, 1125.95)); l = 3.2; z = 10.17; s.poly([W(0, -l, z), W(W.L - 7, -l, z), W(W.L, -1.5, z), W(W.L, 1.8, z), W(W.L - 7, l, z), W(0, l, z)][::-1], DALLE, "mat")
    n = 3; p = (W.L - 6.) / n
    for v in (-1, 1):                                               # trois arches surbaissées (nombre supposé)
        for k in range(n):
            u0, u1 = k * p, (k + 1) * p; A = [(u0 + .9 + (p - 1.8) * f, 5.6 + 3.1 * math.sqrt(max(0, 1 - (2 * f - 1) ** 2))) for f in np.linspace(0, 1, 13)]; s.faces([W(u, v * l, y) for u, y in A] + [W(u, v * l, z + .2) for u, _ in A], [(j, j + 1, j + 14, j + 13) for j in range(12)], G, "granit"); [s.poly([W(a, v * l, 3.4), W(b, v * l, 3.4), W(b, v * l, z + .2), W(a, v * l, z + .2)], G, "granit") for a, b in ((u0, u0 + .9), (u1 - .9, u1))]
            if v > 0: s.faces([W(u, x, y) for x in (-l, l) for u, y in A], [(j, j + 1, j + 14, j + 13) for j in range(12)], G * .6, "granit"); [s.poly([W(a, -l, 3.4), W(a, l, 3.4), W(a, l, 5.6), W(a, -l, 5.6)], G * .8, "granit") for a in (u0 + .9, u1 - .9)]
        s.poly([W(n * p, v * l, FOND), W(W.L - 1, v * l, FOND), W(W.L - 1, v * l, z + .2), W(n * p, v * l, z + .2)], G, "granit"); s.poutre(W(0, v * (l - .12), z + .12), W(W.L - 6.5, v * (l - .12), z + .12), .34, G, "mat", h=.3)
        for k in range(int((W.L - 7) // 2)): s.copie("grille", W.xy(1.4 + 2 * k, v * (l - .1)), z + .22, W.az - v * math.pi / 2, 1, 1, .85)
    B_ = lin((140, 118, 98)); doux = lambda P, n=2: P if not n else doux([P[0]] + [tuple(np.array(a) * (1 - f) + np.array(b) * f) for a, b in zip(P, P[1:]) for f in (.25, .75)] + [P[-1]], n - 1)
    for v in (-1, 1): s.dans(W(-.2, v * 2.8, 0), W.az); s.boite((0, 0, 8.8), (1.2, 1.2, 5.1), B_, "granit", dessous=False); s.boite((0, 0, 13.9), (1.45, 1.45, .28), B_, "granit"); s.boite((0, 0, 14.18), (1., 1., .55), B_, "granit"); s.tour([(.24, 14.73), (.37, 14.95), (.36, 15.15), (.2, 15.36), (.02, 15.42)], 9, B_, "mat"); s.fin()
    arcf = lambda v: 13.45 + 1.05 * math.sqrt(max(0, 1 - (v / 2.45) ** 2)); s.tuyau([W(-.2, v, arcf(v)) for v in np.linspace(-2.25, 2.25, 17)], .055, FER, "metal", 5); s.tuyau([W(-.2, 0, 14.4), W(-.2, 0, 15.7)], .035, FER, "metal", 4)      # grille de la place : arc de fer, volutes et vantaux ouverts
    for v in (-1, 1):
        for y, q, sens in ((1.85, .24, 1), (1.3, .3, 1), (.7, .34, -1), (.24, .2, 1)): z0 = arcf(y) + q + (.28 if y < .4 else .06) + (.35 if y < .8 else .1) * (y < 1); s.tuyau([W(-.2, v * (y + sens * q * (1 - k / 27) * C(k * .52 - 1.9)), z0 + q * (1 - k / 27) * S(k * .52 - 1.9)) for k in range(25)], .026, FER, "metal", 3)
        s.tuyau([W(-.2, v * y, z_) for y, z_ in doux([(2.2, 14.), (1.75, 14.6), (1.35, 14.75), (1., 14.95), (.75, 15.5), (.35, 15.85), (.05, 15.5)])], .03, FER, "metal", 4)
        q, q2 = np.array(W.xy(-.1, v * 2.15)), np.array(W.xy(1.95, v * 2.3)); [s.barre((*(q + (q2 - q) * f), 10.25), (*(q + (q2 - q) * f), 13.3 + .25 * math.cos(f * 6.28)), .035, FER, "metal") for f in np.linspace(0, 1, 15)]; [s.barre((*q, y), (*q2, y), .06, FER, "metal") for y in (10.4, 11.3, 11.65, 13.05)]
    for k in range(7): [s.boite((*W.xy(3. + 3.7 * k, v * 2.35), z), (.34, .34, .75), G * 1.1, "mat", evase=(.8, .8)) for v in (-1, 1)]
    N = Rep((1429.0, 1156.3), (1435.45, 1194.)); l = 2.1; z = 8.82; s.poly([N(0, -l, z), N(0, l, z), N(N.L, l, z), N(N.L, -l, z)], DALLE, "mat"); [s.poly([N(0, v * l, z - .45), N(N.L, v * l, z - .45), N(N.L, v * l, z), N(0, v * l, z)], G * 1.1, "mat") for v in (-1, 1)]; s.poly([N(0, -l, z - .45), N(0, l, z - .45), N(N.L, l, z - .45), N(N.L, -l, z - .45)], G * .6, "mat")
    for k in range(7): s.dans(N(3. + 5.4 * k, 0, 0), N.az); [s.boite((0, v * 1.35, 4.), (1.25, 1.2, 4.4), G, "granit", dessous=False) for v in (-1, 1)]; s.fin()                                             # piles de pierre et passerelle (photo du nord)
    for v in (-1, 1): [s.copie("grille", N.xy(1.2 + 2 * k, v * (l - .06)), z, N.az - v * math.pi / 2) for k in range(int(N.L // 2))]
    return s


# ---- la tour LU
def tour_lu():
    s = Ch("tour_lu"); c0 = np.array((1617.77, 1014.)); s.o = (*c0, 0.); CR, BL, BC, RO, OR, RG, VG = (lin(k) for k in ((238, 229, 208), (172, 203, 210), (204, 217, 216), (234, 212, 206), (196, 160, 96), (150, 92, 80), (176, 194, 188))); n = 36; CL = CR * .97
    s.tour([(4.25, 6.8), (4.25, 8.7), (4.12, 8.85)], n, lin((168, 152, 138)), "mat"); s.tour([(4., 8.8), (4., 10.6)], n, BC, "mat"); s.tour([(4., 10.6), (4., 13.)], n, (BL + BC) / 2, "mat"); s.tour([(4., 13.), (4., 15.4), (4., 17.9)], n, BL * .92, "mat"); s.tour([(4., 17.9), (4.3, 18.1), (4.3, 18.35), (4.02, 18.45)], n, CR, "mat", rond=False); s.tour([(4.02, 18.45), (4.05, 21.), (4.1, 23.9)], n, RO, "mat")
    for k in range(12): a = rad(30 * k + 15); s.dans((4.02 * C(a), 4.02 * S(a), 0), a); bloc(s, -.1, .14, -.16, .16, 18.45, 23.9, CR) if not 90 < 30 * k + 15 < 210 else None; s.fin()                                                                       # rayons et pilastres du tambour
    for r0, z0, r1, z1, col in ((4.1, 23.9, 4.45, 24.05, CR), (4.45, 24.05, 4.62, 24.25, CR), (4.62, 24.25, 4.3, 24.4, VG), (4.3, 24.4, 4.3, 25.35, CR), (4.3, 25.35, 4.72, 25.6, CR), (4.72, 25.6, 4.72, 25.8, CR), (4.72, 25.8, 4.45, 25.9, VG), (4.45, 25.9, 4.42, 26.2, CR), (4.42, 26.2, 4.4, 26.95, CR), (4.4, 26.95, 3.95, 27.05, VG), (3.95, 27.05, 3.95, 27.75, CR), (3.95, 27.75, 4.15, 27.8, CR), (4.15, 27.8, 4.15, 27.95, CR), (4.15, 27.95, 3.4, 28., VG)): s.tour([(r0, z0), (r1, z1)], n, col, "mat", rond=False)
    prof = lambda z: np.interp(z, (27.9, 28.8, 29.8, 30.7, 31.5, 32.2, 32.8, 33.3, 33.7), (3.86, 3.88, 3.78, 3.58, 3.3, 2.9, 2.42, 1.95, 1.5)); Z = np.array([27.9, 28.5, 29.1, 29.7, 30.3, 30.9, 31.4, 31.9, 32.3, 32.65, 32.9, 33.3, 33.7])
    ouv = lambda z: 0. if z >= 32.9 else 20.5 * math.sqrt(max(0, 1 - max(0, (z - 29.4) / 3.5) ** 2.2))                                                                    # demi-angle des six baies en ogive
    for k in range(6):
        m = 30 + 60 * k; P = lambda a, z, d=0.: ((prof(z) + d) * C(rad(m + a)), (prof(z) + d) * S(rad(m + a)), z)
        for z, y in zip(Z, Z[1:]):
            w, x = ouv(z), ouv(y)
            for h in (-1, 1): F = np.linspace(0, 1, 5); V = [P(h * (q + (30 - q) * f), t) for q, t in ((w, z), (x, y)) for f in F]; s.faces(V, [((j, j + 1, j + 6, j + 5) if h > 0 else (j + 5, j + 6, j + 1, j)) for j in range(4)], CR * 1.02, "mat", True)
            if w > 0:
                g = np.linspace(-1, 1, 7); V = [P(q * f, t, -.32) for q, t in ((w, z), (x, y)) for f in g]; s.faces(V, [(j, j + 1, j + 8, j + 7) for j in range(6)], lin((52, 74, 78)), "verre", True)
                for h in (-1, 1): s.poly([P(h * w, z), P(h * x, y), P(h * x, y, -.32), P(h * w, z, -.32)], CR * .8, "mat"); s.poly([P(h * w, z, .1), P(h * x, y, .1), P(h * (x + 2.6), y, .1), P(h * (w + 2.6), z, .1)], CR * 1.03, "mat"); s.poly([P(h * w, z, .1), P(h * x, y, .1), P(h * x, y), P(h * w, z)], CR * .9, "mat"); s.poly([P(h * (w + 2.6), z, .1), P(h * (x + 2.6), y, .1), P(h * (x + 2.6), y), P(h * (w + 2.6), z)], CR * .9, "mat")
        for f in np.linspace(-17, 17, 9): p, q = P(f, 28.05, -.05), P(f, 28.85, -.05); s.poutre(p, q, .13, CR, "mat")
        [s.poutre(P(a, 28.92, -.05), P(b, 28.92, -.05), .24, CR, "mat", h=.16) for a, b in ((-20, -7), (-7, 7), (7, 20))]
        q = lambda y, z: tuple(np.array(P(0, 30.0)) * (1, 1, 0) * (1 - .26 / 3.75) + np.array([-S(rad(m)), C(rad(m)), 0]) * y + np.array([0, 0, z]))                                      # les lettres L U dorées
        for a, b in (((-.5, 29.7), (-.5, 30.95)), ((-.56, 29.75), (-.1, 29.75)), ((.1, 29.85), (.1, 30.95)), ((.5, 29.85), (.5, 30.95)), ((.06, 29.78), (.54, 29.78))): s.poutre(q(*a), q(*b), .13, OR, "mat")
        a = rad(m + 30); s.dans((3.9 * C(a), 3.9 * S(a), 0), a); bloc(s, -.2, .25, -.42, .42, 27.05, 28.9, CR); bloc(s, -.2, .32, -.5, .5, 28.9, 29.05, CR); s.boite((.42, 0, 24.5), (.35, .7, .9), CR * .95); s.fin(); s.dans((2.2 * C(a), 2.2 * S(a), 33.0), a); s.boite((0, 0, 0), (.6, .42, .55), OR * .9, evase=(.5, .6)); s.fin()
    s.tour([(1.75, 33.45), (1.75, 33.75), (1.45, 33.9), (1.2, 34.2), (1.08, 34.5), (1.08, 35.6), (1.35, 36.), (1.9, 36.25), (2.1, 36.35), (2.1, 36.5), (1.5, 36.52)], 18, CL, "mat", rond=False)
    for k in range(12): a = rad(30 * k); s.poutre((1.1 * C(a), 1.1 * S(a), 34.3), (1.15 * C(a), 1.15 * S(a), 35.7), .16, CR * 1.03, "mat"); s.poutre((1.95 * C(a), 1.95 * S(a), 36.5), (1.95 * C(a), 1.95 * S(a), 37.1), .1, CR, "mat")
    s.tour([(1.85, 37.08), (2.03, 37.08), (2.03, 37.22), (1.85, 37.22), (1.85, 37.08)], 18, CR, "mat", rond=False); s.tour([(1.22, 36.5), (1.22, 39.3)], 12, lin((92, 108, 108)), "mat")
    for k in range(6): a = rad(60 * k); s.dans((1.35 * C(a), 1.35 * S(a), 0), a); bloc(s, -.35, .1, -.26, .26, 36.5, 39.1, CR); s.boite((.15, 0, 38.9), (.35, .5, .75), OR * .95, evase=(.5, .6)); s.fin(); a += rad(30); s.dans((1.3 * C(a), 1.3 * S(a), 0), a); s.anneaux([[(x, .5 * C(t), 38.35 + .55 * S(t)) for x in (.05,)] + [(.05, .72 * C(t), 38.35 + .85 * S(t))] for t in np.linspace(0, math.pi, 7)], CR, "mat", ferme=False, rond=False); s.fin()
    s.tour([(1.35, 39.1), (1.62, 39.35), (1.62, 39.6), (1.4, 39.7)], 12, CR, "mat", rond=False); s.tour([(1.38, 39.65), (1.32, 40.1), (1.05, 40.6), (.65, 40.95), (.45, 41.15), (.45, 41.4)], 16, lin((112, 172, 192)), "mat"); s.boite((0, 0, 41.4), (1.0, 1.0, .25), CR, rz=rad(15))
    s.dans((0, 0, 0), rad(15)); Q = lin((116, 74, 68)); s.boite((0, 0, 41.65), (1.45, 1.45, 1.75), Q, "mat"); [s.boite((x * .72, y * .72, 43.3), (.3, .3, .45), Q, evase=(.3, .3)) for x in (-1, 1) for y in (-1, 1)]
    for k in range(4): s.dans((0, 0, 0), k * math.pi / 2); s.faces([(.75, .48 * C(t), 42.5 + .48 * S(t)) for t in np.linspace(0, 6.283, 13)[:-1]], [tuple(range(12))], CR, "mat"); s.faces([(.765, .33 * C(t), 42.5 + .33 * S(t)) for t in np.linspace(0, 6.283, 11)[:-1]], [tuple(range(10))], OR, "mat"); s.fin()
    s.fin(); s.tour([(.5, 43.35), (.35, 43.7), (.12, 44.1), (.05, 44.4), (.025, 49.)], 6, FER, "metal")
    # la loggia vers le pont : trois baies, pilastres rouges et blancs, balcon sur console ; la Renommée au-dessus (simplifiée)
    a = rad(150); s.dans((0, 0, 0), a); Y = np.linspace(-1.9, 1.9, 9); av = lambda y, r: math.sqrt(max(r * r - y * y, 0))
    bloc(s, 3.2, 4.32, -2.1, 2.1, 14., 17.35, CR, "mat"); [s.faces([(4.34, y - w / 2, z0), (4.34, y + w / 2, z0), (4.34, y + w / 2, z1), (4.34, y - w / 2, z1)], [(0, 1, 2, 3)], VITRE * 1.4, "verre") for y, w, z0, z1 in ((0, 1.25, 14.1, 16.7), (-1.28, .6, 14.3, 16.5), (1.28, .6, 14.3, 16.5))]; s.faces([(4.34, .62 * C(t), 16.7 + .5 * S(t)) for t in np.linspace(0, math.pi, 9)], [tuple(range(9))], VITRE * 1.4, "verre")
    for y in (-.42, 0, .42): bloc(s, 4.33, 4.38, y - .025, y + .025, 14.1, 17.1, CR, "mat", "x")
    for z in (14.8, 15.5, 16.2, 16.7): bloc(s, 4.33, 4.38, -.62, .62, z - .025, z + .025, CR, "mat", "x")
    for y in (-1.78, -.82, .82, 1.78): [bloc(s, 4.2, 4.52, y - .15, y + .15, 14. + .3 * k, 14.3 + .3 * k, RG if k % 2 else CR, "mat", "xyY") for k in range(9)]; bloc(s, 4.2, 4.6, y - .2, y + .2, 16.7, 16.95, CR)
    F = [(y, 17.0 + 1.0 * math.sqrt(max(0, 1 - (y / 2.4) ** 2))) for y in np.linspace(-2.2, 2.2, 13)]
    for (y, z), (y2, z2) in zip(F, F[1:]): s.faces([(x, *p) for x in (4.72, 3.6) for p in ((y, z - .18), (y2, z2 - .18), (y2, z2 + .1), (y, z + .1))], [(0, 1, 2, 3), (3, 2, 6, 7), (4, 5, 1, 0)], CR, "mat")
    s.faces([(4.31, *p) for p in F] + [(4.31, 2.2, 16.95), (4.31, -2.2, 16.95)], [tuple(range(13)) + (13, 14)], CR, "mat")
    K = lambda f, r: [(r * f * C(t) + 3.7 * (1 - f) + (3.55 - 0) * f * 0 + 0., 2.15 * f * S(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)]; con = lambda f, z: [(3.75 + 1.35 * f * C(t), 2.1 * f * S(t), z) for t in np.linspace(-math.pi / 2, math.pi / 2, 11)]
    s.anneaux([con(.25, 12.35), con(.62, 12.8), con(.75, 13.3), con(1., 13.6), con(1.06, 13.7), con(1.06, 13.95)], lin((214, 184, 158)), "mat", ferme=False, rond=False); s.faces(con(1.06, 13.95), [tuple(range(11))], CR, "mat"); [s.poutre((*p[:2], 13.95), (*p[:2], 14.75), .12, CR, "mat") for p in con(.98, 0)[1:-1]]; R_ = con(.98, 14.82); [s.poutre(p, q, .22, CR, "mat", h=.15) for p, q in zip(R_, R_[1:])]
    sur = lambda y, z, d=0.: (math.sqrt(4.1 ** 2 - min(abs(y), 4.) ** 2) + d, y, z); tub = lambda P, r, c=CR: s.tuyau([sur(*p) for p in P], r, c, "mat", 7, (True, True))
    for k in np.linspace(-64, 64, 13): u = np.array([S(rad(k)), C(rad(k))]); L = min(3.75 / max(u[1], .01), 3.1); s.plat(sur(*(u * 1.75 + (0, 19.6)), .05), sur(*(u * L + (0, 19.6)), .05), .2, CR * 1.02, "mat", (1, 0, 0))      # rayons autour du haut-relief
    s.dans(sur(0, 19.55, .1)); s.tour([(.05, -.8), (.42, -.5), (.6, 0.), (.5, .45), (.08, .75)], 10, CR * .95, "mat", ex=.5); s.fin(); tub([(-.5, 20.35, .15), (0, 20.55, .3), (.5, 20.35, .15)], .13)      # cartouche, puis deux Renommées ailées (dessin simplifié)
    for h in (-1, 1):
        tub([(h * .55, 19.15, .2), (h * .75, 19.65, .32), (h * .95, 20.1, .34), (h * .95, 20.4, .3)], [.3, .29, .27, .09]); s.dans(sur(h * .98, 20.62, .32)); s.tour([(.03, -.2), (.16, -.1), (.18, .03), (.03, .2)], 7, CR, "mat"); s.fin()
        tub([(h * .5, 19.2, .2), (h * 1.15, 18.95, .34), (h * 1.75, 19.05, .24), (h * 2.45, 18.72, .1)], [.3, .33, .24, .07]); tub([(h * .3, 18.75, .15), (h * 1., 18.6, .24), (h * 1.7, 18.68, .18), (h * 2.7, 18.6, .06)], [.18, .22, .18, .06], CR * .92); tub([(h * .95, 20.15, .4), (h * 1.3, 20.2, .45), (h * 1.42, 20.55, .42)], [.1, .09, .07])
        for k in range(7): a = rad(12 + 13 * k); tub([(h * 1.1, 20.05, .12), (h * (1.1 + (.75 + .05 * k) * C(a) ), 20.0 + (.75 + .05 * k) * S(a), .16), (h * (1.1 + (1.35 - .05 * k) * C(a)), 19.92 + (1.3 - .03 * k) * S(a), .06)], [.1, .13, .04], CR * (.9 + .03 * (k % 3)))
        s.tuyau([sur(h * 1.05, 20.58, .45), sur(h * 1.75, 20.95, .5), sur(h * 2.15, 21.2, .5)], [.035, .05, .17], OR, "mat", 7)
    s.fin(); return s


# ---- copies, export
def copies(f, noms):                                                 # remplace chaque pièce modèle par ses copies, un nœud par bâtiment pour que la page n'affiche que le visible
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); C_ = bytearray(b[28 + n:]); ex = "EXT_mesh_gpu_instancing"; racine = J["scenes"][0]["nodes"]
    def acc(a, ty, ct=5126, nor=False):
        d = a.tobytes(); d += b"\0" * (-len(d) % 4); J["bufferViews"].append({"buffer": 0, "byteOffset": len(C_), "byteLength": len(d)}); C_.extend(d); J["accessors"].append({"bufferView": len(J["bufferViews"]) - 1, "componentType": ct, "count": len(a), "type": ty, **({"normalized": True} if nor else {})}); return len(J["accessors"]) - 1
    for nom in noms:
        i = next(k for k, x in enumerate(J["nodes"]) if x["name"] == "piece_" + nom); x = J["nodes"][i]; c, e = np.array(x.pop("translation")), x.pop("scale")[0]; x.pop("rotation", None); racine.remove(i)
        for bat in dict.fromkeys(l[-1] for l in COPIES[nom]):
            T, R, Q = [], [], []
            for x_, y_, z_, az, sx, sy, sz, *_ in (l for l in COPIES[nom] if l[-1] == bat): w = c * (sx, sz, sy); T.append((x_ + w[0] * C(az) + w[2] * S(az), z_ + w[1], -y_ - w[0] * S(az) + w[2] * C(az))); R.append((0, S(az / 2), 0, C(az / 2))); Q.append((sx * e, sz * e, sy * e))
            at = {k: acc(np.array(v, "<f4"), t) for k, v, t in (("TRANSLATION", T, "VEC3"), ("ROTATION", R, "VEC4"), ("SCALE", Q, "VEC3"))}; J["nodes"].append({"name": f"{bat}_{nom}", "mesh": x["mesh"], "extensions": {ex: {"attributes": at}}}); racine.append(len(J["nodes"]) - 1)
        x.pop("mesh")
    vivants = [k for k, x in enumerate(J["nodes"]) if k in racine]; J["nodes"] = [J["nodes"][k] for k in vivants]; J["scenes"][0]["nodes"] = list(range(len(vivants)))
    J["extensionsUsed"] = sorted({*J["extensionsUsed"], ex}); J["extensionsRequired"] = sorted({*J["extensionsRequired"], ex}); J["buffers"] = [{"byteLength": len(C_)}]; t = json.dumps(J, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(C_)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(C_), b"BIN\0") + C_)


FAIRE = dict(remparts=remparts, gouvernement=gouvernement, logis=logis, harnachement=harnachement, petit=petit_gouvernement, donjon=donjon, fer=fer_a_cheval, ponts=ponts, lu=tour_lu); BAT = "BATIMENT0000000302"; RUE = "LiDAR HD (places, hauteurs), photo aérienne et photos de rue Panoramax ; "
FICHE = {
    "chateau_remparts": dict(source=RUE + "pieds de mur descendus à 3 m sans mesure ; faces cachées au vol (ouest du Grand Logis, nord et est) placées d'après leur crête ; petites ouvertures d'après les photos, supposées au sud", masque=[BAT + k for k in ("931844", "931877", "931879", "931880", "931881", "931882", "931883")]),
    "chateau_grand_gouvernement": dict(source=RUE + "baies de la cour mesurées, leur dessin (meneaux, portes) supposé ; perron et porche mesurés, balustrades supposées", masque=[BAT + "931878"]),
    "chateau_grand_logis": dict(source=RUE + "baies et lucarnes de la cour mesurées, leur décor supposé ; dessin des loges de la Couronne d'or supposé (planchers mesurés) ; pointe de la grande flèche d'après deux photos", masque=[BAT + "931878"]),
    "chateau_harnachement": dict(source=RUE + "façade est mesurée ; ouest, nord et sud composées sur la même trame", masque=[BAT + "930355"]),
    "chateau_petit_gouvernement": dict(source=RUE + "toits mesurés ; façade sur cour supposée", masque=[BAT + "931884"]),
    "chateau_vieux_donjon": dict(source=RUE + "côté ouest caché par les arbres, tracé d'après la photo aérienne ; baies supposées", masque=[]),
    "chateau_fer_a_cheval": dict(source=RUE + "façade sur cour supposée", masque=[]),
    "chateau_ponts": dict(source=RUE + "tabliers mesurés ; arches du pont d'entrée supposées, nombre de piles du pont nord approché", masque=[]),
    "tour_lu": dict(source="LiDAR HD (axe, profil) et photos de rue Panoramax ; aiguille au-dessus de 44,4 m d'après une photo ; sculptures simplifiées, arrière du fût supposé", masque=[BAT + "932677"])}


if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); B.PERIODE.update(PERIODE); I.MATS.clear(); I.MATS.update(MATS); I.images = images; mats = I.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu: s = f(); N[s.nom] = (B.Pont.pose(s, mats), s)
    pieces = {}
    for t in COPIES: s = Ch("piece_" + t); MODELES[t][0](s); pieces[t] = B.Pont.pose(s, mats)
    f = D + "emblemes_chateau.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/chateau_essai.glb"
    if os.environ.get("CHATEAU_BLEND"):                              # contrôle : la scène complète, copies comprises, pour les rendus et la comparaison au LiDAR
        import mathutils as mu
        for t, L in COPIES.items():
            for x, y, z, az, sx, sy, sz, *_ in L: o = bpy.data.objects.new("c_" + t, bpy.data.objects["piece_" + t].data); o.matrix_world = mu.Matrix.Translation((x, y, z)) @ mu.Matrix.Rotation(az, 4, "Z") @ mu.Matrix.Diagonal((sx, sy, sz, 1)); bpy.context.scene.collection.objects.link(o)
        for t in COPIES: bpy.data.objects["piece_" + t].hide_render = True
        bpy.ops.wm.save_as_mainfile(filepath=os.environ["CHATEAU_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="JPEG", export_jpeg_quality=80, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); copies(f, list(COPIES)); par = {k: sum(pieces[t] for t, L in COPIES.items() for l in L if l[-1] == k) for k in N}
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(float(np.mean(np.array(s.V)[:, 0]) + s.o[0]), 2), y=round(float(np.mean(np.array(s.V)[:, 1]) + s.o[1]), 2), azimut=0., triangles=t + par[k], **FICHE[k]) for k, (t, s) in N.items()]}
        J["masque"] = sorted({c for e in J["emblemes"] for c in e["masque"]}); json.dump(J, open(D + "emblemes_chateau.json", "w"), ensure_ascii=False, indent=1)
    print("TRIANGLES", {k: (v[0], par[k]) for k, v in N.items()}, "PIÈCES", {t: (pieces[t], len(L)) for t, L in COPIES.items()}, "TOTAL", sum(v[0] + par[k] for k, v in N.items()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
