# Modèle d'inondation de Nantes Sud-Loire : méthode, scénarios, limites

Ce document décrit la chaîne de simulation des crues : la grille, le modèle 2D, le modèle 1D de l'estuaire, les scénarios s1 à s7 et la production des films.
C'est un **outil de scénario** : les résultats donnent des ordres de grandeur pour comprendre le territoire. Ils ne remplacent pas les PPRI (Loire aval, Sèvre nantaise), qui restent la référence réglementaire.

---

## 1. Chaîne de traitement

```
telechargement/download*.py ─► data/                     (LiDAR HD IGN, BD TOPO, CoSIA, OCS 2022)
simulation/nantes/inondation_prep.py ─► data/crues/grille.npz           grille 10 m (passée à 20 m avec --dx20)
simulation/nantes/download_estuaire.py ─► data/estuaire/*.csv           marée mesurée à Nantes et Mauves, débit à Montjean (Hub'Eau)
simulation/nantes/estuaire_1d.py calage ─► data/estuaire/calage.json     modèle 1D Saint-Nazaire → Ancenis, calé
simulation/nantes/estuaire_1d.py table  ─► data/estuaire/transfert_mer.json   effet d'une mer +1 m à Nantes selon le débit
simulation/nantes/estuaire_1d.py figure ─► out/estuaire_mer_plus_1m.png
simulation/nantes/inondation.py <sc> --dx20 ─► data/crues/sim_<sc>_20.npz   hauteurs d'eau (cm) + séries des forçages
cartes/nantes/inondation_rendu.py <sc> carte ─► out/inondation_<sc>_20.png   carte des hauteurs maximales
cartes/nantes/inondation_film.py <sc> ─► out/film_*.mp4               film plein cadre de Nantes Sud-Loire
```

Pour tout relancer (environnement Python dans `.venv`, voir § 7) :

```bash
.venv/bin/python simulation/nantes/inondation_prep.py
.venv/bin/python simulation/nantes/download_estuaire.py
.venv/bin/python simulation/nantes/estuaire_1d.py calage
.venv/bin/python simulation/nantes/estuaire_1d.py table
.venv/bin/python simulation/nantes/inondation.py s7 --dx20
.venv/bin/python cartes/nantes/inondation_film.py s7
```

Durées de calcul sur un Mac récent, en maille 20 m :
- scénario de 5 jours : environ 10 min ;
- scénario de 40 jours : 1 h 10 (s5) à 4 h 30 (s6, s7). Plus il y a de cellules mouillées, plus c'est long.

---

## 2. Grille (`inondation_prep.py`)

| Champ | Contenu | Source |
|---|---|---|
| `z` | terrain, m NGF-IGN69 | MNT LiDAR HD IGN 2 m, moyenné à 10 m |
| `loire` | cellules de la Loire : niveau imposé | BD TOPO surfaces hydrographiques |
| `sevre` | cellules d'entrée de la Sèvre : débit imposé | limite est du domaine |
| `imp` | part imperméable (bâti + voirie) | CoSIA IGN |
| `bati` | part bâtie, qui freine l'écoulement | CoSIA IGN |
| `vertou`, `anne` | cellules des stations Vigicrues (Vertou, Nantes-Anne de Bretagne) | Hub'Eau |

Emprise : X 344 000–366 000, Y 6 677 000–6 692 000 (Lambert-93). Les films sont cadrés sur 346 000–362 000 × 6 678 400–6 689 600.

---

## 3. Modèle 2D (`inondation.py`)

**Équations.** Eaux peu profondes 2D sans terme d'advection, schéma « inertiel local » (Bates et al. 2010 ; de Almeida et al. 2012), celui de LISFLOOD-FP.
- Le frottement de Manning est semi-implicite. Le débit est bridé au régime critique.
- Le pas de temps suit la condition CFL (0,7 · dx / √(g·h)).
- Le calcul est compilé avec numba et parallélisé.

**Rugosité.** n = 0,035 + 0,10 × part bâtie : de 0,035 dans les prairies à environ 0,135 en ville dense.

**Forçages.**

1. **Loire.** Niveau imposé sur les cellules du fleuve :
   ```
   niveau(t) = crue(t) + a(t)·marée(t) + surcote(t) [+ hausse de la mer]
   ```
   - `marée` : marée **mesurée** à Nantes, pont Anne de Bretagne (Hub'Eau M800001010, zéro à −3,21 m NGF), centrée sur sa moyenne. La plus forte pleine mer du mois est calée sur le pic du scénario. Sur 40 jours, le mois mesuré est répété (cycle lunaire de 29,53 j).
   - `a(t)` : amortissement de la marée, d'autant plus fort que la crue est forte. Une Loire en crue « écrase » la marée.
   - `crue(t)` : hydrogramme lisse, défini par un niveau de base (`loire_moy`), un pic (`loire_pic`), une durée de montée et une durée de descente.
   - `surcote(t)` : bosse de 36 h centrée sur la tempête.
   - pente de la ligne d'eau : 0,015 à 0,05 m/km, plus haute vers l'amont.
2. **Sèvre Nantaise.** Débit injecté sur la limite est.
   - Scénarios de 5 jours : une bosse.
   - Scénarios de 40 jours : la pluie convoluée par deux réponses. La première est rapide, avec un pic vers 1,5 j (ruissellement). La seconde est lente, avec une constante de 10 j (nappes et drainage). Le résultat est normalisé au débit de pointe du scénario.
3. **Pluie.** Uniforme sur le domaine, avec deux averses par jour, vers 7 h et 17 h, sur un fond continu. Le cumul de chaque jour est respecté.
4. **Pertes.**
   - Infiltration sur la part perméable : 12 mm/h sur sol sec, puis 1 mm/h une fois saturé, avec une réserve de 60 mm.
   - Réseau pluvial : 10 mm/h sur la part imperméable. Il se coupe quand la Loire dépasse 3,5 à 5,5 m NGF, car les exutoires sont alors noyés.
5. **Sorties.** Les bords du domaine hors Loire et Sèvre laissent partir l'eau, vers le lac de Grand-Lieu par exemple.

**Sorties.** `data/crues/sim_<sc>_20.npz` contient :
- les hauteurs d'eau, une image toutes les heures, ou toutes les 3 h pour les scénarios de 40 jours ;
- `hmax`, `tmax` ;
- les séries `t, Loire, Vertou, Q Sèvre, pluie, surface inondée`.

**Limites.**
- Le lit de la Loire n'a pas de bathymétrie : il est remplacé par le niveau imposé.
- Les digues, buses, clapets et le réseau pluvial ne sont pas décrits en détail.
- La pluie est uniforme sur tout le domaine.
- La maille de 20 m ne voit ni les murets ni les seuils de porte.
- Le modèle n'est pas calé sur une crue observée. Il est seulement vérifié sur la cote de la Sèvre à Vertou en régime permanent (scénario `cal`).

---

## 4. Modèle 1D de l'estuaire et hausse du niveau marin (`estuaire_1d.py`)

### Pourquoi ce modèle

Le modèle 2D commence à Nantes : il ne « voit » pas la mer. Ajouter +1 m partout (ce que fait le scénario s4) suppose que la hausse de la mer arrive entière à Nantes, quel que soit le débit du fleuve. Ce n'est vrai que lorsque la Loire est basse.

Pendant une crue, le niveau à Nantes dépend surtout du fleuve, et la marée n'y pèse plus que partiellement. Le modèle 1D sert à estimer ce report de la mer jusqu'à Nantes.

### Comment il marche

- **Domaine.** De Saint-Nazaire (km 0) à Ancenis (km 95), mailles de 500 m. Nantes est au km 56, Mauves au km 68.
- **Équations.** Saint-Venant 1D sans advection, schéma inertiel local comme en 2D. Les flux sont pondérés à θ = 0,7, comme chez de Almeida et al. (2012) : sans cette pondération, le schéma oscille en eau profonde.
- **Géométrie schématique.**
  - Lit rectangulaire de 3 000 m de large à l'embouchure, 300 m à Nantes, 450 m à Ancenis.
  - Fond à −12 m NGF à l'embouchure, −5 m à Nantes, +2,5 m à Ancenis.
  - Au-dessus des berges, une largeur de stockage figure les vasières, prairies et marais.
- **Aval (Saint-Nazaire).** La marée est reconstituée à partir de 7 ondes (M2, S2, N2, K2, K1, O1, M4), avec des amplitudes approchées : marnage d'environ 5,2 m en vives-eaux et 2 m en mortes-eaux. Niveau moyen +0,35 m NGF, plus la hausse de la mer et l'éventuelle surcote.
- **Amont (Ancenis).** Débit de la Loire.

### Calage

Le calage utilise les mesures Hub'Eau du dernier mois (novembre–décembre 2026), avec une Loire à environ 515 m³/s à Montjean. Deux paramètres ont été balayés : le Manning n et un relèvement du fond en amont de Nantes, qui représente les seuils et bancs qui amortissent la marée vers Mauves.

| | Simulé | Mesuré |
|---|---|---|
| Nantes, marnage de vives-eaux | 5,36 m | 5,44 m |
| Nantes, marnage de mortes-eaux | 2,28 m | 2,94 m |
| Nantes, niveau moyen | 0,66 m NGF | 0,99 m NGF |
| Mauves, marnage de vives-eaux | 2,56 m | 2,25 m |
| Mauves, niveau moyen | 1,77 m NGF | 2,12 m NGF |

Valeurs retenues : n = 0,023, fond relevé de 1 m en amont de Nantes.

Le biais d'environ 0,3 m sur le niveau moyen est corrigé quand le modèle 2D lit la table.

**Ce qui n'est pas calé.** Les niveaux de crue absolus. La géométrie est trop schématique pour reproduire la cote de 1910 à partir du débit de 1910. C'est pourquoi on ne garde du 1D que les **différences** entre mer actuelle et mer +1 m.

### Résultat : ce qui arrive à Nantes d'une mer +1 m à Saint-Nazaire

| Débit de la Loire | Niveau moyen | Pleine mer de vives-eaux | Basse mer | Marnage |
|---|---|---|---|---|
| 300 m³/s | +1,01 m | +0,95 m | +0,93 m | ×1,00 |
| 1 000 m³/s | +0,91 m | +0,90 m | +0,63 m | ×1,05 |
| 2 000 m³/s | +0,76 m | +0,78 m | +0,39 m | ×1,09 |
| 4 500 m³/s | +0,49 m | +0,78 m | +0,22 m | ×1,23 |
| 6 000 m³/s | +0,39 m | +0,79 m | +0,18 m | ×1,38 |
| 10 000 m³/s | +0,24 m | +0,49 m | +0,12 m | ×1,44 |

**Lecture.**
- **Loire basse.** La hausse de la mer remonte presque entière jusqu'à Nantes. Le marnage grandit un peu, parce qu'un chenal plus profond freine moins l'onde de marée.
- **Loire en crue.** C'est le fleuve qui fixe le niveau à basse mer. La mer pèse surtout à pleine mer : la crue « respire » plus fort au rythme de la marée.

La figure `out/estuaire_mer_plus_1m.png` résume ces résultats.

### Comment s7 utilise la table

Dans `inondation.py`, `report_mer(crue, marée)` ajoute au niveau de la Loire du scénario s6 une hausse qui dépend de deux choses :
- **le débit**, lu par l'intermédiaire du niveau de crue `crue(t)`, recalé sur le niveau moyen observé ;
- **la phase de la marée** : à pleine mer on ajoute `d_pm`, à basse mer `d_bm`, entre les deux on interpole depuis `d_moy`.

Résultat :
- **Loire basse** (début et fin des 40 jours) : pleines mers environ +0,75 m, basses mers environ +0,45 m.
- **Pic de crue** : pleines mers environ +0,5 m, basses mers environ +0,15 m.

### Limites du 1D

- La géométrie est schématique, sans bras secondaires ni vasières décrites.
- Les ondes de marée sont approchées : ce ne sont pas les constantes officielles du SHOM.
- Le modèle ne tient compte ni de l'évolution morphologique du lit (envasement, dragages) ni de la modification de la marée sur le plateau continental en 2100.

Pour aller plus loin, il faudrait :
- la bathymétrie du Grand Port Maritime ;
- les marégraphes de l'estuaire (Saint-Nazaire, Paimbœuf, Cordemais, Le Pellerin), qui ne sont pas sur Hub'Eau en temps réel ;
- un modèle 1D ou 2D de référence comme TELEMAC (les études du GIP Loire Estuaire).

---

## 5. Scénarios

| | Durée | Loire à Nantes (pic) | Sèvre (pic) | Pluie | Mer / surcote | Référence |
|---|---|---|---|---|---|---|
| s1 | 5 j | 0,9 m + grande marée | 80 m³/s | 70 mm | surcote 0,8 m | grande marée de tempête |
| s2 | 5 j | 3,2 m | 320 m³/s | 150 mm | surcote 0,3 m | pluies d'hiver |
| s3 | 5 j | ~7,2 m | 480 m³/s | 180 mm | surcote 0,4 m | crue de décembre 1910 |
| s4 | 5 j | ~9 m | 700 m³/s | 250 mm | mer +1 m (constante), surcote 1,5 m | 1910 + GIEC 2100 + tempête type Xynthia |
| s5 | 40 j | 7,2 m (jour 31) | 520 m³/s | 535 mm (×4,3 la normale) | surcote 0,5 m (j 27) | hiver très pluvieux |
| s6 | 40 j | ~9 m (jour 30) | 2 500 m³/s | 5 405 mm, jour record 1 000 mm | surcote 0,6 m (j 24) | mousson de Cherrapunji / Mawsynram, juin 2022 |
| s7 | 40 j | s6 + report 1D | 2 500 m³/s | identique à s6 | mer +1 m, transmise par le modèle 1D | s6 en 2100 |

Repères pour s6 :
- Mawsynram a reçu 1 003,6 mm en 24 h le 17 juin 2022 (IMD).
- Cherrapunji a reçu 4 081 mm sur le mois de juin 2022. Son record en 24 h est de 1 563 mm (juin 1995).
- Ces pluies du Meghalaya sont celles qui ont noyé la région de Sylhet, au Bangladesh, en juin 2022.
- Nantes reçoit environ 820 mm par an.

Dans s6 et s7, le pic de la Loire est une **hypothèse**. On suppose qu'une partie seulement du bassin de la Loire reçoit des pluies de mousson : un bassin de 117 000 km² ne peut pas recevoir partout la pluie du Meghalaya.

---

## 6. Films

| Script | Vue | Sortie |
|---|---|---|
| `cartes/nantes/inondation_film.py s3…s7` | tout Nantes Sud-Loire, 1920×1080 | `out/film_*.mp4` |

Blender est lancé en arrière-plan (`-b --factory-startup`), sans jamais toucher à une session ouverte.

Résultats affichés à la fin des films (hauteur d'eau supérieure à 5 cm hors lit normal ; bâti avec plus de 20 cm d'eau) :
- s5 : 29,7 km², dont 208 ha bâtis.
- s6 : 53,9 km², dont 451 ha bâtis. Loire 9,0 m NGF à Nantes, Sèvre 2 497 m³/s (9,0 m NGF à Vertou). Calcul : 4 h 27.
- s7 : 54,5 km², dont 469 ha bâtis. Loire 9,5 m NGF à Nantes (+0,5 m par rapport à s6), Sèvre 9,4 m NGF à Vertou. Calcul : 3 h 59.
- La mer montée de 1 m ajoute donc 0,6 km² inondé et 18 ha bâtis au pic de la mousson : en grosse crue, c'est la Loire qui domine, et la moitié seulement de la hausse arrive à Nantes.

---

## 7. Environnement

- Python 3.12 dans `.venv`, avec numpy 2.5, numba 0.68, scipy 1.18, matplotlib 3.11, Pillow 13, shapely 2.2, rasterio 1.5, pysheds 0.5, pyproj 3.8 et requests 2.34.
- ffmpeg 9 pour le montage des films. Blender 5.2 (mode sans interface) pour les vues 3D.
- Toutes les données sont en open data, sans clé d'API : IGN Géoplateforme, Hub'Eau, Nantes Métropole, OpenStreetMap.
