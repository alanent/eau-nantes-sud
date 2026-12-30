"""Range mieux, sans perte visible, les maillages de fichiers.py (*.bin) et les glb gzip (*.glb.bin). Lus par serre.js, qui rend ce que rendait la lecture d'avant.
Usage : python serre.py entree sortie [fin]   (« fin » : uv des glb au bit près et images non touchées)
Fichier : gzip de [uint32 taille, JSON d'en-tête, colonnes]. Une colonne : entiers, repliés (0,-1,1,-2…) et rangés octet par octet ; en écarts ou non ; avec ou sans renvois aux 64 dernières valeurs.
Le tableau « c » de l'en-tête dit, colonne après colonne, [nombre, octets par valeur, 1 écarts + 2 repliés + 4 renvois, nombre de valeurs neuves]."""
import gzip, io, json, sys
import numpy as np

z = lambda b: len(gzip.compress(b, 6))
sep = lambda a: np.ascontiguousarray(a).reshape(-1, 1).view("u1").T.tobytes()


def renvois(cles, lim=64):                                          # 0 : valeur neuve ; k : la k-ième dans la liste « dernière vue d'abord »
    L, r, neuf = [], bytearray(len(cles)), []
    for i, k in enumerate(cles):
        try: j = L.index(k); r[i] = j + 1; del L[j]
        except ValueError: neuf.append(i)
        L.insert(0, k)
        if len(L) > lim: L.pop()
    return bytes(r), neuf


class Sac:                                                          # les colonnes d'un fichier
    def __init__(self): self.c, self.o = [], []
    def met(self, a, ref=True):
        a = np.asarray(a).astype("i8").ravel(); assert not len(a) or (a.min() >= -2 ** 31 and a.max() < 2 ** 31); l = []
        for m in ((0, 4) if ref and len(a) else (0,)):
            r, v = b"", a
            if m: r, k = renvois(a.tolist()); v = a[k]
            for e in (0, 1):
                d = np.diff(v, prepend=0) if e else v; d = (d + 2 ** 31) % 2 ** 32 - 2 ** 31
                for p in ((2,) if len(d) and d.min() < 0 else (0, 2)[:1 if len(d) else 1]):
                    q = np.where(d < 0, -2 * d - 1, 2 * d) if p else d; w = 1 if not len(q) or q.max() < 256 else 2 if q.max() < 65536 else 4; b = r + sep(q.astype(f"<u{w}")); l.append((z(b), [len(a), w, e + p + m, len(v)], b))
        _, c, b = min(l, key=lambda x: x[0]); self.c.append(c); self.o.append(b)
    def groupe(self, A):                                            # colonnes liées (couleur, position…) : renvois sur la ligne entière, ou colonne par colonne
        A = np.asarray(A).astype("i8"); s1 = Sac(); [s1.met(A[:, k]) for k in range(A.shape[1])]; r, n = renvois(list(map(tuple, A.tolist())), 250); s2 = Sac(); s2.met(np.frombuffer(r, "u1"), False); [s2.met(A[n, k]) for k in range(A.shape[1])]
        t = z(b"".join(s2.o)) < z(b"".join(s1.o)); s = s2 if t else s1; self.c.append([len(A), 0, int(t), len(n)]); self.o.append(b""); self.c += s.c; self.o += s.o
    def ecrit(self, f, h):
        t = json.dumps({**h, "c": self.c}, separators=(",", ":"), ensure_ascii=False).encode(); b = gzip.compress(len(t).to_bytes(4, "little") + t + b"".join(self.o), 9); open(f, "wb").write(b); return len(b)


# ------------------------------------------------------------------ les maillages de fichiers.py
def lit(f):
    b = gzip.open(f).read(); t = int.from_bytes(b[:4], "little"); h = json.loads(b[4:4 + t]); o = 4 + t; n, m, s = h["n"], h["ni"], h.get("s"); C = {}
    def prend(k):
        nonlocal o; o += k; return b[o - k:o]
    for k in "xyz":
        q = prend(2 * n)
        if s: d = np.frombuffer(q, "u1").reshape(2, n).T.copy().view("<u2").ravel().astype("i4"); d = (d >> 1) ^ -(d & 1)
        else: d = np.frombuffer(q, "<i2")
        C[k] = (np.cumsum(d, dtype="i8") + 32768) % 65536 - 32768
    for k in ("u", "v", "num"): C[k] = np.cumsum(np.frombuffer(prend(2 * n), "<u2"), dtype="i8") % 65536
    if not h.get("plat"):
        for k in ("nx", "ny", "nz"): C[k] = np.frombuffer(prend(n), "i1").astype("i8")
    C["jour"] = np.frombuffer(prend(n), "u1").astype("i8"); o += -o % 4; q = prend(4 * m); d = (np.frombuffer(q, "u1").reshape(4, m).T.copy().view("<u4").ravel() if s else np.frombuffer(q, "<u4")).astype("i8"); C["ind"] = np.cumsum(d == 0) - (d == 0) - d; assert o == len(b)
    return h, C


def parcours(tr, N, morceaux):
    """De proche en proche : chaque triangle est décrit par l'arête qu'il partage avec un triangle déjà connu. Signes : 0 rien derrière l'arête, 1 sommet neuf, 2 et 3 le voisin sur le bord, 4 sommet désigné (« loin »), 5 nouveau départ.
    Rend signes, loin, ordre des sommets, voisins (a, b, c) de chaque sommet neuf, triangles [n° d'origine, a, b, d, n° du parent]."""
    neuf, ordre, sym, loin, vois, T = [-1] * N, [], [], [], [], []; tr = tr.tolist()
    for t0, t1 in morceaux:
        he, fait, emis, sort, entre, Q = {}, set(), set(), {}, {}, []
        for t in range(t0, t1):
            a, b, c = tr[t]
            for e in ((a, b), (b, c), (c, a)): he.setdefault(e, []).append(t)
        def pose(a, b, c, t, par):
            k = len(T); T.append((t, a, b, c, par)); l = ((a, b, c), (b, c, a), (c, a, b))
            for u, v, _ in l: emis.add((u, v))
            for u, v, w in l:
                if (v, u) not in emis: sort[u] = v; entre[v] = u; Q.append((u, v, w, k))
        def voit(v, p):
            if neuf[v] >= 0: return False
            neuf[v] = len(ordre); ordre.append(v); vois.append(p); return True
        for g in range(t0, t1):
            if g in fait: continue
            fait.add(g); sym.append(5); p = []
            for v in tr[g]:
                d = len(ordre) - neuf[v] if neuf[v] >= 0 else 0; loin.append(d); der = p[-1] if p else ordre[-1] if ordre else v; voit(v, (der,) * 3); p.append(v)
            pose(*tr[g], g, -1)
            while Q:
                a, b, c, par = Q.pop()
                if (b, a) in emis: continue
                t = next((t for t in he.get((b, a), ()) if t not in fait), None)
                if t is None: sym.append(0); continue
                fait.add(t); d = next(v for v in tr[t] if v != a and v != b)
                if voit(d, (a, b, c)): sym.append(1)
                elif sort.get(b) == d: sym.append(2)
                elif entre.get(a) == d: sym.append(3)
                else: sym.append(4); loin.append(len(ordre) - neuf[d])
                pose(b, a, d, t, par)
    return sym, loin, np.array(ordre, "i8"), np.array(vois, "i8"), np.array(T, "i8")


def positions(S, P, ordre, vois):                                   # x, y, z d'un sommet neuf, d'après les deux bouts a et b de l'arête : égal à a, à b, ou écart au milieu
    p, a, b = P[ordre], P[vois[:, 0]], P[vois[:, 1]]; m = (a + b) >> 1; i0 = ordre[0]; m[0] = a[0] = b[0] = 0
    ex = np.where((p[:, :2] == a[:, :2]).all(1), 1, np.where((p[:, :2] == b[:, :2]).all(1), 2, 0)); ez = np.where(p[:, 2] == a[:, 2], 1, np.where(p[:, 2] == b[:, 2], 2, 0)); S.met(ex + 3 * ez, False); d = (p - m + 32768) % 65536 - 32768; S.met(d[ex == 0, 0]); S.met(d[ex == 0, 1]); S.met(d[ez == 0, 2])


def normales(p, T, pas, pasz):                                      # en entiers jusqu'à la racine : la page retrouve exactement les mêmes
    q = p.astype("f8"); a, b, c = q[T[:, 0]], q[T[:, 1]], q[T[:, 2]]; g = np.cross(b - a, c - a); n = np.zeros_like(q)
    for k in range(3): np.add.at(n, T[:, k], g)
    n = n * [pasz, pasz, pas]; l = np.sqrt(n[:, 0] * n[:, 0] + n[:, 1] * n[:, 1] + n[:, 2] * n[:, 2]); l[l == 0] = 1; return np.floor(n / l[:, None] * 127 + .5).astype("i8")


def maillage(f, dst, boites=None):
    h, C = lit(f); P = np.column_stack([C[k] for k in "xyz"]); I = C["ind"].reshape(-1, 3); S = Sac(); H = {k: h[k] for k in ("pas", "pasz")}; M = [(m["a"] // 3, (m["a"] + m["n"]) // 3) for m in h["morceaux"]]; sol = all(m["m"] == "sol" or "p" in m for m in h["morceaux"])
    if h.get("plat"):                                               # bâtiments du lointain : sommets soudés, puis dédoublés par face ; une couleur et un numéro par face
        U, w = np.unique(P, axis=0, return_inverse=True); W = w.ravel()[I]; ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2]); I, W = I[ok], W[ok]; M = [(int(ok[:a].sum()), int(ok[:b].sum())) for a, b in M]
        sym, loin, ordre, vois, T = parcours(W, len(U), M); S.met(sym, False); S.met(loin); positions(S, U, ordre, vois)
        coin = [{int(w): int(i) for w, i in zip(W[t], I[t])} for t in range(len(I))]; lie = [0 if p < 0 else int(coin[t][a] == coin[T[p, 0]][a] and coin[t][b] == coin[T[p, 0]][b]) for t, a, b, d, p in T.tolist()]; S.met([x for x, p in zip(lie, T[:, 4]) if p >= 0], False)
        A = np.column_stack([C[k] for k in ("u", "v", "num")]); face = np.array([I[t][0] for t, x in zip(T[:, 0], lie) if not x]); S.met(A[face, 2]); S.groupe(A[face, :2]); assert (C["jour"] == 255).all(); H["g"] = "bati"
        H["n"] = len(U); H["ns"] = int(3 * len(I) - 2 * sum(lie))
    elif sol:                                                       # sols : uv et normales recalculés d'après les positions, reste corrigé
        sym, loin, ordre, vois, T = parcours(I, h["n"], M); S.met(sym, False); S.met(loin); positions(S, P, ordre, vois); G = normales(P, I, h["pas"], h["pasz"]); N = np.column_stack([C[k] for k in ("nx", "ny", "nz")]); D = (N - G)[ordre]; q = 3 if boites else 1; H["pn"] = q; D = np.sign(D) * ((abs(D) + q // 2) // q); [S.met(D[:, k], False) for k in range(3)]      # au loin, normales au tiers de leur finesse : moins de 0,8° d'écart
        B = np.zeros((h["n"], 4)); bo = [boites[m["p"]] if boites else [-250, -250, 250, 250] for m in h["morceaux"]]
        for m, (a, b), q in reversed(list(zip(h["morceaux"], M, bo))): B[I[a:b].ravel()] = q
        x, y = P[:, 0] * h["pas"], -P[:, 1] * h["pas"]; g = lambda v: np.floor(np.clip(v, 0, 1) * 65535 + .5).astype("i8"); eu, ev = ((C["u"] - g((x - B[:, 0]) / (B[:, 2] - B[:, 0])))[ordre], (C["v"] - g((y - B[:, 1]) / (B[:, 3] - B[:, 1])))[ordre])
        if boites: assert max(abs(eu).max(), abs(ev).max()) < 8, (abs(eu).max(), abs(ev).max())      # au loin, l'écart tient au pas des positions (8 cm) : on suit la position
        else: S.met(eu, False); S.met(ev, False)
        assert (C["jour"] == 255).all() and not C["num"].any(); H.update(g="sol", n=h["n"], **({"b": boites} if boites else {}))
    else:                                                           # bâtiments d'un carré : l'ordre reste, les renvois font le travail
        S.groupe(P[:, :2]); S.met(P[:, 2]); [S.met(C[k]) for k in ("u", "v", "num")]; S.groupe(np.column_stack([C[k] for k in ("nx", "ny", "nz")])); S.met(C["jour"]); d = C["ind"]; S.met(np.maximum.accumulate(np.r_[-1, d[:-1]]) + 1 - d); H.update(g="murs", n=h["n"]); M = [(m["a"] // 3, (m["a"] + m["n"]) // 3) for m in h["morceaux"]]
    H["morceaux"] = [{**m, "a": 3 * a, "n": 3 * (b - a)} for m, (a, b) in zip(h["morceaux"], M)]; return S.ecrit(dst, H)


# ------------------------------------------------------------------ les glb
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


PAS = {"TEXCOORD_0": 4096, "POSITION": 8192, "NORMAL": 127, "iTRANSLATION": 1024, "iROTATION": 32767, "i_COLOR_0": 1023}      # finesse gardée quand le glb porte des réels (arbres d'un mètre de haut, agrandis vingt fois : un millimètre) ; l’échelle des copies reste au bit près, car elle vaut quelques cent-millièmes


def glb(f, dst, fin=False, image=None):
    b = f if isinstance(f, bytes) else gzip.open(f).read(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); bl = b[28 + n:]; genre = {}
    for m in j["meshes"]:
        for p in m["primitives"]:
            for a, i in p["attributes"].items(): genre[i] = a
            if "indices" in p: genre[p["indices"]] = "IND"
    for q in j["nodes"]:
        for a, i in q.get("extensions", {}).get("EXT_mesh_gpu_instancing", {}).get("attributes", {}).items(): genre[i] = "i" + a
    G, S = {}, Sac(); assert len({a["bufferView"] for a in j["accessors"]}) == len(j["accessors"])
    for i, a in enumerate(j["accessors"]):
        v = j["bufferViews"][a["bufferView"]]; c, t = NC[a["type"]], CT[a["componentType"]]; w = np.dtype(t).itemsize * c; s = v.get("byteStride") or w; o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        A = np.lib.stride_tricks.as_strided(np.frombuffer(bl, "u1")[o:], (a["count"], w), (s, 1)).copy().view(t).reshape(-1, c); G.setdefault((genre[i], a["componentType"], c, bool(a.get("normalized")), v.get("byteStride", 0)), []).append((i, A))
    g_ = []
    for (g, ct, c, no, st), l in G.items():
        X = np.concatenate([a for _, a in l]); e = 0
        if g == "IND": X = np.concatenate([np.maximum.accumulate(np.r_[-1, a.ravel().astype("i8")[:-1]]) + 1 - a.ravel() for _, a in l])[:, None]
        elif ct == 5126:                                            # réels : au pas PAS, ou gardés au bit près
            e = 0 if fin else PAS.get(g, 0); X = np.round(X.astype("f8") * e).astype("i8") if e else X.copy().view("<i4")
        elif g == "COLOR_0" and ct == 5123 and not fin: X = np.round(X / 257).astype("i8") * 257      # une couleur sur 16 bits n'a que 8 bits utiles
        g_.append([g, ct, c, int(no), st, e, [i for i, _ in l], [len(a) for _, a in l]]); (S.groupe if c > 1 else S.met)(X)
    im = []
    for x in j.get("images", []):
        v = j["bufferViews"][x.pop("bufferView")]; d = bl[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; mt = x["mimeType"]
        if image and not fin: d, mt = image(x["name"], d, mt)
        x["mimeType"] = mt; im.append(len(d)); S.o.append(d)
    for k in ("accessors", "bufferViews", "buffers"): j.pop(k)
    return S.ecrit(dst, {"g": "glb", "j": j, "a": g_, "im": im})


def fichier(e, s, fin=False):
    if e.endswith(".glb.bin"): from images import image; return glb(e, s, fin, image)
    return maillage(e, s, [p["b"] for p in json.load(open(e.replace("sol.bin", "ile.json")))["photos"]] if e.endswith("ile/sol.bin") else None)


if __name__ == "__main__":
    import os; e, s = sys.argv[1:3]; t = fichier(e, s, "fin" in sys.argv); print(os.path.basename(e), os.path.getsize(e), "->", t, f"{t / os.path.getsize(e):.0%}")
