"""Écriture des fichiers de la page, partagée par assembler.py et assembler_ile.py ; le format des maillages est décrit dans ecrit()."""
import gzip, json, os
import numpy as np
from PIL import Image


def ecrit(f, p, uv, n, jour, num, ind, morceaux, serre=False):
    """Un maillage compact. Les sommets sont rangés dans l'ordre où les triangles les emploient, et chaque colonne est écrite à part, en écarts : gzip y gagne moitié.
    En-tête : uint32 taille, JSON {n, ni, pas, pasz, morceaux}. Puis colonnes de n valeurs : x, y, z (int16, écart au sommet précédent), u, v (uint16, écart aussi),
    normale x, y, z (int8), jour (uint8), numéro (uint16, écart) ; puis ni indices uint32 écrits « nombre de sommets déjà vus - indice ».
    « serre », pour les gros maillages du lointain (en-tête « s ») : écarts de position et indices rangés octet par octet, écarts signés repliés (0, -1, 1, -2…) ; sans n, la page recalcule la normale de faces planes."""
    ind = np.asarray(ind).ravel().astype("i8"); u, prem, inv = np.unique(ind, return_index=True, return_inverse=True); rang = np.argsort(np.argsort(prem)); ordre = u[np.argsort(prem)]; ind = rang[inv.ravel()]; p, uv, jour, num = p[ordre], uv[ordre], jour[ordre], num[ordre]; n = None if n is None else n[ordre]
    pas, pasz = (max(.01, float(np.ceil(np.abs(p[:, k]).max() / 32700 * 1e4) / 1e4)) for k in ((0, 1), 2)); q = np.round(p / [pas, pas, pasz]).astype("i8"); uv = (uv if uv.dtype.kind == "i" else np.round(np.clip(uv, 0, 1) * 65535)).astype("i8")
    ecart = lambda a: np.diff(a, prepend=0).astype("<u2").tobytes(); vus = np.maximum.accumulate(np.r_[-1, ind[:-1]]) + 1; t = json.dumps({"n": len(p), "ni": len(ind), "pas": pas, "pasz": pasz, "morceaux": morceaux, **({"s": 1} if serre else {}), **({"plat": 1} if n is None else {})}).encode(); t += b" " * (-(len(t) + 4) % 4)
    octets = lambda a: a.reshape(-1, 1).view("u1").T.tobytes(); plie = lambda a: octets((lambda d: ((d << 1) ^ (d >> 31)))(np.diff(a, prepend=0).astype("<i2").astype("i4")).astype("<u2")) if serre else ecart(a)
    o = len(t).to_bytes(4, "little") + t + b"".join(plie(a) for a in q.T) + b"".join(ecart(a) for a in (*uv.T, num)) + (b"" if n is None else b"".join(a.tobytes() for a in np.round(np.clip(n, -1, 1) * 127).astype("i1").T)) + np.round(np.clip(jour, 0, 1) * 255).astype("u1").tobytes(); o += b"\0" * (-len(o) % 4) + (octets if serre else np.ndarray.tobytes)((vus - ind).astype("<u4"))
    open(f, "wb").write(gzip.compress(o, 9)); print("  ", os.path.basename(f), len(p), "sommets", len(ind) // 3, "triangles", os.path.getsize(f) // 1024, "Ko")


def image(src, dst, tailles, q=80):                                 # une image en plusieurs finesses : nom_4096.webp, nom_2048.webp, nom_1024.webp ; la page prend celle qui convient à la distance
    im = (src if isinstance(src, Image.Image) else Image.open(src)).convert("RGB"); l = []
    for c in tailles: v = im if im.width <= c else im.resize((c, c * im.height // im.width), Image.LANCZOS); f = f"{dst}_{c}.webp"; v.save(f, quality=q, method=5); l.append(os.path.getsize(f) // 1024)
    print("  ", os.path.basename(dst), im.size, tailles, l, "Ko")


def masques(D):                                                     # les bâtiments remplacés par un modèle Blender : emblemes_<nom>.json, un par script
    import glob
    return {c for f in glob.glob(D + "ile/emblemes_*.json") for c in json.load(open(f))["masque"]}


def lisse(v, f, angle=.75):                                         # normales par sommet, pondérées par l'aire
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v)
    for k in range(3): np.add.at(n, f[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def sol(f_, v, f, C):                                               # le maillage du sol d'un carré de côté C, avec ses parois et sa jupe : assembler.py et revetement.py
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); raide = g[:, 2] / np.maximum(np.linalg.norm(g, axis=1), 1e-9) < .45; fp = f[~raide]; w = v[f[raide]].reshape(-1, 3); n = np.concatenate([lisse(v, fp), np.repeat(g[raide] / np.linalg.norm(g[raide], axis=1, keepdims=True), 3, 0)])      # parois de quai : leurs propres sommets, pour une arête nette
    e = np.concatenate([fp[:, [0, 1]], fp[:, [1, 2]], fp[:, [2, 0]]]); c_ = e[:, 0] * len(v) + e[:, 1]; e = e[~np.isin(c_, e[:, 1] * len(v) + e[:, 0])]; au = lambda k: (np.abs(np.abs(v[e[:, 0], k]) - C / 2) < .01) & (np.abs(v[e[:, 0], k] - v[e[:, 1], k]) < .01); e = e[au(0) | au(1)]      # une jupe d'un mètre et demi sous le bord : aucun jour avec le carré voisin
    p0, p1 = v[e[:, 0]], v[e[:, 1]]; bas = np.array([0, 0, 1.5]); jupe = np.stack([p0, p0 - bas, p1, p1, p0 - bas, p1 - bas], 1).reshape(-1, 3); w = np.concatenate([w, jupe]); n = np.concatenate([n, np.tile([0., 0, 1], (len(jupe), 1))])
    vv = np.concatenate([v, w]); ff = np.concatenate([fp.ravel(), len(v) + np.arange(len(w))]); ecrit(f_, vv, np.column_stack([vv[:, 0] / C + .5, .5 - vv[:, 1] / C]), n, np.ones(len(vv)), np.zeros(len(vv), int), ff, [{"m": "sol", "a": 0, "n": len(ff)}])
