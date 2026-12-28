"""Lieux connus de Nantes : le marché de Talensac (1937), l'hôtel de ville, la préfecture et la Cité des Congrès, modelés d'après le LiDAR (cotes, toits) et les photos de rue déjà relues de la maquette (composition des façades) :
    .venv/bin/python -I cartes/jumeau/ville_releve.py        le relevé de l'hôtel de ville, d'abord
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_ville.py -- [talensac|hotel...] </dev/null
Entrée : data/jumeau/ile/ile/ville_releve.json (hôtel de ville). Sorties : data/jumeau/ile/ile/emblemes_ville.glb, repère « île », Y vers le haut, et emblemes_ville.json (place, sources, bâtiments remplacés).
Mécanique de blender_gare.py et des scripts dont il hérite : chaque bâtiment a son repère (u, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié.
Talensac : u descend la halle du nord-ouest au sud-est, v > 0 est le côté du nord-est. Tout y est dessiné à la main sur les cotes du LiDAR : nef voûtée en trois paliers, bas-côtés en gradins de 8 m, auvent, deux bouts à pans coupés.
Hôtel de ville : le volume n'est pas redessiné. Les toits sont ceux que roofer a reconstruits au LiDAR, les murs gardent leur place et leur hauteur ; seule leur composition est refaite (soubassement de granit, baies cintrées,
grandes croisées, pilastres, corniche), et la grille de la cour d'honneur est ajoutée. u vers l'est, v vers le nord.
Préfecture et Cité des Congrès : même habillage que l'hôtel de ville, chacune avec son « style » (travées, niveaux, soubassement, avant-corps à colonnes, ou murs lisses à bandeaux vitrés).
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/ville_essai.glb ; « tout » fait les deux au même endroit. VILLE_BLEND=fichier.blend garde la scène complète, copies comprises."""
import json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_gare as R
A, C, G = R.A, R.C, R.G; B, lin, D, pi, cos, sin, rect, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rect, G.COPIES, G.MODELES
Bat, FEN, OPAQUES, modele = R.Bat, C.FEN, C.OPAQUES, C.modele
BET, BET_C, BET_S, TOIT = lin((190, 186, 176)), lin((212, 209, 200)), lin((150, 147, 140)), lin((176, 176, 172)); VITRE, SOMBRE, NOIR, TOLE = lin((96, 118, 128)), lin((40, 46, 52)), lin((30, 31, 33)), lin((128, 136, 142)); BRIQUE = lin((158, 96, 74))
ALU, ALU_C, BLANC, GRIS_T, BRONZE = lin((168, 172, 174)), lin((196, 200, 200)), lin((228, 228, 222)), lin((142, 146, 148)), lin((104, 100, 92))
TUF, TUF_S, GRANIT, ARD, MENU, FER = lin((232, 226, 212)), lin((208, 200, 184)), lin((170, 160, 144)), G.ARDOISE, lin((224, 224, 218)), lin((36, 40, 42))


# ---- le marché de Talensac : origine au milieu de la halle, sur son axe
SOL_T = G.sol(tuple(range(-80, 81, 8)), (-17, 17), ((21.1, 20.8, 20.6, 20.2, 19.9, 19.6, 19.2, 18.9, 18.5, 18.1, 17.9, 17.6, 17.4, 17.0, 16.6, 16.3, 16.0, 15.7, 15.3, 14.9, 14.4), (20.9, 20.6, 20.2, 20.0, 19.7, 19.4, 19.1, 18.7, 18.3, 17.9, 17.6, 17.2, 16.9, 16.5, 16.1, 15.7, 15.4, 15.0, 14.6, 14.2, 13.8)))
NEF = ((-68.5, -19., 27.9), (-19., 23.5, 26.0), (23.5, 67., 24.2)); W, FLECHE, VB = 8.6, 2.6, 16.2      # paliers de la nef (u0, u1, égout) ; demi-largeur, flèche de la voûte ; mur des bas-côtés
GRADINS = ((-67.9, -57, 24.1, 0), (-57, -49, 23.7, 0), (-49, -41, 24.3, 1), (-41, -33, 23.2, 0), (-33, -21, 22.85, 0), (-21, -13, 22.5, 0), (-13, -5, 22.0, 0), (-5, 3, 22.6, 1), (3, 11, 21.4, 0), (11, 23, 21.1, 0), (23, 31, 20.8, 0), (31, 39, 20.2, 0), (39, 47, 20.8, 1), (47, 55, 19.7, 0), (55, 63, 19.3, 0), (63, 67.6, 19.2, 0))      # bas-côtés : u0, u1, toit, entrée


def voute(z, n=10): r = (W * W + FLECHE * FLECHE) / (2 * FLECHE); return [(v, z + math.sqrt(r * r - v * v) - (r - FLECHE)) for v in np.linspace(-W, W, n + 1)]


def t_nef(s):
    for i, (u0, u1, ze) in enumerate(NEF):
        K = voute(ze); n = len(K); s.faces([(u0, v, z) for v, z in K] + [(u1, v, z) for v, z in K], [(j + 1, j, n + j, n + j + 1) for j in range(n - 1)], TOIT, "beton", True)      # la voûte de béton
        for u, e in ((u0, -1), (u1, 1)):                                 # ses deux pignons : béton, et un vitrage en éventail au-dessus du palier voisin
            s.plan([(u, -W, ze - 4.5), (u, W, ze - 4.5)] + [(u, v, z) for v, z in K[::-1]], (e, 0, 0), BET, "beton"); s.plan([(u + e * .05, -W * .86, ze + .15), (u + e * .05, W * .86, ze + .15)] + [(u + e * .05, v * .86, ze + (z - ze) * .82) for v, z in K[::-1]], (e, 0, 0), VITRE, "verre")
            [s.boite((u + e * .1, v, ze + .1), (.14, .16, FLECHE * (.8 if v == 0 else .62)), BET_C, "peint", dessous=False) for v in (-4.6, -2.3, 0, 2.3, 4.6)]
        for e, vers in ((-1, "s"), (1, "n")):                            # les murs hauts : poteaux de béton, bandeau vitré sous l'égout
            L = (u1 - u0) / 2; s.face((u0 + u1) / 2, e * W, vers); s.mur(rect(-L, L, ze - 6.2, ze), (), BET, "beton"); s.bandeau(-L, L, ze + .1, .35, .3, col=BET_C); nb = max(1, round(2 * L / 4.25)); p = 2 * L / nb
            for k in range(nb): x = -L + (k + .5) * p; s.mur(rect(x - p / 2 + .3, x + p / 2 - .3, ze - 2.25, ze - .45), (), VITRE, "verre", -.04); [s.mur(rect(x - p / 2 + .3, x + p / 2 - .3, ze - 2.25 + t * 1.8 - .03, ze - 2.25 + t * 1.8 + .03), (), BET_C, "peint", -.06) for t in (.33, .66)]
            [s.boite((-L + k * p, -.1, ze - 6.2), (.36, .3, 6.2), BET_C, "peint", dessous=False) for k in range(nb + 1)]; s.fin()
        for u in np.arange(u0 + 5.5, u1 - 3, 10.6): s.boite((u, 0, ze + FLECHE - .12), (2.6, 1.3, .62), BET_C, "zinc")      # lanterneaux du faîte, relevés au LiDAR


def t_bas(s):
    for u0, u1, z, entree in GRADINS:
        for e, vers in ((-1, "s"), (1, "n")):
            uc, du = (u0 + u1) / 2, u1 - u0; g = min(s.sol(u0, e * 17), s.sol(u1, e * 17)); s.boite((uc, e * (W + VB) / 2, g - .6), (du, VB - W, z - g + .6), BET, "beton"); s.boite((uc, e * (VB + .85), z - .24), (du, 1.7, .26), BET_C, "peint")      # le gradin, puis son auvent
            s.face(uc, e * VB, vers); L = du / 2
            if entree: s.mur(rect(-2.9, 2.9, g, g + 3.7), (), NOIR, "orne", -.05); s.mur(rect(-2.6, 2.6, g + 2.7, g + 3.5), (), VITRE, "verre", -.08); [s.boite((x, -.16, g - .2), (.4, .3, z - g - .1), BET_C, "peint", dessous=False) for x in (-3.1, 3.1)]
            else:
                nb = max(1, round(du / 4.)); p = du / nb
                for k in range(nb): x = -L + (k + .5) * p; s.mur(rect(x - p / 2 + .28, x + p / 2 - .28, g + .12, g + 2.75), (), TOLE, "tole", -.05); s.mur(rect(x - p / 2 + .28, x + p / 2 - .28, g + 2.9, min(z - .5, g + 3.7)), (), VITRE, "verre", -.05)
                [s.boite((-L + k * p, -.1, g - .3), (.3, .24, z - g), BET_C, "peint", dessous=False) for k in range(nb + 1)]
            s.fin()


def t_bouts(s):
    # -- bout du nord-ouest : la nef finit en pans coupés à 27,65 m, les boutiques l'entourent à 24,5 m
    g = s.sol(-78, 0) - .6; s.etages([(g, P := [(-67.9, -VB), (-67.8, VB), (-81.5, 2.3), (-81.6, -2.3)]), (24.5, P)], BET, "beton", (False, True)); s.etages([(24.4, Q := [(-68.5, -W), (-68.5, W), (-74.3, 2.8), (-74.3, -2.8)]), (27.65, Q)], BET, "beton", (False, True)); s.larmier(P, 24.5, .9, .26, BET_C, "peint"); s.larmier(Q, 27.65, .3, .3, BET_C, "peint")
    for a, b in (((-67.9, -VB), (-81.6, -2.3)), ((-81.6, -2.3), (-81.5, 2.3)), ((-81.5, 2.3), (-67.8, VB))): t_pan(s, a, b, s.sol(-76, 0), 24.5, "boutique")
    for a, b in (((-68.5, -W), (-74.3, -2.8)), ((-74.3, -2.8), (-74.3, 2.8)), ((-74.3, 2.8), (-68.5, W))): t_pan(s, a, b, 24.6, 27.65, "haut")
    # -- bout du sud-est, sur la rue Talensac : le porche de béton à pans coupés, la nef en retrait à 24,1 m
    g = s.sol(78, 0) - .6; s.etages([(g, P := [(67.6, -VB), (81.7, -2.5), (81.7, 2.2), (68., VB)][::-1]), (20.5, P)], BET, "beton", (False, True)); s.etages([(20.4, Q := [(67., -W), (73.9, -2.8), (73.9, 2.8), (67., W)][::-1]), (24.1, Q)], BET, "beton", (False, True)); s.larmier(P, 20.5, .9, .26, BET_C, "peint"); s.larmier(Q, 24.1, .3, .3, BET_C, "peint")
    for a, b, q in (((81.7, -2.5), (67.6, -VB), "brique"), ((81.7, 2.2), (81.7, -2.5), "porche"), ((68., VB), (81.7, 2.2), "brique")): t_pan(s, a, b, s.sol(78, 0), 20.5, q)
    for a, b in (((73.9, -2.8), (67., -W)), ((73.9, 2.8), (73.9, -2.8)), ((67., W), (73.9, 2.8))): t_pan(s, a, b, 20.6, 24.1, "haut")


def t_pan(s, a, b, g, z, quoi):                                      # un pan de mur des bouts, vu de face ; l'extérieur est à droite de a vers b
    a, b = np.array(a, float), np.array(b, float); L = float(np.linalg.norm(b - a)) / 2; d = (b - a) / (2 * L); s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); h = z - g
    if quoi == "haut": s.mur(rect(-L + .5, L - .5, g + h * .3, z - .5), (), VITRE, "verre", -.04); [s.boite((x, -.08, g), (.3, .22, h), BET_C, "peint", dessous=False) for x in np.linspace(-L, L, max(2, round(L / 1.6) + 1))]
    elif quoi == "porche": s.mur(rect(-L + .25, L - .25, g, g + 4.4), (), NOIR, "orne", -.05); s.mur([(-L, g), (-L, z - 1.6), (-L + 1.1, z - .5), (L - 1.1, z - .5), (L, z - 1.6), (L, g), (L - .35, g), (L - .35, z - 1.75), (L - 1.25, z - .85), (-L + 1.25, z - .85), (-L + .35, z - 1.75), (-L + .35, g)], (), BET_C, "peint", -.3)
    else:
        col, m = (BRIQUE, "brique") if quoi == "brique" else (TOLE, "tole"); nb = max(1, round(2 * L / 4.2)); p = 2 * L / nb
        for k in range(nb): x = -L + (k + .5) * p; s.mur(rect(x - p / 2 + .3, x + p / 2 - .3, g + .12, g + 2.75), (), col, m, -.05); s.mur(rect(x - p / 2 + .3, x + p / 2 - .3, g + 2.95, min(z - .6, g + 4.2)), (), VITRE, "verre", -.05)
        [s.boite((-L + k * p, -.1, g - .3), (.3, .24, h), BET_C, "peint", dessous=False) for k in range(nb + 1)]
    s.fin()


def talensac(): s = Bat("marche_talensac", 770.25, 1702.81, -23.65, SOL_T); t_nef(s); t_bas(s); t_bouts(s); return s


# ---- les bâtiments habillés : le volume, les toits et la place des murs restent ceux du relevé LiDAR (ville_releve.py) ; un « style » dit comment recomposer chaque mur
_f = dict(p=.32, ch=.2, b=2, cadre=MENU, vit=SOMBRE, app=1, cc=TUF); _p = lin((70, 52, 40)), lin((48, 38, 32))
FEN.update(hv_arc={**_f, **dict(a=.62, h=2.7, c=.62, n=4, tr=(.42, .74))}, hv_haute={**_f, **dict(a=.62, h=3.1, tr=(.34, .67), cor=1)}, hv_attique={**_f, **dict(a=.55, h=1.3, tr=(.5,), ch=.14)}, hv_porte={**_f, **dict(a=.85, h=3.4, c=.85, n=5, tr=(.7,), cadre=_p[0], vit=_p[1], app=0)},
           pf_bas={**_f, **dict(a=.78, h=3.5, tr=(.3, .6), cor=2, fer=1, ch=.24)}, pf_haut={**_f, **dict(a=.78, h=3.3, tr=(.32, .64), cor=1, fer=1, ch=.24)}, pf_porte={**_f, **dict(a=1.05, h=4.2, c=1.05, n=5, tr=(.68,), cadre=_p[0], vit=_p[1], app=0, ch=.26)},
           bo_bas={**_f, **dict(a=.6, h=3.2, tr=(.3, .62), cor=2, ch=.2)}, bo_haut={**_f, **dict(a=.6, h=2.3, tr=(.4,), ch=.18)},
           mu_bas={**_f, **dict(a=.62, h=2.4, tr=(.5,), ch=.16)}, mu_haut={**_f, **dict(a=.62, h=2.6, tr=(.36, .68), cor=1, ch=.18)},
           lu_bas={**_f, **dict(a=1.3, h=3.6, tr=(.33, .66), ch=.08, cc=BET_S, cadre=FER, b=4, app=0)}, lu_haut={**_f, **dict(a=1.3, h=2.4, tr=(.5,), ch=.08, cc=BET_S, cadre=FER, b=4, app=0)},
           ge_fen={**_f, **dict(a=.42, h=2.3, tr=(.5,), ch=.05, cc=NOIR, cadre=NOIR, app=0)}, md_arc={**_f, **dict(a=1.25, h=3.3, c=1.25, n=6, tr=(.6,), ch=.12, cc=BLANC, cadre=NOIR, app=0, b=4)}, md_baie={**_f, **dict(a=1.9, h=6.2, tr=(.25, .5, .75), ch=.14, cc=NOIR, cadre=NOIR, vit=lin((54, 66, 74)), app=0, b=4)},
           jv_fen={**_f, **dict(a=.55, h=2.3, tr=(.4,), ch=.16, cc=BLANC)}, sa_baie={**_f, **dict(a=.8, h=5.2, c=.8, n=5, tr=(.3, .6), ch=.22, vit=lin((40, 52, 70)), cadre=FER, app=0)},
           aj_bas={**_f, **dict(a=.55, h=1.7, tr=(.5,), ch=.14)}, sp_fen={**_f, **dict(a=.55, h=1.9, tr=(.5,), ch=.24)}, sp_arche={**_f, **dict(a=2.1, h=5.4, c=2.1, n=8, tr=(), ch=.3, cc=TUF_S, cadre=NOIR, vit=NOIR, app=0)},
           pa_fen={**_f, **dict(a=.62, h=2.1, tr=(.3,), ch=.12, fer=1, cc=TUF_S)}, pa_bas={**_f, **dict(a=.7, h=2.3, tr=(.72,), ch=.12, cc=TUF_S)})
MODELES.update({k: C.fenetre for k in FEN if k[:3] in ("hv_", "pf_", "pa_", "bo_", "mu_", "lu_", "ge_", "md_", "aj_", "sp_", "jv_", "sa_")}); OPAQUES.update({k: 1 for k in FEN if k[:3] in ("hv_", "pf_", "pa_", "bo_", "mu_", "lu_", "ge_", "md_", "aj_", "sp_", "jv_", "sa_")})


def pilastre(s, x, z0, z1, l=.5, d=.16): s.boite((x, -d / 2 + .02, z0), (l, d, z1 - z0), TUF, "orne", dessous=False); s.boite((x, -d / 2, z0), (l + .14, d + .1, .4), TUF_S, "orne", dessous=False); s.boite((x, -d / 2, z1 - .45), (l, d + .06, .45), TUF_S, "orne", evase=(1.25, 1.6))      # base, fût, chapiteau


def portique(s, L, g, zr, zc, X, hf=2.6, av=1.15, d=1.0):            # avant-corps : socle, colonnes devant le mur, entablement, fronton triangulaire ; zc : le dessus de l'entablement
    s.boite((0, -av / 2, g - .6), (L - .5, av, zr - g + .6), GRANIT, "bossage", dessous=False); s.boite((0, -av / 2, zc - 1.25), (L - .3, av + .1, 1.25), TUF_S, "orne"); C.corniche(s, -L / 2 + .15, L / 2 - .15, zc + .02, .3, .5, col=TUF_S) if False else None
    for x in X: s.copie("colonne", (x, -av / 2, zr), 0., (d / .11, d / .11, zc - 1.25 - zr))
    a = L / 2 - .1; V = [(-a, -av - .1, zc), (a, -av - .1, zc), (0, -av - .1, zc + hf), (-a, 0, zc), (a, 0, zc), (0, 0, zc + hf)]; s.faces(V, [(0, 1, 2)], TUF, "tuffeau"); s.faces(V, [(1, 4, 5, 2), (3, 0, 2, 5)], ARD, "ardoise")
    s.faces([(-a + 1.2, -av - .16, zc + .25), (a - 1.2, -av - .16, zc + .25), (0, -av - .16, zc + hf - .5)], [(0, 1, 2)], TUF_S, "orne")      # tympan en retrait de teinte


def habille(s, m, o, zsol, st):                                      # un mur du relevé, recomposé selon le style st ; rend le nombre de baies
    st = {**st, **st.get("murs", {}).get(m["n"], {})}             # « murs » : ce qui change pour un mur nommé
    a, b = np.array(m["a"]) - o, np.array(m["b"]) - o; L = float(np.linalg.norm(b - a)); d = (b - a) / L; s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); pl = st.get("plafond", 99.); H = np.minimum(np.array(m["haut"]), pl); g = m["sol"]; n = m["n"]
    P = [(x - L / 2, min(z, pl) if z > m["z0"] + .05 else min(m["z0"], g) - 1.2) for x, z in m["tour"]]; col, mat = st.get("mur", (TUF, "tuffeau")); N = st["niveaux"]
    if m["z0"] >= pl - .1: s.fin(); return 0
    if "rubans" in st and m["z0"] <= zsol + st.get("seuil", 1.) and H.max() - g >= st.get("bas", 6.):      # mur lisse à bandeaux vitrés filants : pas de travées
        s.mur(P, (), col, mat); Bm = np.array(m.get("bas", [m["z0"]] * len(H))); K = np.where((Bm < g + 1.5) & (H > g + 1.))[0]      # la part de ce morceau de mur qui descend jusqu'au sol
        if not len(K): s.fin(); return 0
        xa, xb = (-L / 2 if K.min() == 0 else -L / 2 + K.min() * .5), (L / 2 if K.max() == len(H) - 1 else -L / 2 + (K.max() + 1) * .5); t = float(H[K].min()); e = st.get("retrait", .5) if xb - xa > 3 else 0.
        for off, h in st["rubans"]:
            if t > g + off + h + .3: s.mur(rect(xa + e, xb - e, g + off, g + off + h), (), st.get("vitre", VITRE), "verre", -st.get("saillie", .04)); [s.mur(rect(xa + e, xb - e, z - .04, z + .04), (), st.get("menu", ALU), "peint", -st.get("saillie", .04) - .03) for z in np.arange(g + off + 1.5, g + off + h - .5, 1.5)]
        if st.get("alleges"): [s.mur(rect(xa + e, xb - e, g + off - st["alleges"][0], g + off), (), *st["alleges"][1], -st.get("saillie", .04)) for off, h in st["rubans"] if t > g + off + h + .3]
        if st.get("trumeaux") and xb - xa > 3:                        # trumeaux pleins devant les bandeaux, un par travée
            pas, w = st["trumeaux"]; R = [(o_, h_) for o_, h_ in st["rubans"] if t > g + o_ + h_ + .3]; nb = max(1, round((xb - xa - 2 * e) / pas)); pp = (xb - xa - 2 * e) / nb
            if R: [s.mur(rect(x - w / 2, x + w / 2, g + R[0][0] - .1, g + R[-1][0] + R[-1][1] + .1), (), col, mat, -1.75 * st.get("saillie", .04)) for x in (xa + e + k * pp for k in range(1, nb))]
        if st.get("socle"): s.mur(rect(xa, xb, min(m["z0"], g) - 1.2, g + st.get("pied", .8)), (), *st["socle"], -.05)
        s.fin(); return 0
    if m["z0"] > zsol + st.get("seuil", 1.) or L < st.get("court", 4.) or H.max() - g < st.get("bas", 6.) or n in st.get("nus", ()): s.mur(P, (), *st.get("nu", (TUF_S, mat))); s.fin(); return 0      # mur de comble, refend, petit retour : nu
    zr = st["zr"](g); pas = st.get("pas", 3.3); marge = st.get("marge", 1.); J = []; quoi = st.get("ornes", {}).get(n); porte = st.get("portes", {}).get(n)
    Bm = np.array(m.get("bas", [m["z0"]] * len(H))); K = np.where((Bm < g + 1.5) & (H > g + 2.))[0]      # la part du mur qui descend jusqu'au sol : le reste est un mur de comble, ou un autre mur le double
    if not len(K): s.mur(P, (), *st.get("nu", (TUF_S, mat))); s.fin(); return 0
    xa, xb = (-L / 2 if K.min() == 0 else -L / 2 + K.min() * .5), (L / 2 if K.max() == len(H) - 1 else -L / 2 + (K.max() + 1) * .5); l, xc = xb - xa, (xa + xb) / 2; Hk = H[K.min():K.max() + 1]
    hm = lambda x, e=1.1: float(H[max(0, int((x + L / 2 - e) / .5)):int((x + L / 2 + e) / .5) + 1].min(initial=99)) if float(Bm[max(0, int((x + L / 2 - e) / .5)):int((x + L / 2 + e) / .5) + 1].max(initial=0)) < g + 1.5 else 0.
    nb = max(1, int((l - marge) // pas)); p = (l - marge) / nb; X = [xc + (k + .5 - nb / 2) * p for k in range(nb)]
    if quoi == "portique": nb = 3; X = [-pas, 0., pas]
    if quoi == "peristyle":                                           # colonnade devant un mur en retrait : le mur du relevé n'est que l'entablement
        ze = zr + st["entablement"]; pr = st.get("prof", 3.6); nc = st.get("colonnes", 10); pc = (L - 2.4) / nc; s.mur([(x, max(z, ze)) for x, z in P], (), col, mat); C.corniche(s, -L / 2, L / 2, float(H.min()) + .02, *st["corniche"], col=TUF_S); s.bandeau(-L / 2, L / 2, ze + .5, .14, .3, col=TUF_S)
        for x in [(k - (nc - 2) / 2) * pc for k in range(nc - 1)]: mid = porte and abs(x) < .1; J += [s.baie(porte if mid else N[0][0], x, zr + (.1 if mid else N[0][1]), pr), s.baie(N[1][0], x, zr + N[1][1], pr)]
        s.mur(rect(-L / 2, L / 2, g - 1.2, ze), J, col, mat, pr); s.boite((0, pr / 2, ze), (L, pr, .3), TUF_S, "orne"); s.boite((0, pr / 2 - .5, g - .6), (L, pr + 1., zr - g + .6), GRANIT, "bossage", dessous=False); s.boite((0, -.75, g - .6), (L, .5, (zr - g) / 2 + .6), GRANIT, "bossage", dessous=False)
        for e in (-1, 1): s.boite((e * (L / 2 - .6), pr / 2, zr), (1.2, pr, ze - zr), col, mat, dessous=False)
        for k in range(nc): s.copie("colonne", ((k + .5 - nc / 2) * pc, .8, zr), 0., (st.get("fut", 1.25) / .11, st.get("fut", 1.25) / .11, ze - zr))
        s.fin(); return len(J)
    for x in X:
        t = hm(x)
        for k, (nom, appui, besoin) in enumerate(N):
            if t > zr + besoin: mid = porte and k == 0 and abs(x) < .1; J.append(s.baie(porte if mid else nom, x, zr + (.1 if mid else appui)))
        if st.get("soupirail") and zr - g > 1.5: s.mur(rect(x - .45, x + .45, g + (zr - g) * .45, g + (zr - g) * .45 + .5), (), SOMBRE, "verre", -.1)
    s.mur(P, J, col, mat)
    if st.get("socle"): s.mur(rect(xa, xb, min(m["z0"], g) - 1.2, zr), (), *st["socle"], -.07); s.bandeau(xa, xb, zr + .1, .12, .2, -.07, st["socle"][0] * 1.1)
    for off, dd, hh in st.get("bandeaux", ()):
        if Hk.min() > zr + off + .4: s.bandeau(xa, xb, zr + off, dd, hh, col=st.get("orne", TUF_S))
    haut = N[min(len(N) - 1, st.get("etage", 1))][2]
    if st.get("corniche") and Hk.min() > zr + haut and Hk.max() - Hk.min() < st.get("plat", 1.3): C.corniche(s, xa, xb, float(Hk.min()) + .02, *st["corniche"], col=st.get("orne", TUF_S))
    if quoi == "pilastres" and Hk.min() > zr + haut: z0, z1 = st["pilastres"]; [pilastre(s, x, zr + z0, zr + z1) for x in sorted({-L / 2 + .4, L / 2 - .4, *((X[k] + X[k + 1]) / 2 for k in range(nb - 1))})]
    if quoi == "portique": portique(s, L, g, zr, zr + st["entablement"], [-1.5 * pas, -.5 * pas, .5 * pas, 1.5 * pas])
    s.fin(); return len(J)


def releve(nom, quoi, o, st):                                        # un bâtiment du relevé : toits repris tels quels, murs habillés
    q = json.load(open(D + "ville_releve.json"))[quoi]; o = np.array(o, float); s = Bat(nom, *o, 0., lambda u, v: q["zsol"]); ajoute(s, q, o, st); return s


def ajoute(s, q, o, st):
    T = np.array(q["toits"]) - [*o, 0.]; T[:, :, 2] = np.minimum(T[:, :, 2], st.get("plafond", 99.)); col, mat = st.get("toit", (ARD, "ardoise"))
    for t in T: nz = np.cross(t[1] - t[0], t[2] - t[0])[2]; s.faces([tuple(p) for p in (t if nz >= 0 else t[::-1])], [(0, 1, 2)], col, mat)
    nb = sum(habille(s, m, o, q["zsol"], st) for m in q["murs"]); print("   ", s.nom, q["id"][-9:], ":", len(T), "triangles de toit,", len(q["murs"]), "murs,", nb, "baies", flush=True)


# -- l'hôtel de ville : origine dans la cour d'honneur. Murs nommés (numéros de facades.json, carré v34) : bouts d'aile sur la rue, fond et côtés de la cour.
# Plafond : roofer a monté un pan jusqu'à 37 m dans les arbres du nord-est, où le LiDAR ne voit rien au-dessus de 29 m.
HOTEL = dict(zr=lambda g: max(10.8, g + .6), plafond=29.5, niveaux=[("hv_arc", .9, 4.6), ("hv_haute", 5.3, 9.2), ("hv_attique", 9.8, 11.9)], bandeaux=[(4.75, .16, .34)], socle=(GRANIT, "bossage"), soupirail=True, corniche=(.34, .75), pilastres=(4.9, 9.15),
             ornes={8552: "pilastres", 8568: "pilastres", 8569: "pilastres", 8726: "pilastres", 8555: "pilastres"}, portes={8569: "hv_porte"})


def h_grille(s, g=9.1):                                              # la grille de la cour d'honneur, sur la rue : piliers de pierre, barreaux, portail au milieu
    a, b = np.array((-10.6, -26.4)), np.array((17.6, -27.1)); L = float(np.linalg.norm(b - a)) / 2; d = (b - a) / (2 * L); s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); s.boite((0, .2, g - .6), (2 * L, .4, 1.3), GRANIT, "bossage", dessous=False)
    for x0, x1 in ((-L + .5, -2.6), (2.6, L - .5)): s.grille(x0, x1, g + .7, g + 4.3, .2, pas=.9); s.boite(((x0 + x1) / 2, .2, g + 4.26), (x1 - x0, .08, .08), FER, "peint")
    s.grille(-2.1, 2.1, g + .1, g + 4.6, .2, pas=.9); s.boite((0, .2, g + 4.6), (4.2, .1, .5), FER, "peint")
    for x, h in ((-L, 4.9), (L, 4.9), (-2.35, 5.6), (2.35, 5.6), (-L / 2 - 1.2, 4.6), (L / 2 + 1.2, 4.6)): s.boite((x, .2, g - .6), (.95, .95, h + .6), TUF, "tuffeau", dessous=False); s.boite((x, .2, g + h), (1.2, 1.2, .28), TUF_S, "orne")
    s.fin()


def hotel(): s = releve("hotel_de_ville", "hotel_de_ville", (965., 1340.), HOTEL); h_grille(s); return s


# -- la préfecture : l'ancien palais de la Chambre des comptes de Bretagne, et son aile du 20e siècle. Origine au milieu du palais.
# Murs nommés (carré v34) : 462, avant-corps sur le quai Ceineray ; 448, avant-corps sur la cour. Le sol est à 7,8 m sur le quai et à 10,8 m sur la cour : le soubassement de granit rattrape la pente.
PALAIS = dict(zr=lambda g: 12., seuil=4., pas=4.1, niveaux=[("pf_bas", 1., 5.), ("pf_haut", 6.1, 10.4)], bandeaux=[(5.5, .18, .36)], socle=(GRANIT, "bossage"), soupirail=True, corniche=(.42, .9), plat=4., bas=9., entablement=12.4,
              ornes={462: "portique", 448: "portique"}, portes={462: "pf_porte", 448: "pf_porte"})
AILE = dict(zr=lambda g: max(9., g + .3), pas=3.05, niveaux=[("pa_bas", .8, 3.4), ("pa_fen", 4.5, 7.), ("pa_fen", 8., 10.4), ("pa_fen", 11.4, 13.6)], etage=3, bandeaux=[(3.9, .12, .26)], socle=(GRANIT, "bossage"), corniche=(.3, .6), mur=(TUF_S, "tuffeau"), bas=9.)


def prefecture():
    J = json.load(open(D + "ville_releve.json")); o = np.array((1134., 1612.)); s = Bat("prefecture", *o, 0., lambda u, v: J["prefecture"]["zsol"]); ajoute(s, J["prefecture"], o, PALAIS); ajoute(s, J["prefecture_aile"], o, AILE); return s


# -- le palais de la Bourse : péristyle de dix colonnes au sud-ouest (mur 5473, carré c22), deux étages de fenêtres sur un soubassement de granit
BOURSE = dict(zr=lambda g: 8.7, pas=2.95, niveaux=[("bo_bas", .7, 4.6), ("bo_haut", 5.9, 9.)], bandeaux=[(5.2, .16, .3), (9.6, .14, .3)], socle=(GRANIT, "bossage"), soupirail=True, corniche=(.55, 1.3), bas=7., entablement=9.6,
              ornes={5473: "peristyle"}, portes={5473: "pf_porte"})


def bourse(): return releve("palais_de_la_bourse", "bourse", (671., 777.), BOURSE)


# -- la Cité des Congrès : quatre volumes du relevé (grande halle, aile nord, auditorium rond, cage de scène). Origine entre la halle et l'auditorium.
# Murs lisses, sans travées : bandeaux vitrés filants pour la halle, grand vitrage sous des lames de métal pour l'auditorium, bardage clair pour la scène.
_c = dict(zr=lambda g: g, niveaux=[], toit=(GRIS_T, "zinc"), socle=(BET_S, "beton"), court=0., seuil=2.)
C_HALLE = {**_c, **dict(mur=(BLANC, "peint"), nu=(BLANC, "peint"), rubans=[(1., 2.6), (5.3, 1.3), (9., 1.3), (12.7, 1.3)])}
C_AUDIT = {**_c, **dict(mur=(ALU, "ventelle"), nu=(ALU_C, "tole"), rubans=[(.9, 12.)], vitre=BRONZE, menu=ALU_C, retrait=0.)}
C_SCENE = {**_c, **dict(mur=(ALU_C, "tole"), nu=(ALU_C, "tole"), rubans=[(15.2, 1.)])}


def congres():
    J = json.load(open(D + "ville_releve.json")); o = np.array((1840., 715.)); s = Bat("cite_des_congres", *o, 0., lambda u, v: J["congres_halle"]["zsol"])
    for k, st in (("congres_halle", C_HALLE), ("congres_nord", C_HALLE), ("congres_auditorium", C_AUDIT), ("congres_scene", C_SCENE)): ajoute(s, J[k], o, st)
    return s


# -- le CHU Hôtel-Dieu : la grande croix de 44 m. Murs lisses, un bandeau vitré par étage (3,6 m), des trumeaux tous les 3,2 m : aucune photo relue, tout le dessin des façades est supposé.
C_CHU = {**_c, **dict(mur=(BET_C, "beton"), nu=(BET_C, "beton"), rubans=[(1.2 + 3.6 * k, 1.6) for k in range(12)], trumeaux=(3.2, .9), vitre=SOMBRE, retrait=.3)}


def chu(): return releve("chu_hotel_dieu", "chu", (988., 504.), C_CHU)


# -- le Muséum d'histoire naturelle : soubassement, deux étages de fenêtres droites, d'après les photos de rue ; l'entrée est sur le square (mur 6055, carré v13)
MUSEUM = dict(zr=lambda g: g + 1.8, pas=3.8, niveaux=[("mu_bas", 1., 4.2), ("mu_haut", 5.4, 9.)], bandeaux=[(4.6, .14, .3)], socle=(GRANIT, "bossage"), soupirail=True, corniche=(.4, .8), bas=7., plat=2.5, portes={6055: "pf_porte"})


def museum(): return releve("museum", "museum", (196., 776.), MUSEUM)


# -- les serres du Jardin des plantes : le Palmarium et deux serres basses. Tout est vitré, murs et toits, sur un muret ; le choix des trois bâtiments vient de la photo aérienne.
VERRE_S = lin((158, 186, 178)); SERRE = dict(zr=lambda g: g, niveaux=[], toit=(VERRE_S, "verriere"), mur=(VERRE_S, "verriere"), nu=(VERRE_S, "verriere"), rubans=[], socle=(TUF_S, "moellon"), pied=.7, court=0., seuil=2., bas=1.5)


def serres():
    J = json.load(open(D + "ville_releve.json")); o = np.array((1828., 1620.)); s = Bat("serres_jardin_des_plantes", *o, 0., lambda u, v: J["palmarium"]["zsol"])
    for k in ("palmarium", "serre_croix", "serre_ronde"): ajoute(s, J[k], o, SERRE)
    return s


# -- la Manufacture des tabacs : le corps principal et ses quatre ailes. Rez-de-chaussée à baies cintrées, deux étages de fenêtres droites, d'après les photos de rue.
MANU = dict(zr=lambda g: g + .6, pas=3.6, niveaux=[("hv_arc", .9, 4.6), ("hv_haute", 5.3, 9.2), ("mu_bas", 9.9, 13.)], etage=2, bandeaux=[(4.75, .16, .34), (9.3, .12, .26)], socle=(GRANIT, "bossage"), corniche=(.36, .7), bas=7., plat=2.)


def manufacture():
    J = json.load(open(D + "ville_releve.json")); o = np.array((2412., 1452.)); s = Bat("manufacture_des_tabacs", *o, 0., lambda u, v: J["manufacture_0"]["zsol"])
    for k in range(5): ajoute(s, J[f"manufacture_{k}"], o, MANU)
    return s


# -- le Lieu Unique : l'ancienne biscuiterie LU (la tour, déjà modelée, est à part). Murs d'enduit gris à deux bandeaux, d'après la photo du mur ouest ; au sud, le bardage à lames de verre (murs 5322 et 5323, carré v43).
LU_SUD = dict(rubans=[(1.2, 13.)], trumeaux=(1.1, .55), vitre=lin((150, 188, 198)), mur=(BLANC, "peint"), nu=(BLANC, "peint"), retrait=.3, menu=ALU_C)
LU = dict(zr=lambda g: g + .4, pas=5.2, niveaux=[("lu_bas", .9, 5.2), ("lu_haut", 6.8, 10.2)], bandeaux=[(5.7, .1, .25), (10.9, .1, .25)], orne=BET_S, mur=(BET, "beton"), nu=(BET, "beton"), toit=(GRIS_T, "zinc"), socle=(BET_S, "beton"), bas=6., plat=3., murs={5322: LU_SUD, 5323: LU_SUD}, nus=(5401,))


def lieu_unique(): return releve("lieu_unique", "lieu_unique", (1663., 993.), LU)


# -- le lycée Clemenceau : longs corps de pierre à toits d'ardoise autour de deux cours. Aucune photo relue ne montre ses façades : trois rangs de fenêtres droites supposés.
CLEM = dict(zr=lambda g: g + .8, pas=3.4, niveaux=[("mu_bas", 1., 4.2), ("mu_haut", 5.2, 8.6), ("mu_bas", 9.4, 12.4)], etage=1, bandeaux=[(4.6, .14, .3)], socle=(GRANIT, "bossage"), corniche=(.36, .7), bas=7., plat=2.)


def clemenceau(): return releve("lycee_clemenceau", "clemenceau", (1728., 1392.), CLEM)


# -- l'École d'architecture : ossature de béton (poteaux tous les 8 m, dalles) et parois translucides, d'après les photos de rue ; la grande rampe et les terrasses ouvertes ne sont pas détaillées.
ENSA = {**_c, **dict(mur=(BET_C, "beton"), nu=(BET_C, "beton"), toit=(BET, "beton"), rubans=[(.4 + 4.6 * k, 4.) for k in range(6)], trumeaux=(8., .45), vitre=lin((132, 148, 152)), menu=ALU, retrait=.3)}


def ensa(): return releve("ecole_architecture", "ensa", (724., 121.), ENSA)


# -- l'École des beaux-arts : les halles Alstom, sheds entièrement rhabillés de plaques translucides, rez-de-chaussée vitré, d'après les photos de rue.
ARTS = {**_c, **dict(mur=(lin((204, 210, 212)), "tole"), nu=(lin((204, 210, 212)), "tole"), toit=(lin((188, 194, 196)), "tole"), rubans=[(.3, 3.4)], trumeaux=(5., .25), vitre=lin((96, 108, 112)), menu=ALU, retrait=.4, socle=(ALU, "tole"), pied=.3)}


def beaux_arts(): return releve("ecole_beaux_arts", "beaux_arts", (449., 82.), ARTS)


# -- la gare de l'État (Maison des syndicats) : au sud, l'ancienne façade de la gare (mur 2590, carré c21), à baies cintrées ; le reste est l'extension sombre à fenêtres étroites, sur un rez-de-chaussée clair. D'après les photos de rue.
ANTHRA = lin((74, 76, 80)); GE_SUD = dict(mur=(TUF, "tuffeau"), nu=(TUF_S, "tuffeau"), zr=lambda g: g + .5, pas=4.8, niveaux=[("hv_arc", .8, 4.6), ("hv_haute", 6.2, 10.)], bandeaux=[(5.2, .14, .3)], socle=(GRANIT, "bossage"), corniche=(.3, .6), plat=1.5, bas=5.)
GARE_ETAT = dict(zr=lambda g: g + 3.3, pas=3.1, niveaux=[("ge_fen", .7, 3.2), ("ge_fen", 3.9, 6.4)], mur=(ANTHRA, "peint"), nu=(ANTHRA, "peint"), toit=(GRIS_T, "zinc"), socle=(BLANC, "peint"), bas=5., murs={k: GE_SUD for k in (2590, 2650, 2630)})


def gare_etat(): return releve("gare_de_l_etat", "gare_etat", (545., -159.), GARE_ETAT)


# -- la médiathèque Jacques-Demy : murs blancs, arcades au rez-de-chaussée, grandes baies sombres en saillie aux étages, d'après les photos de rue du quai.
MEDIA = dict(zr=lambda g: g + .3, pas=6.4, niveaux=[("md_arc", .4, 4.4), ("md_baie", 8.6, 15.6)], mur=(BLANC, "peint"), nu=(BLANC, "peint"), toit=(GRIS_T, "zinc"), socle=(BET_C, "beton"), orne=BET_C, bandeaux=[(5.6, .1, .22)], bas=7.)


def mediatheque(): return releve("mediatheque_jacques_demy", "mediatheque", (378., 610.), MEDIA)


# -- le palais des sports de Beaulieu : grande salle à pans coupés, bardage sombre et bandeaux vitrés d'après deux photos de rue ; le reste est supposé.
BEAULIEU = {**_c, **dict(mur=(ANTHRA, "tole"), nu=(ANTHRA, "tole"), rubans=[(.6, 3.2), (6.5, 2.2)], trumeaux=(6., .3), vitre=lin((70, 84, 92)), menu=ALU, retrait=.6, socle=(BET_S, "beton"), pied=.5)}


def beaulieu(): return releve("palais_des_sports_beaulieu", "beaulieu", (2302., 301.), BEAULIEU)


# -- l'ancien palais de justice (place Aristide-Briand, aujourd'hui hôtel) : soubassement à petites fenêtres, étage noble à croisées sous corniche, attique, d'après les photos de rue ; avant-corps à colonnes au sud-est (mur 4943, carré v24).
JUSTICE = dict(zr=lambda g: g + .4, pas=3.8, niveaux=[("aj_bas", 1., 3.2), ("pf_haut", 4.7, 8.8), ("bo_haut", 10.5, 13.6)], etage=2, bandeaux=[(3.7, .16, .34), (9.7, .14, .3)], corniche=(.5, 1.), bas=9., plat=2., pilastres=(4.1, 9.5), entablement=12.6,
               ornes={4800: "pilastres", 4864: "pilastres", 4943: "portique"}, murs={4943: dict(pas=1.9)})


def ancien_palais(): return releve("ancien_palais_de_justice", "ancien_palais", (334., 1347.), JUSTICE)


# -- la porte Saint-Pierre : tour-porte de moellons sombres, passage voûté au sud-ouest et au nord-est (murs 350 et 347, carré v44), fenêtres à encadrement clair, d'après les photos de rue.
SCHISTE = lin((118, 114, 108)); _sp = [("sp_fen", 8.2, 10.6), ("sp_fen", 12.6, 15.), ("sp_fen", 17., 19.4)]
PORTE_SP = dict(zr=lambda g: g, pas=6., court=2.5, niveaux=[("sp_fen", 99., 99.)] + _sp, etage=2, mur=(SCHISTE, "moellon"), nu=(SCHISTE, "moellon"), bas=6., murs={k: dict(niveaux=[("sp_arche", .05, 6.6)] + _sp) for k in (350, 347)})


def porte_saint_pierre(): return releve("porte_saint_pierre", "porte_saint_pierre", (1332., 1411.), PORTE_SP)


# -- la butte Sainte-Anne. Musée Jules-Verne : maison bourgeoise blanche à toit d'ardoise, fenêtres hautes (supposées). Église Sainte-Anne : murs de pierre, grandes baies en plein cintre (supposées). CAP 44 : ossature de béton des anciens Grands Moulins de Loire, bandes vitrées à chaque étage (supposées).
JV = dict(zr=lambda g: g + .4, pas=2.9, court=2.5, seuil=12., niveaux=[("jv_fen", .9, 3.3), ("jv_fen", 4.4, 6.9), ("jv_fen", 7.9, 10.4)], etage=0, mur=(BLANC, "peint"), nu=(BLANC, "peint"), corniche=(.3, .5), bas=3., plat=1.5)
STE_ANNE = dict(zr=lambda g: g + .5, pas=5.2, court=3., seuil=3., niveaux=[("sa_baie", 2., 7.6)], etage=0, socle=(GRANIT, "bossage"), corniche=(.4, .8), bas=6., plat=3.)
CAP44 = {**_c, **dict(mur=(BET_C, "beton"), nu=(BET_C, "beton"), rubans=[(.9 + 3.5 * k, 2.4) for k in range(8)], trumeaux=(4.2, .55), vitre=lin((66, 84, 96)), menu=ALU, retrait=.25)}


def jules_verne(): return releve("musee_jules_verne", "jules_verne", (-826., -383.), JV)


def sainte_anne(): return releve("eglise_sainte_anne", "sainte_anne", (-999., -222.), STE_ANNE)


def cap44():
    J = json.load(open(D + "ville_releve.json")); o = np.array((-972., -566.)); s = Bat("cap_44", *o, 0., lambda u, v: J["cap44_0"]["zsol"])
    for k in range(2): ajoute(s, J[f"cap44_{k}"], o, CAP44)
    return s


# -- six lieux sans photo de rue relue : volumes du relevé, façades supposées. Hôtel de Région et conservatoire : murs clairs à bandes vitrées. Immeuble CGA : béton clair des années 1930, fenêtres en bandes. Saint-Jacques de Pirmil, chapelles de l'Oratoire et de l'Immaculée-Conception : pierre, baies en plein cintre.
REGION = {**_c, **dict(mur=(BLANC, "peint"), nu=(BLANC, "peint"), rubans=[(1. + 3.6 * k, 2.) for k in range(3)], trumeaux=(3.6, .5), vitre=lin((70, 90, 100)), menu=ALU, retrait=.2)}
CGA = {**_c, **dict(mur=(lin((214, 206, 190)), "beton"), nu=(lin((214, 206, 190)), "beton"), rubans=[(1.2 + 3.3 * k, 1.7) for k in range(7)], trumeaux=(2.6, .9), vitre=SOMBRE, retrait=.2)}
CONSERV = {**_c, **dict(mur=(BLANC, "peint"), nu=(BLANC, "peint"), rubans=[(.8, 2.6), (4.6, 2.2)], trumeaux=(5., .4), vitre=lin((70, 90, 100)), menu=ALU, retrait=.3)}
CHAPELLE = {**STE_ANNE, **dict(pas=4.6, niveaux=[("sa_baie", 1.6, 7.)], bas=5.)}


def hotel_region(): return releve("hotel_de_region", "hotel_region", (3173., 476.), REGION)


def cga(): return releve("immeuble_cga", "cga", (260., 949.), CGA)


def conservatoire(): return releve("conservatoire", "conservatoire", (2605., 113.), CONSERV)


def saint_jacques(): return releve("eglise_saint_jacques", "saint_jacques", (2104., -1124.), CHAPELLE)


def oratoire(): return releve("chapelle_oratoire", "oratoire", (1479., 1430.), CHAPELLE)


def immaculee(): return releve("chapelle_immaculee", "immaculee", (1623., 1316.), CHAPELLE)


# -- dix bâtiments de plus, sans photo de rue relue : volumes du relevé, façades supposées.
HALLE6 = {**_c, **dict(mur=(BRIQUE, "brique"), nu=(BRIQUE, "brique"), rubans=[(.8, 3.4), (5.6, 3.2)], trumeaux=(5., .7), vitre=lin((66, 84, 96)), menu=NOIR, retrait=.15)}
TREMPO = {**_c, **dict(mur=(BET, "beton"), nu=(BET, "beton"), rubans=[(1. + 3.6 * k, 1.5) for k in range(8)], trumeaux=(3.4, 1.6), vitre=SOMBRE, retrait=.2)}
TOUCHE = dict(zr=lambda g: g + .4, pas=3.4, court=2.5, seuil=3., niveaux=[("sp_fen", 1., 3.6), ("sp_fen", 4.8, 7.4), ("sp_fen", 8.4, 11.)], etage=0, mur=(TUF_S, "moellon"), nu=(TUF_S, "moellon"), bas=4., plat=2.)
PISCINE = {**_c, **dict(mur=(BLANC, "peint"), nu=(BLANC, "peint"), rubans=[(.6, 3.2)], trumeaux=(4.5, .35), vitre=lin((70, 100, 112)), menu=ALU, retrait=.25)}
TEMPLE = {**CHAPELLE, **dict(bas=4., niveaux=[("sa_baie", 1., 6.2)], mur=(BET_C, "beton"), nu=(BET_C, "beton"))}
GARE_REZE = {**JV, **dict(niveaux=[("jv_fen", .9, 3.3)], bas=2.8)}
AUDITORIUM = {**_c, **dict(mur=(ANTHRA, "tole"), nu=(ANTHRA, "tole"), rubans=[(.5, 2.8)], trumeaux=(5., .3), vitre=lin((70, 84, 92)), menu=ALU, retrait=.4)}
DIX = {"halle_6": ("halle6", (399., 34.), HALLE6), "trempo": ("trempo", (283., -113.), TREMPO), "manoir_de_la_touche": ("manoir_touche", (85., 744.), TOUCHE), "piscine_leo_lagrange": ("leo_lagrange", (551., 460.), PISCINE),
       "piscine_petite_amazonie": ("petite_amazonie", (2721., 1063.), PISCINE), "temple_protestant": ("temple", (307., 1494.), TEMPLE), "eglise_sainte_madeleine": ("sainte_madeleine", (1314., -117.), CHAPELLE), "gare_reze_pont_rousseau": ("gare_reze", (1237., -1425.), GARE_REZE), "auditorium_reze": ("auditorium", (772., -2252.), AUDITORIUM)}
ORANGERIE = {**JV, **dict(pas=2.6, bas=2.5, niveaux=[("jv_fen", .5, 2.9)])}
DIX.update({"ateliers_de_bitche": ("bitche", (1908., 587.), {**JV, **dict(niveaux=[("jv_fen", .9, 3.3), ("jv_fen", 4.4, 6.8), ("jv_fen", 7.9, 10.3)], bas=4.)}), "orangerie_jardin_des_plantes": ("orangerie", (1845., 1640.), ORANGERIE), "chateau_de_la_persagotiere": ("persagotiere", (2115., -1593.), {**TOUCHE, **dict(mur=(TUF, "tuffeau"), nu=(TUF, "tuffeau"))})})
GYMNASE = {**_c, **dict(mur=(ALU_C, "tole"), nu=(ALU_C, "tole"), rubans=[(4.2, 1.4)], trumeaux=(6., 1.), vitre=SOMBRE, retrait=.1, socle=(BET_S, "beton"), pied=1.1)}
ENDUIT = lambda n: {**JV, **dict(niveaux=[("jv_fen", .9 + 3.5 * k, 3.3 + 3.5 * k) for k in range(n)], bas=4.)}
SAINT_MARC = {**PISCINE, **dict(mur=(BET_C, "beton"), nu=(BET_C, "beton"), rubans=[(1.4, 1.5)])}; BETON3 = {**TREMPO, **dict(rubans=[(1. + 3.6 * k, 1.5) for k in range(3)])}
DIX.update({"eglise_saint_marc": ("saint_marc", (2993., 774.), SAINT_MARC), "chapelle_bonsecours": ("bonsecours", (1048., 808.), CHAPELLE), "monastere_sainte_claire": ("sainte_claire", (545., 2173.), CHAPELLE), "chapelle_du_martray": ("martray", (563., 1531.), CHAPELLE), "la_psalette": ("psalette", (1349., 1309.), TOUCHE), "cinema_katorza": ("katorza", (365., 898.), ENDUIT(3)), "centre_choregraphique": ("ccn", (448., 2254.), BETON3), "theatre_beaulieu": ("th_beaulieu", (2471., -309.), ENDUIT(2)), "gymnase_gaston_turpin": ("gym_turpin", (2060., 1905.), GYMNASE), "gymnase_sully": ("gym_sully", (1394., 1883.), GYMNASE)})
GYMNASE_B = {**GYMNASE, **dict(rubans=[(2.4, 1.2)])}; GYMNASE_H = {**GYMNASE, **dict(rubans=[(4.2, 1.4), (10.5, 1.4)])}; BETON2 = {**TREMPO, **dict(rubans=[(1. + 3.6 * k, 1.5) for k in range(2)])}
DIX.update({"gymnase_jean_yves_leroy": ("gym_leroy", (1954., -1249.), GYMNASE), "complexe_sportif_malakoff": ("gym_malakoff", (2948., 860.), GYMNASE), "gymnase_la_similienne": ("gym_similienne", (417., 2032.), GYMNASE_B), "halle_de_tennis": ("halle_tennis", (1842., -239.), GYMNASE), "gymnase_pre_gauchet": ("gym_gauchet", (2453., 1154.), GYMNASE_H), "gymnase_port_au_ble": ("gym_ble", (955., -1751.), GYMNASE), "gymnase_julien_douillard": ("gym_douillard", (1667., -2281.), GYMNASE_B), "theatre_municipal_reze": ("th_reze", (1504., -2187.), BETON2), "piscine_victor_jara": ("piscine_jara", (-297., -2479.), PISCINE), "mediatheque_diderot": ("diderot", (176., -2418.), BETON2)})
PAVILLON_E = {**_c, **dict(mur=(BLANC, "peint"), nu=(BLANC, "peint"), toit=(ARD, "ardoise"), rubans=[(.45, 1.4)], trumeaux=(2.4, .3), vitre=SOMBRE, retrait=.3, bas=2.6, pied=.3)}; CINE_SP = {**ENDUIT(2), **dict(mur=(BET, "beton"), nu=(BET, "beton"))}; GYMNASE_C = {**GYMNASE, **dict(rubans=[(2., 1.2)], bas=3.8)}
DIX.update({"maison_de_l_erdre": ("maison_erdre", (1073., 2238.), PAVILLON_E), "gymnase_des_cites_unies": ("gym_cites_unies", (-319., -2412.), GYMNASE), "gymnase_gaston_serpette": ("gym_serpette", (-558., 2458.), GYMNASE), "gymnase_du_coudray": ("gym_coudray", (1908., 2920.), GYMNASE_C), "gymnase_du_lycee_reze": ("gym_lycee_perrin", (355., -2488.), GYMNASE), "gymnase_lycee_notre_dame": ("gym_notre_dame", (1487., -2482.), GYMNASE_H), "le_chronographe": ("chronographe", (63., -1529.), ARTS), "maison_des_isles": ("maison_isles", (-916., -1047.), AUDITORIUM), "cinema_saint_paul": ("cinema_st_paul", (1550., -2489.), CINE_SP), "manoir_de_la_hautiere": ("hautiere", (-1227., -218.), TOUCHE)})
for _n, (_q, _o, _st) in DIX.items(): globals()["dix_" + _q] = (lambda n=_n, q=_q, o=_o, st=_st: releve(n, q, o, st))


# ---- les quais de la gare : dalles et abris du relevé (quais_releve.py). Origine au milieu des quais, repère non tourné.
ENROBE, BORD_Q, NEZ, ABRI, ACIER = lin((92, 92, 94)), lin((206, 202, 190)), lin((150, 148, 142)), lin((214, 216, 214)), lin((70, 76, 80))


def nappe(s, P, z, col, m, trous=(), haut=True):                     # polygone horizontal, tourné vers le haut ou vers le bas
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    L = [list(P)] + [list(t) for t in trous]; V = [(*q[:2], z) for l in L for q in l]; F = []
    for t in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in l] for l in L]): a, b, c = (np.array(V[i][:2]) for i in t); F.append(tuple(t) if ((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0] > 0) == haut else tuple(t)[::-1])
    s.faces(V, F, col, m)


def quais():
    J = json.load(open(D + "quais_releve.json")); o = np.array((2090., 1200.)); s = Bat("quais_gare", *o, 0., lambda u, v: 8.7); pl = lambda P: [(x - o[0], y - o[1]) for x, y in P]
    for q in J["quais"]:                                             # le quai : nez de béton, bande claire du bord, enrobé
        P, I, T = pl(q["p"]), pl(q["dedans"]), [pl(t) for t in q["trous"]]; z = q["z"] + .05; s.etages([(z - .95, P), (z, P)], NEZ, "beton"); nappe(s, P, z, BORD_Q, "beton", [I]); nappe(s, I, z, ENROBE, "beton", T)
    for a in J["abris"]:                                             # l'abri : une nappe de métal à la hauteur mesurée, sa rive, ses poteaux sur l'axe
        P = pl(a["p"]); z = a["z"]; s.etages([(z - .28, P), (z, P)], ABRI, "peint"); nappe(s, P, z, ABRI, "zinc"); nappe(s, P, z - .28, ABRI * .8, "peint", haut=False)
        for x, y in pl(a["poteaux"]): s.boite((x, y, a["sol"]), (.3, .3, z - .28 - a["sol"]), ACIER, "peint", dessous=False); s.boite((x, y, z - .6), (.22, 3.2, .3), ACIER, "peint")
    print("    quais :", len(J["quais"]), "quais,", len(J["abris"]), "abris,", sum(len(a["poteaux"]) for a in J["abris"]), "poteaux", flush=True); return s


# ---- le Hangar à bananes : dessiné à la main sur les cotes du LiDAR. u suit le hangar du sud-ouest au nord-est, v > 0 est le côté de la Loire.
def hangar():
    g = 7.1; s = Bat("hangar_a_bananes", -530.39, -512.46, 61.58, lambda u, v: g); zt, zb, zs = 13.35, 12.45, 14.8      # toit, bande basse du côté est, bloc du bout sud
    s.boite((.95, 2.75, g - .5), (171., 39.7, zt - g + .5), BLANC, "peint"); nappe(s, [(-84.5, -17.1), (86.4, -17.1), (86.4, 22.6), (-84.5, 22.6)], zt + .02, GRIS_T, "zinc")
    s.boite((2.85, -19.9, g - .5), (161.9, 5.5, zb - g + .5), BLANC, "peint"); nappe(s, [(-78.1, -22.6), (83.8, -22.6), (83.8, -17.1), (-78.1, -17.1)], zb + .02, GRIS_T, "zinc")
    s.boite((-81.3, 2.75, zt), (6.4, 39.7, zs - zt), BLANC, "peint"); s.boite((-81.3, 0, zs), (5., 6., 2.1), BLANC, "peint")
    for v in (-13., -3.5, 6., 16.):                                  # quatre files de lanterneaux, relevées au LiDAR
        for u in np.arange(-72., 80., 6.2): s.boite((u, v, zt), (3.2, 2.2, .75), ALU_C, "zinc")
    s.face(.95, 22.6, "n"); L = 85.5                                 # côté Loire : grandes baies vitrées entre des trumeaux blancs
    for x in np.arange(-L + 4., L - 3., 6.1): s.mur(rect(x - 2.3, x + 2.3, g + .1, g + 3.7), (), VITRE, "verre", -.05); s.mur(rect(x - 2.3, x + 2.3, g + 2.75, g + 2.85), (), ALU, "peint", -.08); s.mur(rect(x - .04, x + .04, g + .1, g + 3.7), (), ALU, "peint", -.08)
    s.bandeau(-L, L, zt + .05, .3, .3, col=BLANC); s.fin()
    s.face(2.85, -22.6, "s"); L = 80.9                               # côté est : portes étroites et fenêtres grillées en alternance, comme sur les photos
    for k, x in enumerate(np.arange(-L + 3., L - 2., 4.1)): s.mur(rect(x - .6, x + .6, g, g + 3.1), (), TOLE, "tole", -.05) if k % 2 else s.mur(rect(x - .8, x + .8, g + 2., g + 3.9), (), SOMBRE, "verre", -.05)
    s.fin()
    for u, vers in ((86.45, "e"), (-84.55, "o")): s.face(u, 2.75, vers); s.mur(rect(-3., 3., g, g + 4.2), (), TOLE, "tole", -.05); [s.mur(rect(x - 1.5, x + 1.5, g + 2.2, g + 4.), (), SOMBRE, "verre", -.05) for x in (-13., -8., 8., 13.)]; s.fin()
    return s


# ---- le stade Marcel-Saupin : le terrain (emprise d'OpenStreetMap) et la tribune nord, dessinés à la main sur les cotes du LiDAR. u suit le terrain vers l'est-sud-est, v > 0 est la tribune.
def prisme(s, V, col, m):                                            # boîte quelconque à 8 sommets (4 du bas, puis 4 du haut dans le même ordre), faces tournées vers l'extérieur
    V = [tuple(map(float, q)) for q in V]; c = np.mean(V, 0); F = []
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): q = np.array([V[i] for i in f]); F.append(f if np.cross(q[1] - q[0], q[2] - q[0]) @ (q.mean(0) - c) > 0 else f[::-1])
    s.faces(V, F, col, m)


def terrain_foot(s, z, a, b, e=.12, col=lin((238, 238, 232))):       # lignes d'un terrain de football de demi-longueur a et de demi-largeur b, et ses deux buts
    tr = lambda u0, v0, u1, v1: s.boite(((u0 + u1) / 2, (v0 + v1) / 2, z), (abs(u1 - u0) + e, abs(v1 - v0) + e, .03), col, "peint", dessous=False)
    for v in (-b, b): tr(-a, v, a, v)
    for u in (-a, 0., a): tr(u, -b, u, b)
    for c in (-1, 1):
        for d, l in ((16.5, 20.16), (5.5, 9.16)): tr(c * a, -l, c * (a - d), -l); tr(c * a, l, c * (a - d), l); tr(c * (a - d), -l, c * (a - d), l)
        for v in (-3.72, 3.72): s.boite((c * (a + .06), v, z), (.12, .12, 2.5), col, "peint", dessous=False)
        s.boite((c * (a + .06), 0, z + 2.44), (.12, 7.56, .12), col, "peint")
    for t in np.linspace(0, 2 * pi, 28, endpoint=False): s.boite((9.15 * cos(t), 9.15 * sin(t), z), (2.1, e, .03), col, "peint", dessous=False, rz=t + pi / 2)


def saupin():
    g = 7.5; s = Bat("stade_marcel_saupin", 2182.1, 689.1, -16.2, lambda u, v: g); terrain_foot(s, g + .04, 52.5, 27.5)
    u0, u1, v0, v1 = -53.4, 55.2, 35.3, 47.2; um, lu = (u0 + u1) / 2, u1 - u0      # la tribune : gradins de béton, mur du fond, toit en porte-à-faux qui descend vers l'arrière (21,0 m devant, 19,5 m derrière)
    for k in range(10): vk = v0 + .6 + k * .95; s.boite((um, (vk + v1 - .6) / 2, g - .3), (lu - .8, v1 - .6 - vk, 1.5 + k * .65), BET_C, "beton", dessous=False); s.boite((um, vk + .55, g + 1.2 + k * .65), (lu - 3., .4, .38), GRIS_T, "peint", dessous=False)
    s.boite((um, v0 + .3, g - .3), (lu, .6, 1.9), BET, "beton", dessous=False); s.boite((um, v1 - .3, g - .3), (lu, .6, 12.1), BET, "beton", dessous=False)
    for u in (u0 + .2, u1 - .2): s.boite((u, (v0 + v1) / 2, g - .3), (.4, v1 - v0, 8.2), BET, "beton", dessous=False)
    toit = lambda a, b, dz, ep: [(a, 33., 20.65 + dz), (b, 33., 20.65 + dz), (b, v1, 19.15 + dz), (a, v1, 19.15 + dz), (a, 33., 20.65 + dz + ep), (b, 33., 20.65 + dz + ep), (b, v1, 19.15 + dz + ep), (a, v1, 19.15 + dz + ep)]
    prisme(s, toit(u0, u1, 0., .35), GRIS_T, "zinc")
    for u in np.linspace(u0 + .4, u1 - .4, 14): prisme(s, toit(u - .22, u + .22, .35, .45), BET_C, "beton"); s.boite((u, v1 - .9, g - .3), (.5, .6, 12.1), BET_C, "beton", dessous=False)
    return s


# ---- le Mémorial de l'abolition de l'esclavage : ce qui dépasse de l'esplanade. u suit le quai de la Fosse vers l'est, v > 0 est la ville.
def memorial():                                                      # u le long du quai vers l'amont, v vers la ville ; le même repère que la visite (interieurs/lieux/memorial.js) et que le sol (creux.js)
    G0, S0 = 7.42, 3.4; s = Bat("memorial_abolition", 117.8, 410., 19.97, lambda u, v: float(np.interp(u, (-40, -30, 92, 116), (7.3, G0, G0, 6.75)))); g = np.random.default_rng(1848); PV = 6.70      # le plan du verre : z = PV + v, à 45°, relevé au LiDAR dans la cour
    VERT, DOS, JOINT, CLAIR, VIEUX, GRAV, ACIER, CORTEN, PLAN, NUIT = (lin(c) for c in ((140, 182, 150), (96, 104, 104), (44, 56, 54), (206, 202, 190), (168, 158, 138), (74, 74, 74), (176, 180, 182), (122, 70, 44), (134, 112, 86), (22, 23, 24)))
    U0, U1, V0, HV = 71.3, 83.4, -13.4, 8.85; vp = lambda z: z - PV
    # le verre : un seul plan, des panneaux de 1,57 à 2,72 m
    L = g.uniform(1.6, 2.45, 46); L *= 92. / L.sum(); X = np.r_[0, np.cumsum(L)] + .55; pan = lambda a, b, z0, z1, d, col, m: s.faces([(a, vp(z0) + d, z0 - d), (b, vp(z0) + d, z0 - d), (b, vp(z1) + d, z1 - d), (a, vp(z1) + d, z1 - d)], [(0, 1, 2, 3)], col, m)
    pan(X[0], X[-1], G0 - .1, HV, .02, JOINT, "peint"); pan(U0, U1, S0 - .1, G0 + .1, .02, JOINT, "peint")
    for a, b in zip(X, X[1:]):
        pan(a + .012, b - .012, G0 + .015, HV, 0, VERT * g.uniform(.95, 1.04), "verre")
        if b > U0 and a < U1: pan(max(a + .012, U0), min(b - .012, U1), S0, G0 - .015, 0, VERT * g.uniform(.95, 1.04), "verre")
    d = .10; s.faces([(X[0], vp(HV), HV), (X[-1], vp(HV), HV), (X[-1], vp(HV) + d, HV - d), (X[0], vp(HV) + d, HV - d)], [(0, 1, 2, 3)], VERT * .8, "verre"); s.faces([(X[0], vp(G0) + 2 * d, G0), (X[-1], vp(G0) + 2 * d, G0), (X[-1], vp(HV) + d, HV - d), (X[0], vp(HV) + d, HV - d)], [(3, 2, 1, 0)], DOS, "peint")
    for x, e in ((X[0], -1), (X[-1], 1)): s.plan([(x, vp(G0), G0), (x, vp(G0) + 2 * d, G0), (x, vp(HV) + d, HV - d), (x, vp(HV), HV)], (e, 0, 0), VERT * .7, "verre")
    for x in X[1:-1:2]: s.barre((x, 1.95, G0 - .05), (x, 1.95, 8.52), .07, JOINT, "peint")      # équerres du dos, supposées
    # la cour : 25 marches de la rive vers le verre, en trois volées
    n = 25; h = (G0 - S0) / n; p = .27; VB = V0 + (n - 1) * p
    for k in range(n):
        z, v = G0 - k * h, V0 + k * p; s.faces([(U0, v, z - h), (U1, v, z - h), (U1, v, z), (U0, v, z)], [(3, 2, 1, 0)], CLAIR * .84, "beton")
        if k < n - 1: s.faces([(U0, v, z - h), (U1, v, z - h), (U1, v + p, z - h), (U0, v + p, z - h)], [(0, 1, 2, 3)], CLAIR, "beton")
    for v in np.arange(VB, vp(S0) - .05, .145): s.boite(((U0 + U1) / 2, v + .0725, S0 - .05), (U1 - U0, .135, .05), PLAN * g.uniform(.85, 1.12), "bois", dessous=False)      # le platelage de bois
    s.plan([(U0, VB, S0 - .045), (U1, VB, S0 - .045), (U1, vp(S0), S0 - .045), (U0, vp(S0), S0 - .045)], (0, 0, 1), NUIT, "peint")
    VO, ZO = -6.9, 6.25                                              # les deux bouches du passage
    for x, e, bout in ((U0, 1, U0 - 9.), (U1, -1, 88.9)):
        s.plan([(x, V0, S0), (x, VO, S0), (x, VO, ZO), (x, vp(ZO), ZO), (x, vp(G0), G0), (x, V0, G0)], (e, 0, 0), VIEUX, "beton")
        s.plan([(x, VO, S0), (bout, VO, S0), (bout, VO, ZO), (x, VO, ZO)], (0, 1, 0), VIEUX * .45, "beton"); s.plan([(x, VO, ZO), (bout, VO, ZO), (bout, vp(ZO), ZO), (x, vp(ZO), ZO)], (0, 0, -1), VIEUX * .35, "beton"); s.plan([(x, VO, S0), (bout, VO, S0), (bout, vp(S0), S0), (x, vp(S0), S0)], (0, 0, 1), PLAN * .55, "bois")
        s.plan([(x, vp(S0), S0), (bout, vp(S0), S0), (bout, vp(ZO), ZO), (x, vp(ZO), ZO)], (0, -1, 1), VERT * .5, "verre"); s.plan([(bout, VO, S0), (bout, vp(S0), S0), (bout, vp(ZO), ZO), (bout, VO, ZO)], (e, 0, 0), NUIT, "peint")
    for x in (U0 + .25, 75.1, 79., U1 - .25): s.boite((x, (-11.6 - .3) / 2, 6.25), (.42, 11.3, .5), VIEUX * g.uniform(.92, 1.05), "beton"); s.boite((x, -6.75, S0), (.42, .42, 2.85), VIEUX, "beton", dessous=False)      # les poutres du quai mises à nu, dessus à 6,75 m
    s.boite(((U0 + U1) / 2, -6.75, 6.2), (U1 - U0, .36, .5), VIEUX * .95, "beton")
    for x, v1 in ((74.9, -9.3), (78.9, -11.1)):                      # les deux blocs qui séparent les volées
        z0 = 5.2; s.boite((x, (-12.4 + v1) / 2, z0), (.8, v1 + 12.4, 7.95 - z0), CLAIR * .9, "beton"); [s.boite((x, (-12.4 + v1) / 2, z), (.83, v1 + 12.43, .02), CLAIR * .5, "beton") for z in (6.6, 7.3)]
    for x in (71.5, 74.4, 75.4, 78.4, 79.4, 83.2):                   # mains courantes
        s.barre((x, V0 + .1, G0 + .92), (x, VB + .1, S0 + 1.0), .05, ACIER, "peint"); [s.barre((x, v, G0 - (v - V0) * h / p - .1), (x, v, G0 - (v - V0) * h / p + .95), .04, ACIER, "peint") for v in np.linspace(V0 + .2, VB - .1, 5)]
    for x in (75.1, 79.): s.boite((x, -.75, 6.0), (.16, .16, .25), JOINT, "peint")
    # le rebord : bande de gravier en creux, puis bordure claire
    for a, b in ((70., U0), (U1, 84.4)): s.plan([(a, -13.9, 7.27), (b, -13.9, 7.27), (b, .85, 7.27), (a, .85, 7.27)], (0, 0, 1), GRAV, "beton")
    for a, b, c, e in ((69.55, 70., -13.9, .72), (84.4, 84.85, -13.9, .72)): s.boite(((a + b) / 2, (c + e) / 2, 7.1), (b - a, e - c, .36), CLAIR, "beton", dessous=False)
    s.boite((77.2, -13.66, 7.1), (15.3, .5, .335), CLAIR, "beton", dessous=False)
    def lisse(P, z, pas=2., fils=8, h=1.08):                         # garde-corps du quai : poteaux d'acier galvanisé, fils tendus, main courante
        for (a, za), (b, zb) in zip(zip(P, z), zip(P[1:], z[1:])):
            a, b = np.array(a, float), np.array(b, float); q = max(1, round(np.linalg.norm(b - a) / pas)); f = lambda t, y: (*(a + (b - a) * t), za + (zb - za) * t + y)
            for k in range(q + 1): s.barre(f(k / q, -.1), f(k / q, h), .06, ACIER, "peint")
            for y in np.linspace(.12, h - .1, fils): s.barre(f(0, y), f(1, y), .012, ACIER, "peint")
            s.barre(f(0, h), f(1, h), .07, ACIER, "peint", .05)
    lisse([(-66, -7.3), (-41, -7.3), (-33.2, -15.2), (69., -15.1)], (7.25, 7.3, 7.35, 7.35)); lisse([(69., -15.1), (89.2, -15.), (101.6, -1.7), (116, -.6), (148, -.4)], (7.35, 7.35, 7.3, 6.75, 6.7))
    lisse([(71.12, -13.2), (71.12, .5)], (7.27,) * 2, 1.7, 6); lisse([(83.58, -13.2), (83.58, .5)], (7.27,) * 2, 1.7, 6)
    s.plan([(-33.2, -16.2, G0 + .015), (89.7, -16., G0 + .015), (89.7, -14.35, G0 + .015), (-33.2, -14.35, G0 + .015)], (0, 0, 1), CLAIR * .8, "beton"); s.plan([(-33.2, -16.2, G0 + .015), (89.7, -16., G0 + .015), (89.7, -16., G0 - 1.2), (-33.2, -16.2, G0 - 1.2)], (0, -1, 0), CLAIR * .7, "beton"); s.plan([(89.7, -16., G0 + .015), (89.7, -14.35, G0 + .015), (89.7, -14.35, G0 - 1.2), (89.7, -16., G0 - 1.2)], (1, 0, 0), CLAIR * .7, "beton")      # la margelle du quai
    # au couchant : l'édicule de l'ascenseur et le puits de lumière voisin
    A0, A1, W0, W1 = -23.8, -21.1, -4.6, 2.4; s.boite(((A0 + A1) / 2, (W0 + W1) / 2, G0 - .2), (A1 - A0, W1 - W0, 11.2 - G0 + .2), CLAIR, "beton", dessous=False); s.boite((-22.05, W0 - .02, G0), (1.1, .06, 2.15), DOS, "peint", dessous=False); s.boite((A0 - .03, -.4, G0 + .55), (.06, 5.2, 2.1), CORTEN, "peint", dessous=False)
    P0, P1, Q0 = -21.1, -16.2, -5.3; zq = 3.9; s.plan([(P0, Q0, zq), (P1, Q0, zq), (P1, Q0 + 1.1, zq), (P0, Q0 + 1.1, zq)], (0, 0, 1), PLAN * .8, "bois"); s.plan([(P0, Q0 + 1.1, zq), (P1, Q0 + 1.1, zq), (P1, .75, G0), (P0, .75, G0)], (0, -1, 1), CLAIR * .9, "beton"); s.plan([(P0, Q0, zq), (P1, Q0, zq), (P1, Q0, G0), (P0, Q0, G0)], (0, 1, 0), VIEUX, "beton")
    for x, e in ((P0, 1), (P1, -1)): s.plan([(x, Q0, zq), (x, Q0 + 1.1, zq), (x, .75, G0), (x, Q0, G0)], (e, 0, 0), VIEUX, "beton")
    s.boite(((P0 + P1) / 2, Q0 - .15, 7.2), (P1 - P0 + .6, .3, .27), CLAIR, "beton", dessous=False); s.boite((P1 + .15, (Q0 + .75) / 2, 7.2), (.3, .75 - Q0, .27), CLAIR, "beton", dessous=False); s.boite(((P0 + P1) / 2 + .15, .9, 7.2), (P1 - P0 + .3, .3, .27), CLAIR, "beton", dessous=False)
    lisse([(P0, Q0 - .15), (P1 + .15, Q0 - .15), (P1 + .15, .9), (P0, .9)], (7.45,) * 4, 1.7, 6)
    return s


# -- la raffinerie Béghin-Say : volumes et toits du relevé pour l'usine, l'entrepôt des sucres bruts, la cartonnerie à sheds et l'atelier ; le silo et la cheminée, que la carte ne donne pas, sont dessinés sur leurs points LiDAR.
# Les deux hautes halles (sucres raffinés et sirops) sont bleues depuis 1991 (PSS-Archi) ; l'étendue exacte du bleu, le rythme des vitrages et les autres teintes sont supposés.
BLEU_BS, GRIS_BS, ROUX, ROUX_S, CREME_BS = lin((58, 104, 164)), lin((206, 208, 206)), lin((150, 98, 74)), lin((112, 84, 78)), lin((222, 218, 206))
_b = {**_c, **dict(toit=(ROUX_S, "tole"), menu=ALU, socle=(BET_S, "beton"), pied=1., retrait=.4)}
BS_USINE = {**_b, **dict(mur=(GRIS_BS, "tole"), nu=(GRIS_BS, "tole"), rubans=[(5.2, 1.4)], trumeaux=(5.6, 1.6), vitre=SOMBRE)}
BS_BRUT = {**_b, **dict(mur=(GRIS_BS, "tole"), nu=(GRIS_BS, "tole"), rubans=[(8., 1.1)], trumeaux=(6., 1.), vitre=SOMBRE)}
BS_ATELIER = {**_b, **dict(toit=(GRIS_T, "zinc"), mur=(CREME_BS, "peint"), nu=(CREME_BS, "peint"), rubans=[(1.1, 2.2)], trumeaux=(4.2, .8), vitre=lin((66, 84, 96)), bas=4.)}


def bs_halle(s, m, o):                                               # un mur des deux hautes halles : bardage bleu, une rangée de vitrages par niveau au-dessus des toits voisins
    a, b = np.array(m["a"]) - o, np.array(m["b"]) - o; L = float(np.linalg.norm(b - a)); d = (b - a) / L; s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); P = [(x - L / 2, z) for x, z in m["tour"]]; s.mur(P, (), BLEU_BS, "tole")
    if L > 8:
        z0, z1 = max(m["z0"], m["sol"] + 1.), max(m["haut"]); nb = max(1, round((L - 1.6) / 4.6)); p = (L - 1.6) / nb; H, Bm = np.array(m["haut"]), np.array(m["bas"])
        for z in np.arange(z0 + 1.6, z1 - 2.6, 4.4):
            for k in range(nb):
                x = -L / 2 + .8 + (k + .5) * p; i, j = max(0, int((x + L / 2 - p / 2) / .5)), int((x + L / 2 + p / 2) / .5) + 1
                if H[i:j].min(initial=99) < z + 2.7 or Bm[i:j].max(initial=0) > z - .5: continue      # le mur ne monte pas, ou ne descend pas, jusque-là
                s.mur(rect(x - p / 2 + .45, x + p / 2 - .45, z, z + 2.1), (), SOMBRE, "verre", -.04); s.mur(rect(x - .04, x + .04, z, z + 2.1), (), BLANC, "peint", -.07); s.mur(rect(x - p / 2 + .45, x + p / 2 - .45, z + 1.02, z + 1.1), (), BLANC, "peint", -.07)
    s.fin()


def beghin_say():
    J = json.load(open(D + "ville_releve.json")); o = np.array((1000., -630.)); s = Bat("sucrerie_beghin_say", *o, 0., lambda u, v: 7.2); q = J["beghin_usine"]; haut = [m for m in q["murs"] if m["z1"] > 34. and m["z1"] - m["z0"] > 6. and 918. < (m["a"][0] + m["b"][0]) / 2 < 1012.]
    T = np.array(q["toits"]) - [*o, 0.]
    for t in T: s.faces([tuple(p) for p in (t if np.cross(t[1] - t[0], t[2] - t[0])[2] >= 0 else t[::-1])], [(0, 1, 2)], ROUX if t[:, 2].min() > 36. else ROUX_S if t[:, 1].max() < -8. else GRIS_T, "tole")
    nb = sum(habille(s, m, o, q["zsol"], BS_USINE) for m in q["murs"] if m not in haut); [bs_halle(s, m, o) for m in haut]; print("    halles :", len(haut), "murs bleus,", nb, "baies", flush=True)
    for k, st in (("brut", BS_BRUT), ("sheds", {**BS_ATELIER, **dict(toit=(BET_C, "beton"))}), ("atelier", BS_ATELIER), ("galerie", BS_USINE)): ajoute(s, J["beghin_" + k], o, st)
    # -- le silo : cylindre de 17,6 m, rebord à 47 m, toit en retrait à 41,4 m, lanterne centrale ; la tour carrée des élévateurs au sud (LiDAR)
    u, v, r = 22.4, 46.4, 8.8; s.dans((u, v, 0.), 0.); s.tour([(r, 6.), (r, 46.7), (r + .15, 46.7), (r + .15, 47.), (r - .5, 47.), (r - .5, 41.4), (0, 41.6)], 40, BLANC, "beton"); s.tour([(2.4, 41.4), (2.4, 46.4), (0, 47.)], 20, ROUX, "beton"); s.fin()
    s.boite((u + .4, 35.4, 6.), (8.4, 6.4, 42.7), BLANC, "beton", dessous=False); s.boite((u + .4, 35.4, 48.7), (8.7, 6.7, .25), BET_S, "beton")
    # -- la galerie qui relie les halles au silo (LiDAR : dessus à 26 m)
    s.poutre((-37., 41.6, 24.3), (18.4, 37.6, 24.3), 4.6, GRIS_BS, "tole", h=3.2)
    for k in range(1, 5): s.boite((-37. + 55.4 * k / 5, 41.6 - 4. * k / 5, 6.), (.6, 2.6, 17.), BET_S, "beton", dessous=False)
    # -- la cheminée : 78 m au-dessus du sol au LiDAR (la ville écrit 83 m), 5,6 m au pied, 3,4 m en tête
    s.dans((61.9, -9., 0.), 0.); s.tour([(2.8, 6.), (1.7, 84.4), (1.9, 84.5), (1.9, 85.2), (1.3, 85.2), (1.3, 83.)], 24, BET_C, "beton"); [s.tour([(2.8 - 1.1 * (z - 6) / 78.4 + e, z + h) for e, h in ((.0, -.1), (.07, -.1), (.07, .1), (0, .1))], 24, FER, "peint") for z in (20, 35, 50, 65, 78)]; s.fin()
    return s


# -- le nouvel hôpital (Loire Santé) : emprises et hauteurs de la BD TOPO (ville_releve.py, pave) ; toits bruns ou sable d'après la photo aérienne ; façades supposées.
HOPITAL = {**_c, **dict(mur=(lin((226, 222, 212)), "peint"), nu=(lin((226, 222, 212)), "peint"), toit=(lin((104, 88, 82)), "beton"), rubans=[(1. + 3.9 * k, 2.) for k in range(9)], trumeaux=(3.6, 1.1), vitre=lin((62, 82, 94)), menu=ALU, retrait=.5, bas=4., pied=.7)}
SABLE_H = ("9477509", "9653461", "9653456", "9477510"); GRIS_H = ("9653452", "9653451", "9653454", "9653455", "9653457", "9653458", "9653459", "9653460", "9653462", "9653463", "9682815")


def hopital():
    J = json.load(open(D + "ville_releve.json")); o = np.array((596., -590.)); s = Bat("hopital_loire_sante", *o, 0., lambda u, v: 6.6)
    for k in sorted((k for k in J if k.startswith("hopital_")), key=lambda k: int(k[8:])):
        q = J[k]; c = q["id"][-7:]; st = {**HOPITAL, **dict(toit=(lin((196, 184, 170)) if c in SABLE_H else lin((138, 146, 150)) if c in GRIS_H else HOPITAL["toit"][0], "beton"))}; ajoute(s, q, o, {**st, **dict(rubans=[(.6, 3.)] + [(4.9 + 3.9 * i, 2.) for i in range(8)])} if c in GRIS_H else st)
        for A in q["bords"]:                                         # l'acrotère clair, vu sur la photo aérienne
            for a, b in zip(np.array(A[:-1]) - o, np.array(A[1:]) - o):
                L = float(np.linalg.norm(b - a))
                if L > .6: d = (b - a) / L; m = (a + b) / 2 - np.array((d[1], -d[0])) * .2; s.boite((*m, q["ztoit"] - .05), (L, .4, .85), BLANC, "peint", rz=math.atan2(d[1], d[0]), dessous=False)
    return s


# -- le Sillon de Bretagne : volumes de ville_releve.sillon(), origine sur la tour. Un niveau tous les 2,70 m, calé sur les toits : la même trame pour toutes les ailes.
SIL = lin((226, 227, 224)); SIL_B = lin((120, 125, 128)); C_S = (-2882.5, 4523.5)
SILLON = {**_c, **dict(mur=(SIL, "peint"), nu=(SIL, "peint"), toit=(lin((150, 146, 140)), "beton"), rubans=[(.95 + 2.7 * k, 1.35) for k in range(31)], trumeaux=(3.3, .9), alleges=(.85, (lin((150, 156, 160)), "peint")), vitre=lin((58, 70, 80)), menu=lin((52, 56, 60)), retrait=.7, bas=4., pied=.7, plafond=140., seuil=8., saillie=.16)}


def sillon():
    J = json.load(open(D + "ville_releve.json")); o = np.array(C_S); s = Bat("sillon_de_bretagne", *o, 0., lambda u, v: 45.75)
    for k in sorted((k for k in J if k.startswith("sillon_")), key=lambda k: int(k[7:])):
        q = J[k]; ajoute(s, q, o, SILLON); z1 = q["ztoit"]
        for a, b in (np.array(x) - o for x in q["bords"]):                # l'acrotère : 1,1 m au-dessus du toit au LiDAR
            L = float(np.linalg.norm(b - a))
            if L > .6: d = (b - a) / L; m = (a + b) / 2 - np.array((d[1], -d[0])) * .15; s.boite((*m, z1 - .05), (L, .3, 1.15), SIL_B, "peint", rz=math.atan2(d[1], d[0]), dessous=False)
    P = [(5.6 * math.cos(i * math.pi / 3 + .52), 5.6 * math.sin(i * math.pi / 3 + .52)) for i in range(6)]; s.etages([(129.4, P), (132., P)], SIL_B, "peint", (False, True))      # l'étage technique, six pans au LiDAR
    for z0, z1, l, c in ((132., 141., .9, FER), (141., 150., .55, FER), (150., 159.5, .22, SIL)): s.boite((-.4, 0., z0), (l, l, z1 - z0), c, "peint", dessous=False)      # le mât : hauteur mesurée, épaisseur supposée
    return s


# ---- sortie
FAIRE = dict(sillon=sillon, hopital=hopital, beghin_say=beghin_say, talensac=talensac, hotel=hotel, prefecture=prefecture, congres=congres, bourse=bourse, quais=quais, hangar=hangar, memorial=memorial, chu=chu, museum=museum, serres=serres, manufacture=manufacture, lieu_unique=lieu_unique, clemenceau=clemenceau, ensa=ensa, beaux_arts=beaux_arts, gare_etat=gare_etat, mediatheque=mediatheque, saupin=saupin, beaulieu=beaulieu, ancien_palais=ancien_palais, porte_saint_pierre=porte_saint_pierre, jules_verne=jules_verne, sainte_anne=sainte_anne, cap44=cap44, hotel_region=hotel_region, cga=cga, conservatoire=conservatoire, saint_jacques=saint_jacques, oratoire=oratoire, immaculee=immaculee, **{q: globals()["dix_" + q] for q, _, _ in DIX.values()}); BAT = "BATIMENT0000000"; NOM = " Nom et emprise : BD TOPO et OpenStreetMap."
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources datées, et ce qui est supposé
    "sillon_de_bretagne": dict(masque=[BAT + "303216681", "BATIMENT0000000314934616", BAT + "303216683"], source="Paliers, hauteur des toits, largeur des ailes, étage technique et haut du mât : relief LiDAR HD de l'IGN au pas de 0,5 m. Tracé des ailes : BD TOPO, élargie de 0,7 m d'après le LiDAR. Supposé, non mesuré : tout le dessin des façades (un bandeau vitré par étage de 2,70 m, une travée tous les 3,3 m), la répartition du blanc et du gris, l'épaisseur du mât. Bardage d'aluminium gris et blanc, menuiseries anthracite : presse et forum PSS-Archi, lus et non vérifiés sur photo. Manquent : les tours d'ascenseurs du flanc sud." + NOM),
    "marche_talensac": dict(masque=[BAT + "302944758", BAT + "302944759", BAT + "302944760"], source="Position, nef voûtée en trois paliers, hauteur des bas-côtés en gradins, auvent, bouts à pans coupés, lanterneaux du faîte : LiDAR HD 2024. Béton gris, bandeau vitré de la nef, vitrage en éventail des pignons, porche de béton du sud-est, briques : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0), petites et prises de loin. Supposé, non mesuré : nombre et largeur des boutiques, rideaux de tôle, place des trois entrées latérales (déduites de l'auvent plus haut à ces endroits), dessin du bout nord-ouest." + NOM),
    "prefecture": dict(masque=[BAT + "302930352", BAT + "302930353"], source="Volume, toits, place et hauteur de chaque mur du palais et de son aile : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Soubassement de granit, deux étages de hautes fenêtres, corniche, avant-corps au milieu des deux grandes façades, fenêtres de l'aile : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Supposé, non mesuré : nombre exact et place des fenêtres (une travée tous les 4,1 m pour le palais, 3 m pour l'aile), colonnes et fronton des avant-corps (quatre colonnes, dessin type), portes ; les escaliers du quai et les lucarnes manquent." + NOM),
    "cite_des_congres": dict(masque=[BAT + "302923943", BAT + "302932577", BAT + "302932676", BAT + "302932675"], source="Volume, toits (dont les sheds de la grande halle et la cage de scène de l'auditorium), place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Bardage clair et bandeau vitré de la cage de scène, vitrage du bas de l'auditorium sous des lames de métal, bandeaux vitrés de la halle : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0), peu nombreuses. Supposé, non mesuré : hauteur et nombre des bandeaux vitrés, toutes les façades que les photos ne montrent pas (dont la grande galerie d'entrée), les portes ; aucune enseigne n'est dessinée." + NOM),
    "palais_de_la_bourse": dict(masque=[BAT + "302930989"], source="Volume, toits (dont la partie haute au milieu), place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Péristyle de dix colonnes au sud-ouest, soubassement de granit, deux étages de fenêtres (frontons sur celles du bas), entablement : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Supposé, non mesuré : profondeur du péristyle (3,6 m), dessin des colonnes (un modèle corinthien, alors que les vraies sont ioniques), nombre exact et place des fenêtres (une travée tous les 2,95 m), façade sur la place du Commerce ; les statues manquent." + NOM),
    "quais_gare": dict(masque=[BAT + "303962991", *("BATIMENT00000000" + c for c in ("29192284", "29191987", "29192228", "29191988")), BAT + "291501592"], source="Emprise des huit quais : OpenStreetMap, relevé du 23 décembre 2026. Altitude des quais, contour et hauteur des six abris : LiDAR HD 2024 (ce qu'il voit entre 2,8 et 5,4 m au-dessus d'un quai, hors de la gare-pont). Supposé, non mesuré : les poteaux (un tous les 10 m sur l'axe de l'abri), l'épaisseur de l'abri, la hauteur du nez de quai. Les rails ne sont pas modelés : la photo aérienne peinte au sol les montre."),
    "hangar_a_bananes": dict(masque=[BAT + "302915973"], source="Position, longueur (171 m), largeur, hauteur du toit, bande basse du côté est, bloc plus haut du bout sud, quatre files de lanterneaux : LiDAR HD 2024. Mur blanc percé de portes étroites et de fenêtres du côté est : photo de rue Panoramax de 2025 déjà relue pour la maquette (Etalab 2.0). Supposé, non mesuré : les baies vitrées du côté de la Loire (aucune photo relue ne les montre), les pignons, le nombre de lanterneaux par file ; ni enseignes ni terrasses." + NOM),
    "memorial_abolition": dict(masque=[], source="Place et longueur du verre, des trois volées de 25 marches, du passage et de l'ascenseur : OpenStreetMap, relevé du 23 décembre 2026 (ODbL). Profondeur de la cour (4 m sous l'esplanade), pente du verre (45°), rive de l'escalier, poutres, blocs gris, hauteur de l'édicule : LiDAR HD 2024. Longueur (90 m) et pente du verre, publiées aussi par memorial.nantes.fr. Hauteur du verre hors du sol (environ 1,4 m, à 20 cm près), couleurs et matières : photos de rue Panoramax du 27 août 2024 (CC BY-SA 4.0), consultées et non reprises. Supposé, non mesuré : la largeur exacte de chaque panneau (entre 1,6 et 2,7 m d'après la presse), les équerres du dos, le dessin du puits de lumière au couchant et de l'édicule, la place de chaque plaque du sol. Les textes gravés ne sont pas reproduits dehors."),
    "chu_hotel_dieu": dict(masque=[BAT + "302930176"], source="Volume en croix, toits, place et hauteur de chaque mur (jusqu'à 44 m) : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Supposé, non mesuré : tout le dessin des façades (un bandeau vitré par étage de 3,6 m, des trumeaux tous les 3,2 m), faute de photo de rue relue ; les autres bâtiments de l'hôpital restent tels quels." + NOM),
    "museum": dict(masque=[BAT + "302928354"], source="Volume, toits (dont le pavillon central), place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Soubassement, deux étages de fenêtres droites, corniche : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Supposé, non mesuré : nombre exact et place des fenêtres (une travée tous les 3,8 m), porte sur le square, façades sur la cour ; les chaînes d'angle et les oculus des pavillons manquent." + NOM),
    "serres_jardin_des_plantes": dict(masque=[BAT + "303962972", BAT + "303962896", BAT + "303962988"], source="Volume, toits et murs du Palmarium (8 m) et de deux serres basses : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Le choix de ces trois bâtiments comme serres vitrées vient de la photo aérienne de l'IGN, où leurs toits sont clairs et nervurés ; une quatrième construction voisine, au toit sombre, est laissée telle quelle. Supposé, non mesuré : le vitrage (trame type), le muret, les portes." + NOM),
    "manufacture_des_tabacs": dict(masque=[BAT + c for c in ("303962621", "303962618", "303962622", "303962626", "303962627")], source="Volume, toits, place et hauteur de chaque mur du corps principal et de quatre ailes : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Rez-de-chaussée à baies cintrées, deux étages de fenêtres droites, bandeaux, corniche : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Supposé, non mesuré : nombre exact et place des fenêtres (une travée tous les 3,6 m), façades sur les cours ; les passerelles rouges, les lucarnes et les souches manquent." + NOM),
    "lieu_unique": dict(masque=[BAT + "302932678"], source="Volume en éventail, sheds et place de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Enduit gris à bandeaux du mur ouest, bardage à lames de verre du mur sud : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position et nom du bâtiment : OpenStreetMap (ODbL). Supposé, non mesuré : les grandes baies d'atelier des autres murs, leur nombre et leur place ; la tour LU voisine est un modèle à part." + NOM),
    "lycee_clemenceau": dict(masque=[BAT + "303963172"], source="Volume, toits d'ardoise, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom du bâtiment : OpenStreetMap (ODbL). Supposé, non mesuré : tout le dessin des façades (trois rangs de fenêtres droites, une travée tous les 3,4 m, soubassement, corniche), faute de photo de rue relue ; le pavillon d'entrée et son horloge ne sont pas détaillés." + NOM),
    "ecole_architecture": dict(masque=[BAT + "302929976"], source="Volume, terrasses et place de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Ossature de béton et parois translucides : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position, nom, année (2009) et architectes (Lacaton et Vassal) : OpenStreetMap (ODbL). Supposé, non mesuré : la hauteur des étages (4,6 m), la trame des poteaux (8 m) ; la rampe extérieure et les terrasses ouvertes ne sont pas détaillées." + NOM),
    "ecole_beaux_arts": dict(masque=[BAT + "302923339"], source="Volume, sheds et pignons en dents de scie : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Habillage translucide et rez-de-chaussée vitré : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position, nom, année (2017) et architecte (Franklin Azzi) : OpenStreetMap (ODbL). Supposé, non mesuré : la hauteur du rez-de-chaussée vitré, la trame des montants ; les versants vitrés des sheds ne sont pas distingués." + NOM),
    "gare_de_l_etat": dict(masque=[BAT + "302923053"], source="Volume, toits et place de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Ancienne façade à baies cintrées au sud, extension sombre à fenêtres étroites sur un rez-de-chaussée clair : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position, nom et année (1887) : OpenStreetMap (ODbL). Supposé, non mesuré : le nombre et la place des baies (une travée tous les 4,8 m au sud, 3,1 m ailleurs) ; le pavillon central n'est pas détaillé." + NOM),
    "mediatheque_jacques_demy": dict(masque=[BAT + "302923047"], source="Volume, toits et place de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Murs blancs, arcades du rez-de-chaussée, grandes baies sombres des étages : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le nombre et la place des baies (une travée tous les 6,4 m), les façades sur la cour ; la verrière de l'entrée manque." + NOM),
    "stade_marcel_saupin": dict(masque=[BAT + "303962303"], source="Place et taille de la tribune nord, pente de son toit (21,0 m devant, 19,5 m derrière), niveau du terrain : LiDAR HD 2024. Emprise du terrain, nom du stade : OpenStreetMap (ODbL), relevé du 23 décembre 2026. Supposé, non mesuré : les lignes du terrain (105 m sur 55) et les buts, le nombre de gradins (dix) et leurs sièges, les nervures du toit ; les mâts d'éclairage manquent." + NOM),
    "palais_des_sports_beaulieu": dict(masque=["BATIMENT0000000029186225"], source="Volume à pans coupés, toit et place de chaque mur de la grande salle : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Bardage sombre et vitrages : deux photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position et nom : OpenStreetMap (ODbL) ; année (1973) : BD TOPO. Supposé, non mesuré : la hauteur et le nombre des bandeaux vitrés ; les salles annexes restent telles quelles." + NOM),
    "ancien_palais_de_justice": dict(masque=[BAT + "302928328"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Soubassement, étage noble, attique, pilastres et corniche : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position, année (1852) et architectes (Chenantais, Seheult) : OpenStreetMap (ODbL). Supposé, non mesuré : le nombre exact et la place des fenêtres (une travée tous les 3,8 m), les façades sur cour, le dessin de l'avant-corps à colonnes et de son fronton ; le groupe sculpté qui le couronne manque." + NOM),
    "porte_saint_pierre": dict(masque=[BAT + "302930350"], source="Volume, toit, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Moellons sombres, passage voûté, fenêtres à encadrement clair : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : la taille du passage, la place exacte des fenêtres ; les mâchicoulis et la tourelle ne sont pas détaillés." + NOM),
    "musee_jules_verne": dict(masque=[BAT + "302926613"], source="Volume, toit, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit blanc, le nombre et la place des fenêtres (une travée tous les 2,9 m, trois niveaux), les bandeaux." + NOM),
    "eglise_sainte_anne": dict(masque=[BAT + "302911018"], source="Volume, toits, clocher, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre (une tous les 5,6 m), le soubassement, la corniche ; le portail et le détail du clocher manquent." + NOM),
    "cap_44": dict(masque=[BAT + "302926704", BAT + "302926703"], source="Volume, toit, place et hauteur de chaque mur des deux corps : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Année (1974 pour la BD TOPO : celle d'un remaniement, le bâtiment d'origine est plus ancien) : BD TOPO. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'ossature de béton à bandes vitrées (huit niveaux de 3,5 m, un poteau tous les 4,2 m) ; le bâtiment a été transformé depuis le vol de 2024." + NOM),
    "hotel_de_region": dict(masque=[BAT + "302932847"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs clairs et les trois bandes vitrées ; année (1990) : BD TOPO." + NOM),
    "immeuble_cga": dict(masque=[BAT + "302929184"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton clair et les fenêtres en bandes (sept niveaux) ; année (1935) : BD TOPO." + NOM),
    "conservatoire": dict(masque=[BAT + "302932890"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs blancs et les deux bandes vitrées ; année (1997) : BD TOPO." + NOM),
    "eglise_saint_jacques": dict(masque=[BAT + "302932035"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre (une tous les 4,6 m), le soubassement, la corniche ; le portail manque." + NOM),
    "chapelle_oratoire": dict(masque=[BAT + "303961743"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre, le soubassement, la corniche ; la façade baroque sur la place n'est pas détaillée." + NOM),
    "chapelle_immaculee": dict(masque=[BAT + "303963161"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre, le soubassement, la corniche ; le portail manque." + NOM),
    "halle_6": dict(masque=["BATIMENT0000002011295819"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : la brique et les deux bandes vitrées ; la halle a été transformée, son état actuel n'est pas relevé." + NOM),
    "trempo": dict(masque=["BATIMENT0000000327814936"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton et les fenêtres en bandes (huit niveaux) ; année (2011) : BD TOPO." + NOM),
    "sucrerie_beghin_say": dict(masque=[BAT + c for c in ("302927285", "302926945", "302927284", "302927128", "302926950", "302926947")], source="Volume, toits, place et hauteur des murs : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits ; silo et cheminée dessinés sur leurs points LiDAR (cheminée : 78 m au-dessus du sol ; Nantes Métropole écrit 83 m). Composition de l'usine, dates et protection : notice Mérimée PA44000077 et Nantes Métropole ; bleu des halles depuis 1991 : PSS-Archi. Couleur des toits : photo aérienne de l'IGN. Supposé, non mesuré : l'étendue exacte du bleu, le nombre et la place des vitrages, les teintes des autres murs, les poteaux de la galerie." + NOM),
    "hopital_loire_sante": dict(masque=["BATIMENT000000" + c for c in ("2479477501", "2479477502", "2479477503", "2479477504", "2479477505", "2479477506", "2479477507", "2479477508", "2479477509", "2479477510", "2499653451", "2499653452", "2499653454", "2499653455", "2499653456", "2499653457", "2499653458", "2499653459", "2499653460", "2499653461", "2499653462", "2499653463", "2499682815")], source="Emprises et cours : BD TOPO de l'IGN, fiches de 2024 à 2026. Hauteurs : LiDAR HD 2024 pour les quatre blocs déjà couverts ce jour-là, BD TOPO pour les autres, que le LiDAR a vus en chantier. Couleur des toits et bord clair : photo aérienne de l'IGN. Supposé, non mesuré : toutes les façades (teinte, hauteur des étages, rythme des fenêtres) ; les équipements techniques des toits et les passerelles manquent." + NOM),
    "manoir_de_la_touche": dict(masque=["BATIMENT0000000302928254"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : la pierre et les fenêtres à encadrement clair (une travée tous les 3,4 m)." + NOM),
    "piscine_leo_lagrange": dict(masque=["BATIMENT0000000302923050"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs blancs et la bande vitrée du rez-de-chaussée." + NOM),
    "piscine_petite_amazonie": dict(masque=["BATIMENT0000000303973910"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs blancs et la bande vitrée ; année (2007) : BD TOPO." + NOM),
    "temple_protestant": dict(masque=["BATIMENT0000000302929024"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton clair et les baies en plein cintre." + NOM),
    "eglise_sainte_madeleine": dict(masque=["BATIMENT0000000029191864"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre (une tous les 4,6 m), le soubassement, la corniche ; le portail manque." + NOM),
    "gare_reze_pont_rousseau": dict(masque=["BATIMENT0000000307088780"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit blanc et les fenêtres." + NOM),
    "auditorium_reze": dict(masque=["BATIMENT0000002011308928"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage sombre et la bande vitrée ; année (2015) : BD TOPO." + NOM),
    "ateliers_de_bitche": dict(masque=["BATIMENT0000000302923941"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit clair et les trois niveaux de fenêtres." + NOM),
    "orangerie_jardin_des_plantes": dict(masque=["BATIMENT0000000303962990"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit clair et les fenêtres ; les grandes baies de l'orangerie ne sont pas relevées." + NOM),
    "chateau_de_la_persagotiere": dict(masque=["BATIMENT0000000302924784"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le tuffeau et les fenêtres à encadrement clair." + NOM),
    "eglise_saint_marc": dict(masque=["BATIMENT0000000303973466"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton clair et la bande vitrée." + NOM),
    "chapelle_bonsecours": dict(masque=["BATIMENT0000000302931658"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre, le soubassement, la corniche." + NOM),
    "monastere_sainte_claire": dict(masque=["BATIMENT0000000302945707"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre, le soubassement, la corniche." + NOM),
    "chapelle_du_martray": dict(masque=["BATIMENT0000000302931760"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les baies en plein cintre, le soubassement, la corniche." + NOM),
    "la_psalette": dict(masque=["BATIMENT0000000302930639"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : la pierre et les fenêtres à encadrement clair." + NOM),
    "cinema_katorza": dict(masque=["BATIMENT0000000302927582"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit clair et les trois niveaux de fenêtres ; l'entrée du cinéma n'est pas dessinée." + NOM),
    "centre_choregraphique": dict(masque=["BATIMENT0000000302936956"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton et les fenêtres en bandes ; année (2002) : BD TOPO." + NOM),
    "theatre_beaulieu": dict(masque=["BATIMENT0000002333256809"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit clair et les fenêtres." + NOM),
    "gymnase_gaston_turpin": dict(masque=["BATIMENT0000000303968715"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_sully": dict(masque=["BATIMENT0000000304020852"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_jean_yves_leroy": dict(masque=["BATIMENT0000000302932192"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute ; année (2005) : BD TOPO." + NOM),
    "complexe_sportif_malakoff": dict(masque=["BATIMENT0000000303973462"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_la_similienne": dict(masque=["BATIMENT0000000302934191"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée." + NOM),
    "halle_de_tennis": dict(masque=["BATIMENT0000000302923858"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_pre_gauchet": dict(masque=["BATIMENT0000000338502508"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et les deux bandes vitrées ; année (2014) : BD TOPO." + NOM),
    "gymnase_port_au_ble": dict(masque=["BATIMENT0000000291658337"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_julien_douillard": dict(masque=["BATIMENT0000000307095647"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée." + NOM),
    "theatre_municipal_reze": dict(masque=["BATIMENT0000000307088612"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton et les fenêtres en bandes ; année (1977) : BD TOPO." + NOM),
    "piscine_victor_jara": dict(masque=["BATIMENT0000002275363028"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs blancs et la bande vitrée." + NOM),
    "mediatheque_diderot": dict(masque=["BATIMENT0000000307064555"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le béton et les fenêtres en bandes ; année (2004) : BD TOPO." + NOM),
    "maison_de_l_erdre": dict(masque=["BATIMENT0000000302944937"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs blancs, la bande vitrée basse et ses poteaux, l'ardoise des toits." + NOM),
    "gymnase_des_cites_unies": dict(masque=["BATIMENT0000000307064724"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute ; année (2013) : BD TOPO." + NOM),
    "gymnase_gaston_serpette": dict(masque=["BATIMENT0000000302919401"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "gymnase_du_coudray": dict(masque=["BATIMENT0000000303984209"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée basse." + NOM),
    "gymnase_du_lycee_reze": dict(masque=["BATIMENT0000000029193095"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute ; le nom du lycée (Jean-Perrin) vient de la place voisine, OpenStreetMap dit seulement « Gymnase du lycée »." + NOM),
    "gymnase_lycee_notre_dame": dict(masque=["BATIMENT0000000307074707"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage clair et la bande vitrée haute." + NOM),
    "le_chronographe": dict(masque=["BATIMENT0000002011308297"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les parois claires translucides et le rez-de-chaussée vitré." + NOM),
    "maison_des_isles": dict(masque=["BATIMENT0000000307069002"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : le bardage sombre et la bande vitrée du rez-de-chaussée." + NOM),
    "cinema_saint_paul": dict(masque=["BATIMENT0000000307085059"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : l'enduit gris, le nombre et le rythme des fenêtres (une tous les 2,9 m environ, sur deux niveaux)." + NOM),
    "manoir_de_la_hautiere": dict(masque=["BATIMENT0000000302911074"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Position et nom : OpenStreetMap (ODbL). Supposé, non mesuré : les murs de moellons, le nombre et la place des fenêtres." + NOM),
    "hotel_de_ville": dict(masque=[BAT + "302931572"], source="Volume, toits, place et hauteur de chaque mur : LiDAR HD 2024, tels que la maquette les avait déjà reconstruits. Soubassement de granit, baies cintrées du rez-de-chaussée, grandes croisées de l'étage, pilastres des bouts d'aile, grille de la cour d'honneur : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0). Supposé, non mesuré : nombre exact et place des fenêtres (une travée tous les 3,3 m environ), façades du nord et de l'est, composées comme celles de la cour ; lucarnes et souches, absentes ; dessin du portail. Seul le corps historique autour de la cour d'honneur est refait, pas les bâtiments du nord de l'îlot." + NOM),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; bpy.ops.wm.read_factory_settings(use_empty=True); mats = R.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f(); s = s if os.environ.get("VILLE_BRUT") else s.elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_ville.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/ville_essai.glb"
    if os.environ.get("VILLE_BLEND"):                                # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["VILLE_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_ville.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
