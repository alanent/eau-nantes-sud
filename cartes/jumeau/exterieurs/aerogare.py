"""L'aérogare de Nantes Atlantique, vue du parvis : la façade du hall 1 entre ses poteaux de béton, et le nom dressé sur le toit.
Repère : u le long de la façade vers le sud-est, v vers le parvis (nord-est), z l'altitude ; v = 0 est le nez des poteaux. De face, la droite est donc vers u négatif.
Contour et sols : BD TOPO (pas de LiDAR ici). Une seule photo (01, 11 juin 2019, objectif de 67°), dont le cap écrit dans le fichier est faux de 20°.
Échelle : le grand auvent du parvis, au bord droit de la photo, est aussi dans la BD TOPO ; ses deux angles visibles fixent la distance. La trame des poteaux vaut 8,6 m (à 0,2 m près ; une trame de 9,2 m déplace l'auvent de 3 m, une de 10,8 m est exclue), et l'appareil tombe à 1 m de sa position GPS.
Mesuré sur cette photo redressée : trame des poteaux (et une travée courte de 5,7 m), hauteur des étages, fenêtres (six par travée), brise-soleil inclinés, bardage (36,3 m), panneau et poutre de l'entrée, lettres du nom (2,05 m), largeur et angle de vue des deux étages techniques.
Leur recul est déduit : il est choisi pour que le plus haut atteigne 39,1 m, le maximum de la BD TOPO.
Les cotes de façade ci-dessous sont celles d'un premier redressement (trame de 9,2 m) ; ECHELLE les ramène à la trame mesurée.
Caché par un camion : le rez-de-chaussée des trois travées avant l'entrée, supposé vitré comme la deuxième ; par un arbre : les lettres T, E, S, A, T, L ; par une voiture : le bas des portes de l'entrée.
Supposé : tout le reste, soit la façade au-delà de u = 1, les côtés, la façade des pistes et l'aile du nord (murs nus), leurs trois hauteurs de toit, la couleur des toits."""
import blender_ville as V
import numpy as np
from math import atan2
rect, lin = V.rect, V.lin
BETON, MUR, FASC, LOUV, ALU, SPAN = lin((158, 152, 147)), lin((184, 183, 179)), lin((186, 191, 198)), lin((92, 92, 97)), lin((206, 211, 216)), lin((172, 178, 184))
VIT, VIT_B, VIT_N, NOIR, BLEU, TOIT = lin((142, 158, 172)), lin((104, 138, 150)), lin((46, 54, 62)), lin((62, 63, 66)), lin((22, 106, 204)), lin((150, 151, 149))
ZB, ZT = 25.7, 36.8                                                  # pied des murs, haut du bardage, avant mise à l'échelle
ECHELLE = np.array([[.935, 0, 0, 74.6 * .065], [0, 1., 0, 0], [0, 0, .93, 28.1 - .93 * 27.96], [0, 0, 0, 1.]]); cote = lambda z: 28.1 + .93 * (z - 27.96)      # cotes de façade -> cotes vraies
POT = [74.6 - 9.2 * k for k in (0, 1, 2, 3, 3 + 2 / 3, 4 + 2 / 3, 5 + 2 / 3, 6 + 2 / 3, 7 + 2 / 3)]      # axes des neuf poteaux, de gauche à droite sur la photo
# centre de chaque lettre et sa largeur, en mètres depuis le bord gauche du nom ; ce que l'arbre cache (T, E, S, A, T, L) est placé au même pas
NOM = [("N", .88, 1.75), ("A", 3.25, 1.9), ("N", 5.55, 1.75), ("T", 7.5, 1.45), ("E", 9.35, 1.1), ("S", 11.15, 1.3), ("A", 13.75, 1.9), ("T", 15.75, 1.45), ("L", 17.75, 1.2), ("A", 19.95, 1.9), ("N", 22.35, 1.75), ("T", 24.35, 1.45), ("I", 25.75, 0.), ("Q", 27.35, 1.75), ("U", 29.55, 1.55), ("E", 31.5, 1.1)]
arc = lambda cx, cz, rx, rz, a, b, n: [(cx + rx * np.cos(t), cz + rz * np.sin(t)) for t in np.radians(np.linspace(a, b, n))]
DROITS = dict(N="0,0 0,1|0,1 1,0|1,0 1,1", A="0,0 .5,1|.5,1 1,0|.2,.3 .8,.3", T="0,1 1,1|.5,1 .5,0", E="0,0 0,1|0,1 1,1|0,.52 .85,.52|0,0 1,0", L="0,0 0,1|0,0 1,0", I=".5,0 .5,1")      # lettres droites, dans un carré de 1
RONDS = dict(S=arc(.5, .755, .48, .245, 25, 180, 7) + arc(.5, .755, .48, .245, 205, 262, 3) + arc(.5, .245, .5, .245, 82, 0, 4) + arc(.5, .245, .5, .245, -25, -155, 6), Q=arc(.5, .5, .5, .5, 90, 450, 19), U=[(0, 1)] + arc(.5, .32, .5, .32, 180, 360, 9) + [(1, 1)])      # lettres rondes, d'un seul trait


def ondule(s, P, trous=(), col=None, pas=.1, y=0., k=1.5):              # bardage ondulé : la texture « ventelle » compte six lames par période
    n = len(s.U); s.mur(P, trous, (FASC if col is None else col) * k, "ventelle", y); q = [p for l in (P, *trous) for p in l]; s.U[n:] = [[x / pas / 6, z / pas / 6] for x, z in q]


def trait(s, a, b, e, y0, y1, col):                                   # un jambage de lettre, d'épaisseur e, de y0 à y1
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]) * e / 2; Q = [a - n, b - n, b + n, a + n]; V.prisme(s, [(x, y, z) for y in (y0, y1) for x, z in Q], col, "peint")


def courbe(s, P, e, y0, y1, col):                                     # un trait courbe d'épaisseur e : ruban à onglets, devant, dos et chants
    P = np.array(P, float); ferme = np.hypot(*(P[0] - P[-1])) < 1e-6; d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]
    a, b = (n[-1:], n[:1]) if ferme else (n[:1], n[-1:]); m = np.r_[a, n] + np.r_[n, b]; m /= (m * m).sum(1)[:, None] / 2; G, H = P - m * e / 2, P + m * e / 2
    for A, B, y, r in ((G, H, y0, 1), (H, G, y1, 1)): s.ruban(A, y, B, y, col, "peint")
    s.ruban(G, y1, G, y0, col, "peint"); s.ruban(H, y0, H, y1, col, "peint")
    if not ferme: s.ruban([G[0], H[0]], y0, [G[0], H[0]], y1, col, "peint"); s.ruban([H[-1], G[-1]], y0, [H[-1], G[-1]], y1, col, "peint")      # les deux bouts du trait


def nom(s):                                                          # NANTES ATLANTIQUE : lettres-bâtons bleues sur un cadre léger, au ras du toit
    s.face(40., -1.9, "n"); z0, h, e = 37.12, 2.2, .42
    for c, x, l in NOM:
        l_ = max(l - e, 0); G = lambda a, b: (x + (a - .5) * l_, z0 + e / 2 + b * (h - e))
        if c in RONDS: courbe(s, [G(*p) for p in RONDS[c]], e, 0., .22, BLEU); c = "~" if c == "Q" else ""
        if c == "~": trait(s, G(.55, .2), G(1.05, -.2), e * .9, -.02, .2, BLEU); continue
        for t in DROITS[c].split("|") if c else ():
            a, b = (G(*map(float, q.split(","))) for q in t.split()); d = np.subtract(b, a); d = d / np.hypot(*d) * e * (.5 if abs(d[0] * d[1]) < 1e-9 else .3); trait(s, np.subtract(a, d), np.add(b, d), e, 0. if abs(d[0] * d[1]) < 1e-9 else .015, .22, BLEU)
    for z in (37.2, 38.2, 39.2): s.boite((16., .4, z), (32., .05, .05), ALU, "peint")
    for x in np.arange(.5, 32, 3.1): s.boite((x, .4, 36.6), (.07, .07, 2.7), ALU, "peint", dessous=False)
    s.fin()


def travee(s, a, b, n, quoi):                                        # entre deux poteaux, vue de face : bardage, brise-soleil, deux rangs de fenêtres, allège, rez-de-chaussée
    L = (a - b) / 2 - .27; s.face((a + b) / 2, 0, "n"); X = np.linspace(-L, L, n + 1)
    ondule(s, rect(-L, L, 36., ZT), y=1.6); m = len(s.U); s.faces([(-L, .3, 34.3), (L, .3, 34.3), (L, 1.6, 36.), (-L, 1.6, 36.)], [(0, 1, 2, 3)], LOUV * 1.3, "ventelle", True); s.U[m:] = [[0, 0], [2 * L / .9, 0], [2 * L / .9, 2.14 / .9], [0, 2.14 / .9]]
    for x in X[1:-1]: s.barre((x, .27, 34.3), (x, 1.57, 36.), .06, ALU, "peint")
    s.mur(rect(-L, L, 31.65, 34.3), (), VIT, "verre", .4); s.mur(rect(-L, L, 30.9, 31.65), (), SPAN, "peint", .32); s.plan([(-L, .32, 31.65), (L, .32, 31.65), (L, .4, 31.65), (-L, .4, 31.65)], (0, 0, 1), ALU, "peint")
    for z, e in ((34.22, .1), (32.58, .08), (31.65, .08)): s.mur(rect(-L, L, z, z + e), (), ALU, "peint", .36)
    for x in X: s.mur(rect(max(x - .045, -L), min(x + .045, L), 31.65, 34.3), (), ALU, "peint", .32)
    if quoi != "entree":
        s.mur(rect(-L, L, ZB, 30.9), (), VIT_B if quoi == "bleu" else VIT_N, "verre", .5); s.plan([(-L, .32, 30.9), (L, .32, 30.9), (L, .5, 30.9), (-L, .5, 30.9)], (0, 0, -1), SPAN, "peint"); [s.boite((x, .46, ZB), (.08, .08, 30.9 - ZB), NOIR, "peint", dessous=False) for x in ((0,) if quoi == "bleu" else X[2:-1:2])]
    else:                                                            # l'entrée du hall 1 : renfoncement sombre, portes vitrées, grand panneau sombre sous une poutre
        s.mur(rect(-L, L, ZB, 30.9), (), VIT_N, "verre", 1.8); s.plan([(-L, .32, 30.9), (L, .32, 30.9), (L, 1.8, 30.9), (-L, 1.8, 30.9)], (0, 0, -1), NOIR, "peint"); [s.mur([(x, ZB), (x + .1, ZB), (x + .1, 30.1), (x, 30.1)], (), ALU, "peint", 1.72) for x in (-3., -1.55, -.1, 1.35, 2.8)]; s.mur(rect(-3., 2.9, 30.1, 30.22), (), ALU, "peint", 1.7)
        s.boite((-.0, -.55, 31.), (5.95, .3, 5.25), NOIR, "peint"); s.boite((.9, -.5, 36.32), (9.2, .35, .32), BETON, "peint"); [s.barre((x, -.5, 36.35), (y, .0, 35.3), .16, BETON, "peint") for x, y in ((3.6, 4.5), (5.4, 4.7), (-3.6, -4.5))]
    s.fin()


def facade(s):
    for u in POT: s.boite((u, -.95, ZB), (.55, 1.9, 36.92 - ZB), BETON, "peint", dessous=False)                       # poteaux de béton, 1,9 m de profondeur
    for u, z in ((POT[4] - .5, 34.2), (POT[6] + .5, 34.2), (POT[6] - .5, 33.), (POT[7] + .5, 34.2), (POT[7] - .5, 33.)): s.boite((u, -.3, ZB), (.42, .7, z - ZB), BETON, "peint", dessous=False)      # montants plus courts, de part et d'autre
    for k, (a, b) in enumerate(zip(POT, POT[1:])): travee(s, a, b, 4 if k == 3 else 6, {0: "", 1: "bleu", 2: "", 6: "entree"}.get(k, "bleu" if k in (3, 4, 5) else ""))
    # -- à droite du dernier poteau : le béton et une fenêtre à deux rangs, puis plus rien n'est visible
    s.face(0, 0, "n"); T = rect(-2.1, 3.1, 31.6, 34.65); s.mur(rect(-3.79, 4.2, ZB, 35.4), [T], BETON, "peint", .02); s.mur(T, (), VIT, "verre", .2); s.ruban(T + T[:1], .02, T + T[:1], .2, ALU, "peint")
    for x in (-2.1, -.8, .5, 1.8, 3.02): s.mur(rect(x, x + .08, 31.6, 34.65), (), ALU, "peint", .14)
    s.mur(rect(-2.1, 3.1, 33., 33.08), (), ALU, "peint", .1)
    m = len(s.U); s.faces([(-3.3, .1, 35.4), (1.9, .1, 35.4), (1.9, 1.1, 36.1), (-3.3, 1.1, 36.1)], [(0, 1, 2, 3)], LOUV * 1.3, "ventelle", True); s.U[m:] = [[0, 0], [5.8, 0], [5.8, 1.36], [0, 1.36]]; [s.barre((x, .07, 35.4), (x, 1.07, 36.1), .06, ALU, "peint") for x in (-1.6, .1, 1.8)]
    s.plan([(-3.85, .02, 35.4), (4.2, .02, 35.4), (4.2, 1.1, 35.4), (-3.85, 1.1, 35.4)], (0, 0, 1), MUR, "peint"); s.mur(rect(-3.85, 4.2, 35.4, ZT), (), MUR, "peint", 1.1); s.fin()


def corps(s):                                                        # le reste : contour de la BD TOPO, murs nus, trois hauteurs de toit
    A = [(-86.3, -.1), (-74.3, -.1), (-74.3, -1.1), (8.6, -1.1), (8.6, -1.6), (74.6, -1.6), (74.6, -13.5), (79.8, -13.4), (79.9, -17.4), (86.8, -17.2), (87.1, -25.7), (76.4, -25.6), (76.2, -53.9), (24.7, -53.7), (20.7, -53.7), (5.7, -53.7), (2., -53.6), (-13.9, -53.6), (-99.1, -53.6), (-99., -42.3), (-103.3, -42.3), (-113.7, -38.1), (-118., -6.5), (-110.3, 6.3), (-108.4, 6.2), (-108.3, 14.4), (-86., 13.9), (-86.2, 5.7)]
    C = [(-77.1, 13.7), (-84.5, 64.8), (-87.4, 85.7), (-95., 84.6), (-121.1, 80.8), (-118.2, 60.5), (-111.5, 14.5), (-108.3, 14.4), (-86., 13.9)]
    B = [[(-13.9, -53.6), (-13.9, -67.7), (-62.1, -67.5), (-99.2, -67.3), (-99.1, -53.6)], [(5.7, -53.7), (5.7, -67.9), (2., -67.9), (2., -53.6)], [(24.7, -53.7), (24.7, -67.9), (20.7, -67.9), (20.7, -53.7)]]
    sans = {((-74.3, -1.1), (8.6, -1.1)), ((8.6, -1.1), (8.6, -1.6)), ((8.6, -1.6), (74.6, -1.6))}                # la façade du parvis, dessinée à part
    for P, z, col in ((A, cote(ZT), MUR), (C, 32.9, MUR), *((b, 35., MUR) for b in B)):
        air = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(P, P[1:] + P[:1])); P = P if air < 0 else P[::-1]      # sens des aiguilles : l'extérieur est à gauche
        for a, b in zip(P, P[1:] + P[:1]):
            if (a, b) in sans or (b, a) in sans: continue
            a, b = np.array(a), np.array(b); d = b - a; L = np.hypot(*d); s.face(*((a + b) / 2), atan2(d[0], -d[1])); s.mur(rect(-L / 2, L / 2, 24.6, z), (), col, "peint"); s.fin()
        s.dalle([(*p, z) for p in P], TOIT, "zinc")
    s.face(0, 0, "n"); a, b, z = -.93, 74.3, cote(35.4); s.mur(rect(a, b, 24.6, z), (), MUR, "peint", .02); s.plan([(a, .02, z), (b, .02, z), (b, 1.1, z), (a, 1.1, z)], (0, 0, 1), MUR, "peint"); s.mur(rect(a, b, z, cote(ZT)), (), MUR, "peint", 1.1); s.fin()      # le parvis au-delà de la photo : mur nu
    for u0, u1, v0, v1, z in ((61.3, 73.4, -10.1, -6., 38.05), (55.45, 72.4, -25.4, -10.1, 39.1)):                     # les deux étages techniques, bardés de gris
        for (u, v, q, L) in (((u0 + u1) / 2, v1, "n", (u1 - u0) / 2), ((u0 + u1) / 2, v0, "s", (u1 - u0) / 2), (u0, (v0 + v1) / 2, "o", (v1 - v0) / 2), (u1, (v0 + v1) / 2, "e", (v1 - v0) / 2)): s.face(u, v, q); ondule(s, rect(-L, L, cote(ZT) - .1, z), k=1.3); s.fin()
        s.dalle([(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], TOIT, "zinc")


def fait(): s = V.Bat("aerogare", -2930., -5147.5, -38.6, lambda u, v: 25.3 if v > 14 else 27.6); corps(s); s.p.append(s.p[-1] @ ECHELLE); facade(s); nom(s); s.fin(); return [s]


FICHE = {"aerogare": dict(masque=["BATIMENT0000000305503521"], source="Contour, altitude du sol et hauteur maximale du toit : BD TOPO de l'IGN (pas de LiDAR sur l'aéroport dans la maquette). Façade du hall 1 (poteaux de béton, fenêtres, brise-soleil inclinés, bardage, panneau sombre de l'entrée), nom dressé sur le toit, étages techniques : une seule photo Panoramax du 11 juin 2019 (CC BY-SA 4.0), consultée et non reprise, redressée ; l'échelle vient de l'auvent du parvis, visible sur la photo et présent dans la BD TOPO (dimensions à 5 % près environ). Supposé, non mesuré : le dessin des portes de l'entrée, en partie cachées, le rez-de-chaussée des trois travées à gauche de l'entrée (caché par un camion), les six lettres du nom cachées par un arbre, le recul des étages techniques, le reste de la façade vers le nord-ouest, les côtés, la façade des pistes et l'aile du nord (murs nus), leurs hauteurs de toit, la couleur des toits. L'auvent du parvis, devant l'aérogare, n'est pas dessiné.")}
