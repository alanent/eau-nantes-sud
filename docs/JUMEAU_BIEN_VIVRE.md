# Bien vivre à Nantes : chaleur, air, moustiques, eau

Plan établi le 29 décembre 2026, après une recherche des données ouvertes. Les trois premiers sujets sont dans la page depuis le 29 décembre 2026, les deux derniers pas encore. Règle inchangée : critères écrits avant le calcul, ratés montrés.

| Sujet | Où on en est | Ce qui est mesuré | Ce qui manque |
|---|---|---|---|
| **1. Îlots de chaleur**, calculés ici | Dans la page : après-midi et fin de nuit vérifiés, ombre non vérifiée | Météo horaire à Bouguenais et au Grand Blottereau, température de surface à Bouguenais, images satellite Landsat (100 m, vers 13 h) et MODIS (1 km, la nuit) | L'air du centre : mesuré de 2008 à 2015 par l'observatoire ONEVU, relevés à demander. La chaleur ressentie n'est mesurée nulle part. |
| **2. Qualité de l'air dans le temps** | Dans la page | Trois stations aujourd'hui, moyennes annuelles depuis 2000, heures depuis 2010 (Air Pays de la Loire) | Rien n'est mesuré rue par rue : la carte à 10 m est un calcul du producteur |
| **3. Premier confinement, plus parlant** | Dans la page : l'air heure par heure | Air boulevard Victor-Hugo et à la Bouteillerie, heure par heure ; Bicloo jour par jour ; passagers de l'aéroport par mois. Les comptages de voitures de 2020 existent (Avatar, Cerema) | Le droit de publier ces comptages : à demander |
| **4. Moustique tigre** | À faire, possible en partie | Année de classement de chaque commune (ARS) : 2 en 2019, Nantes en 2022, 18 sur 24 au 19 novembre 2026 | Les relevés de pièges. Une carte des lieux de ponte ne pourrait pas être contrôlée : elle ne sera pas publiée |
| **5. Bouchon vaseux** | À faire, possible | Analyses d'eau brute à Mauves, à la Roche et sur l'Erdre depuis 2016 (Hub'Eau), débit de la Loire depuis 1900 | Les mesures continues du réseau SYVEL et les dates d'arrêt du pompage : à demander |

## 1. Îlots de chaleur

Critères, dates et blocs de ville mis de côté : `tests/simulation/canicule.json`, enregistrés avant tout calcul.

- **Où on en est (29 décembre 2026) :** la couche « Îlots de chaleur » est dans la page, en trois vues. Détail dans [JUMEAU.md](JUMEAU.md), chiffres dans `canicule.json`.

| Contrôle | Résultat | Verdict |
|---|---|---|
| Après-midi, 100 m, cinq dates mises de côté | écart typique de 1,2 à 1,3 °C hors décalage moyen (1,5 permis) ; trop froid de 0,4 à 2,3 °C | réussi |
| Fin de nuit, 1 km, 52 nuits mises de côté | 0,43 °C d'erreur sur l'écart entre ville et campagne (0,5 permis) | réussi |
| Le soir | 0,68 °C (0,5 permis) | raté, aucune carte |
| L'air la nuit, au poste de Nantes-Ville | 0,72 °C (0,7 permis) ; écart le plus fort exagéré | raté, aucune carte |
| Heure par heure à Bouguenais | 4,6 °C le jour (3 permis), 2,5 la nuit (2 permis) | raté deux fois, surtout tôt le matin ; aucune température le matin ni le soir (`chaleur_sol.py`) |
| Les ombres | une carte au soleil retourné passe le même contrôle | pas prouvées |

- **À dire toujours :** une régression simple sur les couleurs vues par satellite fait à peu près aussi bien que notre calcul. La nuit, recopier la moyenne des 15 nuits du réglage place même mieux la chaleur (0,81 contre 0,68).
- **Ce qui reste :** comparer les ombres à 30 photos de rue ; obtenir les relevés d'air ONEVU ; confirmer les licences de Landsat et de MODIS ; population et lieux frais ; « et si on plantait ici ? ».
- **Deux cartes, au départ.** L'après-midi, les surfaces, puis la chaleur ressentie. La nuit, l'air qui reste chaud en ville. La chaleur ressentie n'est mesurée nulle part et l'air a raté son contrôle : la page ne montre que des surfaces.
- **Déjà sur le disque :** relief et hauteurs sur 99,8 % de la commune, occupation du sol à 4 m, météo horaire 2020-2026.

## 2. Qualité de l'air

- **Où on en est (29 décembre 2026) :** la couche « Qualité de l'air » est dans la page : quatre polluants, un trait par station depuis 2000, la carte calculée de 2025 pour le NO₂ et les PM2,5. Un contrôle raté reste affiché. Détail dans [JUMEAU.md](JUMEAU.md).
- Stations dans le temps : NO2 à la Bouteillerie, de 21 µg/m³ en 2008 à 8,5 en 2025. À Goncourt, au bord du trafic, 23 en 2025, pour un niveau de l'OMS à 10. L'ozone ne baisse pas.
- Pas de film des cartes d'une année à l'autre : leur producteur dit que la méthode change.
- Source : `https://data.airpl.org/api/v1`, lisible par la page.

## 3. Premier confinement

- **Où on en est (29 décembre 2026) :** dans « Rejouer une journée », le 17 mars 2020 montre maintenant le NO₂ heure par heure, du 1er février au 10 mai, face aux mêmes dates de 2017 à 2019. Les comptages de voitures n'y sont pas : le droit de les publier reste à demander.
- Air, boulevard Victor-Hugo, du 17 mars au 10 mai 2020 : 11,3 µg/m³ de NO2, contre 32,5 en moyenne de 2017 à 2019. Le 17 mars lui-même reste dans l'ordinaire : l'air a mis plusieurs jours à changer. La météo joue aussi.
- Bicloo : 757 trajets le 17 mars, contre 3 101 un mardi ordinaire. Aéroport : 98 passagers en avril 2020, contre 689 516 en avril 2019.
- Corrigé dans la page : elle dit que le détail horaire du trafic existe et que nous n'avons pas le droit de le montrer.

## 4. Moustique tigre

- Une carte par année et par commune, sans rouge ni alarme : « Année où l'ARS a classé la commune. Le moustique a pu arriver avant, et il n'est pas forcément partout. » Aucun cas de maladie posé sur une commune.
- Les gestes publiés par l'ARS et Nantes Métropole, sur un jardin dessiné, jamais une adresse.
- Plus tard, avec les îlots de chaleur : l'effet de la température sur la durée de l'œuf à l'adulte, dit « calcul, pas une observation ».

## 5. Bouchon vaseux

- Les vraies analyses aux trois prises d'eau, une frise 2016-2026, puis une **probabilité** d'eau trouble à la Roche d'après le débit et la marée. Premier essai : erreur de 0,103, contre 0,160 pour une simple moyenne par mois.
- « Peut remonter jusqu'à », jamais une position. Jamais « pompage arrêté ce jour-là » : aucun registre public.
- À refaire d'abord : le coefficient de marée, faux aux grandes marées.

## À demander

- **IRSTV et OSUNA :** relevés de température et d'humidité du réseau ONEVU « Agglo TRH », 2008-2015, avec la position des stations.
- **Cerema (Avatar) et Nantes Métropole :** droit de publier les comptages routiers de 2020 à 2024.
- **ARS Pays de la Loire :** droit de réutiliser le tableau des communes ; relevés des pièges, même floutés à 500 m.
- **GIP Loire Estuaire :** séries SYVEL validées. **Régie de l'eau :** dates de réduction du pompage à Mauves depuis 2016.
- **Air Pays de la Loire :** licence exacte des cartes, stations qui servent à les caler.
