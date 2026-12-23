"""Le marché de Talensac (1937) et l'hôtel de ville de Nantes, modelés d'après le LiDAR (cotes, toits) et les photos de rue déjà relues de la maquette (composition des façades) :
    .venv/bin/python -I cartes/jumeau/ville_releve.py        le relevé de l'hôtel de ville, d'abord
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_ville.py -- [talensac|hotel...] </dev/null
Entrée : data/jumeau/ile/ile/ville_releve.json (hôtel de ville). Sorties : data/jumeau/ile/ile/emblemes_ville.glb, repère « île », Y vers le haut, et emblemes_ville.json (place, sources, bâtiments remplacés).
Mécanique de blender_gare.py et des scripts dont il hérite : chaque bâtiment a son repère (u, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié.
Talensac : u descend la halle du nord-ouest au sud-est, v > 0 est le côté du nord-est. Tout y est dessiné à la main sur les cotes du LiDAR : nef voûtée en trois paliers, bas-côtés en gradins de 8 m, auvent, deux bouts à pans coupés.
Hôtel de ville : le volume n'est pas redessiné. Les toits sont ceux que roofer a reconstruits au LiDAR, les murs gardent leur place et leur hauteur ; seule leur composition est refaite (soubassement de granit, baies cintrées,
grandes croisées, pilastres, corniche), et la grille de la cour d'honneur est ajoutée. u vers l'est, v vers le nord.
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/ville_essai.glb ; « tout » fait les deux au même endroit. VILLE_BLEND=fichier.blend garde la scène complète, copies comprises."""
import json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_gare as R
A, C, G = R.A, R.C, R.G; B, lin, D, pi, cos, sin, rect, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rect, G.COPIES, G.MODELES
Bat, FEN, OPAQUES, modele = R.Bat, C.FEN, C.OPAQUES, C.modele
BET, BET_C, BET_S, TOIT = lin((190, 186, 176)), lin((212, 209, 200)), lin((150, 147, 140)), lin((176, 176, 172)); VITRE, SOMBRE, NOIR, TOLE = lin((96, 118, 128)), lin((40, 46, 52)), lin((30, 31, 33)), lin((128, 136, 142)); BRIQUE = lin((158, 96, 74))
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


# ---- l'hôtel de ville : origine dans la cour d'honneur
_f = dict(p=.32, ch=.2, b=2, cadre=MENU, vit=SOMBRE, app=1, cc=TUF)
FEN.update(hv_arc={**_f, **dict(a=.62, h=2.7, c=.62, n=4, tr=(.42, .74))}, hv_haute={**_f, **dict(a=.62, h=3.1, tr=(.34, .67), cor=1)}, hv_attique={**_f, **dict(a=.55, h=1.3, tr=(.5,), ch=.14)}, hv_porte={**_f, **dict(a=.85, h=3.4, c=.85, n=5, tr=(.7,), cadre=lin((70, 52, 40)), vit=lin((48, 38, 32)), app=0)})
MODELES.update({k: C.fenetre for k in FEN if k[:3] == "hv_"}); OPAQUES.update({k: 1 for k in FEN if k[:3] == "hv_"})
ZR, PLAFOND, BOUTS, FOND, COUR = 10.8, 29.5, (8552, 8568), (8569,), (8726, 8555)       # plancher du rez-de-chaussée ; plafond : roofer a monté un pan jusqu'à 37 m dans les arbres du nord-est, où le LiDAR ne voit rien au-dessus de 29 m ; murs nommés (numéros de facades.json, carré v34) : bouts d'aile sur la rue, fond et côtés de la cour d'honneur


def pilastre(s, x, z0, z1, l=.5, d=.16): s.boite((x, -d / 2 + .02, z0), (l, d, z1 - z0), TUF, "orne", dessous=False); s.boite((x, -d / 2, z0), (l + .14, d + .1, .4), TUF_S, "orne", dessous=False); s.boite((x, -d / 2, z1 - .45), (l, d + .06, .45), TUF_S, "orne", evase=(1.25, 1.6))      # base, fût, chapiteau


def h_mur(s, m, o, zsol):
    a, b = np.array(m["a"]) - o, np.array(m["b"]) - o; L = float(np.linalg.norm(b - a)); d = (b - a) / L; s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); H = np.minimum(np.array(m["haut"]), PLAFOND); g = m["sol"]; n = m["n"]
    P = [(x - L / 2, min(z, PLAFOND) if z > m["z0"] + .05 else min(m["z0"], g) - 1.2) for x, z in m["tour"]]
    if m["z0"] >= PLAFOND - .1: s.fin(); return 0
    if m["z0"] > zsol + 1 or L < 4 or H.max() - g < 6: s.mur(P, (), TUF_S, "tuffeau"); s.fin(); return 0      # mur de comble, refend, petit retour : nu
    zr = max(ZR, g + .6); hm = lambda x, e=1.1: float(H[max(0, int((x + L / 2 - e) / .5)):int((x + L / 2 + e) / .5) + 1].min(initial=99)); nb = max(1, int((L - 1.) // 3.3)); p = (L - 1.) / nb; X = [(k + .5 - nb / 2) * p for k in range(nb)]; J = []; orne = n in BOUTS + FOND + COUR
    for x in X:
        t = hm(x)
        if t > zr + 4.6: J.append(s.baie("hv_porte" if n in FOND and abs(x) < .1 else "hv_arc", x, zr + (.1 if n in FOND and abs(x) < .1 else .9)))
        if t > zr + 9.2: J.append(s.baie("hv_haute", x, zr + 5.3))
        if t > zr + 11.9: J.append(s.baie("hv_attique", x, zr + 9.8))
        if zr - g > 1.5: s.mur(rect(x - .45, x + .45, g + (zr - g) * .45, g + (zr - g) * .45 + .5), (), SOMBRE, "verre", -.1)      # soupirail du soubassement
    s.mur(P, J, TUF, "tuffeau"); s.mur(rect(-L / 2, L / 2, min(m["z0"], g) - 1.2, zr), (), GRANIT, "bossage", -.07); s.bandeau(-L / 2, L / 2, zr + .1, .12, .2, -.07, GRANIT * 1.1)
    if H.min() > zr + 5.2: s.bandeau(-L / 2, L / 2, zr + 4.75, .16, .34, col=TUF_S)
    if H.min() > zr + 9.4 and H.max() - H.min() < 1.3: C.corniche(s, -L / 2, L / 2, float(H.min()) + .02, .34, .75, col=TUF_S)
    if orne and H.min() > zr + 9.4: [pilastre(s, x, zr + 4.9, zr + 9.15) for x in sorted({-L / 2 + .4, L / 2 - .4, *((X[k] + X[k + 1]) / 2 for k in range(nb - 1))})]
    s.fin(); return len(J)


def h_grille(s, g=9.1):                                              # la grille de la cour d'honneur, sur la rue : piliers de pierre, barreaux, portail au milieu
    a, b = np.array((-10.6, -26.4)), np.array((17.6, -27.1)); L = float(np.linalg.norm(b - a)) / 2; d = (b - a) / (2 * L); s.face(*((a + b) / 2), math.atan2(-d[0], d[1])); s.boite((0, .2, g - .6), (2 * L, .4, 1.3), GRANIT, "bossage", dessous=False)
    for x0, x1 in ((-L + .5, -2.6), (2.6, L - .5)): s.grille(x0, x1, g + .7, g + 4.3, .2, pas=.9); s.boite(((x0 + x1) / 2, .2, g + 4.26), (x1 - x0, .08, .08), FER, "peint")
    s.grille(-2.1, 2.1, g + .1, g + 4.6, .2, pas=.9); s.boite((0, .2, g + 4.6), (4.2, .1, .5), FER, "peint")
    for x, h in ((-L, 4.9), (L, 4.9), (-2.35, 5.6), (2.35, 5.6), (-L / 2 - 1.2, 4.6), (L / 2 + 1.2, 4.6)): s.boite((x, .2, g - .6), (.95, .95, h + .6), TUF, "tuffeau", dessous=False); s.boite((x, .2, g + h), (1.2, 1.2, .28), TUF_S, "orne")
    s.fin()


def hotel():
    q = json.load(open(D + "ville_releve.json"))["hotel_de_ville"]; o = np.array([965., 1340.]); s = Bat("hotel_de_ville", *o, 0., lambda u, v: q["zsol"]); T = np.array(q["toits"]) - [*o, 0.]; T[:, :, 2] = np.minimum(T[:, :, 2], PLAFOND)
    for t in T: nz = np.cross(t[1] - t[0], t[2] - t[0])[2]; s.faces([tuple(p) for p in (t if nz >= 0 else t[::-1])], [(0, 1, 2)], ARD, "ardoise")
    nb = sum(h_mur(s, m, o, q["zsol"]) for m in q["murs"]); h_grille(s); print("    hôtel de ville :", len(T), "triangles de toit,", len(q["murs"]), "murs,", nb, "baies", flush=True); return s


# ---- sortie
FAIRE = dict(talensac=talensac, hotel=hotel); BAT = "BATIMENT0000000"; NOM = " Nom et emprise : BD TOPO et OpenStreetMap."
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources datées, et ce qui est supposé
    "marche_talensac": dict(masque=[BAT + "302944758", BAT + "302944759", BAT + "302944760"], source="Position, nef voûtée en trois paliers, hauteur des bas-côtés en gradins, auvent, bouts à pans coupés, lanterneaux du faîte : LiDAR HD 2024. Béton gris, bandeau vitré de la nef, vitrage en éventail des pignons, porche de béton du sud-est, briques : photos de rue Panoramax de 2025 déjà relues pour la maquette (Etalab 2.0), petites et prises de loin. Supposé, non mesuré : nombre et largeur des boutiques, rideaux de tôle, place des trois entrées latérales (déduites de l'auvent plus haut à ces endroits), dessin du bout nord-ouest." + NOM),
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
