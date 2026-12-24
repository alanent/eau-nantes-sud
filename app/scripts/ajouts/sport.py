"""Chantier « sport » : ce que les terrains de la maquette n'avaient pas encore.
    .venv/bin/python -I app/scripts/ajouts/sport.py           écrit app/site/jumeau/couches/ajouts/sport.json
    .venv/bin/python -I app/scripts/ajouts/sport.py voir      imprime aussi chaque candidat et ses mesures, pour régler les critères

1. Les mâts d'éclairage des stades et des terrains, relevés au LiDAR : à moins de 40 m d'un terrain, d'une piste ou d'un stade d'OpenStreetMap (osm_plat.json),
   les amas de points hauts (10 à 45 m), étroits et isolés. Le LiDAR voit la herse de projecteurs, rarement le fût : hauteur, place, largeur et sens de la herse sont mesurés.
2. Les grillages des courts de tennis et les pare-ballons : seulement là où le LiDAR voit une paroi mince (points entre 1,5 et 8 m) alignée sur un bord du terrain,
   et où OpenStreetMap (osm_clos.json) n'a pas déjà une clôture à moins de 1,5 m. Longueur et hauteur mesurées ; poteaux et lisses sont un dessin type.
   Le LiDAR traverse presque tous les grillages : il n'en reste que quelques morceaux.
3. Les modules des skateparks : ce que le LiDAR voit dépasser du sol (0,3 à 1,8 m) dans les contours sport=skateboard ; rectangle, hauteur et profil en long mesurés.
   La page dessine un skatepark en dalles qui suivent son sol (objets.js, terrain() : dessus 6 cm au-dessus du niveau écrit, suivant la pente s'il y en a une) : les modules sont posés dessus.
   Ce qui est au fond d'un bol n'est pas dessiné.
4. Les agrès de plein air (leisure=fitness_station, osm_ajouts.json) : place d'OpenStreetMap, forme type selon le genre écrit ; hauteur du LiDAR quand il les voit, et aussi place et sens quand il en voit la longueur.
   Pas de mur d'escalade : OpenStreetMap n'a ici que des falaises (carrière Misery, square Aubin), des salles et des jeux d'enfants.
Déjà dessinés ailleurs, donc écartés ici : les terrains, leurs lignes, buts, filets et paniers, les gradins (jumeau_objets.py, terrains), les mâts d'OpenStreetMap (hauts),
les clôtures d'OpenStreetMap (clos), les jeux d'enfants (jeux), le stade Marcel-Saupin (modelé à part).
Le fichier : mats [x, y, altitude, hauteur, cap de la herse, largeur de la herse, fût vu 0/1, distance au terrain, mâts de même hauteur autour,
herse : 2 largeur et sens mesurés, 1 largeur mesurée et sens supposé (face au terrain le plus proche), 0 tête trop ramassée : largeur type de 0,8 m et sens supposé] ·
grilles [x0, y0, x1, y1, altitude 0, altitude 1, hauteur, genre : 0 tennis, 1 derrière un but, 2 sur un long côté] ·
modules [x, y, altitude du pied, cap, longueur, largeur, [hauteurs au-dessus du sol le long du module], n° du skatepark (parcs), relevé pour tenir sur la dalle de la page] ·
agres [x, y, altitude, cap, genre (voir AGRES ; 0 : portique type), longueur, largeur, hauteur, source : 0 tout supposé, 1 hauteur au LiDAR, 2 place, hauteur, longueur et sens au LiDAR, 3 sens du tracé d'OpenStreetMap, n° de l'aire (aires) ou -1]."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import shapely
from scipy import ndimage as ndi
VOIR = "voir" in sys.argv                                            # imprime le détail des candidats, pour régler les critères
A1 = lambda v: round(float(v), 1); A2 = lambda v: round(float(v), 2)


def contour(e):
    """L'emprise d'un terrain d'OpenStreetMap (chemin fermé ou relation), dans le repère de la page ; None pour un nœud ou un tracé ouvert."""
    if e["type"] == "way":
        P = trace(e); return shapely.make_valid(shapely.Polygon(P)) if len(P) > 3 and np.allclose(P[0], P[-1]) else None
    if e["type"] == "relation":
        R = [shapely.Polygon(np.array([xy(q["lon"], q["lat"]) for q in m["geometry"]])) for m in e.get("members", []) if m.get("role") == "outer" and len(m.get("geometry", [])) > 3]
        return shapely.make_valid(shapely.union_all(R)) if R else None


def dehors(t): return t.get("indoor") == "yes" or t.get("covered") == "yes" or t.get("location") in ("indoor", "underground") or str(t.get("level", "0")) not in ("0", "0.0", "")


TERRAINS = []                                                        # (emprise, étiquettes, identifiant) des terrains, pistes et stades de plein air
for e in osm("osm_plat.json"):
    t = e["tags"]
    if t.get("leisure") in ("pitch", "track", "stadium") and not dehors(t):
        p = contour(e)
        if p is not None and not p.is_empty and p.area > 4: TERRAINS.append((p, t, f"{e['type']}/{e['id']}"))
BATI_A, BATI = batiments()
def sous_toit(p): return sum(p.intersection(BATI[i]).area for i in BATI_A.query(p)) > .4 * p.area
TERRAINS = [q for q in TERRAINS if not sous_toit(q[0])]
JEU = [q for q in TERRAINS if q[1].get("leisure") == "pitch" and q[1].get("sport") not in ("boules", "table_tennis", "skateboard") and q[0].area > 60]      # là où l'on joue au ballon ou à la raquette


def autour(zone, hmin, hmax, classes=(1, 64, 67)):
    """Les points du LiDAR hors sol (x, y, h) de la zone, tous carrés confondus."""
    X, Y, H = [], [], []; x0, y0, x1, y1 = zone.bounds
    for n in LIVRES:
        b = CADRES[n]
        if b[0] - O[0] > x1 or b[2] - O[0] < x0 or b[1] - O[1] > y1 or b[3] - O[1] < y0: continue
        N = nuage(n); m = np.isin(N["k"], classes) & (N["h"] > hmin) & (N["h"] < hmax) & (N["x"] > x0) & (N["x"] < x1) & (N["y"] > y0) & (N["y"] < y1)
        if m.any(): m[m] = shapely.contains_xy(zone, N["x"][m], N["y"][m]); X.append(N["x"][m]); Y.append(N["y"][m]); H.append(N["h"][m])
    return (np.concatenate(X).astype(float), np.concatenate(Y).astype(float), np.concatenate(H).astype(float)) if X else (np.zeros(0), np.zeros(0), np.zeros(0))


def amas(x, y, pas=.5, gonfle=True):
    """Range les points en amas qui se touchent (grille de `pas` mètres) : la liste des indices de chaque amas."""
    if not len(x): return []
    gx = ((x - x.min()) / pas).astype(int) + 1; gy = ((y - y.min()) / pas).astype(int) + 1; G = np.zeros((gy.max() + 2, gx.max() + 2), bool); G[gy, gx] = True
    lab, _ = ndi.label(ndi.binary_dilation(G, np.ones((3, 3))) if gonfle else G, np.ones((3, 3))); l = lab[gy, gx]; o = np.argsort(l, kind="stable"); return np.split(o, np.flatnonzero(np.diff(l[o])) + 1)


# ------------------------------------------------------------------ 1. les mâts d'éclairage
def routes(zone):
    """Les chaussées de la BD TOPO (data/jumeau/brut/routes.geojson) près de la zone : un lampadaire de rue se tient au bord d'une chaussée."""
    x0, y0, x1, y1 = zone.bounds; R = []
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        p = f["properties"]; c = np.array(f["geometry"]["coordinates"], float)[:, :2] - O
        if p["nature"] in ("Sentier", "Chemin", "Escalier", "Bac ou liaison maritime", "Route empierrée") or c[:, 0].max() < x0 or c[:, 0].min() > x1 or c[:, 1].max() < y0 or c[:, 1].min() > y1: continue
        R.append(shapely.LineString(c).buffer((p.get("largeur_de_chaussee") or 5) / 2))
    return shapely.union_all(R)


def mats():
    """Les amas de points de plus de 7 m, hauts de 9,5 à 45 m et larges de 3 m au plus, à moins de 40 m d'un terrain. Un mât : une tête plate et étroite (la herse), isolée, avec ou sans fût.
    Écartés : ce qui est dans un terrain (poteaux de rugby), contre un bâtiment, déjà dans hauts.json, large ou épais (cage de lancer, arbre, lampadaire à crosse), entouré d'autres points hauts,
    petit et loin du terrain ou au bord d'une chaussée (lampadaire de rue), pris dans les arbres ou vu par trop peu de points, sauf si deux mâts sûrs du même stade ont la même hauteur à 40 cm près."""
    Z = shapely.union_all([p for p, t, _ in TERRAINS if p.area > 60 and t.get("sport") not in ("boules", "table_tennis")]).buffer(40)
    DEDANS = shapely.union_all([p.buffer(-1.5) for p, t, _ in JEU]); BORD = shapely.union_all([p for p, t, _ in JEU] + [p for p, t, _ in TERRAINS if t.get("leisure") == "track"])
    CIBLES = [p for p, t, _ in JEU] + [p for p, t, _ in TERRAINS if t.get("leisure") == "track"]; RUE = routes(Z); deja = json.load(open(W + "hauts.json")); bilan = {}; out = []; doute = []; plus = []; SAUPIN = shapely.union_all([p for p, t, _ in TERRAINS if "Saupin" in t.get("name", "")] + [shapely.Point(2176, 690).buffer(1)]).buffer(25)
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    X, Y, H = autour(Z.buffer(10), 1., 50.); hi = H > 7.
    for I in amas(X[hi], Y[hi]):
        xs, ys, hs = X[hi][I], Y[hi][I], H[hi][I]
        if len(hs) < 8: continue
        h = float(np.percentile(hs, 99.5)); w = float(max(np.ptp(xs), np.ptp(ys)))
        if not 9.5 <= h <= 45 or w > 6: continue
        te = hs > h - 3.5; cx, cy = float(np.median(xs[te])), float(np.median(ys[te])); p = shapely.Point(cx, cy)
        if not Z.contains(p) or carre(cx, cy) is None: continue
        d = np.hypot(X - cx, Y - cy); fut = (d < 1.2) & (H > 1.5) & (H < h - 3.5); nf = int(fut.sum()); suite = len(np.unique((H[fut] / 2).astype(int))) / max(1, int((h - 5) / 2)); vu = nf >= 6 and suite >= .5
        if vu: cx, cy = float(np.median(X[fut])), float(np.median(Y[fut])); p = shapely.Point(cx, cy)
        tx, ty = xs[te] - xs[te].mean(), ys[te] - ys[te].mean(); va, ve = np.linalg.eigh(np.cov(np.c_[tx, ty].T)) if te.sum() > 3 else (np.zeros(2), np.eye(2)); e0, e1 = np.sqrt(np.maximum(va, 0)); ax = ve[:, 1]; ep = float(np.percentile(hs[te], 95) - np.percentile(hs[te], 5))
        vois = int(((d > max(2.5, w * .7)) & (d < 9) & (H > max(7, .5 * h))).sum())
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False); r = np.array([4., 6.]); rx = (cx + np.outer(r, np.cos(a))).ravel(); ry = (cy + np.outer(r, np.sin(a))).ravel(); iso = float(np.mean(dessus(rx, ry) - sol(rx, ry) > .5 * h))
        dp = float(BORD.distance(p)); dr = float(RUE.distance(p)) if not RUE.is_empty else 99.
        if VOIR: print("   mât ? x=%.1f y=%.1f h=%.1f w=%.1f n=%d tête=%d fût=%d suite=%.1f e=%.2f/%.2f ép=%.1f voisins=%d iso=%.2f terrain=%.1f rue=%.1f" % (cx, cy, h, w, len(hs), te.sum(), nf, suite, e1, e0, ep, vois, iso, dp, dr))
        if DEDANS.contains(p): note("dans un terrain (poteaux de rugby, filets)"); continue
        if SAUPIN.contains(p): note("stade Marcel-Saupin (il a son modèle)"); continue
        if dans_bati(cx, cy, 2.): note("contre un bâtiment"); continue
        if any(np.hypot(cx - q["x"], cy - q["y"]) < 8 for q in deja): note("déjà dessinés (mâts d'OpenStreetMap)"); continue
        if w > 3. or e1 > 1.1 or e0 > .5 or ep > 2.6: note("tête trop large ou trop épaisse (cage de lancer, arbre, lampadaire à crosse)"); continue
        if vois > 3: note("pas isolés (grue, échafaudage, arbre)"); continue
        if h < 14 and dp > 6.: note("petits mâts loin du terrain"); continue
        if h < 14 and dr < 3. and dp > 1.: note("lampadaires de rue"); continue
        c = min(CIBLES, key=lambda g: g.distance(p)).centroid; vers = float(np.arctan2(c.y - cy, c.x - cx))      # le terrain qu'il éclaire : le plus proche
        cap = float(np.arctan2(ax[1], ax[0]) + np.pi / 2) if e1 > 2 * max(e0, .12) and e1 > .35 else vers      # la herse est en travers de son grand axe
        if np.cos(cap - vers) < 0: cap += np.pi                                                                         # et elle regarde le terrain
        large = e1 > .35; droit = large and e1 > 2 * max(e0, .12)      # la tête est-elle assez étalée pour qu'on mesure sa largeur, assez allongée pour qu'on mesure son sens ?
        L = float(np.clip(np.ptp(tx * ax[0] + ty * ax[1]), .6, 3.)) if large else .8
        q = [A1(cx), A1(cy), A2(sol(cx, cy)[0]), A1(h), A2((cap + np.pi) % (2 * np.pi) - np.pi), A1(L), int(vu), A1(dp)]
        (out if te.sum() >= 9 and iso <= .35 else doute).append(q + [int(te.sum()) + nf, iso, 2 if droit else 1 if large else 0])
    for q in doute:                                                  # peu de points, ou pris dans les arbres : gardé seulement si deux mâts sûrs du même stade ont la même hauteur
        if sum(abs(o[3] - q[3]) <= .4 and np.hypot(o[0] - q[0], o[1] - q[1]) < 200 for o in out) >= 2 and q[8] >= 8: plus.append(q)
        else: note("trop peu de points" if q[9] <= .35 else "pris dans les arbres ou les toits")
    bilan["gardés"] = len(out); bilan["gardés parce qu'ils ont la hauteur de leurs voisins"] = len(plus); herse = [q[10] for q in out + plus]; out = [q[:8] for q in out + plus]
    for q in out: q.append(int(sum(abs(o[3] - q[3]) <= .6 and np.hypot(o[0] - q[0], o[1] - q[1]) < 250 for o in out)) - 1)      # combien de mâts de même hauteur autour : un mât seul est moins sûr
    for q, v in zip(out, herse): q.append(v)                                                                                 # ce qui est mesuré de la herse
    return out, bilan


# ------------------------------------------------------------------ 2. les grillages et les pare-ballons
BALLON = ("soccer", "multi", "basketball", "handball", "rugby_union", "american_football", "volleyball", "hockey", "football", "baseball", "cricket", "beachvolleyball", "futsal", "team_handball")


def grilles():
    """Sur chaque bord d'un terrain rectangulaire (de 1,6 m en dedans à 2,8 m en dehors), la paroi mince que le LiDAR voit : points de 1,5 à 8 m alignés sur 8 m au moins, 2,6 m de haut au moins.
    Le LiDAR traverse presque toujours un grillage : il n'en voit que les parties denses (brise-vent, filet serré, lisse haute). Seules ces parties sont dessinées, pas le tour entier du terrain.
    Écartés : ce qu'OpenStreetMap a déjà en clôture, mur ou haie à moins de 1,5 m, ce qui est à moins de 2,5 m d'un bâtiment (façades), les bandes épaisses (haies), les buts et les abris de touche (moins de 2,6 m ou de 8 m),
    les lignes de moins de 12 points hauts ou de moins de 1,2 point par mètre (un fil, quelques échos : pas assez pour dire qu'il y a une paroi)."""
    CLOS = shapely.union_all([shapely.LineString(trace(e)) for e in osm("osm_clos.json") if e["type"] == "way" and len(e.get("geometry") or []) >= 2]).buffer(1.5)
    bilan = {}; out = []; pris = shapely.Polygon(); R = []
    def note(k, v=1): bilan[k] = bilan.get(k, 0) + v
    for p, t, ident in JEU:
        sp = (t.get("sport") or "").split(";"); genre = 0 if "tennis" in sp else 1 if set(sp) & set(BALLON) else None
        if genre is None or p.geom_type != "Polygon" or carre(p.centroid.x, p.centroid.y) is None: continue
        r = p.minimum_rotated_rectangle
        if p.area / max(r.area, .1) < .86: note("terrains sans bords droits"); continue
        q = np.array(r.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]; a, b = (a, b) if np.hypot(*a) >= np.hypot(*b) else (b, a); L, l = float(np.hypot(*a)), float(np.hypot(*b)); a, b = a / L, b / l; m = q.mean(0)
        if L < 10: continue
        X, Y, H = autour(r.buffer(11), .3, 9.)
        if len(X) < 20: continue
        for tg, nr, dl, dw, bout in ((a, b, L / 2, l / 2, 0), (a, -b, L / 2, l / 2, 0), (b, a, l / 2, L / 2, 1), (b, -a, l / 2, L / 2, 1)):      # les deux longs côtés, puis les deux bouts (derrière les buts)
            S0 = (X - m[0]) * tg[0] + (Y - m[1]) * tg[1]; D0 = (X - m[0]) * nr[0] + (Y - m[1]) * nr[1] - dw; mm = (D0 > -1.6) & (D0 < 2.8) & (np.abs(S0) < dl + 4); S0, D0, Hh = S0[mm], D0[mm], H[mm]; libre = np.ones(len(S0), bool)
            for _ in range(2):                                       # deux parois au plus par côté
                hautp = libre & (Hh > 1.5) & (Hh < 8.)
                if hautp.sum() < 12: break
                best = None
                for th in np.radians(np.arange(-3, 3.01, .5)):        # le bord d'OpenStreetMap peut être tourné d'un ou deux degrés
                    d = D0[hautp] * np.cos(th) - S0[hautp] * np.sin(th); k = np.round(d / .25).astype(int); c = np.round(S0[hautp]).astype(int); u = np.unique(np.c_[k, c], axis=0); kk, nb = np.unique(u[:, 0], return_counts=True); j = nb.argmax()
                    if best is None or nb[j] > best[0]: best = (int(nb[j]), th, kk[j] * .25)
                nbc, th, d0 = best
                if nbc < 6: break
                d = D0 * np.cos(th) - S0 * np.sin(th) - d0; pres = np.abs(d) < .35; lig = pres & hautp; cs = np.unique(np.round(S0[lig]).astype(int)); libre &= np.abs(d) > .8
                runs = np.split(cs, np.flatnonzero(np.diff(cs) > 3) + 1)      # des trous de 3 m au plus : un portail, un point manquant
                for run in runs:
                    s0, s1 = float(run[0]) - .5, float(run[-1]) + .5
                    if s1 - s0 < 6 or len(run) < .65 * (s1 - s0): continue
                    w = pres & (S0 >= s0) & (S0 <= s1); wl = (np.abs(d) < 1.2) & (S0 >= s0) & (S0 <= s1) & (Hh > 1.5)
                    ht = float(np.percentile(Hh[w], 96)); mince = float((np.abs(d[wl]) < .35).mean()); bas = float((Hh[w] < .6 * ht).mean())
                    P0 = m + tg * s0 + nr * (dw + (d0 + s0 * np.sin(th)) / np.cos(th)); P1 = m + tg * s1 + nr * (dw + (d0 + s1 * np.sin(th)) / np.cos(th))
                    if VOIR: print("   paroi ? %s %s côté=%d (%.0f, %.0f)-(%.0f, %.0f) long=%.0f h=%.1f mince=%.2f bas=%.2f écart=%.1f" % (ident, t.get("sport"), bout, *P0, *P1, s1 - s0, ht, mince, bas, d0))
                    if ht < 2.6 or s1 - s0 < 8: note("moins de 2,6 m de haut ou de 8 m de long (buts, abris de touche, voitures)"); continue
                    if mince < .7: note("bandes épaisses (haies, buissons, camions)"); continue
                    if ht > 4.5 and bas < .1: note("points tous en l'air (câble, bord de toit)"); continue
                    nh = int((lig & (S0 >= s0) & (S0 <= s1)).sum())
                    if nh < 12 or nh < 1.2 * (s1 - s0): note("trop peu de points (moins de 12, ou de 1,2 par mètre)"); continue
                    R.append((s1 - s0, P0, P1, ht, genre if genre == 0 else 1 + (1 - bout), ident))
    for lg, P0, P1, ht, genre, ident in sorted(R, key=lambda r: -r[0]):      # les plus longues d'abord ; ce qui reste d'une paroi déjà prise par le terrain voisin n'est pas redessiné
        g = shapely.LineString([P0, P1]); reste = g.difference(pris); avant = g.length
        reste = reste.difference(CLOS); note("m déjà dans OpenStreetMap (clôtures, murs, haies)", round(avant - reste.length) if not pris.intersects(g) else 0)
        for i in BATI_A.query(g.buffer(2.5)): reste = reste.difference(BATI[i].buffer(2.5))      # une façade vue de biais ressemble à une paroi
        for seg in (reste.geoms if hasattr(reste, "geoms") else [reste]):
            if seg.is_empty or seg.length < 4: continue
            c = np.array(seg.coords); z = sol(c[[0, -1], 0], c[[0, -1], 1])
            if min(z) < -50 or carre(*c[0]) is None or carre(*c[-1]) is None: continue
            out.append([A1(c[0, 0]), A1(c[0, 1]), A1(c[-1, 0]), A1(c[-1, 1]), A2(z[0]), A2(z[1]), A1(min(ht, 8.)), genre]); pris = pris.union(seg.buffer(1.2, cap_style="flat").union(shapely.Point(c[0]).buffer(.6)).union(shapely.Point(c[-1]).buffer(.6)))
    bilan["gardées"] = len(out); return out, bilan


# ------------------------------------------------------------------ 3. les modules des skateparks, 4. les agrès
def volumes(pol, hmin, hmax, gonfle=False, mini=5):
    """Les amas de points du LiDAR dans un contour : pour chacun son rectangle (centre, cap, longueur, largeur, d'après ses axes principaux) et ses points (x, y, altitude, hauteur)."""
    out = []; x0, y0, x1, y1 = pol.bounds
    for n in {carre(x, y) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), (pol.centroid.x, pol.centroid.y))} - {None}:
        N = nuage(n); m = np.isin(N["k"], (1, 64, 67)) & (N["h"] > hmin) & (N["h"] < hmax) & (N["x"] > x0) & (N["x"] < x1) & (N["y"] > y0) & (N["y"] < y1)
        if m.any(): m[m] = shapely.contains_xy(pol, N["x"][m], N["y"][m])
        X, Y, Z, H = (N[k][m].astype(float) for k in "xyzh")
        for I in amas(X, Y, .5, gonfle):
            if len(I) < mini: continue
            x, y = X[I], Y[I]; c = np.array([x.mean(), y.mean()]); va, ve = np.linalg.eigh(np.cov(np.c_[x - c[0], y - c[1]].T)); ax = ve[:, 1]; u = (x - c[0]) * ax[0] + (y - c[1]) * ax[1]; v = -(x - c[0]) * ax[1] + (y - c[1]) * ax[0]
            u0, u1 = np.percentile(u, [1, 99]); v0, v1 = np.percentile(v, [2, 98]); c = c + ax * (u0 + u1) / 2 + np.array([-ax[1], ax[0]]) * (v0 + v1) / 2
            out.append(dict(x=float(c[0]), y=float(c[1]), cap=float(np.arctan2(ax[1], ax[0])), L=float(u1 - u0) + .2, l=float(v1 - v0) + .2, u=u - (u0 + u1) / 2, z=Z[I], h=H[I], n=len(I), cases=len(np.unique(np.c_[(x / .5).astype(int), (y / .5).astype(int)], axis=0))))
    return out


def pied(q, marge=.8):
    """Le niveau du sol autour d'un rectangle : la médiane des altitudes du sol relevées sur son pourtour, à `marge` mètres."""
    c, s_ = np.cos(q["cap"]), np.sin(q["cap"]); a, b = q["L"] / 2 + marge, q["l"] / 2 + marge; t = np.linspace(-1, 1, 7); U = np.r_[t * a, t * a, np.full(7, -a), np.full(7, a)]; V = np.r_[np.full(7, -b), np.full(7, b), t * b, t * b]
    z = sol(q["x"] + U * c - V * s_, q["y"] + U * s_ + V * c); z = z[z > -50]; return float(np.median(z)) if len(z) else None


def au_fond(x, y, zb, monte=.8):
    """Vrai si le point est au fond d'un creux fermé (un bol) : le sol remonte d'au moins `monte` mètres, à moins de 12 m, dans 12 directions sur 16 au moins."""
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); r = np.arange(3., 12.1, 1.5); g = sol((x + np.outer(r, np.cos(a))).ravel(), (y + np.outer(r, np.sin(a))).ravel()).reshape(len(r), 16)
    return int((g.max(0) >= zb + monte).sum()) >= 12


def modules():
    """Dans chaque skatepark de plein air, ce que le LiDAR voit dépasser du sol de 0,3 à 1,8 m : murets, tables, plans inclinés, barres. Rectangle et hauteur au-dessus du sol voisin (le long du module, tranche par tranche) mesurés.
    Les grandes formes de béton (bols, courbes, talus) sont classées « sol » par le LiDAR : elles sont dans le relief, pas ici.
    Écartés : ce qui fait moins de 1,5 m de long (un skateur, une poubelle), plus de 1,8 m de haut (arbre, mât), ce qui est court, étroit et haut de plus de 90 cm (des gens debout ou assis),
    ce que le LiDAR voit par moins de 12 points ou de 5 cases, les longues lignes minces du pourtour (clôtures), les amas épars et les lignes courbes (bord de bol, muret en arc : un rectangle plein les trahirait),
    et ce qui est au fond d'un bol, où le LiDAR confond l'objet et la paroi."""
    CLOS = shapely.union_all([shapely.LineString(trace(e)) for e in osm("osm_clos.json") if e["type"] == "way" and len(e.get("geometry") or []) >= 2]).buffer(1.)
    dalles = [(shapely.Polygon(np.array(q["t"]).reshape(-1, 2), [np.array(i).reshape(-1, 2) for i in q.get("tr") or []]).buffer(0), q) for q in json.load(open(W + "terrains.json")) if q.get("s") == "skateboard" and q.get("t")]      # les dalles que la page dessine déjà (jumeau_objets.py, terrains) : un skatepark en a plusieurs, une par marche, ou une seule, inclinée
    def niveau(q, x, y): u, v = x - q["x"], y - q["y"]; a, b, c = q.get("pc") or (0, 0, 0); return q["z"] + .06 + q.get("px", 0) * u + q.get("py", 0) * v + a * u * u + b * u * v + c * v * v      # le dessus d'une dalle en un point, comme terrain() dans objets.js
    out = []; parcs = []; bilan = {}; vus = set()
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    for p, t, ident in TERRAINS:
        if "skateboard" not in (t.get("sport") or "").split(";") or ident in vus or p.geom_type != "Polygon" or carre(p.centroid.x, p.centroid.y) is None: continue
        vus.add(ident); avant = len(out)
        for q in volumes(p, .3, 4.):
            ht = float(np.percentile(q["h"], 90)); plein = q["cases"] * .25 / (q["L"] * max(q["l"], .5))      # la part du rectangle où le LiDAR voit quelque chose
            if q["L"] < 1.5: note("moins de 1,5 m de long"); continue
            if ht > 1.8: note("plus de 1,8 m de haut (arbre, mât, personne)"); continue
            if q["L"] < 2.5 and q["l"] < 1. and float(np.median(q["h"])) > .9: note("courts, étroits et hauts de plus de 90 cm (des gens)"); continue
            if q["n"] < 12 or q["cases"] < 5: note("moins de 12 points ou de 5 cases (pas assez pour dire ce que c'est)"); continue
            if plein < .3 or (q["l"] > 2. and plein < .6): note("amas épars ou lignes courbes (bord de bol, muret en arc)"); continue
            if CLOS.contains(shapely.Point(q["x"], q["y"])) and q["L"] > 4 * q["l"]: note("clôtures du pourtour"); continue
            zb = pied(q)
            if zb is None: continue
            if au_fond(q["x"], q["y"], zb): note("au fond d'un bol"); continue
            nb = int(np.clip(q["L"] // 1.5, 1, 5)); k = np.clip(((q["u"] / q["L"] + .5) * nb).astype(int), 0, nb - 1); c_, s_ = np.cos(q["cap"]), np.sin(q["cap"]); ui = ((np.arange(nb) + .5) / nb - .5) * q["L"]; v_ = q["l"] / 2 + .8
            cote = np.maximum(sol(q["x"] + ui * c_ + v_ * s_, q["y"] + ui * s_ - v_ * c_), sol(q["x"] + ui * c_ - v_ * s_, q["y"] + ui * s_ + v_ * c_))      # le sol de part et d'autre de chaque tranche, le plus haut des deux : la hauteur ne dépend ni de la pente en long, ni d'un bol qui s'ouvre d'un côté
            prof = [float(np.median(q["z"][k == i]) - cote[i]) if (k == i).sum() >= 2 and cote[i] > -50 else None for i in range(nb)]; bon = [v for v in prof if v is not None]
            if not bon or max(bon) < .3: note("moins de 30 cm de haut"); continue
            prof = [float(np.clip(v if v is not None else np.median(bon), .15, 1.6)) for v in prof]
            if max(prof) - min(prof) < .25: prof = [float(np.median(prof))]      # un dessus plat : une seule hauteur
            zd = max([zb] + [niveau(d, q["x"], q["y"]) for p_, d in dalles if p_.contains(shapely.Point(q["x"], q["y"]))])      # posé sur la dalle que la page dessine à cet endroit
            out.append([A1(q["x"]), A1(q["y"]), A2(zd), A2(q["cap"]), A1(q["L"]), A1(max(q["l"], .1)), [A2(v) for v in prof], len(parcs), A1(zd - zb)]); note("gardés")
        if len(out) > avant: parcs.append(t.get("name") or "")
        else: out = out[:avant]
    return out, parcs, bilan


AGRES = {"horizontal_bar": 1, "parallel_bars": 2, "horizontal_ladder": 3, "balance_beam": 4, "push-up": 5, "sit-up": 6, "wall_bars": 7, "stairs": 8, "sign": 9, "slackline": 10, "rings": 1, "chin-up": 1, "pull-up": 1, "dips": 2, "beam": 4}
NOMS = {"horizontal_bar": "barre fixe", "parallel_bars": "barres parallèles", "horizontal_ladder": "échelle horizontale", "balance_beam": "poutre d'équilibre", "push-up": "appuis pour pompes", "sit-up": "banc à abdominaux", "wall_bars": "espalier", "stairs": "marches", "sign": "panneau", "slackline": "sangle d'équilibre", "rings": "anneaux"}
TYPE = {0: (1.6, .2, 1.4), 1: (1.6, .2, 2.3), 2: (2.2, .6, 1.3), 3: (3.0, .9, 2.3), 4: (3.0, .15, .35), 5: (1.2, .6, .5), 6: (1.8, .6, .7), 7: (1.6, .2, 2.4), 8: (1.2, 1.0, .6), 9: (.1, .7, 1.8), 10: (8., .1, .6)}      # dimensions types (longueur, largeur, hauteur) quand le LiDAR ne voit pas l'agrès


def agres():
    """Les agrès de plein air d'OpenStreetMap (leisure=fitness_station). Un nœud : un agrès à la forme de son genre écrit, sinon un portique type ; place, hauteur, longueur et sens du LiDAR quand il le voit à moins de 2 m.
    Une aire : un portique par volume que le LiDAR y voit (1,6 à 2,8 m de haut, 1,5 à 7 m de long), à ses dimensions relevées. Écartés : hors carrés, à l'intérieur, dans un bâtiment, en double."""
    out = []; aires = []; bilan = {}; bouge = []; E = [e for e in osm("osm_ajouts.json", leisure="fitness_station") if not dehors(e["tags"])]
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    def vu(x, y, r):                                                 # le volume du LiDAR le plus proche du point, à moins de r mètres
        V = [q for q in volumes(shapely.Point(x, y).buffer(r + 1.5), .4, 3.2, True, 4) if np.hypot(q["x"] - x, q["y"] - y) < r and q["L"] < 7]; return min(V, key=lambda q: np.hypot(q["x"] - x, q["y"] - y)) if V else None
    def dedans(p, o, m=.5):                                          # le point est-il dans le rectangle de l'agrès o ?
        c, s_ = np.cos(o[3]), np.sin(o[3]); u = (p[0] - o[0]) * c + (p[1] - o[1]) * s_; v = -(p[0] - o[0]) * s_ + (p[1] - o[1]) * c; return abs(u) < o[5] / 2 + m and abs(v) < o[6] / 2 + m
    for e in sorted(E, key=lambda e: e["type"] == "node"):           # les aires d'abord : leurs volumes sont mesurés
        t = e["tags"]; p = place(e); genres = [g for g in (t.get("fitness_station") or "").split(";") if g]
        if p is None or carre(*p) is None: note("hors carrés"); continue
        if dans_bati(*p, .3): note("dans un bâtiment"); continue
        P = trace(e); aire = shapely.Polygon(P) if e["type"] == "way" and len(P) > 3 and np.allclose(P[0], P[-1]) else None
        if aire is not None and aire.area > 12:                      # une aire d'agrès : ce que le LiDAR y voit
            ia = len(aires); n0 = len(out)
            for q in volumes(aire.buffer(.5), .4, 3.2, True, 4):
                ht = float(np.percentile(q["h"], 97))
                if q["L"] < 1.5 or ht < 1.6: note("volumes de moins de 1,5 m de long ou de 1,6 m de haut dans une aire (pas sûrs : un banc, des gens)"); continue
                if q["L"] > 7 or q["l"] > 4 or ht > 2.8: note("volumes trop grands dans une aire (arbre, abri)"); continue
                if any(np.hypot(q["x"] - o[0], q["y"] - o[1]) < max(1.5, o[5] / 2 + .5) for o in out): note("en double"); continue
                out.append([A1(q["x"]), A1(q["y"]), A2(sol(q["x"], q["y"])[0]), A2(q["cap"]), 0, A1(q["L"]), A1(max(q["l"], .15)), A1(ht), 2, ia]); note("volumes vus dans une aire")
            if len(out) > n0: aires.append(", ".join(NOMS[g] for g in genres if g in NOMS))      # un genre sans nom français n'est pas affiché
            else: note("aires où le LiDAR ne voit rien")
            continue
        k = next((AGRES[g] for g in genres if g in AGRES), 0); L, l, h = TYPE[k]; s = 0; cap = 0.
        o = next((o for o in out if dedans(p, o, .5 if o[9] >= 0 else 0.)), None)
        if o is not None and k != 9:                                  # déjà là : le volume relevé de l'aire, qui prend le genre écrit sur le nœud
            if o[9] >= 0 and genres and genres[0] in NOMS and NOMS[genres[0]] not in aires[o[9]]: aires[o[9]] = ", ".join(filter(None, [aires[o[9]], NOMS[genres[0]]]))
            note("nœuds déjà dans un volume relevé, ou en double"); continue
        if e["type"] == "way" and len(P) >= 2: d = P[-1] - P[0] if not np.allclose(P[0], P[-1]) else P[1] - P[0]; cap = float(np.arctan2(d[1], d[0])); L = float(np.clip(np.hypot(*d), 1., 30.)) if k == 10 else L; s = 3      # un tracé : son sens est connu
        q = vu(*p, 2.) if k not in (9, 10) else None
        if q is not None and (.8 < float(np.percentile(q["h"], 97)) < 2.6 if k == 0 else .5 * h < float(np.percentile(q["h"], 97)) < 1.6 * h):
            h = float(np.percentile(q["h"], 97)); s = 1
            if q["L"] > 1.2 and q["L"] > 1.6 * q["l"] and carre(q["x"], q["y"]) is not None and not dans_bati(q["x"], q["y"], .3):
                cap = q["cap"]; s = 2; L = q["L"] if k in (0, 3, 4) else L; l = max(q["l"], l) if k == 0 else l
                bouge.append(float(np.hypot(q["x"] - p[0], q["y"] - p[1]))); p = (q["x"], q["y"])      # le volume vu est à un mètre du point d'OpenStreetMap : c'est sa place à lui qu'on garde
        out.append([A1(p[0]), A1(p[1]), A2(sol(*p)[0]), A2(cap), k, A1(L), A1(l), A1(h), s, -1]); note("nœuds")
    if bouge: bilan["nœuds ramenés sur le volume vu au LiDAR (écart médian, en m)"] = round(float(np.median(bouge)), 1)
    return out, aires, bilan


if __name__ == "__main__":
    M, bm = mats(); G, bg = grilles(); K, parcs, bk = modules(); F, aires, bf = agres()
    print("mâts :", len(M), bm, "· fût vu :", sum(q[6] for q in M), "· herse : largeur et sens mesurés, largeur seule, rien :", [sum(q[9] == k for q in M) for k in (2, 1, 0)], "· sans voisin de même hauteur :", sum(q[8] == 0 for q in M))
    print("parois :", len(G), bg, "· %.0f m en tout" % sum(np.hypot(q[2] - q[0], q[3] - q[1]) for q in G), "· tennis, derrière les buts, sur les côtés :", [sum(q[7] == k for q in G) for k in (0, 1, 2)])
    print("modules de skatepark :", len(K), bk, "·", parcs, "· relevés de plus de 50 cm pour tenir sur la dalle :", sum(q[8] > .5 for q in K))
    print("agrès :", len(F), bf, "· forme et taille types :", sum(q[8] in (0, 3) for q in F), "· hauteur au LiDAR :", sum(q[8] == 1 for q in F), "· hauteur, longueur et sens au LiDAR :", sum(q[8] == 2 for q in F))
    ecrit("sport", {"mats": M, "grilles": G, "modules": K, "parcs": parcs, "agres": F, "aires": aires}, f"· {len(M)} mâts, {len(G)} parois, {len(K)} modules, {len(F)} agrès")
