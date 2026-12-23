"""Les emblèmes de l'essai, modelés d'après le LiDAR (cotes), la photo aérienne (place, orientation) et les photos de rue (forme, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_emblemes.py -- essai
Sortie : data/jumeau/ile/<cadre>/emblemes.glb, en repère local (x est, y nord, z altitude), un objet par emblème, posé par son point d'ancrage.
La couleur est aux sommets (peinture passée, rouille), multipliée par trois petites textures dessinées ici (coulures, lames de bois, grain), à 4 m la répétition."""
import math, os, struct, sys, time
import bpy, numpy as np

t0 = time.time(); R_ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); CADRE = (sys.argv[sys.argv.index("--") + 1:] or ["essai"])[0]
S_ = f"{R_}/data/jumeau/ile/{CADRE}/"; MAT = {"peinture": (.78, .0), "laque": (.35, 0), "metal": (.42, .75), "mat": (.92, 0), "bois": (.78, 0), "toile": (.85, 0), "verre": (.12, .1)}; rnd = np.random.default_rng(2)
lin = lambda c: np.where(np.asarray(c, float) / 255 <= .04045, np.asarray(c, float) / 255 / 12.92, ((np.asarray(c, float) / 255 + .055) / 1.055) ** 2.4)
JAUNE, ROUILLE, BRUN, BETON, NOIR, ACIER = (240, 212, 98), (118, 62, 38), (86, 60, 50), (158, 152, 141), (34, 34, 36), (120, 122, 122); CORTEN = (124, 66, 46)


def mnt():                                                           # le relief à 0,5 m, un GeoTIFF sans compression : on lit l'en-tête à la main
    f = f"{R_}/data/jumeau/ile/MNT.tif"; b = open(f, "rb").read(20000); n = struct.unpack("<H", b[8:10])[0]; T = {}
    for k in range(n): t, ty, c, v = struct.unpack("<HHII", b[10 + 12 * k:22 + 12 * k]); T[t] = (ty, c, v if not (ty == 3 and c == 1) else v & 65535)
    ty, c, o = T[273]; o = o if c == 1 else struct.unpack("<I", b[o:o + 4])[0]; w, h = T[256][2], T[257][2]; a = np.memmap(f, "<f4", "r", offset=o, shape=(h, w))
    return lambda x, y: float(a[int(np.clip((689000 - 0 + 6000000 - (y + 6688350)) * 2, 0, h - 1)), int(np.clip((x + 354500 - 354000) * 2, 0, w - 1))])


def grain(P, e, g=0):                                                # bruit lisse dans l'espace, 0..1
    P = np.asarray(P, float) / e + g * 17.3; i = np.floor(P).astype(int); f = P - i; f = f * f * (3 - 2 * f); r = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2 & 1]); q = i + d; h = np.sin(q @ np.array([12.9898, 78.233, 37.719])) * 43758.5453; r = r + (h - np.floor(h)) * np.prod(np.where(d, f, 1 - f), axis=1)
    return r


def textures():                                                      # trois images de 512 px qui se raccordent, presque blanches : elles multiplient la couleur des sommets
    N = 512; g = np.random.default_rng(1)
    def b(py, px, n=1.):                                             # bruit périodique, py × px mailles
        a = g.random((py, px)); y, x = np.arange(N) * py / N, np.arange(N) * px / N; i, j = y.astype(int), x.astype(int); f, e = (y - i)[:, None], (x - j)[None]; f, e = f * f * (3 - 2 * f), e * e * (3 - 2 * e); i2, j2 = (i + 1) % py, (j + 1) % px; return a[i][:, j] * (1 - f) * (1 - e) + a[i][:, j2] * (1 - f) * e + a[i2][:, j] * f * (1 - e) + a[i2][:, j2] * f * e
    s = lambda x, a, c: np.clip((x - a) / (c - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (c - a), 0, 1)); T = {}
    cou = .5 * b(3, 40) + .3 * b(5, 90) + .2 * b(9, 170); tac = .5 * b(6, 6) + .3 * b(14, 14) + .2 * b(34, 34); pt = .6 * b(48, 48) + .4 * b(110, 110); c = np.ones((N, N, 3)) * (1 - .30 * s(cou, .50, .78) - .10 * b(60, 60))[..., None]; c = c * (1 - .22 * s(tac, .52, .75)[..., None] * np.array([.8, .9, 1.])); ro = (s(pt * .55 + tac * .45, .665, .77) * .8)[..., None]; c = c * (1 - ro) + ro * np.array([.46, .27, .18])
    for k in range(4): c[(k * 128 + 3) % N] *= .72; c[(k * 128 + 4) % N] *= .86                                                    # joints de tôle, tous les mètres
    T["peinture"] = c
    n = 26; y = np.arange(N) * n / N; k = y.astype(int); w = y - k; ton = g.uniform(.80, 1.05, n)[k][:, None]; fil = .6 * b(170, 5) + .4 * b(90, 11); c = np.ones((N, N, 3)) * (ton * (.74 + .42 * fil))[..., None]; c *= np.where((w < .10)[:, None], .55, 1)[..., None]; j = (g.integers(0, N, n)[k][:, None] - np.arange(N)[None]) % N < 3; c[j] *= .45
    for q in range(n):
        for x in range(0, N, 64): yy = int((q + .55) * N / n); c[yy:yy + 3, (x + q * 23) % N:(x + q * 23) % N + 3] *= .5             # clous
    T["bois"] = c * [1, .985, .96]; T["mat"] = np.ones((N, N, 3)) * (.74 + .16 * b(70, 70) + .14 * b(150, 150) + .12 * b(8, 8) - .14 * s(cou, .55, .8))[..., None]
    out = {}
    for m, c in T.items(): a = np.ones((N, N, 4), "f4"); a[..., :3] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + m, N, N); im.pixels.foreach_set(a[::-1].ravel()); im.pack(); out[m] = im
    return dict(out, metal=out["peinture"], toile=out["mat"])


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)


class Objet:
    """Un emblème : faces par matière, sommets propres à chaque face (arêtes vives) ou partagés (surfaces rondes)."""
    def __init__(s, nom, o=(0, 0, 0), az=0., sale=.5, bas=0.): s.nom, s.o, s.az, s.sale, s.bas = nom, o, az, sale, bas; s.V, s.F, s.C, s.M, s.L = [], [], [], [], []; s.p = [np.eye(4)]

    def dans(s, dep=(0, 0, 0), rz=0., ry=0., rx=0.):                 # change de repère, à défaire par s.fin()
        c, i = np.cos, np.sin; Z = np.array([[c(rz), -i(rz), 0], [i(rz), c(rz), 0], [0, 0, 1]]); Y = np.array([[c(ry), 0, i(ry)], [0, 1, 0], [-i(ry), 0, c(ry)]]); X = np.array([[1, 0, 0], [0, c(rx), -i(rx)], [0, i(rx), c(rx)]]); m = np.eye(4); m[:3, :3] = Z @ Y @ X; m[:3, 3] = dep; s.p.append(s.p[-1] @ m)

    def fin(s): s.p.pop()

    def faces(s, V, F, c, m="peinture", rond=False):
        V = np.asarray(V, float) @ s.p[-1][:3, :3].T + s.p[-1][:3, 3]; c = np.asarray(c, float); n = len(s.V)
        if rond: s.V += V.tolist(); s.C += (np.tile(c, (len(V), 1)) if c.ndim == 1 else c).tolist(); s.F += [tuple(n + i for i in f) for f in F]
        else:
            for k, f in enumerate(F): a = len(s.V); s.V += V[list(f)].tolist(); s.C += [(c if c.ndim == 1 else c[k]).tolist()] * len(f); s.F.append(tuple(range(a, a + len(f))))
        s.M += [m] * len(F); s.L += [rond] * len(F)

    def boite(s, c, t, col, m="peinture", rz=0., dessous=True, evase=(1, 1)):   # centre du bas, tailles
        x, y, z = t[0] / 2, t[1] / 2, t[2]; ex, ey = evase; V = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x * ex, -y * ey, z), (x * ex, -y * ey, z), (x * ex, y * ey, z), (-x * ex, y * ey, z)]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)] + ([(3, 2, 1, 0)] if dessous else []); s.dans(c, rz); s.faces(V, F, col, m); s.fin()

    def poutre(s, a, b, l, col, m="peinture", h=None, cotes=4, bouts=False, haut=(0, 0, 1)):   # barre droite de section l × h
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); u = np.asarray(haut, float); u = u if abs(d @ u) < .97 else np.array([1., 0, 0]); x = unit(np.cross(d, u)); y = np.cross(x, d); h = h or l
        an = [math.pi / cotes * (2 * k + 1) for k in range(cotes)]; e = 1 / math.cos(math.pi / cotes) / 2 if cotes == 4 else .5; Q = [x * l * e * math.cos(t) + y * h * e * math.sin(t) for t in an]; V = [a + q for q in Q] + [b + q for q in Q]; n = cotes
        F = [((k + 1) % n, k, k + n, (k + 1) % n + n) for k in range(n)] + ([tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] if bouts else []); s.faces(V, F, col, m, rond=cotes > 5)

    def anneaux(s, R, col, m="peinture", ferme=True, bouts=(False, False), rond=True):   # surface tendue d'un contour au suivant ; col : une couleur, ou une par anneau
        R = np.asarray(R, float); k, n, _ = R.shape; col = np.asarray(col, float); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n if ferme else n - 1)]
        c = col if col.ndim == 1 else (np.repeat(col, n, 0) if rond else np.repeat(col[:-1], n if ferme else n - 1, 0)); s.faces(R.reshape(-1, 3), F, c, m, rond)
        for b, i in zip(bouts, (0, k - 1)):
            if b: s.faces(R[i], [tuple(range(n))[::-1] if i == 0 else tuple(range(n))], col if col.ndim == 1 else col[i], m)

    def tour(s, prof, n, col, m="peinture", a0=0., a1=2 * math.pi, rond=True, bouts=(False, False), ex=1., ey=1.):   # révolution d'un profil (r, z) autour de z
        plein = abs(a1 - a0 - 2 * math.pi) < 1e-6; A = [a0 + (a1 - a0) * k / (n if plein else n - 1) for k in range(n)]; s.anneaux([[(r * math.cos(a) * ex, r * math.sin(a) * ey, z) for a in A] for r, z in prof], col, m, plein, bouts, rond)

    def tuyau(s, P, r, col, m="peinture", n=6, bouts=(False, False)):   # tube le long d'une ligne ; r : un rayon, ou un par point
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), len(P)); T = np.gradient(P, axis=0); R = []; ref = np.array([0, 0, 1.]) if abs(unit(T[0])[2]) < .8 else np.array([1., 0, 0])
        for p, t, q in zip(P, T, r): t = unit(t); x = unit(np.cross(ref, t)); y = np.cross(t, x); ref = np.cross(t, x) if abs(y @ y) > .5 else ref; R.append([p + q * (x * math.cos(a) + y * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
        s.anneaux(R, col, m, bouts=bouts)

    def garde(s, P, h, col, pas=1.5, l=.05, lisses=2, m="metal"):     # garde-corps le long d'une ligne brisée
        P = np.asarray(P, float); z = np.array([0, 0, 1.])
        for a, b in zip(P, P[1:]):
            n = max(1, int(round(np.linalg.norm(b - a) / pas)))
            for k in range(n): q = a + (b - a) * k / n; s.poutre(q, q + z * h, l, col, m)
            for k in range(lisses): zz = z * h * (1 - k / max(lisses, 1) * .9); s.poutre(a + zz, b + zz, l, col, m)
        s.poutre(P[-1], P[-1] + z * h, l, col, m)

    def treillis(s, A, B, sec, n, l, col, m="peinture", croix=False, plats=(1, 1, 1, 1)):   # poutre à quatre membrures entre deux sections (4 coins chacune) données par sec(t)
        for i in range(n):
            p, q = sec(i / n), sec((i + 1) / n)
            for k in range(4): s.poutre(p[k], q[k], l, col, m)
            for k in range(4):
                if not plats[k]: continue
                j = (k + 1) % 4; s.poutre(p[k], p[j], l * .62, col, m); a, b = (p[k], q[j]) if (i + k) % 2 else (p[j], q[k]); s.poutre(a, b, l * .62, col, m)
                if croix: a, b = (p[j], q[k]) if (i + k) % 2 else (p[k], q[j]); s.poutre(a, b, l * .62, col, m)
        q = sec(1.); [s.poutre(q[k], q[(k + 1) % 4], l * .8, col, m) for k in range(4)]

    def pose(s, mats):                                              # salissures, puis maillage Blender
        V = np.array(s.V); C = np.array(s.C); k = s.sale
        if k > 0:
            g1, g2, g3 = grain(V, 1.7), grain(V * [1, 1, .22], .55, 1), grain(V, .45, 2); pied = np.clip(1 - (V[:, 2] - s.bas) / 2.5, 0, 1); C = C * (1 - k * (.42 * np.clip(g2 - .35, 0, 1) + .22 * g1 + .28 * pied * g3))[:, None]; r = np.clip((g1 * .55 + g3 * .45 - .60) * 6, 0, 1)[:, None] * k * .8; C = C * (1 - r) + lin(ROUILLE) * .9 * r
        s.M = ["laque" if m == "peinture" and s.nom == "bateau" else m for m in s.M]; me = bpy.data.meshes.new(s.nom); me.from_pydata(s.V, [], s.F); noms = [m for m in MAT if m in set(s.M)]
        for m in noms: me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", [noms.index(m) for m in s.M]); me.polygons.foreach_set("use_smooth", s.L); c = np.ones((len(V), 4), "f4"); c[:, :3] = np.clip(C, 0, 1); me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; me.update(); me.uv_layers.new(name="UVMap")      # projection sur l'axe dominant de chaque face, 4 m la répétition, z vers le haut
        nn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("normal", nn); nn = np.abs(nn.reshape(-1, 3)); lt = np.array([len(f) for f in s.F]); pf = np.repeat(np.arange(len(lt)), lt); vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); p = V[vi]; ax = nn.argmax(1)[pf]; dec = (pf * 0.0)
        uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])) / 4 + dec[:, None]; me.uv_layers[0].data.foreach_set("uv", uv.astype("f4").ravel())
        o = bpy.data.objects.new(s.nom, me); o.location = s.o; o.rotation_euler = (0, 0, s.az); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); return len(me.loop_triangles)


carre = lambda cx, cy, a, b, z: [(cx - a, cy - b, z), (cx + a, cy - b, z), (cx + a, cy + b, z), (cx - a, cy + b, z)]


def grue(z, azf=-1.92, chemin=math.radians(13)):              # la Titan jaune ; sol à 6,5 m, flèche orientée comme sur la photo aérienne
    s = Objet("grue_titan_jaune", (-226.1, -31.5, 6.5), chemin, sale=.42); J = lin(JAUNE); G = lin((150, 143, 104)); P = lin((222, 196, 92))
    for sx in (1, -1):
        for sy in (1, -1):                                          # les quatre jambes : droites, épaulées, puis réunies en pyramide sous le fût
            S = [(3.75, 3.62, .46, .42, 2.3), (3.62, 3.50, .62, .58, 3.8), (3.42, 3.28, .80, .72, 5.4), (3.25, 3.12, 1.05, 1.0, 7.3), (2.72, 2.62, 1.45, 1.42, 8.9), (1.80, 1.76, 1.76, 1.74, 10.4), (.92, .92, .92, .92, 12.2)]
            R = [carre(sx * a, sy * b, c, d, zz) for a, b, c, d, zz in S]; s.anneaux([r if sx * sy > 0 else r for r in R], J, rond=False)
            for zz, a, b, w in ((5.4, 3.42, 3.28, .95), (7.3, 3.25, 3.12, 1.14)): s.boite((sx * a, sy * b, zz - .06), (w * 2, w * 2, .12), P)
            for e in (-.62, 0, .62): s.poutre((sx * (3.42 + .80), sy * 3.28 + e, 5.4), (sx * (3.15 + 1.0), sy * 3.02 + e * 1.2, 7.3), .09, P); s.poutre((sx * (3.15 + 1.0), sy * 3.02 + e * 1.2, 7.3), (sx * 2.5, sy * 1.6 + e * .7, 11.2), .09, P)      # nervures
            s.boite((sx * 3.75, sy * 3.62, 1.35), (1.7, 1.15, 1.0), J); s.boite((sx * 4.3, sy * 3.62, .75), (3.3, .85, .75), P)      # bogies
            for e in (-1.15, .1, 1.35): s.boite((sx * (4.3 + e), sy * 3.62, .12), (1.0, 1.0, .72), J, evase=(.7, .9)); s.poutre((sx * (4.3 + e), sy * 3.62 - .22, .42), (sx * (4.3 + e), sy * 3.62 + .22, .42), .72, lin(NOIR), "metal", cotes=8, bouts=True)
            s.boite((sx * 6.35, sy * 3.62, .35), (.8, .75, .8), J, evase=(.6, .8))
    for a, b in (((2.6, 2.6), (2.6, -2.6)), ((2.6, -2.6), (-2.6, -2.6)), ((-2.6, -2.6), (-2.6, 2.6)), ((-2.6, 2.6), (2.6, 2.6)), ((2.6, 2.6), (-2.6, -2.6)), ((2.6, -2.6), (-2.6, 2.6))): s.poutre((*a, 7.05), (*b, 7.05), .32, P, h=.5)
    s.poutre((0, 0, 11), (0, 0, 6.2), .07, lin(NOIR), "metal", cotes=3)
    s.tour([(1.95, 11.9), (1.72, 12.4), (1.66, 12.5), (1.66, 13.9), (1.66, 15.3), (1.66, 16.7), (1.66, 18.1), (1.66, 19.4), (1.66, 20.3)], 20, J)
    for zz in (13.9, 16.7, 19.4): s.tour([(1.66, zz - .05), (1.76, zz - .05), (1.76, zz + .05), (1.66, zz + .05)], 20, P, rond=False)
    s.tour([(1.66, 19.9), (2.5, 20.5), (2.65, 20.6), (2.65, 21.0), (0, 21.0)], 8, J, a0=math.pi / 8, a1=2 * math.pi + math.pi / 8, rond=False)
    # partie tournante, dans l'axe de la flèche
    s.dans((0, 0, 0), azf - chemin); s.garde([(2.62 * math.cos(a), 2.62 * math.sin(a), 21.0) for a in np.linspace(math.pi / 8, 2 * math.pi + math.pi / 8, 9)], 1.05, P, pas=1.2, l=.05)
    niv = [(21.0, 1.45), (23.0, 1.60), (25.5, 1.86), (28.5, 2.12), (31.0, 2.20), (33.0, 2.20), (35.5, 2.2), (37.8, 2.2)]                      # demi-profondeur selon la hauteur
    for sy in (1, -1):
        s.anneaux([[(-d, sy * 1.92, zz), (d, sy * 1.92, zz), (d, sy * 1.78, zz), (-d, sy * 1.78, zz)] for zz, d in niv], J, rond=False)
        for zz in (23, 25.5, 28.5, 31, 33, 35.5): d = np.interp(zz, *zip(*niv)); s.poutre((-d, sy * 1.95, zz), (d, sy * 1.95, zz), .09, P)
    for sx in (1, -1):                                              # faces avant et arrière, percées d'une grande baie en ogive
        bz = [21.2, 24, 27, 29, 30.4, 31.2]; bw = [1.42, 1.30, 1.12, .85, .5, 0.]
        for (za, wa), (zb, wb) in zip(zip(bz, bw), zip(bz[1:], bw[1:])):
            da, db = (sx * np.interp(q, *zip(*niv)) for q in (za, zb))
            for sy in (1, -1): V = [(da, sy * 1.9, za), (da, sy * wa, za), (db, sy * wb, zb), (db, sy * 1.9, zb)]; s.faces(V, [(0, 1, 2, 3)], J)
        da = sx * 2.2; s.faces([(da, y, zz) for zz in (31.2, 33, 35.5, 37.8) for y in (-1.9, 0, 1.9)], [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(3) for j in range(2)], J)
        for zz in (24, 27.4): d = sx * np.interp(zz, *zip(*niv)); s.poutre((d, -1.5, zz), (d, 1.5, zz), .16, P)
        s.poutre((sx * 1.5, -1.6, 21.3), (sx * 1.75, 0, 23.9), .16, P); s.poutre((sx * 1.5, 1.6, 21.3), (sx * 1.75, 0, 23.9), .16, P)
    s.tour([(1.45, 21), (1.3, 24.5), (1.05, 27.5), (.85, 30.5), (.6, 32)], 12, lin((190, 166, 86)))
    s.boite((2.75, .1, 33.0), (1.0, 1.25, .5), G, evase=(1.0, 1.0)); s.boite((2.8, .1, 33.5), (1.2, 1.35, 1.5), lin((178, 178, 172)), "metal"); s.boite((3.42, .1, 33.75), (.04, 1.1, .9), lin((70, 84, 92)), "verre")      # cabine grise du grutier
    # salle des treuils, en surplomb à l'arrière
    s.anneaux([carre(-4.9, 0, 2.2, 1.6, 31.6), carre(-5.6, 0, 3.0, 2.2, 32.9), carre(-5.6, 0, 3.0, 2.2, 34.6), carre(-5.6, 0, 3.0, 2.2, 36.5), carre(-5.6, 0, 2.7, 1.9, 36.75)], J, rond=False, bouts=(True, True))
    for y in (-1.5, -.5, .5, 1.5): s.boite((-8.62, y, 34.7), (.05, .62, .95), lin((66, 78, 84)), "verre")
    for x in (-7.4, -5.8, -4.2): [s.boite((x, e * 2.22, 34.7), (.8, .05, .95), lin((66, 78, 84)), "verre") for e in (-1, 1)]
    # flèche marteau : membrures basses à plat (44,4 m), membrures hautes brisées au-dessus du fût (50,4 m)
    zb = 37.9; haut = lambda u: np.interp(u, [-24, -21, -3, 2, 36], [40.3, 40.5, 43.9, 43.9, 38.9]); U = [-24, -21, -17.5, -14, -10.5, -7, -3, 2] + [2 + 3.4 * k for k in range(1, 11)]; w = 1.85
    for i, (a, b) in enumerate(zip(U, U[1:])):
        for y in (-w, w):
            s.poutre((a, y, zb), (b, y, zb), .30, J, h=.42); s.poutre((a, y, haut(a)), (b, y, haut(b)), .26, J); s.poutre((b, y, zb), (b, y, haut(b)), .15, P)
            p, q = ((a, y, zb), (b, y, haut(b))) if b <= -3 else ((a, y, haut(a)), (b, y, zb)); s.poutre(p, q, .16, P)
        s.poutre((b, -w, zb), (b, w, zb), .2, P); s.poutre((b, -w, haut(b)), (b, w, haut(b)), .14, P); s.poutre((a, -w * (1 - 2 * (i % 2)), zb), (b, w * (1 - 2 * (i % 2)), zb), .12, P); s.poutre((a, -w * (1 - 2 * (i % 2)), haut(a)), (b, w * (1 - 2 * (i % 2)), haut(b)), .1, P)
    s.boite((-22.5, 0, zb - .5), (3.2, 4.1, 3.2), lin((138, 134, 104)))                                      # contrepoids
    s.boite((36, 0, zb - .2), (.5, 4.0, 1.4), G); s.poutre((-20, 0, zb + .15), (35.5, 0, zb + .15), .8, lin((150, 132, 78)), h=.08)       # bout, passerelle
    for y in (-w - .55, w + .55): s.poutre((-9, y, zb), (6, y, zb), .7, lin((150, 132, 78)), h=.08); s.garde([(-9, y * 1.12, zb), (6, y * 1.12, zb)], 1.0, P, pas=2.5, l=.05)
    s.boite((27.5, 0, zb - .75), (3.0, 3.0, .7), lin((116, 104, 74))); s.boite((27.5, .0, zb - 1.7), (.9, .7, 1.0), lin(NOIR), "metal")            # chariot et moufle
    for k in range(9): x = 9 + 2.6 * k; s.tuyau([(x, -w - .2, zb - .15), (x + 1.3, -w - .2, zb - .75), (x + 2.6, -w - .2, zb - .15)], .045, lin(NOIR), n=3)
    for y in (-1.2, 1.2): s.poutre((-1, y, 43.9), (-1, y, 45.2), .1, P)
    s.garde([(-3, -1.9, 43.95), (2, -1.9, 43.95), (2, 1.9, 43.95), (-3, 1.9, 43.95), (-3, -1.9, 43.95)], 1.0, P, pas=1.7, l=.05); s.fin(); return s


def personne(s, x, y, z, g):                                         # une silhouette à l'échelle, sans visage
    h = g.uniform(.92, 1.06); c = lin(g.choice([(48, 62, 92), (150, 52, 46), (70, 70, 72), (188, 182, 170), (62, 96, 74), (172, 128, 60), (96, 62, 88)])); p = lin(g.choice([(40, 44, 58), (58, 52, 46), (92, 88, 82)])); s.dans((x, y, z), g.uniform(0, 6.28))
    s.tour([(.13, 0), (.15, .45 * h), (.17, .86 * h)], 5, p, "toile", ex=.8, ey=1.15); s.tour([(.17, .86 * h), (.21, 1.2 * h), (.20, 1.38 * h), (.07, 1.5 * h)], 6, c, "toile", ex=.75, ey=1.2); s.tour([(.06, 1.48 * h), (.105, 1.58 * h), (.10, 1.7 * h), (.03, 1.76 * h)], 6, lin((152, 116, 94)), "toile"); s.fin()


def elephant(z):                                                     # x vers l'avant ; 12 m de haut, 21 m de long avec sa machine ; vu sur l'esplanade en juillet 2025
    s = Objet("elephant", (-40.5, 47.5, z(-40.5, 47.5)), math.radians(140), sale=.34, bas=-5); g = np.random.default_rng(7); PEAU, OR, FER, BOIS = lin((178, 142, 116)), lin((186, 122, 62)), lin((40, 40, 42)), lin((112, 66, 42)); CUIR, SOMBRE, CLOU, CHROME = lin((104, 66, 52)), lin((20, 18, 17)), lin((58, 50, 46)), lin((176, 178, 176)); ROUGE, ARDOISE, VERT = lin((176, 44, 36)), lin((128, 140, 148)), lin((92, 134, 122)); C, S = np.cos, np.sin
    def peau(f, J, n, col=PEAU, jeu=.010, a0=0., a1=2 * math.pi, decal=.5, creux=.035, m=2, tons=(.84, 1.08)):   # des panneaux de lames cloués à joints décalés sur une carcasse sombre ; f(t, a, retrait) → points, J : joints le long de t
        A = np.linspace(a0, a1, n + 1); t = np.linspace(J[0], J[-1], 3 * len(J)); s.anneaux([f(q, A, creux) for q in t], col * .16, "mat", ferme=False); J = np.asarray(J, float); pas = np.diff(J).mean(); q = np.array([A[0]]); jeu = jeu / np.linalg.norm(f(J[-1], q) - f(J[0], q)) * (J[-1] - J[0]); La = np.linalg.norm(f(J.mean(), A[1:2]) - f(J.mean(), A[:1]))
        for j in range(n):
            K = np.r_[J[0], np.clip(J[1:-1] + pas * decal * (j % 2 - .5) + g.uniform(-.08, .08, len(J) - 2) * pas, J[0], J[-1]), J[-1]]; e = (A[1] - A[0]) * min(.009 / La, .1)
            for p, q in zip(K, K[1:]):
                w = np.linspace(p + jeu, q - jeu, m + 1); r = g.uniform(-.008, .008); L = np.concatenate([f(k, np.array([A[j] + e, A[j + 1] - e]), r) for k in w]); s.faces(L, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m)], col * g.uniform(*tons) * np.array([1, g.uniform(.95, 1.02), g.uniform(.90, 1.02)]), "bois")
    def clous(P, r=.032, col=CLOU):                                  # rivets : une petite pointe par point, tournée vers dehors ; P : (point, normale)
        for p, n in P: n = unit(n); u = unit(np.cross(n, (.3, .2, 1.))); v = np.cross(n, u); s.faces([p + r * u, p + r * v, p - r * u, p - r * v, p + n * r * .7], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], col, "metal", True)
    def cercle(f, t, l=.05, n=40, a0=0., a1=2 * math.pi, riv=True):   # feuillard de fer autour du volume, avec ses rivets
        A = np.linspace(a0, a1, n + 1); s.anneaux([f(t - l, A, -.012), f(t - l, A, -.035), f(t + l, A, -.035), f(t + l, A, -.012)], FER * 1.3, "metal", ferme=False, rond=False)
        if riv: B, D = f(t, A[::2], -.035), f(t, A[::2], .3); clous([(b, b - d) for b, d in zip(B, D)])
    def volume(St, sup=2.25):                                        # sections ovales (x, zc, demi-largeur, demi-hauteur) lissées
        St = np.array(St); 
        def f(x, a, r=0.):
            zc, w, h = (np.interp(x, St[:, 0], St[:, k]) for k in (1, 2, 3)); c, i = C(a), S(a); return np.stack([np.full(np.shape(a), x), (w - r) * np.sign(c) * abs(c) ** (2 / sup), zc + (h - r) * np.sign(i) * abs(i) ** (2 / sup)], -1)
        return f
    def lisse(St, k=5):                                              # quelques sections de plus, par une courbe douce
        St = np.array(St); t = np.arange(len(St)); q = np.linspace(0, len(St) - 1, (len(St) - 1) * k + 1); i = np.clip(q.astype(int), 0, len(St) - 2); u = (q - i)[:, None]; P = lambda j: St[np.clip(j, 0, len(St) - 1)]; a, b, c, d = P(i - 1), P(i), P(i + 1), P(i + 2); return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
    # le corps, le cou, la tête
    corps = volume(lisse([(-1.85, 6.3, .55, .8), (-1.6, 6.35, 1.25, 1.5), (-.9, 6.45, 1.95, 2.2), (.6, 6.6, 2.28, 2.52), (2.6, 6.65, 2.3, 2.55), (4.2, 6.8, 2.1, 2.35), (5.3, 7.05, 1.72, 2.0), (6., 7.2, 1.45, 1.7)])); peau(corps, [-1.8, -1.35, -.7, .3, 1.4, 2.5, 3.6, 4.6, 5.6], 26, creux=.08, m=3)
    for t in (-.7, 1.4, 3.6): cercle(corps, t)
    s.faces(corps(-1.8, np.linspace(0, 2 * math.pi, 15)[:-1]), [tuple(range(14))[::-1]], PEAU * .7, "bois")
    for y in (-1, 1):                                                # les hanches et les épaules : plaques bombées cerclées de fer, qui coiffent les pattes
        for x, zc, r, b in ((.35, 6.7, 1.28, .62), (4.75, 6.75, 1.12, .75)):
            f = lambda t, a, k=0., x=x, zc=zc, r=r, b=b, y=y: np.stack([np.full(np.shape(a), x + r * t), y * (1.70 + np.maximum(b + .22 - k, .01) * C(a) * math.sqrt(max(1 - t * t, 0))), zc + (r * 1.15 - k) * S(a) * math.sqrt(max(1 - t * t, 0))], -1)
            peau(f, [-.97, -.35, .3, .97], 9, a0=-math.pi / 2, a1=math.pi / 2, creux=.12, m=4, tons=(.88, 1.06)); A = np.linspace(.15, math.pi - .15, 15); s.tuyau([(x + r * 1.03 * C(a), y * 1.86, zc + r * 1.18 * S(a)) for a in A], .055, FER * 1.6, "metal", n=5)      # le feuillard au-dessus de la hanche
    tete = volume(lisse([(5.15, 7.35, 1.35, 1.5), (5.7, 7.55, 1.55, 1.75), (6.5, 7.75, 1.62, 1.85), (7.3, 7.8, 1.48, 1.72), (7.95, 7.6, 1.16, 1.36), (8.35, 7.35, .84, 1.02), (8.62, 7.1, .60, .72)]), 2.35); peau(tete, [5.2, 5.8, 6.4, 7., 7.6, 8.1, 8.6], 22, creux=.06); cercle(tete, 6.05, .04); cercle(tete, 8.1, .035, 28)
    for y in (-1, 1):                                                # bosses du front, joues, paupières de cuir, oeil
        f = lambda t, a, k=0., y=y: np.stack([7. + (.98 * C(t) - k) * C(a), y * .60 + (.86 * C(t) - k) * S(a), 8.72 + .82 * S(t) - k + 0 * a], -1); peau(f, [-.2, .3, .8, 1.5], 13, creux=.03, tons=(.82, 1.06))
        s.dans((7.62, y * 1.27, 7.86), y * .52, 0, -y * math.pi / 2); s.tour([(.40, -.16), (.36, .04), (.27, .13), (.19, .10)], 14, CUIR * 1.5, "mat"); s.tour([(.20, .02), (.17, .11), (.09, .17), (.01, .19)], 12, np.array([lin((150, 96, 40)), lin((120, 66, 24)), lin((16, 12, 10)), lin((16, 12, 10))]), "verre")
        s.anneaux([[(r * C(a), r * S(a) * (1 if y > 0 else -1), h) for a in np.linspace(.35, math.pi - .35, 9)] for r, h in ((.40, .02), (.33, .20), (.17, .22))], PEAU * .62, "mat", ferme=False); s.fin()
        s.dans((7.25, y * 1.36, 7.02)); s.tour([(.5, -.42), (.56, 0), (.44, .36), (.1, .5)], 10, PEAU * .8, "bois", ex=1.2, ey=.5); s.fin()
    s.tuyau([(7.3, 0, 6.2), (7.9, 0, 5.95), (8.45, 0, 5.85), (8.85, 0, 5.98)], [.62, .52, .38, .16], PEAU * .72, "bois", n=12, bouts=(False, True)); s.tuyau([(8.0, 0, 6.35), (8.5, 0, 6.2), (8.85, 0, 6.12)], [.42, .34, .16], lin((112, 40, 38)), "mat", n=10)      # la mâchoire et la langue
    # la trompe : anneaux de fer, douelles de bois, câbles et vérins dans les vides
    P = lisse([(8.45, 0, 7.2), (9.05, 0, 6.6), (9.4, 0, 5.8), (9.5, 0, 4.9), (9.45, 0, 4.0), (9.35, 0, 3.1), (9.4, 0, 2.2), (9.7, 0, 1.45), (10.2, 0, 1.05), (10.7, 0, 1.12)], 4); n = len(P); r = np.interp(np.arange(n), [0, 6, n - 1], [.70, .56, .25]); Ta = np.gradient(P, axis=0); Ta /= np.linalg.norm(Ta, axis=1)[:, None]; s.tuyau(P, r * .62, SOMBRE, "mat", n=7)
    rond = lambda k, u, ra, a: P[k] + Ta[k] * u + ra * (np.multiply.outer(C(a), np.array([0, 1., 0])) + np.multiply.outer(S(a), np.cross(Ta[k], (0, 1., 0))))
    for k in range(n - 1):
        l = np.linalg.norm(P[k + 1] - P[k]); A = np.linspace(0, 2 * math.pi, 15)[:-1]; ra = r[k]
        s.anneaux([rond(k, u, ra * q, A) for u, q in ((l * .02, .9), (l * .02, 1.05), (l * .20, 1.05), (l * .20, .9))], FER * 1.5, "metal", rond=False)
        if k % 3 or k > 20: [s.faces(np.concatenate([rond(k, u, ra * q, np.array([a + .03, a + .755])) for u, q in ((l * .24, .97), (l * .55, 1.03), (l * .94, .96))]), [(0, 1, 3, 2), (2, 3, 5, 4)], PEAU * g.uniform(.74, 1.08), "bois") for a in np.arange(8) * math.pi / 4]
        else: [s.poutre(rond(k, l * .15, ra * .86, np.array([a]))[0], rond(k + 1, 0, r[k + 1] * .86, np.array([a]))[0], .07, CHROME if i % 2 else CUIR, "metal", cotes=6) for i, a in enumerate(np.arange(8) * math.pi / 4 + .3)]
    for a in (.5, 1.2, 1.94, 2.64): s.tuyau([rond(k, 0, r[k] * 1.09, np.array([a]))[0] for k in range(n)], .022, SOMBRE, "mat", n=3)      # câbles
    for e in (-1, 1): q = P[-1]; s.faces([q + (0, -.2, e * .1), q + (0, .2, e * .1), q + (.34, .1, e * .2), q + (.34, -.1, e * .2)], [(0, 1, 2, 3)], PEAU * .7, "mat")
    for y in (-1, 1):
        D = lisse([(7.85, y * .9, 6.85), (8.5, y * 1.14, 6.05), (9.3, y * 1.34, 5.25), (10.2, y * 1.42, 4.75), (11.05, y * 1.32, 4.7), (11.75, y * 1.1, 5.05)], 3); s.tuyau(D, np.interp(np.arange(len(D)), [0, 4, 10, len(D) - 1], [.28, .26, .18, .03]), lin((224, 206, 170)), "mat", n=10); s.tuyau(D[2:4], [.31, .30], lin((122, 90, 50)), "metal", n=12); s.tuyau(D[7:9], [.235, .225], lin((150, 112, 62)), "metal", n=10)      # défenses, leurs frettes
        # oreille : cuir froissé tendu sur des baleines, relevée en arrière, pointe en bas
        nu, nv = 13, 17; U, Vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij"); haut = 8.95 + 1.25 * S(U * 2.2) - .55 * U ** 3; bas = 6.75 - .15 * U - 1.35 * S(np.clip(U * 1.25, 0, 1) * math.pi * .62) ** 2 + 1.5 * np.clip(U - .8, 0, 1) * 5 * U ** 4 * .55; pli = .15 * S(8 * U + 6 * Vv) * U + .10 * S(15 * Vv + 4 * U) * U + .05 * S(23 * U - 11 * Vv) * U; X = 6.45 - 1.15 * U ** 1.4 - .55 * U * S(Vv * math.pi) + pli; Y = y * (1.5 + 2.45 * U - .35 * U * (2 * Vv - 1) ** 2 + .4 * pli); Z = bas + (haut - bas) * Vv + .05 * S(23 * U) * (Vv > .9); O = np.stack([X, Y, Z], -1); ombre = 1 + 2.2 * pli[..., None] + g.uniform(-.10, .10, (nu, nv, 1)); Co = CUIR * np.clip(ombre, .45, 1.6)
        F = [(i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv - 1)]; s.faces(O.reshape(-1, 3), F, Co.reshape(-1, 3), "toile", True); s.faces((O - [.04, 0, 0]).reshape(-1, 3), [f[::-1] for f in F], Co.reshape(-1, 3) * .7, "toile", True)
        for j in (2, 7, 12): s.tuyau(O[::2, j] - [.09, 0, 0], np.linspace(.075, .025, 7), FER, "metal", n=5)
        bord = np.concatenate([O[:, -1], O[-1, ::-1], O[::-1, 0]]); s.tuyau(bord[::2], .035, CUIR * .5, "mat", n=4); clous([(p, (1, 0, 0)) for p in O[2::2, -2]] + [(p, (1, 0, 0)) for p in O[2::2, 1]], .035, lin((150, 120, 70)))
        s.tuyau([(6.45, y * 1.52, 6.7), (6.5, y * 1.62, 7.8), (6.45, y * 1.52, 8.95)], .11, FER, "metal", n=6)
    # les jambes : cuisse, genou ouvert sur ses axes et ses vérins, canon en manchettes évasées, pied
    def os_(A, B):                                                   # repère d'un os : f(t, a, retrait) pour un profil de rayons
        A, B = np.asarray(A, float), np.asarray(B, float); d = unit(B - A); u = unit(np.cross((0, 1., 0), d)); v = np.cross(d, u)
        return lambda prof, ex=1.: lambda t, a, k=0.: A + (B - A) * t + np.multiply.outer(C(a) * (np.interp(t, *zip(*prof)) - k) * ex, u) + np.multiply.outer(S(a) * (np.interp(t, *zip(*prof)) - k), v)
    for x, pas in ((4.85, .9), (.35, -.55)):
        for y in (-1, 1):
            d = pas * y; H = np.array([x, y * 1.42, 5.75]); G = np.array([x + d * .5 + (.25 if x > 3 else -.18), y * 1.6, 3.2]); B = np.array([x + d * 1.15, y * 1.6, .62])
            c = os_(H, G)([(0, 1.12), (.2, 1.14), (.55, .98), (.82, .74), (.86, .78)], 1.08); peau(c, [0, .3, .58, .84], 13, tons=(.8, 1.1)); cercle(c, .80, .018, 26); s.anneaux([c(.86, np.linspace(0, 2 * math.pi, 14), k) for k in (0, .34)], SOMBRE, "mat", ferme=False)
            s.tuyau([H, H * .1 + G * .9, G, G * .9 + B * .1], [.4, .3, .30, .3], SOMBRE, "mat", n=8); s.poutre(G - [0, .66, 0], G + [0, .66, 0], .34, FER * 1.4, "metal", cotes=10, bouts=True)
            for e in (-1, 1): s.poutre(G + [0, e * .60, 0], G + [0, e * .67, 0], .78, FER * 1.2, "metal", cotes=14, bouts=True); clous([(G + [.28 * C(a), e * .67, .28 * S(a)], (0, e, 0)) for a in np.arange(8) * math.pi / 4]); q = G + [e * .36, 0, .75]; s.poutre(q, G + [e * .38, 0, .1], .15, FER * 1.6, "metal", cotes=7); s.poutre(G + [e * .38, 0, .1], G + [e * .34, 0, -.6], .08, CHROME, "metal", cotes=7)      # rotule et vérins
            s.tuyau([G + [-.42, 0, .42], G + [-.62, 0, 0], G + [-.42, 0, -.42]], [.30, .34, .30], CUIR * .5, "mat", n=8)
            can = os_(G + (B - G) * .13, B)
            for t0_, t1_, r0, r1, nn in ((0., .36, .66, .74, 11), (.33, .68, .62, .72, 11), (.65, .90, .60, .74, 12)): f = can([(t0_, r0), (t1_ - .05, r1 * .97), (t1_, r1)]); peau(f, [t0_, (t0_ + t1_) / 2, t1_], nn, creux=.04, m=1); cercle(f, t1_ - .018, .012, 24); s.anneaux([f(t0_, np.linspace(0, 2 * math.pi, 12), k) for k in (0, .25)], SOMBRE, "mat", ferme=False)
            for a in (-.5, .5): L_ = [can([(0, .77), (1, .77)])(t, np.array([a + (.16 if i % 2 else -.16)]), 0.)[0] for i, t in enumerate(np.linspace(.06, .82, 9))]; s.tuyau(L_, .016, lin((60, 44, 34)), "mat", n=3)      # laçage de cuir
            for a in np.arange(4) * math.pi / 2 + .4: s.poutre(B + [.42 * C(a), .42 * S(a), .5], B + [.55 * C(a), .55 * S(a), -.05], .09, CHROME if a < 2 else FER * 1.5, "metal", cotes=6)
            s.dans(B - [0, 0, .60]); pied = lambda t, a, k=0.: np.stack([(np.interp(t, (0, .22, .6, 1), (1.0, 1.04, .90, .66)) - k) * C(a) * 1.1, (np.interp(t, (0, .22, .6, 1), (1.0, 1.04, .90, .66)) - k) * S(a), t * .66 + 0 * a], -1); peau(pied, [0, .5, 1.], 18, PEAU * .82, m=2); s.tour([(1.02, .0), (1.09, .02), (1.09, .10), (1.02, .12)], 24, FER, "mat", ex=1.1); s.tour([(.66, .66), (.3, .70)], 14, SOMBRE, "mat")
            for a in (-.75, -.25, .25, .75): s.dans((1.06 * C(a) * 1.1, 1.0 * S(a), .06), a); s.tour([(.17, 0), (.18, .14), (.10, .30), (.01, .34)], 7, lin((206, 186, 150)), "mat", ex=.55); s.fin()      # ongles
            s.fin()
    def passager(x, y, zz, a, assis=0):                                # un visiteur : jambes, buste, bras vers la rambarde, tête, cheveux
        h = g.uniform(.86, 1.05); hb, pa, ch = lin(g.choice([(52, 70, 104), (158, 54, 48), (74, 74, 78), (196, 190, 178), (72, 104, 84), (176, 136, 70), (112, 74, 100), (226, 222, 212), (98, 124, 150)])), lin(g.choice([(42, 48, 66), (64, 58, 52), (112, 104, 90), (34, 34, 38)])), lin(g.choice([(48, 34, 26), (92, 64, 40), (26, 22, 20), (150, 120, 78)])); pe = lin(g.choice([(196, 150, 122), (168, 122, 94), (112, 78, 58)])); s.dans((x, y, zz), a)
        for e in (-1, 1): s.tuyau([(g.uniform(-.05, .08), e * .10, 0), (0, e * .10, .45 * h), (0, e * .09, .86 * h)], [.055, .06, .085], pa, "toile", n=5); s.tuyau([(0, e * .20, 1.38 * h), (.09, e * .27, 1.12 * h), (.33, e * .20, 1.06 * h)], [.055, .045, .035], hb if g.random() < .5 else pe, "toile", n=4)
        s.tour([(.13, .82 * h), (.155, 1.0 * h), (.19, 1.28 * h), (.15, 1.42 * h), (.05, 1.48 * h)], 7, hb, "toile", ex=.68, ey=1.15); s.tour([(.05, 1.44 * h), (.055, 1.52 * h), (.095, 1.58 * h), (.10, 1.67 * h), (.085, 1.72 * h)], 7, pe, "toile"); s.tour([(.105, 1.62 * h), (.11, 1.70 * h), (.07, 1.77 * h), (.005, 1.79 * h)], 7, ch, "toile", ex=1.05)
        if g.random() < .25: s.tour([(.19, 1.70 * h), (.10, 1.71 * h), (.09, 1.80 * h), (.005, 1.82 * h)], 8, lin((206, 190, 150)), "toile")
        s.fin()
    # le palanquin : plateau mouluré, garde-corps ventru, dais de toile nervuré tendu par des cordages
    s.dans((1.9, 0, 9.0)); A = np.linspace(0, 2 * math.pi, 37); el = lambda r, zz, k=1.: [(r * 1.14 * C(a), r * .88 * S(a) * k, zz) for a in A]
    s.anneaux([el(q, zz) for q, zz in ((1.6, -.62), (2.35, -.42), (2.62, -.28), (2.66, -.18), (2.82, -.12), (2.90, .0), (2.88, .08), (2.98, .12), (2.98, .20), (2.86, .22), (0, .22))], np.array([BOIS * .35, BOIS * .55, BOIS * .8, OR * .8, OR * .9, OR * 1.1, OR * .6, OR * 1.15, OR * 1.05, OR * .8, lin((132, 106, 80))]), "mat", ferme=False)
    for a in A[:-1:2]: s.poutre((1.5 * 1.14 * C(a), 1.5 * .88 * S(a), -.95), (2.6 * 1.14 * C(a), 2.6 * .88 * S(a), -.24), .07, FER, "metal", h=.13)                                             # consoles
    for r, zz, e in ((2.92, 1.30, .04), (3.05, .82, .022), (2.95, .42, .02)): s.tuyau(el(r, zz), e, FER * (2.2 if zz > 1 else 1), "metal", n=5)
    for a in np.linspace(0, 2 * math.pi, 57)[:-1]: c, i = C(a) * 1.14, S(a) * .88; s.tuyau([(2.86 * c, 2.86 * i, .2), (3.06 * c, 3.06 * i, .6), (3.02 * c, 3.02 * i, .95), (2.92 * c, 2.92 * i, 1.30)], .013, FER, "metal", n=3)
    TO = lin((232, 220, 192)); nb = 16; W = np.linspace(0, 2 * math.pi, nb * 4 + 1)[:-1]; vague = np.abs(S(W * nb / 2)); D = np.array([[(q * 3.3 * C(a) * (1 + .03 * v * (q > .9)), q * 2.55 * S(a) * (1 + .03 * v * (q > .9)), 3.22 - .50 * q ** 2.2 + .07 * v * q - (0 if q < 1 else 0)) for a, v in zip(W, vague)] for q in (.03, .3, .6, .85, 1.0)]); fr = np.array([[(x * 1.004, y * 1.004, zz - (.16 + .07 * v)) for (x, y, zz), v in zip(D[-1], vague)]]); D = np.concatenate([D, fr]); s.anneaux(D, np.array([TO, TO, TO * .97, TO * .94, TO * .9, TO * .8]), "toile"); s.anneaux([d[::-1] - [0, 0, .03] for d in D[:5]], TO * .98, "toile")
    for x in (-1.55, 1.45): s.poutre((x, 0, .2), (x, 0, 3.0), .10, FER, "metal", cotes=8); s.tuyau([(x, 0, 2.1), (x + .5 * np.sign(-x), 0, 2.75), (0, 0, 3.02)], .045, FER, "metal", n=5); [s.tuyau([(x, 0, 2.2), (x, e * .7, 2.78), (x * 1.05, e * 1.9, 2.74)], .035, FER, "metal", n=4) for e in (-1, 1)]
    for k in range(nb): a = 2 * math.pi * k / nb; c, i = C(a), S(a); s.tuyau([(.1 * c, .1 * i, 3.14), (1.7 * c, 1.3 * i, 3.02), (3.25 * c, 2.5 * i, 2.66)], .028, BOIS, "mat", n=4); [s.poutre((3.27 * c, 2.52 * i, 2.62), (2.95 * 1.14 * C(a + e), 2.95 * .88 * S(a + e), 1.28), .02, lin((206, 194, 160)), cotes=3) for e in (-.13, .13)]
    for a in list(np.linspace(.35, 2.6, 7)) + list(np.linspace(3.6, 6.0, 7)): q = g.uniform(.80, .88); passager(2.98 * q * 1.1 * C(a), 2.98 * q * .86 * S(a), .22, a + g.uniform(-.3, .3))
    for k in range(4): passager(g.uniform(-1.2, 1.4), g.uniform(-.9, .9), .22, g.uniform(0, 6.28))
    s.fin()
    for y in (-1, 1):                                                # les loges des flancs : balcon galbé et mouluré, deux maisonnettes à pignon rouge et toit d'ardoise, colonnettes peintes à épi
        s.dans((2.75, y * 1.98, 5.75)); al = np.linspace(0, math.pi, 21); K = lambda ex, zz, q=1.: [(ex * 2.05 * np.sign(C(a)) * abs(C(a)) ** .75, y * (.1 + ex * 1.42 * S(a) ** .8), zz) for a in al]
        s.anneaux([K(e, zz) for e, zz in ((.35, -.95), (.62, -.80), (.80, -.58), (.84, -.48), (.90, -.44), (.92, -.36), (.88, -.32), (.97, -.10), (.99, .02), (1.04, .05), (1.04, .14), (.99, .17), (1.01, .22))], np.array([BOIS * .4, BOIS * .7, OR * .75, OR * .5, OR * 1.05, OR * 1.1, OR * .5, OR * .85, OR * .6, OR * 1.15, OR * 1.1, OR * .55, OR]), "mat", ferme=False); s.faces([(0, y * .1, .2)] + K(1.0, .2), [(0, k + 1, k + 2) for k in range(20)], lin((136, 108, 80)), "mat")
        for q, zz, e in ((.99, 1.20, .035), (.99, .72, .016), (.99, .30, .016)): s.tuyau(K(q, zz), e, FER * (2 if zz > 1 else 1), "metal", n=4)
        for a in np.linspace(0, math.pi, 41): p = (.99 * 2.05 * np.sign(C(a)) * abs(C(a)) ** .75, y * (.1 + .99 * 1.42 * S(a) ** .8)); s.poutre((*p, .2), (*p, 1.2), .018, FER, "metal", cotes=3)
        for x, w in ((-.95, 1.25), (.95, 1.25)):
            CH = lin((206, 168, 112)); s.boite((x, y * .22, .2), (w, .9, 1.75), CH, "bois"); yf = y * .68
            s.boite((x, yf, .2), (.62, .05, 1.42), lin((66, 40, 28)), "mat"); s.anneaux([[(x + e * (.34 + q), yf + y * k, zz) for e, zz in ((-1, .2), (-1, 1.45), (-.6, 1.72), (0, 1.84), (.6, 1.72), (1, 1.45), (1, .2))] for q, k in ((0, .02), (0, .07), (.08, .07), (.08, .02))], VERT, "mat", ferme=False, rond=False)
            pi = [(x - w / 2 - .1, 1.92), (x + w / 2 + .1, 1.92), (x, 3.0)]; s.faces([(a, yf + y * .04, b) for a, b in pi], [(0, 1, 2)], ROUGE, "mat")
            for (a, b), (c, d) in ((pi[0], pi[2]), (pi[2], pi[1])): s.faces([(a, yf + y * .16, b), (c, yf + y * .16, d), (c, -y * .55, d), (a, -y * .55, b)], [(0, 1, 2, 3)], ARDOISE, "mat"); s.poutre((a, yf + y * .14, b), (c, yf + y * .14, d), .07, OR * 1.2, "mat", h=.12); [s.poutre((a + (c - a) * t, yf + y * .17, b + (d - b) * t + .02), (a + (c - a) * t, -y * .55, b + (d - b) * t + .02), .02, ARDOISE * .5, "mat", cotes=3) for t in (.2, .4, .6, .8)]
            for k in range(6): s.boite((x, yf - y * (.05 + .2 * k), 3.0), (.03, .07, .11), VERT * .8, "mat", evase=(1, .2))                                                                                            # crête du faîtage
            s.dans((x, yf + y * .14, 3.0)); s.tour([(.05, -.05), (.10, .06), (.04, .14), (.09, .24), (.02, .42), (.004, .72)], 7, np.array([OR, ROUGE, OR, VERT, OR * 1.3, OR * 1.4]), "mat"); s.fin()
        for x in (-1.75, -.18, .18, 1.75): s.dans((x, y * .82, .2)); s.tour([(.13, 0), (.13, .12), (.07, .18), (.065, .95), (.10, 1.02), (.06, 1.08), (.055, 1.62), (.12, 1.72), (.15, 1.82), (.10, 1.95), (.14, 2.08), (.10, 2.24), (.03, 2.42), (.004, 2.72)], 8, np.array([OR, OR, VERT, lin((214, 180, 120)), ROUGE, OR, lin((214, 180, 120)), VERT, VERT * .7, OR, ROUGE, OR * 1.2, OR * 1.3, OR * 1.4]), "mat"); s.fin()
        s.boite((0, y * .1, 1.9), (.55, .8, .75), ARDOISE * .9, "mat", evase=(.2, .9))
        for a in (.35, .8, 1.25, 1.75, 2.2, 2.75): passager(1.72 * np.sign(C(a)) * abs(C(a)) ** .75, y * (.15 + 1.12 * S(a) ** .8), .2, y * math.pi / 2 + g.uniform(-.5, .5))
        for x in (-1.3, 0, 1.3): s.poutre((x, -y * .1, -1.6), (x, y * .95, -.55), .10, FER, "metal", h=.18)
        s.fin()
    # la machine qui le porte : roues, arches rivetées, châssis, escalier, mâts courbes, cuve
    def roue(x, y, r, l):
        s.dans((x, y, r), 0, 0, math.pi / 2); s.tour([(r * .56, -l / 2), (r * .9, -l / 2), (r * .97, -l * .38), (r * .97, l * .38), (r * .9, l / 2), (r * .56, l / 2)], 26, lin((38, 37, 36)), "mat"); s.tour([(.02, l * .30), (r * .16, l * .42), (r * .2, l * .22), (r * .46, l * .16), (r * .54, l * .46), (r * .58, l * .5)], 16, np.array([lin((160, 38, 34)), lin((160, 38, 34)), lin((120, 32, 30)), lin((84, 44, 40)), lin((60, 50, 48)), lin((50, 48, 46))]), "metal"); s.tour([(r * .58, -l * .5), (r * .46, -l * .16), (.02, -l * .42)], 14, lin((62, 42, 38)), "metal")
        for k in range(26): a = 2 * math.pi * k / 26; s.dans((0, 0, 0), a); [s.boite((r * .985, 0, e * l * .24 - l * .22), (.085, .12, l * .42), lin((28, 28, 28)), "mat", rz=.0) for e in ((-1,) if k % 2 else (1,))]; s.fin()
        for a in np.arange(8) * math.pi / 4: s.dans((r * .33 * C(a), r * .33 * S(a), l * .19)); s.tour([(.04, 0), (.03, .06), (0, .07)], 5, CLOU * 1.6, "metal"); s.fin()
        s.fin()
    def treille(P, Q, l, n_):                                        # poutre à treillis plate et rivetée entre deux lignes
        for a, b in zip(P, P[1:]): s.poutre(a, b, l, FER, h=l * .7)
        for a, b in zip(Q, Q[1:]): s.poutre(a, b, l, FER, h=l * .7)
        for k in range(n_): s.poutre(P[k], Q[k + 1] if k % 2 else Q[k], l * .5, FER); s.poutre(Q[k] if k % 2 else P[k], P[k + 1] if k % 2 else Q[k + 1], l * .5, FER)
        clous([(p + (0, e * l * .52, 0), (0, e, 0)) for p in list(P)[::2] + list(Q)[::2] for e in (-1, 1)], .03, CLOU * 1.5)
    for y in (-1, 1):
        roue(-3.0, y * 2.45, 1.0, .78); roue(2.4, y * .62, .72, .55); s.anneaux([[(-3.0 + q * C(a), y * k, 1.0 + q * S(a)) for a in np.linspace(.2, math.pi - .2, 11)] for q, k in ((1.12, 2.0), (1.16, 2.0), (1.16, 2.92), (1.12, 2.92))], FER, "metal", ferme=False)      # garde-boue
        t = np.linspace(0, 1, 15); a = .15 + t * 1.75; ext = np.stack([-3.2 + 3.35 * (1 - C(a)) * .95, y * (2.1 - .35 * t), 1.9 + 3.25 * S(a)], -1); d = np.gradient(ext, axis=0); nn = np.stack([-d[:, 2], 0 * t, d[:, 0]], -1); nn /= np.linalg.norm(nn, axis=1)[:, None]; inte = ext - nn * (.55 - .15 * t)[:, None]
        for e in (0, .28): treille(ext - [0, y * e, 0], inte - [0, y * e, 0], .13, 14)
        s.poutre((2.4, y * .62, .72), (2.4, y * .5, 3.4), .26, FER, h=.34); s.poutre((2.4, y * .5, 3.4), (1.5, y * .8, 4.4), .2, FER); s.poutre((2.4, y * .75, 1.2), (2.75, y * .6, 3.6), .07, FER, "metal", cotes=6)
        for x0, zt, cou in ((-5.5, 6.7, .75), (-9.0, 6.2, .55)):         # les deux mâts courbes
            t = np.linspace(0, 1, 11); ax = np.stack([x0 + cou * (1 - (2 * t - 1) ** 2) * -.6 + .5 * t, 0 * t + y * 1.15, 1.6 + (zt - 1.6) * t], -1); w = (.26 - .10 * t)[:, None] * [1, 0, 0]
            for e in (-.1, .1): treille(ax - w + [0, e, 0], ax + w + [0, e, 0], .075, 10)
        hau = lambda a, b, c=lin((150, 140, 96)): s.poutre(a, b, .028, c, cotes=3); hau((-5., y * 1.15, 6.65), (-1.5, y * 1.6, 7.2)); hau((-5., y * 1.15, 6.6), (-7.6, y * 1.1, 1.8)); hau((-5., y * 1.15, 6.5), (-6.8, y * 1.1, 1.8)); hau((-8.5, y * 1.15, 6.1), (-10.3, y * 1.2, 2.0)); hau((-8.5, y * 1.15, 6.1), (-9.9, y * 1.2, 2.6)); hau((-8.5, y * 1.15, 6.1), (-5., y * 1.15, 5.4))
    for x, zz in ((-5., 6.7), (-8.5, 6.2)): s.poutre((x, -1.2, zz), (x, 1.2, zz), .13, FER, "metal", cotes=8)
    PONT = lin((56, 52, 50)); RO = lin((104, 64, 50)); s.boite((-6.3, 0, .62), (8.8, 1.5, .30), FER); [s.boite((-6.3, e * .95, .55), (8.8, .16, .42), FER) for e in (-1, 1)]; s.boite((-6.4, 0, .95), (8.4, 2.5, .07), PONT, "metal"); s.poutre((-3.0, -2.2, 1.0), (-3.0, 2.2, 1.0), .34, FER, cotes=8); s.boite((-3.0, 0, 1.0), (1.7, 3.3, .75), FER)
    for x in (-10.2, -9., -7.8, -6.6, -5.4, -4.2): s.boite((x, 0, .52), (.10, 2.6, .36), FER); clous([((x, e * 1.32, .72), (0, e, 0)) for e in (-1, 1)], .05, CLOU * 1.5)
    s.boite((-3.7, 0, 1.75), (1.9, 2.3, .95), PONT); s.boite((-3.7, 0, 2.7), (2., 2.4, .06), FER); [s.boite((-3.7 + .3 * k, e * 1.17, 1.95), (.2, .04, .55), FER * .5) for k in (-2, -1, 0, 1, 2) for e in (-1, 1)]; s.garde([(-4.6, -1.15, 2.75), (-2.8, -1.15, 2.75), (-2.8, 1.15, 2.75)], .95, FER, pas=.6, l=.035)
    for x, y0, t, c in ((-5.6, -.7, (1.3, 1., 1.25), lin((78, 74, 70))), (-6.9, -.75, (.9, .85, 1.5), lin((112, 112, 106))), (-7.9, -.7, (.8, .8, .9), lin((64, 66, 66))), (-6.9, .3, (1.1, .6, .8), lin((58, 56, 54)))): s.boite((x, y0, 1.0), t, c, "metal"); [s.boite((x, y0 - t[1] / 2 - .02, 1.15 + .13 * k), (t[0] * .75, .03, .05), FER * .6, "metal") for k in range(int((t[2] - .3) / .13))]
    s.tuyau([(-5.4, -.9, 2.2), (-5.4, -.9, 3.1), (-5.6, -.9, 3.35)], .08, RO, "metal", n=8); s.tuyau([(-6.8, .4, 1.8), (-6.8, .4, 2.5), (-7.6, .3, 2.6), (-8.4, .3, 2.45)], .05, lin((160, 100, 60)), "metal", n=6)
    CU = lin((138, 88, 52)); s.dans((-9.7, 0, 1.62), 0, 0, math.pi / 2); s.tour([(.03, -1.52), (.45, -1.50), (.76, -1.42), (.86, -1.28), (.86, 1.28), (.76, 1.42), (.45, 1.50), (.03, 1.52)], 26, np.array([CU * .7, CU * .8, CU, CU * 1.05, CU * 1.05, CU, CU * .8, CU * .7]), "bois"); [s.tour([(.86, h - .05), (.895, h - .05), (.895, h + .05), (.86, h + .05)], 26, FER * 1.4, "metal", rond=False) for h in (-1.2, -.6, 0, .6, 1.2)]; s.fin()                                                                # la cuve en travers, cerclée
    for y in (-.24, .24): s.tuyau([(-10.62, y, .55), (-10.64, y, 2.3), (-10.3, y, 2.72), (-9.7, y, 2.72)], .028, lin((168, 160, 146)), "metal", n=5)
    for k in range(7): s.poutre((-10.63, -.24, .65 + .26 * k), (-10.63, .24, .65 + .26 * k), .04, lin((168, 160, 146)), "metal")
    s.dans((-8.75, 0, 3.0), 0, 0, math.pi / 2); s.tour([(.03, -1.05), (.28, -1.), (.38, -.8), (.38, .8), (.28, 1.), (.03, 1.05)], 16, lin((78, 80, 82)), "metal"); s.fin(); s.boite((-8.75, 0, 2.45), (.7, 1.5, .22), FER); s.boite((-8.0, -.75, 2.5), (.8, .8, 1.), lin((64, 66, 68)), "metal"); s.boite((-7.95, .65, 1.9), (.75, .65, 1.2), lin((168, 164, 154)), "metal"); [s.boite((-7.55, .65, 2.05 + .16 * k), (.03, .5, .06), FER, "metal") for k in range(6)]
    # l'escalier de la machine au flanc, son palier et la porte arrière
    nm = 17; X, Zs = np.linspace(-6.9, -2.75, nm), np.linspace(1.15, 5.2, nm)
    for x, zz in zip(X, Zs): s.boite((x, 1.62, zz), (.30, .92, .045), RO, "metal")
    for y in (1.12, 2.12):
        s.poutre((X[0] - .15, y, Zs[0] - .1), (X[-1] + .1, y, Zs[-1]), .06, FER, h=.26)
        for q in (.5, 1.): s.poutre((X[0], y, Zs[0] + q), (X[-1], y, Zs[-1] + q), .035, FER, cotes=4)
        for x, zz in zip(X[::2], Zs[::2]): s.poutre((x, y, zz), (x, y, zz + 1.), .03, FER, cotes=3)
    s.boite((-1.95, 1.62, 5.18), (1.7, 1.1, .07), RO, "metal"); s.garde([(-2.75, 2.16, 5.25), (-1.1, 2.16, 5.25)], 1., FER, pas=.42, l=.03, m="metal"); s.poutre((-2.6, 1.6, 5.1), (-1.0, 1.4, 4.4), .1, FER); s.dans((-1.02, 1.62, 5.25), .45); s.boite((0, 0, 0), (.07, .8, 1.75), BOIS * .8, "bois"); s.boite((-.05, 0, 1.75), (.35, 1.05, .10), ARDOISE, "mat"); s.fin()
    for k in range(6): s.boite((-6.4, -1.55 - .11 * (5 - k), .30 + .12 * k), (1.1, .22, .04), RO, "metal")
    for y in (-1.28, 1.28): s.garde([(-10.7, y, .98), (-7.4, y, .98)], .9, FER, pas=1.1, l=.035)
    s.tuyau([(-10.95, -1.45, .55), (-11.05, 0, .55), (-10.95, 1.45, .55)], .06, FER, "metal", n=6); [s.tuyau([(-10.9, e * 1.35, .6), (-10.95, e * 1.35, 1.5), (-10.75, e * 1.25, 1.75)], .035, FER, "metal", n=5) for e in (-1, 1)]; s.boite((-7.2, 1.3, .98), (.32, .30, .95), ROUGE, "mat")      # la bâche rouge accrochée au flanc
    passager(-4.2, -.5, 2.76, .2); passager(-5.9, .7, 1.02, 2.6); return s


def carrousel():                                                     # cotes du LiDAR : chéneau 21,2 m, fronton 22,5 m, lanterne 27,5 m, galerie 14,6 m ; sol 6,6 m
    s = Objet("carrousel", (-73.95, 49.38, 6.6), 0, sale=.16); g = np.random.default_rng(3); BET, ROUGE, OR, VERT = lin((172, 168, 158)), lin((206, 74, 56)), lin((150, 112, 54)), lin((44, 58, 54)); n = 24; A = np.linspace(0, 2 * math.pi, n + 1); q = lambda r, a, zz: (r * math.cos(a), r * math.sin(a), zz)
    s.tour([(8.0, .3), (0, .3)], 32, lin((120, 112, 104)), "mat"); s.tour([(7.6, 7.75), (8.9, 7.75), (8.9, 8.05), (0, 8.05)], 32, np.array([BET, BET, BET, lin((112, 84, 62))]), "mat"); s.tour([(8.1, 3.95), (8.1, 4.25), (4, 4.25)], 32, BET, "mat"); s.tour([(4, 3.95), (8.1, 3.95)], 32, BET * .5, "mat")
    for k in range(n):                                              # la résille de béton, sur deux étages : une croix, puis un V
        a, b = A[k], A[k + 1]; m = (a + b) / 2; s.poutre(q(8, a, 0), q(8, a, 7.8), .30, BET, "mat", h=.30, haut=(math.cos(a), math.sin(a), 0))
        for zz in (.12, 3.9, 7.6): s.poutre(q(8, a, zz), q(8, b, zz), .26, BET, "mat", h=.34)
        u = (math.cos(m), math.sin(m), 0)
        if k % 2: P = ((a, .2, b, 3.8), (b, .2, a, 3.8), (a, 4.2, b, 7.5), (b, 4.2, a, 7.5))
        else: P = ((a, .2, m, 3.8), (b, .2, m, 3.8), (a, 7.5, m, 4.2), (b, 7.5, m, 4.2))
        for a_, z1, b_, z2 in P: s.poutre(q(8, a_, z1), q(8, b_, z2), .20, BET, "mat", haut=u)
    s.tour([(2.4, .3), (2.3, 13.5)], 12, lin((134, 40, 38)), "mat"); s.tour([(2.6, 8.05), (2.7, 9.6), (1.9, 10.0), (2.2, 13.6)], 16, np.array([OR * .7, ROUGE * .45, OR * .7, ROUGE * .3]), "mat")
    for k in range(12): a = 2 * math.pi * (k + .5) / 12; s.poutre(q(7.4, a, 8), q(7.4, a, 14.2), .20, lin((48, 56, 54)), cotes=6); (k % 3 == 0) and s.tour([(0, 0)], 1, VERT) if 0 else None
    for k in range(6): a = 2 * math.pi * k / 6 + .3; s.dans(q(7.0, a, 8.05), a); s.tour([(.42, 0), (.30, 1.6), (.24, 2.6), (.36, 4.2), (.52, 6.0)], 8, np.array([lin((150, 50, 46)) * f for f in (.8, 1, 1.1, 1, .7)]), "toile", rond=False); s.fin()     # les tentures rouges
    for k in range(14):                                              # les créatures : des corps de poissons et de coques, à l'échelle, sans prétendre au portrait
        r_, zz, nn = ((5.4, 9.2, 8), (5.4, 9.2, 8))[0] if k < 8 else (5.2, 5.4, 6); a = 2 * math.pi * k / nn + (.2 if k < 8 else .5); c = lin(((122, 92, 62), (86, 108, 100), (150, 104, 70), (98, 78, 72))[k % 4]); s.dans(q(r_, a, zz), a + math.pi / 2, .12 * (-1) ** k); s.tuyau([(-1.5, 0, .5), (-1.1, 0, .2), (-.3, 0, 0), (.5, 0, .05), (1.1, 0, .2), (1.45, 0, .25)], [.06, .28, .55, .62, .42, .10], c, "metal", n=8); s.faces([(-1.4, 0, .45), (-2.0, 0, 1.2), (-1.8, 0, .4), (-2.0, 0, -.2)], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], c * 1.2, "metal"); s.poutre((0, 0, .4), (0, 0, 4 if k < 8 else 2.2), .07, OR, "metal", cotes=5); s.fin()
    s.garde([q(8.7, a, 8.05) for a in A], 1.1, VERT, pas=1.2, l=.045)
    # l'auvent : plafond rouge, corniche dorée, seize frontons peints qui s'évasent, amortissements, lampes sur crosses
    s.tour([(2.4, 14.4), (7.4, 13.9), (9.3, 13.3)], 48, np.array([lin((92, 26, 26)), lin((118, 34, 32)), lin((96, 34, 30))]), "mat"); s.tour([(9.3, 13.3), (9.55, 13.35), (9.6, 13.6), (9.75, 13.9), (9.7, 14.05)], 48, np.array([OR * .6, OR, ROUGE * .5, OR, OR * .7]), "mat")
    for k in range(64): a = 2 * math.pi * k / 64; s.poutre(q(8.5, a, 13.42), q(9.62, a, 13.62), .10, OR * .8, "mat", h=.18)
    m = 16; B = np.linspace(0, 2 * math.pi, m + 1)
    for k in range(m):
        a, b = B[k], B[k + 1]; T = np.linspace(a, b, 7); hb = [14.05] * 7; w = np.sin(np.linspace(0, math.pi, 7)); re = lambda zz: 9.7 + (zz - 14.05) * .82; t_ = lin(((92, 128, 140), (120, 142, 138), (84, 112, 128), (128, 122, 96))[k % 4])
        lo, hi = [14.32 + .12 * x for x in w], [15.55 + .42 * x for x in w]; rg = [[q(re(zz), t, zz) for t, zz in zip(T, L)] for L in (hb, lo, [.5 * (x + y) for x, y in zip(lo, hi)], hi, [x + .28 for x in hi])]
        s.anneaux(rg[:2], OR * .75, "mat", ferme=False, rond=False); s.anneaux(rg[1:4], np.array([t_, t_ * [1.15, 1.1, .95], t_]), "mat", ferme=False); s.anneaux(rg[3:], OR * 1.05, "mat", ferme=False, rond=False); s.anneaux([r[::-1] for r in (rg[0], rg[4])], lin((92, 70, 48)), "mat", ferme=False)
        s.tuyau([q(re(z_) + .12, a, z_) for z_ in (13.9, 14.6, 15.3, 15.9, 16.35)], [.20, .26, .17, .24, .05], OR * g.uniform(.8, 1.1), "mat", n=6)
        for f in (.28, .72):
            c = a + (b - a) * f; s.tuyau([q(re(15.9) + .05, c, 15.9), q(re(16.6), c, 16.7), q(re(16.9) + .3, c, 16.95), q(re(16.9) + .75, c, 16.75)], .025, VERT, "metal", n=3); s.dans(q(re(16.9) + .75, c, 16.62)); s.tour([(.02, .13), (.12, .06), (.12, -.06), (.02, -.13)], 6, lin((232, 226, 208)), "verre"); s.fin()
    # le toit de toile rouge, 24 pans cousus de clair, et la lanterne
    for k in range(24):
        a, b = A[k], A[k + 1]; c = lin((226, 96, 74)) * (1.0 if k % 2 else .86); s.anneaux([[q(r, a, zz), q(r, (a + b) / 2, zz + .05), q(r, b, zz)] for r, zz in ((9.35, 14.62), (7, 15.72), (4.4, 16.95), (2.1, 17.95))], c, "toile", ferme=False); s.poutre(q(9.35, a, 14.67), q(2.1, a, 18.0), .07, lin((228, 176, 150)), "toile", cotes=3)
    s.tour([(9.35, 14.62), (9.9, 14.5), (10.4, 15.0)], 48, lin((96, 82, 66)), "metal"); s.tour([(1.75, 17.9), (1.55, 18.6), (1.5, 18.9), (1.95, 20.4), (2.05, 20.5), (2.05, 20.7), (.2, 21.15)], 16, np.array([OR, VERT, VERT, VERT, OR, lin((150, 148, 142)), lin((168, 166, 160))]), "metal")
    for k in range(16): a = 2 * math.pi * (k + .5) / 16; s.dans(q(1.78, a, 19.25), a); s.boite((0, 0, 0), (.06, .42, .95), lin((206, 190, 130)), "verre"); s.fin()
    s.poutre((0, 0, 21), (0, 0, 23.1), .06, OR, "metal", cotes=5); s.faces([(0, 0, 22.5), (.7, 0, 22.75), (.55, 0, 22.25), (0, 0, 22.1)], [(0, 1, 2, 3), (3, 2, 1, 0)], OR, "metal"); s.tuyau([q(.42, a, 21.9) for a in np.linspace(0, 6.283, 9)], .025, OR, "metal", n=3)
    # la cabine rose, l'ascenseur brun, l'escalier, l'enceinte à affiches et les guichets
    s.dans((-1.05, -10.8, 0), 0); s.boite((0, 0, 8.0), (3.4, 2.4, 2.7), lin((188, 52, 92))); s.boite((0, 0, 10.7), (3.9, 2.9, .22), lin((52, 48, 48)), evase=(.8, .7)); s.boite((0, 0, 7.8), (3.6, 2.6, .2), VERT); s.boite((-.9, -1.21, 8.9), (.8, .05, 1.1), lin((60, 70, 76)), "verre"); s.boite((1.72, 0, 8.9), (.05, 1.1, 1.1), lin((60, 70, 76)), "verre")
    for x in (-1.5, 0, 1.5): s.poutre((x, -1.22, 8), (x, -1.22, 10.7), .08, VERT); s.poutre((x, -1.0, 0), (x, -1.0, 7.8), .16, VERT)
    s.fin(); s.boite((12.05, 2.2, 0), (2.15, 2.15, 11.6), lin((98, 58, 42))); s.boite((12.05, 2.2, 11.6), (2.6, 2.6, .25), lin((46, 44, 42)), evase=(.9, .9))
    for k in range(9): s.boite((12.05, 2.2, .2 + 1.27 * k), (2.24, 2.24, .09), lin((56, 44, 40)))
    s.boite((10.0, 2.0, 7.8), (2.4, 1.6, .2), VERT); s.garde([(8.8, 1.2, 8.0), (11.0, 1.2, 8.0)], 1.1, VERT, l=.045); s.garde([(8.8, 2.8, 8.0), (11.0, 2.8, 8.0)], 1.1, VERT, l=.045)
    st = [(-2.6 - .27 * k, -10.6 + .16 * k * .0, 7.8 - .26 * k) for k in range(30)]
    for k in range(30): a = -1.85 - .042 * k; s.dans(q(10.3, a, 7.8 - .26 * k), a); s.boite((0, 0, 0), (1.3, .46, .05), lin((74, 80, 78)), "metal"); s.fin()
    for r_ in (9.65, 10.95): s.tuyau([q(r_, -1.85 - .042 * k, 7.7 - .26 * k) for k in range(0, 31, 3)], .09, VERT, n=4); s.tuyau([q(r_, -1.85 - .042 * k, 8.8 - .26 * k) for k in range(0, 31, 3)], .03, VERT, "metal", n=4)
    aff = [(196, 158, 98), (214, 200, 168), (92, 138, 156), (182, 78, 58), (206, 178, 120), (228, 224, 214)]
    E = [q(13.6 + (1.2 if k % 2 == 0 else 0) * 0, a, 0) for k, a in enumerate(np.linspace(-2.05, -.02, 15))]
    for k, (a, b) in enumerate(zip(E, E[1:])):
        a, b = np.array(a), np.array(b); d = unit(b - a); no = np.array([d[1], -d[0], 0]); L = np.linalg.norm(b - a); c = (a + b) / 2; s.poutre(a, a + [0, 0, 2.7], .14, VERT); s.dans(c, math.atan2(d[1], d[0])); s.boite((0, 0, .1), (L, .06, 2.1), lin((36, 48, 46))); s.boite((0, -.05, .5), (L * .52, .05, 1.35), lin(aff[k % 6]), "toile"); s.boite((0, .8, 2.35), (L * 1.05, 2.2, .10), lin((92, 104, 104)), evase=(1, .9)); s.fin()
        for j in range(5): p = a + (b - a) * (j + .5) / 5; s.poutre(p + [0, 0, 2.2], p + [0, 0, 2.75], .03, VERT, "metal", cotes=3)
    # l'entrée nord : grande grille d'écume et de tentacules, en fer
    s.dans((9.0, 15.4, 0), math.radians(62)); s.boite((0, 0, 4.4), (7.5, 2.2, .12), VERT)
    for x in (-3.5, 0, 3.5): s.poutre((x, -1, 0), (x, -1, 4.4), .16, VERT); s.poutre((x, 1, 0), (x, 1, 4.4), .16, VERT)
    for k in range(9): x = -3.6 + .9 * k; e = (-1) ** k; h = g.uniform(1.4, 3.2); s.tuyau([(x, -1.1, .4), (x + .3 * e, -1.35, 2.4), (x - .25 * e, -1.2, 4.4), (x + .2 * e, -1.1, 4.4 + h * .7), (x + .7 * e, -1.1, 4.4 + h), (x + 1.0 * e, -1.1, 4.3 + h * .75)], [.12, .16, .15, .12, .08, .02], lin((92, 104, 88)) if k % 2 else lin((116, 78, 60)), "metal", n=5)
    s.fin(); return s


def nefs(z):                                                         # ossature sous le toit que roofer a reconstruit : poteaux de béton, poutres de roulement, fermes d'acier
    ax = np.array([.2120, -.9773]); a = math.radians(1.27); ax = np.array([ax[0] * math.cos(a) - ax[1] * math.sin(a), ax[0] * math.sin(a) + ax[1] * math.cos(a)]); s = Objet("nefs_ossature", (148, 75, 6.2), math.atan2(ax[1], ax[0]), sale=.45); FE, BE = lin(BRUN), lin((150, 145, 134)); L = [-5.75, 12.6, 27.1, 45.6]; pas = 7.0; S = np.arange(6.3, 182, pas)      # x le long de la nef, y vers l'est ; hauteurs au-dessus de 6,2 m
    s.o = (148, 75, 6.2); EG = [13.2, 11.8, 11.8, 12.8]; F_ = [(3.4, 19.3), (19.8, 16.3), (36.2, 19.5)]
    for i, x in enumerate(S):
        for k, y in enumerate(L):                                    # poteaux : béton jusqu'à la poutre, acier au-dessus
            c = BE if k in (1, 2, 3) else FE; s.boite((x, y, 0), (.55, .75, 8.4) if k else (.34, .5, 8.4), c, "mat" if k else "peinture"); s.poutre((x, y, 8.4), (x, y, EG[k]), .30, FE if k in (0,) else BE, "mat" if k else "peinture")
        for k, (yf, zf) in enumerate(F_):                            # ferme : arbalétriers, entrait, contre-fiches
            y0, y1 = L[k], L[k + 1]; za, zb = EG[k], EG[k + 1]; h = min(za, zb) - .1; s.poutre((x, y0, za), (x, yf, zf), .13, FE, h=.24); s.poutre((x, yf, zf), (x, y1, zb), .13, FE, h=.24); s.poutre((x, y0, h), (x, y1, h), .11, FE); s.poutre((x, yf, h), (x, yf, zf), .08, FE, cotes=3)
            for f in (.5,): p = (x, y0 + (yf - y0) * f, za + (zf - za) * f); r = (x, y1 + (yf - y1) * f, zb + (zf - zb) * f); s.poutre((x, yf, h), p, .08, FE, cotes=3); s.poutre((x, yf, h), r, .08, FE, cotes=3)
        if x > 33: s.boite((x, 54.6, 0), (.34, .5, 9.6), FE); s.poutre((x, 45.6, 12.5), (x, 54.6, 9.3), .13, FE, h=.24); s.poutre((x, 45.6, 9.4), (x, 54.6, 9.6), .09, FE)
    xa, xb = S[0], S[-1]
    for k, y in enumerate(L): s.poutre((xa, y, 8.7), (xb, y, 8.7), .42 if k else .35, BE if k in (1, 2, 3) else FE, "mat" if k else "peinture", h=.85); s.poutre((xa, y, 11.2), (xb, y, 11.2), .2, FE, h=.35)
    s.poutre((34, 54.6, 9.5), (xb, 54.6, 9.5), .3, FE, h=.6)
    for k, (yf, zf) in enumerate(F_):                                # pannes et faîtières
        for f in (.33, .66, 1.):
            for y, zz in ((L[k], EG[k]), (L[k + 1], EG[k + 1])): s.poutre((xa, y + (yf - y) * f, zz + (zf - zz) * f), (xb, y + (yf - y) * f, zz + (zf - zz) * f), .09, FE, cotes=3)
    for i in range(0, len(S) - 1, 4):                                # contreventement des longs pans
        for y in (L[0], L[3]): x0, x1 = S[i], S[i + 1]; s.poutre((x0, y, 8.9), (x1, y, 11.1), .08, FE); s.poutre((x1, y, 8.9), (x0, y, 11.1), .08, FE)
    return s


def bateau():                                                        # le bateau à roues à aubes amarré au quai : 90 m ; pont 4,65 m, pont soleil 7,1 m, eau à 2,25 m
    d = np.array([74., 41.]); d /= np.hypot(*d); c = np.array([-209, 120.]) + np.array([-d[1], d[0]]) * -.6; s = Objet("bateau", (c[0], c[1], 2.25), math.atan2(d[1], d[0]), sale=.10); B, GR, VI, RO = lin((236, 236, 232)), lin((108, 114, 118)), lin((52, 66, 76)), lin((150, 40, 40)); g = np.random.default_rng(5)
    X = np.array([-45, -44, -38, -20, 0, 20, 32, 38, 42, 44.5]); W = np.array([4.6, 5.4, 5.9, 6.0, 6.0, 6.0, 5.5, 4.0, 2.1, .25]); co = lambda e, zz, k=1.: [(x + (0 if x < 30 else (zz - 1) * .35 * (x - 30) / 14), y * w * (e if x < 30 else e * min(1, .75 + .1 * zz)), zz) for y, XX, WW in ((-1, X, W), (1, X[::-1], W[::-1])) for x, w in zip(XX, WW)]
    s.anneaux([co(.93, -.4), co(.96, .15), co(.97, .2), co(1., 1.0), co(1.02, 2.35)], np.array([lin((120, 34, 36)), lin((120, 34, 36)), lin((40, 52, 86)), B, B]), rond=False); s.faces(co(1.02, 2.4), [tuple(range(20))], GR, "mat")
    n = len(X); p = co(1.02, 2.4); av = p[6:14]; s.garde([(x, y, 2.4) for x, y, _ in av], 1.0, B, pas=2.0, l=.05)
    s.boite((-2.5, 0, 2.4), (74, 10.6, 2.25), B); s.boite((-2.5, 0, 4.65), (76.5, 12.1, .22), B)                     # pont supérieur : cabines vitrées d'un bout à l'autre
    for y in (-1, 1):
        for zz, x0, x1, h, dy in ((2.75, -36, 31, 1.55, 5.32), (.95, -40, 28, .85, 5.96)):
            for x in np.arange(x0, x1, 3.05):
                if abs(x + 2) > 3.5 or zz < 2: s.boite((x + 1.3, y * dy, zz), (2.35, .05, h), VI, "verre")
        s.garde([(-40, y * 5.95, 4.87), (34, y * 5.95, 4.87)], 1.0, lin((214, 216, 216)), pas=2.6, l=.045)
        for x, l, h in ((-1.5, 9.0, 4.6), (-35.5, 9.5, 4.3)):         # tambours des roues à aubes
            r = l / 2; P = [(x + r * math.cos(a), h * math.sin(a) + .1) for a in np.linspace(0, math.pi, 11)]; s.anneaux([[(px, y * yy, pz) for px, pz in P] for yy in (5.6, 7.7)], B, ferme=False, rond=False); s.faces([(px, y * 7.7, pz) for px, pz in P] + [(x, y * 7.7, .1)], [((i, i + 1, 11) if y < 0 else (i + 1, i, 11)) for i in range(10)], B * .97)
            for k in range(9): a = math.pi * (k + .5) / 9; s.poutre((x + .6 * math.cos(a), y * 7.74, .1 + .6 * math.sin(a)), (x + r * .86 * math.cos(a), y * 7.74, .1 + h * .86 * math.sin(a)), .22, RO, h=.06, haut=(0, 1, 0))
    s.garde([(-40, -5.95, 4.87), (-40, 5.95, 4.87)], 1.0, lin((214, 216, 216)), pas=2.4, l=.045); s.garde([(34, -5.95, 4.87), (36.2, -3, 4.87), (36.8, 0, 4.87), (36.2, 3, 4.87), (34, 5.95, 4.87)], 1.0, lin((214, 216, 216)), pas=2, l=.045)
    s.tour([(6.0, 4.65), (6.0, 4.87), (0, 4.88)], 16, GR * .9, a0=-math.pi / 2, a1=math.pi / 2, rond=False) if 0 else s.boite((-2.5, 0, 4.871), (76, 11.7, .02), GR, "mat")
    s.boite((-1, 0, 4.88), (19.5, 5.6, .35), lin((196, 198, 200)), evase=(.97, .9)); s.boite((-1, 0, 5.23), (8, 1.4, .06), lin((60, 64, 68)), "verre"); s.boite((31.0, 0, 4.88), (3.0, 3.6, 1.9), B, evase=(.92, .92)); s.boite((32.42, 0, 5.75), (.12, 3.1, .8), VI, "verre")
    for y in (-1, 1): s.boite((31.2, y * 1.72, 5.75), (2.0, .1, .8), VI, "verre")
    s.poutre((30.5, 0, 6.8), (30.5, 0, 9.0), .10, B); s.poutre((-1, 1, 5), (-1, 1, 7.4), .09, B); s.boite((30.5, 0, 8.4), (.2, 1.4, .1), B)
    for k in range(9): x, y = g.uniform(-34, 27), g.uniform(-4, 4); (abs(x + 1) > 11) and (s.dans((x, y, 4.9)), s.tour([(.03, 0), (.03, 2.1)], 4, ACIER_), s.tour([(1.2, 1.95), (.05, 2.35)], 4, lin((238, 236, 228)), "toile", rond=False), s.fin())
    for k in range(3): s.boite((-39.9, -3 + 3 * k, 2.8), (.1, 1.8, 1.4), VI, "verre")
    # le ponton de croisière et sa passerelle
    s.boite((-14, -13.2, -.2), (74, 7.6, 1.2), lin((74, 72, 70)), "mat"); s.tour([(3.8, -.2), (3.8, 1.0), (0, 1.0)], 12, lin((74, 72, 70)), "mat", a0=-math.pi / 2, a1=math.pi / 2, rond=False) if 0 else None; s.garde([(22, -16.9, 1.0), (-50, -16.9, 1.0)], 1.0, lin((92, 112, 116)), pas=3, l=.05)
    s.poutre((-3.6, -9.8, 1.1), (-3.6, -5.6, 2.5), 1.1, lin((120, 124, 124)), "metal", h=.12); return s


ACIER_ = lin(ACIER)


def barge():                                                         # la barge-restaurant et ses quatre passerelles : terrasse à 9,9 m, quai à 6,6 m
    d = np.array([math.cos(math.radians(28.4)), math.sin(math.radians(28.4))]); c = np.array([-136.0, 160.0]); s = Objet("barge", (c[0], c[1], 2.25), math.radians(28.4), sale=.4); N, G, B = lin((58, 58, 60)), lin((112, 112, 110)), lin((214, 214, 208))
    s.boite((0, 0, -.6), (46, 17.5, 2.2), N); s.boite((1, 0, 1.6), (40, 13.5, 5.6), lin((84, 80, 76))); s.boite((0, 0, 7.2), (43, 15.8, .35), G)
    for y in (-1, 1):
        for x in np.arange(-18, 20, 3.3): s.boite((x, y * 6.78, 2.2), (2.5, .06, 2.0), lin((48, 58, 64)), "verre"); s.boite((x, y * 6.78, 4.9), (2.5, .06, 1.7), lin((48, 58, 64)), "verre")
    for x in np.arange(-22, 23, 4.4): s.poutre((x, 8.3, 1.6), (x, 8.3, 7.2), .16, B); s.poutre((x, -8.0, 1.6), (x, -8.0, 7.2), .16, B)
    s.garde([(-22.5, -8.2, 1.6), (-22.5, 8.6, 1.6), (22.5, 8.6, 1.6), (22.5, -8.2, 1.6)], 1.0, B, pas=2.5, l=.05); s.garde([(-21.3, -7.7, 7.55), (-21.3, 7.7, 7.55), (21.3, 7.7, 7.55), (21.3, -7.7, 7.55), (-21.3, -7.7, 7.55)], 1.05, B, pas=2.2, l=.05)
    s.boite((1.5, 1.0, 7.55), (17, 7.0, 3.3), lin((74, 72, 72))); s.boite((1.5, 1.0, 10.85), (18, 8.0, .25), lin((96, 96, 96)))
    for x in np.arange(-5.5, 9.5, 2.5): s.boite((x, -2.52, 8.0), (2.0, .06, 2.2), lin((48, 58, 64)), "verre")
    g = np.random.default_rng(9)
    for k in range(16): x = g.uniform(-20, -9) if k < 11 else g.uniform(12, 20); y = g.uniform(-6, 6.5); s.boite((x, y, 7.55), (.8, .8, .74), lin((176, 166, 148)) * g.uniform(.7, 1.05), "mat"); k % 4 == 0 and (s.dans((x, y, 7.55)), s.tour([(.03, 0), (.03, 2.2)], 4, ACIER_), s.tour([(1.4, 2.0), (.05, 2.5)], 6, lin((224, 214, 190)), "toile", rond=False), s.fin())
    # passerelles : deux longues poutres en treillis chacune, du quai à la terrasse
    for (xq, yq), (xb, yb) in (((-132.4, 125.6), (-147.6, 151.2)), ((-139.8, 121.6), (-152.6, 148.6))) if 0 else (((-131.8, 125.4), (-143.6, 150.2)), ((-137.2, 122.6), (-149.6, 147.6)), ((-105.2, 140.6), (-114.8, 164.0)), ((-111.4, 137.2), (-121.8, 160.8))):
        L = lambda x, y: ((x - c[0]) * d[0] + (y - c[1]) * d[1], -(x - c[0]) * d[1] + (y - c[1]) * d[0]); a, b = np.array([*L(xq, yq), 4.45]), np.array([*L(xb, yb), 7.65]); t = unit(b - a); w = unit([-t[1], t[0], 0]) * .85; s.poutre(a, b, 1.6, lin((120, 122, 120)), "metal", h=.1); n = 11
        for e in (-1, 1):
            for zz in (-.15, 1.15): s.poutre(a + w * e + [0, 0, zz], b + w * e + [0, 0, zz], .14, lin((112, 124, 128)))
            for k in range(n): p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; s.poutre(p + w * e + [0, 0, -.1], p + w * e + [0, 0, 1.15], .07, lin((112, 124, 128))); s.poutre(p + w * e + [0, 0, -.1 if k % 2 else 1.15], q + w * e + [0, 0, 1.15 if k % 2 else -.1], .07, lin((112, 124, 128)), cotes=3)
    return s


PYLONES = [(-210.2, 41.2, 25.4), (-148.4, -60.5, 25.5), (108.0, 108.2, 25.4), (-61.4, 37.5, 25.4)]                                         # mâts d'éclairage des anciens chantiers
MATS = [(11.2, -34.1), (87.2, -17.4), (160.3, 152.0), (220.5, 69.4)]                                                               # grands mâts à deux têtes de l'esplanade
LANTERNES = [(-178.1, -76.6), (38.6, -70.5), (-124.6, -87.3), (72.3, -88.0), (-139.9, -104.6), (47.1, -108.5), (51.3, -126.7), (-28.1, -145.1), (32.3, -99.9), (-126.9, -104.2), (-230.8, -166.2), (217.7, -134.0), (131.9, -142.1), (234.3, -146.7), (39.9, -150.8), (177.1, -152.1), (-81.2, -161.6), (0.2, -168.6), (-101.7, -59.2), (-125.2, -64.9), (-111.5, -134.6), (-206.4, -173.6), (-241.1, -177.0), (56.5, -163.3), (37.6, -165.3), (87.4, -160.1), (106.1, -158.4), (188.2, -157.5), (-225.6, -175.4), (-233.1, -190.9), (-204.4, -203.6), (-202.6, -224.6), (-115.8, -164.9)]


def pylones(z):
    s = Objet("pylones", (0, 0, 0), sale=.5, bas=-50); c = lin((132, 78, 62))
    for x, y, h in PYLONES:
        s.dans((x, y, z(x, y)), .5); s.boite((0, 0, 0), (2.1, 2.1, 3.0), lin((92, 58, 48))); e = lambda t: 1.0 - .22 * t; s.treillis(0, 0, lambda t: [(e(t) * i, e(t) * j, 3.0 + (h - 4.2) * t) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 10, .11, c); s.boite((0, 0, h - 1.2), (2.2, 2.2, .12), c); s.garde([(i * 1.05, j * 1.05, h - 1.1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], 1.1, c, pas=1.1, l=.05)
        for a in range(4): s.dans((0, 0, h - .1), a * math.pi / 2); s.boite((1.2, 0, 0), (.35, .75, .5), lin((82, 82, 84)), "metal"); s.boite((1.39, 0, .05), (.03, .62, .4), lin((220, 222, 214)), "verre"); s.fin()
        s.poutre((0, 0, h - 1), (0, 0, h + 1.6), .05, c, cotes=3); s.fin()
    return s


def eclairage(z):
    s = Objet("lampadaires", (0, 0, 0), sale=.25, bas=-50); C = lin((92, 70, 58)); K = lin((72, 52, 44))
    for x, y in MATS:
        s.dans((x, y, z(x, y)), (x * 7 + y) % 3); s.tour([(.16, 0), (.13, 1.2), (.10, 6), (.07, 11.2)], 7, C); s.poutre((0, -.85, 9.2), (0, .85, 9.2), .07, C)
        for e in (-1, 1): s.boite((0, e * .95, 9.12), (.42, .62, .16), lin((58, 56, 56)), "metal"); s.boite((0, e * .95, 9.09), (.34, .5, .03), lin((230, 228, 214)), "verre")
        s.fin()
    for x, y in LANTERNES:                                           # la lanterne à chapeau plat des rues du quartier : 5 m
        s.dans((x, y, z(x, y))); s.tour([(.11, 0), (.11, .9), (.065, 1.0), (.055, 4.05), (.09, 4.1)], 5, K); s.tour([(.10, 4.1), (.17, 4.55)], 5, lin((206, 206, 192)), "verre")
        for k in range(4): a = k * math.pi / 2; s.poutre((.12 * math.cos(a), .12 * math.sin(a), 4.1), (.30 * math.cos(a), .30 * math.sin(a), 4.72), .03, K, cotes=3)
        s.tour([(.10, 4.68), (.52, 4.70), (.54, 4.76), (.12, 4.92), (.02, 4.98)], 9, lin((126, 122, 116)), "metal"); s.fin()
    return s


def cales(z):                                                        # rails de grue, blocs et longrines des cales, garde-corps de Corten du chemin ; le sol suit le relief LiDAR
    s = Objet("cales", (0, 0, 0), sale=.5, bas=-50); az = math.radians(13); d = np.array([math.cos(az), math.sin(az)]); t = np.array([-d[1], d[0]]); c = np.array([-226.1, -31.5]); BE, FE, CO = lin((104, 100, 92)), lin((96, 74, 62)), lin(CORTEN)
    def suivre(P, dz=0.): return [(x, y, z(x, y) + dz) for x, y in P]
    for e in (-3.62, 3.62): P = suivre([c + d * u + t * e for u in np.arange(-24, 62, 4.)], .06); [s.poutre(a, b, .12, lin((112, 84, 70)), "metal", h=.12) for a, b in zip(P, P[1:])]      # les rails de la grue
    for a, b, n in (((-250, -16.2), (-226.5, -11.2), 16), ((-235, -49.6), (-160, -33.2), 48)):                                              # lignes de blocs de lancement
        a, b = np.array(a, float), np.array(b, float); u = unit(b - a); w = np.array([-u[1], u[0]]); rz = math.atan2(u[1], u[0])
        for k in range(n):
            for e in (-.42, .42): q = a + (b - a) * k / (n - 1) + w * e; s.boite((q[0], q[1], z(*q) - .05), (.62, .36, .42 + .1 * (k % 3 == 0)), BE * (.62 + .25 * (k % 4) / 3), "mat", rz=rz, dessous=False)
        for e in (-.42, .42): P = suivre([a + (b - a) * k / 8 + w * e for k in range(9)], .46); [s.poutre(p, q, .16, FE, "metal", h=.10) for p, q in zip(P, P[1:])]
    for e in (-2.75, 2.75):                                          # garde-corps du chemin, au-dessus des cales, à l'ouest de la grue
        P = [c + d * u + t * (e - .3) for u in np.arange(-25.5, -8.4, 1.9)]; Q = [np.array([p[0], p[1], 6.5]) for p in P]
        for p in Q: s.boite(p, (.10, .26, 1.12), CO, rz=az)
        for p, q in zip(Q, Q[1:]): s.poutre(p + [0, 0, 1.12], q + [0, 0, 1.12], .20, CO, h=.06); [s.poutre(p + [0, 0, h], q + [0, 0, h], .022, FE, "metal", cotes=3) for h in (.25, .45, .65, .85)]
    # garde-corps du quai de Corten, face au fleuve
    q = [(-203.5, 88.0), (-193.4, 104.9)]
    g = np.random.default_rng(4)
    for x, y in ((-20, -45), (-24, -46), (-28, -47), (-16, -44), (122, -92), (124, -98), (126, -104), (128, -110)): s.dans((x, y, z(x, y))); s.boite((0, 0, 0), (.14, .14, 1.05), lin((96, 60, 46))); s.fin()      # potelets
    for x, y, r in ((-82, 24.5, .2), (-86, 23.6, .5), (-90, 22.2, .1), (-63, 20.5, 1.2)): s.boite((x, y, z(x, y)), (1.3, .8, .75), lin((206, 202, 192)), "mat", rz=r)                         # blocs de l'aire de jeu
    return s


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); z = mnt(); mats = {}; tex = textures()
    for n, (r, m) in MAT.items():
        q = bpy.data.materials.new(n); q.use_nodes = True; nt = q.node_tree; p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m; q.use_backface_culling = False; v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; tx = tex.get(n)
        if tx is None: nt.links.new(v.outputs["Color"], p.inputs["Base Color"])
        else: ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = tx; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1; co = [x for x in mx.inputs if x.type == "RGBA"]; nt.links.new(ti.outputs["Color"], co[0]); nt.links.new(v.outputs["Color"], co[1]); nt.links.new(next(x for x in mx.outputs if x.type == "RGBA"), p.inputs["Base Color"])
        mats[n] = q
    seul = os.environ.get("SEUL"); T = {}; L = dict(grue=lambda: grue(z), elephant=lambda: elephant(z), carrousel=carrousel, nefs=lambda: nefs(z), bateau=bateau, barge=barge, pylones=lambda: pylones(z), lampadaires=lambda: eclairage(z), cales=lambda: cales(z))
    for k, f in L.items():
        if not seul or k in seul.split(","): T[k] = f().pose(mats)
    f = S_ + "emblemes.glb" if not seul else os.environ.get("TMPDIR", "/tmp") + "/emblemes_essai.glb"
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="JPEG", export_jpeg_quality=88, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import blender_ponts; blender_ponts.tasse(f)                    # positions sur 16 bits, normales et couleurs sur 8 : l'éléphant détaillé tient dans le même poids
    print("TRIANGLES", T, "total", sum(T.values()), f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
