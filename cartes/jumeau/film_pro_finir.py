"""Découpe, compare et finit les lectures de film_pro_lire.py. Reprend les outils de l'extrait (son/voix/outils : mesures.py, finir.py).

  .venv/bin/python -I data/jumeau/atelier/film/son/voix/outils/mesures.py <lectures…>      d'abord : la transcription de chaque lecture (sous garde.py seul)
  .venv/bin/python -I cartes/jumeau/film_pro_finir.py compare                 une ligne par phrase et par lecture : durée finie, place, débit, hauteur, distance de timbre à l'extrait, mots mal entendus → voix_film/compare.json
  .venv/bin/python -I cartes/jumeau/film_pro_finir.py ecrit                   les 26 phrases finies dans film_pro_voix/, d'après CHOIX, avec lu.json et groupes.json (sous garde.py seul : elles sont réécoutées par la transcription)"""
import difflib, glob, importlib.util, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); FILM = os.path.join(os.path.dirname(os.path.dirname(ICI)), "data", "jumeau", "atelier", "film"); V = FILM + "/son/voix"; S = FILM + "/voix_film"; VOIX = ICI + "/film_pro_voix"
def module(n): s = importlib.util.spec_from_file_location("o_" + n, f"{V}/outils/{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = module("finir"); M = F.M; F.PAUSE = .5
EXTRAIT = {"ouverture": 1, "quotidien": 2, "questions": 3, "simulations": 4, "jouer": 5}      # phrases de l'extrait choisi, gardées telles quelles
CHOIX = ("g1_1", "g2_1", "g3_1", "h1_3", "g4_1", "g5_1", "g6_5", "j1_3:eau"); VITE = 1.04; PAUSE = .42             # les groupes retenus, le dernier l'emporte ; l'accélération, sans changer la hauteur ; la pause la plus longue, avant accélération
# groupes de mots des phrases de l'extrait, (début, fin, attaque de la syllabe forte), repris de son/mixage.py
GROUPES = {"ouverture": [(.05, .86, .44), (1.22, 2.36, 1.52), (2.67, 3.52, 3.14)], "quotidien": [(.0, .68, .28), (1.05, 1.66, 1.33), (2.03, 3.06, 2.14), (3.42, 3.95, 3.67), (4.20, 4.91, 4.38)], "questions": [(.0, 1.34, .26)], "simulations": [(.0, 2.50, .31), (2.84, 4.75, 3.13), (5.04, 6.58, 5.23)], "jouer": [(.0, .755, .53)]}
NOMBRES = {"126": "cent vingt six", "24": "vingt quatre", "18": "dix huit", "2008": "deux mille huit", "5": "cinq", "4": "quatre"}
MEMES = [("données", "donner"), ("publiques", "public"), ("publics", "public"), ("rues", "rue"), ("rue", "rue"), ("lesquelles", "lesquels"), ("isolés", "isoler"), ("passent", "passe"), ("claire", "clair"), ("trames", "trams"), ("aux", "au"), ("mouvements", "mouvement"), ("à", "a"), ("où", "ou"), ("passer", "passé")] + [(a + "er", a + "é") for a in ("mesur", "calcul", "simul", "déclar")] + [("mauves", "mauve")]      # se prononcent de la même façon
net = lambda t: re.findall(r"[a-zà-ÿœ0-9]+", t.lower())
def pareils(t): return [dict(MEMES).get(w, w) for x in net(t) for w in NOMBRES.get(x, x).split()]


def mots(j):
    r = []
    for t, v in j:
        if v.startswith("▁") or not r: r.append([t, v.replace("▁", "")])
        else: r[-1][1] += v
    return [(t, w) for t, m in r for w in pareils(m)]


def coupe(f):
    """Les phrases d'une lecture : {nom: (début, fin, entendu)}, coupées au milieu du silence qui les sépare."""
    e = json.load(open(f[:-4] + ".txt.json")); w = mots(json.load(open(f + ".json"))["mots"]); sr, a = M.lit(f); N = M.niveau(sr, a); bas = N.max() - 38; P = e["phrases"] + [["queue", e["queue"]]]
    R = [(i, x) for i, (_, t) in enumerate(P) for x in pareils(t)]; r = "".join(x for _, x in R); h = "".join(x for _, x in w); d = np.cumsum([0] + [len(x) for _, x in R]); q = np.cumsum([0] + [len(x) for _, x in w]); m = np.interp(np.arange(len(r) + 1), *zip(*[(b.a + k, b.b + k) for b in difflib.SequenceMatcher(None, r, h, False).get_matching_blocks() for k in range(b.size)] or [(0, 0)]))
    k0 = [int(np.argmin(np.abs(q[:-1] - m[d[next(k for k, y in enumerate(R) if y[0] == i)]]))) for i in range(len(P))]; c = [0]
    for i in range(1, len(P)):
        u, v = int((w[k0[i] - 1][0] + .05) * 100), int((w[k0[i]][0] + .25) * 100); s = N[u:v] < bas; best = (0, u + int(N[u:v].argmin())); z = None
        for g, x in enumerate(np.append(s, False)):
            if x and z is None: z = g
            if not x and z is not None: best = max(best, (g - z, u + (z + g) // 2)); z = None
        c.append(int(best[1] * sr / 100))
    c.append(len(a)); return sr, a, {p[0]: (c[i], c[i + 1], " ".join(x for _, x in w[k0[i]:(k0[i + 1] if i + 1 < len(P) else None)])) for i, p in enumerate(P)}


def finie(sr, p):
    """Même finition que l'extrait. Rend le son à 48 kHz."""
    B = F.blocs(sr, p); y = []
    for k, (u, v) in enumerate(B):
        if k: y.append(np.zeros(max(0, int(min(F.PAUSE, (u - B[k - 1][1]) / sr + .075) * sr - .075 * sr))))
        y.append(F.bord(sr, p[u:v]))
    y = np.concatenate(y); N = M.niveau(sr, y, .005); q = max(0, int((np.flatnonzero(N > N.max() - 34)[0] * .005 - .085) * sr)); return F.finit(sr, F.bord(sr, y[q:]))


def timbre(sr, a):
    """Spectre moyen des instants de voix, en 24 bandes de 90 à 7000 Hz, sans le niveau : ce qui fait reconnaître une voix."""
    n = 2048; X = np.stack([a[i:i + n] for i in range(0, len(a) - n, 480)]); e = 10 * np.log10((X ** 2).mean(1) + 1e-12); X = X[e > e.max() - 22]; Y = np.abs(np.fft.rfft(X * np.hanning(n))) ** 2; f = np.fft.rfftfreq(n, 1 / sr); b = np.geomspace(90, 7000, 25)
    z = np.array([10 * np.log10(Y[:, (f >= u) & (f < max(v, u + 24))].mean() + 1e-12) for u, v in zip(b, b[1:])]); return z - z.mean()


def reference(): return {n: M.lit(f"{V}/{i}.wav") for n, i in EXTRAIT.items()}
ecart = lambda x, y: float(np.sqrt(((x - y) ** 2).mean()))


def accelere(x, k):
    """Plus vite de quelques pour cent, à la même hauteur (atempo de ffmpeg : des périodes entières de la voix sont retirées)."""
    if k == 1: return x
    with tempfile.TemporaryDirectory() as d:
        F.M.wavfile.write(d + "/a.wav", 48000, x.astype(np.float32)); subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", d + "/a.wav", "-af", f"atempo={k}", "-c:a", "pcm_f32le", d + "/b.wav"], check=True); y = F.M.wavfile.read(d + "/b.wav")[1].astype(float)
    return F.bord(48000, y[:round(len(x) / k)], .004, .02)


def forte(x, u, v):
    """Attaque de la dernière syllabe pleine d'un groupe de mots : en français, c'est elle qui porte l'accent. Estimation."""
    y = F.sosfiltfilt(F.butter(2, [250, 3000], "band", fs=48000, output="sos"), x[int(u * 48000):int(v * 48000)]); e = np.convolve(10 * np.log10((y[:len(y) // 240 * 240].reshape(-1, 240) ** 2).mean(1) + 1e-9), np.ones(9) / 9, "same"); p = [i for i in range(1, len(e) - 1) if e[i] >= e[i - 1] and e[i] > e[i + 1] and e[i] > e.max() - 9]
    if not p: return round(u, 3)
    i = p[-1]
    while i and e[i] > e[p[-1]] - 6 and e[i - 1] <= e[i] + .3: i -= 1
    return round(u + i * .005, 3)


if __name__ == "__main__" and sys.argv[1] == "compare":
    P = {p["nom"]: p for p in json.load(open(VOIX + "/texte.json"))["phrases"]}; E = reference(); T = timbre(48000, np.concatenate([a for _, a in E.values()])); J = {}
    print("témoin, chaque phrase de l'extrait contre l'ensemble de l'extrait :", {n: round(ecart(timbre(*x), T), 1) for n, x in E.items()}, {n: M.fiche(*x, P[n]["texte"])["hauteur"] for n, x in E.items()})
    for f in sorted(glob.glob(S + "/lectures/*.wav")):
        if not os.path.exists(f + ".json"): continue
        sr, a, C = coupe(f); n = os.path.basename(f)[:-4]; J[n] = {}; Y = []
        for q, (u, v, dit) in C.items():
            if q == "queue": continue
            y = finie(sr, a[u:v]); x = M.fiche(48000, y, P[q]["texte"]); Y.append(y); x.update(fini=round(len(y) / 48000, 2), place=P[q]["place"], timbre=round(ecart(timbre(48000, y), T), 1), entendu=dit, juste=dit.split() == pareils(P[q]["texte"])); J[n][q] = x
        G = J[n].values(); print(f"\n{n} : total {sum(x['fini'] for x in G):.1f} s, débit hors pauses {sum(x['syllabes'] for x in G) / sum(x['parole'] for x in G):.2f}, timbre d'ensemble {ecart(timbre(48000, np.concatenate(Y)), T):.1f}, hauteur {np.median([x['hauteur'] for x in G]):.0f}, trop longues :", {q: round(x["fini"] - x["place"], 2) for q, x in J[n].items() if x["fini"] > x["place"]}, "| mal entendues :", {q: x["entendu"] for q, x in J[n].items() if not x["juste"]})
    json.dump(J, open(S + "/compare.json", "w"), ensure_ascii=False, indent=1)
    for q in P:
        L = [(n, J[n][q]) for n in J if q in J[n]]
        if L: print(f"\n{q} (place {P[q]['place']}) :", " | ".join(f"{n} {x['fini']}s {x['hauteur']:.0f}Hz[{x['hauteur_10_90'][0]:.0f}-{x['hauteur_10_90'][1]:.0f}] {x['debit_parole']}syl p{x['pauses']} t{x['timbre']} r{x['rupture']:.0f} f{x['fond_db']:.0f}{'' if x['juste'] else ' ?'}" for n, x in L))


if __name__ == "__main__" and sys.argv[1] == "ecrit":
    T = json.load(open(VOIX + "/texte.json")); P = {p["nom"]: p for p in T["phrases"]}; E = reference(); t0 = timbre(48000, np.concatenate([a for _, a in E.values()])); Y, D = {}, {}
    for q, (_, a) in E.items(): Y[q] = a; D[q] = "extrait A"
    F.PAUSE = PAUSE
    for n in CHOIX:
        n, _, seul = n.partition(":"); f = f"{S}/lectures/{n}.wav"; ecrits = dict(json.load(open(f[:-4] + ".txt.json"))["phrases"]); sr, a, C = coupe(f)
        for q, (u, v, _) in C.items():
            if q != "queue" and seul in ("", q) and ecrits[q] == P[q]["texte"]: Y[q] = finie(sr, a[u:v]); D[q] = n      # une phrase réécrite depuis est prise dans une lecture plus récente
    assert set(Y) == set(P), set(P) ^ set(Y); O = M.Oreille(); R = np.random.default_rng(1); J, G = {}, {}
    for q in P:
        x = accelere(Y[q], VITE); x = x * min(1, .89 / np.abs(x).max()); F.ecrit(f"{VOIX}/{q}.wav", x); sr, x = M.lit(f"{VOIX}/{q}.wav"); t = P[q]["texte"]; m = M.fiche(sr, x, t); c = np.cumsum(R.standard_normal(len(x))); c -= c.mean(); d = [O(sr, y)[0] for y in (x, x + c / c.std() * x.std() * .25)]
        G[q] = [[round(z / VITE, 3) for z in g] for g in GROUPES[q]] if q in GROUPES else [[round(u / 48000, 3), round(v / 48000, 3), forte(x, u / 48000, v / 48000)] for u, v in F.blocs(48000, x, trou=.13)]
        if q == "sources": G[q] = [[u, v, round(u + .03, 3)] for u, v, _ in G[q]]      # quatre mots sur quatre temps : c'est leur première consonne qui tombe sur le temps, sinon ils se chevauchent
        J[q] = dict(lecture=D[q], fichier=round(len(x) / sr, 3), place=P[q]["place"], timbre=round(ecart(timbre(sr, x), t0), 1), **m, entendu=d[0], entendu_bruit_12dB=d[1], juste=[[w for y in net(z) for w in pareils(y)] == pareils(t) for z in d])
        z = J[q]; print(f"{q:12s} {z['lecture']:9s} {z['fichier']:.2f} s, place {z['place']:.2f}{' TROP LONGUE' if z['fichier'] > z['place'] else ''} | {z['hauteur']:.0f} Hz, {z['debit_parole']} syl/s, pauses {z['pauses']}, timbre {z['timbre']}, clics {z['rupture']} | {'juste' if z['juste'][0] else 'ENTENDU ' + z['entendu']}{'' if z['juste'][1] else ' ; sous bruit : ' + z['entendu_bruit_12dB']}")
    z = J.values(); print("total", round(sum(x["fichier"] for x in z), 1), "s ; hors pauses", round(sum(x["syllabes"] for x in z) / sum(x["parole"] for x in z), 2), "syl/s ; hauteur", [round(float(x), 0) for x in np.percentile([x["hauteur"] for x in z], [0, 50, 100])], "Hz ; timbre d'ensemble", round(ecart(timbre(48000, np.concatenate([M.lit(f"{VOIX}/{q}.wav")[1] for q in P if q not in E])), t0), 1))
    json.dump(J, open(S + "/mesures.json", "w"), ensure_ascii=False, indent=1); json.dump(T, open(VOIX + "/lu.json", "w"), ensure_ascii=False, indent=1); json.dump(G, open(VOIX + "/groupes.json", "w"), ensure_ascii=False); os.makedirs(VOIX + "/mots", exist_ok=True)
    for f in glob.glob(V + "/mots/*.wav"): shutil.copy(f, VOIX + "/mots/")
