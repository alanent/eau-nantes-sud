"""Une grande halle de commerce de Basse-Goulaine, que la maquette appelle « Pôle Sud » : la halle, le bloc de bureaux gris au nord et son volume rouge, l'auvent de l'est, la halle haute du sud-est.
ATTENTION, identité : ce bâtiment (303769344, usage industriel dans la BD TOPO) n'est sans doute PAS la galerie Pôle Sud. La pharmacie Pôle Sud et l'hypermarché des données de la maquette (points.json) tombent dans BATIMENT0000000302790130, 34 235 m², à 600 m au nord-ouest.
Repère : u vers la rue (est, 18° au nord de l'est), v vers le nord, z l'altitude ; origine au milieu de la halle.
Mesuré au LiDAR HD (pas de 0,5 m) : tous les niveaux de toit, les plis de la toiture, les acrotères, l'auvent, la croupe de la halle sud-est, la terrasse basse et l'avancée du sud, les édicules et lanterneaux. Contour : BD TOPO.
Mesuré sur photo (façades redressées à l'échelle, caméras recalées sur les angles du bâtiment) : baies, portes, bande verte, panneau de bois, poteaux de l'est (02 et 05) ; bandeau de bureaux, vitrines et cage de verre du nord (01 et 06, qui se recoupent à 0,3 m).
Lu à contre-jour ou en enfilade (01, 06), donc approché : la saillie vitrée du nord, le côté ouest du volume rouge et sa face nord (retour rouge, puis mur gris clair à bandeau de fenêtres, montants non dessinés). Son angle nord-est est à 1 m près. Vu de loin (03) : les trois fenêtres du pignon ouest du bloc gris.
Supposé : façade sud et avancée d'entrée (murs nus), façade ouest de la halle, ce qui est sous le volume rouge, teinte des toits. Ni enseigne, ni marque, ni panneau."""
import blender_ville as V
import numpy as np
from math import atan2
rect, lin, dec = V.rect, V.lin, V.G.decale
BLANC, GRIS, GRIS_S, VERT, BOIS, ROUGE = lin((233, 232, 226)), lin((186, 189, 194)), lin((112, 116, 122)), lin((92, 186, 88)), lin((172, 124, 92)), lin((206, 48, 46))
VIT, VIT_C, NOIR, ALU, TOIT, BET, TEAL = lin((58, 74, 88)), lin((104, 126, 140)), lin((40, 43, 48)), lin((222, 224, 224)), lin((166, 168, 166)), lin((170, 168, 160)), lin((74, 122, 130))
Z0, ZA, ZN = 34.5, 43.25, 45.3                                        # pied des murs, acrotère de la halle, acrotère du bloc nord
PLIS = ((-65., 43.07), (-54.5, 42.7), (-44., 43.08), (-33., 42.69), (-22., 43.09), (-11., 42.7), (0., 43.08), (10.4, 42.7), (21.6, 43.09), (32.2, 42.7), (42.6, 43.05))      # toiture en plis : faîtes et noues au LiDAR
# ce qui dépasse du toit de la halle de plus de 0,25 m, au LiDAR : u0, u1, v0, v1, hauteur
LANTERNES = [(5.5, -25, .5), (-37.5, -24.5, .5), (-16.2, -24.5, .45), (26.7, -24.5, .46), (48.5, -24.5, .46), (-37.4, -3, .5), (-16.2, -3, .45), (5.5, -3, .48), (26.7, -3, .5), (48.5, -3, .5), (-37.4, 18.6, .46), (-27., 18.8, .48)]
PETITS = [(-28, -62.5, 2, 3.5, 1.39), (15, -62.5, 2, 2.5, .46), (40.3, -62.5, 2, 2.5, .46), (53.8, -62.5, 2, 2.5, .47), (-41, -59.5, 1.2, 1.5, .56), (-32, -57, 2.2, 2.5, .6), (-22.5, -56.5, 2.5, 2, .46), (.7, -54.5, 2.6, 2.8, .59), (11, -54.5, 2.5, 2.5, .6), (20.5, -54.5, 2.5, 2.5, .59), (34, -54.5, 2.5, 2.8, .6), (44.5, -54.5, 2.5, 2.5, .61), (51, -54, 2.5, 2.5, .61), (-39.8, -51.5, 2.6, 2.5, .6), (-9, -51.5, 2.5, 2.5, .58), (-32, -49, 2.5, 3, 1.35), (-21, -49, 1.2, 3, .43), (7.5, -49, 1.6, 2.5, .46), (16, -49, 1.2, 2.5, .43), (40.5, -49, 2, 2.5, .43), (56, -49, 1.6, 3, .44), (-56.5, -44.5, 4, 2, 1.56), (-45, -43, 2.5, 3, .59), (-54.5, -30, 2, 2.5, .41), (-62, -27, 2, 2.5, .59), (-66, -19, 1.6, 2, .44), (-54, -19, 1.6, 2.5, .43), (-62, -14, 2.5, 3, .61), (-6.5, -14, 2.5, 3, .59), (-54.5, -8, 2, 2.5, .42), (-61, -3, 2.5, 2.5, .63), (-26, -3, 2.5, 2.5, .47), (-6, 0, 1.6, 2, .45), (-56, 7.5, 3, 2.5, .6), (-6, 13, 2, 2.5, .46), (47.5, 18, 2, 1.6, .76), (48.5, 21, 1.6, 2.5, .44), (-63, 29.5, 1.6, 2, .41), (-54, 32.3, 7, 2, .84), (-41.5, 36.5, 2, 1.6, 1.02), (-30.5, 38.5, 1.6, 1.6, .86), (31, 39, 6.5, 1.6, .99), (10, 39.5, 1.6, 1.6, 1.27)]


def rive(s, P, z, bas, col=BLANC, ep=.3): Q = dec(P, -ep); s.etages([(z, P), (z, Q), (bas, Q)], col, "peint")      # dessus et dos de l'acrotère, P dans le sens direct


def ondule(s, P, trous=(), col=None, pas=.075):                         # mur de bardage ondulé, nervures à plat tous les « pas » mètres (la texture « ventelle » en compte six)
    n = len(s.U); s.mur(P, trous, (GRIS if col is None else col) * 1.55, "ventelle"); q = [p for l in (P, *trous) for p in l]; s.U[n:] = [[x / pas / 6, z / pas / 6] for x, z in q]


def baie(s, x0, x1, z0, z1, col=VIT, m="verre", y=.14, jamb=NOIR, sep=(), ls=.07, cs=ALU, dm=.05):      # percement : panneau en retrait, tableaux, montants verticaux ; rend le trou à percer
    P = rect(x0, x1, z0, z1); s.mur(P, (), col, m, y); s.ruban(P + P[:1], 0., P + P[:1], y, jamb, "peint")
    for x in sep: s.mur(rect(x - ls / 2, x + ls / 2, z0, z1), (), cs, "peint", y - dm)
    return P


def nord(s):                                                         # le bloc de bureaux gris : bardage ondulé à plat, bandeau de fenêtres, vitrines, cage de verre
    P = [(-68.2, 42.7), (61, 42.7), (61, 53.5), (51.1, 53.5), (51.1, 65.4), (16.5, 65.4), (16.5, 54.), (-68.2, 54.)]
    s.dalle([(-68., 42.8, 45.17), (60.9, 42.8, 45.17), (60.9, 53.75, 44.76), (-68., 53.75, 44.76)], TOIT, "zinc"); s.dalle([(16.6, 53.75, 44.76), (51., 53.75, 44.76), (51., 65.3, 45.17), (16.6, 65.3, 45.17)], TOIT, "zinc"); rive(s, P, ZN, 44.7, GRIS)
    s.paroi(0, 42.7, "s", 61., 42.5, ZN, col=BLANC, m="peint"); s.fin(); s.face(-64.6, 42.7, "s"); s.mur(rect(-3.6, 3.6, 42.5, ZN), (), BLANC, "peint"); s.fin()      # le ressaut au-dessus de la halle, blanc (05)
    # -- face nord, vue de face : x = -u
    s.face(0, 54., "n"); T = [baie(s, 4.8, 42.35, 41.5, 43.15, VIT_C * .8, sep=[42.35 - .913 * k for k in range(1, 41)], ls=.13), baie(s, 53.45, 64.5, 41.5, 43.12, VIT_C, sep=[53.45 + .92 * k for k in range(1, 12)], ls=.08)]
    T.append(baie(s, 45., 50.75, 36.1, 43.12, sep=(45.9, 46.75, 47.85, 48.95, 49.8), y=.26, dm=.08, ls=.09, cs=NOIR)); s.mur(rect(45., 50.75, 39.6, 40.6), (), TEAL, "peint", .22); s.mur(rect(45., 50.75, 39.52, 39.6), (), NOIR, "peint", .14); s.mur(rect(45., 50.75, 40.6, 40.68), (), NOIR, "peint", .14)
    T.append(baie(s, 4.8, 42.1, 36.6, 39.6, VIT, y=.3, sep=[a + d for a in (1.65, 12.4, 23.2, 34.1) for d in (2.8, 5.4, 8.4) if a + d > 5], cs=NOIR)); s.mur(rect(4.8, 42.1, 38.65, 38.75), (), NOIR, "peint", .22); [s.boite((x, .13, 36.6), (.42, .3, 3.), NOIR, "peint") for x in (12.6, 23.4, 34.2)]      # vitrines, une trame de 10,8 m
    T.append(baie(s, 53.5, 64.2, 36.2, 39.4, VIT, y=.3, sep=(58.6, 61.3), cs=NOIR)); s.mur(rect(53.5, 64.2, 38.65, 38.75), (), NOIR, "peint", .22); s.boite((55.65, .13, 36.2), (.75, .3, 3.2), NOIR, "peint")
    ondule(s, rect(-16.5, 68.2, Z0, ZN), T); s.mur(rect(4.8, 42.1, 36.1, 36.6), (), BET, "peint", -.04); s.fin()
    s.dalle([(-4.8, 53.9, 44.6), (2.8, 53.9, 44.6), (2.8, 55.6, 44.6), (-4.8, 55.6, 44.6)], TOIT, "zinc"); [(s.face(u, 54.8, q), ondule(s, rect(-.8, .8, Z0, 44.6)), s.fin()) for u, q in ((-4.8, "o"), (2.8, "e"))]; s.face(-1., 55.6, "n"); ondule(s, rect(-3.8, 3.8, Z0, 44.6))                   # la saillie du nord, lue à contre-jour
    s.mur(rect(-2.9, -.1, 42., 43.5), (), VIT_C, "verre", -.04); s.mur(rect(-3.5, -.1, 36.5, 39.1), (), VIT, "verre", -.04); [s.boite((x, -.08, 36.5), (.08, .08, 2.6), NOIR, "peint") for x in (-3.5, -2.8, -2.1, -1.4, -.7, -.1)]; s.fin()
    # -- pignon ouest du bloc : trois fenêtres (03), et le ressaut
    s.face(-68.2, 0, "o"); ondule(s, rect(-54., -42.7, Z0, ZN), [baie(s, a, b, 41.5, 43.15, sep=((a + b) / 2,)) for a, b in ((-51.9, -50.6), (-50.2, -48.8), (-48.1, -46.7))]); s.fin()
    # -- face est du bloc
    s.face(61, 0, "e"); T = [baie(s, a, b, z0, z1, c, m, sep=e, jamb=ALU) for a, b, z0, z1, c, m, e in ((44.3, 45.6, 36.1, 38.7, BLANC, "peint", ()), (47., 48.2, 36.1, 38.7, GRIS_S * .6, "peint", ()), (49.4, 50.1, 37.6, 38.35, VIT, "verre", ()), (51.7, 52.5, 37.6, 38.35, VIT, "verre", ()), (44.9, 46.1, 41.9, 42.7, VIT, "verre", (45.5,)), (47.4, 49.3, 41.9, 42.7, VIT, "verre", (48., 48.65)), (51., 51.8, 41.9, 42.7, VIT, "verre", (51.4,)))]
    ondule(s, rect(42.7, 53.5, Z0, ZN), T); s.fin()
    s.face(56.05, 53.5, "n"); ondule(s, rect(-4.95, 4.95, Z0, ZN), ()); s.fin()
    # -- le volume rouge, en porte-à-faux d'un mètre sur son rez-de-chaussée (contour de la BD TOPO contre LiDAR)
    s.face(0, 65.4, "n"); s.mur(rect(-51.1, -19.5, 39.9, ZN), [baie(s, -50., -21., 42.2, 44.1, VIT_C)], GRIS, "peint"); s.mur(rect(-19.5, -16.5, 39.9, ZN), (), ROUGE, "peint"); s.fin();      # face nord vue en enfilade (06) : retour rouge, puis gris clair à bandeau vitré
    s.face(51.1, 59.45, "e"); s.mur(rect(-5.95, 5.95, 39.9, ZN), (), ROUGE, "peint"); s.fin()
    s.face(16.5, 0, "o"); s.mur(rect(-65.4, -54., 39.9, ZN), [baie(s, -64.7, -60.2, 41.05, 43.75, VIT, sep=(-63.95, -63.2, -62.45, -61.7, -60.95), jamb=ROUGE), baie(s, -57.8, -55.9, 41.05, 43.75, VIT, sep=(-56.85,), jamb=ROUGE)], ROUGE, "peint"); s.fin()
    s.plan([(16.5, 54., 39.9), (51.1, 54., 39.9), (51.1, 65.4, 39.9), (16.5, 65.4, 39.9)], (0, 0, -1), GRIS_S, "peint"); s.etages([(Z0, Q := [(17.4, 53.4), (50.1, 53.4), (50.1, 64.3), (17.4, 64.3)]), (39.9, Q)], GRIS_S * .8, "peint")
    for u, v in ((16.98, 54.), (50.57, 53.5)): s.face(u, v, "n"); s.mur(rect(-.53, .53, Z0, 39.95), (), GRIS_S * .8, "peint"); s.fin()      # le mur du bloc sous les deux bouts du porte-à-faux


def est(s):                                                          # la grande façade sur la rue : blanc à bande verte, panneau de bois de l'entrée, bardage gris au nord
    s.face(61, 0, "e"); porte = baie(s, -28.3, -24.8, 36.1, 39.3, lin((214, 212, 204)), "peint", y=.1); s1 = baie(s, -13.7, -12.4, 36.1, 38.7, BET * .8, "peint", y=.08)
    s.mur([(-65.2, Z0), (.3, Z0), (.3, 42.1), (-65.2, 42.1)], [porte, s1], BLANC, "peint"); s.mur(rect(10., 21.9, Z0, 42.1), [baie(s, a, b, 40.38, 41.38, VIT_C, sep=((a + b) / 2,), jamb=ALU) for a, b in ((12.4, 15.4), (17.2, 20.5))], BLANC, "peint")
    for a, b in ((-65.2, .3), (10., 21.9)): s.mur(rect(a, b, 42.1, 43.), (), VERT, "peint"); s.mur(rect(a, b, 43., ZA), (), BLANC, "peint")
    s.mur(rect(.3, 10., Z0, ZA), [baie(s, 5.9, 9.7, 36.1, 39.3, VIT, y=.25, sep=(6.85, 7.8, 8.75), cs=ALU)], BOIS, "peint"); s.mur(rect(5.9, 9.7, 38.45, 38.55), (), ALU, "peint", .16)
    T = [baie(s, 23.7, 27.5, 36.1, 40.3, lin((186, 188, 190)), "peint", y=.25), baie(s, 27.7, 28.6, 36.1, 38.7, lin((112, 164, 194)), "peint", y=.08), baie(s, 28.45, 32.2, 39.3, 40.4, VIT, sep=(30.3,), jamb=ALU), baie(s, 33.6, 37.35, 39.3, 40.4, VIT, sep=(35.45,), jamb=ALU), baie(s, 39.4, 40.55, 36.1, 38.6, GRIS_S * .6, "peint", y=.08)]
    ondule(s, rect(21.9, 42.7, Z0, ZA), T); s.fin()
    # -- l'auvent des livraisons : 36 m sur 7, six poteaux ronds
    P = [(60.9, -36.), (68., -36.), (68., .1), (60.9, .1)]; Q = [(61.05, -35.7), (67.7, -35.7), (67.7, -.2), (61.05, -.2)]; s.etages([(40.3, P), (41.4, P), (41.4, Q), (40.9, Q)], BLANC, "peint"); s.dalle([(*p, 40.9) for p in Q], TOIT, "zinc"); s.plan([(*p, 40.3) for p in P], (0, 0, -1), BLANC * .85, "peint")
    for k in range(6): s.dans((67.3, -34.6 + 6.05 * k, 35.8)); s.tour([(.2, 0), (.2, 4.5)], 10, BLANC, "peint"); s.fin()


def halle(s):                                                        # la grande halle : toit plissé, terrasse basse au sud-ouest, façades ouest et sud nues
    gauche = lambda v: -68.2 if v >= -32.6 else -58.6 if v > -42. else float(np.interp(v, (-65., -61.55, -42.), (-35.6, -38.9, -58.6)))
    C = sorted({v for v, _ in PLIS} | {-61.55, -42., -32.6}); Z = lambda v: float(np.interp(v, *zip(*PLIS)))
    for a, b in zip(C, C[1:]): e = 1e-3; s.dalle([(gauche(a + e), a, Z(a)), (60.9, a, Z(a)), (60.9, b, Z(b)), (gauche(b - e), b, Z(b))], TOIT, "zinc")
    P = [(-35.6, -65.2), (61., -65.2), (61., 42.7), (-68.2, 42.7), (-68.2, -32.6), (-58.6, -32.6), (-58.6, -42.), (-38.9, -61.55)]; rive(s, P, ZA, 42.6)
    K = [(-68.2, 42.7), (-68.2, -32.6), (-68.2, -32.45), (-58.6, -42.), (-38.9, -61.55), (-35.6, -65.2), (28.2, -65.2)]
    for (a, b), z in zip(zip(K, K[1:]), (ZA, None, 40.6, ZA, ZA, ZA)):
        if z: a, b = np.array(a), np.array(b); d = b - a; L = np.hypot(*d); s.face(*((a + b) / 2), atan2(-d[0], d[1])); s.mur(rect(-L / 2, L / 2, Z0, z), (), BLANC, "peint"); s.fin()
    s.dalle([(-68.2, -32.6, 40.5), (-58.6, -42., 40.5), (-58.6, -32.6, 40.5)], TOIT, "zinc"); s.face(-63.4, -32.6, "s"); s.mur(rect(-4.8, 4.8, 40.5, ZA), (), BLANC, "peint"); s.fin(); s.face(-58.6, -37.3, "o"); s.mur(rect(-4.7, 4.7, 40.5, ZA), (), BLANC, "peint"); s.fin()
    for u, v, h in LANTERNES: s.boite((u + 1.5, v + 2.75, Z(v + 2.75) - .1), (3., 5.6, h + .1), BLANC, "peint", dessous=False)
    for u, v, a, b, h in PETITS: s.boite((u + a / 2, v + b / 2, Z(v + b / 2) - .15), (a, b, h + .15), ALU * .85, "zinc", dessous=False)
    for u, v, a, b, z in ((-70.4, 4.4, 4.4, 7.4, 38.), (-72.2, 16.7, 8., 12.4, 36.2)): s.boite((u, v, Z0), (a, b, z - Z0), BLANC if z > 37 else BET, "peint", dessous=False)      # petit local et quai de l'ouest, au LiDAR
    s.etages([(Z0, A := [(-14.2, -70.), (-3.6, -70.), (-3.6, -65.1), (-14.2, -65.1)]), (39.75, A)], BLANC, "peint", (False, True)); s.etages([(Z0, A := [(-3.6, -73.8), (1., -73.8), (1., -65.1), (-3.6, -65.1)]), (38.9, A)], BLANC, "peint", (False, True))      # l'avancée du sud


def haute(s):                                                        # la halle du sud-est : bardage blanc à nervures verticales, croupe au sud, pignon au nord
    a, b, c, d, z, f = 28.2, 61., -93.8, -65.2, 46.6, 48.26; F, G = (44.6, -88.3, f), (44.6, d, f)
    for u, v, vers, L in ((b, (c + d) / 2, "e", (d - c) / 2), (a, (c + d) / 2, "o", (d - c) / 2), ((a + b) / 2, c, "s", (b - a) / 2)): s.face(u, v, vers); s.mur(rect(-L, L, Z0, z), (), BLANC, "peint"); s.boite((0, -.06, z - .1), (2 * L + .2, .16, .2), GRIS_S, "peint"); s.fin()
    s.face((a + b) / 2, d, "n"); s.mur([(-(b - a) / 2, 42.4), ((b - a) / 2, 42.4), ((b - a) / 2, z + .1), (0, f), (-(b - a) / 2, z + .1)], (), BLANC, "peint"); s.fin()
    q = lambda *P: s.dalle(P, TOIT, "zinc"); z += .1; q((a, c, z), (b, c, z), F); q((b, c, z), (b, d, z), G, F); q((a, d, z), (a, c, z), F, G)
    s.boite((43., c - .3, 41.1), (29.2, .6, .14), GRIS_S, "peint")                                               # fine tablette de la face sud, vue sur 04 et au LiDAR


def fait(): s = V.Bat("pole_sud", 7830., -2830., 18.09, lambda u, v: 35.2 if v < -66 else 36.2); halle(s); nord(s); est(s); haute(s); return [s]


FICHE = {"pole_sud": dict(masque=["BATIMENT0000000303769344", "BATIMENT0000002499691487"], source="Grande halle de commerce de Basse-Goulaine ; rien ne prouve qu'elle abrite la galerie Pôle Sud. Niveaux de toit, plis de la toiture, acrotères, auvent de l'est, croupe de la halle du sud-est, avancée du sud, édicules et lanterneaux : LiDAR HD de l'IGN au pas de 0,5 m. Contour : BD TOPO. Façades de l'est et du nord (baies, portes, bande verte, panneau de bois, vitrines, volume rouge) : photos de rue Panoramax du 10 avril 2026 (CC BY-SA 4.0), consultées et non reprises, redressées à l'échelle. Lus à contre-jour ou en enfilade, donc approchés : la saillie vitrée du nord, les fenêtres du volume rouge et sa face nord grise. Supposé, non mesuré : la façade du sud et son avancée d'entrée (murs nus), la façade ouest de la halle, le rez-de-chaussée du volume rouge, la teinte des toits. Ni enseigne ni marque.")}
