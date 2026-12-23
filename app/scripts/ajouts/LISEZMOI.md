# Les chantiers d'ajouts du jumeau

Un chantier ajoute à la maquette une famille d'objets (mobilier, détails des quais, figurants…). Il tient en **trois fichiers à lui**, et ne touche à aucun autre :

| Fichier | Rôle |
|---|---|
| `app/scripts/ajouts/<nom>.py` | lit les relevés, pose chaque objet sur le sol du LiDAR, écrit les données |
| `app/site/jumeau/couches/ajouts/<nom>.json` | les données lues par la page (écrit par le script, compact) |
| `app/site/jumeau/ajouts/<nom>.js` | le dessin et la fiche au clic |

Le chantier modèle est `drapeaux` (les trois fichiers font trente lignes) : le lire d'abord.

## Le script (`<nom>.py`)

    .venv/bin/python -I app/scripts/ajouts/<nom>.py

Il commence par `import sys; sys.path.insert(0, "app/scripts/ajouts"); from commun import *` et se sert de `commun.py` :
`xy(lon, lat)`, `carre(x, y)` (None hors des carrés livrés : ne rien y dessiner), `sol(x, y)` (altitude NGF), `dessus(x, y)`,
`osm(fichier, cle=valeur)`, `trace(e)`, `place(e)`, `ferme(e)`, `nuage(carré)` (points LiDAR hors sol), `haut(x, y, r)` (hauteur vue au LiDAR),
`photo(carré, x, y)` (teinte de la photo aérienne), `batiments()`, `dans_bati(x, y, marge)`, `ecrit(nom, données, note)`.

Repère : x vers l'est, y vers le nord, en mètres depuis le centre de la page ; altitudes en mètres NGF.
Relevés OpenStreetMap déjà sur le disque, dans `data/jumeau/brut/mobilier/` : `osm.json`, `osm_vie.json`, `osm_lieux.json`, `osm_plat.json`, `osm_clos.json`, `osm_haut.json`, `osm_parcs.json`, `osm_ajouts.json` (liste `AJOUTS` de `telechargement/mobilier.py`).
**Aucun téléchargement de plus** sans le demander : le script travaille avec ce qui est là.

Règles :
- Chaque objet est **à sa vraie place**. Une dimension se mesure (LiDAR, étiquette d'OpenStreetMap) ; sinon elle est supposée, et le fichier le dit objet par objet (un code de source, comme `s` dans `drapeaux`).
- Écarter ce qui est hors des carrés livrés, à l'intérieur (`indoor`, `level` ≠ 0, `location=underground`), dans un bâtiment, en double, ou déjà dessiné ailleurs (voir `NAT` dans `app/scripts/jumeau_mobilier.py` et les étapes de `app/scripts/jumeau_objets.py`).
- Le script imprime un bilan : combien d'objets, combien écartés et pourquoi, combien mesurés ou supposés.
- Fichier compact : tableaux de nombres arrondis (0,1 m ; 0,01 m pour l'altitude), pas de clés longues répétées. Moins de 300 Ko.

## Le dessin (`<nom>.js`)

Le module **n'importe rien**. Il exporte deux fonctions :

    export function dessine(T, d, F) { … }      // d : le contenu du fichier de données ; F : les formes de formes.js
    export function fiche(q, F) { return {titre, lignes: [["Hauteur", "3 m"], …], note}; }

- Un objet : `T.debut(q, x, altitude, -y, cap)` puis des `T.pose(forme, couleur, x, y, z, rx, ry, rz)` puis `T.fin()`. `q` est ce que `fiche` recevra au clic.
  Dans la scène, x est l'est, y l'altitude, z le sud : on passe donc **`-y`** en troisième place. Dans le repère de l'objet, x est vers l'avant (tourné de `cap` autour de la verticale), y vers le haut, z vers la droite.
- Formes de `F` : `B(l, h, p)` boîte, `Y(rayon_bas, h, n, rayon_haut)` cylindre, `S(r, n)` sphère, `prisme(contour [[x, z]…], y0, y1)`, `debout`, `assise` (silhouettes), `socle`, `robe`, `bras`, les teintes `ACIER`, `PIERRE`, `BOIS`, `BRONZE`, `GRANIT`, `NOIR`…, `ton(r, v, b)` (d'une couleur 0–255 à une teinte linéaire), `fmt(v, décimales)`, `THREE`.
  Les couleurs sont des triplets **linéaires** entre 0 et 1 : un gris moyen vaut `[.2, .2, .2]`, un blanc `[.8, .8, .8]`.
- Léger : des boîtes et des cylindres à 5 ou 6 pans. **Moins de 80 000 triangles** pour tout le chantier (`essai.mjs` le vérifie).
- La fiche dit, en français simple, ce qui est mesuré et ce qui est supposé ou imaginé, et cite la source (« © les contributeurs d'OpenStreetMap, ODbL », « LiDAR HD de l'IGN »). Une ligne dont la valeur est `null` n'est pas affichée.
- En option : `export const HEURES = [7, 22];` n'affiche le chantier qu'entre ces heures ; `export const NAPPE = 0;` le fait flotter sur la Loire (1 : la Sèvre) : les altitudes se comptent alors depuis la surface de l'eau, qui monte et descend avec la marée.
- `sol()` donne le sol **sous** les ponts : ne rien poser sur un tracé étiqueté `bridge`, `tunnel` ou `layer` ≠ 0.
- Pas de lettrage, pas d'enseigne, pas de marque, pas de visage. Ce qui est imaginé (un figurant, une forme type) est dit dans la fiche.

## Essayer, sans navigateur

    node app/scripts/ajouts/essai.mjs <nom>                               # objets, triangles, défauts ; doit finir par « aucun défaut »
    .venv/bin/python -I app/scripts/ajouts/vue.py <nom> x y rayon [azimut] [hauteur]      # image data/jumeau/objets/ajouts/<nom>_vue.png, à regarder

Regarder au moins une image par genre d'objet dessiné (rayon de 8 à 40 m pour voir la forme), et corriger ce qui cloche : objet enterré ou en l'air, couché, démesuré, mal tourné.
La page elle-même (branchement dans `ajouts/liste.js`, essai dans le navigateur, mise en ligne) est faite à part : un chantier n'y touche pas.
