"""Le Zénith de Nantes Métropole, à Saint-Herblain (2006) : une coque ovale de tôle claire ajourée, quatre écrans plus hauts, deux creux où s'adossent deux ailes basses en croissant, l'auvent de l'entrée au sud.
Repère : u vers l'est, v vers le nord, origine au milieu de la salle ; z l'altitude NGF. Le tour se parcourt dans le sens direct : arc sud (A, l'angle ouest, → B, l'angle est), creux du nord-est (B → C), arc nord (C → D), creux de l'ouest (D → A). Une abscisse est un nombre de mètres le long d'une de ces lignes.
Mesuré : tracé des murs, des ailes, de l'auvent et de la billetterie, BD TOPO. Hauteurs, longueur et profondeur des écrans, joints du bardage, lettres, portes, poteaux : onze panoramas et une photo prise du sud, recalés sur l'emprise (position, cap et penchant de chaque appareil), puis dépliés sur chaque mur. Hauteurs à 0,5 m près.
    bas du bardage 52,4 · dessus des ailes 58,1 (BD TOPO : 57,8 à 58,5) · haut de la coque 70,5 · écrans 78,0 au sud, 76,1 à l'est et au nord, 74,0 au nord-ouest · auvent 53,0 ; un joint tous les 2 m, un pli tous les mètres, une travée tous les 6,74 m au pied ; sol vers 49,3.
Vu sur photo : la teinte plus beige du haut, le ciel visible au travers des écrans près des décrochements, le mur lisse du creux ouest et sa descente d'eau claire, le creux et l'aile du nord-est (de loin, photo 12), les trois portes bleues, les renfoncements sombres et les portes à hublots du sud, la billetterie sous l'auvent, la clôture à poteaux clairs.
Supposé : le toit (plat, 69,5) et le dessus ouvert des écrans, le détail du creux et de l'aile du nord-est (à l'image de l'ouest), la forme des lames qui figurent la tôle ajourée, le fond des deux courettes de la BD TOPO, le pied du bâtiment à l'est, à demi caché par le talus, le nombre exact des portes et des vitrages du pied, les poteaux intérieurs de l'auvent."""
import math
import numpy as np
import blender_ville as V
G, lin, rect, decale = V.G, V.lin, V.rect, V.G.decale
O = np.array((-4473., 2843.)); Z0, ZM, ZA, ZT, ZC = 48.3, 52.4, 58.1, 69.5, 70.5      # pied, bas du bardage, haut des ailes, toit, haut de la coque
JZ = [54.45 + 2.005 * k for k in range(12)]                             # joints horizontaux
ZS, ZE, ZN, ZO = 78., 76.1, 76.1, 74.; S1, E0, N1, N2 = 40.5, 107., 25.6, 37.4; RET = 5.1      # les quatre écrans : hauteurs (sud, est, nord, nord-ouest) ; où ils s'arrêtent le long des arcs ; retour du côté du creux
TOLE, HAUT, LISSE, JOINT, TOIT = lin((222, 223, 219)), lin((208, 204, 193)), lin((206, 201, 186)), lin((138, 142, 143)), lin((150, 150, 146)); CLAIR, SOCLE, FOND, VITRE = lin((222, 223, 220)), lin((212, 207, 195)), lin((42, 45, 48)), lin((46, 58, 64)); BLEU, ACIER, SOUS, RIVE, AJOUR, LETTRE = lin((50, 55, 152)), lin((176, 180, 180)), lin((74, 65, 55)), lin((150, 152, 150)), lin((206, 212, 214)), lin((246, 246, 242))
_ = lambda t: np.array([tuple(map(float, p.split(","))) for p in t.split()]) - O      # contours de la BD TOPO
SUD = _("-4518.9,2803.2 -4512.9,2800.4 -4507.0,2798.5 -4500.5,2797.0 -4493.9,2796.2 -4487.3,2796.0 -4480.5,2796.4 -4474.2,2797.3 -4467.8,2798.9 -4461.2,2801.1 -4455.3,2803.7 -4449.6,2806.9 -4444.0,2810.8 -4439.0,2814.9 -4434.3,2819.5 -4430.1,2824.6 -4426.4,2829.9 -4423.1,2835.8 -4420.4,2841.7 -4418.2,2848.2 -4415.9,2861.4 -4416.9,2868.2")
CREUX_E = _("-4416.9,2868.2 -4436.0,2865.4 -4444.6,2866.5 -4461.1,2876.2 -4467.7,2891.5")
NORD = _("-4467.7,2891.5 -4474.2,2890.5 -4480.6,2888.9 -4486.9,2886.8 -4492.9,2884.1 -4498.7,2880.8 -4504.1,2877.0 -4509.2,2872.9 -4518.2,2863.2")
CREUX_O = _("-4518.2,2863.2 -4507.4,2849.8 -4506.6,2836.7 -4508.7,2830.6 -4512.3,2822.7 -4518.9,2803.2")
AILE_O = _("-4518.2,2863.2 -4522.0,2857.8 -4525.2,2852.0 -4527.9,2845.9 -4529.9,2840.1 -4531.5,2833.7 -4532.2,2827.1 -4531.3,2820.2 -4528.9,2813.6 -4524.6,2807.9 -4518.9,2803.2"); COUR_O = _("-4512.3,2822.7 -4508.7,2830.6 -4513.1,2838.4 -4522.1,2833.3 -4522.4,2831.5 -4522.9,2829.0 -4522.9,2826.2 -4522.4,2822.4 -4520.7,2818.1")
AILE_E = _("-4416.9,2868.2 -4419.5,2874.6 -4423.5,2880.0 -4428.9,2884.4 -4434.8,2887.3 -4441.2,2889.4 -4447.9,2890.8 -4454.5,2891.7 -4461.1,2891.9 -4467.7,2891.5"); COUR_E = _("-4436.0,2865.4 -4427.3,2870.3 -4430.7,2874.2 -4432.9,2876.0 -4435.3,2877.5 -4439.8,2879.4 -4449.0,2874.3 -4444.6,2866.5")
AUV_X = _("-4507.0,2776.1 -4496.4,2775.1 -4487.2,2774.2 -4478.4,2774.7 -4469.8,2775.9 -4461.4,2778.0 -4453.2,2780.7 -4450.4,2782.0"); AUV_I = _("-4504.8,2786.4 -4487.0,2784.7 -4479.4,2785.1 -4471.8,2786.2 -4464.4,2788.1 -4457.1,2790.5 -4454.8,2791.5 -4453.9,2789.6"); GUICHET = _("-4495.2,2776.9 -4487.5,2776.4 -4487.1,2782.2 -4494.8,2782.7")
CLOTURE = (_("-4490.4,2785.2 -4504.4,2785.6 -4508.4,2787.2 -4519.0,2786.8 -4531.0,2795.5 -4538.0,2808.0 -4540.5,2826.0 -4537.0,2843.0 -4530.0,2859.0 -4524.5,2866.5"), _("-4440.8,2812.6 -4437.2,2810.4 -4432.0,2808.0"))


class Ligne:                                                         # une courbe au sol, parcourue en mètres
    def __init__(s, P, n=1):
        P = np.asarray(P, float); s.D = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s.L = s.D[-1]; T = np.gradient(P, s.D, axis=0); Q = []      # courbe d'Hermite par les sommets du relevé
        for a, b, p, q, m, k in zip(s.D, s.D[1:], P, P[1:], T, T[1:]): h = b - a; Q += [(2 * t ** 3 - 3 * t * t + 1) * p + (t ** 3 - 2 * t * t + t) * h * m + (3 * t * t - 2 * t ** 3) * q + (t ** 3 - t * t) * h * k for t in np.arange(n) / n]
        s.P = np.array(Q + [P[-1]]); s.S = np.r_[np.concatenate([a + (b - a) * np.arange(n) / n for a, b in zip(s.D, s.D[1:])]), s.L]
    def p(s, a, d=0.): q = np.array([np.interp(a, s.S, s.P[:, i]) for i in (0, 1)]); return q + s.n(a) * d if d else q      # d : vers l'extérieur
    def n(s, a): t = s.p(min(a + .4, s.L)) - s.p(max(a - .4, 0)); t /= np.linalg.norm(t); return np.array((t[1], -t[0]))
    def coupe(s, a, b, pas=3.5): return [a, *[x for x in s.S if a + .15 < x < b - .15], b] if pas is None else list(np.linspace(a, b, max(1, math.ceil((b - a) / pas)) + 1))


S_, N_, CE, CO, WO, WE = Ligne(SUD, 4), Ligne(NORD, 4), Ligne(CREUX_E, 5), Ligne(CREUX_O, 5), Ligne(AILE_O, 4), Ligne(AILE_E, 4)
SOL = lambda u, v: 48.9 if v < -52 else 49.3


def bande(s, L, a, b, z0, z1, col, m="peint", d=0., d1=None, pas=3.5, dedans=False, X=None):      # un pan de mur courbe entre deux abscisses et deux altitudes, à d vers l'extérieur
    X = X or L.coupe(a, b, pas); d1 = d if d1 is None else d1; V_ = [(*L.p(x, d), z0) for x in X] + [(*L.p(x, d1), z1) for x in X]; n = len(X); F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    s.faces(V_, [f[::-1] for f in F] if dedans else F, col, m, True, [(x / 8., (z - 54.45) / 4.01) for z in (z0, z1) for x in X] if m == "zinc" else None)


def bardage(s, L, a, b, z0, z1, haut=None, ajour=(), g=3):      # tôle nervurée (un pli par mètre) : un joint sombre tous les 2 m, un montant deviné tous les 6,7 m, des joints verticaux décalés, à peine visibles ; haut : altitude où la teinte devient plus beige
    Z = [z0] + [z for z in JZ if z0 + .3 < z < z1 - .3] + [z1]; B_ = [x for x in L.D if a + .6 < x < b - .6]; X = [a, *B_, b]; XJ = [x for i, (x0, x1) in enumerate(zip(X, X[1:])) for p, q in ((x0, x0 + (.9 if i else .5)), (x0 + (.9 if i else .5), x1)) for x in L.coupe(p, q)[:-1]] + [b]      # XJ : les joints suivent les mêmes facettes que la tôle
    for k, (za, zb) in enumerate(zip(Z, Z[1:])):
        for i, (x0, x1) in enumerate(zip(X, X[1:])):
            ton = 1 + .035 * math.sin(12.9 * i + 78.2 * k * k + g); xm = x0 + (.9 if i else .5)
            for p, q, t in ((x0, xm, ton * .955), (xm, x1, ton)):
                for u, w in ((za, zb),) if haut is None or not za + .2 < haut < zb - .2 else ((za, haut), (haut, zb)):
                    H = haut is not None and (u + w) / 2 > haut
                    J = [(max(p, e0), min(q, e1)) for e0, e1, ez in ajour if u > ez - .1 and max(p, e0) < min(q, e1) - .05]      # le ciel se voit au travers
                    for e0, e1 in J: lames(s, L, e0, e1, u, w)
                    c = [p] + [e for j in J for e in j] + [q]
                    for e0, e1 in zip(c[::2], c[1::2]):
                        if e1 - e0 > .05: bande(s, L, e0, e1, u, w, (HAUT if H else TOLE) * t, "zinc")
            if k % 2 == i % 2 and x1 - x0 > 3: y = x0 + (x1 - x0) * (.38 if k % 4 < 2 else .72); bande(s, L, y, y + .05, za + .03, zb - .03, TOLE * .74, "peint", .04)
        if k: bande(s, L, a, b, za - .03, za + .03, JOINT, "peint", .05, X=XJ)
    bande(s, L, a, b, z1 - .1, z1 + .02, RIVE, "peint", .07, X=XJ)


def lames(s, L, a, b, z0, z1):                                       # tôle ajourée : des lames d'un demi-mètre d'axe en axe, le ciel passe entre elles ; deux faces
    n = max(1, round((b - a) / .5)); p = (b - a) / n
    for i in range(n): u, w = a + p * (i + .09), a + p * (i + .91); bande(s, L, u, w, z0, z1, HAUT, "zinc"); bande(s, L, u, w, z0, z1, HAUT * .7, "peint", -.05, dedans=True)


def boucle(s, P, z, Z, col, m="peint", dedans=False): n = len(P); s.faces([(*p, z) for p in P] + [(*p, Z) for p in P], [((i, i + 1, n + i + 1, n + i) if not dedans else (i + 1, i, n + i, n + i + 1)) for i in range(n - 1)], col, m)


def ecran(s, L, a, b, C, ca, zh, cote, ajour, PROF=6.75):                       # un écran plus haut que la coque : la tôle de l'arc, un retour au décrochement, un retour le long du creux, une peau arrière ; ouvert dessus. PROF : profondeur au décrochement ; cote : 1 si le creux est au début de l'arc
    bardage(s, L, a, b, ZC, zh, ZC - .5, ajour=ajour); Xa = L.coupe(a, b); r = C.p(ca)      # r : la fin du retour, sur le creux
    prof = lambda x: RET + (PROF - RET) * ((x - a) if cote > 0 else (b - x)) / (b - a); arr = [L.p(x, -prof(x)) for x in Xa]; arr[0 if cote > 0 else -1] = r
    pas_ = (a if cote < 0 else b); bout = L.p(pas_); ret = [bout, arr[-1 if cote > 0 else 0]]; ret = ret if cote > 0 else ret[::-1]
    for z0, z1 in zip([ZT - .1, *[z for z in JZ if ZC - .3 < z < zh - .4]], [*[z for z in JZ if ZC - .3 < z < zh - .4], zh]):
        boucle(s, ret, z0, z1, HAUT * 1.12, "zinc")                    # le retour, tourné vers le toit
        Q = arr[::-1]; n = len(Q) - 1                                   # la peau arrière ; au bord du décrochement on voit au travers
        for i, (p, q) in enumerate(zip(Q, Q[1:])): v = bool(ajour) and (i < 2 if cote > 0 else i >= n - 2) and z0 > ZT; [boucle(s, [p + (q - p) * (k + .09) / m - e, p + (q - p) * (k + .91) / m - e], z0, z1, HAUT * c, "zinc", d) for m in (max(1, round(np.linalg.norm(q - p) / .5)),) for k in range(m) for e, c, d in ((0, .98, False), (_nor((p, q)) * .05, .7, True))] if v else [boucle(s, [p, q], z0, z1, HAUT * .98, "zinc"), boucle(s, [p - _nor((p, q)) * .28, q - _nor((p, q)) * .28], z0, z1, HAUT * .7, "peint", True)]
        if z0 > ZT: [s.faces([(*(p + e), z) for z in (z0 - .04, z0 + .04) for p in K], [(j, j + 1, len(K) + j + 1, len(K) + j) for j in range(len(K) - 1)], JOINT * 1.3, "peint") for K, e in ((np.array(ret), .05 * _nor(ret)), (np.array(Q), .05 * _nor(Q)))]
    # face arrière de la tôle, retour du creux, chaperons, ossature au droit des parties ajourées
    for x0, x1 in zip(Xa, Xa[1:]):
        if not any(e0 - .5 < (x0 + x1) / 2 < e1 + .5 for e0, e1, _z in ajour): bande(s, L, x0, x1, ZT, zh, HAUT * .7, "peint", -.3, dedans=True)
        bande_plate(s, L, x0, x1, -.3, .03, zh, RIVE)
    for e0, e1, ez in ajour:
        for x in np.arange(e0 + .1, e1 + .1, 2.2): s.boite((*L.p(x, -.45), max(ez, ZT)), (.1, .1, zh - max(ez, ZT) - .05), ACIER * .8, "peint", rz=math.atan2(*L.n(x)[::-1]), dessous=False)
        for z in [q for q in JZ if ez + .5 < q < zh - .3] + [zh - .2]: s.barre((*L.p(e0, -.45), z), (*L.p(e1, -.45), z), .08, ACIER * .8, "peint")
    for K in (np.array(ret), np.array(arr[::-1])): e = _nor(K); s.faces([(*p, zh) for p in K] + [(*(p - e * .3), zh) for p in K], [(j, j + 1, len(K) + j + 1, len(K) + j) for j in range(len(K) - 1)], RIVE, "peint")
    boucle(s, [p - _nor(ret) * .3 for p in ret], ZT, zh, HAUT * .7, "peint", True)


def _nor(K): t = np.asarray(K[-1], float) - np.asarray(K[0], float); t /= np.linalg.norm(t); return np.array((t[1], -t[0]))


def bande_plate(s, L, a, b, d0, d1, z, col, m="peint", haut=True, pas=3.5): X = L.coupe(a, b, pas); n = len(X); F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]; s.faces([(*L.p(x, d1), z) for x in X] + [(*L.p(x, d0), z) for x in X], F if haut else [f[::-1] for f in F], col, m)      # ruban horizontal


def creux(s, L, bouts, pipe=None):                                   # mur lisse d'un creux, de l'aile à la coque ; bouts : abscisses où la tôle de l'écran revient sur 3,2 m
    a, b = bouts[0] or 0, L.L - (bouts[1] or 0); bande(s, L, a, b, ZA - .6, ZC, LISSE, "peint", pas=2.2); bande_plate(s, L, 0, L.L, -.35, 0, ZC, RIVE); bande(s, L, 0, L.L, ZT, ZC, LISSE * .8, "peint", -.35, dedans=True, pas=2.2)
    for x in np.arange(a + 8, b - 3, 8): bande(s, L, x, x + .05, ZA - .3, ZC - .1, LISSE * .78, "peint", .04)
    if pipe: s.barre((*L.p(pipe, .16), ZA - .4), (*L.p(pipe, .16), ZC - .1), .26, LETTRE, "peint")
    for i, (x0, x1) in enumerate(((0, bouts[0]), (L.L - (bouts[1] or 0), L.L))):
        if not bouts[i]: continue
        Z = [ZA - .6, *[z for z in JZ if ZA < z < ZC - .3], ZC]; [bande(s, L, x0, x1, p, q, TOLE * (1 if k % 2 else .97), "zinc", .06) for k, (p, q) in enumerate(zip(Z, Z[1:]))]; [bande(s, L, x0, x1, z - .04, z + .04, JOINT, "peint", .1) for z in Z[1:-1]]


def retour(s, L, a, b, zh):                                          # le retour de l'écran le long du creux, au-dessus de la coque
    Z = [ZC, *[z for z in JZ if ZC + .3 < z < zh - .4], zh]; [bande(s, L, a, b, p, q, HAUT * 1.12, "zinc", .06) for p, q in zip(Z, Z[1:])]; [bande(s, L, a, b, z - .04, z + .04, JOINT, "peint", .1) for z in Z[1:-1]]; bande(s, L, a, b, ZC, zh, HAUT * .7, "peint", -.3, dedans=True); bande_plate(s, L, a, b, -.3, .06, zh, RIVE)
    x = b if a < 1 else a; e = 1 if a < 1 else -1; p, q = L.p(x, .06), L.p(x, -.3); boucle(s, [p, q] if e > 0 else [q, p], ZC, zh, HAUT, "peint")


def rez(s, L, T, z=ZM, r=.6):                                         # le pied, en retrait sous le bardage. T : (de, à, quoi) ; mur, porte, verre (en retrait, entre des piliers), noir
    for i, (a, b, q) in enumerate(T):
        V_ = [0 <= j < len(T) and T[j][2] in ("verre", "noir") for j in (i - 1, i + 1)]      # pas de joue entre deux travées en retrait
        d = -1.4 if q in ("verre", "noir") else -r
        bande(s, L, a, b, Z0, z, dict(verre=VITRE, noir=FOND).get(q, SOCLE), "verre" if q == "verre" else "beton" if q == "mur" else "peint", d); bande_plate(s, L, a, b, d, .01, z, SOUS, haut=False)
        if d < -r: [boucle(s, [L.p(x, d), L.p(x, -r)][::e], Z0, z, SOCLE * .8) for x, e, v in ((a, -1, V_[0]), (b, 1, V_[1])) if not v]
        if q == "verre":                                             # bandeau clair, montants
            bande(s, L, a, b, z - .55, z, CLAIR, "peint", -1.28); [s.boite((*L.p(x, -1.3), Z0), (.1, .12, z - .5 - Z0), ACIER, "peint", rz=math.atan2(*L.n(x)[::-1]) - math.pi / 2, dessous=False) for x in np.arange(a + 1.35, b - .5, 1.35)]


def pilier(s, L, x, l=.7, z=ZM, col=SOCLE, d=-.55, p=.6): s.boite((*L.p(x, d), Z0), (l, p, z - Z0), col, "beton", rz=math.atan2(*L.n(x)[::-1]) - math.pi / 2, dessous=False)


def porte(s, L, x, l, h, col, d, n=2, hublots=False, cadre=None):     # porte pleine à n battants, vue de face
    s.face(*L.p(x, d), math.atan2(*L.n(x)[::-1])); g = SOL(*L.p(x)); l /= 2
    if cadre is not None: s.cadre(-l - .35, l + .35, g - .4, g + h + .35, .35, .7, .82, cadre, "peint", bas=False)
    s.boite((0, -.03, g - .4), (2 * l, .1, h + .4), col, "peint", dessous=False)
    for k in range(1, n): s.mur(rect(-l + 2 * l * k / n - .03, -l + 2 * l * k / n + .03, g, g + h), (), col * .55, "peint", -.12)
    if hublots: [s.mur(G.poly(e * l * .5, g + 1.55, .17, 8), (), FOND, "peint", -.12) for e in (-1, 1)]
    s.fin()


# -- le nom, en lettres simples posées sur la tôle : contours en mètres, ligne de base à 70,2
GL = dict(z=(1.95, [[(0, 4.35), (1.75, 4.35), (1.75, 3.7), (.78, .72), (1.85, .72), (1.85, 0), (0, 0), (0, .65), (.97, 3.63), (0, 3.63)]]),
    e=(2.1, [[(.3, 0), (1.6, 0), (1.9, .3), (1.9, 1.55), (1.27, 1.55), (1.27, .65), (.63, .65), (.63, 2.), (1.9, 2.), (1.9, 4.05), (1.6, 4.35), (.3, 4.35), (0, 4.05), (0, .3)], [(.63, 2.6), (.63, 3.72), (1.27, 3.72), (1.27, 2.6)]]),
    n=(2.35, [[(0, 0), (.68, 0), (.68, 3.65), (1.42, 3.65), (1.42, 0), (2.1, 0), (2.1, 4.05), (1.8, 4.35), (0, 4.35)]]), i=(1.0, [[(0, 0), (.75, 0), (.75, 3.4), (0, 3.4)]]),
    t=(2.35, [[(.45, 0), (1.8, 0), (2.1, .3), (2.1, 1.6), (1.46, 1.6), (1.46, .65), (.8, .65), (.8, 3.55), (2.05, 3.55), (2.05, 4.1), (.8, 4.1), (.8, 4.95), (.15, 4.95), (.15, 4.1), (-.1, 4.1), (-.1, 3.55), (.15, 3.55), (.15, .3)]]),
    h=(1.95, [[(0, 0), (.65, 0), (.65, 3.65), (1.3, 3.65), (1.3, -1.5), (1.95, -1.5), (1.95, 4.05), (1.65, 4.35), (.65, 4.35), (.65, 4.95), (0, 4.95)]]))
P_ = dict(n="g d h", a="h d m b1", t="g+ b h", e="g h d2 m b", s="h g2 m d1 b", m="g d h c", r="g h", o="g d h b", p="g- d h b", l="g+")      # petites lettres : g, d les jambages, h, m, b les barres


def nom(s):
    x = 4.8
    for k, c in enumerate("zénith"):
        l, K = GL["e" if c == "é" else c]; s.face(*S_.p(x + l / 2, 0), math.atan2(*S_.n(x + l / 2)[::-1])); K = [[(a - l / 2, 70.2 + z) for a, z in t] for t in K]
        K2 = [K] if c not in "éi" else [K, [[(a - l / 2, 70.2 + z) for a, z in ([(.75, 4.6), (1.3, 4.6), (2., 5.35), (1.2, 5.35)] if c == "é" else rect(0, .75, 3.7, 4.35))]]]
        for t in K2: s.mur(t[0], t[1:], LETTRE, "peint", -.14); [s.ruban(q + q[:1], 0, q + q[:1], -.14, LETTRE * .8, "peint") for q in (u if _aire(u) > 0 else u[::-1] for u in t[:1])]; [s.ruban(q + q[:1], -.14, q + q[:1], 0, LETTRE * .8, "peint") for q in (u if _aire(u) > 0 else u[::-1] for u in t[1:])]
        s.fin(); x += l
    x = 4.8; h, w, e = 1.2, .6, .19
    for c in "nantes métropole":
        if c == " ": x += .36; continue
        l = 1. if c == "m" else .4 if c == "l" else .46 if c in "tr" else w; s.face(*S_.p(x + l / 2, 0), math.atan2(*S_.n(x + l / 2)[::-1])); f = 0 if c in "tr" else e; g = lambda a, b, z0, z1: s.mur(rect(a - l / 2, b - l / 2, 68.6 + z0, 68.6 + z1), (), LETTRE, "peint", -.1)
        for t in P_["e" if c == "é" else c].split(): dict(g=lambda: g(0, e, 0, h), d=lambda: g(l - e, l, 0, h), h=lambda: g(e, l - f, h - .2, h), m=lambda: g(e, l - e, .5, .66), b=lambda: g(e, l - f, 0, .2), b1=lambda: (g(0, e, 0, .66), g(e, l - e, 0, .2)), d2=lambda: g(l - e, l, .5, h), d1=lambda: g(l - e, l, 0, .66), g2=lambda: g(0, e, .5, h), c=lambda: g(l / 2 - e / 2, l / 2 + e / 2, 0, h - .2), **{"g+": lambda: g(0, e, 0, h + .16), "g-": lambda: g(0, e, -.12, h)})[t]()
        if c == "é": g(.2, .42, h + .06, h + .2)
        s.fin(); x += (1. if c == "m" else .24 if c == "l" else .46 if c in "tr" else w) + .13


def coque(s):
    # l'arc du sud : écran jusqu'au décrochement, partie basse, écran de l'est
    bardage(s, S_, 0, S1, ZM, ZC, 67.4); bardage(s, S_, S1, E0, ZM, ZC - .85, 68.6); bardage(s, S_, E0, S_.L, ZM, ZC, 68.5); bardage(s, N_, 0, N1, ZM, ZC, 68.5); bardage(s, N_, N1, N2, ZM, ZC - .85, 68.6, g=5); bardage(s, N_, N2, N_.L, ZM, ZC, 68.5, g=7)
    for L, a, b in ((S_, S1, E0), (N_, N1, N2)):                    # garde-corps ajouré en haut de la partie basse
        bande(s, L, a, b, ZC - .83, ZC - .08, AJOUR, "vitrage", -.02); [s.barre((*L.p(p, -.02), ZC - .04), (*L.p(q, -.02), ZC - .04), .1, JOINT, "peint") for X in (L.coupe(a, b),) for p, q in zip(X, X[1:])]; [s.boite((*L.p(x, -.1), ZT - .1), (.07, .07, ZC - ZT), JOINT * 1.4, "peint", dessous=False) for x in np.arange(a + 1.1, b, 3.35)]
        bande(s, L, a, b, ZT - .1, ZC - .85, HAUT * .7, "peint", -.3, dedans=True); bande_plate(s, L, a, b, -.3, .07, ZC - .85, RIVE)
    ecran(s, S_, 0, S1, CO, CO.L - RET, ZS, 1, ((34.2, 40.7, ZC),), 4.35); ecran(s, S_, E0, S_.L, CE, RET, ZE, -1, ((107.3, 113.4, ZC),)); ecran(s, N_, 0, N1, CE, CE.L - RET, ZN, 1, ((2.4, 13.6, ZC),)); ecran(s, N_, N2, N_.L, CO, RET, ZO, -1, ())
    retour(s, CO, CO.L - RET, CO.L, ZS); retour(s, CE, 0, RET, ZE); retour(s, CE, CE.L - RET, CE.L, ZN); retour(s, CO, 0, RET, ZO)
    creux(s, CO, (3.2, 3.2), CO.L - 41.7); creux(s, CE, (3.2, 3.2))
    T = [tuple(L.p(x, -.1)) for L in (S_, CE, N_, CO) for x in L.coupe(0, L.L)[:-1]]; s.dalle([(*p, ZT) for p in T], TOIT, "beton")      # le toit


def pied(s):
    rez(s, S_, [*[q for k in range(6) for q in ((6.74 * k, 6.74 * k + 1.35, "noir"), (6.74 * k + 1.35, 6.74 * k + 6.74, "mur"))], *[(40.44 + 6.75 * k, 47.19 + 6.75 * k, "verre") for k in range(7)], (87.69, S_.L, "mur")])      # une travée tous les 6,74 m : un renfoncement sombre, puis un mur ou des portes
    for x in (2.5, 5.2, 15.6, 18.2): porte(s, S_, x, 1.9, 2.15, CLAIR, -.6, 2, True, ACIER)
    for k in range(8): pilier(s, S_, 40.44 + 6.75 * k, .75, col=LISSE)
    for a, b in ((89, 91.3), (99, 103.2), (108.2, 113), (122, 126.5), (135, 137)): bande(s, S_, a, b, 49.2, 51.5, FOND, "peint", -.55)      # ouvertures sombres du pied est, à demi cachées par le talus
    # l'arc du nord : le quai des décors, ses portes bleues plus hautes que le pied du bardage
    rez(s, N_, [(0, N_.L, "mur")]); [pilier(s, N_, x, .55) for x in (2.8, 11.9, 19., 26.2, 33.6, 39.4, 45.6, 55.)]
    for x, l, h, n in ((5.7, 2.4, 3.8, 1), (9.2, 3.4, 3.8, 2), (29.9, 5.4, 5.1, 1), (50.6, 4.7, 4.9, 3)): porte(s, N_, x, l, h, BLEU, .1, n, cadre=SOCLE * .8)
    # les deux ailes, basses, bardées comme la coque
    a = WO.L; rez(s, WO, [(0, 5.8, "mur"), (5.8, a - 36, "verre"), (a - 36, a - 6.5, "mur"), (a - 6.5, a - 4.3, "noir"), (a - 4.3, a, "mur")]); rez(s, WE, [(0, WE.L, "mur")])
    for L, g in ((WO, 1), (WE, 2)): bardage(s, L, 0, L.L, ZM, ZA, g=g)
    for p, q, c in ((a - 35.2, a - 19., lin((138, 147, 152))), (a - 6.6, a - 2.2, lin((176, 180, 178)))):            # fenêtres devinées derrière la tôle de l'aile ouest
        bande(s, WO, p, q, 54.57, 56.33, c, "peint", .1); [bande(s, WO, x, x + .08, 54.57, 56.33, TOLE * .8, "peint", .14) for x in np.linspace(p, q, max(3, round((q - p) / 1.35) + 1))]
    for L, C, H in ((WO, CO, COUR_O), (WE, CE, COUR_E)):              # leur toit, percé d'une courette
        P = [tuple(L.p(x, -.05)) for x in L.coupe(0, L.L)] + [tuple(C.p(x, -.2)) for x in C.coupe(0, C.L)[::-1]][1:-1]; I = [tuple(q) for q in decale(H if _aire(H) > 0 else H[::-1], -.25)]; s.dalle([(*p, ZA - .4) for p in P], TOIT, "beton", [[(*p, ZA - .4) for p in I]]); boucle(s, I[::-1] + I[-1:], Z0, ZA - .4, LISSE); bande(s, L, 0, L.L, ZA - .4, ZA, HAUT * .8, "peint", -.3, dedans=True); bande_plate(s, L, 0, L.L, -.3, .07, ZA, RIVE)


def _aire(P): x, y = np.asarray(P).T; return ((x * np.roll(y, -1) - np.roll(x, -1) * y).sum()) / 2


def auvent(s):
    X, I = Ligne(AUV_X, 3), Ligne(AUV_I, 3); n = 21; A_ = [X.p(x) for x in np.linspace(0, X.L, n)]; B_ = [I.p(x) for x in np.linspace(0, I.L, n)]; zx, zi, e = 53.05, 52.8, .26      # rive basse vers le bâtiment
    f = lambda P, z: [(*p, z) for p in P]; s.lame(f(A_, zx), f(B_, zi), RIVE * .9, "zinc"); s.lame(f(B_, zi - .16), f(A_, zx - .16), SOUS, "peint"); s.lame(f(A_, zx - e), f(A_, zx), RIVE * 1.15, "peint"); s.lame(f(B_[::-1], zi - e), f(B_[::-1], zi), RIVE, "peint")
    for p, q, c in ((B_[0], A_[0], 1.25), (A_[-1], B_[-1], 1.)): s.faces([(*p, (zi if p is B_[0] else zx) - e), (*q, (zx if p is B_[0] else zi) - e), (*q, zx if p is B_[0] else zi), (*p, zi if p is B_[0] else zx)], [(0, 1, 2, 3)], RIVE * c, "peint")
    for p, q in zip(A_[1:-1], B_[1:-1]): s.poutre((*(p + (q - p) * .03), zx - .25), (*(p + (q - p) * .97), zi - .25), .16, SOUS * 1.5, "peint", .18, bouts=True)      # solives
    for t in (.24, .55, .86): K = [p + (q - p) * t for p, q in zip(A_, B_)]; z = zx + (zi - zx) * t - .5; [s.poutre((*p, z), (*q, z), .16, SOUS * .8, "peint", .3, bouts=i in (0, n - 2)) for i, (p, q) in enumerate(zip(K, K[1:]))]
    for x, d in ((6.4, -5.), (18.6, -2.), *((23.2 + 7.88 * k, -2.3) for k in range(5)), *((x, -8.8) for x in (7.3, 15.4, 23.2, 31.1, 38.9, 46.8))):      # poteaux
        w = X.n(x); s.boite((*X.p(x, d), Z0), (.24, .24, zx + .5 * d / 9 - .45 - Z0), ACIER, "peint", rz=math.atan2(w[1], w[0]), dessous=False)
    # la billetterie : un bloc clair, des guichets sur la face ouest, éclairée le soir sur la photo 08
    s.etages([(Z0, GUICHET), (52.3, GUICHET)], LISSE * .92, "beton", (False, True)); a, b = GUICHET[3], GUICHET[0]; m = (a + b) / 2; t = (b - a) / np.linalg.norm(b - a); s.face(*m, math.atan2(-t[0], t[1]))
    for x in np.arange(-2., 2.1, 1.): s.boite((x, -.04, 49.95), (.62, .1, 1.05), CLAIR, "peint"); s.mur(rect(x - .22, x + .22, 50.05, 50.9), (), VITRE, "verre", -.13)
    s.fin()


def cloture(s):                                                      # poteaux clairs de 3,1 m tous les 2 m, deux lisses
    for P in CLOTURE:
        L = Ligne(P); L.P = P; X = [x for a, b in zip(L.D, L.D[1:]) for x in np.linspace(a, b, max(1, round((b - a) / 2.05)) + 1)[:-1]] + [L.L]
        for x in X: s.boite((*L.p(x), SOL(*L.p(x)) - .5), (.12, .12, 3.6), CLAIR * .9, "peint", dessous=False)
        for x, y in zip(X, X[1:]): p, q = L.p(x), L.p(y); [s.barre((*p, SOL(*p) + z), (*q, SOL(*q) + z), .05, ACIER, "peint") for z in (.15, 2.95)]


def fait(): s = V.Bat("zenith", *O, 0., SOL); coque(s); nom(s); pied(s); auvent(s); cloture(s); return [s]


FICHE = {"zenith": dict(masque=["BATIMENT0000000" + c for c in ("303201319", "303211124", "303201320", "303201185", "303201187")], source="Tracé de la salle, des deux ailes, de l'auvent et de la billetterie : BD TOPO de l'IGN. Hauteurs (coque à 21 m du sol, écrans jusqu'à 29 m), longueur des quatre écrans, joints du bardage, portes, auvent, place et taille du nom : mesurés sur onze panoramas Panoramax de juillet et août 2026 et sur une photo de Wikimedia Commons prise du sud en février 2024, recalés sur l'emprise ; à 0,5 m près (1 m pour l'écran du nord-ouest), sans relevé LiDAR. Photos consultées et non reprises. Supposé, non mesuré : le toit et le dessus des écrans, l'étendue et le dessin des parties ajourées, le détail du creux et de l'aile du nord-est, vus de loin et complétés à l'image de l'ouest, le fond des deux courettes, le pied du bâtiment à l'est, le nombre exact des portes et des vitrages du pied, les poteaux intérieurs de l'auvent, le tracé de la clôture au-delà de l'entrée. Manquent : les barrières et les panneaux mobiles de l'entrée, les mâts d'éclairage, la clôture du bord de la route.")}
