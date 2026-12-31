"""La fiche des bâtiments hors des 9 km du centre, dans les 24 communes : ce que jumeau_foncier.py fait au centre, avec les mêmes sources et les mêmes règles (app/site/jumeau/couches/fiches/).

    .venv/bin/python -I app/scripts/jumeau_foncier_communes.py            écrit un fichier par pavé de 2 250 m, lu au premier clic dedans
    .venv/bin/python -I app/scripts/jumeau_foncier_communes.py verifier   les relit : ordre des bâtiments légers, mêmes règles qu'au centre, ventes masquées absentes

Entrées, déjà sur le disque : bdnb44.zip (CSTB, BDNB ouverte 2026-02-b), dvf/*.csv (2021 à 2025), data/nm/batiments.geojson (BD TOPO), inondation/*.gml, donnees/batiments.bin et iris.json (jumeau.py), et les bâtiments légers tuiles/metropole/bati_*.bin.
À relancer après « metropole.py bati » : le rang d'un bâtiment est celui de ces fichiers. Si leur nombre a changé, la page le voit et se contente de la fiche simple. Les gros fichiers sont lus par morceaux : 1,4 Go de mémoire, 1,8 en comptant la BD TOPO lue sur le disque ; à passer par garde.py.

Rattachement. Le bâtiment léger -> l'objet de la BD TOPO qui le contient (moitié commune au moins) ; -> le bâtiment de bati.bin, comme les carrés dans jumeau_couches.py (usage, année, étiquette, chauffage, logements, habitants, quartier) ; -> la construction de la BDNB qui contient son point intérieur, à 3 m près, donc son groupe.
Deux chemins mènent au groupe, l'emprise précise et celle de bati.bin : s'ils ne disent pas la même chose, rien n'est montré. Comme au centre, un abri de moins de 30 m², absent de bati.bin, garde la fiche simple.

Vie privée : les règles du centre (le mois et non le jour, ni nom, ni numéro de lot, ni nom de copropriété, prix au m² d'un logement vendu seul seulement), et une de plus : là où il y a peu de monde, une vente désigne quelqu'un.
Les ventes d'un groupe ne sont pas écrites s'il y a moins de LOGIS groupes d'habitation à 200 m (99 % des habitations du centre en ont davantage), ou moins de VENTES ventes d'autres bâtiments à 300 m. La fiche dit « non montrées », qu'il y ait une vente ou non.
Une vente partagée avec un groupe masqué masque aussi l'autre. Un groupe à cheval sur le bord du centre suit la même règle ici ; ses ventes restent dans les fichiers du centre, publiés avant et inchangés. Les habitants estimés d'un bâtiment isolé ne sont pas écrits non plus.

<i>_<j>.bin (gzip) : u4 magie, u4 bâtiments n, u4 dont grands (bati_<i>_<j>_0), u4 dont petits (_1), u4 groupes g, u4 ventes v, u4 liens l, u4 octets du texte ; le texte, en JSON : quartiers [nom, prix au m² des maisons, des appartements], usages, chauffages, empreintes des fichiers bati_ ;
  par bâtiment, les grands, les petits, puis ceux que la version légère n'a pas : u4 numéro de la BD TOPO (0 : inconnu), u2 groupe (à partir de 1), u2 logements x 10, u2 habitants x 10, u1 quartier (à partir de 1), u1 usage, u1 année - 1770, u1 étiquette énergie, u1 chauffage, u1 zone inondable (+ 128 : en partie), 12 lettres d'identifiant national ;
  par groupe, les colonnes de foncier.bin, puis u1 ventes masquées ; puis u4[g + 1] premier lien, u4[l] vente, et les colonnes de ventes.bin."""
import gzip, importlib.util, json, mmap, os, pickle, struct, sys, zipfile, zlib
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from shapely.strtree import STRtree

sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jf", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_foncier.py")); F = importlib.util.module_from_spec(_s); _s.loader.exec_module(F)
JC, J, C = F.JC, F.J, F.C; E, O = JC.E, np.array(JC.O, float); LEGER = "app/site/jumeau/tuiles/metropole/"; D = C + "fiches/"; MAGIE = 0x3143464A
LOGIS, VENTES = 20, 5; RG, RV = 200, 300                         # le seuil et le rayon, en mètres, des logements et des ventes autour
COLS = [("prix", "<u2"), ("lots", "<u2"), ("log", "<u2"), ("social", "<u2"), ("kwh", "<u2"), ("npm", "u1"), ("mur", "u1"), ("toit", "u1"), ("an", "u1"), ("ges", "u1"), ("argile", "u1")]
VCOLS = [("vprix", "<u4"), ("vsurf", "<u2"), ("vmois", "u1"), ("vgenre", "u1"), ("vn", "u1")]
RANGS = [("id", "<u4"), ("gr", "<u2"), ("blog", "<u2"), ("bhab", "<u2"), ("iris", "u1"), ("usage", "u1"), ("ban", "u1"), ("dpe", "u1"), ("chauf", "u1"), ("ppri", "u1")]


def bdnb(t, cols, garde):                                            # J.bdnb, par morceaux : seules les lignes gardées restent en mémoire
    with zipfile.ZipFile(J.B + "bdnb44.zip").open(f"csv/{t}.csv") as f: return pd.concat([d[garde(d)] for d in pd.read_csv(f, sep=";", usecols=cols, dtype=str, chunksize=100000)], ignore_index=True)


# ------------------------------------------------------------------ les bâtiments
def communes():                                                      # les contours de metropole.py : [nom, contour en mètres depuis O]
    return pickle.load(open("data/jumeau/metropole/communes.pkl", "rb"))


def topo():                                                          # la BD TOPO en flux, hors du centre et dans les 24 communes : numéro et emprise
    U = shapely.transform(shapely.union_all([g for _, g in communes()]).buffer(5), lambda p: p + O); shapely.prepare(U); f = open("data/nm/batiments.geojson", "rb"); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ); debut = b'{"type": "Feature", "id"'; i = m.find(debut); N, G = [], []
    while i >= 0:
        j = m.find(debut, i + 10); q = json.JSONDecoder().raw_decode(m[i:j if j > 0 else len(m)].decode())[0]; i = j
        if not q["geometry"]: continue
        r = [np.array(a)[:, :2] for a in q["geometry"]["coordinates"][0]]; x, y = r[0][0]
        if not (E[0] < x < E[2] and E[1] < y < E[3]) and shapely.contains_xy(U, x, y): N.append(int(q["properties"]["cleabs"][8:])); G.append(shapely.Polygon(r[0], r[1:]))      # le premier sommet décide, comme dans metropole.py
    return np.array(N, "u4"), np.array(G)


def lit_leger(nom):                                                  # les contours d'un fichier bati_ de metropole.py (« ecrit_bati »), en mètres depuis le coin du pavé
    b = gzip.open(LEGER + nom).read(); n, np_, nt = struct.unpack("<3I", b[:12]); o = 12; r = []; p = q = 0
    def u1(m): nonlocal o; a = np.frombuffer(b, "u1", m, o).astype("i4"); o += m; return a
    u2 = lambda m: (lambda a: a[:m] | a[m:] << 8)(u1(2 * m)); NP, NC = u1(n), u1(n); u1(3 * n); u2(n); u2(n); u2(n); T = u1(nt); x, y = (np.cumsum((d >> 1) ^ -(d & 1)) / 10 for d in (u2(np_), u2(np_))); xy = np.c_[x, y]
    for i in range(n): r.append(shapely.Polygon(xy[p:p + NP[i]])); p += NP[i] + T[q:q + NC[i]].sum(); q += NC[i]
    return np.array(r), zlib.crc32(b)


def relie(G, T, seuil=0):                                            # pour chaque emprise, l'objet qui contient son point intérieur (le plus ressemblant), ou -1
    X = shapely.point_on_surface(G); i, j = STRtree(T).query(X, predicate="within"); c = shapely.area(shapely.intersection(G[i], T[j])); u = c / (shapely.area(G[i]) + shapely.area(T[j]) - c); l = np.full(len(G), -1); o = np.argsort(u, kind="stable"); o = o[u[o] > seuil]; l[i[o]] = j[o]; return l


def construction(G, B):                                              # comme jumeau_foncier.groupes : la construction qui contient le point intérieur, sinon la plus proche à 3 m
    X = shapely.point_on_surface(G); T = STRtree(B); l = np.full(len(G), -1); i, j = T.query(X, predicate="within"); l[i] = j; r = np.flatnonzero(l < 0); i, j = T.query_nearest(X[r], max_distance=3, all_matches=False); l[r[i]] = j; return l


def vers_bati(G, B):                                                 # comme les carrés dans jumeau_couches.batiments : le bâtiment de bati.bin qui contient le point intérieur, sinon celui recouvert à 30 % au moins
    s, a = shapely.area(G), shapely.area(B); i, j = STRtree(B).query(G, predicate="intersects"); c = shapely.area(shapely.intersection(G[i], B[j])); d = shapely.contains(B[j], shapely.point_on_surface(G)[i]); note = np.where(d, 1 + c / (s[i] + a[j] - c), np.where(c > .3 * s[i], c / np.maximum(s[i], .01), 0)); l = np.full(len(G), -1); o = np.argsort(note, kind="stable"); o = o[note[o] > 0]; l[i[o]] = j[o]; return l


def batiments():
    """Un tableau par bâtiment hors du centre : pavé, rang, emprise, numéro BD TOPO. Les bâtiments légers d'abord, puis ceux des carrés détaillés que la version légère n'a pas."""
    I = json.load(open(LEGER + "metropole.json")); N, T = topo(); T = shapely.make_valid(T); P, G, crc = [], [], {}
    for n, v in I["paves"].items():
        for k, c in enumerate(v.get("bati", [])):
            if not c: continue
            g, crc[f"{n}_{k}"] = lit_leger(f"bati_{n}_{k}.bin"); assert len(g) == c; coin = [I["x0"] + I["t"] * v["i"] + O[0], I["y0"] + I["t"] * v["j"] + O[1]]; G.append(shapely.transform(g, lambda p: p + coin)); P += [(n, k)] * c
    G = shapely.make_valid(np.concatenate(G)); l = relie(G, T, .5); num = np.where(l >= 0, N[l], 0); vus = set(num.tolist()); print("  bâtiments légers :", len(G), "· retrouvés dans la BD TOPO : %.2f %%" % (100 * (l >= 0).mean()), flush=True)
    rang = {int(v): k for k, v in enumerate(N)}; plus = []
    for n, q in json.load(open("app/site/jumeau/tuiles/ile/ile.json"))["carres"].items():
        if q.get("hors"): plus += [k for b in json.load(open(f"app/site/jumeau/tuiles/{n}/info.json"))["batiments"] if (k := int(b["id"][8:])) not in vus and k in rang and not vus.add(k)]
    p = np.array([rang[k] for k in plus], int); a = np.array([shapely.get_coordinates(T[k])[0] for k in p]).reshape(-1, 2); q = shapely.area(T[p]) >= 4; p, a = p[q], ((a[q] - O - [I["x0"], I["y0"]]) // I["t"]).astype(int)
    print("  ajoutés d'après les carrés détaillés :", len(p)); return pd.DataFrame(P + [(f"{i}_{j}", 2) for i, j in a], columns=["pave", "k"]).assign(id=np.r_[num, N[p]]), np.concatenate([G, T[p]]), crc


# ------------------------------------------------------------------ les groupes : les tables de jumeau_foncier.calcule, pour une liste de groupes quelconque
def tables(noms, V, P):
    dans = lambda d: d.batiment_groupe_id.isin(noms); g = len(noms); r = bdnb("rel_batiment_groupe_parcelle", ["batiment_groupe_id", "parcelle_id", "parcelle_principale"], dans); nb = r.groupby("batiment_groupe_id").parcelle_id.transform("size"); r = r[(nb <= 4) | (r.parcelle_principale == "1")]
    l = r.merge(P, left_on="parcelle_id", right_on="id_parcelle"); l = l[l.id_mutation.isin(V.index)].drop_duplicates(["batiment_groupe_id", "id_mutation"]); rang = pd.Series(np.arange(len(V)), V.index); l = pd.DataFrame({"g": noms.get_indexer(l.batiment_groupe_id), "v": l.id_mutation.map(rang).values}).sort_values(["g", "v"], ascending=[True, False])
    pm = V.pm.values[l.v.values]; q = np.isfinite(pm); med = pd.Series(pm[q]).groupby(l.g.values[q]).agg(["median", "size"]).reindex(range(g)); R = {"prix": med["median"].fillna(0).round(-1), "npm": med["size"].fillna(0).clip(upper=255)}
    tab = lambda t, c: bdnb(t, ["batiment_groupe_id", *c], dans).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id").reindex(noms); ent = lambda s: pd.to_numeric(s, errors="coerce").fillna(0).round().clip(0, 65535)
    f = tab("batiment_groupe_ffo_bat", ["mat_mur_txt", "mat_toit_txt"]); R["mur"], R["toit"] = F.premier(f.mat_mur_txt, F.MURS), F.premier(f.mat_toit_txt, F.TOITS); co = tab("batiment_groupe_rnc", ["nb_lot_tot", "nb_log"]); R["lots"], R["log"] = ent(co.nb_lot_tot), ent(co.nb_log); R["social"] = ent(tab("batiment_groupe_rpls", ["nb_log"]).nb_log); R["argile"] = tab("batiment_groupe_risques", ["alea_argile"]).alea_argile.map({"Faible": 1, "Moyen": 2, "Fort": 3}).fillna(0)
    d = tab("batiment_groupe_dpe_representatif_logement", ["date_etablissement_dpe", "conso_5_usages_ep_m2", "classe_bilan_dpe", "classe_emission_ges", "arrete_2021"]); neuf = (d.arrete_2021 == "1") & d.classe_bilan_dpe.notna(); R["an"] = pd.to_numeric(d.date_etablissement_dpe.str[:4], errors="coerce").where(neuf).fillna(2000).clip(2000, 2100) - 2000
    k = pd.to_numeric(d.conso_5_usages_ep_m2, errors="coerce"); R["kwh"] = ent(k.where(neuf & (k <= 1500))); R["ges"] = d.classe_emission_ges.where(neuf).map({c: i + 1 for i, c in enumerate("ABCDEFG")}).fillna(0)
    return {c: np.asarray(R[c]).astype(t) for c, t in COLS}, l.g.values, l.v.values


def masque(noms, xg, og, Lg, Lv, X, gx, hab):
    """Les groupes dont les ventes ne sont pas écrites. X, gx, hab : point, groupe et « on y habite » de chaque bâtiment de bati.bin ; xg, og : point et groupe des bâtiments hors du centre. Rend aussi, par point de xg, s'il est isolé."""
    q = hab & (gx >= 0); arbre, qui = cKDTree(X[q]), gx[q]; isole = np.array([len(set(qui[k])) < LOGIS for k in arbre.query_ball_point(xg, RG)]); m = np.zeros(len(noms), bool); m[og[(og >= 0) & isole]] = True
    n = np.bincount(gx[gx >= 0], minlength=len(noms)); c = np.stack([np.bincount(gx[gx >= 0], X[gx >= 0, k], len(noms)) for k in (0, 1)], 1) / np.maximum(n, 1)[:, None]; deb = np.searchsorted(Lg, np.arange(len(noms) + 1)); vend = np.flatnonzero((np.diff(deb) > 0) & (n > 0)); arbre = cKDTree(c[vend]); ici = np.unique(og[og >= 0]); siennes = lambda g: Lv[deb[g]:deb[g + 1]]
    for g, k in zip(ici, arbre.query_ball_point(c[ici], RV)):
        if not m[g] and len(set(np.concatenate([siennes(h) for h in vend[k]]).tolist() if k else ()) - set(siennes(g).tolist())) < VENTES: m[g] = True
    peu = m.sum()
    while True:                                                      # une vente partagée avec un groupe masqué masque l'autre, même s'il touche le centre : foncier.bin et ventes.bin, déjà publiés, ne sont pas touchés
        v = np.zeros(Lv.max() + 1, bool); v[Lv[m[Lg]]] = True; e = m.copy(); e[Lg[v[Lv]]] = True
        if (e == m).all(): break
        m = e
    print("  groupes hors du centre :", len(ici), "· ventes masquées : %.1f %%" % (100 * m[ici].mean()), "· dont par une vente partagée :", int(m.sum() - peu), flush=True); return m, isole


def zones(G):                                                        # la zone du plan de prévention (classes de JC.PPRI) : la plus forte qui couvre au moins 2 % de l'emprise ; + 128 si elle en couvre moins de la moitié
    r = np.zeros(len(G), "u1"); T = STRtree(G); a = shapely.area(G); loire, sevre = list(JC.gml("ppri_loire.gml")), list(JC.gml("ppri_sevre.gml"))
    for k, (_, cle) in reversed(list(enumerate(JC.PPRI, 1))):
        U = shapely.union_all([g for g, q in (sevre if isinstance(cle, str) else loire) if (q.get("carto", "").startswith(cle) if isinstance(cle, str) else q["codezone"] in cle)]); i = T.query(U, predicate="intersects"); p = shapely.area(shapely.intersection(G[i], U)) / a[i]; q = p >= .02; r[i[q]] = np.where(p[q] >= .5, k, k + 128)
    return r


def calcule():
    L, G, crc = batiments(); com = set(J.COM)
    c = []; n = 0
    with zipfile.ZipFile(J.B + "bdnb44.zip").open("csv/batiment_construction.csv") as f:
        for d in pd.read_csv(f, sep=";", usecols=["WKT", "batiment_construction_id", "batiment_groupe_id", "code_commune_insee"], dtype=str, chunksize=60000): d = d[d.code_commune_insee.isin(com)]; c.append((shapely.from_wkt(d.WKT.values), d.batiment_construction_id.values, d.batiment_groupe_id.values))
    B, cid, gid = (np.concatenate([q[k] for q in c]) for k in range(3)); del c; noms = pd.Index(sorted(set(gid))); gid = noms.get_indexer(gid)
    Q, _ = J.lit_bati(); Q = shapely.make_valid(np.array([shapely.Polygon(p) for p in Q])); at = J.lit_attributs(); cb = construction(Q, B); gx = np.where(cb >= 0, gid[cb], -1); cg = construction(G, B); lb = vers_bati(G, Q); direct, par = np.where(cg >= 0, gid[cg], -1), np.where(lb >= 0, gx[lb], -1)
    ok = (lb >= 0) & (direct == par); og = np.where(ok, direct, -1); aire = shapely.area(G); L["aire"], L["ok"], L["groupe"] = aire, ok, og >= 0; gros = aire >= 30; print("  de 30 m² et plus :", int(gros.sum()), "· rattachés : %.1f %%" % (100 * (og[gros] >= 0).mean()), "· deux chemins en désaccord, laissés sans fiche : %.2f %%" % (100 * ((lb >= 0) & ~ok)[gros].mean()), flush=True)
    X, xg = (shapely.get_coordinates(shapely.point_on_surface(q)) for q in (Q, G)); z = zones(G); com_ = communes_de(xg); del B, Q, G      # les emprises ne servent plus : place aux tables
    V, P = F.ventes(); T, Lg, Lv = tables(noms, V, P); m, isole = masque(noms, xg, og, Lg, Lv, X, gx, np.isin(at["usage"], (1, 2)))
    x = bdnb("rel_batiment_construction_rnb", ["rnb_id", "batiment_construction_id", "type_appariement"], lambda d: d.batiment_construction_id.isin(set(cid[cg[og >= 0]]))); x = x[~x.type_appariement.str.contains("Recouvrement partiel", na=False)].drop_duplicates("batiment_construction_id").set_index("batiment_construction_id").rnb_id; rnb = pd.Series(np.where(og >= 0, cid[cg], None)).map(x).fillna(" " * 12).values
    noms_iris, val = json.load(open(J.D + "iris_noms.json")), json.load(open(J.D + "iris.json"))["iris"]; pr = lambda k: np.where(ok, at[k][lb], 0); iris = pr("iris").astype(int)
    r = lambda a: np.minimum(np.round(a * 10), 65535).astype("<u2"); col = {"id": L.id.values.astype("<u4"), "blog": r(pr("log")), "bhab": np.where(isole, 0, r(pr("hab"))), "usage": pr("usage"), "ban": pr("an"), "dpe": pr("dpe"), "chauf": pr("ch"), "ppri": z}
    v_ = {"vprix": V.prix.round().clip(upper=2 ** 32 - 1), "vsurf": V.surf.round().clip(upper=65535), "vmois": V.mois, "vgenre": V.genre + 128 * (V.parc > 1), "vn": V.n.clip(upper=255)}; v_ = {k: v_[k].values.astype(t) for k, t in VCOLS}; deb = np.searchsorted(Lg, np.arange(len(noms) + 1)); os.makedirs(D, exist_ok=True); [os.remove(D + f) for f in os.listdir(D)]; tot = 0
    for n, l in L.groupby("pave", sort=True).indices.items():
        l = l[np.argsort(L.k.values[l], kind="stable")]; nk = np.bincount(L.k.values[l], minlength=3); gs = np.unique(og[l][og[l] >= 0]); assert len(gs) < 65535; ir = np.unique(iris[l][iris[l] > 0]); montre = [Lv[deb[g]:deb[g + 1]] if not m[g] else Lv[:0] for g in gs]; li = np.concatenate([*montre, Lv[:0]]); vs = np.unique(li)
        t = json.dumps({"iris": [[None if noms_iris[k - 1]["c"].endswith("0000") else noms_iris[k - 1]["n"], val[k - 1].get("pm"), val[k - 1].get("pa")] for k in ir], "usages": JC.USAGES, "chauffages": JC.CHAUF, "bati": [crc.get(f"{n}_{k}") for k in (0, 1)]}, ensure_ascii=False, separators=(",", ":")).encode()
        ici = {k: a[l] for k, a in col.items()} | {"gr": np.where(og[l] >= 0, np.searchsorted(gs, og[l]) + 1, 0), "iris": np.where(iris[l] > 0, np.searchsorted(ir, iris[l]) + 1, 0)}; gc = {k: np.where(m[gs], 0, T[k][gs]) if k in ("prix", "npm") else T[k][gs] for k, _ in COLS}
        b = struct.pack("<8I", MAGIE, len(l), nk[0], nk[1], len(gs), len(vs), len(li), len(t)) + t + b"".join(ici[k].astype(q).tobytes() for k, q in RANGS) + "".join(rnb[l]).encode() + b"".join(gc[k].astype(q).tobytes() for k, q in COLS) + m[gs].astype("u1").tobytes() + np.r_[0, np.cumsum([len(q) for q in montre])].astype("<u4").tobytes() + np.searchsorted(vs, li).astype("<u4").tobytes() + b"".join(v_[k][vs].tobytes() for k, _ in VCOLS)
        open(D + n + ".bin", "wb").write(gzip.compress(b, 9, mtime=0)); tot += os.path.getsize(D + n + ".bin")
    s = [os.path.getsize(D + f) for f in os.listdir(D)]; print("  fichiers :", len(s), "· total %.2f Mo · médiane %.0f Ko, le plus gros %.0f Ko" % (tot / 1e6, np.median(s) / 1024, max(s) / 1024)); bilan(L, com_)


def communes_de(x):                                                  # la commune de chaque point
    r = np.full(len(x), None, object)
    for nom, g in communes(): shapely.prepare(g); r[shapely.contains_xy(g, *(x - O).T)] = nom
    return r


def bilan(L, com):                                                   # le taux de bâtiments rattachés, commune par commune
    print("  commune ; bâtiments ; de 30 m² et plus ; rattachés à la BDNB, de ceux-là")
    for nom, _ in sorted(communes(), key=lambda q: q[0]): q = com == nom; h = q & (L.aire.values >= 30); print("   ", nom, ";", int(q.sum()), ";", int(h.sum()), "; %.1f %%" % (100 * L.groupe.values[h].mean()))


# ------------------------------------------------------------------ relecture
def lit(n):
    b = gzip.open(D + n + ".bin").read(); m, nb, n0, n1, g, v, l, t = struct.unpack("<8I", b[:32]); assert m == MAGIE; o = 32 + t; R = {"n": nb, "n0": n0, "n1": n1, "g": g, "v": v, "l": l, "texte": json.loads(b[32:o])}
    def col(t, k): nonlocal o; a = np.frombuffer(b, t, k, o); o += a.nbytes; return a
    for k, q in RANGS: R[k] = col(q, nb)
    R["rnb"] = [x.decode() for x in col("S12", nb)]
    for k, q in COLS + [("masque", "u1")]: R[k] = col(q, g)
    R["deb"] = col("<u4", g + 1); R["lien"] = col("<u4", l)
    for k, q in VCOLS: R[k] = col(q, v)
    assert o == len(b); return R


def verifier():
    ok = True
    def dit(nom, v, cond):
        nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    I = json.load(open(LEGER + "metropole.json"))["paves"]; R = {f[:-4]: lit(f[:-4]) for f in sorted(os.listdir(D))}; nb = lambda q: (q.get("bati") or [0, 0])
    dit("un fichier par pavé bâti", len(R), {n for n, q in I.items() if sum(nb(q))} <= set(R)); dit("mêmes bâtiments légers, dans le même ordre", sum(r["n0"] + r["n1"] for r in R.values()), all([r["n0"], r["n1"]] == list(nb(I[n])) and r["texte"]["bati"] == [zlib.crc32(gzip.open(f"{LEGER}bati_{n}_{k}.bin").read()) if nb(I[n])[k] else None for k in (0, 1)] for n, r in R.items()))
    dit("ventes masquées : ni vente, ni prix dans le fichier", sum(int(r["masque"].sum()) for r in R.values()), all((np.diff(r["deb"].astype(int))[r["masque"] > 0] == 0).all() and not r["prix"][r["masque"] > 0].any() and not r["npm"][r["masque"] > 0].any() for r in R.values())); dit("bornes", "", all(r["gr"].max(initial=0) <= r["g"] and (r["l"] == 0 or r["lien"].max() < r["v"]) and r["vmois"].max(initial=0) < 60 and r["iris"].max(initial=0) <= len(r["texte"]["iris"]) for r in R.values()))
    # les mêmes règles qu'au centre : les groupes du centre, recalculés par « tables », face à foncier.bin et ventes.bin
    V, P = F.ventes(); Z = F.lit(); _, gb, _ = groupes_du_centre(); noms = pd.Index(sorted(set(gb) - {None})); T, Lg, Lv = tables(noms, V, P); dit("groupes du centre", len(noms), len(noms) == Z["g"]); dit("tables du centre refaites ici, colonne par colonne", "", all((T[k] == Z[k]).all() for k, _ in COLS)); deb = np.searchsorted(Lg, np.arange(len(noms) + 1)); dit("liens entre ventes et groupes du centre", len(Lv), (deb == Z["deb"]).all() and (V.prix.round().values[Lv].astype("u4") == Z["vprix"][Z["lien"]]).all())
    print("tout est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


def groupes_du_centre():                                             # jumeau_foncier.groupes, lu par morceaux
    Q, _ = J.lit_bati(); G = np.array([shapely.Polygon(p) for p in Q]); G = shapely.make_valid(G[np.flatnonzero(shapely.intersects(G, JC.BOITE))]); c = []
    with zipfile.ZipFile(J.B + "bdnb44.zip").open("csv/batiment_construction.csv") as f:
        for d in pd.read_csv(f, sep=";", usecols=["WKT", "batiment_construction_id", "batiment_groupe_id"], dtype=str, chunksize=60000): p = d.WKT.str.extract(r"(\d+\.?\d*) (\d+\.?\d*)").astype(float); d = d[p[0].between(E[0] - 500, E[2] + 500) & p[1].between(E[1] - 500, E[3] + 500)]; c.append((shapely.from_wkt(d.WKT.values), d.batiment_construction_id.values, d.batiment_groupe_id.values))
    B, cid, gid = (np.concatenate([q[k] for q in c]) for k in range(3)); l = construction(G, B); return len(G), np.where(l >= 0, gid[l], None), np.where(l >= 0, cid[l], None)


if __name__ == "__main__": sys.exit(verifier() if "verifier" in sys.argv else calcule())
