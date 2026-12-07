# L'eau à Nantes Sud-Loire : chemins de la pluie, crues et affiches

Où va l'eau quand il pleut sur Rezé, Bouguenais, Vertou ou Saint-Sébastien ? Jusqu'où montent la Loire et la Sèvre Nantaise si tout arrive en même temps, et que change une mer plus haute d'un mètre en 2100 ?

Ce dépôt rassemble le code d'une étude menée entièrement sur des **données ouvertes** (LiDAR HD de l'IGN, BD TOPO, Hub'Eau) : cartes du réseau d'écoulement, modèle d'inondation 2D, modèle 1D de l'estuaire, films, application web et affiches.

> **Tous les rendus en pleine définition** (affiches PDF 300 dpi, films MP4) sont dans ce dossier partagé :
> **https://drive.google.com/drive/folders/1D5PZKtNiZ_JbezI_DDx2r7nr4BJjUWSc?usp=sharing**

> **Avertissement.** Ce travail est une exploration personnelle, pas une étude réglementaire. Les scénarios sont illustratifs et ne remplacent ni les plans de prévention des risques d'inondation (PPRI), ni Vigicrues. Les limites sont détaillées plus bas.

![La circulation de l'eau, de la Loire au lac de Grand-Lieu, vue en relief](docs/img/circulation_3d.jpg)

## En images

| La circulation de l'eau, Nantes Sud-Loire | Le quartier de la Blordière (Rezé) | La Blordière en relief |
|---|---|---|
| ![Affiche 2D Nantes Sud-Loire](docs/img/circulation_2d.jpg) | ![Affiche 2D de la Blordière](docs/img/blordiere_2d.jpg) | ![Affiche 3D de la Blordière](docs/img/blordiere_3d.jpg) |

| Tout le périmètre étudié, jusqu'à Grand-Lieu | Modèle d'inondation : crue type 1910 |
|---|---|
| ![Affiche grand périmètre](docs/img/circulation_grand.jpg) | ![Carte des hauteurs d'eau maximales, scénario s3](docs/img/inondation_s3.jpg) |

| Film « mousson record » : 5 405 mm en 40 jours | Estuaire : ce qu'une mer à +1 m donne à Nantes |
|---|---|
| ![Image de fin du film mousson](docs/img/film_mousson.jpg) | ![Modèle 1D de l'estuaire](docs/img/estuaire_mer_plus_1m.jpg) |

## La démarche

Le travail avance en quatre étages. Chacun s'appuie sur le précédent et peut être relancé seul.

### 1. Le relief et les chemins de la pluie
- **Donnée** : le modèle numérique de terrain LiDAR HD de l'IGN, du pas de 4 m (26 × 21 km, de la Loire au lac de Grand-Lieu) au pas de 1 m (un quartier).
- **Méthode** : direction d'écoulement D8 (`pysheds`) après comblement des cuvettes. Les cours d'eau de la BD TOPO sont creusés de 2 m dans le relief pour que l'eau les rejoigne. À l'échelle du quartier, les bâtiments sont des obstacles de 4 m.
- **Résultat** : pour chaque point, la surface de terrain dont la pluie passe par là. Un chemin est tracé dès 1 000 m² drainés (100 m² à l'échelle du quartier), et son trait s'épaissit avec cette surface.
- **Contrôle** : les talwegs calculés sont confrontés aux cours d'eau nommés de la BD TOPO, de la BD TOPAGE et d'OpenStreetMap (58 cours d'eau nommés recoupés).

### 2. Le modèle d'inondation 2D
- **Méthode** : schéma inertiel local (Bates et al., 2010 ; de Almeida et al., 2012), écrit en `numba`, sur une grille de 20 m. Imperméabilisation et bâti viennent de l'occupation du sol CoSIA de l'IGN.
- **Conditions aux limites** : niveau de la Loire imposé (marée mesurée à Nantes par Hub'Eau, plus crue et surcote), débit de la Sèvre Nantaise injecté à l'amont, pluie sur tout le domaine avec infiltration et réseau pluvial forfaitaire.
- **Sept scénarios**, du plus courant au plus extrême : grande marée et tempête, crue type 1910, quarante jours d'hiver extrême, mousson record (pluies de Cherrapunji et Mawsynram en juin 2022), et cette même mousson avec la mer de 2100.

### 3. Le modèle 1D de l'estuaire (mer +1 m)
- **Question** : quelle part d'une hausse de 1 m à Saint-Nazaire arrive à Nantes ?
- **Méthode** : équations de Saint-Venant 1D sans advection, de Saint-Nazaire à Ancenis, marée reconstituée par sept composantes harmoniques.
- **Calage** : sur les hauteurs mesurées à Nantes et à Mauves (Hub'Eau) et le débit à Montjean. Marnage de vives-eaux à Nantes : 5,36 m simulé pour 5,44 m mesuré.
- **Résultat** : à faible débit, la hausse arrive presque entière à Nantes (environ +0,9 m à pleine mer). En grosse crue, c'est le fleuve qui fixe le niveau, et il n'en reste qu'environ +0,5 m.

### 4. Les rendus
- **Affiches** : `matplotlib`, une seule encre (bleu outremer sur papier crème), 300 dpi. Les versions en relief sont rendues par Blender sans interface.
- **Films** : 1920 × 1080, 24 images par seconde, montés par `ffmpeg`.
- **Application web** : carte WebGL2 des scénarios, avec curseur de temps, hauteur d'eau au clic et vue 3D.

La méthode complète du modèle d'inondation (équations, paramètres, calage, table de transfert de la mer, limites) est dans **[docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md)**.

## Ce que ce travail ne dit pas

- **Le réseau pluvial n'est pas modélisé.** Caniveaux, avaloirs et tuyaux sont absents des chemins de la pluie, et représentés par une perte forfaitaire dans le modèle 2D.
- **Les digues, buses et ouvrages ne sont pas détaillés.** À 20 m, une digue étroite peut disparaître de la grille.
- **Les scénarios extrêmes sont des hypothèses, pas des prévisions.** La mousson record transpose à Nantes des pluies mesurées en Inde ; le pic de Loire associé suppose qu'une partie seulement du bassin est touchée.
- **Le modèle 1D de l'estuaire a une géométrie schématique.** Il donne des ordres de grandeur.
- **Le modèle 2D n'est pas calé sur une crue observée.** Rugosité et infiltration viennent de la littérature ; seule la cote de la Sèvre à Vertou est vérifiée, en régime permanent.

## Sources des données

| Donnée | Source | Licence |
|---|---|---|
| Relief (MNT, MNS LiDAR HD), photo aérienne, BD TOPO, CoSIA | IGN, Géoplateforme (WMS et WFS, sans clé) | Licence Ouverte Etalab 2.0 |
| Hauteurs et débits (Nantes, Mauves, Montjean) | Hub'Eau, Vigicrues | Licence Ouverte Etalab 2.0 |
| Occupation du sol OCS 2022 | Nantes Métropole | Licence Ouverte |
| Bassins versants | BD TOPAGE (Sandre) | Licence Ouverte |
| Noms de cours d'eau complémentaires | © les contributeurs d'OpenStreetMap | ODbL |
| Limites et centres des communes | geo.api.gouv.fr | Licence Ouverte |

Les données ne sont pas dans le dépôt (plusieurs gigaoctets) : les scripts `scripts/download*.py` les retéléchargent.

## Refaire les calculs

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/download_ext.py                 # relief, BD TOPO, photo aérienne sur 16 × 14 km
SEUIL_HA=0.1 .venv/bin/python scripts/talwegs_fins.py app  # chemins de la pluie au pas de 2 m
.venv/bin/python scripts/affiche_circulation.py 110      # affiche d'essai dans out/
```

Blender (4.x) n'est nécessaire que pour les vues en relief ; `ffmpeg` pour les films. Les commandes de chaque étape sont dans le journal ci-dessous et dans la documentation du modèle.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `scripts/` | téléchargement, calculs hydrologiques, modèles 1D et 2D, affiches, films |
| `docs/` | méthode du modèle d'inondation, illustrations |
| `app/` | application web (carte WebGL2 des scénarios) |
| `data/`, `out/` | données et rendus, non versionnés (voir le lien Drive pour les rendus) |

---

# Journal des versions

Les sections suivantes gardent l'historique du travail, étape par étape, avec les commandes et les résultats chiffrés.

## v0 – Démo hydrologie Rezé (44143)

Emprise : Rezé + tampon ≈ 500 m, 7 × 7 km, Lambert-93 (X 351600–358600, Y 6681300–6688300).
Dans Blender, l'origine est au centre de l'emprise et l'exagération verticale est de ×2 (relief seulement : hauteurs du bâti réelles).

## Données (toutes en open data, sans clé d'API)
| Couche | Source | Résolution / volume |
|---|---|---|
| MNT | IGN LiDAR HD MNT (WMS-R Géoplateforme, float32) | 2 m, 3500² px, −7 à 49 m NGF |
| Ortho | IGN BD ORTHO (WMS-R) | 1 m, 7000² px |
| Bâti | BD TOPO V3 `batiment` (WFS) | 57 134 bâtiments avec hauteur |
| Hydro | BD TOPO V3 `troncon_hydrographique`, `surface_hydrographique` | 286 tronçons, 226 surfaces |
| Limite communale | geo.api.gouv.fr | |
| Hauteurs Loire | Hub'Eau, station M800001010 (Nantes, pont Anne de Bretagne) | 30 derniers jours : 1,0 à 6,9 m |

## Modèles (paramètres illustratifs, NON calibrés)
1. **Crue Loire/Sèvre, remplissage connecté** (`hydro.py`) : niveau d'eau imposé de 4, 5, 6 et 7 m NGF, propagé depuis le lit mineur sur le MNT 2 m.
   Surfaces inondées : 2,65 / 2,89 / 3,75 / 6,37 km². Les digues et la dynamique ne sont pas prises en compte : on trace l'enveloppe topographique, pas une crue réelle.
2. **Ruissellement pluvial 2D** (`pluie.py`, solveur `hydro.rain_sim`) : schéma *local inertial* (Bates 2010), maille 5 m, Manning n = 0,035.
   Pluie de projet triangulaire de 50 mm en 1 h (pic à 20 min), 75 min simulées.
   Pertes : 20 mm/h sur les surfaces végétalisées (indice de verdure de l'ortho), 8 mm/h ailleurs (infiltration + réseau d'assainissement).
   Le bâti fait obstacle. Les exutoires sont la Loire, la Sèvre, les zones sous 2,5 m NGF qui leur sont connectées, et les bords du domaine.
   Résultat : 4,96 km² avec plus de 10 cm d'eau, dont 1,46 km² avec plus de 30 cm.

## Fichiers
- `scripts/download.py` : téléchargement · `scripts/hydro.py` : rastérisation, remplissage, solveur · `scripts/pluie.py` : lancement de la pluie
- `scripts/water_meshes.py` : passage des rasters d'eau en maillages · `scripts/cartes.py` : cartes 2D
- `reze_hydro.blend` (non publié, 264 Mo) : scène Blender (scène « Reze_Hydro », caméras Cam_Reze, Cam_Confluence, Cam_Ville ; animation de la pluie sur les images 1 à 144)
- `out/` : rendus et cartes (non publiés ici, voir le lien Drive en tête de page)

## Pour aller plus loin
- Remplacer le proxy de perméabilité par l'OCS 2022 de Nantes Métropole, et faire de même pour la rugosité.
- Lancer les crues avec HEC-RAS 2D ou TELEMAC : débits Hub'Eau à l'amont, marée SHOM à l'aval, digues extraites de la BD TOPO.
- Calibrer sur les PPRi Loire aval et Sèvre nantaise (Géorisques).
- Prendre les pluies de projet dans les séries de Nantes-Bouguenais (Météo-France).

## v1 – OCS 2022 et carte hydrographique
- **OCS 2022 de Nantes Métropole** (`scripts/ocs_params.py`) : pour chacun des 32 postes, part imperméabilisée, rugosité de Manning et infiltration. Valeurs tirées de la littérature, non calibrées.
  Le solveur accepte maintenant une rugosité qui varie dans l'espace.
  Résultat de la pluie de projet (`python scripts/pluie.py 5 --ocs`) : 4,75 km² avec plus de 10 cm d'eau, contre 4,96 km² avec l'estimation par l'ortho.
- **Zone étendue** de 16 × 14 km (`data/ext`, `scripts/download_ext.py`) : MNT LiDAR, BD TOPO, ortho 1 m, BD TOPAGE (Sandre) et noms OpenStreetMap.
- **Analyse hydrographique** (`scripts/hydrographie.py`) :
  - noms des cours d'eau croisés entre BD TOPO, TOPAGE et OSM (58 cours d'eau nommés, dont le ruisseau du Jaunais et la Jaunaie) ;
  - talwegs calculés par D8 sur le MNT conditionné ;
  - bassins des ruisseaux, et cours d'eau récepteur de chacun ;
  - grands bassins de référence issus des bassins versants topographiques du Sandre.
- **Carte** `out/carte_hydrographie_reze.png` (8000 × 9600 px) et `.pdf` (`scripts/carte_hydro.py`), cadrée sur Rezé, sans limites administratives.
- À vérifier sur le terrain ou avec le service assainissement :
  - le récepteur de la Boire de Malet ;
  - le petit bassin du ruisseau du Jaunais ;
  - le centre de Rezé, qui n'appartient à aucun bassin nommé : il est drainé directement vers la Loire, probablement par le réseau pluvial.

## v2 – Affiches « Les chemins de l'eau »
- `scripts/affiche_relief.py blordiere | reze | sud_loire` : affiches en relief.
  - **Fond** : photo aérienne IGN assombrie, combinée à l'ombrage du MNS LiDAR (bâti et arbres, avec ombres portées) et à celui du MNT (coteaux et vallons).
  - **Eau libre à sa vraie largeur** : segmentation CoSIA 2024-2026 de l'IGN, qui classe les pixels de la photo aérienne par intelligence artificielle (`scripts/download_cosia.py`).
  - **Écoulements LiDAR** en turquoise, de plus en plus épais et lumineux vers l'aval. Les cours d'eau identifiés dans la BD TOPO et OSM suivent la même ligne, juste plus lumineuse.
- `scripts/download_mns.py <zone>` : MNS LiDAR HD. `scripts/talwegs_fins.py reze` : écoulements au pas de 2 m sur Rezé.
- `scripts/vue_3d.py` : vue inclinée de Nantes Sud-Loire, rendue par Blender en arrière-plan (relief exagéré ×7).
- `scripts/affiche_hydro.py` : version précédente, à plat, avec un code couleur permanent / temporaire.

## v3 – Modèle d'inondation 2D de Nantes Sud-Loire (scénarios s1 à s7)
Méthode détaillée, paramètres, calage et limites : **[docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md)**.

- `scripts/inondation_prep.py` : grille du modèle (`data/crues/grille.npz`, 10 m, LiDAR HD + CoSIA).
- `scripts/inondation.py <scénario> --dx20` : modèle inertiel local 2D à 20 m. La Loire est imposée (marée mesurée + crue + surcote), la Sèvre est injectée en débit, la pluie tombe partout avec infiltration et réseau pluvial.
- `scripts/inondation_rendu.py <sc> carte` : carte des hauteurs maximales. `scripts/inondation_film.py <sc>` : film 1920×1080 sur toute la vue Sud-Loire.
- `scripts/download_estuaire.py` + `scripts/estuaire_1d.py calage|table|figure` : modèle 1D de l'estuaire, de Saint-Nazaire à Ancenis, calé sur la marée mesurée à Nantes et à Mauves. Il dit quelle part d'une mer à +1 m arrive à Nantes selon le débit de la Loire (`data/estuaire/transfert_mer.json`, `out/estuaire_mer_plus_1m.png`).

| Scénario | Description | Film |
|---|---|---|
| s1 | grande marée + tempête, 5 j | – |
| s2 | pluies de plusieurs jours + grande marée, 5 j | – |
| s3 | crue type 1910 + pluies + vives-eaux, 5 j | `out/film_scenario_maximal.mp4` |
| s4 | crue 1910 + mer +1 m (constante) + tempête, 5 j | `out/film_scenario_catastrophe.mp4` |
| s5 | 40 jours d'hiver extrême : 535 mm, Loire à 7,2 m au jour 31 | `out/film_40_jours_de_pluie.mp4` |
| s6 | 40 jours de mousson record (Cherrapunji / Mawsynram 2022) : 5 405 mm, jour record à 1 000 mm | `out/film_mousson_record.mp4` |
| s7 | s6 + mer +1 m (2100), transmise à Nantes par le modèle 1D | `out/film_2100_mer_plus_1m_mousson.mp4` |

## v4 – Application web (`app/index.html`)
- Carte WebGL2 des scénarios. Le temps se règle au curseur, et un clic donne la hauteur d'eau.
- Couches vectorielles :
  - axes de ruissellement LiDAR 2 m à partir de 0,1 ha drainé ;
  - variante « bâtiments = obstacles de 4 m » ;
  - cours d'eau BD TOPO permanents, intermittents et busés.
- Vue 3D en orbite, avec exagération du relief réglable.
- Données : `app/reseau.json`, `app/reseau_bati.json` (`scripts/app_reseau.py`), talwegs `data/app_fin/` (`scripts/talwegs_fins.py`, variables `SEUIL_HA` et `BATI`).
- Elle s'ouvre directement dans un navigateur (`app/index.html`, servie par un petit serveur local : `python -m http.server` dans `app/`).

## v6 – Affiche « La circulation de l'eau »
- `scripts/affiche_circulation.py [dpi]` : affiche 50 × 70 cm en une seule encre (bleu outremer sur papier crème), cadrée sur Nantes Sud-Loire (10,9 × 13,5 km, 1 : 24 800).
- Les chemins de ruissellement LiDAR 2 m (dès 1 000 m² drainés) sont tracés en capillaires très fins et pâles. Le trait s'épaissit et fonce avec la surface drainée, jusqu'aux cours d'eau BD TOPO, puis à la Sèvre et à la Loire en aplat.
- Sorties : `out/affiche_circulation_eau.png` (300 dpi), `.pdf`, `_apercu.jpg`. Avec l'argument `sombre` : même affiche en bleu glacier sur fond nuit (`out/affiche_circulation_eau_sombre.*`).
- Version « grand périmètre » : `SEUIL_HA=0.1 python scripts/talwegs_grand.py`, puis `python scripts/affiche_circulation.py 300 grand`.
  - Elle couvre toute la zone étudiée (26 × 21,2 km, de la Loire au lac de Grand-Lieu), en 70 × 50 cm à l'italienne, au 1 : 48 200.
  - Les chemins de la pluie y sont calculés au pas de 4 m. À 2 m, le calcul ne tient pas en mémoire sur cette étendue.
  - Sorties : `out/affiche_circulation_eau_grand.*`.
- Version en relief (vue inclinée) :
  ```bash
  TEXTURE=1 .venv/bin/python scripts/affiche_circulation.py 450 grand
  /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup -P scripts/vue_3d_circulation.py
  .venv/bin/python scripts/affiche_circulation_3d.py
  ```
  - La carte est drapée sur le relief LiDAR à 10 m, hauteurs ×9, plans d'eau aplanis. Elle est posée comme un bloc à tranche bleue, vue depuis le sud à 47° au-dessus de l'horizon.
  - Sorties : `out/affiche_circulation_eau_3d.*` (70 × 50 cm, 300 dpi).
- Version en relief plein cadre : ajouter `-- plein` à la commande Blender, puis `python scripts/affiche_circulation_3d.py plein`.
  - La carte remplit toute l'affiche. La vue est plus plongeante (58°). Le titre et le texte sont dans un panneau crème légèrement transparent.
  - Dans la texture 3D (`TEXTURE=1`), les noms des cours d'eau sont grossis de 55 %, et tous les ruisseaux nommés de plus de 2 km sont étiquetés.
  - Cadrage réglable par les variables `CAM_E` (angle), `CAM_R` (recul) et `CAM_T` (visée).
  - Sorties : `out/affiche_circulation_eau_3d_plein.*`.

## v7 – Affiche du quartier de la Blordière (2D et 3D, mode clair)
Même langage que « La circulation de l'eau » (papier crème, bleu outremer), à l'échelle du quartier : 2,4 × 3 km, 1 : 5 500, 50 × 70 cm.
- `scripts/download_blordiere.py` : relief LiDAR HD au pas de 1 m (`data/blordiere/mnt_1m.npy`) et rues BD TOPO.
- `scripts/talwegs_blordiere.py` : chemins de la pluie dès 100 m² drainés (D8 à 1 m, cours d'eau creusés de 2 m, bâtiments = obstacles de 4 m) → `data/blordiere/talwegs_1m_100m2.geojson`.
- `scripts/affiche_circulation_blordiere.py [dpi]` : affiche 2D → `out/affiche_blordiere_eau.png / .pdf / _apercu.jpg`.
  Avec `TEXTURE=1` et 600 dpi : carte seule (`out/_texture_blordiere.png`), relief et hauteurs de bâtiments (`data/blordiere/relief_3d.npy`), noms de lieux (`data/blordiere/etiquettes_3d.json`).
- `scripts/vue_3d_blordiere.py` (Blender sans interface, `-- apercu` pour un essai) : vue plongeante à 60°, relief ×3, bâtiments levés ×1,8 → `out/_3d_blordiere.png`.
- `scripts/affiche_blordiere_3d.py [apercu]` : noms de lieux posés à plat et encart titre en bas à gauche → `out/affiche_blordiere_eau_3d.png / .pdf / _apercu.jpg`.
