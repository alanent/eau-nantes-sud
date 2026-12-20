# Les cadres fins : Nantes Métropole, Livradois-Forez, Quimper, Bretagne, et leurs vues 3D

*Dossier `cartes/lieux/`. La carte « 1001 cours d'eau » ([cartes/france/](../france/README.md)) refaite sur un cadre fin, au LiDAR HD de l'IGN, et ses vues en relief rendues par Blender. Les données de chaque cadre se téléchargent avec `telechargement/donnees_lf.py` (`ZONE=<cadre>`). Les commandes se lancent depuis la racine du dépôt, `python` étant celui de l'environnement du dépôt (`.venv/bin/python`). `zone.py` reprend l'eau venue d'ailleurs du modèle de la France à 100 m (`data/france/acc_100m.npy`, `dir_100m.npy`) : lancer d'abord `RES=100 python telechargement/relief.py` puis `RES=100 python cartes/france/ecoulements.py` (voir [cartes/france/](../france/README.md)). Retour : [cartes/](../README.md).*

## Nantes Métropole, la Sèvre et l'Erdre (`zone.py`)
Le même rendu, sur le modèle fin de Nantes Métropole (`data/nm`, téléchargé par `telechargement/download_metropole.py`, voir [telechargement/](../../telechargement/README.md)) :

| Carte | Commande | Durée |
|---|---|---|
| Nantes Métropole, A3 paysage, 1 : 108 000 | `ZONE=nm python cartes/lieux/zone.py` | ≈ 3 min |
| La Sèvre nantaise, de la Haie-Fouassière à la Loire, A4 paysage, 1 : 69 000 | `ZONE=sevre python cartes/lieux/zone.py` | ≈ 1 min |
| L'Erdre, de Sucé à la Loire, A4 portrait, 1 : 72 000 | `ZONE=erdre python cartes/lieux/zone.py` | ≈ 1 min |

Avant le premier rendu : `python telechargement/osm_cours_d_eau.py` (les cours d'eau nommés d'OpenStreetMap sur la métropole,
gardés dans `data/france/osm/`).

- **Le relief** : LiDAR HD de l'IGN à 2 m, moyenné à 4 m (métropole) ou gardé à 2 m (Sèvre, Erdre). Ombrage, ombres portées et
  lumière du ciel comme pour la France, réglés pour un relief de quelques dizaines de mètres (`EXAG`, 2 par défaut).
- **L'eau** : calculée sur ce relief à 4 m. Le réseau de la BD TOPO est gravé de 2 m pour que l'eau suive les buses et les
  fossés de la ville ; les bâtiments de la BD TOPO sont des obstacles de 4 m, que l'eau contourne (comme
  `BATI=1 simulation/nantes/nm_talwegs.py` ; leurs emprises sont gardées dans `data/france/bati_nm_4m.npz`). L'eau venue d'ailleurs
  est reprise du modèle de la France à 100 m : chaque cellule de 100 m qui se déverse dans le cadre apporte sa surface
  drainée ; il est posé sur le lit le plus bas parmi ceux qui traversent le cadre, puis ajouté tout le long de l'aval (la
  Loire entre avec 111 600 km², la Sèvre, la Maine, l'Erdre, l'Acheneau…).
- **La bordure du cadre** est un mur, sauf là où l'eau en sort à l'échelle de la France : sans cela, une rivière presque
  plate comme l'Erdre ressortait par le nord, par où elle arrive. Et une sortie qui viderait bien plus d'eau que le modèle
  de la France n'en fait sortir à cet endroit (plus de dix fois, et plus de 5 km²) est murée à son tour, puis l'eau est
  recalculée : dans le cadre de la Sèvre, la Loire, dont le LiDAR voit l'eau à hauteur des quais, remontait sinon vers un
  marais de Basse-Goulaine. Les tracés sont lissés sur
  quelques cellules pour effacer l'escalier de la grille. Le calcul est gardé dans `data/france/zone_<ZONE>.npz`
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
  capitales grises, sur leur mairie (`geo.api.gouv.fr`, gardé dans `data/france/geo_api/`).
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
| texture | `ZONE=vertou FOND=data/nm/vue3d/vertou_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` | ≈ 8 s |
| données | `ZONE=vertou python cartes/lieux/vue3d_ville.py` → `data/nm/vue3d/vertou.npz` | ≈ 2 s |
| scène | dans Blender : `VILLE = dict(zone="vertou", sol=3.0, haut=2.0, racine="<dépôt>"); exec(open("<dépôt>/cartes/lieux/vue3d_ville.py").read())` | ≈ 1 s |
| rendu | EEVEE, 3000 × 2000, 64 échantillons | ≈ 7 s |
| brut A1 | la même scène en 4967 × 3508 (3508 × 4967 à la française) → `out/france/super_resolution/<zone>_3d_A1_brut_<l>x<h>.png`, à agrandir ×2 | ≈ 19 s |
| habillage | `HABILLE=1 ZONE=vertou [BRUT=<l'image agrandie>] python cartes/lieux/vue3d_ville.py` → `out/france/<zone>_3d_A1.png`, `.pdf`, `_apercu.jpg` | ≈ 5 s |

L'habillage pose sur le rendu (le brut, ou l'image agrandie) un encart papier : le titre, un chapeau chiffré (le couvert des
arbres à moins de 100 m de l'eau et plus loin, calculé par `prepare`), le détail des exagérations, la légende et les sources ;
le nord, et les noms des communes (à leur mairie, sinon au cœur de leur part du cadre) et des cours d'eau de la BD TOPO, le
long de leur tracé là où il est assez droit, sur le lit en eau pour les rivières larges. Il reprend la caméra de la scène
(`data/nm/vue3d/<zone>_camera.json`, écrit par Blender) : la scène doit avoir été construite avec les mêmes réglages que le rendu.

Deux autres cadres, en hauteur (3 × 4,2 km, `px=(2000, 3000)`) : `erdre_nantes`, l'Erdre dans Nantes, des Facultés à la
Jonelière (16 239 bâtiments, 20 932 arbres), et `erdre_chapelle`, l'Erdre large entre La Chapelle-sur-Erdre et Carquefou
(3 720 bâtiments, 19 124 arbres). Ce dernier sort du LiDAR de la grande vue : son modèle de surface se télécharge à part,
`python telechargement/download_mns.py erdre_chapelle` (2 tuiles, ≈ 18 Mo, 7 s).

Les cadres entiers des cartes à plat, `sevre` (19,2 × 13,4 km : de Nantes et Rezé à Monnières, 134 560 bâtiments, 324 005 arbres)
et `erdre` (13,6 × 19 km : de la Loire à la plaine de Mazerolles, 169 130 bâtiments, 367 394 arbres), sont vus de biais sans
perspective (caméra orthographique, `ortho`) : tout le cadre, à la même échelle partout, le papier autour. Leur relief est maillé
à 8 m, leur texture est la carte à plat à 900 ppp (`DPI=900`, 2 m par pixel), et arbres et bâtiments pâlissent hors du bassin
comme la carte (`FOND` écrit aussi `<fond>_bassin.png`). Leur LiDAR de surface : la grande vue, complétée par
`python telechargement/download_mns.py sevre_est` (≈ 60 Mo, 36 s) et `erdre_nord` (≈ 150 Mo, 1 min). Préparation ≈ 20 s (4,5 Go de
mémoire), scène ≈ 7 s, brut A1 ≈ 25 s.

L'Erdre en A2, dans le style de l'A1 (la carte à plat pâle, sans hameaux ni rivières tracées par-dessus) : la texture sans
`SOL3D` (`ZONE=erdre DPI=900 FOND=data/nm/vue3d/erdre_fond.png FOND_BATI="#e7e2d9" FOND_COURS=0`, elle remplace celle de l'A3, du
même nom), le rendu en 4961 × 7016, puis `HAMEAUX=0 HABILLE=1 FEUILLE=A2 ZONE=erdre` → `out/france/erdre_3d_A2.png`, `.pdf`.

La Sèvre en A2, de même : la texture pâle (`ZONE=sevre DPI=900 FOND=data/nm/vue3d/sevre_fond.png FOND_BATI="#e7e2d9" FOND_COURS=0`,
≈ 1 min ; celle de l'A3 est gardée en `sevre_fond_A3.png`, `.json`), le rendu en 7016 × 4961
(`Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "sevre", "px": [7016, 4961], "sortie": "out/france/super_resolution/sevre_3d_A2_brut_7016x4961.png"}'`),
puis `COURS=0 HAMEAUX=0 HABILLE=1 FEUILLE=A2 ZONE=sevre` → `out/france/sevre_3d_A2.png`, `.pdf`. `COURS=0` : les rivières gardent leur
nom, mais leurs tracés calculés sur le relief ne sont plus dessinés par-dessus la vue (ils brouillaient l'image) ; l'eau visible est
celle de la texture. L'A3 de la Sèvre se fait désormais de la même façon (le rendu en 4961 × 3508, `FEUILLE=A3`).

Chaque cadre se construit dans sa propre scène Blender (« vertou 3D », « erdre_nantes 3D »…), sans toucher aux autres. `FOND_BATI` éclaircit le bâti de
CoSIA sur la texture (serres et hangars des maraîchers, cours) : les vrais bâtiments sont en volume. Réglages de `VILLE` :
`sol`, `haut`, `houppier` (élargissement), `plongee`, `distance`, `nord`, `focale`, `azimut` et `hauteur_soleil`, `px`.

**En A3, avec l'occupation du sol.** `SOL3D=1` peint la texture aux couleurs vives de l'occupation du sol (cultures hachurées,
prairies, landes, coupes, zones humides, vignes), sans les bois ni les arbres : ceux du LiDAR sont en volume par-dessus.
`FOND` écrit avec elle sa légende (`<fond>.json`), que l'habillage reprend, et les cours d'eau de la carte à plat
(`<fond>_cours.npz` : segments, épaisseurs, couleurs ; `FOND_COURS=0` pour ne pas les garder). À Nantes aussi, le registre
parcellaire (`ZONE=nm python telechargement/donnees_lf.py rpg`, ≈ 9 Mo) sépare les prairies des cultures, que CoSIA confond ; ses
vignes (groupe 21), que CoSIA en 7 classes n'a pas, deviennent une classe à part. Puis le rendu, dans un Blender sans fenêtre
(`blender -b --factory-startup --python <script>` qui fixe `VILLE` puis lance le rendu de la scène), en 4961 × 3508
(3508 × 4961 à la française), et `HABILLE=1 FEUILLE=A3 ZONE=<zone>` : la mise en page de l'A1, ses textes grossis d'un quart.

| Cadre | Texture | Rendu |
|---|---|---|
| `erdre`, `sevre` | `ZONE=<zone> SOL3D=1 DPI=900 FOND=data/nm/vue3d/<zone>_fond.png FOND_BATI="#e7e2d9"` | relief ×3 |
| `quimper` (7,4 × 5,2 km : la ville et ses collines ; l'Odet et sa ria du bleu des rivières, comme sur la carte à plat) | `ZONE=quimper_ville SOL3D=1 DPI=300 FOND=data/quimper/vue3d/quimper_fond.png` | relief ×3 |
| `vernet` (10,6 × 7,5 km : le cadre de la carte A3) | `ZONE=vernet SOL3D=1 DPI=340 FOND=data/vernet_ville/vue3d/vernet_fond.png` | relief ×1,5 |

Leurs données : `ZONE=quimper_ville python telechargement/donnees_lf.py lidar batiments` (LiDAR à 2 m et bâtiments, ≈ 100 Mo) ; au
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
(`ZONE=<nm|quimper_ville|vernet_ville> python telechargement/donnees_lf.py lieux`, un nom et un point, < 1 Mo) : un point et leur
nom, posés après l'eau là où il reste de la place, les plus importants d'abord (`hameaux_max` : jusqu'à l'importance 6 au
Vernet, 5 à Quimper, 3 sur les grands cadres de Nantes). `renomme` garde au bourg le nom de la carte à plat (le
Vernet-la-Varenne, chef-lieu du Vernet-Chaméane) ; `hameaux` en ajoute ou en fait passer d'abord (Lozemond).

## Le Livradois-Forez (`zone.py`, `ZONE=lf`)
Le même rendu, sur tout le Parc naturel régional Livradois-Forez (3 238 km²), en vue de relief : une carte qui se lit à plat,
mais où la montagne a du volume.

| Étape | Commande | Durée |
|---|---|---|
| Données du parc (relief, CoSIA, BD TOPO, RPG, OpenStreetMap, communes, limite du parc) | `python telechargement/donnees_lf.py` | ≈ 12 min, 1,9 Go dans `data/lf/` |
| Relief ombré par Blender (facultatif) | `Blender -b --factory-startup --python cartes/lieux/relief_blender.py -- data/lf/mnt_5m.npy $PWD/data/lf/relief_blender.png 7087 9988` | ≈ 5 min sur la carte graphique |
| Carte A2 portrait, 1 : 185 000 | `ZONE=lf python cartes/lieux/zone.py` | ≈ 4 min la première fois (l'eau est gardée ensuite), puis ≈ 2 min |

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
| La vallée de la Dore, de sa source à l'Allier, A2 portrait, 1 : 150 000 | `ZONE=dore python cartes/lieux/zone.py` | ≈ 2 min la première fois, puis ≈ 1 min 15 |
| Le Vernet-la-Varenne, Lozemond, Sainte-Catherine et Saint-Germain-l'Herm, A3 paysage, 1 : 26 000 | `ZONE=vernet python cartes/lieux/zone.py` | ≈ 30 s la première fois, puis ≈ 15 s |
| Le parc ou la Dore en A1 : la mise en page de l'A2, rendue pour s'imprimer en A1 à 300 ppp (textes et traits agrandis d'autant, l'échelle écrite corrigée) | `FEUILLE=A1 ZONE=lf python cartes/lieux/zone.py` (ou `ZONE=dore`) | `out/france/<fichier>_A1.png` et `.pdf` |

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
  1 : 26 000, ≈ 35 s : `out/france/vernet_la_varenne_1001_A4.png`).
- `ARBRES=1` (ou `arbres` dans la zone) plante les forêts de petits arbres debout, dessinés en volume : une boule pour les
  feuillus, un cône à trois étages pour les résineux, éclairés du nord-ouest comme le relief, chacun avec son ombre couchée
  vers le sud-est. Chaque arbre figure un bout de forêt : à 1 : 185 000, un vrai arbre ferait 0,05 mm. Ils prennent la place
  du semis de points, sur une quinconce bousculée (`arbres_pas`, 1,75 point par défaut) : un arbre là où la forêt l'emporte
  d'après CoSIA, plus rares dans les bois clairs. Chacun prend la lumière de son versant, pâlit hors du parc ou du bassin, et se
  pose au pied de sa ligne dans la vue de biais, s'il n'est pas caché derrière une crête ; ils sont dessinés du nord au sud, les
  plus proches devant. Au parc, `STYLE=1001 ARBRES=1 ZONE=lf` : 272 499 arbres (151 111 feuillus, 121 388 résineux), ≈ 2 min,
  `out/france/livradois_forez_1001_arbres_A2.png` ; en A1, `FEUILLE=A1 STYLE=1001 ARBRES=1 ZONE=lf` (la mise en page de l'A2, arbres,
  traits et textes agrandis d'autant) → `livradois_forez_1001_arbres_A1.png`.
- `PHOTO=1` (ou `photo` dans la zone) met en fond l'image satellite de l'IGN (`data/lf/ortho_5m.jpg`, mosaïque SPOT 2025
  à 5 m), ses teintes ramenées à celles de la BD ORTHO et un peu éclaircies (`GAMMA_PHOTO`, 0,80), le relief ajouté à moitié.
  Pour que la photo garde la place, la carte s'allège : traits dès 10 km² drainés (`SEUIL_TRAIT`), noms des rivières qui
  drainent 80 km² (`NOM_MIN`), villes de 4 000 habitants (`COMMUNES_MIN`), grands lacs seulement, limite du parc sur une bande
  claire. Au parc, `STYLE=1001 PHOTO=1 ZONE=lf` : 44 rivières nommées, ≈ 2 min 30, `out/france/livradois_forez_1001_photo_A2.png`.
  À 600 ppp (`DPI=600`), le rendu demande plus de mémoire que la machine n'en a de libre : macOS agrandit son fichier
  d'échange jusqu'à remplir le disque. Il faut une dizaine de Go libres sur le disque.
- `PALE` (ou `pale` dans la zone) : combien la carte pâlit hors du parc ou du bassin (0,42 par défaut ; 0 au Livradois-Forez,
  que la limite du parc borde déjà).
- `nature` dans la zone (ou `NATURE=1`), réglé pour la Dore : bois, landes et zones humides plus soutenus et plus marqués
  (semis de points et tirets plus foncés), cultures et prairies pâlies. Les milieux naturels se lisent à la valeur et à la
  texture, pas seulement à la teinte.

### Les vues 3D en A1, en deux étapes
Les vues en 3D (`vue3d_lf.py` pour le parc et la Dore, `vue3d_lieu.py` pour le Vernet, qui lancent tous deux Blender sur `vue3d_blender.py`) se préparent en A1 en deux temps, pour
agrandir le rendu de Blender entre les deux, par exemple avec un outil de super-résolution :

| Étape | Commande | Sortie |
|---|---|---|
| 1. Le rendu brut de Blender, sans brume, eau ni noms | `FORMAT=A1 DPI=75 BRUT_SEUL=1 python cartes/lieux/vue3d_lf.py` | `out/france/super_resolution/<nom>_A1_brut_2483x1754.png`, à agrandir ×4 (`DPI=150` : 4 967 × 3 508, ×2) |
| 2. L'habillage, sur l'image agrandie | `FORMAT=A1 BRUT=<l'image agrandie> python cartes/lieux/vue3d_lf.py` | `out/france/<nom>_A1.png` et `.pdf`, 9 933 × 7 016 px (A1 paysage à 300 ppp) |

- `CADRE=dore` cadre le bassin de la Dore plutôt que le parc (son fond de carte : `ZONE=dore_cadre FOND=data/lf/vue3d/fond_carte_dore.png
  python cartes/lieux/zone.py`, le bassin en couleur sur tout le cadre du parc, l'eau reprise de celle du parc) ; la ligne de partage des
  eaux y est en pointillé, à la place de la limite du parc.
- `TEXTURE=photo` pose l'image satellite de l'IGN (mosaïque SPOT 2025 à 5 m, ramenée à 6,4 m pour la carte graphique) à la
  place du fond de la carte. Plus sombre et plus jaune que la BD ORTHO (luminosité médiane 0,22 contre 0,35), elle est ramenée à
  ses teintes, canal par canal, d'après les dalles de la BD ORTHO du Vernet ; hors du parc ou du bassin, elle est pâlie (`PALE_PHOTO`, 0,35).
- L'A1 reprend la mise en page de l'A2, agrandie : les textes et les traits grandissent avec la feuille. L'image agrandie est
  remise à la taille exacte de la page si besoin ; le ciel est là où aucun rayon ne touche le relief.
- Le Vernet : la même chose avec `vue3d_lieu.py` (`out/france/super_resolution/vernet_la_varenne_A1_brut_*.png`).

### Le parc entier en 3D, arbres et bâtiments du LiDAR, en A1 (`vue3d_ville.py`, `ZONE=parc`)
Tout le cadre du parc (74 × 104,3 km), vu de l'ouest, de biais et sans perspective (environ 1 : 128 000), en A1 à l'italienne : la
plaine de l'Allier devant, le Livradois et la vallée de la Dore au milieu, les monts du Forez au fond. Le nord est à gauche.

| Étape | Commande | Durée |
|---|---|---|
| LiDAR de surface à 5 m (ce qui dépasse du sol : arbres, bâtiments) | `python telechargement/donnees_lf.py mns` → `data/lf/sursol_5m.npy` (300 Mo) | ≈ 5 min |
| Le sol, à plat | `ZONE=lf SOL3D=1 DPI=600 FOND=data/lf/vue3d/parc_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` | ≈ 4 min 30 |
| Texture, arbres, bâtiments | `ZONE=parc python cartes/lieux/vue3d_ville.py` → `data/lf/vue3d/parc.npz`, `parc_fond_eau.png` | ≈ 1 min 15 |
| Rendu | Blender en arrière-plan, sans interface (plus sobre en mémoire) : `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "parc", "sol": 2.5, "haut": 1.6, "plongee": 58, "decale": 0.07, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 25, "soleil": 3.8, "ciel": 0.5, "houppier": 1.2, "pale": 0, "maille": 30, "passes": 24, "sortie": "out/france/super_resolution/parc_3d_A1_brut_9933x7016.png"}'` ; Cycles sur la carte graphique (Metal), 9 933 × 7 016 ; `"detail": [x, y, largeur, hauteur]` rend seulement un morceau à pleine taille, pour juger | ≈ 15 min |
| Habillage | `HABILLE=1 ZONE=parc FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/parc_3d_A1.png`, `.pdf`, `_apercu.jpg` | ≈ 2 min |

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
| Le sol, à plat | `ZONE=sauxillanges SOL3D=1 DPI=450 FOND=data/lf/vue3d/sauxillanges_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` (2,3 m par pixel) | ≈ 6 min |
| Texture, arbres, bâtiments | `ZONE=sauxillanges python cartes/lieux/vue3d_ville.py` | ≈ 45 s |
| Rendu | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "sauxillanges", "sol": 1.6, "haut": 1.1, "plongee": 50, "decale": 0.03, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 28, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 24, "sortie": "out/france/super_resolution/sauxillanges_3d_A1_brut_9933x7016.png"}'` | ≈ 10 min |
| Habillage | `HABILLE=1 ZONE=sauxillanges FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/sauxillanges_3d_A1.png`, `.pdf` | ≈ 1 min |

### Le Vernet-la-Varenne et ses hameaux, en 3D A1 (`vue3d_ville.py`, `ZONE=vernet_zoom`)
7,4 × 6,8 km autour du bourg, vu du sud, au 1 : 9 000 environ : le LiDAR à 5 m comme le parc (un arbre par carré de 10 m, le relief
maillé à 5 m), mais les contours des 2 227 bâtiments de la BD TOPO montés à leur hauteur (`bati`), et les noms de 68 hameaux
(`lieux_dits`, importance 5 au plus). Les cours d'eau dès 0,1 km² drainé, leur lit dégagé de 20 m ; le bourg nommé plus grand que
les hameaux (`bourgs_k`).

| Étape | Commande | Durée |
|---|---|---|
| Bâtiments et lieux-dits | `ZONE=vernet_zoom python telechargement/donnees_lf.py batiments lieux` → `data/vernet_zoom/` | quelques s |
| Le sol, à plat | `ZONE=vernet_zoom SOL3D=1 DPI=400 FOND=data/lf/vue3d/vernet_zoom_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` (0,8 m par pixel) | ≈ 1 min |
| Texture, arbres, bâtiments | `ZONE=vernet_zoom python cartes/lieux/vue3d_ville.py` | ≈ 20 s |
| Rendu | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "vernet_zoom", "sol": 1.3, "haut": 1.2, "plongee": 50, "decale": 0, "px": [9933, 7016], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 28, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 24, "sortie": "out/france/super_resolution/vernet_zoom_3d_A1_brut_9933x7016.png"}'` | ≈ 16 min |
| Habillage | `HABILLE=1 ZONE=vernet_zoom FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/vernet_zoom_3d_A1.png`, `.pdf` | ≈ 30 s |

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
| Relief, surface et CoSIA à 1 m | `ZONE=lozemond python telechargement/donnees_lf.py fin` → `data/lozemond/` (les autres couches : liens vers `data/lf`) | ≈ 15 s |
| Photographie aérienne | `ZONE=lozemond python telechargement/donnees_lf.py photo` → `data/lozemond/photo_0m30.png` (BD ORTHO, 30 cm) | ≈ 25 s |
| Nuage de points | les 9 dalles `LHD_FXX_0735_6485` à `0737_6487_PTS_LAMB93_IGN69.copc.laz` (1,5 Go) dans `data/lozemond/laz/`, d'après l'index `IGNF_LIDAR-HD_METADONNEE:metadata` (WFS de la Géoplateforme, champ `url_npl`) ; `pip install "laspy[lazrs]"` | ≈ 1 min |
| Le sol, à plat | `REFAIRE=1 ZONE=lozemond SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` (0,3 m par pixel) | ≈ 40 s |
| Texture, nuage, bâtiments | `ZONE=lozemond python cartes/lieux/vue3d_ville.py` → `data/lf/vue3d/lozemond.npz`, `lozemond_nuage.npz` | ≈ 1 min |
| Rendu A3 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond", "sol": 1.2, "haut": 1.0, "plongee": 45, "decale": 0, "px": [4961, 3508], "moteur": "CYCLES", "azimut": 135, "hauteur_soleil": 30, "soleil": 3.8, "ciel": 0.5, "pale": 0, "passes": 48, "sortie": "out/france/super_resolution/lozemond_3d_A3_brut_4961x3508.png"}'` (en A1 : `px` [9933, 7016], `passes` 32, ≈ 18 min) | ≈ 8 min |
| Habillage | `HABILLE=1 ZONE=lozemond FEUILLE=A3 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_3d_A3.png`, `.pdf` | ≈ 15 s |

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
| Texture : le sol peint et ses courbes | `VARIANTE=dessin ZONE=lozemond python cartes/lieux/vue3d_ville.py` → `data/lf/vue3d/lozemond_fond_dessin.png` | ≈ 5 s |
| Rendu A3 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "dessin", "passes": 48, "sortie": "out/france/super_resolution/lozemond_dessin_3d_A3_brut_4961x3508.png"}'` (les autres réglages viennent de la variante) | ≈ 10 min |
| Habillage | `VARIANTE=dessin HABILLE=1 ZONE=lozemond FEUILLE=A3 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_dessin_3d_A3.png`, `.pdf` | ≈ 1 min 30 |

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
| Texture | `VARIANTE=mixte ZONE=lozemond python cartes/lieux/vue3d_ville.py` → `data/lf/vue3d/lozemond_fond_mixte.png` | ≈ 6 s |
| Rendu A2 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "mixte", "passes": 40, "sortie": "out/france/super_resolution/lozemond_mixte_3d_A2_brut_7016x4961.png"}'` | ≈ 15 min |
| Habillage | `VARIANTE=mixte HABILLE=1 ZONE=lozemond FEUILLE=A2 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_mixte_3d_A2.png`, `.pdf` | ≈ 2 min |

**La variante « pâle » (`VARIANTE=pale`), en A1.** Comme l'Erdre et la Sèvre en A2 : le sol est la carte à plat, pâle (sans `SOL3D`,
ni ses cours d'eau : `FOND_COURS=0`), les arbres du nuage LiDAR en verts unis, sans la couleur de la photographie. Les ruisseaux
ne sont ni peints sur le relief (`cours_calque=None`) ni tracés par-dessus la vue (`traces=False`, l'équivalent de `COURS=0`) : le Cé
garde seulement son nom. La légende du sol est celle de la texture pâle (`lozemond_fond_pale.json`).

| Étape | Commande | Durée |
|---|---|---|
| Texture | `ZONE=lozemond DPI=300 FOND=data/lf/vue3d/lozemond_fond_pale.png FOND_BATI="#e7e2d9" FOND_COURS=0 python cartes/lieux/zone.py` | ≈ 35 s |
| Rendu A1 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "pale", "sortie": "out/france/super_resolution/lozemond_pale_3d_A1_brut_9933x7016.png"}'` (les réglages de l'A1 viennent de la variante) | ≈ 18 min |
| Habillage | `VARIANTE=pale HABILLE=1 ZONE=lozemond FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_pale_3d_A1.png`, `.pdf` | ≈ 1 min |

**La variante « maquette » (`VARIANTE=maquette`), en A1.** La variante pâle, mais les arbres et les maisons comme à l'Erdre : au lieu
du nuage de points, une boule par houppier repéré dans le LiDAR (un cône pour les résineux), à sa hauteur ; ces arbres, que la
préparation calcule toujours, sont gardés à part quand le nuage les remplace (`lozemond_houppiers.npz`, repris par `arbres_houppiers`).
Les maisons (contours de la BD TOPO, toits calés sur le LiDAR) sont grossies 1,5 fois autour de leur centre, en hauteur aussi
(`bati_grossi`, un réglage du rendu) ; leur pied descend un peu plus bas, pour la pente, et les arbres qu'elles couvrent s'effacent.
La texture est celle de la variante pâle.

| Étape | Commande | Durée |
|---|---|---|
| Arbres d'un par houppier | `ZONE=lozemond python cartes/lieux/vue3d_ville.py` (la préparation de l'A3) → `data/lf/vue3d/lozemond_houppiers.npz` | ≈ 1 min |
| Rendu A1 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond", "variante": "maquette", "sortie": "out/france/super_resolution/lozemond_maquette_3d_A1_brut_9933x7016.png"}'` | ≈ 8 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_maquette_3d_A1.png`, `.pdf` | ≈ 30 s |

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
| Relief, surface et CoSIA à 1 m | `ZONE=lozemond_grand python telechargement/donnees_lf.py fin` (les autres couches : liens vers `data/lf`) | ≈ 1 à 4 min |
| Le sol, à plat | `ZONE=lozemond_grand SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_grand_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` | ≈ 50 s |
| Données : arbres, bâtiments, toits | `ZONE=lozemond_grand python cartes/lieux/vue3d_ville.py` (83 millions de points, 777 bâtiments) | ≈ 5 min |
| Texture : courbes et eau peintes | `cp data/lf/vue3d/lozemond_grand_fond.png data/lf/vue3d/lozemond_grand_fond_eau.png`, puis `VARIANTE=maquette ZONE=lozemond_grand python cartes/lieux/vue3d_ville.py` → `data/lf/vue3d/lozemond_grand_fond_maquette.png` | ≈ 15 s |
| Rendu A1 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond_grand", "variante": "maquette", "sortie": "out/france/super_resolution/lozemond_grand_maquette_3d_A1_brut_9933x7016.png"}'` | ≈ 35 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond_grand FEUILLE=A1 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_grand_maquette_3d_A1.png`, `.pdf` | ≈ 4 min |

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
et la couleur de son toit sur la photo aérienne de l'IGN (`PHOTO_PAS=0.5 ZONE=lozemond_large python telechargement/donnees_lf.py photo`, au pas de
50 cm, lue pour les toits seulement : `photo_toits`). Les murs : la pierre du pays, le béton, la brique, le bois selon le cadastre, un
bardage gris clair pour une grange, sinon un crépi du blanc cassé au beige. Les toits : la photo dit seulement s'ils sont de tuiles ou
gris, et leur clarté (`toits_photo_classe`, le cadastre l'emportant) ; la teinte vient d'une palette propre (la terre cuite, l'ardoise,
la tôle), car la photo tire au violet. Le toit dépasse des murs de 8 % (`debord=0.08`), ce qui souligne la maison d'une ombre.
Street View n'est pas utilisable : ses conditions interdisent d'en tirer des données. Pour juger le dessin sans tout rendre : `"detail": [x, y, largeur, hauteur]`
dans les réglages de `vue3d_rendu.py` (un morceau de l'image à pleine taille, en 40 s).

| Étape | Commande | Durée |
|---|---|---|
| Relief, surface, CoSIA, bâtiments, lieux-dits | `ZONE=lozemond_large python telechargement/donnees_lf.py fin batiments lieux` | ≈ 30 s |
| Le sol, à plat | `ZONE=lozemond_large SOL3D=1 DPI=300 FOND=data/lf/vue3d/lozemond_large_fond.png FOND_BATI="#e7e2d9" python cartes/lieux/zone.py` | ≈ 1 min |
| Données : arbres, bâtiments, toits | `ZONE=lozemond_large python cartes/lieux/vue3d_ville.py` (252 millions de points, 1 409 bâtiments) | ≈ 10 min |
| Texture : courbes et eau peintes | `cp data/lf/vue3d/lozemond_large_fond.png data/lf/vue3d/lozemond_large_fond_eau.png`, puis `VARIANTE=maquette ZONE=lozemond_large python cartes/lieux/vue3d_ville.py` | ≈ 15 s |
| Rendu A2 | `Blender -b --factory-startup --python cartes/lieux/vue3d_rendu.py -- '{"zone": "lozemond_large", "variante": "maquette", "sortie": "out/france/super_resolution/lozemond_large_maquette_3d_A2_brut_7016x4961.png"}'` | ≈ 40 min |
| Habillage | `VARIANTE=maquette HABILLE=1 ZONE=lozemond_large FEUILLE=A2 python cartes/lieux/vue3d_ville.py` → `out/france/lozemond_large_maquette_3d_A2.png`, `.pdf` | ≈ 2 min |

## Quimper et le bassin de l'Odet (`zone.py`, `ZONE=quimper`)
Le rendu du Livradois-Forez sur tout le bassin de l'Odet, des Montagnes Noires à la mer à Bénodet, avec Douarnenez au
nord-ouest et Concarneau au sud-est : 54 × 37,6 km, A2 paysage au 1 : 94 000. Le relief est vu de biais, plus poussé qu'au parc
(`plan` 4 m vers le nord par mètre d'altitude, jusqu'à 12,6 mm sur la feuille), car les Montagnes Noires culminent vers 320 m.

| Étape | Commande | Durée |
|---|---|---|
| Données (relief, CoSIA, BD TOPO, RPG, OpenStreetMap, communes du Finistère) | `ZONE=quimper python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes` | ≈ 30 min (le serveur de l'IGN a ses lenteurs ; une reprise ne refait que les tuiles qui manquent), 489 Mo dans `data/quimper/` |
| Carte A2 paysage, rendu du parc | `ZONE=quimper python cartes/lieux/zone.py` | ≈ 80 s (7,9 Go de mémoire) |
| Variante « 1001 cours d'eau », à plat, milieux naturels | `STYLE=1001 NATURE=1 PLAN=0 ZONE=quimper python cartes/lieux/zone.py` | ≈ 65 s |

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
  Sorties : `out/france/quimper_A2.png` et `.pdf`, et pour la variante `quimper_1001_A2.png`.
- **En 3D, la carte entière** (`vue3d_ville.py`, cadre `odet`, A2 paysage) : le même cadre vu du sud, de biais et sans
  perspective, le relief grossi 5 fois (au 1 : 94 000, moins, il ne se lit plus). Pas de LiDAR de surface sur 2 000 km² : les
  arbres sont posés d'après CoSIA (`arbres="sol"`), un par carré de bois d'environ 40 m, sur la quinconce bousculée du semis de
  la carte à plat, en cône parmi les conifères. Les bâtiments de la BD TOPO sont élargis de 3 m (`bati_marge`), sinon une maison
  ferait moins d'un pixel ; toits d'ardoise, murs blancs. Dans la texture, la mer, la ria et les plans d'eau prennent le bleu
  des rivières tracées par-dessus (`mer_bleue`) ; rien ne pâlit hors du bassin.

  | Étape | Commande | Durée |
  |---|---|---|
  | Bâtiments du cadre (262 192, 160 Mo) | `ZONE=quimper python telechargement/donnees_lf.py batiments` | ≈ 4 min |
  | Texture | `ZONE=quimper SOL3D=1 DPI=450 FOND=data/quimper/vue3d/odet_fond.png python cartes/lieux/zone.py` | ≈ 3 min |
  | Données de la scène (227 861 bâtiments, 218 555 arbres) | `ZONE=odet python cartes/lieux/vue3d_ville.py` | ≈ 20 s |
  | Rendu, Blender sans fenêtre | `VILLE = dict(zone="odet", sol=5.0, haut=2.5, px=(7016, 4961), racine="<dépôt>")` | |
  | Habillage | `HABILLE=1 FEUILLE=A2 ZONE=odet python cartes/lieux/vue3d_ville.py` (la mise en page de l'A1, réduite) | |

  Sorties : `out/france/odet_3d_A2.png` et `.pdf`.

## La Bretagne en A1 (`zone.py`, `ZONE=bretagne`)
Le rendu du Finistère sud sur toute la péninsule : 316 × 220 km, d'Ouessant à Fougères, de Belle-Île aux Sept-Îles, au 1 : 389 000 en A1.
Relief et CoSIA au pas de 20 m (`pas` du cadre dans `donnees_lf.py`), l'eau au pas de 40 m ; les géométries des services WFS sont
simplifiées au quart du pas. Les fonds marins sont ceux du cadre (`fonds` : EMODnet à pleine résolution, au pas de 50 m, sans trou).
Les requêtes Overpass sont découpées en 4 × 4 morceaux. Ruisseaux dès 1 km², noms des rivières dès 40 km², communes dès 3 000 habitants.

| Étape | Commande | Durée |
|---|---|---|
| Données | `ZONE=bretagne python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes fonds` | ≈ 1 h 30 (1,23 million de parcelles du RPG ; Overpass souvent surchargé) |
| Carte A1 | `ZONE=bretagne FEUILLE=A1 python cartes/lieux/zone.py` → `out/france/bretagne_A1.png`, `.pdf` | ≈ 6 min (7,8 Go de mémoire) |

## Sources
Relief : IGN, RGE ALTI® ; Copernicus DEM GLO-90 pour les pays voisins. Fonds marins : EMODnet Bathymetry. Occupation du sol : ESA WorldCover 2021 (CC BY 4.0).
Noms : IGN, BD TOPO® ; pour les cartes de Nantes Métropole, de la Sèvre et de l'Erdre, complétés par OpenStreetMap
(© les contributeurs d'OpenStreetMap, ODbL). Mer et lacs : Natural Earth. Apports suisses : OFEV.
