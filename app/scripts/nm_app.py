"""Fichiers de l'application web pour Nantes Métropole entière (24 communes, 43,2 × 28,8 km).

    python app/scripts/nm_app.py [grille eau fond sol bati reseau]        (tout par défaut ; lancer « grille » en premier)

Entrées : data/nm (telechargement/download_metropole.py), data/nm/acc_4m.npy et talwegs_4m[_bati].geojson (simulation/nantes/nm_talwegs.py).

  grille  app/site/grille_a.png   R,G = relief sur 16 bits : z = ((R << 8) | G) / 500 − 10 (m NGF) ; B = part imperméable × 255
          app/site/grille_b.png   R = part bâtie × 255 ; G = masque : 1 Loire (niveau imposé), 2 entrée de la Sèvre,
                                  4 eau permanente, 8 Erdre (plan d'eau tenu par l'écluse Saint-Félix)
          app/site/meta.json      emprise, pas (30 m), stations, marée (reprise telle quelle), étiquettes, dalles du fond
  eau     app/site/eau.png         masque de l'eau permanente (BD TOPO) au pas de 10 m, pour l'affichage seulement
  fond    app/site/fond_<ligne><colonne>.jpg   photo aérienne en couleurs naturelles, 4 m par pixel
  sol     app/site/sol.png        occupation du sol CoSIA en 7 classes (valeur = classe × 36), 6 m par pixel
  bati    app/site/bati.bin       emprises et hauteurs BD TOPO (voir app_batiments.py), coordonnées au pas de 1 m
  reseau  app/site/reseau.json, app/site/reseau_bati.json   axes de ruissellement et cours d'eau (voir app_reseau.py), pas de 4 m
"""
import json, os, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import shape, box
from shapely.ops import unary_union, transform as shp_transform
from pyproj import Transformer
import rasterio.features as rf
from rasterio.transform import from_origin
Image.MAX_IMAGE_PIXELS = None
D = "data/nm"; X0, Y0, X1, Y1 = json.load(open(f"{D}/meta.json"))["bbox_l93"]
DX = 30.0; W, H = int((X1 - X0) / DX), int((Y1 - Y0) / DX); TR = from_origin(X0, Y1, DX, DX); DOM = box(X0, Y0, X1, Y1)
what = sys.argv[1:] or ["grille", "eau", "fond", "sol", "bati", "reseau"]
t93 = Transformer.from_crs(4326, 2154, always_xy=True)
def feats(n): return [f for f in json.load(open(f"{D}/{n}.geojson"))["features"] if f["geometry"]]
def nom(f, mot):
    p = f["properties"]; return any(mot in str(p.get(k)) for k in ("cpx_toponyme_de_cours_d_eau", "cpx_toponyme_d_entite_de_transition", "cpx_toponyme_de_plan_d_eau", "toponyme"))

if "eau" in what:
    # masque fin de l'eau permanente (10 m), réservé à l'affichage : la grille de calcul (30 ou 60 m) dessine des berges en escalier
    # qui débordent sur les quais et les bâtiments. Surfaces BD TOPO non intermittentes, tramées à 5 m puis moyennées (bords adoucis).
    S = feats("surfaces_hydro"); PE = 5.0; we, he = int((X1 - X0) / PE), int((Y1 - Y0) / PE)
    g = unary_union([shape(f["geometry"]).buffer(0) for f in S if f["properties"].get("persistance") != "Intermittent" or f["properties"]["nature"] in ("Ecoulement naturel", "Canal")]).intersection(DOM)
    m = rf.rasterize([(g, 255)], out_shape=(he, we), transform=from_origin(X0, Y1, PE, PE), fill=0, dtype="uint8")
    m = m.reshape(he // 2, 2, we // 2, 2).mean((1, 3)).astype("u1"); Image.fromarray(m, "L").save("app/site/eau.png", optimize=True)
    print("eau.png", m.shape, os.path.getsize("app/site/eau.png") // 1024, "ko", "· %.1f km²" % (g.area / 1e6), flush=True)

if "grille" in what:
    k = int(DX / 2); m2 = np.load(f"{D}/mnt_2m.npy", mmap_mode="r"); z = np.empty((H, W), "f4"); zmin = np.empty((H, W), "f4")
    for i in range(0, H, 60):
        b = np.array(m2[i * k:(i + 60) * k], "f4"); b[b < -100] = np.nan; b = b.reshape(-1, k, W, k)
        with np.errstate(all="ignore"): z[i:i + 60] = np.nanmean(b, (1, 3)); zmin[i:i + 60] = np.nanmin(b, (1, 3))
    # les rus font moins de 30 m de large : on garde le fond du lit là où plus de 5 ha s'écoulent
    acc = np.load(f"{D}/acc_4m.npy", mmap_mode="r"); lit = np.zeros((H, W), bool)
    for i in range(0, acc.shape[0], 1000):
        r, c = np.nonzero(np.asarray(acc[i:i + 1000]) > 0.05); lit[((r + i) * 4 + 2) // 30, (c * 4 + 2) // 30] = True
    z = np.where(lit, 0.5 * z + 0.5 * zmin, z); z = np.nan_to_num(z, nan=float(np.nanmedian(z))).astype("f4"); zmin_ = np.maximum(np.nan_to_num(zmin, nan=0.0), -3.0); del zmin
    # fosses et artefacts du LiDAR sous l'eau (jusqu'à −76 m) : relevés à −3 m. Une fosse profonde reliée à la Loire
    # imposerait un pas de temps minuscule à toute la simulation sans rien changer à l'emprise inondée.
    z = np.maximum(z, -3.0)
    S = feats("surfaces_hydro"); T = feats("troncons_hydro")
    def raster(g, touch=False): return rf.rasterize([(g, 1)], out_shape=(H, W), transform=TR, fill=0, all_touched=touch).astype(bool)
    # les surfaces d'eau BD TOPO ne portent pas le nom du cours d'eau : on prend celles que traversent les tronçons nommés
    from shapely.strtree import STRtree
    SG = [shape(f["geometry"]).buffer(0) for f in S]; tree = STRtree(SG)
    COURS = [i for i, f in enumerate(S) if f["properties"]["nature"] in ("Ecoulement naturel", "Canal")]
    def lit_de(*mots):
        ax = unary_union([shape(f["geometry"]) for f in T if any(nom(f, m) for m in mots)])
        return unary_union([SG[i] for i in set(tree.query(ax, predicate="intersects").tolist()) & set(COURS)]).intersection(DOM)
    # rivières (Sèvre, Maine, Erdre, Cens…) : toutes les cases touchées par leur surface prennent l'altitude la plus basse,
    # celle de l'eau. Sinon une rivière de 30 m de large est coupée par ses berges et la crue met des jours à passer.
    cours = raster(unary_union([SG[i] for i in COURS]).intersection(DOM), True); z = np.where(cours, np.minimum(z, zmin_), z)
    gL = lit_de("la Loire"); loire = raster(gL)
    loire = ndimage.binary_erosion(loire, iterations=1) | ndimage.binary_opening(loire, iterations=2)
    ge = unary_union([lit_de("Erdre")] + [g for g, f in zip(SG, S) if nom(f, "Erdre")]).intersection(DOM).difference(gL)
    erdre = raster(ge) & ~loire; erdre_z = float(np.median(z[erdre])) if erdre.any() else 0.0
    cl = np.load(f"{D}/cosia_4m.npy")
    def part(m): return m.repeat(2, 0).repeat(2, 1).reshape(H, k, W, k).mean((1, 3), dtype="f4")
    bati = part(cl == 2); imp = np.clip(bati + part(cl == 1), 0, 1); eau = part(cl == 3) > 0.5; del cl
    perm = (raster(unary_union([g for g, f in zip(SG, S) if f["properties"].get("persistance") != "Intermittent"])) | eau | cours) & ~loire & ~erdre
    # entrées d'eau : la Sèvre Nantaise (et la Maine si elle la rejoint dans l'emprise) là où elle coupe le bord du domaine
    bord = DOM.exterior.buffer(3 * DX)
    sev = unary_union([shape(f["geometry"]) for f in T if nom(f, "Sèvre Nantaise") or nom(f, "la Maine")]).intersection(bord)
    sevre = raster(sev.buffer(45), True) & ~loire if not sev.is_empty else np.zeros((H, W), bool)
    print("Loire", int(loire.sum()), "· Erdre", int(erdre.sum()), "niveau %.2f m NGF" % erdre_z, "· eau permanente", int(perm.sum()),
          "· entrée Sèvre", int(sevre.sum()), None if sev.is_empty else [round(v) for v in sev.bounds],
          "· imperméable %.1f %% · bâti %.1f %%" % (imp.mean() * 100, bati.mean() * 100), "· z %.1f à %.1f" % (z.min(), z.max()), flush=True)
    z16 = np.clip(np.round((z + 10) * 500), 0, 65535).astype("u2")
    a = np.dstack([(z16 >> 8).astype("u1"), (z16 & 255).astype("u1"), np.round(imp * 255).astype("u1"), np.full((H, W), 255, "u1")])
    mk = (loire * 1 + sevre * 2 + perm * 4 + erdre * 8).astype("u1")
    b = np.dstack([np.round(bati * 255).astype("u1"), mk, np.zeros((H, W), "u1"), np.full((H, W), 255, "u1")])
    Image.fromarray(a, "RGBA").save("app/site/grille_a.png", optimize=True); Image.fromarray(b, "RGBA").save("app/site/grille_b.png", optimize=True)
    # étiquettes : les 24 communes, quelques lieux, les eaux
    L = []
    for f in json.load(open("data/nm_communes.geojson"))["features"]:
        g = shp_transform(t93.transform, shape(f["geometry"])); p = g.centroid if g.contains(g.centroid) else g.representative_point()
        L.append({"n": f["properties"]["nom"], "x": round(p.x), "y": round(p.y), "k": "commune"})
    old = json.load(open("data/nm/meta_app_v1.json"))                 # meta.json de la version Nantes Sud-Loire (marée, lieux, stations)
    L += [l for l in old["labels"] if l["k"] == "lieu" or l["n"] in ("La Loire", "La Sèvre Nantaise")]
    if not ge.is_empty:
        big = max(getattr(ge, "geoms", [ge]), key=lambda g: g.area); p = big.representative_point(); L.append({"n": "L'Erdre", "x": round(p.x), "y": round(p.y), "k": "eau"})
    gl = unary_union([g for g, f in zip(SG, S) if nom(f, "Grand Lieu")]).intersection(DOM)
    if not gl.is_empty and gl.area > 2e5:
        p = gl.representative_point(); L.append({"n": "Lac de Grand-Lieu", "x": round(p.x), "y": round(p.y), "k": "eau"})
    seen = set(); L = [l for l in L if not (l["n"] in seen or seen.add(l["n"]))]
    # stations : mêmes points que la première version de l'application (Sèvre à Vertou, Loire au pont Anne de Bretagne) ;
    # pour Vertou on prend la cellule la plus basse à moins de 60 m, c'est-à-dire le lit de la Sèvre
    ob = old["bbox"]; vy = ob[3] - (old["vertou"][0] + .5) * old["dx"]; vx = ob[0] + (old["vertou"][1] + .5) * old["dx"]
    r0, c0 = int((Y1 - vy) / DX), int((vx - X0) / DX); w = z[r0 - 2:r0 + 3, c0 - 2:c0 + 3]; dr, dc = np.unravel_index(w.argmin(), w.shape)
    M = {"bbox": [X0, Y0, X1, Y1], "W": W, "H": H, "dx": DX, "anne_x": old["anne_x"], "vertou": [int(r0 - 2 + dr), int(c0 - 2 + dc)],
         "erdre_z": round(erdre_z, 2), "tide": old["tide"], "view": [X0, Y0, X1, Y1], "tiles": [3, 2], "bq": 1, "labels": L}
    json.dump(M, open("app/site/meta.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("grille", W, H, "· lits %.1f %%" % (lit.mean() * 100), "·", len(L), "étiquettes", flush=True)

M = json.load(open("app/site/meta.json"))

if "fond" in what:
    # photo aérienne en couleurs naturelles, 4 m par pixel (l'application charge la haute définition à la demande quand on zoome)
    o = np.asarray(Image.open(f"{D}/ortho_4m.jpg")); hh, ww = o.shape[:2]
    nx, ny = M["tiles"]; tw, th = ww // nx, hh // ny
    for ty in range(ny):
        for tx in range(nx): Image.fromarray(o[ty * th:(ty + 1) * th, tx * tw:(tx + 1) * tw]).save(f"app/site/fond_{ty}{tx}.jpg", quality=88, optimize=True)
    print("fond", nx, "×", ny, "dalles de", tw, "×", th, "·", sum(os.path.getsize(f"app/site/fond_{j}{i}.jpg") for j in range(ny) for i in range(nx)) // 1024, "Ko", flush=True)

if "sol" in what:
    cl = np.load(f"{D}/cosia_4m.npy"); R = 6
    ri = (np.arange(int((Y1 - Y0) / R)) * R + R // 2) // 4; ci = (np.arange(int((X1 - X0) / R)) * R + R // 2) // 4
    s = cl[np.ix_(ri, ci)]; Image.fromarray(s * 36, "L").save("app/site/sol.png", optimize=True)
    print("sol.png", s.shape, os.path.getsize("app/site/sol.png") // 1024, "Ko", flush=True)

if "bati" in what:
    out = []; AMIN = float(os.environ.get("AMIN", 30))
    for f in feats("batiments"):
        g = shape(f["geometry"]); h = f["properties"].get("hauteur") or 4.0
        if not DOM.contains(g.centroid): continue
        for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
            p = p.simplify(1.2)
            if p.geom_type != "Polygon" or p.area < AMIN: continue
            xy = list(p.exterior.coords)[:-1]
            if not 3 <= len(xy) <= 60: continue
            q = [(min(max(round(x - X0), 0), 65535), min(max(round(y - Y0), 0), 65535)) for x, y, *_ in xy]
            q = [c for i, c in enumerate(q) if c != q[i - 1]]
            if len(q) < 3: continue
            out.append(struct.pack("<BB", len(q), min(max(round(h * 2), 4), 255)) + b"".join(struct.pack("<HH", *c) for c in q))
    open("app/site/bati.bin", "wb").write(struct.pack("<I", len(out)) + b"".join(out))
    print(len(out), "bâtiments", os.path.getsize("app/site/bati.bin") // 1024, "Ko", flush=True)

if "reseau" in what or "cours" in what:
    Q = 4.0; KMIN = float(os.environ.get("KMIN", 0)); mkg = np.asarray(Image.open("app/site/grille_b.png"))[..., 1]; LO = (mkg & 9) > 0
    def fleuve(g):                                      # dans le lit de la Loire ou de l'Erdre : pas un axe de ruissellement
        pts = [c for l in ([g] if g.geom_type == "LineString" else g.geoms) for c in l.coords]
        i = [min(max(int((Y1 - c[1]) / DX), 0), H - 1) for c in pts]; j = [min(max(int((c[0] - X0) / DX), 0), W - 1) for c in pts]
        return LO[i, j].mean() > 0.3
    def enc(g, tol):
        g = g.intersection(DOM).simplify(tol); out = []
        for l in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
            if l.geom_type != "LineString" or l.length < 12: continue
            p0 = None; a = []
            for x, y, *_ in l.coords:
                q = (round((x - X0) / Q), round((y - Y0) / Q))
                if p0 is None: a += q
                elif q != p0: a += [q[0] - p0[0], q[1] - p0[1]]
                p0 = q
            if len(a) >= 4: out.append(a)
        return out
    S = []; SK = []; FT = [f for f in feats("troncons_hydro") if f["properties"]["nature"] not in ("Lac", "Marais", "Mare")]
    # cours d'eau sélectionnables : les tronçons nommés sont regroupés par nom. Les tronçons sans nom sont regroupés par petits réseaux
    # connexes (moins de 3 km en tout) ; au-delà (marais, fossés), par bief entre deux confluences. Chaque groupe sans nom porte
    # un identifiant stable (le plus petit identifiant BD TOPO de ses tronçons), auquel les habitants peuvent attacher un nom.
    import collections
    par = list(range(len(FT)))
    def trouve(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    topo = lambda f: (f["properties"].get("cpx_toponyme_de_cours_d_eau") or "").split("|")[0].split("/")[0].strip()
    noeuds = collections.defaultdict(list)
    for i, f in enumerate(FT):
        for k in ("lien_vers_noeud_hydrographique_ini", "lien_vers_noeud_hydrographique_fin"):
            if f["properties"].get(k): noeuds[f["properties"][k]].append(i)
    def unir(bief):
        for v in noeuds.values():
            u = [i for i in v if not topo(FT[i])]
            if len(u) >= 2 and (not bief or len(v) == 2):
                for i in u[1:]: par[trouve(i)] = trouve(u[0])
    unir(False); lg = collections.Counter()
    for i, f in enumerate(FT):
        if not topo(f): lg[trouve(i)] += shape(f["geometry"]).length
    grands = {r for r, l in lg.items() if l > 3000}; r1 = [trouve(i) for i in range(len(FT))]; par = list(range(len(FT))); unir(True)
    cle = {}
    for i, f in enumerate(FT):
        if topo(f): cle[i] = "n:" + topo(f)
        else: cle[i] = ("b", trouve(i)) if r1[i] in grands else ("r", r1[i])
    ident = collections.defaultdict(lambda: "~"); km = collections.Counter()
    for i, f in enumerate(FT): ident[cle[i]] = min(ident[cle[i]], f["properties"]["cleabs"]); km[cle[i]] += shape(f["geometry"]).length / 1000
    for i, f in enumerate(FT):
        p = f["properties"]; n = p["nature"]; g = shape(f["geometry"])
        if fleuve(g): continue
        c = 2 if n == "Conduit buse" else 1 if p["persistance"] == "Intermittent" else 0
        for a in enc(g, 3): S.append([c] + a); SK.append(cle[i])
    GI = {k: j for j, k in enumerate(dict.fromkeys(SK))}
    json.dump({"g": [GI[k] for k in SK], "n": [k[2:] if isinstance(k, str) else 0 for k in GI], "id": ["" if isinstance(k, str) else ident[k].replace("TRON_EAU", "").lstrip("0") for k in GI],
               "km": [round(km[k], 2) for k in GI]}, open("app/site/cours.json", "w"), separators=(",", ":"), ensure_ascii=False)
    print("app/site/cours.json", len(SK), "tronçons", len(GI), "cours d'eau dont", sum(1 for k in GI if not isinstance(k, str)), "sans nom", os.path.getsize("app/site/cours.json") // 1024, "Ko", flush=True)
    for bat in ((False, True) if "reseau" in what else ()):
        T = []; E = []
        for f in json.load(open(f"{D}/talwegs_4m" + ("_bati" if bat else "") + ".geojson"))["features"]:
            g = shape(f["geometry"]); pr = f["properties"]
            if pr["km2"] < KMIN or fleuve(g): continue
            for a in enc(g, 4): T.append([round(pr["km2"], 3)] + a); E.append(round(pr["eff"], 4))
        out = "app/site/reseau_bati.json" if bat else "app/site/reseau.json"
        json.dump({"q": Q, "t": T, "e": E} if bat else {"q": Q, "t": T, "e": E, "s": S}, open(out, "w"), separators=(",", ":"))
        print(out, len(T), "axes", len(S), "tronçons", os.path.getsize(out) // 1024, "Ko", flush=True)
