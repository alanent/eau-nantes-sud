"""Quelles rues chaque crue coupe-t-elle, et quand ? (« Et si… ? », lot 3 de la phase B)

    .venv/bin/python -I app/scripts/jumeau_crues_rues.py calcul           data/jumeau/simulation/crues/<id>.npz, 4 crues à la fois
    .venv/bin/python -I app/scripts/jumeau_crues_rues.py controle         confronte aux critères écrits d'avance : tests/simulation/fevrier2026.json
    .venv/bin/python -I app/scripts/jumeau_crues_rues.py habitants        les habitants au bout de chaque rue (carreaux de 200 m de l'Insee)

L'eau vient du calcul de /nantes (30 m, toute la métropole), la rue du relief LiDAR à 2 m. La hauteur d'eau d'une rue est la plus grande qui tient sur deux points de suite, un point tous les 10 m au plus.
Une case sèche ne mouille jamais une rue, même plus basse. Ponts et souterrains sont hors calcul ; les rues déjà mouillées par les eaux au repos aussi (relief ou grille en défaut).
"""
import gzip, importlib.util, json, multiprocessing as mp, os, struct, sys, time

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__)); O = (354500, 6688350); D = "data/jumeau/simulation/"; DC = D + "crues/"; SOL = (328000, 6705000)
def module(n): s = importlib.util.spec_from_file_location(n, f"{ICI}/{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def rues():
    """Les rues de rues.bin : colonnes, sommets (mètres, y vers le nord)."""
    b = gzip.open("app/site/jumeau/simulation/rues.bin").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); o = 4 + n; C = {}
    for k, t, m in h["cols"]: a = np.frombuffer(b, t, m, o); C[k] = a.astype(int); o += a.nbytes; o += (4 - o % 4) % 4
    deb = np.concatenate([[0], np.cumsum(C["n"])]); q = np.repeat(np.arange(h["n"]), C["n"]); cx, cy = np.cumsum(C["x"]), np.cumsum(C["y"]); d = deb[:-1]
    C["X"] = np.cumsum(C["x0"])[q] + cx - (cx - C["x"])[d][q]; C["Y"] = np.cumsum(C["y0"])[q] + cy - (cy - C["y"])[d][q]; C["deb"] = deb; return h, C


def points(h, C):
    """Un point tous les 10 m au plus : rue, x, y, altitude du sol. Les rues hors calcul (pont, souterrain, bac, hors du relief) n'en ont pas."""
    sous = np.load(D + "trafic.npz")["sous"]; pont = np.maximum.reduceat(C["z"], C["deb"][:-1]) > 0; hors = pont | sous | (C["genre"] & 32 > 0)
    q = np.repeat(np.arange(h["n"]), C["n"]); s = np.flatnonzero((q[1:] == q[:-1]) & ~hors[q[:-1]]); dx, dy = C["X"][s + 1] - C["X"][s], C["Y"][s + 1] - C["Y"][s]; m = np.maximum(1, np.ceil(np.hypot(dx, dy) / 10)).astype(int)
    i = np.repeat(np.arange(len(s)), m); f = (np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)) / m[i]; e, x, y = q[s][i], C["X"][s][i] + f * dx[i], C["Y"][s][i] + f * dy[i]
    g = ~hors; b = C["deb"][1:][g] - 1; e, x, y = np.concatenate([e, np.flatnonzero(g)]), np.concatenate([x, C["X"][b]]), np.concatenate([y, C["Y"][b]]); o = np.argsort(e, kind="stable"); e, x, y = e[o], x[o], y[o]      # le dernier sommet ferme la rue
    M = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); l, c = ((SOL[1] - y - O[1]) // 2).astype(int), ((x + O[0] - SOL[0]) // 2).astype(int); ok = (l > 0) & (c > 0) & (l < M.shape[0] - 1) & (c < M.shape[1] - 1)
    e, x, y, l, c = e[ok], x[ok], y[ok], l[ok], c[ok]; z = np.median([M[l + a, c + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0); bon = np.isfinite(z) & (z > -5); return e[bon], x[bon], y[bon], z[bon], hors


def par_rue(e, v, n):
    """La plus grande valeur tenue sur deux points de suite de la même rue."""
    m = np.where(e[1:] == e[:-1], np.minimum(v[1:], v[:-1]), 0); r = np.zeros(n, v.dtype); np.maximum.at(r, e[1:], m); return r


def une(id):
    t0 = time.time(); K = module("jumeau_couches"); N = K.Nantes(); h, C = rues(); e, x, y, z, _ = points(h, C); case = ((SOL[1] - y - O[1]) // 30).astype(int) * N.NW + ((x + O[0] - SOL[0]) // 30).astype(int); u, inv = np.unique(case, return_inverse=True); sol = N.z.ravel()[u]
    fr = N.ouvre(id, K.MER_D if id.endswith("-mer100") else "app/site/resultats/"); cur = np.zeros(N.NW * N.NH, "i8"); H, G = [], []
    for k, f in enumerate(fr):
        N.applique(cur, f); eau = N.hauteur(cur, k)[1].ravel()[u]; niv = np.where(eau >= .03, sol + eau, -99)[inv]; H.append(np.clip(np.round(par_rue(e, np.maximum(niv - z, 0), h["n"]) * 100), 0, 255).astype("u1")); G.append(np.clip(np.round(par_rue(e, eau[inv], h["n"]) * 100), 0, 255).astype("u1") if k == len(fr) // 2 or id == "h18672" and k % 6 == 0 else None)
    H = np.stack(H); w = np.flatnonzero(H.max(0) >= 5); g = np.max([q for q in G if q is not None], 0); os.makedirs(DC, exist_ok=True); np.savez_compressed(DC + id + ".npz", rue=w, cm=H[:, w], premier=H[0], naif=g, n=h["n"]); L = C["l"]
    print("%-16s %3d images, %4d rues mouillées ; au plus fort %.1f km à 15 cm, %.1f km à 30 cm ; première image %.1f km ; %.0f s" % (id, len(H), len(w), max((L[None, :] * (H >= 15)).sum(1)) / 1000, max((L[None, :] * (H >= 30)).sum(1)) / 1000, (L * (H[0] >= 15)).sum() / 1000, time.time() - t0), flush=True)


def calcul():
    l = [q["id"] for q in json.load(open("app/site/jumeau/couches/crues.json"))["liste"]]; l.sort(key=lambda i: i != "h18672")
    with mp.get_context("spawn").Pool(4) as p: p.map(une, l, 1)


# ------------------------------------------------------------------ second essai : le niveau de Loire qui atteint chaque rue
def ligne(quoi):
    """La ligne d'eau : ce qu'il faut ajouter au niveau du pont Anne-de-Bretagne (x = 0) selon x, en mètres. Et le niveau de référence."""
    if quoi == "ppri":                                             # cotes de la crue de référence, au milieu de chaque ligne ; au-delà, la dernière valeur
        import re
        t = open("data/jumeau/brut/inondation/ppri_loire_cotes.gml", encoding="utf-8", errors="replace").read().split("<wfs:member>")[1:]; q = sorted(((float(re.search(r"lowerCorner>([\d.]+)", m)[1]) + float(re.search(r"upperCorner>([\d.]+)", m)[1])) / 2 - O[0], float(re.search(r"<ms:cote>([\d.]+)", m)[1])) for m in t)
        X, V = np.array(q).T; ref = float(np.interp(0, X, V)); return (lambda x: np.interp(x, X, V) - ref), ref
    K = module("jumeau_couches"); N = K.Nantes(); N.ouvre("h18672"); c = float(max(N.loZm(v) for v in N.P["qJ"])); a, b, d = (float(np.interp(c, N.FIL["c"], N.FIL[v])) for v in ("ile", "bel", "am")); eta = 4.97; sl = .015 + .035 * min(max((eta - 3) / 4, 0), 1); print("pente : aval %.3f, ville %.3f, Bellevue %.3f, amont %.3f m par km" % (sl, a, b, d))
    f = lambda x: (lambda k: sl * np.minimum(k + 3.3, 0) + a * np.clip(k, -3.3, 7.53) + b * np.clip(k - 7.53, 0, 3.18) + d * np.maximum(k - 10.71, 0))((np.asarray(x) + O[0] - N.M["anne_x"]) / 1000); return f, eta


def _inonde():
    import numba
    @numba.njit(cache=False)
    def f(z, graine, haut):                                        # z : relief redressé, en cm ; rend le plus bas niveau qui atteint chaque case (32767 : jamais sous « haut »)
        H, L = z.shape; s = np.full(H * L, 32767, np.int16); suiv = np.full(H * L, -1, np.int32); tete = np.full(haut + 1, -1, np.int32); q = z.ravel()
        for i in range(H * L):
            if graine[i]: b = max(q[i], 0); s[i] = b; suiv[i] = tete[b]; tete[b] = i
        for b in range(haut + 1):
            while tete[b] >= 0:
                i = tete[b]; tete[b] = suiv[i]; y = i // L; x = i - y * L
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    if not (0 <= y + dy < H and 0 <= x + dx < L): continue
                    j = i + dy * L + dx
                    if s[j] != 32767: continue
                    n = max(q[j], b)
                    if n > haut: continue
                    s[j] = n; suiv[j] = tete[n]; tete[n] = j
        return s.reshape(H, L)
    return f


def seuils(quoi="fev2026"):
    """Pour chaque point de rue : la chaussée redressée et le niveau qui l'atteint → data/jumeau/simulation/seuils_<quoi>.npz (cm, lus au pont Anne-de-Bretagne)."""
    t0 = time.time(); f, ref = ligne(quoi); M = np.load("data/nm/mnt_2m.npy", mmap_mode="r"); H, L = M.shape; dec = f(SOL[0] + 1 + 2 * np.arange(L) - O[0]).astype("f4"); z = np.empty((H, L), "i2")
    for i in range(0, H, 1200): a = M[i:i + 1200] - dec; z[i:i + 1200] = np.where(np.isfinite(a) & (a > -30), np.clip(np.round(np.nan_to_num(a) * 100), -900, 32000), 32000)
    N = module("jumeau_couches").Nantes(); g = np.repeat(np.repeat(N.loire, 15, 0), 15, 1)[:H, :L] & (z < 250); S = _inonde()(z, g.ravel(), 900); print("relief parcouru : %.0f s, %.1f km² sous 9 m reliés au fleuve" % (time.time() - t0, (S < 32767).sum() * 4e-6)); del z, g
    h, C = rues(); e, x, y, zr, hors = points(h, C); zr = comble(e, x, y, zr - f(x)); l, c = ((SOL[1] - y - O[1]) // 2).astype(int), ((x + O[0] - SOL[0]) // 2).astype(int)
    s = np.min([S[l + a, c + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0); np.savez_compressed(D + f"seuils_{quoi}.npz", rue=e, x=x, y=y, z=np.round(zr * 100).astype(int), acces=s, ref=ref, hors=hors); print("points de rue : %d, atteints sous 9 m : %d ; %.0f s" % (len(e), (s < 32767).sum(), time.time() - t0))


def comble(e, x, y, z):
    """Un creux de moins de 60 m et de plus de 1,5 m entre deux points hauts de la même rue : un pont que la BD TOPO ne dit pas."""
    n = len(e); p = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); g, d = z.copy(), z.copy()
    for k in range(1, 13):
        for i, j, m in ((slice(k, n), slice(0, n - k), g), (slice(0, n - k), slice(k, n), d)): ok = (e[i] == e[j]) & (np.abs(p[i] - p[j]) <= 30); m[i] = np.where(ok, np.maximum(m[i], z[j]), m[i])
    h = np.minimum(g, d); q = h - z > 1.5; print("points comblés :", int(q.sum()), "dans", len(np.unique(e[q])), "rues"); return np.where(q, h, z)


def lit(id): z = np.load(DC + id + ".npz"); a = np.zeros((len(z["cm"]), int(z["n"])), "u1"); a[:, z["rue"]] = z["cm"]; return a, z


def controle():
    h, C = rues(); e, x, y, z, hors = points(h, C); noms = np.array(h["noms"])[C["nom"]]; L = C["l"]; num = np.load(D + "trafic.npz")["num"]; A, f = lit("h18672"); base = lit("classique")[1]["premier"] >= 5; A[:, base] = 0; j = A[96:241]      # du 18 au 23 février
    print("rues hors calcul :", int(hors.sum()), "· déjà mouillées au repos, exclues :", int(base.sum()), "(%.1f km)" % (L[base].sum() / 1000))
    print("trentemoult"); proche = np.zeros(h["n"], bool); proche[e[np.hypot(x + 1100, y + 1100) < 900]] = True; ok = 0
    for n in ("filets", "boissard", "surcouf", "choemet"):
        k = [i for i in np.flatnonzero(proche) if n in noms[i].lower()]; m = max([int(j[:, i].max()) for i in k], default=None); ok += (m or 0) >= 15; print("   ", n, sorted({noms[i] for i in k}), "au plus", m, "cm")
    print("   →", ok, "sur 4 :", "passe" if ok >= 3 else "RATÉ")
    k = [i for i in range(h["n"]) if "morice" in noms[i].lower()]; print("morice", [(noms[i], int(L[i]), int(C["Y"][C["deb"][i]]), int(j[:, i].max()), round(float(z[e == i].min()), 2) if (e == i).any() else None) for i in k])
    bon = tot = faux = 0; print("laisses")
    for p in json.load(open("app/site/jumeau/couches/reperes.json"))["p"]:
        for m in p[5]:
            if m[0] != 2026 or m[2] is None: continue
            d = np.hypot(x - p[0], y - p[1]); q = d.argmin()
            if d[q] > 30: print("    hors contrôle, rue à %.0f m : %s" % (d[q], p[2])); continue
            v = m[2] - z[q] >= .15; i = e[q]; pr = np.flatnonzero((e == i) & (d < d[q] + 25)); c = f["cm"][:, f["rue"] == i]; c = int(c.max()) if c.size else 0; c = 0 if base[i] else c; na = int(f["naif"][i]) >= 15; tot += 1; bon += v == (c >= 15); faux += v == na
            print("    %-52s laisse %.2f, rue %.2f %s : %s ; calcul %d cm ; naïf %s %s" % (p[2][:52], m[2], z[q], noms[i][:24], "sous l'eau" if v else "à sec", c, "coupée" if na else "à sec", "" if v == (c >= 15) else "  ← DÉSACCORD"))
    print("    → %d sur %d (%.0f %%) :" % (bon, tot, 100 * bon / tot), "passe" if bon >= .8 * tot else "RATÉ", "· naïf :", faux, "sur", tot)
    r = np.array([str(v).startswith("N844") for v in num]); zone = (C["X"][C["deb"][:-1]] > 1000) & (C["X"][C["deb"][:-1]] < 2500) & (C["Y"][C["deb"][:-1]] > 5300) & (C["Y"][C["deb"][:-1]] < 6300)
    k = np.flatnonzero(r & (A.max(0) >= 15)); print("rocade mouillée en février 2026 :", [(int(i), int(C["X"][C["deb"][i]]), int(C["Y"][C["deb"][i]]), int(A[:, i].max()), bool(C["genre"][i] & 16)) for i in k], "· hors du secteur connu :", int((~zone[k]).sum()), "· naïf :", int((r & ~zone)[f["naif"] >= 15].sum()))
    km = {i: (lambda a: [round(float((L * ((a >= s) & ~base)).sum(1).max() / 1000), 1) for s in (15, 30)])(lit(i)[0]) for i in ("classique", "classique-mer100", "1910", "1910-mer100", "h18672")}; print("km coupés (15 cm, 30 cm) :", km)
    w = f["cm"].max(0) >= 15; print("exclues parmi les rues mouillées de février 2026 : %d sur %d (%.1f %%)" % (base[f["rue"][w]].sum(), w.sum(), 100 * base[f["rue"][w]].mean())); g = (f["naif"] >= 15) & ~hors; print("naïf, février 2026 : %.1f km" % (L[g].sum() / 1000))
    o = np.argsort(-(L * (A.max(0) >= 30)))[:25]; print("les plus longues :", [(noms[i] or num[i], int(C["X"][C["deb"][i]]), int(C["Y"][C["deb"][i]]), int(L[i]), int(C["imp"][i]), int(A[:, i].max())) for i in o])


def controle2():
    import re, shapely
    K = module("jumeau_couches"); h, C = rues(); P = np.load(D + "seuils_ppri.npz"); x, y, z, a = (P[k] for k in ("x", "y", "z", "acces")); ref = round(float(P["ref"]) * 100); zone = [[], []]
    for g, q in K.gml("ppri_loire.gml"):
        if q["codezone"] not in ("RUI", "NiV"): zone["H&lt;1" in q["nom"]].append(g)
    F, f = (shapely.union_all(v) for v in zone); print("zones sans classe claire :", sum("H&" not in q["nom"] and q["codezone"] not in ("RUI", "NiV") for _, q in K.gml("ppri_loire.gml"))); b = shapely.union_all([F, f]).bounds; X, Y = x + O[0], y + O[1]
    dans = (X > b[0]) & (X < b[2]) & (Y > b[1]) & (Y < b[3]); se = shapely.union_all([g for g, _ in K.gml("ppri_sevre.gml")]); shapely.prepare([F, f, se]); dans &= ~shapely.contains_xy(se, X, Y); x, y, z, a, X, Y, r = (v[dans] for v in (x, y, z, a, X, Y, P["rue"])); fort = shapely.contains_xy(F, X, Y); faible = shapely.contains_xy(f, X, Y) & ~fort; carte = fort | faible
    s30 = np.load(DC + "1910.npz"); cm = np.zeros(h["n"], int); cm[s30["rue"]] = s30["cm"].max(0); print("ppri, eau de référence %.2f m au pont Anne-de-Bretagne : %d points de rue, %d inondables sur la carte" % (ref / 100, len(x), carte.sum()))
    for n, w in (("méthode", (a <= ref) & (z < ref)), ("sans digues", z < ref), ("grille 30 m, 1910 (rue entière)", cm[r] >= 5)): c = w & carte; print("    %-32s carte retrouvée %.1f %% · mouillés dans la carte %.1f %% · même classe de 1 m %.1f %%" % (n, 100 * c.sum() / carte.sum(), 100 * c.sum() / w.sum(), 100 * ((ref - z[c] >= 100) == fort[c]).mean()))
    w = (a <= ref) & (z < ref)
    for n, m in (("manqués", carte & ~w), ("en trop", w & ~carte)): v, k = np.unique(np.array(h["noms"])[C["nom"][r[m]]], return_counts=True); o = np.argsort(-k)[:12]; print("    ", n, int(m.sum()), [(str(v[i]), int(k[i])) for i in o], "| dont non reliés :", int((m & (a > ref) & (z < ref)).sum()), "| x médian", int(np.median(x[m])), "y", int(np.median(y[m])))
    P = np.load(D + "seuils_fev2026.npz"); x, y, z, a, e = (P[k] for k in ("x", "y", "z", "acces", "rue")); eau = np.where(a <= 497, 497 - z, 0); noyes = faux = secs = vrais = 0; print("laisses, niveau 4,97 m")
    for p in json.load(open("app/site/jumeau/couches/reperes.json"))["p"]:
        for m in p[5]:
            if m[0] != 2026 or m[2] is None: continue
            d = np.hypot(x - p[0], y - p[1]); q = d.argmin()
            if d[q] > 30: continue
            v = m[2] * 100 - (z[q] + 100 * LIGNE(x[q])) >= 15; c = eau[q] >= 15; vrais += v; noyes += v and c; secs += not v; faux += c and not v; print("    %-50s %s ; calcul %d cm%s" % (p[2][:50], "sous l'eau" if v else "à sec", eau[q], "" if v == c else "  ← DÉSACCORD"))
    print("    → %d rues noyées retrouvées sur %d, %d fausses sur %d" % (noyes, vrais, faux, secs)); num = np.load(D + "trafic.npz")["num"]; r = np.array([str(v).startswith("N844") for v in num])[e] & (eau >= 15); print("rocade sous l'eau :", sorted({(int(e[i]), int(x[i]), int(y[i]), int(eau[i])) for i in np.flatnonzero(r)})[:20])
    noms = np.array(h["noms"])[C["nom"][e]]; T = np.hypot(x + 1100, y + 1100) < 900
    for n in ("Filets", "Boissard", "Surcouf"): g = T & np.array([n in v for v in noms]); print("Trentemoult,", n, ": 15 cm quelque part dès", (np.maximum(a, z + 15)[g].min() / 100) if g.any() else "absent")


def LIGNE(x): LIGNE.f = getattr(LIGNE, "f", None) or ligne("fev2026")[0]; return LIGNE.f(x)


if __name__ == "__main__": globals()[sys.argv[1]](*sys.argv[2:])
