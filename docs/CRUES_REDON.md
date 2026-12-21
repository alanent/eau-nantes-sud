# Vingt ans de crues à Redon (2005-2026)

Cette page étudie le niveau de la Vilaine à Redon (quai Duguay-Trouin) de juillet 2005 à décembre 2026, jour par jour. Elle le compare à la pluie tombée sur le bassin et au débit des cinq rivières qui se rejoignent à Redon.

Script : `simulation/redon/redon_crues.py`. Il écrit `data/redon/crues/crues.json` et les figures `out/france/redon_crues_*.png`.

## En bref

- **Neuf crues en vingt hivers.** On compte ici comme crue un passage de Redon au-dessus de 3,5 m NGF. Les neuf se regroupent sur six hivers : un hiver très humide en apporte souvent deux, à quelques semaines d'écart. De 2014-15 à 2017-18, en revanche, quatre hivers de suite sont restés sous 2,8 m (2018-19, incomplet, est écarté).
- **Toujours en plein hiver.** Les neuf crues culminent entre le 24 décembre et le 21 février, dont six en janvier.
- **Un mois de pluie fait la crue.** La hauteur maximale de l'hiver suit d'abord la pluie des 30 jours qui précèdent le pic (corrélation de rang ρ = 0,71). Les trois plus grandes crues ont reçu 203 à 215 mm en un mois. Les crues de 3,6 m en avaient reçu 109 à 125 mm.
- **D'où vient l'eau.** Au pic, la Vilaine amont (Rennes, mesurée à Guichen) et l'Oust apportent chacune environ 40 % de l'eau. Le Don, l'Aff et l'Arz apportent le reste. **Janvier 2025 se distingue par la Vilaine** : 488 m³/s à Guichen, contre 150 à 365 m³/s pour toutes les autres crues. Février 2014 était au contraire une crue de l'Oust (461 m³/s).
- **2025 n'est pas un record historique.** À Redon, l'eau est montée à 5,14 m. Les repères de crue indiquent 5,46 m en 1936, 5,35 m en 1995 et 5,34 m en 2001. D'après les repères de crue, un tel niveau revient à peu près une fois en 20 à 25 ans.
- **Au-delà de 4,6 m, la ville est touchée.** D'après le modèle de l'application, les marais sont presque pleins vers 4,6 m (environ 5 500 ha). Monter de 4,63 m (2014) à 5,14 m (2025) n'ajoute que 4 % de surface en eau. Mais le nombre de bâtiments touchés passe de 200 à 570 environ, à Redon, à Saint-Nicolas-de-Redon et dans les hameaux des bords de marais.
- **Pas de tendance mesurable sur vingt ans.** Le niveau maximal de l'hiver n'a pas de tendance significative (τ de Kendall = 0,05, p = 0,77). Pourtant, trois des quatre plus hautes crues de la période datent de 2019 ou après, et deux hivers de suite (2024-25 et 2025-26) ont dépassé 4,2 m. Vingt ans de mesures ne suffisent pas pour trancher.

## La chronique

![La Vilaine à Redon, 2005-2026](img/redon_crues_chronique.jpg)

En été, l'eau reste à 2,08 m. Le barrage d'Arzal la retient, et la Vilaine forme alors avec l'Oust un seul plan d'eau jusqu'à Redon. Un hiver sur deux, Redon monte à 3,16 m ou plus : les prairies basses des marais se remplissent, mais l'eau n'atteint pas les maisons. Au-dessus de 3,5 m commencent les crues.

| Pic | Niveau à Redon | Jours au-dessus de 3,5 m | Montée (jours depuis 3 m) | Pluie des 30 jours avant | Surface en eau* | Bâtiments touchés* |
|---|---|---|---|---|---|---|
| 18 janvier 2008 | 3,62 m | 2 | 2 | 125 mm | 3 460 ha | ~20 |
| 27 janvier 2009 | 3,63 m | 3 | 3 | 109 mm | 3 490 ha | ~20 |
| 4 janvier 2014 | 4,05 m | 13 | 10 | 174 mm | 4 600 ha | ~50 |
| **15 février 2014** | **4,63 m** | 13 | 14 | 206 mm | 5 470 ha | ~200 |
| 24 décembre 2019 | 4,12 m | 5 | 5 | 156 mm | 4 800 ha | ~60 |
| 12 janvier 2025 | 3,94 m | 5 | 5 | 118 mm | 4 410 ha | ~40 |
| **30 janvier 2025** | **5,14 m** | 9 | 5 | 215 mm | 5 700 ha | ~570 |
| 30 janvier 2026 | 3,61 m | 5 | 8 | 156 mm | 3 430 ha | ~20 |
| **21 février 2026** | **4,28 m** | 12 | 16 | 203 mm | 5 130 ha | ~100 |

\* Ces chiffres sont des ordres de grandeur. Ils viennent du modèle statique de l'application (`simulation/redon/redon_eau.py`), où l'Oust et les autres stations suivent Redon comme dans le curseur. En réalité, chaque crue a sa propre pente entre l'Oust et la Vilaine. « Bâtiments » compte ceux dont l'eau atteint le pied.

## Hiver par hiver

![Chaque hiver, le plus haut niveau à Redon](img/redon_crues_annees.jpg)

L'année hydrologique va de septembre à août. L'hiver 2018-19 est écarté : il lui manque 30 % des jours à Redon, mais Avessac (3,6 m) montre que ce fut un hiver calme.

Les hivers à crue sont aussi des hivers pluvieux : la pluie de novembre à février et le maximum de l'hiver ont une corrélation de 0,70. Mais un hiver pluvieux ne suffit pas. Il faut aussi que la pluie se concentre sur quelques semaines, sur des sols déjà gorgés d'eau. L'hiver 2013-14 a reçu 569 mm, record de la période, et a vu deux crues. L'hiver 2024-25 n'a reçu que 384 mm, à peine plus que la médiane (338 mm), mais 215 mm sont tombés dans le mois qui a précédé le 30 janvier.

Les hivers à crue durent : 2013-14 a passé 40 jours au-dessus de 3 m, 2025-26 en a passé 32 et 2024-25 en a passé 20.

## La pluie

![Un mois de pluie fait la crue](img/redon_crues_pluie.jpg)

La pluie est ici la moyenne de 16 postes Météo-France du bassin en amont de Redon, en Ille-et-Vilaine, dans le Morbihan et en Loire-Atlantique. On compare, pour chaque hiver, la pluie cumulée avant le pic et le niveau maximal :

| Pluie cumulée avant le pic | 10 jours | 30 jours | 60 jours | 90 jours | novembre à février |
|---|---|---|---|---|---|
| corrélation de rang avec le maximum | 0,57 | **0,71** | 0,66 | 0,65 | 0,70 |

Le cumul sur 30 jours est le plus parlant. Le bassin de la Vilaine est grand (près de 10 000 km² à Redon) et ses sols sont peu profonds sur des schistes. Il réagit donc à une succession de pluies sur plusieurs semaines plutôt qu'à un seul orage. Le débit des cinq rivières, sommé et lissé sur 3 jours, suit le niveau de Redon avec une corrélation de 0,66 en hiver.

## Les rivières

![D'où vient l'eau des crues de Redon](img/redon_crues_rivieres.jpg)

Débits de pointe (Hub'Eau, débit moyen du jour). Les stations retenues sont la Vilaine à Guichen (avec l'Ille, le Meu et la Seiche), le Don à Guémené-Penfao, l'Oust à Saint-Gravé, l'Aff à Quelneuc et l'Arz à Molac. Il manque à cette somme le Semnon, la Chère, le Canut et les marais eux-mêmes.

Part médiane de chaque rivière au pic : Vilaine 41 %, Oust 37 %, Don 10 %, Aff 7 %, Arz 3 %.

Les deux grandes rivières arrivent à Redon par deux côtés : la Vilaine par Avessac, à l'est, et l'Oust par l'Île aux Pies, au nord. Une crue est grande quand elles sont hautes en même temps. En février 2014, l'Oust a dominé (461 m³/s). En janvier 2025, c'est la Vilaine amont qui a débordé : 488 m³/s à Guichen, après les pluies sur Rennes. Le 30 janvier 2025, Avessac était à 6,35 m, soit 1,2 m au-dessus de Redon.

## La forme des crues

![Les cinq plus grandes crues, calées sur leur pic](img/redon_crues_formes.jpg)

- **La montée** prend de 2 à 16 jours. En janvier 2025, Redon a gagné 2,7 m en quatre jours, de 2,44 m le 25 janvier à 5,13 m le 29. Après la première crue du 12 janvier (3,94 m), le niveau était redescendu à 1,95 m le 22 janvier, sous le niveau d'été, mais les sols restaient gorgés d'eau.
- **La décrue** prend une dizaine de jours pour toutes les crues : le barrage d'Arzal évacue l'eau à chaque marée basse. Le 30 janvier 2025, Rieux, juste en amont du barrage, était à 3,94 m, 0,6 à 1 m au-dessus de ses autres crues mesurées depuis 2020. L'estuaire peinait lui aussi à évacuer.
- **Les crues doubles** sont fréquentes : janvier puis février 2014, puis de nouveau en 2025 et en 2026. Après la première crue, le sol est saturé et les marais sont pleins. Il suffit alors de moins de pluie pour la seconde.

## Tous les combien ?

![Une crue comme 2025 : tous les 20 à 60 ans](img/redon_crues_retour.jpg)

| Période de retour | 2 ans | 5 ans | 10 ans | 20 ans | 50 ans | 100 ans |
|---|---|---|---|---|---|---|
| Gumbel, 2005-2026 | 3,15 m | 3,75 m | 4,15 m | 4,53 m | 5,02 m | 5,39 m |

Si l'on ajuste une loi sur les vingt maxima mesurés seulement, la crue de 2025 paraît rare : environ une fois en 60 ans selon la loi de Gumbel. La loi GEV, trop peu contrainte par vingt valeurs, donne plutôt une fois en 17 ans.

Les repères de crue changent ce tableau : Redon a atteint au moins 5,1 m en 1936, 1995, 2001 et 2025. Cela fait au moins quatre fois en 91 ans, soit une fois en 20 à 25 ans environ. Les grandes crues de 1995 et 2001 sont arrivées juste avant le début des mesures quotidiennes, en 2005. La période 2005-2013 a été plutôt calme et fait paraître les crues récentes plus rares qu'elles ne le sont. Les points mesurés passent d'ailleurs au-dessus de la courbe de Gumbel pour les grandes crues : elle sous-estime les extrêmes.

## Ce qu'il faut garder en tête

- **Les données.** Le niveau à Redon est le maximum du jour (Hub'Eau, HIXnJ), en m NGF : l'échelle de Redon a son zéro au zéro NGF. Les mesures quotidiennes commencent en juin 2005, et il manque 94 jours sur 7 840. Les débits sont des moyennes du jour, plus basses que les pointes instantanées.
- **Le seuil de 3,5 m** est un choix de lecture, pas un seuil officiel. Vigicrues et le PPRI de Redon ont leurs propres cotes.
- **Les surfaces et les bâtiments** sont ceux du modèle statique de l'application. Il ne voit ni les digues provisoires ni la durée de l'inondation, et il ne remplace pas le PPRI.
- **La tendance** n'est pas significative sur vingt ans. Les projections pour la Bretagne annoncent des pluies d'hiver plus fortes, mais ces mesures ne permettent ni de le confirmer ni de l'écarter.

Sources : Hub'Eau, hydrométrie (SCHAPI, DREAL Bretagne, EPTB Vilaine) ; Météo-France, données climatologiques de base quotidiennes ; base nationale des repères de crues (reperesdecrues.developpement-durable.gouv.fr) ; données sous Licence Ouverte.

Retour à la [documentation](README.md).
