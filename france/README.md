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

## Sources
Relief : IGN, RGE ALTI® ; Copernicus DEM GLO-90 pour les pays voisins. Fonds marins : EMODnet Bathymetry. Occupation du sol : ESA WorldCover 2021 (CC BY 4.0).
Noms : IGN, BD TOPO® ; pour les cartes de Nantes Métropole, de la Sèvre et de l'Erdre, complétés par OpenStreetMap
(© les contributeurs d'OpenStreetMap, ODbL). Mer et lacs : Natural Earth. Apports suisses : OFEV.
