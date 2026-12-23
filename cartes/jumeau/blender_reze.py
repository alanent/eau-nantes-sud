"""Le nord de Rezé : la Maison Radieuse de Le Corbusier, la mairie, les églises Saint-Pierre et Saint-Paul, modelées d'après le LiDAR (cotes), la photo aérienne et, pour les églises, les photos de rue (forme, couleurs) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_reze.py -- [radieuse|mairie|pierre|paul...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_reze.glb, repère « île », Y vers le haut, et emblemes_reze.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py et de blender_centre.py : chaque bâtiment a son repère (u vers le fond, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/reze_essai.glb ; « tout » les fait tous au même endroit. REZE_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, tempfile, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_centre as C
G = C.G; B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, decale, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.decale, G.COPIES, G.MODELES
Bat, FEN, OPAQUES, modele, fenetre = C.Bat, C.FEN, C.OPAQUES, C.modele, C.fenetre
G.MATS.update(peint=(.9, 0), loge=(.5, 0), garde_reze=(.95, 0)); G.PERIODE.update(loge=1.)
BET, BET_C, BET_S = lin((196, 190, 178)), lin((214, 208, 196)), lin((150, 145, 136)); BLANC, NOIR, ZINC, ARD, VIT = lin((226, 225, 220)), lin((38, 38, 40)), lin((150, 156, 160)), lin((92, 97, 106)), lin((62, 72, 80)); VERT_G = lin((126, 160, 146)); T, T_SALE, T_GRIS, ROUGE = G.T, G.T_SALE, G.T_GRIS, lin((132, 50, 44))
ENDUIT, HARPE, MOEL = lin((206, 188, 160)), lin((232, 226, 212)), lin((150, 142, 128))
PEINTURES = dict(rouge=(178, 54, 44), jaune=(228, 182, 66), bleu=(56, 96, 152), vert=(66, 122, 88), blanc=(228, 224, 214), ocre=(204, 116, 58))


# ---- textures propres à Rezé
def images(base=G.images):
    o = base(); g = np.random.default_rng(11); R = tempfile.mkdtemp()
    def garde(nom, c, q=82, ext="jpg"): H, W = c.shape[:2]; a = np.ones((H, W, 4), "f4"); a[..., :c.shape[2]] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_" + nom, W, H, alpha=c.shape[2] == 4); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG" if ext == "jpg" else "PNG"; f = f"{R}/{nom}.{ext}"; im.save(filepath=f, quality=q); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_" + nom; o[nom] = im
    # fonds de loggia : quatre vignettes ; en haut deux simples (3,7 × 2,29 m), en bas deux doubles (3,7 × 4,83 m)
    N = 512; c = np.zeros((N, N, 3)); BOIS, CLAIR = np.array([.50, .35, .21]), np.array([.80, .77, .70])
    def boite(x0, x1, y0, y1, k): c[int(round(y0)):int(round(y1)), int(round(x0)):int(round(x1))] = k
    def menuiserie(x0, y0, w, h, bas):                               # quatre vantaux de chêne : vitre sombre, rideaux, allège pleine
        boite(x0, x0 + w, y0, y0 + h, BOIS)
        for j in range(4):
            a, b = x0 + w * j / 4 + 3, x0 + w * (j + 1) / 4 - 3; y1, y2 = y0 + 4, y0 + h * (1 - bas) - 3; v = np.linspace(.23, .13, max(1, int(y2) - int(y1)))[:, None, None] * np.array([.86, .98, 1.05]) * g.uniform(.8, 1.2); c[int(y1):int(y1) + len(v), int(a):int(b)] = v
            if g.random() < .42: r = np.linspace(a, b, 5 if g.random() < .5 else 3)[[0, 2 if g.random() < .5 else -1]]; boite(r[0], r[1], y1, y2, CLAIR * g.uniform(.62, .95))
            if bas > .05: boite(a, b, y0 + h * (1 - bas) + 2, y0 + h - 5, [BOIS * 1.18, CLAIR, BOIS * .8][int(g.integers(3))])
    for k in range(2): menuiserie(k * 256, 0, 256, 160, (.20, .0)[k]); menuiserie(k * 256, 160, 256, 176, (.0, .24)[k]); boite(k * 256, k * 256 + 256, 334, 350, BOIS * .7); menuiserie(k * 256, 350, 256, 162, (.22, .0)[k])
    garde("loge", c ** .9, 82)
    # garde-corps de béton : trois rangs de petits jours rectangulaires
    H, W = 64, 128; a = np.ones((H, W, 4)); y, x = (np.arange(H)[:, None] + .5) / H, (np.arange(W)[None] + .5) / W; m = (np.abs((x * 4) % 1 - .5) < .33) & (np.abs((y * 3) % 1 - .5) < .30); a[..., :3] = np.where(m, .55, .97)[..., None]; a[..., 3] = ~m; garde("garde_reze", a, ext="png"); return o


G.images = images


# ---- la Maison Radieuse : origine au centre de la barre, u vers le nord, v vers l'ouest
SOL_R = G.sol((-60, -52, -44, -36, -28, -20, -12, -4, 4, 12, 20, 28, 36, 44, 52, 60), (-20, -14, -9, -4, 0, 4, 9, 14, 20), ((17.6, 17.7, 17.9, 17.9, 17.9, 17.8, 17.8, 17.8, 17.8, 17.9, 16.9, 16.8, 16.9, 16.8, 17.3, 18.1), (17.4, 17.3, 17.5, 17.6, 17.7, 17.8, 17.8, 17.7, 17.6, 17.6, 17.2, 17.2, 16.8, 16.9, 16.9, 17.2), (17.3, 17.2, 17.4, 17.5, 17.5, 17.6, 17.7, 17.5, 17.5, 17.4, 17.1, 17.2, 16.8, 16.8, 16.8, 17.2), (17.2, 17.2, 17.3, 17.4, 17.4, 17.5, 17.5, 17.5, 17.4, 17.3, 17.1, 17.1, 16.9, 16.8, 16.8, 17.2), (17.2, 17.2, 17.3, 17.2, 17.3, 17.4, 17.4, 17.4, 17.3, 17.3, 17.1, 17.1, 16.9, 16.9, 16.9, 17.3), (17.2, 17.1, 17.2, 17.2, 17.2, 17.3, 17.3, 17.2, 17.2, 17.2, 17.1, 17., 16.9, 16.9, 17.2, 17.5), (17.1, 17.2, 17.1, 17., 17.1, 17.1, 17.1, 17.1, 17.1, 17.1, 17.1, 17., 16.9, 17., 17.2, 17.8), (17., 17.1, 17.1, 17.1, 17.2, 17.2, 17.4, 17.3, 17.3, 17.1, 17.1, 17., 17., 17.2, 17.4, 17.4), (16.8, 17., 17.2, 17.3, 17.3, 17.4, 17.4, 17.4, 17.3, 17.3, 17.2, 17.1, 17., 17.3, 17.5, 17.3)))
NIV, LT, HD, PL = 24.14, 3.95, 2.5388, 1.65                           # premier plancher, travée, hauteur d'étage, profondeur des loggias
KZ = lambda k: NIV + HD * k
E_REF, E_DAL = .125, .25                                             # demi-refend, dalle


def _loge(nom, n, garde):                                            # cadre de béton sur n étages, sol, plafond, garde-corps ajouré ; joues et fond à part
    s = Bat(nom); a, h = LT / 2, HD * n; b, t = a - E_REF, h - E_DAL; s.mur(rect(-a, a, 0, h), [rect(-b, b, 0, t)], BET, "beton")
    s.faces([(-b, 0, 0), (b, 0, 0), (b, PL, 0), (-b, PL, 0)], [(0, 1, 2, 3)], BET_S, "beton"); s.faces([(-b, 0, t), (b, 0, t), (b, PL, t), (-b, PL, t)], [(3, 2, 1, 0)], BET_C, "beton")
    if garde:
        for y in (.06, .16): s.faces([(-b, y, .14), (b, y, .14), (b, y, 1.0), (-b, y, 1.0)], [(0, 1, 2, 3)], BET_C, "garde_reze", True, [(0, 0), (4, 0), (4, 1), (0, 1)])
        s.boite((0, .11, .98), (2 * b, .16, .12), BET_C, "beton", dessous=False); s.boite((0, .11, 0), (2 * b, .14, .15), BET_C, "beton", dessous=False)
    else: [s.boite((0, .1, z), (2 * b, .05, .05), NOIR * 1.5, "peint") for z in (.55, 1.0)]
    return s


@modele(False)
def re_loge(_): return _loge("re_loge", 1, True)


@modele(False)
def re_loge2(_): return _loge("re_loge2", 2, True)


@modele(False)
def re_loge0(_): return _loge("re_loge0", 1, False)


@modele(False)
def re_tablette(_): s = Bat("re_tablette"); b = LT / 2 - E_REF; s.boite((0, .5, HD - .19), (2 * b, .96, .10), BET, "beton"); return s     # tablette brise-soleil au milieu d'une double hauteur


def _fond(nom):
    k = int(nom[-1]); n = 1 if k < 2 else 2; s = Bat(nom); b = LT / 2 - E_REF; x = (k % 2) / 2; y0, y1 = (1 - 160 / 512, 1.) if n == 1 else (0., 1 - 160 / 512); e = .002
    s.faces([(-b, PL, 0), (b, PL, 0), (b, PL, HD * n - E_DAL), (-b, PL, HD * n - E_DAL)], [(0, 1, 2, 3)], lin((255, 255, 255)), "loge", True, [(x + e, y0 + e), (x + .5 - e, y0 + e), (x + .5 - e, y1 - e), (x + e, y1 - e)]); return s


def _joue(nom): s = Bat(nom); c = lin(PEINTURES[nom[8:]]); b = LT / 2 - E_REF; s.faces([(b, .0, 0), (b, PL, 0), (b, PL, 1), (b, 0, 1), (-b, 0, 0), (-b, PL, 0), (-b, PL, 1), (-b, 0, 1)], [(1, 0, 3, 2), (4, 5, 6, 7)], c, "peint"); return s   # les deux parois peintes, hautes de 1


MODELES.update({f"re_fond{k}": _fond for k in range(4)}, **{f"re_joue_{k}": _joue for k in PEINTURES}); OPAQUES.update({f"re_fond{k}": 1 for k in range(4)})
FEN.update(re_jour=dict(a=.42, h=1.1, p=.25, ch=0, b=1, tr=(), cadre=BET_S, vit=VIT, app=0, cc=BET), re_noyau=dict(a=.55, h=1.25, p=.3, ch=0, b=1, tr=(), cadre=NOIR * 2, vit=VIT, app=0, cc=BET))


@modele(False)
def re_pile(_):                                                      # pilotis : voile transversal évasé vers le haut, 1 m de haut à l'échelle
    s = Bat("re_pile"); s.etages([(0, rect(-.26, .26, -.95, .95)), (.62, rect(-.30, .30, -1.35, 1.35)), (1., rect(-.36, .36, -2.05, 2.05))], BET, "beton"); return s


def bloc(s, u0, u1, v0, v1, z0, z1, col=BET_C, m="beton", acr=.35, ep=.25, toit=None):    # volume à toit plat ; acr : hauteur de l'acrotère, z1 son dessus
    P, I = rect(u0, u1, v0, v1), rect(u0 + ep, u1 - ep, v0 + ep, v1 - ep)
    if not acr: s.etages([(z0, P), (z1, P)], col, m); s.dalle([(*p, z1) for p in P], BET_S if toit is None else toit, "beton"); return
    s.etages([(z0, P), (z1, P), (z1, I), (z1 - acr, I)], col, m); s.dalle([(*p, z1 - acr) for p in I], BET_S if toit is None else toit, "beton")


def radieuse():
    s = Bat("maison_radieuse", 354279.35 - 354500, 6686487.73 - 6688350, 85.535, SOL_R); g = np.random.default_rng(5); ZB, ZH, ZT = 23.55, KZ(17), 70.06; UO = -38.95; coul = list(PEINTURES)
    def loge(x, k, n, plein=True, tab=False, sx=1.):                 # une loggia et son logement : couleur et menuiserie tirées au sort, toujours les mêmes
        t = (sx, 1, 1); s.copie("re_loge2" if n == 2 else "re_loge" if plein else "re_loge0", (x, 0, KZ(k)), 0, t); s.copie(f"re_fond{int(g.integers(2)) + (2 if n == 2 else 0)}", (x, 0, KZ(k)), 0, t); s.copie("re_joue_" + coul[int(g.choice(6, p=(.2, .2, .17, .16, .15, .12)))], (x, 0, KZ(k)), 0, (sx, 1, HD * n - E_DAL))
        if tab: s.copie("re_tablette", (x, 0, KZ(k)), 0, t)
    # -- façade ouest, relevée travée par travée : les garde-corps au LiDAR, les tablettes au milieu des doubles hauteurs
    vides = {1: (11, 12), 4: (0, 1, 4, 5, 8, 9), 9: (0, 1, 2, 9), 12: (0, 1, 2, 3, 4), 15: (1, 3, 5, 7, 8, 9, 10)}
    s.face(0, 10.55, "n")
    for i in range(23):
        x = -(UO + LT * (i + .5)); k = 0
        while k < 17:
            if k + 1 in vides and not 13 <= i <= 15: loge(x, k, 2, tab=not (i in vides[k + 1])); k += 2
            else: loge(x, k, 1, plein=not (k == 7 and i > 15)); k += 1
    s.fin()
    # -- façade est : jamais vue ; logements traversants, donc l'imbrication inverse
    s.face(0, -8.8, "s")
    for i in [*range(13), *range(16, 23)]:
        x = UO + LT * (i + .5); k = 0
        while k < 17:
            if k in (1, 4, 9, 12, 15): loge(x, k, 2, tab=g.random() < .7); k += 2
            else: loge(x, k, 1, plein=not (k == 8 and i > 15)); k += 1
    s.fin()
    # -- pignon sud : quatre travées
    s.face(-53.9, 0, "o"); q = 3.99
    for i in range(4):
        for k in range(17): loge(-(-7.15 + q * (i + .5)), k, 1, plein=not (i in (0, 3) and k in (2, 5, 10, 13, 16)), sx=q / LT)
    s.fin()
    # -- murs pleins : pignon nord, retours, travée aveugle du sud, retrait du noyau à l'est
    s.face(52.05, 0, "e"); s.mur([(-8.8, ZB), (10.55, ZB), (10.55, ZH), (9., ZH), (9., ZT), (-7.2, ZT), (-7.2, ZH), (-8.8, ZH)], (), BET, "beton"); s.fin()
    def pan(a, b, z0, z1, col=BET): s.faces([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], col, "beton")       # l'extérieur à droite de a → b
    for a, b in (((-52.2, -7.15), (-39., -7.15)), ((-39., 8.8), (-52.2, 8.8))): pan(a, b, ZB, ZT)
    for a, b in (((-53.9, -7.15), (-52.2, -7.15)), ((-52.2, 8.8), (-53.9, 8.8)), ((-39., -7.15), (-39., -8.8)), ((-39., 10.55), (-39., 8.8)), ((12.9, -8.8), (12.9, -7.2)), ((23.9, -7.2), (23.9, -8.8)), ((-39., -8.8), (UO, -8.8)), ((12.4, -8.8), (12.9, -8.8)), ((23.9, -8.8), (24.25, -8.8)), ((51.9, -8.8), (52.05, -8.8)), ((52.05, 10.55), (51.9, 10.55)), ((UO, 10.55), (-39., 10.55))): pan(a, b, ZB, ZH)
    s.face(18.4, -7.2, "s"); X = (-4.2, -1.6, 4.6); s.mur(rect(-5.5, 5.5, ZB, ZT), [s.baie("re_noyau", x, KZ(k) + .95) for k in range(17) for x in X], BET, "beton"); s.fin()
    P = [(-53.9, -7.15), (-39., -7.15), (-39., -8.8), (12.9, -8.8), (12.9, -7.2), (23.9, -7.2), (23.9, -8.8), (52.05, -8.8), (52.05, 10.55), (-39., 10.55), (-39., 8.8), (-53.9, 8.8)]     # sous-face et rive du plancher bas
    s.faces([(*p, ZB) for p in P], [(11, 10, 1, 0)], BET_S, "beton"); s.faces([(-39, -7.2, ZB), (52.05, -7.2, ZB), (52.05, 10.55, ZB), (-39, 10.55, ZB), (-39, -8.8, ZB), (12.9, -8.8, ZB), (12.9, -7.2, ZB), (23.9, -7.2, ZB), (23.9, -8.8, ZB), (52.05, -8.8, ZB)], [(3, 2, 1, 0), (0, 6, 5, 4), (7, 1, 9, 8)], BET_S, "beton")
    s.lame([(*p, ZB) for p in P + P[:1]], [(*p, NIV) for p in P + P[:1]], BET, "beton")
    for a, b, c, d in ((-39., 52.05, 9., 10.55), (-39., 12.9, -8.8, -7.2), (23.9, 52.05, -8.8, -7.2), (-53.9, -52.2, -7.15, 8.8)): s.dalle([(u, v, ZH) for u, v in rect(a, b, c, d)], BET_S, "beton")
    # -- toit-terrasse : acrotère, dalles, école, noyau, cheminées
    A = [(-52.2, -7.2), (52.05, -7.2), (52.05, 9.), (-52.2, 9.)]; I = decale(A, -.4); s.etages([(ZH - .05, A), (ZT, A), (ZT, I), (68.6, I)], BET, "beton"); s.dalle([(*p, 68.68) for p in I], BET_S * 1.1, "beton"); bloc(s, -51.6, 51.4, -5.9, 5.9, 68.6, 69., BET_S * 1.05, acr=0)
    z = 68.95; X = np.linspace(-20., 20., 13)
    for v, w in ((5.05, "n"), (-6.05, "s")):                         # l'école maternelle : petits jours semés dans des murs de béton
        s.face(-12.9, v, w); s.mur(rect(-22.05, 22.05, z, 72.85), [s.baie("re_jour", x, z + (.55, 1.35, 1.9)[int(g.integers(3))], 0, float(g.choice((.8, 1.3, 2.2))), float(g.choice((.7, 1., 1.3)))) for x in X], BET_C, "beton"); s.fin()
    E = rect(-34.95, 9.15, -6.05, 5.05); pan(E[3], E[0], z, 72.85, BET_C); pan(E[1], E[2], z, 72.85, BET_C); IE = decale(E, -.3); s.lame([(*p, 72.85) for p in E + E[:1]], [(*p, 72.9) for p in [*IE, IE[0]]], BET_C, "beton"); s.dalle([(*p, 72.85) for p in IE], BET_S * .9, "beton")
    s.dalle([(u, v, 71.69) for u, v in rect(9., 25., 3., 4.98)], BET_C, "beton"); s.etages([(71.47, rect(9., 25., 3., 4.98)), (71.69, rect(9., 25., 3., 4.98))], BET_C, "beton", (True, False)); [s.boite((u, 4., 69.), (.22, 1.4, 2.5), BET_C, "beton", dessous=False) for u in (10., 14., 18., 22., 24.6)]
    bloc(s, 18.45, 22.17, -.65, 3.1, z, 71.70, acr=.12); s.faces([(25., 3.1, 71.7), (28.2, 3.1, 69.4), (28.2, 4.3, 69.4), (25., 4.3, 71.7)], [(0, 1, 2, 3)], BET_S, "beton"); [s.faces([(25., v, 71.4), (28.2, v, 69.05), (28.2, v, 70.3), (25., v, 72.6)], [(0, 1, 2, 3)], BET_C, "beton") for v in (3.08, 4.32)]
    bloc(s, 16.3, 24.45, -6.05, -.4, z, 81.7, BET, acr=.53, ep=.3); s.face(20.4, -.4, "n"); [s.boite((x, -.05, zz), (1.2, .1, 1.), VIT, "verre", dessous=False) for x in (-2.4, 2.4) for zz in (73.2, 76.6)]; s.fin()
    s.boite((22.3, -4.8, 81.17), (1.5, 1.2, 1.1), BET_S, "beton", dessous=False)
    def coin(u0, u1, v0, v1, za, zb, base=z, col=BET_C): V = [(u, v, zz) for zz in (0, 1) for u, v in rect(u0, u1, v0, v1)]; V = [(u, v, base if not zz else (za if v == v0 else zb)) for u, v, zz in V]; s.faces(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], col, "beton")
    coin(12.5, 15.2, -3.3, -.45, 72., 74.9); coin(15.2, 16.4, -5.3, -1., 71.5, 71.5); coin(-42.5, -39.8, -6.2, -1., 72.45, 69.75); s.boite((-37.5, -.7, 72.6), (5., 1.4, .14), BET_C, "beton"); [s.boite((u, -.7, 69.), (.18, .9, 3.6), BET_C, "beton", dessous=False) for u in (-39.6, -35.6)]; s.boite((-4., 6.8, 68.7), (.15, 3.4, 1.15), BET_C, "beton", dessous=False)
    s.faces([(*p, zz) for zz, L in ((68.9, rect(-45.7, -44., -.6, 1.05)), (73.5, rect(-45.9, -43.8, -.8, 1.25))) for p in L] + [(u, v, 76.7 if u < -45 else 77.) for u, v in rect(-46.5, -43.2, -1.3, 1.74)], [(4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j) for k in range(2) for j in range(4)], BET, "beton"); J = rect(-46.2, -43.5, -1., 1.44); s.dalle([(*p, 76.6) for p in J], NOIR, "peint"); s.lame([(*p, 76.6) for p in J + J[:1]][::-1], [(u, v, 76.7 if u < -45 else 77.) for u, v in (rect(-46.5, -43.2, -1.3, 1.74) + [(-46.5, -1.3)])[::-1]], BET_S, "beton")
    coin(48.5, 50.5, -.6, 1.6, 72.4, 73.1); s.dalle([(u, v, 72.95 if v > 1 else 72.6) for u, v in rect(48.8, 50.2, -.3, 1.3)], NOIR, "peint")
    K = [(-46. + 4. * cos(t), -.4 + 4.6 * sin(t)) for t in np.linspace(0, 2 * pi, 16, endpoint=False)]; K1 = [p for p in K if not (-47.2 < p[0] < -42.6 and -1.8 < p[1] < 2.2)]; s.etages([(68.95, K1), (69.75, K1), (69.75, decale(K1, -.25)), (69.2, decale(K1, -.25))], BET_C, "beton")      # muret de l'aire de jeux
    # -- dessous : voile aveugle du sud-ouest, gaine de l'est, pilotis, hall, escalier et auvent
    s.boite((-45.6, 8.62, 16.6), (13.2, .36, ZB - 16.6), BET, "beton", dessous=False); s.etages([(16.6, rect(18.75, 21.94, -8.8, -6.8)), (74.13, rect(18.75, 21.94, -8.8, -6.8))], BET, "beton", (False, True))
    for r, v in enumerate((-3.6, 5.2)):                              # deux files décalées d'une travée
        for i in range(-3, 23, 2):
            u = UO + LT * (i + r)
            if -53 < u < 51 and not 8.6 < u < 26.: z0 = s.sol(u, v) - .5; s.copie("re_pile", (u, v, z0), 0, (1, 1, ZB - z0))
    H = rect(9.4, 25.4, -4.6, 7.6); z0 = 16.6; s.etages([(z0, decale(H, -.25)), (ZB, decale(H, -.25))], VIT * .8, "verre")
    for a, b in zip(H, H[1:] + H[:1]):
        L = math.dist(a, b); s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); n = round(L / 1.9)
        for k in range(n + 1): s.boite((-L / 2 + L * k / n, .1, z0), (.18 if k % 3 else .5, .22, ZB - z0), BET, "beton", dessous=False)
        s.boite((0, .1, 19.9), (L, .24, .3), BET, "beton"); s.fin()
    s.boite((11.75, 9.75, 19.85), (5.1, 4.3, .25), BET_C, "beton"); s.boite((11.75, 11.05, 20.1), (5.1, 1.7, .4), BET_C, "beton", dessous=False); s.boite((11.75, 11.6, 16.6), (1.6, .3, 3.3), BET, "beton", dessous=False)
    u0, u1 = 47.9, 50.2; F = [(10.55, 24.1), (12.2, 24.1), (15.3, 20.), (18.3, 20.), (20.3, 18.35), (21.3, 17.4)]     # profil de l'escalier extérieur
    for (a, za), (b, zb) in zip(F, F[1:]): s.faces([(u, v, zz) for u in (u0, u1) for v, zz in ((a, za), (b, zb), (b, zb - .3), (a, za - .3))], [(0, 1, 5, 4), (3, 7, 6, 2)], BET_S, "beton"); [s.faces([(u, a, za - .3), (u, b, zb - .3), (u, b, zb + 1.), (u, a, za + 1.)], [(0, 1, 2, 3)], BET_C, "beton") for u in (u0, u0 + .14, u1 - .14, u1)]; [s.faces([(u, a, za + 1.), (u, b, zb + 1.), (u + .14, b, zb + 1.), (u + .14, a, za + 1.)], [(0, 1, 2, 3)], BET_C, "beton") for u in (u0, u1 - .14)]
    for v, zz in ((12.1, 23.8), (15.5, 19.7), (18.1, 19.7)): s.boite((49.05, v, 16.6), (1.5, .3, zz - 16.6), BET, "beton", dessous=False)
    return s


# ---- la mairie : repère nord-sud ; x vers l'est, y vers le nord
SOL_MA = G.sol((-46, -40, -34, -28, -22, -16, -10, -4, 2, 8, 14, 20, 26, 32, 38, 44, 50), (-62, -50, -38, -26, -14, -2, 10, 16, 22, 28, 34, 40, 46, 52, 58), ((15., 15.2, 15.8, 16., 16.1, 16.3, 16.4, 16.3, 16.1, 16.2, 16.6, 16.8, 16.8, 16.8, 17., 16.3, 15.6), (14.9, 15., 15.1, 15.4, 15.6, 15.8, 15.9, 16., 16.1, 15.1, 16.7, 16.8, 16.9, 16.7, 15.9, 15.1, 15.2), (14.7, 14.8, 15., 15.3, 15.5, 15.6, 15.5, 15.5, 16.1, 16.1, 16.1, 15.7, 15.5, 15., 14.5, 14.8, 16.1), (14.6, 14.7, 15.1, 15.1, 15.2, 15., 15., 15.2, 15.2, 15.1, 15., 14.7, 14.4, 14.1, 14.3, 14.8, 16.1), (14., 13.9, 15.1, 14.8, 14.8, 14.6, 14.7, 14.7, 14.6, 14.4, 14.2, 14., 13.8, 13.8, 14.3, 14.5, 15.4), (14.6, 14.6, 14.6, 14.5, 14.3, 13.9, 14.2, 14., 13.9, 13.7, 13.5, 13.3, 13.3, 13.6, 13.8, 14.1, 14.6), (14.9, 13.4, 14.9, 14., 13.7, 13.5, 13.6, 13.5, 13.3, 13.2, 13., 13., 13.4, 14., 14., 14.1, 14.6), (12.3, 12.4, 12.3, 13.1, 13.2, 13.2, 12.9, 12.8, 12.8, 13., 12.9, 13., 13.6, 14.2, 14.1, 14.1, 14.5), (11.9, 12., 12.2, 12.4, 12.6, 12.7, 12.6, 12.7, 12.7, 12.7, 12.7, 13.1, 13.6, 14.2, 13.9, 14.2, 14.5), (11.6, 11.7, 12.1, 11.4, 9.3, 9.5, 9.8, 10.6, 11.3, 12., 12.5, 12.8, 13., 13.1, 13.4, 13.9, 14.4), (11.3, 11.5, 12., 12.2, 12.5, 12.2, 12.3, 12.2, 12.1, 12., 12.3, 12.7, 12.9, 13.1, 13.3, 13.5, 13.7), (11., 11.7, 11.9, 12.2, 12., 12.2, 12.4, 12.2, 12., 11.9, 12.1, 12.3, 13.1, 13.3, 13.4, 13.4, 13.7), (10.8, 11.7, 10.1, 10.1, 11.7, 11.8, 11.8, 11.6, 11.5, 11.7, 12., 11.8, 12.8, 13.1, 13.3, 13.5, 13.6), (10.5, 7.7, 7.7, 7.7, 8.5, 11.6, 11.6, 10.3, 11.3, 11.7, 11.7, 11.4, 12., 12.1, 12.3, 13.1, 12.8), (10.3, 8.2, 8., 8.1, 8.2, 11., 11.1, 11.1, 11.2, 11.6, 11.3, 11., 11.2, 11.5, 11.9, 12.2, 12.5)))
FEN.update(ma_carre=dict(a=.55, h=1.45, p=.3, ch=0, b=2, tr=(), cadre=NOIR * 2, vit=VIT, app=0, cc=BLANC), ma_bande=dict(a=1.1, h=1.3, p=.45, ch=0, b=2, tr=(), cadre=NOIR * 2, vit=VIT, app=0, cc=BLANC), ma_haute=dict(a=.6, h=2.3, p=.3, ch=0, b=2, tr=(.7,), cadre=NOIR * 2, vit=VIT, app=0, cc=BLANC))
MUR_O = ((52., -4.45), (49., -5.45), (46., -6.55), (43., -7.6), (40., -8.6), (37., -9.35), (34., -10.), (31., -10.55), (28., -10.95), (25., -11.15), (22., -11.28), (19., -11.25), (16., -11.), (13., -10.55), (10., -9.95), (7., -9.15), (4., -8.15), (1., -6.95), (-2., -5.6), (-5., -4.05), (-8., -2.38), (-11., -.55), (-14., 1.55), (-17., 3.8), (-20., 6.2), (-23., 8.75), (-26., 11.3), (-29., 13.9), (-32., 16.5), (-35., 19.1), (-38., 21.55), (-41., 24.15), (-44., 26.8), (-47., 29.4), (-50., 32.05), (-53., 34.75), (-56., 37.5), (-57., 38.4))     # crête du mur-écran : y, x de la face ouest


def quatre_pans(s, L0, L1, w0, w1, zb, zf, r0, r1, col=ARD, dz=0., noue=.35):    # comble le long de x, faîte y = 0 : rives de L0 à L1 et de −w0 à w1, faîte de r0 à r1 (croupes si r ≠ L)
    a, b = zf + dz * r0, zf + dz * r1; F = [(L0, -w0, zb), (L1, -w0, zb), (L1, w1, zb), (L0, w1, zb), (r0, 0, a), (r1, 0, b)]; s.pan([F[0], F[1], F[5], F[4]], col); s.pan([F[2], F[3], F[4], F[5]], col)
    s.pan([F[3], F[0], F[4]], col); s.pan([F[1], F[2], F[5]], col); s.poutre((r0, 0, a + .02), (r1, 0, b + .02), .22, ZINC, "zinc")


def mairie():
    s = Bat("mairie_reze", 354217 - 354500, 6686705 - 6688350, 0., SOL_MA); W = [(x, y) for y, x in MUR_O]; zt = lambda y: 24.24 + .1172 * y if y > -45 else max(17.6, 18.97 + .112 * (y + 45)); xe = lambda y: 21.72 - .4045 * y; ZT = 19.75
    I = [tuple(p) for p in C.cote([(*p, 0) for p in W], -.88)[:, :2]]                                       # face intérieure
    # -- le mur-écran blanc, sa crête qui descend vers le sud ; une bande de jours, appui à 17,3 m
    for k, (a, b) in enumerate(zip(W, W[1:])):
        L = math.dist(a, b) / 2; za, zb = zt(a[1]), zt(b[1]); p = min(s.sol(*a), s.sol(*b)) - .5; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0]))
        J = [s.baie("ma_bande", 0, 17.28, 0, min(1., (L - .25) / 1.1), min(1., (min(za, zb) - 17.75) / 1.3))] if -44 < b[1] and a[1] < 50 else []; s.mur([(-L, p), (L, p), (L, zb), (-L, za)], J, BLANC, "peint")
        if -36 < b[1] and a[1] < 50 and k % 5 == 2: s.boite((0, -.03, p), (1.2, .1, max(.1, 15.9 - p) if p < 14 else 1.8), NOIR * 2, "peint", dessous=False)
        s.fin()
    Z = [(*p, zt(p[1])) for p in W]; ZI = [(*q, zt(p[1])) for p, q in zip(W, I)]; s.lame(ZI, Z, BLANC, "peint"); s.lame([(*q, min(ZT, z - .5) if p[1] > -38 else z - 1.) for p, q, z in ((w, i, zt(w[1])) for w, i in zip(W, I))], ZI, BLANC * .97, "peint")
    s.faces([(*W[0], 11.), (*I[0], 11.), (*I[0], zt(52)), (*W[0], zt(52))], [(0, 1, 2, 3)], BLANC, "peint"); s.faces([(*W[-1], 15.5), (*I[-1], 15.5), (*I[-1], zt(-57)), (*W[-1], zt(-57))], [(3, 2, 1, 0)], BLANC, "peint")
    # -- la terrasse à 19,75 m, le mur droit de la rue à l'est et son large acrotère
    Q = [q for q in I if -56.5 < q[1] < 48.6]; N0, N1 = (-4.3, 48.3), (xe(51.5), 51.5); S1 = (xe(-56.6), -56.6); T_ = [*Q, (S1[0] - 3.6, -56.6), S1, N1, (xe(48.6) - 1.2, 48.6), N0]; s.dalle([(*p, ZT) for p in T_], BET_S * 1.05, "beton"); s.lame([(*p, ZT - 3.) for p in Q if p[1] < -36], [(*p, ZT) for p in Q if p[1] < -36], BET, "beton")
    a, b = np.array(S1), np.array(N1); L = math.dist(a, b) / 2; s.dans((*((a + b) / 2), 0), math.atan2(b[1] - a[1], b[0] - a[0])); sol = lambda x: s.sol(*((a + b) / 2 + (b - a) / (2 * L) * x)); X = np.linspace(-L, L, 13)
    J = [s.baie("ma_bande", x, z) for x in np.arange(-L + 5, L - 4, 2.9) for z in (16.9,)] + [s.baie("ma_haute", x, sol(x) + .55, 0, 1., min(1., (16.3 - sol(x) - .55) / 2.3)) for x in np.arange(-6., L - 6, 2.9)]; s.mur([(x, sol(x) - .5) for x in X] + [(L, 20.75), (-L, 20.75)], J, BLANC * .93, "peint")
    s.faces([(-L, 0, 20.75), (L, 0, 20.75), (L, 1.3, 20.72), (-L, 1.3, 20.72), (L, 1.3, ZT), (-L, 1.3, ZT)], [(0, 1, 2, 3), (3, 2, 4, 5)], BET_C, "beton"); s.fin()
    s.lame([(*p, 11. if p[1] > 0 else 15.) for p in (N1, (xe(48.6) - 1.2, 48.6), N0, Q[0])], [(*p, 20.75 if p == N1 else ZT) for p in (N1, (xe(48.6) - 1.2, 48.6), N0, Q[0])], BLANC * .9, "peint"); s.lame([(*p, 15.) for p in (Q[-1], (S1[0] - 3.6, -56.6), S1)], [(*p, ZT if p != S1 else 20.75) for p in (Q[-1], (S1[0] - 3.6, -56.6), S1)], BLANC * .9, "peint")
    # -- sur la terrasse : dôme de cuivre, deux combles d'ardoise, cylindre, édicules
    s.dans((5.9, 5.2, 0)); R = 9.05; n = 40; s.tour([(R - .25, ZT), (R - .25, 23.9)], n, BLANC, "peint"); s.tour([(R - .25, 23.9), (R + .15, 23.98), (R + .15, 24.2), (6.4, 24.4)], n, VERT_G, "zinc", rond=False); s.tour([(6.4, 24.4), (5.2, 24.82), (4., 25.22), (2.8, 25.57), (1.6, 25.8), (.5, 25.95), (.5, 26.35), (0, 26.4)], n, VERT_G * .96, "zinc"); s.poutre((0, 0, 26.3), (0, 0, 27.05), .08, NOIR, "peint")
    for k in range(20): t = 2 * pi * (k + .5) / 20; s.face((R - .25) * cos(t), (R - .25) * sin(t), t); s.boite((0, -.02, 20.3), (1.5, .06, 2.6), VIT, "verre", dessous=False); s.boite((0, -.06, 21.6), (1.5, .06, .08), BLANC, "peint"); s.fin()
    for k in range(20): t = 2 * pi * k / 20; s.boite((8.3 * cos(t), 8.3 * sin(t), 24.2), (.3, .3, .3), VERT_G * .7, "zinc", dessous=False)
    s.fin()
    def comble(c, az, L0, L1, w0, w1, zb, zf, r0, r1, dz=0., retrait=.35, bas=ZT, col=BLANC, fen=None):
        s.dans((*c, 0), rad(az)); P = rect(L0 + (retrait if r0 != L0 else .12), L1 - (retrait if r1 != L1 else .12), -w0 + retrait, w1 - retrait)
        for a, b in zip(P, P[1:] + P[:1]):
            L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); long = abs(b[0] - a[0]) > 1; pig = not long and (r0 == L0 if a[0] < 0 else r1 == L1); g0 = [(L, zb), (-L, zb)] if not pig else [(L, zb), (0 if abs(w0 - w1) < .1 else (a[1] + b[1]) / 2 * (1 if b[1] > a[1] else -1) * -1, zf - .15), (-L, zb)]
            s.mur([(-L, bas), (L, bas)] + g0, fen(L, s) if fen else (), col, "peint"); s.fin()
        s.faces([(x, y, zb + .02) for x, y in rect(L0, L1, -w0, w1)], [(3, 2, 1, 0)], ZINC * .8, "zinc"); quatre_pans(s, L0, L1, w0, w1, zb, zf, r0, r1, dz=dz); s.fin()
    comble((3.4, 28.75), -68.99, -9.6, 10.9, 4.75, 4.75, 20.12, 23.1, -4.6, 7.); comble((18.2, -15.3), -63.75, -13.5, 9., 5.95, 7.05, 22.72, 25.85, -13.5, 9., dz=-.015, fen=lambda L, s: [s.baie("ma_bande", x, 20.7, 0, .95, 1.) for x in np.arange(-L + 1.8, L - 1.2, 2.7)] if L > 6 else ())
    s.dans((18.2, -15.3, 0), rad(-63.75)); bloc(s, -13.4, -9.1, -1.6, 2.6, 23., 26.45, ZINC, "zinc", acr=.36); s.fin()
    s.dans((-4., 27.65, 0)); s.tour([(2.7, ZT), (2.7, 23.05), (2.5, 23.05), (2.5, 22.8), (0, 22.8)], 24, BLANC, "peint"); s.fin(); bloc(s, -4.2, -.9, 15.3, 18.4, ZT, 21.95, BET_C, acr=.2)
    for a, b in (((-5.5, 13.), (1.5, 13.6)), ((1.5, 13.6), (11., 18.2)), ((11., 18.2), (13.2, 13.2)), ((14., 1.), (19.5, 1.3))): s.poutre((*a, ZT + .9), (*b, ZT + .9), .3, BLANC, "peint", h=1.9)        # murets et cadres vus d'avion
    # -- la barre à croupe, la tour ovale et la dalle basse qui la relie
    bas = iter(((), (16.9,)))                                        # le pignon sud, premier appelé, a l'appentis devant son étage bas
    def fen(L, s): return [s.baie("ma_carre", x, z) for x in np.arange(-L + 1.6, L - 1., 2.45) for z in (13.7, 16.9, 20.1)] if L > 6 else [s.baie("ma_carre", x, z) for z in (*next(bas), 20.1) for x in (-2.4, 0, 2.4)]
    comble((-36.2, 22.5), -84.06, -17., 12.95, 5.55, 5.75, 22.82, 26.28, -12.2, 12.95, bas=11., col=BLANC * .96, fen=fen)
    O = lambda a, b: [(-38. + a * cos(t), 45.7 + b * sin(t)) for t in np.linspace(0, 2 * pi, 28, endpoint=False)]; [s.lame([(*p, z0) for p in P + P[:1]], [(*p, z1) for p in Q + Q[:1]], BLANC, "peint", True) for z0, P, z1, Q in ((7.4, O(2.75, 5.25), 21.7, O(2.75, 5.25)), (21.7, O(2.75, 5.25), 21.75, O(3.2, 5.65)), (21.75, O(3.2, 5.65), 22.4, O(2.45, 4.9)), (22.4, O(2.45, 4.9), 24.55, O(2.45, 4.9)), (22.4, O(1.95, 3.1), 26.7, O(1.95, 3.1)))]; s.dalle([(*p, 22.44) for p in O(2.7, 5.1)], ZINC, "zinc"); s.etages([(24.55, O(2.45, 4.9)), (24.55, O(2.2, 4.65)), (22.5, O(2.2, 4.65))], BLANC, "peint"); s.etages([(26.7, O(1.95, 3.1)), (26.7, O(1.65, 2.8)), (26.28, O(1.65, 2.8))], BLANC, "peint"); s.dalle([(*p, 26.28) for p in O(1.65, 2.8)], ZINC * .8, "zinc")
    for z in (12.4, 15.6, 18.8): [s.boite((-38. + 2.76 * cos(t), 45.7 + 5.26 * sin(t), z), (.12, .8, 1.5), VIT, "verre", rz=math.atan2(sin(t) / 5.25, cos(t) / 2.75), dessous=False) for t in np.linspace(.35, 2 * pi - .35, 9)]
    P = rect(-35.6, -22.4, 41.2, 51.1); s.etages([(7.4, P), (11.74, P)], BET, "beton"); s.dalle([(*p, 11.74) for p in P], BET_C * .9, "beton"); s.boite((-29., 51., 11.7), (13.2, .1, 1.08), BET_C, "beton", dessous=False); s.boite((-19.7, 40.64, 10.9), (24.6, 1.1, 1.34), BET_C, "beton", dessous=False)
    P = rect(-41.6, -36.72, 2.55, 9.75); za = lambda x, y: 24.042 + .161 * x + .01 * y; s.lame([(*p, 14.) for p in P + P[:1]], [(*p, za(*p)) for p in P + P[:1]], BLANC * .96, "peint"); s.pan([(*p, za(*p)) for p in P], ZINC, "zinc")      # appentis au pignon sud de la barre, connu par le LiDAR seul
    # -- le voile courbe et incliné au pied de la barre
    K = [(39., -29.3), (37., -27.7), (34., -26.4), (31., -25.5), (28., -24.9), (25., -24.65), (22., -24.75), (19., -25.4), (16., -26.4), (13.6, -28.2)]; h = lambda x, y: 13.75 + (x + 28) * 1.07 + (y - 27) * .042; A = [(-29.35 - .04 * (y - 27), y, 12.3) for y, _ in K]; O_ = [(x, y, h(x, y)) for y, x in K]; s.lame(O_, A, ZINC, "zinc"); s.lame(O_, [(x, y, min(s.sol(x, y), 12.6) - .5) for x, y, _ in O_], BET_C, "beton")
    return s


# ---- Saint-Pierre : origine dans l'axe de la nef, u du clocher (nord) vers le chœur (sud), v vers l'ouest... (à gauche)
SOL_P = G.sol((-30, -27, -24, -20, -14, -8, -2, 4, 10, 16, 22, 27, 30), (-15, -11, -8, -4, 1, 6, 9, 12, 15), ((9.1, 9., 9.1, 9.3, 9.6, 10., 10.3, 10.7, 11., 11.4, 11.8, 12.2, 12.4), (9.1, 9.1, 9.8, 10.3, 10.8, 11., 11.2, 11.2, 11.7, 11.7, 12., 12.2, 12.3), (9., 9.5, 9.9, 10.2, 10.8, 11.1, 11.3, 11.8, 11.7, 11.7, 12.1, 12.3, 12.4), (9.1, 9.6, 10.1, 10.3, 10.9, 11.1, 11.3, 11.7, 11.7, 11.7, 12.1, 12.4, 12.4), (9.1, 9.7, 10.1, 10.4, 11.2, 11.1, 11.3, 11.4, 11.7, 11.6, 12., 12.3, 12.3), (9.3, 9.7, 9.9, 10.3, 11.4, 11.1, 11.3, 11.2, 11.6, 11.6, 12.1, 12.2, 12.3), (9.3, 9.6, 9.9, 10.2, 11.4, 11.2, 11.4, 11., 11.4, 11.5, 11.8, 12.1, 12.3), (9.4, 9.5, 9.8, 10., 10.5, 11.1, 11., 10.9, 11.3, 11.4, 11.7, 12., 12.2), (9.4, 9.5, 9.6, 9.8, 10., 10.3, 10.6, 10.8, 11.1, 11.4, 11.7, 12., 12.2)))
G.BAIES.update(rp_haute=(.62, 2.6, 3.55, .22, .35, 2, "oeil", 0), rp_basse=(.62, 2.5, 3.5, .22, .35, 2, "oeil", 1), rp_grande=(1.5, 5.4, 7.7, .32, .5, 3, "oeil", 1), rp_beffroi=(.82, 3.1, 4.4, .28, .5, 2, "abat", 1), rp_petite=(.42, 2.4, 3., .18, .3, 1, "", 1), rs_beffroi=(.55, 5.6, 7., .26, .5, 1, "abat", 0), rs_jumelle=(.5, 3., 3.95, .2, .35, 1, "", 1))
for k in G.BAIES: MODELES[k] = G.fenetre; OPAQUES[k] = 1


def rosace(s, z, r, n=8, y=.45):                                     # rose : ébrasement, vitrail, oculus et pétales ; rend le contour à percer
    c = poly(0, z, r, 20); K = c + c[:1]; Q = poly(0, z, r * 1.16, 20); s.ruban((Q + Q[:1])[::-1], 0, K[::-1], y, T, "orne"); s.mur(c, (), G.VERRE, "vitrail", y); s.nervure(poly(0, z, r * .3, 8), .12, y - .02, .14, ferme=True); s.nervure(poly(0, z, r * 1.26, 20), .2, 0, .14, ferme=True, plat=True); [s.nervure([(r * .3 * cos(t), z + r * .3 * sin(t)), (r * cos(t), z + r * sin(t))], .1, y - .02, .12, plat=True) for t in (np.arange(n) + .5) * 2 * pi / n]; return Q


def croix_fer(s, u, v, z0, z1): s.poutre((u, v, z0), (u, v, z1), .1, NOIR, "peint"); h = z0 + (z1 - z0) * .7; s.poutre((u, v - .45, h), (u, v + .45, h), .09, NOIR, "peint")


def pierre():
    s = Bat("saint_pierre_reze", 354153.954 - 354500, 6686750.908 - 6688350, 275.48, SOL_P); zg, zf, wn, wa = 26.47, 31.38, 4.05, 8.3; ct = -23.6
    for e in (1, -1):                                                # -- les deux flancs : nef, bas-côté, arcs-boutants
        s.miroir(0) if e < 0 else s.dans()
        U = (-20.8, -15.1, -11., -6.9, -2.8, 1.6, 5.3); s.face(0, wn - .3, "n"); s.mur([(-5.3, 18.), (20.6, 18.), (20.6, zg), (-5.3, zg)], [s.baie("rp_haute", -(a + b) / 2, 21.9) for a, b in zip(U[:5], U[1:])], T, "tuffeau"); s.bandeau(-5.3, 20.6, zg - .05, .22, .4); s.fin()
        s.face(0, wa - .25, "n"); s.mur([(-x, s.sol(x, wa) - .5) for x in (5.3, -2., -12., -20.7)] + [(20.7, 18.25), (-5.3, 18.25)], [s.baie("rp_basse", -(a + b) / 2, 13.) for a, b in zip(U[:5], U[1:])], MOEL * 1.15, "moellon"); s.bandeau(-5.3, 20.7, 18.2, .2, .35); s.fin()
        s.pan([(5.3, wa, 18.2), (-20.9, wa, 18.2), (-20.9, wn - .3, 20.8), (5.3, wn - .3, 20.8)], ARD); s.pan([(5.3, wn + .05, zg - .02), (-20.9, wn + .05, zg - .02), (-20.9, 0, zf), (5.3, 0, zf)], ARD)
        s.face(-20.9, 0, "o"); x = [-wa + .25, -3.3]; s.mur([(x[0], 9.5), (x[1], 9.7), (x[1], 21.6), (x[0], 18.7)], [s.baie("rp_petite", -6., 13.3)], T, "tuffeau"); s.bandeau(x[0], x[1], 12.9, .1, .22); s.fin()
        for u in U[1:6]: s.dans((u, 0, 0), pi / 2); s.arcboutant(wn - .3, 25.55, wa + .3, 23.7, ep=.55, h0=1.4, h1=1.5, fl=.1); s.fin(); G.massif(s, [(10., None), (15.5, rect(u - .38, u + .38, wa - .4, wa + 1.)), (23.55, rect(u - .32, u + .32, wa - .5, wa + .75))], (15.6,), T)
        G.massif(s, [(9., None), (18.9, rect(-21.4, -20.5, wa - .8, wa + .2)), (20.2, rect(-21.3, -20.6, wa - .7, wa + .1))], (18.9,), T)
        for uc, uo in ((1.6, 5.8), (17.1, 12.9)): s.dans((uo, wa - .1, 0), pi if uc < uo else 0); s.arcboutant(0, 24.7, abs(uo - uc), 24.35, ep=.5, h0=1.2, h1=1.2); s.fin()      # arcs du chevet et de la croisée, le long des bas-côtés
        s.dans((17.1, 0, 0), pi / 2); s.arcboutant(wn - .3, 25.55, wa + .1, 24.2, ep=.55, h0=1.4, h1=1.5, fl=.1); s.fin(); G.massif(s, [(10., None), (15.5, rect(16.72, 17.48, wa - .4, wa + .9)), (24.1, rect(16.78, 17.42, wa - .5, wa + .6))], (15.6,), T)
        # -- bras du transept : pignon percé d'une grande baie, contreforts d'angle
        ub, wb, vb = 9.3, 4.15, 11.95; zr = 31.38; ze = 26.4; s.face(ub, vb, "n"); s.mur([(-wb + .2, 10.5), (wb - .2, 10.5), (wb - .2, ze), (0, zr - .1), (-wb + .2, ze)], [s.baie("rp_grande", 0, 15.)], T, "tuffeau"); s.bandeau(-wb, wb, 14.6, .14, .3); s.nervure([(-wb, ze - .1), (0, zr + .05), (wb, ze - .1)], .34, 0, .16); s.fin()
        for w, u in (("o", ub - wb + .2), ("e", ub + wb - .2)): s.face(u, 0, w); q = sorted((vb * (-1 if w == "o" else 1), wa * (-1 if w == "o" else 1) * .9)); s.mur(rect(q[0], q[1], 10.5, ze), (), MOEL * 1.1, "moellon"); s.bandeau(q[0], q[1], ze, .2, .4); s.fin()
        for a in (1, -1): s.pan([(ub - a * (wb + .05), vb + .05, ze - .05), (ub - a * (wb + .05), 3., ze - .05), (ub, 3., zr), (ub, vb + .05, zr)][::a], ARD); s.dans((ub + a * (wb - .1), vb - .1, 0), rad(45 if a > 0 else 135)); G.massif(s, [(10., None), (16., rect(-.4, 1.25, -.42, .42)), (24.2, rect(-.4, .85, -.36, .36))], (16.1,), T); s.fin()
        s.poutre((ub, 3., zr + .02), (ub, vb, zr + .02), .18, ZINC, "zinc")
        # -- chœur et sacristie
        P = [(17., wn - .2), (23.7, wn - .2), (26.2, 1.75)]; zc = 26.45
        for k, (a, b) in enumerate(zip(P[::-1], P[::-1][1:])): L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); s.mur(rect(-L, L, 11.3, zc), [s.baie("rp_haute", 0, 18.6 if not k else 21.4, 0, 1.1, 1.25 if not k else 1.)], T, "tuffeau"); s.bandeau(-L, L, zc, .2, .4); s.fin()
        o = (22.1, 0, 31.4); s.pan([(23.7, wn + .05, zc - .05), (15., wn + .05, zc - .05), (15., 0, 31.4), o], ARD); s.pan([(26.35, 1.85, zc - .05), (23.7, wn + .05, zc - .05), o], ARD); G.massif(s, [(11., None), (19., rect(23.35, 24.15, wn - .3, wn + .9)), (24., rect(23.4, 24.1, wn - .3, wn + .5))], (19.1,), T)
        w2 = 8.3 if e > 0 else 11.15; ua = 17.1 if e > 0 else 13.8; zs = 18.35; zh = 20.35; X = [(ua, w2), (25.8, w2), (25.8, wn - .3)]
        for a, b in zip(X[::-1], X[::-1][1:]): L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); s.mur(rect(-L, L, 11.2, zs), [s.baie("rp_petite", x, 13.6) for x in ((-L * .5, L * .5) if L > 3 else (0,))], MOEL * 1.15, "moellon"); s.bandeau(-L, L, zs, .16, .3); s.fin()
        r0 = wn - .3 if e > 0 else 7.05; zh += 0 if e > 0 else .4; zn = 19.3; h = (25.95 - (w2 - r0) * .75, r0, zh); s.pan([(25.95, w2 + .15, zs - .02), (ua, w2 + .15, zs - .02), (ua, r0, zh), h], ARD); s.pan([(25.95, wn - .3, zs - .02), (25.95, w2 + .15, zs - .02), h], ARD); s.faces([(ua, wn - .3, 11.), (ua, w2, 11.), (ua, w2, zs), (ua, r0, zh), (ua, wn - .3, zh if e > 0 else zn)], [(4, 3, 2, 1, 0)], MOEL * 1.15, "moellon")
        if e < 0: s.pan([(ua, wn - .3, zn), (25.95, wn - .3, zs - .02), h, (ua, r0, zh)], ARD)
        s.fin()
    s.pan([(26.35, -1.85, 26.4), (26.35, 1.85, 26.4), (22.1, 0, 31.4)], ARD); s.face(26.2, 0, "e"); s.mur(rect(-1.75, 1.75, 11.5, 26.45), [s.baie("rp_haute", 0, 18.6, 0, 1.1, 1.25)], T, "tuffeau"); s.bandeau(-1.75, 1.75, 26.45, .2, .4); s.fin()
    s.poutre((-20.9, 0, zf + .02), (5., 0, zf + .02), .18, ZINC, "zinc"); s.poutre((14., 0, 31.42), (22.1, 0, 31.42), .18, ZINC, "zinc")
    # -- la croisée : pyramide d'ardoise sur plan octogonal, pinacles aux huit angles
    O = [(9.3 + a, b) for a, b in ((7.7, -3.65), (7.7, 3.65), (3.7, 8.05), (-3.7, 8.05), (-7.7, 3.65), (-7.7, -3.65), (-3.7, -8.05), (3.7, -8.05))]; so = (9.2, 0, 37.75); s.etages([(17.5, O), (28.75, O)], T, "tuffeau"); s.larmier(O, 28.8, .15, .35)
    for a, b in zip(O, O[1:] + O[:1]): s.pan([(*a, 28.75), (*b, 28.75), so], ARD)
    for p in O: q = np.array(p) - (9.3, 0); s.dans((*p, 0), math.atan2(q[1], q[0])); G.massif(s, [(17., None), (24., rect(-.4, .85, -.36, .36)), (29.2, rect(-.4, .45, -.32, .32))], (24.1,), T); s.pinacle(.05, 0, 29.1, 2.9, .85); s.fin()
    s.poutre((9.2, 0, 37.6), (9.2, 0, 38.6), .1, NOIR, "peint")
    # -- le clocher-porche : portail sous gâble, rose, beffroi, clochetons, flèche de pierre
    P1, P2 = rect(ct - 2.75, -20.2, -3.35, 3.35), rect(ct - 2.6, ct + 2.6, -2.62, 2.62); s.face(ct - 2.75, 0, "o"); K = G.portail(s, 1.2, 14.3, 16.5, 10.2, 15.3, 1.1, .75, 3, ROUGE, vitre=False, figures=False, statues=False); G.mur_porte(s, -3.35, 3.35, 9.3, 28.3, K, trous=[rosace(s, 24.5, 1.55)]); G.gable(s, 2.35, 15.6, 20.6, -.02, .28, T, 1., False, 5, sous=arc(1.2, 14.3, 16.5, .95, 5)); s.bandeau(-3.35, 3.35, 21.3, .16, .35)
    s.fin()
    for w, v in (("s", -3.35), ("n", 3.35)): s.face(ct + .3, v, w); s.mur(rect(-3.1, 3.2, 9.6, 28.3), [s.baie("rp_petite", 0, 21.5)], T, "tuffeau"); s.bandeau(-3.1, 3.2, 21.3, .14, .3); s.fin()
    s.face(-20.85, 0, "o"); s.mur([(-wn, 18.), (wn, 18.), (wn, zg), (0, zf - .08), (-wn, zg)], (), T, "tuffeau"); s.fin(); [s.boite((ct - 2.55 - .34 * i, 0, 9.), (1.6, 2.5 + .5 * i, 1.2 - .28 * i), G.GRANIT, "orne", dessous=False) for i in range(3)]
    s.larmier(P1, 28.4, .3, .5, fin=True); s.etages([(28.35, P1), (30.6, P2)], T_SALE, "tuffeau")
    for w, u, v in (("o", ct - 2.6, 0), ("e", ct + 2.6, 0), ("s", ct, -2.62), ("n", ct, 2.62)): s.face(u, v, w); s.mur(rect(-2.6, 2.6, 28.4, 38.9), [s.baie("rp_beffroi", 0, 32.4)], T, "tuffeau"); s.bandeau(-2.6, 2.6, 31.9, .14, .3); s.nervure(arc(.82, 35.5, 36.8, .62, 5), .2, 0, .16); [s.boite((x, -.08, 38.35), (.24, .32, .4), T_SALE, "orne", dessous=False) for x in np.linspace(-2., 2., 7)]; s.fin()
    for x in (-1, 1):
        for y in (-1, 1):
            c = lambda a, d: (lambda q: rect(q[0], q[1], q[2], q[3]))((*sorted((ct + x * (2.6 - a), ct + x * (2.6 + d))), *sorted((y * (2.62 - a), y * (2.62 + d))))); G.massif(s, [(9.3 if x < 0 else 18., None), (21.2, decale(c(.6, 1.35), 0) if x < 0 else c(.5, .7)), (29.6, c(.6, .78) if x < 0 else c(.5, .6)), (38.6, c(.55, .32))], (21.3, 28.4), T)
            q = (ct + x * 2.2, y * 2.2); s.etages([(39.2, poly(*q, .72, 8, pi / 8)), (42., poly(*q, .72, 8, pi / 8))], T, "orne"); s.larmier(poly(*q, .72, 8, pi / 8), 42.1, .14, .25); G.fleche_octogone(s, *q, 42.1, 45.6, .74, T, "orne", 3, k=.6)
    s.larmier(P2, 39.2, .42, .6, fin=True); s.faces([(*p, 39.25) for p in decale(P2, .4)], [(0, 1, 2, 3)], T_GRIS, "orne"); O2 = poly(ct + .05, 0, 2.3, 8, pi / 8); s.etages([(39.2, O2), (42.1, O2)], T, "tuffeau")
    for k in range(0, 8, 2): t = k * pi / 4; s.face(ct + .05 + 2.13 * cos(t), 2.13 * sin(t), t); s.mur(contour(.42, 39.5, 41., 41.7, 0, 3), (), NOIR, "orne", -.02); s.nervure(contour(.42, 39.5, 41., 41.7, .08, 3), .16, 0, .12); s.nervure([(-.8, 41.5), (0, 43.4), (.8, 41.5)], .2, 0, .16); s.fin()
    s.larmier(O2, 42.2, .15, .3); G.fleche_octogone(s, ct + .05, 0, 42.15, 54.3, 2.3, T, "tuffeau", 8, k=.7); croix_fer(s, ct + .05, 0, 54., 57.3); return s


# ---- Saint-Paul : origine dans l'axe de la nef, u de la façade (est) vers l'abside (ouest), v vers la gauche (sud)
SOL_S = G.sol((-10, -7, -4, 0, 6, 12, 20, 28, 36, 42, 48), (-10, -6, -3, 0, 3, 6, 9, 12), ((24.1, 24.1, 24.2, 24.3, 24.4, 24.6, 24.7, 24.8, 24.8, 24.6, 24.6), (24.1, 24.2, 24.4, 24.4, 24.6, 24.8, 24.9, 24.9, 24.9, 24.9, 25.1), (24.1, 24.3, 24.7, 24.4, 24.6, 24.8, 25., 25., 25., 25., 25.4), (24.2, 24.7, 24.8, 24.5, 24.7, 24.9, 25., 25.1, 25.1, 25.2, 25.5), (24.3, 24.4, 24.7, 24.6, 24.8, 25., 25.1, 25.1, 25.2, 25.4, 25.5), (24.3, 24.4, 24.5, 24.6, 24.8, 25.1, 25.1, 25.2, 25.3, 25.5, 25.5), (24.4, 24.4, 24.5, 24.5, 24.7, 24.9, 25., 25.2, 25.4, 25.5, 25.5), (24.5, 24.5, 24.6, 24.6, 24.7, 24.9, 25., 25.2, 25.4, 25.5, 25.5)))


@modele(True)
def rs_lancette(_):                                                  # baie de l'enduit : harpes de pierre blanche, vitrail à barlotières ; 2 a = 1,3 m, 5,6 m de haut
    s = Bat("rs_lancette"); a, sp, t = .65, 4.2, 5.6; K = contour(a, 0, sp, t, 0, 5); s.ruban(K, 0, K, .32, HARPE * .95, "orne"); s.mur(K, (), G.VERRE, "vitrail", .32); s.faces([(-a, 0, 0), (a, 0, 0), (a, .32, .12), (-a, .32, .12)], [(0, 1, 2, 3)], HARPE, "orne")
    n = 11
    for e in (1, -1):
        for k in range(n): l = .42 if k % 2 else .24; z0, z1 = sp * k / n, sp * (k + 1) / n; s.boite((e * (a + l / 2), -.02, z0), (l, .05, z1 - z0), HARPE, "orne", dessous=False)
    A = arc(a, sp, t, 0, 5); O = [arc(a, sp, t, .22, 5), arc(a, sp, t, .40, 5)]
    for k in range(10): q = O[k % 2]; s.faces([(A[k][0], -.045, A[k][1]), (q[k][0], -.045, q[k][1]), (q[k + 1][0], -.045, q[k + 1][1]), (A[k + 1][0], -.045, A[k + 1][1])], [(0, 1, 2, 3)], HARPE, "orne")
    s.boite((0, -.06, -.2), (2 * a + .6, .16, .2), HARPE, "orne"); return s


def trou_s(x, z, sx=1., sz=1.): return [(x + p * sx, z + q * sz) for p, q in contour(.65, 0, 4.2, 5.6, 0, 5)]


def paul():
    s = Bat("saint_paul_reze", 355868.029 - 354500, 6685965.242 - 6688350, 186.4, SOL_S); wn, zg, zf, ua = 6.95, 35.5, 42.27, 37.9; T = G.T * np.array([.82, .82, .80])
    lanc = lambda x, z, sx=1., sz=1.: (s.copie("rs_lancette", (x, 0, z), 0, (sx, 1, sz)), trou_s(x, z, sx, sz))[1]
    TR = [(x - 10.6, z) for x, z in contour(.42, 30., 30.3, 31.2, 0, 4)]
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans()
        # -- nef unique : soubassement de moellon, enduit, corniche, toit
        s.face(0, wn - .1, "n"); s.mur(rect(-ua, -3.7, 24., 25.9), (), MOEL * .8, "moellon", -.08); s.faces([(-ua, -.08, 25.9), (-3.7, -.08, 25.9), (-3.7, 0, 26.), (-ua, 0, 26.)], [(0, 1, 2, 3)], MOEL * .8, "moellon"); s.mur(rect(-ua, -3.7, 25.9, zg - .1), [lanc(-18.4, 27.1, .85, .8), lanc(-24.3, 27.1, .95, .86), TR], ENDUIT, "peint"); s.mur(TR, (), NOIR, "orne", .2); s.nervure([(x - 10.6, z) for x, z in contour(.42, 30., 30.3, 31.2, .16, 4)], .3, 0, .05, HARPE, ferme=True, plat=True); s.fin()
        s.pan([(ua, wn + .12, zg), (3.7, wn + .12, zg), (3.7, 0, zf), (ua, 0, zf)], ARD)
        s.face(-4., 3.85, "n"); s.mur(rect(-2.1, 2.2, 23.9, 37.2), (), T, "tuffeau"); s.fin()
        # -- massif de façade : moellon et chaînes de pierre, baies jumelles, oculus, contreforts à glacis
        s.face(.9, 7.2, "n"); J = [s.baie("rs_jumelle", x, z, 0, .95, h) for x in (-.62, .62) for z, h in ((27.3, .9), (32.1, .72))]; s.mur([(-2.9, 24.), (2.9, 24.), (2.9, 37.7), (-2.9, 37.7)], J + [poly(0, 36.15, .62, 12)], MOEL, "moellon"); s.mur(poly(0, 36.15, .62, 12), (), NOIR, "orne", .3); s.nervure(poly(0, 36.15, .72, 12), .26, 0, .1, HARPE, ferme=True); s.bandeau(-2.9, 2.9, 31.6, .16, .35); s.bandeau(-2.9, 2.9, 37.8, .35, .5); [s.boite((x, -.15, 37.15), (.3, .3, .3), T_SALE, "orne", dessous=False) for x in np.linspace(-2.5, 2.5, 7)]; s.fin()
        for a, b in ((-2.05, -.95), (2.5, 3.6)): G.massif(s, [(23.8, None), (27., rect(a - .1, b + .1, 6.9, 8.35)), (31.5, rect(a, b, 6.9, 8.2)), (35.6, rect(a + .05, b - .05, 6.9, 7.95))], (27.1, 31.6), T_GRIS * 1.05); G.batiere(s, a, b, 6.9, 7.95, 35.6, 36.5, T_SALE)
        G.massif(s, [(23.8, None), (27., rect(-3.3, -1.9, 5.9, 7.15)), (32.4, rect(-3.1, -1.9, 6., 7.05))], (27.1, 31.6), T_GRIS * 1.05)
        s.face(-2., 0, "o"); s.mur([(-7.2, 23.9), (-3.4, 23.9), (-3.4, 41.5), (-7.2, 37.98)], [s.baie("rs_jumelle", -5.1, 28.2, 0, .9, 1.)], T_GRIS * 1.1, "tuffeau"); s.bandeau(-7.2, -3.4, 31.6, .16, .35); s.fin(); s.pan([(3.9, 7.4, 37.85), (-2.1, 7.4, 37.85), (-2.1, 0, 44.75), (3.9, 0, 44.75)], ARD); s.faces([(3.9, 7.2, 35.), (3.9, 0, 42.), (3.9, 0, 44.7), (3.9, 7.2, 37.8)], [(0, 1, 2, 3)], T_GRIS, "tuffeau")
        s.fin()
    # -- abside ronde, deux baies, toit en cône
    n = 18; A = [(ua + wn * sin(t), -wn * cos(t)) for t in np.linspace(0, pi, n + 1)]; f = .985; s.lame([(ua + (x - ua) * 1.0, y, 24.) for x, y in A], [(x, y, 25.9) for x, y in A], MOEL * .8, "moellon", True)
    A = [(ua + (x - ua) * f, y * f) for x, y in A]; s.lame([(*p, 25.9) for p in A], [(*p, zg - .1) for p in A], ENDUIT, "peint", True); A = [(ua + (x - ua) / f, y / f) for x, y in A]
    for t in (rad(44), rad(-44)): s.face(ua + wn * f * cos(t), wn * f * sin(t), t); s.copie("rs_lancette", (0, -.34, 29.3), 0, (.9, 1, .78)); s.fin()
    P = [(4., -wn + .1), (ua, -wn + .1), *[(ua + (x - ua) * .985, y * .985) for x, y in A[1:-1]], (ua, wn - .1), (4., wn - .1)]; C.ceinture(s, P, zg, ((0, -.75), (.12, -.7), (.12, -.4), (.3, -.12), (.3, 0), (.1, .02)), HARPE, ouvert=True); R = [(ua + (wn + .12) * sin(t), -(wn + .12) * cos(t)) for t in np.linspace(0, pi, 25)]; s.faces([(*p, zg) for p in R] + [(ua, 0, zf)], [(j, j + 1, 25) for j in range(24)], ARD, "ardoise", True); s.poutre((3.7, 0, zf + .02), (ua, 0, zf + .02), .2, ZINC, "zinc")
    # -- clocher-porche : portail sous gâble à crochets, triple arcature, beffroi, clochetons, flèche
    ct = -2.1; H = lambda h: rect(ct - h, ct + h, -h, h); s.face(-6.75, 0, "o")
    K = G.portail(s, 1.9, 28.5, 31.4, 24.4, 28.4, 1.0, 1.5, 4, lin((58, 44, 36)), vitre=True, figures=False, statues=False); K = [(x, max(z, 23.9)) for x, z in K]; s.mur([(-3.1, 23.9)] + K[::-1] + [(3.1, 23.9), (3.1, 31.), (0, 35.7), (-3.1, 31.)], (), T, "tuffeau")
    for e in (1, -1):                                                # rampants à crochets, joues du porche
        s.poutre((e * 3.3, .1, 30.8), (0, .1, 35.85), .75, T_SALE * .85, "orne", h=.3, haut=(0, 1, 0)); s.faces([(e * 3.1, 0, 23.9), (e * 3.1, .6, 23.9), (e * 3.1, .6, 31.), (e * 3.1, 0, 31.)], [(0, 1, 2, 3)][::e], T, "tuffeau"); s.faces([(e * 3.1, 0, 31.), (e * 3.1, .6, 31.), (0, .6, 35.7), (0, 0, 35.7)], [(0, 1, 2, 3)], T_SALE, "orne")
        for q in np.linspace(.06, .9, 9): s.boite((e * 3.2 * (1 - q), -.12, 30.95 + 4.9 * q + .12), (.2, .24, .3), T_SALE * .85, "orne", evase=(1.4, 1.4), dessous=False)
    s.copie("fleuron", (0, .05, 35.9), 0, (.9, .9, 1.1)); s.fin(); s.face(-6.2, 0, "o"); s.mur([(-3.4, 30.), (-3.1, 30.5), (0, 35.2), (3.1, 30.5), (3.4, 30.), (3.4, 38.), (-3.4, 38.)], (), T, "tuffeau"); s.bandeau(-3.3, 3.3, 37.3, .16, .35); s.fin()
    for w, u, v, L in (("o", -6.0, 0, 3.4), ("e", 1.8, 0, 3.4), ("s", ct, -3.85, 3.4), ("n", ct, 3.85, 3.4)):
        s.face(u, v, w); s.mur(rect(-L, L, 36. if w in "o" else 37., 46.6), [s.baie("rs_jumelle", x, 38.9 if w == "o" else 41.5, 0, 1., 1.15 if w == "o" else .85) for x in (-1.35, 0, 1.35)], T, "tuffeau"); s.bandeau(-L, L, 46.6, .2, .4)
        if w == "o": s.nervure(arc(2.3, 42.9, 45.6, .1, 6), .24, 0, .2); [s.nervure(poly(x, 44.2, .42, 8), .12, 0, .12, ferme=True, plat=True) for x in (-.7, .7)]
        s.fin()
    for w, u, v in (("o", ct - 3.05, 0), ("e", ct + 3.05, 0), ("s", ct, -3.05), ("n", ct, 3.05)): s.face(u, v, w); s.mur(rect(-3.05, 3.05, 46.4, 57.2), [s.baie("rs_beffroi", x, 48.4) for x in (-.85, .85)], T, "tuffeau"); s.bandeau(-3.05, 3.05, 47.9, .14, .3); [s.nervure([(x + p, z) for p, z in arc(.55, 54., 55.4, .24, 4)], .2, 0, .16) for x in (-.85, .85)]; s.nervure([(-1.9, 55.6), (0, 59.), (1.9, 55.6)], .26, 0, .22); s.mur([(-1.8, 55.6), (1.8, 55.6), (0, 58.9)], (), T, "tuffeau", -.06); s.fin()
    s.etages([(46.5, H(3.9)), (47.6, H(3.05))], T_SALE, "tuffeau"); s.larmier(H(3.05), 57.3, .3, .5, fin=True); s.faces([(*p, 57.35) for p in H(3.3)], [(0, 1, 2, 3)], T_GRIS, "orne")
    for x in (-1, 1):                                                # contreforts d'angle, deux par coin, en retraite jusqu'aux clochetons
        for y in (-1, 1):
            for m in (0, 1):
                def b(d, h, l):                                      # d : saillie depuis l'axe, h : nu du mur, l : largeur
                    p, q = sorted((h - l, h + .05)), sorted((h - .6, d)); p, q = (q, p) if m else (p, q); a, c = sorted((ct + x * p[0], ct + x * p[1])), sorted((y * q[0], y * q[1])); return rect(a[0], a[1], c[0], c[1])
                if x > 0: G.massif(s, [(37., None), (46.4, b(4.15, 3.8, 1.25)), (51.5, b(3.75, 3.2, 1.05)), (56.6, b(3.5, 3.05, .9))], (46.5, 51.6), T)
                else: G.massif(s, [(23.8, None), (27.2, b(4.65, 3.95, 1.45)), (36., b(4.5, 3.95, 1.4)), (46.4, b(4.2, 3.9, 1.3)), (51.5, b(3.8, 3.2, 1.05)), (56.6, b(3.5, 3.05, .9))], (27.3, 36.1, 46.5, 51.6), T)
                p = (ct + x * (3.25 if m else 2.5), y * (2.5 if m else 3.25)); s.pinacle(*p, 56.6, 3.4, .75)
            q = (ct + x * 2.35, y * 2.35); s.etages([(57.3, poly(*q, .62, 8, pi / 8)), (60.2, poly(*q, .62, 8, pi / 8))], T, "orne"); s.larmier(poly(*q, .62, 8, pi / 8), 60.3, .14, .25); G.fleche_octogone(s, *q, 60.3, 64.2, .66, T, "orne", 3, k=.6)
    O = poly(ct, 0, 2.3, 8, pi / 8); s.etages([(57.3, O), (60.4, O)], T, "tuffeau"); s.larmier(O, 60.5, .14, .3)
    for k in range(8): t = k * pi / 4; s.face(ct + 2.13 * cos(t), 2.13 * sin(t), t); s.mur(contour(.38, 57.8, 59.3, 60., 0, 3), (), NOIR, "orne", -.02); s.nervure(contour(.38, 57.8, 59.3, 60., .08, 3), .14, 0, .12); s.nervure([(-.78, 60.1), (0, 62.3), (.78, 60.1)], .2, 0, .16); s.fin()
    G.fleche_octogone(s, ct, 0, 60.4, 78.8, 2.22, T, "tuffeau", 12, k=.7); s.dans((ct, 0, 0)); s.tour([(.05, 78.3), (.26, 78.7), (.05, 79.1)], 6, T_SALE, "orne"); s.fin(); croix_fer(s, ct, 0, 78.9, 80.8); return s


# ---- sortie
MODELES.update({k: fenetre for k in FEN if k[:3] in ("re_", "ma_")}); OPAQUES.update({k: 1 for k in FEN if k[:3] in ("re_", "ma_")})
FAIRE = dict(radieuse=radieuse, mairie=mairie, pierre=pierre, paul=paul); BAT = "BATIMENT00000003070"
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources, et ce qui est supposé
    "maison_radieuse": dict(masque=[BAT + "70322"], source="Position, hauteurs, trame des travées et des étages, garde-corps et tablettes de la façade ouest, pignon sud, toit-terrasse (école, ascenseurs, cheminées), escalier et auvent : LiDAR HD 2024 et photo aérienne IGN. Supposé, non mesuré : façade est, que le vol n'a pas vue, imaginée comme l'inverse de l'ouest ; couleurs des loggias et leur répartition ; dessin des garde-corps et des menuiseries ; nombre et forme des pilotis, hall ; ouvertures du noyau et de l'école. Aucune photo de rue libre ne montre la barre."),
    "mairie_reze": dict(masque=["BATIMENT0000000029200130", "BATIMENT0000000029200679"], source="Position, mur courbe, terrasse, dôme, combles, cylindre, barre, tour ovale et voile incliné : LiDAR HD 2024 et photo aérienne IGN. Supposé, non mesuré : fenêtres et portes de toutes les façades, sauf la bande de jours du mur courbe, dont l'appui est mesuré ; teinte des murs ; vitrage du tambour. Aucune photo de rue libre ne montre la mairie."),
    "saint_pierre_reze": dict(masque=[BAT + "70206"], source="Position, toits, croisée, clocher, flèche, contreforts et arcs-boutants : LiDAR HD 2024 et photo aérienne IGN. Façade du clocher : photos de rue Panoramax (Etalab 2.0), prises à 160 m. Supposé, non mesuré : baies de la nef, du transept et du chœur ; matériau des murs latéraux ; détail des sculptures."),
    "saint_paul_reze": dict(masque=[BAT + "75339"], source="Position, toit, abside, clocher et flèche : LiDAR HD 2024. Façade, baies, enduit et teintes : photos de rue Panoramax (Etalab 2.0). Supposé, non mesuré : place des baies, tirée de deux photos qui diffèrent de 1 à 3 m ; celles du côté opposé, par symétrie ; sculptures et vitraux, évoqués ; face ouest du clocher. Les sacristies et chapelles basses, autre bâtiment de la BD TOPO, gardent le rendu ordinaire."),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); mats = G.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f().elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_reze.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/reze_essai.glb"
    if os.environ.get("REZE_BLEND"):                                 # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["REZE_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_reze.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
