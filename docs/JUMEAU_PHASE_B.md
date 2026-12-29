# Phase B du jumeau : simuler la ville

[← La maquette](JUMEAU.md)

Établi le 28 décembre 2026.

**Avancement, le 28 décembre au soir.** Lot 0 : robot réparé, textes corrigés, courriers prêts ; reste à constater une semaine de relevés sans trou. Lot 1 : en ligne en v93, « minimum, sans bouchons » ; reste l'essai sur un vrai téléphone, prévu avant la mise en ligne et reporté juste après. Lots 2 et 3 (bouchons, rues noyées) : calculés, contrôles ratés, non publiés. Lot 4 (immeuble) : contrôles passés, en ligne en v94. Lot 5 (tempête), le 29 décembre : fait avec les heures mesurées et les rues bordées de grands arbres ; la carte des toits exposés a raté son contrôle, elle n'est pas montrée. Mise en ligne à partir du 2 janvier 2027 (quota Firebase). Le détail est dans [JUMEAU.md](JUMEAU.md). Le reste est un plan.

**Comment lire les chiffres.**
- « Vérifié » : relu dans les fichiers du projet.
- « Essai » : calcul fait pendant la préparation, sur le réseau de rues actuel, qui a des défauts connus.
- « Lu » : page web ou document ouvert. « Extrait » : vu seulement dans un résultat de recherche.
- Les efforts, les poids à venir et les délais sont des **estimations**.

## 1. But

1. Répondre à des questions « Et si… ? » sur Nantes : pont fermé, crue, tempête, incendie, cortège, chantier.
2. Relier les phénomènes : une tempête ferme le pont de Cheviré, le trafic se reporte, l'accès aux soins s'allonge.
3. Dire pour chaque résultat ce qui est mesuré, calculé ou supposé, et le comparer à un fait réel quand il en existe un.

## 2. Ce qui existe déjà

| Brique | État | Fichiers |
|---|---|---|
| Crues | 19 situations, une image par heure (toutes les 3 h pour la mousson), hauteur d'eau au pied de 80 711 bâtiments. Le jumeau relit des résultats, il ne calcule pas. | `app/site/jumeau/couches/crues.json`, `crue_*.bin`, `couches.js` ; calcul dans `app/site/nantes.html` et `simulation/nantes/inondation.py` |
| Réseau de rues | 46 045 tronçons, 36 886 carrefours, sens, vitesses, largeurs. Tous les ponts routiers de la Loire y sont. | `circulation/reseau.bin`, `app/scripts/jumeau_circulation.py` |
| Trafic affiché | 889 axes et 42 stations de voies rapides en direct, trafic moyen publié sur 370 km. Le reste est supposé. | `circulation.js` (`pointe`, `trafficDe`) |
| Trams, bus, trains | 96 lignes et 38 725 voyages de tram et de bus, chacun avec ses arrêts ; horaires des trains | `circulation/horaires.bin`, `trains.bin` |
| Bâtiments | hauteur, usage, année, matériaux, habitants estimés | `couches/batiments.bin`, `foncier.bin` |
| Relief et arbres | sol et toits au pas de 50 cm, 367 669 arbres mesurés au LiDAR | `data/jumeau/ile/`, `tuiles/*/arbres.json` |
| Soleil et outils | ombre du soleil réel, outil Mesurer, lien partageable | `scene.js`, `mesure.js` |

**Ce qui manque.**
- **Aucun report de trafic.** À chaque carrefour, une voiture tire sa rue au hasard selon le débit (`circulation.js:259`). Fermer Cheviré ne chargerait donc aucun autre pont.
- **Deux horloges séparées.** La crue a son temps (`CR.k`, `couches.js:85`), le reste de la page a le sien (`fil.t`, `scene.js:208`).
- **Aucun calcul de vent ni de feu.** Le vent ne sert qu'à l'image.
- **Aucun dossier de tests.**

**Défauts à corriger avant de calculer.**

| Défaut | Effet |
|---|---|
| 4 412 tronçons (324 km) ont une vitesse nulle. Beaucoup traversent un « bâtiment » de la maquette (`jumeau_circulation.py:329-330`). | Trajets faux. Essai : les rouvrir ramène centre vers Rezé de 17,9 à 11,9 min. |
| Une chaussée de Cheviré (tronçon 2046) n'a pas de trafic moyen. | Trafic environ trois fois trop faible dans ce sens |
| Environ 2 000 km de petites rues manquent hors des carrés détaillés. | Suffisant pour Cheviré, insuffisant pour dire « quartier isolé » en périphérie |
| Les bacs de Loire sont absents du réseau. | Ils servent de solution de repli à l'ouest |
| La page dit la crue « calée sur des niveaux mesurés » (`jumeau_couches.py:656`). La documentation dit le contraire (`NANTES.md:116`). | Texte à corriger |

## 3. Le moteur commun

**Idée.** Chaque phénomène écrit ses effets dans un même état de la ville. L'affichage et les autres phénomènes lisent cet état. Une rue fermée par l'eau, par un arbre ou par un cortège suit donc le même chemin.

```
  SCÉNARIO (petit fichier : quoi, où, de quand à quand, hypothèses)
        |
        v
  HORLOGE UNIQUE  (mode Direct ou mode Simulation, jamais les deux)
        |
        v
  CAUSES :  eau | vent | feu et fumée | chantier | cortège | panne
        |
        v
  ÉTAT DE LA VILLE
     rues        ouverte, ralentie, fermée, et pourquoi
     bâtiments   dans l'eau, exposé, caché, ajouté
     lignes      servie, coupée
     lieux       joignable, minutes en plus
        |
        v
  EFFETS :  détours --> reports de trafic --> accès aux soins
        |
        v
  ÉCRAN :  carte Sans / Avec / Différence, quatre chiffres,
           « D'où vient ce chiffre », « Ce que le modèle rate »
```

**Règles de construction.**
- **Un seul code de calcul**, en JavaScript sans affichage. Il tourne sur le Mac pour préparer les résultats publiés, et dans la page pour les réglages libres. Python garde la préparation des données et le calage.
- **Les causes se cumulent.** Une rue fermée par l'eau et par un arbre ne rouvre que lorsque les deux ont cessé. Un clic répond à « Pourquoi cette rue est-elle fermée ? ».
- **Même scénario, même résultat.** Le hasard part toujours du même nombre. Chaque résultat porte la version du modèle ; s'il est périmé, la page le dit.
- **Calcul hors de l'affichage**, dans une tâche de fond du navigateur (« Worker »), pour ne pas figer la page.
- **Téléphone :** résultats préparés d'avance, tant qu'un essai sur un vrai appareil n'a pas été fait.
- **Rien n'est chargé** tant que « Et si… ? » n'est pas ouvert.
- **Le moteur grandit avec les besoins.** On écrit d'abord ce que Cheviré utilise. La forme commune est fixée quand la crue s'y ajoute. Pas de grand cadre vide.

**Où brancher.** `trafficDe` et `permis` dans `circulation.js` (lignes 212 et 209) décident du débit et du droit de passer. Un scénario consulté en premier dans ces deux fonctions suffit à changer les voitures affichées.

**Poids visé :** moins de 1 Mo par scénario ouvert, quelques dizaines de Mo au total. Le site pèse 1,8 Go sur le disque. Le quota de 10 Go, anciennes versions comprises, a déjà bloqué deux mises en ligne : les publications restent groupées.

## 4. Les scénarios

**Efforts.** Ce sont des heures de travail dans Claude Code, contrôles et mise en ligne compris. Repère : le 28 décembre, douze versions (v79 à v90) sont parties entre 5 h 39 et 17 h 58. Ces lots étaient surtout du dessin ; le calage d'un modèle est moins prévisible. Ne sont pas comptés : l'attente des réponses aux courriers, les longs calculs du Mac et tes relectures.

| Ordre | Question | Modèle | Vérifié contre quoi | Reste supposé | Effort estimé |
|---|---|---|---|---|---|
| **1. Cheviré fermé, détours** | Combien de minutes en plus, sans bouchons ? | Itinéraire de durée minimale, avec et sans le pont | Dix trajets types relus un à un | Retard aux carrefours | 5 à 8 h, moteur de départ compris |
| **2. Cheviré fermé, reports** | Quels ponts et quels axes saturent ? | Les trajets se répartissent jusqu'à ce qu'aucun conducteur ne gagne à changer de route ; le temps monte avec la charge | Fermeture du 28 juillet au 1er août 2025 ; un cinquième des comptages mis de côté | Capacités, transit, camions, trajets annulés | 6 à 10 h |
| **3. Crue et circulation** | Quelles rues sont coupées, quand, et quels soins deviennent difficiles d'accès ? | Hauteur d'eau moins altitude de la rue au LiDAR, puis modèles 1 et 2 | Périphérique nord coupé à partir du 11 février 2026 ; 19 marques de crue de février 2026 | Seuils « ralentie » et « coupée », eaux pluviales | 6 à 10 h, essai Erdre et Gesvres compris |
| **4. Construction et chantier** | Quelle ombre, quelle hauteur permise, quelle gêne pendant les travaux ? | Volume posé au clic, heures de soleil avec et sans, cinq phases de chantier | Immeuble existant recréé : son ombre comparée à l'originale | Habitants, voitures, durée des phases | 5 à 8 h |
| **5. Tempête (« ouragan »)** | Quels ponts ferment, combien d'arbres peuvent tomber, quels toits sont exposés ? | Vent selon la hauteur, exposition selon 12 directions, chutes en probabilité, puis modèle 2 | Ciaran : 106 km/h, 63 arbres du domaine public, Cheviré fermé de 22 h à 9 h | Courbe de chute ; tout ce qui dépasse 133 km/h, la plus forte rafale depuis 1981 | 4 à 6 h |
| | **Arrêt et bilan avec toi** | | | | |
| **6. Incendie et nuage** | Jusqu'où va la chaleur ? Où part la fumée ? Que ferme-t-on ? | Flamme et rayonnement, seuils de 3, 5 et 8 kW/m² ; montée puis dispersion de la fumée | Nuage d'engrais du 29 octobre 1987, pour la forme et le trajet ; études d'entrepôt publiques, pour la chaleur | Puissance du feu, durée, contenu. « Sans pompiers ». | 5 à 8 h |
| **7. Manifestation et grand évènement** | Quand passe le cortège ? Quelles lignes s'arrêtent ? Quand la rue rouvre-t-elle ? | Parcours tracé sur les rues, vitesse selon la densité, fermetures glissantes | Contrôle faible : 11 février 2023, 4 km pour 20 000 à 70 000 personnes selon la source | Effectif (choisi), largeur utile | 3 à 5 h |
| **8. Continuité de la ville** (troubles urbains) | Si des rues ferment et que les transports s'arrêtent, qui perd l'accès à quoi ? | Fermetures choisies, modèles 1 et 7 | Aucun contrôle : c'est un décompte de dessertes | Périmètre et durée | 2 à 3 h |
| **9. Canicule** | Quel trajet est à l'ombre ? Où manque-t-il un lieu frais ? | Ombre heure par heure, chemin piéton qui la préfère | Ombre contrôlable ; chaleur ressentie non contrôlable avec nos données | Passage de l'ombre au ressenti | 3 à 4 h |
| **10. Coupure d'électricité** | Que perd-on dans la zone que je dessine ? | Zone tracée à la main, pas une carte du réseau | Aucun épisode documenté trouvé | La zone entière : c'est une illustration | 1 à 2 h |
| **11. Orage de rue, digue de la Divatte** | Ma rue sous une heure d'orage ? Et si la digue cédait ? | Calcul d'eau à 5 m par quartier ; brèche de lieu et de largeur choisis | Bilan d'eau et cas d'école. Rien de local pour la brèche. | Avaloirs, crête de la digue, brèche | 6 à 10 h |

**Total estimé :** 27 à 44 h jusqu'au bilan, lot 0 compris. 20 à 32 h de plus pour la suite.

**Sur le mot « ouragan ».** Nantes n'a pas de cyclones tropicaux. La page proposera Ciaran, puis une tempête de 133 km/h (la plus forte rafale de la station de Bouguenais depuis 1981, le 3 février 1990), puis 156 km/h, mesurés à Brest pendant Ciaran. Corrigé le 29 décembre : 133 km/h n'est pas un record absolu. Les relevés donnent 180 km/h en 1950 et 173 km/h en 1960, donc jamais « jamais mesuré ici ».

**Écartés :** nombre de blessés, toxicité des fumées, dégâts bâtiment par bâtiment, prévision d'émeutes. **Plus tard, non chiffrés :** feu de landes, neige, mode exercice et jeu sérieux.

## 5. Premier scénario : le pont de Cheviré fermé

**Pourquoi lui.** Tu l'as demandé. Il a un précédent réel : le pont a été fermé dans les deux sens du 28 juillet au 1er août 2025. Et sa mécanique, « des rues ferment de telle heure à telle heure », sert à presque tous les autres scénarios.

### Étapes

1. **Réparer le réseau, à part de l'affichage.** Rouvrir les rues fermées à tort, remettre les souterrains et les bacs, reprendre les voies et vitesses d'OpenStreetMap (déjà dans `data/osm/rues.json`), corriger la seconde chaussée du pont. Donner à chaque tronçon une clé stable, car les numéros changent à chaque refonte.
2. **Dater le réseau.** Fin juillet 2025, le pont Anne-de-Bretagne n'était ouvert que du sud vers le nord. Aujourd'hui, son état est à vérifier.
3. **Calculer les détours**, avec un retard aux carrefours. Relire dix trajets types.
4. **Publier la première version :** « minimum, sans bouchons ».
5. **Construire la demande** (qui va d'où à où) :
   - enquête déplacements de 2015, regroupée en quelques dizaines de secteurs ;
   - recalée sur les totaux de 2025, puis sur les comptages ;
   - transit, camions et trafic d'été ajoutés à part, car l'enquête ne les contient pas.
6. **Calculer les reports.** Le calcul s'arrête sur un critère de précision, pas après un nombre fixe de tours. Seule la différence avec et sans pont est appliquée aux débits affichés.
7. **Comparer à juillet 2025, puis décider de publier ou non.**

### Contrôle, écrit avant le calcul

« Bellevue sature » ne prouve rien. Essai : une demande tirée au hasard, sans aucune donnée, fait déjà passer la part de Bellevue de 7 à 13 %. Le modèle devra donc faire mieux que ce modèle naïf, sur ces points :

| À retrouver | Source |
|---|---|
| Une file entre les portes d'Anjou et d'Orvault, dans le sens extérieur, vers 17 h (5 km le 28 juillet) | Ouest-France, lu |
| Une file sur l'A11 à La Chapelle-sur-Erdre (4 km) | Ouest-France, lu |
| Bellevue et Beaujoire denses ; Audibert, Anne-de-Bretagne et 50-Otages chargés | Ouest-France et ICI, lus |
| L'ordre des ponts qui reçoivent le report | À obtenir de la DIR Ouest et de la métropole |
| Au moins un axe qui ne sature pas, choisi d'avance | À fixer avant le calcul |
| Un écart publié sur le cinquième des comptages mis de côté | Comptages du projet |

**Règle d'arrêt.** Si le modèle ne fait pas mieux que le modèle naïf, on garde les détours à vide, on ne publie pas les bouchons, et la page le dit.

**Limite connue.** Ce type de calcul dit quels axes saturent. Il ne donne ni la longueur des files ni l'heure du retour à la normale. Ces deux chiffres ne seront pas affichés.

### Ce qu'on verra à l'écran

- Un bouton **« Et si… ? »**, puis la carte « Le pont de Cheviré est fermé ».
- Trois réglages : jour et heure ; un sens, les deux, ou poids lourds seulement ; part de trajets annulés, de 0 à 33 %.
- Trois vues : *Sans*, *Avec*, *Différence*. La différence s'ouvre en premier : rouge si c'est pire, bleu si c'est mieux, gris si l'écart est plus petit que l'erreur du modèle.
- Quatre chiffres au plus, en fourchette, entre des lieux nommés. Exemple de forme : « Bouguenais vers Atlantis : environ 16 à 18 min de plus, sans bouchons ». Ces valeurs viennent de deux essais sur le réseau non réparé : elles seront refaites.
- Un encadré **« Ce que le modèle rate »**.
- Un lien et une image à partager, sans adresse personnelle.

**Page légère.** La première visite de la maquette pèse environ 43 Mo, pour 360 Mo gratuits par jour : environ 8 visites. Le lien partagé ouvrira donc une carte simple de 1 à 2 Mo (objectif), qui se suffit à elle-même. La 3D reste un choix.

## 6. Les lots, chacun publiable

| Lot | Ce qui est en ligne à la fin | Condition pour publier | Effort estimé |
|---|---|---|---|
| **0. Préparer** | Texte de la crue corrigé, robot de mémoire régulier, deux courriers prêts | Une semaine de relevés sans trou de plus de deux heures | 1 à 2 h |
| **1. Cheviré, détours** | « Et si… ? », bandeau, page légère, trajets avec et sans pont | Aucun trajet type anormal ; essai sur un vrai téléphone | 5 à 8 h |
| **2. Cheviré, reports** | Axes chargés, comparaison avec juillet 2025 | Mieux que le modèle naïf | 6 à 10 h |
| **3. Crue et circulation** | Rues coupées heure par heure, accès aux soins | L'essai Erdre et Gesvres décide de la forme (voir dessous) | 6 à 10 h |
| **4. Construction** | Poser un immeuble, voir son ombre, suivre un chantier | Ombre recréée conforme à l'originale | 5 à 8 h |
| **5. Tempête** | Ciaran rejouée, puis tempête, pont fermé et report | Total d'arbres donné en fourchette, jamais un arbre désigné | 4 à 6 h |
| **Bilan** | Cheviré, crue, construction et tempête forment déjà un ensemble | Décider de la suite | |
| **6 à 11** | Incendie, cortège, continuité, canicule, panne, orage et digue | Un contrôle, ou la mention « non vérifié » | 20 à 32 h |

Le lot 4 dépend peu du trafic : il peut avancer en parallèle dès la fin du lot 1. Seule la rue neutralisée par le chantier attend le lot 2.

**Le lot 0 est urgent.** Le robot ne garde que trois jours. Au 28 décembre, il n'y a que 15 relevés en trois jours, un seul avec la rocade, car GitHub saute des passages. Il faut un déclenchement régulier et gratuit, puis un résumé par heure gardé longtemps. Deux pistes, non testées : le Mac quand il est allumé, ou un passage GitHub plus long qui fait plusieurs relevés.

**Lot 3, le point délicat.** En février 2026, le périphérique nord a été noyé pendant environ deux semaines. Notre calcul ne le montre pas.
- Le calcul commence le 14 février, après le début de la coupure, et n'injecte pas le débit du Gesvres.
- Le point bas de la route est à 5,1 m, l'Erdre normale à 4,48 m. Un refoulement de l'Erdre est plausible, mais non prouvé.
- Donc : un essai court sur un petit secteur, avec l'Erdre et le Gesvres, avant tout recalcul général. S'il échoue, la coupure sera posée à la main et écrite « observée, non calculée ».
- La date de réouverture ne servira pas de critère : elle dépend aussi du pompage et du nettoyage.
- Pour le reste, le croisement se fait avec l'altitude de la rue, pas celle de la case de 30 m. Sinon l'« hiver classique » couperait 17,7 km de voies au lieu de 3,4 (essai).

### Bilan du lot 2, le 28 décembre 2026 : les bouchons ne sont pas publiés

Critères : `tests/simulation/juillet2025.json`, enregistrés dans l'historique avant tout calcul de la fermeture (`9b7a499`), modèle figé ensuite (`e97e7c0`). Demande : enquête déplacements 2015. Moteur : `reports.js`, `simulation_trafic.mjs`.

**Chaque passage sur les comptages mis de côté**

| Passage | Sections | GEH médian | À moins de 25 % | Corrélation |
|---|---|---|---|---|
| 1er modèle (rocade à trois voies, bretelles fausses) | 23 | 9,9 | 39 % | 0,895 |
| 1er modèle au hasard | 23 | 13,2 | 22 % | 0,918 |
| Modèle corrigé, portes encore fausses | 21 | 8,3 | 38 % | 0,924 |
| **Modèle figé** | 21 | 8,8 | 48 % | 0,944 |
| Mélange (mêmes départs et arrivées, appariés au hasard) | 21 | 14,4 | 14 % | 0,945 |
| Hasard | 21 | 15,0 | 19 % | 0,922 |
| Copie de la section comptée voisine | 21 | 8,0 | 52 % | 0,943 |

Le cinquième mis de côté a changé entre les deux premières lignes et les suivantes. Ces sections avaient déjà servi au premier calage : elles ne sont pas neuves.

**Les faits de juillet 2025** (essai d'été, 17 h à 18 h)

| | Modèle | Mélange | Hasard |
|---|---|---|---|
| Rocade nord-est | retrouvé (charge 0,96 à 1,17 ; 7,4 à 11,1 km au-dessus de 0,9) | manqué | manqué |
| A11 | retrouvé (0,63 à 0,80) | retrouvé | retrouvé |
| Bellevue | retrouvé (premier, + 3 509 véhicules par heure) | retrouvé | retrouvé |
| Audibert et Anne-de-Bretagne | retrouvé (+ 48 % et + 36 %) | retrouvé | retrouvé |
| Témoin N249 | passé | passé | passé |
| Témoin rocade, pont ouvert : moins de 20 % au-dessus de 0,9 | **raté : 59 %** | raté | raté |

**Décision.** La règle n'est pas remplie : corrélation plus faible d'un millième que le mélange, et témoin de la rocade raté. Trois faits sur quatre sont retrouvés aussi par le hasard : seul le nord-est prouve quelque chose. La page garde les détours sans bouchon.

**Pour reprendre, à partir de la mi-janvier 2027 :** relevés de pointe hors vacances (robot `memoire.yml`), puis revoir le débit de pointe et les capacités de la rocade. Trop de trafic y est mis au nord-ouest (environ 1,4 fois le comptage), trop peu sur les petites départementales. Un nouveau contrôle devra être écrit avant ce calcul. La section D178|3830 est écartée du calage (comptage incohérent avec ses voisines).

### Lot 4, le 28 décembre 2026 : l'ombre d'un immeuble posé

Critères : `tests/simulation/immeuble.json`, enregistrés avant le calcul (`86fbdc1`, puis `7cbe796` pour le second essai de lecture). Douze bâtiments tirés au sort parmi 325 sont retirés du relevé, puis remplacés par un simple volume.

| Critère | Exigé | Résultat |
|---|---|---|
| Heures de soleil égales, à 15 min près, à la couche déjà en ligne | 95 % des points | 99,5 %, passé |
| Ombre commune avec le vrai bâtiment, médiane | 75 % | 86 %, passé |
| Bâtiments dont l'ombre commune atteint 60 % | 10 sur 12 | 10 sur 12, passé de justesse |
| Surface qui perd plus d'une heure, écart médian | 20 % | 8 %, passé |
| Mieux qu'un volume toujours haut de 12 m | oui | 68 % et 24 % pour ce témoin, passé |
| Relief lu dans les dessins de la maquette (premier essai) | 4 sur 5 | **1 sur 5, raté** : la maquette a moins d'arbres que le relevé |
| Relief lu dans le relevé découpé (second essai) | 4 sur 5 et 10 sur 12 | 5 sur 5 et 12 sur 12, passé |

Le second essai prouve que le découpage ne perd rien. Il ne prouve pas plus : il lit le même relevé que la référence.

Pires écarts, dits dans la page : 53 % d'ombre commune, 35 % d'écart de surface ; neuf bâtiments sur douze sont à moins de 20 %. Les douze témoins sont isolés et presque rectangulaires (325 bâtiments sur 3 145 de même usage et de même taille) : rien n'est prouvé pour un immeuble mitoyen ou en L.

Corrigé après la relecture (version 2 du calcul) : un côté impair comptait un mètre de trop. Contrôles refaits en entier : mêmes résultats.

Sans contrôle, et dit dans la page : durée et phases du chantier, logements, camions. Pas fait : la rue neutralisée par le chantier, qui attend le modèle de bouchons.

### Lot 3, premier essai, le 28 décembre 2026 : grille de 30 m et altitude de la rue, abandonné

Critères : `tests/simulation/fevrier2026.json`, enregistrés avant le calcul (`123d659`). Calcul : `jumeau_crues_rues.py calcul`, 19 crues.

| Critère | Résultat |
|---|---|
| Trentemoult : 3 voies sur 4 sous 15 cm | **raté, 0 sur 4**. L'attente était mauvaise : les laisses montrent que l'eau est restée au ras du quai (4,86 à 4,88 m pour une chaussée à 4,94 à 5,18 m). L'arrêté était une précaution |
| Quai André-Morice | non contrôlable par le nom : la voie sur berge n'est pas nommée dans la BD TOPO |
| Laisses : 80 % de bonnes réponses | **raté, 13 sur 18**, en prenant le point le plus mouillé de chaque rue. Au point exact de la laisse : 16 sur 18, mais une réponse « jamais d'eau » ferait autant. Les deux rues vraiment noyées sont manquées |
| Rocade sans autre coupure | **raté** : 4 petits ponts non signalés par la BD TOPO, 2 tronçons noyés à tort au nord de Bellevue |
| Ordre des crues, rues exclues | passés (4 % d'exclues) |

Le premier affichage de ce contrôle donnait 12 sur 12 : il lisait les coordonnées des laisses à l'envers. Corrigé, sans toucher aux critères.

### Lot 3, second essai, le 28 décembre 2026 : le niveau de Loire qui atteint chaque rue, non publié

Critères : même fichier, partie `second_essai`, enregistrés avant le calcul (`61f7ad2`). L'eau part de la Loire et avance sur le relief à 2 m en passant par-dessus quais et digues (`jumeau_crues_rues.py seuils`, puis `controle2`).

| Critère | Exigé | Résultat |
|---|---|---|
| Carte officielle (PPRI Loire aval, 6 362 points de rue inondables) : points retrouvés | 80 % | **73,6 %, raté** |
| Points mouillés qui sont dans la carte | 80 % | 84,0 %, passé |
| Même classe, plus ou moins de 1 m | 75 % | 89,8 %, passé |
| Février 2026 : les deux rues vraiment noyées | 2 sur 2 | **0 sur 2, raté** |
| Février 2026 : rues à sec mouillées à tort | 2 sur 16 au plus | 0, passé |
| Rocade sans eau à 4,97 m | aucun tronçon | **raté** : trois tronçons au nord de Bellevue, jusqu'à 2,25 m au point le plus bas |

Pour comparer, sur la carte officielle : la méthode sans digues retrouve 90,6 % des points, mais 71,0 % seulement de ses points mouillés sont dans la carte ; la grille de 30 m du scénario 1910 en retrouve 97,4 %, avec 20,2 % seulement de justes.

**Ce que les manques disent.** 1 081 des 1 677 points manqués sont assez bas, mais le calcul n'y trouve pas de passage pour l'eau (quartier Dalby, Olivettes, Baco). Causes possibles, non vérifiées : l'eau y arrive par les égouts ou par des ouvrages absents du relief, ou la carte officielle ne compte pas sur les digues.

**Décision.** Règle appliquée : aucune rue coupée affichée, pas de troisième méthode dans la foulée. Suite possible : ne plus calculer l'étendue de l'eau, et croiser les rues avec les **cartes officielles** (PPRI déjà là ; cartes du TRI de Nantes : crue fréquente, moyenne et extrême, archive Géorisques de 86,5 Mo à télécharger avec accord). On saurait quelles rues, mais pas à quelle heure. La coupure du périphérique par le Gesvres resterait posée à la main, « observée, non calculée ».

### Lot 5, le 29 décembre 2026 : la tempête

Critères enregistrés avant le calcul : `tests/simulation/tempete.json` (commit 7e2a973). Script : `app/scripts/jumeau_tempete.py`.

| Contrôle | Exigé | Obtenu | Suite |
|---|---|---|---|
| Géométrie de l'abri, relief inventé | 0,3° d'écart | 0,306°, puis 0,155° avec un pas plus fin | Passé au second essai |
| Abri comparé au vent mesuré à la station | accord d'au moins +0,5 | −0,57 | **Raté** : la carte des toits et arbres exposés n'est pas montrée |
| Hauteur des arbres, relevé contre inventaire | 60 % à 3 m près | 80 % de 52 968 arbres | Passé |
| Rues où une source situe une chute d'arbre | 65 % signalées, 20 points au-dessus des autres rues | 18 sur 21 (86 %), contre 31 % en général ; 11 sur 14 quand la chute sur la voie est confirmée | Passé : les rues sont colorées |

- **Réserve sur les rues.** Parmi des rues de même longueur, 56 % sont signalées. L'avance est donc de 30 points, pas de 55. On vérifie la rue, pas l'endroit : dans 9 rues sur 18, moins de la moitié de la longueur est colorée. Rien ne prouve que la direction du vent compte. La presse retient les arbres qui ont gêné quelqu'un.
- **Définition changée en route.** Après l'échec de la station, les rues n'utilisent plus l'abri du vent, seulement la hauteur et la distance des arbres publics. Changement écrit avant de lire les lieux de chute. Après relecture, la lecture des hauteurs a été corrigée (bords de toit, petits arbres) : les résultats d'avant et d'après sont dans le fichier des critères.
- **Pas fait, par choix.** Aucun nombre d'arbres tombés, de toits abîmés ou de vent dans les rues : aucune formule publiée ne vaut pour des arbres de ville européens.
- **À reprendre.** Les lieux de chute viennent surtout d'extraits de presse. Le registre de Nantes Métropole (chutes datées et situées) permettrait un vrai contrôle.

### Lot 7, le 29 décembre 2026 : le cortège et les barrages

Demandé par l'utilisateur le 29 décembre : une foule selon la théorie des foules, et des CRS que l'on ajoute et déplace pour que la tête n'entre pas dans le centre. Critères enregistrés avant le calcul : `tests/simulation/foule.json` (commit 8f822c9). Contrôles : `node tests/simulation/foule.mjs V3` (ou V1, V2, V4, G1, R1, R2, E, A, B, C).

| Contrôle | Exigé | Obtenu | Suite |
|---|---|---|---|
| Personne ne disparaît, personne dans un mur | toujours | toujours, sur une heure | Passé |
| Vitesse selon la densité (Weidmann) | 15 % | 1 % | Passé |
| Passage étroit de 2 à 8 m | 0,9 à 2,0 personnes par mètre et par seconde | 0,95 à 1,67 | Passé, après un réglage : le passage de 2 m était trop lent |
| Même rue tournée de 30 et 45 degrés | 10 % | 4 % | Passé |
| Cinq tirages au hasard, trois scénarios | 5 %, même issue | 2,3 % au plus, même issue | Passé |
| Largeur du cours des 50-Otages | 55 à 75 m (encyclopédie) | 52 m | **Raté.** Second critère, écrit avant la mesure : nos façades sont à 1 m de celles du LiDAR. Passé |
| Durée, 5 décembre 2019 | 55 min, à 25 % près | 41 min | **Raté**, montré dans la page : l'allure vient d'un autre défilé, plus rapide |
| Longueur du cortège, 2023 | 12 à 22 personnes par mètre | 11,95 avec 20 000 personnes ; 16,5 avec 30 000 | **Raté de peu**, montré dans la page |
| Réaction d'un cortège devant un barrage | aucune mesure publiée | – | Non vérifié, écrit dans la page |

- **Ce que le calcul fait.** Chaque personne suit le chemin le plus rapide qu'elle connaît (Hughes 2002), à la vitesse que la densité permet. Un barrage est connu de tous quand cinq personnes l'ont vu à moins de 25 m pendant 20 secondes.
- **Relecture.** Trois relecteurs, trois contre-vérifications : 30 constats environ, corrigés. Les plus graves : départ perdu si l'on lançait trop tôt, « le cortège est arrivé » affiché alors que des gens étaient bloqués, alerte qui clignotait.
- **Garde-fous tenus.** Ni violence, ni conseil de placement, ni note. Vingt barrages au plus, pour 49 accès au centre. Alerte dès qu'un groupe n'a plus de sortie, avec le rappel du droit.

### Lot 6, le 29 décembre 2026 : le feu de Saint-Donatien

Demandé d'abord sur la mairie. L'utilisateur a choisi de rejouer le feu accidentel de la toiture de la basilique, le 15 juin 2015 : il est terminé, et un officier de pompiers en a raconté le déroulé, heures à l'appui. Critères enregistrés avant le calcul : `tests/simulation/incendie.json` (commits 5ecb3b2 et suivant). Contrôles : `node tests/simulation/incendie.mjs` (une seconde).

| Contrôle | Exigé | Obtenu | Suite |
|---|---|---|---|
| Formules (chaleur, flamme, fumée) | 3 % | 1 % | Passé |
| Pas de temps et d'espace, là où le feu s'arrête | 2 %, 5 min | 0,3 %, 1 min | Passé, après correction du calcul (la version 1 changeait de 2 à 3 %) |
| Énergie du bois, comparée à Notre-Dame | facteur 1,5 | 1,17, mais 1,3 à 1,7 à base égale | **Mal posé**, donné comme raté |
| Toit touché à 11 h 07 | 70 à 90 % | 75 % | Passé, mais acquis par le réglage de 11 h 02 |
| Toit touché à 11 h 45 | 70 à 90 % | 85 % | Passé |
| Arrêt dans la nef, avant les tours | oui | tout brûle | **Raté**, montré dans la page |
| Heure de l'arrêt | 12 h 15 à 13 h 30 | jamais | **Raté**, montré dans la page |
| Façade voisine la plus exposée | sous 12,5 kW/m² | 3,0 à 4,8 | Passé, contrôle faible |
| Trajet de la caserne | 900 m, à 20 % près | 920 m | Passé |
| Direction de la fumée | aucun récit | – | Non vérifié, écrit dans la page |

- **Un seul réglage sur 2015 avant la mesure :** la vitesse du feu, 35 cm par minute, pour que le chœur et le transept soient pris à 11 h 02.
- **Un second réglage après la mesure, dit comme tel :** 4 000 litres d'eau par minute au lieu de 2 000, pour que le feu s'arrête à 77 % des grands toits. Même ainsi, trois critères sont manqués : arrêt à 12 h 04, 1 138 m², flammes retombées à 12 h 33. Selon la chaleur et l'efficacité de l'eau supposées, il faudrait de 1 700 à 6 300 litres. Le visiteur peut essayer 0, 2 000, 3 000, 4 000 et 6 000.
- **Relecture.** Trois relecteurs, trois contre-vérifications : une trentaine de constats, corrigés. Les plus graves : « il n'y a plus de flammes » affiché au début du feu, un contrôle du bois qui comparait deux choses différentes, des ratés du réglage affiché non dits.
- **Garde-fous tenus.** Ni cause détaillée, ni personne mise en cause, ni toxicité, ni dégâts prévus chez les voisins. Aucun autre bâtiment ne peut être choisi. Pas de mélange avec le cortège.

### Lot 8, le 29 décembre 2026 : rejouer une journée

Demandé par l'utilisateur : que montrent les données ouvertes le jour du premier confinement, et le jumeau peut-il rejouer des incidents passés ? Des mesures, pas un modèle. Critères enregistrés avant le calcul des écarts : `tests/simulation/journees.json` (commit 295e8fa).

| Contrôle | Exigé | Obtenu | Suite |
|---|---|---|---|
| 20 jours banals tirés au sort, traités comme des journées marquantes | au plus 6 sur 20 « à part » | vélos 3 sur 20, parkings 2 sur 20, électricité 2 sur 19 | Passé |
| La même chose pour les parcs-relais | au plus 6 sur 20 | 6 sur 16 mesurables | **Raté**, à proportion : un écart des parcs-relais seuls ne prouve rien, et la page le dit |
| Fête de la musique 2023, 23 h, vélos (annoncé avant de regarder) | + 30 % | + 74 % | Passé |
| 14 juillet 2023, 23 h, vélos | + 30 % | + 164 % | Passé |
| 1er janvier 2024, vélos | − 50 % | − 64 % | Passé |
| 25 décembre 2022, parkings | − 20 % | − 27 % | Passé |
| Même écart qu'un calcul séparé, à 10 points | 9 comparaisons | 8 sur 8 | Passé ; la neuvième, Ciaran, n'a pas pu être faite |

- **L'effet des journées choisies n'était pas une prévision :** leurs chiffres avaient été vus avant d'écrire les critères. La page le dit.
- **Ciaran (2 novembre 2023) est écartée :** un de ses cinq jours comparables n'a aucun compteur en marche, et la règle en demande cinq. La règle n'a pas été assouplie.
- **Relecture.** Trois relecteurs, trois contre-vérifications. Les plus graves, corrigés avant la mise en ligne : la plus forte rafale de Caetano (121 km/h à 14 h 44, pas 109 à 13 h) et deux températures fausses ; une heure d'électricité sans mesure affichée « 0 MW » ; des colonnes qui ne suivaient pas certains sauts d'heure ; la circulation dessinée qui suivait l'heure du visiteur ; la pluie comptée deux fois pour les vélos ; un lien mort. Un compteur de parking bloqué toute la journée est maintenant écarté : règle ajoutée après avoir vu les résultats.
- **Écartées aussi :** la fermeture du pont de Cheviré en 2025 (rien de visible dans ces mesures) et une journée de grève (chiffres ambigus).

### Lot 9, le 29 décembre 2026 : une manifestation de 50 000 personnes dégénère

Version 97. L'entrée « Un cortège veut entrer dans le centre » devient « Une manifestation dégénère ». Deux situations au choix : un mouvement de panique (nouveau, affiché d'abord) ou la tête qui veut entrer dans le centre (l'ancienne, avec les mêmes liens).

- **Ce que l'on voit.** 50 000 personnes dans les vraies rues (20 000 par défaut sur téléphone), environ 40 minutes après le départ. Le visiteur choisit d'où part la panique, sa portée et le moment où tout le monde est prévenu. Ceux qui fuient sont en rouge ; ceux qui n'ont rien vu continuent, à contresens.
- **Calcul.** Le moteur du lot 7 (`simulation/foule_calcul.js`), avec une fuite à 2,5 m/s ralentie par la densité, un vide de 30 m qui se propage, et des chemins de fuite refaits toutes les 15 secondes. Au-delà de 20 000 personnes, le rassemblement part dans l'ordre, 12 personnes par seconde. L'état de départ est calculé d'avance (`foule_depart_50.bin`, `foule_depart_20.bin`).
- **Critères** écrits et enregistrés avant le calcul, dans `tests/simulation/manifestation.json`, résultats compris ; contrôles dans `tests/simulation/manifestation.mjs`.

| Contrôle | Résultat |
|---|---|
| Personne ne disparaît, personne dans un mur (M1) | Réussi : 50 000 partis en 40 minutes, 0 dans un mur |
| Vitesse de fuite selon la densité (M2) | Réussi : 2,50, 1,98 et 1,13 m/s, comme demandé |
| Débit d'un passage de 4 et de 8 m (M3) | Réussi : 2,64 et 2,63 personnes par mètre et par seconde |
| Calcul assez rapide pour la page (M4) | Réussi |
| Sans panique, rien ne change (M5) | Réussi : 0,0000 m d'écart en 40 minutes |
| Cinq tirages : personnes à 5 par m² et plus, rue la plus dense (M6) | **Raté** : de 23 à 84 personnes, et la même rue trois fois sur cinq |
| Cinq tirages : personnes à 3,5 par m² et plus (M6b, ajouté après ce raté et avant sa mesure) | Réussi : environ 3 400 au plus fort, 6 % d'écart |
| Pas de calcul deux fois plus court : temps pour s'éloigner (M7) | **Raté** : 18 % d'écart, 10 admis |

- **Conséquence.** La page donne le nombre de personnes à l'étroit. En mode panique, elle ne donne ni le nombre en danger, ni la rue la plus dense, ni le temps pour s'éloigner.
- **Supposé, et dit dans la page.** Comment une panique naît et se propage : aucune vitesse ni densité mesurée et publiée n'a été trouvée.
- **Garde-fous tenus.** Aucune violence, aucune cause, aucun groupe désigné, aucun nombre de victimes, aucun conseil de placement.

## 7. Règles d'honnêteté et garde-fous

**Sur chaque écran de simulation**
- Bandeau permanent : **« Simulation, pas une alerte officielle »**, avec un lien vers les consignes de la métropole et de la préfecture, et vers Vigicrues.
- La même mention est dans l'image exportée et dans l'aperçu du lien, avec la date et les réglages.
- Le direct (Loire, météo, trafic) est coupé pendant une simulation. Pas de scénario avec le vent du jour : ce serait une prévision.
- Pas de logo public, pas de ton de consigne.

**Sur chaque chiffre**
- Une étiquette : mesuré, calculé, supposé ou choisi par toi. Un résultat calculé sur une donnée supposée est présenté comme supposé.
- Une phrase claire, « comparé à… » ou « non vérifié à Nantes », plutôt qu'une note qui ressemblerait à un label.
- Une fourchette, pas une fausse précision.
- Hors de la zone couverte : « hors calcul », jamais « rien ».
- « Habitants » veut dire domicile, la nuit. On n'a pas la population de jour, et c'est écrit.
- Un contrôle raté est publié comme un contrôle réussi.

**Troubles urbains**
- La page montre des conséquences sur les transports et l'accès aux services. Elle ne prédit ni lieu ni violence.
- Pas de foule hostile, de dégâts, ni de commerce nommé. Les forces de l'ordre ont été ajoutées à la demande de l'utilisateur (29 décembre 2026) : elles ferment une rue, rien d'autre.
- Aucun lieu proposé d'avance, aucun fait de 2018 ou 2023 en exemple public.
- Aucun croisement avec les revenus, la pauvreté, le logement social ou les prix.
- Une manifestation est une liberté, non un trouble : la page le dit d'entrée. Son parcours habituel est montré, sans date ni organisateur.
- Aucun calcul « quelles rues bloquer pour isoler un quartier ». Pas de carte des passages étroits ni du chemin des secours. Nombre de fermetures libres limité, résultats par secteur, **dans tous les menus** : garder ce mode en local ne protège de rien si le même calcul est public ailleurs.

**Sites dangereux**
- Aucun départ de feu ou de nuage sur un site classé réel, même par un clic libre. On utilise un entrepôt type, sans nom, et le fait historique de 1987.
- Pas de quantités, pas de place des produits, pas de scénario d'accident détaillé.
- La couche des sites Seveso, qui affiche déjà des noms d'entreprises, est cachée pendant une simulation.
- L'incendie de Vertou de novembre 2026 est trop récent pour un rejeu public.
- On n'utilise que les versions publiques des plans de sauvegarde, sans chercher à reconstituer ce qui en a été retiré.

**Construction**
- Écrire « compatible ou non avec la hauteur du plan », jamais « autorisé ».
- Pas d'adresse privée en exemple. Ne jamais reprendre le nom des demandeurs de permis.

## 8. Données à demander ou à télécharger

**À télécharger, avec ton accord sur chaque ligne**

| Donnée | Pour | Source | Taille et licence |
|---|---|---|---|
| Enquête déplacements 2015 (20 799 personnes) | Lot 2 | Département de Loire-Atlantique | 9,4 Mo en trois fichiers : `donnees_EDGT44_2015.zip` (3,0), `3_Documents_explicatifs.zip` (5,7), `Notice.pdf` (0,7) ; Licence Ouverte 2.0 |
| Flux domicile-travail 2022, de commune à commune | Lot 2 | INSEE | **Téléchargé le 28 décembre** (12 Mo) ; extrait par `jumeau_demande.py insee` |
| Hauteurs permises et autres règles du PLUm (62 712 surfaces) | Lot 4 | Nantes Métropole | Taille inconnue ; Licence Ouverte |
| Lignes aériennes moyenne tension | Lot 5, facultatif | Enedis, data.gouv.fr | Taille inconnue ; Licence Ouverte 2.0 |
| Débit du Gesvres à Treillières, février 2026 | Lot 3 | Hub'Eau, station M635702301 | Petites requêtes |
| Rafales de vent passées | Lot 5 | Open-Meteo ou Météo-France | Petites requêtes ; usage non commercial pour Open-Meteo |

**À demander par courrier** (je prépare le texte, tu l'envoies)

| À qui | Quoi | Pourquoi |
|---|---|---|
| DIR Ouest | Débits et vitesses par heure, juillet et août 2025, février 2026, et une semaine ordinaire | Passer d'un contrôle par la presse à un contrôle chiffré |
| Nantes Métropole, circulation | Trafic par pont et par sens, aux mêmes dates. Le trafic par rue est déjà dans `DEMANDES_NANTES_METROPOLE.md`. | Même raison |
| Semitan, plus tard | Endroits où un tram peut faire demi-tour | Lot 7 |

**À relever à la main :** centres de secours et services d'urgence. `lieux.json` ne donne que trois sites de pompiers, dans le cadre central seulement.

**À vérifier :** OpenStreetMap et les axes de la métropole sont sous licence ODbL. Une base publiée qui en dérive peut devoir l'être sous la même licence.

## 9. Décisions à prendre

1. **Départ.** Commencer après les évolutions en cours, comme tu l'as demandé, et lancer le lot 0 tout de suite ? Je le conseille : chaque semaine sans relevés est perdue pour le calage.
2. **Téléchargements.** Accord ligne par ligne sur le premier tableau de la partie 8. L'enquête 2015 et les flux INSEE bloquent le lot 2, pas le lot 1.
3. **Courriers.** Veux-tu envoyer les deux demandes de comptages ?
4. **Troubles urbains.** Acceptes-tu le cadrage « Continuité de la ville » ? Je conseille de ne le publier qu'après relecture par une personne du métier.
5. **Arrêt après le lot 5.** Je conseille un bilan à ce moment. Quatre scénarios contrôlés valent mieux que onze à moitié vérifiés.
6. **Essai sur ton téléphone.** Il est nécessaire avant de publier le lot 1. Quel appareil ?

## 10. Sources

**Circulation**
- Fermeture de Cheviré en 2025 : [annonce, Ouest-France](https://www.ouest-france.fr/economie/transports/routes/fermeture-inedite-du-pont-de-chevire-ce-quil-faut-savoir-0752000e-67e9-11f0-9619-f84d42b465cd), [effets, Ouest-France](https://www.ouest-france.fr/economie/transports/routes/pont-de-chevire-ferme-la-circulation-tres-difficile-sur-le-peripherique-et-dans-nantes-ec289bfe-6bc5-11f0-b8dc-7402ea9fbf6c), [report vers l'est, ICI](https://www.ici.fr/infos/transports/fermeture-du-pont-de-chevire-a-nantes-le-trafic-routier-se-deporte-vers-l-est-du-peripherique-1539368) (lus)
- [Enquête déplacements 2015](https://data.loire-atlantique.fr/api/explore/v2.1/catalog/datasets/224400028_enquete-deplacements-en-loire-atlantique) (fiche lue, données non ouvertes) et [synthèse de l'enquête 2025](https://www.auran.org/wp-content/uploads/2026/06/NM-2026-01_A4-SYNTHESE-8-PAGES-Enquete-Mobilite-Loire-Atlantique_2026-WEB-PaP.pdf) (lue)
- [Flux domicile-travail, INSEE](https://www.insee.fr/fr/statistiques/8582949)
- [Trafic après la chute d'un pont à Minneapolis](https://conservancy.umn.edu/server/api/core/bitstreams/445d3b73-762e-47c9-850c-b5bb0007eade/content) (lu) : environ un tiers du trafic du pont ne passait plus le fleuve. C'est l'origine du réglage de 0 à 33 %.

**Eau**
- Périphérique inondé en février 2026 : [Radio Vinci Autoroutes](https://radio.vinci-autoroutes.com/article/nantes-le-peripherique-inonde-depuis-plus-de-10-jours-est-toujours-coupe-ce-mardi-soir-17523), [réouverture partielle, Ouest-France](https://www.ouest-france.fr/meteo/inondation/peripherique-inonde-a-nantes-une-reouverture-partielle-avec-une-restriction-de-circulation-8b0d0472-1322-11f1-b716-b464f6755d91) (lus)
- [Plan communal de sauvegarde](https://medias-metropole.nantes.fr/s3fs-public/documents/2025-04/PCS_Nantes_public.pdf) et [plan intercommunal](https://medias-metropole.nantes.fr/s3fs-public/documents/2026-03/plan-intercommunal-sauvegarde-PICS.pdf), versions publiques (lus)

**Vent, feu, sites classés**
- [Ciaran, Nantes Métropole](https://metropole.nantes.fr/actualites/direct-la-tempete-ciaran-dans-la-metropole) et [records de la station de Bouguenais, Météo-France](https://donneespubliques.meteofrance.fr/FichesClim/FICHECLIM_44020001.pdf) (lus)
- [Nuage d'engrais de 1987, base ARIA](https://www.aria.developpement-durable.gouv.fr/wp-content/files_mf/FD_5009_nantes_1987_fr.pdf) (lu)
- [Seuils des effets thermiques, arrêté du 29 septembre 2005](https://aida.ineris.fr/reglementation/arrete-290905-relatif-a-levaluation-a-prise-compte-probabilite-doccurrence-cinetique) : modifié en 2025, version à jour à relire
- [Dispersion d'un panache, guide de l'EPA](https://gaftp.epa.gov/aqmg/SCRAM/models/other/isc3/isc3v2.pdf) (lu)
- [Instruction du 12 septembre 2023 sur les informations sensibles](https://aida.ineris.fr/reglementation/instruction-gouvernement-120923-relative-a-mise-a-disposition-dinformations) : lecture automatique, texte à relire. Elle s'adresse aux services de l'État ; on s'en sert comme repère de prudence.

**Ville**
- [Règles du PLUm, Nantes Métropole](https://data.nantesmetropole.fr/api/explore/v2.1/catalog/datasets/244400404_plum-prescription-surf/records) (quelques lignes lues)
- [Déclarer une manifestation, service-public](https://www.service-public.gouv.fr/particuliers/vosdroits/F21899?lang=fr)
- [Chiffres du 11 février 2023, Ouest-France](https://www.ouest-france.fr/pays-de-la-loire/nantes-44000/les-chiffres-de-la-manifestation-du-11-fevrier-a-nantes-5fff65a4-aa39-11ed-a5a8-4766dd2753ae) (extrait)

### Ce qui n'est pas vérifié

- Les temps de calcul dans un navigateur et sur téléphone. Sur le Mac, hors navigateur, l'essai donnait 1,5 à 8 s pour 30 tours, avec une demande factice.
- La cause réelle de la coupure de février 2026.
- Le contenu de l'enquête 2015 et son découpage en secteurs.
- Le seuil de vent qui ferme Cheviré. Règle écrite retrouvée (préfecture, 2017 au plus tard) : poids lourds et deux-roues interdits au-delà de 110 km/h prévus, tout le monde au-delà de 130. En pratique, le pont a fermé avec moins.
- Les formules de vent, de flamme et de trafic : à relire dans leurs sources avant de coder.
- L'état actuel du pont Anne-de-Bretagne.
- Les pages web ont été lues pendant la préparation. Elles n'ont pas été rouvertes pour écrire ce document.
