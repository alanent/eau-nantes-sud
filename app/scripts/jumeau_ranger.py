"""Range les gros fichiers du jumeau pour qu'ils pèsent deux à trois fois moins, sans changer ce qu'on voit. Lancé par jumeau_avant_publication.py ; les scripts d'assemblage (cartes/jumeau/) ne changent pas.

    .venv/bin/python -I app/scripts/jumeau_ranger.py [--site=dossier du jumeau] [--controle] [--lot=200 : au plus 200 fichiers, les plus utiles à l'ouverture d'abord ; à relancer jusqu'à « 0 restent »] [--adopte : garde les versions déjà là si elles se relisent bien]

À côté de chaque fichier d'origine, il écrit sa version « _r », celle que la page demande (serre.js la lit) :
  tuiles/*/sol.bin, tuiles/*/bati.bin, tuiles/ile/bati_*.bin, arbres.glb.bin       -> sol_r.bin, bati_r.bin, bati_19_r.bin, arbres_r.glb.bin
  tuiles/ile/ponts.glb.bin et emblemes*.glb.bin                                   -> coupés par case de 750 m : ponts_1_-2_r.glb.bin… ; leur liste va dans tuiles/ile/ile_r.json, copie de ile.json
  tuiles/*/toits_bord_2048.webp                                                    -> toits_bord_1024.webp
  circulation/*.bin                                                                -> reseau_r.bin…
Ne refait que ce qui a changé, d'après l'empreinte de chaque original (jumeau_ranger.json, à garder dans git). Chaque fichier est relu par serre.js et comparé à l'original ; s'il ne se relit pas bien, il n'est pas gardé, et la page prend l'original.
Mac de 16 Go : deux programmes à la fois, moins de 1,5 Go en tout. À lancer derrière data/jumeau/atelier/garde.py seul, par lots."""
import glob, gzip, hashlib, json, multiprocessing, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ICI + "/ranger"); OPT = dict(a[2:].partition("=")[::2] for a in sys.argv[1:] if a.startswith("--"))
SITE = os.path.abspath(OPT.get("site") or ICI + "/../site/jumeau"); TIMBRES = OPT.get("timbres") or ICI + "/jumeau_ranger.json"; RECETTE = "1"      # RECETTE : à augmenter si la façon de ranger change, pour tout refaire
rr = lambda p: re.sub(r"(\.glb)?\.bin$", r"_r\g<0>", p)
empreinte = lambda p: hashlib.sha256(open(f"{SITE}/{p}", "rb").read()).hexdigest()[:16]


def travaux():                                                       # original -> ses versions rangées, ou None quand la liste dépend de son contenu (monuments et ponts)
    L = {}; g = lambda m: sorted(os.path.relpath(f, SITE) for f in glob.glob(f"{SITE}/{m}") if "_r." not in f)
    for p in g("tuiles/*/sol.bin") + g("tuiles/*/bati.bin") + g("tuiles/ile/bati_*.bin") + g("tuiles/ile/arbres.glb.bin") + g("circulation/*.bin"): L[p] = [rr(p)]
    for p in g("tuiles/*/toits_bord_2048.webp"): L[p] = [p.replace("_2048", "_1024")]
    for p in g("tuiles/ile/ponts.glb.bin") + g("tuiles/ile/emblemes*.glb.bin"): L[p] = None
    return L


def relit(a, b, circ=False):                                         # relecture par le lecteur de la page
    r = subprocess.run(["node", ICI + "/ranger/" + ("verifie_colonnes.mjs" if circ else "verifie.mjs"), a, b], capture_output=True, text=True, env={**os.environ, "SERRE": SITE + "/serre.js"}); t = (r.stdout + r.stderr).strip()
    return r.returncode == 0 and ("différentes : 0 " in t if circ else "structure identique" in t or "manquants 0 | en trop 0" in t or a.endswith("ile/sol.bin") and "45.00%" not in t and "uv : au plus 5/" in t), t


def un(p):
    from serre import fichier, glb
    e = f"{SITE}/{p}"; s = rr(e)
    try:
        if p.endswith(".webp"):
            from PIL import Image; d = e.replace("_2048", "_1024"); "adopte" in OPT and os.path.exists(d) or Image.open(e).resize((1024, 1024), Image.LANCZOS).save(d, "WEBP", quality=76, method=6); return p, [p.replace("_2048", "_1024")], None, ""
        if p.startswith("circulation/"): from colonnes import range_; "adopte" in OPT and os.path.exists(s) or range_(e, s); ok, t = relit(e, s, True)
        elif re.search(r"/(ponts|emblemes[^/]*)\.glb", p):
            from decoupe import coupe; from images import image; noms, liste, ok, t = [], [], True, ""
            for c, b, bo, h in coupe(e):
                f = p.replace(".glb.bin", f"_{c}_r.glb.bin"); tmp = f"{SITE}/{f}.tmp.gz"; open(tmp, "wb").write(gzip.compress(b, 1)); glb(b, f"{SITE}/{f}", False, image); o, t = relit(tmp, f"{SITE}/{f}"); ok &= o; os.remove(tmp); noms.append(f); liste.append({"f": os.path.basename(f)[:-4].replace("_r.glb", ".glb"), "b": bo, "h": h})
                if not ok: break
            if not ok: [os.remove(f"{SITE}/{f}") for f in noms]
            return p, noms if ok else [], liste if ok else None, "" if ok else t[:300]
        else: "adopte" in OPT and os.path.exists(s) or fichier(e, s); ok, t = relit(e, s)
        if not ok: os.remove(s)
        return p, [rr(p)] if ok else [], None, "" if ok else t[:300]
    except Exception as x: return p, [], None, f"{type(x).__name__} {x}"


def main():
    try: T = json.load(open(TIMBRES))
    except OSError: T = {}
    if T.get("recette") != RECETTE: T = {"recette": RECETTE, "f": {}}
    F, W = T["f"], travaux(); H = {p: empreinte(p) for p in W}; faire = [p for p in W if F.get(p, {}).get("de") != H[p] or not all(os.path.exists(f"{SITE}/{s}") for s in F[p]["s"])]; vieux = [p for p in F if p not in W]
    if "controle" in OPT:
        if faire or vieux: print(f"{len(faire) + len(vieux)} fichiers à ranger de nouveau :", ", ".join((faire + vieux)[:6]))
        return bool(faire or vieux)
    for p in vieux + [p for p in faire if p in F]:
        for s in F.pop(p)["s"]:
            if os.path.exists(f"{SITE}/{s}"): os.remove(f"{SITE}/{s}")
    faire.sort(key=lambda p: (not re.match(r"tuiles/ile/|circulation/|tuiles/(c22|v3[23]|v[24][23])/", p), p)); reste = 0      # d'abord ce que montre la vue d'ouverture
    if "lot" in OPT: reste = max(len(faire) - int(OPT["lot"]), 0); faire = faire[:int(OPT["lot"])]
    rate = 0; A = B = 0
    def rendus():                                                    # une à une ; les deux programmes repartent à neuf tous les 50 fichiers, pour rendre la mémoire
        for k in range(0, len(faire), 50):
            with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as P: yield from P.map(un, faire[k:k + 50], chunksize=1)
    for i, (p, s, liste, m) in enumerate(rendus(), 1):
        F[p] = {"de": H[p], "s": s, **({"cases": liste} if liste else {})}; A += os.path.getsize(f"{SITE}/{p}"); B += sum(os.path.getsize(f"{SITE}/{x}") for x in s) if s else os.path.getsize(f"{SITE}/{p}")
        if m: rate += 1; print("pas gardé :", p, m, flush=True)
        if i % 50 == 0: json.dump(T, open(TIMBRES, "w"), ensure_ascii=False, separators=(",", ":")); print(f"{i} sur {len(faire)}", flush=True)
    # la liste des monuments et des ponts, case par case
    e = f"{SITE}/tuiles/ile/ile.json"
    if os.path.exists(e):
        I = json.load(open(e)); M = []
        for m in I["modeles"]: q = F.get("tuiles/ile/" + m["f"] + ".bin", {}).get("cases"); M += q or [m]
        I["modeles"] = M; t = json.dumps(I, ensure_ascii=False, separators=(",", ":")); d = e.replace("ile.json", "ile_r.json")
        if not os.path.exists(d) or open(d).read() != t: open(d, "w").write(t)
    json.dump(T, open(TIMBRES, "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True); print(f"{len(faire)} fichiers rangés ({A / 1e6:.1f} -> {B / 1e6:.1f} Mo), {rate} laissés tels quels, {len(W) - len(faire) - reste} déjà à jour, {reste} restent"); return 0


if __name__ == "__main__": sys.exit(main())
