"""Chantier marquage : la peinture au sol des rues (travaux 181 et 182 de docs/JUMEAU.md) : bandes cyclables, pistes cyclables, couloirs de bus.
    .venv/bin/python -I app/scripts/ajouts/marquage.py                 écrit app/site/jumeau/couches/ajouts/marquage.json
    .venv/bin/python -I app/scripts/ajouts/marquage.py photo x y r     en plus : data/jumeau/objets/ajouts/marquage_photo.png, les rubans sur la photo aérienne (contrôle)

Tracés : OpenStreetMap (osm_ajouts.json).
  bande cyclable (genre 0)   les rues qui portent cycleway=lane, cycleway:right, :left ou :both = lane (et opposite_lane) : un ruban de 1,4 m au bord de la chaussée
  piste cyclable (genre 1)   les tracés highway=cycleway : un ruban de 2 m (ou de la largeur écrite dans OpenStreetMap) sur le tracé
  couloir de bus (genre 2)   busway=lane, busway:right/left/both, bus:lanes, psv:lanes, lanes:bus, cycleway:*=share_busway : un ruban de 3 m au bord de la chaussée
  voie de bus (genre 3)      highway=busway : un ruban de 3 m par voie, dans l'axe
Largeur de la chaussée (code s) : 0 celle de la BD TOPO de l'IGN, lue par rues() de app/scripts/jumeau_circulation.py ; 1 « width » d'OpenStreetMap ; 2 3 m par voie (« lanes ») ;
  3 supposée (6 m à double sens, 3,5 m à sens unique). Pour une piste : 1 largeur d'OpenStreetMap, 3 supposée (2 m).
Place dans la rue : supposée. Le ruban longe le bord de la chaussée que la page dessine (axe de la BD TOPO ± demi-largeur) : son axe est à 0,9 m du bord pour une bande, à 1,7 m pour un couloir,
  du côté que dit OpenStreetMap par rapport au sens du tracé. La rue d'un tracé : d'abord la rue parallèle la plus proche de chaque station (à moins de 4 m de côté) ; puis seules comptent les rues
  qui portent une bonne part du tracé, et chaque station va à la plus proche d'elles. Si moins de la moitié du tracé a sa rue, c'est l'axe d'OpenStreetMap qui sert, avec la largeur des codes 1 à 3.
  Un boulevard à deux chaussées dans la BD TOPO, tracé d'un seul trait à double sens dans OpenStreetMap : le ruban de droite va au bord droit de la chaussée qui roule dans le sens du tracé,
  celui de gauche au bord droit de l'autre ; une voie de bus dans l'axe reste sur l'axe d'OpenStreetMap, entre les deux.
  Deux rubans d'un même tracé ne se recouvrent jamais : si la chaussée de la BD TOPO est trop étroite pour ce qu'OpenStreetMap y relève, ils débordent vers le bord (le bilan les compte).
  Les crochets que les axes font pour rejoindre le nœud d'un carrefour sont redressés ; le ruban ne revient jamais en arrière.
Altitude : le sol livré dans la page (data/jumeau/ile/<carré>/sol.npz, tiré du LiDAR HD) ou, là où le ruban passe dessus, le trottoir que la page dessine (app/site/jumeau/mobilier/<carré>.bin) ;
  à défaut le MNT (sol()). Le ruban est posé 5 cm au-dessus (couloir et voie de bus ; 6 ou 7 cm quand deux rubans de bus se touchent, pour que le liseré de l'un ne scintille pas sur l'autre),
  8 cm (piste) ou 9 cm (bande), en tronçons de 8 m au plus, recoupés là où le terrain bombe ou se creuse entre deux points.
Écartés : hors des carrés livrés, ponts, tunnels, passages couverts, layer ≠ 0, rue de la BD TOPO au-dessus ou au-dessous du sol, tablier de la maquette à moins de 2,5 m au-dessus du sol
  (une rue qui passe franchement sous un pont est gardée), eau, bâtiments (sous l'axe ou sous le ruban à plus de 40 cm de son bord), murs, talus (plus de 30 cm de l'axe à un bord) et marches
  de plus de 20 %, traversées de chaussée des pistes, pistes non revêtues, bandes qui ne sont que des pictogrammes, couloirs dont le côté ne se lit pas, bouts de moins de 4 m.
  Doubles : un bout de rue tracé deux fois dans le relevé n'est gardé qu'une fois ; deux rubans de même famille menés au même endroit par deux tracés, le second est coupé.
  Aucun pictogramme, aucun lettrage.
Fichier : {"n": [noms de rues], "r": [[genre, s, côté (1 gauche, -1 droite, 0 axe), largeur de chaussée (dm), largeur du ruban (dm), longueur (m), n° du nom ou -1, précision (bande : 1 réservée, 2 conseillée ;
  couloir : 1 les vélos y roulent), x0, y0 (dm), z0 (cm), le premier pas dx, dy (dm), dz (cm), puis ce dont le pas change d'un point au suivant…]]}."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, gzip, importlib.util, struct
import shapely, shapely.ops
from scipy.ndimage import median_filter, uniform_filter1d

PAS, FIN = 7.9, 4.                                                 # tronçon le plus long ; pas des stations où l'on rapproche le tracé de la rue
LARG = {0: 1.4, 1: 2., 2: 3., 3: 3.}; BORD = {0: .9}; MARGE = {0: .09, 1: .08, 2: .05, 3: .05}      # un genre par hauteur : deux rubans qui se croisent ne scintillent pas
NU = {"compacted", "gravel", "fine_gravel", "ground", "unpaved", "dirt", "grass", "sand", "wood", "earth", "mud", "pebblestone"}
bilan = collections.Counter(); GN = ("bande", "piste", "couloir", "voie")


def oui(t, k): return t.get(k) not in (None, "no", "0", "")


def genres(t):
    """Ce qu'un tracé porte : liste de (genre, côté, précision). Côté : 1 à gauche du sens du tracé, -1 à droite, 0 dans l'axe.
    « right », « left », « forward » et « backward » se lisent dans le sens du tracé ; une étiquette sans côté, dans le sens de la circulation (oneway=-1 : à rebours du tracé)."""
    v = t.get; hw = v("highway"); su = v("oneway") in ("yes", "-1", "1", "true") or v("junction") == "roundabout"; D = 1 if v("oneway") == "-1" else -1; o = []      # D : la droite de la circulation
    if hw in ("construction", "proposed"): return o
    if hw == "cycleway": return [(1, 0, 0)]
    if hw == "busway": return [(3, 0, 0)]
    c = set()
    if v("cycleway") == "lane": c |= {D} if su else {-1, 1}
    if v("cycleway") == "opposite_lane": c |= {-D}
    if v("cycleway:both") == "lane": c |= {-1, 1}
    if v("cycleway:right") == "lane": c |= {-1}
    if v("cycleway:left") in ("lane", "opposite_lane"): c |= {1}
    for s in sorted(c):
        k = v(f"cycleway:{'left' if s > 0 else 'right'}:lane") or v("cycleway:both:lane") or v("cycleway:lane") or ""
        if k == "pictogram": bilan["bandes qui ne sont que des pictogrammes"] += 1; continue
        o.append((0, s, {"exclusive": 1, "advisory": 2}.get(k, 0)))
    b, velo, vague = set(), set(), set()                           # vague : « des deux côtés », faute de mieux ; une étiquette qui dit le côté passe avant
    if v("busway") == "lane": (b if su else vague).update({D} if su else {-1, 1})
    if v("busway") == "opposite_lane": b |= {-D}
    if v("busway:both") == "lane": b |= {-1, 1}
    if v("busway:right") == "lane": b |= {-1}
    if v("busway:left") in ("lane", "opposite_lane"): b |= {1}
    for k, s in (("cycleway", None), ("cycleway:both", 0), ("cycleway:right", -1), ("cycleway:left", 1)):
        x = v(k) or ""
        if "share_busway" not in x: continue
        if s is None and not su and not x.startswith("opposite"): vague |= {-1, 1}; velo |= {-1, 1}; continue
        s = {-1, 1} if s == 0 else {s} if s else {-D} if x.startswith("opposite") else {D}; b |= s; velo |= s
    flou = False
    for pre in ("bus:lanes", "psv:lanes"):
        for suf, s in (("", None), (":forward", -1), (":backward", 1)):
            l = (v(pre + suf) or "").split("|")
            if "designated" not in l: continue
            if s is None and (not su or D > 0): flou = True; continue          # à double sens ou à rebours, « bus:lanes » sans sens ne dit pas le côté
            if l[-1] == "designated": b.add(-1 if s is None else s)                  # la voie de droite dans son sens
            elif s is None and l[0] == "designated": b.add(1)                       # sens unique : la voie de gauche
            else: flou = True
    for k, s in (("lanes:bus:forward", -1), ("lanes:bus:backward", 1), ("lanes:psv:forward", -1), ("lanes:psv:backward", 1)):
        if oui(t, k): b.add(s)
    if not b and not vague and (oui(t, "lanes:bus") or oui(t, "lanes:psv")): b |= {D} if su else set(); flou = flou or not su
    if not b: b = vague
    if not b and flou: bilan["couloirs dont le côté ne se lit pas"] += 1
    return o + [(2, s, int(s in velo)) for s in sorted(b)]


def maille(v, f):
    """Altitude du plus haut triangle d'un maillage (sommets v, triangles f) au-dessus de chaque point ; nan hors du maillage."""
    t = v[f]; A = shapely.STRtree(shapely.box(t[:, :, 0].min(1), t[:, :, 1].min(1), t[:, :, 0].max(1), t[:, :, 1].max(1)))
    def h(x, y):
        o = np.full(len(x), -np.inf); i, k = A.query(shapely.points(x, y), predicate="intersects")
        if len(i):
            a, b, c = t[k, 0], t[k, 1], t[k, 2]; de = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); de = np.where(np.abs(de) < 1e-9, np.nan, de)
            p = ((b[:, 1] - c[:, 1]) * (x[i] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y[i] - c[:, 1])) / de; q = ((c[:, 1] - a[:, 1]) * (x[i] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y[i] - c[:, 1])) / de
            ok = (p > -1e-6) & (q > -1e-6) & (p + q < 1 + 1e-6); z = p * a[:, 2] + q * b[:, 2] + (1 - p - q) * c[:, 2]; np.maximum.at(o, i[ok], z[ok])
        o[o == -np.inf] = np.nan; return o
    return h


def colonne(b, t, m, o):                                           # comme dans app/scripts/jumeau_mobilier.py
    if t != "d": c = np.frombuffer(b, t, m, o); o += c.nbytes; return c, o + -o % 4
    q = np.frombuffer(b, "u1", 3 * m, o).reshape(3, m).astype(np.int64); q = q[0] | q[1] << 8 | q[2] << 16; o += 3 * m; return np.cumsum((q >> 1) ^ -(q & 1)), o + -o % 4


_s = {}
def surface(x, y):
    """Altitude de ce que la page dessine sous un point : son sol, ou son trottoir quand il y en a un. Repère de la page. Et un drapeau : 1 sur un trottoir."""
    x, y = np.asarray(x, float), np.asarray(y, float); z = np.full(len(x), np.nan); tr = np.zeros(len(x), bool); n = np.array([carre(a, b) or "" for a, b in zip(x, y)])
    for c in np.unique(n):
        if not c: continue
        if c not in _s:
            b = CADRES[c]; o = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]) - O; g = t = None
            if os.path.exists(f"{D}{c}/sol.npz"):
                q = np.load(f"{D}{c}/sol.npz"); v = q["v"].astype(float)
                if abs(v[:, 0]).max() > 400: v[:, :2] -= o if abs(v[:, 0]).max() < 1e5 else o + O
                g = maille(v, q["f"])
            if os.path.exists(f"app/site/jumeau/mobilier/{c}.bin"):
                d = gzip.decompress(open(f"app/site/jumeau/mobilier/{c}.bin", "rb").read()); k = struct.unpack("<I", d[:4])[0]; h = json.loads(d[4:4 + k]); p = 4 + k; C = {}
                for a, ty, m in h["cols"]: C[a], p = colonne(d, ty, m, p)
                if len(C.get("tf", [])): t = maille(np.c_[C["tx"], -C["tz"], C["ty"]] / 100., C["tf"].reshape(-1, 3))
            _s[c] = (o, g, t)
        o, g, t = _s[c]; m = n == c; a = g(x[m] - o[0], y[m] - o[1]) if g else np.full(m.sum(), np.nan); b = t(x[m] - o[0], y[m] - o[1]) if t else np.full(m.sum(), np.nan)
        tr[m] = np.isfinite(b) & ~(b < a); z[m] = np.fmax(a, b)
    m = ~np.isfinite(z)
    if m.any(): z[m] = sol(x[m], y[m]); bilan["points posés sur le MNT, faute de sol livré"] += int(m.sum())
    return z, tr


def stations(p, pas):
    """Le tracé recoupé pour qu'aucun pas ne dépasse `pas` : points, abscisses."""
    o = [p[:1]]
    for a, b in zip(p[:-1], p[1:]): n = max(1, int(np.ceil(np.hypot(*(b - a)) / pas - 1e-9))); o.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    q = np.concatenate(o); return q, np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]


def normales(p):
    """En chaque point, la normale vers la gauche du tracé (bissectrice aux sommets) et de quoi tenir la largeur dans les angles."""
    d = np.diff(p, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]; a = np.r_[d[:1], d]; b = np.r_[d, d[-1:]]; t = a + b; l = np.hypot(*t.T); t = np.where(l[:, None] > 1e-6, t / np.maximum(l, 1e-9)[:, None], a)
    return np.c_[-t[:, 1], t[:, 0]], t, 1 / np.clip((t * a).sum(1), .6, 1)


def redresse(q):
    """Les crochets : là où une rue rejoint le nœud d'un carrefour, son axe (dans OpenStreetMap comme dans la BD TOPO) fait un écart puis revient. Autour d'un point, de 16 m avant à 16 m après :
    si le tracé arrive et repart dans l'alignement de la corde (à 8° près) mais que le point s'en écarte de plus de 1,2 m, tout l'entre-deux est ramené sur la corde. Le plus gros crochet d'abord.
    Rend le tracé et le nombre de crochets."""
    q = q.copy(); nb = 0; n = len(q); i = np.arange(n)
    for _ in range(12):
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        if s[-1] < 44.: break
        a, b, a2, b2 = (np.clip(np.searchsorted(s, s + u), 0, n - 1) for u in (-16., 16., -24., 24.)); c = q[b] - q[a]; lc = np.hypot(*c.T); ta, tb = q[a] - q[a2], q[b2] - q[b]; la, lb = np.hypot(*ta.T), np.hypot(*tb.T)
        ok = (s - s[a2] > 20.) & (s[b2] - s > 20.) & (lc > 8.) & (la > 2.) & (lb > 2.) & ((ta * c).sum(1) > .99 * la * lc) & ((tb * c).sum(1) > .99 * lb * lc); v = q - q[a]
        d = np.where(ok, np.abs(c[:, 0] * v[:, 1] - c[:, 1] * v[:, 0]) / np.maximum(lc, 1e-9), 0.); j = int(d.argmax())
        if d[j] <= 1.2: break
        a, b = a[j], b[j]; cu = c[j] / lc[j]; v = q[a + 1:b] - q[a]; q[a + 1:b] = q[a] + np.outer(np.sort(np.clip(v @ cu, 0, lc[j])), cu); nb += 1
    return q, nb


# ------------------------------------------------------------------ les tracés d'OpenStreetMap
def net(e): p = trace(e); return p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > .05]] if len(p) > 1 else p


# Le relevé porte quelques bouts de rue tracés deux fois (une rue recoupée, dont l'ancien tracé est resté) : là où deux tracés de même nature se suivent à moins de 50 cm sur plus de 8 m,
# seul celui au plus grand numéro, le plus récent, est gardé.
V = [(e["id"], {"cycleway": 1, "busway": 2}.get(e["tags"]["highway"], 0), net(e)) for e in osm("osm_ajouts.json") if e["type"] == "way" and e["tags"].get("highway")]; V = [q for q in V if len(q[2]) > 1]
VL = np.array([shapely.LineString(p) for _, _, p in V]); VI = np.array([i for i, _, _ in V]); VF = np.array([f for _, f, _ in V]); a, b = shapely.STRtree(VL).query(VL, predicate="dwithin", distance=.5)
m = (VI[a] < VI[b]) & (VF[a] == VF[b]); a, b = a[m], b[m]; m = shapely.length(shapely.intersection(VL[a], shapely.buffer(VL[b], .5))) > 8.; DBL = collections.defaultdict(list)
for i, j in zip(a[m], b[m]): DBL[int(VI[i])].append(shapely.buffer(VL[j], .6))


def sans(p, G):
    """Le tracé p privé de ce qui passe dans les surfaces G : ses morceaux de plus de 4 m, dans le sens du tracé."""
    l = shapely.LineString(p); o = []
    for g in shapely.get_parts(l.difference(shapely.unary_union(G))):
        if g.geom_type != "LineString" or g.length < 4.: continue
        c = np.asarray(g.coords); o.append(c if l.project(shapely.Point(c[0])) <= l.project(shapely.Point(c[-1])) else c[::-1])
    bilan["tracés en double dans OpenStreetMap : mètres retirés"] += round(l.length - sum(np.hypot(*np.diff(c, axis=0).T).sum() for c in o)); return o


T = []                                                             # (points de l'axe, étiquettes, [(genre, côté, précision)…])
for e in osm("osm_ajouts.json"):
    if e["type"] != "way": continue
    t = e["tags"]; g = genres(t)
    if not g: continue
    p = net(e)
    if len(p) < 2: continue
    if not any(carre(*q) for q in stations(p, 20.)[0]): bilan["tracés hors des carrés livrés"] += 1; continue
    if oui(t, "bridge") or oui(t, "tunnel") or oui(t, "covered") or t.get("layer", "0") not in ("0", "") or t.get("indoor") == "yes": bilan["tracés sur un pont, en tunnel, couverts ou à un autre niveau"] += 1; continue
    if g[0][0] == 1 and (t.get("cycleway") == "crossing" or "crossing" in t): bilan["pistes : traversées de chaussée"] += 1; continue
    if g[0][0] == 1 and t.get("surface") in NU: bilan["pistes non revêtues"] += 1; continue
    T += [(q, t, g) for q in (sans(p, DBL[e["id"]]) if e["id"] in DBL else [p])]

# ------------------------------------------------------------------ la rue de la BD TOPO la plus proche de chaque station
sys.dont_write_bytecode = True; _m = importlib.util.spec_from_file_location("jci", "app/scripts/jumeau_circulation.py"); JC = importlib.util.module_from_spec(_m); _m.loader.exec_module(JC)
R = [q for q in JC.rues(0) if q["cl"] < 4]; RL = np.array([shapely.LineString(q["p"][:, :2] - O) for q in R]); RA = shapely.STRtree(RL); RW = np.array([q["w"] for q in R]); RP = np.array([q["pos"] for q in R]); RS = np.array([q["sens"] for q in R])
ST = [stations(p, FIN) for p, _, _ in T]; S = np.concatenate([s for s, _ in ST]); NT = [normales(s) for s, _ in ST]; TG = np.concatenate([t for _, t, _ in NT]); deb = np.r_[0, np.cumsum([len(s) for s, _ in ST])]
P = shapely.points(S); CI, CK = RA.query(P, predicate="dwithin", distance=12.); d = shapely.line_locate_point(RL[CK], P[CI]); ln = shapely.length(RL[CK])      # les rues à moins de 12 m de chaque station
CF, a, b = (shapely.get_coordinates(shapely.line_interpolate_point(RL[CK], np.clip(d + u, 0, ln))) for u in (0, -.5, .5)); CU = b - a; CU /= np.maximum(np.hypot(*CU.T), 1e-9)[:, None]      # le pied sur la rue, et son sens à cet endroit
v = CF - S[CI]; CD = np.hypot(*v.T) + 100. * (RP[CK] != 0); CP = (CU * TG[CI]).sum(1); C1 = (np.abs(CP) > .9) & (np.abs(TG[CI, 0] * v[:, 1] - TG[CI, 1] * v[:, 0]) < 4.) & (CD < 6.)      # parallèle et à moins de 4 m de côté ; une rue au sol passe avant un pont qui la longe
o = np.lexsort((CD, CI)); CI, CK, CF, CU, CD, CP, C1 = CI[o], CK[o], CF[o], CU[o], CD[o], CP[o], C1[o]


def rapproche(n, cote=0):
    """Pour chaque station du tracé n : le pied sur la rue de la BD TOPO qui le porte, la normale de cette rue vers la gauche du tracé, sa largeur, son niveau ; nan sans rue.
    D'abord la rue parallèle la plus proche. Puis on ne garde que les rues qui portent une bonne part du tracé, et chaque station va à la plus proche de celles-là, même à 12 m :
    là où OpenStreetMap fait un crochet pour rejoindre un carrefour, le ruban reste le long de sa rue. Rend aussi la part des stations dont la rue est à sens unique dans la BD TOPO.
    Avec un côté (1 gauche, -1 droite) : seules comptent les chaussées à sens unique qui roulent du bon sens pour ce côté (à droite, le sens du tracé ; à gauche, le sens contraire), jusqu'à 12 m.
    C'est le cas d'un boulevard à deux chaussées dans la BD TOPO, qu'OpenStreetMap trace d'un seul trait : chaque ruban va au bord droit de sa chaussée."""
    a, b = np.searchsorted(CI, [deb[n], deb[n + 1]]); m = deb[n + 1] - deb[n]; ci, ck = CI[a:b] - deb[n], CK[a:b]; F = np.full((m, 2), np.nan); NL = np.full((m, 2), np.nan); w = np.full(m, np.nan); ps = np.zeros(m, int)
    c1 = (np.abs(CP[a:b]) > .9) & (np.sign(CP[a:b]) == -cote) & RS[ck] & (CD[a:b] < 12.) if cote else C1[a:b]
    i1, j1 = np.unique(ci[c1], return_index=True); k1 = ck[c1][j1]; vu = np.zeros(m, bool); vu[i1] = True
    if not len(i1): return F, NL, w, ps, vu, 0.
    ids, nb = np.unique(k1, return_counts=True); dom = ids[nb >= min(4, max(1, int(np.ceil(.3 * m))))]; dom = dom if len(dom) else ids
    sens = {k: (np.sign(CP[a:b][c1][j1][k1 == k].sum()) or 1.) for k in dom}; ok = np.isin(ck, dom) & (c1 if cote else True); i2, j2 = np.unique(ci[ok], return_index=True); j2 = np.flatnonzero(ok)[j2] + a
    F[i2] = CF[j2]; sg = np.array([sens[k] for k in CK[j2]]); NL[i2] = np.c_[-CU[j2, 1], CU[j2, 0]] * sg[:, None]; w[i2] = RW[CK[j2]]; ps[i2] = RP[CK[j2]]; return F, NL, w, ps, vu, float(RS[k1].mean())


# ------------------------------------------------------------------ l'eau, où rien ne se pose ; les tabliers de la maquette, pour compter ce qui passe dessous
tab = json.load(open("app/site/jumeau/tuiles/ile/ile.json"))["tabliers"]; q = [(shapely.Polygon([(a[0], a[1]), (a[2], a[3]), (b[2], b[3]), (b[0], b[1])]), (a[4] + b[4]) / 2) for t in tab for a, b in zip(t, t[1:])]
q = [(g.buffer(.6), z) for g, z in q if g.is_valid and g.area > .05]; PG = np.array([g for g, _ in q]); PZ = np.array([z for _, z in q]); PA = shapely.STRtree(PG)


def tablier(x, y):
    """Vrai là où un tablier de la maquette est au niveau du sol ou à moins de 2,5 m au-dessus : le ruban le heurterait. Une rue qui passe franchement sous un pont est gardée."""
    o = np.zeros(len(x), bool); i, k = PA.query(shapely.points(x, y), predicate="intersects")
    if len(i): u = np.unique(i); z, _ = surface(x[u], y[u]); h = np.full(len(x), np.inf); np.minimum.at(h, i, PZ[k]); o[u] = h[u] - z < 2.5; bilan["points gardés sous un pont de la maquette (plus de 2,5 m au-dessus)"] += int((~o[u]).sum())
    return o


eau = json.load(open("app/site/jumeau/tuiles/ile/eau.json")); EAU = shapely.make_valid(shapely.MultiPolygon([shapely.Polygon(g[0], g[1:]) for h in [eau, *eau["hauts"]] for g in h["polygones"]])); shapely.prepare(EAU)
BA, BG = batiments()

# ------------------------------------------------------------------ les rubans
TALUS = .3                                                         # en travers du ruban, de l'axe à un bord, le sol ne monte ni ne descend de plus de 30 cm (une bordure en fait 12) : au-delà c'est un mur, un quai, un talus
def talus(a, b, c): return (np.abs(a - b) > TALUS) | (np.abs(c - b) > TALUS) | (np.abs(a - c) > TALUS + .1)


PC, km = [], collections.Counter()                                 # les morceaux de ruban : (genre, source, côté, largeur de chaussée, largeur du ruban, nom, précision, points, altitudes, n° du tracé, points sur un trottoir)
for n, (p, t, gs) in enumerate(T):
    s, ab = ST[n]; su = t.get("oneway") in ("yes", "-1", "1", "true") or t.get("junction") == "roundabout"; piste = gs[0][0] == 1; nl, _, mi = NT[n]
    wo, co = (3.5 if su else 6.), 3                                # faute de rue dans la BD TOPO : l'axe d'OpenStreetMap et sa largeur (« width », sinon 3 m par voie, sinon supposée)
    try: wo, co = min(20., max(2.5, float(str(t["width"]).replace(",", ".").split()[0]))), 1
    except (KeyError, ValueError, IndexError):
        try: wo, co = 3. * max(1, int(t["lanes"])), 2
        except (KeyError, ValueError): pass
    OSM = (s, nl * mi[:, None], np.full(len(s), wo), np.zeros(len(s), int), co, wo, np.zeros(len(s), bool))

    def rue(cote=0, B=None):
        """(pied, normale vers la gauche, largeur, niveau, code de la source, largeur médiane, stations sur la chaussée d'un seul côté) de la rue de la BD TOPO qui porte au moins la moitié du tracé,
        ou None ; et la part à sens unique. Avec un côté : la chaussée de ce côté, et là où le boulevard n'a plus qu'une chaussée, celle de B."""
        F, NL, w, ps, vu, uni = rapproche(n, cote); ok = np.isfinite(w)
        if vu.mean() < .5: return None, uni
        wi = np.interp(ab, ab[ok], w[ok])
        if B: k = ~ok & np.isfinite(B[0][:, 0]); F[k], NL[k], wi[k], ps[k] = B[0][k], B[1][k], B[2][k], B[3][k]
        return (F, NL, wi, ps, 0, float(np.median(w[ok])), ok & bool(cote)), uni
    A0, uni = (None, 0.) if piste else rue(); AX = dict.fromkeys((-1, 0, 1), A0 or OSM)
    if A0 and not su and uni > .5:                                 # à double sens dans OpenStreetMap, à sens unique dans la BD TOPO : s'il y a là deux chaussées, chaque côté va sur la sienne, et une voie de bus dans l'axe passe entre les deux
        G_, D_ = rue(1, A0)[0], rue(-1, A0)[0]; AX = {1: G_ or A0, -1: D_ or A0, 0: OSM if G_ and D_ else A0}; bilan["tracés d'un seul trait sur un boulevard à deux chaussées de la BD TOPO"] += bool(G_ and D_)
    K = {(g, c) for g, c, _ in gs}; cot = {c for g, c in K if g in (0, 2)}; LC, DEC = {}, {}      # la place de chaque ruban depuis l'axe de sa chaussée : le couloir, puis la bande contre le bord ; deux rubans d'un même tracé ne se recouvrent pas
    for c in cot:
        w, wm = AX[c][2], AX[c][5]; face = np.hypot(*(AX[c][0] - AX[-c][0]).T) < 1. if -c in cot else np.zeros(len(s), bool); LC[c] = lc = min(3., max(2.4, wm - .4))      # face : l'autre côté de la même chaussée porte aussi un ruban
        w = np.where(face & AX[c][6] & AX[-c][6], w + AX[-c][2], w)                    # là où les deux chaussées d'un boulevard partent du même point de l'axe, elles sont côte à côte : leurs largeurs s'ajoutent
        if (2, c) in K: DEC[2, c] = np.maximum(w / 2 - (BORD[0] + LARG[0] / 2 + .1 if (0, c) in K else .2) - lc / 2, np.where(face, lc / 2 + .05, 0.))
        if (0, c) in K: DEC[0, c] = np.maximum(w / 2 - BORD[0], DEC[2, c] + lc / 2 + .1 + LARG[0] / 2 if (2, c) in K else np.where(face, LARG[0] / 2 + .05, .6))
    for g, c, pr in gs:
        F, NL, w, ps, cs, wm, _ = AX[c]; lr = LARG[g]
        if g == 1:                                                 # piste : sur son tracé, à sa largeur
            cs, wm = 3, 0.
            try: lr, cs = min(4., max(1.2, float(str(t["width"]).replace(",", ".").split()[0]))), 1
            except (KeyError, ValueError, IndexError): pass
            q = s.copy()
        else:
            if g == 3:                                             # voie de bus : dans l'axe de la rue, 3 m par voie
                try: nv = max(1, min(2, int(t["lanes"])))
                except (KeyError, ValueError): nv = 1 if su else 2
                lr = min(3. * nv, max(3., wm - .4)); dec = np.zeros(len(s))
            else:
                lr = LC[c] if g == 2 else lr; dec = c * DEC[g, c]; bilan["rubans qui débordent de plus de 30 cm de la chaussée de la BD TOPO, trop étroite pour ce qu'OpenStreetMap y relève"] += bool(np.median(np.abs(dec) + lr / 2 - w / 2) > .3)
            # du tracé d'OpenStreetMap au bord de la rue : un déplacement par station, lissé pour qu'il n'y ait pas de marche d'un tronçon de rue au suivant
            dp = np.full((len(s), 2), np.nan); k = np.isfinite(F[:, 0]); dp[k] = F[k] + NL[k] * dec[k, None] - s[k]; dp = np.c_[np.interp(ab, ab[k], dp[k, 0]), np.interp(ab, ab[k], dp[k, 1])]
            if len(s) >= 3: dp = uniform_filter1d(median_filter(dp, (5, 1), mode="nearest"), 3, axis=0, mode="nearest")
            q, k = redresse(s + dp); bilan["crochets de carrefour redressés"] += k; tg = NT[n][1]; j = 0
            for i in range(1, len(q)):                             # le ruban ne revient jamais en arrière : un point qui n'avance pas d'au moins 50 cm dans le sens du tracé est confondu avec le précédent
                if (q[i] - q[j]) @ tg[i] < .5 or (q[i] - q[j]) @ (s[i] - s[j]) <= 0: q[i] = q[j]; bilan["points qui revenaient en arrière"] += 1
                else: j = i
        x, y = q.T
        aq = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; bon = np.array([carre(a, b) is not None for a, b in q]) & ((ps == 0) | (g == 1)) & ~shapely.contains_xy(EAU, x, y); bon[bon] = ~tablier(x[bon], y[bon])
        nq = normales(q)[0]; eb = max(lr / 2 - .4, .2)             # un bâtiment : sous l'axe, ou sous le ruban à plus de 40 cm de son bord
        for u_ in (0., eb, -eb): ib, _ = BA.query(shapely.points(q + nq * u_), predicate="intersects"); bon[ib] = False
        for r in np.split(np.arange(len(q)), np.flatnonzero(np.diff(bon.astype(int))) + 1):
            if not bon[r[0]]: km[GN[g] + " : hors carrés, pont, eau, bâtiment"] += float(aq[r[-1]] - aq[r[0]]); continue
            if len(r) < 2 or aq[r[-1]] - aq[r[0]] < 4.: bilan["bouts de moins de 4 m, ou contre un mur"] += 1; continue
            l = shapely.LineString(q[r]).simplify(.08); L = l.length
            for m in range(int(np.ceil(L / 300.))):                # pas d'objet de plus de 300 m
                k = int(np.ceil(L / 300.)); c_ = np.asarray(shapely.ops.substring(l, L * m / k, L * (m + 1) / k).coords); c_ = np.round(stations(c_, PAS)[0], 1); c_ = c_[np.r_[True, np.hypot(*np.diff(c_, axis=0).T) > .05]]
                if len(c_) < 2: continue
                for _ in range(2):                                 # là où le terrain bombe ou se creuse entre deux points : recoupé (jusqu'à 2 m)
                    a_, b_ = c_[:-1], c_[1:]; lg = np.hypot(*(b_ - a_).T); za, _ = surface(*a_.T); zb, _ = surface(*b_.T); ec = np.zeros(len(a_))
                    for u_ in (.25, .5, .75): zm, _ = surface(*(a_ + (b_ - a_) * u_).T); ec = np.maximum(ec, np.maximum(zm - (za + (zb - za) * u_) - .03, (za + (zb - za) * u_) - zm - .10))
                    coupe = (ec > 0) & (lg > 3.9)
                    if not coupe.any(): break
                    bilan["tronçons recoupés là où le terrain bombe"] += int(coupe.sum())
                    o_ = [c_[:1]]
                    for j_ in range(len(a_)): o_.append(np.round((a_[j_] + b_[j_]) / 2, 1)[None]) if coupe[j_] else None; o_.append(b_[j_][None])
                    c_ = np.concatenate(o_)
                nc, _, mc = normales(c_); ed = nc * (lr / 2 * mc)[:, None]; zc, trc = surface(*c_.T); zl, _ = surface(*(c_ + ed).T); zr, _ = surface(*(c_ - ed).T)
                z = zc + np.clip(np.fmax(zl, zr) - .02 - zc, 0, .05) + MARGE[g]              # le bord le plus haut reste couvert, sans grimper sur une bordure
                cm = (c_[:-1] + c_[1:]) / 2; em = (ed[:-1] + ed[1:]) / 2; zm, _ = surface(*cm.T); zlm, _ = surface(*(cm + em).T); zrm, _ = surface(*(cm - em).T); mur = talus(zl, zc, zr)
                casse = (np.abs(zm - (zc[:-1] + zc[1:]) / 2) > .4) | mur[:-1] | mur[1:] | talus(zlm, zm, zrm) | (np.abs(np.diff(z)) > .2 * np.maximum(np.hypot(*np.diff(c_, axis=0).T), .5))      # un mur, une trémie, un quai, un talus, une marche de plus de 20 % : le ruban s'arrête plutôt que de plonger ou de flotter
                for v_ in np.split(np.arange(len(c_)), np.flatnonzero(casse) + 1):
                    if len(v_) < 2 or np.hypot(*np.diff(c_[v_], axis=0).T).sum() < 4.: bilan["bouts de moins de 4 m, ou contre un mur"] += 1; continue
                    PC.append((g, cs, c, wm, lr, t.get("name") or "", pr, c_[v_], z[v_], n, trc[v_]))

# ------------------------------------------------------------------ les doubles d'un tracé à l'autre, et les rubans de bus qui se touchent
# Deux tracés d'OpenStreetMap peuvent mener au même bord de la même rue (deux voies qui se séparent autour d'un îlot, rapprochées du même axe de la BD TOPO). Là où deux rubans de même famille
# (bandes ; pistes ; couloirs et voies de bus) se suivent sur 4 m ou plus, leurs axes à moins d'une demi-largeur l'un de l'autre, le second est coupé.
# Deux rubans de bus qui se croisent ou se chevauchent sans être des doubles prennent des hauteurs différentes (1 cm d'écart) : sinon le liseré blanc de l'un scintille sur le brun de l'autre.
DL = np.array([shapely.LineString(q[7]) for q in PC]); DA = shapely.STRtree(DL); vit = [np.ones(len(q[7]) - 1, bool) for q in PC]; FAM = (0, 1, 2, 2); niv = np.zeros(len(PC), int); VO = collections.defaultdict(set)
reste = lambda i: shapely.MultiLineString([PC[i][7][k:k + 2] for k in np.flatnonzero(vit[i])])
for i, a in enumerate(PC):
    if not vit[i].any(): continue
    li = reste(i); Li = DL[i].length; pris = {niv[h] for h in VO[i]}; niv[i] = next((k for k in range(3) if k not in pris), 0); bilan["rubans de bus qui se touchent, relevés de 1 ou 2 cm"] += bool(niv[i])
    for j in DA.query(DL[i], predicate="dwithin", distance=a[4] / 2 + 3.5):
        b = PC[j]
        if j <= i or FAM[a[0]] != FAM[b[0]] or not vit[j].any(): continue
        if a[9] != b[9]:
            db = np.diff(b[7], axis=0); P = shapely.points((b[7][:-1] + b[7][1:]) / 2); k = np.flatnonzero(shapely.distance(P, li) < min(a[4], b[4]) / 2)
            if len(k):
                sa = shapely.line_locate_point(DL[i], P[k]); da = shapely.get_coordinates(shapely.line_interpolate_point(DL[i], np.minimum(sa + .5, Li))) - shapely.get_coordinates(shapely.line_interpolate_point(DL[i], np.maximum(sa - .5, 0.)))
                k = k[np.abs((da * db[k]).sum(1)) > .9 * np.hypot(*da.T) * np.hypot(*db[k].T)]; lg = np.hypot(*db.T); v = np.ones(len(db), bool); v[k] = False
                for r in np.split(np.arange(len(v)), np.flatnonzero(np.diff(v.astype(int))) + 1):
                    if not v[r[0]] and lg[r].sum() >= 4.: vit[j][r] = False
        if FAM[a[0]] == 2 and (a[9], a[2], a[0]) != (b[9], b[2], b[0]) and vit[j].any() and reste(j).distance(li) < (a[4] + b[4]) / 2 - .02: VO[j].add(i)

out, noms, src, tri = [], {}, collections.Counter(), 0
for (g, cs, c, wm, lr, nom, pr, xy_, z_, _, tr_), v, n_ in zip(PC, vit, niv.tolist()):
    lg = np.hypot(*np.diff(xy_, axis=0).T); G = GN[g]
    for r in np.split(np.arange(len(v)), np.flatnonzero(np.diff(v.astype(int))) + 1):
        lm = float(lg[r].sum()); v_ = np.r_[r, r[-1] + 1]
        if not v[r[0]]: km[G + " : en double d'un autre ruban"] += lm; continue
        if lm < 4.: bilan["bouts de moins de 4 m, ou contre un mur"] += 1; continue
        X = np.round(xy_[v_] * 10).astype(int); Z = np.round(z_[v_] * 100).astype(int) + n_; pts = np.c_[X, Z]; pts[1:] -= pts[:-1].copy(); pts[2:] -= pts[1:-1].copy()      # écarts d'écarts : sur une rue droite et régulière, presque que des zéros
        out.append([g, cs, c, round(wm * 10), round(lr * 10), round(lm), noms.setdefault(nom, len(noms)) if nom else -1, pr, *pts.ravel().tolist()])
        bilan[G] += 1; km[G + ", m"] += lm; src[G, cs] += 1; tri += 2 * (len(v_) - 1) * (1 if g < 2 else 2 if g == 2 else 3); bilan[G + " : points sur un trottoir de la page"] += int(tr_[v_].sum()); bilan[G + " : points"] += len(v_)

N = [""] * len(noms)
for a, b in noms.items(): N[b] = a
S_ = ["BD TOPO", "width d'OpenStreetMap", "3 m par voie (lanes)", "supposée"]
ecrit("marquage", {"n": N, "r": out}, f"· {len(out)} rubans · {tri} triangles")
print("rubans :", {k: bilan[k] for k in GN}, "· longueurs (m) :", {k: round(km[k + ", m"]) for k in GN}, "· points :", {k: bilan[k + " : points"] for k in GN}, "dont sur un trottoir de la page :", {k: bilan[k + " : points sur un trottoir de la page"] for k in GN})
print("largeur de chaussée (pour une piste : du ruban) :", {f"{g} : {S_[c]}": v for (g, c), v in sorted(src.items())})
print("écartés, en mètres de ruban :", {k: round(v) for k, v in sorted(km.items()) if ", m" not in k})
print("écartés et retouches :", {k: int(v) for k, v in bilan.items() if k not in GN and " : points" not in k})

if len(sys.argv) > 4 and sys.argv[1] == "photo":                   # contrôle : les rubans sur la photo aérienne de l'IGN
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from PIL import Image
    cx, cy, r = map(float, sys.argv[2:5]); c = carre(cx, cy); b = CADRES[c]; im = np.asarray(Image.open(f"{D}{c}_sol/rvb.png").convert("RGB")); ext = (b[0] - 50 - O[0], b[2] + 50 - O[0], b[1] - 50 - O[1], b[3] + 50 - O[1])
    fig, ax = plt.subplots(1, 2, figsize=(16, 8), dpi=110)
    for a in ax: a.imshow(im, extent=ext); a.set_xlim(cx - r, cx + r); a.set_ylim(cy - r, cy + r); a.axis("off")
    for q in out:
        p = np.array(q[8:]).reshape(-1, 3); p[1:] = np.cumsum(p[1:], axis=0); p = np.cumsum(p, axis=0)[:, :2] / 10.
        if np.abs(p - (cx, cy)).min() > r: continue
        nl, _, mi = normales(p); h = q[4] / 20.; ax[1].fill(*np.r_[p + nl * (h * mi)[:, None], (p - nl * (h * mi)[:, None])[::-1]].T, color=[(.3, .9, .3), (.1, .7, .5), (.95, .6, .1), (.95, .3, .1)][q[0]], alpha=.55, lw=0)
    ax[0].set_title("photo aérienne"); ax[1].set_title("rubans : vert bande, vert-bleu piste, orange couloir, rouge voie de bus"); fig.savefig(W + "ajouts/marquage_photo.png", bbox_inches="tight"); print(W + "ajouts/marquage_photo.png")
