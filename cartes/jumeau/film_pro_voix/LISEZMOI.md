# La voix de « Nantes, jumeau numérique 3D »

Voix de synthèse, d'après une description : aucune personne réelle n'est imitée. C'est la voix de l'extrait A, « cuivres », choisi à l'écoute. Tout est calculé sur l'ordinateur, aucun texte n'est envoyé ailleurs.

- `<phrase>.wav` : les 26 phrases, mono, 48 kHz, 16 bits, au même niveau. Leur texte est dans `texte.json`, écrit par `../film_pro.py` ; `lu.json` est sa copie au moment de l'enregistrement. Si une phrase change ensuite, `film_pro.py` la compte comme non enregistrée.
- `groupes.json` : pour chaque phrase, ses groupes de mots [début, fin, instant à poser sur le temps], en secondes dans le fichier. Seuls les silences entre groupes peuvent bouger. Pour les phrases de l'extrait, l'instant vient de son mixage ; pour `sources`, c'est le début de chaque mot ; ailleurs, c'est l'attaque de la dernière syllabe, estimée par le calcul.
- `mots/` : `nantes`, `et_si`, `en_direct`, `la_loire`, `les_trams`, tirés de l'extrait, pour les scratchs. Ils ne sont pas accélérés.
- `01.wav` et `09.wav` : restes de l'ancienne voix, lus par la musique de l'extrait (`musique_a.py`). À effacer quand la musique du film se servira de `mots/`.

## Recette

- Modèle : Qwen3-TTS 1.7B VoiceDesign, version 8 bits pour Mac (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`, licence Apache 2.0), avec `mlx-audio`.
- Description : « A French man in his late forties, native Parisian French, deep low baritone, very low pitch that stays low. Talks fast, with a tight rhythm, crisp consonants and a clean sharp attack. Relaxed confident tone with a slight smile. Dry close microphone. Never shouts, never raises his pitch. »
- Réglages : langue « french », température 0,7. Graine 16 pour l'extrait.
- Cinq phrases sont celles de l'extrait, mot pour mot : ouverture, quotidien, questions, simulations, jouer.
- Pour les 21 autres, le modèle reprend sa lecture de l'extrait là où elle s'arrête, puis continue (`../film_pro_lire.py`). L'extrait recalculé est identique au fichier choisi.
- Une seule lecture d'une traite a été essayée six fois : la voix y monte peu à peu, de 125 à 175 Hz ou plus, sauf une fois. Les phrases sont donc lues en sept petits groupes, qui repartent tous de la fin de l'extrait, avec cinq essais chacun. Groupes retenus : `CHOIX`, dans `../film_pro_finir.py`.
- La phrase `eau` a été réécrite ensuite (« claire à Mauves, trouble à Nantes »). Elle a été relue six fois seule, puis six fois entre ses deux voisines ; c'est la troisième de cette dernière série qui est gardée (`j1_3:eau`).
- Finition : celle de l'extrait, puis des pauses de 0,4 s au plus dans les phrases nouvelles, et toutes les phrases 4 % plus rapides, à la même hauteur.

## Contrôle

Le choix est fait par les mesures, pas à l'oreille.

| | film | extrait A |
|---|---|---|
| syllabes par seconde, hors pauses | 6,38 | 6,16 |
| hauteur médiane des phrases | 103 à 134 Hz | 102 à 125 Hz |
| écart de timbre à l'extrait entier | 1,2 dB pour les 21 phrases nouvelles ensemble | 1,3 à 3,6 dB d'une phrase à l'autre |

- Transcription (Parakeet TDT 0.6b v3, déjà sur le Mac) : les 26 phrases sont justes, aux mots près qui se prononcent de la même façon (« données publiques » écrit « donner public », « Mauves » écrit « mauve »).
- « Trams » est écrit « trames » par la transcription : c'est le même son. La phrase est celle de l'extrait. Le texte ne contient aucun sigle, et les nombres y sont écrits en toutes lettres.

## Refaire

```
G="python3 -I data/jumeau/atelier/garde.py seul"; L=data/jumeau/atelier/film/voix_film/lectures
$G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_pro_lire.py extrait
$G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_pro_lire.py g 1,2,3,4,5 points,rue,fiche,interieurs,alertes/journee,maree,communes/epoque,energie,chauffage,sols,plu,ppri/chaleur,eau,air/moustique,cambriolages/sources,fin
$G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_pro_lire.py h 1,2,3,4,5 sols,plu,ppri
$G data/jumeau/voix/env/bin/python -I cartes/jumeau/film_pro_lire.py j 1,2,3,4,5,6 chaleur,eau,air
$G .venv/bin/python -I data/jumeau/atelier/film/son/voix/outils/mesures.py $L/*.wav
.venv/bin/python -I cartes/jumeau/film_pro_finir.py compare
$G .venv/bin/python -I cartes/jumeau/film_pro_finir.py ecrit
.venv/bin/python -I cartes/jumeau/film_pro.py
```

Le moment de chaque phrase dans le film est calculé par `../film_pro.py`. Une phrase trop longue pour sa « place » allonge le plan : il faut alors refaire les prises.
