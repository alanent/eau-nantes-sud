"""Chantier « balises » : ce qui flotte sur la Loire et monte avec la marée (le dessin exporte NAPPE = 0 : les hauteurs se comptent depuis la surface de l'eau).
    .venv/bin/python -I app/scripts/ajouts/balises.py      écrit app/site/jumeau/couches/ajouts/balises.json
Dessinés : les bouées de navigation d'OpenStreetMap posées sur la Loire de la maquette (seamark:type=buoy_*), et ce qui est posé sur un ponton flottant de la Loire que la page dessine :
bouées de sauvetage (emergency=life_ring) et totems d'embarcadère (amenity=ferry_terminal), à la hauteur du ponton dessiné.
Place, couleur, forme, voyant et feu d'une bouée : étiquettes seamark:* d'OpenStreetMap (s = 1 quand la forme est écrite, 0 quand elle est supposée). Sa taille : un modèle type, le LiDAR ne voit pas les bouées.
La place d'une bouée est approchée : elle tourne autour de son ancre. Sur la photo aérienne de l'IGN, les dix bouées du fichier se voient toutes, de 2 à 60 m du point d'OpenStreetMap (contrôle à l'œil, décembre 2026).
Une bouée ou un totem de ponton est posé sur le dessus de ce que la page dessine à cet endroit (dessus_dessine, calqué sur bateau() d'app/site/jumeau/objets.js) : un ponton (0,35 m au moins),
ou le pont d'un flotteur que le LiDAR a relevé et que la page dessine comme un bateau. Un totem relevé sur le contour du ponton est rentré à 40 cm du bord, une bouée de sauvetage à 50 cm, pour ne pas dépasser au-dessus de l'eau ; l'écart est écrit.
Là où le LiDAR a vu l'eau bien plus haut que la Loire (plus de 3,7 m NGF : un bief derrière une écluse) alors que la maquette y dessine la Loire, la bouée suit l'eau dessinée et le fichier garde le niveau vu.
Écartés : hors des carrés livrés, sur la Sèvre (elle a sa propre nappe), sous un bateau ou un ponton déjà dessiné, sous la cabine d'un bateau dessiné. Les bouées d'un bief à niveau fixe et les marques fixées à la rive ou à un pont sont dans « quais »."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
import math
COULEUR = {"green": 0, "red": 1, "yellow": 2}; FEU = {"green": 0, "red": 1, "yellow": 2, "white": 3}; FORME = {"conical": 0, "can": 1, "pillar": 2, "spherical": 3, "spar": 4}


def genre(t):
    """[type (0 latérale, 1 marque spéciale, 2 autre), couleur (0 verte, 1 rouge, 2 jaune, 3 autre), forme (0 conique, 1 cylindrique, 2 espar à flotteur, 3 sphérique, 4 perche), voyant (0 aucun, 1 cône pointe en haut, 2 croix, 3 cylindre), 1 si la forme est écrite]."""
    ty = t["seamark:type"]; c = t.get(f"seamark:{ty}:colour", ""); f = t.get(f"seamark:{ty}:shape"); v = t.get("seamark:topmark:shape", "")
    return [0 if ty == "buoy_lateral" else 1 if ty == "buoy_special_purpose" else 2, COULEUR.get(c.split(";")[0], 3), FORME.get(f, 2 if ty != "buoy_lateral" else 1 if c == "red" else 0), 1 if "point up" in v else 2 if "x-shape" in v else 3 if "cylinder" in v else 0, int(f in FORME)]


def _repere(b, x, y):
    """Le point dans le repère d'un bateau ou d'un ponton d'objets.json : u le long de l'axe, v vers la gauche."""
    c, s = math.cos(b[3]), math.sin(b[3]); return (x - b[1]) * c + (y - b[2]) * s, -(x - b[1]) * s + (y - b[2]) * c


def dessus_dessine(bat, x, y):
    """Le dessus de ce que la page dessine à ce point de la Loire, comme bateau() d'app/site/jumeau/objets.js : (hauteur au-dessus de l'eau, genre), ou None s'il n'y a rien.
    Genre 0 : un ponton (prisme jusqu'à 0,35 m au moins) ; 1 : le pont d'un flotteur relevé au LiDAR, dessiné comme un bateau ; 2 : une cabine de ce bateau (rien ne s'y pose)."""
    m = None
    for b in bat:
        if b[7] != 0: continue
        t = b[9]; n = len(t) // 6; pas = b[4] / n; tr = [((e + .5) * pas - b[4] / 2, -t[6 * e] / 10, t[6 * e + 1] / 10, t[6 * e + 2] / 10) for e in range(n) if t[6 * e + 1] > 0]
        if len(tr) < 2: continue
        u, v = _repere(b, x, y); q = min(tr, key=lambda q: abs(q[0] - u))
        if abs(u - q[0]) > pas / 2 + .01 or abs(-v - q[1]) > q[2]: continue                             # hors du contour dessiné (z, vers la droite, vaut -v)
        hs = sorted(q[3] for q in tr)
        if b[0]: r = (max(.35, hs[len(hs) >> 1]), 0)
        else: pont = min(1.6, max(.5, hs[int(len(hs) * .25)])); r = (pont + .06, 2 if q[3] >= pont + .8 else 1)
        if m is None or r[0] > m[0]: m = r
    return m


def rentre(x, y, marge=.4):
    """Le point ramené à `marge` du bord du ponton dessiné qui le porte : (x, y, écart en mètres). Sans ponton, ou déjà à l'intérieur : le point lui-même."""
    from quais import ponton
    b = ponton(x, y)
    if b is None: return x, y, 0.
    u, v = _repere(b, x, y); u2 = max(-max(0, b[4] / 2 - marge), min(max(0, b[4] / 2 - marge), u)); v2 = max(-max(0, b[5] / 2 - marge), min(max(0, b[5] / 2 - marge), v)); c, s = math.cos(b[3]), math.sin(b[3])
    return b[1] + u2 * c - v2 * s, b[2] + u2 * s + v2 * c, math.hypot(u - u2, v - v2)


if __name__ == "__main__":
    from quais import avec, nappe, sauvetage, embarcaderes, rythme
    bat = json.load(open("app/site/jumeau/couches/objets.json"))["bateaux"]; B = []; bilan = {}
    def note(k, b=bilan): b[k] = b.get(k, 0) + 1
    def sous(x, y):
        for b in bat:
            u, v = _repere(b, x, y)
            if abs(u) <= b[4] / 2 + .5 and abs(v) <= b[5] / 2 + .5: return True
        return False
    for e in avec(seamark__type=None):
        t = e["tags"]
        if not t["seamark:type"].startswith("buoy") or e["type"] != "node": continue
        p = place(e)
        if carre(*p) is None: note("hors carrés"); continue
        na = nappe(*p)
        if na is None: note("hors de l'eau de la maquette"); continue
        if na[0] == "calme": note("sur un bief à niveau fixe : dans « quais »"); continue
        if na[0] == "sevre": note("sur la Sèvre : écartées"); continue
        if sous(*p): note("sous un bateau ou un ponton dessiné"); continue
        if any(abs(q[0] - p[0]) < 1 and abs(q[1] - p[1]) < 1 for q in B): note("doubles"); continue
        z = float(sol(*p)[0]); bief = round(z, 1) if z > 3.7 else 0                                         # l'eau vue au LiDAR : la Loire est vers 2,2 m ; au-dessus de 3,7 m, c'est un bief (même seuil que cartes/jumeau/preparer.py)
        B.append([round(p[0], 1), round(p[1], 1), *genre(t), rythme(t), t.get("seamark:name") or t.get("name") or "", FEU.get(t.get("seamark:light:colour"), -1), bief]); note("sur la Loire")
    _, S0, bs = sauvetage(); _, E0, be = embarcaderes(); S, E, bp = [], [], {}
    for x, y, h, cap in S0:                                                                               # bouées de sauvetage : sur le dessus de ce qui est dessiné, rentrées à 50 cm du bord s'il le faut (le panneau fait 84 cm de large)
        x2, y2, d = rentre(x, y, .5); m = dessus_dessine(bat, x2, y2)
        if m is None or m[1] == 2: note("bouée de sauvetage sous une cabine ou hors de tout ponton dessiné : écartée", bp); continue
        S.append([round(x2, 1), round(y2, 1), round(m[0], 2), cap, m[1], round(d, 1)]); note("bouées de sauvetage sur " + ["un ponton dessiné", "un flotteur du LiDAR dessiné comme un bateau"][m[1]], bp)
    for x, y, h, cap, nom, res, dep in E0:                                                                # totems : rentrés de 40 cm quand le relevé est sur le contour du ponton
        x2, y2, d = (x, y, 0.) if dep else rentre(x, y, .4); m = dessus_dessine(bat, x2, y2)
        if m is None or m[1] == 2: note("totem sous une cabine ou hors de tout ponton dessiné : écarté", bp); continue
        mode = 2 if dep else 1 if d >= .05 else 0; E.append([round(x2, 1), round(y2, 1), round(m[0], 2), cap, nom, res, round(dep or d, 1), mode]); note("totems " + ["à la place relevée", "rentrés du bord du ponton", "ramenés de l'eau libre sur la passerelle dessinée"][mode], bp)
    print("bouées de navigation :", len(B), bilan, "· forme écrite :", sum(q[6] for q in B), "supposée :", sum(1 - q[6] for q in B), "· avec feu :", sum(1 for q in B if q[7]), "· sur un bief que la maquette dessine en Loire :", sum(1 for q in B if q[10]))
    print("bouées de sauvetage sur ponton flottant :", len(S), "· totems d'embarcadère sur ponton flottant :", len(E), be); print("pose :", bp, "· toutes les tailles sont supposées (modèles types) ; les hauteurs de pose sont celles des pontons dessinés")
    ecrit("balises", {"lisez_moi": "Écrit par app/scripts/ajouts/balises.py. Hauteurs comptées depuis la surface de la Loire. b bouées de navigation [x, y, type, couleur, forme, voyant, 1 si forme écrite, rythme du feu, nom, couleur du feu (0 verte, 1 rouge, 2 jaune, 3 blanche, -1 non écrite), niveau NGF de l'eau vue au LiDAR si c'est un bief que la maquette dessine en Loire (sinon 0)] (codes : voir genre() dans balises.py) ; s bouées de sauvetage sur ponton flottant [x, y, hauteur du dessus dessiné, cap, support (0 ponton, 1 flotteur relevé au LiDAR et dessiné comme un bateau), mètres dont elle a été rentrée] ; e totems d'embarcadère sur ponton flottant [x, y, hauteur du dessus dessiné, cap, nom, réseau, mètres dont il a été déplacé, mode (0 à la place relevée, 1 rentré du bord du ponton, 2 ramené de l'eau libre sur la passerelle dessinée)].", "b": B, "s": S, "e": E}, f"· {len(B) + len(S) + len(E)} objets")
