# Sources des données

[← Retour au README](../README.md)

| Donnée | Source | Licence |
|---|---|---|
| Relief (MNT, MNS LiDAR HD), photo aérienne, BD TOPO, CoSIA | IGN, Géoplateforme (WMS et WFS, sans clé) | Licence Ouverte Etalab 2.0 |
| Hauteurs et débits (Loire à Nantes, Mauves et Montjean, Sèvre Nantaise, Erdre à Nort-sur-Erdre) | Hub'Eau, Vigicrues | Licence Ouverte Etalab 2.0 |
| Pluie quotidienne depuis 1975 | Météo-France, données climatologiques de base | Licence Ouverte Etalab 2.0 |
| Recherche d'adresse dans l'application | IGN, service de géocodage de la Géoplateforme | Licence Ouverte Etalab 2.0 |
| Fossés, drains, buses, canalisations, bassins, stations d'épuration | OpenStreetMap (`app/scripts/download_osm_drainage.py`) | ODbL, © les contributeurs d'OpenStreetMap |
| Occupation du sol OCS 2022 | Nantes Métropole | Licence Ouverte |
| Bassins versants | BD TOPAGE (Sandre) | Licence Ouverte |
| Noms de cours d'eau complémentaires | © les contributeurs d'OpenStreetMap | ODbL |
| Limites et centres des communes | geo.api.gouv.fr | Licence Ouverte |
| Hauteurs d'eau de Redon (Vilaine, Oust), de Quimper (Odet, Steïr, Jet), de Quimperlé (Ellé, Isole, Laïta), de Rennes (Vilaine, Ille, Flume, Seiche) ; marégraphe de Brest | Hub'Eau (SCHAPI, DREAL Bretagne, Institut d'aménagement de la Vilaine) | Licence Ouverte Etalab 2.0 |
| Zéro hydrographique de Brest en IGN69 | Shom, Références Altimétriques Maritimes | Licence Ouverte Etalab 2.0 |
| Parcelles agricoles (sol peint des pages « lieu ») | Registre parcellaire graphique (ASP, IGN) | Licence Ouverte Etalab 2.0 |

Les données ne sont pas dans le dépôt (plusieurs gigaoctets) : les scripts de `telechargement/` et, pour les mesures, ceux de chaque modèle les retéléchargent dans `data/`.

Pour les cartes de France et les vues en relief, s'ajoutent le relief Copernicus DEM, l'occupation du sol ESA WorldCover, la bathymétrie EMODnet, Natural Earth et l'OFEV (Suisse) : voir [telechargement/README.md](../telechargement/README.md) et les crédits portés sur les cartes de [cartes/france/](../cartes/france/README.md). L'étude des crues de Redon cite aussi la base nationale des repères de crues ([CRUES_REDON.md](CRUES_REDON.md)).

Ces données restent sous la licence de leur producteur ; les rendus doivent mentionner l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap.
