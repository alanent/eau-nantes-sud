"""La limite entre la rue et les parcelles, d'après le cadastre : ce qui n'est dans aucune parcelle est la rue, ses trottoirs et ses places (le domaine public n'est pas cadastré).
    .venv/bin/python -I cartes/jumeau/cadastre.py            écrit data/jumeau/cadastre/parcelles.npz (15 s) ; à refaire quand des carrés s'ajoutent
Source : les parcelles de la base nationale des bâtiments (BDNB, table « parcelle » de data/jumeau/brut/bdnb44.zip, plan cadastral de la DGFiP, Licence Ouverte), déjà sur le disque.
Le cadastre n'est pas un plan de voirie : sa limite est souvent fausse de quelques décimètres, parfois d'un mètre. Et des rues entières de lotissement sont dans une parcelle : fermees() les laisse ouvertes, l'appelant y garde l'ancienne règle."""
import os, sys, time, zipfile
import numpy as np, shapely
sys.dont_write_bytecode = True; sys.path.insert(0, "cartes/jumeau")
from preparer import CADRES
F = "data/jumeau/cadastre/parcelles.npz"; _c = {}


def extrait():
    t = time.time(); r = [n for n in CADRES if os.path.exists(f"app/site/jumeau/tuiles/{n}/info.json")]; Z = shapely.union_all([shapely.box(*CADRES[n]).buffer(80) for n in r]); shapely.prepare(Z); b = Z.bounds; G, I = [], []
    with zipfile.ZipFile("data/jumeau/brut/bdnb44.zip").open("csv/parcelle.csv") as f:
        f.readline()
        for l in f:                                                # une ligne = le contour puis l'identifiant ; seul le premier sommet est lu pour le tri
            k = l.rfind(b")"); w = l[:k + 1].strip(b'"'); i = w.find(b"(((") + 3; x, y = map(float, w[i:w.find(b",", i)].split()[:2])
            if b[0] - 900 < x < b[2] + 900 and b[1] - 900 < y < b[3] + 900: G.append(w.decode()); I.append(l[k + 1:].split(b";")[1].decode())
    g = shapely.make_valid(shapely.force_2d(shapely.from_wkt(G))); m = shapely.intersects(g, Z); w = shapely.to_wkb(g[m]); os.makedirs(os.path.dirname(F), exist_ok=True)
    np.savez_compressed(F, w=np.frombuffer(b"".join(w), "u1"), n=np.array([len(q) for q in w]), i=np.array(I)[m]); print(len(w), "parcelles,", round(os.path.getsize(F) / 1e6, 1), "Mo,", round(time.time() - t), "s")


def parcelles(Z):
    """Les parcelles qui touchent la zone Z (Lambert 93)."""
    if not _c: q = np.load(F); w = q["w"].tobytes(); k = np.r_[0, np.cumsum(q["n"])]; _c["g"] = shapely.from_wkb([w[a:b] for a, b in zip(k, k[1:])]); _c["a"] = shapely.STRtree(_c["g"])
    return _c["g"][_c["a"].query(Z, predicate="intersects")]


def sain(g):                                                       # un retrait à angles vifs peut se recouper : réparé, et les seules surfaces gardées
    return shapely.union_all([p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type in ("Polygon", "MultiPolygon")])


def rue(Z):
    """(domaine public, parcelles réunies) dans la zone Z. Les fentes de moins de 60 cm entre deux parcelles ne sont pas des rues."""
    p = sain(shapely.union_all(shapely.buffer(parcelles(Z), .3, join_style="mitre")).buffer(-.3, join_style="mitre")).intersection(Z); return Z.difference(p), p


def boite(Z):
    """La boîte de toutes les parcelles qui touchent Z, bien plus grande que Z : c'est là qu'il faut chercher les rues qui les traversent."""
    g = parcelles(Z); return shapely.box(*shapely.total_bounds(g)) if len(g) else Z


def fermees(Z, rues):
    """Les parcelles où l'on n'entre pas : ni celles qu'une rue de `rues` (lignes) traverse sur plus de 10 m (lotissements, cités, campus), ni les bandes de moins de 3 m de large en moyenne (bords de rue jamais versés au domaine public)."""
    g = parcelles(Z)
    if not len(g): return shapely.Polygon()
    mince = 2 * shapely.area(g) / np.maximum(shapely.length(g), 1e-6) < 3; t = np.zeros(len(g)); i, j = shapely.STRtree(np.asarray(rues)).query(g, predicate="intersects") if len(rues) else (np.zeros(0, int),) * 2
    if len(i): np.add.at(t, i, shapely.length(shapely.intersection(shapely.buffer(g[i], -1), np.asarray(rues)[j])))
    g = g[~mince & (t < 10)]; return sain(shapely.union_all(shapely.buffer(g, .3, join_style="mitre")).buffer(-.3, join_style="mitre")) if len(g) else shapely.Polygon()


if __name__ == "__main__": extrait()
