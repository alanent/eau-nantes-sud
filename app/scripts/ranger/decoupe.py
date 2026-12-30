"""Coupe un glb de monuments ou de ponts en morceaux par case de COTE mètres, pour n'en charger que ce que l'image montre. Un monument et ses parties répétées restent ensemble.
coupe(fichier.glb.bin) rend [(nom de la case, glb en octets, [x0, z0, x1, z1], haut)]. Les cinq modèles de mâts d'éclairage d'emblemes_ile vont dans la case « mats » : un exemplaire de chacun, la page les répète elle-même."""
import gzip, json, re
import numpy as np
COTE = 750
CT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}; PLEIN = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}


def lit(f): b = gzip.open(f).read(); n = int.from_bytes(b[12:16], "little"); return json.loads(b[20:20 + n]), b[28 + n:]


def colonne(j, bl, i):
    a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; c, t = NC[a["type"]], CT[a["componentType"]]; w = np.dtype(t).itemsize * c
    r = np.lib.stride_tricks.as_strided(np.frombuffer(bl, "u1")[v.get("byteOffset", 0) + a.get("byteOffset", 0):], (a["count"], w), (v.get("byteStride") or w, 1)).copy().view(t).reshape(-1, c).astype("f8"); return np.maximum(r / PLEIN[a["componentType"]], -1) if a.get("normalized") else r


def tourne(q, p):                                                   # p tourné par les quaternions q (n, 4) ; rend (n, m, 3)
    u, w = q[:, None, :3], q[:, None, 3:]; p = np.broadcast_to(p, (len(q),) + p.shape[-2:]); return p + 2 * np.cross(u, np.cross(u, p) + w * p)


def etendue(j, bl, n):                                              # la boîte d'un nœud, copies comprises
    m = j["meshes"][n["mesh"]]; assert not n.get("children") and "matrix" not in n; lo = np.min([j["accessors"][p["attributes"]["POSITION"]]["min"] for p in m["primitives"]], 0); hi = np.max([j["accessors"][p["attributes"]["POSITION"]]["max"] for p in m["primitives"]], 0)
    no = j["accessors"][m["primitives"][0]["attributes"]["POSITION"]]; k = PLEIN[no["componentType"]] if no.get("normalized") else 1; P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) / k; g = n.get("extensions", {}).get("EXT_mesh_gpu_instancing", {}).get("attributes")
    if g: L = {a: colonne(j, bl, i) for a, i in g.items() if a in ("TRANSLATION", "ROTATION", "SCALE")}; c = len(next(iter(L.values()))); P = (tourne(L.get("ROTATION", np.tile([0, 0, 0, 1.], (c, 1))), P[None] * L.get("SCALE", np.ones((c, 3)))[:, None]) + L.get("TRANSLATION", np.zeros((c, 3)))[:, None]).reshape(-1, 3)
    P = tourne(np.array([n.get("rotation", [0, 0, 0, 1])], "f8"), P * n.get("scale", [1, 1, 1]))[0] + n.get("translation", [0, 0, 0]); return P.min(0), P.max(0)


def extrait(j, bl, garde):                                          # un glb qui ne contient que ces nœuds et ce dont ils ont besoin
    N = {k: v for k, v in j.items() if k not in ("nodes", "scenes", "meshes", "materials", "textures", "images", "accessors", "bufferViews", "buffers")}; T = {k: {} for k in ("meshes", "materials", "textures", "images", "accessors")}
    num = lambda k, i: T[k].setdefault(i, len(T[k])); nd = json.loads(json.dumps([j["nodes"][i] for i in garde]))
    for n in nd:
        n["mesh"] = num("meshes", n["mesh"]); g = n.get("extensions", {}).get("EXT_mesh_gpu_instancing", {}).get("attributes", {})
        for a in g: g[a] = num("accessors", g[a])
    M = json.loads(json.dumps([j["meshes"][i] for i in T["meshes"]]))
    for m in M:
        for p in m["primitives"]:
            for a in p["attributes"]: p["attributes"][a] = num("accessors", p["attributes"][a])
            p["indices"] = num("accessors", p["indices"])
            if "material" in p: p["material"] = num("materials", p["material"])
    m2 = json.loads(json.dumps([j["materials"][i] for i in T["materials"]]))
    def tex(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k.endswith("Texture") and isinstance(v, dict) and "index" in v: v["index"] = num("textures", v["index"])
                else: tex(v)
    [tex(m) for m in m2]; X = json.loads(json.dumps([j["textures"][i] for i in T["textures"]]))
    for t in X: assert set(t) <= {"source", "sampler", "name"}, t; t["source"] = num("images", t["source"])
    V, o, z = [], 0, []
    def vue(v):
        nonlocal o; b = bl[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; V.append({**v, "byteOffset": o}); z.append(b + bytes(-len(b) % 4)); o += len(z[-1]); return len(V) - 1
    A = [{**j["accessors"][i], "bufferView": vue(j["bufferViews"][j["accessors"][i]["bufferView"]])} for i in T["accessors"]]; I = [{**j["images"][i], "bufferView": vue(j["bufferViews"][j["images"][i]["bufferView"]])} for i in T["images"]]
    N.update(nodes=nd, scenes=[{**j["scenes"][0], "nodes": list(range(len(nd)))}], meshes=M, materials=m2, accessors=A, bufferViews=V, buffers=[{"byteLength": o}])
    if X: N.update(textures=X, images=I)
    else: N.pop("samplers", 0)
    t = json.dumps(N, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); b = b"".join(z); k = lambda v: v.to_bytes(4, "little"); return b"glTF" + k(2) + k(28 + len(t) + len(b)) + k(len(t)) + b"JSON" + t + k(len(b)) + b"BIN\0" + b


def coupe(f, cote=COTE):
    j, bl = lit(f); R = j["scenes"][0]["nodes"]; E = {i: etendue(j, bl, j["nodes"][i]) for i in R}; nom = {i: j["nodes"][i].get("name", "") for i in R}; tete = [i for i in R if "extensions" not in j["nodes"][i]]; C, vus = {}, set()
    for i in R:
        if m := re.match(r"eclairage_([a-z]+)_", nom[i]):
            if m[1] not in vus: vus.add(m[1]); C.setdefault("mats", []).append(i)
            continue
        t = max((k for k in tete if nom[i].startswith(nom[k])), key=lambda k: len(nom[k]), default=i); a, b = E[t]; C.setdefault("{:.0f}_{:.0f}".format(*[(a[k] + b[k]) // 2 // cote for k in (0, 2)]), []).append(i)
    S = []
    for c, l in sorted(C.items()): a, b = np.min([E[i][0] for i in l], 0), np.max([E[i][1] for i in l], 0); S.append((c, extrait(j, bl, l), [-2e4, -2e4, 2e4, 2e4] if c == "mats" else [round(float(v), 1) for v in (a[0], a[2], b[0], b[2])], round(float(b[1]), 1)))
    assert sum(len(l) for l in C.values()) + sum(nom[i].startswith("eclairage_") for i in R) - len(vus) == len(R); return S


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        for c, b, bo, h in coupe(f): print(f.split("/")[-1], c, len(b), bo, h)
