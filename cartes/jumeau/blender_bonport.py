"""L'église Notre-Dame de Bon-Port, place du Sanitat : modelée d'après le LiDAR (cotes, toits, dôme), les photos de rue Panoramax (façades, redressées sur les cotes du LiDAR) et la photo aérienne (teintes des toits) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_bonport.py -- [essai] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_bonport.glb, repère « île », Y vers le haut, et emblemes_bonport.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py, blender_centre.py et blender_reze.py : u de la façade vers le chevet, v vers la gauche, z l'altitude ; l'origine est sous la flèche. Un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
L'église est une croix grecque symétrique : on dessine le flanc gauche, le droit est son miroir. Avec « essai », le fichier va dans $TMPDIR/bonport_essai.glb. BONPORT_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, tempfile, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_reze as Z
C, G = Z.C, Z.G; B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.COPIES, G.MODELES
OPAQUES, modele = C.OPAQUES, C.modele
G.MATS.update(fresque=(.8, 0)); G.PERIODE.update(fresque=1.)
T, T_S, T_G, NOIR = lin((236, 226, 206)), lin((216, 204, 181)), lin((158, 149, 132)), lin((40, 38, 38)); GRANIT = lin((186, 154, 120)); ROUGE, ROUGE_S = lin((134, 44, 48)), lin((96, 30, 34)); ZINC, PLOMB, ARD = lin((184, 188, 190)), lin((160, 164, 166)), lin((66, 71, 80)); VERT, FER, OR, BLANC = lin((92, 104, 100)), lin((46, 50, 52)), lin((196, 160, 84)), lin((255, 255, 255)); BRUN = lin((74, 70, 60)); VERRE = lin((58, 64, 72))


def images(base=G.images):                                          # la grande peinture du tympan : des silhouettes claires sur un fond brun, sans rien recopier du décor réel
    o = base(); g = np.random.default_rng(29); H, W = 128, 256; y, x = np.mgrid[0:H, 0:W]; c = np.ones((H, W, 3)) * np.array([.30, .20, .17]); c *= (1.15 - .45 * y / H)[..., None]
    for _ in range(90): a, b, r = g.uniform(0, W), g.uniform(0, H), g.uniform(6, 26); m = np.exp(-(((x - a) / r) ** 2 + ((y - b) / r) ** 2)); c += m[..., None] * g.normal(0, .05) * np.array([1, .8, .7])
    for k in range(17):
        a = 12 + k * 14.5 + g.uniform(-3, 3); h = g.uniform(34, 52) + 26 * (1 - abs(a - W / 2) / (W / 2)); ton = g.uniform(.30, .62) * np.array([1, g.uniform(.72, .92), g.uniform(.55, .85)]); w = 5.5 * np.clip((y - (H - h)) / h * 1.2, .35, 1); m = ((np.abs(x - a) < w) & (y > H - h)) | (np.hypot(x - a, y - (H - h) + 1) < 3.2); c = np.where(m[..., None], c * .45 + ton * .55, c)
    a = np.ones((H, W, 4), "f4"); a[..., :3] = np.clip(c + g.normal(0, .012, (H, W, 1)), 0, 1); im = bpy.data.images.new("tex_fresque", W, H); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG"; f = tempfile.mkdtemp() + "/fresque.jpg"; im.save(filepath=f, quality=80); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_fresque"; o["fresque"] = im; return o


G.images = images

# ---- relevé : altitudes du terrain (MNT), plans des murs et des corniches, une moitié ; v compté depuis l'axe de la nef, à 10 cm à gauche de celui du dôme
SOL = G.sol((-27, -23, -19, -15, -11, -7, -3, 1, 5, 9, 13, 17, 21, 25, 29), (-24, -20, -16, -12, -8, -4, 0, 4, 8, 12, 16, 20, 24), ((11.3, 11.3, 11.4, 11.5, 11.6, 11.7, 11.9, 12.1, 12.3, 12.5, 12.8, 13.0, 13.2, 13.5, 13.7), (11.2, 11.3, 11.4, 11.6, 11.7, 11.9, 11.9, 12.1, 12.1, 12.3, 12.6, 12.9, 13.1, 13.2, 13.5), (11.2, 11.3, 11.7, 11.8, 11.9, 11.9, 11.9, 12.1, 12.1, 12.2, 12.4, 12.7, 13.0, 13.2, 13.3), (11.2, 11.3, 11.8, 11.9, 11.9, 11.9, 12.0, 12.1, 12.1, 12.1, 12.3, 12.6, 12.8, 13.1, 13.2), (11.2, 11.2, 11.9, 11.9, 11.9, 12.0, 12.0, 12.2, 12.1, 12.1, 12.2, 12.5, 12.7, 12.9, 13.1), (11.1, 11.5, 11.9, 11.9, 12.0, 12.0, 12.1, 12.2, 12.1, 12.1, 12.1, 12.3, 12.6, 12.8, 13.0),
    (11.1, 11.3, 11.9, 12.0, 12.0, 12.0, 12.1, 12.2, 12.2, 12.1, 12.0, 12.2, 12.4, 12.7, 12.9), (11.1, 11.3, 11.8, 12.0, 12.0, 12.1, 12.1, 12.2, 12.2, 12.1, 12.1, 12.0, 12.3, 12.5, 12.6), (11.0, 11.1, 11.4, 11.8, 12.1, 12.1, 12.2, 12.3, 12.2, 12.1, 12.1, 12.0, 12.0, 12.3, 12.5), (10.9, 11.0, 11.6, 11.3, 11.8, 12.2, 12.2, 12.3, 12.2, 12.2, 12.0, 12.0, 12.0, 12.1, 12.3), (10.9, 10.9, 11.4, 11.4, 11.3, 11.7, 12.2, 12.3, 12.2, 11.8, 11.8, 11.8, 11.9, 12.1, 12.1), (10.8, 10.7, 10.9, 11.0, 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.6, 11.7, 11.7, 11.8, 11.9), (10.7, 10.7, 10.7, 10.8, 10.9, 11.0, 11.2, 11.3, 11.4, 11.4, 11.5, 11.6, 11.7, 11.7, 11.8)))
AX = .1
BAS = [(-19.5, 4.05), (-20.95, 4.05), (-20.95, 8.), (-18.95, 8.), (-18.95, 17.35), (-17.75, 17.35), (-17.75, 18.85), (-9.2, 18.85), (-9.2, 18.78), (9.2, 18.78), (9.2, 18.85), (17.75, 18.85), (17.75, 17.35), (18.95, 17.35), (18.95, 8.), (20.55, 8.), (20.55, 0.)]      # nu des murs, étage du bas ; les deux premiers points sont dans la niche du portail
HAUT = [(-20.8, 0.), (-20.8, 7.85), (-18.8, 7.85), (-18.8, 17.22), (-17.6, 17.22), (-17.6, 18.72), (-9.2, 18.72), (-9.2, 18.62), (9.2, 18.62), (9.2, 18.72), (17.6, 18.72), (17.6, 17.22), (18.8, 17.22), (18.8, 7.85), (20.55, 7.85), (20.55, 0.)]
BORD = [(-21.87, 0.), (-21.87, 8.65), (-19.87, 8.65), (-19.87, 18.1), (-18.08, 18.1), (-18.08, 19.8), (-9.05, 19.8), (-9.05, 19.66), (9.05, 19.66), (9.05, 19.8), (18.08, 19.8), (18.08, 18.1), (19.5, 18.1), (19.5, 8.35), (20.75, 8.35), (20.75, 0.)]      # arête des deux corniches, relevée au LiDAR
BORD_B = [(-19.5, 3.5), (-21.87, 3.5)] + BORD[1:]
Z_SOCLE, Z_CHAP, Z_COR1, Z_COR2, Z_SEUIL = 13.1, 20.85, 22.28, 29.05, 12.4
AILE, PIL = 13.3, (-3.6, -2.13, 2.13, 3.6)                            # axe des travées d'angle et leurs quatre pilastres


class Bat(C.Bat):
    def nervure(s, K, l, y, h, col=T_S, ferme=False, m="orne", plat=False):   # comme G.Eglise.nervure, les deux flancs tournés vers le dehors
        K = np.asarray(K, float); n = len(K); d = np.roll(K, -1, 0) - np.roll(K, 1, 0) if ferme else np.gradient(K, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; q = np.c_[-d[:, 1], d[:, 0]] * l / 2; F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n if ferme else n - 1)]
        if plat: s.faces([(x, y - h * .7, z) for x, z in np.r_[K - q, K + q]], F, col, m, True); return
        c = [(x, y - h, z) for x, z in K]; s.faces([(x, y, z) for x, z in K - q] + c, F, col, m, True); s.faces(c + [(x, y, z) for x, z in K + q], F, col, m, True)


# ---- modèles copiés
def fut(s, L, col, m="tuffeau"):                                      # pilastre adossé : [(z, demi-largeur, saillie)…], trois faces
    s.anneaux([[(-w, 0, z), (-w, -d, z), (w, -d, z), (w, 0, z)] for z, w, d in L], col, m, False, (False, False), False)


@modele(False)
def bp_pilastre(_):                                                   # ordre du bas, de 13,1 à 20,85 m : dé, base moulurée, fût, chapiteau à moulures
    s = Bat("bp_pilastre"); fut(s, [(-.08, .57, .27), (.42, .57, .27), (.44, .6, .3), (.58, .6, .3), (.66, .53, .23), (.76, .54, .24), (.86, .46, .16)], T_S, "orne"); fut(s, [(.86, .46, .16), (7.12, .45, .16)], T); fut(s, [(7.12, .45, .16), (7.16, .49, .2), (7.26, .49, .2), (7.34, .46, .17), (7.44, .5, .21), (7.6, .59, .3), (7.75, .59, .3)], T_S, "orne"); return s


@modele(False)
def bp_corinthien(_):                                                 # ordre du haut, de 22,4 à 27,5 m : dé, base, fût, chapiteau à feuilles et volutes
    s = Bat("bp_corinthien"); fut(s, [(-.12, .53, .22), (.4, .53, .22), (.5, .47, .17), (.6, .43, .14)], T_S, "orne"); fut(s, [(.6, .43, .14), (4.38, .42, .14)], T); fut(s, [(4.38, .42, .14), (4.42, .46, .18), (4.48, .42, .15), (4.95, .47, .22)], T_G, "orne"); s.boite((0, -.16, 4.95), (1.12, .34, .15), T_S, "orne")
    for x in (-.3, 0, .3): s.faces([(x - .14, -.15, 4.48), (x + .14, -.15, 4.48), (x + .12, -.3, 4.74), (x - .12, -.3, 4.74), (x, -.17, 4.8)], [(0, 1, 2, 3), (3, 2, 4)], T_G * 1.05, "orne")
    for e in (1, -1): s.boite((e * .45, -.25, 4.72), (.17, .3, .23), T_G, "orne", rz=e * .6)
    return s


@modele(False)
def bp_modillon(_): s = Bat("bp_modillon"); s.faces([(-.12, 0, 0), (.12, 0, 0), (.12, -.62, .2), (-.12, -.62, .2), (-.12, 0, .42), (.12, 0, .42), (.12, -.62, .42), (-.12, -.62, .42)], [(0, 1, 2, 3), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], T_S, "orne"); return s


@modele(False)
def bp_figure(_):                                                     # un personnage de haut-relief, 1 m : robe, épaules, bras plié, tête
    s = Bat("bp_figure"); c = T_S; s.tour([(.17, 0), (.145, .2), (.12, .5), (.16, .72), (.13, .8), (.045, .84)], 7, c, "orne", ex=1.05, ey=.8, a0=-pi, a1=0.); s.dans((.015, -.03, .9)); s.tour([(.03, -.08), (.07, -.02), (.065, .05), (0, .1)], 6, c * 1.04, "orne"); s.fin()
    s.poutre((.14, -.05, .74), (.24, -.13, .55), .07, c, "orne", cotes=3, bouts=True); s.poutre((.24, -.13, .55), (.12, -.17, .47), .06, c, "orne", cotes=3, bouts=True); s.poutre((-.14, -.05, .74), (-.23, -.1, .92), .065, c, "orne", cotes=3, bouts=True); return s


BAIE_H = contour(.78, 22.75, 24.98, 25.76, 0, 5)


@modele()
def bp_fenetre(_):                                                    # fenêtre des travées d'angle : plein cintre, tympan sculpté, encadrement à crossettes et larmier droit
    s = Bat("bp_fenetre"); K = BAIE_H; s.ruban(K + K[:1], 0, K + K[:1], .42, T_S, "orne"); s.mur(rect(-.78, .78, 22.75, 24.75), (), G.VERRE * .8, "vitrail", .42); s.mur([(.78, 24.75)] + arc(.78, 24.98, 25.76, 0, 5) + [(-.78, 24.75)], (), T_G * 1.1, "orne", .3); s.faces([(-.78, .3, 24.75), (.78, .3, 24.75), (.78, .42, 24.75), (-.78, .42, 24.75)], [(3, 2, 1, 0)], T_G, "orne"); s.nervure(arc(.6, 24.95, 25.55, 0, 4), .12, .29, .1, T_S); s.boite((0, .12, 24.85), (.3, .3, .55), T_S, "orne", evase=(.4, .6))
    s.nervure([(.78, 24.7), (-.78, 24.7)], .1, .3, .12, T_S); s.nervure([(0, 22.75), (0, 24.7)], .07, .4, .06, BRUN); s.nervure([(p * 1.12, q) for p, q in K[1:-1]], .16, 0, .1, T_S); s.boite((0, -.04, 25.62), (.26, .3, .5), T_S, "orne", evase=(1.25, 1.2)); q = [(1.12, 22.6), (1.12, 26.1), (-1.12, 26.1), (-1.12, 22.6)]; s.nervure(q, .14, 0, .1, T_S); s.bandeau(-1.28, 1.28, 26.42, .22, .28); s.faces([(-1.28, 0, 26.14), (-1.28, -.22, 26.3), (-1.28, -.22, 26.42), (-1.28, 0, 26.57), (1.28, 0, 26.14), (1.28, -.22, 26.3), (1.28, -.22, 26.42), (1.28, 0, 26.57)], [(0, 1, 2, 3), (7, 6, 5, 4)], T_S, "orne"); s.boite((0, -.08, 22.3), (2.3, .32, .45), T_S, "orne", dessous=False); return s


@modele()
def bp_jour(_):                                                       # jour jumeau du bas des travées d'angle
    s = Bat("bp_jour"); K = [(1.1, 18.35), (1.1, 19.45), (-1.1, 19.45), (-1.1, 18.35), (1.1, 18.35)]; s.ruban(K, 0, K, .4, T_S, "orne"); s.mur(rect(-1.1, 1.1, 18.35, 19.45), (), G.VERRE * .7, "vitrail", .4); s.boite((0, .2, 18.35), (.28, .4, 1.1), T_S, "orne", dessous=False); s.nervure([(1.3, 18.3), (1.3, 19.75), (-1.3, 19.75), (-1.3, 18.3)], .3, 0, .1, T_S); s.boite((0, -.1, 18.05), (3.1, .3, .26), T_S, "orne"); return s


NS = 16; PAS = 2 * pi / NS; R_BAIE, R_PILE = 9.92, 10.4                # le tambour : seize baies entre seize piles, relevées au LiDAR
BAIE_T = contour(.85, .4, 3.35, 3.52, 0, 3)


@modele()
def bp_baie(_):                                                       # une baie du tambour, z compté de 34,7 m : fenêtre, moulure, table creuse, corniche, parapet
    s = Bat("bp_baie"); w = 1.16; K = BAIE_T; s.mur(rect(-w, w, -.1, 5.75), [K], T); s.ruban(K + K[:1], 0, K + K[:1], .32, T_S, "orne"); s.mur(K, (), VERRE, "verre", .32); [s.nervure([(x, .4), (x, 3.45)], .07, .32, .06, BRUN, plat=True) for x in (-.42, 0, .42)]; s.nervure([(-.85, 2.45), (.85, 2.45)], .08, .32, .06, BRUN, plat=True); s.nervure([(p * 1.1, q) for p, q in K], .16, 0, .1, T_S); s.boite((0, -.08, .22), (2., .25, .18), T_S, "orne")
    s.bandeau(-w, w, 4.12, .22, .3); s.mur(rect(-.85, .85, 4.75, 5.12), (), T_G * .5, "orne", -.015); s.nervure([(-.93, 4.68), (.93, 4.68), (.93, 5.2), (-.93, 5.2)], .1, 0, .07, T_S, True); s.bandeau(-w, w, 5.86, .3, .4); s.mur(rect(-w, w, 5.95, 6.32), (), T_S, "tuffeau", .02); s.faces([(-w, .02, 6.32), (w, .02, 6.32), (w, .32, 6.36), (-w, .32, 6.36), (w, .32, 5.7), (-w, .32, 5.7)], [(0, 1, 2, 3), (3, 2, 4, 5)], T_S, "orne"); s.faces([(e * w, y, z) for e in (1, -1) for y, z in ((.02, 5.9), (.32, 5.7), (.32, 6.36), (.02, 6.32))], [(0, 1, 2, 3), (7, 6, 5, 4)], T_S, "orne"); return s


@modele()
def bp_pile(_):                                                       # une pile du tambour : deux pilastres, entablement saillant, petit fronton et son vase ; z compté de 34,7 m
    s = Bat("bp_pile"); w = .98; q = lambda k: [(-w - k, .6), (-w - k, -k), (w + k, -k), (w + k, .6)]; L = [(-.1, 0), (.35, 0), (.45, -.04), (3.75, -.04), (3.86, .05), (4.0, .22), (4.15, .24), (4.25, 0), (5.35, 0), (5.45, .1), (5.6, .24), (5.75, .26)]; s.anneaux([[(*p, z) for p in q(k)] for z, k in L], T, "tuffeau", False, (False, False), False)
    for x in (-.62, .62): s.dans((x, .05, 0)); fut(s, [(.45, .3, .1), (3.35, .29, .1), (3.4, .33, .14), (3.75, .33, .15), (3.77, .3, .0)], T, "tuffeau"); s.fin()
    a, h, d = w + .27, .42, .27; s.faces([(-a, -d, 5.75), (a, -d, 5.75), (0, -d, 5.75 + h), (-a, .6, 5.75), (a, .6, 5.75), (0, .6, 5.75 + h)], [(0, 1, 2), (1, 4, 5, 2), (3, 0, 2, 5), (4, 3, 5)], T_S, "orne"); s.dans((0, .12, 5.95)); s.tour([(.2, 0), (.16, .3), (.07, .42), (.2, .72), (.24, .88), (.12, 1.05), (.05, 1.2), (.1, 1.32), (0, 1.5)], 8, T_S, "orne"); s.fin(); return s


@modele(False)
def bp_oeil(_):                                                       # petite lucarne ronde de plomb, posée sur chaque côte à deux hauteurs ; z compté du dessus de sa calotte
    s = Bat("bp_oeil"); K = [(.36, -.8)] + arc(.36, -.36, 0, 0, 4) + [(-.36, -.8)]; s.faces([(-.36, 0, -.8), (.36, 0, -.8), (.36, 1.1, -.8), (-.36, 1.1, -.8)], [(0, 1, 2, 3)[::-1]], PLOMB * .8, "plomb"); s.ruban(K[::-1], 0, K[::-1], 1.1, PLOMB * .9, "plomb"); s.mur(K, (), PLOMB, "plomb"); s.mur(poly(0, -.38, .2, 10), (), NOIR, "orne", -.03); s.nervure(poly(0, -.38, .25, 10), .1, 0, .08, PLOMB * .8, True, "plomb"); s.boite((0, .1, -.04), (.16, .3, .2), PLOMB * .8, "plomb", evase=(.3, .3), dessous=False); return s


# ---- pièces
def loft(s, W, E, R, col, m="orne"):                                  # moulure tendue du nu W à l'arête E : profil (part de la saillie, altitude)
    P = lambda f, z: [(a + (c - a) * f, b + (d - b) * f, z) for (a, b), (c, d) in zip(W, E)][::-1]
    for k, ((f, z), (g, y)) in enumerate(zip(R, R[1:])): s.lame(P(f, z), P(g, y), col[k] if isinstance(col, list) else col, m)


def pans(s, W, z0, z1, decor, col=T, m="tuffeau"):                    # murs le long d'une ligne ; decor[k](demi-longueur) dessine le pan k et rend ses percements
    for k, ((a, b), (c, d)) in enumerate(zip(W, W[1:])):
        L = math.hypot(c - a, d - b) / 2
        if L < .01: continue
        s.face((a + c) / 2, (b + d) / 2, math.atan2(c - a, b - d)); J = decor[k](L) if k in decor else (); s.mur(rect(-L, L, z0, z1), J or (), col, m); s.fin()


def modillons(s, x0, x1, z=28.12, y=-.12, pas=.5): n = max(1, round((x1 - x0) / pas)); [s.copie("bp_modillon", (x0 + (x1 - x0) * (k + .5) / n, y, z)) for k in range(n)]


def porte(s, a, z0, z1, zh, ah, p=.5, imposte=.8, cons=True):         # porte rouge à deux vantaux : ébrasement, imposte vitrée, chambranle, corniche sur consoles ; rend le percement
    K = [(a, z0), (a, z1), (-a, z1), (-a, z0)]; s.ruban(K + K[:1], 0, K + K[:1], p, T_S, "orne"); zi = z1 - imposte; s.mur(rect(-a, a, z0, zi), (), ROUGE, "bois", p); s.boite((0, p - .06, zi - .06), (2 * a, .12, .14), ROUGE, "bois"); s.mur(rect(-a, a, zi, z1), (), ROUGE_S * .5, "bois", p); n = 3 if a > 1.2 else 2; H = zi - z0
    for k in range(n): w = 2 * a / n; x = -a + w * (k + .5); s.mur(rect(x - w * .38, x + w * .38, zi + .14, z1 - .12), (), VERRE * .7, "verre", p - .02)
    for e in (1, -1):
        for t0, t1 in ((.05, .3), (.36, .66), (.72, .95)): x = e * a / 2; s.mur(rect(x - a * .33, x + a * .33, z0 + H * t0, z0 + H * t1), (), ROUGE_S, "bois", p - .015); s.mur(rect(x - a * .24, x + a * .24, z0 + H * t0 + .1, z0 + H * t1 - .1), (), ROUGE, "bois", p - .03)
    s.boite((0, p - .03, z0), (.07, .06, H), ROUGE_S, "bois", dessous=False); c = .3; s.ruban([(a + c, z0), (a + c, z1 + c), (-a - c, z1 + c), (-a - c, z0)], -.1, K, -.1, T_S, "orne"); s.ruban([(a + c, z0), (a + c, z1 + c), (-a - c, z1 + c), (-a - c, z0)], 0, [(a + c, z0), (a + c, z1 + c), (-a - c, z1 + c), (-a - c, z0)], -.1, T_S, "orne"); s.ruban(K, -.1, K, 0, T_S, "orne")
    s.boite((0, -.22, zh - .42), (2 * ah - .2, .44, .16), T_S, "orne"); s.boite((0, -.3, zh - .26), (2 * ah, .6, .2), T_S, "orne"); s.faces([(-ah, -.6, zh - .06), (ah, -.6, zh - .06), (ah, 0, zh + .1), (-ah, 0, zh + .1)], [(0, 1, 2, 3)], T_G, "orne"); s.boite((0, -.05, z1 + c), (2 * a + .5, .1, zh - .42 - z1 - c), T, "tuffeau")
    if cons: [s.boite((e * (ah - .32), -.17, zh - 1.35), (.26, .3, .93), T_S, "orne", evase=(1.05, 1.25)) for e in (1, -1)]
    return [(a, z0), (a, z1), (-a, z1), (-a, z0)]


def perron(s, L, z, u, sens, n, sol, g=.33):                          # volée droite devant une porte, dans le repère du mur : L demi-largeur, sommet z
    h = (z - sol) / n; [s.boite((0, -(u + g * k) / 2, sol - .5), (2 * L + .12 * k, u + g * k, z - h * k - sol + .5), GRANIT * (1.05 - .02 * (k % 2)), "moellon", dessous=False) for k in range(n)]


def rampe(s, x, y0, y1, z0, z1): s.poutre((x, y0, z0 + .95), (x, y1, z1 + .95), .06, FER, "peint"); [s.poutre((x, y, z), (x, y, z + .95), .05, FER, "peint") for y, z in ((y0, z0), (y1, z1), ((y0 + y1) / 2, (z0 + z1) / 2))]


def lisse(P, n):                                                      # courbe de Catmull-Rom par les points relevés, n intervalles réguliers
    P = np.array([2 * np.array(P[0]) - P[1], *P, 2 * np.array(P[-1]) - P[-2]], float); Q = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): t = np.linspace(0, 1, 12, endpoint=False)[:, None]; Q += (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)).tolist()
    Q = np.array(Q + [P[-2]]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]; w = np.linspace(0, L[-1], n + 1); return [(float(np.interp(x, L, Q[:, 0])), float(np.interp(x, L, Q[:, 1]))) for x in w]


# ---- le dôme : parfaitement de révolution, profil relevé au LiDAR
def dome(s):
    s.tour([(10.5, 28.6), (10.5, 34.3), (10.56, 34.36), (10.78, 34.5), (10.78, 34.68), (9.8, 34.78)], 64, T_S, "tuffeau", rond=False)
    for k in range(NS):
        t = PAS * k; s.face(R_BAIE * cos(t), R_BAIE * sin(t), t); s.copie("bp_baie", (0, 0, 34.7)); s.fin(); t += PAS / 2; s.face(R_PILE * cos(t), R_PILE * sin(t), t); s.copie("bp_pile", (0, 0, 34.7)); s.fin()
    s.tour([(10.1, 40.5), (9.35, 40.62)], 64, PLOMB, "plomb", rond=False)
    P = lisse([(9.5, 40.4), (9.45, 41.8), (9.28, 43.4), (8.97, 45.), (8.5, 46.2), (7.9, 47.28), (7.1, 48.46), (6.3, 49.42), (5.4, 50.3), (4.5, 50.98), (3.5, 51.6), (2.5, 52.1), (1.5, 52.47)], 15); f = .47; nr, np_ = 2, 4      # côtes de plomb aux piles, ardoise entre elles
    for k in range(NS):
        c = PAS * (k + .5); a = PAS * f / 2; A = np.linspace(c - a, c + a, nr + 1); F = np.linspace(c + a, c + PAS - a, np_ + 1); q = lambda r, z, V: [(r * cos(t), r * sin(t), z) for t in V]
        s.anneaux([q(r, z, A) for r, z in P], PLOMB, "plomb", False); s.anneaux([q(r - .09, z - .03, F) for r, z in P], ARD, "plomb", False)
        for t, o in ((A[0], 1), (A[-1], -1)): V, W = [(r * cos(t), r * sin(t), z) for r, z in P], [((r - .1) * cos(t), (r - .1) * sin(t), z - .04) for r, z in P]; s.lame(*((V, W) if o > 0 else (W, V)), PLOMB * .8, "plomb")
        for e in (1, -1): s.tuyau([(( r + .03) * cos(c + e * a * .86), (r + .03) * sin(c + e * a * .86), z + .02) for r, z in P[:-1:2]], .045, PLOMB * .85, "plomb", 3)
        for r, z in ((8.82, 47.08), (5.95, 50.42)): s.face(r * cos(c), r * sin(c), c); s.copie("bp_oeil", (0, 0, z + .06), 0, (1.3, 1., 1.25)); s.fin()
    # -- lanterne et flèche
    s.tour([(1.62, 52.3), (1.5, 52.55), (1.55, 53.15), (1.85, 53.45), (1.9, 53.7), (1.82, 53.8), (0, 53.82)], 16, VERT, "plomb", rond=False); s.garde_corps([(1.76 * cos(t), 1.76 * sin(t)) for t in np.arange(8) * pi / 4], 53.75, .95, "quadri", True, .1, VERT); O = lambda r: poly(0, 0, r, 8, pi / 8)
    s.etages([(53.7, O(1.12)), (54.5, O(1.12)), (54.6, O(1.0)), (56.75, O(.96)), (56.85, O(1.05)), (57.1, O(1.27)), (57.35, O(1.29)), (57.65, O(1.13)), (58.0, O(1.04)), (58.45, O(.72)), (58.6, O(.6)), (59.15, O(.57)), (59.25, O(.68)), (59.42, O(.68)), (59.5, O(.5)), (62.5, O(.3)), (65.1, O(.13))], VERT, "plomb")
    for k in range(8): t = k * pi / 4; s.face(.93 * cos(t), .93 * sin(t), t); s.mur(contour(.2, 54.75, 56.1, 56.3, 0, 3), (), NOIR, "orne", -.02); s.nervure(contour(.2, 54.75, 56.1, 56.3, .05, 3), .08, 0, .06, VERT * 1.2, m="plomb"); s.fin(); s.boite((1.13 * cos(t + pi / 8), 1.13 * sin(t + pi / 8), 57.35), (.16, .16, .55), VERT, "plomb", rz=t + pi / 8, evase=(.3, .3), dessous=False)
    s.tour([(.13, 65.1), (.24, 65.35), (.13, 65.6), (.2, 66.1), (.22, 66.4), (.1, 66.75), (.16, 66.95), (.05, 67.1)], 8, OR, "cuivre"); s.poutre((0, 0, 67.), (0, 0, 68.62), .09, OR, "cuivre"); s.poutre((0, -.5, 68.2), (0, .5, 68.2), .09, OR, "cuivre", bouts=True)


# ---- le corps
def corps(s, e):                                                      # une moitié : e = 1 à gauche, -1 à droite (déjà dans le miroir)
    sol = lambda u, v: s.sol(u, e * v + AX); pied = lambda P: [(*p, sol(*p) - 1.2) for p in P]
    paire = lambda nom, z, X: [s.copie(nom, (x, 0, z)) for x in X]
    # -- soubassement de granite : plus avancé sous les pilastres
    S = [(a + (c - a) * f, b + (d - b) * f) for (a, b), (c, d), f in zip(BAS, BORD_B, [0, .3, .3, .3, .3, .33, .33, .33, .2, .2, .33, .33, .33, .3, .3, .3, .3])]; S[0], S[1] = (-19.5, 4.05), (S[1][0], 4.05); s.lame(pied(S)[::-1], [(*p, Z_SOCLE - .06) for p in S[::-1]], GRANIT, "moellon"); s.lame([(*p, Z_SOCLE - .06) for p in S[::-1]], [(*p, Z_SOCLE + .02) for p in BAS[::-1]], GRANIT * 1.1, "moellon")
    # -- étage du bas
    plinthe = lambda *X: [s.bandeau(a, b, 13.62, .05, .1) for a, b in X]
    def angle(L): plinthe((-L, L)); paire("bp_pilastre", Z_SOCLE, PIL); s.copie("bp_jour"); return [rect(-1.1, 1.1, 18.35, 19.45)]
    def aile(L):
        c = AILE - (BAS[3][1] + BAS[4][1]) / 2; X = [-c + x for x in PIL]; plinthe((-L, -c - 1.25), (-c + 1.25, L)); paire("bp_pilastre", Z_SOCLE, X); s.dans((-c, 0, 0)); K = porte(s, .92, Z_SEUIL, 17.12, 18.55, 1.55); g = sol(-21.5, AILE); perron(s, 1.75, Z_SEUIL, .45, 1, 8, g); [rampe(s, x * 1.75, -.5, -2.6, Z_SEUIL, g) for x in (1, -1)]; s.fin(); return [[(x - c, z) for x, z in K]]
    def bras(L):
        plinthe((-L, -1.32), (1.32, L)); paire("bp_pilastre", Z_SOCLE, (-3.5, -2.08, 2.08, 3.5)); [s.boite((x * 2.79, -.18, sol(0, 19.2) - 1.2), (2.7, .4, Z_SOCLE - sol(0, 19.2) + 1.2), GRANIT, "moellon", dessous=False) for x in (1, -1)]; g = sol(0, 20.4)
        if Z_SEUIL - g > .5: perron(s, 1.35, Z_SEUIL, .6, 1, 6, g, .3); [rampe(s, x * 1.35, -.6, -2.2, Z_SEUIL, g) for x in (1, -1)]
        else: s.boite((0, -.5, g - .5), (2.8, 1., Z_SEUIL - g + .5), GRANIT, "moellon", dessous=False)
        return [porte(s, 1., Z_SEUIL, 17.12, 18.5, 1.68, .75, cons=False)]
    s.dans((0, 0, 0)); pans(s, BAS[2:], Z_SOCLE - .1, Z_COR1 + .15, {1: aile, 4: angle, 6: bras, 8: angle}); s.fin()
    s.face(-20.95, (4.05 + 8.) / 2, "o"); s.mur(rect(-1.975, 1.975, Z_SOCLE - .1, Z_COR1 + .15)); [s.copie("bp_pilastre", (6.025 - x, 0, Z_SOCLE)) for x in (5.45, 7.45)]; s.fin(); s.faces([(-20.95, 4.05, Z_SOCLE - .02), (-19.5, 4.05, Z_SOCLE - .02), (-19.5, 4.05, Z_COR1 + .15), (-20.95, 4.05, Z_COR1 + .15)], [(0, 1, 2, 3)], T, "tuffeau")      # joue de la niche
    loft(s, BAS, BORD_B, [(0, Z_CHAP), (.2, Z_CHAP + .04), (.2, 21.05), (.26, 21.1), (.26, 21.5), (.34, 21.55), (.34, 21.68), (.44, 21.72), (.86, 21.8), (.9, 22.08), (1, 22.2), (1, Z_COR1), (-.25, Z_COR1 + .12)], [T_S, T_S, T_S, T, T_S, T_G * .8, T_S, T_G, T_S, T_S, T_S, T_G])
    # -- étage du haut
    haut = lambda L, c=0.: [paire("bp_corinthien", 22.4, [x - c for x in PIL]), s.copie("bp_fenetre", (-c, 0, 0)), [(x - c, z) for x, z in BAIE_H]][-1:]
    def therme(L):                                                    # grande baie en demi-cercle, deux meneaux
        K = arc(4.6, 22.5, 27.1, 0, 12); s.nervure([(x * 1.055, 22.5 + (z - 22.5) * 1.055) for x, z in K], .5, 0, .16, T_S); s.nervure([(x * .985, 22.5 + (z - 22.5) * .985) for x, z in K], .14, .02, .1, T_S); s.ruban(K + K[:1], 0, K + K[:1], .6, T_S, "orne"); s.mur(K, (), G.VERRE * .8, "vitrail", .6)
        for x in (-2.15, 2.15): s.boite((x, .34, 22.4), (.42, .5, 4.05), T_S, "orne", dessous=False); s.boite((x, .3, 25.9), (.62, .62, .22), T_S, "orne")
        [s.nervure([(x, 22.5), (x, 22.5 + math.sqrt(4.6 ** 2 - x * x))], .08, .59, .05, BRUN, plat=True) for x in (-3.3, -1.05, 0, 1.05, 3.3)]; s.nervure([(-3.9, 24.7), (3.9, 24.7)], .08, .59, .05, BRUN, plat=True); return [K]
    pans(s, HAUT[1:], Z_COR1, 28.95, {1: lambda L: haut(L, AILE - (HAUT[2][1] + HAUT[3][1]) / 2), 4: haut, 6: therme, 8: haut}); s.face(-20.8, 6.45, "o"); [s.copie("bp_corinthien", (6.45 - x, 0, 22.4)) for x in (5.42, 7.38)]; s.fin()
    A, F = [(0, 27.5), (.12, 27.53), (.12, 27.68), (.16, 27.72), (.16, 27.95), (.24, 28.02), (.24, 28.1)], [(.12, 28.12), (.12, 28.54), (.86, 28.56), (.9, 28.88), (1, 28.98), (1, Z_COR2), (-.4, Z_COR2)]; R = [(0, 28.)] + [(.24, 28.05), (.24, 28.1)]
    for i, j, P in ((0, 7, A), (7, 9, R), (9, 16, A)): loft(s, HAUT[i:j], BORD[i:j], P, T_S)
    loft(s, HAUT, BORD, [(.24, 28.1), *F], [T_S, T, T_G, T_S, T_S, T_S, T_S])
    for (a, b), (c, d) in list(zip(HAUT, HAUT[1:]))[:11]:             # modillons
        L = math.hypot(c - a, d - b) / 2
        if L > .3: s.face((a + c) / 2, (b + d) / 2, math.atan2(c - a, b - d)); modillons(s, -L - (.35 if L > 3 else 0), L + (.35 if L > 3 else 0)); s.fin()
    for u in (-9.02, 9.02):                                           # descentes de zinc
        s.poutre((u, 19.12, 11.), (u, 19.12, 21.2), .15, ZINC * .55, "zinc", cotes=6); s.poutre((u, 19.12, 21.2), (u, 19.35, 21.7), .16, ZINC * .55, "zinc", cotes=6); s.poutre((u, 18.95, 22.3), (u, 18.95, 28.), .14, ZINC * .55, "zinc", cotes=6)
    # -- fronton : rampants, modillons, demi-tympan
    pente = (32.36 - Z_COR2) / 8.65; zr = lambda v: 32.36 - pente * v; R = [(-20.85, -.85), (-20.97, -.82), (-20.97, -.5), (-21.7, -.47), (-21.74, -.14), (-21.87, -.06), (-21.87, 0)]
    for k, ((a, p), (b, q)) in enumerate(zip(R, R[1:])): s.lame([(a, 8.65, Z_COR2 + p), (a, 0, 32.36 + p)], [(b, 8.65, Z_COR2 + q), (b, 0, 32.36 + q)], T_G if k == 2 else T_S, "orne")
    for v in np.arange(.5, 7.2, .5): z = zr(v) - .5; s.faces([(u, w, z + h - pente * (w - v)) for u, w, h in ((-20.97, v - .11, -.3), (-20.97, v + .11, -.3), (-21.55, v + .11, -.14), (-21.55, v - .11, -.14), (-20.97, v - .11, 0), (-20.97, v + .11, 0), (-21.55, v + .11, 0), (-21.55, v - .11, 0))], [(3, 2, 1, 0), (7, 6, 2, 3), (4, 7, 3, 0), (2, 6, 5, 1)], T_S, "orne")
    # -- toits : fronton, nef, bras, travées d'angle, chaque pan recalé sur les points du LiDAR
    t = lambda *P, m="zinc", c=ZINC: s.dalle([tuple(p) for p in P], c, m)
    zf = 33.0; D_ = (-20.5, 7.7, 29.42); t((-21.87, 8.65, Z_COR2), (-21.87, 0, 32.36), (-14.1, 0, 32.36), D_, (-19.87, 8.1, Z_COR2), (-19.87, 8.65, Z_COR2)); t((-14.1, 0, 32.36), (-13.6, 0, zf), D_); t(D_, (-13.6, 0, zf), (-6., 0, 33.08), (-6., 7.7, 29.6)); t(D_, (-6., 7.7, 29.6), (-8.6, 8.1, 29.55), (-13.35, 8.1, 29.4), (-19.87, 8.1, Z_COR2))
    zt = 33.05; t((-8.2, 19.66, Z_COR2), (0, 10.35, zt), (8.2, 19.66, Z_COR2)); [t((g * 8.2, 19.66, Z_COR2), (0, 10.35, zt), (0, 5., zt), (g * 8.2, 5., 29.62)) for g in (1, -1)]; [t((g * 8.2, 19.66, Z_COR2), (g * 8.2, 5., 29.62), (g * 8.6, 8.1, 29.6), (g * 8.6, 13.35, 29.42), (g * 8.6, 19.8, Z_COR2), (g * 9.05, 19.8, Z_COR2), (g * 9.05, 19.66, Z_COR2)) for g in (1, -1)]
    c = 13.35; h = 3.4; o = (-c, c, 32.); K = [(-c - h, c, 30.5), (-c - h, c + h, 30.12), (-c, c + h, 30.5), (-c + h, c + h, 30.12), (-c + h, c, 30.5), (-c + h, c - h, 30.15), (-c, c - h, 30.5), (-c - h, c - h, 30.15)]; O = [(-19.87, c, Z_COR2), (-19.87, 18.1, Z_COR2), (-18.08, 18.1, Z_COR2), (-18.08, 19.8, Z_COR2), (-c, 19.8, Z_COR2), (-8.6, 19.8, Z_COR2), (-8.6, c, 29.42), (-8.6, 8.1, 29.55), (-c, 8.1, 29.4), (-19.87, 8.1, Z_COR2)]
    [t(o, a, b) for a, b in zip(K, K[1:] + K[:1])]; [t(*[(K + O)[i] for i in q]) for q in ((0, 8, 9, 1), (1, 9, 10, 11), (1, 11, 12, 2), (2, 12, 13, 3), (3, 13, 14, 4), (4, 14, 15, 5), (5, 15, 16, 6), (6, 16, 17, 7), (7, 17, 8, 0))]
    zf = 33.12; t((6., 0, zf), (20.58, 0, zf), (20.58, 6.75, 29.7), (6., 6.75, 29.7)); t((6., 6.75, 29.7), (20.75, 6.75, 29.7), (20.75, 8.35, Z_COR2), (19.5, 8.35, Z_COR2), (8.6, 8.1, 29.6), (6., 7.7, 29.7)); s.faces([(20.55, 0, 28.), (20.55, 7.85, 28.), (20.55, 7.85, Z_COR2), (20.55, 6.75, 29.65), (20.55, 0, zf - .03)], [(0, 1, 2, 3, 4)], T, "tuffeau")
    c, h = 13.4, 1.88; K = [(c + x * h, c + y * h, 31.35) for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; O = [(18.08, 19.8, Z_COR2), (8.6, 19.8, Z_COR2), (8.6, 8.1, 29.6), (19.5, 8.35, Z_COR2)]; t(K[0], O[0], O[1], K[1]); t(K[1], O[1], O[2], K[2]); t(K[2], O[2], O[3], K[3]); t(K[3], O[3], (19.5, 18.1, Z_COR2), K[0]); t(K[0], (19.5, 18.1, Z_COR2), (18.08, 18.1, Z_COR2), O[0])
    q = lambda r: rect(c - r, c + r, c - r, c + r); s.etages([(31.2, q(1.9)), (31.55, q(1.9)), (31.6, q(2.05)), (31.68, q(2.05)), (32.12, q(.95))], ZINC * .8, "zinc"); s.dalle([(*p, 32.14) for p in q(.95)], VERRE * 2, "verre")


def facade(s):                                                        # niche du portail central, peinture, grand arc, tympan sculpté : tout ce qui est dans l'axe
    a, zs = 4.05, 22.32; s.face(-20.8, 0, "o"); H = arc(a, zs, zs + a, 0, 12); s.mur([(-7.85, Z_COR1), (-a, Z_COR1)] + H[::-1] + [(a, Z_COR1), (7.85, Z_COR1), (7.85, 28.95), (-7.85, 28.95)]); s.ruban(H, 0, H, 1.3, T_S, "tuffeau"); s.nervure([(x * 1.09, zs + (z - zs) * 1.09) for x, z in H], .55, 0, .16, T_S); s.nervure([(x * 1.01, zs + (z - zs) * 1.01) for x, z in H], .14, 0, .12, T_S); s.boite((0, -.12, zs + a - .15), (.5, .4, .95), T_S, "orne", evase=(1.35, 1.2))
    s.faces([(x, 1.28, z) for x, z in H], [tuple(range(len(H)))], BLANC, "fresque", True, [(.5 + x / a / 2.02, (z - zs) / a * .98 + .01) for x, z in H]); s.nervure([(x * .97, zs + (z - zs) * .97) for x, z in H], .22, 1.28, .1, T_S)
    for e in (1, -1): s.mur(poly(e * 4.2, 26.9, .42, 12), (), T_S, "orne", -.06); s.nervure(poly(e * 4.2, 26.9, .42, 12), .16, 0, .14, T_S, True); s.copie("bp_figure", (e * 4.2, -.02, 26.6), 0, (.8, .5, .6))
    s.fin(); s.face(-19.5, 0, "o"); K = porte(s, 1.48, Z_SEUIL, 18.2, 19.65, 2.35, .45, 0.02); s.mur(rect(-a, a, 11., zs), [K]); s.boite((0, -.14, 21.72), (2 * a, .28, .42), T_S, "orne"); s.boite((0, -.22, 22.0), (2 * a, .44, .2), T_S, "orne")
    for x, h in ((0, 1.75), (-.55, 1.15), (.55, 1.15), (-1.05, .7), (1.05, .7)): s.copie("bp_figure", (x, -.3, 19.72), 0, (1.4 if x > 0 else -1.4, 1., h))      # groupe sculpté au-dessus de la porte
    s.fin(); s.face(-20.95, 0, "o"); g = SOL(-23, 0); s.faces([(-a, -.05, Z_SEUIL), (a, -.05, Z_SEUIL), (a, 1.45, Z_SEUIL), (-a, 1.45, Z_SEUIL)], [(0, 1, 2, 3)], GRANIT * 1.05, "moellon"); perron(s, a, Z_SEUIL, .3, 1, 8, g); [rampe(s, x * 4., -.4, -2.6, Z_SEUIL, g) for x in (1, -1)]; s.fin()
    s.face(-20.85, 0, "o"); s.mur([(-7.4, Z_COR2 - .1), (7.4, Z_COR2 - .1), (0, 31.75)], (), T); L = [(0, 2.15), (.72, 1.75), (1.4, 1.62), (2.05, 1.38), (2.7, 1.2), (3.3, .98), (3.95, .78), (4.65, .55), (5.4, .36)]; [s.copie("bp_figure", (e * x, -.08, Z_COR2 + .02), 0, (e * (1.25 * max(h, .85)), .95, h)) for x, h in L for e in ((1, -1) if x else (1,))]; s.fin()
    s.faces([(-21.87, -8.65, Z_COR2), (-21.87, 8.65, Z_COR2), (-20.8, 7.4, Z_COR2 + .02), (-20.8, -7.4, Z_COR2 + .02)], [(3, 2, 1, 0)], T_G, "orne"); s.dans((-21.5, 0, 32.2)); s.boite((0, 0, 0), (.6, .6, .5), T_S, "orne", dessous=False); s.tour([(.26, .5), (.3, .8), (.16, 1.05), (.2, 1.25), (0, 1.7)], 8, T_S, "orne"); s.fin(); s.poutre((-21.4, 0, 32.4), (-14.1, 0, 32.4), .2, PLOMB, "plomb")


def chevet(s):                                                        # abside, sacristie et sa façade de la rue, édicules des toits
    n = 24; A = np.linspace(-pi / 2, pi / 2, n + 1); q = lambda r, z: [(20.55 + r * cos(t), r * sin(t), z) for t in A]; s.anneaux([q(5.7, 11.3), q(5.7, 27.2)], T, "tuffeau", False); s.anneaux([q(5.7, 27.2), q(5.78, 27.25), q(5.78, 27.4), q(5.95, 27.55), q(6.0, 27.8)], T_S, "orne", False, rond=False); s.anneaux([q(6.0, 27.8), q(4.3, 28.5), q(2.6, 29.24)], ZINC, "zinc", False); s.anneaux([q(2.6, 29.24), q(2.45, 29.32), q(.02, 29.4)], PLOMB, "zinc", False); s.boite((21.3, 0, 29.2), (.7, 1.3, .55), ZINC, "zinc", dessous=False)
    zb = 11.6; vf, vr = -19.8, -13.4; u0, u1 = 18.9, 25.45; uc = 22.3; ze, zc = 22.7, 24.28      # sacristie : grand comble le long de u, petit comble du pignon vers la rue
    s.dalle([(u0, vr, 25.88), (u1, vr, 25.88), (u1, -6.7, 21.95), (u0, -6.7, 21.95)], ZINC, "zinc"); s.dalle([(u0, vr, 25.88), (u1, vr, 25.88), (u1, -18.9, ze - .05), (u0, -18.9, ze - .05)], ZINC, "zinc")
    vj = lambda z: vr - (25.88 - z) / ((25.88 - ze + .05) / 5.5)
    for u in (u0 + .05, u1 - .05): s.dalle([(uc, -20.05, zc), (uc, vj(zc), zc), (u, vj(ze), ze), (u, -20.05, ze)], ZINC, "zinc")
    s.poutre((u0, vr, 25.9), (u1, vr, 25.9), .18, PLOMB, "plomb"); s.poutre((uc, -20.05, zc + .02), (uc, vj(zc), zc + .02), .16, PLOMB, "plomb")
    s.face((u0 + u1) / 2, -6.9, "n"); L = (u1 - u0) / 2; s.mur(rect(-L, L, zb, 22.1), [rect(x - .5, x + .5, 16.5, 19.) for x in (-1.6, 1.6)]); [(s.mur(rect(x - .5, x + .5, 16.5, 19.), (), VERRE, "verre", .25), s.nervure(rect(x - .55, x + .55, 16.45, 19.05), .14, 0, .08, T_S, True)) for x in (-1.6, 1.6)]; s.fin()
    s.faces([(u1, -6.9, zb), (u1, vf, zb), (u1, vf, ze - .05), (u1, -18.9, ze - .08), (u1, vr, 25.85), (u1, -6.9, 22.05)], [(0, 5, 4, 3, 2, 1)], T, "tuffeau"); s.faces([(u0 + .02, -8.35, 21.), (u0 + .02, -17.2, 21.), (u0 + .02, -17.2, zb), (u0 + .02, vf, zb), (u0 + .02, vf, ze - .05), (u0 + .02, -18.9, ze - .08), (u0 + .02, vr, 25.85), (u0 + .02, -8.35, 22.9)], [(7, 0, 1, 2, 3, 4, 5, 6)], T, "tuffeau")
    # -- façade de la rue, d'après les photos : assises à refends, grande arcade vitrée, porte, bandeau
    s.face(uc, vf, "s"); w, a, zs = 3.2, 2.35, 19.3; H = [(a, 15.6)] + arc(a, zs, zs + a, 0, 8) + [(-a, 15.6)]; pt = [(.52, 13.1), (.52, 15.3), (.36, 15.52), (0, 15.6), (-.36, 15.52), (-.52, 15.3), (-.52, 13.1)]
    s.mur([(-w, zb), (w, zb), (w, ze - .15), (0, zc - .2), (-w, ze - .15)], [H, pt[:3] + [(.3, 15.55), (-.3, 15.55)] + pt[4:]]); s.ruban(H + H[:1], 0, H + H[:1], .5, T_S, "orne"); s.nervure([(a * 1.12, 15.6)] + [(x * 1.12, zs + (z - zs) * 1.12) for x, z in arc(a, zs, zs + a, 0, 8)] + [(-a * 1.12, 15.6)], .42, 0, .12, T_S); s.mur(H, (), VERRE, "verre", .5); s.mur([(a - .02, 18.2)] + arc(a - .02, zs, zs + a - .02, 0, 8) + [(.02 - a, 18.2)], (), lin((176, 158, 128)), "verre", .495)
    for x in (-.78, .78): s.boite((x, .38, 15.6), (.3, .3, 1.75), T_S, "orne", dessous=False); s.boite((x, .38, 18.3), (.24, .28, 3.1 - .35 * abs(x)), T_S, "orne", dessous=False)
    s.boite((0, .28, 17.35), (2 * a, .44, .72), T, "tuffeau"); s.boite((0, .24, 18.02), (2 * a, .5, .2), T_S, "orne"); s.boite((0, .03, 17.4), (1.5, .1, .5), T_S, "orne")      # table du bandeau, l'inscription n'est pas reprise
    for x in (-1.95, -1.55, -1.15, -.4, 0, .4, 1.15, 1.55, 1.95): s.nervure([(x, 15.7), (x, 17.3)], .05, .42, .04, ROUGE_S, m="peint", plat=True); s.nervure([(x, 18.25), (x, zs + math.sqrt(max(.01, a * a - x * x)) - .05)], .05, .48, .04, ROUGE_S, m="peint", plat=True)
    s.nervure([(-a, 19.9), (a, 19.9)], .06, .48, .04, ROUGE_S, m="peint", plat=True); s.ruban(pt + pt[:1], 0, pt + pt[:1], .3, T_S, "orne"); s.mur(pt, (), ROUGE, "bois", .3); [s.mur(rect(x - .17, x + .17, z0, z1), (), ROUGE_S, "bois", .285) for x in (-.24, .24) for z0, z1 in ((13.3, 14.), (14.15, 14.95))]; s.nervure([(p * 1.35, q + (.12 if q > 15 else 0)) for p, q in pt], .26, 0, .14, T_S); s.boite((0, .14, 15.55), (1.5, .4, .5), T, "tuffeau"); s.boite((0, -.1, 15.95), (1.8, .62, .2), T_S, "orne")
    s.poutre((-3.42, -.1, 12.4), (-3.42, -.1, 22.4), .13, ZINC * .55, "zinc", cotes=6)
    for z in (13.95, 14.4, 14.85, 15.3): [s.boite((e * 1.95, -.02, z), (2.4, .05, .05), T_G * .6, "orne") for e in (1, -1)]
    for e in (1, -1):
        s.boite((e * 2.95, -.06, 13.6), (.55, .14, 7.2), T, "tuffeau"); [s.boite((e * 2.95, -.075, z), (.55, .13, .05), T_G * .6, "orne") for z in np.arange(16., 20.6, .45)]; s.boite((e * 2.95, -.12, 20.8), (.68, .28, .2), T_S, "orne"); s.boite((e * 2.95, -.14, 21.0), (.45, .3, 1.), T_G * 1.1, "orne", evase=(1.25, 1.3)); s.boite((e * 2.95, -.16, 22.0), (.75, .4, .3), T_S, "orne")
        for (y0, d0), (y1, d1) in zip(((0, -.55), (-.1, -.5), (-.1, -.3), (-.32, -.22), (-.35, 0)), ((-.1, -.5), (-.1, -.3), (-.32, -.22), (-.35, 0), (0, .06))): V = [(e * 3.32, y0, ze + d0), (0, y0, zc + d0), (0, y1, zc + d1), (e * 3.32, y1, ze + d1)]; s.faces(V, [(0, 1, 2, 3) if e < 0 else (3, 2, 1, 0)], T_S, "orne")
    s.fin()


def bon_port():
    s = Bat("eglise_notre_dame_de_bon_port", -129.33, 548.02, 108.7, SOL); dome(s)
    s.dans((0, AX, 0)); facade(s); chevet(s); corps(s, 1); s.miroir(0); corps(s, -1); s.fin()
    # -- abat-son au-dessus de la travée d'angle droite : caisse à lames, toit à quatre pans
    c = (-13.4, -13.5); q = lambda r: rect(c[0] - r, c[0] + r, c[1] - r, c[1] + r); s.etages([(30.3, q(1.6)), (33.4, q(1.6))], BRUN, "bois"); [s.etages([(z, q(1.62)), (z + .02, q(1.76)), (z + .12, q(1.62))], BRUN * 1.15, "bois") for z in np.arange(31.2, 33.2, .32)]; s.etages([(33.38, q(1.6)), (33.42, q(1.98)), (33.55, q(1.98))], ZINC * .6, "zinc"); [s.pan([(*a, 33.55), (*b, 33.55), (*c, 35.06)], ZINC * .8, "zinc") for a, b in zip(q(1.98), q(1.98)[1:] + q(1.98)[:1])]; s.fin()
    # -- tourelle d'escalier adossée au tambour, au fond à gauche
    s.dans((10.05 * cos(rad(33.7)), 10.05 * sin(rad(33.7)), 0), rad(33.7)); q = lambda r: rect(-.95 - r, .95 + r, -.98 - r, .98 + r); s.etages([(29., q(0)), (43.1, q(0))], T, "tuffeau"); s.etages([(43.1, q(0)), (43.2, q(.06)), (43.35, q(.22)), (43.5, q(.22)), (43.62, q(.05)), (44.15, q(-.4))], T_S, "orne", (False, True)); s.dans((0, 0, 44.1)); s.tour([(.5, 0), (.3, .22), (0, .3)], 8, T_S, "orne"); s.fin(); s.face(.95, 0, "e"); s.mur(rect(-.25, .25, 41.2, 42.4), (), NOIR, "orne", -.02); s.nervure(rect(-.3, .3, 41.15, 42.45), .1, 0, .07, T_S, True); s.fin(); s.fin(); return s


FICHE = dict(masque=["BATIMENT0000000302923530", "BATIMENT0000000302923531"], source="LiDAR HD IGN 2024 (emprise et azimut, corniches à 22,3 et 29,05 m, pans des toits, profil du dôme, tambour et ses seize piles, tourelle, flèche et croix à 68,6 m, abside, toits de la sacristie) ; photos de rue Panoramax de juillet 2025, licence Etalab 2.0, redressées sur ces cotes (ordonnance des façades de la place et des deux flancs, portails, baies, pignon de la sacristie, teintes) ; photo aérienne IGN (teintes des toits) ; MNT (pied des murs). Interprétés : figures du fronton, du portail et des médaillons, réduites à des silhouettes, peinture du tympan, évoquée et non copiée, dessin fin des lucarnes du dôme et de la lanterne, marches des portes latérales (la rampe de la porte est manque). Supposés faute de photo : murs de l'abside, façades arrière et flancs de la sacristie.")

if __name__ == "__main__":
    t0 = time.time(); essai = "essai" in sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True); mats = G.matieres(); s = bon_port()
    if not os.environ.get("BONPORT_BRUT"): s.elague()
    n0 = s.pose(mats); print("   ", s.nom, n0, f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = n0 + sum(len(M) * P[m] for (_, m), M in COPIES.items()); f = os.environ.get("TMPDIR", "/tmp") + "/bonport_essai.glb" if essai else D + "emblemes_bonport.glb"
    if os.environ.get("BONPORT_BLEND"):                              # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["BONPORT_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not essai: J = {"origine": [354500, 6688350], "emblemes": [dict(nom=s.nom, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total, **FICHE)], "masque": sorted(FICHE["masque"])}; json.dump(J, open(D + "emblemes_bonport.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", n0, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
