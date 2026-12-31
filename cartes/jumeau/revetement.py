"""Le sol redessiné : terrain aplani dans l'espace public, et carte des revêtements à la place de la photo aérienne.
    .venv/bin/python -I cartes/jumeau/revetement.py v23 v24 v33 v34            puis app/scripts/jumeau_mobilier.py pour les mêmes carrés
    .venv/bin/python -I cartes/jumeau/revetement.py cartes v23 ...             les cartes seules, sans toucher au terrain
Les carrés voisins déjà redessinés sont repris d'eux-mêmes, pour que le raccord disparaisse.
Pour chaque carré : sol.npz est refait à partir de sol_brut.npz (l'original, gardé à côté), puis tuiles/<carré>/sol.bin et tuiles/<carré>/revet.webp.
    terrain   bosses de moins de 3 m effacées (voitures, bacs, bruit), chaussée et trottoir lissés chacun de son côté, murs de soutènement rendus francs ; escaliers et vraies pentes gardés
    revet     2048 px pour 500 m (et revet_1024.webp, deux fois moins fine). Rouge : part de chaussée. Vert : part d'espace piéton. Bleu : 128 si c'est planté, + nature x 16, + sens de pose (0 à 5, par pas de 15°)
Chaussées : axes et largeurs de la BD TOPO, les mêmes que pour les bordures. Places, nature du revêtement, escaliers, plantations : OpenStreetMap (ODbL). Rien ailleurs : la photo reste.
Hors des places dessinées, l'espace piéton s'arrête aux parcelles du cadastre (cadastre.py) : cours et jardins gardent la photo. Dans une parcelle qu'une rue traverse (lotissement, cité), la limite reste supposée :
tout ce qui est à moins de 22 m d'une rue, sans bâtiment ni eau. Le terrain, lui, est aplani jusqu'à 22 m partout."""
import json, math, multiprocessing as mp, os, shutil, sys, time, importlib.util as iu
import numpy as np, shapely, rasterio.features as rf
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True; sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D
import fichiers, cadastre, sous_ponts, places_sol, places_sol_ouest
_s = iu.spec_from_file_location("jm", "app/scripts/jumeau_mobilier.py"); JM = iu.module_from_spec(_s); _s.loader.exec_module(JM)
TROTTOIR, DALLES, PAVES, BETON, HERBE, TRAM, SABLE = range(7); N = 2048
NATURE = {"paving_stones": DALLES, "tiles": DALLES, "sett": PAVES, "cobblestone": PAVES, "unhewn_cobblestone": PAVES, "concrete": BETON, "sand": SABLE, "compacted": SABLE, "fine_gravel": SABLE, "gravel": SABLE, "dirt": SABLE, "grass": HERBE}


# trous de place qui ne sont pas plantés : fontaines Royale et Graslin, pavillon et bassins de Commerce, socle de la statue du Bouffay. Sans cette liste, tout trou de moins de 400 m² devenait une pelouse
PAS_PLANTES = {583383812, 332001108, 1073106510, 1172832933, 1172832934, 1172832935, 1172832936, 1172832937, 1172832938, 1172832939, 1172832940, 1446032013, 658549840}


def poly(g): return [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == "Polygon" and p.area > 0] if not g.is_empty else []


def releve(Z):                                                     # OpenStreetMap : places, axes avec leur revêtement, escaliers, plantations
    places, axes, marches, vert = [], [], [], []
    for f in ("osm_sols.json", "osm_parcs.json"):
        for e in json.load(open(JM.B + f))["elements"]:
            t = e.get("tags", {})
            if t.get("tunnel") in ("yes", "building_passage") or t.get("indoor") == "yes" or str(t.get("layer", "0")).startswith("-"): continue
            xy = lambda g: np.array(JM.V([p["lon"] for p in g], [p["lat"] for p in g])).T; clos = lambda q: len(q) > 3 and math.dist(q[0], q[-1]) < .05
            if e["type"] == "relation":
                a = [shapely.LineString(xy(m["geometry"])) for m in e.get("members", []) if m.get("role") != "inner" and len(m.get("geometry") or []) > 1]; b = [xy(m["geometry"]) for m in e.get("members", []) if m.get("role") == "inner" and m.get("geometry")]; g = shapely.union_all(list(shapely.get_parts(shapely.polygonize([shapely.unary_union(a)])))) if a else shapely.Polygon()
                if g.is_empty or not g.intersects(Z) or t.get("highway") not in ("pedestrian", "footway", "living_street"): continue
                trous = shapely.union_all([shapely.make_valid(shapely.Polygon(q)) for q in b if clos(q)]); plante = shapely.union_all([shapely.make_valid(shapely.Polygon(xy(m["geometry"]))) for m in e.get("members", []) if m.get("role") == "inner" and m.get("geometry") and m.get("ref") not in PAS_PLANTES and clos(xy(m["geometry"]))]); places.append((g.difference(plante), NATURE.get(t.get("surface"), DALLES))); vert += [p for p in poly(plante) if p.area < 400]; continue
            g = e.get("geometry")
            if e["type"] != "way" or not g or len(g) < 2: continue
            q = xy(g); l = shapely.LineString(q)
            if not l.intersects(Z): continue
            if t.get("highway") == "steps": marches.append(l)
            elif clos(q) and (t.get("landuse") in ("grass", "flowerbed") or t.get("leisure") == "garden") : vert.append(shapely.make_valid(shapely.Polygon(q)))
            elif f == "osm_sols.json" and clos(q) and (t.get("area") == "yes" or "area:highway" in t) and t.get("highway") in ("pedestrian", "footway", "living_street"): places.append((shapely.make_valid(shapely.Polygon(q)), NATURE.get(t.get("surface"), DALLES)))
            elif "highway" in t and t["highway"] not in ("elevator", "proposed", "construction"): axes.append((q, (NATURE.get(t["surface"], TROTTOIR) if "surface" in t else -1) if t["highway"] in ("footway", "pedestrian", "living_street", "path", "steps", "platform") else None))
    return places, axes, marches, vert


def jardins(Z):                                                    # jardins familiaux, cimetières, vergers, vignes : leur sol reste celui de la photo, sauf les allées
    r = []; xy = lambda g: np.array(JM.V([p["lon"] for p in g], [p["lat"] for p in g])).T
    for e in json.load(open(JM.B + "osm_jardins.json"))["elements"]:
        L = [e["geometry"]] if e["type"] == "way" else [m["geometry"] for m in e.get("members", []) if m.get("role") != "inner" and m.get("geometry")]
        for q in map(xy, L):
            if len(q) > 3 and (g := shapely.make_valid(shapely.Polygon(q))).intersects(Z): r.append(g)
    return shapely.union_all(r)


def parkings(Z):                                                   # les parkings en surface d'OpenStreetMap restent dessinés, même dans une parcelle
    r = []
    for e in json.load(open(JM.B + "osm_parcs.json"))["elements"]:
        t = e.get("tags", {})
        if t.get("amenity") != "parking" or t.get("parking", "surface") != "surface" or e["type"] != "way" or len(e.get("geometry") or []) < 4: continue
        q = np.array(JM.V([p["lon"] for p in e["geometry"]], [p["lat"] for p in e["geometry"]])).T
        if (g := shapely.make_valid(shapely.Polygon(q))).intersects(Z): r.append(g)
    return shapely.union_all(r)


def surfaces(Z):                                                   # chaussée et espace piéton de toute la zone, en polygones
    G = JM.G; Zm = Z.buffer(30); pres = lambda k: G[k][G["_" + k].query(Zm, predicate="intersects")]; places, axes, marches, vert = releve(Zm); i = G["_ch"].query(Zm, predicate="intersects"); pl = pres("place"); u = shapely.unary_union(G["ch"][i]); pl = pl[shapely.distance(pl, u) < 3]
    ch = shapely.unary_union([u, *shapely.buffer(pl, .25)]).buffer(2.5).buffer(-2.5); bat = shapely.unary_union(pres("bat")); eau = G["eau"].intersection(Zm).buffer(.3); pont = G["pont"].intersection(Zm)
    rues = [shapely.LineString(q["p"][:, :2]) for q in JM.JC.rues(60, Zm.bounds) if q["pos"] == 0]; rues = [l for l in rues if l.intersects(Zm)] + [shapely.LineString(q) for q, _ in axes]; axe = shapely.multilinestrings(rues); large = lambda m: shapely.union_all(shapely.buffer(np.array(rues), m, quad_segs=4))
    P = shapely.union_all([p for p, _ in places]) if places else shapely.Polygon(); pie = shapely.unary_union([large(22), P, ch.buffer(4)]).difference(shapely.unary_union([bat, eau])).difference(ch.difference(P.buffer(-1.5)))
    ch = ch.difference(bat.buffer(-.3)); fil = large(1.5); shapely.prepare(fil); pie = np.array([p for p in poly(shapely.simplify(pie, .05)) if p.area > 2]); pie = shapely.union_all(pie[shapely.intersects(fil, pie)]); rail = shapely.unary_union(pres("rail")); J = jardins(Zm); pie = pie if J.is_empty else pie.difference(J.buffer(-.5).difference(shapely.union_all([large(1.6), P, ch.buffer(2.5)]))); fer = cadastre.fermees(Zm, G["ligne"][G["_ch"].query(cadastre.boite(Zm), predicate="intersects")]).difference(shapely.union_all([P, large(1.6), parkings(Zm), rail]))
    vu = pie.difference(fer); vu = shapely.union_all([vu, bat.intersection(vu.buffer(2))]).buffer(.8, join_style="mitre").buffer(-.8, join_style="mitre").intersection(vu.buffer(1.7)).difference(shapely.union_all([bat, ch, eau])).buffer(-.25, join_style="mitre").buffer(.25, join_style="mitre")      # le cadastre s'écarte un peu des façades : la bande va jusqu'au mur
    return dict(ch=ch, pie=pie, vu=vu, places=places, axes=axes, marches=marches, vert=shapely.union_all(vert).difference(bat) if vert else shapely.Polygon(), bat=bat, rail=rail, pont=pont, axe=axe)


def grille(g, b, pas):                                             # masque d'une géométrie, ligne 0 au nord
    H, L = round((b[3] - b[1]) / pas), round((b[2] - b[0]) / pas); return rf.rasterize([(p, 1) for p in (poly(g) or [])] or [(shapely.Point(b[0] - 99, b[1] - 99), 1)], out_shape=(H, L), transform=from_origin(b[0], b[3], pas, pas), dtype="u1") > 0


def bilateral(z, m, pas, tours, ecart):                            # moyenne des voisins du masque, sans franchir une marche
    K = [(j, i) for j in range(-2, 3) for i in range(-2, 3)]
    for _ in range(tours):
        s = np.zeros_like(z); w = np.zeros_like(z)
        for j, i in K: v = np.roll(z, (j * pas, i * pas), (0, 1)); e = np.exp(-((v - z) / ecart) ** 2 - (i * i + j * j) / 5.) * np.roll(m, (j * pas, i * pas), (0, 1)); s += e * v; w += e
        z = np.where(m & (w > 1e-6), s / np.maximum(w, 1e-6), z)
    return z


def classe(z, m):                                                  # une nature de sol, lissée sans regarder les autres
    i = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True); f = z[tuple(i)]; med = ndi.median_filter(f, 13); d = f - med; lab, k = ndi.label((np.abs(d) > .10) & m); a = np.r_[0, np.bincount(lab.ravel(), minlength=k + 1)[1:]][lab]      # une bosse isolée de moins de 40 m² n'est pas du sol
    f = np.where((np.abs(d) <= .10) | (a < 160), med, f); return bilateral(bilateral(f, m, 2, 3, .12), m, 1, 2, .10)


def _dalle(q): return classe(*q).astype("f4")


def aplanit(z0, b, G):                                             # le terrain au pas de 50 cm, redressé dans l'espace public
    ch, pie = grille(G["ch"], b, .5), grille(G["pie"], b, .5); pie &= ~ch; esc = grille(shapely.unary_union(G["marches"]).buffer(3), b, .5) if G["marches"] else np.zeros_like(ch); libre = ~grille(G["bat"], b, .5); z = z0.astype("f4").copy()
    for _ in range(3):                                             # un mur de soutènement est une marche, pas un talus : chaque point va du côté le plus proche
        hi, lo = ndi.maximum_filter(z, 5), ndi.minimum_filter(z, 5); g = np.hypot(*np.gradient(z, .5)); m = (hi - lo > .6) & (ndi.maximum_filter(g, 3) > .9) & ~esc & libre; z = np.where(m, np.where(hi - z < z - lo, hi, lo), z)
    M = [ch & ~esc, pie & ~esc]
    H, L = z.shape; r = z.copy(); W = [(max(0, j - 64), min(H, j + 1064), max(0, i - 64), min(L, i + 1064), j, i) for j in range(0, H, 1000) for i in range(0, L, 1000)]; T = [(q, k) for q in W for k in (0, 1) if M[k][q[0]:q[1], q[2]:q[3]].any()]      # par dalles de 500 m, 32 m de recouvrement : la zone entière d'un bloc prenait 6 Go
    with mp.get_context("fork").Pool(int(os.environ.get("OUVRIERS", 3))) as p:
        for (q, k), f in zip(T, p.imap(_dalle, ((z[q[0]:q[1], q[2]:q[3]], M[k][q[0]:q[1], q[2]:q[3]]) for q, k in T))):
            y0, _, x0, _, j, i = q; f = f[j - y0:j - y0 + 1000, i - x0:i - x0 + 1000]; m = M[k][j:j + f.shape[0], i:i + f.shape[1]]; r[j:j + f.shape[0], i:i + f.shape[1]][m] = f[m]
    return r.astype("f4"), ch | pie


def lire(a, x, y, b, ordre=1): return ndi.map_coordinates(a, [(b[3] - y) / .5 - .5, (x - b[0]) / .5 - .5], order=ordre, mode="nearest")


def ecrit(nom, A):                                                 # en 2048 px, et en 1024 pour le téléphone et le rendu économe : les parts se moyennent, les natures non
    W = f"app/site/jumeau/tuiles/{nom}/revet"; Image.fromarray(A).save(W + ".webp", lossless=True, method=6)
    p = A[..., :2].reshape(N // 2, 2, N // 2, 2, 2).mean((1, 3)).round().astype("u1"); Image.fromarray(np.dstack([p, A[::2, ::2, 2]])).save(W + "_1024.webp", lossless=True, method=6)


def carte(nom, G):                                                 # la carte des revêtements d'un carré
    c = CADRES[nom]; Z = shapely.box(*c); k = 4 * N / (c[2] - c[0]); o = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2])
    def couvre(g):
        im = Image.new("L", (4 * N, 4 * N)); d = ImageDraw.Draw(im)
        for p in poly(shapely.intersection(g, Z.buffer(1))):
            d.polygon([((x - c[0]) * k, (c[3] - y) * k) for x, y in p.exterior.coords], fill=255); trou = [r for r in p.interiors]
            for r in trou: d.polygon([((x - c[0]) * k, (c[3] - y) * k) for x, y in r.coords], fill=0)
        return np.asarray(im.reduce(4))
    R, V = couvre(G["ch"].difference(G["pont"])), couvre(G["vu"].difference(G["pont"])); m = N; T = from_origin(c[0], c[3], 500 / N, 500 / N); seg = []      # le sens de pose et la nature viennent de l'axe piéton le plus proche, à défaut de la rue
    for q, n in G["axes"]:
        if n is not None and n >= 0: seg += [(a, e, n) for a, e in zip(q, q[1:])]
    def proche(S):                                                 # l'axe le plus proche de chaque point, et sa distance en mètres
        ids = rf.rasterize([(l, i + 1) for i, l in enumerate(S)], out_shape=(m, m), transform=T, dtype="i4", all_touched=True) if len(S) else np.zeros((m, m), "i4")
        if not ids.any(): return ids, np.full((m, m), 1e3)
        d, i = ndi.distance_transform_edt(ids == 0, return_indices=True); return ids[tuple(i)], d * 500 / N
    tous = [l for l in shapely.get_parts(G["axe"]) if l.distance(Z) < 20]; S = [(shapely.LineString([a, e]), a, e, n) for a, e, n in seg]; S = [s for s in S if s[0].distance(Z) < 20]; ids, loin = proche([s[0] for s in S]); ido, _ = proche(tous)
    ang = lambda a, e: int(round((math.degrees(math.atan2(e[1] - a[1], e[0] - a[0])) % 90) / 15)) % 6; Tn = np.array([0] + [s[3] for s in S], "u1"); Ta = np.array([0] + [ang(s[1], s[2]) for s in S], "u1"); To = np.array([0] + [ang(l.coords[0], l.coords[-1]) for l in tous], "u1"); su = loin < 15; n = np.where(su, Tn[ids], TROTTOIR).astype("u1"); a = np.where(su, Ta[ids], To[ido]).astype("u1")      # un axe au revêtement déclaré, à moins de 15 m, l'emporte sur les autres
    n = np.argmax([ndi.gaussian_filter((n == k).astype("f4"), 8) if (n == k).any() else np.zeros((m, m), "f4") for k in range(7)], 0).astype("u1")      # langues et îlots de moins de 2 à 3 m absorbés
    masque = lambda g: grille(shapely.intersection(g, Z), c, 500 / N)
    for p, t in G["places"]:
        if p.intersects(Z): q = masque(p); r = np.asarray(shapely.minimum_rotated_rectangle(p).exterior.coords); n[q] = t; a[q] = ang(r[0], r[1])
    n[masque(G["rail"])] = TRAM; lit = shapely.Polygon()
    for q, t in JM.G["tram"]:                                      # le lit de la voie prend le revêtement qu'OpenStreetMap déclare
        if t and q.distance(Z) < 5:
            if t in ("grass", "ground"): lit = shapely.union(lit, q.buffer(1.7, cap_style="flat"))
            elif t in NATURE: n[masque(q.buffer(1.7, cap_style="flat"))] = NATURE[t]
            elif t in ("asphalt", "unpaved"): n[masque(q.buffer(1.7, cap_style="flat"))] = TROTTOIR if t == "asphalt" else SABLE
    n[n == HERBE] = SABLE; champ = ndi.gaussian_filter((masque(shapely.union(G["vert"], lit)) | masque(JM.herbe(nom, o))).astype("f4"), 11); vert = champ > .5; V = np.maximum(V, (couvre(G["pie"].difference(G["pont"])) * np.clip((champ - .5) * 8, 0, 1)).astype("u1"))      # derrière la limite des parcelles, seule l'herbe reste dessinée
        # la nature du sol est connue au mètre : bord arrondi, sans festons
    A = np.stack([R, V, vert * np.uint8(128) + n * 16 + a], -1); ecrit(nom, places_sol_ouest.retouche(nom, places_sol.retouche(nom, A)))      # les places du centre, repeintes à la main
    return os.path.getsize(f"app/site/jumeau/tuiles/{nom}/revet.webp") // 1024, round(float((R > 127).mean()) * 100), round(float((V > 127).mean()) * 100)


def recoit(x): globals().update(x)


def livre(n):                                                      # sol.npz, sol.bin et revet.webp d'un carré
    if z is None: return n + " revêtements : %d Ko, chaussée %d %%, piéton %d %%" % carte(n, G) + f" {time.time() - t0:.0f} s"
    S = f"{D}{n}/"; c = CADRES[n]; o = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2])
    if not os.path.exists(S + "sol_brut.npz"): shutil.copy(S + "sol.npz", S + "sol_brut.npz")
    q = np.load(S + "sol_brut.npz"); v, f = q["v"].astype("f8"), q["f"]; x, y = v[:, 0] + o[0], v[:, 1] + o[1]; haut = np.abs(v[:, 2] - lire(z, x, y, b)) < .8; v[:, 2] += np.where(haut, lire(d, x, y, b), 0)
    dedans = haut & (lire(pub.astype("f4"), x, y, b) > .99) & (lire(w, x, y, b) > .999); v[:, 2] = np.where(dedans, lire(z + d, x, y, b), v[:, 2]); v = sous_ponts.abaisse(v, o)[0]; np.savez_compressed(S + "sol.npz", v=v.astype("f4"), f=f); fichiers.sol(f"app/site/jumeau/tuiles/{n}/sol.bin", v, f.astype("i8"), c[2] - c[0])
    return n + " revêtements : %d Ko, chaussée %d %%, piéton %d %%" % carte(n, G) + f" {time.time() - t0:.0f} s"


if __name__ == "__main__":
    seules = "cartes" in sys.argv; L = [n for n in sys.argv[1:] if n != "cartes"]; t0 = time.time(); JM.prepare(); fini = [n for n in CADRES if os.path.exists(f"{D}{n}/sol_brut.npz")]
    touche = lambda M: [n for n in fini if n not in M and any(max(abs(CADRES[n][k] - CADRES[q][k]) for k in (0, 1)) <= 500 for q in M)]; L += [] if seules else touche(L); tour = [] if seules else touche(L)      # les voisins déjà faits sont repris, sinon leur bord garde l'ancien sol ; ceux d'après servent d'appui, sans être réécrits
    B = np.array([CADRES[n] for n in L + tour]); b = (*B[:, :2].min(0), *B[:, 2:].max(0)); H, W = round((b[3] - b[1]) * 2), round((b[2] - b[0]) * 2); z = np.full((H, W), np.nan, "f4")
    for n in [] if seules else L + tour: c = CADRES[n]; j, i = round((b[3] - c[3]) * 2), round((c[0] - b[0]) * 2); q = np.load(f"{D}{n}_sol/terrain.npy"); z[j:j + q.shape[0], i:i + q.shape[1]] = q
    G = surfaces(shapely.union_all([shapely.box(*CADRES[n]) for n in L + tour])); print(len(L), "carrés :", *L, "; appui :", *tour); print("surfaces", round(time.time() - t0), "s")
    if seules: z = d = w = pub = None
    else: fait = ~np.isnan(z); z = np.where(fait, z, z[tuple(ndi.distance_transform_edt(~fait, return_distances=False, return_indices=True))]); s, pub = aplanit(z, b, G); bord = np.pad(fait, 1)[1:-1, 1:-1]; dist = ndi.distance_transform_edt(np.pad(fait, 1))[1:-1, 1:-1] * .5; w = np.clip((dist - 1) / 6, 0, 1); d = (s - z) * w; print("terrain", round(time.time() - t0), "s ; écarts dans l'espace public, centiles 5 50 95 : %.2f %.2f %.2f m" % tuple(np.percentile(d[pub], [5, 50, 95])))
    X = dict(z=z, d=d, w=w, pub=pub, b=b, G=G, V=JM.V, t0=t0)
    with mp.get_context("fork").Pool(min(int(os.environ.get("OUVRIERS", 4)), len(L)), recoit, (X,)) as p:
        for r in p.imap_unordered(livre, L): print(r, flush=True)
    f = "app/site/jumeau/tuiles/ile/ile.json"; j = json.load(open(f)); [j["carres"][n].update(revet=True) for n in L if n in j["carres"]]; open(f + ".tmp", "w").write(json.dumps(j, ensure_ascii=False, separators=(",", ":"))); os.replace(f + ".tmp", f)      # la page ne demande que les images déclarées
