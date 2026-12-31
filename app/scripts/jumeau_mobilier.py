"""Les trottoirs et le mobilier de rue de la maquette : app/site/jumeau/mobilier/<carré>.bin, lus par mobilier.js.

    .venv/bin/python -I app/scripts/jumeau_mobilier.py [carré...]     tous les carrés dont le sol est livré, ou ceux-là
    .venv/bin/python -I app/scripts/jumeau_mobilier.py verifier

Trottoirs : calculés, aucun relevé public n'en donne le contour. Une bande le long des chaussées de la BD TOPO, jusqu'aux parcelles du cadastre (6 m au plus), coupée par les murs, l'eau, les rails et l'herbe.
Dans une parcelle qu'une rue traverse (lotissement, cité), la largeur est supposée : 2 ou 2,5 m. La bordure fait 14 cm (hauteur courante, pas mesurée) et s'abaisse aux passages piétons.
Mobilier : positions réelles. Nantes Métropole (Licence Ouverte) : passages piétons, places de stationnement, arceaux et abris vélos, toilettes, lampadaires.
OpenStreetMap (ODbL) : bancs, corbeilles, potelets, abris, fontaines, terrasses de café, quais de tram, manèges, kiosques… : fichiers à part, <carré>_osm.bin, pour que cette licence ne s'étende pas au reste. Voir telechargement/mobilier.py.
Voitures garées : une place sur deux ou trois, tirée au sort : illustration.

Un fichier = du gzip : longueur de l'en-tête (4 octets), en-tête JSON, puis les colonnes, alignées sur 4 octets. Repère : le centre du carré, x vers l'est, y l'altitude, z vers le sud ; centimètres (int16 : ± 327 m)."""
import collections, glob, gzip, importlib.util, json, math, multiprocessing as mp, os, struct, sys, zlib
import numpy as np, shapely
from shapely.strtree import STRtree
from PIL import Image
from pyproj import Transformer
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("jci", os.path.join(ICI, "jumeau_circulation.py")); JC = importlib.util.module_from_spec(_s); _s.loader.exec_module(JC)
sys.path.insert(0, "cartes/jumeau"); from preparer import CADRES, autour
import cadastre
D, B, S = "data/jumeau/ile/", "data/jumeau/brut/mobilier/", "app/site/jumeau/mobilier/"; O = np.array((354500, 6688350)); V = Transformer.from_crs(4326, 2154, always_xy=True).transform
TYPES = ["banc", "corbeille", "potelet", "arceau", "abri", "abri_velos", "toilettes", "fontaine", "boite", "feu", "arret", "conteneur", "colonne", "table", "voiture", "station_velo", "borne_fontaine", "terrasse", "quai", "manege", "kiosque", "wallace"]; HB = .14
NAT = {"amenity=bench": 0, "amenity=waste_basket": 1, "barrier=bollard": 2, "amenity=shelter": 4, "highway=bus_stop": 10, "amenity=drinking_water": 16, "amenity=fountain": 7, "leisure=picnic_table": 13, "highway=traffic_signals": 9, "amenity=post_box": 8, "amenity=recycling": 11, "amenity=bicycle_rental": 15, "advertising=column": 12}

# dessinés à part, à leur vraie forme, par les chantiers places_ouest et places_est (app/scripts/ajouts/) : fontaine de la place Graslin, fontaine de la place de l'Écluse, bornes basses de la place Saint-Pierre
AILLEURS = {332001108, 2207057194, 1227598899}

def voies_tram(b):
    """Les voies de tramway au sol d'OpenStreetMap dans la boîte b : [(ligne, revêtement déclaré ou None)]."""
    r = []; Z = shapely.box(b[0] - 700, b[1] - 700, b[2] + 700, b[3] + 700)      # comme les rues : revetement.py redessine aussi les carrés voisins
    for e in json.load(open(B + "osm_ajouts.json"))["elements"]:
        t = e.get("tags", {})
        if t.get("railway") != "tram" or e["type"] != "way" or len(e.get("geometry") or []) < 2 or t.get("tunnel", "no") != "no" or t.get("bridge", "no") != "no": continue
        l = shapely.LineString(np.array(V([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]])).T)
        if l.intersects(Z): r.append((l, t.get("surface")))
    return r


def commun():                                                      # ce que tous les carrés partagent : chaussées, bâtiments, eau, rails, passages, places
    b = np.array([CADRES[n] for n in sys.argv if n in CADRES] or list(CADRES.values())); b = (*b[:, :2].min(0).tolist(), *b[:, 2:].max(0).tolist())      # la boîte des carrés demandés : la métropole entière serait trop lourde
    G = {}; r = [q for q in JC.rues(700, b) if q["pos"] == 0 and q["cl"] < 4 and q["v"] > 0]; G["ch"] = np.array([shapely.LineString(q["p"][:, :2]).buffer(q["w"] / 2, quad_segs=4) for q in r]); G["trot"] = np.array([q["cl"] != 3 and q["v"] <= 55 for q in r]); G["ligne"] = np.array([shapely.LineString(q["p"][:, :2]) for q in r])
    G["tr"] = np.array([2.5 if q["imp"] <= 3 else 2. for q in r]); G["bat"] = np.array([shapely.make_valid(shapely.Polygon(a[0], a[1:])) for _, a in autour(b, 700)])
    G["tram"] = voies_tram(b); tr = shapely.union_all([g for g, _ in G["tram"]])
    G["rail"] = np.array([g for g in [shapely.LineString(np.array(p)[:, :2]).difference(tr.buffer(6)).buffer(1.7) for p, *_ in JC.rails()] if not g.is_empty] + list(shapely.get_parts(tr.buffer(2.7).buffer(-1.2))) or [shapely.Point(0, 0)])      # les voies d'OpenStreetMap, une par une ; là où il n'y en a pas, l'axe de la BD TOPO
    T = JC.Tabliers(); G["eau"] = T.eau
    H = [(n, c) for n, c in CADRES.items() if n[0] == "m" and c[2] > b[0] - 700 and c[0] < b[2] + 700 and c[3] > b[1] - 700 and c[1] < b[3] + 700 and os.path.exists(f"{D}{n}/eau.json")]; E_ = [shapely.make_valid(shapely.Polygon(np.array(p[0]) + o, [np.array(h) + o for h in p[1:]])) for n, c in H for o in [np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2])] for p in json.load(open(f"{D}{n}/eau.json"))["polygones"]]      # hors du centre, l'eau est celle relevée carré par carré
    if E_: G["eau"] = shapely.union_all([G["eau"], *E_])
    shapely.prepare(G["eau"]); G["pont"] = shapely.unary_union(shapely.buffer(T.g, .4))
    lit = lambda n: json.load(open(B + n))["features"] if os.path.exists(B + n) else []; xy = lambda c: np.array(V(*np.array(c, float)[:, :2].T)).T
    G["pas"] = np.array([shapely.LineString(xy(f["geometry"]["coordinates"])) for f in lit("traversees.geojson")]); G["place"] = np.array([shapely.Polygon(xy(f["geometry"]["coordinates"][0])) for f in lit("stationnement.geojson")])
    o = []; [o.append((3, *V(*f["geometry"]["coordinates"][:2]), int(f["properties"].get("cyc_nb_place") or 1), None)) for f in lit("arceaux.geojson")]; [o.append((5, *V(*f["geometry"]["coordinates"][:2]), 1, None)) for f in lit("abris_velos.geojson")]; [o.append((6, *V(*f["geometry"]["coordinates"][:2]), 1, None)) for f in lit("toilettes.geojson") if f["properties"]["etat"] == "En service"]
    G["nm"] = o; G["osm"] = []
    if os.path.exists(B + "osm.json"):
        for e in json.load(open(B + "osm.json"))["elements"]:
            t = e.get("tags", {}); k = next((NAT[a + "=" + t[a]] for a in ("amenity", "barrier", "highway", "leisure", "advertising") if a + "=" + t.get(a, "") in NAT), None)
            if k == 7 and t.get("name") in ("La Loire et ses Affluents", "Miroir d'eau"): continue      # ces deux fontaines ont leur dessin à elles, dans objets.js
            if e["id"] in AILLEURS: continue
            if k == 7 and (t.get("fountain") == "wallace" or t.get("name") == "Fontaine Wallace"): k = 21      # la petite fontaine de fonte verte, pas une vasque
            if k is None or t.get("indoor") == "yes" or t.get("location") == "indoor": continue
            if e["type"] == "node": p, an = V(e["lon"], e["lat"]), None
            elif e.get("geometry"): q = xy([(c["lon"], c["lat"]) for c in e["geometry"]]); p = q.mean(0); d = max(zip(q, q[1:]), key=lambda s: math.dist(*s)); an = math.atan2(d[1][1] - d[0][1], d[1][0] - d[0][0])
            else: continue
            if t.get("recycling_type") == "centre": continue
            if k == 2 and e["type"] == "way":                      # une rangée de potelets
                l = shapely.LineString(q); G["osm"] += [(2, *l.interpolate(s).coords[0], 1, None) for s in np.arange(0, l.length + .1, 1.8)][:60]; continue
            if "direction" in t and t["direction"].replace(".", "").isdigit(): an = math.radians(-float(t["direction"]))      # le banc regarde vers « direction » (depuis le nord) ; son long côté est en travers
            if k == 4 and t.get("shelter_type") in ("gazebo", "picnic_shelter", "basic_hut"): continue
            G["osm"].append((k, *p, 1, an))
    if os.path.exists(B + "osm_vie.json"):                         # terrasses, quais de tram, manèges, kiosques (telechargement/mobilier.py)
        abris = [q[1:3] for q in G["osm"] if q[0] == 4]
        for e in json.load(open(B + "osm_vie.json"))["elements"]:
            t = e.get("tags", {}); k = 17 if t.get("outdoor_seating") == "yes" or t.get("leisure") == "outdoor_seating" else 18 if t.get("railway") == "platform" else 19 if t.get("attraction") == "carousel" else 20 if t.get("shop") == "kiosk" else None
            if k is None or t.get("indoor") == "yes" or t.get("location") in ("indoor", "underground") or str(t.get("layer", "0")).startswith("-") or str(t.get("level", "0")) not in ("0", "0.0", ""): continue
            if e["type"] == "node": q, p = None, V(e["lon"], e["lat"])
            elif e.get("geometry"): q = xy([(c["lon"], c["lat"]) for c in e["geometry"]]); p = q.mean(0)
            else: continue
            if k != 18: G["osm"].append((k, *p, 1, None)); continue
            if q is None or t.get("train") == "yes" or t.get("tram") != "yes" and t.get("light_rail") != "yes": continue      # les quais de la gare ont leur propre dessin
            if len(q) > 3 and math.dist(q[0], q[-1]) < .5: r = np.array(shapely.Polygon(q).minimum_rotated_rectangle.exterior.coords)[:4]; r = r if math.dist(r[0], r[1]) < math.dist(r[1], r[2]) else np.roll(r, 1, 0); l = shapely.LineString([(r[0] + r[1]) / 2, (r[2] + r[3]) / 2])      # un quai dessiné en surface : son axe
            else: l = shapely.LineString(q)
            if l.length < 8: continue
            for s_ in np.arange(3, l.length - 2.9, 6):             # une dalle de 6 m tous les 6 m
                a, b_ = l.interpolate(s_ - .5).coords[0], l.interpolate(s_ + .5).coords[0]; G["osm"].append((18, *l.interpolate(s_).coords[0], 1, math.atan2(b_[1] - a[1], b_[0] - a[0])))
            for s_ in ([] if l.length < 14 else [l.length / 2] if l.length < 45 else [l.length * .3, l.length * .7]):      # ses abris, là où il n'y en a pas déjà un à moins de 15 m
                m = l.interpolate(s_).coords[0]; a, b_ = l.interpolate(s_ - .5).coords[0], l.interpolate(s_ + .5).coords[0]
                if all(math.dist(m, w) > 15 for w in abris): G["osm"].append((4, *m, 1, math.atan2(b_[1] - a[1], b_[0] - a[0]))); abris.append(m)
    return G


def hauteurs(nom):                                                 # le sol livré, au pas de 50 cm : le plus haut des triangles
    q = np.load(f"{D}{nom}/sol.npz"); v, f = q["v"].astype(float), q["f"]; c = CADRES[nom]; o = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]); n = 1001; h = np.full((n, n), -99.)
    if abs(v[:, 0]).max() > 400: v[:, :2] -= o - O if abs(v[:, 0]).max() < 1e5 else o
    t = v[f]; a = (t[:, :, :2] + 250) * 2; lo, hi = np.floor(a.min(1)).astype(int).clip(0, n - 1), np.ceil(a.max(1)).astype(int).clip(0, n - 1)
    for k in range(len(t)):
        (x0, y0), (x1, y1) = lo[k], hi[k]; A, U, W = a[k]; de = (U[1] - W[1]) * (A[0] - W[0]) + (W[0] - U[0]) * (A[1] - W[1])
        if abs(de) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); p = ((U[1] - W[1]) * (X - W[0]) + (W[0] - U[0]) * (Y - W[1])) / de; q_ = ((W[1] - A[1]) * (X - W[0]) + (A[0] - W[0]) * (Y - W[1])) / de; m = (p > -1e-6) & (q_ > -1e-6) & (p + q_ < 1 + 1e-6)
        if m.any(): z = p * t[k, 0, 2] + q_ * t[k, 1, 2] + (1 - p - q_) * t[k, 2, 2]; s = h[y0:y1 + 1, x0:x1 + 1]; s[m] = np.maximum(s[m], z[m])
    if (h < -90).any(): from scipy.ndimage import distance_transform_edt as edt; i = edt(h < -90, return_distances=False, return_indices=True); h = h[tuple(i)]
    from scipy.ndimage import map_coordinates
    # murs de quai, talus raides : plus de 60 cm de dénivelé sur un mètre, pas de trottoir
    import rasterio.features as rf; from rasterio.transform import Affine; from scipy.ndimage import maximum_filter, minimum_filter; r = (maximum_filter(h, 3) - minimum_filter(h, 3) > .6).astype("u1")
    G["raide"] = shapely.unary_union([shapely.geometry.shape(g) for g, _ in rf.shapes(r, r > 0, transform=Affine(.5, 0, o[0] - 250.25, 0, .5, o[1] - 250.25))]) if r.any() else shapely.Polygon()
    return o, lambda x, y: map_coordinates(h, [(np.atleast_1d(y) + 250) * 2, (np.atleast_1d(x) + 250) * 2], order=1, mode="nearest")


def herbe(nom, o):                                                 # les pelouses, d'après la nature du sol : on n'y pose pas de trottoir
    import rasterio.features as rf; from rasterio.transform import from_origin; F = f"{D}{nom}/sol_matiere_%d_%d.png"
    if not os.path.exists(F % (0, 0)): return shapely.Polygon()
    m = np.block([[np.asarray(Image.open(F % (i, j)).convert("L").resize((256, 256), 0)) for i in (0, 1)] for j in (1, 0)]) / 255.; h = np.pad(((m > .62) & (m < .88)).astype("u1"), 6, mode="edge"); p = 500 / 512      # prolongé au-delà du carré : le lissage donne la même limite des deux côtés
    return shapely.unary_union([shapely.geometry.shape(g) for g, v in rf.shapes(h, h > 0, transform=from_origin(o[0] - 250 - 6 * p, o[1] + 250 + 6 * p, p, p))]).buffer(-1.2).buffer(1.4) if h.any() else shapely.Polygon()


def ecrit(nom, tete, cols):                                        # « d » : écarts d'une valeur à la suivante, octets bas puis octets hauts, bien plus courts une fois compressés
    l, b = [], b""
    for n, a, t in cols:
        a = np.asarray(a)
        if t == "d": a = np.round(a).astype(np.int64); q = np.diff(a, prepend=0); q = ((q << 1) ^ (q >> 63)).astype("<u4"); assert not len(q) or q.max() < 2 ** 24; q = np.concatenate([(q >> s & 255).astype("u1") for s in (0, 8, 16)]).tobytes()
        else: q = a.astype(t).tobytes()
        l.append([n, t, len(a)]); b += q + bytes(-len(q) % 4)
    h = json.dumps({**tete, "cols": l}, ensure_ascii=False, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); open(S + nom + ".tmp", "wb").write(gzip.compress(struct.pack("<I", len(h)) + h + b, 9, mtime=0)); os.replace(S + nom + ".tmp", S + nom); return os.path.getsize(S + nom)


def poly(g): return [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == "Polygon" and p.area > 0] if not g.is_empty else []


G = None


def carre(nom):
    c = CADRES[nom]; Z = shapely.box(*c); o, h = hauteurs(nom); pres = lambda k, m=12: G[k][G["_" + k].query(Z.buffer(m), predicate="intersects")]; rng = np.random.default_rng(zlib.crc32(nom.encode()))
    i = G["_ch"].query(Z.buffer(12), predicate="intersects"); pl = pres("place"); pl = pl[shapely.distance(pl, shapely.unary_union(G["ch"][i])) < 3] if len(pl) and len(i) else pl; ch = shapely.unary_union([*G["ch"][i], *shapely.buffer(pl, .25)]).buffer(2.5).buffer(-2.5);      # les places de stationnement comptent comme de la chaussée
    bat = shapely.unary_union(pres("bat")); L = [G["ligne"][j] for j in i]; av = STRtree(L) if L else None
    t = shapely.unary_union([shapely.buffer(G["ch"][j], G["tr"][j]) for j in i if G["trot"][j]] + list(shapely.buffer(pl, 1.9))) if len(i) else shapely.Polygon()
    if not t.is_empty:                                             # le trottoir va de la chaussée à la première parcelle ; celles qu'une rue traverse gardent la largeur supposée
        Zc = Z.buffer(20); pub, _ = cadastre.rue(Zc); pub = pub if len(cadastre.parcelles(Zc)) else shapely.Polygon(); large = shapely.unary_union([shapely.buffer(G["ch"][j], 6) for j in i if G["trot"][j]]); fer = cadastre.fermees(Zc, G["ligne"][G["_ch"].query(cadastre.boite(Zc), predicate="intersects")]); t = shapely.union_all([t, large.intersection(pub).buffer(-.3).buffer(.3)]).difference(fer)
    if not t.is_empty: t = cadastre.sain(shapely.union(t, bat.intersection(t.buffer(6))).buffer(.8, join_style="mitre").buffer(-.8, join_style="mitre")).intersection(t.buffer(1.7))      # la bande va jusqu'au mur quand il est tout près
    ote = shapely.unary_union([ch, bat.buffer(.02), G["eau"].intersection(Z.buffer(12)).buffer(.4), G["pont"].intersection(Z.buffer(12)), *pres("rail"), herbe(nom, o), G["raide"]]); t = cadastre.sain(cadastre.sain(t.difference(ote).buffer(-.35, join_style="mitre")).buffer(.35, join_style="mitre")).difference(ote); t = shapely.simplify(t, .06)
    pas = pres("pas"); BT = shapely.unary_union(shapely.buffer(pas, .1)) if len(pas) else None; bord = ch.boundary; P, F, K, KF = [], [], [], []; np_ = nk = 0; km = 0.

    def creux(q):                                                  # la bordure s'abaisse aux passages piétons
        if BT is None: return np.full(len(q), HB)
        d = shapely.distance(shapely.points(q), BT); return .02 + (HB - .02) * np.clip((d - 1.6) / 1.2, 0, 1)
    for g in poly(t.intersection(Z)):
        if g.area < 3: continue
        g = shapely.geometry.polygon.orient(shapely.segmentize(g, 4)); T3 = shapely.get_parts(shapely.constrained_delaunay_triangles(g)); a = shapely.get_coordinates(T3).reshape(-1, 4, 2)[:, :3].reshape(-1, 2); u, inv = np.unique(np.round(a * 100).astype(np.int64), axis=0, return_inverse=True); u = u / 100.; w = shapely.points(u); H = np.where(shapely.distance(w, bord) < .12, creux(u), np.where(shapely.distance(w, bat) < .12, HB, -.02)); q = u - o; f = inv.reshape(-1, 3)
        e1, e2 = u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]]; s = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; f[s < 0] = f[s < 0][:, ::-1]; f = f[np.abs(s) > 1e-4]
        y = h(*q.T) + H; e = sum(np.abs(sum(w_[j] * y[f[:, j]] for j in range(3)) - h(*sum(w_[j] * q[f[:, j]] for j in range(3)).T) - HB / 2) > .35 for w_ in ((1/3, 1/3, 1/3), (.5, .5, 0), (0, .5, .5), (.5, 0, .5))); f = f[e == 0]      # un triangle qui s'écarte du sol entre ses sommets : retiré
        P.append(np.c_[q[:, 0], h(q[:, 0], q[:, 1]) + H, -q[:, 1]]); F.append(f + np_); np_ += len(u)
        for r in [g.exterior, *g.interiors]:                       # bordure de granit côté chaussée
            p = np.asarray(r.coords)[:, :2]; m = (p[1:] + p[:-1]) / 2; d = p[1:] - p[:-1]; l = np.hypot(*d.T); vu = (l > .03) & (np.abs(m - o).max(1) < 249.9); vu &= shapely.distance(shapely.points(m), bord) < .12
            if not vu.any(): continue
            n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(l, 1e-6)[:, None]; A, E = p[:-1][vu], p[1:][vu]; n = n[vu]; za, ze = (h(*(x - o).T) for x in (A, E)); ha, he = creux(A), creux(E); la = .16; km += float(l[vu].sum())
            pts = [np.c_[A - o, za - .06], np.c_[E - o, ze - .06], np.c_[E - o, ze + he + .008], np.c_[A - o, za + ha + .008], np.c_[E + n * la - o, ze + he + .006], np.c_[A + n * la - o, za + ha + .006]]; q = np.stack(pts, 1).reshape(-1, 3); K.append(np.c_[q[:, 0], q[:, 2], -q[:, 1], np.zeros(len(q))]); w = np.arange(len(A))[:, None] * 6 + nk; KF.append(np.concatenate([w + (0, 1, 2), w + (0, 2, 3), w + (3, 2, 4), w + (3, 4, 5)])); nk += len(q)
    for l in pas:                                                  # passages piétons : bandes blanches de 50 cm, le long de la rue
        if not Z.contains(l.centroid) or l.length < 2 or l.length > 40: continue
        a, b = np.asarray(l.coords)[0], np.asarray(l.coords)[-1]; L_ = math.dist(a, b); e = (b - a) / L_; v = np.array([-e[1], e[0]]); n = max(2, int(L_ - .3)); s0 = (L_ - (n - .5)) / 2
        for k in range(n):
            m = a + e * (s0 + k + .25)
            if not ch.contains(shapely.Point(m)): continue
            q = np.array([m - e * .25 - v * 1.5, m + e * .25 - v * 1.5, m + e * .25, m - e * .25, m + e * .25 + v * 1.5, m - e * .25 + v * 1.5]) - o; z = h(*q.T) + .025; K.append(np.c_[q[:, 0], z, -q[:, 1], np.full(6, 2)]); w = np.array([[0, 1, 2], [0, 2, 3], [3, 2, 4], [3, 4, 5]])
            if e[0] * v[1] - e[1] * v[0] < 0: w = w[:, ::-1]
            KF.append(w + nk); nk += 6
    if P: P, F = [np.concatenate(P)], [np.concatenate(F)]; o_ = np.full(len(P[0]), -1); vus, i_ = np.unique(F[0].ravel(), return_index=True); r_ = np.empty(len(vus), int); r_[np.argsort(i_)] = np.arange(len(vus)); o_[vus] = r_; F = [o_[F[0]]]; P = [P[0][vus[np.argsort(i_)]]]
    P, F = (np.concatenate(P), np.concatenate(F)) if P else (np.zeros((0, 3)), np.zeros((0, 3), int)); K, KF = (np.concatenate(K), np.concatenate(KF)) if K else (np.zeros((0, 4)), np.zeros((0, 3), int))
    # le mobilier : posé au sol ou sur le trottoir, tourné vers la rue la plus proche
    shapely.prepare(t); rangs = []; av_ = lambda p: shapely.get_coordinates(shapely.shortest_line(shapely.Point(p), L[av.nearest(shapely.Point(p))])) if av else np.array([p, p + (0, 1)])

    def pose(l, s0=()):
        s = []; gares = [q for q in s0 if q[0] == 15]
        for k, x, y, n, an in l:
            p = np.array((x, y), float)
            if not (c[0] <= x < c[2] and c[1] <= y < c[3]): continue
            pt = shapely.Point(p); ligne = av_(p); vr = ligne[-1] - p; loin = np.hypot(*vr); vers = math.atan2(vr[1], vr[0]) if loin > .05 else 0.
            if bat.distance(pt) < .15: q = shapely.get_coordinates(shapely.shortest_line(pt, bat.boundary))[-1]; w = q - p if bat.contains(pt) else p - q; w = w / (np.hypot(*w) + 1e-6); p = q + w * (2.2 if k == 17 else .45 if k != 4 else 1.); pt = shapely.Point(p)      # une terrasse relevée sur le café lui-même se pose devant sa façade
            if bat.contains(pt) or G["eau"].contains(pt): continue
            if k in (2, 9, 10, 1, 8) and ch.contains(pt) and k != 2: q = shapely.get_coordinates(shapely.shortest_line(pt, bord))[-1]; w = q - p; p = q + w / (np.hypot(*w) + 1e-6) * .35; pt = shapely.Point(p)      # un poteau relevé au milieu de la chaussée revient sur le trottoir
            a = an if an is not None else (vers - math.pi / 2 if k in (0, 4, 5, 6, 13, 15, 17) else vers)      # long côté le long de la rue
            z = float(h(*(p - o))[0]) + (HB * .6 if t.contains(pt) else 0.); m = min(max(1, n), 12)
            if k == 11:                                            # plusieurs bacs relevés au même point : alignés le long de la rue
                u = np.array([math.cos(vers - math.pi / 2), math.sin(vers - math.pi / 2)]); libre = [p + u * 1.45 * j for j in (0, 1, -1, 2, -2, 3, -3) if not bat.contains(shapely.Point(p + u * 1.45 * j)) and all(math.dist(p + u * 1.45 * j, (q[1] + o[0], o[1] - q[3])) > 1.3 for q in s if q[0] == 11)]
                if not libre: continue
                p = libre[0]
            if k == 3 and any(math.dist(p, (q[1] + o[0], o[1] - q[3])) < 3.5 for q in gares): continue
            if k == 3:
                u = np.array([math.cos(vers - math.pi / 2), math.sin(vers - math.pi / 2)]); nb = max(1, (n + 1) // 2) if n > 1 else 1; nb = min(nb, 10)
                for j in range(nb):
                    q = p + u * (j - (nb - 1) / 2) * .9
                    if not bat.contains(shapely.Point(q)): s.append((k, q[0] - o[0], float(h(*(q - o))[0]) + (HB * .6 if t.contains(shapely.Point(q)) else 0.), -(q[1] - o[1]), vers))
            else: s.append((k, p[0] - o[0], z, -(p[1] - o[1]), a))
        return s
    osm = pose(G["osm"]); nm = pose(G["nm"], osm); gar = 0; pris = [(q[1], -q[3]) for q in osm + nm]; autos = []
    for q in pres("place", 0):
        m = q.centroid
        if not Z.contains(m) or rng.random() > .6 or bat.contains(m): continue
        r = np.asarray(shapely.minimum_rotated_rectangle(q).exterior.coords)[:3]; d1, d2 = r[1] - r[0], r[2] - r[1]; lo = d1 if np.hypot(*d1) > np.hypot(*d2) else d2
        if not (4 < np.hypot(*lo) < 9): continue
        a = math.atan2(lo[1], lo[0]) + (math.pi if rng.random() < .3 else 0); x, y = m.x - o[0], m.y - o[1]
        if any(math.dist((x, y), q) < 1.5 for q in pris) or any(math.dist((x, y), q) < 2 for q in autos): continue
        autos.append((x, y)); nm.append((14, x, float(h(x, y)[0]) + (HB if t.contains(m) else 0), -y, a)); gar += 1
    def cols(l): l = np.array(sorted(l), float).reshape(-1, 5); return [("k", l[:, 0], "u1"), ("x", np.round(l[:, 1] * 100), "<i2"), ("y", np.round(l[:, 2] * 100), "<i2"), ("z", np.round(l[:, 3] * 100), "<i2"), ("a", np.round(l[:, 4] / (2 * math.pi) * 256) % 256, "u1")]
    cm = lambda a: np.round(a * 100); assert not len(P) or np.abs(P).max() < 327; w = []
    for a, n in ((P, "t"), (K, "b")): w += [(n + q, cm(a[:, j]), "d") for j, q in enumerate("xyz")]
    ta = ecrit(nom + ".bin", {"types": TYPES, "osm": bool(osm)}, [*w, ("bc", K[:, 3], "u1"), ("tf", F.ravel(), "d"), ("bf", KF.ravel(), "d"), *cols(nm)]); tb = ecrit(nom + "_osm.bin", {"types": TYPES, "licence": "© les contributeurs d'OpenStreetMap, ODbL 1.0"}, cols(osm)) if osm else 0
    return nom, len(F) + len(KF), round(km), len(nm), len(osm), gar, round((ta + tb) / 1024)


def prepare(*_):
    global G; G = commun()
    for k in ("ch", "bat", "rail", "pas", "place"): G["_" + k] = STRtree(G[k])


def colonne(b, t, m, o):
    if t != "d": c = np.frombuffer(b, t, m, o); o += c.nbytes; return c, o + -o % 4
    q = np.frombuffer(b, "u1", 3 * m, o).reshape(3, m).astype(np.int64); q = q[0] | q[1] << 8 | q[2] << 16; o += 3 * m; return np.cumsum((q >> 1) ^ -(q & 1)), o + -o % 4


def verifier():
    n = 0; C = collections.Counter(); po = 0; pire = 0
    for f in sorted(glob.glob(S + "*.bin")):
        b = gzip.decompress(open(f, "rb").read()); po += os.path.getsize(f); t = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + t]); o = 4 + t; c = {}
        for k, ty, m in h["cols"]: c[k], o = colonne(b, ty, m, o)
        assert o == len(b), f; C.update(h["types"][i] for i in c["k"]); n += 1
        if "tf" in c: assert not len(c["tf"]) or c["tf"].max() < len(c["tx"]); assert not len(c["bf"]) or c["bf"].max() < len(c["bx"]); pire = max(pire, (len(c["tf"]) + len(c["bf"])) // 3); assert max(np.abs(c["tx"]).max(initial=0), np.abs(c["tz"]).max(initial=0)) <= 25010, f
    print(n, "fichiers,", round(po / 1e6, 2), "Mo ; carré le plus lourd :", pire, "triangles ;", dict(C.most_common()))


if __name__ == "__main__":
    os.makedirs(S, exist_ok=True)
    if sys.argv[1:] == ["verifier"]: verifier(); raise SystemExit
    N = sys.argv[1:] or [n for n in CADRES if n != "essai" and os.path.exists(f"{D}{n}/sol.npz") and os.path.exists(f"{D}{n}/sol_1_1.jpg")]
    if len(N) < 3: prepare(); R = map(carre, N)
    else: R = mp.get_context("spawn").Pool(int(os.environ.get("OUVRIERS", 3)), prepare).imap_unordered(carre, N)
    for r in R: print("%s : %d triangles, %d m de bordure, %d objets, %d d'OpenStreetMap, dont %d voitures garées, %d Ko" % r, flush=True)
