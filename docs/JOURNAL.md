# Journal des versions (v1 à v7)

Détail technique de chaque étape : scripts, commandes et résultats chiffrés. Les chemins `out/…` désignent les rendus, disponibles sur le Drive indiqué dans le [README](../README.md).

## v1 – OCS 2022 et carte hydrographique
- **OCS 2022 de Nantes Métropole** (`simulation/reze_v0/ocs_params.py`) : pour chacun des 32 postes, part imperméabilisée, rugosité de Manning et infiltration. Valeurs tirées de la littérature, non calibrées.
  Le solveur accepte maintenant une rugosité qui varie dans l'espace.
  Résultat de la pluie de projet (`python simulation/reze_v0/pluie.py 5 --ocs`) : 4,75 km² avec plus de 10 cm d'eau, contre 4,96 km² avec l'estimation par l'ortho.
- **Zone étendue** de 16 × 14 km (`data/ext`, `telechargement/download_ext.py`) : MNT LiDAR, BD TOPO, ortho 1 m, BD TOPAGE (Sandre) et noms OpenStreetMap.
- **Analyse hydrographique** (`simulation/nantes/hydrographie.py`) :
  - noms des cours d'eau croisés entre BD TOPO, TOPAGE et OSM (58 cours d'eau nommés, dont le ruisseau du Jaunais et la Jaunaie) ;
  - talwegs calculés par D8 sur le MNT conditionné ;
  - bassins des ruisseaux, et cours d'eau récepteur de chacun ;
  - grands bassins de référence issus des bassins versants topographiques du Sandre.
- **Carte** `out/carte_hydrographie_reze.png` (8000 × 9600 px) et `.pdf` (`cartes/nantes/carte_hydro.py`), cadrée sur Rezé, sans limites administratives.
- À vérifier sur le terrain ou avec le service assainissement :
  - le récepteur de la Boire de Malet ;
  - le petit bassin du ruisseau du Jaunais ;
  - le centre de Rezé, qui n'appartient à aucun bassin nommé : il est drainé directement vers la Loire, probablement par le réseau pluvial.

## v2 – Affiches « Les chemins de l'eau »
- `cartes/nantes/affiche_relief.py blordiere | reze | sud_loire` : affiches en relief.
  - **Fond** : photo aérienne IGN assombrie, combinée à l'ombrage du MNS LiDAR (bâti et arbres, avec ombres portées) et à celui du MNT (coteaux et vallons).
  - **Eau libre à sa vraie largeur** : segmentation CoSIA 2024-2026 de l'IGN, qui classe les pixels de la photo aérienne par intelligence artificielle (`telechargement/download_cosia.py`).
  - **Écoulements LiDAR** en turquoise, de plus en plus épais et lumineux vers l'aval. Les cours d'eau identifiés dans la BD TOPO et OSM suivent la même ligne, juste plus lumineuse.
- `telechargement/download_mns.py <zone>` : MNS LiDAR HD. `simulation/nantes/talwegs_fins.py reze` : écoulements au pas de 2 m sur Rezé.
- `cartes/nantes/vue_3d.py` : vue inclinée de Nantes Sud-Loire, rendue par Blender en arrière-plan (relief exagéré ×7).
- `cartes/nantes/affiche_hydro.py` : version précédente, à plat, avec un code couleur permanent / temporaire.

## v3 – Modèle d'inondation 2D de Nantes Sud-Loire (scénarios s1 à s7)
Méthode détaillée, paramètres, calage et limites : **[docs/MODELE_INONDATION.md](MODELE_INONDATION.md)**.

- `simulation/nantes/inondation_prep.py` : grille du modèle (`data/crues/grille.npz`, 10 m, LiDAR HD + CoSIA).
- `simulation/nantes/inondation.py <scénario> --dx20` : modèle inertiel local 2D à 20 m. La Loire est imposée (marée mesurée + crue + surcote), la Sèvre est injectée en débit, la pluie tombe partout avec infiltration et réseau pluvial.
- `cartes/nantes/inondation_rendu.py <sc> carte` : carte des hauteurs maximales. `cartes/nantes/inondation_film.py <sc>` : film 1920×1080 sur toute la vue Sud-Loire.
- `simulation/nantes/download_estuaire.py` + `simulation/nantes/estuaire_1d.py calage|table|figure` : modèle 1D de l'estuaire, de Saint-Nazaire à Ancenis, calé sur la marée mesurée à Nantes et à Mauves. Il dit quelle part d'une mer à +1 m arrive à Nantes selon le débit de la Loire (`data/estuaire/transfert_mer.json`, `out/estuaire_mer_plus_1m.png`).

| Scénario | Description | Film |
|---|---|---|
| s1 | grande marée + tempête, 5 j | – |
| s2 | pluies de plusieurs jours + grande marée, 5 j | – |
| s3 | crue type 1910 + pluies + vives-eaux, 5 j | `out/film_scenario_maximal.mp4` |
| s4 | crue 1910 + mer +1 m (constante) + tempête, 5 j | `out/film_scenario_catastrophe.mp4` |
| s5 | 40 jours d'hiver extrême : 535 mm, Loire à 7,2 m au jour 31 | `out/film_40_jours_de_pluie.mp4` |
| s6 | 40 jours de mousson record (Cherrapunji / Mawsynram 2022) : 5 405 mm, jour record à 1 000 mm | `out/film_mousson_record.mp4` |
| s7 | s6 + mer +1 m (2100), transmise à Nantes par le modèle 1D | `out/film_2100_mer_plus_1m_mousson.mp4` |

## v4 – Application web (`app/site/index.html`)
- Carte WebGL2 des scénarios. Le temps se règle au curseur, et un clic donne la hauteur d'eau.
- Couches vectorielles :
  - axes de ruissellement LiDAR 2 m à partir de 0,1 ha drainé ;
  - variante « bâtiments = obstacles de 4 m » ;
  - cours d'eau BD TOPO permanents, intermittents et busés.
- Vue 3D en orbite, avec exagération du relief réglable.
- Données : `app/site/reseau.json`, `app/site/reseau_bati.json` (`app/scripts/app_reseau.py`), talwegs `data/app_fin/` (`simulation/nantes/talwegs_fins.py`, variables `SEUIL_HA` et `BATI`).
- Elle s'ouvre directement dans un navigateur (`app/site/index.html`, servie par un petit serveur local : `python -m http.server` dans `app/site/`).

## v6 – Affiche « La circulation de l'eau »
- `cartes/nantes/affiche_circulation.py [dpi]` : affiche 50 × 70 cm en une seule encre (bleu outremer sur papier crème), cadrée sur Nantes Sud-Loire (10,9 × 13,5 km, 1 : 24 800).
- Les chemins de ruissellement LiDAR 2 m (dès 1 000 m² drainés) sont tracés en capillaires très fins et pâles. Le trait s'épaissit et fonce avec la surface drainée, jusqu'aux cours d'eau BD TOPO, puis à la Sèvre et à la Loire en aplat.
- Sorties : `out/affiche_circulation_eau.png` (300 dpi), `.pdf`, `_apercu.jpg`. Avec l'argument `sombre` : même affiche en bleu glacier sur fond nuit (`out/affiche_circulation_eau_sombre.*`).
- Version « grand périmètre » : `SEUIL_HA=0.1 python simulation/nantes/talwegs_grand.py`, puis `python cartes/nantes/affiche_circulation.py 300 grand`.
  - Elle couvre toute la zone étudiée (26 × 21,2 km, de la Loire au lac de Grand-Lieu), en 70 × 50 cm à l'italienne, au 1 : 48 200.
  - Les chemins de la pluie y sont calculés au pas de 4 m. À 2 m, le calcul ne tient pas en mémoire sur cette étendue.
  - Sorties : `out/affiche_circulation_eau_grand.*`.
- Version en relief (vue inclinée) :
  ```bash
  TEXTURE=1 .venv/bin/python cartes/nantes/affiche_circulation.py 450 grand
  /Volumes/Blender/Blender.app/Contents/MacOS/Blender -b --factory-startup -P cartes/nantes/vue_3d_circulation.py
  .venv/bin/python cartes/nantes/affiche_circulation_3d.py
  ```
  - La carte est drapée sur le relief LiDAR à 10 m, hauteurs ×9, plans d'eau aplanis. Elle est posée comme un bloc à tranche bleue, vue depuis le sud à 47° au-dessus de l'horizon.
  - Sorties : `out/affiche_circulation_eau_3d.*` (70 × 50 cm, 300 dpi).
- Version en relief plein cadre : ajouter `-- plein` à la commande Blender, puis `python cartes/nantes/affiche_circulation_3d.py plein`.
  - La carte remplit toute l'affiche. La vue est plus plongeante (58°). Le titre et le texte sont dans un panneau crème légèrement transparent.
  - Dans la texture 3D (`TEXTURE=1`), les noms des cours d'eau sont grossis de 55 %, et tous les ruisseaux nommés de plus de 2 km sont étiquetés.
  - Cadrage réglable par les variables `CAM_E` (angle), `CAM_R` (recul) et `CAM_T` (visée).
  - Sorties : `out/affiche_circulation_eau_3d_plein.*`.

## v7 – Affiche du quartier de la Blordière (2D et 3D, mode clair)
Même langage que « La circulation de l'eau » (papier crème, bleu outremer), à l'échelle du quartier : 2,4 × 3 km, 1 : 5 500, 50 × 70 cm.
- `telechargement/download_blordiere.py` : relief LiDAR HD au pas de 1 m (`data/blordiere/mnt_1m.npy`) et rues BD TOPO.
- `simulation/nantes/talwegs_blordiere.py` : chemins de la pluie dès 100 m² drainés (D8 à 1 m, cours d'eau creusés de 2 m, bâtiments = obstacles de 4 m) → `data/blordiere/talwegs_1m_100m2.geojson`.
- `cartes/nantes/affiche_circulation_blordiere.py [dpi]` : affiche 2D → `out/affiche_blordiere_eau.png / .pdf / _apercu.jpg`.
  Avec `TEXTURE=1` et 600 dpi : carte seule (`out/_texture_blordiere.png`), relief et hauteurs de bâtiments (`data/blordiere/relief_3d.npy`), noms de lieux (`data/blordiere/etiquettes_3d.json`).
- `cartes/nantes/vue_3d_blordiere.py` (Blender sans interface, `-- apercu` pour un essai) : vue plongeante à 60°, relief ×3, bâtiments levés ×1,8 → `out/_3d_blordiere.png`.
- `cartes/nantes/affiche_blordiere_3d.py [apercu]` : noms de lieux posés à plat et encart titre en bas à gauche → `out/affiche_blordiere_eau_3d.png / .pdf / _apercu.jpg`.

## v8 – Occupation du sol, ruissellement pondéré, bâtiments 3D et niveau de la mer (application)
- `telechargement/download_cosia_classes.py` : occupation du sol CoSIA de l'IGN au pas de 2 m sur 16 × 14 km, regroupée en sept classes (sol nu, imperméable hors bâti, bâti, eau, arbres, herbe, cultures) → `data/cosia/ext_classes_2m.npy`. Les classes sont reconnues par la couleur de la légende dans les tuiles WMS.
- `simulation/nantes/talwegs_fins.py` : en plus de la surface drainée (`km2`), chaque chemin porte la surface pondérée par le coefficient de ruissellement (`eff`) : arbres 0,10, herbe 0,15, cultures 0,25, sol nu 0,30, routes et parkings 0,90, toits 0,95. Ce sont des valeurs usuelles de la littérature, non calées.
  Sur la zone, la surface pondérée vaut en médiane 30 % de la surface drainée, de 12 % (bassins boisés ou en herbe) à 72 % (bassins très construits).
- `app/scripts/app_reseau.py` : exporte ces valeurs (`e` dans `app/site/reseau.json`) et la couche `app/site/sol.png` (7 classes, pas de 4 m).
- `app/scripts/app_batiments.py` : emprises et hauteurs des 90 679 bâtiments BD TOPO de la vue, en binaire compact (`app/site/bati.bin`, 2,4 Mo).
- Application (`app/site/index.html`) :
  - couche « occupation du sol » avec réglage d'opacité ;
  - épaisseur des chemins au choix : surface drainée ou ruissellement réel ; les chemins sont masqués à l'ouverture ;
  - bâtiments en volume dans la vue 3D (murs et toits construits dans le navigateur à partir des emprises) ;
  - curseur « hausse du niveau de la mer » (0 à +1,5 m) : la part qui arrive à Nantes vient de la table du modèle 1D de l'estuaire, calculée pour +1 m et appliquée au prorata ;
  - part de sol imperméable dans l'infobulle ;
  - zoom jusqu'à 8 pixels par mètre, zoom animé, menu « Aller à », clavier (flèches, +, −, 0), échelle graphique, adresse partageable (`#@x,y,zoom`).
- Dans la simulation de l'application, l'occupation du sol fixe la part imperméable (bâti, routes, parkings) et le frein du bâti. Les types de végétation n'y sont pas distingués : toute surface perméable infiltre de la même façon.
- `firebase.json` : hébergement Firebase du dossier `app/site/` (`firebase deploy --only hosting`), en ligne sur https://rezeau.web.app.

## v9 : interface claire et occupation du sol reclassée

- Deux thèmes au choix, Sombre (par défaut, photo aérienne d'origine non modifiée, eau turquoise) et Clair (fond éclairci, panneaux blancs, eau en bleus) ; bâti touché en orange.
- Panneau de simulation refait en trois étapes : choisir une situation, lancer les 5 jours, changer les causes. Chaque curseur affiche une lecture en clair (« forte crue », « ≈ 2 mois de pluie »). Le réglage de vitesse est retiré : les anciens réglages en heures par seconde dépassaient ce que la carte graphique pouvait calculer (environ 670 pas par seconde mesurés sur un portable) et n'avaient aucun effet. La simulation avance maintenant aussi vite que possible en gardant la carte fluide (40 ms de calcul par image). Les résultats sont en gros chiffres, avec une équivalence en terrains de foot (0,714 ha l'un).
- Occupation du sol : la tuile CoSIA est rééchantillonnée par le serveur, donc les pixels de bord mélangent deux teintes. Le classement par couleur avec seuil laissait 19 % des pixels (et 23 % des bâtiments) sans classe. Classement refait à la teinte de légende la plus proche : 2,7 % de « sol nu ou autre ». La couche de l'application et les poids de ruissellement des talwegs (`eff`) sont recalculés avec ce classement.
- Les bâtiments sont dessinés en noir d'après les emprises de la BD TOPO, nettes à tous les zooms.

## v10 : quatre situations graduées et réglage personnalisé étendu

- Les situations forment une échelle de quatre niveaux : hiver classique, hiver très pluvieux, crue de 1910, mousson record (2 500 mm en 5 jours, jour record de Mawsynram à 1 000 mm, grandes marées et tempête ; les autres jours, la Loire à 5 m et la Sèvre à 2 500 m³/s sont des hypothèses).
- Réglage personnalisé étendu : mer jusqu'à +2 m (extrapolation au-delà de +1 m), Loire jusqu'à 10 m, Sèvre jusqu'à 3 000 m³/s, pluie jusqu'à 2 500 mm. Les curseurs de la Sèvre et de la pluie ont une échelle quadratique pour rester fins sur les valeurs courantes.
- Interface claire par défaut, panneau « Affichage de la carte » replié par défaut ; la carte garde toujours son fond d'origine.

## v11 : film de la simulation

- Pendant le calcul, l'application garde une image de la carte toutes les demi-heures simulées (240 images pour 5 jours), avec un cartouche (situation, jour et heure, surface sous l'eau, bâti touché).
- À la fin, deux boutons : « Revoir le film » (15 s en accéléré, sans recalcul) et « Télécharger la vidéo » (encodage dans le navigateur avec MediaRecorder, en MP4 si le navigateur le permet, sinon WebM).
- Le film reprend la vue affichée pendant le calcul : 2D ou 3D, zoom et déplacements compris.

## v12 : ruissellement avec sols et bâtiments par défaut, drainage OpenStreetMap

- Axes de ruissellement : par défaut, l'eau contourne les bâtiments (BD TOPO relevée de 4 m) et l'épaisseur du trait suit le ruissellement pondéré par l'occupation du sol. Les deux réglages restent désactivables.
- Nouvelle couche « fossés, drains, buses et canalisations » tirée d'OpenStreetMap (`app/scripts/download_osm_drainage.py`, `app/site/osm.json`) : 21 km de fossés, 1 km de drains, 4 km de buses, 13 km de canalisations, 11 bassins, stations d'épuration et postes de pompage. Relevé incomplet par nature.
- Le plan du réseau d'assainissement de Nantes Métropole n'est pas en open data (aucun jeu de données sur data.nantesmetropole.fr au 7 décembre 2026). La simulation garde un réseau pluvial forfaitaire.

## v13 : frise lisible et orage d'une heure

- La frise du bas est séparée en deux bandes : la pluie en millimètres par heure (barres bleues, avec son échelle et le cumul), puis les niveaux de la Loire (trait plein) et de la Sèvre (tirets).
- Nouveau curseur « Un orage d'1 heure » : de 0 à 150 mm en une heure, placé le jour 3 à 17 h, ajouté à la pluie des 5 jours.

## v14 — Nantes Métropole entière et historique depuis 1975

- **Emprise** : les 24 communes (43,2 × 28,8 km), grille de simulation de 30 m (1 440 × 960 cases). Nouveaux scripts `download_metropole.py`, `nm_talwegs.py`, `nm_app.py` (le script qui avait produit la grille de la première version n'avait pas été conservé : celui-ci le remplace et documente les formats).
- **Loire** : les surfaces d'eau BD TOPO ne portent pas le nom du cours d'eau ; on retient celles que traversent les tronçons nommés « Loire ». Niveau imposé sur tout le cours.
- **Erdre** : nouveau masque (bit 8). Niveau tenu à 4,54 m NGF (médiane du LiDAR sur le plan d'eau), ou celui de la Loire s'il est plus haut. Le débit amont n'est pas simulé.
- **Sèvre et Maine** : le débit entre là où elles coupent le bord du domaine ; la crue arrive à Vertou avec plusieurs heures de retard par rapport à la première version.
- **Fosses** : le relief est relevé à −3 m au minimum. Des artefacts LiDAR sous l'eau (jusqu'à −76 m) reliés à la Loire imposaient un pas de temps minuscule.
- **Damier numérique** : avec un pas de temps trop grand dans le chenal profond, le calcul divergeait puis des valeurs non définies envahissaient toute la grille (damier). Corrections : lissage du débit précédent avec ses voisins (de Almeida et al., 2012, θ = 0,8) et coefficient du pas de temps ramené de 0,7 à 0,65. La crue de 1910 est stable jusqu'au pic (≈ 225 km² inondés, 264 ha bâtis), la mousson record est stable sur les 24 premières heures testées ; les 5 jours complets n'ont pas été rejoués.
- **Eau permanente** : 0,1 m au départ au lieu de 0,4 m (le LiDAR donne déjà la surface des lacs ; 0,4 m faisait déborder Grand-Lieu sur ses marais dès la première heure).
- **Couches** : fond de carte en 6 dalles à 4 m par pixel (2 m auparavant), occupation du sol à 6 m, axes de ruissellement calculés à 4 m avec un seuil de 1 ha (2 m et 0,1 ha auparavant), 276 000 bâtiments (emprises de plus de 30 m², pas de 1 m), drainage OpenStreetMap recoupé au cadre (232 km de fossés, 428 km de drains).
- **Étiquettes** : celles qui se chevauchent sont masquées (Nantes, puis communes, eaux, lieux).
- **Historique** : 9 séries quotidiennes depuis 1975 (`download_historique.py`). Dans l'application, une date ou un épisode marquant règle la pluie des 5 jours, le débit de la Sèvre (Clisson + Maine) et la crue de la Loire pour que le plus haut niveau à Nantes soit celui mesuré (depuis 1999) ou estimé d'après Montjean (avant). Relief et bâti restent ceux d'aujourd'hui.
- **Firestore** : règles et script d'envoi prêts (`firestore.rules`, `firestore_historique.py`), rien n'est encore créé dans le projet Firebase. L'application lit `historique.json`.

## v15 — Lecture de l'historique et calcul rapide

- **Onglet « Dates réelles »** : 13 événements marquants en cartes (repérés dans les séries par `app_historique.py`, sans doublon à moins de 15 jours ; seule la tempête Xynthia est nommée à la main), graphique de l'année jour par jour avec lecture au survol, tableau des mesures retenues avec la mention « estimé » quand c'est le cas.
- **Calcul rapide par défaut** : cases regroupées 2 × 2 dans le navigateur (60 m), pas de temps plafonné à 8 s. Mesuré : 58 h simulées en 20 s, contre environ 8 fois plus en 30 m. Au fil de l'eau, la case garde la moyenne entre l'altitude moyenne et la plus basse, sinon les petits cours d'eau se bouchent. Case « Calcul fin » pour revenir à 30 m (choix mémorisé, la page se recharge).
- **Limite constatée** : en calcul rapide, la crue de la Sèvre n'atteint Vertou que vers la 65e heure (le débit entre au bord de la carte et doit d'abord remplir la vallée). Sur février 2026, Vertou monte à 4,87 m à 88 h pour 5,34 m mesurés.


## v16 — Dates réelles : les courbes suivent les mesures, l'Erdre apparaît

- **Lit des rivières continu** : toutes les cases touchées par une surface d'eau courante BD TOPO prennent l'altitude la plus basse (celle de l'eau), dans la grille de 30 m comme dans le regroupement à 60 m. Avant, la Sèvre était coupée par ses berges et sa crue mettait plus de deux jours à atteindre Vertou.
- **Dates réelles** : la crue de la Loire et le débit de la Sèvre suivent maintenant les valeurs mesurées jour par jour (une valeur à midi, interpolée), au lieu d'une bosse théorique centrée sur le jour 3. Les plus hauts niveaux mesurés du jour (Loire à Nantes, Sèvre à Vertou) sont dessinés en losanges sur le graphique.
- **Graphique** : troisième courbe, l'Erdre à Nantes (pointillés) ; mention « calculée » retirée de la légende.


## v17 — Fond en couleurs naturelles, recherche d'adresse, épisodes entiers

- **Fond de carte** : orthophoto IGN en couleurs naturelles (6 dalles, 4 m/px) au lieu de la version assombrie ; au zoom, une image détaillée de la zone visible est demandée au WMS de la Géoplateforme (`data.geopf.fr/wms-r`, 2 048 px au plus).
- **Recherche d'adresse** : géocodage IGN (`data.geopf.fr/geocodage/search`), liste de propositions, déplacement de la carte et repère.
- **Eau permanente** (Loire, Erdre, plans d'eau) du même bleu que les cours d'eau.
- **Dates réelles sur toute la durée de l'épisode** : la période part des 5 jours autour de la date et s'allonge tant que la Loire reste au-dessus de 70 % de sa pointe (si elle dépasse 2 000 m³/s), la Sèvre au-dessus de 30 % de la sienne (si elle dépasse 80 m³/s) ou qu'il tombe plus de 15 mm dans la journée ; 12 jours au plus (`fenetre()`). Février 2026 : du 14 au 25. La frise affiche les dates ; le film garde 240 images quelle que soit la durée ; au-delà de la table de marée, le dernier jour lunaire se répète.
- **Calcul rapide / précis** : deux boutons visibles à la place de la case à cocher, avec une phrase sur ce que chaque calcul simplifie.
- **3D** : les cours d'eau et le drainage OSM sont maintenant dessinés (projetés sur le relief, non masqués par les bâtiments) ; les 6 dalles du fond sont utilisées.
- **Correctifs du même jour** : la photo d'hiver de l'IGN est sombre par nature (luminosité moyenne 33 %), elle est éclaircie dans le shader (`clair()`, gamma 0,72) en 2D et en 3D ; les fichiers de données portent un numéro de version (`VER`) parce que le navigateur les garde une heure et affichait encore l'ancien fond ; l'occupation des sols s'affiche aussi en 3D.


## v18 — L'Erdre calculée par un bilan

- **Avant** : niveau fixe à 4,48 m, ou celui de la Loire dès qu'elle passait au-dessus (l'Erdre oscillait donc avec les grandes marées, ce qui est faux : l'écluse Saint-Félix l'en protège).
- **Maintenant** (`erdre(t)`) : bilan d'un plan d'eau. Entrée = débit à Nort-sur-Erdre × 2,1 (date réelle) ou 12 % du débit de la Sèvre × 2,1 (scénarios ; 12 % est le rapport médian mesuré quand la Sèvre dépasse 100 m³/s). Sortie par l'écluse seulement si la Loire est plus basse : au plus 150 × √(différence de niveau) m³/s, juste assez pour revenir à 4,48 m. Surface : 1,5 × celle de la carte (5,0 km²), élargie quand l'eau monte. Loire au-dessus de 6 m : elle passe par-dessus.
- **Résultat** : sur les 13 événements réels, l'Erdre ne monte que de 0 à 9 cm (4,57 m en janvier 1995 et décembre 1982) ; elle suit la Loire dans la crue de 1910 et la mousson.
- **Non calé** : Hub'Eau n'a aucune station de hauteur sur l'Erdre à Nantes. Capacité de l'écluse, facteur 2,1 et seuil de 6 m sont des hypothèses.
- **Occupation du sol** cochée par défaut, opacité 20 %.


## v19 — Un modèle de la Loire à Nantes

- **`simulation/nantes/loire_modele.py` → `app/site/loire.json`** : niveau(t) = Zm(Q) + K(Q) × marée(t). Marée astronomique à Nantes reconstituée pour toute date par 9 ondes (M2 1,98 m, S2 0,64, N2 0,39, M4 0,39, MN4 0,19, MS4 0,18, K2 déduite de S2, K1, O1), ajustées sur 4 397 mesures à 10 min du 6 novembre au 7 décembre 2026 (Loire à 515 m³/s en médiane, écart type des écarts 0,32 m).
- **Calage** de Zm (niveau moyen) et K (part de marée conservée) sur 7 342 plus hautes eaux journalières mesurées à Nantes depuis 1999 : écart type 0,25 m, 90 % des jours à moins de 0,41 m, sans biais par classe de débit ; l'ancienne formule (débit seul) donnait 0,56 m. Le décalage Montjean → Nantes (0, ½ ou 1 jour) ne change rien. K passe de 0,93 en Loire basse à 0,70 au-dessus de 3 000 m³/s.
- **Limite** : pas de surcote de tempête. Plus gros écarts : 26 février 2010 (−1,07 m, veille de Xynthia), 14 novembre 2002 (−1,06 m). Les événements marquants étant justement des jours de surcote, le modèle seul les sous-estime (février 2026 : 4,85 m pour 4,97 m mesurés).
- **Dans l'application** : pour une date réelle, la Loire suit le modèle heure par heure (vraie marée du jour) ; les jours mesurés, l'écart mesure − modèle est ajouté (`P.resJ`), donc les losanges mesurés sont retrouvés à quelques centimètres ; avant 1999, modèle seul. Le curseur « La Loire » des scénarios affiche le débit équivalent (jusqu'à 7 000 m³/s, limite du calage).
- **Axes de ruissellement** dessinés en bleu (du bleu clair pour les petits au bleu soutenu pour les gros), trait plein, pour les distinguer des cours d'eau en tirets.

## v20 — Téléphone : la carte d'abord

- **Axes de ruissellement** cochés par défaut.
- **Téléphone** (moins de 760 px) : la carte remplit l'écran, centrée sur Nantes. Le panneau est replié en une barre (Lancer, remise à zéro, Réglages) ; la frise pluie/niveaux n'apparaît qu'une fois la simulation lancée ; la recherche d'adresse est en haut.

## v21 — Affiches claires de Nantes Métropole

- **`cartes/nantes/affiche_nm.py`** : affiches « Les chemins de l'eau » en style clair, zones `nm` (métropole, 75 × 50 cm), `loire`, `sevre` (70 × 50 cm) et `erdre` (50 × 70 cm), à 300 dpi. Fond : relief LiDAR ombré sur papier, bâti gris ; eau en bleu (trait plein = permanent, tirets = temporaire, trait fin = axe de ruissellement).
- **Variantes de fond** (`FOND=ortho` ou `FOND=mixte`) : orthophoto IGN à 2 m téléchargée par le WMS de la Géoplateforme, seule (traits clairs cernés de sombre, cartouche sombre) ou projetée sur le relief papier.
- **Vue en relief** : `TEXTURE=1` produit la carte nue et un relief nettoyé (`out/_mnt_nm_<zone>.npy` : pics parasites du LiDAR de plus de 12 m retirés, ponts et piles effacés sur l'eau), puis `vue_3d.py -- nm_<zone>` (option `clair` : fond papier vu par la caméra, lumière ambiante faible) et `affiche_nm.py <zone> 3d` pour l'habillage. Relief exagéré 14 fois pour la métropole, 8 fois pour les zooms.
- **Trait uni** (`TRAIT=uni`) : rivières, cours temporaires, axes de ruissellement et surfaces en eau du même bleu soutenu, trait plein, épaisseur selon l'eau rassemblée ; ombrage du relief renforcé. Testé sur la Sèvre avec les trois fonds.

## v22 — Le README passe à l'échelle de la métropole

- **Style retenu pour la série métropole** : photo aérienne projetée sur le papier et trait uni (`FOND=mixte TRAIT=uni`), à plat pour les quatre zones, en relief pour la Loire, la Sèvre et l'Erdre (la vue en relief de la métropole entière reste en version papier).
- **README** : nouveau titre, tableau des deux périmètres (métropole 43,2 × 28,8 km, Sud-Loire), exemples d'affiches métropole, section « L'application », formules du modèle de la Loire, du bilan de l'Erdre et de la durée d'un épisode réel, calcul rapide et précis, limites et sources complétées, commandes pour refaire les calculs sur la métropole.
- **Application** : la bande de graphiques (pluie, niveaux) n'est plus affichée en permanence sur grand écran. Elle apparaît avec l'onglet « Dates réelles » ou dès qu'une simulation est lancée, et disparaît à la remise à zéro. La carte occupe alors toute la hauteur.

## v23 — Essais « relief plein cadre » sur toute la métropole

- **`cartes/nantes/affiche_nm.py`** : `MILIEUX=1` teinte le fond selon CoSIA (forêts en semis de points, prairies, cultures et sols perméables en clair) et les zones humides (tirets) ; mode `plein` pour habiller la vue en relief plein cadre. Les noms ne sont plus drapés (ils se déforment sur les pentes) : la texture en note la liste (`out/_noms_*.json`), Blender calcule leur place à l'image, l'habillage les écrit à plat. Seuil des cours d'eau nommés abaissé à 1,2 km sur la métropole.
- **`cartes/nantes/vue_3d.py`** : argument `plein` (caméra à 66°, focale 70 mm, réglable par `CAM_E`, `CAM_R`, `CAM_T`).
- **`telechargement/download_zones_humides.py`** : zones humides d'OpenStreetMap (221 polygones, 41 km²), complétées par les marais de la BD TOPO. Ce n'est pas l'inventaire réglementaire.
- Deux essais : `out/nm_nm_milieux_uni_plein` (relief, eaux et milieux) et `out/nm_nm_ortho_uni_plein` (photo aérienne).

## v24 · version « milieux » affinée

- Naturel contre artificiel : sols revêtus (routes, parkings) en gris neutre, bâtiments en gris foncé ; forêts plus soutenues, prairies et cultures claires. L'écart se lit par la clarté, pas seulement par la teinte.
- Zones humides complétées par l'occupation du sol 2022 de Nantes Métropole (marais, marécages, tourbières, roselières) : 49 km² avec OpenStreetMap, contre 41.
- Noms des cours d'eau : plus gros et plus gras, cinq places candidates le long de chaque cours d'eau, emprise réelle du texte (tournée) pour éviter les chevauchements ; « Lac de Grand-Lieu » glissé à côté du cartouche.


## v25 · ruissellement mis en avant

- Option `RUISS=1` de `affiche_nm.py` : axes de ruissellement retenus dès 0,1 km² drainé (au lieu de 0,3), traits 1,7 fois plus épais, liseré clair pour les détacher du gris de la ville.

## v26 · application : masque fin de l'eau permanente

- Le fleuve, les rivières et les plans d'eau étaient dessinés sur la grille de calcul (cases de 30 ou 60 m) : berges en escalier qui recouvraient quais et bâtiments. Nouveau fichier `eau.png` (10 m, surfaces BD TOPO), utilisé pour l'affichage en 2D et en 3D ; le calcul ne change pas.
- Vue 3D : façades des bâtiments mouchetées (normale des murs qui changeait de signe d'un pixel à l'autre), corrigé.
- Calque « fleuve, rivières et plans d'eau » : case pour l'afficher ou le masquer et curseur d'opacité (10 à 100 %), en 2D et en 3D.

## v27 · application : éléments cliquables

- Clic sur la carte (2D) : fiche du lieu avec l'adresse la plus proche (Base adresse nationale), des liens Google Maps, Street View et Géoportail, le relief, le sol, l'eau.
- Sélection de la zone d'occupation du sol d'un seul tenant (remplissage de proche en proche, surface affichée) ; sur un bâtiment, son contour et ses attributs BD TOPO (usage, hauteur, étages, logements, année) et l'équipement s'il y en a un, demandés à l'IGN au moment du clic.
- Cours d'eau sélectionnables : nouveau fichier `cours.json` (nm_app.py cours) qui regroupe les tronçons par nom, ou par petit réseau ou bief pour ceux qui n'en ont pas (8 895 groupes sans nom). Un nom peut être proposé ; il est pour l'instant gardé sur l'appareil.
- Noms de cours d'eau partagés : les propositions partent dans Firestore (collection `propositions`, écriture seule, 2 à 60 caractères), ne sont affichées à tous qu'après validation (`app/scripts/noms_valider.py`, collection `noms`).
- Vue 3D : les axes de ruissellement sont dessinés sur le relief (mêmes seuils qu'en 2D, autour du point regardé). Les axes « l'eau contourne les bâtiments » sont chargés dès le démarrage : ils n'apparaissaient qu'après avoir touché à un réglage.

## v28 · en direct : mesures et prévisions

- Bloc « En direct » en tête du panneau : altitude de la Loire à Nantes et débit à Montjean, mesures des deux derniers jours (Hub'Eau, lues par le navigateur) et prévision Vigicrues avec sa fourchette à 80 %.
- Vigicrues ne se lit pas depuis une autre page web : `app/scripts/previsions_vigicrues.py` est lancé chaque heure par `.github/workflows/previsions.yml` et publie `previsions.json` dans la branche `previsions` (un seul commit, réécrit à chaque passage).
- Bouton « Simuler les 3 jours qui viennent » : débit prévu à Montjean dans le modèle de la Loire, recalé chaque jour sur le plus haut niveau prévu par Vigicrues à Nantes ; Sèvre au dernier débit mesuré, sans pluie.
