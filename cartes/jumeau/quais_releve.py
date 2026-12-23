"""Les quais de la gare de Nantes et leurs abris, relevés pour blender_ville.py :
    .venv/bin/python -I cartes/jumeau/quais_releve.py
Entrées : les quais de train d'OpenStreetMap (data/jumeau/brut/mobilier/osm_vie.json, railway=platform, train=yes), le sol et le sursol du LiDAR (MNT_nantes.tif, MNS_nantes.tif).
Sortie : data/jumeau/ile/ile/quais_releve.json, repère « île » (x est, y nord depuis 354500, 6688350 ; z altitude NGF) :
    quais   nom, contour (et trous), « dedans » (le contour rentré de 55 cm, pour la bande du bord), altitude du dessus : le sol du LiDAR sur le quai
    abris   contour de ce que le LiDAR voit entre 2,8 et 5,4 m au-dessus d'un quai, hors de la gare-pont déjà modelée, altitude du dessus (médiane), sol dessous, poteaux tous les 10 m sur l'axe
Les rails ne sont pas relevés : la photo aérienne peinte au sol les montre déjà, et aucune source ne les place mieux qu'elle."""
import json
import numpy as np, rasterio, shapely
from pyproj import Transformer
from rasterio.features import rasterize, shapes
from rasterio.windows import from_bounds
D = "data/jumeau/ile/"; O = np.array([354500., 6688350.]); CADRE = (1780, 1080, 2400, 1320); t = Transformer.from_crs(4326, 2154, always_xy=True)
GARE = {"BATIMENT0000000327842440", "BATIMENT0000000302927996"}
ligne = lambda G: np.array([t.transform(p["lon"], p["lat"]) for p in G]) - O


def quais():
    L = []
    for e in json.load(open("data/jumeau/brut/mobilier/osm_vie.json"))["elements"]:
        g = e.get("tags", {})
        if g.get("railway") != "platform" or g.get("train") != "yes": continue
        if e["type"] == "way" and len(e.get("geometry", [])) > 3: p = shapely.Polygon(ligne(e["geometry"]))
        elif e["type"] == "relation": ext = [shapely.Polygon(ligne(m["geometry"])) for m in e["members"] if m["role"] == "outer" and len(m.get("geometry", [])) > 3]; p = shapely.union_all(ext).difference(shapely.union_all([shapely.Polygon(ligne(m["geometry"])) for m in e["members"] if m["role"] == "inner" and len(m.get("geometry", [])) > 3]))
        else: continue
        p = shapely.make_valid(p); p = max(p.geoms, key=lambda q: q.area) if hasattr(p, "geoms") else p
        if p.intersects(shapely.box(*CADRE)) and p.area > 50: L.append((g.get("name") or "Quai", p))
    return L


if __name__ == "__main__":
    b = np.array(CADRE, float) + [*O, *O]
    with rasterio.open(D + "MNS_nantes.tif") as s: w = from_bounds(*b, s.transform); S = s.read(1, window=w); tr = s.window_transform(w)
    with rasterio.open(D + "MNT_nantes.tif") as s: T = s.read(1, window=from_bounds(*b, s.transform))
    H = S - T; Q = quais(); J = dict(quais=[], abris=[]); ici = lambda p: shapely.transform(p, lambda c: c + O)
    gare = shapely.union_all([shapely.geometry.shape(f["geometry"]) for c in ("v42", "v43", "v44", "v53", "v54") for f in json.load(open(f"{D}{c}_emprises.geojson"))["features"] if f["properties"]["cleabs"] in GARE]).buffer(2.5)      # la gare-pont déjà modelée, ses escaliers compris
    H[rasterize([(gare, 1)], out_shape=S.shape, transform=tr).astype(bool)] = 0
    for nom, p in Q:
        m = rasterize([(ici(p.buffer(-.6)), 1)], out_shape=S.shape, transform=tr).astype(bool); zq = float(np.median(T[m & (H < .4)])) if (m & (H < .4)).any() else float(np.median(T[m]))
        q = shapely.geometry.polygon.orient(shapely.simplify(p, .15), 1); d = shapely.simplify(shapely.Polygon(q.exterior).buffer(-.55), .1); d = max(d.geoms, key=lambda x: x.area) if hasattr(d, "geoms") else d
        J["quais"].append(dict(nom=nom, p=np.round(q.exterior.coords[:-1], 2).tolist(), trous=[np.round(i.coords[:-1], 2).tolist() for i in q.interiors if shapely.Polygon(i).area > 2], dedans=np.round(d.exterior.coords[:-1], 2).tolist(), z=round(zq, 2)))
        m = rasterize([(ici(p), 1)], out_shape=S.shape, transform=tr).astype(bool) & (H > 2.8) & (H < 5.4)      # le quai seul, sans les trains à quai ; plus haut : la gare, les mâts
        for g, _ in shapes(m.astype("u1"), mask=m, transform=tr):
            a = shapely.transform(shapely.geometry.shape(g), lambda c: c - O).buffer(.6).buffer(-1.1).buffer(.5)      # ferme les trous d'un pixel, retire les fils et les mâts
            for a in (a.geoms if hasattr(a, "geoms") else [a]):
                if a.area < 40: continue
                a = shapely.geometry.polygon.orient(shapely.simplify(shapely.Polygon(a.exterior), .9), 1); k = rasterize([(ici(a), 1)], out_shape=S.shape, transform=tr).astype(bool) & m; za = float(np.median(S[k])); r = np.array(a.minimum_rotated_rectangle.exterior.coords[:4]); c0, c1 = ((r[0] + r[1]) / 2, (r[2] + r[3]) / 2) if np.linalg.norm(r[1] - r[0]) < np.linalg.norm(r[2] - r[1]) else ((r[1] + r[2]) / 2, (r[3] + r[0]) / 2)
                lg = float(np.linalg.norm(c1 - c0)); P = [c0 + (c1 - c0) * (d / lg) for d in np.arange(2.5, lg - 2., 10.)]; P = [q_ for q_ in P if a.buffer(-.5).contains(shapely.Point(q_))]
                J["abris"].append(dict(quai=nom, p=np.round(a.exterior.coords[:-1], 2).tolist(), z=round(za, 2), sol=round(zq, 2), ecart=round(float(np.percentile(S[k], 90) - np.percentile(S[k], 10)), 2), poteaux=np.round(P, 2).tolist()))
    json.dump(J, open(D + "ile/quais_releve.json", "w"), separators=(",", ":"))
    for q in J["quais"]: print(f"quai {q['nom']} : {round(shapely.Polygon(q['p']).area)} m², dessus à {q['z']} m, {len(q['trous'])} trous")
    for a in J["abris"]: print(f"   abri sur {a['quai']} : {round(shapely.Polygon(a['p']).area)} m², dessus à {a['z']} m ({a['z'] - a['sol']:.1f} m au-dessus du quai, écart {a['ecart']}), {len(a['poteaux'])} poteaux, {len(a['p'])} sommets")
