"""Les cartes officielles d'inondation et les repères de crue autour de la maquette, dans data/jumeau/brut/inondation/ (1,5 Mo en tout).
    .venv/bin/python -I telechargement/inondation.py        ce qui manque ; effacer un fichier pour le mettre à jour

  ppri_loire.gml        zonage du PPRI « Loire aval dans l'agglomération nantaise », approuvé le 31 mars 2014 (DDTM 44, Licence Ouverte 2.0)
  ppri_loire_cotes.gml  cotes de sa crue de référence, une ligne tous les 5 cm (NGF-IGN69)
  ppri_sevre.gml        zonage du PPRI de la Sèvre nantaise, approuvé le 3 décembre 1998, saisi au 1:25 000
  reperes_*.geojson     repères de crue de la base nationale (© Vigicrues), une ligne par repère et par crue ; l'export est plafonné à 500 lignes, d'où une commune à la fois

Les cartes du TRI de Nantes (Géorisques, couches ISO_HT_01_*) n'y sont pas : ce service ne rend que 500 objets par réponse, pris avant le tri par emprise,
et la carte obtenue est trouée. Elles sont entières dans files.georisques.fr/di_2020/tri_2020_sig_di_44.zip (86,5 Mo).
Le fichier des cotes arrive sans géométrie (MapServer n'écrit pas ses lignes) : seules les valeurs sont lisibles.
"""
import os, time, urllib.parse, urllib.request

D = "data/jumeau/brut/inondation/"; PLAFOND = 8e6                 # par fichier
E = (351200, 6685000, 360200, 6694000)                             # l'emprise des couches (jumeau_couches.py)
DDTM = "https://ogc.geo-ide.developpement-durable.gouv.fr/wxs?map=/opt/data/stack/mapfiles/1.4/org_38030/{}.internet.map&SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ms:{}&SRSNAME=EPSG:2154&BBOX={},{},{},{},EPSG:2154&COUNT=5000"
REPERES = "https://www.reperesdecrues.developpement-durable.gouv.fr/recherche/recherche_repere/export/sig?commune="
FICHIERS = {"ppri_loire.gml": DDTM.format("7df2d45f-40fc-450a-b561-489608059e23", "N_ZONE_REG_PPRN_20080006_S_044", *E), "ppri_loire_cotes.gml": DDTM.format("082dc9f0-3549-4354-89fe-4ab86ead0eea", "L_PPRI_LOIREAV_ISOC5CM_L_044", *E),
            "ppri_sevre.gml": DDTM.format("3848a935-1b33-4781-9950-ea3cc1de5994", "N_ZONE_REG_PPRN_19970006_S_044", *E),
            **{f"reperes_{n}.geojson": REPERES + urllib.parse.quote(c) for n, c in (("nantes", "NANTES (44000)"), ("reze", "REZE (44400)"), ("saint_sebastien", "SAINT-SEBASTIEN-SUR-LOIRE (44230)"), ("vertou", "VERTOU (44120)"))}}


def lit(u):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python"}), timeout=90) as r: b = r.read(int(PLAFOND) + 1)
            assert len(b) <= PLAFOND, "trop gros"; return b
        except OSError as e: err = e; time.sleep(4 * (k + 1))
    raise RuntimeError(str(err))


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True); tout = 0
    for n, u in FICHIERS.items():
        if not os.path.exists(D + n):
            b = lit(u); assert b.lstrip()[:1] in (b"<", b"{") and b"ExceptionReport" not in b[:600], (n, b[:300])       # une erreur du service arrive aussi en XML
            open(D + n + ".tmp", "wb").write(b); os.replace(D + n + ".tmp", D + n); print(n, ": téléchargé")
        else: print(n, ": déjà là")
        tout += os.path.getsize(D + n); print("   %.0f Ko" % (os.path.getsize(D + n) / 1024))
    print("total : %.1f Mo" % (tout / 1e6))
