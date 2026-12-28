"""Le relevé d'un bâtiment déjà reconstruit au LiDAR, pour le redessiner dans Blender (blender_ville.py) sans changer son volume :
    .venv/bin/python -I cartes/jumeau/ville_releve.py
Entrées : data/jumeau/ile/<carré>/bati.npz, facades.json, batiments.json (cartes/jumeau/toits.py) et le relief du sol (MNT_nantes.tif).
Sortie : data/jumeau/ile/ile/ville_releve.json, repère « île » (x est, y nord depuis 354500, 6688350 ; z altitude NGF), par bâtiment :
    toits   triangles du toit, tels que roofer les a reconstruits
    murs    un par façade : a, b (ses deux bouts, l'extérieur à droite de a vers b), z0, z1, libre, sol (terrain devant le mur),
            tour (son contour dans son plan : x depuis a, z), haut et bas (son dessus et son dessous tous les 50 cm, de a vers b), n (son numéro dans facades.json)
Les numéros de façade changent si toits.py est relancé sur le carré : blender_ville.py ne s'en sert que pour quelques murs nommés, à revoir alors."""
import json, sys
import numpy as np, rasterio, shapely
sys.path.insert(0, "cartes/jumeau"); from preparer import CADRES
D = "data/jumeau/ile/"; O = np.array([354500., 6688350.]); B_ = "BATIMENT0000000"
QUOI = {"hotel_de_ville": ("v34", B_ + "302931572"), "prefecture": ("v34", B_ + "302930352"), "prefecture_aile": ("v34", B_ + "302930353"),
        "congres_halle": ("c52", B_ + "302923943"), "congres_nord": ("c52", B_ + "302932577"), "congres_auditorium": ("c52", B_ + "302932676"), "congres_scene": ("c52", B_ + "302932675"),
        "bourse": ("c22", B_ + "302930989"), "chu": ("v32", B_ + "302930176"), "museum": ("v13", B_ + "302928354"),
        "palmarium": ("v54", B_ + "303962972"), "serre_croix": ("v54", B_ + "303962896"), "serre_ronde": ("v54", B_ + "303962988"),
        "lieu_unique": ("v43", B_ + "302932678"), "clemenceau": ("v44", B_ + "303963172"), "ensa": ("c21", B_ + "302929976"), "beaux_arts": ("c21", B_ + "302923339"), "gare_etat": ("c21", B_ + "302923053"), "mediatheque": ("c22", B_ + "302923047"), "beaulieu": ("c62", "BATIMENT0000000029186225"), "ancien_palais": ("v24", B_ + "302928328"), "porte_saint_pierre": ("v44", B_ + "302930350"), "jules_verne": ("b10", B_ + "302926613"), "sainte_anne": ("b11", B_ + "302911018"), "cap44_0": ("b10", B_ + "302926704"), "cap44_1": ("b10", B_ + "302926703"), "hotel_region": ("c72", B_ + "302932847"), "cga": ("v23", B_ + "302929184"), "conservatoire": ("c61", B_ + "302932890"), "saint_jacques": ("p51", B_ + "302932035"), "oratoire": ("v44", B_ + "303961743"), "immaculee": ("v44", B_ + "303963161"), "halle6": ("c21", "BATIMENT0000002011295819"), "trempo": ("c21", B_ + "327814936"), "beghin_usine": ("c30", B_ + "302927285"), "beghin_brut": ("c30", B_ + "302926945"), "beghin_sheds": ("c30", B_ + "302927284"), "beghin_atelier": ("c30", B_ + "302927128"), "beghin_galerie": ("c30", B_ + "302926950"), "manoir_touche": ("v12", B_ + "302928254"), "leo_lagrange": ("c22", B_ + "302923050"), "petite_amazonie": ("n1613", B_ + "303973910"), "temple": ("v24", B_ + "302929024"), "sainte_madeleine": ("c41", "BATIMENT0000000029191864"), "gare_reze": ("r52", B_ + "307088780"), "auditorium": ("r50", "BATIMENT0000002011308928"), "bitche": ("c52", B_ + "302923941"), "saint_marc": ("n1713", B_ + "303973466"), "bonsecours": ("v33", B_ + "302931658"), "sainte_claire": ("v25", B_ + "302945707"), "martray": ("v24", B_ + "302931760"), "psalette": ("v44", B_ + "302930639"), "katorza": ("v23", B_ + "302927582"), "ccn": ("v25", B_ + "302936956"), "th_beaulieu": ("c60", "BATIMENT0000002333256809"), "gym_turpin": ("n1515", B_ + "303968715"), "gym_leroy": ("p51", "BATIMENT0000000302932192"), "gym_malakoff": ("n1713", "BATIMENT0000000303973462"), "gym_similienne": ("v25", "BATIMENT0000000302934191"), "halle_tennis": ("c51", "BATIMENT0000000302923858"), "gym_gauchet": ("n1613", "BATIMENT0000000338502508"), "gym_ble": ("r51", "BATIMENT0000000291658337"), "gym_douillard": ("r60", "BATIMENT0000000307095647"), "th_reze": ("r61", "BATIMENT0000000307088612"), "piscine_jara": ("r20", "BATIMENT0000002275363028"), "diderot": ("r30", "BATIMENT0000000307064555"), "maison_erdre": ("v35", "BATIMENT0000000302944937"), "gym_cites_unies": ("r20", "BATIMENT0000000307064724"), "gym_serpette": ("n1016", "BATIMENT0000000302919401"), "gym_coudray": ("n1517", "BATIMENT0000000303984209"), "gym_lycee_perrin": ("r40", "BATIMENT0000000029193095"), "gym_notre_dame": ("r60", "BATIMENT0000000307074707"), "chronographe": ("r32", "BATIMENT0000002011308297"), "maison_isles": ("r13", "BATIMENT0000000307069002"), "cinema_st_paul": ("r60", "BATIMENT0000000307085059"), "hautiere": ("b11", "BATIMENT0000000302911074"), "gym_sully": ("n1415", B_ + "304020852"), "orangerie": ("v54", B_ + "303962990"), "persagotiere": ("p50", B_ + "302924784"),
        **{f"manufacture_{k}": ("n1614", B_ + c) for k, c in enumerate(("303962621", "303962618", "303962622", "303962626", "303962627"))}}


def releve(carre, cle, nom=""):
    b = CADRES[carre]; C = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]) - O; q = np.load(f"{D}{carre}/bati.npz"); F = json.load(open(f"{D}{carre}/facades.json")); B = json.load(open(f"{D}{carre}/batiments.json"))
    k = next(i for i, x in enumerate(B) if x["id"] == cle); m = q["bat"] == k; tri = q["tri"][m].astype(float); tri[:, :, :2] += C; fac = q["fac"][m]; mnt = rasterio.open(D + "MNT_nantes.tif"); murs = []
    toits = np.round(tri[fac < 0], 2).tolist()
    for i in sorted(set(fac[fac >= 0].tolist())):
        f = F[i]; a, e = np.array(f["a"]) + C, np.array(f["b"]) + C; L = float(np.linalg.norm(e - a))
        if L < .3: continue
        u = (e - a) / L; n = np.array([u[1], -u[0]]); T = tri[fac == i]; P = [shapely.Polygon([((p[:2] - a) @ u, p[2]) for p in t]) for t in T]; g = shapely.union_all([p.buffer(.02) for p in P if p.area > 1e-4]).buffer(-.02)
        if g.is_empty: continue
        sol = float(np.median([v[0] for v in mnt.sample([tuple(a + u * t + n * 1.5 + O) for t in np.linspace(.5, L - .5, max(2, int(L)))])])); X = np.arange(.25, L, .5)
        G = sorted(g.geoms, key=lambda p: -p.area) if hasattr(g, "geoms") else [g]
        for g in [p for k, p in enumerate(G) if k == 0 or p.area > .5]:      # un mur en plusieurs morceaux (pignons de sheds) : un relevé par morceau
            g = shapely.simplify(g, .04); tour = [(round(x, 2), round(z, 2)) for x, z in shapely.geometry.polygon.orient(g, 1).exterior.coords[:-1]]
            haut = [round(max((shapely.LineString([(x, -100), (x, 500)]).intersection(g).bounds or [0, 0, 0, 0])[3], 0), 2) if not shapely.LineString([(x, -100), (x, 500)]).intersection(g).is_empty else 0 for x in X]
            bas = [round(shapely.LineString([(x, -100), (x, 500)]).intersection(g).bounds[1], 2) if h else 0 for x, h in zip(X, haut)]
            murs.append(dict(n=i, a=np.round(a, 2).tolist(), b=np.round(e, 2).tolist(), z0=f["z0"], z1=f["z1"], libre=f["libre"], sol=round(sol, 2), tour=tour, haut=haut, bas=bas))
    return dict(id=cle, carre=carre, zsol=B[k]["zsol"], ztoit=B[k]["ztoit"], toits=toits, murs=murs)


# Le nouvel hôpital : le LiDAR de 2024 l'a vu en chantier, à moitié monté et sous ses grues. Ses volumes viennent donc des emprises de la BD TOPO (fiches d'octobre 2024 à avril 2026), montées d'un bloc.
# Dessus : l'altitude du toit au LiDAR pour les quatre blocs déjà couverts en 2024, l'altitude du sol et la hauteur de la BD TOPO pour les autres (None).
HOPITAL = {"2479477501": 37.4, "2479477502": 25.5, "2479477504": 16.6, "2479477505": 29.4, **{c: None for c in ("2479477503", "2479477506", "2479477507", "2479477508", "2479477509", "2479477510", "2499653451", "2499653452", "2499653454", "2499653455", "2499653456", "2499653457", "2499653458", "2499653459", "2499653460", "2499653461", "2499653462", "2499653463", "2499682815")}}


def pave(p, g, h, mnt):                                              # une emprise de la carte, montée d'un bloc : même forme de sortie que releve()
    P = shapely.geometry.polygon.orient(shapely.Polygon([c[:2] for c in g[0]], [[c[:2] for c in r] for r in g[1:]]).simplify(.25), 1.); An = [np.array(a.coords) - O for a in (P.exterior, *P.interiors)]
    zsol = p["altitude_minimale_sol"]; z1 = round(h or zsol + p["hauteur"], 2); s = round(min(zsol, *(float(v[0]) for v in mnt.sample([tuple(c + O) for c in An[0]]))), 2); murs = []      # s : le fond de la fouille, là où le relief de 2024 est encore creusé
    for A in An:
        for a, e in zip(A[:-1], A[1:]):
            L = float(np.linalg.norm(e - a)); n = max(1, len(np.arange(.25, L, .5)))
            murs.append(dict(n=-1, a=np.round(a, 2).tolist(), b=np.round(e, 2).tolist(), z0=s, z1=z1, libre=1., sol=zsol, tour=[(0., s), (round(L, 2), s), (round(L, 2), z1), (0., z1)], haut=[z1] * n, bas=[s] * n))
    toits = [[[round(x - O[0], 2), round(y - O[1], 2), z1] for x, y in shapely.get_coordinates(t)[:3]] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(P))]
    return dict(id=p["cleabs"], carre="", zsol=round(zsol, 2), ztoit=z1, toits=toits, murs=murs, bords=[np.round(A, 2).tolist() for A in An])


def hopital():
    mnt = rasterio.open(D + "MNT_nantes.tif"); f = {p["cleabs"][-10:]: (p, g) for p, g in json.load(open(D + "batiments_nantes.json"))}; return {f"hopital_{k}": pave(*f[c], h, mnt) for k, (c, h) in enumerate(HOPITAL.items())}


# Le Sillon de Bretagne, à Saint-Herblain : hors des carrés détaillés, donc relevé ici sur le relief de l'IGN (LiDAR HD, pas de 0,5 m), data/jumeau/sillon/. Trois ailes à 120° autour de C, en paliers.
# Un palier s'arrête là où le toit commence à descendre : au-delà, le relief n'est qu'une interpolation dans l'ombre du mur. Tous les toits tombent à moins de 40 cm d'un multiple de 2,70 m sous le plus haut : c'est la hauteur d'étage retenue.
SILLON = ["303216681", "314934616", "303216683"]; C_S = np.array([-2882.5, 4523.5]); AXES_S = {"o": (C_S, np.array([-3003.5, 4530.9])), "s": (C_S, np.array([-2851., 4458.])), "t": (np.array([-2851., 4458.]), np.array([-2831., 4412.])), "u": (np.array([-2830.5, 4413.]), np.array([-2858.7, 4369.8]))}
PALIERS_S = [("o", 31., 48., 107.78), ("o", 48., 65., 94.42), ("o", 65., 79., 83.76), ("o", 79., 93.3, 75.62), ("o", 93.3, 140., 67.52), ("s", 30., 46.7, 107.77), ("s", 46.7, 63.8, 91.74), ("s", 63.8, 78.2, 78.25), ("t", 5.5, 19.3, 70.52)]; HAUT_S, BAS_S, ETAGE_S, NIV_S = 129.45, 64.83, 2.7, 45.75


def sillon():
    with rasterio.open("data/jumeau/sillon/MNT.tif") as r: sol = lambda p: float(next(r.sample([tuple(np.array(p) + O)]))[0]); return _sillon(sol)


def _sillon(sol):
    E = [shapely.Polygon([c[:2] for c in g[0]]) for p, g in json.load(open(D + "batiments_nantes.json")) if p["cleabs"][-9:] in SILLON]; assert len(E) == 3
    reste = shapely.transform(shapely.union_all([e.buffer(.05, join_style="mitre") for e in E]).buffer(-.05, join_style="mitre"), lambda c: c - O).simplify(.6).buffer(.7, join_style="mitre")      # la carte, élargie de 0,7 m : la largeur vue par le LiDAR, balcons compris

    def bande(k, s0, s1, t0=-20., t1=20.): a, b = AXES_S[k]; d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]); return shapely.Polygon([a + d * s0 + n * t0, a + d * s1 + n * t0, a + d * s1 + n * t1, a + d * s0 + n * t1])
    P = []
    for k, s0, s1, z in PALIERS_S: g = shapely.intersection(reste, bande(k, s0, s1)); reste = shapely.difference(reste, bande(k, s0, s1)); P.append((max(shapely.get_parts(g), key=lambda q: q.area), z))
    M = sorted((q for q in shapely.get_parts(reste) if q.area > 60), key=lambda q: -q.bounds[3]); assert len(M) == 2, [q.area for q in M]
    P += [(M[0], HAUT_S), (shapely.union(M[1], bande("u", 0., 51.3, -10.4, 4.6)).buffer(.3, join_style="mitre").buffer(-.3, join_style="mitre"), BAS_S)]; J = {}      # le bout du sud est plus large que sur la carte
    for i, (g, z1) in enumerate(P):
        g = shapely.geometry.polygon.orient(shapely.Polygon(g.exterior).simplify(.15), 1.); A = np.array(g.exterior.coords); murs, bords = [], []
        X = [np.array(q) for q in A[:-1]]; aretes = []                       # une arête qui longe deux paliers est coupée à leur limite
        for a, b in zip(A[:-1], A[1:]):
            l = shapely.LineString([a, b]); T = sorted({0., l.length, *(round(l.project(shapely.Point(c)), 2) for q, _ in P if q is not g for c in q.exterior.coords if l.distance(shapely.Point(c)) < .25 and 1. < l.project(shapely.Point(c)) < l.length - 1.)}); aretes += [(np.array(l.interpolate(u).coords[0]), np.array(l.interpolate(v).coords[0])) for u, v in zip(T[:-1], T[1:])]
        for a, b in aretes:
            L = float(np.linalg.norm(b - a)); d = (b - a) / L; m = (a + b) / 2 + np.array([d[1], -d[0]]) * .4; v = max([z for j, (q, z) in enumerate(P) if j != i and q.contains(shapely.Point(m))], default=None)
            if v is not None and v >= z1 - .1: continue
            z0 = round(v if v is not None else min(NIV_S, sol(m + np.array([d[1], -d[0]]) * 1.6) - .4), 2); n = max(1, len(np.arange(.25, L, .5))); bords.append(np.round([a, b], 2).tolist())
            murs.append(dict(n=-1, a=np.round(a, 2).tolist(), b=np.round(b, 2).tolist(), z0=z0, z1=z1, libre=1., sol=NIV_S, tour=[(0., z0), (round(L, 2), z0), (round(L, 2), z1), (0., z1)], haut=[z1] * n, bas=[z0] * n, pignon=v is not None))
        J[f"sillon_{i}"] = dict(id="BATIMENT0000000" + SILLON[0], carre="", zsol=NIV_S, ztoit=z1, toits=[[[round(x, 2), round(y, 2), z1] for x, y in shapely.get_coordinates(t)[:3]] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g))], murs=murs, bords=bords)
    return J


if __name__ == "__main__":
    J = {n: releve(*q, n) for n, q in QUOI.items()}; J.update(hopital()); J.update(sillon()); json.dump(J, open(D + "ile/ville_releve.json", "w"), separators=(",", ":"))
    for n, r in J.items(): print(f"{n} : {len(r['toits'])} triangles de toit, {len(r['murs'])} murs, dont {sum(1 for m in r['murs'] if m['libre'] > .3 and m['z0'] < r['zsol'] + 1)} sur rue ou sur cour ; sol {min(m['sol'] for m in r['murs'])} à {max(m['sol'] for m in r['murs'])} m")
