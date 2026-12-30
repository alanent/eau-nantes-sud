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
| Rocade et voies rapides | DIR Ouest, Bison Futé | 42 stations en Loire-Atlantique, toutes les 6 minutes ; la page ne peut pas lire le fichier, le robot le note |
| Retards des trams, des bus et du Navibus | flux GTFS-RT Naolib | branché dans `circulation.js`, contrôlé en journée |
| Retards des trains | flux GTFS-RT de la SNCF, par le relais de transport.data.gouv.fr (247 Ko, renouvelé toutes les 2 minutes) | branché dans `fer.js`, contrôlé le 28 décembre 2026 à 7 h 25 : 82 trains de Nantes annoncés, dont un supprimé |
| Parkings, parcs-relais | Nantes Métropole | branchés le 23 décembre : 27 parkings et 21 parcs-relais, relevés toutes les quelques minutes ; les parkings vélos ne sont pas branchés |
| Air, indice du jour | Air Pays de la Loire, indice ATMO par commune | branché : indice du jour pour Nantes, prévision puis valeur consolidée |
| Air, mesures de chaque heure | Air Pays de la Loire, `data.airpl.org/api/v1/mesure/horaire/`, sans clé | branché le 30 décembre 2026 : six stations de la métropole, quatre polluants ; à 14 h 12, la mesure de 14 h était déjà là ; voir « L'air en ce moment » |
| Pollens | Pollinarium sentinelle de Nantes | branché : 15 espèces, « émission en cours » ou non |
| Avions | OpenSky | écarté le 23 décembre 2026 : le service répond, mais n'autorise pas la lecture depuis une autre page que la sienne |
| Vélos en libre service | flux GBFS | écarté le 23 décembre 2026 : l'ancien flux ne répond plus, aucun flux ouvert de l'opérateur actuel trouvé |

Pas de mesure en direct trouvée : l'Erdre dans Nantes, les piétons, la position de chaque voiture.

## Étapes

1. **L'eau : fait le 23 décembre 2026.** La Loire de la maquette suit la mesure des 48 dernières heures, puis la prévision de Vigicrues ; les bateaux suivent. Le curseur de temps et la courbe de la fiche « La Loire à Nantes » déplacent ensemble l'eau, la météo et la lumière.
   - **Zéro de l'échelle : -3,21 m IGN69** (fiche de la station). Contrôle : le 21 mars 2024 à 16 h 23 UTC, les points d'eau du LiDAR près du pont Anne-de-Bretagne sont à 2,24 m (899 points) et la station lit 5,53 m, interpolés entre deux mesures espacées de 70 minutes. Cela donne -3,29 m, soit 8 cm d'écart.
   - **Limites :** la Loire de la maquette ne penche que d'après le débit, à la pente des pleines mers (voir [JUMEAU.md](JUMEAU.md), « La Loire en pente, la Sèvre et les berges ») ; deux jours après le contrôle ci-dessus, le LiDAR trouve jusqu'à 25 cm d'écart au même calcul plus à l'est. La Sèvre est retenue à une cote estimée, 2,4 m, et suit la Loire au-dessus. L'Erdre et les bassins gardent un niveau fixe. Les berges de marée basse sont figurées, et le fond de la Loire reste plat, à -4 m.
   - **Horizon :** Vigicrues donne un à deux jours. Au-delà, et jusqu'à 7 jours, la page calcule la marée avec le modèle de /nantes (`loire.json`) : niveau moyen selon le débit de la Loire à Montjean (mesuré, puis prévu par Vigicrues, puis gardé constant), plus la marée astronomique. Ni vent ni pression. Du 11 au 23 décembre 2026, face aux 1 708 mesures de Nantes : pleines mers à 14 cm près une fois sur deux, basses mers à 34 cm, 65 cm au pire. Pour les heures, contrôle refait du 2 au 30 décembre 2026 sur 108 marées : les hautes à 30 minutes près neuf fois sur dix, 50 au pire ; les basses calculées le plus souvent 40 minutes trop tôt, 80 au pire. La courbe la trace en trait fin ; la page écrit « calculée, à une heure près » et arrondit à la demi-heure.
2. **La circulation : branchée le 23 décembre 2026**, dans Couches, thème « Vie en ville ». Contrôlée en journée le 23 décembre à 11 h 06 : les 156 trams et bus en service suivaient les heures annoncées. Trams et bus à l'horaire, corrigés des retards publiés. Densité et vitesse des voitures d'après les 889 axes ; vélos et piétons simulés d'après l'heure. Sans mesure, une circulation type, signalée comme telle.
3. **Le mode « En direct » : fait.** C'est l'ouverture de la page. Sous le titre, la ligne « En ce moment » ouvre un tableau (`tableau.js`) : météo, Loire, trafic (axes fluides, denses, saturés), parkings, parcs-relais, air, pollens, chacun avec son heure et sa source. Une source muette est écrite « ne répond pas ». Le tableau donne toujours les valeurs de maintenant, même quand la maquette montre une autre heure. Toucher l'heure ou la météo quitte le direct. Une source en panne est annoncée, jamais remplacée en silence.
4. **La ville qui vit.** L'encart « La ville aujourd'hui » (alertes et agenda) est branché. Dans Couches, « Parkings : places libres » pose un panneau sur chaque parking et parc-relais de la maquette (41 le 23 décembre) : le chiffre est le nombre de places libres, la barre la part libre ; un clic donne la fiche. Restent possibles : trains à la gare, Navibus, avions, rejouer la veille.
5. **Remonter et prévoir : fait pour la Loire et la météo.**
   **Rejouer les 48 dernières heures : fait le 23 décembre 2026 pour le trafic, les parkings, l'air et les pollens ; la rocade s'y ajoute depuis le 28 décembre.** Ces sources ne gardent que leur dernière valeur. Un robot GitHub (`.github/workflows/memoire.yml`, script `app/scripts/jumeau_memoire.py`) les note et publie dans la branche `memoire` : un fichier de 15 Ko par relevé, trois jours gardés, un seul commit refait à chaque passage. Quand on glisse l'heure vers le passé, le tableau, les panneaux des parkings et les voitures de la couche « Circulation » prennent le relevé gardé le plus proche, à moins de deux heures ; son heure est toujours écrite. S'il n'y en a pas, la page le dit et retire les panneaux : rien n'est inventé entre deux relevés.
   - Le robot doit être sur la branche `main` : GitHub ne lance les robots programmés que de là. Le script y est copié à l'identique.
   - GitHub saute beaucoup de passages programmés : le robot des prévisions, prévu chaque heure, est passé toutes les 7 heures en médiane du 8 au 23 décembre 2026. Celui-ci se présente donc toutes les 10 minutes et ne note rien si le dernier relevé a moins de 25 minutes. Le rythme réel reste celui de GitHub : la mémoire a des trous.
   - Pour contrôler : `python3 app/scripts/jumeau_memoire.py verifier DOSSIER` sur une copie de la branche, et l'onglet Actions du dépôt.
6. **En parallèle :** intérieurs, butte Sainte-Anne, Pirmil, relecture des façades.
7. **Ensuite :** serious game, puis les 24 communes.

## La chaleur en ce moment (30 décembre 2026)

Estimée, jamais mesurée en direct. La couche « Îlots de chaleur » relit Open-Meteo, un modèle météo, au plus une fois par quart d'heure (15 Ko). L'été, elle en tire une estimation de la dernière nuit terminée. Critères, ratés et règles : [JUMEAU_BIEN_VIVRE.md](JUMEAU_BIEN_VIVRE.md).

## L'air en ce moment (30 décembre 2026)

La couche « Qualité de l'air » a deux vues : « En ce moment » et « Depuis 2000 » (les années, et la carte de 2025).

- **Ouverture :** sur « En ce moment », comme le reste de la maquette. Un ancien lien (`air-no2-FR23188`) et les visites guidées ouvrent toujours « Depuis 2000 », car leur texte parle des années. Le lien du direct finit par `-direct`.
- **Lecture :** `airDirect()` dans `tableau.js`, partagée par la couche et le tableau. Une requête par polluant regardé, 48 heures, 50 à 120 Ko ; au plus une par quart d'heure, seulement si la couche ou le tableau est ouvert et la page visible.
- **Filtre de dates :** `date_heure_tu__range=2026-12-28 13:00,2026-12-30 14:00`, en temps universel, avec une espace. La forme `2026-12-28T13:00` rend une liste vide, sans erreur.
- **Heure :** l'heure publiée est la fin de la mesure. « 14 h » veut dire « de 13 h à 14 h ».
- **Brute ou vérifiée :** `validite` vide : brute, on montre `valeur_originale`. `true` : vérifiée, on montre `valeur`. `false`, vide ou négative : écartée, le trait est coupé. Le 30 décembre à 14 h 15, les heures étaient vérifiées jusqu'à 8 h du matin même.
- **Trop vieille :** au-delà de trois heures, la page écrit « pas de mesure récente » et ne juge plus la valeur.
- **Pour juger une heure :** l'indice européen de la qualité de l'air, dont les bornes valent pour une heure. Chiffres lus dans [l'exposé de l'Agence européenne pour l'environnement, 2025, page 12](https://events.ecmwf.int/event/418/contributions/5131/attachments/2964/5053/AS2025_Marnane.pdf) ; le site de l'indice ne répondait pas ce jour-là. Les noms français sont notre traduction.
- **Seuils français écartés :** le seuil d'information du dioxyde d'azote (200 µg/m³ sur une heure) est en cours de révision ; d'après le Citepa, le décret devait paraître fin 2026 ou début 2027. À revoir une fois publié.
- **Pas de comparaison aux heures habituelles :** `air.json` ne contient des heures que pour février à juin 2020, pendant et autour du confinement. Ce ne sont pas des heures ordinaires.
- **Pas de carte en direct :** entre deux stations, personne ne mesure.
- **Constaté :** Prairie au Duc est dite en service pour le dioxyde d'azote dans sa fiche, mais ne publie aucune heure ; la page écrit « aucune mesure reçue ». L'ozone n'est mesuré qu'à la Bouteillerie et aux Épinettes (Bouaye) ; pour lui, la vue s'élargit afin de montrer les deux.

## Vérifier

- Hauteur affichée = dernière valeur de Hub'Eau, et surface de l'eau à la bonne altitude à marée haute et basse.
- Vitesse et couleur de dix axes comparées à la source ; dix passages de tram comparés aux horaires.
- Réseau coupé : la page reste utilisable et le dit.
- Images par seconde avec tout allumé, sur ordinateur et téléphone.

## Avions : ce que permettent les services (29 décembre 2026)

**Décision du 29 décembre 2026 : on garde les vols simulés.** Le tableau reste pour mémoire.

Aucun service n'est à la fois sans clé et lisible depuis notre page. Il faut un petit relais, qui interroge le service une fois pour tous les visiteurs et retire les vols à ne pas montrer.

| Service | Droit d'afficher | Limite gratuite | Avis |
|---|---|---|---|
| [FlyItalyADSB](https://flyitalyadsb.com/terms/) | oui, CC BY-SA 4.0, mention « Flight data: FlyItalyADSB (flyitalyadsb.com), CC BY-SA 4.0 » | 300 000 requêtes par mois avec une clé gratuite, soit une toutes les 10 s | premier choix ; annonce [416 départs et 418 arrivées vus à Nantes](https://flyitalyadsb.com/airports/nantes-atlantique/) du 21 au 27 décembre, chiffre du fournisseur |
| [adsb.lol](https://www.adsb.lol/docs/open-data/api) | oui, ODbL | 500 par jour sans clé, 1 000 avec une clé gratuite | second choix : une position toutes les 90 s |
| [adsb.fi](https://github.com/adsbfi/opendata) | usage personnel seulement | 1 requête par seconde | seulement après un accord écrit |
| [OpenSky](https://openskynetwork.github.io/opensky-api/) | recherche et usage non commercial ; licence écrite demandée pour un service en direct, d'après des tiers | 400 par jour | écarté |
| airplanes.live, ADSB One | clé payante selon un tiers ; service arrêté | – | écartés |

- **À faire par l'utilisateur :** créer la clé et le compte du relais (Cloudflare Workers, gratuit jusqu'à 100 000 appels par jour), et accepter leurs conditions.
- **À montrer :** seulement les vols de compagnies aériennes, sans immatriculation ni propriétaire. À retirer dans le relais : avions privés, militaires, police, secours.
- **À vérifier avant de promettre :** que les avions sont bien suivis jusqu'à la piste à Nantes. Les vols simulés restent en secours, avec une étiquette claire.
