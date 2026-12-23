"""La tour Bretagne, le théâtre Graslin, le passage Pommeraye et le musée d'Arts, modelés d'après le LiDAR (cotes), la photo aérienne et les photos de rue (forme, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_centre.py -- [bretagne|graslin|pommeraye|musee...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_centre.glb, repère « île », Y vers le haut, et emblemes_centre.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py : chaque bâtiment a son repère (u vers le fond, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/centre_essai.glb ; « tout » les fait tous au même endroit. CENTRE_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, time
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_eglises as G
B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, decale, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.decale, G.COPIES, G.MODELES
G.MATS.update(tuffeau=(.95, 0), pierre=(.95, 0), bossage=(.95, 0), moellon=(.96, 0), beton=(.95, 0), tole=(.82, 0), zinc=(.78, 0), verre=(.55, 0), verriere=(.6, 0), bande=(.6, 0), lettres=(.8, 0), garde_fer=(.8, 0), garde_balustre=(.95, 0), garde_claustra=(.9, 0)); G.PERIODE.update(bossage=2.32, beton=5., tole=2.4, zinc=4.8, verriere=1., bande=1., lettres=1.)
PI, PI_S, PI_G, GRAN = lin((240, 230, 210)), lin((218, 207, 186)), lin((184, 176, 160)), lin((158, 145, 126)); BET, BET_C, BLANC, TOLE = lin((182, 174, 163)), lin((206, 199, 188)), lin((214, 212, 205)), lin((158, 162, 166)); BRONZE, NOIR, ARD, ZINC, BLEU = lin((70, 67, 65)), lin((34, 34, 36)), lin((98, 102, 110)), lin((158, 163, 168)), lin((78, 84, 88)); CREME, BORD, FER, BOIS, OR = lin((226, 214, 188)), lin((100, 32, 42)), lin((44, 50, 50)), lin((214, 208, 196)), lin((214, 186, 120))


# ---- textures propres au centre
def images(base=G.images):
    o = base(); g = np.random.default_rng(3); import tempfile; R = tempfile.mkdtemp()
    def b(N, py, px): a = g.random((py, px)); y, x = np.arange(N) * py / N, np.arange(N) * px / N; i, j = y.astype(int), x.astype(int); f, e = (y - i)[:, None], (x - j)[None]; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); k, l = (i + 1) % py, (j + 1) % px; return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, l] * (1 - f) * e + a[k][:, j] * f * (1 - e) + a[k][:, l] * f * e
    def garde(nom, c, q=80, ext="jpg"): H, W = c.shape[:2]; a = np.ones((H, W, 4), "f4"); a[..., :c.shape[2]] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + nom, W, H, alpha=c.shape[2] == 4); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG" if ext == "jpg" else "PNG"; f = f"{R}/{nom}.{ext}"; im.save(filepath=f, quality=q); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_" + nom; o[nom] = im
    def blocs(N, rangs, lmin, lmax, per, joint, dj, ecart):          # assises réglées, un ton par pierre
        c = np.ones((N, N, 3))
        for r in range(rangs):
            x = int(g.uniform(0, N)); fin = x + N; y0, y1 = r * N // rangs, (r + 1) * N // rangs
            while x < fin: l = int(g.uniform(lmin, lmax) * N / per); l = fin - x if fin - x - l < lmin * N / per * .7 else l; w = np.arange(x, x + l) % N; c[y0:y1, w] = (1 + g.normal(0, ecart)) * np.array([1, 1 + g.normal(0, ecart * .2), 1 + g.normal(0, ecart * .5)]); c[y0:y1, w[:joint]] *= dj; c[y0:y0 + joint, w] *= dj; x += l
        return c
    N = 640; s = np.clip((.6 * b(N, 3, 50) + .4 * b(N, 6, 110) - .56) / .3, 0, 1); c = blocs(N, 14, .5, 1.05, 4.8, 2, .90, .016) * (.985 - .07 * s - .05 * np.clip((b(N, 6, 6) - .5) / .3, 0, 1) + .03 * b(N, 150, 150))[..., None]; garde("tuffeau", c, 78)       # pierre de taille ravalée : joints fins, peu de coulures
    N = 384; c = blocs(N, 8, .45, .95, 3.2, 3, .74, .05) * (.90 + .14 * b(N, 90, 90) - .10 * b(N, 9, 9))[..., None]; garde("moellon", c, 76)                    # granite en assises
    N = 256; t = (np.arange(N)[:, None] + .5) / N; q = (t * 4) % 1; c = np.interp(q, [0, .05, .10, .16, .86, .93, 1], [.50, .56, 1.10, 1., .97, .84, .55]) * np.ones((1, N)) * (.98 - .05 * b(N, 4, 30) + .03 * b(N, 90, 90)); garde("bossage", np.repeat(c[..., None], 3, 2), 78)     # refends horizontaux tous les 58 cm
    N = 512; y, x = (np.arange(N)[:, None] + .5) / N, (np.arange(N)[None] + .5) / N; k = lambda c: np.repeat(c[..., None], 3, 2)
    s = np.clip((.6 * b(N, 2, 40) + .4 * b(N, 5, 90) - .5) / .3, 0, 1); c = .94 - .05 * b(N, 6, 6) - .13 * s + .05 * b(N, 150, 150) - .04 * b(N, 40, 40); c = c * np.where(((y * 4) % 1 < .012) | ((x * 2) % 1 < .006), .78, 1); garde("beton", k(c), 74)                                       # banches et coulures
    N = 256; y, x = (np.arange(N)[:, None] + .5) / N, (np.arange(N)[None] + .5) / N; t = (x * 8) % 1; c = np.interp(t, [0, .08, .42, .5, .58, .92, 1], [.55, .97, 1., .80, .62, .66, .55]) * np.ones((N, 1)) * (.95 + .05 * b(N, 5, 16)); garde("tole", k(c), 78)                                      # tôle nervurée, une nervure tous les 30 cm
    t = (x * 8) % 1; c = (.93 - .10 * b(N, 5, 5) + .04 * b(N, 60, 60)) * np.where(t < .035, .70, np.where(t < .075, 1.08, 1)) * np.where((y * 2) % 1 < .008, .78, 1); garde("zinc", k(c), 78)                                                                                                        # joints debout tous les 60 cm
    c = np.ones((N, N, 3)) * np.array([.68, .725, .735]) * (.80 + .20 * b(N, 4, 4))[..., None]; m = np.minimum((x * 4) % 1, 1 - (x * 4) % 1); c *= np.where(m < .07, .42, 1)[..., None]; c *= np.where((y * 2) % 1 < .03, .55, 1)[..., None]; garde("verriere", c, 80)                                # une travée : quatre petits bois
    M = 512; c = np.zeros((M, M, 3)); nx, ny = 13, 8                 # tour : 13 travées sur 8 étages, vitres bronze plus ou moins claires, stores
    for i in range(ny):
        for j in range(nx):
            y0, y1, x0, x1 = i * M // ny, (i + 1) * M // ny, j * M // nx, (j + 1) * M // nx; v = g.uniform(.90, 1.10); c[y0:y1, x0:x1] = np.array([.36, .37, .385]) * v; h = y1 - y0
            if g.random() < .16: c[y0:y0 + int(h * g.uniform(.2, .75)), x0:x1] = np.array([.47, .455, .435]) * g.uniform(.85, 1.05)
            c[y0:y1, x0:x0 + 2] = .16; c[y1 - 3:y1, x0:x1] = .20
    garde("bande", c, 80)
    N = 256; a = np.zeros((N, N, 4)); a[..., :3] = 1; X = (x * 4) % 1 - .5; Y = 1 - y                               # balcon de fer : quatre barreaux par module, volutes en frise
    m = (np.abs(X) < .085) & (Y > .05); m |= (Y < .07) | (Y > .93) | (np.abs(Y - .74) < .02) | (np.abs(Y - .17) < .018); X2 = (x * 2) % 1 - .5
    for cx in (-.24, .24): r = np.hypot((X2 - cx) * .5, Y - .835); m |= np.abs(r - .062) < .017
    m |= np.abs(np.hypot(X2 * .5, Y - .45) - .07) < .018; a[..., 3] = m; garde("garde_fer", a, ext="png")
    a = np.ones((N, N, 4)) * np.array([.92, .92, .92, 1]); X = np.abs((x * 3) % 1 - .5); L = np.interp(1 - y, [0, .06, .1, .2, .38, .62, .8, .88, .94, 1], [.36, .36, .2, .27, .31, .17, .14, .24, .36, .36]); a[X > L, 3] = 0; a[..., :3] *= (1.05 - .9 * (X / .5) ** 2)[..., None]; garde("garde_balustre", a, ext="png")      # trois balustres par module
    a = np.ones((N, N, 4)); X = (x * 2) % 1 - .5; t = np.abs(y - .5); m = t < .37 * np.clip(1 - (np.abs(X) / .49) ** 1.35, 0, 1); a[m, 3] = 0; a[..., :3] *= (.70 + .30 * np.clip(np.abs(X) * 2.2, 0, 1) * (1 - t))[..., None]; garde("garde_claustra", a, ext="png")                          # claustras : deux yeux par module
    garde("lettres", _lettres(), 86); return o


# enseigne « PASSAGE POMMERAYE », lettres claires sur l'ombre de l'arche : petites lettres-bâtons dessinées au trait
TRAITS = dict(P="0,0 0,6 3,6 4,5 4,4 3,3 0,3", A="0,0 2,6 4,0|1,2 3,2", S="0,.6 1,0 3,0 4,1 4,2 3,3 1,3 0,4 0,5 1,6 3,6 4,5.4", G="4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1 4,3 2.4,3", E="4,0 0,0 0,6 4,6|0,3 3,3", O="1,0 0,1 0,5 1,6 3,6 4,5 4,1 3,0 1,0", M="0,0 0,6 2,2.4 4,6 4,0", R="0,0 0,6 3,6 4,5 4,4 3,3 0,3|2,3 4,0", Y="0,6 2,3 4,6|2,3 2,0", V="0,6 2,0 4,6", I="2,0 2,6", T="0,6 4,6|2,6 2,0", Z="0,6 4,6 0,0 4,0", L="0,6 0,0 4,0")


def _lettres():
    W, H = 512, 256; o = np.zeros((H, W)); Y, X = np.mgrid[0:H, 0:W].astype(float); Y = H - Y
    for mot, z, h, l in (("VISITEZ", 214, 20, 150), ("LE", 182, 17, 34), ("PASSAGE", 112, 44, 370), ("POMMERAYE", 34, 46, 480)):
        n = len(mot); p = l / (n - .28); w = p * .72
        for k, c in enumerate(mot):
            for t in TRAITS[c].split("|"):
                P = [tuple(map(float, q.split(","))) for q in t.split()]; P = [(W / 2 - l / 2 + k * p + a / 4 * w, z + b / 6 * h) for a, b in P]
                for (a, b), (e, f) in zip(P, P[1:]): d = np.array([e - a, f - b]); u = np.clip(((X - a) * d[0] + (Y - b) * d[1]) / (d @ d), 0, 1); o = np.maximum(o, np.clip(h * .085 + 1 - np.hypot(X - a - u * d[0], Y - b - u * d[1]), 0, 1))
    return np.array([.13, .12, .115]) * (1 - o[..., None]) + np.array([.93, .86, .66]) * o[..., None]


G.images = images


# ---- outils
def cote(P, d):                                                      # ligne parallèle à une ligne brisée ouverte, à d vers la droite du parcours
    P = np.asarray(P, float); e = np.diff(P[:, :2], axis=0); e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9; n = np.c_[e[:, 1], -e[:, 0]]; m = np.vstack([n[:1] * 2, n[:-1] + n[1:], n[-1:] * 2]); k = (m * m).sum(1)[:, None] / 2; Q = P.copy(); Q[:, :2] += m / np.maximum(k, .7) * d; return Q


OPAQUES = {}                                                         # modèles qui cachent ce qu'il y a derrière eux
FEN = {}                                                             # fenêtres : a demi-largeur, h hauteur, c flèche de l'arc


class Bat(G.Eglise):
    def dalle(s, P, col, m="zinc", trous=()):                        # polygone horizontal ou gauche, tourné vers le haut : P en (u, v, z)
        L = [list(P)] + [list(t) for t in trous]; V = [q for l in L for q in l]; F = []
        for t in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in l] for l in L]): a, b, c = (np.array(V[i][:2]) for i in t); F.append(tuple(t) if (b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0] > 0 else tuple(t)[::-1])
        s.faces(V, F, col, m)

    def lame(s, A, C, col, m="beton", rond=False): n = len(A); s.faces([*map(tuple, A), *map(tuple, C)], [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], col, m, rond)      # surface tendue entre deux lignes de même longueur

    def cadre(s, x0, x1, z0, z1, l, y, d, col, m="orne", bas=True):   # quatre tasseaux autour d'un panneau
        for a, b, c, e in ((x0, x1, z1 - l, z1), (x0, x0 + l, z0, z1 - l), (x1 - l, x1, z0, z1 - l)) + (((x0 + l, x1 - l, z0, z0 + l),) if bas else ()): s.boite(((a + b) / 2, y - d / 2, c), (b - a, d, e - c), col, m)

    def grille(s, x0, x1, z0, z1, y, motif="fer", pas=1., col=FER, n=None): n = n or max(1, round((x1 - x0) / pas)); s.faces([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], col, "garde_" + motif, True, [(0, 0), (n, 0), (n, 1), (0, 1)])

    def balcon(s, x0, x1, z, p=.55, h=.95, dalle=.16, col=PI_S):       # dalle de pierre et garde-corps de fer sur trois côtés
        if dalle: s.boite(((x0 + x1) / 2, -p / 2, z - dalle), (x1 - x0, p, dalle), col, "orne")
        s.grille(x0 + .06, x1 - .06, z, z + h, -p + .07, pas=.9); [s.faces([(x, -.02, z), (x, -p + .07, z), (x, -p + .07, z + h), (x, -.02, z + h)], [(0, 1, 2, 3)], FER, "garde_fer", True, [(0, 0), (.5, 0), (.5, 1), (0, 1)]) for x in (x0 + .06, x1 - .06)]; s.boite(((x0 + x1) / 2, -p + .07, z + h - .02), (x1 - x0 - .1, .06, .05), FER, "orne")

    def balustrade(s, P, z, h=1.1, col=PI_S, des=0., ferme=False, m="balustre", ep=.26):   # balustres découpés sur deux faces, socle, tablette, dés de pierre tous les « des » mètres
        P = [np.array(p[:2], float) for p in P]
        for a, b in zip(P, P[1:] + (P[:1] if ferme else [])):
            L = np.linalg.norm(b - a); e = (b - a) / L; q = np.array([e[1], -e[0]]) * ep / 2; n = max(1, round(L / (h * .8)))
            for k in (1, -1): s.faces([(*(a + k * q * .7), z + .15), (*(b + k * q * .7), z + .15), (*(b + k * q * .7), z + h - .14), (*(a + k * q * .7), z + h - .14)], [(0, 1, 2, 3)], col, "garde_" + m, True, [(0, 0), (n, 0), (n, 1), (0, 1)])
            for z0, z1 in ((z, z + .16), (z + h - .15, z + h)): s.faces([(*(p + k * q * 1.15), y) for p in (a, b) for k, y in ((1, z0), (1, z1), (-1, z1), (-1, z0))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], col, "orne")
            if des:
                for t in np.linspace(0, 1, max(2, round(L / des) + 1)): p = a + (b - a) * t; s.boite((*p, z), (ep * 1.7, ep * 1.7, h + .04), col, "orne", rz=math.atan2(e[1], e[0]), dessous=False)

    def baie(s, nom, x=0., z=0., y=0., sx=1., sz=1.):
        if nom not in FEN: return super().baie(nom, x, z, y, sx, sz)
        s.copie(nom, (x, y, z), 0, (sx, 1, sz)); return [(x + p * sx, z + q * sz) for p, q in trou(nom)]

    def elague(s):                                                   # comme G.Eglise.elague, mais les grilles et balustres découpés ne cachent rien
        V = np.array(s.V); W, F = [V], [tuple(f) for f, m in zip(s.F, s.M) if not m.startswith("garde_")]; n = len(V); c, i = cos(s.az), sin(s.az); R = np.eye(4); R[:2, :2] = [[c, -i], [i, c]]; R[:3, 3] = s.o; R = np.linalg.inv(R)
        for (e, nom), M in COPIES.items():
            if e == s.nom and nom in OPAQUES: o = MODELES[nom](nom); P = np.c_[np.array(o.V), np.ones(len(o.V))]; H = [f for f, m in zip(o.F, o.M) if not m.startswith("garde_")]; [(W.append((P @ (R @ m).T)[:, :3]), F.extend(tuple(j + n + k * len(P) for j in f) for f in H)) for k, m in enumerate(M)]; n += len(P) * len(M)
        arbre = BVHTree.FromPolygons(np.concatenate(W).tolist(), F); k = np.arange(130) + .5; z = 1 - 1.45 * k / 130; a = k * pi * (1 + 5 ** .5); D_ = [Vector(d) for d in np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z][np.random.default_rng(1).permutation(130)]]
        def libre(p, d):                                             # vers le ciel, ou vers un point du sol à ciel ouvert
            if arbre.ray_cast(p, d)[0] is not None: return False
            if d.z > -.02: return True
            g = s.sol(p.x, p.y) + 1.; q = p + d * ((g - p.z) / d.z); return p.z > g and arbre.ray_cast(Vector((q.x, q.y, g)), Vector((0, 0, 1)))[0] is None
        def vue(f):
            P = V[list(f)]; m = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(m); m = Vector(m / l) if l > 1e-9 else Vector((0, 0, 1)); g = max(2, min(12, int(np.ptp(P, 0).max() / .5) + 2)); Q = []
            for j in range(1, len(P) - 1): Q += [Vector(P[0] * (1 - u - v) + P[j] * u + P[j + 1] * v) for u in (np.arange(g) + .15) / (g - .7) for v in (np.arange(g) + .15) / (g - .7) if u + v < .98]
            Q += [Vector(p + (P.mean(0) - p) * .04) for p in P]; np.random.default_rng(2).shuffle(Q)
            return any(libre(q + (m if d.dot(m) > 0 else -m) * .012, d) for d in D_ for q in Q)
        vus = {}
        for i, (f, k) in enumerate(zip(s.F, s.K)): vus[k] = vus.get(k) or i in getattr(s, "gardes", ()) or vue(f)      # gardes : ce qu'on ne voit que de loin, par une porte
        g = [vus[k] for k in s.K]; s.F, s.M, s.L = ([x for x, k in zip(l, g) if k] for l in (s.F, s.M, s.L)); u = sorted({i for f in s.F for i in f}); j = dict(zip(u, range(len(u)))); s.V, s.C, s.U = ([l[i] for i in u] for l in (s.V, s.C, s.U)); s.F = [tuple(j[i] for i in f) for f in s.F]; return s


# ---- modèles copiés
def modele(opaque=True):
    def f(g): MODELES[g.__name__] = g; OPAQUES.update({g.__name__: 1} if opaque else {}); return g
    return f


def trou(nom): f = FEN[nom]; a, h, c = f["a"], f["h"], f.get("c", 0); return [(a, 0)] + ([(a, h), (-a, h)] if not c else [(x, z) for x, z in arc(a, h - c, h, 0, f.get("n", 3))]) + [(-a, 0)]


def fenetre(nom):                                                    # chambranle, tableau, vitre, menuiserie ; corniche, balconnet, volets selon la fiche
    f = dict(p=.28, ch=.16, b=2, tr=(.62,), cadre=BOIS, cor=0, fer=0, vit=BLEU, app=1, cc=PI, plat=0); f.update(FEN[nom]); s = Bat(nom); a, h, c, p, ch, C = f["a"], f["h"], f.get("c", 0), f["p"], f["ch"], f["cadre"]; K = trou(nom); s.ruban(K, 0, K, p, f["cc"] * .93, "orne")
    if ch: K2 = [(a + ch, 0)] + ([(a + ch, h + ch), (-a - ch, h + ch)] if not c else [(x, z) for x, z in arc(a, h - c, h, ch, f.get("n", 3))]) + [(-a - ch, 0)]; s.ruban(K2, -.05, K, -.05, f["cc"], "orne"); s.ruban(K2, 0, K2, -.05, f["cc"] * .9, "orne")
    s.mur(K, (), f["vit"], "verre", p); w = .07; y = p - .03; q = lambda x0, x1, z0, z1, k=1.: s.faces([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], C * k, "bois"); zt = lambda x: h if not c else float(np.interp(-x, [-x for x, _ in K[1:-1]], [z for _, z in K[1:-1]]))
    if C is not None:
        for k in range(f["b"] + 1): x = -a + 2 * a * k / f["b"]; l = w if 0 < k < f["b"] else w * 1.4; x0, x1 = max(-a, x - l), min(a, x + l); q(x0, x1, 0, min(zt(max(-a, min(a, x0))), zt(x1)) if c else h)
        for t in (0, *f["tr"], 1): z = h * t if t < 1 or not c else h - .02; q(-a, a, max(0, z - w * .8), min(h, z + w * .8)) if not (t == 1 and c) else None
    if f["app"]: s.boite((0, -.06, -.16), (2 * a + 2 * ch + .1, .2, .16), f["cc"] * .92, "orne")
    if f["cor"]: s.boite((0, -.12, h + ch + .12), (2 * a + 2 * ch + .3, .28, .16), f["cc"], "orne"); s.boite((0, -.03, h + ch), (2 * a + 2 * ch, .1, .14), f["cc"], "orne", dessous=False)
    if f["cor"] > 1: s.faces([(-a, -.08, h + ch + .28), (a, -.08, h + ch + .28), (a * .5, -.1, h + ch + .55), (0, -.12, h + ch + .75), (-a * .5, -.1, h + ch + .55)], [(0, 1, 2, 3, 4)], f["cc"] * .93, "orne")
    if f["fer"] == 1: s.grille(-a, a, .0, .9, .0, pas=.9)
    if f["fer"] == 2: s.balcon(-a - .3, a + .3, 0.)
    return s


@modele(False)
def colonne(_):                                                      # colonne corinthienne de 1 m de haut (chapiteau compris) et .11 m de diamètre au pied : base attique, fût lisse galbé, deux rangs de feuilles, volutes, tailloir
    s = Bat("colonne"); r = .055; s.boite((0, 0, 0), (.150, .150, .014), PI_S, "orne", dessous=False); s.tour([(r * 1.34, .014), (r * 1.38, .021), (r * 1.18, .028), (r * 1.22, .037), (r * 1.02, .043)], 12, PI_S, "orne"); s.tour([(r, .043), (r * .985, .32), (r * .93, .62), (r * .86, .885)], 12, PI, "orne"); s.tour([(r * .95, .885), (r * .95, .893), (r * .86, .893), (r * .92, .96), (r * 1.2, .982)], 12, PI_S * .8, "orne")
    for k in range(16):                                              # feuilles d'acanthe recourbées
        a = (k + (.5 if k > 7 else 0)) * pi / 4; z0, z1, e = (.895, .930, 1.0) if k < 8 else (.915, .957, 1.06); w = .020; o, t = np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)]); R0, R1, R2 = r * .93 * e, r * 1.02 * e, r * 1.36 * e
        s.faces([(*(o * R0 - t * w), z0), (*(o * R0 + t * w), z0), (*(o * R1 + t * w * .8), z1 - .006), (*(o * R1 - t * w * .8), z1 - .006), (*(o * R2), z1 - .004)], [(0, 1, 2, 3), (3, 2, 4)], PI_S * (1. if k < 8 else .95), "orne", True)
    for k in range(4): a = pi / 4 + k * pi / 2; o, t = np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)]); s.faces([(*(o * r * .9 - t * .008), .95), (*(o * r * .9 + t * .008), .95), (*(o * .099 + t * .009), .966), (*(o * .099 - t * .009), .966), (*(o * .092 + t * .008), .982), (*(o * .092 - t * .008), .982)], [(0, 1, 2, 3), (3, 2, 4, 5)], PI_S, "orne")
    P = [(x * a, y * b) for x, y, a, b in ((-1, -1, .070, .074), (0, -1, 0, .058), (1, -1, .070, .074), (1, 0, .058, 0), (1, 1, .070, .074), (0, 1, 0, .058), (-1, 1, .070, .074), (-1, 0, .058, 0))]; s.etages([(.982, P), (1., P)], PI_S, "orne", (True, False)); return s


@modele(False)
def muse(_):                                                         # statue drapée de 1 m, bras accoudé, sur sa plinthe
    s = Bat("muse"); c = lin((214, 206, 192)); s.boite((0, 0, 0), (.36, .30, .05), c, "orne", dessous=False); s.tour([(.150, .05), (.128, .16), (.118, .36), (.135, .50), (.108, .60), (.150, .73), (.125, .80), (.045, .835), (.045, .86)], 8, c, "orne", ex=1.1, ey=.78); s.dans((0, -.01, 0)); s.tour([(.045, .85), (.072, .90), (.066, .955), (0, 1.)], 7, c, "orne"); s.fin()
    s.tuyau([(-.13, 0, .76), (-.205, -.02, .60), (-.10, -.12, .52)], [.042, .036, .028], c, "orne", 5); s.tuyau([(.13, 0, .76), (.19, -.05, .62), (.12, -.11, .74)], [.042, .036, .028], c, "orne", 5); s.faces([(-.12, -.10, .06), (.03, -.135, .06), (.10, -.10, .55), (-.10, -.09, .62)], [(0, 1, 2, 3)], c * .93, "orne"); return s


@modele(False)
def modillon(_): s = Bat("modillon"); s.faces([(-.5, 0, 0), (.5, 0, 0), (.5, -.35, 0), (-.5, -.35, 0), (.5, -1, .7), (-.5, -1, .7), (.5, -1, 1), (-.5, -1, 1), (.5, 0, 1), (-.5, 0, 1)], [(1, 0, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], PI_S * .93, "orne"); s.faces([(e * .5, y, z) for e in (1, -1) for y, z in ((0, 0), (-.35, 0), (-1, .7), (-1, 1), (0, 1))], [(0, 4, 3, 2, 1), (5, 6, 7, 8, 9)], PI_S * .88, "orne"); return s     # console de 1 m, à mettre à l'échelle


def modillons(s, x0, x1, z, pas, l, p, h, y=0.): n = max(2, round((x1 - x0) / pas) + 1); [s.copie("modillon", (x, y, z), 0, (l, p, h)) for x in np.linspace(x0, x1, n)]


def corniche(s, x0, x1, z, d, h, retour=0., m="orne", col=PI_S):      # architrave, frise, larmier ; z : le dessus
    R = ((0, -h), (.10, -h), (.10, -h * .72), (.04, -h * .68), (.04, -h * .34), (d * .42, -h * .22), (d, -h * .15), (d, 0), (0, d * .12)); [s.faces([(x0 - p * retour, -p, z + a), (x1 + p * retour, -p, z + a), (x1 + q * retour, -q, z + b), (x0 - q * retour, -q, z + b)], [(0, 1, 2, 3)], col, m) for (p, a), (q, b) in zip(R, R[1:])]


def ceinture(s, P, z, R, col=PI_S, m="orne", ouvert=False):          # moulure qui fait le tour d'un plan (sens direct) ; R : profil (saillie, hauteur)
    for (p, a), (q, b) in zip(R, R[1:]):
        if ouvert: s.lame([(*x[:2], z + a) for x in cote(P, p)], [(*x[:2], z + b) for x in cote(P, q)], col, m)
        else: A, C = decale(P, p), decale(P, q); s.lame([(*x, z + a) for x in [*A, A[0]]], [(*x, z + b) for x in [*C, C[0]]], col, m)


# ---- la tour Bretagne : origine sous le fût, u vers le nord-est, v vers le nord-ouest
SOL_T = G.sol((-26, -10, 5, 20, 38), (-28, -20, -8, 8, 15), ((11., 10.8, 10.2, 9.2, 8.4), (18.6, 18., 14., 10., 8.4), (19.4, 19.5, 19., 9.5, 8.9), (20., 20.5, 20.5, 11., 10.5), (21., 21.2, 21.1, 12.1, 11.5)))


def rive(s, P, h=1.05, w=4.2, dh=2.4, lip=.55, ep=.28, col=BET_C, lisse=True):       # bord de rampe ou de terrasse : garde-corps de béton, sous-face relevée en soucoupe ; P : ligne extérieure à l'altitude de la dalle
    P = np.asarray(P, float); L = lambda d, dz: cote(P, d) + [0, 0, dz]
    for a, b, c in (((-ep, 0), (-ep, h), .95), ((-ep, h), (0, h), 1.), ((0, h), (0, h - lip), 1.), ((0, h - lip), (-w, -dh), .86)): s.lame(L(*b), L(*a), col * c, "beton")
    if lisse:
        Q = L(-.12, h + .24); [s.poutre(a, b, .07, CREME, "orne") for a, b in zip(Q, Q[1:])]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        for t in np.arange(1., d[-1], 2.6): q = np.array([np.interp(t, d, Q[:, k]) for k in range(3)]); s.poutre(q - [0, 0, .26], q, .05, CREME, "orne", cotes=3)


def bretagne():
    s = Bat("tour_bretagne", 721., 1304.6, 40.3, SOL_T); z0, z1 = 36.4, 121.9; et = 2.957
    # fût : croix aux angles rentrants, façades de verre bronze entre raidisseurs, poteaux d'angle de béton clair
    X = [(-14., -10.), (-11.1, -10.), (-11.1, -12.9), (11.2, -12.9), (11.2, -9.9), (13.9, -9.9), (13.9, 12.2), (11.1, 12.2), (11.1, 15.05), (-11.2, 15.05), (-11.2, 12.3), (-14., 12.3)]; s.etages([(z0, X), (z1, X)], BRONZE * .8, "orne"); I = decale(X, -.6); s.dalle([(*p, z1) for p in X], BRONZE * 1.5, "zinc", [[(*p, z1) for p in I]]); s.etages([(z1, I), (z1 - 1.2, I)], BRONZE * 1.6, "orne"); s.dalle([(*p, z1 - 1.2) for p in I], PI_G * .8, "beton")
    for a, b, c, d in ((-13.25, -11.0, -12.05, -9.95), (11.15, 13.2, -12.05, -9.85), (11.05, 13.2, 12.15, 14.25), (-13.25, -11.15, 12.25, 14.25)): s.etages([(z0 - 1.5, rect(a, b, c, d)), (117.5, rect(a, b, c, d))], BET_C * 1.08, "beton", (False, True))
    for u, v, w, L in ((-14., 1.15, "o", 11.15), (13.9, 1.15, "e", 11.05), (-.05, 15.05, "n", 11.15), (.05, -12.9, "s", 11.15)):
        s.face(u, v, w); n = 13; k = (z1 - z0) / et; s.faces([(-L, -.03, z0), (L, -.03, z0), (L, -.03, z1 - .4), (-L, -.03, z1 - .4)], [(0, 1, 2, 3)], lin((205, 200, 196)), "bande", True, [(0, 0), (1, 0), (1, k / 8), (0, k / 8)])
        for j in range(int(k) + 1):                                  # allèges : un bandeau par étage
            a = z0 + j * et; b = min(a + 1.12, z1); s.faces([(x, y, z) for y, z in ((-.03, a), (-.10, a), (-.10, b), (-.03, b)) for x in (-L, L)], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], lin((104, 99, 95)) * (1 + .10 * sin(j * 2.4)), "orne")
        for j in range(n + 1): x = -L + 2 * L * j / n; s.faces([(x + e, y, z) for z in (z0 - .1, z1 + .02) for e, y in ((-.075, 0), (-.075, -.34), (.075, -.34), (.075, 0))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)], BRONZE * .62, "orne")
        s.fin()
    # attique et édicules techniques
    zb = 120.7; A = [(-11.4, -7.5), (-9., -10.3), (8.6, -10.3), (11.5, -7.4), (11.5, -4.6), (-6.3, -4.6), (-6.3, 9.3), (-11.4, 9.3)]; H = [(-6.3, -4.6), (11.5, -4.6), (11.5, 9.), (8.3, 12.6), (-6.3, 12.6)]
    for P, z in ((A, 126.), (H, 134.7)): s.etages([(zb, P), (z - .5, P)], BRONZE * 1.05, "tole"); ceinture(s, P, z, ((0, -.5), (.1, -.5), (.1, 0), (-.3, 0)), BRONZE * .8); s.dalle([(*p, z - .03) for p in P], PI_G * .75, "beton", [[(*p, z) for p in rect(-5.8, 4.8, 8.3, 11.)]] if P is H else ())
    P = rect(-5.8, 4.8, 8.3, 11.); s.etages([(134.67, P), (133.2, P)], TOLE * .6, "tole"); s.dalle([(*p, 133.2) for p in P], PI_G * .6, "beton")
    for (a, b, c, d), y, z, q in (((4.6, 9.8, -3.5, 7.5), 134.6, 136.5, TOLE), ((-5.3, 2.2, -3.8, -1.3), 134.6, 137.2, TOLE * .8), ((-6., 4.4, -1.3, .4), 134.6, 135.9, TOLE * .8), ((-8., 4.6, 2.2, 8.), 126., 145.3, BLANC), ((-3.8, 4.8, -9., -6.5), 125.9, 128.3, TOLE), ((-7.9, -6.2, -1., 1.3), 125.9, 130.5, TOLE * .9), ((-9.3, -7.9, -1.1, 2.1), 125.9, 128.1, TOLE * .9), ((-4.1, 3., 9.1, 10.95), 133.2, 135.35, TOLE)): s.etages([(y, rect(a, b, c, d)), (z, rect(a, b, c, d))], q, "tole", (False, True))
    P = rect(-8., 4.6, 2.2, 8.); s.etages([(145.2, P), (146.9, P), (146.9, decale(P, -.25)), (145.3, decale(P, -.25))], BLANC, "tole"); [s.boite((-1.7, v, 145.3), (12., .5, 1.2), TOLE, "tole") for v in (4.2, 6.1)]
    s.poutre((-5.5, 8.6, 134.6), (-5.5, 8.6, 150.), .16, BLANC * .8, "orne"); s.poutre((1., 1.8, 134.6), (1., 1.8, 143.5), .12, BLANC * .8, "orne")
    # bandeau de béton brut côté place, piles, vitrages en retrait
    s.etages([(31.7, rect(-13.7, 13.6, 11., 15.55)), (36.35, rect(-13.7, 13.6, 11., 15.55))], BET * .72, "beton", (True, True)); s.etages([(30.4, rect(-12.6, 12.5, 11., 14.4)), (31.8, rect(-12.6, 12.5, 11., 14.4))], BET * .55, "beton", (True, False))
    for u in (-11.3, 11.2): s.boite((u, 12.6, 20.4), (3.1, 3., 10.2), BET * .7, "beton", dessous=False)
    s.face(0, 11.4, "n"); s.mur(rect(-20, 20, 20.4, 33.), (), BLEU * .55, "verre"); [s.boite((x, -.05, 20.4), (.12, .16, 10.), BRONZE, "orne", dessous=False) for x in np.linspace(-9.6, 9.6, 9)]; [s.boite((0, -.05, z), (19.4, .14, .14), BRONZE, "orne") for z in (23.6, 27.2)]; [s.boite((e * 16.4, -.12, 20.4), (6.8, .3, 9.6), BET, "beton", dessous=False) for e in (1, -1)]; s.fin()
    s.faces([(-24.2, -16., 18.98), (-22.9, -16., 18.98), (-21.8, .1, 19.8), (-23.2, .1, 19.8), (-24.2, -16., 16.5), (-23.2, .1, 17.)], [(0, 1, 2, 3), (0, 3, 5, 4)], BET, "beton")      # banquette au pied de la terrasse
    # terrasse : dalle en soucoupe au sud-ouest, au sud et au nord-est, qui se prolonge par la rampe haute
    R0 = [(-20.2, 12.7, 35.1), (-21.3, -6., 35.1), (-22., -14., 35.05), (-22., -19.5, 34.75), (-20.7, -22.5, 34.5), (-18., -25.5, 34.25), (-15., -27., 33.95), (-12., -27.4, 33.6), (-4., -27.45, 32.65), (4., -27.4, 31.7), (9., -27.1, 31.1), (13.5, -25.5, 30.55), (16., -22., 30.05), (17., -19., 29.7), (17.6, -14., 29.4)]
    I0 = [(-15., -22., 33.95), (-12., -22., 33.6), (-4., -22., 32.65), (4., -22., 31.7), (8.6, -21.9, 31.1), (10.3, -21., 30.55), (11.6, -19.6, 30.05), (12.2, -17.6, 29.7), (12.4, -14., 29.4)]
    rive(s, R0[:-1]); s.lame(R0[6:], I0, PI_G * .72, "beton"); s.dalle([*R0[:7], (-15., -22., 33.95), (-14.5, -19., 35.0), (-11.2, -19., 35.1), (9.9, -18.4, 35.1), (9.9, -10., 35.1), (9.9, 12.7, 35.1)], lin((186, 166, 140)), "beton"); rive(s, I0[::-1], w=.8, dh=.5, ep=.24, lisse=False)
    R1 = [(9.9, -18.5, 35.1), (13., -19., 35.1), (15., -18.6, 35.1), (17.5, -17.6, 35.1), (19.3, -15.5, 35.1), (20., -13., 35.1), (20., 12.8, 35.1)]; rive(s, R1); s.dalle([*R1, (9.9, 12.8, 35.1)], PI_G * .75, "beton"); s.lame([(-14.5, -19., 35.1), (9.9, -18.4, 35.1)], [(-14.5, -19., 31.), (9.9, -18.4, 28.)], BET, "beton"); s.dalle([(-14.5, -22., 32.), (4.5, -22., 32.), (4.5, -19., 32.), (-14.5, -19., 32.)], PI_G * .6, "beton"); s.dalle([(4.5, -22., 26.3), (10.3, -21., 26.3), (10.3, -18.4, 26.3), (4.5, -18.4, 26.3)], PI_G * .5, "beton"); s.lame([(-14.5, -21.9, 33.9), (4., -21.9, 31.7), (8.6, -21.8, 31.1), (11.6, -19.6, 30.)], [(-14.5, -21.9, 29.5), (4., -21.9, 28.), (8.6, -21.8, 26.), (11.6, -19.6, 26.)], BET * .9, "beton")
    s.lame([(-20.2, 12.7, 35.1), (-13.7, 12.7, 35.1)][::-1], [(-20.2, 12.7, 34.), (-13.7, 12.7, 32.)][::-1], BET, "beton"); s.lame([(13.6, 12.75, 35.1), (20., 12.8, 35.1)][::-1], [(13.6, 12.75, 32.), (20., 12.8, 34.)][::-1], BET, "beton"); [s.boite((u, 12.75, 35.05), (6.4, .26, 1.1), BET_C, "beton") for u in (-17., 16.8)]
    # volume blanc sous la terrasse, au sud et au sud-ouest ; passage couvert vers la rampe
    W = [(-21.9, 8.3), (-24., -28.), (-14., -27.8), (-14., -26.4), (3., -26.4), (3., -20.), (-17., -20.), (-17., 8.3)]; s.etages([(24.6, W), (29.6, W)], BLANC, "zinc", (True, False)); s.dalle([(*p, 29.65) for p in W], BLANC, "beton", [[(*p, 29.65) for p in decale(W, -.3)]]); s.etages([(29.65, decale(W, -.3)), (28.7, decale(W, -.3))], BLANC * .8, "beton"); s.dalle([(*p, 28.7) for p in decale(W, -.3)], lin((132, 92, 78)) * .9, "beton"); s.etages([(29.4, rect(-14., 3., -26.4, -20.)), (31.2, [(-14., -26.4), (3., -26.4), (3., -20.), (-14., -20.)])], BLANC, "zinc"); s.face(3.02, -23.3, "e"); s.mur(rect(-2.9, 2.6, 25., 29.2), (), BLEU * .7, "verre"); s.fin(); s.etages([(20., rect(-17., 12., -20., 11.)), (35., rect(-17., 12., -20., 11.))], BET * .8, "beton")
    a, b = np.array([-21.2, 7.6]), np.array([-23.2, -21.5]); L = np.hypot(*(b - a)); s.face(*(a + b) / 2, math.atan2((a - b)[0], (b - a)[1])); s.mur(rect(-L / 2, L / 2, 17.5, 24.7), (), BLEU * .6, "verre", .9); [s.boite((x, .6, 17.5), (.45, .5, 7.2), BET_C, "beton", dessous=False) for x in np.linspace(-L / 2 + .3, L / 2 - .3, 8)]; s.boite((0, .5, 21.2), (L, .5, .5), BET_C, "beton"); s.fin()
    # rampe basse : elle part de la chaussée au sud, longe la façade et tourne en boucle à l'est
    O = [(-24., -27.4, 18.3), (-12., -27.4, 19.9), (0., -27.4, 21.55), (10., -27.4, 22.9), (18., -27.4, 23.9), (26., -27.2, 24.9), (29.5, -25.5, 25.35), (32., -23., 25.6), (33.8, -19.5, 25.9), (34.2, -16., 26.15), (33., -12., 26.6), (30., -8.5, 27.1), (27., -6.2, 27.5), (23., -5.7, 27.95), (20., -6.7, 28.2)]; Q = [(-24., -22.), (-12., -22.), (0., -22.), (10., -22.), (18., -22.), (22., -22.), (25.5, -21.5), (27.5, -20.), (28.6, -17.8), (28.7, -16.6), (28.5, -14.6), (27.3, -12.6), (25.5, -11.5), (23., -11.2), (20., -12.5)]; Q = [(*q, o[2]) for q, o in zip(Q, O)]
    rive(s, O, w=3.4, dh=1.9); s.lame(O, Q, PI_G * .62, "beton"); rive(s, Q[3:][::-1], w=1.2, dh=1.6, ep=.24, lisse=False); s.dalle([(12., -21.9, 25.3)] + [(*q[:2], 25.3) for q in Q[4:]] + [(12., -12.5, 25.3)], PI_G * .5, "beton")
    # parc de stationnement : claustras, tôle nervurée, plateaux ouverts aux abouts de poutres blancs
    F0, F1, F2, F3 = np.array([-24., -27.7]), np.array([34.4, -25.4]), np.array([37.4, -17.7]), np.array([20., 8.]); P = [(-24., -27.6), F1, F2, F3, (20., 12.4), (12., 12.4), (12., -20.), (-24., -20.)]; s.dalle([(*p, 21.65) for p in ((14., -25.6), F1, F2, F3, (14., 8.))], PI_G * .7, "beton")
    d = F1 - F0; L = np.hypot(*d); s.dans((*F0, 0), math.atan2(d[1], d[0])); g = lambda x: 11. - 2.5 * x / L; zr = lambda x: float(np.interp(x - 24., [o[0] for o in O[:6]], [o[2] for o in O[:6]]))
    s.mur([(0, 10.), (L - 2.4, 8.), (L - 2.4, 9.25), (18., 9.25), (18., 10.), (9.6, 10.6), (9.6, 13.1), (0, 13.1)], (), BLANC * .9, "beton"); s.mur(rect(1., 9., 9.8, 12.2), (), NOIR, "orne", -.03); s.boite((5., -.1, 12.2), (8.4, .2, .5), BLANC, "orne")
    for k in range(4):
        z = 9.25 + .79 * k; x0 = 9.6 if z > 10.6 else 18.; s.grille(x0, L - 2.4, z + .06, z + .74, -.12, "claustra", 1.62, BLANC); s.grille(x0, L - 2.4, z + .06, z + .74, .10, "claustra", 1.62, BLANC * .75); s.boite(((x0 + L - 2.4) / 2, -.02, z - .06), (L - 2.4 - x0, .42, .13), BLANC, "orne")
    s.mur(rect(0, L, 9., 13.1), (), NOIR, "orne", 1.6); s.boite((L / 2 - 1.2, .3, 12.41), (L - 2.4, .9, .1), BLANC * .8, "orne"); xb = lambda x: s.boite((x, -.05, 12.62), (.34, .6, .5), BLANC, "orne"); [xb(x) for x in np.arange(10.6, L - 3, 2.42)]
    s.boite((L / 2 - 1.2, .06, 13.1), (L - 2.4, .16, 3.2), TOLE, "tole"); s.mur(rect(0, L, 13., 24.), (), BET * .35, "beton", 6.); s.faces([(0, 0, 15.7), (L, 0, 15.7), (L, 6, 15.7), (0, 6, 15.7)], [(0, 1, 2, 3)], BET * .5, "beton")
    for z, x0 in ((18.4, 19.), (21.75, 41.)):                        # deux plateaux ouverts, coupés par la rampe
        s.boite(((x0 + L - 2.4) / 2, 3., z), (L - 2.4 - x0, 6., .9 if z < 20 else 1.05), BLANC * .92, "beton"); [s.boite((x, -.02, z - .42), (.36, 1.3, .5), BLANC, "orne") for x in np.arange(x0 + .8, L - 3, 2.42)]
    for z, x0, x1 in ((16.35, 3., L - 2.4), (19.35, 24., L - 2.4)): [s.poutre((x0, .02, z + h), (x1, .02, z + h), .05, TOLE * .6, "orne", cotes=3) for h in (.3, .62, .95)]; [s.poutre((x, .02, z), (x, .02, z + .95), .06, TOLE * .6, "orne", cotes=3) for x in np.arange(x0, x1, 2.42)]
    [s.boite((x, .9, 16.3), (.5, .7, zr(x) - 1.4 - 16.3), BLANC * .9, "beton", dessous=False) for x in (12., 24., 36., 48.)]; s.boite((L - 1.2, .55, 7.6), (2.4, 1.5, 15.2), BLANC * .92, "beton", dessous=False); s.fin()
    for a, b, lv in ((F1, F2, 1), (F2, F3, 1), (F3, np.array([19.9, 12.6]), 0)):   # façades nord-est : tôle en bas, deux rangs de lames verticales
        d = b - a; L = np.hypot(*d); s.dans((*a, 0), math.atan2(d[1], d[0])); zs = min(s.sol(*a), s.sol(*b)) - .6; s.mur(rect(0, L, zs, 13.2), (), BLANC * .85, "beton", .1); s.boite((L / 2, .1, 13.1), (L, .25, 3.3), TOLE, "tole", dessous=True); s.mur(rect(0, L, 16.3, 22.8), (), NOIR, "orne", .5 if lv else .05)
        if lv:
            for z in (16.35, 19.65): s.boite((L / 2, .05, z + 2.75), (L, .3, .42), TOLE * .9, "orne"); [s.faces([(x, -.05, z), (x + .10, .22, z), (x + .10, .22, z + 2.75), (x, -.05, z + 2.75)], [(0, 1, 2, 3)], TOLE * .85, "orne") for x in np.arange(.1, L - .1, .36 if L < 12 else .52)]
        s.boite((L / 2, .15, 22.4), (L, .3, .4), BLANC * .85, "orne"); s.fin()
    s.face(20., 10.3, "e"); s.mur(rect(-2.3, 2.3, 10., 35.), (), BET, "beton", .3); s.fin(); s.etages([(21., rect(12., 17.5, -17., 11.3)), (33., rect(12., 17.5, -17., 11.3))], BET * .7, "beton")
    return s


# ---- le théâtre Graslin : origine à l'aplomb de la colonnade, u vers le nord (le fond), v vers l'ouest
SOL_G = G.sol((-5, 3, 8, 13, 25, 40, 55, 70, 74), (-17, 0, 18), ((20.6, 20.8, 21., 21.2, 21.7, 22.4, 23.1, 23.8, 23.9), (20.6, 20.8, 21., 21.2, 21.7, 22.4, 23.1, 24.4, 24.5), (20.7, 21., 21.2, 21.3, 22., 22.9, 24.1, 25., 25.)))
FEN.update(gr_grande=dict(a=.62, h=2.95, tr=(.36, .68), ch=.2), gr_haute=dict(a=.62, h=2.35, tr=(.5,), ch=.2), gr_arcade=dict(a=.85, h=2.9, c=.85, n=4, tr=(.36, .70), ch=.22), gr_petite=dict(a=.55, h=1.55, tr=(.5,), ch=.16), gr_carree=dict(a=.55, h=1.05, tr=(), ch=.14, app=0), gr_baie=dict(a=.75, h=3.7, tr=(.3, .55, .78), ch=.24, cor=1), gr_porte=dict(a=.75, h=2.9, vit=lin((120, 116, 108)), cadre=lin((140, 135, 126)), tr=(.72,), ch=.2, app=0), gr_pavillon=dict(a=.68, h=3.3, tr=(.66,), ch=0, fer=1))


def pan_de(s, P, x, z):                                              # altitude d'un profil
    return float(np.interp(x, [p[0] for p in P], [p[1] for p in P]))


def affiche(s, x, z, l=1.5, h=2.1, col=lin((132, 128, 96))): s.boite((x, -.09, z), (l, .18, h), NOIR, "orne"); s.mur(rect(x - l / 2 + .12, x + l / 2 - .12, z + .12, z + h - .12), (), col, "orne", -.19); s.mur(rect(x - l / 2 + .12, x + l / 2 - .12, z + h * .45, z + h * .75), (), col * [1.6, 1.0, .6], "orne", -.195)


def graslin():
    s = Bat("theatre_graslin", 394.2, 848.6, 85.4, SOL_G); vc = .8; COL = [-10.4 + 3.2 * k for k in range(8)]
    # emmarchement de granite, perrons latéraux
    for k in range(6): u, z = -4.2 + .72 * k, 20.98 + .375 * k; s.boite(((u + 0) / 2 + .0, .65, 20.1), (-u, 23.4, z - 20.1), GRAN * 1.12, "pierre", dessous=False) if u < -.3 else None; s.boite(((u + .36) / 2, .65, 20.1), (-u - .36, 23.4, z + .19 - 20.1), GRAN * 1.08, "pierre", dessous=False) if u < -.8 else None
    s.etages([(20.1, rect(-.55, 5.8, -11.5, 13.1)), (22.85, rect(-.55, 5.8, -11.5, 13.1))], GRAN * 1.05, "pierre", (False, True))
    for k in range(9): z = 22.6 - .235 * k; [s.etages([(20.1, rect(.0, 3.95, *q)), (z, rect(.0, 3.95, *q))], GRAN * (1.12 if k % 2 else 1.06), "pierre", (False, True)) for q in ((-11.9 - .37 * k, -11.4), (13., 13.5 + .30 * k))]
    # colonnade, péristyle, cinq hautes baies entre les colonnes du fond
    for v in COL: s.copie("colonne", (.92, v, 22.85), pi / 2, (9.55,) * 3)
    for v in COL[2:6]: s.copie("colonne", (5.15, v, 22.85), pi / 2, (9.55 * .9, 9.55 * .9, 9.55))
    s.face(5.6, vc, "o"); BA = [rect(-3.2 * k - 1.42, -3.2 * k + 1.42, 23.0, 31.7) for k in (2, 1, 0, -1, -2)]; s.mur(rect(-12.4, 11.9, 22.8, 32.6), BA, PI, "tuffeau")
    for K in BA:
        x0, x1 = K[0][0], K[1][0]; s.ruban(K + K[:1], 0, K + K[:1], .5, PI_S, "orne"); s.mur(K, (), lin((46, 52, 60)), "verre", .5); s.cadre(x0, x1, 23., 31.7, .13, .5, .12, NOIR, "orne"); [s.boite(((x0 + x1) / 2 + e * .48, .42, 23.), (.09, .1, 8.7), NOIR, "orne", dessous=False) for e in (1, -1)]; [s.boite(((x0 + x1) / 2, .42, z), (x1 - x0, .1, .1), NOIR, "orne") for z in (25.5, 28.6, 30.7)]
    for e in (1, -1):                                                # panneaux pleins : médaillon et inscription gravée
        x = e * 9.7; s.mur(poly(x, 30.6, .62, 14), (), PI_S * .9, "orne", -.03); s.nervure(poly(x, 30.6, .66, 14), .14, 0, .08, ferme=True); s.dans((x, -.02, 30.12)); s.tour([(.1, 0), (.2, .1), (.12, .3), (.22, .5), (.26, .7), (.12, .9), (0, .95)], 6, PI_S * .8, "orne", ey=.4); s.fin()
        for k in range(13): l = (1.9, 2.3, 1.5, 2.1, 2.5, 1.7)[k % 6]; s.mur(rect(x - l / 2, x + l / 2, 29.35 - k * .27, 29.42 - k * .27), (), PI_S * .72, "orne", -.012)
    s.fin(); s.faces([(.3, -11.2, 32.5), (5.6, -11.2, 32.5), (5.6, 12.8, 32.5), (.3, 12.8, 32.5)], [(3, 2, 1, 0)], PI_S * 1.03, "tuffeau"); [s.boite((3.3, v, 32.12), (4.2, .62, .4), PI, "orne") for v in COL]; s.boite((5.1, .8, 32.1), (.9, 22.5, .42), PI, "orne")
    # entablement à modillons, attique et ses huit statues
    E_ = [(4., 12.65), (.42, 12.65), (.42, -11.05), (4., -11.05)]; R = ((-.55, -2.45), (0, -2.45), (0, -2.05), (.06, -2.02), (.06, -1.62), (.16, -1.5), (.02, -1.42), (.02, -.75), (.22, -.55), (.95, -.45), (1.02, -.12), (1.1, 0), (-.3, .22))
    ceinture(s, E_, 34.88, R, PI_S * 1.04, ouvert=True); s.face(.42, vc, "o"); modillons(s, -11.9, 11.9, 34.02, .62, .24, .78, .38); s.fin()
    for v, w in ((-11.05, "s"), (12.65, "n")): s.face(2.2, v, w); modillons(s, -1.4, 1.5, 34.02, .62, .24, .78, .38); s.fin()
    s.faces([(.5, -11., 35.), (1.3, -11., 35.5), (3.2, -11., 36.55), (3.2, 12.6, 36.55), (1.3, 12.6, 35.5), (.5, 12.6, 35.)], [(0, 1, 4, 5), (1, 2, 3, 4)], ZINC * .8, "zinc"); s.etages([(34.9, rect(.02, 1.02, -10.95, 12.55)), (36.2, rect(.02, 1.02, -10.95, 12.55))], PI, "tuffeau"); s.etages([(36.2, rect(-.1, 1.12, -11.05, 12.65)), (36.5, rect(-.1, 1.12, -11.05, 12.65))], PI_S, "orne", (True, True))
    for v in (-10.95, 12.0): s.boite((2.1, v + .28, 34.9), (2.2, .56, 1.6), PI, "tuffeau", dessous=False)
    for v in COL: s.boite((.45, v, 35.0), (1.08, .95, 1.5), PI_S, "orne", dessous=False); s.copie("muse", (.5, v, 36.5), -pi / 2 + .2 * sin(v * 3), (2.05,) * 3)
    for v, w in ((-10.92, 1), (12.52, -1)): s.lame([(4., v, 32.6), (5.7, v, 32.6)][::w], [(4., v, 22.8), (5.7, v, 22.8)][::w], PI, "tuffeau")
    # pavillons
    for e, v0, v1 in ((-1, -15.15, -10.9), (1, 12.5, 16.85)):
        P = rect(4., 12.6, v0, v1); vm = (v0 + v1) / 2; L = (v1 - v0) / 2; zs = 20.2
        s.face(4., vm, "o"); s.mur(rect(-L, L, zs, 36.3)); s.boite((0, -.08, zs), (2 * L + .16, .3, 2.75), GRAN * 1.15, "moellon", dessous=False); affiche(s, 0, 24.); s.fin(); s.face(8.3, v0 if e < 0 else v1, "s" if e < 0 else "n"); x = .1 * -e; s.mur(rect(-4.3, 4.3, zs, 36.3), [s.baie("gr_pavillon", x, 27.2), s.baie("gr_porte", x - 2.2 * -e, 21.05, 0, .9, 1.)]); [s.boite((a, -.08, zs), (b, .3, 2.75 if k else .8), GRAN * 1.15, "moellon", dessous=False) for k, (a, b) in enumerate(((-2.2 * -e, 1.6), (((-4.38 + x - 2.2 * -e - .85) / 2), x - 2.2 * -e - .85 + 4.38), ((4.38 + x - 2.2 * -e + .85) / 2, 4.38 - (x - 2.2 * -e + .85))))]; affiche(s, 2.1 * -e, 24.); s.mur(rect(x - 3.7 * -e - .0 - .55, x - 3.7 * -e + .55, 27.2, 28.1), (), PI_S * .92, "orne", -.02); s.fin()
        ceinture(s, P, 34.88, ((0, -1.3), (.08, -1.25), (.08, -.95), (.2, -.62), (.62, -.45), (.7, 0), (0, .1)), PI_S); ceinture(s, P, 36.5, ((0, -.3), (.1, -.25), (.1, 0), (-.45, 0), (-.45, -1.1)), PI_S); s.dalle([(*p, 35.35) for p in decale(P, -.4)], ZINC, "zinc")
        for w, v, a, b in (("o", vm, -L, L),): s.face(4., v, w); modillons(s, a + .2, b - .2, 34.08, .62, .22, .5, .34); s.fin()
        s.face(8.3, v0 if e < 0 else v1, "s" if e < 0 else "n"); modillons(s, -4.1, 4.1, 34.08, .62, .22, .5, .34); s.fin()
    # comble de l'avant-corps, en croupe d'ardoise
    a, b, c, d = (3.2, -11.), (12.7, -11.), (12.7, 12.7), (3.2, 12.7); zb = 38.85; r0, r1 = (8.4, -7.7, 41.4), (8.4, 9.3, 41.4); s.etages([(35.2, [a, b, c, d]), (zb, [a, b, c, d])], PI, "tuffeau"); ceinture(s, [a, b, c, d], zb, ((0, -.35), (.16, -.25), (.16, 0), (0, .06)), PI_S); s.pan([(*a, zb), r0, r1, (*d, zb)][::-1], ARD); s.pan([(*a, zb), (*b, zb), r0], ARD); s.pan([(*b, zb), (*c, zb), r1, r0], ARD); s.pan([(*c, zb), (*d, zb), r1], ARD); s.poutre(r0, r1, .2, ZINC, "orne"); [s.poutre((*p, zb), q, .14, ZINC, "orne") for p, q in ((a, r0), (b, r0), (c, r1), (d, r1))]
    # salle : versant est d'ardoise, versant ouest de zinc, lanterneau axial en croupe, coupole
    pan2 = lambda u0, u1, A, col, m: [s.faces([(u0, *p), (u1, *p), (u1, *q), (u0, *q)], [(0, 1, 2, 3)], col, m) for p, q in zip(A, A[1:])]
    pan2(12.6, 37.1, [(-15.45, 35.9), (-10.6, 38.), (-10.6, 38.3), (-4.4, 40.5)], ARD, "ardoise"); pan2(12.6, 37.1, [(6.2, 40.4), (12.1, 38.3), (12.1, 37.95), (17.2, 35.95)], ZINC, "zinc"); s.dalle([(12.6, -4.4, 40.45), (37.1, -4.4, 40.45), (37.1, 6.2, 40.4), (12.6, 6.2, 40.4)], ZINC * .8, "zinc")
    L_ = [(14.2, -4.4), (37.1, -4.4), (37.1, 6.2), (14.2, 6.2)]; s.etages([(40.3, L_), (41.45, L_)], ZINC * .8, "zinc"); f = (19.5, 1., 44.1); s.pan([(14.2, -4.55, 41.45), (37.1, -4.55, 41.45), (37.1, 1., 44.1), f], ARD); s.pan([(37.1, 6.35, 41.5), (14.2, 6.35, 41.5), f, (37.1, 1., 44.1)], ZINC, "zinc"); s.pan([(14.2, 6.35, 41.5), (14.2, -4.55, 41.45), f], ZINC * .95, "zinc")
    s.dans((27.7, .9, 0)); s.tour([(2.65, 42.5), (2.65, 44.95), (2.5, 45.1), (1.9, 45.75), (1., 46.25), (0, 46.45)], 16, ZINC * .8, "orne"); s.fin(); s.etages([(38.4, rect(26., 29.4, -9.8, -4.4)), (40.6, rect(26., 29.4, -9.8, -4.4))], ARD * .9, "ardoise"); [s.pan([(27.7 + e * 1.85, -10., 40.55), (27.7, -10., 41.5), (27.7, -4.4, 41.5), (27.7 + e * 1.85, -4.4, 40.55)], ARD) for e in (1, -1)]; s.faces([(26., -9.8, 40.55), (29.4, -9.8, 40.55), (27.7, -9.8, 41.5)], [(0, 1, 2)], ZINC, "orne")
    for v0, v1 in ((-8.8, -4.6), (7.5, 10.5)):                       # sorties de ventilation, disques rouges
        s.etages([(38.3, rect(34.3, 37., v0, v1)), (41.2, rect(34.3, 37., v0, v1))], ZINC, "zinc", (False, True)); [s.pan([(35.65, v0, 41.2), (35.65 + e * 1.4, v0, 42.2), (35.65 + e * 1.4, v1, 42.2), (35.65, v1, 41.2)], ZINC, "zinc") for e in (1, -1)]; s.face(34.28, (v0 + v1) / 2, "o"); [s.mur(poly(x, 40., .55, 12), (), lin((150, 62, 50)), "orne", -.03) for x in ((-1.3, 0, 1.3) if v1 - v0 > 4 else (-.75, .75))]; s.fin()
    # mur coupe-feu, cage de scène, verrière
    W = [(-15.3, 36.2), (-10.6, 38.7), (-4.4, 41.6), (1., 45.), (6.2, 42.2), (12.1, 38.8), (17., 36.4)]; s.lame([(37., *p) for p in W], [(37.45, *p) for p in W], PI_G, "orne"); [s.face(u, 0, w) or s.mur([(k * v, 35.) for v in ((-15.3, 17.) if k > 0 else (17., -15.3))] + [(k * v, z) for v, z in (W[::-1] if k > 0 else W)], (), PI_S * .9, "tuffeau") or s.fin() for u, w, k in ((37., "o", -1), (37.45, "e", 1))]
    C = rect(37.4, 53.2, -9.4, 11.4); s.etages([(37.4, C), (39.85, C)], PI_S * .95, "tuffeau"); pan2(37.4, 53.2, [(-9.4, 39.85), (-9., 39.85), (-9., 39.4), (-3.5, 41.1), (-3.5, 41.5), (1., 42.9), (5.4, 41.5), (5.4, 41.1), (10.9, 39.4), (10.9, 39.85), (11.4, 39.85)], ZINC, "zinc"); [s.face(u, 0, w) or s.mur([(k * v, z) for v, z in ([(-9.4, 39.), (11.4, 39.), (10.9, 39.6), (5.4, 41.5), (1., 43.05), (-3.5, 41.5), (-9., 39.6)][::k])], (), PI_S, "tuffeau") or s.fin() for u, w, k in ((53.25, "e", 1),)]
    for e, z in ((-1, 41.65), (1, 41.65)): s.faces([(41., 1., 43.1), (48., 1., 43.1), (48., 1. + e * 4.1, z + .12), (41., 1. + e * 4.1, z + .12)], [(0, 1, 2, 3)], lin((226, 232, 234)), "verriere", True, [(0, 0), (3, 0), (3, 2), (0, 2)]); s.faces([(48., 1., 43.1), (48., 1. + e * 4.1, z + .12), (48., 1. + e * 4.1, z - .2)], [(0, 1, 2)], ZINC, "orne"); s.faces([(41., 1., 43.1), (41., 1. + e * 4.1, z + .12), (41., 1. + e * 4.1, z - .2)], [(0, 1, 2)], ZINC, "orne"); s.poutre((41., 1. + e * 4.1, z), (48., 1. + e * 4.1, z), .26, ZINC, "orne")
    pan2(37.4, 53.2, [(-15.45, 35.9), (-9.4, 38.5)], ARD, "ardoise"); pan2(37.4, 53.2, [(11.4, 38.3), (17.3, 35.95)], ZINC, "zinc")
    # corps arrière : deux versants, puits de lumière, croupe sur la rue
    z = lambda v: float(np.interp(v, (-15.45, -9., -2.9, 4.2, 17.3), (35.9, 38.75, 39., 42.4, 36.))); q = lambda u, v: (u, v, z(v)); T_ = [q(56., -8.), q(63., -8.), q(63., -3.), q(56., -3.)]; s.pan([q(53.2, -15.45), q(64.5, -15.45), q(64.5, -9.), q(53.2, -9.)], ARD); s.pan([q(53.2, -2.9), q(64.5, -2.9), q(64.5, 4.2), q(53.2, 4.2)], ARD); s.dalle([q(53.2, -9.), q(64.5, -9.), q(64.5, -2.9), q(53.2, -2.9)], ARD, "ardoise", [T_]); s.pan([q(64.5, 17.3), q(53.2, 17.3), q(53.2, 4.2), q(64.5, 4.2)], ZINC, "zinc"); s.lame(T_ + T_[:1], [(*p[:2], 35.6) for p in T_ + T_[:1]], PI_S, "tuffeau"); s.dalle([(*p[:2], 35.6) for p in T_], ZINC * .7, "zinc");
    GA = [(-9., 38.75), (-2.9, 39.05), (4.2, 42.45), (12., 38.6)]; s.face(64.5, 0, "e"); s.mur(GA, (), PI_S * .95, "tuffeau"); s.fin(); s.pan([(64.5, -9., 38.75), (69.9, -15.45, 35.95), (70.6, -9., 36.05), (70.6, 11., 36.05), (64.5, 12., 38.6)], ARD); s.pan([(64.5, -15.45, 35.9), (69.9, -15.45, 35.95), (64.5, -9., 38.75)], ARD); s.pan([(64.5, 12., 38.6), (64.5, 17.3, 35.95), (69.7, 17.3, 35.95), (70.6, 11., 36.05)], ZINC, "zinc")
    # façades sur les rues : cinq sections entre chaînes harpées, cordons, corniche, attique à petits jours
    for v, w, e in ((-15.25, "s", 1), (17., "n", -1)):
        X = lambda u: e * (u - 41.); F = lambda nom, U, z: [s.baie(nom, X(u), z) for u in U]; s.face(41., v, w)
        T1, T2 = (14.4, 17.6, 20.5, 23.6, 26.4), (29.2, 32.5, 35.4, 38.5, 41.7, 44.6, 47.7); H = F("gr_grande", T1, 26.15) + F("gr_haute", T1, 30.6) + F("gr_porte", (14.4, 20.5), 21.4 if e > 0 else 21.7) + F("gr_petite", (17.6, 23.6), 23.4) + F("gr_arcade", T2, 25.1) + F("gr_petite", T2, 28.95) + F("gr_petite", T2, 31.55) + F("gr_porte", (32.5, 41.7), 22.15 if e > 0 else 22.6)
        if e > 0: H += F("gr_haute", (51.5, 54.), 28.45) + F("gr_haute", (51.5, 54.), 31.45) + F("gr_petite", (51.5, 54.), 25.) + F("gr_haute", (58.4, 62.4, 66.5), 24.7) + F("gr_grande", (58.4, 62.4, 66.5), 27.95) + F("gr_carree", (58.4, 62.4, 66.5), 32.65)
        else: T3 = (50.5, 53.7, 57., 60.2, 63.5, 66.7); H += F("gr_haute", T3, 27.3) + F("gr_petite", T3, 30.3) + F("gr_carree", T3, 32.7) + F("gr_porte", (53.7, 63.5), 24.3)
        s.mur([(X(u), z) for u, z in ((12.6, 20.4), (69.4, 22.8), (69.4, 36.), (12.6, 36.))][::e], H); x0, x1 = sorted((X(12.6), X(69.4)))
        s.faces([(X(12.6), -.07, 20.4), (X(69.4), -.07, 22.8), (X(69.4), -.07, 25.1), (X(12.6), -.07, 22.7), (X(69.4), 0, 25.2), (X(12.6), 0, 22.8)], [(0, 1, 2, 3)[::e], (3, 2, 4, 5)[::e]], GRAN * 1.15, "moellon")
        for a, b, z in ((12.6, 27.8, 26.05), (27.8, 49., 28.4), (55.9 if e > 0 else 49., 69.4, 27.2), (12.6, 27.8, 30.35)): s.bandeau(*sorted((X(a), X(b))), z, .12, .26)
        for u in (27.8, 49., 55.9): s.boite((X(u), -.05, 22.), (.9, .14, 12.), PI_S * 1.04, "tuffeau", dessous=False); s.poutre((X(u) + .75, -.12, 22.), (X(u) + .75, -.12, 35.7), .14, lin((120, 118, 112)), "orne", cotes=5)
        corniche(s, x0, x1, 34.4, .38, .85); corniche(s, x0, x1, 36.05, .30, .28); [s.mur(rect(X(u) - .32, X(u) + .32, 34.85, 35.45), (), NOIR * 1.6, "verre", -.012) for u in np.arange(14.4, 56., 3.02)]; s.fin()
    s.face(70.2, 1., "e"); H = [s.baie("gr_baie", x, 26.1) for x in (-2.3, .2, 2.7)] + [s.baie("gr_petite", x, 32.6) for x in (-6.4, -2.3, .2, 2.7, 6.7)] + [s.baie("gr_porte", x, 24.5, 0, 1.2, 1.25) for x in (-7.4, 7.6)] + [s.baie("gr_haute", x, 28.9) for x in (-6.4, 6.7)]; s.mur(rect(-10., 10., 23.5, 36.), H); s.bandeau(-10., 10., 32., .14, .3); corniche(s, -10., 10., 36.05, .4, .8, 1.); [s.boite((x, -.05, 23.5), (.9, .14, 12.), PI_S * 1.04, "tuffeau", dessous=False) for x in (-9.5, 9.5)]; s.fin()
    for v0, v1, vf in ((-15.25, -9., -12.3), (11., 17., 14.3)): s.face(69.4, (v0 + v1) / 2, "e"); L = (v1 - v0) / 2; x = vf - (v0 + v1) / 2; s.mur(rect(-L, L, 23., 36.), [s.baie("gr_haute", x, 29.2), s.baie("gr_petite", x, 32.6), s.baie("gr_haute", x, 25.7)]); s.bandeau(-L, L, 32., .14, .3); corniche(s, -L, L, 36.05, .4, .8); s.fin(); [s.lame([(69.3, v, 36.), (70.2, v, 36.)], [(69.3, v, 23.3), (70.2, v, 23.3)], PI, "tuffeau") for v in ((v1,) if v0 < 0 else (v0,))]
    return s


MODELES.update({k: fenetre for k in FEN if k.startswith("gr_")}); OPAQUES.update({k: 1 for k in FEN})


# ---- le musée d'Arts : origine au milieu de la cour d'entrée, u vers le nord-ouest (le fond), v vers le sud-ouest
SOL_M = G.sol((-10, -8, -3, 2, 15, 25, 40, 58, 75), (-35, -20, -17, 17, 20, 33), ((17.2, 17.2, 17.3, 17.3, 17.6, 17.8, 18.1, 18.5, 18.9), (17.2, 17.2, 17.4, 17.5, 17.6, 17.8, 18.1, 18.5, 18.9), (17.3, 17.3, 19.4, 19.4, 17.6, 17.8, 18.1, 18.5, 19.), (17.3, 17.3, 19.4, 19.4, 18.6, 19., 19.8, 19.8, 19.1), (17.4, 17.4, 17.8, 18.1, 18.6, 19., 19.8, 19.8, 19.2), (17.4, 17.4, 17.8, 18.1, 18.6, 19., 19.8, 19.8, 19.2)))
PB, PB_S, ALU = lin((240, 231, 214)), lin((224, 214, 196)), lin((186, 192, 196)); GRIS_F = lin((96, 102, 104))
FEN.update(mu_grande=dict(a=1.32, h=4.35, c=1.32, n=6, b=4, tr=(.32, .64), ch=.3, cadre=GRIS_F, cc=PB, p=.5), mu_cour=dict(a=1.15, h=4.3, c=1.15, n=6, b=3, tr=(.32, .66), ch=.28, cadre=GRIS_F, cc=PB, p=.5), mu_petite=dict(a=.78, h=3.5, c=.78, n=4, b=2, tr=(.5,), ch=.22, cadre=GRIS_F, cc=PB, p=.45), mu_porte=dict(a=1.35, h=6.0, c=1.35, n=6, b=2, tr=(.50, .70), ch=.34, cadre=lin((70, 74, 76)), vit=lin((40, 44, 48)), cc=PB, p=.6, app=0),
           mu_haute=dict(a=1.4, h=7., b=4, tr=(.18, .5, .58, .82), ch=.3, cadre=lin((58, 62, 64)), vit=lin((66, 74, 84)), cc=PB, p=.5, cor=0, app=0), mu_mini=dict(a=.5, h=2., b=2, tr=(.6,), ch=.2, cadre=GRIS_F, cc=PB, cor=2, p=.35), mu_soupirail=dict(a=.72, h=1.25, b=1, tr=(), ch=0, cadre=PB_S, vit=lin((44, 44, 46)), cc=PB_S, p=.3, app=0, fer=1))


@modele(False)
def engagee(_):                                                      # colonne ionique-corinthienne à demi engagée, 1 m de haut, .11 m de diamètre
    s = Bat("engagee"); r = .055; s.boite((0, 0, 0), (.146, .146, .014), PB_S, "orne", dessous=False); T = lambda P, n, c: s.tour(P, n, c, "orne", a0=-pi - .3, a1=.3); T([(r * 1.32, .014), (r * 1.34, .022), (r * 1.14, .030), (r * 1.18, .038), (r, .045)], 9, PB_S); T([(r, .045), (r * .97, .4), (r * .86, .885), (r * .96, .89), (r * .9, .897), (r * .95, .955), (r * 1.25, .982)], 9, PB)
    for k in range(9): a = -pi + k * pi / 8; w = .017; z0, z1, e = (.900, .938, 1.) if k % 2 else (.922, .962, 1.08); o, t = np.array([cos(a), sin(a)]), np.array([-sin(a), cos(a)]); s.faces([(*(o * r * .94 - t * w), z0), (*(o * r * .94 + t * w), z0), (*(o * r * 1.42 * e), z1)], [(0, 1, 2)], PB_S * .92, "orne")
    for e in (1, -1): s.dans((e * .062, -.056, .955), 0, 0, pi / 2); s.tour([(0, 0), (.020, .002), (.020, .016)], 6, PB_S, "orne"); s.fin()
    s.boite((0, 0, .982), (.142, .142, .018), PB_S, "orne"); return s


def musee():
    s = Bat("musee_arts", 1571., 1448.2, 116.8, SOL_M); ur = lambda v: 71.75 + .036 * (v + 3)          # la façade du fond est un peu de biais
    PL = [(-7.6, -31.75), (1.2, -31.75), (1.2, -32.55), (15.2, -32.55), (15.2, -31.8), (58., -31.85), (58., -32.6), (ur(-32.6), -32.6), (ur(-20), -19.8), (ur(17.4), 17.4), (ur(17.4) + .7, 17.4), (ur(31) + .7, 30.8), (60.4, 30.8), (60.4, 30.1), (15.2, 30.15), (15.2, 30.95), (1.2, 30.95), (1.2, 30.2), (-7.6, 30.2), (-7.6, 18.9), (1.35, 18.9), (1.35, -19.4), (-7.6, -19.4)]; n = len(PL)
    zc, zo = 26.8, 38.4; ceinture(s, PL, zc, ((0, -.75), (.06, -.7), (.06, -.45), (.12, -.4), (.42, -.2), (.42, 0), (0, .12)), PB_S); ceinture(s, [(1.35, -1.75)] + PL[21:] + PL[:21] + [(1.35, 1.75)], 21.25, ((0, -.3), (.16, -.24), (.16, 0), (0, .06)), PB_S, ouvert=True); ceinture(s, PL, 27.95, ((.0, -1.15), (.1, -1.1), (.1, -.1), (.18, -.06), (.18, 0), (0, .02)), PB); ceinture(s, PL, zo, ((0, -2.1), (.12, -2.05), (.12, -1.75), (.2, -1.7), (.2, -1.4), (.05, -1.35), (.05, -.8), (.25, -.55), (.95, -.42), (1.05, -.08), (1.05, 0), (-.4, .14)), PB_S)
    ceinture(s, PL, 19.75, ((.2, -3.2), (.2, -.12), (0, 0)), PB_S, "tuffeau")
    def mur(k, bas=(), haut=()):                                     # rez-de-chaussée à bossages, étage lisse
        a, b = np.array(PL[k]), np.array(PL[(k + 1) % n]); d = b - a; L = np.hypot(*d) / 2; s.face(*(a + b) / 2, math.atan2(-d[0], d[1])); H = [s.baie(m, x, z) for m, x, z in bas]; K = [s.baie(m, x, z) for m, x, z in haut]; zs = pied_(s, a, b); P = [(-L, zs), (L, zs), (L, 26.1), (-L, 26.1)]
        portes = [h for h, (m, x, z) in zip(H, bas) if m == "mu_porte"]; s.mur(P, H, PB, "bossage"); s.mur(rect(-L, L, 26.0, 36.4), K, PB, "tuffeau")
        if L > 1: modillons(s, -L + .3, L - .3, 37.55, 1.08, .3, .78, .42, -.05)
        return L
    pied_ = lambda s, a, b: min(s.sol(*a), s.sol(*b)) - .6
    appui = lambda x, l: s.grille(x - l, x + l, 20.45, 21.05, -.06, "balustre", .5, PB_S) or s.boite((x, -.12, 21.03), (2 * l + .5, .34, .22), PB_S, "orne")
    clef = lambda x, z, h=.9: s.boite((x, -.2, z), (.5, .5, h), PB_S, "orne", evase=(1.35, 1.5))
    # cour d'entrée : cinq travées, colonnes jumelées, statues
    k = 20; X = (-15.1, -7.45, 0, 7.45, 15.1); L = mur(k, [("mu_porte" if x == 0 else "mu_cour", x, 19.42 if x == 0 else 21.35) for x in X])
    for x in X:
        if x: appui(x, 1.15); clef(x, 25.65)
        else: s.faces([(-1.3, -.35, 25.7), (1.3, -.35, 25.7), (1.0, -.5, 26.5), (.45, -.55, 27.3), (-.45, -.55, 27.3), (-1.0, -.5, 26.5)], [(0, 1, 2, 3, 4, 5)], PB_S * .96, "orne"); s.copie("muse", (-.62, -.38, 25.9), .5, (1.1, 1.1, 1.2)); s.copie("muse", (.62, -.38, 25.9), -.5, (1.1, 1.1, 1.2))
        s.cadre(x - 2.1, x + 2.1, 28.4, 35.6, .28, 0, .14, PB_S); s.boite((x, -.35, 27.95), (1.7, .7, .75), PB_S, "orne", dessous=False); s.copie("muse", (x, -.42, 28.7), .3 * sin(x), (3.5, 3., 3.6)); s.boite((x, -.16, 33.5), (2.6, .3, .35), PB_S, "orne"); s.faces([(x - 1.5, -.1, 34.), (x + 1.5, -.1, 34.), (x + .9, -.3, 34.9), (x, -.34, 35.2), (x - .9, -.3, 34.9)], [(0, 1, 2, 3, 4)], PB_S * .93, "orne")
    for x in (-18.55, -11.95, -10.75, -4.3, -3.1, 3.1, 4.3, 10.75, 11.95, 18.55): s.copie("engagee", (x, -.1, 27.95), 0, (8.4,) * 3)
    for x in (-3.75, 3.75): s.boite((x, -.1, 21.9), (2.1, .08, 3.2), lin((128, 122, 112)), "orne"); s.boite((x, -.13, 22.6), (1.7, .06, 1.6), lin((170, 146, 88)) if x > 0 else lin((84, 82, 80)), "orne")
    s.fin()
    for k, v0 in ((22, -25.6), (18, 24.5)):                          # devants des ailes : balcon sur consoles, haute fenêtre entre colonnes, fronton
        L = mur(k, [("mu_grande", 0, 21.35)] + [("mu_soupirail", e * .95, 18.05) for e in (1, -1)], [("mu_haute", 0, 28.0)]); appui(0, 1.3); clef(0, 25.7, .7); s.boite((0, -.65, 26.75), (7.2, 1.3, .45), PB_S, "orne"); [s.copie("modillon", (x, 0, 25.2 if abs(x) > 2 else 25.9), 0, (.55, 1.1, 1.5 if abs(x) > 2 else .85)) for x in (-3.1, -1.1, 0, 1.1, 3.1)]
        s.balustrade([(-3.45, 0), (-3.45, -1.15), (3.45, -1.15), (3.45, 0)], 27.2, 1.05, PB_S); [s.boite((x, -1.15, 27.2), (.5, .4, 1.1), PB_S, "orne", dessous=False) for x in (-3.4, 3.4)]; [s.copie("engagee", (e * x, -.12, 27.95), 0, (8.4,) * 3) for e in (1, -1) for x in (2.55, 3.65, )]; [s.boite((e * 4.9, -.05, 28.3), (.6, .12, 7.6), PB_S, "bossage", dessous=False) for e in (1, -1)]
        s.faces([(-2., -.2, 35.1), (2., -.2, 35.1), (1.5, -.7, 36.2), (.5, -.85, 37.5), (-.5, -.85, 37.5), (-1.5, -.7, 36.2)], [(0, 1, 2, 3, 4, 5)], PB_S * .94, "orne"); s.copie("muse", (-1.25, -.55, 35.3), .5, (2., 1.8, 2.)); s.copie("muse", (1.25, -.55, 35.3), -.5, (2., 1.8, 2.))
        T_ = [(-5.9, 38.5), (5.9, 38.5), (0, 40.75)]; s.mur(T_, (), PB, "tuffeau", -.3)
        for e in (1, -1): s.faces([(e * 6.1, -1.0, 38.45), (0, -1.0, 40.8), (0, -1.0, 41.15), (e * 6.1, -1.0, 38.8), (0, .2, 41.2), (e * 6.1, .2, 38.85), (0, -.3, 40.7), (e * 6.1, -.3, 38.4)], [(0, 1, 2, 3)[::e], (3, 2, 4, 5)[::e], (7, 6, 1, 0)[::e]], PB_S, "orne"); s.copie("muse", (e * 3.6, .25, 41.), 0, (2.1, 1.8, 1.8))
        s.fin(); s.etages([(38.4, rect(-7.5, -5.3, v0 - 5.7, v0 + 5.5)), (41., rect(-7.5, -5.3, v0 - 5.7, v0 + 5.5))], PB, "tuffeau", (False, True))
    # murs en retour des ailes, pilastres
    pil = lambda x, l=.9, z0=27.95, z1=36.35: s.boite((x, -.06, z0), (l, .16, z1 - z0), PB, "orne", dessous=False) or s.boite((x, -.1, z1 - .75), (l + .1, .26, .7), PB_S, "orne", evase=(1.2, 1.3)) or s.boite((x, -.1, z0), (l + .14, .24, .4), PB_S, "orne", dessous=False)
    L = mur(19); pil(-2.6), pil(2.2); s.cadre(-1.6, 1.3, 28.6, 35.6, .25, 0, .12, PB_S); s.copie("muse", (-.1, -.35, 28.6), 0, (3.2, 2.8, 3.4)); s.fin(); L = mur(21); pil(2.6), pil(-2.2); s.cadre(-1.3, 1.6, 28.6, 35.6, .25, 0, .12, PB_S); s.copie("muse", (.1, -.35, 28.6), 0, (3.2, 2.8, 3.4)); s.fin()
    def aile(k, u, e, f=()): a, b = np.array(PL[k]), np.array(PL[(k + 1) % n]); return e * (u - (a[0] + b[0]) / 2)
    for e, (ka, kb, kc, kd) in ((1, (0, 2, 4, 6)), (-1, (17, 15, 13, 11))):                                       # longs côtés
        x = aile(ka, -1.8, e); mur(ka, [("mu_grande", x, 21.35)], [("mu_mini", x, 28.4), ("mu_mini", x, 32.6)]); appui(x, 1.3); clef(x, 25.7, .7); [pil(x + q) for q in (-2.4, 2.4)]; s.fin()
        for k, u in ((kb, 8.4), (kd, 65.2)):
            x = aile(k, u, e); L = mur(k, [("mu_grande", x, 21.35)]); appui(x, 1.3); clef(x, 25.7, .7); [s.copie("engagee", (x + q, -.12, 27.95), 0, (8.4,) * 3) for q in (-5.4, -4.1, 4.1, 5.4)]; s.cadre(x - 2.3, x + 2.3, 28.6, 35.6, .3, 0, .14, PB_S); s.cadre(x - 1.2, x + 1.2, 29.2, 34.2, .22, 0, .1, PB_S); s.mur(rect(x - 1., x + 1., 29.4, 34.), (), PB_S * .8, "orne", -.01); s.copie("muse", (x, -.35, 29.4), 0, (3.2, 2.8, 3.2)); s.fin()
        U = [25.5 + 3.9 * j for j in range(9)]; mur(kc, [("mu_grande", aile(kc, 18.8, e), 21.35)] + [("mu_petite", aile(kc, u, e), 21.5) for u in U]); appui(aile(kc, 18.8, e), 1.3); clef(aile(kc, 18.8, e), 25.7, .7); [pil(aile(kc, u, e), .8) for u in [16.2, 21.6] + [u - 1.95 for u in U] + [U[-1] + 1.4]]; [s.cadre(aile(kc, u, e) - 1.2, aile(kc, u, e) + 1.2, 28.8, 35.3, .16, 0, .08, PB_S) for u in U + [18.8]]; s.fin()
        for k in ((1, 3, 5) if e > 0 else (12, 14, 16)): mur(k); s.fin()
    for k, X in ((7, (0,)), (8, (-14.6, -10.95, -7.3, -3.65, 0, 3.65, 7.3, 10.95, 14.6)), (10, (0,))):         # façade du fond, d'après les côtés
        mur(k, [("mu_grande" if X == (0,) else "mu_petite", x, 21.5) for x in X]); [pil(x, .8) for x in ([q - 1.82 for q in X] + [X[-1] + 1.82] if len(X) > 1 else (-5., -3.6, 3.6, 5.))]; [s.cadre(x - 1.2, x + 1.2, 28.8, 35.3, .16, 0, .08, PB_S) for x in X]; s.fin()
    mur(9); s.fin()
    # attique et balustrades au-dessus des avant-corps, des ailes et de la cour
    S_ = lambda *P: [tuple(p) for p in P]
    for Q in (S_((-5.3, -31.45), (1.5, -31.45), (1.5, -32.25), (14.9, -32.25), (14.9, -31.5), (23.3, -31.5)), S_((58.3, -32.3), (ur(-32.3) - .3, -32.3), (ur(-20) - .3, -20.2)), S_((ur(17.7) + .4, 17.7), (ur(30.5) + .4, 30.5), (60.7, 30.5)), S_((23.3, 29.8), (14.9, 29.85), (14.9, 30.65), (1.5, 30.65), (1.5, 29.9), (-5.3, 29.9)), S_((-5.3, 19.2), (1.65, 19.2), (1.65, -19.7), (-5.3, -19.7))):
        I = [tuple(q[:2]) for q in cote(Q, -.45)]; s.lame([(*p, 39.75) for p in Q], [(*p, 38.4) for p in Q], PB, "tuffeau"); s.lame([(*p, 39.75) for p in I], [(*p, 39.75) for p in Q], PB_S, "orne"); s.lame([(*p, 38.4) for p in I], [(*p, 39.75) for p in I], PB_S * .8, "tuffeau"); s.balustrade([tuple(q[:2]) for q in cote(Q, -.22)], 39.75, 1.28, PB_S, des=3.9)
    # couvertures : galeries à deux pentes vitrées, faîte plat de plomb ; petite galerie ; grand patio en verrière
    s.dalle([(*p, 38.45) for p in decale(PL, -.3)], ZINC * .75, "zinc", [[(*p, 38.45) for p in rect(3., 67., -19.8, 17.6)]]); s.dalle([(*p, 36.4) for p in rect(2., 68., -20., 18.)], ZINC * .55, "zinc", [[(*p, 36.4) for p in rect(24., 59., -19., 17.)]])
    PR = [(6.0, 39.5), (5.05, 39.5), (5.0, 40.1), (4., 40.2), (2.1, 42.25), (1.7, 43.2), (.62, 44.6), (-.62, 44.6), (-1.7, 43.2), (-2.1, 42.25), (-4., 40.2), (-5.1, 40.1), (-5.2, 38.8), (-6.1, 38.75), (-6.2, 36.3)]; MA = ["zinc", "orne", "zinc", "verriere", "orne", "zinc", "plomb_", "zinc", "orne", "verriere", "zinc", "orne", "zinc", "orne"]
    def galerie(A, pr=PR, ma=MA):
        A = np.array(A, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
        for (p, a), (q, b), m in zip(pr, pr[1:], ma):
            P, Q = cote(A, p), cote(A, q)
            for j in range(len(A) - 1):
                V = [(*P[j], a), (*P[j + 1], a), (*Q[j + 1], b), (*Q[j], b)]
                if m == "verriere":
                    e = (A[j + 1] - A[j]) / np.hypot(*(A[j + 1] - A[j])); X_ = [float((np.array(v[:2]) - A[j]) @ e) / 2.4 for v in V]; h = math.hypot(p - q, a - b) / 1.45; s.faces(V, [(0, 1, 2, 3)], lin((214, 224, 226)), "verriere", True, [(x, y) for x, y in zip(X_, (0, 0, h, h))])
                else: s.faces(V, [(0, 1, 2, 3)], {"zinc": ZINC * 1.05, "orne": ALU * .8, "plomb_": lin((158, 148, 138))}[m], "zinc" if m == "plomb_" else m)
    E1, E2, W2, W1 = (-2.3, -25.75), (65.75, -25.75), (67.6, 23.9), (-2.3, 23.9); galerie([E1, E2, W2, W1]); galerie([(8.75, 23.9), (8.75, -25.75)])
    for v in (-25.75, 23.9):                                         # croupes au-devant des ailes
        F = [(p, z) for p, z in PR if abs(p) <= 4.01]; s.faces([(-2.3, v + p, z) for p, z in F] + [(-5.3, v + p, 40.2) for p, z in F], [(i, i + 1, len(F) + i + 1, len(F) + i) for i in range(len(F) - 1)], lin((214, 224, 226)), "verriere", True, [(p / 2.4, z / 1.6) for p, z in F] + [(p / 2.4, 27.) for p, z in F]); s.etages([(38.4, rect(-5.3, -2.3, v - 4., v + 4.)), (40.2, rect(-5.3, -2.3, v - 4., v + 4.))], ZINC, "zinc")
    for v0, v1 in ((-18.4, 16.6),):                                  # petite galerie basse
        for e in (1, -1): s.faces([(19. + e * 2., v0, 38.55), (19. + e * 2., v1, 38.55), (19., v1, 41.15), (19., v0, 41.15)], [(0, 1, 2, 3)], lin((214, 224, 226)), "verriere", True, [(0, 0), (14, 0), (14, 2), (0, 2)]); s.lame([(19. + e * 2., v0, 38.6), (19. + e * 2., v1, 38.6)], [(19. + e * 2., v0, 36.4), (19. + e * 2., v1, 36.4)], ALU, "orne")
        for v, w in ((v0, 1), (v1, -1)): s.pan([(17., v, 38.55), (21., v, 38.55), (19., v, 41.15)], ZINC, "zinc"); s.lame([(17., v, 38.6), (21., v, 38.6)], [(17., v, 36.4), (21., v, 36.4)], ALU, "orne")
        for u, h, l in ((15.6, 38.1, 1.1), (22.9, 38.15, 1.6)): s.boite((u, -.8, 36.4), (l, 35.6, h - 36.4), ALU * .95, "zinc", dessous=False)
    C = [rect(24., 59.4, -19.6, 17.4), rect(30.2, 53.3, -12.85, 10.45), rect(34.8, 48.6, -8.4, 6.), rect(34.9, 48.5, -8.3, 5.9), rect(41.7, 41.8, -1.25, -1.15)]; Z = (36.7, 33.85, 36.1, 37.15, 40.1)
    for (P, a), (Q, b), m, nv in ((((C[0]), Z[0]), ((C[1]), Z[1]), "verriere", 4), ((C[1], Z[1]), (C[2], Z[2]), "verriere", 3), ((C[2], Z[2]), (C[3], Z[3]), "orne", 1), ((C[3], Z[3]), (C[4], Z[4]), "zinc", 1)):
        for j in range(4):
            p0, p1, q1, q0 = P[j], P[(j + 1) % 4], Q[(j + 1) % 4], Q[j]; L = math.dist(p0, p1); l = math.dist(q0, q1); V = [(*p0, a), (*p1, a), (*q1, b), (*q0, b)]; r = L / 4.; s.faces(V, [(0, 1, 2, 3)], {"verriere": lin((206, 222, 222)) * (1 - .10 * (j % 2)), "orne": ALU, "zinc": lin((196, 206, 218)) * (1.05 - .12 * (j % 2))}[m], m, True, None if m != "verriere" else [(0, 0), (r, 0), (r * (1 + l / L) / 2, nv), (r * (1 - l / L) / 2, nv)])
    for a, b, c in zip(C[0], C[1], C[2]): s.poutre((*a, 36.75), (*b, 33.95), .34, ALU, "orne", h=.2); s.poutre((*b, 33.95), (*c, 36.15), .34, ALU, "orne", h=.2); s.poutre((*c, 37.15), (41.75, -1.2, 40.15), .22, ALU, "orne", h=.16)
    s.lame([(*p, 33.9) for p in C[1] + C[1][:1]], [(*p, 33.92) for p in decale(C[1], .4)] + [(*decale(C[1], .4)[0], 33.92)], ALU * .7, "orne")
    for p, q in (((24., -1.2, 36.8), (30.2, -1.2, 33.95)), ((30.2, -1.2, 33.95), (34.8, -1.2, 36.2)), ((48.6, -1.2, 36.2), (53.3, -1.2, 33.95)), ((53.3, -1.2, 33.95), (59.4, -1.2, 36.8)), ((41.7, -19.6, 36.8), (41.7, -12.85, 33.95)), ((41.7, -12.85, 33.95), (41.7, -8.4, 36.2)), ((41.7, 6., 36.2), (41.7, 10.45, 33.95)), ((41.7, 10.45, 33.95), (41.7, 17.4, 36.8))): s.poutre(p, q, .8, ALU, "orne", h=.16)
    # perron, parvis haut, deux vitrines de verre
    for k, (u, z) in enumerate(((-8.1, 17.6), (-7.65, 17.83), (-7.2, 18.05), (-6.75, 18.28), (-6.3, 18.58), (-4.75, 18.86), (-4.3, 19.08), (-3.85, 19.3))): s.etages([(16.7, rect(u, 1.3, -12.6, 13.8)), (z, rect(u, 1.3, -12.6, 13.8))], PB_S * (1. - .05 * (k % 2)), "pierre", (False, True))
    s.etages([(16.7, rect(-3.5, 1.3, -19.3, 18.8)), (19.42, rect(-3.5, 1.3, -19.3, 18.8))], PB_S, "tuffeau", (False, True))
    for v in (-15.4, 14.35): s.etages([(16.7, rect(-6.6, -3.5, v - 1.35, v + 1.35)), (19.5, rect(-6.6, -3.5, v - 1.35, v + 1.35))], PB, "tuffeau", (False, True)); s.etages([(19.5, rect(-6.5, -3.7, v - 1.25, v + 1.25)), (22.9, rect(-6.5, -3.7, v - 1.25, v + 1.25))], lin((150, 162, 166)), "verre", (False, True)); [s.boite((u, w, 19.5), (.1, .1, 3.45), ALU, "orne", dessous=False) for u in (-6.5, -3.7) for w in (v - 1.25, v + 1.25)]; s.dans((-5.1, v, 22.85)); [s.boite((0, w, 0), (2.9, .1, .1), ALU, "orne") for w in (-1.25, 1.25)]; [s.boite((w, 0, 0), (.1, 2.6, .1), ALU, "orne") for w in (-1.4, 1.4)]; s.fin()
    for v in (-9., -4.4, 5., 9.6):                                   # rampes
        for a, b in (((-8., v, 18.35), (-3.4, v, 20.3)), ((-3.4, v, 20.3), (-2.4, v, 20.3))): s.poutre(a, b, .07, GRIS_F * .5, "orne")
        [s.poutre((u, v, z - .95), (u, v, z), .06, GRIS_F * .5, "orne", cotes=3) for u, z in ((-7.9, 18.4), (-5.7, 19.33), (-3.4, 20.3), (-2.4, 20.3))]
    return s


MODELES.update({k: fenetre for k in FEN if k.startswith("mu_")}); OPAQUES.update({k: 1 for k in FEN})


# ---- le passage Pommeraye : l'îlot entier, coordonnées du repère île ; trois galeries sous verrière, trois entrées
TOITS = (                                                            # versants relevés au LiDAR (plan ajusté sur les points) : matière (ardoise ou zinc), sommets en repère île
    ("z", (541.9, 861.8, 31.44), (548.7, 861.6, 33.55), (549.2, 867, 33.63), (552, 877.5, 34.34), (545.3, 881.9, 32.20), (543, 877.5, 31.55), (541.9, 876.8, 31.22)),
    ("a", (545.3, 881.9, 31.42), (552, 877.5, 33.57), (560, 877, 33.38), (567.8, 876.2, 33.37), (569.6, 879.6, 31.28)),
    ("a", (549.2, 867, 33.60), (551.4, 871.6, 32.00), (554, 876.8, 31.50), (552, 877.5, 33.60)),
    ("z", (542.2, 849.6, 32.89), (548.9, 849.4, 36.59), (548.9, 861.6, 36.39), (542.2, 861.9, 32.68)),
    ("a", (548.9, 849, 36.50), (555.7, 846.9, 32.61), (555.9, 863, 32.85), (549.2, 866.7, 36.72)),
    ("a", (549.3, 866.8, 33.98), (555.9, 863, 34.21), (558.2, 868, 31.44), (552.3, 871.3, 31.28)),
    ("a", (552, 877.5, 31.93), (554.3, 876.6, 31.91), (561.6, 873, 31.47), (566, 870.8, 31.18), (567.8, 876.2, 34.20)),
    ("a", (569.7, 879.5, 27.08), (598.5, 876.9, 27.07), (597.9, 872.6, 28.89), (569.8, 873.9, 29.43)),
    ("a", (565.7, 870.5, 26.63), (573, 866.6, 26.72), (576.8, 869.9, 29.87), (569.4, 874, 29.85)),
    ("a", (569.6, 874, 29.08), (576.8, 869.9, 29.23), (579.2, 866.8, 29.94), (581.2, 868.6, 28.86), (580.9, 873.2, 27.16)),
    ("a", (580.8, 873.3, 27.79), (583.8, 873.2, 29.33), (583.4, 870.4, 29.82), (581.2, 868.8, 29.10)),
    ("a", (579.2, 866.8, 26.68), (587.4, 862.4, 26.31), (586.6, 866, 28.00), (583.4, 870.4, 29.54), (581.2, 868.6, 28.09)),
    ("a", (583.8, 873.2, 29.39), (588.3, 872.7, 26.53), (587.9, 862.4, 25.57), (587.2, 862.4, 26.00), (583.4, 870.4, 29.31)),
    ("a", (590.8, 860.7, 26.63), (592.9, 859.9, 28.22), (594.2, 872.6, 27.59), (591.8, 872.6, 25.88)),
    ("a", (592.9, 859.9, 27.48), (595.4, 861, 25.92), (595.9, 866, 26.17), (594.4, 869.2, 27.56), (594.2, 872.6, 28.09)),
    ("a", (594.2, 872.6, 26.01), (597.4, 872.5, 25.29), (600.4, 868.8, 26.35), (594.4, 869.2, 27.60)),
    ("a", (594.4, 869.2, 27.50), (600.4, 868.8, 26.90), (598.8, 863.8, 25.60), (595.7, 864.6, 26.00)),
    ("a", (598.4, 875.6, 22.29), (608.1, 874, 22.19), (606.2, 868, 24.96), (600.4, 868.2, 25.35), (598.3, 871, 24.31)),
    ("a", (600.4, 868.2, 24.86), (606.2, 868, 25.56), (611.4, 866.2, 25.57), (608, 861.2, 23.21), (600.2, 864.2, 23.31)),
    ("a", (606.4, 858.5, 22.90), (609.5, 857.6, 22.90), (610.4, 861.8, 22.50), (607.2, 861.4, 22.00)),
    ("a", (569.7, 857.4, 29.40), (571.2, 856.6, 30.39), (577.2, 868.8, 30.15), (576.8, 869.9, 29.64), (573.2, 866.6, 28.69)),
    ("a", (571.2, 856.6, 29.22), (574, 857.3, 28.08), (579.1, 866.6, 28.08), (577.2, 868.8, 29.53)),
    ("a", (556.2, 860.9, 30.16), (569, 857.2, 29.39), (570.4, 861.9, 28.00), (558.2, 868, 28.09)),
    ("a", (556.8, 859.6, 27.94), (558.6, 857.3, 27.45), (569.2, 851.8, 27.50), (570.6, 851, 27.47), (571.6, 856.4, 29.67), (569, 857.2, 29.45), (556.2, 860.9, 28.31)),
    ("a", (568, 849.6, 25.26), (573.4, 847.6, 26.63), (574.2, 851.2, 26.36), (571.6, 852.9, 25.61), (569.6, 851.4, 25.37)),
    ("a", (573.4, 847.6, 26.55), (580.9, 845, 24.51), (580, 848, 25.07), (574.2, 851.2, 26.78)),
    ("a", (571.8, 852.9, 26.38), (580, 848.2, 26.58), (581.4, 845, 27.70), (590.6, 840.8, 27.43), (594.2, 846.3, 24.07), (574.1, 857.3, 23.83)),
    ("a", (590.8, 840.6, 24.00), (592.9, 836.4, 22.63), (596.4, 836.2, 23.17), (597.8, 841.2, 25.50), (591.6, 844.2, 25.64)),
    ("a", (594.4, 843, 25.07), (599.4, 840.8, 25.08), (600.6, 842.4, 25.17), (595.2, 845.2, 25.19)),
    ("a", (594.2, 846.3, 23.84), (601.6, 841.8, 24.10), (603.6, 844.6, 22.48), (595.7, 849.1, 22.33)),
    ("a", (594.1, 832.9, 22.43), (597.9, 832, 24.17), (598.2, 834.2, 23.89), (600.8, 834.4, 24.93), (602.8, 838.2, 25.04), (597, 840.2, 22.27)),
    ("a", (600.8, 834.4, 25.15), (609.1, 831.8, 22.47), (610, 834.4, 22.59), (602.8, 838.2, 25.14)),
    ("a", (600.4, 840.1, 23.54), (610.4, 834.2, 24.02), (618.1, 830.6, 23.79), (617.6, 836, 20.55), (604.2, 843.6, 20.11), (602.5, 843.6, 20.66)),
    ("a", (616.8, 828.4, 25.91), (623.6, 826.9, 24.50), (626.2, 831.4, 20.39), (617.6, 836, 20.28), (618.1, 830.6, 23.89)),
    ("a", (610.2, 833.7, 24.33), (613, 832.6, 24.17), (617.8, 830.7, 23.90), (618.1, 830.6, 23.88), (617, 831.4, 23.81), (611, 834.2, 23.99)),
    ("a", (626.9, 831.8, 23.32), (632.1, 831.8, 26.86), (634, 839.4, 25.58), (629.4, 840.6, 22.04), (628.4, 836.6, 22.72)),
    ("a", (626.2, 831.4, 23.01), (631.9, 831.6, 26.72), (629.8, 826, 27.43), (628, 825.9, 26.27)),
    ("a", (623.6, 826.9, 26.65), (628, 825.6, 26.32), (626.2, 831.4, 22.51)),
    ("a", (634, 839.4, 25.90), (638.5, 838.1, 22.55), (634.2, 822.8, 22.30), (629.2, 824.4, 26.06)),
    ("a", (593.6, 858.9, 24.42), (602.6, 857.6, 25.91), (600.6, 855, 24.36), (599.2, 855.7, 24.34)),
    ("a", (595.4, 861, 25.32), (603.9, 859.2, 24.67), (602.6, 857.6, 25.31), (593.9, 858.9, 26.12)),
    ("z", (597.8, 852.9, 22.76), (599.5, 853.9, 23.53), (605.3, 852.4, 24.17), (605.2, 848.8, 22.68)),
    ("z", (605.4, 848.6, 20.56), (605.6, 851.8, 21.54), (612.9, 849.4, 21.94), (612.3, 845, 20.55)),
    ("a", (605.3, 852.4, 25.84), (602.4, 854.2, 25.26), (614.8, 850.7, 25.29), (613.4, 849.4, 26.27)),
    ("z", (612.8, 844.9, 23.07), (620.4, 843.3, 22.25), (619, 841.6, 22.24)),
    ("z", (619, 841.6, 20.48), (620.4, 843.3, 21.26), (629.4, 840.8, 22.02), (628.3, 836.6, 20.49)),
    ("z", (555.9, 847.1, 18.40), (558.1, 847, 19.40), (558.7, 853.6, 19.40), (556, 855, 18.40)),
    ("z", (595.6, 861.1, 16.30), (600.2, 859.9, 15.30), (600.3, 863.6, 15.20), (596, 864.4, 16.30)),
    ("z", (573.9, 856.7, 15.60), (574.6, 858.1, 15.60), (595.8, 846.7, 15.60), (595.1, 845.3, 15.60)),)
SOL_P = lambda x, y: float(np.interp(x + 590, (540, 556, 570, 585, 599, 608, 622, 640), (15.8, 14.4, 13., 11.7, 10.3, 9.4, 8., 7.) if y > 5 else (16., 12., 11.8, 11., 9., 8.4, 7.5, 7.)))
FEN.update(po_haute=dict(a=.56, h=2.45, cor=2, tr=(.36, .72), ch=.18, app=0), po_moyenne=dict(a=.55, h=2.1, tr=(.36, .7), ch=.17, fer=1), po_attique=dict(a=.52, h=1.55, tr=(.5,), ch=.15), po_balcon=dict(a=.55, h=2.25, tr=(.36, .7), ch=.17, fer=2, app=0), po_geminee=dict(a=.62, h=2.75, c=.62, n=4, tr=(.36, .7), ch=.2, app=0), po_oeil=dict(a=.62, h=1.9, c=.62, n=4, tr=(.5,), ch=.2, app=0), po_porte=dict(a=.85, h=3.1, c=.85, n=4, tr=(.24, .70), ch=.22, app=0, vit=lin((52, 58, 58)), cadre=FER))
EN = lin((238, 221, 193))


@modele(False)
def lucarne(_):                                                      # lucarne de 1,1 m : face vitrée, joues et petit toit de zinc
    s = Bat("lucarne"); s.faces([(x, y, z) for x in (-.55, .55) for y, z in ((0, 0), (0, 1.55), (2.6, 1.55), (2.6, .9))], [(0, 3, 2, 1), (4, 5, 6, 7)], ZINC * .85, "orne"); s.mur(rect(-.55, .55, 0, 1.55), (), PI_S, "orne"); s.mur(rect(-.36, .36, .2, 1.35), (), BLEU, "verre", -.02); s.boite((0, -.03, .2), (.07, .04, 1.15), BOIS, "bois"); s.faces([(-.7, -.15, 1.5), (.7, -.15, 1.5), (.7, 2.7, 1.62), (-.7, 2.7, 1.62), (0, -.15, 1.82), (0, 2.7, 1.86)], [(0, 1, 4), (1, 2, 5, 4), (3, 0, 4, 5)], ZINC * .8, "orne"); return s


@modele(False)
def console(_): s = Bat("console"); s.faces([(-.5, 0, 0), (.5, 0, 0), (.5, -.35, .08), (-.5, -.35, .08), (.5, -.45, .5), (-.5, -.45, .5), (.5, -1, .72), (-.5, -1, .72), (.5, -1, 1), (-.5, -1, 1)], [(1, 0, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 9, 8)], PI_S, "orne"); s.faces([(e * .5, y, z) for e in (1, -1) for y, z in ((0, 0), (-.35, .08), (-.45, .5), (-1, .72), (-1, 1), (0, 1))], [(0, 5, 4, 3, 2, 1), (6, 7, 8, 9, 10, 11)], PI_S * .9, "orne"); return s


def souche(s, x, y, a, b, z0, z1, n=0): s.boite((x, y, z0), (a, b, z1 - z0), EN * .86, "tuffeau", dessous=False); s.boite((x, y, z1), (a + .14, b + .14, .14), PI_G, "orne"); L = max(a, b); n = n or max(1, round(L / .55)); [s.boite((x + (t * L if a > b else 0), y + (t * L if b >= a else 0), z1 + .14), (.24, .24, .42), lin((160, 92, 66)), "orne", evase=(.8, .8), dessous=False) for t in ((np.arange(n) + .5) / n - .5)]


def devanture(s, x0, x1, z0, z1, n=2, col=CREME, bandeau=BORD, vit=lin((66, 66, 68)), porte=None):      # boutique de bois : soubassement, vitrine à petits bois, enseigne, corniche
    L = x1 - x0; xm = (x0 + x1) / 2; s.boite((xm, -.09, z0), (L, .18, z1 - z0), col, "bois", dessous=False); s.boite((xm, -.12, z0), (L - .1, .26, .55), NOIR * 1.3, "bois", dessous=False); zb, zh = z1 - .78, z1; s.boite((xm, -.12, zb), (L - .24, .2, .5), bandeau, "orne"); s.bandeau(x0 - .05, x1 + .05, z1 + .02, .34, .3, col=col); w = (L - .3) / n
    for k in range(n): a = x0 + .15 + k * w + .13; b = a + w - .26; s.mur(rect(a, b, z0 + .6, zb - .12), (), vit, "verre", -.19); s.boite(((a + b) / 2, -.2, z0 + .6 + (zb - z0 - .7) * .70), (b - a, .06, .07), col, "bois"); [s.boite((a + (b - a) * t, -.2, z0 + .6), (.06, .06, zb - z0 - .72), col, "bois") for t in ((.5,) if b - a < 2.4 else (.33, .67))]


def baie_fer(s, x0, x1, z0, z1, zm):                                 # grande baie d'acier noir sur deux niveaux, garde-corps à losanges
    L = x1 - x0; xm = (x0 + x1) / 2; s.boite((xm, -.02, z0), (L, .1, z1 - z0), FER, "orne", dessous=False); s.mur(rect(x0 + .3, x1 - .3, z0 + .12, zm - .72), (), lin((62, 64, 66)), "verre", -.09); s.mur(rect(x0 + .3, x1 - .3, zm, z1 - .1), (), lin((104, 108, 108)), "verre", -.09); s.boite((xm, -.12, zm - .7), (L, .2, .68), FER * .8, "orne"); [s.boite((x0 + .3 + (L - .6) * t, -.1, z), (.07, .1, h), FER, "orne") for t in (0, .25, .5, .75, 1) for z, h in ((zm, z1 - zm - .1), (z0, zm - .72 - z0))]; s.grille(x0 + .3, x1 - .3, zm + .05, zm + .95, -.2, pas=.8)


def bow(s, x0, x1, z0, z1): L = x1 - x0; xm = (x0 + x1) / 2; s.boite((xm, -.12, z0), (L, .24, z1 - z0), BOIS * .8, "bois", dessous=False); [s.mur(rect(a, b, z0 + .15, z1 - .25), (), lin((168, 168, 162)), "verre", -.25) for a, b in ((x0 + .12, x0 + .85), (x0 + 1., x1 - 1.), (x1 - .85, x1 - .12))]; [s.boite((x, -.26, z0 + .12), (.07, .05, z1 - z0 - .3), BOIS, "bois") for x in (xm - .35, xm + .35)]; s.boite((xm, -.26, z0 + (z1 - z0) * .62), (L - .2, .05, .07), BOIS, "bois")     # vitrage d'entresol, voilages clairs


def enseigne(s, x, a, zb, sp, t, y=.4):                              # l'ombre de l'arche et son lettrage doré, grille au-dessous
    K = [(x + p, q) for p, q in arc(a, sp, t, 0, 6)]; P = [(x - a, zb), (x + a, zb)] + K; h = min(t - zb, a * 1.25); s.faces([(p, y, q) for p, q in P], [tuple(range(len(P)))], lin((255, 255, 255)), "lettres", True, [((p - x + a) / (2 * a), min(.999, max(0, (q - zb) / h * .95))) for p, q in P]); [s.boite((x - a + 2 * a * (k + .5) / 15, y, zb - 1.7), (.035, .035, 1.7), FER * .8, "orne") for k in range(15)]; s.boite((x, y, zb - 1.05), (2 * a, .04, .05), FER * .8, "orne"); s.boite((x, y, zb - .04), (2 * a, .05, .06), FER * .8, "orne")


def arche(s, x, a, z0, sp, t, zb, p=.8):                             # rend le contour à percer
    K = [(x + q, z) for q, z in contour(a, z0, sp, t, 0, 7)]; s.ruban(K, 0, K, p, PI, "tuffeau"); s.nervure([(x + q, z) for q, z in arc(a, sp, t, .24, 7)], .42, 0, .12, PI_S); s.nervure([(x + q, z) for q, z in arc(a, sp, t, .52, 7)], .12, 0, .1, PI_S); [s.boite((x + e * (a + .22), -.06, sp - .3), (.62, .2, .3), PI_S, "orne") for e in (1, -1)]; s.boite((x, -.16, t + .02), (.5, .36, .8), PI_S, "orne", evase=(1.3, 1.3)); enseigne(s, x, a, zb, sp, t); return K


def couloir(s, L, w, zf, zs, zh, n, voute=None):                     # galerie vue de la rue : sol, boutiques des deux côtés, étage, arc du fond ; repère : x vers le fond, y vers la gauche
    s.faces([(0, -w, zf), (L, -w, zf), (L, w, zf), (0, w, zf)], [(0, 1, 2, 3)], lin((150, 142, 130)), "orne"); s.faces([(0, -w, zh), (L, -w, zh), (L, w, zh), (0, w, zh)], [(3, 2, 1, 0)], EN if voute else lin((226, 232, 232)), "orne" if voute else "verriere", True, None if voute else [(0, 0), (L / 2, 0), (L / 2, 2), (0, 2)])
    for e in (1, -1):
        s.dans((L / 2 if e > 0 else L / 2, e * w, 0), 0 if e > 0 else pi); X = np.linspace(-L / 2, L / 2, n + 1); q = lambda a, b, z0, z1, c, y=0., m="orne": s.faces([(a, -y, z0), (b, -y, z0), (b, -y, z1), (a, -y, z1)], [(0, 1, 2, 3)], c, m); q(-L / 2, L / 2, zf, zh, EN); q(-L / 2, L / 2, zf, zf + .5, NOIR * 1.3, .03); q(-L / 2, L / 2, zs - .55, zs - .1, BORD, .04); q(-L / 2, L / 2, zs - .08, zs + .14, CREME * .9, .12)
        for a, b in zip(X, X[1:]): q(a + .28, b - .28, zf + .55, zs - .7, lin((112, 104, 92)), .02, "verre"); q((a + b) / 2 - .04, (a + b) / 2 + .04, zf + .5, zs - .6, CREME, .05, "bois"); (q((a + b) / 2 - .5, (a + b) / 2 + .5, zs + .8, zs + 2.8, lin((120, 122, 118)), .02, "verre") if zh - zs > 3.2 else None); s.boite((a, -.06, zf + .4), (.3, .14, zh - zf - .4), PI_S * 1.03, "orne", dessous=False)
        s.fin()
    if voute: s.dans((0, 0, 0), -pi / 2); [s.mur(rect(*sorted((e * w, e * (w + 1.1))), zf - .4, zh), (), EN, "tuffeau") for e in (1, -1)]; s.fin()
    s.dans((L, 0, 0), -pi / 2); a = w * .62; K = contour(a, zf, zs + .1, zs + .1 + a, 0, 5); s.mur(rect(-w, w, zf - .02, zh), [K], EN, "orne"); ((s.mur(K, (), lin((120, 104, 84)), "orne", .5), [s.boite((x, .42, zf), (.09, .1, zs + .1 + a - zf), CREME, "bois") for x in (-a / 2, 0, a / 2)], s.boite((0, .42, zs - .5), (2 * a, .12, .45), BORD, "orne")) if voute != 2 else None); s.nervure(arc(a, zs + .1, zs + .1 + a, .15, 5), .2, 0, .08); (s.copie("muse", (0, .3, zf + 1.4), 0, (2., 2., 2.2)), s.boite((0, .3, zf), (.9, .4, 1.4), PI_S, "orne")) if voute != 2 else None; s.fin()


def pommeraye():
    s = Bat("passage_pommeraye", 590., 855., 0., SOL_P); s.dans((-590., -855., 0))
    # toits : chaque versant porte ses murs jusqu'au sol
    GAL = (((635.1, 829.5), (627.7, 834.1), 1.85, 14.8), ((627.7, 834.1), (596.7, 851.1), 2.45, 18.9), ((597., 851.1), (576.7, 861.95), 4., 23.6), ((545., 878.9), (553.4, 874.6), 1.55, 21.9), ((553.4, 874.55), (572.1, 864.35), 2.1, 25.7), ((591.8, 876.6), (590.05, 863.2), 1.6, 18.4))      # axes, demi-largeurs et plafonds des galeries
    RUES = ((542.6, 849.6, 543., 877.), (543., 877.3, 545.5, 881.4), (545.5, 881.4, 598.5, 876.4), (598.5, 875., 608., 873.6), (634.2, 822.6, 638.6, 838.2))
    def rue(p, q):
        m = (np.array(p[:2]) + np.array(q[:2])) / 2
        for a, b, c, d in RUES:
            e = np.array([c - a, d - b]); L = np.hypot(*e); e /= L; v = m - [a, b]; f = (np.array(q[:2]) - p[:2]); f /= np.hypot(*f) + 1e-9
            if -.5 < v @ e < L + .5 and abs(v[0] * e[1] - v[1] * e[0]) < 1.1 and (abs(f @ e) > .9 or math.dist(p[:2], q[:2]) < 1.9): return True
    def bas(x, y):                                                   # pied d'un mur : le sol, ou le plafond de la galerie qu'il enjambe
        z = s.sol(x - 590, y - 855) - .5
        for a, b, w, h in GAL:
            a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)); e = (b - a) / L; v = np.array([x, y]) - a
            if -.6 < v @ e < L + .1 and abs(v[0] * e[1] - v[1] * e[0]) < w + .1: z = max(z, h)
        return z
    for m, *P in TOITS:
        P = P if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(P, P[1:] + P[:1])) > 0 else P[::-1]; s.dalle(P, ARD if m == "a" else ZINC, "ardoise" if m == "a" else "zinc")
        for a, b in zip(P, P[1:] + P[:1]):
            if rue(a, b): s.faces([(a[0], a[1], a[2] - .2), (b[0], b[1], b[2] - .2), b, a], [(0, 1, 2, 3)], ZINC * .7, "orne"); continue
            A, B = np.array(a), np.array(b); n = max(2, int(math.dist(a[:2], b[:2]) / .25)); H = [bas(*(A + (B - A) * (k + .5) / n)[:2]) for k in range(n)]; C = [0] + [k for k in range(1, n) if abs(H[k] - H[k - 1]) > 1.5] + [n]
            for k, l in zip(C, C[1:]):
                p, q = A + (B - A) * k / n, A + (B - A) * l / n; zb = min(H[k:l])
                if zb < min(p[2], q[2]): s.faces([(p[0], p[1], zb), (q[0], q[1], zb), tuple(q), tuple(p)], [(0, 1, 2, 3)], EN * .8, "tuffeau")
    for x, y, a, b, z in ((559.2, 877.8, .7, 2.4, 33.7), (568.5, 876.9, .8, 2.9, 34.), (577.05, 876.5, .8, 2.7, 29.7), (584.8, 875.6, .9, 2.8, 29.8), (597.8, 873.3, .6, 2., 29.4), (581.9, 869., 1.6, .7, 31.8), (634.9, 839.5, 1., 1., 28.7), (614.9, 835., .7, 3., 22.8), (605.9, 835.2, .8, 2.2, 23.8), (575.6, 850.9, 2.8, .8, 27.4), (586., 844., 1.2, 1.6, 27.), (599.2, 866.1, .7, 2.6, 28.2), (563.6, 858., .7, .6, 30.1), (561.2, 863.2, .6, 1.3, 30.1), (584., 847.2, 1., .9, 26.), (607.7, 839., .7, .9, 24.5), (566.2, 853.4, 1., 1., 29.4), (561.9, 855.5, 1., 1., 29.4)): souche(s, x, y, a, b, z - 3.4, z)
    for x, y, r, l, z in ((610.3, 863.6, .24, 5.6, 26.3), (613., 847.4, .27, 3.6, 24.5), (556., 867.2, .27, 2.4, 33.1), (592.1, 865.4, .08, 1.2, 28.7)): s.dans((x, y, 0), r); s.boite((0, 0, z - 4.), (.4, l, 4.), EN * .8, "tuffeau", dessous=False); s.fin()      # mitoyens qui dépassent les toits
    s.dans((631., 829.4, 0), -.42); s.boite((0, 0, 22.), (3.9, .5, 4.9), EN * .86, "tuffeau", dessous=False); s.fin()
    for x, y in ((637.55, 836.9), (636.65, 833.5), (635.75, 830.3), (634.75, 827.), (633.95, 824.4)): s.dans((x, y, 0), pi / 2 + .27 - pi + pi); s.copie("lucarne", (0, 0, 22.85)); s.fin()
    for x in (574.6, 578.9, 583.): s.dans((x, 878.35 - (x - 574.6) * .09, 0), pi - .09); s.copie("lucarne", (0, 0, 26.95), 0, (1.1, .95, 1.)); s.fin()
    # verrières : galerie de la Fosse à lanterneau, galerie des Statues, galerie Santeuil, galerie du Puits-d'Argent
    V_ = lin((236, 226, 208))
    def verriere(a, b, PR, zb, ma=None, col=V_, bout=(1, 1)):
        a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); s.dans((*a, 0), math.atan2(*(b - a)[::-1]))
        for k, ((d, z), (e, w)) in enumerate(zip(PR, PR[1:])):
            m = ma[k] if ma else "verriere"; h = math.hypot(d - e, z - w); V = [(0, d, z), (L, d, z), (L, e, w), (0, e, w)]; s.faces(V, [(0, 1, 2, 3)], {"verriere": col, "zinc": ZINC, "ardoise": ARD, "orne": ALU}[m], m, True, [(0, 0), (L / 2.2, 0), (L / 2.2, h / 1.5), (0, h / 1.5)] if m == "verriere" else None)
        for x, i in ((0, bout[0]), (L, bout[1])): s.faces([(x, d, z) for d, z in PR] + [(x, PR[-1][0], i), (x, PR[0][0], i)], [tuple(range(len(PR) + 2))], EN * .9, "orne") if i else None
        for d, z in (PR[0], PR[-1]): s.faces([(0, d, zb), (L, d, zb), (L, d, z), (0, d, z)], [(0, 1, 2, 3)], EN * .92, "tuffeau"); s.poutre((0, d, z), (L, d, z), .16, ZINC * .8, "orne")
        if not ma or "verriere" in ma: r = max(PR, key=lambda p: p[1]); s.poutre((0, *r), (L, *r), .16, ALU * .8, "orne"); [s.poutre((x, *p), (x, *q), .09, ALU * .7, "orne", cotes=3) for x in np.arange(L % 4.4 / 2, L, 4.4) for p, q, m in zip(PR, PR[1:], ma or ["verriere"] * 9) if m == "verriere"]
        s.fin()
    verriere((627.7, 834.1), (595.5, 851.75), [(-2.55, 18.95), (-.95, 19.75), (-.95, 20.4), (0, 20.85), (.95, 20.45), (.95, 19.85), (2.5, 18.95)], 7., ["verriere", "orne", "verriere", "verriere", "orne", "verriere"], bout=(14.8, 18.9)); verriere((597.9, 850.6), (576.7, 861.95), [(-5.1, 23.6), (.5, 26.55), (4.4, 24.5)], 7., bout=(18.9, 23.4)); verriere((553.2, 874.55), (563.6, 869.0), [(-2.2, 26.05), (-.3, 27.2), (2.2, 25.75)], 13., ["ardoise", "ardoise"], bout=(21.9, 0)); verriere((563.6, 869.), (572.1, 864.35), [(-2.2, 26.05), (-.3, 27.2), (2.2, 25.75)], 13., bout=(0, 25.6)); verriere((589.9, 862.9), (591.2, 872.8), [(-1.4, 23.6), (.7, 24.5), (1.8, 23.8)], 18.4, bout=(18.4, 18.4))
    # rue Santeuil : boutique à bow-windows, grandes baies d'acier, porte cintrée, balcons, corniche à consoles
    s.face(542.75, 863.45, pi + .013); L = 13.95; X = lambda x: x - L; zs = 15.; AX = (2.2, 6., 10.3, 14., 17.3, 21.4, 25.5)
    H = [s.baie("po_porte", X(14.), 16.15)] + [s.baie("po_oeil" if x == 14. else "po_haute", X(x), 24.15) for x in AX] + [s.baie("po_attique", X(x), 28.35) for x in AX]; s.mur(rect(-L, L, zs, 31.35), H, EN * 1.02, "tuffeau"); corniche(s, -L, L, 23.7, .55, .7); s.bandeau(-L, L, 27.95, .22, .4); corniche(s, -L, L, 31.5, .45, .5)
    devanture(s, X(.1), X(8.1), 15.7, 20.6, 3); [bow(s, X(x - 1.55), X(x + 1.55), 20.75, 22.9) for x in (2.15, 6.05)]; [baie_fer(s, X(a), X(b), 15.7, 22.9, 20.1) for a, b in ((8.5, 12.2), (15.75, 18.95), (19.85, 23.05), (23.95, 27.15))]; s.boite((X(14.), -.12, 19.9), (3.2, .22, .3), PI_S, "orne"); s.nervure([(X(14.) + x, z) for x, z in ((1.2, 20.5), (1.2, 21.2), (.75, 21.7), (-.75, 21.7), (-1.2, 21.2), (-1.2, 20.5), (-.75, 20.35), (.75, 20.35))], .12, 0, .08, ferme=True)
    [s.copie("console", (X(x), 0, 22.95), 0, (.3, .5, .7)) for x in (.35, 4.1, 8.3, 12.6, 13.3, 14., 14.7, 15.4, 19.4, 23.5, 27.5)]; [s.balcon(X(x) - w, X(x) + w, 23.72, .75, 1., 0) for x, w in zip(AX, (1., 1., 1., 1.75, 1., 1., 1.))]; s.poutre((X(15.65), -.12, 16.), (X(15.65), -.12, 31.2), .13, lin((150, 140, 124)), "orne", cotes=5); s.fin()
    # pan coupé : l'entrée de la rue Santeuil, sous deux baies géminées
    a, b = np.array([545.55, 881.35]), np.array([543.05, 877.25]); d = b - a; L = np.hypot(*d) / 2; s.face(*(a + b) / 2, math.atan2(-d[0], d[1])); K = arche(s, 0, 1.42, 15.2, 20.6, 22.02, 20.0); H = [s.baie("po_geminee", e * .92, 24.) for e in (1, -1)] + [s.baie("po_attique", 0, 28.35)]; G.mur_porte(s, -L, L, 14.6, 31.35, K, EN * 1.02, trous=H); corniche(s, -L, L, 23.7, .8, .7); s.bandeau(-L, L, 27.95, .22, .4); corniche(s, -L, L, 31.5, .45, .5); [s.boite((e * (L - .36), -.08, 14.8), (.7, .18, 8.), PI, "bossage", dessous=False) for e in (1, -1)]; [s.copie("console", (x, 0, 22.85), 0, (.34, .7, .8)) for x in (-2., -1.5, 0, 1.5, 2.)]; s.balcon(-L - .1, L + .1, 23.72, .95, 1.05, 0); s.fin()
    # rue du Puits-d'Argent : maison d'angle, maison crème, maison à l'arche, maison basse
    def nord(x0, x1): a, b = (np.array([x, 881.45 - (x - 545.5) * .0953]) for x in (x1, x0)); d = b - a; L = np.hypot(*d) / 2; s.face(*(a + b) / 2, math.atan2(-d[0], d[1])); return L, lambda x: (x1 + x0) / 2 - x
    L, X = nord(545.5, 569.6); AX = (566.2, 561.6, 557., 553.2, 548.4); H = [s.baie("po_haute", X(x), 24.15) for x in AX] + [s.baie("po_attique", X(x), 28.35) for x in AX] + [s.baie("po_porte", X(550.7), 14.6, 0, .8, .95)]; s.mur(rect(-L, L, 12.4, 31.35), H, EN * 1.02, "tuffeau"); corniche(s, -L, L, 23.7, .55, .7); s.bandeau(-L, L, 27.95, .22, .4); corniche(s, -L, L, 31.5, .45, .5)
    for x, zz in ((566.2, 13.1), (561.6, 13.5), (557., 13.9)):
        devanture(s, X(x) - 1.75, X(x) + 1.75, zz, 17.3, 1); s.boite((X(x), -.03, 17.4), (3.2, .1, 5.4), BORD, "bois"); s.cadre(X(x) - 1.6, X(x) + 1.6, 17.4, 20.3, .14, -.08, .06, BORD * .8, "bois"); s.boite((X(x), -.1, 20.3), (3.2, .12, .3), BORD * .8, "bois"); [s.mur(rect(X(x) + e * .75 - .6, X(x) + e * .75 + .6, 17.7, 20.), (), BORD * .62, "bois", -.1) for e in (1, -1)]; s.mur(rect(X(x) - .6, X(x) + .6, 20.7, 22.6), (), BLEU, "verre", -.1); s.boite((X(x), -.11, 20.7), (.08, .05, 1.9), BOIS, "bois"); s.boite((X(x), -.11, 21.9), (1.2, .05, .07), BOIS, "bois"); s.grille(X(x) - .75, X(x) + .75, 20.65, 21.5, -.2)
    bow(s, X(549.8), X(546.6), 20.3, 22.9); devanture(s, X(549.8), X(546.6), 14.4, 19.8, 1); [s.copie("console", (X(x), 0, 22.95), 0, (.3, .5, .7)) for x in (569., 563.9, 559.3, 554.8, 552., 546.2)]; [s.balcon(X(x) - 1., X(x) + 1., 23.72, .7, 1., 0) for x in AX]; s.fin()
    L, X = nord(569.6, 583.); AX = (571.35, 574.7, 578.05, 581.4); H = [s.baie("po_moyenne", X(x), 16.35) for x in AX] + [s.baie("po_moyenne", X(x), 19.95, 0, 1, .95) for x in AX] + [s.baie("po_balcon", X(x), 23.45) for x in AX]; s.mur(rect(-L, L, 11., 27.2), H, lin((238, 216, 190)), "tuffeau"); [devanture(s, X(b), X(a), 12.1, 15.75, 2) for a, b in ((569.8, 576.2), (576.2, 582.8))]; s.bandeau(-L, L, 22.95, .2, .35); corniche(s, -L, L, 27.4, .5, .55); s.poutre((X(569.75), -.1, 12.), (X(569.75), -.1, 27.), .13, ZINC * .6, "orne", cotes=5); s.fin()
    L, X = nord(583., 598.5); AX = (585.9, 591.7, 596.4); K = arche(s, X(591.7), 1.62, 10.6, 16.9, 18.52, 16.35); H = [s.baie("po_moyenne", X(x), 16.35, 0, 1.1, 1.) for x in AX[::2]] + [s.baie("po_moyenne", X(x), 20.05, 0, 1, .95) for x in AX] + [s.baie("po_balcon", X(x), 23.55) for x in AX]; x = X(591.7); G.mur_porte(s, -L, L, 9.4, 27.2, K, EN * 1.05, trous=H)
    [devanture(s, X(b), X(a), 10.9, 15.75, 2) for a, b in ((583.3, 588.9), (594.5, 598.3))]; corniche(s, x - 2.7, x + 2.7, 19.7, .55, .5, 1.); modillons(s, x - 2.5, x + 2.5, 19.2, .42, .16, .42, .22); [s.boite((x + e * 2.35, -.06, 10.4), (.75, .16, 16.8), PI, "tuffeau", dessous=False) for e in (1, -1)]; s.bandeau(-L, L, 23.05, .22, .35); corniche(s, -L, L, 27.4, .5, .55); s.poutre((X(583.1), -.1, 12.), (X(583.1), -.1, 27.), .13, ZINC * .6, "orne", cotes=5); s.fin()
    a, b = np.array([608.05, 873.75]), np.array([598.5, 875.35]); d = b - a; L = np.hypot(*d) / 2; s.face(*(a + b) / 2, math.atan2(-d[0], d[1])); H = [s.baie("po_moyenne", x, z) for x in (-2.4, 2.4) for z in (14.2, 18.)]; s.mur(rect(-L, L, 8.6, 22.6), H + [s.baie("po_porte", 0, 9.9)], EN * .97, "tuffeau"); s.bandeau(-L, L, 13.2, .18, .3); corniche(s, -L, L, 22.75, .4, .5); s.fin()
    # rue de la Fosse : grande arche au lettrage doré, balcon filant, boutiques crème et bordeaux
    a, b = np.array([634.15, 822.7]), np.array([638.45, 838.15]); d = b - a; L = np.hypot(*d) / 2; s.face(*(a + b) / 2, math.atan2(-d[0], d[1])); xa = 6.55 - L; AX = [x - L for x in (1.05, 3.45, 6.55, 11., 14.5)]; K = arche(s, xa, 1.98, 6.4, 13.3, 15.28, 12.75); H = [s.baie("po_moyenne", x, 11.95, 0, 1.05, 1.12) for x in AX if x != xa] + [s.baie("po_oeil" if x == xa else "po_haute", x, 16.7) for x in AX] + [s.baie("po_attique", x, 20.45, 0, 1.05, 1.) for x in AX]; G.mur_porte(s, -L, L, 6.4, 22.7, K, EN * 1.02, trous=H)
    devanture(s, -L + .1, xa - 2.25, 6.9, 11.6, 2); devanture(s, xa + 2.25, L - .1, 6.9, 11.6, 4); corniche(s, -L, L, 16.25, .5, .6); s.bandeau(-L, L, 20.1, .2, .35); corniche(s, -L, L, 22.85, .5, .6); [s.balcon(x - .85, x + .85, 11.9, .45, .95) for x in AX if x != xa]; s.balcon(-L + .3, xa + 2.6, 16.3, .7, .95); [s.balcon(x - 1., x + 1., 16.3, .6, .95) for x in AX[3:]]; [s.copie("console", (x, 0, 15.45), 0, (.28, .5, .65)) for x in (-L + .5, -L + 2.2, -L + 4., xa - 1.9, xa + 1.9, AX[3] - .8, AX[3] + .8, AX[4] - .8, AX[4] + .8)]; s.boite((xa, -.1, 18.75), (2.4, .2, .9), PI_S, "orne", evase=(.7, .8)); s.fin()
    # l'intérieur des galeries, tel qu'on l'aperçoit des entrées : sols mesurés au LiDAR à travers les verrières (7,3 m, 11,4 m, 15,5 m)
    k0, v0 = len(s.F), len(s.V)
    for (a, b, w, h), zf, zs, n, m in zip(GAL, (7.3, 7.28, None, 15.5, 15.48, 11.38), (11.2, 11.4, 0, 19.4, 19.4, 15.), (3, 11, 0, 3, 7, 5), (2, 0, 0, 2, 0, 1)):
        if zf: s.dans((*a, 0), math.atan2(b[1] - a[1], b[0] - a[0])); couloir(s, math.dist(a, b), w, zf, zs, h, n, m); s.fin()
    s.C[v0:] = (np.array(s.C[v0:]) * .5).tolist(); s.gardes = set(range(k0, len(s.F)));      # la pénombre des galeries
    s.fin(); return s


MODELES.update({k: fenetre for k in FEN if k.startswith("po_")}); OPAQUES.update({k: 1 for k in FEN})


# ---- sortie
FAIRE = dict(bretagne=bretagne, graslin=graslin, musee=musee, pommeraye=pommeraye)
BAT = "BATIMENT0000000302"
FICHE = {
    "tour_bretagne": dict(masque=[BAT + "931842", BAT + "931843"], source="Position, hauteurs, plan du fût, attique, édicules techniques, terrasse et rampes : LiDAR HD 2024. Trame des façades, claustras, bandeau de béton et teintes : photos de rue Panoramax (Etalab 2.0) et photo aérienne IGN. Supposé, non mesuré : nombre de raidisseurs par façade ; façades sous la terrasse au sud-ouest et côté parc au nord-est ; volume blanc du socle et côté de la place cachés sur les photos ; répartition des stores ; diamètre et hauteur des mâts."),
    "theatre_graslin": dict(masque=[BAT + "927580"], source="Position, toits, corniches, péristyle et hauteur des murs : LiDAR HD 2024. Façade, colonnes, statues de l'attique et teintes : photos de rue Panoramax (Etalab 2.0) et photo aérienne IGN. Supposé, non mesuré : fenêtres et portes du rez-de-chaussée sur les côtés et à l'arrière, d'après les parties vues ; statues et feuilles des chapiteaux, évoquées par un même modèle simplifié ; vitrage du comble de scène ; fond du péristyle."),
    "musee_arts": dict(masque=["BATIMENT0000000303963017"], source="Position, toits, verrières, balustrades et hauteur des murs : LiDAR HD 2024. Façade d'honneur, ordres, niches, perron et teintes : photos de rue Panoramax (Etalab 2.0) et photo aérienne IGN. Supposé, non mesuré : façade arrière et étage des côtés, d'après les parties vues ; statues, chapiteaux et frontons, évoqués ; découpe exacte des vitrages ; vitrines du perron et affiches, sans texte."),
    "passage_pommeraye": dict(masque=[BAT + k for k in ("930446", "930452", "930458", "930459")], source="Tout l'îlot du passage : versants, verrières, souches et sols des galeries (vus à travers le verre) au LiDAR HD 2024. Entrées des rues Santeuil, de la Fosse et du Puits-d'Argent, devantures et teintes : photos de rue Panoramax (Etalab 2.0) et photo aérienne IGN. Supposé, non mesuré : façades sur cours, laissées nues ; intérieur des galeries, évoqué pour ce qu'on aperçoit des entrées (ni escalier, ni vraies statues) ; place exacte des fenêtres, à 30 cm près environ ; façade basse à l'est de la rue du Puits-d'Argent ; enseignes des boutiques, laissées sans nom."),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); mats = G.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f().elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_centre.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/centre_essai.glb"
    if os.environ.get("CENTRE_BLEND"):                               # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["CENTRE_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_centre.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
