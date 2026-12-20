"""Lecture minimale des shapefiles de polygones de Natural Earth (sans dépendance) : géométries et attributs."""
import struct
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
def dbf(f):
    b = open(f, "rb").read(); n, lh, lr = struct.unpack("<IHH", b[4:12]); champs = []; o = 32
    while b[o] != 0x0D:
        champs.append((b[o:o + 11].split(b"\0")[0].decode(), b[o + 16])); o += 32
    out = []
    for k in range(n):
        r = b[lh + k * lr + 1: lh + (k + 1) * lr]; d = {}; p = 0
        for nom, lg in champs: d[nom] = r[p:p + lg].decode("utf-8", "replace").strip(); p += lg
        out.append(d)
    return out
def polygones(f, cadre=None):
    """Un enregistrement -> (liste d'anneaux extérieurs avec leurs trous) ; anneau horaire = contour, antihoraire = trou."""
    b = open(f, "rb").read(); o = 100; k = -1
    while o < len(b):
        n = struct.unpack(">i", b[o + 4:o + 8])[0] * 2; r = b[o + 8:o + 8 + n]; o += 8 + n; k += 1
        if struct.unpack("<i", r[:4])[0] != 5: continue
        bb = struct.unpack("<4d", r[4:36])
        if cadre and not (bb[0] < cadre[2] and bb[2] > cadre[0] and bb[1] < cadre[3] and bb[3] > cadre[1]): continue
        np_, nq = struct.unpack("<2i", r[36:44])
        parts = list(struct.unpack(f"<{np_}i", r[44:44 + 4 * np_])) + [nq]; pts = np.frombuffer(r[44 + 4 * np_:44 + 4 * np_ + 16 * nq], "<f8").reshape(-1, 2)
        ext, trous = [], []
        for a_, b_ in zip(parts[:-1], parts[1:]):
            q = pts[a_:b_]; (ext if np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) < 0 else trous).append(q)
        polys = [Polygon(e).buffer(0) for e in ext]
        for t in trous:
            T = Polygon(t)
            for i, p in enumerate(polys):
                if p.contains(T.representative_point()): polys[i] = p.difference(T)
        yield k, MultiPolygon([g for p in polys for g in (p.geoms if hasattr(p, "geoms") else [p])])
