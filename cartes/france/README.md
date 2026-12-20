# Cartes de toute la France : « 1001 cours d'eau », la carte muette, le jeu des confluences

*Dossier `cartes/france/`. Les commandes se lancent depuis la racine du dépôt, `python` étant celui de l'environnement du dépôt (`.venv/bin/python`, voir le [README du dépôt](../../README.md#refaire-les-calculs)) ; les données vont dans `data/france/`, les rendus dans `out/france/`. Retour : [cartes/](../README.md).*

Carte éducative : le chemin de l'eau de pluie sur tout le relief de la France, calculé au pas de 100 m, avec le nom des
cours d'eau écrit dans leur tracé, sur un fond d'occupation du sol et de relief ombré.

| Étape | Commande | Durée (Mac M4, 16 Go) |
|---|---|---|
| Relief IGN (WMS-R, 9 dalles) | `RES=100 python telechargement/relief.py` | ≈ 4 min |
| Écoulements de la France seule (pour les statistiques de la légende) | `RES=100 python cartes/france/ecoulements.py` | ≈ 1 min, 3 Go |
| Noms et fragments de tracé (BD TOPO : importance 1 à 4, et ruisseaux nommés de plus de 10 km) | `python telechargement/cours_ign.py` | ≈ 20 min, 450 Mo |
| Noms accrochés au réseau de la France seule | `RES=100 python cartes/france/noms.py` | ≈ 75 s |
| Occupation du sol du cadre (ESA WorldCover 2021, lue à distance) | `python telechargement/occupation.py` | ≈ 7 min |
| Relief des pays voisins (Copernicus GLO-90, lu à distance) | `python telechargement/relief_voisins.py` | ≈ 90 s |
| Fonds marins (EMODnet Bathymetry, service WCS) | `python telechargement/fonds_marins.py` | ≈ 70 s |
| Écoulements sur tout le cadre, frontières comprises | `RES=100 CADRE=1 python cartes/france/ecoulements.py` | ≈ 1 min 30, 5 Go |
| Noms sur tout le cadre, rivières des voisins comprises | `RES=100 CADRE=1 python cartes/france/noms.py` | ≈ 1 min 40 |
| **Carte aux formats A3, A2, A1** | `FORMAT=A3 python cartes/france/carte.py` | ≈ 1 min 30 à 2 min 15, 8 Go |
| **Cartes muettes à imprimer** (jeu, trois niveaux) | `NIVEAU=1 python cartes/france/muette.py` | ≈ 5 à 10 s, 2 Go |
| **Cahier de cartes muettes** (13 planches A4 zoomées, 212 cours d'eau) | `ZONES=toutes python cartes/france/muette.py` | ≈ 1 min, 2 Go |
| **Jeu de cartes des confluences** (216 cartes recto verso, en A4) | `python cartes/france/cartes.py` | ≈ 30 s, 2 Go |
| Jeu de cartes des confluences pour un imprimeur (une image par face, fond perdu) | `EXPORT=1 python cartes/france/cartes.py` | ≈ 1 min, 2 Go |
| Affiche carrée de 100 cm (première version, sans occupation du sol) | `RES=100 SEUIL=1 LARG=100 DPI=300 python cartes/france/affiche.py` | ≈ 2 min 20, 6,3 Go |

Les données téléchargées et calculées (`data/france/`, environ 1,9 Go) ne sont pas versionnées, pas plus que les cartes produites
(`out/france/`). Le nom français des lacs (`data/france/lacs_noms.json`) est relevé par `affiche.py` : la lancer une fois avant `carte.py`.

À placer soi-même avant `ecoulements.py` (aucun script ne les télécharge, voir [telechargement/](../../telechargement/README.md#la-france-entière)) :
les contours de Natural Earth (`data/france/ne_land/`, `data/france/ne_lacs/`) et `data/france/regions.json` (les régions de la BD TOPO,
en Lambert-93), ainsi que les polices `data/france/polices/avenir_*.ttf` (voir [cartes/](../README.md#bon-à-savoir)). `shp.py` est le
petit module qui lit les shapefiles de Natural Earth ; il ne se lance pas seul.

## Le cadre de la carte

La grille de la France (relief de l'IGN) va de 96 000 à 1 248 000 m en x et de 6 036 000 à 7 128 000 m en y (Lambert-93).
Le cadre de la carte la prolonge de 30 km au nord et de 75 km au sud. Sur tout ce cadre, le relief, l'occupation du sol et
l'eau sont calculés de la même façon des deux côtés des frontières : l'IGN en France, Copernicus ailleurs, raccordés en biseau
sur 400 m. L'eau coule ainsi des Alpes suisses au Rhône, du versant espagnol des Pyrénées à l'Èbre, sans rupture à la frontière,
qui n'est plus qu'un trait. Les surfaces calculées collent aux valeurs officielles : le Rhin à Bâle à +1 %, le Rhône à Chancy
à +1 %, la Loire et le Rhône à la mer à moins de 1 %, l'Èbre à −2 %. Les grandes rivières des voisins, que la BD TOPO ne connaît
pas, sont nommées en français dans `noms.py` (le Pô, l'Èbre, l'Aar, le Tessin, la Doire Baltée…). Les statistiques de la
légende (grands bassins, « vers quelle mer ») restent celles de l'eau de la France seule.

## La carte aux formats A (`carte.py`)

Même mise en page en portrait pour les trois formats : le titre, la carte, puis une légende serrée en cinq colonnes (un
texte, « De la goutte à la mer », l'épaisseur du trait et les noms, l'occupation du sol, les grands bassins, un carton « vers
quelle mer »). L'affiche ne porte que ce qui sert à la regarder : pas de méthode de calcul ni de consigne d'impression, que l'on
trouve ici. Sous le titre, à gauche, le nombre de cours d'eau nommés et celui des ruisseaux de France (leurs sources, au seuil
`SEUIL`). Les lettres gardent à peu près la même
taille sur le papier quel que soit le format. Ce qui change, c'est le contenu : plus la feuille est grande, plus le réseau
est fin et plus il y a de noms. L'échelle s'écrit sous le titre, à droite : l'échelle numérique, arrondie au millier, et une
barre de 200 km à sa longueur exacte sur la page. Le premier tronçon de 50 km de la barre est coupé en cinq. Elle n'est juste
que si l'affiche est imprimée à 100 %, sans « ajuster à la page ».

| Format | Échelle | Résolution | Un trait dès | Cours d'eau nommés | Villes | Plus petit nom |
|---|---|---|---|---|---|---|
| A3 | 1 : 4 160 000 | 600 ppp | 12 km² | ≈ 240 * | 43 | 4,6 pt |
| A2 | 1 : 2 920 000 | 450 ppp | 6 km² | ≈ 390 * | 112 | 5,0 pt |
| A1 | 1 : 2 056 000 | 400 ppp | 3 km² | 880 | 152 | 5,5 pt |

\* comptés avant le passage des petits noms en lettres étroites : il y en a maintenant davantage.

Sorties dans `out/france/` : `france_<FORMAT>.png` et `.pdf` (page exacte, à donner à l'imprimeur), un aperçu, des détails à
taille réelle, et `essai_A4_<FORMAT>.pdf`. Cette feuille d'essai tient sur une page A4 : elle montre un extrait de la carte
à sa taille réelle. On l'imprime à 100 % (le trait de contrôle doit mesurer 10 cm) pour juger de la lisibilité avant de
choisir le format du tirage.

Variables : `DPI`, `SEUIL` (km² à partir desquels un trait commence), `RUBAN_MIN` (km² à partir desquels le nom s'écrit en
blanc dans un ruban), `INCLINE` (0 par défaut : vue verticale ; 35 : la France est basculée de 35° et vue depuis le sud, le
relief se dresse et cache ce qui coule derrière lui), `EXAG` (relief grossi dans la vue inclinée, 7 par défaut), `FUITE`
(rétrécissement du bord nord par la perspective, 0,12 par défaut), `PLAN` (vue droite : les sommets sont redressés vers le nord
de `PLAN` fois leur altitude, comme vus de biais ; 2 par défaut, 0 pour une vue strictement verticale), `CIEL` (force de la
lumière du ciel, qui assombrit le fond des vallées ; 0,38 par défaut), `SUFFIXE` (ajouté au nom des fichiers), `SUIVI` (noms dont
on veut connaître les refus de placement, séparés par des virgules), `FILET` (épaisseur ajoutée à tous les traits, qui
compte pour les capillaires et presque pas pour les fleuves ; 0,12 point par défaut), `NOMS_MAX` (1001 noms au plus, comme le
titre), `MARGE_NOM` (le tracé doit dépasser le nom de 4 %), `LETTRES` (taille de tous les noms de cours d'eau, 0,94 par
défaut : 6 % plus petits que les tailles de référence). La vue inclinée est un essai : sa légende passe en trois
colonnes avec un grand carton « vers quelle mer ».

## Ce que montre la carte
- **Les traits** : chaque cellule de 100 m qui draine plus de `SEUIL` km² est reliée à sa voisine la plus basse. L'épaisseur
  suit une puissance du bassin versant, du capillaire de 0,4 point au fleuve de 3 à 5 points. Les capillaires sont d'un
  bleu soutenu : à 50 cm de l'affiche, on voit tout le chevelu, sous les rivières nommées.
- **Les noms** : la couche « cours d'eau » de la BD TOPO ne garde que des fragments de tracé (98 km sur les 1 000 de la Loire).
  On s'en sert comme de jalons : on part du plus éloigné de l'embouchure et on suit l'eau calculée jusqu'au plus aval, puis on
  prolonge jusqu'à la mer tant que l'eau n'a pas d'autre nom (estuaires). Le nom s'écrit lettre à lettre le long de ce tracé.
  Au-dessus de `RUBAN_MIN`, le lit s'élargit en ruban bleu et le nom s'y inscrit en blanc. En dessous, il est écrit en bleu
  foncé à la place du trait. La taille suit le bassin versant, avec des seuils à 20 000, 5 000 et 1 000 km². Sous 1 000 km²,
  le nom s'écrit en Avenir Next Condensed (tirée de la police du système au premier lancement) : à taille égale, ses lettres
  ont presque la hauteur de l'Avenir, et le nom est 21 % plus court, ce qui en place bien plus. L'« importance »
  de la BD TOPO n'est pas utilisée, car elle est trop inégale. Les canaux et les bras secondaires sont écartés. La Têt et le
  haut Doubs, que la BD TOPO ne permet pas d'accrocher, sont ajoutés à la main dans `noms.py`.
- **Le fond** : la part de chaque milieu dans chaque cellule (forêts, landes, prairies, cultures, bâti, roches, neiges, eau,
  marais) donne la teinte. Les forêts, les landes et les marais portent en plus une texture, et le bâti est le plus sombre :
  la carte se lit par la valeur et la texture autant que par la couleur. Le relief ombré multiplie ces teintes. Les pays
  voisins sont peints de la même façon ; seule la frontière de la France est tracée, en tirets et points. Là où la côte de
  Natural Earth et celle des régions ne coïncident pas (île de Ré, baies), les liserés sont écartés : seules les terres
  étrangères de plus de 20 km², grandes ou à plus de 5 km de la France (Jersey, Guernesey, Wight), reçoivent ce trait.
- **Le sens de l'écoulement** : il se lit dans le trait, qui s'épaissit vers l'aval, sans flèches qui encombreraient le dessin ;
  un pointillé suit les lignes de partage des eaux entre deux mers ; devant chaque embouchure, l'eau douce s'étale en panache
  clair, d'autant plus large que le fleuve est grand.
- **La mer** : le bleu fonce avec la profondeur (EMODnet), et les fonds sont ombrés comme la terre, grossis 2,5 fois.
- **La lumière** : un soleil de nord-ouest éclaire le relief (pentes au soleil un peu dorées, ombres un peu bleutées). La
  lumière du ciel est calculée sur huit directions : le fond des vallées et des gorges en reçoit moins.
- **Les ombres portées** : un soleil de nord-ouest, à 40° au-dessus de l'horizon, et un relief grossi 1,9 fois pour l'ombre :
  les montagnes portent leur ombre sur les vallées (`OMBRES`, 0,26 par défaut ; 0 pour les retirer).
- **Le carton « vers quelle mer »** : chaque cellule est rattachée à l'exutoire où son eau quitte le pays, et chaque exutoire
  à une mer d'après sa position sur le tour de la France.
- **Les lacs** : du bleu des cours d'eau, en aplat sans ombre ni relief, pour qu'une rivière ne soit pas coupée par son lac. Le
  contour vient de Natural Earth, posé par-dessus les traits pour un bord net ; un « lac » que l'occupation du sol voit surtout
  en marais (la Brière) n'est pas peint. L'eau vue par WorldCover (retenues, gravières, rivières larges) prend le même bleu ; à
  moins de 6 km de la mer (lagunes, salins, estuaires), elle garde le bleu clair de la mer. Un petit filet qui traverse un lac
  n'est pas tracé : c'est le lac qu'on voit. Le nom s'écrit en blanc quand il tient dans le lac.
- **Mer et lacs** : Natural Earth. Le nom des lacs vient de la BD TOPO.

## Limites connues
- Les statistiques de la légende viennent de l'eau de la France seule, calculée sur le relief de l'IGN, qui s'arrête aux
  frontières : l'eau venue de Suisse y est ajoutée d'après les surfaces de l'OFEV (Rhin à Bâle 35 900 km², Rhône à Chancy
  10 300 km²). Les surfaces du tableau des grands bassins sont à quelques pour cent des valeurs officielles.
- Copernicus est un modèle de surface (arbres et bâtiments compris) au pas de 90 m : hors de France, les petits cours d'eau
  des plaines (Pô, Belgique) sont moins sûrs qu'en France. Les rivières qui sortent du cadre (Rhin, Main, Danube, Pô) y sont coupées.
- Dans les grandes plaines et les marais (Landes, Marais poitevin, Marais breton), la descente D8 sur un relief presque plat
  trace des lignes parallèles un peu raides.
- Les longueurs mesurées sur la grille sont plus courtes que les vraies : la Loire fait 902 km sur la grille contre 1 006 km
  en réalité, car les petits méandres sont coupés.
- Un nom ne s'écrit que si le cours d'eau est assez long et assez droit pour lui à l'échelle de la carte : à l'A3, il faut
  environ 40 km. À l'A1, la limite est là : un ruisseau de 50 km² mesure 5 à 7 mm sur le papier, à peu près la longueur de son
  nom ; c'est la raison de presque tous les refus (6 000 sur 7 600). Assouplir la courbure et l'écart entre les noms n'en
  ajoute qu'une vingtaine. La taille des lettres décide du reste : 815 noms avec les plus petits à 5,8 points, 880 à 5,5 points
  (`LETTRES` 0,94, le choix retenu), 950 à 5,2 points (0,90). Pour atteindre 1001 noms, il faudrait descendre vers 5 points,
  trop petit pour être lu confortablement à 50 cm.

## La carte muette, un jeu à imprimer (`muette.py`)
La France sans le nom de ses cours d'eau : sur chacun de ceux du jeu, un ruban blanc où écrire le nom à la main. Le dessin est
épuré, pour s'imprimer partout et laisser la place à l'écriture : la France, ses voisins et la mer en trois aplats clairs, sans
relief ni occupation du sol ; les cours d'eau du jeu en bleu soutenu, de leur source à la mer, les autres en bleu pâle.

| Niveau | Cours d'eau | Format | Ruban | Un trait dès | Villes |
|---|---|---|---|---|---|
| 1 | 10 fleuves | A3 (ou A4) | 7 mm | 400 km² | 11 |
| 2 | 50 fleuves et rivières | A3 | 5 mm | 200 km² | 43 |
| 3 | 200 cours d'eau | A2 (ou A1, plus aéré) | 4 mm | 80 km² | 43 |

Sorties dans `out/france/` : `muette_N<niveau>_<FORMAT>.pdf` (à remplir), `…_corrige.pdf` (la même page, les noms écrits dans les
rubans) et un aperçu de chacun. Les PDF sont vectoriels, de 1 à 3 Mo. La hauteur des rubans est celle du papier : on imprime
à 100 %.

- **Les cours d'eau du jeu** : au niveau 1, dix fleuves choisis (`FLEUVES` : la Loire, la Seine, la Garonne, le Rhône, le Rhin, la
  Meuse, l'Adour, la Charente, la Vilaine, la Somme). Aux niveaux 2 et 3, on y ajoute les plus grands bassins versants, mesurés
  au bout du lit propre de chaque cours d'eau en France (pour qu'un ruisseau qui se jette dans l'Isère ne compte pas le bassin
  de l'Isère), parmi ceux qui coulent au moins 30 km en France. Un canal et six ruisseaux dont le tracé calculé emprunte le lit
  d'un autre sont écartés à la main (`HORS_JEU`), ainsi que la Conie (un grand bassin de Beauce presque sans eau) et la Chée (le
  calcul lui donne l'eau de l'Ornain). La liste est à relire avant de l'utiliser en classe : elle sort des données, avec leurs
  défauts.
- **Le ruban** : sa longueur suit celle du nom (0,42 hauteur de ruban par lettre, une lettre de marge à chaque bout) : c'est un
  indice. Il est couché dans le lit, le long du tracé lissé, si le cours d'eau est assez long (le ruban n'en cache pas plus de
  la moitié) et assez droit. Sinon il est posé à plat, à côté, et relié au lit par un trait terminé par un point : on essaie neuf
  points d'attache le long du lit et 98 places autour de chacun, et l'on garde celle qui cache le moins d'eau, reste près du
  lit et ne passe sous aucun autre ruban. En dernier recours, le ruban rétrécit (88 % dans le lit, 85 % puis 72 % à côté).
- **Le format** : au niveau 3, les 200 rubans tiennent en A1 (90 dans le lit) et en A2 (47 dans le lit) ; en A3, 171. Au niveau 2,
  50 sur 50 en A3 et 47 en A4. Le rendu dit combien de rubans sont posés, et lesquels manquent ; le titre compte ceux de la page.
- **Les indices** : les villes (celles de l'affiche, en France seulement), le nom des mers et des pays voisins, les autres cours
  d'eau en bleu pâle, et sous la carte la liste des noms à placer, par ordre alphabétique, avec une case à cocher (`AIDE=0`
  pour une carte sans liste).
- **Les traits** : les cellules tracées sont enchaînées en lignes d'une confluence à l'autre, lissées à la mesure de l'épaisseur
  du trait (les méandres plus étroits que le trait s'effacent) et allégées à un point sur trois.

### Le cahier : treize planches A4 zoomées (`ZONES=toutes`)
Pour jouer avec plus de 200 cours d'eau sans imprimer plus grand que l'A4 : les 212 cours d'eau du jeu de cartes (ci-dessous),
répartis en treize planches qui zooment chacune sur un bassin ou une région, avec des rubans de 5 mm. Sorties :
`out/france/muette_cahier_A4.pdf` (13 pages à remplir) et `muette_cahier_A4_corrige.pdf` (les 13 corrigés), et un aperçu par planche.

| Planche | Cours d'eau | Largeur de la vue |
|---|---|---|
| La Loire en amont de Tours | 21 | 363 km |
| La Loire en aval de Tours et la Vendée | 24 | 338 km |
| La Bretagne et la Normandie | 17 | 386 km |
| La Seine en amont de Paris | 20 | 300 km |
| La Seine en aval de Paris et le Nord | 21 | 420 km |
| La Meuse, la Moselle et le Rhin | 15 | 379 km |
| La Saône et le haut Rhône | 15 | 253 km |
| Le Rhône, l'Isère et la Durance | 19 | 298 km |
| La Provence et la Corse | 6 | 420 km |
| Le Languedoc et le Roussillon | 9 | 219 km |
| La Garonne | 22 | 389 km |
| La Dordogne et la Charente | 14 | 347 km |
| L'Adour et les Landes | 12 | 214 km |

- **La répartition** (`ZONES`) : chaque planche a ses racines (un fleuve, ou un affluent pour couper un grand bassin). Un cours
  d'eau va à la planche de sa racine la plus proche en aval, lui compris : la Gartempe suit la Creuse, puis la Vienne, racine de
  la Loire aval. La Loire, la Seine et le Rhône sont demandés sur leurs deux planches (215 rubans pour 212 cours d'eau).
- **Le cadrage** : la boîte des lits des cours d'eau de la planche (sans le tronc partagé), 6 % de marge, agrandie à la forme de
  la carte, plus haute que celle de la France entière puisqu'il y a moins de noms à loger dessous.
- **Sur la planche** : seuls les cours d'eau demandés sont en bleu foncé ; les autres, même grands, restent en bleu pâle. Un
  petit plan de situation en haut à droite, une échelle de 50 ou 100 km, les villes de l'affiche jusqu'au quatrième rang.
- Une planche seule : `ZONES=garonne`, ou plusieurs clés séparées par des virgules (les clés sont dans `ZONES`).

Variables : `ZONES`, `NIVEAU`, `FORMAT` (A4 à A1), `H_RUBAN` (hauteur du ruban, en mm), `SEUIL` (km² à partir desquels un cours
d'eau est tracé), `AIDE`, `SUFFIXE`.

## De la goutte à la mer, le jeu de cartes des confluences (`cartes.py`)
Un jeu de 216 cartes de 63 × 88 mm, au même dessin épuré que la carte muette : 4 mers et 212 cours d'eau. Au recto, la question :
le nom d'un cours d'eau et quatre indices (sa longueur, son bassin versant, son débit moyen en hiver et en été), sans rien qui
dise où il coule. Au verso, la réponse : où il se jette, son tracé et son chemin jusqu'à la mer. On annonce où le cours d'eau se
jette, on retourne la carte pour vérifier, et on la pose contre celle où il se jette : le Loir, la Sarthe, la Maine, la Loire,
l'océan Atlantique.

Sortie : `out/france/cartes_confluences_216.pdf`, 50 pages A4 (25 Mo) : la règle, le corrigé au dos (l'arbre des confluences, mer
par mer), puis 24 planches de neuf cartes, recto et verso (les colonnes du verso sont inversées, pour une impression recto verso
retournée sur le bord long). On imprime à 100 %, sur du papier épais. `N=50` donne un petit jeu de 54 cartes
(`cartes_confluences_54.pdf`, 4 Mo).

**Pour un imprimeur de cartes** (un vrai jeu, sur carton à jouer, coupé et arrondi) : `EXPORT=1 python cartes/france/cartes.py` (≈ 1 min)
écrit une image par face dans `out/france/cartes_confluences_216_imprimeur/` (`001_recto.png`, `001_verso.png`… : 432 PNG en RVB,
815 × 1110 px à 300 dpi, 69 Mo) et le même jeu en un PDF d'une page par face, recto puis verso, carte par carte
(`cartes_confluences_216_imprimeur.pdf`, 24 Mo). Chaque face fait le format de coupe plus 3 mm de fond perdu blanc tout autour
(69 × 94 mm), sans traits de coupe ; tout le texte est à plus de 3 mm de la coupe. Comme chaque carte a son propre dos, on choisit
chez l'imprimeur l'option « dos différents ». Trois aperçus de contrôle (`…_imprimeur_gabarit_*.png`) montrent la coupe en rouge
et la marge de sécurité en pointillé. Variables : `COUPE` (« 63x88 » par défaut ; « 63.5x88.9 » pour le format poker de la
plupart des imprimeurs, la carte centrée), `FP` (le fond perdu, 3 mm), `DPI` (300). La règle et le corrigé restent dans le PDF A4.

- **Les cours d'eau** : les dix fleuves de la carte muette, la Maine, puis les plus grands bassins en France. La Maine est
  ajoutée à la main (`AJOUTS`) : avec ses 11 km elle est trop courte pour le choix automatique, mais sans elle la Sarthe et la
  Mayenne se jetteraient dans la Loire. C'est la liste du cahier de cartes muettes.
- **Où il se jette** : on suit l'eau en aval du lit propre de chaque cours d'eau, jusqu'au premier autre cours d'eau du jeu ; s'il
  n'y en a pas, c'est un fleuve, et sa carte se pose contre sa mer. La mer vient du point où l'eau quitte le cadre : mer du Nord
  au bord nord du cadre ou au nord de Calais, Manche au nord de 48,45° N, Atlantique à l'ouest de 1° E, Méditerranée sinon.
  Le jeu compte 42 fleuves et 170 rivières ; la chaîne la plus longue a six cartes, mer comprise (l'Anglin, la Gartempe, la
  Creuse, la Vienne, la Loire, l'océan).
- **Les confluences corrigées à la main** (`CIBLE`) : les 212 ont été relues une à une. Cinq étaient fausses, en plaine ou en
  marais, où le relief ne décide pas : la Lys (dans l'Escaut), la Vendée (dans la Sèvre Niortaise), la Dive (dans le Thouet),
  l'Ornain (dans la Saulx), la Tille (dans la Saône). La relecture est faite de mémoire : à recouper avant de diffuser.
- **Le recto** : un bandeau gris, le nom, une petite France pâle, la même pour toutes les questions (le tracé du cours d'eau
  disait où il coule : un indice de trop), et quatre indices :
  - **la longueur**, celle du tracé calculé, de sa source à sa confluence, arrondie à 10 km (5 km sous 100 km) ; pour ceux qui
    quittent la France, la longueur en France. Elle colle aux longueurs officielles à quelques pour cent près (la Loire 1 050 km,
    la Seine 760, la Garonne 540) ;
  - **le bassin versant**, à trois chiffres significatifs (à la frontière pour ceux qui quittent la France) ;
  - **le débit moyen en hiver** (décembre à février) **et en été** (juin à août), de 1995 à 2024, à deux chiffres significatifs.
    Il vient des débits mensuels (QmM) de Hub'Eau (API hydrométrie d'eaufrance), à la station la plus en aval qui porte le nom
    du cours d'eau, à moins de 2,5 km de son tracé calculé, couvre au moins 40 % de son bassin et a au moins quatre ans de
    mesures pour chaque mois. Le débit est ramené au bassin entier au prorata des surfaces. 190 cours d'eau sur 212 en ont un ;
    pour les autres (stations trop en amont, ou sans débits mensuels comme en zone de marée), la carte dit « non mesuré ». Les
    réponses de Hub'Eau sont gardées dans `data/france/hydro/` : le premier lancement les télécharge (≈ 30 s), les suivants
    s'en passent.

  L'indice de la règle : un cours d'eau se jette toujours dans un cours d'eau au bassin versant plus grand que le sien (le
  script le vérifie et compte les exceptions : aucune).
- **Le verso** : un bandeau à la teinte de la mer (celles des versants de l'affiche), « fleuve » ou « rivière », le chemin jusqu'à
  la mer en bleu moyen, et où il se jette. Les bandeaux sont en retrait du bord, pour qu'un verso mal calé ne déborde pas.
- **Les cas à part** (`SORTE`, `NOTE`, `NOM`) : la Dordogne rejoint la Garonne dans l'estuaire de la Gironde ; sa carte dit
  « rivière » mais se pose contre l'océan. Une ligne en italique précise les embouchures hors de France ou particulières. Les
  gaves prennent l'article (« le gave de Pau »). Il y a des homonymes : deux Avre, deux Orne, deux Seille, deux Arc.
- **La règle** : mise en place, tour de jeu, un indice (comparer les bassins versants) et quatre variantes, sur la première page. Sans recto verso, on imprime
  les pages impaires à partir de la troisième et un arbitre vérifie sur le corrigé. La règle n'a pas été testée en partie réelle.

Variables : `N` (nombre de cours d'eau, 212 par défaut ; avec les 4 mers, un multiple de 9 remplit les planches), `SUFFIXE`,
`APERCUS` (les planches dont on garde un aperçu).

## Sources
Relief : IGN, RGE ALTI® ; Copernicus DEM GLO-90 pour les pays voisins. Fonds marins : EMODnet Bathymetry. Occupation du sol : ESA WorldCover 2021 (CC BY 4.0).
Noms : IGN, BD TOPO® ; pour les cartes de Nantes Métropole, de la Sèvre et de l'Erdre, complétés par OpenStreetMap
(© les contributeurs d'OpenStreetMap, ODbL). Mer et lacs : Natural Earth. Apports suisses : OFEV.
