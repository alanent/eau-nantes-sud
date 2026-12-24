# app : l'application web

[← Retour au README du dépôt](../README.md)

Ce dossier contient l'application publiée sur https://rezeau.web.app. [`site/`](site/) est le site tel qu'il est mis en ligne : des pages HTML et les fichiers de données qu'elles lisent. [`scripts/`](scripts/) fabrique ces fichiers de données à partir des données ouvertes, et fournit un serveur pour essayer le site sur sa machine.

## Le site : `app/site/`

| Adresse | Fichier | Ce qu'on y trouve |
|---|---|---|
| [/nantes](https://rezeau.web.app/nantes) | [`site/nantes.html`](site/nantes.html) | Nantes Métropole : le calcul de la crue tourne dans le navigateur (WebGL2), scénarios ou dates réelles depuis 1975 |
| [/redon/](https://rezeau.web.app/redon/) | [`site/redon/index.html`](site/redon/index.html) | Redon et les marais de la Vilaine et de l'Oust, en 2D et en 3D ; dans le panneau, vingt ans de crues (un clic met la carte au niveau d'une crue) |
| [/redon/crues.html](https://rezeau.web.app/redon/crues.html) | [`site/redon/crues.html`](site/redon/crues.html) | l'étude « Vingt ans de crues à Redon », faite par `app_lieu.py redon` depuis [docs/CRUES_REDON.md](../docs/CRUES_REDON.md) |
| [/quimper/](https://rezeau.web.app/quimper/) | [`site/quimper/index.html`](site/quimper/index.html) | Quimper, l'Odet, le Steïr et le Jet, en 2D et en 3D |
| [/quimperle/](https://rezeau.web.app/quimperle/) | [`site/quimperle/index.html`](site/quimperle/index.html) | Quimperlé, l'Ellé, l'Isole et la Laïta |
| [/rennes/](https://rezeau.web.app/rennes/) | [`site/rennes/index.html`](site/rennes/index.html) | Rennes, la Vilaine, l'Ille, la Flume et la Seiche |
| [/brest/](https://rezeau.web.app/brest/) | [`site/brest/index.html`](site/brest/index.html) | Brest et la rade, jusqu'à un tsunami d'école de 15 m |
| /methode.html | [`site/methode.html`](site/methode.html) | méthode, sources et limites de la page de Nantes (lien depuis la page de Nantes) |

L'adresse `/` mène à `/nantes` : c'est réglé dans [`firebase.json`](../firebase.json), qui publie le dossier `app/site/`.

**Fichiers de données de `/nantes`** (tous à la racine de `app/site/`) :

| Fichier | Contenu | Fait par |
|---|---|---|
| `grille_a.png`, `grille_b.png` | relief, part imperméable, part bâtie, masques de la Loire, de la Sèvre, de l'Erdre et de l'eau permanente (cases de 30 m) | `nm_app.py grille` |
| `meta.json` | emprise, pas, stations, marée, étiquettes, dalles du fond | `nm_app.py grille` |
| `eau.png` | l'eau permanente au pas de 10 m, pour l'affichage | `nm_app.py eau` |
| `fond_00.jpg` … `fond_12.jpg` | la photo aérienne en six dalles, 4 m par pixel | `nm_app.py fond` |
| `sol.png` | l'occupation du sol CoSIA en 7 classes | `nm_app.py sol` |
| `bati.bin` | les bâtiments BD TOPO pour la vue 3D | `nm_app.py bati` |
| `reseau.json`, `reseau_bati.json`, `cours.json` | axes de ruissellement (sans et avec bâtiments), cours d'eau et leurs noms | `nm_app.py reseau` |
| `osm.json` | fossés, drains, buses, bassins et stations d'OpenStreetMap | `download_osm_drainage.py` |
| `rues.json` | les rues nommées posées sur la grille | `app_rues.py` |
| `historique.json` | une valeur par jour depuis 1975 : pluie, Loire, Sèvre, Erdre ; les épisodes marquants | `app_historique.py` |
| `loire.json` | le modèle de la Loire à Nantes (débit et marée) | [`simulation/nantes/loire_modele.py`](../simulation/nantes/loire_modele.py) |
| `repos_fin.bin`, `repos_rapide.bin` | les rivières déjà en eau au départ du calcul | la page elle-même, via `serveur_local.py` |
| `resultats/` | les scénarios connus calculés d'avance ; **non versionné** (environ 100 Mo) | la page elle-même, via `serveur_local.py` |

**Fichiers des pages « lieu »** (`/redon/`, `/quimper/`, `/quimperle/`, `/rennes/`, `/brest/` : un dossier par lieu, tous faits par `app_lieu.py`) : `index.html`, `meta.json` (cadre, stations, niveaux, textes), `grille.png` (relief et niveau de mise en eau de chaque case de 5 m), `base.png` (sauf Redon : la surface de l'eau d'été, et où la mer arrive), `poids.png` et `poids4.png` (poids des stations), `sol.jpg` (sol peint), `photo_00.jpg` … `photo_11.jpg` (photo aérienne au pas de 2,5 m ; plus fine, la page la demande à l'IGN quand on zoome), `bati.bin` (bâtiments). Le détail des formats est en tête de [`scripts/app_lieu.py`](scripts/app_lieu.py).

## Les scripts : `app/scripts/`

| Script | Ce qu'il fait | Ce qu'il produit |
|---|---|---|
| [`nm_app.py`](scripts/nm_app.py) | Prépare la page de Nantes pour les 24 communes. Étapes : `grille eau fond sol bati reseau` (toutes par défaut, `grille` en premier). | les fichiers de `/nantes` listés ci-dessus |
| [`download_osm_drainage.py`](scripts/download_osm_drainage.py) | Télécharge le drainage cartographié dans OpenStreetMap sur l'emprise de la page (`local` : retraiter sans retélécharger). | `data/osm/drainage.json`, `app/site/osm.json` |
| [`app_rues.py`](scripts/app_rues.py) | Pose les rues nommées d'OpenStreetMap sur la grille de 30 m, pour la liste « Rues concernées » (`local` : sans retélécharger). | `data/osm/rues.json`, `app/site/rues.json` |
| [`download_historique.py`](scripts/download_historique.py) | Télécharge les débits et hauteurs quotidiens (Hub'Eau) et la pluie à Nantes-Bouguenais (Météo-France) depuis 1975. | `data/historique/*.csv`, `data/historique/series.json` |
| [`app_historique.py`](scripts/app_historique.py) | Assemble l'historique jour par jour et repère les épisodes marquants. | `app/site/historique.json`, `data/historique/firestore/` |
| [`app_lieu.py`](scripts/app_lieu.py) | Fabrique une page « lieu » : `redon`, `quimper`, `quimperle`, `rennes` ou `brest`. Lance le modèle d'eau du lieu à 61 niveaux (81 à Brest), télécharge la photo aérienne, copie la page commune. | `app/site/<lieu>/` |
| [`app_lieu/page.html`](scripts/app_lieu/page.html) | La page commune aux cinq lieux. Ce qui change d'un lieu à l'autre est dans son `meta.json`. | copiée en `app/site/<lieu>/index.html` |
| [`serveur_local.py`](scripts/serveur_local.py) | Sert `app/site/` sur http://localhost:8766 aux mêmes adresses qu'en ligne, et accepte que la page y enregistre ses fichiers précalculés. | `repos_*.bin`, `resultats/*.bin` |
| `jumeau*.py` | Les données de la page `/jumeau-naoned` : couches (`jumeau_couches.py`), circulation, mobilier, lieux, recherche d'adresse, nouvelles de la ville, mise à jour (`jumeau_maj.py`). Voir [docs/JUMEAU.md](../docs/JUMEAU.md). | `app/site/jumeau/` |
| [`previsions_vigicrues.py`](scripts/previsions_vigicrues.py) | Relève les prévisions Vigicrues (Loire à Nantes et à Montjean, Sèvre à Vertou). Lancé toutes les heures par GitHub Actions. | `previsions.json`, dans la branche `previsions` |
| [`firestore_historique.py`](scripts/firestore_historique.py) | Copie l'historique, par année, dans la base Firestore (facultatif : la page lit `historique.json`). | documents `mesures/<année>` |
| [`noms_valider.py`](scripts/noms_valider.py) | Liste, publie (`ok`), refuse (`non`) ou retire (`retire`) les noms de cours d'eau proposés par les visiteurs. | documents `noms/<cours d'eau>` |
| [`app_batiments.py`](scripts/app_batiments.py) | **Ancienne version** (Nantes Sud-Loire) des bâtiments de la vue 3D. | `app/site/bati.bin` : **écrase** celui de `nm_app.py` |
| [`app_reseau.py`](scripts/app_reseau.py) | **Ancienne version** (Nantes Sud-Loire) des axes de ruissellement et de l'occupation du sol. | `app/site/reseau.json`, `reseau_bati.json`, `sol.png` : **écrase** ceux de `nm_app.py` |

`app_batiments.py` et `app_reseau.py` sont gardés pour l'histoire du projet. Ne les lancez pas pour la page actuelle : ils remplaceraient les fichiers de la métropole par ceux de la première étude.

## Pour tout refaire, dans l'ordre

Depuis la racine du dépôt, avec l'environnement Python décrit dans le [README du dépôt](../docs/EAU.md#refaire-les-calculs).

```bash
# Nantes Métropole : données de base et axes de ruissellement (sans, puis avec les bâtiments)
mkdir -p data/nm                                      # download_metropole.py ne crée pas son dossier
.venv/bin/python telechargement/download_metropole.py
.venv/bin/python simulation/nantes/nm_talwegs.py
BATI=1 .venv/bin/python simulation/nantes/nm_talwegs.py

# la page /nantes : « grille » d'abord, elle écrit meta.json que lisent les autres scripts
.venv/bin/python app/scripts/nm_app.py grille
.venv/bin/python app/scripts/nm_app.py eau fond sol bati reseau
.venv/bin/python app/scripts/download_osm_drainage.py
.venv/bin/python app/scripts/app_rues.py

# historique depuis 1975 et modèle de la Loire
.venv/bin/python app/scripts/download_historique.py
.venv/bin/python app/scripts/app_historique.py
.venv/bin/python simulation/nantes/download_estuaire.py   # data/estuaire/M800001010_H.csv et montjean_Q.csv, lus par loire_modele.py
.venv/bin/python simulation/nantes/loire_modele.py        # demande aussi data/crues/loire_anne_bretagne_H.csv (voir plus bas)

# Redon
ZONE=redon .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux
.venv/bin/python simulation/redon/redon_niveaux.py
.venv/bin/python app/scripts/app_lieu.py redon        # PHOTO=0 : garder la photo ; REFAIRE=1 : refaire les 61 niveaux
.venv/bin/python simulation/redon/redon_crues.py      # l'étude sur vingt ans : elle lit les hectares de meta.json, d'où un second passage
PHOTO=0 .venv/bin/python app/scripts/app_lieu.py redon   # le résumé de l'étude dans le panneau, et /redon/crues.html

# Quimper
ZONE=quimper .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg
ZONE=quimper_app .venv/bin/python telechargement/donnees_lf.py lieux batiments
ZONE=quimper_ville .venv/bin/python telechargement/donnees_lf.py lidar   # data/quimper_ville/mnt_2m.npy : les murs des quais
.venv/bin/python simulation/quimper/quimper_niveaux.py
#   quimper_eau.py lit aussi data/quimper/mer_5m.npy, écrit par « ZONE=quimper python cartes/lieux/zone.py » (voir cartes/lieux/)
.venv/bin/python app/scripts/app_lieu.py quimper

# Quimperlé, Rennes, Brest : le modèle générique (simulation/lieux/)
for l in quimperle rennes brest; do
  ZONE=$l .venv/bin/python telechargement/donnees_lf.py mnt cosia wfs rpg batiments communes lieux
  .venv/bin/python simulation/lieux/niveaux.py $l
  .venv/bin/python app/scripts/app_lieu.py $l
done

# les fichiers que la page de Nantes calcule elle-même
python3 app/scripts/serveur_local.py
#   ouvrir http://localhost:8766/nantes?ecrire-repos       -> app/site/repos_fin.bin, repos_rapide.bin
#   ouvrir http://localhost:8766/nantes?ecrire-resultats   -> app/site/resultats/*.bin
#   chacun une fois en calcul précis, une fois en calcul rapide ; ?ecrire-resultats=1910,h12345 pour quelques scénarios seulement

# publier
firebase deploy --only hosting
```

## Bon à savoir

**Essayer le site chez soi.** `python3 app/scripts/serveur_local.py` suffit (bibliothèque standard, port 8766 par défaut, ou `python3 app/scripts/serveur_local.py 8080`). Les adresses sont celles du site : http://localhost:8766/nantes, /redon/, /quimper/, /quimperle/, /rennes/, /brest/. Le serveur n'écoute que la machine locale ; il n'accepte d'écrire que `repos_*.bin` et `resultats/*.bin`.

**Fichiers précalculés.** Sans `repos_*.bin`, la page refait la mise en eau des rivières à l'ouverture (environ une demi-minute). Sans `resultats/`, elle calcule chaque scénario au lieu de le lire. `app/site/resultats/` n'est pas dans le dépôt (voir [`.gitignore`](../.gitignore)) mais il est publié par `firebase deploy` s'il existe sur la machine. Quand le calcul change, augmenter `MODELE` dans `site/nantes.html` : les anciens résultats sont alors ignorés.

**Cache du navigateur.** `firebase.json` demande de garder les `.jpg`, `.png` et `.json` une heure. Quand des fichiers de données de `/nantes` changent, augmenter `VER` dans `site/nantes.html`.

**Les pages « lieu » partagent une seule page.** Pour la modifier, éditer `scripts/app_lieu/page.html`, puis relancer `app_lieu.py` pour chaque lieu (avec `PHOTO=0` pour ne pas retélécharger la photo). Ne pas éditer `site/<lieu>/index.html` : ils sont écrasés à chaque passage. Les niveaux de mise en eau sont gardés dans `data/<lieu>/seuil_app.npy` ; `REFAIRE=1` les recalcule. Les modèles d'eau eux-mêmes sont dans [`simulation/redon/`](../simulation/redon/), [`simulation/quimper/`](../simulation/quimper/) et [`simulation/lieux/`](../simulation/lieux/).

**Prévisions Vigicrues.** Vigicrues ne laisse pas une page hébergée ailleurs lire ses prévisions. La tâche [`.github/workflows/previsions.yml`](../.github/workflows/previsions.yml) lance donc `previsions_vigicrues.py` toutes les heures et pousse `previsions.json` dans la branche `previsions`, que la page de Nantes lit sur raw.githubusercontent.com (constante `PREV_URL` dans `site/nantes.html`). **Ne supprimez pas la branche `previsions`** : elle n'a pas de code, mais la page en a besoin. Elle est réécrite à chaque passage, en un seul commit.

**Firestore.** La page de Nantes lit dans Firestore les noms de cours d'eau validés (collection `noms`) et y dépose les noms proposés par les visiteurs (collection `propositions`, écriture seule). Un nom n'est affiché à tous qu'après `noms_valider.py ok`. Les règles d'accès sont dans [`firestore.rules`](../firestore.rules). `firestore_historique.py` et `noms_valider.py` ont besoin du paquet `google-auth` (absent de `requirements.txt` : `.venv/bin/pip install google-auth`) et d'une clé de compte de service, passée par `GOOGLE_APPLICATION_CREDENTIALS=cle-service.json`. Cette clé se crée dans la console Firebase et **ne doit jamais être versionnée** : `.gitignore` exclut `cle-service*.json` et `*service-account*.json`.

**Reprendre le site sous un autre compte.** Le projet Firebase est `rezeau` ([`.firebaserc`](../.firebaserc)), et ce nom est aussi écrit dans `site/nantes.html` (constante `FS`). Les deux scripts Firestore acceptent `FIREBASE_PROJECT=<projet>`. Pour les prévisions, il faut aussi changer `PREV_URL`.

**Données à obtenir à part.** L'étape `grille` de `nm_app.py` lit aussi `data/nm_communes.geojson` (les limites des 24 communes) et `data/nm/meta_app_v1.json` (marée, lieux et stations de la première application Sud-Loire). `loire_modele.py` lit `data/crues/loire_anne_bretagne_H.csv`, un mois de hauteurs mesurées toutes les 10 minutes au pont Anne de Bretagne (détail dans [simulation/](../simulation/README.md#bon-à-savoir)). Aucun script du dépôt ne les produit.

**Téléchargements.** `download_osm_drainage.py` et `app_rues.py` interrogent les serveurs Overpass, souvent saturés : relancer plus tard, ou ajouter `local` pour retraiter le dernier téléchargement. La couverture d'OpenStreetMap est incomplète ; elle ne remplace pas le plan du réseau d'assainissement.

Les formules du calcul fait dans la page sont dans [docs/FORMULES.md](../docs/FORMULES.md) ; les autres dossiers : [simulation/](../simulation/), [telechargement/](../telechargement/), [cartes/](../cartes/).
