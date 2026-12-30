# La voix de « Nantes, jumeau numérique 3D »

Voix de synthèse, d'après une description : aucune personne réelle n'est imitée. Vingt-sept phrases, toutes tirées d'une même lecture. Ce n'est le personnage d'aucun des films précédents.

- Modèle : Qwen3-TTS 1.7B VoiceDesign, version 8 bits pour Mac (`mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit`, licence Apache 2.0), avec `mlx-audio`. Tout est calculé sur l'ordinateur, aucun texte n'est envoyé ailleurs.
- Description : « A French man in his mid forties, native Parisian French, clear medium-pitched voice, neither deep nor cheerful. Narrator of a serious public-television documentary. Calm, precise, confident, natural steady pace, neutral and trustworthy. Not a trailer, not an advertisement, no drama. »
- Réglages : langue « french », température 0,7, graine 11. Choisie parmi quatre lectures entières et mesurées, deux d'une femme et deux d'un homme.
- Critères du choix : transcription automatique de chaque phrase (les seuls écarts sont des mots qui se prononcent de la même façon, comme « à » et « a »), hauteur régulière d'une phrase à l'autre (96 à 132 Hz), durée. Le choix est fait par ces mesures, pas à l'oreille.
- Phrase 14 : le silence entre les deux questions a été allongé de 1,44 s, pour laisser voir le plan d'urbanisme avant les zones inondables. La parole n'est pas touchée.

Le texte de chaque phrase et son moment dans le film sont dans `../film_pro.py`. Changer un de ces fichiers change la durée du plan : il faut alors refaire les prises.
