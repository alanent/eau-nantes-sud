"""Chantier « signaux » : panneaux routiers, ralentisseurs, portiques de signalisation, poteaux électriques et de téléphone, postes et armoires électriques.
    .venv/bin/python -I app/scripts/ajouts/signaux.py      écrit app/site/jumeau/couches/ajouts/signaux.json

Lu : OpenStreetMap (data/jumeau/brut/mobilier/osm.json et osm_ajouts.json, ou les paquets osm_ajouts_<i>.json si le fichier réuni manque),
     les axes des rues de la BD TOPO de l'IGN (data/jumeau/brut/routes.geojson : direction, largeur de chaussée, ponts et tunnels, sens uniques, carrefours),
     le sol et les points hors sol du LiDAR HD (commun.py).

Ce qui est mesuré, ce qui est supposé (le fichier le dit objet par objet, par un code) :
- panneaux `p` : [x, y, sol, cap°, sens, place, taille, [formes], code].
    Un stop ou un cédez-le-passage d'OpenStreetMap est un point SUR la rue : le panneau est posé au bord droit de la chaussée (demi-largeur de la BD TOPO + 0,7 m),
    reculé le long de sa rue tant qu'il tombe sur la chaussée de la rue croisée ou à moins de 1,6 m de l'axe d'une voie de tram (un tram, large de 2,4 m, le toucherait), ou poussé à droite quand sa voie longe une chaussée plus large (voir au_bord()),
    place = 0 largeur de la BD TOPO, 2 largeur supposée (5 m), 1 place d'OpenStreetMap gardée telle quelle (panneau relevé hors de la chaussée).
    sens = 2 étiquette `direction` d'OpenStreetMap (degrés, ou forward/backward avec le tracé de la rue), 3 sens unique de la rue, 1 supposé (face aux véhicules qui vont vers le carrefour
    le plus proche, ou qui longent ce bord de la rue), 0 inconnu (posé dans l'axe de la rue, côté arbitraire). Tailles et hauteur du mât : gamme courante, supposées.
- ralentisseurs `r` : [x, y, sol, cap°, genre, longueur, largeur, hauteur, pente en long ‰, pente en travers ‰, source]. source : bit 1 longueur du tracé d'OpenStreetMap (un tracé de traversée piétonne surélevée, lui, coupe la rue : il ne donne que la place et le sens),
    bit 2 largeur de chaussée de la BD TOPO, bit 8 largeur écrite dans OpenStreetMap, bit 4 direction de la rue connue ; le reste est une forme type. La hauteur (5 à 12 cm) est toujours supposée.
    bit 16 : le début du tracé (côté -x) rejoint un autre plateau dessiné, bit 32 : la fin (côté +x) ; de ce côté-là il n'y a ni rampe ni triangles blancs (carrefour surélevé, plateaux bout à bout).
    Le sol et les deux pentes sont ceux du plan qui suit au mieux le sol du LiDAR sous le ralentisseur (moindres carrés).
- portiques `g` : [x1, y1, sol1, x2, y2, sol2, hauteur, source] (source 1 LiDAR). Un portique que le LiDAR ne voit pas n'est pas dessiné : rien ne prouve qu'il existe.
- poteaux `e` : [x, y, sol, cap°, hauteur, source, genre, matière, lampe] (source 2 étiquette, 1 LiDAR, 0 supposée ; genre 0 électricité, 1 téléphone, 2 pylône, 3 ligne non précisée).
    Hauteur au LiDAR : le plus haut point à moins de 0,7 m de la place d'OpenStreetMap, s'il y en a au moins trois au-dessus de 4 m, sans point de bâtiment ni rien de plus haut autour (voir fut()).
- armoires `a` : [x, y, sol, cap°, long, large, haut, source hauteur, source emprise, genre, teinte, nom] (emprise 1 contour d'OpenStreetMap, 2 boîte vue au LiDAR ; genre 0 poste, 1 transformateur).
    Un nœud n'est dessiné que si le LiDAR voit une boîte à cet endroit (voir boite()) : sa place, son emprise, son sens et sa hauteur sont alors ceux de cette boîte. Les autres nœuds sont écartés
    (poste dans un immeuble, enterré, ou place approximative : le LiDAR voit le sol nu ou autre chose qu'une boîte).

Écartés : hors des carrés livrés, à l'intérieur ou dans un bâtiment de la carte, sur un pont ou en tunnel, doubles, feux (déjà dessinés), pylônes déjà dessinés (ponts.json),
poteaux à moins de 2,5 m d'un mât d'éclairage que la page dessine déjà (data/jumeau/ile/ile/luminaires.json), balises (codes J : ce ne sont pas des panneaux),
écluses relevées comme un tronçon de rue (rue étroite : aucune bordure à inventer), panneaux portés par un tracé (la règle vaut pour toute la rue : pas de place connue),
panneaux solaires de toit, enceintes de grands postes.

Ce que les autres chantiers doivent savoir : « signaux » garde tout ce qui porte power=substation, power=transformer ou power=generator (même avec man_made=street_cabinet : « rue » les écarte),
power=pole, power=tower et man_made=utility_pole (même avec highway=street_lamp), traffic_sign=*, highway=stop, give_way et speed_camera, traffic_calming=*, man_made=gantry."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import collections, glob, math, re
import shapely

# ---------------------------------------------------------------- les relevés
FICHIERS = ["osm.json"] + (["osm_ajouts.json"] if os.path.exists(BRUT + "osm_ajouts.json") else sorted(os.path.basename(f) for f in glob.glob(BRUT + "osm_ajouts_*.json")))
E, vus = [], set()
for f in FICHIERS:
    for e in osm(f):
        if (e["type"], e["id"]) not in vus: vus.add((e["type"], e["id"])); E.append(e)
print("relevés lus :", ", ".join(FICHIERS), "·", len(E), "éléments")
B = collections.Counter()          # le bilan : ce qui est écarté, et pourquoi


def dehors(e, p, quoi):
    """Vrai (et compté) si l'élément ne doit pas être dessiné : hors carrés, à l'intérieur, sous terre."""
    t = e["tags"]
    if p is None or carre(*p) is None: B[quoi + " : hors des carrés livrés"] += 1; return True
    if t.get("indoor") in ("yes", "room") or t.get("location") in ("indoor", "underground", "roof") or str(t.get("level", "0")).strip() not in ("0", "") or (t.get("layer", "0") not in ("0", "")) or t.get("bridge") not in (None, "no") or t.get("tunnel") not in (None, "no"):
        B[quoi + " : à l'intérieur, sous terre, sur un toit ou sur un pont"] += 1; return True
    return False


# ---------------------------------------------------------------- les rues : axes de la BD TOPO, tracés d'OpenStreetMap
ROUTES = {"Route à 1 chaussée", "Route à 2 chaussées", "Rond-point", "Bretelle", "Type autoroutier", "Route empierrée"}
x0 = min(CADRES[n][0] for n in LIVRES) - 60; y0 = min(CADRES[n][1] for n in LIVRES) - 60; x1 = max(CADRES[n][2] for n in LIVRES) + 60; y1 = max(CADRES[n][3] for n in LIVRES) + 60
RL, RP, bouts = [], [], collections.Counter()
for f in json.load(open("data/jumeau/brut/routes.geojson"))["features"]:
    q = f["properties"]
    if q["nature"] not in ROUTES or q.get("etat_de_l_objet") not in (None, "En service"): continue
    c = np.array(f["geometry"]["coordinates"], float)[:, :2]
    if c[:, 0].max() < x0 or c[:, 0].min() > x1 or c[:, 1].max() < y0 or c[:, 1].min() > y1 or len(c) < 2: continue
    c = c - O; RL.append(shapely.LineString(c)); RP.append((str(q["position_par_rapport_au_sol"]), q.get("largeur_de_chaussee"), q.get("sens_de_circulation")))
    for b in (c[0], c[-1]): bouts[(round(b[0], 1), round(b[1], 1))] += 1
RL = np.array(RL); RA = shapely.STRtree(RL); CARREFOURS = np.array([k for k, n in bouts.items() if n >= 3])
RDEMI = np.array([float(l) / 2 if l and pos == "0" else 0. for pos, l, _ in RP])          # demi-largeur des chaussées au sol (0 : largeur inconnue, pont ou tunnel)


def sur_chaussee(q, marge=.3):
    """Vrai si le point est sur une chaussée de la BD TOPO, ou à moins de `marge` de son bord."""
    P = shapely.Point(q[0], q[1]); I = RA.query(P.buffer(8.))
    return bool(len(I)) and bool(((RDEMI[I] > 0) & (shapely.distance(RL[I], P) < RDEMI[I] + marge)).any())
print(f"rues de la BD TOPO : {len(RL)} tronçons, {len(CARREFOURS)} carrefours")


def rue(x, y, rmax=10.):
    """La rue la plus proche : (distance, pied sur l'axe, direction unitaire de l'axe, position par rapport au sol, largeur ou None, sens de circulation), ou None."""
    p = shapely.Point(x, y); I = RA.query(p.buffer(rmax))
    if not len(I): return None
    d = shapely.distance(RL[I], p); k = int(np.argmin(d))
    if d[k] > rmax: return None
    l = RL[I[k]]; s = l.project(p); a = l.interpolate(max(0., s - .7)); b = l.interpolate(min(l.length, s + .7)); t = np.array([b.x - a.x, b.y - a.y]); t = t / (np.linalg.norm(t) or 1.); pied = l.interpolate(s)
    pos, larg, sens = RP[I[k]]; return float(d[k]), np.array([pied.x, pied.y]), t, pos, (float(larg) if larg else None), sens


def vers_carrefour(p, t):
    """+1 ou -1 : le sens de l'axe t qui mène au carrefour le plus proche (moins de 40 m, à peu près dans l'axe) ; 0 si on ne peut pas le dire."""
    d = CARREFOURS - p; r = np.hypot(d[:, 0], d[:, 1])
    for k in np.argsort(r)[:3]:
        if r[k] > 40: break
        if r[k] < .5: continue
        c = float(d[k] @ t) / r[k]
        if abs(c) > .6: return 1 if c > 0 else -1
    return 0


VOIES = [e for e in E if e["type"] == "way" and "highway" in e["tags"] and e.get("geometry")]; NOEUD = collections.defaultdict(list)
for i, e in enumerate(VOIES):
    for j, q in enumerate(e["geometry"]): NOEUD[(round(q["lon"], 7), round(q["lat"], 7))].append((i, j))
print("rues d'OpenStreetMap présentes dans les relevés :", len(VOIES))


def voie_osm(e):
    """Pour un nœud : (direction unitaire du tracé d'OpenStreetMap qui le porte, étiquettes du tracé), ou None si le tracé n'est pas dans les relevés ou si deux tracés se contredisent."""
    L = NOEUD.get((round(e["lon"], 7), round(e["lat"], 7)))
    if not L: return None
    T = []
    for i, j in L:
        g = VOIES[i]["geometry"]; a = g[max(0, j - 1)]; b = g[min(len(g) - 1, j + 1)]; pa = np.array(xy(a["lon"], a["lat"])); pb = np.array(xy(b["lon"], b["lat"])); t = pb - pa; n = np.linalg.norm(t)
        if n > .1: T.append((t / n, VOIES[i]["tags"]))
    if not T or any(float(T[0][0] @ t) < .5 for t, _ in T[1:]): return None
    return T[0]


CARD = {"N": 0, "NNE": 22, "NE": 45, "ENE": 67, "E": 90, "ESE": 112, "SE": 135, "SSE": 157, "S": 180, "SSW": 202, "SW": 225, "WSW": 247, "W": 270, "WNW": 292, "NW": 315, "NNW": 337}


def azimut(v):
    """Une étiquette direction en degrés ou en points cardinaux -> angle en degrés depuis le nord, ou None."""
    if v is None: return None
    v = str(v).strip()
    if v.upper() in CARD: return float(CARD[v.upper()])
    try: return float(v) % 360
    except ValueError: return None


# ---------------------------------------------------------------- 1. les panneaux
# formes : 0 octogone rouge (stop), 1 triangle pointe en bas (cédez), 2 triangle de danger, 3 disque blanc bordé de rouge, 4 disque rouge à barre blanche, 5 disque bleu,
# 6 disque bleu bordé de rouge, 7 carré bleu, 8 losange jaune, 9 panonceau, 10 rectangle blanc bordé de rouge, 11 caisson à messages variables, 12 rectangle blanc, 13 radar
def formes(code):
    out, noms, fr = [], [], False
    for c in re.split(r"[;,]", code or ""):
        c = re.sub(r"\[.*?\]", "", c).strip()
        if not c: continue
        if c.upper().startswith("FR:"): fr = True
        elif fr and re.match(r"[A-Za-z]{1,2}\d", c): c = "FR:" + c          # « FR:B14,M9z » : le préfixe vaut pour toute la liste
        u = c[3:].upper() if c.upper().startswith("FR:") else c.upper()
        if c in ("city_limit",) or u.startswith(("EB10", "EB20")): k = 10
        elif c == "variable_message": k = 11
        elif c == "stop" or u.startswith("AB4"): k = 0
        elif c == "give_way" or u.startswith("AB3"): k = 1
        elif u.startswith(("AB6", "AB7")): k = 8
        elif c.upper().startswith("FR:") and re.match(r"A(B)?\d", u): k = 2
        elif c.upper().startswith("FR:") and re.match(r"B1([A-Z]?)$", u): k = 4
        elif c.upper().startswith("FR:") and u.startswith("B6"): k = 6
        elif c.upper().startswith("FR:") and re.match(r"B(2[1-9]|4\d)", u): k = 5
        elif c.upper().startswith("FR:") and re.match(r"B5[2-5]", u): k = 7
        elif c.upper().startswith("FR:") and re.match(r"B(30|5[01])", u): k = 12
        elif c == "maxspeed" or (c.upper().startswith("FR:") and u.startswith("B")): k = 3
        elif c.upper().startswith("FR:") and u.startswith("C"): k = 7
        elif c.upper().startswith("FR:") and u.startswith("M"): k = 9
        elif c.upper().startswith("FR:") and u.startswith("R"): continue          # un feu : déjà dessiné
        elif c.upper().startswith("FR:") and u.startswith("J"): continue          # une balise (J14a : tête d'îlot) : ce n'est pas un panneau sur mât
        else: k = 12
        out.append(k); noms.append(c[3:] if c.upper().startswith("FR:") else {"city_limit": "", "variable_message": "", "yes": "", "stop": "", "give_way": "", "maxspeed": ""}.get(c, c))
    return out, " ; ".join(n for n in noms if n)


TRAM = shapely.union_all([shapely.LineString(trace(e)) for e in E if e["type"] == "way" and e["tags"].get("railway") == "tram" and len(e.get("geometry") or []) > 1]); shapely.prepare(TRAM); GABARIT = 1.6      # demi-largeur d'un tram (1,2 m) et d'un panneau (0,35 m)
sur_voie = lambda q: bool(shapely.dwithin(TRAM, shapely.Point(q[0], q[1]), GABARIT))


def au_bord(p, d, W):
    """La place du panneau au bord droit de la chaussée, pour qui roule dans le sens d, et le recul : (place, mètres) ; None si tout est dans un bâtiment ou hors carrés.
    Près d'un carrefour, ce bord tombe sur la chaussée de la rue croisée : le panneau recule alors le long de sa rue (vers d'où l'on vient), par pas de 50 cm et de 12 m au plus, jusqu'à en sortir.
    Jamais dans le gabarit d'un tram."""
    n = np.array([d[1], -d[0]])
    for k in (W / 2 + .7, W / 2 + .3):
        for rec in np.arange(0., 12.1, .5):
            q = p + n * k - d * rec
            if carre(*q) is not None and not dans_bati(q[0], q[1], .25) and not sur_chaussee(q) and not sur_voie(q): return q, float(rec)
    for k in W / 2 + .7 + np.arange(.5, 10.1, .5):          # la voie longe une chaussée plus large (piste cyclable, voie de bus, contre-allée) : le panneau va au bord droit de l'ensemble
        q = p + n * k
        if carre(*q) is not None and not dans_bati(q[0], q[1], .25) and not sur_chaussee(q) and not sur_voie(q): return q, -2.
    for k in (W / 2 + .7, W / 2 + .3, W / 2):          # rien de libre (place, carrefour très large) : le bord, comme il vient
        q = p + n * k
        if carre(*q) is not None and not dans_bati(q[0], q[1], .25) and not sur_voie(q): return q, -1.
    return None


PAN, accord, recul = [], collections.Counter(), collections.Counter()
for e in E:
    t = e["tags"]; hw = t.get("highway"); ts = t.get("traffic_sign")
    if not (ts or hw in ("stop", "give_way", "speed_camera")): continue
    if e["type"] != "node":
        if ts: B["panneaux : portés par un tracé (la règle vaut pour la rue, pas de place connue)"] += 1
        continue
    if hw == "traffic_signals" or t.get("crossing") == "traffic_signals": B["panneaux : sur un feu tricolore (déjà dessiné)"] += 1; continue
    p = place(e)
    if dehors(e, p, "panneaux"): continue
    p = np.array(p); F, code = formes(ts)
    if hw == "stop" and 0 not in F and 1 not in F: F, code = [0] + F, ("AB4" + (" ; " + code if code else ""))
    if hw == "give_way" and 1 not in F and 0 not in F: F, code = [1] + F, ("AB3a" + (" ; " + code if code else ""))
    if hw == "speed_camera": F, code = [13], ""
    if not F: B["panneaux : code de feu seul (déjà dessiné) ou de balise seule (pas un panneau)"] += 1; continue
    r = rue(*p, rmax=12.); vo = voie_osm(e); petit = bool(vo and vo[1].get("highway") in ("cycleway", "footway", "path", "pedestrian"))
    if vo and (vo[1].get("bridge") not in (None, "no") or vo[1].get("tunnel") not in (None, "no") or vo[1].get("layer", "0") not in ("0", "")): B["panneaux : sur un pont ou en tunnel"] += 1; continue
    if not vo and r and r[3] != "0" and r[0] < 4: B["panneaux : sur un pont ou en tunnel"] += 1; continue
    az = azimut(t.get("direction") or t.get("traffic_sign:direction")); dr = (t.get("direction") or t.get("traffic_sign:direction") or "").strip().lower()
    W = None; larg = 2
    if petit:
        try: W = float(str(vo[1].get("width")).replace(",", "."))
        except (TypeError, ValueError): W = 2.
    elif r and r[4]: W, larg = min(14., max(2.5, r[4])), 0
    else: W = 5.
    sur_rue = hw in ("stop", "give_way") or vo is not None or (r is not None and r[0] < max(1., W / 2 - .2))
    if sur_rue:
        axe = vo[0] if vo else (r[2] if r else None)
        if axe is None: B["panneaux : pas de rue connue pour les placer"] += 1; continue
        sens, d = 0, None
        if vo and dr in ("forward", "backward"): d, sens = (axe if dr == "forward" else -axe), 2
        elif vo and vo[1].get("oneway") in ("yes", "1", "true"): d, sens = axe, 3
        elif vo and vo[1].get("oneway") == "-1": d, sens = -axe, 3
        elif not vo and r and r[5] in ("Sens direct", "Sens inverse") and r[0] < 4: d, sens = (r[2] if r[5] == "Sens direct" else -r[2]), 3
        c = vers_carrefour(p, axe)
        if d is not None and c: accord["carrefour d'accord avec le sens connu" if float(d @ axe) * c > 0 else "carrefour en désaccord avec le sens connu"] += 1
        if d is None and az is not None: d, sens = -np.array([math.sin(math.radians(az)), math.cos(math.radians(az))]), 2          # la face regarde vers az : on roule à l'opposé
        if d is None and c: d, sens = axe * c, 1
        if d is None: d, sens = axe, 0
        base = r[1] if (r and larg == 0 and r[0] < 3 and abs(float(axe @ r[2])) > .9) else p          # la largeur est celle de la BD TOPO : on la compte depuis l'axe de la BD TOPO, pas depuis le tracé d'OpenStreetMap
        q = au_bord(base, d, W)
        if q is None: B["panneaux : le bord de la chaussée tombe dans un bâtiment ou sur une voie de tram"] += 1; continue
        q, rec = q; recul["restés sur une chaussée (aucune place libre)" if rec == -1 else "poussés à droite jusqu'au bord de la chaussée voisine" if rec == -2 else "au bord, sans recul" if rec == 0 else "reculés de 0,5 à 3 m" if rec <= 3 else "reculés de 3,5 à 12 m"] += 1
        cap = math.degrees(math.atan2(-d[1], -d[0])); pl = larg
    else:
        q = p; pl = 1
        if dans_bati(q[0], q[1], .15): B["panneaux : dans un bâtiment"] += 1; continue
        if sur_voie(q): B["panneaux : relevés sur une voie de tram (place approximative)"] += 1; continue
        if az is not None: cap, sens = 90. - az, 2
        elif r:
            n = p - r[1]; n = n / (np.linalg.norm(n) or 1.); d = np.array([-n[1], n[0]]); d = d if abs(float(d @ r[2])) > .3 else r[2]; cap, sens = math.degrees(math.atan2(-d[1], -d[0])), 1
        else: cap, sens = 0., 0
    PAN.append([round(float(q[0]), 1), round(float(q[1]), 1), 0, int(round(cap)) % 360, sens, pl, .6 if petit else 1, F, code])
garde = []
for q in sorted(PAN, key=lambda q: q[4] != 2):          # doubles : deux panneaux de même forme à moins de 1,5 m ; deux panneaux à messages à moins de 12 m (le même caisson relevé deux fois : on garde celui dont le sens est relevé)
    if any(q[7][0] == o[7][0] and ((abs(q[0] - o[0]) < 1.5 and abs(q[1] - o[1]) < 1.5) or (q[7][0] == 11 and math.hypot(q[0] - o[0], q[1] - o[1]) < 12)) for o in garde): B["panneaux : doubles"] += 1; continue
    garde.append(q)
PAN = garde
for q, z in zip(PAN, sol([q[0] for q in PAN], [q[1] for q in PAN])): q[2] = round(float(z), 2)
PAN = [q for q in PAN if np.isfinite(q[2])]

# ---------------------------------------------------------------- 2. les ralentisseurs
# genres : 0 bosse courte (bump), 1 dos d'âne (hump), 2 plateau (table), 3 coussins (cushion), 4 îlot central (island), 5 écluse (choker), 6 chicane, 7 ralentisseur sans précision
GENRE = {"bump": 0, "mini_bumps": 0, "rumble_strip": 0, "hump": 1, "table": 2, "choked_table": 2, "table;choker": 2, "cushion": 3, "island": 4, "choker": 5, "chicane": 6, "yes": 7}
TYPE = {0: (.6, .06), 1: (4., .10), 2: (6., .10), 3: (3., .07), 4: (5., .12), 5: (5., .12), 6: (9., .12), 7: (4., .10)}          # longueur et hauteur types
def plan(p, axe, L, W):
    """Le plan qui suit au mieux le sol du LiDAR sous un ralentisseur : (altitude au centre, pente en long, pente en travers), ou None. Moindres carrés, refaits sans les points à plus de 12 cm (bordures)."""
    n = np.array([axe[1], -axe[0]]); U, V = np.meshgrid(np.linspace(-L / 2, L / 2, max(3, int(L / 1.5) + 1)), np.linspace(-W * .35, W * .35, 3)); U, V = U.ravel(), V.ravel(); q = p + U[:, None] * axe + V[:, None] * n
    z = sol(q[:, 0], q[:, 1]); ok = np.isfinite(z)
    if ok.sum() < 5: return None
    for _ in range(2):
        c = np.linalg.lstsq(np.c_[np.ones(ok.sum()), U[ok], V[ok]], z[ok], rcond=None)[0]; res = np.abs(z - (c[0] + c[1] * U + c[2] * V)); bon = np.isfinite(z) & (res < .12)
        if bon.sum() < 5 or bon.sum() == ok.sum(): break
        ok = bon
    return float(c[0]), float(np.clip(c[1], -.12, .12)), float(np.clip(c[2], -.06, .06))


cle = lambda q: (round(q["lon"], 7), round(q["lat"], 7)); RAL = []
for e in E:
    v = e["tags"].get("traffic_calming")
    if v is None: continue
    if v not in GENRE: B[f"ralentisseurs : genre non dessiné ({v})"] += 1; continue
    g = GENRE[v]; pts = trace(e); lien = None          # lien : pour un tracé de rue, ses deux bouts et tous ses nœuds (pour savoir quels plateaux se touchent)
    if not len(pts): continue
    if e["type"] == "way" and g in (4, 5, 6): B["ralentisseurs : écluses, îlots et chicanes relevés comme un tronçon de rue (rue étroite sur toute sa longueur : aucune bordure à inventer)"] += 1; continue
    if e["type"] == "way" and ferme(e):
        rec = shapely.Polygon(pts).minimum_rotated_rectangle; c = np.array(rec.exterior.coords)[:4]; p = c.mean(0); a, b = c[1] - c[0], c[2] - c[1]; (lo, la) = (a, b) if np.linalg.norm(a) >= np.linalg.norm(b) else (b, a); r = rue(*p, rmax=12.)
        axe = r[2] if r else lo / np.linalg.norm(lo); (lo, la) = (lo, la) if abs(float(lo @ axe)) >= abs(float(la @ axe)) else (la, lo); L, W, src = float(np.linalg.norm(lo)), float(np.linalg.norm(la)), 1 | 2 | 4; axe = lo / np.linalg.norm(lo)
    elif e["type"] == "way":
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]; L = float(s[-1]); p = np.array([np.interp(L / 2, s, pts[:, 0]), np.interp(L / 2, s, pts[:, 1])]); axe = pts[-1] - pts[0]; axe = axe / (np.linalg.norm(axe) or 1.); r = rue(*p, rmax=12.); src = 1 | 4
        try: W, src = float(str(e["tags"].get("width")).replace(",", ".")), src | 8
        except (TypeError, ValueError): W = None
        if W is None and r and r[4]: W, src = min(14., max(2.5, r[4])), src | 2
        if W is None: W = 5.
        if e["tags"].get("highway") in ("footway", "path", "pedestrian") or e["tags"].get("footway") == "crossing":          # un passage piéton surélevé : le tracé traverse la rue, sa longueur est la largeur à couvrir
            if L < 2.5 or L > 16: B["ralentisseurs : traversées piétonnes de moins de 2,5 m ou de plus de 16 m (emprise douteuse)"] += 1; continue
            W, L, axe, src = (W if src & 2 else round(L, 1)), TYPE[g][0], np.array([-axe[1], axe[0]]), 4 | (2 if src & 2 else 8)          # largeur : celle de la chaussée (BD TOPO) si elle est connue, car le tracé déborde sur les trottoirs
        else: G_ = [q for q in e["geometry"] if q]; lien = (cle(G_[0]), cle(G_[-1]), {cle(q) for q in G_})
    else:
        p = np.array(place(e)); r = rue(*p, rmax=10.); vo = voie_osm(e); axe = r[2] if r else (vo[0] if vo else None); L = TYPE[g][0]; src = 0
        if vo and (vo[1].get("bridge") not in (None, "no") or vo[1].get("tunnel") not in (None, "no")): B["ralentisseurs : sur un pont ou en tunnel"] += 1; continue
        if r and r[4]: W, src = min(14., max(2.5, r[4])), 2
        elif vo and vo[1].get("highway") in ("cycleway", "path", "footway"): W = 2.
        else: W = 5.
        if axe is None: axe = np.array([1., 0.])
        else:
            src |= 4
            if r and r[0] < 3: p = r[1]          # recentré sur l'axe de la chaussée
    if dehors(e, tuple(p), "ralentisseurs"): continue
    if r and r[3] != "0" and r[0] < 4: B["ralentisseurs : sur un pont ou en tunnel"] += 1; continue
    if L > 30: B["ralentisseurs : plateau de plus de 30 m (trop long pour une forme simple)"] += 1; continue
    if dans_bati(p[0], p[1], 0): B["ralentisseurs : dans un bâtiment"] += 1; continue
    L = max(L, TYPE[g][0] if g in (0, 1) else 2.); h = TYPE[g][1]
    RAL.append([round(float(p[0]), 1), round(float(p[1]), 1), 0., int(round(math.degrees(math.atan2(axe[1], axe[0])))) % 360, g, round(L, 1), round(W, 1), h, 0, 0, src, lien])
def coins_batis(q):
    """Vrai si un bord du ralentisseur entre dans un bâtiment de la carte."""
    a = math.radians(q[3]); ax = np.array([math.cos(a), math.sin(a)]); n = np.array([ax[1], -ax[0]]); c = np.array(q[:2])
    return any(dans_bati(*(c + ax * u * q[5] / 2 + n * v * q[6] / 2), 0) for u in (-1, 0, 1) for v in (-1, 1))


garde = []
for q in sorted(RAL, key=lambda q: (-(q[10] & 1), -(q[10] & 8))):          # un tracé l'emporte sur un nœud ; deux ralentisseurs ne se chevauchent pas
    while coins_batis(q) and q[6] > 2.5: q[6], q[10] = round(q[6] - .5, 1), q[10] & ~10          # rue plus étroite que ne le dit la BD TOPO : on resserre, et la largeur devient supposée
    if coins_batis(q): B["ralentisseurs : dans un bâtiment"] += 1; continue
    double = False
    for o in garde:
        if q[11] and o[11] and q[11][2] & o[11][2]: continue          # deux tracés qui partagent un nœud : les branches d'un carrefour surélevé, ou deux plateaux bout à bout
        a = math.radians(o[3]); ax = np.array([math.cos(a), math.sin(a)]); dd = np.array([q[0] - o[0], q[1] - o[1]]); u, v = abs(float(dd @ ax)), abs(float(dd @ np.array([ax[1], -ax[0]]))); par = abs(math.cos(math.radians(q[3] - o[3]))) > .7
        if not par:          # deux rues qui se croisent : chacune garde son ralentisseur, sauf s'ils sont au même point
            if math.hypot(*dd) < 2.5: double = True; break
            continue
        if u >= (q[5] + o[5]) / 2 + (-.5 if q[10] & o[10] & 1 else .3) or v >= (q[6] + o[6]) / 2: continue          # deux tracés bout à bout se suivent : ce ne sont pas des doubles
        if v < 2.5: double = True; break
        for w in (q, o): w[6], w[10] = round(min(w[6], v - .2), 1), w[10] & ~10          # deux voies côte à côte, chacune son ralentisseur : chacun garde sa moitié
    if double: B["ralentisseurs : doubles (même voie, emprises qui se chevauchent)"] += 1; continue
    garde.append(q)
RAL = []
for q in garde:          # les bouts qui touchent un autre plateau dessiné n'ont pas de rampe ; puis le sol et les pentes
    if q[11]:
        for bit, b in ((16, q[11][0]), (32, q[11][1])):
            if any(o is not q and o[11] and b in o[11][2] for o in garde): q[10] |= bit
    a = math.radians(q[3]); c = plan(np.array(q[:2]), np.array([math.cos(a), math.sin(a)]), q[5], q[6])
    if c is None: B["ralentisseurs : sol inconnu"] += 1; continue
    q[2], q[8], q[9] = round(c[0], 2), int(round(c[1] * 1000)), int(round(c[2] * 1000)); RAL.append(q[:11])

# ---------------------------------------------------------------- 3. les portiques
POR = []
for e in E:
    if e["tags"].get("man_made") != "gantry": continue
    pts = trace(e)
    if len(pts) < 2 or dehors(e, place(e), "portiques"): continue
    a, b = pts[0], pts[-1]; m = (a + b) / 2; r = rue(*m, rmax=12.)
    if r and r[3] != "0" and r[0] < 4: B["portiques : sur un pont ou en tunnel"] += 1; continue
    H = [h for h in (haut(*(a + (b - a) * k), r=1.5, hmin=3.5, hmax=12., q=95, mini=4) for k in (0, .15, .3, .5, .7, .85, 1)) if h]; h, s = (float(np.median(H)), 1) if len(H) >= 2 else (6.5, 0)
    if not s: B["portiques : aucun point du LiDAR sur leur tracé (rien ne prouve qu'ils existent)"] += 1; continue
    POR.append([round(float(a[0]), 1), round(float(a[1]), 1), round(float(sol(*a)[0]), 2), round(float(b[0]), 1), round(float(b[1]), 1), round(float(sol(*b)[0]), 2), round(h, 1), s])

# ---------------------------------------------------------------- 4. l'électricité : poteaux, postes, armoires
DEJA = []          # les pylônes déjà dessinés (couches/ponts.json, depuis la BD TOPO)
try: DEJA = [np.array(f["geometry"]["coordinates"][:2]) - O for f in json.load(open("data/jumeau/brut/pylones.geojson"))["features"]]
except OSError: pass
LUM = np.zeros((0, 2))          # les mâts d'éclairage que la page dessine déjà (inventaire de Nantes Métropole, cartes/jumeau/ponts.py)
try: LUM = np.array([[l["x"], l["y"]] for f in ("luminaires", "luminaires_metropole") if os.path.exists(f"{D}ile/{f}.json") for l in json.load(open(f"{D}ile/{f}.json"))])
except OSError: print("luminaires.json introuvable : les doubles avec les mâts d'éclairage ne sont pas cherchés")


def fut(x, y, plafond=16.):
    """Hauteur d'un poteau vue au LiDAR, ou None : le plus haut point à moins de 0,7 m de sa place, s'il y en a au moins trois entre 4 m et le plafond.
    Rien si un point de bâtiment (classes 6 et 67) est à moins de 1 m, ou si quelque chose de plus haut que le plafond est à moins de 1 m (arbre, immeuble) : ce ne serait pas le poteau qu'on mesure."""
    N = nuage(carre(x, y)); m = (np.abs(N["x"] - x) < 1.) & (np.abs(N["y"] - y) < 1.) & (N["h"] > 3.) & (N["k"] != 9); r = np.hypot(N["x"][m] - x, N["y"][m] - y); h, k = N["h"][m], N["k"][m]
    if ((r < 1.) & ((k == 6) | (k == 67) | (h > plafond))).any(): return None
    v = h[(r < .7) & (h > 4.)]
    return float(v.max()) if len(v) >= 3 else None


MAT = {"concrete": 1, "metal": 2, "steel": 2, "wood": 3}; POT = []
for e in sorted(E, key=lambda e: e["tags"].get("power") not in ("pole", "tower")):          # les poteaux électriques d'abord : un poteau relevé deux fois (électricité, puis téléphone sur le même fût) garde ses étiquettes électriques
    t = e["tags"]; g = 0 if t.get("power") in ("pole", "tower") or (t.get("man_made") == "utility_pole" and t.get("utility") == "power") else (1 if t.get("utility") == "telecom" else 3) if t.get("man_made") == "utility_pole" else None
    if g is None or e["type"] != "node": continue
    p = place(e)
    if dehors(e, p, "poteaux"): continue
    if t.get("power") == "catenary_mast": B["poteaux : poteaux de caténaire (déjà dessinés)"] += 1; continue
    if t.get("support") == "wall_mounted" or t.get("lamp_mount") == "wall": B["poteaux : potelets fixés à une façade"] += 1; continue
    if "supprim" in (t.get("fixme") or "").lower(): B["poteaux : signalés comme probablement supprimés"] += 1; continue
    if dans_bati(*p, 0): B["poteaux : dans un bâtiment (potelets de toit)"] += 1; continue
    if t.get("power") == "tower" and any(np.hypot(*(d - p)) < 15 for d in DEJA): B["poteaux : pylônes déjà dessinés"] += 1; continue
    if any(abs(q[0] - p[0]) < 1 and abs(q[1] - p[1]) < 1 for q in POT): B["poteaux : doubles"] += 1; continue
    if len(LUM) and np.hypot(LUM[:, 0] - p[0], LUM[:, 1] - p[1]).min() < (2.5 if t.get("highway") == "street_lamp" else 1.5): B["poteaux : mât d'éclairage déjà dessiné au même endroit (inventaire de Nantes Métropole)"] += 1; continue
    h, s = None, 0
    try: h, s = float(str(t["height"]).replace(",", ".").split()[0]), 2
    except (KeyError, ValueError): pass
    if h is None and not dans_bati(*p, 1.):          # contre une façade, le LiDAR mesurerait le mur
        m = fut(*p, plafond=30. if t.get("power") == "tower" else 16.)
        if m: h, s = m, 1
    if h is None: h = 25. if t.get("power") == "tower" else 9. if g == 0 else 7.5
    r = rue(*p, rmax=25.); cap = math.degrees(math.atan2(r[2][1], r[2][0])) if r else 0.
    POT.append([round(p[0], 1), round(p[1], 1), round(float(sol(*p)[0]), 2), int(round(cap)) % 180, round(h, 1), s, 2 if t.get("power") == "tower" else g, MAT.get(t.get("material"), 0), int(t.get("highway") == "street_lamp")])

def boite(x, y):
    """Une boîte posée au sol que le LiDAR voit à moins de 1,3 m du point : (hauteur, centre, longueur, largeur, cap en degrés), ou None.
    Le dessus : les points à 30 cm près du 9e décile des hauteurs (entre 0,9 et 3,4 m), pris de proche en proche depuis le point (cases de 40 cm).
    Refusés : un dessus de moins de 45 cm de large (un mur, une clôture), de plus de 4,2 m de long ou de 3,2 m de large (une haie, un camion, un abri ; jusqu'à 7 m sur 4,5 m pour un toit plat
    et serré de plus de 15 points au m², celui d'un poste maçonné), trop clairsemé (un arbuste), bas et long (moins de 1,9 m de haut et plus de 2,3 m de long : le toit d'une voiture),
    surmonté d'autre chose (une façade, un arbre), ou prolongé plus bas dans sa longueur (le capot et le coffre d'une voiture).
    Réglé sur quinze nœuds regardés un à un sur la photo aérienne : sans ces refus, plus de la moitié des « boîtes » étaient un mur, une haie, une voiture ou un camion."""
    N = nuage(carre(x, y)); m = (np.abs(N["x"] - x) < 6) & (np.abs(N["y"] - y) < 6) & (N["h"] > .7) & (N["h"] < 12) & (N["k"] != 9); X, Y, H = N["x"][m] - x, N["y"][m] - y, N["h"][m]; R = np.hypot(X, Y)
    pres = (R < 1.3) & (H > .9) & (H < 3.4)
    if pres.sum() < 6: return None
    top = float(np.percentile(H[pres], 90)); T = np.nonzero(np.abs(H - top) < .3)[0]; ci = {}
    for i in T: ci.setdefault((int(math.floor(X[i] / .4)), int(math.floor(Y[i] / .4))), []).append(i)
    pile = [c for c, I in ci.items() if (R[I] < 1.3).any()]; vu = set(pile)
    while pile:
        a, b = pile.pop()
        for c in ((a + i, b + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
            if c in ci and c not in vu: vu.add(c); pile.append(c)
    I = np.array(sorted(i for c in vu for i in ci[c]), int); P = np.c_[X[I], Y[I]]
    if len(P) < 6: return None
    c = P.mean(0); w, v = np.linalg.eigh(np.cov((P - c).T)); ax = v[:, 1]; nn = np.array([ax[1], -ax[0]]); u, t = (P - c) @ ax, (P - c) @ nn
    lo = float(np.ptp(np.percentile(u, [2, 98]))) + .25; la = float(np.ptp(np.percentile(t, [2, 98]))) + .25          # + un intervalle entre deux points
    dens = len(P) / (lo * la); grand = dens >= 15 and lo <= 7. and la <= 4.5
    if la < .45 or ((lo > 4.2 or la > 3.2) and not grand) or dens < 3. or (top < 1.9 and lo > 2.3): return None
    U, V = np.c_[X, Y] @ ax - c @ ax, np.c_[X, Y] @ nn - c @ nn; dans = (np.abs(U) < lo / 2 + .2) & (np.abs(V) < la / 2 + .2)
    if (dans & (H > top + .6)).sum() > .3 * len(P): return None
    bas = (np.abs(V) < la / 2 + .2) & (np.abs(U) < lo / 2 + 3) & (H > .7) & (H < top - .3)
    if bas.sum() >= 6 and float(np.ptp(np.percentile(U[bas], [5, 95]))) > lo + 1.2: return None
    return top, c + np.array([x, y]), lo, la, math.degrees(math.atan2(ax[1], ax[0]))


TEINTE = {"green": 1, "grey": 2, "gray": 2, "white": 3, "brown": 4, "beige": 0}; ARM = []; BA, BG = batiments()
for e in E:
    t = e["tags"]; pw = t.get("power")
    if pw not in ("substation", "transformer", "generator"): continue
    quoi = "postes et armoires"; g = 1 if pw == "transformer" else 0
    if pw == "generator":
        if "solar" in (t.get("generator:source") or "") or "photovoltaic" in (t.get("generator:method") or ""): B[quoi + " : panneaux solaires (toits, ombrières), pas des armoires"] += 1; continue
        if t.get("generator:type") == "boiler" or t.get("generator:output:electricity") == "no": B[quoi + " : chaudières de réseau de chaleur"] += 1; continue
        g = 2
    p = place(e)
    if dehors(e, p, quoi): continue
    nom = t.get("name") or t.get("ref") or ""
    if e["type"] == "way" and ferme(e):
        pol = shapely.Polygon(trace(e))
        if not pol.is_valid or pol.area < .2: continue
        if max((shapely.intersection(pol, BG[i]).area for i in BA.query(pol)), default=0.) / pol.area > .3: B[quoi + " : bâtiments de la carte"] += 1; continue
        if pol.area > 120: B[quoi + " : enceintes de grands postes (terrain clos, pas une armoire)"] += 1; continue
        rec = pol.minimum_rotated_rectangle; c = np.array(rec.exterior.coords)[:4]; ctr = c.mean(0); a, b = c[1] - c[0], c[2] - c[1]; (lo, la) = (a, b) if np.linalg.norm(a) >= np.linalg.norm(b) else (b, a)
        Lg, Pf, cap, emp = float(np.linalg.norm(lo)), float(np.linalg.norm(la)), math.degrees(math.atan2(lo[1], lo[0])), 1; hmax = 6.; bo = None
        I = np.array([[ctr[0] + (lo[0] * i + la[0] * j) * .2, ctr[1] + (lo[1] * i + la[1] * j) * .2] for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)]); I = I[shapely.contains_xy(pol, I[:, 0], I[:, 1])]
        dm = np.sort(dessus(I[:, 0], I[:, 1]) - sol(I[:, 0], I[:, 1])) if len(I) >= 5 else np.zeros(0); dm = dm[np.isfinite(dm)]          # le dessus de tout (MNS du LiDAR) moins le sol, en vingt-cinq points du contour
        N = nuage(carre(*ctr)); m = (np.abs(N["x"] - ctr[0]) < Lg) & (np.abs(N["y"] - ctr[1]) < Lg) & (N["h"] > .9) & (N["h"] < hmax) & (N["k"] != 9); m[m] = shapely.contains_xy(pol, N["x"][m], N["y"][m]); hp = N["h"][m]          # les points hors sol dans le contour
        if len(hp) < 8 and len(dm) >= 5 and dm[len(dm) // 2] < .5: B[quoi + " : contours où le LiDAR voit le sol nu"] += 1; continue
    elif e["type"] == "node":
        if dans_bati(*p, .3): B[quoi + " : dans un bâtiment ou contre sa façade"] += 1; continue
        bo = boite(*p)
        if bo is None: B[quoi + " : nœuds où le LiDAR ne voit pas de boîte (poste dans un immeuble ou enterré, place approximative)"] += 1; continue
        ctr, Lg, Pf, cap, emp = bo[1], bo[2], bo[3], bo[4], 2
        if dans_bati(ctr[0], ctr[1], .2): B[quoi + " : dans un bâtiment ou contre sa façade"] += 1; continue
    else: B[quoi + " : tracés ouverts"] += 1; continue
    if any(math.hypot(q[0] - ctr[0], q[1] - ctr[1]) < 1.5 for q in ARM): B[quoi + " : doubles"] += 1; continue
    h, s = None, 0
    try: h, s = float(str(t["height"]).replace(",", ".").split()[0]), 2
    except (KeyError, ValueError): pass
    if h is None and bo: h, s = bo[0], 1
    if h is None:          # un contour : hauteur mesurée si le dessus de tout (MNS du LiDAR) y est plat, ou si le nuage y montre un toit (deux points au m² au moins) ; sinon supposée
        if len(dm) >= 5 and 1.2 <= dm[len(dm) // 2] <= hmax and dm[3 * len(dm) // 4] - dm[len(dm) // 4] < .8: h, s = float(dm[len(dm) // 2]), 1
        elif len(hp) >= max(8, 2 * pol.area): h, s = float(np.percentile(hp, 90)), 1
    if h is None: h = 2.3
    ARM.append([round(float(ctr[0]), 1), round(float(ctr[1]), 1), round(float(sol(*ctr)[0]), 2), int(round(cap)) % 360, round(Lg, 1), round(Pf, 1), round(h, 1), s, emp, g, TEINTE.get((t.get("colour") or "").lower(), 0), nom[:40]])

# ---------------------------------------------------------------- le bilan
c = collections.Counter
print("\nPANNEAUX :", len(PAN), "· première forme :", dict(sorted(c(q[7][0] for q in PAN).items())), "· sens :", dict(sorted(c(q[4] for q in PAN).items())), "(2 direction d'OpenStreetMap, 3 sens unique, 1 supposé, 0 inconnu) · place :", dict(sorted(c(q[5] for q in PAN).items())), "(0 bord de chaussée, largeur BD TOPO ; 2 bord, largeur supposée ; 1 place d'OpenStreetMap) · petits :", sum(q[6] < 1 for q in PAN))
print("   contrôle de la règle du carrefour, là où le sens est connu par ailleurs :", dict(accord))
print("   panneaux posés au bord de leur rue, hors de la chaussée de la rue croisée :", dict(recul))
print("RALENTISSEURS :", len(RAL), "· genres :", dict(sorted(c(q[4] for q in RAL).items())), "· longueur du tracé :", sum(q[10] & 1 > 0 for q in RAL), "· largeur de la BD TOPO :", sum(q[10] & 2 > 0 for q in RAL), "· largeur d'OpenStreetMap :", sum(q[10] & 8 > 0 for q in RAL), "· direction de la rue connue :", sum(q[10] & 4 > 0 for q in RAL))
print("PORTIQUES :", len(POR), POR)
print("POTEAUX :", len(POT), "· genres :", dict(sorted(c(q[6] for q in POT).items())), "(0 électricité, 1 téléphone, 2 pylône, 3 ligne non précisée) · hauteur :", dict(sorted(c(q[5] for q in POT).items())), "(2 étiquette, 1 LiDAR, 0 supposée) · matière :", dict(sorted(c(q[7] for q in POT).items())), "· avec lampadaire :", sum(q[8] for q in POT))
print("POSTES ET ARMOIRES :", len(ARM), "· genres :", dict(sorted(c(q[9] for q in ARM).items())), "· hauteur :", dict(sorted(c(q[7] for q in ARM).items())), "· emprise :", dict(sorted(c(q[8] for q in ARM).items())), "(1 contour d'OpenStreetMap, 2 boîte vue au LiDAR)")
print("ÉCARTÉS :"); [print("   ", n, k) for k, n in sorted(B.items())]
ecrit("signaux", {"p": PAN, "r": RAL, "g": POR, "e": POT, "a": ARM}, f"· {len(PAN)} panneaux, {len(RAL)} ralentisseurs, {len(POR)} portiques, {len(POT)} poteaux, {len(ARM)} postes et armoires")
