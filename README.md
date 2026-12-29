# Nantes, le jumeau numérique

**La ville en 3D dans le navigateur, du ciel à la rue.** Le relief, les toits et les arbres sont mesurés au LiDAR ; les trams, la météo et la Loire suivent le moment présent ; on entre dans les bâtiments. Le tout avec des données ouvertes, gratuitement et sans rien installer.

### **▶ [rezeau.web.app/jumeau](https://rezeau.web.app/jumeau)**, sur ordinateur ou téléphone

*Le site est hébergé gratuitement, avec un volume limité par mois. Quand il est dépassé, le site se ferme, parfois jusqu'au début du mois suivant. Les vidéos restent visibles ici, et [le jumeau se lance chez soi en trois commandes](#le-lancer-chez-soi).*

**Vous arrivez du film ? Ce jumeau est à vous.** Le code et la méthode sont ouverts. Un habitant peut signaler une erreur, un agent peut ouvrir une donnée, un étudiant peut écrire la prochaine simulation. **[→ Le faire évoluer](#le-faire-évoluer)**

[![L'île Feydeau et le centre de Nantes le soir, dans le jumeau](docs/img/jumeau_accueil.jpg)](https://rezeau.web.app/jumeau)

**🎬 [« La chatière est ouverte »](docs/video/jumeau_bien_vivre.mp4)** (1 minute, avec le son), le nouveau film : un chat cherche où faire la sieste, et la ville montre sa chaleur, son ombre, son air, sa Loire et ses moustiques tigres.

**🎬 [Le film précédent](docs/video/jumeau_teaser.mp4)** (1 minute, avec le son) : une balade du château à la Loire, un grand dézoom sur les 24 communes et leurs 70 sources de données ouvertes, puis quelques essais.

**🎬 [La vidéo de présentation](docs/video/jumeau_presentation.mp4)** (1 min 26, sans voix). Tout est tourné image par image dans la page elle-même.

[![Extrait de la vidéo : le château, les passages piétons, les parterres, un square, l'éclairage](docs/img/jumeau_extrait.gif)](docs/video/jumeau_presentation.mp4)

## Ce qu'on peut y faire

| | |
|---|---|
| ![Le Grand Éléphant et le Carrousel des Mondes Marins](docs/img/jumeau_elephant.jpg) | ![Le passage Pommeraye, vu de l'intérieur](docs/img/jumeau_pommeraye.jpg) |
| **Survoler la ville et descendre dans la rue.** Une recherche d'adresse, des lieux connus, un double-clic pour se poser au sol. | **Entrer dans les bâtiments.** 126 lieux ont un intérieur modelé, simplifié. Dans le centre et sur l'île, près de neuf bâtiments sur dix se visitent aussi ; leurs pièces sont imaginées, et la page le dit. |
| ![La gare de Nantes, ses quais et ses voies](docs/img/jumeau_gare.jpg) | ![La ville à la tombée de la nuit](docs/img/jumeau_nuit.jpg) |
| **Voir la ville bouger.** Trams et bus d'après les horaires et les passages annoncés en direct ; voitures et vélos simulés, en partie d'après le trafic mesuré et les compteurs ; piétons imaginés. | **Choisir le moment.** La météo, la Loire et la lumière du moment, les 48 dernières heures, les prévisions, ou l'heure et le temps de son choix. |
| ![Une crue inspirée de celle de 1910, au plus fort](docs/img/jumeau_crue.jpg) | ![Les bâtiments colorés selon leur époque de construction](docs/img/jumeau_epoque.jpg) |
| **Rejouer une crue heure par heure**, avec les bâtiments touchés ; pour deux situations, la même avec une mer plus haute d'un mètre. | **Lire la ville** en 38 couches : époque des bâtiments, énergie, soleil, bruit, sols, arbres, risques, plan d'urbanisme. |

## « Et si… ? » : poser une question à la ville

Un menu, sept entrées. Sous chacune, « Sur quoi ça repose » montre ce qui est mesuré, calculé ou supposé, et les contrôles, **ratés compris**.

| La question | Ce que fait le calcul | Sa limite principale |
|---|---|---|
| **La Loire déborde** | L'eau monte heure par heure pour 19 situations : 13 épisodes réels, de 1977 à 2026, et 6 scénarios, dont un inspiré de la crue de 1910. Deux de ces scénarios sont repris avec une mer plus haute d'un mètre. | Un ordre de grandeur : la rocade noyée de février 2026 n'est pas retrouvée. |
| **Le pont de Cheviré ferme** | Le chemin le plus rapide avec et sans le pont, sur 6 200 km de rues. | Aucun bouchon. |
| **Une tempête passe** | Le vent de Ciaran et de Caetano, heure par heure, et les rues qu'un grand arbre public pourrait atteindre. | Ne dit ni quels arbres tomberont, ni combien. |
| **Une manifestation dégénère** | 50 000 personnes dans les vraies rues. Un mouvement de panique part, se propage, croise ceux qui n'ont rien vu. | La naissance d'une panique est supposée : nous n'en avons trouvé aucune mesure publiée. Aucune violence n'est simulée. |
| **Saint-Donatien brûle** | Le feu du 15 juin 2015 rejoué de 10 h à 18 h, d'après le récit d'un officier de pompiers et le vent mesuré. | La quantité d'eau a été réglée après coup : avec la valeur choisie d'avance, tout le grand toit brûle. Même réglé, le feu calculé finit trop tôt. |
| **Un immeuble se construit** | On pose un volume : l'ombre ajoutée et le soleil perdu sont calculés. | Vérifié sur douze immeubles isolés seulement. |
| **Rejouer une journée** | Huit journées de 2020 à 2024, dont le premier confinement : vélos, voitures garées, électricité, à côté d'un jour ordinaire. Des mesures, aucun modèle. | Pas les voitures qui roulent : nous n'avons trouvé aucun historique ouvert et réutilisable, heure par heure. |

Les six premières sont des simulations, la dernière rejoue des mesures. Aucune n'est une alerte officielle ni une prévision.

Un clic sur presque tout (bâtiment, banc, abri, arrêt, statue) ouvre une fiche : ce que c'est, d'où vient l'information, et ce qui est mesuré ou supposé.

## Le faire évoluer

Le jumeau est un projet personnel, sans budget et sans lien avec Nantes Métropole. Il avancera d'autant mieux qu'on sera plusieurs. **Pas besoin de coder pour aider.**

| Vous êtes… | Ce que vous pouvez faire | Par où entrer |
|---|---|---|
| **Habitant, association, école** | Signaler ce qui est faux : un banc, un nom, une rue refaite. Essayer sur votre téléphone. Compléter votre quartier dans [OpenStreetMap](https://www.openstreetmap.org), au profit de tous. | Dans la page : cliquer sur le lieu, puis **Demander une amélioration**, sans compte. Ou [ouvrir un ticket](https://github.com/alanent/eau-nantes-sud/issues/new?template=erreur-dans-la-ville.md), avec un compte GitHub gratuit. |
| **Agent d'une collectivité, d'un opérateur** | Ouvrir une donnée, ou dire où elle se trouve. Un seul quartier suffit pour commencer. | [Partager une donnée](https://github.com/alanent/eau-nantes-sud/issues/new?template=donnees-a-partager.md) |
| **Étudiant, chercheur** | Reprendre un calcul raté. Les critères, les résultats et le code sont là. | [Les chantiers](CONTRIBUTING.md#les-chantiers-ouverts) |
| **Développeur** | Une couche, une journée, une simulation de plus. La page est en JavaScript simple, rien à compiler. | [Le guide](CONTRIBUTING.md) |
| **Curieux** | Poser la prochaine question : « Et si… ? » | [Proposer une question](https://github.com/alanent/eau-nantes-sud/issues/new?template=idee-de-simulation.md) |

Les liens « Partager une donnée » et « Proposer une question » demandent aussi un compte GitHub, gratuit.

### Quelques chantiers qui attendent quelqu'un

- **Facile.** Faire tourner les contrôles automatiquement à chaque proposition de changement. Essayer la page sur de vrais téléphones. Rejouer une journée de plus.
- **Moyen.** Trouver le trajet le plus à l'ombre un jour de canicule. Repérer les trottoirs étroits et les pentes. Le soleil reçu par chaque toit. La hauteur permise par le plan d'urbanisme sous l'immeuble que l'on pose.
- **Difficile.** Les bouchons quand un pont ferme. Les rues que la crue coupe. De vraies façades. Une première visite plus légère : elle pèse environ 43 Mo.

**[→ Tous les chantiers, avec le fichier où commencer](CONTRIBUTING.md#les-chantiers-ouverts)**

### Bien vivre à Nantes

Cinq couches, en tête du menu « Couches ». Chacune sépare ce qui est mesuré de ce qui est calculé, et montre ses contrôles ratés.

- **La chaleur** : la température des surfaces l'après-midi et en fin de nuit, calculée ici et comparée au satellite ; ce n'est pas celle de l'air.
- **L'air** : les mesures des stations depuis 2000, et la carte calculée de 2025 de leur producteur.
- **La délinquance enregistrée** : les faits enregistrés par la police et la gendarmerie, par commune et par an, pas tous les faits commis.
- **Le moustique tigre** : l'année où l'ARS a classé chaque commune, et sept gestes dans un jardin dessiné.
- **L'eau de la Loire avant le robinet** : les analyses de l'eau brute aux trois prises, et une probabilité d'eau trouble à la Roche, à vérifier sur 2026.

→ [Où en est chaque sujet](docs/JUMEAU_BIEN_VIVRE.md), avec les critères [de la chaleur](tests/simulation/canicule.json) et [de l'eau](tests/simulation/bouchon.json)

### Les données qui changeraient tout

Certaines n'existent que dans les services. Chacune débloque quelque chose de précis :

| Donnée | Ce qu'elle permettrait |
|---|---|
| Plan topographique de voirie | La vraie forme des rues, et des largeurs de trottoir mesurées |
| Comptages de trafic par pont et par heure | Contrôler enfin un calcul de bouchons |
| Réseau d'eaux pluviales | Simuler un orage dans une rue |
| Fond de la Loire, de la Sèvre et de l'Erdre | De vraies vasières, des crues mieux calculées |
| Position des trams et des bus, voyageurs par jour | Des trams à leur vraie place, des journées rejouées avec les transports |
| Dates et lieux des chutes d'arbres | Mieux vérifier les rues signalées en cas de tempête |
| Températures relevées dans les rues de Nantes | Vérifier les îlots de chaleur là où l'on vit |
| Mesures continues de l'eau de la Loire (réseau SYVEL), dates de réduction du pompage | Suivre l'eau trouble heure par heure, et savoir quels jours elle a gêné les prises |

→ [La liste détaillée des données utiles, avec un message prêt à envoyer](docs/DEMANDES_NANTES_METROPOLE.md), et [la demande de comptages par pont](docs/DEMANDES_COMPTAGES.md)

## Les équipements publics

Le jumeau pose dans la ville les équipements que gèrent la métropole et les communes, un par un, à partir de relevés ouverts : ce qui éclaire, ce qui abrite, ce qui guide, ce qui fleurit.

![L'éclairage public à la tombée de la nuit](docs/img/jumeau_eclairage.jpg)

| | |
|---|---|
| ![Un carrefour de Rezé et ses passages piétons](docs/img/jumeau_passages.jpg) | ![Des abris de bus, leur voie réservée et une piste cyclable](docs/img/jumeau_abris.jpg) |
| **Passages piétons et trottoirs.** Environ 7 900 passages peints sur la chaussée, bande par bande ; le trottoir s'abaisse devant eux. | **Arrêts et abris.** 880 abris, 1 142 poteaux d'arrêt, les quais du tramway, les voies de bus et les pistes cyclables. |
| ![Les parterres fleuris du jardin du musée Dobrée](docs/img/jumeau_parterres.jpg) | ![Un square, ses bancs et ses jeux](docs/img/jumeau_squares.jpg) |
| **Parterres et jardins.** 323 massifs fleuris au contour relevé, des jardinières, 53 bassins et 555 escaliers. | **Squares et aires de jeux.** 3 858 bancs, 3 121 corbeilles, 89 jeux d'enfants et environ 170 terrains de sport, pistes et gradins. |

| Équipement | Dans la maquette | D'où vient la position |
|---|---|---|
| Lampadaires | 38 528, à leur hauteur, allumés la nuit | Nantes Métropole |
| Passages piétons | environ 7 900 | Nantes Métropole |
| Arceaux et abris à vélos | 6 155 arceaux, 119 abris | Nantes Métropole |
| Abris et poteaux d'arrêt | 880 abris, presque tous de voyageurs, et 1 142 poteaux | OpenStreetMap |
| Bancs et corbeilles | 3 858 et 3 121 | OpenStreetMap |
| Potelets | 2 192 | OpenStreetMap |
| Feux et panneaux | 700 feux, 2 541 panneaux | OpenStreetMap ; la place exacte des panneaux est supposée |
| Conteneurs de tri | 2 131 | OpenStreetMap |
| Bornes et bouches d'incendie | 635, dans le centre et sur l'île seulement | OpenStreetMap |
| Massifs fleuris | 323, dans le centre et sur l'île seulement | OpenStreetMap |
| Eau potable, fontaines, toilettes | 119, 41 et 34 | OpenStreetMap ; Nantes Métropole pour les toilettes |

**Ce qu'il faut savoir.** Les positions sont relevées, les formes sont des modèles types. Les plantes des parterres sont imaginées, et le contour des trottoirs est calculé, car aucun relevé public ne le donne. Un équipement absent des relevés manque aussi ici : ce n'est pas un inventaire complet.

La maquette montre aussi ce que le LiDAR a vu le jour du vol, comme les bateaux, les trains ou les grues de chantier, et des passants et des voitures imaginés pour l'échelle. Les objets les plus denses n'apparaissent qu'en rendu détaillé, et le téléphone en montre moins.

## Les travaux

### La ville mesurée

- **348 carrés de 500 m** (87 km²) : l'île de Nantes, le centre et les quartiers qui l'entourent, Pirmil, la butte Sainte-Anne, Rezé et Saint-Sébastien-sur-Loire en entier, puis les autres quartiers de Nantes (Zola, Procé, Longchamp, Petit-Port, Doulon, le Breil, Chantenay, le Pont-du-Cens, le Landreau, Nantes Sud, la Beaujoire et des quartiers du nord, de l'est et de l'ouest). Les 240 derniers carrés sont à un niveau plus léger, prévu pour toute la métropole. [→ note de reprise](docs/JUMEAU.md#étendre-à-la-métropole--note-de-reprise) Autour, la ville est en volumes simples.
- **124 759 bâtiments** dans la partie détaillée, dont environ 113 000 au toit reconstruit sur le nuage de points du LiDAR HD de l'IGN ; les autres, et toute la ville autour, sont des volumes simples. Les arbres sont relevés un par un, à leur place et à leur hauteur.
- **Environ 2 100 murs portent une vraie photo de rue**, relue une par une. C'est 2 à 3 % de la surface dans le centre et sur l'île, environ 1 % sur toute la partie détaillée : les autres façades sont composées, plausibles mais pas exactes.
- **Autour, les 24 communes de Nantes Métropole** en version légère : relief, photo aérienne, cours d'eau, environ 162 000 bâtiments en volumes simples, bois et quinze grands ponts. À regarder du ciel : de près, le sol y est flou. [→ ce qui est mesuré et supposé](docs/JUMEAU.md#la-métropole-entière)

### Les lieux redessinés

- **Environ 80 bâtiments et lieux** repris un à un dans Blender, aux volumes du LiDAR et aux façades souvent supposées : hôtel de ville, marché de Talensac, préfecture, Cité des Congrès, Lieu Unique, CHU, Hangar à bananes, stade Marcel-Saupin… En plus des grands monuments : château, cathédrale, Graslin, Machines de l'île, Maison Radieuse.
- **Vingt-cinq œuvres, statues et monuments** au dessin propre, simplifié, dont la fontaine de la place Royale, le miroir d'eau et Jeanne d'Arc à cheval.

### Le sol, quartier par quartier

Dans le centre, de la place Graslin au château, sur toute l'île de Nantes, au sud de Rezé, à Saint-Sébastien-sur-Loire et dans les autres quartiers de Nantes, la photo aérienne a laissé place à un sol dessiné : chaussées, trottoirs, dalles, pavés, pelouses, sur un terrain débarrassé de ses bosses. C'est fait sur les 87 km² de la partie détaillée ; autour, la photo reste. Ce travail ouvre aussi de nouvelles couches possibles : nature des revêtements, partage de la rue, largeur des trottoirs, pentes à pied, creux où l'eau s'arrête. [→ la suite prévue et ces couches](docs/JUMEAU.md#le-sol-redessiné)

### L'eau

Le jumeau rejoue les [calculs de crue](docs/EAU.md) faits auparavant sur Nantes Métropole : 80 711 bâtiments situés par rapport à l'eau, dans un carré de 9 km autour du centre, les plans de prévention, 48 niveaux de crue de la base nationale des repères, la pente de la Loire et le barrage de la Sèvre. Face à 19 traces de la crue de février 2026, le calcul est trop bas de 10 cm en moyenne, et de 48 cm au pire. [→ le détail et les limites](docs/JUMEAU.md#leau--crues-bâtiments-touchés-chemins-de-la-pluie)

### Pour tous les écrans

| Ordinateur | Téléphone |
|---|---|
| ![La page sur ordinateur, avec le panneau des couches](docs/img/jumeau_ordinateur.jpg) | <img src="docs/img/jumeau_telephone.jpg" alt="La page au téléphone" width="260"> |

Trois rendus au choix (économe, normal, détaillé). Le téléphone s'ouvre en rendu économe, et ses réglages tiennent dans un seul menu.

## Mesuré, dessiné, imaginé

C'est la règle du projet : **ce qui se mesure est mesuré ; ce qui est supposé est dit.** Le bouton « Sources » de la page donne la provenance et la date de chaque donnée.

- **Mesuré :** relief, volumes, toits, arbres, tabliers des ponts, place et silhouette des bateaux et des trains, le jour du vol (mars et avril 2024).
- **Dessiné :** la plupart des façades, les formes du mobilier, les statues.
- **Imaginé :** les intérieurs, sauf 126 lieux modelés de façon simplifiée d'après des photos de repère, et les passants.

> **Un outil pour comprendre, pas une étude réglementaire.** Les scénarios de crue ne remplacent ni les plans de prévention (PPRI) ni Vigicrues.

Ce qui reste imparfait est écrit aussi : [les limites du jumeau](docs/JUMEAU.md#ce-qui-reste-imparfait).

## Les autres pages : l'eau, de Nantes à Brest

Le projet a commencé par une question : jusqu'où monte l'eau, et où va-t-elle ? Ces travaux sont toujours en ligne : [Nantes Métropole](https://rezeau.web.app/nantes), [Redon](https://rezeau.web.app/redon/), [Quimper](https://rezeau.web.app/quimper/), [Quimperlé](https://rezeau.web.app/quimperle/), [Rennes](https://rezeau.web.app/rennes/) et [Brest](https://rezeau.web.app/brest/). **[→ L'étude sur l'eau, ses résultats et ses affiches](docs/EAU.md)**

## Le dépôt

```
app/             l'application : site/ est publié tel quel sur rezeau.web.app (le jumeau est dans site/jumeau/) ; scripts/ fabrique ses données
cartes/          jumeau/ : relief, toits, façades, ponts et monuments de la maquette ; et les affiches, vues en relief et films
telechargement/  les fonds : LiDAR, BD TOPO, photos de rue, OpenStreetMap
simulation/      les modèles d'eau
docs/            méthode, sources, études, journal, galerie
```

**Pour aller plus loin :** [la méthode du jumeau](docs/JUMEAU.md) · [les données en direct](docs/JUMEAU_DIRECT.md) · [l'étude sur l'eau](docs/EAU.md) · [toute la documentation](docs/README.md). Chaque dossier a aussi son README : [app](app/README.md) · [cartes](cartes/README.md) · [telechargement](telechargement/README.md) · [simulation](simulation/README.md).

## Le lancer chez soi

Toute la maquette est dans le dépôt : ni compte, ni clé, ni calcul préalable. Il faut Python 3, 4 Go de libre et Internet pour les données en direct.

```bash
git clone --depth 1 https://github.com/alanent/eau-nantes-sud.git
cd eau-nantes-sud
python3 app/scripts/serveur_local.py      # puis http://localhost:8766/jumeau/
```

Refaire la maquette demande les données brutes (plusieurs gigaoctets, non versionnées), Blender et `roofer` : [les étapes](docs/JUMEAU.md#refaire-la-maquette).

La vidéo et les images de cette page se refont avec [`filmer.mjs`](cartes/jumeau/filmer.mjs) et [`monter_film.sh`](cartes/jumeau/monter_film.sh) (sur Mac, avec Node, Chrome et `ffmpeg`). Pour le film : `film_court.py` (la trajectoire de la caméra et les plans), `teaser_nuage.py` (les points laser), `teaser_maree.json` (la marée mesurée), `teaser_qr.swift` (le QR code), `film_court_son.py` (la musique, calculée, et la voix de synthèse) et `film_court_montage.py`. Le nouveau film a les siens : `film_vivre.py`, `film_vivre_son.py` et `film_vivre_montage.py`. La marche à suivre est dans [docs/JUMEAU.md](docs/JUMEAU.md).

## Données et licence

Données ouvertes, notamment de l'IGN, de Nantes Métropole, de Naolib, de Hub'Eau, d'Open-Meteo, de Panoramax, de Wikidata et d'OpenStreetMap (© les contributeurs d'OpenStreetMap, ODbL). Le détail : le bouton « Sources » de la page et [le registre des 92 sources du jumeau](app/scripts/jumeau_sources.json) ; pour l'étude sur l'eau, [docs/SOURCES.md](docs/SOURCES.md). Le code est sous licence [MIT](LICENSE) ; textes, images et films sous CC BY 4.0, sauf la chronologie de Nantes (Wikipédia, CC BY-SA 4.0) ; les données d'origine restent sous la licence de leur producteur. Les rendus doivent citer l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap. L'histoire du travail : [docs/JOURNAL.md](docs/JOURNAL.md).
