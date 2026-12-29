# La voix de « La chatière est ouverte »

Voix de synthèse, d'après une description : aucune personne réelle n'est imitée. Quinze phrases : treize tirées d'une même lecture, deux ajoutées après relecture du film (01 et 15). Même description que `../film_court_voix/`, donc le même personnage.

- Modèle : Qwen3-TTS 1.7B VoiceDesign, version 8 bits pour Mac (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`, licence Apache 2.0), avec `mlx-audio`. Tout est calculé sur l'ordinateur, aucun texte n'est envoyé ailleurs.
- Description : « A friendly French man in his late thirties with a warm, medium-low voice, speaking native Parisian French. Relaxed, smiling, conversational, lively natural pace, a light touch of humour, like showing a friend something fun he has made. Not a trailer voice, no drama. »
- Réglages : langue « french », température 0,75, graine 29. Choisie parmi vingt-deux lectures : dix du premier texte, douze après le changement d'une phrase (« les petites eaux » s'entendait mal, elle est devenue « l'eau qui dort »).
- Les deux ajouts, dans dix autres lectures du même personnage : 01 (« Un chat, ça sait où faire la sieste. », graine 45), car la première version était trop rapide et se comprenait mal ; 15 (« Et les cambriolages enregistrés. Sans commentaire. », graine 48).
- Critères du choix : transcription automatique de chaque phrase, timbre et hauteur proches du quatrième film, durée, question qui monte et réponse qui ne monte pas dans « Même la gamelle ». Le choix est fait par ces mesures, pas à l'oreille.
- Les silences à l'intérieur de huit phrases ont été raccourcis (03, 05, 06, 07, 12, 13, 14, 15). La parole n'est pas touchée.

Le texte de chaque phrase et son moment dans le film sont dans `../film_vivre_son.py`.
