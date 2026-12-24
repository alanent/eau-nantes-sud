#!/bin/bash
# Monte les plans filmés par filmer.mjs : fondus d'une demi-seconde, MP4 en 1080p et extrait animé pour le README.
#   python3 app/scripts/serveur_local.py &
#   node cartes/jumeau/filmer.mjs film cartes/jumeau/film_presentation.json <dossier> http://localhost:8766/jumeau/
#   bash cartes/jumeau/monter_film.sh <dossier> cartes/jumeau/film_presentation.json docs/video/jumeau_presentation.mp4 docs/img/jumeau_extrait.gif
# Les images du README : node cartes/jumeau/filmer.mjs photos cartes/jumeau/film_images.json <dossier> http://localhost:8766/jumeau/ --large=1600 --haut=900
set -euo pipefail
D=$1; P=$2; MP4=$3; GIF=${4:-}; mkdir -p "$(dirname "$MP4")"
python3 - "$D" "$P" "$MP4" "$GIF" <<'PY'
import sys, json, subprocess, os
d, p, mp4, gif = sys.argv[1:5]; F = .5; plans = [q["nom"] for q in json.load(open(p))]
n = [len([f for f in os.listdir(f"{d}/{q}") if f.endswith(".jpg")]) / 25 for q in plans]
e = []; [e.extend(["-framerate", "25", "-i", f"{d}/{q}/%04d.jpg"]) for q in plans]
g, a, t = [], "0:v", 0
for i in range(1, len(plans)):
    t += n[i - 1] - F; g.append(f"[{a}][{i}:v]xfade=transition=fade:duration={F}:offset={t:.2f}[x{i}]"); a = f"x{i}"
total = t + n[-1]; g.append(f"[{a}]fade=t=in:st=0:d=0.5,fade=t=out:st={total - 0.6:.2f}:d=0.6,format=yuv420p[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *e, "-filter_complex", ";".join(g), "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "28", "-maxrate", "2.6M", "-bufsize", "5M", "-movflags", "+faststart", mp4], check=True)
print(f"{mp4} : {total:.1f} s, {os.path.getsize(mp4) / 1e6:.1f} Mo")
if gif:
    c = [("02_chateau", 2.5), ("03_passages", 3), ("05_parterres", 2), ("06_squares", 2), ("07_eclairage", 4.6)]; e = []
    for q, s in c: e += ["-ss", str(s), "-t", "1.4", "-framerate", "25", "-i", f"{d}/{q}/%04d.jpg"]
    f = "".join(f"[{i}:v]" for i in range(len(c))) + f"concat=n={len(c)}:v=1,fps=7,scale=560:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *e, "-filter_complex", f, gif], check=True); print(f"{gif} : {os.path.getsize(gif) / 1e6:.1f} Mo")
PY
