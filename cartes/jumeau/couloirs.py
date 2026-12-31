"""Les fausses buttes sous les ponts : .venv/bin/python -I cartes/jumeau/couloirs.py          écrit cartes/jumeau/couloirs.json, que lit sous_ponts.py
Sous un tablier, le modèle de terrain de l'IGN est interpolé d'un bord à l'autre : il monte parfois jusqu'à la chaussée du dessus, et perce les rails. Ce qui passe dessous grimpe dessus, ou disparaît dedans.
Pour chaque rue, piste ou chemin qui passe sous un pont dessiné (route, passerelle ou rail) : son niveau est supposé aller droit d'un bord à l'autre du pont, entre les premiers endroits où le sol est sain. Si le sol affiché dépasse ce niveau de plus de BUTTE, un couloir est creusé : la largeur de la rue et de ses trottoirs. Ailleurs sous le pont, le terrain ne bouge pas : on ne sait pas où s'arrêtent les culées.
Un couloir est refusé s'il ne laisse pas la hauteur de passer, si les deux bords ne sont pas au même niveau (12 % de pente au plus) ou si l'un est dans l'eau.
Lit le sol affiché : lancé sur un sol déjà creusé, il ne trouverait plus rien. Il ajoute donc ce qu'il trouve aux couloirs déjà connus."""
import collections, json, math, os, sys
import numpy as np, shapely
from shapely.strtree import STRtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FIC = "cartes/jumeau/couloirs.json"; BUTTE, HAUTEUR, BORD = .3, 2.2, 1.      # hauteur d'une butte à creuser ; hauteur libre au moins ; de part et d'autre de la chaussée

# Le tablier dessiné y est plus étroit que l'ouvrage réel : la rue du dessus continue au-delà, et creuser l'ouvrirait. À reprendre quand ces ponts seront redessinés.
REFUS = {"Pont du boulevard Saint-Aignan", "Pont de l'allée des Généraux-Patton-et-Wood"}


def cherche():
    import controle_ponts as K, importlib.util
    s = importlib.util.spec_from_file_location("jumeau_circulation", "app/scripts/jumeau_circulation.py"); M = importlib.util.module_from_spec(s); s.loader.exec_module(M); sol, po = K.Sol(), K.Ponts(); GR = []
    for i, g in enumerate(po.forme): GR.append(g.buffer(1.5))
    F = shapely.union_all(GR); parts = [g for g in shapely.get_parts(F)]; AF = STRtree(parts)                      # ponts qui se touchent : une seule emprise
    R = [(r["p"], r["w"], r["v"] > 0, r["cl"], r["pos"]) for r in M.rues(boite=M.METRO) if r["pos"] >= 0 and r["cl"] < 6]; q = [shapely.LineString(p[:, :2] - M.O) for p, *_ in R]; I = np.unique(AF.query(np.array(q), predicate="intersects")[0]); L = [(R[i][0][:, :2] - M.O, R[i][1], "rue" if R[i][2] else "chemin", R[i][4]) for i in I]
    h, C, P, n, k = K.lit("marche.bin"); q = np.array([shapely.LineString(P[a:a + m]) if m > 1 else shapely.Point(P[a]) for a, m in zip(k, n)]); I = np.unique(AF.query(q, predicate="intersects")[0]); L += [(P[k[i]:k[i] + n[i]], 1.6, "à pied", 0) for i in I if n[i] > 1 and C["monde"][i] and C["genre"][i] != 2 and not (C["z"][k[i]:k[i] + n[i]] > 0).mean() > .5]
    out, reste, qui_ = [], [], {}
    for no, (p, w, quoi, pos) in enumerate(L):
        if pos > 0: continue                                         # la carte dit qu'elle passe dessus
        s0 = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; s = np.r_[np.arange(0, s0[-1], 1.), s0[-1]]; X = np.stack([np.interp(s, s0, p[:, i]) for i in (0, 1)], 1); g = sol(X); t = np.gradient(X, axis=0) if len(X) > 1 else np.zeros((1, 2)); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; N_ = np.c_[t[:, 1], -t[:, 0]] * w * .3; gb = np.maximum(g, np.maximum(sol(X + N_), sol(X - N_))) if quoi == "rue" else g; i, d, e, z = po.pres(X, 1.5); haut = np.full(len(s), np.inf); qui = np.full(len(s), -1)      # gb : le sol le plus haut sous les deux files, pas seulement dans l'axe
        for a, b, c in zip(i, d, z):
            if c < haut[a]: haut[a] = c; qui[a] = b
        dans = np.isfinite(haut); a = 0; m = len(s)
        while a < m:
            if not dans[a]: a += 1; continue
            b = a
            while b + 1 < m and (dans[b + 1] or dans[b + 1:b + 7].any()): b += 1
            def sain(j, c):                                          # premier point sain dehors, dans le sens c
                for t in range(2, 13):
                    u = j + c * t
                    if not 0 <= u < m: return None
                    v = np.arange(u, np.clip(u + 4 * c, -1, m), c); v = v[(v >= 0) & (v < m)]
                    if not dans[v].any() and (len(v) < 2 or np.abs(np.diff(g[v])).max() < .16): return u
                return None
            u, v = sain(a, -1), sain(b, 1); o = qui[a + int(np.argmin(haut[a:b + 1]))]; mil = X[(a + b) // 2]; qui_[no, a] = o; rec = {"no": no, "pont": po.nom[o], "quoi": quoi, "w": float(w), "x": X, "s": s, "g": g, "gb": gb, "a": a, "b": b, "u": u, "v": v, "haut": haut, "mil": mil}; (out if u is not None and v is not None else reste).append(rec); a = b + 1
    demi = []                                                        # une rue coupée en deux sous le pont : les deux moitiés se recollent (au nord du pont Clemenceau)
    for r in reste:
        if r["quoi"] == "rue" and (r["u"] is None) != (r["v"] is None):
            c = r["v"] is None; m_ = np.arange(r["u"], r["b"] + 1) if c else np.arange(r["v"], r["a"] - 1, -1)
            if m_[-1] in (0, len(r["s"]) - 1): demi.append((r, m_))      # du bord sain vers le milieu
    for n_, (r, a) in enumerate(demi):
        for t, b in demi[n_ + 1:]:
            if "colle" in r or "colle" in t or math.dist(r["x"][a[-1]], t["x"][b[-1]]) > 1: continue
            r["colle"] = t["colle"] = True; c = b[::-1][1:]; X = np.r_[r["x"][a], t["x"][c]]; rec = {k: np.r_[r[k][a], t[k][c]] for k in ("g", "gb", "haut")}; s = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]
            out.append({**r, **rec, "w": max(r["w"], t["w"]), "x": X, "s": s, "u": 0, "v": len(X) - 1, "a": 0, "b": len(X) - 1, "mil": X[len(a) - 1]})
    reste = [r for r in reste if "colle" not in r]
    G = []
    def juge(r, y, m_):                                              # y : niveau supposé sur les points m_
        g, haut = r["g"][m_], r["haut"][m_]; f = np.isfinite(haut)
        if max((g - y).max(), (r["gb"][m_] - y)[f].max() - .3 if f.any() else 0) < BUTTE: return "rien"
        if (haut[f] - y[f]).min() < (HAUTEUR if r["quoi"] == "rue" else 1.9): return "trop bas"
        if min(y) < 1.5: return "eau"
        if abs(y[-1] - y[0]) > .12 * (r["s"][m_[-1]] - r["s"][m_[0]]) + .3: return "pente"
        return "oui"
    vus = collections.Counter()
    for r in out:
        m_ = np.arange(r["u"], r["v"] + 1); y = np.interp(r["s"][m_], r["s"][[r["u"], r["v"]]], r["g"][[r["u"], r["v"]]]); j = juge(r, y, m_); vus[j] += 1; r["juge"] = j; r["fini"] = (m_, y); G.append(r)
    A = [r for r in G if r["juge"] in ("oui", "rien")]                # un chemin qui s'arrête sous le pont : le niveau de ceux qui le traversent à côté
    PT = np.concatenate([np.c_[r["x"][r["fini"][0]], r["fini"][1]] for r in A if r["fini"][1].min() > 1.5]); 
    from scipy.spatial import cKDTree
    kd = cKDTree(PT[:, :2])
    for r in reste:
        m_ = np.arange(r["u"] if r["u"] is not None else r["a"], (r["v"] if r["v"] is not None else r["b"]) + 1)
        bout = {}
        for c, j in ((0, r["u"]), (-1, r["v"])):
            if j is not None: bout[c] = r["g"][j]; continue
            d, i = kd.query(r["x"][m_[c]], k=3); bout[c] = float(np.median(PT[i, 2])) if d[0] < 9 else None
        if None in bout.values() or len(m_) < 2: r["juge"] = "sans repère"; r["fini"] = (m_, None); G.append(r); vus[r["juge"]] += 1; continue
        o = qui_[r["no"], r["a"]]; d = r["x"][m_[-1]] - r["x"][m_[0]]
        if r["quoi"] != "à pied" and abs(po.axe(o, r["mil"]) @ d) > .7 * np.hypot(*d): r["juge"] = "dans l'axe du pont"; r["fini"] = (m_, None); G.append(r); vus[r["juge"]] += 1; continue      # le bout d'une rue du dessus, pas un passage
        y = np.interp(r["s"][m_], r["s"][m_[[0, -1]]], [bout[0], bout[-1]]); r["juge"] = juge(r, y, m_); r["fini"] = (m_, y); vus[r["juge"]] += 1; G.append(r)
    sol.la = lambda p: tuple(np.floor(p / 500 + .5).astype(int).tolist()) in sol.c; return G, vus, (po, sol, L)


def gardes(G, po, sol, L):
    """Là où il ne faut pas creuser : hors de l'emprise dessinée du pont, et dans les deux derniers mètres de chaque bout, le sol qui est à la hauteur du tablier. Le creuser ouvrirait un trou dans la chaussée (au pont Senghor, le passage piéton disparaissait dedans), ou ferait s'affaisser l'esplanade du dessus. Une case d'un mètre par point."""
    Z = shapely.union_all([shapely.LineString(r["x"][r["fini"][0]]).buffer(r["w"] / 2 + 6) for r in G if r["juge"] == "oui" and sol.la(r["mil"])]); out = []
    for g in shapely.get_parts(Z):
        x0, y0, x1, y1 = np.floor(g.bounds); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); p = np.c_[X.ravel(), Y.ravel()]; p = p[shapely.contains_xy(g, p)]; q = shapely.points(p); i, j = po.af.query_nearest(q, max_distance=12, all_matches=False); d = shapely.distance(q[i], po.forme[j]); k = (d > .3) | (shapely.distance(q[i], np.array(po.bouts, object)[j]) < 2); i, j = i[k], j[k]
        if not len(i): continue
        z = np.array([T[np.hypot(*((T[:, :2] + T[:, 2:4]) / 2 - p[a]).T).argmin(), 4] for a, T in zip(i, (po.quad[b] for b in j))]); i = i[np.abs(sol(p[i]) - z) < .8]; 
        out += p[i].tolist()
    return sorted(set(map(tuple, np.array(out, int).reshape(-1, 2).tolist())))


if __name__ == "__main__":
    G, vus, P_ = cherche(); print("  passages sous un pont :", dict(vus))
    for r in sorted(G, key=lambda r: r["pont"]):
        if r["juge"] == "rien": continue
        m_, y = r["fini"]; print("  %-12s %-44s %-7s l %.1f (%d,%d) long %d m" % (r["juge"], r["pont"][:44], r["quoi"], r["w"], *r["mil"], len(m_)), "" if y is None else "butte %.1f libre %.1f niveau %.1f→%.1f" % ((r["g"][m_] - y).max(), np.nanmin(np.where(np.isfinite(r["haut"][m_]), r["haut"][m_] - y, np.nan)), y[0], y[-1]))
    po, sol, L_ = P_; rails = []; trous = gardes(G, po, sol, L_)
    for j in np.flatnonzero(po.rail):                                # la butte perce les rails, d'assez pour que cela se voie
        g = po.forme[j].buffer(-.5); x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); p = np.c_[X.ravel(), Y.ravel()]; p = p[shapely.contains_xy(g, p)]
        if not len(p): continue
        i, d, _, z = po.pres(p, .1); m = d == j; h = sol(p[i[m]]) - z[m]
        if (h > .05).sum() > 6 and (h.max() > .18 or any(r["pont"].split(" (")[0] == po.nom[j].split(" (")[0] and r["juge"] == "oui" for r in G)): rails.append(po.nom[j].split(" (")[0])
    L = [{"pont": r["pont"], "quoi": r["quoi"], "w": r["w"], "p": np.c_[r["x"][r["fini"][0]], r["fini"][1]].round(2).tolist()} for r in G if r["juge"] == "oui" and "Rotonde" not in r["pont"] and r["pont"].split(" (")[0] not in REFUS and sol.la(r["mil"])]      # la Rotonde a déjà son modèle ; hors des carrés détaillés, il n'y a pas de sol à creuser
    if os.path.exists(FIC): V = json.load(open(FIC)); L = V["couloirs"] + [c for c in L if c not in V["couloirs"]]; rails += V["rails"]; trous = sorted(set(trous) | set(map(tuple, V["gardes"])))
    json.dump({"couloirs": L, "rails": sorted(set(rails)), "gardes": trous}, open(FIC, "w"), ensure_ascii=False, separators=(",", ":")); print("  couloirs :", len(L), "sous", len({c["pont"] for c in L}), "ponts · rails percés :", sorted(set(rails)), "· mètres carrés de chaussée à ne pas creuser :", len(trous))
