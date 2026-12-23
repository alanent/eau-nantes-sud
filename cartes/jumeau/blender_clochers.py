"""Trois édifices du centre : l'église Saint-Clément et sa flèche de 79 m, la chapelle de l'Hôtel-Dieu et l'église Saint-Similien, modelées d'après le LiDAR (cotes), la photo aérienne et les photos de rue (forme, baies, teintes) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_clochers.py -- [clement|hoteldieu|similien...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_clochers.glb, repère « île », Y vers le haut, et emblemes_clochers.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py, blender_centre.py, blender_reze.py et blender_anneau.py : chaque bâtiment a son repère (u de la façade vers le chevet, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
Saint-Clément est en travaux : l'échafaudage que le vol de 2024 a vu autour de la tour et de la façade (tablier à 53,7 m, plateau à 46,2 m) n'est pas modelé.
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/clochers_essai.glb ; « tout » les fait tous au même endroit. CLOCHERS_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, time
import bpy, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_anneau as A
Z, C, G = A.Z, A.C, A.G; B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, decale, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.decale, G.COPIES, G.MODELES
FEN, OPAQUES, massif, murs = C.FEN, C.OPAQUES, G.massif, A.murs
T, T_S, T_G, NOIR, VIT, ZINC = lin((224, 212, 190)), lin((198, 184, 160)), lin((160, 150, 132)), lin((40, 38, 38)), Z.VIT, lin((150, 156, 158)); ARD, ARD_G = lin((112, 117, 124)), lin((104, 112, 114)); ROUGE = lin((124, 52, 48))
SCH, SCH_S, BLANC = lin((196, 178, 146)), lin((142, 124, 102)), lin((226, 220, 206)); SIM, SIM_C, CAL, CUIV = lin((160, 131, 105)), lin((182, 170, 150)), lin((184, 170, 146)), lin((126, 158, 146)); BET, BET_S, BET_C, TOIT = lin((186, 181, 170)), lin((150, 146, 137)), lin((204, 199, 188)), lin((132, 138, 128))
# baies : demi-largeur, naissance, sommet, ébrasement, profondeur, lancettes, dessin du tympan, cordon ; hauteurs comptées de l'appui
G.BAIES.update(ck_bas=(.72, 2.6, 3.9, .24, .4, 1, "", 1), ck_jumelle=(.42, 1.7, 2.3, .12, .3, 1, "", 0), ck_carree=(.42, 1.75, 1.95, .1, .3, 1, "", 0), ck_haute=(1.25, 2.6, 4.7, .3, .45, 2, "oeil", 0), ck_grande=(1.45, 5.8, 8.3, .4, .6, 2, "oeil", 0), ck_tour=(.75, 3.6, 4.9, .3, .6, 1, "abat", 0), ck_beffroi=(.95, 9.2, 11.6, .55, 1.1, 1, "abat", 0),
               ck_chap=(1.0, 3.4, 5.0, .3, .45, 2, "oeil", 1), ck_aile=(1.45, 2.4, 4.7, .3, .45, 3, "oeil", 0), ck_clair=(1.45, 1.9, 4.3, .3, .45, 3, "oeil", 0), ck_triple=(.85, 5.6, 7.0, .28, .5, 2, "oeil", 0), ck_fente=(.17, 1.0, 1.05, .08, .3, 1, "", 0))
MODELES.update({k: G.fenetre for k in G.BAIES if k[:3] == "ck_"}); OPAQUES.update({k: 1 for k in G.BAIES if k[:3] == "ck_"})


# ---- outils
class Bat(C.Bat):
    def arcboutant(s, r0, z0, r1, z1, ep=.7, h0=2.4, h1=.9, col=T_S):    # celui de blender_eglises.py, toutes les faces tournées vers l'extérieur
        X = np.linspace(r0, r1, 5); H = np.linspace(z0, z1, 5); q = np.linspace(1, 0, 5); K = H - h1 - (h0 - h1) * q ** 2 * .9; K[-1] -= h1 * .7; n = 5
        for e in (1, -1): s.faces([(x, e * ep / 2, z) for Y in (H, K) for x, z in zip(X, Y)], [(j, j + 1, n + j + 1, n + j)[::e] for j in range(n - 1)], col, "tuffeau")
        s.faces([(x, e * ep / 2, z) for x, z in zip(X, K) for e in (1, -1)], [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1)[::-1] for j in range(n - 1)], col * .7, "orne"); w, d = ep / 2 + .1, .22
        s.faces([(r0, w, z0 - d), (r1, w, z1 - d), (r1, w, z1), (r0, w, z0), (r0, 0, z0 + .18), (r1, 0, z1 + .18), (r0, -w, z0), (r1, -w, z1), (r0, -w, z0 - d), (r1, -w, z1 - d)], [(3, 2, 1, 0), (4, 5, 2, 3), (6, 7, 5, 4), (8, 9, 7, 6), (0, 1, 9, 8)], col, "orne")


def nappe(s, bord, dedans=(), aretes=(), col=ARD, m="ardoise"):       # toit tendu sur des points cotés (u, v, z) : contour, points intérieurs, arêtes imposées (indices, contour d'abord)
    P = [*bord, *dedans]; n = len(bord); V, _, F, O, _, _ = delaunay_2d_cdt([Vector(p[:2]) for p in P], list(aretes), [list(range(n))], 1, 1e-4); Q = np.array([(*v, P[o[0]][2]) if o else (*v, 0) for v, o in zip(V, O)])
    for f in F: a, b, c = (Q[i] for i in f); s.pan([a, b, c] if (b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0] > 0 else [a, c, b], col, m)


def lucarne(s, z, l=.8, h=2.4, p=1.7, col=T_S):                      # petite lucarne de pierre posée au bas du comble, vue de face
    s.mur([(-l, z), (l, z), (l, z + h * .5), (0, z + h), (-l, z + h * .5)], [contour(.42, z + .25, z + h * .42, z + h * .6, 0, 2)], col, "orne"); s.mur(contour(.42, z + .25, z + h * .42, z + h * .6, 0, 2), (), NOIR, "orne", .15)
    for e in (1, -1): s.faces([(e * (l + .1), -.1, z + h * .45), (0, -.1, z + h + .08), (0, p, z + h + .08), (e * (l + .1), p, z + h * .45)], [(0, 1, 2, 3)[::-e]], ARD, "ardoise"); s.faces([(e * l, 0, z), (e * l, p, z), (e * l, p, z + h * .5), (e * l, 0, z + h * .5)], [(0, 1, 2, 3)[::e]], ARD, "ardoise")


def renfonce(s, a, z0, sp, t, p, col, m, fond, mf, d=.5, trous=(), x=0., n=6):   # arc en retrait : ébrasement à deux ressauts puis fond muré ; rend le contour à percer
    K = lambda q: [(x + u, z) for u, z in contour(a, z0, sp, t, q, n)]; R = ((d, 0), (d * .55, p * .1), (d * .55, p * .45), (d * .15, p * .55), (0, p)); [s.ruban(K(q), y, K(r), w, col * (1 - .04 * i), "orne") for i, ((q, y), (r, w)) in enumerate(zip(R, R[1:]))]; s.mur(K(0), trous, fond, mf, p); s.nervure([(x + u, z) for u, z in arc(a, sp, t, d + .14, n)], .26, 0, .2, T_S); return K(d)


def tourelle(s, u, v, r, z0, z1, zt, col=T, m="tuffeau", h=(0, 0), k=.7, haut=T):   # tourelle à huit pans : corniche, baies aveugles sur chaque pan, flèche à crochets
    O = poly(u, v, r, 8, pi / 8); s.etages([(z0, O), (z1, O)], col, m); s.larmier(O, z1 + .2, .2, .4, fin=True); G.fleche_octogone(s, u, v, z1 + .15, zt - .35, r * 1.02, haut, "tuffeau", 4, k=k); s.copie("fleuron", (u, v, zt - .9), 0, (.55, .55, .9))
    if h[1]:
        for t in range(8): f = t * pi / 4; q = r * cos(pi / 8); s.face(u + q * cos(f), v + q * sin(f), f); w = r * sin(pi / 8) * .55; K = contour(w, h[0], h[1] - w * 1.6, h[1], 0, 2); s.mur(K, (), NOIR, "orne", -.02); s.nervure(contour(w, h[0], h[1] - w * 1.6, h[1], .06, 2), .12, 0, .1, haut); s.fin()


def gable_toit(s, b, zb, ze, zf, J=(), col=SCH_S, m="moellon", d=.4):  # pignon débordant d'un petit corps : mur, rampants de pierre, amortissement
    s.mur([(-b, zb), (b, zb), (b, ze), (0, zf), (-b, ze)], J, col, m); s.faces([(x, d + .1, z) for x, z in ((-b, ze), (0, zf), (b, ze), (b, ze - 2.5), (-b, ze - 2.5))], [(0, 1, 2, 3, 4)], col, m)
    for e in (1, -1): q = [(e * (b + .15), -.12, ze), (0, -.12, zf + .15), (0, d + .1, zf + .15), (e * (b + .15), d + .1, ze), (e * (b + .15), -.12, ze - .35), (0, -.12, zf - .25)]; s.faces(q, [(0, 1, 2, 3), (4, 5, 1, 0)] if e < 0 else [(3, 2, 1, 0), (0, 1, 5, 4)], T_S, "orne")


# ---- Saint-Clément : origine à la croisée, u vers le chevet (sud-est), v vers le nord-est
SOL_K = G.sol((-45, -40, -35, -30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 35), (-24, -19, -14, -7, 0, 7, 14, 20), ((20.7, 20.6, 20.5, 20.4, 20.4, 20.3, 20.2, 20.2, 20.1, 20, 19.9, 19.8, 19.8, 19.7, 19.6, 19.5, 19.5), (20.8, 20.6, 20.6, 20.5, 20.4, 20.3, 20.3, 20.2, 20.1, 20, 19.9, 19.8, 19.8, 19.7, 19.6, 19.6, 19.5), (21, 21, 21.1, 20.9, 20.7, 20.4, 20.4, 20.4, 20.2, 20.2, 20, 20, 20.1, 20.1, 20.3, 19.9, 20.1), (21.2, 21.8, 21.4, 21.1, 20.9, 20.6, 20.6, 20.5, 20.4, 20.4, 20.3, 20.3, 20.3, 20.4, 20.5, 20.2, 20.4), (21.2, 21.8, 21.6, 21.2, 21, 20.9, 20.8, 20.7, 20.7, 20.6, 20.5, 20.5, 20.6, 20.7, 20.8, 20.4, 20.7),
              (21.2, 21.8, 21.6, 21.5, 21.2, 21.1, 21, 20.9, 20.9, 20.9, 20.8, 20.8, 20.9, 20.9, 20.9, 20.6, 20.9), (21.2, 21.4, 21.3, 21.3, 21.2, 21.2, 21.1, 21.1, 21.1, 21.1, 21, 20.9, 20.9, 20.9, 20.8, 20.6, 20.8), (21.4, 21.3, 21.5, 21.4, 21.6, 21.6, 21.3, 21.1, 21.1, 21.1, 21, 21, 20.9, 20.9, 20.8, 20.8, 20.6)))
FK, ZE = 53.1, 46.2                                                  # faîte et gouttière des grands combles


def k_tour(s):                                                       # tour-porche au milieu de la façade : étage carré, beffroi à huit pans et quatre tourelles, flèche de pierre jusqu'à 101 m
    c, W = -33.15, 5.5; P = rect(c - W, c + W, -W, W); zb = 20.7
    s.face(c - W, 0, "o"); A.portail(s, -W, W, zb, 34.5, 21.6, 1.7, 27.2, 30.2, 26.6, 1.5, 1.4, 4, col=T_S, porte=ROUGE); G.gable(s, 3.1, 28.6, 34.2, -.02, .25, fleur=1., trou=False, crochets=5, sous=arc(1.7, 27.2, 30.2, 1.4, 5)); s.mur(rect(-W, W, 34.5, 49.8), [A.rose(s, 39.4, 2.5, 10, col=T_S)] + [s.baie("ck_tour", x, 43.6) for x in (-1.6, 1.6)], T_S); s.bandeau(-W, W, 34.6, .25, .45); s.bandeau(-W, W, 43.1, .16, .3); s.fin()
    for u, v, w in ((c, W, "n"), (c, -W, "s"), (c + W, 0, "e")): s.face(u, v, w); s.mur(rect(-W, W, 33.5, 49.8), [s.baie("ck_tour", x, 42.6) for x in (-1.6, 1.6)] if w != "e" else (), T_S); s.fin()
    s.larmier(P, 49.9, .35, .6, fin=True); O = lambda r: poly(c, 0, r / cos(pi / 8), 8, pi / 8); K = lambda r: [(c + x, y) for x, y in ((r, r), (0, r), (-r, r), (-r, 0), (-r, -r), (0, -r), (r, -r), (r, 0))][::-1]
    s.etages([(49.9, P), (52.2, decale(P, -.7)), (53.4, decale(P, -.75))], T_S, bouts=(False, True))
    for a in range(4):                                               # gâble au pied du beffroi, au milieu de chaque face, et pinacles d'angle
        t = a * pi / 2; s.dans((c, 0, 0), t); s.face(W - .75, 0, 0.); s.mur([(-2.6, 50.), (2.6, 50.), (0, 53.9)], (), T_S, "tuffeau", -.45); s.faces([(-2.7, -.6, 50.), (0, -.6, 54.), (0, .3, 54.), (-2.7, .3, 50.), (2.7, -.6, 50.), (2.7, .3, 50.)], [(0, 1, 2, 3), (5, 2, 1, 4)], T_G, "orne"); s.fin(); s.pinacle(W - .55, W - .55, 50., 4.4, 1.); s.fin()
    s.etages([(53.3, O(2.95)), (69.2, O(2.95))], T_S); s.etages([(68.9, O(4.1)), (69.15, O(4.3)), (69.4, O(4.3)), (69.9, O(3.95))], T_G, "orne")
    for a in range(4):
        t = a * pi / 2; s.dans((c, 0, 0), t); s.face(4.62, 0, 0.); s.mur(rect(-2.05, 2.05, 53.3, 69.2), [s.baie("ck_beffroi", 0, 56.6)], T); s.mur([(-2.05, 69.2), (2.05, 69.2), (0, 72.35)], (), T, "tuffeau")
        for e in (1, -1): s.faces([(e * 2.05, 0, 53.3), (e * 2.05, .75, 53.3), (e * 2.05, .75, 69.2), (e * 2.05, 0, 69.2)], [(0, 1, 2, 3)[::e]], T_S, "tuffeau"); s.faces([(e * 2.2, -.2, 69.), (0, -.2, 72.5), (0, 1.2, 72.5), (e * 2.2, 1.2, 69.)], [(0, 1, 2, 3)[::-e]], T_G, "orne"); [s.nervure([(e * x, 54.), (e * x, 68.)], .2, 0, .18, T_S) for x in (1.45, 1.8)]
        s.copie("fleuron", (0, .1, 72.2), 0, (.6, .6, .8)); s.nervure(arc(.95, 65.8, 68.2, .75, 5), .24, 0, .2, T_G); s.fin()
        # tourelle d'angle ajourée : base élargie à petits pinacles, faisceau de colonnettes, flèche jusqu'à 75,4 m
        q = 3.5; s.etages([(53.3, poly(q, q, 1.95, 8, pi / 8)), (59.3, poly(q, q, 1.85, 8, pi / 8)), (59.7, poly(q, q, 1.45, 8, pi / 8)), (69.2, poly(q, q, 1.4, 8, pi / 8)), (69.5, poly(q, q, 1.6, 8, pi / 8)), (69.8, poly(q, q, 1.25, 8, pi / 8))], T_S)
        for x, y in ((q + 1.45, q - .75), (q - .75, q + 1.45), (q + 1.1, q + 1.1)): s.boite((x, y, 53.3), (.6, .6, 13.4), T_S, "orne", dessous=False); s.pinacle(x, y, 66.6, 3.1, .85); s.pinacle(x + .25 * (x > q + 1), y + .25 * (y > q + 1), 56., 4.6, .75)
        for j in range(-1, 4): f = j * pi / 4; w = 1.4 * cos(pi / 8); s.face(q + w * cos(f), q + w * sin(f), f); s.mur(contour(.3, 60.4, 67.6, 68.3, 0, 2), (), NOIR, "orne", -.03); s.fin()
        G.fleche_octogone(s, q, q, 69.75, 75.2, 1.15, T_S, "tuffeau", 3, k=.7); s.copie("fleuron", (q, q, 74.7), 0, (.5, .5, .75)); s.fin()
    R = lambda z: (101.3 - z) * .1255 / cos(pi / 8); G.fleche_octogone(s, c, 0, 69.6, 100.6, R(69.6), T_S, "tuffeau", 12, k=.62); s.copie("fleuron", (c, 0, 99.7), 0, (.7, .7, 1.2)); s.poutre((c, 0, 100.6), (c, 0, 102.), .08, NOIR, "peint")
    for a in range(8):                                               # petites ouvertures rondes semées sur les pans
        t = a * pi / 4
        for z in (74.5, 79., 83.5, 88.) if a % 2 == 0 else (76.8, 81.3, 85.8): r = (101.3 - z) * .1255; s.face(c + r * cos(t), r * sin(t), t); s.dans((0, 0, z), rx=-.125); s.mur(poly(0, 0, .2, 6), (), NOIR, "orne", -.03); s.nervure(poly(0, 0, .28, 6), .13, -.0, .08, T_G, ferme=True); s.fin(); s.fin()


def k_flanc(s, e):                                                   # un côté de l'église, v > 0 ; e : 1 côté nord-est, -1 côté rue (sud-ouest)
    nu = 13.15; pied = lambda a, b: G.pied(s, (a, e * 14), (b, e * 14))
    # -- haut de la nef et du chœur : corniche-chéneau, fenêtres hautes
    U = (-27.6, -20.25, -12.45, -5.4); V = (5.4, 12.4, 13.7)
    for a, b in (*zip(U, U[1:]), *zip(V, V[1:])): L, u = (b - a) / 2, (a + b) / 2; s.face(u, 5.05, "n"); s.mur(rect(-L, L, 36.4, 45.8), [s.baie("ck_haute", 0, 40.)] if L > 2 else (), SCH, "moellon"); s.bandeau(-L, L, ZE, .5, .7, col=T_S); s.fin()
    for u in (-5.22, 5.22): s.face(u, 5.05, "n"); s.mur(rect(-.2, .2, 36.4, 45.8), (), SCH, "moellon"); s.fin()
    s.faces([(-27.6, 5.6, ZE), (13.7, 5.6, ZE), (13.7, 4.65, ZE + .05), (-27.6, 4.65, ZE + .05)], [(0, 1, 2, 3)], ZINC, "zinc")
    # -- bas-côtés : chaque travée sous son petit comble en croupe
    for a, b, c in ((-27.6, -20.25, -23.95), (-20.25, -12.45, -16.25), (-12.45, -5.05, -8.7), (5.05, 12.4, 8.7)):
        f, y0, n0 = 37.2, 5.05, e > 0 and a > 0; p = lambda v: 37.5 - .5 * (v - y0); R0, R1 = (c, 5.65, f), (c, 10.45 if n0 else 10.7, f); w = 2.65
        for g, m in ((1, b), (-1, a)):                               # appentis adossé au vaisseau, croupe en travers posée dessus, chéneau
            F0, F1 = (c + g * w, 10.2, 34.92), (c + g * w, 10.5 if n0 else 12.6, 34.9); d = lambda V: V if g > 0 else V[::-1]
            s.pan(d([R0, F0, F1, R1]), ARD); s.pan(d([(m, y0, 37.5), (m, 10.2, 34.92), F0, R0, (c, y0, 37.5)]), ARD); s.pan(d([(m, 10.2, 34.92), (m, 12.65, 34.88), (c + g * w, 12.65, 34.88), F0]), ZINC, "zinc")
        s.pan([(c + w, F1[1], 34.9), (c - w, F1[1], 34.9), R1], ARD)
        if n0: s.pan([(c + w, 10.45, 34.9), (c + w, 12.65, 34.6), (c - w, 12.65, 34.6), (c - w, 10.45, 34.9)], ZINC, "zinc")
        s.poutre(R0, R1, .16, ZINC, "zinc"); d = 12.65; s.faces([(a, 13.75, 34.3), (b, 13.75, 34.3), (b, d, 34.6), (a, d, 34.6)], [(1, 0, 3, 2)], ZINC, "zinc")
        L, u = (b - a) / 2, (a + b) / 2; zb = pied(a, b); s.face(u, nu, "n"); x = u - c; J = [s.baie("ck_bas", x, 28.4)] + ([s.baie("ck_jumelle", x + k, 24.6) for k in (-.55, .55)] if e > 0 and a > 0 else []); s.mur(rect(-L, L, zb, 34.2), J, SCH, "moellon"); s.bandeau(-L, L, 34.42, .55, .5, col=T_S); s.mur(rect(-L, L, zb, 23.4), (), T_S, "tuffeau", -.12); s.bandeau(-L, L, 23.4, .12, .2, -.0, T_S)
        for p, q in ((-L, x - 1.1), (x + 1.1, L)): s.bandeau(p, q, 30.6, .12, .25, col=T_S)
        s.fin()
    # -- contreforts à pinacle et arcs-boutants
    for u in (-20.25, -12.45, 12.4):
        zb = G.pied(s, (u, e * 14.5)); massif(s, [(zb, None), (24., rect(u - .75, u + .75, 12.8, 14.35)), (33., rect(u - .62, u + .62, 12.6, 14.1)), (39., rect(u - .55, u + .55, 10.7, 14.))], (), T); s.pinacle(u, 13.4, 38.9, 2.55, 1.15); s.dans((u, 0, 0), pi / 2); s.arcboutant(5.1, 42.15, 10.8, 38.8, ep=.7, h0=1.5, h1=.8); s.fin()
    for u in (-28.35,): massif(s, [(G.pied(s, (u, e * 14.5)), None), (33., rect(u - .7, u + .7, 12.6, 14.9)), (39.4, rect(u - .6, u + .6, 11.3, 14.6))], (), T); s.pinacle(u, 13.8, 39.3, 2.2, 1.15)
    # -- croisillon à pans : trois grandes baies, contreforts d'angle à pinacle, corniche, comble en croupe
    y1 = 15.05; Q = [(5.05, 5.05), (5.05, 11.3), (2.5, y1), (-2.5, y1), (-5.05, 11.3), (-5.05, 5.05)]
    for k, (a, b) in enumerate(zip(Q, Q[1:])):
        L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); zb = 34. if k in (0, 4) else G.pied(s, (a[0], e * a[1]), (b[0], e * b[1])); s.mur(rect(-L, L, zb, 45.8), [s.baie("ck_grande", 0, 36., 0, .92 if k != 2 else 1.)] if k in (1, 2, 3) else (), SCH, "moellon"); s.bandeau(-L, L, 45.95, .4, .7, col=T_S)
        if k in (1, 2, 3): s.bandeau(-L, L, 35.7, .16, .3, col=T_S); s.mur(rect(-L, L, zb, 23.6), (), T_S, "tuffeau", -.15); s.bandeau(-L, L, 23.6, .15, .2, 0, T_S); s.nervure(arc(1.45, 41.8, 44.3, .62, 5), .2, 0, .16, T_S)
        s.fin()
    for u, v, g in ((5.05, 11.3, 1), (-5.05, 11.3, -1), (2.5, y1, 1), (-2.5, y1, -1)):
        t = math.atan2(1, g * (1.9 if v < 12 else .55)); s.dans((u, v, 0), t); zb = G.pied(s, (u, e * (v + 1))); H = 38.9 if v < 12 else 43.6; massif(s, [(zb, None), (24., rect(-.4, 1.5 if v < 12 else .85, -.6, .6)), (34.6, rect(-.4, 1.3 if v < 12 else .7, -.5, .5)), (H, rect(-.4, 1.05 if v < 12 else .55, -.45, .45))], (), T); s.pinacle(.55 if v < 12 else .15, 0, H - .1, 42.2 - 38.8 if v < 12 else 2.2, .95 if v < 12 else .7); s.fin()
    q = 4.65; E = [(q + .1, 11.15), (2.3, 14.75), (-2.3, 14.75), (-q - .1, 11.15)]; f = (0, 9.9, FK)
    s.pan([(q, 4.65, ZE + .1), (*E[0], ZE + .1), f, (0, 0, FK)]); s.pan([(-q, 4.65, ZE + .1), (0, 0, FK), f, (*E[3], ZE + .1)]); [s.pan([(*a, ZE + .1), (*b, ZE + .1), f], ARD) for a, b in zip(E, E[1:])]; s.poutre((0, 0, FK), f, .2, ZINC, "zinc")
    F = [(5.55, 5.6), (5.55, 11.4), (2.75, 15.5), (-2.75, 15.5), (-5.55, 11.4), (-5.55, 5.6)]; H = [(q, 4.65), *E, (-q, 4.65)]; [s.pan([(*a, ZE), (*b, ZE), (*d, ZE + .1), (*c, ZE + .1)], ZINC, "zinc") for a, b, c, d in zip(F, F[1:], H, H[1:])]
    s.face(0, 14.95, "n"); lucarne(s, 46.25, h=3.75, p=3.4); s.fin(); s.face(-16.2, 4.95, "n"); lucarne(s, 46.25, h=3.75, p=3.2); s.fin()
    if e > 0: massif(s, [(33.5, None), (37.5, rect(4.9, 6.2, 10.9, 12.7))], (), T)
    # -- pan coupé du chœur, son arc-boutant et sa pile
    a, b = (13.65, 5.1), (17.55, 2.45); L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(a[1] - b[1], a[0] - b[0])); s.mur(rect(-L, L, 35., 45.8), [s.baie("ck_haute", 0, 40.2, 0, 1.05)], SCH, "moellon"); s.bandeau(-L, L, 45.95, .4, .7, col=T_S); s.fin()
    s.dans((15.6, 4.0, 0), math.atan2(2., 6.9)); s.arcboutant(.2, 43.4, 5.2, 39., ep=.65, h0=1.6, h1=.8); massif(s, [(G.pied(s, (22.5, e * 6)), None), (33., rect(5.4, 8.2, -.6, .6)), (39.1, rect(4.9, 7.8, -.5, .5))], (), T); s.pinacle(7.2, 0, 39., 2.5, 1.1); s.fin()
    # -- chapelles rayonnantes : mur droit en biais, comble en pavillon contre le chœur, moitié de la grande croupe d'axe
    M = [(13.15, 12.15), (26.45, 3.65)]; L = math.dist(*M) / 2; s.dans(((M[0][0] + M[1][0]) / 2, (M[0][1] + M[1][1]) / 2, 0), math.atan2(M[0][1] - M[1][1], M[0][0] - M[1][0])); s.mur(rect(-L, L, 20., 34.), [s.baie("ck_bas", x, 28.6) for x in (-5.4, -1.9, 1.6, 5.1)], SCH, "moellon"); s.bandeau(-L, L, 34.2, .35, .5, col=T_S); s.fin()
    s.face(12.8, 12.65, "n"); s.mur(rect(-.6, .6, pied(12, 14), 34.2), (), SCH, "moellon"); s.fin()
    nappe(s, [(17.45, 0, 35.45), (21.8, 0, 39.85), (24.6, 0, 36.3), (25., 0, 36.85), (27.6, 0, 36.9), (27.5, 3.1, 34.25), (26.6, 3.85, 34.2), (23.5, 5.85, 34.3), (21.3, 7.25, 34.35), (17.75, 9.55, 34.3), (15.3, 11.1, 34.3), (12.95, 12.6, 34.3), (12.95, 8.7, 35.6), (13.6, 5.05, 37.35), (14.7, 4.4, 37.4), (15.9, 3.5, 37.75), (17.5, 2.4, 36.7), (17.45, 1.9, 35.5)],
          [(16.95, 8.1, 37.2), (20.4, 3.7, 35.9), (23.9, 1.7, 36.3), (17.75, 5.6, 35.95)], [(14, 10), (15, 18), (18, 9), (16, 19), (19, 7), (1, 19), (1, 20), (20, 5)])
    # -- bloc de façade : murs, comble en appentis contre la tour, tourelle, travée basse
    s.face(-38.6, 9.8, "o"); x = lambda v: -(v - 9.8); A.portail(s, x(13.4), x(5.5), pied(-39, -38), 33.4, 21.7, 1.3, 26.8, 29., 26.2, 1.1, 1.05, 3, col=T_S, porte=ROUGE); s.mur([(x(13.4), 33.4), (x(5.5), 33.4), (x(5.5), 49.5), (x(11.4), 46.7), (x(13.4), 46.)], [s.baie("ck_grande", .2, 35.3, 0, .8, .95)], T_S); s.bandeau(x(13.4), x(5.5), 33.5, .22, .4)
    s.faces([(x(5.5), -.15, 49.6), (x(11.4), -.15, 46.8), (x(11.4), .5, 46.8), (x(5.5), .5, 49.6), (x(5.5), -.15, 49.2), (x(11.4), -.15, 46.4)], [(0, 1, 2, 3)[::-1], (0, 4, 5, 1)[::-1]], T_G, "orne"); s.fin()
    s.pan([(-28.6, 11.45, 46.35), (-38.3, 11.45, 46.35), (-38.3, 5.5, 49.35), (-28.6, 5.5, 49.35)], ARD); s.face(-33.4, 11.3, "n"); s.mur(rect(-4.75, 5.2, 34., 46.2), [s.baie("ck_tour", k, 38.6, 0, 1.05, 1.1) for k in (-1.7, 1.7)], T_S); s.bandeau(-4.75, 5.2, 46.3, .3, .5); s.fin()
    s.face(-28.65, 8.5, "e"); s.mur([(-3., 34.), (2.8, 34.), (2.8, 46.7), (-3., 49.6)], [poly(.6, 46.3, .38, 6)], T); s.mur(poly(.6, 46.3, .38, 6), (), NOIR, "orne", .2); s.faces([(-3., -.2, 49.7), (2.8, -.2, 46.8), (2.8, .55, 46.8), (-3., .55, 49.7), (-3., -.2, 49.3), (2.8, -.2, 46.4)], [(0, 1, 2, 3), (4, 5, 1, 0)], T_G, "orne"); s.fin()
    massif(s, [(33.5, None), (48.9, rect(-30.4, -28.5, 9.75, 11.6))], (46.3,), T); s.pinacle(-29.65, 10.65, 48.8, 2.55, 1.35)
    P = rect(-39.1, -35.6, 10.9, 14.95); massif(s, [(pied(-39, -36), None), (34., decale(P, .3)), (45.7, P)], (34.1, 45.7), T_S); tourelle(s, -37.62, 12.35, 1.4, 45.6, 55.6, 60.2, T_S, h=(47.4, 54.6)); [s.pinacle(u, v, 45.6, 4.4, .8) for u, v in ((-38.65, 10.95), (-38.65, 13.85), (-36.2, 13.85))]
    s.face(-32., 14.85, "n"); s.mur(rect(-3.6, 3.7, pied(-36, -28), 34.), [s.baie("ck_bas", 0, 28.2)], SCH, "moellon"); s.bandeau(-3.6, 3.7, 34.15, .3, .45, col=T_S); s.fin(); s.pan([(-28.3, 15.15, 34.15), (-35.7, 15.15, 34.15), (-35.7, 11.4, 36.75), (-28.3, 11.4, 36.75)], ARD)


def clement():
    s = Bat("eglise_saint_clement", 1605.695, 1675.332, -39.45, SOL_K); k_tour(s)
    for e in (1, -1): s.miroir(0) if e < 0 else s.dans(); k_flanc(s, e); s.fin()
    # -- grands combles de la nef et du chœur
    for e in (1, -1): d = lambda V: V if e < 0 else V[::-1]; s.pan(d([(-27.6, e * 4.65, ZE + .1), (-4.65, e * 4.65, ZE + .1), (0, 0, FK), (-27.6, 0, FK)])); s.pan(d([(4.65, e * 4.65, ZE + .1), (13.4, e * 4.75, ZE + .1), (13.2, 0, FK), (0, 0, FK)])); s.pan(d([(13.4, e * 4.75, ZE + .1), (17.35, e * 2.2, ZE + .1), (13.2, 0, FK)])); s.pan(d([(13.7, e * 5.6, ZE), (18.05, e * 2.6, ZE), (17.35, e * 2.2, ZE + .1), (13.4, e * 4.75, ZE + .1)]), ZINC, "zinc")
    s.pan([(17.35, -2.2, ZE + .1), (17.35, 2.2, ZE + .1), (13.2, 0, FK)]); s.pan([(18.05, -2.6, ZE), (18.05, 2.6, ZE), (17.35, 2.2, ZE + .1), (17.35, -2.2, ZE + .1)], ZINC, "zinc"); s.poutre((-27.6, 0, FK), (13.2, 0, FK), .2, ZINC, "zinc"); s.face(17.55, 0, "e"); s.mur(rect(-2.45, 2.45, 36., 45.8), [s.baie("ck_haute", 0, 40.4)], SCH, "moellon"); s.bandeau(-2.45, 2.45, 45.95, .4, .7, col=T_S); s.fin(); s.face(17.6, 0, "e"); lucarne(s, 46.25, h=3.7, p=2.8); s.fin()
    # -- chapelle d'axe : pavillon, puis croupe contre un mur-pignon droit
    W = [(27.75, -3.9), (27.45, 3.15)]; L = math.dist(*W) / 2; s.dans((27.6, -.38, 0), math.atan2(W[1][1] - W[0][1], W[1][0] - W[0][0])); s.mur([(-L, 20.), (L, 20.), (L, 35.7), (1.3, 35.7), (.4, 37.1), (-.5, 35.7), (-L, 35.7)], [s.baie("ck_bas", x, 26.5, 0, 1.2, 1.35) for x in (-1.9, 1.9)], SCH, "moellon"); s.bandeau(-L, L, 34.2, .2, .4, col=T_S); s.faces([(-L, .5, 33.), (L, .5, 33.), (L, .5, 35.7), (1.3, .5, 35.7), (.4, .5, 37.1), (-.5, .5, 35.7), (-L, .5, 35.7)], [(6, 5, 4, 3, 2, 1, 0)], SCH, "moellon")
    for a, b in (((L, 35.7), (1.3, 35.7)), ((1.3, 35.7), (.4, 37.1)), ((.4, 37.1), (-.5, 35.7)), ((-.5, 35.7), (-L, 35.7))): s.faces([(a[0], -.08, a[1] + .06), (b[0], -.08, b[1] + .06), (b[0], .55, b[1] + .06), (a[0], .55, a[1] + .06)], [(3, 2, 1, 0)], T_S, "orne")
    [s.pinacle(x, .25, 35.6, 2.2, .75) for x in (-2.7, 3.)]; s.fin()
    for e, a in ((1, (27.45, 3.1)), (-1, (27.75, 3.9))): b = (26.45, 3.65 if e > 0 else 3.75); P = [(b[0], e * b[1]), (a[0], e * a[1])]; P = P if e < 0 else P[::-1]; murs(s, P, 20., 34.1, SCH, "moellon", ferme=False)
    # -- côté rue : couloir de schiste sombre en appentis, baies jumelles à harpes blanches, contreforts à niche, porte rouge
    y = -18.6; X = (-29.6, -20.3, -12.4, -4.6, 3.3, 12.5); s.face(0, y, "s")
    for i, (a, b) in enumerate(zip(X, X[1:])):
        c = (a + b) / 2; zb = min(SOL_K(a, y), SOL_K(b, y)) - .5; w = c + .3; J = [s.baie("ck_carree", w + k, 22.75 if i != 1 else 23.1) for k in (-.55, .55)]; por = rect(w - .85, w + .85, zb, 22.6); s.mur(rect(a, b, zb, 25.35), J + ([por] if i == 1 else []) if i != 1 else (), SCH_S, "moellon") if i != 1 else s.mur([(a, zb), (w - .85, zb), (w - .85, 22.6), (w + .85, 22.6), (w + .85, zb), (b, zb), (b, 25.35), (a, 25.35)], J, SCH_S, "moellon")
        z = 22.4 if i != 1 else 22.75; s.mur(rect(w - 1.35, w + 1.35, z, 25.3), [[(p, q) for p, q in t] for t in J], BLANC, "orne", -.04); s.faces([(w - 1.35, -.04, z), (w + 1.35, -.04, z), (w + 1.35, 0, z), (w - 1.35, 0, z)], [(3, 2, 1, 0)], BLANC, "orne")
        if i == 1: s.mur(por, (), ROUGE, "bois", .3); s.faces([(w - .85, 0, zb), (w - .85, .3, zb), (w - .85, .3, 22.6), (w - .85, 0, 22.6), (w + .85, 0, zb), (w + .85, .3, zb), (w + .85, .3, 22.6), (w + .85, 0, 22.6)], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7)], T_G, "orne"); [s.boite((w + p, .27, 20.6 + q), (.55, .04, .6), ROUGE * .7, "bois", dessous=False) for p in (-.42, .42) for q in (.2, .95)]
        s.bandeau(a, b, 21.6, .07, .3, col=SCH_S * 1.15)
    for u in X[1:]: s.boite((u, -.22, SOL_K(u, y) - .5), (.75, .44, 25.1 - SOL_K(u, y) + .5), T_G, "orne", dessous=False); s.mur([(u - .5, 25.), (u + .5, 25.), (u, 26.2)], (), T_G, "orne", -.5); s.faces([(u - .5, -.5, 25.), (u + .5, -.5, 25.), (u, -.5, 26.2), (u - .5, .2, 25.), (u + .5, .2, 25.), (u, .2, 26.2)], [(0, 2, 5, 3)[::-1], (1, 4, 5, 2)[::-1], (0, 3, 4, 1)], T_G, "orne")
    s.fin(); s.pan([(-29.6, -18.75, 25.5), (12.5, -18.75, 25.5), (12.5, -13.9, 26.35), (-29.6, -13.9, 26.35)], ZINC, "zinc"); s.boite((-8.5, -18.72, 25.3), (42.2, .3, .18), T_G, "orne"); s.face(-29.6, -16.25, "o"); s.mur([(-2.35, 20.), (2.35, 20.), (2.35, 25.4), (-2.35, 26.3)], (), SCH_S, "moellon"); s.fin()
    for u in (-21.4, -17., -10.5, -6.2, -1., 8.): s.dans((u, -16.3, 25.94), rx=.17); s.boite((0, 0, 0), (1.1, 1.3, .1), VIT, "verre", dessous=False); s.fin()
    # -- sacristie sud, sous un comble à deux pentes entre pignons ; cheminée
    u0, u1, c, f = 12.7, 27.9, -14.55, 31.0; s.pan([(u0 + .2, -18.05, 25.6), (u1 - .2, -18.05, 25.6), (u1 - .2, c, f), (u0 + .2, c, f)]); s.pan([(u0 + .2, c, f), (u1 - .2, c, f), (u1 - .2, -10.2, 25.4), (u0 + .2, -10.2, 25.4)]); s.poutre((u0, c, f), (u1, c, f), .16, ZINC, "zinc"); s.pan([(u0 + .2, -18.8, 25.55), (u1 - .2, -18.8, 25.55), (u1 - .2, -18.05, 25.6), (u0 + .2, -18.05, 25.6)], ZINC, "zinc"); s.pan([(u0 + .2, -10.2, 25.4), (u1 - .2, -10.2, 25.4), (u1 - .2, -8.6, 24.4), (u0 + .2, -8.6, 24.4)], ZINC, "zinc"); s.pan([(17.5, -8.6, 24.4), (u1 - .2, -8.6, 24.4), (u1 - .2, -4.4, 25.35), (24.5, -4.4, 25.35)], ZINC, "zinc")
    c = -14.4; s.face(u0, c, "o"); gable_toit(s, 4.25, 20.2, 26.3, 31.5); s.fin(); s.face(u1, c, "e"); gable_toit(s, 4.25, 19.2, 26.3, 31.5, [s.baie("ck_jumelle", x, 25.6, 0, 1.3, 1.45) for x in (-.8, .8)]); s.fin(); s.face(u1, -7.2, "e"); s.mur(rect(-3., 3., 19.5, 25.6), [s.baie("ck_jumelle", x, 22.) for x in (-1.2, 0, 1.2)], SCH_S, "moellon"); s.bandeau(-3., 3., 25.7, .2, .3, col=T_G); s.fin()
    s.face((u0 + u1) / 2, -18.6, "s"); L = (u1 - u0) / 2; s.mur(rect(-L, L, 19.2, 25.5), [s.baie("ck_carree", x + k, 22.75) for x in (-3., 3.6) for k in (-.55, .55)], SCH_S, "moellon"); [s.mur(rect(x - 1.35, x + 1.35, 22.4, 25.2), [[(x + k + p, q) for p, q in contour(.42, 22.75, 24.5, 24.7, .1, 6)] for k in (-.55, .55)], BLANC, "orne", -.04) for x in (-3., 3.6)]; s.bandeau(-L, L, 25.5, .2, .35, col=T_G); s.fin(); s.boite((19.5, -18.2, 25.), (1.7, .75, 5.1), T_G, "orne", dessous=False)
    # -- sacristie nord, et son raccord en terrasse
    u0, u1, c, f = 17.7, 27.9, 10.55, 30.9; A.deux_pans(s, u0 + .2, u1 - .2, 4.95, 25.55, f, ARD, faite=ZINC, c=c); s.face(u0, c, "o"); s.mur([(-4.6, 20.4), (4.6, 20.4), (4.6, 25.8), (0, 30.8), (-4.6, 25.8)], (), SCH_S, "moellon"); s.fin(); s.face(u1, c, "e"); gable_toit(s, 4.7, 20.2, 27., 32.5, [s.baie("ck_jumelle", x, 23.6, 0, 1.3, 1.45) for x in (-.8, .8)]); s.fin()
    s.face(22.8, c + 4.65, "n"); s.mur(rect(-5.1, 5.1, 20.2, 25.5), [s.baie("ck_jumelle", x + k, 22.6) for x in (-2.5, 2.5) for k in (-.5, .5)], SCH_S, "moellon"); s.bandeau(-5.1, 5.1, 25.5, .3, .35, col=T_G); s.fin(); s.face(22.8, c - 4.65, "s"); s.mur(rect(-5.1, 5.1, 20.2, 25.5), (), SCH_S, "moellon"); s.fin()
    s.face(15.6, 15.1, "n"); s.mur(rect(-2.1, 2.1, 20.2, 25.9), [s.baie("ck_jumelle", k, 22.6) for k in (-.5, .5)], SCH_S, "moellon"); s.bandeau(-2.1, 2.1, 26., .2, .3, col=T_G); s.fin(); s.face(13.5, 14.1, "o"); s.mur(rect(-1., 1., 20.2, 25.9), (), SCH_S, "moellon"); s.fin(); s.dalle([(u, v, 25.95) for u, v in ((13.5, 13.1), (18., 9.6), (18., 15.1), (13.5, 15.1))], ZINC, "zinc"); return s


# ---- chapelle de l'Hôtel-Dieu : origine sous le vaisseau, u vers l'est, v vers le nord ; béton, 1960-1964
SOL_H = G.sol((-26, -22, -18, -14, 0, 18), (-16, -8, 0, 8, 14), ((10.5, 11, 10.2, 8.4, 8.2, 8.1), (8.1, 8.1, 8.2, 8.2, 8.2, 8), (7.9, 8.1, 8.2, 8.3, 8.2, 8), (7.9, 8.1, 8.1, 8.1, 8.1, 8), (8, 8, 8.1, 8.1, 8.1, 8.1)))
COURBE = ((-16.4, 18.45), (-15, 18.8), (-13, 19.26), (-11, 19.7), (-9, 20.06), (-7, 20.34), (-5, 20.6), (-3, 20.78), (-1, 20.88), (1, 20.92), (3, 20.85), (5, 20.52), (7, 20.02), (9, 19.32), (11, 18.42), (13, 17.27), (13.9, 16.75))


def claustra(s, L, z0, z1, n, x0, x1, Q, ep):                         # écran de béton ajouré de part en part ; Q : (bas, haut) de chaque rang
    w = (x1 - x0) / n; H = [rect(x0 + w * (i + .5) - w * .33, x0 + w * (i + .5) + w * .33, a, b) for a, b in Q for i in range(n)]; s.mur(rect(-L, L, z0, z1), H, BET, "beton"); s.dans((0, ep, 0), pi); s.mur(rect(-L, L, z0, z1), [[(-x, z) for x, z in h][::-1] for h in H], BET, "beton"); s.fin()
    for h in H: (a, b), (c, _), (_, d) = h[0], h[1], h[2]; e = .18; s.faces([(a, 0, b), (c, 0, b), (c, 0, d), (a, 0, d), (a, ep, b), (c, ep, b), (c, ep, d), (a, ep, d)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], BET_C, "beton")
    s.faces([(-L, 0, z1), (L, 0, z1), (L, ep, z1), (-L, ep, z1)], [(0, 1, 2, 3)], BET_S, "beton"); [s.faces([(k * L, 0, z0), (k * L, ep, z0), (k * L, ep, z1), (k * L, 0, z1)], [(0, 1, 2, 3)[::int(k)]], BET, "beton") for k in (1., -1.)]


def hoteldieu():
    s = Bat("chapelle_hotel_dieu", 936.05, 501.25, -12.35, SOL_H); zb = 7.6; Va, Vb = -7.65, 7.85; m = "beton"
    # -- vaisseau : voûte en dos d'âne douce, entre deux rives relevées ; murs latéraux rythmés de fentes hautes
    K = COURBE; R = lambda z, u: max(z + .27, 20.03) if u < 0 else z + .27
    [s.pan([(a, Va + .4, y), (b, Va + .4, z), (b, Vb - .4, z), (a, Vb - .4, y)], TOIT, m) for (a, y), (b, z) in zip(K, K[1:])]
    for e, v in ((1, Vb), (-1, Va)):
        L = 15.15; s.face(-1.25, v, "n" if e > 0 else "s"); q = [(-e * (u + 1.25), R(z, u)) for u, z in K]; q = q if e < 0 else q; X = np.linspace(-12.5, 12.5, 11); J = [rect(x - .28, x + .28, 12.6, 16.6) for x in X]
        P = [(-L, zb), (L, zb)] + (sorted(q, key=lambda p: -p[0])); s.mur(P, J, BET, m); [s.mur(j, (), VIT, "verre", .35) for j in J]; [s.faces([(x - .28, 0, 12.6), (x - .28, .35, 12.6), (x - .28, .35, 16.6), (x - .28, 0, 16.6), (x + .28, 0, 12.6), (x + .28, .35, 12.6), (x + .28, .35, 16.6), (x + .28, 0, 16.6)], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 4, 5, 1)], BET_C, m) for x in X]; s.fin()
        for (a, y), (b, z) in zip(K, K[1:]): w = v - e * .4; Q = [(a, v, R(y, a)), (b, v, R(z, b)), (b, w, R(z, b)), (a, w, R(y, a)), (b, w, z), (a, w, y)]; s.faces(Q, [(0, 1, 2, 3)[::-e], (3, 2, 4, 5)[::-e]], BET_S, m)
    s.face(13.9, (Va + Vb) / 2, "e"); L = (Vb - Va) / 2; s.mur(rect(-L, L, zb, 17.52), (), BET, m); s.fin(); s.etages([(16.9, rect(13.88, 14.35, Va, Vb)), (17.52, rect(13.88, 14.35, Va, Vb))], BET_S, m, (True, True))
    # -- corps d'entrée : bloc plein, terrasse en creux, tour à claire-voie, avant-corps vitré
    P = rect(-20.05, -16.45, Va + .05, Vb - .05); I = decale(P, -.45); W = [(-20.05, zb), (-20.05, 27.1)]
    s.face(-20.05, .1, "o"); s.mur(rect(-7.7, 7.7, zb, 27.12), (), BET, m); s.fin(); s.face(-16.45, .1, "e"); s.mur(rect(-7.7, 7.7, 16., 27.12), (), BET, m); s.fin(); [(s.face(-18.25, v, w), s.mur(rect(-1.8, 1.8, zb, 27.12), (), BET, m), s.fin()) for v, w in ((Vb - .05, "n"), (Va + .05, "s"))]
    s.lame([(*p, 27.12) for p in [*P, P[0]]], [(*p, 27.12) for p in [*I, I[0]]], BET_S, m); s.lame([(*p, 27.12) for p in [*I, I[0]]], [(*p, 26.6) for p in [*I, I[0]]], BET_S, m); s.dalle([(*p, 26.6) for p in I], BET_S * .8, m)
    c, w, u0, u1 = .25, 3.72, -20.4, -16.75; s.face(u0, c, "o"); H = [rect(x - .72, x + .72, 28.7, 32.) for x in (-2.15, 0, 2.15)]; s.mur(rect(-w, w, 26.4, 34.17), H, BET, m)
    for h in H: x0, x1 = h[0][0], h[1][0]; s.faces([(x0, 0, 28.7), (x1, 0, 28.7), (x1, 0, 32.), (x0, 0, 32.), (x0 + .35, 1.3, 28.7), (x1 - .35, 1.3, 28.7), (x1 - .35, 1.3, 31.7), (x0 + .35, 1.3, 31.7)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], BET_C * 1.05, m); s.mur(rect(x0 + .35, x1 - .35, 28.7, 31.7), (), VIT * .8, "verre", 1.3)
    s.bandeau(-w, w, 28.55, .12, .25, col=BET_C); s.fin(); T_ = rect(u0, u1, c - w, c + w); [(s.face(u, v, k), s.mur(rect(-l, l, 26.4, 34.17), (), BET, m), s.fin()) for u, v, k, l in (((u0 + u1) / 2, c + w, "n", (u1 - u0) / 2), ((u0 + u1) / 2, c - w, "s", (u1 - u0) / 2), (u1, c, "e", w))]
    I = decale(T_, -.42); s.lame([(*p, 34.17) for p in [*T_, T_[0]]], [(*p, 34.17) for p in [*I, I[0]]], BET_S, m); s.lame([(*p, 34.17) for p in [*I, I[0]]], [(*p, 33.2) for p in [*I, I[0]]], BET_S, m); s.dalle([(*p, 33.2) for p in I], BET_S * .8, m); s.boite((-18.6, c, 33.2), (3., .6, .9), BET_S, m, dessous=False)
    u, w = -21.85, 3.5; s.face(u, c, "o"); V = [rect(x0, x1, 10.9 + 2.62 * k, 10.9 + 2.62 * k + 2.42) for k in range(6) for x0, x1 in ((-2.95, -.12), (.12, 2.95))]; por = rect(-1.5, 1.5, zb, 10.5); s.mur([(-w, zb), (-1.5, zb), (-1.5, 10.5), (1.5, 10.5), (1.5, zb), (w, zb), (w, 27.1), (-w, 27.1)], V, BET, m)
    for v in V: x0, x1, z0, z1 = v[0][0], v[1][0], v[0][1], v[2][1]; s.mur(v, (), VIT, "verre", .3); s.faces([(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (x0, .3, z0), (x1, .3, z0), (x1, .3, z1), (x0, .3, z1)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], BET_C, m); [s.boite((x0 + (x1 - x0) * k / 3, .26, z0), (.08, .06, z1 - z0), BET_S, m, dessous=False) for k in (1, 2)]; s.boite(((x0 + x1) / 2, .26, z0 + 1.2), (x1 - x0, .06, .08), BET_S, m)
    s.mur(por, (), NOIR * 1.6, "bois", .8); s.faces([(-1.5, 0, zb), (-1.5, .8, zb), (-1.5, .8, 10.5), (-1.5, 0, 10.5), (1.5, 0, zb), (1.5, .8, zb), (1.5, .8, 10.5), (1.5, 0, 10.5)], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7)], BET_S, m); s.fin(); [(s.face((u - 20.05) / 2, c + e * w, k), s.mur(rect(-.9, .9, zb, 27.1), (), BET, m), s.fin()) for e, k in ((1, "n"), (-1, "s"))]
    s.dalle([(*p, 26.8) for p in rect(u, -20.05, c - w, c + w)], BET_S * .8, m); s.etages([(26.7, rect(u, u + .3, c - w, c + w)), (27.12, rect(u, u + .3, c - w, c + w))], BET_S, m, (False, True))
    # -- écrans ajourés de part et d'autre : huit rangs de cinq jours, de part en part
    Q = [(10.95 + 1.8 * k, 12.35 + 1.8 * k) for k in range(8)]; s.face(-18.05, 10.75, "o"); claustra(s, 2.95, zb, 27.13, 5, -2.75, 2.35, Q, .95); s.fin(); s.face(-18.05, -11.15, "o"); claustra(s, 3.55, zb, 27.13, 5, -2.6, 3.2, Q, .95); s.fin()
    # -- le long des flancs et derrière le chevet : toiture basse en pente et terrasses de liaison
    s.pan([(-11.3, -14.6, 8.35), (14.3, -14.6, 11.25), (14.3, Va, 11.2), (-11.3, Va, 8.15)], BET_S * .8, m); s.face(1.5, -14.6, "s"); s.mur([(-12.8, 7.4), (12.8, 7.4), (12.8, 11.25), (-12.8, 8.35)], (), BET_S, m); s.fin(); s.face(14.3, -11.1, "e"); s.mur(rect(-3.5, 3.5, 7.4, 11.2), (), BET_S, m); s.fin()
    bloc = Z.bloc; bloc(s, 14.35, 19.45, -2.7, 3., 7.6, 14.45, BET, acr=0, toit=BET_S * .8); bloc(s, 14.35, 19.45, 3., 8.2, 7.6, 11.22, BET, acr=0, toit=BET_S * .8)
    V = [(14.2, -10., 14.78), (19.45, -10., 15.68), (19.45, -2.7, 15.68), (14.2, -2.7, 14.78)]; s.pan(V, BET_S * .8, m); s.lame([(*p[:2], 7.6) for p in V + V[:1]], V + V[:1], BET, m); return s


# ---- Saint-Similien : origine à la croisée, u de la façade (sud-est) vers l'abside, v vers le sud-ouest
SOL_S = G.sol((-45, -40, -35, -30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 35, 40), (-24, -18, -12, -6, 0, 6, 12, 18, 24), ((20.9, 21.1, 20.9, 21.1, 21.2, 21.1, 21, 21, 21.1, 21.1, 20.9, 21, 21.1, 22.3, 22.8, 23.4, 23.2, 23.3), (21.2, 21.1, 21.3, 21.2, 21.3, 21.2, 21.2, 21.2, 21.3, 21.4, 21.4, 21.5, 23, 23.5, 23.5, 23.3, 23.2, 24.1), (21.2, 23.7, 23.2, 22.3, 22.1, 21.7, 21.6, 21.7, 21.7, 21.8, 21.9, 22.4, 23.1, 23.5, 23.5, 23.4, 23.9, 24.1), (21.6, 23.7, 23.6, 22.9, 22.5, 22.1, 22, 22.1, 22.2, 22.2, 22.3, 22.7, 23.2, 23.6, 23.6, 23.8, 24, 24.1), (21.9, 23.2, 23.6, 23.3, 22.9, 22.5, 22.5, 22.5, 22.6, 22.7, 22.8, 23.1, 23.5, 23.7, 23.8, 23.9, 23.9, 24.1),
              (22.1, 23.6, 23.6, 23.6, 23.3, 22.9, 22.9, 23, 23, 23.1, 23.2, 23.4, 23.8, 24, 24, 24, 24.4, 24.6), (22.3, 23.7, 23.7, 23.5, 23.5, 23.3, 23.4, 23.5, 23.5, 23.6, 23.6, 23.7, 24, 24.1, 24.3, 24.3, 24.5, 24.6), (22.4, 22.5, 22.6, 22.9, 23.3, 23.5, 23.7, 23.8, 23.8, 23.8, 23.8, 23.9, 24, 24.5, 24.4, 24.7, 24.6, 25), (22.5, 22.6, 22.8, 22.9, 23.1, 23.3, 23.6, 23.8, 23.9, 23.8, 24.1, 24.3, 24.5, 24.7, 24.8, 24.7, 24.9, 25.4)))
FS, ZS = 56.15, 48.2


def comble(s, a, b, ua, ub, v=8.7, zf=41.55, za=(38., None), zb=(38., None)):   # comble d'un bas-côté : faîte de ua à ub, pentes jusqu'aux noues ou aux murs en a et b ; za, zb : cotes au bout, (près du vaisseau, contre un mur)
    A_, B_ = (ua, v, zf), (ub, v, zf); q = lambda z: 11.85 - (z - 37.5) * (11.85 - v) / (zf - 37.5)      # où la pente extérieure passe à la cote z
    I = [(a, 6.6, za[0]), (ua, 6.6, 39.2), (ub, 6.6, 39.2), (b, 6.6, zb[0])]; E, F = ([(m, 11.85, 37.5)] + ([(m, q(z[1]), z[1])] if z[1] else []) for m, z in ((a, za), (b, zb)))
    s.pan([I[1], I[2], B_, A_], ARD_G); s.pan([I[0], I[1], A_], ARD_G); s.pan([I[2], I[3], B_], ARD_G); s.pan([I[3], F[-1], B_], ARD_G); s.pan([E[-1], I[0], A_], ARD_G); s.pan([A_, B_, *F[::-1], *E], ARD_G); s.pan([(b, 11.85, 37.5), (b, 12.7, 37.47), (a, 12.7, 37.47), (a, 11.85, 37.5)], ZINC, "zinc"); s.poutre(A_, B_, .2, CUIV, "cuivre")


def s_bras(s, e):                                                    # façade d'un croisillon : tourelles rondes, trois lancettes, rose, galerie, pignon à statue ; e : côté
    s.face(0, 18.1, "n"); zb = G.pied(s, (-5, e * 18), (5, e * 18)); J = [s.baie("ck_triple", x, 30.4, 0, 1., 1. if x else 1.05) for x in (-2.4, 0, 2.4)]; s.mur(rect(-5., 5., zb, 38.6), J, SIM, "moellon"); s.bandeau(-5., 5., 29.8, .2, .35, col=SIM_C); s.bandeau(-5., 5., 38.3, .45, .45, col=SIM_C); K = A.rose(s, 43.9, 3.75, 10, .7, SIM_C); s.mur(rect(-5., 5., 38.6, 50.4), [K], SIM, "moellon"); s.nervure(arc(4.35, 44.2, 49.7, .1, 8), .34, 0, .3, SIM_C); s.nervure(poly(0, 43.9, 2.35, 20), .14, .66, .14, SIM_C, True)
    s.bandeau(-4.2, 4.2, 50.6, .7, .6, col=SIM_C); s.garde_corps([(-3.6, -.5), (3.6, -.5)], 50.6, 1.05, "quadri", col=SIM_C); s.faces([(-5, -.6, 50.62), (5, -.6, 50.62), (5, 1., 50.62), (-5, 1., 50.62)], [(0, 1, 2, 3)], SIM_C, "orne"); s.mur(rect(-3.8, 3.8, 50.5, 54.), (), T_G * .55, "orne", .9)
    for x in np.linspace(-3.3, 3.3, 9): s.boite((x, .25, 51.6), (.24, .3, 1.75), SIM_C, "orne", dessous=False); s.boite((x, .25, 53.1), (.42, .42, .25), SIM_C, "orne")
    s.boite((0, .45, 53.3), (7.6, 1.0, .65), SIM_C, "orne"); s.dans((0, .1, 0)); s.mur([(-3.7, 53.9), (3.7, 53.9), (0, 57.5)], [poly(0, 55.1, .62, 9)], SIM, "moellon"); s.mur(poly(0, 55.1, .62, 9), (), SIM_C * .7, "orne", .2); s.nervure(poly(0, 55.1, .72, 9), .2, 0, .14, SIM_C, True)
    for g in (1, -1): s.faces([(g * 3.95, -.2, 53.9), (0, -.2, 57.75), (0, .8, 57.75), (g * 3.95, .8, 53.9), (g * 3.95, -.2, 53.5), (0, -.2, 57.35)], [(0, 1, 2, 3)[::-g], (4, 5, 1, 0)[::-g]], SIM_C, "orne")
    s.boite((0, .25, 57.5), (.8, .7, .6), SIM_C, "orne", dessous=False); s.copie("statue", (0, .25, 58.4), 0, (1.9, 1.9, 2.1)); s.fin(); [s.pinacle(x, -.1, 53.2, 2.3, .7) for x in (-3.55, 3.55)]; s.fin()
    s.face(0, 17.3, "s"); s.mur([(-3.9, 52.), (3.9, 52.), (3.6, 54.), (0, 57.5), (-3.6, 54.)], (), SIM, "moellon"); s.fin()
    for g in (1, -1):
        u, v = g * 5.0, 17.0; z0 = G.pied(s, (u, e * 18.5)); s.dans((u, v, 0)); s.tour([(2.0, z0), (2.0, 29.6), (1.9, 30.), (1.85, 46.4), (2.1, 46.9), (2.1, 47.2), (1.3, 47.9)], 12, SIM, "moellon", rond=False); s.fin()
        O = poly(u, v, 1.05, 8, pi / 8); s.etages([(47.4, O), (53.2, O)], T_G * .6, "orne")
        for j in range(8): f = pi / 8 + j * pi / 4; x, y = u + 1.32 * cos(f), v + 1.32 * sin(f); s.boite((x, y, 47.5), (.3, .3, 5.6), SIM_C, "orne", rz=f, dessous=False)
        P = poly(u, v, 1.62, 8, pi / 8); s.etages([(52.5, poly(u, v, 1.45, 8, pi / 8)), (53.1, P), (53.4, P), (53.5, poly(u, v, 1.35, 8, pi / 8))], SIM_C, "orne"); G.fleche_octogone(s, u, v, 53.45, 55.9, 1.3, SIM_C, "tuffeau", 2, k=.6)
        s.pinacle(g * 7.05, 17., 45.5, 3.4, 1.1); massif(s, [(G.pied(s, (g * 7, e * 17)), None), (45.6, rect(g * 7.05 - .6, g * 7.05 + .6, 16.3, 17.7))], (39.2,), SIM)
        k = "e" if g > 0 else "o"; s.face(g * 6.65, 11.5, k); s.mur(rect(-5.2, 5.2, 28., 47.9), [s.baie("ck_clair", (2.2 if g > 0 else -2.2), 42.4)], SIM, "moellon"); s.bandeau(-5.2, 5.2, 48.15, .3, .5, col=SIM_C); s.fin(); a, b = sorted((g * 6.65, g * 9.3)); y = 15.5; za, zc = (36.9, 35.4)[::g]; s.pan([(b, y, zc), (a, y, za), (a, 12.6, za), (b, 12.6, zc)][::-1], ARD_G); s.face((a + b) / 2, y, "n"); L = (b - a) / 2; z0 = G.pied(s, (a, e * 16.5), (b, e * 16.5)); s.mur([(-L, z0), (L, z0), (L, za), (-L, zc)], [s.baie("ck_chap", 0, 25.6, 0, .75, .85)], SIM, "moellon"); s.fin()
        s.face(g * 9.25, 14.05, k); s.mur(rect(-1.45, 1.45, 28., 35.5), (), SIM, "moellon"); s.fin()


def s_flanc(s, e):
    X = (-27.9, -23.3, -18.85, -14.4, -9.85); Y = (9.75, 13.95); bout = -33.9
    # -- nef et chœur : clair-étage, corniche
    for a, b in (*zip((bout + .3, *X), (*X, -6.7)), (6.7, Y[0]), Y):
        L, u = (b - a) / 2, (a + b) / 2; s.face(u, 6.6, "n"); s.mur(rect(-L, L, 37., 47.8), [s.baie("ck_clair", 0, 42.4, 0, min(1., (L - .5) / 1.75))], SIM, "moellon"); s.bandeau(-L, L, 48.15, .3, .5, col=SIM_C); s.fin()
        # bas-côté : mur percé au-dessus des chapelles, comble en pavillon
        s.face(u, 12.55, "n"); s.mur(rect(-L, L, 28., 37.2), [s.baie("ck_aile", 0, 32.1, 0, min(1., (L - .5) / 1.75))] if L > 1.6 else (), SIM, "moellon"); s.bandeau(-L, L, 37.45, .25, .4, col=SIM_C); s.fin(); 
        if L < 1.7: continue
        # chapelle : grande baie sous un gâble, comble en travers
        zb = G.pied(s, (a, e * 17), (b, e * 17)); s.face(u, 16.45, "n"); s.mur([(-L, zb), (L, zb), (L, 29.1), (1.75, 29.1), (0, 32.2), (-1.75, 29.1), (-L, 29.1)], [s.baie("ck_chap", 0, 25.4, 0, 1.05, .95)], SIM, "moellon")
        for g in (1, -1): s.faces([(g * 1.95, -.22, 29.), (0, -.22, 32.45), (0, .4, 32.45), (g * 1.95, .4, 29.), (g * 1.95, -.22, 28.65), (0, -.22, 32.05)], [(0, 1, 2, 3)[::-g], (4, 5, 1, 0)[::-g]], SIM_C, "orne"); s.bandeau(*sorted((g * 1.8, g * L)), 29.2, .22, .4, col=SIM_C); s.bandeau(*sorted((g * 1.3, g * L)), 27.6, .12, .25, col=SIM_C)
        s.copie("fleuron", (0, .1, 32.2), 0, (.6, .6, .9)); s.mur(rect(-L, L, zb, 24.7), (), SIM * .95, "moellon", -.15); s.bandeau(-L, L, 24.7, .15, .2, 0, SIM_C); s.fin()
        w_ = ((32.1, 2.3), (31.2, 1.75))                              # petit comble en travers de la chapelle, posé sur un appentis ; au chœur, l'appentis seul
        if u > 0: s.pan([(b, 15.3, 28.85), (a, 15.3, 28.85), (a, 12.55, 30.4), (b, 12.55, 30.4)], ARD_G); s.pan([(b, 16.4, 28.8), (a, 16.4, 28.8), (a, 15.3, 28.85), (b, 15.3, 28.85)], ZINC, "zinc"); continue
        for g in (1, -1): zf, w = w_[u > -29]; d = lambda V: V if g > 0 else V[::-1]; o = (zf - 30.4) * w / (zf - 29.35); s.pan(d([(u, 16.4, zf), (u, 12.55, zf), (u + g * o, 12.55, 30.4), (u + g * w, 14.9, 29.35), (u + g * w, 16.4, 29.35)]), ARD_G); s.pan(d([(u + g * w, 16.4, 29.33), (u + g * w, 14.9, 29.35), (u + g * o, 12.55, 30.4), (u + g * L, 12.55, 30.4), (u + g * L, 14.9, 29.35), (u + g * L, 16.4, 29.33)]), ARD_G)
    for u in (*X, *Y):                                               # contreforts, culées, pinacles, arcs-boutants
        zb = G.pied(s, (u, e * 17.7)); massif(s, [(zb, None), (30.5, rect(u - .7, u + .7, 12.7, 18.05)), (36., rect(u - .62, u + .62, 14.2, 17.75)), (39.4, rect(u - .58, u + .58, 14.7, 17.55))], (30.4,), SIM, .12); s.etages([(39.1, rect(u - .52, u + .52, 16.0, 17.35)), (42.6, rect(u - .48, u + .48, 16.1, 17.2))], SIM_C, "tuffeau", (False, True)); s.pinacle(u, 16.65, 42.5, 3.5, 1.15)
        s.dans((u, 0, 0), pi / 2); s.arcboutant(6.6, 44.35, 15.4, 39.55, ep=1.05, h0=2.6, h1=1.1, col=SIM_C); s.fin()
    # -- grand comble
    wn, wt = 6.25, 5.9; comble(s, -31.25, -23.4, -28.9, -26., za=(39.2, 39.2)); comble(s, -23.4, -14.1, -20.6, -17.); comble(s, -14.1, -6.65, -11.4, -8.9, zb=(39.6, 39.3)); comble(s, 6.65, 13.95, 8.5, 13.7, 8.15, 41.45, (39.5, 39.2), (39.8, 41.2))
    s.pan([(-wt, wn, ZS), (-33.4, wn, ZS), (-33.4, 0, FS), (0, 0, FS)], ARD_G); s.pan([(13.85, wn, ZS), (wt, wn, ZS), (0, 0, FS), (12., 0, FS)], ARD_G); s.faces([(-6.6, 6.9, ZS), (-33.4, 6.9, ZS), (-33.4, wn, ZS), (-wt, wn, ZS), (13.95, 6.9, ZS), (6.6, 6.9, ZS), (wt, wn, ZS), (13.85, wn, ZS)], [(0, 1, 2, 3), (4, 5, 6, 7)], ZINC, "zinc")
    for g in (1, -1): d = lambda V: V if g > 0 else V[::-1]; s.pan(d([(g * wt, wn, ZS), (g * wt, 17.3, ZS), (0, 17.3, FS), (0, 0, FS)]), ARD_G); s.pan(d([(g * 6.9, 6.6, ZS), (g * 6.9, 17., ZS), (g * wt, 17., ZS), (g * wt, wn, ZS)]), ZINC, "zinc")
    s.poutre((0, 0, FS + .02), (0, 17., FS + .02), .3, CUIV, "cuivre"); s_bras(s, e)
    # -- abside : pan coupé, pavillon du déambulatoire, chapelles basses, arc-boutant biais
    a, b = (13.75, 6.6), (18.45, 2.8); L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(a[1] - b[1], a[0] - b[0])); s.mur(rect(-L, L, 37., 47.8), [s.baie("ck_clair", 0, 42.4)], SIM, "moellon"); s.bandeau(-L, L, 48.15, .3, .5, col=SIM_C); s.fin(); s.pan([(18.35, 2.75, ZS), (13.85, 6.25, ZS), (12., 0, FS)], ARD_G); s.pan([(18.8, 2.95, ZS), (13.95, 6.9, ZS), (13.85, 6.25, ZS), (18.35, 2.75, ZS)], ZINC, "zinc")
    O = (13.95, 8.15, 41.4); H = [(13.95, 12.4, 37.45), (15.1, 12.2, 37.45), (16.4, 11.4, 37.45), (17.75, 9.9, 37.45), (17.75, 4.4, 37.45), (17.75, 3.35, 37.45), (13.95, 6.45, 39.7)]; [s.pan([O, b, a], ARD_G) for a, b in zip(H, H[1:])]
    Q = [(13.95, 12.55), (15.1, 12.35), (16.5, 11.5), (17.9, 9.95), (17.9, 3.4), (18.4, 2.75)]; murs(s, Q[::-1], 28.5, 37.2, SIM, "moellon", J=lambda k, L: [s.baie("ck_aile", 0, 32.1, 0, min(1., (L - .4) / 1.75), 1.)] if L > 1.2 else (), ferme=False, corniche=.2)
    nappe(s, [(14.5, 16.5, 28.75), (17.9, 15.0, 28.75), (20.6, 12.7, 28.75), (22.3, 9.3, 28.75), (22., 5.25, 28.75), (19.3, 4.2, 29.5), (18.3, 2.9, 30.2), (17.6, 3.4, 30.4), (17.6, 9.7, 30.5), (16.2, 11.6, 30.4), (14.5, 12.5, 30.35)], [(14.8, 15.0, 28.85), (17.4, 13.9, 28.85), (19.7, 11.6, 28.85), (20.7, 8.6, 28.85), (20.7, 5.2, 28.85)], [(11, 12), (12, 13), (13, 14), (14, 15)], ARD_G)
    Q = [(14.5, 16.3), (17.8, 14.8), (20.4, 12.5), (22.05, 9.3), (21.8, 6.2)]; murs(s, Q[::-1], 20.5, 28.5, SIM, "moellon", J=lambda k, L: [s.baie("ck_chap", 0, 24.9, 0, min(1., (L - .4) / 1.3), .66)], ferme=False, corniche=.25)
    s.dans((20., 11.9, 0), rad(36)); massif(s, [(22.5, None), (33., rect(-1.2, 1.2, -.55, .55))], (28.6,), SIM_C); s.pinacle(0, 0, 32.9, 2.3, 1.05); s.fin(); s.dans((16.9, 4.9, 0), math.atan2(.9, 7.)); s.arcboutant(.2, 43.7, 5.6, 40.3, ep=.7, h0=2., h1=.9, col=SIM_C); s.fin()
    s.dans((17.7, 2.85, 0), math.atan2(2., 4.7)); s.arcboutant(.1, 44.6, 5.2, 40.7, ep=.6, h0=1.8, h1=.8, col=SIM_C); s.fin()
    massif(s, [(G.pied(s, (24, e * 6.5)), None), (29.6, rect(23.3, 24.8, 4.9, 7.2)), (39.6, rect(23.4, 24.7, 4.8, 6.4)), (42.8, rect(23.5, 24.6, 4.85, 5.95))], (29.6,), SIM_C); s.pinacle(24.1, 5.4, 42.7, 3.1, 1.15)
    # -- chapelle d'axe
    V = [(18.35, 2.85), (19.1, 4.0), (21.4, 5.35), (28.55, 5.35), (31.15, 3.9), (32.4, 1.65), (32.65, 0)]
    murs(s, V[::-1], None, 37.5, SIM, "moellon", J=lambda k, L: [s.baie("ck_triple", x, 28.8, 0, min(1., (L - .3) / 1.1), .95) for x in ((-2., 1.2) if L > 3 else (0,))] if k < 4 and L > 1 else (), ferme=False, corniche=.2); f0, f1 = (22.35, 0, 44.4), (27.65, 0, 44.3)
    E = [(18., 0, 38.4), (18., 2.8, 38.4), (18.9, 3.65, 37.9), (21.4, 5.1, 37.8), (28.45, 5.1, 37.8), (31., 3.7, 37.8), (32.1, 1.6, 37.8), (32.35, 0, 37.8)]; [s.pan([b, a, f0], ARD_G) for a, b in zip(E, E[1:4])]; s.pan([E[4], E[3], f0, f1], ARD_G); [s.pan([b, a, f1], ARD_G) for a, b in zip(E[4:], E[5:])]
    H = [E[2], E[3], E[4], E[5], E[6], E[7]]; K = [(19.1, 4.15, 37.75), (21.35, 5.6, 37.75), (28.6, 5.6, 37.75), (31.3, 4.05, 37.75), (32.6, 1.7, 37.75), (32.85, 0, 37.75)]; [s.pan([d, c, a, b], ZINC, "zinc") for a, b, c, d in zip(H, H[1:], K, K[1:])]
    for u, v, g in ((28.8, 6.0, 65), (31.6, 3.7, 40), (32.4, 1.4, 12)): s.dans((u, v, 0), rad(g)); massif(s, [(G.pied(s, (u, e * v)), None), (29.6, rect(-.5, .9, -.45, .45)), (34.5, rect(-.5, .5, -.4, .4))], (), SIM_C); s.fin()


def s_facade(s):                                                     # façade inachevée : pignon de schiste entre deux chaînes de pierres d'attente, arcs murés, appentis d'ardoise, tourelles d'angle
    U = -34.35; s.face(U, 0, "o"); zb = 22.; W = 6.75; por = rect(-1.35, 1.35, 23.6, 27.4)
    pan = [(x, z) for x, z in arc(1.3, 32.0, 32.7, 0, 4)] + [(-1.3, 28.6), (1.3, 28.6)]
    K = renfonce(s, 3.0, 23.6, 32.3, 36.1, .85, CAL, "tuffeau", T_G * .92, "peint", .55, [por, pan[::-1]]); s.mur(pan, (), BLANC, "peint", .8); s.mur(por, (), ROUGE, "bois", 1.); s.nervure(contour(1.35, 23.6, 27.2, 27.55, .2, 3), .4, .85, .06, BLANC, plat=True); [s.boite((x, .97, 23.7), (.06, .04, 3.6), ROUGE * .6, "bois") for x in (0,)]
    H = renfonce(s, 2.35, 37.1, 41.6, 45.1, .6, CAL, "tuffeau", CAL * 1.04, "moellon", .4); s.boite((0, .55, 37.1), (.55, .2, 5.6), CAL, "orne", dessous=False); w = contour(1., 47.7, 50.2, 50.7, 0, 3); o = poly(0, 53.6, .8, 10)
    s.mur([(-W, zb), (W, zb), (W, 48.5), (0, 56.6), (-W, 48.5)], [K, H, w, o], CAL, "tuffeau"); s.mur(w, (), NOIR, "orne", .4); [s.boite((x, .2, 47.7), (.16, .2, 2.75), SIM_C, "orne", dessous=False) for x in (-.36, .36)]; s.nervure(contour(1., 47.7, 50.2, 50.7, .12, 3), .28, 0, .1, CAL); s.mur(o, (), NOIR, "orne", .3); s.nervure(poly(0, 53.6, .98, 10), .32, 0, .12, CAL, True); [s.nervure(poly(.4 * cos(q), 53.6 + .4 * sin(q), .3, 6), .1, .25, .1, CAL, True) for q in np.arange(4) * pi / 2]
    for V in ([(-3.9, 45.9), (3.9, 45.9), (3.9, 51.7), (0, 56.2), (-3.9, 51.7)],): s.mur(V, [contour(1., 47.7, 50.2, 50.7, .28, 3), poly(0, 53.6, 1.16, 10)], SIM, "moellon", -.05)
    for g in (1, -1): s.faces([(g * (W + .15), -.2, 48.5), (0, -.2, 56.85), (0, .8, 56.85), (g * (W + .15), .8, 48.5), (g * (W + .15), -.2, 48.1), (0, -.2, 56.45)], [(0, 1, 2, 3)[::-g], (4, 5, 1, 0)[::-g]], T_G, "orne")
    for g in (1, -1):                                                # pierres d'attente : une assise saillante sur deux
        [s.boite((g * 5.9, -.28, z), (1.6, .56, .52), CAL * (1 + .06 * (k % 3 - 1)), "orne") for k, z in enumerate(np.arange(36.2, 46.8, .98))]; [s.boite((g * (W + .35), .7, z), (.7, 1.3, .52), CAL * (1 + .06 * (k % 2)), "orne") for k, z in enumerate(np.arange(40.6, 47.6, .98))]
        [s.boite((g * (3.95 + .38 * j), -.1 - .1 * j, 23.), (.34, .5, 10.2), CAL * (1 - .03 * j), "orne", dessous=False) for j in range(4)]; s.boite((g * 4.6, -.3, 33.1), (1.9, .9, .9), CAL, "orne", evase=(1.12, 1.15)); s.mur(rect(*sorted((g * 5.6, g * W)), 22., 36.2), (), CAL, "tuffeau", -.45); s.copie("niche", (g * 3.6, -.05, 34.2), 0, (.55, .8, .55))
    s.fin()
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans(); s.face(U, 11., "o"); x = lambda v: -(v - 11.); c = x(9.15); d = [(c + p, q) for p, q in contour(.85, 23.6, 26., 26.3, 0, 3)]
        K = renfonce(s, 1.45, 23.6, 33.2, 35.1, .8, CAL, "tuffeau", CAL * .9, "moellon", .5, [d], c); s.mur(d, (), ROUGE, "bois", .95); s.nervure([(c + p, q) for p, q in contour(.85, 23.6, 26., 26.3, .16, 3)], .32, .8, .05, BLANC, plat=True); s.mur(rect(x(13.9), x(6.75), 22., 37.3), [K], CAL, "tuffeau"); z = [(c - 2.35, 34.6), *[(c + p, y) for p, y in arc(1.45, 33.2, 35.1, .85, 5)][::-1], (c + 2.35, 34.6), (c + 2.35, 37.25), (c - 2.35, 37.25)]; s.mur(z, (), SIM, "moellon", -.05)
        g = np.random.default_rng(5); [s.boite((x(12.4) + g.uniform(-.25, .25), -.3, z), (g.uniform(1.1, 2.), g.uniform(.5, 1.), .75), CAL * g.uniform(.9, 1.08), "orne") for z in np.arange(24.4, 36.8, 1.35)]; s.mur(rect(x(13.2), x(11.6), 22., 37.2), (), CAL, "tuffeau", -.18)
        s.fin()
        # appentis d'ardoise en surplomb, terrasse, tourelle d'angle à fentes jumelles
        s.face(-35.2, 11., "o"); s.mur([(x(13.9), 37.3), (x(6.8), 37.3), (x(6.8), 39.45), (x(13.9), 39.45)], (), ARD * .75, "ardoise"); s.faces([(x(13.9), 0, 37.3), (x(6.8), 0, 37.3), (x(6.8), .85, 37.3), (x(13.9), .85, 37.3)], [(3, 2, 1, 0)], T_G, "orne"); s.fin()
        O = [(-31.4, 13.8), (-31.4, 14.9), (-32.6, 16.3), (-34., 16.3), (-35.15, 14.9), (-35.15, 13.8), (-34.3, 13.8)]; murs(s, O, 20.4, 39.2, CAL, "tuffeau", J=lambda k, L: [s.baie("ck_fente", q, z) for z in (25.3, 28.2, 31.1, 34.0) for q in (-.24, .24)] if k == 3 else (), ferme=False, corniche=.2)
        [s.pan(V, ARD_G) for V in ([(-33.4, 6.75, 40.15), (-33.4, 15.2, 40.15), (-34.2, 16.5, 39.4), (-35.35, 15., 39.4), (-35.35, 6.75, 39.4)], [(-33.4, 6.75, 40.15), (-31.2, 6.75, 39.05), (-31.2, 15., 39.05), (-32.5, 16.5, 39.05), (-33.4, 15.2, 40.15)], [(-33.4, 15.2, 40.15), (-32.5, 16.5, 39.05), (-34.2, 16.5, 39.4)])]
        s.face(-31.3, 10.8, "e"); s.mur(rect(-4., 4., 29., 39.1), (), SIM, "moellon"); s.fin(); massif(s, [(G.pied(s, (-32, e * 16.5)), None), (38.6, rect(-33., -31.7, 15.2, 17.6))], (30.4,), SIM); s.pinacle(-32.4, 16.3, 38.5, 3., 1.25)
        s.fin()


def similien():
    s = Bat("eglise_saint_similien", 645.6, 1629.42, 132.1, SOL_S); s_facade(s)
    for e in (1, -1): s.miroir(0) if e < 0 else s.dans(); s_flanc(s, e); s.fin()
    s.pan([(18.35, -2.75, ZS), (18.35, 2.75, ZS), (12., 0, FS)], ARD_G); s.pan([(18.8, -2.95, ZS), (18.8, 2.95, ZS), (18.35, 2.75, ZS), (18.35, -2.75, ZS)], ZINC, "zinc"); s.face(18.45, 0, "e"); s.mur(rect(-2.8, 2.8, 37.5, 47.8), [s.baie("ck_clair", 0, 42.6)], SIM, "moellon"); s.bandeau(-2.8, 2.8, 48.15, .3, .5, col=SIM_C); s.fin(); s.poutre((-33.4, 0, FS + .02), (12., 0, FS + .02), .3, CUIV, "cuivre"); s.poutre((22.3, 0, 44.5), (27.6, 0, 44.5), .2, CUIV, "cuivre")
    for u, z0, z1, l in ((12., 56., 58.3, .8), (0, 56., 57.9, .6), (22.4, 44.4, 45.6, .5), (27.5, 44.4, 45.6, .5)): s.copie("fleuron", (u, 0, z0), 0, (l, l, z1 - z0))
    s.face(-33.5, 0, "e"); s.mur([(-6.6, 47.), (6.6, 47.), (6.6, 48.6), (0, 56.5), (-6.6, 48.6)], (), SIM, "moellon"); s.fin(); return s


# ---- sortie
FAIRE = dict(clement=clement, hoteldieu=hoteldieu, similien=similien); BAT = "BATIMENT0000000"
NOM = " Nom et emprise : BD TOPO."
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources datées, et ce qui est supposé
    "eglise_saint_clement": dict(masque=[BAT + "303969718", BAT + "303963153"], source="Position, combles, croupes des bas-côtés, chevet, sacristies, arcs-boutants, pinacles, tourelles, couronnement du beffroi et flèche : LiDAR HD 2024. Baies des flancs et du transept, schiste et pierre claire, bâtiment bas de la rue, percements de la flèche : photos de rue Panoramax de juillet 2025 et avril 2026 (Etalab 2.0). Supposé, non mesuré : la façade principale, masquée par l'échafaudage d'un chantier (portails, rose, baies, bandeaux) ; dessin de l'étage des cloches ; baies du chevet et des sacristies ; sculptures. L'échafaudage, vu par le LiDAR et sur les photos, n'est pas modelé." + NOM),
    "chapelle_hotel_dieu": dict(masque=[BAT + "302930197"], source="Position, voûte, acrotères, massif d'entrée, tour, écrans ajourés, toitures basses : LiDAR HD 2024. Façade ouest (verrière, ouvertures hautes, claustras, béton) : photos de rue Panoramax de juillet 2025 et avril 2026 (Etalab 2.0), prises à plus de 75 m et en partie cachées par des arbres. Supposé, non mesuré : la porte, les fentes des murs latéraux et le mur du chevet, que ni le vol ni les photos ne montrent." + NOM),
    "eglise_saint_similien": dict(masque=[BAT + "302930266"], source="Position, combles, pavillons des bas-côtés, chapelles, arcs-boutants, pinacles, pignons et statues du transept, abside et chapelle d'axe : LiDAR HD 2024. Façade inachevée (arcs murés, pierres d'attente, bardage d'ardoise, tourelles d'angle), pignons du transept, flancs, schiste et calcaire : photos de rue Panoramax de juin et juillet 2025 (Etalab 2.0). Supposé, non mesuré : baies du chevet et de la chapelle d'axe, bas des flancs caché par des arbres, dessin des remplages, sculptures. L'emmarchement et le mur de la terrasse ne sont pas modelés." + NOM),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; bpy.ops.wm.read_factory_settings(use_empty=True); mats = G.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f(); s = s if os.environ.get("CLOCHERS_BRUT") else s.elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_clochers.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/clochers_essai.glb"
    if os.environ.get("CLOCHERS_BLEND"):                             # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["CLOCHERS_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_clochers.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
