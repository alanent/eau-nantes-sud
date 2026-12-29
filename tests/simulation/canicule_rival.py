"""Un rival plus dur que celui du critère C3 : régression sur les parts de sol ET les couleurs vues par satellite (clarté, plantes, eau des feuilles), même flou de capteur que le calcul.
Écrit et enregistré avant d'ouvrir les dates mises de côté. Il ne change pas les critères : son résultat est donné à côté.

  .venv/bin/python -I tests/simulation/canicule_rival.py cartes            apprend sur les dates vues, hors blocs mis de côté ; écrit rival_couleurs_<date>.npy
  .venv/bin/python -I tests/simulation/canicule_rival.py scelle --ouvrir   note ces cartes et celles du calcul sur les dates ET blocs mis de côté, juste après canicule_juge.py
"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "app/scripts"), str(R / "tests/simulation")]
import chaleur_ville as v; J = v.juge

if __name__ == "__main__":
    S = J.sols(); s = v.valeurs()[8]
    if sys.argv[1:] == ["cartes"]:
        ok = (S[3] < .05) & ~J.blocs(); m = {d: J.landsat(d) for d in J.VUES}; Sf = [v.flou(x, s) for x in S.astype("f8")]
        def cols(d): a, n, w, t, c = v.reflectances(d); return np.stack(Sf + [v.flou(np.nan_to_num(J.moyenne(q, t, c)), s) for q in (a, n, w)])
        A, Y = [], []
        for d in J.VUES: k = ok & np.isfinite(m[d]); q = cols(d)[:, k].T; A.append(q - q.mean(0)); Y.append(m[d][k] - m[d][k].mean())
        w = np.linalg.lstsq(np.vstack(A), np.hstack(Y), rcond=None)[0]
        for d in J.SCELLEES: p = np.tensordot(w, cols(d), 1); np.save(v.C / f"rival_couleurs_{d}.npy", (p - np.median(p)).astype("f4")); print("rival", d)   # corrigé après l'ouverture : la constante, libre et énorme, mangeait les décimales ; coefficients inchangés, biais sans objet
    elif sys.argv[1:] == ["scelle", "--ouvrir"]:
        ici = (S[3] < .05) & J.blocs(); print(json.dumps({d: {n: J.note(np.load(v.C / f"{f}_{d}.npy"), J.landsat(d), ici) for n, f in (("calcul", "jour"), ("rival_couleurs", "rival_couleurs"))} for d in J.SCELLEES}, ensure_ascii=False, indent=1))
    else: sys.exit(__doc__)
