# La voix du film court

Voix de synthèse, d'après une description : aucune personne réelle n'est imitée. Onze phrases tirées d'une seule lecture.

- Modèle : Qwen3-TTS 1.7B VoiceDesign, version 8 bits pour Mac (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`, licence Apache 2.0), avec `mlx-audio` 0.6.13. Tout est calculé sur l'ordinateur, aucun texte n'est envoyé ailleurs.
- Description : « A friendly French man in his late thirties with a warm, medium-low voice, speaking native Parisian French. Relaxed, smiling, conversational, lively natural pace, a light touch of humour, like showing a friend something fun he has made. Not a trailer voice, no drama. »
- Réglages : langue « french », température 0,75, graine 1. Choisie parmi six lectures du même texte.

Le texte de chaque phrase et son moment dans le film sont dans `../film_court_son.py`.
