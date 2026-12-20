"""Les Bandes d'en Haut et leurs vallées en 3D, façon « dessin » (comme Lozemond) : une seule vue, l'eau de l'été et l'eau de l'hiver ensemble.

    python cartes/redon/redon_3d.py prepare      ->  data/redon_3d/ (relief, texture peinte, arbres, bâtiments, repères)
    python cartes/redon/redon_3d.py lointain     ->  data/redon_3d/lointain.* (le pourtour à 5 m, pour la perspective et le film)
    python cartes/redon/redon_3d.py rendu        ->  data/redon_3d/vue.png (Blender en arrière-plan ; ESSAI=1 : au quart, peu de passes)
    python cartes/redon/redon_3d.py affiche      ->  out/france/redon_bandes_3d_A3.png, .pdf, _apercu.jpg

Le cadre : 8,4 × 5,94 km autour des Bandes d'en Haut, d'Allaire à Redon, de Saint-Jean-la-Poterie à Saint-Perreux ; le modèle de
cartes/redon/redon_zoom.py (ZOOM=large) au pas de 2 m : relief LiDAR HD, occupation du sol CoSIA et registre parcellaire, niveaux des quatre stations.
  - le sol peint en aplats francs (cultures blondes, prairies vertes, landes, sol nu, routes), des courbes de niveau tous les 5 m (20 m plus fortes) ;
  - l'eau de l'été (rivières, canal, étangs et ce que le niveau d'août recouvre) en bleu soutenu ; ce que la crue de chaque hiver ajoute,
    en trois bleus clairs selon la hauteur d'eau ; la limite de la crue de janvier 2025 en trait brun rouge ; les fossés du marais ;
  - un arbre par houppier du LiDAR de surface (une boule, un cône pour les conifères) ; les maisons de la BD TOPO à toit d'ardoise à deux pans,
    rouges quand l'eau vient à leur pied un hiver sur deux ; les grands bâtiments en toit plat ;
  - vue du sud, de biais et sans perspective, le relief grossi EXAG fois (4), arbres et maisons HAUT fois (1,5) ; le bord sud coupé net.
"""
import json, os, subprocess, sys, time
import numpy as np

from redon_3d_cadres import C3, NOM3D                               # CADRE3D=bandes (8,4 × 5,94 km, A3) ou grand (le grand Redon, 14,4 × 10,18 km, A1)
VD = C3["vd"]; os.makedirs(VD, exist_ok=True); CADRE = C3["cadre"]
EXAG, HAUT = float(os.environ.get("EXAG", 4)), float(os.environ.get("HAUT", 1.5))
BLENDER = os.environ.get("BLENDER", "/Volumes/Blender/Blender.app/Contents/MacOS/Blender")
ESSAI = bool(os.environ.get("ESSAI")); PX = C3["px_essai"] if ESSAI else C3["px"]
SOL = {"cultures": "#ecd88f", "prairies": "#a9cf80", "arbres": "#86b56c", "landes": "#d4be6e", "nu": "#ded6c6", "route": "#c8c0b4", "bati": "#e4dccf"}
BLEU_ETE, BLEUS, ROUGE, BORD25 = "#2f6fc8", ["#cfe6f7", "#a2ccef", "#70a9e3"], "#c8442f", "#a8402a"
QUOI = sys.argv[1:] or ["prepare", "rendu", "affiche"]
t0 = time.time(); log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], "f4") / 255


def prepare():
    os.environ["ZOOM"] = C3["zoom"]
    from PIL import Image, ImageDraw
    from scipy import ndimage
    from shapely.geometry import box, shape
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    import redon_zoom as Zm
    M = Zm.M; R = Zm.RES; XA, YA, XB, YB = CADRE
    i0, j0 = int((Zm.YB - YB) / R), int((XA - Zm.XA) / R); H, W = int((YB - YA) / R), int((XB - XA) / R)
    cp = lambda a: a[i0:i0 + H, j0:j0 + W]
    Z = cp(Zm.Z1).copy(); H_E = cp(Zm.inonde1(M.ETE)[0]); H_H = cp(Zm.R["hiver"]); H_25 = cp(Zm.R["2025"])
    LIT, PLANS = cp(Zm.LIT1), cp(Zm.PLANS1); ETE = np.isfinite(H_E) | LIT | PLANS
    px_min = int(0.3e4 / R ** 2)
    def nettoie(m):
        m = ndimage.binary_closing(ndimage.binary_opening(m, iterations=1), iterations=2)
        lab, n = ndimage.label(m); t_ = np.bincount(lab.ravel()); t_[0] = 0; m = (t_ >= px_min)[lab]
        lab, n = ndimage.label(~m); t_ = np.bincount(lab.ravel()); petit = t_ < px_min; petit[0] = False; return m | petit[lab]
    HIV = nettoie(np.isfinite(H_H)) & ~ETE
    CL = np.digitize(ndimage.gaussian_filter(np.nan_to_num(H_H), 1.5), [0.5, 1.0])

    # le sol : l'occupation du sol en aplats francs (CoSIA, corrigée par le registre parcellaire, comme les cartes)
    cos = cp(np.load(f"{Zm.D1}/cosia_{R}m.npy")); nom = M.CLS[cos]
    TR = from_origin(XA, YB, R, R); cad = box(XA, YA, XB, YB)
    rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in M.geo(f"{M.D}/rpg.geojson")
                     if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit() and shape(f["geometry"]).intersects(cad)], (H, W), transform=TR, dtype="u1")
    nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"
    nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
    T = np.zeros((H, W, 3), "f4")
    for m_, c_ in SOL.items(): T[nom == m_] = rgb(c_)
    T[cos == 7] = rgb("#6f9f62")                                    # sous les conifères, un peu plus sombre
    g_ = np.random.default_rng(1).normal(0, 1, (H // 4 + 1, W // 4 + 1)).astype("f4")   # un grain doux, qui casse les aplats
    T *= 1 + 0.025 * np.kron(ndimage.gaussian_filter(g_, 1.0), np.ones((4, 4), "f4"))[:H, :W, None]
    del nom, rpg
    # les courbes de niveau : tous les 5 m, plus fortes tous les 20 m, d'une encre qui fonce la couleur du sol ; pas dans l'eau ni dans le marais
    zl = ndimage.gaussian_filter(Z, 2.0); gy, gx = np.gradient(zl, float(R)); pente = np.maximum(np.hypot(gx, gy) * R, 0.02); del gx, gy
    a = np.zeros((H, W), "f4")
    for e, larg, force in ((5.0, 1.1, 0.40), (20.0, 1.8, 0.60)):
        f = zl / e; dist = np.abs(f - np.rint(f)) * e / pente; a = np.maximum(a, np.clip(larg / 2 + 0.5 - dist, 0, 1) * force)
    a_nu = a.copy(); a_nu[ETE | (zl < 4)] = 0; a[ETE | HIV | (zl < 4)] = 0; encre = np.array([0.50, 0.36, 0.26], "f4")
    T_nu = T * (1 - a_nu[..., None]) + T * encre * a_nu[..., None]; T_nu[ETE] = rgb(BLEU_ETE); del a_nu   # pour le film : le sol sans l'eau d'hiver
    T = T * (1 - a[..., None]) + T * encre * a[..., None]
    # l'eau : l'hiver en trois bleus clairs, posés presque opaques ; l'été en bleu soutenu
    for k, c in enumerate(BLEUS):
        m_ = HIV & (CL == k); T[m_] = T[m_] * 0.12 + rgb(c) * 0.88
    T[ETE] = rgb(BLEU_ETE)
    # la texture deux fois plus fine que le relief, pour les traits : le bord de l'eau d'hiver, les fossés, la crue de 2025
    K = C3["K"]; im = Image.fromarray((np.clip(T, 0, 1) * 255).astype("u1")).resize((W * K, H * K), Image.BICUBIC); dr = ImageDraw.Draw(im)
    pix = lambda c: [((x - XA) / R * K, (YB - y) / R * K) for x, y in c]
    for c in Zm.FOSSES: dr.line(pix(c), fill=BLEU_ETE, width=2)
    im_nu = Image.fromarray((np.clip(T_nu, 0, 1) * 255).astype("u1")).resize((W * K, H * K), Image.BICUBIC); del T_nu; dn = ImageDraw.Draw(im_nu)
    for c in Zm.FOSSES: dn.line(pix(c), fill=BLEU_ETE, width=2)
    im_nu.save(f"{VD}/sol_nu.png"); del im_nu, dn
    T = np.asarray(im).astype("f4") / 255; up = lambda m: np.kron(m, np.ones((K, K), bool))
    hb = up(HIV | ETE); bord = hb & ~ndimage.binary_erosion(hb, iterations=1) & ~up(ETE); T[bord] = T[bord] * 0.4 + rgb("#4f86c9") * 0.6
    b25 = up(ndimage.binary_closing(np.isfinite(H_25), iterations=3)); b25 = b25 & ~ndimage.binary_erosion(b25, iterations=C3["trait25"]); T[b25] = rgb(BORD25)   # 7 m en A3, 8 m en A1 : il se voit à l'échelle de l'affiche
    Image.fromarray((np.clip(T, 0, 1) * 255).astype("u1")).save(f"{VD}/sol.png"); log("sol.png", T.shape[:2])

    # les arbres : un par sommet local du LiDAR de surface (plus de 3 m), hors bâtiments et eau ; le rayon d'après la hauteur
    ss = cp(np.load(f"{Zm.D1}/sursol_{R}m.npy")).astype("f4") / 5; sl = ndimage.gaussian_filter(ss, 0.7)
    bat = cos == 0; pic = (sl == ndimage.maximum_filter(sl, size=3)) & (sl > 3.0) & ~bat & ~ETE & ~ndimage.binary_dilation(bat, iterations=2)
    pic &= np.isin(cos, (1, 4, 5, 7, 8, 9, 11, 12, 13, 15)) | (ss > 6)
    i, j = np.nonzero(pic); h = np.minimum(ss[i, j], 30.0); con = cos[i, j] == 7; r = np.clip(1.6 + 0.30 * h, 2.2, 7.5)
    np.savez(f"{VD}/arbres.npz", x=((j + 0.5) * R).astype("f4"), y=(YB - YA - (i + 0.5) * R).astype("f4"), sol=Z[i, j], h=h, r=r, con=con)
    log(f"{i.size} arbres ({con.sum()} conifères), hauteur médiane {np.median(h):.1f} m"); del ss, sl, cos

    # les bâtiments : à deux pans quand ils sont à peu près rectangles et petits, sinon toit plat ; leur sol, le plus bas du relief dessous
    feats = [f for f in M.BAT if shape(f["geometry"]).intersects(cad)]
    BID = rasterize([(shape(f["geometry"]), k + 1) for k, f in enumerate(feats)], (H, W), transform=TR, dtype="i4", all_touched=True)
    touche = lambda h_: set(np.unique(BID[(np.nan_to_num(h_, nan=-1) > 0) & (BID > 0)]).tolist()) - {0}
    tb = touche(H_H); B = []
    for k, f in enumerate(feats):
        g = shape(f["geometry"]).intersection(cad)
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon" or p.area < 8: continue
            p = p.simplify(0.5); c = np.asarray(p.exterior.coords)[:-1, :2]
            ii = np.clip(((YB - c[:, 1]) / R).astype(int), 0, H - 1); jj = np.clip(((c[:, 0] - XA) / R).astype(int), 0, W - 1)
            hh = f["properties"].get("hauteur") or 5.0; b = dict(z=float(Z[ii, jj].min()), h=float(min(hh, 25.0)), eau=(k + 1) in tb)
            rr = p.minimum_rotated_rectangle
            if 0.8 * rr.area < p.area < 450:
                q = np.asarray(rr.exterior.coords)[:4, :2]
                if np.hypot(*(q[1] - q[0])) < np.hypot(*(q[2] - q[1])): q = np.roll(q, -1, 0)   # q0q1 : le long côté
                b["toit"] = np.round(q - [XA, YA], 2).tolist()
            else: b["c"] = np.round(c - [XA, YA], 2).tolist()
            B.append(b)
    np.save(f"{VD}/relief.npy", Z)
    json.dump(dict(cadre=CADRE, pas=float(R), maille=C3["maille"], exag=EXAG, haut=HAUT, batiments=B), open(f"{VD}/donnees.json", "w"))
    log(f"{len(B)} bâtiments ({sum('toit' in b for b in B)} à deux pans), {sum(b['eau'] for b in B)} les pieds dans l'eau un hiver sur deux")
    inside = lambda x, y: XA < x < XB and YA < y < YB
    st = dict(ha_ete=float(ETE.sum() * Zm.A1), ha_hiver=float(HIV.sum() * Zm.A1), ha_cl=[float((HIV & (CL == k)).sum() * Zm.A1) for k in range(3)],
              ha_25=float(np.isfinite(H_25).sum() * Zm.A1), bat_hiver=len(tb), bat_25=len(touche(H_25)), bat=len(feats),
              niv=[float(sum(Zm.wk[k] * s[k] for k in M.ST)) for s in (M.ETE, M.HIVER, M.C25)], niv_redon=[float(s['redon']) for s in (M.ETE, M.HIVER, M.C25)], jours=float(Zm.JOURS.median()), jours_max=float(Zm.JOURS.max()),
              part={k: float(v) for k, v in Zm.part.items()}, marais_ha=float(Zm.MAR.sum() * Zm.A1),
              lieux=[(t, x, y) for t, x, y in Zm.LIEUX if inside(x, y)], grands=sorted(Zm.GRANDS), bandes=list(Zm.BANDES),
              rivieres=[(g_, x, y, a_) for g_, n_ in Zm.GROUPES.items() for x, y, a_ in Zm.place(n_, 2) if inside(x, y)])
    json.dump(st, open(f"{VD}/stats.json", "w"), ensure_ascii=False); log("stats.json")


def lointain():
    """Le pourtour, pour les vues en perspective et le film : tout le cadre de la carte de Redon (18 × 17 km, jusqu'à l'Île aux Pies au nord),
    relief à 5 m, peint de la même façon (sans courbes ni arbres en volume), l'eau de l'été et de l'hiver du modèle à 5 m (data/redon/eau.npz)."""
    from PIL import Image
    from scipy import ndimage
    from shapely.geometry import shape
    from rasterio.features import rasterize
    sys.path.insert(0, "simulation/redon")
    import redon_eau as M
    E = np.load(f"{M.D}/eau.npz"); cos = np.load(f"{M.D}/cosia_5m.npy"); nom = M.CLS[cos]
    rpg = rasterize([(shape(f["geometry"]), int(f["properties"]["code_group"])) for f in M.geo(f"{M.D}/rpg.geojson")
                     if f["geometry"] and str(f["properties"].get("code_group", "")).isdigit()], (M.H, M.W), transform=M.TR, dtype="u1")
    nom[np.isin(rpg, (17, 18, 19)) & np.isin(nom, ("cultures", "nu", "landes"))] = "prairies"
    nom[np.isin(rpg, (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 14, 15, 16, 24, 25, 26)) & (nom == "prairies")] = "cultures"
    T = np.zeros((M.H, M.W, 3), "f4")
    for m_, c_ in SOL.items(): T[nom == m_] = rgb(c_)
    T[np.isin(cos, (7, 8))] = rgb("#5f9650"); T[cos == 7] = rgb("#3f7444"); T[cos == 0] = rgb("#a9a29a")   # de loin, les bois en vert sombre, les bourgs en gris
    ETE = np.isfinite(E["ete"]) | M.LIT | M.PLANS; HIV = np.isfinite(E["hiver"]) & ~ETE
    T_nu = T.copy(); T_nu[ETE] = rgb(BLEU_ETE); Image.fromarray((np.clip(T_nu, 0, 1) * 255).astype("u1")).save(f"{VD}/lointain_nu.png"); del T_nu
    CL = np.digitize(ndimage.gaussian_filter(np.nan_to_num(E["hiver"]), 1.0), [0.5, 1.0])
    for k, c in enumerate(BLEUS):
        m_ = HIV & (CL == k); T[m_] = T[m_] * 0.12 + rgb(c) * 0.88
    T[ETE] = rgb(BLEU_ETE)
    b25 = ndimage.binary_closing(np.isfinite(E["2025"]), iterations=2); T[b25 & ~ndimage.binary_erosion(b25, iterations=1)] = rgb(BORD25)
    Image.fromarray((np.clip(T, 0, 1) * 255).astype("u1")).save(f"{VD}/lointain.png")
    z = M.Z.reshape(M.H // 2, 2, M.W // 2, 2).mean((1, 3))           # à 10 m
    np.save(f"{VD}/lointain_z.npy", z.astype("f4"))
    json.dump(dict(cadre=[M.XA, M.YA, M.XB, M.YB], pas=10.0), open(f"{VD}/lointain.json", "w")); log("lointain", z.shape, T.shape[:2])


def rendu():
    sc = dict(dossier=VD, px=PX, azimut=180.0, plongee=float(os.environ.get("PLONGEE", 50)), passes=int(os.environ.get("PASSES", 12 if ESSAI else 64)),
              soleil=(250.0, 20.0, 4.4), sortie=f"{VD}/vue{'_essai' if ESSAI else ''}.png")
    json.dump(sc, open(f"{VD}/scene.json", "w"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", "cartes/redon/redon_3d_blender.py", "--", f"{VD}/scene.json"], capture_output=True, text=True)
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith("  ") or "rror" in l), r.stderr[-1500:] if r.returncode else "", flush=True)


if "prepare" in QUOI: prepare()
if "lointain" in QUOI: lointain()
if "rendu" in QUOI: rendu()
if "affiche" in QUOI:
    import redon_3d_affiche  # noqa: F401
