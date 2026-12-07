# L'eau à Nantes Sud-Loire : chemins de la pluie, crues et affiches

**▶ Application en ligne : https://rezeau.web.app** (la crue se calcule dans votre navigateur, sans installation)

[![L'application en vue 3D : un scénario extrême, avec 59,5 km² sous l'eau au premier jour](docs/img/app_mousson_3d.jpg)](https://rezeau.web.app)

*L'application en vue 3D, sur un réglage volontairement extrême : mousson record, Loire poussée à 10 m et forte tempête.*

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
- **Ruissellement réel** : la surface peut être pondérée par l'occupation du sol (CoSIA de l'IGN) : un toit compte pour 95 %, une route pour 90 %, une pelouse pour 15 %, un bois pour 10 %. Le trait dit alors combien d'eau passe vraiment, et les bassins très construits ressortent.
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
- **Application web** : carte WebGL2 où la crue se calcule dans le navigateur, avec hauteur d'eau au clic, vue 3D, couche d'occupation du sol (bâti, routes, sols perméables) et chemins de la pluie pondérés par ce que chaque sol laisse ruisseler.

La méthode complète du modèle d'inondation (équations, paramètres, calage, table de transfert de la mer, limites) est dans **[docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md)**.

## Zoom sur la modélisation 3D avec Blender

Blender sert ici de moteur de rendu piloté entièrement en Python : aucune scène n'est modelée à la main. Chaque vue en relief se relance par une seule commande, sans interface (`Blender -b --factory-startup -P script.py`), ce qui la rend reproductible et laisse intacte toute session Blender ouverte.

![La Blordière en relief](docs/img/blordiere_3d.jpg)

### Trois temps

1. **La texture.** La carte 2D est exportée seule (sans cadre ni légende) par `matplotlib`, à 450 ou 600 dpi, avec `TEXTURE=1`. L'ombrage peint de la version à plat est retiré : en 3D, c'est le vrai relief qui fait les ombres.
2. **Le maillage et le rendu.** Le script Blender construit le terrain, y drape la texture, pose lumière et caméra, puis rend l'image à 300 dpi.
3. **L'habillage.** Un dernier script `matplotlib` ajoute le titre, l'encart et les noms de lieux par-dessus le rendu.

### Le terrain

- **Une grille régulière issue du LiDAR.** Sommets, faces et coordonnées de texture sont calculés avec `numpy`, puis versés d'un bloc dans Blender (`foreach_set`). C'est ce qui permet de monter à 7,1 millions de sommets pour la Blordière (pas de 1 m) en quelques secondes.
- **Un relief exagéré, et dit.** Les hauteurs sont multipliées par 9 sur le grand périmètre (26 × 21 km, pas de 10 m) et par 3 à l'échelle du quartier. Sans cela, 50 m de dénivelé sur 20 km restent invisibles. Le facteur est écrit sur chaque affiche.
- **Des plans d'eau aplanis.** Le LiDAR est bruité sur l'eau : chaque plan d'eau de la BD TOPO est ramené à sa hauteur médiane, pour que la Loire et le lac de Grand-Lieu soient lisses.
- **Des bâtiments en volume** (affiche de la Blordière). La hauteur de chaque bâtiment de la BD TOPO est ajoutée au sol, multipliée par 1,8. Les bâtiments portent ainsi une ombre.
- **Un bloc de papier.** Sur les vues non plein cadre, le terrain a une tranche bleue et repose sur une feuille crème.

### La lumière et la couleur

- **Un soleil du nord-ouest**, à environ 32° au-dessus de l'horizon. C'est la convention des cartes en relief : éclairé d'en haut à gauche, l'œil lit bien les creux et les bosses.
- **Un matériau « papier »** : diffus plus une part d'émission. Le soleil module la carte sans la délaver ni la noircir.
- **Des couleurs fidèles à l'affiche 2D.** Le rendu utilise la transformation de vue « Standard » de Blender, sans courbe de type film, pour que le crème et le bleu outremer restent ceux de la version à plat.
- **Moteur EEVEE**, 64 échantillons, sortie de 8 268 × 5 906 pixels (70 × 50 cm à 300 dpi).

### La caméra et les noms

- **Vue depuis le sud**, focale de 70 mm, entre 47° et 60° au-dessus de l'horizon selon l'affiche. Trois variables règlent le cadrage sans toucher au code : `CAM_E` (angle), `CAM_R` (recul), `CAM_T` (visée).
- **Les noms de cours d'eau sont drapés** sur le relief, dans la texture, grossis de 55 % pour rester lisibles en perspective.
- **Les noms de lieux du quartier sont posés à plat.** Sur les toits, un texte drapé se déforme. Blender calcule donc la position à l'image de chaque nom (`world_to_camera_view`), et l'habillage l'écrit ensuite par-dessus le rendu.

### Les scripts

| Script | Rôle |
|---|---|
| `scripts/vue_3d_circulation.py` | « La circulation de l'eau » en relief, grand périmètre (option `plein` pour le plein cadre) |
| `scripts/affiche_circulation_3d.py` | habillage de cette vue |
| `scripts/vue_3d_blordiere.py` | la Blordière en relief, avec bâtiments en volume |
| `scripts/affiche_blordiere_3d.py` | habillage, noms de lieux à plat |
| `scripts/vue_3d.py`, `scripts/affiche_3d.py` | première série « Les chemins de l'eau » (fond photo aérienne, quatre cadrages) |
| `scripts/water_meshes.py` | maillages des surfaces d'eau de la première démo (crue et pluie animées dans une scène Blender, non publiée) |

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

## Licence

Tout le monde a le droit de reproduire, modifier et réutiliser ce travail, y compris à des fins commerciales.
- **Code** : licence MIT (fichier [LICENSE](LICENSE)).
- **Textes, affiches, images et films** : Creative Commons Attribution 4.0 (CC BY 4.0). Il suffit de citer la source.
- **Données d'origine** : elles restent sous la licence de leur producteur (tableau ci-dessus). Les rendus doivent mentionner l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap.

## Refaire les calculs

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/download_ext.py                 # relief, BD TOPO, photo aérienne sur 16 × 14 km
SEUIL_HA=0.1 .venv/bin/python scripts/talwegs_fins.py app  # chemins de la pluie au pas de 2 m
.venv/bin/python scripts/affiche_circulation.py 110      # affiche d'essai dans out/
```

Blender (4.x) n'est nécessaire que pour les vues en relief ; `ffmpeg` pour les films. Les commandes de chaque étape sont dans **[docs/JOURNAL.md](docs/JOURNAL.md)** et dans la documentation du modèle.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `scripts/` | téléchargement, calculs hydrologiques, modèles 1D et 2D, affiches, films |
| `docs/` | méthode du modèle d'inondation, journal des versions, illustrations |
| `app/` | application web (carte WebGL2 des scénarios) |
| `data/`, `out/` | données et rendus, non versionnés (voir le lien Drive pour les rendus) |

---

# Annexe : la première démo (v0)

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
