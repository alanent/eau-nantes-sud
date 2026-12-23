# Rezeau : l'eau en données ouvertes, de Nantes à Brest

**Jusqu'où monte l'eau, et où va-t-elle ?** Une étude menée entièrement sur des données ouvertes (LiDAR HD de l'IGN, Hub'Eau, Météo-France), et une application pour le voir, en 2D et en 3D.

### **▶ [rezeau.web.app](https://rezeau.web.app)**, dans le navigateur, sans installation

| | |
|---|---|
| **[Nantes Métropole](https://rezeau.web.app/nantes)** | la crue calculée en direct : pluie, Loire, Sèvre, Erdre ; scénarios ou dates réelles depuis 1975 |
| **[Le jumeau de Nantes](https://rezeau.web.app/jumeau-naoned)** | la ville en 3D d'après le LiDAR, du ciel à la rue : trams et bus en direct, météo, Loire, intérieurs à visiter ([la méthode](docs/JUMEAU.md)) |
| **[Redon](https://rezeau.web.app/redon/)** | les marais de la Vilaine et de l'Oust, et [vingt ans de crues](https://rezeau.web.app/redon/crues.html) |
| **[Quimper](https://rezeau.web.app/quimper/)** · **[Quimperlé](https://rezeau.web.app/quimperle/)** · **[Rennes](https://rezeau.web.app/rennes/)** | de l'eau d'été à une grande crue récente (Quimper 2026, Quimperlé 2014, Rennes 2025), et un mètre de plus |
| **[Brest](https://rezeau.web.app/brest/)** | la rade, de la pleine mer à la plus haute mer mesurée (février 2024), jusqu'à un tsunami d'école de 15 m |

[![L'application sur toute Nantes Métropole : photo aérienne, cours d'eau et axes de ruissellement en bleu](docs/img/app_metropole.jpg)](https://rezeau.web.app)

## Ce qu'on y apprend

- **Une mer plus haute d'un mètre se fait sentir jusqu'à Nantes** : environ +0,9 m à pleine mer quand la Loire est basse, encore +0,5 m en grosse crue. [→ l'estuaire](docs/NANTES.md#3-le-modèle-1d-de-lestuaire-mer-1-m)
- **À Redon, neuf crues (au-dessus de 3,5 m) en vingt hivers**, toutes entre fin décembre et février, chacune après un mois très arrosé (109 à 215 mm en 30 jours). Janvier 2025 (5,14 m, environ 570 bâtiments les pieds dans l'eau selon le modèle) n'est pourtant pas un record : 5,46 m en 1936. [→ l'étude](docs/CRUES_REDON.md)
- **Au-delà de 4,6 m, chaque dizaine de centimètres compte** : à Redon, passer de 4,63 m (2014) à 5,14 m (2025) n'ajoute que 4 % de surface en eau, mais près de trois fois plus de bâtiments touchés.
- **Un tsunami d'école de 15 m à Brest** : la mer tenue 15 m au-dessus d'une pleine mer, le temps de tout remplir, couvrirait près de 1 500 ha et 3 800 bâtiments sur les 20 × 15 km de la page. Une vraie vague ne se comporte pas ainsi : c'est un scénario d'école, pas une prévision, et le risque de tsunami en Bretagne est faible. [→ les pages « lieu »](docs/LIEUX.md)

## Comment c'est fait

| | Méthode | En savoir plus |
|---|---|---|
| **Nantes** | chemins de la pluie sur le relief LiDAR, modèle d'inondation 2D (schéma inertiel) qui tourne dans le navigateur, modèle de la Loire, estuaire 1D | [la méthode](docs/NANTES.md) · [les formules](docs/FORMULES.md) · [le modèle en détail](docs/MODELE_INONDATION.md) |
| **Les autres lieux** | modèle statique au pas de 5 m : les niveaux mesurés aux stations Hub'Eau, étendus dans la vallée ; une case est en eau si elle est plus basse **et** reliée à la rivière ou à la mer | [les pages « lieu »](docs/LIEUX.md) |
| **Les affiches et films** | affiches de Nantes, de Redon et de toute la France : `matplotlib` à 300 dpi, relief rendu par Blender, films montés par `ffmpeg` | [la galerie](docs/galerie/index.html) · [les rendus en pleine définition](https://drive.google.com/drive/folders/1D5PZKtNiZ_JbezI_DDx2r7nr4BJjUWSc?usp=sharing) · [le film des quatre scénarios](https://github.com/alanent/eau-nantes-sud/releases/download/films-v1/film_4_scenarios_nantes_sud.mp4) |

> **Un outil pour comprendre, pas une étude réglementaire.** Les scénarios sont illustratifs : ils ne remplacent ni les plans de prévention (PPRI) ni Vigicrues. Réseau pluvial, digues fines et durée des crues sont simplifiés ou absents. [→ les limites](docs/NANTES.md#ce-que-ce-travail-ne-dit-pas)

## Le dépôt

```
app/             l'application : site/ est publié tel quel sur rezeau.web.app ; scripts/ fabrique ses données
simulation/      les modèles d'eau : nantes/, redon/, quimper/, lieux/ (Quimperlé, Rennes, Brest), reze_v0/
cartes/          affiches, vues en relief et films
telechargement/  les fonds géographiques : relief, BD TOPO, occupation du sol, OpenStreetMap
docs/            méthode, formules, études, journal, galerie
```

Chaque dossier a son README, qui dit ce que fait chaque script et dans quel ordre le lancer : [app](app/README.md) · [simulation](simulation/README.md) · [cartes](cartes/README.md) · [telechargement](telechargement/README.md) · [docs](docs/README.md).

## Refaire les calculs

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 app/scripts/serveur_local.py      # l'application sur http://localhost:8766/nantes (mêmes adresses qu'en ligne)
```

L'application marche telle quelle : ses données sont dans `app/site/`. Tout se lance depuis la racine du dépôt. Les données brutes (plusieurs gigaoctets) ne sont pas versionnées : les scripts de [telechargement/](telechargement/README.md) et de chaque modèle les retéléchargent dans `data/`. Blender 4.x et `ffmpeg` ne servent qu'aux rendus. Publier : `firebase deploy --only hosting`.

## Données et licence

Données ouvertes, principalement de l'IGN, de Hub'Eau, de Météo-France, du Shom, de Nantes Métropole et d'OpenStreetMap : [le détail des sources](docs/SOURCES.md). Le code est sous licence [MIT](LICENSE) ; textes, affiches, images et films sous CC BY 4.0 ; les données d'origine restent sous la licence de leur producteur. Les rendus doivent citer l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap. L'histoire du travail, version par version : [docs/JOURNAL.md](docs/JOURNAL.md).
