"""La mezzanine de la gare de Nantes (Rudy Ricciotti, 2020) et le palais Dobrée, modelés d'après le LiDAR (cotes), la photo aérienne et les photos de rue (forme, baies, teintes) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_gare.py -- [gare|dobree...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_gare.glb, repère « île », Y vers le haut, et emblemes_gare.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py, blender_centre.py, blender_reze.py et blender_anneau.py : chaque bâtiment a son repère (u, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
Gare : u va du parvis sud au parvis nord, v > 0 est l'ouest. Le volume vitré est à 11 m au-dessus des voies ; il ne touche le sol que par ses piles, ses quatre escaliers et les deux halls. Le vitrage est transparent (matière « vitrage ») : on voit les poteaux-arbres à l'intérieur.
Dobrée : u vers l'est, v vers le nord.
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/gare_essai.glb ; « tout » fait les deux au même endroit. GARE_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, tempfile, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_anneau as A
Z, C, G = A.Z, A.C, A.G; B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, decale, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.decale, G.COPIES, G.MODELES
FEN, OPAQUES, modele, massif = C.FEN, C.OPAQUES, C.modele, G.massif
G.MATS.update(tuile=(.9, 0), ventelle=(.9, 0), vitrage=(.3, 0), garde_resille=(.9, 0)); G.PERIODE.update(tuile=3.2, ventelle=1.2, moellon=3.6)
BLANC, BET, BET_S, BET_G, TOIT = lin((226, 224, 216)), lin((196, 193, 184)), lin((158, 155, 148)), lin((128, 126, 120)), lin((214, 213, 208)); VITRE, SOMBRE, NOIR, VERT = lin((112, 146, 156)), lin((58, 68, 74)), lin((38, 40, 42)), lin((44, 64, 66)); LAMES, RES, BRIQUE, ROSE = lin((112, 100, 86)), lin((206, 201, 188)), lin((146, 146, 136)), lin((176, 34, 92))
SCH, GRA, GRA_S, TUI, TUI_C, BOIS, ZINC, CUIV = lin((168, 140, 115)), lin((192, 180, 160)), lin((160, 150, 134)), lin((152, 104, 88)), lin((178, 130, 104)), lin((112, 54, 40)), lin((112, 120, 120)), lin((120, 148, 134)); VIT = lin((52, 60, 66))


# ---- textures : résille de béton, schiste en assises minces, tuiles plates, lames des escaliers
def images(base=G.images):
    o = base(); g = np.random.default_rng(31); R = tempfile.mkdtemp()
    def garde(nom, c, q=78, ext="jpg"): H, W = c.shape[:2]; a = np.ones((H, W, 4), "f4"); a[..., :c.shape[2]] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + nom, W, H, alpha=c.shape[2] == 4); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG" if ext == "jpg" else "PNG"; f = f"{R}/{nom}.{ext}"; im.save(filepath=f, quality=q); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_" + nom; o[nom] = im
    N = 512; y, x = (np.mgrid[0:N, 0:N] + .5) / N; n = 7; P = np.array([((i + g.uniform(.12, .88)) / n, (j + g.uniform(.12, .88)) / n) for i in range(n) for j in range(n)])      # cellules irrégulières de 70 cm, comme un filet
    d = np.sort(np.stack([np.hypot((x - a + .5) % 1 - .5, (y - b + .5) % 1 - .5) for a, b in P]), 0); c = np.ones((N, N, 4)) * np.array([.9, .9, .9, 1]); c[d[1] - d[0] > .034, 3] = 0; garde("garde_resille", c, ext="png")
    c = np.ones((N, N, 3)); y1 = 0                                   # schiste : assises de 7 à 17 cm, brun, ocre et gris bleu mêlés, joints clairs
    while y1 < N:
        y0, y1 = y1, min(N, y1 + int(g.uniform(10, 24))); y1 = N if N - y1 < 9 else y1; x0 = int(g.uniform(0, N)); fin = x0 + N
        while x0 < fin:
            l = int(g.uniform(28, 96)); l = fin - x0 if fin - x0 - l < 24 else l; w = np.arange(x0, x0 + l) % N; t = g.random(); ton = np.array([.66, .70, .76]) if t < .16 else np.array([1.04, .91, .78]) if t < .5 else np.array([.92, .88, .84]); c[y0:y1, w] = ton * g.uniform(.78, 1.08); c[y0:y1, w[:2]] = np.array([.98, .96, .92]) * .92; x0 += l
        c[y0:y0 + 2] = np.array([.98, .96, .92]) * .9
    garde("moellon", c * (.94 + .12 * g.random((N, N, 1)) - .06), 76)
    N = 256; c = np.ones((N, N, 3)); n = 20                          # tuiles plates : 16 cm de pureau, 20 cm de large
    for r in range(n):
        y0, y1 = r * N // n, (r + 1) * N // n
        for k in range(16): w = (np.arange(k * 16, k * 16 + 16) + (r % 2) * 8) % N; c[y0:y1, w] = g.normal(.95, .06) * np.array([1, 1 + g.normal(0, .02), 1 + g.normal(0, .03)]); c[y0:y1, w[:1]] *= .8
        c[y1 - 2:y1] *= .68
    garde("tuile", c, 78); N = 128; t = ((np.arange(N) + .5) / N * 6) % 1; garde("ventelle", np.repeat((np.interp(t, [0, .12, .5, .62, 1], [.35, 1.05, .95, .4, .32])[:, None] * np.ones((1, N)))[..., None], 3, 2), 78); return o


G.images = images


def matieres():                                                      # celles de blender_eglises.py ; le vitrage laisse voir l'intérieur
    m = G.matieres(); q = m["vitrage"]; next(n for n in q.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = .44
    try: q.surface_render_method = "BLENDED"
    except AttributeError: q.blend_method = "BLEND"
    return m


# ---- outils
class Bat(C.Bat):
    def plan(s, V, n, col, m="orne"):                                # polygone plan tourné vers la direction n
        P = np.array(V, float); k = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)); s.pan(V if k @ np.array(n, float) > 0 else V[::-1], col, m)

    def paroi(s, u, v, vers, L, z0, z1, J=(), col=SCH, m="moellon"): s.face(u, v, vers); s.mur(rect(-L, L, z0, z1), J, col, m)      # mur vu de face, laissé ouvert : à refermer par fin()

    def elague(s): s.M = ["garde_" + m if m == "vitrage" else m for m in s.M]; super().elague(); s.M = ["vitrage" if m == "garde_vitrage" else m for m in s.M]; return s      # le verre transparent ne cache rien


C.TRAITS.update(N="0,0 0,6 4,0 4,6", D="0,0 0,6 2.6,6 4,4.6 4,1.4 2.6,0 0,0")


def lettres(s, mot, x0, z, h, y, col=BLANC, e=.09):                  # enseigne en relief, lettres-bâtons ; x0 : la gauche
    p = h * .92
    for k, c in enumerate(mot):
        for t in C.TRAITS[c].split("|") if c != " " else (): P = [tuple(map(float, q.split(","))) for q in t.split()]; P = [(x0 + k * p + a / 4 * h * .62, y, z + b / 6 * h) for a, b in P]; [s.barre(a, b, e, col, "peint") for a, b in zip(P, P[1:])]


# ---- la gare : origine au milieu de la mezzanine
SOL_G = G.sol((-90, -80, -55, -44, -24, 0, 43, 48, 74, 90), (-22, 0, 22), ((7.9, 8, 8.1, 7.7, 8.1, 8.1, 8.1, 8.6, 8.6, 8.3), (7.8, 8, 8.1, 7.7, 8.1, 8.1, 8.1, 8.6, 8.6, 8.3), (7.8, 8, 8.1, 7.8, 8.1, 8.1, 8.1, 8.6, 8.4, 8.1)))
LU, LV, ZP, ZL, ZS, ZV, ZR = 80., 12.5, 19.35, 18.45, 17.5, 25.35, 25.3     # demi-longueur, demi-largeur ; plancher, bas de rive, sous-face, haut du verre, résille
FEN.update(ga_bande=dict(a=.68, h=2.1, p=.3, ch=0, b=1, tr=(.28,), cadre=BLANC, vit=VIT, app=0, cc=BET), ga_jour=dict(a=.68, h=.62, p=.2, ch=0, b=1, tr=(), cadre=BET_S, vit=VIT, app=0, cc=BET), ga_rez=dict(a=1.42, h=3.2, p=.4, ch=0, b=2, tr=(.76,), cadre=NOIR, vit=VIT, app=0, cc=BET_G))
MODELES.update({k: C.fenetre for k in FEN if k[:3] == "ga_"}); OPAQUES.update({k: 1 for k in FEN if k[:3] == "ga_"})


@modele(False)
def ga_montant(_): s = Bat("ga_montant"); s.boite((0, 0, 0), (.08, .18, 1.), VERT, "peint", dessous=False); return s      # montant de vitrage, 1 m de haut à l'échelle


@modele(False)
def ga_arbre(_):                                                     # poteau-arbre : fût, sept charpentières, chacune fourchue ; du plancher au plafond
    s = Bat("ga_arbre"); g = np.random.default_rng(4); h = ZV - .1 - ZP; s.anneaux([[(r * cos(a), r * sin(a), z) for a in np.arange(8) * pi / 4] for r, z in ((.62, 0), (.42, .5), (.38, 1.6), (.5, 2.3))], BLANC, "peint")
    for k in range(7):
        a = 2 * pi * k / 7 + g.uniform(-.2, .2); p = np.array([.3 * cos(a), .3 * sin(a), 2.]); r = g.uniform(1.7, 2.3); q = np.array([r * cos(a), r * sin(a), g.uniform(3.7, 4.3)]); s.barre(p, q, .32, BLANC, "peint")
        for e in (-.42, 0., .42): t = np.array([(r + g.uniform(1.6, 2.4)) * cos(a + e), (r + g.uniform(1.6, 2.4)) * sin(a + e), h]); s.barre(q, t, .17, BLANC, "peint"); w = (q + t) / 2; s.barre(w, np.array([(r + .9) * cos(a + e * 2.1), (r + .9) * sin(a + e * 2.1), h]), .1, BLANC, "peint")
    s.barre((0, 0, 2.2), (.2, 0, h), .3, BLANC, "peint"); return s


def g_toit(s):                                                       # croupe à faîte plat, relevée au LiDAR à 5 cm près ; bandeau de rive, plafond, lanterneaux, résille
    for e in (1, -1):
        s.plan([(-80, e * 12.35, 26.22), (80, e * 12.35, 26.22), (80, e * 11.25, 26.39), (71.3, e * 3.1, 27.56), (-71.3, e * 3.1, 27.56), (-80, e * 11.25, 26.39)], (0, 0, 1), TOIT, "zinc"); s.plan([(-71.3, e * 3.1, 27.56), (71.3, e * 3.1, 27.56), (70, e * 2.65, 27.74), (-70, e * 2.65, 27.74)], (0, 0, 1), TOIT, "zinc"); s.plan([(-70, e * 2.65, 27.74), (70, e * 2.65, 27.74), (67, 0, 28.15), (-67, 0, 28.15)], (0, 0, 1), TOIT, "zinc")
        s.plan([(e * 80, -11.25, 26.39), (e * 80, 11.25, 26.39), (e * 71.3, 3.1, 27.56), (e * 71.3, -3.1, 27.56)], (0, 0, 1), TOIT, "zinc"); s.plan([(e * 71.3, -3.1, 27.56), (e * 71.3, 3.1, 27.56), (e * 70, 2.65, 27.74), (e * 67, 0, 28.15), (e * 70, -2.65, 27.74)], (0, 0, 1), TOIT, "zinc")
    s.etages([(ZV, rect(-80.1, 80.1, -12.55, 12.55)), (26.24, rect(-80.1, 80.1, -12.55, 12.55)), (26.24, rect(-79.9, 79.9, -12.3, 12.3))], BLANC, "peint"); s.plan([(-80, -12.5, ZV), (80, -12.5, ZV), (80, 12.5, ZV), (-80, 12.5, ZV)], (0, 0, -1), BET, "beton")
    for u in (-64.8, -57.2, -49.6, -42., -38.2, -27., -19., -11.5, -4., 3.5, 11.2, 19., 26.5, 34.2, 41.8, 49.4, 56.8): s.boite((u, -.8, 27.9), (2.7, 1.05, .44), BET, "peint", dessous=False)
    for u, v, a, b, h in ((57.2, -5., 1.6, 1.5, 28.55), (66.8, -5., 1.8, 1.4, 28.3)): s.boite((u, v, 27.), (a, b, h - 27.), BET_S, "zinc", dessous=False)
    for e in (1, -1):
        n = 32; [s.faces([(-80, e * 12.55, z), (80, e * 12.55, z), (80, e * 17.45, z), (-80, e * 17.45, z)], [(0, 1, 2, 3)[::e * k]], RES * c, "garde_resille", True, [(0, 0), (n, 0), (n, 1), (0, 1)]) for k, z, c in ((1, ZR, 1.), (-1, ZR - .1, .85))]
        for u in np.linspace(-79.9, 79.9, 24): s.barre((u, e * 12.5, ZR - .12), (u, e * 17.3, ZR - .08), .12, RES, "peint")


def g_boite(s):                                                      # plancher de béton, sous-face en glacis, paroi de verre et ses montants, poteaux-arbres
    P = rect(-LU, LU, -LV, LV); Q = rect(-LU + 5, LU - 5, -LV + 1.9, LV - 1.9); s.etages([(ZS, Q), (ZL, P), (ZP, P)], BET, "beton"); s.plan([(*p, ZS) for p in Q], (0, 0, -1), BET_S, "beton"); s.plan([(*p, ZP) for p in P], (0, 0, 1), BET, "peint")
    for vers, u, v, L, n in (("n", 0, LV, LU, 90), ("s", 0, -LV, LU, 90), ("e", LU, 0, LV, 14), ("o", -LU, 0, LV, 14)):
        s.face(u, v, vers); s.mur(rect(-L, L, ZP, ZV), (), VITRE, "vitrage", .12); [s.boite((0, .06, z), (2 * L, .16, .12), VERT, "peint") for z in (ZP, ZV - .12)]; [s.copie("ga_montant", (x, .06, ZP), 0, (1, 1, ZV - ZP)) for x in np.linspace(-L, L, n + 1)[:-1]]
        if vers in "eo": lettres(s, "GARE DE NANTES", -5.6, ZL + .12, .72, -.12); s.boite((6.6, -.1, ZL + .1), (1.5, .16, .8), ROSE, "peint")
        s.fin()
    for u in np.linspace(-70.5, 70.5, 9):
        for v in (6.6, -6.6): s.copie("ga_arbre", (u, v, ZP), u * 1.7 + v)


def g_piles(s):                                                      # sous le plancher, sur les quais : lames blanches évasées en tête
    for u in (-37.5, -20., -6.8, 9.3, 29.3):
        for v in (8.8, -8.8): z = s.sol(u, v) - .4; K = lambda k: [(u + .62 * k * (abs(cos(a)) ** .6) * np.sign(cos(a)), v + 1.25 * k * (abs(sin(a)) ** .6) * np.sign(sin(a))) for a in np.arange(10) * pi / 5 + .1]; s.anneaux([[(*p, h) for p in K(k)] for h, k in ((z, 1.), (14.6, 1.), (16.2, 1.12), (17.1, 1.4), (ZS, 1.75))], BLANC, "beton")


def g_escaliers(s):                                                  # quatre escaliers couverts vers les quais, à l'est ; toit au LiDAR, 2,75 m au-dessus des marches
    long = [(-12.55, 22.55), (-17.5, 22.05), (-30.2, 14.55), (-39.8, 15.1), (-43.5, 12.72), (-45.4, 12.95)]; court = [(-12.55, 22.55), (-17.5, 22.05), (-34., 12.68), (-38.6, 13.2)]
    for u0, u1, T, F in ((-24., -18.85, long, (19.3, 19.3, 11.8, 11.8, 9.6, 8.9)), (-10.1, -4.95, long, (19.3, 19.3, 11.8, 11.8, 9.6, 8.9)), (4.75, 11.65, court, (19.3, 19.3, 9.6, 8.95)), (24.65, 31.7, court, (19.3, 19.3, 9.6, 8.95))):
        for (a, za), (b, zb), fa, fb in zip(T, T[1:], F, F[1:]):
            s.plan([(u0, a, za), (u1, a, za), (u1, b, zb), (u0, b, zb)], (0, 0, 1), TOIT * .92, "zinc"); s.plan([(u0, a, fa - .5), (u1, a, fa - .5), (u1, b, max(fb - .5, 8.9)), (u0, b, max(fb - .5, 8.9))], (0, 0, -1), BET_S, "beton")
            for u, e in ((u0, -1), (u1, 1)): s.plan([(u, a, za), (u, b, zb), (u, b, zb - 1.75), (u, a, za - 1.75)], (e, 0, 0), LAMES, "ventelle"); s.plan([(u, a, fa + .75), (u, b, fb + .75), (u, b, max(fb - .5, 8.85)), (u, a, fa - .5)], (e, 0, 0), BET, "beton"); s.plan([(u - e * .5, a, za - 1.7), (u - e * .5, b, zb - 1.7), (u - e * .5, b, fb + .7), (u - e * .5, a, fa + .7)], (e, 0, 0), NOIR * 1.6, "peint")
            w = .07; [s.barre((u, a, za + .02), (u, b, zb + .02), .14, BET, "peint") for u in (u0, u1)]
        b, zb = T[-1]; s.plan([(u0, b, zb), (u1, b, zb), (u1, b, zb - 1.), (u0, b, zb - 1.)], (0, -1, 0), BET, "peint"); s.plan([(u0 + .1, b + 1., zb - .3), (u1 - .1, b + 1., zb - .3), (u1 - .1, b + 1., 8.8), (u0 + .1, b + 1., 8.8)], (0, -1, 0), NOIR, "peint"); [s.boite((u, b + .15, 8.6), (.2, .2, zb - 8.7), BET, "peint", dessous=False) for u in (u0 + .12, u1 - .12)]
        for v, z in ((-24., 13.),) if len(T) < 5 else ((-23., 13.), (-35., 11.)): s.boite(((u0 + u1) / 2, v, 8.4), (1.4, .5, z - 8.4), BET, "beton", dessous=False)


def g_halls(s):
    # -- hall sud : murs de verre sombre entre les deux halles voûtées, sous la mezzanine
    for u, vers in ((-75., "o"), (-54.3, "e")):
        s.face(u, 0, vers); s.mur(rect(-12., 12., 7.6, ZS + .02), (), SOMBRE, "verre"); X = np.linspace(-12, 12, 14); [s.copie("ga_montant", (x, -.03, 7.9), 0, (1, 1, ZS - 7.9)) for x in X]; [s.boite((0, -.05, z), (24., .14, .12), NOIR, "peint") for z in (10.9, 14.2)]
        if vers == "o": [s.mur(rect(x - 1.7, x + 1.7, 8., 10.9), (), NOIR, "verre", -.03) for x in (-5.5, 3.7)]; [s.boite((x, -.25, 8.), (.95, .2, 3.4), BLANC, "peint", dessous=False) for x in (-7.7, 6.6)]
        s.fin()
    for e, vers in ((1, "n"), (-1, "s")): s.face(-64.65, e * 12., vers); s.mur(rect(-10.35, 10.35, 7.6, ZS + .02), (), SOMBRE, "verre"); [s.copie("ga_montant", (x, -.03, 13.5), 0, (1, 1, ZS - 13.5)) for x in np.linspace(-10.35, 10.35, 12)]; s.fin()
    # -- hall nord, sous la mezzanine et jusqu'à son pignon ouest (le reste est à côté, dans la BD TOPO)
    u0, u1, v0, v1 = 46.9, 74.05, -12.45, 19.2; zt = 18.02; s.plan([(u0, v0, zt), (u1, v0, zt), (u1, v1, zt), (u0, v1, zt)], (0, 0, 1), BET_G, "zinc"); s.plan([(u0, v0, 7.9), (u1, v0, 7.9), (u1, v0, zt), (u0, v0, zt)], (0, -1, 0), BET_S, "beton")
    c, L = (v0 + v1) / 2, (v1 - v0) / 2; s.face(u1, c, "e"); X = [-L + 1.05 + 1.64 * k for k in range(19)]; W = [-L + 1.75 + 3.13 * k for k in range(10)]
    s.mur(rect(-L, L, 8., 12.1), [s.baie("ga_rez", x, 8.55) for x in W], BET_G, "beton"); s.mur(rect(-L, L, 12.1, 13.5), [s.baie("ga_jour", x, 12.8) for x in X], BET_S, "beton"); s.mur(rect(-L, L, 15., zt), [s.baie("ga_bande", x, 15.12) for x in X], BET, "beton"); s.mur(rect(-L, L, 13.5, 15.), (), BET, "tole", -.12); [s.boite((0, -.06, z), (2 * L, .14, .1), BET, "peint") for z in (13.42, 14.98)]; s.boite((0, -.14, 17.42), (2 * L + .3, .32, .62), BLANC, "peint"); s.boite((0, -.1, 12.02), (2 * L, .24, .62), BET_S, "beton"); s.fin()
    c, L = (u0 + u1) / 2, (u1 - u0) / 2; s.face(c, v1, "n"); s.mur(rect(-L, L, 7.9, zt), [s.baie("ga_bande", x, 15.12) for x in np.arange(-5.8, 10., 1.64)] + [s.baie("ga_jour", x, 12.8) for x in np.arange(-5.8, 10., 1.64)] + [s.baie("ga_rez", x, 8.5) for x in (-3.4, -.3)], BRIQUE, "beton"); s.boite((0, -.1, 17.62), (2 * L + .2, .24, .42), BLANC, "peint"); [s.boite((x, -.14, 7.9), (.9, .3, 10.1), BET, "beton", dessous=False) for x in (L - .5,)]; s.fin()
    c, L = (v0 + v1) / 2, (v1 - v0) / 2; s.face(u0, c, "o"); s.mur(rect(-L, L, 7.9, zt), [s.baie("ga_bande", x, 15.12) for x in np.arange(-L + 1.3, L - 1., 1.64)] + [s.baie("ga_rez", x, 8.7) for x in np.arange(-L + 2., L - 1.5, 3.13)], BET_S, "beton"); s.boite((0, -.1, 17.62), (2 * L + .2, .24, .42), BLANC, "peint"); s.fin()


def gare(): s = Bat("gare_mezzanine", 1909.93, 1150.26, 102.6, SOL_G); [f(s) for f in (g_toit, g_boite, g_piles, g_escaliers, g_halls)]; return s


# ---- le palais Dobrée : origine au milieu du grand corps, sous le faîte
SOL_D = G.sol((-40, -8, 16, 24, 32, 40, 48), (-24, -18, -12, -8, 0, 8, 14), ((26.6, 26.4, 26.4, 26.3, 26, 25.9, 25.6), (26.6, 26.4, 26.4, 26.4, 26.4, 26, 25.7), (26.9, 26.9, 26.9, 26.4, 26.4, 26.1, 25.9), (26.9, 26.9, 26.9, 26.9, 26.4, 26.2, 26), (27, 26.9, 26.9, 26.9, 26.9, 26.9, 26.2), (27, 26.9, 26.9, 26.9, 26.9, 26.9, 26.3), (27.1, 27, 26.9, 26.9, 26.9, 27, 26.4)))
_f = dict(p=.3, ch=.24, b=1, tr=(.5,), cadre=NOIR, vit=VIT, app=1, cc=GRA)
FEN.update(db_arc={**_f, **dict(a=.4, h=1.95, c=.4, n=3)}, db_grand={**_f, **dict(a=.5, h=2.7, c=.5, n=3, tr=(.4, .7))}, db_croisee={**_f, **dict(a=.62, h=2.1, b=2)}, db_petit={**_f, **dict(a=.26, h=.7, tr=(), ch=.18)}, db_lancette={**_f, **dict(a=.27, h=1.7, c=.27, n=3, ch=.2)}, db_porche={**_f, **dict(a=1.15, h=3.9, c=1.15, n=5, ch=.4, b=3, tr=(.35, .65))},
           db_portail={**_f, **dict(a=1.35, h=4.35, c=1.35, n=6, p=.7, ch=.6, b=2, tr=(.68,), cadre=BOIS * .6, vit=BOIS * .35, app=0)}, db_arcature={**_f, **dict(a=.4, h=1.25, c=.4, n=3, p=.22, ch=.1, b=0, tr=(), cadre=None, vit=SCH * .4, app=0, cc=GRA_S * .8)})
MODELES.update({k: C.fenetre for k in FEN if k[:3] == "db_"}); OPAQUES.update({k: 1 for k in FEN if k[:3] == "db_"})


@modele(False)
def db_modillon(_): s = Bat("db_modillon"); s.boite((0, -.17, -.42), (.24, .34, .42), GRA_S, "orne", evase=(1.1, 1.)); return s


@modele(False)
def db_epi(_): s = Bat("db_epi"); s.boite((0, 0, 0), (.44, .44, .3), GRA, "orne"); s.tour([(.13, .3), (.12, .6), (.3, .78), (.2, .98), (.27, 1.14), (.1, 1.34), (0, 1.5)], 6, GRA, "orne"); return s


ZE, ZB, Z1, Z2 = 37.6, 29.5, 33.35, 35.95                            # égout ; appuis du rez-de-chaussée, de l'étage, des petits jours du haut
paire = lambda s, n, x, z, e=.62: [s.baie(n, x + k * e, z) for k in (-1, 1)]


def travees(s, X, haut=True):                                        # une travée : croisée en bas, baies cintrées jumelles à l'étage, petits jours sous la corniche ; rend les percements
    o = []
    for x in X: o += [s.baie("db_croisee", x, ZB)] + paire(s, "db_arc", x, Z1) + ([s.baie("db_petit", x + k, Z2) for k in (-.62, 0, .62)] if haut else [])
    return o


def corniche(s, a, b, z=ZE, pas=1.85): s.bandeau(a, b, z + .06, .32, .34, col=GRA); n = max(1, round((b - a) / pas)); [s.copie("db_modillon", (a + (b - a) * (k + .5) / n, 0, z - .22)) for k in range(n)]


def d_mur(s, u, v, vers, L, X=(), haut=True):                        # mur gouttereau : travées en x, bandeaux relevés à 28,8 et 34,1 m, corniche à modillons
    s.face(u, v, vers); zb = 26.; s.mur(rect(-L, L, zb, ZE), travees(s, X, haut), SCH, "moellon"); s.bandeau(-L, L, 28.85, .12, .3, col=GRA_S); s.bandeau(-L, L, 33.02, .08, .18, col=GRA_S); corniche(s, -L, L); s.fin()


def d_pignon(s, u, v, vers, b, zf, X=(), zb=26.):                    # mur-pignon : triplet dans le comble, rampants de granit, crossettes, épi
    s.face(u, v, vers); s.dans((0, 0, 0)); J = travees(s, X, False) + [s.baie("db_lancette", k, 38.7) for k in (-.72, 0, .72)]; A.pignon(s, b, zb, ZE + .55, zf + .62, J, SCH, "moellon", d=.42, croix=0, rive=GRA); s.fin(); s.bandeau(-b, b, 28.85, .12, .3, col=GRA_S); s.bandeau(-b, b, 33.02, .08, .18, col=GRA_S); s.nervure(contour(1.25, 38.5, 40.4, 41., 0, 3), .18, 0, .1, GRA_S)
    s.copie("db_epi", (0, .12, zf + .55), 0, (.9, .9, 1.)); [s.boite((e * (b + .05), .08, ZE - .15), (.62, .6, .95), GRA, "orne") for e in (1, -1)]; s.fin()


def comble(s, axe, c, zf, p, a, b, w, col=TUI, faite=GRA_S):          # deux versants, faîte en c le long de « u » ou « v », de a à b ; w : demi-largeurs
    w = (w, w) if np.isscalar(w) else w; q = (lambda x, y, z: (x, y, z)) if axe == "u" else (lambda x, y, z: (y, x, z))
    for e, l in ((-1, w[0]), (1, w[1])): s.plan([q(a, c + e * l, zf - p * l), q(b, c + e * l, zf - p * l), q(b, c, zf), q(a, c, zf)], (0, 0, 1), col, "tuile")
    s.barre(q(a, c, zf), q(b, c, zf), .2, TUI * .8, "orne")


def souche(s, u, v, a, b, z, zb=40.): s.boite((u, v, zb), (a, b, z - zb - .3), SCH * .9, "moellon", dessous=False); s.boite((u, v, z - .34), (a + .22, b + .22, .34), GRA_S, "orne"); [s.boite((u + k * (a > b), v + k * (a <= b), z), (.3, .3, .38), TUI, "peint", dessous=False) for k in (-.35, .35)]


def d_tour(s):                                                       # la tour carrée : quatre faces, arcature sous l'étage haut en légère saillie, terrasse à 55,2 m derrière un parapet à 56,7 m
    P = rect(-35.9, -29.32, -8.5, -2.02); cu, cv = -32.61, -5.26; Q = decale(P, .24)
    for vers, u, v, L in (("o", -35.9, cv, 3.24), ("e", -29.32, cv, 3.24), ("s", cu, -8.5, 3.29), ("n", cu, -2.02, 3.29)):
        s.face(u, v, vers); J = [s.baie("db_petit", x, 36.8, 0, 1.15, 1.6) for x in (.9, 1.5)] if vers in "os" else []; J += paire(s, "db_grand", 0, 41.5, .72) if vers != "e" else paire(s, "db_arc", 0, 45.3); J += [s.baie("db_croisee", 0, 30.2)] if vers in "osn" else []; J += [s.baie("db_petit", 0, 48.6, 0, 1., 1.3)]
        s.mur(rect(-L, L, 26.2, 52.4), J, SCH, "moellon"); s.bandeau(-L, L, 48.05, .32, .34, col=GRA_S); s.bandeau(-L, L, 28.85, .14, .3, col=GRA_S); s.bandeau(-L, L, 40.7, .1, .22, col=GRA_S); s.fin()
        L += .24; s.dans((0, 0, 0)); s.face(u, v, vers); s.dans((0, -.24, 0)); X = [(-2.5 + k) * 1.06 for k in range(6)]; s.mur(rect(-L, L, 50.55, 56.3), [s.baie("db_arcature", x, 50.95) for x in X], SCH, "moellon"); s.bandeau(-L, L, 52.75, .1, .2, col=GRA_S); [s.boite((x, -.02, 50.2), (.24, .3, .55), GRA_S, "orne", evase=(1.2, 1.)) for x in [(-3 + k) * 1.06 for k in range(7)]]; s.fin(); s.fin(); s.fin()
    s.plan([(*p, 50.55) for p in Q], (0, 0, -1), GRA_S, "orne"); I = decale(Q, -.62); s.etages([(56.28, Q), (56.5, decale(Q, .1)), (56.68, decale(Q, .1)), (56.74, decale(Q, -.05)), (56.72, I), (56.5, I)], CUIV, "cuivre"); s.etages([(56.55, I), (55.0, I)], SCH, "moellon"); [s.plan([(*a, 55.02), (*b, 55.02), (cu, cv, 55.3)], (0, 0, 1), G.PLOMB, "plomb") for a, b in zip(I, np.roll(I, -1, 0))]; s.boite((-30.7, -3.35, 54.9), (2.2, 1.9, 1.95), GRA_S, "orne", dessous=False)      # édicule de l'escalier, au LiDAR


def d_tourelle(s, u, v, r, zt, zp, ze, F):                           # tourelle d'escalier à huit pans et sa flèche de pierre ; F : pans percés
    O = poly(u, v, r / cos(pi / 8), 8, pi / 8); s.etages([(26.2, O), (zt, O)], SCH, "moellon"); [s.larmier(O, z, d, .3, GRA_S, fin=True) for z, d in ((28.85, .12), (zt + .06, .24))]
    for k in F: a = k * pi / 4; s.face(u + r * cos(a), v + r * sin(a), a); [s.baie("db_petit", 0, z, -.02, 1., 1.5) for z in (31., 34.6, zt - 1.9)]; s.fin()
    G.fleche_octogone(s, u, v, zt + .04, zp, r / cos(pi / 8) + .2, GRA_S, "orne", 0); s.copie("db_epi", (u, v, zp - .45), 0, (.62, .62, (ze - zp + .45) / 1.5))


def d_annexes(s):
    # -- bas-côté nord-ouest, entre deux ailes
    s.plan([(-19.2, 3.7, 36.88), (-10.3, 3.7, 36.88), (-10.3, 8.25, 34.1), (-19.2, 8.25, 34.1)], (0, 0, 1), TUI, "tuile"); s.face(-14.75, 7.95, "n"); s.mur(rect(-4.45, 4.45, 26.2, 34.1), [s.baie("db_croisee", x, ZB) for x in (-2.6, 0, 2.6)], SCH, "moellon"); corniche(s, -4.45, 4.45, 34.05); s.fin()
    # -- appentis de l'est, couvert de métal, et sa grande baie sous un gâble de granit
    s.plan([(26.95, -12.2, 34.83), (26.95, 5.1, 34.83), (30.75, 5.1, 33.02), (30.75, -12.2, 33.02)], (0, 0, 1), ZINC, "zinc"); s.face(30.2, -3.55, "e"); y = -2.2; s.mur(rect(-8.65, 8.65, 25.8, 33.1), [s.baie("db_croisee", x, 29.) for x in (-6.6, 1.9, 5.6)] + [[(y + p, z) for p, z in contour(1.5, 28.1, 30.9, 32.2, 0, 2)]], SCH, "moellon"); s.bandeau(-8.65, 8.65, 33.0, .2, .25, col=GRA_S)
    s.dans((y, -.35, 0)); s.mur([(-1.95, 26.), (1.95, 26.), (1.95, 31.9), (0, 33.25), (-1.95, 31.9)], [s.baie("db_porche", 0, 28.1)], GRA, "orne"); [s.faces([(e * 1.95, 0, 26.), (e * 1.95, .4, 26.), (e * 1.95, .4, 31.9), (e * 1.95, 0, 31.9)], [(0, 1, 2, 3)[::e]], GRA, "orne") for e in (1, -1)]; [s.faces([(e * 2.2, -.2, 31.85), (0, -.2, 33.42), (0, .45, 33.42), (e * 2.2, .45, 31.85), (e * 2.2, -.2, 31.6), (0, -.2, 33.15)], [(0, 1, 2, 3)[::-e], (4, 5, 1, 0)[::-e]], GRA, "orne") for e in (1, -1)]; s.fin(); s.fin()
    for v, vers in ((5.1, "n"), (-12.2, "s")): s.face(28.6, v, vers); e = 1 if vers == "s" else -1; s.mur([(-1.65, 26.), (1.65, 26.), (1.65, 33.2 if e > 0 else 34.8), (-1.65, 34.8 if e > 0 else 33.2)], (), SCH, "moellon"); s.fin()
    # -- aile basse du sud-est et son porche sur la rue
    comble(s, "v", 38.7, 33.45, .73, -14.8, -3.4, 3.15, TUI_C); comble(s, "v", 38.7, 33.45, .73, -18.5, -14.8, (3.15, 2.82), TUI_C); comble(s, "u", -19.55, 33.42, .53, 28.7, 41.5, 4.85, TUI_C)
    for u, v, vers, L, X in ((36.05, -9.4, "o", 5.7, (-3.6, 0, 3.6)), (41.5, -9.6, "e", 5.9, (-3.9, -1.2, 3.2)), (35.25, -24.24, "s", 6.37, (-4, 0, 4)), (32.5, -14.95, "n", 3.6, ())):
        s.face(u, v, vers); s.mur(rect(-L, L, 25.2, 31.2), [s.baie("db_arc", x, 27.7, 0, 1.1, .85) for x in X], SCH, "moellon"); corniche(s, -L, L, 31.05); s.fin()
    s.face(38.7, -3.7, "n"); s.mur([(-2.75, 25.4), (2.75, 25.4), (2.75, 31.35), (0, 33.3), (-2.75, 31.35)], [s.baie("db_croisee", 0, 28.6, 0, .9, .8)], SCH, "moellon"); s.fin()
    s.face(41.6, -19.55, "e"); s.mur([(-4.7, 25.2), (4.7, 25.2), (4.7, 31.15), (0, 33.65), (-4.7, 31.15)], [s.baie("db_portail", 0, 25.95)], SCH, "moellon"); s.nervure(arc(1.35, 28.95, 30.3, .78, 6), .3, 0, .2, GRA); [s.boite((e * 2.12, -.12, 28.6), (.75, .45, .35), GRA, "orne") for e in (1, -1)]; [s.boite((e * 1.78, -.08, 25.4), (.42, .3, 1.5), GRA, "orne", dessous=False) for e in (1, -1)]
    for e in (1, -1): s.faces([(e * 4.95, -.3, 31.05), (0, -.3, 33.85), (0, .6, 33.85), (e * 4.95, .6, 31.05), (e * 4.95, -.3, 30.8), (0, -.3, 33.55)], [(0, 1, 2, 3)[::-e], (4, 5, 1, 0)[::-e]], GRA, "orne"); [s.boite((e * x, -.14, 33.4 - .565 * x - .32), (.24, .3, .36), GRA_S, "orne") for x in (1.1, 2.4, 3.7)]
    s.copie("db_epi", (0, .1, 33.7), 0, (.7, .7, .5)); s.fin(); s.face(28.9, -19.6, "o"); s.mur([(-4.65, 25.4), (4.65, 25.4), (4.65, 31.), (0, 33.4), (-4.65, 31.)], paire(s, "db_arc", 0, 28.2), SCH, "moellon"); s.fin(); souche(s, 41.2, -5.8, .8, 1.3, 33.8, 31.)
    # -- liaisons basses, couvertes de métal, à claire-voie de bois
    for u0, u1, v0, v1, z in ((26.95, 36.05, -14.95, -8.8, 31.35), (30.2, 36.05, -6.1, -3.9, 30.5)): s.boite(((u0 + u1) / 2, (v0 + v1) / 2, z - .3), (u1 - u0, v1 - v0, .3), ZINC, "zinc"); s.boite(((u0 + u1) / 2, (v0 + v1) / 2, 25.6), (u1 - u0 - .3, v1 - v0 - .3, z - 25.9), BOIS, "tole", dessous=False)


def dobree():
    s = Bat("palais_dobree", 66., 791., -1.5, SOL_D); d_tour(s); d_annexes(s)
    # -- combles : grand corps, dont la moitié ouest est plus étroite, et trois ailes en travers
    comble(s, "u", .17, 44.06, 1.125, -6.8, 23.2, 5.8); comble(s, "u", -1.11, 44.09, 1.342, -29.4, -6.8, 4.9); comble(s, "v", -22.58, 43.62, 1.71, -1.1, 11., 3.72); comble(s, "v", -6.8, 44.2, 1.72, -8.4, 11., 3.85); comble(s, "v", 23.2, 44.1, 1.72, -13.4, 10., 4.)
    # -- murs gouttereaux
    d_mur(s, 8.15, -5.25, "s", 11.2, (-8.9, -5.3, -1.7, 1.9, 5.5, 9.1)); d_mur(s, 10.5, 5.6, "n", 8.85, (-7., -3.4, .2, 3.8, 7.2)); d_mur(s, -21., -5.55, "s", 8.35, (-5.9, -2.4, 1.1, 4.6)); d_mur(s, -27.7, 3.65, "n", 1.7, (0,)); d_mur(s, -14.75, 3.65, "n", 4.5, ())
    d_mur(s, -25.98, 7.45, "o", 3.77, (0,)); d_mur(s, -19.2, 7.45, "e", 3.77, (1.9,)); d_mur(s, -10.25, 7.45, "o", 3.77, (-1.9,)); d_mur(s, -3.12, 8.05, "e", 3.17, ()); d_mur(s, -3.07, -6.85, "e", 1.62, (0,)); d_mur(s, -10.35, -7., "o", 1.47, ())
    d_mur(s, 19.36, -9.4, "o", 4.12, (-2., 1.7)); d_mur(s, 19.36, 7.9, "o", 2.32, (.1,)); d_mur(s, 26.94, -1.65, "e", 11.87, (-9.6, 9.6))
    s.face(-29.35, -1.1, "o"); s.mur([(-4.75, 26.), (4.45, 26.), (4.45, 38.), (0, 44.35), (-4.75, 38.)], [s.baie("db_lancette", k - 1.6, 38.7) for k in (-.35, .35)] + [s.baie("db_croisee", -3., ZB)], SCH, "moellon"); [s.faces([(e * 4.9, -.2, 37.6), (0, -.2, 44.62), (0, .4, 44.62), (e * 4.9, .4, 37.6), (e * 4.9, -.2, 37.1), (0, -.2, 44.1)], [(0, 1, 2, 3)[::-e], (4, 5, 1, 0)[::-e]], GRA, "orne") for e in (1, -1)]; s.fin()
    # -- pignons
    for u, v, w, b, zf in ((-22.58, 11.2, "n", 3.45, 43.62), (-6.7, 11.2, "n", 3.6, 44.2), (-6.7, -8.45, "s", 3.65, 44.2), (23.15, 10.2, "n", 3.8, 44.1), (23.15, -13.5, "s", 3.8, 44.1)): d_pignon(s, u, v, w, b, zf, (0,))
    # -- tourelles, souches, châssis des combles
    d_tourelle(s, -1.07, 7.95, 2.8, 40.75, 48.6, 50.6, (0, 1, 2)); d_tourelle(s, -11.1, -6., 1.95, 40.95, 46.2, 47.1, (4, 5, 6))
    for q in ((-10., -2.8, 1.1, 1.4, 45.1), (-3.45, -2., .9, 1.6, 45.1), (19.85, -2.3, .85, 1.4, 45.1), (15.6, 1.6, 1.6, .85, 45.1), (19.85, 2., .85, 1.4, 45.), (6.75, 1.95, 1.7, 1., 45.1), (11.1, 1.9, 1.7, .85, 45.1)): souche(s, *q)
    souche(s, -25.55, 9.4, 1.15, 2.7, 42.5, 26.); souche(s, 20.75, 9.3, 1.2, 1.6, 44.2, 38.)
    for u, v in ((2.5, -3.2), (14., -3.2), (-17., -3.6), (3., 3.4)): z = 44.06 - 1.125 * abs(v - .17) if u > -7 else 44.09 - 1.342 * abs(v + 1.11); s.dans((u, v, z), 0 if v < 0 else pi, 0, math.atan(1.125 if u > -7 else 1.342)); s.boite((0, 0, -.05), (.75, .95, .14), NOIR * 1.5, "peint", dessous=False); s.fin()
    return s


# ---- sortie
FAIRE = dict(gare=gare, dobree=dobree); BAT = "BATIMENT0000000"; NOM = " Nom et emprise : BD TOPO."
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources datées, et ce qui est supposé
    "gare_mezzanine": dict(masque=[BAT + "327842440"], source="Position, toit en croupe, lanterneaux, résilles latérales, toits des quatre escaliers, hall nord : LiDAR HD 2024. Façades nord et sud, plancher en saillie, enseigne, montants du vitrage, hall sud, hall nord, piles vues de l'ouest : photos de rue Panoramax de juin et juillet 2025 (Etalab 2.0) ; cotes du plancher et de la sous-face tirées de ces photos, à 30 cm près. Supposé, non mesuré : nombre, place et dessin des poteaux-arbres de l'intérieur ; évasement des piles, leur rang est et la paire la plus au sud ; motif exact de la résille ; parois et marches des escaliers ; façade du hall nord côté voies." + NOM),
    "palais_dobree": dict(masque=[BAT + "302927996"], source="Position, combles, pignons, tour carrée, tourelles et leurs flèches, souches, appentis, aile basse et porche : LiDAR HD 2024. Schiste brun et granit, tuiles, baies jumelles, épis, arcature de la tour, appentis de l'est et portail de la rue : photos de rue Panoramax de juillet 2025 (Etalab 2.0), prises de la rue par-dessus le mur et entre les arbres. Supposé, non mesuré : nombre et place de la plupart des fenêtres, façade sud et rez-de-chaussée, que les photos ne montrent pas ; sculptures, réduites à des silhouettes." + NOM),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; bpy.ops.wm.read_factory_settings(use_empty=True); mats = matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f(); s = s if os.environ.get("GARE_BRUT") else s.elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_gare.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/gare_essai.glb"
    if os.environ.get("GARE_BLEND"):                                 # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["GARE_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_gare.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
