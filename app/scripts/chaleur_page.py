"""Îlots de chaleur : les fichiers légers de la page, tirés des cartes déjà calculées et déjà jugées. Aucun calcul du modèle n'est refait ici.

    .venv/bin/python -I app/scripts/chaleur_page.py             écrit tout, puis contrôle (1 min)
    .venv/bin/python -I app/scripts/chaleur_page.py verifier    relit les fichiers de la page et les compare aux sources

Écrit
  app/site/jumeau/couches/ilots_calcul_<date>.png, ilots_mesure_<date>.png   140 x 180 carreaux de 100 m, nord en haut. Dixièmes de °C : ROUGE + 256 x VERT, 0 = rien à montrer
  app/site/jumeau/couches/ilots_ombre.png                                    1800 x 1800 points de 5 m. ROUGE = 1 + 2 x heures à l'ombre entre midi et 18 h, 0 = bâtiment ou eau
  app/site/jumeau/simulation/chaleur.json                                    chiffres, phrases, contrôles, et la carte de fin de nuit (grille MODIS d'origine, coins des carreaux en mètres de la maquette)
La clé « chaleur » des couches est déjà prise par le réseau de chaleur, et « icu » par la carte du CSTB : celle-ci s'appelle « ilots ».

Choix
  eau, l'après-midi   le calcul est MASQUÉ dès 5 % d'eau dans le carreau : le juge n'a pas noté ces carreaux, et l'eau y est calculée 4 à 5 °C trop froide. La mesure, elle, reste montrée.
  eau, la nuit        carreaux de 1 km : masquer dès 10 % d'eau viderait le centre et l'île. Le calcul est donc gardé et SIGNALÉ (« eau_pct », « non_juge », « eau_decalage » : il y est trop froid).
  la nuit, à côté      la moyenne des nuits qui ont servi au réglage, recopiée, et un écart ville-campagne fixe : appris sur elles, ou le meilleur choisi après coup. Comparaisons ajoutées APRÈS le jugement, pour ne pas laisser croire que la carte de nuit est plus solide que celle du jour.
  fin de nuit         moyenne des mêmes nuits, carreau par carreau, pour le calcul et la mesure ; un carreau vu moins d'une nuit sur deux reste vide.
  ombre               un point est à l'ombre quand il reçoit moins de la moitié du soleil direct. Sept instants, de 12 h à 18 h ; le premier et le dernier comptent pour une demi-heure.
Piège vérifié : les heures de page_jour.npz sont déjà à l'heure de Nantes (chaleur_ville.py retire deux heures pour placer le soleil). Il ne faut pas en ajouter deux : « heures_nantes » le contrôle.
Rien de page_nuit.npz n'est lu : ces valeurs d'air ont raté C6 et C7.
"""
import json, os, sys, warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import Affine, from_origin
from rasterio.warp import reproject, transform, Resampling
R = Path(__file__).resolve().parents[2]; sys.dont_write_bytecode = True; sys.path[:0] = [str(R / "tests/simulation"), str(R / "app/scripts")]
import canicule_juge as juge
S = R / "app/site/jumeau"; P = S / "couches"; SORTIE = S / "simulation/chaleur.json"; O = (354500, 6688350); C, J = juge.C, juge.J; F, L93 = juge.F, "EPSG:2154"
NUIT = json.load(open(R / "tests/simulation/canicule_reglages_nuit.json"))["surface"]["aqua"]; REGLAGE = "2026-07-05"; DATES = [REGLAGE, *juge.SCELLEES]; CADRE = (349000, 6681000, 363000, 6699000); EAU_JOUR, EAU_NUIT = .05, .10      # les deux seuils d'eau du juge
TEINTES = ["#c3e1fa", "#cbd5dd", "#dcc4a8", "#d29c69", "#b56c3d", "#874321", "#5e2a18"]                                                    # du bleu clair au brun foncé, de plus en plus sombre ; les plus foncées restent rendables par la page à toute heure (étalonnage de la scène)
n1 = lambda v: f"{v:.1f}".replace(".", ","); n2 = lambda v: f"{v:.2f}".replace(".", ","); entre = lambda v, f=n1: f"{f(min(v))} à {f(max(v))}"; vide = lambda a: [None if not np.isfinite(v) else round(float(v), 1) + 0. for v in np.ravel(a)]


# ------------------------------------------------------------------ images
def code(t): return np.where(np.isfinite(t), np.round(np.nan_to_num(t) * 10), 0).astype("u2")


def ecrit_image(t, nom):
    k = code(t); assert k[np.isfinite(t)].min() > 0 and k.max() < 1000; Image.fromarray(np.dstack([k & 255, k >> 8, k * 0]).astype("u1"), "RGB").save(P / nom, optimize=True)


def lit_image(nom):
    """Comme la page : rouge + 256 x vert. Refuse un fichier qui porterait un profil de couleurs, que le navigateur appliquerait."""
    b = (P / nom).read_bytes(); i, m = 8, []
    while i < len(b): n = int.from_bytes(b[i:i + 4], "big"); m.append(b[i + 4:i + 8].decode()); i += 12 + n
    assert set(m) <= {"IHDR", "PLTE", "tRNS", "IDAT", "IEND"}, (nom, m); a = np.asarray(Image.open(P / nom).convert("RGB")).astype(int); return a[..., 0] + 256 * a[..., 1]


def temperatures(nom): k = lit_image(nom); return np.where(k > 0, k / 10, np.nan)


# ------------------------------------------------------------------ l'après-midi
def calcule(d, sols): t = np.load(C / f"jour_{d}.npy"); assert t.shape == F; return np.where(sols[3] < EAU_JOUR, t, np.nan)


def air_13h():
    """Air mesuré à Bouguenais à 11 h en temps universel, soit 13 h à Nantes en été."""
    from chaleur_sol import meteo
    M = meteo(); return {d: M[datetime.fromisoformat(d) + timedelta(hours=11)][0] for d in DATES}


def apres_midi(sols):
    B = {**juge.jour("vu"), **juge.jour("scelle")}; ici = (sols[3] < EAU_JOUR) & juge.blocs(); air = air_13h(); L = []
    for d in DATES:
        p, m = calcule(d, sols), juge.landsat(d); ecrit_image(p, f"ilots_calcul_{d}.png"); ecrit_image(m, f"ilots_mesure_{d}.png"); b = B[d]; q = b["C4_medianes_calcul_mesure"]; vu = d in juge.VUES; terre = sols[3] < EAU_JOUR
        z = np.load(juge.D / ("vu" if vu else "scelle") / f"landsat_{d}.npz"); h = (datetime.fromisoformat(str(z["heure"])[:19]) + timedelta(seconds=30)).replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Europe/Paris")); assert h.date().isoformat() == d
        bas, haut = [f([np.nanquantile(x[terre], c) for x in (p, m)]) for f, c in ((min, .02), (max, .98))]; note = lambda n: {"mailles": n["mailles"], "rang": n["rang"], "ecart_forme": n["ecart_centre_K"], "decalage": n["biais_K"]}; forme = lambda n: {k: v for k, v in note(n).items() if k != "decalage"}                # ces cartes simples sont centrées sur zéro : leur décalage ne dit rien
        L.append({"date": d, "role": "a servi au réglage" if vu else "mise de côté, jugée", "satellite": "Landsat " + str(z["id"])[3], "heure": f"{h.hour} h {h.minute:02d}", "air_bouguenais_13h": round(air[d], 1), "images": {"calcul": f"ilots_calcul_{d}.png", "mesure": f"ilots_mesure_{d}.png"}, "bornes": [int(np.floor(bas)), int(np.ceil(haut))],
                  "medianes": {k: {"mesure": q[k][1], "calcul": q[k][0], "mailles": q[k][2]} for k in ("eau", "arbres", "herbe", "mineral")}, "ecart_mineral_cimes": {"mesure": round(q["mineral"][1] - q["arbres"][1], 1), "calcul": round(q["mineral"][0] - q["arbres"][0], 1)}, "note": note(b["calcul"]),
                  "a_cote": {"sols_seuls": forme(b["rival_sols"]), **({} if vu else {"sols_et_couleurs": forme(juge.note(np.load(C / f"rival_couleurs_{d}.npy"), m, ici)), "image_du_2026_07_05_recopiee": note(b["autre_date_2026_07_05"])})},
                  "reussi": None if vu else {k: bool(b[k]) for k in ("C2", "C3", "C4")}, "temoins_qui_passent": b["temoins_qui_passent"], "carreaux_sans_mesure": int(np.isnan(m).sum())})
        print(f"  {d} : bornes {L[-1]['bornes']}, note {L[-1]['note']}, écart minéral moins cimes mesuré {L[-1]['ecart_mineral_cimes']['mesure']}")
    return L


# ------------------------------------------------------------------ la fin de nuit
def nuits():
    """Les 52 nuits Aqua gardées par le juge, relues avec ses définitions : écart de chaque maille à la moyenne de la campagne, la même nuit."""
    B = juge.nuit("scelle")["aqua"]; bilan = B.pop("bilan"); M, K, N, t0 = [], [], [], None
    for f in sorted((juge.D / "scelle").glob("modis_*.npz")):
        z = np.load(f); crs, t = str(z["crs"]), Affine(*z["t"]); forme = z[next(k for k in z.files if k.endswith("_LST_Night_1km"))].shape; assert t0 in (None, (crs, t, forme)); t0 = crs, t, forme; q = juge.sols(t, forme, crs); dans = np.isfinite(q).all(0); terre = dans & (q[3] < EAU_NUIT); mi = q[1] + q[2]
        for d in sorted(B):
            if f"{d}_aqua_LST_Night_1km" not in z.files: continue
            a = z[f"{d}_aqua_LST_Night_1km"]; p = np.load(C / f"nuit_{d}_aqua.npy"); ok = (a > 0) & ((z[f"{d}_aqua_QC_Night"] & 3) <= 1) & np.isfinite(p); m = np.where(ok, a * .02 - 273.15, np.nan); p = np.where(ok, p, np.nan); ur, ca = terre & (mi >= .6) & ok, terre & (mi <= .10) & ok; m, p = m - m[ca].mean(), p - p[ca].mean()
            assert abs(m[ur].mean() - B[d]["ecart_mesure_K"]) < .0051 and abs(p[ur].mean() - B[d]["ecart_calcul_K"]) < .0051, d; M.append(m); K.append(p); N.append([d, round((B[d]["heure_solaire"] + 1.55 / 15 + 2) % 24, 1), B[d]["ecart_mesure_K"], B[d]["ecart_calcul_K"], B[d]["corr"]])
    assert len(N) == bilan["nuits"] == 52; return np.array(M), np.array(K), N, bilan, q, dans, t0


def recopie(M, K, N, terre):
    """Deux façons simples, face au calcul de la nuit : recopier la moyenne des nuits qui ont servi au réglage ; garder un écart ville-campagne fixe, appris sur ces mêmes nuits, ou le meilleur possible, choisi en connaissant les 52 nuits."""
    B, D, T = juge.nuit("vu")["aqua"], NUIT["nuits"], []; ca = None
    for f in sorted((juge.D / "vu").glob("modis_*.npz")):
        z = np.load(f); q = juge.sols(Affine(*z["t"]), M.shape[1:], str(z["crs"])); ca = np.isfinite(q).all(0) & (q[3] < EAU_NUIT) & (q[1] + q[2] <= .10)
        for d in D:
            if f"{d}_aqua_LST_Night_1km" in z.files: a = z[f"{d}_aqua_LST_Night_1km"]; ok = (a > 0) & ((z[f"{d}_aqua_QC_Night"] & 3) <= 1); m = np.where(ok, a * .02 - 273.15, np.nan); T.append(m - m[ca & ok].mean())
    assert len(T) == len(D) == 15
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); ref = np.nanmean(T, 0)
    corr = lambda a, b: (lambda o: float(np.corrcoef(a[o], b[o])[0, 1]))(terre & np.isfinite(a) & np.isfinite(b)); assert all(abs(corr(k, m) - v[4]) < .0011 for k, m, v in zip(K, M, N)); c = float(np.mean([B[d]["ecart_mesure_K"] for d in D])); e, x = (np.array([abs(v[2] - w) for v, w in zip(N, L)]) for L in ([v[3] for v in N], [c] * len(N)))
    o = {"statut": "comparaisons ajoutées après le jugement", "nuits_du_reglage": len(D), "carte_recopiee_correlation": round(float(np.median([corr(ref, m) for m in M])), 2), "ecart_fixe": round(c, 1), "ecart_fixe_erreur": round(float(x.mean()), 2), "ecart_fixe_au_mieux": round(float(np.median([v[2] for v in N])), 1), "ecart_fixe_au_mieux_erreur": round(float(np.mean([abs(v[2] - np.median([u[2] for u in N])) for v in N])), 2), "nuits_ou_le_calcul_fait_mieux": int((e < x).sum()), "nuits_au_dela_du_permis": int((e > .5).sum()), "erreur_la_plus_forte": round(float(e.max()), 1)}; print("  nuit, à côté :", o); return o


def coins(crs, t, f):
    """Les coins des mailles MODIS, en mètres dans le repère de la maquette (x vers l'est, z vers le sud), ligne par ligne."""
    j, i = np.meshgrid(np.arange(f[1] + 1), np.arange(f[0] + 1)); x, y = transform(crs, L93, t.c + t.a * j.ravel(), t.f + t.e * i.ravel()); return np.round(np.c_[np.array(x) - O[0], O[1] - np.array(y)]).astype(int)


def fin_de_nuit():
    M, K, N, bilan, q, dans, (crs, t, f) = nuits(); n = np.isfinite(M).sum(0); garde = dans & (2 * n >= len(N))
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); m, p = (np.where(garde, np.nanmean(x, 0), np.nan) for x in (M, K))
    terre = garde & (q[3] < EAU_NUIT); mi = q[1] + q[2]; ur, ca = terre & (mi >= .6), terre & (mi <= .10); assert np.median(m[garde & (q[3] >= .3)]) > np.median(m[terre]) + .5; b = [int(np.floor(min(np.quantile(x[terre], .02) for x in (m, p)))), int(np.ceil(max(np.quantile(x[terre], .98) for x in (m, p))))]; h = [v[1] for v in N]; e = (p - m)[terre]
    print(f"  nuit : {garde.sum()} carreaux montrés sur {dans.sum()} dans le cadre, {terre.sum()} sur la terre, {ur.sum()} très minéraux, {ca.sum()} de campagne ; passages de {min(h)} à {max(h)} h, médiane {np.median(h)}")
    return {"lignes": f[0], "colonnes": f[1], "coins": coins(crs, t, f).ravel().tolist(), "mesure": vide(m), "calcul": vide(p), "a_cote": recopie(M, K, N, dans & (q[3] < EAU_NUIT)), "eau_decalage": round(float((p - m)[garde & ~terre].mean()), 1), "nuits_vues": np.where(garde, n, 0).ravel().tolist(), "eau_pct": [round(100 * float(v)) if g else None for v, g in zip(np.nan_to_num(q[3]).ravel(), garde.ravel())], "mineral_pct": [round(100 * float(v)) if g else None for v, g in zip(np.nan_to_num(mi).ravel(), garde.ravel())], "non_juge": np.flatnonzero(garde & ~terre).tolist(),
            "bornes": b, "neutre": .5, "par_nuit": {"colonnes": ["date", "heure de Nantes", "écart mesuré", "écart calculé", "corrélation"], "lignes": N}, "heures_de_passage": [min(h), round(float(np.median(h)), 1), max(h)], "note": {"nuits": 52, "correlation": bilan["corr"], "correlation_part_minerale": bilan["corr_part_minerale"], "correlation_decale_5km": bilan["corr_temoin_5km"], "erreur_ecart_ville_campagne": bilan["ecart_moyen_K"], "permis": .5, "reussi": bool(bilan["C5"])},
            "moyenne": {"carreaux_mineraux": int(ur.sum()), "carreaux_campagne": int(ca.sum()), "ecart_mesure": round(float(np.mean([v[2] for v in N])), 1), "ecart_calcul": round(float(np.mean([v[3] for v in N])), 1), "carreau_par_carreau": {"erreur_moyenne": round(float(np.abs(e).mean()), 1), "correlation": round(float(np.corrcoef(p[terre], m[terre])[0, 1]), 2)}}}


# ------------------------------------------------------------------ l'ombre
def heures_nantes(z):
    """Le 5 juillet à Nantes, le soleil se lève vers 6 h 15, culmine vers 14 h 10 et se couche vers 22 h 10. En temps universel, la première case de 6 h serait déjà ensoleillée et le maximum tomberait à 12 h."""
    s = z["soleil"]; h = z["heures"].tolist(); hors = s[0] < 255; part = [float((k[hors] > 50).mean()) for k in s]; assert str(z["date"]) == REGLAGE and h == list(range(6, 23)) and h[int(np.argmax(part))] == 14 and part[0] == part[-1] == 0, part; return part


def sols_5m():
    b = json.load(open(R / "data/nm/meta.json"))["bbox_l93"]; o = np.full((1800, 1800), 255, "u1"); reproject(np.load(R / "data/nm/cosia_4m.npy"), o, src_transform=from_origin(b[0], b[3], 4, 4), src_crs=L93, dst_transform=from_origin(351200, 6694000, 5, 5), dst_crs=L93, resampling=Resampling.nearest); return o


def codes_ombre():
    z = np.load(C / "page_jour.npz"); heures_nantes(z); assert z["bbox_l93"].tolist() == [351200, 6685000, 360200, 6694000] and int(z["pas_m"]) == 5; s = z["soleil"][6:13]; assert z["heures"][6:13].tolist() == list(range(12, 19)); bati = s[0] == 255; sol = sols_5m()
    return np.where(bati | (sol == 3), 0, 1 + ((s < 50) * np.array([1, 2, 2, 2, 2, 2, 1], "u1")[:, None, None]).sum(0)).astype("u1"), sol


def ombre():
    k, sol = codes_ombre(); im = Image.fromarray(k, "P"); im.putpalette([v for i in range(13 + 1) for v in (i, i, i)]); im.save(P / "ilots_ombre.png", optimize=True, transparency=0); v = k > 0; h = (k[v] - 1) / 2; moy = lambda c: round(float((k[v & (sol == c)] - 1.).mean() / 2), 1); perdu = round(100 * float((~v)[sol == 1].mean()))
    print(f"  ombre : {(~v).mean():.1%} bâtiment ou eau ; sans aucune ombre {np.mean(h == 0):.1%} ; toujours à l'ombre {np.mean(h == 6):.1%} ; moyenne sous les arbres {moy(4)} h, sols revêtus à découvert {moy(1)} h, herbe {moy(5)} h ; {perdu} % des sols revêtus tombent dans un bâtiment du calcul")
    return {"image": "ilots_ombre.png", "date": REGLAGE, "de": 12, "a": 18, "pas_m": 5, "cadre_l93": [351200, 6685000, 360200, 6694000], "cadre_maquette": [351200 - O[0], O[1] - 6694000, 9000, 9000], "code": "heures = (rouge - 1) / 2 ; rouge 0 : bâtiment ou eau, transparent", "statut": "calculé, pas vérifié", "teintes": ["#f7e8c9", "#a3b5c4", "#2f4a66"], "part_sans_ombre_pct": round(100 * float(np.mean(h == 0))), "part_toujours_a_l_ombre_pct": round(100 * float(np.mean(h == 6))), "moyenne_h": {"sous les arbres": moy(4), "sols revêtus à découvert": moy(1), "herbe": moy(5)}, "moyenne_note": "Tous les points du cadre de 9 km, selon le sol CoSIA. « Sols revêtus à découvert » n'est PAS une moyenne des rues : les rues sous les arbres sont classées « arbres », et une partie des rues étroites tombe dans un bâtiment.", "revetus_pris_pour_du_bati_pct": perdu}


# ------------------------------------------------------------------ phrases et contrôles
def phrases(L, N, H, loin):
    V = [d for d in L if d["reussi"]]; e = [d["note"]["ecart_forme"] for d in V]; f = [-d["note"]["decalage"] for d in V]; c = [d["a_cote"]["sols_et_couleurs"]["ecart_forme"] for d in V]; g = [d["ecart_mineral_cimes"]["mesure"] for d in V]; eau = [d["medianes"]["eau"]["mesure"] - d["medianes"]["eau"]["calcul"] for d in V]; mieux = sum(d["a_cote"]["image_du_2026_07_05_recopiee"]["ecart_forme"] < d["note"]["ecart_forme"] for d in V); rang = sum(d["a_cote"]["image_du_2026_07_05_recopiee"]["rang"] > d["note"]["rang"] for d in V); w = N["note"]; k = N["a_cote"]; z = N["heures_de_passage"]; s = J["resultat_3"]["soir_terra"]; a = J["resultat_4"]
    assert len(V) == 5 and all(all(d["reussi"].values()) for d in V) and min(f) > 0 and 3.7 < min(eau) and max(eau) < 5.4 and max(e) <= 1.5 and mieux == 3 and rang == 5 and k["carte_recopiee_correlation"] > w["correlation"] and k["ecart_fixe_erreur"] > w["erreur_ecart_ville_campagne"] and N["eau_decalage"] <= -.5 and [round(v) for v in z] == [2, 5, 7] and all(d["heure"] in ("12 h 53", "12 h 54") for d in L) and w["reussi"]
    return {
        "essentiel": "En été, vers 13 h, les rues et les toits chauffent bien plus que les arbres et l'eau. En fin de nuit, la ville reste plus chaude que la campagne. Nous avons calculé ces deux cartes, puis nous les avons comparées à des satellites.",
        "surfaces": "Ce sont des températures de surfaces vues du ciel : toits, cimes des arbres, rues, herbe. Ce n'est pas la température de l'air.",
        "apres_midi": {"titre": "L'après-midi, vers 13 h", "mesure": "Mesuré : le satellite Landsat, moyenné par carreau de 100 m.", "calcule": "Calculé : notre bilan de chaleur, d'après la météo mesurée, le relief, les bâtiments, les arbres et la couleur des surfaces vue par satellite.",
                       "honnete": "Le calcul n'a pas utilisé la température mesurée des cinq dates mises de côté.", "verdict": f"Vérifié par satellite sur cinq dates mises de côté, à 100 m près. Une fois retiré le décalage moyen, l'écart est de {entre(e)} °C, pour 1,5 permis.", "decalage": f"Le calcul est trop froid en moyenne : de {entre(f)} °C selon la date.", "simple": f"Une méthode plus simple, qui lit surtout les couleurs vues par satellite, fait à peu près aussi bien : {entre(c)} °C d'écart.",
                       "recopie": "Recopier l'image du 5 juillet 2026 classe mieux les carreaux, du plus frais au plus chaud, cinq fois sur cinq. Ses écarts en °C sont plus justes trois fois sur cinq. D'un été à l'autre, les endroits chauds changent peu.", "contraste": f"Le grand chiffre compare deux groupes de carreaux : ceux que les rues, places et toits couvrent à plus de 70 %, et ceux que les arbres couvrent à plus de 70 %. Nous prenons la valeur du milieu de chaque groupe, dans la partie de la carte qui sert à noter. Sur les cinq dates mises de côté, le satellite mesure {entre(g)} °C d'écart.", "bois": f"Ces carreaux d'arbres sont des bois : {loin} % sont à plus de 5 km du centre. L'écart ne dit pas ce que changerait un arbre dans une rue.", "eau": "L'eau est calculée 4 à 5 °C trop froide. Là où elle couvre au moins 5 % d'un carreau, nous ne montrons que la mesure.", "vides": "Un carreau vide dans la mesure : un nuage, son ombre, ou une donnée manquante.", "reglage": "Le 5 juillet 2026 a servi à régler le calcul. Son bon accord ne prouve rien.", "cinq_dates": "Les notes portent sur un tiers de la carte, tiré au sort et jamais utilisé pour le réglage."},
        "nuit": {"titre": "En fin de nuit", "mesure": "Mesuré : le satellite Aqua de la NASA, par carreau d'environ 1 km. Moyenne de 52 nuits peu nuageuses, en août 2022, juin 2025 et août 2026.", "calcule": f"Calculé : une formule apprise sur {k['nuits_du_reglage']} autres nuits du même satellite, en juillet 2022, juin et juillet 2026. Elle lit sept traits du lieu : sols minéraux, volume des bâtiments, ville alentour, arbres, eau, altitude, grande eau proche. Elle les multiplie par l'écart de l'air entre le jour et la nuit, mesuré dans cinq stations autour de Nantes.", "lecture": "La carte montre l'écart avec la campagne, en °C. C'est toujours la surface, pas l'air.", "verdict": f"Vérifié sur 52 nuits mises de côté : l'écart entre la ville et la campagne est juste à {n2(w['erreur_ecart_ville_campagne'])} °C près en moyenne, pour 0,5 permis. {k['nuits_au_dela_du_permis']} nuits sur 52 dépassent 0,5 °C.", "heure": "Le satellite passe entre 2 h et 7 h, le plus souvent vers 5 h. Les passages les plus tardifs tombent vers le lever du soleil.",
                 "simple": f"Recopier la moyenne de ces {k['nuits_du_reglage']} nuits place mieux la chaleur que notre calcul : ressemblance de {n2(k['carte_recopiee_correlation'])}, contre {n2(w['correlation'])}. Pour l'écart entre la ville et la campagne, dire chaque nuit la même valeur donne {n2(k['ecart_fixe_erreur'])} °C d'erreur si on l'apprend sur ces 15 nuits, et {n2(k['ecart_fixe_au_mieux_erreur'])} si on la choisit après coup. Le calcul : {n2(w['erreur_ecart_ville_campagne'])}. Nous avons ajouté ces comparaisons après le contrôle.",
                 "contraste": f"Dans les quartiers les plus minéraux, la surface reste {n1(N['moyenne']['ecart_mesure'])} °C plus chaude que la campagne, en moyenne. Le calcul donne {n1(N['moyenne']['ecart_calcul'])} °C.", "campagne": "La campagne, ici : les carreaux où rues et bâtiments couvrent 10 % ou moins.", "eau": f"Près de l'eau (10 % ou plus d'un carreau), le calcul n'a pas été noté. Il y est trop froid de {n1(-N['eau_decalage'])} °C en moyenne. Ces carreaux sont hachurés. La nuit, l'eau est plus chaude que la terre. Là où la ville touche l'eau, on ne peut pas séparer les deux effets.", "petit": "Un écart de moins de 0,5 °C ne veut rien dire."},
        "ombre": {"titre": "L'ombre à pied", "statut": "Calculé, pas vérifié.", "lecture": "Heures à l'ombre entre midi et 18 h, un 5 juillet sans nuages, à hauteur de piéton. Ombres des bâtiments, des arbres et du relief.", "limite": f"Le calcul se fait par points de 4 à 5 m : ne pas le lire au point près. {H['revetus_pris_pour_du_bati_pct']} % des sols revêtus y sont pris pour des bâtiments, surtout des rues étroites.", "chiffre": f"Sous les arbres : {n1(H['moyenne_h']['sous les arbres'])} h d'ombre sur 6 en moyenne. Sur les sols revêtus à découvert : {n1(H['moyenne_h']['sols revêtus à découvert'])} h. Ce n'est pas la moyenne des rues : celles sous les arbres sont comptées avec les arbres, et une partie des rues étroites manque.", "pourquoi": "Vers 13 h, le satellite ne permet pas de vérifier nos ombres : un calcul fait exprès avec un soleil au nord obtient presque la même note."},
        "rates": [f"Le soir : raté. L'erreur est de {n2(s['erreur_ecart_ville_campagne_K'])} °C pour 0,5 permis. Nous ne montrons pas de carte du soir.", f"L'air dans les quartiers, la nuit : raté. L'erreur est de {n2(a['C6_erreur_K'])} °C pour 0,7 permis, et l'écart le plus fort est exagéré. Nous ne montrons pas de carte de l'air.", "Le matin et en fin de journée : le calcul des surfaces se trompe trop. Nous ne donnons aucune température à ces heures.", "Les ombres : pas prouvées. Le contrôle sur des photos de rue n'est pas fait."],
        "manque": "La chaleur ressentie n'est mesurée nulle part à Nantes en données ouvertes. Nous ne l'affichons pas.", "lire": "Un carreau n'est ni une rue ni un logement. Il mélange tout ce qu'il contient."}


def controles(L, N):
    V = [d for d in L if d["reussi"]]; r, w, s, a = J["resultat_2"], N["note"], J["resultat_3"]["soir_terra"], J["resultat_4"]; t = J["avant_ouverture_jour"]; col = lambda k, x="note": entre([d[x][k] for d in V], n2); assert "89 %" in t["C10"] and "0,75 K" in t["C11_rate_au_sens_strict"] and all(d["temoins_qui_passent"] == ["temoin_soleil"] for d in V); c = lambda n, g, v, x: {"nom": n, "regle": g, "verdict": v, "resultat": x}
    return [c("L'après-midi, carte contre Landsat (C2)", "ordre des carreaux : 0,70 au moins ; écart sans le décalage moyen : 1,5 °C au plus ; décalage : 3 °C au plus ; sur chaque date", "réussi", f"cinq dates sur cinq : ordre {col('rang')}, écart {col('ecart_forme')} °C, décalage {entre([-d['note']['decalage'] for d in V], n2)} °C trop froid. L'image du 5 juillet 2026, recopiée, classe mieux les carreaux : {entre([d['a_cote']['image_du_2026_07_05_recopiee']['rang'] for d in V], n2)}"),
            c("L'après-midi, faire mieux que les sols seuls (C3)", "au moins aussi bien, sur chaque date", "réussi", f"écart de {col('ecart_forme')} °C, contre {entre([d['a_cote']['sols_seuls']['ecart_forme'] for d in V], n2)} pour les sols seuls. Avec les couleurs vues par satellite, la méthode simple fait à peu près jeu égal : {entre([d['a_cote']['sols_et_couleurs']['ecart_forme'] for d in V], n2)}"),
            c("L'après-midi, ordre des surfaces (C4)", "eau, arbres, herbe, sols minéraux ; écart entre arbres et sols minéraux à 2,5 °C près", "réussi", "cinq dates sur cinq ; au pire, " + n1(max(abs(d["ecart_mineral_cimes"]["mesure"] - d["ecart_mineral_cimes"]["calcul"]) for d in V)) + " °C d'erreur sur l'écart"),
            c("L'après-midi, cartes fausses exprès (C9)", "elles doivent toutes rater", "raté", "la carte décalée de 500 m et les sols mélangés échouent bien, mais le soleil retourné du nord au sud passe : ce contrôle ne prouve rien sur les ombres"),
            c("Fin de nuit, carte contre MODIS (C5)", "ressemblance : 0,65 au moins, et mieux que la seule part de sols minéraux ; écart entre ville et campagne à 0,5 °C près", "réussi", f"52 nuits : ressemblance {n2(w['correlation'])} contre {n2(w['correlation_part_minerale'])}, erreur {n2(w['erreur_ecart_ville_campagne'])} °C ; la carte décalée de 5 km échoue. La moyenne des nuits du réglage, recopiée, ressemble plus : {n2(N['a_cote']['carte_recopiee_correlation'])}"),
            c("Le soir, carte contre MODIS (C5)", "la même règle", "raté", f"{s['nuits']} nuits : ressemblance {n2(s['corr'])}, mais erreur {n2(s['erreur_ecart_ville_campagne_K'])} °C pour 0,5 permis"),
            c("L'air la nuit, au poste de Nantes-Ville (C6)", "0,7 °C d'erreur au plus", "raté", f"{n2(a['C6_erreur_K'])} °C"), c("L'air la nuit, écart le plus fort (C7)", "entre 2,5 et 6 °C", "raté", f"{n1(a['C7_ecart_le_plus_fort_K'])} °C"),
            c("Heure par heure, à la station de Bouguenais (C1)", "3 °C au plus le jour, 2 °C la nuit", "raté", f"{n1(r['ecart_jour_K'])} °C le jour, {n1(r['ecart_nuit_K'])} °C la nuit, après deux essais. Calcul fait pour de l'herbe ; Météo-France ne précise pas le sol sous l'appareil"),
            c("Second programme, écrit à part (C11)", "0,5 °C d'écart au plus", "raté", "0,2 °C par carreau de 100 m, mais 0,75 °C sur le pire carreau"), c("Réglages poussés à leurs limites (C10)", "un écart entre deux rues garde le même sens 8 fois sur 10", "constat", "vrai pour 89 % des paires de rues ; nous ne mettons en avant aucun écart sous 0,5 °C"), c("Ombres contre photos de rue (C8)", "27 points justes sur 30", "pas fait", "à faire")]


# ------------------------------------------------------------------ écrire
def ecrire():
    sols = juge.sols(); L = apres_midi(sols); N = fin_de_nuit(); H = ombre(); y, x = np.mgrid[:F[0], :F[1]]; bois = (sols[4] > .7) & juge.blocs(); loin = round(100 * float((np.hypot(349050 + 100 * x - 355300, 6698950 - 100 * y - 6689400) > 5000)[bois].mean()))
    d = {"ecrit_le": "2026-12-29", "unite": "°C", "sources": "Température des surfaces : Landsat 8 et 9 (USGS et NASA), MODIS sur Aqua (NASA). Météo : Météo-France, Nantes-Bouguenais. Sols : IGN, CoSIA. Relief, bâtiments et arbres : IGN, LiDAR HD et BD TOPO. Calcul : le projet.",
         "provenance": {"mesure": ["les températures Landsat et MODIS", "la météo heure par heure à Bouguenais, et l'écart entre le jour et la nuit dans cinq stations autour de Nantes", "le relief et les hauteurs, au LiDAR (vols de 2024)"], "calcule": ["les cartes dites « calculées »", "la formule de la nuit, apprise sur 15 nuits de satellite", "les heures d'ombre"], "suppose": ["la hauteur des arbres là où le LiDAR manque", "la réaction de chaque matière à la chaleur, avec des valeurs courantes puis réglées sur quatre images de l'après-midi", "une ville inchangée de 2022 à 2026 : relief de 2024, sols de 2025"]},
         "teintes": TEINTES, "teintes_note": "Du plus frais au plus chaud, dégradé continu entre les bornes. Mêmes bornes pour le calcul et la mesure d'une même date.", "finesse": "100 m l'après-midi, 1 km la nuit : rien à l'adresse",
         "apres_midi": {"cadre_l93": CADRE, "cadre_maquette": [CADRE[0] - O[0], O[1] - CADRE[3], 14000, 18000], "colonnes": 140, "lignes": 180, "pas_m": 100, "code": "°C = (rouge + 256 x vert) / 10 ; 0 : vide. Dans le calcul, vide = eau ; dans la mesure, vide = nuage ou donnée absente.", "groupes": {"eau": "Eau", "arbres": "Cimes des arbres", "herbe": "Herbe", "mineral": "Sols minéraux et toits"}, "groupes_note": "Médiane des carreaux couverts à plus de 70 % par un même sol, dans les blocs que le juge note.", "dates": L},
         "nuit": N, "ombre": H, "phrases": phrases(L, N, H, loin), "controles": controles(L, N)}
    t = json.dumps(d, ensure_ascii=False, separators=(",", ":"), allow_nan=False); assert "—" not in t and "–" not in t and " K " not in t; g = SORTIE.with_suffix(".tmp"); g.write_text(t); os.replace(g, SORTIE)


# ------------------------------------------------------------------ contrôler
def axes(noms, t, f, crs=L93):
    """Mailles traversées par l'axe d'une rivière de la BD TOPO : un repère indépendant des sols CoSIA et du satellite."""
    T = [x["geometry"] for x in json.load(open(R / "data/nm/troncons_hydro.geojson"))["features"] if x["geometry"] and str(x["properties"]["cpx_toponyme_de_cours_d_eau"]) in noms]; assert T
    if crs != L93:
        from rasterio.warp import transform_geom
        T = [transform_geom(L93, crs, g) for g in T]
    return rasterize(T, f, transform=t) > 0


def verifier():
    D = json.loads(SORTIE.read_text()); sols = juge.sols(); terre, cote = sols[3] < EAU_JOUR, juge.blocs(); ok = True
    def dit(nom, v, cond):
        nonlocal ok; ok &= bool(cond); print(("  ✓ " if cond else "  ✗ ") + nom, ":", v)
    loire, erdre = (axes(n, juge.G, F) for n in (("Fleuve la Loire", "la Loire"), ("l'Erdre/Canal de Nantes à Brest", "Rivière l'Erdre"))); tour = {"nord-sud": lambda a: a[::-1], "est-ouest": lambda a: a[:, ::-1], "décalée de 500 m": lambda a: np.roll(a, 5, (0, 1))}; y, x = np.mgrid[:F[0], :F[1]]; X, Y = 349050 + 100 * x, 6698950 - 100 * y
    parcs = {"Procé": (-1010 + O[0], 1909 + O[1]), "Grand Blottereau": (4605 + O[0], 1996 + O[1]), "Gaudinière": (-626 + O[0], 4448 + O[1])}                # lieux frais de Nantes Métropole (couches/points.json). Le Grand Blottereau n'est plus frais que de 0,4 à 0,7 °C : constaté le 29 décembre 2026, gardé ici tel quel
    rows = {r["date"]: r for r in D["apres_midi"]["dates"]}; refait = J["resultat_5"]["dates"]
    for d in DATES:
        p, m = (temperatures(rows[d]["images"][k]) for k in ("calcul", "mesure")); P0, M0 = np.load(C / f"jour_{d}.npy"), juge.landsat(d); dit(f"{d}, images relues", f"écart au plus {np.nanmax(abs(p - P0)):.3f} et {np.nanmax(abs(m - M0)):.3f} °C ; vides {np.isnan(p).sum()} et {np.isnan(m).sum()}", np.nanmax(abs(p - P0)) < .0501 and np.nanmax(abs(m - M0)) < .0501 and (np.isnan(p) == ~terre).all() and (np.isnan(m) == np.isnan(M0)).all())
        frais = lambda a, q: float(np.nanmean(a[q]) - np.nanmean(a[terre])); e = {n: frais(m, a) for n, a in (("Loire", loire), ("Erdre", erdre))}; f = {n: round(max(frais(g(m), loire), frais(g(m), erdre)), 1) for n, g in tour.items()}; dit("   calage de la mesure sur la Loire et l'Erdre, écart à la terre", {k: round(v, 1) for k, v in e.items()} | {"retournée ou décalée, au mieux": f}, max(e.values()) < -6 and min(f.values()) > .6 * max(e.values()))
        c = float(np.isnan(p)[loire | erdre].mean()); g_ = {n: round(float(np.isnan(g(p))[loire | erdre].mean()), 2) for n, g in tour.items()}; dit("   calage du calcul : part des axes de rivière dans l'eau masquée", (round(c, 2), g_), c > .9 and max(g_.values()) < .6)
        r = {n: [round(float(np.nanmean(a[np.hypot(X - u, Y - v) < 150]) - np.nanmean(a[(np.hypot(X - u, Y - v) > 500) & (np.hypot(X - u, Y - v) < 1000) & terre])), 1) for a in (m, p)] for n, (u, v) in parcs.items()}; dit("   parcs face à leur entourage (mesure, calcul) : calcul à 1 °C près, Procé et la Gaudinière nettement plus frais", r, all(abs(v[0] - v[1]) <= 1.01 for v in r.values()) and max(*r["Procé"], *r["Gaudinière"]) < -1)
        ici = terre & (cote if d != REGLAGE else ~cote) & np.isfinite(p); n = juge.note(p, m, ici); w = rows[d]["note"]; proche = abs(n["rang"] - w["rang"]) <= .0021 and abs(n["ecart_centre_K"] - w["ecart_forme"]) < .0151 and abs(n["biais_K"] - w["decalage"]) < .0151 and n["mailles"] == w["mailles"]; dit("   note du juge retrouvée depuis les images", n, proche)
        if d != REGLAGE:
            o = refait[d]; q = {k: [rows[d]["medianes"][k][j] for j in ("calcul", "mesure")] for k in o["medianes_calcul_mesure"]}; dit("   même note, mêmes médianes que resultat_5, et critère C2 tenu", (q, rows[d]["a_cote"]["sols_et_couleurs"]["ecart_forme"]), q == o["medianes_calcul_mesure"] and all(w[a] == o["calcul"][b] for a, b in (("mailles", "mailles"), ("rang", "rang"), ("ecart_forme", "ecart_centre_K"), ("decalage", "biais_K"))) and rows[d]["a_cote"]["sols_et_couleurs"]["ecart_forme"] == o["sols_et_couleurs"]["ecart_centre_K"] and juge.c2(n))
            z = {k: float(np.nanmedian(a[(cote if d != REGLAGE else ~cote) & (s > .7) & np.isfinite(p) & np.isfinite(m)])) for k, s, a in (("arbres", sols[4], p), ("herbe", sols[5], p), ("mineral", sols[1] + sols[2], p))}; dit("   médianes retrouvées depuis les images", {k: round(v, 1) for k, v in z.items()}, all(abs(v - rows[d]["medianes"][k]["calcul"]) < .101 for k, v in z.items()))
    N = D["nuit"]; M, K, L, bilan, q, dans, (crs, t, f) = nuits(); a = np.array(N["mesure"], "f8").reshape(f), np.array(N["calcul"], "f8").reshape(f); garde = np.isfinite(a[0])
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); b = np.nanmean(M, 0), np.nanmean(K, 0)
    dit("nuit, valeurs relues", [round(float(np.nanmax(abs(u - v))), 3) for u, v in zip(a, b)], all(np.nanmax(abs(u - v)) < .0501 for u, v in zip(a, b)) and garde.sum() > .97 * dans.sum()); l = N["par_nuit"]["lignes"]; e = round(float(np.mean([abs(v[3] - v[2]) for v in l])), 2), round(float(np.median([v[4] for v in l])), 3); dit("nuit, note du juge retrouvée nuit par nuit (erreur, corrélation)", e, e == (J["resultat_3"]["fin_de_nuit_aqua"]["erreur_ecart_ville_campagne_K"], J["resultat_3"]["fin_de_nuit_aqua"]["corr"]) and len(l) == 52)
    s = np.array(N["coins"], "f8").reshape(f[0] + 1, f[1] + 1, 2); g = np.random.default_rng(20261229); x, y = g.uniform(329500, 369500, 1500), g.uniform(6677500, 6703500, 1500); u, v = map(np.array, transform(L93, crs, x, y)); i, j = (v - t.f) / t.e, (u - t.c) / t.a; net = (abs(i - np.round(i)) > .005) & (abs(j - np.round(j)) > .005); import shapely; car = shapely.polygons(np.stack([s[:-1, :-1], s[:-1, 1:], s[1:, 1:], s[1:, :-1]], 2).reshape(-1, 4, 2)); arbre = shapely.STRtree(car); pt, ca = arbre.query(shapely.points(np.c_[x - O[0], O[1] - y][net]), predicate="within")
    attendu = (np.floor(i[net]) * f[1] + np.floor(j[net])).astype(int); dit("nuit, contours en Lambert 93 : 1 500 points au hasard tombent dans la bonne maille", (len(ca), int((ca == attendu[pt]).sum())), len(ca) == net.sum() and (ca == attendu[pt]).all())
    r = axes(("Fleuve la Loire", "la Loire", "Plan d'Eau de l'Erdre", "l'Erdre/Canal de Nantes à Brest", "Rivière l'Erdre"), t, f, crs) & garde; eau = np.array([np.nan if w is None else w for w in N["eau_pct"]], "f8").reshape(f); h = {n: round(float(np.nanmean(k(eau)[r])), 1) for n, k in tour.items() if n[0] != "d"}; dit("nuit, eau des carreaux sous l'axe des rivières, en % (puis retournée)", (round(float(eau[r].mean()), 1), h), eau[r].mean() > 1.8 * max(h.values())); mn = np.array([np.nan if w is None else w for w in N["mineral_pct"]], "f8").reshape(f)
    lien = lambda u: (lambda o: round(float(np.corrcoef(u[o], mn[o])[0, 1]), 2))(np.isfinite(u) & np.isfinite(mn) & (eau < 10)); e = lien(a[0]), lien(a[1]), {n: lien(k(a[0])) for n, k in tour.items() if n[0] != "d"}; dit("nuit, sens de la carte : lien avec les sols minéraux (mesure, calcul, puis mesure retournée)", e, min(e[:2]) > .5 and max(e[2].values()) < .8 * e[0])
    com = shapely.union_all([shapely.make_valid(shapely.from_geojson(json.dumps(q_["geometry"]))) for q_ in json.load(open(R / "data/nm_communes.geojson"))["features"]]); com = shapely.transform(com, lambda c: np.c_[transform("EPSG:4326", L93, c[:, 0], c[:, 1])] - O); com = shapely.transform(com, lambda c: c * [1, -1]); hors = 1 - shapely.union_all(car[garde.ravel()]).intersection(com).area / com.area; dit("nuit, part des 24 communes sans valeur", f"{hors:.2%}", hors < .01)
    k, sol = codes_ombre(); w = lit_image("ilots_ombre.png") & 255; alpha = np.asarray(Image.open(P / "ilots_ombre.png").convert("RGBA"))[..., 3]; dit("ombre relue", (w.shape, int(w.max())), (w == k).all() and ((alpha == 0) == (k == 0)).all() and w.max() == 13)
    bat = np.load(C / "page_jour.npz")["soleil"][0] == 255; e = float((sol[bat] == 2).mean()), [round(float((sol[g_(bat)] == 2).mean()), 2) for g_ in (tour["nord-sud"], tour["est-ouest"])]; dit("ombre, calage : bâtiments du calcul sur les bâtiments CoSIA (puis retournés)", (round(e[0], 2), e[1]), e[0] > .7 and max(e[1]) < .5)
    Q = [*P.glob("ilots_*.png"), SORTIE]; o = sum(q.stat().st_size for q in Q); dit("poids", (len(Q), "fichiers", round(o / 1e6, 2), "Mo, dont chaleur.json", SORTIE.stat().st_size // 1024, "Ko"), o < 2.5e6 and len(Q) == 14); print("tout est cohérent" if ok else "ÉCARTS À REGARDER"); return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["verifier"]): sys.exit(__doc__)
    if not sys.argv[1:]: ecrire()
    sys.exit(verifier())
