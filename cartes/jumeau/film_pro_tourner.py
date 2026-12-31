"""Tourne les prises de film_pro.json, une par lancement, derrière garde.py. Reprend où il s'était arrêté : une prise déjà bonne n'est refaite que si son plan a changé.

  .venv/bin/python -I cartes/jumeau/film_pro_tourner.py photos [nom…]      trois photos par prise (début, milieu, fin) dans data/jumeau/atelier/film/photos/
  .venv/bin/python -I cartes/jumeau/film_pro_tourner.py film [nom…]        les prises, dans data/jumeau/atelier/film/prises/ : <nom>.mp4, et <nom>.json (empreinte du plan, contrôle, messages de la page)
  .venv/bin/python -I cartes/jumeau/film_pro_tourner.py planche            prises/ en une planche d'images, data/jumeau/atelier/film/planche_prises.jpg
  .venv/bin/python -I cartes/jumeau/film_pro_tourner.py etat               ce qui est fait, et ce que dit le contrôle
Option : --refais (même si la prise est bonne). La page est servie par http://localhost:8765/jumeau/ (python3 -m http.server 8765 -d app/site).
"""
import datetime, hashlib, json, os, shutil, subprocess, sys, time
import numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); A = os.path.join(RACINE, "data", "jumeau", "atelier", "film"); PRISES, PHOTOS = os.path.join(A, "prises"), os.path.join(A, "photos"); PAGE = "http://localhost:8765/jumeau/"; IPS = 25
PLANS = json.load(open(os.path.join(ICI, "film_pro.json"))); os.makedirs(PRISES, exist_ok=True); os.makedirs(PHOTOS, exist_ok=True)
fixe = lambda p: p["nom"][:2] in ("P_", "V_"); nuage = lambda p: ["--nuage=" + os.path.join(A, "nuage.bin")] if "nuage" in p else []
empreinte = lambda p: hashlib.sha1(json.dumps(p, sort_keys=True).encode()).hexdigest()[:12]


def filmer(*a):
    """Un lancement de filmer.mjs, à son tour ; rend (réussi, ce qu'il a dit)."""
    while True:
        r = subprocess.run([sys.executable, "-I", os.path.join(RACINE, "data", "jumeau", "atelier", "garde.py"), "seul", "node", os.path.join(ICI, "filmer.mjs"), *a], cwd=RACINE, capture_output=True, text=True)
        if r.returncode != 75: return r.returncode == 0, (r.stdout + r.stderr).strip()
        print("  pas de place, on réessaie", flush=True); time.sleep(20)


def lit(f, l=320, h=180):
    r = subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-i", f, "-vf", f"scale={l}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout; return np.frombuffer(r, np.uint8).reshape(-1, h, l, 3).astype(np.float32)


def controle(p, f):
    """Durée, images noires, images figées, sauts (une image qui change bien plus que ses voisines : un quartier apparu d'un coup, une image déchirée)."""
    x = lit(f); d = np.abs(np.diff(x, axis=0)).mean((1, 2, 3)); n = round(p["s"] * IPS); r = []; lum = x.mean((1, 2, 3))
    if len(x) != n: r.append(f"{len(x)} images au lieu de {n}")
    if (lum < 6).any(): r.append(f"{int((lum < 6).sum())} images noires")
    g = d < .012; suite = m = 0
    for k in g: suite = suite + 1 if k else 0; m = max(m, suite)
    if m >= 3: r.append(f"{m} images figées de suite")
    for i in range(len(d)):
        v = np.r_[d[max(0, i - 4):i], d[i + 1:i + 5]]; q = float(np.median(v))
        if d[i] > 2.2 * q + 1.2: r.append(f"saut à l'image {i + 1} ({d[i]:.1f} contre {q:.1f})")
    return {"images": len(x), "lumiere": [round(float(lum.min()), 1), round(float(lum.max()), 1)], "mouvement": [round(float(d.min()), 2), round(float(np.median(d)), 2), round(float(d.max()), 2)], "alertes": r}


def fiche(p): f = os.path.join(PRISES, p["nom"] + ".json"); return json.load(open(f)) if os.path.exists(f) else None


def film(noms, refais):
    for p in PLANS:
        n = p["nom"]
        if noms and n not in noms: continue
        p = next(q for q in json.load(open(os.path.join(ICI, "film_pro.json"))) if q["nom"] == n)      # le plan a pu changer pendant les prises d'avant
        ext = ".png" if p.get("png") else ".jpg" if fixe(p) else ".mp4"; but = os.path.join(PRISES, n + ext); v = fiche(p)
        if v and v["plan"] == empreinte(p) and os.path.exists(but) and not refais: print("déjà fait :", n, flush=True); continue
        if shutil.disk_usage(RACINE).free < 9e9: sys.exit("moins de 9 Go libres sur le disque : arrêt")
        c = os.path.join(PRISES, "en_cours"); shutil.rmtree(c, ignore_errors=True); os.makedirs(c); t = time.time()
        q = ["photos", "--large=2560", "--haut=1440", "--qualite=97"] if n[:2] == "P_" else ["photos"] if fixe(p) else ["film", "--mp4=1", "--double=1", "--crf=10", "--qualite=97"]
        ok, dit = filmer(q[0], os.path.join(ICI, "film_pro.json"), c, PAGE, "--plan=" + n, *q[1:], *nuage(p)); f = os.path.join(c, n + ext)
        if not ok or not os.path.exists(f): print("RATÉ", n, dit[-600:], flush=True); continue
        k = {} if fixe(p) else controle(p, f); os.replace(f, but); shutil.rmtree(c, ignore_errors=True)
        json.dump({"plan": empreinte(p), "tourne": datetime.datetime.now().isoformat(timespec="seconds"), "debut": p.get("debut"), "s": p["s"], "controle": k, "dit": dit.splitlines()}, open(os.path.join(PRISES, n + ".json"), "w"), ensure_ascii=False, indent=1)
        print(f"{n} : {time.time() - t:.0f} s, {os.path.getsize(but) / 1e6:.0f} Mo", k.get("alertes") or "", " | ".join(l.strip() for l in dit.splitlines() if "ATTENTION" in l or "page" in l and "prête" not in l), flush=True)


def photos(noms):
    for p in PLANS:
        n = p["nom"]
        if fixe(p) or noms and n not in noms: continue
        L = [".1", ".5", ".9"]
        for a in ([[x] for x in L] if n == "S_foule" else [L]):
            ok, dit = filmer("photos", os.path.join(ICI, "film_pro.json"), PHOTOS, PAGE, "--plan=" + n, "--a=" + ",".join(a), *nuage(p))
            if len(a) == 1 and ok: os.replace(os.path.join(PHOTOS, n + ".jpg"), os.path.join(PHOTOS, f"{n}_{a[0]}.jpg"))
            print(n, "photographiée" if ok else "RATÉE " + dit[-500:], " | ".join(l.strip() for l in dit.splitlines() if "ATTENTION" in l or "page dit" in l or "page :" in l), flush=True)


def planche():
    from PIL import Image, ImageDraw, ImageFont
    w, h = 480, 270; L = [p for p in PLANS if p["nom"][0] != "V"]; f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20); V = []
    for p in L:
        n = p["nom"]
        if fixe(p):
            q = os.path.join(PRISES, n + ".jpg"); I = [Image.open(q).convert("RGB").resize((w, h))] if os.path.exists(q) else []
        else:
            q = os.path.join(PRISES, n + ".mp4"); x = lit(q, w, h).astype(np.uint8) if os.path.exists(q) else []; I = [Image.fromarray(x[round(a * (len(x) - 1))]) for a in (.1, .5, .9)] if len(x) else []
        V.append((n, p, I))
    col = 2; case = 3 * w + 24; lig = (len(V) + 1) // 2; P = Image.new("RGB", (col * case, lig * (h + 34)), (18, 24, 30)); d = ImageDraw.Draw(P)
    for i, (n, p, I) in enumerate(V):
        x, y = (i // lig) * case + 8, (i % lig) * (h + 34); d.text((x, y + 7), f"{n}   " + ("photo" if fixe(p) else f"{p['s']:.2f} s, dès {p['debut']:.2f} s").replace(".", ",") + ("" if I else "   MANQUE"), font=f, fill=(235, 238, 240))
        for k, im in enumerate(I): P.paste(im, (x + k * w, y + 32))
    P.save(os.path.join(A, "planche_prises.jpg"), quality=88); print("planche :", P.size)


if __name__ == "__main__":
    q = [a for a in sys.argv[2:] if not a.startswith("--")]; quoi = sys.argv[1] if len(sys.argv) > 1 else "etat"
    assert set(q) <= {p["nom"] for p in PLANS}, set(q) - {p["nom"] for p in PLANS}
    if quoi == "photos": photos(q)
    elif quoi == "film": film(q, "--refais" in sys.argv)
    elif quoi == "planche": planche()
    else:
        for p in PLANS: v = fiche(p); print(f"{p['nom']:16}", "à faire" if not v else ("bonne" if v["plan"] == empreinte(p) else "PLAN CHANGÉ"), "" if not v else v["controle"].get("alertes") or "", "" if not v else [l for l in v["dit"] if "ATTENTION" in l or "attendu" in l])
