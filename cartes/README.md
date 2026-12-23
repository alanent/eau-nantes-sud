# cartes/ : affiches, vues en relief et films

*Retour au [README principal](../README.md).*

Ce dossier fabrique les images de l'étude : affiches à plat, vues en relief rendues par Blender, films. Les scripts lisent les données
téléchargées par [telechargement/](../telechargement/README.md) et calculées par [simulation/](../simulation/README.md) ;
`france/` et `lieux/` calculent en plus leur propre réseau d'écoulement. Tout se lance **depuis la racine du dépôt**.
Les rendus vont dans `out/`, qui n'est pas versionné. Des aperçus sont dans la [galerie](../docs/galerie/index.html).

| Dossier | Contenu |
|---|---|
| [nantes/](#cartesnantes--nantes-sud-loire-et-nantes-métropole) | affiches « Les chemins de l'eau » et « La circulation de l'eau », leurs vues en relief, cartes et films d'inondation |
| [france/](france/README.md) | la carte « 1001 cours d'eau en France », la carte muette, le jeu de cartes des confluences |
| [lieux/](lieux/README.md) | la même carte sur un cadre fin (Nantes Métropole, Sèvre, Erdre, Quimper, Livradois-Forez, Bretagne…) et ses vues 3D |
| [redon/](#cartesredon--redon-et-les-marais-de-loust) | Redon : cartes été-hiver, vue 3D « dessin », perspective, films |

Le principe des vues en relief (texture, rendu Blender, habillage) est expliqué dans [docs/BLENDER_3D.md](../docs/BLENDER_3D.md).

## cartes/nantes : Nantes Sud-Loire et Nantes Métropole

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| `affiche_relief.py <zone>` | « Les chemins de l'eau », version relief : photo aérienne sombre, ombrage LiDAR, eau en turquoise. Zones `blordiere`, `reze`, `sud_loire`, `grand` | `out/relief_<zone>.png/.pdf/_apercu.jpg` ; `TEXTURE=1` : `out/_texture_<zone>.png` ; `BASEONLY=1` : `out/_base_<zone>.jpg` |
| `vue_3d.py` (Blender) | drape une texture sur le relief exagéré et rend la vue inclinée depuis le sud | `out/_3d_<zone>.png` et `.json` |
| `affiche_3d.py <zone>` | titre, légende et mini-carte sur la vue 3D | `out/relief3d_<zone>.*` |
| `produire_affiches.sh [zones]` | enchaîne les quatre étapes ci-dessus pour chaque zone | les affiches `relief_*` et `relief3d_*` |
| `affiche_nm.py <zone>` | affiches claires de Nantes Métropole : `nm`, `loire`, `sevre`, `erdre`. Options `FOND=papier\|ortho\|mixte`, `TRAIT=uni`, `MILIEUX=1`, `RUISS=1` | `out/nm_<zone>.*` ; `TEXTURE=1` : `out/_texture_nm_<zone>.png` ; argument `3d` ou `plein` (après le rendu Blender) : `out/nm_<zone>_3d.*` ou `_plein.*` |
| `affiche_circulation.py [dpi] [sombre] [grand]` | « La circulation de l'eau » en une encre, Nantes Sud-Loire (ou jusqu'au lac de Grand-Lieu avec `grand`) | `out/affiche_circulation_eau[_grand][_sombre].*` ; `TEXTURE=1` : `out/_texture_circulation[_grand].png` |
| `vue_3d_circulation.py` (Blender) | la même carte, grand périmètre, en relief | `out/_3d_circulation.png` et `.json` |
| `affiche_circulation_3d.py [plein]` | habillage de cette vue | `out/affiche_circulation_eau_3d.*` |
| `affiche_circulation_blordiere.py [dpi]` | « La circulation de l'eau » à l'échelle du quartier de la Blordière (Rezé), chemins dès 100 m² | `out/affiche_blordiere_eau.*` ; `TEXTURE=1` : texture et `data/blordiere/relief_3d.npy` |
| `vue_3d_blordiere.py` (Blender) | la Blordière en relief au pas de 1 m, bâtiments levés | `out/_3d_blordiere.png` et `.json` |
| `affiche_blordiere_3d.py` | habillage (`FEUILLE=A3` pour un A3) | `out/affiche_blordiere_eau_3d.*` |
| `affiche_hydro.py blordiere\|sud_loire` | version plus ancienne : cours d'eau colorés (permanent, temporaire, busé) sur photo sombre | `out/affiche_<zone>.*` |
| `affiche_blordiere.py` | première affiche de la Blordière | `out/affiche_blordiere.*` |
| `carte_hydro.py`, `carte_hd.py` | cartes de Rezé : bassins versants, réseau hiérarchisé | `out/carte_hydrographie_reze.*`, `out/carte_hd_reseau_hydro_reze.*` |
| `ancres_3d.py` | place des noms de cours d'eau pour une vue 3D de Sud-Loire | `data/sud_loire_ancres.json` |
| `inondation_rendu.py <sc> [carte\|film\|tout]` | un scénario d'inondation : carte des hauteurs maximales (100 × 70 cm) et film | `out/inondation_<sc>[SUF].*` et `.mp4` (`SUF=_20` : simulation au pas de 20 m) |
| `inondation_film.py <sc>` | film 1920 × 1080 d'un scénario (s3 à s7), avec carton, frise des niveaux et de la pluie | `out/film_<nom du scénario>.mp4` |
| `minicarte.py` | module importé (carte de situation des communes) ; ne se lance pas | — |

### Pour tout refaire, dans l'ordre

```bash
# 0. Avant : les fonds (telechargement/download_ext.py, download_grand.py, download_metropole.py, download_blordiere.py,
#    download_mns.py <zone>, download_cosia.py <zone>, download_zones_humides.py), les écoulements
#    (simulation/nantes/hydrographie.py, talwegs_fins.py, talwegs_grand.py, talwegs_blordiere.py, nm_talwegs.py)
#    et app/site/meta.json (app/scripts/nm_app.py), qui donne les noms de lieux à affiche_nm.py et inondation_film.py.
BLENDER=/chemin/vers/blender        # voir « Bon à savoir »

# 1. « Les chemins de l'eau », à plat et en relief (affiche_relief, texture, Blender, habillage)
BLENDER=$BLENDER cartes/nantes/produire_affiches.sh blordiere reze sud_loire grand   # les quatre zones (ce sont aussi celles par défaut)

# 2. Affiches claires de la métropole (ici nm ; de même loire, sevre, erdre)
.venv/bin/python cartes/nantes/affiche_nm.py nm
TEXTURE=1 .venv/bin/python cartes/nantes/affiche_nm.py nm
$BLENDER -b --factory-startup -P cartes/nantes/vue_3d.py -- nm_nm
.venv/bin/python cartes/nantes/affiche_nm.py nm 3d

# 3. « La circulation de l'eau », grand périmètre, à plat puis en relief
.venv/bin/python cartes/nantes/affiche_circulation.py 300 grand
TEXTURE=1 .venv/bin/python cartes/nantes/affiche_circulation.py 450 grand
$BLENDER -b --factory-startup -P cartes/nantes/vue_3d_circulation.py
.venv/bin/python cartes/nantes/affiche_circulation_3d.py

# 4. La Blordière, à plat puis en relief
.venv/bin/python cartes/nantes/affiche_circulation_blordiere.py
TEXTURE=1 .venv/bin/python cartes/nantes/affiche_circulation_blordiere.py 600
$BLENDER -b --factory-startup -P cartes/nantes/vue_3d_blordiere.py
.venv/bin/python cartes/nantes/affiche_blordiere_3d.py

# 5. Inondation (après simulation/nantes/inondation_prep.py et inondation.py <sc> --dx20)
BASEONLY=1 .venv/bin/python cartes/nantes/affiche_relief.py sud_loire   # le fond : out/_base_sud_loire.jpg
.venv/bin/python cartes/nantes/inondation_film.py s3                    # TEST=1 : trois images de contrôle
SUF=_20 .venv/bin/python cartes/nantes/inondation_rendu.py s3 carte
```

L'étape `BASEONLY=1` est indispensable aux films : `inondation_rendu.py` et `inondation_film.py` lisent `out/_base_sud_loire.jpg`,
et seul `affiche_relief.py` le fabrique. Elle demande `data/mns/sud_loire.npy` (`telechargement/download_mns.py sud_loire`) ;
les films demandent aussi `data/cosia/sud_loire_eau.npy` (`telechargement/download_cosia.py sud_loire`).

## cartes/redon : Redon et les marais de l'Oust

Les cartes reprennent le modèle d'eau de `simulation/redon/redon_eau.py` (le niveau des quatre stations tendu le long des vallées).
`redon_zoom.py` le refait au pas de 1 ou 2 m sur un cadre plus petit ; la plupart des autres scripts l'importent.
Les rendus vont dans `out/france/`.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| `redon_zoom.py` | les Bandes d'en Haut (Saint-Jean-la-Poterie) en été et en hiver, A3. `ZOOM=large` ou `ZOOM=grand` pour un cadre plus large | `out/france/redon_bandes_ete_hiver_A3.*` (ou `redon_large_…`, `redon_grand_…`) |
| `redon_une.py` | une seule carte : eau de l'été, ce que la crue de chaque hiver ajoute, limite de la crue de janvier 2025, une coupe | `out/france/redon_large_une_carte_A3.*` |
| `redon_film.py` | une année d'eau à Redon, jour par jour (septembre 2024 à août 2025) | `out/france/redon_annee_2024_2025.mp4` |
| `redon_zoom_film.py` | la même année sur le marais des Bandes, au mètre | `out/france/redon_bandes_annee_2024_2025.mp4` |
| `redon_3d.py prepare lointain rendu affiche` | la vue 3D « dessin » : sol peint, eau de l'été et de l'hiver, arbres et maisons, rendu Blender puis affiche. `CADRE3D=bandes` (A3) ou `grand` (A1) | `data/redon_3d/` (ou `data/redon_grand_3d/`), puis `out/france/redon_bandes_3d_A3.*` ou `redon_grand_3d_A1.*` |
| `redon_3d_blender.py` | le côté Blender de la vue 3D, lancé par `redon_3d.py rendu` | `vue.png`, `reperes.json` |
| `redon_3d_affiche.py` | la mise en page de l'affiche 3D, lancée par `redon_3d.py affiche` | l'affiche |
| `redon_3d_cadres.py` | les deux cadres 3D ; module importé | — |
| `redon_3d_perspective.py` | une vue en perspective des Bandes, avec la brume, puis les noms et un cartouche | `out/france/redon_bandes_3d_perspective.png/.jpg` |
| `redon_3d_film.py` | survol des Bandes d'en Haut jusqu'à Redon | `out/france/redon_bandes_3d_survol.mp4` |
| `redon_3d_crue.py` | film de la crue du grand Redon : hiver 2024-2025, puis un scénario fictif un mètre plus haut | `out/france/redon_grand_crue.mp4` |

### Pour tout refaire, dans l'ordre

```bash
# 0. Fonds et modèle (voir telechargement/ et simulation/)
ZONE=redon .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux
ZONE=redon_bandes RES=1 .venv/bin/python telechargement/donnees_lf.py fin lieux
ZONE=redon_large RES=2 .venv/bin/python telechargement/donnees_lf.py fin lieux
ZONE=redon_grand RES=2 .venv/bin/python telechargement/donnees_lf.py fin lieux    # pour ZOOM=grand et CADRE3D=grand
.venv/bin/python simulation/redon/redon_niveaux.py
.venv/bin/python simulation/redon/redon_eau.py

# 1. Cartes et films à plat
.venv/bin/python cartes/redon/redon_zoom.py
ZOOM=large .venv/bin/python cartes/redon/redon_zoom.py
.venv/bin/python cartes/redon/redon_une.py
.venv/bin/python cartes/redon/redon_film.py
.venv/bin/python cartes/redon/redon_zoom_film.py

# 2. Vues 3D « dessin » (ESSAI=1 pour un essai rapide ; BLENDER=... pour le chemin de Blender)
.venv/bin/python cartes/redon/redon_3d.py prepare lointain rendu affiche
CADRE3D=grand .venv/bin/python cartes/redon/redon_3d.py prepare lointain rendu affiche

# 3. Perspective (demande data/redon_3d/perspective_camera.json, voir plus bas)
$BLENDER -b --factory-startup --python cartes/redon/redon_3d_perspective.py
.venv/bin/python cartes/redon/redon_3d_perspective.py

# 4. Films 3D : les images dans Blender, puis le montage
$BLENDER -b --factory-startup --python cartes/redon/redon_3d_film.py
.venv/bin/python cartes/redon/redon_3d_film.py
.venv/bin/python cartes/redon/redon_3d_crue.py prepare
$BLENDER -b --factory-startup --python cartes/redon/redon_3d_crue.py
.venv/bin/python cartes/redon/redon_3d_crue.py montage
```

## Bon à savoir

- **Installation** : `.venv` et `requirements.txt`, comme dans le [README principal](../README.md).
- **Blender 4.x** pour les vues en relief, **ffmpeg** pour les films (`inondation_*.py`, `redon_film.py`, `redon_zoom_film.py`,
  `redon_3d_film.py`, `redon_3d_crue.py`).
- **Chemin de Blender** : par défaut `/Volumes/Blender/Blender.app/Contents/MacOS/Blender` (un Mac). `produire_affiches.sh`,
  `redon_3d.py` et, dans `lieux/`, `vue3d_lf.py` et `vue3d_lieu.py` lisent la variable `BLENDER`. Les autres scripts Blender
  (`vue_3d*.py`, `redon_3d_perspective.py`, `redon_3d_film.py`, `redon_3d_crue.py`) se lancent avec votre Blender :
  `<blender> -b --factory-startup --python <script>`.
- **Polices** : les scripts de `nantes/` chargent Avenir Next et Didot depuis `/System/Library/Fonts` (macOS seulement). Ceux de
  `redon/`, `france/` et `lieux/` lisent `data/france/polices/avenir_*.ttf` (regular, medium, demi et leurs italiques) : ces fichiers
  ne sont pas fournis, aucun script ne les crée (sauf `avenir_etroit_italique.ttf`, extrait par `france/carte.py` d'une police macOS).
  Ailleurs que sur un Mac, il faut changer les chemins de police dans les scripts.
- **Données sans script dans le dépôt**, à obtenir à part :
  - `data/nm_communes.geojson`, les contours des communes de la métropole (lu par `nantes/minicarte.py`, et donc
    `affiche_relief.py`, `affiche_3d.py`, `inondation_rendu.py` ; aussi par `lieux/zone.py`, `lieux/vue3d_ville.py`, `app/scripts/nm_app.py`) ;
  - `data/grand_fin/communes44.json`, noms, centres et populations des communes (lu par `affiche_circulation.py grand`) ;
  - `data/blordiere/meta.json`, `ortho_30cm.jpg` et `lieux.geojson` (emprise, photo aérienne et lieux-dits de la Blordière) ;
  - `data/ortho_reze_50cm.jpg`, la photo aérienne de Rezé à 50 cm (lue par `nantes/carte_hd.py`) ;
  - pour `france/` (et `lieux/`, qui reprend le modèle de la France) : les contours de Natural Earth et `data/france/regions.json` (voir [telechargement/](../telechargement/README.md#la-france-entière)) ;
  - `data/redon_3d/perspective_camera.json` : la caméra de la perspective de Redon, réglée à la main dans Blender
    (clés `matrice`, `px`, `lens`, `capteur`, `shift`).
- **Zone `grand` de `affiche_relief.py`** : elle lit `data/mns/grand.npy` et `data/cosia/grand_eau.npy`, écrits par
  `telechargement/download_grand.py` (étapes `mns` et `cosia`) et non par `download_mns.py` ni `download_cosia.py`, qui n'ont pas
  d'entrée `grand`. Les zones `blordiere`, `reze` et `sud_loire` demandent, elles, `download_mns.py <zone>` et `download_cosia.py <zone>`.
- **`carte_hd.py`** lit les fichiers de la toute première démo sur Rezé (`data/reze_l93.geojson`, `data/bv_5m.npy`…), produits par
  `telechargement/bbox.py`, `telechargement/download.py` et `simulation/reze_v0/reseau.py`, et `data/ortho_reze_50cm.jpg` (voir plus haut).
- Les affiches sont lourdes (300 dpi, jusqu'à 100 × 70 cm) : prévoir plusieurs Go de mémoire. Les rendus en pleine définition
  sont sur le Drive cité dans le [README principal](../README.md).

## La maquette réaliste de Nantes : `jumeau/`

Les scripts de `cartes/jumeau/` fabriquent la ville en 3D de la page `/jumeau-naoned` : toits, sol, façades, arbres, ponts, monuments, intérieurs. L'ordre des commandes est dans [docs/JUMEAU.md](../docs/JUMEAU.md) ; l'en-tête de chaque script dit ce qu'il lit et ce qu'il écrit.
