"""Ce que la fiche d'un bâtiment sait de plus : ventes, copropriété, logements sociaux, murs et toit, diagnostic, identifiant national (app/site/jumeau/couches/).

    .venv/bin/python -I app/scripts/jumeau_foncier.py            écrit foncier.bin, ventes.bin et rnb/
    .venv/bin/python -I app/scripts/jumeau_foncier.py verifier   les relit et les compare aux sources

Entrées déjà téléchargées par jumeau_brut.py : bdnb44.zip (CSTB, BDNB ouverte 2026-02-b) et dvf/*.csv (demandes de valeurs foncières géolocalisées, 2021 à 2025). À relancer après « jumeau_couches.py batiments » : l'ordre des bâtiments est le sien.

foncier.bin (gzip) : u4 magie, u4 bâtiments n, u4 groupes g, u4 0 ; u4[n] groupe de chaque bâtiment (à partir de 1, 0 = aucun) ;
  puis, par groupe : u2 prix médian au m², u2 lots, u2 logements en copropriété, u2 logements sociaux, u2 kWh/m²/an, u1 ventes d'un seul logement, u1 mur, u1 toit, u1 année du diagnostic - 2000, u1 étiquette climat, u1 argile
ventes.bin (gzip) : u4 magie, u4 g, u4 ventes v, u4 liens l ; u4[g + 1] premier lien de chaque groupe ; u4[l] vente ; u4[v] prix en euros ; u2[v] surface bâtie ; u1[v] mois depuis janvier 2021 ; u1[v] genre (+ 128 : d'autres parcelles sont dans la même vente) ; u1[v] pièces ou nombre de logements
rnb/<k>.bin : 8 192 bâtiments à la suite, 12 lettres chacun, des espaces quand l'identifiant manque

Une vente = une mutation (id_mutation) : son prix n'est compté qu'une fois, quel que soit le nombre de lignes. Le prix au m² ne vient que des ventes d'un seul logement, sans local d'activité.
Vie privée : ni nom, ni numéro de lot, ni jour exact de la vente (le mois seulement) ; le nom des copropriétés, parfois un patronyme, n'est pas repris."""
import glob, gzip, importlib.util, json, os, struct, sys, zipfile
import numpy as np
import pandas as pd
import shapely
from shapely.strtree import STRtree

sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "jumeau_couches.py")); JC = importlib.util.module_from_spec(_s); _s.loader.exec_module(JC)
J, C = JC.J, JC.C; PAS = 8192
MURS = {"PIERRE": 1, "MEULIERE": 2, "BETON": 3, "BRIQUES": 4, "AGGLOMERE": 5, "BOIS": 6}; TOITS = {"TUILES": 1, "ARDOISES": 2, "ZINC ALUMINIUM": 3, "BETON": 4}
GENRES = ["", "maison", "appartement", "plusieurs logements", "local d'activité", "garage, cave ou parking", "terrain", "logement sur plan", "logement et local d'activité"]


def groupes():
    """Le groupe BDNB et la construction de chaque bâtiment de batiments.bin, comme dans jumeau.py : la construction qui contient son point intérieur, sinon la plus proche à 3 m."""
    P, _ = J.lit_bati(); G = np.array([shapely.Polygon(p) for p in P]); G = shapely.make_valid(G[np.flatnonzero(shapely.intersects(G, JC.BOITE))]); X = shapely.point_on_surface(G); n = len(G)
    c = J.bdnb("batiment_construction", ["WKT", "batiment_construction_id", "batiment_groupe_id"]); p = c.WKT.str.extract(r"(\d+\.?\d*) (\d+\.?\d*)").astype(float)
    c = c[p[0].between(JC.E[0] - 500, JC.E[2] + 500) & p[1].between(JC.E[1] - 500, JC.E[3] + 500)].reset_index(drop=True); T = STRtree(shapely.from_wkt(c.WKT.values)); l = np.full(n, -1)
    i, j = T.query(X, predicate="within"); l[i] = j; r = np.flatnonzero(l < 0); i, j = T.query_nearest(X[r], max_distance=3, all_matches=False); l[r[i]] = j
    print("  bâtiments", n, "· reliés à la BDNB : %.1f %%" % (100 * (l >= 0).mean()), flush=True); d = lambda k: pd.Series(np.where(l >= 0, c[k].values[l], None)); return n, d("batiment_groupe_id"), d("batiment_construction_id")


def ventes():
    """Une ligne par vente, et la liste de ses parcelles."""
    t = {k: str for k in ("code_commune", "id_parcelle", "id_mutation", "lot1_numero", "nature_culture")}; v = pd.concat([pd.read_csv(f, dtype=t, low_memory=False) for f in sorted(glob.glob(J.B + "dvf/*.csv"))], ignore_index=True)
    v = v[v.nature_mutation.isin(["Vente", "Vente en l'état futur d'achèvement", "Vente terrain à bâtir", "Adjudication"]) & (v.valeur_fonciere >= 500)]
    u = v.drop_duplicates(["id_mutation", "id_parcelle", "type_local", "surface_reelle_bati", "nombre_pieces_principales", "lot1_numero", "lot2_numero", "adresse_numero", "adresse_suffixe"])      # un local est répété pour chaque nature de terrain
    log = u.type_local.isin(["Maison", "Appartement"]); q = u.assign(log=log, mai=u.type_local == "Maison", act=u.type_local.str.startswith("Local", na=False), dep=u.type_local == "Dépendance", s=np.where(log, u.surface_reelle_bati, 0.), sa=np.where(u.type_local.str.startswith("Local", na=False), u.surface_reelle_bati, 0.), p=np.where(log, u.nombre_pieces_principales, 0.), plan=u.nature_mutation.str.contains("futur"))
    q[["s", "sa", "p"]] = q[["s", "sa", "p"]].fillna(0); g = q.groupby("id_mutation"); m = g.agg(prix=("valeur_fonciere", "first"), date=("date_mutation", "first"), log=("log", "sum"), mai=("mai", "sum"), act=("act", "sum"), dep=("dep", "sum"), s=("s", "sum"), sa=("sa", "sum"), p=("p", "sum"), plan=("plan", "any"), parc=("id_parcelle", "nunique"))
    m["genre"] = np.select([m.plan, (m.log > 0) & (m.act > 0), m.log > 1, (m.log == 1) & (m.mai == 1), m.log == 1, m.act > 0, m.dep > 0], [7, 8, 3, 1, 2, 4, 5], 6); m["surf"] = np.where(m.genre.isin([1, 2, 3, 8]), m.s, np.where(m.genre == 4, m.sa, 0)); m["n"] = np.where(m.genre.isin([1, 2]), m.p, np.where(m.genre.isin([3, 8]), m.log, 0))
    m["mois"] = m.date.str[:4].astype(int) * 12 + m.date.str[5:7].astype(int) - 1 - 2021 * 12; pm = m.prix / m.s.where(m.s >= 9); m["pm"] = pm.where(m.genre.isin([1, 2]) & pm.between(500, 15000)); return m.sort_values("mois", kind="stable"), v[["id_mutation", "id_parcelle"]].drop_duplicates()


def premier(s, table):                                              # « BETON - PIERRE » : le premier cité
    return s.fillna("").str.split(" - ").str[0].map(table).fillna(0).astype("u1").values


def calcule():
    n, gb, cb = groupes(); noms = pd.Index(sorted(gb.dropna().unique())); num = gb.map(pd.Series(np.arange(1, len(noms) + 1), noms)).fillna(0).astype("u4").values; g = len(noms); print("  groupes de bâtiments :", g, flush=True)
    r = J.bdnb("rel_batiment_groupe_parcelle", ["batiment_groupe_id", "parcelle_id", "parcelle_principale"]); r = r[r.batiment_groupe_id.isin(noms)]; nb = r.groupby("batiment_groupe_id").parcelle_id.transform("size"); r = r[(nb <= 4) | (r.parcelle_principale == "1")]      # un groupe étalé sur plus de quatre parcelles ne garde que la principale
    V, P = ventes(); l = r.merge(P, left_on="parcelle_id", right_on="id_parcelle"); l = l[l.id_mutation.isin(V.index)].drop_duplicates(["batiment_groupe_id", "id_mutation"]); V = V[V.index.isin(l.id_mutation)]; rang = pd.Series(np.arange(len(V)), V.index); print("  ventes sur ces parcelles :", len(V), "· genres", dict(zip(GENRES[1:], np.bincount(V.genre, minlength=9)[1:].tolist())), flush=True)
    l = l.assign(g=noms.get_indexer(l.batiment_groupe_id), v=l.id_mutation.map(rang).values).sort_values(["g", "v"], ascending=[True, False]); deb = np.concatenate([[0], np.cumsum(np.bincount(l.g, minlength=g))]).astype("<u4")      # la plus récente d'abord
    pm = V.pm.values[l.v.values]; q = np.isfinite(pm); med = pd.Series(pm[q]).groupby(l.g.values[q]).agg(["median", "size"]).reindex(range(g)); prix = med["median"].fillna(0).round(-1).astype("<u2").values; npm = med["size"].fillna(0).clip(upper=255).astype("u1").values
    tab = lambda t, c: J.bdnb(t, ["batiment_groupe_id", *c]).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id").reindex(noms); ent = lambda s: pd.to_numeric(s, errors="coerce").fillna(0).round().clip(0, 65535).astype("<u2").values
    f = tab("batiment_groupe_ffo_bat", ["mat_mur_txt", "mat_toit_txt"]); co = tab("batiment_groupe_rnc", ["nb_lot_tot", "nb_log"]); so = tab("batiment_groupe_rpls", ["nb_log"]); ri = tab("batiment_groupe_risques", ["alea_argile"])
    d = tab("batiment_groupe_dpe_representatif_logement", ["date_etablissement_dpe", "conso_5_usages_ep_m2", "classe_bilan_dpe", "classe_emission_ges", "arrete_2021"]); neuf = (d.arrete_2021 == "1") & d.classe_bilan_dpe.notna(); an = pd.to_numeric(d.date_etablissement_dpe.str[:4], errors="coerce").where(neuf).fillna(2000).clip(2000, 2100).astype(int).values - 2000
    k = pd.to_numeric(d.conso_5_usages_ep_m2, errors="coerce"); kwh = ent(k.where(neuf & (k <= 1500))); ges = d.classe_emission_ges.where(neuf).map({c: i + 1 for i, c in enumerate("ABCDEFG")}).fillna(0).astype("u1").values
    deux = [prix, ent(co.nb_lot_tot), ent(co.nb_log), ent(so.nb_log), kwh]; un = [npm, premier(f.mat_mur_txt, MURS), premier(f.mat_toit_txt, TOITS), an.astype("u1"), ges, ri.alea_argile.map({"Faible": 1, "Moyen": 2, "Fort": 3}).fillna(0).astype("u1").values]
    JC.ecrit_gz("foncier.bin", struct.pack("<4I", 0x314E464A, n, g, 0) + num.astype("<u4").tobytes() + b"".join(a.tobytes() for a in deux + un)); print(" ", JC.poids("foncier.bin"))
    b = V.prix.round().clip(upper=2 ** 32 - 1).astype("<u4").values.tobytes() + V.surf.round().clip(upper=65535).astype("<u2").values.tobytes() + V.mois.astype("u1").values.tobytes() + (V.genre + 128 * (V.parc > 1)).astype("u1").values.tobytes() + V.n.clip(upper=255).astype("u1").values.tobytes()
    JC.ecrit_gz("ventes.bin", struct.pack("<4I", 0x314E564A, g, len(V), len(l)) + deb.tobytes() + l.v.values.astype("<u4").tobytes() + b); print(" ", JC.poids("ventes.bin"))
    x = J.bdnb("rel_batiment_construction_rnb", ["rnb_id", "batiment_construction_id", "type_appariement"]); x = x[x.batiment_construction_id.isin(set(cb.dropna())) & ~x.type_appariement.str.contains("Recouvrement partiel", na=False)].drop_duplicates("batiment_construction_id").set_index("batiment_construction_id").rnb_id; ids = cb.map(x).fillna(" " * 12); assert (ids.str.len() == 12).all()
    os.makedirs(C + "rnb", exist_ok=True); t = "".join(ids).encode()
    for k in range(0, n, PAS): open(f"{C}rnb/{k // PAS}.bin", "wb").write(t[12 * k:12 * (k + PAS)])
    print("  identifiants RNB : %.1f %% des bâtiments, %d Ko" % (100 * (ids.str.strip() != "").mean(), len(t) / 1024)); part = lambda a: "%.0f %%" % (100 * (a[num[num > 0] - 1] > 0).sum() / n)
    print("  bâtiments avec : prix au m²", part(prix), "· une vente", part(np.diff(deb)), "· copropriété", part(deux[1]), "· logements sociaux", part(deux[3]), "· mur", part(un[1]), "· toit", part(un[2]), "· diagnostic depuis 2021", part(un[3])); print("  prix au m² par groupe, déciles :", np.percentile(prix[prix > 0], range(10, 100, 10)).astype(int).tolist())


def lit():
    b = gzip.open(C + "foncier.bin").read(); m, n, g, z = struct.unpack("<4I", b[:16]); assert m == 0x314E464A and len(b) == 16 + 4 * n + 16 * g; F = {"n": n, "g": g, "num": np.frombuffer(b, "<u4", n, 16)}; o = 16 + 4 * n
    for k, t in [*((k, "<u2") for k in ("prix", "lots", "log", "social", "kwh")), *((k, "u1") for k in ("npm", "mur", "toit", "an", "ges", "argile"))]: F[k] = np.frombuffer(b, t, g, o); o += g * np.dtype(t).itemsize
    b = gzip.open(C + "ventes.bin").read(); m, g2, v, l = struct.unpack("<4I", b[:16]); assert m == 0x314E564A and g2 == g and len(b) == 16 + 4 * (g + 1) + 4 * l + 9 * v; F["deb"] = np.frombuffer(b, "<u4", g + 1, 16); o = 20 + 4 * g; F["lien"] = np.frombuffer(b, "<u4", l, o); o += 4 * l
    for k, t in (("vprix", "<u4"), ("vsurf", "<u2"), ("vmois", "u1"), ("vgenre", "u1"), ("vn", "u1")): F[k] = np.frombuffer(b, t, v, o); o += v * np.dtype(t).itemsize
    return F


def verifier():
    ok = True
    def dit(nom, v, cond):
        nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, v)
    F = lit(); n = json.load(open(C + "batiments.json"))["n"]; dit("bâtiments", F["n"], F["n"] == n and F["num"].max() == F["g"]); dit("liens", len(F["lien"]), F["deb"][-1] == len(F["lien"]) and F["lien"].max() < len(F["vprix"]) and (np.diff(F["deb"].astype(int)) >= 0).all()); dit("mois", (int(F["vmois"].min()), int(F["vmois"].max())), F["vmois"].max() < 60)
    r = [os.path.getsize(f) for f in glob.glob(C + "rnb/*.bin")]; dit("rnb", (len(r), sum(r)), sum(r) == 12 * n and len(r) == -(-n // PAS))
    # les prix d'IRIS de jumeau.py, calculés autrement (2023 à 2025), face aux nôtres
    b = gzip.open(C + "batiments.bin").read(); iris = np.frombuffer(b, "<u2", n, 16 + 4 * n); us = np.frombuffer(b, "u1", n, 16 + 8 * n); I = json.load(open(C + "iris.json")); q = (F["num"] > 0) & (us == 2); p = np.where(q, F["prix"][np.maximum(F["num"], 1) - 1], 0); e = [np.median(p[(iris == int(k)) & (p > 0)]) / o["pa"] for k, o in I.items() if k.isdigit() and o.get("pa") and ((iris == int(k)) & (p > 0)).sum() >= 10]
    dit("prix médian des immeubles rapporté au prix du quartier", "médiane %.2f, de %.2f à %.2f, %d quartiers" % (np.median(e), min(e), max(e), len(e)), .9 < np.median(e) < 1.1)
    # vingt ventes prises au hasard, relues ligne à ligne dans les fichiers d'origine
    V, _ = ventes(); a = np.random.default_rng(1).choice(len(F["vprix"]), 20, False); T = set(zip(V.prix.round().astype(int), V.surf.round().astype(int), V.mois)); dit("ventes tirées au hasard retrouvées", "", all((int(F["vprix"][i]), int(F["vsurf"][i]), int(F["vmois"][i])) in T for i in a))
    print("tout est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(verifier() if "verifier" in sys.argv else calcule())
