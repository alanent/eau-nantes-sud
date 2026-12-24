"""Les tombes basses et les croix : ce que le LiDAR ne fait pas ressortir dans les cimetières (tombes.bin ne garde que les monuments hauts).
    .venv/bin/python -I app/scripts/ajouts/cimetieres.py                       écrit app/site/jumeau/couches/ajouts/cimetieres.json
    .venv/bin/python -I app/scripts/ajouts/cimetieres.py controle x y rayon nom     deux images dans data/jumeau/objets/ajouts/ : la photo, et la photo avec les dalles du fichier

1. Les dalles, relevées sur la photo aérienne de l'IGN (20 cm par pixel), dans les contours des cimetières de la BD TOPO (data/jumeau/brut/cimetieres.geojson, Lambert 93).
   Méthode : la clarté de la photo, agrandie deux fois (10 cm), moins son « ouverture » sur 2,2 m : il ne reste que ce qui est clair ET étroit (une allée, large, s'efface).
   Chaque tache claire est isolée de deux façons (seuils successifs ; partage des eaux autour de chaque sommet, coupé à mi-hauteur), puis mesurée par ses moments :
   centre, orientation, longueur et largeur d'un rectangle de même inertie. On ne garde que les rectangles de 0,6 à 1,6 m sur 1,6 à 2,8 m, bien pleins, nets
   (contraste d'au moins 50 niveaux et 22 % du fond), sombres au-delà de leurs deux bouts (sinon c'est un morceau d'allée), tournés comme au moins quatre voisins à moins de 15 m (à 15° près, et à un quart de tour près), et pas seuls en travers de tous ceux qui les entourent à moins de 6 m.
   Écartés : sous un arbre ou un toit (dessus du LiDAR à plus de 2,5 m), dans un bâtiment, sur un monument haut (points du LiDAR à plus de 0,6 m sur plus du tiers de la dalle),
   déjà dessinés (plus du tiers de la dalle dans un volume de couches/tombes.bin ; une stèle de tombes.bin au bout d'une dalle ne l'écarte pas : les deux se complètent),
   ou posés sur une marche du sol de plus de 50 cm (un mur de terrasse : la boîte y serait à moitié enterrée, à moitié en l'air).
   Dans chaque cimetière, un rectangle plus étroit que les trois quarts de la largeur médiane des autres est écarté : là où les tombes sont larges, c'est un bord de tombe ou un passage.
   Un cimetière entier est écarté quand on y relève moins d'une dalle pour dix volumes de tombes.bin : il est fait de monuments hauts, déjà dessinés, et les rares rectangles clairs qui restent sont surtout des passages.
   Rien n'est inventé pour remplir : une tombe sombre, à l'ombre ou couverte n'est pas relevée. La hauteur (0,25 m) est supposée. Aucun nom, aucune inscription.
   Contre-vérification (dalles tirées au hasard, comparées à la photo) : entre 22 et 50 niveaux de contraste, quatre dalles sur dix étaient fausses (terre, herbe, bout d'allée) : le seuil est passé de 22 à 50.
   À Saint-Paul de Rezé, 4 à 6 dalles sur 15 étaient fausses pour 122 relevées parmi 1 536 monuments : c'est le cimetière que la règle du dixième écarte.
   À Saint-Pierre de Rezé, où la photo est floue et les tombes larges, les faux étaient tous des rectangles étroits : d'où la règle des trois quarts.
   Après ces corrections il reste environ une dalle fausse sur huit : 2 à 3 sur 15 tirées à Miséricorde et à la Bouteillerie, 1 à 3 sur 20 à Saint-Pierre (surtout de la terre claire au bord d'une allée).
2. Les croix d'OpenStreetMap (historic=wayside_cross, man_made=cross), les oratoires et les statues votives isolés (historic=wayside_shrine à plus de 1,5 m d'un mur ;
   les niches et les statuettes de façade ne sont pas dessinées, ni ce qui est déjà dans les œuvres de couches/objets.json, ni ce que tombes.bin dessine déjà :
   un volume à moins de 80 cm du point, ou un volume étroit d'au moins 4 m de haut à moins de 3,5 m, le point d'OpenStreetMap étant posé à quelques mètres près).
   Hauteur : étiquette `height` (s = 2) ; sinon le plus haut point du LiDAR à moins de 1,2 m (s = 1) ; pour une croix, à défaut, le haut d'un groupe serré de points à plus de 4 m du sol
   à moins de 3 m (s = 1 : une grande croix vue à côté du point) ; sinon supposée (s = 0 : 3,5 m pour une croix, 2,2 m sinon).
   Une croix est mince : si le LiDAR ne voit, sous 2 m, qu'une masse large de plus d'un mètre, c'est un socle ou un muret, pas la croix (s = 3 : hauteur supposée, hauteur vue gardée en dixième place).

Fichier : {"h": hauteur des dalles, "cim": [[nom, x0, y0, z0, nombre]…], "d": [dx, dy, dz, cap, longueur, largeur, teinte, …] (sept entiers par dalle, à la suite, cimetière par cimetière :
dx, dy en dm depuis (x0, y0), dz en cm depuis z0, cap en degrés depuis l'est vers le nord, longueur et largeur en dm, teinte = (r >> 3) << 10 | (v >> 3) << 5 | (b >> 3)),
"croix": [[x, y, sol, hauteur, s, genre (0 croix, 1 oratoire, 2 statue sur socle), matière (0 inconnue, 1 pierre, 2 bois, 3 métal), cap en degrés ou -1, nom, hauteur du socle ou du muret vu au LiDAR (s = 3, sinon 0)]…]}."""
import sys, time; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
from commun import _c
import scipy.ndimage as ndi, scipy.spatial as sp, shapely
from PIL import Image
Z = 2; PX = 5 * Z                                          # la photo est agrandie deux fois : 10 pixels par mètre
NIV = [9, 12, 15, 19, 24, 30, 38, 48, 60, 75, 94, 118]     # les seuils successifs, en niveaux de clarté au-dessus du fond
PIC = 50.                                                  # contraste minimal d'une dalle (22 à l'origine : entre 22 et 50, quatre dalles sur dix étaient fausses)
GERME = 17.6                                               # clarté minimale d'un sommet du partage des eaux
DEJA = .34                                                 # part d'une dalle prise par un volume de tombes.bin au-delà de laquelle elle est déjà dessinée
MARCHE = .5                                                # dénivelé du sol, d'un bout à l'autre d'une dalle, au-delà duquel on ne la pose pas
ETROIT = .75                                               # une dalle plus étroite que cette part de la largeur médiane du cimetière est écartée
RARE = .1                                                  # moins d'une dalle pour dix volumes de tombes.bin : le cimetière est écarté
LARG, LONG = (.6, 1.6), (1.6, 2.8)                         # dimensions admises, en mètres
HAUT = .25                                                 # hauteur supposée d'une dalle
MAXI = 7400                                                # au plus (10 triangles par dalle, 80 000 pour le chantier, croix comprises)
IMG = "data/jumeau/objets/ajouts/"
BOUT = lambda petit, grand: petit >= .1 and petit + grand >= .6      # la règle des deux bouts : la clarté chute au-delà de chacun (en part du contraste), sinon c'est un morceau d'allée


def contours():
    """[(nom, contour dans le repère de la page)] : les cimetières de la BD TOPO ; le nom est celui de la BD TOPO, sinon celui d'OpenStreetMap, sinon vide."""
    noms = [(e["tags"]["name"], place(e)) for e in osm("osm_clos.json", landuse="cemetery") if e["tags"].get("name")]; G = []
    for f in json.load(open("data/jumeau/brut/cimetieres.geojson"))["features"]:
        g = shapely.transform(shapely.geometry.shape(f["geometry"]), lambda p: p[:, :2] - O); nom = f["properties"].get("toponyme") or next((n for n, p in noms if p and g.contains(shapely.Point(*p))), "")
        G.append((nom.replace("Cimetière de Saint-", "Cimetière Saint-"), g))
    return G


def image(n):
    if "i:" + n not in _c: _c["i:" + n] = np.asarray(Image.open(f"{D}{n}_sol/rvb.png").convert("RGB"))
    return _c["i:" + n]


def mesure(px, py):
    """Le rectangle de même inertie qu'une tache : centre, cap, longueur, largeur, part du rectangle englobant qu'elle remplit."""
    cx, cy = px.mean(), py.mean(); w, V = np.linalg.eigh(np.cov(np.c_[px - cx, py - cy].T)); u, v = V[:, 1], V[:, 0]; pu = (px - cx) * u[0] + (py - cy) * u[1]; pv = (px - cx) * v[0] + (py - cy) * v[1]
    return cx, cy, np.arctan2(u[1], u[0]) % np.pi, (12 * max(w[1], 1e-9)) ** .5, (12 * max(w[0], 1e-9)) ** .5, len(px) / PX / PX / ((pu.max() - pu.min() + 1 / PX) * (pv.max() - pv.min() + 1 / PX))


def candidats(n, g):
    """Les rectangles clairs du carré n dans le contour g : tableau (x, y, cap, longueur, largeur, note, contraste, r, v, b), un par endroit."""
    a = image(n); b = CADRES[n]; x0 = b[0] - 50 - O[0]; y1 = b[3] + 50 - O[1]; gx0, gy0, gx1, gy1 = g.bounds; M = 6
    i0 = max(0, int((max(gx0, b[0] - O[0] - M) - x0 - 3) * 5)); i1 = min(a.shape[1], int((min(gx1, b[2] - O[0] + M) - x0 + 3) * 5) + 1); j0 = max(0, int((y1 - min(gy1, b[3] - O[1] + M) - 3) * 5)); j1 = min(a.shape[0], int((y1 - max(gy0, b[1] - O[1] - M) + 3) * 5) + 1)
    if i1 - i0 < 30 or j1 - j0 < 30: return np.zeros((0, 10))
    c = a[j0:j1, i0:i1].astype("f4"); c = np.stack([ndi.zoom(c[..., k], Z, order=1) for k in range(3)], -1); L = c @ np.array([.299, .587, .114], "f4"); X0 = x0 + i0 / 5; Y1 = y1 - j0 / 5      # le pixel (j, i) est en x = X0 + (i + ½) / PX, y = Y1 - (j + ½) / PX
    TH = ndi.white_tophat(L, size=(int(2.2 * PX) | 1,) * 2)
    import rasterio.features as rf, rasterio.transform as rt
    from skimage.morphology import h_maxima
    from skimage.segmentation import watershed
    ok = rf.geometry_mask([g], L.shape, rt.from_origin(X0, Y1, 1 / PX, 1 / PX), invert=True) & ~((c[..., 1] > c[..., 0] + 6) & (c[..., 1] > c[..., 2] + 6)); R = []      # dans le cimetière, et pas vert
    def lum(x, y): return L[np.clip(((Y1 - y) * PX).astype(int), 0, L.shape[0] - 1), np.clip(((x - X0) * PX).astype(int), 0, L.shape[1] - 1)]
    def tache(s, m, pic, r):
        m = ndi.binary_fill_holes(ndi.binary_closing(np.pad(m, 3), iterations=3))[3:-3, 3:-3]      # les pots et les plaques posés sur la dalle y font des trous et des encoches de moins de 60 cm : on les rebouche
        u_, v_ = np.nonzero(m); cx, cy, cap, Lg, lg, plein = mesure((v_ + s[1].start + .5) / PX, -(u_ + s[0].start + .5) / PX); nb = len(u_); pm = nb / PX / PX / (Lg * lg)      # pm : 1 pour un rectangle plein
        if not (LARG[0] <= lg <= LARG[1] and LONG[0] <= Lg <= LONG[1] and plein >= .6 and .86 <= pm <= 1.08): return
        cl = float(L[s][m].mean())
        if pic < max(PIC, .22 * (cl - .75 * pic)): return
        x, y = X0 + cx, Y1 + cy; u = np.array([np.cos(cap), np.sin(cap)]); v = np.array([-u[1], u[0]]); A, Bq = np.meshgrid(Lg / 2 + np.linspace(.25, .7, 4), np.linspace(-.3, .3, 5) * lg)      # au-delà des deux bouts
        ch = [(cl - float(lum(x + s_ * A * u[0] + Bq * v[0], y + s_ * A * u[1] + Bq * v[1]).mean())) / pic for s_ in (1, -1)]; rvb = np.median(c[s][m], 0)      # la chute de clarté à chaque bout, en part du contraste
        if not BOUT(min(ch), max(ch)): return
        R.append([x, y, cap, Lg, lg, pm - abs(r - .5) * .6 + min(pic, 60.) / 300, pic, *rvb])
    for t in NIV:                                            # les seuils successifs : une dalle collée à sa voisine s'en détache quand le seuil monte
        lab, nl = ndi.label((TH > t) & ok)
        if not nl: continue
        aire = np.bincount(lab.ravel()); obj = ndi.find_objects(lab)
        for e in np.nonzero((aire[1:] >= .7 * PX * PX) & (aire[1:] <= 5.2 * PX * PX))[0] + 1:
            s = obj[e - 1]; m = lab[s] == e; pic = float(np.percentile(TH[s][m], 90))
            if .3 <= t / pic <= .78: tache(s, m, pic, t / pic)
    Ts = ndi.gaussian_filter(TH, 1.); mk, nm = ndi.label(h_maxima(Ts, 5.) & ok & (Ts > GERME)); ws = watershed(-Ts, mk, mask=(Ts > 6) & ok); pics = np.r_[0, ndi.maximum(Ts, ws, index=np.arange(1, nm + 1))]      # le partage des eaux : un bassin par sommet, coupé à mi-hauteur
    lab = ws * (Ts > .5 * pics[ws]); aire = np.bincount(lab.ravel(), minlength=nm + 1); obj = ndi.find_objects(lab)
    for e in np.nonzero((aire[1:] >= .7 * PX * PX) & (aire[1:] <= 5.2 * PX * PX))[0] + 1: s = obj[e - 1]; tache(s, lab[s] == e, float(pics[e]), .5)
    if not R: return np.zeros((0, 10))
    R = np.array(R); R = R[np.argsort(-R[:, 5])]; A = sp.cKDTree(R[:, :2]); pris = np.zeros(len(R), bool); G = []      # un seul rectangle par endroit : le mieux noté
    for k, q in enumerate(R):
        if pris[k]: continue
        G.append(k); u = np.array([np.cos(q[2]), np.sin(q[2])]); v = np.array([-u[1], u[0]])
        for o in A.query_ball_point(q[:2], 3.2):
            if o == k or pris[o]: continue
            d = R[o, :2] - q[:2]; p = R[o]; al = abs(u @ [np.cos(p[2]), np.sin(p[2])]); sa = (1 - min(al, 1.) ** 2) ** .5
            if abs(d @ u) < (q[3] + p[3] * al + p[4] * sa) / 2 - .25 and abs(d @ v) < (q[4] + p[4] * al + p[3] * sa) / 2 - .25: pris[o] = True
    R = R[G]; return R[[carre(x, y) == n for x, y in R[:, :2]]]


def couvert(R, n):
    """Par dalle du carré n : part de sa surface où le LiDAR voit quelque chose à plus de 0,6 m (monument haut, déjà dans tombes.bin)."""
    N = nuage(n); m = (N["h"] > .6) & (N["k"] != 9); P = np.c_[N["x"][m], N["y"][m]]; o = np.zeros(len(R))
    if not len(P): return o
    A = sp.cKDTree(P)
    for k, q in enumerate(R):
        v = A.query_ball_point(q[:2], np.hypot(q[3], q[4]) / 2)
        if not v: continue
        u = np.array([np.cos(q[2]), np.sin(q[2])]); d = P[v] - q[:2]; pu = d @ u; pv = d @ [-u[1], u[0]]; i = (np.abs(pu) < q[3] / 2) & (np.abs(pv) < q[4] / 2)
        o[k] = len(set(zip((pu[i] / .4).astype(int).tolist(), (pv[i] / .4).astype(int).tolist()))) * .16 / (q[3] * q[4])
    return o


def volumes():
    """Les volumes de couches/tombes.bin (monuments vus au LiDAR, déjà dessinés par la page) : x, y, cap (radians), longueur, largeur, hauteur (m), et leur arbre de recherche ; None si le fichier manque."""
    if "tombes" not in _c:
        import gzip, struct
        try: b = gzip.decompress(open("app/site/jumeau/couches/tombes.bin", "rb").read())
        except OSError: _c["tombes"] = None; return None
        n = struct.unpack("<2I", b[:8])[1]; x = np.frombuffer(b, "<i2", n, 8) / 5; y = np.frombuffer(b, "<i2", n, 8 + 2 * n) / 5; u = np.frombuffer(b, "u1", 4 * n, 8 + 6 * n).reshape(4, n); _c["tombes"] = (x, y, u[0] / 256 * np.pi, u[1] / 10, u[2] / 10, u[3] / 10, sp.cKDTree(np.c_[x, y]))
    return _c["tombes"]


def deja(R):
    """Par dalle : part de sa surface déjà prise par un volume de tombes.bin (quinze points sondés), pour ne pas dessiner deux fois la même tombe."""
    o = np.zeros(len(R)); V = volumes()
    if V is None: return o
    x, y, cap, Lv, lv, _, A = V
    a, c = np.meshgrid(np.linspace(-.4, .4, 5), np.linspace(-.35, .35, 3)); a, c = a.ravel(), c.ravel()
    for k, q in enumerate(R):
        uu = np.array([np.cos(q[2]), np.sin(q[2])]); P = np.c_[q[0] + a * q[3] * uu[0] - c * q[4] * uu[1], q[1] + a * q[3] * uu[1] + c * q[4] * uu[0]]; pris = np.zeros(len(P), bool)
        for i in A.query_ball_point(q[:2], 3.5): ut = np.array([np.cos(cap[i]), np.sin(cap[i])]); d = P - [x[i], y[i]]; pris |= (np.abs(d @ ut) < Lv[i] / 2) & (np.abs(d @ [-ut[1], ut[0]]) < lv[i] / 2)
        o[k] = pris.mean()
    return o


def aligne(R, rayon=15., ecart=15., mini=4):
    """Ne garde que les dalles tournées comme leurs voisines (à un quart de tour près), et les aligne sur elles."""
    if len(R) <= mini: return R[:0]
    z = np.exp(4j * R[:, 2]); A = sp.cKDTree(R[:, :2]); S = []
    for k, q in enumerate(R):
        v = [o for o in A.query_ball_point(q[:2], rayon) if o != k]
        if len(v) < mini or abs(z[v].sum()) < .5 * len(v): continue
        d = (q[2] - np.angle(z[v].sum()) / 4 + np.pi / 4) % (np.pi / 2) - np.pi / 4
        if abs(d) <= np.radians(ecart): q = q.copy(); q[2] = (q[2] - d) % np.pi; S.append(q)
    if not S: return R[:0]
    S = np.array(S); A = sp.cKDTree(S[:, :2]); garde = np.ones(len(S), bool)      # une dalle seule en travers de toutes ses voisines (à moins de 6 m) est plutôt un passage entre deux tombes
    for k, q in enumerate(S):
        v = [o for o in A.query_ball_point(q[:2], 6.) if o != k]; par = np.abs(np.cos(S[v, 2] - q[2])) > .7; garde[k] = par.any() or (~par).sum() < 4
    return S[garde]


def dalles():
    C = []; bilan = {"rectangles nets": 0, "dans un bâtiment": 0, "sous un arbre ou un toit": 0, "sur un monument haut": 0, "déjà dans tombes.bin": 0, "sur une marche du sol": 0, "seuls ou de travers": 0, "bien plus étroits que les autres": 0, "dans un cimetière de monuments hauts, écarté": 0, "au-delà du plafond": 0}; V = volumes()
    for nom, g in contours():
        b = [n for n in LIVRES if g.intersects(shapely.box(*(np.array(CADRES[n], float) - [*O, *O])))]
        if not b: continue
        shapely.prepare(g); T = []
        for n in b:
            R = candidats(n, g); R = R[shapely.contains(g, shapely.points(R[:, 0], R[:, 1]))] if len(R) else R; bilan["rectangles nets"] += len(R)
            if not len(R): continue
            m = np.array([dans_bati(x, y, .3) for x, y in R[:, :2]]); bilan["dans un bâtiment"] += int(m.sum()); R = R[~m]
            m = dessus(R[:, 0], R[:, 1]) - sol(R[:, 0], R[:, 1]) > 2.5; bilan["sous un arbre ou un toit"] += int(m.sum()); R = R[~m]
            m = couvert(R, n) > .34; bilan["sur un monument haut"] += int(m.sum()); R = R[~m]; T.append(R)
        R = np.concatenate(T) if T else np.zeros((0, 10)); m = deja(R) > DEJA; bilan["déjà dans tombes.bin"] += int(m.sum()); R = R[~m]
        u = np.c_[np.cos(R[:, 2]), np.sin(R[:, 2])] * R[:, 3:4] / 2; z = [sol(R[:, 0] + k * u[:, 0], R[:, 1] + k * u[:, 1]) for k in (-1, 0, 1)]; m = np.max(z, 0) - np.min(z, 0) > MARCHE if len(R) else np.zeros(0, bool); bilan["sur une marche du sol"] += int(m.sum()); R = R[~m]      # le sol aux deux bouts et au milieu
        S = aligne(R); bilan["seuls ou de travers"] += len(R) - len(S)
        if len(S): m = S[:, 4] < ETROIT * np.median(S[:, 4]); bilan["bien plus étroits que les autres"] += int(m.sum()); S = S[~m]      # là où les tombes sont larges (photo floue de Saint-Pierre de Rezé), un rectangle étroit est un bord ou un passage
        nv = int(shapely.contains(g, shapely.points(V[0], V[1])).sum()) if V is not None else 0
        if len(S) < RARE * nv: bilan["dans un cimetière de monuments hauts, écarté"] += len(S); print("  %-34s écarté : %d dalles pour %d volumes de tombes.bin · centre (%.0f, %.0f)" % (nom or "(sans nom)", len(S), nv, g.centroid.x, g.centroid.y)); continue
        if len(S): C.append([nom, g, S, nv])
    tout = np.sort(np.concatenate([q[2][:, 5] for q in C]))[::-1]; seuil = tout[MAXI] if len(tout) > MAXI else -9; bilan["au-delà du plafond"] = max(0, len(tout) - MAXI); cim = []; d = []
    for nom, g, S, nv in C:
        nt = len(S); S = S[S[:, 5] > seuil]
        if not len(S): continue
        S = S[np.lexsort((S[:, 0], np.round(S[:, 1] / 4)))]; z = sol(S[:, 0], S[:, 1]); x0, y0, z0 = int(np.floor(S[:, 0].min())), int(np.floor(S[:, 1].min())), round(float(np.floor(z.min() * 10) / 10), 1)
        cim.append([nom, x0, y0, z0, len(S)]); rvb = np.clip(S[:, 7:10], 0, 255).astype(int) >> 3
        d += np.c_[np.round((S[:, 0] - x0) * 10), np.round((S[:, 1] - y0) * 10), np.round((z - z0) * 100), np.round(np.degrees(S[:, 2])) % 180, np.round(S[:, 3] * 10), np.round(S[:, 4] * 10), rvb[:, 0] << 10 | rvb[:, 1] << 5 | rvb[:, 2]].astype(int).ravel().tolist()
        print("  %-34s %5d dalles gardées sur %5d relevées · %d volumes de tombes.bin · %.1f ha · centre (%.0f, %.0f)" % (nom or "(sans nom)", len(S), nt, nv, g.area / 1e4, g.centroid.x, g.centroid.y))
    return cim, d, bilan


def vu(x, y, r, hmin, hmax=15.):
    """Ce que le LiDAR voit à moins de r mètres d'un point, entre hmin et hmax au-dessus du sol : (nombre de points, plus haut point, plus grande étendue horizontale de ces points)."""
    N = nuage(carre(x, y)); m = (np.abs(N["x"] - x) < r) & (np.abs(N["y"] - y) < r) & (N["h"] > hmin) & (N["h"] < hmax) & (N["k"] != 9); m[m] = np.hypot(N["x"][m] - x, N["y"][m] - y) < r
    return (int(m.sum()), float(N["h"][m].max()), float(max(np.ptp(N["x"][m]), np.ptp(N["y"][m])))) if m.any() else (0, 0., 0.)


def en_volume(p):
    """Vrai si tombes.bin dessine déjà ce qui est en p : un volume à moins de 80 cm (bord à bord), ou un volume étroit (1,6 m au plus) d'au moins 4 m de haut à moins de 3,5 m (la croix du cimetière, le point d'OpenStreetMap étant posé à quelques mètres près)."""
    V = volumes()
    if V is None: return False
    x, y, cap, L, l, h, A = V
    for i in A.query_ball_point(p, 5.):
        d = np.array(p) - [x[i], y[i]]; u = np.array([np.cos(cap[i]), np.sin(cap[i])]); e = np.hypot(max(abs(d @ u) - L[i] / 2, 0), max(abs(d @ [-u[1], u[0]]) - l[i] / 2, 0))
        if e <= .8 or (h[i] >= 4 and max(L[i], l[i]) <= 1.6 and np.hypot(*d) <= 3.5): return True
    return False


def croix():
    """Les croix, les oratoires et les statues votives isolés d'OpenStreetMap, hors des bâtiments. Genre : 0 croix, 1 oratoire, 2 statue sur socle."""
    import shapely
    out = []; bilan = {"hors carrés": 0, "dans un bâtiment ou contre une façade": 0, "niches et statuettes de façade (non dessinées)": 0, "déjà dessinées avec les œuvres": 0, "déjà dessinées par un volume de tombes.bin": 0, "en étage ou à l'intérieur": 0, "relevé du LiDAR incohérent": 0, "doubles": 0}; vus = set()
    try: oe = json.load(open("app/site/jumeau/couches/objets.json")).get("oeuvres", [])
    except OSError: oe = []
    E = [(e, 0) for f in ("osm_ajouts.json", "osm.json") for k in ({"historic": "wayside_cross"}, {"man_made": "cross"}) for e in osm(f, **k)] + [(e, 1) for f in ("osm_ajouts.json", "osm.json") for e in osm(f, historic="wayside_shrine")]
    for e, genre in E:
        if (e["type"], e["id"]) in vus: continue
        vus.add((e["type"], e["id"])); t = e["tags"]; p = place(e); txt = (t.get("name", "") + " " + t.get("description", "")).lower()
        if p is None or carre(*p) is None: bilan["hors carrés"] += 1; continue
        if t.get("tourism") == "artwork" or t.get("historic") in ("memorial", "monument") or any(q.get("o") == f"{e['type']}/{e['id']}" or np.hypot(q.get("x", 1e9) - p[0], q.get("y", 1e9) - p[1]) < 2 for q in oe): bilan["déjà dessinées avec les œuvres"] += 1; continue
        if t.get("indoor") in ("yes", "room") or t.get("level", "0") not in ("0", "") or t.get("location") in ("underground", "indoor"): bilan["en étage ou à l'intérieur"] += 1; continue
        if genre == 1 and (dans_bati(*p, 1.5) or "statuette" in txt or "gravure" in txt or "angelot" in txt): bilan["niches et statuettes de façade (non dessinées)"] += 1; continue
        if dans_bati(*p, .8): bilan["dans un bâtiment ou contre une façade"] += 1; continue
        if en_volume(p): bilan["déjà dessinées par un volume de tombes.bin"] += 1; continue
        if genre == 1 and "statue" in txt: genre = 2
        if any((q[5] > 0) == (genre > 0) and np.hypot(q[0] - p[0], q[1] - p[1]) < 1.5 for q in out): bilan["doubles"] += 1; continue
        h, s, bas = None, 0, 0
        try: h, s = float(str(t["height"]).replace(",", ".").split()[0]), 2
        except (KeyError, ValueError): pass
        if h is None:
            nb, m, large = vu(*p, 1.2, .5 if genre == 0 else 1.)                      # le plus haut point à moins de 1,2 m (au moins trois points)
            if nb >= 3 and genre and m > 7: bilan["relevé du LiDAR incohérent"] += 1; continue      # un oratoire de plus de 7 m : le LiDAR a vu autre chose (un mur, un toit)
            if nb >= 3 and genre == 0 and m < 2 and (large > 1 or m < 1): s, bas = 3, round(m, 1)      # une masse basse et large : le socle ou un muret, pas la croix
            elif nb >= 3: h, s = m, 1
            if h is None and genre == 0:                                              # une grande croix vue à côté du point : un groupe serré de points à plus de 4 m du sol, à moins de 3 m
                nb, m, large = vu(*p, 3., 4.)
                if nb >= 5 and large < 2: h, s, bas = m, 1, 0
        if h is None: h = 3.5 if genre == 0 else 2.2
        try: cap = int(round(90 - float(t["direction"]))) % 360                      # direction : boussole (0 au nord) ; cap : depuis l'est, vers le nord
        except (KeyError, ValueError): cap = -1
        mat = {"stone": 1, "granite": 1, "concrete": 1, "wood": 2, "metal": 3, "iron": 3, "steel": 3}.get(t.get("material"), 0)
        out.append([round(p[0], 1), round(p[1], 1), round(float(sol(*p)[0]), 2), round(h, 1), s, genre, mat, cap, t.get("name", "") if genre else "", bas])
    return out, bilan


def controle(cx, cy, r, nom, K=7):
    """La photo autour d'un point, et la même avec les dalles du fichier : pour comparer à l'œil."""
    from PIL import ImageDraw
    n = carre(cx, cy); a = image(n); b = CADRES[n]; i = int((cx + O[0] - b[0] + 50) * 5); j = int((b[3] + 50 - cy - O[1]) * 5); rr = int(r * 5); c = a[max(0, j - rr):j + rr, max(0, i - rr):i + rr]
    xa = max(0, i - rr) / 5 + b[0] - 50 - O[0]; ya = b[3] + 50 - O[1] - max(0, j - rr) / 5; im = Image.fromarray(c).resize((c.shape[1] * K, c.shape[0] * K), Image.BICUBIC); im.save(f"{IMG}cimetieres_photo_{nom}.png"); t = ImageDraw.Draw(im)
    F = json.load(open(SORTIE + "cimetieres.json")); d = np.array(F["d"]).reshape(-1, 7); k = 0; nb = 0
    for _, x0, y0, z0, m in F["cim"]:
        for dx, dy, dz, cap, Lg, lg, _ in d[k:k + m]:
            x, y = x0 + dx / 10, y0 + dy / 10
            if abs(x - cx) > r or abs(y - cy) > r: continue
            u = np.array([np.cos(np.radians(cap)), np.sin(np.radians(cap))]); v = np.array([-u[1], u[0]]); nb += 1
            t.polygon([((x + su * u[0] * Lg / 20 + sv * v[0] * lg / 20 - xa) * 5 * K, (ya - y - su * u[1] * Lg / 20 - sv * v[1] * lg / 20) * 5 * K) for su, sv in ((1, 1), (1, -1), (-1, -1), (-1, 1))], outline=(255, 40, 40))
        k += m
    for q in F["croix"]:
        if abs(q[0] - cx) < r and abs(q[1] - cy) < r: X, Y = (q[0] - xa) * 5 * K, (ya - q[1]) * 5 * K; t.ellipse([X - 9, Y - 9, X + 9, Y + 9], outline=(60, 160, 255), width=2)
    im.save(f"{IMG}cimetieres_essai_{nom}.png"); print(f"{IMG}cimetieres_photo_{nom}.png et cimetieres_essai_{nom}.png : {nb} dalles dans le cadre (carré {n})")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "controle": controle(float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else "vue"); sys.exit()
    t0 = time.time(); cim, d, b1 = dalles(); X, b2 = croix(); nd = len(d) // 7
    note = ("Dalles : relevées sur la photo aérienne de l'IGN (BD ORTHO, 20 cm) dans les contours des cimetières de la BD TOPO ; place, orientation, dimensions et teinte viennent de la photo, la hauteur (%.2f m) est supposée. "
            "Croix, oratoires et statues votives : place d'OpenStreetMap (© les contributeurs, ODbL) ; hauteur s = 2 étiquette, 1 LiDAR HD de l'IGN, 0 supposée, 3 supposée (le LiDAR ne voit qu'un socle ou un muret, dont la hauteur est en dixième place) ; la forme est une forme type." % HAUT)
    ecrit("cimetieres", {"note": note, "h": HAUT, "cim": cim, "d": d, "croix": X},
          f"· {nd} dalles dans {len(cim)} cimetières · {b1} · {len(X)} croix, oratoires et statues ({sum(q[5] == 0 for q in X)} croix, {sum(q[5] == 1 for q in X)} oratoires, {sum(q[5] == 2 for q in X)} statues) · {b2} · hauteurs : {sum(q[4] == 1 for q in X)} au LiDAR, {sum(q[4] == 2 for q in X)} d'OpenStreetMap, {sum(q[4] in (0, 3) for q in X)} supposées (dont {sum(q[4] == 3 for q in X)} où le LiDAR ne voit qu'un socle ou un muret) · {time.time() - t0:.0f} s")
