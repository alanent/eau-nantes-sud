"""Les emblèmes de l'île hors du carré des Nefs, modelés d'après le LiDAR (cotes) et les photos (forme, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_ile.py -- [nom...] </dev/null
Entrées : data/jumeau/ile/ile/luminaires.json (cartes/jumeau/ponts.py). Sorties : data/jumeau/ile/ile/emblemes_ile.glb, repère « île », Y vers le haut, et emblemes_ile.json (place, sources, bâtiments remplacés).
Les mâts d'éclairage sont des copies d'un même modèle (EXT_mesh_gpu_instancing). Avec un nom en argument, seul cet emblème est fait, dans $TMPDIR/ile_essai.glb."""
import json, math, os, struct, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_ponts as B
E, lin = B.E, B.lin
D = B.D
MATS = dict(peinture=(.72, 0), mat=(.92, 0), panneaux=(.5, .25), plafond=(.85, 0), acier=(.55, 0), verre=(.10, .15), metal=(.45, .6)); PERIODE = dict(panneaux=8.1, plafond=8.1)


# ---- textures
def images():
    T = E.textures(); N = 512; g = np.random.default_rng(5); o = {"mat": T["mat"]}; q = np.empty(N * N * 4, "f4"); T["peinture"].pixels.foreach_get(q); q[:] = 1 - (1 - q) * .42; im = bpy.data.images.new("tex_tole", N, N); im.pixels.foreach_set(q); im.pack(); o["peinture"] = im; x = np.arange(N) * 8.1 / N
    trait = lambda p, l: np.minimum(x % p, p - x % p) < l / 2
    a = np.ones((N, N)) * .96; ton = g.uniform(.86, 1., (6, 3)); a *= ton[(x // 1.35).astype(int)[:, None], (x // 2.7).astype(int)[None]]; a[trait(1.35, .035)] *= .62; a[:, trait(2.7, .035)] *= .62; o["panneaux"] = a      # tôles de 2,7 × 1,35 m
    p = np.full((N, N), .34); p[trait(.9, .05)] = .52; p[:, trait(.9, .05)] = .52; p[trait(2.7, .16)] = .82; p[:, trait(2.7, .16)] = .82; p[trait(8.1, .42)] = 1.; p[:, trait(8.1, .42)] = 1.; o["plafond"] = p                 # caissons du plafond : 8,1, 2,7 et 0,9 m
    for k in ("panneaux", "plafond"): c = np.ones((N, N, 4), "f4"); c[..., :3] = o[k][..., None]; im = bpy.data.images.new("tex_" + k, N, N); im.pixels.foreach_set(c.ravel()); im.pack(); o[k] = im
    return o


def matieres():
    T, o = images(), {}
    for n, (r, m) in MATS.items():
        q = bpy.data.materials.new(n); q.use_nodes = True; nt = q.node_tree; p = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); p.inputs["Roughness"].default_value = r; p.inputs["Metallic"].default_value = m; v = nt.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Color"; o[n] = q
        if n not in T: nt.links.new(v.outputs["Color"], p.inputs["Base Color"]); continue
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = T[n]; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1; co = [x for x in mx.inputs if x.type == "RGBA"]; nt.links.new(ti.outputs["Color"], co[0]); nt.links.new(v.outputs["Color"], co[1]); nt.links.new(next(x for x in mx.outputs if x.type == "RGBA"), p.inputs["Base Color"])
    return o


class Emb(E.Objet):
    """Un emblème, avec les barres légères des ponts ; les noms de matières sont ceux de MATS."""
    barre = B.Pont.barre

    def pose(s, mats):
        s.U = [[math.nan, math.nan]] * len(s.V)
        if s.sale:                                                   # poussière et coulures de rouille, plus légères qu'aux Nefs
            V = np.array(s.V); C = np.array(s.C); g1, g3 = E.grain(V, 1.7), E.grain(V, .45, 2); g2 = E.grain(V * [1, 1, .22], .55, 1); C = C * (1 - s.sale * (.34 * np.clip(g2 - .35, 0, 1) + .2 * g1))[:, None]; r = np.clip((g1 * .55 + g3 * .45 - .64) * 6, 0, 1)[:, None] * s.sale * .7; s.C = (C * (1 - r) + lin(E.ROUILLE) * .9 * r).tolist()
        B.PERIODE.update(PERIODE); return B.Pont.pose(s, mats)

    def mur(s, a, b, z0, z1, col, m="panneaux"): s.faces([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], col, m)

    def dalle(s, x0, x1, y0, y1, z, col, m="mat"): s.faces([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], col, m)


# ---- la grue Titan grise
def titan():                                                         # axe du fût et cotes : LiDAR ; formes : photos de rue
    s = Emb("grue_titan_grise", (-579.8, -665.3, 0), 0., sale=.55, bas=7.); G, F, K = lin((172, 176, 176)), lin((138, 142, 142)), lin((52, 54, 56)); rec = lambda x, y, a, b, z: E.carre(x, y, a, b, z)
    s.dans((0, 0, 0), math.radians(-3))
    for sx in (1, -1):
        for y0, yt in ((11.2, 1.5), (-5.9, -1.5)):                   # quatre jambes caissons, deux longues vers le nord
            x0, xt = sx * 5.4, sx * 1.55; f = lambda z: (np.interp(z, (11, 24.3), (x0, xt)), np.interp(z, (11, 24.3), (y0, yt))); s.anneaux([rec(x0, y0, .55, .75, 9.4), rec(*f(11.), .62, .85, 11.), rec(*f(17.), .8, 1., 17.), rec(*f(24.3), .95, 1.05, 24.3)], G, rond=False)
            for e in (-1, 1): s.boite((x0 + e * 2.3, y0, 7.75), (2.9, .9, 1.15), G, evase=(.8, 1)); [s.poutre((x0 + e * 2.3 + d, y0 - .3, 7.55), (x0 + e * 2.3 + d, y0 + .3, 7.55), .8, K, "metal", cotes=8, bouts=True) for d in (-.75, .75)]
            s.boite((x0, y0, 8.7), (5.6, .8, .8), F, evase=(.45, 1)); s.boite((x0 + sx * 4.1, y0, 7.6), (.5, .8, .8), G)
        x = sx * 5.4; g = lambda z, y0, yt: (np.interp(z, (11, 24.3), (x, sx * 1.55)), np.interp(z, (11, 24.3), (y0, yt)), z)
        for z, h in ((12.2, .75), (16.7, .6)): s.poutre(g(z, 11.2, 1.5), g(z, -5.9, -1.5), .55, G, h=h)
    for y0, yt in ((11.2, 1.5), (-5.9, -1.5)):
        for z, h in ((12.2, .75), (16.7, .6)): a, b = (np.interp(z, (11, 24.3), (q, r)) for q, r in ((5.4, 1.55), (y0, yt))); s.poutre((-a, b, z), (a, b, z), .55, G, h=h)
    s.tour([(1.9, 11.6), (1.9, 16.7), (1.75, 22), (1.6, 24.4), (2.1, 25.6), (2.35, 26.1)], 16, G); s.tour([(1.93, z) for z in (13.9, 14.05)], 16, F)
    for k in range(20): s.barre((-1.2, 2.1, 12.4 + .6 * k), (-.7, 2.1, 12.4 + .6 * k), .04, F)      # échelle
    for e in (-1.2, -.7): s.barre((e, 2.1, 12), (e, 2.1, 25), .06, F)
    s.fin(); s.dans((0, 0, 0), math.radians(251.4))                  # partie tournante, x vers la grande flèche
    s.tour([(2.3, 26.1), (3.05, 26.2), (3.05, 26.75), (0, 26.75)], 16, F, rond=False); s.garde([(3. * math.cos(a), 3. * math.sin(a), 26.75) for a in np.linspace(0, 2 * math.pi, 13)], 1.05, F, pas=1.6, l=.05, m="acier")
    niv = [(26.8, 1.35, 1.35), (28.2, 1.75, 1.6), (31, 2.15, 1.85), (34.5, 2.5, 2.05), (38, 2.55, 2.1), (43.2, 2.55, 2.1)]; d = lambda z: np.interp(z, [n[0] for n in niv], [n[1] for n in niv]); w = lambda z: np.interp(z, [n[0] for n in niv], [n[2] for n in niv])
    def face(P, L, trous):                                           # une face du fût percée de baies arrondies ; P(u, z) → point, u de -1 à 1
        for z0, z1, r in trous:
            for e in (-1, 1): zz = np.linspace(z0, z1, 9); t = (zz - z0) / (z1 - z0) * 2 - 1; b = r * np.sqrt(np.clip(1 - np.abs(t) ** 3, 0, 1)); s.faces([P(e, z) for z in zz] + [P(e * u, z) for u, z in zip(b, zz)], [(i, i + 1, i + 10, i + 9) for i in range(8)], G, "peinture")
        zz = [26.8] + [z for a, b, _ in trous for z in (a, b)] + [43.2]
        for a, b in zip(zz[::2], zz[1::2]): s.faces([P(-1, a), P(1, a), P(1, b), P(-1, b)], [(0, 1, 2, 3)], G)
    T = ((27.6, 30.4, .62), (31.2, 34.2, .66), (35., 38., .62))
    for e in (-1, 1): face(lambda u, z: (e * d(z), u * w(z), z), 1, T); face(lambda u, z: (u * d(z), e * w(z), z), 1, T[:2] if e < 0 else T)
    for z in (30.8, 34.6, 38.5): s.anneaux([[(x * d(z) + q * x * .1, y * w(z) + q * y * .1, z + h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, h in ((0, -.1), (1, -.1), (1, .1), (0, .1))], F, rond=False)
    s.tour([(1.25, 26.7), (1.15, 31), (.95, 36), (.8, 43)], 10, F); s.boite((0, 0, 43.2), (6.4, 5., .5), F); s.garde([(-3.2, -2.5, 43.7), (3.2, -2.5, 43.7), (3.2, 2.5, 43.7), (-3.2, 2.5, 43.7), (-3.2, -2.5, 43.7)], 1., F, pas=2., l=.05, m="acier")
    s.boite((-5.9, -.45, 38), (4.8, 6.3, 6.3), G); s.boite((-5.9, -.45, 44.3), (5.1, 6.6, .22), F); s.boite((-5.9, -.45, 37.7), (5., 6.5, .3), F)
    for y in (-2.4, -.8, .8, 2.): s.boite((-8.32, y - .3, 41.2), (.05, .9, 1.3), lin((52, 62, 68)), "verre")
    for x in (-7.2, -5.9, -4.6): [s.boite((x, y, 41.2), (.8, .05, 1.3), lin((52, 62, 68)), "verre") for y in (-3.62, 2.72)]
    s.boite((3.5, 1.2, 40.2), (1.8, 1.7, 2.1), G); s.boite((4.42, 1.2, 40.9), (.05, 1.4, 1.1), lin((52, 62, 68)), "verre")      # cabine du grutier (supposée)
    zb, W = 45.3, 1.9; zh = lambda x: np.interp(x, (-25, -22, -12.5, -5, 1, 19.8, 33, 42, 44.5), (45.9, 48, 50, 52, 53, 50, 48, 46.4, 46.)); X = [-25, -21.5, -17, -12.5, -8.5, -4.5, 0, 4] + [4 + 4.05 * k for k in range(1, 11)]
    for x in (-3, 3): [s.poutre((x * .8, y, 43.6), (x * .8, y, zb), .4, G) for y in (-W, W)]
    for i, (a, b) in enumerate(zip(X, X[1:])):
        c = 1 - 2 * (i % 2)
        for y in (-W, W):
            s.poutre((a, y, zb), (b, y, zb), .34, G, h=.5); s.poutre((a, y * .82, zh(a)), (b, y * .82, zh(b)), .28, G); s.barre((b, y, zb), (b, y * .82, zh(b)), .16, F, "peinture"); p, q = ((a, y, zb), (b, y * .82, zh(b))) if b <= 0 else ((a, y * .82, zh(a)), (b, y, zb)); s.barre(p, q, .17, F, "peinture")
        for k in (0, .5): x = a + (b - a) * k; s.barre((x, -W, zb), (x, W, zb), .18, F, "peinture")
        s.barre((b, -W * .82, zh(b)), (b, W * .82, zh(b)), .14, F, "peinture"); s.barre((a, -W * c, zb), (b, W * c, zb), .12, F, "peinture"); s.barre((a, -W * .82 * c, zh(a)), (b, W * .82 * c, zh(b)), .11, F, "peinture")
    s.boite((42.6, 0, 44.6), (3.8, 4.4, 1.9), F); s.boite((-23.9, 0, 43.2), (4.2, 4.5, 3.1), F); s.boite((-23.9, 0, 46.3), (4.4, 4.7, .15), G)      # bout de flèche ; contrepoids
    s.poutre((-20, 0, zb + .2), (41, 0, zb + .2), .7, lin((118, 116, 108)), h=.06); s.garde([(-20, .42, zb + .2), (41, .42, zb + .2)], 1., F, pas=4.05, l=.05, m="acier")
    s.boite((12, 0, 44.2), (3.4, 3.2, .8), F); s.boite((12, 0, 42.6), (1.2, .8, 1.5), K); [s.barre((12 + e, 0, 43.8), (12 + e, 0, 44.4), .06, K) for e in (-.3, .3)]      # chariot et moufle
    for y in (-.9, .9): s.barre((-1, y, 53), (-1, y, 54.3), .09, F)
    s.barre((-1, 0, 53), (-1, 0, 55.3), .07, F); s.garde([(-4.5, -1.7, 52.2), (0, -1.7, 53.1), (3, -1.7, 52.7)], .9, F, pas=2.2, l=.05, m="acier"); s.fin(); return s


# ---- les Anneaux
ANNEAUX = [(-605.54, -563.99, 9.56), (-588.12, -531.92, 9.52), (-569.33, -496.77, 9.57), (-555.72, -471.06, 9.66), (-540.91, -443.63, 9.65), (-526.58, -416.76, 9.65), (-510.5, -387.34, 9.45), (-497.36, -362.67, 9.55), (-482.16, -334.38, 9.46), (-466.98, -306.13, 9.49), (-451.24, -276.71, 9.56), (-436.88, -250.04, 9.57), (-421.69, -221.74, 9.56), (-406.46, -193.54, 9.59), (-392.74, -167.98, 9.68), (-376.14, -137.06, 9.69), (-360.55, -108.1, 9.69), (-622.2, -594.5, 9.56)]


def anneaux():                                                       # « Les Anneaux », Daniel Buren et Patrick Bouchain : cercles verticaux de 4 m, plan perpendiculaire au quai (LiDAR) ; la section du bandeau et la console sont supposées
    s = Emb("anneaux_buren", (*ANNEAUX[8][:2], 0), 0., sale=.12); Q = lin((222, 224, 224)); I = lin((196, 200, 200)); C = lin((150, 146, 138)); a = np.linspace(0, 2 * math.pi, 37)[:-1]; x0, y0 = ANNEAUX[8][:2]
    for x, y, z in ANNEAUX:
        s.dans((x - x0, y - y0, z), math.radians(122.4))              # x local vers l'intérieur du quai, le cercle est dans le plan (x, z)
        R = lambda r, e: [(r * math.cos(t), e, r * math.sin(t)) for t in a]
        for A, c in (((R(2.05, -.17), R(2.05, .17)), Q), ((R(2.05, .17), R(1.93, .17)), Q), ((R(1.93, .17), R(1.93, .06)), Q), ((R(1.93, .06), R(1.93, -.06)), I), ((R(1.93, -.06), R(1.93, -.17)), Q), ((R(1.93, -.17), R(2.05, -.17)), Q)): s.anneaux(A, c, "acier")
        s.boite((0, 0, -2.75), (1.3, .6, .75), C, "mat"); s.fin()
    return s


# ---- le palais de justice
def palais():                                                        # trame de 8,1 m, corps à 25 m, dernier étage en retrait sous une toiture bombée à 29,7 m, portique au nord (LiDAR) ; vitrages et panneaux d'après les photos de rue
    s = Emb("palais_de_justice", (354912.3 - 354500, 6688569.6 - 6688350, 0), math.radians(5.66), sale=0); T = 8.1; P, Q, H = lin((96, 104, 110)), lin((74, 80, 86)), lin((150, 158, 162)); V = lin((30, 38, 44)); X, S0, N0, G = 56.7, -40.5, 40.5, 16.2; Z0, Z1, Z2 = 10.6, 23.75, 25.05
    noir = lin((38, 41, 45)); acier = lin((92, 100, 104)); dl = lin((128, 126, 120))
    # soubassement et sol du portique
    for a, b in (((-X, S0), (X, S0)), ((X, S0), (X, G)), ((-X, G), (-X, S0))): s.mur(a, b, 5.6, Z0, Q)
    s.dalle(-X, X, G, N0 + .4, 8.85, dl); s.mur((X, N0 + .4), (-X, N0 + .4), 6., 8.85, Q)
    for e in (-1, 1): s.boite((e * (X - .2), (G + 44.5) / 2, 5.6), (.4, 44.5 - G, Z0 - 5.6), Q, "panneaux")
    for e in (-1, 1): s.boite((e * (X + .02), (S0 + 44.5) / 2, Z0), (.3, 44.5 - S0, .12), P, "acier")
    # façades : panneaux de verre de 2,7 m dans une grille en saillie, ou tôle aux joints clairs avec un rang de fenêtres en haut
    def facade(o, d, n, L, plein=(), Z0=Z0):                                # o : départ, d : direction, n : normale dehors, L : nombre de travées de 2,7 m
        o, d, n = (np.array(k, float) for k in (o, d, n)); at = lambda u, r=0.: tuple(o + d * u * 2.7 + n * r)
        ZZ = [Z0, 13.6, 16.3, 19., 21.7, Z1 + .1]
        s.mur(at(0), at(L), Z0, Z1 + .3, V, "verre")
        for i in range(L):
            for j, (z0, z1) in enumerate(zip(ZZ, ZZ[1:])):          # chaque vitre a sa nuance : rideaux et reflets
                t = (math.sin(i * 12.9898 + j * 78.233 + o[0] + o[1]) * 43758.5453) % 1
                if not any(a <= i < b for a, b in plein) and t > .45: s.mur(at(i + .04, .03), at(i + .96, .03), z0 + .1, z1 - .1, V * (1.2 + 3.2 * (t - .45)) + .004, "verre")
        for i in range(L + 1):
            gros = i % 3 == 0; s.dans((*at(i, .16), Z0), math.atan2(d[1], d[0])); s.boite((0, 0, 0), (.46 if gros else .2, .34, Z1 + .2 - Z0), acier * (1 if gros else .85), "acier", dessous=False); s.fin()
        for z in ZZ[1:]: a, b = np.array([*at(0, .12), z]), np.array([*at(L, .12), z]); s.poutre(a, b, .24, acier * .9, "acier", h=.2)
        for a, b in plein:
            s.mur(at(a, .3), at(b, .3), Z0, 21.7, P * .8); s.faces([(*at(a, .3), 21.7), (*at(b, .3), 21.7), (*at(b), 21.7), (*at(a), 21.7)], [(0, 1, 2, 3)], P, "acier")
            for u in range(a, b + 1, 3): s.mur(at(u - .025, .33), at(u + .025, .33), Z0 + 1., 21.5, H, "acier")
    facade((X, S0), (0, 1), (1, 0), 21, ((3, 15),)); facade((-X, G), (0, -1), (-1, 0), 21, ((6, 18),)); facade((-X, G), (1, 0), (0, 1), 42, Z0=8.85); facade((-X, S0), (1, 0), (0, -1), 42)
    # portique : poteaux carrés en façade et sur les côtés, une file intérieure, plafond à caissons
    for v, L in ((N0, range(15)), (32.4, (0, 14)), (24.3, (0, 1, 3, 5, 7, 9, 11, 13, 14))):
        for i in L: x = np.clip(-X + T * i, -X + .35, X - .35); s.boite((x, v - (.35 if v == N0 else 0), 8.4), (.62, .62, Z1 - 8.3), acier * 1.12, "acier", dessous=False)
    s.dalle(-X, X, G, N0, Z1, lin((112, 114, 112)), "plafond")
    for i in range(1, 14): s.poutre((-X + T * i, G, Z1 - .12), (-X + T * i, N0, Z1 - .12), .4, acier * .62, "acier", h=.5)
    for v in (24.3, 32.4): s.poutre((-X, v, Z1 - .12), (X, v, Z1 - .12), .4, acier * .62, "acier", h=.5)
    # acrotère du grand corps et terrasse
    for a, b in (((X, S0), (X, N0)), ((X, N0), (-X, N0)), ((-X, N0), (-X, S0)), ((-X, S0), (X, S0))): n = E.unit((b[1] - a[1], a[0] - b[0])); a, b = (tuple(np.array(k) + n * .3 + E.unit(np.array(k)) * .1) for k in (a, b)); s.mur(a, b, Z1 - .02, Z2, P * 1.15)
    s.dalle(-X - .3, X + .3, S0 - .3, N0 + .3, Z2 - .02, lin((118, 122, 122)))
    s.garde([(X, S0, Z2), (X, N0, Z2), (-X, N0, Z2), (-X, S0, Z2)], 1., acier * .9, pas=2.7, l=.045, lisses=3, m="acier")
    # dernier étage : murs en retrait, patios plantés, brise-soleil au nord
    for a, b in (((54, S0 + .8), (54, 35.5)), ((48, 32), (-48, 32)), ((-54, 35.5), (-54, S0 + .8)), ((54, 35.5), (48, 35.5)), ((48, 35.5), (48, 32)), ((-48, 32), (-48, 35.5)), ((-48, 35.5), (-54, 35.5)), ((-54, S0 + .8), (54, S0 + .8))): s.mur(a, b, Z2, 29., V * 1.6, "verre")
    for k in range(41): s.barre((-54 + 2.7 * k, 32.05, Z2), (-54 + 2.7 * k, 32.05, 29), .14, acier, "acier") if abs(-54 + 2.7 * k) < 48 else None
    for k in range(36): x = -47.2 + 2.7 * k; s.boite((x, 34.2, 28.2), (.12, 3.4, .65), H * .8, "acier")      # lames du brise-soleil
    s.poutre((-48, 35.9, 28.5), (48, 35.9, 28.5), .16, H * .8, "acier"); TR = [((a, b), (c, d)) for c, d in ((14.4, 19.2), (-4.6, -.2), (-23.4, -18.6)) for a, b in ((-48, -25), (-16, 16), (24.8, 47.8))]
    for (a, b), (c, d) in TR:
        for p, q in (((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c))): s.mur(p, q, Z2, 29.35, V * 1.5, "verre")
        s.dalle(a, b, c, d, Z2 + .05, lin((66, 72, 50))); g = np.random.default_rng(int(abs(c * 7 + a)))
        for _ in range(int((b - a) * 1.3)): h = g.uniform(.4, 1.6); s.dans((g.uniform(a + .6, b - .6), g.uniform(c + .6, d - .6), Z2)); s.tour([(h * .55, .1), (h * .7, h * .55), (0, h)], 5, lin(g.choice([(74, 92, 48), (92, 104, 60), (104, 92, 62)])), "mat"); s.fin()
        for k in range(int((b - a) / 2.7) + 1): [s.barre((a + 2.7 * k, y, Z2), (a + 2.7 * k, y, 29.3), .1, acier, "acier") for y in (c + .06, d - .06)]
    # toiture : nappe continue, quatre bombements entre les patios, bords rabattus
    vs = [S0, -39, -36, -32.5, -28, -23.4, -18.6, -16, -12, -8, -4.6, -.2, 3, 7.5, 11, 14.4, 19.2, 22, 26, 29, 32.6]; zs = [28.95, 29.35, 29.55, 29.8, 29.5, 29.22, 29.25, 29.4, 29.65, 29.35, 29.2, 29.22, 29.35, 29.72, 29.4, 29.2, 29.25, 29.4, 29.65, 29.45, 29.1]
    bord = lambda v: np.interp(v, (-41, -20, -10, 40), (57.0, 56.6, 54.9, 54.9)); us = [-1., -.985, -.93, -48, -25, -16, 0, 16, 24.8, 47.8, .93, .985, 1.]
    def pt(u, v, z): b = bord(v); r = abs(u) if abs(u) <= 1 and u != 0 else 0; x = u * b if r else u; return (x, v, 28.75 if r == 1 else 29.05 if r == .985 else 29.35 if r == .93 else max(z, 29.72) if abs(x) > 40 and abs(x) == 47.8 or abs(x) == 48 else z)
    A = np.array([[pt(u, v, z) for u in us] for v, z in zip(vs, zs)]); n = len(us); dans = lambda x, y: any(a < x < b and c < y < d for (a, b), (c, d) in TR); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(vs) - 1) for i in range(n - 1) if not dans(*(A[j, i, :2] + A[j + 1, i + 1, :2]) / 2)]
    s.faces(A.reshape(-1, 3), F, lin((140, 148, 154)), "peinture", True)
    for e in (-1, 1): s.faces([(e * x, v, z) for v in (32.6, 35.9) for x, z in ((47.9, 29.7), (52, 29.3), (54.9, 28.75))], [(0, 1, 4, 3), (1, 2, 5, 4)], lin((140, 148, 154)), "peinture", True)
    for a, b in (((-57, S0), (57, S0)), ((48, 32.6), (-48, 32.6))): s.mur(a, b, 28.5, 29. if a[1] < 0 else 29.12, H * .8, "acier")
    for e in (-1, 1): s.faces([(e * bord(v), v, z) for v in (S0, -20, -10, 35.9) for z in (28.4, 28.76)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], H * .75, "acier"); s.faces([(e * x, v, 28.42) for v in (S0, -20, -10, 35.9) for x in (53.8, bord(v))], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], H * .5, "acier")
    for v in vs[1:-1:2]: s.barre((-52, v, np.interp(v, vs, zs) + .02), (52, v, np.interp(v, vs, zs) + .02), .05, H * .7, "acier") if not any(c <= v <= d for _, (c, d) in TR) else None
    for x, y in ((-54, 11), (54, 11), (-22.5, 4.6), (23.4, 4.6), (-20, -6.6), (20.7, -6.6), (-21, -23.8), (22, -23.8), (-55.5, -22), (55.5, -22)): s.boite((x, y, 29.3), (2.6, 2.6, .5), lin((206, 212, 214)), "mat")                       # lanterneaux
    # au sud : portiques à barreaudage de 2,7 m, escaliers de secours, écrans latéraux
    fin = acier * 1.1; yy = -44.6
    for i in range(15): s.poutre((-X + T * i, yy, 6), (-X + T * i, yy, 28.9), .26, fin, "acier")
    for z in (9.9, 12.6, 15.3, 18., 20.7, 23.4, 26.1, 28.85): s.barre((-X, yy, z), (X, yy, z), .26 if z > 28 else .12, fin)
    for i in range(15): s.barre((-X + T * i, yy, 28.85), (-X + T * i, S0, 28.85), .22, fin)
    for e in (-1, 1):
        for v in np.arange(-64.8, -44, T): s.poutre((e * X, v, 6), (e * X, v, 28.9), .3, fin, "acier")
        for z in (10.6, 12.6, 15.3, 18., 20.7, 23.4, 26.1, 28.85): s.barre((e * X, -65.4, z), (e * X, S0, z), .26 if z > 28 else .14, fin)
        s.boite((e * X, (S0 - 65.4) / 2, 5.6), (.3, 65.4 + S0, Z0 - 5.6), Q, "panneaux")
    for x in (-40.5, -16.2, 8.1, 32.4):
        for k, z in enumerate((9.5, 13., 16.7, 20.3, 24.5)):
            s.boite((x + T / 2, -42.6, z), (T, 2.6, .12), noir, "acier"); s.garde([(x, -43.9, z + .1), (x + T, -43.9, z + .1)], 1., fin, pas=2.7, l=.04, lisses=2, m="acier"); z0 = 6.4 if k == 0 else (9.5, 13., 16.7, 20.3)[k - 1]; a, b = (x + .8, x + T - .8)[::1 - 2 * (k % 2)]; s.poutre((a, -42.6, z0), (b, -42.6, z), 1.1, noir, "acier", h=.12)
    return s


# ---- l'escorteur d'escadre
def navire():                                                        # le Maillé-Brézé au quai de la Fosse : ponts, largeurs, cheminées, mât et tourelles au LiDAR ; l'armement est simplifié
    s = Emb("maille_breze", (-357.4, 158.4, 0), math.radians(43.52), sale=.22); C, K, P, N, L = lin((138, 147, 153)), lin((112, 121, 127)), lin((78, 86, 90)), lin((40, 42, 44)), lin((176, 182, 184)); W = lin((214, 216, 212))
    S = [-69.5, -66, -60, -52, -42, -30, -15, 0, 10, 18, 28, 36, 44, 50, 55, 59, 62, 63.6]; B_ = [3.9, 4.3, 5., 5.4, 5.7, 6.15, 6.35, 6.35, 6.2, 6., 5.6, 5.1, 4.45, 3.7, 2.8, 1.85, .9, .08]; bord = lambda x: np.interp(x, S, B_)
    pont = lambda x: np.interp(x, (-70, 8.99, 9.01, 25, 45, 64), (5.6, 5.85, 8.1, 8.2, 8.6, 9.5)); R, Cc = [], []
    for x, b in zip(S, B_):                                          # coque : flanc, évasement de l'étrave, ligne noire à la flottaison
        k = np.interp(x, (20, 63.6), (1, 0)); z = float(pont(x)); xe = x - np.interp(x, (40, 63.6), (0, 5.2)); lz = [(1, z), (1 - .10 * (1 - k), z * .72 + .9), (.97 - .32 * (1 - k), 3.3), (.95 - .42 * (1 - k), 2.75), (.92 - .5 * (1 - k), -1.)]
        R.append([(x + (xe - x) * (z - q) / (z + 1), b * f, q) for f, q in lz] + [(x + (xe - x) * (z - q) / (z + 1), -b * f, q) for f, q in lz[::-1]])
    R = np.array(R)
    for a, b in ((0, 8), (8, 18)):                                   # le pont se relève au milieu : deux tronçons
        Q = R[a:b + (1 if a == 0 else 0)].copy()
        if a == 0: Q[-1, [0, 9], 2] = 5.85; Q[-1, [1, 8], 2] = 5.1
        else: x9 = R[8].copy(); Q[0] = x9; Q[0, :, 0] = 10
        for j0, j1, c in ((0, 2, C), (2, 3, N), (3, 6, lin((92, 52, 44))), (6, 7, N), (7, 9, C)): s.anneaux(Q[:, j0:j1 + 1], c, "peinture", ferme=False)
        s.anneaux(Q[:, [9, 0]], P, "mat", ferme=False)
    s.faces(R[0], [tuple(range(10))], C); s.mur((10, 6.2), (10, -6.2), 5.8, 8.15, C, "peinture"); boite = lambda x0, x1, y, z0, z1, c=C, ev=(1, 1), dy=0.: (s.boite(((x0 + x1) / 2, dy, z0), (x1 - x0, 2 * y, z1 - z0), c, evase=ev, dessous=False), s.boite(((x0 + x1) / 2, dy, z1), (x1 - x0 + .16, 2 * y + .16, .06), P, "mat", evase=ev))
    boite(-48, -34, 4.9, 5.5, 9.05); boite(-34, 10, 3.9, 5.6, 7.9); boite(-22, -12.5, 2.5, 7.9, 10.2); boite(-3, 9.5, 3.1, 7.9, 10.4); boite(9.2, 26, 5., 8., 11.1); boite(9., 26.3, 4.3, 11.1, 14.8); boite(20, 26.4, 3.5, 14.8, 15.85); boite(26, 36, 3.9, 8.1, 10.5); boite(4, 13, 2.1, 10.4, 15.9)
    for z, y in ((9.4, 5.05), (12.9, 4.35)):                          # hublots et sabords de la passerelle
        for x in np.arange(11, 25.5, 1.8): [s.boite((x, e * y, z), (.45, .06, .45), N, "verre") for e in (-1, 1)]
    for y in np.arange(-3.4, 3.5, 1.13): s.boite((26.36, y, 13.2), (.06, .85, .75), lin((34, 44, 50)), "verre")
    for x in np.arange(18, 26, 1.13): [s.boite((x, e * 4.36, 13.2), (.85, .06, .75), lin((34, 44, 50)), "verre") for e in (-1, 1)]
    for x, h in ((-17., 16.6), (-7., 17.4)):                          # deux cheminées et leur chapeau
        s.dans((x, 0, 0)); s.tour([(2.05, 7.9), (1.95, 12), (1.8, h - 1.4), (1.72, h - 1.3)], 16, C, ex=1.25); s.tour([(1.76, h - 1.3), (1.72, h - .5), (1.1, h), (0, h - .1)], 16, N, ex=1.25); s.tour([(1.98, 13), (2.08, 13), (2.08, 13.2), (1.98, 13.2)], 16, K, ex=1.25, rond=False); [s.tuyau([(1.9 * e, 1.1, 9), (1.75 * e, 1.1, h + .4)], .13, K, n=5) for e in (-1, 1)]; s.fin()
    def tourelle(x, z, sens, r=1.75):                                 # canon de 100 mm sous coupole
        s.dans((x, 0, z), 0 if sens > 0 else math.pi); s.tour([(r + .35, -.5), (r + .35, 0), (r, .05), (r, .8), (r * .93, 1.5), (r * .62, 2.15), (0, 2.4)], 14, L); s.poutre((1.2, 0, 1.4), (6.6, 0, 2.5), .2, K, cotes=6, bouts=True); s.poutre((1.2, 0, 1.4), (2.8, 0, 1.73), .42, K, cotes=6, bouts=True); s.fin()
    tourelle(38.4, 9., 1); tourelle(-30.2, 10.4, -1); s.dans((-30.2, 0, 7.9)); s.tour([(2.2, 0), (2.2, 2.)], 14, C); s.fin(); s.dans((38.4, 0, 8)); s.tour([(2.15, 0), (2.15, .6)], 14, C); s.fin()
    s.boite((30, 0, 10.5), (2.6, 2.4, 1.), K); s.boite((30.2, 0, 11.4), (2., 2.6, 1.3), L, evase=(.8, .9)); [s.poutre((30.6, y, 11.9), (32.2, y, 12.5), .32, K, cotes=6, bouts=True) for y in (-.9, -.3, .3, .9)]      # lance-roquettes
    # mât tripode en treillis, plates-formes, radars
    sec = lambda t: [(8.3 + e * (1.5 - .75 * t), f * (1.4 - .75 * t), 15.9 + 10.4 * t) for e, f in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; s.treillis(0, 0, sec, 6, .17, C)
    for z, a in ((20.2, 1.8), (22.7, 1.6), (24.2, 2.4), (26.3, 1.1)): s.boite((8.6 if z < 26 else 8.1, 0, z), (2 * a, 1.6 * a, .12), K); s.garde([(8.6 - a, -.8 * a, z + .1), (8.6 + a, -.8 * a, z + .1), (8.6 + a, .8 * a, z + .1), (8.6 - a, .8 * a, z + .1)], .9, K, pas=1.5, l=.04, m="acier")
    for y in (-3.2, 3.2): s.poutre((8.2, 0, 23.6), (8.2, y, 24.), .12, K); s.barre((8.2, y, 23.9), (8.2, y, 25.6), .06, K)
    s.tuyau([(4.9, 0, 24.2), (4.9, 0, 30), (4.9, 0, 34.6)], (.34, .26, .1), C, n=8); s.barre((6.9, 0, 24.3), (4.95, 0, 28.8), .14, C); s.boite((5.2, 0, 24.1), (4.4, 1.6, .14), K); s.dans((4.9, 0, 33.)); s.tour([(.3, 0), (.62, .15), (.62, .85), (.3, 1.)], 10, L); s.fin(); [s.barre((4.9, -a, z), (4.9, a, z), .09, K) for z, a in ((27.5, 1.6), (30.2, 1.3), (32., .9))]; s.dans((8.4, 0, 27.), .6); s.anneaux([[(x * .1 + .5 * (y / 2.6) ** 2, y, z) for x in (0,) for z in (-.7, .7)] for y in np.linspace(-2.6, 2.6, 9)], K, "acier", ferme=False); s.fin()
    s.dans((12, 0, 22.2), -.3); s.anneaux([[(.9 * (y / 2.2) ** 2, y, z) for z in (-1., 1.)] for y in np.linspace(-2.2, 2.2, 9)], K, "acier", ferme=False); s.poutre((0, 0, -1.6), (0, 0, 0), .3, K); s.fin()
    s.dans((18, 0, 15.8)); s.tour([(1.2, 0), (1.1, 1.), (1.6, 1.4), (1.75, 2.3), (1.4, 3.3), (0, 3.9)], 14, L); s.fin()                                                 # télépointeur
    for x, y, z, r in ((14, 2.6, 15, .7), (14, -2.6, 15, .7), (-15.4, 0, 10.2, 1.2)): s.dans((x, y, z)); s.tour([(r * .7, 0), (r * .7, .8), (r, 1.1), (r * .8, 1.9), (0, 2.2)], 10, L); s.fin()
    # malafon et sonar remorqué à la poupe, affûts, embarcations, radeaux
    s.boite((-41, 0, 9.1), (5.6, 1.5, .7), K); s.poutre((-44, 0, 10.2), (-38, 0, 10.7), .65, W, cotes=8, bouts=True); s.poutre((-41.6, -1.6, 10.4), (-41.6, 1.6, 10.4), .7, W, h=.1); s.boite((-61.5, 0, 5.6), (6.5, 3.4, 2.2), K, evase=(.8, .8)); s.poutre((-66.8, 1.3, 5.6), (-61, 1.3, 9.9), .3, K); s.poutre((-66.8, -1.3, 5.6), (-61, -1.3, 9.9), .3, K); s.poutre((-66.6, -1.3, 7.4), (-66.6, 1.3, 7.4), .35, K); s.dans((-61.2, 0, 9.6)); s.tour([(0, -.9), (.8, -.5), (.95, 0), (.7, .6), (0, .9)], 10, L); s.fin(); s.boite((-68.3, 0, 7.4), (1.8, 4.6, .3), L); s.boite((-53, 0, 5.6), (2.4, 2.6, 2.), C)
    for e in (-1, 1):
        for x in (-9.5, -7.7, -5.9, 3.2, 5.0): s.dans((x, e * 4.9, 6.75), 0, math.pi / 2); s.tour([(0, -.75), (.42, -.7), (.46, 0), (.42, .7), (0, .75)], 8, W, "mat"); s.fin(); s.boite((x, e * 4.9, 5.8), (.9, .7, .55), K)
        s.dans((-1.2, e * 5., 8.1)); s.anneaux([[(x, y * b_, z) for y, z in ((-1, .55), (-.7, -.25), (0, -.5), (.7, -.25), (1, .55))] for x, b_ in ((-3.2, .5), (-2, .95), (0, 1.05), (2, .85), (3.4, .05))], lin((196, 196, 188)), ferme=False); s.anneaux([[(x, -b_, .56), (x, b_, .56)] for x, b_ in ((-3.2, .5), (-2, .95), (0, 1.05), (2, .85), (3.4, .05))], lin((92, 100, 98)), "mat", ferme=False); s.fin(); [s.tuyau([(x, e * 4.1, 5.9), (x, e * 4.3, 8.9), (x, e * 5.1, 9.5)], .09, C, n=4) for x in (-3.6, 1.2)]
        X = [x for x in S if x <= 8] + [8.9]; s.garde([(x, e * (bord(x) - .12), pont(x)) for x in X], 1., L, pas=2.4, l=.035, m="acier"); X = [10.2] + [x for x in S if 11 < x < 63]; s.garde([(x, e * (bord(x) - .12), pont(x)) for x in X], 1., L, pas=2.4, l=.035, m="acier")
        s.tuyau([(60.6, e * 1.3, 7.6), (60.2, e * 1.45, 6.6)], .22, N, n=5)
    s.garde([(-48, -4.8, 9.1), (-48, 4.8, 9.1)], 1., L, pas=2.4, l=.035, m="acier"); [s.garde([(-48, e * 4.8, 9.1), (-34, e * 4.8, 9.1)], 1., L, pas=2.4, l=.035, m="acier") for e in (-1, 1)]; s.garde([(26.2, -4.2, 14.85), (9, -4.2, 14.85), (9, 4.2, 14.85), (26.2, 4.2, 14.85)], 1., L, pas=2.4, l=.035, m="acier")
    for x in (52, 47): [s.boite((x, e * 1.1, float(pont(x))), (1., .7, .6), K) for e in (-1, 1)]
    for a, b in (((63, 0, 9.6), (5, 0, 33.8)), ((5, 0, 33.8), (-60, 0, 10.4)), ((62.8, .3, 9.2), (83, 14, 6.9)), ((55, 2.7, 8.8), (69, 10.5, 6.9)), ((-68.5, 3.6, 5.7), (-83, 13, 6.8)), ((-52, 5.3, 5.9), (-41, 16.5, 6.9))): m = [np.array(a) + (np.array(b) - a) * t - [0, 0, 1.2 * math.sin(math.pi * t) * (abs(b[1]) > 1)] for t in np.linspace(0, 1, 6)]; s.tuyau(m, .05, lin((96, 140, 138)) if abs(b[1]) > 1 else N, "acier", n=3)      # drisse et amarres
    s.poutre((36.4, 4.9, 8.5), (36.4, 15.4, 7.6), 1.3, K, "acier", h=.18); [s.garde([(36.4 + e * .62, 4.9, 8.6), (36.4 + e * .62, 15.4, 7.7)], 1., L, pas=2., l=.04, m="acier") for e in (-1, 1)]; return s


# ---- l'éclairage public
MODELES = {"lanterne": 4., "crosse": 7.5, "grand": 10., "double": 10., "quadruple": 14.}


def mat(nom):                                                        # un mât par famille ; gris clair là où la couleur du mât s'applique (couleur par copie)
    s = Emb("eclairage_" + nom, (0, 0, 0), 0., sale=0); h = MODELES[nom]; c, t = np.ones(3) * .9, np.ones(3) * .55; vis = np.array([1.6, 1.55, 1.4])
    if nom == "lanterne": s.tour([(.10, -.3), (.095, .8), (.055, .9), (.045, 3.9)], 5, c, "acier"); s.tour([(.07, 3.8), (.24, 3.9), (.26, 3.95), (.05, 4.05)], 7, t, "acier", rond=False); s.faces([(.21 * math.cos(a), .21 * math.sin(a), 3.88) for a in np.linspace(0, 6.283, 7)[:-1]], [tuple(range(6))[::-1]], vis, "acier"); return s
    r = {"crosse": .09, "grand": .11, "double": .11, "quadruple": .15}[nom]; s.tour([(r, -.3), (r * .95, 1.), (r * .8, 1.1), (r * .45, h)], 6, c, "acier"); br = {"crosse": (0,), "grand": (0,), "double": (0, math.pi), "quadruple": tuple(k * math.pi / 2 for k in range(4))}[nom]
    for a in br: s.dans((0, 0, h - .15), a); L = 1.1 if nom != "quadruple" else .8; s.barre((0, 0, -.1), (L, 0, .1), .055, c, "acier"); s.boite((L + .3, 0, .05), (.72, .3, .1), t, "acier", evase=(.85, .8)); s.dalle(L, L + .6, -.11, .11, .045, vis, "acier"); s.fin()
    return s


def copies(f, L, objets):                                            # remplace chaque mât modèle par ses copies : place, orientation, hauteur et couleur, par carrés de 500 m pour que la page n'affiche que les plus proches
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); C = bytearray(b[28 + n:]); ex = "EXT_mesh_gpu_instancing"; racine = J["scenes"][0]["nodes"]
    def acc(a, ty): d = a.tobytes(); J["bufferViews"].append({"buffer": 0, "byteOffset": len(C), "byteLength": len(d)}); C.extend(d); J["accessors"].append({"bufferView": len(J["bufferViews"]) - 1, "componentType": 5126, "count": len(a), "type": ty}); return len(J["accessors"]) - 1
    for nom in objets:
        i = next(k for k, x in enumerate(J["nodes"]) if x["name"] == "eclairage_" + nom); x = J["nodes"][i]; c, e = np.array(x.pop("translation")), x.pop("scale")[0]; x.pop("rotation", None); racine.remove(i)
        for z in sorted({(int(l["x"] // 500), int(l["y"] // 500)) for l in L}):
            K = [l for l in L if l["modele"] == nom and (int(l["x"] // 500), int(l["y"] // 500)) == z]
            if not K: continue
            T, R, S, Q = [], [], [], []
            for l in K:
                a = math.radians(l["az"]); k = l["h"] / MODELES[nom]; g = min(max(k, .8), 1.2); w = np.array([g, k, g]) * c; T.append((l["x"] + w[0] * math.cos(a) + w[2] * math.sin(a), l["z"] + w[1], -l["y"] - w[0] * math.sin(a) + w[2] * math.cos(a))); R.append((0, math.sin(a / 2), 0, math.cos(a / 2))); S.append((g * e, k * e, g * e)); Q.append(lin(l["teinte"]))
            at = {k: acc(np.array(v, "<f4"), t) for k, v, t in (("TRANSLATION", T, "VEC3"), ("ROTATION", R, "VEC4"), ("SCALE", S, "VEC3"), ("_COLOR_0", Q, "VEC3"))}; J["nodes"].append({"name": f"eclairage_{nom}_{z[0]}_{z[1]}", "mesh": x["mesh"], "extensions": {ex: {"attributes": at}}}); racine.append(len(J["nodes"]) - 1)
        x.pop("mesh")
    vivants = [k for k, x in enumerate(J["nodes"]) if k in racine]; J["nodes"] = [J["nodes"][k] for k in vivants]; J["scenes"][0]["nodes"] = list(range(len(vivants)))
    J["extensionsUsed"] = sorted({*J["extensionsUsed"], ex}); J["extensionsRequired"] = sorted({*J["extensionsRequired"], ex}); J["buffers"] = [{"byteLength": len(C)}]; t = json.dumps(J, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(C)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(C), b"BIN\0") + C)


def famille(l):                                                      # modèle et couleur d'un mât de l'inventaire ; sans couleur connue, acier galvanisé
    n, h = l["tetes"], l["h"]; l["modele"] = "quadruple" if n > 2 else "double" if n == 2 and h > 5.5 else "lanterne" if h <= 5.5 else "crosse" if h < 9 else "grand"; c = " ".join((l["couleur"] or "").split()); l["teinte"] = (74, 54, 46) if "BRUN" in c or "MARRON" in c else (46, 70, 60) if "VERT" in c else (40, 42, 44) if "NOIR" in c else (210, 212, 210) if "BLANC" in c else (150, 153, 154); return l


FAIRE = dict(titan=titan, anneaux=anneaux, palais=palais, navire=navire)
FICHE = {"grue_titan_grise": dict(source="LiDAR HD et photos de rue", masque=[]), "anneaux_buren": dict(source="LiDAR HD ; le 18e, au sud, sur la photo aérienne", masque=[]), "palais_de_justice": dict(source="LiDAR HD, photo aérienne et photos de rue", masque=["BATIMENT0000000302923057", "BATIMENT0000000302923058"]), "maille_breze": dict(source="LiDAR HD et photo aérienne", masque=[])}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); mats = matieres(); N = {}; L = []
    for k, f in FAIRE.items():
        if not voulu or k in voulu: s = f(); N[s.nom] = (s.pose(mats), s)
    if not voulu or "eclairage" in voulu:
        L = [famille(l) for l in json.load(open(D + "luminaires.json"))]; M = [m for m in MODELES if any(l["modele"] == m for l in L)]
        for m in M: s = mat(m); N[s.nom] = (s.pose(mats), s)
    f = D + "emblemes_ile.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/ile_essai.glb"
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="JPEG", export_jpeg_quality=82, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f)
    if L: copies(f, L, M)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=s.o[0], y=s.o[1], azimut=round(math.degrees(s.az), 2), triangles=t, **FICHE[k]) for k, (t, s) in N.items() if k in FICHE], "eclairage": {"source": "Nantes Métropole, luminaires de l'éclairage public (Licence Ouverte)", "mats": len(L), "modeles": {m: dict(triangles=N["eclairage_" + m][0], nombre=sum(l["modele"] == m for l in L)) for m in M}}}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_ile.json", "w"), ensure_ascii=False, indent=1)
    print("TRIANGLES", {k: v[0] for k, v in N.items()}, "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
