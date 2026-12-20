"""Les pages « lieu » de l'application (rezeau.web.app/redon, /quimper) : le relief, l'eau à tous les niveaux, le sol, la photo, les bâtiments.

    .venv/bin/python app/scripts/app_lieu.py redon      ->  app/site/redon/
    .venv/bin/python app/scripts/app_lieu.py quimper    ->  app/site/quimper/
    PHOTO=0 : ne pas retélécharger la photo aérienne si elle est déjà là ; REFAIRE=1 : refaire les seuils d'eau.

Chaque lieu a son modèle d'eau (simulation/redon/redon_eau.py, simulation/quimper/quimper_eau.py), qui donne la même chose : le relief Z au pas de 5 m, les
stations ST et leurs positions N, les scénarios SCEN (l'été, l'hiver ordinaire, la crue de référence), inonde(niveaux), le lit LIT et
les plans d'eau PLANS, les poids des stations POIDS, le fond FOND (occupation du sol peinte), les bâtiments BAT et BAT_ID, les tronçons TRON.
Quimper ajoute BASE (la surface de l'eau d'été, en pente le long des rivières), REF (les hauteurs d'été, dont se compte la montée) et
la marée (MAREE, ZERO_MAREE, BAS_MAREE).

La page déroule un curseur s de 0 à 3 : 0 = l'été, 1 = l'hiver ordinaire, 2 = la crue de référence, 3 = la crue + 1 m ; entre deux, les
hauteurs des stations sont interpolées. Le modèle est lancé à 61 pas (s = 0, 0,05… 3) ; pour chaque case on garde le premier pas où elle
est en eau (« seuil »), digues et cuvettes comprises : la page n'a plus qu'à comparer. Le niveau de l'eau, pour la couleur et la 3D,
est recalculé dans la page : base + somme des poids × (hauteur − référence), et au moins la pleine mer dans l'estuaire.

grille.png    R, G : altitude sur 16 bits, (z + 10) × 100 (au cm) ; B : seuil (0 = lit et plans d'eau permanents, 1 + k = en eau au pas k, 255 = jamais)
base.png      (Quimper) R, G : la base sur 16 bits, comme l'altitude
poids.png     au pas de 25 m : R, G, B = poids des trois premières stations (× 255) ; poids4.png : R = celui de la quatrième
sol.jpg       l'occupation du sol peinte en aplats, sans ombrage (la page ombre le relief elle-même)
photo_ij.jpg  la BD ORTHO de l'IGN au pas de 2,5 m, 2 × 2 tuiles (i : ligne depuis le nord, j : colonne)
bati.bin      uint32 n, puis par bâtiment : uint8 sommets, uint8 hauteur (pas de 0,5 m), uint8 seuil (le pas où l'eau atteint son pied, 255 jamais),
              sommets × (uint16 x, uint16 y) au pas de 0,5 m depuis le coin sud-ouest
meta.json     le cadre, les stations, les niveaux aux quatre nœuds du curseur, les hectares et les bâtiments touchés à chaque pas, les noms, les textes
index.html    la page, copiée de app/scripts/app_lieu/page.html (la même pour tous les lieux ; ce qui change est dans meta.json)
"""
import importlib, io, json, os, shutil, struct, sys, time
import numpy as np, requests
from PIL import Image
from shapely.geometry import shape

LIEUX = {
    "redon": dict(
        modele="redon_eau", crue="2025", lieux_dits="data/redon/lieux_dits.geojson",
        bourgs=["Redon", "Saint-Jean-la-Poterie", "Rieux", "Saint-Nicolas-de-Redon", "Bains-sur-Oust", "Saint-Perreux", "Saint-Vincent-sur-Oust", "Allaire",
                "Avessac", "Fégréac", "Glénac", "Peillac", "Renac", "Théhillac", "Sainte-Marie", "Saint-Jacut-les-Pins", "Cran"],
        grands=["Redon", "Saint-Jean-la-Poterie"],
        rivieres={"Rivière l'Oust": "l'Oust", "Cours de Arz": "l'Arz", "l'Oust/Canal de Nantes à Brest": "l'Oust"},
        textes=dict(
            titre="Les marais en crue", surtitre="REDON · VILAINE ET OUST", onglet="Redon · Les marais en crue",
            intro="Redon, Saint-Jean-la-Poterie, Saint-Nicolas, Rieux : la Vilaine, l'Oust, l'Arz et l'Isac se rejoignent dans de grands marais. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Janvier 2025", crue_detail="la crue du 30 janvier", ticks=["été", "hiver", "2025", "+1 m"], station_ref="redon", station_ref_nom="à Redon",
            noms={"avessac": "Vilaine à Avessac", "ile_aux_pies": "Oust à l'Île aux Pies", "redon": "Vilaine à Redon", "rieux": "Vilaine à Rieux"},
            modele="Le modèle : à chaque station (la Vilaine à Avessac, Redon et Rieux, l'Oust à l'Île aux Pies), un niveau d'eau mesuré (Hub'Eau) ; entre elles, une surface tendue selon la distance dans la vallée. Une case de 5 m est en eau si le sol (LiDAR HD de l'IGN) est plus bas <em>et</em> si elle est reliée à la rivière : une prairie derrière une digue reste sèche.",
            aria="Carte en relief de Redon et des marais de la Vilaine et de l'Oust, avec l'eau au niveau choisi"),
        depart_3d=[318200, 6740200, 9000, 12, 36], depart_mobile=[317600, 6739600, 11000]),
    "quimper": dict(
        modele="quimper_eau", crue="2026", lieux_dits="data/quimper_app/lieux_dits.geojson",
        bourgs=["Quimper", "Ergué-Gabéric", "Kerfeunteun", "Penhars", "Ergué-Armel", "Plomelin", "Pluguffan", "Guengat", "Plogonnec", "Briec", "Landudal",
                "Lothey", "Elliant", "Saint-Yvi", "Kerlaz", "Locmaria", "Gourvily", "Kerogan"],
        grands=["Quimper"],
        rivieres={"le Mur/Ruisseau du Mur": "le Mur", "le Keriner/Ruisseau de Keriner": "le Keriner"},
        textes=dict(
            titre="L'Odet en crue", surtitre="QUIMPER · ODET, STEÏR ET JET", onglet="Quimper · L'Odet en crue",
            intro="À Quimper, le Steïr rejoint l'Odet en plein centre, le Jet un peu en amont ; en aval, la marée remonte jusqu'aux quais de Locmaria. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Janvier 2026", crue_detail="la crue du 21 janvier", ticks=["été", "hiver", "2026", "+1 m"], station_ref="moulin_vert", station_ref_nom="au Moulin Vert",
            noms={"treodet": "Odet à Tréodet", "kerjean": "Jet à Kerjean", "moulin_vert": "Steïr au Moulin Vert", "locmaria": "Odet à Locmaria"},
            unite="m à l'échelle",
            modele="Le modèle : le long de chaque rivière, l'eau d'été suit la pente du lit (LiDAR HD de l'IGN) ; à chaque station (l'Odet à Tréodet et à Locmaria, le Steïr au Moulin Vert, le Jet à Kerjean), la montée de l'eau mesurée (Hub'Eau) s'ajoute, répartie selon la distance dans la vallée, et s'éteint loin des stations. Dans l'estuaire, l'eau monte au moins à la pleine mer de Locmaria. Une case de 5 m est en eau si elle est sous ce niveau <em>et</em> reliée à la rivière.",
            aria="Carte en relief de Quimper, de l'Odet, du Steïr et du Jet, avec l'eau au niveau choisi"),
        noms_en_plus=[dict(n="Quimper", x=170250, y=6789950, k=1)],      # la ville n'est pas un lieu-dit de la BD TOPO
        depart_3d=[169700, 6789300, 5200, 350, 38], depart_mobile=[170600, 6789800, 6000]),
}
LIEU = sys.argv[1] if len(sys.argv) > 1 else "redon"; C = LIEUX[LIEU]
sys.path[:0] = ["simulation/redon", "simulation/quimper"]
M = importlib.import_module(C["modele"])

O = f"app/site/{LIEU}"; os.makedirs(O, exist_ok=True); t0 = time.time()
log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
XA, YA, XB, YB, PAS, H, W = M.XA, M.YA, M.XB, M.YB, M.PAS, M.H, M.W
ST = M.ST; assert len(ST) == 4
NOEUDS = [M.SCEN["ete"], M.SCEN["hiver"], M.SCEN[C["crue"]], {k: v + 1.0 for k, v in M.SCEN[C["crue"]].items()}]
REF = getattr(M, "REF", {k: 0.0 for k in ST}); BASE = getattr(M, "BASE", None)
NPAS = 61
def niveaux(s):
    i = min(int(s), 2); f = s - i; return {k: NOEUDS[i][k] * (1 - f) + NOEUDS[i + 1][k] * f for k in ST}

# ---------- le seuil de chaque case ----------
fs = f"data/{LIEU}/seuil_app.npy"
if os.path.exists(fs) and not os.environ.get("REFAIRE"): SEUIL = np.load(fs)
else:
    SEUIL = np.full((H, W), 255, "u1")
    for k in range(NPAS):
        h, _ = M.inonde(niveaux(k / 20)); n = np.isfinite(h) & (SEUIL == 255); SEUIL[n] = 1 + k
        if k % 10 == 0: log(f"pas {k} : {np.isfinite(h).sum() * PAS * PAS / 1e4:.0f} ha")
    np.save(fs, SEUIL)
SEUIL_B = SEUIL.copy()                                               # pour les bâtiments et les hectares : sans les plans d'eau
SEUIL[M.LIT | M.PLANS] = 0
HA = [float((SEUIL_B <= 1 + k).sum() * PAS * PAS / 1e4) for k in range(NPAS)]
log("ha en eau aux pas 0, 20, 40 :", [round(HA[k]) for k in (0, 20, 40)])

# ---------- grille.png, base.png ----------
q16 = lambda a: np.clip(np.round((a + 10) * 100), 0, 65535).astype("u2")
zq = q16(M.Z)
Image.fromarray(np.dstack([zq >> 8, zq & 255, SEUIL]).astype("u1"), "RGB").save(f"{O}/grille.png", optimize=True)
log("grille.png", os.path.getsize(f"{O}/grille.png") // 1024, "Ko")
if BASE is not None:
    bq = q16(BASE); Image.fromarray(np.dstack([bq >> 8, bq & 255, np.zeros_like(SEUIL)]).astype("u1"), "RGB").save(f"{O}/base.png", optimize=True)
    log("base.png", os.path.getsize(f"{O}/base.png") // 1024, "Ko")

# ---------- poids.png, poids4.png (25 m) ----------
P = np.dstack([M.POIDS[k][2::5, 2::5] for k in ST])
P8 = np.clip(np.round(P * 255), 0, 255).astype("u1")
Image.fromarray(P8[..., :3], "RGB").save(f"{O}/poids.png", optimize=True)
Image.fromarray(np.dstack([P8[..., 3]] * 3), "RGB").save(f"{O}/poids4.png", optimize=True)

# ---------- sol.jpg ----------
fond = np.clip(M.FOND / M.hs, 0, 1)
Image.fromarray((fond * 255).round().astype("u1"), "RGB").save(f"{O}/sol.jpg", quality=88)
log("sol.jpg", os.path.getsize(f"{O}/sol.jpg") // 1024, "Ko")

# ---------- photo aérienne (BD ORTHO, 2,5 m, 2 × 2 tuiles de W × H pixels, chacune faite de 2 × 2 requêtes) ----------
if not (os.environ.get("PHOTO") == "0" and os.path.exists(f"{O}/photo_11.jpg")):
    S = requests.Session(); TW, TH = (XB - XA) / 2, (YB - YA) / 2
    for ti in range(2):
        for tj in range(2):
            im = Image.new("RGB", (W, H))
            for a in range(2):
                for b in range(2):
                    x0 = XA + tj * TW + b * TW / 2; y1 = YB - ti * TH - a * TH / 2
                    for essai in range(4):
                        try:
                            r = S.get("https://data.geopf.fr/wms-r", params=dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS="ORTHOIMAGERY.ORTHOPHOTOS",
                                      STYLES="", CRS="EPSG:2154", BBOX=f"{x0},{y1 - TH / 2},{x0 + TW / 2},{y1}", WIDTH=W // 2, HEIGHT=H // 2, FORMAT="image/jpeg"), timeout=300)
                            im.paste(Image.open(io.BytesIO(r.content)).convert("RGB"), (b * W // 2, a * H // 2)); break
                        except Exception as e: log("photo, nouvel essai", e); time.sleep(5)
            im.save(f"{O}/photo_{ti}{tj}.jpg", quality=80); log(f"photo_{ti}{tj}.jpg", os.path.getsize(f"{O}/photo_{ti}{tj}.jpg") // 1024, "Ko")

# ---------- bâtiments ----------
# un bâtiment est touché quand l'eau atteint son pied, hors du lit et hors de ce que le modèle met en eau dès l'été (des basses terres
# qu'en vrai une protection garde au sec : quais, clapets)
SB = np.full(len(M.BAT) + 1, 255, "u1"); m_ = (M.BAT_ID > 0) & (SEUIL_B > 1) & (SEUIL_B < 255) & ~M.LIT
np.minimum.at(SB, M.BAT_ID[m_], SEUIL_B[m_])
out, nb = [], 0
for k, f in enumerate(M.BAT):
    g = shape(f["geometry"]); h = f["properties"].get("hauteur") or 4.0; s_ = int(SB[k + 1])
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        p = p.simplify(0.8)
        if p.geom_type != "Polygon" or p.area < 20: continue
        xy = list(p.exterior.coords)[:-1]
        if not 3 <= len(xy) <= 60: continue
        q = [(min(max(round((x - XA) * 2), 0), 65535), min(max(round((y - YA) * 2), 0), 65535)) for x, y, *_ in xy]
        out.append(struct.pack("<BBB", len(q), min(max(round(h * 2), 4), 255), s_) + b"".join(struct.pack("<HH", *c) for c in q)); nb += 1
open(f"{O}/bati.bin", "wb").write(struct.pack("<I", nb) + b"".join(out))
TOUCHES = [int(((SB[1:] >= 1) & (SB[1:] <= 1 + k)).sum()) for k in range(NPAS)]
log(nb, "emprises,", os.path.getsize(f"{O}/bati.bin") // 1024, "Ko ; bâtiments touchés aux pas 0, 20, 40 :", [TOUCHES[k] for k in (0, 20, 40)])

# ---------- les noms ----------
NOMS, vus = [], set()
for f in json.load(open(C["lieux_dits"]))["features"]:
    p_, (x, y) = f["properties"], f["geometry"]["coordinates"][:2]; n_ = p_["toponyme"]; imp = int(p_.get("importance") or 9)
    if not n_ or not (XA < x < XB and YA < y < YB) or imp > 3 or (n_, imp) in vus: continue
    vus.add((n_, imp)); NOMS.append(dict(n=n_, x=round(x), y=round(y), k=1 if n_ in C["bourgs"] else min(imp, 3) if imp > 1 else 2))
NOMS += C.get("noms_en_plus", [])
RIV = {}
for f in M.TRON:
    n_ = f["properties"]["cpx_toponyme_de_cours_d_eau"]; RIV.setdefault(C["rivieres"].get(n_, n_), []).append(shape(f["geometry"]))
for n_, gs in RIV.items():
    for g in sorted(gs, key=lambda g: -g.length)[:2]:
        if g.length < 800: continue
        c = g.interpolate(0.5, normalized=True)
        if XA < c.x < XB and YA < c.y < YB: NOMS.append(dict(n=n_, x=round(c.x), y=round(c.y), k="eau"))

maree = dict(station=ST.index(M.MAREE), zero=M.ZERO_MAREE, bas=M.BAS_MAREE) if hasattr(M, "MAREE") else None
meta = dict(lieu=LIEU, bbox=[XA, YA, XB, YB], W=W, H=H, dx=PAS, npas=NPAS, base=BASE is not None, maree=maree,
            stations=[dict(id=k, nom=M.N[k]["nom"], x=M.N[k]["x"], y=M.N[k]["y"]) for k in ST], ref=[round(REF[k], 3) for k in ST],
            noeuds=[{k: round(v, 3) for k, v in n_.items()} for n_ in NOEUDS], ha=[round(a, 1) for a in HA], bat=TOUCHES, nbat=nb,
            lieux=NOMS, grands=C["grands"], textes=C["textes"], depart_3d=C["depart_3d"], depart_mobile=C["depart_mobile"])
json.dump(meta, open(f"{O}/meta.json", "w"), ensure_ascii=False, separators=(",", ":"))
shutil.copy("app/scripts/app_lieu/page.html", f"{O}/index.html")
log("meta.json :", len(NOMS), "noms ; index.html")
