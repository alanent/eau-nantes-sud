# La ville en 3D : ce qui est modélisé

[← Retour au README](../README.md) · [Les équipements publics](EQUIPEMENTS.md) · [La méthode](JUMEAU.md)

La règle du projet : **ce qui se mesure est mesuré ; ce qui est supposé est dit.** Le bouton « Sources » de la page donne la provenance et la date de chaque donnée. Un clic sur presque tout (bâtiment, banc, abri, arrêt, statue) ouvre une fiche : ce que c'est, d'où vient l'information, et ce qui est mesuré ou supposé.

| | |
|---|---|
| ![La gare de Nantes, ses quais et ses voies](img/jumeau_gare.jpg) | ![Le Grand Éléphant et le Carrousel des Mondes Marins](img/jumeau_elephant.jpg) |
| **Survoler la ville et descendre dans la rue.** Une recherche d'adresse, des lieux connus, un double-clic pour se poser au sol. | **La voir bouger.** Trams et bus d'après les horaires et les passages annoncés ; voitures et vélos simulés, en partie d'après le trafic mesuré et les compteurs ; piétons imaginés. |
| ![Le passage Pommeraye, vu de l'intérieur](img/jumeau_pommeraye.jpg) | ![L'île Feydeau et le centre de Nantes, dans le jumeau](img/jumeau_accueil.jpg) |
| **Entrer dans les bâtiments.** 126 lieux ont un intérieur modelé, simplifié, d'après des photos de repère. Dans le centre et sur l'île, près de neuf bâtiments sur dix se visitent aussi ; leurs pièces sont imaginées, et la page le dit. | **Choisir le moment.** La météo, la Loire et la lumière du moment, les 48 dernières heures, les prévisions, ou l'heure et le temps de son choix. |

## La ville mesurée

- **348 carrés de 500 m en détail** (87 km²) : l'île de Nantes, le centre et les quartiers qui l'entourent, Pirmil, la butte Sainte-Anne, Rezé et Saint-Sébastien-sur-Loire en entier, puis les autres quartiers de Nantes (Zola, Procé, Longchamp, Petit-Port, Doulon, le Breil, Chantenay, le Pont-du-Cens, le Landreau, Nantes Sud, la Beaujoire et des quartiers du nord, de l'est et de l'ouest). Les 240 derniers carrés sont à un niveau plus léger, prévu pour toute la métropole. [La note de reprise](JUMEAU.md#étendre-à-la-métropole--note-de-reprise)
- **Environ 121 600 bâtiments dans cette partie.** Le fichier en compte 124 759, mais 3 182 n'existaient plus le jour du vol et ne sont pas dessinés. Environ 112 000 ont un toit reconstruit sur le nuage de points du LiDAR HD de l'IGN, un relevé laser fait en avion ; les autres sont plus simples.
- **Les arbres** sont relevés un par un, à leur place et à leur hauteur.
- **Environ 2 100 murs portent une vraie photo de rue**, relue une par une. C'est 2 à 3 % de la surface dans le centre et sur l'île, environ 1 % sur toute la partie détaillée : les autres façades sont composées, plausibles mais pas exactes.
- **Autour, les 24 communes de Nantes Métropole** en version légère : relief, photo aérienne, cours d'eau, environ 162 000 bâtiments en volumes simples, bois et quinze grands ponts. À regarder du ciel : de près, le sol y est flou. [Ce qui est mesuré et supposé](JUMEAU.md#la-métropole-entière)

## Mesuré, dessiné, imaginé

- **Mesuré :** relief, volumes, toits, arbres, tabliers des ponts, place et silhouette des bateaux et des trains, le jour du vol (mars et avril 2024).
- **Dessiné :** la plupart des façades, les formes du mobilier, les statues.
- **Imaginé :** les passants, et les intérieurs, sauf 126 lieux modelés de façon simplifiée.

## Les lieux redessinés

- **Environ 80 bâtiments et lieux** repris un à un dans Blender, aux volumes du LiDAR et aux façades souvent supposées : hôtel de ville, marché de Talensac, préfecture, Cité des Congrès, Lieu Unique, CHU, Hangar à bananes, stade Marcel-Saupin… En plus des grands monuments : château, cathédrale, Graslin, Machines de l'île, Maison Radieuse.
- **Vingt-cinq œuvres, statues et monuments** au dessin propre, simplifié, dont la fontaine de la place Royale, le miroir d'eau et Jeanne d'Arc à cheval.

## Le sol, quartier par quartier

Sur les 87 km² de la partie détaillée, la photo aérienne a laissé place à un sol dessiné : chaussées, trottoirs, dalles, pavés, pelouses, sur un terrain débarrassé de ses bosses. Autour, la photo reste. Ce travail ouvre de nouvelles couches possibles : nature des revêtements, partage de la rue, largeur des trottoirs, pentes à pied, creux où l'eau s'arrête. [La suite prévue et ces couches](JUMEAU.md#le-sol-redessiné)

## L'eau

Le jumeau rejoue les [calculs de crue](EAU.md) faits auparavant sur Nantes Métropole : 80 711 bâtiments situés par rapport à l'eau, dans un carré de 9 km autour du centre, les plans de prévention, 48 niveaux de crue de la base nationale des repères, la pente de la Loire et le barrage de la Sèvre. Face à 19 traces de la crue de février 2026, le calcul est trop bas de 10 cm en moyenne, et de 48 cm au pire. [Le détail et les limites](JUMEAU.md#leau--crues-bâtiments-touchés-chemins-de-la-pluie)

## Les couches

Le menu en compte 38, rangées en sept thèmes : bien vivre à Nantes, vie en ville, eau, bâtiments, quartiers, soleil et nature, bruit et règles. Les cinq premières, « Bien vivre à Nantes », séparent ce qui est mesuré de ce qui est calculé et montrent leurs contrôles, manqués compris.

- **La chaleur :** la température des surfaces l'après-midi et en fin de nuit, calculée ici et comparée au satellite ; ce n'est pas celle de l'air.
- **L'air :** les mesures des stations depuis 2000, et la carte calculée de 2025 de leur producteur.
- **La délinquance enregistrée :** les faits enregistrés par la police et la gendarmerie, par commune et par an, pas tous les faits commis.
- **Le moustique tigre :** l'année où l'agence régionale de santé a classé chaque commune, et sept gestes dans un jardin dessiné.
- **L'eau de la Loire avant le robinet :** les analyses de l'eau non traitée aux trois points de pompage, et une probabilité d'eau trouble à la Roche, à vérifier sur 2026.

[Où en est chaque sujet](JUMEAU_BIEN_VIVRE.md), avec les critères [de la chaleur](../tests/simulation/canicule.json) et [de l'eau](../tests/simulation/bouchon.json).

## Pour tous les écrans

| Ordinateur | Téléphone |
|---|---|
| ![La page sur ordinateur, avec le panneau des couches](img/jumeau_ordinateur.jpg) | <img src="img/jumeau_telephone.jpg" alt="La page au téléphone" width="260"> |

Trois rendus au choix (économe, normal, détaillé). Le téléphone s'ouvre en rendu économe, et ses réglages tiennent dans un seul menu. Ces deux images datent du 24 décembre 2026 : le menu a changé depuis.

## Refaire les films et les images

Tout est tourné image par image dans la page elle-même, avec [`filmer.mjs`](../cartes/jumeau/filmer.mjs) et [`monter_film.sh`](../cartes/jumeau/monter_film.sh) (sur Mac, avec Node, Chrome et `ffmpeg`). La marche à suivre et les films précédents sont dans [JUMEAU.md](JUMEAU.md#bateaux-trains-œuvres-dart-et-cimetières). La première [vidéo de présentation](video/jumeau_presentation.mp4), sans voix, dure 1 min 26 :

![Extrait de la vidéo : le château, les passages piétons, les parterres, un square, l'éclairage](img/jumeau_extrait.gif)
