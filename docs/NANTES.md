# Nantes : la méthode, de la pluie à la Loire

[← Retour au README](../README.md) · [L'application](https://rezeau.web.app/nantes) · [Les formules](FORMULES.md) · [Le modèle d'inondation en détail](MODELE_INONDATION.md)

Où va l'eau quand il pleut sur Nantes, Rezé, Vertou ou Carquefou ? Jusqu'où montent la Loire, la Sèvre Nantaise et l'Erdre si tout arrive en même temps, et que change une mer plus haute d'un mètre en 2100 ? Cette page décrit l'étude de Nantes : son périmètre, sa démarche en cinq étages, ses images et ses limites.

## Le périmètre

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
- **La Loire est prévue par un modèle** (débit à Montjean et marée astronomique), **l'Erdre par un bilan** d'eau derrière l'écluse Saint-Félix. Les formules sont dans [docs/FORMULES.md](FORMULES.md).
- **Sur la carte** : photo aérienne en couleurs naturelles, cours d'eau, axes de ruissellement, fossés et buses d'OpenStreetMap, occupation du sol, bâtiments ; recherche d'adresse (Géoplateforme de l'IGN) ; hauteur d'eau au clic ; vue 3D avec les mêmes couches ; sur téléphone, la carte d'abord.
- La méthode est expliquée dans l'application elle-même (`app/site/methode.html`).

### 5. Les rendus
- **Affiches** : `matplotlib`, 300 dpi. Première série à une seule encre (bleu outremer sur papier crème) ; série métropole sur photo aérienne éclaircie et ombrée par le relief, avec un trait bleu uni. Les versions en relief sont rendues par Blender sans interface.
- **Films** : 1920 × 1080, 24 images par seconde, montés par `ffmpeg`.
- **Vues en relief** : comment Blender les rend, dans [docs/BLENDER_3D.md](BLENDER_3D.md).

Les formules, et pourquoi celles-là : **[docs/FORMULES.md](FORMULES.md)**. La méthode complète du modèle d'inondation (équations, paramètres, calage, table de transfert de la mer, limites) : **[docs/MODELE_INONDATION.md](MODELE_INONDATION.md)**.

## En images

### À l'échelle de Nantes Métropole

Fond : la photo aérienne de l'IGN projetée sur le papier, ombrée par le relief. Toute l'eau est du même bleu, du fleuve au simple axe de ruissellement : seule l'épaisseur du trait dit combien d'eau passe.

| Nantes Métropole, les chemins de l'eau | La métropole en relief (exagéré 14 fois), version papier crème |
|---|---|
| ![Affiche de Nantes Métropole à plat](img/nm_metropole_2d.jpg) | ![Affiche de Nantes Métropole en relief](img/nm_metropole_3d.jpg) |

| La Loire | La Sèvre Nantaise | L'Erdre |
|---|---|---|
| ![Affiche de la Loire](img/nm_loire_2d.jpg) | ![Affiche de la Sèvre Nantaise](img/nm_sevre_2d.jpg) | ![Affiche de l'Erdre](img/nm_erdre_2d.jpg) |
| ![La Loire en relief](img/nm_loire_3d.jpg) | ![La Sèvre Nantaise en relief](img/nm_sevre_3d.jpg) | ![L'Erdre en relief](img/nm_erdre_3d.jpg) |

### Nantes Sud-Loire, la première étude

![La circulation de l'eau, de la Loire au lac de Grand-Lieu, vue en relief](img/circulation_3d.jpg)

[![L'application en vue 3D : un scénario extrême](img/app_mousson_3d.jpg)](https://rezeau.web.app)

*L'application en vue 3D, sur un réglage volontairement extrême : mousson record, Loire poussée à 10 m et forte tempête.*

| La circulation de l'eau, Nantes Sud-Loire | Le quartier de la Blordière (Rezé) | La Blordière en relief |
|---|---|---|
| ![Affiche 2D Nantes Sud-Loire](img/circulation_2d.jpg) | ![Affiche 2D de la Blordière](img/blordiere_2d.jpg) | ![Affiche 3D de la Blordière](img/blordiere_3d.jpg) |

| Tout le périmètre étudié, jusqu'à Grand-Lieu | Modèle d'inondation : crue type 1910 |
|---|---|
| ![Affiche grand périmètre](img/circulation_grand.jpg) | ![Carte des hauteurs d'eau maximales, scénario s3](img/inondation_s3.jpg) |

| Film « mousson record » : 5 405 mm en 40 jours | Estuaire : ce qu'une mer à +1 m donne à Nantes |
|---|---|
| ![Image de fin du film mousson](img/film_mousson.jpg) | ![Modèle 1D de l'estuaire](img/estuaire_mer_plus_1m.jpg) |

## Ce que ce travail ne dit pas

- **Le réseau pluvial n'est pas modélisé.** Caniveaux, avaloirs et tuyaux sont absents des chemins de la pluie, et représentés par une perte forfaitaire dans le modèle 2D.
- **Les digues, buses et ouvrages ne sont pas détaillés.** À 20 m, et plus encore à 30 ou 60 m dans l'application, une digue étroite peut disparaître de la grille.
- **Les scénarios extrêmes sont des hypothèses, pas des prévisions.** La mousson record transpose à Nantes des pluies mesurées en Inde ; le pic de Loire associé suppose qu'une partie seulement du bassin est touchée.
- **Le modèle 1D de l'estuaire a une géométrie schématique.** Il donne des ordres de grandeur.
- **Les surcotes de tempête ne sont pas prévues.** Le modèle de la Loire ne connaît que le débit et la marée astronomique ; vent et pression n'entrent que par le résidu mesuré ou le curseur « tempête ».
- **La pluie d'une date réelle est celle d'un seul poste**, appliquée à toute la métropole, avec une répartition horaire supposée.
- **L'Erdre est un ordre de grandeur**, et à 30 ou 60 m les petits affluents de la métropole sont lissés.
- **Le modèle 2D n'est pas calé sur une crue observée.** Rugosité et infiltration viennent de la littérature ; seule la cote de la Sèvre à Vertou est vérifiée, en régime permanent.
