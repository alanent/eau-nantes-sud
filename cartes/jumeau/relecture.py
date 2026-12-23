"""Relecture à l'oeil des façades photographiées : des planches de six façades avec une règle en mètres depuis le sol, puis les notes rangées dans facades_relues.json, lu par facades_ile.py.
    .venv/bin/python -I cartes/jumeau/relecture.py planches DOSSIER carré...
    .venv/bin/python -I cartes/jumeau/relecture.py range NOTES.json carré...  (tous les carrés relus, même sans défaut)
            [{"carre", "n", "avis": "refuse" | "coupe" | "texte" | "ok", "hauteur"}...]"""
import json, os, sys, time
from PIL import Image, ImageDraw, ImageFont
D = "data/jumeau/ile/"; NOTES = "cartes/jumeau/facades_relues.json"


def planches(ou, *noms):
    os.makedirs(ou, exist_ok=True); F = [(c, int(j), f) for c in noms for fs, h in [(json.load(open(f"{D}{c}/facades.json")), json.load(open(f"{D}{c}_facades/habille.json")))] for j, r in h.items() if r["genre"] == "photo" for f in [fs[int(j)]]]; p = ImageFont.load_default(20); P = []
    for k in range(0, len(F), 6):
        m = Image.new("RGB", (1500, 1650), (40, 44, 48)); d = ImageDraw.Draw(m)
        for i, (c, j, f) in enumerate(F[k:k + 6]):
            q = Image.open(f"{D}{c}_facades/h/{j}.png").convert("RGB"); e = min(690 / q.width, 490 / q.height, 4); q = q.resize((max(1, round(q.width * e)), max(1, round(q.height * e))), Image.LANCZOS); x, y = 750 * (i % 2) + 50, 550 * (i // 2) + 40; m.paste(q, (x, y)); d.text((x, y - 30), f"{c} n° {j}", fill="white", font=p); H = f["z1"] - f["z0"]
            for v in range(0, int(f["z1"] - f["sol"]) + 1, 1 if H < 12 else 2 if H < 30 else 5):
                t = y + q.height * (f["z1"] - f["sol"] - v) / H
                if y <= t <= y + q.height + 1: d.line((x - 8, t, x, t), fill="yellow"); d.text((x - 40, t - 10), str(v), fill="yellow", font=p)
        P.append(f"{ou}/p{k // 6:03d}.jpg"); m.save(P[-1], quality=90)
    print(len(F), "façades,", len(P), "planches")


def range_(fichier, *relus):
    if not relus: raise SystemExit("donner les carrés relus en entier")
    N = json.load(open(NOTES)) if os.path.exists(NOTES) else {"refus": {}, "textes": {}}; n = {}; R = N.pop("relus", {}); R.update({c: int(time.time()) for c in relus})
    for r in json.load(open(fichier)):
        n[r["avis"]] = n.get(r["avis"], 0) + 1
        if r["avis"] == "ok": continue
        f = json.load(open(f"{D}{r['carre']}/facades.json"))[int(r["n"])]; k = [round((f["a"][0] + f["b"][0]) / 2, 1), round((f["a"][1] + f["b"][1]) / 2, 1), round(f["z1"], 1)]; g = "refus" if r["avis"] == "refuse" else "textes"
        for l in N.values(): l[r["carre"]] = [q for q in l.get(r["carre"], []) if q[:3] != k]
        N[g][r["carre"]].append(k + ([round(float(r.get("hauteur") or 0), 2) if r["avis"] == "coupe" else 0] if g == "textes" else []))
    N["relus"] = R; json.dump(N, open(NOTES + ".tmp", "w"), indent=1); os.replace(NOTES + ".tmp", NOTES); print(n)
    for c in relus:                                                 # facades_ile.py refera ces murs
        for e in ("habille", "atlas"):
            if os.path.exists(f := f"{D}{c}_facades/{e}.fait"): os.remove(f)


if __name__ == "__main__": {"planches": planches, "range": range_}[sys.argv[1]](*sys.argv[2:])
