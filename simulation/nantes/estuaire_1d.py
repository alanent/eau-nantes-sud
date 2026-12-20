"""Modèle 1D de l'estuaire de la Loire, de Saint-Nazaire à Ancenis : comment une mer plus haute se
transmet jusqu'à Nantes, selon le débit de la Loire.

    python simulation/nantes/estuaire_1d.py calage      # compare la marée simulée à Nantes et Mauves aux mesures Hub'Eau
    python simulation/nantes/estuaire_1d.py table       # niveaux à Nantes pour mer actuelle / +1 m et plusieurs débits
                                              #   -> data/estuaire/transfert_mer.json (lu par inondation.py)

Équations : Saint-Venant 1D sans le terme d'advection (« inertiel local », comme le modèle 2D),
section rectangulaire de largeur B(x) et de fond zf(x), frottement de Manning, plus une largeur de
stockage qui s'ouvre au-dessus des berges (vasières, prairies et marais de l'estuaire).
  - aval (Saint-Nazaire) : marée reconstituée à partir des principales ondes (M2, S2, N2, K2, K1, O1, M4),
    amplitudes approchées du marégraphe de Saint-Nazaire, + hausse du niveau marin + surcote éventuelle ;
  - amont (Ancenis) : débit de la Loire.
La géométrie (largeurs, fonds) est schématique, d'après les cartes du chenal de navigation ; elle est
calée en ajustant la rugosité et l'approfondissement du chenal pour retrouver le marnage et le niveau
moyen observés à Nantes et à Mauves sur le dernier mois (stations Hub'Eau M800001010 et M622001010).
Ce n'est pas un modèle opérationnel : il sert à estimer l'ordre de grandeur du report de +1 m de mer.
"""
import sys, json, csv, numpy as np
from numba import njit

G = 9.81
THETA = 0.7
DX = 500.0
KM = np.array([0, 10, 20, 30, 40, 50, 56, 62, 68, 80, 95.0])               # km depuis Saint-Nazaire
LARG = np.array([3000, 2500, 1500, 900, 500, 350, 300, 330, 380, 420, 450.0])  # largeur du lit (m)
FOND = np.array([-12, -10, -8, -7, -6, -5.5, -5, -3, -1.5, 0, 1.5])        # fond moyen (m NGF)
BERGE = np.array([3.0, 3.0, 3.2, 3.5, 4.0, 4.5, 5.0, 5.0, 5.5, 6.0, 7.0])  # au-dessus : débordement / stockage
STOCK = np.array([4000, 4000, 3500, 3000, 2000, 1200, 600, 800, 1200, 1500, 1500.0])  # largeur de stockage (m)
X_NANTES, X_MAUVES = 56.0, 68.0
x = np.arange(0, 95e3 + 1, DX); N = len(x)
iN, iM = int(round(X_NANTES * 1e3 / DX)), int(round(X_MAUVES * 1e3 / DX))

# ondes de marée à Saint-Nazaire : amplitude (m), période (h), phase arbitraire (rad)
ONDES = [(1.80, 12.4206, 0.0), (0.62, 12.0, 0.9), (0.36, 12.6583, 2.1), (0.17, 11.9672, 0.9),
         (0.07, 23.9345, 1.0), (0.07, 25.8193, 2.5), (0.06, 6.2103, 1.3)]
NMM = 0.35                                                                    # niveau moyen de la mer (m NGF)

def maree_sn(t_h, mer=0.0):
    return NMM + mer + sum(a * np.cos(2 * np.pi * t_h / p + f) for a, p, f in ONDES)

def geom(n_ch, approf):
    # « approf » relève (>0) le fond en amont de Nantes : seuils rocheux et bancs qui amortissent la marée vers Mauves
    B = np.interp(x / 1e3, KM, LARG); zf = np.interp(x / 1e3, KM, FOND) + approf * np.interp(x / 1e3, [0, 56, 64, 95], [0, 0, 1, 1])
    zb = np.interp(x / 1e3, KM, BERGE); Bs = np.interp(x / 1e3, KM, STOCK)
    return B, zf, zb, Bs

@njit(cache=True)
def run(B, zf, zb, Bs, n, t_end_h, dt_save, eta0, q_amont, q_t, mer, sur_t, sur_v, ondes, nmm):
    N = len(B); eta = eta0.copy(); Q = np.zeros(N + 1)
    nsave = int(t_end_h / dt_save) + 1
    out = np.zeros((nsave, N)); k = 0; t = 0.0
    while k < nsave:
        th = t / 3600.0
        hm = 0.1
        for i in range(N): hm = max(hm, eta[i] - zf[i])
        dt = min(0.5 * DX / np.sqrt(G * hm), 60.0)
        tide = nmm + mer
        for j in range(ondes.shape[0]): tide += ondes[j, 0] * np.cos(2 * np.pi * th / ondes[j, 1] + ondes[j, 2])
        tide += np.interp(th, sur_t, sur_v)
        eta[0] = tide
        Qo = Q.copy()
        for i in range(N - 1):                       # faces internes
            zf_f = max(zf[i], zf[i + 1]); hf = max(eta[i], eta[i + 1]) - zf_f
            if hf > 0.05:
                Bf = 0.5 * (B[i] + B[i + 1]); A = Bf * hf
                # pondération θ de de Almeida et al. (2012) : amortit les oscillations du schéma en eau profonde
                q = THETA * Qo[i + 1] + 0.5 * (1 - THETA) * (Qo[i] + Qo[min(i + 2, N)])
                q = (q - G * A * dt * (eta[i + 1] - eta[i]) / DX) / (1 + G * dt * n * n * abs(q) / (A * hf ** (4.0 / 3.0)))
                Q[i + 1] = q
            else:
                Q[i + 1] = 0.0
        Q[N] = -np.interp(th, q_t, q_amont)             # débit entrant par l'amont (vers l'aval = négatif)
        for i in range(1, N):
            w = B[i] + (Bs[i] if eta[i] > zb[i] else 0.0)
            eta[i] += dt * (Q[i] - Q[i + 1]) / (w * DX)
        t += dt
        if t >= k * dt_save * 3600.0:
            out[k] = eta; k += 1
    return out

def simule(n, approf, q, jours=33, mer=0.0, sur=None, dt_save=1 / 6, q_t=None):
    B, zf, zb, Bs = geom(n, approf)
    eta0 = np.maximum(np.linspace(NMM, 3.0, N), zf + 0.5)
    qq = np.atleast_1d(np.asarray(q, float)); qt = np.asarray(q_t if q_t is not None else np.zeros(len(qq)), float)
    st, sv = (np.array([0.0, 1e6]), np.array([0.0, 0.0])) if sur is None else sur
    return run(B, zf, zb, Bs, n, jours * 24.0, dt_save, eta0, qq, qt, mer, st, sv, np.array(ONDES), NMM)

def stats(eta, dt_save=1 / 6, skip_j=3):
    e = eta[int(skip_j * 24 / dt_save):]
    per = int(24.84 / dt_save)                                       # un jour lunaire
    hw = np.array([e[i:i + per].max() for i in range(0, len(e) - per, per)])
    lw = np.array([e[i:i + per].min() for i in range(0, len(e) - per, per)])
    return dict(moy=float(e.mean()), pm_max=float(hw.max()), bm_min=float(lw.min()),
                marnage_max=float((hw - lw).max()), marnage_min=float((hw - lw).min()))

def observe(code, zero):
    r = list(csv.reader(open(f"data/estuaire/{code}_H.csv")))[1:]
    t = np.array([np.datetime64(a[0][:19]) for a in r]); h = np.array([float(a[1]) for a in r]) / 1000 + zero
    d = ((t - t[0]) / np.timedelta64(1, "h")).astype(float)
    per = 24.84; hw, lw = [], []
    for a in np.arange(0, d.max() - per, per):
        m = (d >= a) & (d < a + per); hw.append(h[m].max()); lw.append(h[m].min())
    hw, lw = np.array(hw), np.array(lw)
    return dict(moy=float(h.mean()), pm_max=float(hw.max()), bm_min=float(lw.min()),
                marnage_max=float((hw - lw).max()), marnage_min=float((hw - lw).min()))

def q_obs():
    r = list(csv.reader(open("data/estuaire/montjean_Q.csv")))[1:]
    return float(np.median([float(a[1]) for a in r]) / 1000)

PARAM = "data/estuaire/calage.json"

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "calage"
    if mode == "calage":
        oN, oM = observe("M800001010", -3.21), observe("M622001010", -3.166); Q0 = q_obs()
        print(f"débit Montjean (médiane du mois) : {Q0:.0f} m3/s")
        print("observé Nantes", {k: round(v, 2) for k, v in oN.items()}); print("observé Mauves", {k: round(v, 2) for k, v in oM.items()})
        best = None
        for n in (0.020, 0.023, 0.026, 0.030):
            for ap in (0.0, 1.0, 2.0, 2.5, 3.0):
                e = simule(n, ap, Q0); sN, sM = stats(e[:, iN]), stats(e[:, iM])
                err = sum((sN[k] - oN[k]) ** 2 + (sM[k] - oM[k]) ** 2 for k in ("moy", "marnage_max", "marnage_min"))
                print(f"n={n:.3f} approf={ap:.1f}  Nantes moy {sN['moy']:5.2f} marnage {sN['marnage_min']:4.2f}-{sN['marnage_max']:4.2f}"
                      f"  |  Mauves moy {sM['moy']:5.2f} marnage {sM['marnage_min']:4.2f}-{sM['marnage_max']:4.2f}  err {err:5.2f}")
                if best is None or err < best[0]: best = (err, n, ap, sN, sM)
        err, n, ap, sN, sM = best
        json.dump(dict(n=n, approf=ap, q_calage=Q0, err=err, nantes_sim=sN, nantes_obs=oN, mauves_sim=sM, mauves_obs=oM),
                  open(PARAM, "w"), indent=1)
        print("retenu : n =", n, " relèvement du fond amont =", ap, " erreur =", round(err, 3))
    elif mode == "table":
        P = json.load(open(PARAM)); rows = []
        for q in (300, 1000, 2000, 3000, 4500, 6000, 8000, 10000):
            r = {"Q": q}
            for mer in (0.0, 1.0):
                s = stats(simule(P["n"], P["approf"], q, mer=mer)[:, iN]); r[f"mer{mer:+.0f}"] = s
            r["d_moy"] = r["mer+1"]["moy"] - r["mer+0"]["moy"]
            r["d_pm"] = r["mer+1"]["pm_max"] - r["mer+0"]["pm_max"]
            r["d_bm"] = r["mer+1"]["bm_min"] - r["mer+0"]["bm_min"]
            r["k_marnage"] = r["mer+1"]["marnage_max"] / max(r["mer+0"]["marnage_max"], 1e-3)
            rows.append(r)
            print(f"Q={q:6d} m3/s  Nantes moy {r['mer+0']['moy']:5.2f} -> {r['mer+1']['moy']:5.2f} (+{r['d_moy']:.2f})"
                  f"  PM vives-eaux {r['mer+0']['pm_max']:5.2f} -> {r['mer+1']['pm_max']:5.2f} (+{r['d_pm']:.2f})"
                  f"  BM {r['mer+0']['bm_min']:5.2f} -> {r['mer+1']['bm_min']:5.2f} (+{r['d_bm']:.2f})"
                  f"  marnage max x{r['k_marnage']:.2f}")
        json.dump(dict(calage=P, table=rows), open("data/estuaire/transfert_mer.json", "w"), indent=1)
    elif mode == "figure":                                   # -> out/estuaire_mer_plus_1m.png
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        P = json.load(open(PARAM)); T = json.load(open("data/estuaire/transfert_mer.json"))["table"]
        B, zf, zb, Bs = geom(P["n"], P["approf"])
        fig = plt.figure(figsize=(16, 9), facecolor="#0d1418"); tc = "#dfe8ec"
        ax = fig.add_axes([0.06, 0.40, 0.90, 0.48], facecolor="#0d1418")
        ax.fill_between(x / 1e3, -16, zf, color="#5b4a36")
        for q, col in ((500, "#2fe3c4"), (6000, "#ffb35a")):
            for mer, ls in ((0.0, "-"), (1.0, "--")):
                e = simule(P["n"], P["approf"], q, mer=mer)[int(3 * 24 * 6):]
                ax.fill_between(x / 1e3, e.min(0), e.max(0), color=col, alpha=0.10 if mer == 0 else 0.0)
                ax.plot(x / 1e3, e.max(0), color=col, ls=ls, lw=1.8, label=f"Loire {q} m³/s, mer {'+1 m' if mer else 'actuelle'} : plus haute / plus basse eau")
                ax.plot(x / 1e3, e.min(0), color=col, ls=ls, lw=1.0)
        for xk, nm in ((0, "Saint-Nazaire"), (X_NANTES, "Nantes"), (X_MAUVES, "Mauves"), (95, "Ancenis")):
            ax.axvline(xk, color="w", alpha=0.25, lw=0.8); ax.text(xk + 0.5, 9.3, nm, color=tc, fontsize=11)
        ax.set_xlim(0, 95); ax.set_ylim(-14, 10); ax.set_ylabel("m NGF", color=tc); ax.set_xlabel("km depuis Saint-Nazaire", color=tc)
        ax.tick_params(colors=tc); [s_.set_color("#33444c") for s_ in ax.spines.values()]
        ax.legend(loc="lower right", fontsize=9.5, facecolor="#0d1418", labelcolor=tc, edgecolor="#33444c")
        ax.set_title("Enveloppe de la marée le long de l'estuaire (modèle 1D calé) : mer actuelle vs +1 m", color="w", fontsize=15, loc="left")
        a2 = fig.add_axes([0.06, 0.07, 0.42, 0.24], facecolor="#0d1418")
        Q = [r["Q"] for r in T]
        for k, lab, col in (("d_pm", "pleine mer de vives-eaux", "#ffb35a"), ("d_moy", "niveau moyen", "#2fe3c4"), ("d_bm", "basse mer", "#7aa7ff")):
            a2.plot(Q, [r[k] for r in T], "o-", color=col, label=lab)
        a2.axhline(1, color="w", alpha=0.3, ls=":"); a2.set_ylim(0, 1.1); a2.set_xscale("log")
        a2.set_xlabel("débit de la Loire (m³/s)", color=tc); a2.set_ylabel("hausse à Nantes (m)", color=tc)
        a2.tick_params(colors=tc); [s_.set_color("#33444c") for s_ in a2.spines.values()]
        a2.legend(fontsize=9.5, facecolor="#0d1418", labelcolor=tc, edgecolor="#33444c")
        a2.set_title("Ce qui arrive à Nantes de +1 m à Saint-Nazaire", color="w", fontsize=13, loc="left")
        c = P
        fig.text(0.53, 0.30, "Lecture", color="w", fontsize=14, weight="bold")
        fig.text(0.53, 0.285,
                 f"Calage (Loire ≈ {c['q_calage']:.0f} m³/s, mesures Hub'Eau du dernier mois) :\n"
                 f"  Nantes : marnage de vives-eaux {c['nantes_sim']['marnage_max']:.2f} m simulé / {c['nantes_obs']['marnage_max']:.2f} m mesuré\n"
                 f"  Mauves : marnage de vives-eaux {c['mauves_sim']['marnage_max']:.2f} m simulé / {c['mauves_obs']['marnage_max']:.2f} m mesuré\n"
                 f"  Manning n = {c['n']}, fond relevé de {c['approf']:.0f} m en amont de Nantes (seuils).\n\n"
                 "Loire basse : la hausse de la mer remonte presque entière jusqu'à Nantes (~+0,9 m),\n"
                 "et le marnage grandit un peu (chenal plus profond = moins de frottement).\n"
                 "Loire en crue : c'est le fleuve qui fixe le niveau ; la mer ne pèse plus qu'à pleine mer\n"
                 "(+0,5 à +0,8 m) et presque plus à basse mer (+0,1 à +0,2 m).\n\n"
                 "Géométrie schématique, ondes de marée approchées : ordre de grandeur, pas une prévision.",
                 color="#c9d6dc", fontsize=11, va="top", linespacing=1.45)
        fig.suptitle("Estuaire de la Loire : comment +1 m de mer se transmet jusqu'à Nantes", color="w", fontsize=20, x=0.06, ha="left", y=0.965)
        fig.savefig("out/estuaire_mer_plus_1m.png", dpi=110, facecolor=fig.get_facecolor()); print("ok")
