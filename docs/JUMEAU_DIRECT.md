# Le jumeau en temps réel : plan de travail

But : ouvrir `/jumeau/` et voir Nantes comme elle est maintenant. Météo, eau et circulation suivent les mesures. Chaque valeur dit son heure et sa source, et la page distingue ce qui est mesuré de ce qui est simulé.

## Ce qui répond (vérifié le 23 décembre 2026)

| Donnée | Source | Constat |
|---|---|---|
| Météo | Open-Meteo | déjà dans la page |
| Loire à Nantes | Hub'Eau, M800001010 | dernière valeur vieille de moins d'une heure ; de 1,80 à 6,45 m à l'échelle depuis le 20 décembre : la marée |
| Loire à Nantes, prévision | Vigicrues, relevée par `app/scripts/previsions_vigicrues.py` : tâche prévue toutes les heures, lancée en pratique par GitHub toutes les 3 à 14 heures | hauteur toutes les 10 minutes avec une fourchette à 80 %, 38 heures après la publication |
| Loire à Mauves | Hub'Eau, M622001010 | hauteur en direct |
| Sèvre à Vertou et à Clisson | Hub'Eau, M750242010, M730242011 | hauteur ; débit à Clisson |
| Maine, Ognon, Gesvres | Hub'Eau, M745301010, M820502010, M635702301 | hauteur et débit |
| Trafic routier | Nantes Métropole, fluidité | 889 axes, appelable depuis la page ; « Indéterminé » sur les axes regardés vers minuit |
| Retards des trams et bus | flux GTFS-RT Naolib | branché dans `circulation.js`, contrôlé en journée |
| Parkings, parcs-relais, parkings vélos | Nantes Métropole | mis à jour cette nuit |
| Air, pollens | Air Pays de la Loire | mis à jour le 22 décembre |
| Vélos en libre service | flux GBFS | écarté le 23 décembre 2026 : l'ancien flux ne répond plus, aucun flux ouvert de l'opérateur actuel trouvé |

Pas de mesure en direct trouvée : l'Erdre dans Nantes, les piétons, la position de chaque voiture.

## Étapes

1. **L'eau : fait le 23 décembre 2026.** La Loire de la maquette suit la mesure des 48 dernières heures, puis la prévision de Vigicrues ; les bateaux suivent. Le curseur de temps et la courbe de la fiche « La Loire à Nantes » déplacent ensemble l'eau, la météo et la lumière.
   - **Zéro de l'échelle : -3,21 m IGN69** (fiche de la station). Contrôle : le 21 mars 2024 à 16 h 23 UTC, les points d'eau du LiDAR près du pont Anne-de-Bretagne sont à 2,24 m (899 points) et la station lit 5,53 m, interpolés entre deux mesures espacées de 70 minutes. Cela donne -3,29 m, soit 8 cm d'écart.
   - **Limites :** la Loire de la maquette ne penche que d'après le débit, à la pente des pleines mers (voir [JUMEAU.md](JUMEAU.md), « La Loire en pente, la Sèvre et les berges ») ; deux jours après le contrôle ci-dessus, le LiDAR trouve jusqu'à 25 cm d'écart au même calcul plus à l'est. La Sèvre est retenue à une cote estimée, 2,4 m, et suit la Loire au-dessus. L'Erdre et les bassins gardent un niveau fixe. Les berges de marée basse sont figurées, et le fond de la Loire reste plat, à -4 m.
   - **Horizon :** Vigicrues donne un à deux jours. Au-delà, et jusqu'à 7 jours, la page calcule la marée avec le modèle de /nantes (`loire.json`) : niveau moyen selon le débit de la Loire à Montjean (mesuré, puis prévu par Vigicrues, puis gardé constant), plus la marée astronomique. Ni vent ni pression. Du 11 au 23 décembre 2026, face aux 1 708 mesures de Nantes : pleines mers à 14 cm près une fois sur deux, basses mers à 34 cm, 65 cm au pire ; heures à 10 minutes près. La courbe la trace en trait fin et la page écrit « calculée ».
2. **La circulation : branchée le 23 décembre 2026**, dans Couches, « La ville en mouvement ». Contrôlée en journée le 23 décembre à 11 h 06 : les 156 trams et bus en service suivaient les heures annoncées. Trams et bus à l'horaire, corrigés des retards publiés. Densité et vitesse des voitures d'après les 889 axes ; vélos et piétons simulés d'après l'heure. Sans mesure, une circulation type, signalée comme telle.
3. **Le mode « En direct » : fait pour l'heure, la météo et l'eau.** C'est l'ouverture de la page. Il reste à y joindre le trafic. Un petit tableau donne chaque mesure, son âge et sa source. Toucher l'heure ou la météo quitte le direct. Une source en panne est annoncée, jamais remplacée en silence.
4. **La ville qui vit.** L'encart « La ville aujourd'hui » (alertes et agenda) est branché. Restent possibles : places de parking, qualité de l'air.
5. **Remonter et prévoir : fait pour la Loire et la météo.**
6. **En parallèle :** intérieurs, butte Sainte-Anne, Pirmil, relecture des façades.
7. **Ensuite :** serious game, puis les 24 communes.

## Vérifier

- Hauteur affichée = dernière valeur de Hub'Eau, et surface de l'eau à la bonne altitude à marée haute et basse.
- Vitesse et couleur de dix axes comparées à la source ; dix passages de tram comparés aux horaires.
- Réseau coupé : la page reste utilisable et le dit.
- Images par seconde avec tout allumé, sur ordinateur et téléphone.
