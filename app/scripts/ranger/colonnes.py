"""Les fichiers « colonnes » (circulation/*.bin), mieux rangés sans perte : python colonnes.py sortie fichiers…
Dans marche.bin chaque liaison entre deux bouts de chemin est écrite deux fois (a vers b, b vers a) : une seule suffit, serre.js refait l'autre."""
import os
from serre import *


def lis(f):
    b = gzip.open(f).read(); n = int.from_bytes(b[:4], "little"); h = json.loads(b[4:4 + n]); o = 4 + n; C = {}
    for k, t, m in h["cols"]: a = np.frombuffer(b, t, m, o); C[k] = a; o += a.nbytes; o += -o % 4
    return h, C


def range_(f, dst):
    h, C = lis(f); S = Sac(); C = dict(C)
    if "lien" in C:
        nl = C["nl"].astype("i8"); src = np.repeat(np.arange(len(nl)), nl); v = C["lien"].astype("i8") + 2 * src; b = v >> 1; t = set(zip(src.tolist(), v.tolist())); assert all((x >> 1, 2 * a + (x & 1)) in t for a, x in t) and (b != src).all(); k = b > src; C["lien"] = 2 * (b[k] - src[k] - 1) + (v[k] & 1); C["nl"] = np.bincount(src[k], minlength=len(nl)); h["moitie"] = 1
    for a in C.values(): S.met(a)
    return S.ecrit(dst, h)


if __name__ == "__main__":
    for f in sys.argv[2:]: d = sys.argv[1] + "/" + os.path.basename(f); print(os.path.basename(f), os.path.getsize(f), "->", range_(f, d))
