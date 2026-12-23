"""La cathédrale Saint-Pierre-et-Saint-Paul, la basilique Saint-Nicolas et l'église Sainte-Croix, modelées d'après le LiDAR (cotes), la photo aérienne et les photos de rue (forme, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_eglises.py -- [cathedrale|nicolas|croix...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_eglises.glb, repère « île », Y vers le haut, et emblemes_eglises.json (place, sources, bâtiments remplacés).
Chaque église a son repère : u de la façade vers le chevet, v vers la gauche, z l'altitude. Un mur se dessine de face : x vers la droite, z en haut, y vers l'intérieur. Ce qui se répète (baies, pinacles, statues, niches) est un modèle copié (EXT_mesh_gpu_instancing).
Les facettes que personne ne peut voir sont retirées avant l'export (elague). Avec un nom en argument, seule cette église est faite, dans $TMPDIR/eglises_essai.glb ; « tout » les fait toutes au même endroit."""
import json, math, os, struct, sys, tempfile, time
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_ponts as B
E, lin, D = B.E, B.lin, B.D
pi, cos, sin, rad = math.pi, math.cos, math.sin, math.radians
MATS = dict(tuffeau=(.95, 0), orne=(.95, 0), moellon=(.96, 0), ardoise=(.82, 0), plomb=(.8, 0), vitrail=(.72, 0), bois=(.85, 0), cuivre=(.8, 0), garde_quadri=(.95, 0), garde_arcs=(.95, 0)); PERIODE = dict(tuffeau=4.8, moellon=3.2, ardoise=3.2, vitrail=2.4)
T, T_SALE, T_GRIS, GRANIT = lin((236, 222, 197)), lin((208, 195, 172)), lin((172, 164, 149)), lin((150, 139, 121)); ARDOISE, PLOMB, VERRE, NOIR = lin((88, 93, 101)), lin((128, 133, 136)), lin((255, 255, 255)), lin((38, 36, 36)); ROUGE, BRUN, CUIVRE, CUIVRE_V = lin((122, 64, 56)), lin((92, 62, 44)), lin((86, 78, 64)), lin((98, 122, 108))


# ---- textures : appareil de tuffeau, moellons, ardoises, vitrail, et les garde-corps découpés
def images():
    g = np.random.default_rng(7); R = tempfile.mkdtemp(); o = {}
    def b(N, py, px):                                                # bruit périodique
        a = g.random((py, px)); y, x = np.arange(N) * py / N, np.arange(N) * px / N; i, j = y.astype(int), x.astype(int); f, e = (y - i)[:, None], (x - j)[None]; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); k, l = (i + 1) % py, (j + 1) % px; return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, l] * (1 - f) * e + a[k][:, j] * f * (1 - e) + a[k][:, l] * f * e
    def garde(nom, c, q=82, ext="jpg"):
        N = c.shape[0]; a = np.ones((N, N, 4), "f4"); a[..., :c.shape[2]] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + nom, N, N, alpha=c.shape[2] == 4); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG" if ext == "jpg" else "PNG"; f = f"{R}/{nom}.{ext}"; im.save(filepath=f, quality=q); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_" + nom; o[nom] = im
    def blocs(N, rangs, lmin, lmax, per, joint, dj, ecart):          # assises à joints croisés, un ton par pierre
        c = np.ones((N, N, 3)); H = N // rangs
        for r in range(rangs):
            x = int(g.uniform(0, N)); fin = x + N; y0, y1 = r * N // rangs, (r + 1) * N // rangs
            while x < fin:
                l = int(g.uniform(lmin, lmax) * N / per); l = fin - x if fin - x - l < lmin * N / per * .7 else l; w = np.arange(x, x + l) % N; t = 1 + g.normal(0, ecart); c[y0:y1, w] = t * np.array([1, 1 + g.normal(0, ecart * .22), 1 + g.normal(0, ecart * .5)]); c[y0:y1, w[:joint]] *= dj; c[y0:y0 + joint, w] *= dj; x += l
        return c
    N = 1024; c = blocs(N, 15, .45, .95, 4.8, 3, .87, .036); cou = .5 * b(N, 3, 60) + .3 * b(N, 5, 130) + .2 * b(N, 9, 240); tac = .5 * b(N, 5, 5) + .3 * b(N, 13, 13) + .2 * b(N, 31, 31); s = np.clip((cou - .5) / .3, 0, 1); c = c * (.93 - .15 * s - .07 * np.clip((tac - .5) / .3, 0, 1) + .06 * b(N, 200, 200) - .05 * b(N, 90, 90))[..., None] * (1 - s[..., None] * np.array([0, .015, .035])); garde("tuffeau", c, 78)
    N = 512; c = blocs(N, 19, .14, .42, 3.2, 3, .72, .13) * (.80 + .20 * b(N, 90, 90) - .12 * b(N, 7, 7))[..., None]; garde("moellon", c, 78)
    c = np.ones((N, N, 3)); n = 28
    for r in range(n):                                               # ardoises : 11 cm de pureau, 20 cm de large, l'ombre au bas de chaque rang
        y0, y1 = r * N // n, (r + 1) * N // n; d = (r % 2) * N // 32
        for k in range(16): w = (np.arange(k * N // 16, (k + 1) * N // 16) + d) % N; c[y0:y1, w] = 1 + g.normal(0, .10); c[y0:y1, w[:1]] *= .7
        c[y1 - 2:y1] *= .62; c[y0:y0 + 1] *= 1.12
    garde("ardoise", c * (.84 + .16 * b(N, 40, 40) - .10 * b(N, 5, 5))[..., None], 80)
    y, x = np.mgrid[0:N, 0:N] / N * 2.4; c = np.ones((N, N, 3)) * np.array([.165, .172, .155]); p, q = (x + y) / .15, (x - y) / .15; i, j = np.floor(p).astype(int) % 16, np.floor(q).astype(int) % 16; ton = g.uniform(.55, 1.45, (16, 16)); hue = g.dirichlet((3, 3, 3), (16, 16)) * 3; c = c * ton[i, j][..., None] * (.72 + .28 * hue[i, j]); m = np.minimum(np.abs(p - np.round(p)), np.abs(q - np.round(q))) < .07; c[m] = .055; c[(np.abs((y / .8) % 1 - .5) > .475)] = .05; garde("vitrail", c ** .75, 78)      # losanges de plomb, barlotières
    N = 256; y, x = 1 - (np.arange(N)[:, None] + .5) / N, (np.arange(N)[None] + .5) / N; z = np.ones((N, N, 4)) * np.array([.86, .86, .86, 1]); k = np.minimum.reduce([np.hypot(x - .5 - .19 * u, y - .5 - .19 * w) for u, w in ((1, 0), (-1, 0), (0, 1), (0, -1))]); z[k < .165, 3] = 0; z[(np.hypot(x - .5, y - .5) < .13), 3] = 0
    for u in (0, 1):
        for w in (.12, .88): z[np.hypot((x - u) * 1.1, y - w) < .075, 3] = 0
    garde("garde_quadri", z, ext="png"); z = np.ones((N, N, 4)) * np.array([.86, .86, .86, 1]); X = (x * 2) % 1 - .5; z[(np.abs(X) < .33) & (y > .06) & (y < np.where(np.abs(X) < .33, .60 + .30 * np.sqrt(np.clip(1 - (np.abs(X) / .33) ** 1.5, 0, 1)), 0)) & (np.hypot(np.abs(X) - .33, y - .66) > .09), 3] = 0; garde("garde_arcs", z, ext="png"); return o


def matieres():
    im, o = images(), {}
    for n, (r, m) in MATS.items():
        q = bpy.data.materials.new(n); q.use_nodes = True; nt = q.node_tree; p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m; v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; o[n] = q
        if n not in im: nt.links.new(v.outputs["Color"], p.inputs["Base Color"]); continue
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = im[n]; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1; co = [x for x in mx.inputs if x.type == "RGBA"]; nt.links.new(t.outputs["Color"], co[0]); nt.links.new(v.outputs["Color"], co[1]); nt.links.new(next(x for x in mx.outputs if x.type == "RGBA"), p.inputs["Base Color"])
        if n.startswith("garde_"): nt.links.new(t.outputs["Alpha"], p.inputs["Alpha"])
    return o


# ---- tracés
def arc(a, sp, t, d=0., n=6):                                        # arc brisé (ou plein cintre, ou surbaissé) de droite à gauche ; d : l'écart d'un cordon parallèle
    r = t - sp
    if r < a * .98: R = (a * a + r * r) / (2 * r); f = math.asin(a / R); return [((R + d) * sin(q), t - R + (R + d) * cos(q)) for q in np.linspace(f, -f, 2 * n + 1)]
    R = (a * a + r * r) / (2 * a); c = R - a; f = math.acos(min(1, c / (R + d))); K = [(-c + (R + d) * cos(q), sp + (R + d) * sin(q)) for q in np.linspace(0, f, n + 1)]; return K + [(-x, z) for x, z in K[-2::-1]]


def contour(a, z0, sp, t, d=0., n=6): return [(a + d, z0)] + arc(a, sp, t, d, n) + [(-a - d, z0)]


def decale(P, d):                                                    # polygone parallèle, à d vers l'extérieur (sens direct)
    P = np.asarray(P, float)[:, :2]; a = np.roll(P, 1, 0); b = np.roll(P, -1, 0); e = (P - a) / (np.linalg.norm(P - a, axis=1)[:, None] + 1e-9); f = (b - P) / (np.linalg.norm(b - P, axis=1)[:, None] + 1e-9); n1 = np.c_[e[:, 1], -e[:, 0]]; n2 = np.c_[f[:, 1], -f[:, 0]]; m = n1 + n2; k = (m * m).sum(1)[:, None] / 2; return P + m / np.maximum(k, .35) * d


rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
poly = lambda cx, cy, r, n, a0=0.: [(cx + r * cos(a0 + 2 * pi * k / n), cy + r * sin(a0 + 2 * pi * k / n)) for k in range(n)]
COPIES, MODELES = {}, {}                                              # (église, modèle) → matrices des copies ; modèle → fonction qui le dessine


class Eglise(E.Objet):
    barre = B.Pont.barre

    def __init__(s, nom, x=0., y=0., az=0., sol=None): super().__init__(nom, (x, y, 0.), rad(az), 0.); s.U = []; s.K = []; s.sol = sol or (lambda u, v: 0.)

    def miroir(s, c=0.): m = np.eye(4); m[1, 1] = -1; m[1, 3] = c; s.p.append(s.p[-1] @ m)       # v → c − v

    def faces(s, V, F, c, m="tuffeau", rond=False, uv=None, tout=False):   # tout : un seul pan, gardé ou retiré en entier
        s.K += [(len(s.F), 0 if tout else k) for k in range(len(F))]
        if np.linalg.det(s.p[-1][:3, :3]) < 0: F = [tuple(f)[::-1] for f in F]
        n0 = len(s.V); super().faces(V, F, c, m, rond); n = len(s.V) - n0; s.U += (np.full((n, 2), np.nan) if uv is None else np.asarray(uv, float) if rond else np.concatenate([np.asarray(uv, float)[list(f)] for f in F])).tolist()

    def face(s, u, v, vers, z=0.): s.dans((u, v, z), {"o": -pi / 2, "s": 0, "e": pi / 2, "n": pi}[vers] if isinstance(vers, str) else vers + pi / 2)     # repère d'un mur vu de face ; vers : o, s, e, n (repère de l'église) ou l'angle de sa normale

    def copie(s, nom, p=(0, 0, 0), rz=0., t=(1, 1, 1)):
        s.dans(p, rz); M = s.p[-1] @ np.diag([*t, 1.]); s.fin(); M[:, 0] *= -1 if np.linalg.det(M[:3, :3]) < 0 else 1; G = np.eye(4); c, i = cos(s.az), sin(s.az); G[:2, :2] = [[c, -i], [i, c]]; G[:3, 3] = s.o; COPIES.setdefault((s.nom, nom), []).append(G @ M)

    # -- murs, percements
    def mur(s, P, trous=(), col=T, m="tuffeau", y=0.):               # plan percé, P et trous en (x, z)
        L = [list(P)] + [list(t) for t in trous]; V = [q for l in L for q in l]; F = []
        for t in tessellate_polygon([[Vector((x, z, 0)) for x, z in l] for l in L]): a, b, c = (np.array(V[i]) for i in t); F.append(tuple(t) if np.cross(b - a, c - a) > 0 else tuple(t)[::-1])
        s.faces([(x, y, z) for x, z in V], F, col, m, True, tout=True)

    def ruban(s, K1, y1, K2, y2, col=T, m="tuffeau"): n = len(K1); s.faces([(x, y1, z) for x, z in K1] + [(x, y2, z) for x, z in K2], [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], col, m, True)

    def nervure(s, K, l, y, h, col=T_SALE, ferme=False, m="orne", plat=False):   # moulure en dos d'âne le long d'un tracé ; plat : un simple ruban, pour ce qui n'est vu que de loin
        K = np.asarray(K, float); n = len(K); d = np.roll(K, -1, 0) - np.roll(K, 1, 0) if ferme else np.gradient(K, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; q = np.c_[-d[:, 1], d[:, 0]] * l / 2
        if plat: s.faces([(x, y - h * .7, z) for x, z in np.r_[K + q, K - q]], [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n if ferme else n - 1)], col, m, True); return
        for e in (1, -1): V = [(x, y, z) for x, z in K + e * q] + [(x, y - h, z) for x, z in K]; s.faces(V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n if ferme else n - 1)], col, m, True)

    def etages(s, L, col=T, m="tuffeau", bouts=(False, False)):      # volume monté d'un plan au suivant : [(z, plan)…], même nombre de sommets, arêtes vives
        s.anneaux([[(*p[:2], z) for p in P] for z, P in L], col, m, True, bouts, False)

    def larmier(s, P, z, d=.16, h=.3, col=T_SALE, m="orne", fin=False): s.etages([(z - h, P)] + ([(z - h * .45, decale(P, d)), (z, decale(P, d))] if fin else [(z - .04, decale(P, d))]) + [(z + d * .9, P)], col, m)

    def bandeau(s, x0, x1, z, d=.18, h=.35, y=0., col=T_SALE): R = ((0, -h), (d, -h * .45), (d, 0), (0, d * .7)); [s.faces([(x0, y - p, z + a), (x1, y - p, z + a), (x1, y - q, z + b), (x0, y - q, z + b)], [(0, 1, 2, 3)], col, "orne") for (p, a), (q, b) in zip(R, R[1:])]

    def garde_corps(s, P, z, h=1.1, motif="quadri", ferme=False, ep=.16, col=T_SALE, pas=None):   # balustrade ajourée : deux faces découpées, socle, main courante
        P = [np.array(p[:2], float) for p in P]; pas = pas or h
        for a, b in zip(P, P[1:] + (P[:1] if ferme else [])):
            L = np.linalg.norm(b - a); e = (b - a) / L; q = np.array([e[1], -e[0]]) * ep / 2; n = max(1, round(L / pas))
            for k in (1, -1): s.faces([(*(a + k * q), z + .1), (*(b + k * q), z + .1), (*(b + k * q), z + h - .12), (*(a + k * q), z + h - .12)], [(0, 1, 2, 3)], col, "garde_" + motif, True, [(0, 0), (n, 0), (n, 1), (0, 1)])
            w = q * 1.7; R = lambda z0, z1: s.faces([(*(p + k * w), y) for p in (a, b) for k, y in ((1, z0), (1, z1), (-1, z1), (-1, z0))], [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)][:3 if z0 < z + .05 else 4], col, "orne"); R(z + h - .14, z + h); R(z, z + .12)

    def baie(s, nom, x=0., z=0., y=0., sx=1., sz=1.):                # pose une copie de la baie et rend le contour à percer
        s.copie(nom, (x, y, z), 0, (sx, 1, sz)); a, sp, t, e = BAIES[nom][:4]; return [(x + p * sx, z + q * sz) for p, q in contour(a, 0, sp, t, e)]

    def pinacle(s, x, y, z, h, l, rz=0.): s.copie("pinacle", (x, y, z), rz, (l, l, h))

    def pan(s, V, col=ARDOISE, m="ardoise"): s.faces(V, [tuple(range(len(V)))], col, m)

    def arcboutant(s, r0, z0, r1, z1, ep=.7, h0=2.4, h1=.9, fl=.0, col=T_SALE):       # dans le plan (x, z) du repère courant : dessus droit de (r0, z0) à (r1, z1), dessous en arc
        t = np.array([0, .3, .65, 1.]); X = r0 + (r1 - r0) * t; H = z0 + (z1 - z0) * t; k = h1 + (h0 - h1) * (1 - t) ** 2 * .9 + fl; k[-1] += h1 * .7; Z = H - k; n = 4
        for e in (1, -1): s.faces([(x, e * ep / 2, z) for x, z in zip(X, H)] + [(x, e * ep / 2, z) for x, z in zip(X, Z)], [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], col, "tuffeau", True)
        s.faces([(x, e * ep / 2, z) for x, z in zip(X, Z) for e in (1, -1)], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n - 1)], col * .7, "orne", True); w = ep / 2 + .1; d = .22
        s.faces([(r0, w, z0 - d), (r1, w, z1 - d), (r1, w, z1), (r0, w, z0), (r0, 0, z0 + .18), (r1, 0, z1 + .18), (r0, -w, z0), (r1, -w, z1), (r0, -w, z0 - d), (r1, -w, z1 - d)], [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 7, 6), (6, 7, 9, 8)], col, "orne")

    # -- maillage
    def elague(s):                                                   # retire les facettes que personne ne peut voir : prises dans un mur, sous un toit, derrière un autre volume
        V = np.array(s.V); W, F = [V], [tuple(f) for f in s.F]; n = len(V); c, i = cos(s.az), sin(s.az); G = np.eye(4); G[:2, :2] = [[c, -i], [i, c]]; G[:3, 3] = s.o; G = np.linalg.inv(G)
        for (e, nom), M in COPIES.items():                           # les copies cachent aussi : une baie ferme son percement
            if e == s.nom and nom in BAIES: o = MODELES[nom](nom); P = np.c_[np.array(o.V), np.ones(len(o.V))]; [(W.append((P @ (G @ m).T)[:, :3]), F.extend(tuple(j + n + k * len(P) for j in f) for f in o.F)) for k, m in enumerate(M)]; n += len(P) * len(M)
        arbre = BVHTree.FromPolygons(np.concatenate(W).tolist(), F); k = np.arange(160) + .5; z = 1 - 1.45 * k / 160; a = k * pi * (1 + 5 ** .5); D = [Vector(d) for d in np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z][np.random.default_rng(1).permutation(160)]]; bas = V[:, 2].min() + 1.5
        def libre(p, d):                                             # le rayon sort-il ? vers le bas, il doit toucher le sol en un lieu à ciel ouvert
            if arbre.ray_cast(p, d)[0] is not None: return False
            if d.z > -.02: return True
            q = p + d * ((bas - p.z) / d.z); return p.z > bas and all(arbre.ray_cast(Vector((q.x, q.y, bas)), h)[0] is None for h in (Vector((0, 0, 1)), Vector((.5, 0, .87)), Vector((-.5, 0, .87)))[:1])
        def vue(f):
            P = V[list(f)]; m = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(m); m = Vector(m / l) if l > 1e-9 else Vector((0, 0, 1)); g = max(2, min(12, int(np.ptp(P, 0).max() / .5) + 2)); Q = []
            for j in range(1, len(P) - 1): Q += [Vector(P[0] * (1 - u - v) + P[j] * u + P[j + 1] * v) for u in (np.arange(g) + .15) / (g - .7) for v in (np.arange(g) + .15) / (g - .7) if u + v < .98]
            Q += [Vector(p + (P.mean(0) - p) * .04) for p in P]
            return any(libre(q + (m if d.dot(m) > 0 else -m) * .012, d) for d in D for q in Q)
        vus = {}
        for f, k in zip(s.F, s.K): vus[k] = vus.get(k) or vue(f)
        g = [vus[k] for k in s.K]; s.F, s.M, s.L = ([x for x, k in zip(l, g) if k] for l in (s.F, s.M, s.L)); u = sorted({i for f in s.F for i in f}); j = dict(zip(u, range(len(u)))); s.V, s.C, s.U = ([l[i] for i in u] for l in (s.V, s.C, s.U)); s.F = [tuple(j[i] for i in f) for f in s.F]; return s

    def pose(s, mats):
        q = np.round(np.array(s.V), 4).tolist(); L = []                # les quadrilatères refermés en pointe deviennent des triangles
        for f in s.F: g = [i for j, i in enumerate(f) if q[i] != q[f[j - 1]]]; L.append(tuple(g) if len({tuple(q[i]) for i in g}) > 2 else None)
        g = [f is not None for f in L]; s.M, s.L = ([x for x, k in zip(l, g) if k] for l in (s.M, s.L)); u = sorted({i for f in L if f for i in f}); j = dict(zip(u, range(len(u)))); s.V, s.C, s.U = ([l[i] for i in u] for l in (s.V, s.C, s.U)); s.F = [tuple(j[i] for i in f) for f in L if f]
        V, C, U = np.array(s.V), np.array(s.C), np.array(s.U); me = bpy.data.meshes.new(s.nom); me.from_pydata(s.V, [], s.F); noms = [m for m in mats if m in set(s.M)]; mi = np.array([noms.index(m) for m in s.M]); lt = np.array([len(f) for f in s.F]); pf = np.repeat(np.arange(len(lt)), lt); vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        nn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("normal", nn); nn = nn.reshape(-1, 3); hz = np.zeros(len(V)); np.add.at(hz, vi, nn[pf][:, 2]); hz /= np.maximum(np.bincount(vi, minlength=len(V)), 1); pierre = np.zeros(len(V), bool); pierre[vi] = np.isin(mi, [k for k, m in enumerate(noms) if m in ("tuffeau", "orne", "moellon")])[pf]
        g1, g2 = E.grain(V, 4.), E.grain(V * [1, 1, .25], 1.2, 1); k = 1 - .13 * g1 - .13 * g2; k = np.where(pierre, k * (1 - .34 * np.clip(hz, 0, 1)) * (1 - .30 * np.clip(-hz, 0, 1)), k); C = C * k[:, None]; g = np.where(pierre, np.clip(hz, 0, 1) * .5 + .28 * np.clip(g1 - .45, 0, 1), 0)[:, None]; C = C * (1 - g) + C.mean(1)[:, None] * g * np.array([.98, 1., .97])      # les dessus noircissent, les coulures grisent
        for m in noms: me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", s.L); c = np.ones((len(V), 4), "f4"); c[:, :3] = np.clip(C, 0, 1); me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; me.update(); me.uv_layers.new(name="UVMap")
        h = np.hypot(nn[:, 0], nn[:, 1])[:, None]; t = np.where(h > .2, np.c_[-nn[:, 1], nn[:, 0], 0 * h] / np.maximum(h, 1e-6), [1., 0, 0]); w = np.cross(nn, t); w = np.where(h > .2, w, [0, 1., 0]); p = V[vi]; per = np.array([PERIODE.get(m, 4.) for m in noms])[mi][pf][:, None]; uv = np.stack([(p * t[pf]).sum(1), (p * w[pf]).sum(1)], 1) / per       # texture dans le plan de chaque face, assises horizontales
        uv = np.where(np.isnan(U[vi]), uv, U[vi]); uv[np.isin(mi, [k for k, m in enumerate(noms) if m not in PERIODE and not m.startswith("garde_")])[pf]] = 0; me.uv_layers[0].data.foreach_set("uv", uv.astype("f4").ravel()); o = bpy.data.objects.new(s.nom, me); o.location = s.o; o.rotation_euler = (0, 0, s.az); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); return len(me.loop_triangles)


# ---- les modèles copiés
# baies : demi-largeur, naissance, sommet, ébrasement, profondeur, lancettes, dessin du tympan, cordon ; hauteurs comptées de l'appui
BAIES = dict(haute=(2.05, 9.2, 13., .42, .7, 4, "flamme", 0), basse=(1.95, 8.6, 12.1, .45, .8, 4, "flamme", 1), chapelle=(1.35, 9.0, 12.0, .35, .7, 3, "flamme", 0), choeur=(1.7, 10., 13.3, .35, .7, 3, "flamme", 0), transept=(3.7, 7.2, 12.4, .55, 1., 6, "flamme", 1), verriere=(3.9, 6.6, 12., .55, 1.2, 6, "flamme", 0), tour=(.62, 2.9, 4.2, .28, .45, 2, "oeil", 0), beffroi=(1.35, 6.0, 8.3, .62, .9, 2, "abat", 0),
             lancette=(.62, 4.6, 5.7, .22, .4, 1, "", 1), petite=(.42, 1.3, 1.75, .16, .3, 1, "", 1), claire=(.95, 4.4, 5.9, .28, .5, 2, "oeil", 1), abside=(1.0, 6.4, 8.0, .28, .5, 1, "", 1), louvre=(.55, 6.6, 7.6, .28, .5, 1, "abat", 0), haute_lancette=(.72, 8.4, 9.9, .35, .55, 1, "abat", 0), louvre_c=(.95, 3.3, 4.25, .25, .45, 1, "abat", 0), cintre=(1.05, 3.6, 4.65, .28, .5, 1, "", 0), plein=(1.15, 4.0, 5.15, .22, .5, 1, "", 0))


LOIN = ("haute", "beffroi", "claire", "choeur")


def fenetre(nom):
    a, sp, t, e, p, k, dessin, cordon = BAIES[nom]; s = Eglise(nom); g = a > 3; loin = nom in LOIN; n = 7 if g else 4 if a > .7 else 3; K = lambda d: contour(a, 0, sp, t, d, n); R = [(e, 0), (e * .72, .04), (e * .62, p * .42), (e * .3, p * .5), (0, p)] if g else [(e, 0), (e * .55, p * .3), (0, p)] if a > .7 and not loin else [(e, 0), (0, p)]
    for (d, y), (f, w) in zip(R, R[1:]): s.ruban(K(d), y, K(f), w, T_SALE if y else T, "orne")
    s.faces([(a + e, 0, 0), (-a - e, 0, 0), (-a, p, .3), (a, p, .3)], [(1, 0, 3, 2)], T_GRIS, "orne")
    if dessin == "abat":                                             # abat-sons d'ardoise
        s.mur(K(0), (), NOIR * .8, "orne", p + .35); pas = .62; w = lambda z: a if z < sp else max((x for x, y in arc(a, sp, t, 0, 12) if y >= z), default=.05)
        for z in np.arange(.5, t - .35, pas): b = w(z + .3); s.faces([(-b, p - .05, z), (b, p - .05, z), (b, p + .33, z + .5), (-b, p + .33, z + .5)], [(0, 1, 2, 3)], ARDOISE * 1.1, "orne")
    else: s.mur(K(0), (), VERRE, "vitrail", p)
    y, h = p - .02, .2 if a > .7 else .1; l = min(.2, a * .16)
    if g: s.nervure(K(-l * .4), l * .9, y, h)
    if k > 1:
        w = 2 * a / k; sl = sp - (.35 * w if dessin == "flamme" else 0) if k > 2 else sp - .25 * a; X = [-a + w * i for i in range(1, k)]
        for x in X: s.nervure([(x, 0), (x, sl)], l, y, h, plat=loin)
        for i in range(k): s.nervure([(-a + w * (i + .5) + x, z) for x, z in arc(w / 2 - .01, sl, sl + w * .72, 0, 2 if g else 1)], l * .8, y, h * .8, plat=not g)
        dedans = lambda x, z: min(math.hypot(x - q, z - r) for q, r in arc(a, sp, t, 0, 24)) if z < t and abs(x) < a else 0
        if dessin in ("oeil", "abat"): zc = sl + w * .72 + (t - sl - w * .72) * .30; r = min(w * .36, dedans(0, zc) * .85); s.nervure(poly(0, zc, r, 8, pi / 8), l * .8, y, h * .8, ferme=True, plat=loin)
        elif dessin == "flamme":                                     # soufflets et mouchettes, en quinconce jusqu'à la clef
            z = sl + w * .95; r = 0
            while z < t - .25:
                for i in range(k - 1 - r % 2 + (r % 2) * 2):
                    x = (i - (k - 2 + (r % 2)) / 2) * w; H = min(w * .85, dedans(x, z) * .98)
                    if abs(x) > a or H < w * .3: continue
                    L = min(w * .43, H * .62); q = .22 * w * np.sign(x) * (1 if r % 2 else -1); s.nervure([(x - q, z + H), (x + L, z), (x + q, z - H), (x - L, z)] if loin else [(x - q, z + H), (x + L * .8 - q * .3, z + H * .35), (x + L, z - H * .15), (x + q, z - H), (x - L, z - H * .15), (x - L * .8 - q * .3, z + H * .35)], l * .7, y, h * .75, ferme=True, plat=True)
                z += w * .82; r += 1
    if cordon: s.nervure(arc(a, sp, t, e + .12, n), .2, 0, .16, plat=a < .5); x, z = arc(a, sp, t, e + .12, n)[0]; [s.boite((q, -.1, z - .28), (.2, .24, .3), T_SALE, "orne", evase=(1.35, 1.35), dessous=False) for q in (x, -x) if a > .5]
    return s


def pinacle(_):                                                      # base 1 × 1, hauteur 1 : fût, quatre gâbles, flèche à crochets
    s = Eglise("pinacle"); c = T_SALE; f = .36; s.etages([(0, rect(-.42, .42, -.42, .42)), (f, rect(-.42, .42, -.42, .42))], c, "orne")
    for k in range(4): s.dans((0, 0, 0), k * pi / 2); s.faces([(-.5, -.5, f - .03), (.5, -.5, f - .03), (0, -.5, f + .17), (0, -.1, f + .17)], [(0, 1, 2), (0, 2, 3), (1, 3, 2)], np.array([c, c * .9, c * .9]), "orne"); s.fin()
    s.anneaux([[(r * x, r * y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.34, f), (.05, .95))], c * .94, "orne", rond=False)
    for t in (.2, .58):                      # crochets
        r, z = .34 - .29 * t, f + (.95 - f) * t; q = .13 - .05 * t
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): s.faces([(r * x, r * y, z - .012), ((r + q) * x, (r + q) * y, z + .012), (r * x * .9, r * y * .9, z + .035)], [(0, 1, 2)], c * .85, "orne")
    s.tour([(0, .9), (.11, .95), (0, 1.)], 4, c, "orne", rond=False); return s


def statue(_):                                                       # un personnage drapé de 1 m, sur sa console
    s = Eglise("statue"); c = T; c = T_SALE * .92; s.tour([(.05, -.14), (.17, 0), (.135, .42), (.155, .70), (.04, .82)], 5, c, "orne", ex=1.1, ey=.8); s.tour([(.03, .80), (.075, .88), (0, .99)], 4, c, "orne"); return s


def niche(_):                                                        # colonnettes, console, statue, dais en gâble : 1 m de large, 4 m de haut
    s = Eglise("niche"); c = T_SALE; [s.nervure([(x, 0), (x, 3.)], .16, 0, .16, c) for x in (-.46, .46)]; s.mur(rect(-.42, .42, .05, 2.9), (), T_GRIS * .8, "orne", -.005)
    s.dans((0, -.12, .85)); s.tour([(.06, -.25), (.23, 0), (.18, .62), (.205, 1.06), (.055, 1.26), (.1, 1.37), (0, 1.54)], 5, c * .95, "orne", a0=-pi, a1=0.); s.fin()
    s.anneaux([[(x * r, -.02 - (.36 * r if abs(x) < .4 else 0), z) for x in (-.5, -.27, .27, .5)] for r, z in ((.95, 2.55), (1.05, 2.8), (.03, 4.))], c, "orne", ferme=False, rond=False); s.faces([(-.3, -.42, 2.75), (.3, -.42, 2.75), (0, -.42, 3.3)], [(0, 1, 2)], c * 1.05, "orne"); return s


def gargouille(_): s = Eglise("gargouille"); s.etages([(0, rect(-.16, .16, -.16, .16)), (.9, rect(-.11, .11, -.20, .06)), (1.25, rect(-.13, .13, -.30, 0)), (1.5, rect(-.05, .05, -.22, -.12))], T_GRIS, "orne", (False, True)); V = np.array(s.V); s.V = np.c_[V[:, 0], -V[:, 2], V[:, 1] + .12 * V[:, 2]].tolist(); return s


def fleuron(_): s = Eglise("fleuron"); s.tour([(.06, 0), (.06, .32), (.27, .46), (.06, .6), (.14, .78), (0, 1.)], 4, T_SALE, "orne", rond=False); return s


MODELES.update({k: fenetre for k in BAIES}, pinacle=pinacle, statue=statue, niche=niche, gargouille=gargouille, fleuron=fleuron)


# ---- pièces communes
def sol(U, V, Z):                                                    # altitude du terrain, relevée au MNT à 50 cm sur une grille large ; les pieds des murs sont posés 50 cm dessous
    U, V, Z = np.array(U, float), np.array(V, float), np.array(Z, float)
    def f(u, v): i = int(np.clip(np.searchsorted(V, v) - 1, 0, len(V) - 2)); t = np.clip((v - V[i]) / (V[i + 1] - V[i]), 0, 1); return float(np.interp(u, U, Z[i]) * (1 - t) + np.interp(u, U, Z[i + 1]) * t)
    return f


def pied(s, *P): return min(s.sol(u, v) for u, v in P) - .5


def gable(s, b, z0, z1, y=0., ep=.3, col=T, fleur=1.2, trou=True, crochets=6, sous=None):      # gâble plein ou percé d'un trèfle, rampants à crochets, fleuron ; sous : l'arc qui le porte
    h = z1 - z0; r = min(b, h) * .30
    if sous: sous = [p for p in sous if abs(p[0]) < b * 1.02]; z0 = min(sous[0][1], sous[-1][1]); b = abs(sous[0][0]); zt = max(z for _, z in sous); h = z1 - z0; r = (z1 - zt) * .17
    P = (sous[::-1] if sous else [(-b, z0), (b, z0)]) + [(0, z1)]; zc = zt + r * 1.7 if sous else z0 + h * .34; s.mur(P, [poly(0, zc, r, 10)] if trou else (), col, "tuffeau", y - ep)
    if trou: s.mur(poly(0, zc, r, 10), (), T_GRIS * .55, "orne", y - ep + .16); s.nervure(poly(0, zc, r, 10), .14, y - ep, .08, ferme=True); [s.nervure(poly(r * .46 * cos(a), zc + r * .46 * sin(a), r * .42, 6), .1, y - ep + .1, .1, ferme=True) for a in (pi / 2, pi / 2 + 2 * pi / 3, pi / 2 - 2 * pi / 3)]
    if not sous: s.faces([(b, y, z0), (0, y, z1), (-b, y, z0)], [(0, 1, 2)], col * .9, "orne")
    for e in (1, -1):
        a, c = np.array([e * b, z0]), np.array([0, z1]); n = np.array([(z1 - z0) * e, b]); n = n / np.hypot(*n) * .16; Q = lambda p, k, yy: (p[0] + k * n[0], yy, p[1] + k * n[1])
        s.faces([Q(a, -1, y - ep - .12), Q(c, -1, y - ep - .12), Q(c, 1, y - ep - .12), Q(a, 1, y - ep - .12), Q(c, 1, y + .05), Q(a, 1, y + .05)], [(0, 1, 2, 3), (3, 2, 4, 5)], T_SALE, "orne")
        for k in range(crochets): p = a + (c - a) * (k + .6) / (crochets + .4); q = .2 * min(1, h / 5) + .06; s.faces([Q(p, 1, y - ep - .1), Q(p, 1, y), (p[0] + n[0] * q * 11, y - ep / 2 - .05, p[1] + n[1] * q * 11 + q * .5), (p[0] + (c - a)[0] * .05 + n[0], y - ep / 2, p[1] + (c - a)[1] * .05 + n[1])], [(0, 1, 2), (0, 2, 3), (1, 3, 2)], T_SALE * .92, "orne")
    if fleur: s.copie("fleuron", (0, y - ep / 2, z1 - .1), 0, (fleur * 1.1, fleur * 1.1, fleur * 1.5))


def portail(s, ai, sp, t, z0, zp, y1, de, rangs=4, porte=ROUGE, statues=True, vitre=True, figures=True, col=T):   # ébrasement à voussures, tympan, portes à trumeau ; rend le contour à percer dans le mur
    m = 7 if ai > 2 else 4; K = lambda d: contour(ai, z0, sp, t, d, m); yf = y1 * .82; dd, dy = de / rangs, yf / rangs
    for i in range(rangs):
        d, y = de - i * dd, i * dy; R = [(d, y), (d - dd * .24, y + dy * .06), (d - dd * .34, y + dy * .42), (d - dd * .74, y + dy * .46), (d - dd, y + dy)]
        for (a, p), (b, q) in zip(R, R[1:]): s.ruban(K(a), p, K(b), q, col * (1 - .05 * i), "orne")
        if figures:                                                  # petites figures sculptées, une par claveau
            A = np.array(arc(ai, sp, t, d - dd * .45, 24))[2:-2]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]; n = int(L[-1] / .95)
            for q in (np.arange(n) + .5) / n * L[-1]:
                p, w = np.array([np.interp(q, L, A[:, k]) for k in (0, 1)]), np.array([np.interp(q + .1, L, A[:, k]) - np.interp(q - .1, L, A[:, k]) for k in (0, 1)]); w /= np.hypot(*w); r = np.array([w[1], -w[0]]); yy = y + dy * .34
                s.faces([(p[0] + w[0] * .32, yy, p[1] + w[1] * .32), (p[0] + r[0] * .15, yy, p[1] + r[1] * .15), (p[0] - w[0] * .32, yy, p[1] - w[1] * .32), (p[0] - r[0] * .15, yy, p[1] - r[1] * .15), (p[0] + w[0] * .1, yy - .2, p[1] + w[1] * .1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], T_SALE, "orne", True)
        if statues and i < rangs - 1:
            for e in (1, -1): x = e * (ai + d - dd * .62); s.copie("statue", (x, y + dy * .42, z0 + 2.7), -e * .6, (.8, .8, 1.35)); s.boite((x, y + dy * .4, z0 + 4.2), (.42, .42, .55), T_SALE, "orne", evase=(.3, .3)); s.boite((x, y + dy * .42, z0), (.36, .36, 2.45), col * .95, "orne", evase=(.7, .7), dessous=False)
    s.ruban(K(0), yf, K(0), y1, col * .85, "orne"); H = [(x, z) for x, z in arc(ai, sp, t, 0, 7)] if sp > zp else [(x, z) for x, z in arc(ai, sp, t, 0, 7) if z > zp]; Q = [(ai, zp)] * (sp > zp) + H + [(-ai, zp)] * (sp > zp)
    if vitre: s.mur(Q, (), VERRE, "vitrail", y1); h = t - zp; c = zp + h * .60; s.nervure(poly(0, c, .43 * ai, 12), .15, y1 - .02, .16, ferme=True); s.nervure(poly(0, c, .13 * ai, 6), .09, y1 - .02, .12, ferme=True, plat=True); [s.nervure(poly(.28 * ai * cos(k * pi / 3), c + .28 * ai * sin(k * pi / 3), .125 * ai, 5, k * pi / 3), .07, y1 - .02, .12, ferme=True, plat=True) for k in range(6)]; [s.nervure([(e * (.5 * ai + x), z) for x, z in arc(.46 * ai, zp + h * .02, zp + h * .34, 0, 3)], .1, y1 - .02, .14, plat=True) for e in (1, -1)]; s.nervure(arc(ai, sp, t, -.08, 7), .2, y1, .16)
    else: s.mur(Q, (), T_SALE, "tuffeau", y1)
    s.boite((0, y1 - .05, zp - .3), (2 * ai, .5, .42), T_SALE, "orne"); P = porte
    if ai > 1.2: s.boite((0, y1 - .1, z0), (.36, .5, zp - z0), T, "orne", dessous=False); s.copie("statue", (0, y1 - .45, zp - 1.6), 0, (.9, .9, 1.5))
    for e in ((1, -1) if ai > 1.2 else (0,)):                        # vantaux à panneaux
        w = ai - .18 if e else 2 * ai; x0 = (.18 if e > 0 else -ai) if e else -ai; s.mur(rect(x0, x0 + w, z0, zp - .28), (), P, "bois", y1 + .05); n = max(2, round(w / .55))
        for i in range(n):
            for a, b in ((.1, .36), (.40, .94)): q = zp - .3 - z0; u = x0 + w * (i + .5) / n; s.mur(rect(u - w / n * .34, u + w / n * .34, z0 + q * a, z0 + q * b), (), P * .72, "bois", y1 + .03)
    return K(de)


def mur_porte(s, x0, x1, zb, zt, K, col=T, m="tuffeau", y=0., trous=()): K = [(x, max(z, zb)) for x, z in K]; s.mur([(x0, zb)] + K[::-1] + [(x1, zb), (x1, zt), (x0, zt)], trous, col, m, y)


# ---- la cathédrale : origine à la croisée
SOL_C = sol((-60, -54, -48, -42, -36, -30, -24, -18, -12, -6, 0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60), (-27, -20, -10, 0, 10, 20, 25), ((17.4, 17.6, 17.8, 18.1, 18.3, 18.5, 18.6, 18.7, 18.6, 18.6, 18.7, 18.8, 18.9, 19., 18.3, 16.7, 16.3, 16.3, 17.8, 17.7, 17.5), (17.6, 18.1, 18.2, 18.3, 18.5, 18.5, 18.7, 18.8, 18.8, 18.7, 18.8, 18.9, 19., 19.3, 18.9, 17.9, 16.8, 16.3, 17.4, 17.8, 17.7), (17.8, 19., 19., 18.8, 18.6, 18.5, 18.7, 18.9, 18.9, 18.8, 18.8, 18.9, 19., 19.2, 18.7, 18., 17., 16.4, 16.4, 16.8, 17.7), (18., 19., 19., 18.8, 18.6, 18.4, 18.6, 18.9, 19., 18.9, 18.9, 19., 19., 19.1, 18.5, 17.9, 17.1, 16.4, 16.4, 16.3, 17.9), (17.9, 18.9, 19.1, 18.8, 18.6, 18.5, 18.6, 18.9, 19., 19.1, 18.9, 19., 19., 18.9, 18.3, 17.7, 17., 16.4, 16.4, 16.5, 17.9), (17.8, 17.8, 18.5, 18.4, 18.3, 18.4, 18.5, 18.8, 19.2, 19.2, 19., 19.1, 19., 18.7, 18., 17.5, 16.9, 16.3, 17.9, 18., 18.1), (17.7, 17.9, 17.8, 17.9, 18.1, 18.3, 18.4, 18.5, 18.7, 18.8, 18.9, 18.8, 18.8, 18.9, 18.8, 16.4, 16.3, 18.3, 18.2, 18.1, 18.1)))


def massif(s, E_, larm=(), col=T, d=.13):                             # contrefort : plans successifs [(z haut, plan)], glacis d'un mètre entre deux, larmiers aux altitudes données
    zb = E_[0][0]; L = []
    for (z0, _), (z1, P) in zip(E_, E_[1:]): L += [(z0 + (.9 if L else 0), P), (z1, P)]
    s.etages(L, col, bouts=(False, True)); plan = lambda z: next(P for z1, P in E_[1:] if z <= z1 + .01 or P is E_[-1][1])
    for z in larm: s.larmier(plan(z), z, d)


def tour(s):                                                         # la tour nord ; la tour sud est son miroir
    zb = 17.2; L1, L2, L3 = (19.6, 21.7, 23.9, 27.5, 30.2, 34., 37.7), (43.8, 47.4, 56.5), (64.1, 69.2)
    A = lambda U, N, k: [(U, 17.1), (U, 14.9), (-50.9, 14.9), (-50.9, N), (-52.6, N)] + ([(-52.8, 18.6), (-53.4, 17.9), (-54.4, 17.4)] if k else [(-52.65, 17.75), (-53.15, 17.65), (-53.2, 17.02)]); a1 = A(-55.8, 19.85, 1)
    massif(s, [(zb, None), (19.4, decale(a1, .22)), (37.6, a1), (56.4, A(-55.15, 19.6, 0)), (64., A(-54.8, 19.1, 0)), (69.1, A(-54.35, 18.55, 0)), (72.3, A(-53.7, 18.15, 0))], L1 + L2 + L3)
    b = lambda U: rect(U, -51, 6.1, 8.15); massif(s, [(zb, None), (19.4, decale(b(-55.8), .22)), (37.6, b(-55.8)), (56.4, b(-55.1)), (64., b(-54.8)), (69.1, b(-54.35)), (72.3, b(-53.7))], L1 + L2 + L3)
    massif(s, [(56., None), (72., rect(-52.3, -50.95, 5.1, 6.4))], (64.1, 69.2))
    c = lambda n, u: [(u, 15.), (-38.55, 15.), (-38.55, n - .5), (-39.1, n), (u, n)]; massif(s, [(zb, None), (19.4, decale(c(19.75, -43), .2)), (57., c(19.7, -43.)), (64., c(19.3, -42.95)), (69., c(18.6, -42.85)), (73., c(18.3, -42.3))], (19.6, 27.5, 37.7, 47.4, 56.5, 64.1, 69.2, 73.))
    f = lambda n: rect(-41.75, -40.1, 18.5, n); massif(s, [(zb, None), (23., f(23.55)), (56.2, f(23.15)), (62.6, f(22.1)), (68.4, f(21.1)), (71.5, f(20.55))], (23.2, 37.6, 47.4, 56.5, 62.8, 68.6)); g = lambda u: rect(-39, u, 15.05, 16.75); massif(s, [(36., None), (56.4, g(-37.65)), (63.8, g(-38.05)), (71.7, g(-38.35))], (47.4, 56.5, 63.9, 71.7))
    massif(s, [(56., None), (72.5, rect(-42.7, -41.1, 5.1, 6.6))], (64.1, 69.2)); massif(s, [(37., None), (56.4, rect(-41.4, -40., 6.5, 8.05)), (72.5, rect(-41.4, -40.05, 6.7, 8.))], (47.4, 56.5, 64.1, 69.2))
    for p in ((-53.15, 16.2, 71.2, 3.9, 1.1), (-52., 17.2, 71.6, 6.3, 1.45), (-52.9, 7.15, 71.2, 3.8, 1.1), (-51.9, 7.1, 71.6, 6., 1.45), (-51.65, 5.75, 71.4, 3.6, 1.), (-40.3, 17.45, 72.4, 6.4, 1.7), (-39.3, 16.1, 72.4, 4.9, 1.35), (-41.55, 16.3, 72.4, 4.8, 1.35), (-39.4, 17.9, 72.4, 3.4, 1.1), (-41., 19.9, 71., 4.8, 1.25), (-41.75, 6., 71.8, 5.7, 1.35), (-40.75, 7.35, 71.8, 4.6, 1.2)): s.pinacle(*p)
    # niches et statues au bas des contreforts, colonnettes au-dessus
    for z, h in ((23.95, .88), (30.3, .86)):
        for v in (15.45, 16.55, 6.6, 7.65): s.face(-55.8, v, "o"); s.copie("niche", (0, 0, z), 0, (1., 1., h)); s.fin()
        for u in (-51.75,): s.face(u, 19.85, "n"); s.copie("niche", (0, 0, z), 0, (1.15, 1, h)); s.fin()
        s.face(-53.6, 18.2, rad(135)); s.copie("niche", (0, .1, z), 0, (1.1, 1, h)); s.fin(); s.face(-43., 18.1, "o"); s.copie("niche", (-.6, 0, z), 0, (1.05, 1, h)); s.copie("niche", (.7, 0, z), 0, (1.05, 1, h)); s.fin()
    for zz in ((20., 21.4), (22., 23.6), (27.7, 29.9), (34.2, 37.3)):
        for u, v, w, X in ((-55.8, 16., "o", (-.95, -.32, .32, .95)), (-55.8, 7.12, "o", (-.9, -.3, .3, .9)), (-51.75, 19.85, "n", (-.75, 0, .75)), (-43., 18.2, "o", (-1.3, -.45, .45, 1.3))): s.face(u, v, w); [s.nervure([(x, zz[0]), (x, zz[1])], .17, 0, .13) for x in X]; s.fin()
    for u, v, w, zz in ((-55.13, 16., .85, (38.6, 56.)), (-55.08, 7.1, .85, (38.6, 56.)), (-54.78, 16.1, .7, (57.6, 63.7)), (-54.78, 7.1, .8, (57.6, 63.7)), (-54.33, 7.1, .75, (65., 68.8))):
        s.face(u, v, "o"); [s.nervure([(x * w, z) for z in np.linspace(*zz, 3)], .16, 0, .12) for x in (-1, 0, 1)]; s.fin()
    for zz in ((38.6, 47.), (48.3, 56.)): s.face(-43.01, 18., "o"); [s.nervure([(x, zz[0]), (x, zz[1])], .16, 0, .12) for x in (-1.4, 0, 1.4)]; s.fin(); s.face(-51.8, 19.61, "n"); [s.nervure([(x, zz[0]), (x, zz[1])], .14, 0, .1) for x in (-.6, .6)]; s.fin()
    for u, v, w in ((-55.9, 16., "o"), (-55.9, 7.1, "o"), (-51.8, 19.9, "n"), (-43., 19.3, "o")):
        for z in (33.6, 43.4): s.face(u, v, w); s.copie("gargouille", (0, 0, z)); s.fin()
    # les quatre murs, de face
    W = 3.42
    def etage(x0, x1, xc, y1, fenetre_x=0., saillie=1.):             # de la balustrade basse (37,7 m) au couronnement (69,7 m) ; y1 : recul du beffroi
        P = rect(x0, x1, 37.4, 47.4); s.mur(P, [s.baie("tour", fenetre_x, 40.1)]); s.nervure(contour(.98, 38.6, 44.8, 46.4, 0, 4), .2, 0, .14)
        s.mur(rect(x0, x1, 47.4, 56.6), [rect(fenetre_x - .22, fenetre_x + .22, 51.2, 52.6)]); s.mur(rect(fenetre_x - .22, fenetre_x + .22, 51.2, 52.6), (), NOIR, "orne", .5); s.bandeau(x0, x1, 47.4); w = (x1 - x0) / 2
        for x in (xc - w * .5, xc + w * .5): s.nervure(contour(w * .36, 48.2, 54.6, 55.9, 0, 5), .2, 0, .14, T)
        for x in np.linspace(x0, x1, 5)[1:-1]: s.nervure([(x, 38.6), (x, 47.)], .2, 0, .16, T) if abs(x - fenetre_x) > 1.3 else None; s.nervure([(x, 47.6), (x, 56.2)], .22, 0, .18, T) if abs(x - xc) < .2 else None
        s.mur(rect(x0, x1, 56.4, 69.8), [s.baie("beffroi", xc, 58.0, y1)], y=y1); s.bandeau(x0, x1, 69.7, .3, .5, y1); s.nervure(contour(2.35, 57.8, 64., 66.9, 0, 6), .22, y1, .15); s.faces([(x0, -saillie, 56.55), (x1, -saillie, 56.55), (x1, y1, 56.55), (x0, y1, 56.55)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.bandeau(x0, x1, 56.55, .2, .7, -saillie + .1); s.garde_corps([(x0, -saillie + .1), (x1, -saillie + .1)], 56.55, 1.2, "arcs")
    s.face(-52.42, 11.52, "o"); etage(-W, W, 0, .22, .0); s.fin(); s.face(-54.45, 11.52, "o"); K = portail(s, 1.85, 24.9, 29.3, 18.4, 23.9, 3.1, 1.35); mur_porte(s, -W, W, 17.6, 31.3, K); s.bandeau(-W, W, 31.3, .25, .5); s.garde_corps([(-W, 0), (W, 0)], 31.3, 1.15); s.faces([(-W, 0, 31.3), (W, 0, 31.3), (W, 2.05, 31.3), (-W, 2.05, 31.3)], [(0, 1, 2, 3)], T_GRIS, "orne"); gable(s, 2.3, 28.6, 35.3, 0, sous=arc(1.85, 24.9, 29.3, 1.45, 9)); s.nervure(arc(1.85, 24.9, 29.3, 1.5, 7), .24, 0, .2)
    s.dans((0, 2.03, 0)); s.mur(rect(-W, W, 31., 37.6)); s.nervure(contour(2.7, 31.4, 33.6, 36.6, 0, 6), .24, 0, .16); [s.nervure([(x, 31.4), (x, 37.2)], .18, 0, .14) for x in (-3.1, 3.1)]; [s.nervure([(e * .8 * t + 0, 34.9 + z) for t, z in ((0, 1.2), (1, .6), (2., -.3))], .13, 0, .1) for e in (1, -1)]
    s.faces([(-W, -1.1, 37.65), (W, -1.1, 37.65), (W, 0, 37.65), (-W, 0, 37.65)], [(0, 1, 2, 3), (3, 2, 1, 0)], T_GRIS, "orne"); s.bandeau(-W, W, 37.65, .22, .8, -1.); s.garde_corps([(-W, -1.), (W, -1.)], 37.65, 1.15, "arcs"); s.fin(); s.fin()
    s.face(-46.95, 16.42, "n"); X = 3.98; etage(-X, X, 0, .05, 0., .9); s.fin(); s.face(-47., 17.75, "n"); K = portail(s, 1.85, 24.9, 29.3, 18.2, 23.9, 3.1, 1.35); mur_porte(s, -4., 4., 17.4, 31.9, K); s.nervure(arc(1.85, 24.9, 29.3, 1.5, 7), .24, 0, .2); s.bandeau(-4, 4, 31.8, .25, .5); s.garde_corps([(-4., 0), (4., 0)], 31.8, 1.15); s.faces([(-4., 0, 31.8), (4., 0, 31.8), (4., 1.4, 31.8), (-4., 1.4, 31.8)], [(0, 1, 2, 3)], T_GRIS, "orne")
    s.dans((0, 1.33, 0)); s.mur(rect(-4, 4, 31.4, 37.6), [s.baie("tour", 0, 32.3, 0, 2.2, 1.12)]); s.nervure(arc(2.4, 33.8, 36.9, 0, 6), .24, 0, .16); s.faces([(-4, -1., 37.65), (4, -1., 37.65), (4, 0, 37.65), (-4, 0, 37.65)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.bandeau(-4, 4, 37.65, .22, .8, -.9); s.garde_corps([(-4, -.9), (4, -.9)], 37.65, 1.15, "arcs"); s.fin(); s.fin()
    s.face(-40.72, 11.5, "e"); s.mur(rect(-3.5, 3.5, 37., 56.6)); s.bandeau(-3.5, 3.5, 47.4); s.bandeau(-3.5, 3.5, 56.6, .3, .6); s.garde_corps([(-3.5, -.2), (3.5, -.2)], 56.6, 1.15, "arcs"); s.mur(rect(-3.5, 3.5, 56.5, 69.8), [s.baie("beffroi", 0, 58., .5)], y=.5); s.bandeau(-3.5, 3.5, 69.7, .3, .5, .5); s.faces([(-3.5, -.3, 56.6), (3.5, -.3, 56.6), (3.5, .5, 56.6), (-3.5, .5, 56.6)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.fin()
    s.face(-46.8, 6.3, "s"); s.mur(rect(-4.2, 4.2, 55., 69.8), [s.baie("beffroi", 0, 58.8, 0)]); s.bandeau(-4.2, 4.2, 69.7, .3, .5); s.fin()
    s.garde_corps([(-52.15, 6.35), (-41.3, 6.35), (-41.3, 16.35), (-52.15, 16.35)], 69.75, 1.1, "quadri", ferme=True); q = rect(-51.05, -42.4, 7.3, 15.8); s.faces([(*p, 69.8) for p in rect(-52.1, -41.3, 6.3, 16.4)], [(0, 1, 2, 3)], PLOMB, "plomb"); c = (-46.75, 11.55, 74.25)
    for a, b in zip(q, q[1:] + q[:1]): s.pan([(*a, 70.1), (*b, 70.1), c])
    s.copie("fleuron", (*c[:2], 74.1), 0, (.7, .7, 1.2))


def travee_haute(s, L, zb, haute="haute", z0=40.3, sz=1., y=0., zt=55.7):   # fenêtre haute entre deux arcs-boutants, corniche, balustrade ; repère du mur, x de −L/2 à L/2
    a = BAIES[haute][0] + BAIES[haute][3]; sx = min(1.12, (L / 2 - .75) / a); s.mur(rect(-L / 2, L / 2, zb, zt), [s.baie(haute, 0, z0, y, sx, sz)], T, y=y); s.bandeau(-L / 2, L / 2, zt, .32, .6, y); s.garde_corps([(-L / 2, y - .15), (L / 2, y - .15)], zt + .05, 1.2, "arcs"); s.nervure([(x * sx, z0 + (z - 0) * sz) for x, z in arc(BAIES[haute][0], *BAIES[haute][1:3], BAIES[haute][3] + .15, 4)], .2, y, .14, plat=True)


def cathedrale():                                                    # nef, transept et chœur à 67,5 m au faîte, 55,8 m aux gouttières ; terrasses des bas-côtés à 38 m
    s = Eglise("cathedrale", 355836.6 - 354500, 6689705.57 - 6688350, 10.55, SOL_C)
    for m in (0, 1): s.miroir(.3) if m else s.dans(); tour(s); s.fin()
    # travée centrale de la façade
    W = 5.85; s.face(-55.2, .15, "o"); K = portail(s, 2.55, 26., 30.8, 18.4, 24.6, 3.85, 2.75, 5); mur_porte(s, -W, W, 17.6, 34.4, K); s.nervure(arc(2.55, 26., 30.8, 2.9, 9), .28, 0, .22); gable(s, 3.5, 31., 42.9, 0, .35, fleur=1.3, crochets=10, sous=arc(2.55, 26., 30.8, 2.85, 10)); s.bandeau(-W, W, 34.4, .25, .5); s.garde_corps([(-W, .35), (W, .35)], 34.4, 3.5, "arcs", pas=1.5); s.faces([(-W, 0, 34.45), (W, 0, 34.45), (W, 2.2, 34.45), (-W, 2.2, 34.45)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.fin()
    s.face(-53., .15, "o"); s.mur(rect(-5.9, 5.9, 34.2, 56.5), [s.baie("verriere", 0, 42.7, 0, 1.08, 1.02)]); [s.nervure([(x, 34.6), (x, 42.)], .2, 0, .16) for x in np.linspace(-5., 5., 9)]; s.bandeau(-5.9, 5.9, 42.2, .25, .45); s.nervure(arc(3.9 * 1.08, 49.3, 54.9, .78, 8), .24, 0, .18); s.bandeau(-5.9, 5.9, 56.55, .4, .8); s.garde_corps([(-5.9, -.2), (5.9, -.2)], 56.55, 1.25, "arcs"); s.faces([(-5.9, -.4, 56.55), (5.9, -.4, 56.55), (5.9, 1., 56.55), (-5.9, 1., 56.55)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.fin()
    s.face(-51.95, .1, "o"); gable(s, 5.5, 56.6, 65.7, 0, .3, fleur=1.7, crochets=12); s.fin()
    for e in (1, -1): s.pinacle(-52.2, .1 + e * 3.1, 58.2, 5.2, .7); s.pan([(-51.95, .1, 65.05), (-51.95, .1 + e * 4.9, 57.4), (-41.2, .1 + e * 4.9, 57.4), (-41.2, .1, 65.05)][::e]); s.pan([(-51.95, .1 + e * 4.9, 57.4), (-51.95, .1 + e * 6.4, 56.7), (-41.2, .1 + e * 6.4, 56.7), (-41.2, .1 + e * 4.9, 57.4)][::e])
    s.face(-41.25, 0, "o"); s.mur([(-6.9, 56.), (6.9, 56.), (6.2, 57.2), (0, 67.35), (-6.2, 57.2)], (), T_GRIS); s.fin()
    # grands combles
    for e in (1, -1):
        P = lambda u, k, zu=0.: [(u, 0, 67.48), (u, e * 6.3, 57.15), (u, e * 8.05, 55.85)][k]
        for a, b in ((-41.3, 1.), (1., 30.2)): [s.pan([P(a, k), P(a, k + 1), P(b, k + 1), P(b, k)][::e]) for k in (0, 1)]
        T_ = lambda v, k: [(1.05, v, 67.5), (1.05 + e * 5.4, v, 57.2), (1.05 + e * 6.9, v, 55.85)][k]
        for a, b in ((-20.9, 0.), (0., 20.9)): [s.pan([T_(b, k), T_(b, k + 1), T_(a, k + 1), T_(a, k)][::e]) for k in (0, 1)]
        A = [(29.2, 8.05), (35., 7.1), (38.1, 2.7), (38.1, -2.7)]; I = [(29.6, 6.3), (34.2, 5.6), (36.7, 2.1), (36.7, -2.1)]
        for i in range(3 if e > 0 else 2): a, b, c, d = A[i], A[i + 1], I[i], I[i + 1]; s.pan([(30.2, 0, 67.48), (c[0], e * c[1], 57.15), (d[0], e * d[1], 57.15)][::e]); s.pan([(c[0], e * c[1], 57.15), (a[0], e * a[1], 55.85), (b[0], e * b[1], 55.85), (d[0], e * d[1], 57.15)][::e])
        s.pan([(30.2, 0, 67.48), (30.2, e * 6.3, 57.15), (29.6, e * 6.3, 57.15)])
    s.copie("fleuron", (30.4, 0, 67.3), 0, (.9, .9, 2.)); s.poutre((-41.3, 0, 67.5), (30.2, 0, 67.5), .22, PLOMB, "plomb"); s.poutre((1.05, -20.8, 67.55), (1.05, 20.8, 67.55), .22, PLOMB, "plomb")
    X = (-40.7, -33.95, -27.35, -20.45, -13.3, -6.3); Y = (8.5, 15.75, 23.2, 29.25)
    for e in (1, -1):
        N = e > 0; s.miroir(0) if e < 0 else s.dans(); vm = 20.95 if N else 20.55; zt = 37.75 if N else 36.3; zi = 38.05 if N else 37.35
        # nef : bas-côté, terrasse, clair-étage
        for i, (a, b) in enumerate(zip(X, X[1:])):
            L = b - a; c = (a + b) / 2; zb = pied(s, (a, e * vm), (b, e * vm)); s.face(c, vm, "n"); s.mur(rect(-L / 2, L / 2, zb, 23.3), (), GRANIT, y=-.18); s.faces([(-L / 2, -.18, 23.3), (L / 2, -.18, 23.3), (L / 2, 0, 23.55), (-L / 2, 0, 23.55)], [(0, 1, 2, 3)], T_GRIS, "orne")
            d = .7 if i == 0 else 0; q = s.baie("basse", -d, 23.75, 0, .72 if i == 0 else .98, (zt - 25.6) / 12.1); s.mur(rect(-L / 2, L / 2, 23.3, zt), [q], T_SALE); s.bandeau(-L / 2, L / 2, zt - .1, .3, .55); s.garde_corps([(-L / 2, -.12), (L / 2, -.12)], zt - .1, 1.15, "quadri"); s.fin()
            s.faces([(a, 8.2, zi), (b, 8.2, zi), (b, 15.5, (zi + zt) / 2 + .1), (a, 15.5, (zi + zt) / 2 + .1), (b, vm, zt - .2), (a, vm, zt - .2)], [(0, 1, 2, 3), (3, 2, 4, 5)], PLOMB * .75, "plomb"); s.face(c, 8.32, "n"); travee_haute(s, L, 37.); s.fin()
        for u in X[1:-1]:                                             # contreforts, culées, arcs-boutants à double volée et double étage
            zb = pied(s, (u, e * 23.), (u, e * 24.)); z1, z2 = (37.4, 50.3) if N else (36.2, 45.9); v1 = 23.75 if N else 22.95; v0 = 19.65; r = lambda h, w=0.: rect(u - h, u + h, v0, v1 + w)
            massif(s, [(zb, None), (23.1, r(.95, .3)), (z1, r(.85)), (z2, r(.78, -.15))], (23.3, z1, 48.6 if N else 45.9))
            if N: s.pinacle(u, 20.35, 50.2, 6., 1.25); s.pinacle(u, 23., 50.2, 5.8, 1.25); s.pinacle(u, 21.7, 50.2, 2.9, .95)
            else: s.faces([(u - .8, v0 - .1, 45.9), (u + .8, v0 - .1, 45.9), (u + .8, v1 - .1, 45.9), (u - .8, v1 - .1, 45.9), (u, v0 - .1, 48.9), (u, v1 - .1, 48.9)], [(0, 1, 4), (3, 0, 4, 5), (1, 2, 5, 4), (2, 3, 5)], T_GRIS)
            s.face(u, v1, "n"); s.copie("niche", (0, .1, 38.4 if N else 37.4), 0, (1.3, 1, 1.25)); s.copie("gargouille", (0, 0, z1 - .4)); s.fin()
            massif(s, [(37., None), (51.1, rect(u - .75, u + .75, 14.6, 16.3))], (44.5, 51.1)); s.pinacle(u, 15.45, 51., 7.4 if N else 1.2, 1.3);
            massif(s, [(37., None), (56.6, rect(u - .5, u + .5, 7.9, 8.95))], (47., 55.8)); s.pinacle(u, 8.6, 56.6, 3.7, .85); s.dans((u, 0, 0), pi / 2)
            for q in (((8.6, 55.3, 14.7, 51.5), (16.2, 50.6, 19.8, 48.4), (8.6, 49.4, 14.7, 45.1), (16.2, 44.4, 19.8, 42.5)) if N else ((8.6, 55.3, 14.7, 50.5), (16., 49.2, 19.8, 46.2), (8.6, 50.7, 14.7, 46.2), (16., 45., 19.8, 41.8))): s.arcboutant(*q, h0=2.2, h1=.85)
            s.fin()
        # transept
        c, h = 1.1, 7.35; vf = 21.6; zb = pied(s, (-6, e * 23.), (8, e * 23.)); s.face(c, vf - .3, "n"); K = portail(s, 1.7, 23.4, 26.6, zb + .5, 22.9, 1.9, .95, 3, BRUN, vitre=True, figures=N); mur_porte(s, -h, h, zb, 37.7, K, T_SALE); gable(s, 2.7, 26.2, 31.3, 0, .2); s.nervure(arc(1.7, 23.4, 26.6, 1.15, 7), .2, 0, .16)
        for x in np.linspace(-h + 1.3, h - 1.3, 9): s.nervure([(x, 32.6), (x, 37.)], .14, 0, .12)
        s.bandeau(-h, h, 32.4, .16, .3); s.bandeau(-h, h, 37.7, .4, .7); s.garde_corps([(-h, -.2), (h, -.2)], 37.7, 1.2, "arcs"); s.mur(rect(-h, h, 37.6, 55.8), [s.baie("transept", 0, 40.4, .45, 1., 1.05)], y=.45); s.faces([(-h, -.3, 37.7), (h, -.3, 37.7), (h, .45, 37.7), (-h, .45, 37.7)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.bandeau(-h, h, 55.8, .5, .8, .45); s.garde_corps([(-h, .1), (h, .1)], 55.85, 1.2, "quadri"); s.faces([(-h, 0, 55.85), (h, 0, 55.85), (h, 1.2, 55.85), (-h, 1.2, 55.85)], [(0, 1, 2, 3)], T_GRIS, "orne")
        s.dans((0, .75, 0)); gable(s, 6.7, 56.2, 68.3, 0, .35, trou=False, fleur=1.9, crochets=12); s.nervure(poly(0, 61., .8, 10), .2, -.35, .12, ferme=True); s.mur(poly(0, 61., .7, 10), (), NOIR * 1.5, "orne", -.37); s.fin(); s.fin()
        for g, (u0, u1, ue, p) in enumerate(((-6.75, -4.35, -7.45, -5.4), (6.7, 9., 9.85, 8.))):
            Q = lambda n, w, x: ([(u0, n), (u0, 22.1), (x, 22.1), (x, 20.4), (u1, 20.4), (u1, n)] if g == 0 else [(u0, n), (u0, 20.4), (x, 20.4), (x, 22.1), (u1, 22.1), (u1, n)]); massif(s, [(zb, None), (19.7, Q(24.1, 0, ue + (.25 if g else -.25))), (37.6, Q(23.75, 0, ue)), (47., Q(23.6, 0, ue)), (55.7, Q(23.3, 0, ue + (-.45 if g else .45))), (57.2, Q(22.9, 0, ue + (-.8 if g else .8)))], (19.9, 27.5, 32.4, 37.7, 47.2, 55.8))
            s.pinacle(p, 22.4, 57.1, 5.6, 1.3); s.pinacle(p + (.8 if g else -.8), 21.2, 57.1, 5.6, 1.2); s.face((u0 + u1) / 2, 23.76, "n"); [s.copie("niche", (x, 0, 27.7), 0, (1., 1, 1.1)) for x in (-.55, .55)]; s.copie("gargouille", (0, .1, 46.7)); s.fin()
        for u, w in ((-6.25, "o"), (8.4, "e")):                        # murs du transept au-dessus des terrasses
            s.face(u, 14.75, w); s.mur(rect(-6.6, 6.6, 37., 55.8), [s.baie("haute", x, 40.6, 0, .98, 1.) for x in (-3.1, 3.1)]); s.bandeau(-6.6, 6.6, 55.8, .3, .6); s.garde_corps([(-6.6, -.15), (6.6, -.15)], 55.85, 1.2, "arcs"); s.fin(); s.pinacle(u, 15.2, 55.8, 4.4, .9)
        # chœur : chapelles à toits en pavillon, clair-étage, arcs-boutants à une volée
        for i, (a, b) in enumerate(zip(Y, Y[1:])):
            L = b - a; c = (a + b) / 2; zb = pied(s, (a, e * 21.), (b, e * 21.)); s.face(c, 21.3, "n"); s.mur(rect(-L / 2, L / 2, zb, 23.3), (), GRANIT, y=-.18); s.faces([(-L / 2, -.18, 23.3), (L / 2, -.18, 23.3), (L / 2, 0, 23.55), (-L / 2, 0, 23.55)], [(0, 1, 2, 3)], T_GRIS, "orne")
            s.mur(rect(-L / 2, L / 2, 23.3, 37.75), [s.baie("choeur", x, 23.8, 0, .82, .93) for x in (-1.75, 1.75)] if L > 6.5 else [s.baie("basse", 0, 23.8, 0, .95, 1.)], T); s.bandeau(-L / 2, L / 2, 37.7, .3, .55); s.garde_corps([(-L / 2, -.1), (L / 2, -.1)], 37.7, 1.2, "quadri"); s.fin(); s.face(c, 8.35, "n"); travee_haute(s, L, 37.8); s.fin()
            zf = (42.4, 43.2, 41.8)[i]; q = rect(a + .3, b - .3, 9.3, 20.3); f = ((c, 12.1, zf), (c, 17.7, zf)); s.faces([(*p, 38.4) for p in rect(a, b, 8.3, 21.3)], [(0, 1, 2, 3)], PLOMB * .75, "plomb"); q = [(*p, 38.35) for p in q]; s.pan([q[0], q[1], f[0]]); s.pan([q[1], q[2], f[1], f[0]]); s.pan([q[2], q[3], f[1]]); s.pan([q[3], q[0], f[0], f[1]])
        for u in Y[1:]:
            zb = pied(s, (u, e * 23.), (u, e * 24.2)); v1 = 23.9 if N else 23.; r = lambda h, w=0.: rect(u - h, u + h, 20.5, v1 + w); massif(s, [(zb, None), (23.1, r(.95, .3)), (37.4, r(.82)), (47.3, r(.72, -.15))], (23.3, 37.4, 47.4)); s.pinacle(u, 21.3, 47.2, 5.2, 1.1); s.pinacle(u, v1 - .9, 47.2, 5.6, 1.2)
            massif(s, [(37.8, None), (47.4, rect(u - .7, u + .7, 14.9, 16.5))], (47.4,)); s.pinacle(u, 15.7, 47.3, 7., 1.25); massif(s, [(37.8, None), (56.6, rect(u - .5, u + .5, 7.9, 8.95))], (47., 55.8)); s.pinacle(u, 8.6, 56.6, 3.6, .85); s.face(u, v1, "n"); s.copie("niche", (0, .1, 38.4), 0, (1.2, 1, 1.25)); s.copie("gargouille", (0, 0, 37.)); s.fin(); s.dans((u, 0, 0), pi / 2); s.arcboutant(8.9, 50.4, 15., 46.9, h0=2.4, h1=.9); s.arcboutant(16.4, 46., 20.6, 43.6, h0=1.6, h1=.9); s.fin()
        s.fin()
    # chevet : clair-étage à cinq pans et cinq chapelles rayonnantes, un même dessin tous les 36°
    A = [(29.25, 8.35), (35.4, 7.45), (38.65, 2.95), (38.65, -2.95), (35.4, -7.45), (29.25, -8.35)]
    for a, b in zip(A, A[1:]):
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)); n = np.array([(a - b)[1], (b - a)[0]]) / L; s.face(*(a + b) / 2, math.atan2(n[1], n[0])); travee_haute(s, L, 37.8); s.fin()
    C = np.array([29.3, 0]); pol = lambda r, t: C + r * np.array([cos(t), sin(t)])
    for t, V in ((rad(17.9), A[2]), (rad(-17.9), A[3]), (rad(53.8), A[1]), (rad(-53.8), A[4])):
        p = pol(21.5, t); d = p - V; f = math.atan2(d[1], d[0]); Ld = np.hypot(*d); zb = pied(s, pol(24, t), pol(21, t)); s.dans((*p, 0), t); r = lambda h, w=0.: rect(-2.2, 2.0 + w, -h, h); massif(s, [(zb, None), (23.1, r(.95, .3)), (37.4, r(.85)), (47.2, r(.72, -.15))], (23.3, 37.4, 47.3)); s.pinacle(1., 0, 47.1, 5.7, 1.2); s.pinacle(-1.2, 0, 47.1, 5.2, 1.1); s.face(1.98, 0, 0.); s.copie("niche", (0, 0, 38.4), 0, (1.2, 1, 1.25)); s.copie("gargouille", (0, 0, 37.)); s.fin(); s.fin()
        s.dans((*V, 0), f); s.arcboutant(.5, 50.5, Ld - 2., 44.2, h0=3., h1=.9); massif(s, [(37.8, None), (56.6, rect(-.5, .55, -.5, .5))], (47., 55.8)); s.pinacle(.1, 0, 56.6, 3.5, .85); s.fin()
    for t in (0, 35.9, -35.9, 71.9, -71.9):
        t = rad(t); k = rad(18.05); g, h = rad(5.1), rad(15.9); P = [pol(22.1, t - h), pol(24.35, t - g), pol(24.35, t + g), pol(22.1, t + h)]; zb = pied(s, *P, pol(26, t - g), pol(26, t + g))
        for a, b in zip(P, P[1:]):
            L = np.hypot(*(b - a)); n = np.array([(b - a)[1], -(b - a)[0]]) / L; s.face(*(a + b) / 2, math.atan2(n[1], n[0])); s.mur(rect(-L / 2, L / 2, zb, 23.2), (), GRANIT, y=-.16); s.faces([(-L / 2, -.16, 23.2), (L / 2, -.16, 23.2), (L / 2, 0, 23.4), (-L / 2, 0, 23.4)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.mur(rect(-L / 2, L / 2, 23.2, 37.75), [s.baie("chapelle", 0, 23.9, 0, .92, 1.)]); s.nervure(arc(1.35 * .92, 32.9, 35.9, .5), .18, 0, .14); s.bandeau(-L / 2, L / 2, 37.7, .3, .55); s.garde_corps([(-L / 2, -.1), (L / 2, -.1)], 37.7, 1.2, "quadri"); s.fin()
        for q in (-1, 1): s.dans((*pol(24.1, t + q * g), 0), t + q * rad(16)); r = lambda w, x: rect(-.3, x, -w, w); massif(s, [(zb, None), (23.2, r(.58, 1.65)), (36.9, r(.46, 1.35))], (23.4, 36.9)); s.pinacle(.7, 0, 36.9, 5.6, .95); s.fin()
        w = 5.1; Z = lambda r, x, z: (*(pol(r, t) + x * np.array([-sin(t), cos(t)])), z); a, b = Z(14.4, 0, 44.75), Z(18.3, 0, 44.6); c1, c2, d1, d2, f1, f2 = Z(9.6, -2.9, 38.7), Z(9.6, 2.9, 38.7), Z(17., -4.9, 38.5), Z(17., 4.9, 38.5), Z(23.6, -2.2, 37.9), Z(23.6, 2.2, 37.9); g1, g2 = Z(21., -4.6, 38.3), Z(21., 4.6, 38.3)
        for V in ((c1, a, c2), (c1, d1, b, a), (d1, g1, b), (g1, f1, b), (f1, f2, b), (f2, g2, b), (g2, d2, b), (d2, c2, a, b)): s.pan(V)
        s.copie("fleuron", b[:2] + (44.4,), 0, (.6, .6, 1.3)); s.faces([Z(8, -3, 38.1), Z(8, 3, 38.1), Z(22, 6.9, 37.9), Z(24.3, 2.2, 37.75), Z(24.3, -2.2, 37.75), Z(22, -6.9, 37.9)], [(0, 1, 2, 3, 4, 5)], PLOMB * .75, "plomb")
    # chaire extérieure, à l'angle sud-ouest
    P = [(-55.9, -17.2), (-55.2, -18.8), (-54., -19.9), (-51.9, -20.3), (-49.9, -20.), (-48.7, -19.), (-48.7, -17.2), (-51., -16.8)]; zb = min(s.sol(u, v) for u, v in P) - .5; s.etages([(zb, decale(P, .5)), (17.9, decale(P, .5)), (17.95, decale(P, .3)), (18.5, decale(P, .2)), (18.55, P), (19.2, P), (19.35, decale(P, .22)), (19.55, decale(P, .22))], GRANIT, "tuffeau", (False, True)); s.garde_corps(P[:7], 19.55, 1.45, "arcs", pas=.85, ep=.2)
    return s


# ---- la basilique Saint-Nicolas : origine à la croisée, u vers le chevet (nord), v vers l'ouest
SOL_N = sol((-46, -40, -34, -28, -22, -16, -10, -4, 2, 8, 14, 20, 26, 32, 38, 44), (-19, -16, -10, 0, 10, 16, 19), ((9.1, 9.4, 9.6, 9.8, 10., 10.2, 10.4, 10.5, 10.7, 10.8, 10.9, 11., 11.1, 11.2, 11.3, 11.3), (9.6, 9.7, 9.6, 9.8, 10., 10.2, 10.4, 10.9, 10.9, 10.8, 10.9, 11.1, 11.2, 11.3, 11.4, 11.4), (10.1, 10.2, 10.4, 10.2, 10.3, 10.5, 10.6, 11., 11.1, 11., 11.2, 11.3, 11.5, 11.5, 11.6, 11.6), (10.2, 10.5, 10.5, 10.6, 10.7, 10.8, 11., 11.2, 11.4, 11.3, 11.4, 11.6, 11.7, 12.1, 12.1, 12.1), (10.1, 10.2, 10.9, 11., 11.1, 11.2, 11.4, 11.6, 11.7, 11.6, 11.7, 11.8, 12.3, 12.6, 12.6, 12.6), (9.7, 9.7, 10.9, 11.1, 11.2, 11.3, 11.5, 11.6, 11.7, 11.7, 11.8, 11.9, 12.4, 12.9, 13., 12.9), (9.2, 9.5, 10.9, 11., 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8, 11.9, 12.4, 13., 13.2, 13.1)))


def batiere(s, u0, u1, v0, v1, z0, z1, col=T_SALE, m="orne", d=.12):   # petit toit de pierre à deux pentes, faîte le long de v
    c = (u0 + u1) / 2; s.faces([(u0 - d, v0 - d, z0), (u1 + d, v0 - d, z0), (u1 + d, v1 + d, z0), (u0 - d, v1 + d, z0), (c, v0 - d, z1), (c, v1 + d, z1)], [(0, 1, 4), (3, 0, 4, 5), (1, 2, 5, 4), (2, 3, 5), (3, 2, 1, 0)], col, m)


def fleche_octogone(s, x, y, z0, z1, r, col=T, m="tuffeau", crochets=5, a0=pi / 8, k=1.):    # flèche à huit pans, crochets sur les arêtes ; r : rayon au sommet des angles
    P = poly(x, y, r, 8, a0); s.faces([(*p, z0) for p in P] + [(x, y, z1)], [(i, (i + 1) % 8, 8) for i in range(8)], col, m)
    for i in range(8):
        d = np.array(P[i]) - (x, y); d /= np.hypot(*d); q = np.array([-d[1], d[0]])
        for t in (np.arange(crochets) + .7) / (crochets + .5): p = np.array([x, y]) + d * r * (1 - t); z = z0 + (z1 - z0) * t; h = .3 * k; s.faces([(*(p + q * h * .35), z - h * .3), (*(p - q * h * .35), z - h * .3), (*(p + d * h), z + h * .5), (*p, z + h * .7)], [(0, 1, 2), (1, 3, 2), (3, 0, 2)], T_SALE, "orne")


def clocher(s):                                                      # tour-porche, étage du beffroi, octogone à clochetons, flèche de pierre jusqu'à 96 m
    c = -34.55; zb = 9.; P1 = rect(c - 5.1, c + 5.1, -5.4, 5.4); P2 = rect(c - 4.75, c + 4.65, -4.95, 4.95)
    for e in (1, -1):                                                # contreforts d'angle, deux par coin
        s.miroir(0) if e < 0 else s.dans()
        for a, d in ((rect(-41.25, -39., 3.45, 5.5), -.5), (rect(-39.5, -37.5, 5., 6.95), 0), (rect(-31.6, -29.6, 5., 6.9), 0)):
            b = lambda k: rect(a[0][0] + (k if d else 0), a[1][0], a[0][1], a[2][1] - (0 if d else k)); massif(s, [(zb, None), (12.9, decale(b(0), .22)), (28.6, b(0)), (36.4, b(.38))], (13., 22.5, 28.8, 36.5), T); u = (a[0][0] + (.38 if d else 0) + a[1][0]) / 2; v = (a[0][1] + a[2][1] - (0 if d else .38)) / 2; s.pinacle(u, v, 36.4, 6.6, 1.35)
        s.fin()
    # façade sud : grand portail, arc aveugle à deux étages de baies
    s.face(c - 5.1, 0, "o"); K = portail(s, 2.3, 17.2, 20.1, 12.3, 16.7, 2.4, 1.1, 3, ROUGE, vitre=False, figures=False, statues=False); mur_porte(s, -3.6, 3.6, zb, 22.5, K); s.nervure(arc(2.3, 17.2, 20.1, 1.25, 7), .28, 0, .2); s.bandeau(-3.6, 3.6, 22.6, .3, .55)
    [s.boite((0, -1.9 + .42 * i + (.6 + (4.5 - .42 * i)) / 2, zb), (7.2 - .2 * (i < 3), 5.1 - .42 * i, 1.6 + .29 * (i + 1)), GRANIT, "tuffeau", dessous=False) for i in range(6)]
    for e in (1, -1): s.boite((e * 2.75, .3, 14.2), (.5, .5, .35), T_SALE, "orne", evase=(1.3, 1.3)); s.boite((e * 2.75, .3, 12.3), (.95, .8, 1.5), T, "tuffeau", dessous=False)
    G = contour(2.75, 23.2, 30.2, 34.4, .5, 7); s.mur(rect(-3.6, 3.6, 22.5, 36.4), [G]); [s.ruban(contour(2.75, 23.2, 30.2, 34.4, d, 7), y, contour(2.75, 23.2, 30.2, 34.4, f, 7), w, T, "orne") for d, y, f, w in ((.5, 0, .32, .1), (.32, .1, .25, .4), (.25, .4, 0, .7))]
    Q = [s.baie("lancette", x, 26.6, .7, .55, .78) for x in (-1.85, -.95, .95, 1.85)] + [s.baie("petite", x, 23.7, .7, .8, .9) for x in (-1.85, -.95, .95, 1.85)] + [poly(0, 32.4, .72, 10)] + [poly(e * 1.4, 31.55, .3, 4) for e in (1, -1)]; s.faces([(-3.2, 0, 23.2), (3.2, 0, 23.2), (2.75, .7, 23.3), (-2.75, .7, 23.3)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.mur(contour(2.75, 23.2, 30.2, 34.4, 0, 7), Q, T, "tuffeau", .7); s.mur(poly(0, 32.4, .72, 10), (), VERRE, "vitrail", .95); s.nervure(poly(0, 32.4, .78, 10), .2, .7, .15, ferme=True); [s.nervure([(.7 * cos(a), 32.4 + .7 * sin(a)), (-.7 * cos(a), 32.4 - .7 * sin(a))], .12, .95, .12) for a in (0, pi / 3, 2 * pi / 3)]; [s.mur(poly(e * 1.4, 31.55, .3, 4), (), NOIR, "orne", .9) for e in (1, -1)]; [s.nervure([(x + e * 1.4, z) for x, z in arc(.95, 30.6, 32.1, 0, 4)], .16, .7, .12) for e in (1, -1)]; s.bandeau(-2.75, 2.75, 26.1, .15, .3, .7); s.nervure(arc(2.75, 30.2, 34.4, .66, 7), .24, 0, .18); s.fin()
    for w in ("s", "n"): s.face(c, 5.4 if w == "n" else -5.4, w); s.mur(rect(-5.1, 5.1, zb, 36.4), [s.baie("claire", 0, 27.6, 0, 1.1, 1.05)], T); s.bandeau(-5.1, 5.1, 22.6, .25, .45); s.fin()
    s.face(c + 5.1, 0, "e"); s.mur(rect(-5.4, 5.4, 24., 36.4)); s.fin(); s.faces([(*p, 36.4) for p in P1], [(0, 1, 2, 3)], T_GRIS, "orne"); s.larmier(P1, 36.5, .25, .5, fin=True)
    for w, u, v, L in (("o", P2[0][0], 0, 4.95), ("e", P2[1][0], 0, 4.95), ("s", c - .05, -4.95, 4.7), ("n", c - .05, 4.95, 4.7)):      # beffroi : deux grandes baies à abat-sons, deux arcs aveugles
        s.face(u, v, w); s.mur(rect(-L, L, 36.4, 46.5), [s.baie("louvre", x, 37.5, 0, 1.12, .98) for x in (-.95, .95)]);
        for x in (-2.75, 2.75): s.nervure([(x + p, z) for p, z in contour(.55, 37.5, 43.9, 44.9, 0, 3)], .18, 0, .14)
        for x in (-1.85, 0, 1.85): s.nervure([(x, 37.), (x, 43.9)], .24, 0, .2); s.boite((x, -.1, 43.8), (.34, .3, .35), T_SALE, "orne", evase=(1.3, 1.3))
        for x in (-.95, .95): s.nervure([(x + p, z) for p, z in arc(.72, 43.95, 45.1, .15, 4)], .2, 0, .16)
        s.boite((0, -.0, 45.55), (2 * L, .22, .3), T_SALE, "orne"); [s.boite((x, -.05, 45.85), (.22, .3, .32), T_SALE, "orne", dessous=False) for x in np.linspace(-L + .4, L - .4, 11)]; s.fin()
    for p in P2: s.dans((*p, 0)); s.etages([(36.4, rect(-.45, .45, -.45, .45)), (46., rect(-.45, .45, -.45, .45))], T); s.fin()
    s.larmier(P2, 46.55, .62, .6, fin=True); s.faces([(*p, 46.6) for p in decale(P2, .6)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.garde_corps(decale(P2, .5), 46.6, 1.5, "quadri", ferme=True)
    for x, y, a in [(p[0], p[1], q) for p, qs in zip(decale(P2, .4), ((-pi / 2, pi), (-pi / 2, 0), (pi / 2, 0), (pi / 2, pi))) for q in qs]: s.face(x, y, a); s.copie("gargouille", (0, 0, 46.3), 0, (1.1, 1., 1.1)); s.fin()
    O = lambda r: poly(c, 0, r / cos(pi / 8), 8, pi / 8); L8 = 3.95 * math.tan(pi / 8); s.larmier(O(3.95), 48.4, .2, .35); s.larmier(O(3.95), 62.2, .75, .7, fin=True); s.faces([(*p, 62.25) for p in O(4.7)], [tuple(range(8))], T_GRIS, "orne")
    for i in range(8):
        a = i * pi / 4; s.face(c + 3.95 * cos(a), 3.95 * sin(a), a); s.mur(rect(-L8, L8, 46.6, 62.), [s.baie("haute_lancette", 0, 49., 0, 1., .98)] if i % 2 == 0 else ())
        if i % 2 == 0: s.nervure(arc(.72, 57.2, 58.7, .5, 4), .22, 0, .18); [s.nervure([(x, 48.6), (x, 57.2)], .24, 0, .22) for x in (-1.3, 1.3)]; [s.boite((x, 0, 60.9), (.2, .5, .6), T_SALE, "orne", dessous=False) for x in np.linspace(-1.35, 1.35, 5)]
        s.fin()
    for x in (1, -1):                                                # clochetons ajourés aux angles
        for y in (1, -1):
            u, v = c + x * 3.7, y * 3.7; s.etages([(46.6, poly(u, v, 1.35, 8, pi / 8)), (48.5, poly(u, v, 1.35, 8, pi / 8)), (48.6, poly(u, v, 1.2, 8, pi / 8))], T, "orne", (False, True)); [s.barre((*p, 48.6), (*p, 54.4), .26, T, "orne") for p in poly(u, v, 1.05, 8, pi / 8)]; s.etages([(54., poly(u, v, 1.18, 8, pi / 8)), (55.1, poly(u, v, 1.22, 8, pi / 8)), (55.35, poly(u, v, 1.42, 8, pi / 8)), (55.55, poly(u, v, 1.42, 8, pi / 8))], T_SALE, "orne", (True, True)); fleche_octogone(s, u, v, 55.55, 61.6, 1.2, T, "orne", 3, k=.8); s.etages([(48.6, poly(u, v, .45, 6)), (54.2, poly(u, v, .45, 6))], T_GRIS * .7, "orne")
    for y in (1, -1): s.pinacle(-31.45, y * 5.2, 46.6, 6.3, 1.3)
    fleche_octogone(s, c, 0, 62.25, 95.2, 4.36 / cos(pi / 8), T_SALE, "tuffeau", 13); s.copie("fleuron", (c, 0, 94.3), 0, (1.7, 1.7, 1.8)); r = lambda z: (96.3 - z) * .128; [s.larmier(O(r(z)), z, .12, .3) for z in (77.6,)]
    for i in range(4):                                               # lucarnes au pied de la flèche
        a = i * pi / 2; s.face(c + 4.55 * cos(a), 4.55 * sin(a), a); s.mur([(-1.15, 62.25), (1.15, 62.25), (1.15, 66.4), (-1.15, 66.4)], [s.baie("lancette", 0, 62.7, 0, 1.05, .66)]); gable(s, 1.35, 66.3, 69.6, 0, .12, fleur=.55, trou=False, crochets=3); [s.faces([(e * 1.15, 0, 62.25), (e * 1.15, 1.6, 62.25), (e * 1.15, 1.6, 66.4), (e * 1.15, 0, 66.4)], [(0, 1, 2, 3)], T) for e in (1, -1)]; [s.faces([(e * 1.35, 0, 66.3), (0, 0, 69.6), (0, 1.6, 69.6), (e * 1.35, 1.6, 66.3)], [(0, 1, 2, 3)], T_GRIS, "orne") for e in (1, -1)]; s.fin()


def travee_nic(s, L, zb, zg=22.1, haut=True):                        # deux lancettes, deux petites baies, corniche à modillons, balustrade
    s.mur(rect(-L / 2, L / 2, zb, 12.9), (), GRANIT, y=-.12); s.faces([(-L / 2, -.12, 12.9), (L / 2, -.12, 12.9), (L / 2, 0, 13.05), (-L / 2, 0, 13.05)], [(0, 1, 2, 3)], T_GRIS, "orne"); x = L * .20; Q = [s.baie("lancette", e * x, 13.9, 0, 1.05, .93) for e in (1, -1)] + ([s.baie("petite", e * x, 20., 0, .95, .82) for e in (1, -1)] if haut else []); s.mur(rect(-L / 2, L / 2, 12.9, zg), Q); s.nervure([(0, 13.3), (0, 18.2)], .24, 0, .2)
    s.bandeau(-L / 2, L / 2, zg, .35, .55); s.garde_corps([(-L / 2, -.2), (L / 2, -.2)], zg, 1.05, "quadri")


def nicolas():
    s = Eglise("saint_nicolas", 355243.9 - 354500, 6689422.45 - 6688350, 88.9, SOL_N); clocher(s); f = lambda u, k, e: [(u, 0, 46.12), (u, e * 4.78, 38.15), (u, e * 4.78, 36.6), (u, e * 5.6, 36.6)][k]
    for e in (1, -1):
        for a, b in ((-29.6, 0.), (0., 16.9)): [s.faces([f(a, k, e), f(a, k + 1, e), f(b, k + 1, e), f(b, k, e)][::e], [(0, 1, 2, 3)], q, m) for k, q, m in ((0, ARDOISE, "ardoise"), (1, PLOMB * .8, "plomb"), (2, T_GRIS, "orne"))]
        g = lambda v, k: [(0, v, 46.12), (e * 4.78, v, 38.15), (e * 4.78, v, 36.6), (e * 5.6, v, 36.6)][k]
        for a, b in ((-14.2, 0.), (0., 14.2)): [s.faces([g(b, k), g(b, k + 1), g(a, k + 1), g(a, k)][::e], [(0, 1, 2, 3)], q, m) for k, q, m in ((0, ARDOISE, "ardoise"), (1, PLOMB * .8, "plomb"), (2, T_GRIS, "orne"))]
    s.poutre((-29.4, 0, 46.15), (16.9, 0, 46.15), .2, PLOMB, "plomb"); s.poutre((0, -14.2, 46.15), (0, 14.2, 46.15), .2, PLOMB, "plomb")
    # flèche de la croisée, en plomb
    s.etages([(44.6, poly(0, 0, 1.35, 8, pi / 8)), (47.2, poly(0, 0, 1.2, 8, pi / 8)), (47.4, poly(0, 0, 1.45, 8, pi / 8)), (47.6, poly(0, 0, 1.0, 8, pi / 8))], PLOMB, "plomb", (False, True)); [s.barre((*p, 47.6), (*p, 51.6), .2, PLOMB, "plomb") for p in poly(0, 0, .95, 8, pi / 8)]; s.etages([(47.6, poly(0, 0, .4, 6)), (51.8, poly(0, 0, .4, 6))], PLOMB * .4, "plomb"); s.etages([(51.4, poly(0, 0, 1.1, 8, pi / 8)), (52., poly(0, 0, 1.2, 8, pi / 8)), (52.9, poly(0, 0, 1.75, 8, pi / 8)), (53.05, poly(0, 0, 1.6, 8, pi / 8))], PLOMB, "plomb", (True, True)); fleche_octogone(s, 0, 0, 53., 65.4, .95, PLOMB, "plomb", 6, k=.7); s.barre((0, 0, 65.), (0, 0, 66.), .08, PLOMB, "plomb"); s.barre((0, -.35, 65.6), (0, .35, 65.6), .08, PLOMB, "plomb")
    X = (-29.6, -24.2, -19.5, -14.75, -9.95, -5.3); Y = (5.3, 9.9, 15.2, 18.6)
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans(); vm = 14.25
        def contrefort(u, v0=13.15, v1=15.85, fl=True, zh=28.05):
            zb = pied(s, (u, e * v1)); r = lambda w: rect(u - .65, u + .65, v0, v1 + w); massif(s, [(zb, None), (12.9, decale(r(.25), .1)), (21.9, r(.2)), (zh, r(0))], (22.1, 25.7), T); batiere(s, u - .65, u + .65, v0, v1, zh, zh + .95); s.copie("fleuron", (u, v1 - .1, zh + .7), 0, (.55, .55, 1.)); massif(s, [(22., None), (32.3, rect(u - .5, u + .5, 8.5, 9.65))], (29.4, 32.3), T); s.pinacle(u, 9.05, 32.1, 3.2, 1.15)
            if fl: s.dans((u, 0, 0), pi / 2); s.arcboutant(5.4, 32.3, 8.6, 29.9, .6, 1.6, .6); s.arcboutant(9.6, 29., 13.2, 26.3, .6, 1.7, .6); s.fin()
        for X_, ch in ((X, 0), (Y, 1)):
            for i, (a, b) in enumerate(zip(X_, X_[1:])):
                L, c = b - a, (a + b) / 2; s.face(c, vm, "n"); travee_nic(s, L, pied(s, (a, e * vm), (b, e * vm))); s.fin(); s.face(c, 5.35, "n"); s.mur(rect(-L / 2, L / 2, 25.5, 36.5), [s.baie("claire", 0, 28.4, 0, 1.05, 1.02)] if L > 4 else ()); s.bandeau(-L / 2, L / 2, 36.6, .5, .6); s.fin()
                s.pan([(a, 5.35, 26.75), (b, 5.35, 26.75), (b, 9.75, 25.05), (a, 9.75, 25.05)][::-1]); s.faces([(a, 9.75, 25.05), (b, 9.75, 25.05), (b, 9.75, 22.4), (a, 9.75, 22.4)], [(0, 1, 2, 3)], T_GRIS); s.faces([(*p, 22.35) for p in rect(a, b, 9.7, 14.5)], [(0, 1, 2, 3)], PLOMB * .75, "plomb")
                if ch == 0: q = [(a + .6, 9.85, 23.), (c, 9.85, 25.), (b - .6, 9.85, 23.), (a + .6, 13.2, 23.), (c, 13.2, 25.), (b - .6, 13.2, 23.)]; s.pan([q[0], q[1], q[4], q[3]]); s.pan([q[1], q[2], q[5], q[4]]); s.pan([q[3], q[4], q[5], (b - .6, 13.2, 22.3), (a + .6, 13.2, 22.3)]); s.pan(q[:3])
                elif i < 2: s.pan([(a, 9.75, 23.4), (b, 9.75, 23.4), (b, 11.65, 25.7), (a, 11.65, 25.7)]); s.pan([(a, 11.65, 25.7), (b, 11.65, 25.7), (b, 13.75, 23.3), (a, 13.75, 23.3)])
                else: q = [(*p, 24.1) for p in rect(a + .1, b, 9., 13.4)]; m0, m1 = (c, 9.8, 27.), (c, 11.6, 27.); s.pan([q[0], q[1], m0]); s.pan([q[1], q[2], m1, m0]); s.pan([q[2], q[3], m1]); s.pan([q[3], q[0], m0, m1])
        for u in X[1:-1] + Y[1:3]: contrefort(u)
        contrefort(-30.2); s.dans((5.4, 9.05, 0), 0); s.arcboutant(.0, 32.9, 4.1, 29.2, .6, 1.4, .6); s.fin(); s.dans((-5.4, 9.05, 0), pi); s.arcboutant(.0, 32.4, 4.1, 29.7, .6, 1.4, .6); s.fin()
        # bras du transept : portail, arcature, grande rose, pignon
        zb = pied(s, (-4, e * 15), (4, e * 15)); s.face(0, 14.75, "n"); K = portail(s, 1.15, 16.4, 18.3, zb + .5, 16.2, 1.5, .85, 3, ROUGE, vitre=False, figures=False, statues=False); mur_porte(s, -4.4, 4.4, zb, 22.1, K); s.nervure(arc(1.15, 16.4, 18.3, 1., 5), .24, 0, .2); s.bandeau(-4.4, 4.4, 22.1, .4, .6); s.garde_corps([(-4.4, -.25), (4.4, -.25)], 22.1, 1.1)
        G = contour(3.4, 24.6, 30.6, 34.9, .4, 7); s.mur(rect(-4.4, 4.4, 22.1, 36.6), [G]); s.ruban(G, 0, contour(3.4, 24.6, 30.6, 34.9, .3, 7), .12, T, "orne"); s.ruban(contour(3.4, 24.6, 30.6, 34.9, .3, 7), .12, contour(3.4, 24.6, 30.6, 34.9, 0, 7), .7, T, "orne"); R = poly(0, 30.7, 2.95, 20); s.faces([(-3.8, 0, 24.6), (3.8, 0, 24.6), (3.4, .7, 24.7), (-3.4, .7, 24.7)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.mur(contour(3.4, 24.6, 30.6, 34.9, 0, 7), [R] + [s.baie("petite", x, 25., .7, 1., 1.15) for x in (-2.4, -1.2, 0, 1.2, 2.4)], T, "tuffeau", .7)
        s.mur(R, (), VERRE, "vitrail", 1.); s.ruban(R + R[:1], .7, poly(0, 30.7, 2.75, 20) + poly(0, 30.7, 2.75, 20)[:1], .98, T, "orne"); s.nervure(poly(0, 30.7, .62, 10), .2, .98, .2, ferme=True); [s.nervure([(.62 * cos(a), 30.7 + .62 * sin(a)), (1.75 * cos(a), 30.7 + 1.75 * sin(a))], .15, .98, .18) for a in np.arange(8) * pi / 4]; [s.nervure(poly(1.98 * cos(a), 30.7 + 1.98 * sin(a), .72, 8), .15, .98, .18, ferme=True, plat=True) for a in (np.arange(8) + .5) * pi / 4]
        s.bandeau(-4.4, 4.4, 36.6, .4, .6); s.garde_corps([(-4.4, -.2), (4.4, -.2)], 36.6, 1.1); s.dans((0, .5, 0)); gable(s, 5.05, 37.8, 47.2, 0, .3, trou=False, fleur=1.6, crochets=10); s.mur(rect(-5.1, 5.1, 36.4, 37.9), y=-.3); s.nervure(poly(0, 40.8, .9, 10), .2, -.3, .15, ferme=True); s.mur(poly(0, 40.8, .8, 10), (), NOIR * 1.4, "orne", -.32); s.fin(); s.fin()
        for x in (1, -1):
            r = lambda k: rect(min(x * 4.25, x * (6. - k)), max(x * 4.25, x * (6. - k)), 13.6, 16.5 - k); massif(s, [(zb, None), (12.9, decale(r(0), .2)), (22., r(0)), (36.5, r(.25)), (38.2, r(.45))], (13., 22.1, 29., 36.6, 38.2), T); s.pinacle(x * 5., 15.3, 38., 5.3, 1.7)
            s.face(x * 5.35, 9.7, "e" if x > 0 else "o"); s.mur(rect(-4.4, 4.4, 22.3, 36.5), [s.baie("claire", 0, 28.4, 0, 1.05, 1.02)]); s.bandeau(-4.4, 4.4, 36.6, .5, .6); s.fin()
        # façade des bas-côtés et tourelle d'angle
        zb = 9.
        s.face(-34.4, 11.5, "o"); K = portail(s, .85, 16.2, 17.7, 12.3, 15.9, 1.1, .7, 2, ROUGE, vitre=False, figures=False, statues=False); [s.boite((0, (-1.5 + .4 * i + 1.2) / 2, zb), (3.1, 2.7 - .4 * i, 2.1 + .3 * i), GRANIT, "tuffeau", dessous=False) for i in range(5)]; mur_porte(s, -1.9, 1.9, zb, 25.6, K, trous=[s.baie("petite", x, 22.6, 0, 1., 1.15) for x in (-1.3, -.43, .43, 1.3)]); s.nervure(arc(.85, 16.2, 17.7, .82, 5), .22, 0, .18); s.bandeau(-1.9, 1.9, 21.9, .35, .5); s.bandeau(-1.9, 1.9, 25.7, .3, .5); s.fin()
        s.face(-34.4, 7., "o"); s.mur(rect(-1.7, 1.7, zb, 25.6), [s.baie("lancette", 0, 13.6, 0, 1., 1.05)] + [s.baie("petite", x, 22.6, 0, 1., 1.15) for x in (-1.1, 0, 1.1)]); s.bandeau(-1.7, 1.7, 21.9, .35, .5); s.bandeau(-1.7, 1.7, 25.7, .3, .5); s.fin(); s.pan([(-34.2, 5.35, 26.2), (-29.6, 5.35, 26.2), (-29.6, 9.75, 25.5), (-34.2, 9.75, 25.5)][::-1]); s.faces([(-34.2, 9.75, 25.5), (-29.6, 9.75, 25.5), (-29.6, 9.75, 22.4), (-34.2, 9.75, 22.4)], [(0, 1, 2, 3)], T_GRIS); s.faces([(*p, 22.4) for p in rect(-34.2, -29.6, 9.7, 14.5)], [(0, 1, 2, 3)], PLOMB * .75, "plomb"); s.face(-32., 14.25, "n"); s.mur(rect(-2.4, 2.4, zb, 22.1)); s.bandeau(-2.4, 2.4, 22.1, .35, .55); s.fin()
        massif(s, [(zb, None), (12.9, rect(-36.4, -34., 8.35, 9.85)), (21.5, rect(-36.1, -34., 8.45, 9.75)), (29.3, rect(-35.2, -33.9, 8.45, 9.75))], (13., 21.6, 25.7, 29.4), T); s.pinacle(-34.6, 9.1, 29.2, 5.9, 1.3); zt = pied(s, (-34.6, e * 14.4)); O = lambda r: poly(-34.6, 14.35, r, 8, pi / 8); s.etages([(zt, O(2.15)), (12.8, O(2.15)), (13.1, O(1.95)), (25.4, O(1.95)), (25.7, O(2.25)), (25.95, O(2.25)), (26.1, O(1.72)), (29.6, O(1.72)), (29.95, O(2.12)), (30.1, O(2.12))], T, "tuffeau", (False, True)); fleche_octogone(s, -34.6, 14.35, 30.1, 37., 1.85, T_SALE, "orne", 5, k=.9); s.copie("fleuron", (-34.6, 14.35, 36.5), 0, (.7, .7, .9))
        for i in range(8): a = i * pi / 4; s.face(-34.6 + 1.62 * cos(a), 14.35 + 1.62 * sin(a), a); s.baie("petite", 0, 26.6, -.02, 1., 1.45); s.fin()
        s.fin()
    # abside à cinq pans, déambulatoire, arcs rayonnants, chapelles
    A = [(16.9, 5.35), (20.4, 4.35), (22.5, 1.75), (22.5, -1.75), (20.4, -4.35), (16.9, -5.35)]; I = [(16.9, 4.78), (20.1, 3.9), (21.75, 1.5), (21.75, -1.5), (20.1, -3.9), (16.9, -4.78)]; R = [(17.9, 9.5), (22.3, 6.8), (25.2, 2.6), (25.2, -2.6), (22.3, -6.8), (17.9, -9.5)]; O = [(17., 14.), (22., 14.), (27.2, 10.4), (31.5, 4.4)]; s.faces([(*p, 22.35) for p in O + [(x, -y) for x, y in O[::-1]]], [tuple(range(8))], PLOMB * .75, "plomb")
    for i in range(5):
        a, b = np.array(A[i]), np.array(A[i + 1]); L = np.hypot(*(b - a)); n = np.array([(a - b)[1], (b - a)[0]]) / L; s.face(*(a + b) / 2, math.atan2(n[1], n[0])); s.mur(rect(-L / 2, L / 2, 25.5, 36.5), [s.baie("claire", 0, 28.4, 0, .95, 1.02)]); s.bandeau(-L / 2, L / 2, 36.6, .5, .6); s.fin()
        s.pan([(16.9, 0, 46.12), (*I[i], 38.15), (*I[i + 1], 38.15)]); s.faces([(*I[i], 38.15), (*I[i], 36.6), (*I[i + 1], 36.6), (*I[i + 1], 38.15), (*A[i], 36.6), (*A[i + 1], 36.6)], [(0, 1, 2, 3), (1, 4, 5, 2)], PLOMB * .8, "plomb"); s.pan([(*A[i], 26.75), (*R[i], 25.3), (*R[i + 1], 25.3), (*A[i + 1], 26.75)]); s.faces([(*R[i], 25.3), (*R[i], 22.4), (*R[i + 1], 22.4), (*R[i + 1], 25.3)], [(0, 1, 2, 3)], T_GRIS)
    s.copie("fleuron", (16.9, 0, 46.), 0, (.8, .8, 2.))
    for (a, b, c, d) in (((21.6, 1.55), (25.9, 2.6), (29.6, 3.55), 2.6), ((20.4, 4.1), (23.4, 6.5), (26.1, 9.2), 2.8), ((18.2, 5.1), (19.4, 8.7), (20.5, 12.7), 2.5)):
        for e in (1, -1):
            p, q, o = (np.array([x, e * y]) for x, y in (a, b, c)); t = math.atan2(*(o - q)[::-1]); L = np.hypot(*(o - p)); m = np.hypot(*(q - p)); s.dans((*p, 0), t); s.arcboutant(.3, 32.3, m - .5, 30., .55, 1.6, .6); s.arcboutant(m + .5, 29., L, 26.4, .55, 1.5, .6); s.fin(); s.dans((*q, 0), t); massif(s, [(22., None), (32.3, rect(-.55, .55, -.45, .45))], (29.4, 32.3), T); s.pinacle(0, 0, 32.1, 3.3, 1.1); s.fin()
            s.dans((*o, 0), t); w = rect(0, d, -.62, .62); zb = min(s.sol(*(o + k * np.array([cos(t), sin(t)]))) for k in (0, d + .4)) - .5; massif(s, [(zb, None), (12.9, decale(rect(0, d + .2, -.62, .62), .1)), (22., rect(0, d + .2, -.62, .62)), (28., w)], (22.1, 25.6), T); s.dans((0, 0, 0), -pi / 2); batiere(s, -.62, .62, 0, d, 28., 28.95); s.fin(); s.copie("fleuron", (d - .1, 0, 28.7), 0, (.55, .55, 1.)); s.fin()
    def chapelle(P, toit, faite, zf, fen):                           # murs d'une chapelle, contreforts aux angles, balustrade, toit
        P = [np.array(p, float) for p in P]
        for i, (a, b) in enumerate(zip(P, P[1:])):
            L = np.hypot(*(b - a)); n = np.array([(a - b)[1], (b - a)[0]]) / L; zb = pied(s, a, b); s.face(*(a + b) / 2, math.atan2(n[1], n[0])); s.mur(rect(-L / 2, L / 2, zb, 13.2), (), GRANIT, y=-.12); s.faces([(-L / 2, -.12, 13.2), (L / 2, -.12, 13.2), (L / 2, 0, 13.35), (-L / 2, 0, 13.35)], [(0, 1, 2, 3)], T_GRIS, "orne"); g = L > 2.3; s.mur(rect(-L / 2, L / 2, 13.2, 22.1), [s.baie("abside", 0, 14.3, 0, min(.86, (L / 2 - .4) / 1.28), .84)] if g else ()); s.bandeau(-L / 2, L / 2, 22.1, .35, .55); s.garde_corps([(-L / 2, -.2), (L / 2, -.2)], 22.1, 1.05); s.fin()
        for a, b, c in zip(P, P[1:], P[2:]): d = (b - a) / np.hypot(*(b - a)) - (c - b) / np.hypot(*(c - b)); d = d if np.hypot(*d) > .15 else np.array([(a - c)[1], (c - a)[0]]); s.dans((*b, 0), math.atan2(d[1], d[0])); massif(s, [(pied(s, b), None), (13.2, rect(-.2, 1., -.42, .42)), (22., rect(-.2, .75, -.34, .34))], (13.3, 22.1), T); s.pinacle(.3, 0, 22.1, 2., .55); s.fin()
        s.faces([(*p, 22.3) for p in P], [tuple(range(len(P)))], PLOMB * .75, "plomb"); q = [(*p, 23.4) for p in toit]; k = len(q)
        if len(faite) == 1: [s.pan([q[i], q[(i + 1) % k], (*faite[0], zf)]) for i in range(k)]
        else: a, b = ((*p, zf) for p in faite); s.pan([q[0], a, b, q[1]]); [s.pan([q[i], b, q[i + 1]]) for i in range(1, k - 2)]; s.pan([q[k - 2], b, a, q[k - 1]]); s.pan([q[k - 1], a, q[0]])
        s.faces([(*p, z) for p in toit for z in (22.3, 23.4)], [(2 * i, 2 * ((i + 1) % k), 2 * ((i + 1) % k) + 1, 2 * i + 1) for i in range(k)], PLOMB * .6, "plomb")
    for e in (1, -1):
        sens = lambda L: L if e > 0 else L[::-1]; chapelle(sens([(18.6, e * 14.3), (21.9, e * 14.5), (24.9, e * 14.5), (27., e * 12.3), (27.2, e * 10.4)]), poly(23.1, e * 11., 3.55, 8, pi / 8), [(23.1, e * 11.)], 27.4, 1); chapelle(sens([(27.2, e * 10.2), (30.4, e * 9.7), (31.9, e * 7.2), (31.9, e * 4.4)]), poly(28., e * 6.6, 3.2, 8, pi / 8), [(28., e * 6.6)], 27.4, 1); s.copie("fleuron", (23.1, e * 11., 27.2), 0, (.5, .5, 1.2)); s.copie("fleuron", (28., e * 6.6, 27.2), 0, (.5, .5, 1.2))
    chapelle([(31.4, 3.85), (33.1, 3.85), (36.2, 3.85), (39.3, 3.85), (41.7, 1.75), (41.7, -1.75), (39.3, -3.85), (36.2, -3.85), (33.1, -3.85), (31.4, -3.85)], [(25.8, 3.), (38.4, 3.), (40.8, 1.35), (40.8, -1.35), (38.4, -3.), (25.8, -3.)], [(30.4, 0), (37.8, 0)], 27.45, 1); s.copie("fleuron", (37.8, 0, 27.3), 0, (.7, .7, 1.6)); return s


# ---- l'église Sainte-Croix : origine dans la nef, u vers le chevet (est), v vers le nord
SOL_X = sol((-18, -12, -6, 0, 6, 12, 18, 24, 30, 36), (-14, -10, 0, 10, 14), ((9.4, 9.5, 9.8, 10.1, 10.3, 10.5, 10.6, 10.3, 9.5, 8.7), (9.5, 9.6, 9.9, 10., 10.2, 10.4, 10.4, 10.2, 9.6, 8.8), (9.7, 10.4, 10., 9.8, 10., 10., 9.8, 9.6, 9.2, 8.8), (9.6, 9.8, 9.8, 9.7, 9.8, 9.6, 9.3, 9.1, 9., 9.), (9.6, 9.8, 9.7, 9.7, 9.6, 9.4, 9.2, 9.3, 9.4, 9.4)))
MOELLON, EMAIL = lin((148, 126, 106)), lin((222, 226, 222))


def pot(_): s = Eglise("pot"); s.boite((0, 0, 0), (.62, .62, .35), T_SALE, "orne", dessous=False); s.tour([(.16, .3), (.14, .5), (.36, .85), (.4, 1.1), (.2, 1.3), (.22, 1.42), (.0, 2.)], 6, T_SALE, "orne"); return s


def cadran(_):                                                       # cadran d'émail de 1 m de rayon : les heures, les aiguilles à dix heures dix
    s = Eglise("cadran"); s.mur(poly(0, 0, 1., 20), (), EMAIL, "orne", -.02); s.nervure(poly(0, 0, 1.06, 20), .14, 0, .1, T_GRIS, ferme=True, plat=True)
    def trait(a, r0, r1, l): d, q = np.array([sin(a), cos(a)]), np.array([cos(a), -sin(a)]) * l / 2; s.faces([(*(p[0], -.05), p[1]) for p in (d * r0 - q, d * r0 + q, d * r1 + q, d * r1 - q)], [(0, 1, 2, 3)], NOIR, "orne")
    [trait(k * pi / 6, .68, .92, .07) for k in range(12)]; trait(math.radians(305), -.1, .52, .08); trait(math.radians(60), -.14, .78, .06); return s


def ange(_):                                                         # ange de cuivre sonnant de la trompette, tourné vers +x, 1 m de haut
    s = Eglise("ange"); s.tour([(.17, 0), (.13, .3), (.09, .52), (.13, .72), (.05, .82)], 6, CUIVRE, "cuivre"); s.tour([(.0, .8), (.07, .87), (.06, .95), (0, 1.)], 5, CUIVRE, "cuivre"); s.tuyau([(.05, 0, .88), (.38, 0, 1.02), (.56, 0, 1.1)], (.015, .02, .075), CUIVRE_V, "cuivre", 5); s.barre((0, -.1, .7), (.3, -.02, .96), .05, CUIVRE, "cuivre")
    for e in (1, -1): s.faces([(-.06, e * .04, .75), (-.16, e * .32, 1.02), (-.24, e * .36, .62), (-.14, e * .12, .34)], [(0, 1, 2, 3)], CUIVRE_V, "cuivre")
    return s


MODELES.update(pot=pot, cadran=cadran, ange=ange)


def niche_cintree(s, x, z, a, h, fig=1.):                            # niche et sa statue ; rend le contour à percer
    K = [(x + p, q) for p, q in contour(a, z, z + h - a, z + h, 0, 3)]; s.ruban(K, 0, K, .42, T_SALE, "orne"); s.mur(K, (), T_GRIS, "orne", .42); s.nervure([(x + p, q) for p, q in arc(a, z + h - a, z + h, .12, 3)], .16, 0, .1); s.boite((x, -.06, z - .3), (2 * a + .3, .3, .3), T_SALE, "orne"); s.copie("statue", (x, .12, z + .1), 0, (h * .8 * fig,) * 3); return K


def pilastre(s, x, z0, z1, l=.75, d=.18): s.boite((x, -d / 2 + .02, z0), (l, d, z1 - z0), T, "orne", dessous=False); s.boite((x, -d / 2, z0), (l + .16, d + .12, .5), T_SALE, "orne", dessous=False); s.boite((x, -d / 2, z1 - .55), (l, d + .06, .55), T_SALE, "orne", evase=(1.22, 1.6))


def corniche(s, x0, x1, z, d, h, retour=0.):                         # profil classique : architrave, frise, larmier saillant ; z : le dessus
    R = ((0, -h), (.12, -h), (.12, -h * .74), (.05, -h * .7), (.05, -h * .36), (d * .45, -h * .22), (d, -h * .16), (d, 0), (0, d * .12)); [s.faces([(x0 - p * retour, -p, z + a), (x1 + p * retour, -p, z + a), (x1 + q * retour, -q, z + b), (x0 - q * retour, -q, z + b)], [(0, 1, 2, 3)], T_SALE, "orne") for (p, a), (q, b) in zip(R, R[1:])]


def fronton_cintre(s, a, z0, z1, d, prof=.6, n=9, col=T):            # tympan sous un arc de cercle, archivolte saillante, dos fermé à la profondeur prof
    K = arc(a, z0, z1, 0, n // 2); K2 = arc(a, z0, z1, -.42, n // 2); s.mur(K + [(-a, z0 - .05), (a, z0 - .05)], (), col, "tuffeau", .0); s.ruban(K, -d, K, prof, T_GRIS, "orne"); s.ruban(K2, -d * .55, K, -d, T_SALE, "orne"); s.ruban(K2, 0, K2, -d * .55, T_SALE, "orne")


def croix():
    s = Eglise("sainte_croix", 355523. - 354500, 6689388.19 - 6688350, 3.8, SOL_X); zb = 9.
    # façade, ordre inférieur
    s.face(-12.65, 0, "o"); P = contour(1.45, 9.9, 14.35, 15.8, 0, 6); N = [niche_cintree(s, e * 4.25, 12.5, .55, 2.6) for e in (1, -1)]; s.mur(rect(-9.2, 9.2, zb, 19.2), [P] + N); s.ruban(P, 0, P, .75, T, "orne"); s.mur(P, (), BRUN * .42, "bois", .75); s.nervure(arc(1.45, 14.35, 15.8, .2, 6), .34, 0, .16); s.boite((0, .7, 14.1), (2.9, .16, .3), BRUN * .32, "bois"); s.boite((0, .7, 9.9), (.1, .14, 5.8), BRUN * .3, "bois"); [s.boite((e * x, .72, z), (.95, .1, h), BRUN * .5, "bois") for e in (1, -1) for x in (.75,) for z, h in ((10.3, 1.1), (11.7, 2.1))]; s.boite((0, .2, zb), (3.2, 1.9, .9), GRANIT, "tuffeau", dessous=False)
    for e in (1, -1):
        s.boite((e * 6., -.1, zb), (6.5, .34, 1.7), GRANIT, "tuffeau", dessous=False); [pilastre(s, e * x, 10.7, 17.7) for x in (3.15, 5.75, 6.9, 8.75)]; s.boite((e * 2.2, -.62, zb), (1.15, 1.3, 1.9), GRANIT, "tuffeau", dessous=False); s.dans((e * 2.2, -.62, 0)); s.tour([(.56, 10.9), (.56, 11.1), (.45, 11.25), (.43, 13.2), (.37, 17.), (.47, 17.15), (.42, 17.3), (.55, 17.5)], 10, T_SALE, "orne"); s.fin(); s.boite((e * 2.2, -.62, 17.5), (1.1, 1.1, .2), T_SALE, "orne")
        [s.faces([(e * 4.25 + x, y, z) for x, y, z in ((-.85, -.22, 15.55), (.85, -.22, 15.55), (0, -.22, 16.15), (-.85, 0, 15.55), (.85, 0, 15.55), (0, 0, 16.15))], [(0, 1, 2), (1, 4, 5, 2), (3, 0, 2, 5), (3, 4, 1, 0)], T_SALE, "orne")]
    s.boite((0, -.02, 16.15), (2.6, .12, 1.0), T_SALE, "orne"); corniche(s, -9.2, 9.2, 19.25, .85, 1.55, 1.); [s.boite((x, -.42, 18.72), (.26, .62, .22), T, "orne") for x in np.linspace(-9., 9., 25)]; s.boite((0, -.62, 17.7), (5.6, 1.05, 1.4), T, "orne"); [s.mur(poly(x, 18.35, .22, 8), (), T_GRIS, "orne", -1.17) for x in (-2.2, -1.1, 0, 1.1, 2.2)]
    s.faces([(-3.25, -1.45, 19.05), (3.25, -1.45, 19.05), (3.25, -1.45, 19.3), (0, -1.45, 20.95), (-3.25, -1.45, 19.3), (-3.25, 0, 19.05), (3.25, 0, 19.05), (3.25, 0, 19.3), (0, 0, 20.95), (-3.25, 0, 19.3)], [(1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0), (0, 5, 6, 1), (0, 1, 2, 4)], T_SALE, "orne"); s.faces([(-2.5, -1.35, 19.4), (2.5, -1.35, 19.4), (0, -1.35, 20.62)], [(0, 1, 2)], T_GRIS, "orne"); s.nervure([(2.95, 19.35), (0, 20.8), (-2.95, 19.35)], .24, -1.44, .1)
    # attique, second ordre, ailerons, fronton cintré
    s.mur(rect(-9.2, 9.2, 19.2, 20.75), y=.05); corniche(s, -9.2, 9.2, 21., .2, .3, 1.); s.faces([(-9.2, .05, 21.), (9.2, .05, 21.), (9.2, 1., 21.), (-9.2, 1., 21.)], [(0, 1, 2, 3)], T_GRIS, "orne"); F = contour(1.15, 21.9, 25.3, 26.45, 0, 6); N = [niche_cintree(s, e * 3.15, 23.2, .55, 2.5) for e in (1, -1)]; s.mur(rect(-5.7, 5.7, 21., 28.3), [F] + N); s.ruban(F, 0, F, .5, T, "orne"); s.mur(F, (), VERRE, "vitrail", .5); [s.nervure([(x, 21.9), (x, 26.2)], .08, .5, .1, NOIR * 1.6, plat=True) for x in (-.4, .4)]; [s.nervure([(-1.15, z), (1.15, z)], .08, .5, .1, NOIR * 1.6, plat=True) for z in (23., 24.1, 25.2)]; s.nervure(contour(1.15, 21.9, 25.3, 26.45, .16, 6), .26, 0, .12)
    for e in (1, -1):
        [pilastre(s, e * x, 21.1, 27.2, .6, .2) for x in (1.95, 4.4, 5.35)]; q = [(e * (5.7 + 2.7 * t), 26.3 - 5.0 * (1 - (1 - t) ** 2.2)) for t in np.linspace(0, 1, 6)]; W = [(e * 5.7, 21.)] + [(e * 8.4, 21.)] + q[::-1]; s.mur(W[:: e], (), T, "tuffeau", .15); s.ruban(q, .05, q, 1.1, T_SALE, "orne"); s.dans((0, 0, 0)); s.nervure(q, .3, .15, .15); s.fin()
        s.mur([(x * e, z) for x, z in ((5.7, 21.), (9.2, 21.), (9.2, 22.4), (5.7, 25.6))][:: e], (), T_GRIS, "tuffeau", 1.12); s.boite((e * 8.7, .55, 21.), (1.05, 1.05, 2.9), T, "tuffeau", dessous=False); s.boite((e * 8.7, .55, 23.75), (1.3, 1.3, .28), T_SALE, "orne"); s.dans((e * 8.7, .55, 24.)); s.tour([(.2, 0), (.2, .12), (.42, .3), (.55, .62), (.42, .98), (0, 1.17)], 8, T_SALE, "orne"); s.fin()
    corniche(s, -5.75, 5.75, 28.35, .55, 1.2, 1.); s.dans((0, .0, 0)); fronton_cintre(s, 6.3, 28.35, 31.25, .5, 1.2, 13); s.fin(); s.mur(poly(0, 29.5, .75, 10), (), T_GRIS, "orne", -.2); s.nervure(poly(0, 29.5, .8, 10), .22, -.02, .25, ferme=True); s.fin()
    s.faces([(-12.6, -5.7, 28.3), (-12.6, 5.7, 28.3), (-11.4, 5.7, 28.3), (-11.4, -5.7, 28.3)], [(0, 1, 2, 3)], T_GRIS, "orne")
    # corps derrière la façade, tourelle d'escalier, étage des cloches
    for v, w, zz in ((9.2, "n", 21.7), (-9.2, "s", 23.55)): s.face(-9.8, v, w); s.mur(rect(-2.85, 2.95, zb, zz)); pilastre(s, -2.3 if v < 0 else 2.3, 10.7, 17.7); corniche(s, -2.85, 2.95, 19.25, .5, 1.2); s.fin()
    s.pan([(-12., 5., 26.3), (-6.9, 5., 26.3), (-6.9, 9.3, 21.6), (-12., 9.3, 21.6)][::-1]); s.pan([(-12., -5., 24.35), (-6.9, -5., 24.35), (-6.9, -9.3, 23.55), (-12., -9.3, 23.55)]); s.dans((-11.1, -5.75, 0)); s.tour([(1.35, 21.), (1.35, 31.2), (1.5, 31.35), (1.5, 31.6), (1.1, 32.4), (.5, 32.95), (0, 33.05)], 10, T_SALE, "tuffeau"); s.fin(); s.etages([(20.9, rect(-13., -11., 5., 6.35)), (31.9, rect(-12.9, -11., 5., 6.3))], T, "tuffeau", (False, True)); s.etages([(20.9, rect(-5.7, -4.4, 4.6, 6.3)), (32.3, rect(-5.7, -4.5, 4.6, 6.2)), (36.5, rect(-5.7, -5., 4.6, 5.2))], T, "tuffeau"); s.etages([(20.9, rect(-5.7, -4.4, -6.3, -4.6)), (32.3, rect(-5.7, -4.5, -6.2, -4.6)), (36.5, rect(-5.7, -5., -5.2, -4.6))], T, "tuffeau")
    c = -8.55; H = 5.15
    for w, u, v, L in (("o", -12.35, 0, H), ("e", -4.75, 0, H), ("s", c, -H, 3.8), ("n", c, H, 3.8)):
        s.face(u, v, w); f = w == "o"; z0 = 28.3 if f else 20.; Q = [s.baie("louvre_c", 0, 31.6, 0)]; Q += [niche_cintree(s, e * 3.35, 32.2, .5, 2.2) for e in (1, -1)] if f else []; s.mur(rect(-L, L, z0, 37.), Q); [pilastre(s, e * x, 31.4, 36.6, .5, .16) for e in (1, -1) for x in ((1.6, 2.3, 4.7) if f else (2.2, 3.4))]; s.bandeau(-L, L, 31.4, .2, .35); corniche(s, -L, L, 37.45, .5, .85, 1.)
        for e in (1, -1): x = e * 1.95 if not f else e * 2.0; s.poutre((x, -.24, 33.2), (x, -.24, 34.8), .08, NOIR, "orne"); s.poutre((x - .3, -.24, 34.2), (x + .3, -.24, 34.2), .08, NOIR, "orne")
        if f: s.copie("statue", (0, -.35, 31.7), 0, (2.1, 2.1, 2.1))
        s.fin()
    s.faces([(*p, 37.42) for p in rect(-12.8, -4.3, -5.6, 5.6)], [(0, 1, 2, 3)], T_GRIS, "orne"); [s.copie("pot", (u, v, 37.45), 0, (1.05, 1.05, 1.08)) for u in (-12., -5.1) for v in (-4.75, 4.75)]
    # étage de l'horloge : une croix à quatre frontons cintrés
    s.etages([(37.4, rect(-12.75, -4.35, -3.1, 3.1)), (38.85, rect(-12.75, -4.35, -3.1, 3.1)), (38.9, rect(-13., -4.1, -3.35, 3.35)), (39.1, rect(-13., -4.1, -3.35, 3.35)), (39.2, rect(-12.55, -4.55, -2.6, 2.6)), (42.5, rect(-12.55, -4.55, -2.5, 2.5))], T, "tuffeau")
    for u, v, w, a, pr in ((-12.55, 0, "o", 2.45, 2.6), (-4.55, 0, "e", 2.45, 2.6), (c, -2.5, "s", 2.15, 2.4), (c, 2.5, "n", 2.15, 2.4)):
        s.face(u, v, w); s.dans((0, -.02, 0)); fronton_cintre(s, a, 42.5, 44.85, .32, pr); s.fin(); [pilastre(s, e * (a - .3), 39.2, 42.2, .5, .16) for e in (1, -1)]; [s.bandeau(x0, x1, 42.55, .28, .3) for x0, x1 in ((-a - .1, -1.15), (1.15, a + .1))]; s.copie("cadran", (0, -.1, 42.9), 0, (1.12, 1., 1.12)); s.fin()
    s.faces([(*p, 42.5) for p in rect(-12.5, -4.6, -2.5, 2.5)], [(0, 1, 2, 3)], T_GRIS, "orne")
    # tambour, lanterne de cuivre, anges, dôme
    s.dans((c, 0, 0)); s.tour([(2.05, 42.5), (2.05, 46.2), (2.4, 46.4), (2.4, 46.75), (1.4, 46.85)], 16, T_GRIS, "orne"); s.tour([(.95, 46.8), (.95, 50.4)], 8, CUIVRE * .35, "cuivre")
    for i in range(8):
        a = (i + .5) * pi / 4; b = i * pi / 4; s.barre((1.62 * cos(a), 1.62 * sin(a), 46.8), (1.62 * cos(a), 1.62 * sin(a), 49.9), .3, CUIVRE, "cuivre"); s.copie("ange", (2.05 * cos(a), 2.05 * sin(a), 46.95), a, (2.1, 2.1, 2.1)); s.face(1.62 * cos(b), 1.62 * sin(b), b); K = arc(.42, 49., 49.45, 0, 2); s.mur([(-.64, 50.4), (-.64, 48.9)] + K[::-1] + [(.64, 48.9), (.64, 50.4)], (), CUIVRE, "cuivre"); s.faces([(-.72, -.32, 50.45), (.72, -.32, 50.45), (0, -.42, 51.75), (0, .3, 51.6), (-.72, .1, 50.45), (.72, .1, 50.45)], [(0, 1, 2), (1, 5, 3, 2), (4, 0, 2, 3)], CUIVRE_V * .75, "cuivre"); s.boite((0, -.4, 51.6), (.14, .14, .4), CUIVRE, "cuivre", evase=(.2, .2)); s.fin()
    s.tour([(1.7, 50.3), (1.95, 50.6), (1.95, 50.9), (1.85, 51.1), (1.75, 51.75), (1.3, 52.35), (.55, 52.75), (.16, 52.95), (.2, 53.15), (0, 53.4)], 16, CUIVRE, "cuivre"); s.barre((0, 0, 53.2), (0, 0, 54.3), .08, CUIVRE_V, "cuivre"); s.barre((0, -.32, 53.9), (0, .32, 53.9), .08, CUIVRE_V, "cuivre"); s.fin()
    # nef de moellon, toit d'ardoise à deux pans, chœur et abside, absidiole
    for e in (1, -1):
        f = lambda u, k: [(u, 0, 31.27), (u, e * 10.5, 20.75 if u > 20 and e > 0 else 21.45), (u, e * 12.25, 20. if u > 20 and e > 0 else 20.4)][k]; [s.pan([f(a, k), f(a, k + 1), f(b, k + 1), f(b, k)][::e]) for k in (0, 1) for a, b in ((-4.6 if k == 0 else -6.95, 14.), (14., 20.2))]; s.pan([(-6.95, e * 5.1, 26.5), (-6.95, e * 10.5, 21.45), (-4.6, e * 10.5, 21.45), (-4.6, e * 5.1, 26.5)][::e]); s.miroir(0) if e < 0 else s.dans(); zs = pied(s, (-6.9, e * 12), (20.1, e * 12))
        s.face(6.6, 12., "n"); s.mur(rect(-13.5, 13.5, zs, 20.35), [s.baie("plein", x, 13.6, 0, 1.05, 1.) for x in (-10.1, -3.4, 3.4, 10.1)], MOELLON, "moellon"); s.bandeau(-13.5, 13.5, 20.35, .25, .35, col=T_GRIS); [s.boite((x, -.35, zs), (1., .75, 9.2), MOELLON, "moellon", dessous=False, evase=(1, .55)) for x in (-6.75, 0, 6.75)]; s.fin()
        for u, w, k in ((-6.9, "o", 1), (20.15, "e", -1)): s.face(u, 0, w); m = -1 if w == "o" else 1; s.mur([(m * x, z) for x, z in ((5.1, zs), (12., zs), (12., 20.4), (10.5, 21.4), (5.1, 26.4))], (), MOELLON, "moellon"); s.fin()
        zs = pied(s, (20.2, e * 5.4), (28.5, e * 5.4)); s.face(24.35, 5.4, "n"); s.mur(rect(-4.2, 4.2, zs, 26.1), [s.baie("plein", x, 19.6, 0, 1.05, 1.02) for x in (-1.9, 1.9)], T_SALE); s.bandeau(-4.2, 4.2, 26.35, .3, .5); s.fin(); s.pan([(20.2, 0, 31.27), (20.2, 5.5, 26.1), (28.45, 5.5, 26.1), (25.9, 0, 31.27)]); [s.copie("pot", (u, 5.35, 26.35), 0, (1., 1., 1.5)) for u in (23.8, 27.9)]; s.etages([(zs, rect(23.2, 24.4, 5.3, 6.3)), (24.5, rect(23.3, 24.3, 5.3, 5.8))], T_SALE, "tuffeau", (False, True)); s.fin()
    A = [(28.45, 5.45), (30.85, 2.3), (30.85, -2.3), (28.45, -5.45)]
    for a, b in zip(A, A[1:]):
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)); n = np.array([(a - b)[1], (b - a)[0]]) / L; s.face(*(a + b) / 2, math.atan2(n[1], n[0])); s.mur(rect(-L / 2, L / 2, pied(s, a, b), 26.1), [s.baie("plein", 0, 19.6, 0, 1.05, 1.02)], T_SALE); s.bandeau(-L / 2, L / 2, 26.35, .3, .5); s.fin(); s.pan([(25.9, 0, 31.27), (*a, 26.1), (*b, 26.1)])
    s.poutre((-4.6, 0, 31.28), (25.9, 0, 31.28), .22, PLOMB, "plomb"); B_ = [(20.15, 12.), (21.6, 11.6), (22.9, 10.4), (23.9, 8.8), (24.6, 7.1), (24.8, 5.4)]
    for a, b in zip(B_[::-1], B_[::-1][1:]): zs = pied(s, a, b); s.faces([(*a, zs), (*b, zs), (*b, 15.7), (*a, 15.7)], [(0, 1, 2, 3)][::1], MOELLON, "moellon"); s.pan([(*a, 15.65), (*b, 15.65), (20.15, 6.2, 17.5)])
    return s


# ---- sortie
def copies(f):                                                       # remplace chaque modèle par ses copies, une nappe par église et par modèle
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); C = bytearray(b[28 + n:]); ex = "EXT_mesh_gpu_instancing"; racine = J["scenes"][0]["nodes"]; morts = set()
    def acc(a, ty): d = np.asarray(a, "<f4").tobytes(); J["bufferViews"].append({"buffer": 0, "byteOffset": len(C), "byteLength": len(d)}); C.extend(d); J["accessors"].append({"bufferView": len(J["bufferViews"]) - 1, "componentType": 5126, "count": len(a), "type": ty}); return len(J["accessors"]) - 1
    for (eg, nom), M in COPIES.items():
        i = next(k for k, x in enumerate(J["nodes"]) if x["name"] == nom); x = J["nodes"][i]; c, e = np.array(x["translation"]), x["scale"][0]; morts.add(i); t, r, h = [], [], []
        for m in M: k = np.linalg.norm(m[:3, :3], axis=0); a = math.atan2(m[1, 0], m[0, 0]); w = np.array([k[0], k[2], k[1]]) * c; t.append((m[0, 3] + w[0] * cos(a) + w[2] * sin(a), m[2, 3] + w[1], -m[1, 3] - w[0] * sin(a) + w[2] * cos(a))); r.append((0, sin(a / 2), 0, cos(a / 2))); h.append(np.array([k[0], k[2], k[1]]) * e)
        J["nodes"].append({"name": f"{eg}_{nom}", "mesh": x["mesh"], "extensions": {ex: {"attributes": dict(TRANSLATION=acc(t, "VEC3"), ROTATION=acc(r, "VEC4"), SCALE=acc(h, "VEC3"))}}}); racine.append(len(J["nodes"]) - 1)
    J["nodes"] = [J["nodes"][k] for k in racine if k not in morts]; J["scenes"][0]["nodes"] = list(range(len(J["nodes"]))); J["extensionsUsed"] = sorted({*J["extensionsUsed"], ex}); J["extensionsRequired"] = sorted({*J["extensionsRequired"], ex}); J["buffers"] = [{"byteLength": len(C)}]; t = json.dumps(J, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(C)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(C), b"BIN\0") + C)


FAIRE = dict(cathedrale=cathedrale, nicolas=nicolas, croix=croix)
M = "BATIMENT0000000302931"
FICHE = dict(
    cathedrale=dict(source="Position, toits, tours, contreforts et arcs-boutants : LiDAR HD 2024. Dessin des baies, portails et balustrades : photos de rue Panoramax (Etalab 2.0) et photo aérienne IGN. Le LiDAR porte les échafaudages du chantier d'après l'incendie de 2020 (transept sud, chœur nord et sud) : ils ne sont pas modelés. La façade centrale était couverte d'échafaudages sur les photos. Supposé, non mesuré : travée centrale de la façade : dessin du portail, du gâble et du remplage de la grande verrière ; façade et portail du transept sud, copiés du nord ; bas des murs du chœur au sud, caché par l'annexe ; statues, figures des voussures et vitraux, évoqués ; remplage exact des baies.", masque=[M + k for k in ("846", "847", "848", "849", "850")]),
    saint_nicolas=dict(source="Position, toits, tour, flèche, contreforts et arcs-boutants : LiDAR HD 2024. Dessin des façades, des baies et du chevet : photos de rue Panoramax (Etalab 2.0). Supposé, non mesuré : façade ouest et bras ouest du transept, copiés de l'est ; baies du clair-étage, vues de loin ; faces est, ouest et nord du clocher, d'après la face sud ; sculptures et vitraux, évoqués.", masque=[M + k for k in ("851", "852", "853", "854")]),
    sainte_croix=dict(source="Position, toits, façade et beffroi : LiDAR HD 2024. Dessin de la façade, de l'horloge et des anges : photos de rue Panoramax (Etalab 2.0). Supposé, non mesuré : baies et contreforts de la nef et du chœur : ni le LiDAR ni les photos ne les montrent ; nombre exact des anges (huit) et leur pose ; faces nord, sud et est du beffroi, d'après la face ouest ; l'heure des cadrans.", masque=[M + "256"]))

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); mats = matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or 'tout' in voulu: s = f().elague(); N[s.nom] = (s.pose(mats), s)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_eglises.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/eglises_essai.glb"
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_eglises.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
