# La maquette réaliste de Nantes (`/jumeau/`)

[← Retour au README](../README.md) · [Les données en direct](JUMEAU_DIRECT.md)

Une page web, [rezeau.web.app/jumeau-naoned](https://rezeau.web.app/jumeau-naoned), où l'on se déplace dans Nantes, Rezé et Saint-Sébastien-sur-Loire, du ciel jusqu'à la rue. Les 21 autres communes de Nantes Métropole y sont en version légère. Ce qui se mesure est mesuré ; ce qui est dessiné est dit.

## Ce qui est réel, ce qui est dessiné

| Élément | D'où il vient |
|---|---|
| Relief, quais | LiDAR HD de l'IGN (mars et avril 2024), à 50 cm |
| Toits et volumes | reconstruits par [`roofer`](https://github.com/3DBAG/roofer) sur le nuage de points, à partir des emprises de la BD TOPO |
| Bâtiment disparu depuis sa fiche | absent de la maquette : le LiDAR ne voit que du sol à sa place |
| Bâtiment plus récent que le vol, ou dont le LiDAR n'a pas permis de refaire le toit | un volume simple, sur l'emprise de la carte. Sa hauteur vient de la BD TOPO, ou de ses voisins quand elle est inconnue ; sa fiche le dit |
| Couleur du sol et des toits | photo aérienne de l'IGN, redressée, ombres relevées ; ce que la photo cache est recopié du sol voisin |
| Arbres | un par houppier vu par le LiDAR : place, hauteur et largeur mesurées. Quand la cime dépasse un quai, le pied est ramené sur la berge. Essence tirée de l'inventaire de la ville quand un arbre y est noté tout près, sinon déduite de la forme |
| Façades | photo de rue Panoramax quand elle est nette et bien calée ; sinon façade composée d'après l'usage, l'époque et la hauteur |
| Ponts | tabliers au LiDAR, chaussée sur la photo aérienne, piles et dessous d'après des photos ; certaines piles et l'espacement des poteaux du viaduc sont supposés |
| Éclairage public | position, hauteur et modèle des mâts : inventaire de Nantes Métropole : 38 008 mâts dans les 24 communes, hors ponts et hors Nefs (v87, détail plus bas). Une hauteur sur cinq environ manque à l'inventaire : elle est supposée, et la fiche le dit. Leur forme est simplifiée. Rangés par carrés de 500 m, ils ne sont dessinés qu'à moins de 900 m (450 m en rendu léger ou au téléphone) |
| Éléphant, Carrousel, grues, Anneaux, Palais de justice, bateaux | modelés dans Blender d'après leurs dimensions au LiDAR et la photo aérienne |
| Maison Radieuse, mairie, églises Saint-Pierre et Saint-Paul de Rezé | modelées dans Blender (`blender_reze.py`) : volumes au LiDAR. Aucune photo libre ne montre la Maison Radieuse ni la mairie : la répartition des couleurs, les pilotis, les fenêtres et les portes sont supposés |
| Églises et monuments du centre et de l'anneau, gare, palais Dobrée | modelés dans Blender (`blender_*.py`) : volumes au LiDAR, dessin d'après les photos de rue. La façade de Saint-Clément, en travaux sur les photos, et une partie des fenêtres de Dobrée sont supposées |
| Marché de Talensac, hôtel de ville de Nantes | modelés dans Blender (`blender_ville.py`). Talensac : nef voûtée en trois paliers, bas-côtés en gradins, auvent et bouts à pans coupés aux cotes du LiDAR ; nombre de boutiques, rideaux et place des trois entrées latérales supposés ; aucune enseigne dessinée. Hôtel de ville : le volume, les toits et la place de chaque mur restent ceux reconstruits au LiDAR (`ville_releve.py` les relit) ; seule la composition des murs est redessinée d'après les photos de rue déjà relues (soubassement de granit, baies cintrées, grandes croisées, pilastres sur la cour et les bouts d'aile, grille de la cour d'honneur). Le nombre et la place des fenêtres sont supposés (une travée tous les 3,3 m environ), les lucarnes et les souches manquent, et un pan que le calcul des toits montait à 37 m dans les arbres du nord-est est ramené à 29,5 m. Seul le corps historique autour de la cour est refait |
| Préfecture, Cité des Congrès | modelées dans Blender par le même habillage (`blender_ville.py`, sur le relevé de `ville_releve.py`) : volume, toits et murs du LiDAR, composition redessinée. Préfecture (palais de la Chambre des comptes et son aile) : soubassement de granit qui rattrape les 3 m de pente entre le quai et la cour, deux étages de hautes fenêtres, avant-corps au milieu des deux grandes façades ; le nombre de fenêtres, les quatre colonnes et le fronton de chaque avant-corps sont un dessin type, les escaliers du quai manquent. Cité des Congrès (grande halle, aile nord, auditorium rond, cage de scène) : murs lisses à bandeaux vitrés filants ; seules quelques photos montrent la cage de scène et le bas de l'auditorium, tout le reste des façades est supposé, et aucune enseigne n'est dessinée |
| Palais de la Bourse | même habillage (`blender_ville.py`) : volume et toits du LiDAR ; péristyle de dix colonnes au sud-ouest (le mur relevé devient l'entablement, le vrai mur est reculé de 3,6 m, valeur supposée), soubassement de granit, deux étages de fenêtres d'après les photos de rue. Les colonnes reprennent un modèle corinthien alors que les vraies sont ioniques ; la façade sur la place du Commerce est supposée ; les statues manquent |
| Quais de la gare | `quais_releve.py` puis `blender_ville.py` : emprise des huit quais d'OpenStreetMap, posés à l'altitude du sol LiDAR ; six abris de quai, contour et hauteur relevés au LiDAR (ce qu'il voit entre 2,8 et 5,4 m au-dessus d'un quai, hors de la gare-pont). Poteaux supposés (un tous les 10 m sur l'axe), épaisseur de l'abri et nez de quai supposés. Les rails ne sont pas modelés : aucune source ne les place mieux que la photo aérienne peinte au sol |
| Hangar à bananes | dessiné à la main dans `blender_ville.py` sur les cotes du LiDAR : 171 m de long, toit plat à 6,25 m, bande basse du côté est, bloc plus haut au bout sud, quatre files de lanterneaux. Le mur est (portes étroites, fenêtres) suit la seule photo de rue relue ; les baies vitrées du côté de la Loire et les pignons sont supposés ; ni enseignes ni terrasses |
| Mémorial de l'abolition de l'esclavage | `blender_ville.py` (dehors), `interieurs/lieux/memorial.js` (le passage, à visiter), `creux.js` (le sol ouvert, les marches, les plaques). Mesurés : la cour, 4 m sous l'esplanade, la pente du verre (45°), les poutres et leur pas de 3,95 m (LiDAR) ; la longueur du verre, les volées de 25 marches, le tracé du passage (OpenStreetMap). Hauteur du verre hors du sol, environ 1,4 m, et couleurs : photos Panoramax de 2024 (CC BY-SA 4.0), consultées et non reprises. Supposés : largeur du passage, piliers, muret, salle du fond, édicule, nombre et place des plaques du sol. Les textes du verre ne sont pas recopiés, sauf l'article 4 de la Déclaration universelle ; « Liberté » y est en 28 langues, contre 47 en vrai |
| CHU Hôtel-Dieu, Muséum d'histoire naturelle | même habillage sur le relevé LiDAR (`blender_ville.py`). CHU : seule la grande croix de 44 m est refaite ; aucune photo de rue relue ne la montre, tout le dessin des façades est donc supposé (un bandeau vitré par étage de 3,6 m, des trumeaux tous les 3,2 m). Muséum : soubassement, deux étages de fenêtres droites et corniche d'après les photos de rue ; nombre de fenêtres, porte sur le square et façades sur cour supposés ; chaînes d'angle et oculus absents |
| Serres du Jardin des plantes, Manufacture des tabacs | même habillage sur le relevé LiDAR (`blender_ville.py`). Serres : le Palmarium et deux serres basses, entièrement vitrés sur un muret ; le choix de ces trois bâtiments vient de la photo aérienne (toits clairs et nervurés), le vitrage est supposé. Manufacture : corps principal et quatre ailes, rez-de-chaussée à baies cintrées et deux étages de fenêtres droites d'après les photos de rue ; nombre de fenêtres et façades sur cour supposés ; passerelles rouges, lucarnes et souches absentes |
| Lieu Unique, lycée Clemenceau | même habillage sur le relevé LiDAR (`blender_ville.py`) ; la place et le nom de ces lieux viennent d'OpenStreetMap. Lieu Unique : enduit gris à bandeaux et bardage à lames de verre du mur sud d'après les photos de rue, grandes baies d'atelier supposées ; la tour LU reste un modèle à part. Lycée : aucune photo relue, tout le dessin des façades est supposé (trois rangs de fenêtres droites) |
| École d'architecture, École des beaux-arts | même habillage. École d'architecture : ossature de béton et parois translucides d'après les photos de rue ; hauteur des étages et trame supposées, rampe et terrasses non détaillées. Beaux-Arts : sheds et pignons en dents de scie du LiDAR, habillage translucide et rez-de-chaussée vitré d'après les photos. À cette occasion, `ville_releve.py` reprend tous les morceaux d'un mur et non plus le seul plus grand : cela referme des pans qui manquaient au CHU, à la Manufacture, au Muséum et au lycée |
| Gare de l'État, médiathèque Jacques-Demy | même habillage. Gare de l'État : ancienne façade à baies cintrées au sud, extension sombre à fenêtres étroites, d'après les photos de rue ; pavillon central non détaillé. Médiathèque : murs blancs, arcades et grandes baies sombres d'après les photos du quai ; façades sur cour supposées, verrière de l'entrée absente |
| Stade Marcel-Saupin, palais des sports de Beaulieu | Saupin est dessiné à la main : tribune nord et pente de son toit mesurées au LiDAR, emprise du terrain prise dans OpenStreetMap (`osm_plat.json`, 0,7 Mo, téléchargé le 23 décembre 2026 : terrains, pistes, bassins, pontons, cales) ; lignes, buts, gradins et nervures du toit sont un dessin type, les mâts d'éclairage manquent. Palais des sports : volume du relevé, bardage sombre et bandeaux vitrés supposés |
| Ancien palais de justice, porte Saint-Pierre | même habillage. Palais : soubassement, étage noble, attique, pilastres et corniche d'après les photos de rue ; avant-corps à colonnes supposé, groupe sculpté absent. Porte : moellons sombres, passage voûté et fenêtres à encadrement clair d'après les photos ; mâchicoulis et tourelle non détaillés |
| Musée Jules-Verne, église Sainte-Anne, CAP 44 | même habillage, sans photo de rue relue : volumes et toits du relevé ; enduit et fenêtres du musée, baies en plein cintre de l'église, ossature à bandes vitrées de CAP 44 sont supposés, et chaque fiche le dit |
| Hôtel de Région, immeuble CGA, conservatoire, Saint-Jacques de Pirmil, chapelles de l'Oratoire et de l'Immaculée-Conception | même habillage, sans photo de rue relue : volumes et toits du relevé, bandes vitrées et baies supposées |
| Cinquième lot de dix (v64) : gymnases Jean-Yves-Leroy, La Similienne, Pré-Gauchet, du Port-au-Blé et Julien-Douillard, complexe sportif de Malakoff, halle de tennis, théâtre municipal de Rezé, piscine Victor-Jara, médiathèque Diderot | même habillage, sans photo de rue relue : volumes et toits du relevé ; bardages, béton et bandes vitrées supposés. Seuls des équipements sont remodelés : les immeubles d'habitation gardent les façades de la maquette |
| Quatrième lot de dix (v63) : douze statues dessinées une à une (Jeanne d'Arc à cheval, Cassard, Briand, les deux Anne de Bretagne, Arthur III, Clisson et Du Guesclin, la Délivrance, De Gaulle, Jules Verne enfant et le capitaine Nemo, Henri le Navigateur) | place d'OpenStreetMap, hauteur du LiDAR quand il l'a mesurée ; socle, pose et attributs dessinés de mémoire, en formes simples : la fiche dit que le dessin est simplifié. Vues dans la page : Clisson, Du Guesclin, Jeanne d'Arc ; les autres ne l'ont pas été une à une |
| Troisième lot de dix (v62) : église Saint-Marc, chapelle Notre-Dame-de-Bonsecours, monastère Sainte-Claire, ancienne chapelle du Martray, La Psalette, cinéma Katorza, Centre chorégraphique national, théâtre Beaulieu, gymnases Gaston-Turpin et Sully | même habillage, sans photo de rue relue : volumes et toits du relevé, matières, baies et fenêtres supposées ; six églises de la liste sont hors des carrés livrés et attendent l'extension |
| Deuxième lot de dix (v61) : Grue noire de Chantenay, 13 mâts et pylônes, un château d'eau, 53 bassins des parcs, 555 escaliers marche par marche, 180 m de remparts, monument aux morts de 1870, Orangerie du Jardin des plantes, château de la Persagotière, Ateliers de Bitche | places et tracés d'OpenStreetMap (2,8 Mo téléchargés), hauteurs et sols du LiDAR ; formes types ; le faux « bateau » que le relevé voyait sous la grue est retiré ; cheminées et mâts pris dans un bâtiment non dessinés |
| Premier lot de dix (v60) : Halle 6, Trempo, sucrerie Béghin-Say, manoir de la Touche, piscines Léo-Lagrange et de la Petite-Amazonie, temple protestant, église Sainte-Madeleine, gare de Rezé Pont-Rousseau, Auditorium de Rezé | même habillage, sans photo de rue relue : volumes et toits du relevé ; brique, bardages, bandes vitrées, fenêtres et baies supposés, le bleu de Béghin-Say repris de mémoire |
| Couleurs des maisons de Trentemoult | la vraie quand une photo montre la maison. Sinon, sept fois sur dix, une teinte tirée au sort parmi douze vues sur les photos du village ; les autres gardent une couleur ordinaire |
| Trottoirs | aucun relevé public n'en donne le contour : bande calculée le long des chaussées de la BD TOPO, jusqu'aux façades proches ; largeur approchée, bordure de 12 cm |
| Sol redessiné (les 348 carrés de la partie détaillée) | terrain du LiDAR, bosses de moins de 40 m² effacées et murs de soutènement redressés ; chaussées : axes et largeurs de la BD TOPO ; places et nature du revêtement : OpenStreetMap ; teintes, taille et sens des dalles : types ; limite de l'espace piéton supposée hors des places dessinées ; jardins familiaux, cimetières, vergers et vignes (OpenStreetMap) laissés à la photo, sauf leurs allées |
| Passages piétons, arceaux à vélos, toilettes, places de stationnement | position réelle, Nantes Métropole ; les voitures garées sont tirées au sort |
| Bancs, corbeilles, potelets, abris, feux, boîtes aux lettres | position réelle, OpenStreetMap ; un modèle type par sorte d'objet |
| Terrasses de café, quais de tram, manèges, kiosques | relevés d'OpenStreetMap ; une terrasse sans contour est posée devant la façade de l'établissement (emplacement supposé) ; largeur des quais et abris : modèles types |
| Bateaux, pontons, trains, poteaux et portiques des voies | relevés dans le nuage de points du LiDAR (`jumeau_objets.py`) : place, taille et silhouette réelles, le jour du vol ; teintes de la photo aérienne ; détail dessiné |
| Statues, œuvres d'art, monuments | position et nom : OpenStreetMap ; hauteur au LiDAR quand il les voit ; forme type, sauf douze œuvres et lieux connus au dessin simplifié (fontaine de la place Royale, colonne Louis XVI, monument des Cinquante Otages, miroir d'eau…) |
| Monuments des cimetières | contours de la BD TOPO ; chapelles, stèles et tombes hautes relevées au LiDAR, en boîtes simples |
| Abris, auvents, hangars absents de la carte | plus dessinés depuis la v95 : vus au LiDAR seulement, non validés |
| Feuillage selon la saison, arbres penchés par le vent | illustration : calendrier moyen des feuillus à Nantes, pas une observation ; la force et la direction du vent, elles, sont celles de la météo |
| Fenêtres éclairées, promeneurs | illustration |
| Météo « en direct » | Open-Meteo ; les autres temps sont choisis à la main |

## Refaire la maquette

La ville est découpée en 348 carrés de 500 m (`CADRES` dans `cartes/jumeau/preparer.py`) : 23 pour l'île, 27 pour le centre, Pirmil et la butte Sainte-Anne (`v`, `b`, `p`), 24 pour le nord de Rezé (`r`), 34 pour l'anneau du centre (`n` : Hauts-Pavés, Saint-Félix, Saint-Donatien, Malakoff), 8 puis 29 pour le sud de Rezé, 43 pour Saint-Sébastien-sur-Loire et 160 pour les quatre lots de Nantes (`s` et `m`, au niveau intermédiaire, voir « Étendre à la métropole »). Un bâtiment à cheval reste au carré livré le premier. Chaque commande se relance telle quelle et reprend où elle en était.

```bash
.venv/bin/python -I telechargement/download_metropole.py wfs # bâtiments, rues et eau de la BD TOPO
.venv/bin/python -I telechargement/lidar_brut.py relief      # MNS et MNT à 50 cm
.venv/bin/python -I telechargement/lidar_brut.py buses       # referme deux fausses tranchées du MNT, à relancer après « relief »
.venv/bin/python -I telechargement/lidar_brut.py lidar       # les dalles de points
.venv/bin/python -I cartes/jumeau/ile.py volumes             # emprises, toits, contrôle
.venv/bin/python -I cartes/jumeau/ile.py rives               # une seule rive pour toute la ville
.venv/bin/python -I cartes/jumeau/ile.py sol                 # terrain, photo, arbres
.venv/bin/python -I telechargement/panoramax_ile.py liste <zone>    # puis « choix » et « photos »
.venv/bin/python -I cartes/jumeau/facades_ile.py <carrés>    # photos redressées, murs composés
.venv/bin/python -I cartes/jumeau/relecture.py planches <dossier> <carrés>     # à relire à l'œil : visages, plaques, défauts
.venv/bin/python -I cartes/jumeau/relecture.py range <notes.json> <carrés>
.venv/bin/python -I cartes/jumeau/facades_ile.py <carrés>    # refait les murs refusés
.venv/bin/python -I cartes/jumeau/ile.py assemble            # fichiers de la page
.venv/bin/python -I cartes/jumeau/interieurs.py              # intérieurs, dans l'ordre des bâtiments assemblés
```

`assemble` refuse un carré dont les photos n'ont pas été relues.

`roofer` se place dans `data/outils/roofer/`. Les façades, les ponts, les arbres et le paysage lointain ont chacun leur script dans `cartes/jumeau/` ; l'en-tête de chacun dit ce qu'il lit et ce qu'il écrit.

Deux choses se règlent sur toute l'île et non carré par carré. La rive est un seul contour, tracé sur les masques d'eau réunis (`sol.py`, étapes `masque` et `rive`) ; le LiDAR classe parfois en eau une pelouse synthétique, donc une eau trop haute n'est gardée que si la carte de l'IGN ou l'écho du fleuve la confirme. La clarté du sol est accordée d'un carré à l'autre par leurs bords communs (`raccord.py`) : 0,9 % d'écart moyen, 8 % au pire (un bord entre Pirmil et l'île) ; 3,3 % au pire à Rezé. `raccord.py r20 r21…` n'accorde que ces carrés et laisse leur teinte aux autres, déjà assemblés. `ile.py assemble` sans carré réaccorde et réassemble toute la ville. `ile.py refait <carré>` refait le sol d'un carré déjà livré.

## De quand datent les données
Les données n'ont pas toutes le même âge. Le bouton « Sources » de la page donne la date de chacune, et la légende d'une couche rappelle les siennes. Les principales :

- **Relief, toits, arbres :** LiDAR volé les 21 et 23 mars et le 12 avril 2024.
- **Couleur du sol et des toits :** photo aérienne du 15 mai 2025.
- **Bâtiments, rues, rails, eau :** BD TOPO, édition du 15 septembre 2026.
- **Vraies photos de façades :** prises du 1er avril 2025 au 28 octobre 2026.
- **Horaires des trams et des bus :** valables du 3 décembre 2026 au 7 mars 2027.
- **Les plus anciennes :** bois dessinés d'après des photos de 2009, zones humides inventoriées de 2009 à 2014, carte des remontées de nappe de 2018.

Tout est dans le registre `app/scripts/jumeau_sources.json`. Une date que nous n'avons pas pu prouver n'y figure pas, ou sa réserve dit qu'elle est déduite.

## Mettre à jour

**En direct, sans rien faire.** La page relit elle-même la Loire, la Sèvre, la météo, la fluidité des axes et les retards des trams et des bus. La prévision de la Loire est relevée par un robot du projet, toutes les 4 à 14 heures.

**Une commande par source.** `jumeau_maj.py` dit ce qui a vieilli, puis met à jour ce qui peut l'être simplement.

```bash
.venv/bin/python -I app/scripts/jumeau_maj.py controler           # qui a publié plus récent ? (une minute, rien n'est téléchargé)
.venv/bin/python -I app/scripts/jumeau_maj.py plan gtfs_naolib    # ce qui serait téléchargé et relancé
.venv/bin/python -I app/scripts/jumeau_maj.py maj gtfs_naolib     # le fait
.venv/bin/python -I app/scripts/jumeau_maj.py dates               # réécrit seulement les dates montrées par la page
.venv/bin/python -I app/scripts/jumeau_maj.py essai               # vérifie la commande « maj » avec une source fictive
```

`maj` garde l'ancienne version dans `data/jumeau/avant/`, télécharge, compare la taille et le nombre d'objets, relance les étapes et le vérificateur, puis lance `jumeau_avant_publication.py`. Si une seule de ces étapes échoue, l'ancienne version est remise. Elle refuse de commencer si la maquette ne passe déjà pas son vérificateur, par exemple pendant l'ajout d'un quartier.

| Mise à jour | Sources |
|---|---|
| Simple, avec `maj` | adresses, lieux nommés, monuments historiques, horaires des trams et des bus, comptages de vélos, énergie, PLUm, arbres, bois, haies, zones humides, sites naturels, lieux frais, argiles, nappes, installations classées, plans de prévention des inondations, repères de crue |
| À la main, un script est à corriger d'abord | BDNB, recensement, revenus, prix de vente, contours des quartiers, équipements, zones climatiques, îlot de chaleur, bruit, crues passées |
| Lourde, jamais lancée toute seule | LiDAR, relief, photo aérienne, occupation du sol, bâtiments, rues et rails, eau, lampadaires, photos de rue, horaires des trains |

Pour les deux dernières lignes, `plan <source>` donne la marche à suivre.

**Carré par carré, pour les bâtiments.** L'IGN publie une nouvelle BD TOPO tous les trois mois. La commande suivante compte les bâtiments créés ou modifiés depuis notre édition, puis donne les carrés à refaire et leurs commandes. Elle ne voit pas les bâtiments retirés.

```bash
.venv/bin/python -I app/scripts/jumeau_maj.py carres
```

Le 23 décembre 2026, aucun bâtiment n'avait changé depuis notre édition.

**Contrôle du 30 décembre 2026.** 34 sources sont à jour, 5 ont une version plus récente, 54 sont en direct ou ne se vérifient pas en ligne. Les cinq : les adresses, les monuments historiques, les prix de vente (premier semestre 2026), les débits et la pluie des crues passées. La carte des bâtiments est toujours celle du 15 septembre. Rien n'a été téléchargé.

## Comment la page charge la ville

`app/site/jumeau/carres.js` affiche d'abord toute l'île en version légère, puis remplace les carrés proches par leur version détaillée. Les images existent en trois tailles (1024, 2048 et 4096 px) et la plus fine n'est chargée que de près.

## Ce qui reste imparfait

- Le sol est redessiné sur les 348 carrés de la partie détaillée. Autour, c'est encore la photo aérienne sur le relevé laser : floue et un peu bosselée quand on marche. Voir « Le sol redessiné ».
- 1 791 toits sur 124 759 s'écartent de plus d'un mètre du LiDAR : bâtiments à plusieurs niveaux, ou changés depuis. Dans les 108 carrés du niveau complet, c'est 488 sur 40 337. Leur fiche le dit.
- 2 594 bâtiments sont de simples volumes, dont 767 dans les 108 carrés du niveau complet : plus récents que le vol, ou trop mal vus pour en refaire le toit. Il manque encore environ 160 petits abris.
- Les vraies photos couvrent environ 1 % de la surface des façades (2 à 3 % dans le centre et sur l'île) : environ 2 100 murs. Le reste est composé ou dessiné : l'allure est plausible, ce n'est pas le vrai mur. Quelques photos restent molles et quelques murs voisins n'ont pas la même teinte.
- Aux raccords entre carrés, les deux côtés diffèrent de plus de 10 cm sur 194 m, pour 91,6 km mesurés : l'écluse du canal Saint-Félix, où l'eau change de niveau, et quelques mètres de berge ou de rue.
- À Rezé, les vraies photos ne couvrent que 0,1 % des façades : 27 murs. Presque toutes les photos libres y viennent de caméras embarquées, dont l'orientation n'est pas fiable. Le reste est dessiné.
- Entre Rezé et Nantes, le sol se raccorde sans marche à terre ; les fonds du fleuve diffèrent, sous l'eau.
- Les dix derniers mètres du pont de la Morinière sont pris dans le terrain. Les sacristies de Saint-Paul recoupent un peu l'église modelée.
- Le pont Anne-de-Bretagne est l'ancien, sans les travaux ni le nouvel ouvrage.
- Hors de l'île, les murs ont une couleur supposée et les petites annexes sont omises.
- Les modèles 3D se chargent compressés (`.glb.bin`, du gzip lu par la page).

## Trois rendus

Au premier usage, la page s'ouvre sur l'île Feydeau et Commerce, vus du sud, en direct, avec tout ce qui fait vivre la ville : « Circulation » (trams, bus, voitures, vélos, piétons), « Tram et bus », « Services et équipements », trottoirs et mobilier. Elle s'ouvre en rendu détaillé sur un ordinateur, en rendu normal (« léger » dans le code) sur une petite machine (quatre cœurs ou moins, ou 4 Go de mémoire ou moins, quand le navigateur le dit), et en rendu économe au téléphone, pour ne pas ramer. Un choix dans la barre change de rendu sans recharger la page ; ce choix, et celui de retirer une de ces couches, sont gardés dans le navigateur pour la fois suivante. `/jumeau/?rendu=detaille`, `?rendu=leger` ou `?rendu=econome` l'emporte. Ce que l'économe retire est dit plus bas (« Trois rendus (v64) »).

| | Détaillé | Léger |
|---|---|---|
| Finesse de l'image | jusqu'à 1,6 point par pixel | 1 |
| La Loire | reflète la ville, redessinée une seconde fois | reflète le ciel |
| Page au repos | l'eau bouge en continu | rien n'est recalculé, sauf la pluie et la neige |
| Images par seconde | celles de l'écran | 30 au plus |
| Quartiers en détail | jusqu'à 900 m | jusqu'à 380 m |
| Ombres | pendant le mouvement | à l'arrêt |

Mesuré le 23 décembre 2026 sur un Mac M4 déjà occupé par d'autres calculs, fenêtre de 1024 × 768 : une image prend 17 ms au lieu de 48 devant les Machines, 24 au lieu de 80 au-dessus du centre. Les photos de sol, de toits et de façades prennent 341 Mo au lieu de 1 559, et 134 au lieu de 1 045 (estimation d'après la taille des images).

Le réglage est dans `rendu.js` ; `carres.js`, `scene.js` et `circulation.js` le lisent à chaque usage.

## La métropole entière

Autour de la maquette détaillée (9 km de côté), la page montre les 24 communes de Nantes Métropole en version légère : le relief, la photo aérienne, les cours d'eau, les bâtiments en volumes simples, les arbres, quinze grands ponts, les limites et les noms des communes. « Aller à… », « Toute la métropole » montre tout d'un coup. Tout cela est toujours affiché : le menu ne permet plus de retirer les communes depuis la v85. Au-delà des 24 communes, le sol est grisé et reste sans bâtiments ni arbres.

### Ce qui est mesuré, supposé, imaginé

| Élément | Mesuré | Supposé ou imaginé |
|---|---|---|
| Relief | modèle de terrain de l'IGN au pas de 2 m, simplifié | sous l'eau, le fond et la pente des berges sont supposés |
| Couleur du sol | photo aérienne de l'IGN, à 4 m par point (2 m le long de la Loire, de l'Erdre et de la Sèvre) | |
| Eau | rives de l'IGN, altitude des plans d'eau ; la Loire suit le niveau de la page et monte vers l'amont, d'après le relief relevé dans son lit | en crue, la Loire monte dans son lit mais ne déborde pas hors de la maquette détaillée |
| Bâtiments | 161 694 emprises de la BD TOPO, avec leur hauteur ; 61 949 toits à deux pans dont la hauteur du faîte est connue | 4 788 hauteurs inconnues (2,8 %) : 3 m, 6 m au-delà de 300 m², davantage sur un terrain en pente, 9 m au plus. Forme des toits, couleurs, fenêtres. 8 170 constructions de moins de 4 m² sont laissées de côté |
| Arbres | les zones boisées de CoSIA (IGN) | la place, la taille et la teinte de chaque arbre sont imaginées |
| Grands ponts | tracé de la BD TOPO ; altitude et largeur du tablier au LiDAR HD ; à Mauves, hors de nos relevés, altitudes de la BD TOPO | ce que les sources publiées ne donnent pas : place des piles, épaisseur du tablier, garde-corps, teintes. La fiche de chaque pont le dit |
| Communes | contours de l'IGN et de l'INSEE, simplifiés à 10 m ; habitants : recensement 2023 ; mairies : base des équipements de l'INSEE | |

Le pont de Cheviré mesure 1 562 m d'une culée à l'autre, comme la longueur publiée. Ses 21 piles viennent du compte publié (9 au nord, 12 au sud) ; neuf ont été calées sur leur ombre dans la photo aérienne.

### Refaire

```
.venv/bin/python -I cartes/jumeau/metropole.py tout           # ou une étape : sol photo eau bati arbres controle
.venv/bin/python -I cartes/jumeau/ponts_metropole.py          # les quinze ponts
.venv/bin/python -I app/scripts/jumeau_communes.py            # limites, noms et fiches ; « verifier » : le contrôle seul
```

Rien n'est téléchargé : tout vient de `data/`. Dans la page, `metropole.js` charge et affiche, `metropole_ponts.js` pose les ponts, `metropole_communes.js` trace les limites et les noms. `scene.js` les lance après le premier affichage ; s'ils échouent, la maquette détaillée marche sans eux. À publier ensemble : ces trois fichiers, `carres.js`, `scene.js`, `couches.js`, `recherche.js`, `style.css`, `couches/communes.json`, `couches/dates.json` et le dossier `tuiles/metropole/`.

### Poids et distances

21,6 Mo sur le disque, en 696 fichiers : photos 14,5, bâtiments 3,7, relief 2,0, arbres 0,8, eau 0,35, ponts 0,25. Le premier affichage du terrain en demande 1,3 Mo ; le reste arrive par pavés de 2 250 m.

| Visible jusqu'à | Détaillé | Léger | Économe |
|---|---|---|---|
| Relief fin | 6 km | 3,8 km | 2 km |
| Tous les bâtiments | 2,8 km | 1,8 km | 1,1 km |
| Grands bâtiments | 8 km | 5 km | 2,6 km |
| Arbres | 6 km | 1,8 km | 1,1 km |

Mesuré le 24 décembre 2026 sur un Mac M4 occupé par d'autres calculs, rendu détaillé, 1600 × 900 : 10 ms par image au-dessus d'Orvault, 17 ms au-dessus de Saint-Herblain, à 2 300 m de haut.

Le raccord avec la maquette détaillée est à moins de 6 cm sur 95 % de son tour, 12 cm au plus. Au centre-ville, la même vue avec et sans la métropole ne diffère que par le feuillage qui bouge (0,07 % des points), hors un carré qui était en détail dans une vue et pas dans l'autre.

### Défauts connus

- De près, la photo du sol est floue et les murs sont tous du même dessin : ces communes sont faites pour être vues du ciel. Les églises, châteaux et silos sont de simples blocs.
- Sur un terrain très en pente, 511 bâtiments ont un côté du toit au ras du sol ou dessous. Leur hauteur est mesurée d'un autre côté : elle n'a pas été changée.
- Les couches d'information (bruit, sols, crues…) s'arrêtent au bord du carré de 9 km. Leur légende le dit. « Délinquance enregistrée » et « Moustique tigre » couvrent les 24 communes.
- L'extrémité sud du pont de la Beaujoire dépasse du sol d'environ un mètre : le relief est plus grossier de ce côté du raccord.
- Les ruisseaux étroits (la Chézine, le Cens) ne sont visibles que sur la photo. Dans la bande nord de la maquette détaillée, le lit de l'Erdre n'est pas creusé.
- Au fond d'une carrière plus basse que la Loire, le visiteur à pied reste à la hauteur du fleuve.
- Les parois de la carrière de Bouguenais gardent de fines rayures. La nuit, les limites des communes restent très blanches au loin.
- En rendu économe, les arbres s'arrêtent net à 1,1 km : la limite se voit au-dessus d'un bois. En rendu léger, à 1,8 km.
- Peu de vie de près : voitures, vélos, trams, bus, trains et bateaux y circulent depuis les v80 et v81, mais ni voitures garées ni figurants.

## Étendre à la métropole : note de reprise

Objectif : les 24 communes modélisées, à un niveau intermédiaire partout où l'on habite, le niveau complet restant pour les centres et les lieux connus. Essai fait à Rezé le 24 décembre 2026 (v74), première commune terminée le même jour (v75), puis Saint-Sébastien-sur-Loire (v76) et Nantes, en quatre lots, de la v77 à la v82. Il reste 21 communes.

### Où l'on en est

- **Fait :** Rezé en entier. D'abord 8 carrés (`s1015` à `s1715`, v74), de la Trocardière à la Blordière : 4 208 bâtiments. Puis les 29 qui restaient jusqu'à la limite sud (`m6154` à `m6549`, v75), avec Ragon et le marché d'intérêt national : 8 691 bâtiments. Les cases de 500 m de moins de 20 bâtiments restent en version légère.
- **Fait aussi :** Saint-Sébastien-sur-Loire en entier, 43 carrés, 19 737 bâtiments (v76).
- **Ce qui est réel :** emprises, hauteurs, toits du LiDAR, relief, arbres, tracé des rues, teintes du sol et des toits.
- **Ce qui est supposé :** toutes les façades sont dessinées d'après l'époque et l'usage du bâtiment, aucune photo de rue. Au nord de Rezé, dans le carré vérifié, les photos ne couvraient que 0,5 % des murs.
- **Ce qui change par rapport au niveau complet** (`LEGERS`, dans `preparer.py`) : pas de photos de rue ni de relecture, façades à 9 cm par point sur une seule page, images du sol et des toits à 2048 points au plus.
- **Premier lot de Nantes :** 41 carrés autour du centre (Zola, Procé, Longchamp, Petit-Port, Doulon), dont un petit carré de Rezé au bord de la Loire ; 18 313 bâtiments (v77).
- **Deuxième lot de Nantes :** 40 carrés (le Breil, Chantenay, le Pont-du-Cens, le Landreau, Nantes Sud), 16 064 bâtiments (v78).
- **Troisième lot de Nantes :** 40 carrés (la Beaujoire et des quartiers du nord, de l'est et de l'ouest), 10 640 bâtiments (v79).
- **Quatrième lot de Nantes :** les 39 derniers carrés, 6 769 bâtiments (v82). Nantes est terminée : 160 carrés dans ces quatre lots.
- **Manquent dans ces 240 carrés du niveau intermédiaire :** les intérieurs imaginés, les objets que le LiDAR relève (bateaux, statues, jeux), les terrains de sport, les voitures garées. Lampadaires, bancs, murs et sols dessinés y sont. Pas essayé sur un vrai téléphone.

### Poids et temps mesurés

| | Niveau intermédiaire (29 carrés de la v75) | Niveau complet (108 carrés) |
|---|---|---|
| Poids publié par carré | 2,8 Mo en moyenne (3,4 pour les 8 premiers, plus denses ; 3,2 à Saint-Sébastien, 3,4 à 3,7 à Nantes) | 6,2 Mo en moyenne |
| Calcul | environ 1 h 35 après les toits et les façades : 68 min pour le sol, 14 de paysage lointain, 13 d'assemblage, de rues, de mobilier et de fiches | bien plus, avec la relecture des photos |
| Fichiers de travail sur le Mac | 0,3 Go par carré, presque tout recréable (`.las`) | |

Reste à faire, compté le 30 décembre 2026 dans les 21 autres communes : 392 carrés d'au moins 100 bâtiments, soit **environ 1,4 Go à publier** à ce poids ; 1 007 carrés à partir de 20 bâtiments. Le site entier pèse 1,8 Go aujourd'hui. L'hébergement gratuit de Firebase garde 10 Go, anciennes versions comprises : supprimer les anciennes versions dans la console au fil des lots. À ce rythme, compter environ 26 heures de calcul pour les 392 carrés. Le LiDAR à télécharger est de l'ordre de 25 à 35 Go (estimation : 105 Mo par dalle de 1 km), à effacer après chaque lot.

### Ajouter une commune

Un seul programme, `cartes/jumeau/communes.py`, choisit les carrés d'une commune et enchaîne les étapes. Il se relance tel quel et reprend où il en était.

```bash
.venv/bin/python -I cartes/jumeau/communes.py compte              # ce qui reste à faire, commune par commune
.venv/bin/python -I cartes/jumeau/communes.py choisit <commune>   # ses carrés d'au moins 20 bâtiments vont dans communes.json ; affiche leurs noms <c>
.venv/bin/python -I telechargement/lidar_brut.py lidar            # dalles LiDAR qui manquent, environ 100 Mo chacune
.venv/bin/python -I telechargement/lidar_brut.py dalles           # relief à 50 cm par dalles de 1 km
.venv/bin/python -I telechargement/mobilier.py complete <c>       # rues, clôtures, bancs, arceaux… autour de ces carrés
OUVRIERS=3 .venv/bin/python -I cartes/jumeau/communes.py calcule <commune>   # toits, façades, sol, assemblage, mobilier, fiches, clôtures, contrôle
.venv/bin/python -I cartes/jumeau/communes.py range <commune>     # une fois publiée : efface les nuages découpés et les dalles LiDAR devenues inutiles
```

Ensuite, regarder du ciel et à pied, en rendu détaillé et économe, avant de publier.

- **Noms.** Un carré de commune s'appelle `m<colonne + 60><rangée + 60>` : `m6154` est la colonne 1, rangée -6, comptées depuis le coin sud-ouest de l'essai (Lambert 93, 353 750 ; 6 687 600). `communes.json` garde l'ordre des communes : un bâtiment à cheval reste à la première. Ne pas changer cet ordre une fois une commune publiée.
- **La version légère s'efface sous un carré détaillé.** Le sol et les arbres légers disparaissent dans les cases de 500 m que `FAITS` (`matieres.js`) marque ; les bâtiments légers sont retirés un par un selon leur carré (`range`, dans `metropole.js`). Au bord, une bande ferme le jour entre les deux reliefs, vers le bas (`jupe`) et vers le haut (`leve`, refaite quand un voisin ou le relief léger change). Tant que le carré n'est pas chargé, la version légère reste : rien n'est à refaire dans `metropole.py` quand on ajoute une commune.
- **Les bâtiments de la BD TOPO** sont rangés une fois pour toutes par cases de 1 km (`autour`, dans `preparer.py`) : un carré ne lit que son voisinage.
- **Les très grands toits** (plus de 8 000 m²) gardent un écho LiDAR sur six : avec tous les échos, le marché d'intérêt national de Rezé ne sortait pas après quatre minutes ; il en prend moins d'une.
- **Refaire un carré après `range`** : retélécharger ses dalles (`lidar_brut.py lidar <carré>`), relancer `preparer.py <carré>`, puis `ile.py refait <carré>`. Les dalles du centre ne sont jamais effacées : les ponts s'y relisent.
- **Une étape qui échoue arrête la chaîne** : `communes.py calcule` ne continue pas sur un carré manquant. Le relancer reprend à l'étape qui a manqué ; ajouter `assemble` à la fin de la commande évite de refaire le paysage lointain s'il était déjà fait.
- **Trois carrés à la fois, pas plus, avec 16 Go de mémoire.** L'étape du sol prend jusqu'à 3 Go par carré ; à quatre, ou avec un autre gros calcul à côté, le Mac écrit sa mémoire sur le disque et tout va trois fois plus lentement. Garder 15 Go libres sur le disque.
- **La rive** se calcule carré par carré, puis se recolle : la mémoire ne dépend plus de l'étendue de la maquette.
- **Petits éperons dans le bras de Loire de Saint-Sébastien.** La version légère y garde deux ou trois langues de terre qui n'existent pas, là où le relief de l'IGN est tendu d'une rive à l'autre.
- **L'herbe dessinée et l'herbe de la photo.** Du ciel, la pelouse dessinée au pied des arbres faisait des taches olive sur les prairies de la photo, plus bleutées (vu sur le golf de Saint-Sébastien). Depuis la v76, `matieres.js` (`revetement`) garde la photo au-delà de 180 m là où elle est déjà verte, et de près réchauffe un peu l'herbe de la photo pour qu'elle rejoigne la pelouse dessinée.
- **L'eau sans écho.** Le laser ne renvoie parfois rien sur une eau lisse : le relief est alors tendu d'une rive à l'autre et le fleuve passe pour une plage. `sol.py` (`riviere`) reconnaît donc aussi comme fleuve une zone basse, sans écho de sol, qui touche l'eau de la carte de l'IGN. Trouvé dans le bras de Loire au nord de Saint-Sébastien. Le paysage lointain avait le même défaut, car la carte de l'IGN oublie des bras entiers à marée basse : `basses` (`alentour_ile.py`, aussi appelée par `metropole.py` vers l'amont) ajoute l'eau à moins de 60 cm au-dessus du niveau du fleuve, d'un seul tenant avec lui et à moins de 130 m du lit de la carte. Après un changement de cette règle, effacer `eau.pkl`, `niveaux.pkl`, `finesse.pkl` et `bord.pkl` de `data/jumeau/metropole/`, puis relancer `alentour_ile.py sol photo` et `metropole.py sol photo eau arbres controle` (25 min).
- **OpenStreetMap peut être débordé.** `mobilier.py complete` note dans `complete.json` ce qui est déjà obtenu : le relancer ne redemande que le reste. `communes.py calcule` le refait avant l'assemblage, et s'arrête s'il manque un relevé.
- **Fiches au clic** : hors des 9 km de côté du centre, la fiche d'un bâtiment n'a que la BD TOPO (hauteur, usage, date, étages), le lieu nommé qui l'entoure et l'adresse la plus proche, à moins de 20 m : ce n'est pas forcément la sienne. Un clic sur le sol donne la rue ou le lieu, la commune et l'altitude, dans les 24 communes. Ces noms viennent de `app/scripts/jumeau_lieux.py loin` (BD TOPO et Base Adresse Nationale) : 88 cases de 3 km, 1,5 Mo en tout, 63 Ko au plus, lues au premier clic. Rien à refaire quand on ajoute une commune. Les couches de couleur, elles, s'arrêtent toujours au centre.

### La suite, dans l'ordre

1. ~~Le reste de Nantes~~, fait le 28 décembre 2026 (v82). Ensuite, les communes qui touchent la ville (Saint-Herblain, Orvault, Bouguenais, Vertou, Les Sorinières, Basse-Goulaine, Sainte-Luce), puis les bourgs plus lointains.
2. ~~Le sol redessiné des 74 carrés complets qui ne l'avaient pas encore~~, fait le 28 décembre 2026 (v87).

## Mettre en ligne

La page est publiée avec le reste du site par `firebase deploy --only hosting`. Elle s'ouvre à `/jumeau-naoned` (réglé dans `firebase.json`) ; ses fichiers restent dans `/jumeau/`. Avant de publier, lancer `.venv/bin/python -I app/scripts/jumeau_avant_publication.py` : elle donne à chaque fichier changé une nouvelle adresse.

**Le volume gratuit (30 décembre 2026).** Le site est hébergé sans payer, avec deux limites de 10 Go qu'il ne faut pas confondre.

- **La place gardée : 10 Go**, anciennes versions comprises. Le site pèse 1,8 Go par version : garder trois versions au plus.
- **Le transfert : 10 Go par mois**, soit 360 Mo par jour. C'est tout ce que le site envoie, aux visiteurs comme à nos contrôles. Quand il est dépassé, le site ferme jusqu'au début du mois suivant (réponse 509). C'est arrivé en décembre 2026.

| Ce qui consomme le transfert | Poids | Avec 10 Go |
|---|---|---|
| Une première visite | environ 43 Mo (mesuré le 28 décembre 2026) | environ 230 dans le mois, 8 par jour |
| Relire tout le site après un envoi | 1,8 Go | 5 fois, et le mois est fini |
| Filmer ou photographier la page en ligne avec un navigateur vide | au moins une première visite à chaque lancement | à faire sur le Mac |

Nous n'avons pas le détail de ce qui a rempli le mois de décembre.

**La règle :** contrôler sur le Mac avant l'envoi ; en ligne, ne relire que quelques petits fichiers. Les films et les photos se font toujours sur le serveur local.

**Mises en ligne du 23 décembre 2026.** Firebase a refusé les déploiements à partir de la version 58 : le quota de stockage de l'hébergement gratuit (10 Go de versions gardées) était atteint. Une fois la place libérée dans la console Firebase, les versions 58 et 59 sont parties ensemble (43 fichiers comparés en ligne, tous identiques). Depuis, les travaux de dessin sont livrés par lots de dix : un commit, un push et un déploiement par lot.

La page s'installe sur l'écran d'accueil d'un téléphone (`jumeau.webmanifest`). Elle garde besoin du réseau : rien n'est mis de côté pour l'usage hors connexion. L'icône et la favicon, dans `icones/`, sont dessinées par `app/scripts/jumeau_icones.py`.

## L'eau : crues, bâtiments touchés, chemins de la pluie

La couche « Crues et inondations » rejoue les calculs de la page [/nantes](NANTES.md), heure par heure. Ce que la maquette y ajoute :

- **L'eau posée sur le relief fin.** Le calcul donne un niveau d'eau par case de 30 m. La page prolonge cette nappe de deux cases sous le relief LiDAR, qui dessine alors la vraie limite de l'eau.
- **Les bâtiments touchés.** Pour chacun des 80 711 bâtiments de l'emprise, `jumeau_couches.py pieds` relève le bas de son pied : le 10e centile du sol sur son contour, un point tous les 2 m, au LiDAR à 50 cm pour 77 % d'entre eux et à 2 m pour les autres. Un bâtiment est touché quand le calcul met de l'eau dans la case de 30 m de ce point et que cette eau dépasse le sol du LiDAR. Il se colore selon la hauteur d'eau, et sa fiche la donne.
- **Le bilan.** `jumeau_couches.py bilan` compte, à chaque heure, les bâtiments avec plus de 20 cm d'eau au pied et leurs habitants estimés. Crue de 1910, au plus fort : 4 900 bâtiments et environ 36 800 habitants dans les 9 km de côté de la maquette. La page refait le même compte, et les deux concordent.
- **La mer de 2100.** Deux situations de plus : l'hiver classique et la crue de 1910 avec la mer 1 m plus haut. Au plus fort, l'hiver classique passe de 31 à 503 bâtiments touchés, la crue de 1910 de 4 900 à 6 140 (environ 48 400 habitants). Elles sont calculées par /nantes (`?calcul=fin&ecrire-resultats=classique,1910&mer=1`, serveur local), puis rangées dans `data/jumeau/crues/`, hors du site.
- **Les chemins de la pluie** (thème « Eau ») : les axes de ruissellement de /nantes, 621 km de lignes dans l'emprise, plus larges quand plus de surface s'y écoule. Des tirets descendent vers l'aval.

**Limites.**
- Une case sèche pour le calcul ne compte jamais, même si une voisine est mouillée : un bâtiment bas, juste au bord de l'eau dessinée, peut donc rester « au sec ».
- Le pied vient du sol nu du LiDAR : une cave, un parking enterré ou un seuil surélevé ne sont pas connus.
- Les habitants sont une estimation (voir la couche « Habitants par bâtiment »), pas un comptage.
- Les chemins de la pluie viennent du relief seul, moyenné à 4 m : ni égouts, ni bordures de trottoir.

**La Loire en pente, la Sèvre et les berges** (`jumeau_couches.py sevre vase`).

- **La pente de la Loire.** Sur 6 809 jours communs, de 1999 à 2026, la pleine mer de la station de Bellevue (7,5 km en amont) dépasse celle du pont Anne-de-Bretagne d'autant plus que le débit est fort : rien en dessous de 300 m³/s, 0,95 m au-dessus de 5 000 m³/s. La page en tire une pente selon le débit de Montjean : nulle aux débits ordinaires, 9 cm par km vers 3 700 m³/s, 12 cm par km à 5 000 m³/s, 20 cm par km au plus. La nappe de la Loire penche d'autant autour du pont Anne-de-Bretagne, les bateaux suivent, et la fiche de la Loire donne la pente dès qu'elle atteint 2 cm par km.
- **La Sèvre derrière son barrage.** Le barrage de Pont-Rousseau (1995, trois vannes de 21 m) retient la Sèvre jusqu'à l'écluse de Vertou et s'ouvre aux bateaux autour de la pleine mer (EPTB Sèvre nantaise). La maquette coupe donc la Sèvre de la Loire à cet endroit (23 ha) et la tient à la plus haute des deux valeurs : le niveau de la Loire, ou 2,4 m. Un mur figure le barrage. Jusqu'à la v77, 1,7 ha manquait au carré `r71`, calculé avant que l'eau sans écho ne soit reconnue : on y voyait le lit.
- **Les berges de marée basse.** Un ruban de 20 m longe les 44 km de rives de la Loire. Il part du bord de l'eau le jour du vol LiDAR (2,15 m) et descend à -2,6 m, sous la plus basse mer : à marée basse, la rive découvre au lieu de tomber à pic.

**Limites.**
- La pente vient des pleines mers. À marée basse, seules Nantes et Mauves publient encore leur hauteur en direct : la pente dans Nantes n'est alors pas connue, et la maquette garde celle de la pleine mer. Le 23 décembre 2026 à marée basse, Mauves lisait 3,46 m de plus que Nantes, 17 km en aval.
- Le zéro de la station de Bellevue est relevé de 17 cm, par hypothèse : c'est ce qu'il faut pour que les pleines mers d'étiage soient de niveau entre les deux stations.
- La cote de retenue du barrage n'est pas publiée. Les 2,4 m sont une estimation : le barrage s'ouvre environ une heure avant la pleine mer, quand la Loire est entre 2,2 et 2,5 m par marée moyenne, et il reste fermé aux petites marées, dont la pleine mer monte à 2,3 m.
- Le barrage peut rester ouvert, en crue de la Sèvre notamment. Un jour de vol LiDAR, la Sèvre était à 1,4 m sur 3 km, comme la Loire à côté. La maquette ne sait pas quand il l'est.
- La station de Vertou mesure au-dessus de la chaussée de Vertou (3,19 m au plus bas en un mois, sans marée) : elle ne donne pas le niveau de la Sèvre dans la maquette.
- La pente des berges est imaginée, 1 pour 4, la même partout, quais compris. Aucun relevé ouvert ne donne le fond de la Loire dans Nantes ; sous les berges, il reste plat, à -4 m. La fiche des berges et celle du barrage disent ce qui est figuré.

**Essai du 23 décembre 2026 : la même pente dans le calcul des crues.** Le calcul de /nantes impose à la Loire une pente de 1,5 à 5 cm par km. Un interrupteur (`&pente=2`, hors de la page publiée) y met la pente mesurée, en trois tronçons jusqu'à Mauves. Deux crues ont été recalculées ainsi, rangées dans `data/jumeau/crues/`, hors du site :

| | Pente d'origine | Pente mesurée |
|---|---|---|
| Février 2026, 19 laisses : écart moyen | -0,10 m | +0,01 m |
| Février 2026 : moitié des écarts sous | 0,08 m | 0,06 m |
| Février 2026 : pire écart | 0,48 m | 0,20 m |
| Février 2026 : bâtiments touchés au plus fort | 64 | 90 |
| 1910, 6 repères : moitié des écarts sous | 0,44 m | 0,32 m |
| 1910 : pire écart | 0,60 m | 0,76 m |
| 1910 : bâtiments touchés au plus fort | 4 900 | 5 295 |

En 2026, l'erreur qui grandissait vers l'amont (jusqu'à -0,48 m à Saint-Sébastien) disparaît. En 1910, les repères de la Loire s'améliorent, sauf celui de Saint-Sébastien (de -0,43 à +0,33 m), et celui de la Sèvre se dégrade (de +0,60 à +0,76 m). Les crues publiées gardent la pente d'origine : les 19 autres calculs ne sont pas refaits.

**Cartes officielles et repères de crue** (`telechargement/inondation.py`, 1,5 Mo, puis `jumeau_couches.py officiel`).

- **Zones inondables des plans de prévention**, couche du groupe « Eau » : le PPRI Loire aval (2014) et celui de la Sèvre nantaise (1998), par hauteur d'eau de leur crue de référence. La maquette y compte 2 171 bâtiments, soit environ 10 600 habitants.
- **Repères de crue**, à ajouter par-dessus : 46 endroits et 48 niveaux nivelés, de 1866 à février 2026. Un disque marque la hauteur atteinte ; la fiche donne chaque niveau et, pour 2026 et 1910, celui de notre simulation au même endroit.

**Ce que ces mesures disent de nos simulations.**

| Comparaison | Résultat |
|---|---|
| Crue du 20 février 2026, 19 laisses nivelées | simulation 10 cm trop basse en moyenne ; la moitié à moins de 8 cm, au pire 48 cm |
| Scénario « crue de 1910 », 6 repères de 1910 | la moitié à moins de 44 cm, au pire 60 cm (c'est un scénario, pas une reconstitution) |
| Scénario 1910 face au PPRI de la Loire | 1 852 des 2 129 bâtiments des zones du plan sont touchés (87 %) ; le scénario en touche 2 700 de plus, hors du plan, par la pluie, l'Erdre et les ruisseaux |

Les écarts de 2026 suivent le fleuve : + 10 cm à Trentemoult, 0 à Pirmil, − 5 cm au quai André-Morice, − 30 à − 48 cm de Beaulieu à Saint-Sébastien. Sur ces 5 km, la vraie Loire penchait donc d'environ 60 cm de plus que celle du modèle : c'est la première chose à corriger.

**Limites de ces données.**

- Quatre niveaux de 2026 sont écartés : ils sont notés plus d'un mètre sous le sol, au même endroit qu'un autre niveau de la même crue.
- Deux repères sont datés du 1er août 2022, en pleine sécheresse : la date est sans doute celle de la pose. Elle est montrée telle que la base la donne.
- Les cotes de la crue de référence du PPRI Loire (une ligne tous les 5 cm, de 6,05 à 7,10 m) sont servies sans leur tracé ; l'archive MapInfo de 10 Ko les contient, mais il faut GDAL pour la lire.
- Les cartes du TRI de Nantes (crue fréquente, moyenne, extrême) ne sont pas utilisées : le service de Géorisques plafonne chaque réponse à 500 objets et rend une carte trouée à l'ouest de l'île. L'archive complète du département pèse 86,5 Mo.
- Fond de la Loire dans Nantes : aucun relevé ouvert ; le GIP Loire Estuaire en a un, sur demande écrite.

## Chercher une adresse

Le champ en haut de la page trouve les adresses, les rues et les lieux, puis y pose une épingle. `app/scripts/jumeau_recherche.py` prépare les 59 181 adresses de la Base Adresse Nationale que la caméra peut atteindre, dont 6 015 à Rezé (260 Ko). Tout se cherche dans le navigateur : le texte saisi ne part nulle part. Si un numéro manque dans la base, la page montre le plus proche et le dit.

## Bateaux, trains, œuvres d'art et cimetières

Le relief de la maquette ne garde que le sol, les bâtiments, les arbres et les ponts. `app/scripts/jumeau_objets.py` relit les 108 nuages de points pour y retrouver le reste, sans nouveau téléchargement (sauf le contour des cimetières, 44 Ko). `objets.js` le dessine. Ces objets font partie de la maquette : ils sont toujours affichés.

- **Sur l'eau :** 202 bateaux, dont 52 de plus de 15 m, et 127 pontons (tronçons d'OpenStreetMap compris) : les péniches de l'Erdre et du canal Saint-Félix, les ports de l'Erdre et de Trentemoult. Chaque bateau garde son contour, sa hauteur par tranche de 1,25 m (coque, cabine, mât) et les teintes de la photo aérienne. Ceux de la Loire montent avec la marée, ceux de la Sèvre suivent sa retenue. Depuis la v68, 119 amas du LiDAR pris à tort pour des bateaux (bords de quai, tabliers, arbres, tours du château) sont écartés, après examen de chacun sur la photo aérienne et la coupe du nuage ; un petit bateau réel est perdu vers (1489, -1180) et une vingtaine d'amas douteux sont gardés.
- **Sur les voies ferrées :** 10 trains (711 m en tout), 364 poteaux et 78 portiques de caténaires.
- **Statues, œuvres d'art et lieux connus :** 153 œuvres et monuments nommés d'OpenStreetMap, dont 43 à la hauteur mesurée. Depuis le 23 décembre 2026, ceux qu'OpenStreetMap relève en surface et non en point y sont aussi (statue de Cambronne, les deux « Éloges » de Philippe Ramette, L'absence…), avec la colonne Louis XVI, le miroir d'eau et le Dragon (`osm_lieux.json`, 0,1 Mo). Douze ont un dessin à eux, simplifié : Lunar Tree, Résolution des forces en présence, Le Pendule, On va marcher sur la lune, la fontaine de la place Royale (La Loire et ses Affluents), la colonne Louis XVI, le monument aux Cinquante Otages, Éloge du pas de côté, Éloge de la transgression, le miroir d'eau, le Dragon, L'absence. Leur place, et leur contour quand il est relevé, sont réels ; les proportions viennent de la hauteur mesurée (ou des 28 m qu'OpenStreetMap donne pour la colonne) ; le détail des figures est supposé.
- **Terrains de sport :** 174 terrains, pistes, gradins et pataugeoires de plein air d'OpenStreetMap (`osm_plat.json`, étape `terrains`) : 32 tables de ping-pong, 28 terrains de boules, 21 courts de tennis, 18 terrains de football, 18 terrains multisports, 13 de basket, 4 de rugby, 3 de handball, 12 pistes, 8 gradins, 6 skateparks, 4 pataugeoires. L'emprise est relevée et le sol vient du LiDAR. Depuis la v68, la dalle suit la pente : plan incliné, ou bombé pour les grands terrains (clés `px`, `py`, `pc`) ; seuls neuf sols, dont les six skateparks, restent en terrasses, et les pistes s'arrêtent au bord du terrain qu'elles entourent. 97 % de la surface est à moins de 20 cm du sol dessiné. Le 30 décembre 2026, le football de (363, -2563) a été reposé, entier, et celui de (903, 2804) retiré : trois bâtiments l'ont remplacé en 2025. Reste imparfait : le handball de (2751, 740), qui a deux niveaux en réalité ; la dalle prend la teinte du revêtement, ou celle de la photo aérienne pour un sol peint. Lignes, buts, filets, paniers, poteaux de rugby et marches des gradins sont un dessin type aux dimensions réglementaires, et la fiche le dit. Écartés : 2 terrains sous un toit, 3 en pente de plus de 1,5 m (dont la pataugeoire du Jardin extraordinaire), 5 dessinés deux fois, les 247 bassins de jardins privés. Les modules des skateparks et le sens des tables de ping-pong ne sont pas connus.
- **Pontons d'OpenStreetMap :** « bateaux » écarte ce qui est mince ou collé à la rive, donc les passerelles et les catways. L'étape `pontons` ajoute 71 tronçons de 40 m au plus (1 642 m) tracés dans OpenStreetMap et posés sur une nappe de la maquette : pontons A, B et C du port Saint-Félix, quais de l'Erdre, Trentemoult. La hauteur au-dessus de l'eau est celle du LiDAR (quart bas de MNS − MNT) ; à moins de 1,5 m le ponton flotte et suit sa nappe (62), plus haut c'est une estacade fixe (9). La largeur vient d'OpenStreetMap quand elle y est écrite ; sinon elle est supposée de 2 m, et la fiche le dit. Écartés : 22 tronçons à terre, 11 surfaces sans axe, 4 tronçons de moins de 3,2 m, 3 barges ou plates-formes bâties.
- **Jeux d'enfants :** 89 jeux dans 40 des 88 aires de jeux d'OpenStreetMap (étape `jeux`) : chaque volume de 0,8 à 6 m que le LiDAR voit hors sol dans une aire devient un jeu, à sa place, avec son emprise, sa hauteur et la teinte de la photo aérienne. La forme est un modèle type choisi d'après ses dimensions (tour à toboggan, balançoire, petit jeu). Les 48 autres aires n'ont rien de visible : jeux bas, ou cachés sous les arbres. Mâts (6) et clôtures (3) écartés.
- **Au téléphone (v64) :** la maquette d'abord. Le titre tient sur une ligne, la recherche est un bouton qui s'ouvre au toucher, les couches allumées défilent sur une ligne, la barre du bas ne montre que les points de vue, « Couches » et « ⋯ » (qui déplie l'heure, la météo, le rendu, la mesure et les sources) ; les boutons de zoom sont retirés (on pince). Vérifié dans l'aperçu en 375 × 812, pas sur un vrai téléphone.
- **Au téléphone (v65) :** la barre du bas ne garde que les trois points de vue et « ⋯ », qui ouvre une feuille de réglages (Couches, Mesurer, Sources, lieu, heure, météo, rendu) ; un choix ou un toucher sur la maquette la referme. La fiche est resserrée (note sur deux lignes, un toucher la déplie), les couches allumées sont de petites pastilles de 26 px, les étiquettes de la carte sont plus petites. Vérifié dans l'aperçu en 375 × 812.
- **Design d'ensemble (v67) :** audit à trois regards (téléphone, ordinateur, cohérence), puis une proposition relue et appliquée. Sur ordinateur, trois colonnes calées sur la hauteur mesurée du titre et de la barre (`--titre`, `--barre`) : le panneau « Couches » s'ouvre sous le titre, la fiche en haut à droite. Dans « Couches », la liste vient d'abord et chaque légende se replie sous sa couche. Au téléphone : trois rangs serrés en haut, un seul panneau en bas à la fois, fiche en lignes suivies avec « Lire la suite ». Les étiquettes de la carte évitent le titre et les commandes. Contrôlé dans l'aperçu à 375 × 667, 375 × 812, 768 × 1024, 1280 × 800 et 1440 × 900, sans chevauchement ; pas essayé sur un vrai téléphone, ni dans Safari ou Firefox.
- **Lampadaires (v68) :** l'inventaire complet est enfin dessiné : 10 289 mâts au lieu de 5 428, dont ceux de Rezé et des quartiers nord. C'était alors la seule partie détaillée ; depuis la v87, ils sont 38 008, dans toute la métropole. Comme la page n'affiche plus que les plus proches, une vue large demande environ 1,4 million de triangles de moins qu'en les dessinant tous (mesuré en rendu économe).
- **Film et images (v68) :** `filmer.mjs` photographie et filme la page image par image dans Chrome, `monter_film.sh` monte les plans de `film_presentation.json` ; mode d'emploi en tête des deux fichiers. Images du README : `film_images.json`.
- **Le film (29 décembre 2026, quatrième version) :** une minute, `docs/video/jumeau_teaser.mp4`. Tout ce que l'on voit vient de la page, sauf les titres, la liste des données, les transitions, le QR code et l'étalonnage des couleurs. Les scénarios défilent en images, avec la mention « Simulation, pas une alerte officielle ». La marée est celle du 26 décembre 2026, mesurée toutes les dix minutes par Hub'Eau au pont Anne-de-Bretagne (`teaser_maree.json`). Le ciel est choisi (il était couvert ce jour-là) et la pente des berges est imaginée.
  1. Les points : `teaser_nuage.py nuage.bin` (2,6 millions de vrais points sur plus de 800 millions).
  2. Les plans : `film_court.py` écrit `film_court.json`, puis `node cartes/jumeau/filmer.mjs film cartes/jumeau/film_court.json <dossier> http://localhost:8765/jumeau/ --large=1920 --haut=1080 --mp4=1 --nuage=nuage.bin --plan=<nom>`. Tous les plans suivent la même trajectoire de caméra, d'où les passages sans saut. Un lancement par simulation : après la foule, la carte graphique refuse parfois la page suivante.
  3. Le son : `film_court_son.py cartes/jumeau/film_court_voix son.wav`. Musique originale calculée en Python ; la voix est décrite dans `film_court_voix/LISEZMOI.md`.
  4. Le montage : `film_court_montage.py <dossier> son.wav docs/video/jumeau_teaser.mp4`. La liste des données vient de `couches/dates.json`, la même que la fenêtre « Sources » ; le script s'arrête si une source montrée dans le film disparaît. Celles arrivées depuis, comme la délinquance ou les moustiques, n'y figurent pas.
  5. Le QR code : `swift cartes/jumeau/teaser_qr.swift fait <adresse> cartes/jumeau/teaser_qr.png`, puis `lit <image>` sur une image du film pour vérifier qu'il se lit.
  - Les versions précédentes (« Et si… ? », 75 puis 100 secondes) restent dans l'historique ; leurs scripts sont `teaser.json`, `teaser_son.py` et `monter_teaser.py`, dont le nouveau montage reprend des outils.
- **« Nantes, jumeau numérique 3D », le film de présentation, version « du platane à la métropole » (31 décembre 2026) :** 1 min 46, `docs/video/jumeau_film.mp4`. Il remplace la version de 1 min 41 décrite juste après, dont il reprend six prises et les outils. Un seul fil : on clique sur un platane du château, on recule jusqu'à la ville, puis jusqu'aux 24 communes ; on pose des couches, on regarde ce que les données apprennent, on essaie, et l'on revient à l'arbre.
  - **Ton :** sobre. Voix de synthèse douce, musique de fond (piano, nappe de cordes, contrebasse), aucun effet de zoom. Une ligne de légende par plan : mesuré, calculé, simulé ou déclaré, ce que l'on voit, la source.
  - **La mémoire des mesures.** Un plan dit que les mesures sont gardées dans le temps, avec un exemple : les vélos comptés par jour, mois après mois depuis janvier 2020, sur les 20 compteurs présents sans interruption (un compteur ajouté en route ferait monter le total sans qu'il passe plus de vélos). La série vient du portail ouvert de Nantes Métropole, lue par `film_arbre_velos.py` et gardée dans `film_arbre_velos.json` ; la page, elle, rejoue huit journées de ces comptages. Les colonnes à l'image sont celles de la page, le lundi 18 juillet 2022 de 8 h à 9 h. « À venir : circulation automobile, trains, avions » est écrit au futur : rien de cela n'est encore gardé.
  - **Trois passages disent ce que les données apprennent.** Les îlots de chaleur : les sept zones les plus chaudes de la mesure du satellite du 29 juillet 2026, toutes des zones d'activités (toits et parkings), nommées avec leur commune. L'inondation : une rencontre entre grande marée, crue de la Loire, fortes pluies et vent venu de la mer, sur le scénario inspiré de 1910 qui additionne ces causes (`docs/MODELE_INONDATION.md`). Le bouchon vaseux : le risque d'eau trouble devant l'usine de la Roche, jour après jour en 2022, calculé, avec les 26 analyses mesurées ; le film ne dit jamais qu'un pompage a été gêné, la couche ne le sait pas.
  - **Un seul cas d'usage simulé : l'immeuble.** Avant de le construire, la page calcule l'ombre qu'il fera et le soleil qu'il retire (`simulation/immeuble.js`, `ombre.js`) ; le film ne dit rien de plus. La manifestation et l'incendie des versions précédentes n'y sont plus.
  - **Vérifié au lancement :** `film_arbre.verifie()` relit dans les fichiers de la page chaque chiffre dit ou écrit (le platane, les 126 lieux, les 99 sources, la température et la commune de chaque zone chaude, les jours et les analyses de 2022, la journée des compteurs de vélos) et s'arrête si l'un a changé.
  - **Refaire le film** (tout ce qui est lourd derrière `garde.py`, page servie sur `http://localhost:8765/jumeau/`) : `film_arbre.py` (le plan, écrit `film_arbre.json`), `film_arbre_voix.py` (la voix, notice dans `film_arbre_voix/LISEZMOI.md`), `film_arbre_tourner.py film <prise>` (les prises), `film_arbre_son.py --ecoute` (le son), `film_arbre_montage.py film` puis `controle` (le montage et sa relecture).
  - **À savoir :** les prises du centre-ville datent du matin du 31 décembre 2026 et ne sont pas retournées par défaut ; le montage en étire deux (`ETIRE` dans `film_arbre.py`) pour laisser la fiche du platane et le carton de fin plus longtemps à l'écran.
- **La version précédente du film de présentation (31 décembre 2026) :** 1 min 41, dans l'historique de `docs/video/jumeau_film.mp4`. Il s'adresse aux professionnels de la ville et se comprend sans rien connaître au sujet. Il montre la maquette et ses mesures laser, la ville au quotidien (Loire, trams, air, alertes officielles, une journée du premier confinement, la marée), six questions posées à la ville, cinq cartes de « Bien vivre », puis six simulations en dix secondes. Il finit sur le code et la méthode.
  - **Règles :** chaque plan dit sa source, et s'il est mesuré, calculé, simulé ou déclaré. « Simulation, pas une alerte officielle » reste affiché pendant toutes les simulations. Les alertes sont celles que la page affichait le soir du 30 décembre 2026.
  - **Ce qui ne vient pas de la page :** les titres et étiquettes, les transitions, la jauge de la marée, les verres d'eau, les barres du dioxyde d'azote, le code QR et l'étalonnage des couleurs. Pendant la marée, l'eau suit les mesures ; le ciel reste celui de midi et la pente des berges est imaginée.
  - **Refaire le film.** Tout ce qui est lourd passe par `python3 -I data/jumeau/atelier/garde.py seul <commande>`, un seul à la fois ; code 75 : réessayer. La page doit être servie sur `http://localhost:8765/jumeau/`.
    1. **Le plan :** `cartes/jumeau/film_pro.py` contient les phrases, les durées, les étiquettes et les caméras. Il écrit `film_pro.json` et `data/jumeau/atelier/film/conducteur.md`.
    2. **La voix :** `film_pro_lire.py`, puis `film_pro_finir.py ecrit`. Recette dans `film_pro_voix/LISEZMOI.md`.
    3. **Les prises :** `film_pro_tourner.py film` ne retourne que celles dont le plan a changé (il passe lui-même par `garde.py`). `film_pro_tourner.py etat` dit où l'on en est. Il faut le nuage de points `nuage.bin`, fait par `teaser_nuage.py`.
    4. **Le son :** `film_pro_son.py --ecoute`. Musique originale calculée en Python, sans échantillon.
    5. **Le montage :** `film_pro_montage.py film`, puis `film_pro_montage.py controle` (durée, éclairs, code QR, planche d'images). Le montage s'arrête si un chiffre du film n'est plus celui des fichiers de la page.
  - **À savoir :** neuf prises ont été gardées alors que leur place dans le film a changé ; `etat` les dit « PLAN CHANGÉ », et l'étape 3 les retourne. Deux d'entre elles (l'air et les alertes) sont en direct : les refaire avec `B_direct`, le même jour, sinon le montage s'arrête.
- **« La chatière est ouverte », le film de « Bien vivre à Nantes » (29 décembre 2026) :** 59,6 secondes, `docs/video/jumeau_bien_vivre.mp4`. Un chat cherche où faire la sieste : ombre et surfaces de l'après-midi, fin de nuit, moustique tigre et gestes au jardin, eau de la Loire avant le robinet, dioxyde d'azote, cambriolages enregistrés, retour au château. Aucune simulation. Tout vient de la page, sauf les textes, le trait du dioxyde d'azote (tracé depuis `simulation/air.json`), les transitions, le QR code et l'étalonnage.
  - **Ajouté au jardin pour le film, jamais dans la page :** la chatière de la porte, le moustique tigre qui vole, l'œil du chat qui s'ouvre et sa queue qui bouge.
  - **Lumière retouchée au montage :** la lueur du soleil s'éteint en une demi-seconde au lieu d'une image ; le ciel rose ou beige autour de la carte vue de très haut est assombri ; le soir et l'aube vus de haut sont éclaircis.
  1. **Les prises :** `film_vivre.py` écrit `film_vivre.json`, puis `node cartes/jumeau/filmer.mjs film cartes/jumeau/film_vivre.json <dossier> http://localhost:8765/jumeau/ --large=1920 --haut=1080 --mp4=1 --crf=16 --double=1 --plan=<nom>`, une prise par lancement. `--double=1` évite les images déchirées par Chrome. Les quatre dessins à découper (`V_blanc`, `V_noir`, `X_blanc`, `X_noir`) se prennent de la même façon avec `photos` au lieu de `film`, sans `--mp4`, `--crf` ni `--double`.
  2. **Le son :** `film_vivre_son.py cartes/jumeau/film_vivre_voix son.wav`. La voix est décrite dans `film_vivre_voix/LISEZMOI.md`.
  3. **Le montage :** `film_vivre_montage.py <dossier> son.wav docs/video/jumeau_bien_vivre.mp4`. Il relit les principaux chiffres affichés dans les fichiers de la page et s'arrête si l'un a changé. Les instants où la lueur du soleil disparaît (`LUEURS`) et les deux éclats d'un feu de bateau effacés à la main (`SOINS`) sont à relire si une prise change.
  4. **Les sous-titres** sont dans le fichier, éteints au départ : en bas de l'image, ils passeraient sur les légendes.
- **Circulation (v68) :** les caisses de queue des trams et des bus articulés sont en place dès le départ ; les bus ne font plus de bond au bord des ponts (59 marches avant, 0 après ; sous deux ponts, vers (1590, 1012) et (2433, -716), le relief fait une fausse butte jusqu'au tablier et le niveau de la rue y est supposé ; la première butte a été enlevée depuis, voir « Pont de la Rotonde ») ; 18 des 24 arrêts sans place d'attente en ont une. Restent quatre marches de tram de 0,8 à 1 m près de ponts. Il restait sept arrêts sans place ; depuis le 30 décembre, on attend sur les deux quais du tram 1 à Haluchère. Cinq arrêts restent vides, faute de trottoir sûr : Neustrie (auvent dessiné comme un bâtiment), Mondésir (aucun trottoir dans la donnée) et les trois de Beauséjour (posés dans un bâtiment).
- **Circulation sur toute la métropole (v80, 28 décembre 2026) :** les voitures roulent sur 3 141 km de rues, dans les 24 communes et à leurs abords, rocade et voies rapides comprises, et 2 486 arrêts de tram et de bus sont desservis.
  - **Nombre de voitures, du plus sûr au moins sûr :** les 889 axes mesurés en direct par la métropole ; les 42 stations de la DIR Ouest sur la rocade et les voies rapides, notées par le robot (toutes placées depuis le 30 décembre 2026, les deux de la N249 comprises) ; le trafic moyen publié (État 2019 ou 2024, Département), sur 370 km de rues ; sinon un débit supposé d'après l'importance de la rue. Contrôle de cette supposition sur les relevés du 25 au 27 décembre : sur les boulevards, médiane mesurée de 317 à 333 véhicules par heure et par sens un week-end de fêtes, pour 420 supposés à la pointe d'un jour de semaine.
  - **Au loin :** au-delà de 1,5 km, seuls la rocade, les grandes routes et les boulevards portent des voitures (jusqu'à 7 km en rendu détaillé, 3 km en rendu léger, aucune en rendu économe). Elles sont dessinées plus grosses que nature, jusqu'à 4,5 fois, sinon on ne les verrait pas. Coût mesuré : 0,6 ms par image.
  - **Ponts :** 164 ponts routiers absents de la maquette sont franchis tout droit au lieu de plonger dans la tranchée.
  - **Vélos :** 1 124 pistes et voies vertes hors chaussée (130 km). Une piste qui longe une rue prend les quatre cinquièmes de ses vélos, au prorata de la longueur longée (supposé). Loin des 64 compteurs, leur nombre baisse, faute de mesure.
  - **Gare de Nantes :** 20,5 millions de voyageurs en 2025 (SNCF), soit environ 5 050 à l'heure de pointe si elle fait 9 % du jour (supposé) : 336 passants de plus autour et 420 personnes sur les quais.
  - **Refaire :** `app/scripts/jumeau_circulation.py trafics`, puis `reseau`, `marche`, `horaires`, `verifier` (environ 5 minutes).
- **Pont de la Rotonde, devant la tour LU (30 décembre 2026) :** les voitures de la rue du bas traversaient le tablier. L'IGN interpole le terrain sous les ponts : ici, il montait en butte jusqu'à la chaussée.
  - **Terrain :** `cartes/jumeau/sous_ponts.py` ramène le sol du carré v43 au niveau de la rue, sous le pont et sous sa rampe (828 sommets). `revetement.py` l'applique aussi.
  - **Rampe sud :** la rampe et la bretelle sont maintenant des modèles, mesurés au LiDAR (écart médian de 2 cm à la chaussée de la rampe) : murs droits, culée, trottoirs, muret, garde-corps, lignes. Pont et rampe se rejoignent à 13,95 m, sans marche (`raccorde_rotonde()` dans `ponts.py`). La première coupe, au nord, est baissée de 7 cm : à pied, on voyait une lèvre d'une dizaine de centimètres. Il en reste environ 4. Supposés : la teinte des enrobés, le dessin des lisses, le pas exact des chevrons.
  - **Qui roule où :** lu sur des photos de rue de 2025 et 2026 (Panoramax), déjà sur le Mac. Sur le pont, la file est, vers le nord, est partagée par les voitures et les vélos : les chevrons y sont justes. L'autre file est aux bus. Sur la bretelle, à sens unique vers le sud, les voitures sont à l'est de la double ligne et les vélos à l'ouest ; il n'y a pas de trottoir, donc pas de passant.
  - **Mur en travers :** à l'entrée nord, un mur d'OpenStreetMap, celui de la trémie, barrait la chaussée et les trottoirs. `jumeau_objets.py clos_ponts` ôte de `clos.bin` les murs, clôtures et haies qui ressortent d'un pont : 11 tronçons et 49 m dans toute la ville. À lancer après `clos`.
  - **Lampadaires :** quatre mâts remis sur le pont d'après les photos, un cinquième écarté de l'escalier (place supposée) : `DEPLACES` et l'étape `deplace` de `jumeau_eclairage.py`.
  - **Circulation :** `app/scripts/jumeau_circulation.py sous_ponts` corrige les tracés de toute la ville sans refaire le réseau, dont la simulation des bouchons suit l'ordre. Une rue qui quitte un pont garde sa hauteur jusqu'au premier point au sol. Le sol sous un pont n'est plus relevé à la hauteur d'une fausse butte, sauf pour les bus. À la Rotonde, les passants restent sur les deux trottoirs et l'escalier, et ne traversent plus la chaussée en plein pont ; les chemins de la bretelle et de la chaussée sont fermés.
  - **Reste :** à d'autres ponts, 121 rues et 23 trajets de bus ou de tram gardent une marche de plus de 80 cm, contre 194 et 44 avant. La liste est dans [JUMEAU_TRAVAUX.md](JUMEAU_TRAVAUX.md). La nuit, la chaussée des ponts reste sombre : la lumière des lampadaires n'est calculée que pour le sol.
  - **Refaire :** `ponts.py Rotonde`, `blender_ponts.py` (tous les ponts), `sous_ponts.py`, `jumeau_mobilier.py v43`, `jumeau_objets.py clos_ponts`, `jumeau_eclairage.py deplace`, l'étape `sous_ponts` de la circulation ; puis `ponts.glb.bin` et `ile.json` (`reste()` et `marche()` dans `assembler_ile.py`).
- **Bouts des ponts (31 décembre 2026) :** sur les ponts dessinés, plus aucune voiture, aucun bus, aucun tram ne saute de plus d'un mètre en 5 m. `cartes/jumeau/controle_ponts.py` le mesure : il suit chaque trajet, virages compris, comme la page le ferait rouler (`ville` pour toute la métropole, `compare` pour deux mesures). À moins de 30 m d'un pont, il restait 86 trajets de voiture et 9 de bus qui sautaient ; il reste 4 trajets de voiture, à plus de 20 m du pont du boulevard de Vendée, dans le relief. Aucun saut nouveau dans la ville. Le prix : 9 trajets de voiture, 1 de bus et 2 de tram ne tombent plus, mais roulent de 0,7 à 3 m en l'air ou sous le sol, là où le pont dessiné est trop court ou trop étroit (P1).
  - **Altitudes :** un trajet garde la hauteur du tablier jusqu'au premier endroit sain du sol, à 40 m au plus, avec 15 % de pente au plus. Une exception : au bout ouest du pont de l'autoroute A11, la recherche va jusqu'à 125 m, car le relief y est grossier. C'est l'étape `bouts` de `jumeau_circulation.py` (`jumeau_bouts.py`, environ 4 minutes), à lancer après `sous_ponts`. L'ordre des rues ne change pas.
  - **Fausses buttes :** `couloirs.py` cherche les rues et les chemins qui passent sous un pont et écrit `couloirs.json` : 102 passages, sous 26 ponts. `sous_ponts.py` creuse le sol à leur niveau. Il ne touche pas la chaussée du dessus. Si le sol d'un carré est refait, effacer `couloirs.json` puis relancer les deux, dans cet ordre. Ne pas relancer `couloirs.py` seul sur un sol déjà creusé : il n'y retrouve plus les buttes, et la liste perd ses passages.
  - **Bouts qui plongent :** les grands ponts de la métropole finissent jusqu'à 4 m sous la route. Là, on roule sur le sol (`appui()` dans `circulation.js`).
  - **Bus :** cinq trajets passaient par une voie rapide en l'air, au-dessus de leur arrêt (Koenig, Jonelière). Ils passent par la rue du bas.
  - **À pied :** sur les ponts à bus, les passants marchent sur les trottoirs. 66 chemins (4,4 km) sont fermés : 54 n'ont pas de place sur le pont, 12 longent un passage creusé. 62 raccourcis raides entre le haut et le bas d'un pont sont ôtés.
  - **Supposé, pas mesuré :** sous un pont, une rue va droit d'un bord à l'autre, et le talus à côté monte d'un mètre par mètre. Dix chemins de vélo (1,1 km) qui tombaient de haut, ou passaient en l'air, sont pris pour des escaliers ou des talus : aucun vélo n'y roule plus.
  - **Reste :** la liste est dans [JUMEAU_TRAVAUX.md](JUMEAU_TRAVAUX.md), lots P1, P2 et P6.
- **Navibus et trains (v81, 28 décembre 2026) :** ils suivent leur horaire du jour et leurs retards, dans « Circulation ». Dessin dans `circulation.js` (bateaux) et `fer.js` (trains).
  - **Navibus :** lignes N1, N2 et N3, trajets d'OpenStreetMap, virages arrondis au rayon supposé du bateau, vérifiés sans aucun mètre carré hors de l'eau. Les bateaux flottent au niveau du moment pour la Loire, au niveau relevé pour l'Erdre. Longueur du N1 et du N2 vue par le LiDAR ; taille du N3 supposée.
  - **Trains :** 1 421 trains différents, 481 un mardi ordinaire et 249 un samedi, TGV, OUIGO, Intercités, TER et tram-trains. Chacun suit les voies d'OpenStreetMap, avec leurs vitesses limites, et s'arrête aux gares de la carte. Seuls les trains qui desservent Nantes y sont, sans le fret.
  - **Contrôlé :** sur les 181 jours du fichier, aucun des 73 985 passages n'est perdu ni doublé, toutes les heures affichées sont celles de la SNCF à la minute, jamais deux trains sur le même quai de Nantes hors rames accouplées. Il reste de brefs croisements (moins d'une minute) aux aiguillages, qui ne sont pas simulés.
  - **À chaque ponton, un seul bateau à la fois :** il attend à quai son prochain départ, quarante minutes au plus. Les correspondances entre deux traversées sont supposées.
  - **Supposé, et dit dans la fiche :** la voie à quai à Nantes, la longueur et la couleur des rames, la circulation à gauche, 12 minutes à quai avant un départ et 6 après un terminus.
  - **Retards des trains :** flux ouvert de la SNCF, lu toutes les 2 à 5 minutes, seulement quand la couche est affichée à l'heure actuelle. La position entre deux gares est calculée.
  - **Ce que la couche remplace :** les 10 rames et les 2 Navibus vus par le LiDAR sont cachés tant qu'elle est affichée.
  - **À faire :** les abris de quai de la gare de Nantes sont dessinés pleins, comme des hangars, et cachent une partie des trains à quai.
  - **Refaire :** `app/scripts/jumeau_trains.py telecharge calcule verifier` (la SNCF publie six mois : le fichier s'arrête au 25 juin 2027), et `app/scripts/jumeau_circulation.py horaires` pour le Navibus (7 mars 2027). Au-delà, la page montre un jour ordinaire et le dit.
- **Téléphone couché (v68) :** sous 500 px de haut, la barre courte et la feuille « ⋯ » du téléphone debout remplacent la barre complète, qui prenait deux rangs. Contrôlé à 844 × 390, sans chevauchement.
- **Objets permanents (v67) :** trottoirs et mobilier, bateaux, trains, œuvres, cimetières et objets de chantier font partie de la maquette : toujours affichés à l'ouverture, dans tous les rendus pour les tombes et les grues. Depuis la v85, le menu ne permet plus de les enlever.
- **Circulation à la carte (v83, 28 décembre 2026) :**
  - **Cases à cocher** dans la légende de « Circulation » : voitures, vélos, piétons, bus, trams, trains, Navibus, carte de chaleur (`MODES` dans `circulation.js`). Le choix est gardé dans le navigateur (`jumeau-modes`). Les avions et les hélicoptères ont la leur depuis la v90.
  - **Carte de chaleur** (`chaleur.js`) : au-dessus de 700 m environ, chaque rue prend la couleur de son débit, de 50 à 4 000 véhicules par heure, sur une échelle logarithmique. Les deux sens s'ajoutent, sauf sur les routes à chaussées séparées. Les débits sont ceux des voitures simulées : mesurés sur les axes équipés, moyens publiés sur les grandes routes, estimés ailleurs. Les petites rues sans mesure n'y sont pas.
  - **Navibus :** ils avancent au temps vrai même quand l'affichage est lent (avant, ils prenaient du retard dès que les images s'espaçaient de plus d'un dixième de seconde) ; un retard annoncé en pleine traversée les ralentit au lieu de les arrêter.
  - **Voies rapides :** l'axe de la carte a de petits crochets, et la largeur change d'un tronçon à l'autre ; les voitures braquaient d'un coup, jusqu'à 20° sur le pont de Cheviré. L'axe est adouci (`assouplit`) et l'écart à l'axe change sur 70 m (`auNoeud`). On entre et on sort par la file de droite.
- **Trois rendus (v64) :** « économe », « normal » (l'ancien non détaillé) et « détaillé », au choix dans la barre ; `?rendu=econome|leger|detaille`. L'économe est celui de l'ouverture au téléphone : pas d'ombres portées, pas de halo, un pixel d'écran par pixel d'image, détail à 260 m au lieu de 380, moins de voitures et de passants, et ni les escaliers, ni les tombes, ni les murs et clôtures ne sont chargés (ils arrivent dès qu'on change de rendu). Seuls les trams et les bus s'allument d'eux-mêmes ; la circulation et les services restent à un toucher. Gain non mesuré sur un vrai téléphone.
- **Murs, clôtures et haies :** 126,9 km en 17 031 tronçons de 12 m au plus (`couches/clos.bin`, 179 Ko, étape `clos`) : 46,2 km de murs, 68,6 km de clôtures et de grilles, 12,1 km de haies, tracés dans OpenStreetMap (`osm_clos.json`, 2,0 Mo, téléchargé le 23 décembre 2026) et posés sur le sol du LiDAR. Ils ferment les cimetières, les jardins, les cours d'école et les stades, qui n'étaient qu'une photo à plat. Hauteur écrite dans OpenStreetMap pour 5 % de la longueur, mesurée au LiDAR pour 30 %, hauteur type pour 65 % (mur 1,8 m, clôture 1,4 m, haie 1,3 m) : la fiche de chaque tronçon dit laquelle. Un mur est une boîte de 30 cm, une clôture un voile sombre à demi transparent, une haie une boîte verte de 80 cm ; ni matière ni barreaux. Écartés : les murs de soutènement (déjà dans le relief), les remparts, 1 145 tronçons qui longent un bâtiment ou passent sur l'eau.
- **Remparts :** 180 m hors du château (enceinte gallo-romaine, muraille du 17e siècle, cours Saint-Pierre), dans la même couche `clos.bin` (genre 3) : murs épais de 1,8 m (épaisseur supposée), hauteur écrite ou relevée (MNS − MNT). Les remparts du château gardent leur modèle.
- **Ce qui dépasse des toits (étape `hauts`, `osm_haut.json`, 35 Ko) :** la Grue noire de Chantenay (portique, cabine, flèche : direction et portée relevées au LiDAR), 13 mâts et pylônes, un château d'eau. Hauteur d'OpenStreetMap ou du LiDAR, dite dans la fiche ; formes types. Non dessinés : 16 objets hors des carrés livrés, 5 sans hauteur connue, 3 sur un toit ou contre un bâtiment (les deux cheminées d'usine en font partie : le relevé y mesurerait le bâtiment). Le relevé des bateaux prenait la grue pour un bateau de 29,6 m de haut : il est retiré de `objets.json`.
- **Bassins et escaliers (étape `parcs`, `osm_parcs.json`, 2,8 Mo) :** 53 bassins et pièces d'eau (6 400 m²), posés au plus bas du sol relevé, avec une margelle quand OpenStreetMap dit « bassin » ; 555 escaliers de plein air, 6 767 marches, 4,1 km. Le nombre de marches est écrit dans OpenStreetMap ou estimé d'après le dénivelé (16 cm par marche) ; la largeur est presque toujours supposée (2 m). Écartés : 114 escaliers couverts, en étage ou sur un ouvrage, 82 où le sol relevé ne monte pas, 44 touchant un bâtiment, 6 au château ; 20 bassins déjà en eau dans la maquette. Le niveau de l'eau n'est pas mesuré.
- **Cimetières :** 6 935 volumes dans 7 cimetières, dont Miséricorde (3 179), Saint-Paul (1 548) et la Bouteillerie (1 359).
- **Constructions absentes de la carte (plus dessinées depuis la v95, à la demande de l'utilisateur ; les données restent dans `objets.json`) :** 3 399 abris, hangars et tribunes. L'étape `tri` en a retiré 545 sur 3 944 (v79) : auvents et rampes où le laser voit des échos à toutes les hauteurs, débords de toit qui devenaient des murs jusqu'au sol (au pied de la tour Bretagne, rue Saint-Stanislas). Le LiDAR y voit un toit qu'aucune emprise de la BD TOPO ne couvre, à 1 m près. Chacun devient un volume à toit plat, à la hauteur relevée et à la teinte de la photo aérienne.

**Limites.**
- Sans la couche « Circulation », bateaux et trains sont ceux du jour du vol (mars et avril 2024), pas ceux d'aujourd'hui. Sous les marquises de la gare, le LiDAR ne voit pas les trains.
- Deux bateaux amarrés à couple peuvent ne faire qu'un ; un amas trop mince, trop creux ou collé à la rive est écarté.
- Les œuvres en plusieurs morceaux (relations d'OpenStreetMap : Mémorial de l'abolition de l'esclavage, Ping-Pong Park, Miroirs des temps…) ne sont pas dessinées : leur milieu ne dit pas où elles sont. Le monument aux Cinquante Otages est tourné vers le sud par supposition. Les jets du miroir d'eau sont figés ; le vrai alterne miroir, brume et jets.
- Les 120 œuvres posées sur un bâtiment (plaques, bustes de façade, statues d'attique) ne sont pas montrées : rien ne dit à quelle hauteur du mur elles se trouvent.
- Le LiDAR a parfois pris une œuvre pour un arbre : l'arbre reste alors dessiné à la même place (Résolution des forces en présence).
- Dans les cimetières, les dalles plates comptent comme du sol : seuls ressortent les monuments de plus de 30 cm, en boîtes de 2,4 m au plus.
- Les constructions absentes de la carte ont un toit plat et des murs pleins : on ne sait ni la pente du toit, ni si l'abri est ouvert dessous. Seules les parties larges de 2 m et de 10 m² au moins sont gardées ; un feuillage dense classé « bâtiment » par erreur peut s'y glisser.
- Les fils des caténaires du chemin de fer ne sont pas modelés. Les rails et le fil du tramway le sont (chantier `rail`).

## Saisons, vent et arrivée au sol

- **Saisons.** En direct, la maquette prend la date du jour : les feuillus (formes rond, haut, platane, bouleau, peuplier, jeune, saule) sortent leurs feuilles du 20 mars au 25 avril, roussissent du 5 octobre au 10 novembre et les perdent du 25 octobre au 1er décembre. Les buissons en perdent 40 %, les conifères, les palmiers et les haies restent verts. L'ombre portée suit. Hors du direct, la scène reste au 12 juin, en plein feuillage. C'est un calendrier moyen (`saison()` dans `scene.js`), pas une observation ; la photo aérienne du sol, elle, reste celle de l'été.
- **Vent.** Les arbres penchent du côté où le vent souffle, jusqu'à 10 % de leur hauteur à 80 km/h, avec des rafales. L'en-tête dit d'où vient le vent. L'eau de la Loire ne suit que sa force, pas sa direction.
- **Arrivée au sol.** « Au sol » et le double-clic posent à 3 m au moins des murs et tournent le regard vers le cap le plus proche où la vue porte à 35 m : on n'arrive plus face à un mur.

## Façades prises pour des murs cachés (île Feydeau, Commerce)

`toits.py` mesure la part « à l'air libre » d'un mur à 1,2 m devant lui, sur le relief de surface du LiDAR. Sur l'île Feydeau et autour de Commerce, l'emprise de la BD TOPO est en retrait du vrai bâtiment : à 1,2 m, le relief montre encore le toit. Les façades sur rue passaient donc pour des murs cachés et restaient nues, sans fenêtres.

`cartes/jumeau/libre.py <carrés>` refait cette mesure à 2,5 m, 4 m et 6 m, à condition qu'aucune autre emprise ne sépare le mur du point : un mur mitoyen reste caché. Dans `facades.py`, `RUE_AUSSI` donne aussi à ces carrés la règle « côté rue » de Rezé : une façade étroite qui donne sur une rue reçoit des fenêtres, même perpendiculaire aux longs murs du bâtiment. Puis `facades_ile.py` (habille, atlas) et `assembler.py`.

- Fait le 23 décembre 2026 pour `v32` et `v33` : 1 900 → 2 166 et 3 882 → 4 528 murs habillés.
- Aucune nouvelle photo n'entre : les murs dégagés sont dessinés, ou composés à partir de photos du même bâtiment déjà relues. La part de vraies photos de ces deux carrés baisse donc un peu (1,7 % → 1,4 % pour `v33`), parce que la surface habillée augmente.
- Les autres carrés du centre ont sans doute le même défaut par endroits : `v23`, `c22` et `v24` ont été refaits en version 103, les autres non.

## Soleil et sols

Deux familles de couches calculées, dans Couches, « Soleil et sols ».

- **Heures de soleil, le 21 décembre et le 21 juin** (`jumeau_couches.py soleil`). Pour chaque quart d'heure où le soleil est à plus de 1,5° au-dessus de l'horizon, un point est à l'ombre si un obstacle, à moins de 1 024 m vers le soleil, dépasse le rayon. Le calcul se fait au pas de 1 m sur le relief de surface du LiDAR (toits et dessus des arbres compris), puis se moyenne par case de 4 m. Il couvre les 7 km sur 8 du relevé ; le reste de l'emprise est gris.
- **Sols : ce qui absorbe la pluie** (`jumeau_couches.py sols`). L'occupation du sol CoSIA de l'IGN, au pas de 4 m : bâtiments, sols revêtus, sol nu, herbe, arbres, cultures, eau. Sur la terre ferme de la maquette, 51 % du sol est imperméable (22 % de bâtiments, 30 % de sols revêtus). À lire avec « Chemins de la pluie », à ajouter par-dessus.

**Limites.**
- Soleil visible par ciel clair : ni nuages, ni brume. Ce ne sont pas des heures d'ensoleillement mesurées.
- Le LiDAR voit le dessus des arbres : leur ombre est comptée comme en feuilles, même le 21 décembre, et le sol sous eux n'est pas calculé.
- Une case de 4 m mêle un trottoir étroit et le toit voisin : la couche se lit à l'échelle d'une rue, pas d'une fenêtre. L'orientation des toits n'est pas comptée : un pan nord « voit » le soleil autant qu'un pan sud.
- CoSIA est une lecture automatique des photos aériennes : une cour gravillonnée ou un toit végétalisé peuvent être mal classés.

## Mesurer, comparer à la Loire, partager une vue

- **Mesurer** (bouton de la barre, `mesure.js`). Un clic donne l'altitude du point touché, celle du sol dessous et la hauteur entre les deux : c'est la hauteur d'un toit ou d'un pont. Un second clic donne la distance à plat et en ligne droite, le dénivelé, la pente moyenne et la coupe du relief, un point par mètre. La coupe suit le sol du LiDAR, sans les bâtiments. Là où la ville n'est dessinée qu'en léger, la mesure se fait sur le sol, et la fiche le dit.
- **Par rapport à la Loire.** La fiche de chaque bâtiment donne l'altitude du sol à cet endroit et son écart au niveau de la Loire du moment (mesuré ou prévu, avec sa pente). C'est une comparaison de niveaux, pas un risque : ni les quais ni les digues ne sont comptés. Pour le risque, voir les couches de crue.
- **Lien partageable.** L'adresse de la page garde la vue, la couche affichée, et l'heure et le temps choisis quand on a quitté le direct : `#v=x,z,distance,cap,inclinaison;c=couche;h=heure;m=temps` (ou `v=x,z,sol,cap,regard` au sol). Depuis le 30 décembre 2026, elle garde aussi ce qui est posé par-dessus (`a`), les genres retirés de la circulation (`sans`), la crue et son heure (`s`) et un moment passé ou à venir du direct (`t`). Copier l'adresse suffit pour envoyer ce qu'on regarde. Un ancien lien s'ouvre comme avant.
- **Visites guidées** (menu « Aller à… », `visites.js`). Une suite de vues, chacune avec sa couche et quelques phrases : « La crue de 1910 en six vues », « Six lieux de Nantes » et, depuis le 30 décembre 2026, « Bien vivre à Nantes en cinq cartes » et « Les équipements publics en six vues ». Presque tous les chiffres sont lus dans les fichiers de la maquette ou en direct ; la fin de la visite de 1910 garde les siens écrits dans le texte. Une visite ferme « Et si… ? », et remet à la fin l'heure et les couches posées par-dessus. Ajouter une visite : une entrée de plus dans `VISITES`.

## Trottoirs et mobilier de rue

`telechargement/mobilier.py` télécharge les relevés (16 Mo), `app/scripts/jumeau_mobilier.py` écrit un fichier par carré dans `app/site/jumeau/mobilier/`, et `mobilier.js` ne montre que ce qui est près de la caméra. Ce qui vient d'OpenStreetMap est dans des fichiers à part (`_osm.bin`), sous licence ODbL. Trottoirs et mobilier sont toujours affichés.

Depuis le 23 décembre 2026, un second relevé d'OpenStreetMap (`osm_vie.json`, 0,3 Mo) ajoute les terrasses de café déclarées (165), les quais de tram avec leurs abris, les manèges et les kiosques. Les quais de la gare n'en font pas partie : ils ont leur propre dessin. Beaucoup de terrasses réelles manquent au relevé : la maquette n'en invente pas.

## Le sol redessiné

Autour de la partie détaillée, le sol est la photo aérienne posée sur le relevé laser : de près, elle est floue, tachée là où des arbres et des ombres ont été effacés, et le terrain garde les bosses du relevé. Depuis le 28 décembre 2026, les 348 carrés de la partie détaillée (87 km²) ont un sol dessiné : le centre, l'île de Nantes, le sud de Rezé (`s1015` à `s1715`, v74, puis 29 carrés `m`, v75), Saint-Sébastien-sur-Loire (43 carrés `m`, v76), les quatre lots de Nantes (160 carrés `m`, v77 à v82) et les 74 derniers carrés (Rezé, Pirmil, butte Sainte-Anne, est de Nantes, v87). L'île (v73) : tous les carrés `c` et `essai`. Le centre : `v23`, `v24`, `v33`, `v34` autour de la tour Bretagne (v71), puis `v12`, `v13`, `v14`, `c22`, `v32`, `v42`, `v43`, `v44` (v72), avec Commerce, Feydeau, Bouffay, Graslin, le château et la cathédrale. On y trouve : enrobé, trottoirs, dalles, pavés, béton, plateforme du tram, pelouses.

- **Terrain.** `cartes/jumeau/revetement.py` lisse la chaussée et l'espace piéton chacun de son côté, efface les bosses isolées et rend francs les murs de soutènement. Neuf points sur dix bougent de moins de 7 cm. Les escaliers et les vraies pentes restent. L'original est gardé dans `data/jumeau/ile/<carré>/sol_brut.npz`.
- **Revêtements.** `tuiles/<carré>/revet.webp` (140 à 220 Ko par carré ; `revet_1024.webp`, deux fois moins fine, pour le téléphone et le rendu économe) dit en chaque point : chaussée, espace piéton, nature, sens de pose, planté ou non. `matieres.js` dessine le reste dans la carte graphique, dans tous les rendus. Ces fichiers contiennent des données d'OpenStreetMap : ils sont sous licence ODbL.
- **Ce qui est supposé.** Hors des places dessinées dans OpenStreetMap, l'espace piéton est tout ce qui est à moins de 22 m d'une rue, sans bâtiment ni eau. Le revêtement est celui de l'axe piéton le plus proche dont OpenStreetMap donne la nature, à moins de 15 m ; à défaut, de l'enrobé clair. Les motifs au sol de la place de Bretagne et le marquage des chaussées, que la photo montrait, ne sont pas redessinés.
- **Jardins et cimetières.** Toutes leurs allées étant des rues pour OpenStreetMap, la règle des 22 m les couvrait de bitume ou de sable. Depuis la v77, `osm_jardins.json` (`mobilier.py jardins`, toute la métropole d'un coup) les en sort : seules les allées sont dessinées. Les tombes des nouveaux carrés sont relevées par `communes.py calcule`.
- **Défauts connus.** Une petite butte reste au pied de la tour, côté place. Les limites entre deux revêtements ondulent légèrement vues de près, et le sens des dalles change parfois au milieu d'un parvis.

**Refaire ou étendre :** `telechargement/mobilier.py sols <carrés>`, puis `cartes/jumeau/revetement.py <carrés>`, puis `app/scripts/jumeau_mobilier.py <carrés>`, enfin `assembler_ile.py` pour déclarer les carrés. Donner ensemble les carrés voisins : le terrain se raccorde à l'ancien sur les 6 derniers mètres du groupe. `sol.py maillage` efface lui-même le `sol_brut.npz` devenu périmé.

### L'ordre suivi, quartier par quartier

Tout est fait depuis la v87 :

1. ~~le centre : Commerce, île Feydeau, Bouffay, Graslin, cours des 50-Otages~~, fait le 24 décembre 2026 (v72), château et cathédrale compris ;
2. ~~l'île de Nantes~~, faite le 24 décembre 2026 (v73) ;
3. ~~Saint-Sébastien-sur-Loire, le sud de Rezé et les quatre lots de Nantes~~, faits de la v74 à la v82 ;
4. ~~les 74 derniers carrés : nord de Rezé, Pirmil, butte Sainte-Anne, est de Nantes~~, faits en v87, avec la limite entre rue et parcelle du cadastre.

Pas encore essayé sur un vrai téléphone.

### Les couches techniques que ce travail rend possibles

Rien de ceci n'est dans la page. Ce sont des pistes, avec ce que l'on a déjà et ce qui manque.

| Couche | Ce qu'elle montrerait | Données | Limite |
|---|---|---|---|
| Nature des revêtements | enrobé, dalles, pavés, béton, stabilisé, planté | `revet.webp` | déclaré par OpenStreetMap, ou supposé |
| Partage de la rue | part de chaussée, de trottoir et de plantations, rue par rue | `revet.webp`, axes de la BD TOPO | trottoirs approchés |
| Largeur des trottoirs | passages de moins de 1,40 m | bordures et façades | la largeur est calculée, pas relevée : à présenter comme un repérage |
| Pentes à pied | pentes de plus de 5 %, escaliers, itinéraires sans marche | terrain aplani, escaliers d'OpenStreetMap | ressauts et abaissés de trottoir non relevés |
| Où l'eau s'arrête | creux de la chaussée et des places après une averse | terrain aplani | ni avaloirs ni égouts |
| Sols à désimperméabiliser | surfaces minérales larges, sans réseau ni circulation connus | `revet.webp`, couche « Sols » | réseaux enterrés inconnus |
| Confort d'été | sols sombres et sans ombre à 15 h | `revet.webp`, ombre des arbres et des toits | pas une température |
| État du relevé | ce qui est mesuré, déclaré ou supposé, sol compris | toutes les étapes | aucune |

## La couche « Délinquance enregistrée » (29 décembre 2026)

Dans Couches, thème « Bien vivre à Nantes ». Les 24 communes prennent une teinte selon le taux d'un seul indicateur, au choix parmi quatorze, de 2016 à 2025. Le code est dans `delinquance.js` et `delinquance.css`, chargés seulement quand on ouvre la couche. Lien partageable : `c=delinquance-<indicateur>-<année>`.

- **Source.** Ministère de l'Intérieur (SSMSI), base communale de la délinquance enregistrée par la police et la gendarmerie, produite le 25 juin 2026, publiée le 9 juillet 2026, Licence Ouverte 2.0. `app/scripts/jumeau_delinquance.py` écrit `couches/delinquance.json` (43 Ko) et contrôle chaque valeur.
- **Règles à garder.**
  - Le nom est « Délinquance enregistrée ». La phrase « ce sont les faits enregistrés, pas tous les faits commis, ni l'insécurité ressentie » reste à l'écran tant que la couche est affichée, même quand un autre panneau s'ouvre.
  - Aucun total, aucune moyenne entre indicateurs, aucun classement, aucune commune mise en avant : ils ne comptent pas la même chose.
  - « Non publié » est en gris, jamais dessiné à zéro. Il veut dire « on ne sait pas » : 32 des 901 valeurs non publiées étaient de vrais zéros, 81 dépassaient quatre faits. La courbe des dix ans se coupe à cet endroit. Le ministère publie un chiffre si la commune a eu plus de 5 faits trois années de suite, ou aucun fait trois années de suite.
  - Le taux est toujours donné avec son unité et le nombre de faits : pour 1 000 logements pour les cambriolages, pour 1 000 habitants ailleurs. Sous 20 faits, la fiche dit que le chiffre varie beaucoup d'une année à l'autre, et le panneau compte les communes dans ce cas. Un taux que l'arrondi ferait changer de classe s'écrit avec un chiffre de plus (3,98 et non 4,0).
  - Une seule teinte, violette, du clair au foncé. Les bornes sont les mêmes pour toutes les années d'un indicateur.
- **Teintes justes à toute heure.** La couche dessine les communes dans une image que la ville lit déjà pour les autres couches (`uMode` 4). `uFixe`, dans `matieres.js`, rend la teinte presque indépendante du soleil, et `communes_teintes.js` (partagé avec « Moustique tigre ») remonte l'étalonnage de l'image : la carte garde les couleurs de la légende de jour comme de nuit.
- **Pendant la couche**, la carte de chaleur du trafic, les lignes de tram et de bus et les points des services s'effacent. Tout revient à la fermeture, la vue aussi si on n'a pas bougé.
- **Au clic.** De haut, la fiche de la commune touchée. Un nom posé sur une voisine ne l'emporte que si cette voisine montre aussi le sien. La carte se resserre à gauche de la fiche, si on n'a pas bougé. « Mesurer » passe avant. À moins de 2 500 m, un clic redonne la fiche du bâtiment ou de la rue ; le nom de la commune, ou la liste du panneau, ouvre toujours la sienne.
- **Limites.** Rien n'existe par quartier, par rue ou par adresse. Le taux par habitant est plus haut, mécaniquement, là où beaucoup de gens viennent sans y habiter. Cela ne vaut pas pour les escroqueries, comptées au domicile de la victime : la phrase y est masquée. Les stupéfiants comptent des personnes mises en cause, donc aussi l'activité de la police, à l'année de l'élucidation. La part des amendes forfaitaires est parfois non publiée, et la fiche le dit. Une hausse des violences peut venir de plaintes plus nombreuses. Certains indicateurs sont très troués : en 2025, les vols avec armes ne sont publiés que pour 7 communes.

## La couche « Qualité de l'air » (29 décembre 2026)

Dans Couches, thème « Bien vivre à Nantes ». Un panneau à gauche, avec un choix du polluant : NO₂, PM2,5, PM10, ozone. Le code est dans `air.js` et `air.css`, chargés seulement quand on ouvre la couche. Lien partageable : `c=air-<no2|pm25|pm10|o3>-<code de la station>`. Depuis le 30 décembre 2026, la couche s'ouvre sur « En ce moment » (lien fini par `-direct`) ; ce qui suit décrit « Depuis 2000 ».

- **Source.** Air Pays de la Loire. Mesures sous ODbL 1.0. Cartes « CC BY-SA d'après leur fiche » : le lien de la fiche mène à CC BY 3.0, à confirmer. `app/scripts/jumeau_air.py` écrit `simulation/air.json` et les deux images `couches/air_no2.png` et `air_pm25.png`.
- **Règles à garder.**
  - Mesuré et calculé ne se mélangent pas. Une courbe, ce sont les mesures d'une station nommée. Une carte est un calcul d'Air Pays de la Loire, pour 2025 seulement. Chaque partie du panneau porte son étiquette.
  - Aucune carte d'une autre année, aucune comparaison de cartes, jamais « l'air de votre rue ».
  - Le boulevard Victor-Hugo (arrêté en janvier 2022) et le boulevard des Frères-Goncourt (depuis décembre 2021) sont deux endroits. Leurs traits ne se relient pas.
  - Une année non valide est un point pâle, hors du trait.
  - NO₂ : 28,8 % des cases valent exactement 10, le niveau de l'OMS. La légende écrit « 10 ou moins (valeur arrondie) ». Le panneau n'annonce pas de part de la ville sous ce niveau.
  - La grande tache du NO₂ entoure la seule station encore en service au bord d'un grand axe. Il est probable, non vérifié, que le producteur s'en sert pour caler son calcul. La page, le menu et les sources le disent (`phrase_tache`, chiffre recalculé par `jumeau_air.py ecrire`). Part des cases au-dessus de 10 : 100 % à moins de 500 m de la station, 13 % de 4 à 6 km.
  - Les chiffres « 20 sur la carte, 23 mesurés » sont ceux du NO₂. Partout ailleurs, la phrase commence par « Pour le NO₂ ».
  - La carte de 2024 raterait le contrôle au bord du trafic (20 contre 24, d'après la recherche du 29 décembre, non recalculé). C'est noté ici et dans le script, pas sur la page, qui ne rapproche jamais deux cartes.
  - Quand la source se contredit (Usine des eaux, Couëron, Jardin botanique, labo d'hygiène : des moyennes après la date d'arrêt), la page montre les deux et le dit.
  - Un tiret dans les jours comptés : compte non publié, ou retiré par nous car l'année n'a pas de moyenne valide.
  - Aucun conseil médical, aucune cause affirmée. Le contrôle raté reste visible (25 moyennes annuelles recalculées sur 28 tombent à 0,5 µg/m³ près, il en fallait 95 %).
- **Teintes.** Bleu, pêche, brun : pas de feu tricolore. Le brun de l'image est assombri dans `air.js`, car de jour l'étalonnage de la scène ne sait pas rendre l'orange vif. Les stations se distinguent aussi par la forme : rond loin des grands axes, carré au bord d'un grand axe, rond blanc pour un site d'observation, gris si l'appareil est arrêté ; le panneau l'explique.
- **Dessin de la carte.** Un point, une classe : aucun mélange au bord, il donnerait un rose absent de la légende. On voit donc les cases de 10 m de près. De très loin (plus de 10 km), `uPlat` (matieres.js) rend la teinte unie : sinon, au téléphone, le carré où les bâtiments sont chargés paraît plus foncé.
- **Noms sur la courbe.** `trace()` les place loin des traits des autres stations. Victor-Hugo et Frères-Goncourt ne doivent jamais se confondre : à revérifier après tout changement.
- **Dans `couches.js`**, une couche peut maintenant donner son `module` : il est chargé à l'ouverture et fermé avant toute autre couche. Les cinq couches du thème « Bien vivre à Nantes » passent par là.
- **Pas de carte** pour les PM10 et l'ozone : la ville garde ses couleurs.

## La page allégée (30 décembre 2026)

**Pourquoi.** L'hébergement gratuit offre 10 Go de transfert par mois. En décembre 2026, ils ont été dépassés et le site a fermé. Une première visite pesait 73 Mo, et chaque mise en ligne faisait tout retélécharger.

**Poids mesurés** (serveur local qui compresse comme Firebase, en Mo) :

| | Avant | Après | Reste |
|---|---|---|---|
| Ouverture, rendu détaillé, 70 s sans rien toucher | 73,3 | 23,3 | 32 % |
| Ouverture, rendu normal | 33,1 | 12,6 | 38 % |
| Ouverture, rendu économe (téléphone) | 25,7 | 8,4 | 33 % |
| Visite ordinaire, ordinateur : ouverture, Commerce, château, éléphant | 149,5 | 79,9 | 53 % |
| Même visite, téléphone | 56,8 | 28,4 | 50 % |

Le chiffre qui compte pour le quota est celui de la visite ordinaire : 10 Go font environ 125 visites de ce genre sur ordinateur, au lieu de 67. Sur une connexion à 20 Mbit/s, la page est prête en 4,8 s au lieu de 19,3 s.

**Ce qui a été fait.**

- *Fichiers rangés.* À côté de chaque gros fichier, une version « `_r` » dit la même chose en deux à trois fois moins d'octets. `serre.js` la lit ; si elle manque, la page prend l'original. Les ponts et les monuments sont coupés par cases de 750 m.
- *Seulement ce qu'on voit.* Un quartier détaillé se demande s'il est dans l'image. Pendant un vol, c'est l'arrivée qui compte : le quartier où l'on va part dès le clic, ceux qu'on survole ne sont pas demandés. Les passants et la métropole laissent passer les quartiers proches.
- *La bonne finesse.* Une image de 4096 points n'est demandée que si la caméra reste. Une image déjà lue en grand est relue et réduite au lieu d'être retéléchargée. Sur une image de moins de 1080 points de haut, la 1024 suffit un peu plus tôt : au-delà de cette distance, un point de la 2048 est plus petit qu'un point d'écran.
- *Le sol lointain.* Ses photos viennent en 2048. La taille d'origine n'est demandée, caméra posée et en rendu détaillé, que là où elle se voit : à moins de 600 m d'un coin sans quartier détaillé, ou au-dessus de 900 m sur un écran fin.
- *La nuit.* Les fenêtres et les lampes allumées ne viennent que s'il fait sombre.
- *Une empreinte par fichier.* Le « `?v=` » de chaque adresse vient du contenu du fichier. Un visiteur qui revient ne reprend que ce qui a changé : 1,1 Mo après une mise en ligne qui change trois fichiers, rien sinon.
- *Page trop vieille.* Si une couche ou une simulation ne se charge pas parce que le site a changé entre-temps, la page dit de la recharger.

**Avant chaque publication, une seule commande :**

```
.venv/bin/python -I app/scripts/jumeau_avant_publication.py            (--numero=101 pour changer le numéro lisible)
```

Elle range les gros fichiers changés, puis écrit les empreintes (`versions.js`, `index.html`, `et-si/index.html`). Faire `git add` des nouveaux fichiers avant : ceux que git ne connaît pas n'ont pas d'empreinte. Oubli de la commande ou fichier hors de git : `firebase deploy` s'arrête avec un message.

**Après un retour en arrière** (remettre en ligne une version d'avant) : la lancer une fois avec `--grain`. Toutes les adresses changent. Sans cela, quelques visiteurs pourraient garder jusqu'à un mois un fichier de la version retirée.

**Pour écrire du code de la page :** une adresse de fichier passe par `adr("couches/x.json")` (`adresses.js`), jamais par un numéro écrit à la main. La commande refuse les oublis et les nomme.

**Ce qui reste, et les choix assumés.**

- En arrivant dans un quartier nouveau, on voit d'abord les immeubles simples. À 20 Mbit/s, aux Machines de l'île : premier quartier détaillé vers 2 s, le premier plan vers 4 s, les autres entre 6 et 12 s. Avant l'allègement, le voisinage était déjà chargé. C'est le prix des octets économisés.
- À pied, les quartiers à moins de 300 m derrière soi se chargent une fois l'image complète. Au-delà, un demi-tour montre des immeubles simples pendant quelques secondes.
- Les passants ne sont chargés qu'en descendant sous 330 m. Ils restent ensuite visibles jusqu'à 750 m. À cette hauteur, un passant fait un ou deux points.
- Une page v100 restée ouverte pendant la première mise en ligne de l'allègement perd « Et si la Loire déborde » et la couche de l'air jusqu'à ce qu'on la recharge. Elle ne connaît pas encore le message qui le dit.
- Les fichiers rangés ne sont pas dans git (environ 148 Mo) : la commande ci-dessus les refait, et sans eux la page prend les originaux.
- Les fichiers rangés ajoutent environ 148 Mo au site. Firebase garde les anciennes versions et a déjà refusé un dépôt en décembre pour cette raison : effacer d'abord de vieilles versions s'il le faut.
- Pas essayé : Firebase lui-même, un vrai téléphone, Safari, Firefox, et la fabrication d'un film avec la page allégée.

## Dix places et des façades du centre (31 décembre 2026, version 103)

**Dix places redessinées**, chacune comparée à des photos de rue et à la photo aérienne : Royale, Graslin, cours Cambronne, Commerce, Bourse (`places_ouest`), Bouffay, Saint-Pierre, Maréchal-Foch, Écluse et Aristide-Briand (`places_est`).

- **Les objets :** `app/scripts/ajouts/places_{ouest,est}.py`, 461 objets avec leur fiche. Chaque fiche dit ce qui est mesuré, dessiné d'après photo ou supposé. Le dessin se charge près du lieu seulement (`PRES` dans `ajouts/liste.js`), un maillage par place.
- **Les sols :** `cartes/jumeau/places_sol.py` et `places_sol_ouest.py`, appelés par `revetement.py`. Un trou de place qui n'est pas planté (fontaine, pavillon) ne devient plus une pelouse.
- **Retiré, car dessiné à part ou faux :** des vasques types (dont celles à la place des fontaines Wallace), 46 et 36 tronçons de clôture, 18 mâts de drapeau non permanents, des tables de terrasse que le LiDAR faisait prendre pour des buissons.
- **Supposé :** le nombre de jets, de parasols, de tables et de chaises, et le geste exact des statues.

**Des fenêtres sur les murs nus**, dans trois carrés : `v23` (Royale, Graslin), `c22` et `v24`. 414 murs sur rue en ont retrouvé (environ 63 000 m²) ; 4 les ont perdues.

- C'est un dessin plausible, dans le style de l'immeuble. Pour les immeubles de `cartes/jumeau/murs_styles.json`, la hauteur des étages et l'écart des fenêtres sont lus sur une photo de rue redressée.
- `murs_aveugles.json` liste les murs où l'on ne dessine jamais de fenêtre ; `murs_a_fenetres.json`, ceux qui la perdaient à tort. Dans les rues en pente, les étages se comptent depuis le trottoir.
- 528 murs hauts sur rue restent nus dans ces trois carrés. Une partie l'est à raison : murs mitoyens et pignons aveugles.
- Première visite : environ 165 Ko de plus.

**Reste à faire :**

- Les façades du Bouffay, de Foch, de l'Écluse et de la Bourse ne ressemblent pas encore aux photos, et le cinéma de Commerce garde un grand mur blanc. Les carrés `v33`, `v34` (rue Paul-Bellamy), `v43`, `v42`, `v44`, `v25` et `v35` ne sont pas refaits.
- La relecture par d'autres yeux, prévue pour ce lot, n'a pas eu lieu avant la mise en ligne.
- Au pied de la fontaine de la place Royale, les pavés ondulent un peu. Les arbres taillés en rideaux (Cambronne, Bourse, Briand) restent des arbres libres. Un passant peut traverser une grille ou un massif.
- La fiche de la colonne de Foch affiche 28 m (OpenStreetMap), le dessin suit le LiDAR : 26,6 m.
- Ne pas relancer `drapeaux.py` sans contrôle : il donnerait 320 mâts au lieu de 156.

## La fiche des bâtiments dans les 24 communes (31 décembre 2026, version 102)

Hors des 9 km du centre, un clic sur un bâtiment ouvre la même fiche qu'au centre : usage, année, murs et toit, logements, ventes de 2021 à 2025, énergie, argiles, identifiant national. Mêmes sources (BDNB, DVF, BD TOPO), mêmes règles, mise en page par la même fonction (`ficheBatiment`, `fiches.js`).

- **Refaire :** `.venv/bin/python -I app/scripts/jumeau_foncier_communes.py`, puis `verifier`. À relancer après `metropole.py bati`, dont il suit l'ordre, et après `jumeau_foncier.py`. Aucun téléchargement, moins d'une minute. Mémoire : 1,4 Go pour le programme, 1,8 Go en comptant le fichier de la BD TOPO qu'il lit sur le disque. À passer par `garde.py`.
- **Fichiers :** `couches/fiches/<i>_<j>.bin`, un par pavé de 2 250 m : 116 fichiers, 2,5 Mo en tout, 14 Ko en médiane, 77 Ko au plus. Aucun n'est demandé avant un clic, puis un seul par pavé. `fiches_loin.js` les lit ; il n'est chargé qu'au premier clic. La première visite prend 2,2 Ko de plus (mesuré, sur 23,0 Mo), pour le code et la table des adresses.
- **Rattachement :** 98,3 % des bâtiments de 30 m² et plus (de 97,0 % à Mauves-sur-Loire à 99,2 % à Saint-Sébastien-sur-Loire). Un bâtiment est relié à la BDNB par deux chemins ; s'ils se contredisent (0,5 %), rien n'est montré. Sous 30 m², comme au centre, pas de donnée de la BDNB.
- **Vie privée :** les règles du centre, et une de plus. Les ventes ne sont pas montrées, ni écrites dans le fichier, s'il y a moins de 20 groupes de logements à 200 m, ou moins de 5 ventes d'autres bâtiments à 300 m. Au centre, 99 % des habitations dépassent ce premier seuil. Hors du centre, 8,4 % des habitations sont masquées, et 17,3 % de tous les bâtiments rattachés. La fiche dit « non montrées » quel que soit l'usage du bâtiment, qu'il y ait une vente ou non. Une vente partagée avec un bâtiment masqué masque aussi l'autre. Les habitants estimés d'un bâtiment isolé ne sont pas donnés.
  - Ces seuils cachent les endroits isolés. Ils ne rendent pas une vente anonyme : 85 % des groupes de bâtiments qui montrent une vente n'en montrent qu'une, avec son prix à l'euro, son mois et l'adresse la plus proche. C'est la règle du centre, gardée telle quelle par choix le 31 décembre 2026.
  - Au bord du centre, un bâtiment à cheval est masqué dans ces nouveaux fichiers. Ses ventes restent dans ceux du centre, publiés avant et inchangés.
- **« Aucune vente trouvée »** porte sur cinq ans et sur la parcelle : la fiche ajoute que cela ne veut pas dire « jamais vendu ».
- **Ce qui manque est dit.** Bâtiment sans donnée : « Année, énergie, ventes : pas de donnée trouvée pour ce bâtiment ». Connexion lente : « en cours de chargement… » après 0,4 s. Panne : « données non reçues, cliquez à nouveau ».
- **D'où viennent ces données.** Le bas de la fiche le dit, ligne par ligne : déclaré aux impôts (année, murs, toit), registres nationaux (copropriété, logements sociaux), selon le diagnostic (énergie, chauffage), calculé (logements et habitants du bâtiment). La fiche du centre n'a pas encore cette partie : elle ne devait pas changer.
- **Contrôle :** vingt bâtiments de vingt communes, tirés au hasard, relus dans les fichiers d'origine par un autre programme : 200 valeurs, aucune fausse. Six des vingt sont en secteur masqué, un seul montre une vente ; d'où un second contrôle, 1 200 groupes tirés au hasard, dont 600 avec ventes : tous justes. Au centre, 240 clics à huit endroits, sur le site d'avant et sur le nouveau : aucune différence visible. `verifier` refait aussi les tables du centre et retrouve `foncier.bin` et `ventes.bin` à l'identique.
- **Défaut connu :** une cinquantaine de bâtiments sur 115 000 (0,04 %) n'ont pas leur propre contour dans `bati.bin`. Ils prennent l'usage, les logements et les habitants du bâtiment collé au leur, dans le même groupe.
- **Limites :** pas de plan de prévention des inondations dans nos fichiers hors du centre et de ses abords : la fiche dit « non renseigné ici » et renvoie à georisques.gouv.fr. Pas d'écart à la Loire pour les bâtiments en version légère : loin de Nantes, son niveau n'est pas suivi. Ni services, ni monuments historiques. Les couches de couleur (prix, énergie…) restent celles du centre. Pas essayé sur un vrai téléphone, ni dans Safari ou Firefox.

## Les alertes officielles (30 décembre 2026)

Un bandeau et une fiche relaient les vigilances de Météo-France, de Vigicrues, d'Air Pays de la Loire et de VigiEau. La page n'en fabrique aucune ; une source muette ou trop ancienne donne « on ne sait pas », jamais « pas de risque ». Nantes est dans le tronçon Vigicrues « Loire estuaire ». Sources, délais, limites et essais : [JUMEAU_ALERTES.md](JUMEAU_ALERTES.md).

## La couche « Îlots de chaleur » (29 décembre 2026)

Dans Couches, en tête du thème « Bien vivre à Nantes ». C'est la chaleur calculée par le projet. Dans « Soleil et nature », « Îlot de chaleur, modèle du CSTB » est une autre donnée, faite par un autre producteur : une valeur par grand quartier. Son nom et sa place ont changé pour qu'on ne les confonde pas.

Le code est dans `ilots.js` et `ilots.css`, chargés à l'ouverture. Les données viennent de `app/scripts/chaleur_page.py` : `simulation/chaleur.json` et 13 images `couches/ilots_*.png`. La page ne refait aucun calcul du modèle.

| Vue | Ce qu'elle montre | Finesse | Preuve | Lien |
|---|---|---|---|---|
| En ce moment (la couche s'ouvre ici) | le temps à Nantes ; l'été, la dernière nuit terminée, estimée d'après la météo | environ 1 km | 52 nuits passées, réussi ; images déjà ouvertes la veille | `c=ilots-direct` |
| L'après-midi | température des surfaces vers 13 h, six dates | 100 m | cinq dates mises de côté, réussi | `c=ilots-apres-<date>-<calcul ou mesure>` |
| La fin de nuit | écart de la surface avec la campagne, moyenne de 52 nuits | environ 1 km | 52 nuits mises de côté, réussi | `c=ilots-nuit-<calcul ou mesure>` |
| L'ombre à pied | heures à l'ombre de midi à 18 h, un 5 juillet sans nuages | points de 5 m, à ne pas lire un par un | aucune | `c=ilots-ombre` |

- **« Notre calcul / Le satellite »** change la carte sur place, avec les mêmes bornes. Le grand chiffre reste toujours la mesure.
- **« Les deux »** (31 décembre 2026) partage l'écran par une ligne : notre calcul à gauche, le satellite à droite. Même vue, même légende, même date, écrite sur les deux étiquettes. Liens : `c=ilots-apres-<date>-deux` et `c=ilots-nuit-deux`.
  - La ligne se glisse à la souris ou, au doigt, par sa poignée. Au clavier : flèches (2 %), Page haut et Page bas (10 %), Début, Fin, Échap pour revenir à la carte d'avant. Un lecteur d'écran lit la part de chaque carte. La place de la ligne n'est pas gardée dans le lien.
  - Code : `coupe.js` et `coupe.css`, chargés au premier usage. Les deux cartes sont dans une seule image, l'une au-dessus de l'autre ; la ville n'est rendue qu'une fois. `uCoupe` (`matieres.js`, et les monuments dans `carres.js`) dit où passer de l'une à l'autre. Il est calculé pour chaque image rendue, d'après sa largeur : le reflet dans la Loire est coupé au même endroit.
  - Un autre couple : une ligne dans `COUPLES` (`ilots.js`), pour deux cartes de cette couche. À garder pour deux cartes de la même chose, au même moment, avec les mêmes bornes. Jamais deux cartes modélisées de l'air d'années différentes.
  - Mesuré sur le Mac, rendu détaillé, 1440 x 860 : 46 ms par image avec une carte ou avec les deux (rapport médian de dix paires : 0,99) ; rendu normal, 25 ms (1,00) ; téléphone simulé, 14 ms (1,01). Couche fermée : pas de perte.
  - Hors été, « En ce moment » n'a pas de carte : un bouton mène à la dernière journée comparée. Au téléphone, le panneau se réduit pour laisser voir la carte. Après une simulation ou un jour passé, la couche revient avec « Les deux » et la même date.
- **Règles à garder.**
  - Ce sont des surfaces, jamais l'air. Rien par rue ni par logement. Aucun classement, aucun quartier montré du doigt.
  - Chaque carte et chaque chiffre porte « Mesuré » ou « Calculé ».
  - Un écart de moins de 0,5 °C n'est jamais commenté.
  - Les ratés restent dans le panneau sans rien déplier : le matin, le soir, l'air des quartiers la nuit. Les ombres sont « calculées, pas encore vérifiées ».
  - Le panneau dit que le calcul est trop froid de 0,4 à 2,3 °C selon la date, qu'une méthode plus simple fait à peu près aussi bien, et que l'image d'un autre jour, recopiée, classe mieux les carreaux (cinq dates sur cinq).
  - La nuit, le panneau dit que le calcul est une formule apprise sur 15 autres nuits du même satellite. Recopier la moyenne de ces nuits place mieux la chaleur (ressemblance de 0,81 contre 0,68). Un écart fixe entre ville et campagne donne 0,60 °C d'erreur s'il est appris avant, 0,44 s'il est choisi après coup, contre 0,43 pour le calcul. Comparaisons ajoutées après le jugement, dans `nuit.a_cote`.
  - Le grand chiffre de l'après-midi compare des carreaux couverts à plus de 70 % par un même sol. Les carreaux d'arbres sont des bois, à 86 % à plus de 5 km du centre : ne jamais l'écrire comme l'effet d'un arbre dans une rue.
  - Les 0,4 h d'ombre sont celles des sols revêtus à découvert, pas celles des rues. Refait sur les axes de rue, hors points pris pour un bâtiment : 0,74 h sur le cadre de 9 km, 1,63 h au centre (non publié).
  - Le 5 juillet 2026 a servi au réglage : la page dit que son bon accord ne prouve rien.
- **Un carreau.** Au survol ou au toucher, son contour et une bulle : valeur calculée, valeur mesurée, écart. Un appui garde la bulle. À la souris, à moins de 1 500 m, l'appui ouvre la fiche du bâtiment ou de la rue. Au clavier : le bouton caché « Lire le carreau du centre », puis les flèches ; elles s'arrêtent au bord de la grille, et la carte suit le carreau. Pour l'ombre, la bulle donne la moyenne du carreau de 100 m, faite par la page.
- **Sans couleur.** L'eau et ses abords dans notre calcul de l'après-midi, les nuages dans la mesure. L'eau elle-même n'est jamais teintée. La nuit, les carreaux près de l'eau sont hachurés sur les deux cartes : le calcul n'y a pas été noté (0,9 °C trop froid en moyenne), et l'eau et la ville s'y mêlent.
- **De trop près, la carte se cache.** Au sol, ou à moins de 220 m (après-midi), 1 500 m (nuit) et 100 m (ombre), un ou deux carreaux rempliraient l'écran : on lirait une chaleur à l'adresse. La ville reprend ses couleurs, le panneau le dit et propose de reprendre de la hauteur. Réglage : `PRES` dans `ilots.js`.
- **Changer d'onglet** recadre, sauf si la vue du visiteur convient aussi à la nouvelle carte (`convient`).
- **L'ombre vue de loin.** `reduit` fait la moyenne des heures à chaque taille d'image, puis choisit la teinte. Mélanger les teintes montrait trop peu d'ombre (1,4 h lues pour 2,3 h ; 2,2 h depuis la correction). La nuit, les bâtiments passent au gris, sinon leurs toits se lisent comme de l'ombre.
- **Teintes.** Du bleu clair au brun foncé, sept repères, dégradé continu. Vues de haut, elles sont proches de celles de la légende (contrôle du 29 décembre 2026, écart médian : 17 à 18 niveaux sur 255 à 13 h, 3 à 23 h ; pas d'autre heure contrôlée à l'écran). De près, la lumière du soleil redonne du relief et les éclaircit. Les plus foncées proposées au départ tournaient au violet de jour : elles ont été éclaircies dans `chaleur_page.py`.
- **À la fermeture**, les lignes, les points, les arbres et la vue d'avant reviennent.
- **Échap** sur une liste : `listeOuverte` (`outils.js`) distingue une liste dépliée, qu'il replie, d'une liste fermée, où il ferme la couche. « Délinquance enregistrée » s'en sert aussi ; « Qualité de l'air » aussi, depuis le 30 décembre 2026.
- **Licences.** Images de l'après-midi (Landsat) : domaine public, d'après l'USGS (page lue le 29 décembre 2026). Températures de nuit (MODIS, NASA) : à confirmer, la page des conditions ne répondait pas ce jour-là.

## La couche « Moustique tigre » (29 décembre 2026)

Dans Couches, thème « Bien vivre à Nantes ». Deux onglets : « La carte », les 24 communes selon l'année où l'ARS les a classées, de 2018 à 2026 ; « Le jardin », un dessin où l'on touche sept petites eaux, avec un geste pour chacune. Le code est dans `moustiques.js` et `moustiques.css`. Les données viennent de `app/scripts/jumeau_moustiques.py` : `simulation/moustiques.json` et `simulation/jardin.svg`. Liens : `c=moustiques-carte-<année>` et `c=moustiques-jardin`.

- **Règles à garder.**
  - Une année de classement, jamais une arrivée. « Pas encore classée » est suivi de « cela ne veut pas dire sans moustique ».
  - Les cas de maladie sont ceux du département. Ils sont dans un volet à part, toujours avec leur note, jamais dans la fiche d'une commune.
  - Ni rouge, ni mot alarmant, ni carte de lieux de ponte. Le jardin est imaginaire, et la page le dit sous le dessin.
  - Chaque geste nomme sa source, avec son lien.
- **Teintes.** Vert : classée avant. Jaune : classée cette année-là. Beige : pas encore. Le vert vif du départ devenait gris à 13 h, car l'étalonnage de la scène ne sait pas le rendre : celui-ci sort juste de jour comme de nuit.
- **Coloriage partagé.** `communes_teintes.js` contient ce que cette couche et « Délinquance enregistrée » ont en commun : contours, teintes justes, fondu, vue d'ensemble, clic, fermeture. L'affichage de la délinquance n'a pas changé (captures avant et après comparées).
- **Le jardin**, dans une fenêtre basse (700 px ou moins), monte sous la recherche : le dessin entier à gauche, le geste à droite.
- **Le jardin** marche à la souris, au toucher, au clavier, et par une rangée de boutons. Les gestes faits restent tant que la page est ouverte. Au septième : des fleurs, un papillon, un cœur au chat. Rien ne bouge si le visiteur a demandé moins d'animations.
- **À confirmer :** aucune licence n'est affichée sur le site de l'ARS. La couche est déjà dans la page.

## La couche « Eau avant le robinet » (29 décembre 2026)

Dans Couches, thème « Bien vivre à Nantes ». L'eau brute de la rivière aux trois prises de Nantes, de 2016 à 2026. Le code est dans `bouchon.js` et `bouchon.css`. Les données viennent de `app/scripts/jumeau_bouchon.py` (`simulation/bouchon.json`) ; critères et résultats dans `tests/simulation/bouchon.json`. Lien : `c=bouchon-<aaaammjj>-<mauves, roche ou erdre>`.

- **Ce qu'on voit.** Une phrase d'abord : l'eau de la rivière n'est pas l'eau du robinet. Puis un jour, trois verres dessinés d'après les analyses, une frise (analyses en points, débit en trait, probabilité à la Roche en bande), quatre dates à rejouer, les jours de Loire basse depuis 1900, et ce qui est prouvé ou non. Sur un écran large, la frise est en bas ; ailleurs, elle est dans le panneau.
- **Les verres.** Ils montrent l'analyse du jour, sinon la plus proche, avec sa vraie date et un cadre en pointillé. À plus d'un mois, le verre reste vide. La couleur suit les milligrammes mesurés : c'est notre dessin. Une analyse douteuse a un verre pâle, n'est jamais dite « eau trouble », et ne se montre que son propre jour. Sans mesure des matières, la page l'écrit.
- **Règles à garder.**
  - Mesuré et calculé portent leur étiquette. Une probabilité seulement à la Roche, et jamais à 850 m³/s ou plus. À Mauves, ce qui a été compté. Sur l'Erdre, les analyses seules.
  - Jamais la position du bouchon vaseux, jamais un pompage arrêté, jamais le mot « coefficient » pour notre force de marée.
  - Le contrôle raté (Mauves), celui qui n'est pas fait (marée officielle) et celui qui attend (2026) se lisent sans rien déplier. Les années 2016 à 2025 étaient déjà connues : la page le dit.
  - Le 23 juillet 2019, le calcul s'est trompé à la Roche : la page le dit aussi.
  - Quand la Loire, en moyenne sur 15 jours, est plus basse que dans toutes les analyses du réglage, la probabilité est prolongée : la page le dit, 49 jours en 2019, 2022 et 2026 (`prolonges` dans `bouchon.js`). Avant 2026, la comparaison laisse de côté les analyses de l'année même, comme le calcul.
  - La couche s'ouvre sur l'eau la plus trouble mesurée à la Roche : c'est écrit sous la date, avec la part des analyses ordinaires.
- **Les trois repères sont des lieux approchés**, écrits comme tels. Hub'Eau place Mauves à la mairie, et donne un seul point pour la Roche et l'Erdre. Ils sont donc posés d'après la carte du projet : au milieu de la Loire près du pont de Mauves, devant l'usine de la Roche, dans le canal Saint-Félix. Leur tête prend la teinte de l'analyse du jour même ; blanche, il n'y en a pas.
- **L'eau de la maquette garde sa couleur.** Une analyse vaut pour un point et une heure. Teinter la rivière dessinerait une étendue, donc une position que personne n'a mesurée.
- **Quand les analyses de 2026 paraîtront :** les télécharger, puis `jumeau_bouchon.py juger`, une seule fois, et corriger les phrases qui disent « pas encore publiées ».

## L'air et la chaleur en ce moment, et le rempart du château (30 décembre 2026, version 101)

Demande : voir la pollution et la chaleur en direct, comme le niveau de la Loire. C'est possible pour l'air. Pour la chaleur, ce n'est possible qu'en partie.

- **L'air : mesuré.** « Qualité de l'air » s'ouvre sur la dernière heure de chaque station et sur ses 48 dernières heures. Pas de carte en direct : entre deux stations, personne ne mesure. Le tableau « En direct » a une ligne « Air mesuré ». Détails : [JUMEAU_DIRECT.md](JUMEAU_DIRECT.md).
- **La chaleur : estimée, jamais mesurée en direct.** « Îlots de chaleur » s'ouvre sur le temps qu'il fait, donné par un modèle météo. Du 1er juin au 31 août, si la nuit ressemble à celles du contrôle, une carte estime la dernière nuit terminée. Sinon, une phrase dit pourquoi il n'y en a pas. Les cartes de 13 h et de la nuit prochaine ont raté leur contrôle : elles ne sont pas montrées. Détails : [JUMEAU_BIEN_VIVRE.md](JUMEAU_BIEN_VIVRE.md).
- **Règles à garder.**
  - La nuit porte toujours ses dates. De minuit à 9 h, la dernière nuit terminée est celle de la veille.
  - Un carreau seul est moins sûr que la moyenne : 0,7 °C d'erreur en moyenne, plus de 1 °C une fois sur cinq. Sa valeur est donc arrondie au degré, et rien n'est conclu sous 1 °C.
  - Deux satellites voient la chaleur. Landsat passe vers 13 h, tous les huit jours environ. Aqua passe chaque nuit, sauf sous les nuages. La page ne lit aucune de leurs images en direct.
  - « Réessayer » garde l'appui : une source n'est pas relue deux fois en dix secondes, et le bouton le dit (`reessaie`, dans `tableau.js`).
- **Le rempart.** Le mur sud du château des ducs rejoint maintenant la tour du Port, d'après le LiDAR. D'autres jours entre les murs et les tours sont fermés. Le pied du Fer à cheval, côté est et côté nord, est supposé. Il reste dix petits vides de 0,5 à 2,1 m² dans les toits, dont deux près de la tour des Jacobins, visibles seulement du ciel. Code : `cartes/jumeau/blender_chateau.py`. Le film de présentation a été refait avec le rempart fermé ; les films du 29 décembre peuvent encore montrer l'ancien trou.
- **Non essayé :** un vrai téléphone, Safari, Firefox, un vrai matin d'été.

## Les travaux faciles (30 décembre 2026, version 101)

Onze des quatorze travaux faciles de [JUMEAU_TRAVAUX.md](JUMEAU_TRAVAUX.md) sont faits, dont le premier dans la v100. Relus par deux contrôleurs, puis corrigés.

- **La Loire en une phrase.** Le haut de la page dit si l'eau est haute, à mi-hauteur ou basse, si elle monte ou descend, et l'heure de la prochaine marée. Quand elle dépasse d'un mètre une marée haute ordinaire (2,8 m, calculée), la phrase le dit, en mètres. Ce seuil vient des plus hautes eaux de chaque jour mesurées de 1999 à 2026 : il est dépassé environ 23 jours par an. La crue de février 2026, rejouée dans la page, donne « 2,2 m au-dessus d'une marée haute ordinaire ».
- **Un seul point de départ : l'altitude.** 0 m est à peu près le niveau moyen de la mer. L'échelle du pont, 3,21 m plus bas, n'est plus que dans la fiche. Pour Xynthia (2010), la page montre les deux nombres : 4,67 m mesurés, 4,5 m dans notre calcul heure par heure.
- **L'heure des marées calculées** (après la prévision de Vigicrues, ou quand elle manque). Comparée à 54 marées hautes et 54 marées basses mesurées du 2 au 30 décembre 2026 : les hautes sont à 30 minutes près neuf fois sur dix, 50 au pire ; les basses arrivent le plus souvent 40 minutes plus tard que calculé, 80 au pire. La page arrondit donc à la demi-heure et écrit « à une heure près ».
- **Chaque lieu à sa place.** La visite de Pôle Sud, la porte de l'aérogare et un terrain de football sont corrigés ; un terrain disparu et ses quatre joueurs sont retirés.
- **Visiter et partager.** Deux visites guidées de plus, et un lien qui garde les couches posées par-dessus.
- **Restent :** cinq arrêts sans personne (F4), les adresses à mettre à jour (F11, ton accord), les œuvres à chercher dans Wikidata, qui a refusé (F12), le retard des marées basses calculées (F15) et les figurants à recalculer (F16). Rien n'a été essayé sur un vrai téléphone, ni dans Safari ou Firefox.

## « Un autre jour » : revoir n'importe quel jour depuis 1940 (travail M8, 31 décembre 2026)

Le bouton au calendrier, à côté du curseur d'heure (« Un autre jour » au téléphone, sous « ⋯ »), ouvre un choix de date. La maquette prend la météo, la lumière et la Loire de ce jour-là. La ville reste celle d'aujourd'hui, et la page le dit en premier. C'est aussi une ligne de « Et si… ? » : « Revoir n'importe quel jour ».

| Ce qu'on voit | D'où ça vient | Ce que ça vaut |
|---|---|---|
| Température, vent, rafales, pluie, neige, nuages, heure par heure | Open-Meteo, météo passée depuis 1940 (domaine nouveau pour la page : `archive-api.open-meteo.com` ; gratuit pour un usage non commercial, sans clé, CC BY 4.0) | **recalculée** après coup par des modèles, pas un relevé de station. Sur les huit journées de `journees.json`, face à Météo-France : température à 0,8 °C près une fois sur deux, à 2 °C neuf fois sur dix ; vent à 3 et 7 km/h. La pluie est bien moins sûre (27 mm contre 58 le 19 juin 2024) |
| Lever, coucher, lumière | `soleil()` de `outils.js`, à l'heure légale de l'époque | à moins d'une minute des formules de la NOAA |
| Débit de la Loire à Montjean | Hub'Eau, moyenne du jour (`QmnJ`) | montré seulement s'il est publié pour ce jour |
| Plus haute eau du jour à Nantes | Hub'Eau (`HIXnJ`), depuis le 1er novembre 1999 | idem ; des jours manquent, comme le 26 décembre 1999 |
| Niveau à l'heure choisie | mesuré sur les trente derniers jours environ ; sinon **calculé** par le modèle de marée de `direct.js` avec le débit du jour | 21 cm d'écart une fois sur deux, 54 cm neuf fois sur dix, 1,2 m au pire (54 jours, du 7 novembre au 30 décembre 2026, Loire sous 800 m³/s). Étiré pour passer par la plus haute eau publiée : 16 et 50 cm. La marée basse est la moins sûre : 35 cm d'écart une fois sur deux, 1 m au pire ; au-dessus de 800 m³/s elle n'a jamais été vérifiée. Au-dessus de 800 m³/s, l'écran dit « non vérifié par forte Loire » et ne cite plus d'erreur chiffrée. Pour Xynthia, « La Loire déborde » donne à midi une marée basse 90 cm plus haute (elle décale toute la journée au lieu d'étirer) : la page montre les deux chiffres, sans dire lequel est juste. Avant novembre 1999, c'est « ce que ferait la Loire d'aujourd'hui » : l'écart avec la vraie hauteur n'est pas connu |

- **Ce qui n'est pas rejoué :** trafic, bus, trams, vélos, parkings, air, alertes, brouillard, débordements. Les panneaux des parkings sont retirés pendant ce temps ; une vraie alerte en cours reste affichée avec « Alerte du moment, pas du jour rejoué ». Voitures, passants, avions et hélicoptères sont imaginés ; trams, bus et trains suivent les horaires actuels, et leurs fiches le disent.
- **Quand ça manque :** aujourd'hui, l'avenir, avant le 2 janvier 1940 (le 1er n'est pas publié en entier), une date qui n'existe pas, une source en panne ont chacun leur phrase. S'il manque une seule heure de météo, la journée est dite inconnue : jamais un zéro inventé. Une source muette est attendue quinze secondes au plus.
- **Revenir :** « Revenir au direct », la croix ou Échap. L'heure, le ciel, la Loire et les parkings d'avant reviennent.
- **Le lien** garde le jour et l'heure : `si=jour.AAAAMMJJ.quart d'heure`, comme `si=jour.20100228.48` pour midi.
- **Le code :** `simulation/jour.js` (chargé au premier usage) ; dans `scene.js`, `jourPasse()` tient la Loire, l'heure et la fiche de l'eau ; dans `direct.js`, `modele()` et `passee()` réemploient la même formule de marée. Une crue ajoutée à `crues.json` ou une journée ajoutée à `journees.json` se note aussi dans `CRUES` ou `COMPTEES` : l'essai le rappelle.
- **L'essai :** `node tests/simulation/rejouer.mjs` (34 contrôles, sans connexion) ; `reseau` redemande les trois dates aux services. Critères écrits avant : `tests/simulation/rejouer.json`.
- **À savoir :** choisir un temps dans la barre quitte le jour passé.
- **Le mot du ciel** (« bruine », « ciel clair ») est lu à la même heure que la pluie. La source écrit le temps qu'il a fait pendant l'heure écoulée : il faut donc lire l'heure suivante.
- **L'heure qui passe deux fois**, la nuit du passage à l'heure d'hiver, est suivie de « heure d'été » ou « heure d'hiver ».

## v96 : « Rejouer une journée », d'après les mesures (29 décembre 2026)

Dans « Et si… ? », huit journées marquantes se rejouent heure par heure, à côté d'un jour ordinaire : le premier confinement (17 mars 2020) et une semaine plus tard, le froid et la neige du 11 février 2021, la pluie record du 2 octobre 2021, la Coupe de France du 7 mai 2022, les 42 °C du 18 juillet 2022, l'orage du 19 juin 2024, la tempête Caetano du 21 novembre 2024.

**Rien n'est simulé.** Des comptages publiés, posés à leur place : vélos (Nantes Métropole), voitures présentes dans les parkings et les parcs-relais (Nantes Métropole), électricité (RTE et ODRÉ), température, pluie et ciel (Météo-France). Colonne pleine : ce jour-là. Colonne de verre : un jour ordinaire, la médiane de cinq à huit jours comparables.

**Ce que montre le 17 mars 2020.** De 11 h à midi, plus de vélos qu'un mardi ordinaire (1 211 contre 960) ; puis la chute : 623 contre 1 766 de 13 h à 14 h, 1 004 contre 4 430 de 18 h à 19 h. Sur la journée : vélos − 63 %, parcs-relais − 84 %, parkings − 43 %, électricité − 16 % (non corrigée de la température). Les compteurs ne disent pas pourquoi.

- Données : `.venv/bin/python -I app/scripts/jumeau_journees.py lire`, puis `controles`, puis `ecrire`. Réponses gardées dans `data/jumeau/simulation/journees/`.
- Critères enregistrés avant le calcul : `tests/simulation/journees.json` (commit 295e8fa). Résultats : [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), lot 8.
- Le module : `simulation/journees.js`. `rythme` et `moment` donnent à `circulation.js` la part des vélos à dessiner et l'heure rejouée. En mars 2020, les voitures et les passants suivent aussi la baisse des vélos : supposé, et la page le dit.
- **Pour ajouter une journée :** une ligne dans `journees` (critères), ses faits sourcés dans `FAITS` (script), puis les trois commandes.
- **Pas trouvé en données ouvertes :** le trafic routier passé heure par heure. L'API Avatar du Cerema en a pour Nantes en mars 2020, mais sa licence n'est pas précisée : à demander avant usage. La fréquentation des trams et des bus par jour n'est pas publiée.
- **L'air du premier confinement**, ajouté le 29 décembre 2026 (`simulation/journees_air.js`, chargé pour cette seule journée) : le NO₂ heure par heure au boulevard Victor-Hugo et à la Bouteillerie, du 1er février au 10 mai 2020, face aux mêmes dates de 2017 à 2019. Le curseur de l'heure suit celui de la journée ; la frise permet de regarder un autre jour. Trois choses sont écrites à l'écran : le 17 mars, l'air du boulevard reste dans l'ordinaire (19,4 µg/m³) ; le début de 2020 était déjà plus bas que les autres années, donc toute la baisse ne vient pas forcément du confinement ; 2021 n'est pas une année ordinaire. Les données viennent de `simulation/air.json` : relancer `jumeau_journees.py ecrire` après `jumeau_air.py ecrire`.

**Mise en ligne :** déposée sur Firebase le 29 décembre 2026 ; contenu en ligne non vérifié, le site répond encore « quota dépassé » (509).

**Ce que le jumeau sait rejouer, au 29 décembre 2026 :** la Loire (débits depuis 1975, 19 crues), le vent heure par heure (tempêtes de 2020 à 2024, plus les journées de 1950, 1960 et 1990), le feu de Saint-Donatien (2015), et ces huit journées.

## v95 : « Et si une tempête passait ? » (29 décembre 2026)

Quatrième simulation du menu (`simulation/tempete.js`). Déposée sur Firebase le 29 décembre 2026 avec le cortège et l'incendie. Le quota de transfert du mois est dépassé : le site répond 509 aux visiteurs jusque vers le 2 janvier 2027, et le contenu en ligne reste à vérifier à ce moment-là.

- **Le vent est mesuré.** Ciaran (1er et 2 novembre 2023) et Caetano (21 novembre 2024), heure par heure, à l'aéroport et dans quatre autres stations. Le 3 février 1990 et 156 km/h (Brest) n'ont qu'une rafale. Les arbres penchent et la pluie tombe d'après ces mesures (`instantSi(jour, dec, h, m)` dans `scene.js`).
- **Les rues.** Nombre d'arbres publics de 10 m ou plus qui atteindraient la chaussée en tombant dans le sens du vent, pour 100 m. Carré de 9 km. Toucher une rue donne son compte.
- **Le pont de Cheviré** est fermé aux heures où il l'a été ; les voitures en disparaissent.
- **Contrôles**, avec un raté montré dans la page : [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), « Lot 5 ».
- **Refaire les données** (`app/scripts/jumeau_tempete.py`) : `relief`, `reel`, `controles`, `rues`, `lieux`, `ecrire`, `heures`. Relevés Météo-France dans `data/jumeau/brut/vent/`, non suivis.
- **« Une manifestation dégénère »** (cinquième simulation, `simulation/cortege.js`, refaite en v97). D'abord un mouvement de panique parmi 50 000 personnes ; contrôles et ratés : [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), « Lot 9 ». Au choix, l'ancienne question, « la tête veut entrer dans le centre » : le visiteur choisit la taille du cortège et de sa tête, l'endroit où elle quitte le parcours, sa réaction, et jusqu'à 20 barrages de CRS qu'il ajoute, déplace et retire, avant ou pendant la marche.
  - `foule_calcul.js` : le moteur, sans page, aussi lu par les contrôles. `foule_ouvrier.js` : le calcul en arrière-plan, cinq images par seconde. `foule.bin` : rues à 1 m, refait par `.venv/bin/python -I app/scripts/jumeau_foule.py terrain`.
  - `etat.simu.vide(x, z)` retire voitures, trams et passants d'une zone pendant une simulation (`circulation.js`).
  - Contrôles et ratés : [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), « Lot 7 ».
- **« Saint-Donatien brûle, 15 juin 2015 »** (sixième simulation, `simulation/incendie.js`). Le feu accidentel du toit de la basilique, de 10 h à 18 h, avec le vent mesuré ce jour-là. Le visiteur change l'eau, l'heure du départ et le vent.
  - `feu_calcul.js` : le moteur, sans page, aussi lu par les contrôles. `incendie.json` : façades voisines, points d'eau, trajet, vent. Refait par `.venv/bin/python -I app/scripts/jumeau_incendie.py`, puis `node tests/simulation/incendie.mjs trajet`.
  - Le vrai toit de la maquette s'ouvre là où il a brûlé : `perce()` ajoute une découpe à la matière du bâtiment modelé, sans effet hors de la simulation.
  - Contrôles et ratés : [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), « Lot 6 ».
- `versLibre()` (`etsi.js`) centre maintenant un lieu dans la place libre quelle que soit l'orientation de la vue.
- **Boussole** sous le zoom (`aiguille()` dans `scene.js`) : l'aiguille rouge montre le nord ; un clic tourne la vue vers le nord, le suivant vers le sud. Cachée dans les intérieurs.
- **Feux de la piste** ([`piste.js`](../app/site/jumeau/piste.js)) : allumés du crépuscule à l'aube, toujours affichés, une fiche au clic. La couleur d'un feu dépend du côté d'où on le regarde.
  - Lu dans l'AIP France (AD 2 LFRS, 24 décembre 2026) : types de feux, couleurs, espacements, rampes de 900 m et 420 m, seuil 21 décalé, pentes du PAPI (3,0° et 3,1°).
  - Dessins types français : rangées de la rampe 03, zone de toucher des roues. Place des PAPI : lue sur la carte de l'aérodrome, à une dizaine de mètres près.
  - Supposé : place des feux des voies (elle suit les trajets de `vols.js`), heures d'allumage. Non dessinés : éclats du seuil 21, feux clignotants des points d'attente.
- **Vols réels : possibles et gratuits, mais avec un relais et une clé** (recherche du 29 décembre 2026) : voir [JUMEAU_DIRECT.md](JUMEAU_DIRECT.md), « Avions ». Les vols restent simulés.
- **Constructions absentes de la carte :** plus dessinées. Le relevé en voyait 3 399, dont quelques vraies (cuves et hangar dans l'ouest de Nantes).
- **Pour une nouvelle simulation**, `etsi.js` passe maintenant `dessin` (traits de rue dans un groupe à soi), `sc` et `versScenario`, et lit `clos()` pour retirer les voitures d'une route fermée.

## v94 : « Et si… ? », un menu de simulations et leurs preuves (28 décembre 2026)

Le bouton « Et si… ? » ouvre un menu déroulant. Trois simulations : la Loire déborde, le pont de Cheviré ferme, un immeuble se construit.

**Sous chaque simulation, « Sur quoi ça repose »** (`simulation/preuves.js`) : les contrôles réussis, ratés, pas faits, ou « comparés, sans seuil fixé d'avance » ; ce qui est mesuré, calculé, supposé ou choisi ; ce que le modèle rate ; les sources. Un scénario sans ce bloc ne se publie pas. « Réussi » ne s'écrit que si le seuil était enregistré avant le calcul.

**La Loire déborde** (`simulation/crue.js`). Les 19 crues de la couche « Crues et inondations », avec leur déroulé et leurs chiffres. Le calcul n'a pas changé. Le niveau de la Loire à Nantes est une donnée d'entrée : l'accord avec la crue de février 2026 ne teste que la pente du fleuve. La page le dit, comme elle dit que la rocade nord noyée en février 2026 n'est pas retrouvée (le débit du Gesvres manque). Bâtiments et habitants : dans un carré de 9 km autour du centre de Nantes. La ville détaillée le dépasse (sud de Rezé, est de Saint-Sébastien, nord de Nantes) : l'eau n'y est ni dessinée ni comptée. Les rues coupées n'y sont pas : elles ont raté leurs contrôles (voir [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md), lot 3).

- **Heures des crues, corrigées le 31 décembre 2026 :** `crues.json` compte en temps universel, mais la page l'affichait comme l'heure de Nantes. « La Loire déborde » montre maintenant l'heure de Nantes : une heure de plus l'hiver, deux l'été. Le fichier et l'eau dessinée n'ont pas changé.

**Un immeuble se construit** (`simulation/immeuble.js`). On touche un endroit, on règle les niveaux, la longueur, la largeur, l'orientation. Trois vues : soleil perdu dans la journée, ombre ajoutée à une heure, chantier mois par mois. La page n'écrit jamais « autorisé » : la hauteur permise par le plan d'urbanisme n'est pas dans nos données.

- Le calcul (`simulation/ombre.js`) tourne hors de la page (`ombre_ouvrier.js`), au pas de 1 m, tous les quarts d'heure, sur 1 024 m de côté. Environ 1,5 seconde sur le Mac.
- Il lit le relevé LiDAR découpé en 224 fichiers de 500 m (`couches/dessus/`, 27 Mo au total, 1 à 2 Mo par immeuble), écrits par `.venv/bin/python -I app/scripts/jumeau_ombre.py dessus`. Emprise : x de -2500 à 4500, z de -4650 à 3350. La pose est refusée à moins de 600 m du bord, comme dans les contrôles : au-delà du relevé, rien ne ferait d'ombre.
- Contrôles : `.venv/bin/python -I app/scripts/jumeau_ombre.py`, puis `node tests/simulation/immeuble.mjs`. Critères et résultats, premier essai raté compris : `tests/simulation/immeuble.json`.

**Les couches.** Celle du visiteur s'efface à l'ouverture et revient à la fermeture. S'il en choisit une pendant la simulation, elle garde la ville : la simulation donne ses chiffres sans repeindre.

**Au clavier.** « Au centre de la vue » pose l'immeuble sans la souris.

**Ajouter une simulation :** une ligne dans `SCENARIOS` (`etsi.js`) et un module `simulation/<nom>.js` qui rend `ouvre`, `anime`, `clic`, `ecrit`, `lit`. Critères écrits et enregistrés avant le calcul.

**Mise en ligne :** refusée d'abord par Firebase (10 Go de versions gardées atteints), puis faite une fois la place libérée dans la console. 239 fichiers comparés en ligne, tous identiques ; les trois simulations ouvertes sur le site, sans erreur. Le site pèse 1,8 Go par version : garder 3 versions au plus dans la console. Reste à faire : l'essai sur un vrai téléphone.

## v93 : « Et si le pont de Cheviré était fermé ? » (28 décembre 2026)

Premier scénario de la [phase B](JUMEAU_PHASE_B.md) : les détours, sans bouchon. Bouton « Et si… ? » dans la barre, ou la carte simple à partager : https://rezeau.web.app/jumeau/et-si/ (environ 1,3 Mo, contre 43 Mo pour la maquette).

- **Réseau de calcul**, à part de l'affichage : [`jumeau_simulation.py`](../app/scripts/jumeau_simulation.py) en tire 70 554 tronçons (6 235 km) de la BD TOPO, souterrains et bacs compris, dans `simulation/rues.bin` (1,1 Mo). Les 324 km fermés à tort dans `reseau.bin` n'y sont pas fermés. Passages de la Loire posés à la main dans `simulation_ponts.json`.
- **Calcul** : `simulation/calcul.js`, sans affichage, le même dans la page et sous node. Chemin le plus rapide depuis un lieu vers toutes les rues, avec et sans le pont ; de 5 à 10 ms par calcul sur le Mac, donc pas de tâche de fond.
- **Deux hypothèses** : vitesse moyenne de la BD TOPO seule, puis avec 2 à 8 s d'attente par carrefour. Chaque temps est donné entre les deux. Exemple : Bouguenais vers Atlantis, 9 à 11 min pont ouvert, 24 à 29 min pont fermé.
- **À l'écran** (`simulation/panneau.js`, partagé par les deux pages) : sens fermé, départ, arrivée, trois vues, « Ce que le modèle rate ». Dans la maquette (`etsi.js`), les rues se colorent, le viaduc se vide, et les mesures en direct s'effacent.
- **Lien** : `#si=chevire.deux.difference.0.1.1`. Un point choisi sur la carte n'y est jamais écrit.
- **Contrôles** : `node tests/simulation/trajets.mjs`, douze trajets types et sept règles (un pont fermé ne raccourcit rien, sens uniques respectés, même scénario même résultat…).

**Pas fait :** les bouchons et les reports (lot 2), les camions seuls, l'heure. Le réglage « jour et heure » du plan n'aurait rien changé sans bouchon, il viendra avec le lot 2. **Pas vérifié :** la page sur un vrai téléphone (seulement un écran simulé) ; l'écart avec la fermeture réelle de 2025 ; l'ouverture du pont Anne-de-Bretagne, annoncée de l'île vers le centre pour fin novembre 2026 (case à décocher dans la page).

**Lot 0.** Le robot de mémoire reste maintenant trois heures à chaque passage et relève toutes les 30 minutes ; un résumé par heure et par semaine est gardé pour toujours (`profils/`, branche `memoire`). Lire sa couverture : `jumeau_memoire.py profil DOSSIER`. Courriers prêts : [`DEMANDES_COMPTAGES.md`](DEMANDES_COMPTAGES.md).

## v92 : cinq extérieurs refaits (28 décembre 2026)

Le Zénith, l'aérogare, Mixt, La Cigale et une halle de Basse-Goulaine étaient des boîtes sommaires dehors. Ils sont modelés dans Blender : un fichier par lieu dans `cartes/jumeau/exterieurs/`, assemblé par [`blender_exterieurs.py`](../cartes/jumeau/blender_exterieurs.py), un modèle par lieu pour que la page ne charge que les proches (1,7 Mo en tout).

- **Références** : 45 photos de rue Panoramax (Etalab 2.0 ou CC BY-SA 4.0) et une photo du Zénith de Kalepom (Wikimedia Commons, CC BY-SA 3.0). Elles restent dans `data/`, rien n'en est copié. [`exterieurs_vues.py`](../cartes/jumeau/exterieurs_vues.py) photographie chaque modèle depuis le point de la vraie photo, les deux images côte à côte.
- **Zénith** : tracé de la BD TOPO, hauteurs mesurées sur les photos recalées (coque à 70,5 m NGF, écran du nom à 78 m).
- **Mixt** : salle et cage de scène au LiDAR, qui date d'avant les travaux ; charpente de bois mesurée sur les photos de 2026. Son contrôle a été interrompu à la demande de l'utilisateur.
- **La Cigale** : volume et toits du LiDAR ; façade blanche mesurée travée par travée.
- **Aérogare** : une seule photo, de 2019. La porte par laquelle on visite l'intérieur est dans l'entrée vitrée depuis le 30 décembre 2026 ; elle tombait avant sur un mur nu, 46 m plus loin.
- **Pôle Sud : déplacé le 30 décembre 2026.** Le bâtiment 303769344, pris d'abord pour le centre commercial, porte sur les photos l'enseigne d'un magasin de bricolage : son modèle s'appelle « Halle de commerces ». La visite est maintenant dans le bâtiment 302790130, 600 m au nord-ouest, derrière sa porte sud. L'identité vient d'OpenStreetMap et des magasins situés dedans, pas d'une enseigne vue en photo. Dehors, l'entrée vitrée n'est pas dessinée : la porte s'ouvre dans un mur à fenêtres.
- Dans la version légère, `metropole.py bati` retire désormais les bâtiments remplacés par un modèle (`remplaces()`).

**Refaire un lieu** : `EXT_LIVRE=1 Blender -b --factory-startup --python cartes/jumeau/blender_exterieurs.py -- zenith`, puis `assembler.py` pour son carré (Mixt `n1516`, La Cigale `v23`) ou `metropole.py bati` pour les autres, enfin `assembler_ile.py`.

Pas regardé dans la page avant la mise en ligne, à la demande de l'utilisateur.

## v91 : la galerie des intérieurs (28 décembre 2026)

Une icône photo, à côté des nouvelles et de la radio, ouvre [`galerie.js`](../app/site/jumeau/galerie.js) : les 126 lieux à visiter, chacun avec un aperçu, rangés en sept genres, et un bouton « Au hasard ». Un clic sur un aperçu fait entrer dans le lieu ; l'icône reste là pendant la visite pour passer à un autre. À la première venue, une bulle annonce les lieux à visiter, puis s'en va.

- Les aperçus sont **pris dans la maquette**, jamais copiés des photos de référence. Ils pèsent 1,7 Mo en tout et ne se chargent qu'à l'ouverture, au fil du défilement.
- [`apercus.mjs`](../cartes/jumeau/apercus.mjs) les prend : trois vues depuis l'entrée, ou, pour les grandes salles cachées derrière un hall, la vue qui porte le plus loin. La vue de chaque lieu est ensuite choisie à l'œil ; les plus sombres sont éclaircies.
- Un nouvel intérieur demande donc son aperçu et son genre dans `galerie.js` (sans genre, il se range dans « Autres lieux »).

Contrôlé : les 126 images, l'entrée dans deux lieux, « Au hasard », Échap, et neuf tailles d'écran, de 360 à 1 650 pixels (pas sur un vrai téléphone).

Le plan de la phase B, la simulation de la ville, est dans [JUMEAU_PHASE_B.md](JUMEAU_PHASE_B.md).

## v90 : les avions et les hélicoptères de secours (28 décembre 2026)

Nouveau module [`vols.js`](../app/site/jumeau/vols.js), branché sur « Circulation » avec sa case « Avions et hélicoptères ». **Tous les vols sont simulés, et chaque fiche le dit.**

| Élément | Vrai ou relevé | Supposé |
|---|---|---|
| Piste 03/21 | longueur de 2 853 m (2 850 m dans la maquette), seuil 21 décalé de 262 m : AIP France, AD 2 LFRS, 24 décembre 2026 (corrigé en v95) | – |
| Voies et huit postes | repérés sur la photo aérienne | le poste occupé par chaque avion |
| Nombre de vols | environ 140 par jour (51 300 en 2023), aucun de minuit à 6 h | l'heure de chaque vol, tirée au sort : le programme d'un même jour est toujours le même |
| Sens de la piste | on se pose face au vent affiché dans la page | par vent faible, la 03, la plus utilisée au deuxième trimestre 2025 |
| Trajectoires | descente à 3°, 3,1° par le nord ; l'axe passe à environ 340 m au-dessus du centre | le virage vers l'ouest après un décollage vers le nord, les vitesses |
| Avions | proportions d'un moyen-courrier et d'un avion régional | couleurs : aucune compagnie n'est imitée |
| Hélicoptère du Samu 44 | un H145 D3 sur le toit-terrasse face à l'Hôtel-Dieu (toit à 23,7 m au LiDAR), vols bas le long de la Loire | ses missions, ses couleurs |
| « Dragon » | l'indicatif et les couleurs des hélicoptères de la Sécurité civile | sa venue à Nantes : aucune base « Dragon 44 » n'a été trouvée. Un clic sur l'hélicoptère du Samu le fait venir |

Sources des faits : bilan du bruit du deuxième trimestre 2025 et consultation sur le bruit 2025-2029 de Nantes-Atlantique, fiche de l'aérodrome LFRS, manuel IVAO de Nantes, Ouest-France (arrivée du H145 en mai 2022).

Contrôlé : vingt jours de programme (149 vols par jour en moyenne, aucun la nuit, 135 s au moins entre deux vols), les quatre sens d'arrivée et de départ, les fiches au clic, la case, de jour, de nuit et à la taille d'un téléphone (pas sur un vrai téléphone).

Limites : les avions garés visibles sur la photo aérienne restent peints au sol, sous les avions en volume ; deux avions peuvent se croiser sur les voies de circulation.

## v89 : cent cinq intérieurs de plus, demandes d'amélioration (28 décembre 2026)

126 lieux à visiter au total. La modélisation des intérieurs a été **arrêtée à la demande de la personne** le 28 décembre 2026 : ne pas la relancer sans nouvelle demande.

Vingt-neuf lieux de plus sont modelés, branchés et ouverts dans la page (la [vague 1](INTERIEURS_VAGUE_1.md) est complète) :

| Lieux | À savoir |
|---|---|
| Hôtel de ville (salle Paul-Bellamy), musée Dobrée, Maison radieuse, chapelle de l'Oratoire | place des salles dans le bâtiment supposée ; on entre à Dobrée et à l'hôtel de ville par un mur sans porte dehors |
| Palais des sports de Beaulieu, Muséum | montrés avant leurs travaux ; la fiche le dit |
| Stereolux, Magmaa, Mixt | lieux et mobilier d'après photos ; plan du hall de Mixt supposé, son hall manque dehors |
| Notre-Dame-de-Toutes-Joies, chapelle de Bongarant | décor d'après photos, vitraux abstraits |
| Stade de la Beaujoire, Zénith | gradins et charpente d'après photos ; hall et tunnels supposés |
| Aérogare, Pôle Sud | une partie de la salle vue sur photo, le reste supposé |
| Théâtre 100 Noms, Ferrailleur, Café-Théâtre, Bonne-Garde | place dans le bâtiment et une partie des salles supposées |
| Radisson (ancien palais de justice), Sōzō | hall du Radisson inventé ; la chambre de Sōzō est ramenée au rez-de-chaussée |
| Planétarium, piscine Léo-Lagrange | une seule photo chacun ; le bassin est supposé |
| Musée de l'imprimerie, Maison des Hommes et des Techniques | machines simplifiées ; une seule photo pour la seconde |
| Mystérieuse Librairie, Petite Gare, Imaginarium | plan recomposé ; l'Imaginarium est peut-être fermé |
| Rame Alsthom TFS | rame arrêtée, visible seulement dans la visite, à l'arrêt Chantiers Navals |

- **La fiche d'un immeuble mène au lieu qu'il abrite** (« Entrer : La Cigale »), même s'il y en a plusieurs. Avant, elle ouvrait un intérieur imaginé. Le lien est écrit par `cartes/jumeau/hotes.py`, **à relancer après chaque ajout dans `liste.js`**.
- Dans `liste.js`, un nom qui commence par « = » doit être le nom entier, pour écarter les homonymes.
- Hors de la zone détaillée (Zénith, aérogare, Pôle Sud, Bongarant), le bâtiment reste sommaire dehors, avec de fausses fenêtres.
- **Le bas de chaque fiche** (`autour.js`) mène au même endroit dans OpenStreetMap, Panoramax et Street View. Rien n'est envoyé tant qu'on n'ouvre pas le lien. Les véhicules et piétons n'en ont pas : ils bougent.
- **« Demander une amélioration »** est au même endroit, et derrière le crayon du bandeau dans un intérieur. La demande (genre, texte, lieu, identifiant, position, vue) va dans la collection Firestore « demandes » : écriture seule, sans nom ni adresse demandés, formule gratuite. On la lit dans la console Firebase ou avec `app/scripts/demandes_lire.py`. Les règles sont dans `firestore.rules` (`firebase deploy --only firestore:rules`) ; sans elles, tout envoi est refusé. Pas de protection contre un envoi en masse, à part une pause de 20 s dans la page.
### Vague 2 : les lieux suivants

[Photos approuvées](INTERIEURS_VAGUE_2.md) le 28 décembre 2026. Chaque lieu a été ouvert dans la page, sa porte regardée depuis la rue, et son bâtiment cliqué pour de vrai (sauf les deux véhicules). Le détail de ce qui est mesuré, vu ou supposé est dans la fiche de chaque visite.

| Lieux | À savoir |
|---|---|
| Lulu Rouget, Freia, Little Atlantique, Tapage, Hôtel de France, MDM, LAPS, Bowlcenter, trampoline | Bowlcenter et LAPS : bâtiment déduit ; Tapage en partie supposé ; Freia mène du trottoir au 6e étage |
| École d'architecture, HAB Galerie, Manufacture, Atlantide, auditorium de Rezé, Maison Maubreuil, mairie de Doulon | place de la HAB Galerie dans le hangar et entrée de l'Atlantide supposées |
| Sainte-Thérèse, Saint-Similien, Saint-Clément, Toutes-Aides | l'église dehors mène à la visite |
| Trocardière, patinoire, piscine des Dervallières | la piscine est en partie supposée |
| Rame Incentro, e-Busway | sans bâtiment : on y monte par un arrêt |
| Serres du Jardin des plantes (aride, Canaries, tropicale), serres du Grand-Blottereau | **la serre des Canaries manque dehors** (absente de la BD TOPO) ; aile de la serre tropicale supposée ; bâtiment du Blottereau déduit |
| Marché des Arts, Agronaute, halles 1 et 2, Halle 6 Est, école des beaux-arts | bâtiment de Halle 6 Est déduit ; rue intérieure des beaux-arts supposée |
| Châteaux de Maubreuil, du Portereau, du Pé, de la Frémoire, de la Gaudinière, abbaye de Villeneuve | plans supposés ; bâtiment du Portereau à confirmer |
| Piscine du Petit-Port, Mangin, tennis Pascal-Laporte | on arrive au bord du bassin ; la terre battue est peut-être dans la halle voisine |
| Fleuriaye, Odyssée, théâtre Beaulieu | place des salles supposée ; **la salle de Beaulieu est inventée**, seul le foyer est sur photo |
| Montfort, Lourdes, Saint-Pasquier | vitraux simplifiés |
| Balthazar, Oldegar, Voltaire Opéra, Le Reflet, Le Romarin, Chants d'Avril, Belle de Jour, Debotté, Grand Bain | souvent une seule photo : le côté rue est supposé ; pavillon de Belle de Jour probable |
| Portevent, Cyclope, CO2 Club, BattleKart, City Kart | fermeture de Portevent annoncée pour octobre 2026, non vérifiée ; photos de BattleKart peut-être prises ailleurs ; bâtiment de City Kart probable |
| Grand Val, Locomotive, Solilab, Séraphine, IEA, Le Palace, CAP 44 | CAP 44 : fermé au public, montré avant travaux ; Solilab : 58 m de halle sur 87 |
| Saint-Étienne, Saint-Hermeland (Saint-Herblain et Indre), Saint-Léger, Saint-Martin de Vertou, Saint-Pierre de Carquefou | nef de Carquefou sur aucune photo, donc supposée |
- **Dernier paquet non terminé (16 lieux) :** 14 modules sont restés sur le Mac, hors du dépôt et de `liste.js`. Terminés mais ni branchés ni contrôlés : Saint-François, Sainte-Bernadette, médiathèque centrale, Bias, Colors Club, Heb-Ken.
- **Écartés :** l'église Saint-Symphorien (photos de stalles seulement) et Les Rigolettes (une étagère).
- Un point de la carte mène à la visite s'il porte le nom du lieu **et** se trouve à moins de 150 m ; écoles, parkings et stations sont exclus (`lieuxDits`).
- `regards`, dans le module d'un lieu, tourne le premier regard du visiteur quand la porte fait face à un mur.
- **Vue de départ** plus haute (640 m), choisie par la personne.

**Après la v89, dans cet ordre** (décidé le 28 décembre 2026) : les avions et l'hélicoptère Dragon en vols simulés, puis l'extérieur des lieux qu'on visite mais qui restent sommaires dehors (Zénith, aérogare, Pôle Sud, Mixt, La Cigale).

## v88 : dix lieux de plus à visiter (28 décembre 2026)

Premier lot du [top 500](TOP_500_INTERIEURS.md). Les photos de repère ([liste](INTERIEURS_LOT_1.md)) restent dans `data/`, ni publiées ni copiées dans la maquette ; peintures, vitraux et affiches sont des compositions abstraites.

| Lieu | Mesuré | Vu sur les photos | Supposé |
|---|---|---|---|
| La Cigale | emprise, porte sur la place | décor Art nouveau, mobilier | forme et place des trois salles, hauteurs |
| Le Lieu Unique | aile, hauteurs du dehors | atelier 1 | hall, bar, porte, place de l'atelier |
| Tour LU | enveloppe, dôme | panneaux, escalier, salle du dôme | altitude des étages, sens de l'escalier |
| Le Nid (fermé depuis 2020, montré tel qu'il était) | sommet de la tour | cigogne, coquilles, terrasse | place exacte du mobilier. On entre au pied de la tour |
| Le Cinématographe | rien : le relevé date du chantier | la grande salle | hall, étages, place des salles ; dehors, le bâtiment neuf manque |
| Cité des congrès | volumes de l'auditorium et de la scène | scène, sièges, projecteurs | dessin du parterre et du balcon, foyer, entrée |
| Gare | mezzanine, toits, escaliers des quais, halls | arbres, charpente, sol, boutiques | halls bas, boutiques, horaires affichés |
| Saint-Donatien et sa crypte | murs, travées, voûtes d'après le dehors | décor, mobilier, crypte | plan de la crypte |
| Notre-Dame-de-Bon-Port | murs, coupole, baies | décor, chaire, lustre | voûtes, chapelles d'angle |
| Chapelle de l'Immaculée | plan | voûtes, vitraux, autel, tribune | hauteurs |
| Maillé-Brézé | coque et superstructures | passerelle, infirmerie, poste, machines, poste électrique | ordre et place des pièces |

- Un fichier par lieu dans `app/site/jumeau/interieurs/lieux/`, chargé seulement quand on entre. Quatre fichiers sont serrés ; leur version lisible est dans `cartes/jumeau/interieurs_sources/`.
- Contrôlé dans la page : l'entrée de chaque lieu, le seuil côté rue, la ville vue des fenêtres du Nid, de la gare, de la tour LU et de La Cigale. Pas essayé sur un vrai téléphone.
- **Fiches corrigées :** l'ancien palais de justice et le château de la Persagotière ouvraient la visite d'un autre bâtiment.
- **Radios :** quand une station ne répond pas, un message nomme la cause probable (réseau d'entreprise ou d'école) et donne le lien de son site.
- **À corriger dehors :** l'ancien hall au toit de toile de la gare sud est habillé en immeuble à fenêtres ; le nouveau bâtiment du Cinématographe manque.
- **Mise en ligne :** refusée d'abord par Firebase le 28 décembre 2026 (quota de 10 Go de versions gardées atteint, comme le 23 décembre), puis faite le même jour une fois la place libérée dans la console. 16 fichiers comparés en ligne, tous identiques. Si le refus revient : réduire le nombre de versions gardées dans la console, puis relancer.
- **Suite :** les 148 lieux qui ont des photos, puis des photos à chercher pour 225 autres ; un intérieur type, signalé comme imaginé, pour ceux qui n'en ont pas. Prochaine liste : [vague 1](INTERIEURS_VAGUE_1.md).

## v87 : les rues, les lampadaires, le réseau de chaleur et les radios (28 décembre 2026)

- **Trottoirs.** `cartes/jumeau/cadastre.py` lit les parcelles de la BDNB (déjà sur le disque) et en tire le domaine public. Le trottoir remplit l'espace entre la chaussée et les parcelles, jusqu'à 6 m, et ne monte plus sur les jardins. Là où une rue passe dans une parcelle (de 0 % des rues au centre à 67 % ailleurs), l'ancienne bande de 2 à 2,5 m reste. Marche de 14 cm, abaissée aux passages.
- **Sols dessinés partout.** Les 74 carrés qui montraient encore la photo aérienne ont un sol redessiné (Rezé, Pirmil, butte Sainte-Anne, est de Nantes). Les pelouses privées restent vertes derrière la limite de parcelle. Le lissage du terrain se calcule par dalles de 500 m : un groupe de carrés prenait plus de 6 Go d'un bloc.
- **Tram.** 51,5 km de voie d'après OpenStreetMap, voie par voie, en trois poses : rail à gorge dans la rue (39,4 km), rail dans l'herbe (0,4 km), rail sur traverses et ballast (11,8 km). Là où une rue croise la voie, le rail redescend au ras de la chaussée. La fiche dit laquelle.
- **Lampadaires.** `app/scripts/jumeau_eclairage.py` pose 38 008 mâts (10 289 avant), d'après les 97 473 luminaires de la métropole : un mât par support, deux supports à moins de 40 cm n'en font qu'un. Les projecteurs, réglettes et spots relevés sans hauteur ni support ne deviennent plus des mâts (`sans_mat`, v99) : 13 des 22 projecteurs du théâtre Graslin étaient dessinés en lampadaires de 8 m, sur ses marches et le long de ses murs ; 520 faux mâts retirés, règle déduite des données, non vérifiée lieu par lieu. `couches/eclairage.bin` (273 Ko) les range par case de 500 m ; `carres.js` ne crée que ceux des alentours, avec les cinq modèles existants. La nuit, les 345 carrés éclairés reçoivent leur lumière.
  - 7 767 hauteurs manquent à l'inventaire : c'est la médiane de la rue, à défaut de la commune, et la fiche dit « supposée ». Les deux tiers des mâts n'ont pas de couleur relevée : ils sont gris, et la fiche le dit. Le sens de la crosse n'est pas publié : elle est tournée vers la rue la plus proche.
  - Pas de mât pour les 4 324 lanternes de façade, ni pour les spots, bandeaux et projecteurs sans hauteur (180 autour de la place Royale), ni pour les luminaires posés au sol.
- **Radios.** `radio.js` : huit stations nantaises, choisies dans une petite liste. Rien n'est demandé à une radio avant le clic ; le son vient directement de son diffuseur.
- **Réseau de chaleur.** `app/scripts/jumeau_chaleur.py` écrit `couches/chaleur.bin` (67 Ko), lu par la couche « Réseau de chaleur » : conduites du PLUm (284 km de traits, environ 216 km de rues), 1 825 bâtiments raccordés d'après la BDNB, 570 de plus d'après leur diagnostic, et cinq sites de production avec leur puissance autorisée. Le tracé ne dit ni le nom du réseau, ni le diamètre, ni ce qui est en service ; aucune conduite n'y figure près de la chaufferie de la Trocardière.
- **À demander à la métropole :** la liste est dans [DEMANDES_NANTES_METROPOLE.md](DEMANDES_NANTES_METROPOLE.md).
- **Refaire :** `cadastre.py`, `revetement.py <carrés>`, `jumeau_mobilier.py`, `jumeau_eclairage.py`, puis `assembler_ile.py`. Sur une machine chargée, `OUVRIERS=2` devant la commande.

## v86 : la fiche des bâtiments et les prix (28 décembre 2026)

- **Refaire :** `.venv/bin/python -I app/scripts/jumeau_foncier.py`, puis `verifier`. À relancer après `jumeau_couches.py batiments`, dont il suit l'ordre. Aucun téléchargement : il lit `bdnb44.zip` et `dvf/*.csv`, déjà pris par `jumeau_brut.py`.
- **Ventes.** 39 023 ventes de 2021 à 2025 (DVF géolocalisées), rattachées aux bâtiments par la parcelle. Une vente = un `id_mutation`, son prix n'est compté qu'une fois. La fiche montre le prix médian au m², celui du quartier, les trois dernières ventes, puis toutes sur demande. 24 % des bâtiments ont une vente, 21 % un prix au m².
  - Le prix au m² ne vient que d'un logement vendu seul, sans local d'activité, entre 500 et 15 000 €/m². Un logement vendu sur plan n'a pas de surface publiée.
  - La vente est rattachée à la parcelle, pas au bâtiment exact ; un groupe étalé sur plus de quatre parcelles ne garde que la principale.
  - Vie privée : le mois et non le jour, ni nom, ni numéro de lot ; les noms de copropriétés, parfois des patronymes, ne sont pas repris.
- **Aussi dans la fiche :** murs et toit, copropriété, logements sociaux, consommation et étiquette climat du diagnostic, plan de prévention des inondations, retrait des argiles, identifiant national du bâtiment (RNB, 97 %).
- **Deux couches de plus** dans « Bâtiments » : « Prix au m² des ventes » et « Logements sociaux, copropriétés ».
- **Limites :** l'emprise des couches (9 km de côté). Au-delà, voir « La fiche des bâtiments dans les 24 communes ». L'indicateur de surchauffe des bâtiments (ISB) n'est pas dans la base ouverte du département. Pas d'évolution des prix dans le temps : cinq ans de ventes seulement.
- **Poids :** `foncier.bin` 411 Ko, `ventes.bin` 303 Ko, `rnb/` 98 Ko par tranche de 8 192 bâtiments, chargés au premier clic sur un bâtiment.

## v85 : le Sillon de Bretagne et un menu plus direct (28 décembre 2026)

- **Sillon de Bretagne (Saint-Herblain).** `sillon()` dans `cartes/jumeau/ville_releve.py` mesure les gradins sur le relief LiDAR HD de l'IGN au pas de 0,5 m (`data/jumeau/sillon/MNS.tif` et `MNT.tif`, 700 m de côté, service WMS de data.geopf.fr) ; `sillon()` dans `blender_ville.py` le dessine. Onze blocs, toit à 84 m du sol, mât à 113 m. Les sources publient 97 m et 123 m : la fiche donne les deux. Étage de 2,70 m, déduit des gradins.
  - Supposé : dessin des fenêtres, répartition du blanc et du gris, épaisseur du mât. Le bardage d'aluminium gris et blanc et les menuiseries anthracite viennent de textes, pas d'une photo relue. Les tours d'ascenseurs du côté sud manquent.
- **Menu des couches.** Six thèmes, toujours tous visibles. Rond : la couche colore la ville, une seule à la fois ; carré : elle s'ajoute. La légende d'une couche de couleur s'ouvre après la liste, pour que rien ne bouge quand on passe de l'une à l'autre.
- **Sans rouvrir le menu**, les flèches ‹ › de l'étiquette du haut passent à la donnée voisine du même thème, et une petite légende (`#cle`) reste sur la carte quand le menu est fermé.
- **« Retirer de la maquette » est supprimé**, à la demande de l'utilisateur : trottoirs, mobilier, bateaux, trains, œuvres, cimetières, communes et leurs limites sont toujours affichés.

## v84 : l'hôpital, la raffinerie et le menu des couches (28 décembre 2026)

- **Nouvel hôpital (Loire Santé).** Le jumeau montrait le chantier de 2024 : des ailes à mi-hauteur et des mâts de grue pris pour des tours. Les 23 bâtiments de la BD TOPO sont remodelés par `hopital()` dans `cartes/jumeau/blender_ville.py`. Quatre blocs ont la hauteur de toit mesurée au LiDAR, les autres celle de la BD TOPO. Façades supposées.
- **Grues.** 13 grues du chantier de 2024 sont retirées. Deux sont placées 100 m plus à l'ouest, sur la parcelle libre, d'après le signalement d'un utilisateur : aucune mesure ne le confirme et leur fiche le dit. Mode `corrige` de `app/scripts/ajouts/grues.py`.
- **Raffinerie Béghin-Say.** Le modèle de la v60 était posé sur le mauvais bâtiment. Il est refait sur la vraie raffinerie, juste à l'ouest : halles, entrepôt, sheds, silo et cheminée mesurés au LiDAR ; étendue du bleu et vitrages supposés.
- **À l'ouverture**, « Circulation », « Tram et bus » et « Services et équipements » s'allument dans tous les rendus, téléphone compris, sauf si la personne les a retirés (`jumeau2-…` dans son navigateur). Le menu s'ouvre de lui-même sur ordinateur et tablette ; au téléphone, un bouton « Couches » ouvre la rangée du haut. « La ville aujourd'hui » attend derrière son bouton, avec le nombre d'alertes.
- **Le menu** est rangé par thèmes, un seul ouvert à la fois (`THEMES` dans `couches.js`). « Bien vivre à Nantes » est en tête, sur toute la largeur, et ouvert au départ : chaleur, air, eau, moustique, délinquance. Une couche ajoutée sans être citée tombe dans « Vie en ville » (`RESTE`) : l'inscrire dans un seul thème, celui où tournent les flèches.

## « La ville aujourd'hui »

L'encart lit en direct les alertes et l'agenda de Nantes Métropole : titre, date, lieu et lien, rien d'autre. Un clic mène au lieu sur la maquette. Aucun article de presse n'est repris : les conditions des journaux l'interdisent.

**L'historique.** Ces sources n'ont pas de passé : `app/scripts/jumeau_nouvelles.py` les note au fil des jours, un fichier par mois. La tâche `.github/workflows/nouvelles.yml` le lance toutes les six heures et range le résultat dans la branche `nouvelles`. GitHub ne lance une tâche planifiée que depuis la branche `main`. Sans elle, la page montre la copie livrée dans `couches/nouvelles/`. L'historique commence le 23 décembre 2026.

**Avant cette date**, l'encart montre la « Chronologie de Nantes » de Wikipédia (CC BY-SA 4.0), refaite par `jumeau_nouvelles.py chronologie`.

## Entrer dans les bâtiments

Devant une porte, ou depuis la fiche d'un bâtiment, un bouton « Entrer » (touche E) ouvre une visite. `app/site/jumeau/interieurs.js` gère l'invitation, le bandeau et la sortie ; `interieurs/` fabrique les pièces dans le navigateur ; `cartes/jumeau/interieurs.py` prépare l'emprise, les étages et la porte de chaque bâtiment.

- **89 % des bâtiments** des 108 carrés du niveau complet se visitent (35 876 sur 40 337) ; les autres sont trop petits ou n'ont pas de données. Dans les 240 carrés du niveau intermédiaire, seuls les lieux modelés s'ouvrent.
- **Mesuré ou repris de la maquette :** emprise, hauteur, façades et fenêtres.
- **Imaginé :** pièces, cloisons, meubles et place exacte des portes. Le bandeau de la visite le dit toujours.
- **126 lieux ont un intérieur modelé, simplifié :** passage Pommeraye, cathédrale, théâtre Graslin, palais de justice, Nefs, musée d'Arts, Saint-Nicolas, Sainte-Croix, château, Mémorial, les onze de la v88 et les 105 de la v89. La galerie (v91) les montre tous.
- Après chaque réassemblage d'un carré, relancer `cartes/jumeau/interieurs.py <carré>` : le rang des bâtiments doit rester le même.

## Où en est la maquette (30 décembre 2026)

- **Couverture détaillée (v82, 28 décembre 2026) :** 348 carrés de 500 m, soit l'île de Nantes, le centre-ville et les quartiers qui l'entourent (Hauts-Pavés, Saint-Félix, Saint-Donatien, Malakoff), Pirmil, la butte Sainte-Anne, Rezé (Trentemoult, Pont-Rousseau, le centre, la Trocardière, la Blordière, Ragon), Saint-Sébastien-sur-Loire et les autres quartiers de Nantes (Zola, Procé, Longchamp, Petit-Port, Doulon, le Breil, Chantenay, le Pont-du-Cens, le Landreau, Nantes Sud, la Beaujoire et des quartiers du nord, de l'est et de l'ouest) ; 124 759 bâtiments, dont 21 921 dans les carrés de Rezé, 19 737 dans ceux de Saint-Sébastien et 51 786 dans les quatre lots de Nantes. Autour, la ville reste en volumes simples.
- **Fluidité sur un Mac M4 au calme, fenêtre de 1211 × 908 :** 15 à 19 ms par image en rendu détaillé, 5 à 6 ms en rendu léger. À Rezé, fenêtre de 1024 × 768 : 21 à 24 ms en détaillé, 8 ms en léger. Avec les 108 carrés, fenêtre de 1280 × 800 : 7 à 11 ms en léger.
- **Première visite :** environ 43 Mo, mesurés le 28 décembre 2026. À alléger : voir « Le volume gratuit », plus haut. Le reste arrive en se déplaçant.
- **Photos de façades :** `assembler.py` refuse un carré dont les photos n'ont pas été relues (visages, plaques, défauts), puis recalculées. Voir `cartes/jumeau/relecture.py`.

### Ce qui reste (listé le 28 décembre 2026, relu le 30)

La liste à jour des travaux ouverts est dans [JUMEAU_TRAVAUX.md](JUMEAU_TRAVAUX.md). Les heures de calcul sont mesurées sur les trois lots de Nantes : 2 h 30 à 2 h 45 pour 40 carrés, Mac allumé et branché. Les durées de développement sont des estimations, contrôles et mise en ligne compris.

| Chantier | Contenu | Durée |
|---|---|---|
| Le reste de la métropole | 392 carrés d'au moins 100 bâtiments (environ 70 % des bâtiments qui manquent) ; 620 à partir de 50 ; 1 007 à partir de 20 | 26 h, 41 h ou 67 h de calcul ; 1,4, 2,2 ou 3,5 Go à publier |
| Hélicoptère de secours « Dragon » | en vol simulé depuis la v90, avec les avions | fait |
| Machine à remonter le temps | fait : treize crues passées, deux tempêtes et huit journées (v94 à v96), puis n'importe quel jour depuis 1940 (« Un autre jour ») | fait |
| Films | l'outil est fait (`filmer.mjs`) et deux films sont montés. Restent ceux des crues et des tempêtes | 1 h 30 à 2 h |
| Prix de l'immobilier | évolution des prix (les ventes par bâtiment sont faites en v86). Les ventes ouvertes ne couvrent que quelques années (2021 à 2025 dans le projet) ; sur 50 ans, seulement des indices, sans détail par quartier | 2 h |
| Fiche de chaque bâtiment | faite en v86 sur les 9 km du centre ; à étendre aux communes | 1 à 2 h |
| Risques et bruit | Géorisques, bruit de l'aéroport | 1 h |
| Première visite plus légère | environ 43 Mo mesurés le 28 décembre 2026, dont 26 Mo de données 3D ; le trafic gratuit de Firebase (360 Mo par jour, ou 10 Go par mois) n'en permet qu'environ 8 par jour. À faire avant d'étendre la carte ou de la partager largement | à estimer |
| Téléphone | essai sur un vrai téléphone, jamais fait, puis corrections | 1 à 2 h |

Les relevés `.las` des carrés du centre ont été effacés pour libérer 13 Go. `cartes/jumeau/preparer.py <carré>` les refait à l'identique depuis les dalles gardées ; il le faut avant de relancer `facades.py`, `sol.py` ou `ajouts/grues.py` sur ces carrés.

### Travaux livrés le 23 décembre 2026, et ce qui reste

| Lot | Livré | Reste |
|---|---|---|
| 1. L'eau | bâtiments touchés, mer de 2100, repères de crue, PPRI, Loire en pente, Sèvre retenue, berges | recalculer les 21 crues avec la pente mesurée (remis à plus tard) |
| La 3D | bateaux, trains, caténaires, œuvres d'art, cimetières ; les 3 399 constructions absentes de la carte ne sont plus dessinées (v95) ; façades de Feydeau et Commerce, terrasses, quais de tram ; douze œuvres et lieux connus au dessin propre ; hôtel de ville, marché de Talensac, préfecture, Cité des Congrès et palais de la Bourse modelés dans Blender ; quais de la gare et leurs abris, Hangar à bananes, Mémorial de l'abolition de l'esclavage, CHU Hôtel-Dieu, Muséum d'histoire naturelle, serres du Jardin des plantes, Manufacture des tabacs, Lieu Unique, lycée Clemenceau | à modeler ensuite : la liste des 100 lieux, plus bas ; fils des caténaires du chemin de fer (rails et fil du tram : faits, v66) ; bâtiments du nord de l'îlot de l'hôtel de ville |
| 2. Le réalisme | saisons, vent qui penche les arbres, arrivée au sol dégagée | photos de façades (environ 1 % des façades), nouveau pont Anne-de-Bretagne, toits des 2 594 volumes simples (nouvel hôpital : fait, v84) |
| 3. Le direct | tableau des mesures, parkings et parcs-relais, air, pollens, rejouer les 48 dernières heures (robot GitHub, voir JUMEAU_DIRECT.md) | rien : les avions sont simulés (v90), les vols réels sont écartés |
| 4. Couches calculées | hauteur du sol sur la Loire dans les fiches, outil de mesure et coupe du relief, heures de soleil en hiver et en été, sols imperméables | potentiel solaire des toits selon leur pente |
| 5. L'usage | lien partageable, quatre visites guidées, fiches et panneaux posés au-dessus de la barre au téléphone | curseur avant / après |
| 6. L'étendue | les 24 communes en version légère (24 décembre 2026, voir « La métropole entière ») | textures allégées, reste de la métropole au niveau intermédiaire (voir « Étendre à la métropole : note de reprise »), serious game |

### Les 100 lieux à remodeler

Liste demandée le 23 décembre 2026, portée de 50 à 100 le même jour : des bâtiments, des places, des jardins, et tout ce qui n'est aujourd'hui qu'une surface plane dans la maquette (terrains de sport, aires de jeux, pontons, quais de tramway, parvis, cimetières). Deux lieux par mise en ligne jusqu'à la version 59 ; ensuite, à la demande du 23 décembre au soir, dix travaux terminés par commit et par mise en ligne. Ordre de travail : les bâtiments 5 à 9 déjà relevés, puis ce qui est plat aujourd'hui (10 à 37 et 51 à 90), enfin les autres bâtiments (38 à 50 et 91 à 100). La place de chacun (x vers l'est, y vers le nord, repère « île ») vient d'OpenStreetMap (ODbL), relevée le 23 décembre 2026 ; tous sont dans des carrés déjà livrés. Depuis la v87, le sol de tous ces lieux est redessiné : « à faire » désigne ce qui manque encore dessus (fontaines, grilles, mobilier), à vérifier d'abord dans la page.

- **Un bâtiment** garde son volume et ses toits du LiDAR ; ses murs sont recomposés (`blender_ville.py`).
- **Une place** reçoit ses monuments (fontaine, statue, colonne), et les façades qui l'entourent quand elles forment un ensemble.
- **Un jardin** reçoit ses bassins, kiosques, statues, grilles et allées ; les arbres restent ceux du relevé.
- **Une famille de surfaces** (« tous les terrains de football », « tous les pontons ») compte pour un lieu : chaque emprise d'OpenStreetMap reçoit son équipement type (buts, filets, paniers, abris, passerelles). Le nombre entre parenthèses est celui des emprises trouvées dans les carrés livrés.

| N° | Lieu | Genre | Place (x, y) | État |
|---|---|---|---|---|
| 1 | Lieu Unique | bâtiment | 1663, 993 | en ligne (v50) |
| 2 | Lycée Clemenceau | bâtiment | 1728, 1392 | en ligne (v50) |
| 3 | École d'architecture | bâtiment | 720, 134 | en ligne (v51) |
| 4 | École des beaux-arts (halles Alstom) | bâtiment | 450, 83 | en ligne (v51) |
| 5 | Gare de l'État (Maison des syndicats) | bâtiment | 545, -154 | en ligne (v52) |
| 6 | Médiathèque Jacques-Demy | bâtiment | 378, 611 | en ligne (v52) |
| 7 | Stade Marcel-Saupin | bâtiment | 2191, 728 | en ligne (v53) |
| 8 | Palais des sports de Beaulieu | bâtiment | 2294, 321 | en ligne (v53) |
| 9 | Ancien palais de justice et place Aristide-Briand | bâtiment | 333, 1349 | bâtiment en ligne (v54) ; reste la place |
| 10 | Colonne Louis XVI et place Maréchal-Foch | place | 1369, 1478 | colonne déjà dessinée ; reste la place |
| 11 | Place Royale et sa fontaine | place | 704, 997 | fontaine dessinée ; reste à comparer la place à une photo |
| 12 | Place Graslin et sa fontaine | place | 372, 830 | à faire |
| 13 | Cours Cambronne | place | 313, 700 | à faire |
| 14 | Place du Commerce | place | 700, 838 | à faire |
| 15 | Place du Bouffay | place | 1082, 970 | à faire |
| 16 | Place Saint-Pierre et porte Saint-Pierre | place | 1257, 1337 | porte en ligne (v54) ; reste la place |
| 17 | Cours Saint-Pierre et Saint-André, statues | place | 1432, 1333 | statues dessinées (v63) ; reste les cours |
| 18 | Place Mellinet et ses huit hôtels | place | -688, 691 | à faire |
| 19 | Place Viarme | place | 420, 1693 | à faire |
| 20 | Place de Bretagne | place | 670, 1305 | à faire |
| 21 | Place du Pilori et place du Change | place | 1101, 1123 | à faire |
| 22 | Cours des 50-Otages et son monument | place | 1021, 1614 | monument dessiné ; reste le cours |
| 23 | Île Feydeau : Temple du Goût et hôtels d'armateurs | place | 798, 741 | à faire |
| 24 | Trentemoult, place des Filets | place | -1374, -1178 | à faire |
| 25 | Jardin des plantes : bassins, kiosque, statues | jardin | 1892, 1475 | à faire |
| 26 | Île de Versailles : jardin japonais, Maison de l'Erdre | jardin | 1066, 2214 | Maison de l'Erdre en ligne (v65) ; reste le jardin |
| 27 | Jardin extraordinaire | jardin | -1045, -477 | à faire |
| 28 | Parc de Procé | jardin | -992, 2142 | à faire |
| 29 | Parc des Oblates | jardin | -1443, -540 | à faire |
| 30 | Square Maurice-Schwob | jardin | -1085, -435 | à faire |
| 31 | Jardin des douves du château | jardin | 1392, 1107 | à faire |
| 32 | Square Élisa-Mercœur et miroir d'eau | jardin | 1346, 956 | miroir d'eau déjà dessiné ; reste le square |
| 33 | Square Jean-Baptiste-Daviais | jardin | 720, 676 | à faire |
| 34 | La Psalette et son jardin | jardin | 1361, 1295 | bâtiment en ligne (v62) ; reste le jardin |
| 35 | Jardins du musée Dobrée, jardin Say | jardin | 65, 811 | à faire |
| 36 | Parc des Chantiers, jardins de l'Estuaire | jardin | 10, -266 | à faire |
| 37 | Square du Maquis-de-Saffré, statue de la Délivrance | jardin | 1229, 1770 | statue de la Délivrance dessinée (v63) ; reste le square |
| 38 | Musée Jules-Verne et belvédère Sainte-Anne | bâtiment | -825, -383 | en ligne (v58) |
| 39 | Planétarium | bâtiment | -834, -315 | à faire : essai écarté le 23 décembre 2026, le relevé de la coupole ne donne pas un volume propre |
| 40 | Église Sainte-Anne | bâtiment | -998, -223 | en ligne (v58) |
| 41 | CAP 44 | bâtiment | -974, -563 | en ligne (v58) |
| 42 | Hôtel de Région | bâtiment | 3176, 468 | en ligne (v59) |
| 43 | Chapelle de l'Oratoire | bâtiment | 1477, 1431 | en ligne (v59) |
| 44 | Chapelle de l'Immaculée-Conception | bâtiment | 1620, 1316 | en ligne (v59) |
| 45 | Immeuble CGA | bâtiment | 252, 948 | en ligne (v59) |
| 46 | Halle 6 | bâtiment | 400, 34 | en ligne (v60) |
| 47 | Trempo et la Fabrique | bâtiment | 283, -113 | en ligne (v60) |
| 48 | Conservatoire | bâtiment | 2604, 108 | en ligne (v59) |
| 49 | Église Saint-Jacques de Pirmil | bâtiment | 2102, -1126 | en ligne (v59) |
| 50 | Grue noire de Chantenay | bâtiment | -1644, -957 | en ligne (v61) : portique, cabine et flèche, d'après le LiDAR (direction et portée du jour du vol) |
| 51 | Terrains de football de quartier (20) : buts, lignes | surface | partout | en ligne (v55) |
| 52 | Courts de tennis (21) : filets, grillages | surface | partout | en ligne (v55) ; seuls 4 morceaux de grillage sont vus au LiDAR (v66) |
| 53 | Terrains de basket et multisports (35) : paniers, pare-ballons | surface | partout | en ligne (v55) ; pare-ballons : voir le n° 160 |
| 54 | Stades de Procé et Pascal-Laporte : pistes, tribunes | surface | -1062, 1818 | pistes et terrains en ligne (v55) ; restent les tribunes |
| 55 | Plaine de jeux de Beaulieu : piste d'athlétisme, rugby | surface | 2595, 312 | en ligne (v55) |
| 56 | Skateparks Ricordeau et Vincent-Gâche, pump track | surface | 1046, 696 | dalles (v55) et 18 modules (v66) en ligne |
| 57 | Aires de jeux (130) : structures types | surface | partout | 89 jeux relevés au LiDAR en ligne (v56) ; rien sous les arbres |
| 58 | Aire de jeux du château et Feydball | surface | 1260, 895 | à faire |
| 59 | Ping-Pong Park et terrains de boules (33) | surface | 540, 230 | en ligne (v55) |
| 60 | Pataugeoires et bassins des parcs | surface | 1809, 1591 | 4 pataugeoires (v55) et 53 bassins des parcs (v61) en ligne |
| 61 | Pontons de la Loire : Belem, Navibus, gare maritime | surface | -98, 306 | passerelles d'OpenStreetMap ajoutées (v56) |
| 62 | Port Saint-Félix et ses pontons | surface | 1887, 847 | pontons A, B et C en ligne (v56) |
| 63 | Quais et pontons de l'Erdre | surface | 1221, 2414 | pontons d'OpenStreetMap en ligne (v56) |
| 64 | Port et cale de Trentemoult | surface | -1033, -1056 | pontons en ligne (v56) ; la cale est dans le relief |
| 65 | Cales de mise à l'eau (16) | surface | partout | déjà dans le relief du LiDAR ; rien à ajouter sans relevé |
| 66 | Piles de l'ancien pont transbordeur | surface | 83, 385 | à faire |
| 67 | Pointe ouest de l'île | surface | -626, -614 | à faire |
| 68 | Belvédères de l'Hermitage et de Lusançay | surface | -1096, -454 | à faire |
| 69 | Stations de tramway (68 quais) : abris, bancs | surface | partout | quais et abris déjà dessinés par le mobilier (modèles types) |
| 70 | Gare routière et pôle Foch-Cathédrale | surface | 2173, 1131 | à faire |
| 71 | Parvis nord et sud de la gare | surface | 1941, 1229 | à faire |
| 72 | Place de la Petite-Hollande et son marché | surface | 549, 594 | à faire |
| 73 | Cours du Champ-de-Mars | surface | 1711, 891 | à faire |
| 74 | Jardin des Fonderies | surface | 1664, -80 | à faire |
| 75 | Parkings de surface (59) : marquage | surface | partout | véhicules garés et places relevées par OpenStreetMap en ligne (v66) |
| 76 | Marchés de plein air (20) : étals | surface | partout | à faire |
| 77 | Parvis Neptune et cours Franklin-Roosevelt | surface | 1148, 859 | à faire |
| 78 | Cimetière Miséricorde | surface | 42, 1973 | tombes en volumes du LiDAR ; murs et haies d'enceinte en ligne (v57) |
| 79 | Cimetière de la Bouteillerie | surface | 2112, 1720 | tombes en volumes du LiDAR ; murs et haies d'enceinte en ligne (v57) |
| 80 | Cimetières Sainte-Anne | surface | -1258, -97 | tombes en volumes du LiDAR ; murs et haies d'enceinte en ligne (v57) |
| 81 | Cimetières Saint-Pierre et Saint-Paul de Rezé | surface | 110, -1673 | tombes en volumes du LiDAR ; murs et haies d'enceinte en ligne (v57) |
| 82 | Remparts : enceinte gallo-romaine, courtine Saint-Laurent, tour de l'Évêché | surface | 1355, 1416 | 180 m de remparts hors du château en ligne (v61) ; la tour de l'Évêché reste à modeler |
| 83 | Porte Sauvetout | surface | 747, 1207 | à faire |
| 84 | Statues des places et des cours (15) | surface | partout | douze dessinées une à une en ligne (v63), voir les n° 141 à 150 ; les autres gardent le volume type |
| 85 | Fontaines (37), dont les fontaines Wallace | surface | partout | à faire |
| 86 | Monuments aux morts de 1870 et de 1914-1918 | surface | 1265, 1693 | monument de 1870 dessiné (v61) ; celui de 1914-1918 n'est pas dans les données |
| 87 | Œuvres du Voyage à Nantes encore absentes | surface | partout | 153 œuvres déjà placées, 12 dessinées ; reste les œuvres en plusieurs morceaux |
| 88 | Cheminées d'usine (6), dont Béghin-Say | surface | 1071, -642 | rien à ajouter : les cheminées d'OpenStreetMap sont déjà modelées (Manufacture), prises dans un bâtiment ou hors des carrés livrés |
| 89 | Site gallo-romain Saint-Lupien et Chronographe | surface | 32, -1532 | Chronographe en ligne (v65) ; reste le site |
| 90 | Mobilier des quais : bittes, garde-corps, échelles | surface | partout | en partie : 95 objets relevés en ligne (v66) ; aucune bitte d'amarrage dans les relevés |
| 91 | Sucrerie Béghin-Say | bâtiment | 1000, -630 | en ligne (v84) : refaite sur le bon bâtiment |
| 92 | Orangerie du Jardin des plantes | bâtiment | 1843, 1643 | en ligne (v61) |
| 93 | Manoir de la Touche | bâtiment | 85, 745 | en ligne (v60) |
| 94 | Piscine et gymnase Léo-Lagrange | bâtiment | 554, 441 | en ligne (v60) |
| 95 | Piscine de la Petite-Amazonie | bâtiment | 2711, 1070 | en ligne (v60) |
| 96 | Temple protestant | bâtiment | 311, 1488 | en ligne (v60) |
| 97 | Église Sainte-Madeleine | bâtiment | 1311, -116 | en ligne (v60) |
| 98 | Château de la Persagotière | bâtiment | 2114, -1593 | en ligne (v61) |
| 99 | Gare de Rezé Pont-Rousseau | bâtiment | 1235, -1437 | en ligne (v60) |
| 100 | L'Auditorium de Rezé | bâtiment | 772, -2253 | en ligne (v60) |

### Chantiers d'ajouts menés en parallèle (23 décembre 2026)

Pour aller plus vite, les familles d'objets qui restent à dessiner sont réparties en chantiers indépendants, menés en même temps par plusieurs agents. Chaque chantier tient en trois fichiers à lui (`app/scripts/ajouts/<nom>.py`, `app/site/jumeau/couches/ajouts/<nom>.json`, `app/site/jumeau/ajouts/<nom>.js`) : mode d'emploi dans `app/scripts/ajouts/LISEZMOI.md`, chantier modèle `drapeaux`. Le branchement dans la page (`ajouts/liste.js`), l'essai dans le navigateur et la mise en ligne se font ensuite, par lots de dix travaux. En rendu économe, aucun chantier n'est chargé.

Seize chantiers sont branchés (724 000 triangles en tout). En rendu économe, seuls les grues de chantier et les cimetières sont chargés (liste `TOUJOURS` de `ajouts/liste.js`) ; en rendu normal, tous sauf les trois plus denses (`gens`, `parkings`, `rue`, liste `DETAILLE`), réservés au rendu détaillé. Chaque chantier a été construit par un agent puis contre-vérifié et corrigé par un second ; dans la page, les seize se chargent, leurs fiches s'affichent sans valeur vide, mais seuls quelques endroits ont été regardés.

Relevé de plus : `osm_ajouts.json` (OpenStreetMap, liste `AJOUTS` de `telechargement/mobilier.py`, téléchargé par paquets de douze étiquettes) : 28 428 éléments, 9,6 Mo, plus que les quelques Mo annoncés.

| Chantier | Ce qu'il ajoute | Données | État |
|---|---|---|---|
| `drapeaux` | 174 mâts de drapeau | OpenStreetMap, hauteur au LiDAR (65) ou supposée (109) | en ligne (v65) ; vu dans la page, fiche au clic vérifiée |
| `massifs` | 423 objets : massifs fleuris, 11 jardinières, jardins potagers et familiaux (772 planches imaginées), vergers (51 jeunes fruitiers imaginés), 1 vigne, arbustes (n° 172) | OpenStreetMap ; plantes, planches et la plupart des hauteurs supposées, dit en première phrase de la fiche | en ligne (v65), corrigé en v66 ; contre-vérifié et corrigé par un second agent ; vu dans la page au Jardin des plantes. Deux massifs en creux retirés faute de sol exploitable |
| `rue` | 4 101 objets en 31 genres : portails (en grille), armoires de rue, horodateurs, bornes et bouches d'incendie, panneaux d'information et d'affichage (sans lettrage), barrières, distributeurs, plans, horloges, toilettes, boîtes à livres… | OpenStreetMap ; formes types, sens supposé pour beaucoup | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page, objets non regardés un à un. En rendu détaillé seulement. Une vingtaine d'objets tombent sur la chaussée de la BD TOPO |
| `signaux` | 3 226 objets : 2 541 panneaux, dont 1 432 stops et 1 022 cédez-le-passage, 376 ralentisseurs, 285 poteaux électriques et de téléphone, 24 armoires et postes | OpenStreetMap, BD TOPO, LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page. La place des panneaux suit la chaussée de la BD TOPO : sur 16 comparés à la photo, la moitié tombent sur l'enrobé ; sens supposé pour 1 187. OpenStreetMap relève la règle, pas le mât : la fiche le dit. Portique retiré (aucune preuve) |
| `sport` | 90 objets : 47 mâts d'éclairage des terrains, 4 morceaux de grillage et pare-ballons, 18 modules de skatepark, 21 agrès (n° 159, 160) | LiDAR, OpenStreetMap | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page. Les skateparks sont en terrasses depuis la v68 : leur dalle ne flotte plus et les modules y sont posés ; 11 agrès entièrement supposés |
| `quais` et `balises` | 95 objets à quai (panneaux de navigation, bouées de sauvetage, cales, feux, porte levante de l'écluse Saint-Félix mesurée au LiDAR, canon) et 18 flottants (bouées de chenal, totems d'embarcadère) | OpenStreetMap (étiquettes seamark), LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page. Aucune bitte d'amarrage n'est relevée : rien d'inventé. Les faux bateaux de l'écluse (portique amont, bout de passerelle, buisson) sont retirés depuis la v68. 3 bouées du canal flottent au niveau de la Loire (carte des eaux à corriger) |
| `rail` | rails du tramway (51,5 km, v87), fil de contact, 806 poteaux du tramway et du chemin de fer, 82 signaux, 45 heurtoirs, 9 barrières de passage à niveau vues au LiDAR (n° 169, 170) | OpenStreetMap, LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; poteaux vus dans la page à Duchesse-Anne. Hauteur supposée pour 644 des 806 poteaux, fil à 6 m supposé. Depuis la v68, les trams animés et le tracé des lignes suivent les voies d'OpenStreetMap, comme les rails, et la BD TOPO au-delà de ce relevé. Environ 1,35 km de voies sur ou sous un pont n'ont pas de rails |
| `cimetieres` | 7 400 dalles de tombes vues sur la photo aérienne dans 18 cimetières, 29 croix, oratoires et statues | photo aérienne de l'IGN, OpenStreetMap, LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; vu dans la page à Miséricorde. Relevé très partiel (dalles claires et dégagées) ; il reste environ une dalle fausse sur huit ; Saint-Paul de Rezé retiré (photo trop floue). Affiché dans tous les rendus depuis la v67 |
| `gens` | 1 312 figurants imaginés, de 7 h à 22 h : sur les bancs, aux arrêts, aux terrasses, sur les terrains, aux aires de jeux, sur les marchés | places du mobilier et d'OpenStreetMap ; personnages imaginés, dits tels dans chaque fiche | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page, figurants non regardés un à un. En rendu détaillé seulement. Les marchés ont des figurants tous les jours |
| `parkings` | 3 613 objets : véhicules garés le jour du vol (voitures, fourgons, camions) et places tracées | LiDAR HD (points non classés), photo aérienne pour la teinte, OpenStreetMap | v66 ; contre-vérifié et corrigé par un second agent ; vu dans la page au parking Gloriette. Beaucoup de voitures réelles manquent (vues à moitié ou sous les arbres) ; teinte lue sur une photo d'un autre jour. En rendu détaillé seulement |
| `grues` | 23 grues de chantier : celles du jour du vol (n° 193), moins 13 de l'hôpital (v84) | LiDAR HD | v66 ; contre-vérifié et corrigé par un second agent ; vu dans la page sur le chantier du CHU. Teinte supposée ; elles ont pu être démontées depuis, la fiche le dit |
| `marquage` | 1 891 rubans : bandes et pistes cyclables, couloirs de bus (n° 181, 182) | OpenStreetMap pour le tracé, BD TOPO pour la largeur de chaussée | v66 ; contre-vérifié et corrigé par un second agent ; vu dans la page. La place en travers de la rue est supposée : sur 12 bandes comparées à la photo, 3 ou 4 sont à 2 m ou plus du vrai marquage |
| `velos` | 984 objets : arceaux, râteliers, abris et boxes à vélos | OpenStreetMap, LiDAR pour quelques abris | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page. Sens des rangées supposé pour 965 |
| `aires` | 109 jeux et sols des aires de jeux | OpenStreetMap, LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; fiches lues dans la page |
| `voirie` | 257 objets : entrées de parking, stations d'autopartage, capteurs | OpenStreetMap, LiDAR | v66 ; contre-vérifié et corrigé par un second agent ; fiche au clic vérifiée. 17 entrées de parking gardent un sens supposé |
| `ponts` | rien : garde-corps et candélabres sont déjà dans le modèle des ponts (n° 163 à 168) | LiDAR | abandonné après contrôle. Depuis la v68, 19 mâts de 8 ponts sont calés sur les têtes que voit le LiDAR (`TETES` dans `cartes/jumeau/blender_ponts.py`) ; les mâts sans tête visible gardent la place de l'inventaire, à quelques mètres près |
| `savoir` | dates, auteurs, matières, protections et liens de 19 lieux et de 56 œuvres, dans leur fiche | Wikidata (CC0), étiquettes d'OpenStreetMap | en ligne (v65), partiel : la recherche par nom refusée par Wikidata deux fois le 23 décembre (surcharge), puis le 30 (erreur 403, dès la première demande) ; 172 lieux et œuvres restent à chercher (`savoir.py --reprendre`) |
| bâtiments (chaîne Blender) | Maison de l'Erdre, manoir de la Hautière, Le Chronographe, La Maison des Isles, cinéma Saint-Paul, gymnases des Cités-Unies, Gaston-Serpette, du Coudray, du lycée de Rezé, du lycée Notre-Dame | LiDAR, BD TOPO, OpenStreetMap ; matières et fenêtres supposées | en ligne (v65) ; dix présents dans la page, deux regardés (cinéma Saint-Paul, Chronographe). Écartés : bibliothèque de Chantenay (relevé cassé), La Fabrique, Hangar 24 et Cercle de l'Aviron (déjà bien rendus), tribunes Pascal-Laporte, Visitation, observatoire de la Marine (emprises douteuses) |

### Les 100 travaux suivants (101 à 200)

Liste demandée le 23 décembre 2026 au soir, à faire après la première. Dix lots de dix : un lot n'est commité et mis en ligne qu'une fois ses dix travaux terminés et vérifiés dans la page. Les places viennent d'OpenStreetMap (ODbL). Un travail infaisable (carré non livré, emprise introuvable, lieu déjà modelé) est remplacé par le suivant de la réserve, et sa ligne le dit. Sans photo de rue déjà relue, une façade est supposée, et la fiche le dit.

| N° | Travail | Lot | Genre | Place (x, y) | État |
|---|---|---|---|---|---|
| 101 | Église Saint-Clair | Lot 11 | bâtiment | -1223, 882 | hors des carrés livrés à l'époque, dans un carré du niveau intermédiaire depuis ; remplacé par le gymnase Pré-Gauchet, en ligne (v64) |
| 102 | Église Saint-Marc de Malakoff | Lot 11 | bâtiment | 2992, 775 | en ligne (v62) |
| 103 | Église Saint-Augustin | Lot 11 | bâtiment | 1841, 3552 | hors des carrés livrés à l'époque, dans un carré du niveau intermédiaire depuis ; remplacé par le gymnase du Port-au-Blé, en ligne (v64) |
| 104 | Église Saint-Martin de Chantenay | Lot 11 | bâtiment | -2002, -571 | hors des carrés livrés à l'époque, dans un carré du niveau intermédiaire depuis ; remplacé par le gymnase Julien-Douillard, en ligne (v64) |
| 105 | Église Saint-Jean-l'Évangéliste | Lot 11 | bâtiment | 3146, -1684 | hors des carrés livrés à l'époque, dans un carré du niveau intermédiaire depuis ; remplacé par la piscine Victor-Jara, en ligne (v64) |
| 106 | Chapelle Notre-Dame-de-Bonsecours | Lot 11 | bâtiment | 1047, 808 | en ligne (v62) |
| 107 | Monastère Sainte-Claire | Lot 11 | bâtiment | 552, 2189 | en ligne (v62) |
| 108 | Ancienne chapelle du Martray | Lot 11 | bâtiment | 563, 1532 | en ligne (v62) |
| 109 | Église Saint-Michel | Lot 11 | bâtiment | -2109, 546 | hors des carrés livrés à l'époque, dans un carré du niveau intermédiaire depuis ; remplacé par la médiathèque Diderot de Rezé, en ligne (v64) |
| 110 | Église Saint-Louis-de-Montfort | Lot 11 | bâtiment | -1941, 3669 | à revoir : la place notée tombe hors des carrés détaillés ; intérieur à visiter (v89) |
| 111 | Hôtel de La Villestreux | Lot 12 | bâtiment | 791, 698 | écarté le 23 décembre 2026 : déjà bien rendu par les façades de l'île Feydeau, rien à remodeler sans photo relue |
| 112 | Maison Charron | Lot 12 | bâtiment | 771, 737 | à faire |
| 113 | Hôtel Grou | Lot 12 | bâtiment | 779, 720 | à faire |
| 114 | Hôtel Deurbroucq | Lot 12 | bâtiment | 726, 561 | à faire : l'emprise trouvée à cet endroit est un immeuble de 1930, le bon bâtiment reste à repérer |
| 115 | Hôtel d'Aux | Lot 12 | bâtiment | 1293, 1500 | à faire |
| 116 | Hôtel Ceineray | Lot 12 | bâtiment | 1396, 1531 | à faire |
| 117 | Hôtel Cottin de Melleville | Lot 12 | bâtiment | 1281, 1525 | à faire |
| 118 | Maison du Chapitre | Lot 12 | bâtiment | 1381, 1558 | à faire |
| 119 | Hôtel Saint-Aignan | Lot 12 | bâtiment | 1120, 1395 | à faire |
| 120 | Hôtel Scheult | Lot 12 | bâtiment | 389, 709 | à faire |
| 121 | Musée de l'Imprimerie | Lot 13 | bâtiment | 389, 587 | intérieur à visiter (v89) ; dehors à voir |
| 122 | Maison des Hommes et des techniques | Lot 13 | bâtiment | 62, 17 | intérieur à visiter (v89) ; dehors à voir |
| 123 | Manoir de la Hautière | Lot 13 | bâtiment | -1228, -218 | en ligne (v65) |
| 124 | Cinéma Katorza | Lot 13 | bâtiment | 362, 897 | en ligne (v62) |
| 125 | Centre chorégraphique national | Lot 13 | bâtiment | 444, 2252 | en ligne (v62) |
| 126 | Théâtre Beaulieu | Lot 13 | bâtiment | 2470, -312 | en ligne (v62) |
| 127 | Théâtre municipal de Rezé | Lot 13 | bâtiment | 1504, -2187 | en ligne (v64) |
| 128 | Maison de l'Erdre | Lot 13 | bâtiment | 1073, 2238 | en ligne (v65) |
| 129 | Ancien observatoire de la Marine | Lot 13 | bâtiment | 98, 670 | essai écarté (v65) : emprise douteuse |
| 130 | Ateliers de Bitche | Lot 13 | bâtiment | 1908, 588 | en ligne (v61) |
| 131 | Hôtel Vauloup | Lot 14 | bâtiment | -684, 748 | à faire |
| 132 | Hôtel Philippe | Lot 14 | bâtiment | -689, 638 | à faire |
| 133 | Hôtel Maës | Lot 14 | bâtiment | -722, 732 | à faire |
| 134 | Hôtel Blon-et-Amouroux | Lot 14 | bâtiment | -741, 692 | à faire |
| 135 | Hôtel Allard | Lot 14 | bâtiment | -634, 693 | à faire |
| 136 | Gare de Chantenay | Lot 14 | bâtiment | -2134, -794 | à faire |
| 137 | Bibliothèque de Chantenay | Lot 14 | bâtiment | -1725, 213 | essai écarté (v65) : relevé inexploitable |
| 138 | La Fabrique Bellevue-Chantenay | Lot 14 | bâtiment | -1703, -551 | à faire |
| 139 | Hôtel Durbé | Lot 14 | bâtiment | -161, 374 | à faire |
| 140 | Hôtel O'Riordan | Lot 14 | bâtiment | 72, 460 | à faire |
| 141 | Jeanne d'Arc à cheval | Lot 15 | objet | 1960, 2484 | dessinée (v63) : cheval, cavalière et étendard sur un haut socle |
| 142 | Jacques Cassard | Lot 15 | objet | -741, -297 | dessiné (v63) : c'est une stèle à médaillon, pas une statue |
| 143 | Aristide Briand | Lot 15 | objet | 405, 1282 | dessinée (v63) : de plain-pied |
| 144 | Anne de Bretagne | Lot 15 | objet | 1492, 1243 | dessinées (v63) : celle du cours Saint-Pierre sur son socle, et celle de 2002 devant le château |
| 145 | Arthur III | Lot 15 | objet | 1476, 1236 | dessinée (v63) |
| 146 | Olivier de Clisson | Lot 15 | objet | 1289, 1685 | dessinée (v63), avec Du Guesclin qui lui fait face |
| 147 | La Délivrance | Lot 15 | objet | 1203, 1822 | dessinée (v63) : l'épée levée, sur un haut socle rond |
| 148 | Général de Gaulle | Lot 15 | objet | 977, 1582 | dessinée (v63) |
| 149 | Jules Verne enfant et le capitaine Nemo | Lot 15 | objet | -756, -316 | dessinés (v63) : l'enfant sur son banc, le capitaine debout |
| 150 | Henri le Navigateur | Lot 15 | objet | 685, 813 | dessinée (v63) |
| 151 | Gymnase Gaston-Turpin | Lot 16 | bâtiment | 2058, 1904 | en ligne (v62) |
| 152 | Halle de tennis de l'île | Lot 16 | bâtiment | 1847, -235 | en ligne (v64) |
| 153 | Gymnase Jean-Yves-Leroy | Lot 16 | bâtiment | 1953, -1250 | en ligne (v64) |
| 154 | Complexe sportif de Malakoff | Lot 16 | bâtiment | 2949, 858 | en ligne (v64) |
| 155 | Gymnase Sully | Lot 16 | bâtiment | 1397, 1882 | en ligne (v62) |
| 156 | Salle Christiane-Moreau | Lot 16 | bâtiment | -941, 1008 | à faire |
| 157 | Gymnase La Similienne | Lot 16 | bâtiment | 413, 2029 | en ligne (v64) |
| 158 | Tribunes du stade Pascal-Laporte | Lot 16 | bâtiment | -987, 2737 | essai écarté (v65) : emprise douteuse |
| 159 | Mâts d'éclairage des stades (LiDAR) | Lot 16 | objet | partout | 47 mâts en ligne (v66) |
| 160 | Grillages des courts de tennis et pare-ballons | Lot 16 | objet | partout | en partie : 4 morceaux vus au LiDAR en ligne (v66) |
| 161 | Gare Nord | Lot 17 | ouvrage | 1941, 1229 | à faire |
| 162 | Gare Sud | Lot 17 | ouvrage | 1924, 1090 | à faire |
| 163 | Pont Anne-de-Bretagne : garde-corps et candélabres | Lot 17 | ouvrage | 73, 288 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 164 | Pont Haudaudine | Lot 17 | ouvrage | 882, 262 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 165 | Pont Aristide-Briand | Lot 17 | ouvrage | 1892, 403 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 166 | Pont Willy-Brandt | Lot 17 | ouvrage | 2370, 549 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 167 | Pont de Pirmil | Lot 17 | ouvrage | 1243, -881 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 168 | Passerelle Victor-Schoelcher | Lot 17 | ouvrage | 417, 377 | garde-corps et candélabres déjà dans le modèle du pont (vérifié en v66) |
| 169 | Rails du tramway en relief et plate-forme engazonnée | Lot 17 | ouvrage | partout | en ligne (v66, étendu en v87) |
| 170 | Mâts et fils des caténaires du tramway | Lot 17 | ouvrage | partout | en ligne (v66) |
| 171 | Allées des parcs en stabilisé | Lot 18 | surface | partout | fait avec le sol redessiné (v71 à v87) |
| 172 | Massifs, pelouses nettes et potagers | Lot 18 | surface | partout | en ligne (v65) |
| 173 | Bassins et mares des parcs, avec leur margelle | Lot 18 | surface | partout | 53 bassins en ligne (v61), 6 400 m² ; niveau de l'eau non mesuré |
| 174 | Escaliers dessinés marche par marche | Lot 18 | surface | partout | 555 escaliers en ligne (v61), 6 767 marches |
| 175 | Parc des Capucins | Lot 18 | surface | 453, 2114 | à faire |
| 176 | Square de la Bourse | Lot 18 | surface | 636, 733 | à faire |
| 177 | Square Amiral-Halgan | Lot 18 | surface | 1005, 1270 | à faire |
| 178 | Parc de la Balinière | Lot 18 | surface | 916, -2550 | à faire |
| 179 | Parc Paul-Allain | Lot 18 | surface | 229, -2472 | à faire |
| 180 | Parc du Grand Blottereau | Lot 18 | surface | 4559, 2192 | à faire |
| 181 | Pistes cyclables peintes | Lot 19 | surface | partout | en ligne (v66) |
| 182 | Couloirs de bus | Lot 19 | surface | partout | en ligne (v66) |
| 183 | Marquage des places de stationnement | Lot 19 | surface | partout | places relevées par OpenStreetMap en ligne (v66) |
| 184 | Place Sainte-Croix | Lot 19 | surface | 1001, 1037 | à faire |
| 185 | Place Félix-Fournier | Lot 19 | surface | 748, 1009 | à faire |
| 186 | Cours Désiré-Colombe et Mauduit | Lot 19 | surface | -96, 740 | à faire |
| 187 | Place Aimé-Delrue | Lot 19 | surface | 1302, 287 | à faire |
| 188 | Place de Jacksonville | Lot 19 | surface | -457, 181 | à faire |
| 189 | Place du 8-Mai-1945 à Rezé | Lot 19 | surface | 1047, -1820 | à faire |
| 190 | Place Saint-Félix | Lot 19 | surface | 985, 2785 | à faire |
| 191 | Châteaux d'eau et réservoirs | Lot 20 | divers | partout | 1 château d'eau en ligne (v61) ; l'autre est hors des carrés livrés |
| 192 | Pylônes et antennes (LiDAR) | Lot 20 | divers | partout | 13 mâts en ligne (v61) ; ceux des toits ne sont pas dessinés |
| 193 | Grues de chantier présentes le jour du vol (LiDAR) | Lot 20 | divers | partout | 23 grues en ligne (v66, corrigé en v84) |
| 194 | Verrières et lanterneaux des grands toits | Lot 20 | divers | partout | à faire |
| 195 | Ancien couvent de la Visitation | Lot 20 | divers | 1532, 1559 | essai écarté (v65) : emprise douteuse |
| 196 | Hôtel Urvoy de Saint-Bedan | Lot 20 | divers | 1233, 1649 | à faire |
| 197 | Hôtel Mellient | Lot 20 | divers | 1221, 1667 | à faire |
| 198 | Hôtel Leglas-Maurice | Lot 20 | divers | 557, 2522 | à faire |
| 199 | Folie de la Gibraye | Lot 20 | divers | 3811, -20 | à faire |
| 200 | Château du Grand Blottereau | Lot 20 | divers | 4363, 2059 | à faire |

Les lots : 11, églises et chapelles ; 12, hôtels particuliers du centre et de l'île Feydeau ; 13, culture et savoir ; 14, place Mellinet et Chantenay ; 15, statues et monuments, dessinés un à un (précise le n° 84) ; 16, sport et équipements ; 17, gares, ponts et tramway ; 18, parcs et jardins ; 19, sols de la ville ; 20, toits, silhouettes et dernières demeures.

**Réserve :** hôtel Garreau, maison Trochon, hôtel Cazenove de Pradines, hôtel de la Pilorgerie, ancienne salle de Bel-Air, La Maison des Isles, médiathèque Diderot de Rezé, cinéma Saint-Paul, piscine de la Durantière, pont de la Motte-Rouge.

**Déjà modelés, donc absents :** Notre-Dame de Bon-Port, Saint-Donatien, Saint-Clément, Saint-Similien, Saint-Félix, Saint-Pasquier, Toutes-Aides, Toutes-Joies, mosquée Assalam, palais Dobrée, château, ponts (leurs volumes).
