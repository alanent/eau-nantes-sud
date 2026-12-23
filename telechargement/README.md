# Téléchargement : les fonds géographiques en données ouvertes

*Dossier `telechargement/`. Retour : [README du dépôt](../README.md).*

Ces scripts vont chercher les données de base dont tout le reste dépend : le relief, la photo aérienne, les bâtiments, les cours d'eau, l'occupation du sol. Ils les interrogent sur les services publics (IGN, OpenStreetMap, ESA, Copernicus, EMODnet…) et les rangent dans `data/`, qui n'est pas versionné. On les lance une fois, avant les simulations, les cartes et l'application.

Toutes les commandes se lancent depuis la racine du dépôt, avec `.venv/bin/python` (installation : voir le [README du dépôt](../README.md#refaire-les-calculs)). Aucun service ne demande de clé.

## Nantes

`download.py` est une petite bibliothèque commune : elle demande à la Géoplateforme de l'IGN le relief, la photo aérienne et la BD TOPO, tuile par tuile, sur une emprise en Lambert-93. Les autres `download_*` l'importent et changent son emprise.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| `download_metropole.py [mnt wfs cosia ortho]` | Toute Nantes Métropole (24 communes, 43,2 × 28,8 km) : relief LiDAR HD à 2 m, bâtiments et cours d'eau de la BD TOPO, occupation du sol CoSIA à 4 m, photo aérienne à 4 m. Point de départ de l'application et des affiches de la métropole. | `data/nm/` : `meta.json`, `mnt_2m.npy`, `cosia_4m.npy`, `ortho_4m.jpg`, `batiments.geojson`, `troncons_hydro.geojson`, `surfaces_hydro.geojson` (environ 2 Go, dont 1,2 Go de relief et 0,6 Go de bâtiments) |
| `download_zones_humides.py` | Les zones humides de la métropole : `natural=wetland` d'OpenStreetMap, plus les marais et roselières de l'occupation du sol 2022 de Nantes Métropole. Ce n'est pas l'inventaire réglementaire. | `data/nm/zones_humides.geojson` |
| `download_ext.py [mnt wfs osm ortho]` | La zone étendue autour de Rezé (16 × 14 km, les bassins versants complets) : relief à 2 m, cours d'eau et bâtiments BD TOPO, noms des cours d'eau d'OpenStreetMap. La photo aérienne à 1 m seulement si l'on ajoute `ortho`. | `data/ext/` : `meta.json`, `mnt_2m.npy`, `troncons_hydro.geojson`, `surfaces_hydro.geojson`, `batiments.geojson`, `osm_waterways.json`, `ortho_1m.jpg` |
| `download_cosia_classes.py` | L'occupation du sol CoSIA à 2 m sur la zone étendue, en sept classes (sol nu, imperméable, bâti, eau, arbres, herbe, cultures). Elle pondère le ruissellement. | `data/cosia/ext_classes_2m.npy` |
| `download_grand.py [mnt wfs osm topage ortho mns cosia]` | La grande vue Sud-Loire (26 × 21,2 km) : relief, cours d'eau BD TOPO, OpenStreetMap et BD TOPAGE, photo aérienne à 2 m, LiDAR de surface, eau CoSIA. | `data/grand/` (`meta.json`, `mnt_2m.npy`, `troncons_hydro.geojson`, `surfaces_hydro.geojson`, `osm_waterways.json`, `topage_CoursEau_FXX.geojson`, `ortho_2m.jpg`), `data/mns/grand.npy`, `data/cosia/grand_eau.npy` |
| `download_mns.py <zone>` | Le LiDAR de surface (ce qui dépasse du sol : bâtiments, arbres) pour une affiche ou une vue 3D. Zones : `blordiere`, `reze`, `sud_loire`, `erdre_chapelle`, `sevre_est`, `erdre_nord`. | `data/mns/<zone>.npy` |
| `download_cosia.py <zone>` | Le masque d'eau CoSIA pour une zone d'affiche : `blordiere`, `reze` ou `sud_loire`. | `data/cosia/<zone>_eau.npy` (1 = eau) |
| `download_blordiere.py` | Le relief à 1 m et les rues BD TOPO autour du quartier de la Blordière (Rezé), pour l'affiche « La circulation de l'eau ». | `data/blordiere/mnt_1m.npy`, `meta_1m.json`, `routes.geojson` |
| `osm_cours_d_eau.py` | Les cours d'eau nommés d'OpenStreetMap sur l'emprise de la métropole : petits ruisseaux et bras de Loire que la BD TOPO ne nomme pas. Sert aux cartes de [cartes/lieux/](../cartes/lieux/README.md). | `data/france/osm/waterways_nm.json` |
| `download.py [mnt ortho wfs]` | Lancé seul : l'emprise de la toute première démo, sur Rezé ([docs/v0_reze.md](../docs/v0_reze.md)). | `data/` : `mnt_2m.npy`, `ortho_1m.jpg`, `batiments.geojson`, `troncons_hydro.geojson`, `surfaces_hydro.geojson`, `meta.json` |
| `bbox.py` | Utilitaire de la première démo : passe le contour de Rezé en Lambert-93, affiche son emprise et sa surface. | `data/reze_l93.geojson` |

Entre crochets, les étapes qu'on peut demander une à une ; sans argument, le script fait toutes celles de la liste, sauf `ortho` pour `download_ext.py`.

## La France entière

Pour la carte « 1001 cours d'eau » ([cartes/france/](../cartes/france/README.md)). Les durées viennent du README de [cartes/france/](../cartes/france/README.md) (Mac M4, 16 Go) ; elles dépendent surtout du réseau et des serveurs.

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| `relief.py` | Le relief de la France métropolitaine, Corse comprise (RGE ALTI de l'IGN), à la résolution `RES` en mètres (250 si on ne la donne pas). Les dalles reçues sont gardées : une reprise ne refait que les manquantes. ≈ 4 min à 100 m. | `data/france/mnt_<RES>m.npy`, et les dalles dans `data/france/dalles_<RES>m/` |
| `relief_voisins.py` | Le relief des pays voisins (Copernicus GLO-90), reprojeté sur la grille de la France, pour que les Alpes, les Pyrénées ou le Jura ne soient pas coupés à la frontière. Lu à distance, ≈ 90 s. | `data/france/mnt_voisins_100m.npz` |
| `occupation.py` | L'occupation du sol au pas de 100 m (forêts, prairies, cultures, villes, eau, marais…), d'après ESA WorldCover 2021. Lu à distance, ≈ 7 min. | `data/france/occsol_100m.npz` |
| `fonds_marins.py` | La profondeur des fonds marins (EMODnet Bathymetry), pour dessiner la mer. ≈ 70 s. | `data/france/fonds_marins_100m.npz` |
| `cours_ign.py` | Les noms et tracés des cours d'eau (BD TOPO, importance 1 à 4, et ruisseaux nommés de plus de 10 km environ). ≈ 20 min. | `data/france/cours_ign.json` (≈ 450 Mo) |

Les contours des terres et des lacs viennent de Natural Earth. Aucun script ne les télécharge : il faut placer `ne_10m_land` dans `data/france/ne_land/`, `ne_10m_lakes` et `ne_10m_lakes_europe` dans `data/france/ne_lacs/` (fichiers shapefile décompressés, depuis naturalearthdata.com). De même pour `data/france/regions.json`, les régions de la BD TOPO (couche `BDTOPO_V3:region` du WFS de la Géoplateforme) en GeoJSON Lambert-93, qui donne la frontière de la France à `cartes/france/`.

## Les cadres de carte hors Nantes : `donnees_lf.py`

Un seul script télécharge toutes les données d'un cadre. On choisit le cadre avec `ZONE=` (Livradois-Forez par défaut) et les étapes en arguments. Les données vont dans `data/<ZONE>/`. Les tuiles sont écrites au fil de l'eau : si le serveur coupe, relancer la même commande ne refait que les tuiles manquantes.

| `ZONE=` | Cadre | Sert à |
|---|---|---|
| `lf` (défaut) | Parc naturel régional Livradois-Forez, 74 × 104,3 km | [cartes/lieux/](../cartes/lieux/README.md) |
| `vernet_ville`, `vernet_zoom` | Le Vernet-la-Varenne, 10,6 × 7,5 km et 7,4 × 6,8 km | vues 3D de cartes/lieux |
| `lozemond`, `lozemond_grand`, `lozemond_large` | un vallon du Livradois, 2,2 × 2 km, 3,55 × 3,5 km, 5,55 × 5,7 km | vues 3D de cartes/lieux |
| `quimper` | le bassin de l'Odet, de Quimper à la mer, 54 × 37,6 km | cartes/lieux, `simulation/quimper/quimper_eau.py` |
| `quimper_ville` | Quimper et ses collines, 7,4 × 5,2 km | vue 3D (`cartes/lieux/vue3d_ville.py`) ; son étape `lidar` donne les murs des quais à `simulation/quimper/quimper_eau.py` |
| `quimper_app` | Quimper et ses trois rivières, 15 × 12 km | `simulation/quimper/quimper_eau.py`, `app/scripts/app_lieu.py quimper` |
| `quimperle`, `rennes`, `brest` | Quimperlé (14 × 13 km), Rennes (19 × 19 km), Brest et la rade (22 × 15 km, rogné à 20 km par le modèle) | `simulation/lieux/eau.py`, `app/scripts/app_lieu.py <lieu>` |
| `finistere_sud` | le Finistère au sud de la rade de Brest, 110 × 76,6 km | cartes/lieux |
| `bretagne` | la Bretagne, 316 × 220 km, relief et CoSIA au pas de 20 m | cartes/lieux |
| `redon` | Redon et les marais de l'Oust et de la Vilaine, 18 × 17 km | `simulation/redon/redon_eau.py` |
| `redon_bandes`, `redon_large`, `redon_grand` | zooms sur l'Oust et la Vilaine autour de Redon, 5 × 4,4 km, 12 × 10,6 km, 14,4 × 10,2 km | [cartes/redon/](../cartes/redon/) |
| `nm` | l'est de la métropole (Sèvre et Erdre), 20 × 28 km ; écrit dans `data/nm` sans toucher à son `meta.json` | les parcelles agricoles des vues 3D de la Sèvre et de l'Erdre |

| Étape | Ce qu'elle télécharge | Ce qu'elle produit dans `data/<ZONE>/` |
|---|---|---|
| `parc` | la limite du parc Livradois-Forez (PatriNat) ; n'a de sens que pour `lf` | `parc.geojson` |
| `mnt` | le relief LiDAR HD au pas du cadre (5 m, 20 m pour `bretagne`) ; les trous du LiDAR sont comblés par le RGE ALTI | `mnt_<pas>m.npy` |
| `trous` | seulement le comblement des trous, sur un relief déjà téléchargé | `mnt_<pas>m.npy` |
| `cosia` | l'occupation du sol CoSIA au pas du cadre, 17 classes de légende (255 = rien) | `cosia_<pas>m.npy` |
| `wfs` | les cours d'eau et plans d'eau de la BD TOPO | `troncons_hydro.geojson`, `surfaces_hydro.geojson` |
| `rpg` | le Registre parcellaire graphique (dernière année) : prairies ou cultures | `rpg.geojson` |
| `osm` | les cours d'eau nommés et les zones humides d'OpenStreetMap | `zones_humides.geojson`, et `data/france/osm/waterways_<ZONE>.json` |
| `communes` | nom, population et mairie des communes des départements du cadre (geo.api.gouv.fr) | `communes.json` |
| `batiments` | les bâtiments de la BD TOPO avec hauteur, étages et matériaux | `batiments.geojson` |
| `lieux` | les lieux-dits habités de la BD TOPO, un nom et un point | `lieux_dits.geojson` |
| `lidar` | relief et surface LiDAR HD au pas de 2 m, pour une vue 3D | `mnt_2m.npy`, `mns_2m.npy` |
| `mns` | la hauteur au-dessus du sol (arbres, bâtiments) au pas de 5 m ; demande `mnt_5m.npy` | `sursol_5m.npy` |
| `fin` | relief, hauteur au-dessus du sol et CoSIA au pas `RES` (1 m par défaut), pour un petit cadre | `mnt_<RES>m.npy`, `sursol_<RES>m.npy`, `cosia_<RES>m.npy` |
| `photo` | la photo aérienne BD ORTHO au pas `PHOTO_PAS` (0,3 m par défaut) | `photo_0m30.png` (ou `photo_0m50.png` avec `PHOTO_PAS=0.5`) |
| `ortho` | la mosaïque satellite SPOT 2025 de l'IGN à 5 m (`ORTHO=` pour une autre couche) | `ortho_5m.jpg` |
| `large` | la même image à 30 m sur un grand cadre fixe autour du Livradois-Forez ; n'a de sens que pour `lf` | `ortho_large_30m.jpg` |
| `fonds` | les fonds marins EMODnet au pas de 50 m sur le cadre | `fonds_50m.npz` |

Sans argument, le script fait `parc mnt cosia wfs rpg osm communes`. Pour un autre cadre que `lf`, mieux vaut nommer les étapes (voir plus bas). Chaque lancement réécrit aussi `data/<ZONE>/meta.json` (l'emprise du cadre), sauf pour `nm`.

Durées et tailles relevées dans [cartes/lieux/](../cartes/lieux/README.md) : `lf` par défaut ≈ 12 min et 1,9 Go ; `quimper` ≈ 30 min et 489 Mo ; `bretagne` ≈ 1 h 30 ; `ZONE=nm ... rpg` ≈ 9 Mo.

## Pour tout refaire, dans l'ordre

```bash
mkdir -p data/nm data/ext data/grand data/mns data/cosia data/france   # la plupart des scripts ne créent pas leur dossier

# Nantes Métropole : l'application, la simulation, les affiches de la métropole
.venv/bin/python telechargement/download_metropole.py           # data/nm (environ 2 Go)
.venv/bin/python telechargement/download_zones_humides.py       # lit data/nm/meta.json
.venv/bin/python telechargement/osm_cours_d_eau.py              # cours d'eau nommés d'OpenStreetMap
ZONE=nm .venv/bin/python telechargement/donnees_lf.py rpg       # parcelles agricoles des vues 3D Sèvre et Erdre

# Nantes Sud-Loire et Rezé : la première étude
.venv/bin/python telechargement/download_ext.py mnt wfs osm ortho
.venv/bin/python telechargement/download_cosia_classes.py       # lit data/ext/meta.json
.venv/bin/python telechargement/download_grand.py
.venv/bin/python telechargement/download_mns.py sud_loire       # une zone par commande, selon les affiches
.venv/bin/python telechargement/download_cosia.py sud_loire

# La France entière
RES=100 .venv/bin/python telechargement/relief.py
.venv/bin/python telechargement/relief_voisins.py
.venv/bin/python telechargement/occupation.py
.venv/bin/python telechargement/fonds_marins.py
.venv/bin/python telechargement/cours_ign.py

# Redon, Quimper, Quimperlé, Rennes, Brest (application et simulation)
ZONE=redon .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux
ZONE=quimper .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg osm communes
ZONE=quimper_app .venv/bin/python telechargement/donnees_lf.py lieux batiments
ZONE=quimper_ville .venv/bin/python telechargement/donnees_lf.py lidar   # les murs des quais, pour quimper_eau.py
for l in quimperle rennes brest; do ZONE=$l .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux; done

# Livradois-Forez (carte du parc)
.venv/bin/python telechargement/donnees_lf.py
```

Les commandes des autres cadres sont dans le README de [cartes/lieux/](../cartes/lieux/README.md) (vues 3D, Bretagne, Finistère sud) et en tête de `cartes/redon/redon_zoom.py` (zooms de Redon).

## Bon à savoir

- **Ce qui n'est pas ici.** Les mesures des rivières (Hub'Eau) sont téléchargées par les scripts de chaque modèle : `simulation/nantes/download_estuaire.py`, `simulation/redon/redon_niveaux.py`, `simulation/quimper/quimper_niveaux.py`, `simulation/lieux/niveaux.py`. L'historique quotidien de l'application (Hub'Eau, Météo-France) vient de `app/scripts/download_historique.py`, le drainage d'OpenStreetMap de `app/scripts/download_osm_drainage.py`.
- **Fichiers à fournir soi-même.** `download_blordiere.py` lit `data/blordiere/meta.json` (l'emprise de l'affiche, `{"bbox_l93": [x0, y0, x1, y1]}`), qu'aucun script du dépôt ne produit. `bbox.py` lit `data/raw/reze_contour.geojson`, un contour de Rezé en WGS 84, à obtenir à part. Natural Earth et `data/france/regions.json` : voir plus haut.
- **Serveurs lents ou coupés.** Le service de l'IGN coupe parfois. `donnees_lf.py`, `relief.py`, `relief_voisins.py`, `fonds_marins.py`, `cours_ign.py`, `download_metropole.py`, `download_cosia_classes.py` et `download_blordiere.py` réessaient d'eux-mêmes ; les autres s'arrêtent, il suffit de les relancer. Seuls `relief.py` et `donnees_lf.py` reprennent là où ils s'étaient arrêtés ; les autres recommencent l'étape. Overpass (OpenStreetMap) est souvent surchargé : les scripts essaient plusieurs serveurs. Si Overpass ne répond pas, `download_zones_humides.py` reprend les zones OpenStreetMap du fichier existant.
- **Certificats.** `relief_voisins.py`, `occupation.py`, `fonds_marins.py` et l'étape `fonds` de `donnees_lf.py` utilisent le fichier de certificats donné par `SSL_CERT_FILE`, `/etc/ssl/cert.pem` sinon (l'emplacement sur Mac). Sous Linux ou derrière un proxy d'entreprise, donner le bon fichier, par exemple `SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt`.
- **Mémoire et disque.** Les grilles sont lourdes : 1,2 Go pour le seul relief de la métropole, environ 1,9 Go pour `data/france/` avec les calculs de la carte. Compter plusieurs gigaoctets libres.
- **Blender** n'est utile à aucun script de ce dossier.

## Licences des données

| Donnée | Source | Licence |
|---|---|---|
| Relief LiDAR HD (MNT, MNS), RGE ALTI, BD TOPO, BD ORTHO, mosaïque SPOT, CoSIA | IGN, Géoplateforme | Licence Ouverte Etalab 2.0 |
| Limite des parcs naturels régionaux | PatriNat, via la Géoplateforme | Licence Ouverte |
| Parcelles agricoles (RPG) | ASP, IGN | Licence Ouverte Etalab 2.0 |
| Cours d'eau BD TOPAGE | Sandre | Licence Ouverte |
| Occupation du sol 2022 | Nantes Métropole | Licence Ouverte |
| Communes | geo.api.gouv.fr | Licence Ouverte |
| Cours d'eau et zones humides | © les contributeurs d'OpenStreetMap | ODbL |
| Occupation du sol de la France et des voisins | ESA WorldCover 2021 | CC BY 4.0 |
| Relief des pays voisins | Copernicus DEM GLO-90 | licence Copernicus DEM, libre avec mention de la source |
| Fonds marins | EMODnet Bathymetry | CC BY 4.0 |
| Côtes et lacs | Natural Earth | domaine public |

Les cartes qui en sont tirées doivent citer leur source, en particulier l'IGN et les contributeurs d'OpenStreetMap.

## Pour la maquette de Nantes

| Script | Ce qu'il télécharge |
|---|---|
| `lidar_brut.py relief buses lidar` | relief à 50 cm et dalles de points LiDAR HD de l'IGN (plusieurs gigaoctets) |
| `panoramax_ile.py liste choix photos <zone>` | photos de rue Panoramax sous Licence Ouverte Etalab 2.0 seulement (plusieurs gigaoctets) |
| `mobilier.py` | mobilier urbain de Nantes Métropole (Licence Ouverte) et d'OpenStreetMap (ODbL), 16 Mo |

La suite est dans [docs/JUMEAU.md](../docs/JUMEAU.md).
