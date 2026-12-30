"""Chantier : les grues de chantier (grues à tour) présentes le jour du vol du LiDAR HD de l'IGN — travail n° 193 de docs/JUMEAU.md.
    .venv/bin/python -I app/scripts/ajouts/grues.py                écrit app/site/jumeau/couches/ajouts/grues.json
    .venv/bin/python -I app/scripts/ajouts/grues.py corrige        n'applique que la correction du nouvel hôpital au fichier déjà écrit (les nuages de points de 2024 ne sont plus tous là)
    .venv/bin/python -I app/scripts/ajouts/grues.py planches       écrit aussi les planches de contrôle data/jumeau/objets/ajouts/grues_pl*.png (coupe et plan de chaque candidat)
Aucun relevé ne liste ces grues : elles sont cherchées dans le nuage de points lui-même.
1. Les points « en l'air » de tous les carrés livrés : ceux de nuage(carré) à plus de 12 m du sol et à plus de 3,5 m au-dessus du MNS (le MNS garde des morceaux de grue : ces points-là sont perdus ici, et retrouvés à l'étape 3 dans les .las),
   et les points que l'IGN a classés « végétation » dans les .las, sans rien 3 à 10 m dessous : une grue sur deux a son fût ou un bout de flèche classé arbre, donc absent de nuage().
   Ces points de végétation sont gardés dans data/jumeau/objets/ajouts/grues_veg.npz (fichier de travail de 40 Mo, refait s'il manque : une minute de plus).
2. Dans chaque paquet de points voisins, les droites horizontales : au moins 16 m de long, moins de 1,3 m de part et d'autre de l'axe, à altitude constante (l'altitude NGF, pas la hauteur : le sol d'un chantier est creusé).
3. Une droite est une flèche de grue si elle a l'épaisseur d'un treillis (ni câble, ni bord de toit), s'il n'y a rien juste dessous ni à côté à la même altitude sur presque toute sa longueur
   (ni façade, ni toit, ni rangée d'arbres), et si elle passe à 20 m du sol ou plus. L'examen se fait sur tous les points des .las, toutes classes.
4. La flèche est le grand côté, la contre-flèche le petit. Son axe est ajusté sur ses points : c'est lui qui donne la direction, et le fût est dans cet axe (la flèche tourne autour du fût).
5. Le fût : là où la flèche porte sa tourelle (points plus larges que le treillis, ou pendus dessous), puis, sous cet endroit, ce qui est vertical dans le .las. Du ciel, le LiDAR voit une, deux ou quatre faces du treillis :
   un carré est ajusté sur ces points (carre_du_fut), ce qui donne la place du fût le long de l'axe, son côté et son orientation. Contrôle : le centre de ce carré doit tomber dans l'axe de la flèche, trouvé à part
   (à moins de 0,4 m, sur 50 points au moins ; sinon le côté est dit supposé). Quand le LiDAR n'a pas vu le fût (un treillis sous sa propre flèche se voit mal du ciel), il est posé dans l'axe, sous la tourelle, et le fichier le dit (s = 0).
6. Hauteur du dessous de la flèche près du fût, épaisseur près du fût et au bout, relèvement du bout (une flèche à vide est cintrée vers le haut), sommet (pointe de la tourelle), portée, contre-flèche et direction sont mesurés.
   Le côté de la cabine est lu quand il est net (au moins 10 points d'un côté de la tourelle et trois fois moins de l'autre).
Écartés : les deux grues Titan et ce qui est déjà dans data/jumeau/objets/hauts.json (Grue noire, mâts), les morceaux d'une flèche déjà comptée,
une grue vue deux fois (la flèche a tourné entre deux passages de l'avion : on garde le passage le plus net).
Non cherchés : les grues de moins de 20 m sous flèche (à cette hauteur, garde-corps, échafaudages et portiques donnent les mêmes droites), les grues à flèche relevable et les grues mobiles (flèche en pente).
Une ligne du fichier : [x, y, altitude du pied, cap de la flèche en degrés (0 = vers l'est, sens inverse des aiguilles), hauteur du dessous de la flèche près du fût, épaisseur de la flèche au fût, épaisseur au bout,
    portée, contre-flèche, hauteur du sommet, côté du fût, s, t, angle du fût, relèvement, cabine]      hauteurs au-dessus du pied, en mètres
    s : 1 fût vu au LiDAR, place, côté et orientation mesurés ; 2 fût vu, place mesurée mais côté supposé (le carré trouvé n'a pas la taille d'un fût ou ne tombe pas dans l'axe) ; 0 fût non vu, posé sous la tourelle, côté supposé
        côté supposé : 2 m, ou 1,6 m pour une flèche de moins de 40 m
    t : 1 si la grue a été vue deux fois, la flèche tournée de quelques degrés entre deux passages de l'avion
    angle du fût : celui de ses faces par rapport à la flèche, de 0 à 89° dans le sens inverse des aiguilles (0 quand il n'est pas mesuré)
    relèvement : de combien le dessous de la flèche est plus haut au bout que près du fût
    cabine : 1 à gauche de la flèche (en regardant vers son bout), -1 à droite, 0 côté non vu.
    un 17e nombre, 1 : grue du nouvel hôpital déplacée (voir hopital())."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *; from preparer import releve
TR = "data/jumeau/objets/ajouts/"; TITAN = [(-579, -666), (-227, -32)]; CL = (1, 3, 4, 5, 6, 64, 67); _t = {}


def _las(n, mini=3.):
    """Les points hors sol du carré n, lus dans son .las, toutes classes : x, y (repère de la page), z (NGF), h (au-dessus du sol), k (classe)."""
    import laspy, rasterio
    if not os.path.exists(releve(D + n + ".las")): return tuple(np.zeros(0, "f4") for _ in range(5))      # commune publiée, nuage rangé (communes.py range)
    b = CADRES[n]; L = laspy.read(releve(D + n + ".las")); K = np.asarray(L.classification); k = np.isin(K, CL); X, Y, Z, K = np.asarray(L.x)[k], np.asarray(L.y)[k], np.asarray(L.z)[k], K[k]
    k = (X >= b[0]) & (X < b[2]) & (Y >= b[1]) & (Y < b[3]); X, Y, Z, K = X[k], Y[k], Z[k], K[k]
    with rasterio.open(D + "MNT_nantes.tif") as r: w = rasterio.windows.from_bounds(*b, r.transform); a = r.read(1, window=w); t = r.window_transform(w)
    i = np.clip(((X - t.c) / t.a).astype(int), 0, a.shape[1] - 1); j = np.clip(((Y - t.f) / t.e).astype(int), 0, a.shape[0] - 1); h = Z - a[j, i]; k = (h > mini) & (h < 119)
    return (X[k] - O[0]).astype("f4"), (Y[k] - O[1]).astype("f4"), Z[k].astype("f4"), h[k].astype("f4"), K[k]


def _veg(n):
    """Les points classés végétation du carré n, à plus de 14 m du sol, sans aucun point 3 à 10 m dessous dans leur colonne de 1 m : ni un houppier, ni un tronc."""
    x, y, z, h, k = _las(n, 2.); b = CADRES[n]; i = np.clip((x + O[0] - b[0]).astype(int), 0, 499); j = np.clip((y + O[1] - b[1]).astype(int), 0, 499); l = h.astype(int)
    V = np.zeros((500, 500, 121), bool); V[i, j, l] = True; cs = np.cumsum(V, 2, dtype=np.int16); del V
    m = (cs[i, j, np.maximum(l - 3, 0)] - cs[i, j, np.maximum(l - 10, 0)] == 0) & (h > 14) & np.isin(k, (3, 4, 5)); return np.c_[x[m], y[m], z[m], h[m]]


def vegetation():
    f = TR + "grues_veg.npz"
    if not os.path.exists(f) or "p" not in np.load(f).files:
        import concurrent.futures as cf
        os.makedirs(TR, exist_ok=True)
        with cf.ProcessPoolExecutor(4) as ex: P = np.concatenate(list(ex.map(_veg, LIVRES)))
        np.savez_compressed(f, p=P.astype("f4"))
    return np.load(f)["p"].astype(float)


def en_l_air():
    """Les points en l'air de tous les carrés : [x, y, z, h]."""
    import rasterio
    mns = rasterio.open(D + "MNS_nantes.tif"); T = mns.transform; P = [vegetation()]; nv = len(P[0])
    for n in LIVRES:
        N = nuage(n); k = np.isin(N["k"], (1, 6, 64, 67)) & (N["h"] > 12); x, y, z, h = N["x"][k], N["y"][k], N["z"][k], N["h"][k]
        if not len(x): continue
        b = CADRES[n]; w = rasterio.windows.from_bounds(*b, T); a = mns.read(1, window=w); t = mns.window_transform(w)
        i = np.clip(((x + O[0] - t.c) / t.a).astype(int), 0, a.shape[1] - 1); j = np.clip(((y + O[1] - t.f) / t.e).astype(int), 0, a.shape[0] - 1); m = z - a[j, i] > 3.5; P.append(np.c_[x[m], y[m], z[m], h[m]])
    P = np.concatenate(P); return P, nv


def paquets(P, mini=40):
    """Les paquets de points voisins (cases de 1 m qui se touchent à 2 m près, dans les trois directions)."""
    import scipy.spatial as sp, scipy.sparse as ss
    from scipy.sparse.csgraph import connected_components
    V, inv = np.unique(np.floor(P[:, :3]).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); pa = sp.cKDTree(V).query_pairs(2.01, output_type="ndarray")
    nb, lab = connected_components(ss.coo_matrix((np.ones(len(pa)), (pa[:, 0], pa[:, 1])), shape=(len(V), len(V))), directed=False); L = lab[inv]; o = np.argsort(L, kind="stable")
    return [Q for Q in np.split(P[o], np.flatnonzero(np.diff(L[o])) + 1) if len(Q) >= mini and max(np.ptp(Q[:, 0]), np.ptp(Q[:, 1])) >= 12]


def _droite(Q):
    """La plus longue droite horizontale d'un paquet : tranche de 2,5 m d'altitude, points à moins de 1,3 m de l'axe, suite de cases de 2 m sans trou de plus d'une case."""
    best = None
    for z0 in np.arange(Q[:, 2].min(), Q[:, 2].max() + .5, .5):
        m = (Q[:, 2] >= z0) & (Q[:, 2] < z0 + 2.5)
        if m.sum() < 30: continue
        p = Q[m, :2]; c = np.median(p, 0); bon = True
        for _ in range(4):
            a = np.linalg.svd(p - c, full_matrices=False)[2][0]; ok = np.abs((p - c) @ np.array([-a[1], a[0]])) < 1.3
            if ok.sum() < 25: bon = False; break
            p = p[ok]; c = p.mean(0)
        if not bon: continue
        b = np.unique(np.floor((p - c) @ a / 2).astype(int)); r = max(np.split(b, np.flatnonzero(np.diff(b) > 2) + 1), key=len); lon = (r[-1] - r[0] + 1) * 2.
        if best is None or lon > best[0]: best = (lon, z0, c, a, r[0] * 2., r[-1] * 2. + 2.)
    return best


def droites(Q, mini=16.):
    """Toutes les droites horizontales d'un paquet, de la plus longue à la plus courte (deux flèches qui se croisent sont dans le même paquet)."""
    out = []
    for _ in range(8):
        if len(Q) < 30: break
        b = _droite(Q)
        if b is None or b[0] < mini: break
        lon, z0, c, a, t0, t1 = b; t = (Q[:, :2] - c) @ a; w = (Q[:, :2] - c) @ np.array([-a[1], a[0]]); m = (t >= t0) & (t <= t1) & (np.abs(w) < 1.6) & (Q[:, 2] > z0 - 1.5) & (Q[:, 2] < z0 + 4.); J = Q[m]
        pf = np.polyfit(t[m], J[:, 2], 1); res = J[:, 2] - np.polyval(pf, t[m])
        if a[0] < 0: a = -a; t0, t1 = -t1, -t0
        out.append(dict(c=c + a * (t0 + t1) / 2, a=a, L=float(t1 - t0), zj=float(np.median(J[:, 2])), zb=float(np.percentile(J[:, 2], 4)), pente=float(pf[0]), ep=float(np.percentile(res, 96) - np.percentile(res, 4)), lar=float(np.percentile(np.abs(w[m]), 90)), n=int(m.sum())))
        Q = Q[~((np.abs(t - (t0 + t1) / 2) <= (t1 - t0) / 2 + 1) & (np.abs(w) < 2.) & (Q[:, 2] > z0 - 2.5) & (Q[:, 2] < z0 + 5.))]
    return out


def autour(c, r):
    """Tous les points hors sol des .las à moins de r du point (carré de côté 2 r) : colonnes x, y, z, h, k."""
    Q = [np.zeros((0, 5))]
    for n in LIVRES:
        b = CADRES[n]
        if b[0] - O[0] > c[0] + r or b[2] - O[0] < c[0] - r or b[1] - O[1] > c[1] + r or b[3] - O[1] < c[1] - r: continue
        if n not in _t: _t[n] = np.c_[_las(n)]
        T = _t[n]; Q.append(T[(np.abs(T[:, 0] - c[0]) < r) & (np.abs(T[:, 1] - c[1]) < r)])
    return np.concatenate(Q)


def suite(t, depart, sens, trou=4.):
    """Jusqu'où les points se suivent le long de l'axe à partir de `depart`, dans le sens donné, sans trou de plus de `trou` mètres."""
    u = np.sort(sens * (t - depart)); u = u[u >= -1.]
    if not len(u) or u[0] > trou: return 0.
    k = np.flatnonzero(np.diff(u) > trou); return float(u[k[0]] if len(k) else u[-1])


def examine(q):
    """Complète une droite : ses deux bouts, rien dessous, rien à côté, la tourelle, le fût. Travaille sur tous les points des .las autour de la droite."""
    c, a, zj, zb = q["c"], q["a"], q["zj"], q["zb"]; Q = autour(c, q["L"] / 2 + 75); x, y, z = Q[:, 0] - c[0], Q[:, 1] - c[1], Q[:, 2]; t = x * a[0] + y * a[1]; w = -x * a[1] + y * a[0]
    fl = (np.abs(w) < 1.3) & (z > zb - .6) & (z < zj + 3.5); e1, e0 = suite(t[fl], 0., 1, 6.), suite(t[fl], 0., -1, 6.)      # la droite entière : nuage() a perdu ce que l'IGN classe bâtiment au-dessus d'une emprise
    c = q["c"] = c + a * (e1 - e0) / 2; t = t - (e1 - e0) / 2; L = q["L"] = max(q["L"], e0 + e1); q["nj"] = int((fl & (np.abs(t) < L / 2)).sum()); B = np.arange(-L / 2, L / 2, 2.); dans = np.abs(t) < L / 2
    def part(m): return float(np.mean(np.bincount(np.clip(((t[m] + L / 2) / 2).astype(int), 0, len(B) - 1), minlength=len(B)) > 1)) if m.any() else 0.
    q["sous"] = part(dans & (np.abs(w) < 1.3) & (z > zb - 7) & (z < zb - 2.5))                    # une façade, un mur de verre
    m = dans & (np.abs(w) > 2.5) & (np.abs(w) < 8) & (z > zb - 1.5) & (z < zj + 3); q["cote"] = part(m)      # un toit, une rangée d'arbres
    if q["cote"] > .3 and m.sum() > 40:      # … ou la même flèche vue une seconde fois, tournée : une autre droite mince, qu'on ne compte pas
        p = np.c_[t[m], w[m]]; g = np.median(p, 0)
        for _ in range(3):
            d = np.linalg.svd(p - g, full_matrices=False)[2][0]; r = (p - g) @ np.array([-d[1], d[0]]); k = np.abs(r) < 1.5
            if k.sum() < 20: break
            p = p[k]; g = p.mean(0)
        r = np.abs((np.c_[t, w] - g) @ np.array([-d[1], d[0]])); c2 = part(m & (r > 1.6))
        if c2 < .15 and np.ptp((p - g) @ d) > 12: q["cote"] = c2; q["tournee"] = 1
    # la tourelle : ce qui dépasse du treillis sur les côtés, ou pend dessous, mètre par mètre le long de l'axe
    m = (np.abs(t) < L / 2 + 3) & (np.abs(w) < 4.5) & (z > zb - 7) & (z < zj + 12) & (((np.abs(w) > 1.4) & (z > zb - 1)) | ((z < zb - 1.) & (np.abs(w) < 2.6))); b = np.arange(-L / 2 - 3, L / 2 + 3.01, 1.); tm = None; wm = 0.
    if m.sum() >= 12:
        H = np.convolve(np.histogram(t[m], b)[0], [1, 1, 1], "same"); i = int(np.argmax(H)); q["tour"] = float(H[i]); tm = float(b[i] + .5); mm = m & (np.abs(t - tm) < 2.5); wm = float(np.clip(np.median(w[mm]), -1., 1.)) if mm.sum() > 5 else 0.
    else: q["tour"] = 0.
    def colonne(tc, wc, r=2.6):      # la part des tranches de 2 m occupées entre 5 m au-dessus du sol et le dessous de la flèche
        mm = (np.hypot(t - tc, w - wc) < r) & (z < zb - 3.5)
        if mm.sum() < 12: return 0., None
        bas = float(sol(c[0] + a[0] * tc - a[1] * wc, c[1] + a[1] * tc + a[0] * wc)[0]); zz = z[mm]; return float(min(1., len(np.unique(((zz[zz > bas + 5] - bas - 5) / 2).astype(int))) / max(1, int((zb - 3.5 - bas - 5) / 2)))), mm
    occ, mm = colonne(tm, wm) if tm is not None else (0., None)
    if occ < .5:      # pas de colonne sous la tourelle : la meilleure le long de l'axe, si elle n'est pas faite que de points « bâtiment » (un mur)
        for u in np.arange(-L / 2 - 2, L / 2 + 2.01, 1.):
            o2, m2 = colonne(u, 0.)
            if o2 > max(occ, .69) and (m2 & (Q[:, 4] != 6)).sum() > .4 * m2.sum(): occ, mm, tm, wm = o2, m2, float(u), 0.
    q["occ"] = occ
    if tm is None: q["vu"] = 0; return q
    av, ar = suite(t[fl], tm, 1), suite(t[fl], tm, -1)      # le grand côté est la flèche
    if av < ar: q["a"] = a = -a; t, w, tm = -t, -w, -tm; av, ar = ar, av
    # l'axe de la flèche, ajusté sur ses points : le fût d'une grue à tour est dans cet axe (la flèche tourne autour de lui)
    al, be = axe(t, w, z, zb, zj, tm + 4, tm + av - .5); n = np.array([-a[1], a[0]]); c = q["c"] = c + al * n; a = q["a"] = (a + be * n) / np.hypot(1., be)
    x, y = Q[:, 0] - c[0], Q[:, 1] - c[1]; t = x * a[0] + y * a[1]; w = -x * a[1] + y * a[0]; fl = (np.abs(w) < 1.3) & (z > zb - .6) & (z < zj + 3.5)
    r = carre_du_fut(t, w, z, tm, float(sol(c[0] + a[0] * tm, c[1] + a[1] * tm)[0]) + 5., zb - 4.5); q["vu"] = int(r is not None and r["n"] >= 30 and r["occ"] >= .5); q["lf"] = q["af"] = 0.
    if q["vu"]:      # côté et orientation ne sont dits mesurés que si le carré trouvé a la taille d'un fût, tient sur 50 points au moins et tombe à moins de 0,4 m de l'axe de la flèche (contrôle indépendant)
        tm = r["tc"]; q["lf0"], q["ecart"], q["nf"] = r["s"], r["wc"], r["n"]
        if 1.1 <= r["s"] <= 2.6 and abs(r["wc"]) <= .4 and r["n"] >= 50: q["lf"], q["af"] = r["s"], r["th"]
    av, ar = suite(t[fl], tm, 1), suite(t[fl], tm, -1); q["tm"], q["av"], q["ar"] = tm, av, ar; fx, fy = c + a * tm; q["f"] = (float(fx), float(fy)); q["sol"] = float(sol(fx, fy)[0])
    m = (np.hypot(t - tm, w) < 3.) & (z < zj + 14) & (z > zb); q["zs"] = float(np.percentile(z[m], 99.5)) if m.sum() > 10 else zj + 1.
    m = (np.abs(t - tm) < 4.5) & (np.abs(w) > 1.3) & (np.abs(w) < 4.) & (z > zb - 3.5) & (z < zb + 1.); g, d = int((m & (w > 0)).sum()), int((m & (w < 0)).sum()); q["cab"] = (g, d)      # la cabine : de quel côté de la flèche (gauche, droite)
    m = fl & (t > tm + 4) & (t < tm + av); q["rel"] = 0.
    if m.sum() > 60:      # le dessous de la flèche près du fût, son épaisseur près du fût et au bout (une flèche s'amincit vers sa pointe), et de combien son bout est relevé (une flèche à vide est cintrée vers le haut)
        m0 = m & (t < tm + 4 + av / 3); m1 = m & (t > tm + av * 2 / 3); q["zb"] = float(np.percentile(z[m0 if m0.sum() > 15 else m], 4))
        q["ep0"] = float(np.clip(np.percentile(z[m0], 97) - q["zb"], 1., 3.2)) if m0.sum() > 15 else q["ep"]; q["ep1"] = q["ep0"]
        if m1.sum() > 15: b1 = float(np.percentile(z[m1], 4)); q["rel"] = float(np.clip(b1 - q["zb"], -1., 3.)) if m0.sum() > 15 else 0.; q["ep1"] = float(np.clip(np.percentile(z[m1], 97) - b1, .8, q["ep0"]))
    else: q["ep0"] = q["ep1"] = float(np.clip(q["ep"], 1., 3.))
    return q


def axe(t, w, z, zb, zj, t0, t1):
    """L'axe de la flèche entre t0 et t1, dans le repère de la droite : w = al + be t, ajusté sur ses points en écartant à chaque tour ce qui s'en éloigne de plus de 1,1 m (la cabine, une seconde image de la flèche)."""
    m = (t > t0) & (t < t1) & (np.abs(w) < 4.) & (z > zb - .6) & (z < zj + 3.5); T, Wd = t[m], w[m]; k = np.abs(Wd) < 1.3
    if k.sum() < 40 or np.ptp(T[k]) < 10: return 0., 0.
    al, be = float(np.median(Wd[k])), 0.
    for _ in range(4):
        k = np.abs(Wd - al - be * T) < 1.1
        if k.sum() < 40 or np.ptp(T[k]) < 10: break
        be, al = (float(v) for v in np.polyfit(T[k], Wd[k], 1))
    return al, be


def carre_du_fut(t, w, z, t0, bas, haut, C=.4):
    """Le carré du fût, cherché dans l'axe de la flèche (w = 0) autour de t0, entre les altitudes bas et haut.
    1. Ce qui est vertical : les cases de 0,4 m touchées à beaucoup de hauteurs différentes, au moins trois et la moitié de ce que touchent les cases les plus pleines (un plancher, un échafaudage d'un étage n'en touchent qu'une ou deux).
    2. Le long de l'axe, la fenêtre de 2,8 m qui en contient le plus.
    3. L'orientation du carré : celle où les points se rangent le mieux sur des droites (du ciel, le LiDAR voit une, deux ou quatre faces du treillis : un trait, un L ou un carré).
       Le plus petit rectangle ne convient pas : pour un L, il hésite entre le carré et sa diagonale.
    4. Le côté : la plus grande étendue ; le carré est complété du côté de l'axe de la flèche quand une seule face ou un L incomplet se voit.
    5. Quand deux faces ou plus se voient, le carré est resserré sur elles : le côté et le centre qui mettent 80 % des points au plus près de son pourtour (les points parasites d'un seul côté ne comptent plus).
       Les côtés trouvés se rangent alors autour de 1,5 à 1,6 m et de 1,8 à 2 m, à 0,2 m près : c'est pourquoi la fiche dit « environ ».
    Rend le centre (tc le long de l'axe, wc en travers : l'écart à l'axe, qui doit rester petit), le côté s, l'angle th du carré par rapport à la flèche (0 à 90°), le nombre de points n et la part des hauteurs occupées occ."""
    m = (np.abs(t - t0) < 4.8) & (np.abs(w) < 2.4) & (z > bas) & (z < haut)
    if m.sum() < 25 or haut - bas < 8: return None
    T, Wd, Z = t[m] - t0, w[m], z[m]; nt = max(4, int((haut - bas) / 2.5)); i = ((T + 4.8) / C).astype(int); j = ((Wd + 2.4) / C).astype(int); l = np.clip(((Z - bas) / (haut - bas) * nt).astype(int), 0, nt - 1)
    occ = np.zeros((int(9.6 / C) + 1, int(4.8 / C) + 1, nt), bool); occ[i, j, l] = True; n = occ.sum(2); seuil = max(3, .5 * np.percentile(n[n > 0], 95))
    if n.max() < seuil: return None
    bon = n >= seuil; k = int(round(2.8 / C)); i0 = int(np.argmax(np.convolve((n * bon).sum(1), np.ones(k), "valid"))); g = bon[i, j] & (i >= i0 - 1) & (i <= i0 + k)
    if g.sum() < 20: return None
    P = np.c_[T[g], Wd[g]]; P0 = P - np.median(P, 0); best = None
    for th in np.radians(np.arange(0., 90., 2.)):
        U, V = np.array([np.cos(th), np.sin(th)]), np.array([-np.sin(th), np.cos(th)]); sc = sum((np.bincount(((P0 @ D + 6.) / .15).astype(int)) ** 2).sum() for D in (U, V))
        if best is None or sc > best[0]: best = (sc, th)
    th = best[1]; U, V = np.array([np.cos(th), np.sin(th)]), np.array([-np.sin(th), np.cos(th)]); a0, a1 = np.percentile(P @ U, [2, 98]); b0, b1 = np.percentile(P @ V, [2, 98])
    if b1 - b0 > a1 - a0: U, V, a0, a1, b0, b1 = V, -U, b0, b1, -a1, -a0      # U : le long du grand côté
    s = a1 - a0; pc = min(((a0 + a1) / 2 * U + cv * V for cv in (b0 + s / 2, b1 - s / 2)), key=lambda p: abs(p[1]))
    if b1 - b0 > .6 * s:      # deux faces ou plus : le carré est resserré sur elles (côté et centre qui mettent 80 % des points au plus près de son pourtour), ce qui écarte les points parasites d'un seul côté
        u, v = (P - pc) @ U, (P - pc) @ V; best = None
        for s2 in np.arange(max(1.1, s - .7), s + .21, .05):
            for du in np.arange(-.5, .51, .1):
                for dv in np.arange(-.5, .51, .1):
                    x, y = np.abs(u - du), np.abs(v - dv); h = s2 / 2; e = np.percentile(np.where((x <= h) & (y <= h), np.minimum(h - x, h - y), np.hypot(np.maximum(x - h, 0), np.maximum(y - h, 0))), 80)
                    if best is None or e < best[0] - 1e-9: best = (e, s2, du, dv)
        s = float(best[1]); pc = pc + best[2] * U + best[3] * V
    return dict(tc=float(pc[0] + t0), wc=float(pc[1]), s=float(s), b=float(b1 - b0), th=float(np.degrees(np.arctan2(U[1], U[0])) % 90), n=int(g.sum()), occ=float(len(np.unique(l[g])) / nt))


def planches(C, pre):
    """Planches de contrôle : pour chaque candidat, la coupe le long de l'axe (toutes classes : bleu non classé, vert végétation, rose bâtiment) et le plan à hauteur de flèche."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    for p0 in range(0, len(C), 12):
        fig = plt.figure(figsize=(24, 15), dpi=68); gs = fig.add_gridspec(6, 4, height_ratios=[3, 1] * 3, hspace=.25, wspace=.12)
        for i, q in enumerate(C[p0:p0 + 12]):
            c, a, L = q["c"], q["a"], q["L"]; R = L / 2 + 14; Q = autour(c, R); x, y, z, k = Q[:, 0] - c[0], Q[:, 1] - c[1], Q[:, 2], Q[:, 4]; t = x * a[0] + y * a[1]; w = -x * a[1] + y * a[0]; s0 = q.get("sol", float(sol(*c)[0]))
            ax = fig.add_subplot(gs[2 * (i // 4), i % 4]); m = np.abs(w) < 2.6; ax.scatter(t[m], z[m] - s0, s=1.2, c=np.where(k[m] == 6, "salmon", np.where((k[m] >= 3) & (k[m] <= 5), "green", "navy"))); ax.set_xlim(-R, R); ax.set_ylim(-3, max(q["zj"] - s0 + 14, 30)); ax.grid(alpha=.3); ax.tick_params(labelsize=7)
            ax.set_title("%d (%.0f, %.0f) L %.0f h %.0f ép %.1f lar %.2f sous %.2f côté %.2f tour %.0f occ %.2f %s" % (p0 + i, *c, L, q["zj"] - s0, q["ep"], q["lar"], q["sous"], q["cote"], q["tour"], q["occ"], q.get("avis", "")), fontsize=7.5)
            if "tm" in q: ax.axvline(q["tm"], color="r", lw=.6, ls=":"); ax.plot([q["tm"] - q["ar"], q["tm"] + q["av"]], [q["zj"] - s0 + 6] * 2, "r-", lw=1)
            ax = fig.add_subplot(gs[2 * (i // 4) + 1, i % 4]); m = (np.abs(w) < 12) & (z > q["zb"] - 6) & (z < q["zj"] + 12); ax.scatter(t[m], w[m], s=1, c=z[m], cmap="turbo", vmin=q["zb"] - 6, vmax=q["zj"] + 8); ax.set_xlim(-R, R); ax.set_ylim(-12, 12); ax.tick_params(labelsize=7)
        f = f"{TR}grues_{pre}{p0 // 12:02d}.png"; fig.savefig(f, bbox_inches="tight"); plt.close(fig); print("  " + f)


def cherche():
    """Toute la recherche : les droites, celles qu'on examine de près, les grues gardées, le bilan."""
    P, nv = en_l_air(); Pq = paquets(P); S = [q for Q in Pq for q in droites(Q)]; bilan = {}; C = []; G = []; HAUTS = json.load(open(W + "hauts.json"))
    print(f"{len(P)} points en l'air, dont {nv} classés végétation · {len(Pq)} paquets · {len(S)} droites horizontales de 16 m et plus")
    def note(k): bilan[k] = bilan.get(k, 0) + 1
    for q in S:
        if abs(q["pente"]) > .05: q["avis"] = "en pente (houppiers, toits)"
        elif q["lar"] < .45 or q["ep"] < 1.2: q["avis"] = "trop minces (câbles, garde-corps, bords de toit, murs de verre)"
        elif q["lar"] > 1.2: q["avis"] = "trop larges (houppiers, toits)"
        elif q["zj"] - float(sol(*q["c"])[0]) < 14: q["avis"] = "à moins de 14 m du sol"
        if "avis" in q: note(q["avis"]); continue
        examine(q); C.append(q)
        if q["sous"] > .4: q["avis"] = "des points juste dessous (façades, échafaudages)"
        elif q["cote"] > .3: q["avis"] = "des points à côté à la même altitude (toits, arbres)"
        elif "f" not in q: q["avis"] = "ni tourelle ni fût"
        elif q["av"] < 14: q["avis"] = "flèche de moins de 14 m"
        elif q["zb"] - q["sol"] < 20: q["avis"] = "flèche à moins de 20 m du sol"
        elif any(np.hypot(q["f"][0] - x, q["f"][1] - y) < 45 for x, y in TITAN): q["avis"] = "grue Titan, déjà modelée"
        elif any(np.hypot(q["f"][0] - h["x"], q["f"][1] - h["y"]) < 25 for h in HAUTS): q["avis"] = "déjà dans hauts.json (Grue noire)"
        elif carre(*q["f"]) is None: q["avis"] = "fût hors des carrés livrés"
    for q in sorted([q for q in C if "avis" not in q], key=lambda q: -q["nj"]):
        g = next((g for g in G if np.hypot(q["f"][0] - g["f"][0], q["f"][1] - g["f"][1]) < 5 and abs(q["zj"] - g["zj"]) < 4), None)
        if g is None: G.append(q); continue
        # une seconde image de la même grue (la flèche a tourné entre deux passages de l'avion) est une flèche entière, dont le bout sort nettement de la première ; sinon c'est une droite mal ajustée sur les mêmes points
        b = np.array(q["f"]) + q["a"] * q["av"] - np.array(g["f"]); ec = abs(b[1] * g["a"][0] - b[0] * g["a"][1]); deux = ec > 4. and q["av"] > .6 * g["av"]
        q["avis"] = "même grue vue deux fois, la flèche a tourné" if deux else "morceau d'une flèche déjà comptée"
        if deux: g["tournee"] = 1
    for q in C: note(q.get("avis", "grues gardées"))
    return S, C, sorted(G, key=lambda q: (q["f"][0], q["f"][1])), bilan


def ligne(q):
    """La ligne du fichier pour une grue."""
    return [round(q["f"][0], 1), round(q["f"][1], 1), round(q["sol"], 2), round(float(np.degrees(np.arctan2(q["a"][1], q["a"][0]))), 1), round(q["zb"] - q["sol"], 1), round(q["ep0"], 1), round(q["ep1"], 1), round(q["av"], 1), round(q["ar"], 1),
            round(max(q["zs"], q["zb"] + q["ep0"]) - q["sol"], 1), round(q["lf"] or (1.6 if q["av"] < 40 else 2.), 1), q["vu"] * (1 if q["lf"] else 2), int(q.get("tournee", 0)), int(round(q["af"])) % 90, round(q["rel"], 1) + 0., q["cote_cab"]]


def hopital(L):
    """Le nouvel hôpital est construit : ses quinze grues de 2024 n'ont plus lieu d'être (la photo aérienne de l'IGN, plus récente que le LiDAR, n'en montre plus qu'une ; gros œuvre fini en 2025 d'après Nantes Métropole).
    Signalé le 28 décembre 2026 : les grues sont maintenant une centaine de mètres à l'ouest. Chaque grue est donc décalée de 100 m vers l'ouest, et gardée seulement si elle tombe sur la parcelle libre,
    entre la rue du Sénégal et le boulevard Simone-Veil. Leur place exacte et leur nombre d'aujourd'hui ne sont mesurés nulle part : la fiche le dit."""
    import rasterio
    dedans = lambda q: 370 < q[0] < 850 and -690 < q[1] < -480; libre = lambda x, y: 250 < x < 340 and -620 < y < -460; o = []
    with rasterio.open(D + "MNT_nantes.tif") as r:
        for q in L:
            if len(q) > 16 or not dedans(q): o.append(q); continue
            x = round(q[0] - 100, 1)
            if libre(x, q[1]): o.append([x, q[1], round(float(next(r.sample([(x + O[0], q[1] + O[1])]))[0]), 2), *q[3:16], 1])
    return o


if __name__ == "__main__":
    if "corrige" in sys.argv:
        f = "app/site/jumeau/couches/ajouts/grues.json"; L = json.load(open(f))["g"]; N = hopital(L); ecrit("grues", {"g": N}, f"· {len(L)} grues avant, {len(N)} après"); raise SystemExit
    S, C, G, bilan = cherche()
    if "planches" in sys.argv: planches(sorted(C, key=lambda q: ("avis" in q, -q["L"])), "pl")
    for q in G: g, d = q["cab"]; q["cote_cab"] = 1 if g >= 10 and g > 3 * d else -1 if d >= 10 and d > 3 * g else 0
    out = [ligne(q) for q in G]
    for o, q in zip(out, G): print("   ", o, "· carré du fût : côté %.2f, à %+.2f m de l'axe de la flèche, %d points" % (q["lf0"], q["ecart"], q["nf"]) if q["vu"] else "· fût non vu", "· cabine g %d d %d" % q["cab"], "· vue deux fois" if q.get("tournee") else "", "· dans une emprise" if dans_bati(o[0], o[1]) else "")
    out = hopital(out); ecrit("grues", {"g": out}, f"· {len(out)} grues · fût vu : {sum(o[11] > 0 for o in out)} (largeur mesurée : {sum(o[11] == 1 for o in out)}), posé sous la tourelle : {sum(o[11] == 0 for o in out)} · bout de flèche relevé de {min(o[14] for o in out)} à {max(o[14] for o in out)} m · {len(C)} droites examinées de près · {bilan}")
