"""Prépare la circulation de la maquette (app/site/jumeau/circulation/) : trams et bus à l'horaire, rues pour les voitures et les vélos, cheminements à pied.

    .venv/bin/python -I app/scripts/jumeau_circulation.py                     toutes les étapes
    .venv/bin/python -I app/scripts/jumeau_circulation.py reseau marche       seulement celles-ci
    .venv/bin/python -I app/scripts/jumeau_circulation.py verifier            relit les fichiers et mesure les écarts

  trafics    les numéros de route (BD TOPO), les trafics moyens journaliers (État, Loire-Atlantique), les bornes et les stations de la DIR Ouest, les aménagements cyclables → data/jumeau/brut/trafic/
  velo       les comptages vélo des douze derniers mois, par boucle et par heure (portail Nantes Métropole) → data/jumeau/brut/velo_heures.json
  reseau     reseau.bin : toutes les rues des carrés détaillés, les grands axes des 24 communes, les pistes cyclables (axe, largeur, sens, vitesse, importance), le tablier des ponts, l'axe de trafic en direct qui les décrit, les vélos comptés
  marche     marche.bin : trottoirs, rues piétonnes, sentiers et places, coupés partout où il y a un mur, une chaussée ou de l'eau
  horaires   horaires.bin : chaque passage du GTFS Naolib dans l'emprise, et le tracé suivi d'un arrêt au suivant (rues, du côté droit ; trams : la voie de leur sens dans
             OpenStreetMap, celle que dessine ajouts/rail.py ; hors de ce relevé, l'axe des rails de la BD TOPO, du côté droit)
  sous_ponts ne change que l'altitude dans les trois fichiers, sans rien recalculer d'autre ni rien télécharger : à lancer seul quand un pont ou le terrain dessous a changé
  bouts      raccorde au tablier tout ce qui monte sur un pont ou en descend, sans marche (jumeau_bouts.py, 2 min 30) ; à relancer après sous_ponts, puis jumeau_ranger.py
  compteurs  ajoute à reseau.bin les stations de la DIR restées sans place ; ne change que la liste des stations et la colonne « dir »
  attente    ajoute à horaires.bin des places aux arrêts qui n'en ont pas ; ne change que les places d'attente

Emprise : les trams, les bus et les grands axes couvrent la métropole ; les piétons, les carrés détaillés. Repère : celui de la maquette. Origine Lambert 93 (354500, 6688350), x vers l'est, y vers le nord, longueurs en décimètres.
Un fichier = du gzip : longueur de l'en-tête (4 octets), en-tête JSON, puis les colonnes citées dans « cols », alignées sur 4 octets. La page le relit dans circulation.js.
Les noms d'arrêts et de lignes sont publics ; il n'y a aucune donnée personnelle.
"""
import collections, datetime, gzip, importlib.util, json, math, os, struct, sys, urllib.parse, urllib.request, zipfile
import numpy as np
import pandas as pd
import rasterio
import shapely
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.strtree import STRtree

sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location("jumeau", os.path.join(ICI, "jumeau.py")); J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)      # se place aussi à la racine du projet
T, ILE, TUILES = "app/site/jumeau/circulation/", "data/jumeau/ile/", "app/site/jumeau/tuiles/ile/"
E = (351200, 6685000, 360200, 6694000); O = np.array((354500, 6688350)); BOITE = shapely.box(*E); PIED = (352100, 6685100, 359900, 6693000)      # on ne marche que là où la ville est détaillée, et 400 m autour
METRO = (334000, 6676000, 371500, 6705500); TRAFIC = "data/jumeau/brut/trafic/"      # les 24 communes, et ce qui dit combien de véhicules passent
PORTAIL = "https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/"


# ------------------------------------------------------------------ écrire et relire
def ecrit(nom, tete, cols):
    os.makedirs(T, exist_ok=True); l, b = [], b""
    for n, a, t in cols: a = np.asarray(a); q = a.astype(t); assert (q == a).all(), n; q = q.tobytes(); l.append([n, t, len(a)]); b += q + bytes(-len(q) % 4)
    h = json.dumps({**tete, "cols": l}, ensure_ascii=False, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); z = gzip.compress(struct.pack("<I", len(h)) + h + b, 9, mtime=0)
    open(T + nom, "wb").write(z); print("  %s %.0f Ko" % (nom, len(z) / 1024), flush=True)


def relit(nom):
    b = gzip.decompress(open(T + nom, "rb").read()); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n; C = {}
    for k, t, m in h["cols"]: C[k] = np.frombuffer(b, t, m, o); o += C[k].nbytes; o += -o % 4
    return h, C


def ecarts(P):
    """Suite de tracés (mètres, Lambert 93) → colonnes à écrire : premier point de chacun (x0, y0, en écarts d'un tracé à l'autre), points suivants (x, y, en écarts), nombre de points."""
    q = np.round((np.concatenate([np.asarray(p)[:, :2] for p in P]) - O) * 10).astype(int); n = np.array([len(p) for p in P]); k = np.cumsum(n) - n; d = np.diff(q, axis=0, prepend=[[0, 0]]); d[k] = 0; o = np.diff(q[k], axis=0, prepend=[[0, 0]])
    return [("x0", o[:, 0], "<i4"), ("y0", o[:, 1], "<i4"), ("x", d[:, 0], "<i2"), ("y", d[:, 1], "<i2"), ("n", n, "<u2")]


def ordre(P):                                                      # courbe en Z : les tracés voisins se suivent, les écarts restent petits
    q = np.clip((np.array([np.asarray(p)[0][:2] for p in P]) - METRO[:2]) / 40, 0, 1023).astype(int); z = np.zeros(len(P), int)
    for b in range(10): z |= (q[:, 0] >> b & 1) << 2 * b | (q[:, 1] >> b & 1) << 2 * b + 1
    return np.argsort(z, kind="stable")


# ------------------------------------------------------------------ rues, ponts, eau, bâtiments
CLASSES = {"Route à 1 chaussée": 0, "Rond-point": 1, "Route à 2 chaussées": 2, "Type autoroutier": 3, "Bretelle": 3, "Route empierrée": 4, "Chemin": 4, "Sentier": 5, "Escalier": 6}


def rues(marge=0, boite=None):
    """Tronçons de la BD TOPO en service : dictionnaires {p (n, 3) dans le sens de circulation, w, v km/h, imp, sens, cl, pos, nom}."""
    out = []; z = boite or E; z = (z[0] - marge, z[1] - marge, z[2] + marge, z[3] + marge)
    for f in J.feats("routes.geojson"):
        q = f["properties"]; cl = CLASSES.get(q["nature"])
        if cl is None or q["etat_de_l_objet"] != "En service": continue
        p = np.array(f["geometry"]["coordinates"], float)
        if p[:, 0].max() < z[0] or p[:, 0].min() > z[2] or p[:, 1].max() < z[1] or p[:, 1].min() > z[3]: continue
        s = q["sens_de_circulation"]; w = float(q["largeur_de_chaussee"] or 0) or (4 if cl < 4 else 2.5)
        out.append({"p": p[::-1] if s == "Sens inverse" else p, "w": w, "v": int(q["vitesse_moyenne_vl"] or 0) if cl < 4 else 0, "imp": int(q["importance"] or 6), "sens": s in ("Sens direct", "Sens inverse"), "cl": cl, "br": q["nature"] == "Bretelle", "pos": int(q["position_par_rapport_au_sol"] or 0) if str(q["position_par_rapport_au_sol"]).lstrip("-").isdigit() else 0, "nom": q["nom_voie_ban_gauche"] or ""})
    return out


class Tabliers:
    """Altitude des ponts de la maquette (ile.json) au point le plus proche, et le choix : sur le pont, dessous, ou au sol."""
    def __init__(self):
        l = json.load(open(TUILES + "ile.json"))["tabliers"] + json.load(open("app/site/jumeau/tuiles/metropole/ponts.json"))["tabliers"]; tri = []      # ceux des carrés, puis les grands ponts de la métropole
        for t in l:
            for p, q in zip(t, t[1:]): A, B, C, D = (p[0], p[1], p[4]), (p[2], p[3], p[4]), (q[2], q[3], q[4]), (q[0], q[1], q[4]); tri += [(A, B, C), (A, C, D)]
        tri = [t for t in tri if shapely.Polygon([p[:2] for p in t]).area > .05]; self.tri = np.array(tri); self.g = np.array([shapely.Polygon(t[:, :2] + O) for t in self.tri]); self.a = STRtree(self.g)
        "cartes/jumeau" in sys.path or sys.path.insert(0, "cartes/jumeau"); import sous_ponts; self.bas = sous_ponts
        self.mnt = rasterio.open(ILE + "MNT_nantes.tif"); self.m = self.mnt.read(1); e = json.load(open(TUILES + "eau.json"))
        self.vrt = rasterio.open(ILE + "MNT_metropole.vrt"); self.eau = shapely.make_valid(shapely.MultiPolygon([shapely.Polygon(np.array(p[0]) + O, [np.array(h) + O for h in p[1:]]) for g in [e, *e["hauts"]] for p in g["polygones"]])); Z = shapely.union_all([shapely.box(*c) for c in carres().values()])
        loin = [shapely.make_valid(J.shape(f["geometry"])) for f in json.load(open("data/nm/surfaces_hydro.geojson"))["features"]]; loin = [shapely.force_2d(g) for g in loin if g.area > 1500]; self.eau = shapely.union_all([self.eau, shapely.union_all(loin).difference(Z)]); shapely.prepare(self.eau)      # hors des carrés : les surfaces en eau de la BD TOPO
    def z(self, xy, loin=8):
        """Altitude du tablier et distance à lui (nan, inf au-delà de « loin »)."""
        xy = np.atleast_2d(xy)[:, :2]; P = shapely.points(xy); z, d = np.full(len(P), np.nan), np.full(len(P), np.inf); (i, k), e = self.a.query_nearest(P, max_distance=loin, return_distance=True)
        for a, b, c in zip(i, k, e):
            t = self.tri[b]; q = shapely.get_coordinates(shapely.shortest_line(self.g[b], P[a]))[0] - O if c > 0 else xy[a] - O; M = np.array([t[1, :2] - t[0, :2], t[2, :2] - t[0, :2]]).T; u, v = np.linalg.solve(M, q - t[0, :2]); h = t[0, 2] + u * (t[1, 2] - t[0, 2]) + v * (t[2, 2] - t[0, 2])
            if c < d[a] - 1e-6 or (c < d[a] + 1e-6 and not h < z[a]): z[a], d[a] = h, c
        return z, d
    def sol(self, xy):
        i, j = rasterio.transform.rowcol(self.mnt.transform, xy[:, 0], xy[:, 1]); i, j = np.array(i, int), np.array(j, int); ok = (i >= 0) & (j >= 0) & (i < self.m.shape[0]) & (j < self.m.shape[1]); r = np.full(len(xy), np.nan); r[ok] = self.m[i[ok], j[ok]]
        if not ok.all(): v = np.array([v[0] for v in self.vrt.sample(xy[~ok])], float); v[v == 0] = np.nan; r[~ok] = v      # hors du centre : les dalles de 1 km des carrés livrés ; le fichier rend 0 là où il n'a pas de dalle
        r[(r < -50) | (r > 500)] = np.nan; return np.fmin(r, self.bas.niveau(np.asarray(xy, float)[:, :2] - O))      # au pont de la Rotonde, le sol corrigé de la maquette, pas la butte de l'IGN
    def dedans(self, p, z, marge=1.7):
        """L'axe de la rue n'est pas toujours au milieu du pont : un bus qui dépasserait du tablier est ramené de côté, au plus de 3 m."""
        if not (z > 0).any(): return p
        if not hasattr(self, "int"): self.int = {}
        if marge not in self.int: self.int[marge] = shapely.buffer(shapely.unary_union(shapely.buffer(self.g, .1)), -marge); shapely.prepare(self.int[marge])
        P = shapely.points(p); k = np.flatnonzero((z > 0) & ~shapely.contains(self.int[marge], P)); q = p.copy(); t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]
        for i in k:
            v = shapely.get_coordinates(shapely.shortest_line(P[i], self.int[marge])); v = v[1] - v[0]; l = np.hypot(*v)
            if l < 3 and abs(v @ t[i]) < .5 * l: q[i] = p[i] + v
        self.pousses = getattr(self, "pousses", 0) + int((q != p).any(1).sum()); return q
    def prolonge(self, p, z):
        """Le long d'un trajet, un véhicule ne saute pas du pont : tant que le sol tombe d'un coup sous le tablier et que ce tablier est à moins de 1,5 m de l'axe, on y reste (z en décimètres, 0 : au sol)."""
        if not (z > 0).any(): return z
        zt, d = self.z(p); zs = self.sol(p); z = z.copy(); n = len(p)
        for r, c in ((range(n - 1), 1), (range(n - 1, 0, -1), -1)):
            for i in r:
                j = i + c; l = math.dist(p[i], p[j]); h = z[i] / 10
                if h > 0 and z[j] == 0 and d[j] < 1.5 and h - zs[j] > .4 + .15 * l and abs(zt[j] - h) < .4 + .15 * l: z[j] = round(zt[j] * 10); self.suivis = getattr(self, "suivis", 0) + 1
        return z
    def enjambe(self, p, z):
        """Un pont que la maquette n'a pas : la rue va tout droit d'un appui à l'autre (tablier connu ou bout du tronçon) au lieu de plonger dans la tranchée qu'elle franchit."""
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]); zs = self.sol(p); h = np.where(z > 0, z / 10, zs); a = z > 0; a[[0, -1]] = True; a &= np.isfinite(h) & (h > -5)
        if a.sum() < 2 or s[-1] > 900: return p, z
        q = np.arange(0, s[-1], 12.); q = q[np.abs(q[:, None] - s).min(1) > 3]; t = np.sort(np.concatenate([s, q])); P = np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1); Z = z[np.clip(np.searchsorted(s, t - 1e-6), 0, len(s) - 1)] * np.isin(t, s); d = np.interp(t, s[a], h[a]); g = self.sol(P); creux = (Z == 0) & (d - g > 1)
        if not creux.any(): return p, z
        self.enjambes = getattr(self, "enjambes", 0) + 1; Z = np.where(creux, np.maximum(np.round(d * 10), 1), Z).astype(np.asarray(z).dtype); g = np.isin(t, s) | creux; return P[g], Z[g]
    def aplanit(self, p, z):
        """Pour les bus, là où il reste une marche de plus de 0,6 m : choisit d'un point à l'autre, entre le tablier et le sol, la suite la plus régulière, en s'écartant le moins possible du premier choix (z en décimètres, 0 : au sol)."""
        if len(p) < 2 or not (z > 0).any(): return z
        zt, d = self.z(p); zs = self.sol(p); l = np.hypot(*np.diff(p, axis=0).T); y = np.where(z > 0, z / 10, zs); e = np.abs(np.diff(y)); bord = (z[1:] > 0) | (z[:-1] > 0)
        if not (bord & (e > .6) & (e > .12 * l)).any(): return z
        h = np.where(z > 0, z / 10, zt); Y = np.stack([zs, h], 1); pont = (z > 0) | (d < 1.5) & (h > zs - .05); prix = .05 + .1 * np.nan_to_num(np.abs(h - zs)); C = np.stack([np.where(z > 0, prix, 0), np.where(pont, np.where(z > 0, 0, prix), 1e6)], 1); T = C[0]; de = []
        for i in range(1, len(p)):
            g = np.nan_to_num(np.abs(Y[i][None] - Y[i - 1][:, None])); q = T[:, None] + np.maximum(g - .1 * l[i - 1], 0) + .02 * g; de.append(q.argmin(0)); T = q.min(0) + C[i]
        k = [int(T.argmin())]
        for q in de[::-1]: k.append(int(q[k[-1]]))
        k = np.array(k[::-1]); n = np.where(k == 1, np.maximum(np.round(np.nan_to_num(h) * 10), 1), 0).astype(int); self.aplanis = getattr(self, "aplanis", 0) + int(((n > 0) != (z > 0)).sum()); return n
    def dessous(self, p, z):
        """Pour les bus qui passent sous un pont : par endroits (vers 2433, -716 par exemple) le modèle de terrain y remonte presque jusqu'au tablier, et l'on sauterait par-dessus cette fausse butte. Là où le sol fait ainsi une marche, on reste au niveau de la rue, supposé tout droit entre les deux derniers points sûrs de part et d'autre (z en décimètres, 0 : au sol). Le bus traverse alors la butte : les voitures, les vélos et les piétons n'y ont pas droit, on les verrait disparaître dans la terre. Le vrai remède est d'abaisser le terrain (cartes/jumeau/sous_ponts.py), comme au pont de la Rotonde."""
        zt, d = self.z(p); zs = self.sol(p); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); sous = (z == 0) & (d < 4); z = z.copy(); i = 0
        while i < len(p):
            j = i
            while j < len(p) and sous[j]: j += 1
            a, b = i - 1, j; i = j + 1
            if b - a < 2 or a < 0 or b >= len(p) or z[a] or z[b]: continue
            e = np.abs(np.diff(zs[a:b + 1])); y = np.interp(s[a:b + 1], s[[a, b]], zs[[a, b]]); h = zs[a:b + 1] - y; pris = h > .3
            if not ((e > .6) & (e > .12 * np.diff(s[a:b + 1]))).any() or not h.max() > 1 or abs(zs[b] - zs[a]) > .08 * (s[b] - s[a]) or (zt[a:b + 1] - y)[pris].min() < 3: continue
            pris[:-1] |= pris[1:].copy(); pris[1:] |= pris[:-1].copy()      # et les deux voisins : la page va tout droit entre deux points qui portent une altitude, sinon elle reprend le terrain
            z[a:b + 1][pris] = np.round(y[pris] * 10); self.buttes = getattr(self, "buttes", 0) + int(pris.sum())
        return z
    def raccorde(self, p, z):
        """Au bout d'un pont, une rue au sol commence parfois sur le tablier : là où le sol se creuse sous elle, à moins de 25 m du bout, elle reste à la hauteur du tablier. Et entre le dernier point du tablier et le premier au sol, on descend tout droit si le terrain fait un creux : ce point-là porte alors l'altitude du sol (z en décimètres, 0 : au sol). Le creux peut n'être que sous le bout du tablier : à l'entrée nord de la Rotonde, les voitures s'enfonçaient de 2 m sur les trois derniers mètres."""
        zt, d = self.z(p); zs = self.sol(p); z = z.copy(); n = len(p); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); creux = (z == 0) & (d < .5) & (zt - zs > .4); i = 0
        while i < n:
            j = i
            while j < n and creux[j]: j += 1
            a, b = i - 1, j; i = j + 1
            if b - a < 2 or s[min(b, n - 1)] - s[max(a, 0)] > 25: continue
            bon = [abs((z[k] / 10 if z[k] else zs[k]) - zt[q]) < .4 + .12 * (abs(s[k] - s[q])) for k, q in ((a, a + 1), (b, b - 1)) if 0 <= k < n]
            if bon and all(bon): z[a + 1:b] = np.maximum(np.round(zt[a + 1:b] * 10), 1); self.bouts = getattr(self, "bouts", 0) + 1
        for c in (1, -1):
            for i in np.flatnonzero(z > 0):
                j = i + c
                if not 0 <= j < n or z[j] or not np.isfinite(zs[j]) or zs[j] <= 0: continue
                l = abs(s[j] - s[i]); h = z[i] / 10
                if l < 1.5 or l > 60 or abs(h - zs[j]) > .5 + .12 * l: continue
                t = np.arange(min(2.5, l / 4), l, min(2.5, l / 4))[:, None] / l; m = self.sol(p[i] + (p[j] - p[i]) * t)
                if (h + (zs[j] - h) * t[:, 0] - m).max() > .35 or l < 12 and h - zs[i] > .35: z[j] = round(zs[j] * 10); self.raccords = getattr(self, "raccords", 0) + 1
        return z
    def file_est(self, p, w):
        """La bretelle de la Rotonde, à sens unique vers le sud : sur les photos de rue, les voitures roulent à l'est de la double ligne et les vélos à l'ouest. On décale le tracé (la BD TOPO suit le milieu) ; la page met ensuite les voitures 25 cm à sa gauche et les vélos à sa droite, d'après la largeur w. Rend le tracé et la largeur en mètres."""
        for t in self.bas.bretelles():
            c = self.bas.le_long(t, p - O); k = (np.abs(c[1]) < 4) & (c[0] > t["s_axe"] + .01) & (c[0] < t["coupes"][-1][0] - .01)
            if k.mean() < .6: continue
            u = np.clip(np.minimum(c[0] - t["s0"], t["coupes"][-1][0] - c[0]) / 12, 0, 1); q = p.copy(); q[k] = self.bas.sur(t, c[0][k], 1.5 * u[k]) + O; return q, 6.
        return p, w
    def pose(self, p, pos):
        """Un tronçon (n, 3) → points serrés sur les ponts, et leur altitude en décimètres quand ils sont portés par un tablier (0 : au sol) ; faux si le tronçon passe sur l'eau sans pont."""
        L = shapely.LineString(p); near = self.a.query(L, predicate="dwithin", distance=8)
        if len(near) or pos > 0: p = shapely.get_coordinates(shapely.segmentize(L, 6), include_z=True)
        zt, d = self.z(p) if len(near) else (np.full(len(p), np.nan), np.full(len(p), np.inf)); zs = self.sol(p); zp = p[:, 2] if p.shape[1] > 2 else np.full(len(p), np.nan)
        haut = (d < (8 if pos > 0 else 1.5)) & (zt - np.where(np.isnan(zs), -99, zs) > .4);
        if pos <= 0: haut &= np.abs(zp - zt) < np.abs(zp - np.where(np.isnan(zs), zp - 1.5, zs))      # sans mention de pont : l'altitude de l'axe tranche entre le tablier et le sol dessous
        if len(near): haut |= self.bas.remblai(p[:, :2] - O)
        if pos < 0: haut[:] = False
        mer = shapely.contains_xy(self.eau, p[:, :2]) & ~haut; return p[:, :2], np.where(haut, np.maximum(np.round(np.nan_to_num(zt) * 10), 1), 0).astype(int), mer.mean() < .12 if len(p) < 9 else mer.sum() < 3


def carres():
    """Les carrés détaillés de la maquette, y compris ceux qu'on calcule : {nom: emprise}."""
    if "preparer" not in sys.modules: sys.path.insert(0, "cartes/jumeau")
    from preparer import CADRES
    return CADRES


def batiments(boite=None):
    """Emprises des bâtiments affichés : BD TOPO complète sur la zone détaillée, version légère de la page /nantes autour."""
    BOITE = shapely.box(*(boite or E))
    N = json.load(open(ILE + "batiments_nantes.json")); G = shapely.make_valid(np.array([shapely.Polygon(g[0], g[1:]) for _, g in N])); Z = shapely.box(*shapely.total_bounds(G)); P, _ = J.lit_bati(); P = np.array([shapely.Polygon(p) for p in P]); P = shapely.make_valid(P[shapely.intersects(P, BOITE.buffer(200))]); return np.concatenate([G, P[~shapely.intersects(P, Z)]])


def decale(p, d):
    """Tracé décalé de d mètres vers la droite (d : un nombre ou un par point)."""
    p = np.asarray(p, float); s = np.diff(p, axis=0); l = np.hypot(*s.T); g = l > 1e-6; s = s[g] / l[g, None]; p = np.concatenate([p[:1], p[1:][g]]); d = np.broadcast_to(np.asarray(d, float), len(g) + 1); d = np.concatenate([d[:1], d[1:][g]])
    if len(p) < 2: return p
    n = np.stack([s[:, 1], -s[:, 0]], 1); a, b = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]]); m = a + b; k = np.maximum((m * m).sum(1) / 2, .35); return p + m / k[:, None] * d[:, None]


# ------------------------------------------------------------------ combien de véhicules : routes numérotées, trafics moyens, stations de comptage
def trafics():
    """Télécharge ce que « reseau » relit. Licence Ouverte pour l'État et le Département, ODbL pour Nantes Métropole."""
    os.makedirs(TRAFIC, exist_ok=True); lit = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=120).read(); garde = lambda n, b: (open(TRAFIC + n, "wb").write(b), print("  %s %.0f Ko" % (n, len(b) / 1024), flush=True)); L = []
    def wfs(couche, champs, filtre):
        F = []
        while True:
            q = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="BDTOPO_V3:" + couche, OUTPUTFORMAT="application/json", SRSNAME="EPSG:2154", COUNT="5000", STARTINDEX=str(len(F)), SORTBY="cleabs", PROPERTYNAME=champs, CQL_FILTER=filtre + "BBOX(geometrie,%d,%d,%d,%d,'EPSG:2154')" % METRO); f = json.loads(lit("https://data.geopf.fr/wfs/ows?" + urllib.parse.urlencode(q)))["features"]; F += f
            if len(f) < 5000: return F
    garde("numeros.json", json.dumps(wfs("troncon_de_route", "cleabs,nature,importance,cpx_numero,sens_de_circulation,geometrie", "importance IN ('1','2','3') AND ")).encode()); garde("pr.json", json.dumps({"features": wfs("point_de_repere", "cleabs,route,numero,cote,type_de_pr,geometrie", "")}).encode())
    garde("tmja.csv", lit("https://static.data.gouv.fr/resources/trafic-moyen-journalier-annuel-sur-le-reseau-routier-national/20250818-100154/tmja-rrnc-2024.csv")); garde("tmja2019.csv", lit("https://static.data.gouv.fr/resources/trafic-moyen-journalier-annuel-sur-le-reseau-routier-national/20211222-165040/tmja-2019.csv")); garde("dep44.json", lit("https://data.loire-atlantique.fr/api/explore/v2.1/catalog/datasets/224400028_trafic-routes-departementales-de-loire-atlantique/exports/json?select=annee,section,route,x_p,y_p,tmja_tv,tmjo_tv"))
    garde("cyclable.json", lit(PORTAIL + "244400404_amenagements-cyclables-nantes-metropole/exports/json?select=ame_d,geo_shape,voie")); garde("refDir.csv", lit("https://tipi.bison-fute.gouv.fr/bison-fute-ouvert/publicationsDIR/QTV-DIR/refDir.csv"))
    S = "https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/"; ou = {i: g["position_geographique"] for g in json.loads(lit(S + "gares-de-voyageurs/exports/json?" + urllib.parse.urlencode({"where": 'codeinsee like "44*"'}))) for i in (g["codes_uic"] or "").split(";")}      # SNCF, ODbL
    garde("gares.json", json.dumps([{"nom": g["nom_gare"], "voyageurs": int(g["total_voyageurs_2025"]), **ou[g["code_uic_complet"]]} for g in json.loads(lit(S + "frequentation-gares/exports/json?" + urllib.parse.urlencode({"where": 'code_postal like "44*"', "select": "nom_gare,code_uic_complet,total_voyageurs_2025"}))) if g["total_voyageurs_2025"] and g["code_uic_complet"] in ou], ensure_ascii=False).encode())


def comptes(R):
    """Pour chaque rue : le trafic moyen d'un jour (deux sens, 0 si personne ne le publie) et la station de la DIR qui la décrit (0 : aucune).
    Le trafic d'une section vaut pour les rues de même numéro entre ses deux bouts ; celui d'un point du Département, à 2,5 km au plus. Une station vaut pour la chaussée de son sens, à 4 km au plus le long de la même route."""
    mi = np.array([shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(r["p"]), .5, normalized=True))[0] for r in R]); num = [""] * len(R); N = [f for f in json.load(open(TRAFIC + "numeros.json")) if f["properties"]["cpx_numero"]]; G = [J.shape(f["geometry"]) for f in N]; A = STRtree(G)
    for i, r in enumerate(R):
        if r["imp"] > 3 and r["cl"] != 3: continue
        k = A.query_nearest(shapely.Point(mi[i]), max_distance=1.5, all_matches=False)
        if len(k): num[i] = N[k[0]]["properties"]["cpx_numero"].split("/")[0]
    par = collections.defaultdict(list)
    for i, n in enumerate(num):
        if n and not R[i]["br"]: par[n].append(i)
    court = lambda t: t[0] + str(int("".join(c for c in t[1:5] if c.isdigit()) or 0)) if t else ""; tmj = np.zeros(len(R)); f = lambda s: float(str(s).replace(",", ".") or 0); vu = collections.Counter()
    T = pd.concat([pd.read_csv(TRAFIC + n, sep=";", dtype=str, encoding="latin1", keep_default_na=False)[["route", "xD", "yD", "xF", "yF", "TMJA"]] for n in ("tmja.csv", "tmja2019.csv")]).reset_index(drop=True); T = T[[METRO[0] - 5000 < f(x) < METRO[2] + 5000 and METRO[1] - 5000 < f(y) < METRO[3] + 5000 for x, y in zip(T.xD, T.yD)]]; S = collections.defaultdict(list)
    C24 = len(pd.read_csv(TRAFIC + "tmja.csv", sep=";", dtype=str, encoding="latin1"))      # 2024 pour les autoroutes concédées ; le reste de l'État n'est publié que jusqu'en 2019
    N24 = collections.defaultdict(list)                              # une ligne de 2019 ne cède la place que si 2024 décrit le même tronçon, pas seulement la même route
    for r in T.itertuples():
        if r.Index < C24: N24[court(r.route)].append(shapely.LineString([(f(r.xD), f(r.yD)), (f(r.xF), f(r.yF))]))
    neuf = lambda r: min((g.distance(shapely.Point((f(r.xD) + f(r.xF)) / 2, (f(r.yD) + f(r.yF)) / 2)) for g in N24[court(r.route)]), default=1e9) > 800
    for r in T.itertuples():
        if f(r.TMJA) > 0: (r.Index < C24 or neuf(r)) and S[court(r.route)].append((np.array([f(r.xD), f(r.yD)]), np.array([f(r.xF), f(r.yF)]), f(r.TMJA)))
    for n, l in S.items():
        for i in par.get(n, []): e, q = min(((np.hypot(*(mi[i] - a)) + np.hypot(*(mi[i] - b)) - np.hypot(*(a - b)), t) for a, b, t in l), key=lambda z: z[0]); (e < 1500) and (tmj.__setitem__(i, q), vu.update(["État"]))
    D = {}
    for r in json.load(open(TRAFIC + "dep44.json")):
        if r["x_p"] and r["tmja_tv"] and int(r["annee"]) >= 2018 and (r["section"] not in D or r["annee"] > D[r["section"]]["annee"]): D[r["section"]] = r
    P = collections.defaultdict(list)
    for r in D.values(): P[court(r["route"].split()[-1])].append((r["x_p"], r["y_p"], r["tmja_tv"]))
    for n, l in P.items():
        l = np.array(l, float)
        for i in par.get(n, []): d = np.hypot(*(l[:, :2] - mi[i]).T); k = d.argmin(); (tmj[i] == 0 and d[k] < 2500) and (tmj.__setitem__(i, l[k, 2]), vu.update(["Département"]))
    # les stations : borne et distance → point sur la route, puis la chaussée du bon sens
    B = collections.defaultdict(dict)
    for q in json.load(open(TRAFIC + "pr.json"))["features"]:
        p = q["properties"]
        if str(p["numero"]).isdigit(): B[p["route"]].setdefault(int(p["numero"]), []).append(q["geometry"]["coordinates"][:2])
    B = {n: {k: np.mean(v, 0) for k, v in b.items()} for n, b in B.items()}; ST, sans = [], []
    for l in open(TRAFIC + "refDir.csv", encoding="latin1"):
        c = l.strip().split(";")
        if len(c) < 9 or c[1] != "DIRO" or "44." not in c[0] or not c[3]: continue
        n, k, ab, sens = court(c[3]), int(c[4] or -1), float(c[5] or 0), c[8]; b = B.get(n, {})
        j = next((j for j in (k + 1, k - 1, k + 2) if j in b), None)      # la N249 n'a pas de borne 1 : la direction se lit alors sur la borne 2
        if k not in b or j is None or sens not in "12" or not par.get(n): sans.append((c[0], n, k)); continue
        u = (b[j] - b[k]) * (1 if j > k else -1); u = u / max(np.hypot(*u), 1); p = b[k] + u * ab; ST.append({"id": c[0], "route": n, "sens": int(sens), "p": p, "u": u, "lieu": f"{n}, borne {k}"})
    dirs = np.array([(q := r["p"][:, :2])[-1] - q[0] for r in R]); st = np.zeros(len(R), int); dst = np.full(len(R), 4000.); bon = []
    for s in ST:
        l = [i for i in par[s["route"]] if R[i]["sens"]]; k = [i for i in l if np.hypot(*(mi[i] - s["p"])) < 900 and (dirs[i] @ s["u"] > 0) == (s["sens"] == 1)]
        if not k: sans.append((s["id"], s["route"], "pas de chaussée")); continue
        s["e"] = min(k, key=lambda i: shapely.LineString(R[i]["p"][:, :2]).distance(shapely.Point(s["p"]))); bon.append(s)
    sortie = collections.defaultdict(list); entree = collections.defaultdict(list)
    for n in par:
        for i in par[n]:
            if R[i]["sens"]: sortie[n, R[i]["a"]].append(i); entree[n, R[i]["b"]].append(i)
    lg = np.array([shapely.LineString(r["p"]).length for r in R])
    for j, s in enumerate(bon):                                      # de proche en proche, sans changer de route ni de sens
        for suite, bout in ((sortie, "b"), (entree, "a")):
            pile = [(s["e"], 0.)]; vus = set()
            while pile:
                i, d = pile.pop()
                if i in vus or d > 4000: continue
                vus.add(i)
                if d < dst[i] or i == s["e"]: dst[i], st[i] = (0 if i == s["e"] else d), j + 1
                pile += [(k, d + lg[i]) for k in suite.get((s["route"], R[i][bout]), [])]
    km = lambda m: lg[m].sum() / 1000; print("  trafic moyen connu : %.0f km de rues" % km(tmj > 0), dict(vu), "· stations posées :", len(bon), "sur", len(bon) + len(sans), "· sans place :", sans, "· %.0f km de chaussée décrits par une station" % km(st > 0)); print("  exemples :", [(s["id"], s["lieu"], s["sens"], round(tmj[s["e"]])) for s in bon[:8]])
    return tmj, st, [{"id": s["id"], "lieu": s["lieu"], "e": s["e"]} for s in bon], num


# ------------------------------------------------------------------ comptages vélo
def velo():
    """Moyenne de chaque boucle, heure par heure, sur les douze derniers mois : jours ouvrés, puis samedis et dimanches."""
    lit = lambda jeu, **k: json.load(urllib.request.urlopen(PORTAIL + jeu + "?" + urllib.parse.urlencode(k), timeout=60)); B = {b["boucle_num"]: [b["libelle"], *J.L93.transform(b["geolocalisation"]["lon"], b["geolocalisation"]["lat"])] for b in lit("244400404_comptages-velo-nantes-metropole-boucles-comptage/exports/json") if b["geolocalisation"]}
    an = (datetime.date.today() - datetime.timedelta(365)).isoformat(); out = {}; sel = "boucle_num," + ",".join("avg(`%02d`) as h%02d" % (h, h) for h in range(24))
    for nom, jours in (("semaine", "'1','2','3','4','5'"), ("weekend", "'6','7'")):
        for r in lit("244400404_comptages-velo-nantes-metropole/records", select=sel, group_by="boucle_num", limit=100, where=f"jour>='{an}' and probabilite_presence_anomalie is null and jour_de_la_semaine in ({jours})")["results"]:
            if r["boucle_num"] in B: out.setdefault(r["boucle_num"], {"nom": B[r["boucle_num"]][0], "x": round(B[r["boucle_num"]][1], 1), "y": round(B[r["boucle_num"]][2], 1)})[nom] = [round(r["h%02d" % h] or 0, 2) for h in range(24)]
    json.dump({"depuis": an, "lu": datetime.date.today().isoformat(), "boucles": out}, open(J.B + "velo_heures.json", "w"), ensure_ascii=False); print("  boucles :", len(out), "· depuis le", an)


# ------------------------------------------------------------------ rues
def file_edges(R):
    """Réunit les tronçons qui se suivent sans carrefour et se ressemblent ; rend les tronçons réunis avec leurs deux nœuds."""
    cle = lambda q: (round(q[0], 1), round(q[1], 1)); deg = collections.defaultdict(list)
    for i, r in enumerate(R): r["a"], r["b"] = cle(r["p"][0]), cle(r["p"][-1]); deg[r["a"]].append(i); deg[r["b"]].append(i)
    pareil = lambda r, s: all(r[k] == s[k] for k in ("w", "v", "imp", "sens", "cl", "br", "pos")); mort = [False] * len(R)
    for n, l in list(deg.items()):
        if len(l) != 2 or l[0] == l[1]: continue
        r, s = R[l[0]], R[l[1]]
        if not pareil(r, s): continue
        if r["b"] != n and r["sens"] or r["b"] != n and s["b"] == n: r, s, l = s, r, l[::-1]
        if r["b"] != n:
            if r["sens"]: continue
            r["p"] = r["p"][::-1]; r["a"], r["b"] = r["b"], r["a"]
        if s["a"] != n:
            if s["sens"]: continue
            s["p"] = s["p"][::-1]; s["a"], s["b"] = s["b"], s["a"]
        if r["b"] != n or r["a"] == s["b"]: continue
        r["p"] = np.concatenate([r["p"], s["p"][1:]]); r["b"] = s["b"]; r["nom"] = r["nom"] or s["nom"]; mort[l[1]] = True; m = deg[s["b"]]; m[m.index(l[1])] = l[0]
    return [r for r, x in zip(R, mort) if not x]


def pistes(R, TB, AM, MU):
    """Les pistes cyclables et voies vertes hors chaussée (Nantes Métropole), raccordées aux carrefours des rues à moins de 10 m. Celle qui longe une rue à moins de 14 m la note : ses vélos roulent alors sur la piste."""
    nd = {}
    for r in R: nd.setdefault(r["a"], r["p"][0][:2]); nd.setdefault(r["b"], r["p"][-1][:2])
    cles = list(nd); K = cKDTree(np.array([nd[k] for k in cles])); PRES = shapely.buffer(shapely.union_all([BOITE, *(shapely.box(*c) for c in carres().values())]), 300, join_style="mitre"); shapely.prepare(PRES); G = [shapely.LineString(r["p"]) for r in R]; A = STRtree(G); out = []; refus = collections.Counter(); bouts = []
    for q in json.load(open(TRAFIC + "cyclable.json")):
        if q["ame_d"] not in ("PISTE CYCLABLE", "VOIE VERTE", "AMENAGEMENT MIXTE PIETON VELO HORS VOIE VERTE", "DOUBLE SENS CYCLABLE PISTE") or not q["geo_shape"]: continue
        g = q["geo_shape"]["geometry"]
        for l in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            p = np.array(J.L93.transform(*np.array(l, float).T[:2])).T; L = shapely.simplify(shapely.LineString(p), .2)
            if L.length < 12 or not PRES.contains(L.interpolate(.5, normalized=True)): refus["courte ou hors des carrés"] += 1; continue
            if shapely.length(shapely.intersection(MU[AM.query(L, predicate="intersects")], L)).sum() > 1.5: refus["traverse un bâtiment"] += 1; continue
            p, z, ok = TB.pose(shapely.get_coordinates(L), 0)
            if not ok: refus["sur l'eau"] += 1; continue
            bouts += [(len(out), 0), (len(out), -1)]; out.append({"p": p, "z": z, "w": 2.6, "v": 0, "imp": 6, "sens": False, "cl": 4, "br": False, "pos": 0, "nom": "", "mur": False, "piste": True})
    E_ = np.array([out[i]["p"][k] for i, k in bouts]); d, j = K.query(E_); grp = list(range(len(E_))); tete = lambda i: i if grp[i] == i else tete(grp[i])
    for a, b in cKDTree(E_).query_pairs(3.): grp[tete(a)] = tete(b)
    for n, (i, k) in enumerate(bouts):
        r = out[i]; t = tete(n)
        if d[n] < 10: c = cles[j[n]]; r["p"][k] = nd[c]
        else: c = ("piste", t); r["p"][k] = E_[t]
        r["a" if k == 0 else "b"] = c
    for r in out:                                                  # la rue longée : à moins de 14 m sur la moitié de la piste au moins, dans la même direction
        L = shapely.LineString(r["p"]); v = collections.Counter(); n = max(int(L.length / 15), 3); u = r["p"][-1] - r["p"][0]
        for s in np.linspace(.1, .9, n):
            for k in A.query(L.interpolate(s, normalized=True), predicate="dwithin", distance=14): v[int(k)] += 1
        l = [(c, k) for k, c in v.items() if c >= .4 * n and R[k]["cl"] != 3 and abs((w := R[k]["p"][-1][:2] - R[k]["p"][0][:2]) @ u) > .7 * np.hypot(*w) * np.hypot(*u)]; r["longe"] = [k for _, k in l]
    print("  pistes et voies vertes : %d, %.0f km · qui longent une rue : %d · laissées : %s" % (len(out), sum(shapely.LineString(r["p"]).length for r in out) / 1000, sum(len(r["longe"]) > 0 for r in out), dict(refus))); return [r for r in out if shapely.LineString(r["p"]).length > 3]


def reseau():
    TB = Tabliers(); PRES = shapely.buffer(shapely.union_all([BOITE, *(shapely.box(*c) for c in carres().values())]), 300, join_style="mitre"); shapely.prepare(PRES); R = [r for r in rues(boite=METRO) if r["cl"] < 4]; print("  souterrains laissés de côté : %.1f km" % (sum(shapely.LineString(r["p"]).length for r in R if r["pos"] < 0) / 1000), sorted({r["nom"] for r in R if r["pos"] < 0 and r["cl"] > 1}))
    R = [r for r in R if r["pos"] >= 0 and (r["imp"] <= 4 or r["cl"] in (2, 3) or PRES.contains(shapely.Point(r["p"][len(r["p"]) // 2][:2])))]; n0 = len(R); R = file_edges(R); print("  tronçons :", n0, "→", len(R)); garde, sans = [], []
    for r in R:
        c = shapely.simplify(shapely.LineString(r["p"]), .15); r["p"], r["z"], ok = TB.pose(shapely.get_coordinates(c, include_z=True), r["pos"])
        if r["pos"] > 0: r["p"], r["z"] = TB.enjambe(r["p"], r["z"]); r["p"], r["w"] = TB.file_est(r["p"], r["w"]) if r["v"] > 0 else (r["p"], r["w"])
        r["z"] = TB.raccorde(r["p"], r["z"])
        ok = ok or r["pos"] > 0 and r["imp"] <= 3 and shapely.length(shapely.intersection(shapely.LineString(r["p"]), TB.eau)) < 60      # un ruisseau passé sur un petit pont que la maquette ne dessine pas : une grande route ne s'arrête pas là
        if len(r["p"]) > 1 and shapely.LineString(r["p"]).length > .5: (garde if ok else sans).append(r)
    print("  sur l'eau sans pont dans la maquette, écartés :", len(sans), [(r["nom"], r["imp"], *np.round(r["p"][0][:2] - O).astype(int)) for r in sorted(sans, key=lambda r: r["imp"])][:25], "· sur un tablier :", sum((r["z"] > 0).any() for r in garde)); R = garde
    MU = shapely.buffer(batiments(METRO), -.4); AM = STRtree(MU); ferme = 0      # une rue qui traverse un bâtiment (porche, parking couvert) : la maquette n'a pas le passage, personne n'y roule
    for r in R:
        L = shapely.LineString(r["p"]); k = AM.query(L, predicate="intersects"); r["mur"] = len(k) > 0 and not (r["z"] > 0).any() and shapely.length(shapely.intersection(shapely.unary_union(MU[k]), L)) > 1.5
        if r["mur"]: r["v"] = 0; ferme += 1
    print("  ponts absents de la maquette, franchis tout droit :", getattr(TB, "enjambes", 0)); print("  rues fermées, elles traversent un bâtiment :", ferme); tmj, station, STA, num = comptes(R); PI = pistes(R, TB, AM, MU); n_rues = len(R); R = R + PI; tmj, station = np.concatenate([tmj, np.zeros(len(PI))]), np.concatenate([station, np.zeros(len(PI), int)])
    # l'axe de trafic en direct : les rues à moins de 14 m de son tracé et dans la même direction
    F = json.load(urllib.request.urlopen(PORTAIL + "244400404_fluidite-axes-routiers-nantes-metropole/exports/json", timeout=60)); auto = [i for i, r in enumerate(R) if r["v"] > 0]; A = STRtree([shapely.LineString(R[i]["p"]) for i in auto]); votes = collections.defaultdict(collections.Counter); ids, sens_ok = [], collections.Counter()
    for k, f in enumerate(sorted(F, key=lambda f: f["cha_id"])):
        ids.append(f["cha_id"]); g = f["geo_shape"]["geometry"]["coordinates"]; L = shapely.LineString(np.array(J.L93.transform(*np.array(g).T[:2])).T)
        for s in np.arange(5, L.length, 10):
            q, q2 = L.interpolate(s), L.interpolate(min(s + 4, L.length)); u = np.array([q2.x - q.x, q2.y - q.y]); u /= max(np.hypot(*u), 1e-6); mieux = None
            for i in A.query(q, predicate="dwithin", distance=14):
                r = R[auto[i]]; G = A.geometries[i]; m = G.project(q); a, b = G.interpolate(max(m - 2, 0)), G.interpolate(min(m + 2, G.length)); v = np.array([b.x - a.x, b.y - a.y]); v /= max(np.hypot(*v), 1e-6); c = float(u @ v)
                if abs(c) < .8: continue
                if r["sens"]: sens_ok[c > 0] += 1
                d = G.distance(q) + r["imp"] * .8
                if mieux is None or d < mieux[0]: mieux = (d, auto[i])
            if mieux: votes[mieux[1]][k + 1] += 10
    axe = np.zeros((len(R), 2), int); longs = np.array([shapely.LineString(r["p"]).length for r in R])
    for i, v in votes.items():                                     # le tracé des axes n'est pas dessiné dans le sens de la circulation : une rue à double sens garde ses deux axes sans dire lequel est lequel
        l = [k for k, n in v.most_common(2) if n >= .4 * longs[i]]; axe[i, :len(l)] = l
    print("  axes en direct :", len(ids), "· présents dans l'emprise :", len(set(axe.ravel()) - {0}), "· %.1f km de rue suivis sur %.1f km ouverts aux voitures · tracé de l'axe dans le sens de la rue à sens unique : %.0f %%" % (longs[(axe > 0).any(1)].sum() / 1000, longs[[r["v"] > 0 for r in R]].sum() / 1000, 100 * sens_ok[True] / max(sum(sens_ok.values()), 1)))
    # vélos : comptés sur les rues qui portent une boucle, estimés ailleurs d'après les boucles voisines et l'importance de la rue
    V = json.load(open(J.B + "velo_heures.json"))["boucles"].values(); pk = lambda b: max(np.mean(b["semaine"][7:9]), np.mean(b["semaine"][16:19])); BX = np.array([(b["x"], b["y"]) for b in V if "semaine" in b]); BV = np.array([pk(b) for b in V if "semaine" in b]); prof = {k: np.sum([b[k] for b in V if k in b], 0) for k in ("semaine", "weekend")}
    mi = np.array([shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(r["p"]), .5, normalized=True))[0] for r in R]); t = cKDTree(BX); d, i = t.query(mi, k=4); loc = (BV[i] / (d + 60)).sum(1) / (1 / (d + 60)).sum(1); base = np.array([{1: 0, 2: .5, 3: .55, 4: .45, 5: .16, 6: .05}[r["imp"]] * (0 if r["cl"] == 3 else 1) for r in R]); ve = loc * base * [.55 / .05 if r.get("piste") else 1 for r in R] / (1 + (d[:, 0] / 2500) ** 2); pres = 0      # loin des compteurs, les vélos se font rares : supposé, faute de mesure
    G = [shapely.LineString(r["p"]) for r in R]; S = STRtree(G)
    for (x, y), v in zip(BX, BV):
        for k in S.query(shapely.Point(x, y), predicate="dwithin", distance=14): ve[k] = max(ve[k], v); pres += 1
    for i, r in enumerate(R):                                      # un vélo roule au bord de la rue : ce bord aussi doit être libre
        c = r["p"]; d = r["w"] / 4 if r["v"] == 0 else r["w"] / 2 - .4; l = [shapely.LineString(decale(c, d))] + ([] if r["sens"] else [shapely.LineString(decale(c, -d))])
        if r["mur"] or not (r["z"] > 0).any() and any(shapely.length(shapely.intersection(MU[AM.query(g, predicate="intersects")], g)).sum() > .3 for g in l): ve[i] = 0
    for i in range(n_rues, len(R)):                                # la piste prend les quatre cinquièmes des vélos de la rue qu'elle longe
        l = [k for k in R[i]["longe"] if ve[k] > 0]
        if l and ve[i] > 0: ve[i] = max(ve[i], .8 * max(ve[k] for k in l)); R[i]["prend"] = l
    prises = collections.defaultdict(list)
    for r in R[n_rues:]:
        for k in r.get("prend", ()): prises[k].append(shapely.LineString(r["p"]).buffer(16))
    for k, l in prises.items(): g = shapely.LineString(R[k]["p"]); ve[k] *= 1 - .8 * min(1, g.intersection(shapely.union_all(l)).length / g.length)      # au prorata de la part vraiment longée
    ve = np.round(ve); print("  boucles vélo :", len(BX), "· rues et pistes qui portent une boucle :", pres, "· le plus fort : %d vélos par heure à la pointe" % ve.max())
    o = ordre([r["p"] for r in R]); R = [R[i] for i in o]; axe, ve, tmj, station = axe[o], ve[o], tmj[o], station[o]; noeuds = {}; N = lambda k: noeuds.setdefault(k, len(noeuds)); a = [(N(r["a"]), N(r["b"])) for r in R]; xy = ecarts([r["p"] for r in R]); noms = sorted({r["nom"] for r in R}); rang = {s: i for i, s in enumerate(noms)}; a = np.array(a)
    ecrit("reseau.bin", {"licence": "Rues : BD TOPO (IGN), trafics moyens et stations de comptage : État (DIR Ouest) et Loire-Atlantique, Licence Ouverte 2.0. Profils vélo, pistes cyclables et axes de fluidité : Nantes Métropole, ODbL 1.0.", "stations": [[s["id"], s["lieu"], int(np.flatnonzero(o == s["e"])[0])] for s in STA], "n": len(R), "noeuds": len(noeuds), "axes": ids, "noms": noms, "velo": {k: [round(float(x), 3) for x in v / prof["semaine"].max()] for k, v in prof.items()}}, [
        *xy, ("z", np.concatenate([r["z"] for r in R]), "<i2"), ("a", a[:, 0], "<i4"), ("b", a[:, 1], "<i4"), ("nom", [rang[r["nom"]] for r in R], "<u2"), ("axe", axe[:, 0], "<u2"), ("axe2", axe[:, 1], "<u2"),
        ("w", [round(r["w"] * 10) for r in R], "u1"), ("v", [r["v"] for r in R], "u1"), ("imp", [r["imp"] for r in R], "u1"), ("genre", [r["cl"] | (8 if r["sens"] else 0) | (16 if r["br"] else 0) for r in R], "u1"), ("velo", ve, "<u2"), ("tmj", np.round(tmj / 10), "<u2"), ("dir", station, "u1")])


# ------------------------------------------------------------------ à pied
def gare(L):
    """L'affluence des gares, d'après leur fréquentation de 2025 (SNCF). Supposés : 9 % des voyageurs d'un jour à l'heure de pointe, quatre minutes à pied autour de la gare, la moitié qui montent, dix minutes d'attente sur le quai. Rend les points d'attente des quais de Nantes, dans un ordre quelconque : la page en prend une part selon l'heure."""
    m = np.array([l[0].interpolate(.5, normalized=True).coords[0][:2] for l in L]); W = np.array([l[0].length * {1: .085, 3: .05}.get(l[3], .055) for l in L]); att = []
    for g in json.load(open(TRAFIC + "gares.json")):
        c = np.array(J.L93.transform(g["lon"], g["lat"])); d = np.hypot(*(m - c).T); f = np.exp(-(d / 170) ** 2) * (d < 450); h = g["voyageurs"] / 365 * .09
        if (f * W).sum() < 5: continue
        a, avant = np.array([l[2] for l in L]), 0; bas, haut = 0., 60.
        for _ in range(40):                                        # l'amplitude qui met le bon nombre de passants, sachant qu'une rue ne passe pas au-delà du plein
            k = (bas + haut) / 2; n = ((np.minimum(1, a + k * f) - a) * W).sum(); bas, haut = (k, haut) if n < h * 4 / 60 else (bas, k)
        for i in np.flatnonzero(f): L[i][2] = min(1, a[i] + bas * f[i])
        if h > 100 or n > 3: print("  gare %s : %d voyageurs à l'heure de pointe, %d passants de plus autour" % (g["nom"], h, n))
        if g["nom"] == "Nantes": att = h
    Q = json.load(open("data/jumeau/ile/ile/quais_releve.json"))["quais"]; rng = np.random.default_rng(7); P = [shapely.Polygon(q["p"], q["trous"]).buffer(0).buffer(-1.3) for q in Q]; A = np.array([p.area for p in P]); out = []; abri = [shapely.MultiPoint(q["dedans"]).buffer(22) for q in Q]; n = int(att * .5 / 6)
    while len(out) < n:
        i = rng.choice(len(P), p=A / A.sum()); x0, y0, x1, y1 = P[i].bounds; x, y = rng.uniform((x0, y0), (x1, y1)); p = shapely.Point(x, y)
        if P[i].contains(p) and (abri[i].contains(p) or rng.random() < .3) and all((x - a) ** 2 + (y - b) ** 2 > .7 for a, b, _ in out): out.append((x, y, Q[i]["z"]))
    print("  sur les quais de Nantes, à la pointe : %d personnes" % len(out)); return [[round(10 * v) for v in (x, -y, z)] for x, y, z in out]


def marche():
    TB = Tabliers(); G = batiments(METRO); Z = shapely.union_all([shapely.box(*PIED), *(shapely.box(*c) for c in carres().values())]); shapely.prepare(Z); B = shapely.buffer(G[shapely.intersects(G, Z.buffer(400))], .35); AB = STRtree(B); R = [r for r in rues(boite=METRO) if r["pos"] >= 0 and shapely.intersects(Z, shapely.LineString(r["p"]))]; mur = lambda g: shapely.unary_union(B[AB.query(g, predicate="intersects")])
    ch = [r for r in R if r["v"] > 0]; CH = np.array([shapely.LineString(r["p"][:, :2]).buffer(r["w"] / 2 + .15, cap_style="flat") for r in ch]); AC = STRtree(CH); rng = np.random.default_rng(44); print("  bâtiments :", len(B), "· rues et chemins :", len(R), "· ouverts aux voitures :", len(ch), flush=True)
    centre = O + (690, 830); T_ = json.load(open("app/site/jumeau/couches/transport.json")); tram = np.array([a[:2] for a in T_["arrets"] if any(T_["lignes"][i][3] == 0 for i in a[3])]) + O; KT = cKDTree(tram)
    def monde(p, pieton):                                          # affluence, supposée : le centre, les abords des stations de tram, les rues piétonnes
        d = math.dist(p, centre); return min(1, (.05 + .75 * math.exp(-(d / 750) ** 2) + .22 * math.exp(-KT.query(p)[0] / 130)) * (1.35 if pieton else .75))
    L = []                                                         # [ligne, altitudes, affluence, genre]
    def ajoute(g, pos, pieton, genre):
        for q in shapely.get_parts(g):
            if q.geom_type != "LineString" or q.length < 3: continue
            m = q.interpolate(.5, normalized=True)
            if not Z.contains(m): continue
            p, z, ok = TB.pose(shapely.get_coordinates(q), pos); z = TB.raccorde(p, z)
            if ok and not (shapely.contains_xy(TB.eau, p) & (z == 0)).any(): L.append([shapely.LineString(p), z, monde((m.x, m.y), pieton), genre])
    for r in R:
        p, pos = r["p"][:, :2], r["pos"]; axe = shapely.LineString(p); axe = shapely.simplify(axe, .15); c = shapely.get_coordinates(axe)
        if len(c) < 2 or r["cl"] == 3 or r["v"] > 55: continue
        if r["v"] > 0 or r["cl"] in (1, 2): decal = [(s * (r["w"] / 2 + e), 0) for s in (1, -1) for e in (1.3, .7)]; pieton = False
        elif r["cl"] >= 4: decal = [(0, 0)]; pieton = r["cl"] != 4
        else: decal = [(s * min(max(r["w"] / 4, .9), 1.6), 0) for s in (1, -1)]; pieton = True
        obst = None; fait = {}
        for d, _ in decal:
            l = shapely.LineString(decale(c, d)) if d else axe
            if not l.is_valid or l.length < 3: continue
            m = mur(l); q = l.difference(m) if not m.is_empty else l; vu = AC.query(q, predicate="intersects")
            if len(vu): q = q.difference(shapely.unary_union(CH[vu]))
            s = d > 0
            if s in fait and not pieton: q = q.difference(fait[s].buffer(1.2)) if not fait[s].is_empty else q      # au plus près de la chaussée seulement là où le trottoir large ne passe pas
            else: fait[s] = q
            ajoute(q, pos, pieton, 1 if pieton and r["cl"] < 4 else 2 if r["cl"] == 6 else 0)
    nb = len(L); print("  trottoirs et chemins :", nb, "· %.0f km" % (sum(l[0].length for l in L) / 1000), flush=True)
    # places : là où l'espace piéton est large, on le traverse en tous sens
    pl = shapely.unary_union([shapely.LineString(r["p"][:, :2]).buffer(24) for r in R if r["cl"] == 0 and r["v"] == 0 and r["pos"] == 0 and shapely.LineString(r["p"][:, :2]).distance(shapely.Point(centre)) < 1100]); rail = shapely.unary_union([shapely.LineString(p[:, :2]).buffer(3.2) for p, *_ in rails()]); libre = pl.difference(mur(pl.buffer(1)).buffer(.6)).difference(shapely.unary_union(CH[AC.query(pl, predicate="intersects")]).buffer(1)).difference(TB.eau.buffer(2)).difference(rail)
    for g in shapely.get_parts(libre):
        coeur = g.buffer(-7)
        for h in shapely.get_parts(coeur):
            if h.is_empty or h.area < 60: continue
            H = h.buffer(6); x0, y0, x1, y1 = H.bounds; n = int(min(H.area / 130, 40)); shapely.prepare(H); k = 0
            for _ in range(n * 30):
                if k >= n: break
                a, b = rng.uniform((x0, y0), (x1, y1), (2, 2)); l = shapely.LineString([a, b])
                if 12 < l.length < 70 and H.contains(l): ajoute(l, 0, True, 3); k += 1
    print("  traversées de places :", len(L) - nb, flush=True); quais = gare(L); L = [L[i] for i in ordre([shapely.get_coordinates(l[0]) for l in L])]
    # d'un bout à l'autre : le trottoir d'en face, le coin de la rue. Jamais à travers un mur ou l'eau.
    P = [shapely.get_coordinates(l[0]) for l in L]; bouts = np.array([p[k] for p in P for k in (0, -1)]); zb = np.array([l[1][k] for l in L for k in (0, -1)]); pr = cKDTree(bouts).query_pairs(15, output_type="ndarray"); d = np.hypot(*(bouts[pr[:, 0]] - bouts[pr[:, 1]]).T); g = (pr[:, 0] // 2 != pr[:, 1] // 2) & ((zb[pr[:, 0]] > 0) == (zb[pr[:, 1]] > 0)); pr, d = pr[g], d[g]; o = np.argsort(d); pr, d = pr[o], d[o]
    seg = shapely.linestrings(np.stack([bouts[pr[:, 0]], bouts[pr[:, 1]] + (.01, 0)], 1)); bon = np.ones(len(pr), bool); bon[AB.query(seg, predicate="intersects")[0]] = False; bon &= ~(shapely.intersects(TB.eau, seg) & (zb[pr[:, 0]] == 0)); trav = np.zeros(len(pr), bool); trav[STRtree(shapely.buffer(CH, -.4)).query(seg, predicate="intersects")[0]] = True; V = collections.defaultdict(list); nt = collections.Counter()
    for (a, b), e, k, t in zip(pr, d, bon, trav):
        if not k or (e > 7 and not t): continue
        if nt[a, t] < 2 and nt[b, t] < 2: nt[a, t] += 1; nt[b, t] += 1; V[a].append(2 * b + t); V[b].append(2 * a + t)
    lien = [sorted(V[i]) for i in range(len(bouts))]; print("  bouts reliés : %.0f %%" % (100 * np.mean([len(v) > 0 for v in lien])), "· traversées de chaussée :", int(sum(x & 1 for v in lien for x in v) / 2))
    src = np.repeat(np.arange(len(lien)), [len(v) for v in lien])
    ecrit("marche.bin", {"n": len(L), "quais": quais, "licence": "Rues : BD TOPO (IGN), Licence Ouverte 2.0. Fréquentation des gares : SNCF, ODbL."}, [*ecarts(P), ("z", np.concatenate([l[1] for l in L]), "<i2"), ("lien", np.concatenate([np.array(v, int) for v in lien]) - 2 * src, "<i4"), ("nl", [len(v) for v in lien], "u1"), ("monde", [round(255 * l[2]) for l in L], "u1"), ("genre", [l[3] for l in L], "u1")])


# ------------------------------------------------------------------ trams et bus
def rails(marge=3000):
    for f in J.feats("voie_ferree.geojson"):
        q = f["properties"]
        if q["nature"] == "Tramway" and q["etat_de_l_objet"] == "En service": yield shapely.get_coordinates(J.shape(f["geometry"]), include_z=True), int(q["nombre_de_voies"] or 1), int(q["position_par_rapport_au_sol"] or 0)


def graphe(lignes):
    """(points (n, 3), sens unique ?, poids, attribut) → sommets, matrice des coûts, attribut de chaque pas. Un carrefour coupe toujours les rues : au milieu d'un pont ou d'un souterrain, un sommet commun avec la rue du dessous n'en est pas un (tri fait dans l'emprise seulement : au-delà, les trajets ne se voient pas)."""
    ids, pts, I, K, V, A = {}, [], [], [], [], {}
    def nd(p, niveau):
        k = (round(p[0], 1), round(p[1], 1), niveau if METRO[0] < p[0] < METRO[2] and METRO[1] < p[1] < METRO[3] else 0)
        if k not in ids: ids[k] = len(pts); pts.append(p)
        return ids[k]
    for p, sens, w, at in lignes:
        p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 20), include_z=True)
        for j, (a, b) in enumerate(zip(p[:-1], p[1:])):
            i, k = nd(a, at[2] if j else 0), nd(b, at[2] if j < len(p) - 2 else 0); d = max(math.dist(a[:2], b[:2]), .01) * w
            if i != k: I.extend((i, k)); K.extend((k, i)); V.extend((d, d * (6 if sens else 1))); A[i, k] = A[k, i] = at
    return np.array(pts), csr_matrix((V, (I, K)), shape=(len(pts),) * 2), A


def voies_osm():
    """Les voies de tram d'OpenStreetMap (osm_ajouts.json), chacune dessinée dans le sens de la circulation : points (n, 2), étiquettes. Le relevé s'arrête un peu après le bord des carrés livrés."""
    for e in json.load(open(J.B + "mobilier/osm_ajouts.json"))["elements"]:
        t = e.get("tags") or {}
        if t.get("railway") == "tram" and e["type"] == "way" and len(e.get("geometry") or []) > 1: yield np.array(J.L93.transform([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])).T, t


class Tram:
    """Le réseau du tram : les voies d'OpenStreetMap, et au-delà de son relevé l'axe des rails de la BD TOPO, raccordés bout à bout. On y va d'un arrêt au suivant en suivant le sens de chaque voie et sans demi-tour.
    Un pas porte (écart à droite du trait au départ, départ sur une voie d'OpenStreetMap ?, position par rapport au sol, écart à l'arrivée, arrivée sur une voie d'OpenStreetMap ?)."""
    PRES, RACCORD = 12, 160                                         # la BD TOPO à moins de 12 m d'une voie d'OpenStreetMap fait double emploi, sauf à moins de 160 m du bout du relevé : les deux voies ne s'y arrêtent pas ensemble
    def __init__(self):
        self.ids, self.pts, self.arcs, self.source = {}, [], {}, []; VO = list(voies_osm()); U = shapely.union_all([shapely.LineString(p) for p, _ in VO]); shapely.prepare(U); B = list(rails()); BG = [shapely.LineString(p[:, :2]) for p, *_ in B]; AB = STRtree(BG)
        def bd(xy):                                                # altitude et position (sol, pont) du rail de la BD TOPO à moins de 8 m
            q = shapely.Point(xy); k = AB.query_nearest(q, max_distance=8, all_matches=False)
            if not len(k): return np.nan, 0
            p, g = B[k[0]][0], BG[k[0]]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]); return float(np.interp(g.project(q), s, p[:, 2])), B[k[0]][2]
        for p, t in VO:
            p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 5)); z = [bd(q)[0] for q in p]; se = "service" in t; pos = 1 if t.get("bridge", "no") != "no" else -1 if t.get("tunnel", "no") != "no" else None
            for a, b, za, zb in zip(p, p[1:], z, z[1:]): at = (0, True, bd((a + b) / 2)[1] if pos is None else pos, 0, True); i, k = self.nd((*a, za), "s" if se else "o"), self.nd((*b, zb), "s" if se else "o"); d = math.dist(a, b); self.arc(i, k, d * (2 if se else 1), at); self.arc(k, i, d * (2 if se else 6), at)
        nb = collections.Counter(self.cle(q) for p, _ in VO for q in p); bouts = [(p[k], p[k] - p[n], k) for p, t in VO if "service" not in t for k, n in ((0, 1), (-1, -2)) if nb[self.cle(p[k])] == 1]; S = []
        for p, n, pos in B: p = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 20), include_z=True); S += [(a, b, n, pos) for a, b in zip(p, p[1:])]
        mi = np.array([(a + b)[:2] / 2 for a, b, *_ in S]); hors = shapely.distance(U, shapely.points(mi)) > self.PRES; K = cKDTree(mi[hors]); bouts = [q for q in bouts if K.query(q[0])[0] < self.RACCORD]; garde = hors | (cKDTree([q[0] for q in bouts]).query(mi)[0] < self.RACCORD); self.raccords = 0
        for (a, b, n, pos), g in zip(S, garde):
            if g: d = math.dist(a[:2], b[:2]) * 1.05; e = 1.55 if n > 1 else 0; at = (e, False, pos, e, False); i, k = self.nd(a, "b"), self.nd(b, "b"); self.arc(i, k, d, at); self.arc(k, i, d, at)
        self.pts, self.source = np.array(self.pts), np.array(self.source); ib = np.flatnonzero(self.source == "b")
        for q, u, k in bouts:                                      # du bout d'une voie d'OpenStreetMap au rail de la BD TOPO, 8 à 40 m plus loin
            v = self.pts[ib][:, :2] - q; av = v @ (u / np.hypot(*u)); ok = (av > 8) & (av < 40) & (np.hypot(*v.T) < 1.05 * av + 1)
            if ok.any(): j = int(ib[np.flatnonzero(ok)[av[ok].argmin()]]); i = self.ids[self.cle(q), "o"]; d = math.dist(q, self.pts[j][:2]); r = 1 if k else 6; e = max(at[0] for (a, _), (_, at) in self.arcs.items() if a == j); self.arc(i, j, d * r, (0, True, 0, e, False)); self.arc(j, i, d * (7 - r), (e, False, 0, 0, True)); self.raccords += 1
        self.L = list(self.arcs); I = np.array(self.L); self.co = np.array([self.arcs[k][0] for k in self.L]); self.n = len(I); u = self.pts[I[:, 1], :2] - self.pts[I[:, 0], :2]; u /= np.hypot(*u.T)[:, None]; self.part = collections.defaultdict(list); self.arrive = collections.defaultdict(list)
        for e, (i, k) in enumerate(self.L): self.part[i].append(e); self.arrive[k].append(e)
        F, V, P = [], [], []                                       # d'un pas au suivant : jamais demi-tour ; plus de 40° d'un coup, un tram ne le fait pas (croisement de voies, aiguille prise à l'envers)
        for e, (i, k) in enumerate(self.L):
            for g in self.part[k]:
                if self.L[g][1] != i: F.append(e); V.append(g); P.append(self.co[g] + (0 if u[e] @ u[g] > .766 else 1500))
        self.g = (F, V, P)
    cle = staticmethod(lambda p: (round(p[0], 1), round(p[1], 1)))
    def nd(self, p, s):                                            # les rails des deux relevés ne se touchent que par les raccords
        k = (self.cle(p), "b" if s == "b" else "o")
        if k not in self.ids: self.ids[k] = len(self.pts); self.pts.append(p); self.source.append(s)
        elif s == "o": self.source[self.ids[k]] = "o"
        return self.ids[k]
    def arc(self, i, k, c, at):
        if i != k and ((i, k) not in self.arcs or c < self.arcs[i, k][0]): self.arcs[i, k] = (max(c, .01), at)
    def emprises(self):                                            # là où personne n'attend : 1,4 m de part et d'autre de chaque voie
        return [shapely.LineString([self.pts[i][:2], self.pts[k][:2]]).buffer(2.9 if at[0] else 1.4) for (i, k), (_, at) in self.arcs.items() if i < k or (k, i) not in self.arcs]
    def chemins(self, paires, XY):
        """{(arrêt, suivant) : (points (n, 3), un attribut par pas)}. Un arrêt est posé sur une seule voie : celle, à moins de 12 m, qui donne les chemins les plus courts dans le bon sens à toutes les paires où il figure."""
        arrets = sorted({s for p in paires for s in p}); O_, B_ = (np.flatnonzero(self.source == s) for s in "ob"); KO, KB = cKDTree(self.pts[O_][:, :2]), cKDTree(self.pts[B_][:, :2]); vois = collections.defaultdict(set); C = {}
        for i, k in self.arcs: vois[i].add(k)
        for s in arrets:
            l = [int(O_[i]) for i in KO.query_ball_point(XY[s], 12)]; e = {i: math.dist(self.pts[i][:2], XY[s]) for i in l}; c = [i for i in l if all(e[i] <= e.get(k, 99) for k in vois[i])]; d, i = KB.query(XY[s])      # le point de chaque voie le plus proche de l'arrêt
            if d < (12 if c else 60): c.append(int(B_[i])); e[c[-1]] = d
            C[s] = [(i, 5 * e[i]) for i in dict.fromkeys(c)]
        src = sorted({i for s in arrets for i, _ in C[s]}); rang = {i: self.n + k for k, i in enumerate(src)}; F, V, P = (list(q) for q in self.g)
        for i in src: F += [rang[i]] * len(self.part[i]); V += self.part[i]; P += list(self.co[self.part[i]])
        M = csr_matrix((P, (F, V)), shape=(self.n + len(src),) * 2); D, pre = dijkstra(M, indices=[rang[i] for i in src], return_predecessors=True, limit=60000); lig = {i: k for k, i in enumerate(src)}
        fin = {i: np.array(self.arrive[i]) for i in src}; cout = lambda i, k: 1e6 if i == k or not len(fin[k]) else min(float(D[lig[i], fin[k]].min()), 1e6); choix = {s: min(C[s], key=lambda q: q[1])[0] for s in arrets if C[s]}; de = collections.defaultdict(list)
        for a, b in paires: de[a].append((a, b)); de[b].append((a, b))
        for _ in range(20):
            avant = dict(choix)
            for s in choix: choix[s] = min(C[s], key=lambda q: q[1] + sum(cout(q[0] if a == s else choix[a], q[0] if b == s else choix[b]) for a, b in de[s] if a in choix and b in choix))[0]
            if choix == avant: break
        self.choix = choix; self.autre = [s for s in choix if choix[s] != min(C[s], key=lambda q: q[1])[0]]; R = {}; self.vire = []
        for a, b in sorted(paires):
            if a not in choix or b not in choix or cout(choix[a], choix[b]) >= 1e6: continue
            l = lig[choix[a]]; e = int(fin[choix[b]][D[l, fin[choix[b]]].argmin()]); if_ = D[l, e]; ch = []
            while e < self.n: ch.append(e); e = pre[l, e]
            ch = ch[::-1]; n = [self.L[ch[0]][0]] + [self.L[e][1] for e in ch]; R[a, b] = (self.pts[n], [self.arcs[self.L[e]][1] for e in ch]); s = float(if_ - self.co[ch].sum())
            if s > 1: self.vire.append((a, b, round(s / 1500)))
        return R


def trace(TB, m, p, A):                                             # le tracé d'un arrêt au suivant, avec son altitude ; chaque pas de A : pour un bus, (largeur, sens unique, pont, genre de rue) ; pour un tram, voir la classe Tram
    zz = []; PP = []; W = []; V = []
    for j, q in enumerate(A):
        pp, zp, _ = TB.pose(p[j:j + 2], q[2]); dr = q[0] if m == "t" else 0 if q[1] and (q[0] < 6.4 or q[3] == 1) else q[0] / 2 - 1.9 if q[1] else max(1.25, q[0] / 4); PP += list(pp[:-1]); zz += list(zp[:-1]); W += [dr] * (len(pp) - 1); V += [m == "t" and q[1]] * (len(pp) - 1)
    PP.append(pp[-1]); zz.append(zp[-1]); W.append(q[3] if m == "t" else W[-1]); V.append(m == "t" and q[4]); PP, zz, W, V = np.array(PP), np.array(zz), np.array(W, float), np.array(V); zz = TB.prolonge(PP, zz); s_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PP, axis=0).T))]); W = np.array([0 if v else np.mean(W[(s_ > x - 9) & (s_ < x + 9) & ~V]) for x, v in zip(s_, V)])      # le trait d'OpenStreetMap est la voie elle-même : pas de décalage
    PP = decale_dur(PP, W); PP = TB.dedans(PP, zz) if m == "b" else PP; zz = TB.raccorde(PP, TB.dessous(PP, TB.aplanit(PP, zz))) if m == "b" else zz; garde_ = simplifie(PP, zz, .08 if m == "t" else .12); return PP[garde_], zz[garde_]


PDS = {1: 3, 2: 1.3, 3: 1.1, 4: 1, 5: 1, 6: 1.6}      # ce que coûte un mètre de rue à un bus, selon son importance


def reseau_bus(XY):
    """Les rues pour les bus : sommets, coûts, attributs, et le sommet le plus proche de chaque arrêt de XY. Un arrêt n'est jamais sur une voie rapide en l'air (Koenig, sous le pont de Cheviré, y était accroché) : on prend la rue suivante."""
    pts, GG, at = graphe([(r["p"], r["sens"], PDS[r["imp"]] * (1.15 if r["cl"] == 4 else 1), (r["w"], r["sens"], r["pos"], r["cl"])) for r in rues(14000) if r["cl"] < 5]); bas = np.zeros(len(pts), bool)
    for (i, _), a in at.items(): bas[i] |= a[3] != 3 or a[2] <= 0
    ou = np.flatnonzero(bas); KD = cKDTree(pts[ou, :2]); return pts, GG, at, {s: (d, int(ou[i])) for s, (d, i) in ((s, KD.query(p)) for s, p in XY.items())}


def horaires():
    z = zipfile.ZipFile(J.B + "gtfs.zip"); version = max(i.date_time for i in z.infolist())[:3]; lit = lambda n, **k: pd.read_csv(z.open(n + ".txt"), dtype=str, keep_default_na=False, **k); jour = lambda s: datetime.datetime.strptime(s, "%Y%m%d").date()
    st, ro, tr, cal, exc = lit("stops"), lit("routes"), lit("trips", usecols=["route_id", "service_id", "trip_id", "trip_headsign"]), lit("calendar"), lit("calendar_dates"); MODE = lambda r: {"0": "t", "4": "n"}.get(rt[r], "b")      # tram, navette fluviale ou bus
    actifs = collections.defaultdict(set)
    for r in cal.itertuples():
        d, f = jour(r.start_date), jour(r.end_date)
        while d <= f:
            if r[2 + d.weekday()] == "1": actifs[r.service_id].add(d)
            d += datetime.timedelta(1)
    for r in exc.itertuples(): (actifs[r.service_id].add if r.exception_type == "1" else actifs[r.service_id].discard)(jour(r.date))
    D0 = min(min(s) for s in actifs.values() if s); D1 = max(max(s) for s in actifs.values() if s); nj = (D1 - D0).days + 1; dates = {s: frozenset((d - D0).days for d in a) for s, a in actifs.items()}
    X, Y = J.L93.transform(st.stop_lon.astype(float).values, st.stop_lat.astype(float).values); XY = dict(zip(st.stop_id, zip(X, Y))); nom = dict(zip(st.stop_id, st.stop_name)); dans = {s for s, (x, y) in XY.items() if METRO[0] <= x <= METRO[2] and METRO[1] <= y <= METRO[3]}
    TRI = tr.set_index("trip_id"); ligne, serv, dest = TRI.route_id.to_dict(), TRI.service_id.to_dict(), TRI.trip_headsign.to_dict(); rt = dict(zip(ro.route_id, ro.route_type)); mn = lambda c: c.str[:-6].astype(int) * 60 + c.str[-5:-3].astype(int); q = []; sec = 0
    for c in lit("stop_times", usecols=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], chunksize=1000000): c = c[c.trip_id.isin(ligne)]; sec += int((c.departure_time.str[-2:] != "00").sum()); q.append(pd.DataFrame({"t": c.trip_id, "s": c.stop_id, "o": c.stop_sequence.astype(int), "a": mn(c.arrival_time), "d": mn(c.departure_time)}))
    t = pd.concat(q).sort_values(["t", "o"], kind="stable"); print("  passages lus :", len(t), "· horaires qui ne tombent pas sur la minute :", sec, "· période :", D0, "→", D1, flush=True)
    V = collections.defaultdict(set); mini = 0                     # (ligne, destination, arrêts, écarts de minutes, départ) → jours
    for k, g in t.groupby("t", sort=False):
        s, a, d = g.s.values, g.a.values, g.d.values; i = [j for j, x in enumerate(s) if x in dans]
        if not i: continue
        i0, i1 = max(i[0] - 1, 0), min(i[-1] + 2, len(s))
        if i1 - i0 < 2: continue
        l = [(x, u, v) for j, (x, u, v) in enumerate(zip(s[i0:i1], a[i0:i1], d[i0:i1])) if not j or x != s[i0 + j - 1]]; mini += 1
        if len(l) > 1: V[ligne[k], dest[k], tuple(x[0] for x in l), tuple(x[1] - l[0][2] for x in l[1:]), tuple(max(x[2] - x[1], 0) for x in l[1:]), l[0][2], i0 == 0, i1 == len(s)] |= dates.get(serv[k], frozenset())
    V = {k: frozenset(v) for k, v in V.items() if v}; print("  voyages dans l'emprise :", mini, "→ distincts :", len(V), flush=True)
    # les tracés d'un arrêt au suivant : rails pour les trams, rues pour les bus et décalage vers la voie de droite
    paires = collections.defaultdict(set)
    for k in V: paires[MODE(k[0])] |= set(zip(k[2], k[2][1:]))
    TB = Tabliers(); Q, droits = {}, []
    def droit(m, a, b): droits.append((nom[a], nom[b], round(math.dist(XY[a], XY[b])))); Q[m, a, b] = (np.array([XY[a], XY[b]]), np.zeros(2, int))
    trop = lambda p, vol: np.hypot(*np.diff(p[:, :2], axis=0).T).sum() > (2.5 if vol < 500 else 10) * vol + 300      # deux arrêts proches peuvent être séparés par la Loire
    TR = Tram(); R = TR.chemins(paires["t"], XY)
    for a, b in sorted(paires["t"]):
        if (a, b) in R and not trop(R[a, b][0], math.dist(XY[a], XY[b])): Q["t", a, b] = trace(TB, "t", *R[a, b])
        else: droit("t", a, b)
    print("  tram : raccords entre les deux relevés de voies", TR.raccords, "· arrêts posés sur une autre voie que la plus proche, pour rouler dans le bon sens :", sorted({nom[s] for s in TR.autre}), "· virages impossibles :", [(nom[a], nom[b], k) for a, b, k in TR.vire])
    quais = {}
    for (a, b), (p, qa, qb) in navettes(paires["n"], {s: (nom[s], next(rl for rl in V if s in rl[2])[0].split(":")[-1]) for q in paires["n"] for s in q}, TB).items(): Q["n", a, b] = (p, np.zeros(len(p), int)); quais[a], quais[b] = qa, qb
    XY.update(quais)                                               # l'arrêt d'un bateau est son ponton
    pts, GG, at, ua = reseau_bus({s: XY[s] for p in paires["b"] for s in p}); dep = collections.defaultdict(list)
    for a, b in sorted(paires["b"]): dep[ua[a][1]].append((a, b))
    src = list(dep)
    for o in range(0, len(src), 100):
        lot = src[o:o + 100]; d, pre = dijkstra(GG, indices=lot, return_predecessors=True, limit=60000)
        for l, s in enumerate(lot):
            for a, b in dep[s]:
                e = ua[b][1]; ch = []
                if np.isfinite(d[l, e]) and ua[a][0] < 60 and ua[b][0] < 60 and e != s:
                    k = e
                    while k != s and k >= 0: ch.append(k); k = pre[l, k]
                    ch.append(s); ch = ch[::-1]
                if ch and not trop(pts[ch], math.dist(XY[a], XY[b])): Q["b", a, b] = trace(TB, "b", pts[ch], [at[i, j] for i, j in zip(ch, ch[1:])])
                else: droit("b", a, b)
    print("  paires d'arrêts : tram", len(paires["t"]), "· bus", len(paires["b"]), "· en ligne droite, faute de chemin :", len(droits), droits[:8], flush=True)
    print("  points de bus ramenés sur le tablier :", getattr(TB, "pousses", 0), "· points gardés sur le pont où le sol tombe d'un coup :", getattr(TB, "suivis", 0), "· points de bus passés du pont au sol ou du sol au pont pour effacer une marche :", getattr(TB, "aplanis", 0), "· points de bus tenus au niveau de la rue sous un pont :", getattr(TB, "buttes", 0), flush=True)
    # tables
    LI = sorted({k[0] for k in V}, key=lambda r: int(dict(zip(ro.route_id, ro.route_sort_order))[r])); rl_ = ro.set_index("route_id"); li = {r: i for i, r in enumerate(LI)}; DE = sorted({k[1] for k in V}); de = {s: i for i, s in enumerate(DE)}; cp = sorted(Q); cp = [cp[i] for i in ordre([Q[k][0] for k in cp])]; ip = {k: i for i, k in enumerate(cp)}
    AR = sorted({s for k in V for s in k[2]}); ar = {s: i for i, s in enumerate(AR)}; NM = sorted({nom[s] for s in AR}); inm = {s: i for i, s in enumerate(NM)}; pat = sorted({(li[k[0]], de[k[1]], k[2], k[6], k[7]) for k in V}); ipat = {k: i for i, k in enumerate(pat)}; prof = sorted({(ipat[li[k[0]], de[k[1]], k[2], k[6], k[7]], k[3], k[4]) for k in V}); ipr = {k: i for i, k in enumerate(prof)}; GRP = sorted({tuple(sorted(v)) for v in V.values()}); ig = {k: i for i, k in enumerate(GRP)}
    voy = sorted((ipr[ipat[li[k[0]], de[k[1]], k[2], k[6], k[7]], k[3], k[4]], k[5], ig[tuple(sorted(v))]) for k, v in V.items()); voy = np.array(voy); bits = np.zeros((len(GRP), nj), "u1")
    for i, g in enumerate(GRP): bits[i, list(g)] = 1
    tot = np.bincount(voy[:, 2], minlength=len(GRP)) @ bits.astype(int); types = []
    for w in range(7): js = [j for j in range(nj) if (D0 + datetime.timedelta(j)).weekday() == w]; mode = collections.Counter(int(tot[j]) // 40 for j in js).most_common(1)[0][0]; types.append(next(j for j in js[::-1] if tot[j] // 40 == mode))
    print("  voyages par jour : de %d à %d" % (tot.min(), tot.max()), "· jour type de chaque jour de la semaine :", [str(D0 + datetime.timedelta(j)) for j in types]); xa = np.round((np.array([XY[s] for s in AR]) - O) * 10).astype(int); PA = [ip[MODE(LI[k[0]]), a, b] for k in pat for a, b in zip(k[2], k[2][1:])]
    pla = places(AR, XY, pat, Q, LI, rt, TB, TR); num = [int(s.split(":")[-1]) for s in AR]; assert len(set(num)) == len(num)
    print("  lignes : %d · arrêts : %d · destinations : %d · profils : %d · groupes de jours : %d · paires : %d" % (len(LI), len(AR), len(DE), len(prof), len(GRP), len(cp))); assert max(len(prof), len(GRP), len(cp), len(AR)) < 65536
    ecrit("horaires.bin", {"licence": "Horaires Naolib (Semitan, Nantes Métropole), GTFS, ODbL 1.0. Voies et quais de tram : © les contributeurs d'OpenStreetMap, ODbL 1.0 ; voies au-delà et rues : BD TOPO (IGN), Licence Ouverte 2.0.", "debut": str(D0), "jours": nj, "version": "%04d-%02d-%02d" % version, "types": types, "lignes": [[rl_.route_short_name[r], rl_.route_long_name[r], "#" + (rl_.route_color[r] or "888888"), int(rt[r]), r.split(":")[-1]] for r in LI], "dest": DE, "noms": NM, "bateaux": {k: v[:2] for k, v in BATEAUX.items()}, "erdre": 4.49, "paires": len(cp), "parcours": len(pat), "groupes": len(GRP)}, [
        *ecarts([Q[k][0] for k in cp]), ("z", np.concatenate([Q[k][1] for k in cp]), "<i2"), ("ax", xa[:, 0], "<i4"), ("ay", xa[:, 1], "<i4"), ("an", num, "<u2"), ("anom", [inm[nom[s]] for s in AR], "<u2"),
        ("pl", [k[0] for k in pat], "<u2"), ("pd", [k[1] for k in pat], "<u2"), ("pn", [len(k[2]) for k in pat], "u1"), ("pb", [k[3] | 2 * k[4] for k in pat], "u1"), ("pa", [ar[s] for k in pat for s in k[2]], "<u2"), ("pp", PA, "<u2"),
        ("fp", [k[0] for k in prof], "<u2"), ("fa", np.concatenate([np.diff((0,) + k[1]) for k in prof]), "u1"), ("fd", np.concatenate([k[2] for k in prof]), "u1"),
        ("vf", np.diff(voy[:, 0], prepend=0), "<u2"), ("vt", voy[:, 1], "<u2"), ("vg", voy[:, 2], "<u2"), ("g", np.packbits(bits, axis=1, bitorder="little").ravel(), "u1"), ("sx", pla[:, 0], "<i4"), ("sy", pla[:, 1], "<i4"), ("sa", pla[:, 2], "<u2")])


# Les pontons vus par le LiDAR (couches/objets.json) : (ligne, arrêt) → centre du bateau à quai et cap, dans le repère de la maquette ; le cap se lit dans les deux sens. Port-Boyer n'a pas de ponton relevé : la place vient du tracé d'OpenStreetMap.
BATEAUX = {"N1": (19.3, 5.5, 24), "N2": (12.3, 5.2, 18), "N3": (8., 2.6, 9)}      # longueur, largeur, rayon de virage. N1 et N2 : les bateaux que le LiDAR a vus aux escales, largeur de la N1 publiée (Semitan) ; N3 : supposé
ACCOSTE = {("N1", "Gare Maritime"): (-483.3, 35., -.72), ("N1", "Trentemoult Sablières"): (-1689.3, -1210.5, .294), ("N2", "Trentemoult Sablières"): (-1712., -1217.4, .294), ("N2", "Bas-Chantenay"): (-1738., -1011.7, .413), ("N2", "Hangar à Bananes"): (-500.3, -690.6, -.056),
           ("N3", "Petit Port - Facultés"): (1707.3, 4083.1, -.695), ("N3", "Port Boyer"): (1799.4, 3960., .876)}
PONTONS = {("N1", "Gare Maritime"): (-478.5, 40.4), ("N1", "Trentemoult Sablières"): (-1687.2, -1217.4), ("N2", "Trentemoult Sablières"): (-1709.9, -1224.2), ("N2", "Bas-Chantenay"): (-1739.9, -1007.4), ("N2", "Hangar à Bananes"): (-499.9, -684.), ("N3", "Petit Port - Facultés"): (1704.6, 4081.6), ("N3", "Port Boyer"): (1801., 3957.7)}      # où attendre


def dubins(a, b, r, pas=1.5):
    """Les chemins d'une pose (x, y, cap) à une autre sans virer plus court que r : arc, ligne droite, arc, en virant d'un bord ou de l'autre ; [(points, longueur)…], du plus court au plus long."""
    tour = lambda v: v % (2 * math.pi); T = []
    for g in (1, -1):
        for d in (1, -1):
            A, B = [np.array((p[0] - s * r * math.sin(p[2]), p[1] + s * r * math.cos(p[2]))) for p, s in ((a, g), (b, d))]; v = B - A; l = math.hypot(*v)
            if g != d and l < 2 * r: continue
            c = math.atan2(v[1], v[0]) + (0 if g == d else g * math.asin(2 * r / l)); t = l if g == d else math.sqrt(l * l - 4 * r * r); u, w = tour(g * (c - a[2])), tour(d * (b[2] - c)); u, w = [0 if q > 2 * math.pi - 1e-3 else q for q in (u, w)]; L = r * (u + w) + t
            arc = lambda C, s, h0, x: [(C[0] + s * r * math.sin(h0 + s * q), C[1] - s * r * math.cos(h0 + s * q)) for q in np.linspace(0, x, max(2, int(x * r / pas) + 2))]; p = np.array(arc(A, g, a[2], u) + arc(B, d, c, w) + [b[:2]]); T.append((p[np.concatenate([[True], np.hypot(*np.diff(p, axis=0).T) > .05])], L))
    return sorted(T, key=lambda x: x[1])


def navettes(P, qui, TB):
    """Le trajet de chaque Navibus d'une escale à l'autre : la ligne d'OpenStreetMap au large, de vrais virages près des pontons ; l'avant d'un bateau à quai regarde toujours du même côté, celui qui raccourcit le plus l'ensemble des trajets. Sauf à la Gare Maritime, trop près de la berge pour une boucle : la page y fait pivoter le bateau à quai."""
    W = [np.array(J.L93.transform([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])).T - O for e in json.load(open(J.B + "sncf/osm_rail.json"))["elements"] if (e.get("tags") or {}).get("route") == "ferry" and "Navibus" in e["tags"].get("name", "")]; R, S = {}, {}; sec = lambda p, l: shapely.LineString(p + O).buffer(l / 2).difference(TB.eau).area
    def chemin(a, b, r, ha, hb, la):
        A, B = (*a[:2], a[2] + ha * math.pi), (*b[:2], b[2] + hb * math.pi); w = min(W, key=lambda w: min(np.hypot(*(w - a[:2]).T)) + min(np.hypot(*(w - b[:2]).T))); i, j = [int(np.argmin(np.hypot(*(w - q[:2]).T))) for q in (a, b)]; m = w[min(i, j):max(i, j) + 1][::1 if i < j else -1]; g = [q for q in m if min(math.dist(q, a[:2]), math.dist(q, b[:2])) > 4.5 * r]; D = [A]
        if len(g) > 1:
            g = shapely.LineString(g); n = max(2, int(g.length / 90)); s = np.linspace(0, g.length, n + 1); q = shapely.get_coordinates(g.interpolate(s)); q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4; h = np.gradient(q, axis=0); D += [(*x, math.atan2(y[1], y[0])) for x, y in zip(q, h)]
        D.append(B); l = [min(dubins(p, q, r), key=lambda x: x[1] + 20 * sec(x[0], la)) for p, q in zip(D, D[1:])]; return np.concatenate([l[0][0]] + [x[0][1:] for x in l[1:]]), sum(x[1] for x in l)
    for li in sorted({v[1] for v in qui.values()}):
        pr = sorted(p for p in P if qui[p[0]][1] == li); no = sorted({(qui[s][0], i if qui[s][0] == "Gare Maritime" else 0) for p in pr for i, s in enumerate(p)}); r = BATEAUX[li][2]; mieux = None
        for k in range(2 ** len(no)):
            h = {n: k >> i & 1 for i, n in enumerate(no)}; cap = lambda p, i: h.get((qui[p[i]][0], i), h.get((qui[p[i]][0], 0), 0)); C = {p: chemin(ACCOSTE[li, qui[p[0]][0]], ACCOSTE[li, qui[p[1]][0]], r, cap(p, 0), cap(p, 1), BATEAUX[li][1]) for p in pr}; se = sum(sec(c[0], BATEAUX[li][1]) for c in C.values()); L = sum(c[1] for c in C.values()) + 20 * se
            if mieux is None or L < mieux[0]: mieux = (L, C, se)
        for p, (c, l) in mieux[1].items():
            g = [0]
            for i in range(1, len(c) - 1):
                if math.dist(c[i], c[g[-1]]) > 1.2 and math.dist(c[i], c[-1]) > 1.2: g.append(i)
            c = c[[*g, len(c) - 1]]; R[p] = (c + O, np.array(PONTONS[li, qui[p[0]][0]]) + O, np.array(PONTONS[li, qui[p[1]][0]]) + O); S[li, qui[p[0]][0], qui[p[1]][0]] = round(l)
        print("  Navibus", li, ":", {k[1:]: v for k, v in S.items() if k[0] == li}, "m · surface de passage hors de l'eau (deux sens) : %.0f m²" % mieux[2])
    return R


def decale_dur(p, d):                                              # comme decale(), mais garde un point par point
    p = np.asarray(p, float); s = np.diff(p, axis=0); l = np.maximum(np.hypot(*s.T), 1e-6); s = s / l[:, None]; n = np.stack([s[:, 1], -s[:, 0]], 1); a, b = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]]); m = a + b; k = np.maximum((m * m).sum(1) / 2, .5); return p + m / k[:, None] * d[:, None]


def simplifie(p, z, tol):                                          # numéros des points gardés : la forme, et tous les points portés par un pont
    g = np.zeros(len(p), bool); g[[0, -1]] = True; g |= z > 0; g[1:] |= (z[1:] == 0) & (z[:-1] > 0); g[:-1] |= (z[:-1] == 0) & (z[1:] > 0); pile = [(a, b) for a, b in zip(np.flatnonzero(g), np.flatnonzero(g)[1:])]
    while pile:
        a, b = pile.pop()
        if b - a < 2: continue
        u = p[b] - p[a]; l = max(np.hypot(*u), 1e-6); q = p[a + 1:b] - p[a]; e = np.abs(q[:, 0] * u[1] - q[:, 1] * u[0]) / l if l > .01 else np.hypot(*q.T); k = int(e.argmax())
        if e[k] > tol: k += a + 1; g[k] = True; pile += [(a, k), (k, b)]
    return np.flatnonzero(g)


def places(AR, XY, pat, Q, LI, rt, TB, TR):
    """Où attendre à chaque arrêt : sur le quai, à droite du véhicule (du côté gauche au quai central d'un tram), hors des murs, des chaussées, des voies et de l'eau. Un arrêt resté sans place passe par secours()."""
    pat = [k for k in pat if rt[LI[k[0]]] != "4"]; G = batiments(); AB = STRtree(shapely.buffer(G, .5)); R = [r for r in rues() if r["v"] > 0]; AC = STRtree([shapely.LineString(r["p"][:, :2]).buffer(r["w"] / 2 + .1, cap_style="flat") for r in R]); rl = STRtree(TR.emprises()); vus = {}; ou = {}; rng = np.random.default_rng(7)
    for k in pat:
        m = "t" if rt[LI[k[0]]] == "0" else "b"
        for i, s in enumerate(k[2]):
            if s in vus or not BOITE.contains(shapely.Point(XY[s])): continue
            p = Q[m, s, k[2][i + 1]][0] if i + 1 < len(k[2]) else Q[m, k[2][i - 1], s][0][::-1]; L = shapely.LineString(p); u = shapely.get_coordinates(L.interpolate(min(8, L.length)))[0] - p[0]; u = u / max(np.hypot(*u), 1e-6) * (1 if i + 1 < len(k[2]) else -1); d = np.array([u[1], -u[0]]); cote = float((np.array(XY[s]) - p[0]) @ d); al = [*zip(rng.uniform(-14 if m == "t" else -7, 10 if m == "t" else 3, 14), rng.uniform(-.2, 1.5, 14))]
            ou[s] = (m, p[0], u, d, cote)
            for g in ((1,) if m == "b" else (-1, 1) if cote < -1 else (1, -1)):      # l'arrêt est à gauche de la voie : quai central. L'autre côté ne sert que si celui-ci n'a aucune place
                lat = float(np.clip(cote * g, 2.4, 9)); c = [p[0] + u * a + d * g * (lat + e) for a, e in al]; P = shapely.points(np.array(c)); mal = np.zeros(14, bool)
                for A in (AB, AC, rl): mal[A.query(P, predicate="intersects")[0]] = True
                mal |= shapely.contains(TB.eau, P); vus[s] = [c[j] for j in np.flatnonzero(~mal)[:9]]
                if vus[s]: break
    secours({s: ou[s] for s in sorted(vus) if not vus[s]}, vus, XY, Q, TB, (AB, AC, rl))
    ar = {s: i for i, s in enumerate(AR)}; l = [(*np.round((q - O) * 10).astype(int), ar[s]) for s in sorted(vus, key=ar.get) for q in vus[s]]; print("  places d'attente :", len(l), "· arrêts de l'emprise sans aucune :", sum(not v for v in vus.values()), "sur", len(vus)); return np.array(l)


def secours(L, vus, XY, Q, TB, genes):
    """Les arrêts restés sans place. Si OpenStreetMap trace un quai à moins de 10 m (Pirmil : la carte prend l'auvent de la station pour un bâtiment et la maquette le dessine plein), on attend sur ce quai, à découvert, à moins de 35 m.
    Sinon au plus près de l'arrêt, entre la chaussée et les murs, là où le LiDAR voit le sol monter d'une bordure (pour un tram : au-dessus du rail) ; hors du relevé du LiDAR, rien ne le vérifie. Jamais à moins de 1,7 m du passage d'un bus, de 1,5 m de celui d'un tram, ni dans une haie ou un muret. Rien de libre à moins de 9 m : personne.
    Un quai qu'OpenStreetMap dit couvert, là où le LiDAR ne voit rien de debout (Haluchère) : la maquette n'y dessine pas l'auvent, l'emprise de la carte n'est donc pas un mur et on attend sur le quai."""
    V = {m: STRtree([shapely.LineString(q[0]) for k, q in Q.items() if k[0] == m]) for m in "bt"}; mns = rasterio.open(ILE + "MNS_nantes.tif"); rng = np.random.default_rng(8); pris = []; sans = []
    QU = [e for e in json.load(open(J.B + "mobilier/osm_vie.json"))["elements"] if (e.get("tags") or {}).get("railway") == "platform" and len(e.get("geometry") or []) > 1]
    quais = STRtree([shapely.LineString(np.array(J.L93.transform([q["lon"] for q in e["geometry"]], [q["lat"] for q in e["geometry"]])).T) for e in QU])
    def libre(c, couvert=False):
        P = shapely.points(c); ok = ~shapely.contains(TB.eau, P); vide = np.array([v[0] for v in mns.sample(c)], float) - TB.sol(c) < .35
        for A in genes: m = np.zeros(len(P), bool); m[A.query(P, predicate="intersects")[0]] = True; ok &= ~(m & ~vide if couvert and A is genes[0] else m)
        for m, d in (("b", 1.7), ("t", 1.5)): ok[V[m].query(P, predicate="dwithin", distance=d)[0]] = False
        h = np.array([v[0] for v in mns.sample(c)], float) - TB.sol(c); return ok & ~((h > .35) & (h < 2.3))
    def garde(c, note, n=9):                                       # les mieux notées, à 75 cm au moins les unes des autres
        l = []
        for i in np.argsort(note, kind="stable"):
            if len(l) < n and np.isfinite(note[i]) and all(math.dist(c[i], q) > .75 for q in pris + l): l.append(c[i])
        pris.extend(l); return l
    for s, (m, p, u, d, cote) in L.items():
        a = np.array(XY[s]); k = quais.query_nearest(shapely.Point(a), max_distance=10, all_matches=False)
        if len(k):
            q = quais.geometries[k[0]]; b = np.concatenate([shapely.get_coordinates(q.interpolate(x)) for x in np.arange(0, q.length, .8)]); v = b[-1] - b[0]; v = np.array([-v[1], v[0]]) / np.hypot(*v); c = np.concatenate([b + v * e for e in (-1, -.75, -.5, -.25, 0, .25, .5, .75, 1)]) + rng.uniform(-.1, .1, (9 * len(b), 2)); r = np.hypot(*(c - a).T); vus[s] = garde(c, np.where(libre(c) & (r < 35), r, np.inf))
            if not vus[s] and QU[k[0]]["tags"].get("covered") == "yes": vus[s] = garde(c, np.where(libre(c, True) & (r < 35), r, np.inf))
        elif abs(cote) < 9:                                        # du côté des portes, ou du côté de l'arrêt s'il est franchement à gauche du trajet dessiné
            g = -1 if m == "b" and cote < -.5 else 1; x, e = (q.ravel() for q in np.meshgrid(np.arange(-14, 14.1, .8), np.arange(1.5, 12.1, .25))); x, e = x + rng.uniform(-.3, .3, len(x)) + (a - p) @ u, e + rng.uniform(-.1, .1, len(e)); c = p + u * x[:, None] + d * g * e[:, None]; r = np.hypot(*(c - a).T); zs = np.stack([TB.sol(c - d * g * (e * t)[:, None]) for t in ((0, 1) if m == "t" else np.linspace(0, 1, 13))] + ([TB.sol(c - d * g * (e + y)[:, None]) for y in (1, 2, 3)] if m == "b" else [])); h = zs[0] - (zs[1] if m == "t" else zs.min(0)); vus[s] = garde(c, np.where(libre(c) & (r < 9) & ~((h < .045) | (h > .6)), r, np.inf))
        if not vus[s]: sans.append(s)
    print("  arrêts sans place au premier essai :", len(L), "· servis au second :", {str(s).split(":")[-1]: len(vus[s]) for s in L if vus[s]}, "· toujours sans :", [str(s).split(":")[-1] for s in sans])


# ------------------------------------------------------------------ compteurs et quais oubliés, sans refaire le réseau ni les horaires
def lignes_de(C):
    """Les tracés d'un fichier déjà écrit : liste de points (n, 2) en Lambert 93."""
    n = C["n"].astype(int); k = np.cumsum(n) - n; q = np.stack([C["x"], C["y"]], 1).astype(int); q[k] = np.cumsum(np.stack([C["x0"], C["y0"]], 1).astype(int), axis=0); P = np.cumsum(q, axis=0); P -= np.repeat(P[k] - q[k], n, axis=0); P = P / 10. + O; return [P[a:a + m] for a, m in zip(k, n)]


def remplace(nom, h, C, neuf):
    """Réécrit un fichier en ne changeant que les colonnes de « neuf », et le vérifie."""
    ecrit(nom, {c: a for c, a in h.items() if c != "cols"}, [(c, neuf.get(c, C[c]), t) for c, t, _ in h["cols"]]); h2, C2 = relit(nom); assert all(C2[c].tobytes() == C[c].tobytes() for c in C if c not in neuf) and {**h2, "cols": 0} == {**h, "cols": 0}, nom


def compteurs():
    """reseau.bin : ajoute les stations de la DIR que « reseau » n'avait pas su poser, sans toucher aux autres. Seules la liste des stations et la colonne « dir » changent ; le nombre et l'ordre des rues ne bougent pas : la simulation des bouchons s'y réfère. Relancer ne change plus rien."""
    h, C = relit("reseau.bin"); R = [{"p": p, "imp": int(i), "cl": int(g) & 7, "sens": bool(g & 8), "br": bool(g & 16), "a": int(a), "b": int(b)} for p, i, g, a, b in zip(lignes_de(C), C["imp"], C["genre"], C["a"], C["b"])]
    _, st, STA, _ = comptes(R); la = [s[0] for s in h["stations"]]; ids = [s["id"] for s in STA]; assert set(la) <= set(ids); L = h["stations"] + [[s["id"], s["lieu"], int(s["e"])] for s in STA if s["id"] not in la]; rang = {s[0]: i + 1 for i, s in enumerate(L)}; d = np.array([0] + [rang[i] for i in ids])[st]
    autre = (d != C["dir"]) & (d <= len(la)); assert not autre.any(), autre.sum()      # les stations déjà posées décrivent les mêmes rues qu'avant
    if len(L) > len(la): h["stations"] = L; remplace("reseau.bin", h, C, {"dir": d})
    print("  stations ajoutées :", L[len(la):], "· rues décrites en plus :", int((d != C["dir"]).sum()))


def attente():
    """horaires.bin : repasse par secours() les arrêts de l'emprise restés sans place d'attente. Seules les places (« sx », « sy », « sa ») changent, et celles des autres arrêts sont recopiées. Relancer ne change plus rien."""
    h, C = relit("horaires.bin"); T_ = lignes_de(C); XY = np.stack([C["ax"], C["ay"]], 1) / 10. + O; deja = set(C["sa"].tolist()); ou, Q = {}, {}; i = j = 0; TB = Tabliers(); TR = Tram()
    for l, m in zip(C["pl"].tolist(), C["pn"].tolist()):
        A, P = C["pa"][i:i + m].tolist(), C["pp"][j:j + m - 1].tolist(); i += m; j += m - 1
        if h["lignes"][l][3] == 4: continue
        g = "t" if h["lignes"][l][3] == 0 else "b"; Q.update({(g, k): (T_[k],) for k in P if len(T_[k]) > 1})
        for r, s in enumerate(A):
            if s in deja or s in ou or not BOITE.contains(shapely.Point(XY[s])): continue
            p = T_[P[r]] if r < m - 1 else T_[P[r - 1]][::-1]; L = shapely.LineString(p); u = shapely.get_coordinates(L.interpolate(min(8, L.length)))[0] - p[0]; u = u / max(np.hypot(*u), 1e-6) * (1 if r < m - 1 else -1); d = np.array([u[1], -u[0]]); ou[s] = (g, p[0], u, d, float((XY[s] - p[0]) @ d))
    R = [r for r in rues() if r["v"] > 0]; vus = {s: [] for s in ou}; secours(ou, vus, {s: XY[s] for s in ou}, Q, TB, (STRtree(shapely.buffer(batiments(), .5)), STRtree([shapely.LineString(r["p"][:, :2]).buffer(r["w"] / 2 + .1, cap_style="flat") for r in R]), STRtree(TR.emprises())))
    l = sorted([*zip(C["sa"].tolist(), range(len(C["sa"])), C["sx"].tolist(), C["sy"].tolist()), *((s, k, *np.round((q - O) * 10).astype(int).tolist()) for s in vus for k, q in enumerate(vus[s]))])
    if len(l) > len(C["sa"]): remplace("horaires.bin", h, C, {"sx": [q[2] for q in l], "sy": [q[3] for q in l], "sa": [q[0] for q in l]})
    print("  arrêts servis :", {h["noms"][C["anom"][s]] + " " + str(s): len(v) for s, v in vus.items()})


# ------------------------------------------------------------------ sous les ponts, sans refaire le réseau
def sous_ponts():
    """Relit reseau.bin, marche.bin et horaires.bin et n'y change que l'altitude « z » (en plus, pour les bus, quelques points sur la rampe ; pour les piétons, les liaisons entre deux chemins qui ne sont plus au même étage) : ce qui passe sous un pont reste au niveau de la rue (Tabliers.dessous) ; sur la rampe de la Rotonde, dont le terrain a été abaissé, on suit la chaussée du modèle. Le nombre et l'ordre des rues ne bougent pas : la simulation des bouchons s'y réfère. Relancer ne change plus rien."""
    TB = Tabliers(); U = TB.bas.ouvrages(); Z = shapely.union_all([TB.bas.emprise(t) for T_, _ in U for t in T_]); RU = [q for q in rues() if q["cl"] < 6 and shapely.LineString(q["p"][:, :2] - O).distance(Z) < 12]; S = STRtree([shapely.LineString(q["p"][:, :2] - O) for q in RU])
    def porte(p, y):                                               # 1 : sur l'ouvrage, 0 : dessous, -1 : aucune rue de même direction pour le dire
        t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; zt, d = TB.z(p); o = np.where(TB.bas.remblai(p - O), 1, -1)
        for i in np.flatnonzero((d < .5) & (o < 0)):
            m = None; q0 = shapely.Point(p[i] - O)
            for j in S.query(q0, predicate="dwithin", distance=8):
                g = S.geometries[j]; a = g.project(q0); q = shapely.get_coordinates(shapely.line_interpolate_point(g, [max(a - 2, 0), min(a + 2, g.length)])); u = q[1] - q[0]; e = g.distance(q0)
                if abs(u @ t[i]) > .8 * np.hypot(*u) and (m is None or e < m[0]): m = (e, RU[j]["pos"] > 0)
            if m: o[i] = m[1]
        i = 0; sur = TB.bas.remblai(p - O) | (y > 0) & (np.abs(y / 10 - np.nan_to_num(zt)) < 1.5)
        while i < len(p):                                          # d'un bout à l'autre de l'ouvrage on ne change pas d'étage : un seul point sûr décide pour la suite
            j = i
            while j < len(p) and d[j] < .5: j += 1
            if j > i and sur[i:j].any(): o[i:j] = 1
            i = j + 1
        return o, zt
    def serre(P, C, n, k):                                          # un bus n'a que deux points sur une longue ligne droite : sur la rampe il en faut un tous les 6 m pour suivre la pente. Seul horaires.bin gagne ainsi des points
        N, zz = [], []
        for a, b in zip(k, k + n):
            q, y = [P[a]], [C["z"][a]]
            for i in range(a + 1, b):
                l = math.dist(P[i - 1], P[i])
                if l > 8 and shapely.LineString(P[i - 1:i + 1] - O).intersection(Z).length > 3: m = int(l // 6); q += [P[i - 1] + (P[i] - P[i - 1]) * j / m for j in range(1, m)]; y += [0] * (m - 1)
                q.append(P[i]); y.append(C["z"][i])
            N.append(np.array(q)); zz.append(y)
        if sum(map(len, N)) == len(P): return P, C, n, k
        h, C = relit("horaires.bin"); t = {c: q for c, q, _ in h["cols"]}; W = {c: q for c, q, _ in ecarts(N)}; ecrit("horaires.bin", {c: v for c, v in h.items() if c != "cols"}, [(c, W[c] if c in W else np.concatenate(zz) if c == "z" else C[c], t[c]) for c in t]); C = relit("horaires.bin")[1]; n = C["n"].astype(int); return np.round((np.concatenate(N) - O) * 10) / 10 + O, C, n, np.cumsum(n) - n
    def relie():                                                   # marche.bin : d'un bout de chemin au suivant, on ne change pas d'étage ; sur la rampe, les bouts se rejoignent entre eux
        h, C = relit("marche.bin"); n = C["n"].astype(int); k = np.cumsum(n) - n; q = np.stack([C["x"], C["y"]], 1).astype(int); q[k] = np.cumsum(np.stack([C["x0"], C["y0"]], 1).astype(int), axis=0); P = np.cumsum(q, axis=0); P -= np.repeat(P[k] - q[k], n, axis=0); e = np.stack([k, k + n - 1], 1).ravel(); B = P[e] / 10. + O; zb = C["z"][e].astype(int); y = np.where(zb > 0, zb / 10, TB.sol(B))
        src = np.repeat(np.arange(len(e)), C["nl"]); v = C["lien"] + 2 * src; b = v >> 1; ote = ((zb[src] > 0) != (zb[b] > 0)) & (np.abs(y[src] - y[b]) > 1.5); V = collections.defaultdict(list); [V[a].append(c) for a, c in zip(src[~ote].tolist(), v[~ote].tolist())]; n0 = 0
        ici = np.flatnonzero((zb > 0) & shapely.dwithin(shapely.points(B - O), Z, 2)); pr = cKDTree(B[ici]).query_pairs(8.6, output_type="ndarray")
        for i, j in sorted(ici[pr].tolist(), key=lambda c: math.dist(B[c[0]], B[c[1]])):
            if i // 2 == j // 2 or abs(y[i] - y[j]) > 1 or any(c >> 1 == j for c in V[i]) or len(V[i]) > 1 and len(V[j]) > 1: continue
            if C["monde"][i // 2] == 0 or C["monde"][j // 2] == 0: continue
            V[i].append(2 * j); V[j].append(2 * i); n0 += 1
        print("  marche.bin : %d liaisons entre deux étages ôtées, %d ajoutées sur la Rotonde" % (ote.sum() // 2, n0))
        if ote.any() or n0: L = [sorted(V[i]) for i in range(len(e))]; s2 = np.repeat(np.arange(len(L)), [len(c) for c in L]); N = {"lien": np.concatenate([np.array(c, int) for c in L]) - 2 * s2, "nl": [len(c) for c in L]}; ecrit("marche.bin", {c: a for c, a in h.items() if c != "cols"}, [(c, N.get(c, C[c]), t) for c, t, _ in h["cols"]])
    for nom in ("reseau.bin", "marche.bin", "horaires.bin"):
        brut = gzip.decompress(open(T + nom, "rb").read()); h, C = relit(nom); n = C["n"].astype(int); k = np.cumsum(n) - n; q = np.stack([C["x"], C["y"]], 1).astype(int); q[k] = np.cumsum(np.stack([C["x0"], C["y0"]], 1).astype(int), axis=0); P = np.cumsum(q, axis=0); P -= np.repeat(P[k] - q[k], n, axis=0); P = P / 10. + O
        if nom == "reseau.bin":                                    # la bretelle : les voitures à l'est de la double ligne
            N, w = [], C["w"].copy()
            for i in range(len(n)):
                p = P[k[i]:k[i] + n[i]]; x = TB.file_est(p, w[i] / 10) if C["v"][i] and np.abs(p[0] - O - (1590, 1000)).max() < 150 else (p, w[i] / 10); N.append(x[0]); w[i] = round(x[1] * 10)
            X = {c: a for c, a, _ in ecarts(N)}; X["w"] = w; vus_ = int(sum((a != b).any() for a, b in zip(np.split(np.round((np.concatenate(N) - O) * 10), k[1:]), np.split(np.round((P - O) * 10), k[1:])) if len(a)))
            if vus_ or (w != C["w"]).any(): ecrit(nom, {c: a for c, a in h.items() if c != "cols"}, [(c, X.get(c, C[c]), t) for c, t, _ in h["cols"]]); h, C = relit(nom); P = np.round((np.concatenate(N) - O) * 10) / 10 + O; brut = gzip.decompress(open(T + nom, "rb").read()); print("  reseau.bin : %d tronçons de la bretelle décalés vers l'est" % vus_)
        if nom == "horaires.bin": P, C, n, k = serre(P, C, n, k); h, brut = relit(nom)[0], gzip.decompress(open(T + nom, "rb").read())
        z0 = C["z"].astype(int); z = z0.copy(); vus = collections.Counter(); ou = []; bus = None
        if nom == "horaires.bin":                                  # les seuls tracés des bus : les trams et les trains gardent leur altitude
            c = 0; bus = set()
            for l, m in zip(C["pl"].tolist(), C["pn"].tolist()): bus.update(C["pp"][c:c + m - 1].tolist() if h["lignes"][l][3] not in (0, 4) else ()); c += m - 1
        proche = np.unique(np.repeat(np.arange(len(n)), n)[TB.a.query(shapely.points(P), predicate="dwithin", distance=4)[0]])
        for i in proche.tolist():
            if bus is not None and i not in bus or n[i] < 2: continue
            a, b = k[i], k[i] + n[i]; p, y = P[a:b], z[a:b]
            if bus is None: y = np.where((y > 0) & (y / 10 < TB.sol(p) - .5), 0, y)      # tenu sous le terrain d'un pont où la fausse butte est encore là : on repasse au sol
            if shapely.LineString(p - O).distance(Z) < 1 and (bus is None or i in bus):          # la rampe et le pont de la Rotonde : sur la chaussée, l'altitude du modèle
                o, zt = porte(p, y); y = np.where(o == 1, np.maximum(np.round(np.nan_to_num(zt) * 10), 1), np.where((o == 0) & (y / 10 > np.nan_to_num(zt) - 2), 0, y)).astype(int); vus["à la Rotonde"] += int((y != z0[a:b]).any())
            w = TB.dessous(p, y) if bus is not None else y; vus["sous un pont"] += int((w != y).any()); y = w; w = TB.raccorde(p, y); vus["raccordés au bout d'un pont"] += int((w != y).any()); z[a:b] = w
            if (w != z0[a:b]).any(): ou.append(i); vus["du pont vers le bas"] += int(((z0[a:b] > 0) & (w < z0[a:b] - 10)).any())
        o = 4 + struct.unpack("<I", brut[:4])[0]                   # la place de la colonne z dans le fichier : tout le reste est recopié tel quel
        for c, t, m in h["cols"]:
            l = np.dtype(t).itemsize * m
            if c == "z": break
            o += l; o += -o % 4
        neuf = brut[:o] + z.astype(t).tobytes() + brut[o + l:]; assert len(neuf) == len(brut) and (z.astype(t) == z).all()
        if neuf != brut: open(T + nom, "wb").write(gzip.compress(neuf, 9, mtime=0))
        h2, C2 = relit(nom); assert h2 == h and all((C2[c] == C[c]).all() for c in C if c != "z"), nom
        print("  %s : %d tracés changés sur %d, %d points ; %s" % (nom, len(ou), len(n), int((z != z0).sum()), dict(vus)), [(i, *np.round(P[k[i]] - O).astype(int).tolist()) for i in ou][:12], flush=True)
    trottoirs(TB); relie()


def trottoirs(TB):
    """marche.bin, autour de la Rotonde : personne à pied sur la bretelle, qui n'a pas de trottoir, ni au milieu des voitures et des bus ; on marche sur les deux trottoirs du pont et de sa rampe, et par l'escalier, sans traverser. Les règles sont dans cartes/jumeau/sous_ponts.py. Ailleurs : un chemin porté par un pont mais tracé à côté est ramené dessus. Un chemin fermé garde sa place dans le fichier, sans personne ni liaison. Relancer ne change plus rien."""
    h, C = relit("marche.bin"); n = C["n"].astype(int); k = np.cumsum(n) - n; q = np.stack([C["x"], C["y"]], 1).astype(int); q[k] = np.cumsum(np.stack([C["x0"], C["y0"]], 1).astype(int), axis=0); P = np.cumsum(q, axis=0); P -= np.repeat(P[k] - q[k], n, axis=0); P = P / 10. + O; z = C["z"].astype(int); L = [P[a:a + m] for a, m in zip(k, n)]; Y = [z[a:a + m] for a, m in zip(k, n)]; monde, genre = C["monde"].copy(), C["genre"].copy(); zt, d = TB.z(P); e = np.repeat(np.arange(len(n)), n); vus = collections.Counter()
    for i in np.unique(e[(z > 0) & (d > .3) & (d < 4) & (np.abs(z / 10 - np.nan_to_num(zt)) < 1)]).tolist(): p = TB.dedans(L[i], Y[i], .6); vus["ramenés sur leur pont"] += int((p != L[i]).any()); L[i] = np.round((p - O) * 10) / 10 + O
    B = [r for r in rues() if r["cl"] < 3]; RT = [(shapely.LineString(r["p"][:, :2] - O), r["w"], r["v"] == 0) for r in B if r["pos"] >= 0]; suivi = TB.bas.a_pied(L, Y, monde, genre, RT, TB); vus.update(suivi)
    X = {c: a for c, a, _ in ecarts(L)}; X.update(z=np.concatenate(Y), monde=monde, genre=genre); ferme = monde == 0; src = np.repeat(np.arange(len(n) * 2), C["nl"]); v = C["lien"] + 2 * src; ote = ferme[src >> 1] | ferme[v >> 2]; bt = np.array([p[j] for p in L for j in (0, -1)]) - O; haut = np.array([y[j] for y in Y for j in (0, -1)]) > 0; ote |= haut[src] & haut[v >> 1] & TB.bas.coupe_chaussee(bt[src], bt[v >> 1]); X["nl"] = np.bincount(src[~ote], minlength=len(n) * 2); X["lien"] = C["lien"][~ote]; print("  marche.bin :", dict(vus), "· liaisons ôtées :", int(ote.sum()) // 2)
    ecrit("marche.bin", {c: a for c, a in h.items() if c != "cols"}, [(c, X.get(c, C[c]), t) for c, t, _ in h["cols"]])


# ------------------------------------------------------------------ contrôle
def verifier():
    h, C = relit("horaires.bin")
    def tracs(C):
        c = np.concatenate([[0], np.cumsum(C["n"].astype(int))]); xy = np.stack([C["x"], C["y"]], 1).astype(int); o = np.cumsum(np.stack([C["x0"], C["y0"]], 1), axis=0); return [(np.cumsum(xy[a:b], axis=0) + k) / 10 + O for a, b, k in zip(c, c[1:], o)]
    P = tracs(C); c = 0; tram, bus, eau = set(), set(), set()
    for l, n in zip(C["pl"].tolist(), C["pn"].tolist()): ({0: tram, 4: eau}.get(h["lignes"][l][3], bus)).update(C["pp"][c:c + n - 1].tolist()); c += n - 1
    def ecart(ids, ref):
        A = STRtree(ref); q = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.LineString(P[i]), 5)) for i in ids]); q = q[(q[:, 0] > E[0]) & (q[:, 0] < E[2]) & (q[:, 1] > E[1]) & (q[:, 1] < E[3])]; d = A.query_nearest(shapely.points(q), return_distance=True, all_matches=False)[1]; return "médiane %.2f m, 95 %% %.2f m, 99 %% %.2f m, pire %.1f m (%d points)" % (*np.quantile(d, [.5, .95, .99]), d.max(), len(d))
    q = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.LineString(P[i]), 5)) for i in tram]); q = shapely.points(q[(q[:, 0] > E[0]) & (q[:, 0] < E[2]) & (q[:, 1] > E[1]) & (q[:, 1] < E[3])]); d, e = (STRtree(l).query_nearest(q, return_distance=True, all_matches=False)[1] for l in ([shapely.LineString(p) for p, _ in voies_osm()], [shapely.LineString(p[:, :2]) for p, *_ in rails()])); m = d < .25
    print("  trams : %.1f %% des points sur une voie d'OpenStreetMap (à moins de 25 cm) ; les autres, au-delà de ce relevé, à l'axe des rails de la BD TOPO (1,55 m attendu sur une voie double) : médiane %.2f m, pire %.1f m" % (100 * m.mean(), np.median(e[~m]), e[~m].max())); R = rues(14000); print("  bus, distance à l'axe de la rue :", ecart(bus, [shapely.LineString(r["p"][:, :2]) for r in R if r["cl"] < 5])); AB = STRtree(batiments(METRO))
    q = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.LineString(P[i]), 3)) for i in tram | bus]); q = q[(q[:, 0] > E[0]) & (q[:, 0] < E[2]) & (q[:, 1] > E[1]) & (q[:, 1] < E[3])]; print("  points du tracé des trams et bus dans un bâtiment : %.2f %%" % (100 * len(np.unique(AB.query(shapely.points(q), predicate="within")[0])) / len(q)))
    h, C = relit("marche.bin"); P = tracs(C); q = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), .5)) for p in P]); print("  chemins à pied : %.0f km, points dans un bâtiment : %d sur %d" % (sum(shapely.LineString(p).length for p in P) / 1000, len(np.unique(AB.query(shapely.points(q), predicate="within")[0])), len(q)))
    bouts = np.array([p[k] for p in P for k in (0, -1)]); src = np.repeat(np.arange(len(bouts)), C["nl"]); v = C["lien"] + 2 * src; s = shapely.linestrings(np.stack([bouts[src], bouts[v >> 1]], 1)); print("  liaisons entre chemins :", len(s), "· la plus longue : %.1f m" % shapely.length(s).max(), "· à travers un bâtiment :", len(np.unique(AB.query(s, predicate="crosses")[0])))
    h, C = relit("reseau.bin"); P = tracs(C); g = C["v"] > 0; q = np.concatenate([shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 2)) for p, k in zip(P, g) if k]); print("  rues ouvertes aux voitures :", int(g.sum()), "· axes dans un bâtiment : %.2f %%" % (100 * len(np.unique(AB.query(shapely.points(q), predicate="within")[0])) / len(q)))
    print("  poids total : %.0f Ko" % (sum(os.path.getsize(T + f) for f in os.listdir(T)) / 1024))


def bouts():
    import importlib.util as u; s = u.spec_from_file_location("jumeau_bouts", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_bouts.py")); m = u.module_from_spec(s); s.loader.exec_module(m); m.bouts(sys.modules[__name__])


ETAPES = [("trafics", trafics), ("velo", velo), ("reseau", reseau), ("marche", marche), ("horaires", horaires), ("sous_ponts", sous_ponts), ("bouts", bouts), ("compteurs", compteurs), ("attente", attente), ("verifier", verifier)]
if __name__ == "__main__":
    for n, f in ETAPES:
        if n in sys.argv[1:] or len(sys.argv) == 1: print(n, flush=True); f()
