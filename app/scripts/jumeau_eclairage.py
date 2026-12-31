"""L'éclairage public de toute la maquette : couches/eclairage.bin (les mâts, lus par carres.js), tuiles/<carré>/lampes.webp (la lumière reçue au sol) et data/jumeau/ile/ile/luminaires_metropole.json (les têtes, pour lampes.bin d'assembler_ile.py).
    .venv/bin/python -I app/scripts/jumeau_eclairage.py             tout ; puis cartes/jumeau/assembler_ile.py
    .venv/bin/python -I app/scripts/jumeau_eclairage.py verifier
    .venv/bin/python -I app/scripts/jumeau_eclairage.py deplace     quelques mâts mal posés par le relevé (DEPLACES), sans rien refaire d'autre
    .venv/bin/python -I app/scripts/jumeau_eclairage.py ailleurs    ôte les mâts dessinés par un chantier (AILLEURS), sans toucher à leur lumière ; après « deplace »
Source : « Luminaires de l'éclairage public », Nantes Métropole, Licence Ouverte (data/jumeau/brut/eclairage/luminaires.geojson, 97 473 luminaires).
Un mât par support ; deux supports à moins de 40 cm n'en font qu'un. Les mâts déjà rangés dans luminaires.json (cartes/jumeau/ponts.py : centre, île, anneau) gardent leur place et leur sens.
Hauteur : celle de l'inventaire ; quand elle manque, la médiane des mâts de la même rue, à défaut de la commune, et la fiche dit « supposée ». La crosse est en travers de la rue la plus proche : l'inventaire ne donne pas son sens.
Écartés : luminaires au sol (moins de 2,5 m), projecteurs et réglettes sans description (sans_mat), sur une façade (à moins de 80 cm d'un bâtiment : pas de mât), dans l'eau, sur un pont de la maquette (ses mâts sont modelés avec lui), autour des Nefs (déjà modelés)."""
import collections, gzip, importlib.util, json, math, os, struct, sys
import numpy as np, shapely
from PIL import Image
from scipy.spatial import cKDTree
sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jm", "app/scripts/jumeau_mobilier.py"); JM = importlib.util.module_from_spec(_s); _s.loader.exec_module(JM)
sys.path.insert(0, "app/scripts/ajouts"); from preparer import CADRES; import commun
O = np.array([354500., 6688350.]); D = "data/jumeau/ile/"; T = "app/site/jumeau/tuiles/"; SORTIE = "app/site/jumeau/couches/eclairage.bin"; NEUFS = D + "ile/luminaires_metropole.json"
MODELES = {"lanterne": 4., "crosse": 7.5, "grand": 10., "double": 10., "quadruple": 14.}; NOMS = list(MODELES)      # les mêmes que blender_ile.py
TEINTES = [(150, 153, 154), (74, 54, 46), (46, 70, 60), (40, 42, 44), (210, 212, 210), (150, 153, 154)]; LIVRES = [n for n in CADRES if os.path.exists(f"{T}{n}/info.json")]


def modele(l): n, h = l["tetes"], l["h"]; return "quadruple" if n > 2 else "double" if n == 2 and h > 5.5 else "lanterne" if h <= 5.5 else "crosse" if h < 9 else "grand"


def teinte(c): c = " ".join((c or "").split()); return 1 if "BRUN" in c or "MARRON" in c else 2 if "VERT" in c else 3 if "NOIR" in c else 4 if "BLANC" in c else 0 if any(k in c for k in ("GRIS", "GALVA", "ALU", "CHROM", "INOX", "ARGENT")) else 5


def pieces():                                                      # l'échelle et le décalage des cinq mâts modelés dans emblemes_ile.glb.bin, relus sur leur première copie : la page les répète partout
    b = gzip.decompress(open(T + "ile/emblemes_ile.glb.bin", "rb").read()); n = struct.unpack("<I", b[12:16])[0]; J = json.loads(b[20:20 + n]); C = b[28 + n:]; L = json.load(open(D + "ile/luminaires.json")); r = {}
    def lit(i): a = J["accessors"][i]; v = J["bufferViews"][a["bufferView"]]; return np.frombuffer(C, "<f4", 3, v.get("byteOffset", 0) + a.get("byteOffset", 0)).astype(float)
    for x in J["nodes"]:
        if not x.get("name", "").startswith("eclairage_"): continue
        _, m, i, j = x["name"].split("_")
        if m in r: continue
        l = next(l for l in L if modele(l) == m and (int(l["x"] // 500), int(l["y"] // 500)) == (int(i), int(j))); A = x["extensions"]["EXT_mesh_gpu_instancing"]["attributes"]; t, s = lit(A["TRANSLATION"]), lit(A["SCALE"]); a = np.radians(l["az"]); k = l["h"] / MODELES[m]; g = min(max(k, .8), 1.2)
        u, v = t[0] - l["x"], t[2] + l["y"]; r[m] = [float(f"{s[1] / k:.7g}")] + [round(float(q), 5) for q in ((u * np.cos(a) - v * np.sin(a)) / g, (t[1] - l["z"]) / k, (u * np.sin(a) + v * np.cos(a)) / g)]
    return r


PETITS = ("ENCASTR", "FACADE", "FAÇADE", "PROJECTEUR", "LINEOS", "BRUNEI", "WIBRE", "LEDFLOOD", "BEGA", "CORNICHE")      # sans hauteur connue, ce ne sont pas des mâts : spots au sol, bandeaux, projecteurs


def hauteur(p): h = p["hauteur_support"] or 0; return h / 1000 if h >= 1000 else h      # quelques-unes sont saisies en millimètres


def sans_mat(S):
    """Les supports sans aucune description (ni hauteur, ni forme, ni matière, ni couleur) dont le modèle de lampe n'est presque jamais sur un mât connu et se répète de près : projecteurs de façade, réglettes, spots.
    Exemple : 13 des 22 projecteurs du théâtre Graslin, tous les trois mètres, devenaient des mâts de 8 m, sur les marches et le long des murs."""
    nom = lambda p: " ".join((p["type_foyer"] or "-").split()); T, M, G = collections.Counter(), collections.Counter(), collections.defaultdict(list)
    for k, l in S.items():
        connu = max(hauteur(p) for _, p in l) >= 2.5 or any(p["forme_support"] or p["nature_support"] or p["couleur_support"] for _, p in l)
        for m in {nom(p) for _, p in l}: T[m] += 1; M[m] += connu
        if not connu and not max(hauteur(p) for _, p in l): G[nom(l[0][1])].append(k)
    r = set()
    for m, ks in G.items():
        if m in ("-", "INCONNUE") or M[m] / T[m] >= .5 or len(ks) < 3: continue
        P = np.array([np.mean([a for a, _ in S[k]], 0) for k in ks])
        if np.median(cKDTree(P).query(P, 2)[0][:, 1]) < 9: r |= set(ks)
    return r


def releve():
    import rasterio
    F = json.load(open("data/jumeau/brut/eclairage/luminaires.geojson"))["features"]; X = np.c_[JM.V(*np.array([f["geometry"]["coordinates"] for f in F]).T)] - O; S = collections.defaultdict(list); B = collections.Counter()
    for x, f in zip(X, F): p = f["properties"]; S[p["id_support"] or p["identifiant"]].append((x, p))
    rue, com = collections.defaultdict(list), collections.defaultdict(list)
    for l in S.values():
        h = max(hauteur(q) for _, q in l)
        if 2.5 <= h <= 40: rue[l[0][1]["nom_voie"]].append(h); com[l[0][1]["commune"]].append(h)
    L = []; O_ = sans_mat(S)
    for k, l in S.items():
        if k in O_: B["sans mât : modèle posé en rangée serrée, jamais sur un mât"] += 1; continue
        x = np.mean([a for a, _ in l], 0); p = l[0][1]; h = max(hauteur(q) for _, q in l); sup = 0; e = np.linalg.norm(np.array([a for a, _ in l]) - x, axis=1).max()
        if 0 < h < 2.5 or h > 40: B["au sol ou hauteur aberrante"] += 1; continue
        if not h and any(k in f"{q['type_foyer']} {q.get('design_lampe')}".upper() for _, q in l for k in PETITS): B["sans mât : spots, bandeaux, projecteurs"] += 1; continue
        if e > max(4, .4 * h):                                     # un même numéro pour des lampes éloignées : autant de mâts, si leur hauteur est connue
            if not h: B["sans mât : lampes éloignées sous un même numéro"] += 1; continue
            for a, q in l: L.append(dict(x=float(a[0]), y=float(a[1]), h=float(hauteur(q) or h), tetes=1, couleur=q["couleur_support"], led=int((q["type_lampe"] or "").upper().startswith("LED")), sup=0))
            continue
        if not h: r = rue.get(p["nom_voie"]) or com.get(p["commune"]) or [6.]; h = float(np.median(r)); sup = 1
        L.append(dict(x=float(x[0]), y=float(x[1]), h=float(h), tetes=len(l), couleur=p["couleur_support"], led=int((p["type_lampe"] or "").upper().startswith("LED")), sup=sup))
    P = np.array([[l["x"], l["y"]] for l in L]); k = dedans(P); B["hors de la maquette"] += int((~k).sum())
    V = json.load(open(D + "ile/luminaires.json")); tv = cKDTree([[l["x"], l["y"]] for l in V]); d, i = cKDTree(P).query([[l["x"], l["y"]] for l in V])
    for l, a, b in zip(V, d, i): l["led"] = L[b]["led"] if a < 1.5 else 0; l["sup"] = 0
    q = k & (tv.query(P)[0] < 1.); B["déjà dans la maquette"] += int(q.sum()); k &= ~q; pt = shapely.points(P + O); W = JM.JC.Tabliers(); pont = shapely.unary_union(shapely.buffer(W.g, .4)); eau = [W.eau]
    for n in LIVRES:
        o = (np.array(CADRES[n][:2]) + CADRES[n][2:]) / 2; f = f"{D}{n}/eau.json"
        if n[0] == "m" and os.path.exists(f): eau += [shapely.make_valid(shapely.Polygon(np.array(p[0]) + o, [np.array(h) + o for h in p[1:]])) for p in json.load(open(f))["polygones"]]
    eau = shapely.STRtree(eau); bat = commun.batiments()[0]
    def ote(nom, i): m = np.zeros(len(P), bool); m[i] = True; m &= k; B[nom] += int(m.sum()); k[m] = False
    ote("sur une façade", bat.query(shapely.points(P), predicate="dwithin", distance=.8)[0]); ote("dans l'eau", eau.query(pt, predicate="within")[0]); shapely.prepare(pont); ote("sur un pont", np.nonzero(shapely.contains(pont, pt))[0])
    I = np.nonzero(k)[0]; t = cKDTree(P[I]); vus = set()
    for a, b in t.query_pairs(.4):                                 # deux supports au même point : un seul mât
        if I[a] in vus or I[b] in vus: continue
        L[I[a]]["tetes"] += L[I[b]]["tetes"]; vus.add(I[b])
    B["doubles à moins de 40 cm"] += len(vus); I = np.array([i for i in I if i not in vus]); z = np.array([v[0] for v in rasterio.open(D + "MNT_metropole.vrt").sample(P[I] + O)], float); ok = np.isfinite(z) & (z != 0) & (z > -20); B["sans relief"] += int((~ok).sum()); I, z = I[ok], z[ok]
    R = [r for r in JM.JC.rues(200, (*(np.min([CADRES[n][:2] for n in LIVRES], 0)), *(np.max([CADRES[n][2:] for n in LIVRES], 0)))) if r["pos"] == 0]; R = [shapely.LineString(r["p"][:, :2]) for r in R]; j = shapely.STRtree(R).nearest(shapely.points(P[I] + O)); e = shapely.get_coordinates(shapely.shortest_line(shapely.points(P[I] + O), np.array(R)[j])).reshape(-1, 2, 2); az = np.degrees(np.arctan2(*(e[:, 1] - e[:, 0]).T[::-1]))
    N = []
    for i, z_, a in zip(I, z, az): l = L[i]; N.append(dict(x=round(l["x"], 2), y=round(l["y"], 2), z=round(float(z_), 2), h=l["h"], tetes=l["tetes"], couleur=l["couleur"], az=round(float(a), 1), led=l["led"], sup=l["sup"]))
    print("  ", len(V), "mâts gardés,", len(N), "ajoutés, dont", sum(l["sup"] for l in N), "de hauteur supposée ; écartés :", dict(B)); json.dump(N, open(NEUFS, "w"), ensure_ascii=False, separators=(",", ":")); return V + N


def dedans(P, sauf=("essai",)):                                    # vrai pour les points qui tombent dans un carré livré
    m = np.zeros(len(P), bool)
    for n in LIVRES:
        if n not in sauf: a = np.array(CADRES[n]); m |= ((P + O >= a[:2]) & (P + O < a[2:])).all(1)
    return m


def ecrit(L):
    g = collections.defaultdict(list); [g[(int(l["x"] // 500), int(l["y"] // 500))].append(l) for l in L]; cel, A = [], []; n = 0
    for (i, j), l in sorted(g.items()): l.sort(key=lambda q: (NOMS.index(modele(q)), q["x"])); cel.append([i, j, n, len(l)]); n += len(l); A += [((q["x"] - 500 * i) * 100, (q["y"] - 500 * j) * 100, q["z"] * 100, q["h"] * 10, q["az"] % 360 / 360 * 256 % 256, NOMS.index(modele(q)) + 8 * teinte(q["couleur"]) + 64 * q["sup"] + 128 * q["led"]) for q in l]
    A = np.round(np.array(A)); t = json.dumps({"cel": cel, "noms": NOMS, "hauts": list(MODELES.values()), "teintes": TEINTES, "pieces": pieces()}, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    b = struct.pack("<I", len(t)) + t + A[:, 0].clip(0, 65535).astype("<u2").tobytes() + A[:, 1].clip(0, 65535).astype("<u2").tobytes() + A[:, 2].astype("<i2").tobytes() + A[:, 3].astype("<u2").tobytes() + b"".join((A[:, k] % 256).astype("u1").tobytes() for k in (4, 5)); open(SORTIE + ".tmp", "wb").write(gzip.compress(b, 9, mtime=0)); os.replace(SORTIE + ".tmp", SORTIE); print("  ", len(A), "mâts,", os.path.getsize(SORTIE) // 1024, "Ko")


def lumiere(L):                                                    # la même formule qu'assembler.py, qui compte aussi les lampes posées à la main autour des Nefs
    sys.path.insert(0, "cartes/jumeau"); from lampes import nefs; L = [(l["x"], l["y"], l["h"], 1.1 + .4 * min(l["tetes"], 3)) for l in L] + [(x, y, h, 1.5 if h > 6 else .8) for x, y, h in nefs()]
    P = np.array([l[:2] for l in L]); u = (np.arange(1024) + .5) / 1024 * 500 - 250; n = 0
    for c in LIVRES:
        q = CADRES[c]; o = np.array([(q[0] + q[2]) / 2, (q[1] + q[3]) / 2]) - O; k = np.abs(P - o).max(1) < 280
        if not k.any():
            if os.path.exists(f"{T}{c}/lampes.webp"): os.remove(f"{T}{c}/lampes.webp")
            continue
        lu = np.zeros((1024, 1024), "f4")
        for i in np.nonzero(k)[0]: x, y = P[i] - o; _, _, h, f = L[i]; a, b = (np.flatnonzero(np.abs(w) < 9 * h) for w in (-u - y, u - x)); lu[np.ix_(a, b)] += f / (1 + ((-u[a] - y)[:, None] ** 2 + (u[b] - x)[None] ** 2) / h ** 2) ** 2.2
        Image.fromarray((np.clip(1 - np.exp(-lu), 0, 1) * 255).astype("u1")).save(f"{T}{c}/lampes.webp", quality=85, method=6); n += 1
    print("  ", n, "carrés éclairés")


def verifier():
    b = gzip.decompress(open(SORTIE, "rb").read()); n = struct.unpack("<I", b[:4])[0]; J = json.loads(b[4:4 + n]); m = sum(c[3] for c in J["cel"]); assert len(b) == 4 + n + 10 * m, "taille"; X, Y = (np.frombuffer(b, "<u2", m, 4 + n + 2 * m * k) / 100 for k in (0, 1)); Z = np.frombuffer(b, "<i2", m, 4 + n + 4 * m) / 100; H = np.frombuffer(b, "<u2", m, 4 + n + 6 * m) / 10
    o = np.concatenate([np.full((c[3], 2), (c[0] * 500, c[1] * 500)) for c in J["cel"]]); P = np.c_[X, Y] + o; F = json.load(open("data/jumeau/brut/eclairage/luminaires.geojson"))["features"]; R = np.c_[JM.V(*np.array([f["geometry"]["coordinates"] for f in F]).T)] - O; d = cKDTree(R).query(P)[0]; e = cKDTree(P).query(P, 2)[0][:, 1]
    print(m, "mâts ; écart au relevé : médiane %.2f m, 99 %% sous %.2f m ; deux mâts à moins de 40 cm : %d ; hauteurs de %.1f à %.1f m ; altitudes de %.1f à %.1f m ; mâts sans carré : %d" % (np.median(d), np.percentile(d, 99), (e < .4).sum(), H.min(), H.max(), Z.min(), Z.max(), (~dedans(P, ())).sum())); assert np.percentile(d, 95) < 1.5 and Z.min() > .5 and all(abs(p[0] * 32767 + p[2] - h) < .6 for p, h in ((J["pieces"][k], h) for k, h in MODELES.items())) and set(J["pieces"]) == set(NOMS), "à revoir"; print("pièces", J["pieces"], "✓")


# Mâts mal posés par le relevé autour du pont de la Rotonde. (x, y du relevé) : (x, y, altitude du pied).
# Les trois premiers étaient au pied du mur de la rampe : les photos de rue de 2026 les montrent en haut, sur le trottoir est. Le quatrième sortait de la file des voitures de la bretelle : deux photos de 2025 le placent au bord ouest du pont, à 50 cm près. Le dernier perçait l'escalier : écarté de 1,2 m, place supposée.
DEPLACES = {(1605.93, 1009.89): (1604.82, 1009.45, 12.88), (1617.65, 986.01): (1616.54, 985.53, 10.9), (1628.62, 963.55): (1627.54, 963.04, 9.15), (1568.20, 1038.10): (1575.99, 1035.61, 14.05), (1609.20, 1030.22): (1608.75, 1031.28, 8.12),
    # place Graslin : l'inventaire se trompe de 1 à 4 m ; places du LiDAR, où l'on voit le bouquet de lampes (le cinquième y était pris pour un arbre)
    (365.01, 841.26): (365.8, 840.5, 20.82), (366.27, 823.63): (364.5, 822.8, 20.46), (372.49, 808.75): (373.5, 809.1, 20.08), (378.48, 844.92): (379.5, 847.7, 20.78), (379.93, 797.88): (383.6, 796.2, 19.77), (393.08, 797.68): (394.4, 794.9, 19.59), (407.34, 842.83): (406.8, 845.6, 20.61), (407.55, 807.25): (405.9, 806.3, 19.58), (415.38, 821.03): (417.4, 819.2, 19.63), (416.97, 838.08): (419.1, 837.5, 20.20)}
# Mâts dessinés à leur vraie forme par un chantier : ils quittent eclairage.bin, mais leur lumière reste. Les dix lampadaires-bouquets de la place Graslin (ajouts/places_ouest.js), à leur nouvelle place.
AILLEURS = [(365.8, 840.5), (364.5, 822.8), (373.5, 809.1), (379.5, 847.7), (383.6, 796.2), (394.4, 794.9), (406.8, 845.6), (405.9, 806.3), (417.4, 819.2), (419.1, 837.5)]


def deplace():
    """Met ces mâts à leur place dans luminaires.json, luminaires_metropole.json, eclairage.bin et lampes.bin, sans rien refaire d'autre. Relancer ne change plus rien."""
    f, f2 = D + "ile/luminaires.json", D + "ile/luminaires_metropole.json"; L, L2 = json.load(open(f)), json.load(open(f2)); b = bytearray(gzip.decompress(open(SORTIE, "rb").read())); n = struct.unpack("<I", b[:4])[0]; J = json.loads(b[4:4 + n]); m = sum(c[3] for c in J["cel"]); o = 4 + n; C = np.repeat([c[:2] for c in J["cel"]], [c[3] for c in J["cel"]], 0) * 500; X, Y, Z = (np.frombuffer(b, t, m, o + 2 * m * k) for k, t in enumerate(("<u2", "<u2", "<i2"))); P = np.c_[X, Y] / 100 + C; g = T + "ile/lampes.bin"; H = np.frombuffer(bytearray(gzip.decompress(open(g, "rb").read())), "<i2").reshape(-1, 3); faits = 0
    for (x, y), (x1, y1, z1) in DEPLACES.items():
        for l in L + L2:
            if math.dist((l["x"], l["y"]), (x, y)) < .3: h = l["z"] + l["h"]; k = (np.abs(H[:, :2] / 2 - (x, y)).max(1) < .4) & (np.abs(H[:, 2] / 20 - h) < .4); H[k] = np.round([x1 * 2, y1 * 2, (z1 + l["h"]) * 20]); l.update(x=x1, y=y1, z=z1); faits += int(k.sum())
        i = np.flatnonzero(np.hypot(*(P - (x, y)).T) < .3)
        for k in i: X[k], Y[k], Z[k] = np.round([(x1 - C[k, 0]) * 100, (y1 - C[k, 1]) * 100, z1 * 100]); faits += 1
    print("  ", faits, "changements"); [json.dump(l, open(k, "w"), ensure_ascii=False, separators=(",", ":")) for k, l in ((f, L), (f2, L2))]; open(SORTIE, "wb").write(gzip.compress(bytes(b), 9, mtime=0)); open(g, "wb").write(gzip.compress(H.tobytes(), 9))


def ailleurs():
    """Ôte d'eclairage.bin les mâts de AILLEURS (après « deplace »). Leur lumière au sol et leur point lumineux ne changent pas. Relancer ne change plus rien."""
    b = gzip.decompress(open(SORTIE, "rb").read()); n = struct.unpack("<I", b[:4])[0]; J = json.loads(b[4:4 + n]); m = sum(c[3] for c in J["cel"]); o = 4 + n; T_ = ["<u2", "<u2", "<i2", "<u2", "u1", "u1"]; K = []
    for t in T_: K.append(np.frombuffer(b, t, m, o)); o += m * np.dtype(t).itemsize
    ci = np.repeat(np.arange(len(J["cel"])), [c[3] for c in J["cel"]]); P = np.c_[K[0], K[1]] / 100 + np.array([c[:2] for c in J["cel"]])[ci] * 500; ok = np.min([np.hypot(*(P - q).T) for q in AILLEURS], 0) > .3; a = 0
    for i, c in enumerate(J["cel"]): c[3] = int((ok & (ci == i)).sum()); c[2] = a; a += c[3]
    e = json.dumps(J, ensure_ascii=False, separators=(",", ":")).encode(); e += b" " * (-(4 + len(e)) % 4); print("  ", int((~ok).sum()), "mâts ôtés sur", m); open(SORTIE, "wb").write(gzip.compress(struct.pack("<I", len(e)) + e + b"".join(k[ok].tobytes() for k in K), 9, mtime=0))


if __name__ == "__main__":
    if "verifier" in sys.argv: verifier()
    elif "deplace" in sys.argv: deplace()
    elif "ailleurs" in sys.argv: ailleurs()
    else: L = releve(); ecrit(L); lumiere(L); verifier()
