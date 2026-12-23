"""La recherche d'adresse de la maquette : toutes les adresses de la Base Adresse Nationale autour de l'île, cherchées ensuite dans le navigateur, sans service extérieur.

    .venv/bin/python -I app/scripts/jumeau_recherche.py      → app/site/jumeau/couches/recherche.bin

recherche.bin (gzip) : u4 taille de l'en-tête JSON {rep, communes, voies: [[nom, commune, nombre de numéros]…]}, l'en-tête complété à un multiple de 4,
puis pour toutes les adresses, voie après voie et numéro après numéro : u2 numéro, i2 x, i2 y (demi-mètres depuis l'origine de la maquette), u1 indice de répétition."""
import gzip, json, struct, sys
import numpy as np, pandas as pd

O, F, C = (354500, 6688350), (-2400, 5000, -2900, 4500), "app/site/jumeau/couches/recherche.bin"      # F : là où la caméra de scene.js peut aller, x puis y vers le nord


def main():
    b = pd.read_csv("data/zoom/ban44.csv.gz", sep=";", usecols=["numero", "rep", "nom_voie", "nom_commune", "x", "y", "type_position"], dtype={"rep": str}); b["x"] -= O[0]; b["y"] -= O[1]
    b = b[b.x.between(F[0], F[1]) & b.y.between(F[2], F[3]) & b.numero.between(1, 8999) & b.nom_voie.notna()].copy(); b["rep"] = b.rep.fillna("").str.strip(); b["rep"] = b.rep.where(~b.rep.str.lower().isin(["bis", "ter", "quater"]), b.rep.str.lower())
    b["rang"] = b.type_position.map({"entrée": 0, "bâtiment": 1, "logement": 1, "cage d'escalier": 1, "parcelle": 2}).fillna(3)      # une adresse peut avoir plusieurs positions : la porte d'abord
    b = b.sort_values(["nom_commune", "nom_voie", "numero", "rep", "rang"]).drop_duplicates(["nom_commune", "nom_voie", "numero", "rep"]); rep = [""] + sorted(set(b.rep) - {""}); assert len(rep) < 256
    com = sorted(set(b.nom_commune)); v = [[n, com.index(c), len(g)] for (c, n), g in b.groupby(["nom_commune", "nom_voie"], sort=False)]; assert sum(q[2] for q in v) == len(b)
    h = json.dumps({"rep": rep, "communes": com, "voies": v}, ensure_ascii=False, separators=(",", ":")).encode(); h += b" " * (-(len(h) + 4) % 4)
    q = lambda s, t: s.to_numpy().round().astype(t).tobytes(); o = gzip.compress(struct.pack("<I", len(h)) + h + q(b.numero, "<u2") + q(b.x * 2, "<i2") + q(b.y * 2, "<i2") + b.rep.map({r: i for i, r in enumerate(rep)}).to_numpy().astype("u1").tobytes(), 9, mtime=0)
    open(C, "wb").write(o); print(len(b), "adresses,", len(v), "voies,", round(len(o) / 1024), "Ko"); print(b.groupby("nom_commune").size().to_dict()); print(b.type_position.value_counts(dropna=False).to_dict())


if __name__ == "__main__":
    if len(sys.argv) > 1: sys.exit(__doc__)
    main()
