# Bien vivre à Nantes : chaleur, air, moustiques, eau

Plan établi le 29 décembre 2026, après une recherche des données ouvertes. Rien de ce qui suit n'est encore dans la page. Règle inchangée : critères écrits avant le calcul, ratés montrés.

| Sujet | Faisable ? | Ce qui est mesuré | Ce qui manque |
|---|---|---|---|
| **1. Îlots de chaleur**, calculés ici | Oui | Météo horaire à Bouguenais et au Grand Blottereau, température de surface à Bouguenais, images satellite Landsat (100 m, vers 13 h) et MODIS (1 km, la nuit) | L'air du centre : mesuré de 2008 à 2015 par l'observatoire ONEVU, relevés à demander. La chaleur ressentie n'est mesurée nulle part. |
| **2. Qualité de l'air dans le temps** | Oui | Trois stations aujourd'hui, moyennes annuelles depuis 2000, heures depuis 2010 (Air Pays de la Loire) | Rien n'est mesuré rue par rue : la carte à 10 m est un calcul du producteur |
| **3. Premier confinement, plus parlant** | Oui | Air boulevard Victor-Hugo et à la Bouteillerie, heure par heure ; Bicloo jour par jour ; passagers de l'aéroport par mois. Les comptages de voitures de 2020 existent (Avatar, Cerema) | Le droit de publier ces comptages : à demander |
| **4. Moustique tigre** | En partie | Année de classement de chaque commune (ARS) : 2 en 2019, Nantes en 2022, 18 sur 24 au 19 novembre 2026 | Les relevés de pièges. Une carte des lieux de ponte ne pourrait pas être contrôlée : elle ne sera pas publiée |
| **5. Bouchon vaseux** | Oui | Analyses d'eau brute à Mauves, à la Roche et sur l'Erdre depuis 2016 (Hub'Eau), débit de la Loire depuis 1900 | Les mesures continues du réseau SYVEL et les dates d'arrêt du pompage : à demander |

## 1. Îlots de chaleur

Critères, dates et blocs de ville mis de côté : `tests/simulation/canicule.json`, enregistrés avant tout calcul.

- **Où on en est (29 décembre 2026) :** premier contrôle raté deux fois. À Bouguenais, le calcul se trompe de 4,6 °C en moyenne le jour (3 permis) et de 2,5 la nuit (2 permis), surtout tôt le matin. Entre 13 h et 16 h UTC, l'écart moyen reste sous 2 °C. Détail dans `canicule.json`, calcul dans `app/scripts/chaleur_sol.py`. Aucune carte n'est faite.
- **Deux cartes.** L'après-midi, le soleil et les sols : surfaces, puis chaleur ressentie. La nuit, l'air qui reste chaud en ville : par quartier, pas par rue.
- **Déjà sur le disque :** relief et hauteurs sur 99,8 % de la commune, occupation du sol à 4 m, météo horaire 2020-2026.
- **Ordre :** ciel visible et ombres heure par heure ; bilan de chaleur par matière, d'abord éprouvé sur un point (Bouguenais) ; surfaces contre Landsat ; nuit contre MODIS et aux postes ; population et lieux frais ; « et si on plantait ici ? ».
- **Repli** si le bilan de chaleur rate : l'ombre heure par heure et une carte simple des surfaces vers 13 h.

## 2. Qualité de l'air

- Stations dans le temps : NO2 à la Bouteillerie, de 21 µg/m³ en 2008 à 8,5 en 2025. À Goncourt, au bord du trafic, 23 en 2025, pour un niveau de l'OMS à 10. L'ozone ne baisse pas.
- Pas de film des cartes d'une année à l'autre : leur producteur dit que la méthode change.
- Source : `https://data.airpl.org/api/v1`, lisible par la page.

## 3. Premier confinement

- Air, boulevard Victor-Hugo, du 17 mars au 10 mai 2020 : 11,3 µg/m³ de NO2, contre 32,5 en moyenne de 2017 à 2019. Le 17 mars lui-même reste dans l'ordinaire : l'air a mis plusieurs jours à changer. La météo joue aussi.
- Bicloo : 757 trajets le 17 mars, contre 3 101 un mardi ordinaire. Aéroport : 98 passagers en avril 2020, contre 689 516 en avril 2019.
- À corriger dans la page : le détail horaire du trafic existe, c'est le droit de le montrer qui manque.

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
