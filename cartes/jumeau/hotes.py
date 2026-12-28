"""Relie chaque lieu qu'on visite (interieurs/liste.js) au bâtiment de la BD TOPO qui l'abrite : interieurs/hotes.js, {identifiant ou nom du monument modelé: [clés]}.
À relancer après tout ajout dans liste.js : .venv/bin/python cartes/jumeau/hotes.py"""
import glob, json, os, re, subprocess, sys
import numpy as np
from shapely.geometry import Point, Polygon
sys.path.insert(0, os.path.dirname(__file__)); import preparer as P
R = "app/site/jumeau/interieurs/"; O = np.array([354500., 6688350.])
L = json.loads(subprocess.check_output(["node", "--input-type=module", "-e", f'const m = await import("{os.path.abspath(R)}/liste.js"); console.log(JSON.stringify(m.LIEUX.map(l => [l.cle, l.portes, l.entrees.map(e => e.sortie), l.entrees.map(e => m.cadre(...l.ori).monde(e.dedans[0] + e.regard[0] * 2, e.dedans[1] + e.regard[1] * 2))])))']))
H, vides = {}, []
def dans(x, y): return [q["cleabs"] for q, g in P.autour((x - 150, y - 150, x + 150, y + 150)) if len(g[0]) > 3 and Polygon(g[0], g[1:]).buffer(0).contains(Point(x, y))]
for cle, portes, sorties, pieces in L:
    trouve = set()
    for p, s in zip(portes, sorties):
        for t in (3., 1.2, 6., 10.):                    # un pas derrière la porte, vu du dehors
            x, y = p[0] + (p[0] - s[0]) * t / 2.4 + O[0], -(p[2] + (p[2] - s[2]) * t / 2.4) + O[1]
            ids = dans(x, y)
            if ids: trouve |= set(ids); break
    for x, z in pieces: trouve |= set(dans(x + O[0], O[1] - z))        # la première salle peut être dans un autre corps de bâtiment
    for i in sorted(trouve): H.setdefault(i, []).append(cle)
    if not trouve: vides.append(cle)
H.setdefault("BATIMENT0000000304021997", ["beaujoire"])                    # l'autre moitié de l'anneau de tribunes
# Les autres corps de bâtiment d'un même lieu, où ne tombe ni la porte ni la première salle.
for i, k in (("BATIMENT0000002499682749", "tapage"), ("BATIMENT0000000327820108", "grand_val"), ("BATIMENT0000000302926704", "cap44"), ("BATIMENT0000000302929976", "ecole_architecture"), ("BATIMENT0000000304000843", "mairie_doulon"), ("BATIMENT0000002499720156", "little_atlantique"), ("BATIMENT0000002335125948", "atlantide"), ("BATIMENT0000000303963153", "saint_clement")): H.setdefault(i, []).append(k) if k not in H.get(i, []) else None
# Un monument modelé dans Blender remplace son bâtiment : sa fiche ne connaît que son nom.
for f in glob.glob("cartes/jumeau/blender_*.py"):
    for nom, masque in re.findall(r'"(\w+)": dict\(masque=\[([^\]]*)\]', open(f).read()):
        fins = re.findall(r'(\d{6,})"', masque); cles = [c for i, l in list(H.items()) for c in l if any(i.endswith(d) for d in fins)]
        if cles: H[nom] = list(dict.fromkeys(cles))
open(R + "hotes.js", "w").write("// Écrit par cartes/jumeau/hotes.py : le bâtiment de la BD TOPO qui abrite chaque lieu visité.\nexport const HOTES = " + json.dumps(H, separators=(", ", ": ")).replace("], ", "],\n  ") + ";\n")
print(len(L), "lieux,", len(H), "bâtiments ; sans bâtiment :", vides)
