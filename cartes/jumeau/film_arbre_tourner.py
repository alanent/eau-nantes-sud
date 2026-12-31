"""Tourne les prises nouvelles du deuxième film (film_arbre.json), une par lancement, derrière garde.py. Une prise déjà bonne n'est refaite que si son plan a changé.

  .venv/bin/python -I cartes/jumeau/film_arbre_tourner.py film [nom…]      les prises, dans data/jumeau/atelier/film2/prises/ : <nom>.mp4, et <nom>.json (empreinte du plan, contrôle, messages de la page)
  .venv/bin/python -I cartes/jumeau/film_arbre_tourner.py planche          une planche d'images de toutes les prises du film, anciennes et nouvelles : data/jumeau/atelier/film2/planche_prises.jpg
Option : --refais. La page est servie par http://localhost:8765/jumeau/ (python3 -m http.server 8765 -d app/site). Les outils viennent de film_pro_tourner.py.
"""
import datetime, importlib.util, json, os, shutil, sys, time
sys.dont_write_bytecode = True; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI)); A = os.path.join(RACINE, "data", "jumeau", "atelier", "film2"); ANCIEN = os.path.join(RACINE, "data", "jumeau", "atelier", "film"); PRISES = os.path.join(A, "prises"); PLANS = os.path.join(ICI, "film_arbre.json")
s = importlib.util.spec_from_file_location("t", os.path.join(ICI, "film_pro_tourner.py")); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)


def film(noms, refais):
    os.makedirs(PRISES, exist_ok=True)
    for p in json.load(open(PLANS)):
        n = p["nom"]; but = os.path.join(PRISES, n + ".mp4"); f = os.path.join(PRISES, n + ".json"); v = json.load(open(f)) if os.path.exists(f) else None
        if noms and n not in noms: continue
        if v and v["plan"] == T.empreinte(p) and os.path.exists(but) and not refais: print("déjà fait :", n, flush=True); continue
        if shutil.disk_usage(RACINE).free < 9e9: sys.exit("moins de 9 Go libres sur le disque : arrêt")
        c = os.path.join(PRISES, "en_cours"); shutil.rmtree(c, ignore_errors=True); os.makedirs(c); t = time.time()
        ok, dit = T.filmer("film", PLANS, c, T.PAGE, "--plan=" + n, "--mp4=1", "--double=1", "--crf=10", "--qualite=97", *(["--nuage=" + os.path.join(ANCIEN, "nuage.bin")] if "nuage" in p else [])); g = os.path.join(c, n + ".mp4")
        if not ok or not os.path.exists(g): print("RATÉ", n, dit[-700:], flush=True); continue
        k = T.controle(p, g); os.replace(g, but); shutil.rmtree(c, ignore_errors=True)
        json.dump({"plan": T.empreinte(p), "tourne": datetime.datetime.now().isoformat(timespec="seconds"), "debut": p.get("debut"), "s": p["s"], "controle": k, "dit": dit.splitlines()}, open(f, "w"), ensure_ascii=False, indent=1)
        print(f"{n} : {time.time() - t:.0f} s, {os.path.getsize(but) / 1e6:.0f} Mo", k.get("alertes") or "", " | ".join(l.strip() for l in dit.splitlines() if "ATTENTION" in l or "page dit" in l), flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[2:] if not x.startswith("--")]
    if sys.argv[1] == "film": film(a, "--refais" in sys.argv)
