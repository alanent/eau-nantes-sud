# Contribuer au jumeau numérique de Nantes

Merci d'être là. Ce projet est personnel, gratuit et ouvert : code sous licence MIT, données publiques, méthode écrite. Il n'a aucun lien avec Nantes Métropole. Toute aide compte, avec ou sans code.

## Sans coder

- **Signaler une erreur.** Dans la page : cliquer sur le lieu, puis « Demander une amélioration », sans compte. Ou [ouvrir un ticket](https://github.com/alanent/eau-nantes-sud/issues/new?template=erreur-dans-la-ville.md) avec l'adresse de la page, qui garde la vue.
- **Corriger à la source.** Un banc, une corbeille ou un arrêt mal placé se corrige dans [OpenStreetMap](https://www.openstreetmap.org) ; une adresse, dans la Base Adresse Nationale. La correction arrive ici quand la source est relue, à la main : pas de délai promis.
- **Partager une donnée.** [Dire ce qui existe, et chez qui](https://github.com/alanent/eau-nantes-sud/issues/new?template=donnees-a-partager.md). Même un seul quartier aide. [Ce qui manque le plus](docs/DEMANDES_NANTES_METROPOLE.md).
- **Poser une question à la ville.** [« Et si… ? »](https://github.com/alanent/eau-nantes-sud/issues/new?template=idee-de-simulation.md)

## La règle du projet

1. **Ce qui se mesure est mesuré ; ce qui est supposé est dit.** Chaque carte sépare les deux.
2. **Les critères de réussite s'écrivent avant le calcul**, dans un fichier, et sont enregistrés dans un commit à part.
3. **Un raté se montre.** Dans la page, sous la simulation. Un chiffre qui rate son contrôle ne s'affiche pas comme un résultat.
4. **Personne n'est désigné** : ni groupe, ni entreprise, ni adresse privée. Pas de violence, pas de nombre de victimes, pas de conseil opérationnel.
5. **Rien de payant, rien de caché** : des données ouvertes, citées avec leur date et leur licence.

## Premier essai chez soi

```bash
git clone --depth 1 https://github.com/alanent/eau-nantes-sud.git
cd eau-nantes-sud
python3 app/scripts/serveur_local.py      # puis http://localhost:8766/jumeau/
```

Environ 2 Go à télécharger et 4 Go de libre. Si le port est pris : `python3 app/scripts/serveur_local.py 8080`. Rien à compiler, rien à installer pour la page : on modifie un fichier de `app/site/jumeau/`, on recharge.

**Pour toucher au code sans toute la ville** (environ 650 Mo ; seule la version légère s'affiche alors) :

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/alanent/eau-nantes-sud.git
cd eau-nantes-sud
git sparse-checkout set --no-cone '/*' '!/app/site/jumeau/tuiles/' '/app/site/jumeau/tuiles/ile/' '/app/site/jumeau/tuiles/metropole/' '!/docs/video/' '!/docs/galerie/'
```

Le bouton « Demander une amélioration » envoie une vraie demande, même depuis votre machine : ne l'utilisez pas pour essayer.

### Les contrôles

Avec [Node](https://nodejs.org) seul, depuis la racine :

```bash
node tests/simulation/trajets.mjs            # les détours, une seconde
node tests/simulation/incendie.mjs           # le feu de Saint-Donatien, deux secondes
node tests/simulation/foule.mjs V3           # un passage étroit, quelques secondes ; sans argument, tout sauf les cinq tirages (environ six minutes) ; ABC pour les cinq tirages
node tests/simulation/manifestation.mjs M2   # la vitesse de fuite ; aussi M1, M3 et M4 (M5 compare avec une ancienne version du calcul, à donner en plus)
```

Certains contrôles échouent, et c'est connu : un ✗ n'est pas forcément une panne. Comparez avec le résultat d'avant votre changement.

## Ajouter quelque chose

### Une journée à rejouer

1. Ajouter une ligne dans « journees » de `tests/simulation/journees.json`, et l'enregistrer dans un commit avant tout calcul.
2. Ajouter ses faits sourcés dans `FAITS` de `app/scripts/jumeau_journees.py`, sous la même clé.
3. Lancer `python3 app/scripts/jumeau_journees.py lire`, puis `controles` : rien à installer, le script interroge les portails ouverts.
4. Pour écrire le fichier de la page, il faut deux choses de plus : le module `pyproj` (`python3 -m venv .venv && .venv/bin/pip install pyproj`) et le relevé horaire de Météo-France pour la Loire-Atlantique, 2020-2024 (`H_44_previous-2020-2024.csv.gz`, dans les [données climatologiques de base horaires](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires)), à poser dans `data/jumeau/brut/vent/`. Puis : `.venv/bin/python -I app/scripts/jumeau_journees.py ecrire`.

Vous pouvez aussi vous arrêter à l'étape 2 : le calcul peut être lancé ici ensuite.

Pour l'instant, une date de 2020 à 2024, avec au moins cinq jours comparables. Le détail est dans [docs/JUMEAU.md](docs/JUMEAU.md), partie « v96 : Rejouer une journée ».

### Une simulation « Et si… ? »

1. Écrire les critères dans `tests/simulation/<nom>.json`, et les enregistrer avant le calcul.
2. Mettre le calcul dans un fichier sans affichage, pour qu'un contrôle Node puisse le relire.
3. Écrire `app/site/jumeau/simulation/<nom>.js` : une fonction du même nom, qui rend `ouvre`, `anime`, `clic`, `ecrit` et `lit`.
4. Ajouter une ligne dans `SCENARIOS` de `app/site/jumeau/etsi.js`.
5. Finir par le bloc « Sur quoi ça repose ». Sans lui, une simulation ne se publie pas.

La plus courte à lire comme modèle : `app/site/jumeau/simulation/crue.js`.

### Une couche

1. Produire `app/site/jumeau/couches/<id>.png` : 2 250 × 2 250 pixels en gris, un pixel pour 4 m, une valeur par classe, 0 pour « rien ».
2. L'ajouter dans `COUCHES` de `app/site/jumeau/couches.js`.
3. Donner sa source, sa licence et sa limite dans `app/scripts/jumeau_couches.py`, `couches/sources.json` et le registre `app/scripts/jumeau_sources.json`.

### Une famille d'objets

Trois fichiers et un mode d'emploi complet : [app/scripts/ajouts/LISEZMOI.md](app/scripts/ajouts/LISEZMOI.md).

## Proposer un changement

1. Un fork, une branche, un sujet à la fois.
2. Essayer la page en rendu économe et en rendu détaillé.
3. Coller le résultat des contrôles concernés, ratés compris.
4. Dire ce qui est mesuré, calculé et supposé.
5. Ouvrir une pull request. La mise en ligne se fait à part.

Une question, un doute ? Un ticket suffit, même pour dire « je ne sais pas par où commencer ».

## Les chantiers ouverts

Voici quinze points d'entrée, chacun avec le fichier par où commencer. Le plan complet, classé par difficulté, est dans [docs/JUMEAU_TRAVAUX.md](docs/JUMEAU_TRAVAUX.md). Avant de vous lancer, ouvrez un ticket : on évite ainsi de faire deux fois le même travail.

**1. Lancer les contrôles à chaque modification** *(Facile)*
Les simulations ont des contrôles, mais il faut les lancer à la main. **À faire :** un robot GitHub qui les lance à chaque proposition de changement. *Par où commencer :* `tests/simulation/trajets.mjs`, puis `foule.mjs V3`. Node récent suffit, rien d'autre à installer.

**2. L'essayer sur de vrais téléphones** *(Facile)*
La version téléphone n'a été vérifiée que sur un écran simulé. **À faire :** ouvrir le jumeau sur son appareil, noter ce qui rame, déborde ou plante, avec le modèle du téléphone. *Par où commencer :* `app/site/jumeau/rendu.js` et `style.css`.

**3. Compléter la ville dans OpenStreetMap** *(Facile)*
Bancs, terrasses, abris, jeux : ce qui manque dans OpenStreetMap manque souvent ici aussi. **À faire :** compléter son quartier sur openstreetmap.org, au profit de tous. Le jumeau le reprendra lors d'un prochain relevé, fait à la main. *Par où commencer :* `telechargement/mobilier.py` et `app/scripts/jumeau_mobilier.py`.

**4. Rejouer une journée de plus** *(Facile à moyen)*
Huit journées se rejouent heure par heure, d'après des comptages publiés. **À faire :** en proposer une autre, ou ajouter la qualité de l'air. *Par où commencer :* une ligne dans `tests/simulation/journees.json`, ses faits sourcés dans `app/scripts/jumeau_journees.py`, puis les commandes du paragraphe « Une journée à rejouer ».

**5. Trottoirs étroits et pentes à pied** *(Moyen)*
Où passe-t-on mal en fauteuil ou avec une poussette ? Le jumeau a déjà une carte des chaussées et des espaces piétons sur 348 carrés de 500 m. **À faire :** en tirer les passages étroits, puis les pentes et les marches. C'est un repérage à vérifier sur place, pas un diagnostic d'accessibilité. *Par où commencer :* `app/site/jumeau/tuiles/<carré>/revet.webp` et `app/site/jumeau/couches.js`.

**6. Le soleil sur les toits** *(Moyen)*
Le jumeau montre déjà les heures de soleil, en été et en hiver. Il ne dit pas encore ce que reçoit un toit selon sa pente et son orientation. **À faire :** une couche du potentiel solaire, en ordre de grandeur. *Par où commencer :* `app/site/jumeau/simulation/ombre.js` et les 224 fichiers de relief de `app/site/jumeau/couches/dessus/`.

**7. Marcher à l'ombre un jour de canicule** *(Moyen)*
Quel chemin garde le plus d'ombre à 15 h ? Où manque-t-il un lieu frais ? L'ombre se calcule déjà, et la maquette a déjà ses trottoirs et ses sentiers. Il manque le calcul du trajet qui réunit les deux. On montrera de l'ombre, pas une température. *Par où commencer :* `simulation/ombre.js`, `simulation/calcul.js` et `circulation/marche.bin`, dans `app/site/jumeau/`.

**8. La hauteur permise, sous l'immeuble que l'on pose** *(Moyen)*
On peut poser un immeuble et voir son ombre. La page ne sait pas quelle hauteur le plan d'urbanisme permet. **À faire :** lire les règles publiées du PLUm et écrire « compatible ou non avec la hauteur du plan », jamais « autorisé ». *Par où commencer :* `app/site/jumeau/simulation/immeuble.js`.

**9. Réussir le calcul des bouchons** *(Difficile)*
Si le pont de Cheviré ferme, le jumeau donne les détours, pas les bouchons. Le premier modèle a raté ses contrôles : il n'est pas publié. Les critères, les résultats et le code sont là pour qui veut faire mieux. *Par où commencer :* `app/site/jumeau/simulation/reports.js`, `app/scripts/simulation_trafic.mjs`, `tests/simulation/juillet2025.json`.

**10. Quelles rues la crue coupe-t-elle ?** *(Moyen à difficile)*
Deux méthodes essayées, deux ratées : la page ne montre donc aucune rue coupée. Piste ouverte : croiser les rues avec les cartes officielles d'inondation. On saurait quelles rues, pas à quelle heure. *Par où commencer :* `app/scripts/jumeau_crues_rues.py` et `tests/simulation/fevrier2026.json`.

**11. Redonner sa vraie pente à la Loire dans les crues** *(Moyen)*
Un essai avec la pente mesurée a presque effacé l'erreur moyenne sur la crue de février 2026 : de 10 cm trop bas à 1 cm trop haut. **À faire :** recalculer les autres crues, puis revérifier, car un repère de 1910 devient moins bon. *Par où commencer :* `app/site/nantes.html` (option `pente=2`) et `app/scripts/jumeau_couches.py`.

**12. Amener sa commune au même niveau** *(Difficile)*
Nantes, Rezé et Saint-Sébastien-sur-Loire sont détaillées. Les 21 autres communes restent presque partout en volumes simples. **À faire :** choisir une commune et lancer la chaîne, qui reprend là où elle s'est arrêtée. Les plus petites, comme Indre (11 carrés) ou Saint-Léger-les-Vignes (14), sont de bons essais. *Par où commencer :* `cartes/jumeau/communes.py`.

**13. Une première visite plus légère** *(Moyen à difficile)*
La première visite charge environ 43 Mo. Avec un hébergement gratuit, cela limite beaucoup le nombre de visiteurs. **À faire :** charger moins, plus tard, et mieux compresser. C'est le chantier qui ouvre le jumeau au plus grand nombre. *Par où commencer :* `carres.js`, `scene.js` et `rendu.js`, dans `app/site/jumeau/`.

**14. De vraies façades** *(Difficile)*
Environ 2 100 murs seulement portent une vraie photo : 2 à 3 % de la surface dans le centre et sur l'île, environ 1 % sur toute la partie détaillée. Le reste est dessiné. **À faire :** mieux caler les photos de rue libres de Panoramax, et savoir lire aussi les photos ordinaires. Aujourd'hui, le programme ne retient que des photos à 360°. *Par où commencer :* `telechargement/panoramax_ile.py`, `cartes/jumeau/facades_ile.py` et `cartes/jumeau/relecture.py`.

**15. Remonter plus loin dans le temps** *(Moyen)*
Le jumeau rejoue les 48 dernières heures et quelques journées choisies. **À faire :** rejouer la météo et la Loire de n'importe quel jour passé. La météo existe heure par heure depuis 1940, le débit de la Loire jour par jour depuis 1900. *Par où commencer :* `app/scripts/jumeau_journees.py` et `app/site/jumeau/simulation/journees.js`.

**Et trois plus courts** : des fiches de bâtiments complètes hors du centre, une couche du bruit de l'aéroport, un curseur pour comparer la ville avant et après.
