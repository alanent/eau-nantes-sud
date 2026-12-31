# Le jumeau de Nantes : les travaux encore ouverts

[← Documentation](README.md) · [La maquette](JUMEAU.md) · [La simulation](JUMEAU_PHASE_B.md)

Plan établi le 30 décembre 2026, version 99 du jumeau. Chaque ligne a été relue dans la documentation, puis dans le code quand c'était possible. Beaucoup de lignes « à faire » étaient déjà faites : elles ne sont plus ici (voir la fin). Les défauts n'ont pas été revus un par un à l'écran : chaque travail commence donc par regarder l'endroit. Mis à jour le même jour, après la réparation du pont de la tour LU et une relecture critique, puis après les travaux faciles.

## En bref

**47 travaux ouverts** : 4 faciles, 17 moyens, 9 longs, et 17 qui attendent quelqu'un ou une date. M6 et M15 sont faits en partie.

**18 travaux faits** : F1 et M1, dans la version 100 ; F2, F3, F5 à F11, F13, F14 et M2, déposés avec la version 101 le 30 décembre 2026 ; M9, et M3 avec des restes (P1, P2, P6), pour la version 102 ; M8 et M12, pour la version 104. Le contenu en ligne reste à vérifier au retour du site. Deux petits travaux ont été trouvés en route et ajoutés : F15 et F16.

**L'ordre proposé**

1. **Le pont de la tour LU** (F1 et M1) : fait, dans la version 100.
2. **Les faciles** : onze faits le 30 décembre 2026 et déposés avec la version 101, adresses et monuments (F11) compris. Restent F4 (en partie), F12, F15 et F16.
3. **Les voitures et les bus qui sautent au bout des autres ponts** (M3) : fait, pour la version 102. **La première visite plus légère** (M2) est faite aussi, dans la version 101 : 23 Mo au lieu de 73 en rendu détaillé.
4. **Les autres moyens**, de haut en bas du tableau.
5. **Les longs**, un seul à la fois. Le premier est l'extension aux autres communes ; il alourdit encore le site : remesurer la première visite après lui.

**Ce qui dépend de toi, et qui débloque le plus :** ouvrir le jumeau sur ton téléphone (A2), envoyer les courriers déjà écrits (A3 et A4), et dire oui ou non à deux téléchargements gratuits (A7 et A8).

**Comment lire la difficulté**

| Palier | Ce que cela veut dire |
|---|---|
| Facile | quelques fichiers, une méthode qui existe déjà, un contrôle simple |
| Moyen | un calcul ou un dessin à refaire, à regarder de près avant de publier |
| Long | plusieurs mises en ligne, ou un gros calcul |
| En attente | rien à programmer tant qu'une réponse, une donnée ou une date manque |

Aucune durée n'est donnée : nous n'avons pas de mesure fiable pour ces travaux.

## Faciles

« Fait » veut dire : fait et regardé dans la page sur le Mac, dans Chrome, le 30 décembre 2026. Ces quatre lots ont été déposés avec les versions 100 et 101. Avant une mise en ligne : lancer `app/scripts/jumeau_avant_publication.py`, sinon les navigateurs garderont les anciens fichiers.

### Lot 1 : ce que l'on voit et lit en premier

Fichiers : `app/scripts/jumeau_circulation.py` et ses données (F1, F4), puis `scene.js`, `direct.js`, `tableau.js` et `simulation/crue.js` (F2, F3).

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| F1 | Garder sous le pont les voitures qui passent sous le pont, devant la tour LU | Plus de voiture qui sort en travers de la chaussée | **Fait, dans la v100.** La fausse butte est enlevée. Un muret qui barrait l'entrée nord du pont a aussi été ôté | Rien | Filmé une minute depuis le même point de vue, rien ne traverse le pont |
| F2 | Une phrase claire pour la Loire, en haut de la page | On comprend sans rien connaître au sujet | **Fait.** Le haut de la page dit si l'eau est haute, à mi-hauteur ou basse, si elle monte ou descend, et l'heure de la prochaine marée. Au-delà d'un mètre au-dessus d'une marée haute ordinaire, il le dit en mètres. Les nombres sont dans la fiche | À faire lire par une personne qui découvre : personne ne l'a encore essayé | Une personne qui découvre le jumeau dit avec ses mots si l'eau est haute ou basse |
| F3 | Un seul point de départ pour toutes les hauteurs de la Loire | On peut comparer aujourd'hui et une crue | **Fait.** Le repère est l'altitude, partout, légende des crues comprise. L'échelle du pont reste sur une ligne de la fiche, avec son explication | Rien | La crue de 2026 s'affiche plus haut que la marée d'un jour ordinaire, partout |
| F4 | Finir les petits défauts de circulation | Quelqu'un attend à chaque arrêt, et le trafic de la N249 est juste | **En partie.** Les 42 stations sont placées, N249 comprise. On attend sur les deux quais du tram 1 à Haluchère. Cinq arrêts restent sans personne : Neustrie (auvent dessiné comme un bâtiment plein), Mondésir (aucun trottoir dans la donnée), les trois de Beauséjour (posés dans un bâtiment). Y mettre des gens aurait été inventé | Redessiner l'auvent de Neustrie, vérifier Beauséjour sur une photo de rue | Le contrôle du programme ne trouve plus aucun de ces défauts, ou dit pourquoi l'un reste |

### Lot 2 : chaque lieu au bon endroit

Fichiers : `interieurs/liste.js`, `hotes.js` (F5, F6), `app/scripts/jumeau_objets.py` et `couches/objets.json` (F7). On déplace des visites existantes ; on n'en crée aucune.

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| F5 | Mettre la visite de Pôle Sud sur le bon bâtiment | Le nom et le lieu correspondent | **Fait.** La visite est dans le bâtiment 302790130, derrière sa porte sud ; la salle tient dans les murs. L'identité est confirmée par la carte et les magasins, pas par une enseigne vue en photo | Dehors, l'entrée vitrée n'est pas dessinée : la porte s'ouvre dans un mur à fenêtres. À faire avec M7 | La porte est sur le bâtiment qui porte l'enseigne Pôle Sud, et la salle ne dépasse pas de ses murs |
| F6 | Aligner la porte de l'aérogare | On entre par la vraie entrée dessinée | **Fait.** La porte est dans l'entrée vitrée, 46 m plus loin que l'ancienne | Rien | Vue de dehors, la porte est dans l'entrée vitrée |
| F7 | Reposer deux terrains de football | Plus de terrain enterré | **Fait.** Un terrain est reposé, entier. L'autre n'existe plus : trois bâtiments l'ont remplacé en 2025. Il est retiré, avec ses quatre joueurs | Rien | Vus à pied, les deux terrains sont entiers |

### Lot 3 : visiter et partager

Fichiers : `visites.js`, `scene.js`, `air.js`.

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| F8 | Deux visites guidées de plus : « Bien vivre à Nantes » et « Les équipements publics » | On découvre les couches récentes sans fouiller le menu | **Fait.** « Bien vivre à Nantes en cinq cartes » et « Les équipements publics en six vues ». Fermer ou relancer une visite remet les couches d'avant ; « Et si… ? » se ferme au départ d'une visite. Les fleurs se voient aussi sur téléphone | Rien | Chaque étape s'ouvre avec la bonne vue, la bonne couche et un texte compris du premier coup |
| F9 | Un lien partagé qui garde tout | La personne qui reçoit le lien voit la même chose | **Fait.** Le lien garde les couches posées par-dessus, les genres retirés de la circulation, la crue et son heure, et un moment du direct. Les anciens liens s'ouvrent | Rien | Dix liens copiés, avec une à quatre couches chacun : ouverts dans une autre fenêtre, ils montrent les mêmes couches, la même vue et la même heure |
| F10 | La touche Échap dans « Qualité de l'air » | Le clavier marche partout pareil | **Fait** pour la liste fermée : Échap ferme la couche | Essayer à la main avec la liste dépliée : Chrome sans fenêtre ne sait pas l'ouvrir | Échap replie d'abord la liste, puis ferme la couche |

### Lot 4 : données fraîches et ménage

Fichiers : données des adresses et des œuvres, documentation, réglage de la mise en ligne.

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| F11 | Demander à chaque source si elle a publié plus récent, puis mettre à jour les adresses | Les nouvelles adresses se trouvent dans la recherche | **Fait pour les adresses et les monuments, le 30 décembre 2026.** Très peu de changements : 19 adresses de plus et 47 de moins sur 175 500, aucune rue nouvelle, les 130 mêmes fiches de monuments. Refabriqué d'abord avec les anciennes données pour vérifier que seules ces adresses bougent. Plus récents mais pas téléchargés : prix de vente (51,7 Mo, avec M10), pluie (0,3 Mo), débits (environ 11 Mo) | **Ton accord** pour la pluie et les débits, quand on en aura besoin | La fenêtre « Sources » montre les nouvelles dates |
| F12 | Compléter la fiche des œuvres et monuments | Une date, un auteur, une matière au clic | 172 lieux et œuvres restent à chercher, et non 156 : des lieux ont été ajoutés. Wikidata a refusé le 30 décembre 2026 (erreur 403). Cause probable, non prouvée : un en-tête changé, remis depuis comme avant | Décider si nos demandes peuvent porter le nom du projet, puis relancer une seule fois, un autre jour | Chaque œuvre est cherchée ; les fiches sans réponse n'inventent rien |
| F13 | Corriger les textes périmés de la documentation et de la page | Un professionnel qui lit ne tombe pas sur une erreur | **Fait.** Page, `JUMEAU.md` et `JUMEAU_BIEN_VIVRE.md` corrigés. La fenêtre « Sources » dit quelles villes sont détaillées, et ce que le formulaire envoie. Beaucoup de lieux des deux listes de 100 restent notés « à faire » sans avoir été revus un par un | Rien | Chacune des erreurs citées ici est corrigée, et chaque nombre de lampadaires, de carrés et de communes est le même partout |
| F14 | Ne plus envoyer sur le site les 14 intérieurs non terminés | Rien de visible ; 0,5 Mo de moins en ligne | **Fait.** Les 14 fichiers sont exclus de l'envoi (`firebase.json`) et toujours sur le Mac | Effet à la prochaine mise en ligne | Absents du site, toujours sur le Mac |

### Trouvés en faisant les autres

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| F15 | Corriger l'heure des marées basses calculées | Une heure juste pour les jours à venir | Après la prévision de Vigicrues, la page calcule la marée. Sur 54 marées basses de décembre 2026, le calcul est le plus souvent 40 minutes trop tôt, 80 au pire. La page le dit et écrit « à une heure près » | Le retard semble grandir avec le débit : au débit le plus fort du mois, 50 à 80 minutes. Il faut des mesures à d'autres débits : relire Hub'Eau pendant un mois de plus, puis corriger `loire_modele.py` | Sur un mois qui n'a pas servi au réglage, neuf marées basses sur dix à 30 minutes près |
| F16 | Recalculer les figurants assis et debout | Des gens posés sur le sol d'aujourd'hui, aussi dans les nouveaux quartiers | Les figurants datent du 24 décembre ; le sol et le mobilier ont changé depuis. Un essai change presque toutes les places (1 470 figurants au lieu de 1 312) : il n'a pas été gardé | Lancer `ajouts/gens.py`, puis regarder vingt lieux avant de garder le résultat | Vingt lieux regardés à pied : personne dans un mur, sur la chaussée ou en l'air |

## Moyens

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| M1 | Dessiner la rampe au sud du pont de la tour LU | Une vraie rue au lieu d'un talus gris | **Fait, dans la v100.** Rampe, bretelle, trottoirs, lignes et lampadaires suivent les relevés laser et les photos de rue | Rien | Du ciel et à pied, la route est continue, ses murs sont droits, les passants sont sur les trottoirs |
| M2 | Une première visite plus légère | La page s'ouvre plus vite, et le site ferme moins souvent | **Fait, dans la v101.** L'ouverture pèse 23 Mo au lieu de 73 en rendu détaillé, 13 au lieu de 33 en rendu léger. Le prix : les bâtiments sont simplifiés pendant quelques secondes à l'arrivée | `app/scripts/jumeau_avant_publication.py` avant chaque mise en ligne | Poids mesuré avant et après, sur la même vue ; la vue de départ est la même à l'œil |
| M3 | Les marches au bout des ponts déjà dessinés | Plus de voiture ni de bus qui saute ou s'enfonce en quittant un pont | **Fait le 31 décembre 2026 pour les voitures, les bus et les trams :** plus aucun saut de plus d'un mètre sur un pont dessiné. À onze ponts, 16 trajets roulent encore à plus de 50 cm de la chaussée dessinée, sans sauter (P1). Restent aussi des vélos et des passants (P1, P2, P6) | `cartes/jumeau/controle_ponts.py` mesure les sauts, `app/scripts/jumeau_bouts.py` les répare | Rempli pour les sauts. Reste à regarder les lieux de P1 un par un : certains sont de vrais escaliers |
| M4 | La gare : quais ouverts, hall sud, parvis | On voit les trains à quai, et une gare qu'on reconnaît | Les abris de quai sont pleins, comme des hangars, et cachent les trains. L'ancien hall sud a des fenêtres d'immeuble | Des photos de rue à consulter ; Blender | Un train à quai se voit depuis le parvis ; la gare ressemble aux photos |
| M5 | Sortir de la chaussée les lampadaires, les panneaux et les arbres | Plus de poteau au milieu de la rue | 2 773 lampadaires sur 38 008 et 186 panneaux sur 2 541 tombent sur une chaussée dessinée ; 598 de ces lampadaires sont à moins de 2 km du centre. On sait qu'ils se chevauchent, pas toujours lequel est mal placé : la rue ou le poteau. Environ 1 700 arbres sont dans le même cas | Comparer d'abord dix places du centre à une photo, pour savoir qui a tort. Puis une règle : pousser l'objet au bord, jamais plus de 2 m | Aucun poteau à moins de 1,5 m du milieu d'une file ; vingt lieux comparés à une photo |
| M6 | Les grandes places du centre, par lots de dix | Royale, Graslin, Commerce, Bouffay, cours Cambronne et Saint-Pierre se reconnaissent d'un coup d'œil | **Dix places dessinées, version 103 :** Royale, Graslin, Cambronne, Commerce, Bourse, Bouffay, Saint-Pierre, Foch, Écluse, Briand. Les façades du Bouffay, de Foch, de l'Écluse et de la Bourse restent à refaire. Premières places du lot suivant : Bretagne, puis Sainte-Croix et Félix-Fournier | Regarder d'abord chaque place dans la page : certaines sont peut-être déjà bonnes | Chaque place est comparée à une photo, vue à pied |
| M7 | Trois entrées à dessiner dehors : le Cinématographe, la serre des Canaries et la porte vitrée de Pôle Sud | On entre dans un bâtiment qui existe dans la rue | Les visites existent. Dehors, le premier manque et la seconde est absente de la carte de l'IGN. À Pôle Sud, la porte s'ouvre dans un mur à fenêtres | Des photos de rue à consulter ; Blender | On voit le bâtiment avant d'y entrer |
| M8 | Rejouer n'importe quel jour | Revoir le jour de son choix : sa météo, la Loire, la lumière | **Fait et relu le 31 décembre 2026,** version 104. Bouton « Un autre jour », depuis le 2 janvier 1940. Voir `JUMEAU.md` | L'essayer sur un vrai téléphone et sur Safari | Trois dates (1976, 1999, 2010) donnent la météo publiée ce jour-là |
| M9 | La fiche des bâtiments dans les 24 communes | Prix, énergie et matériaux aussi hors de Nantes | **Fait le 31 décembre 2026,** pour la version 102. Les ventes sont masquées là où peu de monde habite. Voir `JUMEAU.md` | Essayer sur un vrai téléphone. Ajouter au centre la partie « D'où viennent ces données », si on la veut partout | Vingt bâtiments de vingt communes comparés à la source : tous justes |
| M10 | Le prix des logements, année par année | On voit s'il monte ou s'il baisse dans un quartier | Prix actuels faits. Les données ouvertes utilisées vont de 2021 à 2025 : cinq ans, jamais cinquante | Corriger le programme de mise à jour, puis prendre les ventes du premier semestre 2026 | Une courbe par quartier, muette quand il y a trop peu de ventes |
| M11 | Les couches de la rue, pour les équipes techniques | Nature des sols, pentes à pied, part de la chaussée et du trottoir | Le sol dessiné contient déjà ces informations ; rien n'est montré | Commencer par la nature des sols et les pentes. Dire que la largeur des trottoirs est calculée | Dix rues comparées à une photo ou au terrain |
| M12 | Le curseur « avant / après » | On compare deux cartes d'un geste | **Fait et relu le 31 décembre 2026,** version 104 : la chaleur, notre calcul et le satellite, l'après-midi et la nuit. Voir `JUMEAU.md` | L'essayer sur un vrai téléphone, sur Safari et avec un vrai lecteur d'écran | Marche à la souris, au doigt et au clavier |
| M13 | Le soleil sur les toits | On sait si un toit est bien tourné | Les heures de soleil existent, sans compter la pente du toit | Rien à télécharger. Écrire le contrôle avant le calcul | Comparé à une autre source publiée ; aucune économie promise |
| M14 | Le bruit de l'aéroport et les risques manquants | La carte du bruit est complète | Bruit des routes et des trains : fait. Celui des avions manque | Un petit téléchargement gratuit, poids à annoncer | La couche suit la carte officielle, avec sa date |
| M15 | Les murs nus sur rue, dans le centre | Des façades avec fenêtres là où il y a du vide | **Trois carrés refaits, version 103** (`v23`, `c22`, `v24`) : 414 murs ont retrouvé des fenêtres. `v34` était presque prêt ; restent aussi `v43`, `v33`, `v42`, `v44`, `v25`, `v35` | Refaire les relevés de ces carrés, un à un : le disque du Mac est presque plein | Avant et après, sur cinq rues, vues à pied |
| M16 | Les derniers bâtiments utiles des deux listes de 100 | Des lieux connus se reconnaissent | À voir : Planétarium (un essai raté), porte Sauvetout, tour de l'Évêché, gare de Chantenay, gare routière, château du Grand Blottereau, tribunes Pascal-Laporte, musée de l'Imprimerie, Maison des Hommes et des techniques, ancien observatoire, bibliothèque de Chantenay, Fabrique Bellevue-Chantenay, salle Christiane-Moreau, couvent de la Visitation, folie de la Gibraye, piles du pont transbordeur, verrières | Regarder d'abord le rendu actuel et vérifier que c'est le bon bâtiment : certains sont peut-être déjà bons | Reconnu sur une photo, sans perdre ce qui était déjà bon |
| M17 | Les œuvres en plusieurs morceaux | Ping-Pong Park et Miroirs des temps apparaissent | Leur place est inconnue dans nos fichiers. Ailleurs, un arbre est parfois dessiné à la place d'une œuvre | Relire leur contour dans OpenStreetMap | Chaque œuvre est à sa place, sans arbre dessus |
| M18 | Les petits défauts autour de la ville | Un survol de la métropole plus propre | Avions peints au sol sous les avions en volume, bout du pont de la Beaujoire à 1 m du sol, bout du pont de la Morinière, langues de terre dans la Loire à Saint-Sébastien, limites des communes trop blanches la nuit, petits ruisseaux absents, sacristies de l'église Saint-Paul à Rezé, environ 160 petits abris non dessinés | Rien | Une vue avant et après pour chaque défaut |
| M19 | Un robot de mémoire sans trous | Quand on remonte le temps, le trafic et les parkings sont là | Le robot vise un relevé toutes les 30 minutes. Dans notre copie du 29 décembre, il reste 12 trous de plus de deux heures en trois jours, dont un de 4 h 45 après la réparation | Chercher un départ régulier et gratuit, par exemple le Mac quand il est allumé | Une semaine sans trou de plus de deux heures |
| M20 | Le terrain de handball et l'eau du canal Saint-Félix | Les bouées restent sur l'eau, le terrain suit ses deux niveaux | Le terrain (2751, 740) est plat alors que le vrai a deux niveaux. Trois bouées du canal suivent la marée de la Loire, alors que l'eau du canal est tenue par une écluse | Donner au canal son propre niveau, pour les bouées, les pontons et les bateaux | À marée basse et à marée haute, les bouées restent sur l'eau du canal ; le terrain est entier, vu à pied |
| M21 | Les petites places, les squares et les marchés, par lots de dix | Son quartier aussi se reconnaît, pas seulement le centre | Rien de commencé. À voir d'abord : places Viarme, Mellinet et de la Petite-Hollande, Champ-de-Mars, quais de Trentemoult, étals des marchés | Regarder dix places dans la page, garder celles qui sont ratées | Chaque place est comparée à une photo, vue à pied |
| M22 | Les films de crues et de tempêtes rejouées | Revoir une crue en images, sans rien régler | Demandé le 28 décembre. Les crues et la tempête sont dans la page ; il n'y a pas de film pour elles | **À confirmer avec toi :** un film par crue, ou un seul pour toutes ? | Chaque film montre la date, ce qui est mesuré et ce qui est calculé |
| M23 | Finir le rempart du château des ducs | Des murs justes, et un film à jour | Le trou à la tour du Port est fermé, dans la v101. Restent dix petits vides dans les toits, dont deux près de la tour des Jacobins, et un mur qui devrait s'évaser d'environ 1 m entre la tour de la Rivière et la courtine est | Fermer les vides dans `cartes/jumeau/blender_chateau.py` ; le film est refait depuis le 31 décembre 2026, avec le mur fermé | Vu du ciel, aucun trou |

## Longs

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| L1 | Les autres communes, une par une | Sa commune a de vrais toits et de vraies rues, plus des boîtes | Nantes, Rezé et Saint-Sébastien sont faites. Restent 21 communes et 1 007 carrés d'au moins 20 bâtiments. Ordre : Saint-Herblain, Orvault, Bouguenais, Vertou, Les Sorinières, Basse-Goulaine, Sainte-Luce, puis les autres | Faire M2 avant. Libérer le disque : il faut 15 Go, il en reste moins de 5. Annoncer le poids à télécharger, commune par commune | Regardée du ciel et à pied, puis publiée, une commune à la fois |
| L2 | Les objets dans les 240 carrés ajoutés depuis le 24 décembre | Terrains de sport, jeux, bateaux, statues et voitures garées aussi au Breil, à Doulon ou à Saint-Sébastien | Ces objets n'existent que dans les 108 premiers carrés. Lampadaires, bancs et murs sont faits partout | Commencer par ce qui vient d'OpenStreetMap ; pour le reste, reprendre des relevés laser effacés | Vingt lieux comparés à la photo aérienne |
| L3 | Les parcs et jardins, un par un | Jardin des plantes, île de Versailles, Jardin extraordinaire, Procé, Grand Blottereau se reconnaissent | Allées, bassins, escaliers et massifs relevés sont faits. Il manque ce qui rend chaque jardin unique | Commencer par le Jardin des plantes et l'île de Versailles. Choisir avant, sur photo, cinq choses qui font ce jardin | Ces cinq choses sont là, à leur place, vues à pied |
| L4 | Se promener à l'ombre, trouver un lieu frais, « et si on plantait ici ? » | Une aide concrète les jours de canicule | L'ombre est calculée, mais pas prouvée. Rien d'autre n'est commencé | Prouver l'ombre d'abord (A13) | Critères écrits avant le calcul, puis tenus |
| L5 | Refaire les crues avec la vraie pente de la Loire | Des niveaux plus justes de Beaulieu à Saint-Sébastien | Aujourd'hui, le calcul suppose la Loire plus plate qu'elle ne l'est. Un essai avec la vraie pente a été fait sur deux crues. Février 2026 : l'erreur la plus forte passe de 48 à 20 cm. 1910 : un repère sur la Sèvre devient moins bon. Il faudrait refaire 19 calculs | Décider si le gain vaut le calcul, malgré ce repère | L'erreur moyenne sur les repères relevés baisse, et la page nomme ceux qui sont moins bons |
| L6 | Façades et toits plus fidèles | Des rues plus proches du réel | Une vraie photo sur environ 1 % de la surface des murs. 767 bâtiments sont de simples volumes, 488 toits s'écartent de plus d'un mètre | L'orientation exacte des photos de rue (A4) changerait tout | Première étape : 5 % des murs en vraie photo, moins de 250 toits à plus d'un mètre, aucun visage ni plaque lisible |
| L7 | Trois autres « Et si… ? » : un orage dans une rue, une digue qui cède, une coupure de courant | Comprendre d'autres risques | Au plan, pas commencés. Aucun fait local ne permet de vérifier la digue ni la coupure | Écrire le contrôle avant, ou accepter la mention « non vérifié » | La page dit ce qui est prouvé et ce qui ne l'est pas |
| L8 | Le jeu sérieux | Prendre des décisions face à une crue ou une tempête, et en voir l'effet | L'idée de départ du projet. Rien n'est commencé | Attendre que les simulations soient solides, puis choisir le public et une seule question | Une personne joue une partie sans aide |
| L9 | Dessiner les ponts qui manquent | Les voitures passent sur un pont, au lieu de plonger dans la tranchée | 76 lieux environ où une rue traverse une voie rapide ou une voie ferrée sans pont dessiné : le véhicule descend au fond, puis remonte. Liste plus bas, lots P3 et P4 | Commencer par ceux où passent voitures et bus, avec une dalle simple tirée des relevés laser | Pour chaque lot : plus aucun saut de plus d'un mètre pour les voitures et les bus, et le pont est comparé à une photo |

## Les endroits trouvés ailleurs, par lots

Trouvés le 30 décembre 2026, en cherchant dans toute la maquette le défaut du pont de la tour LU. Repère : x vers l'est, y vers le nord, en mètres ; dans l'adresse de la page, la deuxième valeur est -y. **Ces endroits viennent d'un calcul : presque aucun n'a été regardé à l'écran.** Certains sauts de piétons sont de vrais escaliers. Les ponts dont on ne sait pas le nom portent celui de la rue la plus proche.

| Lot | Ce qui ne va pas | Où, du plus gênant au moins gênant | Travail |
|---|---|---|---|
| P1 | Marche au bout d'un pont dessiné. Plus de saut pour les voitures, les bus et les trams ; reste à vélo et à pied, et des trajets à côté du pont | **Sauts à vélo :** rue de Barbin (1128, 2439), 5,6 m, un chemin tracé sur le mur du quai ; rue du Bois-Joli (1667, -405), 1,7 m ; chemin de Penhouet (3599, -3212), 1,1 m ; pont-rail du boulevard de Gaulle (2169, -83), 1,1 m. **À pied, les plus hauts, hors vrais escaliers :** pont des Bourdonnières (3000, -2757) et (3008, -2708), 8 m ; rue de l'Arche-Sèche (705, 1243) ; pont de la Tortière (1501, 3248) ; boulevard des Anglais (-1242, 2105) ; île de Versailles (1091, 2069) ; pont Aristide-Briand (1831, 504) ; passerelle de la Jaguère (-685, -2557) ; boulevard Saint-Aignan (-906, 219) ; pont de la Morinière (2523, -2663). **En l'air ou enterrés, sans saut (voitures, bus, trams).** Pour 9 trajets de voiture, 1 de bus et 2 de tram, c'est l'effet de la réparation : ils ne tombent plus, mais passent de 0,7 à 3 m trop haut ou trop bas (un seul l'était déjà). La liste, avec ceux d'avant : rue du Colonel-Desgrées-du-Lou (-460, 1436), 3,8 m ; rue Félix-Thomas (1086, 2602), 3 m ; boulevard Guichet-Sérex à Vertou (6102, -4836), voitures 2,4 m et bus 1,7 m ; tram de la Jaguère (-759, -2546), 2,2 m ; A11, rive ouest (3111, 7578), 1,8 m ; boulevard Saint-Aignan (-920, 210), 1,8 m ; boulevard de Vendée (3618, -3240), 1,3 m ; Cheviré (-3674, -2174), 0,9 m ; Thouaré (10541, 5428), 0,8 m ; quai de Versailles (1127, 2457), 0,7 m ; pont Clemenceau (2301, -419), 0,7 m. **Entre deux tabliers, au-dessus de l'eau, comme avant :** Bellevue (7264, 2541), trois trajets ; viaduc de la Sèvre (4083, -3583) ; tram de la Jonelière (2466, 5421) | M3 |
| P2 | Fausse butte sous un pont. Creusée sous 26 ponts | **Refusées, le pont dessiné est trop bas ou plus étroit que le vrai, creuser ouvrirait la rue du dessus :** boulevard Saint-Aignan (-925, 210) ; rue du Colonel-Desgrées-du-Lou (-462, 1446), 1,4 m ; allée des Généraux-Patton-et-Wood (1624, 1070) ; rue de la Gare (1251, -1390) ; rue Félix-Thomas (1074, 2595). **Petites buttes qui restent sous un trajet :** pont-rail du boulevard de Gaulle (2169, -83), 1,1 m ; Bas Chemin de Vertou (3528, -2906), 0,7 m. **Trou :** boulevard Amiral-Courbet (1090, 2606), 1 m² et 40 cm au niveau de la rue. **Talus manquant :** bout est du pont de la Jonelière (2503, 5417), 5 m | M3 |
| P3 | Pont absent, avec voitures ou bus, à Nantes | Boulevard Émile-Gabory (2493, -847) et (2591, -1044) ; rue Anatole-de-Monzie (2141, -197) ; boulevard de Doulon (3811, 1628) ; rue Marquis-de-Dion (3014, -1923) ; rue Maurice-Daniel (4312, -258) ; rue Jacques-Duclos (2202, 3813) ; route de Paris (4177, 5060) et (4530, 5330) ; route de Clisson (2830, -1562) ; route de Rennes (-538, 4677) ; route de Saint-Joseph (3086, 5338) ; boulevard Martin-Luther-King (1121, 5952) | L9 |
| P4 | Pont absent, plus loin du centre | Route de Sainte-Luce (5259, 4269) ; rue Paul-Beaupère (5050, 4410) ; rue de la Papotière (5650, 3989) ; avenue Félix-Vincent (-601, 4804) ; rue des Bourdonnières (3226, -2332) ; rue de la Chaussée (3222, -3354) ; rue Philippe-Lebon (-3984, -858) ; quai de la Jonelière (2340, 5370) et (2173, 5560) ; avenue du Bout-des-Landes (-764, 6921) ; route de Vertou (3416, -2631) ; rue des Sorinières (1583, -5256) ; (5443, -2205) ; (4416, 7978) ; (-1165, 6773) | L9 |
| P5 | Marche dans le terrain, sans pont proche. Les plus hautes sont sans doute des ponts absents | Chemin de Penhouet (3652, -3243), un trou de 7 m dans le relief, et (3575, -3155), voitures ; chemin Bleu (2888, -2976), 1,4 m, voitures ; boulevard de Stalingrad (1986, 1280) ; avenue De-Lattre-de-Tassigny (-370, -1379) ; tram route de Sainte-Luce (4051, 3370) et rue des Collines (3932, 3960), plus de 5 m ; rue du Domaine-de-la-Jonelière (2203, 5559) ; chemin du Petit-Doyenné (1712, 2883) ; boulevard de Chantenay (-1937, -963) ; place Saint-Similien (689, 1602) ; rue de l'Abreuvoir (729, 1326) ; rue des Vignes (144, 543) ; place Roger-Salengro (1221, 1564) | M3 pour les petites, L9 pour les ponts |
| P6 | Rue réservée aux bus, sur un pont : des passants marchent sur la chaussée | Il reste un chemin à deux ponts : Aristide-Briand (1918, 359) et Éric-Tabarly (2875, 714). Au pont de la Jonelière, les passants marchent entre la voie des bus et celle du tram, trop serrés | M3 |
| P7 | Objet qui traverse un pont, ou posé sur un escalier ou sur des rails | Feux (879, 360) et (1178, 2489) ; panneau (358, -704) ; arbres (-465, 1439) et (1039, 2288). Escaliers : lampadaires (713, 1201), (240, 557), (726, 1393) et (1019, 1619). Rails du tram : arbres (812, 1201), (1147, 947) et (1149, 516), lampadaire (623, 1357) | M5 |
| P8 | Ponts et rampes trop sombres la nuit : la lumière des lampadaires éclaire le sol, pas la chaussée des ponts | Tous les ponts | M3, à la fin |

Au contrôle du 31 décembre, il reste 70 lieux avec une marche de plus de 80 cm à moins de 30 m d'un pont, dont 3 où passent des voitures : tous les trois sont dans le relief, sans pont (P5). Les ponts absents (P3, P4) et le reste du relief (P5) ne sont pas traités : dans toute la métropole, 707 trajets de voiture et 249 de bus sautent encore de plus d'un mètre, contre 789 et 261 avant. Relancer `controle_ponts.py` pour la liste complète.

## En attente de quelqu'un

Colonne « Pour commencer » : ce que l'on attend, et de qui.

| N° | Travail | Ce que le visiteur y gagne | Où en est-on | Pour commencer | Réussi quand |
|---|---|---|---|---|---|
| A1 | Contrôler le site quand il rouvre | Ce qui est annoncé marche vraiment | Les versions 95 à 100 sont déposées, jamais vérifiées en ligne : le site est fermé, volume gratuit dépassé | **La date :** vers le 2 janvier 2027, quand tu le diras | Fichiers comparés, sept « Et si… ? », cinq couches « Bien vivre », le direct et le formulaire essayés sur l'adresse publique |
| A2 | L'essai sur un vrai téléphone | La page marche dans la main, pas seulement sur un écran simulé | Jamais fait, depuis le début | **Toi :** dix minutes et le nom de l'appareil. Peut se faire dès maintenant, sur le réseau de la maison | Ouvrir, chercher, une couche, un « Et si… ? », une visite : sans blocage |
| A3 | Les bouchons si Cheviré ferme | Voir quels ponts se chargent, pas seulement les détours | Calculé, contrôle raté, non publié | **Deux réponses :** la DIR Ouest et Nantes Métropole. Les deux courriers sont prêts dans [DEMANDES_COMPTAGES.md](DEMANDES_COMPTAGES.md) ; aucun envoi n'est noté. **Une date :** mi-janvier 2027, pour des relevés hors vacances (et M19) | Un nouveau contrôle, écrit avant le calcul, est tenu |
| A4 | Rues, réseaux et nouveau pont exacts | Le vrai pont Anne-de-Bretagne, les vraies bordures, les lignes 6, 7 et 8 | Cinq demandes prêtes dans [DEMANDES_NANTES_METROPOLE.md](DEMANDES_NANTES_METROPOLE.md) ; aucun envoi n'est noté | **Toi** pour l'envoi, puis **Nantes Métropole** | Un extrait sur un quartier est reçu, avec un droit d'usage écrit |
| A5 | Juger nos prévisions d'eau trouble de 2026 | Savoir si le calcul voit juste sur une année neuve | Prévisions figées avant la publication des analyses | **La donnée :** les analyses de 2026 sur Hub'Eau | Un seul jugement, publié même s'il est mauvais |
| A6 | Confirmer trois licences | Rien ne devra être retiré plus tard | Moustique tigre, températures de nuit et carte de l'air sont dans la page, avec une licence à confirmer. Celle des images de l'après-midi est réglée | **Trois réponses :** l'ARS, la NASA (relire sa page) et Air Pays de la Loire | Un texte écrit pour chacune ; sinon on retire la couche |
| A7 | Les rues coupées par une crue | Savoir quelles rues sont sous l'eau, sans promettre l'heure | Deux calculs, deux échecs. La suite prévue : croiser les rues avec les cartes officielles | **Ton accord** pour télécharger 86,5 Mo gratuits (Géorisques) | Les deux rues noyées en février 2026 sont retrouvées |
| A8 | La hauteur permise pour l'immeuble à poser | Savoir si l'immeuble dépasse le plan d'urbanisme | L'ombre et le chantier marchent ; la page dit que la hauteur manque | **Ton accord** pour un téléchargement gratuit, poids à annoncer | La page écrit « compatible ou non avec la hauteur du plan », jamais « autorisé » |
| A9 | Les voitures pendant le premier confinement | Voir aussi le vide des rues | Les comptages de 2020 existent, sans droit de les publier | **Une réponse :** Cerema (Avatar) et Nantes Métropole | Licence écrite, puis une courbe dans « Rejouer une journée » |
| A10 | La chaleur de l'air dans les quartiers | Connaître l'air, pas seulement les surfaces | Notre calcul de l'air la nuit a raté son contrôle | **Une réponse :** IRSTV et OSUNA, relevés de 2008 à 2015 | Un nouveau contrôle est tenu ; sinon, pas de carte |
| A11 | Mieux suivre l'eau trouble de la Loire | Une probabilité aussi à Mauves | Le calcul y fait à peine mieux qu'un simple comptage | **Deux réponses :** GIP Loire Estuaire et régie de l'eau | Le contrôle de Mauves est tenu |
| A12 | Mieux vérifier les rues exposées en tempête | Une carte plus sûre | Vérifiée surtout avec la presse, qui retient les chutes gênantes | **Une réponse :** le registre des chutes d'arbres de Nantes Métropole | Contrôle refait sur des chutes datées et situées |
| A13 | Prouver l'ombre à pied | La carte d'ombre perd sa mention « pas encore vérifiée » | Une carte volontairement fausse passe le même contrôle : il ne prouve rien | **Des photos :** une trentaine, datées à l'heure près. Chercher d'abord dans celles que nous avons ; sinon, une promenade par temps clair | Nos ombres font nettement mieux qu'une carte au soleil inversé |
| A14 | Lire les demandes des visiteurs | Leurs remarques servent | Le formulaire est prêt. Nous ne savons pas s'il a reçu quelque chose | **Toi :** ouvrir la console Firebase. À refaire régulièrement | Chaque demande est classée : faite, prévue ou écartée |
| A15 | Faire relire la manifestation par une personne du métier | Une simulation sensible, relue avant d'être montrée à des agents | Faite, avec ses limites écrites | **Toi :** choisir la personne, et dire si on la garde dans les présentations | Ses remarques sont prises en compte |
| A16 | Renouveler les horaires | Trams, bus, bateaux et trains du jour | Trams, bus et Navibus valables jusqu'au 7 mars 2027 ; trains jusqu'au 25 juin 2027. Ensuite, la page montre un jour ordinaire et le dit | **Deux dates :** fin février, puis mi-juin | La page donne l'heure affichée à l'arrêt |
| A17 | La carte de chaleur du jour, à 13 h | Voir la chaleur de l'après-midi même | Essayée le 30 décembre 2026, contrôle raté : 1,55 °C pour 1,5 permis à une date sur cinq, et trop de journées mal annoncées | **Une date :** l'été 2027, pour des images satellite neuves. Écrire la règle avant de les ouvrir | Le nouveau contrôle est tenu ; sinon, pas de carte |

## Ce qui n'est pas au plan, et pourquoi

- **Les intérieurs.** Arrêtés à ta demande le 28 décembre 2026. Aucun nouveau : ni les 14 commencés, ni le reste de la liste des 500.
- **Les vols réels.** Tu as choisi de garder les vols simulés.
- **Tout ce qui est payant.** Par exemple l'historique du trafic gardé en continu dans Firebase.
- **Les constructions absentes de la carte**, et **des cases pour cacher les objets** : retirées à ta demande.
- **Un incendie à la mairie.** Remplacé par celui de Saint-Donatien.
- **La carte des toits exposés au vent.** Contrôle raté ; on ne recommence pas sans donnée nouvelle.
- **Une carte des lieux de ponte du moustique**, **la position du bouchon vaseux**, **l'air rue par rue** : personne ne pourrait les vérifier.
- **Les hôtels particuliers des deux listes de 100.** Écart que je propose : les murs actuels sont déjà bons, et un dessin supposé pourrait les abîmer. À reprendre un par un si l'un d'eux paraît raté.
- **« Si des rues ferment, qui perd l'accès à quoi ? »** Tu n'as pas encore choisi le cadre. Je conseille d'attendre l'avis demandé en A15.

## Écrit « à faire » ailleurs, mais déjà fait

Massifs et potagers, garde-corps et candélabres des ponts (n° 163 à 168), rails et fils du tram, pistes cyclables, couloirs de bus, voitures garées, mâts des stades, grues, modules des skateparks, Maison de l'Erdre, manoir de la Hautière, Chronographe, façades de La Cigale et du Zénith, avions et hélicoptère, lampadaires partout, sol dessiné sur les 348 carrés, licence des images satellite de l'après-midi.

## Avant chaque mise en ligne

- Un lot, une mise en ligne. Le site pèse 1,8 Go par version, et l'offre gratuite en garde 10 : trois versions au plus.
- Regarder de près chaque endroit touché, à pied et du ciel. La voiture de la tour LU et les faux lampadaires de Graslin ont été vus dans des films, trop tard.
- Un calcul nouveau a son contrôle écrit avant. S'il rate, on ne publie pas la carte.
- Les pages de Brest, Quimper, Quimperlé, Redon et Rennes ont des changements non enregistrés sur le Mac. Une mise en ligne faite depuis ce dossier les publierait aussi.
