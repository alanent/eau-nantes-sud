# Nantes, jumeau numérique 3D

**Un jumeau numérique est une copie d'une ville sur ordinateur, construite à partir de mesures réelles.** Celui-ci montre Nantes en trois dimensions, du ciel à la rue, et permet de lui poser des questions : jusqu'où monterait l'eau ? Quelles surfaces chauffent en été ? Que se passe-t-il si un pont ferme ?

### ▶ [Essayer dans le navigateur](https://rezeau.web.app/jumeau) · [Voir le film (1 min 46)](docs/video/jumeau_film.mp4) · [L'installer chez soi](#linstaller-en-trois-commandes)

[![Le centre de Nantes à la tombée de la nuit, dans le jumeau numérique](docs/img/jumeau_nuit.jpg)](https://rezeau.web.app/jumeau)

| 24 communes | Plus de 120 000 bâtiments | 38 couches | 99 sources |
|:---:|:---:|:---:|:---:|
| toute la métropole, vue du ciel | en détail, à Nantes, Rezé et Saint-Sébastien-sur-Loire | d'information à poser sur la ville | de données, citées dans la page avec leur date |

*Hébergement gratuit : quand le volume du mois est dépassé, la page ferme, parfois jusqu'au mois suivant. La version à installer n'a pas cette limite.*

**Projet personnel et indépendant.** Nantes Métropole ne l'a ni commandé, ni financé, ni validé. Il utilise des données ouvertes, les siennes et celles d'autres organismes publics.

## Les études sur l'eau, de Nantes à Brest

Le projet a commencé par une question : jusqu'où monte l'eau, et où va-t-elle ? Ces analyses sont rangées à part, dans une autre branche de ce dépôt.

### → [Ouvrir la branche des études sur l'eau](https://github.com/alanent/eau-nantes-sud/tree/etudes-villes-eau)

- **À Nantes, la hausse de la mer remonterait le fleuve.** Une mer plus haute d'un mètre donnerait environ 90 cm de plus à marée haute quand la Loire est basse, et encore 50 cm pendant une grosse crue. *Calculé, ordre de grandeur.* [L'estuaire](https://github.com/alanent/eau-nantes-sud/blob/etudes-villes-eau/docs/NANTES.md#3-le-modèle-1d-de-lestuaire-mer-1-m)
- **À Redon, neuf crues en vingt hivers**, toutes entre fin décembre et fin février, chacune après un mois très pluvieux. *Mesuré.* [Vingt ans de crues](https://github.com/alanent/eau-nantes-sud/blob/etudes-villes-eau/docs/CRUES_REDON.md)
- **À Redon encore, 50 cm de plus comptent beaucoup.** La crue de janvier 2025 est montée 51 cm plus haut que celle de février 2014. La surface sous l'eau augmente de 4 % seulement, mais le nombre de bâtiments touchés passe d'environ 200 à 570. *Calculé.*

La branche couvre aussi [Quimper, Quimperlé, Rennes et Brest](https://github.com/alanent/eau-nantes-sud/blob/etudes-villes-eau/docs/LIEUX.md), avec [les formules](https://github.com/alanent/eau-nantes-sud/blob/etudes-villes-eau/docs/FORMULES.md) et [les limites](https://github.com/alanent/eau-nantes-sud/blob/etudes-villes-eau/docs/NANTES.md#ce-que-ce-travail-ne-dit-pas).

## À quoi ça sert

Chaque information dit d'où elle vient. **Mesuré** : par un appareil. **Calculé** : à partir de mesures. **Simulé** : un scénario ou un dessin. **Déclaré** : inscrit dans un registre public.

| | |
|---|---|
| ![Une grande crue de la Loire dans le jumeau](docs/img/jumeau_crue.jpg) | ![Les bâtiments du centre colorés selon leur âge](docs/img/jumeau_epoque.jpg) |
| **Une grande crue.** Du jaune au rouge : de plus en plus d'eau au pied du bâtiment. | **L'âge des bâtiments.** Rouge foncé : avant 1850. Bleu pâle : depuis 2000. |

**Eau et risques**
- Voir jusqu'où monterait l'eau, heure par heure, et quels bâtiments elle toucherait. *Simulé, d'après l'IGN (relief), Hub'Eau (mesures publiques des rivières) et Météo-France.*
- Comparer avec les zones inondables officielles et 48 niveaux relevés lors de crues passées. *Déclaré : services de l'État (DDTM). Mesuré : base nationale des repères de crue.*
- Repérer où la pluie entre dans le sol et où elle ruisselle. *Calculé : IGN, lecture automatique de photos aériennes.*

**Mobilités**
- Suivre les trams, les bus, les bateaux et les trains. *Calculé, d'après les horaires et les retards annoncés : Naolib, SNCF.*
- Voir quels grands axes sont chargés. *Mesuré sur 889 axes : Nantes Métropole. Les voitures dessinées sont simulées.*

**Urbanisme et bâti**
- Lire l'âge et l'usage des bâtiments, le plan d'urbanisme, les prix de vente. *Déclaré : base nationale des bâtiments (CSTB), Nantes Métropole, ventes publiées par l'administration fiscale.*
- Poser un immeuble imaginaire et voir son ombre. *Calculé, d'après le relief mesuré par l'IGN.*

**Énergie**
- Repérer les bâtiments qui consomment beaucoup, et leur mode de chauffage. *Déclaré : diagnostics réunis par le CSTB.*
- Voir où passe le réseau de chauffage urbain, et ce qui se trouve à moins de 100 m. *Déclaré : Nantes Métropole. Certaines conduites sont peut-être seulement prévues.*

**Climat, santé et cadre de vie**
- Voir quelles surfaces chauffent le plus en été : toits, rues, arbres. Ce n'est pas la température de l'air. *Calculé ici, puis comparé aux mesures de satellites (USGS et NASA).*
- Suivre la qualité de l'air depuis 2000. *Mesuré par les stations d'Air Pays de la Loire.*
- Voir l'eau de la Loire avant son traitement. Ce n'est pas l'eau du robinet. *Mesuré : Hub'Eau.*
- Connaître l'année où l'agence régionale de santé a classé chaque commune pour le moustique tigre, et les faits de délinquance enregistrés par commune. *Déclaré.*

**Sécurité civile**
- Repérer les rues bordées de grands arbres avant un coup de vent. *Calculé : inventaire des arbres de Nantes Métropole, hauteurs mesurées par l'IGN.*
- Voir comment 50 000 personnes occupent de vraies rues. *Simulé.*

On peut aussi chercher une adresse, cliquer sur presque tout pour lire sa fiche, et entrer dans 126 lieux, dessinés de façon simplifiée.

## « Et si… ? » : faire un essai

| La question | Ce que l'on voit | Sa limite principale |
|---|---|---|
| **La Loire déborde** | 13 épisodes réels de pluie ou de crue, et 6 scénarios. Avec une crue inspirée de 1910 et de fortes pluies, environ 4 900 bâtiments seraient touchés, soit 1 sur 16 dans un carré de 9 km autour du centre. | Un ordre de grandeur. Le périphérique inondé en février 2026 n'est pas retrouvé. |
| **Le pont de Cheviré ferme** | Le détour le plus rapide. De Bouguenais à la zone commerciale Atlantis : 9 à 11 minutes par le pont, 24 à 29 sans lui. | Les embouteillages ne sont pas comptés. |
| **Une tempête passe** | Le vent mesuré pendant Ciaran (2023) et Caetano (2024), et les rues bordées de grands arbres. | Ne dit ni quels arbres tomberaient, ni combien. |
| **Une foule prend peur** (dans la page : « Une manifestation dégénère ») | 50 000 personnes dans les vraies rues, et les endroits où elles sont à l'étroit. | La naissance d'une panique est supposée. Aucune violence n'est simulée. |
| **Saint-Donatien brûle** | L'incendie accidentel du toit de la basilique, le 15 juin 2015, d'après le récit d'un officier de pompiers et le vent mesuré. | Même après réglage, le feu calculé s'arrête trop tôt. |
| **Un immeuble se construit** | L'ombre ajoutée et le soleil perdu autour. | Vérifié sur douze immeubles isolés seulement. |
| **Rejouer une journée** | Huit journées de 2020 à 2024, dont le premier confinement : vélos, parkings, électricité, face à un jour ordinaire. | Pas de trafic automobile : aucun historique ouvert et réutilisable trouvé. |

**Aucun de ces essais n'est une prévision ni une alerte officielle.** Ils ne remplacent ni les plans de prévention, ni Vigicrues, ni une étude.

## Ce qui est prouvé, et comment

Pour la chaleur et les essais « Et si… ? », ce qui compte comme une réussite est écrit et enregistré dans le dépôt avant le calcul. Les résultats sont publiés, bons ou mauvais. Seules les crues, calculées plus tôt, ont été comparées après coup.

| Le calcul | Comparé à | Résultat |
|---|---|---|
| **Chaleur des surfaces**, l'après-midi | cinq images satellite gardées à part | 1,2 à 1,3 °C d'écart typique, une fois retiré le décalage moyen (trop froid de 0,4 à 2,3 °C). Une méthode plus simple fait à peu près aussi bien. |
| **Rues exposées en tempête** | 21 rues où un arbre est tombé | 18 étaient signalées, soit 86 %, contre 56 % des rues de même longueur |
| **Ombre d'un immeuble** | douze vrais bâtiments | 86 % d'ombre commune pour le bâtiment du milieu ; 75 % étaient demandés |
| **Crue de février 2026** | 19 traces relevées sur place | 10 cm trop bas en moyenne, 48 cm au pire |

Un calcul qui manque son contrôle n'est pas affiché comme un résultat. C'est le cas des embouteillages quand un pont ferme, des rues coupées par une crue et de l'air des quartiers la nuit. La foule et l'incendie ont réussi une partie de leurs contrôles seulement : la page le dit, sous « Sur quoi ça repose ».

Pour vérifier : [les critères et les contrôles](tests/simulation/) · [les résultats des simulations](docs/JUMEAU_PHASE_B.md) · [la chaleur, l'air et l'eau](docs/JUMEAU_BIEN_VIVRE.md)

## Ce qui est mesuré, dessiné, imaginé

- **Mesuré :** le relief, les toits et les arbres, relevés au laser depuis un avion (LiDAR de l'IGN, mars et avril 2024).
- **Relevé, puis dessiné :** 38 008 lampadaires, les passages piétons, les bancs, les abris. Leur place vient d'inventaires publics et d'OpenStreetMap, leur forme est un modèle type.
- **Composé :** la plupart des façades. Une vraie photo couvre environ 1 % de leur surface.
- **Imaginé :** les passants, et l'intérieur des bâtiments ordinaires.

Nantes, Rezé et Saint-Sébastien-sur-Loire sont en détail. Les 21 autres communes sont en volumes simples, à regarder du ciel.

En savoir plus : [la ville en 3D](docs/VILLE.md) · [les équipements publics](docs/EQUIPEMENTS.md) · [la méthode complète](docs/JUMEAU.md) · [ses limites](docs/JUMEAU.md#ce-qui-reste-imparfait) · [les données en direct](docs/JUMEAU_DIRECT.md)

## Contribuer

- **Vous connaissez un lieu.** Signalez ce qui est faux : dans la page, cliquez dessus puis « Demander une amélioration », sans compte. Ou [ouvrez un ticket](https://github.com/alanent/eau-nantes-sud/issues/new?template=erreur-dans-la-ville.md).
- **Vous travaillez pour une collectivité ou un opérateur.** [Partagez une donnée](https://github.com/alanent/eau-nantes-sud/issues/new?template=donnees-a-partager.md), même sur un seul quartier.
- **Vous êtes étudiant, chercheur ou développeur.** Reprenez un calcul, ajoutez une couche : la page est en JavaScript simple, rien à compiler. [Le guide](CONTRIBUTING.md) · [Quinze chantiers pour commencer](CONTRIBUTING.md#les-chantiers-ouverts) · [Tout ce qui reste à faire](docs/JUMEAU_TRAVAUX.md)
- **Vous avez une question pour la ville.** [Proposez un « Et si… ? »](https://github.com/alanent/eau-nantes-sud/issues/new?template=idee-de-simulation.md)

Les tickets demandent un compte GitHub, gratuit.

### Les données qui changeraient tout

| Donnée | Ce qu'elle permettrait |
|---|---|
| Plan topographique des rues | La vraie forme des rues et la largeur mesurée des trottoirs |
| Trafic par pont et par heure | Contrôler un calcul d'embouteillages |
| Réseau d'eaux pluviales | Simuler un orage dans une rue |
| Fond de la Loire, de la Sèvre et de l'Erdre | Des crues mieux calculées |
| Position des trams et des bus, voyageurs par jour | Des trams à leur vraie place, des journées rejouées avec les transports |
| Dates et lieux des chutes d'arbres | Mieux vérifier les rues signalées en cas de tempête |
| Températures relevées dans les rues | Vérifier la chaleur là où l'on vit |
| Mesures continues de l'eau de la Loire (réseau SYVEL), dates de réduction du pompage | Suivre l'eau trouble heure par heure |

[La liste complète, avec un message prêt à envoyer](docs/DEMANDES_NANTES_METROPOLE.md) · [La demande de comptages routiers](docs/DEMANDES_COMPTAGES.md)

## L'installer en trois commandes

Ni compte, ni clé, ni calcul préalable. Il faut Git, Python 3, 4 Go de libre, et Internet pour les données en direct.

```bash
git clone --depth 1 https://github.com/alanent/eau-nantes-sud.git
cd eau-nantes-sud
python3 app/scripts/serveur_local.py      # puis ouvrir http://localhost:8766/jumeau/
```

Où trouver quoi : [app/](app/README.md), la page (`site/jumeau/`) et ses données · [cartes/](cartes/README.md), la maquette 3D et les films · [telechargement/](telechargement/README.md), les données d'origine · [simulation/](simulation/README.md), les modèles d'eau · [docs/](docs/README.md), la méthode et les études.

Refaire la maquette demande plusieurs gigaoctets de données et Blender : [les étapes](docs/JUMEAU.md#refaire-la-maquette).

## Sources et licences

Données ouvertes de l'IGN, de Nantes Métropole, de Naolib, de la SNCF, du CSTB, de l'INSEE, de Hub'Eau et Vigicrues, de Météo-France, d'Open-Meteo, d'Air Pays de la Loire, de Panoramax et d'autres producteurs ; © les contributeurs d'OpenStreetMap (ODbL). [Les 99 sources, une par une](app/scripts/jumeau_sources.json) · [celles des études sur l'eau](docs/SOURCES.md)

- **Code :** [MIT](LICENSE).
- **Textes, images et films :** CC BY 4.0, sauf la chronologie de Nantes (Wikipédia, CC BY-SA 4.0).
- **Données :** la licence de leur producteur. Une image tirée du jumeau doit citer l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap.
