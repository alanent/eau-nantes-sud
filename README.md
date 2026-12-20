# Rezeau : l'eau en données ouvertes, de Nantes à Brest

**▶ Application en ligne : https://rezeau.web.app**, six lieux, sans installation :

| Page | Ce qu'on y fait |
|---|---|
| **[/nantes](https://rezeau.web.app/nantes)** | Nantes Métropole : la crue se calcule dans le navigateur (pluie, Loire, Sèvre, Erdre), scénarios ou dates réelles depuis 1975 |
| **[/redon](https://rezeau.web.app/redon/)** | Redon et les marais de la Vilaine et de l'Oust : l'eau de l'été à la crue de janvier 2025, en 2D et en 3D, et [vingt ans de crues](https://rezeau.web.app/redon/crues.html) (2005-2026) |
| **[/quimper](https://rezeau.web.app/quimper/)** | Quimper, l'Odet, le Steïr et le Jet : l'eau de l'été à la crue de janvier 2026, en 2D et en 3D |
| **[/quimperle](https://rezeau.web.app/quimperle/)** | Quimperlé, l'Ellé, l'Isole et la Laïta : l'eau de l'été aux crues de février 2014 |
| **[/rennes](https://rezeau.web.app/rennes/)** | Rennes, la Vilaine, l'Ille, la Flume et la Seiche : l'eau de l'été à la crue de janvier 2025 |
| **[/brest](https://rezeau.web.app/brest/)** | Brest et la rade : la mer de la pleine mer ordinaire à celle de février 2024, puis un tsunami d'école de 15 m (statique, sans la vague) |

[![L'application sur toute Nantes Métropole : fond en couleurs naturelles, cours d'eau et axes de ruissellement en bleu](docs/img/app_metropole.jpg)](https://rezeau.web.app)

*L'application à l'ouverture : les 24 communes, la Loire, l'Erdre, la Sèvre et le lac de Grand-Lieu, avec les axes de ruissellement en bleu.*

Où va l'eau quand il pleut sur Nantes, Rezé, Vertou ou Carquefou ? Jusqu'où montent la Loire, la Sèvre Nantaise et l'Erdre si tout arrive en même temps, et que change une mer plus haute d'un mètre en 2100 ?

Ce dépôt rassemble le code d'une étude menée entièrement sur des **données ouvertes** (LiDAR HD de l'IGN, BD TOPO, Hub'Eau, Météo-France) : cartes du réseau d'écoulement, modèle d'inondation 2D, modèle de la Loire à Nantes, modèle 1D de l'estuaire, films, application web et affiches. Elle a commencé à Nantes ; Redon, Quimper et des cartes de toute la France ont suivi.

### Par où commencer

| Je veux… | Aller voir |
|---|---|
| comprendre la méthode de Nantes | ce README, puis [docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md) |
| savoir comment sont faites les pages Redon, Quimper, Quimperlé, Rennes et Brest | [Les pages « lieu »](#les-pages--lieu-), puis `simulation/redon/redon_eau.py`, `simulation/quimper/quimper_eau.py` et `simulation/lieux/eau.py` |
| lancer l'application chez moi | `python3 app/scripts/serveur_local.py`, puis http://localhost:8766/nantes, /redon/, /quimper/, /quimperle/, /rennes/, /brest/ |
| retrouver un script | [Organisation du dépôt](#organisation-du-dépôt), puis le README de chaque dossier |
| les formules du modèle, une à une | [docs/FORMULES.md](docs/FORMULES.md) |
| voir les affiches et les cartes de France | [docs/galerie/index.html](docs/galerie/index.html) (aperçus à taille réelle) et [cartes/README.md](cartes/README.md) |
| l'historique du travail, version par version | [docs/JOURNAL.md](docs/JOURNAL.md) |
| la toute première démo, sur Rezé seul | [docs/v0_reze.md](docs/v0_reze.md) |

> **Tous les rendus en pleine définition** (affiches PDF 300 dpi, films MP4) sont dans ce dossier partagé :
> **https://drive.google.com/drive/folders/1D5PZKtNiZ_JbezI_DDx2r7nr4BJjUWSc?usp=sharing**

> **Avertissement.** Ce travail est une exploration personnelle, pas une étude réglementaire. Les scénarios sont illustratifs et ne remplacent ni les plans de prévention des risques d'inondation (PPRI), ni Vigicrues. Les limites sont détaillées plus bas.

## Organisation du dépôt

```
app/                 l'application
  site/              le site publié sur rezeau.web.app, tel quel (Firebase Hosting)
  scripts/           ce qui fabrique les données du site ; un serveur local
simulation/          les modèles d'eau
  nantes/            inondation 2D, Loire à Nantes, estuaire 1D, chemins de la pluie
  redon/             la Vilaine et l'Oust dans leurs marais
  quimper/           l'Odet, le Steïr et le Jet dans la ville
  lieux/             le modèle générique : Quimperlé, Rennes, Brest
  reze_v0/           la toute première démo, sur Rezé
cartes/              affiches, vues en relief (Blender) et films
  nantes/  france/  lieux/  redon/
telechargement/      les fonds géographiques en données ouvertes : relief, BD TOPO, occupation du sol, OpenStreetMap
docs/                méthode, formules, vues 3D, journal, galerie des affiches
data/  out/          données téléchargées et rendus : sur la machine seulement, jamais dans le dépôt
```

Chaque dossier a son README : ce que fait chaque script, dans quel ordre les lancer, ce qu'ils lisent et produisent.

| | Fichier | Rôle |
|---|---|---|
| [app/](app/README.md) | `app/site/nantes.html`, `app/site/redon/`, `app/site/quimper/`, `quimperle/`, `rennes/`, `brest/` | les six pages ; `app/site/methode.html` explique la méthode |
| [simulation/](simulation/README.md) | `simulation/nantes/inondation.py`, `loire_modele.py`, `estuaire_1d.py` ; `simulation/redon/redon_eau.py` ; `simulation/quimper/quimper_eau.py` ; `simulation/lieux/eau.py` | les modèles |
| [cartes/](cartes/README.md) | `cartes/nantes/affiche_nm.py`, `cartes/france/carte.py`, `cartes/lieux/zone.py`, `cartes/redon/redon_3d.py` | les affiches et les vues 3D |
| [telechargement/](telechargement/README.md) | `telechargement/download_metropole.py`, `telechargement/donnees_lf.py` | les données de base |
| | `firebase.json`, `.firebaserc`, `firestore.rules` | le site : `/` mène à `/nantes` ; `firebase deploy --only hosting` publie `app/site/` |
| | `.github/workflows/previsions.yml` | toutes les heures, les prévisions Vigicrues (`app/scripts/previsions_vigicrues.py`), publiées dans la branche `previsions` que lit l'application |

Toutes les commandes se lancent **depuis la racine du dépôt**.

## Nantes : le périmètre

Le travail a commencé sur Rezé, s'est étendu à Nantes Sud-Loire, et couvre depuis décembre 2026 **toute Nantes Métropole**.

| | Nantes Métropole (aujourd'hui) | Nantes Sud-Loire (première étude) |
|---|---|---|
| Emprise (Lambert-93) | X 328 000 à 371 200, Y 6 676 200 à 6 705 000 | de la Loire au lac de Grand-Lieu |
| Dimensions | 43,2 × 28,8 km, les 24 communes | 26 × 21 km (22 × 15 km pour le modèle 2D) |
| Chemins de la pluie | LiDAR moyenné à 4 m, 78 millions de cellules | LiDAR à 2 m, et 1 m pour un quartier |
| Calcul d'inondation | dans le navigateur : cases de 30 m (calcul précis) ou 60 m (calcul rapide) | en Python : cases de 20 m |
| Cours d'eau à niveau imposé ou injecté | Loire, Sèvre Nantaise, Erdre | Loire, Sèvre Nantaise |
| Ce qui existe à cette échelle | application, affiches claires (métropole, Loire, Sèvre, Erdre), dates réelles depuis 1975 | affiches à une encre, films des quatre scénarios, vérification Vigicrues, modèle 1D de l'estuaire |

Les films et le modèle Python décrits plus bas portent donc toujours sur Nantes Sud-Loire ; l'application et les affiches récentes portent sur la métropole entière.

**🎬 Vidéo des quatre scénarios, Nantes Sud-Loire (2 min 26) : [la regarder ou la télécharger](https://github.com/alanent/eau-nantes-sud/releases/download/films-v1/film_4_scenarios_nantes_sud.mp4)** — 40 jours de pluie, crue type 1910, mousson record, puis la même mousson avec la mer de 2100.

| Pour la métropole | Script |
|---|---|
| Télécharger relief, occupation du sol, bâtiments, cours d'eau, photo aérienne | `telechargement/download_metropole.py` |
| Axes de ruissellement (LiDAR moyenné à 4 m, avec ou sans bâtiments) | `simulation/nantes/nm_talwegs.py` |
| Grille de simulation, fond de carte, couches de l'application | `app/scripts/nm_app.py`, `app/scripts/download_osm_drainage.py` |
| Historique quotidien 1975-2026 (Hub'Eau, Météo-France) | `app/scripts/download_historique.py`, `app/scripts/app_historique.py` |
| Modèle de la Loire à Nantes (débit et marée astronomique) | `simulation/nantes/loire_modele.py` |
| Affiches claires, à plat et en relief | `cartes/nantes/affiche_nm.py`, `cartes/nantes/vue_3d.py` |
| Enregistrement de l'historique dans Firestore (facultatif) | `app/scripts/firestore_historique.py`, `firestore.rules` |

## En images

### À l'échelle de Nantes Métropole

Fond : la photo aérienne de l'IGN projetée sur le papier, ombrée par le relief. Toute l'eau est du même bleu, du fleuve au simple axe de ruissellement : seule l'épaisseur du trait dit combien d'eau passe.

| Nantes Métropole, les chemins de l'eau | La métropole en relief (exagéré 14 fois), version papier crème |
|---|---|
| ![Affiche de Nantes Métropole à plat](docs/img/nm_metropole_2d.jpg) | ![Affiche de Nantes Métropole en relief](docs/img/nm_metropole_3d.jpg) |

| La Loire | La Sèvre Nantaise | L'Erdre |
|---|---|---|
| ![Affiche de la Loire](docs/img/nm_loire_2d.jpg) | ![Affiche de la Sèvre Nantaise](docs/img/nm_sevre_2d.jpg) | ![Affiche de l'Erdre](docs/img/nm_erdre_2d.jpg) |
| ![La Loire en relief](docs/img/nm_loire_3d.jpg) | ![La Sèvre Nantaise en relief](docs/img/nm_sevre_3d.jpg) | ![L'Erdre en relief](docs/img/nm_erdre_3d.jpg) |

### Nantes Sud-Loire, la première étude

![La circulation de l'eau, de la Loire au lac de Grand-Lieu, vue en relief](docs/img/circulation_3d.jpg)

[![L'application en vue 3D : un scénario extrême](docs/img/app_mousson_3d.jpg)](https://rezeau.web.app)

*L'application en vue 3D, sur un réglage volontairement extrême : mousson record, Loire poussée à 10 m et forte tempête.*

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

Le travail avance en cinq étages. Chacun s'appuie sur le précédent et peut être relancé seul.

### 1. Le relief et les chemins de la pluie
- **Donnée** : le modèle numérique de terrain LiDAR HD de l'IGN, du pas de 4 m (toute la métropole, 43 × 29 km) au pas de 1 m (un quartier).
- **Méthode** : direction d'écoulement D8 (`pysheds`) après comblement des cuvettes. Les cours d'eau de la BD TOPO sont creusés de 2 m dans le relief pour que l'eau les rejoigne. À l'échelle du quartier, les bâtiments sont des obstacles de 4 m.
- **Résultat** : pour chaque point, la surface de terrain dont la pluie passe par là. Un chemin est tracé dès 1 000 m² drainés à Nantes Sud-Loire (100 m² à l'échelle du quartier, 1 ha sur la métropole entière), et son trait s'épaissit avec cette surface.
- **Ruissellement réel** : la surface peut être pondérée par l'occupation du sol (CoSIA de l'IGN) : un toit compte pour 95 %, une route pour 90 %, une pelouse pour 15 %, un bois pour 10 %. Le trait dit alors combien d'eau passe vraiment, et les bassins très construits ressortent.
- **Contrôle** : les talwegs calculés sont confrontés aux cours d'eau nommés de la BD TOPO, de la BD TOPAGE et d'OpenStreetMap (58 cours d'eau nommés recoupés).

### 2. Le modèle d'inondation 2D
- **Méthode** : schéma inertiel local (Bates et al., 2010 ; de Almeida et al., 2012), écrit en `numba`, sur une grille de 20 m. Imperméabilisation et bâti viennent de l'occupation du sol CoSIA de l'IGN.
- **Conditions aux limites** : niveau de la Loire imposé (marée mesurée à Nantes par Hub'Eau, plus crue et surcote), débit de la Sèvre Nantaise injecté à l'amont, pluie sur tout le domaine avec infiltration et réseau pluvial forfaitaire.
- **À l'échelle de la métropole**, le même schéma tourne dans le navigateur (WebGL2) sur une grille de 1 440 × 960 cases de 30 m. L'Erdre s'ajoute à la Loire et à la Sèvre.
- **Sept scénarios** (modèle Python), du plus courant au plus extrême : grande marée et tempête, crue type 1910, quarante jours d'hiver extrême, mousson record (pluies de Cherrapunji et Mawsynram en juin 2022), et cette même mousson avec la mer de 2100.

### 3. Le modèle 1D de l'estuaire (mer +1 m)
- **Question** : quelle part d'une hausse de 1 m à Saint-Nazaire arrive à Nantes ?
- **Méthode** : équations de Saint-Venant 1D sans advection, de Saint-Nazaire à Ancenis, marée reconstituée par sept composantes harmoniques.
- **Calage** : sur les hauteurs mesurées à Nantes et à Mauves (Hub'Eau) et le débit à Montjean. Marnage de vives-eaux à Nantes : 5,36 m simulé pour 5,44 m mesuré.
- **Résultat** : à faible débit, la hausse arrive presque entière à Nantes (environ +0,9 m à pleine mer). En grosse crue, c'est le fleuve qui fixe le niveau, et il n'en reste qu'environ +0,5 m.

### 4. L'application
- **Deux entrées** : quatre scénarios réglables (hiver classique, hiver très pluvieux, crue de 1910, mousson record), ou une **date réelle depuis 1975**, rejouée à partir des mesures quotidiennes de pluie (Météo-France), de la Loire à Montjean et à Nantes, de la Sèvre et de l'Erdre (Hub'Eau). Treize épisodes marquants sont proposés d'un clic.
- **L'épisode entier** : une date réelle est simulée sur 5 à 12 jours, tant que la Loire, la Sèvre ou la pluie restent hautes.
- **Deux vitesses** : calcul rapide (cases de 60 m, par défaut) ou calcul précis (cases de 30 m, environ huit fois plus long).
- **La Loire est prévue par un modèle** (débit à Montjean et marée astronomique), **l'Erdre par un bilan** d'eau derrière l'écluse Saint-Félix. Les formules sont dans [docs/FORMULES.md](docs/FORMULES.md).
- **Sur la carte** : photo aérienne en couleurs naturelles, cours d'eau, axes de ruissellement, fossés et buses d'OpenStreetMap, occupation du sol, bâtiments ; recherche d'adresse (Géoplateforme de l'IGN) ; hauteur d'eau au clic ; vue 3D avec les mêmes couches ; sur téléphone, la carte d'abord.
- La méthode est expliquée dans l'application elle-même (`app/site/methode.html`).

### 5. Les rendus
- **Affiches** : `matplotlib`, 300 dpi. Première série à une seule encre (bleu outremer sur papier crème) ; série métropole sur photo aérienne éclaircie et ombrée par le relief, avec un trait bleu uni. Les versions en relief sont rendues par Blender sans interface.
- **Films** : 1920 × 1080, 24 images par seconde, montés par `ffmpeg`.
- **Vues en relief** : comment Blender les rend, dans [docs/BLENDER_3D.md](docs/BLENDER_3D.md).

Les formules, et pourquoi celles-là : **[docs/FORMULES.md](docs/FORMULES.md)**. La méthode complète du modèle d'inondation (équations, paramètres, calage, table de transfert de la mer, limites) : **[docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md)**.

## Les pages « lieu »

Cinq pages de l'application qui partagent tout : une seule page (`app/scripts/app_lieu/page.html`), un seul script de données (`app/scripts/app_lieu.py redon|quimper|quimperle|rennes|brest`), les textes et les stations dans `meta.json`. Pas de simulation ici : un **modèle statique** de l'étendue d'un niveau d'eau, au pas de 5 m, calculé d'avance à 61 niveaux (81 à Brest). Le navigateur n'a plus qu'à afficher, en 2D ou en 3D, l'eau du niveau choisi.

| | Redon (`simulation/redon/redon_eau.py`) | Quimper (`simulation/quimper/quimper_eau.py`) |
|---|---|---|
| Cadre | 18 × 17 km, de l'Île aux Pies à Rieux | 15 × 12 km autour de la ville |
| Stations (Hub'Eau, hauteur maximale du jour) | la Vilaine à Avessac, Redon et Rieux ; l'Oust à l'Île aux Pies (`simulation/redon/redon_niveaux.py`) | l'Odet à Tréodet et à Locmaria ; le Steïr au Moulin Vert ; le Jet à Kerjean (`simulation/quimper/quimper_niveaux.py`) |
| Surface de l'eau | un niveau NGF tendu entre les stations, selon la distance dans la vallée (des marais presque plats) | l'eau d'été qui suit la pente du lit, plus la montée mesurée aux stations, qui s'éteint loin d'elles ; au moins la pleine mer dans l'estuaire |
| Crue de référence | 30 janvier 2025 | 21 janvier 2026 |
| Particularités | — | les murs des quais lus dans le LiDAR à 2 m ; la marée n'entre que par l'Odet, le Steïr et le Jet |

Quimperlé, Rennes et Brest prennent un **modèle générique** ([`simulation/lieux/eau.py`](simulation/lieux/eau.py)), celui de Quimper sans les murs des quais, avec la mer à part. Chaque lieu tient en quelques lignes dans [`simulation/lieux/lieux.py`](simulation/lieux/lieux.py) : son cadre, ses stations Hub'Eau, la station qui donne le niveau de la mer, ses rivières principales et sa crue de référence.

| | Quimperlé | Rennes | Brest |
|---|---|---|---|
| Cadre | 14 × 13 km | 19 × 19 km | 20 × 15 km, la rade jusqu'au goulet |
| Stations | l'Ellé à Arzano ; l'Isole et la Laïta à Quimperlé | la Vilaine à Cesson-Sévigné ; l'Ille à Saint-Grégoire ; la Flume à Pacé ; la Seiche à Bruz | le marégraphe de la Penfeld (zéro des cartes marines à −3,635 m NGF, Shom) |
| Crue de référence | février 2014 | janvier 2025 | février 2024 (la plus haute mer de la série Hub'Eau, qui commence en juillet 2023) |
| La mer | la marée remonte la Laïta jusqu'à Quimperlé | — | la mer gagne toute case plus basse qu'elle qui la touche ; les rivières restent à leur niveau d'été |

À Brest, le curseur va un cran plus loin : **un tsunami d'école**, la mer tenue 15 m au-dessus d'une pleine mer ordinaire, le temps de remplir tout ce qui est plus bas. Ce n'est pas la vague : une vraie vague passe en quelques minutes, ralentit sur la pente et se brise sur les bâtiments, mais peut aussi monter plus haut dans les vallées. La page le dit. Partout, une basse terre qui prendrait la surface d'été d'un ruisseau plus haut qu'elle (en ville plate) prend celle du lit plus bas où elle s'égoutte. Quand on zoome sur la photo aérienne, la page demande à l'IGN une image plus fine de la zone vue (jusqu'à 20 cm), en 2D comme en 3D.

Dans tous les cas, une case est en eau si elle est sous le niveau **et** reliée à la rivière par d'autres cases en eau : une prairie derrière une digue reste sèche. Le curseur va de l'été (0) à l'hiver ordinaire (1), à la crue de référence (2) et à cette crue + 1 m (3), puis au tsunami à Brest (4). Ni la durée de la crue, ni le réseau pluvial, ni les batardeaux posés pendant les crues ne sont pris en compte.

## Ce que ce travail ne dit pas

- **Le réseau pluvial n'est pas modélisé.** Caniveaux, avaloirs et tuyaux sont absents des chemins de la pluie, et représentés par une perte forfaitaire dans le modèle 2D.
- **Les digues, buses et ouvrages ne sont pas détaillés.** À 20 m, et plus encore à 30 ou 60 m dans l'application, une digue étroite peut disparaître de la grille.
- **Les scénarios extrêmes sont des hypothèses, pas des prévisions.** La mousson record transpose à Nantes des pluies mesurées en Inde ; le pic de Loire associé suppose qu'une partie seulement du bassin est touchée.
- **Le modèle 1D de l'estuaire a une géométrie schématique.** Il donne des ordres de grandeur.
- **Les surcotes de tempête ne sont pas prévues.** Le modèle de la Loire ne connaît que le débit et la marée astronomique ; vent et pression n'entrent que par le résidu mesuré ou le curseur « tempête ».
- **La pluie d'une date réelle est celle d'un seul poste**, appliquée à toute la métropole, avec une répartition horaire supposée.
- **L'Erdre est un ordre de grandeur**, et à 30 ou 60 m les petits affluents de la métropole sont lissés.
- **Le modèle 2D n'est pas calé sur une crue observée.** Rugosité et infiltration viennent de la littérature ; seule la cote de la Sèvre à Vertou est vérifiée, en régime permanent.

## Sources des données

| Donnée | Source | Licence |
|---|---|---|
| Relief (MNT, MNS LiDAR HD), photo aérienne, BD TOPO, CoSIA | IGN, Géoplateforme (WMS et WFS, sans clé) | Licence Ouverte Etalab 2.0 |
| Hauteurs et débits (Loire à Nantes, Mauves et Montjean, Sèvre Nantaise, Erdre à Nort-sur-Erdre) | Hub'Eau, Vigicrues | Licence Ouverte Etalab 2.0 |
| Pluie quotidienne depuis 1975 | Météo-France, données climatologiques de base | Licence Ouverte Etalab 2.0 |
| Recherche d'adresse dans l'application | IGN, service de géocodage de la Géoplateforme | Licence Ouverte Etalab 2.0 |
| Fossés, drains, buses, canalisations, bassins, stations d'épuration | OpenStreetMap (`app/scripts/download_osm_drainage.py`) | ODbL, © les contributeurs d'OpenStreetMap |
| Occupation du sol OCS 2022 | Nantes Métropole | Licence Ouverte |
| Bassins versants | BD TOPAGE (Sandre) | Licence Ouverte |
| Noms de cours d'eau complémentaires | © les contributeurs d'OpenStreetMap | ODbL |
| Limites et centres des communes | geo.api.gouv.fr | Licence Ouverte |
| Hauteurs d'eau de Redon (Vilaine, Oust), de Quimper (Odet, Steïr, Jet), de Quimperlé (Ellé, Isole, Laïta), de Rennes (Vilaine, Ille, Flume, Seiche) ; marégraphe de Brest | Hub'Eau (SCHAPI, DREAL Bretagne, Institut d'aménagement de la Vilaine) | Licence Ouverte Etalab 2.0 |
| Zéro hydrographique de Brest en IGN69 | Shom, Références Altimétriques Maritimes | Licence Ouverte Etalab 2.0 |
| Parcelles agricoles (sol peint des pages « lieu ») | Registre parcellaire graphique (ASP, IGN) | Licence Ouverte Etalab 2.0 |

Les données ne sont pas dans le dépôt (plusieurs gigaoctets) : les scripts de `telechargement/` et, pour les mesures, ceux de chaque modèle les retéléchargent dans `data/`.

## Refaire les calculs

Tout se lance depuis la racine du dépôt, avec Python 3.12 :

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
python3 app/scripts/serveur_local.py          # l'application sur http://localhost:8766/nantes, /redon/, /quimper/, /quimperle/, /rennes/, /brest/ (mêmes adresses qu'en ligne)
```

L'application fonctionne telle quelle : ses données sont dans `app/site/`. Pour les refaire, ou pour refaire les modèles et les affiches, les commandes, dans l'ordre, sont dans le README de chaque dossier :

| Pour refaire… | Voir |
|---|---|
| les données des six pages, puis publier (`firebase deploy --only hosting`) | [app/README.md](app/README.md#pour-tout-refaire-dans-lordre) |
| le modèle 2D de Nantes Sud-Loire, la Loire à Nantes, l'estuaire, les chemins de la pluie, Redon, Quimper, Quimperlé, Rennes, Brest | [simulation/README.md](simulation/README.md) |
| les affiches, les vues en relief, les films | [cartes/README.md](cartes/README.md) |
| les fonds géographiques (relief, BD TOPO, occupation du sol, OpenStreetMap) | [telechargement/README.md](telechargement/README.md) |

Compter plusieurs gigaoctets de téléchargement pour la métropole entière. Blender (4.x) n'est nécessaire que pour les vues en relief, `ffmpeg` que pour les films. L'historique des commandes, version par version, est dans [docs/JOURNAL.md](docs/JOURNAL.md).

## Licence

Tout le monde a le droit de reproduire, modifier et réutiliser ce travail, y compris à des fins commerciales.
- **Code** : licence MIT (fichier [LICENSE](LICENSE)).
- **Textes, affiches, images et films** : Creative Commons Attribution 4.0 (CC BY 4.0). Il suffit de citer la source.
- **Données d'origine** : elles restent sous la licence de leur producteur (tableau ci-dessus). Les rendus doivent mentionner l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap.
