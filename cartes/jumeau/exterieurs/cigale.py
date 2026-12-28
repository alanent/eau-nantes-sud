"""La brasserie La Cigale (1895) et l'immeuble d'angle qui la porte, place Graslin.
Mesuré : l'emprise (BD TOPO), les toits et les souches (LiDAR), le sol (MNT). Les façades sont relevées sur les panoramas de juillet 2025 (vues 05 à 09), recalés ensemble puis redressés mur par mur :
travées, piles, panneaux et moulures à 5 ou 10 cm près au rez-de-chaussée et à l'entresol, à 20 ou 30 cm près au-dessus.
Vu sur photo : la façade blanche (trois travées sur la place, trois au milieu, cinq en retour et une sixième en retrait), ses touches turquoise, le nom, le dais, les porte-menus, le balcon filant, les deux étages, la corniche à modillons,
les lucarnes de l'attique côté place, le passage à colonne, la façade de service sur la ruelle.
Supposé : l'attique sans fenêtre hors de la place, les hauteurs des étages sur la ruelle (vues de biais), les murs de la courette et le détail du toit, le dessin des portes fermées, la profondeur du porche en retour.
Garde-corps de fer : barreaux, frises et montants à losange d'après les photos 07 et 09, volutes simplifiées ; modillons de la corniche tous les 37 cm (mesuré sur les photos 06 et 09)."""
import blender_ville as V, json, math, numpy as np
from blender_ville import Bat, C, G, R, lin, rect, modele, FEN
O = np.array((402., 785.)); E = "data/jumeau/brut/exterieurs/"
FICHE = {"la_cigale": dict(masque=["BATIMENT0000000302927489"], source="Emprise de la BD TOPO ; toits et souches du LiDAR HD de l'IGN ; façades mesurées sur des photos de rue de juillet 2025 (Panoramax), recalées sur l'emprise. Supposés : l'attique hors de la place, le détail des baies sur la ruelle, les murs de la courette, le détail du toit, les portes dessinées fermées et la profondeur du porche. Simplifiés : les ornements turquoise et les volutes des garde-corps.")}
BL, GR, BR, BR_C = lin((233, 234, 229)), lin((186, 184, 176)), lin((56, 50, 48)), lin((76, 70, 67)); TQ, TQ_C, ORC = lin((112, 152, 144)), lin((186, 204, 196)), lin((158, 126, 66)); VIT, VIT2 = lin((46, 50, 52)), lin((112, 136, 156))
P_, PO, PS, PM = lin((220, 206, 184)), lin((208, 186, 160)), lin((190, 172, 150)), lin((206, 189, 164)); ZN, FER, CREME, MENU = lin((118, 122, 126)), lin((36, 42, 42)), lin((236, 228, 210)), lin((236, 236, 230)); ARD, BRQ, OCRE, BASE = lin((88, 93, 101)), lin((146, 78, 64)), lin((208, 190, 160)), lin((158, 144, 122)); BOIS, TOILE = lin((140, 92, 48)), lin((238, 236, 226))

# ---- tracé, vu de face de gauche à droite : la place (coupée au droit des piles), le mur du milieu, le retour, la travée en retrait
T = (12.95, 12.1, 9.65, 8.35, 5.75, 4.42, 1.8); PLACE = ((405.79, 791.83), (405.13, 791.30), (403.13, 789.88), (402., 789.25), (399.61, 788.23), (398.35, 787.78), (395.83, 787.07))
A, B, C_, C2, D_ = (394.06, 786.77), (392.99, 775.16), (401.92, 764.37), (402.27, 764.63), (404., 762.6)
L = np.array([*PLACE, A, B, C_, C2, D_]) - O; BOUT = np.array((407.8, 793.9)) - O         # BOUT : la limite avec l'immeuble voisin, au milieu du passage
CORB = ((0, 23.03), (.04, 23.04), (.04, 23.09), (.08, 23.11), (.1, 23.18), (.17, 23.2), (.17, 23.25), (.22, 23.27), (.22, 23.32))      # corniche blanche au-dessus du rez-de-chaussée
CORN = ((.15, 26.17), (.15, 26.23), (.19, 26.25), (.21, 26.33), (.27, 26.36), (.27, 26.42), (.38, 26.44), (.38, 26.58), (.42, 26.6), (.42, 26.73))      # corniche du balcon : deux ressauts, larmier, bandeau (saillie, hauteur)
ZS, ZO, ZE, ZF, ZC, ZB, ZT = 20.4, 22.72, 23.44, 25.17, 25.95, 26.75, 34.75                     # dessus du soubassement, linteau, appui et linteau de l'entresol, corniche blanche, balcon, corniche de l'immeuble
AXE_P, AXE_O, AXE_S, AXE_R = (3.03, 6.93, 10.85, 14.8), (2.41, 5.66, 8.96), (2.07, 4.73, 7.36, 10.02, 12.38), (1.33,)      # axes des travées
RDC_O, RDC_S, RDC_R = ((1.54, 3.3), (4.7, 6.47), (8., 9.87)), ((1.26, 2.87), (3.95, 5.5), (6.58, 8.12), (9.28, 10.77), (11.75, 13.01)), ((.68, 1.98),)
RDC_P = ((2.08, 4.05), (6.03, 7.92), (9.93, 11.83))
FEN.update(cg_haut=dict(a=.6, h=2.95, p=.24, ch=.17, b=2, tr=(.71,), cadre=None, bois=MENU, vit=VIT2, app=0, cc=PM), cg_attique=dict(a=.46, h=1.2, p=.2, ch=0, b=2, tr=(), cadre=None, bois=MENU, vit=VIT2, app=0, cc=CREME),
           cg_ruelle=dict(a=.5, h=2., p=.22, ch=.12, b=2, tr=(.68,), cadre=None, bois=MENU, vit=VIT2, app=1, cc=P_), cg_volet=dict(a=.6, h=2.2, p=.12, ch=.14, b=2, tr=(), cadre=None, bois=PS, vit=lin((176, 164, 144)), app=1, cc=BASE))


# ---- outils : un pan plat de façade, coté par l'abscisse lue sur la photo redressée
def pan(s, a, b, g=0.): a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); return g + np.linalg.norm(b - a) / 2      # g : abscisse du bord gauche ; rend celle du milieu
def plaque(s, x0, x1, z0, z1, col=BL, y=0., e=.035, m="peint"):       # panneau en relief : la face et ses quatre tranches
    X = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; s.faces([(x, y, z) for x, z in X] + [(x, y - e, z) for x, z in X], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], col, m)
def forme(s, P, col, y): s.mur(P, (), col, "peint", y)
def rond(x, z, a, b, n=8): return [(x + a * math.cos(t), z + b * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]
def grille_bois(s, x0, x1, z0, z1, y, nx, Z, col, l=.028, cadre=.06, milieu=0.):       # cadre et petits bois devant une vitre ; Z : hauteurs des traverses
    q = lambda a, b, c, d: s.faces([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], [(0, 1, 2, 3)], col, "peint")
    for a, b, c, d in ((x0, x0 + cadre, z0, z1), (x1 - cadre, x1, z0, z1), (x0 + cadre, x1 - cadre, z0, z0 + cadre), (x0 + cadre, x1 - cadre, z1 - cadre, z1)): q(a, b, c, d)
    for k in range(1, nx): x = x0 + cadre + (x1 - x0 - 2 * cadre) * k / nx; w = milieu if milieu and 2 * k == nx else l; q(x - w / 2, x + w / 2, z0 + cadre, z1 - cadre)
    for z in Z: s.faces([(a, y + .012, b) for a, b in ((x0 + cadre, z - l / 2), (x1 - cadre, z - l / 2), (x1 - cadre, z + l / 2), (x0 + cadre, z + l / 2))], [(0, 1, 2, 3)], col, "peint")


def garde(s, a, b, z, h, orne=True):                                 # garde-corps de fer du lieu : barreaux droits serrés (bande sans volute de la texture commune) ; orne : deux frises et des paires de montants à losange
    a, b = np.array(a, float), np.array(b, float); d = float(np.linalg.norm(b - a)); e = (b - a) / d; o = np.array([-e[1], e[0]]) * .022; n = max(1, round(d / .46)); q = lambda z0, z1, v0, v1: s.faces([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], FER, "garde_fer", True, [(0, v0), (n, v0), (n, v1), (0, v1)])
    if orne: q(z + .03, z + .15, .77, .9); q(z + h - .15, z + h - .03, .77, .9)
    q(z + (.15 if orne else .06), z + h - (.15 if orne else .03), .6, .66); [s.barre((*a, z + k), (*b, z + k), .022, FER, "peint") for k in ((.03, .15, h - .15) if orne else (.06,))]; s.barre((*a, z + h), (*b, z + h), .045, FER, "peint")
    for k in range(round(d / 1.75) if d > .9 else 0):
        c = d * (k + .5) / round(d / 1.75)
        for w in (-.2, .2) if orne else (0,):
            p = a + e * (c + w); s.barre((*p, z), (*p, z + h - (.15 if orne else 0)), .032, FER, "peint")
            if orne: m = z + h * .52; [s.faces([(*(p + g * o), m - .06), (*(p + g * o + e * .045), m), (*(p + g * o), m + .06), (*(p + g * o - e * .045), m)], [(0, 1, 2, 3)[::-g]], FER, "peint") for g in (1, -1)]


def croisee(nom):                                                    # fenêtre des étages : chambranle et vitre de l'outil commun, appui et menuiserie redessinés sans recouvrement
    f = FEN[nom]; s = C.fenetre(nom); a, h, p = f["a"], f["h"], f["p"]; y = .04 if f["app"] else 0.; s.faces([(-a, y, 0), (a, y, 0), (a, p, 0), (-a, p, 0)], [(0, 1, 2, 3)], f["cc"], "orne"); grille_bois(s, -a, a, .005, h, p - .045, f["b"], [h * t for t in f["tr"]], f["bois"], .1, .09); return s
for k in ("cg_haut", "cg_attique", "cg_ruelle", "cg_volet"): V.MODELES[k] = croisee; V.OPAQUES[k] = 1
@modele(False)
def cg_applique(_): s = Bat("cg_applique"); s.boite((0, -.05, 0), (.03, .05, .5), lin((150, 152, 150)), "peint", evase=(2.6, 1.6)); return s
@modele(False)
def cg_balconnet(_):                                                 # balconnet du deuxième étage : dalle, deux consoles, grille de fer
    s = Bat("cg_balconnet"); s.boite((0, -.225, -.13), (1.8, .45, .13), PS, "orne"); [garde(s, a, b, 0., .95) for a, b in (((-.84, -.01), (-.84, -.38)), ((-.84, -.38), (.84, -.38)), ((.84, -.38), (.84, -.01)))]; [s.boite((x, -.14, -.47), (.15, .14, .34), PS, "orne", evase=(1., 2.2)) for x in (-.7, .7)]; return s
@modele(False)
def cg_modillon(_):                                                  # console de corniche, un mètre de côté : dessous, devant et flancs
    s = Bat("cg_modillon"); K = [(0, 0), (-.35, 0), (-1, .7), (-1, 1), (0, 1)]; s.faces([(e * .5, y, z) for e in (-1, 1) for y, z in K], [(0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (0, 1, 2, 3, 4), (9, 8, 7, 6, 5)], PS * .95, "orne"); return s
@modele(False)
def cg_menu(_):                                                      # porte-menu : cadre sombre à fronton arrondi, fond de papier sans texte
    s = Bat("cg_menu"); K = [(-.44, 0), (.44, 0), (.44, .62), (.3, .8), (.12, .87), (-.12, .87), (-.3, .8), (-.44, .62)]; n = len(K); s.faces([(x, 0, z) for x, z in K] + [(x, -.14, z) for x, z in K], [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], lin((44, 44, 46)), "peint"); forme(s, [(x * .8, .07 + z * .82) for x, z in K], lin((226, 212, 186)), -.175); return s
@modele(False)
def cg_vitrine(_):                                                   # entresol : deux vantaux à petits bois, 1 m × 1 m à l'échelle
    s = Bat("cg_vitrine"); s.mur(rect(-.5, .5, 0, 1), (), lin((92, 86, 82)), "verre", 0.); grille_bois(s, -.5, .5, 0, 1, -.045, 4, (.2, .4, .6, .8), lin((58, 55, 56)), .028, .05, .075); return s


# ---- les morceaux de la façade blanche ; x0, x1 : bords dans le repère du pan
def cannele(s, x0, x1, z0=23.52, z1=25.3, n=4):                      # pilastre cannelé de l'entresol
    plaque(s, x0, x1, z0, z1, e=.07); w = x1 - x0; [s.mur(rect(x - .014, x + .014, z0 + .35, z1 - .1), (), GR * .82, "peint", -.1) for x in (x0 + w * (k + .5) / n for k in range(n))]; plaque(s, x0 - .03, x1 + .03, 23.4, z0 + .12, e=.1)
def feuilles(s, x0, x1, z, h=.2):                                    # chapiteau à volutes turquoise
    w = x1 - x0; m = (x0 + x1) / 2; plaque(s, x0 - .03, x1 + .03, z, z + h, TQ_C, e=.1); plaque(s, x0 - .06, x1 + .06, z + h, z + h + .05, GR, e=.13); [forme(s, rond(x, z + h * .62, .075, .085), TQ * .9, -.135) for x in (x0 + .02, x1 - .02)]; forme(s, [(m - w * .22, z + h * .8), (m, z - .02), (m + w * .22, z + h * .8)], TQ, -.135)
def guirlande(s, x, z, w=.3, h=.42): forme(s, [(x - w, z + h), (x - w * .75, z + h * .45), (x - .1, z + .04), (x, z), (x + .1, z + .04), (x + w * .75, z + h * .45), (x + w, z + h)], TQ, -.145); forme(s, rond(x, z + h * .62, .13, .1), TQ_C, -.18)
def frise_pile(s, x0, x1, z0=25.6, z1=25.93): plaque(s, x0, x1, z0, z1, lin((206, 212, 204)), e=.1); m = (x0 + x1) / 2; w = (x1 - x0) / 2 - .16; plaque(s, m - w * .62, m + w * .62, z0 + .09, z1 - .07, TQ_C, -.1, .035); [forme(s, rond(m + e * w, (z0 + z1) / 2, .055, .055, 6), BR_C, -.135) for e in (-1, 1)]
def pile_haute(s, x0, x1, guir=True, marge=.05):                     # pile ornée de l'entresol : deux pilastres cannelés, panneau, frise
    p = .3 if x1 - x0 < 1.5 else .42; cannele(s, x0 + marge, x0 + marge + p, n=4 if p < .4 else 5); cannele(s, x1 - marge - p, x1 - marge, n=4 if p < .4 else 5); e = .05 if x1 - x0 < 1.2 else .09; a, b = x0 + marge + p + e, x1 - marge - p - e; plaque(s, a, b, 23.62, 25.12); s.cadre(a, b, 23.62, 25.12, .04, -.035, .03, BL, "peint") if e > .06 else None
    feuilles(s, x0 + marge, x0 + marge + p, 25.3); feuilles(s, x1 - marge - p, x1 - marge, 25.3); guirlande(s, (x0 + x1) / 2, 25.08, min(.3, (b - a) / 2 + .02)) if guir else None; frise_pile(s, x0 + .02, x1 - .02)
def panneaux3(s, x0, x1): [plaque(s, x0, x1, a, b) for a, b in ((23.48, 23.71), (23.79, 24.89), (24.97, 25.14))]      # les trois panneaux de part et d'autre d'une fenêtre de l'entresol
def pile_basse(s, x0, x1, appl=True):                                # pile du rez-de-chaussée : deux pilastres, panneau, applique
    p = min(.27, (x1 - x0) * .22)
    for a in (x0 + .05, x1 - .05 - p): plaque(s, a, a + p, ZS, 22.68, e=.04); [plaque(s, a - .02, a + p + .02, z, z + h, GR * c, -.04, e) for z, h, c, e in ((20.56, .03, .9, .035), (22.33, .035, .9, .035), (22.41, .04, .95, .05))]
    a, b = x0 + .05 + p + .11, x1 - .05 - p - .11; plaque(s, a, b, 20.53, 22.2); plaque(s, a, b, 22.4, 22.6); s.copie("cg_applique", ((x0 + x1) / 2, -.03, 21.68)) if appl else None
def demi_pile(s, x0, x1): plaque(s, x0, x1, ZS, 22.68, e=.04); [plaque(s, x0 - .02, x1 + .02, z, z + h, GR * .92, -.04, e) for z, h, e in ((20.56, .03, .035), (22.33, .035, .035), (22.41, .04, .05))]
def bloc_bas(s, x0, x1, inverse=False):                              # bloc d'angle du rez-de-chaussée, en légère saillie : une colonne de trois panneaux, un grand panneau avec applique
    s.boite(((x0 + x1) / 2, -.02, ZS), (x1 - x0, .1, 23.06 - ZS), GR, "peint", dessous=False); w = x1 - x0; c = x0 + w * .52 if not inverse else x1 - w * .52; g, d = ((x0 + .1, c - .06), (c + .06, x1 - .1)) if not inverse else ((c + .06, x1 - .1), (x0 + .1, c - .06))
    [plaque(s, *g, a, b, y=-.07) for a, b in ((20.5, 20.9), (21., 22.46), (22.56, 22.96))]; plaque(s, *d, 20.5, 22.96, y=-.07); s.copie("cg_applique", (sum(d) / 2, -.1, 21.68))
def baie_basse(s, x0, x1, g):                                        # grande baie à petits carreaux : six colonnes, une demi-rangée puis six ; allège à trois panneaux
    y = .3; s.mur(rect(x0, x1, ZS, ZO), (), VIT, "verre", y); h = (ZO - ZS - .16) / 6.5; grille_bois(s, x0, x1, ZS, ZO, y - .045, 6, [ZS + .08 + h * k for k in range(1, 7)], BR_C, .03, .085); K = [(x0, ZS), (x0, ZO), (x1, ZO), (x1, ZS)]; s.ruban(K[::-1], 0., K[::-1], y, BR_C, "peint"); s.boite(((x0 + x1) / 2, .13, ZS - .05), (x1 - x0, .34, .06), BR_C, "peint")
    [s.ruban(k, 0., k, .075, BR, "peint") for k in ([(x1, g - .5), (x1, ZS)], [(x0, ZS), (x0, g - .5)])]; s.mur(rect(x0, x1, g - .5, ZS - .04), (), BR, "peint", .06); w = (x1 - x0 - .16) / 3; [plaque(s, x0 + .08 + w * k + .04, x0 + .08 + w * (k + 1) - .04, g + .22, ZS - .12, BR * 1.12, .06, .035) for k in range(3)]; plaque(s, x0, x1, g - .5, g + .13, BR, .06, .04)
def baie_haute(s, x, place=False, l=.57):                            # fenêtre de l'entresol dans son tableau blanc, panneaux de côté, cadre à crossettes ou frise turquoise
    s.copie("cg_vitrine", (x, .24, ZE), 0, (2 * l, 1, ZF - ZE)); K = rect(x - l, x + l, ZE, ZF); s.ruban([K[1], K[2], K[3], K[0]], 0., [K[1], K[2], K[3], K[0]], .24, BL, "peint"); s.cadre(x - l - .06, x + l + .06, ZE, ZF + .06, .06, 0., .04, BL, "peint", bas=False)
    panneaux3(s, x - l - .36, x - l - .14); panneaux3(s, x + l + .14, x + l + .36)
    if not place: s.cadre(x - l - .5, x + l + .5, ZE, 25.33, .055, 0., .06, BL, "peint", bas=False); [plaque(s, x + e * (l + .47) - .085, x + e * (l + .47) + .085, 25.17, 25.34, BL, -.06, .03) for e in (-1, 1)]; return K
    s.cadre(x - l - .46, x + l + .46, ZE, 25.31, .05, 0., .05, BL, "peint", bas=False); plaque(s, x - l - .5, x + l + .5, 25.57, 25.93, TQ, e=.05); forme(s, rond(x, 25.75, .44, .1, 10), lin((206, 214, 204)), -.09); s.cadre(x - l - .5, x + l + .5, 25.57, 25.93, .035, -.05, .04, BL, "peint"); forme(s, [(x - .52, 25.53), (x - .3, 25.37), (x - .1, 25.4), (x, 25.34), (x + .1, 25.4), (x + .3, 25.37), (x + .52, 25.53)], TQ_C * .92, -.06); return K


def bande(s, P, z, R_, col, m="peint"): C.ceinture(s, P, z, R_, col, m, True)
def coupe(d): u = (R2 - BOUT) / np.linalg.norm(R2 - BOUT); e = L[0] - BOUT; e = e / np.linalg.norm(e); return BOUT + u * d / abs(u[0] * e[1] - u[1] * e[0])      # point de la limite mitoyenne à d en arrière de la façade
def bouchon(s, p, dirn, K, col, m="orne", e=-1): s.face(p[0], p[1], math.atan2(dirn[1], dirn[0])); K = [(e * x, z) for x, z in K]; s.mur(K, (), col, m); s.fin()      # bout d'une moulure, vu dans l'axe du mur ; K : profil (saillie, hauteur)


# ---- le rez-de-chaussée et l'entresol
def facade_place(s, g):
    for k in range(len(PLACE)):                                      # piles et travées, de gauche à droite ; l'abscisse t se compte depuis l'angle
        a, b = L[k], L[k + 1]; t0, t1 = T[k], (*T, 0.)[k + 1]; m = (t0 + t1) / 2; pan(s, a, b); l = float(np.linalg.norm(b - a)); f = lambda t: (m - t) * l / (t0 - t1); trav = [i for i, (u, v) in enumerate(RDC_P) if t1 < u and v < t0]
        if trav:
            o0, o1 = (f(t) for t in RDC_P[trav[0]][::-1]); x = f(AXE_P[trav[0]]); H = baie_haute(s, x, True, .59); s.mur([(-l / 2, ZS), (o0, ZS), (o0, ZO + .05), (o1, ZO + .05), (o1, ZS), (l / 2, ZS), (l / 2, ZC + .02), (-l / 2, ZC + .02)], [H], GR, "peint")
            demi_pile(s, -l / 2 + .03, o0 - .05); demi_pile(s, o1 + .05, l / 2 - .03); plaque(s, -l / 2 + .05, l / 2 - .05, 22.83, 23.02); xo = (o0 + o1) / 2
            for e in (-1, 1): forme(s, [(xo + e * q, z) for q, z in ((.16, 22.86), (.16, 23.05), (.4, 23.1), (.78, 23.0), (.66, 22.93), (.45, 22.86))][::e], TQ, -.065)      # rinceau turquoise et cartouche au-dessus de la porte
            forme(s, rond(xo, 22.95, .13, .14), lin((214, 200, 168)), -.1); zp = g + .05; y = .34; s.mur(rect(o0, o1, zp - .6, ZO + .05), (), VIT * .8, "verre", y); K = [(o1, zp - .6), (o1, ZO + .05), (o0, ZO + .05), (o0, zp - .6)]; s.ruban(K, 0., K, y, BR_C, "peint")
            w = (o1 - o0) / 4; [grille_bois(s, o0 + w * q, o0 + w * (q + 1), zp, 22.1, y - .06, 2, [zp + .75 + (22.1 - zp - .75) * j / 5 for j in range(5)], BR_C, .025, .06) for q in range(4)]; [s.mur(rect(o0 + w * q + .05, o0 + w * (q + 1) - .05, zp + .06, zp + .7), (), BR, "peint", y - .03) for q in range(4)]; grille_bois(s, o0, o1, 22.1, ZO + .05, y - .06, 4, (), BR_C, .04, .06); s.boite((xo, .13, g - .6), (o1 - o0, .34, .65), lin((170, 166, 158)), "beton")
            for u, v in ((-l / 2, o0), (o1, l / 2)): plaque(s, u, v, g - .6, ZS, BR, 0., .05)
        elif k == 0:                                                 # bout du décor, contre la colonne du passage
            s.mur(rect(-l / 2, l / 2, ZS, ZC + .02), (), GR, "peint"); plaque(s, -.3, .2, ZS, 22.68, e=.05); plaque(s, -.34, .24, 22.7, 23.02, e=.1); cannele(s, -.3, .1, n=0); feuilles(s, -.3, .1, 25.3, .12); plaque(s, -l / 2, l / 2, g - .6, ZS, BR, 0., .05); s.copie("cg_menu", (-.05, -.06, 21.15), 0, (.8, 1, 1))
        else:
            s.mur(rect(-l / 2, l / 2, ZS, ZC + .02), (), GR, "peint"); pile_haute(s, -l / 2, l / 2); w = (l - .14) / 3
            for q in range(3):                                       # trois colonnes de panneaux, la médiane plus étroite
                n = w * (.86 if q == 1 else 1.07); x = (q - 1) * (l - .14) / 3; plaque(s, x - n / 2 + .05, x + n / 2 - .05, 20.5, 22.66 if q != 1 else 22.45); plaque(s, x - n / 2 + .05, x + n / 2 - .05, 22.8, 23.0)
            s.copie("cg_applique", (0, -.03, 21.85)); plaque(s, -l / 2, l / 2, g - .6, ZS, BR, 0., .05); s.copie("cg_menu", (0, -.05, 21.02)) if t1 < 5 else None
        s.fin()


def facade_droite(s, a, b, rdc, axes, g0, g1, porte=None, coins=((0, 1.15), (10.33, 11.64)), guir=(False, True), retrait=False):      # le mur du milieu et le retour, d'un seul plan
    c = pan(s, a, b); l = 2 * c; g = lambda x: g0 + (g1 - g0) * (x + c) / l; H = [baie_haute(s, x - c) for x in axes]; Q = [(-c, ZS)]
    for x0, x1 in rdc: Q += [(x0 - c, ZS), (x0 - c, ZO), (x1 - c, ZO), (x1 - c, ZS)]
    s.mur([*Q, (c, ZS), (c, ZC + .02), (-c, ZC + .02)], H, GR, "peint")
    for i, (x0, x1) in enumerate(rdc):
        if i != porte: baie_basse(s, x0 - c, x1 - c, g(x0 - c))
        else: porche(s, x0 - c, x1 - c, g(x0 - c))
        plaque(s, x0 - c - .02, x1 - c + .02, 22.79, 23.)
    bas = [coins[0][1] if coins else 0., *(v for r in rdc for v in r), coins[1][0] if coins else l]
    for i, (x0, x1) in enumerate(zip(bas[::2], bas[1::2])):
        x0, x1 = x0 - c, x1 - c; plaque(s, x0, x1, min(g(x0), g(x1)) - .6, ZS, BR, 0., .05); plaque(s, x0 + .1, x1 - .1, 22.79, 23.)
        pile_basse(s, x0, x1) if x1 - x0 > .75 else demi_pile(s, x0 + .07, x1 - .07)
    for i, (x0, x1) in enumerate(zip(axes, axes[1:])): plaque(s, x0 + .57 + .6 - c, x1 - .57 - .6 - c, 23.47, 25.3)      # grands panneaux entre les fenêtres de l'entresol
    for (x0, x1), gu, inv in zip(coins, guir, (False, True)): bloc_bas(s, x0 - c, x1 - c, inv) if x1 - x0 > 1 else pied(s, x0 - c, x1 - c); pile_haute(s, x0 - c, x1 - c, gu, .06 if x1 - x0 > 1 else .02) if x1 - x0 > 1 else pilier(s, x0 - c, x1 - c, inv); plaque(s, x0 - c, x1 - c, min(g(x0 - c), g(x1 - c)) - .6, ZS, BR, 0., .12)
    lo, hi = (coins[0][1] - c, coins[1][0] - c if coins[1][1] - coins[1][0] > 1 else c) if coins else (-c, c)
    for z, h, e in ((25.38, .05, .05), (25.47, .06, .09)): plaque(s, lo, hi, z, z + h, GR * .95, 0., e)
    plaque(s, lo, hi, 25.55, ZC + .01, BL, 0., .04); s.fin()


def pied(s, x0, x1): s.boite(((x0 + x1) / 2, -.02, ZS), (x1 - x0, .1, 23.06 - ZS), GR, "peint", dessous=False); plaque(s, x0 + .05, x1 - .05, 20.5, 22.94, y=-.07); s.copie("cg_applique", ((x0 + x1) / 2, -.1, 21.68))      # bout du retour, en bas : un seul panneau lisse et son applique
def pilier(s, x0, x1, nu):                                           # et à l'entresol : pilastres et chapiteaux côté place ; côté ruelle, un pied-droit blanc à panneau, sans ornement
    if nu: plaque(s, x0 + .02, x1, 23.4, 25.3, e=.06); s.cadre(x0 + .09, x1 - .07, 23.62, 25.12, .04, -.06, .03, BL, "peint"); plaque(s, x0 - .01, x1 + .02, 25.3, 25.37, e=.1); return
    cannele(s, x0 + .04, x0 + .3); cannele(s, x1 - .3, x1 - .04); feuilles(s, x0 + .04, x0 + .3, 25.3); feuilles(s, x1 - .3, x1 - .04, 25.3); frise_pile(s, x0 + .02, x1 - .02)


def porche(s, x0, x1, g, p=.95):                                     # l'entrée en retour : porche peu profond, plafond clair, imposte vitrée, porte de bois vitrée
    zp = g + .32; K = [(x1, g - .5), (x1, ZO), (x0, ZO), (x0, g - .5)]; s.ruban(K, 0., K, .12, BR_C, "peint"); K = [(x1 - .05, g - .5), (x1 - .05, ZO - .05), (x0 + .05, ZO - .05), (x0 + .05, g - .5)]; s.ruban(K, .12, K, p, CREME * .92, "peint"); s.boite(((x0 + x1) / 2, .5, g - .5), (x1 - x0, 1., .66), lin((166, 162, 154)), "beton"); s.boite(((x0 + x1) / 2, .66, g - .4), (x1 - x0 - .1, .66, .72), lin((174, 170, 162)), "beton")
    s.mur(rect(x0, x1, g - .5, ZO), (), VIT, "verre", p); grille_bois(s, x0 + .05, x1 - .05, 21.95, ZO - .05, p - .05, 4, (), BR_C, .03, .07, .1); m = (x0 + x1) / 2; [grille_bois(s, a, b, zp, 21.95, p - .05, 2, [zp + .75 + .3 * j for j in range(4)], BOIS, .035, .09) for a, b in ((x0 + .05, m), (m, x1 - .05))]; [s.mur(rect(a, b, zp, zp + .7), (), BOIS * .9, "bois", p - .085) for a, b in ((x0 + .05, m - .01), (m + .01, x1 - .05))]


def nom(s):                                                          # LA CIGALE, lettres dorées posées sur la corniche, le C plus grand
    k = 3; a, b = L[k], L[k + 1]; pan(s, a, b); x = -1.3
    for c, l, h in (("L", .22, .44), ("A", .26, .44), (" ", .1, 0), ("C", .4, .66), ("I", .08, .44), ("G", .28, .44), ("A", .26, .44), ("L", .22, .44), ("E", .24, .44)):
        z = 23.42 if c == "C" else 23.5
        for t in ({"C": "4,5 3,6 1,6 0,5 0,1 1,0 3,0 4,1"} | C.TRAITS)[c].split("|") if c != " " else (): Q = [tuple(map(float, q.split(","))) for q in t.split()]; Q = [(x + u / 4 * l, -.3, z + v / 6 * h) for u, v in Q]; [s.barre(p, q, .06, ORC, "peint") for p, q in zip(Q, Q[1:])]
        x += l + .075
    s.boite((0, -.28, 23.36), (2.6, .05, .06), FER, "peint"); s.fin()


def dais(s, g):                                                      # dais de toile blanche devant l'entrée de la place : berceau, lambrequin, quatre pieds
    k = 5; pan(s, L[k], L[k + 1]); m, l0 = (T[k] + T[k + 1]) / 2, 1.09; x = m - 3.1; n = 9; K = [(x - l0 * math.cos(t), 22.27 + .58 * math.sin(t) ** .8) for t in np.linspace(0, math.pi, n)]; p = -1.66; lis = lin((96, 140, 126))
    s.faces([(a, y, z) for y in (p, -.24) for a, z in K], [(j + 1, n + j + 1, n + j, j) for j in range(n - 1)], TOILE, "peint", True); s.mur([*K[::-1]], (), TOILE, "peint", p); s.faces([(a, y, z - .03) for y in (p, -.24) for a, z in K], [(j, n + j, n + j + 1, j + 1) for j in range(n - 1)], TOILE * .7, "peint", True)
    for a, b, q in (((x - l0, p), (x + l0, p), 11), ((x - l0, -.24), (x - l0, p), 7), ((x + l0, p), (x + l0, -.24), 7)):      # lambrequin festonné, un liseré vert
        a, b = np.array(a), np.array(b); U = [a + (b - a) * i / (2 * q) for i in range(2 * q + 1)]; V_ = [(*u, 22.27) for u in U] + [(*u, 22.13 - .05 * (i % 2)) for i, u in enumerate(U)]; N = 2 * q + 1; F = [(N + i, N + i + 1, i + 1, i) for i in range(N - 1)]; s.faces(V_, F, TOILE * .96, "peint", True); d = (b - a) / np.linalg.norm(b - a); o = np.array([d[1], -d[0]]) * .012; W = [(v[0] - o[0] * 1.2, v[1] - o[1] * 1.2, v[2]) for v in V_]; s.faces(W, [f[::-1] for f in F], TOILE * .75, "peint", True); s.barre((*(a + o), 22.27), (*(b + o), 22.27), .022, lis, "peint")
    for a in (-1, 1): s.barre((x + a * (l0 - .05), p + .05, g - .3), (x + a * (l0 - .05), p + .05, 22.25), .05, TOILE * .9, "peint"); s.barre((x + a * (l0 - .05), -.2, g - .3), (x + a * (l0 - .05), -.2, 22.25), .05, TOILE * .9, "peint")
    s.fin()


# ---- l'immeuble : balcon filant, deux étages, corniche à modillons, attique
def etages(s):
    v = lambda i, j, d: L[i] + (L[j] - L[i]) / np.linalg.norm(L[j] - L[i]) * d; F_ = ((.18, 23.27), (.265, 23.28), (.265, 23.37), (.12, 23.385))
    for K in ((L[6], L[7], v(7, 8, 1.15)), (v(8, 7, 1.31), L[8], v(8, 9, .7)), (v(9, 8, .5), L[9]), L[2:4], L[4:6]): K = np.array(K); bande(s, K, 0, F_, TQ * .7); bouchon(s, K[-1], K[-1] - K[-2], F_, TQ * .7); bouchon(s, K[0], K[0] - K[1], F_, TQ * .7, e=1)      # filet turquoise au droit des piles
    n = 9; P = L[:n + 1]; U = C.cote(np.vstack([BOUT, P]), -.22); X = C.cote(np.vstack([BOUT, P]), 0.); U[0] = coupe(.22)      # U : le nu du mur, 22 cm en retrait de l'habillage ; le mur passe au-dessus du passage
    bande(s, P, 0, CORB, BL * .93); bande(s, P, 0, ((.22, 23.32), (.0, ZE)), ZN, "zinc")
    bande(s, X, 0, ((0, ZC), (.05, ZC + .02), (.09, 26.1), (.15, 26.17)), BL * .92); bande(s, X, 0, (*CORN, (-.22, ZB)), PS, "orne")
    Y = C.cote(X, .34); fin = [Y[-1], C.cote(X, -.2)[-1]]; YY = [*Y, fin[1]]
    for a, b in zip(YY, YY[1:]):
        garde(s, a, b, ZB + .02, .96)
    def murs(a, b, X_, col=P_, za=ZB - .1, zb=ZT + .1, bal1=False):       # un pan d'étages : portes-fenêtres sur le balcon, fenêtres à balconnet
        m = pan(s, a, b); l = 2 * m; H = []
        for x in X_:
            for z in (ZB + .06, 31.1): H.append(s.baie("cg_haut", x - m, z)); s.boite((x - m, -.03, z + 3.12), (1.58, .13, .07), PS, "orne")
            s.copie("cg_balconnet", (x - m, 0, 31.1)); s.copie("cg_balconnet", (x - m, 0, ZB + .06)) if bal1 else None
        s.mur(rect(-l / 2, l / 2, za, zb), H, col, "tuffeau"); s.fin(); return l
    for k in range(len(U) - 1):
        a, b = U[k], U[k + 1]; l = np.linalg.norm(b - a); X_ = ()
        if k <= 7: t0, t1 = (15.8, *T, 0.)[k:k + 2]; X_ = [(t0 - t) * l / (t0 - t1) for t in AXE_P if t1 < t < t0]
        if k == 8: X_ = [x - .22 for x in AXE_O]
        if k == 9: X_ = [x - .22 for x in AXE_S]
        murs(a, b, X_, P_ if k < 8 else PO)
    murs(C.cote(L[-2:], -.22)[0], C.cote(L[-2:], -.22)[1], AXE_R, PO, bal1=True, za=ZC, zb=35.2); a, b = U[-1], C.cote(L[-2:], -.22)[0]; pan(s, a, b); l = np.linalg.norm(b - a); s.mur(rect(-l / 2, l / 2, ZC - .05, 37.4), (), PM, "tuffeau"); s.fin()
    v = (L[9] - L[8]) / np.linalg.norm(L[9] - L[8]); bouchon(s, X[-1], v, ((-.22, ZB), (-.22, 26.17), *CORN), PS); bouchon(s, X[-1], v, ((-.22, 26.17), (-.22, ZC + .02), (.05, ZC + .02), (.09, 26.1), (.15, 26.17)), BL * .92, "peint"); bouchon(s, X[-1], v, ((0, ZE), *CORB), BL * .92, "peint"); bouchon(s, U[-1], v, ((0, ZT + .7), (0, ZT - .12), (.08, ZT - .1), (.12, ZT + .3), (.62, ZT + .34), (.74, ZT + .66), (.74, ZT + .7)), PS)
    v = BOUT - L[0]; bouchon(s, BOUT, v, ((-.22, ZB), (-.22, 26.17), *CORN), PS, e=1); bouchon(s, U[0], v, ((0, ZT + .7), (0, ZT - .12), (.08, ZT - .1), (.12, ZT + .3), (.62, ZT + .34), (.74, ZT + .66), (.74, ZT + .7)), PS, e=1)
    # corniche : moulure, modillons, larmier ; garde-corps de la terrasse d'attique
    bande(s, U, 0, ((0, ZT - .12), (.08, ZT - .1), (.1, ZT), (.12, ZT + .3), (.62, ZT + .34), (.66, ZT + .42), (.74, ZT + .66), (.74, ZT + .7), (-.3, ZT + .72)), PS, "orne"); W = C.cote(U, .1)
    for a, b in zip(W, W[1:]):
        m = pan(s, a, b); n = max(2, round((2 * m - .44) / .37) + 1); [s.copie("cg_modillon", (x, 0, ZT + .02), 0, (.17, .46, .28)) for x in np.linspace(-m + .22, m - .22, n)]; s.fin()
    Y = C.cote(U, .66); YY = [*Y, C.cote(U, .02)[-1]]; z = ZT + .72
    for a, b in zip(YY, YY[1:]): garde(s, a, b, z, .92, False)
    Z_ = C.cote(U, -.18); Z_[0] = coupe(.4)                                             # attique, en léger retrait sous l'égout du toit
    for k in range(len(Z_) - 1):
        a, b = Z_[k], Z_[k + 1]; m = pan(s, a, b); H = []
        if k <= 7: t0, t1 = (15.8, *T, 0.)[k:k + 2]; H = [s.baie("cg_attique", (t0 - t) / (t0 - t1) * 2 * m - m, ZT + .82) for t in AXE_P if t1 < t < t0]
        s.mur(rect(-m, m, z - .1, 37.4), H, CREME, "peint"); s.fin()
    bande(s, Z_, 0, ((0, 37.12), (.1, 37.16), (.14, 37.3), (.34, 37.42), (.42, 37.45), (.42, 37.56), (.36, 37.565)), CREME * .9, "orne")
    a, b = C.cote(L[-2:], -.22); pan(s, a, b); m = np.linalg.norm(b - a) / 2; s.mur(rect(-m, m, 35.2, 37.4), [s.baie("cg_attique", AXE_R[0] - m, 35.5)], PO, "tuffeau"); s.grille(AXE_R[0] - m - .55, AXE_R[0] - m + .55, 35.45, 36.35, -.05, pas=.9); C.corniche(s, -m, m, 37.56, .3, .3, col=PS); s.tuyau([(-m + .08, -.1, ZC), (-m + .08, -.1, 37.2)], .055, ZN, "zinc", 6); s.fin()
    pan(s, U[8], U[9]); m = np.linalg.norm(U[9] - U[8]) / 2; s.tuyau([(-m + .42, -.08, ZB), (-m + .42, -.08, ZT - .1)], .055, ZN, "zinc", 6); s.fin()      # descente d'eau près de l'angle de la place


# ---- le passage de gauche (la moitié qui est sous cet immeuble), et la façade de service sur la ruelle
F0, R1, R2, R3 = np.array((418.45, 774.92)) - O, np.array((408.72, 785.41)) - O, np.array((412.2, 788.9)) - O, L[0]
def colonne(s, g):
    u = (BOUT - R3) / np.linalg.norm(BOUT - R3); c = R3 + u * .4; s.dans((*c, 0), math.atan2(u[1], u[0])); s.boite((0, 0, g - .5), (.8, .8, .72), PS, "orne", dessous=False); s.tour([(.4, g + .22), (.4, g + .3), (.345, g + .38), (.34, 22.), (.3, 25.25), (.35, 25.29), (.35, 25.37), (.31, 25.41), (.4, 25.6)], 14, PM, "orne"); s.boite((0, 0, 25.6), (.84, .84, .28), PS, "orne"); s.fin()
def passage(s, g):                                                   # flanc du passage, plafond, entablement
    d = (R2 - R1) / np.linalg.norm(R2 - R1); q = R1 + d * 2.5; h = 25.9; pan(s, BOUT, R3); l = np.linalg.norm(BOUT - R3) / 2; s.mur(rect(-l, l, h, ZC + .02), (), P_, "tuffeau"); s.fin()
    pan(s, q, R3); l = np.linalg.norm(R3 - q) / 2; s.mur(rect(-l, l, g - .6, h), (), P_ * .92, "tuffeau"); s.fin(); s.faces([(*R2, h), (*q, h), (*R3, h), (*BOUT, h)], [(0, 1, 2, 3)], P_ * .8, "tuffeau"); return q, h


def ruelle(s, q, h):
    m = pan(s, F0, R1); g = lambda x: 18.55 + .6 * (x + m) / (2 * m); H = []; ZR = 38.2
    for i, x in enumerate((2.6, 5.4, 8.2, 11., 13.4)):               # cinq travées, quatre étages ; baies fermées de volets au rez-de-chaussée, porte bleue sous un petit fronton
        x -= m
        if i == 2: H.append(rect(x - .75, x + .75, 19., 22.3)); s.mur(rect(x - .75, x + .75, 19., 22.3), (), lin((40, 66, 104)), "bois", .15); K = [(x + .75, 19.), (x + .75, 22.3), (x - .75, 22.3), (x - .75, 19.)]; s.ruban(K, 0., K, .15, BASE, "tuffeau"); s.mur(rect(x - .6, x + .6, 21.6, 22.2), (), VIT, "verre", .11); s.faces([(x - 1.15, -.22, 22.55), (x + 1.15, -.22, 22.55), (x, -.22, 23.1), (x - 1.15, 0, 22.55), (x + 1.15, 0, 22.55), (x, 0, 23.1)], [(0, 1, 2), (1, 4, 5, 2), (3, 0, 2, 5), (3, 4, 1, 0)], BASE, "orne")
        elif i == 4: H.append(rect(x - .55, x + .55, 19.1, 21.9)); s.mur(rect(x - .55, x + .55, 19.1, 21.9), (), lin((206, 204, 196)), "bois", .15); K = [(x + .55, 19.1), (x + .55, 21.9), (x - .55, 21.9), (x - .55, 19.1)]; s.ruban(K, 0., K, .15, BASE, "tuffeau"); s.cadre(x - .72, x + .72, 19.1, 22.07, .17, 0., .06, P_, "tuffeau", bas=False); s.boite((x, -.1, 22.07), (1.7, .2, .14), P_, "orne")
        else: H.append(s.baie("cg_volet", x, 19.9))
        for z, k in ((24., 1.), (27.6, 1.12), (31.6, 1.), (35.2, .82)): H.append(s.baie("cg_ruelle", x, z, 0., 1., k)); s.grille(x - .55, x + .55, z, z + .9, -.09, pas=.9) if i > 2 and z < 35 else None
    s.mur(rect(-m, m, 23.2, ZR), [k for k in H if k[0][1] > 23.3 or k[1][1] > 23.3], OCRE, "peint"); s.mur(rect(-m, m, 18., 23.2), [k for k in H if min(p[1] for p in k) < 23.], BASE, "tuffeau"); s.bandeau(-m, m, 23.3, .1, .2, col=BASE); C.corniche(s, -m, m, ZR + .02, .3, .35, col=BASE); s.tuyau([(-m + 4., -.08, 18.6), (-m + 4., -.08, 37.8)], .06, ZN, "zinc", 6); s.fin()
    m = pan(s, R1, R2); xq = -m + 2.5; x = xq + 1.85; H = []
    for z, k in ((27.4, 1.4), (31.4, 1.25), (35.2, 1.), (38.2, .8)): H.append(s.baie("cg_attique", x, z, 0., 1., k))      # petites fenêtres de l'escalier, au-dessus du passage
    s.mur([(-m, 18.4), (xq, 18.4), (xq, h), (m, h), (m, 40.25), (-m, 40.25)], H, OCRE * .97, "peint"); s.boite((.05, .19, 40.2), (2 * m - .1, .5, .16), BASE, "orne"); [plaque(s, xq - .3 - .12 * (k % 2), xq - .01, 19.3 + .42 * k, 19.3 + .42 * k + .4, P_, 0., .035, "tuffeau") for k in range(15)]; plaque(s, xq - .3, m, h, h + .3, P_, 0., .035, "tuffeau"); s.fin()


# ---- le toit : la nappe du relevé, bord d'égout ramené à la hauteur lue au MNS, et les souches de brique
COUR, RUELLE = {1575, 1576, 1580, 1587, 1591, 1593, 1594, 1595, 1609}, {1577, 1578, 1606, 1608, 1611, 1613, 1614, 1620, 1621, 1622}      # murs du relevé : courette et mitoyens ; ruelle et passage
def toit(s):                                                         # chaque ressaut et chaque bord libre reçoit sa joue verticale : le toit reste clos
    q = json.load(open(E + "releve.json"))["cigale"]; bord = np.vstack([BOUT, L]) + O; proche = lambda p, a, b: np.linalg.norm(p - a - (b - a) * np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)); cle = lambda p: (round(p[0], 1), round(p[1], 1)); N, ar = np.array(q["toits"]), {}
    bas = {}; [bas.setdefault(cle(p), []).append(p[2]) for t in N for p in t if p[2] < 43.2]
    for t in N:                                                      # les plateaux du LiDAR sur les souches redescendent au niveau du toit ; l'égout sur rue est à 37,57
        for p in t: p[2] = 37.57 if min(proche(p[:2], a, b) for a, b in zip(bord, bord[1:])) < .25 else min(bas.get(cle(p), [43.2])) if p[2] >= 43.2 else p[2]
    N = [*N, *np.array([[(408.16, 786.01, 40.74), (408.72, 785.41, 40.7), (408.82, 785.48, 40.)], [(408.16, 786.01, 40.74), (408.82, 785.48, 40.), (408.54, 786.28, 40.71)]])]
    for t in N:
        nz = np.cross(t[1] - t[0], t[2] - t[0])[2]; s.faces([tuple(p - [*O, 0]) for p in (t if nz >= 0 else t[::-1])], [(0, 1, 2)], ARD, "ardoise"); g = t.mean(0)[:2]
        for k in range(3): a, b = sorted((t[k], t[(k + 1) % 3]), key=lambda p: (round(p[0], 2), round(p[1], 2))); ar.setdefault((*a[:2].round(2), *b[:2].round(2)), []).append((a, b, g))
    M = [(m["n"], np.array(m["a"]), np.array(m["b"])) for m in q["murs"]]
    def joue(a, b, za, zb, g, col, m):                               # quadrilatère de (a, b) vers le bas, tourné à l'opposé du triangle haut
        if max(a[2] - za, b[2] - zb) < .02: return
        d = b[:2] - a[:2]; K = [(*a[:2] - O, za), (*b[:2] - O, zb), (*b[:2] - O, b[2]), (*a[:2] - O, a[2])]; s.faces(K if (a[:2] - g) @ (d[1], -d[0]) > 0 else K[::-1], [(0, 1, 2, 3)], col, m)
    for l in ar.values():
        if len(l) > 1:
            l = sorted(l, key=lambda x: -x[0][2] - x[1][2]); (a, b, g), (c, d, _) = l[0], l[-1]; joue(a, b, min(a[2], c[2]), min(b[2], d[2]), g, ARD, "ardoise"); continue
        (a, b, g), = l; n = {n for n, c, d in M if proche(a[:2], c, d) < .07 and proche(b[:2], c, d) < .07}
        for q_, w in ((a, b), (b, a)):
            if n & COUR and min(proche(q_[:2], c, d) for c, d in zip(bord, bord[1:])) < .06: a, b = [np.array([*(p[:2] + (w[:2] - p[:2]) * (.3 / np.linalg.norm(w[:2] - p[:2]))), p[2]]) if p is q_ else p for p in (a, b)]
        if n & COUR: z = 25.9 if 1580 in n else 18.; joue(a, b, z, z, g, PM, "tuffeau")
        elif n & RUELLE: z = 40.25 if n & {1606, 1613, 1621} else 38.15; joue(a, b, min(z, a[2]), min(z, b[2]), g, OCRE * .97, "peint")
    for x, y, lx, ly, rz, z0, z1, n in ((409.62, 790.84, 5.1, 1.15, -48.6, 37.6, 44.4, 7), (404., 785.7, .95, 3.4, -20., 40., 44.9, 5), (406.2, 784.5, 1.7, 1.1, -40., 40.5, 45., 3), (403.9, 780.4, 1.1, 4.6, 8., 41., 45.3, 6), (396.7, 779.65, 2.9, .75, 0., 39.4, 43.4, 4), (397.9, 785.9, .75, .5, 12., 38.2, 41.9, 1)):
        s.dans((x - O[0], y - O[1], 0), math.radians(rz)); s.boite((0, 0, z0), (lx, ly, z1 - z0 - .25), BRQ, "brique", dessous=False); s.boite((0, 0, z1 - .25), (lx + .16, ly + .16, .25), BRQ * .8, "peint")
        for k in range(n): u = ((k + .5) / n - .5) * max(lx, ly); s.boite((u, 0, z1) if lx > ly else (0, u, z1), (.24, .24, .4), BRQ * 1.05, "peint", evase=(.75, .75))
        s.fin()


def fait():
    s = Bat("la_cigale", *O, 0., lambda u, v: 19.2); facade_place(s, 19.6); facade_droite(s, L[7], L[8], RDC_O, AXE_O, 19.6, 19.35); facade_droite(s, L[8], L[9], RDC_S, AXE_S, 19.35, 18.95, 2, ((0, .7), (13.5, 14.0)))
    c = pan(s, L[9], L[10]); s.mur(rect(-c, c, ZS, ZC + .02), (), BL, "peint"); s.mur(rect(-c, c, 18.3, ZS), (), BR, "peint"); s.fin(); facade_droite(s, L[10], L[11], RDC_R, AXE_R, 18.95, 18.8, None, ()); bande(s, L[10:], 0, CORB, BL * .93); bande(s, L[10:], 0, ((.22, 23.32), (0, ZE)), ZN, "zinc"); bande(s, L[10:], 0, ((0, ZC), (.09, 26.1), (.2, 26.2), (.2, 26.3), (-.22, 26.34)), BL * .92)
    v = L[11] - L[10]; bouchon(s, L[11], v, ((0, ZE), *CORB), BL * .92, "peint"); bouchon(s, L[11], v, ((-.22, 26.34), (-.22, ZC), (0, ZC), (.09, 26.1), (.2, 26.2), (.2, 26.3)), BL * .92, "peint")      # bouts de moulure contre le voisin
    nom(s); dais(s, 19.6); etages(s); q, h = passage(s, 19.5); colonne(s, 19.55); ruelle(s, q, h); toit(s); return [s]
