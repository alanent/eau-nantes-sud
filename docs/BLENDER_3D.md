# Les vues 3D avec Blender

*Comment sont faites les affiches en relief. Retour au [README](../README.md).*

Blender sert ici de moteur de rendu piloté entièrement en Python : aucune scène n'est modelée à la main. Chaque vue en relief se relance par une seule commande, sans interface (`Blender -b --factory-startup -P script.py`), ce qui la rend reproductible et laisse intacte toute session Blender ouverte.

![La Blordière en relief](img/blordiere_3d.jpg)

### Trois temps

1. **La texture.** La carte 2D est exportée seule (sans cadre ni légende) par `matplotlib`, à 450 ou 600 dpi, avec `TEXTURE=1`. L'ombrage peint de la version à plat est retiré : en 3D, c'est le vrai relief qui fait les ombres.
2. **Le maillage et le rendu.** Le script Blender construit le terrain, y drape la texture, pose lumière et caméra, puis rend l'image à 300 dpi.
3. **L'habillage.** Un dernier script `matplotlib` ajoute le titre, l'encart et les noms de lieux par-dessus le rendu.

### Le terrain

- **Une grille régulière issue du LiDAR.** Sommets, faces et coordonnées de texture sont calculés avec `numpy`, puis versés d'un bloc dans Blender (`foreach_set`). C'est ce qui permet de monter à 7,1 millions de sommets pour la Blordière (pas de 1 m) en quelques secondes.
- **Un relief exagéré, et dit.** Les hauteurs sont multipliées par 9 sur le grand périmètre (26 × 21 km, pas de 10 m) et par 3 à l'échelle du quartier. Sans cela, 50 m de dénivelé sur 20 km restent invisibles. Le facteur est écrit sur chaque affiche.
- **Des plans d'eau aplanis.** Le LiDAR est bruité sur l'eau : chaque plan d'eau de la BD TOPO est ramené à sa hauteur médiane, pour que la Loire et le lac de Grand-Lieu soient lisses.
- **Des bâtiments en volume** (affiche de la Blordière). La hauteur de chaque bâtiment de la BD TOPO est ajoutée au sol, multipliée par 1,8. Les bâtiments portent ainsi une ombre.
- **Un bloc de papier.** Sur les vues non plein cadre, le terrain a une tranche bleue et repose sur une feuille crème.

### La lumière et la couleur

- **Un soleil du nord-ouest**, à environ 32° au-dessus de l'horizon. C'est la convention des cartes en relief : éclairé d'en haut à gauche, l'œil lit bien les creux et les bosses.
- **Un matériau « papier »** : diffus plus une part d'émission. Le soleil module la carte sans la délaver ni la noircir.
- **Des couleurs fidèles à l'affiche 2D.** Le rendu utilise la transformation de vue « Standard » de Blender, sans courbe de type film, pour que le crème et le bleu outremer restent ceux de la version à plat.
- **Moteur EEVEE**, 64 échantillons, sortie de 8 268 × 5 906 pixels (70 × 50 cm à 300 dpi).

### La caméra et les noms

- **Vue depuis le sud**, focale de 70 mm, entre 47° et 60° au-dessus de l'horizon selon l'affiche. Trois variables règlent le cadrage sans toucher au code : `CAM_E` (angle), `CAM_R` (recul), `CAM_T` (visée).
- **Les noms de cours d'eau sont drapés** sur le relief, dans la texture, grossis de 55 % pour rester lisibles en perspective.
- **Les noms de lieux du quartier sont posés à plat.** Sur les toits, un texte drapé se déforme. Blender calcule donc la position à l'image de chaque nom (`world_to_camera_view`), et l'habillage l'écrit ensuite par-dessus le rendu.

### Les scripts

| Script | Rôle |
|---|---|
| `cartes/nantes/vue_3d_circulation.py` | « La circulation de l'eau » en relief, grand périmètre (option `plein` pour le plein cadre) |
| `cartes/nantes/affiche_circulation_3d.py` | habillage de cette vue |
| `cartes/nantes/vue_3d_blordiere.py` | la Blordière en relief, avec bâtiments en volume |
| `cartes/nantes/affiche_blordiere_3d.py` | habillage, noms de lieux à plat ; `FEUILLE=A3` : la même affiche en 29,7 × 42 cm (`out/affiche_blordiere_eau_3d_A3.*`), textes et encart grossis d'un quart |
| `cartes/nantes/vue_3d.py`, `cartes/nantes/affiche_3d.py` | première série « Les chemins de l'eau » (fond photo aérienne, quatre cadrages) |
| `cartes/nantes/vue_3d.py` (zones `nm_*`), `cartes/nantes/affiche_nm.py` | série métropole : relief nettoyé des ponts, exagéré 14 fois (métropole) ou 8 fois (Loire, Sèvre, Erdre) |
| `simulation/reze_v0/water_meshes.py` | maillages des surfaces d'eau de la première démo (crue et pluie animées dans une scène Blender, non publiée) |

