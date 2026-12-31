"""Chantier modèle : les mâts de drapeau d'OpenStreetMap (man_made=flagpole, osm_vie.json), à leur hauteur relevée au LiDAR.
    .venv/bin/python -I app/scripts/ajouts/drapeaux.py      écrit app/site/jumeau/couches/ajouts/drapeaux.json
Écartés : hors des carrés livrés, dans un bâtiment ou contre lui (le relevé y mesurerait la façade), en double à moins de 1 m, étiquetés permanent=no.
Hauteur : celle d'OpenStreetMap quand elle est écrite (s = 2), sinon le plus haut point du LiDAR à moins de 1,5 m, entre 3 et 20 m (s = 1), sinon 8 m supposés (s = 0)."""
import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *
out = []; bilan = {"hors carrés": 0, "dans un bâtiment": 0, "doubles": 0, "non permanents": 0}
for e in osm("osm_vie.json", man_made="flagpole"):
    p = place(e)
    if p is None or carre(*p) is None: bilan["hors carrés"] += 1; continue
    if e["tags"].get("permanent") == "no": bilan["non permanents"] += 1; continue      # des mâts qu'on ne dresse que pour une fête : ils ne sont pas là d'ordinaire
    if dans_bati(*p, .5): bilan["dans un bâtiment"] += 1; continue
    if any(abs(q[0] - p[0]) < 1 and abs(q[1] - p[1]) < 1 for q in out): bilan["doubles"] += 1; continue
    t = e["tags"]; h, s = None, 0
    try: h, s = float(str(t["height"]).replace(",", ".").split()[0]), 2
    except (KeyError, ValueError): pass
    if h is None:
        m = haut(*p, r=1.5, hmin=3., hmax=20., mini=3)
        if m: h, s = m, 1
    if h is None: h = 8.
    out.append([round(p[0], 1), round(p[1], 1), round(float(sol(*p)[0]), 2), round(h, 1), s, t.get("flag:name") or t.get("flag:type") or ""])
ecrit("drapeaux", {"mats": out}, f"· {len(out)} mâts · {bilan} · hauteurs : {sum(q[4] == 1 for q in out)} au LiDAR, {sum(q[4] == 2 for q in out)} d'OpenStreetMap, {sum(q[4] == 0 for q in out)} supposées")
