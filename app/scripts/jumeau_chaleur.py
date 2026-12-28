"""Le réseau de chaleur : couches/chaleur.bin, lu par couches.js (couche « Réseau de chaleur »).
    .venv/bin/python -I app/scripts/jumeau_chaleur.py             écrit le fichier (après jumeau_foncier.py : l'ordre des bâtiments est le même)
    .venv/bin/python -I app/scripts/jumeau_chaleur.py verifier
Conduites : annexes du PLUm de Nantes Métropole (244400404_plum-info-lin, « réseau de chaleur », Licence Ouverte), data/jumeau/brut/reseaux/chaleur_nm.geojson. Ni nom de réseau, ni diamètre, ni profondeur, ni date : une conduite prévue n'y est pas distinguée d'une conduite en service.
Bâtiments : BDNB, table batiment_groupe_indicateur_reseau_chaud_froid (raccordé, ou distance au réseau le plus proche) ; le diagnostic énergie quand il cite un réseau de chaleur.
Chaufferies : sites classés de Géorisques (data/jumeau/brut/icpe.json), puissance thermique autorisée (rubrique 3110).
chaleur.bin (gzip) : u4 magie, u4 lignes, u4 points, u4 bâtiments ; u2[lignes] points de chaque ligne ; (bourrage à 4) ; i2[2 × points] x, z en demi-mètres ; u1[bâtiments] 1 raccordé, 2 chauffé par un réseau selon son diagnostic, 3 moins de 100 m, 4 de 100 à 200 m, 5 de 200 à 400 m."""
import gzip, importlib.util, json, os, struct, sys
import numpy as np, pandas as pd, shapely
from scipy.spatial import cKDTree
sys.dont_write_bytecode = True; _s = importlib.util.spec_from_file_location("jf", "app/scripts/jumeau_foncier.py"); JF = importlib.util.module_from_spec(_s); _s.loader.exec_module(JF)
J, C = JF.J, JF.C; O = np.array([354500., 6688350.]); MAGIE = 0x4C414843; SRC = "data/jumeau/brut/reseaux/chaleur_nm.geojson"
CODES = {"raccordé au reseau de chaleur": 1, "inferieure à 100m": 3, "entre 100 et 200m": 4, "entre 200 et 400m": 5}


def lignes():
    from pyproj import Transformer
    T = Transformer.from_crs(4326, 2154, always_xy=True); L = []
    for f in json.load(open(SRC))["features"]:
        g = f["geometry"]
        for c in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]: a = np.array(c)[:, :2]; L.append(shapely.LineString(np.c_[T.transform(a[:, 0], a[:, 1])] - O))
    n = sum(l.length for l in L); u = shapely.line_merge(shapely.unary_union(shapely.set_precision(np.array(L), .25))); P = [p for p in shapely.get_parts(shapely.simplify(u, .4)) if p.length > 1]      # les tronçons tracés deux fois au même endroit n'en font qu'un
    rue = shapely.buffer(shapely.union_all(np.array(P)), 3).area / 6; print("   %d tronçons, %.0f km tracés ; %d lignes, %.0f km une fois les doublons retirés ; environ %.0f km de rues équipées (conduites voisines comptées une fois)" % (len(L), n / 1000, len(P), sum(p.length for p in P) / 1000, rue / 1000)); return P


def calcule():
    P = lignes(); X = [shapely.get_coordinates(p) for p in P]; n = np.array([len(x) for x in X]); X = np.concatenate(X); assert n.max() < 65536 and np.abs(X).max() < 16000
    nb, g, _ = JF.groupes(); t = J.bdnb("batiment_groupe_indicateur_reseau_chaud_froid", ["batiment_groupe_id", "indicateur_distance_au_reseau"]).drop_duplicates("batiment_groupe_id").set_index("batiment_groupe_id").indicateur_distance_au_reseau
    v = g.map(t).map(CODES).fillna(0).astype("u1").to_numpy(copy=True); b = gzip.decompress(open(C + "batiments.bin", "rb").read()); m = struct.unpack("<I", b[4:8])[0]; assert m == nb, "ordre des bâtiments"
    B = json.load(open(C + "batiments.json")); o = 16 + 8 * nb + 3 * nb; ch = np.frombuffer(b, "u1", nb, o); k = B["chauffages"].index(next(c for c in B["chauffages"] if c and "éseau" in c)); q = (ch == k) & (v != 1); v[q] = 2
    print("   bâtiments : raccordés %d, d'après le diagnostic %d, à moins de 100 m %d, 100 à 200 m %d, 200 à 400 m %d" % tuple((v == i).sum() for i in range(1, 6)))
    z = np.round(X * [2, -2]).astype("<i2"); t = struct.pack("<4I", MAGIE, len(n), len(X), nb) + n.astype("<u2").tobytes(); t += bytes(-len(t) % 4) + z.tobytes() + v.tobytes(); f = C + "chaleur.bin"; open(f + ".tmp", "wb").write(gzip.compress(t, 9, mtime=0)); os.replace(f + ".tmp", f); print("  ", os.path.getsize(f) // 1024, "Ko")


def verifier():
    b = gzip.decompress(open(C + "chaleur.bin", "rb").read()); m, nl, np_, nb = struct.unpack("<4I", b[:16]); n = np.frombuffer(b, "<u2", nl, 16); o = 16 + 2 * nl + (2 * nl & 2); X = np.frombuffer(b, "<i2", 2 * np_, o).reshape(-1, 2) / [2, -2]; v = np.frombuffer(b, "u1", nb, o + 4 * np_); assert m == MAGIE and n.sum() == np_ and len(b) == o + 4 * np_ + nb, "taille"
    from pyproj import Transformer
    S = np.concatenate([np.array(f["geometry"]["coordinates"])[:, :2] if f["geometry"]["type"] == "LineString" else np.concatenate(f["geometry"]["coordinates"])[:, :2] for f in json.load(open(SRC))["features"]]); S = np.c_[Transformer.from_crs(4326, 2154, always_xy=True).transform(S[:, 0], S[:, 1])] - O; d = cKDTree(S).query(X)[0]; print("   sommets à la source : 99 %% à moins de %.2f m" % np.percentile(d, 99)); assert np.percentile(d, 95) < 1, "sommets"
    r = np.bincount(v, minlength=6); print("  ", nl, "lignes,", np_, "points ; bâtiments par code", r.tolist()); assert r[1] > 500; print("✓")


if __name__ == "__main__":
    if "verifier" in sys.argv: verifier()
    else: calcule(); verifier()
