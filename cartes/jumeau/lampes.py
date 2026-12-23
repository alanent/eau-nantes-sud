"""Les lampadaires posés à la main autour des Nefs, lus dans le script Blender qui les modèle : [(x, y, hauteur)], repère de l'île."""
import ast


def nefs():
    L = {t.id: ast.literal_eval(x.value) for x in ast.parse(open("cartes/jumeau/blender_emblemes.py").read()).body if isinstance(x, ast.Assign) for t in x.targets if isinstance(t, ast.Name) and t.id in ("MATS", "LANTERNES")}
    return [(x, y, h) for cle, h in (("MATS", 9.), ("LANTERNES", 4.3)) for x, y in L.get(cle, [])]
