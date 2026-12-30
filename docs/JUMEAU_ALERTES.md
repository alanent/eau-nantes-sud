# Les alertes officielles dans le jumeau

La page recopie des alertes officielles. Elle n'en fabrique aucune : ni nos calculs, ni nos simulations, ni une mesure brute n'en déclenchent. Elle peut avoir du retard et ne remplace pas les sites officiels. En cas d'urgence : le 112.

## D'où viennent les alertes

| Risque | Qui l'annonce | Pour quel territoire | Comment la page le lit | Publication habituelle |
|---|---|---|---|---|
| Vent, pluie, orages, crues, neige, chaleur, froid, vagues | [Météo-France](https://vigilance.meteofrance.fr/fr/loire-atlantique) | Toute la Loire-Atlantique ; les vagues : la côte seulement | Directement, sinon par le robot | 6 h et 16 h |
| Couleur de la Loire et de la Sèvre nantaise | [Vigicrues](https://www.vigicrues.gouv.fr/territoire/9) | Un long morceau de rivière | Par le robot seulement : Vigicrues refuse la lecture depuis un autre site | 10 h et 16 h |
| Épisodes de pollution de l'air | [Air Pays de la Loire](https://www.airpl.org/air-exterieur/alertes-pollution) | Toute la Loire-Atlantique | Directement | 13 h |
| Restrictions d'eau pendant une sécheresse | [VigiEau](https://vigieau.gouv.fr/) | La commune de Nantes | Directement | Pas d'heure donnée |

Tout est gratuit et sans clé. Le robot est `app/scripts/jumeau_vigilances.py`, lancé par `.github/workflows/memoire.yml`. Il écrit `vigilances.json` sur la branche `memoire` ; le format est décrit en tête du script. La page est `app/site/jumeau/alertes.js`.

Nantes est dans le tronçon « Loire estuaire » (ML15), de Mauves-sur-Loire à Saint-Nazaire. Le sud de la ville touche aussi « Sèvre nantaise aval » (ML18). « Loire aval » (ML14) s'arrête en amont, à Divatte-sur-Loire.

## Quand la page dit « on ne sait pas »

- La source ne répond pas, ou sa réponse n'a pas la forme prévue.
- La publication attendue n'est pas venue. Délai laissé : une heure pour Météo-France, deux pour l'air, trois pour Vigicrues.
- Rien n'a été relu depuis trois heures, même si la dernière publication paraît encore valable : une nouvelle a pu paraître entre-temps.

Une vigilance dont on a perdu la suite reste affichée, avec la mention « à vérifier », tant que ses heures ne sont pas passées. Une couleur orange ou rouge à vérifier passe devant une alerte plus faible.

## Délais mesurés le 30 décembre 2026

- Météo-France dépose son fichier 19 secondes après la publication, en médiane sur 45 publications ; 17 minutes au pire. Le dossier est apparu dans la liste 3 minutes après, vu une seule fois.
- Le robot passe toutes les 30 minutes environ, avec des trous : jusqu'à 9 h 19 en trois jours. Pendant un trou de plus de trois heures, la page ne dit plus la couleur de la Loire.
- La page relit les sources toutes les 15 minutes, ou 5 minutes après une panne.
- Le retard habituel de Vigicrues n'est pas mesuré.

## Ce qui n'est pas couvert

- **Eau du robinet.** Aucune alerte ouverte en direct trouvée. La fiche donne la dernière analyse publiée, avec sa date : elle avait deux mois le 30 décembre 2026.
- **Baignade.** Pas de source ouverte et à jour trouvée sur data.gouv.fr ni dans les données de Nantes Métropole.
- **L'Erdre et les petits ruisseaux** n'ont pas de couleur à eux chez Vigicrues.
- **Une rue ou un quartier.** Toutes ces alertes valent pour un territoire plus grand.
- **Une page fermée.** Rien n'est envoyé au téléphone : il faut ouvrir la maquette.

## Ce que voit le visiteur

- Un bandeau sous la phrase de la Loire : le risque, qui l'annonce, où et quand. Le jaune reste discret, l'orange et le rouge le remplissent.
- Replié, il le reste pour cette alerte seulement. Il se rouvre si elle s'aggrave, ou à l'épisode suivant.
- Pendant « Et si… ? » et dans un intérieur, l'orange et le rouge gardent un petit rappel marqué « Alerte réelle ».
- La fiche donne l'état de chaque risque, la source, l'heure et une consigne courte. Les consignes résument les pages de Météo-France et de l'agence régionale de santé.

## Éprouver

```
.venv/bin/python -I tests/simulation/alertes/essais.py     # le robot : 43 essais, sans Internet
node tests/simulation/alertes/page.mjs                     # la page : 17 essais, sans navigateur
```

Pour voir un vrai jour passé (crue de février 2026, canicule de juin 2026, tempête Ciaran) : ouvrir `http://localhost:8765/jumeau/?alertes`, puis la fiche des alertes, et choisir un fichier de `tests/simulation/alertes/exemples/`. Cela ne marche que sur l'ordinateur de travail. Le fichier `INVENTE_…` contient des couleurs inventées : ne jamais le mettre en ligne.

Un essai sur le Mac peut réussir là où le site en ligne échouera : Vigicrues accepte les pages servies depuis `localhost`, et refuse les deux autres adresses essayées.

## Mettre en ligne

1. Envoyer d'abord le robot (`memoire.yml` et `jumeau_vigilances.py`) sur `main`. Un passage déjà lancé garde l'ancienne version, jusqu'à trois heures.
2. Attendre que `vigilances.json` existe sur la branche `memoire`.
3. Publier ensuite la page. Sinon, la couleur de la Loire reste « on ne sait pas » pour tout le monde.

À contrôler le 5 janvier 2027 : les règles des épisodes de pollution changent. Un niveau que la page ne connaît pas donne « on ne sait pas ».
