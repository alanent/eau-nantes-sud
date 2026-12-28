"""Ce qui est commun à toute l'île, pour la page : .venv/bin/python -I cartes/jumeau/assembler_ile.py
Lit data/jumeau/ile/ile/ (paysage lointain, eau, ponts, emblèmes) et les carrés déjà livrés dans app/site/jumeau/tuiles/, écrit app/site/jumeau/tuiles/ile/ :
    ile.json     liste des carrés, essences et nombres d'arbres, photos, lots, part réelle des façades
    sol.bin      terrain lointain, un morceau par carré ou par pavé ; relief.bin : altitude à 8 m, un octet
    bati_<k>.bin, arbres_<k>.bin   bâtiments et arbres lointains, par lot de 1500 m : la page ne charge un lot que s'il est en vue, et pas perdu dans la brume
    eau.json     une seule nappe pour la Loire ; arbres_<k>.bin : int16 x, y (1/4 m), pied (1/20 m), puis hauteur (1/4 m), rayon (1/8 m), teinte, 0
Repère : mètres depuis (354500, 6688350), x est, y nord, z altitude."""
import collections, glob, gzip, json, os, shutil, struct, sys
import numpy as np, shapely
from scipy.interpolate import LinearNDInterpolator
sys.path.insert(0, "cartes/jumeau")
from fichiers import ecrit, image, lisse, masques
import rasterio
from PIL import Image
from lampes import nefs
from preparer import CADRES, COMMUNES, D, HORS, LEGERS, zone, batiments as batiments_topo, plans
S = D + "ile/"; T = "app/site/jumeau/tuiles/"; W = T + "ile/"; O = np.array([354500, 6688350]); os.makedirs(W, exist_ok=True); A = json.load(open(S + "alentour.json")); I = {}
livres = [n for n in CADRES if os.path.exists(f"{T}{n}/info.json")]; centre = lambda n: [(CADRES[n][0] + CADRES[n][2]) / 2 - O[0], (CADRES[n][1] + CADRES[n][3]) / 2 - O[1]]
I["carres"] = {n: {"o": centre(n), "bord": os.path.exists(f"{T}{n}/toits_bord_2048.webp"), "lampes": os.path.exists(f"{T}{n}/lampes.webp"), **({"leger": True} if n in LEGERS else {}), **({"hors": 1 + list(COMMUNES).index(zone(n)[8:])} if n in HORS else {}), **({"revet": True} if os.path.exists(f"{T}{n}/revet.webp") else {})} for n in livres}


def masque():                                                       # emprises des bâtiments remplacés par un modèle Blender
    m = {*masques(D), "BATIMENT0000000327814876"};      # le dernier : la barge, modelée elle aussi
    return shapely.union_all([shapely.make_valid(shapely.Polygon(np.array(g[0]) - O)).buffer(1.2 if q["cleabs"].endswith("303216681") else .6) for q, g in batiments_topo() if q["cleabs"] in m])      # 1,2 m au Sillon de Bretagne : un mur simplifié du lointain s'y écarte d'un mètre de l'emprise


LOT = 1500.; lot = lambda m: tuple(int((A["boites"][m][k] + A["boites"][m][k + 2]) // 2 // LOT) for k in (0, 1)); LOTS = sorted({lot(m) for m in A["boites"]}); I["lots"] = [{"b": None, "h": 0, "bati": False, "arbres": []} for _ in LOTS]


def etend(k, p):                                                    # la boîte d'un lot, dans le repère de la page : x0, z0, x1, z1, et son sommet
    q = I["lots"][k]; b = [float(p[:, 0].min()), float(-p[:, 1].max()), float(p[:, 0].max()), float(-p[:, 1].min())]; v = q["b"] or b; q["b"] = [round(f(x, y), 1) for f, x, y in zip((min, min, max, max), v, b)]; q["h"] = round(max(q["h"], float(p[:, 2].max())), 1)


MASQUE = masque()


def pieces(v, f, morceaux, coupe=None):                             # chaque morceau reçoit ses propres sommets
    P, F, M, n, a = [], [], [], 0, 0
    for q in morceaux:
        if not q["n"]: continue
        u, i = np.unique(f.ravel()[q["a"]:q["a"] + q["n"]], return_inverse=True); P.append(u); F.append(i.ravel() + n); M.append({**q, "a": a}); n += len(u); a += q["n"]
    return np.concatenate(P), np.concatenate(F), M


def recolle(x):                                                     # dans les carrés, le sol détaillé réduit remplace la photo brute : même teinte, sans ombres, donc pas de saut quand un carré se charge
    im = Image.open(S + x["f"]).convert("RGB"); b = x["boite"]; k = im.width / (b[2] - b[0])
    for n in livres:
        o = centre(n); q = [round((o[0] - 250 - b[0]) * k), round((b[3] - o[1] - 250) * k), round((o[0] + 250 - b[0]) * k), round((b[3] - o[1] + 250) * k)]
        if q[0] >= -1 and q[1] >= -1 and q[2] <= im.width + 1 and q[3] <= im.height + 1: im.paste(Image.open(f"{T}{n}/sol_2048.webp").convert("RGB").resize((q[2] - q[0], q[3] - q[1]), Image.LANCZOS).point(lambda v: v * .885), q[:2])      # la page assombrit d'autant le sol détaillé
    return im


def terrain():                                                      # chaque morceau porte la photo la plus fine qui le couvre
    q = np.load(S + "alentour_sol.npz"); v, f = q["v"].astype("f8"), q["f"].astype("i8"); N = lisse(v, f); k, i, M = pieces(v, f, A["morceaux_sol"]); p = v[k]; uv = np.zeros((len(p), 2)); L = sorted(A["photos"], key=lambda x: (x["boite"][2] - x["boite"][0]) / x["px"][0]); d = 0
    for m in M:
        s = np.unique(i[m["a"]:m["a"] + m["n"]]); b0, b1 = p[s, :2].min(0), p[s, :2].max(0); c = next(j for j, x in enumerate(L) if b0[0] >= x["boite"][0] - 1 and b0[1] >= x["boite"][1] - 1 and b1[0] <= x["boite"][2] + 1 and b1[1] <= x["boite"][3] + 1); b = L[c]["boite"]; m["p"] = c; uv[s] = np.column_stack([(p[s, 0] - b[0]) / (b[2] - b[0]), (b[3] - p[s, 1]) / (b[3] - b[1])])
    ecrit(W + "sol.bin", p, uv, N[k], np.ones(len(p)), np.zeros(len(p), int), i, M, True); I["photos"] = []
    for f in glob.glob(W + "photo*.webp"): os.remove(f)
    for j, x in enumerate(L): t = 3072 if x["f"] == "alentour.jpg" else 4096; image(recolle(x), W + f"photo{j}", (t, 2048), 74); b = x["boite"]; I["photos"].append({"f": f"photo{j}_{t}.webp", "b": [b[0], -b[3], b[2], -b[1]]})
    b = A["boite"]; X, Y = np.arange(b[0] + 4, b[2], 8), np.arange(b[3] - 4, b[1], -8); h = LinearNDInterpolator(v[:, :2], v[:, 2], fill_value=6)(*np.meshgrid(X, Y)); z = float(np.floor(max(h.min(), 0))); dz = max(.1, float(np.ceil((h.max() - z) / 255 * 100) / 100))
    open(W + "relief.bin", "wb").write(gzip.compress(np.clip(np.round((h - z) / dz), 0, 255).astype("u1").tobytes(), 9)); I["relief"] = {"x0": b[0], "z0": -b[3], "pas": 8, "l": len(X), "h": len(Y), "dz": dz, "z": z}


def batiments():
    q = np.load(S + "alentour_bati.npz"); t = q["tri"].astype("f8"); c = q["couleur"].astype(int); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); mo = q["morceau"]; noms = A["morceaux_bati"]; k = ~shapely.contains_xy(MASQUE, *t.mean(1)[:, :2].T); t, c, n, mo = t[k], c[k], n[k], mo[k]; o = np.argsort(mo, kind="stable"); t, c, n, mo = t[o], c[o], n[o], mo[o]; co = np.column_stack([c[:, 0] * 256 + c[:, 1], c[:, 2] * 256])
    qui = np.array([LOTS.index(lot(m)) for m in noms])[mo]
    for l in np.unique(qui): s = qui == l; lot_bati(int(l), t[s], c[s], n[s], mo[s], co[s], noms)


def lot_bati(l, t, c, n, mo, co, noms):
    p = t.reshape(-1, 3); r = lambda x: np.repeat(x, 3, 0); _, i0, inv = np.unique(np.column_stack([np.round(p / .08), np.round(r(n) * 20), r(c), r(mo)]).astype("i8"), axis=0, return_index=True, return_inverse=True); d = np.searchsorted(mo, np.arange(len(noms) + 1)) * 3
    etend(l, p); I["lots"][l]["bati"] = True; ecrit(W + f"bati_{l}.bin", p[i0], r(co)[i0], None, np.ones(len(i0)), np.zeros(len(i0), int), inv.ravel(), [{"m": m, "a": int(d[k]), "n": int(d[k + 1] - d[k])} for k, m in enumerate(noms) if d[k + 1] > d[k]], True)


def eau():                                                          # la rive des carrés est celle du LiDAR, celle du lointain vient de la carte : une seule nappe couvre les deux, la terre cache le surplus
    e = json.load(open(S + "alentour_eau.json")); lire = lambda p, o: shapely.make_valid(shapely.Polygon(np.array(p[0]) + o, [np.array(h) + o for h in p[1:]])); G = [lire(p, [0, 0]) for p in e["polygones"]]
    bo = shapely.box(-3300, -3350, 5700, 5650)      # au-delà, l'eau est celle de metropole.py
    for n in livres: G += [shapely.intersection(lire(p, centre(n)), bo) for p in json.load(open(f"{T}{n}/eau.json"))["polygones"]]
    g = shapely.simplify(shapely.union_all(shapely.buffer(G, 1.5, join_style="mitre")), .4); anneaux = lambda g: [[[[round(x, 1), round(y, 1)] for x, y in r.coords[:-1]] for r in [q.exterior, *(h for h in q.interiors if shapely.Polygon(h).area > 40)]] for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 20]
    ici = shapely.union_all([shapely.box(*(np.array(CADRES[n]) - [*O, *O])) for n in livres if n in HORS]) if set(livres) & set(HORS) else shapely.Polygon()      # hors de l'emprise, metropole.py dessine déjà les plans d'eau d'au moins 1000 m² : seuls les petits, sous un carré détaillé, viennent d'ici
    def garde(p): d = shapely.difference(p, bo); return p if d.is_empty else shapely.union_all([shapely.intersection(p, bo), shapely.intersection(d, ici) if p.area < 1000 else shapely.Polygon()])
    H = [{"niveau": z, "polygones": anneaux(shapely.difference(garde(shapely.transform(p, lambda c: c - O[:2])).buffer(.4, join_style="mitre"), g))} for z, p in plans()]      # Erdre, canal, douves, étangs : chacun à son niveau
    json.dump({"niveau": e["niveau"], "polygones": anneaux(g), "hauts": [h for h in H if h["polygones"]]}, open(W + "eau.json", "w"), separators=(",", ":"))


def arbres():
    q = np.load(S + "arbres_loin.npz"); a = q["a"].astype("f8"); mo = q["morceau"]; noms = A["morceaux_arbres"]; o = np.argsort(mo, kind="stable"); a, mo = a[o], mo[o]; d = np.searchsorted(mo, np.arange(len(noms) + 1))      # x, y, pied, hauteur, rayon, teinte 0..1
    qui = np.array([LOTS.index(lot(m)) for m in noms])[mo]
    for l in np.unique(qui): s = qui == l; etend(int(l), np.c_[a[s][:, :2], a[s][:, 2] + a[s][:, 3]]); lot_arbres(int(l), a[s], mo[s], noms)
    I["arbresLoin"] = len(a)


def lot_arbres(l, a, mo, noms):
    d = np.searchsorted(mo, np.arange(len(noms) + 1)); open(W + f"arbres_{l}.bin", "wb").write(gzip.compress(np.column_stack([np.round(a[:, :2] * 4), np.round(a[:, 2] * 20)]).astype("<i2").tobytes() + np.column_stack([np.round(np.clip(a[:, 3] * 4, 0, 255)), np.round(np.clip(a[:, 4] * 8, 0, 255)), np.clip(a[:, 5], 0, 1) * 255, 0 * a[:, 0]]).astype("u1").tobytes(), 9)); I["lots"][l]["arbres"] = [{"m": m, "a": int(d[k]), "n": int(d[k + 1] - d[k])} for k, m in enumerate(noms) if d[k + 1] > d[k]]


def boite_glb(b):                                                   # emprise d'un modèle, dans le repère de la page : x0, z0, x1, z1 ; les copies d'une même pièce comptent
    n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n]); data = b[28 + n:]; P = []
    def lit_(i): a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; k = {"VEC3": 3, "VEC4": 4}[a["type"]]; return np.frombuffer(data, "<f4", a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    def tourne(q, p): u = q[..., :3]; t = 2 * np.cross(u, p); return p + q[..., 3:] * t + np.cross(u, t)
    def noeud(i, f):
        o = g["nodes"][i]; M = np.array(o["matrix"]).reshape(4, 4).T if "matrix" in o else None; t, q, s = np.array(o.get("translation", [0, 0, 0]), float), np.array(o.get("rotation", [0, 0, 0, 1]), float), np.array(o.get("scale", [1, 1, 1]), float)
        h = lambda p: f(p @ M[:3, :3].T + M[:3, 3] if M is not None else tourne(q, p * s) + t)
        if "mesh" in o:
            for m in g["meshes"][o["mesh"]]["primitives"]:
                a = g["accessors"][m["attributes"]["POSITION"]]; c = np.array([[a[["min", "max"][x >> k & 1]][k] for k in range(3)] for x in range(8)], float); e = o.get("extensions", {}).get("EXT_mesh_gpu_instancing", {}).get("attributes")
                if e: N = len(lit_(next(iter(e.values())))); T_, Q, S_ = (lit_(e[k]).astype(float) if k in e else np.tile(d, (N, 1)) for k, d in (("TRANSLATION", [0., 0, 0]), ("ROTATION", [0., 0, 0, 1]), ("SCALE", [1., 1, 1]))); c = (tourne(Q[:, None], c[None] * S_[:, None]) + T_[:, None]).reshape(-1, 3)
                P.append(h(c))
        for j in o.get("children", []): noeud(j, h)
    for i in g["scenes"][g.get("scene", 0)]["nodes"]: noeud(i, lambda p: p)
    P = np.concatenate(P); return [round(float(v), 1) for v in (P[:, 0].min(), P[:, 2].min(), P[:, 0].max(), P[:, 2].max())]


def reste():
    c, types = {}, []; aire = reel = 0
    for n in livres:
        d = json.load(open(f"{T}{n}/arbres.json")) if os.path.exists(f"{T}{n}/arbres.json") else {"types": [], "a": []}; types += [t for t in d["types"] if t not in types]; c[n] = collections.Counter(d["types"][a[5]] for a in d["a"]); i = json.load(open(f"{T}{n}/info.json")); aire += i.get("aire", 0); reel += i.get("aire", 0) * i["reel"]
    ce = {n: np.array(centre(n)) for n in livres}; B = np.array(list(ce.values())); cases = [np.array([x, y]) for x in np.arange(B[:, 0].min() - 2000, B[:, 0].max() + 2001, 500) for y in np.arange(B[:, 1].min() - 2000, B[:, 1].max() + 2001, 500)]; M = collections.Counter()
    for q in cases:                                                 # la réserve d'arbres de la page : le plus grand nombre qu'elle peut charger à la fois (900 m de rayon et sa marge, voir carres.js), pas le total de la métropole
        for t, v in sum((c[n] for n, p in ce.items() if np.hypot(*(p - q)) < 1900), collections.Counter()).items(): M[t] = max(M[t], v)
    I["types"] = [[t, M[t]] for t in types]; I["reel"] = round(reel / aire, 4) if aire else None; I["batiments"] = sum(len(json.load(open(f"{T}{n}/info.json"))["batiments"]) for n in livres); I["modeles"] = []
    for src, dst in ((D + "essai/arbres.glb", "arbres.glb"), (S + "ponts.glb", "ponts.glb"), (D + "essai/emblemes.glb", "emblemes.glb"), *((f, os.path.basename(f)) for f in sorted(glob.glob(S + "emblemes_*.glb")))):
        if os.path.exists(src): o = open(src, "rb").read(); open(W + dst + ".bin", "wb").write(gzip.compress(o, 9)); os.path.exists(W + dst) and os.remove(W + dst); I["modeles"] += [{"f": dst, "b": boite_glb(o)}] if dst != "arbres.glb" else []


def marche():                                                       # les tabliers où l'on marche : une ligne par coupe, bord gauche, bord droit, altitude
    f = S + "ponts.json"; I["tabliers"] = []
    for t in json.load(open(f))["tabliers"] if os.path.exists(f) else []:
        if "rail" in t["nom"].lower() or "ferroviaire" in t["nom"].lower(): continue
        A_ = np.array(t["axe"]); d = np.diff(A_, axis=0); sa = t["s_axe"] + np.r_[0, np.cumsum(np.hypot(*d.T))]; K = np.array(t["coupes"]); u = d / np.hypot(*d.T)[:, None]; i = np.clip(np.searchsorted(sa, K[:, 0], "right") - 1, 0, len(u) - 1); c = A_[i] + u[i] * (K[:, 0] - sa[i])[:, None]; n = np.c_[-u[i][:, 1], u[i][:, 0]]
        I["tabliers"].append(np.round(np.c_[c + n * K[:, 1:2], c + n * K[:, 2:3], K[:, 3]], 2).tolist())


def lampes():                                                       # têtes des lampadaires : int16 x, y (1/4 m), z (1/20 m)
    f, g = S + "luminaires.json", S + "ponts.json"; L = [(q["x"], q["y"], q["z"] + q["h"]) for k in (f, S + "luminaires_metropole.json") if os.path.exists(k) for q in json.load(open(k))]      # le second : jumeau_eclairage.py, les carrés hors du centre
    with rasterio.open(D + "MNT_nantes.tif") as r: N = nefs(); L += [(x, y, float(z[0]) + h) for (x, y, h), z in zip(N, r.sample([(x + O[0], y + O[1]) for x, y, _ in N]))]
    for t in json.load(open(g))["tabliers"] if os.path.exists(g) else []:
        A_ = np.array(t["axe"]); d = np.diff(A_, axis=0); sa = t["s_axe"] + np.r_[0, np.cumsum(np.hypot(*d.T))]; K = np.array(t["coupes"]); u = d / np.hypot(*d.T)[:, None]
        for q in t["mats"]: i = int(np.clip(np.searchsorted(sa, q[0], "right") - 1, 0, len(u) - 1)); c = A_[i] + u[i] * (q[0] - sa[i]) + np.array([-u[i][1], u[i][0]]) * q[1]; L.append((c[0], c[1], float(np.interp(q[0], K[:, 0], K[:, 3])) + q[2]))
    a = np.array(L); a = a[np.isfinite(a).all(1)]; assert np.abs(a * [2, 2, 20]).max() < 32767; open(W + "lampes.bin", "wb").write(gzip.compress(np.round(a * [2, 2, 20]).astype("<i2").tobytes(), 9)); I["lampes"] = len(a)


for f in glob.glob(W + "bati*.bin") + glob.glob(W + "arbres*.bin"):  # la livraison précédente : ses lots n'ont plus le même contour
    if not f.endswith(".glb.bin"): os.remove(f)
for f in (terrain, batiments, eau, arbres, reste, marche, lampes): f()
json.dump(I, open(W + "ile.json", "w"), ensure_ascii=False, separators=(",", ":")); print(len(livres), "carrés,", I["batiments"], "bâtiments, arbres :", dict((t, n) for t, n in I["types"]), "\npoids :", {f: os.path.getsize(W + f) // 1024 for f in sorted(os.listdir(W))}, "Ko")
