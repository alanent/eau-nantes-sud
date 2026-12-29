"""Prépare la simulation « Et si la tête d'un cortège voulait entrer dans le centre ? » (app/site/jumeau/simulation/foule.js).

    .venv/bin/python -I app/scripts/jumeau_foule.py terrain            le terrain du centre au mètre → foule.bin
    .venv/bin/python -I app/scripts/jumeau_foule.py image <fichier>    le même, en image, pour le relire

Terrain : ce qui n'est ni bâti (IGN), ni dans l'eau (IGN), ni dans une parcelle fermée (cadastre, BDNB). Une parcelle que traverse une rue de la BD TOPO sur plus de 10 m est ouverte (places du sud, cours Franklin-Roosevelt) ;
celles où l'on n'entre pas librement sont refermées à la main (FERME). Ne sont pas vus : arbres, bancs, terrasses, voitures garées, marches, travaux.
Fichier (gzip) : u4 longueur de l'en-tête, en-tête JSON {w, h, x0, y0, noms, parcours, centre, buts, depart}, puis u1[h][w] au mètre, du sud au nord (bits : 1 praticable, 2 centre, 4, 8, 16 voies des trams 1, 2, 3),
puis u2[h/4][w/4] : le nom de la rue la plus proche à 30 m (0 = aucun). Repère de la maquette : origine Lambert 93 (354500, 6688350), x vers l'est, y vers le nord, mètres.
"""
import gzip, importlib.util, json, os, pickle, struct, sys
import numpy as np, shapely
import rasterio.features as RF
from rasterio.transform import from_origin
sys.dont_write_bytecode = True; sys.path.insert(0, "cartes/jumeau"); import cadastre as K
_s = importlib.util.spec_from_file_location("J", "app/scripts/jumeau.py"); J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

O = np.array([354500, 6688350]); X0, Y0, X1, Y1 = B = (250, 650, 1850, 1950); W, H = X1 - X0, Y1 - Y0; SORTIE = "app/site/jumeau/simulation/foule.bin"
p = lambda *q: [(X0 + a, Y1 - b) for a, b in q]                    # les tracés ci-dessous sont lus sur l'image du terrain (1 pixel = 1 m, origine en haut à gauche)
FERME = {"château, cour et douves": p((1048, 780), (1090, 752), (1170, 748), (1235, 758), (1256, 818), (1235, 855), (1110, 925), (1070, 935), (1045, 890)),
         "évêché et jardin": p((1032, 575), (1125, 565), (1142, 600), (1138, 670), (1030, 640)), "hôtel de ville, jardin": p((708, 525), (835, 515), (840, 570), (700, 633), (690, 630)),
         "lycée Clemenceau": p((1220, 560), (1500, 450), (1590, 620), (1310, 740)), "jardin des Plantes": p((1500, 380), (1600, 310), (1600, 620), (1580, 625)), "tour Bretagne, socle": p((470, 390), (640, 310), (690, 350), (560, 460))}
# Le « centre » de la question : les rues commerçantes et piétonnes de part et d'autre du cours des 50-Otages. Limite dessinée par nous ; ce n'est pas celle d'un arrêté.
CENTRE = {"Bouffay et Decré": p((735, 418), (648, 492), (590, 560), (584, 640), (606, 780), (630, 930), (690, 1030), (800, 1000), (1035, 940), (1034, 800), (1050, 750), (1025, 640), (990, 560), (1000, 470), (985, 320), (800, 412)),
          "Royale et Graslin": p((470, 640), (520, 660), (552, 820), (590, 935), (636, 1045), (520, 1105), (455, 1100), (330, 1270), (180, 1225), (105, 1130), (110, 960), (235, 870), (410, 745))}
PARCOURS = p((1190, 965), (1300, 905), (1325, 860), (1285, 800), (1215, 690), (1150, 520), (1110, 440), (1045, 320), (1000, 255), (900, 300), (765, 368), (650, 440), (585, 510), (556, 600), (570, 720), (592, 830), (625, 930), (672, 1040), (600, 1110), (480, 1185))
BUTS = {"place du Bouffay": p((833, 985))[0], "place Royale": p((435, 990))[0]}


def lignes():
    Z = shapely.box(*B); out = []
    for f in J.feats("routes.geojson"):
        q, g = f["properties"], f["geometry"]
        if str(q["position_par_rapport_au_sol"]) not in ("0", "None"): continue
        l = shapely.LineString(np.array(g["coordinates"])[:, :2] - O)
        if shapely.intersects(l, Z): out.append((l, q.get("nom_voie_ban_gauche") or q.get("nom_voie_ban_droite") or ""))
    return out


def eau():
    d, w = pickle.load(open("data/jumeau/metropole/eau.pkl", "rb")), []
    def plat(q):
        if hasattr(q, "geom_type"): w.extend(shapely.get_parts(q))
        elif isinstance(q, (list, tuple)): [plat(v) for v in q]
    for k in ("loire", "sevre", "autres"): plat(d[k])
    return [g for g in w if g.geom_type == "Polygon" and shapely.intersects(g, shapely.box(*B))]


def terrain():
    T = from_origin(X0, Y1, 1, 1); G = lambda g, touche=False: RF.rasterize([q for q in g if not q.is_empty], out_shape=(H, W), transform=T, all_touched=touche).astype(bool) if len(g) else np.zeros((H, W), bool)
    L = lignes(); Z = shapely.box(X0 + O[0], Y0 + O[1], X1 + O[0], Y1 + O[1]); F = K.fermees(Z, [shapely.transform(l, lambda c: c + O) for l, _ in L]).intersection(Z)
    P, _ = J.lit_bati(); bati = shapely.make_valid(np.array([shapely.Polygon(q - O) for q in P])); bati = bati[shapely.intersects(bati, shapely.box(*B))]
    libre = ~G([shapely.transform(F, lambda c: c - O)]) & ~G(list(bati)) & ~G(eau()) & ~G([shapely.Polygon(q) for q in FERME.values()])
    # on ne garde que ce qu'on rejoint depuis le parcours sans passer par moins de 2 m
    from scipy import ndimage as N
    e = N.binary_opening(libre, np.ones((2, 2))); lab, _ = N.label(e, np.ones((3, 3))); x, y = PARCOURS[4]; k = lab[int(Y1 - y), int(x - X0)]; assert k; libre = libre & N.binary_dilation(lab == k, np.ones((3, 3)))
    for x, y in PARCOURS + list(BUTS.values()): assert libre[int(Y1 - y), int(x - X0)], ("hors terrain", x - X0, Y1 - y)
    g = libre.astype("u1"); g[libre & G([shapely.Polygon(q) for q in CENTRE.values()])] |= 2
    for l in json.load(open("app/site/jumeau/couches/transport.json"))["lignes"]:
        if l[3] == 0 and l[0] in "123": g[G([shapely.LineString(np.array(c).reshape(-1, 2)).buffer(1.5) for c in l[5]])] |= 2 << int(l[0])
    noms = [""] + sorted({n for _, n in L if n}); A = shapely.STRtree([l for l, n in L if n]); nl = [noms.index(n) for _, n in L if n]
    cx, cy = np.meshgrid(np.arange(W // 4) * 4 + X0 + 2, np.arange(H // 4) * 4 + Y0 + 2); q = shapely.points(cx.ravel(), cy.ravel()); i, j = A.query_nearest(q, max_distance=30, all_matches=False); n = np.zeros(len(q), "<u2"); n[i] = np.array(nl)[j]
    h = json.dumps({"version": 1, "w": W, "h": H, "x0": X0, "y0": Y0, "noms": noms, "parcours": PARCOURS, "centre": CENTRE, "buts": BUTS}, ensure_ascii=False, separators=(",", ":")).encode()
    b = gzip.compress(struct.pack("<I", len(h)) + h + g[::-1].tobytes() + n.tobytes(), 9, mtime=0); open(SORTIE, "wb").write(b)
    print("praticable : %.1f ha, dont centre %.1f ha ; %d noms ; %d ko" % (libre.sum() / 1e4, (g & 2 > 0).sum() / 1e4, len(noms), len(b) // 1000), "· parcours : %d m" % shapely.LineString(PARCOURS).length)


def lit():
    b = gzip.decompress(open(SORTIE, "rb").read()); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); return h, np.frombuffer(b, "u1", h["w"] * h["h"], 4 + n).reshape(h["h"], h["w"])


def image(f):
    from PIL import Image, ImageDraw
    h, g = lit(); g = g[::-1]; im = np.full(g.shape + (3,), 90, "u1"); im[g & 1 > 0] = (235, 235, 225); im[g & 2 > 0] = (250, 205, 150)
    for k, c in ((4, (0, 122, 69)), (8, (226, 55, 40)), (16, (50, 110, 200))): im[g & k > 0] = c
    I = Image.fromarray(im); D = ImageDraw.Draw(I); D.line([(x - X0, Y1 - y) for x, y in h["parcours"]], fill=(120, 0, 160), width=4); I.save(f)


if __name__ == "__main__": {"terrain": terrain, "image": lambda: image(sys.argv[2])}[sys.argv[1]]()
