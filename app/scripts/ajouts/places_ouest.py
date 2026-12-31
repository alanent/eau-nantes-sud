"""Chantier « places_ouest » : place Royale, place Graslin, cours Cambronne, place du Commerce et place de la Bourse, comme on les voit à pied.
    .venv/bin/python -I app/scripts/ajouts/places_ouest.py     écrit app/site/jumeau/couches/ajouts/places_ouest.json (dessin : app/site/jumeau/ajouts/places_ouest.js)
Sources : LiDAR HD de l'IGN (places et hauteurs), OpenStreetMap (contours), photos de rue Panoramax de 2025 et 2026 (formes et teintes ; les bornes sont placées par recoupement de deux ou trois photos, à 1 m près).
Chaque objet : [genre, x, y, altitude, cap en degrés (0 = est, 90 = nord), mesures…]. Preuve, dans la fiche : m = mesuré, p = d'après photo, s = supposé. Le sol repeint est dans cartes/jumeau/places_sol_ouest.py."""
import sys, math, importlib.util as iu; sys.dont_write_bytecode = True; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
_s = iu.spec_from_file_location("jm", "app/scripts/jumeau_mobilier.py"); JM = iu.module_from_spec(_s); _s.loader.exec_module(JM); JM.G = {}; _h = {}


def page(x, y):
    """Altitude du sol tel que la page le dessine."""
    n = carre(x, y)
    if n not in _h: _h[n] = JM.hauteurs(n)
    o, h = _h[n]; return float(h(x + O[0] - o[0], y + O[1] - o[1])[0])


Q = []; deg = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); mil = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); r2 = lambda v: round(float(v), 2)
def met(genre, x, y, cap=0, *m, z=None): Q.append([genre, r2(x), r2(y), r2(page(x, y) if z is None else z), round(cap, 1) + 0, *m])
def segs(P): return list(zip(P, P[1:]))
def local(P, c, cap): a = math.radians(cap); return [[r2((x - c[0]) * math.cos(a) + (y - c[1]) * math.sin(a)), r2((x - c[0]) * math.sin(a) - (y - c[1]) * math.cos(a))] for x, y in P]      # avant, droite
def serre(P, pas=2.): return [((a[0] + (b[0] - a[0]) * k / n), (a[1] + (b[1] - a[1]) * k / n)) for a, b in segs(P) for n in [max(1, round(math.dist(a, b) / pas))] for k in range(n)]
def drape(genre, P, *m):
    """Une plaque posée sur le sol : ses bords suivent la pente."""
    import shapely; p = shapely.Polygon(P); x0, y0, x1, y1 = p.bounds; X, Y = (v.ravel() for v in np.meshgrid(np.arange(x0, x1 + .4, .4), np.arange(y0, y1 + .4, .4))); k = shapely.contains_xy(p.buffer(.3), X, Y); X, Y = X[k], Y[k]; Z = np.array([page(a, b) for a, b in zip(X, Y)])
    c = p.centroid; A = np.c_[X - c.x, Y - c.y, np.ones(len(X))]; a, b, d = np.linalg.lstsq(A, Z, rcond=None)[0]; h = float((Z - A @ [a, b, d]).max()); print(f"  {genre} {c.x:.0f} {c.y:.0f} : le sol dépasse de {h * 100:.0f} cm la plaque plane, relevée d'autant")
    Q.append([genre, r2(c.x), r2(c.y), r2(d + h), 0, [v for q in P for v in (r2(q[0] - c.x), r2(c.y - q[1]), round(float(a * (q[0] - c.x) + b * (q[1] - c.y)), 3))], *m])
def bande(P, l, teinte):
    """Une bande de dalles posée sur le sol : ses deux bords suivent la pente, point par point."""
    P = serre(P, .6 if teinte == 2 else 1.) + [P[-1]]; x, y = P[len(P) // 2]; z = page(x, y); B_ = []
    for i, q in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; d = math.dist(a, b); n = (-(b[1] - a[1]) / d * l / 2, (b[0] - a[0]) / d * l / 2)
        w = [page(q[0] + t * n[0], q[1] + t * n[1]) for t in np.linspace(1, -1, 9)]; h = max(v - (w[0] + (w[-1] - w[0]) * k / 8) for k, v in enumerate(w))      # de quoi passer au-dessus du sol entre les deux bords
        for s, v in ((1, w[0]), (-1, w[-1])): u = (q[0] + s * n[0], q[1] + s * n[1]); B_ += [r2(u[0] - x), r2(y - u[1]), r2(v + h - z)]
    Q.append(["bande", r2(x), r2(y), r2(z), 0, B_, teinte])
def grille(P, h, mur=0, pointe=1, muret=0):
    for a, b in segs(P):
        n = max(1, round(math.dist(a, b) / 6))
        for k in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in (k, k + 1)]; met("grille", *mil(p, q), deg(p, q), r2(math.dist(p, q)), h, mur, pointe, muret, z=min(page(*p), page(*q)))
def parasols(c, cap, ni, nj, pas, h, teinte, tables=1):
    a = math.radians(cap)
    for i in range(ni):
        for j in range(nj): u, v = (i - (ni - 1) / 2) * pas, (j - (nj - 1) / 2) * pas; met("parasol", c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a), cap, r2(pas * .94), h, teinte, tables)


# ------------------------------------------------------------------ place Royale
C, CAP = (694.35, 960.1), 23.4
marche = [(683.32, 962.4), (688.06, 951.16), (692.61, 949.05), (704.07, 954.02), (705.63, 958.53), (700.89, 969.76), (696.45, 971.46), (685.0, 966.48)]
bas = [(686.46, 961.89), (689.93, 953.68), (693.25, 952.13), (701.63, 955.77), (702.77, 959.06), (699.31, 967.27), (696.06, 968.52), (687.69, 964.88)]
met("royale", *C, CAP, local(marche, C, CAP), local(bas, C, CAP), z=9.1)
V = [(725.1, 963.5), (720.9, 961.6), (715.1, 974.9), (719.4, 976.7)]; met("veranda", *mil(V[0], V[2]), deg(V[1], V[2]), r2(math.dist(V[1], V[2])), r2(math.dist(V[0], V[1])), 4.1, z=8.73)
R = [(710.6, 951.1), (700.7, 975.9), (707.2, 978.5), (717.1, 953.7)]; parasols(mil(R[0], R[2]), deg(R[0], R[1]), 8, 2, 3.4, 2.4, 0)
R = [(715.3, 966.9), (712.4, 973.7), (714.2, 974.5), (717.1, 967.7)]; parasols((718.6, 961.6), deg((720.2, 956.8), (715.1, 965.4)), 3, 1, 3.1, 2.5, 0, 0)
bande([(665.5, 973.), (690., 982.5), (703., 988.)], .4, 1); bande([(703., 988.), (720., 947.5)], .4, 1); bande([(720., 947.5), (702., 940.), (684., 933.)], .4, 1)      # le caniveau sombre entre les pavés et les dalles
# ------------------------------------------------------------------ place Graslin
F = (390.5, 810.9); met("graslin", *F, 0, [[r2(page(F[0] + r * math.cos(t), F[1] + r * math.sin(t)) - page(*F)) for t in np.arange(32) * math.pi / 16] for r in (2.1, 4.15, 5.95, 6.05)])
for i, (x, y) in enumerate([(365.8, 840.5), (364.5, 822.8), (373.5, 809.1), (379.5, 847.7), (383.6, 796.2), (394.4, 794.9), (406.8, 845.6), (405.9, 806.3), (417.4, 819.2), (419.1, 837.5)]): met("bouquet", x, y, 17 * i, 7.9)
for x, y, h in [(368., 839.6, 2.8), (367.1, 824.5, 2.75), (416.8, 835.5, 2.4), (416.4, 831.6, 2.2), (376., 808.4, 2.5), (376.6, 803.0, 2.2), (403.8, 806.2, 2.45), (393.8, 797.1, 2.7), (399.4, 792.5, 2.5)]: met("coupe", x, y, 40 * x % 360, h)
parasols((395.2, 802.2), 8, 4, 2, 3.2, 2.5, 0); parasols((416.4, 823.6), 95, 3, 2, 3.4, 2.5, 1)
# ------------------------------------------------------------------ cours Cambronne
for P in ([(381.0, 764.2), (385.0, 767.6), (381.2, 771.9), (377.3, 768.6)], [(391.4, 752.4), (395.3, 755.7), (391.6, 760.1), (387.6, 756.7)]):
    c = mil(P[0], P[2]); cap = deg(P[0], P[1]); met("massif", *c, cap, r2(math.dist(P[0], P[1])), r2(math.dist(P[1], P[2])), .8)
G = [(374.0, 769.2), (381.1, 760.9), (383.1, 758.5), (385.2, 756.1), (392.3, 747.6)]; m = G[2]; a = math.radians(deg(G[1], G[3])); u = (math.cos(a) * 1.5, math.sin(a) * 1.5); p, q = (m[0] - u[0], m[1] - u[1]), (m[0] + u[0], m[1] + u[1])
grille([G[0], G[1], p], 3.4, muret=.25); grille([q, G[3], G[4]], 3.4, muret=.25); dans = (-u[1], u[0]) if (-u[1]) * -1 + u[0] * -1 > 0 else (u[1], -u[0])      # vers le cours, au sud-ouest
for s in (p, q): grille([s, (s[0] + dans[0], s[1] + dans[1])], 3.4); met("montant", *s, 0, 3.75)
B5 = [(387.35, 766.4), (388.6, 765.0), (390.05, 763.3), (391.5, 761.7), (392.9, 760.0)]
for s in B5: met("borne", *s, 0, .65, 1)
for a_, b_ in segs(B5): met("chaine", *mil(a_, b_), deg(a_, b_), r2(math.dist(a_, b_)))
L = [(225.4, 662.0), (227.5, 659.6), (236.7, 649.1)]; grille(L, 1.3, 1.55, 0); met("pavillon", *mil(L[2], (238.4, 647.0)), deg(L[2], (238.4, 647.0)), 2.7, 3.85); grille([(238.4, 647.0), (239.6, 645.7)], 1.3, 1.55, 0)
K = [(248.2, 635.8), (249.8, 634.0), (259.1, 623.2), (261.1, 620.9)]; grille([(246.9, 637.2), K[0]], 1.3, 1.55, 0); met("pavillon", *mil(K[0], K[1]), deg(K[1], K[0]) + 180, 2.4, 3.85); grille(K[1:], 1.3, 1.55, 0)
p, q = (242.2, 642.76), (243.8, 640.84); grille([(239.6, 645.7), (240.4, 644.8), p], 2.8, pointe=0); grille([q, (245.0, 639.4), (246.9, 637.2)], 2.8, pointe=0)      # portail de 2,5 m d'après OpenStreetMap
for s in (p, q): grille([s, (s[0] + .96, s[1] + .8)], 2.8, pointe=0)      # les deux vantaux, ouverts vers le cours
for s in ((240.1, 645.2), (246.7, 637.6)): met("montant", *s, 0, 3.7)
for s in ((243.5, 646.2), (245.0, 644.6), (246.6, 642.8)): met("borne", *s, 0, .65, 1)
for a_, b_ in segs([(243.5, 646.2), (245.0, 644.6), (246.6, 642.8)]): met("chaine", *mil(a_, b_), deg(a_, b_), r2(math.dist(a_, b_)))
for s in ((240.4, 642.8), (243.6, 639.2)): met("borne", *s, 0, .6, 0)
# ------------------------------------------------------------------ place du Commerce
P = [(740.4, 818.0), (733.1, 819.6), (733.1, 823.4), (733.9, 825.0), (737.7, 828.0), (741.5, 824.0), (741.8, 819.9)]; c = (737.4, 822.6); met("ascenseurs", *c, 0, local(P, c, 0), 4.5)
import shapely
for e in osm("osm_parcs.json", water="reflecting_pool"):
    if not 1172832933 <= e["id"] <= 1172832940: continue
    p = trace(e)[:-1]; o = shapely.minimum_rotated_rectangle(shapely.multipoints(p)); g = list(o.exterior.coords); a_, b_ = max(segs(g[:3]), key=lambda s: math.dist(*s)); L_ = math.dist(a_, b_); ax = ((b_[0] - a_[0]) / L_, (b_[1] - a_[1]) / L_); c = shapely.Polygon(p).centroid; drape("miroir", [tuple(q) for q in p])
    for k in range(9):                                             # une file de jets, dans l'axe, sur une moitié du bassin
        t = -L_ * .38 + k * .95; x, y = c.x + t * ax[0], c.y + t * ax[1]
        if shapely.Polygon(p).buffer(-.35).contains(shapely.Point(x, y)): met("jet", x, y, 0, round(.55 + .35 * abs(math.sin(k * 2.1 + e["id"])), 2))
for P in ([(721.7, 817.2), (730.0, 824.0), (733.4, 820.0), (725.0, 813.0)], [(740.5, 836.5), (745.0, 836.0), (748.7, 831.5), (746.6, 829.8)]):
    if P[0][0] == 721.7: P[2] = (732.7, 820.7)
    drape("aeration", P)
bande([(705.6, 808.6), (713.55, 798.55)], 2.7, 2)      # la troisième, sur un sol bombé
for (x, y), L_, l, cap in (((747.85, 795.8), 4.7, .95, 21), ((724.05, 796.85), 5.4, .95, 19.5), ((738.9, 797.85), 4.6, 1.2, 36), ((749.45, 802.9), 1.1, 1., 0), ((747.85, 809.25), 5.0, 1.25, 34)): met("banc", x, y, cap, L_, l, .46)
for x, y in ((744.3, 822.3), (728.8, 814.3), (706.9, 803.1)): met("bac", x, y, 70 * x % 360, 3.1)
parasols((720., 836.), 40, 4, 3, 3.3, 2.5, 0); parasols((690., 815.5), 40, 3, 2, 3.3, 2.5, 0)
# ------------------------------------------------------------------ place de la Bourse
for s in ((624.8, 762.3), (626., 767.6), (627.3, 772.8), (628.8, 779.), (628.3, 761.2), (631., 764.7), (634.6, 768.9), (638.8, 773.3)): met("borne", *s, 0, .65, 1)
OB, EB = [(622.6, 755.5), (624.8, 762.3), (626., 767.6), (627.3, 772.8), (628.8, 779.), (630.5, 785.5)], [(626., 758.6), (628.3, 761.2), (631., 764.7), (634.6, 768.9), (638.8, 773.3), (644., 779.)]      # les bandes claires passent par les bornes
bande(OB, .9, 0); bande(EB, .9, 0); [bande([OB[i + 1], EB[i + 1]], .8, 0) for i in range(4)]
for e in osm("osm_clos.json"):
    if e["id"] == 1108351486: p = shapely.LineString(trace(e)).simplify(.35).difference(shapely.Point(661.7, 742.3).buffer(2.)); [grille([tuple(q) for q in l.coords], 1.35, muret=.3) for l in shapely.get_parts(p)]      # rue.py y pose déjà le portail de 4 m
parasols((632.6, 783.), 50, 3, 1, 3.2, 2.5, 0)
import collections; print(dict(collections.Counter(q[0] for q in Q)))
ecrit("places_ouest", {"lisez_moi": "Écrit par app/scripts/ajouts/places_ouest.py. o : [genre, x, y, altitude NGF, cap en degrés, mesures…]. LiDAR HD de l'IGN, OpenStreetMap (ODbL) et photos de rue Panoramax.", "o": Q}, f"· {len(Q)} objets")
