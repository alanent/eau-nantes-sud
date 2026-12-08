# L'eau qui coule en France

Carte éducative : le chemin de l'eau de pluie sur tout le relief de la France, calculé au pas de 100 m, avec le nom des
cours d'eau écrit dans leur tracé, sur un fond d'occupation du sol et de relief ombré.

| Étape | Commande | Durée (Mac M4, 16 Go) |
|---|---|---|
| Relief IGN (WMS-R, 9 dalles) | `RES=100 python france/relief.py` | ≈ 4 min |
| Écoulements (cuvettes, D8, surfaces drainées) | `RES=100 python france/ecoulements.py` | ≈ 1 min, 3 Go |
| Noms et fragments de tracé (BD TOPO : importance 1 à 4, et ruisseaux nommés de plus de 10 km) | `python france/cours_ign.py` | ≈ 20 min, 450 Mo |
| Noms accrochés au réseau calculé (8 400 tracés) | `RES=100 python france/noms.py` | ≈ 75 s |
| Occupation du sol (ESA WorldCover 2021, lue à distance) | `python france/occupation.py` | ≈ 5 min |
| Relief des pays voisins (Copernicus GLO-90, lu à distance) | `python france/relief_voisins.py` | ≈ 90 s |
| Fonds marins (EMODnet Bathymetry, service WCS) | `python france/fonds_marins.py` | ≈ 45 s |
| **Carte aux formats A3, A2, A1** | `FORMAT=A3 python france/carte.py` | ≈ 1 min 30 à 2 min 15, 8 Go |
| Affiche carrée de 100 cm (première version, sans occupation du sol) | `RES=100 SEUIL=1 LARG=100 DPI=300 python france/affiche.py` | ≈ 2 min 20, 6,3 Go |

Les données téléchargées et calculées (`france/data/`, environ 1,9 Go) ne sont pas versionnées, pas plus que les cartes produites
(`france/out/`). Le nom français des lacs (`france/data/lacs_noms.json`) est relevé par `affiche.py` : la lancer une fois avant `carte.py`.

## La carte aux formats A (`carte.py`)

Même mise en page en portrait pour les trois formats : le titre, la carte, puis une légende en quatre colonnes (comment lire,
les noms et les grands bassins, l'occupation du sol, un carton « vers quelle mer »). Les lettres gardent à peu près la même
taille sur le papier quel que soit le format. Ce qui change, c'est le contenu : plus la feuille est grande, plus le réseau
est fin et plus il y a de noms.

| Format | Échelle | Résolution | Un trait dès | Cours d'eau nommés | Villes | Plus petit nom |
|---|---|---|---|---|---|---|
| A3 | 1 : 4 160 000 | 600 ppp | 12 km² | ≈ 240 | 43 | 4,7 pt |
| A2 | 1 : 2 920 000 | 450 ppp | 6 km² | ≈ 390 | 112 | 5,1 pt |
| A1 | 1 : 2 060 000 | 400 ppp | 3 km² | ≈ 640 | 112 | 5,6 pt |

Sorties dans `france/out/` : `france_<FORMAT>.png` et `.pdf` (page exacte, à donner à l'imprimeur), un aperçu, des détails à
taille réelle, et `essai_A4_<FORMAT>.pdf`. Cette feuille d'essai tient sur une page A4 : elle montre un extrait de la carte
à sa taille réelle. On l'imprime à 100 % (le trait de contrôle doit mesurer 10 cm) pour juger de la lisibilité avant de
choisir le format du tirage.

Variables : `DPI`, `SEUIL` (km² à partir desquels un trait commence), `RUBAN_MIN` (km² à partir desquels le nom s'écrit en
blanc dans un ruban), `INCLINE` (0 par défaut : vue verticale ; 35 : la France est basculée de 35° et vue depuis le sud, le
relief se dresse et cache ce qui coule derrière lui), `EXAG` (relief grossi dans la vue inclinée, 7 par défaut), `FUITE`
(rétrécissement du bord nord par la perspective, 0,12 par défaut), `SUFFIXE` (ajouté au nom des fichiers), `SUIVI` (noms dont
on veut connaître les refus de placement, séparés par des virgules). La vue inclinée est un essai : sa légende passe en trois
colonnes avec un grand carton « vers quelle mer ».

## Ce que montre la carte
- **Les traits** : chaque cellule de 100 m qui draine plus de `SEUIL` km² est reliée à sa voisine la plus basse. L'épaisseur
  suit une puissance du bassin versant, du filet de 0,2 point au fleuve de 3 à 5 points.
- **Les noms** : la couche « cours d'eau » de la BD TOPO ne garde que des fragments de tracé (98 km sur les 1 000 de la Loire).
  On s'en sert comme de jalons : on part du plus éloigné de l'embouchure et on suit l'eau calculée jusqu'au plus aval, puis on
  prolonge jusqu'à la mer tant que l'eau n'a pas d'autre nom (estuaires). Le nom s'écrit lettre à lettre le long de ce tracé.
  Au-dessus de `RUBAN_MIN`, le lit s'élargit en ruban bleu et le nom s'y inscrit en blanc. En dessous, il est écrit en bleu
  foncé à la place du trait. La taille suit le bassin versant, avec des seuils à 20 000, 5 000 et 1 000 km². L'« importance »
  de la BD TOPO n'est pas utilisée, car elle est trop inégale. Les canaux et les bras secondaires sont écartés. La Têt et le
  haut Doubs, que la BD TOPO ne permet pas d'accrocher, sont ajoutés à la main dans `noms.py`.
- **Le fond** : la part de chaque milieu dans chaque cellule (forêts, landes, prairies, cultures, bâti, roches, neiges, eau,
  marais) donne la teinte. Les forêts, les landes et les marais portent en plus une texture, et le bâti est le plus sombre :
  la carte se lit par la valeur et la texture autant que par la couleur. Le relief ombré multiplie ces teintes. Les pays
  voisins ne montrent que leur relief, en clair.
- **Le sens de l'écoulement** : de petites flèches pointent vers l'aval sur les grands cours d'eau ; un pointillé suit les lignes
  de partage des eaux entre deux mers ; devant chaque embouchure, l'eau douce s'étale en panache clair, d'autant plus large que
  le fleuve est grand.
- **La mer** : le bleu fonce avec la profondeur (EMODnet), et les fonds sont ombrés comme la terre, grossis 2,5 fois.
- **Les ombres portées** : un soleil de nord-ouest, à 40° au-dessus de l'horizon, et un relief grossi 1,9 fois pour l'ombre :
  les montagnes portent leur ombre sur les vallées (`OMBRES`, 0,26 par défaut ; 0 pour les retirer).
- **Le carton « vers quelle mer »** : chaque cellule est rattachée à l'exutoire où son eau quitte le pays, et chaque exutoire
  à une mer d'après sa position sur le tour de la France.
- **Mer et lacs** : Natural Earth. Le nom des lacs vient de la BD TOPO.

## Limites connues
- Le relief de l'IGN s'arrête aux frontières. L'eau venue de Suisse est ajoutée d'après les surfaces officielles de l'OFEV :
  Rhin à Bâle 35 900 km², Rhône à Chancy 10 300 km². Les autres apports étrangers (Val d'Aran pour la Garonne, ruisseaux belges)
  sont négligés. Les surfaces du tableau des grands bassins sont donc calculées, à quelques pour cent des valeurs officielles.
- Dans les grandes plaines et les marais (Landes, Marais poitevin, Marais breton), la descente D8 sur un relief presque plat
  trace des lignes parallèles un peu raides.
- Les longueurs mesurées sur la grille sont plus courtes que les vraies : la Loire fait 902 km sur la grille contre 1 006 km
  en réalité, car les petits méandres sont coupés.
- Un nom ne s'écrit que si le cours d'eau est assez long et assez droit pour lui à l'échelle de la carte : à l'A3, il faut
  environ 40 km.

## Sources
Relief : IGN, RGE ALTI® ; Copernicus DEM GLO-90 pour les pays voisins. Fonds marins : EMODnet Bathymetry. Occupation du sol : ESA WorldCover 2021 (CC BY 4.0).
Noms : IGN, BD TOPO®. Mer et lacs : Natural Earth. Apports suisses : OFEV.
