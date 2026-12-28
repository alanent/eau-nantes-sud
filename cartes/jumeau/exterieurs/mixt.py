"""Mixt, l'ancien Grand T, rue du Général-Buat à Nantes (rouvert en décembre 2025) : la salle et sa cage de scène d'origine, entourées de murs blancs neufs et d'une longue charpente de bois : auvent d'entrée, galerie, belvédère, préau.
Repère : origine à l'angle du hall, u vers le nord-est (cap 37°, le sens de la galerie), v vers le nord-ouest (la cour) ; z l'altitude NGF.
Mesuré : emprises de la BD TOPO ; au LiDAR (d'avant les travaux), la salle, la cage de scène, les ateliers, l'aile de l'ouest, les volumes du sud et les deux bâtiments du nord. La charpente et l'annexe viennent de huit panoramas recalés un par un (écart habituel de moins de 2°, soit 10 à 50 cm).
    auvent : égout 28,7, faîte 30,8, poutre treillis de 12 m · galerie : portiques tous les 2,86 m puis 2,64 m, rives à 28,1 et 27,3 · belvédère : palier 27,35, plancher 30,4, toit 34,3 à 33,3 · préau : quatre fermes, membrures basses à 30,1, toit 32,6 à 30,7, sept poteaux tous les 1,95 m et un à l'angle · annexe du parking : 25,9 m, auvent à 24,9.
Vu sur photo : les teintes, l'enseigne « mixt » sur son panneau, les baies de la cour et de l'est, le bandeau d'ardoise de la scène, la pente d'ardoise de la salle et ses bandes de métal, les escaliers de métal clair, les lettres « STUDIOS », les portes et la grande baie du préau, les contreventements du belvédère, l'annexe et son auvent.
    Du volume entre la scène et le préau, le LiDAR montre 31 m partout ; la photo 10 le montre bas à l'est (sous 30 m) : la photo, plus récente, l'emporte.
Supposé : les faces du sud et de l'est de la salle, de la scène, des ateliers et des volumes du sud (murs nus), tous les toits plats, le comblement de l'ancienne courette au sud du préau, le nombre de poteaux de la petite galerie de l'est, la face est du belvédère, le bout nord de la galerie, les murs de l'aile ouest hors du préau, les façades du bâtiment bas du nord, le côté est de l'annexe."""
import math
import numpy as np
import blender_ville as V
R, C, G, lin, rect = V.R, V.C, V.G, V.lin, V.rect
BOIS, BOIS_F, BARDAGE = lin((196, 138, 94)), lin((158, 110, 78)), lin((186, 146, 106)); BLANC, CREME, BETON, GALVA, TOLE, SOUS = lin((228, 225, 217)), lin((212, 205, 192)), lin((184, 182, 175)), lin((176, 182, 184)), lin((204, 206, 205)), lin((214, 208, 198))
ARD, BANDE, VITRE, CADRE, FOND, RIDEAU, BLEU, PIED, TOIT, CLAIR = lin((92, 98, 110)), lin((178, 184, 190)), lin((52, 62, 68)), lin((198, 200, 198)), lin((40, 42, 44)), lin((150, 154, 146)), lin((38, 78, 130)), lin((84, 86, 88)), lin((150, 150, 146)), lin((222, 220, 214))
FICHE = {"mixt": dict(masque=["BATIMENT0000000303982321", "BATIMENT0000002492404162", "BATIMENT0000002492404163", "BATIMENT0000002492404164", "BATIMENT0000002492404165"], source="BD TOPO, LiDAR HD d'avant travaux, 8 vues Panoramax de janvier 2026 ; supposés : faces sud et est de la salle, de la scène, des ateliers et des volumes du sud, toits plats, comblement de la courette au sud du préau, poteaux de la petite galerie de l'est, face est du belvédère, bout nord de la galerie, façades du bâtiment bas du nord, murs de l'aile ouest hors du préau, côté est de l'annexe du parking")}
SOL = G.sol((-104, -92, -80, -70, -60, -46, -34, -22, -10, 0, 10, 20, 34, 48, 62, 76, 92), (-54, -42, -30, -18, -8, 0, 8, 20, 30), (
    (23.3, 23.3, 23.4, 22.1, 20.6, 23.2, 23.0, 23.0, 23.4, 24.0, 24.5, 24.4, 24.6, 24.8, 26.0, 25.8, 26.0), (23.2, 23.3, 22.6, 21.0, 19.8, 21.4, 22.9, 23.2, 23.0, 23.3, 23.5, 24.1, 24.4, 24.7, 25.6, 26.1, 26.1), (22.3, 21.5, 20.6, 20.4, 20.4, 21.5, 23.0, 23.3, 23.2, 23.3, 23.3, 23.5, 23.7, 23.9, 24.5, 25.2, 25.9),
    (22.7, 21.6, 20.7, 20.9, 21.6, 22.0, 23.1, 23.0, 22.9, 23.3, 23.2, 23.3, 23.9, 24.1, 25.6, 25.5, 25.6), (22.9, 21.8, 20.8, 22.8, 22.8, 23.3, 23.4, 23.1, 23.3, 23.3, 23.3, 23.2, 23.5, 24.0, 24.7, 25.3, 25.7), (22.9, 22.9, 22.9, 22.8, 22.6, 23.2, 23.4, 23.2, 22.9, 23.2, 23.3, 23.3, 23.6, 24.1, 24.6, 24.9, 25.9),
    (22.1, 21.9, 21.9, 22.0, 22.2, 22.8, 23.0, 22.9, 23.1, 23.3, 23.2, 23.2, 23.7, 24.2, 24.6, 24.9, 25.6), (22.1, 22.0, 21.9, 21.8, 22.0, 22.1, 22.1, 22.3, 22.4, 22.7, 23.3, 23.5, 23.7, 24.2, 24.4, 25.0, 25.3), (22.1, 21.8, 21.6, 21.6, 21.6, 21.8, 22.0, 22.0, 22.4, 22.6, 22.8, 23.0, 23.5, 24.1, 24.4, 24.8, 25.2)))


# ---- outils
def b(s, p, q, l, h=None, col=BOIS): s.poutre(p, q, l, col, "peint", h, bouts=True)      # une pièce de bois


def bloc(s, P, Z, col=BLANC, m="peint", toit=TOIT, mt="zinc", zb=None, sauf=()):      # volume sur un plan (sens direct), dessus en pente : Z une altitude, ou une par sommet ; sauf : les murs dessinés à part
    n = len(P); Z = [Z] * n if np.isscalar(Z) else list(Z); zb = min(s.sol(*p) for p in P) - .6 if zb is None else zb
    for i in range(n):
        j = (i + 1) % n
        if i not in sauf: s.faces([(*P[i], zb), (*P[j], zb), (*P[j], Z[j]), (*P[i], Z[i])], [(0, 1, 2, 3)], col, m)
    s.dalle([(*p, z) for p, z in zip(P, Z)], toit, mt)


def nappe(s, P, e=.07, col=TOLE, sous=SOUS, m="tole"):               # tôle ondulée : le dessus, la sous-face et la tranche
    n = len(P); s.dalle(P, col, m); s.faces([(u, v, z - e) for u, v, z in P], [tuple(range(n))[::-1]], sous, m); s.faces([(u, v, z - e) for u, v, z in P] + [tuple(p) for p in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col * .9, "peint")


def fac(s, vers, c, sol=0.): s.face(*((c, 0) if vers in "oe" else (0, c)), vers); return -1 if vers in "no" else 1      # façade : x vaut u ou v, au signe rendu


def baie(s, x0, x1, z0, z1, mont=(), trav=(), y=.14, col=VITRE, cadre=CADRE, l=.07, tab=BLANC, m="verre"):      # une ouverture : tableau, verre, montants, traverses ; rend le contour à percer
    x0, x1 = sorted((x0, x1)); s.mur(rect(x0, x1, z0, z1), (), col, m, y); s.faces([(x, q, z) for q in (0, y) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], tab * .86, "peint")
    for x in (x0 + l / 2, *mont, x1 - l / 2): s.boite((x, y - .045, z0), (l, .07, z1 - z0), cadre, "peint", dessous=False)
    for z in (z0, *trav, z1 - l): s.boite(((x0 + x1) / 2, y - .05, z), (x1 - x0, .07, l), cadre, "peint")
    return rect(x0, x1, z0, z1)


def joints(s, X, Z, y=-.025):                                        # joints fins du béton banché, de Z[0] à Z[-1]
    for x, zt in X: s.boite((x, y / 2, Z[0]), (.035, -y, zt - Z[0]), BETON * .72, "peint", dessous=False)
    for z in Z[1:]: s.boite(((X[0][0] + X[-1][0]) / 2, y / 2, z), (X[-1][0] - X[0][0], -y, .035), BETON * .72, "peint")


def garde(s, P, h=1.05, pas=.14, col=GALVA):                         # garde-corps à barreaux le long d'une ligne (u, v, z)
    for p, q in zip(P, P[1:]):
        p, q = np.array(p, float), np.array(q, float); n = max(1, round(np.linalg.norm(q - p) / pas)); H = np.array((0, 0, 1.)); s.barre(p + H * h, q + H * h, .05, col, "peint"); s.barre(p + H * .1, q + H * .1, .04, col, "peint")
        for t in np.arange(n + 1) / n: k = p + (q - p) * t; s.barre(k + H * .1, k + H * h, .026, col, "peint")


def poteau(s, u, v, zt, l=.2, zb=None, pied=True):                   # poteau de bois sur son pied de métal
    g = s.sol(u, v) if zb is None else zb; p = .22 if pied else 0; s.boite((u, v, g + p), (l, l, zt - g - p), BOIS, "peint", dessous=False)
    if pied: s.boite((u, v, g - .3), (.1, .1, .3 + p), PIED, "peint", dessous=False)


# ---- les volumes d'origine, au LiDAR
def salle(s):
    # la salle : murs blancs, pente d'ardoise vers la cour, bandes de métal deux par deux, lucarne blanche
    s.faces([(-31.5, -9.4, 27.6), (-7.4, -9.4, 27.6), (-7.4, -12.9, 32.2), (-31.5, -12.9, 32.2)], [(3, 2, 1, 0)], ARD, "ardoise"); bloc(s, [(-31.5, -36.2), (-7.4, -36.2), (-7.4, -12.9), (-31.5, -12.9)], [32.5, 32.4, 32.2, 32.2], sauf=(2,), col=CREME); s.faces([(-7.4, -12.9, 22.8), (-7.4, -9.4, 22.8), (-7.4, -9.4, 27.6), (-7.4, -12.9, 32.2)], [(0, 1, 2, 3)], CREME, "peint")
    for u in (-8.9, -9.6, -14.4, -15.1, -19.6, -20.3): b(s, (u, -9.45, 27.75), (u, -12.85, 32.25), .24, .1, BANDE)
    P = rect(-25.6, -22.4, -12.6, -10.3); bloc(s, P, [32.6, 32.6, 32.1, 32.1], zb=28.4, sauf=(2,)); k = fac(s, "n", -10.3); s.mur(rect(22.4, 25.6, 28.4, 32.1), [baie(s, 22.8, 25., 30.7, 31.5)], BLANC, "peint"); s.fin()
    bloc(s, rect(-31.5, -10.7, -41.5, -36.2), 27.3)      # le volume bas derrière la salle


def scene(s):
    # la cage de scène : murs blancs, bandeau d'ardoise, combles à pans coupés
    P = rect(-45.1, -31.5, -43, -8.7); s.etages([(20.4, P), (33.7, P)], CREME, "peint"); Q = G.decale(P, .12); u0, u1, v0, v1 = -44., -33.8, -39.4, -9.9; S = rect(u0, u1, v0, v1); um = -38.9
    s.etages([(33.7, P), (33.72, Q), (37.25, Q), (39., S)], ARD, "ardoise"); s.dalle([(u0, v0, 39.), (um, v0, 39.45), (um, v1, 39.45), (u0, v1, 39.)], ARD * 1.1, "zinc"); s.dalle([(um, v0, 39.45), (u1, v0, 39.), (u1, v1, 39.), (um, v1, 39.45)], ARD * 1.1, "zinc"); [s.faces([(u0, v, 39.), (u1, v, 39.), (um, v, 39.45)], [(0, 1, 2)[::e]], ARD, "ardoise") for v, e in ((v0, 1), (v1, -1))]
    bloc(s, rect(-45.1, -38.5, -45, -43), 32.1, CREME, zb=19.4); bloc(s, rect(-33.4, -10.7, -60.7, -41.5), [33.6, 33.6, 35.4, 35.4], CREME, zb=22.2); bloc(s, rect(-58.6, -40.4, -53.9, -45), 30.3, CREME, zb=19.2)      # les volumes du sud, dans le contour de la BD TOPO


def ateliers(s):
    # l'ancien atelier et le volume qui le relie à la scène : béton et enduit blanc
    P = rect(-103.1, -68.1, -27.8, -7.5); zb = 19.8
    s.faces([(-103.1, -27.8, zb), (-68.1, -27.8, zb), (-68.1, -27.8, 34.4), (-103.1, -27.8, 34.4)], [(0, 1, 2, 3)], BETON, "peint"); [s.faces([(u, -27.8, zb), (u, -7.5, zb), (u, -7.5, 34.3), (u, -18, 35.4), (u, -27.8, 34.4)], [(0, 1, 2, 3, 4)[::e]], BETON, "peint") for u, e in ((-68.1, 1), (-103.1, -1))]
    s.dalle([(-103.1, -27.8, 34.4), (-68.1, -27.8, 34.4), (-68.1, -18, 35.4), (-103.1, -18, 35.4)], TOIT, "zinc"); s.dalle([(-103.1, -18, 35.4), (-68.1, -18, 35.4), (-68.1, -7.5, 34.3), (-103.1, -7.5, 34.3)], TOIT, "zinc")
    fac(s, "n", -7.5); s.mur(rect(68.1, 103.1, zb, 34.3), [baie(s, 68.35, 69.35, 22.85, 25.2, y=.06, col=BLANC, m="peint", cadre=BLANC * .9)], BETON, "peint"); joints(s, [(x, 34.2) for x in (68.2, 71.4, 74.2, 77., 79.6)], (22., 28.2, 31.)); s.fin()
    bloc(s, rect(-68.1, -55.2, -19.5, -7.5), [31.9, 31.9, 32.6, 32.6], sauf=(2,)); bloc(s, rect(-55.2, -45.1, -19.5, -7.5), 29.2, sauf=(2,)); bloc(s, rect(-68.1, -45.1, -29.1, -19.5), 29.8, CREME, zb=19.6); bloc(s, rect(-58.6, -45.1, -45, -29.1), [32.2, 32.2, 30.9, 30.9], CREME, zb=19.2)
    # l'aile qui ferme le préau à l'ouest : enduit clair, grande entrée vitrée, toit débordant au nord sur des chevrons de bois
    z = lambda v: 30.35 - .107 * (v + 7.5); P = [(-103.2, -7.5), (-79.6, -7.5), (-79.6, 2.35), (-103.2, 2.35)]; bloc(s, P, [z(v) - .12 for _, v in P], sauf=(1,)); s.dalle([(u, v, z(v)) for u, v in ((-103.3, -7.45), (-79.45, -7.45), (-79.45, 3.3), (-103.3, 3.3))], TOIT, "zinc")
    s.faces([(u, v, z(v) - d) for d in (.05, .001) for u, v in ((-103.3, -7.45), (-79.45, -7.45), (-79.45, 3.3), (-103.3, 3.3))], [(3, 2, 1, 0), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], TOLE * .9, "peint"); [b(s, (u, 2.3, z(2.3) - .15), (u, 3.25, z(3.25) - .15), .08, .16) for u in np.arange(-79.55, -103, -1.95)]; b(s, (-79.5, 3.2, z(3.2) - .15), (-103.2, 3.2, z(3.2) - .15), .07, .16)
    fac(s, "e", -79.6); s.mur([(-7.5, 21.5), (2.35, 21.5), (2.35, z(2.35) - .12), (-7.5, z(-7.5) - .12)], [baie(s, -3.84, 2., 22.85, 28., (-1.78, .24), (25.6,), y=.7)], CREME, "peint"); s.boite((-.78, .655, 22.85), (.07, .07, 2.75), CADRE, "peint", dessous=False); s.fin()


# ---- le hall et la façade de la cour
def hall(s):
    zt = 27.95; g = 22.3
    s.dalle([(-22, -9.4, 28.1), (-8, -9.4, 28.1), (-8, -.4, 27.95), (-22, -.4, 27.95)], TOIT, "zinc"); s.dalle([(-8, -9.4, 28.1), (6.8, -9.4, 28.), (6.8, -3., 27.75), (3.6, -3., 27.75), (3.6, -1.1, 27.62), (-8, -1.1, 27.62)], TOIT, "zinc"); s.dalle([(-7.4, -36, 28.0), (6.8, -36, 27.7), (6.8, -9.4, 28.), (-7.4, -9.4, 28.1)], TOIT, "zinc")
    fac(s, "n", -1.1)                                                # x = −u
    T = [baie(s, -3.5, .65, 23.3, 26.7, (-1.35,), (25.85,), y=.2), baie(s, 2.5, 3.15, 23.6, 25.6, (), np.linspace(23.8, 25.4, 9), y=.05, col=CADRE, m="peint", l=.05), baie(s, 12., 14.9, 23.4, 26.9, (13.5,), (25.9,), y=.2)]
    s.mur([(-4.2, g), (22, g), (22, zt), (8, zt), (8, 27.62), (-4.2, 27.62)], T, BLANC, "peint"); s.boite((15.5, -.35, zt - .16), (13.2, .9, .2), BOIS, "peint"); s.fin()
    nappe(s, [(-22.2, -.25, 28.12), (-22.2, -2.6, 28.2), (-8.6, -2.6, 28.2), (-8.6, -.25, 28.12)][::-1])      # la rive de tôle claire au-dessus du mur
    # l'avancée de la cour, puis son retour
    A = [(-45.5, -8.7), (-22, -8.7), (-22, 7.3), (-45.5, 7.3)]; bloc(s, A, [28.6, 28.6, 27.85, 27.85], sauf=(2,)); fac(s, "n", 7.3); s.mur(rect(22, 45.5, 22, 27.85), [baie(s, 22.4, 24.4, 23.1, 27.1, (), (25.8,)), baie(s, 29.05, 32.5, 23.1, 27.1, (30.8,), (25.8,)), baie(s, 34.05, 34.55, 23.1, 27.1), baie(s, 38.7, 39.85, 25.5, 27.1)], BLANC, "peint"); s.boite((33.75, -.3, 27.85), (24.2, .75, .18), BOIS, "peint"); s.fin()
    fac(s, "e", -22); [s.mur(rect(x, x + .8, 23.3, 26.6), (), VITRE, "verre", -.04) for x in (3.2,)]; s.fin()
    # le volume entre la cour et le préau ; mur percé d'une porte vitrée, d'une petite fenêtre et d'une porte pleine
    P = [(-55, -7.5), (-45.5, -7.5), (-45.5, 5.8), (-56.95, 5.6)]; bloc(s, P, [28.7, 28.7, 26.9, 26.6], sauf=(3,)); s.dans((-56.95, 5.6, 0), math.atan2(-13.1, 1.95)); x = lambda v: (5.6 - v) * 1.011
    s.mur([(0, 21.6), (x(-7.5), 21.6), (x(-7.5), 28.7), (0, 26.6)], [baie(s, x(3.45), x(1.48), 22.5, 25.1, (x(2.47),)), baie(s, x(-2.3), x(-3.3), 23.6, 24.9), baie(s, x(-5.05), x(-6.88), 22.5, 24.88, (x(-5.6),), y=.06, col=BLANC, m="peint", cadre=BLANC * .9)], BLANC, "peint"); s.fin()
    # le volume bardé de tôle blanche qui éclaire le hall
    P = [(-7.5, -9.4), (3.5, -9.4), (3.5, -6), (-7.5, -6)]; bloc(s, P, [31.1, 30.5, 30.1, 30.8], zb=27.5, sauf=(2,)); fac(s, "n", -6); s.mur([(-3.5, 27.5), (7.5, 27.5), (7.5, 30.8), (-3.5, 30.1)], [baie(s, 2.2, 3.95, 28.6, 29.55, y=.08)], BLANC, "peint"); [s.boite((x, -.015, 27.5), (.05, .03, 2.6 + (x + 3.5) * .0636 - .02), BLANC * .84, "peint", dessous=False) for x in np.arange(-3.3, 7.5, .42) if not 2.1 < x < 4.05]; s.fin(); b(s, (-7.57, -5.95, 30.62), (-7.57, -9.3, 30.9), .12, .2)


def entree(s):
    # le renfoncement de l'entrée : piles blanches, porte double, panneau aux couleurs du lieu
    zt = lambda v: 29.3 - .163 * v; W = [(7.45, -1.75), (7.32, -1.3), (7.05, -1.12), (7.02, -1.18), (6.95, -1.35)]; g = 22.5; E_ = [(6.9, -17.6), (7.05, -11.3), (6.87, -7.2), (7.1, -4.8)] + W + [(6.95, -2.9)]
    F = [zt(v) if v > -8.8 else 30.73 + (v + 8.8) * .3 for _, v in E_]; n = len(E_)
    for i in range(n - 1):                                           # le long mur blanc, à peine courbe, et son bout arrondi ; une baie, une grille
        (u0, v0), (u1, v1) = E_[i], E_[i + 1]; L = math.dist(E_[i], E_[i + 1]); s.dans((u0, v0, 0), math.atan2(v1 - v0, u1 - u0)); t = []
        if i == 0: t = [baie(s, 2.4, 5.75, 23.3, 27.85, (4.35,), (26.,), y=.2)]
        if i == 1: t = [baie(s, 2.9, 3.72, 23.35, 25.2, (), np.linspace(23.5, 25.05, 11), y=.05, col=CADRE, m="peint", l=.045)]
        s.mur([(0, g), (L, g), (L, F[i + 1]), (0, F[i])], t, BLANC, "peint"); s.fin()
    for (u0, v0), (u1, v1), f0, f1 in zip(E_[:4], E_[1:5], F, F[1:]): s.faces([(u0 - .22, v0, 27.4), (u1 - .22, v1, 27.4), (u1 - .22, v1, f1), (u0 - .22, v0, f0)], [(3, 2, 1, 0)], BLANC, "peint")
    bloc(s, rect(4.2, 6.95, -3.6, -2.94), [zt(-3.6) - .1] * 2 + [zt(-2.94) - .1] * 2, zb=27.4, sauf=(2,)); fac(s, "n", -2.9); s.mur(rect(-6.95, -4.2, g, zt(-2.9)), [baie(s, -6.85, -4.3, 23.3, 26.38, (-5.57,), (25.75,), y=.1, l=.1)], BLANC, "peint")
    N = 7; g_ = np.random.default_rng(5); X, Z = np.meshgrid(np.linspace(-6.86, -4.29, N), np.linspace(26.5, 29.65, N)); k = np.clip(.5 + .5 * np.sin(X * 2.1 + Z * 1.3) + g_.uniform(-.25, .25, X.shape), 0, 1)[..., None]; c = (np.array(lin((226, 160, 78))) * k + np.array(lin((214, 158, 178))) * (1 - k)).reshape(-1, 3)
    s.faces([(x, -.05, z) for x, z in zip(X.ravel(), Z.ravel())], [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)], c, "peint", True)
    M = ("0,0 0,1|0,.72 .28,1 .5,.8 .5,0|.5,.8 .78,1 1,.76 1,0", -5.92, 28.62, .98, .62), ("0,1 .4,1 .4,0 .8,0", -6.3, 27.72, .42, .62), ("0,0 1,1|0,1 1,0", -5.72, 27.72, .56, .62), (".4,1.35 .4,.2 .65,0 1,0|0,.95 .95,.95", -4.98, 27.72, .5, .62)      # « m », puis « ixt »
    for T, x, z, l, h in M:
        for t in T.split("|"): P = [tuple(map(float, q.split(","))) for q in t.split()]; P = [(x + a * l, -.09, z + d * h) for a, d in P]; [s.barre(p, q, .05, BLEU, "peint", .2) for p, q in zip(P, P[1:])]
    for x, z in ((-6.35, 29.3), (-4.6, 29.35), (-4.45, 28.6), (-6.4, 28.55), (-6.3, 27.2), (-5.9, 26.85), (-5.2, 27.3), (-4.6, 26.95), (-4.5, 27.4), (-5.5, 26.75)): s.boite((x, -.07, z), (.15, .03, .15), BLEU, "peint", .78)
    s.fin(); bloc(s, [(3.6, -4.9), (4.2, -4.9), (4.2, -1.07), (3.6, -1.07)], [29.6, 29.6, zt(-1.1) - .1, 29.42], zb=g, sauf=(2,)); bloc(s, [(2.3, -4.9), (3.6, -4.9), (3.6, -1.07), (2.3, -1.07)], [29.6, 29.6, 29.42, 29.1], zb=27.5, sauf=(1, 2)); fac(s, "n", -1.07); s.mur([(-4.2, g), (-3.6, g), (-3.6, 27.5), (-2.3, 27.5), (-2.3, 29.1), (-3.6, 29.42), (-4.2, zt(-1.1) - .1)], (), BLANC, "peint"); s.fin()      # la pile de droite, plus haute que la façade
    # la seconde entrée, à l'est : porte sous un panneau rosé
    fac(s, "n", -18.4); s.mur(rect(-8.45, -6.9, g, 27.6), [baie(s, -8.4, -7.1, 23.35, 26.05, (), (25.4,), y=.12, l=.1)], BLANC, "peint"); s.mur(rect(-8.4, -7.1, 26.25, 27.45), (), lin((206, 146, 142)), "peint", -.04); s.fin(); bloc(s, [(8.45, -30), (9.4, -30), (9.4, -17.9), (8.45, -17.9)], 27.45, zb=g); s.dalle([(6.9, -30, 27.75), (8.45, -30, 27.6), (8.45, -18.4, 27.6), (6.9, -18.4, 27.75)], TOIT, "zinc")
    bloc(s, [(-7.4, -36), (8.45, -36), (8.45, -30), (-7.4, -30)], 27.9, zb=g)


# ---- la charpente
Zt = lambda v: 29.42 - .163 * v if v > -8.8 else 30.85 + (v + 8.8) * .3      # dessus de l'auvent : il monte de la cour vers la rue, redescend après le poteau d'angle


def auvent(s):
    nappe(s, [(3.3, 4.1, Zt(4.1)), (3.3, -1.0, Zt(-1.)), (12.35, -1., Zt(-1)), (12.35, 4.1, Zt(4.1))]); nappe(s, [(6.7, -1., Zt(-1)), (6.7, -8.8, Zt(-8.8)), (12.35, -8.8, Zt(-8.8)), (12.35, -1, Zt(-1))]); nappe(s, [(4.2, -1., Zt(-1)), (4.2, -2.95, Zt(-2.95)), (6.7, -2.95, Zt(-2.95)), (6.7, -1, Zt(-1))]); nappe(s, [(6.8, -8.8, Zt(-8.8)), (6.8, -17.4, Zt(-17.4)), (10.15, -17.4, Zt(-17.4)), (10.15, -8.8, Zt(-8.8))])
    z = lambda v, d=.24: Zt(v) - d; r = lambda v: 4. if v > -1 else 6.95
    for v in (4.05, 2.68, .24, -2.18, -4.58, -7.01, -8.6, -11.5, -14.4, -17.25): b(s, (3.35 if v > -1 else r(v), v, z(v)), (12.45 if v > -8.8 else 10.1, v, z(v)), .12 if v > 4 else .14, .3)      # les pannes, d'un mur à l'autre
    for v0, v1 in ((2.68, .24), (.24, -2.18), (-2.18, -4.58), (-4.58, -7.01)): m = (r(v0) + 12.3) / 2; [b(s, (x, v0, z(v0, .16)), (m + e * .2, v1, z(v1, .16)), .1, .16) for x, e in ((r(v0) + .1, -1), (12.2, 1))]      # contreventement en chevrons sous la tôle
    for v0, v1 in ((-8.6, -11.5), (-14.4, -11.5), (-14.4, -17.25)): [b(s, (x, v0, z(v0, .16)), (8.55 + e * .15, v1, z(v1, .16)), .1, .16) for x, e in ((7.05, -1), (10.05, 1))]
    # poutre treillis de la rive est
    zb = 28.24; K = [2.68, .24, -2.18, -4.58, -7.01, -8.15]; U = 12.2; b(s, (U, 4.15, z(4.15, .27)), (U, -8.75, z(-8.75, .27)), .16, .34); b(s, (U, 2.9, zb), (U, -8.4, zb), .16, .26)
    for v in K[1:]: b(s, (U, v, zb + .1), (U, v, z(v, .4)), .14)
    for v0, v1 in zip(K, K[1:-1]): b(s, (U, v0, z(v0, .42)), (U, v1, zb + .1), .12)
    # poteaux : la file de la cour, le poteau d'angle, la croisée en K
    for u in (6.86, 9.4, 12.2): poteau(s, u, 2.68, z(2.68, .3))
    poteau(s, 12.2, -8.15, z(-8.15, .4), .24); g = 23.4; b(s, (9.45, 2.68, 25.9), (12.15, 2.68, 25.9), .09); b(s, (9.45, 2.68, 25.95), (12.15, 2.68, 28.3), .11); b(s, (9.45, 2.68, 25.85), (12.1, 2.68, g), .11); s.barre((3.35, 4.1, 28.45), (3.62, 3.62, 28.0), .09, BLANC, "peint"); s.barre((3.62, 3.62, 28.05), (3.62, 3.62, 26.6), .09, BLANC, "peint"); b(s, (3.27, 4.2, Zt(4.2) - .13), (3.27, -1., Zt(-1.) - .13), .06, .3, BLANC)      # la descente et la rive blanches de l'ouest
    s.boite((7.9, 4.27, Zt(4.2) - .18), (9.2, .12, .13), GALVA, "peint")      # la gouttière
    for v in (-8.7, -12.2, -15.9): poteau(s, 9.1, v, z(v, .4)); b(s, (9.1, -8.7, z(-8.7, .4)), (9.1, -17.3, z(-17.3, .4)), .14, .26)
    # auvent bas de la cour : tôle claire, poteaux fins, mur derrière
    zc = lambda v: 26.6 + (3.55 - v) * .215; nappe(s, [(-7.7, 3.42, zc(3.42)), (-7.7, -1.1, zc(-1.1)), (3.66, -1.1, zc(-1.1)), (3.66, 3.42, zc(3.42))]); b(s, (3.5, 3.08, zc(3.08) - .21), (-7., 3.08, zc(3.08) - .21), .1, .24); s.boite((-2., 3.45, 26.46), (11.3, .1, .11), GALVA, "peint"); b(s, (3.69, 3.4, zc(3.4) - .06), (3.69, -1.05, zc(-1.05) - .06), .05, .2, CREME)
    for u in (3.5, -2., -7.): poteau(s, u, 3.08, zc(3.08) - .3, .18); b(s, (u, 3.12, zc(3.12) - .2), (u, -1.05, zc(-1.05) - .2), .1, .24)
    for a, c in ((3.5, -2.), (-2., -7.)):                            # entre deux poteaux : une panne, un chevron, deux pièces vers le mur, deux vers les poteaux
        m = a - 2.25; k = lambda u, v, u1, v1: b(s, (u, v, zc(v) - .17), (u1, v1, zc(v1) - .17), .09, .15); k(a, .4, c, .4); k(m, .4, m, 3.05); k(a, .3, m, -1.05); k(m, -1.05, c, .3); k(a, 2.95, m, .45); k(m, .45, c, 2.95)
    # galerie basse de l'est, le long du hall
    nappe(s, [(8.4, -17.4, 27.6), (8.4, -29.9, 27.6), (12.4, -29.9, 27.3), (12.4, -17.4, 27.3)]); s.boite((12.33, -23.65, 27.02), (.14, 12.5, .24), BOIS, "peint"); s.boite((10.4, -17.45, 27.18), (4., .1, .26), GALVA, "peint")
    for v in np.linspace(-18.2, -29.4, 5): poteau(s, 12.1, v, 27.05); b(s, (9.3, v, 27.35), (12.35, v, 27.12), .12, .24)


UG = [12.474 + 2.855 * k for k in range(4)] + [45.945 + 2.639 * k for k in range(-3, 14)]; ZW, ZE, VW, VE = 28.14, 27.34, 1.45, -3.72      # portiques de la galerie ; rives hautes et basses, leur place
Zg = lambda v, u=0: ZE + (ZW - ZE) * (v - VE) / (VW - VE) + (.16 if u > 30 else 0)      # le toit : de niveau, 16 cm plus haut après le belvédère


def galerie(s):
    for u in UG:                                                     # un portique : deux poteaux, deux contrefiches vers l'extérieur, une traverse haute en porte-à-faux, une basse
        vw, ve = (.1, -2.15) if u < 30 else (-.1, -2.3); g = s.sol(u, -1); q = 1.12 if u > 30 else 1.35
        for v in (vw, ve): poteau(s, u, v, Zg(v, u) - .3, .18, g)
        b(s, (u, vw, Zg(vw, u) - .45), (u + .15, vw + q, g + .05), .15); b(s, (u, ve, Zg(ve, u) - .45), (u + .15, ve - q, g + .05), .15); b(s, (u, VW - .1, Zg(VW - .1, u) - .2), (u, VE + .1, Zg(VE + .1, u) - .2), .12, .24); b(s, (u, vw, Zg(ve, u) - .55), (u, ve, Zg(ve, u) - .55), .08, .16)
    for u0, u1, L in ((12.35, 23.6, UG[:4]), (36.4, 82.4, UG[4:])):
        nappe(s, [(u0, VW, Zg(VW, u0)), (u0, VE, Zg(VE, u0)), (u1, VE, Zg(VE, u0)), (u1, VW, Zg(VW, u0))]); [b(s, (u0, v, Zg(v, u0) - .2), (u1, v, Zg(v, u0) - .2), .1, .24) for v in (VW - .06, VE + .06)]      # tôle et rives
        for a, c in zip(L, L[1:]): [b(s, (c, v1, Zg(v1, u0) - .15), (a, v0, Zg(v0, u0) - .15), .08, .13) for v1, v0 in ((0, VW - .1), (0, -2.2), (-2.2, VE + .1))]      # contreventement sous la tôle


def belvedere(s):
    X, Y = (22.71, 25.76, 28.79, 31.85), (-3.62, -2.24, .167, 1.66); zp, zh = 27.35, 30.42; T = lambda v: 33.35 + (v + 3.45) * .158      # colonnes, files ; palier, plancher haut ; dessus du toit
    for i, u in enumerate(X):
        for j, v in enumerate(Y):
            if (i, j) in ((2, 0), (0, 3)): continue
            poteau(s, u if (i, j) not in ((0, 0), (0, 1)) else 23.55, v, zp - .1 if j == 0 and i > 1 or j == 3 and i < 3 else zh - .3 if i < 3 or j == 0 else T(v) - .3)
        b(s, (u, Y[1] - .1, zp + .08), (u, Y[3] + .1, zp + .08), .14, .3)      # traverses du premier niveau
    for v, u in zip(Y[1:], (22.6, 22.6, 25.6)): b(s, (u, v, zp + .12), (34.9, v, zp + .12), .14, .34)
    for v, u0, u1 in ((Y[0], 23.5, 26.4), (Y[1] + .1, 21.5, 31.95), (Y[2], 21.5, 31.95)): b(s, (u0, v, zh - .3), (u1, v, zh - .3), .14, .3)
    x = lambda u, v, z, u1, v1, z1, l=.13: b(s, (u, v, z), (u1, v1, z1), l); F0 = 23.55
    for v in (Y[1], Y[2] - .12): x(X[1], v, 27.2, X[2], v, 23.65); x(X[1], v + .12, 23.65, X[2], v + .12, 27.2)      # croix de Saint-André du bas, entre les deux grandes files
    x(X[1], Y[1], 27.6, X[2], Y[1], 30.); x(X[1], Y[1] + .12, 30., X[2], Y[1] + .12, 27.6); x(X[1], Y[2], 27.6, X[2], Y[2], 30.); x(X[1], Y[1], 27.1, F0, Y[1], 23.6)
    for u in (F0, X[1]): x(u, Y[0], 30., u, Y[1], 27.6); b(s, (u, Y[0], zp + .08), (u, Y[1], zp + .08), .14, .3)      # contrefiches et traverses sous le balcon
    x(X[3], Y[1], 27., X[3], Y[0], 23.7); x(X[3], Y[2], 27., X[3], Y[3], 23.7)      # contrefiches du palier
    x(X[3], Y[3], 30.55, X[3], Y[2], 32.5, .11); x(X[3], Y[3], 30.3, X[3], Y[2], 28.5, .11); b(s, (X[3], Y[1], 30.4), (X[3], Y[3], 30.4), .1, .2); x(31.95, Y[2], 29.7, 33.35, Y[2], T(Y[2]) - .35, .11); x(F0, Y[0], 30.2, F0, -2.3, T(-2.3) - .35, .11)      # celles qui portent le toit
    # plancher haut : balcon tourné vers l'entrée, passage de l'est ; solives dessous, garde-corps clairs
    F = [(21.4, -1.93), (23.4, -1.93), (23.4, -3.74), (26.45, -3.74), (26.45, -2.1), (30.75, -2.1), (30.75, .5), (21.4, .5)]; n = len(F); s.dalle([(*p, zh) for p in F], BOIS_F * .9, "peint")
    for (u0, v0), (u1, v1) in (((21.4, -1.93), (23.4, .5)), ((23.4, -3.74), (26.45, .5)), ((26.45, -2.1), (30.75, .5))): s.faces([(u0, v0, zh - .1), (u0, v1, zh - .1), (u1, v1, zh - .1), (u1, v0, zh - .1)], [(0, 1, 2, 3)], BOIS, "peint")
    [b(s, (*p, zh - .14), (*q, zh - .14), .09, .4) for p, q in zip(F, F[1:] + F[:1])]
    for u in np.arange(21.8, 30.7, .62): b(s, (u, -1.88 if u < 23.4 else -3.69 if u < 26.4 else -2.05, zh - .2), (u, .45, zh - .2), .07, .18)
    garde(s, [(24.5, .46, zh), (21.44, .46, zh), (21.44, -1.89, zh), (23.44, -1.89, zh), (23.44, -3.7, zh), (26.4, -3.7, zh)], 1.1)
    # la cabine bardée de bois : étroite fenêtre vers la cour, deux ouvertures vers l'entrée
    P = [(24.55, -2.1), (30.75, -2.1), (30.75, .52), (24.55, .52)]; Z0 = 30.08; bloc(s, P, [T(v) - .12 for _, v in P], BARDAGE, "bois", zb=Z0, sauf=(2, 3)); fac(s, "n", .52); s.mur(rect(-30.75, -24.55, Z0, T(.52) - .12), [baie(s, -26.35, -25.7, 31.35, 32.55, y=.1, l=.04, cadre=BOIS_F, tab=BARDAGE, col=FOND)], BARDAGE, "bois"); s.fin()
    fac(s, "o", 24.55); s.mur([(-.52, Z0), (2.1, Z0), (2.1, T(-2.1) - .12), (-.52, T(.52) - .12)], [baie(s, .3, 1.2, 30.46, 32.42, y=.5, col=FOND, m="peint", l=.05, cadre=BOIS_F, tab=BARDAGE)], BARDAGE, "bois"); s.fin()
    # le toit
    A = [(21.5, 2.3), (21.5, -3.45), (34.6, -3.45), (34.6, 2.3)]; nappe(s, [(u, v, T(v)) for u, v in A]); [b(s, (21.5, v, T(v) - .2), (34.6, v, T(v) - .2), .1, h) for v, h in ((2.24, .24), (-3.39, .24), (Y[1], .16), (Y[2], .16))]; [b(s, (u, 2.25, T(2.25) - .2), (u, -3.4, T(-3.4) - .2), .12, .22) for u in (21.56, 24.2, 28.79, 31.85, 34.54)]
    for u0, v0, u1, v1 in ((21.56, Y[1], 24.2, Y[2]), (28.79, Y[2], 31.85, Y[1]), (31.85, Y[1], 34.54, Y[2])): b(s, (u0, v0, T(v0) - .16), (u1, v1, T(v1) - .16), .09, .14)
    # palier, puis les deux volées de métal clair
    P = [(31.5, -3.7), (35.4, -3.7), (35.4, 1.7), (31.5, 1.7)]; [b(s, (*p, zp - .11), (*q, zp - .11), .09, .3) for p, q in zip(P, P[1:] + P[:1])]; s.dalle([(*p, zp) for p in P], BOIS_F, "peint"); s.faces([(*p, zp - .05) for p in P], [(3, 2, 1, 0)], BOIS_F * .7, "peint"); [b(s, (u, -3.65, zp - .15), (u, 1.65, zp - .15), .07, .18) for u in np.arange(31.9, 35.3, .55)]; [poteau(s, 35.2, v, zp - .2) for v in (-3.5, 1.5)]; [s.barre((31.95, v0, 27.02), (34.95, v1, 27.02), .03, GALVA, "peint") for v0, v1 in ((1.5, .25), (.25, 1.5), (-2.15, -3.45), (-3.45, -2.15))]; garde(s, [(31.9, -3.66, zp), (35.36, -3.66, zp), (35.36, 1.66, zp), (31.6, 1.66, zp)], 1.1); garde(s, [(31.55, -2.1, zp), (31.55, .1, zp)], 1.1)
    for (u0, z0), (u1, z1), v0, v1 in (((25.75, 23.62), (31.5, zp), .33, 1.6), ((31.9, zp), (26.45, zh), -3.66, -2.3)):
        for v in (v0, v1): b(s, (u0, v, z0 - .02), (u1, v, z1 - .02), .06, .3, GALVA); garde(s, [(u0, v, z0 + .1), (u1, v, z1 + .1)], .95, .2)
        for t0, t1 in ((.03, .5), (.5, .97)):                         # croix de fer plat sous les marches
            for a, c in ((v0, v1), (v1, v0)): s.barre((u0 + (u1 - u0) * t0, a, z0 + (z1 - z0) * t0 - .15), (u0 + (u1 - u0) * t1, c, z0 + (z1 - z0) * t1 - .15), .05, GALVA, "peint")
        m = round((z1 - z0) / .175)
        for k in range(1, m): t = k / m; s.boite((u0 + (u1 - u0) * t, (v0 + v1) / 2, z0 + (z1 - z0) * t - .04), (.27, v1 - v0 - .06, .04), GALVA * .8, "peint")


def preau(s):
    # le grand préau : fermes triangulées entre le mur blanc et une file de hauts poteaux, lisse à mi-hauteur, contrefiches
    T = lambda v: 32.62 - (v + 7.5) * .145; zb = 30.1; U = [-62.1, -64., -65.9, -67.9, -69.8, -71.8, -73.85]; W = -79.5; Vp = 5.05; K = (-7.38, -4.9, -2.3, .3, 2.75, Vp); nappe(s, [(-62.4, 5.9, T(5.9)), (-62.4, -7.5, T(-7.5)), (-79.7, -7.5, T(-7.5)), (-79.7, 5.9, T(5.9))][::-1])
    for v in (5.82,) + K: b(s, (-62.45, v, T(v) - .22), (-79.65, v, T(v) - .22), .13, .26)
    for u in (U[0], U[3], U[6], W):                                  # une ferme : membrure basse de niveau, montants, diagonales qui montent vers les poteaux
        b(s, (u, -7.45, zb), (u, 5.15, zb), .16, .24); b(s, (u, -7.4, T(-7.4) - .45), (u, 5.7, T(5.7) - .42), .16, .24)
        for v in K[:-1]: b(s, (u, v, zb), (u, v, T(v) - .4), .13)
        for v0, v1 in zip(K, K[1:]): b(s, (u, v0 + .05, zb + .08), (u, v1 - .05, T(v1) - .5), .11)
    for a, c in ((U[0], U[3]), (U[3], U[6]), (U[6], W)):
        for v0, v1 in zip(K, K[1:]): m = (a + c) / 2; b(s, (m, v0, T(v0) - .16), (a, v1, T(v1) - .16), .09, .13); b(s, (m, v0, T(v0) - .16), (c, v1, T(v1) - .16), .09, .13)
    for u in U + [W]: poteau(s, u, Vp, T(Vp) - .35, .22)
    b(s, (U[0], Vp - .16, 26.6), (U[6] - .15, Vp - .16, 26.6), .1, .16)
    for i, j in ((1, 0), (2, 3), (4, 3), (5, 6)): n, w = U[i], U[j]; d = .1 * (1 if w > n else -1); b(s, (n + d, Vp, 26.75), (w - d, Vp, T(Vp) - .7), .13); b(s, (n + d, Vp, 26.5), (w - d, Vp, s.sol(w, Vp) + .25), .13)      # contrefiches en K, qui se rejoignent aux poteaux des fermes
    poteau(s, W, 2.5, 29.1, .16); b(s, (W, 2.6, 26.6), (W, 4.95, 29.9), .1); b(s, (W, 2.6, 26.3), (W, 4.95, s.sol(W, Vp) + .25), .1)      # le même K dans l'angle de l'aile
    # le mur blanc du fond : baie à rideaux, porte double, fenêtre haute
    fac(s, "n", -7.5); s.mur([(45.1, 19.8), (68.1, 19.8), (68.1, 32.6), (55.2, 32.6), (55.2, 29.2), (45.1, 29.2)], [baie(s, 55.55, 61.6, 22.6, 26.08, (56.85, 58.2, 59.4, 60.5), (25.2,), y=.12, col=RIDEAU), baie(s, 63.8, 66., 22.75, 25.37, (64.9,), y=.12), baie(s, 63.8, 65.65, 28.6, 29.85, (64.7,), y=.14)], BLANC, "peint"); s.fin()
    # le toit bas, devant la porte vitrée du bar : sept poutres vers le mur en biais, une traverse au milieu
    t = lambda v: 28.55 - (v + 7.5) * .165; w = lambda v: -55.05 - .149 * (v + 7.5); O = -62.12; nappe(s, [(w(5.95), 5.95, t(5.95)), (w(-7.45), -7.45, t(-7.45)), (O - .05, -7.45, t(-7.45)), (O - .05, 5.95, t(5.95))][::-1])
    for v in (5.8, 4.95, 3.05, 1., -1.5, -4.2, -7.35): b(s, (w(v) - .1, v, t(v) - .2), (O, v, t(v) - .2), .12, .26)
    b(s, (O + .02, 5.88, t(5.88) - .22), (O + .02, -7.4, t(-7.4) - .22), .14, .3); b(s, (w(5.85) - .07, 5.85, t(5.85) - .22), (w(-7.4) - .07, -7.4, t(-7.4) - .22), .12, .3); b(s, (-59.5, 3.05, t(3.05) - .17), (-59.5, -7.35, t(-7.35) - .17), .1, .18)
    for u, v in ((O, 4.85), (w(4.85) - .1, 4.85)): b(s, (-59.5, 3.1, t(3.1) - .16), (u, v, t(v) - .16), .09, .14)


def annexe(s):
    # le petit bâtiment du parking (photos 10 et 12) : deux volumes blancs en équerre, un auvent de bois sur un seul poteau
    g = 21.85; zb = 21.2; bloc(s, rect(-18.75, -11., 26.9, 30.), [25.72, 25.72, 25.9, 25.9], zb=zb, sauf=(2,)); fac(s, "n", 30.); s.mur(rect(11., 18.75, zb, 25.9), [baie(s, 17.03, 18.33, g, 23.86, (17.43,), y=.06, col=BLANC, m="peint", cadre=BLANC * .9)], BLANC, "peint"); s.fin()
    bloc(s, rect(-16., -11., 30., 35.2), 25.3, zb=zb, sauf=(0, 3)); fac(s, "o", -16.); s.mur(rect(-35.2, -30., zb, 25.3), [baie(s, -31.72, -30.35, g, 23.85, (-30.85,), y=.08, col=CADRE, m="peint", cadre=BLANC)], BLANC, "peint"); s.fin()
    z = lambda u, v: 24.82 + (u + 18.7) * .09 + (v - 30) * .035; k = lambda u, v, u1, v1, l=.09, h=.16: b(s, (u, v, z(u, v) - .06 - h / 2), (u1, v1, z(u1, v1) - .06 - h / 2), l, h); nappe(s, [(u, v, z(u, v)) for u, v in ((-18.85, 30.03), (-16.03, 30.03), (-16.03, 35.2), (-18.85, 35.2))])
    k(-18.68, 30.06, -18.68, 35.12, .12, .22); k(-18.68, 35.06, -16.05, 35.06, .1, .24); k(-16.1, 30.06, -16.1, 35.1, .1, .24); k(-18.6, 30.09, -16.1, 30.09, .1, .24); [k(-16.2, 32.5, u, v) for u, v in ((-18.6, 34.95), (-18.6, 32.5), (-18.6, 30.2), (-17.3, 35.), (-17.3, 30.15))]; poteau(s, -18.68, 34.95, z(-18.68, 34.95) - .3, .18, g)


def studios(s):
    # les studios : béton clair, toit d'une seule pente ; le nom sur le mur du côté de l'entrée
    P = [(47.1, 4.6), (61.6, 4.6), (62.6, 12.7), (62., 20.1), (47.2, 19.6)]; bloc(s, P, [31.75, 33.5, 33.65, 33.55, 31.75], CLAIR, "peint", sauf=(0, 4))
    fac(s, "s", 4.6); s.mur([(47.1, 23.4), (61.6, 23.4), (61.6, 33.5), (47.1, 31.75)], [baie(s, 53.9, 55.9, 28.58, 30.35, (54.75,), y=.3)], CLAIR, "peint"); joints(s, [(x, 31.7 + (x - 47.1) * .12) for x in (47.2, 50.1, 53., 56.6, 59.4, 61.5)], (23.5, 27.1)); s.fin(); fac(s, "o", 47.1); s.mur([(-19.6, 23.4), (-4.6, 23.4), (-4.6, 31.75), (-19.6, 31.75)], [baie(s, -13.6, -9.4, 24., 27.6, (-12.2, -10.8), (26.6,), y=.25)], CLAIR, "peint")
    [R.lettres(s, m, -6.95, z, .62, -.06, FOND, .11) for m, z in (("STU", 29.75), ("DIOS", 28.9))]; s.fin()
    nappe(s, [(45.6, 19.6, 31.75), (45.6, 4.2, 31.75), (47.4, 4.2, 31.98), (47.4, 19.6, 31.98)]); [b(s, (45.65, v, 31.57), (47.1, v, 31.76), .1, .2) for v in np.linspace(4.4, 19.4, 7)]; b(s, (45.68, 4.2, 31.55), (45.68, 19.6, 31.55), .1, .22); [b(s, (47.08, v, 30.35), (45.75, v, 31.5), .09, .12) for v in (4.8, 8.4, 12., 15.6, 19.2)]
    # le bâtiment bas voisin : murs blancs, toit plat débordant, partie haute au LiDAR
    P = [(63.2, 2.6), (82.4, 2.6), (90.1, 4.7), (89.7, 23.9), (81.4, 23.8), (81.7, 21.3), (62.2, 21.5)]; bloc(s, P, 28.75); s.larmier(P, 28.85, .35, .24, BLANC, "peint"); bloc(s, rect(74.4, 85, 8.4, 19.8), [31.6, 31.6, 30.8, 30.8], zb=28.6)


C.TRAITS.update(U="0,6 0,1 1,0 3,0 4,1 4,6")


def fait():
    s = V.Bat("mixt", 2130., 2720., 52.6, SOL)
    for f in (salle, scene, ateliers, hall, entree, auvent, galerie, belvedere, preau, annexe, studios): f(s)
    return [s]
