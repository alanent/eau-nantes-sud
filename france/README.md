# 1001 cours d'eau en France

Carte éducative : le chemin de l'eau de pluie sur tout le relief de la France, calculé au pas de 100 m, avec le nom des
cours d'eau écrit dans leur tracé, sur un fond d'occupation du sol et de relief ombré.

| Étape | Commande | Durée (Mac M4, 16 Go) |
|---|---|---|
| Relief IGN (WMS-R, 9 dalles) | `RES=100 python france/relief.py` | ≈ 4 min |
| Écoulements de la France seule (pour les statistiques de la légende) | `RES=100 python france/ecoulements.py` | ≈ 1 min, 3 Go |
| Noms et fragments de tracé (BD TOPO : importance 1 à 4, et ruisseaux nommés de plus de 10 km) | `python france/cours_ign.py` | ≈ 20 min, 450 Mo |
| Noms accrochés au réseau de la France seule | `RES=100 python france/noms.py` | ≈ 75 s |
| Occupation du sol du cadre (ESA WorldCover 2021, lue à distance) | `python france/occupation.py` | ≈ 7 min |
| Relief des pays voisins (Copernicus GLO-90, lu à distance) | `python france/relief_voisins.py` | ≈ 90 s |
| Fonds marins (EMODnet Bathymetry, service WCS) | `python france/fonds_marins.py` | ≈ 70 s |
| Écoulements sur tout le cadre, frontières comprises | `RES=100 CADRE=1 python france/ecoulements.py` | ≈ 1 min 30, 5 Go |
| Noms sur tout le cadre, rivières des voisins comprises | `RES=100 CADRE=1 python france/noms.py` | ≈ 1 min 40 |
| **Carte aux formats A3, A2, A1** | `FORMAT=A3 python france/carte.py` | ≈ 1 min 30 à 2 min 15, 8 Go |
| **Cartes muettes à imprimer** (jeu, trois niveaux) | `NIVEAU=1 python france/muette.py` | ≈ 5 à 10 s, 2 Go |
| **Cahier de cartes muettes** (13 planches A4 zoomées, 212 cours d'eau) | `ZONES=toutes python france/muette.py` | ≈ 1 min, 2 Go |
| **Jeu de cartes des confluences** (216 cartes recto verso, en A4) | `python france/cartes.py` | ≈ 30 s, 2 Go |
| Jeu de cartes des confluences pour un imprimeur (une image par face, fond perdu) | `EXPORT=1 python france/cartes.py` | ≈ 1 min, 2 Go |
| Affiche carrée de 100 cm (première version, sans occupation du sol) | `RES=100 SEUIL=1 LARG=100 DPI=300 python france/affiche.py` | ≈ 2 min 20, 6,3 Go |

Les données téléchargées et calculées (`france/data/`, environ 1,9 Go) ne sont pas versionnées, pas plus que les cartes produites
(`france/out/`). Le nom français des lacs (`france/data/lacs_noms.json`) est relevé par `affiche.py` : la lancer une fois avant `carte.py`.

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

Sorties dans `france/out/` : `france_<FORMAT>.png` et `.pdf` (page exacte, à donner à l'imprimeur), un aperçu, des détails à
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

Sorties dans `france/out/` : `muette_N<niveau>_<FORMAT>.pdf` (à remplir), `…_corrige.pdf` (la même page, les noms écrits dans les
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
`france/out/muette_cahier_A4.pdf` (13 pages à remplir) et `muette_cahier_A4_corrige.pdf` (les 13 corrigés), et un aperçu par planche.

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

Sortie : `france/out/cartes_confluences_216.pdf`, 50 pages A4 (25 Mo) : la règle, le corrigé au dos (l'arbre des confluences, mer
par mer), puis 24 planches de neuf cartes, recto et verso (les colonnes du verso sont inversées, pour une impression recto verso
retournée sur le bord long). On imprime à 100 %, sur du papier épais. `N=50` donne un petit jeu de 54 cartes
(`cartes_confluences_54.pdf`, 4 Mo).

**Pour un imprimeur de cartes** (un vrai jeu, sur carton à jouer, coupé et arrondi) : `EXPORT=1 python france/cartes.py` (≈ 1 min)
écrit une image par face dans `france/out/cartes_confluences_216_imprimeur/` (`001_recto.png`, `001_verso.png`… : 432 PNG en RVB,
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
    réponses de Hub'Eau sont gardées dans `france/data/hydro/` : le premier lancement les télécharge (≈ 30 s), les suivants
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

## Nantes Métropole, la Sèvre et l'Erdre (`zone.py`)
Le même rendu, sur le modèle fin de Nantes Métropole (`data/nm`, voir le README principal) :

| Carte | Commande | Durée |
|---|---|---|
| Nantes Métropole, A3 paysage, 1 : 108 000 | `ZONE=nm python france/zone.py` | ≈ 3 min |
| La Sèvre nantaise, de la Haie-Fouassière à la Loire, A4 paysage, 1 : 69 000 | `ZONE=sevre python france/zone.py` | ≈ 1 min |
| L'Erdre, de Sucé à la Loire, A4 portrait, 1 : 72 000 | `ZONE=erdre python france/zone.py` | ≈ 1 min |

Avant le premier rendu : `python france/osm_cours_d_eau.py` (les cours d'eau nommés d'OpenStreetMap sur la métropole,
gardés dans `france/data/osm/`).

- **Le relief** : LiDAR HD de l'IGN à 2 m, moyenné à 4 m (métropole) ou gardé à 2 m (Sèvre, Erdre). Ombrage, ombres portées et
  lumière du ciel comme pour la France, réglés pour un relief de quelques dizaines de mètres (`EXAG`, 2 par défaut).
- **L'eau** : calculée sur ce relief à 4 m. Le réseau de la BD TOPO est gravé de 2 m pour que l'eau suive les buses et les
  fossés de la ville ; les bâtiments de la BD TOPO sont des obstacles de 4 m, que l'eau contourne (comme
  `BATI=1 scripts/nm_talwegs.py` ; leurs emprises sont gardées dans `france/data/bati_nm_4m.npz`). L'eau venue d'ailleurs
  est reprise du modèle de la France à 100 m : chaque cellule de 100 m qui se déverse dans le cadre apporte sa surface
  drainée ; il est posé sur le lit le plus bas parmi ceux qui traversent le cadre, puis ajouté tout le long de l'aval (la
  Loire entre avec 111 600 km², la Sèvre, la Maine, l'Erdre, l'Acheneau…).
- **La bordure du cadre** est un mur, sauf là où l'eau en sort à l'échelle de la France : sans cela, une rivière presque
  plate comme l'Erdre ressortait par le nord, par où elle arrive. Et une sortie qui viderait bien plus d'eau que le modèle
  de la France n'en fait sortir à cet endroit (plus de dix fois, et plus de 5 km²) est murée à son tour, puis l'eau est
  recalculée : dans le cadre de la Sèvre, la Loire, dont le LiDAR voit l'eau à hauteur des quais, remontait sinon vers un
  marais de Basse-Goulaine. Les tracés sont lissés sur
  quelques cellules pour effacer l'escalier de la grille. Le calcul est gardé dans `france/data/zone_<ZONE>.npz`
  (`REFAIRE=1` pour le refaire).
- **Deux sortes de traits** : les cours d'eau (le réseau de la BD TOPO, et tout ce qui coule en aval) s'épaississent avec
  leur bassin ; le ruissellement calculé ailleurs sur le relief reste un filet fin (0,24 point) d'un bleu plus clair.
- **Le fond** : l'occupation du sol CoSIA de l'IGN à 4 m (bâti, voirie, sol nu, eau, arbres, herbe, cultures), et les zones
  humides de `data/nm`. Les plans d'eau permanents de la BD TOPO sont posés du bleu des cours d'eau ; l'eau que CoSIA voit
  ailleurs (prés inondés, marais de Goulaine) reste d'un bleu clair.
- **Aucun nom oublié** : tous les cours d'eau nommés du cadre, ceux de la BD TOPO et ceux qu'OpenStreetMap est seul à
  nommer (de petits ruisseaux souvent temporaires, comme le Ruisseau du Jaunais ou la Jaunaie, l'Hocmard, le Petit Don ; les
  bras de la Loire à Nantes, Bras de la Madeleine et Bras de Pirmil ; le Canal Saint-Félix…). Un nom d'OSM est le même
  cours d'eau qu'un nom de la BD TOPO s'il s'écrit pareil aux articles près (« Ruisseau de l'Hocmard » = « l'Hocmard ») et
  passe à moins d'un kilomètre ; sinon il s'ajoute, et sa ligne est gravée et tracée comme celles de la BD TOPO. Seuls les
  tuyaux (conduites, aqueducs, galeries) sont laissés de côté. Le rendu dit combien de noms il a posés sur combien,
  lesquels il n'a pas pu poser, et ceux dont la ligne passe toute entière sous l'encart.
- **Les noms** : accrochés au tracé calculé comme pour la France ; le lit est cherché d'autant plus
  loin que le cours d'eau est large (jusqu'à 400 m pour la Loire), et un tracé va jusqu'au bout de la rivière à 2 % près
  de ce qu'elle gagne en chemin. Une grande rivière que la BD TOPO ne nomme qu'en aval (l'Erdre, décrite en surfaces), ou
  un ruisseau qu'elle fait naître un peu bas, reçoit son nom en remontant le bras principal. Un fossé du lit majeur qui
  porte le nom du fleuve n'est pas nommé, et un bras qui porte l'eau de la Loire (une boire) garde la taille d'un bras.
  Un nom ne s'écrit que là où le tracé calculé suit sa vraie ligne (à la largeur du lit près, plus 16 m) : un tracé qui
  s'en écarte ou file dans la Loire ne porte pas le nom d'un ruisseau.
- **Où s'écrit un nom** : en blanc dans l'eau quand le plan d'eau est assez large pour lui (la Loire, l'Erdre) ; sinon à
  côté du trait, au-dessus ou au-dessous, sans mordre sur l'eau ni sur une rivière plus grande ; sur le trait lui-même pour
  un petit ruisseau (moins de 1,2 point d'épaisseur), le trait s'interrompant sous le nom. L'eau passe d'abord : les noms des
  cours d'eau sont posés avant ceux des communes, le plus possible ; un nom trop long pour son tracé est réessayé plus petit
  (jusqu'à 5,8 points à l'A3), puis abrégé comme sur les cartes de l'IGN (« Rau » pour « Ruisseau »), et en dernier recours
  écrit à l'horizontale juste à côté du ruisseau. Un nom que le tracé calculé n'a pas porté est posé le long de sa ligne
  de la BD TOPO ou d'OSM, avec les mêmes règles : sur la partie à terre pour un ruisseau (pas dans la rivière où il finit),
  sur toute la ligne pour un bras, une boire, un canal, un étier, une douve ou une rivière d'au moins 10 km², seuls à
  pouvoir s'écrire en blanc dans l'eau ; sa taille est celle du ruisseau lui-même (le débit le plus courant le
  long de sa ligne, pas celui de la rivière qu'il rejoint). S'il ne tient toujours pas, il
  est cherché à l'horizontale tous les 1,5 mm le long du trait, à 5,8 puis 5 points (4,6 à l'A4), un peu plus loin du
  trait à 5 points ; à cette taille, le nom d'un bras, d'une rade, d'une percée, d'une douve, d'un charreau ou d'une rivière peut
  s'écrire sur son eau, détaché par son liseré, et celui d'un bras ou d'une douve croiser un canal du marais (« Anc. »
  pour « Ancien », comme à l'IGN). Un ruisseau dont seule l'embouchure, dans la Loire, entre dans le cadre
  n'y est pas nommé, ni un bout de ligne de moins de 100 m au bord du cadre. Les communes viennent ensuite, en petites
  capitales grises, sur leur mairie (`geo.api.gouv.fr`, gardé dans `france/data/geo_api/`).
- **L'encart** : posé sur la carte, dans le coin du bas où passe le moins d'eau (traits et plans d'eau, l'eau du bassin de
  la rivière comptant triple) ; titre, quelques lignes, la légende des sols (chaque couleur avec son nom, les arbres et
  les zones humides avec leur semis de points et de tirets, comme sur la carte), échelle graphique et numérique. Les
  sources sont sous la carte.
- **La Sèvre et l'Erdre** : le bassin de la rivière dans le cadre (tout ce qui s'écoule par sa confluence avec la Loire)
  garde ses couleurs ; le reste pâlit, et un pointillé suit la ligne de partage des eaux. Le modèle fin ne couvre que la
  métropole : la carte montre la Sèvre sur ses 20 derniers kilomètres, et l'Erdre de Sucé à la Loire.

### Un quartier en 3D : bâtiments et arbres (`vue3d_ville.py`)
La Sèvre à Vertou (4,2 × 3 km, `ZONE=vertou`), en maquette : le relief LiDAR à 4 m, la carte à plat posée dessus, les
bâtiments de la BD TOPO montés à leur hauteur depuis le point le plus bas du relief sous eux, et les arbres tirés du LiDAR
(surface moins relief, hors bâtiments et eau : un arbre par sommet local du houppier, une boule de 0,3 H au sommet sur un tronc).
Relief ×3, bâtiments et arbres ×2, houppiers élargis de 20 % : les bois, les haies et les ripisylves se lisent d'un coup d'œil.

| Étape | Commande | Durée |
|---|---|---|
| texture | `ZONE=vertou FOND=data/nm/vue3d/vertou_fond.png FOND_BATI="#e7e2d9" python france/zone.py` | ≈ 8 s |
| données | `ZONE=vertou python france/vue3d_ville.py` → `data/nm/vue3d/vertou.npz` | ≈ 2 s |
| scène | dans Blender : `VILLE = dict(zone="vertou", sol=3.0, haut=2.0, racine="<dépôt>"); exec(open("<dépôt>/france/vue3d_ville.py").read())` | ≈ 1 s |
| rendu | EEVEE, 3000 × 2000, 64 échantillons | ≈ 7 s |
| brut A1 | la même scène en 4967 × 3508 (3508 × 4967 à la française) → `france/out/super_resolution/<zone>_3d_A1_brut_<l>x<h>.png`, à agrandir ×2 | ≈ 19 s |
| habillage | `HABILLE=1 ZONE=vertou [BRUT=<l'image agrandie>] python france/vue3d_ville.py` → `france/out/<zone>_3d_A1.png`, `.pdf`, `_apercu.jpg` | ≈ 5 s |

L'habillage pose sur le rendu (le brut, ou l'image agrandie) un encart papier : le titre, un chapeau chiffré (le couvert des
arbres à moins de 100 m de l'eau et plus loin, calculé par `prepare`), le détail des exagérations, la légende et les sources ;
le nord, et les noms des communes (à leur mairie, sinon au cœur de leur part du cadre) et des cours d'eau de la BD TOPO, le
long de leur tracé là où il est assez droit, sur le lit en eau pour les rivières larges. Il reprend la caméra de la scène
(`data/nm/vue3d/<zone>_camera.json`, écrit par Blender) : la scène doit avoir été construite avec les mêmes réglages que le rendu.

Deux autres cadres, en hauteur (3 × 4,2 km, `px=(2000, 3000)`) : `erdre_nantes`, l'Erdre dans Nantes, des Facultés à la
Jonelière (16 239 bâtiments, 20 932 arbres), et `erdre_chapelle`, l'Erdre large entre La Chapelle-sur-Erdre et Carquefou
(3 720 bâtiments, 19 124 arbres). Ce dernier sort du LiDAR de la grande vue : son modèle de surface se télécharge à part,
`python scripts/download_mns.py erdre_chapelle` (2 tuiles, ≈ 18 Mo, 7 s).

Les cadres entiers des cartes à plat, `sevre` (19,2 × 13,4 km : de Nantes et Rezé à Monnières, 134 560 bâtiments, 324 005 arbres)
et `erdre` (13,6 × 19 km : de la Loire à la plaine de Mazerolles, 169 130 bâtiments, 367 394 arbres), sont vus de biais sans
perspective (caméra orthographique, `ortho`) : tout le cadre, à la même échelle partout, le papier autour. Leur relief est maillé
à 8 m, leur texture est la carte à plat à 900 ppp (`DPI=900`, 2 m par pixel), et arbres et bâtiments pâlissent hors du bassin
comme la carte (`FOND` écrit aussi `<fond>_bassin.png`). Leur LiDAR de surface : la grande vue, complétée par
`python scripts/download_mns.py sevre_est` (≈ 60 Mo, 36 s) et `erdre_nord` (≈ 150 Mo, 1 min). Préparation ≈ 20 s (4,5 Go de
mémoire), scène ≈ 7 s, brut A1 ≈ 25 s.

L'Erdre en A2, dans le style de l'A1 (la carte à plat pâle, sans hameaux ni rivières tracées par-dessus) : la texture sans
`SOL3D` (`ZONE=erdre DPI=900 FOND=data/nm/vue3d/erdre_fond.png FOND_BATI="#e7e2d9" FOND_COURS=0`, elle remplace celle de l'A3, du
même nom), le rendu en 4961 × 7016, puis `HAMEAUX=0 HABILLE=1 FEUILLE=A2 ZONE=erdre` → `france/out/erdre_3d_A2.png`, `.pdf`.

La Sèvre en A2, de même : la texture pâle (`ZONE=sevre DPI=900 FOND=data/nm/vue3d/sevre_fond.png FOND_BATI="#e7e2d9" FOND_COURS=0`,
≈ 1 min ; celle de l'A3 est gardée en `sevre_fond_A3.png`, `.json`), le rendu en 7016 × 4961
(`Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "sevre", "px": [7016, 4961], "sortie": "france/out/super_resolution/sevre_3d_A2_brut_7016x4961.png"}'`),
puis `COURS=0 HAMEAUX=0 HABILLE=1 FEUILLE=A2 ZONE=sevre` → `france/out/sevre_3d_A2.png`, `.pdf`. `COURS=0` : les rivières gardent leur
nom, mais leurs tracés calculés sur le relief ne sont plus dessinés par-dessus la vue (ils brouillaient l'image) ; l'eau visible est
celle de la texture. L'A3 de la Sèvre se fait désormais de la même façon (le rendu en 4961 × 3508, `FEUILLE=A3`).

Chaque cadre se construit dans sa propre scène Blender (« vertou 3D », « erdre_nantes 3D »…), sans toucher aux autres. `FOND_BATI` éclaircit le bâti de
CoSIA sur la texture (serres et hangars des maraîchers, cours) : les vrais bâtiments sont en volume. Réglages de `VILLE` :
`sol`, `haut`, `houppier` (élargissement), `plongee`, `distance`, `nord`, `focale`, `azimut` et `hauteur_soleil`, `px`.

**En A3, avec l'occupation du sol.** `SOL3D=1` peint la texture aux couleurs vives de l'occupation du sol (cultures hachurées,
prairies, landes, coupes, zones humides, vignes), sans les bois ni les arbres : ceux du LiDAR sont en volume par-dessus.
`FOND` écrit avec elle sa légende (`<fond>.json`), que l'habillage reprend, et les cours d'eau de la carte à plat
(`<fond>_cours.npz` : segments, épaisseurs, couleurs ; `FOND_COURS=0` pour ne pas les garder). À Nantes aussi, le registre
parcellaire (`ZONE=nm python france/donnees_lf.py rpg`, ≈ 9 Mo) sépare les prairies des cultures, que CoSIA confond ; ses
vignes (groupe 21), que CoSIA en 7 classes n'a pas, deviennent une classe à part. Puis le rendu, dans un Blender sans fenêtre
(`blender -b --factory-startup --python <script>` qui fixe `VILLE` puis lance le rendu de la scène), en 4961 × 3508
(3508 × 4961 à la française), et `HABILLE=1 FEUILLE=A3 ZONE=<zone>` : la mise en page de l'A1, ses textes grossis d'un quart.

| Cadre | Texture | Rendu |
|---|---|---|
| `erdre`, `sevre` | `ZONE=<zone> SOL3D=1 DPI=900 FOND=data/nm/vue3d/<zone>_fond.png FOND_BATI="#e7e2d9"` | relief ×3 |
| `quimper` (7,4 × 5,2 km : la ville et ses collines ; l'Odet et sa ria du bleu des rivières, comme sur la carte à plat) | `ZONE=quimper_ville SOL3D=1 DPI=300 FOND=data/quimper/vue3d/quimper_fond.png` | relief ×3 |
| `vernet` (10,6 × 7,5 km : le cadre de la carte A3) | `ZONE=vernet SOL3D=1 DPI=340 FOND=data/vernet_ville/vue3d/vernet_fond.png` | relief ×1,5 |

Leurs données : `ZONE=quimper_ville python france/donnees_lf.py lidar batiments` (LiDAR à 2 m et bâtiments, ≈ 100 Mo) ; au
Vernet, `ZONE=vernet_ville ... batiments` (2 930 bâtiments, 1,7 Mo), le relief du parc à 5 m interpolé à 2 m et le LiDAR de
surface des dalles de `vue3d_lieu.py` (`data/lf/dalles/surface_2m`), complétées de 5 dalles. Là où CoSIA voit des conifères,
les arbres sont des cônes.

Les cours d'eau sont tracés par l'habillage, par-dessus l'image comme les noms : sous les arbres, ils restent visibles. Ce sont
ceux de la carte à plat, de 0,75 à 2,4 pt sur la feuille, cachés derrière les crêtes (le relief seul, colonne par colonne). Un
trait n'est pas tracé là où l'eau se voit déjà (une rivière large, à découvert : du bleu clair tout autour dans le rendu, ou le bleu des rivières quand l'eau en est peinte), ni,
pour les rivières de plus de 20 km², à plus de 40 m de leur tracé de la BD TOPO (le calcul sur le relief longe parfois la rive
d'un plan d'eau ou coupe un marais), ni pour les ruisseaux au bord d'un plan d'eau. Ces choix se font par tronçon (lissés
d'amont en aval), et les morceaux isolés de moins de 400 m tombent : ni pointillés sous les ponts, ni bouts de trait dans les
marais. Le nom de la rivière principale, si elle serpente, suit moins bien son lit plutôt que de manquer.

La texture reçoit aussi les plans d'eau de la BD TOPO (le même tri que la carte à plat) : CoSIA ne voit pas tous les étangs,
comme celui de Fangonnet au Vernet. Au Vernet et à Quimper, les toits sont plus sombres que les murs (`toits`, `murs` dans
`ZONES`) : tuiles et crépi dans le Livradois, ardoise et murs blancs en Bretagne. Les maisons s'y lisent par leur valeur,
sans compter sur la couleur. Les hameaux sont nommés d'après les lieux-dits habités de la BD TOPO
(`ZONE=<nm|quimper_ville|vernet_ville> python france/donnees_lf.py lieux`, un nom et un point, < 1 Mo) : un point et leur
nom, posés après l'eau là où il reste de la place, les plus importants d'abord (`hameaux_max` : jusqu'à l'importance 6 au
Vernet, 5 à Quimper, 3 sur les grands cadres de Nantes). `renomme` garde au bourg le nom de la carte à plat (le
Vernet-la-Varenne, chef-lieu du Vernet-Chaméane) ; `hameaux` en ajoute ou en fait passer d'abord (Lozemond).

## Le Livradois-Forez (`zone.py`, `ZONE=lf`)
Le même rendu, sur tout le Parc naturel régional Livradois-Forez (3 238 km²), en vue de relief : une carte qui se lit à plat,
mais où la montagne a du volume.

| Étape | Commande | Durée |
|---|---|---|
| Données du parc (relief, CoSIA, BD TOPO, RPG, OpenStreetMap, communes, limite du parc) | `python france/donnees_lf.py` | ≈ 12 min, 1,9 Go dans `data/lf/` |
| Relief ombré par Blender (facultatif) | `Blender -b --factory-startup --python france/relief_blender.py -- data/lf/mnt_5m.npy $PWD/data/lf/relief_blender.png 7087 9988` | ≈ 5 min sur la carte graphique |
| Carte A2 portrait, 1 : 185 000 | `ZONE=lf python france/zone.py` | ≈ 4 min la première fois (l'eau est gardée ensuite), puis ≈ 2 min |

- **Le cadre** : 74 × 104,3 km autour du parc, de Thiers à La Chaise-Dieu, de la plaine de l'Allier (Issoire, Brioude) aux
  monts du Forez. Hors du parc, la carte pâlit ; la limite du parc est une bande verte transparente bordée d'un trait.
- **Le relief** : LiDAR HD de l'IGN au pas de 5 m, moyenné à 10 m. Là où le LiDAR manque, et au bord de ces trous, où le
  service de l'IGN mêle « sans donnée » et altitude (des cases à plus de 30 m de leurs voisines, jusqu'à une case à 141 m au
  milieu de cases à 1 480 m sous Pierre-sur-Haute), le RGE ALTI prend le relais : 1 820 cases sur 62 millions.
- **L'ombrage par Blender** (`relief_blender.py`) : le terrain en 3D (maillage de 20 m, relief grossi 3 fois), un plâtre blanc
  mat, un soleil au nord-ouest à 30° et la lumière du ciel, rendus par Cycles avec une caméra orthographique : chaque pixel
  tombe à sa place sur la carte. Les ombres portées et les creux que le ciel éclaire peu viennent du rendu lui-même. `zone.py`
  le relit (`blender` dans la zone ; `BLENDER=0` pour revenir à l'ombrage calculé), le ramène au contraste de l'ombrage calculé
  (`bl_gain` pour le forcer) et pose les couleurs du sol dessus. Sans Blender, l'ombrage, les ombres portées et la lumière du
  ciel sont calculés comme à Nantes, avec le même relief grossi 2 fois pour l'ombrage. Seules les ombres portées sont moins
  longues et plus douces (relief ×1,5, bord de 6 m, soleil à 34°, contre ×2,5 et 2,5 m à Nantes) : avec le réglage de Nantes,
  les gorges du Livradois tombaient dans de grandes plaques sombres ; sans relief grossi (le premier réglage du parc), la
  montagne paraissait plus plate que les coteaux de Nantes. Le détail est lissé sur 20 m, les grandes formes sur 500 m.
  `REGLAGES='{"exag": 1.0, "fichier": "essai"}'` change un réglage de la zone pour un essai, sans toucher au fichier.
- **La vue en relief** (`PLAN`, 2,5 par défaut) : chaque point remonte vers le nord de `PLAN` mètres par mètre d'altitude, comme
  vu de biais depuis le sud : les sommets du Forez se dressent jusqu'à 17 mm, les vallées restent en place. La carte se lit
  toujours à plat, nord en haut, et l'échelle d'est en ouest reste juste. Le décalage suit un relief lissé sur 300 m
  (`plan_lisse`) et s'éteint sur les 8 derniers kilomètres du sud du cadre (`plan_sud`), faute de terrain à montrer au-delà.
  Les rivières, les lacs, les noms, la limite du parc et la ligne de partage des eaux remontent avec le terrain ; un nom suit
  son cours d'eau. Un voile léger (`VOILE`) éclaircit le fond des vallées, pour la profondeur, une ombre douce marque le pied
  des crêtes du côté caché, et un liseré clair détache les cours d'eau des versants ombrés. Le rendu dit quelle part des cours
  d'eau une crête cache : aucune. Lissé sur 150 m seulement, le relief en cacherait dès `PLAN` = 3 ; lissé sur 300 m, pas
  avant 4.
- **L'eau** : calculée sur le relief à 10 m, réseau de la BD TOPO gravé de 2 m (sans bâtiments : à cette échelle, ils ne
  détournent pas l'eau). L'eau venue d'ailleurs (l'Allier par le sud, l'Alagnon et les Couzes par l'ouest, la Loire au sud-est)
  est reprise du modèle de la France à 100 m. Un trait dès `SEUIL` = 0,25 km².
- **Vers l'Allier ou vers la Loire** : l'eau de chaque cellule est suivie jusqu'à sa sortie du cadre, puis, sur le modèle de la
  France, jusqu'à Vichy (l'Allier) ou jusqu'à Roanne (la Loire). La ligne de partage des eaux entre les deux est en pointillé,
  et l'encart donne les parts du parc : 81 % vers l'Allier, dont 51 % par la Dore, 19 % vers la Loire.
- **Le fond** : CoSIA (17 classes) regroupée en bâti, routes, sol nu, eau, feuillus, résineux, prairies, landes, cultures et
  coupes forestières. CoSIA range presque toutes les prairies de fauche et les pâtures en « culture » : le registre parcellaire
  graphique (RPG, ASP) les départage. Une parcelle déclarée en prairie (permanente ou temporaire), en fourrage ou en gel est
  une prairie, une estive ou une lande est une lande, le reste est une culture. Hors du registre, ce que CoSIA appelle culture
  est compté en prairie (`hors_rpg`). Des prairies et cultures de CoSIA, 49 % sont des prairies déclarées, 29 % des cultures,
  1 % des landes, 21 % hors du registre. Feuillus et résineux se distinguent par la valeur (les résineux plus sombres) et
  par la densité du semis de points ; les landes portent de courts tirets, les zones humides (OpenStreetMap) de longs tirets.
- **Les noms** : à cette échelle, seuls les cours d'eau qui drainent au moins 5 km² ont leur nom (`nom_min`, ou `NOM_MIN=`),
  soit environ 430 sur les 1 250 noms tracés. Les communes : toutes celles du parc, et hors du parc celles de plus de 2 000
  habitants (`communes_hors`), en trois tailles selon la population (plus de 8 000 habitants, plus de 2 500, les autres).

### Deux découpes du parc : la vallée de la Dore, le Vernet-la-Varenne
Le même modèle, découpé et dessiné à plat, nord en haut, comme la Sèvre et l'Erdre : sans vue de biais, sans le relief de
Blender (l'ombrage est calculé), sans limite du parc. Les couleurs, la légende et les données sont celles du parc.

| Carte | Commande | Durée |
|---|---|---|
| La vallée de la Dore, de sa source à l'Allier, A2 portrait, 1 : 150 000 | `ZONE=dore python france/zone.py` | ≈ 2 min la première fois, puis ≈ 1 min 15 |
| Le Vernet-la-Varenne, Lozemond, Sainte-Catherine et Saint-Germain-l'Herm, A3 paysage, 1 : 26 000 | `ZONE=vernet python france/zone.py` | ≈ 30 s la première fois, puis ≈ 15 s |
| Le parc ou la Dore en A1 : la mise en page de l'A2, rendue pour s'imprimer en A1 à 300 ppp (textes et traits agrandis d'autant, l'échelle écrite corrigée) | `FEUILLE=A1 ZONE=lf python france/zone.py` (ou `ZONE=dore`) | `france/out/<fichier>_A1.png` et `.pdf` |

- **La Dore** : le cadre (60 × 86 km) suit tout son bassin, 1 707 km², de sa source près de Saint-Bonnet-le-Bourg (930 m) à
  l'Allier, au nord de Puy-Guillaume (265 m). Comme pour la Sèvre et l'Erdre, le bassin garde ses couleurs, le reste pâlit et
  un pointillé suit la ligne de partage des eaux. Eau et relief à 10 m, un trait dès 0,2 km², un nom dès 3 km² drainés.
- **Le Vernet-la-Varenne** : 10,6 × 7,5 km, relief et eau à 5 m, un trait de ruissellement dès 0,03 km², tous les cours d'eau
  nommés. Le bourg porte son nom plutôt que celui de la commune nouvelle (le Vernet-Chaméane), et Lozemond, un hameau, est
  nommé comme une commune (`renomme` et `lieux` dans la zone). La barre d'échelle prend la plus grande longueur (1, 2, 5 ou
  10 km) qui tient dans l'encart.

### Deux variantes : « 1001 cours d'eau » et les milieux naturels
- `STYLE=1001` dessine la carte comme « 1001 cours d'eau en France » (`carte.py`) : tout ce qui draine plus de `SEUIL` est un
  cours d'eau, du même bleu soutenu, plus épais vers l'aval (capillaires de 0,5 point, au lieu du filet de ruissellement clair) ;
  au-delà de `RUBAN_MIN` km² (`ruban_min` dans la zone, 200 par défaut, 10 au Vernet), le lit s'élargit en ruban bleu et le
  nom s'y écrit en blanc ; les autres noms ont un halo blanc plus large. Sortie : `<fichier>_1001_<format>.png`. Une autre
  feuille, même cadre : `REGLAGES='{"page": [297, 210], "fmt": "A4"}'` (le Vernet en A4 paysage, au 1 : 38 000 au lieu du
  1 : 26 000, ≈ 35 s : `france/out/vernet_la_varenne_1001_A4.png`).
- `ARBRES=1` (ou `arbres` dans la zone) plante les forêts de petits arbres debout, dessinés en volume : une boule pour les
  feuillus, un cône à trois étages pour les résineux, éclairés du nord-ouest comme le relief, chacun avec son ombre couchée
  vers le sud-est. Chaque arbre figure un bout de forêt : à 1 : 185 000, un vrai arbre ferait 0,05 mm. Ils prennent la place
  du semis de points, sur une quinconce bousculée (`arbres_pas`, 1,75 point par défaut) : un arbre là où la forêt l'emporte
  d'après CoSIA, plus rares dans les bois clairs. Chacun prend la lumière de son versant, pâlit hors du parc ou du bassin, et se
  pose au pied de sa ligne dans la vue de biais, s'il n'est pas caché derrière une crête ; ils sont dessinés du nord au sud, les
  plus proches devant. Au parc, `STYLE=1001 ARBRES=1 ZONE=lf` : 272 499 arbres (151 111 feuillus, 121 388 résineux), ≈ 2 min,
  `france/out/livradois_forez_1001_arbres_A2.png` ; en A1, `FEUILLE=A1 STYLE=1001 ARBRES=1 ZONE=lf` (la mise en page de l'A2, arbres,
  traits et textes agrandis d'autant) → `livradois_forez_1001_arbres_A1.png`.
- `PHOTO=1` (ou `photo` dans la zone) met en fond l'image satellite de l'IGN (`data/lf/ortho_5m.jpg`, mosaïque SPOT 2025
  à 5 m), ses teintes ramenées à celles de la BD ORTHO et un peu éclaircies (`GAMMA_PHOTO`, 0,80), le relief ajouté à moitié.
  Pour que la photo garde la place, la carte s'allège : traits dès 10 km² drainés (`SEUIL_TRAIT`), noms des rivières qui
  drainent 80 km² (`NOM_MIN`), villes de 4 000 habitants (`COMMUNES_MIN`), grands lacs seulement, limite du parc sur une bande
  claire. Au parc, `STYLE=1001 PHOTO=1 ZONE=lf` : 44 rivières nommées, ≈ 2 min 30, `france/out/livradois_forez_1001_photo_A2.png`.
  À 600 ppp (`DPI=600`), le rendu demande plus de mémoire que la machine n'en a de libre : macOS agrandit son fichier
  d'échange jusqu'à remplir le disque. Il faut une dizaine de Go libres sur le disque.
- `PALE` (ou `pale` dans la zone) : combien la carte pâlit hors du parc ou du bassin (0,42 par défaut ; 0 au Livradois-Forez,
  que la limite du parc borde déjà).
- `nature` dans la zone (ou `NATURE=1`), réglé pour la Dore : bois, landes et zones humides plus soutenus et plus marqués
  (semis de points et tirets plus foncés), cultures et prairies pâlies. Les milieux naturels se lisent à la valeur et à la
  texture, pas seulement à la teinte.

### Les vues 3D en A1, en deux étapes
Les vues en 3D (`vue3d_lf.py` pour le parc et la Dore, `vue3d_lieu.py` pour le Vernet) se préparent en A1 en deux temps, pour
agrandir le rendu de Blender entre les deux, par exemple avec un outil de super-résolution :

| Étape | Commande | Sortie |
|---|---|---|
| 1. Le rendu brut de Blender, sans brume, eau ni noms | `FORMAT=A1 DPI=75 BRUT_SEUL=1 python france/vue3d_lf.py` | `france/out/super_resolution/<nom>_A1_brut_2483x1754.png`, à agrandir ×4 (`DPI=150` : 4 967 × 3 508, ×2) |
| 2. L'habillage, sur l'image agrandie | `FORMAT=A1 BRUT=<l'image agrandie> python france/vue3d_lf.py` | `france/out/<nom>_A1.png` et `.pdf`, 9 933 × 7 016 px (A1 paysage à 300 ppp) |

- `CADRE=dore` cadre le bassin de la Dore plutôt que le parc (son fond de carte : `ZONE=dore_cadre FOND=data/lf/vue3d/fond_carte_dore.png
  python france/zone.py`, le bassin en couleur sur tout le cadre du parc, l'eau reprise de celle du parc) ; la ligne de partage des
  eaux y est en pointillé, à la place de la limite du parc.
- `TEXTURE=photo` pose l'image satellite de l'IGN (mosaïque SPOT 2025 à 5 m, ramenée à 6,4 m pour la carte graphique) à la
  place du fond de la carte. Plus sombre et plus jaune que la BD ORTHO (luminosité médiane 0,22 contre 0,35), elle est ramenée à
  ses teintes, canal par canal, d'après les dalles de la BD ORTHO du Vernet ; hors du parc ou du bassin, elle est pâlie (`PALE_PHOTO`, 0,35).
- L'A1 reprend la mise en page de l'A2, agrandie : les textes et les traits grandissent avec la feuille. L'image agrandie est
  remise à la taille exacte de la page si besoin ; le ciel est là où aucun rayon ne touche le relief.
- Le Vernet : la même chose avec `vue3d_lieu.py` (`france/out/super_resolution/vernet_la_varenne_A1_brut_*.png`).

### Le parc entier en 3D, arbres et bâtiments du LiDAR, en A1 (`vue3d_ville.py`, `ZONE=parc`)
Tout le cadre du parc (74 × 104,3 km), vu de l'ouest, de biais et sans perspective (environ 1 : 128 000), en A1 à l'italienne : la
plaine de l'Allier devant, le Livradois et la vallée de la Dore au milieu, les monts du Forez au fond. Le nord est à gauche.

| Étape | Commande | Durée |
|---|---|---|
| LiDAR de surface à 5 m (ce qui dépasse du sol : arbres, bâtiments) | `python france/donnees_lf.py mns` → `data/lf/sursol_5m.npy` (300 Mo) | ≈ 5 min |
| Le sol, à plat | `ZONE=lf SOL3D=1 DPI=600 FOND=data/lf/vue3d/parc_fond.png FOND_BATI="#e7e2d9" python france/zone.py` | ≈ 4 min 30 |
| Texture, arbres, bâtiments | `ZONE=parc python france/vue3d_ville.py` → `data/lf/vue3d/parc.npz`, `parc_fond_eau.png` | ≈ 1 min 15 |
| Rendu | Blender en arrière-plan, sans interface (plus sobre en mémoire) : `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "parc", "sol": 2.5, "haut": 1.6, "plongee": 58, "decale": 0.07, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 25, "soleil": 3.8, "ciel": 0.5, "houppier": 1.2, "pale": 0, "maille": 30, "passes": 24, "sortie": "france/out/super_resolution/parc_3d_A1_brut_9933x7016.png"}'` ; Cycles sur la carte graphique (Metal), 9 933 × 7 016 ; `"detail": [x, y, largeur, hauteur]` rend seulement un morceau à pleine taille, pour juger | ≈ 15 min |
| Habillage | `HABILLE=1 ZONE=parc FEUILLE=A1 python france/vue3d_ville.py` → `france/out/parc_3d_A1.png`, `.pdf`, `_apercu.jpg` | ≈ 2 min |

- **Les arbres** : le LiDAR HD de surface moins le relief, au pas de 5 m. Un arbre par carré de 30 m (`arbres_pas`) où les houppiers
  de plus de 2,5 m couvrent au moins 12 % du sol, posé sur le plus haut d'entre eux et à sa hauteur ; le houppier s'élargit avec la
  part du carré couverte. Les haies, les arbres isolés des prés et les lisières se lisent ainsi au mètre près. Un cône là où CoSIA
  voit surtout des conifères. 4,5 millions d'arbres, dont 1,5 million de résineux.
- **Les bâtiments** : un bloc par carré de 10 m que CoSIA voit bâti, monté à la hauteur du LiDAR (6 m si le LiDAR n'y voit rien),
  élargi d'un quart : 607 000 blocs. Les toits de tuile et les murs de crépi du Vernet.
- **Les cours d'eau** : ceux de la carte à plat qui drainent au moins 1 km² (`cours_min`, 5 700 km), sur un calque à part
  (`data/lf/vue3d/parc_cours_calque.png`, `cours_calque`) posé sur le relief rendu : ils en suivent chaque pli et passent derrière
  les crêtes, mais Blender les montre en émission, d'un bleu franc que l'ombre des versants ne ternit pas (`cours_bleus`, du
  ruisseau clair à la rivière profonde), avec un liseré clair et un reflet au milieu des rivières. Les arbres s'écartent de leur
  lit (la largeur peinte et 25 m de chaque côté, `lit_marge`), sinon ils les cacheraient. Rien ne pâlit hors du parc
  (`pale_dehors=0`) : sa limite seule le borde.
- **Les noms** : les rivières en bleu (`coul_cours`), les communes en brun (`coul_bourgs`), pour les distinguer d'un coup d'œil ;
  les 50 plus longues rivières (plus de 6 km), en italique le long de l'eau là où on la voit, sinon à l'horizontale juste à côté ;
  la Dore et l'Allier en plus grand. Les communes de plus de 700 habitants dans le parc, de plus de 5 000 dehors. Les plans d'eau
  de plus de 30 ha.
- **Mémoire** (16 Go) : les arbres sont un nuage de points (`arbres_points`), que Cycles rend en sphères, dix fois plus léger que
  des millions d'objets instanciés ; le relief est rééchantillonné à 30 m pour le rendu (`maille`). Sinon la carte graphique
  manque de mémoire et un Blender ouvert se fige : `vue3d_rendu.py` rend sans interface.

### De Sauxillanges à Saint-Germain-l'Herm, en 3D A1 (`vue3d_ville.py`, `ZONE=sauxillanges`)
Le même modèle, de plus près : 23 × 20 km, de la butte d'Usson et Sauxillanges au plateau de Saint-Germain-l'Herm, par le
Vernet-la-Varenne ; vu du sud, au 1 : 30 000 environ. Un arbre par carré de 10 m (2,5 millions), le relief maillé à 10 m, les
cours d'eau dès 0,3 km² drainé, leur lit dégagé de 25 m de chaque côté.

| Étape | Commande | Durée |
|---|---|---|
| Le sol, à plat | `ZONE=sauxillanges SOL3D=1 DPI=450 FOND=data/lf/vue3d/sauxillanges_fond.png FOND_BATI="#e7e2d9" python france/zone.py` (2,3 m par pixel) | ≈ 6 min |
| Texture, arbres, bâtiments | `ZONE=sauxillanges python france/vue3d_ville.py` | ≈ 45 s |
| Rendu | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "sauxillanges", "sol": 1.6, "haut": 1.1, "plongee": 50, "decale": 0.03, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 28, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 24, "sortie": "france/out/super_resolution/sauxillanges_3d_A1_brut_9933x7016.png"}'` | ≈ 10 min |
| Habillage | `HABILLE=1 ZONE=sauxillanges FEUILLE=A1 python france/vue3d_ville.py` → `france/out/sauxillanges_3d_A1.png`, `.pdf` | ≈ 1 min |

### Le Vernet-la-Varenne et ses hameaux, en 3D A1 (`vue3d_ville.py`, `ZONE=vernet_zoom`)
7,4 × 6,8 km autour du bourg, vu du sud, au 1 : 9 000 environ : le LiDAR à 5 m comme le parc (un arbre par carré de 10 m, le relief
maillé à 5 m), mais les contours des 2 227 bâtiments de la BD TOPO montés à leur hauteur (`bati`), et les noms de 68 hameaux
(`lieux_dits`, importance 5 au plus). Les cours d'eau dès 0,1 km² drainé, leur lit dégagé de 20 m ; le bourg nommé plus grand que
les hameaux (`bourgs_k`).

| Étape | Commande | Durée |
|---|---|---|
| Bâtiments et lieux-dits | `ZONE=vernet_zoom python france/donnees_lf.py batiments lieux` → `data/vernet_zoom/` | quelques s |
| Le sol, à plat | `ZONE=vernet_zoom SOL3D=1 DPI=400 FOND=data/lf/vue3d/vernet_zoom_fond.png FOND_BATI="#e7e2d9" python france/zone.py` (0,8 m par pixel) | ≈ 1 min |
| Texture, arbres, bâtiments | `ZONE=vernet_zoom python france/vue3d_ville.py` | ≈ 20 s |
| Rendu | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "vernet_zoom", "sol": 1.3, "haut": 1.2, "plongee": 50, "decale": 0, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 28, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 24, "sortie": "france/out/super_resolution/vernet_zoom_3d_A1_brut_9933x7016.png"}'` | ≈ 16 min |
| Habillage | `HABILLE=1 ZONE=vernet_zoom FEUILLE=A1 python france/vue3d_ville.py` → `france/out/vernet_zoom_3d_A1.png`, `.pdf` | ≈ 30 s |

### Lozemond, du Moulinet à Farges, le vrai nuage LiDAR en 3D A3 (`vue3d_ville.py`, `ZONE=lozemond`)
2,2 × 2 km autour du hameau, avec la Borie de l'autre côté du ruisseau ; vu du sud. Le sol est la photographie aérienne de
l'IGN (BD ORTHO, `photo`, 30 cm) posée sur le relief LiDAR à 1 m. Les arbres et les haies ne sont plus reconstruits : c'est le
nuage de points classé du LiDAR HD de l'IGN (relevé en 2022), rendu point par point (végétation 3, 4, 5 ; un point par cube de
60 cm, `nuage_voxel` : 25 millions de points), chacun à sa hauteur au-dessus du sol et de la couleur de la photographie à sa
place (`nuage_rvb`, lissée sur 1 m, un peu relevée et saturée).
Les bâtiments suivent les contours de la BD TOPO ; leur toit est calé sur les points LiDAR de classe 6 tombés dans chacun
(`toits_lidar` : plat, deux pans au faîtage en long ou en travers, centré ou décalé, croupes, appentis ; le modèle le plus
juste, moindres carrés robustes), puis découpé pan par pan dans le contour ; les murs montent jusqu'au bord du toit, pignons
compris ; chaque toit prend la couleur médiane de la photographie sur lui, plus saturée. Les cours d'eau sont calculés sur le relief
à 2 m (l'eau venue de l'amont ajoutée), et leur lit est dégagé des branches (3 m). Seul le Cé a un nom à l'IGN (OpenStreetMap
l'appelle ruisseau de Châteauneuf) ; les autres ruisseaux n'en ont pas.

| Étape | Commande | Durée |
|---|---|---|
| Relief, surface et CoSIA à 1 m | `ZONE=lozemond python france/donnees_lf.py fin` → `data/lozemond/` (les autres couches : liens vers `data/lf`) | ≈ 15 s |
| Photographie aérienne | `ZONE=lozemond python france/donnees_lf.py photo` → `data/lozemond/photo_0m30.png` (BD ORTHO, 30 cm) | ≈ 25 s |
| Nuage de points | les 9 dalles `LHD_FXX_0735_6485` à `0737_6487_PTS_LAMB93_IGN69.copc.laz` (1,5 Go) dans `data/lozemond/laz/`, d'après l'index `IGNF_LIDAR-HD_METADONNEE:metadata` (WFS de la Géoplateforme, champ `url_npl`) ; `pip install "laspy[lazrs]"` | ≈ 1 min |
| Le sol, à plat | `REFAIRE=1 ZONE=lozemond SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_fond.png FOND_BATI="#e7e2d9" python france/zone.py` (0,3 m par pixel) | ≈ 40 s |
| Texture, nuage, bâtiments | `ZONE=lozemond python france/vue3d_ville.py` → `data/lf/vue3d/lozemond.npz`, `lozemond_nuage.npz` | ≈ 1 min |
| Rendu A3 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond", "sol": 1.2, "haut": 1.0, "plongee": 45, "decale": 0, "px": [4961, 3508], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 30, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 48, "sortie": "france/out/super_resolution/lozemond_3d_A3_brut_4961x3508.png"}'` (en A1 : `px` [9933, 7016], `passes` 32, ≈ 18 min) | ≈ 8 min |
| Habillage | `HABILLE=1 ZONE=lozemond FEUILLE=A3 python france/vue3d_ville.py` → `france/out/lozemond_3d_A3.png`, `.pdf` | ≈ 15 s |

**La variante « dessin » (`VARIANTE=dessin`).** Les mêmes données, mais une page qui se lit comme un dessin : le sol peint d'après
l'occupation du sol (CoSIA et le registre parcellaire) au lieu de la photographie, avec des courbes de niveau tous les 5 m (plus
fortes tous les 25 m) d'une encre sépia qui fonce la couleur du sol ; les arbres en verts unis, les toits en tuile. Pour que le
relief se voie : il est grossi 2 fois (au lieu de 1,2), son ombrage l'est encore 1,6 fois (les normales d'un relief lissé sur 6 m :
les grandes formes, pas les sillons ; les ombres portées restent celles du vrai relief), le soleil vient de l'ouest-nord-ouest, à 26°,
un peu chaud, sous un ciel bleuté. Le cadre est coupé net en un socle (`socle`, 30 m sous le point le plus bas) : sa tranche montre
le profil du bord sud, de la gorge du Cé au plateau, avec ses strates tous les 5 et 25 m, et porte le titre, le texte et la légende,
sur trois colonnes. L'habillage retouche l'image comme une photo (`retouche` : contraste local par un masque flou de 40 px, puis netteté).
Ses réglages sont dans `ZONES["lozemond"]["variantes"]["dessin"]`, ses textes dans `TEXTES["lozemond"]["variantes"]`.

| Étape | Commande | Durée |
|---|---|---|
| Texture : le sol peint et ses courbes | `VARIANTE=dessin ZONE=lozemond python france/vue3d_ville.py` → `data/lf/vue3d/lozemond_fond_dessin.png` | ≈ 5 s |
| Rendu A3 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "dessin", "passes": 48, "sortie": "france/out/super_resolution/lozemond_dessin_3d_A3_brut_4961x3508.png"}'` (les autres réglages viennent de la variante) | ≈ 10 min |
| Habillage | `VARIANTE=dessin HABILLE=1 ZONE=lozemond FEUILLE=A3 python france/vue3d_ville.py` → `france/out/lozemond_dessin_3d_A3.png`, `.pdf` | ≈ 1 min 30 |

**La variante « mixte » (`VARIANTE=mixte`), en A2.** Le dessin, mais le sol peint est posé en transparence sur la photographie aérienne
(`photo_mix` : 30 % de sol peint sur 70 % de photo éclaircie, puis saturée de 30 %) : les couleurs de l'occupation du sol restent, et l'on
voit dessous le grain des prés fauchés, des chaumes et des chemins ; l'eau reste peinte. Les cours d'eau ne sont plus peints sur
le relief mais tracés par-dessus la vue (`cours_style="trait"`) : les segments s'enchaînent en lignes de la source à la confluence,
rééchantillonnées tous les mètres et lissées (une gaussienne de 5 m, `cours_lisse`, qui efface les marches de la grille de 2 m ; les
extrémités restent en place, les confluences se touchent), de plus en plus larges et d'un bleu de plus en plus profond à mesure que
l'eau s'ajoute (de 0,6 à 4 pt), bordées d'un liseré clair, et s'arrêtent aux étangs.

À Lozemond (`cours_3d`), l'eau n'est plus tracée par-dessus l'image mais peinte sur le relief : `dessine` peint le Cé (`cours_noms` :
les lignes calculées qui suivent son tracé de la BD TOPO à moins de 40 m, drainant au moins 0,3 km²) de 3 à 5 m de large et les ruisseaux
(dès 0,01 km²) de 1,2 à 2,6 m, à 75 % (`cours_3d_ruisseaux`), de la couleur des étangs de la texture, dans le sol de la variante. La 3D
les cache donc d'elle-même derrière les crêtes et sous les arbres, et la lumière les éclaire comme les étangs. `dessine` écrit aussi où
est l'eau (`lozemond_fond_mixte_eau.png`) ; après le rendu, `vue3d_rendu.py` refait une image rapide de ce seul masque, tout le reste en
noir (`…_masque_eau_7016x4961.png`) : ce qu'on voit vraiment de l'eau. L'habillage projette l'empreinte de l'eau (ses deux rives) et
pose un voile de la couleur des étangs là où le rendu ne la montre pas, sous les arbres : 70 % pour le Cé (`cours_cache`), 35 % pour
les ruisseaux (`cours_discrets_alpha`) ; derrière une crête, rien.

| Étape | Commande | Durée |
|---|---|---|
| Texture | `VARIANTE=mixte ZONE=lozemond python france/vue3d_ville.py` → `data/lf/vue3d/lozemond_fond_mixte.png` | ≈ 6 s |
| Rendu A2 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "mixte", "passes": 40, "sortie": "france/out/super_resolution/lozemond_mixte_3d_A2_brut_7016x4961.png"}'` | ≈ 15 min |
| Habillage | `VARIANTE=mixte HABILLE=1 ZONE=lozemond FEUILLE=A2 python france/vue3d_ville.py` → `france/out/lozemond_mixte_3d_A2.png`, `.pdf` | ≈ 2 min |

**La variante « pâle » (`VARIANTE=pale`), en A1.** Comme l'Erdre et la Sèvre en A2 : le sol est la carte à plat, pâle (sans `SOL3D`,
ni ses cours d'eau : `FOND_COURS=0`), les arbres du nuage LiDAR en verts unis, sans la couleur de la photographie. Les ruisseaux
ne sont ni peints sur le relief (`cours_calque=None`) ni tracés par-dessus la vue (`traces=False`, l'équivalent de `COURS=0`) : le Cé
garde seulement son nom. La légende du sol est celle de la texture pâle (`lozemond_fond_pale.json`).

| Étape | Commande | Durée |
|---|---|---|
| Texture | `ZONE=lozemond DPI=300 FOND=data/lf/vue3d/lozemond_fond_pale.png FOND_BATI="#e7e2d9" FOND_COURS=0 python france/zone.py` | ≈ 35 s |
| Rendu A1 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "pale", "sortie": "france/out/super_resolution/lozemond_pale_3d_A1_brut_9933x7016.png"}'` (les réglages de l'A1 viennent de la variante) | ≈ 18 min |
| Habillage | `VARIANTE=pale HABILLE=1 ZONE=lozemond FEUILLE=A1 python france/vue3d_ville.py` → `france/out/lozemond_pale_3d_A1.png`, `.pdf` | ≈ 1 min |

**La variante « maquette » (`VARIANTE=maquette`), en A1.** La variante pâle, mais les arbres et les maisons comme à l'Erdre : au lieu
du nuage de points, une boule par houppier repéré dans le LiDAR (un cône pour les résineux), à sa hauteur ; ces arbres, que la
préparation calcule toujours, sont gardés à part quand le nuage les remplace (`lozemond_houppiers.npz`, repris par `arbres_houppiers`).
Les maisons (contours de la BD TOPO, toits calés sur le LiDAR) sont grossies 1,5 fois autour de leur centre, en hauteur aussi
(`bati_grossi`, un réglage du rendu) ; leur pied descend un peu plus bas, pour la pente, et les arbres qu'elles couvrent s'effacent.
La texture est celle de la variante pâle.

| Étape | Commande | Durée |
|---|---|---|
| Arbres d'un par houppier | `ZONE=lozemond python france/vue3d_ville.py` (la préparation de l'A3) → `data/lf/vue3d/lozemond_houppiers.npz` | ≈ 1 min |
| Rendu A1 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "maquette", "sortie": "france/out/super_resolution/lozemond_maquette_3d_A1_brut_9933x7016.png"}'` | ≈ 8 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond FEUILLE=A1 python france/vue3d_ville.py` → `france/out/lozemond_maquette_3d_A1.png`, `.pdf` | ≈ 30 s |

**Lozemond en plus grand, en maquette A1 (`ZONE=lozemond_grand`, `VARIANTE=maquette`).** Un cadre de 3,55 × 3,5 km, au 1 : 4 500 environ :
du plan d'eau des Sagnes à Torsiac, de Pierre Grosse au bas de la vallée du Cé, avec le bourg du Vernet et le Moulinet (un lieu-dit
d'OpenStreetMap au bord du Cé, que la BD TOPO ne nomme pas : `hameaux` des textes). Le nuage (16 dalles de 1 km, `data/lozemond_grand/laz` :
les 9 de Lozemond en liens, et 7 téléchargées d'après l'index `IGNF_LIDAR-HD_METADONNEE:metadata`, une à la fois : en parallèle, elles
arrivent tronquées) ne sert qu'aux toits. Les arbres et les
maisons comme la maquette A1 (une boule ou un cône par houppier, maisons grossies 1,5 fois), le sol peint d'après l'occupation du sol
(`SOL3D`), et la présentation de la variante « mixte », pour que la 3D se lise : les courbes de niveau tous les 5 et 25 m, le relief
grossi 2 fois et son ombrage davantage, une lumière rasante de l'ouest-nord-ouest, le cadre coupé net en socle, dont la tranche porte
l'encart sous la 3D. L'eau est mise en évidence comme dans la « mixte » : le Cé et les ruisseaux peints au fond de leur vallon
(`dessine`), d'un bleu franc (`cours_3d_coul`, les étangs aussi), et devinés en transparence sous les arbres. Le Cé n'est nommé qu'une fois (`noms_max`).

| Étape | Commande | Durée |
|---|---|---|
| Relief, surface et CoSIA à 1 m | `ZONE=lozemond_grand python france/donnees_lf.py fin` (les autres couches : liens vers `data/lf`) | ≈ 1 à 4 min |
| Le sol, à plat | `ZONE=lozemond_grand SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_grand_fond.png FOND_BATI="#e7e2d9" python france/zone.py` | ≈ 50 s |
| Données : arbres, bâtiments, toits | `ZONE=lozemond_grand python france/vue3d_ville.py` (83 millions de points, 777 bâtiments) | ≈ 5 min |
| Texture : courbes et eau peintes | `cp data/lf/vue3d/lozemond_grand_fond.png data/lf/vue3d/lozemond_grand_fond_eau.png`, puis `VARIANTE=maquette ZONE=lozemond_grand python france/vue3d_ville.py` → `data/lf/vue3d/lozemond_grand_fond_maquette.png` | ≈ 15 s |
| Rendu A1 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond_grand", "variante": "maquette", "sortie": "france/out/super_resolution/lozemond_grand_maquette_3d_A1_brut_9933x7016.png"}'` | ≈ 35 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond_grand FEUILLE=A1 python france/vue3d_ville.py` → `france/out/lozemond_grand_maquette_3d_A1.png`, `.pdf` | ≈ 4 min |

**La même maquette, plus large, en A2 (`ZONE=lozemond_large`, `VARIANTE=maquette`).** Une vue de 5,55 × 3,7 km, au 1 : 9 600 environ :
du plan d'eau des Sagnes à Bellevue, au-dessus du Sapt, et de Pierre Grosse à Sainte-Catherine. La carte est continue : ni tranche ni
ligne de crête. Les données débordent d'1 km au nord et au sud (le cadre fait 5,55 × 5,7 km, 734 450 – 740 000 × 6 482 300 – 6 488 000) ;
la caméra cadre la fenêtre montrée (`vue_cadre`, de son point le plus bas à son point le plus haut dans l'image, sans socle), et l'image
coupe le relief droit, en haut et en bas : l'habillage pose le papier au-dessus et en dessous (la caméra lui passe ces coupes, `coupe`),
et l'encart en bandeau dessous, sur toute la largeur, avec le nord au bout (`encart_dessous`). Le rendu dit de combien le relief déborde
des deux coupes : il faut que les deux nombres soient positifs. La 3D est calée sous une marge de papier (`haut_libre=0.03`, `marge=1.03`
sur les côtés ; `bas_libre=0.17` : la part du bas laissée à l'encart). Le cadre étant large, la vue est plus plongeante (48°).

Le nuage : 36 dalles dans `data/lozemond_large/laz` (les 16 du cadre de Lozemond en plus grand, en liens, et 20 téléchargées une à une,
d'après l'index `IGNF_LIDAR-HD_METADONNEE:metadata`). Les bâtiments et les lieux-dits sont téléchargés pour ce cadre (`donnees_lf.py
batiments lieux`), car ceux du Vernet s'arrêtent à x = 739 km. Le Sapt et Bellevue sont nommés d'office (`hameaux` des textes) ;
Sainte-Catherine l'est en commune, sa mairie étant dans le cadre. Le Cé, plus long dans ce cadre, est nommé près de l'étang de la Borie
(`noms_ou`, le nom au plus près d'un point), et un nom qui ne trouve pas de place est signalé à l'habillage. Avec 147 000 arbres, la carte
graphique peut manquer de mémoire pour le masque de l'eau : `vue3d_rendu.py` le refait alors sur le processeur.

Les arbres et les maisons y sont dessinés en maquette (`arbres_style="maquette"`, `murs_varies`, `toits_varies`, `debord`) : chaque
feuillu est une boule bosselée (une sphère poussée par un bruit, tournée au hasard), d'un vert pris dans une palette du vert sombre au
vert-jaune, plus clair dessus que dessous ; chaque résineux un sapin de trois cônes empilés ; chaque maison est habillée d'après ce qu'on sait d'elle : le matériau de ses murs
et de son toit (la BD TOPO, d'après le cadastre : `materiaux_des_murs`, `materiaux_de_la_toiture`, connus pour un bâtiment sur trois)
et la couleur de son toit sur la photo aérienne de l'IGN (`PHOTO_PAS=0.5 ZONE=lozemond_large python france/donnees_lf.py photo`, au pas de
50 cm, lue pour les toits seulement : `photo_toits`). Les murs : la pierre du pays, le béton, la brique, le bois selon le cadastre, un
bardage gris clair pour une grange, sinon un crépi du blanc cassé au beige. Les toits : la photo dit seulement s'ils sont de tuiles ou
gris, et leur clarté (`toits_photo_classe`, le cadastre l'emportant) ; la teinte vient d'une palette propre (la terre cuite, l'ardoise,
la tôle), car la photo tire au violet. Le toit dépasse des murs de 8 % (`debord=0.08`), ce qui souligne la maison d'une ombre.
Street View n'est pas utilisable : ses conditions interdisent d'en tirer des données. Pour juger le dessin sans tout rendre : `"detail": [x, y, largeur, hauteur]`
dans les réglages de `vue3d_rendu.py` (un morceau de l'image à pleine taille, en 40 s).

| Étape | Commande | Durée |
|---|---|---|
| Relief, surface, CoSIA, bâtiments, lieux-dits | `ZONE=lozemond_large python france/donnees_lf.py fin batiments lieux` | ≈ 30 s |
| Le sol, à plat | `ZONE=lozemond_large SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_large_fond.png FOND_BATI="#e7e2d9" python france/zone.py` | ≈ 1 min |
| Données : arbres, bâtiments, toits | `ZONE=lozemond_large python france/vue3d_ville.py` (252 millions de points, 1 409 bâtiments) | ≈ 10 min |
| Texture : courbes et eau peintes | `cp data/lf/vue3d/lozemond_large_fond.png data/lf/vue3d/lozemond_large_fond_eau.png`, puis `VARIANTE=maquette ZONE=lozemond_large python france/vue3d_ville.py` | ≈ 15 s |
| Rendu A2 | `Blender -b --factory-startup --python france/vue3d_rendu.py -- '{"zone": "lozemond_large", "variante": "maquette", "sortie": "france/out/super_resolution/lozemond_large_maquette_3d_A2_brut_7016x4961.png"}'` | ≈ 40 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond_large FEUILLE=A2 python france/vue3d_ville.py` → `france/out/lozemond_large_maquette_3d_A2.png`, `.pdf` | ≈ 2 min |

## Quimper et le bassin de l'Odet (`zone.py`, `ZONE=quimper`)
Le rendu du Livradois-Forez sur tout le bassin de l'Odet, des Montagnes Noires à la mer à Bénodet, avec Douarnenez au
nord-ouest et Concarneau au sud-est : 54 × 37,6 km, A2 paysage au 1 : 94 000. Le relief est vu de biais, plus poussé qu'au parc
(`plan` 4 m vers le nord par mètre d'altitude, jusqu'à 12,6 mm sur la feuille), car les Montagnes Noires culminent vers 320 m.

| Étape | Commande | Durée |
|---|---|---|
| Données (relief, CoSIA, BD TOPO, RPG, OpenStreetMap, communes du Finistère) | `ZONE=quimper python france/donnees_lf.py mnt cosia wfs rpg osm communes` | ≈ 30 min (le serveur de l'IGN a ses lenteurs ; une reprise ne refait que les tuiles qui manquent), 489 Mo dans `data/quimper/` |
| Carte A2 paysage, rendu du parc | `ZONE=quimper python france/zone.py` | ≈ 80 s (7,9 Go de mémoire) |
| Variante « 1001 cours d'eau », à plat, milieux naturels | `STYLE=1001 NATURE=1 PLAN=0 ZONE=quimper python france/zone.py` | ≈ 65 s |

- **La mer** : ce que CoSIA ne couvre pas, d'un seul tenant avec le bord du cadre (`data/quimper/mer_5m.npy`, gardée en cache).
  Le LiDAR ne suffit pas : le RGE ALTI, qui comble ses trous, donne des altitudes sur une partie de la mer et dans la ria. Sans
  relief, la mer est l'exutoire du calcul de l'eau. Elle est du bleu des rivières et des plans d'eau (`mer_bleue`), sans liseré :
  la ria de l'Odet se lit comme une rivière, jusqu'à la mer. Sans `mer_bleue`, elle prend les teintes de `carte.py` : un bleu
  pâle, plus soutenu le long de la côte, et un liseré.
- **Hors du bassin**, la carte garde ses couleurs (`pale` 0, comme au Vernet) : seul le pointillé du partage des eaux le borde.
- **La ria** : l'Odet devient mer à Quimper, là où la marée s'arrête (337 km² drainés). Son bassin (722 km²) comprend aussi les
  ruisseaux qui se jettent dans la ria. C'est l'eau qui gagne la mer par la ria, celle-ci étant la mer du cadre comprise dans le
  bassin de l'embouchure au modèle de la France (`embouchure` dans la zone). La ligne de partage des eaux s'efface le long de la côte.
- Les couleurs et les données sont celles du Livradois-Forez (CoSIA en 17 classes, prairies et cultures d'après le RPG).
  Sorties : `france/out/quimper_A2.png` et `.pdf`, et pour la variante `quimper_1001_A2.png`.
- **En 3D, la carte entière** (`vue3d_ville.py`, cadre `odet`, A2 paysage) : le même cadre vu du sud, de biais et sans
  perspective, le relief grossi 5 fois (au 1 : 94 000, moins, il ne se lit plus). Pas de LiDAR de surface sur 2 000 km² : les
  arbres sont posés d'après CoSIA (`arbres="sol"`), un par carré de bois d'environ 40 m, sur la quinconce bousculée du semis de
  la carte à plat, en cône parmi les conifères. Les bâtiments de la BD TOPO sont élargis de 3 m (`bati_marge`), sinon une maison
  ferait moins d'un pixel ; toits d'ardoise, murs blancs. Dans la texture, la mer, la ria et les plans d'eau prennent le bleu
  des rivières tracées par-dessus (`mer_bleue`) ; rien ne pâlit hors du bassin.

  | Étape | Commande | Durée |
  |---|---|---|
  | Bâtiments du cadre (262 192, 160 Mo) | `ZONE=quimper python france/donnees_lf.py batiments` | ≈ 4 min |
  | Texture | `ZONE=quimper SOL3D=1 DPI=450 FOND=data/quimper/vue3d/odet_fond.png python france/zone.py` | ≈ 3 min |
  | Données de la scène (227 861 bâtiments, 218 555 arbres) | `ZONE=odet python france/vue3d_ville.py` | ≈ 20 s |
  | Rendu, Blender sans fenêtre | `VILLE = dict(zone="odet", sol=5.0, haut=2.5, px=(7016, 4961), racine="<dépôt>")` | |
  | Habillage | `HABILLE=1 FEUILLE=A2 ZONE=odet python france/vue3d_ville.py` (la mise en page de l'A1, réduite) | |

  Sorties : `france/out/odet_3d_A2.png` et `.pdf`.

## La Bretagne en A1 (`zone.py`, `ZONE=bretagne`)
Le rendu du Finistère sud sur toute la péninsule : 316 × 220 km, d'Ouessant à Fougères, de Belle-Île aux Sept-Îles, au 1 : 389 000 en A1.
Relief et CoSIA au pas de 20 m (`pas` du cadre dans `donnees_lf.py`), l'eau au pas de 40 m ; les géométries des services WFS sont
simplifiées au quart du pas. Les fonds marins sont ceux du cadre (`fonds` : EMODnet à pleine résolution, au pas de 50 m, sans trou).
Les requêtes Overpass sont découpées en 4 × 4 morceaux. Ruisseaux dès 1 km², noms des rivières dès 40 km², communes dès 3 000 habitants.

| Étape | Commande | Durée |
|---|---|---|
| Données | `ZONE=bretagne python france/donnees_lf.py mnt cosia wfs rpg osm communes fonds` | ≈ 1 h 30 (1,23 million de parcelles du RPG ; Overpass souvent surchargé) |
| Carte A1 | `ZONE=bretagne FEUILLE=A1 python france/zone.py` → `france/out/bretagne_A1.png`, `.pdf` | ≈ 6 min (7,8 Go de mémoire) |

## Sources
Relief : IGN, RGE ALTI® ; Copernicus DEM GLO-90 pour les pays voisins. Fonds marins : EMODnet Bathymetry. Occupation du sol : ESA WorldCover 2021 (CC BY 4.0).
Noms : IGN, BD TOPO® ; pour les cartes de Nantes Métropole, de la Sèvre et de l'Erdre, complétés par OpenStreetMap
(© les contributeurs d'OpenStreetMap, ODbL). Mer et lacs : Natural Earth. Apports suisses : OFEV.

## Les autres lieux de ce dossier

Le dossier porte aussi les études locales, faites avec les mêmes outils (relief LiDAR HD, CoSIA, BD TOPO, téléchargés par
`donnees_lf.py` avec `ZONE=<lieu>`, dont la liste des cadres est en tête du script) :

| Lieu | Scripts | Ce qu'ils font |
|---|---|---|
| Livradois-Forez, Bretagne, Finistère sud, Nantes (cadres de `zone.py`) | `zone.py`, `vue3d_lf.py`, `vue3d_lieu.py`, `vue3d_ville.py`, `vue3d_blender.py`, `vue3d_rendu.py`, `relief_blender.py`, `osm_cours_d_eau.py` | la carte « 1001 cours d'eau » sur un cadre fin, et ses vues en 3D (Blender) |
| Redon : l'eau | `redon_niveaux.py`, `redon_eau.py` | les hauteurs aux quatre stations ; le modèle d'eau (été, hiver ordinaire, janvier 2025) et l'affiche A3 |
| Redon : cartes et films | `redon_une.py`, `redon_zoom.py`, `redon_film.py`, `redon_zoom_film.py` | une carte été-hiver, le zoom des Bandes d'en Haut, une année d'eau jour par jour |
| Redon : en 3D | `redon_3d.py` (et `_blender`, `_affiche`, `_cadres`, `_film`, `_crue`, `_perspective`) | la vue 3D façon dessin, ses affiches, le survol, le film de la crue |
| Quimper : l'eau | `quimper_niveaux.py`, `quimper_eau.py` | les hauteurs aux quatre stations ; le modèle d'eau en pente (été, hiver ordinaire, janvier 2026) |

Les pages Redon et Quimper de l'application se construisent à partir de ces modèles : `scripts/app_lieu.py` (voir le README à la racine).

