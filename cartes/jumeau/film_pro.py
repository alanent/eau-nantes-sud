"""« Nantes, jumeau numérique 3D », le film de présentation : la voix, le minutage et les prises. Écrit film_pro.json, que filmer.mjs tourne.

  .venv/bin/python -I cartes/jumeau/film_pro.py

Le film est fait pour quelqu'un qui n'a jamais entendu parler du sujet : une idée par plan, la voix dit ce que l'on voit, l'étiquette dit d'où cela vient.
La durée de chaque plan se déduit de la voix (film_pro_voix/*.wav), arrondie au temps de la musique (TEMPS) : changer une phrase déplace toute la suite, image, son et texte ensemble.
Les prises suivent la même méthode que film_court.py et film_vivre.py, dont elles reprennent la courbe de caméra. Une prise par lancement (--plan=).
"""
import importlib.util, json, math, os, sys, wave
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); IPS = 25; TEMPS = .4      # une croche à 75 à la minute


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


VIV = module("film_vivre"); suit, NET, HORLOGE, CACHES = VIV.suit, VIV.NET, VIV.HORLOGE, VIV.CACHES; NUES = {"avion": False, "chaleur": False}
CHAPITRES = ["La ville en trois dimensions", "La ville au quotidien", "Lire la ville", "Bien vivre à Nantes", "Et si… ?", "D'où viennent les informations"]
# (plan, chapitre, ce que dit la voix, attente avant la voix, silence après, durée minimale)
SCENES = [
    ("chateau", 0, "Voici Nantes en trois dimensions, sur un ordinateur. On appelle cela un jumeau numérique.", .6, .2, 6.0),
    ("points", 0, "Des avions ont mesuré la ville au laser. Chaque point est une mesure.", .3, .2, 4.8),
    ("rue", 0, "Les rues, les arbres et les lampadaires viennent de données publiques.", .3, .3, 4.8),
    ("fiche", 0, "On clique sur un lieu, et sa fiche s'ouvre. Même cet arbre a la sienne.", .4, .5, 5.6),
    ("interieurs", 0, "On peut entrer dans cent vingt-six lieux.", .3, .3, 4.0),
    ("transports", 1, "Les trams et les trains suivent leurs horaires. Les voitures sont simulées.", .3, .3, 6.0),
    ("direct", 1, "La météo et la qualité de l'air sont celles du jour.", .3, .3, 3.6),
    ("journee", 1, "On peut revoir un jour passé. Au premier confinement, bien moins de vélos.", .3, .3, 4.8),
    ("loire", 1, "À Nantes, la marée fait monter la Loire. Ce soir-là, de cinq mètres : presque deux étages.", .3, .4, 6.0),
    ("communes", 1, "La maquette couvre aussi vingt-trois autres communes.", .4, .4, 4.0),
    ("batiments", 2, "Chaque couleur répond à une question. De quand datent ces bâtiments ? Lesquels isoler d'abord ?", .3, .3, 6.8),
    ("chauffage", 2, "Où passent les tuyaux qui chauffent des immeubles ?", .2, .2, 3.2),
    ("sols", 2, "Où la pluie peut-elle entrer dans le sol ?", .2, .2, 3.2),
    ("regles", 2, "Que peut-on construire ? Où le fleuve peut-il déborder ?", .2, .3, 6.0),
    ("chaleur", 3, "Quelles surfaces chauffent le plus en été ? À gauche, notre calcul. À droite, la mesure d'un satellite.", .3, .4, 6.8),
    ("eau", 3, "Avant d'être traitée, l'eau de la Loire est parfois claire, parfois très trouble.", .3, .3, 5.2),
    ("air", 3, "Ici, un gaz polluant a baissé de plus de moitié depuis deux mille huit.", .3, .3, 4.4),
    ("moustique", 3, "Dix-huit communes sur vingt-quatre sont sur la liste officielle du moustique tigre.", .3, .2, 4.8),
    ("cambriolages", 3, "Et voici les cambriolages enregistrés en un an.", .2, .2, 3.2),
    ("immeuble", 4, "Et si l'on construisait un immeuble ici ? Voici son ombre.", .7, .4, 4.8),
    ("foule", 4, "Et si cinquante mille personnes se rassemblaient ici ?", .3, .2, 3.6),
    ("tempete", 4, "Et si une tempête passait ? En rouge, les rues bordées de grands arbres.", .3, .3, 4.8),
    ("pont", 4, "Et si ce pont fermait ? Un trajet de dix minutes en prendrait plus de vingt.", .3, .3, 5.2),
    ("incendie", 4, "On peut rejouer l'incendie de la basilique Saint-Donatien, en deux mille quinze.", .3, .2, 4.8),
    ("crue", 4, "Et si la Loire débordait, comme en mille neuf cent dix ? Près de cinq mille bâtiments seraient touchés.", .6, 1.7, 7.6),
    ("sources", 5, "Chaque information dit d'où elle vient : mesurée, calculée, simulée ou déclarée.", .3, .1, 5.6),
    ("fin", 5, "Le code informatique et la méthode sont ouverts à tous.", .5, 1.6, 5.8)]


def dit(k):
    """Durée de la phrase k, lue dans son fichier ; estimée à seize signes par seconde tant que la voix n'existe pas."""
    f = os.path.join(ICI, "film_pro_voix", f"{k + 1:02d}.wav")
    if os.path.exists(f): w = wave.open(f); return w.getnframes() / w.getframerate()
    return len(SCENES[k][2]) / 16


DUREE = {}; DEBUT = {}; VOIX = {}; _t = 0.
for _k, (_n, _c, _v, _a, _b, _m) in enumerate(SCENES):
    DUREE[_n] = round(math.ceil(max(_m, _a + dit(_k) + _b) / TEMPS - .15) * TEMPS, 2); DEBUT[_n] = round(_t, 2); VOIX[f"{_k + 1:02d}"] = round(_t + _a, 3); _t += DUREE[_n]
D = round(_t, 2); FIN = {n: round(DEBUT[n] + DUREE[n], 2) for n in DEBUT}; T = DEBUT

# Quand arrive la seconde idée d'un plan, et chacun des quatre mots de « sources » : lus dans la voix, en secondes depuis le début du plan.
PHRASE2 = {"transports": 3.2, "batiments": 3.8, "regles": 2.9, "chaleur": 4.6}
P2 = {k: round(T[k] + v, 2) for k, v in PHRASE2.items()}; MOTS = [T["sources"] + a for a in (2.5, 3.7, 4.85, 5.95)]; DEMI = 2.0


def verifie_crue(c):
    """« Près de cinq mille bâtiments », « environ un sur seize » : l'heure 73 de la crue de 1910, et le nombre de bâtiments de couches/pieds.bin."""
    import gzip, struct
    b = open(os.path.join(ICI, "..", "..", "app", "site", "jumeau", "couches", "pieds.bin"), "rb").read(); b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b; total = struct.unpack("<2I", b[:8])[1]
    assert c["bat"][73] == 4900 and 15.5 < total / c["bat"][73] < 17, (c["bat"][73], total)


# ---------------------------------------------------------------- les prises
C = {"x": 1000, "z": -250, "d": 2300, "yaw": 0, "pitch": .55}      # la vue que le film reprend cinq fois
CC = (C["x"], C["z"], C["d"], C["yaw"], C["pitch"], 1)
NU = "S.etat.sc.traverse(o => { if (o.isSprite || o.isPoints && o.geometry.attributes.quoi || o.name === 'vols') { o.visible = false; if (o.isPoints) o.material.visible = false; } });"
SANS = "if (i % 5 === 0) " + NU
LIGNES = "for (const d of document.querySelectorAll('#fiche dt')) { const v = /^(Météo|Qualité de l'air)/.test(d.textContent); for (let e = d; e && (e === d || e.tagName === 'DD'); e = e.nextElementSibling) e.style.display = v ? '' : 'none'; }"      # de la fiche « En direct », le film ne montre que ces deux lignes
ancien = {p["nom"]: p for p in json.load(open(os.path.join(ICI, "teaser.json")))}; COURT = module("film_court")
W = "const w = ms => new Promise(r => setTimeout(r, ms));"
CSS = "#fiche{zoom:1.7;transition:none!important} #recherche{zoom:1.5} #barre,#zoom,#boussole,#btGalerie,#btRadio,#btNouvelles,#titre,#couches,#actives,#aide{display:none!important} #fiche .note~*{}"


def plan(nom, traj, a, b, **q):
    """Une prise dont la caméra suit la trajectoire traj, donnée en secondes du film, de a à b."""
    n = round((b - a) * IPS); K = [suit(traj, a + i / IPS) for i in range(n)]
    if "heures" in q: q["heures"] = [round(q["heures"](a + i / IPS), 4) for i in range(n)]; q["h"] = q["heures"][0]
    q["chaque"] = SANS + q.get("chaque", ""); return {"nom": nom, "debut": round(a, 3), "s": n / IPS, "de": K[0], "cadres": K, "modes": NUES, **q}


def fixe(nom, **q): return {"nom": nom, "s": 1, "de": C, "modes": NUES, "h": 10.6, "chaque": NU, **q}
def pas(a, b, t): u = min(1, max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u)


OUVRE = [(0, 1325, -1130, 190, -.36, .20, 1), (T["points"], 1327, -1130, 228, -.14, .24, 1), (T["rue"], 1290, -1080, 480, .14, .38, 1), (T["rue"] + (DUREE["rue"] + .4) * .55, 915, -876, 230, .66, .36, 1), (FIN["rue"] + .4, 866, -852, 115, .94, .24, 1)]
MASQUE = f"const t = u * {FIN['rue'] + .4}, s = (a, b) => {{ const v = Math.min(1, Math.max(0, (t - a) / (b - a))); return v * v * (3 - 2 * v); }}, c = document.getElementById('nuage'), o = s({T['points'] - .5}, {T['points'] + .8}), f = s({T['rue'] - 1.7}, {T['rue'] - .1}); c.style.webkitMaskImage = f > 0 ? `radial-gradient(circle at 50% 56%, transparent ${{f * 118}}%, #000 ${{f * 118 + 9}}%)` : `radial-gradient(circle at 50% 56%, #000 ${{o * 118 - 9}}%, transparent ${{o * 118}}%)`;"
_n = 40; _v = lambda t: 1. if T["points"] - .6 <= t <= T["rue"] else 0.; VU = [_v(i / (_n - 1) * (FIN["rue"] + .4)) for i in range(_n)]
LOIRE = [(T["loire"] - .4, -1100, 1075, 95, -2.6, .085, 3.4), (T["communes"] - .5, -1100, 1075, 95, -2.57, .085, 3.25), (T["communes"] + .5, -1070, 1040, 210, -2.35, .22, 1.9), (T["communes"] + 1.6, -800, 700, 2200, -1.5, .62, 1), (T["communes"] + 2.6, 0, 0, 16000, -.4, .95, 1), (T["communes"] + 3.5, 380, 300, 37000, -.05, 1.07, 1), (FIN["communes"] + .6, 400, 300, 40000, .03, 1.08, 1)]
PPRI = [(T["regles"] + PHRASE2["regles"] + .5, *CC), (FIN["regles"] + .6, 500, 500, 3300, .12, .58, 1)]
IMMEUBLE = [(T["immeuble"] - .3, 398, 262, 300, 2.25, .40, 1), (FIN["immeuble"] + .6, 402, 250, 235, 2.62, .36, 1)]
FOULE = [(T["foule"] - .3, 1345, -1545, 170, -.12, .32, 1), (FIN["foule"] + .6, 1326, -1578, 235, .02, .46, 1)]
TEMPETE = [(T["tempete"] - .3, 560, -1500, 420, .20, .30, 1), (FIN["tempete"] + .6, 560, -1450, 1250, .45, .55, 1)]
PONT = [(T["pont"] - .3, -3780, 760, 2300, .50, .52, 1), (T["pont"] + .8, -3760, 780, 2450, .49, .53, 1), (T["pont"] + 3.4, -3300, 1300, 6800, .35, .75, 1), (FIN["pont"] + .6, -3290, 1300, 6900, .345, .75, 1)]
FEU = [(T["incendie"] - .3, 1965, -2504, 330, -.78, .25, 1), (FIN["incendie"] + .7, 1967, -2506, 285, -.72, .265, 1)]
CRUE = [(T["crue"] - .3, 1300, -300, 1300, -.12, .42, 1), (T["crue"] + 5.6, *CC), (FIN["crue"] + .6, *CC)]
MAREE = COURT.MAREE
_ecoule = lambda t: min(1., max(0., (t - T["loire"]) / (DUREE["loire"] - .9)))
# De 15 h 30 à 19 h 40 le 26 décembre ; le ciel, lui, reste au crépuscule, sinon il ferait nuit noire et l'on ne verrait plus l'eau monter (l'étiquette le dit). La nuit tombe pendant le recul.
CIEL = lambda t: 17.0 + .5 * _ecoule(t) + 4.5 * pas(T["communes"] + .1, T["communes"] + 1.9, t)

PLANS = [
    plan("A_ouverture", OUVRE, 0, FIN["rue"] + .4, heures=lambda t: 17.5 + 4.7 * pas(T["rue"], FIN["rue"] - .5, t), chaque=MASQUE, avant=HORLOGE.replace("10, 0, 0, 0", "17, 32, 0, 0"), nuage={"t": [1, 1], "alpha": VU, "fond": VU, "point": 1.2}),
    {"nom": "B_fiche", "s": DUREE["fiche"] + .8, "debut": T["fiche"] - .4, "modes": NUES, "h": 12, "interface": True, "ajouts": ["points"], "css": CSS, "doux": False, "de": {"x": 1325, "z": -1130, "d": 250, "yaw": .1, "pitch": .36}, "a": {"x": 1325, "z": -1130, "d": 250, "yaw": .1, "pitch": .36},
     "avant": W + "const cv = document.querySelector('canvas'), clic = () => { for (const t of ['pointerdown', 'pointerup']) cv.dispatchEvent(new PointerEvent(t, {bubbles: true, pointerId: 1, button: 0, clientX: 960, clientY: 650})); }; window.__clic = clic; clic(); await w(4000); document.querySelector('#fiche button')?.click(); document.getElementById('fiche').hidden = true; await w(500);",
     "chaque": SANS.replace("o.isSprite || ", "") + "S.etat.sc.traverse(o => { if (o.isPoints && o.material?.uniforms?.uP && !o.geometry.attributes.quoi) o.material.uniforms.uP.value = 20; }); if (i === %d) window.__clic();" % round((.4 + 1.7) * IPS)},
    {"nom": "C_cigale", "s": 2.6, "debut": T["interieurs"] - .4, "modes": NUES, "h": 12, "interieur": "cigale", "avance": 1.6, "doux": False},
    {"nom": "C_pommeraye", "s": 2.8, "debut": T["interieurs"] + DEMI - .2, "modes": NUES, "h": 12, "interieur": "pommeraye", "avance": 4, "doux": False},
    {"nom": "D_tram", "s": round(PHRASE2["transports"] + .6, 2), "debut": T["transports"] - .4, "modes": NUES, "h": 17.502, "doux": False, "vite": 1.6, "chaque": SANS, "de": {"x": 873, "z": -866, "d": 74, "yaw": .92, "pitch": .2}, "a": {"x": 873, "z": -866, "d": 68, "yaw": .95, "pitch": .2}},
    {"nom": "D_voitures", "s": round(DUREE["transports"] - PHRASE2["transports"] + .7, 2), "debut": T["transports"] + PHRASE2["transports"] - .3, "modes": NUES, "h": 17.5, "doux": False, "chaque": SANS, "de": {"x": -3680, "z": 900, "d": 400, "yaw": -.36, "pitch": .21}, "a": {"x": -3690, "z": 885, "d": 370, "yaw": -.31, "pitch": .21}},
    {"nom": "E_direct", "s": DUREE["direct"] + .8, "debut": T["direct"] - .4, "modes": NUES, "h": 12, "interface": True, "direct": True, "temps": "direct", "doux": False, "css": CSS.replace("zoom:1.7", "zoom:1.75") + " #recherche{display:none!important} #fiche :is(p.note,button.gros,.actions){display:none!important} #fiche>button:not(:first-of-type){display:none!important}",
     "de": {"x": -600, "z": -100, "d": 700, "yaw": 1.0, "pitch": .2}, "a": {"x": -590, "z": -110, "d": 660, "yaw": 1.03, "pitch": .2}, "avant": W + "window.S.choisit('direct'); await w(1500); document.getElementById('direct').click(); await w(6000); window.__vrai = Date.now();", "chaque": "if (i === 0) { const p = performance.now(), v = window.__vrai; Date.now = () => v + performance.now() - p; } " + SANS + LIGNES},
    {**ancien["19_matin"], "nom": "F_journee", "s": DUREE["journee"] + .8, "debut": T["journee"] - .4, "doux": False, "chaque": "window.curseur('#jo-heure', +(8 + 9.5 * Math.min(1, u * 1.12)).toFixed(2)); " + NU, "de": {"x": 850, "z": -960, "d": 1040, "yaw": -.03, "pitch": .34}, "a": {"x": 850, "z": -960, "d": 930, "yaw": .05, "pitch": .34}},
    plan("G_loire", LOIRE, T["loire"] - .4, FIN["communes"] + .4, heures=CIEL, chaque=f"const v = Math.min(1, Math.max(0, (u * {round((FIN['communes'] - T['loire'] + .8) * IPS) / IPS} - .4) / {DUREE['loire'] - .9})); window.maree(v);", **{k: v for k, v in MAREE.items() if k != "h"}),
    plan("H_ppri", PPRI, T["regles"] + PHRASE2["regles"] - .4, FIN["regles"] + .4, couche="ppri", h=10.6),
    plan("I_immeuble", IMMEUBLE, T["immeuble"] - .2, FIN["immeuble"] + .4, **{k: ancien["16_immeuble"][k] for k in ("si", "attend", "souffle")}, heures=lambda t: 10.5 + 6.7 * pas(T["immeuble"] + 2.2, FIN["immeuble"], t), chaque=ancien["16_immeuble"]["chaque"].replace("u / .5", "Math.max(0, u - .10) / .36")),
    plan("J_foule", FOULE, T["foule"] - .2, FIN["foule"] + .4, **{**{k: ancien["14b_panique"][k] for k in ("si", "attend", "avant", "h")}, "chaque": COURT.CALME}),
    plan("K_tempete", TEMPETE, T["tempete"] - .2, FIN["tempete"] + .4, si=ancien["13_tempete"]["si"], h=21.7, chaque=ancien["13_tempete"]["chaque"]),
    plan("L_pont", PONT, T["pont"] - .2, FIN["pont"] + .4, si="chevire.deux.difference.0.1.1", h=11),
    plan("M_incendie", FEU, T["incendie"] - .2, FIN["incendie"] + .6, si=ancien["15_feu"]["si"], chaque=ancien["15_feu"]["chaque"]),
    plan("N_crue", CRUE, T["crue"] - .2, FIN["crue"] + .4, si=ancien["11_crue"]["si"], h=10.5, chaque=f"window.curseur('#etsi input[type=range]', Math.round(46 + 27 * Math.min(1, Math.max(0, (u * {DUREE['crue'] + .56} - .5) / 5.5))));")]
next(p for p in PLANS if p["nom"] == "L_pont")["modes"] = {"avion": False, "chaleur": True}      # le pont : les rues colorées
# Les photos de la vue fixe, plus grandes que le film pour avancer doucement dedans.
PHOTOS = [fixe("zero"), fixe("P_epoque", couche="epoque"), fixe("P_energie", couche="energie"), fixe("P_chauffage", couche="chaleur", h=21.6), fixe("P_sols", couche="sols"), fixe("P_plu", couche="plu"), fixe("P_satellite", couche="ilots-apres-20260729-mesure", h=14, css=CACHES),
          fixe("P_crue", si=ancien["11_crue"]["si"], h=10.5, chaque=NU + "window.curseur('#etsi input[type=range]', 73)")]

if __name__ == "__main__":
    json.dump(PLANS + PHOTOS, open(os.path.join(ICI, "film_pro.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    for n in DEBUT: print(f"{DEBUT[n]:6.2f}  {DUREE[n]:4.1f}  {n}")
    print("durée", D, "s ;", sum(round(p["s"] * IPS) for p in PLANS), "images à tourner")
