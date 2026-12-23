"""Ce qu'il faut savoir d'un bâtiment pour en fabriquer l'intérieur dans la page :
    .venv/bin/python -I cartes/jumeau/interieurs.py [carrés]
Lit les emprises de la BD TOPO, les façades de chaque carré (<carré>/facades.json), leur style (facades.styles : le même que celui des murs dessinés, donc
mêmes étages et mêmes fenêtres), les rues et les équipements. Écrit app/site/jumeau/interieurs/carres/<carré>.bin : du JSON compressé, un élément par
bâtiment, dans l'ordre de info.json ; null quand il n'y a rien à visiter.
Mesuré : emprise, hauteur, sol, murs visibles. Donné par la BD TOPO pour une partie seulement : usage, date, étages. Supposé : le reste, dont la place de
la porte (sur le mur qui donne sur la rue la plus proche) et tout ce qu'il y a derrière."""
import gzip, importlib, json, os, re, sys, time, zlib
import numpy as np, shapely
from shapely.strtree import STRtree
sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES, D
T = "app/site/jumeau/tuiles/"; W = "app/site/jumeau/interieurs/carres/"; O = np.array([354500, 6688350]); GENRES = ["ancien", "maison", "hlm", "recent", "residence", "bureaux", "commerce", "hangar", "entrepot", "eglise", "annexe", "sport", "ecole", "public"]
PUBLIC = {"ecole": "ecole", "college": "ecole", "lycee": "ecole", "creche": "ecole", "mairie": "public", "culture": "public", "secours": "public", "hopital": "public", "sante": "public", "agees": "public", "sport": "sport"}
PRIVE = re.compile(r"\b(rue|quai|place|cours|avenue|boulevard|passage|allée|allee|impasse|square|chemin|route|ruelle|mail|esplanade|pont|carrefour|promenade|venelle|chaussée|rond)\b", re.I)


def charge():
    global RUES, TR, NOMS, LARGE, BATS, TB, IDS, PTS, TP
    b = [min(c[i] for c in CADRES.values()) - 80 if i < 2 else max(c[i] for c in CADRES.values()) + 80 for i in range(4)]; RUES, NOMS, LARGE = [], [], []
    for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
        p = np.array(f["geometry"]["coordinates"])[:, :2]; q = f["properties"]
        if p[:, 0].max() < b[0] or p[:, 0].min() > b[2] or p[:, 1].max() < b[1] or p[:, 1].min() > b[3] or str(q["position_par_rapport_au_sol"]).startswith("-") or q["etat_de_l_objet"] != "En service" or q["nature"] in ("Type autoroutier", "Bac ou liaison maritime"): continue
        n = q["nom_voie_ban_gauche"] or ""; RUES.append(shapely.LineString(p - O)); NOMS.append(n if PRIVE.search(n) else ""); LARGE.append(1. if q["nature"] not in ("Sentier", "Chemin", "Route empierrée", "Escalier") else .55)
    TR = STRtree(RUES); BATS, IDS = [], {}
    for q, g in json.load(open(D + "batiments_nantes.json")):
        c = np.array(g[0])[:, :2]
        if c[:, 0].max() < b[0] or c[:, 0].min() > b[2] or c[:, 1].max() < b[1] or c[:, 1].min() > b[3] or len(c) < 4: continue
        p = shapely.make_valid(shapely.Polygon(c - O, [np.array(h)[:, :2] - O for h in g[1:] if len(h) > 3])); p = max(shapely.get_parts(p), key=lambda p: p.area)
        if p.geom_type == "Polygon": IDS[q["cleabs"]] = len(BATS); BATS.append(p)
    TB = STRtree(BATS); j = json.load(open("app/site/jumeau/couches/points.json")); PTS = [(j["cat"][k], shapely.Point(x, y), n) for k, x, y, n in (q[:4] for q in j["p"]) if j["cat"][k] in PUBLIC]; TP = STRtree([p for _, p, _ in PTS])


def travees(L, w, pas, bord=.75):                                   # même calcul que facades_ile.travees
    u = L - 2 * bord; n = int((u - w) / pas + 1.25) if u >= w else 0
    return [] if n < 1 else [L / 2] if n == 1 else list(bord + w / 2 + (u - w) * np.arange(n) / (n - 1) if n > 2 else L / 2 + np.array([-.5, .5]) * min(u - w, pas * 1.15))


def porte(st, L, essai=0):                                          # où la façade dessinée montre sa porte, en mètres depuis la gauche
    g, i = st["genre"], st["i"]
    if g == "ancien" and st["boutique"] and L > 4: return L - .85
    if g in ("maison", "ancien"): X = travees(L, st["fw"], st["pas"]); return X[i % len(X)] if X else L / 2
    if g in ("recent", "residence", "hlm"): n = max(1, round(L / st["pas"])); k = {"hlm": (2 - i) % 6, "recent": n // 2, "residence": i % 5}[g]; return (min(k, n - 1) + .5) * L / n
    if g == "bureaux": return min(L - 1.3, L * (.2 + .6 * (i % 7) / 7) + 1.1)
    if g == "entrepot": n = max(1, round(L / st["pas"])); return (min(i % 4, n - 1) + .5) * L / n
    return L / 2


def entree(k, F, st, moi):                                          # la meilleure façade pour la porte : longue, dégagée, au bord d'une rue
    o = []
    for j, f in F:
        a, e = np.array(f["a"]) + k, np.array(f["b"]) + k; L = float(np.hypot(*(e - a)))
        if L < 1.5 or f["z0"] > f["sol"] + 1.6 or f["z1"] - f["sol"] < 2.2: continue
        u = (e - a) / L; n = np.array([u[1], -u[0]])
        for x in sorted({porte(st, L), L / 2, L * .3, L * .7}, key=lambda x: abs(x - porte(st, L))):
            x = min(max(x, .75), L - .75); p = a + u * x; d = p + n * 1.3; q = shapely.Point(d)
            if any(BATS[i].covers(q) for i in TB.query(q, "intersects")): continue
            i = int(TR.nearest(q)); r = RUES[i].distance(q); s = shapely.shortest_line(q, RUES[i]); vue = r < 60 and not any(BATS[t].intersection(s).length > .6 for t in TB.query(s, "intersects"))
            o.append((min(L, 9) ** .6 * np.exp(-r / 14) * (1 if vue else .2) * LARGE[i] * (.35 + min(1, max(f["libre"], .05) * 1.3)), j, x, i if r < 45 else -1, r, vue)); break
    return max(o, default=None)


def carre(nom):
    t0 = time.time(); sys.argv = ["facades.py", nom]; md = os.makedirs; os.makedirs = lambda *a, **k: None      # facades.py se règle sur son argument ; on ne lui laisse rien créer
    try: import facades; FA = importlib.reload(facades)
    finally: os.makedirs = md
    info = json.load(open(f"{T}{nom}/info.json"))["batiments"] if os.path.exists(f"{T}{nom}/info.json") else None; B = json.load(open(f"{D}{nom}/batiments.json")); F = json.load(open(f"{D}{nom}/facades.json"))
    if info is not None and [b["id"] for b in info] != [b["id"] for b in B]: print(nom, ": info.json et batiments.json ne sont pas du même âge, carré sauté"); return
    ST = FA.styles(F, B); c = CADRES[nom]; k = np.array([(c[0] + c[2]) / 2, (c[1] + c[3]) / 2]) - O; par = {}; [par.setdefault(f["bat"], []).append((j, f)) for j, f in enumerate(F)]; R, rues = [], []; r1 = lambda v: round(float(v), 2)
    for i, b in enumerate(B):
        st = ST.get(i); R.append(None)
        if not st or b.get("etat") == "absent" or b["id"] not in IDS or i not in par: continue
        p = BATS[IDS[b["id"]]]; h = b["h"] or 0; murs = [f for _, f in par[i]]; e = entree(k, par[i], st, p)
        if not e or p.area < 7: continue
        _, j, x, rue, _, vue = e; f = F[j]; g = st["genre"]; u = b["usage"] or ""; nomP = ""
        for t in TP.query(p.buffer(12), "intersects"):              # un équipement connu tout près : école, gymnase, mairie…
            cat, pt, n = PTS[t]
            if BATS[int(TB.nearest(pt))] is p and p.distance(pt) < 12 and p.area > 90 and g not in ("eglise", "annexe") and u != "Résidentiel": g = PUBLIC[cat]; nomP = cat
        if u == "Sportif" and g != "ecole" and p.area > 60: g = "sport"
        q = p.simplify(.12); q = q if q.geom_type == "Polygon" and q.is_valid else p; pts = lambda r: [round(float(v) * 10) for xy in np.array(r.coords)[:-1] - k for v in xy]
        fs = [[*(r1(v) for v in (*f_["a"], *f_["b"], f_["z0"], f_["z1"])), 1 if j_ == j else 0, 1 if FA.role_de(f_, murs, st) == "rue" else 0] for j_, f_ in sorted(par[i], key=lambda v: v[0] != j) if j_ == j or f_["libre"] > .3 and f_["aire"] > 5 and f_["z1"] - f_["z0"] > 2]
        s = NOMS[rue] if rue >= 0 else ""; s in rues or rues.append(s)
        R[-1] = dict(p=[pts(q.exterior), *(pts(h_) for h_ in q.interiors if shapely.Polygon(h_).area > 3)], g=GENRES.index(g), d=GENRES.index(st["genre"]), n=int(st["n"]), hr=r1(st["hr"]), he=r1(st["he"]), zs=r1(st["zs"]), an=int(b["date"][:4]) if (b["date"] or "")[:4].isdigit() else 0, pas=r1(st["pas"]), fw=r1(st["fw"]), fh=r1(st["fh"]), i=int(st["i"]), b=int(bool(st["boutique"] or st.get("commerce"))), c=[int(v) for v in st["porte"]], m=[int(v) for v in np.array(st["mur"])[:3]], f=fs[:26], e=[r1(x), r1(f["sol"])], r=rues.index(s), **({"q": nomP} if nomP else {}))
    os.makedirs(W, exist_ok=True); o = gzip.compress(json.dumps({"o": [float(v) for v in k], "genres": GENRES, "rues": rues, "b": R}, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0); open(W + nom + ".bin", "wb").write(o)
    print(nom, sum(r is not None for r in R), "visitables sur", len(R), "·", len(o) // 1024, "Ko ·", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    L = sys.argv[1:] or [n for n in CADRES if os.path.exists(f"{D}{n}/facades.json") and os.path.exists(f"{D}{n}/bati.npz")]; charge(); print(len(RUES), "tronçons de rue,", len(BATS), "bâtiments,", len(PTS), "équipements", flush=True)
    for n in L:
        try: carre(n)
        except Exception as e: print(n, "raté :", type(e).__name__, e, flush=True)
