"""Les pages « lieu » de l'application (rezeau.web.app/redon, /quimper, /quimperle, /rennes, /brest) : le relief, l'eau à tous les niveaux,
le sol, la photo, les bâtiments.

    .venv/bin/python app/scripts/app_lieu.py redon      ->  app/site/redon/
    .venv/bin/python app/scripts/app_lieu.py quimper    ->  app/site/quimper/
    .venv/bin/python app/scripts/app_lieu.py brest      ->  app/site/brest/      (de même : quimperle, rennes ; leurs données : simulation/lieux/)
    PHOTO=0 : ne pas retélécharger la photo aérienne si elle est déjà là ; REFAIRE=1 : refaire les seuils d'eau.

Chaque lieu a son modèle d'eau (simulation/redon/redon_eau.py, simulation/quimper/quimper_eau.py ; simulation/lieux/eau.py pour Quimperlé,
Rennes et Brest, choisi par la variable LIEU), qui donne la même chose : le relief Z au pas de 5 m, les
stations ST et leurs positions N, les scénarios SCEN (l'été, l'hiver ordinaire, la crue de référence), inonde(niveaux), le lit LIT et
les plans d'eau PLANS, les poids des stations POIDS, le fond FOND (occupation du sol peinte), les bâtiments BAT et BAT_ID, les tronçons TRON.
Quimper ajoute BASE (la surface de l'eau d'été, en pente le long des rivières), REF (les hauteurs d'été, dont se compte la montée) et
la marée (MAREE, ZERO_MAREE, BAS_MAREE). Le modèle générique ajoute la mer (MER) et ses propres nœuds du curseur (NOEUDS), et dit, pas
par pas, quelles cases la mer atteint (SEUIL_MER) : la page y pose l'eau au niveau de la mer.

La page déroule un curseur s de 0 à 3 : 0 = l'été, 1 = l'hiver ordinaire, 2 = la crue de référence, 3 = la crue + 1 m (à Brest, jusqu'à 4 :
le tsunami) ; entre deux, les hauteurs des stations sont interpolées. Le modèle est lancé tous les 0,05 (61 pas, 81 à Brest) ; pour chaque case on garde le premier pas où elle
est en eau (« seuil »), digues et cuvettes comprises : la page n'a plus qu'à comparer. Le niveau de l'eau, pour la couleur et la 3D,
est recalculé dans la page : base + somme des poids × (hauteur − référence), et au moins la pleine mer dans l'estuaire.

grille.png    R, G : altitude sur 16 bits, (z + 10) × 100 (au cm) ; B : seuil (0 = lit et plans d'eau permanents, 1 + k = en eau au pas k, 255 = jamais)
base.png      (sauf Redon) R, G : la base sur 16 bits, comme l'altitude ; B : le pas où la mer atteint la case (0 = la mer, 255 = jamais)
poids.png     au pas de 25 m : R, G, B = poids des trois premières stations (× 255) ; poids4.png : R = celui de la quatrième (0 s'il n'y en a pas)
sol.jpg       l'occupation du sol peinte en aplats, sans ombrage (la page ombre le relief elle-même)
photo_ij.jpg  la BD ORTHO de l'IGN au pas de 2,5 m, 2 × 2 tuiles (i : ligne depuis le nord, j : colonne)
bati.bin      uint32 n, puis par bâtiment : uint8 sommets, uint8 hauteur (pas de 0,5 m), uint8 seuil (le pas où l'eau atteint son pied, 255 jamais),
              sommets × (uint16 x, uint16 y) au pas de 0,5 m depuis le coin sud-ouest
meta.json     le cadre, les stations, les niveaux aux nœuds du curseur, les hectares et les bâtiments touchés à chaque pas, les noms, les textes
index.html    la page, copiée de app/scripts/app_lieu/page.html (la même pour tous les lieux ; ce qui change est dans meta.json)
"""
import importlib, io, json, os, shutil, struct, sys, time
import numpy as np, requests
from PIL import Image
from shapely.geometry import box, shape

LIEUX = {
    "redon": dict(
        modele="redon_eau", crue="2025", lieux_dits="data/redon/lieux_dits.geojson",
        bourgs=["Redon", "Saint-Jean-la-Poterie", "Rieux", "Saint-Nicolas-de-Redon", "Bains-sur-Oust", "Saint-Perreux", "Saint-Vincent-sur-Oust", "Allaire",
                "Avessac", "Fégréac", "Glénac", "Peillac", "Renac", "Théhillac", "Sainte-Marie", "Saint-Jacut-les-Pins", "Cran"],
        grands=["Redon", "Saint-Jean-la-Poterie"],
        rivieres={"Rivière l'Oust": "l'Oust", "Cours de Arz": "l'Arz", "l'Oust/Canal de Nantes à Brest": "l'Oust"},
        textes=dict(
            titre="Les marais en crue", surtitre="REDON · VILAINE ET OUST", onglet="Redon · Les marais en crue",
            intro="Redon, Saint-Jean-la-Poterie, Saint-Nicolas, Rieux : la Vilaine, l'Oust, l'Arz et l'Isac se rejoignent dans de grands marais. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Janvier 2025", crue_detail="la crue du 30 janvier", ticks=["été", "hiver", "2025", "+1 m"], station_ref="redon", station_ref_nom="à Redon",
            noms={"avessac": "Vilaine à Avessac", "ile_aux_pies": "Oust à l'Île aux Pies", "redon": "Vilaine à Redon", "rieux": "Vilaine à Rieux"},
            modele="Le modèle : à chaque station (la Vilaine à Avessac, Redon et Rieux, l'Oust à l'Île aux Pies), un niveau d'eau mesuré (Hub'Eau) ; entre elles, une surface tendue selon la distance dans la vallée. Une case de 5 m est en eau si le sol (LiDAR HD de l'IGN) est plus bas <em>et</em> si elle est reliée à la rivière : une prairie derrière une digue reste sèche.",
            aria="Carte en relief de Redon et des marais de la Vilaine et de l'Oust, avec l'eau au niveau choisi"),
        depart_3d=[318200, 6740200, 9000, 12, 36], depart_mobile=[317600, 6739600, 11000],
        # l'étude sur vingt ans (simulation/redon/redon_crues.py, docs/CRUES_REDON.md) : un résumé dans le panneau, la page entière à côté
        etude=dict(donnees="data/redon/crues/crues.json", doc="docs/CRUES_REDON.md", page="crues.html",
                   titre="Vingt ans de crues (2005-2026)",
                   intro="Le niveau de la Vilaine à Redon, jour par jour depuis 2005, comparé à la pluie et au débit des rivières.",
                   points=["Neuf crues (Redon au-dessus de 3,5 m) en vingt hivers, toutes entre le 24 décembre et le 21 février.",
                           "Un mois de pluie fait la crue : les trois plus grandes ont reçu 203 à 215 mm dans les 30 jours d'avant.",
                           "Janvier 2025 (5,14 m) est venu de la Vilaine amont, après les pluies sur Rennes ; février 2014 (4,63 m), de l'Oust.",
                           "Pas un record : 5,46 m en 1936, 5,35 m en 1995. D'après les repères de crue, une crue comme 2025 revient à peu près une fois en 20 à 25 ans.",
                           "Pas de tendance mesurable sur vingt ans, même si trois des quatre plus hautes crues datent de 2019 ou après."],
                   legende="Le plus haut niveau de chaque hiver à Redon (m NGF). Cliquez une barre ou une crue : la carte prend ce niveau.",
                   aria="Le plus haut niveau de chaque hiver à Redon, de 2005-06 à 2025-26",
                   lien_texte="Lire l'étude complète →")),
    "quimper": dict(
        modele="quimper_eau", crue="2026", lieux_dits="data/quimper_app/lieux_dits.geojson",
        bourgs=["Quimper", "Ergué-Gabéric", "Kerfeunteun", "Penhars", "Ergué-Armel", "Plomelin", "Pluguffan", "Guengat", "Plogonnec", "Briec", "Landudal",
                "Lothey", "Elliant", "Saint-Yvi", "Kerlaz", "Locmaria", "Gourvily", "Kerogan"],
        grands=["Quimper"],
        rivieres={"le Mur/Ruisseau du Mur": "le Mur", "le Keriner/Ruisseau de Keriner": "le Keriner"},
        textes=dict(
            titre="L'Odet en crue", surtitre="QUIMPER · ODET, STEÏR ET JET", onglet="Quimper · L'Odet en crue",
            intro="À Quimper, le Steïr rejoint l'Odet en plein centre, le Jet un peu en amont ; en aval, la marée remonte jusqu'aux quais de Locmaria. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Janvier 2026", crue_detail="la crue du 21 janvier", ticks=["été", "hiver", "2026", "+1 m"], station_ref="moulin_vert", station_ref_nom="au Moulin Vert",
            noms={"treodet": "Odet à Tréodet", "kerjean": "Jet à Kerjean", "moulin_vert": "Steïr au Moulin Vert", "locmaria": "Odet à Locmaria"},
            unite="m à l'échelle",
            modele="Le modèle : le long de chaque rivière, l'eau d'été suit la pente du lit (LiDAR HD de l'IGN) ; à chaque station (l'Odet à Tréodet et à Locmaria, le Steïr au Moulin Vert, le Jet à Kerjean), la montée de l'eau mesurée (Hub'Eau) s'ajoute, répartie selon la distance dans la vallée, et s'éteint loin des stations. Dans l'estuaire, l'eau monte au moins à la pleine mer de Locmaria. Une case de 5 m est en eau si elle est sous ce niveau <em>et</em> reliée à la rivière.",
            aria="Carte en relief de Quimper, de l'Odet, du Steïr et du Jet, avec l'eau au niveau choisi"),
        noms_en_plus=[dict(n="Quimper", x=170250, y=6789950, k=1)],      # la ville n'est pas un lieu-dit de la BD TOPO
        depart_3d=[169700, 6789300, 5200, 350, 38], depart_mobile=[170600, 6789800, 6000]),
    "quimperle": dict(
        modele="eau", crue="crue", lieux_dits="data/quimperle/lieux_dits.geojson",
        bourgs=["Quimperlé", "Mellac", "Tréméven", "Rédené", "Baye", "Clohars-Carnoët", "Guidel", "Arzano", "Lothéa", "Le Pouldu", "Saint-Maurice",
                "Locunolé", "Querrien", "Moëlan-sur-Mer"],
        grands=["Quimperlé"],
        rivieres={"la Laïta/l'Ellé": "la Laïta"},
        textes=dict(
            titre="La Laïta en crue", surtitre="QUIMPERLÉ · ELLÉ, ISOLE ET LAÏTA", onglet="Quimperlé · La Laïta en crue",
            intro="À Quimperlé, l'Ellé et l'Isole se rejoignent au pied de la ville basse pour former la Laïta, où remonte la marée. La ville basse a été inondée en décembre 2000 et en février 2014. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Février 2014", crue_detail="les crues de février 2014", ticks=["été", "hiver", "2014", "+1 m"], station_ref="isole", station_ref_nom="à Quimperlé",
            noms={"arzano": "Ellé à Arzano", "isole": "Isole à Quimperlé", "laita": "Laïta à Quimperlé"},
            unite="m à l'échelle",
            modele="Le modèle : le long de chaque rivière, l'eau d'été suit la pente du lit (LiDAR HD de l'IGN) ; à chaque station (l'Ellé à Arzano, l'Isole et la Laïta à Quimperlé), la montée de l'eau mesurée (Hub'Eau) s'ajoute, répartie selon la distance dans la vallée, et s'éteint loin des stations. La marée remonte la Laïta : l'eau y monte au moins au niveau de la Laïta à Quimperlé. Une case de 5 m est en eau si elle est sous ce niveau <em>et</em> reliée à la rivière.",
            aria="Carte en relief de Quimperlé, de l'Ellé, de l'Isole et de la Laïta, avec l'eau au niveau choisi"),
        noms_en_plus=[dict(n="Quimperlé", x=210900, y=6772700, k=1)],
        depart_3d=[210500, 6771400, 4500, 0, 38], depart_mobile=[211000, 6772600, 5000]),
    "rennes": dict(
        modele="eau", crue="crue", lieux_dits="data/rennes/lieux_dits.geojson",
        bourgs=["Rennes", "Cesson-Sévigné", "Saint-Grégoire", "Pacé", "Bruz", "Chantepie", "Saint-Jacques-de-la-Lande", "Vezin-le-Coquet", "Montgermont",
                "Betton", "Thorigné-Fouillard", "Chartres-de-Bretagne", "Noyal-Châtillon-sur-Seiche", "Vern-sur-Seiche", "Le Rheu", "Saint-Erblon",
                "Pont-Péan", "La Chapelle-des-Fougeretz", "Acigné", "Saint-Armel", "L'Hermitage", "Mordelles", "Orgères"],
        grands=["Rennes"],
        rivieres={"l'Ille/Canal d'Ille et Rance": "l'Ille", "le Blosne/Ruisseau du Blosne": "le Blosne"},
        textes=dict(
            titre="La Vilaine en crue", surtitre="RENNES · VILAINE, ILLE, FLUME ET SEICHE", onglet="Rennes · La Vilaine en crue",
            intro="Rennes s'est bâtie au confluent de l'Ille et de la Vilaine ; la Flume arrive de Pacé, la Seiche rejoint la Vilaine en aval, vers Bruz. En janvier 2025, la Vilaine a retrouvé ses niveaux de 2001 et la Seiche les a dépassés. Choisissez un niveau d'eau, survolez en 2D ou en 3D.",
            crue="Janvier 2025", crue_detail="la crue de fin janvier", ticks=["été", "hiver", "2025", "+1 m"], station_ref="cesson", station_ref_nom="à Cesson-Sévigné",
            noms={"cesson": "Vilaine à Cesson", "ille": "Ille à Saint-Grégoire", "flume": "Flume à Pacé", "seiche": "Seiche à Bruz"},
            unite="m à l'échelle",
            modele="Le modèle : le long de chaque rivière, l'eau d'été suit la pente du lit, biefs et écluses compris (LiDAR HD de l'IGN) ; à chaque station (la Vilaine à Cesson-Sévigné, l'Ille à Saint-Grégoire, la Flume à Pacé, la Seiche à Bruz), la montée de l'eau mesurée (Hub'Eau) s'ajoute, répartie selon la distance dans la vallée, et s'éteint loin des stations. Une case de 5 m est en eau si elle est sous ce niveau <em>et</em> reliée à la rivière. Les réservoirs de la Haute-Vilaine, en amont, qui écrêtent les crues, ne sont pas représentés : leur effet est déjà dans les niveaux mesurés.",
            aria="Carte en relief de Rennes, de la Vilaine, de l'Ille, de la Flume et de la Seiche, avec l'eau au niveau choisi"),
        noms_en_plus=[dict(n="Rennes", x=351900, y=6789300, k=1)],
        depart_3d=[351800, 6787300, 8500, 0, 38], depart_mobile=[351900, 6789000, 9000]),
    "brest": dict(
        modele="eau", crue="crue", lieux_dits="data/brest/lieux_dits.geojson",
        bourgs=["Brest", "Le Relecq-Kerhuon", "Guipavas", "Plougastel-Daoulas", "Gouesnou", "Bohars", "Guilers", "Plouzané", "Recouvrance", "Saint-Marc",
                "Lambézellec", "Saint-Pierre", "Kerhuon", "Le Passage"],
        grands=["Brest"],
        rivieres={"Fleuve l'Élorn": "l'Élorn", "Aber Ildut": None, "Aber Bénouic": None, "l'Aber Benoit": None},
        textes=dict(
            titre="La rade, et un tsunami", surtitre="BREST · LA RADE, LA PENFELD ET L'ÉLORN", onglet="Brest · La rade et un tsunami",
            intro="Brest borde la rade, ouverte sur l'Iroise par le goulet ; la Penfeld traverse la ville, l'Élorn arrive de Landerneau. Ici l'eau qui monte vient de la mer : la marée, les tempêtes, et au dernier cran du curseur un tsunami d'école de 15 m. Choisissez un niveau, survolez en 2D ou en 3D.",
            crue="Février 2024", crue_detail="la plus haute mer de la série", ticks=["pleine mer", "grande marée", "2024", "+1 m", "tsunami"],
            boutons=[[-1, "Mer au repos", "la côte et les rivières"], [0, "Pleine mer", "médiane des pleines mers d'août"], [1, "Grande marée", "la plus haute d'une année ordinaire"],
                     [2, "Février 2024", "la plus haute de la série (depuis juillet 2023)", 1], [4, "Tsunami 15 m", "la pleine mer + 15 m, sans la vague", 1]],
            station_ref="maregraphe", station_ref_nom="à Brest", decal=-3.635,
            noms={"maregraphe": "Marégraphe de Brest"},
            modele="Le modèle : la mer monte au niveau mesuré par le marégraphe de Brest (Hub'Eau ; le zéro des cartes marines y est à 3,64 m sous le zéro NGF, d'après le Shom) et gagne toutes les cases plus basses qu'elle qui la touchent ; une case de 5 m (LiDAR HD de l'IGN) derrière un quai ou une digue plus haute reste sèche. Les rivières (la Penfeld, l'Élorn) restent à leur niveau d'été : aucune station de crue dans le cadre.<br><strong>Le tsunami</strong> est un scénario d'école : la mer tenue 15 m au-dessus d'une pleine mer ordinaire, le temps de remplir tout ce qui est plus bas. Une vraie vague ne fait pas cela : elle passe en quelques minutes, ralentit sur la pente et se brise sur les bâtiments, mais peut aussi monter plus haut en s'engouffrant dans les vallées. Le risque de tsunami sur les côtes bretonnes est faible.",
            aria="Carte en relief de Brest et de la rade, avec la mer au niveau choisi"),
        noms_en_plus=[dict(n="Brest", x=146600, y=6836300, k=1)],
        depart_3d=[145200, 6835600, 5200, 15, 38], depart_mobile=[147000, 6835800, 9000]),
}
# ---------- une étude écrite en markdown (docs/), mise en page web à côté de la carte ----------
import html as H_, re
DEPOT = "https://github.com/alanent/eau-nantes-sud/blob/main/"
def page_etude(doc, sortie, dimg, lieu):
    """Le sous-ensemble de markdown des docs/ : titres, paragraphes, listes, tableaux, images, gras, code, liens. Les images vont dans dimg."""
    os.makedirs(dimg, exist_ok=True); d0 = os.path.dirname(doc)
    def en_ligne(t):
        t = H_.escape(t, quote=False).replace("\\*", "&#42;")
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t); t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        def lien(m):
            u = m.group(2)
            if not re.match(r"https?://", u): u = DEPOT + os.path.normpath(os.path.join(d0, u))      # un fichier du dépôt : sur GitHub
            return f'<a href="{u}">{m.group(1)}</a>'
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lien, t)
    out, L, i, titre = [], open(doc).read().splitlines(), 0, ""
    while i < len(L):
        l = L[i]
        if not l.strip(): i += 1; continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", l)
        if m:
            shutil.copy(os.path.join(d0, m.group(2)), dimg); src = os.path.basename(dimg) + "/" + os.path.basename(m.group(2))
            out.append(f'<figure><img src="{src}" alt="{H_.escape(m.group(1))}" loading="lazy"><figcaption>{en_ligne(m.group(1))}</figcaption></figure>'); i += 1; continue
        m = re.match(r"(#{1,3}) (.*)", l)
        if m:
            n = len(m.group(1)); titre = titre or m.group(2); out.append(f"<h{n}>{en_ligne(m.group(2))}</h{n}>"); i += 1; continue
        if l.startswith("- "):
            li = []
            while i < len(L) and L[i].startswith("- "): li.append(f"<li>{en_ligne(L[i][2:])}</li>"); i += 1
            out.append("<ul>" + "".join(li) + "</ul>"); continue
        if l.startswith("|"):
            rows = []
            while i < len(L) and L[i].startswith("|"): rows.append([c.strip() for c in L[i].strip().strip("|").split("|")]); i += 1
            t = "<tr>" + "".join(f"<th>{en_ligne(c)}</th>" for c in rows[0]) + "</tr>" + "".join("<tr>" + "".join(f"<td>{en_ligne(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append(f'<div class="tab"><table>{t}</table></div>'); continue
        p = []
        while i < len(L) and L[i].strip() and not re.match(r"(#|- |\||!\[)", L[i]): p.append(L[i]); i += 1
        out.append(f"<p>{en_ligne(' '.join(p))}</p>")
    open(sortie, "w").write(f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{H_.escape(lieu)} · {H_.escape(titre)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;700&display=swap" rel="stylesheet">
<style>
/* page faite par app/scripts/app_lieu.py depuis {doc} : ne pas l'éditer ici */
:root{{--txt:#10202e;--dim:rgba(16,32,46,.70);--line:rgba(16,32,46,.16);--w:#0b63c4;--core:#0a4a94;--soft:rgba(16,32,46,.04)}}
body{{margin:0;background:#e9edf0;color:var(--txt);font:16px/1.55 Jost,"Avenir Next",system-ui,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:22px 20px 60px;background:#fff;min-height:100vh;box-sizing:border-box}}
nav a{{color:var(--core);text-decoration:none;font-weight:500;font-size:14px}}
h1{{font-size:32px;line-height:1.1;margin:14px 0 12px}}h2{{font-size:22px;margin:34px 0 8px;padding-top:14px;border-top:1px solid var(--line)}}h3{{font-size:18px}}
a{{color:var(--core)}}code{{font-size:.88em;background:var(--soft);padding:1px 4px;border-radius:4px}}li{{margin:0 0 6px}}
figure{{margin:18px 0}}figure img{{width:100%;height:auto;border:1px solid var(--line);border-radius:8px}}figcaption{{font-size:13px;color:var(--dim);margin-top:4px}}
.tab{{overflow-x:auto}}table{{border-collapse:collapse;font-size:14px;margin:10px 0;font-variant-numeric:tabular-nums}}th,td{{border-bottom:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}}th{{font-weight:500;color:var(--dim)}}
</style></head><body><main><nav><a href="./">← La carte de {H_.escape(lieu)}</a></nav>
{chr(10).join(out)}
</main></body></html>
""")

LIEU = sys.argv[1] if len(sys.argv) > 1 else "redon"; C = LIEUX[LIEU]
sys.path[:0] = ["simulation/redon", "simulation/quimper", "simulation/lieux"]; os.environ["LIEU"] = LIEU
M = importlib.import_module(C["modele"])

O = f"app/site/{LIEU}"; os.makedirs(O, exist_ok=True); t0 = time.time()
log = lambda *a: print(f"[{time.time() - t0:5.0f} s]", *a, flush=True)
XA, YA, XB, YB, PAS, H, W = M.XA, M.YA, M.XB, M.YB, M.PAS, M.H, M.W
ST = M.ST; assert 1 <= len(ST) <= 4                                  # la page a quatre emplacements de station
NOEUDS = getattr(M, "NOEUDS", None) or [M.SCEN["ete"], M.SCEN["hiver"], M.SCEN[C["crue"]], {k: v + 1.0 for k, v in M.SCEN[C["crue"]].items()}]
REF = getattr(M, "REF", {k: 0.0 for k in ST}); BASE = getattr(M, "BASE", None)
MER = getattr(M, "MER", np.zeros((H, W), bool)); AVEC_MER = getattr(M, "SEUIL_MER", False)
NPAS = 20 * (len(NOEUDS) - 1) + 1
def niveaux(s):
    i = min(int(s), len(NOEUDS) - 2); f = s - i; return {k: NOEUDS[i][k] * (1 - f) + NOEUDS[i + 1][k] * f for k in ST}

# ---------- le seuil de chaque case ----------
fs, fm = f"data/{LIEU}/seuil_app.npy", f"data/{LIEU}/seuil_mer_app.npy"   # SEUIL_MER : le premier pas où la case est en eau par la mer
if os.path.exists(fs) and (os.path.exists(fm) or not AVEC_MER) and not os.environ.get("REFAIRE"):
    SEUIL = np.load(fs); SEUIL_MER = np.load(fm) if AVEC_MER else None
else:
    SEUIL = np.full((H, W), 255, "u1"); SEUIL_MER = np.full((H, W), 255, "u1") if AVEC_MER else None
    for k in range(NPAS):
        if AVEC_MER: h, _, m_ = M.inonde(niveaux(k / 20), mer=True); SEUIL_MER[m_ & (SEUIL_MER == 255)] = 1 + k
        else: h, _ = M.inonde(niveaux(k / 20))
        n = np.isfinite(h) & (SEUIL == 255); SEUIL[n] = 1 + k
        if k % 10 == 0: log(f"pas {k} : {np.isfinite(h).sum() * PAS * PAS / 1e4:.0f} ha")
    np.save(fs, SEUIL)
    if AVEC_MER: np.save(fm, SEUIL_MER)
SEUIL_B = SEUIL.copy()                                               # pour les bâtiments et les hectares : sans les plans d'eau
SEUIL[M.LIT | M.PLANS | MER] = 0
HA = [float((SEUIL_B <= 1 + k).sum() * PAS * PAS / 1e4) for k in range(NPAS)]
log("ha en eau aux nœuds :", [round(HA[k]) for k in range(0, NPAS, 20)])

# ---------- grille.png, base.png ----------
q16 = lambda a: np.clip(np.round((a + 10) * 100), 0, 65535).astype("u2")
zq = q16(M.Z)
Image.fromarray(np.dstack([zq >> 8, zq & 255, SEUIL]).astype("u1"), "RGB").save(f"{O}/grille.png", optimize=True)
log("grille.png", os.path.getsize(f"{O}/grille.png") // 1024, "Ko")
if BASE is not None:
    sm = np.full((H, W), 255, "u1") if SEUIL_MER is None else SEUIL_MER.copy(); sm[MER] = 0      # B : le pas où la mer arrive (0 : la mer, 255 : jamais)
    bq = q16(BASE); Image.fromarray(np.dstack([bq >> 8, bq & 255, sm]).astype("u1"), "RGB").save(f"{O}/base.png", optimize=True)
    log("base.png", os.path.getsize(f"{O}/base.png") // 1024, "Ko")

# ---------- poids.png, poids4.png (25 m) ----------
P = np.dstack([M.POIDS[k][2::5, 2::5] for k in ST] + [np.zeros_like(M.POIDS[ST[0]][2::5, 2::5])] * (4 - len(ST)))   # moins de quatre stations : des poids nuls
P8 = np.clip(np.round(P * 255), 0, 255).astype("u1")
Image.fromarray(P8[..., :3], "RGB").save(f"{O}/poids.png", optimize=True)
Image.fromarray(np.dstack([P8[..., 3]] * 3), "RGB").save(f"{O}/poids4.png", optimize=True)

# ---------- sol.jpg ----------
fond = np.clip(M.FOND / M.hs, 0, 1)
Image.fromarray((fond * 255).round().astype("u1"), "RGB").save(f"{O}/sol.jpg", quality=88)
log("sol.jpg", os.path.getsize(f"{O}/sol.jpg") // 1024, "Ko")

# ---------- photo aérienne (BD ORTHO, 2,5 m, 2 × 2 tuiles de W × H pixels, chacune faite de 2 × 2 requêtes) ----------
if not (os.environ.get("PHOTO") == "0" and os.path.exists(f"{O}/photo_11.jpg")):
    S = requests.Session(); TW, TH = (XB - XA) / 2, (YB - YA) / 2
    for ti in range(2):
        for tj in range(2):
            im = Image.new("RGB", (W, H))
            for a in range(2):
                for b in range(2):
                    x0 = XA + tj * TW + b * TW / 2; y1 = YB - ti * TH - a * TH / 2
                    for essai in range(4):
                        try:
                            r = S.get("https://data.geopf.fr/wms-r", params=dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS="ORTHOIMAGERY.ORTHOPHOTOS",
                                      STYLES="", CRS="EPSG:2154", BBOX=f"{x0},{y1 - TH / 2},{x0 + TW / 2},{y1}", WIDTH=W // 2, HEIGHT=H // 2, FORMAT="image/jpeg"), timeout=300)
                            im.paste(Image.open(io.BytesIO(r.content)).convert("RGB"), (b * W // 2, a * H // 2)); break
                        except Exception as e: log("photo, nouvel essai", e); time.sleep(5)
            im.save(f"{O}/photo_{ti}{tj}.jpg", quality=80); log(f"photo_{ti}{tj}.jpg", os.path.getsize(f"{O}/photo_{ti}{tj}.jpg") // 1024, "Ko")

# ---------- bâtiments ----------
# un bâtiment est touché quand l'eau atteint son pied, hors du lit et hors de ce que le modèle met en eau dès l'été (des basses terres
# qu'en vrai une protection garde au sec : quais, clapets)
SB = np.full(len(M.BAT) + 1, 255, "u1"); m_ = (M.BAT_ID > 0) & (SEUIL_B > 1) & (SEUIL_B < 255) & ~M.LIT
np.minimum.at(SB, M.BAT_ID[m_], SEUIL_B[m_])
out, nb = [], 0; CADRE = box(XA, YA, XB, YB)
for k, f in enumerate(M.BAT):
    g = shape(f["geometry"]); h = f["properties"].get("hauteur") or 4.0; s_ = int(SB[k + 1])
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        p = p.simplify(0.8)
        if p.geom_type != "Polygon" or p.area < 20 or not CADRE.contains(p): continue          # hors du cadre : le format ne sait pas l'écrire
        xy = list(p.exterior.coords)[:-1]
        if not 3 <= len(xy) <= 60: continue
        q = [(min(max(round((x - XA) * 2), 0), 65535), min(max(round((y - YA) * 2), 0), 65535)) for x, y, *_ in xy]
        out.append(struct.pack("<BBB", len(q), min(max(round(h * 2), 4), 255), s_) + b"".join(struct.pack("<HH", *c) for c in q)); nb += 1
open(f"{O}/bati.bin", "wb").write(struct.pack("<I", nb) + b"".join(out))
TOUCHES = [int(((SB[1:] >= 1) & (SB[1:] <= 1 + k)).sum()) for k in range(NPAS)]
log(nb, "emprises,", os.path.getsize(f"{O}/bati.bin") // 1024, "Ko ; bâtiments touchés aux nœuds :", [TOUCHES[k] for k in range(0, NPAS, 20)])

# ---------- les noms ----------
NOMS, vus = [], set()
for f in json.load(open(C["lieux_dits"]))["features"]:
    p_, (x, y) = f["properties"], f["geometry"]["coordinates"][:2]; n_ = p_["toponyme"]; imp = int(p_.get("importance") or 9)
    if not n_ or not (XA < x < XB and YA < y < YB) or imp > 3 or (n_, imp) in vus: continue
    vus.add((n_, imp)); NOMS.append(dict(n=n_, x=round(x), y=round(y), k=1 if n_ in C["bourgs"] else min(imp, 3) if imp > 1 else 2))
NOMS += [n_ for n_ in C.get("noms_en_plus", []) if not any(m_["n"] == n_["n"] and m_["k"] == 1 for m_ in NOMS)]
RIV = {}
for f in M.TRON:
    n_ = f["properties"]["cpx_toponyme_de_cours_d_eau"]; n_ = C["rivieres"].get(n_, n_)          # None : un nom faux de la BD TOPO, pas d'étiquette
    if n_: RIV.setdefault(n_, []).append(shape(f["geometry"]))
for n_, gs in RIV.items():
    for g in sorted(gs, key=lambda g: -g.length)[:2]:
        if g.length < 800: continue
        c = g.interpolate(0.5, normalized=True)
        if XA < c.x < XB and YA < c.y < YB: NOMS.append(dict(n=n_, x=round(c.x), y=round(c.y), k="eau"))

maree = dict(station=ST.index(M.MAREE), zero=M.ZERO_MAREE, bas=M.BAS_MAREE) if getattr(M, "MAREE", None) else None
meta = dict(lieu=LIEU, bbox=[XA, YA, XB, YB], W=W, H=H, dx=PAS, npas=NPAS, base=BASE is not None, maree=maree,
            stations=[dict(id=k, nom=M.N[k]["nom"], x=M.N[k]["x"], y=M.N[k]["y"]) for k in ST], ref=[round(REF[k], 3) for k in ST],
            noeuds=[{k: round(v, 3) for k, v in n_.items()} for n_ in NOEUDS], ha=[round(a, 1) for a in HA], bat=TOUCHES, nbat=nb,
            lieux=NOMS, grands=C["grands"], textes=C["textes"], depart_3d=C["depart_3d"], depart_mobile=C["depart_mobile"])
E = C.get("etude")
if E and os.path.exists(E["donnees"]):
    cr = json.load(open(E["donnees"]))
    meta["etude"] = dict({k: E[k] for k in ("titre", "intro", "points", "legende", "aria", "lien_texte")}, lien=E["page"], seuil=cr["seuil"],
                         annees=[dict(nom=a["nom"], max=a["max"], date=a["date"]) for a in cr["annees"]],
                         crues=[dict(pic=c["pic"], max=c["max"], jours=c["jours"], ha=c["ha"], bat=c["bat"], pluie_30=c["pluie_30"]) for c in cr["crues"]])
    page_etude(E["doc"], f"{O}/{E['page']}", f"{O}/crues", C["textes"]["onglet"].split(" · ")[0]); log("étude :", E["page"])
json.dump(meta, open(f"{O}/meta.json", "w"), ensure_ascii=False, separators=(",", ":"))
shutil.copy("app/scripts/app_lieu/page.html", f"{O}/index.html")
log("meta.json :", len(NOMS), "noms ; index.html")
