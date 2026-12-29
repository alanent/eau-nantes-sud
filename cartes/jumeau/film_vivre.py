"""« La chatière est ouverte », le film de « Bien vivre à Nantes » : une minute, un chat, deux grands mouvements de caméra. Écrit film_vivre.json, que filmer.mjs tourne.

  .venv/bin/python -I cartes/jumeau/film_vivre.py

Même méthode que film_court.py, dont il reprend la courbe de caméra : deux prises voisines partagent la même trajectoire, donc on passe de l'une à l'autre sans saut.
Une prise par lancement (--plan=), sauf les photos : redemander à la page une couche déjà ouverte l'éteint.
Aucune simulation ici : des calculs, des mesures et des classements, chacun nommé à l'écran par film_vivre_montage.py.
"""
import importlib.util, json, math, os, sys
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); IPS = 25


def module(n): s = importlib.util.spec_from_file_location(n, os.path.join(ICI, n + ".py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


suit = module("film_court").suit; TOUR = 6.283185
# (seconde du film, x, z, distance, cap, plongée, loupe). RETOUR finit un tour complet plus loin, là où MONTEE commence : la dernière image est la première vue réelle.
MONTEE = [(4.0, 1350, -1124, 165, .82, .24, 1), (5.6, 1352, -1136, 174, .76, .25, 1), (7.8, 1395, -1270, 235, .45, .36, 1), (9.0, 1390, -1330, 300, .33, .46, 1), (11.0, 1330, -1470, 620, .18, .70, 1), (13.4, 1280, -1480, 1700, .06, .90, 1), (15.6, 1480, -1480, 5200, 0, 1.01, 1), (19.4, 1500, -1500, 5600, 0, 1.02, 1), (21.3, 1300, -1500, 1700, .22, .42, 1), (25.1, 300, -1700, 9500, .06, .92, 1), (26.8, -2300, 2200, 38000, .03, 1.18, 1), (30.1, -2300, 2100, 36500, .02, 1.2, 1), (31.0, -600, -1300, 15000, .02, 1.18, 1)]
RETOUR = [(39.0, 3606, -958, 276, 5.05, .125, 1), (44.6, 3570, -966, 292, 5.09, .135, 1), (46.4, 2900, -1250, 1300, 5.75, .62, 1), (49.0, 2500, -1250, 3500, TOUR, 1.05, 1), (49.8, 900, -1200, 11000, TOUR, 1.12, 1), (50.8, -2300, 2200, 38500, TOUR, 1.18, 1), (53.4, -2300, 2100, 36800, TOUR, 1.18, 1), (54.8, 200, -1200, 9000, 6.6, 1.0, 1), (56.6, 1330, -1130, 430, .72 + TOUR, .42, 1), (58.2, 1350, -1124, 171, .82 + TOUR, .245, 1), (59.6, 1350, -1124, 165, .82 + TOUR, .24, 1)]
# Les moments du dessin, partagés avec le son et le montage.
OEIL, CLOS = 32.7, 33.75      # l'œil s'ouvre, l'œil se referme
GESTES = [(34.95, "recuperateur"), (35.4, "arrosoir"), (35.85, "seau"), (36.3, "coupelle"), (38.2, "gamelle")]; MUETS = [(34.0, "gouttiere"), (36.3, "siphon")]      # hors du cadre, ou en même temps qu'un autre : sans note
ANNEES = [(0, 2018), (27.3, 2022), (28.1, 2024), (28.9, 2026)]; TEINTE = .12      # quatre arrêts ; retard des couleurs de la page, lu image par image dans la prise
# Le vol du moustique tigre dans les mesures du dessin : (seconde, x, y). Il passe devant le chat, puis s'en va.
VOL = [(30.3, 330, 235), (31.1, 200, 300), (31.9, 128, 378), (32.5, 176, 408), (32.95, 258, 408), (33.4, 300, 392), (34.0, 420, 300), (34.7, 760, 170)]
# Le cadre du dessin : (seconde, x, y, largeur) dans les mesures du dessin (720 × 560), au format 16/9.
CADRE_A = [(0, 101, 375, 250), (2.0, 107, 379, 240), (3.0, 0, 102, 720), (3.25, 0, 102, 720), (4.0, 493, 67.2, 24), (5, 493, 67.2, 24)]
CADRE_G = [(30.0, 0, 152, 720), (30.9, 0, 152, 720), (32.4, 100, 355, 280), (33.5, 104, 358, 272), (34.7, 0, 152, 720), (36.7, 0, 152, 720), (37.7, 157, 397, 238), (38.6, 161, 401, 228), (39.4, 0, 100, 720), (40, 0, 70, 720)]

CACHES = "#ilots,#ilotsCible,#ilotsBulle,#ilotsDit,#air,#airBornes,#airDit,#delinq,#delinqDit,#moustiquesDit,#bouchon,#bouchonFrise,#bouchonBornes,#bouchonDit,#communes{display:none!important}"
DESSIN = CACHES + "#moustiques{visibility:hidden!important} .jardin svg{visibility:visible!important;position:fixed!important;inset:0;width:100vw!important;height:100vh!important;max-width:none!important;max-height:none!important;margin:0!important;border-radius:0!important;z-index:60} .jardin :is(.invite,.contour){display:none!important}"
# Les repères en relief des prises d'eau et de l'air, les pastilles des lignes, les avions et leurs feux (un éclat d'une seule image) : retirés de l'image, au fil du plan car la page en ajoute.
NET = "if (i % 5 === 0) S.etat.sc.traverse(o => { if (o.isSprite || o.isPoints && o.geometry.attributes.quoi || o.name === \"prises d'eau\" || o.name === \"bornes de l'air\" || o.name === 'vols') o.visible = false; });"
# En heure accélérée, la circulation garde son propre temps, calé sur dix heures : sinon la page replacerait tous les véhicules à chaque image.
HORLOGE = "S.etat.fil.touche = false; const v = Date.now.bind(Date), d = new Date(v()), K = new Date(d).setHours(10, 0, 0, 0) - d; Date.now = () => v() + K;"

# La page pose la caméra au-dessus du sol visé : au bord des douves, elle tressautait. Ici le sol de référence glisse du départ (4 s) à l'arrivée (9 s), et le point visé est cherché sur le vrai sol, le long du même regard.
GLISSE = """const A = await import('/jumeau/carres.js' + new URL(performance.getEntriesByType('resource').find(r => /carres\\.js/.test(r.name)).name).search), P = %s, Q = %s, g0 = A.altitude(P.x, P.z), g1 = A.altitude(Q.x, Q.z), F = S.force; window.S = {...S, force: (h, o) => { if (!o) return F(h, o);
const v = Math.min(1, Math.max(0, (o.x - P.x) ** 2 + (o.z - P.z) ** 2 < 1 ? 0 : (P.z - o.z) / (P.z - Q.z))), g = v >= 1 ? A.altitude(o.x, o.z) : g0 + (g1 - g0) * v * v * (3 - 2 * v), c = Math.cos(o.pitch), a = [Math.sin(o.yaw) * c, -Math.sin(o.pitch), -Math.cos(o.yaw) * c], e = s => g + a[1] * s - A.altitude(o.x + a[0] * s, o.z + a[2] * s); let b = null;
for (let i = -240; i < 240; i++) { const s = i / 2, p = e(s), q = e(s + .5); if (p * q <= 0 && p !== q) { const r = s + .5 * p / (p - q); if (b == null || Math.abs(r) < Math.abs(b)) b = r; } } if (b == null) console.warn('sol non trouvé', o.x, o.z); b ??= 0; return F(h, {...o, x: o.x + a[0] * b, z: o.z + a[2] * b, d: o.d + b}); }};"""


def cadre(C, t):
    """Le cadre à l'instant t : la largeur avance en proportions, et le zoom garde un point fixe."""
    k = max(0, min(len(C) - 2, sum(c[0] <= t for c in C) - 1)); (a, x, y, w), (b, X, Y, W) = C[k:k + 2]; u = min(1, max(0, (t - a) / (b - a))); u = u * u * (3 - 2 * u)
    if abs(w - W) < 1: return [round(x + (X - x) * u, 3), round(y + (Y - y) * u, 3), round(w + (W - w) * u, 3)]
    l = w * (W / w) ** u; f = (l - w) / (W - w); return [round(x + (X - x) * f, 3), round(y + (Y - y) * f, 3), round(l, 3)]


def insecte(t):
    """Où est le moustique, et comme il penche : une courbe douce, et le tremblement d'un vol hésitant."""
    from scipy.interpolate import PchipInterpolator
    T, X, Y = zip(*VOL); q = min(max(t, T[0]), T[-1]); x, y = PchipInterpolator(T, X), PchipInterpolator(T, Y); v = float(x(q, 1)); w = lambda f, p: math.sin(f * t + p)
    return float(x(q)) + 5 * w(9, 0) + 2 * w(23, 1), float(y(q)) + 6 * w(11, 2) + 2.5 * w(19, 0), 6 * w(7, 1) + max(-12, min(12, v / 25))


# Deux petits dessins ajoutés au jardin, dans la page du film seulement : la chatière de la porte, et le moustique tigre (corps noir, anneaux blancs, vu de côté).
CHATIERE = '<rect x="270" y="299" width="34" height="37" rx="7" fill="#e5d8bd"/><rect x="274" y="303" width="26" height="30" rx="4" fill="#33494c"/><g class="battant"><rect x="274" y="303" width="26" height="29" rx="4" fill="#8fb4b6"/><g fill="#f6efe0"><ellipse cx="287" cy="321" rx="4.2" ry="3.4"/><circle cx="281.500" cy="316" r="1.700"/><circle cx="285.200" cy="313.500" r="1.700"/><circle cx="288.900" cy="313.500" r="1.700"/><circle cx="292.500" cy="316" r="1.700"/></g></g>'.replace("00\"", "\"")
patte = lambda d: f'<path d="{d}" fill="none" stroke="#2f2c2b" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="#fff" stroke-width="1.1" stroke-dasharray="1.6 3.4" stroke-dashoffset="-3"/>'
TIGRE = ('<g><ellipse cx="-4" cy="-8" rx="9" ry="3" transform="rotate(28 -4 -8)" fill="#eaf3f6" fill-opacity=".85" stroke="#8fa6ae" stroke-width=".5"/><ellipse cx="1" cy="-9" rx="9" ry="3" transform="rotate(58 1 -9)" fill="#eaf3f6" fill-opacity=".7" stroke="#8fa6ae" stroke-width=".5"/></g>'
         + patte("M1 1L-3 8L-10 11L-12 16") + patte("M2.500 1.500L1 9L-3 13L-4 18") + patte("M4 1.500L7 8L6 13L9 17")
         + '<path d="M0 0Q-7 1-14 6" fill="none" stroke="#2f2c2b" stroke-width="4.6" stroke-linecap="round"/><path d="M-1.500 .1Q-7 1-14 6" fill="none" stroke="#fff" stroke-width="4.6" stroke-dasharray="1.3 2.4"/><ellipse cx="2" cy="-1" rx="4.600" ry="3.800" fill="#2f2c2b"/><path d="M-1-3.200Q2-4.600 5-2.600" fill="none" stroke="#fff" stroke-width="1" stroke-linecap="round"/><circle cx="8" cy="-.5" r="2.700" fill="#2f2c2b"/><circle cx="8.800" cy="-1.200" r=".9" fill="#fff"/><path d="M10 .6L17 5" stroke="#2f2c2b" stroke-width="1" stroke-linecap="round"/><path d="M9.500-2.500Q12-5 14.500-4.500" fill="none" stroke="#2f2c2b" stroke-width=".7" stroke-linecap="round"/>')


def jardin(nom, C, a, b):
    """Une prise du dessin : la page dessine, on règle seulement le cadre, l'horloge des animations, la queue et l'œil du chat."""
    n = round((b - a) * IPS); V = [cadre(C, a + i / IPS) for i in range(n)]
    vol = lambda t: [round(float(q), 3) for q in insecte(t)]; B = [vol(a + i / IPS) for i in range(n)]
    code = f"""const B = {json.dumps(B)}, V = {json.dumps(V)}, G = {json.dumps(sorted(GESTES + MUETS))}, t = {a} + u * {(n - 1) / IPS}, s = document.querySelector('.jardin svg'), q = s.getElementById('chat'), F = window.__jardin ||= {{faits: new Set(), depart: new Map()}};
const note = q => {{ for (const a of document.getAnimations()) if (!F.depart.has(a)) {{ a.pause(); F.depart.set(a, q); }} }}; note({a});
s.querySelector('#jd-cadre rect').setAttribute('rx', 0); s.setAttribute('preserveAspectRatio', 'xMidYMid slice'); const [x, y, w] = V[Math.round(u * (V.length - 1))]; s.setAttribute('viewBox', `${{x}} ${{y}} ${{w}} ${{w * 9 / 16}}`);
for (const [q, id] of G) if (t >= q - 1e-6 && !F.faits.has(id)) {{ F.faits.add(id); s.getElementById(id).dispatchEvent(new MouseEvent('click', {{bubbles: true}})); s.getBoundingClientRect(); note(q); }}
F.queue ||= [...q.children].find(e => e.getAttribute('d')?.startsWith('M248 484')); const calme = t > {OEIL - .35} && t < {CLOS + .1} ? 0 : 1; F.queue.setAttribute('transform', `rotate(${{(3 * calme * Math.sin(t * 2.6)).toFixed(3)}} 248 484)`);
F.yeux ||= [...q.children].find(e => e.getAttribute('d')?.startsWith('M213 431')); F.fermes ||= F.yeux.getAttribute('d'); const ouvert = t >= {OEIL} && t < {CLOS}; F.yeux.setAttribute('d', ouvert ? F.fermes.replace('M229 431q3-4 6 0', '') : F.fermes);
if (!F.oeil) {{ F.oeil = document.createElementNS('http://www.w3.org/2000/svg', 'g'); F.oeil.innerHTML = '<circle cx="232" cy="430" r="3" fill="#6b513c"/><circle cx="233" cy="429" r=".9" fill="#fff"/>'; q.append(F.oeil); }} const e = Math.min(1, Math.max(0, (t - {OEIL}) / .12)), suit = Math.max(-1, Math.min(1, (B[Math.round(u * (B.length - 1))][0] - 240) / 60)); F.oeil.setAttribute('transform', `translate(${{(232 + 1.5 * suit * (t < 33.9)).toFixed(2)}} 430) scale(1.15 ${{(1.15 * e).toFixed(3)}}) translate(-232 -430)`); F.oeil.style.display = ouvert ? '' : 'none';
if (!F.tigre) {{ F.porte = document.createElementNS('http://www.w3.org/2000/svg', 'g'); F.porte.innerHTML = `{CHATIERE}`; q.parentNode.insertBefore(F.porte, q); F.tigre = document.createElementNS('http://www.w3.org/2000/svg', 'g'); F.tigre.innerHTML = `{TIGRE}`; s.append(F.tigre); }}
{{ const [x, y, r] = B[Math.round(u * (B.length - 1))], bat = Math.round(t * 25) % 2; F.tigre.setAttribute('transform', `translate(${{x}} ${{y}}) rotate(${{r}}) scale(1.25)`); F.tigre.style.display = t < 10 ? 'none' : ''; F.tigre.children[0].setAttribute('transform', bat ? 'rotate(16)' : 'rotate(-12)'); }}
{{ const p = t < 10 ? t - 1.9 : t - 34.2, o = p < 0 ? 0 : 26 * Math.exp(-p * 1.1) * Math.sin(p * 7.5); F.porte.querySelector('.battant').setAttribute('transform', `translate(287 303) skewX(${{(o * .35).toFixed(2)}}) scale(1 ${{(1 - Math.abs(o) / 90).toFixed(3)}}) translate(-287 -303)`); }}
for (const [a, q] of F.depart) a.currentTime = (t - q) * 1000 * (/^(vole|ailes)$/.test(a.animationName) ? 2.6 : 1);"""
    return {"nom": nom, "debut": a, "s": n / IPS, "de": suit(RETOUR, 53), "cadres": [suit(RETOUR, 53)] * n, "modes": {"avion": False, "chaleur": False}, "couche": "moustiques-jardin", "h": 14, "css": DESSIN, "chaque": code}


def plan(nom, T, a, b, **q):
    n = round((b - a) * IPS); C = [suit(T, a + i / IPS) for i in range(n)]; q["chaque"] = NET + q.get("chaque", ""); q |= {"heures": [round(q["heures"](a + i / IPS), 4) for i in range(n)]} if "heures" in q else {}; return {"nom": nom, "debut": a, "s": n / IPS, "de": C[0], "cadres": C, "modes": {"avion": False, "chaleur": False}, "css": CACHES, **q}


def detoure(nom, couche, fond, css): return {"nom": nom, "s": .04, "de": suit(RETOUR, 53), "couche": couche, "h": 14, "png": True, "css": css + "#bouchon,#moustiques{z-index:70!important}" + f"body::before{{content:'';position:fixed;inset:0;z-index:50;background:{fond}}}"}


annees = f"const t = 25.0 + u * {(round(6.0 * IPS) - 1) / IPS}, A = {json.dumps(ANNEES)}; window.curseur('#moustiques .annee input', A.filter(a => t >= a[0] - 1e-6).at(-1)[1]);"
VERRES = CACHES.replace("#bouchon,", "") + "#bouchon{visibility:hidden!important} #bouchon .verres{visibility:visible!important;position:fixed!important;left:60px;top:120px;width:1800px;margin:0!important;gap:0!important;z-index:60} #bouchon .verre{border-color:transparent!important;background:none!important;box-shadow:none!important;opacity:1!important} #bouchon .verre>:not(svg){display:none!important} #bouchon .verre svg{width:560px!important;height:672px!important}"
CHAT = DESSIN + " .jardin svg *{visibility:hidden} .jardin svg :is(#chat,#chat *,clipPath *){visibility:visible}"
VOIT = "const s = document.querySelector('.jardin svg'); s.setAttribute('viewBox', '138 398 178 100.1'); s.setAttribute('preserveAspectRatio', 'xMidYMid slice'); s.querySelector('#chat ellipse').style.visibility = 'hidden';"
PLANS = [
    jardin("A_sieste", CADRE_A, 0, 4.4),
    plan("B_aube", MONTEE, 3.8, 10.4, h=[6.35, 14.2], heures=lambda t: 6.35 + 7.85 * (max(0, t - 3.9) / 6.5) ** 1.8, avant=HORLOGE + GLISSE % (json.dumps(suit(MONTEE, 4.0)), json.dumps(suit(MONTEE, 9.0)))),
    plan("C_ombre", MONTEE, 8.8, 14.8, couche="ilots-ombre", h=14),
    plan("D_calcul", MONTEE, 13.0, 19.8, couche="ilots-apres-20260729-calcul", h=14),
    plan("D_mesure", MONTEE, 15.8, 19.8, couche="ilots-apres-20260729-mesure", h=14),
    plan("E_soir", MONTEE, 19.0, 22.6, h=[20.6, 22.8], heures=lambda t: 20.6 + 1.7 * min(1, max(0, (t - 19.5) / 1.3)) + .5 * max(0, (t - 20.8) / 1.8), avant=HORLOGE + "S.etat.metropole?.limites?.montre(false);"),
    plan("E_nuit", MONTEE, 21.0, 26.0, couche="ilots-nuit-calcul", h=4.8),
    plan("F_annees", MONTEE, 25.0, 31.0, couche="moustiques-carte-2018", h=4.8, vite=2, chaque=annees, css=CACHES + "#moustiques{visibility:hidden!important}"),
    jardin("G_jardin", CADRE_G, 30.0, 40.0),
    plan("H_loire", RETOUR, 39.0, 46.8, h=20.8),
    plan("I_air", RETOUR, 45.2, 49.8, couche="air-no2-FR23188", h=20.8),
    plan("J_monte", RETOUR, 48.8, 51.2, h=20.5),
    plan("J_faits", RETOUR, 50.2, 54.0, couche="delinquance-cambriolages-2025", h=21.6),
    plan("K_retour", RETOUR, 53.0, 59.6, h=[5.95, 6.75], heures=lambda t: 5.95 + .8 * ((t - 53.0) / 6.6) ** .9, avant=HORLOGE)]
# Les dessins à découper : les verres et le chat, sur blanc puis sur noir (la transparence s'en déduit).
DETOURES = [detoure("V_blanc", "bouchon-20221011-roche", "#fff", VERRES), detoure("X_blanc", "moustiques-jardin", "#fff", CHAT), detoure("V_noir", "bouchon-20221011-roche", "#000", VERRES), detoure("X_noir", "moustiques-jardin", "#000", CHAT)]
for p in DETOURES:
    if p["nom"][0] == "X": p["chaque"] = VOIT

if __name__ == "__main__":
    json.dump(PLANS + DETOURES, open(os.path.join(ICI, "film_vivre.json"), "w"), ensure_ascii=False, separators=(",", ":")); print(sum(round(p["s"] * IPS) for p in PLANS), "images,", *(f"{p['nom']} {p['s']:g}" for p in PLANS))
