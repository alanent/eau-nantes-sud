# La première démo (v0) : Rezé

## v0 – Démo hydrologie Rezé (44143)

Emprise : Rezé + tampon ≈ 500 m, 7 × 7 km, Lambert-93 (X 351600–358600, Y 6681300–6688300).
Dans Blender, l'origine est au centre de l'emprise et l'exagération verticale est de ×2 (relief seulement : hauteurs du bâti réelles).

## Données (toutes en open data, sans clé d'API)
| Couche | Source | Résolution / volume |
|---|---|---|
| MNT | IGN LiDAR HD MNT (WMS-R Géoplateforme, float32) | 2 m, 3500² px, −7 à 49 m NGF |
| Ortho | IGN BD ORTHO (WMS-R) | 1 m, 7000² px |
| Bâti | BD TOPO V3 `batiment` (WFS) | 57 134 bâtiments avec hauteur |
| Hydro | BD TOPO V3 `troncon_hydrographique`, `surface_hydrographique` | 286 tronçons, 226 surfaces |
| Limite communale | geo.api.gouv.fr | |
| Hauteurs Loire | Hub'Eau, station M800001010 (Nantes, pont Anne de Bretagne) | 30 derniers jours : 1,0 à 6,9 m |

## Modèles (paramètres illustratifs, NON calibrés)
1. **Crue Loire/Sèvre, remplissage connecté** (`hydro.py`) : niveau d'eau imposé de 4, 5, 6 et 7 m NGF, propagé depuis le lit mineur sur le MNT 2 m.
   Surfaces inondées : 2,65 / 2,89 / 3,75 / 6,37 km². Les digues et la dynamique ne sont pas prises en compte : on trace l'enveloppe topographique, pas une crue réelle.
2. **Ruissellement pluvial 2D** (`pluie.py`, solveur `hydro.rain_sim`) : schéma *local inertial* (Bates 2010), maille 5 m, Manning n = 0,035.
   Pluie de projet triangulaire de 50 mm en 1 h (pic à 20 min), 75 min simulées.
   Pertes : 20 mm/h sur les surfaces végétalisées (indice de verdure de l'ortho), 8 mm/h ailleurs (infiltration + réseau d'assainissement).
   Le bâti fait obstacle. Les exutoires sont la Loire, la Sèvre, les zones sous 2,5 m NGF qui leur sont connectées, et les bords du domaine.
   Résultat : 4,96 km² avec plus de 10 cm d'eau, dont 1,46 km² avec plus de 30 cm.

## Fichiers
- `telechargement/download.py` : téléchargement · `simulation/reze_v0/hydro.py` : rastérisation, remplissage, solveur · `simulation/reze_v0/pluie.py` : lancement de la pluie
- `simulation/reze_v0/water_meshes.py` : passage des rasters d'eau en maillages · `simulation/reze_v0/cartes.py` : cartes 2D
- `reze_hydro.blend` (non publié, 264 Mo) : scène Blender (scène « Reze_Hydro », caméras Cam_Reze, Cam_Confluence, Cam_Ville ; animation de la pluie sur les images 1 à 144)
- `out/` : rendus et cartes (non publiés ici, voir le lien Drive en tête de page)

## Pour aller plus loin
- Remplacer le proxy de perméabilité par l'OCS 2022 de Nantes Métropole, et faire de même pour la rugosité.
- Lancer les crues avec HEC-RAS 2D ou TELEMAC : débits Hub'Eau à l'amont, marée SHOM à l'aval, digues extraites de la BD TOPO.
- Calibrer sur les PPRi Loire aval et Sèvre nantaise (Géorisques).
- Prendre les pluies de projet dans les séries de Nantes-Bouguenais (Météo-France).
