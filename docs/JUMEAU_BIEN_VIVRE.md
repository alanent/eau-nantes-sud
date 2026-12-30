# Bien vivre à Nantes : chaleur, air, moustiques, eau

Plan établi le 29 décembre 2026, après une recherche des données ouvertes. Les cinq sujets sont dans la page depuis le 29 décembre 2026. Quatre sont dans Couches, thème « Bien vivre à Nantes », avec la délinquance enregistrée ; le confinement est dans « Rejouer une journée ». Règle inchangée : critères écrits avant le calcul, ratés montrés.

| Sujet | Où on en est | Ce qui est mesuré | Ce qui manque |
|---|---|---|---|
| **1. Îlots de chaleur**, calculés ici | Dans la page : en ce moment (l'air, et la nuit dernière estimée en été) ; après-midi et fin de nuit vérifiés, ombre non vérifiée | Météo horaire à Bouguenais et au Grand Blottereau, température de surface à Bouguenais, images satellite Landsat (100 m, vers 13 h) et MODIS (1 km, la nuit) | L'air du centre : mesuré de 2008 à 2015 par l'observatoire ONEVU, relevés à demander. La chaleur ressentie n'est mesurée nulle part. |
| **2. Qualité de l'air dans le temps** | Dans la page | Trois stations aujourd'hui, moyennes annuelles depuis 2000, heures depuis 2010 (Air Pays de la Loire) | Rien n'est mesuré rue par rue : la carte à 10 m est un calcul du producteur |
| **3. Premier confinement, plus parlant** | Dans la page : l'air heure par heure | Air boulevard Victor-Hugo et à la Bouteillerie, heure par heure ; Bicloo jour par jour ; passagers de l'aéroport par mois. Les comptages de voitures de 2020 existent (Avatar, Cerema) | Le droit de publier ces comptages : à demander |
| **4. Moustique tigre** | Dans la page : la carte par année et le jardin | Année de classement de chaque commune (ARS) : 2 en 2019, Nantes en 2022, 18 sur 24 au 19 novembre 2026 | Les relevés de pièges. Une carte des lieux de ponte ne pourrait pas être contrôlée : elle ne sera pas publiée |
| **5. Bouchon vaseux** | Dans la page : analyses, frise, probabilité à la Roche ; l'année 2026 reste à juger | Analyses d'eau brute à Mauves, à la Roche et sur l'Erdre depuis 2016 (Hub'Eau), débit de la Loire depuis 1900 | Les mesures continues du réseau SYVEL et les dates de réduction du pompage : à demander |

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

### « En ce moment » : l'estimation du jour (30 décembre 2026)

Rien ne mesure en direct la chaleur des quartiers : aucun réseau ouvert de capteurs trouvé à Nantes. Le satellite Landsat ne repasse que tous les 8 jours environ. Aqua passe chaque nuit, mais ne voit rien sous les nuages, et la page ne lit pas ses images en direct. Il reste la météo d'Open-Meteo, un modèle. Nous avons donc essayé d'estimer la carte du jour d'après cette météo. Critères écrits avant le calcul, puis résultats : `tests/simulation/chaleur_direct.json`. Calcul : `app/scripts/chaleur_direct.py`.

| Essai | Résultat | Verdict |
|---|---|---|
| Nuit dernière, météo d'Open-Meteo, 52 nuits | ressemblance 0,81 (0,65 au moins) ; 0,36 °C d'erreur sur l'écart entre ville et campagne (0,5 permis), contre 0,68 pour la même carte toutes les nuits | réussi |
| Nuit prochaine, avec la prévision de la veille, 52 nuits | 0,58 °C (0,5 permis) | raté, aucune carte |
| 13 h, météo mesurée, cinq dates | 1,55 °C hors décalage moyen le 11 août 2022 (1,5 permis) ; les quatre autres tiennent, de 0,8 à 1,1 °C | raté, aucune carte |
| 13 h, météo annoncée, étés 2024 à 2026 | 65 % des 85 journées acceptées le sont aussi d'après la météo mesurée (80 % demandés) ; 58 % la veille | raté, aucune carte |

- **Preuve plus faible que pour les autres cartes.** Ces images avaient déjà été ouvertes la veille. Elles n'ont servi à aucun réglage ici, mais elles n'étaient plus neuves.
- **La carte de la nuit** est la moyenne de 15 nuits d'été mesurées par satellite, multipliée par un seul nombre tiré de la météo : l'écart entre le plus chaud du jour et le plus frais de la nuit à la campagne. La place des quartiers chauds ne change jamais, seule la force change. 15 nuits sur 52 dépassent 0,5 °C d'erreur, la pire 2,1 °C.
- **Un carreau seul est moins sûr.** Sur les 45 nuits où la page aurait montré la carte : 0,66 °C d'erreur en moyenne, plus de 0,5 °C une fois sur deux, plus de 1 °C une fois sur cinq, plus de 1,4 °C une fois sur dix. Compté après le jugement. La bulle arrondit donc au degré et le dit.
- **Les 52 nuits du contrôle sont de juin et d'août** (19 en août 2022, 19 en juin 2025, 14 en août 2026). Aucune nuit de juillet : elles ont servi à construire la carte.
- **Quand elle s'affiche :** nuit finie (à partir de 9 h ; avant, la page montre la nuit précédente et écrit ses dates), du 1er juin au 31 août, 59 % de nuages au plus, vent et écart jour-nuit dans la plage des nuits vérifiées. Sur 124 nuits d'été relues, 80 passent. Sinon, une phrase dit pourquoi, et un bouton ouvre la dernière journée étudiée.
- **À garder :** écrire « estimé » ou « estimation du jour », jamais « mesuré » ni « temps réel ».
- **Lien :** `c=ilots-direct`. La couche s'ouvre sur cette vue ; les liens d'avant marchent toujours. Essai : `node tests/simulation/chaleur_direct.mjs`, avec la météo du 29 juillet 2026.
- **Pour réessayer à 13 h :** il faudra des images neuves, à partir de l'été 2027. Aucun autre essai sur celles-ci.

### Ce qui reste, et ce qu'il faut toujours dire

- **À dire toujours :** une régression simple sur les couleurs vues par satellite fait à peu près aussi bien que notre calcul. La nuit, recopier la moyenne des 15 nuits du réglage place même mieux la chaleur (0,81 contre 0,68).
- **Ce qui reste :** comparer les ombres à 30 photos de rue ; obtenir les relevés d'air ONEVU ; confirmer la licence des températures de nuit (MODIS, NASA) ; celle des images de l'après-midi (Landsat) est réglée : domaine public, d'après l'USGS ; population et lieux frais ; « et si on plantait ici ? ».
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

- **Où on en est (29 décembre 2026) :** la couche « Moustique tigre » est dans la page, avec une carte de 2018 à 2026 et un jardin dessiné. Les listes de l'ARS et leur carte concordent pour 24 communes sur 24. Un écart reste sans explication : 54 cas de mai à novembre 2025 dans les données ouvertes, 64 dans le bilan régional. Détail dans [JUMEAU.md](JUMEAU.md).
- **À confirmer :** la licence des pages de l'ARS, qui n'en affichent aucune.
- Une carte par année et par commune, sans rouge ni alarme : « Année où l'ARS a classé la commune. Le moustique a pu arriver avant, et il n'est pas forcément partout. » Aucun cas de maladie posé sur une commune.
- Les gestes publiés par l'ARS et Nantes Métropole, sur un jardin dessiné, jamais une adresse.
- Plus tard, avec les îlots de chaleur : l'effet de la température sur la durée de l'œuf à l'adulte, dit « calcul, pas une observation ».

## 5. Bouchon vaseux

- **Où on en est (29 décembre 2026) :** la couche « Eau avant le robinet » est dans la page. Détail dans [JUMEAU.md](JUMEAU.md), critères et chiffres dans `tests/simulation/bouchon.json`.

| Contrôle | Résultat | Verdict |
|---|---|---|
| Probabilité à la Roche, chaque année calculée sans elle | erreur de 0,098, contre 0,160 pour la fréquence par mois | réussi, années déjà connues |
| Jours annoncés troubles à la Roche | 35 sur 47, et 10 annonces à tort sur 119 jours clairs | réussi, années déjà connues |
| Probabilité à Mauves | 4 % de mieux qu'un comptage, 10 % demandés | raté : la page montre le comptage |
| Force de marée face à la référence officielle | nous n'avons pas la liste officielle | pas fait |
| Année 2026, jamais vue | prévisions figées dans `bouchon_previsions_2026.json` | en attente des analyses |

- Sans la marée, le calcul réussit aussi ses trois premiers contrôles : elle aide un peu, 2026 le dira mieux.
- « Peut remonter jusqu'à », jamais une position. Jamais « pompage arrêté ce jour-là » : aucun registre public.
- Le coefficient de marée du premier essai était faux aux grandes marées. Il est remplacé par une force de marée relative, calculée ici : 1 veut dire marée moyenne.
- La couleur de la Loire ne change pas dans la maquette : cela dessinerait une étendue que personne n'a mesurée.

## À demander

- **IRSTV et OSUNA :** relevés de température et d'humidité du réseau ONEVU « Agglo TRH », 2008-2015, avec la position des stations.
- **Cerema (Avatar) et Nantes Métropole :** droit de publier les comptages routiers de 2020 à 2024.
- **ARS Pays de la Loire :** droit de réutiliser le tableau des communes ; relevés des pièges, même floutés à 500 m.
- **GIP Loire Estuaire :** séries SYVEL validées. **Régie de l'eau :** dates de réduction du pompage à Mauves depuis 2016.
- **Air Pays de la Loire :** licence exacte des cartes, stations qui servent à les caler.
