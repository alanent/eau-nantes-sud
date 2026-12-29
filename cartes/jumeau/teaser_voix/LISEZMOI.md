# La voix du teaser

Voix de synthèse, d'après une description : aucune personne réelle n'est imitée. Vingt phrases tirées d'une seule lecture, pour garder le même timbre du début à la fin.

- Modèle : Qwen3-TTS 1.7B VoiceDesign, version 8 bits pour Mac (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`, licence Apache 2.0), avec `mlx-audio` 0.6.13. Tout est calculé sur l'ordinateur, aucun texte n'est envoyé ailleurs.
- Description : « A deep, resonant French male voice, around 55 years old, gravelly baritone. Epic movie trailer narrator speaking native Parisian French. Slow, intimate, close to the microphone, restrained power, dramatic pauses. »
- Réglages : langue « french », température 0,75, graine 9. Choisie parmi seize lectures du même texte, parce qu'elle est la plus grave et la mieux articulée. Le texte de la troisième version a été relu en entier avec les mêmes réglages.
- Contrôle : une transcription automatique (Parakeet) redonne le texte, seule puis par-dessus la musique, à des homophones près (« trams » et « trames »).
- Hauteur : 78 Hz environ, donc très grave.

Le texte de chaque phrase et son moment dans le film sont dans `../teaser_son.py`.
