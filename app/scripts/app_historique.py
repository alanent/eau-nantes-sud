"""Historique quotidien pour l'application : app/site/historique.json (et la même chose, par année, pour Firestore).

    python app/scripts/app_historique.py

Entrée : data/historique/*.csv (download_historique.py). Une valeur par jour depuis le 1er janvier 1975 :
  q   débit de la Loire à Montjean (m³/s), mesuré
  h   niveau maximal de la Loire à Nantes, pont Anne de Bretagne (m NGF = hauteur à l'échelle − 3,21), mesuré depuis 1999
  s   débit de la Sèvre Nantaise à l'entrée de Vertou (m³/s) = Clisson + Maine à Remouillé ; avant 1994, Clisson est
      estimé d'après la Maine (droite ajustée sur 1994-2026)
  v   niveau maximal de la Sèvre à Vertou (m NGF = hauteur à l'échelle + 3,33), mesuré depuis 2005
  e   débit de l'Erdre à Nort-sur-Erdre (m³/s), mesuré
  r   pluie du jour à Nantes-Bouguenais (mm), mesurée
« hq » : polynôme qui estime le niveau maximal de la Loire à Nantes sur 5 jours d'après le débit maximal à Montjean
(ajusté sur 1999-2026) ; il sert pour les dates antérieures à 1999. « top » : épisodes marquants repérés dans les séries.
"""
import json, os
import numpy as np, pandas as pd
r = lambda n: pd.read_csv(f"data/historique/{n}.csv", index_col=0, parse_dates=True)["valeur"]
D0 = "1975-01-01"; fin = r("loire_montjean_q").index.max()
ix = pd.date_range(D0, fin, freq="D")
q = r("loire_montjean_q").reindex(ix); h = (r("loire_nantes_h") - 3.21).reindex(ix); v = (r("sevre_vertou_h") + 3.33).reindex(ix)
c = r("sevre_clisson_q").reindex(ix); m = r("maine_remouille_q").reindex(ix); e = r("erdre_nort_q").reindex(ix); p = r("pluie_nantes").reindex(ix)
ok = c.notna() & m.notna(); a, b = np.polyfit(m[ok], c[ok], 1); T94 = c.first_valid_index()
s = (c.where(c.notna(), a * m + b) + m).clip(lower=0)
# niveau maximal à Nantes sur 5 jours en fonction du débit maximal à Montjean sur les mêmes jours
h5 = h.rolling(5, center=True, min_periods=4).max(); q5 = q.rolling(5, center=True, min_periods=4).max(); ok = h5.notna() & q5.notna()
g = pd.DataFrame({"q": q5[ok] / 1000, "h": h5[ok]}); g = g.groupby((g.q // 0.5).clip(upper=9)).median()      # médiane par tranche de 500 m³/s :
hq = np.polyfit(g.q, g.h, 2); res = h5[ok] - np.polyval(hq, q5[ok] / 1000)                                       # les grandes crues, rares, pèsent autant que les basses eaux
print("Clisson ≈ %.2f × Maine + %.1f" % (a, b), "· niveau Nantes(5 j) =", np.round(hq, 4), "écart-type %.2f m" % res.std(), "· n", int(ok.sum()))

def pics(x, n, ecart, fmt):                 # les n plus forts maxima, séparés d'au moins « ecart » jours
    out = []; y = x.copy()
    while len(out) < n and y.notna().any():
        t = y.idxmax(); out.append((t, float(x[t]))); y[(y.index >= t - pd.Timedelta(days=ecart)) & (y.index <= t + pd.Timedelta(days=ecart))] = np.nan
    return [{"d": t.strftime("%Y-%m-%d"), "t": fmt % val} for t, val in out]
top = {"Crues de la Loire (débit à Montjean)": pics(q, 8, 45, "%.0f m³/s"),
       "Loire la plus haute à Nantes (depuis 1999)": pics(h, 6, 30, "%.2f m NGF"),
       "Crues de la Sèvre Nantaise": pics(s, 8, 30, "%.0f m³/s"),
       "Jours les plus pluvieux à Nantes": pics(p, 8, 5, "%.0f mm"),
       "5 jours les plus pluvieux": pics(p.rolling(5, center=True, min_periods=5).sum(), 6, 10, "%.0f mm")}
# événements marquants proposés en cartes dans l'application : les plus forts de chaque famille, sans doublon à moins de 15 jours
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
def jour(d): t = pd.Timestamp(d); return f"{t.day} {MOIS[t.month - 1]} {t.year}"
ev = [{"d": "2010-02-28", "k": "Tempête", "t": "Tempête Xynthia", "s": f"{jour('2010-02-28')} · Loire à {h['2010-02-28']:.2f} m à Nantes".replace(".", ",", 1) if False else f"{jour('2010-02-28')} · Loire à " + ("%.2f" % h["2010-02-28"]).replace(".", ",") + " m à Nantes"}]
def ajoute(l, k, titre, n):
    for x in l:
        if n <= 0: break
        if any(abs((pd.Timestamp(x["d"]) - pd.Timestamp(e["d"])).days) < 15 for e in ev): continue
        ev.append({"d": x["d"], "k": k, "t": titre, "s": jour(x["d"]) + " · " + x["t"].replace(".", ",")}); n -= 1
ajoute(top["Loire la plus haute à Nantes (depuis 1999)"], "Loire", "Loire au plus haut à Nantes", 1)
ajoute(top["Crues de la Loire (débit à Montjean)"], "Loire", "Crue de la Loire", 4)
ajoute(top["Crues de la Sèvre Nantaise"], "Sèvre", "Crue de la Sèvre", 3)
ajoute(top["Jours les plus pluvieux à Nantes"], "Pluie", "Pluie record en un jour", 3)
ajoute(top["5 jours les plus pluvieux"], "Pluie", "5 jours très pluvieux", 1)
ev.sort(key=lambda e: e["d"], reverse=True)
def arr(x, nd): return [None if np.isnan(val) else (round(float(val), nd) if nd else int(round(float(val)))) for val in x.values]
H = {"d0": D0, "n": len(ix), "q": arr(q, 0), "h": arr(h, 2), "s": arr(s, 1 if False else 0), "v": arr(v, 2), "e": arr(e, 1), "r": arr(p, 1),
     "hq": [round(float(k), 4) for k in hq], "h0": h.first_valid_index().strftime("%Y-%m-%d"), "s0": T94.strftime("%Y-%m-%d"),
     "v0": v.first_valid_index().strftime("%Y-%m-%d"), "top": top, "ev": ev}
json.dump(H, open("app/site/historique.json", "w"), ensure_ascii=False, separators=(",", ":"))
# même contenu découpé par année pour Firestore (un document par année : mesures/<année>)
os.makedirs("data/historique/firestore", exist_ok=True)
for y in sorted(set(ix.year)):
    k = ix.year == y
    json.dump({"annee": int(y), "d0": ix[k][0].strftime("%Y-%m-%d"), **{n: [H[n][i] for i in np.nonzero(k)[0]] for n in "qhsver"}},
              open(f"data/historique/firestore/{y}.json", "w"), separators=(",", ":"))
json.dump({k2: H[k2] for k2 in ("d0", "n", "hq", "h0", "s0", "v0", "top", "ev")}, open("data/historique/firestore/_meta.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("app/site/historique.json", os.path.getsize("app/site/historique.json") // 1024, "Ko ·", len(ix), "jours")
for k2, l in top.items(): print(k2, [(x["d"], x["t"]) for x in l])
