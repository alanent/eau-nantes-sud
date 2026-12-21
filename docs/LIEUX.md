# Les pages « lieu » : Redon, Quimper, Quimperlé, Rennes, Brest

[← Retour au README](../README.md) · [Redon](https://rezeau.web.app/redon/) · [Quimper](https://rezeau.web.app/quimper/) · [Quimperlé](https://rezeau.web.app/quimperle/) · [Rennes](https://rezeau.web.app/rennes/) · [Brest](https://rezeau.web.app/brest/) · [Vingt ans de crues à Redon](CRUES_REDON.md)

Cinq pages de l'application qui partagent tout : une seule page (`app/scripts/app_lieu/page.html`), un seul script de données (`app/scripts/app_lieu.py redon|quimper|quimperle|rennes|brest`), les textes et les stations dans `meta.json`. Pas de simulation ici : un **modèle statique** de l'étendue d'un niveau d'eau, au pas de 5 m, calculé d'avance à 61 niveaux (81 à Brest). Le navigateur n'a plus qu'à afficher, en 2D ou en 3D, l'eau du niveau choisi.

| | Redon (`simulation/redon/redon_eau.py`) | Quimper (`simulation/quimper/quimper_eau.py`) |
|---|---|---|
| Cadre | 18 × 17 km, de l'Île aux Pies à Rieux | 15 × 12 km autour de la ville |
| Stations (Hub'Eau, hauteur maximale du jour) | la Vilaine à Avessac, Redon et Rieux ; l'Oust à l'Île aux Pies (`simulation/redon/redon_niveaux.py`) | l'Odet à Tréodet et à Locmaria ; le Steïr au Moulin Vert ; le Jet à Kerjean (`simulation/quimper/quimper_niveaux.py`) |
| Surface de l'eau | un niveau NGF tendu entre les stations, selon la distance dans la vallée (des marais presque plats) | l'eau d'été qui suit la pente du lit, plus la montée mesurée aux stations, qui s'éteint loin d'elles ; au moins la pleine mer dans l'estuaire |
| Crue de référence | 30 janvier 2025 | 21 janvier 2026 |
| Particularités | — | les murs des quais lus dans le LiDAR à 2 m ; la marée n'entre que par l'Odet, le Steïr et le Jet |

Quimperlé, Rennes et Brest prennent un **modèle générique** ([`simulation/lieux/eau.py`](../simulation/lieux/eau.py)), celui de Quimper sans les murs des quais, avec la mer à part. Chaque lieu tient en quelques lignes dans [`simulation/lieux/lieux.py`](../simulation/lieux/lieux.py) : son cadre, ses stations Hub'Eau, la station qui donne le niveau de la mer, ses rivières principales et sa crue de référence.

| | Quimperlé | Rennes | Brest |
|---|---|---|---|
| Cadre | 14 × 13 km | 19 × 19 km | 20 × 15 km, la rade jusqu'au goulet |
| Stations | l'Ellé à Arzano ; l'Isole et la Laïta à Quimperlé | la Vilaine à Cesson-Sévigné ; l'Ille à Saint-Grégoire ; la Flume à Pacé ; la Seiche à Bruz | le marégraphe de la Penfeld (zéro des cartes marines à −3,635 m NGF, Shom) |
| Crue de référence | février 2014 | janvier 2025 | février 2024 (la plus haute mer de la série Hub'Eau, qui commence en juillet 2023) |
| La mer | la marée remonte la Laïta jusqu'à Quimperlé | — | la mer gagne toute case plus basse qu'elle qui la touche ; les rivières restent à leur niveau d'été |

À Brest, le curseur va un cran plus loin : **un tsunami d'école**, la mer tenue 15 m au-dessus d'une pleine mer ordinaire, le temps de remplir tout ce qui est plus bas. Ce n'est pas la vague : une vraie vague passe en quelques minutes, ralentit sur la pente et se brise sur les bâtiments, mais peut aussi monter plus haut dans les vallées. La page le dit. Partout, une basse terre qui prendrait la surface d'été d'un ruisseau plus haut qu'elle (en ville plate) prend celle du lit plus bas où elle s'égoutte. Quand on zoome sur la photo aérienne, la page demande à l'IGN une image plus fine de la zone vue (jusqu'à 20 cm), en 2D comme en 3D.

Dans tous les cas, une case est en eau si elle est sous le niveau **et** reliée à la rivière par d'autres cases en eau : une prairie derrière une digue reste sèche. Le curseur va de l'été (0) à l'hiver ordinaire (1), à la crue de référence (2) et à cette crue + 1 m (3), puis au tsunami à Brest (4). Ni la durée de la crue, ni le réseau pluvial, ni les batardeaux posés pendant les crues ne sont pris en compte.
