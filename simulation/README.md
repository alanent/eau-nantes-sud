# simulation/ : les modèles d'eau

[← Retour au README du dépôt](../README.md)

Ce dossier contient les calculs : où va la pluie, jusqu'où monte l'eau, comment la marée remonte la Loire. Il y a un sous-dossier par terrain d'étude : Nantes, Redon, Quimper, un modèle générique pour Quimperlé, Rennes et Brest, et la toute première démo sur Rezé. Les scripts lisent les fonds géographiques téléchargés par [telechargement/](../telechargement/) et écrivent leurs résultats dans `data/` ; l'application ([app/](../app/)) et les affiches ([cartes/](../cartes/)) les reprennent ensuite.

Les équations sont expliquées dans [docs/MODELE_INONDATION.md](../docs/MODELE_INONDATION.md) (modèle 2D, estuaire 1D, scénarios) et [docs/FORMULES.md](../docs/FORMULES.md) (chemins de la pluie, imperméabilité, Loire à Nantes, mer plus haute). Pour les pages « lieu », voir aussi la section [Les pages « lieu »](../README.md#les-pages--lieu-) du README racine.

Tout se lance **depuis la racine du dépôt**, avec `.venv/bin/python <chemin>`. `data/` et `out/` restent sur la machine : ils ne sont pas dans le dépôt.

## nantes/

### Inondation 2D de Nantes Sud-Loire

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`inondation_prep.py`](nantes/inondation_prep.py) | Prépare la grille de 10 m (22 × 15 km) : relief LiDAR, lit de la Loire, part bâtie et imperméable (CoSIA, lue en direct sur le WMS de l'IGN), entrée de la Sèvre, stations de Vertou et du pont Anne de Bretagne. | `data/crues/grille.npz` |
| [`inondation.py`](nantes/inondation.py) | Simulation 2D (schéma inertiel local, comme LISFLOOD-FP) : marée, crue de la Loire, crue de la Sèvre et pluie. Scénarios `s1` à `s7`, plus `cal` (calage de la Sèvre) ; `s2` par défaut. `--dx20` calcule sur des cases de 20 m. | `data/crues/sim_<scénario>.npz`, ou `sim_<scénario>_20.npz` avec `--dx20` |

Les sept scénarios : s1 grande marée et tempête, s2 pluies et grande marée, s3 crue type 1910, s4 crue 1910 avec mer +1 m et tempête, s5 quarante jours d'hiver extrême, s6 mousson record sur quarante jours, s7 la même mousson avec la mer de 2100. Les cartes et les films se font ensuite avec `cartes/nantes/inondation_rendu.py` et `cartes/nantes/inondation_film.py`.

### La Loire à Nantes (modèle de l'application)

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`loire_modele.py`](nantes/loire_modele.py) | Niveau de la Loire à Nantes, heure par heure, d'après le débit à Montjean et la marée astronomique (9 ondes). Calé sur la plus haute eau de chaque jour mesurée depuis 1999. | `app/site/loire.json` (lu par `app/site/nantes.html`) et un bilan du calage à l'écran |

### L'estuaire en 1D (mer +1 m)

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`download_estuaire.py`](nantes/download_estuaire.py) | Télécharge sur Hub'Eau le dernier mois de hauteurs d'eau de Montoir à Mauves (6 stations) et le débit de la Loire à Montjean. | `data/estuaire/<code>_H.csv`, `data/estuaire/montjean_Q.csv` |
| [`estuaire_1d.py`](nantes/estuaire_1d.py) | Modèle 1D de Saint-Nazaire à Ancenis. `calage` ajuste la rugosité et le fond du chenal sur les marées mesurées à Nantes et Mauves ; `table` calcule ce qu'une mer +1 m ajoute à Nantes selon le débit ; `figure` dessine le résultat. | `data/estuaire/calage.json`, `data/estuaire/transfert_mer.json` (lu par `inondation.py s7`), `out/estuaire_mer_plus_1m.png` |

### Les chemins de la pluie (talwegs)

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`hydrographie.py`](nantes/hydrographie.py) | Relief conditionné à 5 m, accumulation, talwegs, noms des cours d'eau (BD TOPO, OSM, BD TOPAGE), grands bassins et bassins versants. Zone : `data/ext` par défaut, `HYDRO_DIR=data/grand` pour le grand périmètre. `RESEAU_SEUL=1` s'arrête après les talwegs. | Dans la zone : `troncons_nommes.geojson`, `osm_complements.geojson`, `acc_5m.npy`, `talwegs.geojson` ; sans `RESEAU_SEUL` : `grands_bv_5m.npy`, `bv_top_5m.npy`, `bv_sub_5m.npy`, `bv_info.json` |
| [`nm_talwegs.py`](nantes/nm_talwegs.py) | Axes de ruissellement de toute Nantes Métropole au pas de 4 m, avec la surface drainée et la surface qui ruisselle vraiment (CoSIA). `BATI=1` : bâtiments en obstacles. `SEUIL_HA` : 1 ha par défaut. | `data/nm/talwegs_4m.geojson` et `data/nm/acc_4m.npy` ; `data/nm/talwegs_4m_bati.geojson` avec `BATI=1` |
| [`talwegs_fins.py`](nantes/talwegs_fins.py) | Même méthode au pas de 2 m, sur `blordiere` (par défaut), `reze` (toute la commune) ou `app` (16 × 14 km). `SEUIL_HA` : 0,5 ha par défaut ; `BATI=1`. | `data/blordiere/` ou `data/<zone>_fin/talwegs_2m[_<seuil>ha][_bati].geojson` |
| [`talwegs_grand.py`](nantes/talwegs_grand.py) | Même méthode au pas de 4 m sur le grand périmètre (26 × 21 km, jusqu'au lac de Grand-Lieu), pour les affiches. `SEUIL_HA` : 0,1 ha par défaut. | `data/grand_fin/talwegs_4m_<seuil>ha.geojson` |
| [`talwegs_blordiere.py`](nantes/talwegs_blordiere.py) | Chemins très fins (LiDAR à 1 m, dès 100 m² drainés) du quartier de la Blordière : l'eau suit les rues et contourne les bâtiments. | `data/blordiere/talwegs_1m_100m2.geojson`, `data/blordiere/mnt_burn_1m.tif` |

Ces fichiers servent ensuite à l'application (`app/scripts/nm_app.py`, `app/scripts/app_reseau.py`) et aux affiches de `cartes/nantes/`.

## redon/

Un modèle statique : une surface d'eau tendue entre quatre stations (la Vilaine à Avessac, Redon et Rieux ; l'Oust à l'Île aux Pies), puis le relief à 5 m. Une case est en eau si elle est sous ce niveau et reliée à la rivière.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`redon_niveaux.py`](redon/redon_niveaux.py) | Télécharge sur Hub'Eau la hauteur maximale de chaque jour aux quatre stations et la ramène en mètres NGF. | `data/redon/niveaux.json` |
| [`redon_eau.py`](redon/redon_eau.py) | Calcule l'eau de l'été, de l'hiver ordinaire et de la crue de janvier 2025, puis dessine une affiche A3. `REFAIRE=1` refait le calcul gardé en cache ; `DPI` vaut 300 par défaut. | `data/redon/eau.npz` (relu par `cartes/redon/redon_3d.py`), `data/redon/eau_stats.json`, `out/france/redon_ete_hiver_A3.png`, `.pdf` et `_apercu.jpg` |
| [`redon_crues.py`](redon/redon_crues.py) | Vingt ans de crues à Redon (2005-2026) : la chronique, la pluie du bassin (Météo-France), le débit des rivières, les périodes de retour. Lit les hectares et bâtiments de `app/site/redon/meta.json`. Expliqué dans [docs/CRUES_REDON.md](../docs/CRUES_REDON.md). | `data/redon/crues/crues.json` (repris par la page `/redon/`), `out/france/redon_crues_*.png` |

## quimper/

Un modèle statique fait pour des rivières en pente : chaque case se compare à la surface d'été du lit le plus proche, plus la montée mesurée aux stations. Les murs des quais sont lus dans le LiDAR à 2 m ; la marée remonte jusqu'à Locmaria.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`quimper_niveaux.py`](quimper/quimper_niveaux.py) | Télécharge sur Hub'Eau la hauteur maximale de chaque jour à Tréodet et Locmaria (Odet), Kerjean (Jet) et au Moulin Vert (Steïr). | `data/quimper/niveaux.json` |
| [`quimper_eau.py`](quimper/quimper_eau.py) | Calcule l'eau de l'été, de l'hiver ordinaire et de la crue du 21 janvier 2026. Lancé seul, il écrit seulement `data/quimper/eau.npz`, qu'aucun autre script du dépôt ne lit : la page vient de `app/scripts/app_lieu.py quimper`. | `data/quimper/eau.npz` |

## lieux/

Le modèle de Quimper rendu générique, pour Quimperlé, Rennes et Brest : la surface d'été qui suit la pente du lit, la montée mesurée aux stations répartie selon la distance dans la vallée, et la mer à part (ce que le LiDAR ou CoSIA ne couvre pas, d'un seul tenant avec le bord du cadre), qui gagne toute case plus basse qu'elle qui la touche. Une basse terre qui prendrait la surface d'été d'un ruisseau plus haut qu'elle prend celle du lit plus bas où elle s'égoutte. À Brest, un nœud de plus : la pleine mer + 15 m, un tsunami d'école, statique.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`lieux.py`](lieux/lieux.py) | Les lieux : cadre, stations Hub'Eau, station de la mer et zéro de son échelle, rivières principales, crue de référence, tsunami. | — |
| [`niveaux.py`](lieux/niveaux.py) | `niveaux.py <lieu>` : télécharge sur Hub'Eau la hauteur maximale de chaque jour aux stations du lieu. | `data/<lieu>/niveaux.json` |
| [`eau.py`](lieux/eau.py) | `LIEU=<lieu> eau.py` : calcule les scénarios. Lancé seul, il écrit seulement `data/<lieu>/eau.npz`, pour contrôle : la page vient de `app/scripts/app_lieu.py <lieu>`. | `data/<lieu>/eau.npz` |

## reze_v0/

La toute première démo, sur Rezé seul (7 × 7 km). Les paramètres sont illustratifs et non calés. Elle est décrite dans [docs/v0_reze.md](../docs/v0_reze.md). Ses données sont à la racine de `data/`.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`hydro.py`](reze_v0/hydro.py) | Rastérise bâti et eau, calcule une crue « baignoire connectée » de 4 à 7 m NGF et une pluie de 50 mm en 2D au pas de 5 m. Contient le solveur `rain_sim` repris par `pluie.py`. | `data/bati_h_2m.npy`, `data/eau_2m.npy`, `data/lit_2m.npy`, `data/crue_bathtub_2m.npz`, `data/pluie_5m.npz`, `data/permeable_5m.npy` |
| [`pluie.py`](reze_v0/pluie.py) | Relance la pluie à la résolution voulue : `[pas_m] [durée_s]`, 5 m et 4 500 s par défaut. `--ocs` prend l'occupation du sol OCS 2022 de Nantes Métropole. | `data/pluie_<pas>m[_ocs].npz`, `data/ocs_<pas>m.npy` avec `--ocs` |
| [`ocs_params.py`](reze_v0/ocs_params.py) | Table des 32 postes de l'OCS 2022 : part imperméable, rugosité, infiltration. Module, ne se lance pas seul. | rien |
| [`cartes.py`](reze_v0/cartes.py) | Cartes 2D : relief ombré, crues de 4 à 7 m, et la pluie si on lui passe un fichier `.npz`. | `out/carte_mnt.png`, `out/carte_crues.png`, `out/carte_pluie_hmax.png` |
| [`water_meshes.py`](reze_v0/water_meshes.py) | Transforme les hauteurs d'eau en maillages à importer dans Blender. | `data/mesh_crue_*.npz`, `data/mesh_pluie_*.npz` |
| [`reseau.py`](reze_v0/reseau.py) | Réseau d'écoulement de Rezé à 5 m : accumulation, grands bassins, bassins versants des ruisseaux nommés. | `data/mnt_burn_5m.tif`, `data/acc_5m.npy`, `data/grands_bv_5m.npy`, `data/bv_5m.npy`, `data/bv_noms.json` (lus par `cartes/nantes/carte_hd.py`) |

## Modules importés par d'autres dossiers

| Module | Importé par |
|---|---|
| `simulation/redon/redon_eau.py` | `app/scripts/app_lieu.py redon` ; `cartes/redon/redon_zoom.py`, `redon_film.py`, `redon_3d.py` |
| `simulation/quimper/quimper_eau.py` | `app/scripts/app_lieu.py quimper` |
| `simulation/lieux/eau.py` (lieu choisi par la variable `LIEU`) | `app/scripts/app_lieu.py quimperle`, `rennes`, `brest` |
| `simulation/reze_v0/hydro.py`, `ocs_params.py` | `simulation/reze_v0/pluie.py` |

Ces scripts ajoutent eux-mêmes `simulation/redon`, `simulation/quimper` ou `simulation/lieux` à `sys.path` : il suffit de les lancer depuis la racine. Importer `redon_eau` ou `quimper_eau` charge déjà leurs données (relief, niveaux, BD TOPO, occupation du sol, bâtiments) ; seul le bloc final (calcul des trois scénarios, affiche) ne s'exécute pas.

## Pour tout refaire, dans l'ordre

```bash
mkdir -p data/grand data/ext data/nm data/blordiere data/cosia data/crues data/mns out   # dossiers que certains scripts ne créent pas

# Nantes Sud-Loire : inondation 2D et estuaire
.venv/bin/python telechargement/download_grand.py                         # relief, BD TOPO, OSM, TOPAGE, photo, CoSIA sur 26 × 21 km
RESEAU_SEUL=1 HYDRO_DIR=data/grand .venv/bin/python simulation/nantes/hydrographie.py   # troncons_nommes.geojson, acc_5m.npy
.venv/bin/python simulation/nantes/inondation_prep.py                     # data/crues/grille.npz
.venv/bin/python simulation/nantes/download_estuaire.py                   # data/estuaire/*.csv
.venv/bin/python simulation/nantes/estuaire_1d.py calage
.venv/bin/python simulation/nantes/estuaire_1d.py table                   # data/estuaire/transfert_mer.json
.venv/bin/python simulation/nantes/estuaire_1d.py figure                  # facultatif : out/estuaire_mer_plus_1m.png
.venv/bin/python simulation/nantes/inondation.py s7 --dx20                # demande data/crues/loire_anne_bretagne_H.csv (voir plus bas)

# La Loire à Nantes, pour l'application
.venv/bin/python app/scripts/download_historique.py                       # data/historique/*.csv
.venv/bin/python simulation/nantes/loire_modele.py                        # app/site/loire.json

# Chemins de la pluie
.venv/bin/python telechargement/download_metropole.py                     # data/nm, 43 × 29 km
.venv/bin/python simulation/nantes/nm_talwegs.py
BATI=1 .venv/bin/python simulation/nantes/nm_talwegs.py
SEUIL_HA=0.1 .venv/bin/python simulation/nantes/talwegs_grand.py
.venv/bin/python telechargement/download_ext.py                           # data/ext, 16 × 14 km
RESEAU_SEUL=1 .venv/bin/python simulation/nantes/hydrographie.py         # data/ext : talwegs et noms, pour les affiches de cartes/nantes
.venv/bin/python telechargement/download_cosia_classes.py                 # facultatif : pondère par l'occupation du sol
SEUIL_HA=0.1 .venv/bin/python simulation/nantes/talwegs_fins.py app
.venv/bin/python simulation/nantes/talwegs_fins.py reze                   # data/reze_fin, pour l'affiche relief_reze de cartes/nantes
echo '{"bbox_l93": [355800, 6683500, 358200, 6686900]}' > data/blordiere/meta.json   # cadre du quartier (aucun script ne l'écrit)
.venv/bin/python telechargement/download_blordiere.py                     # relief à 1 m
.venv/bin/python simulation/nantes/talwegs_fins.py blordiere
.venv/bin/python simulation/nantes/talwegs_blordiere.py

# Redon (données : ZONE=redon telechargement/donnees_lf.py, voir telechargement/)
.venv/bin/python simulation/redon/redon_niveaux.py
.venv/bin/python simulation/redon/redon_eau.py                            # eau.npz et affiche A3, avant cartes/redon/ ; la page vient de app/scripts/app_lieu.py redon

# Quimper (données : ZONE=quimper, quimper_app et quimper_ville (étape lidar) de telechargement/donnees_lf.py ; data/quimper/mer_5m.npy, voir plus bas)
.venv/bin/python simulation/quimper/quimper_niveaux.py
.venv/bin/python simulation/quimper/quimper_eau.py                        # facultatif ; la page vient de app/scripts/app_lieu.py quimper

# Quimperlé, Rennes, Brest (données : ZONE=quimperle, rennes, brest de telechargement/donnees_lf.py)
for l in quimperle rennes brest; do .venv/bin/python simulation/lieux/niveaux.py $l; LIEU=$l .venv/bin/python simulation/lieux/eau.py; done   # eau.py facultatif

# Rezé, première démo
.venv/bin/python telechargement/download.py                               # data/ : relief 2 m, photo 1 m, BD TOPO
.venv/bin/python telechargement/bbox.py                                   # data/reze_l93.geojson
.venv/bin/python simulation/reze_v0/hydro.py
.venv/bin/python simulation/reze_v0/pluie.py 5 4500 --ocs                 # demande data/ocs2022_l93.geojson (voir plus bas)
.venv/bin/python simulation/reze_v0/cartes.py data/pluie_5m.npz
.venv/bin/python simulation/reze_v0/water_meshes.py
.venv/bin/python simulation/reze_v0/reseau.py
```

## Bon à savoir

- **Environnement** : `.venv/bin/pip install -r requirements.txt`. Les modèles d'inondation et d'estuaire utilisent `numba`, les chemins de la pluie `pysheds`. Aucun script de ce dossier ne lance Blender : `water_meshes.py` écrit seulement des `.npz`.
- **Temps de calcul** (d'après [docs/MODELE_INONDATION.md](../docs/MODELE_INONDATION.md), en cases de 20 m) : une dizaine de minutes pour un scénario de 5 jours, de 1 h 10 à 4 h 30 pour les scénarios de 40 jours (s5, s6, s7). `talwegs_grand.py` moyenne le relief à 4 m parce qu'au pas de 2 m le calcul ne tient pas en mémoire.
- **Entrées sans script producteur dans le dépôt** :
  - `data/crues/loire_anne_bretagne_H.csv`, lu par `inondation.py` et `loire_modele.py` : un mois de hauteurs mesurées toutes les 10 minutes à Nantes, pont Anne de Bretagne (Hub'Eau, station M800001010, en millimètres à l'échelle). Il a la même forme que `data/estuaire/M800001010_H.csv` (une ligne d'en-tête, puis date et hauteur).
  - `data/ocs2022_l93.geojson`, lu par `pluie.py --ocs` : l'OCS 2022 de Nantes Métropole (données ouvertes de la métropole), reprojetée en Lambert-93, avec le code du poste de niveau 3 dans la propriété `c`.
  - `<zone>/topage_BassinVersantTopographique_FXX.geojson` : les bassins versants de la BD TOPAGE (Sandre). `hydrographie.py` en a besoin sans `RESEAU_SEUL=1` ; `telechargement/download_grand.py` ne télécharge que les cours d'eau TOPAGE.
  - `data/raw/reze_contour.geojson`, lu par `telechargement/bbox.py` : la limite communale de Rezé en longitude et latitude (geo.api.gouv.fr, d'après [docs/v0_reze.md](../docs/v0_reze.md)).
  - `data/quimper/mer_5m.npy`, lu par `quimper_eau.py` : la mer du cadre de Quimper. Il est écrit, et gardé en cache, par `cartes/lieux/zone.py` lancé avec `ZONE=quimper`.
  - `data/france/polices/avenir_*.ttf`, pour l'affiche de `redon_eau.py` seulement : des polices Avenir Next tirées de macOS. Le calcul de l'eau n'en a pas besoin.
- **Deux scripts écrivent `acc_5m.npy`** à deux endroits différents : `nantes/hydrographie.py` dans sa zone (`data/ext` ou `data/grand`), `reze_v0/reseau.py` à la racine de `data/`. Ils ne se gênent pas.
- **Le modèle 2D n'est pas calé sur une crue observée**, et les scénarios extrêmes sont des hypothèses. Les limites sont détaillées dans le [README racine](../README.md#ce-que-ce-travail-ne-dit-pas) et dans [docs/MODELE_INONDATION.md](../docs/MODELE_INONDATION.md).
