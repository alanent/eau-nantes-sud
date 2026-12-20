"""Vingt ans de crues à Redon (2005-2026) : les crues de la Vilaine à Redon, leurs causes, leur fréquence.

    python simulation/redon/redon_niveaux.py     ->  data/redon/niveaux.json (hauteurs maximales du jour, déjà là)
    python simulation/redon/redon_crues.py       ->  data/redon/crues/ (débits, pluie, crues.json) et out/france/redon_crues_*.png

Données (Licence Ouverte) :
  - hauteurs : Hub'Eau, hydrométrie, HIXnJ (data/redon/niveaux.json) ; la Vilaine à Redon a son zéro au zéro NGF ;
  - débits moyens du jour (QmnJ, Hub'Eau) des rivières qui se rejoignent à Redon : la Vilaine à Guichen (avec l'Ille, le Meu, la
    Seiche), le Don à Guémené-Penfao, l'Oust à Saint-Gravé, l'Aff à Quelneuc, l'Arz à Molac ;
  - pluie du jour (Météo-France, données climatologiques de base quotidiennes, Ille-et-Vilaine, Morbihan, Loire-Atlantique) :
    la moyenne des postes du bassin de la Vilaine en amont de Redon qui ont mesuré au moins 90 % des jours depuis 2005.
L'étendue de l'eau pour un niveau à Redon reprend les hectares et les bâtiments touchés que calcule l'application
(app/site/redon/meta.json, modèle statique de simulation/redon/redon_eau.py), les autres stations suivant Redon comme dans le
curseur : c'est un ordre de grandeur, chaque crue ayant sa propre pente entre l'Oust et la Vilaine.
Une crue : un passage de Redon au-dessus de SEUIL (3,5 m NGF), les passages séparés de moins de 10 jours comptant pour une seule.
L'année hydrologique va de septembre à août (« 2024-25 »). REFAIRE=1 : retélécharger.
"""
import io, json, os, time
import numpy as np, pandas as pd, requests
from scipy import stats

t0 = time.time(); D = "data/redon/crues"; os.makedirs(D, exist_ok=True); os.makedirs("out/france", exist_ok=True)
log = lambda *a: print(f"[{time.time() - t0:4.0f} s]", *a, flush=True)
S = requests.Session(); S.headers["User-Agent"] = "etude-hydrologie-opendata"
REFAIRE = bool(os.environ.get("REFAIRE")); DEBUT = "2005-07-01"; SEUIL = 3.5

RIVIERES = {"vilaine": ("J750061001", "la Vilaine à Guichen"), "don": ("J795301020", "le Don à Guémené-Penfao"),
            "oust": ("J850231002", "l'Oust à Saint-Gravé"), "aff": ("J863241001", "l'Aff à Quelneuc"), "arz": ("J881301001", "l'Arz à Molac")}

# ---------- les débits ----------
fq = f"{D}/debits.json"
if REFAIRE or not os.path.exists(fq):
    Q = {}
    for k, (code, nom) in RIVIERES.items():
        d, url, p = {}, "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab", dict(code_entite=code, grandeur_hydro_elab="QmnJ",
                    date_debut_obs_elab="2005-01-01", size=20000, format="json", fields="date_obs_elab,resultat_obs_elab")
        while url:
            j = S.get(url, params=p, timeout=120).json()
            d.update({o["date_obs_elab"]: o["resultat_obs_elab"] / 1000 for o in j["data"] if o["resultat_obs_elab"] is not None})   # l/s -> m3/s
            url, p = j.get("next"), None
        Q[k] = d; log(f"{nom} : {len(d)} jours")
    json.dump(Q, open(fq, "w"))
Q = pd.DataFrame({k: pd.Series(v) for k, v in json.load(open(fq)).items()}); Q.index = pd.to_datetime(Q.index); Q = Q.sort_index().asfreq("D")

# ---------- la pluie ----------
fp = f"{D}/pluie.csv"
if REFAIRE or not os.path.exists(fp):
    B = "https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/Q_{}_{}_RR-T-Vent.csv.gz"
    T = []
    for dep in ("35", "56", "44"):
        for per in ("previous-1950-2024", "latest-2025-2026"):
            r = S.get(B.format(dep, per), timeout=300); r.raise_for_status()
            t = pd.read_csv(io.BytesIO(r.content), sep=";", compression="gzip", usecols=["NUM_POSTE", "NOM_USUEL", "LAT", "LON", "AAAAMMJJ", "RR"],
                            dtype={"NUM_POSTE": str})
            T.append(t[t.AAAAMMJJ >= 20050101]); log(f"pluie {dep} {per} : {len(T[-1])} lignes")
    T = pd.concat(T)
    # le bassin de la Vilaine en amont de Redon, grossièrement : à l'est de Josselin, au nord de Redon, au sud des Côtes-d'Armor
    T = T[(T.LON.between(-2.75, -1.05)) & (T.LAT.between(47.62, 48.40))]
    T["date"] = pd.to_datetime(T.AAAAMMJJ.astype(str))
    P = T.pivot_table(index="date", columns="NUM_POSTE", values="RR").asfreq("D")
    P = P.loc[:, P.notna().mean() >= 0.9]; P = P.loc[:P.notna().sum(axis=1).ne(0)[::-1].idxmax()]   # jusqu'au dernier jour mesuré
    noms = T.drop_duplicates("NUM_POSTE").set_index("NUM_POSTE").loc[P.columns, ["NOM_USUEL", "LAT", "LON"]]
    pd.DataFrame({"pluie": P.mean(axis=1).round(2), "postes": P.notna().sum(axis=1)}).to_csv(fp)
    noms.to_csv(f"{D}/postes.csv"); log(f"pluie : {P.shape[1]} postes, jusqu'au {P.index[-1].date()}")
PL = pd.read_csv(fp, index_col=0, parse_dates=True)["pluie"]; POSTES = pd.read_csv(f"{D}/postes.csv")

# ---------- les hauteurs ----------
N = json.load(open("data/redon/niveaux.json"))
H = pd.DataFrame({k: pd.Series(s["h"]) for k, s in N.items()}); H.index = pd.to_datetime(H.index); H = H.sort_index().asfreq("D")
H = H.loc[DEBUT:]; R = H["redon"]
FIN = R.last_valid_index(); log(f"Redon : {R.notna().sum()} jours du {R.first_valid_index().date()} au {FIN.date()}, {R.isna().sum()} manquants")
an = lambda d: d.year + (d.month >= 9)                                                   # année hydrologique, nommée par son été
nom_an = lambda a: f"{a - 1}-{str(a)[2:]}"

# l'étendue de l'eau selon le niveau à Redon (le curseur de l'application)
M = json.load(open("app/site/redon/meta.json")); ns = np.arange(len(M["ha"])) / 20
niv_s = np.interp(ns, [0, 1, 2, 3], [n["redon"] for n in M["noeuds"]])
etendue = lambda h: (float(np.interp(h, niv_s, M["ha"])), int(round(np.interp(h, niv_s, M["bat"]))))

# ---------- les maxima annuels ----------
A = []
for a, x in R.groupby(R.index.map(an)):
    hv = x[x.index.month.isin([11, 12, 1, 2, 3])]
    if len(hv) < 140 or hv.notna().mean() < 0.9: continue                                # l'hiver (novembre à mars) mesuré à 90 % au moins
    d = x.idxmax(); ha, bat = etendue(x.max())
    A.append(dict(annee=int(a), nom=nom_an(a), max=round(float(x.max()), 2), date=d.strftime("%Y-%m-%d"), jours_3=int((x > 3).sum()),
                  jours_35=int((x > 3.5).sum()), jours_4=int((x > 4).sum()), ha=round(ha), bat=bat, manquants=int(x.isna().sum())))
A = pd.DataFrame(A); log(f"{len(A)} années hydrologiques complètes, de {A.nom.iloc[0]} à {A.nom.iloc[-1]}")

# loi de Gumbel et GEV sur les maxima annuels, périodes de retour
loc, sc_ = stats.gumbel_r.fit(A["max"]); gev = stats.genextreme.fit(A["max"])
retour = {T: dict(gumbel=round(float(stats.gumbel_r.ppf(1 - 1 / T, loc, sc_)), 2), gev=round(float(stats.genextreme.ppf(1 - 1 / T, *gev)), 2))
          for T in (2, 5, 10, 20, 50, 100)}
periode = lambda h: dict(gumbel=round(float(1 / stats.gumbel_r.sf(h, loc, sc_)), 1), gev=round(float(1 / max(stats.genextreme.sf(h, *gev), 1e-6)), 1),
                         empirique=round((len(A) + 1) / max(1, (A["max"] >= round(h, 2)).sum()), 1))
# tendance : Mann-Kendall (tau de Kendall contre le temps) et pente de Sen
tend = {}
for c in ("max", "jours_3", "jours_35"):
    tau, p = stats.kendalltau(A.annee, A[c]); sen = stats.theilslopes(A[c], A.annee)[0]
    tend[c] = dict(tau=round(float(tau), 2), p=round(float(p), 2), sen_par_decennie=round(float(sen * 10), 2))

# ---------- les crues : passages au-dessus du seuil ----------
haut = (R > SEUIL).fillna(False); E = []; i = 0; dates = R.index
deb = [d for d, v, w in zip(dates[1:], haut.values[1:], haut.values[:-1]) if v and not w]
fins = [d for d, v, w in zip(dates[:-1], haut.values[:-1], haut.values[1:]) if v and not w]
if haut.iloc[0]: deb = [dates[0]] + deb
if haut.iloc[-1]: fins = fins + [dates[-1]]
ep = []
for d0, d1 in zip(deb, fins):
    if ep and (d0 - ep[-1][1]).days <= 10: ep[-1][1] = d1
    else: ep.append([d0, d1])
for d0, d1 in ep:
    x = R[d0:d1]; dp = x.idxmax(); hp = float(x.max()); ha, bat = etendue(hp)
    # la montée : depuis le dernier jour sous 3 m avant le pic
    av = R[:dp]; d3 = av[av < 3].last_valid_index() if (av < 3).any() else d0
    q = Q.loc[dp - pd.Timedelta(days=2): dp + pd.Timedelta(days=2)].max()               # débits de pointe autour du pic de Redon
    qa = Q.loc[dp - pd.Timedelta(days=10): dp].max()
    E.append(dict(debut=d0.strftime("%Y-%m-%d"), fin=d1.strftime("%Y-%m-%d"), pic=dp.strftime("%Y-%m-%d"), max=round(hp, 2),
                  jours=int((x > SEUIL).sum()), duree=(d1 - d0).days + 1, montee=(dp - d3).days, ha=round(ha), bat=bat,
                  avessac=round(float(H.avessac.get(dp, np.nan)), 2), ile_aux_pies=round(float(H.ile_aux_pies.get(dp, np.nan)), 2),
                  rieux=round(float(H.rieux.get(dp, np.nan)), 2),
                  **{f"q_{k}": round(float(qa[k]), 1) for k in RIVIERES},
                  pluie_10=round(float(PL[dp - pd.Timedelta(days=10):dp].sum()), 0), pluie_30=round(float(PL[dp - pd.Timedelta(days=30):dp].sum()), 0),
                  pluie_90=round(float(PL[dp - pd.Timedelta(days=90):dp].sum()), 0), annee=nom_an(an(dp))))
E = pd.DataFrame(E); E["rang"] = E["max"].rank(ascending=False, method="first").astype(int)
log(f"{len(E)} crues au-dessus de {SEUIL} m ; la plus haute : {E.loc[E['max'].idxmax(), 'pic']} ({E['max'].max()} m)")

# ---------- ce qui fait monter Redon ----------
# la pluie : cumul sur n jours avant le pic des maxima annuels ; corrélation de rang (Spearman) avec la hauteur
lien = {}
for n in (10, 30, 60, 90):
    cum = [float(PL[pd.Timestamp(d) - pd.Timedelta(days=n):pd.Timestamp(d)].sum()) for d in A.date]
    rho, p = stats.spearmanr(cum, A["max"]); lien[f"pluie_{n}"] = dict(rho=round(float(rho), 2), p=round(float(p), 3))
# les débits : la somme des cinq rivières, moyenne glissante sur 3 jours, contre la hauteur à Redon, en hiver
QS = Q.sum(axis=1, min_count=4).rolling(3, center=True).mean()
j = pd.concat([R, QS.rename("q")], axis=1, sort=True).dropna(); j = j[j.index.month.isin([11, 12, 1, 2, 3])]
rho, _ = stats.spearmanr(j.q, j.redon); lien["debit_jour"] = dict(rho=round(float(rho), 2))
# la part de chaque rivière dans le débit de pointe des crues
part = {k: round(float((E[f"q_{k}"] / E[[f"q_{r}" for r in RIVIERES]].sum(axis=1)).median()), 2) for k in RIVIERES}
# les saisons : le mois des pics
mois = E.pic.str[5:7].astype(int).value_counts().sort_index().to_dict()
mois_an = pd.to_datetime(A.date).dt.month.value_counts().sort_index().to_dict()
# la pluie d'hiver (novembre à février) de chaque année et le maximum
hiv = {int(a): float(PL[(PL.index >= f"{a - 1}-11-01") & (PL.index < f"{a}-03-01")].sum()) for a in A.annee}
A["pluie_hiver"] = A.annee.map(hiv).round(0); rho_h, p_h = stats.spearmanr(A.pluie_hiver, A["max"])
lien["pluie_hiver"] = dict(rho=round(float(rho_h), 2), p=round(float(p_h), 3))
normale_hiver = float(np.median(list(hiv.values())))

OUT = dict(periode=[str(R.first_valid_index().date()), str(FIN.date())], seuil=SEUIL, jours=int(R.notna().sum()),
           annees=A.to_dict("records"), crues=E.sort_values("pic").to_dict("records"), retour=retour,
           periode_2025=periode(5.141), gumbel=[round(loc, 3), round(sc_, 3)], gev=[round(v, 3) for v in gev], tendance=tend, lien=lien,
           part=part, mois=mois, mois_an=mois_an, normale_hiver=round(normale_hiver), postes=len(POSTES),
           rivieres={k: v[1] for k, v in RIVIERES.items()}, mediane_max=round(float(A["max"].median()), 2),
           ete=round(float(R[R.index.month == 8].median()), 2))
json.dump(OUT, open(f"{D}/crues.json", "w"), ensure_ascii=False, indent=1, default=float)

# ---------- résumé ----------
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(A[["nom", "max", "date", "jours_3", "jours_35", "jours_4", "ha", "bat", "pluie_hiver", "manquants"]].to_string(index=False))
print(E[["pic", "max", "duree", "jours", "montee", "ha", "bat", "avessac", "ile_aux_pies", "rieux"] + [f"q_{k}" for k in RIVIERES] + ["pluie_10", "pluie_30", "pluie_90"]].to_string(index=False))
print(json.dumps(dict(retour=retour, periode_2025=OUT["periode_2025"], tendance=tend, lien=lien, part=part, mois=mois, mois_an=mois_an,
                      normale_hiver=OUT["normale_hiver"], postes=len(POSTES), mediane=OUT["mediane_max"], ete=OUT["ete"]), indent=1))
log(f"{D}/crues.json")

# ---------- les figures : out/france/redon_crues_*.png ----------
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.font_manager import FontProperties
PO = "data/france/polices/avenir_"; pol = lambda st="regular", t=9: FontProperties(fname=f"{PO}{st}.ttf", size=t)
ENCRE, GRIS, GRILLE, BLEU, ROUGE = "#1c2733", "#6b737b", "#e4e4e4", "#257de0", "#b8322a"
COUL = {"vilaine": "#257de0", "oust": "#f47230", "don": "#00b894", "aff": "#f2a600", "arz": "#ee7fac"}
NOMS = {"vilaine": "la Vilaine (Guichen)", "oust": "l'Oust (Saint-Gravé)", "don": "le Don", "aff": "l'Aff", "arz": "l'Arz"}
HIST = [(1936, 5.46), (1995, 5.35), (2001, 5.34)]                                        # repères de crue à Redon (reperesdecrues.developpement-durable.gouv.fr)
def axe(ax, ylab=None):
    for c in ("top", "right"): ax.spines[c].set_visible(False)
    for c in ("left", "bottom"): ax.spines[c].set_color("#b9b9b9")
    ax.tick_params(colors=GRIS, length=3); ax.grid(axis="y", color=GRILLE, lw=0.7); ax.set_axisbelow(True)
    for l_ in ax.get_xticklabels() + ax.get_yticklabels(): l_.set_fontproperties(pol("regular", 8.5))
    if ylab: ax.set_ylabel(ylab, fontproperties=pol("regular", 8.5), color=GRIS)
def titre(fig, t, st):
    fig.text(0.012, 0.965, t, fontproperties=pol("demi", 14), color=ENCRE, va="top")
    fig.text(0.012, 0.905, st, fontproperties=pol("regular", 9.5), color=GRIS, va="top")
def source(fig, s): fig.text(0.012, 0.012, s, fontproperties=pol("regular", 7), color=GRIS)
SRC = "Hub'Eau (SCHAPI, DREAL Bretagne, EPTB Vilaine), Météo-France ; hauteurs en m NGF, maximum du jour"
FIG = lambda n: f"out/france/redon_crues_{n}.png"
virg = lambda v, n=2: f"{v:.{n}f}".replace(".", ",")
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
E_ = E.copy(); E_["d"] = pd.to_datetime(E_.pic)

# 1. la chronique 2005-2026
fig = plt.figure(figsize=(12, 5.2), dpi=160); ax = fig.add_axes([0.055, 0.1, 0.9, 0.7])
ax.fill_between(R.index, SEUIL, R.where(R > SEUIL), color=BLEU, alpha=0.35, lw=0)
ax.plot(R.index, R, color=ENCRE, lw=0.6)
for v, t_ in ((OUT["ete"], f"l'été : {virg(OUT['ete'])} m"), (OUT["mediane_max"], f"la crue d'un hiver sur deux : {virg(OUT['mediane_max'])} m"), (SEUIL, f"seuil des crues : {virg(SEUIL, 1)} m")):
    ax.axhline(v, color=GRIS, lw=0.8, ls=(0, (3, 3)))
    ax.text(pd.Timestamp("2016-07-01"), v + 0.035, t_, fontproperties=pol("medium", 8), color=GRIS, va="bottom", ha="center", bbox=dict(fc="white", ec="none", pad=1))
for d_ in ("2014-02-15", "2019-12-24", "2025-01-30", "2026-02-21"):
    e = E_[E_.pic == d_].iloc[0]
    ax.annotate(f"{virg(e['max'])} m\n{MOIS[e['d'].month - 1]} {e['d'].year}", (e["d"], e["max"]), xytext=(0, 6), textcoords="offset points", ha="center",
                va="bottom", fontproperties=pol("demi", 8), color=ENCRE)
ax.annotate("3,62 et 3,63 m\njanvier 2008 et 2009", (pd.Timestamp("2008-07-20"), 3.64), xytext=(0, 6), textcoords="offset points", ha="center", va="bottom",
            fontproperties=pol("demi", 8), color=ENCRE)
for a_, v in HIST:
    ax.axhline(v, xmin=0.985, xmax=1.0, color=ROUGE, lw=1.6, clip_on=False)
ax.text(1.0, 5.6, "1936 · 1995 · 2001", transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontproperties=pol("demi", 7.5), color=ROUGE)
ax.set_ylim(1.8, 5.85); ax.set_xlim(R.index[0], R.index[-1] + pd.Timedelta(days=60)); ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
axe(ax, "niveau de la Vilaine à Redon, m NGF")
titre(fig, "La Vilaine à Redon, 2005-2026", f"Le niveau de chaque jour. En bleu, les {len(E)} crues au-dessus de {virg(SEUIL, 1)} m ; en rouge à droite, les grandes crues d'avant les mesures (1936, 1995, 2001)")
source(fig, SRC + " ; repères de crue : reperesdecrues.developpement-durable.gouv.fr"); fig.savefig(FIG("chronique"), facecolor="white"); plt.close(fig)

# 2. les maxima de chaque hiver, et la pluie de l'hiver
fig = plt.figure(figsize=(12, 6.4), dpi=160)
a1 = fig.add_axes([0.06, 0.42, 0.92, 0.43]); a2 = fig.add_axes([0.06, 0.08, 0.92, 0.25], sharex=a1); x = np.arange(len(A))
c_ = [ROUGE if v >= 4.5 else BLEU if v > SEUIL else "#9dc8f7" for v in A["max"]]
a1.bar(x, A["max"] - 1.8, bottom=1.8, color=c_, width=0.72)
for i, v in enumerate(A["max"]): a1.text(i, v + 0.05, virg(v), ha="center", fontproperties=pol("demi" if v > SEUIL else "regular", 8), color=ENCRE)
a1.axhline(SEUIL, color=GRIS, lw=0.8, ls=(0, (3, 3))); a1.set_ylim(1.8, 5.6); axe(a1, "maximum de l'année, m NGF")
a2.bar(x, A.pluie_hiver, color="#84b9f3", width=0.72); a2.axhline(OUT["normale_hiver"], color=GRIS, lw=0.8, ls=(0, (3, 3)))
a2.text(len(A) - 0.5, OUT["normale_hiver"] + 8, f"médiane {OUT['normale_hiver']} mm", ha="right", fontproperties=pol("medium", 8), color=GRIS)
axe(a2, "pluie nov.-févr., mm"); a2.set_xticks(x); a2.set_xticklabels(A.nom, rotation=0); [l_.set_fontproperties(pol("regular", 7.5)) for l_ in a2.get_xticklabels()]
plt.setp(a1.get_xticklabels(), visible=False)
titre(fig, "Chaque hiver, le plus haut niveau à Redon", "En haut : le maximum de l'année hydrologique (septembre à août). En bas : la pluie de novembre à février sur le bassin, moyenne de "
      f"{OUT['postes']} postes")
source(fig, SRC); fig.savefig(FIG("annees"), facecolor="white"); plt.close(fig)

# 3. pluie de 30 jours et maximum
fig = plt.figure(figsize=(7.5, 6), dpi=160); ax = fig.add_axes([0.11, 0.1, 0.85, 0.7])
p30 = [float(PL[pd.Timestamp(d) - pd.Timedelta(days=30):pd.Timestamp(d)].sum()) for d in A.date]
ax.scatter(p30, A["max"], s=46, color=BLEU, edgecolor="white", lw=1.5, zorder=3)
for xx, yy, n_ in zip(p30, A["max"], A.nom):
    if yy >= SEUIL or xx > 190: ax.annotate(n_, (xx, yy), xytext=(6, -3), textcoords="offset points", fontproperties=pol("medium", 8), color=ENCRE)
axe(ax, "maximum de l'année à Redon, m NGF"); ax.grid(axis="x", color=GRILLE, lw=0.7)
ax.set_xlabel("pluie des 30 jours avant le pic, mm (moyenne du bassin)", fontproperties=pol("regular", 8.5), color=GRIS)
titre(fig, "Un mois de pluie fait la crue", f"Chaque point : un hiver, son plus haut niveau et la pluie du mois qui l'a précédé. Corrélation de rang ρ = {virg(lien['pluie_30']['rho'])}")
source(fig, "Hub'Eau, Météo-France"); fig.savefig(FIG("pluie"), facecolor="white"); plt.close(fig)

# 4. les rivières au moment de chaque crue
fig = plt.figure(figsize=(10, 5.6), dpi=160); ax = fig.add_axes([0.07, 0.12, 0.66, 0.68]); x = np.arange(len(E_)); bas = np.zeros(len(E_))
for k in ("vilaine", "oust", "don", "aff", "arz"):
    v = E_[f"q_{k}"].fillna(0).to_numpy(); ax.bar(x, v, bottom=bas, color=COUL[k], width=0.7, edgecolor="white", lw=1.2, label=NOMS[k]); bas += v
for i, (b, m_) in enumerate(zip(bas, E_["max"])): ax.text(i, b + 12, f"{virg(m_)} m", ha="center", fontproperties=pol("demi", 8.5), color=ENCRE)
ax.set_xticks(x); ax.set_xticklabels([d.strftime("%d/%m/%Y") for d in E_.d]); axe(ax, "débit de pointe, m³/s (max des 10 jours avant le pic)")
for l_ in ax.get_xticklabels(): l_.set_fontproperties(pol("regular", 8))
lg = ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, prop=pol("regular", 9)); [t.set_color(ENCRE) for t in lg.get_texts()]
fig.text(0.75, 0.42, "La Vilaine amont et l'Oust\napportent, à parts presque égales,\nles trois quarts de l'eau.\n\nEn janvier 2025, la Vilaine\nmonte à 488 m³/s à Guichen :\nnettement plus que pour\ntoutes les autres crues.",
         fontproperties=pol("regular", 8.5), color=ENCRE, va="top")
titre(fig, "D'où vient l'eau des crues de Redon", "Débit de pointe des cinq rivières qui se rejoignent à Redon, pour chaque crue au-dessus de 3,5 m ; au-dessus, le niveau à Redon")
source(fig, "Hub'Eau, débits moyens du jour (QmnJ)"); fig.savefig(FIG("rivieres"), facecolor="white"); plt.close(fig)

# 5. la forme des grandes crues : 30 jours avant, 40 jours après le pic
fig = plt.figure(figsize=(10, 5.4), dpi=160); ax = fig.add_axes([0.07, 0.11, 0.7, 0.68])
G = E_.sort_values("max", ascending=False).head(5); cg = [ROUGE, "#257de0", "#f47230", "#00b894", "#8a6bd1"]
for (_, e), c in zip(G.iterrows(), cg):
    s_ = R[e.d - pd.Timedelta(days=30): e.d + pd.Timedelta(days=40)]; ax.plot((s_.index - e.d).days, s_.values, color=c, lw=2, label=f"{MOIS[e.d.month - 1]} {e.d.year} : {virg(e['max'])} m")
ax.axhline(SEUIL, color=GRIS, lw=0.8, ls=(0, (3, 3))); ax.axvline(0, color="#cfcfcf", lw=0.8)
axe(ax, "niveau à Redon, m NGF"); ax.set_xlabel("jours avant et après le pic", fontproperties=pol("regular", 8.5), color=GRIS)
lg = ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, prop=pol("regular", 9)); [t.set_color(ENCRE) for t in lg.get_texts()]
titre(fig, "Les cinq plus grandes crues, calées sur leur pic", "Janvier 2025 gagne 2,7 m en quatre jours ; février 2014 reste deux semaines au-dessus de 3,5 m. Toutes redescendent en une dizaine de jours")
source(fig, SRC); fig.savefig(FIG("formes"), facecolor="white"); plt.close(fig)

# 6. les périodes de retour
fig = plt.figure(figsize=(8, 5.6), dpi=160); ax = fig.add_axes([0.1, 0.11, 0.86, 0.68])
srt = np.sort(A["max"].to_numpy())[::-1]; n_ = len(srt); Tm = (n_ + 1) / np.arange(1, n_ + 1)
ax.scatter(Tm, srt, s=36, color=BLEU, edgecolor="white", lw=1.2, zorder=3, label="maxima annuels 2005-2026")
T_ = np.logspace(np.log10(1.05), 2, 100); ax.plot(T_, stats.gumbel_r.ppf(1 - 1 / T_, loc, sc_), color=ENCRE, lw=2, label="loi de Gumbel ajustée sur 2005-2026")
Th = (2026 - 1936 + 1) / np.arange(1, 5); ax.scatter(Th, [5.46, 5.35, 5.34, 5.14], s=44, marker="D", color=ROUGE, edgecolor="white", lw=1.2, zorder=4,
                                                       label="1936, 1995, 2001, 2025 : rangs sur 91 ans")
for t_, v, n2 in zip(Th, [5.46, 5.35, 5.34, 5.14], ["1936", "1995", "2001", "2025"]): ax.annotate(n2, (t_, v), xytext=(7, -3) if n2 != "2025" else (7, -12), textcoords="offset points", fontproperties=pol("medium", 8), color=ROUGE)
ax.set_xscale("log"); ax.set_xticks([1, 2, 5, 10, 20, 50, 100]); ax.set_xticklabels(["1", "2", "5", "10", "20", "50", "100"])
axe(ax, "niveau à Redon, m NGF"); ax.grid(axis="x", color=GRILLE, lw=0.7); ax.set_xlabel("période de retour, années", fontproperties=pol("regular", 8.5), color=GRIS)
lg = ax.legend(loc="lower right", frameon=False, prop=pol("regular", 8.5)); [t.set_color(ENCRE) for t in lg.get_texts()]
titre(fig, "Une crue comme 2025 : tous les 20 à 60 ans", "Vingt ans de mesures seules la disent rare (une fois en 60 ans) ; avec les repères de 1936, 1995 et 2001, plutôt une fois en 20 à 30 ans")
source(fig, "Hub'Eau ; repères de crue : reperesdecrues.developpement-durable.gouv.fr ; tracé de Weibull, rang / (n + 1)"); fig.savefig(FIG("retour"), facecolor="white"); plt.close(fig)
log("figures : out/france/redon_crues_*.png")
# des copies légères pour la documentation (docs/CRUES_REDON.md)
from PIL import Image
for n in ("chronique", "annees", "pluie", "rivieres", "formes", "retour"):
    im = Image.open(FIG(n)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(f"docs/img/redon_crues_{n}.jpg", quality=86)
log("docs/img/redon_crues_*.jpg")
