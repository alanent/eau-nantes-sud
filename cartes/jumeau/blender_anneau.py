"""L'anneau du centre : la basilique Saint-Donatien, les églises Notre-Dame de Toutes Aides, Saint-Félix, Notre-Dame de Toutes Joies et Saint-Pasquier, la mosquée Assalam et la cheminée de la Manufacture, modelées d'après le LiDAR (cotes) et la photo aérienne (teintes) :
    /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup --python cartes/jumeau/blender_anneau.py -- [donatien|aides|felix|joies|pasquier|mosquee|cheminee...] </dev/null
Entrée : rien d'autre que ce fichier, les cotes y sont relevées. Sorties : data/jumeau/ile/ile/emblemes_anneau.glb, repère « île », Y vers le haut, et emblemes_anneau.json (place, sources, bâtiments remplacés).
Mécanique de blender_eglises.py, blender_centre.py et blender_reze.py : chaque bâtiment a son repère (u vers le chevet, v vers la gauche, z l'altitude), un mur se dessine de face (x vers la droite, y vers l'intérieur), ce qui se répète est un modèle copié (EXT_mesh_gpu_instancing).
Les volumes sont mesurés ; les baies, les portails et les sculptures sont supposés, sauf mention contraire dans FICHE : presque aucune photo de rue libre n'était disponible ici.
Avec un nom en argument, seul ce bâtiment est fait, dans $TMPDIR/anneau_essai.glb ; « tout » les fait tous au même endroit. ANNEAU_BLEND=fichier.blend garde la scène complète, copies comprises, pour les rendus et la mesure d'écart."""
import json, math, os, sys, time
import bpy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_reze as Z
C, G = Z.C, Z.G; B, lin, D, pi, cos, sin, rad, rect, poly, arc, contour, decale, COPIES, MODELES = G.B, G.lin, G.D, G.pi, G.cos, G.sin, G.rad, G.rect, G.poly, G.arc, G.contour, G.decale, G.COPIES, G.MODELES
Bat, FEN, OPAQUES, massif, croix_fer = C.Bat, C.FEN, C.OPAQUES, G.massif, Z.croix_fer
G.MATS.update(brique=(.95, 0)); G.PERIODE.update(brique=2.)
T, T_SALE, T_GRIS, ARD, ZINC, NOIR, VIT, ROUGE, MOEL = G.T, G.T_SALE, G.T_GRIS, Z.ARD, Z.ZINC, Z.NOIR, Z.VIT, Z.ROUGE, Z.MOEL; GRIS, GRIS_C, GRIS_S = lin((196, 192, 181)), lin((212, 208, 197)), lin((166, 162, 152)); BLANC, BLANC_S, TERR = lin((234, 232, 226)), lin((206, 204, 198)), lin((150, 150, 148)); BRIQUE, BOIS = lin((168, 96, 72)), lin((92, 62, 44)); CREME = lin((214, 206, 188))


def images(base=G.images):                                          # un appareil de briques pour la cheminée
    import tempfile; o = base(); g = np.random.default_rng(23); N = 256; c = np.ones((N, N, 3)); n = 32
    for r in range(n):
        y0, y1 = r * N // n, (r + 1) * N // n
        for k in range(9): x0 = int((k - .5 * (r % 2)) * N / 8); w = np.arange(x0, x0 + N // 8) % N; c[y0:y1, w] = 1 + g.normal(0, .07) + g.normal(0, .02, 3); c[y0:y1, w[:1]] = 1.22; c[y0:y0 + 1] = 1.22
    c = c * .82; a = np.ones((N, N, 4), "f4"); a[..., :3] = np.clip(c, 0, 1); im = bpy.data.images.new("tex_brique", N, N); im.pixels.foreach_set(a[::-1].ravel()); im.file_format = "JPEG"; f = tempfile.mkdtemp() + "/brique.jpg"; im.save(filepath=f, quality=78); bpy.data.images.remove(im); im = bpy.data.images.load(f); im.name = "tex_brique"; o["brique"] = im; return o


G.images = images
G.BAIES.update(an_haute=(1.2, 4.4, 6.3, .28, .45, 3, "oeil", 0), an_basse=(1.05, 4.3, 5.9, .28, .45, 2, "oeil", 1), an_beffroi=(1.45, 5.0, 7.2, .35, .7, 2, "abat", 0), an_grande=(2.4, 5.2, 8.6, .4, .7, 4, "oeil", 1), an_lancette=(.5, 3.4, 4.3, .2, .35, 1, "", 0), an_cintre=(.55, 2.6, 3.15, .2, .35, 1, "", 0), an_abat=(.7, 3.6, 4.6, .25, .45, 1, "abat", 0))
for k in G.BAIES: MODELES[k] = G.fenetre; OPAQUES[k] = 1
FEN.update(an_bande=dict(a=.35, h=3.2, p=.3, ch=0, b=1, tr=(), cadre=BLANC_S, vit=VIT, app=0, cc=BLANC), an_arche=dict(a=.7, h=3.4, c=.7, n=4, p=.35, ch=.12, b=2, tr=(.6,), cadre=BLANC_S, vit=VIT, app=0, cc=BLANC), an_large=dict(a=1.1, h=1.5, p=.25, ch=0, b=3, tr=(), cadre=BLANC_S, vit=VIT, app=0, cc=BLANC))
MODELES.update({k: C.fenetre for k in FEN if k[:3] == "an_"}); OPAQUES.update({k: 1 for k in FEN if k[:3] == "an_"})


# ---- outils
def murs(s, P, z0, z1, col=T, m="tuffeau", J=None, ferme=True, corniche=0., bas=0.):   # murs le long d'un plan (sens direct) ; J(k, demi-longueur) : les percements ; bas : retrait vers l'intérieur
    P = [tuple(p) for p in P]
    for k, (a, b) in enumerate(zip(P, P[1:] + (P[:1] if ferme else []))):
        L = math.dist(a, b) / 2; s.dans(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0), math.atan2(b[1] - a[1], b[0] - a[0])); zb = z0 if z0 is not None else G.pied(s, a, b); s.mur(rect(-L, L, zb, z1), J(k, L) if J else (), col, m)
        if corniche: s.bandeau(-L, L, z1, corniche, corniche * 1.7)
        s.fin()


def pignon(s, b, zb, ze, zf, J=(), col=T, m="tuffeau", d=.35, croix=1.2, rive=T_SALE):  # mur-pignon de face : demi-largeur, pied, égout, faîte ; rampants de pierre, croix
    s.mur([(-b, zb), (b, zb), (b, ze), (0, zf), (-b, ze)], J, col, m); s.faces([(x, .55, z) for x, z in ((-b, ze), (0, zf), (b, ze), (b, max(zb, ze - 3.)), (-b, max(zb, ze - 3.)))], [(0, 1, 2, 3, 4)], col * .9, m)
    for e in (1, -1): q = [(e * (b + .12), -d / 2, ze), (0, -d / 2, zf + .12), (0, .7, zf + .12), (e * (b + .12), .7, ze), (e * (b + .12), -d / 2, ze - .4), (0, -d / 2, zf - .35)]; s.faces(q, [(0, 1, 2, 3), (4, 5, 1, 0)] if e < 0 else [(3, 2, 1, 0), (0, 1, 5, 4)], rive, "orne"); s.faces([(e * (b + .12), .7, ze), (0, .7, zf + .12), (0, .7, zf - .35), (e * (b + .12), .7, ze - .4)], [(3, 2, 1, 0) if e < 0 else (0, 1, 2, 3)], rive, "orne")
    if croix: s.boite((0, .2, zf), (.3, .3, croix * 1.25), rive, "orne", dessous=False); s.boite((0, .2, zf + croix * .62), (croix * .8, .26, .26), rive, "orne")


def rose(s, z, r, n=12, y=.55, col=T):                               # rose : ébrasement, vitrail, oculus, rayons et lobes ; rend le contour à percer
    c, Q = poly(0, z, r, 24), poly(0, z, r * 1.14, 24); s.ruban(Q + Q[:1], 0, c + c[:1], y, col, "orne"); s.mur(c, (), G.VERRE, "vitrail", y); a = lambda k, q: (q * cos(k), z + q * sin(k)); s.nervure(poly(0, z, r * 1.24, 24), .22, 0, .16, col * .95, True); s.nervure(poly(0, z, r * .27, 10), .13, y - .01, .16, col, True); e = pi / n
    for k in range(n): t = 2 * k * e; s.nervure([a(t, r * .27), a(t, r * .72)], .12, y - .01, .14, col); s.nervure([a(t, r * .72), a(t + e * .5, r * .9), a(t + e, r * .96), a(t + e * 1.5, r * .9), a(t + 2 * e, r * .72)], .11, y - .01, .13, col)
    return Q


def deux_pans(s, u0, u1, w, ze, zf, col=ARD, m="ardoise", faite=ZINC, c=0.):   # toit à deux versants, faîte le long de u en v = c
    s.pan([(u0, c - w, ze), (u1, c - w, ze), (u1, c, zf), (u0, c, zf)], col, m); s.pan([(u1, c + w, ze), (u0, c + w, ze), (u0, c, zf), (u1, c, zf)], col, m); s.poutre((u0, c, zf + .02), (u1, c, zf + .02), .2, faite, "zinc")


def pyramide(s, P, z, o, col=ARD, m="ardoise"): [s.pan([(*a, z), (*b, z), o], col, m) for a, b in zip(P, P[1:] + P[:1])]


def portail(s, x0, x1, zb, zt, zs, ai, sp, t, zp, y=1., de=.8, rangs=3, col=T, trous=(), **k): K = G.portail(s, ai, sp, t, zs, zp, y, de, rangs, **{**dict(porte=ROUGE, vitre=False, figures=False, statues=False), **k}, col=col); G.mur_porte(s, x0, x1, zb, zt, K, col, trous=trous)


# ---- Saint-Donatien : origine dans l'axe de la nef, u de la façade vers le chevet
SOL_D = G.sol((-30, -23, -16, -9, -2, 5, 12, 19, 26, 33, 40, 47, 54), (-21, -14, -7, 0, 7, 14, 21), ((25.3, 25.3, 25.7, 25.9, 26.2, 26.3, 26.2, 26.3, 26.1, 26.1, 26.2, 26.3, 24.4), (25.3, 26, 26.1, 26.1, 26, 26, 26, 25.9, 25.9, 26, 26.1, 26.3, 24.5), (25.3, 26.3, 26.2, 25.9, 25.8, 25.9, 25.9, 25.8, 25.8, 25.9, 25.9, 26, 24.4), (25.4, 26.3, 26, 25.8, 25.7, 25.8, 25.8, 25.8, 25.8, 25.8, 25.8, 25.9, 24.5), (25.3, 26.3, 25.9, 25.7, 25.6, 25.6, 25.8, 25.7, 25.7, 25.8, 25.8, 25.7, 24.1), (25.3, 26, 26, 25.5, 25.4, 25.8, 25.7, 25.7, 25.7, 25.7, 25.6, 25.5, 24.2), (25.2, 25.4, 25.3, 25.4, 25.5, 25.3, 25.5, 25.8, 25.7, 25.6, 25.5, 25.3, 24.2)))


def d_tour(s):                                                       # la tour de gauche ; celle de droite est son miroir
    u0, u1, v0, v1 = -22.3, -14.5, 3.95, 11.5; P = rect(u0, u1, v0, v1); cu, cv = (u0 + u1) / 2, (v0 + v1) / 2; W, zb = (v1 - v0) / 2, 25.2; Lu = (u1 - u0) / 2
    # -- murs : portail latéral, grande baie, galerie aveugle, beffroi
    s.face(u0, cv, "o"); portail(s, -W, W, zb, 37.3, 26.3, 1.15, 29.8, 31.9, 29.4, .9, .7); G.gable(s, 1.95, 31.2, 35.4, -.02, .25, fleur=.9, trou=False, crochets=5, sous=arc(1.15, 29.8, 31.9, .8, 5)); s.mur(rect(-W, W, 37.3, 51.), [s.baie("an_grande", 0, 39.2, 0, .74, 1.15)]); s.bandeau(-W, W, 37.3, .2, .4); s.fin()
    s.face(cu, v1, "n"); s.mur(rect(-Lu, Lu, zb, 51.), [s.baie("an_basse", 0, 28.), s.baie("an_grande", 0, 39.2, 0, .74, 1.15)]); s.bandeau(-Lu, Lu, 37.3, .2, .4); s.fin(); s.face(cu, v0, "s"); s.mur(rect(-Lu, Lu, 50., 57.), ()); s.fin(); s.face(u1, cv, "e"); s.mur(rect(-W, W, 35., 57.), ()); s.fin()
    for w, u, v, L in (("o", u0, cv, W), ("n", cu, v1, Lu), ("s", cu, v0, Lu), ("e", u1, cv, W)):
        s.face(u, v, w)
        if w in "on": s.mur(rect(-L, L, 51., 56.4)); [s.nervure([(x + p, z) for p, z in contour(.42, 52.4, 54.4, 55.2, 0, 3)], .14, 0, .12) for x in (-2.2, -1.1, 0, 1.1, 2.2)]
        K = s.baie("an_beffroi", 0, 57.3); s.mur(rect(-L, L, 56.4, 65.5), [K]); s.nervure(arc(1.45, 62.3, 64.5, .6, 5), .22, 0, .16); s.bandeau(-L, L, 56.5, .22, .4); s.nervure([(-L + .1, 63.6), (-2.1, 63.6)], .16, 0, .12); s.nervure([(2.1, 63.6), (L - .1, 63.6)], .16, 0, .12); [s.nervure([(x, 57.), (x, 65.)], .22, 0, .18) for x in (-2.55, 2.55)]; s.fin()
    # -- couronnement débordant, relevé au LiDAR : corniche en saillie de 60 cm, glacis, balustrade, dés d'angle, édicule central
    s.etages([(65.4, P), (65.7, decale(P, .16)), (66.3, decale(P, .2)), (67.4, decale(P, .6)), (67.8, decale(P, .62)), (68.85, decale(P, -.36))], T_SALE, "tuffeau"); n = 9
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.dist(a, b); s.dans((*a, 0), math.atan2(b[1] - a[1], b[0] - a[0])); [s.boite((L * (k + .5) / n, -.3, 66.35), (.3, .55, .95), T_SALE, "orne", evase=(1., 1.), dessous=True) for k in range(n)]; s.fin()
    I = decale(P, -.4); s.dalle([(*p, 68.7) for p in decale(P, -.3)], T_GRIS, "zinc"); s.garde_corps([tuple(p) for p in I], 68.7, 1.45, "quadri", ferme=True)
    for u, v in I: q = (u + (.4 if u < cu else -.4), v + (.4 if v < cv else -.4)); s.etages([(68.6, rect(q[0] - .5, q[0] + .5, q[1] - .5, q[1] + .5)), (70.5, rect(q[0] - .5, q[0] + .5, q[1] - .5, q[1] + .5)), (70.5, rect(q[0] - .6, q[0] + .6, q[1] - .6, q[1] + .6)), (70.95, rect(q[0] - .1, q[0] + .1, q[1] - .1, q[1] + .1))], T, "orne", (False, True))
    R = rect(-20.1, -16.8, 6., 9.4); s.etages([(68.6, R), (70.4, R)], T_SALE, "tuffeau"); pyramide(s, [tuple(p) for p in decale(R, .1)], 70.42, (-18.45, 7.7, 70.68), G.PLOMB, "plomb")
    # -- contreforts d'angle, à retraites et petits pignons
    for a, b, c, d, hz in ((-23.75, -22.2, 3.9, 5.1, "o"), (-23.75, -22.2, 10.35, 11.65, "o"), (-22.75, -21.4, 11.4, 13.0, "n"), (-15.6, -14.3, 11.4, 13.0, "n")):
        o = hz == "o"; r = (lambda k: rect(a + k, b, c, d)) if o else (lambda k: rect(a, b, c, d - k)); massif(s, [(zb, None), (37., r(0)), (48.4, r(.12)), (55.4, r(.5))], (37.1, 48.5), T)
        if o: s.faces([(a + .4, c - .1, 55.4), (b, c - .1, 55.4), (b, d + .1, 55.4), (a + .4, d + .1, 55.4), (a + .4, (c + d) / 2, 56.35), (b, (c + d) / 2, 56.35)], [(0, 1, 5, 4), (2, 3, 4, 5), (3, 0, 4)], T_SALE, "orne")
        else: G.batiere(s, a, b, c, d - .5, 55.4, 56.3)
    massif(s, [(36., None), (48., rect(-14.6, -13.35, 10.3, 11.6)), (55.4, rect(-14.6, -13.75, 10.4, 11.5))], (48.1,), T); s.pinacle(-14.1, 10.95, 55.3, 1.4, .7)


def d_travee(s, u, v, vers, L, h=1., oeil=True):                     # une travée du vaisseau : bas-côté percé de petites baies, fenêtre haute, corniche, balustrade ; v : le nu du mur haut
    s.face(u, v, vers); s.mur(rect(-L / 2, L / 2, 40.8, 50.7), [s.baie("an_haute", 0, 43.2, 0, min(1.05, (L / 2 - .45) / 1.48), 1.03)]); s.bandeau(-L / 2, L / 2, 50.95, .42, .6); s.garde_corps([(-L / 2, -.2), (L / 2, -.2)], 50.95, 1.12, "arcs"); s.faces([(-L / 2, -.35, 50.98), (L / 2, -.35, 50.98), (L / 2, .6, 50.98), (-L / 2, .6, 50.98)], [(0, 1, 2, 3)], G.PLOMB, "plomb"); s.fin()


def d_culee(s, r0, h=0.):                                            # contrefort, culée, arc-boutant et pinacles, dans le plan (x, z) du repère courant ; r0 : nu du mur haut ; h : saillie de la chapelle voisine
    massif(s, [(25.3, None), (34., rect(12.2, 13.95 + h, -.55, .55)), (39., rect(11.5, 13.5 + h, -.5, .5)), (44.7, rect(11.5, 13.35 + h, -.48, .48))], (30., 34.1, 39.1), T); massif(s, [(44.5, None), (46.5, rect(12.05, 13.3, -.52, .52))], (46.5,), T); s.pinacle(12.7, 0, 46.4, 5.5, 1.2)
    if h: s.pinacle(13. + h - .5, 0, 44.7, 5.2, 1.1)
    s.arcboutant(r0, 47.2, 11.7, 44.35, ep=.6, h0=1.7, h1=.75); s.copie("gargouille", (13.35 + h, 0, 43.), pi / 2); s.pinacle(10.5, 0, 41., 2.3, .6)


def donatien():
    s = Bat("basilique_saint_donatien", 1989.434, 2520.154, 51.813, SOL_D); zf, uc = 60.02, 18.55; X = (-8.4, -3.1, 2.2, 7.5); CH = 31.6
    for m in (0, 1): s.miroir(0) if m else s.dans(); d_tour(s); s.fin()
    # -- travée centrale de la façade : porche en saillie, rose, galerie, pignon et sa croix
    W = 3.95; s.face(-23.3, 0, "o"); portail(s, -W, W, 25.3, 35.4, 26.4, 1.75, 30.1, 33., 29.6, 1.5, 1.5, 4, figures=True, statues=True); s.bandeau(-W, W, 35.5, .25, .45); s.garde_corps([(-W, 0), (W, 0)], 35.5, 1.1, "arcs"); s.faces([(-W, 0, 35.55), (W, 0, 35.55), (W, 1.2, 35.55), (-W, 1.2, 35.55)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.fin()
    s.face(-22.3, 0, "o"); s.mur(rect(-W, W, 35., 51.), [rose(s, 43.8, 2.75)]); s.nervure(contour(3.3, 37.2, 44.3, 49.2, 0, 7), .28, 0, .22); [s.nervure([(x, 37.), (x, 39.4)], .16, 0, .12) for x in np.linspace(-2.8, 2.8, 8)]; s.bandeau(-W, W, 51., .75, .8); s.garde_corps([(-W, -.6), (W, -.6)], 51., 1.12, "arcs"); s.faces([(-W, -.7, 51.02), (W, -.7, 51.02), (W, .6, 51.02), (-W, .6, 51.02)], [(0, 1, 2, 3)], T_GRIS, "orne"); s.fin()
    s.face(-21.9, 0, "o"); pignon(s, W, 50.5, 55.3, 61.2, [poly(0, 56.2, .8, 10)], croix=1.8); s.mur(poly(0, 56.2, .8, 10), (), NOIR, "orne", .3); s.nervure(poly(0, 56.2, .92, 10), .2, 0, .14, ferme=True); [s.nervure([(x, 51.4), (x, z)], .16, 0, .12) for x, z in ((-3., 56.), (-2., 57.), (2., 57.), (3., 56.))]; s.fin()
    # -- grands combles : nef, croisillons, abside à pans
    A = [(CH + 5.35 * cos(rad(t)), 5.35 * sin(rad(t))) for t in (-75, -45, -15, 15, 45, 75)]; ze = 51.75
    for e in (1, -1):
        d = lambda V: V if e < 0 else V[::-1]; s.pan(d([(-21.4, e * 3.95, 53.6), (-14.4, e * 3.95, 53.6), (-14.4, 0, zf), (-21.4, 0, zf)])); s.pan(d([(-14.5, e * 5.15, ze), (uc - 5.1, e * 5.15, ze), (uc, 0, zf), (-14.5, 0, zf)])); s.pan(d([(uc + 5.1, e * 5.15, ze), (33., e * 5.2, ze), (CH, 0, zf), (uc, 0, zf)]))
        for g in (1, -1): V = [(uc + g * 5.1, e * 15.1, ze), (uc, e * 15.1, zf), (uc, 0, zf), (uc + g * 5.1, e * 5.15, ze)]; s.pan(V if g * e > 0 else V[::-1])
    for a, b in zip(A, A[1:]): s.pan([(*a, ze), (*b, ze), (CH, 0, zf)])
    s.poutre((-21.4, 0, zf), (CH, 0, zf), .24, G.PLOMB, "plomb"); s.poutre((uc, -15., zf), (uc, 15., zf), .24, G.PLOMB, "plomb"); s.copie("fleuron", (CH, 0, zf - .1), 0, (.7, .7, 1.1))
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans()
        # -- nef : cinq travées entre la tour et le croisillon
        U = (-14.5, *X, 12.75)
        for a, b in zip(U, U[1:]):
            L = b - a; c = (a + b) / 2; d_travee(s, c, 5.5, "n", L); s.face(c, 12.8, "n"); zb = G.pied(s, (a, 13. * e), (b, 13. * e)); s.mur(rect(-L / 2, L / 2, zb, 35.5), [s.baie("an_basse", 0, 27.9, 0, 1.1, 1.06)]); s.bandeau(-L / 2, L / 2, 35.6, .3, .5); s.bandeau(-L / 2, L / 2, 27.4, .14, .3); s.fin()
            s.face(c, 10.55, "n"); s.mur(rect(-L / 2, L / 2, 36.3, 40.), [s.baie("petite", x, 37.2, 0, .8, .95) for x in (-1.15, 0, 1.15)]); s.bandeau(-L / 2, L / 2, 40., .2, .35); s.garde_corps([(-L / 2, -.05), (L / 2, -.05)], 40., 1.12, "quadri"); s.fin()
            s.pan([(b, 13.1, 35.65), (a, 13.1, 35.65), (a, 10.5, 36.6), (b, 10.5, 36.6)], G.PLOMB, "plomb"); s.pan([(b, 10.6, 39.6), (a, 10.6, 39.6), (a, 5.5, 41.45), (b, 5.5, 41.45)], ARD)
        for u in X: s.dans((u, 0, 0), pi / 2); d_culee(s, 5.6); s.fin()
        # -- croisillon : murs latéraux, façade à rose entre deux tourelles
        for u, w in ((uc - 5.75, "o"), (uc + 5.75, "e")): s.face(u, 10.4, w); h = 4.95; f = s.baie("an_haute", 0, 43.2, 0, 1.05, 1.03); s.mur(rect(-h, h, 35.5, 50.7), [f]); s.bandeau(-h, h, 50.95, .42, .6); s.garde_corps([(-h, -.2), (h, -.2)], 50.95, 1.12, "arcs"); s.faces([(-h, -.35, 50.98), (h, -.35, 50.98), (h, .7, 50.98), (-h, .7, 50.98)], [(0, 1, 2, 3)], G.PLOMB, "plomb"); s.mur(rect(*((-h, -2.4) if w == "o" else (2.4, h)), 25.2, 35.5)); s.fin()
        s.face(uc, 15.45, "n"); portail(s, -5.2, 5.2, 25.2, 36., 26.2, 1.5, 29.7, 32.3, 29.3, 1.1, 1., 3); G.gable(s, 2.6, 31.6, 37.4, -.02, .28, fleur=1.1, trou=False, crochets=6, sous=arc(1.5, 29.7, 32.3, 1.1, 5)); s.mur(rect(-5.2, 5.2, 36., 53.4), [rose(s, 44.6, 3.1)]); s.nervure(arc(3.75, 44.6, 49.9, 0, 8), .26, 0, .2); [s.nervure([(x, 37.), (x, 40.)], .16, 0, .12) for x in np.linspace(-3.9, 3.9, 10)]; s.bandeau(-5.2, 5.2, 36.1, .2, .4); s.bandeau(-5.2, 5.2, 51., .35, .6)
        s.dans((0, .05, 0)); pignon(s, 4.6, 52.6, 53.55, 61.1, [poly(0, 55.8, .85, 10)], croix=1.); s.mur(poly(0, 55.8, .85, 10), (), NOIR, "orne", .3); s.nervure(poly(0, 55.8, .98, 10), .2, 0, .14, ferme=True); s.fin(); s.fin()
        for u, g in ((uc - 5.4, -1), (uc + 5.4, 1)):
            q = lambda k: rect(u - 1.15 - k, u + 1.15 + k, 14.7, 16.3 + k); massif(s, [(25.2, None), (36., q(.35)), (46.5, q(.12)), (51.3, q(0))], (36.1, 46.6), T); O = poly(u, 15.9, 1.22, 8, pi / 8); s.etages([(51.2, O), (57.5, O)], T, "tuffeau"); s.larmier(O, 57.75, .3, .55, fin=True); G.fleche_octogone(s, u, 15.9, 57.7, 64., 1.3, T, "tuffeau", 5, k=.7); s.copie("fleuron", (u, 15.9, 63.2), 0, (.7, .7, .95))
            for t in range(8): f = t * pi / 4; s.face(u + 1.13 * cos(f), 15.9 + 1.13 * sin(f), f); s.mur(contour(.26, 53.2, 56., 56.6, 0, 3), (), NOIR, "orne", -.02); s.nervure(contour(.26, 53.2, 56., 56.6, .07, 3), .12, 0, .1); s.fin()
        # -- chœur droit : deux travées, chapelles à toit en pavillon
        R = lambda r, t: (CH + r * cos(rad(t)), r * sin(rad(t))); d_travee(s, 27.15, 5.5, "n", 5.7); d_travee(s, (30. + R(5.75, 75)[0]) / 2, 5.53, "n", R(5.75, 75)[0] - 30.); s.dans((30., 0, 0), pi / 2); d_culee(s, 5.6, 2.2); s.fin()
        for a, b in ((24.3, 29.5), (30.5, 34.9)):
            L, c = b - a, (a + b) / 2; s.face(c, 15.9, "n"); s.mur(rect(-L / 2, L / 2, 25.1, 35.5), [s.baie("an_basse", x, 27.9, 0, .8, 1.06) for x in (-1.15, 1.15)]); s.bandeau(-L / 2, L / 2, 35.65, .35, .5); s.fin(); s.faces([(a, 10.5, 35.75), (b, 10.5, 35.75), (b, 16.2, 35.75), (a, 16.2, 35.75)], [(0, 1, 2, 3)], G.PLOMB, "plomb"); pyramide(s, [(a + .3, 10.6), (b - .3, 10.6), (b - .3, 14.6), (a + .3, 14.6)], 36.2, (c, 12.8, 38.3))
        q = R(10.8, 75)[0]; s.pan([(q, 10.6, 39.6), (24.2, 10.6, 39.6), (24.2, 5.5, 41.45), (R(5.7, 75)[0], 5.5, 41.45)], ARD)
        for a, b in ((24.2, 30.), (30., q)): L = b - a; s.face((a + b) / 2, 10.5, "n"); s.mur(rect(-L / 2, L / 2, 35.6, 40.), [s.baie("petite", x, 37.2, 0, .8, .95) for x in (-1.15, 0, 1.15)]); s.bandeau(-L / 2, L / 2, 40., .2, .35); s.garde_corps([(-L / 2, -.05), (L / 2, -.05)], 40., 1.12, "quadri"); s.fin()
        s.fin()
    # -- chevet : clair-étage, déambulatoire et chapelles rayonnantes, un même dessin tous les 30°
    R = lambda r, t: (CH + r * cos(rad(t)), r * sin(rad(t))); V = (-75, -45, -15, 15, 45, 75)
    for a, b in zip(V, V[1:]):
        t = (a + b) / 2; p, q = R(5.75, a), R(5.75, b); L = math.dist(p, q); n = 5.75 * cos(rad(15)); d_travee(s, CH + n * cos(rad(t)), n * sin(rad(t)), rad(t), L)
        n = 10.75 * cos(rad(15)); L = 2 * 10.75 * sin(rad(15)); s.face(CH + n * cos(rad(t)), n * sin(rad(t)), rad(t)); s.mur(rect(-L / 2, L / 2, 36., 40.), [s.baie("petite", x, 37.3, 0, .8, .95) for x in (-1.15, 0, 1.15)]); s.bandeau(-L / 2, L / 2, 40., .2, .35); s.garde_corps([(-L / 2, -.05), (L / 2, -.05)], 40., 1.12, "quadri"); s.fin(); s.pan([(*R(10.85, a), 39.6), (*R(10.85, b), 39.6), (*R(5.7, b), 41.45), (*R(5.7, a), 41.45)], ARD)
        K = [R(12.6, a + 2.5), R(14.5, t - 8.2), R(14.5, t + 8.2), R(12.6, b - 2.5)]; murs(s, K, None, 35.5, J=lambda k, L: [s.baie("an_basse", 0, 27.9, 0, min(.95, (L - .3) / 1.35), 1.06)], ferme=False, corniche=.3); s.dalle([(*p, 35.72) for p in (R(10.4, a), *[R(math.hypot(x - CH, y) + .3, math.degrees(math.atan2(y, x - CH))) for x, y in K], R(10.4, b))], G.PLOMB, "plomb"); o = (*R(12.1, t), 38.2); Q = [R(10.55, a + 4), R(12.2, a + 5), R(13.4, t - 7), R(13.4, t + 7), R(12.2, b - 5), R(10.55, b - 4)]; pyramide(s, Q, 36.1, o)
    for a in V: s.dans((CH, 0, 0), rad(a)); d_culee(s, 5.8); s.fin()
    return s


# ---- Notre-Dame de Toutes Aides : origine dans l'axe de la nef, u de la façade (ouest) vers l'abside ; le clocher est à gauche
SOL_A = G.sol((-24, -18, -12, -6, 0, 6, 12, 18, 24, 30), (-12, -6, 0, 6, 12, 18), ((12, 12, 12, 11.9, 12, 12, 12, 12, 12.1, 12.1), (12.1, 12.1, 12.2, 12.2, 12.2, 12.2, 12.2, 12.2, 12.1, 12), (12.1, 12.3, 12.2, 12.2, 12.2, 12.1, 12.1, 12.3, 12.1, 11.9), (12.2, 12.2, 12.2, 12.1, 12.1, 12, 12, 12.1, 11.9, 11.8), (12.3, 12.2, 12.2, 12.1, 12, 11.9, 11.9, 11.9, 11.8, 11.9), (12.4, 12.2, 12.1, 12, 11.9, 11.8, 11.8, 11.7, 11.8, 12)))


def aides():
    s = Bat("notre_dame_toutes_aides", 3432.366, 2048.252, 22.558, SOL_A); zf, ze, w, zb = 32.2, 26.3, 5.35, 11.5; U = (-11.5, -6.4, -1.3, 3.8, 8.9, 15.1)
    # -- nef : toit, clairs-étages, contreforts ; bas-côté sud en appentis, bas-côté nord à deux versants
    deux_pans(s, -16.6, 14.8, 5.45, ze, zf)
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans()
        for a, b in zip((-16.6, *U), U): L, c = b - a, (a + b) / 2; s.face(c, w, "n"); s.mur(rect(-L / 2, L / 2, 17.5, ze - .1), [s.baie("claire", 0, 20.6, 0, .85, .78)]); s.bandeau(-L / 2, L / 2, ze - .02, .18, .35); s.fin()
        for u in U[:-1]: massif(s, [(17.5, None), (23., rect(u - .35, u + .35, 5.2, 6.1)), (25.9, rect(u - .32, u + .32, 5.2, 5.9))], (23.1,), T)
        s.fin()
    s.pan([(-10.8, -8.55, 17.5), (14.6, -8.55, 17.5), (14.6, -w, 20.0), (-10.8, -w, 20.0)], ARD); V = (-10.8, -6.4, -1.3, 3.8, 8.9, 14.6)
    for a, b in zip(V, V[1:]): L, c = b - a, (a + b) / 2; s.face(c, -8.35, "s"); s.mur(rect(-L / 2, L / 2, zb, 17.4), [s.baie("an_lancette", 0, 13., 0, 1.25, .85)]); s.bandeau(-L / 2, L / 2, 17.5, .18, .35); s.fin()
    for u in V[1:]: massif(s, [(zb, None), (15., rect(u - .4, u + .4, -9.2, -8.2)), (17., rect(u - .35, u + .35, -8.85, -8.2))], (15.1,), T)
    s.pan([(14.6, w, 20.), (-5.8, w, 20.), (-5.8, 6.2, 19.6), (14.6, 6.2, 19.6)][::-1], ARD); s.pan([(-5.8, 6.2, 19.6), (14.6, 6.2, 19.6), (14.6, 7.6, 18.05), (-5.8, 7.6, 18.05)], ARD); s.pan([(-5.8, 7.6, 18.05), (14.6, 7.6, 18.05), (14.6, 11.3, 21.7), (-5.8, 11.3, 21.7)], ARD); s.pan([(14.6, 15.75, 17.25), (-5.8, 15.75, 17.25), (-5.8, 11.3, 21.7), (14.6, 11.3, 21.7)], ARD); s.poutre((-5.8, 11.3, 21.72), (14.6, 11.3, 21.72), .18, ZINC, "zinc")
    s.face(14.55, -6.95, "e"); s.mur([(-1.4, zb), (1.6, zb), (1.6, 19.9), (-1.4, 17.7)], (), T); s.fin(); V = (-6.6, -1.3, 3.8, 8.9, 14.5)
    for a, b in zip(V, V[1:]): L, c = b - a, (a + b) / 2; s.face(c, 15.4, "n"); s.mur(rect(-L / 2, L / 2, zb, 17.15), [s.baie("an_lancette", 0, 12.9, 0, 1.25, .82)]); s.bandeau(-L / 2, L / 2, 17.2, .18, .35); s.fin()
    s.faces([(14.5, w, zb), (14.5, 15.4, zb), (14.5, 15.4, 17.3), (14.5, 11.3, 21.55), (14.5, 7.6, 17.95), (14.5, w, 19.9)], [(0, 1, 2, 3, 4, 5)], MOEL * 1.15, "moellon"); s.faces([(-5.9, 13.6, zb), (-5.9, 15.4, zb), (-5.9, 15.4, 17.3), (-5.9, 13.6, 19.2)], [(3, 2, 1, 0)], T, "tuffeau")
    # -- façade : grande baie, pignon à clocheton, deux pinacles, porche sous gâble
    s.face(-17.2, 0, "o"); s.mur([(-5.7, zb), (5.7, zb), (5.7, 26.2), (0, 32.4), (-5.7, 26.2)], [s.baie("an_grande", 0, 18.5, 0, 1.05, .78), poly(0, 28.4, .8, 12)]); s.mur(poly(0, 28.4, .8, 12), (), G.VERRE, "vitrail", .3); s.nervure(poly(0, 28.4, .95, 12), .22, 0, .16, ferme=True); s.nervure([(-5.8, 26.1), (0, 32.5), (5.8, 26.1)], .4, 0, .25); s.bandeau(-5.7, 5.7, 17.6, .2, .4); s.fin(); s.face(-16.6, 0, "e"); s.mur([(-5.7, 25.), (5.7, 25.), (5.7, 26.2), (0, 32.4), (-5.7, 26.2)], (), T_GRIS); s.fin(); [s.pan([(-17.3, e * 5.8, 26.2), (-16.5, e * 5.8, 26.2), (-16.5, 0, 32.5), (-17.3, 0, 32.5)][::-e], T_SALE, "orne") for e in (1, -1)]
    s.face(-18.7, 0, "o"); portail(s, -2.45, 2.45, zb, 16.4, 12.4, 1.15, 14.6, 16., 14.2, .9, .7); s.dans((0, .3, 0)); pignon(s, 2.45, 16.2, 16.4, 19.6, croix=.9); s.fin(); s.fin(); deux_pans(s, -18.6, -17.1, 2.45, 16.4, 19.5, T_GRIS, "tuffeau", T_SALE); [s.faces([(-18.7, e * 2.45, zb), (-17.1, e * 2.45, zb), (-17.1, e * 2.45, 16.4), (-18.7, e * 2.45, 16.4)], [(0, 1, 2, 3)[::-e]], T, "tuffeau") for e in (1, -1)]
    for v in (-4.6, 4.6): massif(s, [(zb, None), (18., rect(-18.25, -17., v - .6, v + .6)), (28.2, rect(-17.95, -16.7, v - .5, v + .5))], (18.1, 23.), T); s.pinacle(-17.3, v, 28.1, 3.9, 1.15)
    q = lambda r: rect(-16.35 - r, -16.35 + r, -r, r); massif(s, [(31., None), (33.4, q(.95)), (34.6, q(.62))], (33.5,), T); G.fleche_octogone(s, -16.35, 0, 34.6, 36.8, .62, T, "orne", 3, k=.5); s.boite((-16.35, 0, 36.6), (.24, .24, 1.1), T_SALE, "orne"); s.boite((-16.35, 0, 37.1), (.24, .95, .24), T_SALE, "orne")
    # -- flancs de la façade : bas-côté sud à acrotère, tourelle d'escalier au nord
    P = rect(-16.6, -10.8, -8.5, -w); murs(s, P, zb, 20.7, J=lambda k, L: [s.baie("an_lancette", 0, 13.4, 0, 1.1, 1.2)] if k == 0 else (), corniche=.2); s.dalle([(*p, 20.6) for p in P], G.PLOMB, "plomb"); s.garde_corps(P[:2], 20.7, 1., "quadri"); s.garde_corps([P[3], P[0]], 20.7, 1., "quadri"); s.pinacle(-16.2, -8.1, 20.7, 1.7, .8); s.pinacle(-13.6, -8.2, 20.7, 2.5, .8)
    P = [(-16., w), (-11.4, w), (-11.4, 9.3), (-16., 9.3)][::1]; murs(s, P, zb, 20.8, corniche=.2); s.dalle([(*p, 20.75) for p in P], G.PLOMB, "plomb"); O = poly(-15.2, 8.2, 1.5, 8, pi / 8); s.etages([(zb, O), (21.7, O)], T); s.larmier(O, 21.9, .15, .35); s.dalle([(*p, 21.95) for p in O], T_GRIS, "zinc"); s.pinacle(-15.2, 8.2, 21.8, 3.6, .75); s.pinacle(-13.2, 7.8, 20.8, 4., .8)
    # -- clocher : cinq étages, pinacles d'angle, flèche octogonale à couronnes
    cu, cv = -8.8, 10.75; q = lambda r: rect(cu - r, cu + r, cv - r, cv + r)
    for w_, u, v in (("o", -1, 0), ("e", 1, 0), ("s", 0, -1), ("n", 0, 1)):
        for z0, z1, r, J in ((zb, 22.8, 2.85, lambda: [s.baie("an_lancette", 0, 14.6, 0, 1., 1.1)] if w_ in "on" else ()), (22.8, 26.2, 2.75, lambda: [s.baie("petite", x, 23.7) for x in (-1., 0, 1.)]), (26.2, 33.9, 2.7, lambda: [s.baie("an_abat", x, 27.7, 0, .9, 1.12) for x in (-.95, .95)]), (33.9, 37.8, 2.55, lambda: [s.baie("petite", x, 34.8, 0, 1.05, 1.2) for x in (-1.2, 0, 1.2)])):
            s.face(cu + u * r, cv + v * r, w_); s.mur(rect(-r, r, z0, z1), J()); s.bandeau(-r, r, z1, .22, .4); s.fin()
    for x in (-1, 1):
        for y in (-1, 1):
            for k in (0, 1):                                         # deux contreforts par angle
                f = lambda d, l: (lambda a, b: rect(*sorted((cu + x * a[0], cu + x * a[1])), *sorted((cv + y * b[0], cv + y * b[1]))))(*(((1.6, d), (2.7 - l, 2.7)) if k else ((2.7 - l, 2.7), (1.6, d)))); massif(s, [(zb, None), (18., f(3.75, 1.)), (22.9, f(3.5, .95)), (30.4, f(3.35, .9)), (37.7, f(3., .8))], (18.1, 22.9, 26.2, 30.5, 34.), T)
            s.pinacle(cu + x * 2.35, cv + y * 2.35, 37.7, 4.3, 1.25)
    s.larmier(q(2.55), 37.9, .3, .5, fin=True); s.dalle([(*p, 37.95) for p in q(2.8)], T_GRIS, "zinc"); O = lambda r: poly(cu, cv, r, 8, pi / 8); s.etages([(37.8, O(2.5)), (40.9, O(2.4))], T); s.larmier(O(2.4), 41., .15, .3); s.etages([(40.9, O(2.4)), (45., O(1.8)), (50., O(1.3)), (55.5, O(.72))], T)
    for k in range(4): t = k * pi / 2; s.face(cu + 2.25 * cos(t), cv + 2.25 * sin(t), t); s.mur(contour(.42, 38.3, 40.1, 40.8, 0, 3), (), NOIR, "orne", -.05); s.nervure(contour(.42, 38.3, 40.1, 40.8, .08, 3), .16, -.03, .14); s.nervure([(-.85, 40.6), (0, 42.6), (.85, 40.6)], .22, .02, .3); s.fin()
    s.larmier(O(1.22), 50.6, .2, .35, fin=True); s.larmier(O(1.0), 52.6, .4, .6, fin=True); s.dans((cu, cv, 0)); s.tour([(.62, 55.4), (1.05, 55.7), (1.05, 56.1), (.62, 56.7), (.3, 57.1), (.12, 57.4), (.12, 58.), (.36, 58.3), (.0, 58.55)], 8, T_SALE, "orne", rond=False); s.fin()
    # -- abside à pans, pignon du chœur et ses pinacles, sacristies basses
    s.face(15.05, 0, "e"); s.dans((0, 0, 0)); pignon(s, 5.5, 17., 26.6, 32.4, croix=1.7); s.fin(); s.fin(); [s.pinacle(14.9, v, 26.4, 3., 1.1) for v in (-5.6, 5.6)]
    A = [(15., -4.9), (17.6, -4.8), (20.2, -2.6), (20.9, 0), (20.2, 2.6), (17.6, 4.8), (15., 4.9)]; murs(s, A, 15.5, 25.6, J=lambda k, L: [s.baie("an_lancette", 0, 20.2, 0, 1.3, 1.05)], ferme=False, corniche=.2); [s.garde_corps([a, b], 25.6, 1.1, "quadri") for a, b in zip(A, A[1:])]; I = [(15., -4.6), (17.4, -4.4), (19.8, -2.4), (20.4, 0), (19.8, 2.4), (17.4, 4.4), (15., 4.6)]
    for a, b in zip(I[1:], I[2:-1]): s.pan([(*a, 25.7), (*b, 25.7), (17.1, 0, 30.5)])
    s.pan([(*I[0], 25.7), (*I[1], 25.7), (17.1, 0, 30.5), (15., 0, 30.5)]); s.pan([(*I[-2], 25.7), (*I[-1], 25.7), (15., 0, 30.5), (17.1, 0, 30.5)]); [s.pinacle(*p, 25.4, 1.8, .7) for p in A[1:-1]]
    P = [(14.6, -9.), (21.5, -9.3), (25.2, -8.6), (25.7, -6.), (24.6, -2.6), (23.4, 1.), (22.3, 4.6), (21.6, 9.), (19.4, 11.), (17.6, 13.8), (15.8, 15.3), (14.6, 15.4)]; murs(s, P, None, 15.9, MOEL * 1.15, "moellon", J=lambda k, L: [s.baie("an_cintre", 0, 12.7, 0, 1., .9)] if L > 1.8 and k < 11 else (), ferme=False, corniche=.2); s.dalle([(*p, 15.95) for p in P], ARD, "ardoise")
    for f0, f1, Q in (((18.4, 11.1), (18.2, 4.6), [(15.2, 11.1), (21.4, 11.1), (21.6, 3.4), (16.4, 3.4)]), ((20.7, -4.6), (19.9, -9.2), [(24.4, -2.4), (17.6, -2.6), (17.2, -9.2), (23.6, -9.2)])):    # deux sacristies à pignon et croupe
        a, b, c, d = Q; r = (*f0, 19.2), (*f1, 19.2); z = 16.05
        if f0[1] > 0: s.pan([(*b, z), (*r[0][:2], r[0][2]), r[1], (*c, z)][::-1]); s.pan([(*d, z), r[1], r[0], (*a, z)][::-1]); s.pan([(*c, z), r[1], (*d, z)][::-1]); s.pan([(*b, z), (*a, z), r[0]], MOEL * 1.15, "moellon")
        else: s.pan([(*d, z), (*a, z), r[0], r[1]]); s.pan([(*b, z), (*c, z), r[1], r[0]]); s.pan([(*a, z), (*b, z), r[0]]); s.pan([(*c, z), (*d, z), r[1]], MOEL * 1.15, "moellon")
    return s


# ---- Saint-Félix : origine dans l'axe de la nef, u du clocher-porche vers le chœur
SOL_F = G.sol((-40, -34, -28, -22, -16, -10, -4, 2, 8, 14, 20, 26), (-15, -9, -3, 3, 9, 15), ((27.6, 27.7, 27.7, 27.8, 27.8, 27.9, 27.9, 27.9, 28.1, 28.2, 28.2, 28.7), (27.8, 27.9, 28, 28, 28, 27.9, 28, 28.1, 28.3, 28.1, 28.3, 28.8), (27.8, 28, 28.1, 28.2, 28.2, 28, 28.2, 28.4, 28.5, 28.5, 28.6, 28.8), (27.8, 28, 28.4, 28.4, 28.4, 28.1, 28.5, 28.7, 28.8, 28.8, 28.9, 28.9), (27.8, 27.9, 28.3, 28.5, 28.6, 28.1, 28.9, 28.9, 29.1, 28.9, 28.8, 29), (27.6, 27.7, 27.8, 27.9, 28, 28.1, 28.2, 28.4, 28.6, 28.7, 28.9, 29)))


def felix():
    s = Bat("saint_felix", 1011.367, 2816.279, 49.44, SOL_F); zf, ze, w, wa, ut = 42.85, 35.95, 6.75, 11.15, -8.8; zb = 27.
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans(); d = lambda V: V if e < 0 else V
        # -- versants de la nef et du transept, terrasses des bas-côtés
        s.pan([(ut - 6.6, w, ze), (-34., w, ze), (-34., 0, zf), (ut, 0, zf)]); s.pan([(20.6, w, ze), (ut + 6.6, w, ze), (ut, 0, zf), (20.6, 0, zf)]); s.pan([(ut + 6.6, w, ze), (ut + 6.6, wa + .1, ze), (ut, wa + .1, zf), (ut, 0, zf)]); s.pan([(ut - 6.6, wa + .1, ze), (ut - 6.6, w, ze), (ut, 0, zf), (ut, wa + .1, zf)])
        for a, b in ((-32.4, ut - 6.4), (ut + 6.4, 14.6)): s.dalle([(u, v, 35.6) for u, v in rect(a, b, 6.4, wa)], G.PLOMB, "plomb"); s.face((a + b) / 2, 6.55, "n"); s.mur(rect((a - b) / 2, (b - a) / 2, 35.5, 36.1), (), T_SALE, "orne"); s.fin()
        V = (-32.5, -27.6, -22.9, -17.4); X = (-2.2, 2.7, 7.4, 12.3, 14.6)
        for a, b in [*zip(V, V[1:]), (-17.4, ut - 6.2), (ut + 6.2, 2.7), *zip(X[1:], X[2:])]:
            L, c = b - a, (a + b) / 2; s.face(c, wa, "n"); s.mur(rect(-L / 2, L / 2, zb, 35.6), [s.baie("an_basse", 0, 29.6, 0, .9, .84)] if L > 3 else (), T); s.bandeau(-L / 2, L / 2, 35.6, .22, .4); s.mur(rect(-L / 2, L / 2, 35.6, 36.2), (), T_SALE, "orne"); s.faces([(-L / 2, 0, 36.2), (L / 2, 0, 36.2), (L / 2, .35, 36.2), (-L / 2, .35, 36.2), (L / 2, .35, 35.6), (-L / 2, .35, 35.6)], [(0, 1, 2, 3), (3, 2, 4, 5)], T_SALE, "orne"); s.bandeau(-L / 2, L / 2, 29.2, .1, .22); s.fin()
        for u in (-32., -27.9, -23.2, -17.7, 2.7, 7.4, 12.3, 14.3): massif(s, [(zb, None), (32., rect(u - .42, u + .42, 11., 12.1)), (35.2, rect(u - .36, u + .36, 11., 11.75))], (32.1,), T)
        # -- pignon du transept, chœur
        s.face(ut, wa + .15, "n"); pignon(s, 6.4, zb, 36.1, 43., [s.baie("an_grande", 0, 29.8, 0, .85, .92), poly(0, 40.2, .55, 10)], croix=0); s.mur(poly(0, 40.2, .55, 10), (), NOIR, "orne", .3); s.fin(); [massif(s, [(zb, None), (32., rect(ut + k * 5.9 - .5, ut + k * 5.9 + .5, 11., 12.4)), (35.6, rect(ut + k * 5.9 - .42, ut + k * 5.9 + .42, 11., 12.))], (32.1,), T) for k in (1, -1)]
        s.face(17.6, 6.3, "n"); s.mur(rect(-3., 3., zb, ze), [s.baie("an_basse", 0, 30.2, 0, .9, .78)]); s.bandeau(-3., 3., ze, .3, .45); s.fin(); s.face(14.6, 8.7, "e"); s.mur(rect(*((-2.45, 2.45)), zb, 36.2)); s.fin()
        # -- façade : ailes de la nef et des bas-côtés
        s.face(-34.3, 4.6, "o"); s.mur([(-1.9, zb), (2.0, zb), (2.0, 40.), (-1.9, 36.3)], [s.baie("an_lancette", 0, 30.4, 0, 1.2, 1.05)]); [s.bandeau(a, b, 32.3, .14, .3) for a, b in ((-1.9, -.95), (.95, 2.))]; s.nervure([(-2., 36.2), (2.1, 40.15)], .4, 0, .22); s.fin(); s.pan([(-34.4, 6.6, 36.3), (-34.4, 2.4, 40.4), (-33.8, 2.4, 40.4), (-33.8, 6.6, 36.3)][::-1], T_SALE, "orne"); s.faces([(-34.3, 6.5, zb), (-32.4, 6.5, zb), (-32.4, 6.5, 36.05), (-34.3, 6.5, 36.05)], [(3, 2, 1, 0)], T, "tuffeau")
        s.face(-32.5, 8.8, "o"); s.mur(rect(-2.35, 2.35, zb, 36.2), [s.baie("an_lancette", 0, 30.4, 0, 1.2, .95)]); s.bandeau(-2.35, 2.35, 35.6, .22, .4); s.faces([(-2.35, 0, 36.2), (2.35, 0, 36.2), (2.35, .3, 36.2), (-2.35, .3, 36.2), (2.35, .3, 35.55), (-2.35, .3, 35.55)], [(0, 1, 2, 3), (3, 2, 4, 5)], T_SALE, "orne"); [s.bandeau(a, b, 32.3, .14, .3) for a, b in ((-2.35, -.95), (.95, 2.35))]; s.fin(); massif(s, [(zb, None), (32.2, rect(-35.1, -34., 5.7, 6.7)), (36.8, rect(-34.8, -34., 5.8, 6.6))], (32.3,), T); s.pinacle(-34.4, 6.2, 36.7, 2.4, .85)
        s.fin()
    s.poutre((-29.4, 0, zf + .02), (20.6, 0, zf + .02), .2, ZINC, "zinc"); s.poutre((ut, -wa, zf + .02), (ut, wa, zf + .02), .2, ZINC, "zinc"); s.face(20.7, 0, "e"); pignon(s, 6.5, zb, 36.1, 43.1, [s.baie("an_grande", 0, 30.4, 0, .8, .9)], croix=0); s.fin()
    # -- clocher-porche : portail, baies, beffroi, quatre pinacles, flèche
    cu, r = -32., 2.55; q = lambda r: rect(cu - r, cu + r, -r, r); s.face(cu - r - .1, 0, "o"); portail(s, -r, r, zb, 36.9, 28.1, 1.15, 31., 32.8, 30.6, .9, .75); G.gable(s, 1.95, 32.2, 36.2, -.02, .25, fleur=.9, trou=False, crochets=5, sous=arc(1.15, 31., 32.8, .8, 5)); s.fin()
    for w_, u, v in (("o", -1, 0), ("e", 1, 0), ("s", 0, -1), ("n", 0, 1)):
        s.face(cu + u * r, v * r, w_); s.mur(rect(-r, r, 36.5 if w_ != "o" else 36.9, 47.6), [s.baie("an_abat", x, 41.9, 0, .82, .82) for x in (-.85, .85)] + ([s.baie("petite", 0, 38.3, 0, 1.3, 1.1)] if w_ == "o" else [])); s.bandeau(-r, r, 41.5, .2, .4); [s.nervure([(x + p, z) for p, z in arc(.57, 44.85, 45.65, .3, 4)], .16, 0, .12) for x in (-.85, .85)]; s.fin()
        s.face(cu + u * 2.35, v * 2.35, w_); G.gable(s, 1.25, 48., 50.9, 0, .3, fleur=.7, trou=False, crochets=3); s.fin()
    for x in (-1, 1):
        for y in (-1, 1): massif(s, [(zb if x < 0 else 36., None), (32.2 if x < 0 else 38., (lambda c: rect(*sorted((cu + x * 2., cu + x * 3.15)), *sorted((y * 1.95, y * 3.1))))(0)), (41.5, rect(*sorted((cu + x * 2., cu + x * 2.95)), *sorted((y * 1.95, y * 2.9)))), (47.4, rect(*sorted((cu + x * 2., cu + x * 2.78)), *sorted((y * 2., y * 2.78))))], (32.3, 36.9, 41.6), T); s.pinacle(cu + x * 1.95, y * 1.95, 47.8, 5.6, 1.05)
    s.larmier(q(2.62), 47.85, .34, .5, fin=True); s.dalle([(*p, 47.88) for p in q(2.9)], T_GRIS, "zinc"); G.fleche_octogone(s, cu, 0, 47.85, 60.6, 2.15, T, "tuffeau", 7, k=.7); s.dans((cu, 0, 0)); s.tour([(.06, 59.8), (.24, 60.1), (.06, 60.5)], 6, T_SALE, "orne"); s.fin(); croix_fer(s, cu, 0, 60.3, 61.); return s


# ---- Notre-Dame de Toutes Joies : origine dans l'axe de la nef, u de la façade (nord) vers l'abside (sud), v vers l'est
SOL_J = G.sol((-30, -24, -18, -12, -6, 0, 6, 12, 18, 24, 30, 36, 42, 48), (-21, -13.5, -6, 1.5, 9, 16.5, 24), ((23.6, 23.7, 23.8, 23.9, 24.1, 24.3, 24.4, 24.6, 24.8, 25, 25, 25.3, 25.4, 25.6), (23.8, 24.6, 25.8, 26, 26.1, 26, 26.1, 26, 26.1, 25.2, 25.7, 25.7, 25.7, 25.7), (24.2, 25, 26, 26.1, 26.1, 26.1, 26.1, 26.1, 26.2, 26.2, 26.3, 26.3, 26, 25.8), (24.6, 25.6, 26.1, 26.2, 26.2, 26.2, 26.2, 26.2, 26.2, 26.3, 26.3, 26.3, 26.4, 26), (25, 25.4, 26.1, 26.3, 26.3, 26.2, 26.2, 26.2, 26.3, 26.4, 26.4, 26.2, 26.2, 26), (25.5, 25.8, 26.2, 26.2, 26.1, 26, 26.1, 26.2, 26.3, 26.3, 26.3, 26.3, 26.2, 26.1), (26, 26, 26.1, 26.1, 26.2, 26.1, 26, 26.1, 26.3, 26.5, 26.7, 26.5, 26.3, 26.5)))


def j_facade(s, b, zb, ze, zf, x1=3.05, haut=1.):                    # la façade photographiée du bras est : trois travées entre des piles plates, portail en plein cintre, rose, meurtrière, croix
    f = [s.baie("an_cintre", e * (x1 + b) / 2, zb + 5.9, 0, 1., .82) for e in (1, -1)]; R = rose(s, zb + 8.5, 1.25, 10, .4, GRIS_C); m = rect(-.24, .24, ze + 1.7, ze + 4.); K = contour(1.2, zb + .55, zb + 3., zb + 4.2, .75, 6); P = [(x, max(z, zb)) for x, z in K]
    s.mur([(-b, zb)] + P[::-1] + [(b, zb), (b, ze), (0, zf), (-b, ze)], f + [R, m], GRIS); s.mur(m, (), NOIR, "orne", .3);
    for d, y, g in ((.75, 0, .45), (.45, .3, .25), (.2, .6, 0)): s.ruban(contour(1.2, zb + .55, zb + 3., zb + 4.2, d, 6), y, contour(1.2, zb + .55, zb + 3., zb + 4.2, g, 6), y + .3, GRIS_C, "orne")
    k = contour(1.2, zb + .55, zb + 3., zb + 4.2, 0, 6); s.mur([p for p in k if p[1] >= zb + 3.] , (), GRIS_C, "tuffeau", .9); s.mur(rect(-1.2, 1.2, zb + .55, zb + 3.), (), ROUGE, "bois", .9); s.boite((0, .85, zb + .55), (.08, .08, 2.45), ROUGE * .5, "bois"); [s.nervure([(e * 1.45, zb + .5), (e * 1.45, zb + 3.)], .3, 0, .2, GRIS_C) for e in (1, -1)]; s.nervure(arc(1.2, zb + 3., zb + 4.2, 1.05, 6), .3, 0, .14, GRIS_C); s.boite((0, -.5, zb), (4.4, 1.5, .55), GRIS_S, "orne", dessous=False)
    for e in (1, -1): massif(s, [(zb, None), (ze - .6, rect(e * x1 - .45, e * x1 + .45, -.45, .1))], (), GRIS_C); massif(s, [(zb, None), (ze - .4, rect(e * (b - .5) - .5, e * (b - .5) + .5, -.45, .1))], (), GRIS_C)
    for z in (zb + 6.2, zb + 8.1, ze - .6): s.bandeau(-b, b, z, .1, .24, col=GRIS_C) if z > ze - 1 else [s.bandeau(x, y, z, .06, .2, col=GRIS_C) for x, y in ((-b, -x1 - .5), (x1 + .5, b))]
    for z, l in ((ze + 1.2, .9), (ze + 4.4, .5)): h = b * (1 - (z - ze) / (zf - ze)) - .4; s.bandeau(-h, h, z, .06, .2, col=GRIS_C)


def j_pignon(s, b, ze, zf, croix=1.6):                               # rampants de pierre débordant le toit, croix large
    for e in (1, -1): V = [(e * (b + .15), y, ze) for y in (-.12, .75)] + [(0, y, zf) for y in (-.12, .75)] + [(e * (b + .15), y, ze - 1.) for y in (-.12, .75)] + [(0, y, zf - 1.) for y in (-.12, .75)]; F = [(0, 2, 3, 1), (4, 6, 2, 0), (1, 3, 7, 5), (0, 1, 5, 4)]; s.faces(V, F if e < 0 else [f[::-1] for f in F], GRIS_C, "orne")
    if croix: s.boite((0, .3, zf - .1), (.45, .4, croix), GRIS_C, "orne", dessous=False); s.boite((0, .3, zf - .1 + croix * .5), (croix * .95, .36, .42), GRIS_C, "orne")


def joies():
    s = Bat("notre_dame_toutes_joies", -387.591, 1756.479, 264.662, SOL_J); zf, w, ut = 43.95, 9.75, 26.9; zb = 25.3
    # -- grands toits : nef à égout relevé, transept, chœur, abside en demi-cône
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans()
        s.pan([(19.3, 9.7, 34.1), (-22.6, 9.7, 34.1), (-22.6, 8.2, 35.45), (19.3, 8.2, 35.45)]); s.pan([(19.3, 10.35, 33.9), (-22.6, 10.35, 33.9), (-22.6, 9.7, 34.1), (19.3, 9.7, 34.1)]); s.pan([(19.3, 8.2, 35.45), (-22.6, 8.2, 35.45), (-22.6, 0, zf), (ut, 0, zf), (ut - 7.55, 7.19, 36.5)]); s.pan([(37.1, 7.5, 36.5), (ut + 7.55, 7.5, 36.5), (ut, 0, zf), (37.1, 0, zf)])
        for g in (1, -1): V = [(ut + g * 7.55, 10.4, 36.5), (ut, 10.4, zf), (ut, 0, zf), (ut + g * 7.55, 7.5 if g > 0 else 7.19, 36.5)]; s.pan(V if g > 0 else V[::-1])
        # -- nef : sept travées de baies jumelles en plein cintre entre des contreforts plats
        U = np.linspace(-22.65, 19.4, 8)
        for a, b in zip(U, U[1:]):
            L, c = b - a, (a + b) / 2
            if a < -20 or (e < 0 and b > 19): J = lambda: ()
            else: J = lambda: [s.baie("an_cintre", x, 29.6, 0, 1.05, 1.05) for x in (-.95, .95)]
            s.face(c, w, "n"); s.mur(rect(-L / 2, L / 2, zb, 33.8), J(), GRIS); s.bandeau(-L / 2, L / 2, 33.6, .3, .4, col=GRIS_C); s.bandeau(-L / 2, L / 2, 29., .08, .22, col=GRIS_C); s.bandeau(-L / 2, L / 2, 32.7, .06, .2, col=GRIS_C); s.fin()
        for u in U[2:-1]: massif(s, [(zb, None), (32.4, rect(u - .45, u + .45, 9.6, 10.3))], (), GRIS_C)
        P = rect(.5, 4., 9.6, 10.7); s.etages([(zb, P), (29.5, P)], GRIS); s.dalle([(*p, 29.5) for p in P], ZINC, "zinc")
        # -- bras du transept
        s.face(ut, 10.55, "n"); j_facade(s, 7.6, 25.6 if e > 0 else 24.8, 36.6, 44.1); s.dans(); j_pignon(s, 7.6, 37.3, 44.8, 1.5); s.fin(); s.fin()
        for u, w_ in ((ut - 7.5, "o"), (ut + 7.5, "e")): s.face(u, 9.05, w_); s.mur(rect(-1.55, 1.55, zb, 36.4), [s.baie("an_cintre", 0, 31., 0, .8, 1.)], GRIS); s.bandeau(-1.55, 1.55, 36.45, .2, .4, col=GRIS_C); s.fin()
        s.face((ut + 7.5 + 37.1) / 2, 7.5, "n"); s.mur(rect(-1.4, 1.4, zb, 36.4), [s.baie("an_cintre", 0, 31., 0, .8, 1.)], GRIS); s.bandeau(-1.4, 1.4, 36.45, .2, .4, col=GRIS_C); s.fin()
        s.fin()
    s.poutre((-22.6, 0, zf + .02), (37.1, 0, zf + .02), .22, ZINC, "zinc"); s.poutre((ut, -10.4, zf + .02), (ut, 10.4, zf + .02), .22, ZINC, "zinc")
    s.face(37.2, 0, "e"); s.mur([(-7.5, zb), (7.5, zb), (7.5, 36.6), (0, 44.1), (-7.5, 36.6)], (), GRIS); s.dans((0, -.05, 0)); j_pignon(s, 7.5, 37.3, 44.7, 1.); s.fin(); s.fin()
    n = 16; r = 3.75; A = [(37.2 + r * cos(t), r * sin(t)) for t in np.linspace(-pi / 2, pi / 2, n + 1)]; s.lame([(*p, zb) for p in A], [(*p, 37.35) for p in A], GRIS, "tuffeau", True); pyramide(s, [(37.2 + 4. * cos(t), 4. * sin(t)) for t in np.linspace(-pi / 2, pi / 2, n + 1)], 37.45, (37.2, 0, 41.1)); C.ceinture(s, A, 37.45, ((0, -.6), (.12, -.5), (.26, -.1), (.26, 0)), GRIS_C, ouvert=True)
    [(s.face(37.2 + (r + .01) * cos(rad(t)), (r + .01) * sin(rad(t)), rad(t)), s.mur(contour(.5, 28.6, 31.2, 31.7, 0, 5), (), G.VERRE, "vitrail", -.03), s.nervure(contour(.5, 28.6, 31.2, 31.7, .08, 5), .16, .02, .14, GRIS_C), s.fin()) for t in (-52, 0, 52)]
    for z in (32.3, 34., 35.25): C.ceinture(s, A, z, ((0, -.2), (.1, -.14), (.1, 0), (0, .06)), GRIS_C, ouvert=True)
    # -- façade nord et son porche ; jamais photographiée d'ici : même dessin que le bras est
    s.face(-22.65, 0, "o"); s.mur([(-w, zb - .8), (w, zb - .8), (w, 34.), (0, 44.), (-w, 34.)], [s.baie("an_cintre", x, 30.4, 0, 1.1, 1.15) for x in (-6.4, 6.4)] + [s.baie("an_cintre", x, 38.3, 0, .9, 1.) for x in (-1.5, 0, 1.5)], GRIS); [s.bandeau(-l, l, z, .08, .24, col=GRIS_C) for z, l in ((34., 9.7), (37.9, 5.6), (42., 1.8))]; j_pignon(s, 9.8, 34.9, 44.7, 1.); s.fin()
    s.face(-24.3, 0, "o"); K = contour(1.4, zb - .2, 29.2, 30.6, .8, 7); s.mur([(-3., zb - .8), (K[-1][0], zb - .8)] + K[::-1] + [(K[0][0], zb - .8), (3., zb - .8), (3., 35.), (0, 37.7), (-3., 35.)], (), GRIS); s.ruban(K, 0, contour(1.4, zb - .2, 29.2, 30.6, 0, 7), 1., GRIS_C, "orne"); k = contour(1.4, zb - .2, 29.2, 30.6, 0, 7); s.mur(k, (), ROUGE, "bois", 1.); s.boite((0, .95, zb - .2), (.08, .08, 4.), ROUGE * .5, "bois"); j_pignon(s, 3., 35.3, 38., 0); s.fin(); deux_pans(s, -24.2, -22.6, 3.05, 35., 37.7); [s.faces([(-24.3, e * 3., zb - .8), (-22.6, e * 3., zb - .8), (-22.6, e * 3., 35.), (-24.3, e * 3., 35.)], [(0, 1, 2, 3)[::-e]], GRIS, "tuffeau") for e in (1, -1)]
    # -- les deux tours rondes et leurs passages : à l'est un disque incliné, à l'ouest un anneau ouvert
    def rond(c, r, zt, col=GRIS, n=32): K = [(c[0] + r * cos(t), c[1] + r * sin(t)) for t in np.linspace(0, 2 * pi, n + 1)]; s.lame([(*p, G.pied(s, *K)) for p in K], [(*p, zt(p[1])) for p in K], col, "tuffeau", True); return K[:-1]
    zt = lambda v: 38.32 - (v - 12.5) * .137; c = (-19., 16.25); K = rond(c, 3.65, lambda v: zt(v) - .35); Q = [(c[0] + 3.95 * cos(t), c[1] + 3.95 * sin(t)) for t in np.linspace(0, 2 * pi, 33)]; s.lame([(*p, zt(p[1]) - .4) for p in Q], [(*p, zt(p[1])) for p in Q], GRIS_C, "orne", True); s.dalle([(*p, zt(p[1])) for p in Q[:-1]], ZINC, "zinc"); s.faces([(*p, zt(p[1]) - .4) for p in Q[:-1]], [tuple(range(32))[::-1]], GRIS_S, "orne")
    c = (-19.2, -15.6); K = rond(c, 2.65, lambda v: 34.); s.dans((*c, 0)); s.tour([(2.65, 34.), (2.8, 34.05), (2.8, 34.4), (2.1, 34.45), (2.1, 33.4)], 32, GRIS_C, "orne", rond=False); s.tour([(2.1, 33.5), (.35, 34.6), (.3, 36.9), (0, 37.1)], 16, GRIS_S, "orne"); s.fin()
    for v0, v1, u, l, z0, z1 in ((9.7, 13., -19.05, 2.35, 34., 35.5), (-13.6, -9.7, -19.3, 2.2, 30., 31.5)):
        s.dans((u, 0, 0), pi / 2); deux_pans(s, v0, v1, l + .15, z0, z1); [s.faces([(v0, e * l, zb - .6), (v1, e * l, zb - .6), (v1, e * l, z0), (v0, e * l, z0)], [(0, 1, 2, 3)[::-e]], GRIS, "tuffeau") for e in (1, -1)]; s.fin()
    # -- sacristie en équerre, à l'ouest du chœur
    ds = -12.65; P = rect(ut - 3.1, 42.8, -15.8, -9.5); murs(s, P, None, 29.4, GRIS, J=lambda k, L: [s.baie("an_large", x, 27., 0, .8, 1.) for x in np.arange(-L + 1.6, L - 1., 2.6)] if k == 0 else ()); deux_pans(s, ut, 42.9, 3.3, 29.4, 32.45, c=ds); s.dans((42.8, ds, 0), pi / 2); s.mur([(-3.2, 29.3), (3.2, 29.3), (0, 32.4)], (), GRIS); s.fin()
    Q = rect(ut - 3.1, ut + 3.1, -18.2, -10.4); murs(s, Q, None, 29.4, GRIS, J=lambda k, L: [s.baie("an_large", x, 27., 0, .8, 1.) for x in (-1.5, 1.5)] if k == 0 else ()); s.dans((ut, 0, 0), pi / 2); deux_pans(s, -18.4, -10.4, 3.35, 29.4, 32.45); s.fin(); s.face(ut, -18.2, "s"); s.mur([(-3.1, 29.3), (3.1, 29.3), (0, 32.35)], (), GRIS); s.fin(); return s


# ---- Saint-Pasquier : origine dans l'axe de la nef, u de la façade (nord) vers l'abside (sud), v vers l'est
SOL_Q = G.sol((-20, -14.2, -8.5, -2.8, 3, 8.8, 14.5, 20.2, 26), (-18, -12, -6, 0, 6, 12), ((21.3, 21.2, 21.4, 21.8, 22.1, 22.4, 22.4, 22.5, 22.7), (21, 21.2, 21.5, 21.9, 22.3, 22.4, 22.4, 22.4, 22.5), (20.8, 21.3, 21.6, 21.6, 22, 22.2, 22.3, 22.2, 22.3), (20.6, 21.3, 21.3, 21.3, 21.6, 21.8, 22, 22.1, 22.1), (20.4, 21.3, 20.9, 20.9, 21.1, 21.2, 21.4, 21.9, 21.9), (20.3, 20.4, 20.6, 20.7, 20.7, 20.8, 21, 21.1, 21.4)))


def pasquier():
    s = Bat("saint_pasquier", 214.779, 2542.107, 260.491, SOL_Q); zf, k = 37.92, .885; z = lambda v: zf - k * abs(v); zb = 20.2; ENR, PIE = CREME, T_SALE
    deux_pans(s, -14.5, 2.9, 9.05, z(9.05), zf); deux_pans(s, 2.9, 11.6, 5.7, z(5.7), zf); K = [(11.6 + 4.9 * cos(t), 5.7 * sin(t), z(5.7) + .7 * cos(t)) for t in np.linspace(-pi / 2, pi / 2, 15)]; [s.pan([a, b, (11.6, 0, zf)]) for a, b in zip(K, K[1:])]; H = [(11.3, -5.35)] + [(11.6 + 4.5 * cos(rad(t)), 5.35 * sin(rad(t))) for t in np.linspace(-90, 90, 9)] + [(11.3, 5.35)]
    murs(s, H, None, 33.1, ENR, "peint", J=lambda q, L: [s.baie("an_lancette", 0, 26.4, 0, 1., 1.1)] if q in (3, 4, 5) else (), ferme=False)
    for e in (1, -1):
        s.miroir(0) if e < 0 else s.dans(); U = (-14.9, -10.2, -5.8, -1.4, 2.9)
        for a, b in zip(U, U[1:]): L, c = b - a, (a + b) / 2; s.face(c, 8.6, "n"); zp = G.pied(s, (a, 8.6 * e), (b, 8.6 * e)); s.mur(rect(-L / 2, L / 2, zp, 30.1), [s.baie("an_lancette", x, 23.6, 0, 1.05, 1.15) for x in (-.95, .95)] if e > 0 or a > -5.9 else (), ENR, "peint"); s.bandeau(-L / 2, L / 2, 30., .2, .4, col=PIE); s.fin()
        for u in U[1 if e > 0 else 3:]: massif(s, [(zb, None), (26., rect(u - .4, u + .4, 8.5, 9.5)), (28.8, rect(u - .35, u + .35, 8.5, 9.1))], (26.1,), PIE)
        # -- terrasses au flanc du chœur : bas-côté plat à 30 m, mur haut du chœur
        P = rect(2.9, 11.3, 5.2, 8.6); s.dalle([(*p, 30.) for p in P], G.PLOMB, "plomb"); s.face(7.1, 8.6, "n"); zp = G.pied(s, (3., 8.6 * e), (11., 8.6 * e)); s.mur(rect(-4.2, 4.2, zp, 30.35), [s.baie("an_lancette", x, 23.6, 0, 1.05, 1.) for x in (-2.4, 0, 2.4)], ENR, "peint"); s.bandeau(-4.2, 4.2, 30.3, .15, .3, col=PIE); s.fin(); s.face(11.3, 6.9, "e"); s.mur(rect(-1.7, 1.7, zb, 30.35), (), ENR, "peint"); s.fin()
        s.face(7.2, 5.3, "n"); s.mur(rect(-4.4, 4.4, 29.8, z(5.3)), [], ENR, "peint"); s.fin(); s.faces([(2.9, 5.2, 29.9), (2.9, 8.6, 29.9), (2.9, 8.6, z(8.6) - .05), (2.9, 5.2, z(5.2) - .05)], [(0, 1, 2, 3)], ENR, "peint"); s.fin()
    # -- façade : pignon, trois portes, baie haute, piédroits ; clocher carré à cheval sur le faîte
    s.face(-14.9, 0, "o"); J = [s.baie("an_lancette", x, 26.2, 0, 1.2, h) for x, h in ((-3., 1.), (3., 1.))]; portail(s, -8.7, 8.7, zb, 25., 21.4, 1.1, 23.2, 24.4, 22.8, .8, .55, 2, porte=BOIS, col=T_SALE); s.mur([(-8.7, 25.), (8.7, 25.), (8.7, z(8.7) + .3), (0, zf + .3), (-8.7, z(8.7) + .3)], J, ENR, "peint"); s.nervure([(-8.8, z(8.8) + .3), (0, zf + .35), (8.8, z(8.8) + .3)], .4, 0, .2, PIE); s.bandeau(-8.7, 8.7, 25.2, .12, .3, col=PIE); s.fin(); [s.pan([(-15., e * 8.8, z(8.8) + .35), (-14.4, e * 8.8, z(8.8) + .35), (-14.4, 0, zf + .35), (-15., 0, zf + .35)][::-e], PIE, "orne") for e in (1, -1)]
    [massif(s, [(zb, None), (30., rect(-15.7, -14.8, v - .5, v + .5)), (35.2, rect(-15.35, -14.5, v - .45, v + .45))], (30.1,), PIE) for v in (-4.6, 4.6)]; [s.pinacle(-14.9, v, 35.1, 1., .75) for v in (-4.6, 4.6)]
    q = lambda r: rect(-14.05 - r, -14.05 + r, -r, r); Q = q(1.6); s.etages([(24.9, rect(-15.65, -14.6, -1.6, 1.6)), (37., rect(-15.65, -14.6, -1.6, 1.6))], PIE, "tuffeau"); murs(s, Q, 34.5, 42., PIE, J=lambda k, L: [s.baie("an_abat", x, 38.6, 0, .72, .62) for x in (-.72, .72)]); s.larmier(Q, 38.2, .14, .3); s.larmier(Q, 42.1, .2, .4, fin=True)
    pyramide(s, [tuple(p) for p in decale(Q, .1)], 42.1, (-14.05, 0, 45.7)); [s.pinacle(-14.05 + x * 1.35, y * 1.35, 42., 1., .55) for x in (-1, 1) for y in (-1, 1)]; croix_fer(s, -14.05, 0, 45.4, 46.)
    # -- chapelle au sud-est, à deux versants, coupée en biais ; aile basse à croupe au nord-ouest
    zc = lambda v: 29.6 - .8 * abs(v - 5.45); N, S_ = lambda v: 21.9 - (9.1 - v) * .42, 8.6; P = [(11.3, 2.2), (N(2.2), 2.2), (N(S_), S_), (11.3, S_)]; murs(s, P, None, 26.7, ENR, "peint", J=lambda q, L: [s.baie("an_lancette", x, 22.8, 0, .9, .75) for x in np.arange(-L + 1.3, L - 1., 2.5)] if q == 2 else (), ferme=False, corniche=.15)
    s.pan([(11., 9.2, zc(9.2)), (11., 5.45, 29.6), (N(5.45) + .1, 5.45, 29.6), (N(9.2) + .1, 9.2, zc(9.2))]); s.pan([(11., 5.45, 29.6), (11., 2., zc(2.)), (N(2.) + .1, 2., zc(2.)), (N(5.45) + .1, 5.45, 29.6)]); s.faces([(N(2.2), 2.2, 26.6), (N(S_), S_, 26.6), (N(S_), S_, zc(S_)), (N(5.45), 5.45, 29.5), (N(2.2), 2.2, zc(2.2))], [(0, 1, 2, 3, 4)], ENR, "peint"); s.poutre((11., 5.45, 29.62), (N(5.45), 5.45, 29.62), .18, ZINC, "zinc")
    P = [(-14.6, -8.5), (-7.8, -15.7), (-4.6, -8.5)]; murs(s, P, None, 24.8, ENR, "peint", J=lambda q, L: [s.baie("an_large", x, 22.6, 0, .9, 1.) for x in (-2.2, 1.6)] if q == 0 else [s.baie("an_large", 0, 22.8, 0, .9, 1.)], ferme=False, corniche=.15); a, b, c, f, g = (-14.9, -8.6, 24.95), (-7.8, -16.1, 24.7), (-4.3, -8.6, 25.), (-11., -8.6, 28.5), (-10.8, -13., 28.4); s.pan([a, b, g, f]); s.pan([b, c, f, g]); return s


# ---- la mosquée Assalam : origine sous la coupole, u vers l'est-sud-est (la qibla), v vers le nord-est
SOL_M = G.sol((-32, -25.5, -19, -12.5, -6, .5, 7, 13.5, 20), (-32, -25.5, -19, -12.5, -6, .5, 7, 13.5, 20), ((9.8, 9.7, 8.6, 8.7, 8.6, 8.6, 8.6, 8.1, 7.5), (9.7, 8.6, 8.8, 8.7, 8.7, 8.7, 8.6, 8.6, 8.4), (8.5, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.5, 8.5), (8.7, 8.7, 8.6, 8.6, 8.7, 8.7, 8.7, 8.6, 8.4), (8.7, 8.7, 8.6, 8.7, 8.7, 8.7, 8.7, 8.7, 8.6), (8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.6), (8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.5), (8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.7, 8.5), (8.7, 8.7, 8.7, 8.7, 8.7, 8.8, 8.7, 8.6, 8.4)))


def terrasse(s, P, zt, za, J=None, z0=None, ep=.3, ferme=True, toit=TERR):   # volume blanc à toit plat : murs percés jusqu'à l'acrotère za, terrasse à zt
    P = [tuple(p) for p in P]; I = [tuple(p) for p in decale(P, -ep)]; murs(s, P, z0, za, BLANC, "peint", J, ferme); s.lame([(*p, za) for p in P + P[:1]], [(*p, za) for p in I + I[:1]], BLANC_S, "peint"); s.lame([(*p, za) for p in I + I[:1]], [(*p, zt) for p in I + I[:1]], BLANC * .95, "peint"); s.dalle([(*p, zt) for p in I], toit, "beton")


def mosquee():
    s = Bat("mosquee_assalam", 3761., 1342., -23., SOL_M); pas = lambda nom, L, z, e, m=1.2, sx=1., sz=1.: [s.baie(nom, x, z, 0, sx, sz) for x in np.linspace(-L + m, L - m, max(1, round(2 * (L - m) / e) + 1))]
    P = [(-27.5, -4.4), (-4.7, -26.7), (10.1, -13.1), (10.1, -9.4), (-9.6, -9.4), (-9.6, 10.3), (-5.6, 10.3), (-5.6, 17.6)]; terrasse(s, P, 16.2, 16.75, lambda k, L: pas("an_arche", L, 9.4, 2.7) + pas("an_bande", L, 13., 2.7, sz=.75) if k in (0, 1, 7) else pas("an_bande", L, 13., 2.4, sz=.75) if k == 2 else ())
    q = rect(-9.75, 9.95, -9.5, 10.3); terrasse(s, q, 18.02, 18.88, lambda k, L: pas("an_bande", L, 14.7, 2.1, sz=.95) if k == 1 else (), 12.5)
    # -- coupole : calotte de 6,3 m de rayon, haute de 4,2 m, sur un tambour bas ; épi
    s.dans((.2, .35, 0)); s.tour([(6.45, 18.), (6.45, 18.45), (6.25, 18.5)], 40, BLANC_S, "peint", rond=False); R, zc = 6.75, 15.93; s.tour([(R * cos(t), zc + R * sin(t)) for t in np.linspace(math.asin(2.55 / R), pi / 2, 12)], 40, BLANC, "peint"); s.tour([(.06, 22.6), (.2, 22.85), (.05, 23.), (.13, 23.12), (0, 23.4)], 8, G.CUIVRE, "cuivre"); s.fin()
    # -- salle basse, mihrab arrondi, ailes basses nord-est et sud-ouest, porche
    terrasse(s, rect(9.9, 13.3, -9.8, 9.9), 13.42, 14.4, lambda k, L: pas("an_bande", L, 9.6, 2.4, 1.5) if k == 1 else pas("an_bande", L, 9.6, 1.6, .8) if k in (0, 2) else ())
    A = [(13.2, -4.35), (15.4, -4.3), (16., -2.5), (16.3, 0), (16., 2.5), (15.4, 4.4), (13.2, 4.45)]; terrasse(s, A, 12.8, 13.8, lambda k, L: pas("an_bande", L, 9.6, 1.3, .7) if k in (1, 2, 3, 4) else ())
    terrasse(s, rect(-5.5, 9.9, 10.2, 13.6), 13.02, 14.4, lambda k, L: pas("an_bande", L, 9.6, 2.5) if k in (1, 2) else ()); terrasse(s, rect(-2., 9.9, -12.6, -9.4), 13.02, 13.4, lambda k, L: (), 12.)
    [s.poutre(a, b, .3, BLANC, "peint", h=.5) for a, b in (((-5.4, 18.4, 14.1), (-2.1, 18.4, 14.1)), ((-2.1, 13.6, 14.1), (-2.1, 18.5, 14.1)))]; [s.boite((u, v, 8.3), (.4, .4, 5.7), BLANC, "peint", dessous=False) for u, v in ((-5.3, 18.3), (-2.2, 18.3), (-2.2, 15.9))]
    # -- sur la terrasse : trois lanterneaux vitrés à dessus bombé, le grand en biais au sud
    for u, v, g, l, w, z0, z1 in ((-7.9, -18.1, -45., 4.3, 1.7, 16.95, 17.42), (-11.4, -2.75, 90., 1.3, 1., 16.75, 17.08), (-11.4, 2.75, 90., 1.3, 1., 16.75, 17.08)):
        s.dans((u, v, 0), rad(g)); murs(s, rect(-l, l, -w, w), 16.1, z0, BLANC, "peint"); K = [(w * cos(t), z0 + (z1 - z0) * sin(t)) for t in np.linspace(0, pi, 7)]; [s.faces([(-l, a[0], a[1]), (l, a[0], a[1]), (l, b[0], b[1]), (-l, b[0], b[1])], [(3, 2, 1, 0)], VIT, "verre") for a, b in zip(K, K[1:])]; s.faces([(l, *p) for p in K], [tuple(range(7))], BLANC, "peint"); s.faces([(-l, *p) for p in K], [tuple(range(7))[::-1]], BLANC, "peint"); s.fin()
    # -- minaret : lame blanche de 3,5 m sur 0,7 m à l'angle sud, couronnée d'une seconde lame biaise
    s.dans((-3.35, -26.3, 0), rad(73.)); s.etages([(8.1, rect(-1.75, 1.75, -.38, .38)), (21.7, rect(-1.75, 1.75, -.38, .38))], BLANC, "peint", (False, True)); K = rect(-1.55, .55, -.2, .2); s.etages([(21.65, K), (24.9, K)], BLANC, "peint"); V = [(-1.55, -.2, 25.75), (.55, -.2, 24.95), (.55, .2, 24.95), (-1.55, .2, 25.75)]; s.lame([(*p, 24.9) for p in K + K[:1]], V + V[:1], BLANC, "peint"); s.pan(V, BLANC_S, "peint"); [s.boite((0, -y * .385, 12.), (1.2, .03, 8.), BLANC_S, "peint", dessous=False) for y in (1, -1)]; s.fin()
    return s


# ---- la cheminée de la Manufacture
def cheminee():
    s = Bat("cheminee_manufacture", 2393.95, 1459.5, 0., G.sol((-6, 0, 6), (-6, 0, 6), ((8.4, 8.5, 8.5), (8.4, 8.6, 8.5), (8.4, 8.5, 8.5)))); n = 24; F = [(1.5, 8.), (1.42, 12.5), (1.28, 20.), (1.12, 32.), (1.05, 40.1)]
    s.tour(F, n, BRIQUE, "brique"); s.tour([(1.05, 40.1), (1.16, 40.35), (1.16, 40.6), (1.08, 40.7), (1.08, 41.5), (1.22, 41.75), (1.22, 42.2), (.8, 42.2), (.8, 41.)], n, BRIQUE * .9, "brique", rond=False); s.dalle([(*p, 41.) for p in poly(0, 0, .85, 12)], NOIR, "orne"); R = lambda z: np.interp(z, [q[1] for q in F], [q[0] for q in F])
    [s.tour([(R(z), z), (R(z) + .04, z + .02), (R(z) + .04, z + .1), (R(z), z + .12)], n, NOIR * 1.6, "orne", rond=False) for z in np.arange(16., 40., 4.8)]; return s


# ---- sortie
FAIRE = dict(donatien=donatien, aides=aides, felix=felix, joies=joies, pasquier=pasquier, mosquee=mosquee, cheminee=cheminee); BAT = "BATIMENT0000000"
NOM = " Nom : BD TOPO, zones d'activité ou d'intérêt."; RUE = " Aucune photo de rue libre n'était disponible."
FICHE = {                                                            # bâtiments de la BD TOPO remplacés, sources, et ce qui est supposé
    "basilique_saint_donatien": dict(masque=[BAT + "303969" + k for k in ("722", "723", "724")], source="Position, toits, tours et leur couronnement, étages du chevet, arcs-boutants, tourelles et pignons du transept : LiDAR HD 2024. Clarté de la pierre : photo aérienne IGN. Supposé, non mesuré : portails, roses, dessin de toutes les baies, sculptures ; nombre de fenêtres par travée ; bas des murs du flanc droit, que le vol n'a pas vu, repris du flanc gauche." + RUE + NOM),
    "notre_dame_toutes_aides": dict(masque=[BAT + "303976517"], source="Position, toits, clocher et ses étages, flèche à couronnes, porche, pinacles, abside : LiDAR HD 2024. Supposé, non mesuré : dessin des baies et du portail, sculptures, teinte et matière des murs ; toits des sacristies, simplifiés." + RUE + NOM),
    "saint_felix": dict(masque=[BAT + "302946920"], source="Position, toits, terrasses des bas-côtés, étages du clocher, pinacles et flèche : LiDAR HD 2024 (la flèche n'a reçu que quelques dizaines de points). Supposé, non mesuré : dessin des baies et du portail, sculptures, teinte des murs." + RUE + NOM),
    "notre_dame_toutes_joies": dict(masque=[BAT + "302935033"], source="Position, toits, pignons et croix, abside, tours rondes, sacristie : LiDAR HD 2024. Façade du bras est (portail, rose, piles, meurtrière, pierre grise) : photos de rue Panoramax (Etalab 2.0). Supposé, non mesuré : façade nord et bras ouest, dessinés d'après le bras est ; baies de la nef, du chœur et des tours." + NOM),
    "saint_pasquier": dict(masque=[BAT + "302935925"], source="Position, toits, clocheton, abside, chapelle et aile basse : LiDAR HD 2024. Supposé, non mesuré : toutes les baies et la porte, teinte et matière des murs ; terrasses au flanc du chœur, connues par peu de points." + RUE + NOM),
    "mosquee_assalam": dict(masque=[BAT + "327821924"], source="Position, terrasses, coupole, lanterneaux, abside de la salle basse et hauteur du minaret : LiDAR HD 2024. Blancheur : photo aérienne IGN. Supposé, non mesuré : toutes les ouvertures ; fût du minaret sous 21 m, prolongé jusqu'au sol à l'aplomb du sommet mesuré." + RUE + NOM),
    "cheminee_manufacture": dict(masque=[], source="Position, hauteur et diamètre : LiDAR HD 2024. Supposé, non mesuré : brique, cerclages et couronnement. Nature : BD TOPO, constructions ponctuelles (« cheminée ») ; nom d'usage, d'après la bibliothèque de la Manufacture voisine (BD TOPO)."),
}

if __name__ == "__main__":
    t0 = time.time(); voulu = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); mats = G.matieres(); N = {}
    for k, f in FAIRE.items():
        if not voulu or k in voulu or "tout" in voulu: s = f().elague(); N[s.nom] = (s.pose(mats), s); print("   ", s.nom, N[s.nom][0], f"{time.time() - t0:.0f} s", flush=True)
    P = {m: MODELES[m](m).pose(mats) for m in dict.fromkeys(n for _, n in COPIES)}; total = {e: t + sum(len(M) * P[m] for (q, m), M in COPIES.items() if q == e) for e, (t, _) in N.items()}
    f = D + "emblemes_anneau.glb" if not voulu else os.environ.get("TMPDIR", "/tmp") + "/anneau_essai.glb"
    if os.environ.get("ANNEAU_BLEND"):                               # contrôle : la scène complète, copies comprises
        import mathutils as mu
        for (e, m), L in COPIES.items():
            for M in L: o = bpy.data.objects.new(f"c_{e}_{m}", bpy.data.objects[m].data); o.matrix_world = mu.Matrix(M.tolist()); bpy.context.scene.collection.objects.link(o)
        for m in P: bpy.data.objects[m].hide_render = True
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ["ANNEAU_BLEND"]); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith("c_")]
        for m in P: bpy.data.objects[m].hide_render = False
    bpy.ops.export_scene.gltf(filepath=f, export_format="GLB", export_yup=True, export_normals=True, export_texcoords=True, export_image_format="AUTO", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False); n = B.tasse(f); G.copies(f)
    if not voulu:
        J = {"origine": [354500, 6688350], "emblemes": [dict(nom=k, x=round(s.o[0], 2), y=round(s.o[1], 2), azimut=round(math.degrees(s.az), 2), triangles=total[k], **FICHE[k]) for k, (_, s) in N.items()]}
        J["masque"] = sorted(c for e in J["emblemes"] for c in e["masque"]); json.dump(J, open(D + "emblemes_anneau.json", "w"), ensure_ascii=False, indent=1)
    print("UNIQUES", {k: v[0] for k, v in N.items()}, "MODÈLES", {m: (P[m], sum(len(M) for (_, q), M in COPIES.items() if q == m)) for m in P}, "\nTRIANGLES", total, sum(total.values()), "SOMMETS", n, f"· {f} {os.path.getsize(f) / 1e6:.2f} Mo · {time.time() - t0:.0f} s")
