"""Les ponts de l'île, du centre, de la butte Sainte-Anne, de Pirmil, du nord de Rezé et de l'anneau du centre, modelés d'après ponts.json (LiDAR) et les photos ; les piles et la forme des dessous viennent des photos de rue, sauf dans l'anneau, où il n'y en a pas : là, ce que le nuage ne montre pas est supposé, couleurs comprises :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_ponts.py -- [nom...] </dev/null
Entrée : data/jumeau/ile/ile/ponts.json et ponts_images/ (cartes/jumeau/ponts.py). Sortie : data/jumeau/ile/ile/ponts.glb, repère « île », Y vers le haut, un objet par pont nommé. Les mâts d'éclairage de ponts.json y sont remis sous les têtes vues au LiDAR (cale), et ponts.json est réécrit s'ils ont bougé.
Le long d'un tablier on compte s (mètres sur l'axe) et v (mètres vers la gauche). Avec un nom en argument, seul ce pont est fait, dans $TMPDIR/ponts_essai.glb."""
import json, math, os, struct, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_a = sys.argv; sys.argv = _a if "--" in _a else _a + ["--"]
import blender_emblemes as E

lin, D = E.lin, f"{E.R_}/data/jumeau/ile/ile/"; IM = D + "ponts_images/"; FOND, EAU = -4., 2.3
BETON, BETON_CLAIR, PIERRE, ACIER, VASE = (186, 180, 168), (208, 203, 192), (190, 183, 168), (196, 202, 202), (78, 74, 58)
TEINTE = {"VERT NANTAIS": (44, 66, 58), "BRUN RAL 8017 M": (66, 48, 42), "GRIS RAL 7047": (196, 198, 198)}
RAIL, NOIR, BOIS, GRIS = (112, 92, 78), (52, 54, 56), (142, 104, 72), (150, 152, 150)
MATS = dict(beton=(.88, 0, "beton.jpg"), pierre=(.92, 0, "pierre.jpg"), planches=(.85, 0, "planches.jpg"), voie_double=(.95, 0, "voie_double.jpg"), voie_simple=(.95, 0, "voie_simple.jpg"), acier=(.55, .0, None), metal=(.45, .6, None),
            garde_barreaux=(.5, .3, "barreaux.png"), garde_lisses=(.5, .3, "lisses.png"), garde_ornes=(.6, .2, "ornes.png"))
PERIODE = dict(beton=8., pierre=4.8, planches=2.4)


class Pont(E.Objet):
    """Un pont : les outils d'un emblème, plus le repère (s, v) du tablier et des coordonnées de texture choisies."""
    def __init__(s, nom, T):
        s.T = T; A = np.array(T[0]["axe"]); e = E.unit(A[1] - A[0]); super().__init__(nom, (*np.round(A[0]), 0.), math.atan2(e[1], e[0])); s.U = []; s.prends(T[0])

    def prends(s, t):                                                # travaille sur ce tablier
        s.t = t; A = np.array(t["axe"]); s.sa = t["s_axe"] + np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]; T = np.gradient(A, axis=0) if len(A) > 2 else np.tile(A[1] - A[0], (2, 1)); s.A, s.Ta = A, T / np.hypot(*T.T)[:, None]; s.K = np.array(t["coupes"])
        s.g, s.d, s.z, s.de = (lambda q, k=k: np.interp(q, s.K[:, 0], s.K[:, k]) for k in (1, 2, 3, 4)); s.sol = lambda q: np.interp(q, t["sol"]["s"] + t["sol"]["pas"] * np.arange(len(t["sol"]["z"])), t["sol"]["z"])

    def sorti(s, q): return np.ones(np.shape(q)) if "bouts" in s.t else ((q > s.t["s0"] - .1) & (q < s.t["s1"] + .1)) * 1.       # 0 sur les raccords au sol : les bordures s'y effacent

    def dir(s, q): e = np.array([np.interp(q, s.sa, s.Ta[:, k]) for k in (0, 1)]); return e / np.hypot(*e)

    def P(s, q, v, z):                                               # (s, v, z) → repère de l'objet
        q, v, z = np.broadcast_arrays(*(np.asarray(k, float) for k in (q, v, z))); e = s.dir(q); w = np.stack([np.interp(q, s.sa, s.A[:, k]) for k in (0, 1)]) + np.stack([-e[1], e[0]]) * v - np.array(s.o[:2]).reshape(2, *[1] * q.ndim); c, i = math.cos(s.az), math.sin(s.az)
        return np.stack([c * w[0] + i * w[1], -i * w[0] + c * w[1], z], -1)

    def ici(s, q, v=0., z=0.):                                       # repère posé en (s, v, z), x vers l'aval de l'axe ; à défaire par fin()
        e = s.dir(q); a = math.atan2(e[1], e[0]) - s.az; s.dans(s.P(q, v, z), a)

    def faces(s, V, F, c, m="beton", rond=False, uv=None):
        super().faces(V, F, c, m, rond); n = len(s.V) - len(s.U); u = np.full((n, 2), np.nan) if uv is None else np.asarray(uv, float) if rond else np.concatenate([np.asarray(uv, float)[list(f)] for f in F]); s.U += u.tolist()

    def bande(s, q, a, za, b, zb, col, m="beton", uv=None, colb=None):   # surface réglée entre deux lignes (v, z) suivies le long de s
        n = len(q); a, za, b, zb = (np.broadcast_to(np.asarray(k, float), n) for k in (a, za, b, zb)); V = np.empty((2 * n, 3)); V[::2], V[1::2] = s.P(q, a, za), s.P(q, b, zb); ca = np.broadcast_to(col, (n, 3)); cb = np.broadcast_to(col if colb is None else colb, (n, 3)); C = np.empty((2 * n, 3)); C[::2], C[1::2] = ca, cb
        U = None if uv is None else uv if isinstance(uv, np.ndarray) else np.stack([uv(q, a), uv(q, b)], 1).reshape(-1, 2); s.faces(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], C, m, True, U)

    def barre(s, a, b, l, col, m="acier", h=None):                    # barre à quatre faces et huit sommets partagés, pour les pièces nombreuses
        p, q = np.asarray(a, float), np.asarray(b, float)
        d = E.unit(q - p); u = np.array([0, 0, 1.]) if abs(d[2]) < .97 else np.array([1., 0, 0]); x = E.unit(np.cross(d, u)); y = np.cross(x, d); h = h or l; R = [x * i * l / 2 + y * j * h / 2 for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; s.faces([p + r for r in R] + [q + r for r in R], [((i + 1) % 4, i, i + 4, (i + 1) % 4 + 4) for i in range(4)], col, m, True)

    def plat(s, a, b, l, col, m="acier", travers=(0, 0, 1)):         # fer plat vu de face : quatre sommets
        a, b = np.asarray(a, float), np.asarray(b, float); x = E.unit(np.cross(b - a, np.asarray(travers, float))) * l / 2; s.faces([a - x, a + x, b + x, b - x], [(0, 1, 2, 3)], col, m, True)

    def pose(s, mats):                                               # variations de teinte, maillage, coordonnées de texture
        V, C, U = np.array(s.V), np.array(s.C), np.array(s.U); me = bpy.data.meshes.new(s.nom); me.from_pydata(s.V, [], s.F); noms = [m for m in mats if m in set(s.M)]; mi = np.array([noms.index(m) for m in s.M]); lt = np.array([len(f) for f in s.F]); pf = np.repeat(np.arange(len(lt)), lt)
        g1, g2 = E.grain(V, 5.), E.grain(V * [1, 1, .3], 1.4, 1); C = C * (1 - .16 * g1 - .14 * g2)[:, None]
        for m in noms: me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", s.L); c = np.ones((len(V), 4), "f4"); c[:, :3] = np.clip(C, 0, 1); me.color_attributes.new("Color", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel()); me.color_attributes.active_color_index = 0; me.color_attributes.render_color_index = 0; me.update(); me.uv_layers.new(name="UVMap")
        nn = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get("normal", nn); nn = np.abs(nn.reshape(-1, 3)); vi = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); p = V[vi]; ax = nn.argmax(1)[pf]; per = np.array([PERIODE.get(m, 4.) for m in noms])[mi][pf][:, None]
        uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])) / per; uv = np.where(np.isnan(U[vi]), uv, U[vi]); uv[np.isin(mi, [k for k, m in enumerate(noms) if m in ("acier", "metal")])[pf]] = 0; me.uv_layers[0].data.foreach_set("uv", uv.astype("f4").ravel())
        o = bpy.data.objects.new(s.nom, me); o.location = s.o; o.rotation_euler = (0, 0, s.az); bpy.context.scene.collection.objects.link(o); me.calc_loop_triangles(); return len(me.loop_triangles)


# ---- les pièces communes
def dessus(s, S):                                                    # trottoirs, bordures, chaussée, fresque
    t = s.t; k = t["profil"]; g0, d0, per = k["g"], k["d"], k["periode"]; m = "ch_" + t["cle"]; blanc = lin((250, 250, 250)); uv = lambda q, v: np.stack([(g0 - v) / (g0 - d0), q / per], -1); g, d = s.g(S), s.d(S); T = sorted(k["trottoirs"], reverse=True); fr = k.get("fresque"); Z = lambda v, h: s.z(S) + s.de(S) * v + h
    L = [g] + [np.clip(x, d + .1, g - .1) for x in T] + [d]; hb = k.get("ht", .14) * s.sorti(S); H = [hb, 0 * hb, hb] if len(T) == 2 else [hb, 0 * hb, hb, 0 * hb, hb]
    if fr:
        S2 = np.unique(np.r_[S, fr[2], fr[3]]); u = lambda q, v: np.stack([1 - np.abs(1 - np.abs((q - fr[2]) / (fr[3] - fr[2]))), np.clip((fr[0] + .15 - v) / (fr[0] - fr[1] + .3), .02, .98)], -1)
    for i, h in enumerate(H):
        a, b = L[i], L[i + 1]
        if fr and L[i].mean() >= fr[0] and L[i + 1].mean() <= fr[1] + .2:
            s.bande(S, a, Z(a, h), fr[0], Z(fr[0], h), blanc, m, uv); s.bande(S2, fr[0], s.z(S2) + s.de(S2) * fr[0] + np.interp(S2, S, h), fr[1], s.z(S2) + s.de(S2) * fr[1] + np.interp(S2, S, h), blanc, "fr_" + t["cle"], u); a = np.full(len(S), fr[1])
        s.bande(S, a, Z(a, h), b, Z(b, h), blanc, m, uv)
        if i: a = L[i]; s.bande(S, a, Z(a, H[i - 1]), a, Z(a, h), lin((190, 185, 174)))


def fleche(s, hp, hm, bout=None):                                    # hauteur du dessous sous la chaussée : hp aux piles, hm au milieu des travées, en parabole
    p = np.array([q for q, _ in s.t["piles"]]); a, b = s.t["s0"], s.t["s1"]; bout = hm if bout is None else bout
    def f(q):
        q = np.asarray(q, float); r = np.full(q.shape, float(hm))
        if not len(p): return r
        for i, j in zip(p, p[1:]): k = (q >= i) & (q <= j); r[k] = hm + (hp - hm) * np.abs(2 * (q[k] - i) / (j - i) - 1) ** 2
        for k, e in ((q < p[0], (p[0] - q) / max(p[0] - a, 1)), (q > p[-1], (q - p[-1]) / max(b - p[-1], 1))): r[k] = bout + (hp - bout) * np.clip(1 - e[k] / .9, 0, 1) ** 2
        return r
    return f


def dessous(s, h, caissons, col, m="beton", corniche=.42, saillie=.45, col_c=None, haut=.14, console=.9):   # corniche, encorbellement, âmes et sous-faces ; caissons : [(v gauche, v droite)...]
    S = s.K[:, 0]; F = np.unique(np.r_[S, np.arange(s.t["s0"], s.t["s1"], 5.), [q for q, _ in s.t["piles"]], s.t["s1"]]); col = lin(col); cc = col if col_c is None else lin(col_c); omb = col * .62; X = [x for c in caissons for x in c]; Z = lambda q, v, k: s.z(q) + s.de(q) * v + k * (s.sorti(q) if np.ndim(q) and k > 0 else 1)
    for e, bo, x in ((1, s.g, X[0]), (-1, s.d, X[-1])):
        b = bo(S); i = b - e * .25; s.bande(S, i, Z(S, i, haut + .10), b, Z(S, b, haut + .10), cc); s.bande(S, i, Z(S, i, haut), i, Z(S, i, haut + .10), cc); s.bande(S, b, Z(S, b, haut + .10), b, Z(S, b, haut - corniche), cc, colb=cc * .82); w = b - e * .12; s.bande(S, b, Z(S, b, haut - corniche), w, Z(S, b, haut - corniche), omb)
        lim = np.full(len(S), float(x)); s.bande(S, w, Z(S, w, haut - corniche), lim, Z(S, lim, -console), omb, colb=omb * .8)
    for a, b in caissons: B = s.z(F) - h(F); s.bande(F, a, Z(F, a, -console * .8), a, B, col * .92, m, colb=col * .72); s.bande(F, a, B, b, B, omb * .95, m); s.bande(F, b, B, b, Z(F, b, -console * .8), col * .72, m, colb=col * .92)
    for (a, b), (c, d) in zip(caissons, caissons[1:]): s.bande(S, b, Z(S, b, -console), c, Z(S, c, -console), omb * .8)


def garde_corps(s, cote, h=1.05, motif="barreaux", col=NOIR, lisse=None, retrait=.14, dz=.24, s0=None, s1=None, sauf=(), v=None, larg=.07):   # panneaux découpés et main courante
    a, b = s.K[0, 0] + 1.5 if s0 is None else s0, s.K[-1, 0] - 1.5 if s1 is None else s1; T = [(a, b)]
    for x, y in sauf: T = [w for i, j in T for w in ((i, min(j, x)), (max(i, y), j)) if w[1] - w[0] > .5]
    for i, j in T:
        S = np.unique(np.r_[i, s.K[(s.K[:, 0] > i) & (s.K[:, 0] < j), 0], j]); w = (s.g(S) - retrait if cote > 0 else s.d(S) + retrait) if v is None else np.full(len(S), v); z = s.z(S) + s.de(S) * w + dz; c = lin(col)
        s.bande(S, w, z, w, z + h, c, "garde_" + motif, np.stack([np.repeat(S / 2., 2), np.tile([0., 1.], len(S))], -1)); R = [s.P(S, w + x * larg, z + h + y * .05) for x, y in ((.5, 0), (.5, 1), (-.5, 1), (-.5, 0))]; s.anneaux(np.stack(R, 1), lin(lisse or col), "acier")


def contour(l, e, nez, n=3):                                         # plan d'une pile : e le long de l'axe, l en travers, nez rond, pointu ou plat
    if nez == "plat": return np.array([(-e / 2, -l / 2), (e / 2, -l / 2), (e / 2, l / 2), (-e / 2, l / 2)])
    if nez == "pointu": return np.array([(-e / 2, -l / 2 + e * .5), (0, -l / 2), (e / 2, -l / 2 + e * .5), (e / 2, l / 2 - e * .5), (0, l / 2), (-e / 2, l / 2 - e * .5)])
    a = np.linspace(0, math.pi, n + 2); r = e / 2; y = l / 2 - r; return np.array([(-r * math.cos(t), -y - r * math.sin(t)) for t in a] + [(r * math.cos(t), y + r * math.sin(t)) for t in a])


def pile(s, q, haut, l, e, col=BETON, m="beton", nez="rond", v=0., fruit=1., bas=None, tete=None):   # un fût du lit au tablier, taché par la marée jusque vers 4 m ; tete : (épaisseur, débord)
    c = lin(col); vase = lin(VASE); sec = s.sol(q) > 3.6; bas = (s.sol(q) - 1.2 if sec else FOND) if bas is None else bas; K = contour(l, e, nez); s.ici(q, v); zz = [bas, 2.5, 3.2, 4.1, haut] if not sec and haut > 5 else [bas, haut]; R, Cc = [], []
    for z in zz: f = 1 + (fruit - 1) * (haut - z) / max(haut - EAU, 1); R.append([(x * f, y * (1 + (f - 1) * e / l), z) for x, y in K]); Cc.append(c * .92 if sec else vase * .5 if z < 2.6 else (vase + c * .3) * .75 if z < 3.5 else c * .82 if z < 4.5 else c)
    if nez == "rond": s.anneaux(R, np.array(Cc), m)
    else: [s.anneaux([(k[j], k[(j + 1) % len(k)]) for k in R], np.array(Cc), m, ferme=False) for j in range(len(K))]          # une nappe par face : arêtes vives, teinte fondue
    if tete: ep, de = tete; Q = contour(l + 2 * de, e + 2 * de, nez); s.anneaux([[(x, y, z) for x, y in Q] for z in (haut - ep, haut)], c * 1.02, m, rond=nez == "rond", bouts=(True, True))
    s.fin()


def culees(s, h, col=BETON, m="beton", ret=.3, fin=True):                      # là où le sol passe sous le tablier, un massif ferme le remblai
    for b, e in ((s.t["s0"], 1), (s.t["s1"], -1))[:1 + fin]:
        q = s.K[0 if e > 0 else -1, 0] + e * .4; s.ici(q, (s.g(q) + s.d(q)) / 2); w = float(s.g(q) - s.d(q)) - .3; s.boite((0, 0, s.z(q) - 3.6), (.8, w, 3.3), lin(col) * .9, m, dessous=False); s.fin()      # mur de tête, pour les angles où la berge se dérobe
        S = b + e * np.arange(0, 60, .5); k = np.nonzero(s.z(S) - s.sol(S) > h + .9)[0]
        if not len(k): continue
        q = S[k[0]]; a, r = s.g(q) - ret, s.d(q) + ret; z1 = s.z(q) - .5; z0 = min(s.sol(q), s.sol(q + e * 4)) - 1.5; s.ici(q - e * 1.5, (a + r) / 2); s.boite((0, 0, z0), (3., a - r, z1 - z0), lin(col) * .9, m, dessous=False); s.fin()


def lampadaire(s, q, v, h, bras=1.4, col=NOIR, double=False, z=None):   # mât conique, crosse, lanterne plate
    z = s.z(q) + s.de(q) * v + .14 if z is None else z; s.ici(q, v, z); c = lin(col); s.tour([(.11, 0), (.075, 1.), (.045, h)], 4, c, "acier"); e = -1 if v > 0 else 1
    for k in ((e, -e) if double else (e,)): s.barre((0, 0, h - .1), (0, k * bras, h + .12), .06, c); s.boite((0, k * (bras + .25), h + .04), (.3, .75, .12), c, "acier")
    s.fin()


def eclaire(s, bord, bras=1.3, plus=()):                              # mâts de l'éclairage public (place et hauteur : Nantes Métropole), ramenés sur l'alignement `bord` lu sur la photo ou le LiDAR
    for q, v, h, sa, n, col in s.t["mats"]: lampadaire(s, q, math.copysign(bord, v), h, sa or bras, TEINTE.get(col, NOIR), n > 1)
    for q, v, h in plus: lampadaire(s, q, math.copysign(bord, v), h, bras, TEINTE["VERT NANTAIS"])


# têtes de mât relevées une à une dans le nuage brut, points classés « végétation » ou « divers » compris : (s, v, hauteur sur le tablier) ; à Anne-de-Bretagne, cinq n'ont qu'un point, mais à la même hauteur (8,3 à 8,4 m) et au même pas que les autres
# écartés, ce ne sont pas des mâts : Anne-de-Bretagne s 62,8 (panneau de 2 m), Aristide-Briand s 37,9 (feuillage), Pirmil tram s -0,8 (pantographe d'un tram qui passait), Audibert route s 38,9 (panneau).
# Audibert tram s 129,3 : 4 points à 9,3 m, à 30 cm du poteau d'en face ; l'inventaire met ce mât à s 118,9 (10,4 m), où le nuage ne voit rien : portée élargie pour ce seul tablier (PORTEE). La tête vue à s -0,3 est celle d'un mât de luminaires.json, hors du pont
TETES = {("Pont Anne de Bretagne", "route"): [(30.3, 9.1, 8.4), (58.5, 8.9, 8.3), (87., 9.3, 7.1), (115.2, 8.7, 8.4), (141.2, 8.8, 8.4), (4.1, -8.9, 8.4), (58.8, -9.1, 8.4), (86.6, -8.9, 8.3), (141., -9.2, 8.4)], ("Pont de Pirmil", "route"): [(57.2, 7.6, 9.3)],
         ("Pont Rousseau", "route"): [(40., -14.1, 12.3)], ("Pont de la Morinière", "route"): [(10.3, -6.1, 6.3), (32.6, -5.9, 6.3), (55.4, -5.8, 6.4)], ("Pont de la Rotonde", "route"): [(15.5, 5.3, 8.1)], ("Pont du quai Malakoff", "route"): [(45.4, -16., 4.7)], ("Passage de la rue du Pont-Sauvetout", "route"): [(-.7, 8.5, 5.6), (16.8, 9., 5.6)], ("Pont Général Audibert", "tram"): [(129.3, -8.8, 9.4)]}
PORTEE = {"Pont Général Audibert": 11.5}
ALIGNES = {"Pont Anne de Bretagne", "Pont de Pirmil", "Pont Général Audibert"}      # mâts posés sur un alignement par eclaire() ou audibert() : on n'y change que s et la hauteur, v est celui de la tête


def cale(t):                                                         # l'inventaire place les mâts à quelques mètres près : chacun va sous la tête la plus proche du même côté, à moins de 9 m (sauf PORTEE) et pas déjà prise ; les autres restent. Refait sur des mâts déjà calés, ne change rien
    T, M, K = TETES.get((t["nom"], t["tablier"]), []), t.get("mats", []), np.array(t["coupes"]); pris, faits, n = set(), set(), 0
    for d, i, j in sorted((math.hypot(m[0] - q, m[1] - v), i, j) for i, m in enumerate(M) for j, (q, v, h) in enumerate(T) if m[1] * v > 0):
        if d >= PORTEE.get(t["nom"], 9) or i in faits or j in pris: continue
        faits.add(i); pris.add(j); (q, v, h), m = T[j], list(M[i]); e = math.copysign(1, v); m[0], m[1], m[2] = q, v, round(h - .24, 2)      # le dessus de la lanterne dessinée est 24 cm au-dessus de h
        if t["nom"] not in ALIGNES:                                  # le nuage voit la lanterne : le pied recule de la crosse, sans quitter le tablier ; crosse raccourcie s'il n'y a pas la place
            b = 1.2 if m[2] > 5.5 else .5; bord = abs(float(np.interp(q, K[:, 0], K[:, 1 if v > 0 else 2]))) - .1; p = max(min(abs(v) + b + .25, bord), min(abs(v), bord)); m[1], m[3] = round(e * p, 2), round(max(p - abs(v) - .25, .1), 2)
        n += m != M[i]; M[i] = m
    return n


def mat_catenaire(s, q, v, h=8.6, bras=2.6, col=GRIS):               # poteau en H, console et haubans de la caténaire (les fils ne sont pas modelés)
    e = -1 if v > 0 else 1; c = lin(col) * .8; s.ici(q, v, s.z(q) - .4); s.poutre((0, 0, 0), (0, 0, h + .4), .22, c, "acier"); s.barre((0, 0, 6.9), (0, e * bras, 7.1), .07, c); s.barre((0, 0, 8.3), (0, e * bras, 7.1), .05, c); s.barre((0, e * bras * .4, 6.95), (0, e * bras, 5.9), .05, c); s.boite((0, e * .12, 6.75), (.14, .3, .14), lin((120, 70, 50)), "acier"); s.fin()


def rails(s, axes, s0=None, s1=None, h=.17):                         # deux files par voie, champignon et âme
    S = s.K[:, 0]; S = S[(S >= (S[0] if s0 is None else s0)) & (S <= (S[-1] if s1 is None else s1))]
    for y in axes:
        for e in (-.7525, .7525): v = (y(S) if callable(y) else y) + e; z = s.z(S) + s.de(S) * v; s.anneaux(np.stack([s.P(S, v - .05, z), s.P(S, v - .036, z + h), s.P(S, v + .036, z + h), s.P(S, v + .05, z)], 1), lin(RAIL), "metal", ferme=False); s.C[-4 * len(S):] = [(lin(RAIL) * .5).tolist(), lin((176, 170, 162)).tolist(), lin((176, 170, 162)).tolist(), (lin(RAIL) * .5).tolist()] * len(S)


def ballast(s, m="voie_double", larg=10.4, dz=0., s0=None):
    S = s.K[:, 0]; S = S if s0 is None else np.unique(np.r_[s0, S[S > s0]]); g, d = s.g(S), s.d(S); uv = lambda q, v: np.stack([(larg / 2 - v) / larg, q / 3.6], -1); s.bande(S, g, s.z(S) + s.de(S) * g + dz, d, s.z(S) + s.de(S) * d + dz, lin((250, 250, 250)), m, uv)


def balcon(s, q, cote, lon, sail, h, col=BETON_CLAIR, garde=None):   # avancée en demi-ellipse au droit d'une pile, avec son garde-corps
    b = float(s.g(q) if cote > 0 else s.d(q)); A = np.linspace(0, math.pi, 9); X = [(lon * math.cos(a), b + cote * (sail * math.sin(a) ** .8 - .3)) for a in A]; z = s.z(q) + s.de(q) * b; c = lin(col); s.ici(q); ha = [(x, y, z + .24) for x, y in X]; ba = [(x * .8, b + (y - b) * .7, z - h) for x, y in X]
    s.faces(ha + ba, [tuple(range(9))[::cote], tuple(range(9, 18))[::-cote]], c, "beton"); s.anneaux([ba, ha], np.array([c * .6, c]), "beton", ferme=False)
    if garde: g = [(x, y - cote * .12, z + .24) for x, y in X]; mo, cg, li = garde; s.faces(g + [(x, y, zz + 1.05) for x, y, zz in g], [(i, i + 1, i + 10, i + 9) for i in range(8)], lin(cg), "garde_" + mo, True, [(i * .45, 0) for i in range(9)] + [(i * .45, 1) for i in range(9)]); s.tuyau([(x, y, zz + 1.08) for x, y, zz in g], .05, lin(li), "acier", 4)
    s.fin()


# ---- les ponts
def pont_beton(s, hp, hm, caissons, epile, nez="rond", col=BETON, garde=("barreaux", NOIR, None), jambes=None, larg=None, balcons=False, corniche=.42, col_c=None, tete=None, bout=None, m="beton", fruit=1., console=.9, cotes=(1, -1)):
    S = s.K[:, 0]; dessus(s, S); h = fleche(s, hp, hm, bout); dessous(s, h, caissons, col, m, corniche, col_c=col_c, console=console); P = [q for q, _ in s.t["piles"]]; a, b = caissons[0][0], caissons[-1][1]
    for q in P:
        z = float(s.z(q) - h(np.array([q]))[0]) + .15
        for v, l in jambes or [((a + b) / 2, larg or a - b + .6)]: pile(s, q, z, l, epile, BETON, "beton", nez, v, fruit, tete=tete)
        if balcons: [balcon(s, q, c, 3.1, 2.6, 2.6, garde=garde) for c in cotes]
    for c in cotes: garde_corps(s, c, motif=garde[0], col=garde[1], lisse=garde[2], sauf=[(q - 3.1, q + 3.1) for q in P] if balcons else ())
    culees(s, hm); return h


def anne(s):
    pont_beton(s, 3.7, 1.5, [(6.9, 1.6), (-1.6, -6.9)], 5.2, "rond", garde=("barreaux", (120, 124, 122), (150, 154, 152)))
    eclaire(s, 8.85, .9)


def haudaudine(s):
    pont_beton(s, 4.3, 1.9, [(6.6, 2.), (-2., -6.6)], 3., "plat", BETON_CLAIR, ("barreaux", (188, 192, 188), None), jambes=[(4.3, 3.6), (-4.3, 3.6)], fruit=1.12)
    for q, v, h, _ in s.t["lampes"]:
        if h > 9: lampadaire(s, q, v * .97, h, 1.2, GRIS)


def audibert(s):
    a, b = s.T; s.prends(a); pont_beton(s, 3.9, 1.4, [(6.2, -6.2)], 4.6, "plat", larg=18.2, garde=("barreaux", (66, 78, 74), None)); s.prends(b); pont_beton(s, 3.9, 1.4, [(7.2, -7.2)], 4.6, "plat", larg=20.4, garde=("barreaux", (66, 78, 74), None))
    rails(s, (7.1, 3.9), h=.02); [lampadaire(s, m[0], -8.6, m[2], 1.3, TEINTE.get(m[5], NOIR)) for m in s.t["mats"] if m[1] < 0]
    for q in (-.1, 32.4, 64.9, 97.2, 129.6, 154.): poteau_tram(s, q, 8.95, (7.1, 3.9))


def poteau_tram(s, q, v, axes, h=8.6):                               # poteau de tramway et sa console légère
    e = np.sign(np.mean(axes) - v); s.ici(q, v, s.z(q)); c = lin((92, 96, 96)); s.tour([(.13, 0), (.09, h)], 5, c, "acier"); y = e * (abs(np.mean(axes) - v) + 1.8); s.barre((0, 0, 6.7), (0, y, 6.8), .06, c); s.barre((0, 0, h - .2), (0, y * .8, 6.8), .03, c); s.fin()


def briand(s):
    pont_beton(s, 2.3, 2.3, [(7.4, 6.8), (.35, -.35), (-6.8, -7.4)], 2.2, "plat", ACIER, ("barreaux", (74, 80, 84), None), larg=16.4, m="acier", tete=(1.1, .35), corniche=.35, col_c=BETON_CLAIR, console=.5)
    raidisseurs(s, (7.4, -7.4), 2.3, 5.); eclaire(s, 9.8, 1.2)


def raidisseurs(s, V, h, pas, dz=-.55, col=ACIER):                   # nervures verticales des âmes d'acier
    for q in np.arange(s.t["s0"] + 1, s.t["s1"], pas):
        for v in V: z = float(s.z(q)); e = np.sign(v); s.plat(s.P(q, v + e * .12, z + dz), s.P(q, v + e * .12, z - h), .22, lin(col) * .7, travers=s.P(q, 1, 0) - s.P(q, 0, 0))


def brandt(s):
    pont_beton(s, 4.6, 1.9, [(6.6, -6.6)], 5., "rond", balcons=True, garde=("barreaux", (96, 110, 122), BOIS), larg=15.); eclaire(s, 9.6, 1.5)


def continents(s):
    pont_beton(s, 5., 2.1, [(6.4, -6.4)], 5.2, "rond", balcons=True, garde=("lisses", (96, 110, 122), BOIS), larg=15.)
    eclaire(s, 9.9, 1.5, [(q, e, 8.) for q in np.arange(134., 292, 24.6) for e in (1, -1)])       # l'inventaire s'arrête à la limite de Nantes : même pas au-delà


def senghor(s):
    pont_beton(s, 3.1, 1.6, [(5.2, 4.7), (-4.7, -5.2)], 2.6, "rond", (142, 156, 160), ("lisses", (110, 118, 120), None), larg=12., m="acier", tete=(.9, .3), corniche=.4, col_c=BETON_CLAIR, console=.6); raidisseurs(s, (5.2, -5.2), 1.55, 5., -.65, (142, 156, 160))
    for q, v, h, _ in s.t["lampes"]:
        if 4.3 < h < 5.2: lampadaire(s, q, math.copysign(4.9, v), h - .1, .55, GRIS)


def clemenceau(s):
    h = pont_beton(s, 4.1, 2.1, [(7.2, 6.6), (.3, -.3), (-6.6, -7.2)], 3.6, "plat", ACIER, ("barreaux", (74, 80, 84), None), jambes=[(5.6, 4.6), (-5.6, 4.6)], fruit=1.10, m="acier", corniche=.35, col_c=BETON_CLAIR, console=.5)
    for q in [x for x, _ in s.t["piles"]]:                           # le sommier réunit les deux jambes
        z = float(s.z(q) - h(np.array([q]))[0]); s.ici(q); s.boite((0, 0, z - 1.9), (3.5, 14., 2.), lin(BETON), "beton"); s.fin()
    eclaire(s, 9.7, 1.2)


def tbilissi(s):
    pont_beton(s, 1.7, 1.7, [(5., 4.5), (.25, -.25), (-4.5, -5.)], 1.6, "plat", ACIER, ("barreaux", (90, 96, 98), None), larg=11., m="acier", corniche=.35, col_c=BETON_CLAIR, console=.5); raidisseurs(s, (5., -5.), 1.7, 4.)
    for q, v, h, _ in s.t["lampes"]: lampadaire(s, q, v * .93, h, 1.2)


def pirmil(s):                                                       # arcs de béton à tympans ajourés, deux ouvrages côte à côte
    a, b = s.T
    for t, l, garde, cote in ((a, 3.9, ("barreaux", (84, 92, 96), None), 1), (b, 8.4, ("ornes", (54, 58, 60), None), -1)):
        s.prends(t); S = s.K[:, 0]; dessus(s, S); dessous(s, lambda q: np.full(len(q), 1.75), [(l, -l)], BETON, corniche=.5); h = fleche(s, 7.7, 2.1); P = [q for q, _ in t["piles"]]; F = np.unique(np.r_[np.arange(t["s0"] + 6, t["s1"] - 6, 4.), P]); w = l + .1; i, x = s.z(F) - h(F), s.z(F) - np.maximum(h(F) - .95, 1.7); c = lin(BETON)
        s.bande(F, w, x, w, i, c * .9, colb=c * .7); s.bande(F, w, i, -w, i, c * .5); s.bande(F, -w, i, -w, x, c * .7, colb=c * .9); s.bande(F, -w, x, w, x, c * .7)
        for q in F:
            z0, z1 = float(s.z(q) - max(h(np.array([q]))[0] - .95, 1.7)), float(s.z(q) - 1.7)
            if z1 - z0 > .35 and min(abs(q - p) for p in P) > 2.: [s.barre(s.P(q, v, z0 - .1), s.P(q, v, z1), .55, c * .75, "beton") for v in (np.linspace(-l + .4, l - .4, 3 if l > 5 else 2))]
        for q in P: pile(s, q, float(s.z(q)) - 1.7, 2 * l + 3.4, 3.4, BETON, nez="rond")
        for e in (1, -1): garde_corps(s, e, motif=garde[0], col=garde[1])
        culees(s, 2.1)
        if t is a: rails(s, (1.4, -1.9), h=.02); [poteau_tram(s, q, -3.9, (1.4, -1.9)) for q in (4.5, 33.5, 67.5, 107., 141., 176., 215.)]
        else: eclaire(s, 9.3, 1.4)


def resal(s):                                                        # voie ferrée : trois arcs d'acier entre piles de pierre, poutres droites aux rives
    c = lin((168, 160, 146)); P = [q for q, _ in s.t["piles"]]; ballast(s); rails(s, (1.95, -1.95)); tablier_rail(s, 1.15, (168, 160, 146), 4.4)
    for a, b in zip(P[1:], P[2:]):
        F = np.linspace(a + 1.9, b - 1.9, 15); x = (F - a - 1.9) / (b - a - 3.8); zi = 4.4 + (10.25 - 4.4) * (1 - (2 * x - 1) ** 2); zt = zi + .75 + .35 * np.abs(2 * x - 1)
        for v in (4.35, 1.5, -1.5, -4.35):
            for w in (v - .22, v + .22): s.bande(F, w, zi, w, zt, c * .8, "acier", colb=c)
            s.bande(F, v - .22, zi, v + .22, zi, c * .5, "acier"); s.bande(F, v - .22, zt, v + .22, zt, c * .9, "acier")
            for q, z in zip(F[1:-1], zt[1:-1]):
                if 11.2 - z > .3: s.barre(s.P(q, v, z - .1), s.P(q, v, 11.25), .26, c * .85)
        for i, q in enumerate(F[1:-1:2]): z = float(np.interp(q, F, zi)) + .5; s.barre(s.P(q, 4.3, z), s.P(q, -4.3, z), .2, c * .6)
    for a, b in ((P[0], P[1]), (P[4], s.t["s1"] - 4)):              # poutres à âme pleine
        F = np.linspace(a, b, 14)
        for v in (4.6, -4.6): s.bande(F, v, s.z(F) + .5, v, s.z(F) - 2.9, c, "acier", colb=c * .8); s.bande(F, v - .25, s.z(F) - 2.9, v + .25, s.z(F) - 2.9, c * .6, "acier"); [s.plat(s.P(q, v + math.copysign(.14, v), s.z(q) + .5), s.P(q, v + math.copysign(.14, v), s.z(q) - 2.9), .26, c * .7, travers=(0, 1, 0)) for q in np.arange(a + 2, b, 3.2)]
    for i, q in enumerate(P):
        haut = float(s.z(q)); pile(s, q, haut - (1.1 if i in (1, 2, 3, 4) else 2.9), 11.4, 4.2, PIERRE, "pierre", "rond", tete=(.6, .3))
        if i in (1, 2, 3, 4): [(s.ici(q, e * 5.35, haut - 1.1), s.boite((0, 0, 0), (3.4, 1.5, 2.), lin(PIERRE), "pierre"), s.boite((0, 0, 2.), (3.9, 2., .3), lin(PIERRE) * 1.05, "pierre"), s.fin()) for e in (1, -1)]
        [mat_catenaire(s, q, e * 5.2) for e in (1, -1)]
    [mat_catenaire(s, 335.2, e * 5.) for e in (1, -1)]
    for e in (1, -1): garde_corps(s, e, motif="lisses", col=GRIS, dz=.1)
    culees(s, 2.9, PIERRE, "pierre")


def tablier_rail(s, h, col, l, m="acier", s0=None, cotes=(1, -1)):    # sous-face simple d'un pont-rail : rives, bord relevé, dessous
    S = s.K[:, 0]; S = S if s0 is None else np.unique(np.r_[s0, S[S > s0]]); c = lin(col); z = s.z(S)
    for e in cotes: b = s.g(S) if e > 0 else s.d(S); s.bande(S, b - e * .2, z + .02, b - e * .2, z + .12, c, m); s.bande(S, b - e * .2, z + .12, b, z + .12, c, m); s.bande(S, b, z + .12, b, z - h * .6, c, m, colb=c * .85); s.bande(S, b, z - h * .6, e * l, z - h * .6, c * .5, m); s.bande(S, e * l, z - h * .6, e * l, z - h, c * .7, m)
    s.bande(S, l, z - h, -l, z - h, c * .45, m)


def vendee(s):                                                       # viaduc de pierre à arches surbaissées
    c, cl = lin(PIERRE), lin((214, 204, 184))
    for t, plus in zip(s.T, ([], [8.], [6.5, 100.5])):
        s.prends(t); P = sorted([q for q, _ in t["piles"]] + plus); ballast(s); rails(s, (1.95, -1.95)); W = min(4.55, float(np.median(s.g(s.K[:, 0])))); S = s.K[:, 0]
        for e in (1, -1):
            b = s.g(S) if e > 0 else s.d(S); z = s.z(S); s.bande(S, b - e * .35, z, b - e * .35, z + .35, cl); s.bande(S, b - e * .35, z + .35, b + e * .1, z + .35, cl); s.bande(S, b + e * .1, z + .35, b + e * .1, z - .25, cl, "pierre", colb=cl * .8); s.bande(S, b + e * .1, z - .25, b - e * .35, z - .45, c * .5)
            garde_corps(s, e, motif="lisses", col=(120, 122, 118), retrait=.05, dz=.35)
        T = [(t["s0"], P[0], 0)] + [(a, b, 1) for a, b in zip(P, P[1:])] + [(P[-1], t["s1"], 0)]
        for a, b, arche in T:
            r = 1.75; F = np.linspace(a, b, 3) if not arche else np.r_[a, a + r + (b - a - 2 * r) * (1 - np.cos(np.linspace(0, math.pi, 13))) / 2, b]; z = s.z(F) - .3; x = np.clip((F - a - r) / (b - a - 2 * r), 0, 1); clef = s.z(F).mean() - 1.75; zi = 5.4 + (clef - 5.4) * np.sqrt(np.clip(1 - np.abs(2 * x - 1) ** 2.15, 0, 1)) if arche else s.sol(F) - 1.5
            bo = lambda e: (s.g(F) if e > 0 else s.d(F)) - e * .3
            for e in (1, -1):
                v = bo(e)
                if not arche: s.bande(F, v, z, v, zi, c, "pierre"); continue
                zv = np.minimum(np.maximum(zi + .8, 6.), z - .1); s.bande(F, v, z, v, zv, c, "pierre", colb=c * .95); s.bande(F, v + e * .05, zv, v + e * .05, zi, cl, "beton", colb=cl * .9)
            if arche: s.bande(F, bo(1), zi, bo(-1), zi, c * .55, "pierre")
        for q in P: mil = float(s.g(q) + s.d(q)) / 2; pile(s, q, 5.5, float(s.g(q) - s.d(q)) + 2.4, 3.5, PIERRE, "pierre", "rond", v=mil, tete=(.5, .25))
        for q in {round(l[0]) for l in t["lampes"] if l[2] > 8.9}: [mat_catenaire(s, q, float(s.g(q)) - .3 if e > 0 else float(s.d(q)) + .3) for e in (1, -1)]


def tabarly(s):                                                      # pont à haubans : un mât blanc dans l'axe, neuf haubans de chaque côté
    blanc = lin((226, 228, 226)); S = s.K[:, 0]; dessus(s, S); dessous(s, lambda q: np.full(len(q), 2.3), [(4.6, -4.6)], (200, 202, 198), "acier", corniche=.38, col_c=(214, 216, 212), console=.55); z = lambda q: float(s.z(q))
    for q in np.arange(s.t["s0"] + 3, s.t["s1"] - 1, 4.04):           # consoles sous les encorbellements
        for e, b in ((1, float(s.g(q)) - .3), (-1, float(s.d(q)) + .3)): s.faces([s.P(q, e * 4.6, z(q) - .55), s.P(q, b, z(q) - .28), s.P(q, b, z(q) - .5), s.P(q, e * 4.6, z(q) - 2.0)], [(0, 1, 2, 3)], blanc * .55, "acier", True)
    pile(s, 143.6, 9.2, 9., 5.4, BETON_CLAIR, "beton", "plat", fruit=.86); pile(s, 199.5, 8.6, 9., 1.6, BETON_CLAIR, "beton", "plat")
    x0, base = 143.6, z(143.6); R = lambda zz, a, b, y, l: [s.P(x0 + a, y - l, zz), s.P(x0 + b, y - l, zz), s.P(x0 + b, y + l, zz), s.P(x0 + a, y + l, zz)]; niv = [(base - .2, -2.5, 2.5, 1.35), (22., -2.45, 2.45, 1.3), (48., -2.25, 2.15, 1.2), (68.4, -1.95, 1.9, 1.1)]; f = lambda zz: [np.interp(zz, [n[0] for n in niv], [n[k] for n in niv]) for k in (1, 2, 3)]
    for zz in ((base - .2, 22.), (48., 58., 68.4)): s.anneaux([R(q, f(q)[0], f(q)[1], 0, f(q)[2]) for q in zz], blanc, "acier", rond=False, bouts=(False, zz[-1] > 60))
    for e in (-1, 1): s.anneaux([R(q, *((f(q)[0], -.55) if e < 0 else (.55, f(q)[1])), 0, f(q)[2]) for q in (22., 35., 48.)], blanc, "acier", rond=False)       # la fente du fût
    s.tuyau([s.P(x0, 0, q) for q in (22., 48.)], .38, blanc * .92, "acier", 8); s.ici(x0, 0, 68.4); s.barre((0, 0, 0), (0, 0, 2.2), .06, lin(NOIR)); s.fin()
    H = [(30.4, 66.6), (42.4, 64.2), (54.4, 62.), (66.2, 59.9), (78.3, 57.6), (90.4, 55.3), (102.6, 52.7), (114.7, 49.4), (126.8, 45.)], [(213.9, 66.2), (211.6, 64.), (209.8, 62.), (208., 59.8), (205.9, 57.7), (194.3, 55.2), (183., 52.9), (171.5, 50.), (159.9, 46.)]      # relevés sur le LiDAR : s à 13,5 m d'altitude, altitude au mât
    for L, xm in zip(H, (141.5, 145.6)):
        for q, zh in L: k = (13.5 - z(q)) / (zh - 13.5); p = q - (xm - q) * k; a, b = s.P(p, 0, z(q) + .1), s.P(xm, 0, zh); s.tuyau([a, b], .10, blanc, "acier", 5); s.tuyau([a, a + (b - a) * .055], .21, blanc * .95, "acier", 6)
    for q, i in ((46.4, 0), (68.6, 1), (90, 2), (110.6, 3), (130.2, 8), (157.5, 8), (177., 6), (198.3, 5)):      # luminaires accrochés aux haubans, à environ 21 m
        L, xm = (H[0], 141.5) if q < 143 else (H[1], 145.6); a = min(L, key=lambda h: abs(h[0] + (xm - h[0]) * 7.6 / (h[1] - 13.5) - q)); p = a[0] + (xm - a[0]) * 7.6 / (a[1] - 13.5); s.ici(p, 0, 21.1); s.barre((0, -1.7, 0), (0, 1.7, 0), .07, blanc); [s.boite((0, e * 1.6, -.1), (.35, .9, .12), blanc, "acier") for e in (1, -1)]; s.fin()
    for e in (1, -1): garde_corps(s, e, motif="lisses", col=(196, 200, 200), lisse=(214, 216, 214), retrait=.1)
    culees(s, 2.3)


def pornic(s):                                                       # poutres latérales en treillis à double maille de 3,5 m, membrures à 9,2 et 16 m (LiDAR)
    c = lin((138, 144, 142)); S = s.K[:, 0]; ballast(s, "voie_simple", 5.); rails(s, (0.,)); a, b = s.t["s0"] + .3, s.t["s1"] - .3; zb, zh = 9.0, 15.95; D_, y = 4.55, np.array([0, 1., 0]); N = np.arange(a, b + .1, (b - a) / round((b - a) / 3.5)); pas = N[1] - N[0]; T = np.array([a, b])
    for v in (D_, -D_):
        for z, h in ((zb + .1, .7), (zh - .2, .45)): s.anneaux([[s.P(q, v - .28, z - h / 2), s.P(q, v + .28, z - h / 2), s.P(q, v + .28, z + h / 2), s.P(q, v - .28, z + h / 2)] for q in np.linspace(a, b, 8)], c, "acier", rond=False)
        run = pas * 1.5
        for q in np.arange(a - run, b, pas):
            for sg, w in ((1, .1), (-1, -.1)):
                p0, p1 = (q, q + run) if sg > 0 else (q + run, q); k0, k1 = np.array([p0, zb + .4]), np.array([p1, zh - .4]); u = (np.clip([p0, p1], a, b) - p0) / (p1 - p0)
                if abs(u[1] - u[0]) < .05: continue
                A, B = k0 + (k1 - k0) * u[0], k0 + (k1 - k0) * u[1]; s.plat(s.P(A[0], v + w, A[1]), s.P(B[0], v + w, B[1]), .30, c * (.95 if sg > 0 else .8), travers=y)
        for q in N[::5]: s.barre(s.P(q, v, zb), s.P(q, v, zh), .3, c)
    for i, q in enumerate(N):
        s.barre(s.P(q, -D_, zh - .15), s.P(q, D_, zh - .15), .22, c * .9); s.barre(s.P(q, -D_, zb + .25), s.P(q, D_, zb + .25), .45, c * .5)
        if i % 2 == 0 and i + 2 < len(N): [s.plat(s.P(q, e * D_, zh - .1), s.P(N[i + 2], -e * D_, zh - .1), .2, c * .85) for e in (1, -1)]
        s.barre(s.P(q, -D_, zb + .55), s.P(q, -D_ - 2.3, zb + .85), .14, c * .8)
    for v in (.45, -.45): s.bande(T, v - .12, zh, v + .12, zh, c * .9, "acier")
    w0, w1 = -D_ - .35, -D_ - 2.35; s.bande(S, w0, zb + 1., w1, zb + 1., lin((176, 168, 152)), "planches", lambda q, v: np.stack([v / 2.4, q / 2.4], -1)); s.bande(S, w1, zb + 1., w1, zb + .7, c, "acier"); garde_corps(s, -1, motif="lisses", col=(150, 154, 150), v=w1 + .05, dz=zb + 1. - 9.95, s0=a, s1=b)
    for q in [q for q, _ in s.t["piles"]]: pile(s, q, zb - .3, 13.4, 3., PIERRE, "pierre", "rond", v=-.6, tete=(.6, .3))
    culees(s, 1.2, PIERRE, "pierre")


def passerelle(s, h=1.1, larg=.8, col=GRIS, motif="barreaux", piles=(1.6, 5.), teinte=(196, 188, 174), col_g=(110, 116, 116), sol="planches"):
    S = s.K[:, 0]; g, d = s.g(S), s.d(S); s.bande(S, g, s.z(S) + s.de(S) * g, d, s.z(S) + s.de(S) * d, lin(teinte), sol, lambda q, v: np.stack([v / 2.4, q / 2.4], -1)); c = lin(col); z = s.z(S); l = float(np.median(g - d)) / 2 * larg
    for e, b in ((1, g), (-1, d)): s.bande(S, b, z + .08, b, z - .3, c, "acier", colb=c * .85); s.bande(S, b, z - .3, e * l, z - .3, c * .5, "acier"); s.bande(S, e * l, z - .3, e * l * .85, z - h, c * .85, "acier", colb=c * .6); garde_corps(s, e, motif=motif, col=col_g, retrait=.06, dz=.02)
    s.bande(S, l * .85, z - h, -l * .85, z - h, c * .45, "acier")
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - h, piles[1], piles[0], BETON, tete=(.5, .2))
    if h > .5: culees(s, h)


def viaduc(s):                                                       # dalle de béton sur files de deux colonnes rondes, tous les 12 m (pas supposé d'après les photos de rue)
    for t in s.T:
        s.prends(t); br = t["tablier"] == "branche"; s0 = 14. if br else None; dz = -.05 if br else 0.; ballast(s, dz=dz, s0=s0); rails(s, (1.95, -1.95) if br or t["tablier"] == "principal" else (0.,), s0=70. if br else None); tablier_rail(s, 1.15, BETON, 3.3, "beton", s0=s0)
        for q in np.arange((s0 or t["s0"]) + 9, t["s1"] - 5, 12.):
            z0, z1 = float(s.sol(q)) - .6, float(s.z(q)) - 1.1; m = float(s.g(q) + s.d(q)) / 2
            if z1 - z0 < 2.: continue
            s.ici(q, m); s.boite((0, 0, z1 - .7), (1.2, 7., .75), lin(BETON) * .85, "beton"); [(s.dans((0, e * 2.4, 0)), s.tour([(.48, z0), (.48, z1 - .6)], 7, np.array([lin(BETON) * .7, lin(BETON) * .9]), "beton"), s.fin()) for e in (1, -1)]; s.fin()
        garde_corps(s, 1, motif="lisses", col=(130, 132, 128), dz=.12, s0=72. if br else None); garde_corps(s, -1, motif="lisses", col=(130, 132, 128), dz=.12, s0=16. if br else None, sauf=() if br else ((232, 296),))
        for q, v, h, _ in t["lampes"]:
            if h > 5.5: mat_catenaire(s, q, math.copysign(4.6, v))
    s.prends(s.T[0]); culees(s, 1.2)


def pont_rail(s):                                                    # tablier d'acier sur culées de béton, palée au milieu si la portée dépasse 30 m
    ballast(s); rails(s, (1.95, -1.95)); tablier_rail(s, 1.5, (104, 116, 112), 4.2); S = np.arange(s.t["s0"], s.t["s1"], .5); k = S[s.z(S) - s.sol(S) > 2.6]
    for e in (1, -1): garde_corps(s, e, motif="lisses", col=(110, 120, 116), dz=.12)
    if len(k) and np.ptp(k) > 30:
        for q in np.linspace(k[0], k[-1], int(np.ptp(k) / 22) + 2)[1:-1]: pile(s, q, float(s.z(q)) - 1.45, 8.6, 1.1, BETON, nez="rond")
    culees(s, 1.5)


# ---- centre-ville, butte Sainte-Anne, Pirmil : des dalles droites, souvent biaises, dont les quatre coins viennent du LiDAR (« bouts » : s des coins gauche et droit, au début et à la fin)
VERT_CLAIR, VERT_FONCE, ROUILLE, SOMBRE, PIERRE_CLAIRE = (128, 164, 142), (46, 72, 60), (118, 74, 54), (64, 62, 60), (204, 197, 182)


def bord_vrai(s, e): i = 0 if e > 0 else 1; return s.t["bouts"][0][i], s.t["bouts"][1][i]


def parapet(s, e, h=1., l=.22, col=BETON_CLAIR, dz=.1, m="beton", retrait=.02):      # garde-corps plein
    a, b = bord_vrai(s, e); q = np.unique(np.r_[a, s.K[(s.K[:, 0] > a) & (s.K[:, 0] < b), 0], b]); v = (s.g(q) if e > 0 else s.d(q)) - e * retrait; w = v - e * l; z = s.z(q) + s.de(q) * v + dz; c = lin(col); s.anneaux(np.stack([s.P(q, v, z), s.P(q, v, z + h), s.P(q, w, z + h), s.P(q, w, z)], 1), c, m, ferme=False, rond=False, bouts=(True, True))


def dalle(s, h=.9, col=BETON, garde=("barreaux", NOIR, None), m="beton", corniche=.5, col_c=None, sol=None, murs=(1, 1), col_m=None, m_m="beton", dessus_=None, cotes=(1, -1), poutres=0):      # dessus, rives, sous-face et murs d'appui, le long de bords biais
    S = s.K[:, 0]; S = S[S <= s.t["marches"][0]] if "marches" in s.t else S; g, d = s.g(S), s.d(S); c, cc, cm = lin(col), lin(col_c or col), lin(col_m or col); ht = 0.; Z = lambda v, k: s.z(S) + s.de(S) * v + k
    if s.t["cle"]: dessus(s, S); ht = s.t["profil"].get("ht", .14)
    elif dessus_: dessus_(S)
    elif sol: s.bande(S, g, Z(g, 0), d, Z(d, 0), lin(sol[1]), sol[0], lambda q, v: np.stack([v / 2.4, q / 2.4], -1))
    r = np.minimum(.4, (g - d) * .45)
    for e in (1, -1):                                               # rives : seulement le long du vide, pas sur les bouts biais, qui entrent dans le terrain
        a, b = bord_vrai(s, e); fin = s.t["marches"][0] if "marches" in s.t else b + .9; q = np.unique(np.r_[a - .9, S[(S > a - .9) & (S < fin)], fin]); v = s.g(q) if e > 0 else s.d(q); i, w, hb = v - e * .25, v - e * .4, ht + .1; Y = lambda x, k: s.z(q) + s.de(q) * x + k
        s.bande(q, i, Y(i, hb), v, Y(v, hb), cc); s.bande(q, i, Y(i, ht - .02), i, Y(i, hb), cc); s.bande(q, v, Y(v, hb), v, Y(v, ht - corniche), cc, colb=cc * .8); s.bande(q, v, Y(v, ht - corniche), w, Y(w, ht - corniche), c * .55); s.bande(q, w, Y(w, ht - corniche), w, Y(w, -h), c * .8, m, colb=c * .6)
    a, b = g - r, d + r; s.bande(S, a, Z(a, -h), b, Z(b, -h), c * .5, m)
    for k, sg in ((0, -.9), (1, .9)):                                # abouts
        if k and "marches" in s.t: continue
        x, y = (q + sg for q in s.t["bouts"][k]); vg, vd = float(s.g(x)), float(s.d(y)); z = lambda q, v, p: float(s.z(q) + s.de(q) * v) + p; s.faces([s.P(x, vg, z(x, vg, 0)), s.P(y, vd, z(y, vd, 0)), s.P(y, vd, z(y, vd, -h)), s.P(x, vg, z(x, vg, -h))], [(0, 1, 2, 3)], cc * .8, "beton")
    if poutres:                                                     # nervures sous la dalle, parallèles à l'axe
        for v in np.linspace(float(np.median(a)) - .5, float(np.median(b)) + .5, poutres): k = (a > v + .2) & (b < v - .2); q = S[k]; z = s.z(q) + s.de(q) * v; [s.bande(q, v + x, z - h, v + x, z - h - .45, c * .5, m) for x in (.2, -.2)]; s.bande(q, v + .2, z - h - .45, v - .2, z - h - .45, c * .38, m)
    for bout, sg, oui in ((s.t["bouts"][0], 1, murs[0]), (s.t["bouts"][1], -1, murs[1])):
        if not oui: continue
        k = 0 if sg > 0 else 1; zb = s.t["pied"][k] - 1.3; vg, vd = float(s.g(bout[0])) - .1, float(s.d(bout[1])) + .1; V = [s.P(q, v, zz) for q, v in ((bout[0] + sg * .5, vg), (bout[1] + sg * .5, vd), (bout[1] - sg * .85, vd), (bout[0] - sg * .85, vg)) for zz in (zb, float(s.z(q) + s.de(q) * v) - h + .06)]
        L = math.dist(V[0], V[2]); p = PERIODE.get(m_m, 8.); H = V[1][2] - zb; s.faces([V[0], V[2], V[3], V[1]], [(0, 1, 2, 3)], cm * .85, m_m, uv=[(0, 0), (L / p, 0), (L / p, H / p), (0, H / p)])
        for i, j in ((0, 6), (2, 4)): s.faces([V[i], V[j], V[j + 1], V[i + 1]], [(0, 1, 2, 3)], cm, m_m, uv=[(0, 0), (1.35 / p, 0), (1.35 / p, H / p), (0, H / p)])
    for e in cotes:
        a, b = bord_vrai(s, e)
        if garde[0] == "plein": parapet(s, e, col=garde[1], dz=ht)
        elif garde[0]: garde_corps(s, e, motif=garde[0], col=garde[1], lisse=garde[2], dz=ht + .1, s0=a, s1=b if "marches" not in s.t else s.t["marches"][0])


def appui(s, q, haut, V, l=.8, biais=0., chevetre=(1., .8), col=BETON, rond=True, bas=None, m="beton"):      # file de poteaux et son chevêtre ; biais : décalage en s par mètre vers la gauche
    c = lin(col); bas = float(s.sol(q)) - 1. if bas is None else bas; e, t = chevetre
    for v in V:
        s.ici(q + biais * v, v); s.tour([(l / 2, bas), (l / 2, haut - t + .05)], 8, np.array([c * .7, c * .9]), m) if rond else s.boite((0, 0, bas), (l, l, haut - t + .05 - bas), c * .85, m, dessous=False); s.fin()
    a, b = max(V) + .7, min(V) - .7; s.faces([s.P(q + biais * v + k * e / 2, v, z) for z in (haut - t, haut) for v, k in ((a, -1), (b, -1), (b, 1), (a, 1))], [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], c * .8, m)


def mats(s, bras=1.2): [lampadaire(s, q, v, h, sa or (bras if h > 5.5 else .5), TEINTE.get(col, NOIR), n > 1) for q, v, h, sa, n, col in s.t["mats"]]


def volee(s, q0, q1, z0, z1, g, d, col=BETON_CLAIR, garde=("barreaux", NOIR, None), fond=None):       # marches de 17 cm entre deux points du tablier, limons, garde-corps ; fond : altitude où la volée s'appuie, sinon une paillasse
    n = max(2, round((z0 - z1) / .17)); c = lin(col); Q, Zz = [q0], [z0]
    for i in range(n): x = q0 + (q1 - q0) * i / n; y = z0 - (z0 - z1) * (i + 1) / n; Q += [x, q0 + (q1 - q0) * (i + 1) / n]; Zz += [y, y]
    Q, Zz = np.array(Q), np.array(Zz); C = np.tile(c, (len(Q), 1)); C[1::2] *= .8; s.bande(Q, g, Zz, d, Zz, C); T = np.array([q0, q1]); h = np.array([z0, z1])
    for e, b in ((1, g), (-1, d)):
        s.bande(T, b, h + .12, b, h - .45 if fond is None else fond, c, "beton", colb=c * .75); s.bande(T, b - e * .16, h + .12, b, h + .12, c); s.bande(T, b - e * .16, h - .3, b - e * .16, h + .12, c * .9)
        if garde[0]: s.bande(T, b - e * .08, h + .12, b - e * .08, h + 1.05, lin(garde[1]), "garde_" + garde[0], np.stack([np.repeat(T / 2., 2), np.tile([0., 1.], 2)], -1)); s.barre(s.P(q0, b - e * .08, z0 + 1.08), s.P(q1, b - e * .08, z1 + 1.08), .06, lin(garde[1]))
    if fond is None: s.bande(T, g, h - .45, d, h - .45, c * .5)


def mihiel(s):                                                       # poutres d'acier vertes sur deux piles de pierre à avant-becs, dés de pierre aux quatre coins
    gris = (178, 176, 168); dalle(s, .85, (92, 122, 98), ("barreaux", (112, 158, 120), None), "acier", .4, (104, 140, 110), m_m="pierre", col_m=gris, poutres=6); v_ = lin((92, 122, 98))
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - 1.4, 13.4, 2.2, gris, "pierre", "rond", v=-.4, tete=(.45, .2))
    for e in (1, -1): [s.faces([s.P(q, (float(s.g(q)) if e > 0 else float(s.d(q))) - e * .05, float(s.z(q)) - .2), s.P(q, (float(s.g(q)) if e > 0 else float(s.d(q))) - e * 1.1, float(s.z(q)) - .2), s.P(q, (float(s.g(q)) if e > 0 else float(s.d(q))) - e * 1.1, float(s.z(q)) - 1.2)], [(0, 1, 2)], v_, "acier") for q in np.arange(1.5, 45.5, 1.9)]      # consoles sous les trottoirs
    for e in (1, -1):
        for q in bord_vrai(s, e):
            v = float(s.g(q) if e > 0 else s.d(q)); s.ici(q, v - e * .1); z = float(s.z(q)); s.boite((0, 0, z - .8), (1.2, .8, 2.1), lin(PIERRE_CLAIRE), "pierre"); s.boite((0, 0, z + 1.3), (1.4, 1., .18), lin(PIERRE_CLAIRE) * 1.05, "beton")
            if q > 40: s.tour([(.16, z + 1.45), (.09, z + 1.9), (.06, z + 3.5), (.16, z + 3.55), (.24, z + 4.05), (.05, z + 4.35)], 6, lin((112, 158, 120)), "acier")      # candélabres du bout est (hauteur : LiDAR)
            s.fin()
    mats(s)


def sauvetout(s):                                                    # le tram et ses quais passent sur la rue de l'Arche-Sèche ; trois abris
    dalle(s, 1., garde=("lisses", (176, 188, 186), (196, 202, 200)), corniche=.75); rails(s, s.t["profil"]["tram"], h=.02); c = lin(SOMBRE)
    for q, v, l in ((4.4, -3.2, 4.2), (12.6, -2.8, 4.), (4.6, 7.7, 3.4)):      # place et hauteur : LiDAR ; formes simplifiées
        z = float(s.z(q)) + .21; e = 1 if v > 0 else -1; s.ici(q, v, z); s.boite((0, 0, 2.55), (l, 1.9, .14), c, "acier"); [s.barre((x, e * .75, 0), (x, e * .75, 2.6), .09, c) for x in (-l / 2 + .2, l / 2 - .2)]; s.boite((0, e * .75, .25), (l - .4, .05, 2.), lin((150, 172, 176)), "acier"); s.boite((0, e * .45, .42), (l - 1., .4, .07), lin(BOIS), "acier"); s.fin()
    mats(s)


def deux_ponts(s):                                                   # deux arcs de béton à tympans ajourés sur culées de pierre, un escalier au bout de chacun
    cl = lin((214, 208, 194))
    for t in s.T:
        s.prends(t); dalle(s, .32, (206, 200, 186), ("barreaux", VERT_FONCE, None), corniche=.3, sol=("beton", (158, 154, 146)), m_m="pierre", col_m=PIERRE_CLAIRE); (a0, a1), (b0, b1) = t["bouts"]; a, b = max(a0, a1) + .5, min(b0, b1) - .5; F = a + (b - a) * (1 - np.cos(np.linspace(0, math.pi, 15))) / 2; x = 2 * (F - a) / (b - a) - 1; pied = max(t["pied"]) + 1.5; clef = float(s.z((a + b) / 2)) - .98; zi = pied + (clef - pied) * np.sqrt(np.clip(1 - x ** 2, 0, 1)); ze = np.minimum(zi + .5 + .35 * np.abs(x), s.z(F) - .3); g, d = float(s.g((a + b) / 2)) - .3, float(s.d((a + b) / 2)) + .3
        s.bande(F, g, zi, d, zi, cl * .6); s.bande(F, d, ze, g, ze, cl * .8)
        for v in (g, d): s.bande(F, v, zi, v, ze, cl)
        for q in np.r_[np.linspace(a + .35, a + (b - a) * .3, 3), np.linspace(b - (b - a) * .3, b - .35, 3)]:
            z0, z1 = float(np.interp(q, F, ze)) - .05, float(s.z(q)) - .3
            if z1 - z0 > .15: [s.barre(s.P(q, v, z0), s.P(q, v, z1), .28, cl * .95, "beton", .3) for v in (g - .16, d + .16)]
        q, l, zb, vg, vd = t["marches"]; volee(s, q, q + l, float(s.z(q)), zb, vg, vd, garde=("barreaux", VERT_FONCE, None), fond=zb - 1.); s.ici(q - .5, (vg + vd) / 2); s.boite((0, 0, t["pied"][1] - 1), (1.2, vg - vd, float(s.z(q)) - .35 - t["pied"][1] + 1), lin(PIERRE_CLAIRE), "pierre"); s.fin()


def malakoff_rail(s):                                                # trois voies sur un tablier d'acier très biais
    V = (8., 3.8, -.4)
    def voies(S):
        g, d = s.g(S), s.d(S); L = [g, *(np.clip((a + b) / 2, d + .02, g - .02) for a, b in zip(V, V[1:])), d]
        for y, a, b in zip(V, L, L[1:]): s.bande(S, a, s.z(S), b, s.z(S), lin((250, 250, 250)), "voie_simple", lambda q, v, y=y: np.stack([(2.5 - np.clip(v - y, -2.45, 2.45)) / 5., q / 3.6], -1))
        for y in V: k = (g > y + .8) & (d < y - .8); a, b = S[k][0], S[k][-1]; rails(s, (y,), a - .01, b + .01)
    dalle(s, 1.3, (96, 100, 96), ("barreaux", (70, 108, 88), None), "acier", .7, (110, 116, 110), dessus_=voies)


def remblai(s, t, bas=6.7, h=.55, col=(178, 172, 160), cotes=(1, -1), gauche=.3):      # la suite d'un tablier, posée sur la terre entre deux murs droits ; bas : pied des murs, sous la rue. sous_ponts.py abaisse le terrain dessous
    s.prends(t); S = s.K[:, 0]; g, d = s.g(S), s.d(S); z = s.z(S); dessus(s, S); c = lin(col); ht = t["profil"].get("ht", .14); q, L = S[0], S[0] + np.r_[0, np.cumsum(np.hypot(*np.diff(s.P(S, 0, 0)[:, :2], axis=0).T))]
    for e, v in ((1, g), (-1, d)):                                   # le mur, sa corniche, son garde-corps plein ; joints de béton tous les 8 m par la matière
        H = z + ht + (h if e in cotes else 0); u = np.stack([np.repeat(L / 8., 2), np.stack([H, np.full(len(S), bas)], 1).ravel() / 8.], -1); s.bande(S, v, H, v, bas, c, "beton", u, colb=c * .78); w = v - e * gauche
        if e in cotes: s.bande(S, w, H, v, H, c * 1.04); s.bande(S, w, z, w, H, c * .96)
        o = v + e * .07; s.anneaux(np.stack([s.P(S, v, z - .28), s.P(S, o, z - .28), s.P(S, o, z - .06), s.P(S, v, z - .06)], 1), c * .9, "beton", ferme=False, rond=False, bouts=(True, True))
    for x in (S[0], S[-1]): V = [s.P(x, v, y) for v, y in ((float(s.g(x)), float(s.z(x)) - .02), (float(s.d(x)), float(s.z(x)) - .02), (float(s.d(x)), bas), (float(s.g(x)), bas))]; l = math.dist(V[0], V[1]) / 8; y = (V[0][2] - bas) / 8; s.faces(V, [(0, 1, 2, 3)], c * .8, "beton", uv=[(0, y), (l, y), (l, 0), (0, 0)])      # la culée, et l'autre bout, dans la terre


def coupe_t(t, q):                                                   # un tablier et son remblai (ponts.py) → deux tabliers coupés en s = q
    K = np.array(t["coupes"]); m = [q, *(float(np.interp(q, K[:, 0], K[:, k])) for k in range(1, K.shape[1]))]; a, b = K[K[:, 0] < q - .2], K[K[:, 0] > q + .2]; b0 = t.get("bouts", [[t["s0"]] * 2])[0]
    return {**t, "coupes": np.vstack([a, m]).tolist(), "s1": q, "bouts": [b0, [q, q]]}, {**t, "coupes": np.vstack([m, b]).tolist(), "s0": q, "bouts": [[q, q], [K[-1, 0]] * 2], "piles": [], "mats": []}


def muret(s, Q, V, h=.45, l=.25, col=(170, 164, 154), lisse=(62, 74, 68)):      # muret bas entre la chaussée et le trottoir étroit, sa lisse sur potelets
    Q = np.asarray(Q, float); V = np.interp(Q, *V) if isinstance(V, tuple) else np.full(len(Q), float(V)); z = s.z(Q); s.anneaux(np.stack([s.P(Q, V, z), s.P(Q, V, z + h), s.P(Q, V - l, z + h), s.P(Q, V - l, z)], 1), lin(col), "beton", ferme=False, rond=False, bouts=(True, True)); w = V - l / 2; c = lin(lisse)
    for y in (.72, .98): s.anneaux(np.stack([s.P(Q, w + a * .03, z + y + b * .03) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))], 1), c, "acier")
    for q in np.arange(Q[0] + .4, Q[-1], 2.): x = float(np.interp(q, Q, w)); s.barre(s.P(q, x, float(s.z(q)) + h - .02), s.P(q, x, float(s.z(q)) + 1.), .05, c)


def velo(s, q, v, sens, col=(236, 236, 232)):                        # le vélo peint au sol, lu dans le sens de la marche (sens : 1 vers les s croissants)
    c = lin(col); P = lambda x, y: s.P(q + sens * y, v - sens * x, float(s.z(q + sens * y)) + .025)      # x : vers la droite du cycliste, y : devant lui
    def trait(a, b, l=.07): a, b = np.array(a), np.array(b); u = (b - a) / np.hypot(*(b - a)); n = np.array([-u[1], u[0]]) * l / 2; F = [P(*k) for k in (a - n, b - n, b + n, a + n)]; s.faces(F, [(0, 1, 2, 3)], c, "beton")
    for x in (-.42, .42):
        A = np.linspace(0, 2 * math.pi, 13); [s.faces([P(x + math.cos(i) * k, math.sin(i) * k) for i, k in ((a, .20), (a, .28), (b, .28), (b, .20))], [(0, 1, 2, 3)], c, "beton") for a, b in zip(A, A[1:])]
    for a, b in (((-.42, 0), (-.16, .42)), ((-.42, 0), (0, 0)), ((0, 0), (-.18, .5)), ((-.16, .42), (.28, .42)), ((0, 0), (.28, .42)), ((.42, 0), (.26, .6)), ((-.3, .52), (-.08, .52)), ((.26, .6), (.42, .6))): trait(a, b)


def chevrons(s, Q, v, col=(236, 236, 232)):                          # file partagée avec les vélos : deux chevrons vers les s décroissants, peints sur la chaussée
    for q in Q:
        for x in (q, q + 1.05):
            for e in (1, -1): A, B = (x, v), (x + .62, v + e * .52); s.faces([s.P(i, j, float(s.z(i)) + .025) for i, j in (A, (A[0] + .3, A[1]), (B[0] + .3, B[1]), B)], [(0, 1, 2, 3)[::e]], lin(col), "beton")
        velo(s, q - 1.1, v, -1, col)


def rotonde(s):                                                      # au-dessus de la rue, des voies puis du quai ; trois travées, puis la rampe sud ; murs et poteaux d'après les photos de rue
    a, o, x, r = (next(t for t in s.T if t["tablier"] == n) for n in ("route", "dalle ouest", "escalier est", "rampe")); beton, fer = (150, 142, 130), ("lisses", (78, 74, 70), (90, 86, 82)); s.prends(o); dalle(s, .7, beton, ("lisses", SOMBRE, None), sol=("beton", (150, 146, 138)), cotes=(-1,), murs=(1, 0)); s.prends(a); c = lin(beton); dalle(s, 1.1, beton, fer, corniche=.8, poutres=6, cotes=(1,), murs=(1, 0)); parapet(s, 1, .45, .3, (178, 172, 160), .1, retrait=0.)
    muret(s, np.linspace(2., 16., 8), ([2., 10., 16.], [-7.4, -6.6, -5.95])); chevrons(s, (-.6,), 2.1)
    s.ici(16., -1.6); s.boite((0, 0, 7.), (3.2, 20.6, float(s.z(16.)) - 1.05 - 7.), c * .9, "beton", dessous=False); s.fin()                       # mur entre la rue et les voies
    for v0, z0, v1, z1 in ((8.6, 13., 24., 8.7), (-11.8, 11.9, -33., 9.)):                                                            # ses deux ailes en pente (LiDAR)
        s.faces([s.P(q, v, z) for q in (14.6, 17.4) for v, z in ((v0, 7.), (v1, 7.), (v1, z1), (v0, z0))], [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (1, 2, 6, 5)], c, "beton")
    mats(s); u, t = coupe_t(r, r["remblai"]); q = r["piles"][0][0]; trou = (q - 1.85, q + .35)      # l'escalier arrive à s 33,7 du pont, un peu avant la file de poteaux
    s.prends(u); dalle(s, 1.1, beton, (None,), corniche=.8, poutres=6, murs=(0, 0)); appui(s, q, float(s.z(q)) - 1.5, np.arange(-6.6, 6.8, 2.64), .5, 0., (.6, .6), (158, 150, 138), False, 6.8); mats(s); remblai(s, t); s.prends(r); f = s.t["bouts"][1][0]
    for e, l in ((1, ((0., trou[0]), (trou[1], u["s1"]))), (-1, ((1., u["s1"]),))):                                                    # garde-corps plein du tablier ; celui du remblai est dans son mur
        for i, j in l: Q = np.unique(np.r_[i, s.K[(s.K[:, 0] > i) & (s.K[:, 0] < j), 0], j]); v = s.g(Q) if e > 0 else s.d(Q); z = s.z(Q); s.anneaux(np.stack([s.P(Q, v, z + .1), s.P(Q, v, z + .65), s.P(Q, v - e * .3, z + .65), s.P(Q, v - e * .3, z + .1)], 1), lin((178, 172, 160)), "beton", ferme=False, rond=False, bouts=(True, True))
        garde_corps(s, e, .5, "lisses", (44, 66, 58), retrait=.15, dz=.62, s0=l[0][0], s1=f - .4 if e > 0 else f - 1.5, sauf=(trou,) if e > 0 else ())
    for q in (34.5, 57.5): z = float(s.z(q)); s.ici(q, float(s.g(q)) - .16); s.boite((0, 0, z), (.5, .42, 1.25), lin((178, 172, 160)), "beton", dessous=False); s.fin()                      # deux gros potelets de béton (photos)
    muret(s, np.linspace(0., f - 1.5, 30), -4.86); chevrons(s, np.arange(3.6, f - 2, 19.8), 2.85)
    s.prends(x); g, d = 1.05, -1.05; K = s.K; s.bande(K[:2, 0], g, K[:2, 3], d, K[:2, 3], lin(BETON_CLAIR)); s.bande(K[:2, 0], g, K[:2, 3] - .3, d, K[:2, 3] - .3, lin(BETON_CLAIR) * .5); volee(s, K[1, 0], K[2, 0], K[1, 3], K[2, 3], g, d, (186, 180, 168), ("lisses", SOMBRE, None)); s.ici((K[2, 0] + K[3, 0]) / 2, 0); s.boite((0, 0, K[2, 3] - .4), (K[3, 0] - K[2, 0], 2.1, .4), lin(BETON_CLAIR), "beton"); s.boite((0, 0, 6.8), (.7, .7, K[2, 3] - 7.1), lin(BETON_CLAIR) * .9, "beton", dessous=False); s.fin(); volee(s, K[3, 0], K[4, 0], K[3, 3], K[4, 3], g, d, (186, 180, 168), ("lisses", SOMBRE, None), fond=6.8)
    for e in (1, -1): garde_corps(s, e, motif="lisses", col=SOMBRE, retrait=.1, dz=0., s0=K[2, 0], s1=K[3, 0]); garde_corps(s, e, motif="lisses", col=SOMBRE, retrait=.1, dz=0., s0=K[0, 0] + .2, s1=K[1, 0])


def bretelle(s):                                                     # rampe courbe à poutres d'acier sombre, béquille à deux poteaux et contrefiches sur un socle de béton, puis remblai entre deux murs
    r = s.t; u, t = coupe_t(r, r["remblai"]); s.prends(u); n = (62, 60, 58); S = s.K[:, 0]; dessus(s, S); dessous(s, lambda q: np.full(len(q), 1.05), [(2.9, 2.6), (.15, -.15), (-2.6, -2.9)], n, "acier", corniche=.6, console=.45); c = lin(n); q = s.t["piles"][0][0]; z = float(s.z(q)) - 1.05; b = 7.7; s.ici(q); s.boite((0, 0, b - .6), (2.6, 5.2, 1.5), lin((178, 174, 166)), "beton", dessous=False); s.boite((0, 0, z - .45), (.5, 5.8, .5), c, "acier")
    for e in (1, -1): s.boite((-.4, e * 1.7, b + .8), (.5, .4, z - b - 1.2), c * 1.1, "acier"); s.barre((1., e * 1.7, b + .85), (-.35, e * 1.7, z - .5), .22, lin((92, 104, 112)))
    s.fin(); mats(s); f = r["s1"] - 2.4
    for q in np.arange(2., 57., 4.): zz = float(s.z(q)); s.barre(s.P(q, 2.6, zz - .8), s.P(q, -2.6, zz - .8), .18, c * .8)
    culees(s, 1.05, fin=False); remblai(s, t, h=0., cotes=()); s.prends(r)
    for q in (16., 50., 84.): velo(s, q, -1.6, 1)                     # la file des vélos, à l'ouest de la double ligne
    for e in (1, -1): garde_corps(s, e, .8, "lisses", (84, 80, 76), dz=.55, s0=-1., s1=f - 1.); q = s.K[(s.K[:, 0] > -1.5) & (s.K[:, 0] < f + .1), 0]; v = (s.g(q) if e > 0 else s.d(q)); s.anneaux(np.stack([s.P(q, v - e * .02, s.z(q) + .1), s.P(q, v - e * .02, s.z(q) + .6), s.P(q, v - e * .28, s.z(q) + .6), s.P(q, v - e * .28, s.z(q) + .1)], 1), lin((96, 84, 76)), "beton", ferme=False, rond=False)      # bandeau d'acier rouillé


def misery(s):                                                       # passerelle au-dessus du jardin extraordinaire : tablier d'acier sombre, bande de bois surélevée (LiDAR)
    a, b = s.T; s.prends(a); dalle(s, .9, (58, 58, 56), ("barreaux", (70, 72, 70), None), "acier", .5, (74, 74, 72), sol=("beton", (188, 176, 156)), poutres=4, col_m=PIERRE); q0, q1 = b["bouts"][0][0], b["bouts"][1][0]; s.prends(b); S = np.linspace(q0, q1, 6); g, d = s.g(S), s.d(S); s.bande(S, g, s.z(S), d, s.z(S), lin((176, 156, 130)), "planches", lambda q, v: np.stack([v / 2.4, q / 2.4], -1)); w = lin((140, 120, 98))
    for v in (g, d): s.bande(S, v, s.z(S), v, s.z(S) - .55, w, "planches", colb=w * .7)
    for q in (q0, q1): z = float(s.z(q)); s.faces([s.P(q, g[0], z), s.P(q, d[0], z), s.P(q, d[0], z - .55), s.P(q, g[0], z - .55)], [(0, 1, 2, 3)], w, "planches")


def hermitage(s):                                                    # belvédère de bois de Tadashi Kawamata : couloir entre deux palissades, plate-forme, nez en porte-à-faux dans un enchevêtrement de madriers (nombre et place des madriers supposés, emprise au LiDAR)
    S = s.K[:, 0]; b = lin((150, 136, 118)); som = lin((104, 94, 82)); g, d = s.g(S), s.d(S); s.bande(S, g, s.z(S), d, s.z(S), b * 1.1, "planches", lambda q, v: np.stack([v / 2.4, q / 2.4], -1)); s.bande(S, g, s.z(S) - .3, d, s.z(S) - .3, som * .5, "planches"); H = lambda q: 3.15 if 1.5 < q < 20 else .75 if q < 26 else 1.15
    q = S[0]; s.faces([s.P(q, g[0], s.z(q)), s.P(q, d[0], s.z(q)), s.P(q, d[0], s.z(q) - .5), s.P(q, g[0], s.z(q) - .5)], [(0, 1, 2, 3)], b)
    for e, w in ((1, g), (-1, d)):                                   # palissades à claire-voie : planches horizontales, plus serrées en bas
        s.bande(S, w, s.z(S), w, s.z(S) - .3, som)
        for q0, q1, h in ((1.4, 19.8, 3.05), (20., 25.9, .75), (26.1, 33.6, 1.15)):
            k = np.arange(.03, h - .1, .285); Q = np.array([q0, q1]); v = float(np.interp((q0 + q1) / 2, S, w)); [s.bande(Q, v, s.z(Q) + y, v, s.z(Q) + y + .215, b * (.8 + .3 * abs(math.sin(i * 5.3 + e)))) for i, y in enumerate(k)]; [s.barre(s.P(x, v - e * .05, float(s.z(x)) - .2), s.P(x, v - e * .05, float(s.z(x)) + h - .05), .09, som) for x in np.linspace(q0 + .1, q1 - .1, max(2, round((q1 - q0) / 2.6)))]
        q = 1.4; v = float(np.interp(1.5, S, w)); [s.plat(s.P(q, v, float(s.z(q)) + y), s.P(q, v + e * 3.2, float(s.z(q)) + y), .25, b * (.85 + .25 * abs(math.sin(y * 9))), "planches", s.P(q + 1, 0, 0) - s.P(q, 0, 0)) for y in np.arange(.16, 3., .285)]      # retour en façade, de part et d'autre de l'entrée
    for q, v in ((19.6, -1.6), (19.6, 3.), (22.6, -1.6), (22.6, 3.), (25.4, -1.2), (25.4, 2.4)): zz = float(s.z(q)); s.barre(s.P(q, v, max(float(s.sol(q)) - .5, 8.)), s.P(q, v, zz), .2, som)
    for v in (-.7, 2.2): s.barre(s.P(33., v, float(s.z(33)) - .4), s.P(25.6, v, 21.), .2, som); s.barre(s.P(29.6, v, float(s.z(30)) - .4), s.P(25.6, v, 22.6), .18, som)
    al = np.random.default_rng(6); O_, rim = np.array([25.4, .8, 20.6]), lambda a: np.array([29.6 + 5.8 * math.cos(a), .8 + 5.6 * math.sin(a), 27.2 + .7 * math.sin(a * 5)])
    for i in range(175):                                            # les madriers montent en éventail depuis la falaise et se croisent
        t, a = al.uniform(.12, .78), al.uniform(-2.15, 2.15); t2, a2 = min(t + al.uniform(.22, .48), 1.1), a + al.uniform(-.85, .85); p, q = (O_ + (rim(x) - O_) * [y, y, y ** .8] for x, y in ((a, t), (a2, t2))); s.barre(s.P(*p), s.P(*q), .11, som * al.uniform(.7, 1.3), h=.24)


def barrage(s):                                                      # passerelle étroite sur les massifs des trois vannes
    c = lin((176, 174, 166)); dalle(s, .95, (196, 196, 190), ("lisses", (150, 156, 154), None), corniche=.8, sol=("beton", (168, 166, 158)), murs=(1, 1)); P = [q for q, _ in s.t["piles"]]; a = lin((132, 142, 140))
    for i, q in enumerate(P):
        pile(s, q, 7.3, 5., 3.4, (172, 168, 158), "beton", "plat", v=0.); K = contour(9.6, 3.4, "rond"); K = K[K[:, 1] > -9]; s.ici(q, 6.4); s.anneaux([[(x, y, z) for x, y in K] for z in (FOND, 2.4, 4.4, 8.25)], np.array([lin(VASE) * .5, lin(VASE), c * .85, c]), "beton", bouts=(False, True)); s.fin()
        if i: s.ici(q - 9.2, 4.6); s.boite((0, 0, 7.7), (14.2, 1.7, 2.6), a, "acier"); s.boite((0, 1.2, 1.2), (14.2, .5, 7.), a * .8, "acier"); [s.boite((x, 1.5, 1.4), (.3, .5, 8.), a * .7, "acier") for x in np.linspace(-6.4, 6.4, 5)]; s.fin()


def ffi(s):
    dalle(s, 1.15, (150, 146, 138), ("barreaux", (112, 134, 126), None), corniche=.6, poutres=6)
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - 1.5, 16., 1.3, BETON, "beton", "rond", v=1.6, tete=(.7, .2), bas=FOND)
    b = lin((214, 214, 208)); s.tuyau([s.P(q, -11.9, 7.6) for q in (2., 24., 46., 69.)], .42, b, "acier", 8)       # canalisation posée à côté du pont, sur deux appuis (LiDAR, photo aérienne)
    for q in (22., 56.): s.ici(q, -11.9); s.tour([(.5, FOND), (.5, 6.6)], 8, np.array([lin(VASE), lin(BETON)]), "beton"); s.boite((0, 0, 6.5), (1., 2., .7), lin(BETON), "beton"); s.fin()
    mats(s)


def rousseau(s):
    dalle(s, 1.2, (164, 158, 146), ("ornes", (206, 202, 192), (212, 208, 198)), corniche=.7, poutres=7); rails(s, s.t["profil"]["tram"], h=.02)
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - 1.6, 21.6, 1.5, BETON, "beton", "rond", v=-2.8, tete=(.7, .2), bas=FOND)
    mats(s)


def gaulle(s):
    dalle(s, 1.05, (158, 152, 142), ("barreaux", ROUILLE, None), corniche=.6, poutres=6)
    for q, _ in s.t["piles"]: appui(s, q, float(s.z(q)) - 1.45, np.arange(-9.6, 11.8, 4.2), .8, .3, bas=6.8)
    mats(s)


def simple(*a, **k):
    def f(s): dalle(s, *a, **k); mats(s)
    return f


def moriniere(s):                                                     # trois travées sur la Sèvre ; pile : son socle affleure (LiDAR), le fût est une lame ; dessous : semelle de la poutre de rive vue à 1,05 m sous la chaussée
    dalle(s, 1.15, (158, 154, 144), ("barreaux", (150, 158, 156), None), corniche=.55, poutres=4)
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - 1.55, 9., .9, BETON, "beton", "rond", v=-1.1, tete=(.6, .15), bas=FOND)
    mats(s)


def jaguere_tram(s):                                                 # pont à deux poutres Warren reliées par dix cadres : membrures, cadres et diagonales relevés sur le LiDAR ; profondeur sous la voie supposée
    V, W, H = (1.57, -1.57), 4.17, 5.6; c = lin((198, 206, 210)); haut = 8.5 + 6.99 * np.arange(10); bas = np.r_[5., (haut[1:] + haut[:-1]) / 2 + .15, 75.2]
    def voies(S):                                                    # entraxe de 3,14 m lu sur le nuage
        L = [s.g(S), 0 * S, s.d(S)]
        for y, a, b in zip(V, L, L[1:]): s.bande(S, a, s.z(S), b, s.z(S), lin((250, 250, 250)), "voie_simple", lambda q, v, y=y: np.stack([(2.5 - np.clip(v - y, -2.45, 2.45)) / 5., q / 3.6], -1))
        rails(s, V)
    dalle(s, .95, (176, 182, 184), (None,), "acier", .7, (190, 196, 198), dessus_=voies); X = lambda q, v, h: s.P(q, v, float(s.z(q)) + h)
    for v in (W, -W):
        s.anneaux([[X(q, v + y * .2, H + z * .2) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in np.linspace(haut[0] - .3, haut[-1] + .3, 6)], c, "acier", rond=False, bouts=(True, True))
        s.anneaux([[X(q, v + y * .2, .12 + z * .25) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in np.linspace(bas[0] - .3, bas[-1] + .3, 6)], c * .95, "acier", rond=False, bouts=(True, True))
        for i, q in enumerate(haut): [s.barre(X(b, v, .2), X(q, v, H - .1), .28, c * .97) for b in (bas[i], bas[i + 1])]
    for q in haut: s.barre(X(q, W, H - .1), X(q, -W, H - .1), .3, c)
    for b in bas: s.barre(X(b, W, -.75), X(b, -W, -.75), .5, c * .5)


def bolland(s):                                                      # garde-corps en retrait de 85 cm, de chaque côté (LiDAR) ; appuis supposés : le nuage et la photo n'en montrent aucun
    dalle(s, .75, (170, 166, 156), (None,), corniche=.4, sol=("beton", (206, 202, 192)), poutres=2)
    for e in (1, -1): garde_corps(s, e, 1.2, "lisses", (120, 126, 124), retrait=.85, dz=.03, s0=s.t["s0"] + 1, s1=s.t["s1"] - 1)
    for q, _ in s.t["piles"]: appui(s, q, float(s.z(q)) - 1.15, (1.1, -1.8), .6, 0., (.8, .6))


def basse(s):
    dalle(s, .5, (112, 104, 92), (None,), "acier", .3, sol=("planches", (168, 156, 138)))
    for e in (1, -1): garde_corps(s, e, 1.15, "lisses", (112, 104, 92), retrait=.08, dz=.05, s0=s.t["s0"] + .9, s1=s.t["s1"] - .9)


def radieuse(s):                                                     # au ras du bassin ; garde-corps bas (65 cm au LiDAR)
    dalle(s, .28, (186, 182, 172), (None,), corniche=.25, sol=("beton", (196, 192, 182)))
    for e in (1, -1): garde_corps(s, e, .6, "lisses", (150, 154, 152), retrait=.06, dz=.05, s0=1.9, s1=s.t["bouts"][1][0])


def galerie(c):                                                      # passerelle fermée du CHU : toit au LiDAR ; hauteur et bardage d'après la photo de rue
    s = Pont(c["nom"], [dict(axe=c["axe"], s_axe=0., coupes=[[0, 1, -1, 0, 0], [1, 1, -1, 0, 0]], sol=dict(s=0, pas=5, z=[0, 0]))]); L = math.dist(*c["axe"]); T = np.array([0., L]); z = np.array(c["toit"]); w, h = c["large"] / 2, c["haut"]; a, v = lin((132, 146, 136)), lin((70, 84, 90)); s.bande(T, w, z, -w, z, lin((168, 168, 162)), "beton"); s.bande(T, w, z - h, -w, z - h, a * .45)
    for e in (1, -1): [s.bande(T, e * w, z - h * i, e * w, z - h * j, k, "acier") for i, j, k in ((0, .27, a), (.27, .66, v), (.66, 1., a))]; [s.plat(s.P(q, e * (w + .02), float(np.interp(q, T, z)) - h * .27), s.P(q, e * (w + .02), float(np.interp(q, T, z)) - h * .66), .12, a, travers=s.P(q, 1, 0) - s.P(q, 0, 0)) for q in np.arange(1.2, L, 1.2)]
    return s


# ---- l'anneau du centre : dessus, bords, garde-corps et ce qui dépasse viennent du LiDAR ; sans photo de rue ni vue aérienne fine, couleurs, poutres et piles non vues sont supposées
def rail_dalle(V, h=1.2, col=(104, 112, 108), garde=("lisses", (112, 120, 116), None), m="acier", appuis=(), **k):       # pont-rail biais ; V : axe de chaque voie, un nombre ou une fonction de s ; appuis : (largeur, v) d'un mur sous chaque pile
    def f(s):
        q = np.unique(np.r_[s.K[:, 0], np.arange(s.K[0, 0] + 1.5, s.K[-1, 0] - 1, 2.5)]); s.K = np.stack([q, *(np.interp(q, s.K[:, 0], s.K[:, k]) for k in range(1, 5))], 1)      # coupes resserrées : les rails suivent la courbe et commencent au bord biais
        W = [y if callable(y) else (lambda q, y=y: np.full(np.shape(q), float(y))) for y in V]
        def voies(S):
            g, d = s.g(S), s.d(S); Y = [w(S) for w in W]; L = [g, *(np.clip((a + b) / 2, d + .02, g - .02) for a, b in zip(Y, Y[1:])), d]; Z = lambda v: s.z(S) + s.de(S) * v
            for w, y, a, b in zip(W, Y, L, L[1:]):
                s.bande(S, a, Z(a), b, Z(b), lin((250, 250, 250)), "voie_simple", lambda q, v, w=w: np.stack([(2.5 - np.clip(v - w(q), -2.45, 2.45)) / 5., q / 3.6], -1)); k = (g > y + .8) & (d < y - .8); rails(s, (w,), S[k][0] - .01, S[k][-1] + .01)
        dalle(s, h, col, garde, m, .7, dessus_=voies, **k)
        for (q, _), (l, v) in zip(s.t["piles"], appuis): s.ici(q, v); s.boite((0, 0, float(s.sol(q)) - 1.), (.9, l, float(s.z(q)) - h - float(s.sol(q)) + 1.05), lin(BETON) * .85, "beton", dessous=False); s.fin()
        mats(s)
    return f


def candelabre(s, q, v, h, col=(74, 92, 84)): s.ici(q, v, float(s.z(q) + s.de(q) * v) + .15); s.tour([(.16, 0), (.13, .7), (.07, .8), (.05, h - .75), (.13, h - .7), (.2, h - .2), (.04, h + .05)], 6, lin(col), "acier"); s.fin()


def motte_rouge(s):                                                  # arc d'acier à deux membrures (courbes ajustées sur le LiDAR) entre deux culées évidées de pierre ; nombre d'arcs et treillis supposés
    c, p = lin((128, 146, 138)), lin(PIERRE_CLAIRE); dalle(s, .45, (128, 146, 138), ("ornes", (128, 146, 138), None), "acier", .4, (146, 162, 154), m_m="pierre", col_m=PIERRE_CLAIRE, poutres=4); m = 46.4; bas = lambda q: 12.57 - .00463 * (q - m) ** 2; haut = lambda q: np.minimum(13.75 - .0046 * (q - m) ** 2, s.z(q) - .5); N = np.linspace(6.6, 86.2, 21); R = np.linspace(6.6, 86.2, 41)
    for v in (2.75, -.95, -4.65, -8.35):
        for z, h in ((bas, .5), (haut, .35)): y = z(R); s.anneaux(np.stack([s.P(R, v + a, y + b) for a, b in ((-.2, -h / 2), (.2, -h / 2), (.2, h / 2), (-.2, h / 2))], 1), c, "acier", rond=False)
        for i, (a, b) in enumerate(zip(N, N[1:])):
            s.plat(s.P(a, v, bas(a)), s.P(b, v, haut(b)), .16, c * .85, travers=s.P(a, 1, 0) - s.P(a, 0, 0)); s.plat(s.P(a, v, haut(a)), s.P(b, v, bas(b)), .16, c * .85, travers=s.P(a, 1, 0) - s.P(a, 0, 0))
            if float(s.z(a) - haut(a)) > .8: s.barre(s.P(a, v, haut(a)), s.P(a, v, float(s.z(a)) - .4), .24, c * .95)
    for q in N[::2]: s.barre(s.P(q, 2.75, bas(q)), s.P(q, -8.35, bas(q)), .22, c * .7)
    for q in (5.3, 87.4): s.ici(q, -2.8); s.boite((0, 0, 2.5), (1.5, 12.3, float(s.z(q)) - 3.), p, "pierre", dessous=False); s.boite((.75 if q < 50 else -.75, 0, 2.5), (1.7, 12.7, 5.9), p * .95, "pierre", dessous=False); s.fin()       # massif de retombée : son dessus est à 8,4 m (LiDAR)
    for q in (-.45, 93.1): [(s.ici(q, v), s.boite((0, 0, 4.6), (1.1, 1.1, float(s.z(q)) - 5.1), p, "pierre", dessous=False), s.fin()) for v in (3., -.9, -4.7, -8.6)]
    for q, d in ((-.45, .45), (5.2, .5), (46.4, 1.75), (87.5, .5), (93.2, .45)):      # dés et frontons au-dessus du garde-corps (LiDAR)
        for v, e in ((3.35, 1), (-8.95, -1)):
            z = float(s.z(q) + s.de(q) * v); s.ici(q, v); s.boite((0, 0, z - .5), (.95, .55, 1.85), p, "pierre"); w = 1.3 if d > 1 else .75; s.faces([(x, y, z + 1.3 + k) for y in (-.25, .25) for x, k in ((-w, 0), (w, 0), (.12, d), (-.12, d))], [(0, 1, 2, 3), (4, 5, 6, 7), (1, 5, 6, 2), (0, 4, 7, 3), (3, 2, 6, 7)], p, "pierre"); s.fin()
    for q, v, h, *_ in s.t["mats"]: candelabre(s, q, v, h)


def versailles_nord(s):                                              # dos d'âne d'un seul jet sous un portique haubané : tablier et portique au LiDAR, haubans supposés (le nuage n'en a pas de point)
    dalle(s, .45, (150, 156, 154), ("barreaux", (120, 126, 124), None), "acier", .35, sol=("planches", (172, 152, 124)), m_m="pierre", col_m=PIERRE); q = s.t["piles"][0][0]; c = lin((206, 208, 204)); s.ici(q); V = (-1.05, 2.45)
    for v in V: s.poutre((0, v, 3.), (0, v, 18.8), .3, c, "acier")
    s.boite((0, .7, 17.45), (.3, 3.2, .3), c, "acier"); s.boite((0, .7, float(s.z(q)) - .85), (.3, 3.3, .35), c * .8, "acier"); s.fin()
    for v, w in zip(V, (-.72, 2.12)):
        for d in (9.5, 19.5): [s.barre(s.P(q, v, 18.4 - (d < 12) * .8), s.P(q + e * d, w, float(s.z(q + e * d)) + .05), .05, c * .6) for e in (1, -1)]


def tortiere(s):                                                     # aucun appui dans le nuage : deux files supposées, au bord de l'eau
    dalle(s, 1.15, (176, 172, 162), ("lisses", (150, 156, 154), None), corniche=.6, poutres=7)
    for q, _ in s.t["piles"]: pile(s, q, float(s.z(q)) - 1.55, 22., 1.3, BETON, "beton", "rond", v=1.5, tete=(.7, .2), bas=2.5)
    mats(s)


def anglais(s):                                                      # viaduc de la Chézine : un portique de poteaux tous les 7,4 m, dessous de la poutre de rive à 12,6 m (LiDAR) ; nombre de poteaux par file supposé
    dalle(s, .6, (184, 178, 164), ("barreaux", (120, 128, 124), None), corniche=.45, poutres=5); c = lin((184, 178, 164)); S = np.array([.5, 83.])
    for v in (5.45, -3.55): s.bande(S, v, s.z(S) - .4, v, s.z(S) - 1.7, c, "beton", colb=c * .85); s.bande(S, v - .35, s.z(S) - 1.7, v - .35, s.z(S) - .4, c * .6, "beton"); s.bande(S, v, s.z(S) - 1.7, v - .35, s.z(S) - 1.7, c * .5, "beton")
    for q, _ in s.t["piles"]: appui(s, q, float(s.z(q)) - 1.05, (5.25, .95, -3.35), .55, 0., (.5, .9), (184, 178, 164), False)
    mats(s)


def courbet(s):                                                      # deux passages sous le tablier ; entre les deux, le nuage ne voit rien : massif supposé
    dalle(s, 1., (182, 176, 164), ("barreaux", (96, 104, 102), None), corniche=.7, poutres=8); rails(s, s.t["profil"]["tram"], h=.02); c = lin((182, 176, 164)); A = [(16.5, 34.)]
    for a, b in A:
        for e in (1, -1): v = (float(s.g((a + b) / 2)) - .7) if e > 0 else (float(s.d((a + b) / 2)) + .7); Q = np.array([a, b]); s.bande(Q, v, s.z(Q) - .95, v, 7.5, c * .92, "beton")
        for q in (a, b): s.faces([s.P(q, v, z) for v, z in ((float(s.g(q)) - .7, 7.5), (float(s.d(q)) + .7, 7.5), (float(s.d(q)) + .7, float(s.z(q)) - .95), (float(s.g(q)) - .7, float(s.z(q)) - .95))], [(0, 1, 2, 3)], c * .8, "beton")
    mats(s)


def tram_pont(*a, **k):                                              # pont-route au milieu duquel passe le tram, rails à fleur de chaussée
    def f(s): dalle(s, *a, **k); rails(s, s.t["profil"]["tram"], h=.02); mats(s)
    return f


def roche_mouton(s):                                                 # la voie qui passe par-dessus l'autre, en biais dans une dalle posée d'un mur de tranchée à l'autre
    b, c = lin((132, 122, 112)), lin(BETON)
    def dessus_(S): s.bande(S, s.g(S), s.z(S) + s.de(S) * s.g(S), s.d(S), s.z(S) + s.de(S) * s.d(S), b)
    dalle(s, .9, BETON, (None,), corniche=.5, dessus_=dessus_, cotes=()); p = lambda q, d: (q + d * .891, 2.6 - 1.96 * (q - 1.06) + d * .454)        # axe relevé dans le nuage ; d : écart en travers de la voie
    Q = np.linspace(-1., 11.2, 9); Z = lambda q, v: float(np.interp(q, s.K[:, 0], s.K[:, 3]) + np.interp(q, s.K[:, 0], s.K[:, 4]) * v)
    X = [[(*p(q, d), dz) for q in Q] for d, dz in ((-2.3, .02), (-1.5, .1), (1.5, .1), (2.3, .02))]; V = [s.P(q, v, Z(q, v) + dz) for L in X for q, v, dz in L]; n = len(Q); u = [(k, 1.96 * q * 1.12 / 3.6) for k in (.04, .2, .8, .96) for q in Q]; s.faces(V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(3) for j in range(n - 1)], lin((250, 250, 250)), "voie_simple", True, u)
    for d in (-.7525, .7525): P = [p(q, d) for q in Q]; s.anneaux([[s.P(q + a * .891, v + a * .454, Z(q, v) + .1 + h) for a, h in ((-.05, 0), (-.036, .17), (.036, .17), (.05, 0))] for q, v in P], lin(RAIL), "metal", ferme=False)
    s.barre(s.P(7.9, 9., Z(7.9, 9.) + .5), s.P(8.5, -1.8, Z(8.5, -1.8) + .5), .25, c, "beton", 1.05)       # muret du bout nord (LiDAR ; épaisseur supposée)


def au_sol(s, X, z, ep, col, m="beton", garde=()):                   # palier posé en coordonnées de l'île ; garde : couleur du garde-corps, puis ses sommets dans l'ordre
    c = lin(col); g = math.cos(s.az), math.sin(s.az); L = [(g[0] * (x - s.o[0]) + g[1] * (y - s.o[1]), -g[1] * (x - s.o[0]) + g[0] * (y - s.o[1])) for x, y in X]; n = len(L); s.faces([(x, y, k) for k in (z, z - ep) for x, y in L], [tuple(range(n)), *((i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)), tuple(range(n, 2 * n))[::-1]], c, m)
    for i, j in zip(garde[1:], garde[2:]): a, b, l = L[i], L[j], math.dist(L[i], L[j]) / 2; s.faces([(*a, z), (*b, z), (*b, z + 1.05), (*a, z + 1.05)], [(0, 1, 2, 3)], lin(garde[0]), "garde_barreaux", uv=[(0, 0), (l, 0), (l, 1), (0, 1)]); s.barre((*a, z + 1.08), (*b, z + 1.08), .06, lin(garde[0]))


def roche_voies(s):                                                  # passerelle au-dessus des voies, rampe repliée au sud ; poteaux, écrans des caténaires et grilles latérales : LiDAR
    col = (188, 184, 174); T = {t["tablier"]: t for t in s.T}; g = (112, 118, 116)
    for n, murs in (("rampe basse", (0, 0)), ("rampe haute", (0, 0)), ("passerelle", (0, 1))):
        s.prends(T[n]); dalle(s, .35, col, ("barreaux", g, None), corniche=.3, sol=("beton", (176, 172, 162)), murs=murs)
    for q, _ in s.t["piles"]: v = float(s.g(q) + s.d(q)) / 2; appui(s, q, float(s.z(q)) - .35, (v,), .55, 0., (.6, .5), col)
    for v in (.95, -.95): Q = np.linspace(27., 60., 12); s.bande(Q, v, s.z(Q) + 1.05, v, s.z(Q) + .02, lin((150, 160, 160)), "acier")        # tôle pleine au-dessus des voies électrifiées
    c = lin((150, 160, 160))
    for a, b in (((3231., 1503.5), (3233.3, 1510.5)), ((3235., 1503.7), (3236.6, 1512.3))): au_sol(s, [(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], 14.32, .06, (150, 160, 160), "acier")
    au_sol(s, [(3240.9, 1461.1), (3245.3, 1461.7), (3244.9, 1464.3), (3240.6, 1463.6)], 12.68, .35, col, garde=(g, 3, 0, 1, 2)); au_sol(s, [(3236.7, 1477.3), (3242.7, 1475.2), (3243., 1478.2), (3237., 1479.6)], 10.88, .35, col, garde=(g, 1, 2, 3, 0))
    for x, y, z in ((3244.4, 1462.8, 12.4), (3241.4, 1462.4, 12.4), (3241.9, 1477.2, 10.6), (3237.8, 1478.5, 10.6)): a, b = x - s.o[0], y - s.o[1]; s.dans((math.cos(s.az) * a + math.sin(s.az) * b, -math.sin(s.az) * a + math.cos(s.az) * b, 0), 0); s.tour([(.22, 7.6), (.22, z)], 8, lin(col) * .85, "beton"); s.fin()


def ponton(s):                                                       # ponton du Rocher d'Enfer : platelage au ras de l'eau, têtes de pieux tous les 4 m de part et d'autre (LiDAR) ; le sol de l'IGN passe à la même hauteur : on le relève de 5 cm
    s.K[:, 3] += .05; dalle(s, .3, (132, 116, 96), (None,), "planches", .25, sol=("planches", (176, 158, 132)), murs=(0, 0), cotes=()); c = lin((120, 104, 86))
    for q in np.arange(2., s.t["s1"] - 2, 4.):
        for e in (1, -1): s.ici(q, float(s.g(q)) + .1 if e > 0 else float(s.d(q)) - .1); s.boite((0, 0, 3.), (.18, .18, 1.95), c, "planches", dessous=False); s.fin()
    garde_corps(s, -1, 1., "lisses", (120, 104, 86), retrait=.05, dz=.02, s0=277.5, s1=289.)


def ponton_bac(s):                                                   # flotteur du bac et sa passerelle d'accès
    T = {t["tablier"]: t for t in s.T}; s.prends(T["ponton"]); s.K[:, 3] += .05; g = (150, 156, 154); dalle(s, .75, (170, 172, 168), (None,), corniche=.3, sol=("planches", (176, 160, 136)), murs=(0, 0), cotes=())
    garde_corps(s, -1, .95, "lisses", g, retrait=.45, dz=.08, s0=13.8, s1=29.); [(s.ici(q, 2.55), s.tour([(.16, 2.5), (.16, 6.4)], 7, lin((92, 98, 98)), "acier"), s.fin()) for q in (16., 28.5)]
    s.prends(T["passerelle"]); s.K[:, 3] += .05; dalle(s, .3, (150, 156, 154), ("lisses", g, None), "acier", .25, sol=("planches", (176, 160, 136)), murs=(0, 0))


def proce(s):                                                        # trois passerelles du parc ; garde-corps vus au LiDAR sur l'amont et l'aval, pas sur le seuil
    for t in s.T: s.prends(t); u = t["tablier"] == "seuil"; dalle(s, .35, (176, 170, 156) if u else (120, 100, 78), (None,) if u else ("lisses", (120, 100, 78), None), "beton" if u else "acier", .25, sol=("beton", (186, 180, 166)) if u else ("planches", (176, 158, 132)), m_m="pierre", col_m=PIERRE)


berlin = np.poly1d(np.polyfit([0, 16, 24, 32, 38.5, 45, 51], [1., 1.68, 1.5, 1.1, .73, .25, -.4], 2))      # milieu des deux voies, en courbe (LiDAR)
pente = lambda a, b, l=38.: (lambda q: a + (b - a) * np.asarray(q, float) / l)
BOISE = dict(col=(120, 100, 78), garde=("lisses", (124, 108, 88), None), m="acier", corniche=.25, sol=("planches", (176, 158, 132)))


FAIRE = {"Pont Anne de Bretagne": anne, "Pont Haudaudine": haudaudine, "Pont Général Audibert": audibert, "Pont Aristide Briand": briand, "Pont Willy Brandt": brandt, "Pont Résal": resal, "Pont Éric Tabarly": tabarly, "Pont Léopold Sédar Senghor": senghor, "Pont Georges Clemenceau": clemenceau, "Pont de Pirmil": pirmil,
         "Pont de Pornic": pornic, "Pont des Trois Continents": continents, "Pont de Tbilissi": tbilissi, "Ponts de la Vendée": vendee, "Viaduc ferroviaire de l'île": viaduc, "Passerelle Victor Schœlcher": lambda s: passerelle(s, 1.35, .7, (164, 172, 174), piles=(2.2, 6.)), "Passerelle Porthcawl": lambda s: passerelle(s, .6),
         "Passerelle promenade Europa": lambda s: passerelle(s, .5), "Passerelle de la cale": lambda s: passerelle(s, .35, .9, motif="lisses"),
         "Pont sud de l'île de Versailles": simple(.45, (120, 96, 74), ("barreaux", (96, 72, 54), None), "acier", .3, sol=("planches", (172, 150, 122)), m_m="pierre", col_m=PIERRE), "Pont Saint-Mihiel": mihiel, "Passage de la rue du Pont-Sauvetout": sauvetout, "Passerelles de la rue des Deux-Ponts": deux_ponts, "Pont de la rue de Feltre": simple(.9, garde=("lisses", (150, 156, 154), None), corniche=.7), "Pont de l'allée des Généraux-Patton-et-Wood": simple(.8, garde=("barreaux", VERT_FONCE, None)),
         "Pont du quai Malakoff": simple(1.3, garde=("barreaux", (70, 108, 88), None), corniche=.6), "Pont-rail du canal Saint-Félix": malakoff_rail, "Pont de la Rotonde": rotonde, "Bretelle du pont de la Rotonde": bretelle, "Pont du boulevard Saint-Aignan": simple(1., garde=("barreaux", (214, 216, 212), None), corniche=.7), "Passerelle de la carrière Misery": misery, "Belvédère de l'Hermitage": hermitage,
         "Pont du boulevard de la Liberté": simple(.9, garde=("ornes", (196, 190, 178), None), corniche=.6), "Pont de la rue Chevreul": simple(1., garde=("plein", (176, 170, 158), None), corniche=.7), "Passerelle du barrage de Pont-Rousseau": barrage, "Pont des Bataillons-FFI": ffi, "Pont Rousseau": rousseau, "Pont du boulevard du Général-de-Gaulle": gaulle,
         "Pont de la Morinière": moriniere, "Pont du tramway de la Jaguère": jaguere_tram, "Passerelle de l'allée Adrienne-Bolland": bolland, "Passerelle basse de la Jaguère": basse, "Pont de l'avenue André-Malraux": simple(1., garde=("barreaux", (132, 138, 136), None), corniche=.6), "Pont de la rue Julien-Marchais": simple(.7, garde=("barreaux", (224, 226, 222), None), corniche=.45),
         "Passerelle du square du Marchand-de-Sable": simple(.35, (120, 100, 78), ("lisses", (120, 100, 78), None), "acier", .25, sol=("planches", (178, 160, 134))), "Passerelle du parc de la Carterie": simple(.3, (120, 100, 78), ("lisses", (120, 100, 78), None), "acier", .22, sol=("planches", (186, 172, 148))), "Passerelle de la Maison Radieuse": radieuse,
         "Pont du Général-de-la-Motte-Rouge": motte_rouge, "Pont du quai de Versailles": tram_pont(.8, (184, 178, 166), ("barreaux", (104, 112, 110), None), corniche=.55, m_m="pierre", col_m=PIERRE), "Passerelle nord de l'île de Versailles": versailles_nord, "Pont de la Tortière": tortiere, "Passerelle de la Houssinière": simple(.3, **BOISE), "Passerelle de l'embouchure du Cens": simple(.35, **BOISE), "Passerelle de la Tortière": simple(.35, **BOISE),
         "Ponton du bac de l'Erdre": ponton_bac, "Ponton du Rocher d'Enfer": ponton, "Pont du boulevard du Petit-Port": tram_pont(.8, garde=("lisses", (150, 156, 154), None), corniche=.55), "Pont du chemin de la Censive-du-Tertre": simple(.5, garde=("lisses", (150, 156, 154), None), corniche=.35, sol=("beton", (128, 126, 122))), "Pont du parking de la Censive": simple(.4, garde=("lisses", (124, 108, 88), None), corniche=.3, sol=("beton", (128, 126, 122))),
         "Pont du Cens à la Censive": simple(.5, garde=("lisses", (124, 108, 88), None), corniche=.35, sol=("beton", (150, 146, 138))), "Pont du boulevard Amiral-Courbet": courbet, "Pont-rail ouest du boulevard de Berlin": rail_dalle((1.7, -1.75)), "Pont-rail est du boulevard de Berlin": rail_dalle((lambda q: berlin(q) + 1.8, lambda q: berlin(q) - 1.8)),
         "Pont-rail de l'Arche de Mauves": rail_dalle((pente(19.2, 18.7), pente(15.7, 16.), pente(11.8, 12.1), pente(2., 4.2), pente(-1.7, .4), pente(-12.2, -9.5), pente(-15.9, -13.2)), 1., (170, 164, 152), m="beton", appuis=((54., 1.5),)), "Pont-rail sud de la rue du Pont-de-l'Arche-de-Mauves": rail_dalle((1.35, -2.3), 1., (170, 164, 152), m="beton"),
         "Pont-rail du raccordement de Malakoff": rail_dalle((1.45, -2.25)), "Pont-rail du chemin de la Roche": rail_dalle((1.75, -1.75)), "Pont-rail sur la ligne d'Angers": rail_dalle((3.1, -.45)), "Pont-rail de la Roche": roche_mouton, "Pont de la Roche": simple(.9, garde=("plein", (186, 178, 162), None), corniche=.6), "Passerelle des voies de la Roche": roche_voies,
         "Pont de l'avenue du Parc-de-Procé": simple(.6, garde=("lisses", (124, 108, 88), None), corniche=.4, m_m="pierre", col_m=PIERRE), "Pont du boulevard des Anglais": anglais, "Passerelles du parc de Procé": proce, "Pont de la rue Bouchaud": simple(.8, garde=("barreaux", (96, 104, 102), None), corniche=.5, m_m="pierre", col_m=PIERRE), "Pont de la rue du Colonel-Desgrées-du-Lou": simple(.5, garde=("lisses", (150, 156, 154), None), corniche=.35, sol=("beton", (128, 126, 122)))}


# ---- matières, sortie, tassement du fichier
def materiau(nom, r, m, img=None):
    q = bpy.data.materials.new(nom); q.use_nodes = True; nt = q.node_tree; p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m; v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"
    if not img: nt.links.new(v.outputs["Color"], p.inputs["Base Color"]); return q
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(img); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1; co = [x for x in mx.inputs if x.type == "RGBA"]; nt.links.new(ti.outputs["Color"], co[0]); nt.links.new(v.outputs["Color"], co[1]); nt.links.new(next(x for x in mx.outputs if x.type == "RGBA"), p.inputs["Base Color"])
    if img.endswith("png"): nt.links.new(ti.outputs["Alpha"], p.inputs["Alpha"])
    return q


def tasse(f, decoupe="garde_"):                                     # positions sur 16 bits, normales sur 8 (KHR_mesh_quantization, lu par three.js sans module) ; les garde-corps découpés au seuil
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; vues, corps = [], []; T = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def lit(i): a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; k = K[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); return np.frombuffer(B, T[a["componentType"]], a["count"] * k, o).reshape(-1, k)
    def ajoute(d, pas=None, cible=None): d += b"\0" * (-len(d) % 4); vues.append({"buffer": 0, "byteOffset": sum(map(len, corps)), "byteLength": len(d), **({"byteStride": pas} if pas else {}), **({"target": cible} if cible else {})}); corps.append(d); return len(vues) - 1
    acc = []; noeuds = {}; [noeuds.setdefault(x["mesh"], []).append(x) for x in J["nodes"] if "mesh" in x]
    for i, me in enumerate(J["meshes"]):
        P = [lit(p["attributes"]["POSITION"]) for p in me["primitives"]]; lo, hi = np.min([p.min(0) for p in P], 0).astype(float), np.max([p.max(0) for p in P], 0).astype(float); c = (lo + hi) / 2; e = float((hi - lo).max() / 2 / 32767)
        for p, xyz in zip(me["primitives"], P):
            at = p["attributes"]; N = lit(at["NORMAL"]); q = np.zeros((len(xyz), 4), "<i2"); q[:, :3] = np.round((xyz - c) / e); m = np.zeros((len(N), 4), "i1"); m[:, :3] = np.round(N * 127); ind = lit(p["indices"]).ravel(); ind = ind.astype("<u2") if len(xyz) < 65535 else ind.astype("<u4")
            new = lambda a: (acc.append(a), len(acc) - 1)[1]; r = {"POSITION": new({"bufferView": ajoute(q.tobytes(), 8, 34962), "componentType": 5122, "count": len(q), "type": "VEC3", "min": q[:, :3].min(0).tolist(), "max": q[:, :3].max(0).tolist()}), "NORMAL": new({"bufferView": ajoute(m.tobytes(), 4, 34962), "componentType": 5120, "normalized": True, "count": len(q), "type": "VEC3"})}
            if "TEXCOORD_0" in at and "Texture" in json.dumps(J["materials"][p["material"]]): r["TEXCOORD_0"] = new({"bufferView": ajoute(lit(at["TEXCOORD_0"]).tobytes(), 8, 34962), "componentType": 5126, "count": len(q), "type": "VEC2"})
            r["COLOR_0"] = new({"bufferView": ajoute(np.round(lit(at["COLOR_0"]) / 257.).astype("u1").tobytes(), 4, 34962), "componentType": 5121, "normalized": True, "count": len(q), "type": "VEC4"}); p["attributes"] = r; p["indices"] = new({"bufferView": ajoute(ind.tobytes(), None, 34963), "componentType": 5123 if ind.dtype.itemsize == 2 else 5125, "count": len(ind), "type": "SCALAR"})
        for x in noeuds.get(i, []): a, b_, g, w = x.get("rotation", [0, 0, 0, 1]); u = np.array([a, b_, g]); x["translation"] = (np.array(x.get("translation", [0, 0, 0])) + c + 2 * np.cross(u, np.cross(u, c) + w * c)).tolist(); x["scale"] = [e] * 3
    for im in J.get("images", []): v = J["bufferViews"][im["bufferView"]]; im["bufferView"] = ajoute(B[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
    for q in J["materials"]:
        if q["name"].startswith(decoupe): q.update(alphaMode="MASK", alphaCutoff=.35)
        q["doubleSided"] = True
    J.update(accessors=acc, bufferViews=vues, buffers=[{"byteLength": sum(map(len, corps))}], extensionsUsed=sorted({*J.get("extensionsUsed", []), "KHR_mesh_quantization"}), extensionsRequired=["KHR_mesh_quantization"]); t = json.dumps(J, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); B = b"".join(corps)
    open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(B)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(B), b"BIN\0") + B); return sum(a["count"] for a in acc if a["type"] == "VEC3") // 2


def exporte(f): bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); return tasse(f)


if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); J = json.load(open(D + "ponts.json")); T = J["tabliers"]; n = sum(map(cale, T)); mat = {k: materiau(k, r, m, i and IM + i) for k, (r, m, i) in MATS.items()}; N = {}
    if n: print("   mâts calés sur les têtes du LiDAR :", n)
    if n and not voulu: json.dump(J, open(D + "ponts.json", "w"), ensure_ascii=False, separators=(",", ":"))      # assembler_ile.py y lit la place des lampes allumées la nuit
    for t in T:
        if t["cle"]: mat["ch_" + t["cle"]] = materiau("ch_" + t["cle"], .93, 0, f"{IM}chaussee_{t['cle']}.jpg")
        if t["cle"] and "fresque" in t["profil"]: mat["fr_" + t["cle"]] = materiau("fr_" + t["cle"], .9, 0, f"{IM}fresque_{t['cle']}.jpg")
    for nom in dict.fromkeys(t["nom"] for t in T):
        if voulu and not any(v in nom for v in voulu): continue
        s = Pont(nom, [t for t in T if t["nom"] == nom]); FAIRE.get(nom, pont_rail)(s); N[nom] = (s.pose(mat), len(s.V)); print(f"   {nom} : {N[nom][0]} triangles, {N[nom][1]} sommets", flush=True)
    for c in J.get("couverts", []):
        if not voulu or any(v in c["nom"] for v in voulu): s = galerie(c); N[c["nom"]] = (s.pose(mat), len(s.V)); print(f"   {c['nom']} : {N[c['nom']][0]} triangles", flush=True)
    f = D + "ponts.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/ponts_essai.glb"; n = exporte(f); print("TRIANGLES", sum(a for a, _ in N.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
