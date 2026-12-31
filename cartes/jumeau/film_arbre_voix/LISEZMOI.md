# La voix du film « du platane à la métropole »

Voix de synthèse, calculée sur le Mac avec Qwen3-TTS (VoiceDesign, par mlx-audio). Aucune voix réelle n'est imitée : le modèle reçoit une description écrite (`DOUCE`, dans `cartes/jumeau/film_arbre_voix.py`).

- **Le ton demandé le 31 décembre 2026 :** une voix douce et posée, au débit naturel, sans accélération. La première voix du film (grave, rapide, à l'attaque nette) n'a pas plu.
- **Une seule voix d'un bout à l'autre :** le modèle lit d'abord un court extrait (`EXTRAIT`, graine `GRAINE`), puis chaque groupe de phrases repart de la fin de cet extrait.
- **Les fichiers :** une phrase par fichier `.wav` (48 kHz, mono). `choix.json` dit quelle lecture a été retenue pour chaque phrase, `groupes.json` où sont les groupes de mots, `mesures.json` ce que mesure chaque phrase (hauteur, débit, pauses) et ce qu'une transcription automatique y entend.
- **Contrôle :** les dix-sept phrases sont comprises mot pour mot par la transcription (Parakeet), seules et dans le mélange final avec la musique. Nous ne pouvons pas juger le timbre à l'oreille par programme : c'est à écouter.
- **Refaire une phrase :** changer son texte dans `NEUVES`, puis `lit`, la transcription, `compare`, corriger `choix.json`, `ecrit` (commandes en tête de `film_arbre_voix.py`).
