"""Accorde la clarté et la couleur du sol des carrés voisins : chacun a été étalonné sur son propre sol dur, et un chantier de sable clair y trompe l'étalon.
    .venv/bin/python -I cartes/jumeau/raccord.py      → data/jumeau/ile/ile/teintes.json, un gain par carré et par couleur, lu par assembler.py
    .venv/bin/python -I cartes/jumeau/raccord.py r20 r21…      seulement ces carrés : les autres gardent leur gain, il n'y a pas à les réassembler
Deux carrés voisins montrent le même sol de part et d'autre de leur bord : on cherche les gains qui font coïncider ces bords, en s'écartant le moins possible de 1."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D


def bord(n, cote, e=6):                                            # la moyenne des 75 cm du bord, tous les 50 cm : ouest, est, sud ou nord
    o = []
    for k in (0, 1):
        i, j = {"o": (0, k), "e": (1, k), "s": (k, 0), "n": (k, 1)}[cote]; a = np.asarray(Image.open(f"{D}{n}/sol_{i}_{j}.jpg").convert("RGB")).astype(float); m = np.asarray(Image.open(f"{D}{n}/sol_matiere_{i}_{j}.png")).astype(float)
        a, m = {"o": (a[::-1, :e], m[::-1, :1]), "e": (a[::-1, -e:], m[::-1, -1:]), "s": (a[-e:].swapaxes(0, 1), m[-1:].T), "n": (a[:e].swapaxes(0, 1), m[:1].T)}[cote]; o.append((a.mean(1).reshape(512, 4, 3).mean(1), m[:, 0]))
    return np.concatenate([p for p, _ in o]), np.concatenate([q for _, q in o])


if __name__ == "__main__":
    N = [n for n in CADRES if os.path.exists(f"{D}{n}/sol_1_1.jpg")]; num = {n: i for i, n in enumerate(N)}; A, B, C = [], [], []
    for a in N:
        for b in N:
            p, q = CADRES[a], CADRES[b]; c = "eo" if p[2] == q[0] and p[1] == q[1] else "ns" if p[3] == q[1] and p[0] == q[0] else None
            if not c: continue
            (u, mu), (v, mv) = bord(a, c[0]), bord(b, c[1]); k = (mu != 0) & (mv != 0) & (u.min(1) > 40) & (v.min(1) > 40) & (np.abs(np.log(u.mean(1) / v.mean(1))) < .6)
            if k.sum() < 60: continue
            d = np.median(np.log(u[k] / v[k]), 0); w = np.sqrt(k.sum() / 1000); l = np.zeros(len(N)); l[num[a]], l[num[b]] = -w, w; A.append(l); B.append(d * w); C.append((a, b, d))
    T = D + "ile/teintes.json"; vieux = json.load(open(T)) if sys.argv[1:] else {}; fixe = [n in vieux and n not in sys.argv[1:] for n in N]; P = np.where(fixe, 100., .2); V = np.array([np.log(vieux[n]) if f else np.zeros(3) for n, f in zip(N, fixe)])      # les carrés déjà livrés gardent leur gain : les nouveaux s'accordent à eux
    G = np.exp(np.linalg.lstsq(np.concatenate([A, np.diag(P)]), np.concatenate([B, P[:, None] * V]), rcond=None)[0]).clip(.8, 1.25); G = np.array([vieux[n] if f else g for n, f, g in zip(N, fixe, G)]); reste = lambda g: np.array([np.abs(d + np.log(g[num[a]] / g[num[b]])).max() for a, b, d in C]); u, v = reste(np.ones_like(G)), reste(G)
    json.dump({n: G[i].round(4).tolist() for n, i in num.items()}, open(D + "ile/teintes.json", "w")); print("écart au bord, avant : moyen %.1f %%, pire %.1f %% ; après : %.1f %%, %.1f %%" % (100 * u.mean(), 100 * u.max(), 100 * v.mean(), 100 * v.max())); print({n: G[i].round(2).tolist() for n, i in num.items()})
